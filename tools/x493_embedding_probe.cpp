// Read one bounded prompt per TSV row; emit final output embedding, not generated labels.
// Uses only the reviewed pinned llama.cpp API.
#include "llama.h"
#include <chrono>
#include <cmath>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>
using Clock=std::chrono::steady_clock;
static double cpu(){rusage r{};getrusage(RUSAGE_SELF,&r);return r.ru_utime.tv_sec+r.ru_utime.tv_usec/1e6+r.ru_stime.tv_sec+r.ru_stime.tv_usec/1e6;}
static std::string unhex(const std::string&s){if(s.size()%2)throw std::runtime_error("hex length");std::string o;for(size_t i=0;i<s.size();i+=2)o+=char(std::stoi(s.substr(i,2),nullptr,16));return o;}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 const int loops=std::stoi(argv[2]);if(loops<1||loops>4)return 2;
 llama_backend_init();auto mp=llama_model_default_params();mp.n_gpu_layers=0;
 llama_model_kv_override over[2]{};over[0].tag=LLAMA_KV_OVERRIDE_TYPE_INT;strcpy(over[0].key,"dory2.num_loops");over[0].val_i64=loops;mp.kv_overrides=over;
 auto *m=llama_model_load_from_file(argv[1],mp);if(!m)return 3;auto*v=llama_model_get_vocab(m);
 const int d=llama_model_n_embd_out(m);if(d<=0||d>16384)return 9;
 std::string line;std::cout<<std::setprecision(9);
 while(std::getline(std::cin,line)){
  auto cut=line.find('\t');if(cut==std::string::npos)return 4;auto id=line.substr(0,cut),s=unhex(line.substr(cut+1));
  auto start=Clock::now();auto c0=cpu();
  int n=-llama_tokenize(v,s.data(),s.size(),nullptr,0,true,false);if(n<=0||n>1024){std::cout<<id<<"\tcontext\t"<<n<<std::endl;continue;}
  std::vector<llama_token> t(n);if(llama_tokenize(v,s.data(),s.size(),t.data(),n,true,false)!=n)return 5;
  auto cp=llama_context_default_params();cp.n_threads=6;cp.n_threads_batch=6;cp.n_ctx=1024;cp.n_batch=n;cp.embeddings=true;cp.pooling_type=LLAMA_POOLING_TYPE_NONE;
  auto*ctx=llama_init_from_model(m,cp);if(!ctx)return 6;auto*b=llama_batch_ext_init(ctx);
  for(int i=0;i<n;++i){auto j=llama_batch_ext_add_token(b,0,t[i]);llama_pos p=i;llama_batch_ext_set_pos(b,j,&p);}
  llama_batch_ext_set_output_embd(b,n-1,true);if(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b))return 7;
  auto*e=llama_get_embeddings_ith(ctx,-1);if(!e)return 8;
  for(int i=0;i<d;++i)if(!std::isfinite(e[i]))return 9;
  std::cout<<id<<"\tok\t"<<n<<"\t"<<d<<"\t"<<cpu()-c0<<"\t"<<std::chrono::duration<double>(Clock::now()-start).count();
  for(int i=0;i<d;++i)std::cout<<'\t'<<e[i];std::cout<<std::endl;
  llama_batch_ext_free(b);llama_free(ctx);
 }
 llama_model_free(m);
}
