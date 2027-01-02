# Analog Heat (MKI, MKII, +FX)

Coverage: **+FX: a second-hand OS 1.02 profile from two independent projects and one public mod, Analog Meat (2026-12-28). MKI and MKII: official facts only.**
Projects/tools: [../../catalog/analog-heat.md](../../catalog/analog-heat.md)

## Official facts (elektron.se, read 2026-10-31)
- Analog Heat MKI and MKII: latest OS **1.22** (2024-10-16, "added support for Overbridge 2.13"). `[doc]` {elektron-heat-mkii-page}
- The **+FX** has its own OS and release notes (last updated 2024-10-16). **The MKII file is rejected on +FX** ("Incompatible OS" in Transfer). `[doc]` {elektron-heat-fx-notes} {elektronauts-heatfx}
- Minimum OS for updating via Transfer: 1.20. Product IDs from Elektron's FAQ: Analog Heat 000A, Analog Heat MKII 0016 (the product id a unit reports over its RPC, not the SysEx device byte; +FX `0x20`, Overbridge USB `0x0B53`: [`../common/sysex-and-midi.md`](../common/sysex-and-midi.md); full table in [`../common/firmware-container.md`](../common/firmware-container.md)). `[doc]`/`[?]` {elektron-support} {elektron-faq}
- Update/recovery MKI/MKII: hold ACTIVE (MKI) or ON (MKII) while powering on -> STARTUP menu -> [LFO] = OS UPGRADE -> send the SysEx file via MIDI In (or USB MIDI In from within the OS). `[doc]` {elektron-heat-notes}
- Update/recovery +FX differs: hold ACTIVE, then **MOD** = OS UPGRADE (see below). `[doc]` {elektron-heat-fx-notes}
- Elektron Transfer 1.10.4 (2026-06-23) covers Heat +FX; Overbridge integration since OS 1.2 (USB audio streaming, MKII Overbridge). `[doc]` {elektron-heat-mkii-page} {synthanatomy-heat}

## Analog Heat +FX (official, elektron.se release notes, page updated 2024-10-16)
- OS **1.02** is the newest listed (adds Overbridge 2.13 support); **1.01** added a momentary mode for ACTIVE (SETTINGS > OPTIONS), OUTPUT GAIN (PRESET SETUP), FX TO USB (AUDIO ROUTING), randomize/reset on parameter pages, LFO RND slew, and fixed MIDI input on further channels, modulation matrix DEPTH resolution, BANK/SBANK MIDI support, LFO trigger timing and VU/clip display. 1.00 is only the baseline. No release dates are given per version. `[doc]` {elektron-heat-fx-notes}
- 1.01 was announced as exclusive to the +FX: not compatible with Analog Heat MKI/MKII. `[doc]` {gearnews-heatfx}
- Product facts from reviews/shops (not firmware): released 2023-05 (Superbooth), $999 / EUR 999; the analog "heat block" keeps 8 stereo distortion circuits, a 7-mode analog filter and a 2-band EQ, adds a noise gate and a chain of digital effects (reverb, delay, chorus, warble, bits, compressor, bass focus) with reorderable routing; 128x64 OLED; MIDI In/Out/Thru; two CV/expression/footswitch inputs; class-compliant USB audio and Overbridge. `[doc]` {synthtopia-heatfx} {sos-heatfx} {musicradar-heatfx}
- A forum post says the +FX is "just an iterative upgrade to the MKII" (opinion, no hardware evidence). `[?]`
- **No teardown, PCB photo, chip list or reverse-engineering note for any Analog Heat was found** in two search rounds (2026-10-31).
- **Check 2026-11-05:** +FX OS 1.02 is still the newest (release-notes page last updated 2024-10-16); Modwerk still lists the Heat as "open: no public firmware research yet"; the only public custom firmware sign is the MultiMode beta 0.1 post on elektronmods.com (2026-11-02, screenshots only, no replies, no code yet). `[doc]`
- **Check 2026-11-19:** the MultiMode thread on elektronmods.com has one reply (2026-11-14, a user looking forward to it) and still no GitHub link, feature list or OS version. Since 2026-11-29 `scripts/check_updates.py` watches the thread by its post ids, so a new post or a GitHub link shows in `state/CHANGES.md`. `[doc]` {elektronmods-heatfx-multimode}

