# ZDoom Vita v0.12.0 testing candidate

The official user readme is [README.txt](README.txt). This document covers building
and maintaining the port. The original ZDoom 2.8.1 checkpoint is cf9d745.

## Architecture

Vita uses SDL2, the software renderer, and a queued stereo PCM mixer. The display
is 960x544; the default internal framebuffer is 480x272. Vita Settings exposes
render size, FPS display, and rear-touch weapon switching. MIDI/MUS music uses
FluidSynth-lite with the bundled SoundFont. Configuration and launcher selections
are saved under ux0:data/zdoom-vita/.

The launcher scans user IWADs under iwad/ and mods/patches under pwad/, including
subfolders. Packaged IWADs are read directly from app0:/iwad/. Full DOOM.WAD hides
redundant DOOM1.WAD choices. Strife VOICES.WAD is hidden from the IWAD list and
autoloaded beside its IWAD, with user-folder fallbacks. DeHackEd/BEX patches are
passed as -deh rather than archives.

## Dependencies

The current build was verified with VitaSDK 2026.08 (GCC 15.2), installed Vita
SDL2, CMake, and native host code-generation tools. Do not assume these are
installed on another machine. ASM, FMOD, OpenAL, and GTK are disabled.

Build the pinned FluidSynth-lite dependency with:

    bash tools/build_vita_fluidsynth.sh build-deps

This verifies the upstream archive checksum and prints the required CMake
include/library arguments. It does not modify the installed SDK.

The cross build imports native lemon, re2c, zipdir, updaterevision, arithchk,
and qnan targets through ImportExecutables.cmake. A clean native generator
bootstrap was verified in WSL:

    cmake -S . -B build-host -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS=-std=gnu17 \
      -DCMAKE_CXX_FLAGS=-std=gnu++11 -DNO_ASM=ON -DNO_FMOD=ON \
      -DNO_OPENAL=ON -DNO_GTK=ON \
      -DSDL2_INCLUDE_DIR=/usr/local/vitasdk/arm-vita-eabi/include/SDL2 \
      -DSDL2_LIBRARY=/usr/local/vitasdk/arm-vita-eabi/lib/libSDL2.a
    cmake --build build-host --target lemon re2c zipdir updaterevision qnan -j4

Only native generators are built; SDK SDL paths satisfy configuration and are
not used to link these host utilities.

## Build in the existing WSL environment

    export VITASDK=/usr/local/vitasdk
    export PATH="$VITASDK/bin:$PATH"
    cmake -S . -B build-vita -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -DCMAKE_TOOLCHAIN_FILE="$VITASDK/share/vita.toolchain.cmake" \
      -DIMPORT_EXECUTABLES="$PWD/build-host/ImportExecutables.cmake" \
      -DCMAKE_BUILD_TYPE=Release \
      -DNO_ASM=ON -DNO_FMOD=ON -DNO_OPENAL=ON -DNO_GTK=ON -DNO_STRIP=ON \
      -DDYN_FLUIDSYNTH=OFF \
      -DFLUIDSYNTH_INCLUDE_DIR="$PWD/build-deps/fluidsynth-lite-918f2107ea72c2765c29d9ee6f78d19b36374ed8/include" \
      -DFLUIDSYNTH_LIBRARIES="$PWD/build-deps/fluidsynth-lite-918f2107ea72c2765c29d9ee6f78d19b36374ed8/libfluidsynth.a" \
      -DZDOOM_VITA_BUNDLED_IWAD_DIR="$PWD/build-vita" \
      -DZDOOM_VITA_TEST_SOUNDFONT="$PWD/build-vita/gzdoom.sf2" \
      -DZDOOM_VITA_VERSION=00.12
    cmake --build build-vita --target zdoom.vpk-vpk -j4

Supply DOOM1.WAD, freedoom1.wad, and freedoom2.wad in ZDOOM_VITA_BUNDLED_IWAD_DIR.
Supply gzdoom.sf2 through ZDOOM_VITA_TEST_SOUNDFONT; it is currently packaged
as app0:/gm.sf2. These inputs are not stored in Git. The VPK includes README.txt.
The engine reports 2.8.1V; the local test version is v0.12.0. Vita APP_VER uses 00.12.
The linker fragment reserves space for Vita executable metadata.

## Assets and verification

The supplied DooM.ttf was rasterized offline into zdoom-vita-launcher-font.bin.
Regenerate it with tools/build_vita_launcher_font.py and host libfreetype.
ZDOOM_VITA_DOOM_FONT=OFF restores the original launcher font.
tools/vita_icon_indexed.py creates the required indexed-color Vita icon.

Tests in tests/ cover launcher scanning/handoff, input, configuration writing,
PCM mixing, and MIDI synthesis. They are maintained tests, not release artifacts.
Launcher tests use actual implementation with native API/SDL stubs and ASan/UBSan.
Real Vita testing remains necessary for graphics and audio behavior.
Preserve upstream copyright and license notices in the bundled libraries.

## v0.11.0

Selecting HEXDD.WAD locates the full HEXEN.WAD in the scanned IWAD catalog,
preferring the same folder, then the user IWAD root, then other subfolders.
The launcher passes the base path using -vita-base-iwad. The engine validates
the required game type and uses its existing Required/preload behavior, loading
Hexen before Deathkings while preserving Deathkings' game identity.
Hexen remains visible. Missing Hexen prevents launch and shows an explanation.

Launcher wording now uses "IWADS: UX0:data/zdoom-vita/iwad",
"MODS - SELECT LOAD ORDER", and "CIRCLE EXIT".

The former /tmp build folders were cleared externally. Current native tools,
dependency sources, and Vita build are in ignored build-host/, build-deps/, and
build-vita/ under the repository. The bundled IWADs and SoundFont were recovered
unchanged from the existing private v0.10.0 release. Host tools were bootstrapped
with CMAKE_POLICY_VERSION_MINIMUM=3.5, CMAKE_C_FLAGS=-std=gnu17 and
CMAKE_CXX_FLAGS=-std=gnu++11. lemon, re2c, zipdir, updaterevision, arithchk, and qnan are
built there; SDL2 include/library paths point at VitaSDK to satisfy configuration.

The user confirmed successful hardware testing and authorized publication of
v0.11.0. Launcher regression tests, engine dependency tests, and VPK integrity
checks passed.

## v0.12.0 testing candidate (unpublished)

The launcher now has IWADs, Mods, and Configs tabs. Select mods in the desired
order, open Configs, and press Cross on "Save current modlist". The Vita keyboard
uses the title "Set a name". Names keep only ASCII letters, digits, spaces, and underscores
(up to 64 characters); duplicate names are rejected without overwriting files.

