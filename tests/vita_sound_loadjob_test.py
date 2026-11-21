"""Exercise the actual map-sound job through the actual SDL/Vorbis backend."""
from pathlib import Path
import subprocess,tempfile,sys
p=Path(__file__).resolve().parents[1]
def function(s,marker):
 a=s.index(marker);b=s.index("{",a);n=1;e=b+1
 while n:n+=(s[e]=="{")-(s[e]=="}");e+=1
 return s[a:e]
source=(p/"src/s_sound.cpp").read_text()
job=function(source,"class FVitaSoundDecodeJob")+";"
unpack=function((p/"src/posix/vita_bulkread.cpp").read_text(),"BYTE *I_VitaUnpackLump")
fixture=r"""
#include <zlib.h>
#define ZD_VITA
#include "posix/vita_loadpool.h"
#include "posix/vita_bulkread.h"
#undef ZD_VITA
SoundHandle SoundRenderer::LoadSoundVoc(BYTE*,int){assert(false);return {NULL};} // VOC is outside this raw/DMX/Ogg fixture
SoundRenderer *GSnd;
struct JobSfx {int RawRate=11025,LoopStart=-1;bool bLoadRAW=false;SoundHandle data={NULL};};
std::vector<JobSfx> S_sfx(1);
std::vector<BYTE> JobInput;
FVitaBulkReader::FVitaBulkReader(const std::vector<int>&){}
FVitaBulkReader::~FVitaBulkReader(){}
void FVitaBulkReader::Fetch(unsigned,FVitaRawLump &out){
 out.data=new BYTE[JobInput.size()];out.size=out.unpackedSize=JobInput.size();
 memcpy(out.data,JobInput.data(),JobInput.size());out.deflated=false;
}
UNPACK
JOB
static void CheckMapSoundJob(const char*ogg) {
 useRealThread=true;Drain();
 auto *r=CreateSDLSoundRenderer();GSnd=r;
 FVitaBulkReader bulk({});
 for(int format=0;format<3;++format) {
  S_sfx[0].bLoadRAW=format==0;
  if(format==0)JobInput={128,255,0,128};
  if(format==1)JobInput={3,0,0x11,0x2b,4,0,0,0,128,255,0,128};
  if(format==2){
   if(!ogg)continue;
   std::ifstream f(ogg,std::ios::binary);JobInput.assign(std::istreambuf_iterator<char>(f),{});assert(!JobInput.empty());
  }
  FVitaSoundDecodeJob job(0,bulk,0);
  assert(job.Read()==JobInput.size()&&job.MemoryRequired()>JobInput.size());
  std::thread worker([&]{job.Decode();});worker.join();
  job.Finish();
  auto sound=S_sfx[0].data;assert(sound.isValid());
  assert(r->GetSampleLength(sound)>0);if(format<2)assert(r->GetSampleLength(sound)==4);
  auto*c=r->StartSound(sound,1,128,SNDF_LOOP,NULL);assert(c);
  bool audible=false;
  for(int i=0;i<200&&!audible;++i){SDL_Delay(2);audible=QueuedAudible();if(!audible)Drain();}
  assert(audible);r->UnloadSound(sound);S_sfx[0].data.data=NULL;Drain();
 }
 // Abandoned decoded results are owned by the job until Finish transfers them.
 S_sfx[0].bLoadRAW=true;JobInput={128,255,0,128};
 {FVitaSoundDecodeJob job(0,bulk,0);job.Read();job.Decode();}
 // Empty inputs remain recoverable by the ordinary engine loader.
 S_sfx[0].bLoadRAW=false;JobInput.clear();
 {FVitaSoundDecodeJob job(0,bulk,0);job.Read();job.Decode();job.Finish();assert(!S_sfx[0].data.isValid());}
 delete r;GSnd=nullptr;useRealThread=false;
 for(auto*c:channels)delete c;channels.clear();
 puts("PASS: actual map-sound jobs decode raw, DMX and Ogg on workers, transfer/abandon ownership safely and produce audible PCM");
}
"""
fixture=fixture.replace("UNPACK",unpack).replace("JOB",job)
test=(p/"tests/vita_sdl_audio_test.cpp").read_text()
# Avoid relative includes when compiling the generated file outside tests/.
test=test.replace("../src/c_cvars.h",str(p/"src/c_cvars.h")).replace("../src/sound/sdl_sound.cpp",str(p/"src/sound/sdl_sound.cpp"))
a=test.index("int main(")
test=test[:a]+fixture+'\nint main(int argc,char**argv){CheckMapSoundJob(argc>1?argv[1]:nullptr);}\n'
with tempfile.TemporaryDirectory(prefix="vita-sound-loadjob-") as d:
 d=Path(d);(d/"test.cpp").write_text(test)
 cmd=["g++","-std=c++17","-O1","-g","-fno-rtti","-Dstricmp=strcasecmp","-Dstrnicmp=strncasecmp","-include","strings.h",
      "-Isrc","-Isrc/sound","-Izlib","-Ibzip2","-I/usr/local/vitasdk/arm-vita-eabi/include/SDL2",
      "-pthread","-fsanitize=address,undefined",str(d/"test.cpp"),"src/sound/vita_vorbis.cpp","build-host/zlib/libz.a","-o",str(d/"test")]
 subprocess.run(cmd,cwd=p,check=True)
 subprocess.run([str(d/"test")]+sys.argv[1:],cwd=p,check=True)
