# Digitone (mk1) / Digitone Keys

Coverage: **good** (almost entirely through the elekloader family). Projects: [../../catalog/digitone.md](../../catalog/digitone.md)

## Basics
- OS targets: **1.43** and **1.44**. `[doc]` {elekloader-readme}
- Same OS file for Digitone and Digitone Keys (`Digitone_and_Digitone_Keys_OS1.43.syx`); several mods say "nothing has run on a Keys" - treat Keys as untested. `[doc]` {tone-fx} {digicosm}
- Container is **unsigned**, unlike Digitone II; `MAIN OS` loads at `0x40000400` as on DN2 ([`../common/firmware-container.md`](../common/firmware-container.md)). `[doc]` {dn2-firmware-explore}
- Official minimum OS for Transfer-based update: 1.30. `[doc]` {elektron-support}
- **Recovery, used on a unit** (digitone-arp-mod, 2026-10-08, OS 1.44):
  - A test build finished its upgrade but hung on the Elektron logo: the logo did not dissolve, with "H" at bottom left and "1.44" at bottom right.
  - The owner held **FUNC** at power-on, chose **TRIG 4 (OS UPGRADE)**, and sent stock 1.44 via Transfer's *SYSEX TRANSFER -> OS Upgrade via device startup menu* over **DIN** (a Rubix22 interface). The unit worked again.
  - EMPTY RESET and FACTORY RESET are not rollbacks; don't pick them.

  `[hw]` {dn1-arpmod-e04}

## The board and the second ColdFire (taktone, DN1 1.43 with DT1 1.53/1.54 applications) {taktone-docs}
- **The Digitone mk1 is a Digitakt mk1 plus six keys, a second ColdFire and an FPGA.**
  - taktone runs Digitakt 1.53/1.54 main OS builds on Digitone hardware by replacing only section 3 and adapting the panel, LEDs, codec start-up, autosave GPIO and shutdown copy. Four 1.53-based builds were reported working on hardware. `[hw]`
  - Both main CPUs set up **128 MiB DDR at `0x40000000-0x48000000`** (cached and uncached aliases are the same RAM). `[doc]`
- **How the main CPU drives the second ColdFire** (board interface, from taktone-extended, which ran its own engine on it):
  - **Reset:** PB6 held low. Releasing it starts a serial boot.
  - **Upload:** the main CPU is DSPI2 **slave** (eDMA 29, vector 149) and the secondary supplies the clock. Section 6 (a 1,504-byte loader stream; dnfw's section table lists it as 1,492 bytes and "unidentified") loads section 7, which runs at secondary `0x40000400` from entry `0x40000B92`.
  - **Shared SRAM:** FlexBus, main at `0x10000000`, secondary at `0x00000000`. Native use is below offset `0x7a0`: a 928-byte parameter packet at `0x000-0x39f`, then eight mono voices of 32 signed 32-bit samples at `0x3a0-0x79f`.
  - **Handshake:** the secondary writes `HO`/`HA`; the main writes 1 to +2 **before** `B0` to +0. The stock secondary then writes `A5A5` at +4.
  - **Render request:** a PA4 edge triggers the secondary's DTIM0 capture (vector 96). The secondary signals back through EPORT4 (vector 68). One block of pipeline: ~0.667 ms.
  - Clear stale shared words at start, because they can survive a main reset. Never wait in the audio IRQ for late output, and bound the start-up polling. `[hw]`
- **The FPGA bitstream is in section 7:** decompressed from `0x400077A0` to `0x40009000`, **54,664 bytes**, sent as 16-bit words over the secondary's DSPI1. This is the same size as the Analog Heat +FX's and Analog Four MKII's FPGA sections, a strong lead for research map T12. Stock FPGA polling can stall forever, so keep a main-side timeout. `[doc]`
- **What a mod loader must leave alone on a Taktone unit** (elekloader's converter profile, 2026-12-08): Taktone rewrites 29 runs of main OS bytes and refuses a build that changes a byte within 32 of one; it chains the startup call at `0x40000538` (its stub, then the loader's `.boot`) and accepts the build only when the code there is the loader's plain `.boot` copier byte for byte; it copies a ~1.2 KB payload to `0x47BE0000` (or past the build's RAM when that ends higher). The Digitone-only keys (SYN2, KEYBOARD, T1-T4) reach the Digitakt OS as key 0, so a mod cannot tell them apart. `[doc]` {elekloader-1209}
- **Two SysEx addressings:** the startup menu's OS UPGRADE receiver always expects Digitone-addressed SysEx (device `0x0d`). A running Digitakt-based application expects Digitakt addressing (`0x0a`). So recovery to stock Digitone always goes through the startup menu over DIN. `[hw]` (first install confirmed over USB) Update 2027-01-02: one test also brought stock 1.43 back over USB from a running Taktone, with an experimental file in Digitakt addressing. DIN stays the standard way. `[hw]` {taktone-s0102}