Configs are plaintext files in ux0:data/zdoom-vita/configs. Selecting a saved
config applies its ordered modlist while preserving the current IWAD. A config
allows eight archives (WAD/PK3, including the existing PK7/ZIP formats) and one
DEH/BEX patch. Missing files, duplicates, and excessive file counts are rejected
without changing the current selection. An empty config clears selected mods.
Example format:

    # ZDoom Vita modlist v1
    mod=mods/example.pk3
    mod=balance.deh

Press Select anywhere in the launcher to edit extra launch arguments using the
native keyboard. Arguments support single or double quoted values, are appended
after the launcher-selected file arguments, and are remembered in launcher.cfg
when starting the game. They are passed directly to ZDoom without a shell.
Example: -skill 4 -warp 01 +name "Vita Player".
Use the IWAD tab to choose the game; the launcher's -iwad remains the first one.

Host regression tests cover saved mod order, multiple configs, naming, collision
protection, limits, missing files, keyboard cancellation, argument parsing and
persistence. Native keyboard presentation, three-tab layout, and launch behavior
remain subject to testing on real Vita hardware before publication.

### v0.12.0 second testing pass

Square deletes the highlighted saved config on the Configs tab. It does nothing
on the other tabs or on the save-new-config row. Deleting a saved config keeps
the currently selected mods. Start and the touchscreen Start Game button launch
the game. Config names support internal spaces; surrounding spaces are trimmed
and blank names are rejected. Existing configs remain compatible.

HUD investigation: HUD Options already includes Stretch status bar (st_scale)
and Stretch Fullscreen HUD (hud_scale). Both are boolean switches in ZDoom
2.8.1. SBARINFO mod scripts can force scaling in DSBarInfo::Draw, overriding
these preferences. Continuous custom HUD scaling would require changes to both
the fullscreen script coordinate/scale calculations and status bar positioning;
changing only the global display scale would also affect gameplay rendering.
A representative affected mod is needed to choose and verify the correct path.

### v0.12.0 HUD scaling test pass

Vita Settings now includes HUD scale (%) from 25 to 150 in steps of 5.
Default 100 preserves the previous rendering. The archived vita_hudscale
setting is independent of render resolution and the existing stretch switches.

The multiplier is applied in shared SBARINFO graphics/text drawing, including
forced scaling, clipping for bars, relative-center positioning and normal
statusbar-coordinate layouts. Built-in fullscreen elements using DTA_HUDRules
also receive the multiplier. The classic native status bar, crosshair, menus,
weapon sprites and messages rendered through other paths retain their existing
controls; this first implementation is not a blanket scale of every 2D layer.

GMOTA's SBARINFO was inspected as a test case: its 1024x768 layout forces
fullscreen scaling for both normal and fullscreen HUD states. There is no
mod-name detection, embedded mod config or bundled mod content.
tests/vita_hud_scale_test.py compiles the actual DrawGraphic/DrawString methods
against a recording canvas and checks anchored geometry, text, clipped bars,
independent stretching and statusbar layout under address/undefined sanitizers.
Hardware testing is required for appearance and usability.

### v0.12.0 fourth testing pass

The HUD size slider is also at the bottom of the stock HUD Options menu; both
entries use vita_hudscale. The explanatory text below the slider was removed.
SDL sound playback now respects snd_pitched, matching the original FMOD/OpenAL
backends. With randomization off, sound effects use their original sample rate;
with it on, the engine-provided pitch multiplier is applied. StartSound3D shares
the same playback path. The PCM mixer regression fixture covers both settings.

### v0.12.0 fifth testing pass

New configs use plaintext v2 with an iwad= field,
saving the selected IWAD alongside mods. Loading validates all files and the
IWAD before applying either; legacy modlist-only configs retain the current
IWAD. Selecting the active config again disables it and clears selected mods.
The active config name is persisted in launcher.cfg.

Mods displays direct child folders/files instead of flattening every subfolder.
Cross opens folders; holding Cross for 550 ms toggles the entire folder into
the ordered -file list, without entering it on release. Circle goes up a folder.
Folder entries are saved in configs and count toward the eight archive entries;
the one DEH/BEX entry limit does not inspect patches embedded inside archives
or folders. Catalog safety limits are 512 entries and 16 folder levels.
Host tests cover nested navigation, physical tap/hold/release, folder arguments,
IWAD restoration, active-config persistence/disable and backward compatibility.
Hardware testing remains required before publication.

### v0.12.0 sixth testing pass

Launcher footer: DPAD BROWSE  L/R CHANGE TAB  SELECT ARGS  START LAUNCH.
Mods instruction: X SELECT O BACK - HOLD X LOAD FOLDER.
Launcher instructions refer to X. Saving with an existing config name replaces
the IWAD and complete mod list, removing stale entries. A temporary write and
backup rename preserve the old file on replacement failure. Regression tests
cover successful overwrites, stale-entry removal and failed-rename rollback.

### v0.12.0 seventh testing pass

The Mods X/O instruction line is 95% of its previous font size.
Configs uses a left selection panel and right read-only details panel showing
the highlighted config's IWAD and ordered WAD/PK3/DEH/BEX/folder entries.
Highlighting the save row previews the current selection. Legacy configs label
the current IWAD explicitly. File reads are cached until focus or saved content
changes. Touches in the details panel do not activate config selection.

### v0.12.0 eighth testing pass

Every launcher startup sanitizes previous selections: selected mods (including
nested files), folders, active config and manual launch arguments are cleared.
Only the last valid IWAD is restored. This reset is also written to launcher.cfg
before interaction, so cancelling does not retain stale mod selections.
Named configs remain on disk and can be loaded explicitly each session.
Tests cover nested-file and whole-folder reset, explicit config activation,
same-session config/folder toggling, and stale -file argument removal.

### v0.12.0 ninth testing pass

Launcher banner includes 0.12.0. Vita config archiving now preserves live
normal and double-click binding tables around ArchiveGameData. The original
custom-key serializer marks matching actions and removes them from the live
tables; this was safe only for shutdown and broke repeated Vita autosaves.
The temporary state is restored after serialization, including exceptional
exit, while retaining the original per-mod section layout in zdoom.ini.

The inspected brutalv20b.pk3 defines Reload as reloader and Toss Grenade as
grenadetoss in BrutalDoomActions. Its BrutalDoomAdvMoves section contains roll
left/right actions. Correct entries for Square/Triangle in this specific file:

    [Doom.BrutalDoomActions.Bindings]
    pad_x=reloader
    pad_y=grenadetoss

Vita's physical X button uses pad_a; pad_x is Square and pad_y is Triangle.
No Brutal Doom content or special-case configuration is bundled.

### v0.12.0 tenth testing pass

