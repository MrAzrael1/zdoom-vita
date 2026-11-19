#!/usr/bin/env python3
"""Run audio worker sanitizer checks; optionally pass a private short Ogg path."""
from pathlib import Path
import os, subprocess, tempfile, sys
root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="vita-audio-threads-") as folder:
    p = Path(folder)
    flags = [
        "g++", "-std=c++17", "-O1", "-g", "-fno-rtti",
        "-Dstricmp=strcasecmp", "-Dstrnicmp=strncasecmp", "-include", "strings.h",
        "-Isrc", "-Isrc/sound", "-Izlib", "-Ibzip2",
        "-I" + os.environ.get("SDL2_INCLUDE", "/usr/local/vitasdk/arm-vita-eabi/include/SDL2"),
        "-fno-omit-frame-pointer", "-pthread",
        "tests/vita_sdl_audio_test.cpp", "src/sound/vita_vorbis.cpp",
    ]
    for name, sanitizer in [("memory", "address,undefined"), ("threads", "thread")]:
        exe = p / name
        subprocess.run(flags + ["-fsanitize=" + sanitizer, "-o", str(exe)], cwd=root, check=True)
        env = dict(os.environ, TSAN_OPTIONS="halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1")
        subprocess.run([str(exe), "--threaded"], cwd=root, env=env, check=True)
        if len(sys.argv) > 1:
            subprocess.run([str(exe), "--threaded-music", str(Path(sys.argv[1]).resolve())], cwd=root, env=env, check=True)
        if name == "memory":
            subprocess.run([str(exe)], cwd=root, env=env, check=True)
        print("PASS under " + sanitizer, flush=True)
