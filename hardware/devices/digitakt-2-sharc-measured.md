# Digitakt II (OS 1.17) - SHARC facts measured on a real unit

**Findings by 70b185 (owner of this repo)**, from their own private Digitakt II DSP project (a replacement for the STRETCH machine's SHARC code), notes up to
2026-10-29. Key: {own-dt2-notes}. **Not public, so not independently checked** where no other source is cited. Many figures are measured on a real Digitakt II with a
read-only USB probe or with telemetry sent as audio, so they carry `[hw]` here. Everything else is static reading or emulator `[emu]`.
Addresses are DT2 OS 1.17. The section 7 (SHARC) image is byte-identical to 1.16, so digikit's 1.16 SHARC addresses apply.
Code addresses marked "sw" are short-word SHARC addresses. DM data addresses are byte addresses, 4 units per 32-bit word.

## 1. Timing - the numbers that matter
- **The core runs at 1.000 GHz** (DSP clock against the host's wall clock: 1000.1 MHz median). A block is 32 samples at 48 kHz = **666,667 cycles, 1,500 blocks/s**. Earlier "~650k / ~975 MHz" figures were a unit error (counted in units of 1,024). Guards built on 650k are about 2.5 % too strict. `[hw]` {own-dt2-notes}
- **Stock load with nothing playing: about 43-49 %** (word 0 ~280-320k cycles, idle-task measure 48.6-49 %). `[hw]`
- **On the Digitakt II, reply word 0 is a true load figure.** It tracks an idle-task measure second by second, about **6.5k cycles/block below it** (interrupts, RPC, timers outside the frame handler). This differs from the Digitone II, where dn2_firmware_explore found word 0 misreading. Add ~6.5k for the whole DSP. `[hw]`
- Device cycles are about **2x the emulator's instruction count** for this project's own code, which reads samples from DDR. The emulator models no memory stalls. Stock render code is reported at ~9 cycles/instruction on the DN2. A hard stop that the emulator showed overshooting by ~25k overshot by ~75k on the unit. `[hw]` ([I36](../INCIDENTS.md#i36-the-emulator-undercounted-dsp-time-by-2x-to-12x))
- Free budget with one plain stock track: about 330k cycles per block (calibration burn builds). `[hw]`

## 2. FreeRTOS on the DT2 SHARC (static, confirmed by a task-switch hook on the unit)
| Priority | Task | TCB | Behaviour (nothing playing) |
|---|---|---|---|
| 0 | IDLE | `0x2698d8` | 1,500 switch-ins/s; ~51 % of the DSP |
| 1 | RPC | `0x2cc550` | runs only when the ColdFire asks; **sample loading wakes it** (7.9 %, 472 switch-ins/s) |
| 5 | Audio | `0x2cb548` | woken once per block; ~48.6 % |
| - | Tmr Svc | - | waits on its queue (TmrQ) |
- Priorities **2-4 and 6 are unused**, probably with configMAX_PRIORITIES = 7. A task at priority 2-4 runs only after Audio finishes its block and is preempted by the next one, so it **cannot make Audio miss a block**. Only work inside Audio, or at priority 6, can. `[hw]`
- Kernel globals: `pxReadyTasksLists` `0x2ca2e8` (20 bytes each), `pxCurrentTCB` `0x2ca3e0`, `uxCurrentNumberOfTasks` `0x2ca3e8`, `uxTopReadyPriority` `0x2ca3f0` (bit mask, `31 - leftz`), `xSchedulerRunning` `0x2ca3f4`, `uxSchedulerSuspended` `0x2ca414`. The TCB is 88 bytes and statically allocated (`xTaskCreateStatic` sw `0xb86014`). Stack overflow check method 2 (`0xa5a5a5a5`). **No run-time stats are compiled in.** `[doc]`
- `prvIdleTask` is at sw `0xb863ca` with no idle hook; its back edge is at sw `0xb863df`. `vTaskSwitchContext` sw `0xb85af7` stores `pxCurrentTCB` at sw `0xb85b6b`. Both are workable hook points for an idle counter or a task map, at ~250 device cycles per switch (~0.1 %). L2 code loads at byte `0x20000000` (sw `0xb80000`). "Audio" and "RPC" are created from internal-memory code (sw `0x1c3f6a`, `0x1c7775`). `[hw]` (hooks ran on the unit)

## 3. Missed blocks, overload and "bitcrush until reboot" (what the runs showed)
- **A late block is always a whole missed block.** Audio is locked to the block interrupt. If one block's work runs past the next interrupt, that interrupt is lost and Audio runs one block later: an exactly one-block dropout, never drift. `[hw]`
- **The stock engine governs its own per-block load.** With 8 heavy stock tracks the Audio task ran at 99-100 % for whole 4 s windows and **missed no block**. Misses happen only when extra code inside the Audio task adds work the stock governor doesn't know about. **So a custom engine must stop on a per-block deadline measured from the block start, with margin, not on an average budget.** `[hw]`
- **Provoked missed blocks (54 in one boot, three back to back) did NOT cause the sticky bitcrush.** Neither did stock overload, nor sample loading at low load. The sticky "everything bitcrushed until reboot" appeared only with several custom-engine tracks at extreme settings. An emulator write audit showed no stray stores, so the cause is still open. Proven causes of a sticky whole-mix bitcrush from earlier builds: a render call much longer than a block with interrupts off; NaN/Inf reaching stock FX feedback; a value routed through a "free" stock parameter slot; overrunning the L2 area. `[hw]`
- Reading load by sampling word 0 (~17 reads/s = ~1 % of blocks) misses single late blocks. Count late blocks on the DSP side instead (task-switch gaps > 1.25 blocks). `[hw]`

## 4. The ColdFire <-> SHARC reply record
- The SHARC writes two copies, at DM `0x266220` and `0x267220`. A selector at `0x261ca4` picks the copy being written (`0x266220 + (sel << 12)`), so write both. The ColdFire copies it every frame to **`0x8000488C` (2,748 bytes, at most 687 words)**. The 16-bit halves arrive swapped. `[hw]`
- **Word k is at `0x266220 + 4k`**, not `+ k`. Two test builds wrote to the wrong place because of this; copy addresses from the compiler's disassembly. `[hw]`
- **Words 7-678 are audio, none of them is free (corrected 2026-12-27).** They start at `0x800048A8` and hold 32 frames of 84 bytes: 28 channels of 24 bits, big-endian in plain byte order as the main processor reads them. The stock reader `0x4002d36c(channel, frame)` takes channels 0-13 from the SSI receive buffer at `0x4fe57100` and channels 14 up from here. Right behind the record, at `0x80005348`, the main processor's command block starts. `[doc]` (static, stock image) {own-findings-1227}
- **What the earlier reading got wrong:** this page said that 670-676 arrive untouched and that a table of 21 words per track starts at word 7. The probe was right that a value written to 670-676 arrives; it arrives in the place of samples in the last frame of the block, and so it is heard on USB and Overbridge channels (rule A26). The "21 words per track" are the 84 bytes of a frame. `[doc]` (static) {own-findings-1227}
- **Words 1-6 are rewritten by the firmware** after the block, so writes there never arrive. Word 5 is the firmware's while a track plays (unlike the DN2). **Words 679-686 are the firmware's too.** `[hw]`
- **Words 679-686 are the play heads (reported 2026-12-30),** a halfword a track: position / length as a fraction of 32,768, negative when the track does not play. The DSP writes them every block and the SRC page draws them from the copy at `0x80001a9c`; values written there show up as wrong play heads. `[hw]` {heavylight-notes-1230} (Finding 190 below says that nothing reads this copy; the play heads on the screen speak against it.)
- **Status values in words 672-676 were heard on a unit** as a loud constant tone at 1.5 kHz over USB (I394). `[hw]` {own-findings-1230}
- **digikit made the same mistake with other words (I406):** 32 diagnostic words at bytes `+0x44` to `+0x4b` of the rows 1 to 16, that is word `7 + 21 x row + 17` and the next one, 45 to 361 in all. They fall on the last byte of row channel 22, all of 23 and 24 and the first byte of 25. Row channels 20-21 are the delay return, 22-23 reverb, 24-25 chorus, which the host sees as Overbridge channels 35-36, 37-38 and 39-40. Words 674 and 675 of I394 are the same two places in row 31. `[emu]` {digikit-f257}
- **What digikit's map of the whole record adds (DT2 1.17 and DN2 1.12):** word 2 (`+0x08`) is the sampler's preview position on the DT2 and has no reader on the DN2; on the DT2 the last 32 bytes (words 679-686) feed the meters and the slice playhead and all go out over USB, which corrects finding 190 below; on the DN2 nothing reads them. Only bytes `+0x1a` and `+0x1b` have no stock reader or writer on either device. Static scan and emulator; on the unit our probe saw words 1-6 rewritten, so try that place before you rely on it. `[emu]` {digikit-f257}
- **Who reads the record copy (digikit finding 190, static, DT2 1.17 and DN2 1.12):** besides the ISR that passes the buffer to the SPI driver, stock reads only the slot rows from `+0x1c` (halfwords `+0x1c/+0x1e/+0x20` of 0x54-byte rows, and 0x20-byte copies from `+0x1c`; these rows are the audio frames described above), one halfword at `+0x16`, and on the DT2 16 bytes at `+0xa9c` or `+0xaac`, whose copy nothing reads. No stock code reads word 0 (the cycle delta). DN2 1.12 sites: `0x40025e8a`, `0x4002540c`, `0x400277ac`, `0x40027978`, `0x40027a08`, `0x40027a10`, `0x40027a34`, `0x4002795a`; DT2 1.17: `0x4002dd60`, `0x4002d3a8`, `0x4002f0dc`, `0x4002f108`, `0x4002ef90`, `0x4002f148`, `0x4002f1b8`, `0x4002f1cc`, `0x4002f1f6`. A scan coverage of about 97 % is a lower bound (a pointer held in memory is not seen); the table was checked by one reviewer. `[doc]` {digikit-f190}
- **The code channel's acknowledgement rules, compared with a real DSP in the emulator:** window 1 and 2 writes are bounded by the row counts the DSP image linked; a chunk past its window stops the transfer (status 3); a bad check word is counted and the resend taken; an empty non-END chunk counts as bad. digikit's DSP-less responder matched the emulated SHARC's acknowledgement on every frame of four sessions on each device. `[emu]` {digikit-f190}
- **Where a per-block DSP hook can see this block's voice types (digikit finding 189, static plus rig counts, DT2 1.17 and DN2 1.12/1.11):** the frame consumer (DT2 `FUN_1c2b24`, DN2 `FUN_1c2712`) copies the received words into a working copy with two copy loops and nothing else writes the voice type words (DT2 short words at `0x255970 + 2t`; DN2 frame halfwords at `0x25c48c + 148`); then it calls the voice loop (DT2 at `0x1c3083`, DN2 at `0x1c3044`). The instruction `R12 = 0x252d3c` at `0x1c307a` (DT2) or `R12 = 0x257e6c` at `0x1c3038` (DN2, the same bytes on 1.11) sits between the two, with R4, R8 and R12 dead and SIMD off, so a hook there sees the types every slot of the block reads. Stock's voice dispatch over all slots costs ~281 instructions a block on DT2 (32 voices) and ~200 on DN2 (16 slots); a loader's dispatch that tests every empty slot costs ~58-61 instructions per slot, which a per-block bitmap cut to 26-28. `[doc]` / `[emu]` (rig counts) {digikit-1209}

## 5. STRETCH machine contract (measured in the emulator, used on the unit)
- Render `FUN_1c5576 -> FUN_1c5615`, only caller `FUN_1c642a` (selector 2). Replace the body. **Do not patch the call at `0x1c6af1`.** The stock renderer costs ~1,720 instructions per 32-sample call. `[emu]`
- Call: R4 = voice record (`0x2412cc + v*0x1d8`, 32 records), R8 = output (32 floats, 48 kHz, int16/32768 scale), R12 = 32. Voices are rendered in ascending order 0..31, so a new block starts when v <= last v. Record words: w00 sample pointer (int16 mono, L = voice 2t, R = 2t+1), w62/63 length, w64/65 loop start, w68/69 end (Q31), w6a/6b step (Q31, 96 kHz units), w6c/6d phase, bytes 0x1b8 active / 0x1b9 stop / 0x1bb reverse / 0x1bc loop, w72 = a (tempo fit, float) and w73 = b (pitch ratio). A trigger is visible as w70 == w71 == 0. +4 is a 96 kHz work buffer and +0x104 is decimator state, **not scratch**. Tempo is a float BPM at DM `0x252d50`. `[emu]`
- Stock STRETCH: fixed 2,048-sample grains, 128-sample crossfade, linear interpolation. `a = BPM*(end-start)/(96000*120*2^bars)`, grid speed `clamp(a, 0.125, 4) + P - b`. `[emu]`
- Knob frame working copy: short at `0x2558dc + 0xde + 0x60*track` (the hidden CFADE slot, 0..0x7f00). **Routing a value through this "free" slot also feeds a stock per-voice flag that acts on the delay feedback** (`FUN_1c24e9`, slot struct `0x2506ec + v*0xdc + 0x10`). That leaked into the delay and once caused a sticky bitcrush. Check every reused slot with a memory-write diff of the stock chain. `[hw]`
- The SHARC upload in MAIN OS checks only `length <= 1 MiB` (no fixed size). Insert new boot blocks before FINAL. `[doc]`

## 5b. How a sample reaches a SHARC voice (digikit finding 15, DT2 1.16, emulator) {digikit-f15}
- **Samples go to the DSP over link port 0** (LP0_CTL `0x30FFE000`; SEC sources 81/82/168), not over the frame link. LP1 is unused.
  - One transfer is 0x401 words: a tag and 1,024 payload words.
  - Tag `0xFFFFFFFF` means a slot header: slot, startL, startR, rate, len. Stereo means startL != startR.
  - A tag below `0x19200` is a page number into the 400 MiB DDR sample pool at `0x8422B9C8`.
  - This is the RPC-task work the owner saw while samples load.
- **Slot table:** 0x14-byte records at DM `0x257810 + slot*0x14` (start L/R relative to the pool, length, ...), at most 0x401 slots.
- Track t owns voices 2t and 2t+1, with no dynamic allocation (unlike the DN2). The frame's trig mask is at payload `0x22` (bit t = track t). `[emu]`

## 6. Memory rules learned the hard way
- **L2:** the static analysis says `0x2001ab7c..0x20100000` minus `0x200fa000..0x200fe000` is free, but going past **`0x200f5a74`** gave clicks and leaks into the delay on the unit. Keep your data at or below that. `[hw]`
- **External DDR:** the stock output buffer (`0x8045b3c0`) and the sample data are in DDR. Per-sample stores to the DDR output buffer crashed the unit (continuous tone), although the emulator was bit-identical. **Render into L2 and copy once per block.** Read int16 samples two at a time. `[hw]` ([I17](../INCIDENTS.md#i17-per-sample-stores-to-the-ddr-output-buffer-crashed-the-unit))
- DM and PM data caches are not coherent on DDR (DN2 finding). Don't write through one bus and read through the other. `[doc]`
- Keep long calls short with interrupts off: a watchdog of **at most ~1M cycles per call**. Burns of ~1.27M with interrupts off left no lasting harm; longer calls knocked the audio stream out of step for good. `[hw]`
- Save MODE1 on entry and restore it on exit. A changed MODE1 alters the whole stock DSP until reboot. `[doc]`
- Never let NaN/Inf/huge values leave the machine: per-sample guard `!(|x| < 1e6)` -> 0 and restart the voice, clip to ±2. `[hw]`

## 7. selcc/selas (selache) traps, each seen on the unit or in the emulator
- `double` is 32-bit float. A read position in float loses resolution from ~22 s into a sample, which sounds like sample-rate reduction. **Use Q32.32 fixed point for positions.** `[hw]`
- No integer `/` or `%` where the operand can be 0 (`___umod32` runs LCNTR = 32 - leftz(x); 0 means a hang).
- No loops with early exit (`break`/`return`): they become DO loops left by a jump.
- `int more = a < b; while (more)` compiled into an endless loop. Write a counted `for` with an `if` body.
- Large initialised `static const float` tables arrive as garbage, so compute them at run time. Complex float expressions passed as arguments lost terms. `static int a = 1, b;` lost `b`. Keep compound conditions simple. Pass at most 3 arguments (stack arguments are passed wrongly) or a struct pointer.
- selas: multifunction (MUL+ALU) and dual-load forms are encoded wrongly; `Ia = MODIFY(Ib, ..)` becomes `Ib = ..`; system registers (MODE1, LCNTR, EMUCLK) moved in 48-bit form are wrong, so use compressed code. Negative shift immediates are wrong (`023e 0000` vs stock `023e 7800`: ILOPI on the unit). Shift by a register.
- selcc treats R3, R5-R7 as scratch where the ADI ABI preserves them: save them at the bridge.
- A selcc peephole bug (frame-reload forwarding clobbering the reload register) was patched locally. The patch also added a `SELCC_SAFE=1` switch that skips the post-allocation peepholes. If code misbehaves only when optimised, try that.
- DAG registers moved via the same DAG's addressing hang the unit; move them through R registers. Same rule as the DN2 skill.

## 8. Measuring on the unit without a debugger
- **Read-only USB SysEx probe in MAIN OS** (by heavylight, derived from irpina/digihealth via dn2_firmware_explore): `F0 00 20 3C 7D 00 <pack7> F7`. Commands: HELLO 1 (returns word 0) and PEEK 3 (address, up to 256 bytes). There is no write command. It hooks the SysEx router at `0x40120006` (router `0x4011ffda`, header `0x4021e5d2`, send `0x40121d2a`, USB port 2), and the router itself drops device id 0x7D. It fits in 532 bytes of a free 896-byte run in MAIN OS 1.17 (`0x402e4f64`, `0x402e609c`) and coexists with Deja Vu V5.1, Musical V4 and Zoom V11. It also went into an elekloader-built image. It is built with plain binutils (`m68k-linux-gnu-as -mcpu=5475`). **Overbridge suspected of conflicting:** keep the probe build separate. `[hw]`
- **Telemetry as audio:** a DSP track outputs one constant level per block (frame of 47 blocks with sync levels), recorded via an Overbridge track output. Overbridge applies a DC-blocking highpass (one pole, a = 0.9981 at 48 kHz) that the decoder must undo. About 50 % of frames decode. `[hw]`
- Load display build: show peak cycles per call on the playhead. This is the only figure that includes real DDR stalls without a probe.
- Recovery used throughout: FUNC at power-on, TRIG 4, stock `.syx` over DIN. Bootstrap 0x0201 is the same on 1.16 and 1.17, so the 1.16 <-> 1.17 update is reversible. `[hw]`

## 8b. L1 banks 1 and 2, the audio task, memory reads (DT2 1.17, 2026-12-30) {heavylight-notes-1230}
*Not independently checked: this section rests on unpublished notes only (heavylight's, and the owner's where the second key stands).*

- **L1 bank 1 from `0x2e8000` to `0x2ec000`, right below the 16 KB data cache, is not loaded and not addressed by stock,** and was all zero and unchanged on a unit in two passes at rest. A small piece of the owner's own code has run there without a reported stop {own-findings-1230}; a run over hours is missing, and rule A156 forbids code in this block while the data caches are on, so use it for data. `[hw]` / `[doc]` (static)
- **L2 `0x20088000` to `0x200a0000` was untouched in the same scan.** `[hw]`
- **Write every L1 word before anything can read it,** also behind your code, where the prefetch reads; an emulator reads unwritten memory as 0 and hides it. `[doc]`
- **No code in L1 bank 2:** two private builds stopped there (I393). `[hw]`
- **The audio task runs one block only if exactly one notification waits:** the loop at `0x1c7750` (short-word address) tests the count for 1. With two waiting a block is left out, and the buffer half (`0x25f780`) may then stay off by one. Whether that is the lasting bitcrush is open. `[doc]` (static) (one reading) In normal running none was skipped in 1,500 blocks. `[emu]`
- **Reading memory in order costs the same everywhere:** 256 reads took 7,976 cycles from L1, 7,985 from L2 and 7,980 from DDR; from DDR one word in 33 took 32,864, one in 1,031 took 19,407. The data cache works for DDR, and a miss costs about 45 to 97 cycles. `[hw]`
- **Writing B6 or B7 also loads I6 or I7:** restoring B7 before I7 leaves the stack pointer at the base of the stack for a few instructions, and an interrupt then saves its registers below the stack. Do not restore B registers you did not change. Not shown to have caused a stop. `[doc]` (static)

## 9. digikit's module DSP contract (DT2 and DN2, rig, 2026-12-02) {digikit-1202}

digikit's SHARC-only rig checks every block: a machine call returns within 400,000 instructions, preserves M5-M7, M13-M15, L0-L5 and MODE1, writes 32 finite output samples no larger than 8.0, and stays within the DSP headroom / 16 per block (the full headroom on a note-on block); an effect hook returns within 200,000 instructions, stays within min(headroom) / 4 plus 900, and stores only to its output block, data, bss and stack. These are digikit's rules, not limits of the stock OS. `[emu]`
