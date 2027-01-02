# Stock firmware bugs: what Elektron's own OS gets wrong

Bugs in the official OS that mod developers found while testing, collected from the projects' own repositories
(READMEs, changelogs, module notes, test logs) and from our [incident register](INCIDENTS.md). Use it while testing:
a misbehaviour you see with your mod may be stock. **Reproduce it on the unmodified OS with the same steps before you
blame your mod**, and check this list first.

How to read an entry:
- **Device and OS:** where it was seen. Unless an entry says otherwise, nobody has checked other OS versions.
- **Trigger:** the steps that show it, as the source gives them.
- **Workaround:** what a mod (or a user) can do. "Fixed by <project>" means a community mod patches it.
- **Test tip:** how to keep it from spoiling your own test.
- **Found by:** the project and how the cause was found (seen on a unit, read from the code, emulator).
- Evidence levels as everywhere: `[hw]` seen on a unit, `[emu]` emulator only, `[doc]` the project's statement.
  Source keys `{…}` resolve in [SOURCES.md](SOURCES.md).

Numbers (SB1, SB2, …) are permanent. Report a stock bug with the
[stock bug issue form](https://github.com/70b185/Aggregat/issues/new?template=stock-bug.yml), or by a pull request
that adds an entry. Rule C12 in [AGENT-RULES.md](AGENT-RULES.md) says when to check this list and when to add to it.
The website (tab "Stock bugs") and `export/aggregat.sqlite` (table `stock_bugs`) carry the same list.

**Does the newest OS still have them?** Elektron's release notes list **no bug fixes** after the versions most mods
pin: Digitakt II 1.17 (improvements only), Digitone II 1.12 (improvements only), Syntakt 1.42, Analog Heat +FX
1.02 (Overbridge support only) ([DT2](https://www.elektron.se/se/digitakt-ii-os-release-notes),
[DN2](https://elektron.se/release-notes/digitone-ii), [Syntakt](https://www.elektron.se/se/syntakt-os-release-notes),
[Heat +FX](https://www.elektron.se/se/analog-heat-fx-os-release-notes), read 2026-11-07). A bug seen on the pinned
version is therefore probably also in the newest one; that is an inference until someone checks.

Devices: [Digitakt II](#digitakt-ii) · [Digitone II](#digitone-ii) · [Digitone mk1](#digitone-mk1) · [Octatrack](#octatrack) ·
[Analog Rytm](#analog-rytm) · [Model:Cycles](#modelcycles) · [Monomachine](#monomachine) · [Analog Four](#analog-four) · [Syntakt](#syntakt) · [Looks like a bug, is not](#looks-like-a-bug-is-not)

## Digitakt II

SB20 (below, under Digitone II) concerns the Digitakt II too.

### SB61. A pattern dump over USB MIDI can arrive with wrong bytes when the computer reads too slowly (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17. The same two numbers are in the code of Digitone II 1.12, Syntakt 1.42 and Digitakt mk1 1.54, so these very likely have the fault too; no dump was tried there
- **Area:** USB MIDI send, SysEx dumps
- **Symptom:** a pattern dump arrives with its full length and a normal end, but bytes inside it are wrong.
- **Trigger:** the host fetches the dump more slowly than the OS queues it. In the emulator, with one piece fetched every 0.125 ms, all five dumps tried were wrong in many places; a repeat with the unmodified stock image gave two wrong dumps out of two.
- **Cause:** the OS queues the dump in pieces of 192 USB bytes (144 SysEx bytes) and does not hold back when the queue is full: with 21 pieces waiting, the next one overwrites the start of the oldest, which spoils 45 SysEx bytes. The reason is one number (reported 2026-12-30): the send ring wraps after 4,032 bytes, but the check before a write lets up to 4,091 bytes wait (`cmpi.l #0xffb` at `0x400047aa` on DT2 1.17 and DN2 1.12, `0x40004a96` on Syntakt 1.42, `0x40004a06` on Digitakt mk1 1.54). We found both numbers in all four stock images.
- **Workaround:** on the host, check every dump's checksum and request the whole dump again when it is wrong; the length does not show the fault. The last five bytes are checksum (two 7-bit bytes, high first), count (the same; the number of packed data bytes plus these 5, modulo 16384) and `F7`; the checksum is the sum of all bytes from byte 10 (counted from 0) up to those five, modulo 16384 ([sysex-and-midi.md](common/sysex-and-midi.md)). A program with its own USB driver should also keep many reads waiting, about 32 of at least 512 bytes: each piece ends one read, and a pattern dump has 708 pieces. In firmware, `0xfbf` in place of `0xffb` (on the DT2 the long at `0x400047ac`) was enough in the emulator: four of four dumps were right in a private build, and two of two in an otherwise unchanged stock image, which before gave none of two.
- **Test tip:** before you blame your dump parser or your mod for a damaged pattern, recompute the checksum of the raw dump.
- **Found by:** 70b185 (private notes, reported 2026-12-27, cause 2026-12-30; stock OS in an emulator)
- **Status:** open in stock; emulator only, not checked on a unit (H77) (not independently checked)
- **Evidence:** `[emu]` (Digitakt II) / `[doc]` (static, cause and the other devices) {own-findings-1227} {own-findings-1230}

### SB64. Pasting a pattern can leave an audio page open on a MIDI track (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17; no other device or version checked
- **Area:** pattern paste, pages
- **Symptom:** the page of an audio track stays open and shows meaningless values.
- **Trigger:** the selected track is an audio track, and in the pasted pattern it is a MIDI track.
- **Cause:** not read; the paste does not change the page.
- **Workaround:** press another page key.
- **Test tip:** if a mod's page shows nonsense after a paste, repeat the paste on stock first.
- **Found by:** 70b185 (private notes, reported 2026-12-30; stock OS in digikit's emulator)
- **Status:** open in stock; emulator only, not checked on a unit (not independently checked)
- **Evidence:** `[emu]` {own-findings-1230}

### SB65. LIVE RECORDING loses some parameter locks while the track records a held note (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17; no other device or version checked
- **Area:** live recording
- **Symptom:** a single control change or knob turn is not recorded.
- **Trigger:** the track is recording a held note; it happens at some times in the step and not at others.
- **Cause:** not found.
- **Workaround:** none stated.
- **Test tip:** a mod that records values should be compared with stock at the same time in the step.
- **Found by:** 70b185 (private notes, reported 2026-12-30; stock OS in digikit's emulator)
- **Status:** open in stock; emulator only, not checked on a unit (not independently checked)
- **Evidence:** `[emu]` {own-findings-1230}

### SB67. MIDI clock and Program Change over USB are dropped while a dump goes out (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17; no other device or version checked
- **Area:** USB MIDI send
- **Symptom:** clock and Program Change messages are missing on USB while the dump runs.
- **Trigger:** ask for a SysEx dump over USB while the sequencer plays with CLOCK SEND on.
- **Cause:** all USB MIDI shares one sender with 32 descriptors, which drops messages without a word while a dump goes out, when no descriptor is free and when the computer has not read for 50 ms.
- **Workaround:** take the clock from DIN during a dump; there none of 34 clocks was lost.
- **Test tip:** a program that asks for dumps must not take the clock from the same USB port.
- **Found by:** 70b185 (private notes, reported 2026-12-30; stock OS in digikit's emulator)
- **Status:** open in stock; emulator only, not checked on a unit (not independently checked)
- **Evidence:** `[emu]` {own-findings-1230}

### SB68. A failed card read is reported as a success (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17; no other device or version checked
- **Area:** +Drive files
- **Symptom:** a file read returns its full length, but the bytes are old or empty.
- **Trigger:** the card fails to answer a block read.
- **Cause:** the page loader `0x40155cd0` marks the page as valid before it reads, and drops the answer of the block read.
- **Workaround:** put a checksum on your own data, and never write a file back only because a read gave nothing (rule A161).
- **Test tip:** make the block read fail in the emulator and see what your code does with the bytes.
- **Found by:** 70b185 (private notes, reported 2026-12-30; read in the stock code)
- **Status:** open in stock; never seen on a unit; the code path was read again in the stock image for this list (not independently checked)
- **Evidence:** `[doc]` (static) {own-findings-1230}

### SB69. FUNC + UP/DOWN pages only once in the sample browser (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.17; on this device since its first OS as far as heavylight knows. The Digitakt mk1 keeps paging. The Digitone II 1.12 (`0x40112192`) and the Syntakt 1.42 (`0x400f55da`) have the same setter; whether a browser there clears it was not checked
- **Area:** sample browser
- **Symptom:** with FUNC held, the first UP or DOWN moves a page, every later one only a row, until FUNC is pressed again.
- **Trigger:** AUTO-PREVIEW on (`0x4099d5d1`); every move then plays a preview.
- **Cause:** paging needs FUNC in the key event and a byte in the view (+`0x1ad`, getter `0x40110814`, setter `0x4011081e`, asked at `0x40029a3a`). The press of FUNC sets the byte (`0x400299b4`), the routine that plays the preview clears it (`0x40026a56`), and FUNC's own repeats do not set it again. The calls were found again in the stock image.
- **Workaround:** press FUNC again before each page; without AUTO-PREVIEW the fault should not appear (not tried).
- **Test tip:** with AUTO-PREVIEW off the emulator always paged; switch it on before you test. With the byte kept at 1 it paged on every press.
- **Found by:** heavylight (private notes, shared 2026-12-30)
- **Status:** open in stock; seen on a unit (not independently checked)
- **Evidence:** `[hw]` (symptom) / `[doc]` (static, cause) / `[emu]` {heavylight-notes-1230} {own-findings-1230}

### SB70. The USB driver waits for the controller without a limit (Digitakt II, Digitone II, Syntakt, Digitakt mk1)
- **Device and OS:** Digitakt II 1.17, Digitone II 1.12, Syntakt 1.42, Digitakt mk1 1.54 (the same instructions in all four stock images)
- **Area:** USB: cable out, suspend, bus reset, change of USB CONFIG
- **Symptom:** none proven. If a wait hangs at interrupt level 6 (cable out), everything should stop at once, sound too; at level 4 or in a task the sound goes on and screen and keys are dead. Neither leaves an exception screen. Three freezes of a unit around USB fit (I391).
- **Trigger:** the controller or its PHY does not answer. The stop routine (`0x40005dcc`) clears the run bit first and flushes after that, which may be why a flush stays open.
- **Cause:** loops with no way out. ENDPTFLUSH for EP1 OUT and IN: DT2 and DN2 `0x40004394`, `0x400043a0`, Syntakt `0x40004680`, `0x4000468c`, Digitakt mk1 `0x400045f0`, `0x400045fc`. ENDPTPRIME and ENDPTFLUSH at a bus reset: DT2 and DN2 `0x40006dda`, `0x40006dea`, Syntakt `0x400070c6`, `0x400070d6`, Digitakt mk1 `0x40006f84`, `0x40006f94`. The controller's reset bit: DT2 and DN2 `0x40006b6c`, `0x40006e1e`, `0x40007114`, Syntakt `0x40006e58`, `0x4000710a`, `0x40007400`, Digitakt mk1 `0x40006fc8`, `0x400072be`. A transfer descriptor to become idle: DT2 and DN2 `0x400056ec`, `0x40005792`, Syntakt `0x400059d8`, `0x40005a7e`, Digitakt mk1 `0x40005948`, `0x400059ee`.
- **Workaround:** a mod can limit the waits: use a few ms of a timer, not a number of passes (a million passes may take 40 to 150 ms, estimated), and count each limit that is reached, per wait.
- **Test tip:** plug and unplug, suspend and reset USB many times, with a phone too, and read the counters.
- **Found by:** heavylight (private notes, shared 2026-12-30); 70b185 for the other three devices
- **Status:** open in stock; on a unit the flush waits did last a million passes (I391) (not independently checked)
- **Evidence:** `[doc]` (static) / `[hw]` (the counts) {heavylight-notes-1230} {own-findings-1230}

### SB77. Random numbers run the same way after every start (Digitakt II)
- **Device and OS:** Digitakt II, OS 1.16
- **Area:** random generator
- **Symptom:** stock draws the same sequence on every boot, so the second boot animation is practically never seen. The same is read for the Digitakt mk1 (1.53) and the Digitone mk1 (1.43).
- **Trigger:** every start.
- **Cause:** the generator (`0x401521C4`, state at `0x4099D688`) is never seeded.
- **Workaround:** a splash-screen mod mixes in a DMA timer; the first draw after the start stays nearly fixed.
- **Found by:** digitakt-ii-splash-screens
- **Status:** open in stock
- **Evidence:** `[hw]` {digitakt-ii-splash-screens-s0102}

## Digitone II

### SB1. eMMC TRIM fails with TRIM ERROR on a busy card
- **Device and OS:** Digitone II, OS 1.11
- **Area:** storage
- **Symptom:** TRIM ERROR at a sector number; after a restart at another one.
- **Trigger:** many TRIMs in a row while the card is busy (seen while a mod erased its own data).
- **Cause:** the busy wait after CMD38 arms the DAT0 edge interrupt before it tests DAT0, leaving a stale semaphore post; the next TRIM on a busy card returns at once and the call after it gets no answer. The driver has no timeout.
- **Workaround:** read `PRSSTAT` `0xfc0cc024` before every TRIM and verify read, call only when idle; retry (TRIM is idempotent); fixed in dn2mk2 v0.40.
- **Test tip:** a mod that erases or rewrites many blocks must be tested on a card that is busy, not only on an idle one.
- **Found by:** dn2mk2 (error seen on a unit; cause read from stock code)
- **Status:** open in stock
- **Evidence:** `[hw]` {dn2mk2-v040}
- **Incident:** I1

### SB2. Song LOAD trusts a stored row count and halts the unit
- **Device and OS:** Digitone II, OS 1.11
- **Area:** project load
- **Symptom:** a project halts the instrument when opened, on stock and modded builds alike.
- **Trigger:** a song whose stored row count is out of range (one project held 21,503 rows, at most 99 are valid).
- **Cause:** song LOAD `0x400dea6a` reads the count as a signed word at stored `+2891` and copies that many 29-byte rows into 37-byte live rows without a check.
- **Workaround:** fixed by the `songguard` mod (dn2_firmware_explore, also in dn2mk2): a damaged song loads empty; confirmed on hardware. Users: repair the project (row count at record `+0x147`).
- **Test tip:** a project that crashes your build may crash stock too: open it on stock before you debug your mod.
- **Found by:** dn2_firmware_explore (seen on a unit, cause read from stock code)
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[hw]` {dn2-oldproject} {dn2-firmware-explore}
- **Incident:** I2

### SB3. The USB upgrade receiver does not check the 2 MiB limit
- **Device and OS:** Digitone II, OS 1.11
- **Area:** OS update
- **Symptom:** an oversized image stalls at the end of the transfer; nothing is written; a power cycle clears it.
- **Trigger:** a container larger than `0x200000` bytes.
- **Cause:** a 2 MiB receive buffer without a size check.
- **Workaround:** keep the container under 2 MiB; check the size in the build.
- **Test tip:** a build that "hangs while updating" may just be too big.
- **Found by:** dn2mk2 (seen on a unit)
- **Status:** open in stock
- **Evidence:** `[hw]` {dn2mk2-firmware-md}
- **Incident:** I3

### SB4. Auto-commit upload loses its "upload complete" event
- **Device and OS:** Digitone II, OS 1.11
- **Area:** OS update over SysEx
- **Symptom:** the unit sits on "OS UPGRADE / Receiving".
- **Trigger:** the first auto-commit upload after boot, sent before the upgrade view is open.
- **Cause:** the OS posts "upload complete" while the view is not open; the event is lost.
- **Workaround:** upload without auto-commit, then send End(1), which checks the bytes and posts the event itself.
- **Test tip:** a flashing script that hangs once and works the second time may be meeting this.
- **Found by:** complex-ping's Digitone II modding skill (seen on a unit, read from stock code)
- **Status:** open in stock
- **Evidence:** `[hw]` {dn2-skill-scripts}
- **Incident:** I4

### SB5. LFO TRIG MODE ONE and HALF do not run one (half) cycle and hold
- **Device and OS:** Digitone II, OS 1.11
- **Area:** modulation
- **Symptom:** with TRIG MODE ONE or HALF the LFO does not run exactly one cycle (half a cycle) from its start phase and then hold the value it reached; two separate stock bugs, on audio and MIDI tracks.
- **Trigger:** set an LFO's TRIG MODE to ONE or HALF and trigger it.
- **Cause:** not described in the source.
- **Workaround:** fixed by the `lfolength` mod (dn2_firmware_explore; supersedes `lfohold`); confirmed on hardware on an audio track (2026-10-09), MIDI tracks in the emulator.
- **Test tip:** do not judge an LFO mod by ONE/HALF behaviour without comparing stock.
- **Found by:** dn2_firmware_explore (seen on a unit)
- **Update 2027-01-02:** OS 1.12 carries the same code (read, not tried on a unit). {dn2-firmware-explore-s0102}
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[hw]` {dn2-firmware-explore} {dn2-firmware-explore-s0102}

### SB20. Each USB controller reset leaks a timer slot (DT2/DN2, static reading)
- **Device and OS:** Digitakt II OS 1.17, Digitone II OS 1.12
- **Area:** USB, timers
- **Symptom:** none reported on a unit. Each run of the stock controller-reset path (`0x40006ada` -> `0x40007104`) takes one of 16 shared timer slots and does not give it back; the reset also spins on USBCMD.RST with no bound.
- **Trigger:** the firmware's PHY viewport watchdog firing, or a mod calling the reset path.
- **Cause:** read in the image by digikit, not cross-checked.
- **Workaround:** do not call the reset path repeatedly from a mod.
- **Test tip:** count free timer slots before and after forced resets on a unit.
- **Found by:** digikit
- **Status:** open, unconfirmed
- **Evidence:** `[doc]` {digikit-f123-bulk}

### SB31. MIDI-track LFOs freeze after a new project until a note trig plays
- **Device and OS:** Digitone II, OS 1.12
- **Area:** LFOs on MIDI tracks
- **Symptom:** after creating a new project, the LFOs on a MIDI track send nothing until a note trig plays on that track (or its trig key is tapped); lock-only trigs do not start them, so a MIDI track used only for LFO modulation stays frozen.
- **Trigger:** NEW project, MIDI track with an LFO in FRE or TRG mode and no note trigs.
- **Cause:** not described; the fix patches the lane update `0x40137770` and the LFO send loop's destination check `0x4012a340`.
- **Workaround:** tap the track's trig key, or place a note trig; fixed by vitel2's MIDI LFO run mod (which also stops the CCs while the transport is stopped).
- **Found by:** vitel2/digitone2-mods (README)
- **Update 2027-01-02:** vitel2's source gives the cause: after a new project, and in projects loaded after it, the MIDI tracks' LFO lanes keep their stopped flags (lane +36 and +38, at `0x44640498` + 120 x track + 40 x lane). Only a note on the track clears them. {digitone2-mods-vitel2-s0102}
- **Status:** open in stock; unconfirmed by us (H53)
- **Evidence:** `[doc]` {dn2-mods-vitel2} {digitone2-mods-vitel2-s0102}

### SB43. MACHINE SEL can put the cursor on the wrong row after a SYN/FLTR page change (Digitone II)
- **Device and OS:** Digitone II, OS 1.12
- **Area:** UI, MACHINE SEL
- **Symptom:** with FM DRUM marked, going from the FLTR page back to SYN highlights WAVETONE instead of FM DRUM.
- **Trigger:** LEFT/RIGHT between the SYN and FLTR pages when the marked machine's type number differs from its row number.
- **Cause:** the page change (`0x4005baa8`, `0x4005bab6`) copies the marked type value (`+0x19c` SYN, `+0x1a0` FLTR) into the cursor's row index (`+0x1a4`); rows are not in type order (FM DRUM is type 2, row 1).
- **Workaround:** none needed on stock; a mod that adds machines should not rely on where the cursor lands after a page change. Whether the cursor can land on a divider is not checked.
- **Found by:** digikit (finding 131)
- **Status:** open; emulator observation and static reading, not yet checked by hand on a unit
- **Evidence:** `[emu]` {digikit-1127}

### SB51. A power cut during the working-state dump can bring back new patterns with old kits (Digitone II)
- **Device and OS:** Digitone II, OS 1.11
- **Area:** power-fail save, power-on restore
- **Symptom:** after power-on the working project can mix new patterns with older kits or sounds; a machine change made just before power-off can be missing.
- **Trigger:** power lost while the power-fail routine is still writing; or power-off right after a machine change.
- **Cause:** the power-fail dump writes the RAM mirror of the working project in ascending 32 KiB chunks, header first, and the kits sit at 88-99 % of the image. A dump cut short is not detected, because the header's sum covers only the header and the trailer left by an earlier full write still passes. A machine change reaches the mirror only through a queued save job, which may not have run.
- **Workaround:** SAVE PROJECT before switching off; the +Drive copy is never touched by this path.
- **Test tip:** when a mod is suspected of losing machine types across power cycles (I284), rule this out first.
- **Found by:** dn2mk2 (static reading, `docs/poweron-restore.md`, 2026-12-03)
- **Status:** not shown on a unit
- **Evidence:** `[doc]` {dn2mk2-1203}

### SB52. The ColdFire's DSP link push waits with no timeout, and one stuck transfer freezes the DSP's input until power-off (Digitone II)
- **Device and OS:** Digitone II, OS 1.12
- **Area:** ColdFire-to-SHARC frame link
- **Symptom:** the SHARC replays the same frame every block: a note-on repeats, and MUTE, STOP and knob changes never arrive; only a power cycle clears it.
- **Trigger:** one DSPI transfer on the link that never ends (seen under a mod test build with a heavy DRUM voice).
- **Cause:** the push routine `0x400cf922` skips while the DSPI end-of-queue flag (SR bit 28) is clear and has no timeout, so it skips for good; stock also holds pushes off for 1,500 frames after power-on (`0x40287c38`).
- **Workaround:** a mod that adds DSP work should count frames on the SHARC side and drop a replayed frame, and re-arm the link after a run of skipped pushes (Wishes: after 16).
- **Test tip:** a sound that will not stop with MUTE or STOP and a CPU meter at 100 % point here before the mod's own DSP code (I294).
- **Found by:** dn2-wishes (`docs/design/machines/drum.md`, 2026-11/12)
- **Status:** symptom seen on a unit under a mod; mechanism in the emulator and code reading; not reproduced on the unmodified OS
- **Evidence:** `[hw]` (symptom) / `[emu]` (mechanism) {dn2-wishes-1204}

### SB54. USB MIDI input leaks SysEx blocks and can wait forever inside the interrupt (Digitone II)
- **Device and OS:** Digitone II, OS 1.12
- **Area:** USB MIDI receive
- **Symptom:** the port stays listed but stops answering; sometimes only a power cycle helps.
- **Trigger:** a SysEx cut short, a lone F7, or two senders interleaving SysEx; after enough leaks all 1,024 blocks (160 bytes each) are used, or 128 messages are waiting.
- **Cause:** the USB MIDI parser `0x4011f3c0` runs in the interrupt bottom half. A cut SysEx never frees its blocks, a lone F7 re-posts the previous message, and when blocks or message slots run out the parser waits inside the interrupt, where nothing can end the wait. The MIDI task also waits on RPC jobs with no timeout `[doc]`.
- **Workaround:** never cut a SysEx short and never let two host applications send to the port at once (rule F7); Wishes patches the parser.
- **Found by:** dn2-wishes (`docs/research/coldfire/usb-stall.md`, after unit stalls on 2026-11-25)
- **Status:** stalls seen on a unit; the mechanism shown in the emulator on stock's own code
- **Evidence:** `[hw]` (stalls) / `[emu]` (mechanism) {dn2-wishes-1204}

### SB71. A second update sent during the flash write corrupts the flash (Digitone II)
- **Device and OS:** Digitone II 1.12
- **Area:** OS update over USB SysEx (start `0x50`, write `0x51`, end `0x52`)
- **Symptom:** in the emulator, a new update started after YES while the first was still being written left 817,688 of 1,984,560 bytes of the flash wrong. Whether a unit then fails to start is inferred.
- **Trigger:** any sender, Elektron Transfer too, that starts another update after YES.
- **Cause:** after YES the OS writes the flash out of the memory the file came into and goes on taking messages; the end message answers and closes the screen while the write continues.
- **Workaround:** send nothing until the unit restarts by itself (about 25 s on a unit).
- **Test tip:** none on a unit; the emulator's answers to ping, version, start and the first and last blocks match a unit's byte for byte.
- **Found by:** naturarum (dn2-cfw, notes/FT01)
- **Status:** open in stock
- **Evidence:** `[emu]` {dn2-cfw-1231}

### SB79. Asking for a pattern dump during play costs a note (Digitone II)
- **Device and OS:** Digitone II, OS 1.11
- **Area:** SysEx dumps
- **Symptom:** one note is missing per request.
- **Trigger:** a pattern dump request while the sequencer plays.
- **Cause:** the unit builds the dump on sequencer time.
- **Workaround:** ask while the unit is stopped.
- **Found by:** syxgrid
- **Status:** open in stock
- **Evidence:** `[hw]` {syxgrid-s0102}

### SB80. One late audio block distorts everything until the next start (Digitone II)
- **Device and OS:** Digitone II, OS 1.11 and 1.12
- **Area:** audio processor
- **Symptom:** all outputs stay distorted with a seam in every block, and load figures double.
- **Trigger:** one DSP block over its time; seen with mods.
- **Cause:** the audio task flips its codec bank flag (DM `0x268a38`) once per run instead of taking it from the DMA.
- **Workaround:** stay within the block time; a restart clears it.
- **Found by:** digitone-2-modding-skill
- **Status:** open in stock
- **Evidence:** `[hw]` {digitone-2-modding-skill-s0102}

## Digitone mk1

### SB6. The stock restart does not wait for the +Drive or drain the panel link
- **Device and OS:** Digitone mk1 / Keys, OS 1.43 and 1.44
- **Area:** restart
- **Symptom:** a restart triggered by code can cut off a +Drive write or a panel message in flight.
- **Trigger:** calling stock's own restart from a mod while the card or the panel link is busy.
- **Cause:** stock's restart does not wait for the +Drive and does not let the panel link drain with interrupts on.
- **Workaround:** elekloader core-dn1 exports `core_restart`, which does both; use it instead of stock's.
- **Test tip:** a mod that restarts the unit should be tested right after a save and while keys are pressed.
- **Found by:** elekloader (read from stock code)
- **Status:** open in stock; worked around by a core
- **Evidence:** `[doc]` {elekloader-core-dn1}

### SB78. A file request without its closing zero freezes the unit (Digitone mk1)
- **Device and OS:** Digitone mk1
- **Area:** SysEx +Drive access
- **Symptom:** the unit froze three times without a reply; only a power cycle helped and unsaved work was lost.
- **Trigger:** the file-open request `0x54` with a path that does not end in a zero byte.
- **Cause:** not stated.
- **Workaround:** end every path with a zero byte.
- **Found by:** dnx
- **Status:** open in stock
- **Evidence:** `[hw]` {dnx-s0102}

## Octatrack

### SB7. EP0 data stages of a multiple of 64 bytes stall or freeze
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** USB
- **Symptom:** the request after a 64/128/192/256-byte reply returns 0 bytes; once the unit froze; 128/192-byte OUT stages never complete.
- **Trigger:** a control transfer whose data stage is a multiple of 64 bytes.
- **Cause:** stock leaves zero-length termination on in the EP0 OUT queue head.
- **Workaround:** size replies a byte short, or clear ZLT when priming.
- **Test tip:** test USB replies of exactly 64 and 128 bytes on purpose.
- **Found by:** Modwerk (measured on a unit)
- **Status:** stock behaviour
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Incident:** I5

### SB8. About one EP0 OUT stage in 50-100 goes unanswered
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** USB
- **Symptom:** host requests time out now and then.
- **Trigger:** many EP0 OUT stages in a row.
- **Cause:** the stage completes inside the ISR after stock's poll, or stops part-way.
- **Workaround:** finish a completed stage from a 60 Hz tick, or stall EP0 after 0.5 s so the host resubmits.
- **Test tip:** count timeouts over a thousand requests, not ten.
- **Found by:** Modwerk (measured on a unit)
- **Status:** stock behaviour
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Incident:** I6

### SB9. A Plays-Free MIDI track stalls after its first step
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** sequencer, MIDI tracks
- **Symptom:** the track stops after its first step on a manual trig.
- **Trigger:** a Plays-Free MIDI track with trig quantize Direct and pattern scale Per Track, triggered manually.
- **Cause:** read from stock code at `0x4009b6f2` (an 18-byte splice fixes it).
- **Workaround:** fixed by octatrack-kyoti-fw's BATCH_BUGFIXES (`MIDI_PLAYS_FREE_FIX`); hardware-confirmed 2026-08-28.
- **Test tip:** a sequencer mod that uses scales Per Track can run into this on stock paths.
- **Found by:** octatrack-kyoti-fw (seen on a unit)
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[hw]` {kyoti-bugfixes}

### SB10. A pattern that holds only parameter locks shows as empty
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** UI
- **Symptom:** the pattern's grid LED stays unlit under [PTN], as for an unused slot.
- **Trigger:** a pattern whose only content is parameter locks (on a MIDI track, or trigless locks on an audio track), with no trig.
- **Cause:** stock's "used" test looks at trigs only.
- **Workaround:** fixed by BATCH_BUGFIXES (`EMPTY_PATTERN_LED_FIX`) under [PTN]; under [BANK] a full scan of 256 patterns' locks on every LED refresh starved the CPU. Since 2026-11-20 (318 B version) [BANK] also lights a bank whose pattern holds a trigless lock with a locked value, by reading only the trigless-lock masks and at most 16 lock rows per pattern; confirmed responsive with [BANK] held on an MKI. Other lock-only content still reads empty under [BANK]. {octatrack-kyoti-fw-1121}
- **Test tip:** do not overwrite a "free" pattern slot in a test project without checking for locks.
- **Also (2026-11-24):** the same "used" test (`0x4009a464`) serves "find next empty pattern", so a lock-only pattern counts as empty and can be overwritten (octabam KITS' PTN + FUNC + RIGHT; the [BANK] caller is `0x4000fd8c`). octabam's BATCH_BUGFIXES content test counts locks, and Modwerk base 0.8 carries the fix at the same site. `[doc]` {octabam-1124} {modwerk-1124}
- **Found by:** octatrack-kyoti-fw
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[doc]` {kyoti-bugfixes}

### SB11. A pattern-triggered Part change carries the old Part's state over
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** sequencer, Parts
- **Symptom:** a track leaving PICKUP for FLEX keeps playing the old Part's pickup loop; the recorder's SRC/RLEN cache goes stale; a pattern switch into a PICKUP track marks the Part edited when nothing changed. Also reported on Elektronauts.
- **Trigger:** a pattern change that changes Part, with a track going from PICKUP to another machine.
- **Cause (read from stock code):** the "select Part" handler `0x400621a6` calls `FUN_400972fc` per track, whose PICKUP-to-other branch does nothing; PICKUP and FLEX share one sample arena, so the stale pointer still looks valid; nothing republishes the recorder cache.
- **Workaround:** fixed by BATCH_BUGFIXES (`PART_CHANGE_CARRYOVER_FIX`): republish the recorder records, set the voice-kill bit, re-seed the slot.
- **Test tip:** a mod that changes Parts (DIRECT JUMP and others) reaches the same stock path and shows the same symptom; compare a stock pattern change.
- **Found by:** octatrack-kyoti-fw
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[doc]` {kyoti-bugfixes}

### SB12. A trigless lock stays lit after its last lock is erased
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** UI, sequencer
- **Symptom:** the step stays lit on the trig row forever, although it is now inert.
- **Trigger:** erase the last remaining lock of a trigless lock (LIVE REC: [NO] + knob), on an audio or a MIDI track.
- **Cause (read from code, 2026-11-20):** the LIVE erase worker (audio `0x40038874`, MIDI twin `0x40038668`) clears the step from the lock bitmap when its row empties, but never the trigless-lock flag at track `+0x10`, which keeps the LED lit. The MIDI clear-trigs path also leaves `+0x10` set where audio clears it. {octatrack-kyoti-fw-1121}
- **Workaround:** fixed by octatrack-kyoti-fw's ERASE_EMPTY_TRIGLESS_LOCKS (a deliberately empty trigless lock placed with FUNC + TRIG is left alone); since 2026-11-20 on MIDI tracks too, confirmed on an MKI (I173).
- **Test tip:** lit steps after a lock edit are not necessarily your mod.
- **Found by:** octatrack-kyoti-fw
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[doc]` {kyoti-bugfixes}

### SB13. LO-FI's AMF ring-mod pitch falls at eleven values instead of rising
- **Device and OS:** Octatrack MKI and MKII, OS 1.40C (LO-FI on FX1 and FX2)
- **Area:** DSP effect
- **Symptom:** turning AMF up lowers the ring-mod pitch at AMF 8, 17, 23, 28, 32, 35, 37, 40, 42, 45 and 48 (worst at 7 to 8, about 63 % lower); monotonic again above 48.
- **Trigger:** LO-FI with AMF in those ranges (also reached by LFOs, scenes and fine values).
- **Cause (read from the DSP code):** the coefficient's extended-precision multiply starts with `mpysu x0,y0,a` (signed x unsigned) on two magnitudes; when the low word's top bit is set the partial product's sign flips. Reported to Elektron, not fixed upstream.
- **Workaround:** `mpyuu` instead (octa-bt-pt's LOFI AMF FIX; also a Modwerk draft module). Saved projects at affected values will sound different with the fix.
- **Test tip:** an effect mod that compares against LO-FI by ear may be comparing against this bug.
- **Found by:** octa-bt-pt (AMF 0-127 x fine 0-127 swept in the DSP emulator with the fix: monotonic)
- **Status:** open in stock; fixed by a mod (not yet run on hardware per the Modwerk draft)
- **Evidence:** `[emu]` {octa-lofi-amf}

### SB14. Probable: SPATIALIZER's ring misaligns when selected mid-play
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** DSP effect
- **Symptom:** a misaligned delay ring when SPATIALIZER is selected while playing with a non-zero held offset; later calls can read across the ring end (wet path only); re-selecting at offset 0 realigns.
- **Trigger:** select SPATIALIZER mid-play.
- **Cause (emulator and model):** the dispatcher splits a frame's FX call at `x:$20c`, and SPATIALIZER's init zeroes its ring write offset between the two calls, misaligning the ring by 32 - 2 x offset.
- **Workaround:** none yet; the source plans a hardware test on stock.
- **Test tip:** odd SPATIALIZER artefacts after switching effects live may be stock.
- **Found by:** octatrack-kyoti-fw (emulator; "probable stock bug")
- **Status:** unconfirmed
- **Evidence:** `[emu]` {kyoti-ot303}

### SB17. The AUDIO EDITOR key opens the sample the track had before
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** UI, audio editor
- **Symptom:** after a track copy/paste or a Part reload, the [AUDIO EDITOR] key shows the old sample's name, waveform and slices.
- **Trigger:** change a track's sample by copy/paste or Part reload, then press [AUDIO EDITOR] without reselecting the track.
- **Cause:** stock reuses the sample the track had when it was last selected.
- **Workaround:** reselect the track first; fixed by OCTAMAX 2f.
- **Test tip:** when a mod changes a track's sample, reselect the track before you judge the editor.
- **Same gap, second path:** with the audio editor open, a pattern change to a pattern on another Part (in the same bank, or a bank pick with BANK AUTO PTN 1) or a Part change leaves the editor on the previous Part's sample while the trigs already play the new one, until it is closed and reopened. Track select publishes the slot to the editor (`0x40083c64`); the pattern-change and Part-change handlers (`0x40062120`, `0x400621a6`) do not. OCTAMAX 2i publishes there too.
- **Found by:** OCTAMAX (seen on a unit; fixes confirmed on an MKII 2026-11-07 (2f) and 2026-11-11 (2i))
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[hw]` {octamax-notes} {octamax-2i}

### SB22. One Part byte outside its stock range drops the whole bank at power-on
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** battery RAM restore, Parts
- **Symptom:** after a restart all eight tracks of the bank read STATIC with no trigs and default FX; the next restart restores the bank with the byte reset to 0.
- **Trigger:** a byte in a Part record outside the range stock's Part check accepts (a mod's packed value of 0x80 or more).
- **Cause:** the boot's battery restore runs stock's Part check and drops the bank when it repairs a byte.
- **Workaround:** store only values stock accepts in stock records (rule A60).
- **Test tip:** after any mod that stores bytes in Parts, save, restart twice and check the bank.
- **Found by:** Modwerk (VECTOR, I95)
- **Status:** stock behaviour
- **Later (2026-11-27):** the fix stock's check makes stays only in the battery copy; a RELOAD of a save that still holds the value brings the empty bank back at every start ([I234](INCIDENTS.md#i234-a-project-came-up-empty-at-every-start-after-a-save-modwerk-octatrack)). {modwerk-1127}
- **Evidence:** `[hw]` (restart with no module) / `[emu]` (stock check called directly) {modwerk-vector}

### SB26. Probable: TRACK COPY / PASTE leaves the LFO designer behind
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** UI, Parts
- **Symptom (expected):** a pasted track whose LFO WAVE is the designer plays the destination track's designer shape, not the copied one; seen only when pasting to another track or into a pattern on another Part.
- **Trigger:** GRID REC copy of a track with a designer LFO, paste onto another track.
- **Cause:** TRACK COPY `0x40029754` copies the record plus six Part blocks into clipboard `+0x91f..+0x9a1`; the designer (`+0x1702+16t`, slope `+0x1782+2t`) is not among them (read from stock code).
- **Workaround:** none yet; KYOTI names a fix (TRACK_PASTE_DESIGNER_FIX, about 60-100 bytes) if it is confirmed.
- **Test tip:** stock test H31 in [HYPOTHESES.md](HYPOTHESES.md).
- **Found by:** octatrack-kyoti-fw ("candidate stock bug", read from the code, not yet seen on a unit)
- **Status:** unconfirmed
- **Evidence:** `[doc]` {kyoti-clyps-scope}

### SB29. WAV files saved by the Octatrack carry a RIFF size 8 bytes too large
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** card, sample save
- **Symptom:** bytes 4-7 of a saved `.wav` hold the whole file size instead of file size minus 8. Most decoders ignore it because they trust the `data` chunk size; strict tools may warn or read past the end.
- **Trigger:** any stock sample save (seen with a recorder buffer saved through the stock routine).
- **Cause:** the header writer stores the file length, not length - 8 (read from the code; measured under the port: 176,444 B file, 176,444 in the field).
- **Workaround:** tools that read Octatrack WAVs should trust the `data` chunk size.
- **Test tip:** H50.
- **Found by:** octabam (docs/firmware/SAMPLE_SAVE.md)
- **Status:** confirmed in emulator, not checked on a unit-saved file
- **Evidence:** `[emu]` {octabam-1118}

### SB30. FX1 SETUP knob F on EQUALIZER changes a hidden Part byte
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** UI, Parts
- **Symptom (expected):** turning knob F on FX1's SETUP page with EQUALIZER loaded changes a Part byte while no screen shows a parameter there.
- **Trigger:** EQUALIZER in FX1, SETUP page, turn F.
- **Cause:** none of the page-2 editors tests an enable bit for the slot.
- **Workaround:** leave knob F alone on that page.
- **Found by:** octabam (docs/firmware/PARAM_PAGES.md, under the port 2026-11-05)
- **Status:** unconfirmed on a unit; audible effect unknown
- **Evidence:** `[emu]` {octabam-1118}

### SB32. A timestretched voice retriggered within about 300 samples stays silent
- **Device and OS:** Octatrack MKI, OS 1.40C
- **Area:** timestretch, slices
- **Symptom:** a voice with TSTR AUTO, NORM or BEAT that is retriggered within its first ~300 samples stalls silent (200 and 250 samples failed, 308 held); slices made by stock's CREATE SLICE GRID show it too.
- **Trigger:** very short slices or fast retriggers with timestretch on.
- **Cause:** timestretch needs about 300 samples of run-up (octabam's reading).
- **Workaround:** keep slices and retrigger gaps above ~300 samples, or turn timestretch off for them; octabam's LAZY CHOP guards against it.
- **Found by:** octabam (LAZY CHOP)
- **Status:** stock behaviour (a limit more than a bug)
- **Evidence:** `[hw]` (one MKI) {octabam-1119}

### SB33. Deleting an arrangement row above a JUMP that targets it turns the JUMP into a HALT
- **Device and OS:** Octatrack MKI, OS 1.40C
- **Area:** arranger
- **Symptom:** FUNC + UP (delete) on row D, with a JUMP on row D+1 that targets D, moves the JUMP into D, where it points at itself and plays as a HALT; no message.
- **Trigger:** delete the row a JUMP below targets.
- **Cause:** the delete routine `0x4009b168` shifts rows without fixing jump targets (matches the image reading).
- **Workaround:** check JUMP targets after deleting rows.
- **Found by:** Modwerk (Arr Rows research; reported to the Modwerk owner)
- **Status:** stock behaviour, reproduced on the developer's MKI with no module
- **Evidence:** `[hw]` {modwerk-ot-1119}

### SB34. Inserting on a HALT row leaves an endless LOOP below it
- **Device and OS:** Octatrack MKI, OS 1.40C
- **Area:** arranger
- **Symptom:** FUNC + DOWN (insert) on a HALT row keeps the HALT and leaves a `LOOP: n/∞` below it.
- **Trigger:** insert on a HALT row.
- **Cause:** not described.
- **Workaround:** check the rows after an insert near a HALT.
- **Found by:** Modwerk (Arr Rows research)
- **Status:** stock behaviour
- **Evidence:** `[hw]` / `[emu]` {modwerk-ot-1119}

### SB37. SAVE TO NEW reports FILE NOT FOUND for a project with no `.strd` files (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** card, projects
- **Symptom:** SAVE TO NEW shows FILE NOT FOUND, yet the new project folder is written.
- **Trigger:** SAVE TO NEW on a project that has never been saved as a state (no `.strd` files).
- **Cause:** not read; stock first saves the open project, then copies only `.work` files to the new folder.
- **Workaround:** none needed; the new folder is complete. octabam's COPY PROJECT adds the sidecar files to SAVE TO NEW.
- **Test tip:** check the new folder on the card before you trust or distrust the message.
- **Found by:** octabam (COPY PROJECT module)
- **Status:** open in stock
- **Evidence:** `[emu]` (stock code run in octabam's emulator) {octabam-1124}

### SB38. Adding a row at END OF ARR. has no 256-row limit and writes past the arrangement (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** arranger, projects
- **Symptom:** a 257th row added at the end is written past the 5,652-byte working arrangement, over the next arrangement's name, row count and first row; the next save writes that into the other arrangement's file.
- **Trigger:** keep adding rows at END OF ARR. past 256. Inserting in the middle stops at 255 with ROW LIMIT REACHED.
- **Cause:** the insert routine `0x4009e4c8` checks the count (`cmpil #255`, message at `0x4009e5c6`) only on the middle-insert path; the append path at `0x4009e50c` has no check.
- **Workaround:** stay below 256 rows; octabam's ARR ROW CAP adds the missing check. A saved 256-row arrangement probably loads as 255 rows `[?]`.
- **Test tip:** keep a backup of the project before you build very long arrangements.
- **Found by:** octabam (ARR ROW CAP)
- **Status:** open in stock
- **Evidence:** `[emu]` (stock fails 3 of the module gate's 7 checks under the emulator port) {octabam-1125}

### SB39. After a LOAD the arranger can stay "running" with nothing playing, and refuses every arrangement (Octatrack)
- **Device and OS:** Octatrack MKI, OS 1.40C
- **Area:** arranger, projects
- **Symptom:** after loading another project, picking an arrangement does nothing.
- **Trigger:** LOAD of another project (LOAD also switches arranger mode off and saves first).
- **Cause:** the arranger run state at `0x800066a0` can stay set with nothing playing, so the select routine `0x400a03a0` refuses every choice; stock's reset `0x4009ae48` clears it.
- **Workaround:** Modwerk's Songbook calls the reset after a load.
- **Test tip:** a mod that switches arrangements after a load should check this state first.
- **Found by:** Modwerk (Songbook research)
- **Status:** open in stock
- **Evidence:** `[hw]` {modwerk-1125}

### SB40. The stock DELAY reads the zero bytes behind its filter values, so they are not free (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** effects
- **Symptom:** none in stock. A mod that puts code or data there changes the DELAY's filter.
- **Trigger:** a DELAY in FX2 with high BASE and WDTH.
- **Cause:** the coefficient table at `0x400d1ce0` has 508 filled entries. The lookup goes up to entry 1023, so it also reads the 2,064 zero bytes `0x400d24d0-0x400d2ce0`; zero there means filter open. Until 2026-12-27 this entry said 16 bytes, which was too few.
- **Workaround:** leave the whole range `0x400d24d0-0x400d2ce0` as it is.
- **Test tip:** none.
- **Found by:** Modwerk (Scale Quantizer upstream notes); the full extent by KYOTI and octabam
- **Status:** open in stock
- **Evidence:** `[doc]` {modwerk-1125} {octabam-delay-1227} {kyoti-caves}

### SB42. A sample path longer than the card allows can lock the sample browser until a power cycle (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** sample browser, card
- **Symptom:** moving the browser cursor near a file whose full path passes 259 characters can leave the footer reading LOADING... for good and the folder line garbled; the browser then refuses to open on any slot, in any project, until a power cycle.
- **Trigger:** a sample whose path from the card root (`/` + set name + `/AUDIO/` + folders + file name) is 260 characters or more.
- **Cause:** the browser builds each path into 260-byte buffers with an unbounded `strcat` and `sprintf`; a longer path runs over the LOADING... flag (`0x460e49f4`) and the current folder (`0x460e4c00`).
- **Workaround:** keep set, folder and file names short enough that every path stays within 259 characters; octabam's BROWSE PATH GUARD bounds the copies so such a file shows ERR.
- **Test tip:** a project's `PATH=` (it starts `../AUDIO/`) can be at most 260 minus the set name's length.
- **Found by:** octabam (BROWSE PATH GUARD, #1258)
- **Status:** open in stock
- **Evidence:** `[emu]` (stock fails 14 of the module gate's 36 checks under the emulator port) {octabam-1126}

### SB44. A retriggered track recorder leaves its old bank reading "recording" (Octatrack)
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** track recorders
- **Symptom:** after a recording is retriggered while it records and then stopped, the bank it left still reads 2 (recording) until that track records again or the unit restarts.
- **Trigger:** TRACK + REC twice on a recording track, then STOP.
- **Cause:** each track has two recorder state rows (`0x80004f1e + 84*(track + 8*bank)`); a retrigger moves the recording to the other bank, and STOP clears only the bank selected by bit t of `0x80004f18`.
- **Workaround:** read only the selected bank's row (rule A102).
- **Found by:** Modwerk ([I233](INCIDENTS.md#i233-a-retriggered-recorder-left-a-stale-state-and-syncs-were-refused-until-a-power-cycle-modwerk-octatrack))
- **Status:** stock behaviour, harmless on stock
- **Evidence:** `[hw]` {modwerk-1127}

### SB46. The power-up check of the current Part fixes only one of its two copies (Octatrack)
- **Device and OS:** Octatrack MKI/MKII, OS 1.40C
- **Area:** power-up restore, Parts
- **Symptom:** none seen; latent. With a damaged Part byte, the CS1 copy is clamped to 3 but the SRAM copy keeps the bad value.
- **Trigger:** a battery-RAM Part byte above 3 at power-up.
- **Cause:** stock keeps the current Part in SRAM `0x80000003` and in CS1 `0x100b14cf`. The restore copies CS1 to SRAM first (`0x4001fb4c`), then the clamp at `0x4000fda8` (called from `0x40025770` at `0x4001fb78`) fixes CS1 only; 94 stock readers use the SRAM copy.
- **Workaround:** a mod that reads the Part from SRAM should clamp it to 0-3 itself.
- **Found by:** Modwerk (read from stock while moving its Part read to SRAM)
- **Status:** open in stock
- **Evidence:** `[doc]` {modwerk-1128}

### SB48. After a Part change while playing, a trigless track plays the old effect with the new Part's settings (Octatrack)
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** Parts, effects
- **Symptom:** after a Part or bank change while playing, a track with no trig in the new pattern keeps its old FX1/FX2 effect, but the new Part's knobs, scenes and crossfader drive it at once: a user heard DARK REV settings come out as bitcrush or pitch-shifted noise until the effect was set to NONE and back. After a stopped bank change, trigless tracks keep the old bank's effects.
- **Trigger:** a Part or bank change with different effects, on a track without a trig in the new pattern.
- **Cause:** stock writes a track's live effect ids (`0x80000ec4`) only at its next trig; the Part's parameter values are applied at once.
- **Workaround:** Modwerk base 0.8.5 writes the new Part's effect ids the tick a playing change is seen, and at PLAY after a stopped one; machines keep stock's rule. On stock, give every track a trig (or a trigless trig) at the start of the new pattern.
- **Found by:** Modwerk (a user report, 2026-11-29; live ids read on the owner's MKII)
- **Status:** open in stock; worked around in Modwerk base 0.8.5
- **Evidence:** `[hw]` (ids never followed on a base without the fix) / `[?]` (the sound as reported) {modwerk-1201}
- **Related:** a similar wrong first hit after a Part switch (same effect types, different values) was heard on factory 1.40C by the KYOTI author, 2026-12-02; cause not established ([I296](INCIDENTS.md#i296-the-first-hit-after-a-part-switch-sounded-like-the-old-part-on-stock-too-a-timing-fix-from-theory-changed-nothing-kyoti-clyps-octatrack-mki)) `[hw]` {kyoti-1205}

### SB56. A USB bus reset leaves mass-storage transfer slot 15 active, and the unit hangs eleven sends later (Octatrack)
- **Device and OS:** Octatrack MKI and MKII, OS 1.40C
- **Area:** USB DISK MODE
- **Symptom:** UI, keys and DIN clock freeze while FLEX tracks keep playing; a replug does not help, a power cycle does.
- **Trigger:** a host bus reset or SET_CONFIGURATION while a mass-storage reply is primed, typically a Mac waking from sleep or a reconnect.
- **Cause:** read in stock code: the reset (`0x4001d6b8`) and SET_CONFIGURATION (`0x4001d936`) clear the 12 send slots (4-15, descriptors at `0x4ec95000 + 32*i`, the uncached alias of `0x46c95000`) in a loop bounded at 15 (`0x4001d70a`, `0x4001d960`), so slot 15 stays active; the senders wait on it with no bound inside the level-4 interrupt.
- **Workaround:** octabam's USB RESET FIX raises both loop bounds; Modwerk base 0.8.3 clears every send slot in its bus-reset hook. On stock, eject the disk before the host sleeps.
- **Found by:** Modwerk (freeze record, 2026-11-26) and octabam (a Mac wake report, emulator gate and unit test, 2026-12)
- **Status:** open in stock; fixed in octabam main and Modwerk base 0.8.3. Formerly H68. The two projects name different reply senders and reset sites (Modwerk: `0x4001cc2c` and a hook at `0x4001e91c`; octabam: `0x4001cea4`, `0x4001cf4c`, `0x4001d030` and the routine at `0x4001d6b8`); both fixes cover the same slot.
- **Evidence:** `[hw]` {octabam-1205} {modwerk-1128}
- **Incidents:** [I241](INCIDENTS.md#i241-a-stale-usb-disk-reply-froze-the-ui-and-usb-until-a-power-cycle-modwerk-octatrack-mkii), [I295](INCIDENTS.md#i295-a-mac-waking-from-sleep-hung-the-octatrack-stocks-usb-bus-reset-leaves-mass-storage-slot-15-active-octabam-usb-reset-fix)

### SB57. A Part switch can publish its audio change before the new Part is set, so a pattern's audio trigs play the old Part (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** Part switch at a pattern change
- **Symptom:** after a pattern change that selects another Part, the sequencer prepares audio trigs but no voice starts for a whole pattern, or a track plays the previous sample or misses its start.
- **Trigger:** the frame handler runs while the switch is still computing its per-track mask.
- **Cause:** per octabam, the frame handler can consume and clear the audio change flags at `0x46c7fa80` before the bank and Part bytes are both set, so the engine applies the previous Part and rejects trigs for the new one.
- **Workaround:** octabam's PART SWITCH FIX (v0.7.2) publishes the mask in one write after the bank and Part.
- **Found by:** octabam (gate `verify_part_switch_fix`, which models an interrupt after the track loop and requires stock to show the stale Part, 2026-12-19)
- **Status:** open in stock; fixed in octabam v0.7.2. May explain the old-Part first hit seen on stock in [I296](INCIDENTS.md#i296-the-first-hit-after-a-part-switch-sounded-like-the-old-part-on-stock-too-a-timing-fix-from-theory-changed-nothing-kyoti-clyps-octatrack-mki) (not confirmed).
- **Evidence:** `[emu]` {octabam-1220}

### SB58. Closing the tap-tempo window with FUNC still held stops every screen timer until a power cycle (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** UI timers (pop-ups, setup pages, meters)
- **Symptom:** after tapping the tempo and keeping FUNC held for about 2.5 s after the last tap, pop-ups and setup pages stop redrawing (a CTRL SETUP page stays as it was while its knobs still change values) until a power cycle.
- **Trigger:** the tap-tempo timeout fires while FUNC is held.
- **Cause:** per octabam: the screen's 32 software timers are a list ordered by due time. Stock's tick (`0x40031970`) runs the head slot's callback and then reads that slot's next pointer as the new head; tap tempo's timeout (`0x4004b500`) cancels its own timer inside its callback, which clears that pointer and empties the list. Releasing FUNC later also keeps a stale slot number, so the next tap cancels whichever timer took that slot.
- **Workaround:** octabam's TIMER FIX takes the due slot out of the list before its callback and re-links it after; avoid holding FUNC past the tap window on stock.
- **Found by:** octabam (modules/timer-fix, gate `verify_timer_fix`, 2026-12-21)
- **Status:** open in stock; fixed in octabam main
- **Evidence:** `[doc]` {octabam-1222}

### SB59. A busy Octatrack pauses playback while an external MIDI clock is still arriving (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** external MIDI clock, transport
- **Symptom:** following an external clock, a very busy unit (for example a heavy project recording over USB) pauses playback although the clock never stopped.
- **Trigger:** the MIDI and system tasks run late, so the system task handles several 60 Hz ticks in one burst.
- **Cause:** per octabam: the MIDI task sets a count at `0x46104cac` to 7 for each clock byte; the system task takes one off per tick message (`0x40056caa`) and pauses at 0. Seven queued ticks in a burst use up the count while clock bytes still wait for the MIDI task.
- **Workaround:** octabam's CLOCK FIX lets the count reach 0 only when no clock byte has arrived for 92 ms, timed from the stamp the DIN and USB MIDI interrupts write per clock byte (`0x46c8345a`, DMA timer 0); a real stop still pauses at the same point.
- **Found by:** octabam (modules/clock-fix, gate `verify_clock_fix`, 2026-12-22)
- **Status:** open in stock; fixed in octabam main
- **Evidence:** `[doc]` {octabam-1223}

### SB62. A recording still running into R1-R8 reads back as empty while another track is selected (Octatrack)
- **Device and OS:** Octatrack MKII, OS 1.40C
- **Area:** recorder buffers
- **Symptom:** while a first-pass recording into RECORDING1 to RECORDING8 runs, the Audio Editor, SAVE THIS RECORDING and other tracks that play the buffer (GRANULAR, for example) see 0 frames, until the recording track is selected again.
- **Trigger:** reading an active recorder buffer with UI_TRACK set to another track.
- **Cause:** per octabam: the read routine at `0x40005f54` loads its recorder argument into `%a1` at `0x40005f5c` but indexes the recorder state at `0x80004f18` and `0x80004f1c` by UI_TRACK (`0x100b14cc`) at `0x40005f66`, so another track's empty state answers and the silent dummy page `0x40a955e0` is returned.
- **Workaround:** octabam's REC CROSS-TRACK FIX, a 6-byte in-place change that indexes by the recorder number (`rec & 7`); or select the recording track before reading its buffer.
- **Found by:** octabam (changelog.d/rec-crosstrack-fix.md, 2026-12-27)
- **Status:** open in stock; fixed in octabam's main branch (no unit run stated)
- **Evidence:** `[doc]` {octabam-1228}

### SB82. A large burst of MIDI output hangs the unit (Octatrack)
- **Device and OS:** Octatrack, OS 1.40C
- **Area:** MIDI output
- **Symptom:** the unit hangs; a controller that got hundreds of messages a second locked up.
- **Trigger:** more than the 4 KB ring holds, sent at once by a mod through stock's sender.
- **Cause:** the sender waits for room with interrupts masked, and only an interrupt empties the ring.
- **Workaround:** send in small portions; elekloader's core has a paced send.
- **Found by:** elekloader
- **Status:** open in stock
- **Evidence:** `[doc]` {elekloader-s0102}

## Analog Rytm

### SB18. Edits to hidden FX words overwrite the delay's saved TIME (latent)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** kit storage, FX
- **Symptom:** after an edit of live FX words 38-41 and a power cycle, the delay TIME comes back wrong (2 instead of 23 in the test).
- **Trigger:** a parameter setter writes FX words 38-41. The stock UI never edits them, so only mods reach this.
- **Cause:** the FX edit save maps words 38-41 to stored slot 0, which holds the delay's TIME.
- **Workaround:** keep mod values for those words in your own storage (Modwerk's base redirects them to its kit storage).
- **Test tip:** after any mod that touches FX words, save, power-cycle and check the delay TIME.
- **Found by:** Modwerk (rytm-emu, from the code)
- **Status:** stock behaviour
- **Evidence:** `[emu]` {modwerk-rytm-machines}
- **Second path (2026-12-01):** scene and performance locks on words 38-41 are stored the same wrong way. The kit lock lists name a word by a stored slot through a map that knows only words 0-37 and gives 0 for 38-41, in both directions (edit and save `0x4000801a`, `0x400080dc`; load and SysEx kit `0x40007fb4`, `0x4000807a`), so such a lock comes back as a lock on the delay's TIME. Modwerk's Rytm bases now supply a map that covers 38-41 in every variant. The power-cycle path has not been run. `[doc]` {modwerk-1203}

### SB19. A non-sample file on the +Drive hangs LOAD TO PROJECT and later stalls the OS upgrade
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** +Drive, SAMPLES browser, OS upgrade
- **Symptom:** loading a file that is not a sample (a raw `.elemod` in this case) into the project hangs the unit; a project that holds such a file then stalls the next OS upgrade at PREPARING until CREATE NEW.
- **Trigger:** any file on the +Drive's sample filesystem is listed by SAMPLES, in every folder; LOAD TO PROJECT reads its first 16 bytes as the sample header without a check.
- **Cause:** per elekloader, LOAD TO PROJECT trusts the 16-byte header at the start of the file.
- **Workaround:** a tool that stores other files on the +Drive starts each with 16 zero bytes, which stock loads as an empty sample (elekloader's Drive Loader does this).
- **Test tip:** keep test files off the +Drive, or give them the zero header; if an OS upgrade stalls at PREPARING after +Drive experiments, try CREATE NEW before blaming the image.
- **Found by:** elekloader (Drive Loader development)
- **Status:** stock behaviour
- **Evidence:** `[doc]` {elekloader-drive}

### SB21. The Rytm MKI's in-OS upgrade decodes into a 2 MiB buffer without a bound check
- **Device and OS:** Analog Rytm MKI, OS 1.74
- **Area:** OS update
- **Symptom:** not seen; an image that decodes past 2 MiB would overrun the buffer.
- **Trigger:** an update image larger than the fixed decode buffer.
- **Cause:** a fixed buffer with no size check (elekloader's profile, static reading). Modwerk's MKI research names the buffer `0x40366570` (2 MiB; a second reading of the 1.74 image agrees and finds no size check, 2026-11-09 {iced-cream-faults-1228}; H36) and notes that the startup menu's MIDI DIN recovery survives an overrun. {modwerk-1117}
- **Workaround:** keep an image at or below `0x1F0000` bytes (elekloader's limit).
- **Test tip:** check the size in the build, as for SB3 on the Digitone II.
- **Found by:** elekloader
- **Status:** open in stock
- **Evidence:** `[doc]` {elekloader-ar1}

### SB25. FX-track lock indexes 38-41 read past their table and share rows with 18-21
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** parameter locks on the FX track
- **Symptom:** the FX track's sound-index-to-row-type table has 38 entries (`0x401c5b4c`), but indexes 38..41 are looked up anyway; they read on into the next table (`0x401c5be4[0..3]`) and get row types 9..12, the same rows as indexes 18..21.
- **Trigger:** a lock on one of the FX track's parameters 38-41.
- **Cause:** the selector (`0x400075c8`/`0x40007602`) picks the table by "track == 12" alone and does not check the index against the FX table's length.
- **Workaround:** a mod that writes FX-track locks should treat 38-41 and 18-21 as one row each.
- **Found by:** trig-seedr (firmware notes for OS 1.74)
- **Status:** open; seen in the emulator only.
- **Evidence:** `[emu]` {trig-seedr-1116}

### SB27. The UI queue overwrites unread messages when more than 1024 wait
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** UI task, message queue
- **Symptom:** under heavy load the panel lags and key, pad pressure and other UI messages are lost.
- **Trigger:** more than 1024 messages waiting in the UI queue (seen with 13 mods and BD ANALOG voices playing, plus pad pressure at 200-290 messages a second during a held pad).
- **Cause:** the queue is a ring of 1024 pointers; its send updates the write index and count with interrupts masked but never checks for a full ring (read in the OS 1.74 disassembly).
- **Workaround:** keep audio-block load low enough that the UI task keeps up; a mod that posts to the queue keeps its own bounded pool and counts only its own waiting events.
- **Test tip:** read the queue's read index and count (Modwerk's test counters) while holding a pad with RTRG under load.
- **Found by:** Modwerk (Live Rec Retrig Fix 0.2.2 testing; overflow counted on a unit, I131)
- **Status:** stock behaviour
- **Evidence:** `[hw]` (overflow counted on a unit) / `[doc]` (no full check, from the disassembly) {modwerk-rytm-1116}

### SB28. Data transfer progress wraps for files over 4,294,967 bytes
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** Data router (USB transfers of files, as Transfer uses)
- **Symptom:** the per-mille progress of a read goes wrong past 4,294,967 bytes.
- **Trigger:** a read of a file larger than 4,294,967 bytes.
- **Cause:** the progress (`0x4008c9d6..0x4008c9e8`) wraps there; 4,294,967 is 2^32 / 1,000, so a 32-bit multiply by 1,000 is the likely cause `[?]` (the source gives only the range and the limit).
- **Workaround:** a client counts the bytes it gets; elekloader's tools do.
- **Test tip:** download a sample over 4.3 MB with Transfer and watch the progress bar.
- **Found by:** elekloader (drive-loader-ar2 STAGE.md)
- **Status:** open
- **Evidence:** `[doc]` {elekloader-drive-1118}

### SB36. Pad pressure goes to the wrong note in CHROMATIC mode and is dropped during RTRG rolls (Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** pads, aftertouch, MIDI out
- **Symptom:** in CHROMATIC mode a held pad's poly pressure goes out 24 semitones above the note it played (note on 36, pressure for 60, note off 36), so a synth that follows the note sees no aftertouch. During a retrig roll held with RTRG and VEL.CUR set, the RETRIG menu takes the pressure and throws it away: no AFTERTOUCH movement and no MIDI poly pressure (ALWAYS ON pads with VEL.CUR set keep it).
- **Trigger:** hold a pad in CHROMATIC mode and press it harder; or hold RTRG with VEL.CUR set and squeeze a pad.
- **Cause:** not read; the module README describes the behaviour only.
- **Workaround:** Modwerk's Pad Pressure Fix module (0.2.0-experimental) sends pressure on the played note and routes roll pressure to aftertouch and MIDI out; its fixes are moving into the Modwerk Rytm base.
- **Test tip:** watch MIDI out for the poly pressure note number while you hold a CHROMATIC pad.
- **Found by:** Modwerk (Pad Pressure Fix module)
- **Status:** open in stock
- **Evidence:** `[doc]` (module README; the module's fix is reported on its author's unit) {modwerk-1123}

### SB45. A pattern save silently drops p-locks past 71 lock rows (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** sequencer, p-locks, project save
- **Symptom:** a lock that makes a pattern need more than 71 lock rows plays, but is gone after the next save and load, with no warning.
- **Trigger:** fill a pattern's lock rows (a lock index with fine resolution costs two rows), add one more lock, save the project, load it again.
- **Cause:** the full pattern rebuild (`0x40009216`, used by SAVE PROJECT) writes at most 71 lock rows (check at `0x400092a2`); it walks lock index 0-41 outer and track 0-12 inner and skips a two-row index whole when it would pass 71, so the send-FX words 38-41 are dropped first.
- **Workaround:** a mod that adds locks should count rows the way the save does and refuse with stock's LOCK MEM FULL! message (Rytm firmware 0.5.2 does this through `0x400acbd2`). UNDO and RELOAD TRACK can still push a pattern past 71 rows.
- **Found by:** Sidecar | Expander (design notes 0025 and 0029)
- **Status:** open in stock; trig-seedr saw a lock past 71 rows survive SAVE PATTERN and RELOAD (O52)
- **Evidence:** `[emu]` {sidecar-mods-1128}

### SB49. In performance and scene edit, LEFT and RIGHT move the cursor without a redraw (Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** UI, performance and scene edit
- **Symptom:** LEFT and RIGHT move the cursor in performance edit and scene edit, but the new position shows only at the next redraw, up to about 1 s later.
- **Trigger:** open performance or scene edit and press LEFT or RIGHT.
- **Cause:** the two key handlers (`0x400cf676`, `0x400d1378`) return without asking for a redraw; the GLOBAL menu's handler asks for one (`0x40077b9c`).
- **Workaround:** every Modwerk Rytm base requests the redraw after these handlers (sites `0x400cf78e`, `0x400d1484`). On stock, turn a knob or wait.
- **Found by:** Modwerk (2026-11-28; the stock lag seen on the author's unit)
- **Status:** open in stock; worked around in Modwerk's Rytm bases
- **Evidence:** `[hw]` {modwerk-1202}

### SB50. A USB request appended after a port reset writes through a null tail (Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.73 addresses (the source maps them to 1.74)
- **Area:** USB device stack
- **Symptom:** none visible on stock in the source; the emulator's strict mode faults (`pc 0x40005ab6`), and on hardware the write lands in low memory.
- **Trigger:** a host brown-out or re-plug while a transfer loop is walking the request list; whether it hits depends on timing and code layout.
- **Cause:** the port reset (`0x40005c3c`) zeroes the list's head (`0x402d7394`) and tail (`0x402d7390`); a loop that was already walking then appends through the zero tail and writes to `52(0)`.
- **Workaround:** Sidecar 0.5.3 detours the append at `0x40005aaa` and starts a new list when the tail is 0.
- **Test tip:** a crash after unplugging and replugging USB under load may be this, not your mod.
- **Found by:** sidecar-mods (emulator strict mode, then the code; 2026-12-02)
- **Status:** open in stock; worked around in Sidecar 0.5.3
- **Evidence:** `[emu]` {sidecar-mods-1203}

### SB60. DIN MIDI OUT can lose messages or freeze the screen and keys when clock or transport bytes are sent (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.73 and 1.74 (same code and addresses)
- **Area:** DIN MIDI OUT
- **Symptom:** MIDI messages on the DIN socket are lost; rarely, at a double STOP, the screen and keys freeze while audio goes on.
- **Trigger:** OUTPUT TO on MIDI or MIDI + USB with CLOCK SEND or TRANSPORT SEND on, so real-time bytes (F8, FA, FB, FC) go out between DMA transfers of messages.
- **Cause:** per sidecar-mods: messages leave a 4096-byte ring at `0x4b809000` by eDMA channel 37; real-time bytes go via the UART9 interrupt (`0x4000175e`). When they are out, the interrupt trusts the channel's DONE bit (`0x400017fa`): if the DMA interrupt (`0x400018da`, same level, served later) has not booked the transfer yet, the books run ahead of the wire and a writer waits in a loop with no time-out (`0x40001dfa..0x40001e34`), which is the UI task at STOP STOP; if DONE is left from the previous transfer, the waiting transfer is dropped. State words at `0x413da65c..0x413da67c`.
- **Workaround:** sidecar-mods 0032-din-tx tells the cases apart by the channel's source address (TCD 37 SADDR `0xfc0454a0`); or keep clock and transport off DIN.
- **Found by:** sidecar-mods (mods/0032-din-tx, 2026-12-23)
- **Update 2027-01-02:** one unit froze at a STOP with these settings; that this fault was the reason is inferred. With the fix, about 27 double STOPs on that unit brought no freeze, which the project calls no proof. {sidecar-expander-s0102}
- **Status:** open in stock; fixed in the Sidecar Rytm firmware 0.6.0 (emulator only)
- **Evidence:** `[doc]` / `[emu]` {sidecar-mods-1225} {sidecar-expander-s0102}

### SB63. Pressing NO while DELETING... shows can crash the unit when the project delete finishes (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** MANAGE PROJECTS, project delete
- **Symptom:** the unit stops with an exception screen once the delete is done. The delete itself had succeeded.
- **Trigger:** confirm a project delete, then press NO more than once while DELETING... is still on the screen.
- **Cause (read from the code):** NO closes the popup although the delete is still running in the background, and further presses close the project list. When the delete finishes, stock reports back to the list that is no longer there.
- **Workaround:** press nothing until the popup has gone and the project list is back. elekloader's core-ar2 holds the keys during such a popup from 0.32 on {elekloader-delete-1228}.
- **Test tip:** a scripted test should wait for the project list on the screen, not for a fixed time; slower storage makes a fixed wait too short.
- **Found by:** Iced-Cream (exception seen on a unit running a modified build, 2026-12-14; cause traced to stock code)
- **Status:** open in stock by code reading; **not reproduced on the unmodified OS**. With the core-ar2 guard the popup stayed up through repeated NO presses on a unit (not independently checked)
- **Evidence:** `[doc]` {iced-cream-faults-1228}

### SB72. The top bar shows a tempo such as 132.0 as 131.10 (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.73
- **Area:** display
- **Symptom:** the top bar shows BPM:131.10 while the TEMPO pop-up reads 132.0.
- **Trigger:** tempos whose tenths round up to 10.
- **Cause:** the tenths are rounded to 10 and not carried (tempo word `0x40287c9c` in 1/120 BPM, drawing code from `0x400c8490`).
- **Workaround:** read the tempo in the pop-up.
- **Found by:** MrScruff (rytm-mods-src)
- **Status:** open in stock
- **Evidence:** `[hw]` {rytm-mods-src-s0102}

### SB73. MIDI clock out runs 0.2 % fast (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.73
- **Area:** MIDI clock
- **Symptom:** at 132.0 the clock out measured 132.26 BPM over 529 ticks, with ticks in bursts.
- **Trigger:** clock send.
- **Cause:** open.
- **Workaround:** none known.
- **Found by:** MrScruff (rytm-mods-src)
- **Status:** open in stock
- **Evidence:** `[hw]` {rytm-mods-src-s0102}

### SB74. SAVE PROJECT AS offers a name with the tail of the old one (Analog Rytm MKII)
- **Device and OS:** Analog Rytm MKII, OS 1.74
- **Area:** project names
- **Symptom:** SAVE PROJECT AS offers a mixed name such as PRESETSJECT.
- **Trigger:** load a project whose name is shorter than NEW PROJECT.
- **Cause:** the load at `0x4000cda2` copies the name without clearing the 16-byte field first, as the other callers do.
- **Workaround:** type the name anew.
- **Found by:** sn1c (rytm-track-swing)
- **Status:** open in stock
- **Evidence:** `[emu]` {rytm-track-swing-s0102}

## Model:Cycles

### SB15. A random exception while browsing (filesystem block cache)
- **Device and OS:** Model:Cycles, OS 1.13
- **Area:** storage, UI
- **Symptom:** a random exception while browsing.
- **Trigger:** browsing (the source gives no exact steps).
- **Cause:** the filesystem block cache, per Model-TG.
- **Workaround:** fixed by Model-TG ("a long-standing stock bug"), and in builds that include it (Modded-Cycles lists it).
- **Test tip:** an exception while browsing on a modded build is not necessarily the mod.
- **Found by:** Model-TG
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[doc]` {model-tg-internals}

### SB41. A pad sample assigned to a lock from the +Drive takes a second LOCKS slot (Model:Samples)
- **Device and OS:** Model:Samples, OS 1.13
- **Area:** samples, sample locks
- **Symptom:** the sample is loaded into the LOCKS folder again and uses one of its 20 slots, though it is already on a pad.
- **Trigger:** assign a sample that is already on a pad to a sample lock by picking it from the +Drive (picking it from the LOCKS folder does not duplicate it).
- **Cause:** not read.
- **Workaround:** pick the sample from the LOCKS folder; Yan Hugman's LOCKS duplicate fix mod prevents the duplicate.
- **Test tip:** count the LOCKS slots before and after the assignment.
- **Found by:** ms-mods-yanhugman (LOCKS duplicate fix)
- **Status:** open in stock; fixed by a mod
- **Evidence:** `[doc]` {ms-mods-1125}

## Monomachine

### SB16. Eleven sequencer and UI bugs fixed by ems-monomachine-firmware
- **Device and OS:** Monomachine, OS 1.32B
- **Area:** sequencer, UI, POLY mode
- **Symptom:** as listed in the project's changelog: clearing a track in EDIT KIT sets GND>SIN's TUNE to -64 instead of 0; leaving the snapshot manager through the KIT shortcut can make later COPY/PASTE/CLEAR act on snapshots; switching POLY mode on or off during playback can mute tracks when MULTI ENV > SUS is 0; MULTI ENV changes do not persist while POLY mode is active; notes in POLY mode get stuck after various actions (changing track, pattern); CLEAR > UNDO SONG ROW does not work; CLEAR SONG ROW does not clear per-track transpose data; PASTE > UNDO TRANSPOSE does not work; muting a track that another track triggers and unmuting it later leaves the trigs that fell into the muted time muted; muting such a track does not mute its active ARP sequence; the playhead is not shown for the first step triggered by SPP.
- **Trigger:** see each item.
- **Cause:** not described in the source.
- **Workaround:** fixed in ems-monomachine-firmware (beta).
- **Test tip:** POLY-mode and mute behaviour on a modded Monomachine should be compared with stock 1.32B.
- **Found by:** ems-monomachine-firmware
- **Status:** open in stock; fixed by a custom firmware
- **Evidence:** `[doc]` {ems-fw}

### SB85. A status request during a waveform dump hangs the machine (Monomachine)
- **Device and OS:** Monomachine, OS 1.32B
- **Area:** SysEx
- **Symptom:** in the emulator the machine hung for good, with interrupts off. Not tried on a unit.
- **Trigger:** a status request (0x70) while a DigiPRO waveform dump (0x5D) is being sent.
- **Cause:** not stated.
- **Workaround:** send nothing until the dump is in.
- **Found by:** mdmm
- **Status:** open in stock
- **Evidence:** `[emu]` {mdmm-s0102}

## Analog Four

### SB23. The MKII can hang on its own restart after writing a new OS
- **Device and OS:** Analog Four MKII, OS 1.56 (the running OS does the update)
- **Area:** OS update, restart
- **Symptom:** the unit sits on SUCCESS! REBOOTING, stays on USB, and every MIDI call to it blocks until it leaves USB.
- **Trigger:** a flash that stock 1.56 runs; seen twice in about 30 flashes.
- **Cause:** the restart masks every interrupt and then waits for a serial queue that only those interrupts drain (elkflash's reading). elekloader's reading: 1.56 masks interrupts at `0x4007db24` and then waits in `0x40002766` while bytes are pending behind the panel link's DMA (`0x4133cfc0`) or in the UART queue (`0x4133cfd0`), which only those interrupts drain; core-a4mk2 (0.4+) masks only once nothing is pending, not yet checked on the A4. {elekloader-core-a4}
- **Workaround:** power-cycle by hand; the new OS is already written. Do not reflash, and do not take a screenshot over MIDI.
- **Test tip:** watch the USB node: units leave USB 16-32 s after the commit; one still there after 45 s has stalled.
- **Found by:** elkflash
- **Also (2026-11-22):** the Analog Rytm MKII on OS 1.74 shows the same race in analog-emu: without elekloader core-ar2's restart routine 5 of 15 upgrades hung, with it 0 of 15, and 0 of 30 with the panel link paced as on a unit, so on a unit it is likely rare. `[emu]` {elekloader-1122}
- **Status:** open
- **Evidence:** `[hw]` {elkflash-stall} (I103)

### SB24. Live recording records nothing after a sample arrives by SDS
- **Device and OS:** Machinedrum, OS 1.63
- **Area:** sample receive, live recording
- **Symptom:** after any sample is received over SDS, live recording records no TRIG key and no knob lock until the machine restarts.
- **Trigger:** one SDS sample transfer, then live recording.
- **Cause:** the RECEIVING SAMPLE screen takes the main screen's objects out of a linked list and puts them back without restoring the list head (head cell at RAM `0x28092c`; unlink `0x213450`, append `0x2134ac`), found by bisecting RAM in the emulator.
- **Workaround:** restart the machine after sending samples, before live recording.
- **Found by:** mdmm (B-133)
- **Status:** open; seen on the unmodified OS in the emulator, a real unit "very likely" the same but not tried.
- **Evidence:** `[emu]` {mdmm-091}

### SB75. INIT NEW brings an old project's data back (Analog Four MKII)
- **Device and OS:** Analog Four MKII
- **Area:** projects
- **Symptom:** the new project holds the kit, sounds and patterns of a project that was once in the slot; only name and tempo are new.
- **Trigger:** INIT NEW on a slot that ever held a project, however it was cleared.
- **Cause:** not stated.
- **Workaround:** use CREATE NEW, which starts empty.
- **Found by:** elkbench
- **Status:** open in stock
- **Evidence:** `[doc]` {elkbench-s0102}

## Syntakt

### SB35. A Data API card write takes its length from the host and is bounded only by the card's end
- **Device and OS:** Syntakt, OS 1.42 (the same eMMC write and erase code is in Digitakt II 1.17 and Digitone II 1.11/1.12; whether their Data API sizes a write the same way is not read)
- **Area:** storage, MidiRpc Data API
- **Symptom:** none with Elektron Transfer, which sends the slot size. A host that declares a larger size writes upward from the slot through the next slots, the project pool, the COKi state copies (`0x7a000`) and the working project (`0x7e000`) up to the card's end.
- **Trigger:** a Data API write (samples, projects, sounds) whose import header declares more bytes than the slot holds (the u32 at +`0x19`, copied without a compare in `0x4010b4de`).
- **Cause:** the start comes from the path, the size from the host; the block write `0x4010f7f8` checks only the card capacity, and the block erase `0x4010f52a` checks nothing (a count of 0 makes the end sector `sector - 1`).
- **Workaround:** a host client must bound the size to the slot; digikit's card guard hooks both entries and refuses a request outside the stock area `[0, 0x180000)` (emulator-tested).
- **Test tip:** back up the +Drive card before you test any tool that writes samples or sounds into the stock slots.
- **Found by:** digikit (read from the code; not reproduced on a unit)
- **Status:** open in stock
- **Evidence:** `[doc]` {digikit-1121}

### SB47. A project LOAD can report failure while the new project is already live (Syntakt)
- **Device and OS:** Syntakt, OS 1.42
- **Area:** project load and save
- **Symptom:** LOAD of an existing slot returns failure, but the requested project plays; the active slot 128 on the card still holds the old project, and the selected-slot index can still name the old slot.
- **Trigger:** the media write of active slot 128 fails after activation (injected in an emulator fixture: activation returned success, then the write was rejected).
- **Cause:** the wrapper `0x4001D6FE` activates the project (`0x4001D430`, an import in place into the live project) before it saves slot 128 (`0x4001A6E6`); a failed save takes the false-return branch with no rollback.
- **Workaround:** a mod or tool must not read a LOAD failure as "nothing changed": read the live project's identity separately from the slot index and the stored file.
- **Found by:** Modwerk (Syntakt native project lifecycle record, 2026-11-28)
- **Status:** emulator only, with an injected all-or-nothing media failure; not hardware-tested; torn writes and power loss not covered
- **Evidence:** `[emu]` {modwerk-1130}

### SB53. MUTE stops sequencer trigs but not live notes (Syntakt)
- **Device and OS:** Syntakt, OS 1.42
- **Area:** mutes, live play
- **Symptom:** a muted track still sounds when notes arrive from MIDI in or the keys in KEYBOARD mode.
- **Trigger:** mute a track and play it live.
- **Cause:** stock's live-note filter (around `0x400a421a`) reads the track mute, solo and pattern mute words but lets live notes through; it may be by design.
- **Workaround:** synfact's livemute-st (SETTINGS > LIVE MUTE) drops live note-ons on muted tracks and lets note-offs pass.
- **Found by:** synfact (livemute-st README, 2026-12)
- **Status:** seen on a unit; behaviour, not stated as a bug by Elektron
- **Evidence:** `[hw]` {synfact-1204}

### SB55. With AENR on, a smooth steady sound clicks on every trig (Syntakt)
- **Device and OS:** Syntakt, OS 1.42
- **Area:** AMP envelope
- **Symptom:** a click on every trig of a steady sound (heard with SY BITS, SP WAVETBL, SP ONE SHOT, FM DTONE and SP GRAIN alike).
- **Trigger:** AMP envelope reset (AENR) on, the default.
- **Cause:** read in stock: the AMP's release loop (`0x400015c2..0x400015e0`) reads the buffer once, so over the trig block it holds the block's first sample and ramps it to 0 before the attack.
- **Workaround:** turn AENR off for steady sounds; a machine must not write the AENR row word to 0 to hide it.
- **Found by:** synfact (grain-st work, docs/MACHINE-REFERENCE.md, 2026-12)
- **Status:** recorded on the owner's unit with stock and mod machines
- **Evidence:** `[hw]` {synfact-1204}

### SB66. A channel pressure message right after a pitch bend message is sometimes lost (Syntakt)
- **Device and OS:** Syntakt, OS 1.42; no other device or version checked
- **Area:** MIDI input
- **Symptom:** the pressure value does not arrive.
- **Trigger:** send pitch bend and channel pressure directly one after the other: 3 of 24, 2 of 24 and 4 of 40 tries failed.
- **Cause:** not found. Whether a unit does it is not known.
- **Workaround:** none stated.
- **Test tip:** count lost messages on stock before you blame a MIDI mod.
- **Found by:** 70b185 (private notes, reported 2026-12-30; stock OS in digikit's emulator)
- **Status:** open in stock; emulator only, not checked on a unit (not independently checked)
- **Evidence:** `[emu]` {own-findings-1230}

## Digitakt mk1

### SB76. A note-off and a note-on in the same tick leave a voice droning (Digitakt mk1)
- **Device and OS:** Digitakt mk1, seen with OS 1.52A; the project carries the same fix for 1.54
- **Area:** audio voices
- **Symptom:** a voice plays on for good while the unit counts it as free; CC 120 stops it.
- **Trigger:** a note-off and a note-on on one voice in one tick. It was seen with a modded loopback that sends such bursts.
- **Cause:** the clean-up at the end of the audio tick spares voices triggered again after an expired LEN, but not after a note-off.
- **Workaround:** fixed in DT OG++.
- **Found by:** dt-og-plus-plus
- **Status:** open in stock
- **Evidence:** `[hw]` {dt-og-plus-plus-s0102}

### SB81. A screenshot request can answer with blank pictures from then on (Digitakt 1.53)
- **Device and OS:** Digitakt 1.53, Digitone 1.43 and 1.44, Model:Cycles and Model:Samples 1.13
- **Area:** screenshots over SysEx
- **Symptom:** read from the code, never seen: later screenshots come back blank, and a late copy writes 1 KB into a freed buffer.
- **Trigger:** the screen copy finishes before the handler waits for it.
- **Cause:** the semaphore stays posted.
- **Workaround:** none known.
- **Found by:** Iced-Cream (digiscreen)
- **Status:** open in stock
- **Evidence:** `[doc]` {digiscreen-s0102}

## Machinedrum

### SB83. Group bytes in a kit are used without a check (Machinedrum SPS-1UW)
- **Device and OS:** Machinedrum SPS-1UW, OS 1.63 (seen on a build based on X.13)
- **Area:** kits
- **Symptom:** trigs write outside their table into the running system's memory.
- **Trigger:** a kit received over SysEx whose trig-group or mute-group bytes lie between 0x10 and 0xFE.
- **Cause:** two readers reject only 0xFF, and the receive stores the bytes as they come.
- **Workaround:** check these 32 bytes before sending a kit.
- **Found by:** machinedrum-kit
- **Status:** open in stock
- **Evidence:** `[doc]` {machinedrum-kit-s0102}

### SB84. CTR-8P forgets its destinations on copy and paste (Machinedrum)
- **Device and OS:** Machinedrum, stock OS (version not stated)
- **Area:** copy and paste
- **Symptom:** the destinations are gone.
- **Trigger:** a track, a machine or an LFO is copied and pasted, or an LFO is cleared.
- **Cause:** not stated.
- **Workaround:** fixed in em's firmware 26C31.
- **Found by:** ems-machinedrum-firmware
- **Status:** open in stock
- **Evidence:** `[doc]` {ems-machinedrum-firmware-s0102}

## Looks like a bug, is not

These trip tests but are hardware or design, not defects:
- **Monomachine 1.32B: MIDI Stop is a pause**, and LOAD SONG is silently ignored until the panel's STOP is pressed ([machinedrum-monomachine.md](devices/machinedrum-monomachine.md)).
- **Digitakt II 1.17: PLAY can do nothing after a MIDI Continue without a clock.** With CLOCK RECEIVE and TRANSPORT RECEIVE on, a Continue (`FB`) and no clock (`F8`) leave the sequencer standing; a MIDI Stop (`FC`) or several presses of PLAY and STOP free it. It may be waiting for the external clock by design. Emulator only, open on a unit; check for it before you blame your own mod ([digitakt-2.md](devices/digitakt-2.md)). `[emu]` {own-findings-0102} (not independently checked)
- **Memory is not cleared at power-on:** DSP DDR on the Digitone II can hold a NaN that silences a feedback path
  ([I8](INCIDENTS.md#i8-power-on-ddr-holds-garbage-often-a-nan)); the Rytm's mod regions are not cleared either.
  Initialise everything you read.
- **A second application on the port** cuts or mixes SysEx replies
  ([I9](INCIDENTS.md#i9-a-second-application-on-the-port-corrupts-sysex-replies)).
- **A soft reset leaves the Octatrack's USB controller running**
  ([I7](INCIDENTS.md#i7-a-soft-reset-leaves-the-usb-controller-running)).
- **Analog Rytm MKII 1.74: a muted track still plays incoming MIDI notes**, and the machine list loads each machine as you scroll with no undo; both are design ([analog-rytm.md](devices/analog-rytm.md#modwerk-rytm-modules-and-stock-behaviour-os-174-2026-11-10-modwerk-rytm-modtests)).
- **Octatrack PART RELOAD restores the whole Part** from its SAVE PART copy, so every track on it reverts, and it needs a SAVE PART first (KYOTI's per-track reload works around this).
- **Projects saved by a mod** may stall stock or a newer build if their values no longer fit
  ([I28](INCIDENTS.md#i28-a-select-value-outside-its-count-stalled-the-sequencer)); that is the mod's data, not a stock bug.