Vita SDL sound effects now support Ogg Vorbis through a pinned stb_vorbis decoder.
Compressed effects are decoded once into the existing PCM cache, retaining
their sample rate and channel count; the mixer resamples during normal playback.
This is general format support without mod-name handling or converted mod assets.
WAV and original Doom PCM loading retain their existing paths.

Brutal Doom v20b's DSRIFLE, CHGNSHOT and DSRLAUN firing effects are Vorbis data,
which SDL_LoadWAV cannot load. tests/vita_ogg_audio_test.py accepts a private
mod path, extracts Ogg samples into a temporary folder and exercises the actual
SDL loader and mixer. All 203 supplied Ogg effects decode successfully; targeted
weapon effects produce non-silent PCM. Existing mixer regressions also pass.
Decoder source/commit/hash and full licensing are in src/thirdparty; the VPK
includes its license notice. No supplied mod data is bundled.
This addition covers Vorbis sound effects; compressed music playback and other
compressed codecs remain separate work.

### v0.12.0 eleventh testing pass: explosion profiling

Inspection of the private Brutal Doom v20b effects shows Rocket2's death state
spawns 27 ExplosionParticleHeavy, nine ExplosionParticleVeryFast, five flames
and five smoke actors, plus flares, crater detectors and other effects.
Further child spawns and grenade effects increase the workload. These are
DECORATE actors, not simply the engine's native particle pool.

Existing vita_profile logs now include time inside DThinker::RunThinkers,
sprite sorting and sprite drawing. Each five-second window retains the slowest
frame's stage breakdown, counts frames exceeding 33.3ms and reports average/peak
sprite draw passes. 3D-floor rendering may draw a sprite more than once, so
these counts are passes rather than unique actors. Timings overlap: thinkers
are included in game, and sprite sort/draw are included in render/display.
They must not be summed as independent frame costs. Sprite draw includes
clipping and any masked wall drawing performed there, not just blending.

No visual quality, actor behavior or resolution is changed. Test at 500MHz
with the same map/view: idle, a first explosion, then repeated explosions.
Enable vita_profile true in the console if the saved setting disabled it.
Retrieve the trace after at least five seconds following the final explosion.
Use stage evidence to choose between blend/overdraw, thinker and asset-cache
optimizations; no hardware FPS improvement is claimed for this diagnostic pass.
tests/vita_perf_test.py verifies worst-frame capture, reporting/window reset,
slow-frame counts and disable/re-enable behavior with a deterministic clock.

### v0.12.0 twelfth testing pass: PNG conversion candidate

The supplied pass11 hardware trace contains a 299.71ms gameplay frame:
108.39ms in thinkers, 135.82ms in sprite drawing, 0.07ms sorting.
A later 130.76ms frame contains 21.35ms thinkers and 64.51ms sprites.
Sorting is negligible. Startup/map loads and native keyboard periods are
excluded from gameplay conclusions. Stage times overlap, including audio
calls inside game/display, and must not be summed.

Vita RGB/RGBA/grayscale-alpha PNG palette conversion now reads source pixels
sequentially, shrinking the existing decoded buffer in place before using
the existing byte transpose. It allocates no additional memory and changes
neither RGB32k lookup nor the 128 alpha cutoff. Upstream conversion remains
the non-Vita path. Sanitized tests compare actual source implementations
across 420 format/dimension/transparency combinations, including keyed RGB
transparency, grayscale mapping, odd dimensions and alpha values 127/128.

PNG MakeTexture and compressed/WAV sound loading now have scope timers.
Asset decode lines show five-second averages and the slowest frame's decode
costs. They nest inside existing stages; no per-asset logging is added.
Fixed profiling log newline escaping from pass11.
This is a first-use conversion candidate, not a demonstrated solution to
ongoing effect overdraw or actor cost. Hardware validation remains required:
same map, view, resolution and 500MHz; first rocket/grenade then repeated shots,
with menus/keyboard closed during the measured periods.

### v0.12.0 thirteenth testing pass: bounded map-load prefetch

Pass12 hardware trace confirms first-use decoding is a major explosion hitch:
a 370.04ms gameplay frame includes 149.85ms PNG creation and 137.63ms sound
decoding. These overlap render/game stages; they are not additional costs.
Warm periods contain zero decoding and substantially lower frame times.
Different play sequences mean pass11/pass12 are not a controlled speed comparison.

vita_precacheeffects is archived and defaults true; exposed as Preload effects
in Vita Settings. It applies on map load, within the existing precache path.
The stock precache variable must also be enabled. It does not preload all mod
assets: Brutal v20b alone contains about 66MiB of decoded PNG sprite pixels.

After stock texture precaching, collect state sprite frames from actor classes
whose default render style is non-normal, without matching names or mod files.
Skip textures already covered by the stock hitlist, deduplicate texture IDs,
and load only pixels under a 32MiB pixel budget. Span creation remains lazy.
After stock sound cleanup, load additional concrete sounds (not random headers,
player placeholders, aliases or existing PCM). Limit source assets to 1MiB and
retained PCM to a conservative 16MiB budget, calculated at four bytes/frame.
Unload newly decoded overflow entries; preserve already cached sounds.
Object metadata, later sprite spans, decode scratch and ordinary caches are
outside these supplemental budgets. Assets not selected or beyond limits
remain available through the ordinary lazy loader. No damage, state timing,
effect density, resolution, MIDI settings or mod content is changed.
This targets first-use hitches; ongoing overdraw/thinker cost is unchanged.

tests/vita_preload_test.py runs extracted actual loops under ASan/UBSan:
style selection, repeated frame IDs, invalid sprite indices, existing hitlist,
exact/exceeded budgets, failed sounds, random/alias/player/oversized exclusions,
cache retention and disabled behavior. Hardware test should compare first and
repeated explosions after loading a map with Preload effects enabled; optionally
disable and reload the same map to compare. Read Preload count/budget lines and
Asset decode lines in boot-trace.log. Longer map loading is expected.

### v0.12.0 fourteenth testing pass: preload coverage and admission

Pass13 trace shows 1019 effect sprite textures (6651KiB) preloaded without
hitting the pixel budget, but sound preload filled 16378KiB with 132 concrete
sounds and skipped 254. The prior decode-then-reject policy wasted loading
time. Map load reached 18.19s, including 8.30s sound decode. Gameplay still
contains a 120.56ms sound decode and 51.28ms PNG load in separate slow frames.
A 22.7FPS effects-heavy window confirms ongoing workload also matters.
Different scenes are not a controlled before/after benchmark.

