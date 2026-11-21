// Fault injection against the actual Vita loading pool.
#include <SDL.h>
#include <atomic>
#include <thread>
#include <chrono>
#include <stdexcept>
#include <vector>
#include <cassert>
#include <cstdio>
#include "posix/vita_loadpool.h"
static std::atomic<int> alive{0},active{0},created{0};
static int failAt=0;
struct SDL_Thread {std::thread t;};
extern "C" {
SDL_Thread *SDL_CreateThreadWithStackSize(SDL_ThreadFunction f,const char*,size_t,void *p) {
 int n=++created;if(n==failAt)return NULL;
 auto *t=new SDL_Thread;t->t=std::thread([f,p]{++alive;f(p);--alive;});return t;
}
void SDL_WaitThread(SDL_Thread *t,int*){t->t.join();delete t;}
void SDL_Delay(Uint32 ms){std::this_thread::sleep_for(std::chrono::milliseconds(ms));}
Uint64 SDL_GetPerformanceCounter(){return std::chrono::steady_clock::now().time_since_epoch().count();}
Uint64 SDL_GetPerformanceFrequency(){return 1000000000;}
}
struct Job: FVitaLoadJob {
 static std::thread::id main;
 static std::vector<int> finished;
 int id,read=0,decoded=0,finish=0,mode=0;
 size_t required=1024*1024;
 Job(int i):id(i){}
 ~Job(){assert(active==0);} // no worker can retain a destroyed job/run
 size_t Read() {
  assert(std::this_thread::get_id()==main);++read;
  if(mode==1 || mode==4) { // force an in-flight worker during Read failure
   for(int i=0;i<2000 && !active;++i)SDL_Delay(1);
   assert(active>0);
   if(mode==1)throw std::runtime_error("read");
  }
  return 10;
 }
 size_t MemoryRequired()const{return required;}
 void Decode(){
  assert(read==1);++active;
  if(std::this_thread::get_id()!=main)assert(I_VitaLoadWorker());
  if(mode==2){SDL_Delay(15);--active;throw std::runtime_error("decode");}
  if(mode==3)SDL_Delay(40);
  ++decoded;--active;
 }
 void Finish(){
  assert(std::this_thread::get_id()==main && decoded==1);++finish;
  finished.push_back(id);
  if(mode==5)throw std::runtime_error("finish");
 }
};
std::thread::id Job::main;
std::vector<int> Job::finished;
static void Run(int n,int failure=0,int threadFailure=0){
 created=0;failAt=threadFailure;Job::finished.clear();
 std::vector<Job*> work;std::vector<FVitaLoadJob*> jobs;
 for(int i=0;i<n;++i){auto *j=new Job(i);work.push_back(j);jobs.push_back(j);}
 if(failure==1){work[0]->mode=3;work[1]->mode=1;}
 if(failure==2){work[0]->mode=2;work[1]->mode=4;}
 if(failure==3){work[0]->mode=2;work[0]->required=9u*1024*1024;}
 if(failure==4)work[0]->mode=5;
 FVitaLoadPoolStats stats;
 bool threw=false;
 try{I_VitaRunLoadJobs(jobs.data(),jobs.size(),stats);}
 catch(const std::runtime_error&){threw=true;}
 assert(threw==(failure!=0));
 assert(active==0 && alive==0 && !I_VitaLoadWorker());
 if(!failure) {
  assert(stats.jobs==unsigned(n)&&stats.peakBatchBytes<=8u*1024*1024);
  assert(Job::finished.size()==unsigned(n));
  for(int i=0;i<n;++i){assert(work[i]->read==1&&work[i]->decoded==1&&work[i]->finish==1);assert(Job::finished[i]==i);}
  if(threadFailure)assert(stats.mainDecoded==unsigned(n));
 }
 for(auto*j:work)delete j;
}
int main(){
 Job::main=std::this_thread::get_id();
 Run(0);Run(1000);
 for(int i=0;i<12;++i){Run(20,1);Run(20,2);Run(20,3);Run(20,4);}
 Run(30,0,1);Run(30,0,2);Run(400);
 puts("PASS: ordered batches, worker/main read/decode/finish failures drain safely, partial startup fallback, repeated runs");
}
