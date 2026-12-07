# Model:Cycles and Model:Samples - OS 1.13

Coverage: **first profile** (phase 2). Source: 18nelli18/Modded-Cycles (`RECOVERY.md`, `.agents/skills/*/references/os-map.md`
and `free-space.md`, French lab notes `notes/00`-`notes/56`), read 2026-11-02. Facts the project marks `[FAIT]` (measured or read
from the image) are `[doc]` here, hardware rows `[hw]`. Key {modded-cycles}. Projects: [../../catalog/model-cycles.md](../../catalog/model-cycles.md),
[../../catalog/model-samples.md](../../catalog/model-samples.md).

## Platform
- **CPU: ColdFire MCF54415CMJ250** (chip marking read 2026-09-30): MCF5441x, V4 core with EMAC, 250 MHz, **no separate DSP**. All audio is ColdFire assembly. It is the same CPU family as Digitakt mk1, Digitone mk1, Rytm and A4; the Octatrack is the exception. The MCF54418 reference manual applies. `[hw]`
- Audio: 6 tracks, rendered per 32-sample block (0.67 ms) in the audio interrupt. **The stock OS already takes about 77 % of each block, even when stopped**, because all tracks and effects are computed every block. Peaks reach 99 % with heavy added engines. `[hw]`
- **EMAC runs with MACSR = `0xa0` (signed fractional)**, and Unicorn gets it wrong (the same pitfall as Syntakt, Octatrack and DN2). The project ships its own EMAC model. `[doc]`
- Container: ELE3, text header plus section table (16-byte aligned), with a trailer of zero padding, 4 zero bytes and an **HMAC-SHA256** at a 16-byte-aligned offset. The **key is re-derived from the image itself**, so checksums and HMAC can be recomputed. `[doc]`