Preload candidates now prioritize later resource files (mods/overrides) and
smaller source effects within each file, before unused earlier-file sounds.
A metadata-only Vorbis probe reads duration/channels before PCM decoding and
reserves four bytes/frame (conservative for mono). Raw/DMX reserve a conservative
four bytes/source byte; WAV reserves sixteen bytes/source byte. Unknown/oversized
assets remain lazy. These admission estimates are checked before S_LoadSound,
with a final post-decode budget guard for malformed metadata. Resource reads
and decoder header setup still cost time; rejected Ogg samples are not fully
decoded then discarded. Supplemental budgets remain 32MiB pixel/16MiB PCM.

Sprite collection now includes default projectile and NOINTERACTION flags as
well as non-normal styles, and walks ancestor-owned states for each selected
class. It still deduplicates texture IDs and preserves the normal level hitlist.
There are no mod-specific names, effect removals, simulation changes or quality
reductions. Pending hardware check: map loading duration, Preload counts,
first/repeated explosions with console closed, Asset decode and warm FPS.

ASan/UBSan preload tests cover inherited projectile states and reject PCM budget
overflow before loading. All 203 supplied Vorbis assets pass the metadata budget
check against actual decoded lengths, and existing mixer regressions pass.

### v0.12.0 fifteenth testing pass: warm audio cost

Pass14 hardware trace: sprite preload increased from 1019/6651KiB to
3972/15832KiB; sound preload increased from 132 to 227 entries at the same
16MiB conservative PCM budget. Sound decode during map loading fell from
8.30s to 2.61s, but PNG preload rose from 2.60s to 8.54s. Total map-load frame
rose from 18.19s to 22.62s; broader coverage costs time. These are individual
observations, not controlled benchmarks. Heavy windows report 30.1-32.1FPS
and 86-104ms worst frames, with sound decoding zero. Warm worst frames still
show 40-49ms audio timing; renderer and thinkers remain significant too.

PCMStream now caches its fixed sample-rate/output-rate step instead of
recomputing it per output sample. Effect mixing hoists sample frame bounds,
channel count, buffer pointer and resampling step per voice/block, and keeps
the playback position local until the block finishes. Float gain arithmetic
order, loop semantics, mono/stereo handling, rates, 32 voices and MIDI settings
are unchanged. Existing mixer tests (including end-position callbacks, loops,
pitch toggle, stream lifetime, pause and gain) and 203 actual Vorbis effects pass.

Audio work trace lines report effect-mixing time and stream/synth callback
time, both as averages and for the worst frame. These nest inside Audio and
potentially Game/Display; do not sum overlapping stages. Synth timing includes
all PCM stream callbacks, not just FluidSynth. It does not include stream
sample conversion/resampling, which remains within Audio.
This is a modest hot-loop candidate plus profiling, not a claimed hardware
speedup or a map-loading speed fix. Test explosions at the same clock/map/view
with menus closed, and retain the new Audio work lines in boot-trace.log.

### v0.12.0 pass16: restore Vita Settings after mod menus

Menu finalization now checks the final OptionsMenu after all MENUDEF lumps have loaded and appends the Vita Settings link when missing. Existing stock links are retained without duplicates; mod controls remain intact. Both option-menu and list-menu descriptors are supported. Brutal Doom v20 replaces OptionsMenu completely and reproduces the missing-link cause.

Regression checks exercise missing/existing links, repeated finalization, mod-control preservation and list-menu placement. Hardware menu testing remains required. Further renderer/audio optimization is deferred to v0.13.0.

Profiling writes five trace lines about every five seconds, with synchronous open/write/close per line, and adds stage timing calls while enabled. Use vita_profile false for normal play; this archived setting disables performance instrumentation/reports, but not startup/error/config-save logs. Its overhead has not been measured on hardware.

### v0.12.0 pass17: launcher logging option

Added Options as the fourth launcher tab with a persistent Verbose Logging toggle, keyboard/controller/front-touch controls and default Off. The saved launcher choice applies after global engine CVars load so old profiling settings cannot override it. vita_profile also defaults false for launches that bypass the launcher. Console changes still work during play; the launcher choice is applied again next launcher run. Host launcher regression checks cover default-off behavior, saved On/Off, tab navigation and touch under AddressSanitizer/UndefinedBehaviorSanitizer. Hardware UI testing remains pending.

### v0.12.0 pass18: engine startup messages on screen

A temporary SDL display shows text received from I_PrintStr after the existing color-code stripping, independently of vita_profile. Vita trace output is not routed to this screen. It uses the launcher fixed-width fallback glyphs, wraps at 76 characters, retains 23 lines, joins fragmented print calls and limits redraws to 10 Hz. No progress percentage is invented. The temporary renderer and window are released before the engine SDL framebuffer creates its window; exception paths also release them. This display covers pre-framebuffer initialization; it is not a replacement for the engine loading screen after graphics take over. No extra diagnostic messages are added to the display.

Accepting valid launch arguments now clears the notice instead of substituting ARGS text for the normal IWAD/mod folder header. Argument parsing and handoff are unchanged. The host launcher harness passes fragment/wrap/scroll and cleanup regression checks under sanitizers, along with previous launcher tests. Vita build and VPK archive checks pass; real-device startup and graphics handoff still need testing.

### v0.12.0 pass19: native graphical startup experiment

Vita startup now adapts ZDoom 2.8.1 Windows startup content rather than native window controls. The original VGA ROM font draws the basic console, mod/IWAD title colors and real progress. Heretic uses the LOADING text/attributes and status/thermometer positions; Hexen decodes STARTUP planar artwork and packed NOTCH/NETNOTCH graphics; Strife crops STARTUP0 and animates original STRTP*/STRTLZ*/STRTBOT overlays. Game/default/explicit startup styles and -nostartup are honored. Missing/invalid graphical assets fall back to the console, and missing VGA font preserves the earlier scrolling display. Only original engine messages are routed here; tracing remains separate.

Hexen starts its orb song or the selected custom startup song, plays StartupTick and network-notch effects through the existing engine sound backend. Custom startup songs are also used with other styles when supplied. Audio is pumped at progress/status/message events; long startup operations without these events can still starve the queued mixer. Smooth continuous audio during all loading phases has not been established. No second audio device or unsafe background mixer was introduced. Startup-owned music stops on screen destruction; the engine retains its normal startup-done sound.

SDL texture presentation preserves artwork aspect ratio at 960x544 with black margins. Display refreshes are bounded except explicit status/final updates. Startup graphics close before engine framebuffer construction. Sanitizer tests cover actual adapter code with deterministic assets/audio hooks for all styles, invalid/missing resources, music ownership, planar/nibble ordering, progress bounds, clipping and launcher image presentation. Vita build/archive integrity checks pass. Real IWAD art/audio behavior requires hardware testing; Heretic text blink and multiplayer behavior are not fully reproduced/tested. Pass18 VPK is retained as the rollback candidate. No publication or version-number increase beyond v0.12.0.

### v0.12.0 pass21: classic Doom console commands