## More Heat facts from listings and forum posts (marketing/forum level, not firmware evidence)
- **+FX modulation and storage** (CDM listing): 1 assignable envelope generator/follower with two destinations, **3 assignable LFOs** (two destinations each), **512 user preset slots**, 128x64 OLED, MIDI In/Out/Thru with DIN Sync out, 24-bit/48 kHz converters, 215 x 184 x 63 mm, ~1.5 kg. The MKII has 1 assignable LFO, 1 envelope/follower and **128 user presets** (listings); the +FX ships with PSU-3c, the MKII with PSU-3b. Headphone out peak +19 dBu (+FX listing). Two CV/expression/footswitch input jacks. `[?]` {heat-fx-specs}
- **MIDI behaviour (forum users citing the manual):** the Heat can send MIDI clock and program change (manual p.18 of the MKI-era manual); forwarding notes received over USB to MIDI Out is reported as not possible; the MKI-era manual recommended a TM-1 TurboMIDI interface for sending OS upgrades to the MIDI In port (the current +FX notes recommend the C6 - SysEx Tool). `[?]` {elektronauts-heat-midi}
- **Signal path (+FX):** forum users quoting the manual: the digital effects form an "FX block"; an **analog-only mode turns off all digital effects and gives a pure analog path with no AD/DA**. So the +FX digitises the signal only when digital effects are in use - relevant for anyone modelling its processing chain. Headphone peak level is given as +19 dBu (one listing) and +22 dBu (Equipboard) - unresolved. `[?]` {kvr-heatfx} {equipboard-heatfx}
- **Third-generation naming:** a merchant calls the +FX "the third generation"; Elektronauts users joke about an "Analog Heat III+FX". Not a hardware statement. `[?]`
- 2026-10-31, second attempt: the elektron.se +FX support page and the explorer page returned a site error (client_error); still unread.
- Needed but not read (the first fetch was not approved): the elektron.se support pages for Analog Heat +FX, the explorer/spec page and the manuals (MIDI implementation, modulation matrix, OS upgrade steps). See [`../MINING.md`](../MINING.md).

## Tooling that already lists the Heat
- elektron-firmware-tool names Analog Heat MKI, MKII and +FX among supported devices (container tool, not a mod). {elektron-firmware-tool}
- Elektroid (sample/SysEx manager) lists Analog Heat MKI, MKII and +FX. Overwitch (Overbridge audio on Linux) lists Analog Heat, MKII and +FX. {elektroid} {overwitch}
- screendump lists Analog Heat as known but **not implemented**. {screendump}
- Neither the Lapin list nor altstrument.org carries a firmware entry for any Analog Heat.

## Analog Heat +FX OS 1.02 - first firmware facts (findings by 70b185, owner of this repo) {own-heatfx-notes}
Source: the owner's own private Heat +FX research, notes as of 2026-10-28; **not independently checked**. {own-heatfx-notes} Static facts were read from the stock file
`Analog-HeatFX_OS1.02.syx` (1,229,088 B, SHA-256 `85abe773c9e2284cd1b2aaaf1f599ec0f800f56f4b34127214fe998f1a2cfe63`, build 2024-10-08) with
elektron-firmware-tool, elekloader's codec and a ColdFire disassembler. Facts marked `[hw]` were seen on the owner's unit. Nothing here is copied from other devices.

**Container and sections** `[doc]`
- SysEx device byte **0x13**. Container **ELE3**, build "S0063", version "1.02", 969,776 B. **No trailer and no HMAC seal.** The byte-exact round trip works, and a second, independent unpacker (digikit elz) agrees.
- Sections:
  - 5 meta: 15 B, timestamp "241008 20:29:59", not packed.
  - 2 bootstrap: 26,638 B, runs from SRAM `0x80000400`, stack `0x80010000`, entry `0x80000ddc`. **It holds the STARTUP MENU** (TEST MODE, EMPTY RESET, FACTORY RESET, OS UPGRADE) and the bootstrap upgrade.
  - 1 **FPGA: Xilinx bitstream**, 54,664 B, sync `aa 99`. It is loaded by the OS ("INITB WENT LOW..."); its role is unknown.
  - **3 MAIN OS:** 2,174,964 B, destination `0x40000400`, entry `0x40001384`.
  - 4 updater: 29,384 B, not packed, destination `0x80000400`.
- There is **no DSP section**. Section hashes are in the owner's notes.

**CPU, memory and audio path** `[doc]`
- CPU: **ColdFire MCF5441x**. 1,036 of 1,037 peripheral accesses hit MCF5441x modules.
- 64 MB DDR: the updater tests `0x40000000-0x44000000`, and the stack starts at `0x44000000`.
- The updater copies section 3 with its 8-byte header to **`0x40200000`** and unpacks it in place to `0x40000400` (aPLib). The image ends at `0x402133F4`. The smallest write/read pointer gap is 825,529 B for stock and 774,349 B for a repack.
- After boot:
  - `0x40000400-0x40206000` stays in DDR.
  - `0x40206000-0x4020b4fc` is copied to SRAM `0x80000000`, and `0x4020b4fc-0x402133f4` to SRAM `0x80008000`.
  - DDR from `0x40206000` up to `0x426383d0` is then cleared.
  - **Custom code therefore only lives below `0x40206000`.** Unreferenced zero runs of 2 KB or more: `0x402057c4-0x40206000` (2,108 B) and `0x4019efbc-0x4019f7cf`.
