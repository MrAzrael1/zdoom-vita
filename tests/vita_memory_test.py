#!/usr/bin/env python3
"""Test the actual Vita memory report and build-time heap setting validation."""
from pathlib import Path
import re, subprocess, tempfile
root = Path(__file__).resolve().parents[1]
source = (root/"src/posix/sdl/i_main.cpp").read_text()
start = source.index("void I_VitaTraceMemory(")
end = source.index("\n}\n", start)+3
body = source[start:end]
fixture = r"""
#include <cassert>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
const int MiB = 1024*1024;
unsigned int _newlib_heap_size_user=256u*MiB;
struct mallinfo {int arena, uordblks;};
struct mallinfo mallinfo(){return {64*MiB,20*MiB};}
struct SceKernelFreeMemorySizeInfo {int size,size_user,size_cdram,size_phycont;};
int result=0,queries=0;
int sceKernelGetFreeMemorySize(SceKernelFreeMemorySizeInfo *info) {
 assert(info->size==sizeof(*info));++queries;
 info->size_user=90*MiB;info->size_cdram=64*MiB;info->size_phycont=8*MiB;
 return result;
}
std::string traceText;
void I_VitaTrace(const char *fmt,...) {
 char text[1024];va_list args;va_start(args,fmt);
 vsnprintf(text,sizeof(text),fmt,args);va_end(args);traceText=text;
}
"""
checks = r"""
int main() {
 I_VitaTraceMemory("at boot");assert(queries==1);
 assert(traceText.find("Memory at boot: heap used=20.0 arena=64.0 limit=256.0 MiB")!=std::string::npos);
 assert(traceText.find("system free main=90.0 cdram=64.0 phycont=8.0 MiB")!=std::string::npos);
 assert(traceText.back()=='\n');
 I_VitaTraceMemory(nullptr);assert(traceText.find("Memory: heap")!=std::string::npos);
 result=-5;I_VitaTraceMemory(nullptr);
 assert(traceText.find("system free unavailable (0xFFFFFFFB)")!=std::string::npos);
 assert(traceText.find("main=")==std::string::npos);
 assert(traceText.find("peak=")==std::string::npos);
 puts("PASS: allocator versus heap-limit reporting and failed system-memory query");
}
"""
with tempfile.TemporaryDirectory(prefix="vita-memory-test-") as folder:
    p=Path(folder);(p/"test.cpp").write_text(fixture+body+checks)
    subprocess.run(["g++","-std=c++17","-fsanitize=address,undefined",str(p/"test.cpp"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True)
    cmake=(root/"src/CMakeLists.txt").read_text()
    start=cmake.index("\tset( ZDOOM_VITA_HEAP_MB ")
    end=cmake.index("\tset_property( SOURCE posix/sdl/i_main.cpp",start)
    script=p/"heap.cmake";script.write_text(cmake[start:end])
    for value in ["128","192","256","0","-1","512","2.5","wrong","0256"]:
        run=subprocess.run(["cmake","-DZDOOM_VITA_HEAP_MB="+value,"-P",str(script)],capture_output=True,text=True)
        assert (run.returncode==0)==(value in ["128","192","256"]), (value,run.stdout,run.stderr)
    print("PASS: heap build setting accepts supported sizes and rejects invalid values")