## Recovery
- The startup menu lives in flash that OS updates never write. **Hold FUNC at power-on, TRIG 4 = OS UPGRADE, "READY TO RECEIVE".** It listens to **MIDI IN only, never USB**.
- **Model:Cycles' MIDI IN is a 3.5 mm TRS jack** (type A and B both work). A mono TS cable does not work. Use the supplied DIN adapter if your interface has DIN.
- Takes 5-10 minutes; the unit restarts by itself.
- If it stays on "RECEIVING..." a packet was lost: power cycle and send slower (Modded Cycles' flasher pace 1.4 by default, 2.0 when it fails). `[hw]`

## OS 1.13 map (starting points; re-read the project's note before hooking)
| What | Address |
|---|---|
| Section 3 base | `0x40000400` |
| SRAM: 6 track render blocks (32 x 32-bit, stride `0x80`) | `0x80000000`; blocks at `0x80001858` |
| Smoothed parameter words (33 x 6 tracks) | `0x8000100c` |
| End limit for the decompressed image + payloads | `0x40200000` |
| Audio interrupt body | `0x40058ca0-0x40059382` |
| Per-block audio function (smoothing, LFO, voice loop) | `0x4005979e` |
| Voice loop of the 6 tracks `(out, params, trig_mask, release_mask)` | `0x400a7d4a` |
| Machine update / render tables | `0x40118628` / `0x40118610` |
| Parameter descriptors, 56 bytes each | `0x4010dce0` |
| LFO update; LFO state `0x40fde838 + 32*track` | `0x40091ab2` |
| Sequencer event builder (one step = 5,400,000 ticks) | `0x400548ce` |
| Boot screen task (1,032-byte slot; 20 ms timer, 90 ticks, then an end semaphore; Supermodel 3.06 replaces it in place) {supermodel-1120} | `0x40053a6c` |
| Tempo pending / applied (1/120 BPM) | `0x40058bb4` / `0x40058b62` |
| Song tempo as model27 reads it (1/120 BPM; O28) | `0x40149310` |
| Key debounce interrupt (1 kHz); front panel PIT3 at 12 kHz with seven 74HC373 latches | `0x40059e64` |
| DMA timer 0 counter (135.168 MHz) | `0xfc07000c` |
`[doc]` {modded-cycles}

## Free space and payloads
- **Free space is scarce.** The project's main source of code room is **freed sprite masks**:
  - Groups of byte-identical `0xFF` bitmap masks are each referenced by one 32-bit constant. Redirecting that constant to a kept copy renders identically and frees the others.
  - 10 groups, 164 freeable masks, 104-1,024 bytes each.
  - Never write into a kept copy. A registry tool tracks which mod owns which mask.
- Other `0xFF` caves are refused when stock code points into them.
- **Large code is appended to the image and copied to SDRAM at boot** by one shared boot hook (Syntakt engines and MACRO at `0x43000000`, Model-TG at `0x46700000`). A new payload joins the chain rather than adding its own hook. `[doc]`
- Settings that must survive a save go into **proven-unused** bytes of the pattern, project or sound structures (examples: pattern-track byte +512, sound slots 18/27/30/31), declared in a registry so that two mods cannot claim the same bytes. `[doc]`
- **Syntakt engines run on a Model:Cycles:** Modded Cycles reads them from a Syntakt 1.41/1.42 file at build time and places them as a payload. The Syntakt's CPU #2 and the Cycles' CPU are the same core family. `[doc]`
- **The same OS can be installed on a Model:Samples**; the project marks this route experimental. Returning from the Cycles OS on a Samples needs a MIDI interface. `[doc]`

## Load and USB lessons from Supermodel / Modded Cycles (AveyCole, OS 1.13; notes 23 and 35, in French) {supermodel-notes}
- **Every stock voice is rendered every block, playing or not:** about 7,600 instructions each, so six idle voices cost ~45,800 per block. Stock audio takes **~77 % of the CPU at rest**, measured on a unit with a diagnostic load counter (the same figure as in Modded-Cycles' notes). Skipping silent voices cut 77 % of the voice-loop instructions in the emulator; the unit test is still open. `[hw]` / `[emu]`
- **Ported Syntakt engines cost about the same instructions as stock voices (-7 % to +43 %), yet three or more made the unit slow and glitchy.** The likely cause is their much larger memory footprint (cache misses), which the emulator does not time. Another case of rule A34. `[hw]` (symptoms) / `[?]` (cause)
- Units report peaks of 101-108 % of the block budget, with clicks, while the average sits around 73-77 %. **Peaks, not averages, decide.** `[hw]`
- **Stock voices start accumulating into ACC0 without clearing it**, so they rely on an empty accumulator at entry. Leave ACC0 at 0 (as on the Syntakt). `[emu]`
- **USB multitrack glitches** (reported on Reddit after 15-20 minutes):
  - Cause: the OS sends each block to USB right after rendering it, and the 6-channel mod's queue tolerated only 0.2 ms of jitter. With variable engine load (muted tracks, effects off) frames went missing.
  - Fix: send at a fixed time at the start of the next interrupt, align the queue at start-up, and use a 9-slot ring instead of 8. Zero defects in the simulator afterwards.
  - **General rule for USB streaming mods:** decouple the send time from a variable render time. `[emu]` (cause read in the OS, fix simulated)

## A load governor that works, and one that didn't (Supermodel notes 30 and 36, Model:Cycles OS 1.13) {supermodel-notes}
Supermodel's Syntakt-engine bridge measures the audio function every block and fades out a voice when time runs short.
- **Thresholds seen on units:**
  - the sound crackles when a block nears 100 % of its time;
  - a single block at 91 % did *not* crackle;
  - the UI was still fluid at ~86 % sustained load and slows above that.

  `[hw]`
- **Mistake 1: reacting to one heavy block.**
  - Peaks are isolated: a step where several tracks start (the sequencer takes up to ~7 % of a block), or caches the UI flushed between blocks (+4.6 points).
  - By the time the governor sees such a block, it is already over; cutting a voice can't rescue it and is audible.
  - The fix reacts only to a peak that lasts two blocks, or to sustained load. On a unit: "works well", 6 tracks with effects at 89 % peak / 78 % average, no crackle. `[hw]`
- **Mistake 2: an integer moving average that never moves.**
  - `slow += (load - slow) >> 8` with load and average in whole percent rounds every step to 0, or to -1 below the average. The "sustained load" rule therefore never fired on a unit.
  - The emulator test hid it because it pre-set the average.
  - **Keep fixed-point averages in scaled units** (e.g. load << 8), and test them from a cold start. `[emu]`
- **Mistake 3: stealing the quietest voice before the mixer.** That ignores track volume, sends and mute, so a naturally quiet but loud-mixed track (hi-hat, a long tail) always went first, and a muted but still computed track was never preferred. Pick by audibility after the mixer, and prefer muted tracks. `[doc]`
- **EMAC wrappers are not free:** wrapping the reverb kernels in helpers that saved ACC3 and MACSR around every product cost +20-48 % instructions. Save the EMAC state once per block. `[emu]`
- **Finding the worst block on the unit** (note 217, results pending):
  - Seven markers in the audio interrupt read the DMA timer (`0xFC07000C`), and the stages of the worst block are kept for display.
  - One block is 90,112 timer ticks.
  - The same method as digihealth (Digitakt mk1) and dnfw's loadmap (DN2): measure before optimising. `[doc]`


## MIDI map, voice internals and SOLID (model27 notes 65, 71-73, OS 1.13, 2026-11-11) {model27-solid}
- **CC lookup (Model:Cycles):** the CC-to-descriptor table is built at `0x4005a8ce`; CC 16-23 are looked up only in the row of the track's machine, so a shared descriptor on CC 20-23 is never reached, while CC 75-78 reach shared descriptors on all six tracks (`[emu]`, interpreter). CC values are not scaled: the handler `0x4000b568` writes value x 256 and the setter `0x4000b274` clamps to the descriptor's range. Edits send their CC through `0x4000b942`, which reads the stock table at `0x4010dce0`. `[doc]`
- **Stock MIDI map (Model:Cycles):** CCs that reach a track descriptor: 3, 7, 10, 12-19, 65-67, 70, 80, 93 (Solo, by code reading), 102-110; on the FX channel 3, 14, 15, 85-88, 102-110. Stock NRPNs: 1:26-1:30, 1:32-1:39, 3:0, 1:100-1:103. Free next to 74/71: CC 72, 73, 75-79. `[doc]` Disputed: Modwerk saw NRPN 1:30 do nothing on 1.13, whose NRPN handler `0x4000ecb6` is empty (O57). `[hw]` {modwerk-1204}
- **Model:Samples knob CCs** from its descriptor table at `0x40109048`: Pitch 16, Loop 17, Flip 18, Start 19, Length 20, Cutoff 74, Reso 71, Decay 80. `[doc]` (code reading, not run)
- **No CC goes out** for a knob until TRACK SETUP MOUT is on for that track (with ENCS at I+E); stock behaviour, not a bug. `[hw]`
- **Voice internals (Model:Cycles):** amp envelope `0x400a9252`, decay table `0x4011d84c` (DECAY 127 is about 15 s to -60 dB); the VCA `0x400a9430` clears the level in a trig's block, which clicks on a retrig; PUNCH `0x400a967a` (with PUNCH off a TONE track's output is x1/8); the voice loop `0x400a7d4a` keeps trig and release flags for one block only, runs the EMAC with MACSR `0xa0` and leaves acc0 uncleared; per-track velocity gain at `0x40fe4c90 + 2*track`. `[doc]`
- **Cost per 32-frame block** in Unicorn (instructions, not cycles): TONE 5,291, PERC 6,079, METAL 6,431, KICK 7,429, SNARE 7,158, CHORD 8,300; model27's SOLID (an eight-mode struck-body machine on the EMAC) 3,588 for one ringing voice, 51,589 for six tracks of sustained noise. `[emu]`
- **On a unit (2026-11-11):** SOLID with every other model27 card ran on a Model:Cycles; six SOLID tracks, each with a Track FX, and POTS on the delay send averaged about 60 % CPU with peaks up to 75 %. Track FX answered CC 75/76 and NRPN 1:22/1:23. `[hw]`
- **Where SOLID sits:** at `0x43000000` when it is the only added machine (13,216 bytes of code, 2,832 of variables), or as machine 7 at `0x43009680` beside SAMPLE; this is the same SDRAM payload area the Syntakt engines and MACRO use ([RAM-TENANCY.md](../RAM-TENANCY.md)). It takes 80 bytes of the shared freed mask at `0x4016cae8`, now 1,016 of 1,024 bytes used. `[doc]` Since release 0.64 SOLID draws its own pictures and its image part grew from 18,812 to 20,512 bytes (model27 REGISTRY, 2026-11-15; REGISTRY lists 112 bytes of the mask for SOLID). {model27-perform}

## The +Drive sample store (model27's sample uploader, OS 1.13) {model27-uploader}
- **A sample in use is locked.** Once a track uses a sample, the Model:Cycles refuses to delete it; a restart unlocks it only if no track uses it anymore (tried on a Model:Cycles with one SAMPLE track, 2026-11-10). An uploader should delete what it can and name the locked files rather than stop. `[hw]`
- Uploads become 48 kHz mono samples; Chromium decodes neither AIFF nor 64-bit float WAV, so model27's page converts those itself before handing them on. `[doc]`

## Pads, preview notes and the shared sine (model27 notes 60 and 66, MAIN OS 1.13, 2026-11-12) {model27-preview}
- **Pads and TRIG keys:** the pads play and end notes through `0x4001d05e(view, track, note, velocity, speed)` and `0x4001d0fc(view, track, note)`, called only by the pads' handler `0x4001d180`; the TRIG keys in keyboard mode use `0x40019e7a` (on) and `0x40019c84` (off). Each of the note-on routines begins with `lea -16(sp),sp ; moveq #5,dN`, a clean 6-byte hook site. `[doc]`
- **Note ranks:** the audio side's event loop keeps, per track, the rank and note that hold it (`0x40fe4c9c + 4t`, `0x40fe4cb4 + 4t`); sequencer notes are rank 1, notes played live rank 2, a note of lower rank is dropped, and a note-off frees the track only with the same rank and note. That is why a held pad or TRIG key pauses the track's own trigs on every stock machine. `[doc]`
- **Preset preview:** the PRESET browser's cursor preview `0x400a63ac` reads the entry as a preset (`jsr 0x400a3052` at `0x400a6426`) into one of two 100-byte buffers and marks it (`*0x40fb5a04`); a live note on the active track carries the mark and the audio side copies its 66 parameter bytes into `0x800015ae + 66t`. A sample file fails the preset reader's size check (48-160 bytes). model27's SAMPLE 0.16 hooks `0x400a6426` to preview +Drive samples; flashed and checked on a Model:Cycles 2026-11-12. `[hw]`
- **Knob writes and preview notes:** the parameter write `0x40059534(value, track, k)` writes straight into the voice's targets `0x800015ae + 66t + 2k`, so a turned knob reaches a note that already plays. A preview note, though, takes its 66 bytes from the OS's own preview buffer (`0x40058a0a`), into which the OS copies the browser's sound (two buffers take turns), so the next preview note plays the knobs as they were when the cursor arrived (I88). model27's SAMPLE 0.17 writes the track's sound (k 0..32, except the key, k 25..27) into that buffer on each tick; flashed on a Model:Cycles 2026-11-13, knob changes are heard on the next preview note. `[doc]` (read in OS 1.13) / `[hw]` {model27-sample017}
- **The OS sine `0x8000eee4`** (257 Q31 samples in SRAM, copied from the image at boot) is the default wave of every voice operator: the voice reset `0x400a7ab8` (at boot and at each machine change) points all four operators' wave pointers (voice + 168 + 120j) at it. Only KICK (`0x8000eae0` on one operator), METAL (`0x8000f2e8` on two), PERC (`0x4012024c`, in DDR, on one) and CHORD (its own frames) set other waves; SNARE and TONE play only the sine. The waves `0x8000eae0`, the sine and `0x8000f2e8` sit back to back, 1,028 bytes each, after CHORD's last SRAM frame. A mod that rewrites the sine changes every machine. `[doc]`
- **A note and its immediate note-off in one batch leave the note held with GATE on.** `0x40092116` chains both into one batch, so one pass of the event loop sets the trig and the end bit; the voice loop `0x400a7d96` writes them as +0x34 (trig) and +0x3c (end), each for that block only; the amp envelope `0x400a9252` sets "released" (+0x244) only when +0x3c is set and +0x34 is clear (`0x400a92ee`), so the end is dropped, and with GATE on (+0x24c) the envelope stays in hold (state 2 at +0x23c). A mod that ends a note must raise the end in a later block than the trig (I113, A67). `[emu]` (envelope run block by block) / `[hw]` (behaviour and fix, 2026-11-15) {model27-chips}
- **One-Shot 0.18 also hooks the TRIG keys' release** at `0x40019c84` (reached only through a5 from the keyboard release `0x40019d10`; stock bytes `4feffff07005`). `[doc]` {model27-chips}

## Knob value display, fonts and CHIPS (model27 notes/83, OS 1.13, 2026-11-16) {model27-chips}
- **Knob display:** a track parameter object (vtable `0x400fd134`) shows a knob through three entries: +60 `0x4000a70e` text, +64 `0x4000a66a` the drawn value, +68 `0x4000a6b0` the picture; four vtables hold them (`0x400fd108`, `0x400fd170`, `0x400fd1d8`, `0x400fd240`). The value window `0x4001d818` draws the picture at (32,19) and the value at (96,34). `[doc]`
- **Fonts** are descriptors {width, height, widths, offsets, columns}: `0x401429ec` 16x22 (the value window's big font: capitals, digits, only `m` in lower case), `0x40141b08` 12x22 narrow (no lower case), `0x4014120c` 7x9 and `0x40140ab0` 5x9 (with lower case), `0x40143d28` 6x10. `[doc]`
- **CHORD's SHAPE** is descriptor 72 (`0x4010eca0`, 0..37, CC 17); its chord table at `0x4012142c` holds 38 x 4 int32 Q26 ratios, rows 3..37 exact equal-tempered intervals of 1 to 19 semitones, rows 0..2 its unisons. `[doc]`
- Unicorn cannot build 12 of the 304 stock value windows (descriptors 15, 32, 42/PITCH; a null read in `0x40071c10`): a test limit, not a fault. `[emu]`
- **CHIPS' cost per 32-frame block** in Unicorn (TONE 5,291 for comparison): a square 1,672 instructions (0.32 x TONE), with the bass 2,215, bass above 750 Hz 4,052, a paused voice 226; six tracks with arpeggio and bass 13,404 against six TONE tracks 31,746. The OS chain (AMP_ENV, VCA, PUNCH) plus update are about 1,200 of a square's 1,672. Not measured on a unit. `[emu]`
- **Level against TONE** (BS.1770, note 60, DECAY 127): TONE -22.8 LUFS at 261.6 Hz; PERC (134.6 Hz) and CHORD (130.7 Hz at note 48) sound an octave below TONE, and CHORD is 7.7 dB quieter. SOLID's +6 dB on PUNCH's output stage (+0x2a4 = `0x40000000` instead of TONE's `0x20000000`) was too loud for a square on the unit, so CHIPS uses TONE's. `[emu]` / `[hw]` (listening)

## Kits, patterns and Perform Kit (model27 notes 71 and 81, Model:Cycles OS 1.13, 2026-11-14) {model27-perform}
- **Memory:** 96 patterns at `0x406fa040` + 30,710 x n; 96 kits at `0x409c9c80` + 7,094 x n (accessor `0x400d1bb8`). A kit is a 28-byte head (version, name, six levels), six 100-byte track sounds from +28, the effect block at +628..693 and a pool of 64 lock sounds from +694. `[doc]`
- **Kit changes:** the sequencer takes (pattern, kit) pairs through `0x40055cd6` into the table at `0x40a7863c` (8 bytes an entry; stopped: `0x40055c38`); playing pattern at `0x40a7887c`, playing kit at `0x40a78888`. Each track takes its new sound at its next trig. `[doc]`
- **Kit mirror:** each kit has a 7,680-byte saved form; every serialisation (Save Pattern, temp save, project save, the power-off backup, SysEx) goes through `0x4005b2ae`. A mod that writes a kit must send the change notice (`0x40009252` / `0x40009600` / `0x40009630`) or the mirror keeps the old bytes. `[doc]`
- **SETTINGS key:** isKeyHeld(13) answers 0 on the unit; a mod must track SETTINGS itself through the key-code accessor `0x4007240c`. SETTINGS opens its menu on a tap; held 1 s it asks to save the project. `[hw]`
- **Main screen:** draw `0x4001b22a` through the vtable slot `0x400ffe30`; SAMPLE's own main draw never calls the stock body, so hook the slot, not the stock draw. Fill `0x40070dea` inverts on a negative colour. `[doc]`
- **Hooks that replace a move must keep the CCR:** Perform 0.1's sequencer hooks changed the X flag that the stock move.l leaves alone (found in the emulator, fixed before release). `[emu]`
- **Perform Kit's cost:** a kit change 1,132 instructions in the sequencer interrupt, 5,906 per serialisation. Ran on a unit alone and with every model27 card on 2026-11-14. `[emu]` / `[hw]`
- **Official OS and added machines:** per the README a project that still names an added machine (SOLID too) can freeze the MACHINES page on the official OS. `[doc]`

## MAXSAW, PUNCH and the output stage (model27 notes/84, Model:Cycles OS 1.13, 2026-11-16) {model27-maxsaw}
- **PUNCH `0x400a967a`, per frame:** x × 4 × the word at voice +0x2a0, saturated (PUNCH off ×1, on ×3: its drive), then × the transient envelope × voice +0x2a4, a plain gain after the saturation; the voice loop then halves the voice. TONE sets +0x2a4 to `0x20000000`; MAXSAW uses `0x7fffffff` (×4, the top), so a track's output is the core's value / 16. `[doc]` (read 2026-11-16; MAXSAW's chain checked block for block against TONE's in Unicorn `[emu]`)
- **Clipping before the envelope cannot be undone later:** an added machine's saturation sits where its core goes onto the bus, before AMP_ENV, the VCA and PUNCH; Volume + Dist (`0x40056f58`) and Track Level (`0x400567ba`) act afterwards, in the mixer. Keep headroom inside the machine. `[doc]`
- **Where MAXSAW sits:** as the only added machine at `0x43000000` (code 8,546 B), variables at `0x43036000` (836 B, among them 92 B of state a track and a shared 128-byte sub buffer), 16,468 B added to the image; it takes 112 B of the shared freed mask at `0x4016cae8` (still 1,016 of 1,024 B used), k 32 bit 8 of a sound for its Sub switch and record slot 18, as CHIPS does. In model27's full build it is machine 9. `[doc]` (model27 REGISTRY)
- **MAXSAW's cost per 32-frame block** in Unicorn, with the frame loops in assembly on the EMAC: one voice 2,567 instructions with Sub off, 3,284 with Sub on, a trig's block 3,391, paused 207; six tracks with Sub 19,704 against six TONE tracks 31,746 (0.62 ×); 280 B of stack below the voice loop. The same machine in C cost 4,791 a voice (0.91 × TONE): moving seven oscillator phases into registers halved it. Not measured on a unit. `[emu]`
- **Level against TONE** (BS.1770, note 60): MAXSAW at its defaults is 4.9 LU below TONE with its peak 1.4 dB above TONE's; all seven sawtooths in phase at a trig (CONTOUR 0) bring the bus to about -0.5 dBFS before the chain, and with the Sub and little detune a trig's start can saturate briefly at CONTOUR 0 to about 24 (simulated over 10,800 trigs). `[emu]`
- **On a unit (2026-11-16):** recordings of MAXSAW with Sub matched the host core within 0.6 dB in third-octave bands; the first Sub (the centre sawtooth shifted two octaves down) sounded as buzz and crackle, the second (an extra naive sawtooth through a 2-pole low-pass at the note) was kept. Release 0.69 was flashed from the page with every card. `[hw]` (I125)
- **The knob popup has two lines:** the machine's name on the first, the knob's long name on the second; six characters fit for a machine name on the device (SAMPLE, MAXSAW). `[hw]`

## Machine bugs fixed in Modded Cycles Techno Edition v1.3 (Model:Cycles OS 1.13, 2026-11-16) {mcte-v13}
- **A feedback tail must be made to die:** in the RUMBL machine, with Rumble Level and Tail Pitch up, the tail could keep humming very quietly for ever and keep costing CPU; v1.3 makes it die away. A voice that never reaches silence never frees its CPU share. `[doc]`
- **Knob mappings with a jump:** the 909 clap's DECAY (and the clap and tom CONTOUR, the Tail extra) got shorter past the middle of the knob, and METL2's SHAPE above about 98 turned the hit into full-scale noise. Check a machine's parameters over the whole 0-127 range, not only the default. `[doc]`

## Modded Cycles Techno Edition v1.4-v1.6: projects across firmwares, CPU budget (Model:Cycles OS 1.13, 2026-11-17) {mcte-1118}
- **Stock OS 1.13 opening a track with an unknown machine number** does not crash: the track plays CHORD with the wrong settings, the MACHINES screen shows *Error* and the knobs do nothing; turning LEVEL/DATA on the MACHINES screen lands the track on CHORD with its own settings. `[doc]` Disputed: with Modwerk's added machine 6 stock froze on the MACHINES screen (O58, I291). `[hw]` {modwerk-1204}
- **Stock drops what it does not know on save:** the official OS ignores a mod's added per-track settings (track filter, extras, insert FX, sidechain, master EQ); an LFO aimed at the mod's track filter moves another parameter on stock; saving on stock erases those settings, so back on the mod they load at defaults. `[doc]`
- **Flashing does not change the open project:** after a flash the Cycles reopens the project it was on, made on the old firmware. Load or start a project made on the new firmware before playing, and answer NO if asked to save the old one. Settings on the Mods page (a SETTINGS row) are kept by the unit, not by a project. `[doc]`
- **Mods number added machines their own way,** so a track saved on one mod can open as a different machine on another; set tracks to the six stock machines before switching. `[doc]`
- **Six stock machines plus the rest of the OS count about 74 % of the CPU** in the mod's budget; a 70 % default limit greyed out every heavier machine on a project made before flashing, so v1.4.1 defaults to 80 % (I140). Consistent with ~77 % at rest measured by Supermodel. `[hw]` (user report) / `[doc]` (figure)
- **Attack stage after the insert effect, on every machine including the six stock ones** (v1.6): 0 off, 1 = 1.4 ms, 64 about 53 ms, 127 = 2 s; restarts on each note; saved with the sound, p-lockable, LFO and velocity targets; CC 29 / NRPN 1:22. Tested on a unit before release. `[hw]`
- **Sample playback parameters live:** SAMPLER's Start, End and Loop Start now act during a note (before v1.4 only at the next trig); one sample per track, up to about 71 s. `[doc]`
- **Insert-effect state lost on reload:** a sound saved with the RAT insert effect came back with the effect OFF; fixed in v1.6. Check every new enum value survives save and reload. `[doc]`

## TERRA, far tables and the payload's limits (model27 notes/85 and 57, Model:Cycles OS 1.13, 2026-11-17) {model27-1118}
- **The code window is 204 KiB:** added machines and the builder's parts lay out code and tables from `0x43000000` to `0x43033000` (the registrar's part follows there); package variables start at `0x43036000` (+0x36000). With SAMPLE, SOLID, CHIPS, MAXSAW, the effects, Track FX, CPU, RESAMPLE, Transpose and Perform Kit only 34.7 KiB of the window was left. After TERRA 10.3 KiB is left with every offered card. `[doc]`
- **Far tables:** the boot hook clears the whole payload, from `0x43000000` to the end of the variables, then copies each image part to its place. So a large read-only table can live in the variables' room, above the code window, and still be filled at boot. model27 puts sections named `.far*` at offset 0 of the package's variables. A far section may hold no relocation of its own. The extra boot copy (50 KiB) is reckoned to take milliseconds. `[doc]` (boot copy time `[?]`)
- **Cache:** the code window and the variables' room are both SDRAM, copyback cached (model27 notes/23), so moving a table between them should not change its read cost. `[doc]`
- **Limits above the payload:** CHORD Tables claims RAM from `0x43400000` and SAMPLE's pool starts at `0x43800000`; the composer refuses a payload that runs into a claim. With every offered card and TERRA the payload ends at `0x43176c58`, and the MAIN OS is 2,000,484 bytes (image limit `0x40200000`). `[doc]`
- **Where TERRA sits:** as the only added machine, code 19,178 B at `0x43000000..0x43004aea`; far table and variables 51,072 B at `0x43036000` (payload ends `0x43042780`); 75,584 B added to the image. As machine 7 next to SAMPLE its far table is at `0x43045520`. It takes 120 B of the shared freed mask at `0x4016cae8` (REGISTRY: still 1,016 of 1,024 B used). The wavetable data are 50,688 B; they do not shrink to fewer bits, since every wave uses the whole 11-bit range of its differences. `[doc]` (placement checked in Unicorn `[emu]`)
- **TERRA's cost per 32-frame block** in Unicorn (TONE 5,291, CHORD 8,300): 3,325 instructions at the defaults (one surface), 5,953-7,064 between two surfaces, 7,941 with AUX mixed in, at most 8,838 (COLOR moving every block with AUX), paused 185; six tracks 42,384 against six TONE 31,746 (1.34 ×); 364 B of stack below the voice loop. `[emu]`
- **On a unit (2026-11-17):** six TERRA tracks, one trig each, between surfaces 5 and 6 with AUX mixed in (the dearest steady setting in Unicorn): the CPU page showed **CPU 67 %, PEAK 80 %**. Six SWARM tracks had shown 72-75 % (notes/82). `[hw]`
- **Hand-written assembly lost:** a ColdFire assembly loop for two surfaces gave the same bits as GCC's loop but took 4,957 instructions a block against GCC's 4,767. GCC kept nearly everything in registers. Splitting the loop by feature (AUX on or off) also cost more. Measure before you rewrite in assembly. `[emu]`
- **Level against TONE** (note 60, Unicorn): TERRA reaches TONE's peak (-18.1 dB) wherever the path's radius is full; loudness -3.9 to +2.4 LU of TONE across the surfaces; with PUNCH on, peak -9.1 dB. Output stage as MAXSAW (`+0x2a4` = `0x7fffffff`). `[emu]`
- **No click at a trig (I144):** an added machine whose output runs on through a trig clicks through the stock VCA `0x400a9430`, which cuts the level at a trig and jumps at the attack. TERRA 0.2 clears voice `+0x34` and `+0x38` only for the VCA call and puts them back before PUNCH, so the VCA ramps from its last level each block. AMP_ENV and PUNCH still see the flags. Heard on a unit: clicks gone (2026-11-17). Side effect in Unicorn: in a trig's block the envelope decays one block more (about 1.3 % at DECAY 30), since AMP_ENV sets it full only in the next block. `[hw]` / `[emu]`
- **OS update packets are numbered in two 7-bit bytes:** past 16,383 the high byte leaves the MIDI data range and the `.syx` is broken. Numbering starts at 114, so at most 16,270 packets fit. model27's builds are about 8,300 packets; the commit says Supermodel's large files hit the limit. model27's flasher now refuses a file past it. `[doc]`
- **Model:Samples running the Cycles OS (notes/57 section 7, from notes/41 section 1):** only the running OS checks an update, with its own key. A Cycles OS on a Samples that checks with the Cycles key (installed by hand, or by a tool without the 32-byte key change) refuses the Samples-signed return, and nothing is written. The Samples OS packed in the Model:Cycles container is accepted by such an OS, and the Samples bootstrap boots it (`[emu]`, group 7 of model27's crossflash test). What the unit answers on USB when the key is wrong is not known; model27 assumes an error at the last block. Modded-Cycles, Supermodel and PPPCCC apply the 32-byte change; the Techno Edition supports only the Model:Cycles (read 2026-11-17). `[emu]` / `[doc]`

## VOSIM, eight dispatcher slots, the popup's name limit (model27 notes/86, 63, 57, 37, Model:Cycles OS 1.13, 2026-11-18) {model27-1119}
- **The dispatcher holds eight machines** (dispatch 0.4): five tables at +4/+36/+68/+100/+132 in a 164-byte block; a ninth machine is refused; the registrar still allows six added machines, numbered 6 to 11. A full build with every card booted on a unit and every machine could be chosen. `[emu]` / `[hw]`
- **The knob popup splits a long name at every space,** so a third word lands on an off-screen line; the second line must be one word, 7 characters look right, 8 fit (VOSIM's "Vosim Formant 1" showed as "Formant"). `[hw]`
- **Where VOSIM sits** as the only added machine: code 3,406 B at `0x43000000..0x43000d4e`; far table (8,224 B) and variables 8,560 B at `0x43036000` (payload ends `0x43038170`); 17,360 B added to the image. As machine 7 the far table moves (`0x43045520` next to SAMPLE, `0x430363e0` next to CHIPS, `0x43036344` next to MAXSAW, `0x43042780` next to TERRA). With every card the payload now ends at about `0x43178a84`; the full build's MAIN OS is 2,012,644 bytes. `[emu]` / `[doc]`
- **VOSIM's cost per 32-frame block** in Unicorn: 2,910 instructions at the defaults, at most 2,982, 183 paused, flat across settings; six tracks 0.55 x six TONE. Here hand-written assembly beat GCC (58 against 77 instructions a sample, same bits) because GCC spilled registers in this loop; compare TERRA, where GCC won. Measure both. `[emu]`
- **Model:Samples return on a unit:** the normal way back from the Cycles OS to the Samples OS worked on a real Model:Samples (2026-11-18); the second, automatic way (for a Cycles OS put on with the Cycles key) is not yet tried on a unit. `[hw]`
- **First USB OS send stalls at 0-1 %** on a tester's Model:Samples with every flasher of the Modded-Cycles protocol; the second send always works (I156). The cause is open (perhaps the first reply after reopening the MIDI ports is lost, or the unit answers slowly on first start); model27 0.73 waits 2 s, reopens the ports and resends the whole file once, which is safe because nothing is written before the user confirms on the unit. `[hw]` symptom / `[doc]` fix

## Chord Joy: the keyboard slot, parameter writes and smoothing (model27 notes/87, Model:Cycles OS 1.13, 2026-11-19) {model27-1120}
- **Parameter smoothing hides a value set just before a live note.** The parameter object's setter `0x4000ba7a(obj, desc, value, t, rec)` stores the word in the sound and notifies its observers; `0x4000e2ec` passes it to `0x40059534`, which writes the voice target `0x800015ae + 66t + 2k` at once. The audio side then smooths every target each block in `0x40058474` (one-pole, `0x03d7` / `0x7c29`; state long `0x800011e8 + 4j`, j = 7 + 33t + k, the word in its high half), and the machines read the smoothed word. The OS snaps the state to the targets only when a note brings another sound (`0x40058a0a` -> `0x400582d0`). So a live note on the track's own sound starts on the old value and slides to the new one within a few blocks; a knob turned well before the note, or a lock set by the sequencer at the trig, has no slide. Fix used by model27: after the set, write the state long of (t, k) to the new word << 16 before the note's event (one aligned long, written from the UI task). Heard on a unit, fix confirmed on a unit 2026-11-19 (I160). `[doc]` (read in OS 1.13) / `[hw]`
- **SHAPE is k 12** (descriptor 72 in the descriptor table `0x4010dce0`, 56 bytes an entry, k at +4); a set takes the value row << 8. CHORD's SHAPE rows run 3 to 37 (3 minor, 4 major, 6 sus4, 8 dom7, 16 major 6th, 19 diminished, among others). In a track's sound the machine is at +38 (CHORD = 5) and k 32 at +84. `[doc]`
- **KeyboardView's key handler** is reached through the vtable slot `0x400ff9cc` (vtable +8); the stock handler is `0x4001a0d2`. TRIG n arrives as code 15 + n; the note is (code - 16) + 34 + KBT, played by `0x40019f44` and released by `0x40019d00(view, key)`. In the event, +12 is the code and +16 the flags (bit 1 press, `0x28` repeat or long press). Chord Keys, Transpose and model27's CHORD+ all take this slot; model27 chains them (Chord Joy, then Transpose, then stock), Chord Keys replaces it. `[doc]`
- **Live recording path:** `0x4000f4b8` -> live-rec check `0x4006ba76` -> step `0x4000cfcc`, trigless `0x40017bb0`, lock `0x4001646a`; a parameter set with rec on puts a lock on the current step. `[doc]`
- **Two packages that extend the same stock machine cannot be composed** by model27's builder, so Chord Joy went into CHORD Tables' package (chordtables 0.5: 8,456 bytes of payload, was 4,756). `[doc]`

## A Model:Cycles firmware on a Model:Samples (Modded Cycles Techno Edition v1.6.2, OS 1.13, 2026-11-18) {mcte-1119}
- **Same hardware:** the Techno Edition's Cycles firmware, packed inside the official Model:Samples OS 1.13 file (the Modded-Cycles packing; Elektron's code checked by SHA-256 only), turns a Model:Samples into a modded Model:Cycles; bootloader, startup menu and signature stay Elektron's. Installed through the startup menu over MIDI IN (FUNC at power-on, TRIG 4, READY TO RECEIVE), whatever OS the Samples runs; the unit restarts by itself 1-3 minutes after the transfer. `[hw]` (2026-11-16 and 2026-11-18)
- **After that Transfer cannot update it;** use the startup menu. A Model:Cycles running the Samples OS would take such a file and then refuse Cycles firmware over USB until the Cycles OS is reinstalled over MIDI. Going back: the official Samples OS through the startup menu, after moving tracks off added machines. `[doc]`
- **Stereo samples played an octave low** on SAMPLER, GRANULAR and WAVETABLE (half speed); v1.6.1 mixes stereo to mono on load (a slot holds about 35 s of stereo, 71 s of mono). `[doc]`

## Mute, LFO waves and the 707 (Modded Cycles Techno Edition v1.6.3-v1.9, Model:Cycles OS 1.13, 2026-11-19) {mcte-1120}
- **The Cycles' mute only holds back the sequencer's trigs:** a voice that sounds without a trig (the Techno Edition's ATMOS drone with GATE on) kept playing on a muted track, even across a pattern change. v1.9 ends such a drone on mute and fades its reverb tail in about a second; trig-played notes ring out as usual (I162). `[doc]` (user report; fix tested in emulation only)
- **Stock OS 1.13 reads an LFO WAVE value it does not know as RND:** the mod's Turing Machine waves (T3-T16, past RND) saved in a sound play as RND on the official OS. `[doc]`
- **Lo-fi by rate and bit depth, not samples:** the 707 machine synthesises its six parts at 24 kHz and 8 bits (cymbals 6 bits), the original's grain, with no 707 sample. Tested in emulation only. `[doc]`


## Model:Samples 1.13 mods: recovery and LOCKS (2026-11-25) {ms-mods-1125}
- **Recovery path named by a Model:Samples mod author:** hold FUNC at power-on for the STARTUP MENU, press TRIG 4 (OS UPGRADE) and send the stock OS 1.13 `.syx` over 5-pin MIDI, not USB. The mods change only the main OS. `[doc]` {ms-mods-1125}
- **LOCKS folder:** holds 20 samples; a pad sample assigned to a lock from the +Drive is loaded a second time (SB41). `[doc]` {ms-mods-1125}

## Modwerk's Model:Cycles base: core-mc 0.3, a USB MIDI link, module trials in RAM (OS 1.13, 2026-11-23/25) {modwerk-1126}
- **core-mc 0.3 hook sites (elekloader v0.11.0):** boot `0x4000052c`, tick `0x400075f0`, draw `0x4000765c`, key `0x4000817a`, encoder `0x400081ce`; DMA timer 0 stays stock's (`NO_DTIM0`). A collection's number in `mod.json` is one entry's size in bytes (4, a handler address), not a handler count: Modwerk's first build set it to 8 and the linker would have refused every module. `[doc]` {modwerk-1126}
- **Key-LED frame:** stock clears the key LEDs with a call at `0x40006a6e`, then the views set theirs; Modwerk's `ev_key_leds` runs between the two, the first setter wins. A test module blinking TRIG 16 there ran flashed on a unit in every view. `[hw]` {modwerk-1126}
- **SysEx in (OS 1.13):** stock's MIDI input hands every complete SysEx to its router `0x400812f6(msg, len, port)`; USB requests arrive with port 2. The router serves Elektron's `F0 00 20 3C` (Transfer, OS upgrade, screenshot) and `F0 7E`; Modwerk takes its first two instructions for its own `F0 7D 'MWL'` messages. `[hw]` {modwerk-1126}
- **SysEx out from two tasks:** stock's send `0x400828fe` cuts a message into 144-byte parts; for USB each part is written by `0x40003396` under stock's USB lock (mutex at `0x422ff010`), which is free between parts. `0x40003396` keeps its SysEx state across calls (`0x404a096c` = `0xF0` while a SysEx is open), and stock's replies to Transfer leave from the MIDI task while the UI task also sends, so a multi-part reply from another task can tear both. Modwerk's link holds the lock for its whole reply and waits (up to about 1 s) while another SysEx is open; with Transfer connected, 419 link requests went through with none dropped. `[doc]` (read from the code) / `[hw]` {modwerk-1126} See rule F8.
- **UI queue and keys:** the UI task's queue sits at `0x40148cd0`, `queue_put` `0x40001fba`; messages are `{type 0 key / 1 encoder, id, flags or signed step, time}`. `is_key_held` is `0x4007faf4` (table `0x4010ae5c`, codes 0-38, panel bitmap `0x40f95744`). Key codes: FUNC 1, TRACK 2, PATTERN 3, RETRIG 4, TRIG n = 15 + n; encoders 1 LEVEL/DATA, 2-15 the knobs (2 PITCH, 13 CHANCE, 14 REVERB, 15 DELAY seen on a unit). `[hw]` {modwerk-1126}
- **Kernel and caches:** the task switch saves d0-a7 at TCB + 0x0c, the running task at `0x422fef30`, ready lists from `0x422feec8`, twelve tasks created through `0x400019ec`; CACR `0xa50ce100` at boot, so DDR's mirror at +0x0800_0000 is uncached; the audio interrupt runs at level 5; stock's `.data` image starts at `0x4019b590`. The sequencer's playing words are `0x40a78874` and `0x40a7883c`. `[doc]` {modwerk-1126}
- **Audio load:** the audio interrupt calls the audio function at `0x40059382`; one codec block is 90,112 DMA-timer ticks. Measured on units: 71.6-74.7 % a half second, the dearest block about 80 %, the same stopped and playing, since every voice runs all the time (matches the 77 % above). `[hw]` {modwerk-1126}
- **OS upgrade in RAM:** stock keeps an uploaded OS at `0x4028da80` and asks "Upgrade OS now?"; NO keeps the running OS without a restart, YES flashes. The bootstrap stages the flashed packed MAIN OS at `0x40200000` on every boot. Modwerk's RAM boot copies the container to `0x46000040` with a mailbox at `0x46000000`, resets, and its `ev_boot` handler unpacks the MAIN OS over `0x40000400`; a power cycle brings the flashed OS back. Ran on a unit (upload 3.2 s). A RAM boot refused after the upload left the stock question on the unit, and YES there flashed (I221). `[hw]` {modwerk-1126}
- **Module trials:** modules load to a 64 KiB pool (16 at most, 32 KiB staging) in the 256 KiB mod area, on trial; ten seconds without a host request undo the trial, a pattern playing refuses a change (`unsafe`), a power cycle restores the flashed set. A test module that held the UI tick for 6 s froze screen and keys while audio played on without dropouts. `[hw]` {modwerk-1126}
- **Recovery:** Modwerk names the same path as above: FUNC at power-on, TRIG 4, stock `.syx` into MIDI IN (the 3.5 mm TRS jack, via a TRS-to-DIN adapter). Recovery after its base is not tested. `[doc]` {modwerk-1126}

## Modwerk's Model:Cycles base on its own source (OS 1.13, 2026-11-28) {modwerk-1201}
- **Own core replaces core-mc 0.3:** the same 25 `fw_*` symbols, values, five stock sites and tables (each site named by its stock bytes' length and SHA-256), so modules built for core-mc 0.3 link unchanged; package 94 B `.boot`, 38,250 B `.run`, 115,796 B `.bss`, 8 sites. Not yet run on a unit. `[doc]` {modwerk-1201}

## Techno Edition source, core-mc/ms 0.4 and TELOS (OS 1.13, 2026-12-01) {mcte-1202} {elekloader-1202} {telos-1202}

- **Default machine of a new kit:** Modded Cycles Techno Edition writes a `jmp` at `0x4005a79c` so new projects get EMPTY on all six tracks; its machine-click tool finds its table through that jump. `[doc]` {mcte-1202}
- **PTN to TRK crash:** switching Mod from PTN to TRK in the PAGE menu stopped the unit on v1.16-v1.18 (I277). `[hw]`
- **core-mc/ms 0.4** export file writes, SysEx, crash, restart, project events and `core_tasks`; core-ms has the screen calls too. Set-dirty routine MC `0x40076bee` / MS `0x40075c4e` `[emu]`; image end MC `0x401aa140` / MS `0x401a7640` `[doc]`.
- **+Drive writes:** a DATA write rewrites a 16 KB block, so hosts wait up to 30 s for a reply. The project at boot comes from battery-backed memory with no event. On a LOAD of a changed project, the Model:Samples asks to save first and then warns that changes will be lost. `[doc]`/`[emu]` {telos-1202}
- **Model:Samples boot:** no OS write touched `0x46800000-0x47e00000` during a boot (checked during a boot only, not while samples load or play). `[emu]` {telos-1202}
- **Recovery:** the Models' MIDI IN is a TRS jack, used with the TRS-to-DIN cable they ship with. `[doc]` {elekloader-1202}

## Modwerk's Model:Cycles base released: machine table, P1-P4, screenshot (OS 1.13, 2026-11-24..12-03) {modwerk-1204}

- **Machine table:** Modwerk's base adds machine slots 6-13; it moves the OS's per-machine tables into base memory sized for 14 machines and owns 112 sites (48 references, 48 bounds, 16 detours); its loader refuses a package that touches a site the base holds. An added machine is saved as CHORD where stock reads it (I291, O58). `[hw]`
- **Sound words:** stock uses k 0-22, the base k 23-32 (P1-P4 at k 23-26, the sound word at k 31, Track FX and switches at k 32). CC 16-23 are read only from the machine's own CC row (`0x4005a8ce`), so P1-P4 had to sit in places 4-7 of each row before CC 20-23 reached them. The knob lookup `0x4001e814` needs a jmp (a 4-byte site cannot hold it). `[hw]`/`[doc]`
- **Screenshot:** stock answers Elektron's screenshot request (command 0x04, reply 0x84) with 128 x 64 pixels packed by column, bit 0 the top row; a set bit is a dark pixel, the opposite of the Digitakt. `[hw]`
- **Stock writes its working state back without a save:** a track loaded on stock came back as CHORD on the base until the project was loaded from the list. `[hw]`
- **Footprint:** the base takes 53,701-55,161 B of code, 125,356 B of bss and 94 B of boot code, with a 64 KiB module pool and 32 KiB staging inside `0x47E00000-0x47E40000`. `[doc]`

## Modwerk Control All Config (Model:Cycles OS 1.13, 2026-11-23..12-07) {modwerk-1207}
- **Control All runs through five stock loops:** the mod patches those five loops so tracks can be left out; volume and pan sent through Control All go another way and bypass them. Ran as a flashed OS update on a unit (image CC01, 2026-12-03). `[hw]`
- **Footprint:** 528 bytes of code and 4 bytes of state in the shared DDR area; no address is published. `[doc]`
- **A digiemu restart is not a cold boot:** RAM state survived a restart in the emulator, while a power cycle on the unit cleared it. Test power-on behaviour on a unit or with a cleared RAM image. `[emu]`/`[hw]`