Added Vita-only missing classic Doom command spellings in m_cheat.cpp, routing to existing CHT handlers via DEM_GENERICCHEAT packets. Existing iddqd/idclev/idmus and idmypos CVar are not duplicated. iddt cycles am_cheat from the console; idbehold prints the original prompt plus command spellings. Permission and level-state guards prevent scheduling new gameplay cheats outside a level. Host sanitizer checks cover rejection gates, packet encoding, automap cycling and duplicate registration; Vita build/VPK checks pass. Actual inventory/power-up behavior remains the engine implementation and requires hardware confirmation.

### v0.12.0 pass22: directory audit and full-width console

Audited Selection::Arguments, FDirectory traversal, CheckEmbedded and FWadCollection::AddFile. Launcher folder handoff already matched upstream unpacked archive semantics. Nested ZIP/PK3 recognition is commented out in upstream CheckEmbedded; preserve this behavior rather than inventing a batch loader. Root WADs are embedded; namespaces/filtering/postprocess ordering remain the engine implementation.

Vita directory traversal now checks stat return values before using the structure, skips non-regular files, and preserves already-found resources when a child directory cannot be opened. Empty directories skip PostProcessArchive to avoid indexing an empty lump array. Regression tests run the real traversal/Open/CheckEmbedded code against nested resources, WAD/PK3 names, missing paths, a dangling link, a FIFO, a simulated unreadable child and an empty folder under sanitizers.

Startup image presentation gains an explicit full-width mode for the basic console: its 640x400 source now fills 960x544. Special art remains aspect preserved. Existing startup/launcher sanitizer tests verify full-width edge coverage and art borders. Vita build and VPK checks passed; hardware layout confirmation remains pending.


### Post-v0.12.0 testing: digital music and larger configs

Implemented OpenStream for Ogg Vorbis and MP3 using existing stb_vorbis and
pinned CC0 minimp3. FileReader ownership includes failure paths; readers may
represent a WAD lump or a PK3 entry. One compressed song (maximum 64 MiB) stays
in memory; decoded PCM is bounded to 2048 frames. Decoding runs in the existing
game-thread mixer, never SDL's audio thread. This is incremental PCM decoding,
not asynchronous disk streaming. Existing queued-audio starvation under long
game-thread stalls remains possible. Mono/stereo sample rates up to 192 kHz
use the existing resampling path. Looping fills across EOF without zero padding;
non-looping final blocks retain their actual length. Pause, stop, restart,
volume and position seeking use the standard SoundStream interface.

Removed the eight-archive config validation and nine-entry text parser cap.
The launcher file catalog no longer stops at 512 entries. Ordered WAD/PK3/
folder lists now have no fixed count cap; memory and the engine still impose
practical limits. One explicit DEH/BEX patch, duplicate detection and the
16-level directory traversal guard remain. Existing configs remain readable.

Host regressions cover 600-entry config roundtrip and arguments, incremental
decoding of all 80 privately supplied DoomMetal tracks (78 Vorbis, two MP3),
mixer integration, rate conversion, EOF, short loops, pause and seeking.
Private music fixtures are not packaged. Hardware testing is still required.


### v0.13.0 pass01: texture initialization timing and bounded startup redraw

Begins 0.13.0 testing, retaining the previous digital-music and unlimited-config
work. Texture initialization now collects startup-only timings independently of
vita_profile. It writes one batched [Vita] TexInit report after measured work:
total, registration stages, nested probe open/identify costs, and eight slowest
archives and texture probes. Candidate payload sizes describe the lengths of
probed resources, not bytes actually read. Nested probe times overlap stage
totals and must not be added to them. The bounded probe timer is inactive during
normal gameplay; no per-texture logging occurs. No texture formats, lookup
ordering or registration rules changed in this pass.

The native startup adapter previously rebuilt the whole VGA bitmap on every
Progress/Print call, even when presentation was throttled. Console composition
now happens only when a frame is presented (at most 10 Hz except explicit status
and first-completion updates). Repeated progress beyond the estimated maximum
no longer forces every frame. The launcher Startup Console Off choice also skips
native bitmap composition and progress artwork updates; audio pumping remains.
This corrects a source of overhead, not proof of the remaining Texman bottleneck.

Regression tests cover frozen-clock progress floods, completion floods, hidden
startup presentation, original startup art/audio, bounded timing reports and
launcher persistence. Collect boot-trace.log using the same problematic load
order, Vita clock and storage for comparisons. Verbose Logging can remain Off.
Nothing in this testing pass is published.

### v0.13.0 pass02: cached image probes and bounded patch identification

Hardware pass01 report: Texman.Init 40,791 ms, with 29,666 ms nested format
identification and 7,876 ms reader opening. Sprites took 15,717 ms and loose
graphics 21,663 ms. Slowest individual probes included sound resources.
These are startup costs, not a measurement of game rendering performance.

Vita image probes now use a short-lived 4096-byte reader prefix. Repeated format
header reads/seeks use that prefix; reads beyond it fall back to the same
underlying lump. Complete lump length, seek origin and read position semantics
are retained. Cached PK3 entries avoid prefix copying. The cache is discarded
when each texture probe finishes; it is not a persistent texture cache.

The Vita Doom-patch validator now reads only the eight-byte header followed by
the bounded column-offset table (at most 8192 bytes). It retains the original
dimensions, bounds and gap-at-start checks, with explicit rejection of truncated
directories. Pixel data is not part of this format check and is still decoded
normally when needed. Native non-Vita patch recognition remains unchanged.
Format order, texture override order and graphics lookup rules are unchanged.

ASan/UBSan differential tests cover 11,240 recognition cases from randomized data,
shareware/Freedoom, AUGER;ZENITH and the private music WAD. Reader tests cover
cached and fallback reads, relative/end seeks, overflow rejection and repeated
header probes without new source reads. The music-WAD patch-check fixture reads
205,159,811 bytes with the old checker versus 327,680 with the cached checker;
this is a host I/O-count comparison, not a measured Vita speedup. New TexInit
reports use actual line breaks. Hardware timing comparison is required.

### v0.13.0 pass03: optional sprite and midtexture distance culling

Added archived vita_distanceculling=false and vita_culldistance=4096, clamped to
512..16384. Vita Settings exposes the toggle and a 256-unit slider. This first
pass deliberately retains opaque world geometry and its visibility processing.

Actor culling occurs in R_ProjectSprite after position interpolation, before
texture selection and sprite projection. The point check uses current render
viewx/y/z and actor radius; it does not alter thinkers, scripts, collision,
particles, weapon/HUD sprites or map data. Camera coordinates also follow
renderer portal/mirror views. Large custom art can still visibly pop at a cutoff.