- VBR is in RAM at `0x40000000`. Device handlers are installed at run time.
- **Audio runs on the ColdFire itself:**
  - SSI1 with eDMA channels 52 and 54. Channel 54 raises the interrupt (vector 174, priority 6).
  - Its handler (`0x400a3e84`) timestamps the block, counts it and raises a software interrupt (vector 191, priority 5, handler `0x400a3ee6`).
  - The software interrupt processes a 4 x 512-byte ring in SRAM.
  - 32 frames x 4 channels x 4 bytes = 1,500 blocks/s; Analog Meat describes the same block size and rate {analog-meat-1228}.
- The MAIN OS contains a **factory console** (`#UPGRADE`, "READY FOR BOOTSTRAP", `#FULL_UPGRADE`, `#FACTORY_DUMP`, `#DUMP_CALIBRATION_BLOB`, `#ERASE_CALI...`). **Never touch it.** There is no copy of the bootstrap in the MAIN OS.
- UI pages are built on first open and then reused. Title strings are copied at that point, so a live display needs a different path.

**On the unit** `[hw]`
- test01: a 12-byte text change in the MAIN OS only, everything else stock, repacked by the owner's own packer and installed through OS UPGRADE over DIN. It boots, shows the change, and sound and presets are normal (2026-10-26).
- test02: a 42-byte hook in the audio software interrupt, placed in the `0x402057c4` cave, wrote a digit into a page title. **Own code ran on the unit.** Whether it runs persistently is still open.

**Process the owner adopted** (worth copying for any new device)
- Only the MAIN OS may differ from stock. A build gate refuses anything else: bootstrap, updater, FPGA and meta stay byte-identical, and the version string and checksums stay as stock.
- Two independent unpackers are used as a cross-check.
- Patch scripts check the stock hash and the expected bytes before each write.
- A pre-commit hook and CI keep firmware out of git. A synthetic, unflashable test container (device id 0x7D) is used for tests.
- Toolchain: binutils 2.43.1 and gcc 14.2.0 built for `--with-cpu=54418`. A disassembler wraps QEMU's m68k tables, which cover ISA_A/A+/B and EMAC but are incomplete for ISA_C, so elekloader's decoder serves as a cross-check.

**Open**
- The flash budget for a larger MAIN OS and the role of the FPGA. (CPU load and the preset format: measured and described by Analog Meat, next section.)
- Context (as of 2026-10-28; the first public research followed on 2026-12-28, next section): there was no public Heat +FX firmware research, and Elektron ended firmware-mod discussion on Elektronauts on 2026-09-23. The owner has paused further firmware-internals work. Update 2026-11-03: a first public custom-firmware announcement for the +FX appeared on elektronmods.com ("Analog Heat FX+ MultiMode, Beta 0.1", screenshots only, no repo, features and unit test not stated); catalogued as a candidate. `[?]`

## Analog Heat +FX OS 1.02 - notes of the Analog Meat project (2026-12-28) {analog-meat-1228}
Source: hillbillypolenta's `docs/os102.md`, `docs/developing.md` and `build.py`: OS 1.02 read statically and run in digiemu; the mod ran on one unit. Lines the author marks as inferred are `[?]`. Same stock file as above.
It agrees with the profile above on the load address, the audio interrupt (`0x400a3ee6`), the SRAM copies and the sections.

**Hardware** `[doc]`
- ColdFire V4 (MCF5441x) with EMAC, bus clock 132 MHz (measured); the core probably runs at 264 MHz `[?]`. DTIM0 (`0xfc07000c`) counts at the bus clock.
- SPI flash: Winbond W25Q16JV, 2 MB: bootstrap up to `0x00ffff`, OS container from `0x010000`, OS storage from `0x1a0000` to the end.

**Audio path** `[doc]`
- 48 kHz, blocks of 32 stereo frames, 1,500 blocks a second. The audio interrupt (`0x400a3ee6-0x400a4df6`) runs the effects in the order the preset stores. Id 4 is the analog Heat stage: one loop (`0x400a45c2`) runs what comes before it, another (`0x400a46a0`) what comes after.
- Effect dispatcher `0x40017a94` (id, params, audio, enabled) with 16-bit offsets from `0x40017abe`. Ids: 0 delay, 1 reverb, 2 chorus, 3 bits, 4 Heat, 5 compressor, 6 warble, 7 bass focus. **Effects that are off are still called and in stock cost nearly as much.**
- Levels: a full-scale input reaches the effects at -20.8 dB re 2^31; the stock level bars are full at -18.06 dB. After the last effect come VOLUME (table `0x40113628`; 100 = 0 dB, 127 = +6.8 dB) and OUTPUT GAIN (`0x400a3c6c`, x1 to x16, saturating). Analog mode does not pass there.
- The delay-line set-up at `0x400175f0` also sets MACSR to `0x20`; a mod that replaces the effects must keep that.
- The OS glides parameter values over 16 ms and can stop just short of the target, so give 0 dB a small dead zone and round list values.