### Writing your own engine for the second ColdFire (taktone-extended's contract) {taktone-docs}
- **Split the work:** keep sequencer, locks, LFOs, menu and storage on the main CPU; render on the secondary from a complete control snapshot. Compile secondary code for `-mcpu=54418 -msoft-float`, freestanding.
- **Shared protocol** (taktone's, versioned):
  - a ready tag, committed/completed sequence words, eight 28-byte controls and an XOR checksum;
  - outputs as eight 32-frame int32 mono blocks at `0x3a0`;
  - **only aligned longword writes with readback**: no byte writes to shared RAM, and any mismatch disables submission;
  - one packet outstanding, never block the audio callback, and shut down after 64 consecutive misses.
- **Hook points on the main CPU** (Digitakt 1.53 application): triggers are captured at `0x40077F8E`, before stock source processing consumes them; voice PCM is substituted at `0x40077FBA`, before filter, AMP and mix. On the secondary, init is patched at `0x40000B7A` and the stock engine init at `0x40000B80` is skipped.
- **Memory:** taktone shrinks the native buddy heap from 16 to 8 MiB to reserve `0x4319D6B0-0x4399D6B0` for its runtime, with guard words at both ends. The sample pool (`0x43BAF5F0-0x47BAF640`) and the audio-input ring (`0x47C00000-0x48000000`) stay untouched. This is the same heap-reservation idea as SyntHack's modarea on the Syntakt.

`[hw]` (Sophie on the secondary ran on units) / `[doc]` (addresses)

## Caches at startup (digitone-arp-mod, OS 1.44, emulator trace and the NXP manual) {dn1-arpmod-e04}
- The loader hands over to MAIN with CACR `0x0008c000`: the instruction cache is on, the data cache and store buffer are off.
- Stock MAIN then writes CACR `0xa50ce100` at `0x4000055a`, after its copies. That write invalidates the instruction, branch and data caches and turns caching on. The same CACR value appears on the Rytm and A4 MKII.
- **Code your mod copies before that write is safe. Code copied later must be followed by an explicit invalidation**, because instruction-cache contents can even survive a reset. This is the ColdFire twin of rule A28.
- Real cache behaviour and render deadlines have not been measured on a unit.

`[emu]`

## Where the audio runs (Digiwerk prior-art survey, 2026-10) {dn2-cfw-prior}
- **The Digitone mk1's "DSP" is a second ColdFire.** Section 7 is ColdFire code running only the FM voices; the main ColdFire runs the effects and the mix. Master-effect mods (RingTone, Tone+FX) are therefore ColdFire C hooked through elekloader. `[doc]`
- dnfw's instruction census fits this: DN1 1.43 has 613 MAC/MSAC instructions in a tight ~20 KB region against 50 in DN2 1.11. A third-party board list names two MCF54415 plus a Spartan XC3S50A. `[?]` {dn2-hw}

## Load on the main ColdFire, from a master-effects suite (Tone+FX, OS 1.43/1.44) {tonefx-dev}
- **Budget:** 250 MHz, so **166,667 cycles per 32-sample block**. In the emulator's cycle model, stock plus Tone+FX with all effects off peaks at ~101k cycles per block. With its three heaviest effects on it peaks at ~160k, which leaves 4 % at worst (the p99 is better). The mods' RAM pool is 1.25 MB. `[emu]`
- **The emulator and the unit disagreed:**
  - The unit's CPU meter went from ~70 % to ~87 % at idle between two releases, while the emulator's cycle model said the render had become *faster*.
  - Suspects are what the model leaves out: EMAC mode switches (each handler flipped MACSR between integer and fractional, 12 switches per block), DDR bursts for a 24-bit delay line, instruction-cache pressure from inlining, and UI redraws.
  - **Still unresolved.** `[hw]`
- **Measured on the unit:**
  - Hoisting the MACSR switch to once per block helped.
  - An EMAC-off build idled lower but ran worse while processing, so EMAC stayed.
  - A "fused" single-pass insert, meant to save loads and stores, measured **+15 %** on the unit.
  - Every optimisation is A/B'd on hardware before it lands. `[hw]`
- Toolchain notes from the same project: ColdFire instructions are at most 6 bytes, and `lsl.l #N` takes only 1-8. `[doc]`

## Core mods (elekloader)
| Core | Covers | Notes |
|---|---|---|
| core-dn1-2.0a | OS 1.43 | first core, used by RingTone/Tone+FX/digiring |
| core-dn1-2.0a-os1.44 | OS 1.44 | "lints, links and verifies, but the emulator does not boot stock 1.44 yet" at elekloader v0.4.0 |
| core-dn1 3.0 | digitables | newer core |
| core-dn1 3.2 | digicosm, digichroma | newer core |
| core-dn1 3.3 | digichroma source option | **not yet released** |
| core-dn1 4.1 / 4.1.1 | elekloader v0.9.0 | Tone+FX 4.1a is built against 4.1 |
| core-dn1 5.2.1 | elekloader v0.10.0 (2026-11-09) | 5.0, 5.0.1 and 5.2 were never released |
| core-dn1 5.3 | elekloader main | live-note event; note-on/off entries `0x400eae5c`/`0x400eabb4` (1.44), `0x400eabe8`/`0x400ea940` (1.43) {elekloader-core-dn1} |

`[doc]` {elekloader-readme} {digitables} {digicosm} {digichroma}. Later READMEs say 1.43/1.44 were checked in digikit; the v0.4.0 note says the 1.44 emulator boot was not working - newer state wins, but re-check. `[?]`

Mono machines (SDK, core 5.x) collapse a track to one voice and hand its envelope over on retrigger. `[doc]` {elekloader-core-dn1}

Tone+FX stores per-pattern data in MIDI track 4's 64-byte block (pattern + `0x1BB0`, track stride `0x3D0`, block at track + `0x100`), reserved on channel 16 with a magic word. The blocks of MIDI tracks 1-3 look zero only while those tracks are unconfigured; a configured track writes its channel and page there, so stock data and mod values corrupted each other. `[emu]` {tonefx-pattern-storage}

## Core-owned hook sites (1.43)
`0x40000538, 0x4001900c, 0x40019072, 0x40019d9c, 0x40019de4, 0x40072a34, 0x4009d108, 0x4009e51c`. `[doc]` {elekloader-adapting}

## Effect mods and the `bulk` area (altstrument 2026-10-31 lists five Digitone mk1 mods; elektronmods 19 Digitone entries)
Listings: {alt-digitone}. Layout used by the effect mods: code and state share the **128 KB "mods" share** (older cores) while big audio buffers sit in the profile's **`bulk` area `0x44000000-0x47BE0000`** (~60 MB) - the 0.4.0 apps refuse mods that need it ("do not know the bulk area"), elekloader main is required. `[doc]` {digiprism-readme} {digiswarm-readme} {elekloader-devices}
- **DigiPrism** (formerly DigiChroma; stock OS 1.43/1.44; fxkit + core-dn1 4.1; README title says 3.2, body says 4.1): input effects pedal with four reorderable modules (Color, Motion, Ambience, Grit) x five effects, gesture recorder, 30-second CAPTURE looper, MIDI CC control; 59 KB of code/state in the 128 KB share plus ~7 MB audio; project data tag `DCHR` (56 bytes); p-locks live in one synth track's lock table (LOCK TRACK, default T4 - that track should play no notes or arp in a pattern that uses DigiPrism locks); **CPU guard: DMA timer 0 timing every block, bypass when usage stays above 93 % for 0.2 s**; the `DIGITONE` source option needs core-dn1 3.4 insert audio (not released); presets removed in 0.2; emulator has no DMA timer 0 so its CPU meter is unreliable; 0.2 tested on a Digitone mk1 by its author, never on a Keys. `[hw]/[emu]` {digiprism-readme}
- **DigiSwarm** (formerly DigiCosm; core-dn1 3.2+, several effect mods together need 4.0): 11 engines x 4 variations (MIST, SHARDS, GLIDE, CHOPS, STUTTER ...), 60-second stereo looper with one overdub layer, Hold/Reverse/Bypass, resonant filter, pitch modulation, four-room reverb; buffers 26 MB in `bulk` (input history 10.9 s); 30 KB of the 128 KB share; project data 132 bytes (mods share 480 bytes there, digitables uses 328); loops are lost at power-off ("no file storage location known to be free"); CPU guard thresholds 45 % (fewer new grains) / 30 % (more again, up to 16 heads); CCs 22, 45, 46, 93 accepted but inert; no program changes, no expression pedal; 0.1 runs on the author's Digitone mk1, 0.1.2 emulator-only. `[hw]/[emu]` {digiswarm-readme} Update 2027-01-02: 0.2 is an effect on fxkit (core-dn1 4.1). Its project block is 44 bytes, presets are gone and knobs take parameter locks. Its author tested it on a Digitone mk1. `[doc]` {digiswarm-s0102}
- **Tone+FX** packages: core-dn1-2.0a, digimeter-1.1, digieq-1.0, digiring-1.0, digifold-1.0, digifilter-1.0 (per-voice BP/BP2/COMB/TRASH on up to 4 voices), digictl-1.3; master order ring -> EQ -> fold; DSP shared with the FM voices, "dropouts" possible with several COMB/TRASH voices; verify downloads with `SHA256SUMS`; emulator-tested only. `[emu]` {tonefx-readme} Update 2027-01-02: since 2.3 Tone+FX is one merged mod without the per-voice filter, on core-dn1 4.1. Earlier releases were stress-tested on a Digitone mk1; 4.3b is not tested there. `[doc]` {tone-fx-s0102}
- Memory facts for planning: the Digitone mk1 OS clears `0x4028E000-0x43229E60`; mod RAM area `0x43EC0000-0x44000000` (1.25 MB, core 4.0); see [`../common/memory-maps.md`](../common/memory-maps.md).

## telos store on the +Drive (elekloader telos 0.2, OS 1.43/1.44) {telos-readme}
- telos keeps flashed-once mods in 2 MB of raw +Drive sectors from sector `0x380000`. Per its README every stock card access is below sector `0x180000`, FORMAT +DRIVE erases only below that, and the smallest eMMC part the firmware accepts ends at `0x3A4000`; the area is no project slot and never shows in Transfer. The directory is kept twice with a sequence number and CRC-32, so a cut write leaves the older copy. Mods link at core-dn1's card-ready event, before the project and the UI task exist. Ran on a Digitone mk1 with OS 1.44. `[hw]` (run) / `[doc]` (sector claims)

## core-dn1 5.4 and the stock shadow for +Drive mods (elekloader, OS 1.43/1.44, 2026-11-15) {elekloader-1116}
- core-dn1 5.4 adds what a +Drive loader (TELOS) needs, with no new patch site: `core_param_install`, `core_stock_info` and `core_tasks`. `core_stock_info` copies the OS image to `0x44200000` before the OS runs. `[doc]`
- The build descriptor (ABI 1.2) carries the stock bytes of every range the flashed build writes, plus a region claim for each region a flashed mod claims. TELOS's linker refuses a +Drive mod site that is not stock on the unit or sits over the flashed build or another mod, writes a site only when no task is stopped in it, and refuses a region that overlaps another or lies outside a free area (link codes 21-28). `[doc]`

## Drum Mode and DigiArp notes: LEDs, record modes, pages (OS 1.44, 2026-11-14/16) {drummode-1117}
Addresses are OS 1.44 as morriess/Digitone-mods states them (Drum Mode 0.8 docs, and the DigiArp notes the repo
removed on 2026-11-16).
- **LED setter** `0x40016e62`: `set(mgr, led, layer, colour)`, the LedManager from core's `ev_key_leds`. It refuses an LED already set in this frame, so a handler that sets LEDs before the stock views wins. Trig keys are LEDs 1-16 (key code - 25). Colours are palette indices: 2 dark, 3 red (stock trig), 5 dim red, 20 white, 21 stock dim white. A mod requests an LED frame by setting byte `+0x21` of the view controller. Colours come from the emulator's copy of the palette; not checked on a unit. `[emu]`
- **Record modes**: the recorder's state is `*(0x419f0dd8)`; `+0x167` KEYBOARD on, `+0x168` GRID RECORDING, `+0x169` live recording, valid while `+0x161` is set (stock getter `0x400adcb4`). The trig-key page shown is the long at `0x41368ce8` (0 = steps 1-16); a trig key in GRID RECORDING sets step 16 x page + key. `[emu]`
- **Page records**: 26 records at `0x4136c558 + 44 x index` (short title, title, 8 knob ids, kind). MIDI track pages: 19 TRIG, 20 MIDI Source (on SYN1 and SYN2), 21 CC Value (FLTR), 22 CC Select (AMP), 23 LFO. A mod page placed after 20 breaks FUNC + push A (turning CHAN on); after 19, 21 or 23 it works. Pages with knob ids 0 need none of core's 10 shared mod parameter ids. Shown view's page list: Brain `+0x54`/`+0x5c`, page manager `+8`, view `+0xc0`, list `+124`/`+128`, current `+144`. The parameter-page view class has vtable `0x401c3f34`. `[emu]`
- **Sequencer timing**: `ev_fire_notes` runs one step before the step sounds, so a mod that reacts at the play moment must hold the step's notes back one step. In digiemu the sequencer runs only with audio on (the render clocks it). The stock OS never sends a synth track's sequence as MIDI, only live trig-key notes. `[emu]`
- **Note paths** (DigiArp notes, from disassembly): KEYBOARD note-on `0x4003b198` `(this, source, track, note, velocity)`, note-off `0x4003b26e` `(this, source, track, note)`; held keys are 24-byte entries at `this+172`, each released with the track and note recorded at press. The release-all path `0x4003bc0e` and entries flagged at `a3@(1)` do not all go through `0x4003b26e` (a suspect in I136). The DIN send routine `0x40002a3a` masks interrupts (SR = `0x2700`) while it copies a message. The ARP page reads mode at `+0x10f` and the step mask at `+0x114` through the sound's method 10, the same bytes the engine reads. `[doc]`
- **RTOS priorities**: higher number = higher priority, 0 is the init task; a mod worker at priority 1 shares that level with the stock task at `0x4008cf00`. `[doc]`

## Drum Mode off, DigiArp on core 5.3, mod page slots (OS 1.44, 2026-11-17) {drum-mode-1118}
- **Two routines named `fw_note_on`/`fw_note_off`:** DigiArp names the MIDI send routines `0x400ee232 (channel, note, velocity)` and `0x400ee29e (channel, note)`; core-dn1 5.3 exports the same two names for the track-level note on/off that KEYBOARD mode uses (six and three arguments). elekloader refuses a build where two modules export one name; DigiArp works on core 5.3 once its names are changed (`digiarp_midi_on`/`_off`). `[emu]`
- **core-dn1 5.2.1 moved two of core's own hooks** to make room for DigiArp's sites; the rebuild declares core 5.2.1 as its minimum. `[doc]`
- **Step 1 of a run is prepared when the previous run stops,** not at PLAY (the sequencer prepares each step one step ahead), so `ev_fire_notes` and `ev_fire_vel` see step 1 then: a change made while stopped (a mod's on/off, a mute, a velocity) reaches step 1 only from the following run. The routine that prepares step 1 is not found yet. `[emu]`
- **A MIDI trig has one velocity:** with several lanes on one step Drum Mode sends the loudest unmuted lane's velocity; with Drum Mode off stock plays the pattern data unchanged at the trig's VEL (default 100). `[emu]`
- **Stock on a MIDI track:** with the sequencer stopped and outside KEYBOARD mode, trig key 1 sends nothing. `[emu]`
- **Mod page slots:** Drum Mode uses slots 27 and 28; DigiTables also claims 27 (OS 1.43 only so far); CTRL-PLUS uses 29; core claims slot 30 for a second TRIG page as soon as a mod puts knobs there (DigiChoke, DigiLoop, DigiPCSound). Two mods on one slot cannot be built together. `[doc]`
- **UI hang in the emulator, cause open:** one exact sequence (Drum Mode off, two bars, trig key 1, then the Mod Menu opened with YES right after releasing the track key) stopped digiemu's UI task every time (no UI ticks, draws or keys) while sequencer and audio ran on; not with a 300 ms pause before YES. It may be the emulator, core's Mod Menu, stock or Drum Mode. `[emu]`
- **Emulator trace caveat:** digiemu hooks added after boot never fire for code already translated, so count handler entries from boot. `[emu]`
- **Lane strip vanishes on page switches (unit):** reported on 0.8 when browsing e.g. LFO then SYN1; not seen in digiemu. Suspected: stock repaints the whole page after the mod drew its corner, and the mod redraws only on change. `[hw]` (report) / `[?]` (cause) (I141)

## Where a note's parameter locks are applied (Modwerk `ev_note_locks` proposal, OS 1.44, digiemu only, 2026-10-28) {modwerk-dn-notelocks}
- **Lock list site:** the render (`0x4009d120`, once per note event) loads the event's lock list pointer (`event+0x38`) at `0x4009eae0` (2 instructions, 8 bytes) just before the call that applies it, `0x4009bee8(track, list)`. Not located in OS 1.43. `[emu]`
- **Sequencer note events** are queued through `0x40100178`, each of type 1 with a lock list. `[emu]`
- **A DIN MIDI note** reaches the OS's byte parser and goes on to a worker task, but no event reached the render queue within about 700 ms for notes on channels 1, 2 and 14 (INPUT FROM MIDI+USB). A MIDI note's event layout is still unknown. `[emu]`

## Drum Mode 0.8.2: one set of track edit objects per pattern, the MIDI out path (OS 1.44, 2026-11-18) {drum-mode-1119}
- **The project keeps one set of track edit objects per pattern:** 128 sets `0x38c` bytes apart, at `fw_project + 0x11f4 + 0x38c*pattern + 0x58*track`; each object's data pointer (+16) points into its own pattern, and the stock trig keys edit through the active pattern's set. A mod that writes through A01's set records into A01 whatever pattern plays; Drum Mode 0.8 and 0.8.1 did, and every emulator test had run on A01 (I153). `[hw]` (debug builds on a unit) / `[emu]` (the stock trig setter hooked)
- **The main CPU sends MIDI out itself:** pad notes (port switch `0x400ee1a6`) and the sequencer's MIDI tracks (two buffers flushed at `0x400f37ce` by OUTPUT TO's bits at `0x419c5df4`) end in the same two drivers: DIN `0x40002a3a` (UART9 at `0xEC074000`, fed by eDMA channel 37 from a 4 KB ring) and USB `0x40004bcc`, which sends only when the USB link is configured (`0x40529244` = 1) and writes the USB controller at `0xFC0B0000`. The second processor (section 8) is not on the DIN path. digiemu models UART9 and can read the bytes on the wire; USB MIDI is not modelled. `[emu]`
- **Boot flags:** on a unit the bootstrap passes the OS `0x00140000`, stored at `0x401F55C0` and tested in more than twenty places; digiemu's direct start passes 0, so code that branches on them may take another path on the unit. `[doc]`

## Drum Mode 0.8.3-0.10: view stack, PTN/BANK keys, core project data (OS 1.44, 2026-11-19) {drum-mode-1120}
- **An empty view stays on top after a pattern pick:** picking a pattern with BANK or PTN leaves one of the firmware's permanent views (first word `0x401c3cf0`, built at boot by `0x400af2ec`) on the main view stack above the page. It draws nothing, but `fw_view()` returns it, so a mod that draws only while the parameter-page class (`0x401c3f34`) is on top draws nothing. Main stack: MainScreen at `0x419f0e50`, head +`0x54`, top +`0x58`, entry next +4, view +8. Drum Mode 0.8.3 walks past it (probably also I141). `[hw]` (empty DRUM pages and no lane strip on H02) / `[emu]` (layout)
- **PTN and BANK select view:** after a press of PTN or BANK the stock pushes a select view (first word `0x401c68dc`) until a pick, NO or four seconds; with PTN held there is no view. The stock's bank select swallows the release of the bank's trig key; a held key repeats about every 0.1 s. Whether the release also goes missing on a unit is open. `[emu]`
- **Stock GRID RECORDING key logic:** a trig key on an empty step places a trig on press; on an existing trig a quick release removes it, while a long hold (the key's REPEAT) or an edit keeps it. A key event replayed to the stock (`fw_brain_key`) needs a 32-byte copy: the stock reads up to +20. In the track data, velocity locks sit at +128 + step and micro timing at +256 + step. `[emu]`
- **Step 1 after a change while stopped:** seq-events' `sq_rearm(1 << track)` has the sequencer prepare step 1 again at the end of the UI tick, so the first bar plays the change (closes the open point in the 2026-11-17 section above). `[emu]`
- **core-dn1 project data:** core keeps every mod's project data in the gap of the project's storage block between its header and first record, `0x20`-`0x200` (480 bytes): `ELKP`, then per block a tag, size and bytes; a block that does not fit is left out of that save. DigiArp's block takes 264 bytes (+8); Drum Mode's `DRMK` at most 180, together 468 of 480. Per-pattern data has to go elsewhere: Drum Mode stores each pattern's on/off, mutes and kit in core lane parameter 191 (`CORE_LANE_NOLOCK`, 0-`0x3fff`), which core saves as one of the pattern's 80 lock rows. A mod can read only the playing pattern's lane values. Saving a project on the stock OS drops this data (the steps stay). `[doc]` Update 2027-01-02: since Drum Mode 0.12 a kit is 24 bytes and the block can reach about 244 bytes; beside DigiArp it is built with 5 kits in place of 8. `[doc]` {digitone-drum-mode-s0102}

## kitbank 0.2.0: one kit per bank, project save and load sites (OS 1.44, 2026-11-20) {modwerk-1121}
- **Project save, load and new (OS 1.44):** `Project_serialize` `0x4000eb10`, `Project_deserialize` `0x4000e7f4`, new project `0x4001570e`. core-dn1 2.0a for 1.44 has no project-data hook, so kitbank (ZOGV, in Modwerk) patches these three itself and keeps a `KBLK` record in the header's `ELKP` list; its README puts the gap stock keeps as it is at bytes `0x1c`-`0x200` (Drum Mode's notes above say `0x20`). A header that is not an `ELKP` list is left alone. `[emu]` / `[doc]`
- **Live pattern and engine kit pointers** `0x4138f214` and `0x4138f220` (128 live kits). Ten stock sites cover kit choice: immediate pattern change, the kit lookup used by screen, edits and pastes, two queued-change sites, kit save, kit reload, sound reload, and the three project sites. `[emu]`
- **Stock reloads the kit into the tracks for under a second after a pattern reselect from code;** a knob turn in that window can be lost. With PTN held, YES does nothing on stock, so PTN + YES is free. `[emu]`
- **On a unit:** build XX08 (core-dn1 2.0a + kitbank) flashed on the author's Digitone (OS 1.44), eight steps reported OK, including a lock kept through save, power cycle and reload, and an older project opening with the switch off. Queued changes while playing, FUNC + YES/NO, paste of a locked pattern and song mode ran in digiemu only. `[hw]` (author report)

## Drum Mode 0.10-0.10.4: unit test, mod pages, stock trig-key modes (OS 1.44, 2026-11-22) {drum-mode-1123}
- **Four mod pages, 27-30:** core takes 30, machines-dn1 28 and 29, CTRL-PLUS 29, DigiTables 27 (OS 1.43 only). Drum Mode 0.10.4 puts Drum Notes and Drum Velocity on page 27 alone, so it links with machines-dn1 0.6, Filter-FX and CTRL-PLUS. This replaces "Drum Mode uses slots 27 and 28" in the 2026-11-17 section. `[doc]` {drum-mode-1123} Update 2027-01-02: DigiTables 1.4 runs on OS 1.43 and 1.44 and takes page 27 on both, the page Drum Mode uses. `[doc]` {digitables-s0102}
- **Stock reads a page's title only when the page opens:** a mod that switches one page between two contents (Drum Notes, then Drum Velocity on the next LFO press) must write the title bar itself. `[emu]` {drum-mode-1123}
- **The SCALE menu uses the trig keys:** in FUNC + PAGE the trig keys set the number of steps. On a unit Drum Mode 0.10 played pads there instead, and only PAGE and the knob worked; 0.10.2 hands the keys and their LEDs to the stock while the menu is open. `[hw]` (bug) / `[emu]` (fix) ([I193](../INCIDENTS.md#i193-drum-mode-kept-the-trig-keys-from-the-stock-scale-menu-and-covered-the-ptnbank-leds-digitone-mk1)) {drum-mode-1123}
- **PTN/BANK LEDs:** while PTN or BANK is held, during the stock's pattern/bank select (about 4 s) and while a chain's key is held, the stock shows pattern and bank on the trig key LEDs. A mod that paints trig LEDs covers them (seen on the unit with 0.10; 0.10.1 leaves them to the stock). `[hw]` / `[emu]` ([I193](../INCIDENTS.md#i193-drum-mode-kept-the-trig-keys-from-the-stock-scale-menu-and-covered-the-ptnbank-leds-digitone-mk1)) {drum-mode-1123}
- **Stock chains:** hold PTN, press the first pattern's trig key, release PTN, keep that key held and press the next ones (manual 10.10.1). Holding PTN and pressing several keys plays only the last pattern. `[hw]` (the unit test used the wrong way) / `[emu]` {drum-mode-1123}
- **PTN + trig copy/paste is the stock's while PTN is held:** it copies the steps but not a mod's per-pattern data in core lane parameter 191; FUNC + RECORD / FUNC + STOP copies both. `[emu]` {drum-mode-1123}
- **Stock trig keys in other modes:** in MUTE mode (FUNC + BANK) the trig keys play nothing and the track keys mute; in STEP RECORDING (RECORD + STOP) a trig key places its note on the active step and moves one step on. A mod that takes the trig keys changes both unless it hands them back. `[doc]` {drum-mode-1123}
- **Per-pattern copy looked global on the unit:** with 0.10's rule (a new pattern copies the one you came from) every older pattern seemed to take on/off and notes from the current one. 0.10.3 starts a new pattern with Drum Mode off, default notes and no kit until changed. `[hw]` (unit test) / `[emu]` (0.10.3) {drum-mode-1123}


## Drum Mode 0.10.5-0.10.6 on the unit (OS 1.44, 2026-11-24) {drum-mode-1125}
- **The stock keeps the last page open across a track change:** a Drum Mode page then shows on a MIDI track without Drum Mode (I194; the page now says DRUM MODE IS OFF there). `[hw]` {drum-mode-1125}
- **Page counter:** the stock counts a mod page in the LFO group, so the LFO page read "LFO (1/2)"; a mod that adds a page there has to draw the whole title bar and its own counter (I211). `[hw]` {drum-mode-1125}
- **LEDs:** the panel colour table digiemu shows (dark, red, dim red, white, dim white) matches the unit; a white light lit for half a step looked flickery, red for the whole step (as the stock playhead) looked right. Stock chains done the manual's way passed on the unit with Drum Mode. The 1.5 s bank-key release workaround seems to work on the unit; whether the release really goes missing there is still open `[?]`. `[hw]` {drum-mode-1125}

## Drum Mode 0.11.0: kit pinning, ratchets (OS 1.44, 2026-11-25) {drum-mode-1126}
- **A pattern reload is announced before the stock checks it:** core-dn1's reload event fires before the stock decides whether it can reload ("Prj must be re-saved!" refuses it), so a mod that swaps its own data on that event loses it on a refused reload; Drum Mode 0.11 swaps only once the pattern is read back ([I217](../INCIDENTS.md#i217-a-pattern-reload-brought-back-the-wrong-drum-mode-kit-digitone-mk1-drum-mode-0106)). `[hw]` (symptom) `[emu]` (cause)
- **Ratchets without stock retrigs:** the Digitone mk1 has no retrigs; Drum Mode 0.11 sends 2-4 evenly spaced MIDI notes within a step from its own task (following the track's speed and swing), and note repeat at 1/16-1/64 in time with the steps. Whether these notes and the stock's ever collide on the MIDI output is open. `[emu]`

## Modwerk's Digitone imports: seq-events, MUTINY, scales, core 5.4 hooks (OS 1.43/1.44, 2026-11-27) {modwerk-1128}
- **Step fire (seq-events):** 15 jsr sites in the step fire; on OS 1.44 among them the audio step load `0x40094532`, trig test `0x40094580`, notes `0x4009461e`, locks `0x400947ce`, velocity `0x4009480a`, the MIDI step load `0x400948d4` and velocity `0x40094bc2`; the sequencer re-arm is at `0x40094be2`. The 1.43 sites are the same code 0x20 lower. In digiemu the fire reads the active pattern pointer, also on the first step after a switch (one run). `[emu]`
- **MUTINY:** one 6-byte site at `0x40094688` (held-step LEN, OS 1.44); 26,004 B code and 69,712 B BSS; its project record MUT2 is 116 B, and MUTINY and DigiTables fit together with 20 B to spare. Stock OS 1.44 keeps the core's project-data area through save and load. `[hw]` (the author's unit)
- **Scale table:** 12 of OS 1.44's 35 scales have no interval entries (pentatonic minor and major, blues, combo minor, persian, iwato, in-sen, hirajoshi, pelog, whole-half and half-whole diminished, spanish). `[doc]`
- **core-dn1 5.4 hooks:** `ev_midi_cc` (3.2+, a nonzero return takes the CC), `ev_key_leds` (3.3+, the first setter wins), `ev_note_queue` (4.1+, one step ahead, with p-locks and play time) and the `core_audio` table (3.2+). Core 5.4 patches the project serialize and new-project routines (`0x4000eb10`, `0x4001570e` on 1.44), the same sites as KitBank 0.2.0, so the two cannot share a build. `[doc]`
- **Effect-pedal bulk RAM** as the imported modules declare it: see [RAM-TENANCY.md](../RAM-TENANCY.md#digitone-mk1-ddr-digitone) and O53. `[doc]`

## Drum Mode on Modwerk's draft Digitone base (OS 1.44, emulator, 2026-11-30) {drum-mode-1201}
- **Modwerk's own Digitone mk1 base** (draft, base 3.0 = interface 2.2, OS 1.43/1.44): 90 sites, 7,772 bytes of RAM alone; 12 events, 5 tables, 4 exports, no sequencer events. Booted in digiemu with and without KitBank. `[emu]` {drum-mode-1201}
- **Project-data size flag:** the base read elekloader's `CORE_PROJDATA_VARIABLE` (top bit of a `core_projdata` size) as a length, cleared about 2 GB at boot and hung after the intro in the emulator; Drum Mode's patch 05 masks it. A module moved between the two loaders must check this. `[emu]` {drum-mode-1201}
- **Drum Mode 0.11.0 on the patched base:** base about 46 KB plus Drum Mode about 20 KB of 128 KB; 238 of 238 emulator checks pass; not on a unit. `[emu]` {drum-mode-1201}

## core-dn1 5.5 and TELOS (OS 1.44, 2026-12-01) {elekloader-1202} {telos-1202}

- **core-dn1 5.5** takes project save and new project at each call of these routines, not at their entries, so KitBank links beside it. `[doc]`
- **Project data list:** the header's fields end at +0x1c; core-dn1 5.5's ELKP list starts at +0x1c and keeps other tags. Older cores put it at +0x20; a load still finds it there, and the next save moves it down. `[doc]`
- **TELOS on core-dn1 5.0-5.3** refuses every mod (E26): those cores have no `core_tasks`, so there is no safe moment to write sites. `[doc]` {telos-1202}

## Pattern and kit storage: what is really free (OS 1.44, static reading and digiemu, digipivi, 2026-12) {digipivi-1228}
- **The pattern in RAM has no free byte:** the array at track `+0x180` is the sound lock of each step (synth tracks only). `[emu]`
- **The saved pattern has 187 unused bytes** at `+0x4745-0x47ff` of its `0x4800`, and the last of 80 lock columns is never used. Stock neither reads them nor keeps them: a stock save writes zeros there. A mod must write its data after the pattern save `0x400091a0` and read it after the pattern load `0x40009022`; copy and paste work in RAM and need their own hook. `[emu]`
- **All 128 patterns are unpacked in RAM;** a pattern change only moves the pointer `*0x4138f214`. `[emu]`
- **Sound parameter slots 0, 26, 41 and 65 belong to no synth parameter.** Set to +127 or -127, they left the sound bit-identical. Factory kits hold 0 in slots 0, 26 and 65, but 127 in slot 41 in 59 of 64 sounds, so slot 41 has no safe "off". `[emu]`
- **Order in the step fire:** the step is read, then its trig, condition, notes, velocity and locks; `0x400fdce0` takes a probability of 100 or more as "always" without using the random source. `[doc]`
- Not run on a unit, says the project.

## Chords: storage, live recording and MIDI out (OS 1.44, static reading, 2026-12-09) {iced-cream-behaviour-1228}
Read from the code only; nothing here was tried on a unit (not independently checked).
- **A step holds up to eight notes:** a root and seven distances from it. Velocity, length, micro timing, condition, sound lock and parameter locks are shared; only pitch is per note. `[doc]`
- **Live recording builds a chord from held keys, not from a time window.** A note played while no other is held starts a new chord and replaces the one on that step; a note played while another is held joins it. A ninth note is dropped without a message. `[doc]`
- **Whose values count:** the first note on a step sets velocity and micro timing, the last note released sets the length. `[doc]`
- **Quantize changes only the micro timing.** A note goes to the nearer step whether live recording is quantized or not. `[doc]`
- **Live recording a note clears that step's sound lock,** except where a multimap supplies a sound. `[doc]`
- **MIDI tracks** send every chord note in order with the trig's velocity, and all note-offs together. `[doc]`
- **Possible fault, not seen:** overdubbing a note far from a wide chord may keep the old root (H78). `[?]`

## Notes
- digihealth 1.1 brings SYSTEM INFO only; FAST AUDIO is not ported to Digitone. {digihealth}
- DigiSplash and DigiCandy support Digitone mk1 + Keys at OS 1.43. {digisplash} {digicandy}

## Project copy in RAM (Drum Mode 0.12, 2026-12-29) {drum-mode-1230}
- **The stock project copy sits in RAM at `0x40555ff4`, with the settings head at `0x40555ee4`, `0x2a7514` bytes,** per the project; Drum Mode writes it raw to the +Drive. `[hw]`

## Findings from the full re-read of all projects (2027-01-02)
- **Digitone mk1 / Keys, OS 1.44:** With heavy per-voice DSP (OB4) run on all 8 voices, silent ones included, the audio interrupt starved the OS timers (PIT0/2/3 and DTIM3 stopped) in digiemu. Idle voices hand the filter a 32-word all-zero block, so the mod skips them; 8 sounding OB voices still overload. `[emu]` {digifilter-s0102}
- **Digitone mk1 / Keys, OS 1.44:** Stock's temp save (FUNC+YES) resets a Sound's filter TYPE above 3 on reload, so a mod that adds filter types must mirror the value elsewhere (DigiFilter-DN uses the low byte of BASE). `[doc]` {digifilter-s0102}
- **Digitone mk1, OS 1.44 (core-dn1 4.1):** A second SETTINGS row added by a mod (any row) stalls the first boot at FACTORY PROJECT >> +DRIVE in digikit's emulator, so digihealth has no REMOTE KEYS row on the Digitone. `[emu]` {digihealth-s0102}
- **Digitone mk1 OS 1.43/1.44:** SOPHIE port (machine 11) on a real unit: about two concurrent voices saturate the main CPU (about 96 % with 2 SOPHIE plus 2 FM voices sequenced), so three dense tracks with effects can glitch. `[hw]` {digisophie-s0102}
- **DN1 OS 1.44:** In digiemu the stock Digitone mk1 OS already keeps the main CPU about 58% busy with audio, which bounds what a software machine can add. `[emu]` {lyra-dt-s0102}
- **digitone 1.43/1.44:** DigiHalo 0.2 uses `0x47900000`-`0x47B00000` for its reverb buffers and clears them in the first ticks after power-up. `[doc]` {digihalo-s0102}
- **digitone 1.43/1.44:** On core-dn1's ev_render_fx each block is 32 stereo frames (1500 blocks a second) in Q1.31 32-bit words, although the typedef in core3.h says int16_t. Stages 0-2 get the send bus and return of chorus, delay and reverb; stage 3 gets the whole master, and writing zeros there silences the unit. `[emu]` {digisendfx-s0102}
- **digitone 1.43/1.44:** The stock delay's TIME is read before its render stage, so changing it in ev_render_fx does nothing; writing words[632 + slot] in ev_render_params reaches every FX parameter, TIME included, for that block. `[emu]` {digisendfx-s0102}
- **Digitone mk1, OS 1.43/1.44:** The Digitone mk1 +Drive has no file system a mod can write: it is a fixed store of slots, with 128 project slots of 4 MB from 256 MB on and other regions below and above. No part of the card is known to be free. `[doc]` {digiswarm-s0102}
- **Digitone mk1 OS 1.44:** The stock working-project helper at `0x400852a0` clears the COKi header before it republishes. In the emulator, a power-fail interrupt in that gap left both working-copy headers unrecognised, also with a stock-only copy through the same helper. Not tested on a unit. `[emu]` {digitone-arp-mod-s0102}
- **Digitone mk1 OS 1.44:** In the MIDI tracks' playback context, descriptor +0x28 and the cached address `0x419c5b14` hold parameter-lock list pointers, not full MIDI parameter records; reading settings through them disabled a mod's arp on sequenced notes. `[emu]` {digitone-arp-mod-s0102}
- **Digitone mk1 OS 1.44:** The power-up copy of the project is written to +Drive sectors `0x7a000`/`0x7c000` at power-off by `0x400a8182` and imported at boot (`0x400a8360` reads it, `0x40084ef4` imports it). A mod's data must reach that RAM copy to survive a power cycle. `[emu]` {digitone-drum-mode-s0102}
- **Digitone mk1 OS 1.44:** The project-data blocks of Drum Mode 0.12 (up to about 250 bytes) and Multitrack (up to about 300) together exceed the 468 bytes core-dn1 leaves for mods, so a combined build needs a more compact layout. `[doc]` {digitone-multitrack-sequencer-s0102}
- **Digitone mk1 OS 1.44:** Swing is the byte at `0x4055a930` (swing - 50). In a MIDI step's track data, micro timing is the signed byte at +256 + step and the track's LEN is the byte at +962. `[emu]` {digitone-multitrack-sequencer-s0102}
- **Digitone mk1 OS 1.44:** The master stage at `0x40096e34` runs every 32 frames and calls the chorus at `0x4009a18a` (bus `0x8000ef70`, wet output `0x8000eb70`); core-dn1's ev_render_fx lets a mod replace that call. `[doc]` {digitone-phaser-s0102}
- **Digitone mk1 OS 1.44:** After a project load or a full stop the firmware mutes the voices and writes the chorus, delay and reverb volumes as 0 until something plays (flag at `0x41392fa4`). A mod that reuses one of those parameters sees the zero. `[doc]` {digitone-phaser-s0102}
- **Digitone mk1 OS 1.44:** With core-dn1 4.1 or earlier each mod row in SETTINGS takes firmware heap at boot, and two of them can stall a first boot on the factory-project screen. core-dn1 4.1.1 keeps the rows off the heap. `[doc]` {directjump-digitone-s0102}
- **Digitone mk1 OS 1.44:** The sequencer changes pattern in its 24 PPQN tick interrupt. Hook sites `0x40095fdc` (after the next pattern is peeked) and `0x4009643a` (per-track steps of the switch); song position is `0x4138f244` (16ths) and `0x4138f248` (ticks). `[doc]` {directjump-digitone-s0102}
- **Digitone mk1 OS 1.43/1.44:** GESTALT and PUMP for Digitone keep per-pattern settings in the third MIDI track's 64-byte block (pattern + 0x17E0, magic DPM1). Tone+FX's author reported that a configured MIDI track writes its channel and page into these blocks, so check this with MIDI track 3 in use. `[doc]` {gestalt-digitone-s0102}
- **Digitone mk1 OS 1.44:** Measured on a unit with SYSTEM INFO and four busy tracks, the PUMP master compressor takes about 5% of the sound processor and 6 to 7% of the main CPU, about 2% of that being core-dn1's insert routing. `[hw]` {pump-digitone-s0102}
- **Digitone mk1 OS 1.44, core-dn1 / machines:** A custom machine's voices do not take the FM path, so the firmware's LFOs (which modulate FM's working copy of the sound) are not heard on them. A machine has to add the LFOs itself, per voice. `[doc]` {sayit-s0102}
- **Digitone mk1 with Taktone:** After the first switch from stock Digitone to Taktone the +Drive must be formatted before recording or transferring samples, or recording saves and sample transfers can fail to write although the UI runs. Going back to stock and later returning to Taktone needs another format, which erases the data, so back up first. `[doc]` {taktone-s0102}
- **Digitone mk1 OS 1.44, machines-dn1:** The voice-on event fires for every note, stock FM voices included. A machine that sets a gate there and then skips FM voices before handling gate-off leaves stuck voices that sound once the track is switched to a custom machine. `[doc]` {elektron-mods-rumorismo-s0102}
- **Digitone mk1 OS 1.44, core-dn1:** The main CPU's audio interrupt uses the EMAC in the per-voice filters right after ev_render_voices, so a custom machine that uses mac/msac there must save and restore MACSR, ACC0 and ACCEXT01. `[doc]` {elektron-mods-rumorismo-s0102}
- **Digitone mk1:** On the FX MIDI channel the seven chorus parameters do nothing when sent by NRPN, although they work by CC; the other 17 effect parameters behave the same either way. `[hw]` {digitone-harness-s0102}
- **Digitone mk1:** Delay feedback sent over MIDI fades up to 56; at 70 the echoes build up to full scale instead of dying away. `[hw]` {digitone-harness-s0102}
- **Digitone mk1:** LFO destination values sent over MIDI follow the order of the manual's Appendix C starting at 17, with gaps and filter type at 54; the README holds a measured table. `[hw]` {digitone-harness-s0102}
- **Digitone mk1 OS 1.43:** 1.43 inserts a 512-byte Outbox 8 CV block before the song records, and reading a project last saved on 1.42A returns the new length with 512 bytes of slack after its end marker. `[hw]` {dnx-s0102}
- **Digitone / Digitone II:** A failing power supply caused stalled +Drive reads, dropped replies and a freeze that looked like protocol bugs; the fault followed the supply to the other instrument. `[hw]` {dnx-s0102}
- **Digitone / Digitone II:** A pattern written over SysEx lands in the loaded project only: it survives a power cycle but is lost when another project is loaded without SAVE PROJECT. `[hw]` {dnx-s0102}