Masked-midtexture culling uses the nearest point on the segment's XY bounding
box, not its endpoint distances. This conservatively retains diagonal/long
segments passing near the view. Culled ranges still finish render-style state
and consume/restore sprite clipping through the original clearfog path. Fog
boundaries and fake-wall rendering keep their original paths. Opaque walls,
planes, BSP traversal and gameplay remain unchanged. No speedup is claimed
before hardware measurements; maps dominated by solid geometry or thinkers may
gain little from this feature.

ASan/UBSan tests check exact boundaries, radius allowance, full fixed-coordinate
extremes, 100000 conservative random cases, the actual CVAR clamp body and
extracted masked-range cleanup branches including fog/3D-floor restoration.
Vita menu restoration tests pass. Compare the same AUGER;ZENITH view at Off,
4096 and 2048 with the same resolution and clock. The pass02 loading fixes and
earlier music/config work are retained. This testing build is not published.

### v0.13.0 pass04: verify culling and locate remaining frame cost

The supplied pass03 AUGER;ZENITH log contains no gameplay Perf reports, so it
cannot establish whether culling was enabled or quantify its effect. Added
one Cull settings trace on first frame and subsequent toggle/range changes,
independent of Verbose Logging. Detailed per-frame accumulators remain gated
by vita_profile; no per-sprite trace output is written.

Verbose reports now include sprite candidates checked/rejected and masked-range
passes checked/rejected per frame. These are projection candidates/render
passes, not unique visible actors/walls: some rejected actors would also fail
later frustum tests. Compare with the existing final sprite-pass count and
timings. Toggle/range changes discard the partial profiling window, preventing
mixed culling settings within one report. Existing disabled-profile resets also
clear culling counters.

Added walls/BSP, planes/skies and masked-render scope timings around the main and
mirror render entry calls. These are nested measurements and may overlap with
sprite/sky/portal work; do not add them to total render time. Culling behavior
and range settings are otherwise unchanged from pass03.

ASan/UBSan tests verify count averages, report/reset behavior, setting changes
without verbose profiling, distance bounds and fog/3D-floor cleanup. For a Vita
comparison enable Launcher Options > Verbose Logging, use the same render size
and clock, remain at the same map position/view for 15 seconds with culling Off,
then at 2048 and 512. Close the options menu during each observation. Supply
boot-trace.log afterward. No automatic performance gain is claimed.

### v0.13.0 pass05: experimental opaque world boundaries; always-on startup

Added archived vita_worldculling=false, exposed as World distance limit in
Vita Settings. It uses the existing shared range and conservative segment
bounding-box test, independently of the older distance-culling toggle.

For eligible far segments, R_AddLine temporarily presents a NULL render back
sector and a scoped VitaFarWall flag. R_NewWall marks plane extents as usual
but skips texture/light preparation; R_RenderSegLoop fills only the clipped
wall band with palette black and closes its columns. The existing solidseg
clip path can then reject geometry behind the cap. Sprite clipping uses the
ordinary one-sided drawseg silhouette. Decals are omitted on caps. No linedef,
sector or collision data is modified. Scoped state is restored on early exit
and exceptions. Disabling this option restores the normal rendering paths.

Boundary creation is restricted to the main view, fake3D==0, non-special static
linedefs and sectors without heightsec or 3D floors. Mirrors, skyboxes and
polyobjects retain normal behavior. Existing long segments may extend beyond
the range. Near floor/ceiling planes still rasterize to the chosen wall boundary;
this is geometry-aligned occlusion, not exact distance-plane clipping or fog.

World On also filters distant sprites and midtextures. Profiling logs world
state and line-candidate caps alongside existing counts, and resets a window
when the world toggle changes. Candidate caps can be subsequently rejected by
normal screen occlusion and are not unique visible walls. Hardware tests must
assess dark-boundary appearance, clipping and frame time, especially slopes,
sector transitions and custom maps. No performance gain is claimed yet.

Removed the Startup Console launcher option, persistence key and runtime gate.
The native startup renderer and pass01 redraw fixes remain. A legacy saved Off
value no longer suppresses startup presentation. Tests cover the old-key
migration, single-row Options tab, boundary eligibility, nested/exception state
restoration, clipped pixel writes and retained floor/ceiling extents. Prior
culling, profile and menu tests also pass. No publication.

### v0.13.0 pass06: independent 3D-world detail and wall timing

Added archived vita_worlddetail presets 0=Full, 1=75%, 2=50%, default Full.
The software renderer owns a reusable fixed GC-root canvas, resized on demand
and explicitly destroyed when returning to Full or deleting the renderer.
Lower presets scale the full-screen dimensions and ST_Y together, invoking
the standard window/projection setup at those dimensions. This retains the
screen aspect/FOV model for status-bar and smaller-view layouts; standard
viewport integer alignment still applies.

Only the 3D pass uses this smaller canvas. PSprite drawing is suppressed during
that pass; framebuffer geometry, pitch, freelook and render target are restored
before paletted nearest-neighbor enlargement into the original view rectangle.
Player weapon sprites then draw once using the full-size projection, in the
normal pre-camera-update/deferred-2D order. The later HUD, menu, console,
automap and blend stages retain their normal framebuffer dimensions. All
world geometry remains enabled unless independent culling settings are used.

The enlargement helper caches horizontal sample indices across frames and
copies repeated output rows. No full RGB intermediate is allocated. Setup,
restoration and enlargement have a dedicated timing stage so their overhead
can be assessed. The Full path uses the original renderer. Scoped cleanup
restores framebuffer state and unlocks the canvas after recoverable exceptions.
Automap-only and nested-canvas contexts use the normal rendering path.

Added nested R_NewWall setup and R_RenderSegLoop draw/plane-mark timers, plus
world dimensions/detail in the performance report. World detail changes reset
the measurement window. Reused the already resolved one-sided midtexture in
wall light setup instead of performing an identical second animated lookup;
two-sided and missing-texture cases keep the original lookup.

ASan/UBSan tests exercise actual orchestration with a fake canvas, 250
nearest-neighbor reference comparisons, both detail modes, screenblocks
8/10/11/12, full-size weapon placement, untouched framebuffer borders,
allocation failure and exception restoration. Existing profile tests pass.
Real Vita testing remains required for FOV, palettes, HUDs, custom weapons,
camera textures and FPS. Suggested comparison: culling/world limit Off,
same 480x272 framebuffer, fixed position/clock, Full vs Medium vs Low.

### v0.13.0 release candidate

Performance experiments are preserved on local branch
testing/v0.13.0-performance at cc2321b. The release branch restores the standard
renderer and removes experimental culling/detail CVARs, MENUDEF controls, scoped
wall timing and unconditional texture-startup reports. Legacy experimental INI
entries cannot activate experimental rendering because those CVARs are absent.

