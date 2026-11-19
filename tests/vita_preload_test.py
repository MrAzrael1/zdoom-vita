"""Exercise actual cache selection, stock unload passes and map-to-map retention."""
from pathlib import Path
import tempfile, subprocess
r=Path(__file__).resolve().parents[1]
t=(r/"src/textures/texturemanager.cpp").read_text()
a=t.index("#ifdef ZD_VITA", t.index("void FTextureManager::PrecacheLevel"))
b=t.index("\n\tdelete[] hitlist;",a)
textures=t[a:b]
s=(r/"src/s_sound.cpp").read_text()
a=s.index("#ifdef ZD_VITA",s.index("void S_PrecacheLevel"))
b=s.index("\n\t}\n}",a)
sounds=s[a:b]
main=(r/"src/posix/sdl/i_main.cpp").read_text()
a=main.index("size_t I_VitaPrecacheBudget(")
b=main.index("\n}",a)+2
budget=main[a:b]
code=r"""
#include <vector>
#include <cassert>
#include <cstdio>
#include <cstddef>
#include <algorithm>
using BYTE=unsigned char;
const size_t MiB=1024u*1024u;
unsigned int _newlib_heap_size_user=256u*MiB;
template<class T> struct Array:std::vector<T> {
 using std::vector<T>::operator=;
 unsigned Size(){return this->size();}
};
bool vita_precacheeffects=true;
void I_VitaTrace(const char*,...){}
struct Style {int value;bool operator==(Style b){return value==b.value;}};
enum {STYLE_Normal};
Style LegacyRenderStyles[]={{0}};
enum {MF_MISSILE=1,MF5_NOINTERACTION=2};
struct AActor {Style RenderStyle;int flags=0,flags5=0;};
#define RUNTIME_CLASS(a) 0
struct FState {unsigned sprite;};
struct FActorInfo {FState *OwnedStates;int NumOwnedStates;};
struct PClass {
 FActorInfo *ActorInfo;AActor *defaults;
 bool IsDescendantOf(int){return true;}
 PClass *ParentClass=nullptr;static Array<PClass*> m_Types;
};
Array<PClass*> PClass::m_Types;
AActor *GetDefaultByType(PClass *type){return type->defaults;}
struct FTextureID {int index;bool isValid() const{return index>=0;}int GetIndex() const{return index;}};
struct spriteframe_t {FTextureID Texture[16];};
struct Sprite {int numframes,spriteframes;};
Array<Sprite> sprites;
Array<spriteframe_t> SpriteFrames;
struct FTexture {
 int w,h,decodes=0,unloads=0;bool resident=false;
 int GetWidth(){return w;}int GetHeight(){return h;}
 void GetPixels(){if(!resident){resident=true;++decodes;}}
 void Unload(){if(resident){resident=false;++unloads;}}
};
Array<FTexture*> texes;
std::vector<bool> textureHits;
FTexture *ByIndex(int i){return texes[i];}
struct TextureRenderer {
 void PrecacheTexture(FTexture *tex,int hit){if(!tex)return;if(hit)tex->GetPixels();else tex->Unload();}
} textureRenderer,*Renderer=&textureRenderer;
struct Handle {bool valid=false;bool isValid(){return valid;}};
struct sfxinfo_t {
 enum {NO_LINK=-1};Handle data;int link=-1;
 bool bRandomHeader=false,bPlayerReserve=false,bUsed=false,decodeFails=false;
 int lumpnum=1;unsigned frames=0;int loads=0,unloads=0;
 size_t estimate=size_t(-2);
};
Array<sfxinfo_t> S_sfx;
std::vector<bool> mapSoundUsed;
struct Wad {int GetLumpFile(int){return 0;}int LumpLength(int){return 512;}} Wads;
struct Sound {
 unsigned GetSampleLength(Handle &data){
  for(auto &s:S_sfx)if(&s.data==&data)return s.frames;
  assert(false);return 0;
 }
} renderer,*GSnd=&renderer;
sfxinfo_t *S_LoadSound(sfxinfo_t *s){
 if(s->data.valid)return s;
 ++s->loads;if(s->decodeFails)return s;
 for(unsigned i=1;i<S_sfx.Size();++i){
  if(S_sfx[i].data.valid&&S_sfx[i].lumpnum==s->lumpnum&&S_sfx[i].link==-1){
   s->link=i;return &S_sfx[i];
  }
 }
 s->data.valid=true;return s;
}
void S_CacheSound(sfxinfo_t *s){while(s->link!=-1)s=&S_sfx[s->link];if(!s->data.valid)S_LoadSound(s);}
void S_UnloadSound(sfxinfo_t *s){if(s->data.valid){++s->unloads;s->data.valid=false;}}
size_t S_VitaPrecacheBytes(sfxinfo_t &s){return s.estimate==size_t(-2)?size_t(s.frames)*4:s.estimate;}
void ResetSounds(unsigned count){
 S_sfx.clear();S_sfx.resize(count);mapSoundUsed.assign(count,false);
 for(unsigned i=0;i<count;++i)S_sfx[i].lumpnum=i;
}
"""
code+=budget+"\n"
code+=r"""
void WarmTextures(){
 int cnt=texes.Size();BYTE *hitlist=new BYTE[cnt]();
 for(int i=0;i<cnt;++i)hitlist[i]=textureHits[i];
"""+textures+r"""
 delete[] hitlist;
}
void WarmSounds(){
 unsigned i;
 // This stands for stock map actors, precache directives and playing voices.
 for(i=0;i<S_sfx.Size();++i)S_sfx[i].bUsed=mapSoundUsed[i];
"""+sounds+r"""
}
int main(){
 assert(I_VitaPrecacheBudget(true)==96*MiB);
 assert(I_VitaPrecacheBudget(false)==48*MiB);
 _newlib_heap_size_user=128*MiB;
 assert(I_VitaPrecacheBudget(true)==48*MiB&&I_VitaPrecacheBudget(false)==24*MiB);
 _newlib_heap_size_user=64*MiB;
 assert(I_VitaPrecacheBudget(true)==32*MiB&&I_VitaPrecacheBudget(false)==16*MiB);
 _newlib_heap_size_user=256*MiB;
 FTexture existing{10,10},small{20,30},huge{32768,32768},edge{12288,8192},opaque{32,32};
 texes={&existing,&small,&huge,&edge,&opaque};textureHits={true,false,false,false,false};
 sprites={{1,0}};spriteframe_t frame;
 for(auto &id:frame.Texture)id.index=-1;
 for(int i=0;i<4;++i)frame.Texture[i].index=i;
 SpriteFrames={frame};
 FState states[]={{0},{999}};FActorInfo ai{states,2};
 AActor translucent{{1}},normal{{0}};PClass actor{&ai,&translucent};PClass::m_Types={&actor};
 WarmTextures();
 assert(existing.decodes==1&&small.decodes==1&&huge.decodes==0&&edge.decodes==0);
 WarmTextures();assert(small.decodes==1&&small.unloads==0); // kept across maps
 small.w=0;WarmTextures(); // exact 96 MiB now fits
 assert(small.unloads==1&&edge.decodes==1&&edge.resident);
 WarmTextures();assert(edge.decodes==1&&edge.unloads==0);
 actor.defaults=&normal;WarmTextures();assert(!edge.resident&&edge.unloads==1);
 vita_precacheeffects=false;actor.defaults=&translucent;WarmTextures();assert(edge.decodes==1);
 vita_precacheeffects=true;
 FState invalidState[]={{999}};FActorInfo childInfo{invalidState,1};PClass parent{&ai,&normal};
 actor.ActorInfo=&childInfo;actor.ParentClass=&parent;actor.defaults=&normal;normal.flags=MF_MISSILE;
 WarmTextures();assert(edge.resident&&edge.decodes==2); // inherited projectile states
 vita_precacheeffects=false;WarmTextures();
 assert(!edge.resident&&edge.unloads==2&&existing.resident);
 vita_precacheeffects=true;
 ResetSounds(9);
 S_sfx[1].data.valid=true;S_sfx[1].frames=100;mapSoundUsed[1]=true;
 S_sfx[2].link=1;S_sfx[3].bRandomHeader=true;S_sfx[4].bPlayerReserve=true;
 S_sfx[5].estimate=size_t(-1);
 S_sfx[6].frames=48*MiB/4;S_sfx[7].frames=1;
 S_sfx[8].estimate=0;S_sfx[8].decodeFails=true;
 WarmSounds();
 assert(S_sfx[1].data.valid&&S_sfx[1].loads==0&&S_sfx[1].unloads==0);
 for(int i=2;i<=5;++i)assert(S_sfx[i].loads==0);
 assert(S_sfx[6].data.valid&&S_sfx[6].bUsed&&S_sfx[6].loads==1);
 assert(!S_sfx[7].data.valid&&S_sfx[7].loads==0);
 assert(!S_sfx[8].data.valid&&!S_sfx[8].bUsed);
 WarmSounds();assert(S_sfx[6].loads==1&&S_sfx[6].unloads==0);
 vita_precacheeffects=false;WarmSounds();
 assert(!S_sfx[6].data.valid&&S_sfx[6].unloads==1&&S_sfx[1].data.valid);
 vita_precacheeffects=true;
 ResetSounds(2);S_sfx[1].estimate=4;S_sfx[1].frames=48*MiB/4+1;
 WarmSounds(); // underestimated source: real PCM recount enforces budget
 assert(!S_sfx[1].data.valid&&!S_sfx[1].bUsed&&S_sfx[1].loads==1&&S_sfx[1].unloads==1);
 ResetSounds(2);S_sfx[1].data.valid=true;S_sfx[1].frames=48*MiB/4+1;
 WarmSounds();assert(!S_sfx[1].data.valid&&S_sfx[1].loads==0&&S_sfx[1].unloads==1);
 ResetSounds(3);S_sfx[1].frames=10;S_sfx[2].frames=10;S_sfx[2].lumpnum=S_sfx[1].lumpnum;
 WarmSounds();assert(S_sfx[1].data.valid&&S_sfx[2].link==1&&!S_sfx[2].data.valid);
 WarmSounds();assert(S_sfx[1].loads==1&&S_sfx[1].unloads==0);
 puts("PASS: heap-scaled budgets, two-map retention, exact limits, stale eviction, disable, inherited sprites, aliases and decode-size/failure handling");
}
"""
with tempfile.TemporaryDirectory(prefix="vita-preload-") as d:
 p=Path(d);(p/"test.cpp").write_text(code)
 subprocess.run(["g++","-std=c++17","-DZD_VITA","-fsanitize=address,undefined",str(p/"test.cpp"),"-o",str(p/"test")],check=True)
 subprocess.run([str(p/"test")],check=True)
