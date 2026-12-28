// X416 matched adapter, native and forced-final sampled generation.
// Reads TSV id/prompt; outputs raw greedy token bytes and restricted A-D choice.
#include "llama.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>
using Clock = std::chrono::steady_clock;
static double cpu() {
    rusage r{}; getrusage(RUSAGE_SELF,&r);
    return r.ru_utime.tv_sec+r.ru_utime.tv_usec/1e6+r.ru_stime.tv_sec+r.ru_stime.tv_usec/1e6;
}
static std::vector<llama_token> tokens(const llama_vocab *v, const std::string &s, bool special) {
    int n=-llama_tokenize(v,s.data(),s.size(),nullptr,0,special,special);
    if(n<=0) throw std::runtime_error("token count");
    std::vector<llama_token> t(n);
    if(llama_tokenize(v,s.data(),s.size(),t.data(),t.size(),special,special)!=n) throw std::runtime_error("tokenize");
    return t;
}
static std::string piece(const llama_vocab *v,llama_token id) {
    char buf[256]; int n=llama_token_to_piece(v,id,buf,sizeof(buf),0,true);
    if(n<0) throw std::runtime_error("piece");
    return std::string(buf,n);
}
static std::string unhex(const std::string &s) {
    if(s.size()%2) throw std::runtime_error("hex");
    std::string out; for(size_t i=0;i<s.size();i+=2) out+=char(std::stoi(s.substr(i,2),nullptr,16));
    return out;
}
static std::string hex(const std::string &s) {
    std::ostringstream o; for(unsigned char c:s) o<<std::hex<<std::setw(2)<<std::setfill('0')<<int(c);
    return o.str();
}
int main(int argc,char **argv) {
    if(argc!=4) return 2;
    const int loops=0;
    auto start=Clock::now(); double c0=cpu();
    llama_backend_init();
    auto mp=llama_model_default_params(); mp.n_gpu_layers=0;
    llama_model_kv_override overrides[2]{};
    if(loops) {
        if(loops<1 || loops>4) return 2;
        overrides[0].tag=LLAMA_KV_OVERRIDE_TYPE_INT;
        std::strcpy(overrides[0].key,"dory2.num_loops"); overrides[0].val_i64=loops;
        mp.kv_overrides=overrides;
    }
    auto *m=llama_model_load_from_file(argv[1],mp);
    if(!m) return 3;
    auto *control=llama_adapter_lora_init(m,argv[2]);
    auto *target=llama_adapter_lora_init(m,argv[3]);
    if(!control || !target) return 10;
    auto *v=llama_model_get_vocab(m);
    std::vector<std::pair<char,llama_token>> allowed;
    for(char label='A';label<='D';label++) {
        size_t before=allowed.size();
        for(const auto &prefix:{std::string(""),std::string(" ")}) {
            auto t=tokens(v,prefix+label,false);
            if(t.size()==1) {
                auto p=piece(v,t[0]);
                if(p==std::string(1,label)||p==" "+std::string(1,label)) allowed.emplace_back(label,t[0]);
            }
        }
        if(allowed.size()==before) throw std::runtime_error("no one-token label");
    }
    std::cout<<"LOAD\t"<<cpu()-c0<<"\t"<<std::chrono::duration<double>(Clock::now()-start).count()<<std::endl;
    std::string line;
    while(std::getline(std::cin,line)) {
        auto cut=line.find('\t'); if(cut==std::string::npos) return 4;
        std::string id=line.substr(0,cut), s=unhex(line.substr(cut+1));
        auto t0=Clock::now(); double before=cpu();
        auto t=tokens(v,s,true);
        auto cp=llama_context_default_params();
        cp.n_ctx=512; cp.n_threads=6; cp.n_threads_batch=6; cp.n_batch=t.size(); cp.no_perf=false;
        auto *ctx=llama_init_from_model(m,cp);
        if(!ctx) return 5;
        auto arm=id.substr(id.rfind('-')+1);
        llama_adapter_lora *adapter=arm=="control"?control:(arm=="target"?target:nullptr);
        if(arm!="base" && !adapter) return 11;
        float scale=1.0f;
        if(adapter && llama_set_adapters_lora(ctx,&adapter,1,&scale)) return 12;
        auto *b=llama_batch_ext_init(ctx);
        for(size_t i=0;i<t.size();++i) {
            auto idx=llama_batch_ext_add_token(b,0,t[i]); llama_pos pos=i; llama_batch_ext_set_pos(b,idx,&pos);
        }
        llama_batch_ext_set_output_logits(b,t.size()-1,true);
        if(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b)) return 6;
        auto sp=llama_sampler_chain_default_params();
        auto *sampler=llama_sampler_chain_init(sp); llama_sampler_chain_add(sampler,llama_sampler_init_temp(1.0));
        auto seed=std::stoul(id.substr(3,2));
        llama_sampler_chain_add(sampler,llama_sampler_init_dist(seed));
        // Select constrained answer using same logits before the independent greedy sampler.
        float *logits=llama_get_logits_ith(ctx,-1);
        if(!logits) return 7;
        char selected='?'; float best=-std::numeric_limits<float>::infinity();
        for(auto [label,token]:allowed) if(std::isfinite(logits[token])&&logits[token]>best) {best=logits[token];selected=label;}
        if(selected=='?') return 8;
        auto token=llama_sampler_sample(sampler,ctx,-1);
        auto raw=piece(v,token);
        double first_cpu=cpu()-before, first_wall=std::chrono::duration<double>(Clock::now()-t0).count();
        std::string generated; int n_gen=0; bool ended=false;
        int cap=id.find("-native")!=std::string::npos?24:4;
        bool native=id.find("-native")!=std::string::npos;
        int final_at=0;
        const std::string think="<|message_model|><|content_thinking|>", final="<|message_model|><|content_text|>", end="<|end_message|>";
        for(int i=0;i<cap;++i) {
            ++n_gen;
            const std::string current=piece(v,token);
            bool close_thought=native && current==end && generated.rfind(think,0)==0
                && generated.find(end)==std::string::npos && generated.find(final)==std::string::npos;
            generated+=current;
            if(native && !final_at && (generated.rfind(final,0)==0 || (generated.rfind(think,0)==0 && generated.find(end+final)!=std::string::npos))) final_at=n_gen;
            // Some tokenizers mark the thinking-message closer as EOG. A
            // single closed thinking segment is not assistant final output.
            if(llama_vocab_is_eog(v,token) && !close_thought) {ended=true;break;}
            if(i+1==cap) break;
            llama_batch_ext_clear(b);
            auto j=llama_batch_ext_add_token(b,0,token);
            llama_pos pos=t.size()+i; llama_batch_ext_set_pos(b,j,&pos);
            llama_batch_ext_set_output_logits(b,j,true);
            if(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b)) return 9;
            token=llama_sampler_sample(sampler,ctx,-1);
        }
        std::cout<<id<<"\t"<<t.size()<<"\t"<<hex(raw)<<"\t"<<selected<<"\t"<<first_cpu<<"\t"<<first_wall<<"\t"<<hex(generated)<<"\t"<<n_gen<<"\t"<<ended<<"\t"<<cpu()-before<<"\t"<<std::chrono::duration<double>(Clock::now()-t0).count()<<"\t"<<final_at<<std::endl;
        llama_sampler_free(sampler); llama_batch_ext_free(b); llama_free(ctx);
    }
    llama_model_free(m);
}
