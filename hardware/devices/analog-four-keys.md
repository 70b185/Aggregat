# Analog Four / Analog Keys (MKI, MKII) - OS 1.56

Coverage: **first profile** (phase 2). Read 2026-11-02 from:
- hugz202/AE-analog-four-mods (`docs/HAZARDS.md`, `docs/FLASHING.md`, `docs/research/digital-path-findings.md`, README), the first public firmware mods for the A4 MK1. Key {a4mods}. Its builds have run on units.
- trigcondition/analog-emu (`docs/A4-PORT.md`, `docs/MK1-PORT.md`), an emulator for the Rytm, A4 and Syntakt. Keys {analog-emu-a4} and {analog-emu-mk1}. These are mostly static analysis and emulator runs; the author tags each claim measured / inferred / community.
- Iced-Cream/analoghealth (README), a diagnostics mod that passed on an A4 MKII unit. Key {analoghealth}.

Projects: [../../catalog/analog-four-keys.md](../../catalog/analog-four-keys.md).

**The short version:** a ColdFire-only machine. There is no DSP chip; the effects and every digital part of the audio run on the ColdFire's EMAC inside one audio interrupt. The voices are analog. The interrupt is ~71 % busy before you add anything. Same platform family as the Analog Rytm (see [analog-rytm.md](analog-rytm.md)).

## Silicon and memory
- **CPU:** ColdFire V4e with EMAC, no FPU, on both generations. analog-emu identifies MCF5441x by code and peripheral use. The A4 MK1 mods assemble with `-mcpu=5475 -mno-float`: that is a V4e ISA setting, and with `-mno-float` an FPU instruction becomes an assembly error instead of a crash on the unit. `[hw]` {a4mods} {analog-emu-a4}
- **No DSP.** No DSP56k strings, no second-CPU loader, no DSP firmware section. `[doc]` {analog-emu-a4}
- **MK1 vs MKII board** (both static analysis, `[doc]` {analog-emu-mk1}):

| | A4 MKII | A4 MK1 / Analog Keys |
|---|---|---|
| OS file | ELE3 container, 5 sections | **ELE2, one section (MAIN OS)** |
| DDR | 128 MB (ACR0 `0x4007e020`) | **64 MB** (ACR0 `0x4003e020`) |
| Boot/config flash | SPI NOR on DSPI0 | parallel NOR on FlexBus CS0, 8 MB at 0 |
| Voice SPI | DSPI1, eDMA ch 15 | DSPI2, eDMA ch 29 |
| Voice frame | 100 x 16-bit words | 100 words, same format |
| Codec | SSI1, 8 words per frame | SSI1, 8 words |
| Display | 128x64 OLED | 122x32 LCD |
| USB | high-speed capable | **full speed only** |

