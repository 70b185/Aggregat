# Digitakt (mk1)

Coverage: **good**. Everything below targets OS 1.53 unless stated. Projects: [../../catalog/digitakt.md](../../catalog/digitakt.md)

## Basics
- OS targets in use: **1.53** (nearly all mods), **1.54** (elekloader v0.4.0: "linkable mods and whole builds"). A mod built for 1.53 is refused on a 1.54 stock file. `[doc]` {elekloader-readme} {elekloader-adapting}
- Official minimum OS for Transfer-based update: 1.20. `[doc]` {elektron-support}
- Container unsigned? Not stated for Digitakt; Digitone mk1 is unsigned (trailer = 32 zero bytes). `[?]`
- Recovery: hold FUNC at power-on -> TRIG 4 (OS UPGRADE) -> send the stock `.syx`. `[doc]` {elekloader-readme}

## Where the audio runs (Digiwerk prior-art survey, 2026-10) {dn2-cfw-prior}
- **The Digitakt mk1 renders all its audio on the ColdFire itself**, in the render interrupt (vector 191). It has no DSP chip. New machines and filters (DigiFilter, digistring, digisophie, digineighbor, digislicer) are ColdFire C built with `m68k-elf-gcc -mcpu=54455`, hooked in the render ISR through elekloader. `[doc]`
- **Measuring load the digihealth way:** read DMA timer 0's counter (`DTCN0`, `0xFC07000C`) at render entry and exit, and add the idle task's time at the RTOS context switch (`0x40000438` on DT mk1). `[doc]`

## Memory and code placement (core 2.x, elekloader)
- Budget shared by all mods (ADAPTING.md, core 2.x era): **128 KB for `.run` + `.bss`**, **2304 bytes of fast SRAM** (`.fast`). Newer cores differ: elekloader kit 0.6.0 gives 4.0 cores a 256 KB Digitakt area, DEVICES.md lists `core_ddr` at `0x47BC0000-0x47C00000` (256 KB) for Digitakt mk1 - see [`../common/memory-maps.md`](../common/memory-maps.md). `[doc]` {elekloader-adapting} {elekloader-devices}
- Main OS ends at `0x4025CA40` (1.53); an appended blob runs there (`__run_start`, `__bss_end`, `__fast_start`, `__fast_len`). `[doc]` {elekloader-adapting}
- FAST AUDIO copies the render block `0x400716c0-0x4007629a` to SRAM; hook sites inside it must be absolute, not PC-relative. `[doc]` {elekloader-adapting}
- Relocations supported: 32-bit absolute, 32/16-bit PC-relative; 16-bit absolute is refused. `[doc]` {elekloader-adapting}
- Core-owned hook sites (1.53): `0x40000538, 0x4000a770, 0x4000a7d6, 0x4000b770, 0x4000b7ba, 0x40058800, 0x40077428, 0x400784c8`; core 2.1 owns about 30 more (listed in `mods/core/mod.json` of elekloader). Never patch them, subscribe to events. `[doc]` {elekloader-adapting}

