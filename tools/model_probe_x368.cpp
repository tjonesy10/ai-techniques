// X344: restricted semantic YES/NO and letter-choice readouts.
// TSV id/mode/prompt (0 semantic, 2 two letters, 4 four letters).
#include "llama.h"
#include <array>
#include <algorithm>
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
    std::vector<std::pair<char,llama_token>> semantic;
    for(char label='A';label<='B';label++) {
        auto variants=label=='A'?std::vector<std::string>{"YES","Yes","yes"}:std::vector<std::string>{"NO","No","no"};
        size_t before=semantic.size();
        for(const auto &term:variants) for(const auto &prefix:{std::string(""),std::string(" ")}) {
            auto t=tokens(v,prefix+term,false);
            if(t.size()==1) {
                auto p=piece(v,t[0]);
                if(p==term||p==" "+term) semantic.emplace_back(label,t[0]);
            }
        }
        if(semantic.size()==before) throw std::runtime_error("no one-token semantic answer");
    }
    std::cout<<"LOAD\t"<<cpu()-c0<<"\t"<<std::chrono::duration<double>(Clock::now()-start).count()<<std::endl;
    // Tokenize every frozen input before any inference; fail closed on overflow.
    struct Input { std::string id; int count; std::vector<llama_token> t; };
    std::vector<Input> inputs;
    std::string line;
    while(std::getline(std::cin,line)) {
        auto cut=line.find('\t'); if(cut==std::string::npos) return 4;
        auto id=line.substr(0,cut);
        auto cut2=line.find('\t',cut+1); if(cut2==std::string::npos) return 4;
        int count=std::stoi(line.substr(cut+1,cut2-cut-1)); if(count!=0 && count!=2 && count!=4) return 4;
        auto t=tokens(v,line.substr(cut2+1),true);
        std::cerr<<"X333_PRECHECK\t"<<id<<"\t"<<t.size()<<std::endl;
        if(t.size()>1024 || t.empty()) { llama_model_free(m); return 9; }
        inputs.push_back({id,count,std::move(t)});
    }
    if(inputs.empty() || inputs.size()>48) { llama_model_free(m); return 10; }
    for(const auto &input:inputs) {
        const auto &id=input.id; const auto &t=input.t;
        auto t0=Clock::now(); double before=cpu();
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
        auto *sampler=llama_sampler_chain_init(sp); llama_sampler_chain_add(sampler,llama_sampler_init_greedy());
        // Select constrained answer using same logits before the independent greedy sampler.
        float *logits=llama_get_logits_ith(ctx,-1);
        if(!logits) return 7;
        const auto &pool=input.count==0?semantic:allowed;
        const int count=input.count==0?2:input.count;
        char selected='?'; float best=-std::numeric_limits<float>::infinity();
        for(auto [label,token]:pool) if(label<'A'+count&&std::isfinite(logits[token])&&logits[token]>best) {best=logits[token];selected=label;}
        if(selected=='?') return 8;
        std::vector<double> maxima(count,-std::numeric_limits<double>::infinity());
        for(auto [label,token]:pool) if(label<'A'+count&&std::isfinite(logits[token])) maxima[label-'A']=std::max(maxima[label-'A'],double(logits[token]));
        for(double z:maxima) if(!std::isfinite(z)) return 11;
        double globalmax=-std::numeric_limits<double>::infinity();
        int vocab_count=llama_vocab_n_tokens(v);
        for(int i=0;i<vocab_count;i++) if(std::isfinite(logits[i])) globalmax=std::max(globalmax,double(logits[i]));
        if(!std::isfinite(globalmax)) return 12;
        double totals=0.; for(int i=0;i<vocab_count;i++) if(std::isfinite(logits[i])) totals+=std::exp(double(logits[i])-globalmax);
        double normalizer=globalmax+std::log(totals);
        auto raw=piece(v,llama_sampler_sample(sampler,ctx,-1));
        std::cout<<id<<"\t"<<t.size()<<"\t"<<hex(raw)<<"\t"<<selected<<"\t"<<cpu()-before<<"\t"<<std::chrono::duration<double>(Clock::now()-t0).count()<<std::setprecision(9);
        for(double z:maxima) std::cout<<"\t"<<z;
        std::cout<<"\t"<<normalizer<<std::endl;
        llama_sampler_free(sampler); llama_batch_ext_free(b); llama_free(ctx);
    }
    llama_model_free(m);
}
