#ifdef ZD_VITA
#include <SDL.h>
#include <atomic>
#include <exception>
#include "vita_loadpool.h"
#ifndef VITA_LOADPOOL_HOST_TEST
#include <psp2/kernel/threadmgr.h>
#include "vita_debug.h"
#endif
namespace {
const size_t BatchLimit=8u*1024u*1024u;
thread_local bool LoadWorker=false;
struct Run {
 FVitaLoadJob **jobs;
 std::atomic<unsigned> ready{0},next{0},done{0};
 std::atomic<bool> cancel{false},stop{false};
 std::atomic<Uint64> decodeTicks{0};
 std::atomic_flag errorClaim=ATOMIC_FLAG_INIT;
 std::exception_ptr error;
 explicit Run(FVitaLoadJob **j):jobs(j) {}
 bool Claim(unsigned &index) {
  unsigned i=next.load();
  while(!cancel.load() && i<ready.load(std::memory_order_acquire))
   if(next.compare_exchange_weak(i,i+1)){index=i;return true;}
  return false;
 }
 void Decode(unsigned i) {
  Uint64 start=SDL_GetPerformanceCounter();
  jobs[i]->Decode();
  decodeTicks.fetch_add(SDL_GetPerformanceCounter()-start);
  done.fetch_add(1,std::memory_order_release);
 }
};
struct Worker {Run *run;int core;};
int WorkerMain(void *arg) {
 Worker &worker=*static_cast<Worker*>(arg);
#ifndef VITA_LOADPOOL_HOST_TEST
 sceKernelChangeThreadCpuAffinityMask(sceKernelGetThreadId(),
  worker.core==1?SCE_KERNEL_CPU_MASK_USER_1:SCE_KERNEL_CPU_MASK_USER_2);
 SDL_SetThreadPriority(SDL_THREAD_PRIORITY_LOW); // audio remains higher priority
#endif
 LoadWorker=true;
 Run &run=*worker.run;
 try {
  while(!run.cancel.load() && !run.stop.load()) {
   unsigned i;
   if(run.Claim(i)) run.Decode(i);
   else SDL_Delay(1);
  }
 } catch(...) {
  // Only the first writer owns error. Main reads it after every worker joins.
  if(!run.errorClaim.test_and_set()) run.error=std::current_exception();
  run.cancel.store(true);
 }
 LoadWorker=false;
 return 0;
}
class Workers {
 Run &run;
 Worker args[2];
 SDL_Thread *threads[2]={NULL,NULL};
public:
 explicit Workers(Run &r):run(r) {}
 bool Start() {
  for(int i=0;i<2;++i) {
   args[i].run=&run;args[i].core=i+1;
   threads[i]=SDL_CreateThreadWithStackSize(WorkerMain,"ZDLoader",512*1024,&args[i]);
   if(!threads[i]) {
#ifndef VITA_LOADPOOL_HOST_TEST
    I_VitaTrace("[Vita] Loader thread %d unavailable: %s; using serial loading\n",i+1,SDL_GetError());
#endif
    Stop();return false;
   }
  }
  return true;
 }
 void Stop() {
  run.stop.store(true);
  for(int i=0;i<2;++i) if(threads[i]) {SDL_WaitThread(threads[i],NULL);threads[i]=NULL;}
 }
 ~Workers(){run.cancel.store(true);Stop();}
};
}
bool I_VitaLoadWorker(){return LoadWorker;}
void I_VitaRunLoadJobs(FVitaLoadJob **jobs,unsigned count,FVitaLoadPoolStats &stats) {
 stats=FVitaLoadPoolStats();stats.jobs=count;
 if(!count)return;
 const double ms=1000.0/SDL_GetPerformanceFrequency();
 Uint64 start=SDL_GetPerformanceCounter(),readTicks=0;
 Run run(jobs);
 Workers workers(run); // joined before run or caller's jobs can be destroyed
 bool parallel=workers.Start();
 auto check=[&] {
  if(run.cancel.load()) {
   workers.Stop();
   if(run.error)std::rethrow_exception(run.error);
  }
 };
 auto drain=[&](unsigned end) {
  while(run.done.load(std::memory_order_acquire)<end) {
   check();
   unsigned i;
   if(run.Claim(i)){run.Decode(i);++stats.mainDecoded;}
   else SDL_Delay(1);
  }
  check();
 };
 unsigned batchStart=0;
 size_t batchBytes=0;
 for(unsigned i=0;i<count;++i) {
  check();
  Uint64 t=SDL_GetPerformanceCounter();
  jobs[i]->Read();
  readTicks+=SDL_GetPerformanceCounter()-t;
  size_t required=jobs[i]->MemoryRequired();
  // A single newly read input may be held while the preceding batch drains.
  // Callers bound encoded input sizes; outputs/scratch stay within BatchLimit.
  if(batchBytes && required>BatchLimit-batchBytes) {
   drain(i);
   for(unsigned j=batchStart;j<i;++j)jobs[j]->Finish();
   batchStart=i;batchBytes=0;
  }
  if(!parallel || required>BatchLimit) {
   drain(i);
   run.Decode(i);++stats.mainDecoded;
   run.next.store(i+1);
   jobs[i]->Finish();batchStart=i+1;
   continue; // unusually large assets take the normal single-thread path
  }
  batchBytes+=required;
  if(batchBytes>stats.peakBatchBytes)stats.peakBatchBytes=batchBytes;
  run.ready.store(i+1,std::memory_order_release);
 }
 drain(count);
 workers.Stop();
 for(unsigned i=batchStart;i<count;++i)jobs[i]->Finish();
 stats.readMs=readTicks*ms;
 stats.decodeMs=run.decodeTicks.load()*ms;
 stats.wallMs=(SDL_GetPerformanceCounter()-start)*ms;
}
#endif