**Tasks and traps for C code** `[doc]`
- Task switch `0x40000410`, current task in `0x4160d0ac`. **It does not save the EMAC registers**, so code that uses them in a task must swap them itself.
- The main task idles at `0x400a7e46`; one UI task handles keys (`0x4007f6be`), encoders (`0x4007f734`) and redraws 20 times a second.
- OS functions return pointers in `d0`, while `m68k-linux-gnu-gcc` expects them in `a0`: declare such functions as returning an integer.
- SysEx router `0x40071af6` (message, length, port; ports 2 and 4 are USB), send `0x4007351c`.

**Presets and parameters** `[doc]`
- Preset in RAM at `0x405f307c`: parameter words from +36, chain order at +268, on bits at +288. A stored preset is a 16-byte header (version at +8, checksum at +12 from `0x4004624c`) and 288 bytes; reader `0x40041f16`, writers `0x40040e8e` and `0x40040c34`. Bytes 48 and 49 are never written by stock.
- **Stock presets do not say which effects they were made with.** Analog Meat marks its presets in bytes 48 and 49 and loads unmarked ones with the new effects off and at defaults. Any mod that reuses effect parameters needs such a guard.
- 189 parameter descriptors of 152 bytes at `0x404d9db8`, made at boot; read a value with `0x400820b4`, write with `0x40081f56`; range 0 to `0x7f00`.

**Screen** `[doc]`
- 128 x 64, one bit a pixel, y from the bottom, stored column by column. Text `0x40068910`, box `0x40067cf6`, vertical line `0x400671a8`, picture `0x40068cb0`. Effect pages are built in `0x40088c00-0x4008a4c0`.

**Room for code** `[doc]`
- `0x4014479c-0x4017f11c` (240,000 bytes) is warble's noise recording: free once warble is replaced. The code of the replaced effects adds about 8 KB. Both lie below `0x40206000` (rule A27).
- Delay memory, seen uncached: `0x46800000`, `0x46810000` (576 KB), `0x468a0000` (32 KB) and `0x46c00000` (4 MB), cleared at boot. That nothing else uses it is inferred `[?]`.

**Load, measured on one unit** `[hw]`

| Build | Average | Longest block |
|---|---|---|
| Stock OS 1.02 | 75.6 % | 80.8 % |
| Five effects taken out (compressor and bass focus stay) | 36.9 % | 43.9 % |
| Analog Meat, all effects set | 69.9 % | 76.4 % |
| ... with its SPECTRUM screen open | 73.5 % | 79.2 % |

- Stock effects on average: warble 9.4 %, reverb 7.6 %, chorus 5.6 %, bass focus 5.6 %, compressor 5.3 %, bits 5.0 %, delay 3.6 %. `[hw]`
- The real cost was about 1.5 times what digiemu counts. `[hw]`

**Install and recovery** `[doc]`
- The startup menu takes MIDI IN (DIN) only, not USB. In it, MOD is OS UPGRADE, **HEAT erases all presets and FX is the factory reset**. If the transfer fails with a checksum error, use C6 with 50 ms between messages; one owner reported that this solved it.
- The project advises practising the recovery with the stock file before the first modified one.

## MIDI numbers of Analog Meat's effects (OS 1.02, 2026-12-29) {analog-meat-1229}
- **Each knob of Analog Meat's new effects takes over the CC and NRPN number of a stock setting** (PARAM INPUT on), so a controller map made for the stock effects moves something else on a modified unit. `[doc]`

## Unknown / to do
**+FX OS 1.02 now has a first profile (section above).** For MKI and MKII nothing is verified: CPU/DSP architecture, container specifics, signing, memory map. First step would be running elektron-firmware-tool on the user's own Heat OS files (not by an agent without the user's files).

## Findings from the full re-read of all projects (2027-01-02)
- **Analog Heat +FX, OS 1.02:** Never change the bootstrap or raise its version: a higher bootstrap version makes the unit rewrite its bootstrap, which can't be undone. `[doc]` {analog-meat-s0102}
- **Analog Heat +FX, OS 1.02:** Stock drops a CC value that falls outside a parameter's range, so CC 127 on a knob that ends between two steps is ignored. `[doc]` {analog-meat-s0102}
