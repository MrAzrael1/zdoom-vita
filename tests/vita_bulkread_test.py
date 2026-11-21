"""Actual bulk-reader/decryption hook tests using synthetic WAD/ZIP resources."""
from pathlib import Path
import subprocess,tempfile
p=Path(__file__).resolve().parents[1]
def function(s,marker):
 a=s.index(marker);b=s.index("{",a);n=1;e=b+1
 while n:n+=(s[e]=="{")-(s[e]=="}");e+=1
 return s[a:e]
hook=function((p/"src/resourcefiles/resourcefile.cpp").read_text(),"bool FUncompressedLump::VitaGetRawInfo")
ziphook=function((p/"src/resourcefiles/file_zip.cpp").read_text(),"virtual bool VitaGetRawInfo")
shim=r"""
#pragma once
#include <vector>
#include <string>
#include <cstring>
#include <algorithm>
#include <stdexcept>
#include <cassert>
using BYTE=unsigned char;
enum {LUMPF_BLOODCRYPT=16,LUMPFZIP_NEEDFILESTART=128,METHOD_STORED=0,METHOD_DEFLATE=8};
struct FileReader {
 std::vector<BYTE> data;long pos=0;unsigned reads=0;bool fail=false;
 long GetLength(){return data.size();}
 void *GetBuffer(){return NULL;}
 long Seek(long p,int){if(p<0 || p>long(data.size()))return -1;pos=p;return 0;}
 long Read(void *out,long n){++reads;if(fail)throw std::runtime_error("read");n=std::min(n,long(data.size())-pos);memcpy(out,data.data()+pos,n);pos+=n;return n;}
};
struct FResourceFile {FileReader *Reader;};
struct FResourceLump {
 struct VitaRawInfo {FileReader *reader;long start,readSize,compressedSize;bool deflated,localHeader;};
 int Flags=0,LumpSize=0,Position=0;void *Cache=nullptr;FResourceFile *Owner=nullptr;
 std::vector<BYTE> normal;
 virtual ~FResourceLump(){}
 virtual bool VitaGetRawInfo(VitaRawInfo&){return false;}
};
struct FUncompressedLump:FResourceLump {bool VitaGetRawInfo(VitaRawInfo&);};
struct FZipLocalFileHeader {char bytes[30];};
struct FZipLump:FResourceLump {
 int GPFlags=0,Method=0,CompressedSize=0;
 struct Name {int Len(){return 4;}} FullName;
 ZIPHOOK
};
HOOK
struct WadsType {
 std::vector<FResourceLump*> lumps;int normalReads=0;
 FResourceLump *VitaGetLump(int n){return n>=0&&n<int(lumps.size())?lumps[n]:nullptr;}
 int LumpLength(int n){return lumps.at(n)->LumpSize;}
 void ReadLump(int n,void*out){++normalReads;auto *l=lumps.at(n);assert(int(l->normal.size())==l->LumpSize);memcpy(out,l->normal.data(),l->normal.size());}
};
extern WadsType Wads;
""".replace("ZIPHOOK",ziphook).replace("HOOK","inline "+hook)
code=r"""
#include "shim.h"
#include "vita_bulkread.h"
#include <zlib.h>
#include <cstdio>
#include <memory>
WadsType Wads;
std::vector<BYTE> Deflate(const std::vector<BYTE>&in){
 z_stream z={};assert(deflateInit2(&z,6,Z_DEFLATED,-MAX_WBITS,8,Z_DEFAULT_STRATEGY)==Z_OK);
 std::vector<BYTE> out(in.size()+128);z.next_in=(Bytef*)in.data();z.avail_in=in.size();z.next_out=out.data();z.avail_out=out.size();
 assert(deflate(&z,Z_FINISH)==Z_STREAM_END);out.resize(z.total_out);deflateEnd(&z);return out;
}
void Check(FVitaBulkReader &reader,unsigned index,const std::vector<BYTE>&expected){
 FVitaRawLump raw;reader.Fetch(index,raw);long n;std::unique_ptr<BYTE[]> data(I_VitaUnpackLump(raw,n));
 assert(data && n==long(expected.size()) && memcmp(data.get(),expected.data(),n)==0);
 delete[] raw.data;
}
int main(){
 FileReader source;FResourceFile owner{&source};
 std::vector<std::unique_ptr<FResourceLump>> owned;
 for(int i=0;i<10;++i){
  auto *l=new FUncompressedLump;l->Owner=&owner;l->Position=source.data.size();
  l->normal.assign(400,BYTE(i));l->LumpSize=400;
  source.data.insert(source.data.end(),l->normal.begin(),l->normal.end());
  Wads.lumps.push_back(l);owned.emplace_back(l);
 }
 {FVitaBulkReader bulk({0,1,2,3,4,5,6,7,8,9});
  for(unsigned i=0;i<10;++i)Check(bulk,i,Wads.lumps[i]->normal);
  assert(bulk.BulkReads()==1 && bulk.Fallbacks()==0);
 }
 // Encrypted RFF data must be fetched/decrypted through the normal reader.
 auto *crypt=static_cast<FUncompressedLump*>(Wads.lumps[0]);
 crypt->Flags=LUMPF_BLOODCRYPT;FResourceLump::VitaRawInfo info;
 assert(!crypt->VitaGetRawInfo(info));
 {FVitaBulkReader bulk({0});Check(bulk,0,crypt->normal);assert(bulk.Fallbacks()==1&&bulk.BulkReads()==0);}
 crypt->Flags=0;
 // Stored/deflated ZIP entries; excessive local-header extra data falls back.
 for(int variant=0;variant<4;++variant){
  auto *l=new FZipLump;l->Owner=&owner;l->Position=source.data.size();l->Flags=LUMPFZIP_NEEDFILESTART;
  l->normal.assign(2000,17+variant);l->LumpSize=l->normal.size();
  l->Method=variant==0?METHOD_STORED:METHOD_DEFLATE;
  auto packed=l->Method==METHOD_DEFLATE?Deflate(l->normal):l->normal;
  l->CompressedSize=packed.size();
  int extra=variant==2?2048:0;
  std::vector<BYTE> h(30+4+extra,0);memcpy(h.data(),"PK\3\4",4);
  h[26]=4;h[28]=extra&255;h[29]=extra>>8;
  if(variant==3)h[0]='Q'; // invalid local signature
  source.data.insert(source.data.end(),h.begin(),h.end());source.data.insert(source.data.end(),packed.begin(),packed.end());
  Wads.lumps.push_back(l);owned.emplace_back(l);
 }
 {FVitaBulkReader bulk({10,11,12,13});for(unsigned i=0;i<4;++i)Check(bulk,i,Wads.lumps[10+i]->normal);
  assert(bulk.BulkReads()>=1 && bulk.Fallbacks()>=1 && bulk.Fallbacks()<=2);}
 {FVitaBulkReader bulk({12});Check(bulk,0,Wads.lumps[12]->normal);assert(bulk.Fallbacks()==1);}
 auto *zip=static_cast<FZipLump*>(Wads.lumps[11]);zip->GPFlags=1;assert(!zip->VitaGetRawInfo(info));zip->GPFlags=0;
 // Invalid ranges are refused before pointer arithmetic/copy.
 auto *plain=static_cast<FUncompressedLump*>(Wads.lumps[1]);plain->Position=-1;
 {FVitaBulkReader bulk({1});Check(bulk,0,plain->normal);assert(bulk.Fallbacks()==1);}
 // Corrupt/truncated deflate never returns partial output as a successful decode.
 for(int trim:{1,3,6}){
  FVitaRawLump raw;auto bytes=Deflate(std::vector<BYTE>(2000,42));raw.size=bytes.size()-trim;
  raw.unpackedSize=2000;raw.deflated=true;raw.data=new BYTE[raw.size];memcpy(raw.data,bytes.data(),raw.size);
  long n;assert(!I_VitaUnpackLump(raw,n)&&n==0&&raw.data==NULL);
 }
 // Read exceptions leave caller-owned input cleanable.
 source.fail=true;
 try{FVitaBulkReader bulk({2});FVitaRawLump raw;bulk.Fetch(0,raw);assert(false);}
 catch(const std::runtime_error&){}
 puts("PASS: grouped WAD/ZIP reads, deflate, normal/decrypted RFF path, ZIP encryption fallback, long/invalid headers, bounds and corrupt deflate");
}
"""
with tempfile.TemporaryDirectory(prefix="vita-bulk-") as d:
 d=Path(d);(d/"resourcefiles").mkdir()
 (d/"shim.h").write_text(shim)
 for name in ["doomtype.h","w_wad.h","files.h","m_swap.h","resourcefiles/resourcefile.h"]:
  (d/name).write_text('#include "shim.h"\n')
 (d/"test.cpp").write_text(code)
 exe=d/"test"
 subprocess.run(["g++","-std=c++17","-O1","-g","-DZD_VITA","-fsanitize=address,undefined","-I"+str(d),"-Isrc/posix","-Izlib",
  str(d/"test.cpp"),"src/posix/vita_bulkread.cpp","build-host/zlib/libz.a","-o",str(exe)],cwd=p,check=True)
 subprocess.run([str(exe)],check=True)
