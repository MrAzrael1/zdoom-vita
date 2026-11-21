"""Exercise actual map cache control flow without the removed extra effect cache."""
from pathlib import Path
import subprocess,tempfile
p=Path(__file__).resolve().parents[1]
def function(s,marker):
 a=s.index(marker);b=s.index("{",a);n=1;e=b+1
 while n:n+=(s[e]=="{")-(s[e]=="}");e+=1
 return s[a:e]
textures=(p/"src/textures/texturemanager.cpp").read_text()
sounds=(p/"src/s_sound.cpp").read_text()
texture=function(textures,"void FTextureManager::PrecacheLevel (void)").replace("FTextureManager::PrecacheLevel","WarmTextures")
sound=function(sounds,"void S_PrecacheLevel")
cache=function(sounds,"void S_CacheSound (sfxinfo_t *sfx)")
for source in [textures,sounds,(p/"wadsrc/static/menudef.txt").read_text(),(p/"src/posix/sdl/i_main.cpp").read_text()]:
 assert "vita_precacheeffects" not in source and "I_VitaPrecacheBudget" not in source
code=r"""
#include <vector>
#include <unordered_set>
#include <cassert>
#include <cstdio>
#include <algorithm>
#include <cstring>
template<class T> struct Array:std::vector<T> {unsigned Size(){return this->size();}void Resize(int n){this->resize(n);}using std::vector<T>::operator=;};
template<class T>using TArray=Array<T>;
using BYTE=unsigned char;
bool demoplayback=false;
struct FTextureID {int id;bool Exists(){return id>=0;}int GetIndex(){return id;}};
struct FTexture {enum{TEX_Wall};bool resident=true;int loads=0,unloads=0;FTexture*target=nullptr;
 FTexture*GetRedirect(bool){return target?target:this;}
 void GetPixels(){if(target){target->GetPixels();return;}if(!resident){resident=true;++loads;}}
 void Unload(){if(resident){resident=false;++unloads;}}
};
struct FTextureManager {enum{TEXMAN_Overridable=1,TEXMAN_TryAny=2,TEXMAN_ReturnFirst=4,HIT_Wall=1};
 FTextureID CheckForTexture(int,int,int){return {-1};}
}TexMan;
Array<FTexture*> texes;
int NumTextures(){return texes.Size();}
FTexture*ByIndex(int i){return texes[i];}
std::vector<bool> hits;
struct Screen {void GetHitlist(BYTE*p){for(unsigned i=0;i<hits.size();++i)p[i]=hits[i];}}scr,*screen=&scr;
struct RendererType {void PrecacheTexture(FTexture*t,int hit){if(!t)return;if(hit)t->GetPixels();else t->Unload();}}renderer,*Renderer=&renderer;
struct Handle{bool valid=false;bool isValid(){return valid;}};
struct sfxinfo_t {
 enum{NO_LINK=0xffffffffu};bool bUsed=false,bPlayerReserve=false,bRandomHeader=false;unsigned link=NO_LINK;int lump=0;
 Handle data;int loads=0,unloads=0;
};
Array<sfxinfo_t>S_sfx;
struct SoundID {int id;void MarkUsed(){S_sfx[id].bUsed=true;}};
struct Info {Array<int>PrecacheTextures;Array<SoundID>PrecacheSounds;}info;
struct Level {Info*info;}level{&info};
struct FSoundChan {SoundID SoundID;FSoundChan*NextChan;};
FSoundChan *Channels=nullptr;
std::vector<int> actorSounds;
struct AActor {void MarkPrecacheSounds(){for(int i:actorSounds)S_sfx[i].bUsed=true;}}actor;
template<class T>struct TThinkerIterator {bool seen=false;T*Next(){if(seen)return nullptr;seen=true;return &actor;}};
bool GSnd=true;
sfxinfo_t*S_LoadSound(sfxinfo_t*s){
 if(s->data.valid)return s;
 for(unsigned i=1;i<S_sfx.Size();++i)if(S_sfx[i].data.valid&&S_sfx[i].link==sfxinfo_t::NO_LINK&&S_sfx[i].lump==s->lump){s->link=i;return &S_sfx[i];}
 s->data.valid=true;++s->loads;return s;
}
void S_UnloadSound(sfxinfo_t*s){if(s->data.valid){s->data.valid=false;++s->unloads;}}
void S_CacheSound(sfxinfo_t*);
void S_CacheRandomSound(sfxinfo_t*s){S_sfx[s->link].bUsed=true;S_CacheSound(&S_sfx[s->link]);}
std::unordered_set<FTexture*>decoded;
FTexture*shouldBeEvicted=nullptr;
void VitaDecodeMapTextures(const std::unordered_set<FTexture*>&needed){
 if(shouldBeEvicted)assert(!shouldBeEvicted->resident);
 decoded=needed;for(auto*t:needed)t->GetPixels();
}
void S_VitaDecodeMapSounds(){
 for(unsigned i=1;i<S_sfx.Size();++i)
  if(S_sfx[i].bUsed&&S_sfx[i].link==sfxinfo_t::NO_LINK)S_LoadSound(&S_sfx[i]);
}
"""
code+=cache+texture+sound+r"""
int main(){
 FTexture empty,wrapper,backing,unused,next;
 wrapper.target=&backing;
 texes={&empty,&wrapper,&backing,&unused,&next};hits={false,true,false,false,false};
 shouldBeEvicted=&unused;WarmTextures();
 assert(decoded.count(&backing)&&decoded.count(&wrapper)&&!decoded.count(&unused));
 assert(backing.resident&&backing.unloads==0&&!unused.resident);
 hits={false,false,false,false,true};shouldBeEvicted=&backing;WarmTextures();
 assert(!backing.resident&&next.resident&&next.loads==1);
 S_sfx.resize(6);for(int i=0;i<6;++i)S_sfx[i].lump=i;
 S_sfx[1].data.valid=true;S_sfx[2].link=1;S_sfx[3].data.valid=true;
 actorSounds={2};S_PrecacheLevel();
 assert(S_sfx[1].data.valid&&S_sfx[1].unloads==0&&!S_sfx[3].data.valid);
 assert(!S_sfx[4].data.valid); // unused effects are never eagerly loaded
 actorSounds.clear();FSoundChan playing{{2},nullptr};Channels=&playing;S_PrecacheLevel();
 assert(S_sfx[1].data.valid); // active alias target survives pre-decode eviction
 Channels=nullptr;S_sfx[4].bRandomHeader=true;S_sfx[4].link=1;actorSounds={4};S_PrecacheLevel();
 assert(S_sfx[1].data.valid); // random choices are resolved before eviction
 actorSounds={5};S_PrecacheLevel();
 assert(S_sfx[5].data.valid&&!S_sfx[1].data.valid);
 puts("PASS: stock-selected assets only, old-map eviction before decode, redirect backing preserved, aliases/random/playing sounds safe");
}
"""
# Avoid GCC's name/type collision in the fixture, not production code.
code=code.replace("SoundID SoundID;","struct SoundID SoundID;")
with tempfile.TemporaryDirectory(prefix="vita-map-cache-") as d:
 d=Path(d);(d/"test.cpp").write_text(code)
 subprocess.run(["g++","-std=c++17","-DZD_VITA","-fsanitize=address,undefined",str(d/"test.cpp"),"-o",str(d/"test")],check=True)
 subprocess.run([str(d/"test")],check=True)