Retained Ogg/MP3 streamed music, CC0 decoder licensing, unrestricted config mod
counts, always-on original startup content, throttled startup bitmap composition,
bounded patch-header/column-table reads, and per-probe texture header caching.
Routine successful music stream diagnostics are removed; failures remain in
boot-trace.log. The existing opt-in Verbose Logging support is unchanged.


## v0.14.0 controller persistence test pass

Applied only Mark Kane's controller persistence commit (4566f0f) to main,
preserving its authorship. Before the existing periodic or forced config save,
live joystick sensitivity, dead zones, axis scales/inversion and mappings are
copied into GameConfig. This avoids relying on destructor-time saving when an
application is closed through LiveArea. Existing autosave throttling remains.

Launcher banner, boot trace and package version identify this development
series as v0.14.0 / 00.14. Threading, heap/cache and loading branches have not
been merged. New host regression exercises the actual save/load functions and
save hook, including two controllers, reload, defaults cleanup, throttling,
forced saves and startup/null guards. Existing disk-writing and mod-binding
tests are also run. Hardware restart validation remains required.

Local test package: build-vita/zdoom-vita-v0.14.0-pass01.vpk.
No push or publication is part of this pass.


## v0.14.0 pass02: threaded audio and software drawing

Cherry-picked only Mark Kane's audio worker (20cd51c) and software drawing
worker (c77f5ad) commits, preserving authorship. Controller persistence from
pass01 remains. No memory/heap, map-loading pool, bulk-read, corner-shading,
or later automatic main-share tuning changes are included.

The game thread uses application core 0 for game logic and scene preparation.
The audio mixer generates effects/music on core 1. Two drawing workers on
cores 1 and 2 consume drawing commands in order and write disjoint screen-row
bands. Their split adapts to measured worker load. Shared framebuffer operations
such as fuzz, fog and voxels synchronize or execute inline. SDL presentation
and palette conversion retain the existing path. Core 3 is not requested;
CapUnlocker is not required.

Vita Settings contains Multicore drawing (default On) and Game thread draw
share (/8), default 0. Leave the share at 0 for the initial comparison; switching
drawing Off tests the drawing path while keeping threaded audio enabled.
Pass01 remains the full pre-threading rollback/comparison VPK. Existing saves
and settings remain in ux0:data/zdoom-vita.

Host checks cover 35 drawer types, particles and over 10,000 sprite cases per
run, at 67x150 and 480x272 under ASan/UBSan and a ThreadSanitizer run.
The audio worker is tested for independent mixing, concurrent voice updates,
start/stop/unload and callback teardown with both sanitizer configurations.
The drawing reference is pinned to v0.13.0 instead of the moving HEAD parent,
and the profiler harness now covers drawing wait/report fields. Controller,
menu-restoration, profiler and preload regressions pass.

Local hardware candidate: build-vita/zdoom-vita-v0.14.0-pass02.vpk.
Compare pass01/pass02 at the same CPU clock and scaling, including AUGER;ZENITH,
Brutal Doom explosions, music/sound behavior, menu changes and map transitions.
Check special rendering such as fuzz, slopes, skyboxes, mirrors and cameras.
FPS improvement and complete hardware compatibility are not yet verified.
Nothing is published as part of this test pass.


Pass02 additional audio check: the audio sanitizer runner accepts an optional
private short Ogg fixture. The actual streaming decoder is exercised while the
game thread repeatedly decodes effects, changes volume, pauses and seeks.
Memory/undefined-behavior and ThreadSanitizer runs passed. The fixture remains
outside the source tree and is not included in the VPK.


## v0.14.0 pass03: extended memory and explicit heap

The user confirmed that pass02's controller and threading changes work on
hardware. They remain in place for pass03.

Adapted the application-memory and heap portions of Mark Kane's 81f86b7
contribution. The VPK requests extended memory through ATTRIBUTE2=12, and
_newlib_heap_size_user reserves a 256 MiB newlib heap before main(), versus
the installed SDK's default 128 MiB. The developer build setting
ZDOOM_VITA_HEAP_MB accepts whole MiB values from 128 to 256. The compile
definition is scoped to i_main.cpp rather than every engine source file.

VitaSDK's implementation and official sample document this mechanism:
https://github.com/vitasdk/newlib/blob/vita/newlib/libc/sys/vita/sbrk.c
https://github.com/vitasdk/samples/tree/master/newlib_heapsize_ctrl

This pass intentionally keeps the existing 32 MiB effect-sprite and 16 MiB
effect-sound preload budgets and existing unload/retention behavior. It does
not add the branch's 96/48 MiB caches or the separate loading-pool/bulk-read
changes. More allocation headroom is not a claim of faster rendering.

Memory diagnostics are written once at boot and with the existing optional
verbose profiling reports (roughly every five seconds). They report allocated
heap bytes, current allocator arena size, configured heap limit, and system
free memory. Arena size is not labelled as peak live memory. A failed system
query is labelled unavailable. No per-frame allocator scan is performed with
profiling disabled.

Host tests cover diagnostic formatting and system-query failure, heap setting
validation, profiling cadence, existing preload behavior and controller
persistence. Package validation checks ATTRIBUTE2=12 and the ELF's actual
_newlib_heap_size_user initializer (268435456 bytes), as well as archive
integrity and the bundled-resource allowlist.

Hardware candidate: build-vita/zdoom-vita-v0.14.0-pass03.vpk.
Verify boot/launcher/keyboard/audio, then demanding mods and several map changes.
For memory reports, enable launcher Verbose Logging and provide boot-trace.log
from ux0:data/zdoom-vita after testing. Pass02 is retained as the pre-memory
rollback. No publication or remote update is part of this pass.


## v0.14.0 pass04: contributor cache budgets and map retention

The user confirmed pass03 works under high load and requested adopting Kano's
larger caches rather than keeping the previous conservative budgets.

Applied the cache-only changes from Mark Kane's 81f86b7: the extra effect
budgets scale with the newlib heap, using 3/8 for sprite pixels and 3/16 for
decoded sound PCM. At the existing 256 MiB heap this permits up to 96 MiB of
extra sprite pixels and 48 MiB of extra sound data. These are admission limits,
not allocations made up front; only eligible effects consume them. The helper
keeps the original 32/16 MiB floors for smaller heaps.

Cache selection now precedes the normal unload passes. Selected unused effects
can remain resident between maps instead of being freed and decoded again.
Map-used assets retain the stock precache behavior. Disabling Preload Effects
restores the stock unload path. Sound estimates are checked again against
decoded lengths before keeping them. Existing memory reporting remains at boot
and the optional verbose-report cadence.