- **MK1: only `0x40000000-0x43ffffff` is cached.** ACR0 covers that range and the default is cache-inhibited, so the effect delay lines (`0x468xxxxx` and up) and any mod state placed beside them are uncached: every access is a full bus round trip. An early chord-oscillator build made ~1,000 such accesses per block per voice; the UI slowed and the unit could crash. **Copy state to the stack once per block, work there, write it back.** `[hw]` {a4mods} ([I11](../INCIDENTS.md#i11-uncached-state-in-a-chord-oscillator-slowed-the-ui-and-could-crash-the-unit))
- **On-chip SRAM is fully used.** The OS fills the whole 64 KB SRAM from its image at boot, so the Digitakt mk1 trick of running audio code from free SRAM (digihealth's FAST AUDIO) has no room here. `[doc]` {analoghealth}
- MKII flash part on one unit: Winbond W25Q64 (8 MB, 256-byte pages, 64 KB sectors), reported by the factory console; the Rytm MKII uses an S25FL128S. Compare conflict O8 in [../CONFLICTS.md](../CONFLICTS.md). `[hw]` {analog-emu-a4}

## Audio engine (MK1 OS 1.55 names; layout the same on 1.56)
- **One interrupt does all digital audio**, per 32-sample block (`[doc]` code reading, confirmed by a probe build on a unit) {a4mods}:
  1. pick the DMA buffer;
  2. run the control block: envelopes, LFOs and per-track levels, which turn each volume into (a) a send gain plus pan and (b) the analog dry VCA words;
  3. generate the four digital noise sources;
  4. run the FX block: the codec's receive frames (eight slots per sample, six used: four voices and the stereo input) are mixed into three stereo send buses, then chorus, delay and reverb run, and only their summed returns go out to the DAC;
  5. send the CV/voice frame to the hardware.
- **The dry voice is analog to the outputs.** The digital side gets a captured copy and returns only the effects.
- **The capture point is before the analog output VCA** (`[hw]`, a probe build that muted track 1's dry in software while its sends still carried the voice). A mod can therefore silence a track's dry path and process its digital copy instead. hugz202's "digital path" mod does exactly that. {a4mods}
- The MKII has the same structure: RX slots 0-3 are the four voices before their VCA, RX 4/5 most likely EXT IN, TX 4/5 the effect returns. `[emu]` {analog-emu-a4}

## Load budget (measured on an A4 MK1 with a probe build, 2026-10-09) {a4mods}

| state | average | peak |
|---|---|---|
| sequencer stopped | 71.1 % | 76.5 % |
| one track playing, reverb send | 71.3 % | 79.4 % |
| one track, all three sends | 71.3 % | 80.9 % |
| all tracks, all sends, reverb decay near max | 71.3 % | 82-89 % |

- The effects run whether anything plays or not, so the cost is mostly fixed; the peaks come from block-to-block variation and preemption. Worst case left: ~11 %, and the UI and sequencer run in that remainder too. `[hw]`
- **Their budget rule:** stay well under ~5 % at peak for new blocks, and prefer *replacing* work (the chorus slot) to adding it. A per-track drive/bit-crush insert is ~1-2 % per processed track. `[hw]` Same lesson as rule A34.

## Where mod code can live (MK1 OS 1.56) {a4mods}
- **Almost no free space.** Mods use the padding between the C++ constructor table and `__bss_start`, a 1 KB gap between chorus lookup tables that no index can reach, and **runs of code the firmware contains but never calls**.
- Treat dead code as free only with both kinds of evidence:
  - static: no call, branch, pointer, vtable entry or switch case reaches it;
  - dynamic: emulator coverage never ran it (seven long sessions, 540 KB of code reached).

  Hash the stock bytes before writing there. `[hw]` (these builds have run on units)
- Most "free" candidates that a cave scan finds turn out to be the ends of tables still in use. `[doc]`
- Keep a registry with every patched address, its expected stock bytes and its owner. Refuse to build when the stock bytes don't match, and verify every detour's return path on the finished `.syx`. This is the same method as rule A31: prove both sides. `[doc]`

## The bootstrap is inside MAIN OS (MK1) - never write into it {a4mods}
- The MK1 `.syx` has one section. The bootstrap (STARTUP menu plus DIN-MIDI OS UPGRADE) is carried **inside MAIN OS**: on 1.56 its version words are at `0x40226958` and its image at `0x40226960..0x40233a30` (53,456 B).
- **At every boot** the startup code compares that version with the one in flash at `0xfff8`. If the embedded one is newer, it **erases the bootstrap sectors and writes the embedded image**. So a mod byte in that range could one day become the recovery path. `[doc]` (code reading)
- 1.56's embedded bootstrap grew 1,424 B over 1.55 and filled a code cave that 1.55 builds used. **Per-version caves are not portable.**
- Don't power off during the first boot after flashing: coming from an OS older than 1.55, that boot may be a genuine bootstrap upgrade. `[doc]`
- Rule A38.

## OS update and recovery
- **Normal:** send the `.syx` with Transfer over USB; this runs inside the installed OS.
- **Recovery:** hold FUNC at power-on, choose `4 ... OS UPGRADE` (TRIG 4), then send the stock `.syx` over **DIN MIDI** (Transfer's legacy OS-upgrade mode). It is served by the bootstrap in flash. Rule A36 holds. `[hw]` {a4mods}
- **Stock MKII 1.56 can hang on its own restart after writing a new OS:** it masks every interrupt and then waits for a serial queue that only those interrupts drain. The unit sits on SUCCESS! REBOOTING, stays on USB, and every MIDI call to it blocks until it leaves USB. Seen twice in about 30 flashes that stock 1.56 ran; the new OS is already written, so a power cycle boots it. Power-cycle by hand, do not reflash, and read the screen before (a screenshot over MIDI would hang). elkflash 0.7 tells this from the USB node alone (exit code 5) (SB23, I103). `[hw]` {elkflash-stall}
- Builds that keep version 1.56 make going back a same-version reinstall. Kits saved on the modded OS load on stock (stock ignores the extra fields). `[hw]` {a4mods}
- **MKII update in the emulator** (`[emu]` {analog-emu-a4}):
  - The OS saves its working state to the card, erases 17 x 64 KB from flash `0x80000` and programs the container page by page, then resets.
  - From the first erase to the last page **there is no bootable OS in flash**; a power cut then needs the DIN recovery.
  - The power-fail handler waits for a running erase.
- The A4 MKII bootstrap never sets the boot-flag bit that 1.56 reads as "Analog Keys" (31 places), so the unit names itself Analog Four. `[doc]` {analog-emu-a4}

## Calibration (MKII, code reading) {analog-emu-a4}
- Read from SPI flash `0x300000`, 3,670 B, magic `RBOW`, the Rytm's checksum rule, **one copy only** (the Rytm keeps two). It holds analog (oscillator levels, PWM, filter), CV-out and keyboard trims. `[doc]`
- **Never write that flash range from a mod**: a lost record means a recalibration. A missing record shows "MISSING CAL". `[doc]`

## elekloader's core on the MKII (core-a4mk2 0.6, OS 1.56) {elekloader-core-a4}
- **Mods' area `0x45650000-0x47C00000` (37.7 MB)** from core-a4mk2 0.6: the gap above the OS's fixed buffers, from its first 64 KB boundary. ddr-canary saw no word change there on a unit through normal use (Overbridge included) and a power cycle (21 Oct 2026). Builds with core 0.5 or older keep the 128 KB at `0x47BE0000`. The flash budget, not RAM, limits a payload. `[hw]`
- **The modified mark:** stock marks the project modified with `0x400a5bba(model, 1)` and keeps the mark in byte `0x4045c8c2`; a load reads it (`0x4003df98`) and asks ANY CHANGES WILL BE LOST or SAVE ... BEFORE LOADING. Stock sets it on every page or track key and after every load; only a save clears it. `[doc]`
- **Every whole save of the live project** ends in `0x400a771a(model, slot, progress)` (file save at `0x400a77e4`); on success it makes the slot active (`0x400a5b74`) and clears the mark. Callers: the save job `0x4003da46` (front-panel saves through `0x4003ecbe`) and the load job `0x4003daf0` (CREATE NEW, then save, for an empty slot; no panel action reaches it on 1.56). `[doc]`
- **Brain::key (`0x40098b36`) drops the view controller's answer**, so a mod cannot tell whether a view took a key, only that stock had it. LEVEL / DATA is encoder 10, or 11 on an Analog Keys (bit 20 of the boot word `0x401ff54c`). `[doc]`

## elekloader's std1 checks on the MKII (core-a4mk2 0.7, OS 1.56, 2026-11-12/13) {elekloader-1115}
- **Load:** about 73 % CPU idle with analoghealth and about 74 % while all six tracks play; the heap stayed flat. Any idle-event handler makes analoghealth read 100 %, because the core's idle loop replaces stock's idle spin. `[hw]`
- **MIDI:** clock out gives 4 sequencer ticks per clock, and the ticks run while stopped too; program changes reach stock (which then selects the pattern) only with PROG CH RECEIVE on; a knob's CC goes out on both ports; a track's notes reach a mod's sequencer-MIDI event only with its SEND MIDI on. Encoder turns under 32 counts make no step. `[hw]`
- **Voices:** trigs on the six tracks start voices 0-5; a held keyboard note keeps its track's trig from playing. `[hw]` / `[emu]`
- **Screen:** 128 x 64 pixels; a LED holds 2 bits, a colour index through a LED slot table and palette, so a lit LED can read 0 (key and LED ids are emulator-only). `[hw]` (screen) / `[doc]` (LEDs)
- **After a fault:** stock's crash printer writes to the front panel's UART; nothing answers USB afterwards, and a power cycle loses RAM. `[doc]`
- A frame-check build that copied voice 2's analog frame words over voice 1's silenced track 1; 0.3 rebuilds stock's words and writes only when they match. `[?]` (unit or emulator not stated)

## ARP locks and MPE on the A4 MK1 (OS 1.56, ClaidArremer, 2026-11-15/16) {a4mk1-arplocks-1117}
Addresses as the mods' registry files state them for A4 MK1 OS 1.56 (hugz202's build framework). The mods are
reported hardware-verified on an A4 MK1; the 2026-11-16 switch rework does not say so.
- **Free per-step lock slots 101-108:** the pattern already saves them and clears them the stock way, so ARP p-locks need no new storage. Stock writes p-locks through a temporary sound that has room only for sound parameters, so locks of ARP values must be written and shown straight from the pattern's lock words (0015 v0.1 went through the stock routines and never stored them). `[doc]`
- **The arpeggiator reads its settings through five `adda.l #0x4096ff52`** (its track-data base); 0015 detours them to a per-track copy with the locked values in. `[doc]`
- **Empty knobs on the ARP page:** knobs I and J have descriptor ids 9 and 10 with stock value 0; 0015 puts knob J on the blank placeholder parameter id 277 (`0x115`), a 4-byte patch at `0x40195050` (expect `00000000`). The knob draw's graphic call at `0x400231ec` (6 bytes, `20522f0c2f0b`) draws LEGATO's on/off switch for graphic id 15. `[doc]`
- **Kit-saved mod bytes:** `0006-fx-slot` saves the FX track's spare storage with the kit; 0013-mpe's kit switch is byte 52 there (nonzero = on). The removed SLD switch used byte 26 + 6t + 5 for track t. `[doc]`

## elekloader's lock service and 0.8 events on the MKII (core-a4mk2 0.5-0.8, OS 1.56, 2026-11-05/16) {elekloader-1117}
- **Mod parameter p-locks work beside stock's:** set, copied, cleared, saved, loaded and played with Param Slide, RANDOMIZE, CONTROL IN, poly locks, another kit layout and an NRPN with a trig held; the value read matched stock's engine copy of a stock parameter on synth, FX and CV tracks. Not yet checked: track clear, SysEx dump out and in, a kit change's and CREATE NEW's clear of locks, a fine parameter, a sound-locked trig's pool sound. `[hw]`
- **Audio interrupt frame:** vector 191 (`0x401013be`); its only exit uses a frame of `0xec` bytes (the Rytm's is `0xb4`). The Rytm's menu-item routines match on the A4 with addresses masked (`OP_NEW` `0x400653b8`, `ITEM_CTOR` `0x4005c7c4`, `MENU_ADD` `0x4005bffa`); the A4 has no manager for the Rytm's function-pointer type, and `0x40164940` is the only one with that code. `[doc]`
- **0.8 on a unit (2026-11-16):** the track-key event and the voice and SOUND SETUP events ran with two test mods. `[hw]`

## elekloader's +Drive loader and new checks on the MKII (drive-loader-a4mk2 0.1, core-a4mk2 0.9, OS 1.56, 2026-11-14/17) {elekloader-1118}
The loader is built and patched but not yet run in the emulator or on a unit; the +Drive facts come from a Ghidra
trace and an emulator watch of every SD command.
- **The +Drive has no file system on 1.56:** stock keeps it as raw 512-byte sectors under one slot store, with 128 project slots and 4,096 sound slots at fixed sectors and the power-off image at sectors `0x7a000` and `0x7c000` (the Rytm's slots too). Sectors `0x3000..0x7a000` (about 238 MiB) are addressed by no stock code and survive FORMAT +DRIVE (watched through boots, saves, loads, Data transfers and a format). drive-loader-a4mk2 keeps its store there: two directory copies of 320 sectors at `0x3000` and `0x3140` (header written last, so a torn write leaves the older copy), a scratch sector at `0x3280`, files from `0x3288` in runs aligned to 4 KB. `[emu]`
- **Raw sector I/O:** read `0x400721a6`, write `0x40072376`; each takes the card mutex and goes through stock's DMA buffer. A write of part of a sector writes the buffer's leftovers after it, so write whole sectors only. `[doc]`
- **Stock's +Drive block writer swallows the footer of a multi-chunk upload:** the write at `0x4001d9fc` takes at most the larger of the bytes still to write and the bytes still to accept; with up to a sector left in its ring between chunks, the last chunk also takes the data container's 12-byte footer, and WriteClose refuses the upload ("Footer was not processed"). A one-chunk upload closes. The loader's 2-byte site at `0x4001da16` makes the bound always the bytes still to accept; a write that fits behaves as before. Traced: an 18,466-byte upload in three chunks had 481 bytes in the ring at its last chunk. `[emu]` (2026-11-15)
- **Data routes:** the route resolver's getter site is `0x40095ec8`; the handler add `0x40019596` moves one owning pointer (the Rytm copies a shared_ptr). An entry's slots: `+0x1c` sees the upload's payload size first, `+0x3c` runs just before stock makes the +Drive writer, `+0x6c` checks the header, `+0x4c` runs only after every byte was written and the content hash passed, and cannot refuse. Each std::function slot holds its own copy of the closure, so per-upload state must live outside it. `[doc]`
- **Boot hook:** core-a4mk2's `ev_boot_drive` runs in main() at `0x401061e8`, before the boot project load `0x400f1b18`, the audio interrupt and the UI (not on a factory boot); SD init's result is at `0x41865e98` (0 = ok). `ev_drive_format` runs in FORMAT +DRIVE after the slot erases. `[doc]`
- **[NO] held at power-on:** main's key bitmap does not hold a key held since power-on. Ask the panel for a full report: `60 01` through main's byte send `0x4000274a`, wait 20 ms (`0x40078064`), test `0x400647a2(0x45)`, then send `60 00` again. A held [NO] also reaches the UI as one NO press. `[emu]` (held reads 1, not held 0; the mode switch itself not yet on a unit)
- **Keys:** LEFT `0x40`, RIGHT `0x41` (read from code), YES `0x44`, NO `0x45` `[emu]`; UP `0x42` and DOWN `0x43` `[emu]` (which is which not yet confirmed). The encoder delta at EncoderEvent +16 is the Rytm's layout, not yet read on the A4. `[doc]`
- **Drawing a GLOBAL row icon:** stock's icon thunk tail-calls the bitmap blit `0x4005aed4` with a Bitmap of vptr `0x401973f4` (one long per column, top row in the lowest bit); a std::string label is built by `0x4018471e`. Font 13 (bold, 6 rows) is the same font on the A4 and the Rytm. `[doc]`
- **Stock lists read a missing row** on LEFT, RIGHT and a turn when they have no rows, so a mod list must never be empty (the loader keeps a placeholder row, as on the Rytm). `[doc]`
- **Mods' RAM split (core-a4mk2 0.9):** the +Drive area runs from the flashed build's RAM end, aligned to 4 KB, to `0x47C00000`. Knob ids: stock 1..`0x126`, core `0x127..0x1ff`, flashed mods `0x200..0x3fff`, +Drive mods `0x4000..0x7fff`. +Drive lock codes are per track kind, `0x70..0x7f` each for synth, FX and CV tracks. `resources.regions` is refused on the A4's +Drive: its free areas lie inside the mods' own RAM, which the link zeroes. `[doc]`
- **Live recording's three pattern writes** (liverec-check): a played note as a trig `0x400a954a`, note/velocity/length into the step's trig `0x400a6a08`, a live p-lock `0x400a690c`; core-a4mk2's `ev_live_rec` can take each. Project model: the kit object's data pointer is at model +`0x16c` +`0x10`; sidecar-a4 reads the kit index at `0x405f5ca4`. The current kit, track and pattern, `ev_kit` at a project load and `core_midi_try_send`'s refusal on an unconfigured port read as expected in the emulator. `[emu]` (OS 1.56, 2026-11-14)
- **Restart:** `core_restart` waits for the +Drive store, the card, the panel link and the UART before it resets; the OS-upgrade restart fix at `0x4007db24` (SB23) is still unchecked on the A4. `[doc]`
- **The loader's two sites as TELOS 0.3 pins them:** the route site at `0x40095ec8` (an 8-byte `jsr`) and the footer fix at `0x4001da16` (2 bytes `60 06`, a `bra.s`). Since 2026-11-22 the loader needs core-a4mk2 0.10. `[doc]` {telos-1122} Update 2027-01-02: TELOS 0.8 (Drive Loader 0.16) needs core-a4mk2 0.15 or newer. `[doc]` {telos-s0102}

## Keeping unsaved project changes over a restart (core-a4mk2 0.10, MKII OS 1.56, 2026-11-19) {elekloader-1120}
- **Working project to the +Drive:** stock's full repack job (`0x40096d90`) packs the working project's RAM image (`0x4045c870`) and the next +Drive copy is written through `0x40106f04`; the boot reads that copy back. core-a4mk2 0.10's `core_project_keep` does this so the +Drive loader's APPLY & RESTART keeps unsaved changes and mods' own fields. Unit run not stated. `[doc]`

## Pattern dump: the kit reference byte (MKI OS 1.55D/1.56, 2026-09-22 and 2026-11-23) {digi-roll-1124}
- Byte 12,962 of the 12,974-byte pattern payload is the zero-based kit reference (not a slot marker): loading Kit 2, Kit 5, Kit 2 on A05 changed only that byte (1, 4, 1) in the stored (0x64) and working (0x6a) dumps. A blank pattern holds 0xFF there; after a note write the unit stored 0, so a write-and-compare fails on that byte (I201). `[hw]` {digi-roll-1124}

## Modwerk's source-built base on the MKII (OS 1.56, 2026-11-28) {modwerk-1201}
- **A4B1 on a unit:** Modwerk's base built from elekloader core-a4 0.5 source (103 patch sites, each guarded by length and SHA-256; 43,472 of 131,072 shared bytes) booted on a user's Analog Four MKII: panel keys and encoders, play and stop with normal audio, save and reload, power cycle; then stock OS 1.56 went back on with Transfer. Downloads stay disabled pending review. `[hw]` {modwerk-1201}

## core-a4mk2 0.12, Drive Loader 0.3 and Modwerk's Scale Loom (MKII OS 1.56, 2026-12-03) {elekloader-1204} {modwerk-1204}

- **Project slots:** slot load `0x400aa196` (LOAD PROJECT; at boot the active-slot byte `0x4045c8c1`), slot clear `0x400205c0` (multi CLEAR and Transfer's clear); core-a4mk2 0.12 holds 30 storage sites. Not yet proven on a unit. `[doc]` {elekloader-1204}
- **Mod bytes in stored items:** a sound's 4 bytes at +0xdc, +0xdd, +0xe8, +0xe9 (generation at +0xf3); a kit's 16 bytes at +0x5b0-+0x5bf (generation at +0x5c4). The Drive Loader links in `ev_boot_drive`, before stock loads the working project at boot. A stock +Drive route entry of kind 2 points at a byte offset on the card, and a Clear erases or zeroes the first sector it points at. `[doc]` {elekloader-1204}
- **Track data:** app pointer `0x418717c8`; the Track object sits at pattern `+0x70 + track x 0x68` and its `+0x10` points to the raw track, where note, velocity and length code are step arrays at `+0x80`, `+0xc0`, `+0x100` (setters `0x400b540e`, `0x400b549e`, `0x400b552e`, UI task only). Trig setter `0x400b71aa`: creating a trig resets its note fields, so set them afterwards. Length codes run 0-62. Stock Clear Track leaves accent flags set. `[emu]` {modwerk-1204}


## TELOS 0.4 on the Drive Loader 0.3 (MKII OS 1.56, 2026-12-04) {telos-1205} {elekloader-1205}
- **TELOS 0.4 (drive-loader-a4mk2 0.3 on core-a4mk2 0.12) runs on a unit,** after elkbench's emulator gate; the README does not say whether per-project mods and the store were exercised. `[hw]` (README statement only)
- **The A4 Drive Loader answers TELOS's SysEx over USB only** (the Rytm's over USB or DIN). A file that is off lists no CRC, because the CRC comes from its `/mods/active` line. `[doc]`
- **A same-name upload needs a free run of its own size,** because the old file is freed only once the new one is in; when there is none the send stops and nothing is removed. Removing a file that is on, or formatting while +Drive mods run, is refused. `[doc]`

## core-a4mk2 0.13 and Drive Loader 0.4: USB detach, cache push by address (MKII OS 1.56, 2026-12-04/05) {elekloader-1206}
- **Take the USB device off the bus before a software restart:** without it the controller stops with the device still attached, the host's hub sees a device that goes silent for the 3-4 s until the new boot starts USB, and behind a hub this has stalled the hub. core-a4mk2 0.13's `core_restart` clears USBINTR and USBCMD's Run/Stop bit (in device mode that drops the D+ pull-up, so the host sees a detach) and waits 100 ms on DMA timer 0 before the reset. `core_restart_now` and the OS upgrade's restart are unchanged. `[hw]` (hub stall as stated) / `[doc]` (fix) {elekloader-1206}
- **CPUSHL by line address, not set and way:** drive-loader-a4mk2 up to 0.3 pushed the data cache with set-and-way operands, which push nothing to DDR on the MCF5441x (probed on a Rytm unit); 0.4 pushes every line of the used layout range and every site line by address. 0.4 not stated as run on an A4. `[hw]` (Rytm probe) / `[doc]` {elekloader-1206}

## Mixer bytes over SysEx (MKII OS 1.56, 2026-12-11) {digi-roll-1212}
- **Working dumps:** pattern request `0x6a`, kit `0x68`, project settings `0x6c`. A kit is 2,410 bytes (version 11) with four sounds of 350 bytes (version 6). Synth track levels are the coarse bytes at kit +20/+22/+24/+26 (CC95 on the track channel); pan is sound +124, 0-127, centre 64 (CC10). `[hw]`
- **Track mutes are bits 0-5 (synth 1-4, FX, CV) of decoded project settings +13** (366 bytes, version 6); CC94 1 mutes, 0 unmutes, and a FUNC+track toggle on the unit flips the same bit. Checked on a unit by digi-roll-studio. `[hw]`

## USB input gain (MKII OS 1.56, core-a4mk2 0.16, 2026-12-15) {elekloader-1216}
- **The Analog Four MKII multiplies the USB input by the coefficient that AUDIO ROUTING's USB TO MAIN [dB] picks (0, +6, +12, +18) and adds it to its outputs after the point where the Overbridge MAIN stream is taken,** with a 24-bit clamp after the sum. `[doc]`

## Chords, voices and MIDI out (MKII OS 1.56, static reading, 2026-12-09) {iced-cream-behaviour-1228}
Read from the code only; nothing here was tried on a unit (not independently checked).
- **A step holds up to four notes.** They share one velocity, length, micro timing, trig condition and set of parameter locks. `[doc]`
- **Only a track in the poly pool plays the whole chord.** A track outside POLY CONFIG's VOICES plays the first note only, and so does a chord in UNISON, which gives every pool voice to one note. `[doc]`
- **Sharing the pool:** when several poly tracks trig together, each first gets its own voice, then the voices of tracks with nothing to play go round to the chords. A four-note chord is complete only if the other three voices are free of trigs at that moment; the later notes of the chord are the ones left out. `[doc]`
- **Voice stealing:** a free voice goes first, otherwise the one allocated longest ago. One mode starts its search at the track's own voice, one goes round, and one takes back the voice that already played the same note. We match these to RESET, ROTATE and REASSIGN by the manual's order `[?]`. `[doc]`
- **MIDI out** sends one note-on per chord note, in order, and all note-offs together, as note-on with velocity 0. `[doc]`
- **Copy, paste and shift** carry the chord notes with the step. `[doc]`

## Open
- Which analog quantity each calibration table trims (inferred from strings only).
- TX slots 0-2, 6, 7 and RX 6/7 on the MKII.
- A4 MKII load figures under its own OS: partly answered (about 73-74 % with elekloader's core and analoghealth, 2026-11-12); stock alone not measured.

## Findings from the full re-read of all projects (2027-01-02)
- **Analog Four MK1, OS 1.56:** hugz202's mods keep their state in free DDR `0x46803000`..`0x4680ffff`, between the FX delay buffers at `0x46800000`, `0x46810000` and `0x468a0000`. It is uncached. `[hw]` {a4-mk1-mods-s0102}
- **Analog Four MK1, OS 1.55/1.56:** The kit's FX block has 16 unused words (indices 10..25) that stock's FX copiers skip, so a mod that stores settings there must patch the copiers or they are lost on save and power cycle. `[hw]` {a4-mk1-mods-s0102}
- **Analog Four MK1:** Sound parameter words 102 and 103 are unused by stock and skipped by the sound converter; mods store per-sound settings there (it must be hooked to carry them). `[doc]` {a4-mk1-mods-s0102}
- **Analog Four MK1, OS 1.56:** The MIDI task calls one of 16 handler pointers at `0x4017b598`, indexed by status >> 4; the stock handler for poly aftertouch (0xA0) is a plain rts, so the unit ignores it. `[doc]` {a4mk1-mpe-s0102}
- **Analog Four MK1, OS 1.56:** In stock poly mode every voice takes bend, mod wheel and aftertouch from the poly track, so they are shared by all voices; per-note expression needs the control loop at `0x400fd162` redirected. `[doc]` {a4mk1-mpe-s0102}
- **Analog Four MK1, OS 1.56:** Full PITCH BEND modulation depth on oscillator pitch is 48 semitones, measured on hardware. `[hw]` {a4mk1-mpe-s0102}
- **Analog Four MK1, OS 1.56:** The MPE mod keeps its state at `0x4680e000` (the same author's ARP locks mod takes `0x4680e200`), in uncached free DDR that holds garbage at boot, so it initialises behind a magic word. `[doc]` {a4mk1-mpe-s0102} {a4mk1-arplocks-s0102}
- **Analog Four MKII:** SysEx dumps from an Analog Four MKII carry device byte 0x06, with the same frame, 7-bit packing and dump/request type ids as the Analog Rytm (0x52-0x5D, 0x62-0x6D). An MKI was not seen. `[hw]` {4plock-s0102}
- **Analog Four MKII:** The unit accepted a changed kit work-buffer dump (0x58) and pattern work-buffer dump (0x5A) and read back what was sent; stored objects were never sent. `[hw]` {4plock-s0102}
- **Analog Four MKII, OS 1.55 and later:** Object format versions and sizes differ between OS releases: a pattern is 12938 bytes in format 8 and 12974 in format 9 (six more bytes per track, the Euclidean settings). `[hw]` {4plock-s0102}
- **Analog Four MKII 1.56:** The A4 drops off USB at a LOAD PROJECT MODS restart, and on a direct PC port Windows' old MIDI handle then fails; a host tool has to open the port again. `[hw]` {analoghealth-s0102}
- **Analog Keys, OS 1.56:** In MAIN OS of the Analog Keys, the embedded bootstrap is at [`0x40226ee8`,`0x40233fc0`) and the UI-board firmware at [`0x401b8a92`,`0x401b9fd6`); the builder treats both as never-write ranges. `[doc]` {chopshop-s0102}
- **Analog Four MKII (OS version of the saved-kit pass not recorded):** Analog Four MKII saved KIT: 2,770-byte frame, 2,415-byte unpacked body, track stride 350 unpacked (400 packed), Filter2 Resonance at unpacked offsets 145/495/845/1195, checksum = sum(packed[8:]) & 0x3FFF. Files generated this way loaded on a unit with the expected values. `[hw]` {rytmrandomizer-s0102}
- **Analog Four MKII, OS 1.55:** Raw values seen in the Overbridge plug-in are not safe to send as NRPN enum values: six enum rows and LFO1 Mode (TRG as raw 0 stayed FREE) gave the wrong setting on a unit, while the continuous CCs matched. `[hw]` {rytmrandomizer-s0102}
- **Analog Four MKI:** A kit sent to the Analog Four with a struct version 5 sound (what +Drive preset files hold) is accepted and stored without an error, but that track gets an init sound. The kit slot needs version 6, so verify the sound's name after writing. `[hw]` {digi-roll-studio-s0102}
- **Analog Four MKI:** A correct 14,843 byte pattern dump sent to the Analog Four at USB speed was ignored silently; the same bytes paced at DIN MIDI rate (3,125 bytes a second) were stored. `[hw]` {digi-roll-studio-s0102}
- **Analog Four MKI, +Drive file API:** The Analog Four's 0x58 write carries u32 fd, offset, CRC and length before the data, the CRC being a zero-seeded CRC32 that is then inverted; 0x59 takes the fd and a literal 1. Read from a capture of Elektron Transfer; only single-chunk writes are covered. `[hw]` {digi-roll-studio-s0102}