## Render path, injection point and key tables (digigrain's platform skills, OS 1.53, Ghidra plus digiemu) {digigrain-skills}
A compact, agent-oriented map of OS 1.53 exists in digigrain's `.claude/skills/digitakt-firmware-map` (and nine sibling skills: hook bus, DSP, recorder, audio input, testing). **Read it before tracing the engine yourself.** The essentials:
- **Free areas for mods:** DDR `0x47BE0000-0x47C00000`; SRAM `0x8000F700-0x80010000` and `0x80003360-0x80008000`. `[doc]`
- **The cleanest place to add a machine:** each voice's mono block at **`0x80001a18 + 128*v`** (32 x int32, Q31). Anything written there before the per-voice processing step gets the stock filter, amp, pan, level, mute and effects for free, and resampling records it too. Bit reduction acts *inside* the stock voice synth, before that point. `[emu]`
- **Samples:** table at `0x403193a0`, 16 bytes per slot `{PCM ptr, ?, length, ratio Q30}`, valid slots 0..130 (`0x82` is the audition slot); PCM is **s16 mono**. A voice advances its position by 32 x the pitch ratio per block. `[emu]`
- **Parameter descriptors:** `0x401a9d9c + 52*id`. 44 code sites clamp ids >= 164 to 0, so new parameters must fit below 164 or every one of those sites needs a patch. `[doc]`
- **Heap:** `operator new` is `0x400d4180`. **Never free a firmware-owned buffer:** operator delete halts on a non-heap pointer. Never write message `+0x48` (the next link). `[doc]`
- **Bound the worst case, not the average:** an early granular engine froze the UI at low pitch, because fixed-length source grains became long, the pool filled up and every voice ran its worst case. The fix made grain length independent of pitch and capped overlap. `[hw]` ([I24](../INCIDENTS.md#i24-a-granular-engine-froze-the-ui-at-low-pitch))
- **Recorder (static reading, not yet run in an emulator; digigrain's recorder skill):** the record buffer holds 1,584,000 frames (33.0 s at 48 kHz mono) as two planes written together, the top 16 bits at `0x4237DF90 + 2n` and bits 8-15 at `0x421FB410 + n`, so the reassembled sample is 24-bit. The source selector fills a mono capture block at `0x800032c4`; sources 9-16 (TRK1-8) are a straight copy of the voice block `0x80001a18 + 128*(t-1)`, so a machine that writes the voice block can be resampled for free. Sample slot `0x82` is the recorder's preview slot; a sample-table setter at `0x400763b4` fills a slot and, below `0x80`, its 255-entry slice table. `[doc]` {digigrain-skills}
- CPU naming: this map says MCF54418; a teardown reads MCF54415. Both are MCF5441x and run the same code. `[?]`

## Events offered by the core hook bus
`ev_tick(ctrl)` 30 Hz UI task; `ev_draw(bmp, ctrl)` after each frame (y=0 = bottom row); `ev_key`, `ev_enc` (return non-zero to consume); `ev_settings(menu)` adds rows via `core_additem`; `ev_render_in/out` at audio-interrupt level, keep short. Handlers are C functions, arguments on the stack, d0-d1/a0-a1 free, result in d0. `[doc]` {elekloader-adapting}

## SRC machines
- Stock machines at sound byte `+0x7E`: 0 ONESHOT, 1 WERP, 2 REPITCH, 3 SLICE. `[doc]` {elekloader-adapting}
- Custom machine descriptor = six longs: id, name, short name, icon, params, render. `[doc]` {elekloader-adapting}
- IDs 4-127, permanent once kits store them. **Registry** (only what we have seen claimed):

| ID | Machine | Source |
|---|---|---|
| 4 | NEIGHBOR (digineighbor) | {elekloader-adapting} |
| 5 | DIGISLICER, and **reslicer on purpose** (kits saved with digislicer's machine load and play on reslicer) | {elekloader-adapting}, reslicer README |
| 6 | GRANULAR (digigrain) | digigrain `mods/digigrain/CLAUDE.md` |
| 7 | SOPHIE (digisophie; taktone-extended reuses the same id) | digisophie `DSP.md`, taktone `SECONDARY-CPU.md` |
| 9 | DT-FM | DT-FM `src/mod.json`, `DSP.md` |
| 10 | vawt | vawt README |
| 27 | DigiMono (as carried by Vampire Manga OS) | Vampire Manga OS `THREE_FX_AND_MACRO.md` |
| 69 | OB-1 (elektrob-1), the same id on Digitone mk1 | elektrob-1 README, `docs/architecture.md` |
| 77 | SAY IT (sayit) | sayit `machines/digitakt/mod.json` |
| others | digidrum (repo unreachable) and machine mods published after 2026-11-02 | check their `mod.json` |

**Clash watch:** two mods with the same id cannot be in one build, and a kit saved with one plays the other. Before you pick an id, check this table and the `mod.json` files of the mods your users combine. (Collected 2026-11-02; ids are claims from each project, not checked against builds.) `[doc]`

## Hardware (teardown reports, not verified)
- One teardown (revision not named by the author) reads: CPU NXP MCF54415 (ColdFire), eMMC KLM461FETE (4 GB per one line, "4Gb" in another), Spansion 128 Mb flash ("FL128", partial name), Nanya NT5U128M8HE RAM (author says 1 GB, but that part number suggests 1 Gbit = 128 MB - likely a unit error), audio codec AK4621EF, a MIDI transceiver and 6N137 opto-isolator; analog and digital sides separated by optocouplers; a debug header (JTAG/UART guessed, not verified). Author speculates the 128 Mb flash holds boot code or all code, with the rest loaded from eMMC - unknown. `[?]` {dt1-teardown}
- A forum photo comparison names the eMMC differently (THGBMDG5D1LBAIT, 4 GB) and the CPU MCF54415CMJ250 - the sources disagree on the eMMC part. `[?]` {elektronauts-dt2-intro}

## Ecosystem snapshot, Digitakt mk1 (altstrument 2026-10-31: 13 firmware entries + screendump; elektronmods lists 20 Digitakt entries)
Distribution is uniform: every mod is an elekloader mod patching the user's own `Digitakt_OS1.53.syx` (some now 1.54) - none ships firmware. Listings: {alt-digitakt} {em-list}. Facts read from the mod READMEs:
- **digiemu** - emulates the Digitakt mk1 firmware on a ColdFire CPU with a **patched Unicorn (six patches: three fix ColdFire flags and the multiply-accumulate unit, three make it fast enough for live audio)**; clickable panel, screen, keys, LEDs, sequencer, +Drive, live 48 kHz audio; tested on OS 1.53 (SHA-256 `9bdd44bb...29bcc92`), other mk1 releases offered as untested; runs about 2.5x faster than the hardware needs; first boot installs the factory project (~25 s, once per firmware); limits: factory sample library absent, 44.1 kHz pitch unverified, interrupt controller approximated, loading samples restarts the firmware (~15 s); its README still says Digitone mk1 is not supported although the directories list it. A content guard in CI rejects firmware, snapshots, card images and files over 1 MB. GPL-2.0-or-later. `[doc]` {digiemu-readme}
- **digislicer** (1.2 README; 2.5 per altstrument) - hold YES ~1 s on a SLICE track's SRC page to open the editor; slices keyed to the sample content and saved to the +Drive about one second after the editor closes (`/cfw/slices.a`, `/cfw/slices.b`; a `/cfw` folder appears in the sample browser); max 64 slices per sample; GRID gets a step past 64 = AUTO (transient slicing); a kit saved with AUTO plays the 64-slice grid on stock firmware; 1.1 and 1.2 "not yet tried on a unit" (an earlier combined build 1.8J ran on one); cold-boot comparison vs stock showed one 1 ms silent block from hook-bus timing. `[hw]/[emu]` {digislicer-readme}
- **DigiFilter** - patches three sites (widen Filter Type range 7->11, re-point the TYPE label formatter, hook the per-voice filter call; stock types tail-call the stock filter); DSP is **integer-only, no FPU, no libgcc**; BP/BP2 = trapezoidal state-variable filter, COMB/TRASH = two feedback combs; coefficients smoothed per block; per voice per block (digiemu): stock TYPE 1 ~2,400 instructions, BP/BP2 ~2,800, COMB/TRASH ~1,750 (the README claims "at or below stock" - contradicted by its own BP figure); BP can clip at high RESO (no output saturation); response curve cosmetic; needs core 2.1; emulator-tested only in the README (later versions: v1.1b lowers per-voice cost, v1.2 caps Digitakt OB resonance at 75 %). `[emu]` {digifilter-readme}
- **digi1_mods** - POLY: extra notes borrow voices from the track idle longest (excluding muted tracks, same-moment triggers and removed tracks); SETTINGS > POLY pool is per pattern and saved with the project (power-cycle persistence since 2.0d); Digi Matrix 8 routing slots (any track's LFO1/LFO2 to any parameter, depth -64..+64); Digi EQ 4-band master EQ after the compressor, on the master mix so all outputs carry it; utility page scope/spectrum (30 Hz-20 kHz, 128 log columns, 60 dB range)/X-Y/tuner (~12 Hz-3 kHz); builds v3p (unit shows 1.5b), v3q-spectrum (1.5c) not yet tested, **v3r-all (1.5d) confirmed on hardware**; the elekloader build 2.0d is emulation-only; Song mode disabled in stand-alone builds. Uses the unit's version string as a build label. `[hw]/[emu]` {digi1-readme}
- **digisophie** - fixed-point adaptation of Sophie for Schwung; uses the stock AMP, filter, mixer and effects path; SRC knobs A TUNE, B MODEL (FUSE/BOOM/PIPE/SHARD), C BR, D SAMP (unused), E SWEEP, F METAL, G FBK, H COLOR, parameter-lockable; HOLD set to NOTE so TRIG LEN sets release; retrigger chokes the previous voice; one instance runs without FAST AUDIO, **two practical on hardware with FAST AUDIO**, eight-track operation not claimed; build S027 hardware-tested with the digihealth configuration. `[hw]` {digisophie-readme}
- **DigiPools** - adds a POOL machine (DIGIPOOLS, version string `DPLS`) that turns the Chromatic keyboard into a pool player over the project's RAM sample slots 1..127; recorded trigs get a SAMP lock; OS 1.54; repo `freeze157-prog/digipools`, created 2026-10-24. `[doc]` {digipools-page}
- **Tone+FX, DigiSplash, DigiCandy, digihealth** also run on the Digitone mk1 - see [`digitone.md`](digitone.md).

## Facts about specific mods (for compatibility)
- Digitakt II is explicitly out of scope for the mk1 mods (e.g. DigiFilter). {digifilter}
- digihealth's FAST AUDIO gives a lower DSP load with the same audio (elekloader v0.2.0 notes; checked alone in digikit's emulator with cold boot). {elekloader-readme}
- DT-FM 1.2.x: four DT-FM tracks playing together took about 95% CPU without FAST AUDIO and about 85% with it; the author treats FAST AUDIO as needed for multi-track use and claims no eight-track use. `[hw]` {dtfm-1120}
- Test state varies per build: see the project pages; several are emulator-only.

## elekloader core 4.1-4.3 and compatibility (2026-11-10) {elekloader-core-dt1}
- Core 4.2 adds a live-note event (live notes before the voice; a handler can take them). Stock NOTE_ON/NOTE_OFF are at `0x400d53dc`/`0x400d575e` on 1.53 and `0x400d5604`/`0x400d5986` on 1.54; digipoly, digislicer and OB-1 hook these routines themselves. Core 4.3 adds a MIDI CC event at `0x400158ec` in the CC router `0x400158d2` (same on 1.53 and 1.54). `[doc]`
- Core 4.1 patches the master-output sites itself, so Digi EQ 1.0c and Tone+FX's Digitakt files (3.2a3, 4.0c), which patch the same places, refuse to link with it; the builder falls back to core 4.0 for them. Tone+FX and Digi EQ also cannot go together: both take the master view's draw, the render site `0x400721e6` and kind-0 pages. `[doc]` {elekloader-cores} {tonefx-dt-port}
- Up to Tone+FX 4.1a its author found no spare per-pattern MIDI block on the DT1 (4.3b then used a saved MIDI-track record, below); the kit spare at kit + `0x530` and the pattern spare bytes are already used by Digi Matrix, Digi Poly and Digi EQ, so Tone+FX up to 4.1a keeps its Digitakt data in RAM, lost on power cycle or project load. `[doc]` {tonefx-pattern-storage}
- **Tone+FX 4.3b keeps its Digitakt settings in MIDI track 8's saved kit record** at kit + `0x8ba` (the track reserved on channel 16, block magic "DGX4"), so the stock serializer saves them and they survive a pattern switch, a project load and a power cycle. Users must leave MIDI track 8 alone; another mod using that record clashes. Not yet tested on a unit. `[doc]` {tonefx-43b}
- **Kit MIDI-track records:** the DT1 kit holds eight MIDI-track records at kit + `0x59a` + t x `0x70`, each `0x6c` bytes; the stock pattern serializer carries only the first 41 words of each to the +Drive, and elekloader rewrites the byte at record +8, so Tone+FX's block starts at record +`0x10` (+`0x10`..+`0x51`). On OS 1.54 save runs `0x4007a300` -> `0x40079d22` and load `0x40079f86` -> `0x40079cc2`. `FW_TEMPO` is at `0x4020db60` on 1.53 and `0x4020df10` on 1.54. `[doc]` {tonefx-records}
- **GLIDE (ClaidArremer) stores PORT and LEG in the MIDI chord-note fields NOT3 and NOT4** of the pattern, which audio tracks never play, so stock saves, locks, copies and clears them like any trig parameter, and old patterns open with both OFF. Another mod using NOT3/NOT4 on audio tracks clashes. 0.4 tested on a Digitakt mk1, OS 1.54. `[hw]` {glide-dt}
- **elekloader Digitakt cores and Tone+FX 4.3b:** core 4.0 lacks the `fw_tempo` export the stutter needs and cores 4.3 and 5.0 claim its master sites (render `0x400721e6`), so the release ships its own core-4.0.1 (S21). On 1.54 the Digitakt file takes `.run` 20,352 and `.bss` 104,300 bytes. `[doc]` {tonefx-43b}

## Stock compressor, read by Synfact (OS 1.54, 2026-11-20) {synfact-1121}
- **Stock compressor routine (OS 1.54, from Synfact's Syntakt port study):** the master compressor is `[0x4007425e, 0x4007472a)` (1,228 bytes), initialised by `0x400741d8`; the GR meter is drawn by `0x40038f80` (half-dB steps, 50 pixels for 31.5 dB, at x = 126) and reads GR from `0x400784e0`. In Unicorn with EMAC it costs 3,860-4,015 instructions per 32-frame block; the gain calculation alone 2,896-3,051. The detector works per sample. `[emu]` {synfact-1121}
- **SCF control (OS 1.54):** parameter record `0x401ab34c` ("SCF" / "Sidechain Filter"); its dial is the 27-frame bipolar filter animation `0x421fa2fc`, drawn by `0x400601f0` (low-pass at frame 0, flat at 13, high-pass at 26). Digitakt's SCF uses three coefficients interpolated per sample (6 MACs a frame) and also low-passes. `[doc]` {synfact-1123}

## Modwerk Digi Perform (OS 1.53/1.54, 2026-11-11) {modwerk-digiperform}
- **Cold boot vs LOAD PROJECT:** after SAVE PROJECT, a cold boot came back with the sound records' spare bytes cleared, and a stock parameter written straight into the kit was lost too; LOAD PROJECT kept both. Mod data kept in a kit's spare bytes needs its own path through a power cycle (I77). `[hw]` (power cycle) / `[emu]` (the cause)
- **The working image survives a power cycle:** Digi Perform 0.1.4 copies its data into the working image, the serialized project in RAM that the Digitakt writes to the +Drive at power-off and starts from (`0x406490e8` on OS 1.54, `0x406480e8` on 1.53); the assignments then survived a power cycle on the author's unit (I77). The stock CC send queue is `0x400e0b94` (1.54) / `0x400e096c` (1.53), called from the UI task only. `[hw]` {modwerk-digiperform}
- **Shared hook sites read registers:** CC Names' hook at `0x40030daa` reads the parameter id from d2; Digi Perform called that site as plain C with d2 unset and SRC labels read ERR (I101). `[hw]` {modwerk-digiperform}
- **Patch sites in use:** render after the LFOs `0x40077eb2` (shared with Digi Matrix); TRIG view draw `jsr` `0x400368e0`; SRC-page routines also patched by CC Names and Digi Mono (`0x40030daa`, `0x40032d36`, `0x40032d16`) and by DigiChain/DIGISLICER (`0x4000f534`). Check these before you claim one. `[doc]`
- **Load:** heavy Digi Mono machines with Overbridge streaming run near the audio budget (96 % load shown on a stock page). Digi Perform 0.1.3 takes 26,776 bytes. `[hw]`

## Digi CMI on the unit (OS 1.54, 2026-11-12) {digicmi-026}
- **The stock render already takes about 85 % of the audio interrupt:** Digi CMI's meter (render entry to exit over the block period, timed with PIT0's counter `0xFC080004`, read only; 0.485 µs a tick, about 1,375 ticks a block of 667 µs) read 85 % peak right after boot. In digiemu the render (`0x40077428`-`0x400784c8`) runs about 85,000 instructions a block, 98 % of them stock's; at about 1.6-1.7 cycles an instruction that fits the 85 %. The UI gets what is left, so a few percent more load show as lag everywhere. `[hw]` (meter) / `[emu]` (instruction count)
- **Voices that never switch off cost load:** released voices kept looping silently and took the meter from 86 % to 94 % (I81). Switch a voice off only by the real amp envelope (below), and clear its on flag (voice + `0x28`), not only its end flag. Digi CMI 0.30 switches a voice off after the amp envelope stays below -90 dB for 64 blocks; 0.26's -72 dB rule read the filter envelope and cut sounding notes (I89, S20). `[hw]` (load) / `[emu]` (rule) {digicmi-026} {digicmi-037}
- **Voice internals (digiemu):** voice + `0x00` is the PCM pointer of the sample playing, + `0x10` the gain, + `0x14` the sample length, + `0x28` voice on. AMP kit slots: attack 38, hold 39, decay 40, overdrive 41, delay send 42, reverb send 43, pan 44, volume 45. digiemu does not model the PIT counters. `[emu]`
- **The real amp envelope is at `0x4199ed64 + 8*v` on OS 1.54** (8 bytes a voice: +0 phase, +4 value), updated by the render's amp stage `0x400716c0` from kit slots 38-40 (attack, hold, decay). Phase 2 attack (value rises as negated Q31), 1 hold, 0 decay (|value| / 2^31 is the level, 0 when idle). After a release it matched the output level within about 5 %. On OS 1.53 it is `0x4199dd64` (elekloader's core notes, 2026-11-15; the filter-envelope export is `0x4199df54` there). Core 4.4 exports the amp envelope as `fw_amp_level` and names the old export `fw_filter_env`. `[emu]` (1.54) / `[doc]` (1.53) {digicmi-037} {elekloader-1115}
- **elekloader's `fw_amp_env` export (`0x4199ef54` on 1.54) is the filter envelope, despite its name:** `0x40073304` fills it from kit slots 29-32 and 35; it fell to -135 dB while a held looping note's output stayed constant. Do not use it as a voice's level (S20). `[emu]` {digicmi-037}
- **Velocity is a square law in stock:** both sample players pass the clamped velocity to `0x40074c60`, which returns gain = (vel/127)^2 x (VOL/127). `[emu]` {digicmi-037}
- **Count divisions in per-sample code:** a `rems.l` costs about 20-35 cycles on this ColdFire but one instruction in digiemu's profile; a per-sample remainder in Digi CMI's RETRO made the UI crawl on the unit (I91). `[hw]` (lag) / `[emu]` (fix) {digicmi-037}
- **The DT1 main section loads at `0x40000400`** (`main_load` in elekloader's profile), not `0x40000000`; Digi CMI's listings made at `0x40000000` before 0.40 were 0x400 off. `[doc]` {digicmi-042}
- **The stock per-voice player (OS 1.54):** all eight voices go through one loop (`0x400758b8-0x40076234`, voice records from `0x8000EDC4`, 94 bytes each, `a3 += 94`), idle or playing. Per voice: the resampler `0x40075eac-0x40075efa` is an EMAC loop of 64 steps (about 1,024 instructions), then `0x40075f00` stores the position (V+0x1c/V+0x20) and adds the step to the playhead V+4; a voice's player costs about 1,800 instructions a block (about 2.1 % of the render) whatever it plays. Digi CMI 0.41 jumps over this work for its own voices at `0x40075ea2`, `0x40075f8c` and `0x40076164`, keeping only the playhead advance and gain: the render fell from 88,640 to 75,403 instructions a block with a chord held. `[emu]` (not checked on the unit) {digicmi-042}

## LED colours mod on the unit (OS 1.54, 2026-11-16) {ledcolors-1117}
- **The key LED palette is 41 colours in RAM.** A mod can rewrite it and have the firmware resend it to the front-panel controller; ledcolors 0.5 does this on a Digitakt MKI. `[hw]`
- **LED brightness is exponential:** each step of the 0-31 channel value is about 24 % brighter near the top; a channel 8 steps lower is about a tenth as bright. `[hw]`
- **eMMC block `0x60000` is not used by the stock OS** (per the project); ledcolors keeps one 512-byte record there (marker "LEDC" plus a checksum) through the stock eMMC read `0x400e2c14` and write `0x400e2dfa`, and it survives restarts. `[hw]` (save) / `[doc]` (unused by stock)
- **OS 1.54 addresses the mod names:** per-frame LED update call `0x400099b6` (pointed at the mod first, so it sets LEDs before the stock screens); screen redraw routine `0x400c9a3a` (what core 4.1's `fw_invalidate` wraps; call it directly to run on core 4.0.1); active track `0x4197c6b4`; SETTINGS list builder `0x400583fc`; string constructor `0x4017af20`. `[doc]`
- **A held-key view can stick:** ledcolors' TRK colour view stayed on after TRK + a trig or a long hold, because the mod missed TRK's release. 0.5 reads the release the way the firmware does and adds a 2-second timeout as a safety net (I134). `[hw]`

## LED colours 0.6-0.9: colour families, LED FX, mute colours (OS 1.54, 2026-11-17) {led-colors-1118}
- **Stock LEDs use shared colour families, not per-key colours:** about a dozen families (red, orange, yellow, green, ...) index the 41-entry palette, and every key light is drawn in one of them. Placed trigs, the REC key and several page-key lights are all "red", so recolouring red (or a per-track colour standing in for red) recolours all of them; a mod that only rewrites the palette cannot tell which key shows what. `[hw]`
- **Quick mute (TRK + FUNC) draws in the stock green (playing) and red (muted) families;** a mod that swaps red for a track colour must step aside while it is held (ledcolors 0.7, I137). `[hw]`
- **seq-events hooks for step-level LED work:** ledcolors 0.6+ hooks `ev_fire_vel` (per fired note with velocity) and `ev_gen_trig` (per generated step), both at order 95, to build a per-step heat map. `[doc]`
- **Optional cross-mod link:** mod.json's `weak: ["djfilter_kv"]` lets ledcolors read djfilter's state when djfilter 0.6+ is in the build and build without it otherwise. `[doc]`
- **Recording state from key presses:** ledcolors tracks grid/live recording by counting RECORD presses; it can lose sync (the FAQ says press RECORD twice to resync), so no direct recorder-state read is used. `[doc]`
- **Build size:** 0.9 adds `-Os` to the compiler flags. `[doc]`

## Modwerk CC Remap: the incoming-CC path (OS 1.54, Core 2.1, 2026-10-29 to 11-12) {modwerk-dt-ccremap}
- **Stock CC routing to MIDI tracks:** the MIDI input task matches a CC's channel against the sixteen track channels (TRACK 1-8, TRACK A-H; A-H default to 9-16) and the auto channel, then calls the per-track CC handler `0x400d6c80` (track, CC number, value). On a MIDI track only CC 70-77 do anything: they set CC VAL 1-8 through the same parameter setter a knob turn uses (`0x400e0b94`), so the value reaches the pattern, the screen and MIDI OUT (as VAL's CC SELECT number on the track's CHAN). `[emu]` (digiemu c1b5735)
- **Parameter page sites:** parameter read `0x4000fe10` and write `0x40010b62` used by the pages; the title copy in the parameter pages' getTitle `0x40030954`. A page's sub-pages are a list in its view (pressing the page key steps the index; the title gets " (n/m)"); a MIDI track's AMP page has one sub-page, CC SELECT. VAL1 is set as parameter id 25; SEL1-8 are local ids 33-40. `[emu]`
- **Page copy, paste and clear read through the page's getter:** a page copy (hold AMP + RECORD) on a page that a mod redirects copies the mod's values, and a later paste on the stock page writes them into stock parameters. MIDI OUT and pattern/track copy do not go through it. `[emu]`
- **Stock quirk:** after an audio track's page, TRK + a MIDI track keeps the previous title until the page is opened again. `[emu]`
- **CC Remap 0.1.0** (four 6-byte `jsr` sites above, 423 B in DDR) ran on the author's Digitakt I with an Allen & Heath Xone:1D for about 20 minutes, alone and beside FX Track, CC Assignment Names and CC Recall; its table resets to 70-77 at every power-on. `[hw]`

## Modwerk FX Track and stock CC input (OS 1.54, 2026-11-17) {modwerk-1118}
- **FX Track needs RECEIVE CC/NRPN** {modwerk-1118}: stock's MIDI task drops CCs, including the FX CONTROL CH ones a mod hands over as MIDI IN, unless SETTINGS > MIDI CONFIG > PORT CONFIG ticks RECEIVE CC/NRPN with INPUT FROM set. A user report (Modwerk #1500, OS 1.54) had FX Track moving the delay only after that. `[hw]` (user report)

## T9-KeyScale: addresses for an OS 1.53 port (OS 1.54, 2026-11-20) {t9-keyscale-1121}
- **Sequencer pointers move by `0x1000` between OS 1.53 and 1.54:** the playing-pattern pointer is `0x4199ec38` on 1.54 and `0x4199dc38` on 1.53, the transport word `0x4199ec2c` / `0x4199dc2c` (both confirmed by elekloader's seq-events-dt1 `SQ_PATTERN_PP` and `SQ_TRANSPORT`). The mutes pointer is `0x421fab90` on 1.54 (CC 94 handler); `0x421f9b90` on 1.53 is the author's guess from the same shift, not checked. The stock eMMC read `0x400e2c14` and write `0x400e2dfa` are 1.54 only; their 1.53 addresses are still to be found by byte pattern. `[doc]`
- **eMMC blocks past `0x60000` in use by mods:** on a fresh digiemu `plusdrive.img`, `0x60000-0x6005f` is all zero; FLEXMODS uses `0x60040-0x6004c`, T9-KeyScale `0x6004e`, ledcolors `0x60000` (above). A fresh drive being empty does not show that stock never writes there. `[doc]`
- Elektron's site serves only OS 1.54 for the Digitakt mk1 now, so T9-KeyScale's 1.53 port waits for a copy of the 1.53 file (sha256 `9bdd44bb...29bcc92`, as in [STOCK-OS.md](../STOCK-OS.md)); the elekloader shop takes one `.elemod` per OS. `[doc]`

## flexmods 1.5: per-project storage and project hooks (OS 1.54, 2026-11-23) {flexmods-1124}
- PROJECT LINK hooks `0x4001a5f0` (new project), `0x4001a906` (load project from the card) and `0x4004f1f2` (interactive save) with `jsr`, and keeps per-project copies of eight mods' settings in eMMC from `0x62000` (freqseq `0x62000-0x620ff`, then 128-byte blocks for maximizer, geq, glue, drive, reverse, dice, scenes up to `0x6247f`); the README says stock does not use that range. New single blocks: dice `0x6004e`, maximizer `0x6004f`, glue `0x60050`, geq `0x60051`; DigiARCADE keeps its scores at `0x6004d`. Note that T9-KeyScale was listed at `0x6004e` too. `[doc]` {flexmods-1124} {digiarcade-1124}

## seq-events, Ctrl All, Kit A/B, Real Units, GESTALT: step fire, lock setter, kit reload, compressor words (OS 1.53/1.54, 2026-11-27) {modwerk-1128} {gestalt-dt-1128}
- **Step fire (seq-events-dt1):** the audio tracks fire from `0x4006f4be` and the MIDI tracks from `0x4006f846`, with the same addresses and bytes on OS 1.53 and 1.54. seq-events hooks 15 jsr sites (audio `0x4006f4dc`, `0x4006f51a`, `0x4006f564`, `0x4006f56e`, `0x4006f582`, `0x4006f5be`, `0x4006f750`, `0x4006f772`; MIDI `0x4006f864`, `0x4006f8a4`, `0x4006f8ee`, `0x4006f8f8`, `0x4006f90c`, `0x4006f98a`, `0x4006f9a6`), none shared with core's or Machine Pages' sites; Euclidean patches `0x4006f51a` and `0x4006f584` (inside seq-events' `0x4006f582` site), so the two cannot share a build. The sequencer re-arm is at `0x4006fb82`. `[emu]` {modwerk-1128} {elekloader-1228}
- **Pattern switch:** the next-pattern pointer is `0x4199ec40` on 1.54 (0x1000 lower on 1.53); during a switch each track fires from it before the active pointer `0x4199ec38` moves. `[emu]` {modwerk-1128}
- **Step word:** 0x0001 trig; 0x0080 SYN trig, overridden by 0x0800; a lock trig is 0x6801; 0x0200/0x0400 are the FLTR and LFO trigs. A step with 0x0004 set never fires; what sets it is unknown (H70). MIDI tracks keep notes 2-4 relative to the first (64 = none); the audio-track lock list has its count at +8 and pairs from +0x14, 8 bytes apart. `[emu]` {modwerk-1128}
- **Lock setter (Ctrl All):** on 1.54 PatternParamLocks::set is `0x40013ee4`; its only caller is `0x4002479a` (Track::setLock). The lock area is 0x38f0 bytes after the pattern start; step words are at pattern + 911 x track + 2 x step. `[doc]` {modwerk-1128}
- **Kit reload (Kit A/B):** on 1.54 Project::instance is `0x40138882`, the active pattern comes from `0x40092890(0x401389c4())`, the kit is at project->vtable[10]() + 0xf6341c + 2334 x pattern, the stock kit reload is `0x40017c16` and the kit-changed signal `0x4013c42c`. `[doc]` {modwerk-1128}
- **Parameter value laws (Real Units):** FLTR FREQ from 5.0 Hz through 333 Hz at 64 to 20.8 kHz; FLTR ATK 0.67 ms, 601 ms at 64, 10.0 s; AMP ATK 0.02 ms, 184 ms at 64, 1.00 s; AMP HOLD/DEC 0.04 ms, 1.84 s at 64, 9.81 s, INF at 127. The amp envelope runs every sample, the filter envelope every 32 samples. One LFO cycle is 2048/(SPD x MULT) sixteenths, free-running SPD x MULT/256 Hz. `[doc]` {modwerk-1128}
- **DT-FM machine id:** DT-FM 1.2.1 moved to custom SRC machine id 9 (it was 7, SOPHIE's); its hidden operators use sound parameter slots 0x2e-0x34, which no stock parameter uses. `[doc]` {modwerk-1128}
- **Compiler hazard on the ColdFire:** GCC 16.2's late-combine pass compiled Kit A/B's byte copies to `move.b (a0)+,(0,a0,d0.l)`, which stores one byte late; `-fno-late-combine-instructions` avoids it (the Octatrack case is I117). `[doc]` {modwerk-1128}
- **Stock compressor words:** its eight parameters (THR, ATK, REL, MUP, RAT, SCS, SCF, MIX) are 8.8 fixed-point words that the firmware stores as they are and only clamps when edited, so the fraction bits can carry mod data (GESTALT keeps its own settings there). The render gives the page a smoothed copy that glides to each new value; a page that reads during the glide sees in-between values. GESTALT 1.0 takes about 5,100 instructions per 32-frame block with both halves on (stock compressor 3,860-4,015). `[doc]` {gestalt-dt-1128}

## DT1 core 4.5 and TELOS 0.4 (OS 1.53/1.54, emulator, 2026-12-01) {elekloader-1202} {telos-1202}

- **Core 4.5** adds `ev_card_ready`, `ev_fs_ready`, `ev_sysex`, `ev_crash`, `core_restart`, card and filesystem calls, project slot-write/saved/loaded events, `fw_sysex_send`, `core_tasks` and `core_stock_info`. `[doc]`
- **Set-dirty routine:** `0x400ca356` (1.53) / `0x400ca57e` (1.54); a TELOS site check ran there in digiemu. Image end `0x4025ca40` / `0x4025da40`. `[emu]`
- **TELOS store:** a +Drive file `/telos/store`, project lists in `/telos/projects`; a +Drive format erases both. `[doc]`

## The playhead: per-track sequencer arrays (OS 1.54, static reading and digiemu, 2026-12-06) {modwerk-1207}
From Modwerk's playhead research; never checked on a unit.
- **Sequencer interrupt:** the level-2 sequencer interrupt walks the 16 tracks at `0x40070a98`-`0x40070ba0`; on each wrap of a track it calls `0x400eaf66(track)`. `[?]`
- **Per-track arrays:** track running `0x4199ebbc` (u32[16]) `[?]`; ticks into the current step `0x4199ec0c` (s8[16]; step length from `0x4018ed20[speed]`) `[?]`; step playing now `0x4199ec1c` (u8[16]) `[emu]`; next step `0x4199ebfc` (u8[16]) `[emu]`; speed index `0x4199ec71` (s8[16], from track `+0x38b` or pattern `+0x1ec5a`) `[?]`.
- **Wrap and data:** the next step wraps at the track length (track `+0x388`), or at the pattern length (pattern `+0x54`) in per-pattern scale mode; each track's data in the playing pattern is at `0x4199ec38 + t*0x38f`. The PLAY routine `0x4006e816`-`0x4006e8fe` seeds the next step from `0x4199ed0b`. `[?]`
- **Emulator note:** digiemu advances the sequencer only with audio on (`audio=True`). `[emu]`
- **Trig LEDs from a TELOS mod:** the Digitakt MK1 QoL mod (v1.5.0, OS 1.54, core 4.5) takes the grid page's call at `0x40035894` (stock `4eb94001d422`) and three LED-setting sites at `0x400358ee`, `0x400359a6` and `0x400358f4`, per its `mod.json`. `[doc]` {dt1-qol-1207}

## MUTE+'s pattern bits; a new project's empty dials (OS 1.54, 2026-12-21) {muteplus-1222} {delayplus-1222}
- **The pattern's per-track flag words at +0x382 have free bits:** MUTE+ keeps tracks 1-8's mute type, time, IN and QUANT in bits 0-6 and tracks 15/16's ring-out types in bits 8, 11, 12 and 13; the firmware itself uses bits 7, 9 and 10 of that word. `[doc]`
- **A new project's knob values on a track arrive like turns:** a mod that writes its settings from the automation track's dials must not take the empty dials of a new or stock-made project as knob moves (I354). `[doc]`

## MUTE+ 0.6 choke groups in the track-flag words (OS 1.54, 2026-12-23) {muteplus-1224}
- **Choke groups are stored in the pattern's track-flag words (+0x382),** two tracks a word in the words of tracks 10-13 (bits 0-2 and 3-5); the cut takes under 7 ms. `[doc]`

## USB AUDIO/MIDI stream and the Overbridge block (OS 1.54, USB MULTI, 2026-12-24) {usbmulti-1225}
- **The audio render builds the 12-channel Overbridge block (main, tracks 1-8, inputs) on every pass, also in USB AUDIO/MIDI mode;** stock copies only the main pair out. The stream's writer is `0x40003f5e` and its start `0x40003d90`; stock's USB buffer area `0x80009a80..0x8000bf40` is used only in Overbridge mode. `[doc]`

## The live MIDI path in and out (OS 1.54, digiemu and one unit, Digi Expression, 2026-11-07) {digi-expression-1228}
- **MIDI input dispatcher** `0x400d48d6-0x400d49f2` takes messages from the DIN and USB queues and calls `handler[status >> 4](msg, len, flag)` from a 16-entry table at `0x401b8dd4`. Stock drops poly aftertouch, channel aftertouch and pitch bend: their entries are bare `rts`. A mod can take them by pointing a table entry at its own handler. `[emu]`
- **Note router** `0x400d5c1c` (channel, note, velocity, flag): the auto channel plays only the active track; otherwise every track whose TRACK CHANNEL (16 longs at `0x4197c700`) matches. CC goes through `0x400d4cb8`. `[emu]`
- **Sending from MIDI tracks:** `0x400e0ddc` (track, channel, id, value, force) handles ids 21 pitch bend, 22 aftertouch, 23 CC 1, 24 CC 2 and 25-32 the CC VAL slots, and skips a value equal to the last one sent unless forced. The bytes go through buffers without a lock and without a length check, so only the MIDI tracks' task may use them. `[emu]` Sending from other tasks froze a unit (I366). `[hw]`
- **DIN driver** `0x400028c6`: a 4 KB ring, and it waits in a loop when the ring is full. `[emu]`
- **Measured round trip of pitch bend on a unit:** 0.9 ms USB to USB, 1.9 ms DIN to USB, 2.0 ms USB to DIN, 2.9 ms DIN to DIN. A flood of 15,511 messages in 20 s over USB with the sequencer at 160 BPM left no stuck note. `[hw]`
- **Spare bytes in a sound:** stock saves parameter slots 0-45 only; the six saved and unused bytes of a sound (the first long and slot 0) are all claimed by four Modwerk modules, so a further mod needs a file of its own. `[doc]`
- **Project save and load:** the slot number is in `d4` at `0x4004da62` (save) and in `d3` at `0x4004fe28` (load). Writing a 5 KB file holds the UI task for about 0.12 s, so write only while the sequencer is stopped. `[emu]`

## Pattern data (OS 1.54, static reading and digiemu, digipivi, 2026-12) {digipivi-1228}
- **The active pattern** is at `*0x4199ec38`: 16 tracks of 911 bytes, then the parameter locks from `+0x38f0` (6,965 bytes a track; 108 bytes a step, s16 values, -1 = no lock). Track length is at `+0x388`, speed `+0x38b`, probability `+0x38c`. `[emu]`
- **A lock trig is a full trig with its sound, filter and LFO switched off:** FUNC + grid press writes `0x6801`, a normal press `0x0281`. Code that tests bit 0 alone takes a lock trig for a note. `[emu]`

## Pattern dumps captured from a unit (OS 1.52, digi-roll, 2026-12) {digi-roll-1229}
- **The Digitakt mk1 reports product id 12 and dump family `0x0a`; a pattern payload is 27,648 bytes,** requested with `0x60` and answered with `0x50`. `[hw]`
- **Single trig edits on track 1 step 1 change these payload bytes:** velocity at 196 (`ff`->`33`), pitch at 132 (`ff`->`3e`), length at 260 (`ff`->`1c`), microtiming at 324 (`00`->`01`). An earlier report of the trig word at bytes 4 and 5 was not confirmed by the new capture. `[hw]` (bytes) / `[?]` (meaning)

## Trig keys, MIDI input and an unused jump (OS 1.54, 2026-12-30) {own-findings-1230}
*Not independently checked: this section rests on the owner's unpublished notes only.*

- **Auto channel is at `0x4197c6fc`; the tracks' channels follow.** A track's parameter object comes from `0x4000d19c(project + 0xec, track)`, its class is `0x4017ee58`. `[emu]` (digiemu)
- **A trig key plays and records a note through `0x40028b44(object, track, note, velocity, x)`** and ends it through `0x40028bfe(object, track, note)`. `[emu]` (digiemu)
- **The MIDI task picks its handler at `0x400d4954` for DIN and at `0x400d49be` for USB.** `[emu]` (digiemu)
- **Stock holds a finished but unused pattern change at the next step,** as on the Digitakt II: `0x40070492`, flag `0x4199ecfc` ([dt2-dn2-st-routines.md](../common/dt2-dn2-st-routines.md)). A dump over USB can very likely come out wrong here too (SB61). `[doc]` (static)

## Memory map and recovery (OS 1.52A and 1.54, dt_og_plus_plus, 2026-12-30) {dt-og-1231}
- **OS 1.54: `.bss` is `0x40253000..0x439d1000`, zeroed at boot; the main stack starts at `0x48000000`;** on 1.52A `.bss` ends at `0x439902a0`. `[doc]`
- **RAM above `.bss` (`0x439d1000` up) is not cleared and survived an OS update on a unit** (I396). `[hw]`
- **The startup-menu recovery takes DIN MIDI only, not USB,** about 5 to 10 minutes; after a boot-path fault the unit may first have to stay unplugged (I395). `[hw]`
- **The raw NOR/DSPI flash driver of 1.52A sits at `0x400d7fc8..0x400d98f6`;** the project leaves it and the other update ranges unchanged. Where the startup menu's upgrade code lives is not traced. `[doc]`