The preload host test now exercises the actual selection and stock unload
passes together, fixing the old partial-loop extraction harness. ASan/UBSan
checks cover default/alternate heap budgets, two-map pixel and sound retention,
exact limits, oversized and zero-size assets, stale cache eviction, disable,
inherited sprite states, sound aliases and failed/underestimated decoding.
Memory-report and profiler regressions also pass.

This pass keeps the hardware-confirmed controller, threading and 256 MiB heap.
It does not import the separate parallel-loading/bulk-read or visual-effect
branches. Candidate: build-vita/zdoom-vita-v0.14.0-pass04.vpk.
Compare first versus subsequent map loads with the same heavy mod configuration
and inspect preload/memory lines in boot-trace.log. Pass03 remains preserved.
No remote push or publication is part of this pass.


## v0.14.0 pass05: sound-channel saturation candidate

Hardware testing of pass04 reported missing weapon firing audio on MAP10.
The supplied trace has no effect-decode or channel-occupancy diagnostics;
sampled live heap around MAP10 was roughly 131-136 MiB of the 256 MiB limit.
This does not establish memory exhaustion or identify the exact audible failure.

A host regression reproduces a definite backend defect: 32 ambient loops fill
the fixed effect mixer, after which a priority-80 player weapon sound is
rejected. The backend previously discarded the engine's 3D priority argument.
Pass05 preserves the 32-voice CPU cost but reclaims completed voices and replaces
a lower-priority voice when necessary. Equal-priority non-looping sounds can
replace the quietest old voice; equal-priority loops cannot continually steal
from each other as the engine retries evicted ambience. Channel-ended callbacks
still execute on the game thread outside the mixer lock. Music streams and
the pass04 cache budgets/retention are unchanged.

Verbose logging adds one audio voice report about every five seconds: current
active/looping/finished voices and interval replacement/rejection/reclamation
counts. Effect decode failures also record the sound name, lump and byte count
when profiling is enabled. These are boot-trace diagnostics, not console text.

The saturation regression fails against the unchanged pass04 backend and passes
with this fix. ASan/UBSan and ThreadSanitizer cover repeated weapon starts under
full ambient load, priority protection and loop retry behavior, plus existing
mixing/streaming tests including concurrent real Ogg decoding. Cache regression
tests remain in place. Hardware confirmation of the reported MAP10 issue is
still needed; this is a plausible cause, not a diagnosis established by the log.

Candidate: build-vita/zdoom-vita-v0.14.0-pass05.vpk.
Retest the same mod combination and map sequence with Verbose Logging enabled.
If firing audio disappears again, retain boot-trace.log before another launch
and note whether music and other effects remain audible. Pass04 is retained.
No publication or remote update is part of this pass.


## v0.14.0 pass06: repaired parallel map loading, without extra preloading

Adapted the loading infrastructure from Mark Kane's Kano-LoadingOptimizations
(924f4e3), rather than merging the branch wholesale. Pass05 is preserved for
hardware comparison. Controller persistence, multicore drawing, the 256 MiB
heap and pass05's sound-priority correction remain.

Removed the Vita-specific extra effect-sprite/sound caches, their heap-budget
helper and the Preload Effects option/help text. Normal ZDoom selection of
map textures, actor/directive sounds and playing sounds remains. No extra
effect classes, map actor animation sets or unused sounds are enumerated.
Old-map assets are evicted before new decoding; backing patches of used
redirected textures and resolved random/alias/playing sounds are protected.
An existing unknown vita_precacheeffects setting in an INI has no effect.

Game-thread archive reads are grouped into file-position-ordered spans up to
2 MiB. Stored/deflated ZIP and ordinary uncompressed resources can use this;
encrypted RFF/ZIP, memory-backed, cached, unsupported or unusual entries use
the ordinary reader. Bounds, short/header fallback, allocation ownership and
strict deflate completion are checked. The RFF hook explicitly refuses
LUMPF_BLOODCRYPT, preserving normal decryption.

PNG decoding and direct map-selected sound sample decoding can run on loader
cores 1 and 2, with game-thread help during draining. Sound aliases/random
definitions retain stock serial handling. Sound input is unpacked on the
game thread so actual Vorbis PCM metadata can be inspected before reserving
decode space; PNG ZIP inflation can run on workers. No persistent sound-size
table is indexed by S_sfx, avoiding stale entries after local SNDINFO rebuilds.
Failed sample decoding keeps the ordinary engine fallback and diagnostics.

The pool uses run-scoped workers, joined before stack state or jobs can be
destroyed. A read/main decode/finish exception cancels and joins all workers;
worker exceptions are caught and rethrown on the game thread after joining.
Partial thread creation is joined and falls back to serial processing.
This intentionally replaces the unsafe persistent published-run lifetime
rather than carrying its cleanup hazards into main.

Batches reserve up to 8 MiB of estimated input/scratch/output, not just
compressed input bytes. A single next input (PNG at most 2 MiB, sound at most
1 MiB), plus the bulk reader's up-to-2-MiB buffer, can coexist while a batch
drains. Oversized individual jobs take the serial path. Completed map assets
remain part of normal map memory; the estimate is not a cap on total engine
memory. PNG pixel-size guards avoid overflowing reservation arithmetic.
Asset/sample buffers use RAII for exceptions. Loader threads do not update
the game-thread frame profiler arrays. Audio retains its higher thread priority.

Boot trace records per-pool job/read/decode wall timings, grouped/fallback read
counts, game-thread decodes and peak estimated batch size. This is primarily
a map-load optimization; it makes no promise of faster TexMan.Init or higher
gameplay FPS. FluidSynth bank reuse, map/effect preload expansion, frame pacing,
automatic rendering-share tuning and FauxAO from the branch are not imported.

Host validation: fault-injected real loading-pool ASan/UBSan and TSAN tests;
actual bulk-reader tests over synthetic WAD/stored ZIP/deflated ZIP, encrypted
resource fallback, invalid/long ZIP headers, ranges and corrupt streams;
actual map cache control-flow tests covering unused eviction, used backing
patches and active/random/alias sounds; actual map-sound-job raw/DMX/Ogg decode
and ownership tests; existing audio worker/saturation/real Ogg streaming tests
under ASan/UBSan and TSAN; 420 PNG conversion comparisons; texture-reader,
profiler, memory-setting/report and mod menu-restoration regressions.

The obsolete extra-preload fixture is replaced by map-loading tests.
Candidate: build-vita/zdoom-vita-v0.14.0-pass06.vpk.
Compare the same mod/IWAD configuration against pass05: first load, a few
map transitions, returning to a previously visited map, and actual combat.
Enable Verbose Logging for trace/memory comparison and check for renewed
first-use sprite/sound stutters. Extra preloading can be restored separately
later if hardware comparisons justify it. No push or publication is included.
