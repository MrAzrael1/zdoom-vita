"""Compile the actual loading pool with fault-injected SDL host threads."""
from pathlib import Path
import subprocess,tempfile,os
p=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="vita-loadpool-") as d:
 for sanitizer in ["address,undefined","thread"]:
  exe=Path(d)/sanitizer.replace(",","-")
  cmd=["g++","-std=c++17","-O1","-g","-DZD_VITA","-DVITA_LOADPOOL_HOST_TEST",
       "-Isrc","-I/usr/local/vitasdk/arm-vita-eabi/include/SDL2","-pthread",
       "-fno-omit-frame-pointer","-fsanitize="+sanitizer,
       "tests/vita_loadpool_test.cpp","src/posix/vita_loadpool.cpp","-o",str(exe)]
  subprocess.run(cmd,cwd=p,check=True)
  subprocess.run([str(exe)],cwd=p,check=True,env=dict(os.environ,TSAN_OPTIONS="halt_on_error=1",UBSAN_OPTIONS="halt_on_error=1"))
  print("PASS loading-pool "+sanitizer,flush=True)
