// X433 bounded greedy JSON with per-request remaining output budget.
// Reads TSV id/hex prompt; outputs generation hex and resource counts.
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
    if(argc!=3) return 2;
    const int loops=std::stoi(argv[2]); // 0 leaves checkpoint default unchanged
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
    auto *v=llama_model_get_vocab(m);
    std::cout<<"LOAD\t"<<cpu()-c0<<"\t"<<std::chrono::duration<double>(Clock::now()-start).count()<<std::endl;
    std::string line;
    while(std::getline(std::cin,line)) {
        auto cut=line.find('\t'); if(cut==std::string::npos) return 4;
        std::string id=line.substr(0,cut), s; auto cut2=line.find('\t',cut+1); if(cut2==std::string::npos) return 4; s=unhex(line.substr(cut+1,cut2-cut-1)); auto cut3=line.find('\t',cut2+1); if(cut3==std::string::npos) return 4; std::string rule=unhex(line.substr(cut2+1,cut3-cut2-1)); const int cap=std::stoi(line.substr(cut3+1)); if(cap<1 || cap>96) return 4;
        auto t0=Clock::now(); double before=cpu();
        auto t=tokens(v,s,true);
        if(t.size()+cap>1024) { std::cout<<id<<"\t"<<t.size()<<"\t\t0\tcontext\t0\t0"<<std::endl; continue; }
        auto cp=llama_context_default_params();
        cp.n_ctx=1024; cp.n_threads=6; cp.n_threads_batch=6; cp.n_batch=t.size(); cp.no_perf=false;
        auto *ctx=llama_init_from_model(m,cp);
        if(!ctx) return 5;
        auto *b=llama_batch_ext_init(ctx);
        for(size_t i=0;i<t.size();++i) {
            auto idx=llama_batch_ext_add_token(b,0,t[i]); llama_pos pos=i; llama_batch_ext_set_pos(b,idx,&pos);
        }
        llama_batch_ext_set_output_logits(b,t.size()-1,true);
        if(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b)) return 6;
        auto sp=llama_sampler_chain_default_params();
        auto *sampler=llama_sampler_chain_init(sp); auto *mask=llama_sampler_init_grammar(v,rule.c_str(),"root"); if(!mask) return 11; llama_sampler_chain_add(sampler,mask); llama_sampler_chain_add(sampler,llama_sampler_init_greedy());
        auto token=llama_sampler_sample(sampler,ctx,-1);
        std::string generated,stop="cap"; int n_gen=0, depth=0;
        bool started=false, in_string=false, escaped=false;
        for(int i=0;i<cap;++i) {
            ++n_gen;
            if(llama_vocab_is_eog(v,token)) {stop="eog";break;}
            auto part=piece(v,token); generated+=part;
            bool complete=false;
            for(char ch:part) {
                if(in_string) {
                    if(escaped) escaped=false;
                    else if(ch=='\\') escaped=true;
                    else if(ch=='"') in_string=false;
                } else if(ch=='"') in_string=true;
                else if(ch=='{') { started=true; ++depth; }
                else if(ch=='}' && started && --depth==0) {complete=true; break;}
            }
            if(complete) {stop="brace"; break;}
            if(i+1==cap) break;
            llama_batch_ext_clear(b);
            auto j=llama_batch_ext_add_token(b,0,token);
            llama_pos pos=t.size()+i; llama_batch_ext_set_pos(b,j,&pos);
            llama_batch_ext_set_output_logits(b,j,true);
            if(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b)) return 9;
            token=llama_sampler_sample(sampler,ctx,-1);
        }
        std::cout<<id<<"\t"<<t.size()<<"\t"<<hex(generated)<<"\t"<<n_gen<<"\t"<<stop<<"\t"<<cpu()-before<<"\t"<<std::chrono::duration<double>(Clock::now()-t0).count()<<std::endl;
        llama_sampler_free(sampler); llama_batch_ext_free(b); llama_free(ctx);
    }
    llama_model_free(m);
}
