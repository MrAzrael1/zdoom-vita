// Adapted from Mark Kane's parallel loader, with scoped lifetime/error handling.
#ifndef ZDOOM_VITA_LOADPOOL_H
#define ZDOOM_VITA_LOADPOOL_H
#ifdef ZD_VITA
#include <stddef.h>
class FVitaLoadJob {
public:
 virtual ~FVitaLoadJob() {}
 // Main thread, in order. Readers/archives are never accessed by workers.
 virtual size_t Read()=0;
 // Estimate total input, decode scratch and output after Read(), before dispatch.
 virtual size_t MemoryRequired() const=0;
 virtual void Decode()=0; // Private job data or one uniquely assigned texture only.
 virtual void Finish() {} // Main thread, in order, after the batch is drained.
};
struct FVitaLoadPoolStats {
 unsigned jobs=0, mainDecoded=0;
 size_t peakBatchBytes=0;
 double readMs=0, wallMs=0, decodeMs=0;
};
bool I_VitaLoadWorker();
void I_VitaRunLoadJobs(FVitaLoadJob **jobs,unsigned count,FVitaLoadPoolStats &stats);
#endif
#endif
