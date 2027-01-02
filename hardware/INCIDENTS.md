# Incidents: what went wrong on real units, why, and the rule it taught

A register of failures and tests on real Elektron hardware: stock firmware bugs, mods that hung, crashed or silenced a
unit, places where an emulator or tool disagreed with the unit, and recoveries that were used. Each incident names the
unit and OS, what was seen, the cause **and how the cause was found**, the fix, the evidence level and the rule in
[AGENT-RULES.md](AGENT-RULES.md) that it taught.

How this file relates to the others:
- The **fact** stays in the device page (`devices/…`, `common/…`); it carries `(I<n>)` and links here.
- The **rule** in AGENT-RULES.md names the incidents it comes from. Rule C11: every new incident gets an I-number,
  and if it teaches something general, a rule, or an existing rule gains it as evidence.
- Something not yet seen on a unit is a hypothesis ([HYPOTHESES.md](HYPOTHESES.md)), not an incident.
- Numbers are permanent. A new incident takes the next free number and goes into its group, so numbers within a
  group are not consecutive.

**Fix checked** says where the fix was last shown to work, so a reader can tell a fix on paper from one on a unit:
`unit` (the fix ran on a real unit, also as a test build or a RAM boot), `emulator` (emulator, host or simulated
tests only), `source` (in code, a build gate, a tool or a procedure, not run), `not-stated` (the source says fixed
but not where it was checked), `open` (no fix yet, or only partly), `none` (nothing to fix: a test, a limit, stock
behaviour, or the lesson became a rule). When a project later confirms a fix on a unit, raise the value (docs/UPDATING.md).
The list of fixes that still wait for a unit is in [ECOSYSTEM-STATS.md](../research/ECOSYSTEM-STATS.md#fixes-waiting-for-a-unit).

**Severity** is the worst thing the incident did to a unit, as we read it from the report, so a reader can sort what
stops a unit or loses work from what clicks: `no-boot` (the unit did not start normally with that build; a recovery, a
reflash or another image was needed), `data-loss` (saved or recorded work, samples or settings were lost, overwritten
or changed), `crash` (the unit, a CPU or the DSP stopped; a power cycle or restart brought it back), `audio` (wrong,
missing or damaged sound, nothing stopped), `function` (a feature, the screen, MIDI, USB or a transfer worked wrong),
`none` (no harm to a unit: a test, a measurement, a limit, or a fault seen only in an emulator or tool). It is our
reading, not the project's word; the same fault can be worse on another unit.

Evidence levels as everywhere: `[hw]` seen on a unit, `[emu]` emulator, `[doc]` a project's own statement. "Cause
found by" says whether the cause was measured on the unit, read statically from the code, shown in an emulator, or is
unknown. Source keys `{…}` resolve in [SOURCES.md](SOURCES.md); "(not independently checked)" marks an incident known only
from unpublished notes. The website and `export/aggregat.sqlite` (table
`incidents`) carry the same list.

Groups: [S. Stock firmware bugs and limits](#s-stock-firmware-bugs-and-limits) ·
[M. Mods that failed on a unit](#m-mods-that-failed-on-a-unit) ·
[E. Emulator or toolchain disagreed with the unit](#e-emulator-or-toolchain-disagreed-with-the-unit) ·
[R. Recovery and transfer links](#r-recovery-and-transfer-links)

## S. Stock firmware bugs and limits

### I1. Stock eMMC TRIM fails with TRIM ERROR on a busy card
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.39, erasing mod data), 2026-11-05
- **Seen:** TRIM ERROR at sector 817905, after a restart further on at CB1905.
- **Cause (read statically from stock code, not seen on the bus):** after CMD38 the stock busy wait arms the DAT0 edge interrupt before it tests DAT0; a short TRIM that finishes in between leaves a stale semaphore post, so the next TRIM on a really busy card returns at once and the call after it gets no answer. The driver has no timeout.
- **Fix:** read `PRSSTAT` `0xfc0cc024` before every TRIM and verify read, call only when idle; retry five times; ERASE PAUSED and resume on request (v0.40).
- **Status:** fixed in the mod; the stock race remains. The fix is checked by the project's `erase` gate only (a flaky card, a card failing at one sector, a card that stays busy); `docs/user-reports.md` E1 lists a full erase on the reporting unit's card as unverified on hardware {dn2mk2-v040} (checked 2026-12-14).
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {dn2mk2-v040}
- **Rule:** A47
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I2. Stock song LOAD trusts a stored row count
- **Unit:** Digitone II, OS 1.11
- **Seen:** one project crashed stock and modded builds alike when opened.
- **Cause (read statically and confirmed on the project file):** song LOAD `0x400dea6a` copies `count` stored rows without checking it; the project held 21,503 rows instead of at most 99.
- **Fix:** repair the project (row count at record `+0x147`, storage version 4); mods must keep every count in range.
- **Status:** stock bug, open.
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-oldproject}
- **Rule:** E3
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I3. USB upgrade receiver does not check the 2 MiB limit
- **Unit:** Digitone II
- **Seen:** an oversized image stalls at the end; nothing is written; a power cycle clears it.
- **Cause (seen on the unit):** the receive buffer is 2 MiB and the receiver does not check the size.
- **Fix:** keep the container under `0x200000` bytes.
- **Status:** stock limit.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {dn2mk2-firmware-md}
- **Rule:** A30, A9
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I4. Auto-commit upload loses its "complete" event on the first upload after boot
- **Unit:** Digitone II, OS 1.11
- **Seen:** the unit sits on "OS UPGRADE / Receiving".
- **Cause (read from stock code, seen on the unit):** with auto-commit the OS posts "upload complete" while the upgrade view is not open yet; the event is lost.
- **Fix:** upload without auto-commit, then send End(1), which checks the bytes and posts the event itself.
- **Status:** stock bug, worked around.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {dn2-skill-scripts}
- **Rule:** A21
- **Fact:** [devices/digitone-2-os111-firmware-map.md](devices/digitone-2-os111-firmware-map.md)

### I5. EP0 data stages of a multiple of 64 bytes stall or freeze (stock USB driver)
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk USB base)
- **Seen:** the request after a 64/128/192/256-byte reply returned 0 bytes; once the unit froze. 128/192-byte OUT stages never completed.
- **Cause (measured on the unit):** stock leaves zero-length termination on in the EP0 OUT queue head.
- **Fix:** size replies a byte short, or clear ZLT when priming.
- **Status:** stock behaviour, worked around.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A39
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I6. About one EP0 OUT stage in 50-100 goes unanswered
- **Unit:** Octatrack MKII (Modwerk USB base)
- **Seen:** host requests time out now and then.
- **Cause (measured on the unit):** the stage completes inside the ISR after stock's poll, or stops part-way.
- **Fix:** a 60 Hz tick finishes a completed stage, or stalls EP0 after 0.5 s so the host resubmits.
- **Status:** worked around.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A39
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I7. A soft reset leaves the USB controller running
- **Unit:** Octatrack (RAM boot through Modwerk)
- **Seen:** about one RAM boot in six came back with no USB until a power cycle.
- **Cause (measured on the unit):** the controller and PHY keep their state over a soft reset.
- **Fix:** stop the controller (USBCMD.RS = 0), wait ~50 ms, then reset; 20 of 20 good boots.
- **Status:** worked around.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A40
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I8. Power-on DDR holds garbage (often a NaN)
- **Unit:** Digitone II (SHARC)
- **Seen:** a NaN that reached a feedback state (a send effect) silenced the unit until restart.
- **Cause (seen on the unit):** DSP DDR is not cleared at power-on; the emulator zero-fills it and hides this.
- **Fix:** never read memory you did not write; fill new DDR with `0xFFFFFFFF` in tests.
- **Status:** hardware behaviour.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-skill-firmware}
- **Rule:** G8, G9
- **Fact:** [devices/digitone-2-os111-reference.md](devices/digitone-2-os111-reference.md)

### I9. A second application on the port corrupts SysEx replies
- **Unit:** Digitone II (and others with Overbridge/Transfer)
- **Seen:** with Overbridge holding the port replies were cut at exactly 885 bytes; with Transfer open a preset list showed 35 of 256.
- **Cause (seen on the unit):** two clients share the USB MIDI port.
- **Fix:** close Transfer, Overbridge and DNX before a client run; check reply lengths.
- **Status:** behaviour of the host side.
- **Fix checked:** none
- **Severity:** function
- **Evidence:** `[hw]` {dnx-known-issues} {dn2-midirpc}
- **Rule:** F7
- **Fact:** [common/sysex-and-midi.md](common/sysex-and-midi.md)

### I70. A 1024-byte bulk IN transfer wedged the Digitone II's USB controller
- **Unit:** Digitone II, OS 1.12 (digikit core/usb-bulk, a vendor bulk interface added in USB MIDI mode), 2026-11-11; the Digitakt II 1.17 ran the fixed adapter the same day
- **Seen:** echo transfers of 1, 511, 512 and 513 bytes worked; 1,024 and 4,096 bytes got no reply, then every bulk send failed and SysEx stopped answering too. The CPU kept running (keys, audio), no crash record was written, and unplugging USB did not bring it back: only a power cycle did.
- **Cause (bisected on the unit, then read in the controller's reference manual):** the controller has a 64-byte transmit buffer per endpoint. Two back-to-back 512-byte IN packets wedged it the moment the host read them; OUT with two 512-byte packets was fine. Stock does the same thing on purpose: it declares its MIDI IN endpoint as bulk 512 but programs the queue head for 64-byte packets (caps `0x20400000`), as in its audio and Overbridge modes. A first guess (dTD page pointers) was not the cause.
- **Fix:** the bulk IN queue head is programmed for 64-byte packets while the descriptor keeps 512; the host reads short packets until a frame is complete. Echo then matched from 1 byte to 1 MiB at about 2.3 MB/s each way (DN2) and 2.9 MB/s (DT2), and the emulator now faults an IN transfer whose packets after the first exceed 64 bytes.
- **Status:** fixed.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {digikit-usbfast}
- **Rule:** A39
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#usb-transfer-speed-on-the-units-digikit-2026-11-11-digikit-usbfast)

### I103. Stock Analog Four MKII 1.56 hung on its own restart after writing a new OS
- **Unit:** Analog Four MKII, stock OS 1.56 running the update (elkflash test runs), reported 2026-11-13
- **Seen:** the unit stayed on SUCCESS! REBOOTING and on USB, and every MIDI call to it blocked; twice in about 30 flashes.
- **Cause (read from the stock code by elkflash's author):** the restart masks every interrupt and then waits for a serial queue that only those interrupts drain.
- **Fix:** power-cycle by hand; the new OS is already written and boots. elkflash 0.7 detects the stall from the USB node (exit code 5) and elkbench refuses further commands to that unit until a watched power cycle.
- **Status:** stock bug, open (SB23).
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {elkflash-stall}
- **Rule:** A23
- **Fact:** [devices/analog-four-keys.md](devices/analog-four-keys.md)

### I114. Stock MidiRpc requests were lost while the boot intro still ran
- **Unit:** none (digikit's emulator, Digitakt II OS 1.17), found 2026-11-16
- **Seen:** a storage device test failed with "no reply to MidiRpc 11" right after a module install had restarted the device.
- **Cause (shown in the emulator):** digikit's runtime answered at once after the restart, but the firmware was still on its boot intro, which drops stock MidiRpc requests. A boot race, not storage code.
- **Fix:** after `restart()` the host's first stock RPC waits for the stock service with a read-only probe (up to about 30 s); a write is never resent. digikit's debug log now has event 47 FW_READY, written with the block counter on the first UI-loop pass after boot; hosts wait on it before they send stock MidiRpc requests (2026-11-18, {digikit-1118}).
- **Status:** fixed in digikit's host (branch `fix/rpc-after-install`); not checked on a unit (stock test H27).
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[emu]` {digikit-1117}
- **Rule:** C12
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#card-concurrency-upload-phases-and-hot-reload-facts-digikit-findings-133-135-dt2-117-and-dn2-112-2026-11-1617-digikit-f133-digikit-f134-digikit-f135-digikit-1117)

### I131. An overloaded Rytm overwrote its own UI messages and lost live-recorded hits
- **Unit:** Analog Rytm MKII, OS 1.74, the author's unit with a Modwerk development base and 13 modules (BD ANALOG playing), image LQ05, 2026-11-16
- **Seen:** during RTRG + pad holds of 10-30 s in live recording the unit became very laggy and hits were lost. Test counters: stock's UI queue held 1,931 messages, past its 1024 slots; the module itself dropped none of its 63 hits and freed all its slots once the sequencer stopped.
- **Cause (read in the OS 1.74 disassembly):** stock's UI queue send has no full check, so past 1024 waiting messages it overwrites unread ones (pad pressure, keys, a mod's events). The load (BD ANALOG voices, stock pad pressure at 200-290 messages a second) was past what the UI task can serve.
- **Fix:** none in stock. Live Rec Retrig Fix 0.2.2 frees its slots only after the UI task has taken its message, and drops only its own events past 126 waiting; with lighter load (LQ04, BD ANALOG alone) 145 hits, 0 dropped.
- **Status:** stock behaviour, open (SB27).
- **Fix checked:** open
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-rytm-1116}
- **Rule:** A50
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#modwerk-findings-mkii-and-mki-os-174-2026-11-1617-modwerk-rytm-1116-modwerk-1117)

### I250. Edits written to the current bank over DISK MODE never reached the unit (octabam, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, octabam loader (the author, 2026-11-27)
- **Seen:** after the host wrote project files over USB DISK MODE, the unit kept playing the old version of the bank that was current.
- **Cause:** leaving DISK MODE reloads every bank except the current one, which keeps its old RAM copy. Seen on the unit; stock behaviour.
- **Fix:** the loader sends a program change to bank H before it leaves DISK MODE.
- **Status:** worked around. The loader's move to bank H ran on the MKII on 2026-11-27; edits to bank A reached the unit only with it (`HARDWARE_V06.md`) {octabam-1128} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {octabam-1128}
- **Rule:** A112
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I295. A Mac waking from sleep hung the Octatrack: stock's USB bus reset leaves mass-storage slot 15 active (octabam USB RESET FIX)
- **Unit:** Octatrack MKI, OS 1.40C, an octabam image without the fix, macOS 11 host (reported in octabam#1307; fix merged by 2026-12-05)
- **Seen:** the UI, the keys, the DIN clock and STATIC playback stopped; FLEX tracks kept playing. A replug did not help, a power cycle did. It hung on 3 of 6 wakes.
- **Cause:** read in stock code and gated in octabam's emulator: each mass-storage Bulk-IN send takes the next of 12 transfer descriptors (slots 4-15 at `0x4ec95000 + 32*i`, ring index at `0x400b986e`), and the senders (`0x4001cea4`, `0x4001cf4c`, `0x4001d030`) wait on the slot's ACTIVE bit with no bound, in the level-4 USB interrupt. The bus reset (`0x4001d6b8`) and SET_CONFIGURATION (`0x4001d936`) clear the slots in a loop bounded by `moveq #15` (`0x4001d70a`, `0x4001d960`), so slot 15 is never cleared, and the twelfth send after a reset spins for good. macOS polls an absent medium in groups of three sends, so it reaches the slot quickly. The same stock bug as [I241](#i241-a-stale-usb-disk-reply-froze-the-ui-and-usb-until-a-power-cycle-modwerk-octatrack-mkii) (SB56).
- **Fix:** USB RESET FIX raises both loop bounds so they clear slot 15 too (two words changed). The emulator gate hangs stock 1.40C on the first round and passes the fix. On the fix author's MKI in his own remix: 4 forced slot-15 resets and 6 sleeps, no hang. Now in all three octabam remixes; the Mac sleep check on the shipped images is still on HARDWARE_V07's list.
- **Status:** fixed in octabam main
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (symptom and fix) / `[emu]` (stock gate) {octabam-1205}
- **Rule:** A105
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I296. The first hit after a Part switch sounded like the old Part, on stock too; a timing fix from theory changed nothing (KYOTI CLYPS, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C: the CLYPS octabam test image, the V1.8BC final, a test image with a wider audio publish window, and factory 1.40C (author's unit, 2026-12-02)
- **Seen:** with two Parts loaded alternately on one track (same effect types, different values), the first hit after each switch sounded like the Part just left; the second hit was right. Factory 1.40C does the same. Pops at some switches, louder with DIRECT JUMP, also occur on stock with that material.
- **Cause:** not established; the author suspects effect state or values carried across the Part change. In the emulator, 30 alternating loads read the right Part and slice every time.
- **Fix:** none. A build that widened the audio publish window from half a tick to two ticks was flashed, made no audible difference and was reverted. Accepted as stock behaviour.
- **Status:** stock behaviour
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {kyoti-1205}
- **Rule:** C12

## M. Mods that failed on a unit

### I10. Byte-wise reads of uncached DMA buffers stalled the sequencer
- **Unit:** Digitone II, OS 1.12 (Digiwerk UM01, multichannel USB audio), 2026-10-31
- **Seen:** 42 channels arrived on the Mac, but the sequencer lagged until unusable.
- **Cause (read from the start-up code, confirmed by the fixed build on the unit):** the main OS sets CACR `0xa50ce100` / ACR0 `0x4007e020` (`0x40000000-0x47ffffff` cached); the SSI DMA buffers at `0x4e6e7100` are uncached, and UM01 packed their slots with byte-wise reads. A first look at the bootstrap's CACR (cache off) gave a wrong conclusion.
- **Fix:** read each of the 14 SSI slots once as a 32-bit word (UM02): no lag with busy sequences.
- **Status:** fixed (Digiwerk 0.3.0). UM02 ran on the unit on 2026-10-31: no lag, also with busy sequences, as `HANDOFF.md` reports {dn2-cfw-handoff} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {dn2-cfw-handoff} {dn2-cfw-usb}
- **Count scope:** HANDOFF reports 84 reads per frame; the corrected USB technical note specifies 42 uncached SSI reads (14 slots times three bytes), with the table reads cached. The summaries above retain the byte-wise-to-word-wise change without treating those counts as equivalent.
- **Rule:** A48
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I11. Uncached state in a chord oscillator slowed the UI and could crash the unit
- **Unit:** Analog Four MK1, OS 1.56
- **Seen:** UI slowed; the unit could crash.
- **Cause (read from ACR0, measured by the fix):** only `0x40000000-0x43ffffff` is cached; mod state beside the effect delay lines (`0x468xxxxx`) was uncached; ~1,000 accesses per block per voice.
- **Fix:** copy state to the stack once per block, work there, write it back.
- **Status:** fixed. The mod with the fix (0010, state copied to the stack once per block in `stub.s`) carries the status `hardware-verified` in its `mod.toml` {a4mods} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {a4mods}
- **Rule:** A48
- **Fact:** [devices/analog-four-keys.md](devices/analog-four-keys.md)

### I12. A sample-machine mod could not create the storage it needed
- **Unit:** Digitone II, OS 1.11 (armio R012), 2026-11-03
- **Seen:** on units that never had it: 0 % free / 0 bytes in Transfer, stalled uploads, "Connection failed".
- **Cause (found by new users; the author's unit had storage prepared during development):** R012 mounts an existing sample filesystem but does not create one; stock FORMAT +DRIVE and the resets do not create it.
- **Fix:** R013 adds SYSTEM > FORMAT SAMPLES; formatting, Transfer capacity (~20 GB) and uploads passed on the unit.
- **Status:** fixed in R013 (R014 candidate).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {armio-samples}
- **Rule:** A49
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I13. USB audio repeated old audio after a project change
- **Unit:** Digitone II, OS 1.11 (armio R007-R011)
- **Seen:** USB audio froze or repeated while headphones and UI kept working; rejected publications rose by 16,392 in ~10.9 s.
- **Cause (measured with the build's counters):** the TX selector follows RX completion and is no ownership grant; the build bound its queue head to a destination from an older phase.
- **Fix:** R011 picks the candidate from the current DMA START.
- **Status:** fixed; endurance unmeasured. The owner installed R011 and reported correct playback after changing projects; R012 was confirmed the same way (2026-11-03) {armio-r011} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {armio-usb} {armio-r011}
- **Rule:** C9
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I14. DAG registers stored through their own DAG hung the DSP
- **Unit:** Digitakt II (PLAITS RINGS kernel, digitakt-ii-research All-in-One)
- **Seen:** the DSP hung on the first block; all audio died. The emulator ran it bit-exactly.
- **Cause (one-variable probe image on the unit):** `DM(I7, M7) = M4` and similar; the PRM forbids it and stock never does it.
- **Fix:** move DAG registers through an R register.
- **Status:** fixed; the encoding gate now refuses same-DAG stores. The build that moves its DAG registers through R0 (H-opt2) passed on the unit on 2026-10-20 with three RINGS tracks, as `HARDWARE-TEST.md` reports {dt2-plaits} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {dt2-plaits}
- **Rule:** A33
- **Fact:** [devices/digitakt-2-dsp-optimizing.md](devices/digitakt-2-dsp-optimizing.md)

### I15. A frequency shifter froze the unit at boot
- **Unit:** Digitakt II (digikit `fx/freqshift`, send route)
- **Seen:** frozen at boot; the emulator showed nothing.
- **Cause (two suspects, not isolated):** very likely a selas defect that left a nested hardware-loop end compressed. The code copied into L2 at run time was also not written back from the data cache. Both were changed in one build; the project says that a build with only the loop fix would tell which one stopped the unit. (corrected 2026-12-28)
- **Fix:** `.NOCOMPRESS` around nested loops (later a fix in digikit's fork of the assembler); cache write-back before running copied code. With both, it ran on send and master on a unit, 2026-10-30.
- **Status:** fixed.
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {digikit-f91}
- **Rule:** A45, A28, A41
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#sound-parameters-overdrive-and-run-time-machines-digikit-dt2-117--dn2-112-2026-11-10-digikit-f119)

### I16. A decoded section 7 over 1 MiB crashed the unit
- **Unit:** Digitakt II, OS 1.16 (dt2-machine-lab)
- **Seen:** crash; recovered over the startup menu.
- **Cause (read from the loader):** the ColdFire depacks section 7 into a 1 MiB buffer and checks the size only afterwards.
- **Fix:** keep the decoded section 7 under `0xfffff` bytes.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** no-boot
- **Evidence:** `[hw]` {dt2-lab-capicola}
- **Rule:** A46
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#sound-parameters-overdrive-and-run-time-machines-digikit-dt2-117--dn2-112-2026-11-10-digikit-f119)

### I17. Per-sample stores to the DDR output buffer crashed the unit
- **Unit:** Digitakt II, OS 1.17 (70b185's STRETCH replacement)
- **Seen:** continuous tone, unit crashed; the emulator was bit-identical.
- **Cause (measured on the unit):** per-sample accesses to stock buffers in external DDR (`0x8045b3c0`).
- **Fix:** render into L2 and copy once per block.
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {own-dt2-notes} (not independently checked)
- **Rule:** A52
- **Fact:** [devices/digitakt-2-sharc-measured.md](devices/digitakt-2-sharc-measured.md)

### I18. The flash cave reportedly froze a unit at the logo
- **Unit:** Digitakt II, OS 1.17
- **Seen:** one report of a freeze at the logo with code in the cave `0x403117c4-0x40312000`; other projects boot from the same cave on units.
- **Cause:** not settled ([CONFLICTS O18](CONFLICTS.md)).
- **Fix:** check the bytes the other cave users leave; prove the cave on a hard run.
- **Status:** open conflict.
- **Fix checked:** open
- **Severity:** no-boot
- **Evidence:** `[hw]` (report, a comment in the capicola builder that dt2-machine-lab carries) {dt2-lab-capicola}
- **Rule:** A43
- **Fact:** [common/memory-maps.md](common/memory-maps.md)

### I19. Patching a "free" zero run crashed the unit
- **Unit:** Digitone II, OS 1.11 (dnfw cave search)
- **Seen:** crash; the emulator watch read zeros there.
- **Cause (found by a run-time watch and static analysis):** the run was an array that the code fills at run time.
- **Fix:** two static checks (equal-stride gaps, referenced operands); only 13 runs (4,207 B) pass both.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-caves}
- **Rule:** D11, A43
- **Fact:** [common/memory-maps.md](common/memory-maps.md)

### I20. Mod code at a "free" address crashed projects with certain samples
- **Unit:** Syntakt, OS 1.41 (SyntHack up to v0.8.0)
- **Seen:** projects with SP TWINSHOT samples crashed at boot.
- **Cause:** mod code at `0x46000000`, memory stock uses for those samples.
- **Fix:** v0.8.1 unpacks the mod code into a 64 KB block that a hook at the end of heap init (`0x4010358E`) reserves first.
- **Update 2027-01-02:** the fork karigardarsson/Synthack-OS still links its mod code at `0x46000000` on its main branch. {synthack-os-s0102}
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {synthack-docs} {synthack-os-s0102}
- **Rule:** D11
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I21. MD and Monomachine tracks went silent after an install
- **Unit:** Digitone II, OS 1.11 (dn2mk2)
- **Seen:** intermittent: tracks silent until cleared.
- **Cause:** unknown (suspected stale voice-slot state or state from an older version's project).
- **Fix:** none yet; test an old project after every install.
- **Status:** open.
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` {dn2mk2-reports}
- **Rule:** C9
- **Fact:** [devices/digitone-2-machines-sampler-sharc.md](devices/digitone-2-machines-sampler-sharc.md)

### I22. A mod broke the normal USB update path
- **Unit:** Digitone II (Overtone 1.0)
- **Seen:** the next OS sent with Transfer stopped at "Receiving" or "PREPARING..." and wrote nothing.
- **Cause:** the mod's build; fixed in 1.0.1.
- **Fix:** the STARTUP menu over DIN (~15 min); a release test that installs the next build over USB.
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {overtone}
- **Rule:** A36, C9
- **Fact:** [common/recovery.md](common/recovery.md)

### I23. Plaits builds failed normal Transfer updates at PREPARING
- **Unit:** Digitakt II (digitakt-ii-research All-in-One, earlier Plaits builds)
- **Seen:** updates stopped at 0 % / PREPARING.
- **Cause:** not stated; the author says not to assume the route is reliable everywhere.
- **Fix:** power cycle and the startup menu.
- **Status:** later builds changed.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {dt2-install}
- **Rule:** A20, A36
- **Fact:** [common/recovery.md](common/recovery.md)

### I24. A granular engine froze the UI at low pitch
- **Unit:** Digitakt MKI, OS 1.53 (digigrain)
- **Seen:** UI froze at low pitch.
- **Cause:** fixed-length source grains became long, the pool filled and every voice ran its worst case.
- **Fix:** grain length independent of pitch; overlap capped.
- **Status:** fixed. The project's notes say the new design is expected to fix the freezes but still needs hardware confirmation (`.claude/skills/digitakt-machines/SKILL.md`) {digigrain-skills} (checked 2026-12-14).
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` {digigrain-skills}
- **Rule:** A34, D12
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I25. Clobbering R8 at the FX-bus mixer hook lost all audio
- **Unit:** Digitone II, OS 1.11 (SHARC)
- **Seen:** no audio; the emulator ignored the stray state.
- **Cause:** the mixer takes R4 and R8 as arguments; the hook changed R8.
- **Fix:** preserve every register and flag that code after a hook reads; compare callee registers between stock and the build.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-skill-sharc}
- **Rule:** G9
- **Fact:** [devices/digitone-2-os111-reference.md](devices/digitone-2-os111-reference.md)

### I26. A boot block of 8n+4 bytes left the unit silent
- **Unit:** Digitone II (SHARC section 7)
- **Seen:** silent from power-on; boots in the emulator.
- **Cause:** the L2 instruction-cache line fill over the block's end faults on ECC.
- **Fix:** whole 32-byte boot blocks (`dspblocks.pad_lines`, `bootblocks.py`).
- **Status:** rule.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-skill-sharc}
- **Rule:** G9
- **Fact:** [devices/digitone-2-os111-reference.md](devices/digitone-2-os111-reference.md)

### I27. An encoding every decoder accepts raised ILOPI on the chip
- **Unit:** Digitone II and Digitakt II (SHARC)
- **Seen:** the unit stopped (illegal opcode).
- **Cause (decoded against stock):** negative shift immediates with zero sign bits in the middle parcel (stock: `023e 7800`); selas's 48-bit `Rn = <sysreg>` put the wrong register (EMUCLK read as LCNTR).
- **Fix:** stock encodings only; compressed forms for system registers; check the disassembly.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-stall} {dn2-skill-sharc}
- **Rule:** A41, G9
- **Fact:** [devices/digitone-2-machines-sampler-sharc.md](devices/digitone-2-machines-sampler-sharc.md)

### I28. A select value outside its count stalled the sequencer
- **Unit:** Octatrack
- **Seen:** after a build changed an effect's parameter layout, an old project stalled the sequencer on first play.
- **Cause:** stored values no longer fit the new layout.
- **Fix:** stamp old projects' stored values after a layout change.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-stamp-1227}
- **Rule:** E3, C9
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I29. DSP scratch at `$84` and up hung the unit
- **Unit:** Octatrack (DSP56300)
- **Seen:** octabam's BusDelay kept its write address and glide state at `$84-$88`; on a track with a sample playing the unit hung.
- **Cause:** `$84-$8a` holds stock's own state of that track between two calls. Scratch inside one call is fine there; anything a mod keeps from call to call is not.
- **Fix:** keep state in the module's own block, `$00-$83`, or in the Y state table.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-traps} {octabam-delay-1227}
- **Rule:** D11
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I30. Key events posted into stock's queues crashed the unit minutes later
- **Unit:** Octatrack (Modwerk)
- **Seen:** two crashes, minutes after the event.
- **Cause:** events posted straight into stock's internal queues.
- **Fix:** feed the panel parser its own bytes instead.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I31. Restoring DSP-read state every frame corrupted the audio
- **Unit:** Octatrack
- **Seen:** corrupted audio.
- **Cause:** a mod overwrote data the DSP reads each frame; doing so is safe only for CPU-side bookkeeping.
- **Fix:** restore only CPU-side state.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {octamax}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I32. A DSP frame counter saturated after 50.7 minutes
- **Unit:** Octatrack (DSP56300)
- **Seen:** a frame engine stopped after 50.7 minutes.
- **Cause:** a counter past `$7fffff` saturates in `move a,nN`.
- **Fix:** mask counters to 23 bits.
- **Status:** fixed. A test image with the count preset and the mask (Q2) kept running on the unit, while the one without the mask (Q1) stopped within seconds, as `TRAPS.md` reports {octabam-traps} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {octabam-traps}
- **Rule:** A51
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I33. Module state on a load-meter counter gave a jittery pitch
- **Unit:** Octatrack (Modwerk USB base)
- **Seen:** jittery pitch.
- **Cause:** module state at `X:$2840`, core 1's load-meter counter.
- **Fix:** move the state.
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[hw]` {octabam-traps}
- **Rule:** D11
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I34. A startup change stalled at the logo after a long power-off
- **Unit:** Octatrack
- **Seen:** passed emulator boots and quick power cycles, stalled at the logo after several minutes off.
- **Cause:** unknown; keeping the activation helper resident fixed it.
- **Fix:** qualify startup changes after a long power-off.
- **Status:** fixed; mechanism unknown.
- **Fix checked:** not-stated
- **Severity:** no-boot
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A40
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I35. USB replies stayed stale for minutes
- **Unit:** Octatrack (Modwerk)
- **Seen:** a value the CPU stores rarely stayed stale in USB replies; values stored every frame looked live.
- **Cause (measured):** DMA reads RAM, not the copyback cache.
- **Fix:** copy a reply through the uncached alias and send it from there.
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-ot-traps}
- **Rule:** A48, A28
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I48. A menu table in a "free" zero run crashed the unit
- **Unit:** Octatrack
- **Seen:** crash: `VEC:03` in the menu draw loop.
- **Cause:** the 15 KB zero run at `0x401087e4` lies in the PROJECT subsystem's RAM (the zero region above `0x400d8000`).
- **Fix:** larger code goes to a loader-copied area (octabam's loader stub at `0x4010fdf0`).
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` (octalab, as octabam reports it) {octabam-delay-1227}
- **Rule:** D11, A43
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I49. Idle paths of sixteen mods cost two percent of a Rytm block
- **Unit:** Analog Rytm MKII, OS 1.74 (Modwerk library, 16-module set, sequencer stopped), 2026-11-06
- **Seen:** the idle audio block took 72.9 % with the set installed.
- **Cause (measured on the unit, block timed on DTIM0 over USB MIDI):** three modules did work every block with nothing to do: Ping Pong Loop's four voice gates called the mirror routine for every voice in stock's sample prefetch, Sample Playback Rate walked all eight voices, QPERF ran its handler in full.
- **Fix:** early returns when idle (a byte of armed voices, "no track has RATE on"): 70.6-71.1 %.
- **Status:** fixed in the pinned packages; not run alone on a unit.
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[hw]` {modwerk-rytm-idle}
- **Rule:** A34
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I50. Mod data written for default settings slowed project load and save
- **Unit:** Syntakt, OS 1.41 (Synfact arp-st), 2026-11-06
- **Seen:** a user saw a project load slowly when switched to from another project, and a slower save; a reboot straight into it loaded normally.
- **Cause (shown in the emulator on the user's export):** the ARP mod sealed a 320-byte carrier for every kit even with default settings, so load checked all 1,664 bindings; the project itself was valid.
- **Fix:** leave the carrier absent while all thirteen rows are defaults: 81 % fewer emulated instructions for a full serialization.
- **Status:** fixed offline; wall-clock times on the unit not measured yet.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[doc]` {synfact-lifecycle}
- **Rule:** E4
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I51. The sample popup did not open after switching Machines
- **Unit:** Digitone II, OS 1.11 (armio; R020 last confirmed installation), 2026-11-06
- **Seen:** after selecting ONESHOT, turning knob D did not open the sample list.
- **Cause (native replay):** the separate sampler SYN view was not selected when the Machine changed within the audio-track class. Generic notifications redrew the old stock view. Earlier tests manually reselected SYN and hid the missing lifecycle transition. No live capture established that every intermittent popup report shares this cause.
- **Fix:** R021 defers reconciliation to the existing UI poll, uses native selection and ownership, and avoids modal/selected-trig transitions; included in R022.
- **Status:** ten native transitions and nine guard cases passed; hardware confirmation pending.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` owner symptom; `[emu]` matching defect and fix {armio-r022}
- **Rule:** C8
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md#sampler-port-lifecycle-findings-dn2-os-111-2026-11-06)

### I52. New project samples were missing after reboot
- **Unit:** Digitone II, OS 1.11 (armio; report build unconfirmed, exact R020 reproduced), 2026-11-06
- **Seen:** newly loaded samples disappeared from the unsaved working project after a freeze and reboot. Deletion of the +Drive sample files was not established.
- **Cause (native replay):** load notification ran the native incremental settings serializer, but the port updated its sample companion only during whole-project serialization. Both prepared working backup and fresh emulated boot retained an empty identity for the loaded slot. The frozen device's actual backup state was not captured.
- **Fix:** R022 refreshes the working sample companion in that settings worker under the existing project lock, validates owner/UID, and preserves explicit saved checkpoints.
- **Status:** load, unload, fresh-emulator restore, saved-cache isolation and invalid-state guards passed. Physical reboot confirmation is pending; a frozen worker or interrupted write can still lose pending work. The USB freeze is unresolved.
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[hw]` owner symptom; `[emu]` reproduced stale snapshot and fix {armio-r022}
- **Rule:** E5
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md#sampler-port-lifecycle-findings-dn2-os-111-2026-11-06)

### I55. A knob's own push-button byte was read as FUNC
- **Unit:** Analog Rytm MKII, OS 1.74 (Modwerk, Improved Machine Browser build MBC2), 2026-11-08
- **Seen:** FUNC + knob turn in the machine list behaved like a plain turn.
- **Cause (found from the tester's unit report, then the code):** the module took byte +20 of the encoder event as FUNC; that byte is set while the knob's own push-button is held.
- **Fix:** build MBC3 reads FUNC from the stock key table.
- **Status:** fixed; MBC3 passed on the unit.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-rytm-modtests}
- **Rule:** C10
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#modwerk-rytm-modules-and-stock-behaviour-os-174-2026-11-10-modwerk-rytm-modtests)

### I57. A demand-loader soak froze an Octatrack MKII
- **Unit:** Octatrack MKII, OS 1.40C (octabam images OCTABAMS4 and OCTABAMS5, both with STEM REC), 2026-11-08/09
- **Seen:** 8 Nov: the DSP frame count stopped in 3 of 19 effect switches during play; panel and MIDI still answered, a power cycle was needed. 9 Nov: OCTABAMS5 froze once in 118 switches with panel, audio and USB all stopped.
- **Cause (open; found by a scripted program-change soak with the load meter and loader diagnostics polled over USB):** the demand loader's BASE/MODULATION transition is the larger factor (only the loader changed between the two images, and the rate fell from about 1 in 6 to 1 in 118); STEM REC and its 18 MiB reserve are not cleared. Candidate for the total freeze: two waits in the frame interrupt with no time limit (the loader's wait before each host word, and stock's spin until the DSP takes the frame's host command).
- **Fix:** partial (one copy per load). Since 2026-12-22 DLCOPY copies 64 code words a frame and publishes the effect after the last slice (a whole MODULATION block in one frame had taken about 40 % of core B's frame); the reverb guard reads the code's span instead of BOUND. {octabam-1223}
- **Status:** sliced copy in octabam main (2026-12-22); the gates run one core and cannot see the stall, so open on the unit (HYPOTHESES H22).
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-failures} {octabam-dl}
- **Rule:** A51, A29 (the soak script appends each reading as it reads it, so a freeze still leaves the record)
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-and-octamax-findings-2026-11-10)

### I58. A wavetable machine clicked on every note
- **Unit:** Octatrack MKII, OS 1.40C (octabam WAVE as a ColdFire machine, builds W1-W5), 2026-11-07
- **Seen:** a click on every note.
- **Cause (heard on the unit, then traced under the port):** the DSP's AMP envelope restarts from zero at every trig START; with any ATK above 0 a sound that keeps playing across trigs drops to silence and fades back in.
- **Fix:** hold the DSP at ATK 0 / HOLD INF / REL INF and shape AMP in the machine, as SYNTH MACHINE does (W5).
- **Status:** fixed from W5. The module README still says "not flashed" (CONFLICTS O22).
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` {octabam-wavecf}
- **Rule:** C4
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-and-octamax-findings-2026-11-10)

### I59. Patch state inside a stock task's buffer silenced tracks
- **Unit:** Octatrack MKII, OS 1.40C (OCTAMAX up to 2g), fixed 2026-11-09
- **Seen:** tracks went silent or sounded wrong, scene A showed nothing selected after a pattern change, once `EXCEPTION VEC:03` at the stock key dispatcher's return. Not reproducible on demand.
- **Cause (read from the code):** patch state at `0x80006a00-0x80007000` lay inside the work buffer of the stock audio-analysis task (`0x80006964-0x80007574`). The crash is not proven to come from this.
- **Fix:** OCTAMAX_2h keeps all patch state in DDR; the build refuses any operand that points into the buffer.
- **Status:** fixed, confirmed on the unit 2026-11-09; the crash cause stays open.
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {octamax-notes}
- **Rule:** A43 (data scratch as well as code), A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-and-octamax-findings-2026-11-10)

### I60. A long copy with interrupts masked clicked on every reload
- **Unit:** Octatrack MKI (KYOTI V1.7 work build, RELOAD_FROM_PROJECT), 2026-11-09
- **Seen:** a click on every [PTN] + [BANK] + trig reload.
- **Cause (found from the user's report):** a 43 KB pattern copy ran with interrupts masked and held off the audio frame.
- **Fix:** copy with interrupts on and publish only the slices that changed. Also fixed in the same round: reloading the current pattern while another was cued let the cued one land anyway.
- **Status:** fixed, confirmed on the unit.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {kyoti-reload}
- **Rule:** A34
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-and-octamax-findings-2026-11-10)

### I62. A safe-boot trial crashed every boot
- **Unit:** Syntakt, OS 1.41 (Synfact core-st 1.7), 2026-11-09
- **Seen:** after the first bank was written and the unit restarted, `EXCEPTION DK0094 V03` (address error) at every startup.
- **Cause (from the exception screen's words, then the code):** the boot's eMMC accessor table had no write function, so marking the bank TRYING called address 0; the record never changed, so every boot retried the same bank. The unit tests had replaced exactly this piece with doubles.
- **Fix:** core 1.7.1 adds the write function, storage fails closed on a table without one, and an end-to-end test through the production loader reproduces the crash.
- **Status:** fixed in code; the physical rollback test is pending, and the recovery steps used are not stated.
- **Fix checked:** source
- **Severity:** no-boot
- **Evidence:** `[hw]` {synfact-safeboot}
- **Rule:** C8
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-core-and-smz4-banks-os-141-2026-11-10-synfact-core-synfact-safeboot)

### I63. A mod's memory window broke the BASE/WDTH filter
- **Unit:** Syntakt, OS 1.41 (Synfact core up to 1.7.1)
- **Seen:** moving BASE gave artifacts and some tracks went silent.
- **Cause (shown in the emulator):** the stock base-width filter reads Q31 poles from a 508-entry table with a zero tail and indexes up to 1023; Synfact's companion window sat in that tail, so BASE+WDTH of 128 or more read code as poles.
- **Fix:** core 1.7.2 bounds the index to 508.
- **Status:** fixed, confirmed on the unit.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {synfact-core}
- **Rule:** A43 (zero bytes in an image can be data stock reads)
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-core-and-smz4-banks-os-141-2026-11-10-synfact-core-synfact-safeboot)

### I64. A chorus running from DDR overloaded the Syntakt's MAIN CPU
- **Unit:** Syntakt, OS 1.41 (Synfact chorus 0.1)
- **Seen:** MAIN at 100 % and the sound broke up.
- **Cause (measured on the unit):** all chorus code ran from DDR; about 5.4 KB of code was fetched per block.
- **Fix:** 0.2 moved the hot code and kernels into MAIN SRAM (0.2 KB fetched per block).
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[hw]` {synfact-chorus}
- **Rule:** A34
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-core-and-smz4-banks-os-141-2026-11-10-synfact-core-synfact-safeboot)

### I65. A machine kind past the end of a label table froze Digitone II units
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.44), 2026-11-07/08
- **Seen:** the unit froze on MACHINE SEL > BOUNCE, and at every power-on of a project holding a BOUNCE track.
- **Cause (from a user's freeze report, then traced):** the label lookup picked the Monomachine label table by range; BOUNCE (kind 13) read past its end and walked address `0xEE` as a list. The emulator reads low memory as zeros, which hid it (I66 has the gate side).
- **Fix:** one explicit test per machine kind, a `machines` gate step, and a trap on any non-stock read below `0x40000000` in every emulator step (v0.45). Recovery used: FUNC at power-on, TRIG 2 (EMPTY RESET; the +Drive is kept), then flash v0.45.
- **Status:** fixed; v0.44 withdrawn. The v0.45 notes name only the gate as the check: it now starts the emulated unit with every added machine on the tracks and picks each one through MACHINE SEL; they report no run of the fix on a unit {dn2mk2-v045} (checked 2026-12-14).
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` {dn2mk2-v045}
- **Rule:** A53
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#dn2mk2-findings-v045-v048-os-111-2026-11-11)

### I69. A mod took stock's USB DISK MODE pause for a DSP stall and kept the audio off
- **Unit:** Octatrack MKI and MKII, OS 1.40C (Modwerk beta base; finding 72, several testers' units), late Oct to 2026-11-10
- **Seen:** after walking PROJECT > SYSTEM into USB DISK MODE (or OS UPGRADE) and backing out, the unit stayed silent until a power cycle; the base's records said the DSPs had stopped.
- **Cause:** stock pauses the DSP while USB DISK MODE is open. The base's stall watch read that pause as a stalled DSP, and its recovery held the audio stopped. It was never reproduced on a stock unit.
- **Fix:** the base tells that pause from a stall (2026-11-10); on the owner's MKII the walk, about 10 s in the mode, NO and PLAY now plays.
- **Status:** fixed on the live base; a flashed base, file copies in the mode and an OS upgrade from the card not yet tested.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-ot-unit-1110}
- **Rule:** C12
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I68. Spring-reverb builds lost their sound on a Digitone II; no cause found offline
- **Unit:** Digitone II, OS 1.12 (naturarum's Digiwerk / dn2-cfw, spring builds EFES and EEES), 2026-11-04 to 11-08
- **Seen:** EFES locked three times on Digiwerk 0.4 (twice in a short session, once after about 50 minutes; no sound on PLAY, the synths silent), always on USB MULTI/MIDI. EEES, the spring alone, stopped the sound for good one or two minutes after a pattern stop and in OS UPGRADE. A build with a -240 dB floor in the spring was silent from power-on. CFTE without the spring ran an hour and 30 minutes on the same USB mode without a lock.
- **Cause:** not found. An offline search ruled out illegal instructions and accesses, parity, FP exceptions, the stack, Elektron's code, timing in digikit's coupled emulator, and digikit's SHARC+ silicon rules (checked on every build, no hit). The one lead: the spring's output is exactly 0 from 1.4 s into FX kill and 78 s after a stop, as at both unit stops [inferred].
- **Fix:** the spring is shelved; its six builds stay withdrawn. The author stopped blind device tests. The next test build (EEEM, a light morphing reverb in the reverb slot) sends the stock DSP's idle parks to a fault tone whose pitch names the fault (1500 Hz illegal instruction, 3000 Hz parity, 6000 Hz emulation or default handler, 1500 + 6000 Hz abort or stack check; a ~750 Hz buzz or silence is a hang).
- **Update 2027-01-02:** Digiwerk 0.7.0 (2026-12-29) brought a hand-written version of the spring back. It is not known what stopped the old one. {dn2-cfw-s0102}
- **Status:** open for the old builds, which stay withdrawn; the rewritten spring ships since 0.7.0
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-cfw-sp02} {dn2-cfw-mr03} {dn2-cfw-s0102}
- **Rule:** A16
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I71. A DSP load guard dropped a sample voice block after block
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.47, a user's unit), reported 2026-11-10
- **Seen:** with a SID voice and three PERC tracks playing, an ONESHOT kick sounded crunchy at about 85 % DSP load.
- **Cause (from the report and the guard's code):** the frame-time guard left the sample voice out when a block ran short of time, and because a sample voice is retried in every block it came and went block by block instead of stopping.
- **Fix:** planned for v0.49: render the sample voices first, so time runs out on the heavy synth voices, and keep a dropped sample voice stopped until its next note, as PERC voices already are.
- **Status:** fix built in v0.49 (2026-11-11): the guard gives the sample voices their time first and keeps a dropped one stopped until its next note; not verified at the unit's real load.
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` (user report) {dn2mk2-v048} {dn2mk2-v049}
- **Rule:** A44
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#dn2mk2-findings-v045-v048-os-111-2026-11-11)

### I72. A drum machine mod played silent hits after power-up and misread stock's voice start
- **Unit:** Octatrack MKII, OS 1.40C (octabam's DRUMMER by djib, the author's unit, images 44-46), 2026-11-05/06
- **Seen:** the machine, its kit window and AUTO kit worked, but hits stayed silent until the machine was chosen again or the track's audio editor was touched; retrigs did not run.
- **Cause (found under octabam's emulator after the unit test):** the hit level was scaled from a base read only when a restore bit at `0x80001538` was clear, and on the unit that bit can be set at power-up, so the base stayed 0. Separately, the mod's wrapper of the FLEX voice start passed two arguments where stock's routine `0x4000f450(track, slot, flags)` takes three, so stock read a word of the wrapper's stack.
- **Fix:** the base is now the lane's VOL; the wrapper forwards all three arguments, and stock's retrigs run.
- **Status:** fixed; later images (to 78, 2026-11-09) ran on the author's MKII.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {octabam-drummer}
- **Rule:** G8, C10
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-findings-2026-11-11)

### I73. An old project stopped all sound on a sample-machine mod
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.48, a user's unit), reported 2026-11-11
- **Seen:** a project saved on an earlier build played a STRETCH track once, briefly; then every track went silent until a reboot. A new project on the same build did not show it.
- **Cause:** unknown. The author's sampler model plays STRETCH, REPITCH and ONESHOT cleanly with odd stored STRT/LEN words (old 127, 120.00, out of range), so the stored data of the old project is the main suspect; not reproduced.
- **Fix:** none yet. The author plans two gate steps: projects saved on earlier builds played in the coupled emulator, and every stored control word driven through the DSP code.
- **Status:** open (2026-11-12).
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` (user report, not reproduced) {dn2mk2-v049}
- **Rule:** C9
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#dn2mk2-v049-flex-os-111-2026-11-11-dn2mk2-v049)

### I74. Filter builds overloaded the DSP and broke USB audio
- **Unit:** Digitone II (armio's dn2-dt2-firmware-research, the owner's unit), unpublished builds R023 and R024, early November 2026
- **Seen:** USB audio was reported broken on the two SEM-filter builds, which overloaded the DSP.
- **Cause (the project's own model, not measured):** the right-hand effects chain was duplicated and ran for every voice. With it gated to sampler voices (R025), the model predicts about 81.7 % of the audio block with 16 voices; it leaves out interrupts, cache, DMA and USB.
- **Fix:** R025 runs the right effects chain only for sampler voices; R027 keeps that.
- **Status:** the owner reports R025's audio working, but USB audio has not been checked since R024; the project tells USB-audio users to stay on R012.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (owner report, no timing capture) {armio-r027}
- **Rule:** A16, A37
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I75. Removing a synth module that tracks still used left the loader stuck in recovery
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk beta base with SYNTIZ 0.1.0-experimental, the owner's unit), 2026-11-09 and 2026-11-11
- **Seen:** an Undo of the module install while tracks used SYNTIZ ended in the loader's `needs-recovery` state. The unit stayed in recovery, and the loader's own `recover` was refused even after the tracks were set back to STATIC.
- **Cause:** not traced in the source; the module's README now says to remove it only while no track in the Part uses it.
- **Fix:** a power cycle brought the unit back.
- **Status:** open; documented as a usage rule. A similar case on 2026-11-14: after FLEX tracks played through FM Synth 0.1.2's wrapper in a 16-module set, a rollback was refused as needs-recovery although no track named a module machine; a power cycle was needed again {modwerk-1114}.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-syntiz}
- **Rule:** A54
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-and-octabam-findings-2026-11-12)

### I77. Knob assignments a mod kept in a kit's spare bytes were lost at power-on
- **Unit:** Digitakt (mk1), OS 1.53/1.54 (Modwerk's Digi Perform 0.1.2 and 0.1.3), 2026-11-11
- **Seen:** after SAVE PROJECT and a power cycle the mod's knob assignments were gone; LOAD PROJECT brought them back.
- **Cause (shown in the emulator):** after SAVE PROJECT, a cold boot came back with the sound records' spare bytes cleared, and a stock parameter written straight into the kit was lost too; LOAD PROJECT kept both. So the cold-boot path restores from another copy than the saved project file.
- **Fix:** 0.1.4 (2026-11-13) also writes the data into the working image (`0x406490e8` on 1.54, `0x406480e8` on 1.53), which the unit saves at power-off; the author confirmed on a unit (OS 1.53) that assignments survive a power cycle.
- **Status:** fixed. The author reported on a unit that assignments survive a power cycle (build 014b, and build 5.0f on OS 1.53), as `TESTING.md` section "Power cycle (0.1.4)" records {modwerk-digiperform} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-digiperform}
- **Rule:** E5, C9
- **Fact:** [devices/digitakt.md](devices/digitakt.md#modwerk-digi-perform-os-153154-2026-11-11-modwerk-digiperform)

### I78. The first PLAY after power-on started a track's recorder
- **Unit:** Octatrack MKII, OS 1.40C (octabam rig image 41 with djib's FREE LOOP), 2026-11-05
- **Seen:** in MIDI mode, the first PLAY after power-on started T1's recorder while T1 was idle. A double STOP before PLAY prevented it.
- **Cause (inferred, not traced):** a quantized REC start left staged at `0x800018be`/`0x800018de` (the QREC branch of REC_POST `0x40005178`). Whether stock alone does this is unclear.
- **Fix:** FREE LOOP's `stray_guard` stops such a recording; not seen on images 42-43.
- **Status:** guarded, cause open at the source. `FAILURE_MODES.md` reports the stray recording gone on rig images 42-43 with the guard {octabam-freeloop} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (cause `[?]`) {octabam-freeloop}
- **Rule:** A40, G8
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-and-octabam-findings-2026-11-12)

### I79. Three FM Synth tracks beside a busy pattern froze an Octatrack
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk development base, the owner's unit), 2026-11-12
- **Seen:** three tracks of FM Synth 0.1.2, a machine rendered on the ColdFire, beside a busy eight-track pattern froze the unit.
- **Cause:** the CPU-rendered machines were not counted against any budget, so nothing stopped the load from passing the frame (measured by the fix, not traced further).
- **Fix:** the base prices each CPU machine, refuses a pick over the limit (CPU FULL) and drops voices at the frame guard; the same set then played on a development build. A busy project may now drop FM Synth notes.
- **Status:** fixed on a development build; the release base was not run on a unit.
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1112}
- **Rule:** A25, A34
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-and-octabam-findings-2026-11-12)

### I80. A USB mode take-over left a Digitakt II off the bus until a power cycle
- **Unit:** Digitakt II, OS 1.17 (digikit's Fast USB, core/usb-bulk take-over from USB AUDIO/MIDI to USB MIDI and back), 2026-11-12 and 2026-11-13; a Mac host
- **Seen:** in a loop of take-overs and releases, cycles 1-4 were clean (the host saw the device leave and come back within about 1.5 s). In cycle 5 the host saw no disconnect after TAKEOVER, the device answered nothing at its USB address, and a cable replug did not bring it back; only a power cycle did. With a fix (below) cycles 1-10 were clean and cycle 11 failed the same way, again on TAKEOVER, never on RELEASE. Separately, after about 15 quick take-overs on a Digitone II the host's MIDI connection went stale while the unit was fine; a replug cured that one.
- **Cause (static reading, none proven):** the stock mode switch stops the controller with no lock; most likely the detach never reached the line (the controller stopped while the external ULPI PHY was suspended or busy), or the PHY was left in a state the stock restart does not undo. The stock firmware writes no PHY register itself.
- **Fix:** digikit holds the restart for 2 s, parks the PHY's line (function control through ULPI_VIEWPORT) while the controller is stopped and spaces switches at least 3.5 s apart. That made the failure rarer, not absent, so the take-over is off by default since 2026-11-13; with USB CONFIG set to USB MIDI (no switch) the fast transfer was fully reliable.
- **Later (2026-11-14):** over longer runs failures also came on release; the line stayed at SE0 and after a controller reset VBUS-valid read 0. The USB clock comes from the ULPI PHY, so a PHY link that dies at the stop freezes the controller's USB side; why the stop kills it is open. Parking the PHY made failures about ten times more frequent (1 in 15 against 1 in 76 to 1 in 200), and neither the stock controller reset nor a stop/hold/restart revives it. digikit deleted the take-over and now adds a bulk OUT endpoint to USB AUDIO/MIDI at boot, with no mode switch (ran on a DT2 and a DN2, 2026-11-13).
- **Status:** avoided (take-over deleted); cause open. The replacement ran on hardware once: the bulk OUT endpoint took 200 MB at 28 MB/s while audio played, with no mode switch (finding 123) {digikit-f123-bulk} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (cause `[?]`) {digikit-f123-hw} {digikit-f123-bulk}
- **Rule:** A55
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#usb-take-over-failures-and-card-speed-digikit-2026-11-13-digikit-f123-hw-digikit-f126)

### I81. Released notes that never ended raised a Digitakt's audio load and made the UI lag
- **Unit:** Digitakt (mk1), OS 1.54 (Digi CMI 0.25, elekloader core 4.3), 2026-11-12
- **Seen:** the mod's own CPU meter read 86 % after boot and 94 % after playing, with every note silent; the UI lagged on every page.
- **Cause (shown in digiemu):** 0.25 gave each new MIDI note a free voice, so released notes piled up on all eight voices, and each kept looping silently for good: the envelope value it read (`fw_amp_env`, in fact the filter envelope, S20) settles near -135 dB, so the voice was never switched off. digiemu counted only about 1 % more render instructions for the pile-up; the extra 8 % on the unit is likely memory and cache traffic of six streaming samples, which the emulator does not model.
- **Fix:** 0.26 ended a released voice below -72 dB of that value, which cut sounding notes and was withdrawn (I89); 0.30 switches a voice off by the real amp envelope (below -90 dB for 64 blocks). Not yet re-checked on the unit.
- **Status:** fixed in the emulator; unit re-test open.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (load and lag) / `[emu]` (cause) {digicmi-026} {digicmi-037}
- **Rule:** A34, A59
- **Fact:** [devices/digitakt.md](devices/digitakt.md#digi-cmi-on-the-unit-os-154-2026-11-12-digicmi-026)

### I82. A frame interrupt entering about 150 µs late stopped an Octatrack's DSP frame exchange
- **Unit:** Octatrack MKII, OS 1.40C (octabam builds and an octabam control image, a computer recording the USB audio), 2026-11-12
- **Seen:** at the first START after boot, or at a program change, the sequencer held step 1 and the DSP stopped taking frames while panel and USB still answered; a power cycle cleared it. With a USB capture open, 5 of 8 first STARTs stalled (4 or 20 channels alike) and 1 in 27 program changes; without a capture, 0 of 13 first STARTs and 0 of 64 program changes.
- **Cause (measured timing, DSP side inferred):** at START and at a program change one frame interrupt runs 475-585 µs (a frame is 362.8 µs), so the next one enters late. A log of entry times showed: 128-149 µs late, the unit catches up; 155-223 µs late, it skips one frame and runs on; both stalls entered 149 and 155 µs late. A USB capture adds 25-30 µs to the START frame and moved it onto that boundary; adding 60 µs to every frame interrupt without a capture moved it past and caused no stall. Inferred: the ColdFire's transfer chain is still sending when the DSP starts its next frame.
- **Fix:** octabam's FRAME GUARD holds an entry 110-190 µs late until it is 190 µs late, so the DSP skips one frame cleanly; with it 32 first STARTs and 192 program changes ran without a stall at 20 channels. A first version mis-reduced the lateness after a skip and still stalled in a long program-change soak; corrected 2026-11-13. Not measured: what the skipped frame does to sounding audio; an MKI.
- **Status:** guarded; on a test image with extra load, 7 of 16 STARTs froze the whole unit 8.2 s later (not seen on shipping images, open). 2026-12-22: on a heavy project recording over USB about 40 late entries in a row still froze playback, because the guard\'s frame was 0.5 µs too long and read lateness about 20 µs low; TGRID is now 0.1 µs over a frame (gate `verify_frame_guard`) {octabam-1223}.
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (timing) / `[?]` (DSP-side mechanism) {octabam-frameguard}
- **Rule:** A56
- **Fact:** [devices/octatrack.md](devices/octatrack.md#frame-interrupt-timing-and-midi-scenes-octabam-2026-11-13-octabam-frameguard)

### I83. Reading the CF card from a mod's UI tick froze an Octatrack
- **Unit:** Octatrack MKII, OS 1.40C with the Modwerk base and the AERIA module (v31), 2026-11-11
- **Seen:** starting a video screensaver that streamed a file from the card stopped the audio frames (the base logged a stall); the unit dropped off USB and needed a power cycle.
- **Cause (from the log, the author's own diagnosis):** the player read the card from AERIA's UI tick; stock does its card work in its own card task.
- **Fix:** v32 switched the player off (plan: read in the card task, or preload the file into RAM); starting the screensaver no longer stalls.
- **Status:** worked around. The author checked on the unit that starting the screensaver on v32 leaves the audio running with no new stall (`docs/LOG.md`, entry 84) {aeria-log} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (freeze) / `[?]` (mechanism) {aeria-log}
- **Rule:** A57
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I85. A delay effect left the next effect in its DSP slot silent
- **Unit:** Octatrack MKII, AERIA OS builds of 2026-11-13
- **Seen:** loading TAPE or BBD on core 1 into a slot that had just held PT2399 silenced the output for good while the DSP still answered; step tests had checked only that the DSP answered.
- **Cause (not found):** moving PT2399 to another block of core 1's X memory (`X:$2000`) stopped it.
- **Fix:** a build that survived 12 rounds of the trigger and 30 random swaps; PT2399 shares memory with BBD, HAIL and AURORA, so those pairs are refused; BBD removed in v0.9.3.
- **Status:** worked around; cause `[?]`. The fixed build was checked on the unit on 2026-11-13: 12 rounds of the trigger, 4 of the first crash sequence and 30 random swaps {aeria-changelog} (audit 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {aeria-log} {aeria-changelog}
- **Rule:** A58
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I86. An own engine filled the output half that was about to play: late samples on the analog outputs only
- **Unit:** Octatrack MKII, AERIA OS, 2026-11-12
- **Seen:** a rasp on the analog outputs: at 35 % DSP load 3 samples in every 16 left main, cue and phones 32 samples late. USB recordings were clean because they are tapped earlier. Found with white noise through a loopback cable.
- **Cause (found on the unit):** the engine wrote into the half of its output DMA buffer that was about to play.
- **Fix:** the engine fills the other half; noise through the loop then arrived with one delay at all 16 positions.
- **Status:** fixed. The fix was flashed and measured on the unit: white noise through the cable loop arrived with one delay at all 16 positions (`docs/LOG.md`) {aeria-log} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {aeria-log}
- **Rule:** A58
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I87. FLEX played the track's buffer on every trig, ignoring BUF locks
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.52 (a tester's unit), reported 2026-11-12/13
- **Seen:** a trig with BUF locked to another buffer played the track's BUF; FLEX REC's PAGE moved the screen's page while the green page LED stayed where stock had it (photos).
- **Cause (from the reports, then reproduced in the gate):** the BUF lock never reached the voice; the page LEDs were never claimed because FLEX REC turns its own page without passing PAGE to stock.
- **Fix:** v0.53: a locked step's voice gets the locked buffer, and FLEX REC lights page LEDs 42-49 in stock's scheme; new gate steps fail on the build before.
- **Status:** fixed in v0.53, gated in the emulator; unit confirmation asked of testers.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (user report) / `[emu]` (gate) {dn2mk2-v053}
- **Rule:** A19
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I88. Turned knobs did not reach the sample being previewed
- **Unit:** Model:Cycles, OS 1.13, model27 with SAMPLE (Cycles One-Shot 0.16), 2026-11-12/13
- **Seen:** with the PRESET browser open, each new preview note played the sound as it was when the cursor arrived.
- **Cause (read in OS 1.13):** the OS copies the browser's sound into its own preview buffer (two take turns), and preview notes read that copy, not the sound the mod handed out.
- **Fix:** One-Shot 0.17 writes the track's knobs (not the key) into the buffer that holds the copy on each tick.
- **Status:** fixed; flashed on the unit 2026-11-13.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {model27-sample017}
- **Rule:** A64
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I89. A voice switch-off keyed to the filter envelope cut sounding notes on a Digitakt
- **Unit:** Digitakt (mk1), OS 1.54 (Digi CMI 0.26, elekloader core 4.3), 2026-11-12
- **Seen:** with a long release, a key held for a while and then released stopped dead, with SUS and with HOLD.
- **Cause (measured in digiemu, then found by disassembly):** 0.26 ended a released voice when the core export `fw_amp_env` fell below -72 dB, but that value is the filter envelope; it fell to -135 dB while the output stayed constant (S20).
- **Fix:** 0.28 removed the switch-off; 0.30 switches a voice off only after the real amp envelope (`0x4199ed64 + 8v`) stays below -90 dB for 64 blocks.
- **Status:** fixed in the emulator; unit re-test open.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (dead stops) / `[emu]` (cause and fix) {digicmi-037}
- **Rule:** A59
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I90. A Digitakt froze when a mod's engine was switched while notes sounded
- **Unit:** Digitakt (mk1), OS 1.54 (Digi CMI 0.30), 2026-11-13
- **Seen:** the unit froze when ENG was switched (sample to time synth or back) with notes sounding.
- **Cause (not confirmed; not reproduced in digiemu, which does not run in real time):** likely audio overload; the meter already reads 85-94 % and the time synth cost about 1,160 instructions per voice per block.
- **Fix:** 0.31 cut the time synth's cost by about a third.
- **Status:** open; not re-tested on the unit.
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` (freeze) / `[?]` (cause) {digicmi-037}
- **Rule:** A34, A44
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I91. A per-sample division made a Digitakt's UI crawl
- **Unit:** Digitakt (mk1), OS 1.54 (Digi CMI 0.31), 2026-11-13
- **Seen:** with RETRO on the UI slowed right down while playing, in both engines.
- **Cause (from the code):** a remainder (`rems.l`, about 20-35 cycles) on every output sample of every voice; digiemu's instruction profile counted each as one instruction.
- **Fix:** 0.32 truncates once per held value and skips voices that are off (divisions from about 48 to 16 per voice per block).
- **Status:** fixed in the emulator; unit re-test open.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (lag) / `[emu]` (fix) {digicmi-037}
- **Rule:** A34
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I92. A release path passed every emulator test but stopped notes dead in the mode the user played
- **Unit:** Digitakt (mk1), OS 1.54 (Digi CMI 0.34), 2026-11-13
- **Seen:** with SUS, a held MIDI note stopped dead on release.
- **Cause (reproduced in digiemu once tested in ping-pong):** the voice's end flag (voice + `0x29`) stays set in ping-pong, so on release the gain stage ramped to 0 while the playhead ran on; earlier tests used FWD.L and checked only the playhead.
- **Fix:** 0.36 clears the flag when the voice leaves the loop.
- **Status:** fixed in the emulator; unit re-test open.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (seen) / `[emu]` (cause) {digicmi-037}
- **Rule:** A59, A31
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I93. A recorder mod's startup reservation blocked project load and save on a Digitakt II
- **Unit:** Digitakt II, OS 1.16 (dt2-machine-lab combined Sketch + Capicola + ARP build), reported 2026-11-04
- **Seen:** right after power-on, before any recording, project load and save failed.
- **Cause (reproduced on the guard instructions in the emulator):** the buffer setup at startup set the reservation ownership flag even with no audio, and both project entry guards refuse while it is set.
- **Fix:** a candidate that leaves the buffer keys out of the pool during save, rebuilds empty reservations after load, and lets stock's recovery save to slot 128 through.
- **Status:** fixed in a coupled emulator run; not on a unit.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (user report) / `[emu]` (cause and fix) {dt2-lab-sketch}
- **Rule:** C9
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I94. An OS 1.17 rebuild of a recorder mod hid its buffers in a project saved with its OS 1.16 version
- **Unit:** Digitakt II, OS 1.17 (dt2-machine-lab Sketch trial R1), 2026-11-12
- **Seen:** SONG opened SKETCH, but the buffer entries were unavailable in a project used before with the OS 1.16 Sketch; a new project worked.
- **Cause (from the source; the project file was not inspected):** the 1.16 version can leave identity markers in sample rows H124-H127; R1 needs them empty and hides the buffers when the reservation fails.
- **Fix:** none yet; use a new project.
- **Status:** open.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (user report) / `[?]` (cause) {dt2-lab-sketch}
- **Rule:** C9, E3
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I95. One byte a mod stored made stock drop a whole Octatrack bank at restart
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk VECTOR 0.2.5-0.3.1, the owner's unit, 2026-11-13 (after a user report)
- **Seen:** after saving and a restart all eight tracks read STATIC with no trigs and default FX; a second restart brought the bank back with the byte reset to 00.
- **Cause (reproduced in ot_emu with stock's check, then on the unit):** VECTOR packed SPAN into a byte's top bits, so SPAN 8-12 stored 0x80 or more; stock's Part check counts that as bad, and at boot the battery restore runs before the base has its modules back, so VECTOR's wrapper around the check did not apply (SB22).
- **Fix:** 0.3.2 moves SPAN's top bit to a free bit of the next byte and rewrites old bytes; the bank stayed intact on restart.
- **Status:** fixed; a power cycle on the flashed base not tested.
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-vector}
- **Rule:** A60, E3
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I96. Every effect pick was refused with NO ROOM after a restart
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk base, 20 modules), three starts, 2026-11-12
- **Seen:** Tape Echo on T4 FX2 was refused although it needs no delay buffer; removing and re-adding Air Chorus on T5 cleared it.
- **Cause (from the code, not read on the unit):** a restore makes all modules live in one pass and the board binds Sidechain's key-bus slot on a later tick, so Air Chorus's buffer took the block before the key bus was counted and every later pick failed.
- **Fix:** the base counts live controllers that no slot holds yet; host-tested only.
- **Status:** fixed in source; not run on a unit.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (seen) / `[doc]` (cause) {modwerk-ot-noroom}
- **Rule:** G8
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I97. Four software drum voices overran an Analog Rytm's audio block
- **Unit:** Analog Rytm MKII, OS 1.74 (Modwerk BD ANALOG rig builds), 2026-11-05..11
- **Seen:** 909 voices hit together every 125 ms: four gave sample jumps locked to one place in the block, six lost hits and 6 dB of level; once the USB audio stream then delivered only zeros until a replug.
- **Cause (measured on the unit):** the stock block already takes about two thirds of its time, and the unit costs about three times the emulator's instruction count (EMAC latency, cache refills).
- **Fix:** voices hand-scheduled in assembly; BD ANALOG offered on three tracks only.
- **Status:** limited by design.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-rytm-analogbd}
- **Rule:** A34
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I99. The first note after a RAM load was near silent on a Rytm
- **Unit:** Analog Rytm MKII, OS 1.74 (Modwerk development base, with and without Improved AMP), 2026-11-11
- **Seen:** about -62 dBFS instead of -12.4 dBFS in 7 of 12 boots with the module and 3 of 11 without; the amp envelope ran on time but the sample did not sound.
- **Cause (unknown):** a boot from flash was not tried.
- **Fix:** waiting 3 s before the first note (0 of 7).
- **Status:** open.
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-rytm-amp}
- **Rule:** A40
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I101. SRC labels read ERR with Digi Perform beside CC Names
- **Unit:** Digitakt (mk1), OS 1.53/1.54 (Digi Perform 0.1.3 and the author's 5.0e build), 2026-11-13
- **Seen:** SRC labels read ERR.
- **Cause (from the code):** CC Names' hook at `0x40030daa` reads d2; Digi Perform called that site as plain C with d2 unset.
- **Fix:** 0.1.4 sets d2 and a4 as stock's caller does; checked in the emulator.
- **Status:** fixed.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-digiperform}
- **Rule:** A62
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I104. A development core put its module binder in boot storage that startup wipes
- **Unit:** Syntakt, OS 1.41 (Synfact development core "1.8.1", withdrawn; not the released core 1.8.1), 2026-11-12
- **Seen:** after loading the core and bank and restarting, startup stopped with exception V04 at `0x40347BC2` (return address `0x46006410`).
- **Cause (read from the code, then reproduced in the emulator):** to free room in the resident reserve, the module binder had been moved into the storage appended after the MAIN image. Startup clears and reuses that storage once the resident copy is done, so the call from the machine loader jumped into wiped memory. The opcode audit and host tests passed because neither modelled the clearing, and the test fixtures filled the event lists directly instead of calling the binder.
- **Fix:** core 1.8.1.1 puts the binder and dispatcher back in resident memory; the builder now refuses startup entries that are not resident, and a new emulator test clears the appended storage and reproduces the exception at the same address as a negative control. 1.8.1.1 boots and plays on the unit. A failed bank may stay marked TRYING, so send it again and check the versions in System Info.
- **Status:** fixed. The owner confirmed that core 1.8.1.1 boots and plays correctly (`docs/IDLE-MAIN-PERFORMANCE.md`) {synfact-main-opt} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {synfact-main-opt}
- **Rule:** A42, C8
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I105. Module picks accepted while stopped stalled the DSP once the unit played
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk development base, 29 modules, the owner's unit), 2026-11-13
- **Seen:** Euclid, Mini Verb, LOFI2 and Tape Echo were accepted while the unit was stopped at about 70 % CPU; playing then reached 95-97 %, and after about 12 s the DSP frames stopped (stall record after a 473 µs frame interrupt).
- **Cause (measured on the unit):** the busy-unit guard judged the stopped load, which is 15-25 points below the playing load, and did not count the picked machine's own cost.
- **Fix:** the guard now adds the machine's price and judges a stopped unit by its last playing load ("WAS BUSY PLAYING").
- **Status:** fixed. The new guard ran on the owner's MKII on 2026-11-13: after playing at 93 % and stopping, picks were refused with CPU FULL / WAS BUSY PLAYING (`docs/verification/2026-11-13-cpu-guard-panel-lag.md`) {modwerk-1114} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1114}
- **Rule:** A65
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I107. An Octatrack left USB during a USB Audio recording on a module trial
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk development base with Amiga 0.2.0, the owner's unit), 2026-11-13
- **Seen:** 231 s into a timed RAM trial with a USB Audio recording running, the unit dropped off USB and did not come back; no crash or stall record was written. Amiga 0.1.0 once did the same while recording.
- **Cause:** unknown (the module, the recording or the development base); six recordings on 2026-11-14 ended normally.
- **Fix:** none yet.
- **Status:** open.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1114}
- **Rule:** C11
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I108. A demand load during play stalled an Octatrack's DSP until the copy moved to the frame's end
- **Unit:** Octatrack MKII, OS 1.40C (octabam, 11 test images with FRAME GUARD and a 20-channel USB capture), 2026-11-12..15
- **Seen:** a program change to a demand effect that was not loaded (SPECTRUM, SIDECHAIN_COMPRESSOR) stopped the audio in about two runs of three; panel and USB still answered, and a power cycle cleared it.
- **Cause (partly found on the unit):** DSP core B reached P:`$268` in its first track and stopped, and core A waited at P:`$a3` for good. Frame overrun, the copy alone, its destination, the stack and a stale X word were ruled out; the mechanism is unknown (the emulator port runs one core and cannot show it).
- **Fix:** the loader's copy (DLCOPY) moved from the frame head (P:`0x76`) to the frame end (P:`0x342`); 12 of 12 runs with 251 loads were clean on 2026-11-15.
- **Status:** fixed for this case; one stall without loader activity (a 564 µs program-change frame, the next entry 205 µs late) and one whole-unit freeze stay open. May explain part of I57. The fix ran on the unit: the same test image with only the moved copy, 12 runs of 12 {octabam-1115} (audit 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1115}
- **Rule:** A66, A56
- **Fact:** [devices/octatrack.md](devices/octatrack.md#findings-2026-11-1415-kyoti-reload-octabam-dlcopy-modwerk-kyoti-reload-clyps-octabam-1115-modwerk-1115)

### I109. A module restarted an Octatrack with an illegal instruction its cache still held
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk development twin with an earlier build of Amiga 0.3.0 and a base change under test), 2026-11-14
- **Seen:** about 90 s into a RAM trial the unit restarted; crash record 12 shows an illegal instruction at the first instruction of the module's sample-list function.
- **Cause (open):** the code was present in the cache but read as zeros through the uncached alias. The same package on a twin without the base change ran clean, so the base change is suspected.
- **Fix:** none yet; Amiga 0.3.0's later RAM trial rolled back clean.
- **Status:** open.
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1115}
- **Rule:** C11
- **Fact:** [devices/octatrack.md](devices/octatrack.md#findings-2026-11-1415-kyoti-reload-octabam-dlcopy-modwerk-kyoti-reload-clyps-octabam-1115-modwerk-1115)

### I110. A remote-commanded REMIX SWITCH boot stopped on the boot screen
- **Unit:** Octatrack MKII, OS 1.40C (octabam image N1 with REMOTE), 2026-11-15
- **Seen:** REMOTE's command 3 booted a `.RMX` file through REMIX SWITCH's YES path; the unit reset, showed the boot screen and did not come back on USB within 150 s. A power cycle recovered it.
- **Cause (unknown):** it was the first boot after flashing, after a project load, panel PLAY, MIDI START, two program changes, STOP and commands 1, 2 and 4. The next nine commanded boots all came back in 7-8 s, two of them after the same sequence.
- **Fix:** none; seen once.
- **Later (2026-11-20):** seen twice more on an MKII. On 2026-11-18 command 3 for `OCTABAM 05.RMX` from image N1 left the boot screen with no USB at 30 s and needed a power cycle, while the same file picked from BRAIN > REMIXES on the panel booted; later commanded boots between BUILD 05 images came back 4 of 4. On 2026-11-19 command 3 sent while BUILD 05's DSP frame count was stopped (I170) did not come back in 150 s; two earlier boots from a stalled DSP (after loader phases, I169) did. `[hw]` {octabam-1120}
- **Later (2026-11-25):** octabam's FAILURE_MODES infers from the source that REMIX SWITCH masked interrupts in the middle of the frame's DMA chain without checking that the DSP cores had parked; its quiesce step now refuses with DSP STOPPED: REBOOT when no frame arrives within 20 ms. Not yet run on a unit. `[doc]` {octabam-1125}
- **Later (2026-11-22):** commanded boots sent while the DSP was stalled mostly froze or fell back to the flashed image, which neither the boot screen nor the ring fingerprint shows (only the running image's name does); 39 commanded boots from units whose DSP was counting all came back. `[hw]` {octabam-1122}
- **Later (2026-11-27):** the boot-screen stop came again once in 170 REMIX SWITCH self-boots on an idle unit, after the switch had begun resetting the USB controller; see [I231](#i231-remix-switch-self-boots-came-back-without-usb-or-stopped-on-syncing-project-or-the-boot-screen-octabam-octatrack-mkii). `[hw]` {octabam-1127}
- **Status:** open.
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1116}
- **Rule:** A2, A40
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-remote-and-more-stock-sites-os-140c-2026-11-1416-octabam-1116)

### I111. A mod's own SysEx report cut a stock pattern dump on an Analog Rytm
- **Unit:** Analog Rytm MKII, OS 1.73 and 1.74 (Sidecar's Rytm firmware before 0.5.0), reported in the 0.5.0 notes, 2026-11-13..16
- **Seen:** FILL ended with NO ANSWER and SONG fetches needed retries; in an emulator test 2 of 8 multi-part 0x54 pattern dumps were cut by the mod's fx-in report.
- **Cause (shown in the emulator):** a stock multi-part dump releases the MIDI lock between its parts while its SysEx state at `0x413db244` stays set; the mod's try-send took the lock in such a gap and put its own message inside the dump.
- **Fix:** 0.5.0 sends only while `0x413db244` is zero, checked before the try-lock and again while holding the lock, with the wait bounded at 2 s.
- **Status:** fixed in 0.5.0 (emulator).
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[emu]` (cut and fix) / `[doc]` (symptom) {sidecar-mods-1116}
- **Rule:** F8
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#sidecar-050-and-rytm-firmware-050-mkii-os-174-2026-11-16-sidecar-0516-sidecar-mods-1116)

### I113. A previewed sample played to its end however short the key press (Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13 (model27 with SAMPLE, Cycles One-Shot 0.17), found 2026-11-15
- **Seen:** with the sequencer stopped and GATE on, a sample previewed from the browser by a TRIG key or the pad played whole, however short the press.
- **Cause (shown in the emulator, envelope run block by block):** the mod sent the note-off at once; the OS chained it with the note into one batch, and the amp envelope ignores an end that comes in the trig's own block, so with GATE on the note stayed in hold. The project's notes had claimed the preview no longer held, without a check.
- **Fix:** One-Shot 0.18 / model27 0.66 records the note and raises the voice's end flag (+0x3c) in the first block without a trig, and hooks both releases (pad `0x4001d0fc`, TRIG keys `0x40019c84`); flashed from the live page 2026-11-15: taps stay short, held keys sound until let go.
- **Status:** fixed. Release 0.66 was flashed on a Model:Cycles on 2026-11-15: taps stay short and held keys sound until let go (`notes/60-level-b2-relocator-runtime.md`) {model27-chips} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {model27-chips}
- **Rule:** A67, A31
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md#pads-preview-notes-and-the-shared-sine-model27-notes-60-and-66-main-os-113-2026-11-12-model27-preview)

### I115. ARP pages stayed blank or lost their keys after permanent mute (Syntakt)
- **Unit:** Syntakt, OS 1.41 (Synfact arp-st 1.9.1 to 1.10.3 on core 1.8.1, the owner's unit), 2026-11-15/16
- **Seen:** after FUNC + BANK mute and TRIG navigation the ARP pages were empty (1.9.1, 1.9.2), or the screen drew without the blue step keys until FUNC/TRK/BANK was pressed (1.10.2), or normal opening was blank (1.10.3); with 1.10.4 the sequence mute -> ARP -> first TRIG -> close mute -> ARP still left screen and keys absent.
- **Cause (reproduced in Unicorn with the native routines):** several, each hidden by a test double: the opening guard did not know MainScreen's six normal child views; a view pushed by the mod is composed and ticked synchronously before the push returns, so the mod's tick closed its own new view; and stock's deferred view cleanup (`0x40100ea4`) clears its pending flag after the visibility call, losing a close raised by a tick during that call, so a closed view stayed in the list and blocked ARP.
- **Fix:** ARP 1.10.4 selects its page before the push; core 1.8.2 clears the flag before the visibility call (same 18-byte window). Tests now run the native push, compose, tick and cleanup instead of stubs.
- **Status:** fixed in the emulator; the owner's panel confirmation is outstanding.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (symptoms) / `[emu]` (causes) {synfact-1117}
- **Rule:** C8
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-findings-sequencer-kit-slots-views-mixer-os-141-2026-11-1416-synfact-1117)

### I116. A step-order mod missed two readers of its state (Syntakt)
- **Unit:** Syntakt, OS 1.41 (Synfact playhead-st builds 2 and 9, the owner's unit), 2026-11-15/16
- **Seen:** build 2 played the steps backwards, but the trig LEDs' playhead still ran forwards; build 9's per-track modes came back after a project save and power cycle, but not after a power cycle without a save.
- **Cause (found on the unit, then in the code):** the trig LEDs read the step through their own accessor `0x4008b734`, not the patched sequencer sites; and a power cycle without a save restores kits from their mirror slots, which are only re-encoded when `KitActive::kitChanged` (`0x40172250`) runs after a native kit edit.
- **Fix:** build 3 patches the accessor as a fifth site; build 10 calls `kitChanged` for the playing kit after each mode change (checked in Unicorn, not yet on the unit).
- **Status:** LEDs fixed on the unit; mirrors fixed in the emulator only. 2026-11-25: Synfact core 2.9 found that the KitActive object the fix reached (`0x40a38b18 + 0x378d8`) is in pattern memory, not KitActive; the real one hangs off the application object (pointer `0x444e23f4`, KitActive at `+0x130`), so the vtable check kept the build-10 path from running. Playhead 1.3.1 on core 2.9 (host API 20) uses the real object; host and emulator only {synfact-1126}.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {synfact-1117}
- **Rule:** E5, A31
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-findings-sequencer-kit-slots-views-mixer-os-141-2026-11-1416-synfact-1117)

### I118. Card-loaded mods copied stock bytes the flashed build had already patched (Digitone mk1, Octatrack)
- **Unit:** none (digiemu, Digitone mk1 OS 1.44; ot_emu, Octatrack OS 1.40C), TELOS poc and 0.1, 2026-11-14/15
- **Seen:** on the Digitone, Tone+FX and Mutiny loaded from the store crashed the emulated unit; on the Octatrack, stock parts of the shop's DIRECT JUMP, QUANTIZER and the USB IO mods would have been wrong.
- **Cause (found in the emulators):** a loader that fills a mod's replayed stock instructions from the running OS reads the flashed core's or companions' patches instead; the OS also changes some image data before the load point (1,238 bytes on the Digitone from `0x4018fefc`; Octatrack data in `0x400b9000..0x400e2324`).
- **Fix:** the build descriptor carries a stock shadow of every range the flashed build writes (ABI 1.2), and the core keeps a copy of the OS image made before the OS runs.
- **Status:** fixed in the emulators; the Digitone poc loaded each mod kind on a unit on 2026-11-15 (OS 1.44).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[emu]` (crash) / `[hw]` (later loads) {telos-ot-1117}
- **Rule:** A69
- **Fact:** [devices/octatrack.md](devices/octatrack.md#telos-and-dspload-ot-boot-order-card-mount-run-time-dsp-code-os-140c-2026-11-1416-telos-ot-1117-elekloader-1117)

### I119. A DIRECT JUMP jump popped with SILENCE TRACKS on; the emulator's inferred fix did not help
- **Unit:** Octatrack MKI, OS 1.40C (DIRECT JUMP V7.2 standalone `140C_KDJC6`, then KYOTI with Clyps), 2026-11-14..15
- **Seen:** with CONTROL > SEQUENCER > SILENCE TRACKS on, a jump to a pattern on another Part (OT DEMO A05 -> A03) popped while a sample rang; stock's CHAIN AFTER 2 change did not. V7.2.1 (queue T8's master restart in the switch frame), whose cause was inferred in an emulator that streams no samples, left the pop unchanged on the unit and was reverted.
- **Cause (render with real audio in octabam's ot_emu):** at a switch the engine hard-kills each silenced voice (`0x40006820`), with no declicked release. Stock's change lands on step 0, where most tracks trigger and restart in the same frame; the jump lands mid-pattern, so a ringing track with no trig there is simply cut.
- **Fix:** V7.2.2 calls stock's note-off `0x40008f84(t)` for every track the switch will silence, about a tick before it (the DSP's own fade). The author: "the pattern change pop seems to be fixed" (2026-11-15).
- **Status:** fixed; stock probably pops the same way in the rarer case (H32). The user flashed V7.2.2 on 2026-11-15 and reported the pop gone; `NOTES.md` calls it hardware-confirmed {kyoti-1117} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (pop, fix) / `[emu]` (mechanism) {kyoti-1117}
- **Rule:** C4, A58
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I121. Hiding a window by unlinking it let stock build SETUP inside it
- **Unit:** Octatrack MKI, OS 1.40C (KYOTI with Clyps, build CL35), 2026-11-15
- **Seen:** peeking at a parameter page from Clyps drew a SETUP page 1 px off with stray pixels; [FUNC] + page locked SETUP and a second hold toggled it back.
- **Cause (read from the code):** Clyps hid its window by unlinking it; the window manager `0x4005829c` finds a free slot by the linked bit (`+32` bit 5), so a SETUP window opened during the peek was built into Clyps' own slot. A plain press of the current page also reached stock, which toggles SETUP. The UI gate missed it: its screen shots were stock's page layer only, never the composed screen.
- **Fix:** CL36 hides the window by its visible bit (`+32` bit 0) and brings it to the front (`0x400117b4`) on return; CL37/CL38 also hide the SETUP window's edges and re-push Clyps' key layers after a peek. The gate now compares the screen as composed (`0x40013abc` into `[0x400b9710]`). Passed on the unit in KYOTI V1.8C (2026-11-15).
- **Status:** fixed. CL36 was flashed in the KY+CL DJC7 image on 2026-11-15 and the peek worked on the unit; only the SETUP edges remained, which CL37 fixed (`NOTES.md`) {kyoti-1117} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1117}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I122. Redirecting one stock painter drew half track tabs and a stray mark
- **Unit:** Octatrack MKI, OS 1.40C (Clyps CLYPT, CLYPW), 2026-10-31
- **Seen:** for a multi-track group the main screen's tab followed the group only in its upper half; the next build showed a stray `!` beside the machine glyph.
- **Cause (write watch in the emulator):** three routines paint each tab, each with its own active-track test (`0x4004bd48` lower half, `0x4003fed8` upper half, `0x40044804` status mark); the first probe had listed the other writers too, but only one was redirected. Renders that called a painter alone did not show the mark.
- **Fix:** all three tests redirected (CLYPX, all good on the unit the same day); renders now call the whole per-pass routine `0x40052200`.
- **Status:** fixed.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-clyps-scope}
- **Rule:** A31
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I123. A byte read of a long flag hid the MIDI tracks
- **Unit:** Octatrack MKI, OS 1.40C (Clyps CLYP6), 2026-10-25
- **Seen:** on the MIDI side Clyps showed and loaded the audio tracks.
- **Cause (read from the code):** the "MIDI tracks shown" flag `0x80000012` is a long; a byte read returns its high byte, always 0. The emulator gate passed because its fixture project loaded with the audio tracks shown. RELOAD_FROM_PROJECT's `rl3_arm_n` has the same byte read (reported, status not stated).
- **Fix:** read as a long (CLYP7); a gate scenario on a project that loads with the MIDI tracks shown.
- **Status:** fixed in Clyps and in RELOAD_FROM_PROJECT (it reads a long since 2026-10-25). CLYP7 was never flashed; the gate shows its fix in the emulator {kyoti-clyps-scope}.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-clyps-scope} {octatrack-kyoti-fw-s0102}
- **Rule:** D13
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I124. A flashed image carried another build's OS VERSION name
- **Unit:** Octatrack MKI, OS 1.40C (DIRECT JUMP V7.2.2), 2026-11-15
- **Seen:** the unit flashed with the file reported as `140C_KDJC9` read `140C_KDJ7`.
- **Cause (found in the build scripts):** a later composite build re-ran the base builder without a name and rewrote the same output file; the code (mainos) was the intended one, the name and the reported syx hashes were not. The card `.bin` is ELUP-obfuscated, so the name cannot be read there.
- **Fix:** build the composite without rebuilding the base, and check the "OS VERSION will read" line and the syx hash against a fresh named build before reporting.
- **Status:** fixed in the procedure; three earlier reported hashes were relabelled.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1117}
- **Rule:** A6
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I125. A bit-exact sub oscillator sounded as buzz and crackle on the unit (model27 MAXSAW, Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13 (model27 MAXSAW 0.1, the first Sub), 2026-11-16
- **Seen:** with Sub on, often no weight below the note, but artefacts in the mids and highs, crackle and a short noise.
- **Cause (measured on the unit, recordings against the host core):** the device did what the design said: Sub shifted the centre's naive sawtooth two octaves down, which brings as many overtones as fundamental (its reset every 15 ms a buzz), and the pitch-tracked high-pass moved down with it and let 4-8 dB more aliasing through. Recordings matched the host core within 0.6 dB in third-octave bands, so every proof (interpreter, Unicorn bit-exact) had passed.
- **Fix:** a listening page of seven sub variants; the maintainer chose an extra naive sawtooth two octaves down through a 2-pole low-pass at the note, added after the high-pass (MAXSAW 0.2); on the unit "sub klingt jetzt gut" (the sub sounds good now). Released in 0.69, flashed from the page with every card.
- **Status:** fixed. The maintainer confirmed MAXSAW 0.2 on the device on 2026-11-16 (`notes/84-maxsaw.md`) {model27-maxsaw} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {model27-maxsaw}
- **Rule:** A58
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md#maxsaw-punch-and-the-output-stage-model27-notes84-modelcycles-os-113-2026-11-16-model27-maxsaw)

### I127. YES changed a track at once with RECORD off (trig-seedr 0.5.0, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74 (trig-seedr 0.5.0/0.5.1 under elekloader core-ar2 0.13), first hardware pass 2026-11-16
- **Seen:** every feature worked, but YES on a track wrote real trigs at once, with RECORD off, unlike every other trig edit on the Rytm; leaving the track or pattern kept an unapplied take.
- **Cause (by design):** the mod must write stored trigs to be heard (stock's Euclidean mode plays a separate pattern and never touches stored trigs), and 0.5.0 treated leaving as keeping.
- **Fix:** 0.5.1 "generate and apply": YES writes only with grid recording on (flag byte `0x417e320c`), FUNC + YES is the only way a take stays, and changing track or pattern, closing or turning RECORD off restores the original (NOT APPLIED). 0.6.0 played on the unit: works. 0.7.0 adds a pending-take dot and makes YES after a revert bring the same take back.
- **Status:** fixed; 0.7.1 passed on a unit 2026-11-17 {trig-seedr-1118}.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {trig-seedr-1117}
- **Rule:** C11 (a usability fault, no safety rule)
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#trig-seedr-05-07-grid-recording-lock-lanes-redraw-cost-and-first-unit-passes-mkii-os-174-2026-11-16-trig-seedr-1117)

### I129. An Octatrack restore left out the same module at nearly every start
- **Unit:** Octatrack (model not stated), Modwerk base `f6422fa6`, a saved set of 12 modules (Mini Verb, Tape Echo, TapeHead, E-Verb, BBD Delay, LOFI2, Scale Quantizer, FM Synth, Play Modes, POLY8, Deja Vu, SC Ringmod), field diagnostics 2026-11-12..16
- **Seen:** at six of seven starts the power-on restore loaded 11 modules and refused SC Ringmod for module memory; at the seventh it refused Tape Echo (no free handle). A sync from the site then added the missing module and all 12 ran.
- **Cause (unknown):** a set the unit accepts at a sync does not always fit again at the restore; not reproduced.
- **Fix:** none yet; Modwerk plans to restore that set in the emulator.
- **Later (2026-11-20):** Modwerk found the same shape on another unit on base 0.7.8 (11 modules; SC Ringmod restored at two starts, refused for "module memory" at the next two, and a one-package sync refused the same way). There the cause was a DSP claim meeting a delay buffer: SC Ringmod 0.2.1 claims the key bus, and the base counts a module effect's whole FX2 block as a delay buffer; the refusals began when Air Chorus sat on T5 FX2. The module pool was far from full (161,344 of 786,432 bytes), so the refusal was right but its name was wrong. This unit's records do not line up with that, so I129 stays unconfirmed; the other candidate is the dropped effect line of I154. Base 0.7.10 is to give the case its own refusal code. `[hw]` (field log) / `[emu]` {modwerk-1120}
- **Later (2026-11-21):** base 0.7.10 refuses that case as `RUNTIME_BUFFER` (12), its message names the FX2 slot to move (T1, T5 or T7), it counts reviewed buffer extents so E-Verb, Mini Verb, BBD Delay and Vibrato there no longer cause it (Air Chorus still does), and a refused restore logs which check refused and how much module memory was in use, so the next such field record can tell the causes apart. `[doc]` {modwerk-1121}
- **Status:** open.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (field records) {modwerk-ot-beta-1116}
- **Rule:** C11
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-2026-11-1617-modwerk-1117-modwerk-ot-kits-modwerk-ot-midiscenes-modwerk-ot-beta-1116)

### I130. A timed module trial could not roll back while the module's window was open
- **Unit:** Octatrack MKII, OS 1.40C, development twin of Modwerk base 0.7.5 (`7db3251b`), Tuner 0.1.0-experimental USB package, 2026-11-16
- **Seen:** with Tuner's window left open, the trial's automatic Undo at 45 s was refused; the host gave up after 3 s of retries (`needs-recovery`), the module stayed live and the window kept drawing.
- **Cause (by design, from the base's refusal code):** base 0.7.5 refuses to remove, replace or undo a module while stock's window manager or input layer still names its memory (`RUNTIME_UI_OPEN`); the timed trial's rollback had no path for it.
- **Fix:** after NO closed the window, `device -- recover` rolled the trial back; a second trial with the window closed rolled back at once. The site's handling of a trial that ends with a window open is not yet tested.
- **Later (2026-11-20):** a Micro Timing 0.1.1-experimental trial on a RAM-booted development twin (OS 1.40C, 2026-11-19, about 180 s, no crash, stall or skipped track) ended with its automatic rollback refused (`needs-recovery`); the cause is not stated. The unit came back on the flashed base `c889442d` with the same 24 kept modules and no trace of the trial. On 2026-11-18 (flashed base `931a91bd`) removing the module was refused (loader refusal 11, `RUNTIME_UI_OPEN`) while TRACK TRIG EDIT's key layer was up, even after leaving the list for the grid; after a power cycle with the menus closed it went. `[hw]` {modwerk-1120}
- **Later (2026-11-21):** the Micro Timing case had a second cause: with a module's page open when the trial ended, the base counted the module's own change to the stock page as a use, so Undo stayed refused even after the page was closed and only a power cycle helped (USB unplug did not). Base 0.7.10 judges the page as it will read once the module is out; with the page still open Undo waits, and after closing it `device -- recover` finishes without a restart (MKII, MICRO T highlighted in TRACK TRIG EDIT, 2026-11-19). `[hw]` {modwerk-1121}
- **Later (2026-11-29 and 2026-12-06):** on a twin of flashed base `ddb56b72` (MKII), removing Micro Timing with TRACK TRIG EDIT open was accepted, with no refusal 11; the old page stayed drawn under stock's MEMORY USED box until the next key. `[hw]` {modwerk-1207}
- **Status:** worked around; open for the site's sync dialog.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1117}
- **Rule:** A54, A2
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-2026-11-1617-modwerk-1117-modwerk-ot-kits-modwerk-ot-midiscenes-modwerk-ot-beta-1116)

### I132. A rate mod silenced the Rytm's sample preview
- **Unit:** Analog Rytm MKII, OS 1.74, Improved SMPL 0.5.0-experimental (Modwerk), reported as issue #1591, fixed 2026-11-16
- **Seen:** FUNC + YES in a sample list played nothing.
- **Cause (shown in rytm-emu):** stock's preview routine `0x400a0dac` puts the sample in slot 129 with TUN and FIN at rest (`0x4000`); the mod read FIN at rest as RATE 0 and scaled the step to 0.
- **Fix:** 0.5.1 plays any voice whose sample slot is 128 or above at 1x, forward. The author's unit (SU02, from RAM): previews at RATE 0, +63, -64 and with an LFO on RATE all at normal speed.
- **Status:** fixed in 0.5.1.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[emu]` (cause) / `[hw]` (fix) {modwerk-rytm-1116}
- **Rule:** C11
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#modwerk-findings-mkii-and-mki-os-174-2026-11-1617-modwerk-rytm-1116-modwerk-1117)

### I133. FLEX's MUTE SRC left tracks muted until a power cycle (dn2mk2)
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.55/v0.56), tester report 2026-11-15
- **Seen:** with MUTE ON the SRC track was muted as soon as a take existed, even while recording; some tracks could not be unmuted (stock unmute did not bring them back) until a power cycle.
- **Cause (found in the coupled emulator):** the mute followed the existence of a take, not whether the FLEX track was playing. DSP play positions could not tell when a FLEX note ends, because a FLEX voice's take keeps looping silently after its release.
- **Fix:** v0.57 mutes the SRC only while a FLEX voice has its note on (frame trigger words 34/36, bit per voice) and its LEVEL is above 0, with a 300-frame (about 0.2 s) hold; stopping or muting the FLEX track or MUTE OFF gives the SRC back. Gated in the coupled emulator (`mute`, `flexplay`).
- **Status:** fixed in v0.57 (emulator); no unit result yet. Remaining: a long gap between FLEX notes un-mutes the source.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, tester) / `[emu]` (fix) {dn2mk2-v057}
- **Rule:** A8
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#rift-v04-organ-and-dn2mk2-v057-flexmute-os-111-2026-11-16-dn2-rift-v04-dn2mk2-v057)

### I134. A held-key view stayed on after the key was released (Digitakt LED colours)
- **Unit:** Digitakt MKI, OS 1.54 (ledcolors 0.4), fixed 2026-11-16
- **Seen:** holding TRK shows every track's colour on the trigs; that view could stay on after TRK was let go, usually after TRK + a trig or a long hold.
- **Cause (the author's statement):** the mod missed TRK's release (it did not read the release the way the firmware does).
- **Fix:** 0.5 reads TRK's release as the firmware does, and as a safety net ends the view 2 s after the last TRK key, colour change or track change. 0.5 tested on a unit by the author.
- **Status:** fixed in 0.5. The README of the 0.5 release (commit `01cd516`, 2026-11-16) lists the TRK colour view turning off among the points the author tested on a Digitakt MKI {ledcolors-1117} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (fix tested; where the fault was seen is not stated) {ledcolors-1117}
- **Rule:** C11
- **Fact:** [devices/digitakt.md](devices/digitakt.md#led-colours-mod-on-the-unit-os-154-2026-11-16-ledcolors-1117)

### I135. FASCIA with BEND up and DAMP near 0 decays unevenly and drops voices (RIFT)
- **Unit:** Digitone II, OS 1.11 (RIFT v0.3/v0.4), owner's report 2026-11-15
- **Seen:** some hits sustain, others decay short, and now and then a voice cuts out.
- **Cause (suspected by the project):** BEND's glide can feed a long-ringing body.
- **Fix:** none yet; workaround BEND 10 or less, or raise DAMP. A fix is planned.
- **Status:** open.
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[?]` (owner's report; the notes do not say unit or emulator, likely a unit) {dn2-rift-v04}
- **Rule:** C11
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#rift-v04-organ-and-dn2mk2-v057-flexmute-os-111-2026-11-16-dn2-rift-v04-dn2mk2-v057)

### I136. One held key with the sequencer stopped played a run of different notes (DigiArp MIDI, Digitone mk1)
- **Unit:** Digitone mk1, OS 1.44 (DigiArp MIDI DA27 beta), the author's known issue; investigated by morriess 2026-11-14
- **Seen:** sometimes one held key, sequencer stopped, plays a repeating run of different notes on a MIDI track.
- **Cause (unknown):** ruled out: hook arguments, interleaved DIN bytes (the send routine masks interrupts), release with a different note, ARP page vs engine bytes, the engine maths. Suspects: sequencer notes left after STOP; a release path (release-all `0x4003bc0e`) that bypasses the note-off hook; the worker sharing RTOS priority 1 with a stock task, making timing cases likelier on a unit than in the emulator.
- **Fix:** none known; a proposed guard clears the track's engine notes while stopped with no keys held.
- **Status:** open (morriess removed its notes from the repo on 2026-11-16; DigiArp now lives in the elekloader Mod Shop).
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (author's known issue) / `[doc]` (analysis) {drummode-1117}
- **Rule:** C11
- **Fact:** [devices/digitone.md](devices/digitone.md#drum-mode-and-digiarp-notes-leds-record-modes-pages-os-144-2026-11-1416-drummode-1117)

### I137. A per-track colour hid the stock quick-mute colours (Digitakt LED colours)
- **Unit:** Digitakt MKI, OS 1.54 (ledcolors 0.6), user report, fixed 2026-11-17
- **Seen:** while holding TRK + FUNC (quick mute) the keys showed the track colours instead of stock's green (playing) and red (muted).
- **Cause:** the mod's track colour replaces the theme's red everywhere, including the quick-mute view.
- **Fix:** 0.7 shows the stock mute colours while TRK + FUNC is held; track colours return when FUNC is released.
- **Status:** fixed in 0.7 (0.9 tested on a unit by the author).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {led-colors-1118}
- **Rule:** C11
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I138. A new keyboard scale crashed the unit in a chord MODE (dn2mk2 v0.58)
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.58 SCALES), tester report, 2026-11-17
- **Seen:** with PR12 or PM12 selected, a chord MODE crashed the unit: EXCEPTION at P `40034BA6`.
- **Cause (the project's analysis):** a division by an empty chord list; the chord MODEs use a sixth per-scale table, built in RAM at run time, which v0.58 did not extend when it added two scales to the five stock tables.
- **Fix:** v0.58 pulled from the patcher the same day; v0.57 is the latest again and the code is reverted on main. A fix (chord lists extended, plus a chord-MODE gate test still to write) is on a branch.
- **Status:** open (withdrawn)
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {dn2mk2-v058}
- **Rule:** A8, A16, A72
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I139. A neutral filter setting still coloured the mix through the analog FX block (Syntakt Performance Mods)
- **Unit:** Syntakt, OS 1.41/1.42 (Performance Mods TEST36b), the author's unit, 2026-11-16
- **Seen:** with the PERFORM filter at THRU the mix sounded harder and crackly.
- **Cause:** THRU left the whole mix routed through the analog FX block.
- **Fix:** TEST37c makes THRU a full bypass (filter off, stock routing kept, no CPU at THRU).
- **Status:** fixed in TEST37c (tried on the author's unit; "much better"); heavy sets not proven.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {stpm-1118}
- **Rule:** A73
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I140. A 70 % CPU budget greyed out every heavier machine on old projects (Modded Cycles Techno Edition)
- **Unit:** Model:Cycles, OS 1.13 (Modded Cycles Techno Edition up to v1.4), user report, fixed 2026-11-17
- **Seen:** on a project made before flashing, every heavier machine in the list was greyed out even with nothing playing.
- **Cause:** the project keeps the six stock machines, which with the rest of the OS already count about 74 % against the CPU Lim default of 70 %.
- **Fix:** v1.4.1 sets the default to 80 % (a user who had chosen 80 % now reads 70 % and must step it on). New projects start with EMPTY on all six tracks.
- **Status:** fixed in v1.4.1.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` (user report) {mcte-1118}
- **Rule:** A65 (judge a load budget by the playing load, and know the baseline before setting a limit)
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I141. Drum Mode's lane strip disappeared on page switches (Digitone mk1)
- **Unit:** Digitone mk1, OS 1.44 (Drum Mode 0.8), 2026-11-17
- **Seen:** the lane strip in the screen corner sometimes vanished while browsing pages (e.g. LFO, then SYN1); not reproduced in digiemu, where the strip was there after every switch. Whether it returns by itself is not stated.
- **Cause:** unknown; suspected stock repainting the whole page after the mod drew, while the mod redraws only on a change.
- **Fix:** proposed: redraw whenever the shown page changes.
- **Later (2026-11-20):** probable cause found on the unit on pattern H02: after a pattern pick with BANK or PTN one of the firmware's permanent views stays on top of the main view stack. It draws nothing, but the mod asked for the top view and drew only while the parameter page was on top, so the DRUM pages were empty and the strip was gone. Drum Mode 0.8.3 walks the view stack past that view; the page-switch case is still to be checked on a unit. The lesson is then not "redraw on a page change" but "find your page in the view stack; do not assume it is the top view" (A79 again: H02, not A01). `[hw]` (symptom on H02) / `[emu]` (cause) {drum-mode-1120}
- **Later (2026-11-22):** in the unit test of 0.10 the lane strip no longer disappeared while switching pages. `[hw]` {drum-mode-1123}
- **Status:** fixed (0.8.3; the page-switch case passed on the unit with 0.10)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {drum-mode-1118}
- **Rule:** C11 (a candidate general rule, if a second case appears: "a mod that draws over a stock page must redraw when the page changes, not only when its own content changes")
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I144. An added machine clicked at trigs through the stock VCA (model27 TERRA, Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13, model27 TERRA 0.1b with the CPU page (command-line build), 2026-11-17
- **Seen:** small clicks now and then at trigs. The same clicks were known from earlier added machines (SWARM).
- **Cause:** the stock VCA (`0x400a9430`) cuts the level in a trig's block and jumps at the attack. TONE's chain does that to TERRA's output, which runs on through the trig without a reset.
- **Fix:** TERRA 0.2 clears voice `+0x34` and `+0x38` only for the VCA call and restores them before PUNCH; the VCA ramps from its last level each block. Unicorn retrig check at DECAY 127/60/30: gain never dips toward zero, largest step a frame 0.0014/0.0064/0.0190.
- **Status:** fixed in TERRA 0.2 (release 0.72); heard on the unit: "no more clicks". SWARM's version of the fix is on a branch, not tried on a unit.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {model27-1118}
- **Rule:** A75
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I145. Many stock samples overwrote Synfact's resident core and crashed it at boot (Synfact)
- **Unit:** Syntakt, OS 1.42 (and the same layout on 1.41), Synfact core 2.0.0 and older, the owner's unit, 2026-11-17
- **Seen:** with all 64 stock sample slots holding 5 s samples, the core crashed; earlier user reports of exceptions at `0x460001d0` and `0x460001d6` lie in the window that gets overwritten (that link is not proven).
- **Cause:** at boot stock concatenates all 64 stock samples into one blob in MAIN DDR from `0x4584f2c5`; past 84 s of audio in all it runs over the 64 KiB resident core at `0x46000000`. The core's guards checked each slot on disk and parsed the blob only after stock had built it. Reproduced in Unicorn for both OS versions (first overlapping write in stock's memcpy while copying slot 17).
- **Fix:** core 2.0.1 no longer calls the stock builder; it streams each sender page from eMMC with 5 KiB of scratch, and draws waveforms on demand.
- **Status:** fixed in 2.0.1 (prototype booted with the same 64 samples on the owner's unit; the final 2.0.1 not stated on hardware)
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` (crash and prototype boot, owner's report) / `[emu]` (cause) {synfact-1118}
- **Rule:** A34, D11 (a repeat of I20 at the same address)
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I146. PATTERN MUTE stored its layer in the one-shot trig mask (octabam)
- **Unit:** Octatrack MKI, OS 1.40C, octabam 0.4 with PATTERN MUTE, reported 2026-11-16 (octabam#1143)
- **Seen:** a one-shot trig on step 1 of an audio track muted that track in the PATTERN layer, one on step 2 muted the matching MIDI track, and a PATTERN-layer unmute deleted the one-shot. The double-FUNC layer switch also flipped in ordinary use when FUNC+track or FUNC+trig was pressed twice within 300 ms.
- **Cause:** the module used bits 0-1 of byte 40 of each audio track record, which is the low byte of the one-shot trig mask (steps 1-8). The check that called the byte unused ran on a project with no one-shots on steps 1-2. The switch counted any two FUNC presses, chords included.
- **Fix:** PATTERN-layer mutes moved to a side file `pmute.work` (STORE client 11, 512 B, CRC-32) plus a 48-byte battery copy at `0x100fbdc0`; projects saved under 0.4 load no PATTERN mutes and keep their one-shots; a pattern copy no longer carries PATTERN mutes. The switch now drops a pending FUNC press once the panel row states show another key. The gate now seeds one-shots on steps 1-2.
- **Status:** fixed on main 2026-11-17 (emulator gate, 16 checks); the fix not yet flashed
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (MKI over REMOTE) / `[emu]` {octabam-pmute-1118}
- **Rule:** A43, A77
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I147. Kit data overlapped the project archive: a module setting came back off after a power cycle (Modwerk)
- **Unit:** Digitakt II, OS 1.17, Modwerk base `e88273ed` with Chord Arp, Euclidean Scale and Track Names, 2026-11-17
- **Seen:** after Save Project and a power cycle Euclidean Scale kept its settings but Chord Arp's ARP came back OFF.
- **Cause:** core 1.1's kit data (191 B) ran into the last 48 B of the kit record that the base's project archive uses; saving a kit-data module zeroed the archive.
- **Fix:** base `8650bb8a` ends core's kit data before the archive (`KIT_ROOM` 146, one byte of the package); a check refuses an overlap.
- **Status:** fixed in 8650bb8a (KR17 passed on the same unit)
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-1118}
- **Rule:** A78
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I150. Powering off on a mod page broke the stock Euclidean page at the next boot (Euclidean Scale)
- **Unit:** Digitakt II, OS 1.17, Modwerk base with Euclidean Scale build P117, 2026-11-08
- **Seen:** after powering off on the SCF/RNN page, the next boot showed the stock Euclidean page without its page indicators; FUNC + AMP did nothing until the tester changed page and came back.
- **Cause:** at startup the stock Euclidean view's track-editor cache is unset; the module read the track from that cache.
- **Fix:** read the track through the stock Euclidean view's own accessor (S117); confirmed on the unit.
- **Status:** fixed in S117
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1118}
- **Rule:** A40
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I151. A Rytm MKII mod read a 32-bit kit index as 16 bits and played the old sound (MIDI Engine)
- **Unit:** Analog Rytm MKII, OS 1.74, MIDI Engine build ME08 (flashed), early November 2026
- **Seen:** on a project whose current kit was not kit 1, a track switched to the MIDI machine kept playing its previous sound from pads and sequencer, and its AMP page showed stock values.
- **Cause:** the current kit's index is a 32-bit word; the build read its top half, which is 0, so it always used kit 1.
- **Fix:** read the whole word (ME09); reproduced and cleared in rytm-emu with kit 2 current.
- **Status:** fixed in ME09
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-rytm-1118}
- **Rule:** A51
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I154. A project load dropped installed effects from the next start's list (Modwerk Octatrack base up to 0.7.8)
- **Unit:** Octatrack (MKII units in the shared diagnostics), OS 1.40C, Modwerk bases up to 0.7.8, reported 2026-11-18
- **Seen:** at the next start Tape Echo, BBD Delay and Euclid were refused with NO ROOM FOR IT; the shared diagnostics of four units show it.
- **Cause:** a project load replaced the base's effect map; a module that stayed on its handle was left unnamed, so the save dropped its line. Found from the diagnostics and reproduced in a host test.
- **Fix:** base 0.7.9 names every module that stays on its handle and gives legacy projects the catalogue's handle.
- **Status:** fixed in 0.7.9, not yet tried on a unit; may explain I129
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (diagnostics) / `[doc]` {modwerk-ot-1119}
- **Rule:** C9
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I155. Arr Rows drew its selection wrong and pasted as an insert (Modwerk draft, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, Arr Rows 0.1.0-experimental draft, 2026-11-17
- **Seen:** selection marks were drawn on the wrong rows; paste acted as an insert; once, MIDI to external synths stopped during a many-row copy while playing.
- **Cause:** the module read `0x460d16e8` as the first row shown (stock's is `0x460d1c64`), and judged CUE from its own key count, which a missed release left stuck. Found on the unit, diagnosed in the emulator. The MIDI stop is unexplained. An earlier build had marked the bank bit `0x100b14ce` instead of the arrangement bit `0x100b14d1`; the emulator caught that, the host test could not.
- **Fix:** the stock row variable, and CUE state read from stock.
- **Status:** two fixed; the MIDI stop open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-ot-1119}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I157. FM+ knobs moved the wrong parameters (dn2mk2 v0.59)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.59 FMPLUS, testers' units, 2026-11-18
- **Seen:** on FM+ STAT, PAR and DYN the knobs moved other parameters and some read "unused"; the sound engine itself was fine.
- **Cause:** the page lookup skipped over BOUNCE's machine number, so STAT got PAR's page, PAR got DYN's and DYN read past the table. Found from the testers' reports; the 57-step gate had no check for which knob reaches which parameter.
- **Fix:** v0.60 finds each Monomachine machine's page by an explicit test; a new gate step `mnmpages` checks that each type's page record is its own.
- **Status:** fixed in v0.60 (gated; unit report pending)
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` {dn2mk2-v061}
- **Rule:** A8
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I158. A mis-encoded DSP multiply put garbage on the Octatrack's headphones (AERIA OS)
- **Unit:** Octatrack MKII, AERIA OS builds of 2026-11-13..15
- **Seen:** the headphones carried garbage: far too loud, never negative, the same level whatever the volume; main was fine. Earlier (2026-11-13) the owner heard "stereo, then right only, then left only, then cut out".
- **Cause (found by the author, read from the listing):** a multiply in the DSP engine had its operands in an order the assembler silently encodes as the signed-by-unsigned `mpysu`, so the sample was read as unsigned.
- **Fix:** operands reordered (builds of 2026-11-15, tested and flashed on the unit); the build script now refuses a DSP listing with an `mpysu`-encoded multiply or with unassembled lines.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {aeria-1120}
- **Rule:** A41
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I159. Headphones silent after flashing, though every RAM-boot bench test passed (AERIA OS)
- **Unit:** Octatrack MKII, AERIA OS releases of 2026-11-15/16, flashed; reported 2026-11-17
- **Seen:** no sound from the headphone output after flashing; main worked. The bench tests (RAM boot, 2026-11-15) had passed.
- **Cause (likely, read from code; not confirmed on the unit):** at a cold start core 0 started the ESAI and lined its output rings up with the converter before core 1 set the shared PLL; the PLL lock then stalled it, and the eight output words could sit shifted in the converter's slots (a shift of two puts main on the main jacks and unused words on the headphones). A RAM boot runs with the PLL already locked, so no bench test could see it. Also found: AERIA's MKII headphone left and right were swapped against stock.
- **Fix:** v0.9.5-beta (2026-11-19): the engine waits for a host flag raised 20 ms after core 1 and the PLL are set; the MKII phones order follows stock (right in word 4). Simulator-tested only; the simulator does not model the cold-start clock. The owner's check: cold power-on, sound on main and headphones; if still silent, listen on CUE (main there means the slots are still shifted).
- **Status:** open (fix not yet run on the unit)
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` (silence) / `[?]` (cause) {aeria-1120}
- **Rule:** A40
- **Fact:** [devices/octatrack.md](devices/octatrack.md#aeria-os-repair-facts-mkii-v095-beta-2026-11-19-aeria-1120)

### I160. A chord set just before a live note slid in from the old chord (model27 Chord Joy, Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13, model27 release 0.76 full build, 2026-11-19
- **Seen:** some Chord Joy chords sounded broken: the note started on the chord held before and slid to the new one, worst on TRIG 6-8; also with keys played one after another. SHAPE turned by hand between trigs played cleanly.
- **Cause (read in OS 1.13):** the set reaches the voice target at once, but the audio side smooths every target per block, and CHORD reads the smoothed word. The OS snaps the smoothing state only when a note brings another sound, not for a live note on the track's own sound. A second bug found while reading: a degree pressed while another was held released the wrong root.
- **Fix:** after each SHAPE set, Chord Joy also writes the smoothing state of that parameter before the note's event; the sounding root is tracked. The fixed build passed on the unit the same day.
- **Status:** fixed (confirmed on the unit 2026-11-19)
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {model27-1120}
- **Rule:** A80
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md#chord-joy-the-keyboard-slot-parameter-writes-and-smoothing-model27-notes87-modelcycles-os-113-2026-11-19-model27-1120)

### I161. Held chord notes were cut when a melody played over them (RIFT v0.10 and earlier, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.10 or earlier, user report on Discord, 2026-11-19
- **Seen:** on a busy FASCIA or SILT track a held chord lost notes when a melody played over it, or when one of its notes was struck again (voice mode REUSE).
- **Cause (read from code, shown in the emulator):** the frame guard renders voices in ORDER and leaves out, then steals, those that no longer fit. ORDER was newest first (inherited from dn2mk2 v0.29), so new and re-struck notes took the DSP time ahead of held ones.
- **Fix:** v0.11 marks a voice released at its note-off until its next note and orders all released voices after all held ones; an emulator test holds two notes under a melody with the clock squeezed to about three voices.
- **Status:** fix gated in the emulators 2026-11-19, no unit result yet; the REUSE case did not reproduce at the emulator's CPU level. More held notes than the DSP can run still lose the oldest.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[?]` (user report; a unit is implied but not stated) / `[emu]` (fix) {dn2-rift-1120}
- **Rule:** A44
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I162. A drone kept sounding on a muted track (Modded Cycles Techno Edition ATMOS, before v1.9)
- **Unit:** Model:Cycles, OS 1.13, Techno Edition v1.8 or earlier, user report, 2026-11-19
- **Seen:** ATMOS with GATE on kept droning after its track was muted, even across a pattern change.
- **Cause (from the project's notes):** the Cycles' mute only holds back the sequencer's trigs; the GATE drone plays without a trig.
- **Fix:** v1.9 ends the drone on mute (FUNC + track or latched mute) and fades its reverb tail in about a second; unmute starts it again.
- **Status:** fixed in v1.9 (emulation only, not yet played on a unit)
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[?]` (user report; unit not stated) {mcte-1120}
- **Rule:** A81
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I163. An Octatrack froze while playing after the walk PROJ, DOWN, YES, YES (Modwerk base 0.7.9)
- **Unit:** Octatrack (model not stated), Modwerk base 0.7.9 (`c889442d`), eight modules (E-Verb, BBD Delay, LOFI2, Recorder Loop, DirectJmp Kyoti, Deja Vu, Temp Save, Repitch), field diagnostics 2026-11-18/19
- **Seen:** froze until a restart while playing at 58 % CPU; the last keys were PROJ, DOWN, YES, YES (four times), the last followed by PLAY. Earlier the same night it froze while stopped after the same walk. All eight modules came back at the next start.
- **Cause:** unknown. Freezes while stopped after this walk were read earlier as OS upgrades or USB DISK MODE seen by the freeze watch, but this one was playing and kept its base.
- **Fix:** none yet. Modwerk's test: on 0.7.9 with that set, play, repeat the walk and read the log.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` (field record) {modwerk-1120}
- **Rule:** A29
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I164. A 303 voice lost its last step, popped and played a blip at Part and pattern changes (KYOTI BLACKPYRAMIDS_303)
- **Unit:** Octatrack MKI, OS 1.40C, octabam test images OCTABAM40-43 with KYOTI's blackpyramids-303 module, 2026-11-19
- **Seen:** OCTABAM40: a quiet pop at a cued Part switch into a Part whose 303 track had no trig on step 1, and the outgoing pattern's last-step note never sounded. OCTABAM41: a note tied to the end of a pattern was cut at a change to a pattern starting with ties. OCTABAM42: the first note after a load or into another Part was a blip or cut short.
- **Cause (shown in ot_emu after each report):** the voice asked the UI Part, which stock moves about 7 ticks before the switch, so the outgoing track changed a step early; a note's gate was worked out a step ahead from its own pattern only; and GATE was read from the live SETUP byte, which stock re-stages only at the track's trig (0 after a load).
- **Fix:** read stock's per-track Part pair, re-time a tied note from the next pattern's first steps, and read GATE from the scheduled pattern's Part. OCTABAM43 passed all checks; the same code is in KYOTI V1.8BC FINAL (2026-11-19). All three bugs were in the earlier FINAL too.
- **Status:** fixed (confirmed on the unit in the octabam form, not in V1.8BC itself)
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {kyoti-1120}
- **Rule:** A82, A79
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18bc-a-dsp-voice-per-core-part-changes-paste-paths-os-140c-2026-111719-kyoti-1120)

### I165. A FLEX SRC page pasted onto a 303 track left a 303 with FLEX's numbers (KYOTI V1.8BC)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC first test image, 2026-11-18
- **Seen:** a FLEX track's SRC page pasted onto a 303 track left it a 303 with VOL 0 and the other FLEX values.
- **Cause (read from code):** the 303 machine is stored as FLEX in the machine bytes plus a signature in NEIGHBOR's bytes; a page paste writes one machine's twelve bytes and the machine byte, never the signature.
- **Fix:** hooks at the page copy core, the page paste and the page UNDO set the machine before stock writes. The rebuilt image behaved as intended on the unit, 2026-11-19.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1120}
- **Rule:** A77
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18bc-a-dsp-voice-per-core-part-changes-paste-paths-os-140c-2026-111719-kyoti-1120)

### I166. The sequencer stayed on step 1 after a 303 track was pasted into another Part's pattern (KYOTI V1.8BC, seen once)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC test image, 2026-11-18/19
- **Seen:** while setting up a test by TRACK COPY of a 303 track and TRACK PASTE onto T2 or T5 of a pattern on another Part, PLAY left step 1 lit and the sequencer did not advance.
- **Cause:** unknown; the author could not repeat it, and an ot_emu replay of the steps ran normally in every variant.
- **Fix:** none; if it comes back, record the steps and build a diagnostic image.
- **Status:** open (seen once)
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1120}
- **Rule:** A29
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I167. Holding a step again deleted its trig (octabam LOCK EDIT)
- **Unit:** Octatrack MKI, OS 1.40C, a contributor's LOCK EDIT build, 2026-11-17
- **Seen:** with the audio editor opened by [TRIG] + [BANK], holding the same step again and releasing it removed the step's trig while the editor stayed open.
- **Cause (shown in the port's probe):** LOCK EDIT's hold hook kept the lock popup closed but returned before stock's hold handler cleared the key's hold bit; the release toggles the trig while that bit is set.
- **Fix:** the hook clears the bit itself and still keeps the popup closed; a gate holds again for 400 ms and checks that the step survives.
- **Status:** fixed (port gate; a unit re-run is not stated)
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause) {octabam-1120}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-sequencer-and-editor-modules-mkii-tooling-os-140c-2026-111720-octabam-1120)

### I168. Per-track trig modes were saved but gone after a power cycle (TRACK TRIG MODE)
- **Unit:** Octatrack MKI, OS 1.40C, test images ACCLOOP14 and ACCLOOP16 (Hteah's TRACK TRIG MODE), 2026-10-27/28
- **Seen:** ACCLOOP14: the modes survived SAVE but were gone after a power cycle. ACCLOOP16: leaving QUICK MUTE with FUNC + UP/DOWN wrote the mode it passed over onto the track (T1's SLICES became CHROMATIC).
- **Cause (read from code, shown in the emulator):** a power-up restores the project from battery RAM and never parses `project.work`, and the mode table was in DRAM. The QUICK MUTE exit treated the passing mode as a pick.
- **Fix:** the table moved to 8 bytes of battery RAM; a step out of TRACKS, QUICK MUTE or DELAY CONTROL never overwrites a track's mode. ACCLOOP15 passed switching, save, reload and a power cycle on the MKI.
- **Status:** fixed. ACCLOOP15 passed switching, save, reload and a power cycle on the MKI; the QUICK MUTE fix of ACCLOOP17 is measured under the port only (`modules/track-trig-mode/README.md`) {octabam-1120} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {octabam-1120}
- **Rule:** A40
- **Fact:** [devices/octatrack.md](devices/octatrack.md#octabam-sequencer-and-editor-modules-mkii-tooling-os-140c-2026-111720-octabam-1120)

### I169. A project reload after a demand-loader phase left the DSP frame count stopped (octabam BUILD 05)
- **Unit:** Octatrack MKII, OS 1.40C, `octabam` and `octabam-verbs` BUILD 05 (`5b991c85`), 2026-11-18/19
- **Seen:** a project reload over USB (DISK MODE, copy, then the reload command) right after a scripted demand-loader phase left the DSP's frame count fixed, still so after 90 s and after 20 minutes; the ColdFire frame interrupt ran on and USB answered. Seen three times; never after a reload straight after boot, nor after the FX phases.
- **Cause:** unknown.
- **Fix:** none; workaround: boot the image again (REMOTE command 3) after each loader phase, which restarted the count without a power cycle.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1120}
- **Rule:** A51 (related: I57, H22)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I170. DARK REV picked on all eight tracks while MODULATION was loaded stopped the DSP (octabam BUILD 05)
- **Unit:** Octatrack MKII, OS 1.40C, `octabam` BUILD 05 (`5b991c85`), seeded fuzz soak (seed 3401), 2026-11-19/20
- **Seen:** the DSP frame count stopped 1,612 s into the run, at a START after a program change; panel, USB and the ColdFire frame interrupt went on. A commanded boot did not bring it back (boot screen, I110); a power cycle did. A 573 s replay stalled 2 of 2 times at the same START; with the last program change set to MODULATION, PLATE or SPRING REV instead of DARK REV it did not (one run each). Three diagnostic builds still stalled; in all, 6 of 9 runs stalled. ot_emu did not stall.
- **Cause (narrowed, not found):** it needs MODULATION loaded by the demand loader and live on FX2 when DARK REV, whose buffer reaches the demand effect's code, is picked on every track and START follows. An earlier overwrite of the frame guard's cells is not the cause.
- **Fix:** none
- **Later (2026-11-22):** narrowed on an MKII: with MODULATION loaded, 5 of 7 runs stalled with DARK REV on 8 tracks, 1 of 6 on 4 tracks, 0 of 2 on 1 track; with SPECTRUM loaded instead, 0 in 25 cycles; a stock-effects image without the demand loader, 0 in 60 STARTs. Two of the diagnostic builds were invalid because their window stubs sat inside DARK REV's buffer ([I188](#i188-window-stubs-placed-inside-dark-revs-buffer-stopped-the-dsp-octabam-test-images)). The ColdFire frame interrupt stops with the DSP (it does not go on, as written above). `[hw]` {octabam-1122}
- **Later (2026-11-23):** MODULATION counts as loaded while a track uses it and for 10 s after the last one stops. Suspected, not confirmed: DARK REV's inits (about 800 instructions each, four on core B) fall in the START frames beside the loaded block; the guard's cells and resume path are ruled out. v0.5 ships with the stall as a known fault. octabam-verbs (no stock DARK REV) and octabam-bus (no demand loader) cannot meet it this way, but neither was run against it. Open: whether CHARACTER, SHATTER or SIDECHAIN_COMPRESSOR do the same. `[hw]` / `[?]` {octabam-1123}
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1120}
- **Rule:** A56, A51 (related: I57, I110)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I171. A third LFO page showed ERR labels when the bank held only modules (Synfact core 2.1.1, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.1.1 with a bank of LFO3 only (one module, no machine), 2026-11-19
- **Seen:** the third LFO page appeared, but its parameters showed ERR labels, no ranges and no editor data.
- **Cause (read from code, reproduced in a host test):** the machine binder returned early for a bank with no machines and never set the registry active. The LFO3 page hooks still ran, but every provider lookup was skipped while the registry was inactive, so LFO3's ids fell through to stock's fallbacks. Every earlier test had at least one machine in the bank.
- **Fix:** core 2.1.2 drops the early return; an empty registry gets valid storage before it becomes active. A host regression and a Unicorn test with two module-only banks cover it, with the old core as a negative control.
- **Status:** fixed in 2.1.2 (the owner ran the old and the new core with the LFO3-only bank and confirmed the fix on the unit, 2026-11-19)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {synfact-1120}
- **Rule:** A83
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I172. A 303 chosen on a FLEX track was silent until switched away and back (KYOTI V1.8BC RC1)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC release candidate RC1 (`KY18BC RC1`), 2026-11-20
- **Seen:** a BLKPYRAMD (the 303 voice) chosen from the machine chooser often made no sound; switching to NEIGHBOR or THRU and back once or twice woke it.
- **Cause (shown in the emulator):** the 303 is stored as FLEX, so FLEX to BLKPYRAMD is FLEX to FLEX for stock, and stock's machine commit re-stages a track's live machine bytes only for PICKUP; otherwise they follow at the track's next trig after a real machine change, or at a Part apply. The voice played FLEX's live values (VOL = FLEX's TSTR byte: OFF gives silence). The project's checks seeded the bytes before PLAY, so none caught it. The same was in V1.8BC FINAL.
- **Fix:** after a machine commit on the current Part, call stock's seed when the stored machine is FLEX and set the track's Part pair to `0xff`, but not while the track still carries the old Part's note. `KY18BC RC2` passed every item on the unit, 2026-11-20.
- **Status:** fixed; choosing the machine was confirmed on the unit again in the V1.9BC test images
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {octatrack-kyoti-fw-1121} {octatrack-kyoti-fw-s0102}
- **Rule:** A85
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-release-candidates-spare-part-bytes-machine-switches-live-erase-on-midi-os-140c-2026-111920-octatrack-kyoti-fw-1121)

### I173. A fix for erased trigless locks covered audio tracks only (KYOTI ERASE_EMPTY_TRIGLESS_LOCKS)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8C and V1.8BC RC1, 2026-11-20
- **Seen:** on a MIDI track, erasing the last lock of a trigless lock left the step lit, as on stock (SB12); audio tracks were fixed.
- **Cause (read from code):** the LIVE erase calls a separate MIDI twin of the audio worker; the fix had only hooked the audio one. The emulator showed the bug on the FINAL and RC1 images once a MIDI case was added.
- **Fix:** one shared rule behind two hooks, one per worker (240 B). `KY18BC RC2` passed every MIDI and audio item on the unit, 2026-11-20; promoted the same day.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {octatrack-kyoti-fw-1121}
- **Rule:** A84
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-release-candidates-spare-part-bytes-machine-switches-live-erase-on-midi-os-140c-2026-111920-octatrack-kyoti-fw-1121)

### I174. A track that stopped being a 303 played a burst of its FLEX sample (KYOTI V1.8BC RC2)
- **Unit:** Octatrack MKI, OS 1.40C, `KY18BC RC2`, sequencer running, 2026-11-20
- **Seen:** switching a track with samples between BLKPYRAMD and FLEX, STATIC or NEIGHBOR played a bit of the FLEX or STATIC sample at the switch, often a very short fast loop.
- **Cause (shown in the emulator):** the 303 rides on a hidden stock FLEX voice. After the switch the frame's renderer for the track stays the 303's until the track's next trig, and it handed the hidden voice to stock's sample renderer, which played it for about 300 ms. Present since V1.8BC FINAL.
- **Fix:** while a track that was a 303 waits for its trig (also when it yields at a cued Part switch), render stock's idle record instead. RC3 carries it.
- **Status:** fixed; confirmed on the unit in the V1.9BC test images
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` symptom, `[emu]` fix {octatrack-kyoti-fw-1121} {octatrack-kyoti-fw-s0102}
- **Rule:** A85
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-release-candidates-spare-part-bytes-machine-switches-live-erase-on-midi-os-140c-2026-111920-octatrack-kyoti-fw-1121)

### I175. QUAN read 5/4 instead of 1/1 on entering VARI; VARISPEED and the 303 shared spare bytes (KYOTI VARISPEED)
- **Unit:** Octatrack MKI, OS 1.40C, `KY18C VRG1` test image, 2026-11-19
- **Seen:** setting TSTR to VARI showed QUAN `5/4` instead of `1/1`, also on a track that seemed fresh.
- **Cause (emulator):** which meaning a parked byte had (PTCH or QUAN) lived only in RAM and was forgotten at every Part apply, so the next poll read the PTCH park as QUAN (PTCH +12 = `5/4`), and that value was then saved with the Part. Present in every FINAL VARISPEED, VARISPEED_EMUS and KYOTI. A follow-up probe found that VARISPEED parked PTCH in NEIGHBOR's spare bytes, which BLACKPYRAMIDS_303 also used: PTCH was lost or changed, a track that had been a 303 entered VARI at `5/4`, and a real 303's signature could break. A flag in bit 7 was also zeroed by stock's Part validator on every load.
- **Fix:** VRG3 keeps VARISPEED's state in four Part bytes nobody else uses, each below 128, with the meaning in the bytes; older projects are migrated at first sight, and VARISPEED never touches a 303 track. Confirmed on the unit in RC1 (VARI entry, QUAN across a save, a project from the old build, a 303 beside VARI), 2026-11-20; promoted.
- **Status:** fixed. RC1's first flash covered VRG3, a 303 beside VARI and the migration; on the author's MKI every item passed except two unrelated ones (`NOTES.md`, 2026-11-20) {octatrack-kyoti-fw-1121} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {octatrack-kyoti-fw-1121}
- **Rule:** A77, A60
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-release-candidates-spare-part-bytes-machine-switches-live-erase-on-midi-os-140c-2026-111920-octatrack-kyoti-fw-1121)

### I176. A USB Audio Undo froze the panel and left the Octatrack off USB (Modwerk 0.7.11 candidates)
- **Unit:** Octatrack MKII, OS 1.40C, owner's unit, RAM-booted Modwerk 0.7.11 release candidates with USB Audio 0.3.0-experimental as a package, macOS host, 2026-11-20
- **Seen:** (1) on candidate `a2ae64eb`, Undo of a 16-channel POST LEVEL trial was acknowledged, then the unit left USB and its panel froze; the log kept a freeze (UI tick stopped at least 5 s while the frame interrupt ran, CPU 38 %), and the Mac's port reset failed to enable the port. (2) On the rebuilt `e0cbd717`, seven trials passed; the eighth (Track 8/Master) acknowledged its set and the unit vanished from USB before the host read the new descriptors, while the panel still answered keys. Both times a cold start with USB unplugged brought back the flashed base and all ten kept modules, checksum for checksum.
- **Cause:** (1) after a descriptor change only the UI tick could switch the USB controller back on (host test); (2) not proven: the base started its host deadline when it set the controller's run bit and never checked that the controller attached.
- **Fix:** a one-second fallback in the frame interrupt re-enables the controller; later the base checks attach, suspend and reset after three seconds and offers the descriptors once more if VBUS is valid and the port stayed disconnected. Release base 0.7.12 then passed eight trials (2 to 20 channels, Track 8/Master twice), Keep, a power cycle and a restore from the card.
- **Status:** fixed in 0.7.12 (the retry itself did not fire on the unit; it runs in a controller model only)
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1121}
- **Rule:** A88, A55
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-bases-0710-0712-unused-module-cost-usb-audio-as-a-module-os-140c-2026-111921-modwerk-1121)

### I177. A paired browser tab rolled back USB Audio trials at the reconnect (Modwerk)
- **Unit:** Octatrack MKII, OS 1.40C, development base with the USB function slot, macOS host with a Modwerk page open in a browser, 2026-11-20
- **Seen:** four-channel USB Audio trials driven by a native test tool rolled back during the reconnect that follows the descriptor change, two of three times; once the unit came back with the audio configuration live but its module row gone.
- **Cause (by elimination):** the macOS USB log showed the browser opening the vendor interface about 200 ms before the test tool; the site's link undoes an unfinished trial when a paired page reconnects. The log does not show an Undo command from the browser.
- **Fix:** with the browser closed, Main + Cue passed three times in a row and all six layouts recorded; Modwerk's guide says to close paired tabs before a native USB Audio trial, and the site now leaves another session's USB Audio trial running when the unit reconnects.
- **Status:** worked around
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1121}
- **Rule:** A88
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-bases-0710-0712-unused-module-cost-usb-audio-as-a-module-os-140c-2026-111921-modwerk-1121)

### I178. Analog BD stayed silent after a rolled-back trial until a power cycle (Modwerk base 0.7.9)
- **Unit:** Octatrack (field report #1736), Modwerk base 0.7.9; reproduced on an MKII with a development copy of the beta base, 2026-11-19
- **Seen:** a trial that took out Analog BD (or Sidechain, or Output Matrix) to make room for another module was rolled back; Analog BD was listed again and could be picked but made no sound until a power cycle.
- **Cause:** the base released the module's DSP engine for good while the trial was still open.
- **Fix:** base 0.7.10 keeps the module ready to come back until the trial is kept or rolled back, while still giving its DSP room to the trial. Release candidate on an MKII: the kick measured -19.3 dBFS on T4 before and after a 60 s trial that removed Analog BD and added Vibrato.
- **Status:** fixed in 0.7.10. The release candidate ran from RAM on an MKII: the kick measured -19.3 dBFS before and after the trial (`docs/verification/2026-11-19-octatrack-0710-checks.md`) {modwerk-1121} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1121}
- **Rule:** A54
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-bases-0710-0712-unused-module-cost-usb-audio-as-a-module-os-140c-2026-111921-modwerk-1121)

### I179. A VECTOR trial's Undo left the loader in recovery until a power cycle (Modwerk 0.7.11 development image)
- **Unit:** Octatrack MKII, OS 1.40C, 0.7.11 development image `fac15232`, VECTOR 0.3.2 alone in a 30 s stopped whole-set trial, 2026-11-20
- **Seen:** the rollback left the loader in recovery; a fresh connection and `recover` failed too. After the owner's power cycle the flashed 0.7.9 base and its ten modules were intact.
- **Cause (partly found):** before removing a departing track machine the loader checked its stock menu definitions as they read with the machine still patched in, so it saw the machine as still in use. The log did not name the reference that blocked.
- **Fix:** the loader now judges a departing machine's menu entries as they will read after its stock handlers return, and still checks cached callbacks and every Part live. Five later VECTOR trials (stopped and after playback, three builds, the release candidate included) rolled back normally.
- **Status:** fixed in the 0.7.11 release. The five later trials ran on the unit through the USB loader, the release candidate RAM-booted (`docs/verification/2026-11-20-octatrack-vector-undo.md`) {modwerk-1121} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1121}
- **Rule:** A54
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-bases-0710-0712-unused-module-cost-usb-audio-as-a-module-os-140c-2026-111921-modwerk-1121)

### I180. A project load after a card restore stalled the DSP (Modwerk 0.7.9 development base)
- **Unit:** Octatrack MKII, OS 1.40C, 0.7.9 Tracks Post development base `c6345a32`, six modules (Tape Echo, Euclid, LOFI2, Sidechain Compressor, POLY8, Slow LFO) restored from the card, 2026-11-19
- **Seen:** the first load from one project to another (stock SPRING REV on T1 FX2 and SPATIALIZER on T5 FX1 in both) stalled the DSP twice before PLAY. The same load passed once without modules and four times with the same modules sent over USB.
- **Cause (narrowed):** the base's DSP manager began changing which effects the DSP held while the bank and Parts were still loading: at the stall core 0 had bound SPATIALIZER and the manager waited for core 1's SPRING REV bind, with the incoming effect map not yet published. Why the frame edge went missing is open.
- **Fix:** a gate that continues open requests but starts no new plan until the whole effect map is loaded (base 0.7.11). On 0.7.11 two restoring boots loaded with no extra DSP packet or commit; shipped 0.7.10 did not stall in two tries either but made the same residency changes the stall trace had shown.
- **Status:** fixed in 0.7.11; the stall itself did not reproduce on 0.7.10
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1121}
- **Rule:** A89, A56
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-findings-bases-0710-0712-unused-module-cost-usb-audio-as-a-module-os-140c-2026-111921-modwerk-1121)

### I181. The digikit MODULES page froze a Syntakt: it used the Digitakt II key ids
- **Unit:** Syntakt, OS 1.42, digikit `device` image, 2026-11-20
- **Seen:** DIGIKIT > MODULES showed an empty list ("NO STORE") and afterwards no key worked, not even NO; the unit needed a power cycle.
- **Cause (reproduced in the emulator, also on a blank card):** the list page replaces the stock key handler and compared key ids with the Digitakt II values (YES 10, NO 12, RIGHT 15). An empty list passes only NO to the stock handler. On the Syntakt the firmware key index 12 is YES and NO is 13 (decoder table `0x401d7a48`), so NO was swallowed with every other key.
- **Fix:** key ids and flag bits per device in the device file (Syntakt YES 12, NO 13, RIGHT 17, LEVEL push 48); an empty list now swallows only YES and RIGHT and passes every other key to the stock handler; the build refuses a device file without the key table. A test compares the ids with the stock decoder table.
- **Status:** fixed; the fix ran in the emulator, a flash of the fixed build is not reported as the cause check
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause) {digikit-1121}
- **Rule:** A86
- **Fact:** [devices/syntakt.md](devices/syntakt.md#digikit-on-a-syntakt-unit-section-7-packed-bootstrap-stage-key-ids-card-capacity-write-guard-os-142-2026-111921-digikit-1121)

### I182. The first digikit store on a Syntakt lay beyond the unit's card
- **Unit:** Syntakt, OS 1.42, first digikit `device` build, 2026-11-19/20
- **Seen:** the runtime reported `CARD_TOO_SMALL` and had no store; nothing was written (the check refuses every write before a sector is touched).
- **Cause:** the store reused the Digitone II range (sectors `0x800000-0x2e1a000`, made for the 32 GB part the emulators model), but the unit's eMMC is the 1.82 GiB part (`0x3a4000` sectors, the smallest the firmware's part table lists; the table is not enforced at boot).
- **Fix:** a fixed 512 MiB store at `0x200000-0x300000`, above every stock sector (below `0x180000`) and below the smallest listed capacity, checked at boot against the driver's capacity getter; INFO and HEALTH show the capacity. On the unit the new store took uploads, listing and removal, and a content module ran from it.
- **Status:** fixed (confirmed on the unit)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {digikit-1121}
- **Rule:** A87
- **Fact:** [devices/syntakt.md](devices/syntakt.md#digikit-on-a-syntakt-unit-section-7-packed-bootstrap-stage-key-ids-card-capacity-write-guard-os-142-2026-111921-digikit-1121)

### I185. A FLEX take level built in by ear was 12 dB too loud (dn2mk2 v0.63-v0.64)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.63 (and v0.64), a tester's unit, measured about 2026-11-20
- **Seen:** a FLEX take of a single track played about 12 dB louder than its source at GAIN 0; with every level at 127, recorded through a DAW over USB, a take matched its source at GAIN -12.
- **Cause (from the project's notes):** v0.63 built +24 dB into such takes because GAIN +24 had matched a take to its source by ear on the owner's unit; that number had been judged on another firmware, not on the mod build that shipped it.
- **Fix:** v0.65 builds in +12 dB (`TRK_HW_DB` 12); users who set FLEX tracks to GAIN -12 are told to set them back to 0. RIFT v0.13-v0.14 ported the +24 and still ship it.
- **Status:** fixed in dn2mk2 v0.65 and in RIFT v0.21, which took over dn2mk2's later levels
- **Fix checked:** unit
- **Severity:** audio
- **Later (2026-11-22):** disputed. dn2mk2 v0.68 goes back to +24 dB for track takes and also builds +24 dB into MAIN and IN takes, after the owner measured on v0.67 (pattern volume 100, compressor off) that +12 needed 12 dB more. That contradicts the tester's measurement (all levels 127, recorded through a DAW over USB); RIFT v0.13-v0.17 ship +24 dB for track takes, the same as dn2mk2 again, and +12 dB for MAIN and IN. See [O48](CONFLICTS.md). `[hw]` (both measurements) {dn2mk2-1122} {dn2-rift-1122}
- **Evidence:** `[hw]` (tester's measurement) {dn2mk2-1121} {dn2-rift-s0102}
- **Rule:** G8
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I186. A user machine that loaded samples between hits reset a Sidecar Pi 5 (WAVESURFER 1.0.0)
- **Unit:** Analog Rytm MKII with the Sidecar expander on a Raspberry Pi 5, Sidecar firmware 0.5.1, community machine WAVESURFER 1.0.0 (a user's setup), reported by 2026-11-21
- **Seen:** frequent resets of the Sidecar, with USB drops, when an LFO moved WAVESURFER's sample, bank, first-row or bank-size knobs; long or large samples (over about 12 MB or 60 s) went with USB drops and resets too.
- **Cause (from the package's README):** in 1.0.0 every knob change asked the Sidecar for the selected sample, so a modulated knob made it load several samples a second from the SD card; long, heavy card reads are the common factor. The Sidecar side of the reset is not explained.
- **Fix:** WAVESURFER 1.0.1 asks for a sample only when a trig comes in (or for the one playing); the README asks for samples under 12 MB and 60 s.
- **Status:** fixed in the package (1.0.1); the Sidecar's own behaviour under heavy card reads is open.
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` (user report in the package README) {sidecar-machines-1122}
- **Rule:** A90
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I187. Panel froze after a Grain trial, and a later RAM boot hung (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base 0.7.11 development twin, a Grain draft (two voices) on track 5, no CF card, MIDI and 20-channel USB capture, 2026-11-21
- **Seen:** after 61 s of play and STOP the audio frames kept running but the UI tick stayed stuck for at least 27 s; the machine chooser never confirmed Flex, and the USB rollback and RAM restart could not finish. A power cycle restored the production base. Separately, a RAM boot back to the shipping base after the Grain timing runs (no module live) hung on the startup animation with no controls and no USB, and the log kept no crash or stall record; a power cycle with the card booted the flashed base.
- **Cause:** open. The trace shows no faulting UI address; a redundant per-track source rewrite on the next UI tick was removed as a suspect, but the emulator did not reproduce the freeze. A stock-Flex control run did not freeze.
- **Fix:** none yet.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1122}
- **Rule:** A29
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I188. Window stubs placed inside DARK REV's buffer stopped the DSP (octabam test images)
- **Unit:** Octatrack MKII, OS 1.40C, octabam diagnostic images (P1, D4), 2026-11-21/22
- **Seen:** image P1 booted with the DSP frame count at 0 for 90 s, twice; D4 stalled 6.6 s into its run with no DARK REV picked.
- **Cause (found from the build map):** SIDECHAIN_COMPRESSOR's hook stubs had grown past `0x33fff` into the FX2 slot at `0x34000`, which DARK REV fills up to slot + `0x3da2`. The window believed free, `0x33da3..0x37eff`, is really two gaps: `0x33da3..0x33fff` and `0x37da3..0x37eff`. The results of those diagnostic builds for I170 were discarded.
- **Fix:** octabam's build refuses a window record inside the extent of a guarded reverb's slot.
- **Status:** fixed (build gate)
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1122}
- **Rule:** D11
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I189. v0.5 release check: 3 of 32 program changes were not applied (octabam)
- **Unit:** Octatrack MKII, OS 1.40C, octabam v0.5 images `octabam`, `octabam-verbs` and `octabam-bus` built from `main` at `382a478b` plus the release commit, booted by REMIX SWITCH from the flashed image (none flashed), 2026-11-22
- **Seen:** the 32-program-change soak left 3 of 32 changes unapplied on `octabam`, 0 on `octabam-bus`, and 0 on `octabam-verbs`, which still logged 32 bad DSP records (one per transition, when the dearest layouts loaded). The meter, transport, USB and DSP-watch checks passed on all three. The long mixed soak did not complete on any image.
- **Cause:** not given. v0.4 had applied 32 of 32 in the same soak (2026-11-08).
- **Fix:** none. v0.5 was tagged with this result, with the DARK REV stall (I170) as a known fault, and with module changes made after the tested commit that never ran on a unit.
- **Status:** open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {octabam-1123}
- **Rule:** A51 (related: A18, I170)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I190. A SMEAR note silenced the whole Digitone II until a reboot (RIFT v0.16/v0.17)
- **Unit:** Digitone II, OS 1.11, RIFT v0.16 and v0.17 (gated in the emulators), the owner's and a tester's units, 2026-11-22
- **Seen:** a SMEAR note gave a short burst, then the whole output went silent, every other machine with it, until a power cycle; projects were unharmed. PLATEAU (v0.17) also did nothing while other tracks played. Separately, the first start after a flash could leave ORGAN silent until one more power cycle.
- **Cause (author's analysis):** SMEAR's vocoder (VOC) jobs cost 200,000-260,000 cycles a block on a cost model of the unit (instructions plus memory waits, fitted to the idle frame's measured 416k of 667k cycles), which runs the DSP past its frame. The frame guard expected each voice to cost what its last block cost, and VOC's light blocks kept that figure low, so a heavy block was let through. PLATEAU was dropped for the rest of a note whenever the guard was short of time.
- **Fix:** v0.18 (2026-11-22) turns VOC off, makes the guard expect a voice's peak cost, adds an output guard that replaces any block that is not finite or runs away with silence and restarts that voice, and skips PLATEAU only for a block with no room. The release gate now prices every machine's worst block on the unit's cost model (`rcost`) and checks non-finite blocks (`sanitize`). The fix itself is gated in the emulators only.
- **Status:** fixed in v0.18 (not yet confirmed on a unit)
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` (owner and tester) {dn2-rift-1123}
- **Rule:** A35
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I191. The UI stopped during playback with six modules installed (Modwerk base 0.7.13)
- **Unit:** Octatrack (model not stated), OS 1.40C, released Modwerk base 0.7.13, six modules including Tape Echo and E-Verb, a tester's field diagnostics, 2026-11-22
- **Seen:** the UI tick stopped during playback while the audio frame interrupt kept running long enough to record the freeze; the CPU meter read about 78 %. The incident and its installed set belong to the same boot. At the next start all six modules were restored. An earlier boot on base 0.7.12 with only Tape Echo and E-Verb installed showed the same symptom.
- **Cause:** unknown. The record gives the set and the transport state but not the last action or where the UI stopped making progress; the overlap in installed modules does not show that either effect is responsible.
- **Fix:** none yet; Modwerk needs the action and the point where the UI stopped in the next record.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` (field record) {modwerk-1123}
- **Rule:** A29 (a field record with the set and transport state alone did not find the cause; compare I163, I187)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I193. Drum Mode kept the trig keys from the stock SCALE menu and covered the PTN/BANK LEDs (Digitone mk1)
- **Unit:** Digitone mk1, OS 1.44, Drum Mode 0.10 on elekloader core-dn1 5.3, the author's unit, 2026-11-22
- **Seen:** in the SCALE menu (FUNC + PAGE) the trig keys played pads instead of setting the number of steps; only PAGE and the knob worked. While PTN or BANK was held the trig keys showed the pads, not the stock's pattern and bank LEDs. The emulator test sets had passed.
- **Cause (from the project's notes):** Drum Mode handed the trig keys back to the stock only while PTN or BANK was held, the pattern/bank select was open or a chain's key was held; the SCALE menu was not on that list, and its LED painting ignored all of these states. The emulator tests did not cover either case.
- **Fix:** 0.10.1 leaves the trig key LEDs to the stock in those states; 0.10.2 leaves the trig keys and their LEDs to the stock while the SCALE menu is open. `test_stock_keys.py` grew from 25 to 33 checks.
- **Status:** fixed; confirmed on the unit with 0.10.6 (2026-11-24) {drum-mode-1125}
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {drum-mode-1123}
- **Rule:** A59 (test in the mode the user plays: a mod that takes stock keys must list every stock mode and menu that uses them and test each)
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I194. A MIDI track showed "Drum Mode off" and then could not be used (Drum Mode 0.10)
- **Unit:** Digitone mk1, OS 1.44, Drum Mode 0.10 on elekloader core-dn1 5.3, the author's unit, 2026-11-22
- **Seen:** on some MIDI tracks the screen showed Drum Mode turned off, and the track could not be used after that.
- **Cause (2026-11-24):** not a bug. The stock keeps the last page open across a track change, so the DRUM page of a Drum Mode track stayed on screen on a MIDI track without Drum Mode, which ignored its knobs and gave no hint how to leave it. {drum-mode-1125}
- **Fix:** the DRUM page now reads DRUM MODE IS OFF on such tracks, and the MANUAL's troubleshooting explains it.
- **Status:** closed (not a bug)
- **Fix checked:** none
- **Severity:** function
- **Evidence:** `[hw]` (author's report) {drum-mode-1123}
- **Rule:** C11 (record the steps on the unit; nothing more is known yet)
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I195. Stock Rytm samples played under Sidecar machines (Rytm firmware 0.4.4/0.5.0)
- **Unit:** Analog Rytm MKII with Sidecar, Rytm firmware 0.4.4 (a user's unit; reported before 2026-11-22)
- **Seen:** the Rytm's own samples sounded under PLAITS and SOPHIE.
- **Cause (read from the code and shown in the emulator):** page 2 of every Sidecar machine is the sound's sample words 17-24, and the stock sample player renders them for every voice. The mod zeroed the voice's sample gain (`0x80007000 + 8 x voice`), which scales buffer B only. The layer's output S (`0x800067f8 + 128 x voice`) is written by `sample_render` after the machine renders, so the machine cannot clear it.
- **Fix:** Rytm firmware 0.5.1.1: a detour at the mixer call zeroes S of voices under a Sidecar machine, and the stock sample player skips its resampler and filter for those voices (also some Rytm CPU back). A stock track's sample-only trig on a shared voice still plays. The mirror case (a stock-latched engine and a sample-only trig from the Sidecar track) still plays the Rytm sample.
- **Status:** fixed in 0.5.1.1 (emulator; no unit run stated).
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (user report) / `[emu]` (cause and fix) {sidecar-mods-1123}
- **Rule:** A85 (a mod machine that stock sees as another machine must handle stock's layer for it); also A59 (check against the audio output, not a gain word)
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#sidecar-0511-and-rytm-firmware-0511-mkii-os-174-2026-11-22-sidecar-1123-sidecar-mods-1123)

### I196. A compressor's GR meter raised MAIN CPU through screen repaints (Synfact comp-st 0.2.0, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.4.0 with comp-st 0.2.0 (the owner's unit), 2026-11-20/21
- **Seen:** MAIN's CPU reading rose a lot while the COMP page was open.
- **Cause (counted in the emulator):** not the DSP. Every meter change asked for a repaint, and each repaint recomposes every visible view of the double-buffered screen (about 30,000 instructions for the COMP page). With drums the meter asked on 24-26 of the 30 UI ticks a second.
- **Fix:** comp-st 0.3: the meter repaints at most every third tick (10 Hz) and ignores 1-pixel moves except to zero; 8-10 repaints a second with drums, none with a steady signal.
- **Status:** fixed in 0.3 / 1.0.0 (emulator count); the CPU drop is not measured on the unit.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause and fix) {synfact-1123}
- **Rule:** A65 (judge the budget by the playing load, the module\'s own UI cost included; rate-limit redraw requests)
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-screen-redraw-cost-stereo-inside-the-audio-chain-edma-self-link-os-142-core-250-2026-11-2122-synfact-1123)

### I197. An eDMA block without a self-link moved only its first 16 bytes (Synfact stereo tracks, Syntakt)
- **Unit:** Syntakt (the owner's unit), Synfact stereo engine development build, 2026-11 (before samplers-st 1.6)
- **Seen:** a block sent by AUDIO eDMA channel 46 to the shared window never arrived whole: only the first 16 bytes (sequence, mask, shifts) reached it, never the tag; the profile written by the CPU did arrive. Synfact went back to copying word by word (about 6 % of the block against 5.1 % with DMA).
- **Cause (as the docs state it; how it was found is not said, the fix copies stock's channel 47 TCD):** the TCD set CITER 35 without the channel link; a software start runs one minor loop of 16 bytes. Stock's channel 47 links the channel to itself.
- **Fix:** samplers-st 1.6 sets CITER/BITER `0xdc23` (ELINK to channel 46, 35 loops of 16 bytes).
- **Status:** fixed in 1.6 (emulated TCD check); not stated on a unit.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (16-byte failure) / `[emu]` (fix) {synfact-1123}
- **Rule:** D13 (trap register: a software-started ColdFire eDMA channel runs one minor loop unless it is linked to itself)
- **Fact:** [devices/syntakt.md](devices/syntakt.md#synfact-screen-redraw-cost-stereo-inside-the-audio-chain-edma-self-link-os-142-core-250-2026-11-2122-synfact-1123)

### I198. Tape Echo froze an Octatrack MKII after the frame budget was exceeded (Modwerk 0.7.14 development base)
- **Unit:** Octatrack MKII (the owner's unit), OS 1.40C, Modwerk 0.7.14 development twin with an 11-module set, 2026-11-21
- **Seen:** the meter admitted Tape Echo; the longest frame reached 134 % and 165 renders were skipped. About 3 s into the next PLAY MAIN froze: USB audio looped 250 ms for 9 s, then the unit and a second interface on the same hub left USB.
- **Cause:** Tape Echo's work runs at interrupt level 5 and cannot be shed; the admission check looked at the mean load, while dropped renders depend on the longest frame.
- **Fix:** base 0.8 admits modules by frame time (renders capped at 122 %) and adds a frame-deadline event; Tape Echo 0.1.9 took an overload scene from 139 % to 130 %.
- **Status:** mitigated in base 0.8 (unit runs on development twins).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1124}
- **Rule:** A65 (budget by the playing load; on the Octatrack judge the longest frame, not the mean)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I199. A pattern change made a late frame entry and the Octatrack DSP stopped (Modwerk 0.8 development twins)
- **Unit:** Octatrack MKII (the owner's unit), OS 1.40C, Modwerk 0.8 development twins, 2026-11-22 (stalls 49, 50, 55 and 56)
- **Seen:** after a pattern change a 477-498 µs frame was followed by an entry 147-162 µs late, and the DSP stopped; a power cycle was needed.
- **Cause (measured on the unit):** an entry that comes too late breaks the DSP frame exchange for good.
- **Fix:** base 0.8 holds an entry 80-190 µs late until it is 190 µs late, so the DSP skips one frame (a click) instead of stopping; with the 122 % render ceiling 20 switches ran on. Entries later than 190 µs cannot be held. A tester's MKI on 0.7.12 froze its UI after a 513 µs frame and an entry 172 µs late; not reproduced on an MKII, open.
- **Update 2027-01-02:** in a later comparison on an MKII (2026-12-23), entries forced about 100 µs late still stopped the DSP with the 190 µs hold in place: 6 stops in 172 entries. {modwerk-s0102}
- **Status:** mitigated, not solved; the MKI case is open
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1124} {modwerk-s0102}
- **Rule:** A65
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I200. New machines ran the Syntakt AUDIO CPU to 99 % (Synfact SY MnM and MD MACHINEDRUM)
- **Unit:** Syntakt (the owner's unit), OS 1.42, Synfact banks 0.37-0.42 and SY MnM 0.6.1, 2026-11-21/23
- **Seen:** SY MnM's FM+ STAT, PAR and DYN on three tracks plus five ONE SHOT read 99 % AUDIO; DENS's in-machine stereo chorus beside seven stock tracks read 99 %; MD's PI-RC or PI-RS voices with two or three SWARM, CY ALLOY, ONE SHOT, SY TOY, SY CHORD and SY TONE tracks read 99 % and the audio broke up.
- **Cause:** the machines' per-sample cost, measured against the unit's own readings (see the cost model on the device page).
- **Fix:** SY MnM 0.7.0's lighter FM+ backend (-25 % instructions, emulator), DENS's chorus removed (the stock Chorus FX instead), PI voices at 22.05 kHz from bank 0.40 (the same projects then read 95 % with no break-up). md-st 0.3 also struck through voices that did not fit its CPU budget; md-st 0.4 (2026-12-01) removed that budget, so an overload can be heard again. 2026-11-24..12-01 (OS 1.42, the owner's unit): one PI voice beside seven stock tracks read 91-97 %; the mixed PI kit read 99 % with break-up before eight PI tracks fit; eight TRX-CY read 89 %, and the mixed TRX kit fit after several banks; eight EFM types read 99 % with underruns until EFM-BD/XT/CP/RS moved to 22.05 kHz, then all eight fit.
- **Status:** fixed on the unit for MD (PI, TRX and EFM); no CPU reading for the final banks; FM+ re-check on a unit not stated.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {synfact-1124} {synfact-1202}
- **Rule:** A65
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I201. A pattern write to a blank Analog Four pattern failed its readback on the kit byte (digi-roll-studio)
- **Unit:** Analog Four MKI, OS 1.56 (build 0204), 2026-11-23
- **Seen:** a track write to A16 of a blank pattern read back different in one byte; the tool restored the original byte for byte.
- **Cause:** a blank pattern holds 0xFF as its kit reference; after a note write the unit stored 0 there.
- **Fix:** track writes now refuse a pattern with an unset kit reference before anything is sent (v0.6.0/v0.6.1).
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {digi-roll-1124}
- **Rule:** F3 (read back and byte-compare; it caught this)
- **Fact:** [devices/analog-four-keys.md](devices/analog-four-keys.md)

### I202. COPY PROJECT copied a stale saved state into a new Octatrack project (octabam)
- **Unit:** an Octatrack (model not stated), OS 1.40C, octabam COPY PROJECT first version, 2026-11-24
- **Seen:** the new folder made by SAVE TO NEW held the old project's `bank02.strd`, older than the take that had changed `bank02.work`, so reloading the saved state brought back the old bank.
- **Cause:** the module copied every sidecar file, `.strd` included, after stock had written only `.work` files.
- **Fix:** `.strd` files are no longer copied; SAVE PROJECT writes the new project's own.
- **Status:** fixed in source; the fix has not run on a unit.
- **Fix checked:** source
- **Severity:** data-loss
- **Evidence:** `[hw]` (symptom) {octabam-1124}
- **Rule:** C11 (recorded); see SB37 for stock's own message on the same path
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I203. USB DISK MODE copies came out with USB-MIDI clock packets in them (octabam USB)
- **Unit:** Octatrack, OS 1.40C, octabam USB module with CLOCK SEND on, November 2026 (model not stated)
- **Seen:** files copied off the card over USB DISK MODE had their first 4 bytes at a 64 KB boundary replaced by `0f f8 00 00` on about 2 % of blocks; the file on the card was intact.
- **Cause:** stock's unused USB-MIDI buffers (packets at `0x4ecc8000`, receive at `0x4ecc9000`) lie inside the mass-storage read buffer that starts at `0x4ecb8000`; the module had brought those dormant buffers into use, so clock packets landed in data being sent to the host.
- **Fix:** USB MIDI pauses while the host holds the medium (medium word `0x460bb422`).
- **Status:** fixed; measured on an MKII. The image before the fix had 79 of 3,306 blocks wrong, the fixed one none.
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {octabam-1125} {octabam-s0102}
- **Update 2026-11-30:** Modwerk's base 0.8.4 holds USB MIDI while DISK MODE is open; on an MKII twin a 20 s card mount on a Mac kept the link up and stock left DISK MODE by itself after the eject. {modwerk-1130}
- **Rule:** A92
- **Fact:** [devices/octatrack.md](devices/octatrack.md)
- **Update 2026-11-28:** measured on an MKII: a pre-fix image corrupted 79 of 3,306 blocks (65 of them with `0f f8 00 00`), the fixed image and the flashed release candidate R1 none. It needs 1 MB host reads with the cache bypassed; 64 KB reads do not trigger it. Status: fixed, `[hw]` {octabam-1128}

### I204. FRAME GUARD clicked on nearly every bar on an Octatrack MKI (octabam)
- **Unit:** Octatrack MKI, OS 1.40C, octabam FRAME GUARD, November 2026
- **Seen:** with 8 recorders and 8 voices a click came on almost every bar start, and the USB audio stream lost 16 frames each time.
- **Cause:** every bar start made the next frame entry 127-134 µs late; such entries recover by themselves, but the guard's lower edge at 110 µs held them back. Measured on the MKI: entries 146.8 and 149.8 µs late stalled the DSP, one 129.5 µs late ran on.
- **Fix:** the lower edge moved to 140 µs.
- **Later (2026-11-27):** the 140 µs edge let an MKII stall at 135.6 µs, so the edge went back to 110 µs and this click returns on the MKI ([I232](#i232-frame-guards-raised-edge-let-an-octatrack-mkii-stall-octabam)). {octabam-1127}
- **Status:** superseded: reverted to 110 µs on 2026-11-27 (I232).
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` (measurements) {octabam-1125}
- **Rule:** A56 (measure a timing window on each model)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I205. Modwerk USB Audio INPUTS failed on Windows 10 with Code 10
- **Unit:** Octatrack, OS 1.40C, Modwerk base 0.8.1 with USB Audio 0.4.0, a user report 2026-11-24
- **Seen:** with INPUTS on, Windows 10 showed the audio device with error Code 10; on macOS it worked.
- **Cause:** the OUT stream is asynchronous with implicit feedback taken from the EP3 IN stream, which Windows' own USB Audio 2.0 class driver does not support.
- **Fix:** none yet; the docs say keep INPUTS OFF on Windows.
- **Later (2026-11-27):** USB Audio 0.4.1 uses an adaptive EP3 OUT endpoint; Windows 11 showed the same Code 10 with 0.4.0 and accepts 0.4.1. Windows 10 is not retested. `[hw]` {modwerk-1127}
- **Status:** fixed on Windows 11; Windows 10 not retested.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (user report) {modwerk-1125}
- **Rule:** A93
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I206. Songbook overwrote book 1 with book 2 (Modwerk, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk Songbook draft, 2026-11-19
- **Seen:** switching books wrote book 2's arrangements over book 1.
- **Cause:** a project LOAD or RELOAD is two card jobs (`0x40085276`, then job 27 `0x40085342`), and the module acted between them.
- **Fix:** act only after `ev_project_new`; tested on the MKI on 2026-11-22.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-1125}
- **Rule:** A57 (treat a stock load as several card jobs and act after the last)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I207. Arranger edits made without stock's routines: a scene shown but not heard, scrolling broken (Modwerk, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk Smart Reload and Arr Rows drafts (base 0.7.13), 2026-11-22 and 2026-11-24
- **Seen:** Smart Reload wrote a row's scene and the screen showed it, but it was not heard; an Arr Rows block move left the arrangement editor unable to scroll.
- **Cause:** writing the scene bytes only changes what is shown (stock's `0x40002df4` makes it heard); the editor cursor was set directly instead of through stock's `0x400336bc`.
- **Fix:** both modules now call the stock routines.
- **Status:** fixed; both fixes passed on the developer's MKI, as the modules' `TESTING.md` files report (Smart Reload build `ec80422b2`: the row's scenes are heard at once; Arr Rows: a move past the screen scrolls along) {modwerk-1125} (audit 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1125}
- **Rule:** A50
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I209. A track set back to FLEX stayed silent (OCTA303 v8.6, aCiDtRacK)
- **Unit:** Octatrack MKI, OS 1.40C, OCTA303 v8.6, November 2026
- **Seen:** after a track was switched from OCTA303 back to FLEX it made no sound.
- **Cause:** v8.6 no longer called the stock renderer for the track.
- **Fix:** v8.7 runs the stock renderer on the last call of a START frame.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[hw]` {acidtrack-1125}
- **Rule:** A85
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I210. Sidecar features that wait for the Rytm's hello stayed off when the Pi started later
- **Unit:** Analog Rytm MKII, OS 1.74, Rytm firmware 0.5.0/0.5.1.1, Pi on Sidecar 0.5.0-0.5.1.1 (reported before 2026-11-24; unit not stated)
- **Seen:** FILL (UP + RIGHT) and other hello-gated keys did nothing, and the CONNECTED screen stayed up or came back.
- **Cause:** the modded Rytm sends its hello only when its USB port comes up; a Pi that starts or updates later never hears it.
- **Fix:** 0.5.1.2 claims FILL on the first Rytm message and again about every 2 s; a hello, if one comes, still decides.
- **Status:** fixed in 0.5.1.2; no unit test stated.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[doc]` {sidecar-1125}
- **Rule:** A94
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I211. Drum Mode's page counters and running light looked wrong on the unit (Digitone mk1)
- **Unit:** Digitone mk1, OS 1.44, Drum Mode 0.10.4/0.10.5, the author's unit, 2026-11-24
- **Seen:** the LFO page read "LFO (1/2)", the drum notes page "(2/2)" and the velocity page had no counter; the white running light, lit for half a step, looked flickery.
- **Cause:** the stock counts a mod page in the LFO group when it numbers pages; the half-step blink, which the emulator could not judge.
- **Fix:** 0.10.5 writes the whole title bar and its own counter; 0.10.6 lights the step red for the whole step, as the stock playhead does.
- **Status:** fixed, confirmed on the unit (0.10.6)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {drum-mode-1125}
- **Rule:** A59
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I212. The Synfact samplers lost their playhead line from core 2.2 to 2.6 (Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.2.0-2.6.x with samplers-st (reported by the project, 2026-11-24)
- **Seen:** the playhead line over the sampler waveform no longer showed.
- **Cause:** samplers-st looked for the AUDIO cursor record at its old fixed address `0x42100770`; core 2.2 had moved it (to `0x4404ff70`).
- **Fix:** samplers-st 1.6.2 finds the record through the core's ABI directory; the bank must be rebuilt.
- **Status:** fixed; host-tested only.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[doc]` {synfact-1125}
- **Rule:** D5 (find shared records through the platform's directory, never by a fixed address)
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I213. Synfact machine lists struck through the wrong entries after a pattern change (Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact SY MnM 0.8.1 and MD KIT 0.2 (reported by the project, 2026-11-24)
- **Seen:** after a pattern change or a cleared track the subtype lists struck through the wrong entries until every digital track had played once. COMP 1.0.0 also lost its settings at a power cycle without a save.
- **Cause:** the lists read the AUDIO-side copies of track state, which are written only when a track plays; COMP never wrote its record into the mirror container that only LFO3's notification names.
- **Fix:** SY MnM 0.8.2 and MD KIT 0.3 read the playing Kit; COMP 1.1.0 listens to LFO3's notification (needs LFO3 in the bank).
- **Status:** fixed; host-tested only.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[doc]` {synfact-1125}
- **Rule:** A82 (the same lesson on the Syntakt: read track state from the playing Kit, not from copies), E5
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I216. RIFT's RUBBER filter left a track silent after power-on (Digitone II, v0.24/v0.25)
- **Unit:** Digitone II, OS 1.11 with RIFT v0.24 or v0.25 (a user's report, 2026-11-25)
- **Seen:** a track went silent for good when RUBBER was put on it.
- **Cause:** RUBBER's filter state lives in DDR and was never cleared at power-on; leftover memory (NaN) stayed in its stages, and the DSP safety check zeroed the slot's output every block.
- **Fix:** v0.26 keeps a magic word with the state and starts clean when it is missing; a slot the safety check zeroes loses its magic too. A unit test fills the state with garbage first.
- **Status:** fixed in v0.26 (gated in the emulators); the fix is not yet confirmed on a unit.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-rift-1126}
- **Rule:** G9 (never read unwritten DDR), G8
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I217. A pattern reload brought back the wrong Drum Mode kit (Digitone mk1, Drum Mode 0.10.6)
- **Unit:** Digitone mk1, OS 1.44, Drum Mode 0.10.6 on elekloader core-dn1 5.4, the author's unit (reported 2026-11-25)
- **Seen:** after saving a pattern and changing a drum's note, a reload (FUNC + NO or RELOAD FROM PROJ) gave Drum Mode off or another pattern's newest kit instead of the saved notes.
- **Cause (from the project's notes):** a pattern keeps only its kit's number in the mod's project block, and kits were edited in place, shared and freed, so the kit a saved pattern pointed to could change or be reused after the save. Core also reported the reload before the stock's own checks, and 0.10 let go of the kits at once, so even a reload the stock refused ("Prj must be re-saved!") lost the pattern's kit.
- **Fix:** 0.11.0 pins the kits of the last 8 saved pattern tracks (never edited in place: an edit makes a copy; the oldest pin goes with `PINS FULL`), cuts the kit limit from 10 to 8 to make room, and swaps the kits only once the pattern has been read back. A 0.10 project's ninth and tenth kit are dropped.
- **Status:** fixed in 0.11.0; confirmed on the author's unit with 0.11.1 and 0.11.2 (2026-12-28)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {drum-mode-1126} {digitone-drum-mode-s0102}
- **Rule:** A95
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I218. Forcing stock's switch widget past five positions crashed an Octatrack (Modwerk Midiverb)
- **Unit:** Octatrack MKII, OS 1.40C, a development build of Midiverb I/II on a Modwerk base 0.8.x twin (the owner's unit, 2026-11-25)
- **Seen:** the unit crashed; its crash record read vector 11 with the program counter at `0x524b00a2`, which is label text taken as an address.
- **Cause:** the build pointed stock's tick (switch) widget at PROG's 24 labelled values; the widget holds five positions and read past them.
- **How found:** the crash record on the unit.
- **Fix:** PROG stays a plain dial; Modwerk's effects guide now says never to force the switch past five positions (wider selects use the wide stepped formatter).
- **Status:** fixed (the released 0.1.0-experimental does not use the widget).
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1126}
- **Rule:** A97
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I220. Midiverb's PROG did not move after a fresh pick, and a replaced trial left the track without reverb (Modwerk, Octatrack)
- **Unit:** Octatrack MKII, OS 1.40C, Midiverb development builds on a 0.8.2 base draft twin (the owner's unit, 2026-11-25; reported by the owner, then reproduced by an agent over USB)
- **Seen:** (1) after picking MIDIVERB in FX2 SETUP, PROG did not move until the FX2 page was left and entered again; (2) after a newer trial build replaced an older one on a track running it, no reverb came until the project was reloaded.
- **Cause:** (1) the base's memory box: the first NO closed only the box and left FX2 SETUP showing, where the effect has no knobs; and for slow turns the page's input layer kept the previous effect's staging, so the base's restage cleared the carried remainder at every detent. (2) a trial's rollback parks the effect: the track's live FX2 id read NONE while its Part still named Midiverb, so a new pick changed nothing; stock gives the id back only at the track's next trig or a project reload.
- **How found:** the owner's reports, reproduced by driving the unit over USB and reading the frame record.
- **Fix:** (1) base 0.8.2 draft: NO on that box goes on to stock, and the base stages the input layer too; on twin `6ff8e526` slow detents moved PROG right after a pick. (2) none in the base yet; Midiverb checks a state signature on every call as a guard.
- **Status:** (1) fixed in the 0.8.2 draft (base 0.8.1 still needs an FX2 re-entry); (2) open in the base (a known beta finding).
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1126}
- **Rule:** A54 (unload or replace a module only while nothing uses it)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I222. A USB program change made DIN's running-status bytes select patterns (octabam USB, Octatrack)
- **Unit:** Octatrack with octabam's USB module, OS 1.40C (reported by a user, octabam #1248, 2026-11)
- **Seen:** with a DAW sending program changes over USB and the Octatrack's own MIDI out looped into its DIN input, patterns nobody chose were selected.
- **Cause:** USB MIDI and DIN MIDI share one stock FIFO and framer with one running status; a USB message (always with its status byte) arriving between a DIN sender's running-status bytes replaced DIN's status, so every later DIN data byte parsed as a program change. Reproduced under the emulator port (DIN `90 3c 64 3d 64`, USB `C0 05`, DIN `3e 64` came out as a string of program changes).
- **Fix:** the USB decoder runs the framer dry, saves its state with interrupts masked, frames the USB message and puts DIN's state back; USB SysEx and realtime bytes unchanged. Gate `verify_usb_midi_din_mix`.
- **Status:** fixed in the source (unreleased); not flashed.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (the report), fix `[emu]` {octabam-1126}
- **Update 2026-11-30:** Modwerk's base 0.8.4 applies the same fix to its own copy of the receiver (host tests; the running-status case has not run on a unit). {modwerk-1130}
- **Rule:** A50 (state that two inputs share in stock must be saved and restored around anything you inject)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I223. Clyps drew from the UI tick task and left garbage on the screen after loads (KYOTI, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC test image CLB1 (the author, 2026-11-20)
- **Seen:** after track loads in the Clyps view: blank target cells (even the slot number), garbage text in the source cell, stray pixels.
- **Cause:** a new cue blink called the Clyps draw routine from the UI tick, which runs in a higher-priority task (priority 3) than the sys task (priority 1) that does all other draws; a tick draw could preempt a sys-task draw half way, sharing its text buffer and surface. The same race had been latent since earlier Clyps versions (one blank summary seen once and not reproduced). The emulator gates could not show it because they call the tick from the main task.
- **Fix:** the tick only posts a request (one message outstanding) to the sys task's queue and the UI tail draws (CL39b/CL39c); later test images flashed on the same unit showed no drawing faults, and the final V1.8BC (promoted 2026-11-25) passed every test.
- **Status:** fixed; confirmed on the unit.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1126}
- **Rule:** A98
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I224. A failed card read left Clyps' reload job busy, and every later card reload did nothing (KYOTI, Octatrack)
- **Unit:** none; KYOTI Clyps test image CLB5, OS 1.40C, found in the emulator with an injected failed read (2026-11-21)
- **Seen:** after one card read failed (a bank never saved, an unreadable file), every later card reload request returned silently, with no toast and no change, until a reboot.
- **Cause:** the job's done hook sat on the success path only, so the busy flag was never cleared after a failure; a reload of a never-saved bank from a paged view made the path reachable.
- **Fix:** the job's exit clears the busy flag on failure (CL42a) and keeps the target pending, so the next request for the same target reads it again (CL43).
- **Status:** fixed; emulator only. A user report of "card reloads do nothing" on the unit turned out to be by design (a track that already equals the card lands nothing).
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[emu]` {kyoti-1126}
- **Rule:** A54 (give a background job a way out of its own failure state)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I225. A kit bank's confirmation never showed on the unit (Synfact kitload-st, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.7 with kitload-st 0.2.1 (a contributor's draft, tried on a unit in review, 2026-11-24)
- **Seen:** after the first YES on a kit row neither the armed row's question nor the OS message popup appeared, so a LOAD or SAVE looked as if it had no confirmation.
- **Cause:** the stock Menu does not repaint after a row's action, and the OS message popup (`0x400c347c`) is drawn behind an open menu.
- **Fix:** 0.2.2 sets the view's dirty flag (`0x400ffe22`, view +0x38) when a row is armed, answered or cancelled and asks the next tick for one redraw; 0.2.4 asks in the OS's own ConfirmWindow (as CLEAR TRACK SOUND? does) instead. 0.2.3-0.2.5 not yet on a unit.
- **Status:** fixed on the unit; 0.2.0 to 0.2.5 and 0.3.1 were tried there
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {synfact-1126} {synfact-s0102}
- **Rule:** A99
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I226. A custom machine page kept the firmware's knob dial as a mark (Synfact SP WAVETBL, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.8.0 with a pre-release of SP WAVETBL (wavetable-st), the owner's first unit test, 2026-11-25
- **Seen:** turning a knob drew the firmware's dial in the lower right corner, past the page's own cleared area (x 125..127), and it stayed there as a mark; the page also cost about 27,600 instructions a draw in the emulator.
- **Cause:** the machine page cleared only its own area and let the native dial draw; the dial reaches past it.
- **Fix:** 0.1.0 paints no native dials and draws every control itself, writes pixels straight into the bitmap and redraws a moving position at most every other idle call (about 12,900 instructions a draw in the emulator).
- **Status:** fixed in 0.1.0; 0.1.0 itself not yet on a unit.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (cost) {synfact-1126}
- **Rule:** A99
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I227. RIFT's time guard showed a false CPU marker and left out voices with time to spare (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.23-v0.26 (the owner's unit, 2026-11-25)
- **Seen:** with SPALL the CPU marker stayed on most of the time; with ORGAN it stayed on and nothing was heard; only one CONTOUR voice with FDBK up played at a time.
- **Cause:** the guard expected every slot of the voice walk to cost at least 60,000 cycles on every block, and every CONTOUR voice with FDBK up its worst case (110,000). Measured costs are far lower (an empty slot 900-2,600 instructions, an ORGAN or SPALL voice under 30,000), so the guard left out the walk's last slots and flagged them while time was still free. Measured with the emulator's profiler and the project's cost model.
- **Fix:** v0.27 prices each voice at its last block x 1.25 (at least 12,000) and charges the higher floor only on the block that triggers it; in the test runner 93 voices were left out where 244 had been.
- **Status:** open again. The v0.30 release notes (2026-11-28) say the SAFE guard has left out far too many notes since about v0.27, even on light patterns; v0.30 adds a GUARD setting (SAFE, LOOSE at 3/4 of each voice's expected cost, OFF) and recommends LOOSE, and v0.31 is to make LOOSE the default.
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (costs, fix) {dn2-rift-1127} {dn2-rift-1129}
- **Rule:** A44
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I228. RIFT's sample voices and SMEAR dropped out under load with time free (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.26/v0.27 (users' units and the owner's, 2026-11-26)
- **Seen:** sample-machine voices dropped out with a few tracks playing; SMEAR cut out after 30 to 50 seconds.
- **Cause:** the guard asked each sample voice for about twice its cost on every block; SMEAR's shared sampler code could be stopped by the guard's "left out twice" rule and was then never restarted (the project's likely explanation). The release review then found that a retriggered sample voice renders twice on its trigger block, so v0.28's first floors were too low and its gate was restarted.
- **Fix:** v0.28 prices at last cost x 1.25 with a 64,000-cycle floor on a sample voice's trigger block and 74,000 for SMEAR; SMEAR's shared code always runs, and a skip sets the CPU marker. A new gate case retriggers 16 ONESHOT tracks every fourth block.
- **Status:** fixed in v0.28 (emulator); the owner's test is pending.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {dn2-rift-1127}
- **Rule:** A44
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I229. RIFT's RUBBER filter was pulled after users' units went quiet and crackled (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.24-v0.27 (users' reports, 2026-11-26)
- **Seen:** voices went quiet after a few notes, FM Tone crackled, and sound dropped out even in an empty project.
- **Cause:** not stated. RUBBER had already left a track silent from uncleared DDR state ([I216](#i216-rifts-rubber-filter-left-a-track-silent-after-power-on-digitone-ii-v024v025)).
- **Fix:** v0.28 switches RUBBER off at build time (no DSP chunk, no guard entry, no walk slot); a saved RUBBER sound loads as Multi-Mode. The code is kept for a slimmer return; its page code is still in the image.
- **Status:** withdrawn.
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` (user reports) {dn2-rift-1127}
- **Rule:** A18, G9
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I230. FLEX takes played back about one sequencer tick late (dn2mk2, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.75 and earlier (a tester's measurements on his unit, before 2026-11-26)
- **Seen:** a take recorded on a step while the pattern played came back late: 41 ms at 60 BPM, 25 ms at 90, 18 ms at 120. Users worked around it with microtime -4/24.
- **Cause:** while the pattern plays, a step's notes go out about one sequencer tick (1/6 of a step) after the step changes, but on PLAY's first step at once; the recorder started at the step change, so every take began a tick early. Reproduced in the coupled emulator (v0.75: 1,456 samples late at 81 BPM).
- **Fix:** v0.76 starts the take one tick after the step change, less 2 ms (the 2 ms from the tester's numbers); a new gate step allows 80 samples.
- **Status:** fixed in v0.76 (emulator); not yet confirmed on a unit. RIFT carries the same FLEX code and has not taken the fix yet.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (measurement) / `[emu]` (fix) {dn2mk2-1127}
- **Rule:** A100
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I232. FRAME GUARD's raised edge let an Octatrack MKII stall (octabam)
- **Unit:** Octatrack MKII, OS 1.40C, octabam main with FRAME GUARD's lower edge at 140 µs and a frame log, USB capture open (2026-11-26/27)
- **Seen:** after START or a program change from the host the frame interrupts stopped and the sequencer held, as in [I82](#i82-a-frame-interrupt-entering-about-150-µs-late-stopped-an-octatracks-dsp-frame-exchange).
- **Cause:** the entry after a 494 µs START frame came 135.6 µs late, under the 140 µs edge that I204 had set for the MKI, so the guard let it through and the DSP's frame exchange stopped.
- **Fix:** the edge is back at 110 µs (still a build option), which brings back the MKI's bar-start click (I204). The 110 µs edge has not yet run long on the image that stalled.
- **Status:** reverted in source; open (no single edge fits both models on the data so far).
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1127}
- **Rule:** A56
- **Fact:** [devices/octatrack.md](devices/octatrack.md)
- **Update 2026-11-28:** at 110 µs no stall in about 30 program changes, against 3 in about 30 at 140 µs; too few to count. `[hw]` {octabam-1128}

### I233. A retriggered recorder left a stale state, and syncs were refused until a power cycle (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk base 0.8.1 (a tester); reproduced on the owner's MKII with a twin (2026-11-26)
- **Seen:** on a stopped unit, module syncs were refused as unsafe ("stop playback or finish recording") until a power cycle.
- **Cause:** a recording retriggered while it records moves to the other recorder bank, and STOP clears only that bank, so the old bank keeps state 2 (SB44). The base read any nonzero state row as recording.
- **Fix:** 0.8.2 reads only the bank the track records into, and the refusal names the busy track.
- **Status:** fixed on a twin on a unit; not run on the release base.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1127}
- **Rule:** A102
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I234. A project came up empty at every start after a save (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk base 0.8.1 (a tester's report)
- **Seen:** at every power-up the current bank's Parts and patterns read empty until RELOAD.
- **Cause:** SB22: one saved value that stock's power-up check had to fix made stock drop the whole bank; the saved project still held the value, so a RELOAD brought it back each time.
- **Fix:** 0.8.2 runs stock's checks first, keeps their fixes and logs them.
- **Status:** fixed; the tester's case checked in the emulator only (the value is not known), a clean boot passed on a unit.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (report) / `[emu]` {modwerk-1127}
- **Rule:** A60
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I235. Sidechain silently stayed the stock COMPRESSOR beside big effects (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk 0.8.2 development twins (2026-11-26)
- **Seen:** with E-Verb and Resonator on DSP core 0, picking COMPRESSOR showed the stock page without KEY, and no message.
- **Cause:** big effect blocks had been placed in the words Sidechain's engine claims later; no free run could take the code that had to move, so the claim was refused silently.
- **Fix:** big blocks go under a soft ceiling, and a refused claim shows SIDECHAIN PAUSED / DSP MEMORY.
- **Status:** fixed on twins.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1127}
- **Rule:** A103
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I236. The Octatrack left USB after a duplex USB Audio trial was undone on Windows (Modwerk)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base 0.8.1, USB Audio 0.4.1, Windows 11 (2026-11-24)
- **Seen:** the rollback was clean, but about a second later the unit left USB; Windows showed an unknown device whose port reset failed, and only a power cycle brought it back.
- **Cause:** unknown. It happened with a kept module set loaded, after 240 s of input; three Undos the next day with an empty set did not repeat it.
- **Fix:** none.
- **Status:** open.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1127}
- **Rule:** A88, A93
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I238. Heavy machines priced on light patterns were admitted, then crackled (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C (field reports); repriced on the owner's MKII (2026-11-26)
- **Seen:** busy module sets with FM Synth or UNGEMACH were admitted, then crackled.
- **Cause:** their prices had been read on light patterns (20.4 and 14.6 points); on a medium pattern they cost 32.8 and 27.1.
- **Fix:** both repriced on a medium pattern.
- **Status:** fixed.
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1127}
- **Update 2026-11-30:** read a price against the same trigs on STATIC: trigs against no trigs read FM Synth at 3.2 % instead of 16.5 %, since the engine runs without trigs; 0.8.4 uses the measured prices. {modwerk-1130}
- **Rule:** A65
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I239. A light tap with retrig kept its roll running (Light Taps, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Light Taps build LT05 (the module's author, 2026-11-25)
- **Seen:** with retrig on, a light tap kept its roll running more or less all the time.
- **Cause:** the panel driver posts a pad release only after a real strike, and a light tap has none, so the module's soft hit was never released.
- **Fix:** LT06 posts the release itself when the pad is let go.
- **Status:** fixed. LT06 ran on the reporting user's Rytm MKII on 2026-11-25: "yes that fixes it" (the module's `TESTING.md`) {modwerk-1127} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (reported) {modwerk-1127}
- **Rule:** A104
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I240. I-cache lock refills masked audio interrupts and clicked (Synfact icache-lock-st, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core 2.9.0 with a 19-module bank including ICACHE LOCK 0.1 (the owner, 2026-11-26)
- **Seen:** intermittent clicks on a sustained tone; with only the cache refill bypassed, five minutes of playback without a click.
- **Cause:** once a second the refill masked interrupts for about 2,300 instructions and 256 cache fills while the codec DMA kept running; in the emulator a delayed audio interrupt could then pick the receive half-buffer that was still filling (the likely cause).
- **Fix:** 0.1.1 keeps audio interrupts on and defers the refill near either DMA half-buffer edge or while a render interrupt is pending; click-free on the unit with the same CPU saving.
- **Status:** fixed; confirmed on the unit.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, fix) / `[emu]` (cause) {synfact-1127}
- **Rule:** A34
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I241. A stale USB disk reply froze the UI and USB until a power cycle (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk 0.8.2-code twin, a USB Audio 0.4.2 install about a minute after a rollback (the owner, 2026-11-26)
- **Seen:** the screen and USB froze while audio kept running; only a power cycle helped. The freeze record showed the PC at `0x4001cc30`, interrupt level 4.
- **Cause:** stock's mass-storage reply sender (`0x4001cc2c`) takes transfer descriptors 4-15 of the pool at `0x46c95000` in turn and spins until the next one is inactive. A bus reset during a primed reply left a descriptor active, and stock's ring reset clears slots 4-14 but never 15; with macOS polling, the ring reached the stale slot within about 8 s. Found from the freeze record and stock's code.
- **Fix:** base 0.8.3's bus-reset hook flushes the mass-storage endpoint and clears every send slot; 30 layout reconnects ran with no freeze (before: 1 in about 25).
- **Status:** fixed in base 0.8.3 (development twins)
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1128}
- **See also:** 2026-12-05: octabam found the same stock bug with a Mac's wake as the trigger and fixed it at the loop bound ([I295](#i295-a-mac-waking-from-sleep-hung-the-octatrack-stocks-usb-bus-reset-leaves-mass-storage-slot-15-active-octabam-usb-reset-fix), SB56) {octabam-1205}
- **Rule:** A105
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I244. USB Audio buzzed on macOS after about three minutes (Modwerk USB Audio 0.4.1, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, USB Audio 0.4.1, macOS (the owner, 2026-11)
- **Seen:** after about 3 minutes the recording buzzed, with sidebands at 44100/512 Hz.
- **Cause:** with an adaptive OUT and an asynchronous IN, macOS runs both in one I/O cycle; the output slid about 2.6 frames a second until stale buffers were played. The unit's clock measured about 54 ppm slow against the Mac.
- **Fix:** 0.4.2 sends at the host's nominal rate and trims in the ring; procedure steps 6-10 passed on the MKII with macOS.
- **Status:** fixed in 0.4.2
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A107
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I245. A trial of the SEQ draft could not be rolled back (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, SEQ draft fix22 on a Modwerk base (the author, 2026-11)
- **Seen:** after SEQ had been used, the loader refused to remove it (needs recovery); a power cycle brought back the flashed base.
- **Cause:** two faults: a key handler clobbered `%d2`, in which stock's key dispatcher `0x40031734` keeps the key number, so a held flag stayed routed to the module; and a stock layer pushed above the module's layer kept a link to it after stock popped it, so the loader's UI walk saw the module as still open. Found in the emulator, the fix confirmed on the unit.
- **Fix:** fix36 saves the registers and unlinks the layer; procedure steps 6-10 passed on the unit on 2026-11-27.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A108
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I246. Seven Combo amps pushed DSP core 0 over its limit (Modwerk draft, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Combo draft on a RAM twin (the developer, 2026-11)
- **Seen:** the optimised build failed the device test: core 0 peaked at 995 per mille against a limit of 900 with seven instances.
- **Cause:** an FX2 instance on core 0 gets its buffer in the shared window, where coefficient reads cost about twice as much; core 1 did not show it.
- **Fix:** the coefficients moved into core-private X state: 740-768 per mille; seven instances admitted, the eighth refused for CPU.
- **Status:** fixed. The fixed build passed `device:test` on the unit: seven instances at once, the eighth refused for CPU (`sdk/drafts/combo/TESTING.md`) {modwerk-1128} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A109
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I247. A digital voice kept rendering for ever once it had played (Mono Synth, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Mono Synth build SM02 booted from RAM (the module's author, 2026-11-27)
- **Seen:** voices that had played kept rendering at rest: about 9,000 blocks a second for six voices.
- **Cause:** a free-running oscillator never falls below the base's -102 dB silence check, and stock's amp record stays in state 3 (decay) at rest, never -1, so neither shows that the amp has closed.
- **Fix:** SM04 estimates the amp's decay from its rate word and ends the hit itself: 0 blocks a second at rest, while a voice at DEC INF still renders.
- **Status:** fixed (RAM boot only; no flash, save or power cycle)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A110
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I248. Large Rytm module sets froze a unit on a livestream (Modwerk, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, a Modwerk set with many modules (a user, 2026-11)
- **Seen:** the unit froze during a livestream with no warning.
- **Cause:** not given; the modules' CPU costs had not been measured on a unit.
- **Fix:** set pages now warn when modules have no CPU cost measured on a unit.
- **Status:** cause open; warning shipped
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` (reported) {modwerk-1128}
- **Rule:** A8
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I249. USB DISK MODE from the cable was refused after the Octatrack sat idle (octabam REMOTE, MKII)
- **Unit:** Octatrack MKII, OS 1.40C, octabam R1 and W4 images (the author, 2026-11-18/27)
- **Seen:** the unit logged the host's DISK MODE command and a bank write, then about 3 s later a new project and bank 0, and the card never mounted. It kept refusing for 14 tries over 8 minutes and 20 minutes more; a panel key press cleared it at once (3 of 3), a REMIX SWITCH did not. After a key press it worked for about 216 s, then refused again. A request 3 s after a switch missed 3 of 4; 15-30 s after a switch it worked 6 of 6.
- **Cause:** unknown. Ruled out: the screen saver (its counter at `0x460d1a50` read awake, and zeroing it did not help), the watchdog, the sequencer and the audio capture. Whether the panel's own DISK MODE is affected is not known (H69).
- **Fix:** the host waits 15 s after a switch and retries for up to 8 minutes; a panel key press is the way out.
- **Status:** open; worked around
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {octabam-1128}
- **Rule:** A111
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I251. A scene-edit gesture on a Sidecar machine's SRC view opened the pool list instead of locking (Rytm firmware 0.5.2 rc3, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Rytm firmware 0.5.2 rc3 with Sidecar 0.5.2 (the maintainer, 2026-11-26/27)
- **Seen:** with PAGE + T15/T16 held on a Sidecar machine's SRC view, turning the source knob opened the pool list, and no readout showed.
- **Cause:** the list code ran before the scene-edit path, and the readout was drawn only when no host frame was up. Found by reading the code after the unit report.
- **Fix:** rc4 makes the source word not lockable while a side is held and draws the readout over the view.
- **Status:** fixed in 0.5.2. The design note measures the fault and the fix in the emulator (`bk_emu.py`, case `srcside`); it reports no run of rc4 on a unit (`mods/0026-remote-ui/design.md`) {sidecar-mods-1128} (checked 2026-12-14).
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {sidecar-mods-1128}
- **Rule:** A104
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I252. SMEAR SIZE 121-127 gave odd loop lengths (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.28 or earlier (a tester, 2026-11)
- **Seen:** loops came out at odd lengths at the top of SMEAR's SIZE range.
- **Cause:** SIZE kept WaveTone's coarse 0-127 range, so 121-127 scaled to 128-134 and read past SMEAR's 128-entry table. Found from the tester's report and the code.
- **Fix:** v0.29 uses a fine 0.00-120.00 range and the DSP caps the value at 127; a project saved above 120 plays the whole loop.
- **Status:** fixed in v0.29 (emulator only)
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (tester's symptom), cause `[doc]` {dn2-rift-1128}
- **Rule:** A72
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I253. A DIGIDRUM kick dropped out next to SPALL (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.28 (a tester, 2026-11)
- **Seen:** a DIGIDRUM kick played beside SPALL was left out most of the time.
- **Cause:** the time guard reserved 60,000 cycles for every drum hit, though a kick costs about 28,000; the heaviest types (SD VINTAGE, CP, CY) cost 40,000-49,000.
- **Fix:** v0.29 prices each drum type: a 36,000-cycle floor, and 62,000 on the trigger block of SD VINTAGE, CP or CY.
- **Status:** fixed in v0.29 (emulator only)
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (tester's symptom) {dn2-rift-1128}
- **Rule:** A44
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I255. The freed Syntakt stack gap was overwritten while the unit ran (Modwerk pull request #1411)
- **Unit:** Syntakt, OS 1.42, Modwerk's boot-probe build that lowers the stack by 128 KB (pull request #1411, reported 2026-11-27)
- **Seen:** a retention test filled the freed gap `0x47fe0000-0x48000000`. After boot no word had changed; while the unit ran, every one of the 32,768 tested words had changed, and the cached and uncached DDR views agreed.
- **Cause:** not named. digikit reads `0x47c00000-0x48000000` as a 4 MiB ring that stock clears at boot and writes every frame (O35, H47), which fits.
- **Fix:** none; Modwerk does not treat the gap as usable memory for a resident sequencer or any other module.
- **Status:** open (writer unknown)
- **Fix checked:** open
- **Severity:** none
- **Evidence:** `[hw]` {modwerk-1129}
- **Rule:** A43
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I256. Millions of renders were dropped with no sign to the player (Modwerk, Octatrack)
- **Unit:** Octatrack MKI and MKII, OS 1.40C, Modwerk bases 0.8-0.8.2 (shared diagnostics of 59 units, pulled 2026-11-27)
- **Seen:** the frame guard dropped 7.2 million renders in 52 of 172 playing sessions on 21 units, 18 sessions with 1,000 or more. One Amiga session lost about half of its track's sound for twenty minutes. Neither the unit nor the site told the player that sound was dropped, or on which track.
- **Cause:** by machine on the skipped track: Amiga 3.17 million, VECTOR tracks 1.73 million, Analog BD 0.85 million, stock tracks 0.61 million, WV 0.59 million, Grain 0.22 million. A machine can also reach a track past the frame-line check (a paste, a project load, LFO or scene edits after the pick).
- **Fix:** planned: a DETAIL record of which check refused, and a warning on the site above a sustained drop rate; measure the shedding machines' cost.
- **Status:** open
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` (field diagnostics) {modwerk-1129}
- **Update 2026-11-30:** base 0.8.4 judges a pasted or reloaded module machine as a pick (on an MKII a paste gave CPU FULL with the missing share, no stall) and no longer sheds tracks VECTOR writes, which play stock sample playback (0 renders skipped at a 10 % share). The site warning is not built yet. {modwerk-1130}
- **Rule:** A113
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I258. A 303 voice lost the outgoing last step on Part round trips (KYOTI BLACKPYRAMIDS_303, octabam test image)
- **Unit:** Octatrack MKI, OS 1.40C, octabam test image OCTABAM44 (BLACKPYRAMIDS_303 with VARISPEED), the author, 2026-11-27
- **Seen:** with BLKPYRAMD on T3 in pattern 1 / Part 1 and on T2 in pattern 2 / Part 2 (16-step patterns, one DSP core), the change from pattern 1 to 2 lost pattern 1's step 16. Not with the two voices on different cores, not with the same track in both Parts. Every other checklist item passed.
- **Cause (found in ot_emu by cueing round trips; single switches did not show it):** the incoming track's per-track Part pair still named the Part of its previous stint, because it had no trig in the other pattern and stock rewrites a pair only when it changes. The engine Part moves about 7 ticks early, so the voice ranked the stale pair as current a step before the boundary and the outgoing track yielded. After PLAY the pair is `0xff`, so only the second and later switches failed.
- **Fix:** on an engine Part change, a 303 track whose pair already names the new Part and that shares its core with another 303 track forgets the pair (`0xff`), as PLAY and a load do; a new gate cues four switches both ways. OCTABAM45 passed every test on the MKI (2026-11-28), and BLACKPYRAMIDS_303 was re-promoted FINAL with that runtime.
- **Status:** fixed; confirmed on the unit in the octabam form (KYOTI V1.8BC with the fix not flashed)
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, fix) / `[emu]` (cause) {kyoti-1129}
- **Rule:** A82
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-part-round-trips-reload-and-blackpyramids_303-finals-os-140c-mki-2026-11-2728-kyoti-1129)

### I259. A stereo test build sent a gain value instead of sound to the mains and FX sends (dn2mk2 v0.54-t1, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 test build v0.54-t1 STEREO (testers, 2026-11-15/16)
- **Seen:** a stereo track stayed silent, every retrigger clicked, other tracks dropped out, and the unit was silent after a power cycle.
- **Cause:** the project names it on 2026-11-28: a stereo track passed a gain level, not its audio, to the main outputs and the FX sends. The project says this most likely also explains the drop-outs and the silence after a power cycle.
- **How found:** testers' reports; the build was taken off the patcher. A new gate step compares each side of a stereo note with the same note from a mono file of that channel, at the track outputs and at the buffer the main bus and sends read; v0.54-t1 fails it.
- **Fix:** test build v0.76-t1 (2026-11-28) routes each side to the mains and sends as to the track outputs. Not checked on a unit yet; the emulator hears only the first voice after power-on, so several stereo voices, retriggers and voice stealing are untested.
- **Status:** fixed in the emulator; unit result open.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptoms) / `[emu]` (fix) {dn2mk2-1129}
- **Update 2026-11-30:** on a unit t1 also lost stereo after four notes, and t2 lost voices 9-16 ([I263](INCIDENTS.md#i263-a-stereo-test-build-overwrote-another-voices-sound-on-voices-9-16-dn2mk2-v076-t2-digitone-ii)). {dn2mk2-1130}
- **Rule:** A8
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I260. DIGIDRUM lost its first notes after a heavy machine on the same track (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift up to v0.29 (a tester, 2026-11)
- **Seen:** right after DIGIDRUM was loaded on a track, its first notes were left out.
- **Cause:** the seven machines of the voice walk share each slot's cost word, so a slot that had played a heavy FASCIA patch was expected to cost FASCIA's last cost when DIGIDRUM took it over.
- **Fix:** v0.30 stamps each cost word with its machine above bit 24; another machine's stamp, or garbage, reads as no cost.
- **Status:** fixed in v0.30 (emulator gate step); not yet confirmed on a unit.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {dn2-rift-1129}
- **Rule:** A44
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I261. SLICE sounded a step behind and played wrong slices (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift up to v0.29 (the owner, 2026-11)
- **Seen:** sequenced SLICE tracks seemed to lag a step, and a slice did not make its own sound (a kick slice heard as a rimshot).
- **Cause:** measured in the coupled emulator: every slice-locked trig reached the DSP on its own block, but started a fresh voice while the previous slice rang on under it.
- **Fix:** v0.30 plays SLICE and GRID with one voice per track, as the Digitakt II does: a new slice note fades the older voices of its track out over one block; notes on the same block (a chord) all sound.
- **Status:** fixed in v0.30 (emulator); not yet confirmed on a unit.
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause, fix) {dn2-rift-1129}
- **Rule:** A116
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I262. A fast external arpeggio froze an Octatrack running MULTI (MULTI-SAMPLER)
- **Unit:** Octatrack (the author's unit; README known issues, 2026-11-29), OS 1.40C, MULTI-SAMPLER main
- **Seen:** eight voices with a long AMP release, played by an arpeggio from an external keyboard at about 170 BPM, froze the unit. Separately, the sound stopped once while playing until a power cycle.
- **Cause:** the project says each note's start costs most of an audio block, so a dense run of note starts outruns the load guard. The cause of the lost sound is not known.
- **Fix:** 2026-12-05 (main, untagged): note starts are queued and paced across frames, a note's layer and pitch are worked out in the MIDI task, a waiting note fades the quietest voice first, and a late-frame guard and a soft load limit fade voices early. The README now says fast playing over eight ringing voices "can" stall the audio until a power cycle; the separate lost-sound report is gone. Before: a shorter release or fewer voices avoided the freeze.
- **Status:** open; a fix is in the source with no unit result stated (README, 2026-12-05) {multi-sampler-1206}
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` {multi-sampler-1129} {multi-sampler-1206}
- **Rule:** A44
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I263. A stereo test build overwrote another voice's sound on voices 9-16 (dn2mk2 v0.76-t2, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 test builds v0.76-t1 and v0.76-t2 STEREO (a tester, 2026-11-28/29)
- **Seen:** on t1, stereo samples played in stereo at first and in mono after a while. On t2, a stereo sample went mono (left side only) once the sampler used voices 9-16, and with an FM chord on the low voices the sampler could fall silent until a power cycle.
- **Cause:** t1: each stereo note took one of four stereo slots and never gave it back, so after four notes every note played the mono mix. t2: the stereo code found a voice's audio through a table that is per voice only for the first two voices; on voice 9 it wrote the stereo voice's left side into voice 5's sound and left its own voice holding a level instead of sound.
- **How found:** the tester's reports; the emulator sounds only one voice, so neither showed there.
- **Fix:** t2 (2026-11-29) frees a slot when its note's sample ends; t3 (2026-11-30) uses the table the DSP's own pan stage reads. The SHARC runner's stereo step now plays stereo notes on voices 9 and 15 and checks every voice after the pan stage against a mono run; t2 fails it, t3 passes.
- **Update 2026-12-01:** t4 fixed a packed-table read (the DSP packs two voices per word in the track table and four in the fade table; t3 stepped one word per voice), but on a tester's unit stereo samples on voices 9-16 still play the left channel only, on the main and the track outputs. The emulator cannot show it: there a voice above 8 never reaches the track mix. No new stereo build until the cause is measured on a unit.
- **Status:** open on the unit (t4). Several stereo voices at once and voice stealing are not verified on hardware.
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` (symptoms, t4) / `[emu]` (cause, fix) {dn2mk2-1130} {dn2mk2-1202}
- **Rule:** A8
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I264. MORPH's timer emptied the stock soft-timer list, and AED stopped following track changes (octabam v0.6, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, octabam v0.6 (the author's unit; MORPH is in all three remixes), 2026-11-28/30
- **Seen:** in the audio editor (AED) a track key moved the track marker but left the title and sample on the previous track, and the panel stopped redrawing while the encoders still changed parameters; leaving AED and opening it again cleared it. About half of the track changes did this. Under the port: 10 to 12 stale titles in 20 track changes with MORPH, none on stock 1.40C or with MORPH removed.
- **Cause:** MORPH's long-press timer cancelled itself with stock `UNTIMER` (`0x40031abc`) from inside its own callback when a track key was released early. The tick dispatcher (`0x4003197a`) reads the node's next pointer after the callback returns; `UNTIMER` had cleared it, so the list head (`0x460d1e08`) became 0 and every other pending soft timer was lost.
- **Fix:** v0.6.1 (2026-11-30): inside the callback MORPH clears only the slot's callback field (`0x460d5a28 + 16*slot + 8`). A gate check fails the v0.6 code. Port: no stale titles in 20 changes; unit: about 50 track changes in AED with no freeze.
- **Status:** fixed in v0.6.1; MORPH's long press itself and the octabam-verbs and octabam-bus images with the fix not yet run on a unit. 2026-12-05: octabam's HARDWARE_V07 confirms the fix ran on a unit (about 50 AED track changes, no freeze) {octabam-1205}.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (symptom, fix) / `[emu]` (cause) {octabam-1130}
- **Rule:** A117
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I265. A host-driven menu flow opened digikit's menu instead of PROJECT on a Digitakt II (digikit)
- **Unit:** Digitakt II, OS 1.17, digikit image with the DIGIKIT menu (2026-11-29)
- **Seen:** the host's project flow opened SETTINGS and pressed YES to reach the PROJECT submenu. SETTINGS opened on the row it remembered, so YES opened digikit's own menu view (`0x4021dd98`) instead.
- **Cause:** the flow assumed the cursor starts on a fixed row; stock menus remember their row. An earlier dump had said the cursor cannot be read, because it started at the View sub-object, `0x38` bytes after the Menu base.
- **Fix:** the flow reads the row labels and the selected row (Menu + `0x10`) by PEEK, finds SETTINGS > PROJECT by its label and checks after every UP or DOWN that the row moved; if not, it stops and names the menu. The layout is from a static reading of DT2 1.17 and DN2 1.12.
- **Status:** fixed in the flow; the fix has not run on a unit yet.
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` (the wrong menu) / `[doc]` (the fix) {digikit-1130}
- **Rule:** A114
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I266. RIFT's guard cut notes for good after two left-out blocks (DN2-Rift, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift v0.27-v0.31 (the owner's reports, before 2026-11-29)
- **Seen:** one FASCIA hit cut a playing SILT line out for the rest of its note; CONTOUR with FDBK above 2 cut out every RIFT voice.
- **Cause:** the guard stole a voice (silent until its next note) after it was left out for two blocks (about 1.3 ms). With FDBK on, CONTOUR's expected cost left the other voices out for two blocks, which was enough. The project says it was not a DSP crash; a new runner step reproduces it.
- **Fix:** v0.32 (2026-11-29) steals only after 64 blocks left out in a row (about 43 ms), bounds the cost easing for left-out voices and lights the CPU mark only for voices with sound to make; v0.33 keeps a note left out on its first block for one block.
- **Status:** fixed in the emulator gate; not yet confirmed on a unit. Under an overload far past capacity the last voice in the order still waits and is stolen after 43 ms (the owner's choice over fair turns).
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[?]` (the owner's reports; a unit is implied, not stated) / `[emu]` (cause reproduced, fix) {dn2-rift-1130}
- **Rule:** A44
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I267. Test boots erased which base owned the saved set, so the flashed release restored nothing (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base 0.8.4 candidates and development twins (the owner, 2026-11-28/29)
- **Seen:** after twins were RAM-booted over the release, the card's set read FOREIGN and a candidate restored no modules. The flashed release then also started with no modules, until a new sync and a power cycle.
- **Cause:** every start wrote the base before it into the boot guard's `from` field, also a twin that owned no set, so the name of the base that wrote the set was lost.
- **Fix:** `from` now names the base whose set the start picked; the pick tries the base before, then `from`. On this unit one sync was needed.
- **Status:** fixed in 0.8.4. On the unit, release `6e4f11e2` restored all 8 modules after a twin had been RAM-booted over it (`docs/verification/2026-11-27-octatrack-base-0-8-4.md`) {modwerk-1130} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1130}
- **Rule:** A120
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I268. A MIDI pause blocked module changes and a start's restore without saying why (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk bases up to 0.8.3 (field reports); the fix checked on the owner's MKII twin (2026-11-29)
- **Seen:** after the transport was paused or stopped by MIDI, PROJ > MODWERK > MODULES answered BUSY: TRY AGAIN to every switch until STOP was pressed on the unit; a start whose restore waited for that state loaded no modules and showed nothing.
- **Cause:** the base allows module changes only with the transport stopped and rewound, and a MIDI stop leaves it paused. The same message also covered a closed card gate.
- **Fix:** 0.8.4 says STOP PLAYBACK FIRST, CARD BUSY: TRY AGAIN or PRESS STOP TO LOAD MODULES, and logs a start that loaded none; a failed card read at start is retried up to three times. STOP PLAYBACK FIRST passed on the unit; the held start was not run.
- **Status:** fixed in 0.8.4 (partly checked on a unit).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1130}
- **Rule:** A121
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I269. The start's own late frames used up the late-frame log for ten minutes (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk bases 0.8-0.8.3; the fix checked on the owner's MKII (eight boots, 2026-11-29)
- **Seen:** every start logged a LATE record at second 0, before anything played. The log takes at most one LATE record in ten minutes, so real late frames after the start went unrecorded.
- **Cause:** late frame entries during the start itself were counted as an incident.
- **Fix:** 0.8.4 still counts them but makes no record, and a DETAIL record now follows each CPU or LATE record (which check refused, which kind of late entry). On the unit no boot logged a LATE at start; the first real one came after about 17 minutes.
- **Status:** fixed in 0.8.4. Boots 1232-1239 on the unit logged no LATE at start (`docs/verification/2026-11-27-octatrack-base-0-8-4.md`) {modwerk-1130} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1130}
- **Rule:** A122
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I273. A gliding performance amount and a snapping lock gave a faint overdrive hit at the hand-over (Modwerk Improved Modulation, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Improved Modulation 0.6/0.7 on the author's unit, 2026-11-26/27
- **Seen:** when a performance move recorded live was written into a lock, a faint hit about 20 dB down came on the trig where the written lock took over.
- **Cause:** a step's locks are set at once when the trig fires (`0x401209cc`), while a performance amount glides for about 22 ms; at the hand-over both acted for a moment.
- **How found:** by ear on the unit, then read from the stock code.
- **Fix:** 0.8.0 hands over from amount to lock in the audio block of the trig itself; a later check by ear showed no hit.
- **Status:** fixed (by ear on the unit).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1202}
- **Rule:** A80
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I274. An inline-assembly operand loaded a word instead of an address and hung the unit at the first note (Modwerk, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, a Modwerk digital voice (hi-hat) on the author's unit, 2026-11-28
- **Seen:** the unit hung at the first note of the new voice; the host tests had passed.
- **Cause:** the voice took a struct's address through a `"+m"` operand of GNU inline assembly, which loads the struct's first word, not its address. rytm-emu then showed a fault (vector 4).
- **How found:** run in rytm-emu after the hang.
- **Fix:** pass the address in a register operand (`"r"(&s)`), and run new assembly in rytm-emu before a unit.
- **Status:** fixed. The corrected voice passed in rytm-emu (HA18), and later builds (HA24, HA26) ran on the MKII without a hang (the module's `TESTING.md`) {modwerk-1202} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (hang) / `[emu]` (fault) {modwerk-1202}
- **Rule:** A41
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I275. A project naming a library sample that was gone failed every runtime load with AUDIO ERROR (Synfact core-st, Syntakt)
- **Unit:** Syntakt, OS 1.42, Synfact core-st 2.10.0 (unit not stated; fixed 2026-12-01)
- **Seen:** after a factory erase of the sample library and new uploads, every Sample Manager load of a project failed with AUDIO ERROR.
- **Cause:** a project slot still named a library sample the library no longer held; the runtime load treated that as fatal, while the boot load left such a slot empty.
- **Fix:** core-st 2.10.1 leaves the slot empty at a runtime load too.
- **Status:** fixed in 2.10.1 (emulator and host tests).
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[doc]` {synfact-1202}
- **Rule:** A95
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I276. Stock grew a vector that lived on the mod's stack and freed it to the heap (dn2mk2 v0.26-v0.37, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.26-v0.37 (a user report, 2026-11-02; analysed later)
- **Seen:** crashes "with arpeggiator, note edit and sampler".
- **Cause:** on a SLICE/GRID track with SLCE at NOTE, the mod handed stock `0x40034460` a std::vector on its own stack with room for 8 notes. CHORD MEMORY keys can hold up to 16 (`0x4003c17c`), so stock grew the vector and freed the stack buffer through the heap free (`0x40120270`), which corrupted the heap.
- **How found:** the emulator reproduced it on v0.37's code; it ended in an exception (vector 4 at `0x40120206`).
- **Fix:** v0.38 passes an empty vector that stock grows on the heap.
- **Status:** fixed; that this was the crash the user hit is not proven. The fix is checked in the emulator only: the UI fuzz gate runs the arp scenario and fails on any free of a stack address (`docs/user-reports.md`, B1) {dn2-rift-1202} (checked 2026-12-14).
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` (report) / `[emu]` (mechanism) {dn2-rift-1202}
- **Rule:** A124
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I277. Switching Mod from PTN to TRK in the PAGE menu stopped the unit with an exception (Modded Cycles Techno Edition v1.16-v1.18, Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13, Techno Edition v1.16-v1.18 (a user report with a photo)
- **Seen:** an EXCEPTION screen; the unit needed a power cycle. Nothing was saved or changed.
- **Cause:** not stated.
- **Fix:** v1.19.
- **Status:** fixed in emulation only.
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` (crash) / `[emu]` (fix) {mcte-1202}
- **Rule:** A8
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I278. A published mute marker in ColdFire RAM did not prove the DSP muted (octabam VOID, Octatrack)
- **Unit:** Octatrack, OS 1.40C, an octabam test unit and a contributor's MKII (2026-11-30)
- **Seen:** a mute marker published for VOID's track stayed steady while VOID kept emitting noise bursts under OTFX; single snapshots missed the bursts. Later publisher variants stalled or still leaked; one faulted (`VEC:0E`, cause unconfirmed).
- **Cause:** the marker in ColdFire RAM showed only that the ColdFire wrote it, not that the DSP read it.
- **How found:** repeated USB captures of the output.
- **Fix:** VOID uses stock's post-FX mixer cut; the gates check the main output through open, muted and reopened phases. The VOID test remix's OTFX mute ran as intended on an MKII (2026-11-30).
- **Status:** fixed; octabam's TRAPS still asks for more hardware confirmation.
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {octabam-1202}
- **Rule:** A58
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I279. PURGE SAMPLES froze DRAM builds: a copied loader moved a literal its upstream had stopped moving (OT Kyoti FW, Octatrack)
- **Unit:** Octatrack, OS 1.40C, seven KYOTI final images (fixed 2026-12-01; one confirmed on the author's MKI)
- **Seen:** PURGE SAMPLES froze the unit on DRAM builds; the emulator faulted reading `0x44000000` after 104 banks.
- **Cause:** PURGE SAMPLES walks the sample banks and stops only when a register equals the literal in `cmpa.l #0x40a955e0` at `0x400254f8`. That literal looks like the arena base but is not. KYOTI's DRAM loader, copied from octabam on 2026-10-06, moved every copy of the base literal, this one too, so the walk ran off the end of RAM. octabam had fixed the same bug on 2026-10-15 after a tester's MKII froze, and Modwerk on 2026-10-22; the copy was never re-checked.
- **Fix:** the literal is no longer moved; the seal refuses any image that changes `0x400254f8..fe`; a new tool records each copied file's upstream commit.
- **Status:** fixed; V1.8BC with the fix ran PURGE SAMPLES on an MKI without a crash.
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (octabam and Modwerk freezes, the KYOTI fix on the unit) / `[emu]` (KYOTI's own fault) {kyoti-1202}
- **Rule:** A125
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I280. VARISPEED wrote 0x50 over other machines' signatures, and WAVE tracks became FLEX (octabam v0.6.2, Octatrack)
- **Unit:** Octatrack MKII, OS 1.40C, octabam v0.6.2 (VARISPEED from KYOTI)
- **Seen:** A WAVE track became FLEX after the first 16 steps of a pattern; OCTA-303 and other machine tracks the same.
- **Cause:** VARISPEED's migration step, run the first time it sees a track, knew only BLKPYRAMD's signature. It took any other machine signature for an old park mark and wrote `0x50` into its first byte (`WV` became `PV`); the Part validator then showed FLEX. The emulator showed two more faults on signing: a PTCH value written into WAVE's first knob, and a signature on a non-FLEX track overwritten.
- **Fix:** Octabam v0.6.3 (2026-12-02) reverts VARISPEED to v0.6.1. KYOTI's fix recognises signatures by shape (two capital letters and 1) on any machine type and keeps off every machine listed in octabam's `mc_all_sigs`; octabam main pins it but has not released it.
- **Status:** fixed by revert; the shape fix is emulator only (not flashed); BLACKPYRAMIDS_303's own setup still writes `0x50` on a signed non-BP track. 2026-12-05: octabam main pins KYOTI's VARISPEED `3cec1cf`, which reads the remix's own signature list, so it keeps off only the machines that remix carries; not flashed. Side effect: on an image without WAVE or OCTA-303, a track of that machine with COMP or DRIV at 4 opens on VARI and its TUNE is set to 64 {octabam-1205} {kyoti-1205}.
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause and fix) {octabam-1203} {kyoti-1203}
- **Rule:** A126 (also A77)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I281. A muted DT-T tail followed later trigs' locks, and the first fix acted a step early (Mute Modes, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC test images; Modwerk Mute Modes 0.2.4 (a user report)
- **Seen:** In DT-T mode a muted, still ringing note changed pitch with each later step's PTCH lock (in the emulator 953, 474, 668, 581 Hz).
- **Cause:** Stock applies each step's locks for every step, not only for trig steps. The first fix (0.2.5b) gated this at the step handler call, which runs one step ahead of the trig (345 frames at 120 BPM), so a track unmuted in the sixteenth before a trig played that trig with the old locks.
- **Fix:** 0.2.5c gates at the trig's restore and apply flags (detour at `0x4000c42c`) instead.
- **Status:** fixed; MM025 BC3 passed on the MKI on 2026-12-02; the Modwerk form of the fix has not run on a unit
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[emu]` (cause) / `[hw]` (fix) {kyoti-1203}
- **Rule:** A91
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I282. Muting a NEIGHBOR chain keyed by a side-chain KEY cut nothing (Mute Modes 0.2.5 work in progress, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.8BC test image MM025 BC1
- **Seen:** Muting a NEIGHBOR track whose source was a SIDE-CHAIN KEY dropped only its trigs; the audio played on.
- **Cause:** Two rules combined badly: the chain rule moved the silencing to the chain's source, and the KEY rule handed that source back to stock; stock's cut on a chain source is heard nowhere, because stock cuts at the chain's end.
- **Fix:** 0.2.5b: a KEY anywhere in a chain keys the whole chain, which then mutes the stock way.
- **Status:** fixed; MM025 BC2 passed on the unit
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {kyoti-1203}
- **Rule:** A127
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I283. Recording a Grain track into a Flex recorder gave gaps and a click (Modwerk Grain, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk Grain 0.2.0 builds
- **Seen:** A Grain track recorded into a Flex recorder had gaps and a click.
- **Cause:** Grain plus stock's FLEX PCM copy ran over the frame budget, so the frame guard skipped about 600 Grain renders a second.
- **Fix:** Grain skips the stock FLEX reader's PCM copy (the call at `0x400041c4`) while it renders; afterwards 161 skips in about 7 minutes. Grain can no longer sit beside POLY8, which detours the same site.
- **Status:** fixed in 0.2.0; the final package has not run on a unit
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1203}
- **Rule:** A65
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I284. The working project's machines came back as FM TONE at every power-on (dn2mk2, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 (a tester, 2026-12-01)
- **Seen:** After every power cycle the active project's machines were FM TONE while its patterns survived; saved projects opened fine.
- **Cause:** Open. dn2mk2's static read found no mod code on the restore path (the mod's sectors start at `0x600000` and it writes no type). Candidates: a refused image, a power-fail dump cut short (SB51), or a machine change whose queued save job had not run before power-off. A type outside stock's LOAD bound is also reset at restore; dn2mk2 raises that bound.
- **Fix:** None yet; v0.81 adds a read-only BOOT record so the next occurrence can be told apart, and the gate now checks every machine type through stock's save and restore of the working project.
- **Status:** open
- **Fix checked:** open
- **Severity:** data-loss
- **Evidence:** `[hw]` (report) / `[doc]` (mechanism) {dn2mk2-1203}
- **Rule:** A128 (also E5)
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I285. A guest chained in without a reset lost the +Drive, and stock reformatted it (Multitone stage 1, Digitone II)
- **Unit:** Digitone II, stock OS 1.12 with Multitone stage 1 and a Wishes guest in a +Drive slot, owner's unit, 2026-11-26/27
- **Seen:** Guest boots came up without the +Drive (stock's not-ready flags set). After two failed tries the fallback stock boot formatted the whole +Drive and wrote factory content: every project, preset, kit and sample was lost.
- **Cause:** Found by reading stock 1.12 after the event and reproducing the no-reset route on the unit. Stage 1 jumped into the guest without the soft reset, after stock had already started the +Drive, so the eSDHC and its pins were left in the host's state and the guest's +Drive start-up failed. Stock 1.12's boot task formats the +Drive when sector 0 does not start with `0xBEEFBACE` (or a boot flag asks for it). Why sector 0 lost its magic is not proven.
- **Fix:** The no-reset route was withdrawn (every chain goes through the reset; receivers refuse the route); on 2026-11-29 it came back only for a stage 1 that decides before stock starts the +Drive. A format guard now asks before stock formats (NO or 60 s keeps the +Drive). After the fix 50 of 50 overnight restarts were healthy with presets identical.
- **Status:** fixed (route withdrawn, format guard). The restarts ran on the owner's DN2: 13 on 2026-11-27 and 50 overnight, all healthy with presets identical (`CHANGELOG.md`) {dn2-wishes-1204} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {multitone-1204} {dn2-wishes-1204}
- **Rule:** A129 (also A1, A2)

### I286. Loading one old stock-made project stopped the DSP with a fault tone (Digiwerk SF1M, Digitone II)
- **Unit:** Digitone II, OS 1.12, Digiwerk test build SF1M (EEEM plus stereo filter), author's unit, 2026-12-03
- **Seen:** While one old, very busy project made on stock loaded, the DSP stopped with a very high fault tone; a restart recovered the unit. Projects made on Digiwerk loaded fine; SF1E passed all tests.
- **Cause:** Open. Suspects (inferred): old sounds with a nonzero value in the hidden per-voice row that the SPRD knob reuses, or a load-time transient. To be narrowed by loading the project on a build without the stereo filter. 2026-12-10: a later project-load crash on the same project line was traced to the branch predictor in the reverb code ([I326](#i326-loading-a-project-or-turning-several-reverb-knobs-at-once-stopped-the-dsp-digiwerk-t002-t007-digitone-ii)); whether SF1M had the same cause is not stated.
- **Fix:** None yet.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-cfw-1203}
- **Rule:** A130 (also C9)

### I287. The unit froze on the OS UPGRADE screen when the cable was plugged in afterwards (Digiwerk VTEM, Digitone II)
- **Unit:** Digitone II, OS 1.12, Digiwerk build VTEM, author's unit, 2026-12-03
- **Seen:** OS UPGRADE was entered from SETTINGS with the USB cable unplugged and the cable plugged in afterwards: Transfer never listed the unit, nothing was received, the keys were dead. A restart fixed it and the next flash through the same menu worked.
- **Cause:** Open. Suspect (inferred): the mod's USB attach code runs in upgrade mode while the audio side is stopped. The upgrade receive buffer `0x4038bec0-0x4058bec0` is far from the mod's RAM.
- **Fix:** Workaround: plug the cable in before entering OS UPGRADE. 2026-12-10 (HANDOFF): no OS UPGRADE freeze seen since the single build.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-cfw-1203}
- **Rule:** A61

### I288. A sound control stored in stock's drive word clipped the grains and raised CPU (SP GRAIN, Syntakt)
- **Unit:** Syntakt, OS 1.42, synfact grain-st (SP GRAIN) first test banks, owner's unit, 2026-12
- **Seen:** SPRD above 0 clipped the grains; with PAN on, CPU A rose from 71 to 87 %.
- **Cause:** Found on the unit, then read in stock's audio interrupt: stock copies a machine's control 6 into the drive's dry/wet row word, so SPRD on control 6 sent the track through the drive's clipper, and on a stereo track the R pass ran the native drive on all eight R buffers.
- **Fix:** grain-st 0.1.0 hides control 6 at 0 and writes it to 0 every block.
- **Status:** fixed (not stated as re-measured)
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` {synfact-1204}
- **Rule:** A131

### I290. An effect machine with no envelope of its own kept rendering and the unit hung (SY RAVE 0.1.0, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Modwerk Rave Stab (SY RAVE) 0.1.0, author's unit, 2026-11/12
- **Seen:** With other modules loaded the unit hung.
- **Cause:** 0.1.0 had no envelope of its own, so every track that had once played it kept rendering for good (about 6.8 % of a block each).
- **Fix:** 0.2.0 gates on the track's AMP and goes quiet once it has closed (about 5 % a ringing voice, 14.5 % with six). One further hang right after a project load (RV16) was not reproduced; its cause is unknown.
- **Status:** fixed; one hang open. 0.2.0 ran on the author's MKII (RV16, RAM-booted): the author's kit and project played with no hang (`docs/verification/2026-12-01-rytm-rave-stab-0-2-0.md`) {modwerk-1204} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1204}
- **Rule:** A65

### I291. Stock froze opening a project that held a mod's added machine (Modwerk base, Model:Cycles)
- **Unit:** Model:Cycles, OS 1.13, Modwerk base PP02, 2026-12-01
- **Seen:** A project saved on the base with an added machine (SINE) on a track was loaded on stock; opening MACHINES froze the unit until power-off.
- **Cause:** Stock read the machine's record from before the start of its table (the added number is out of stock's range).
- **Fix:** From PP03 the base saves an added machine as CHORD where stock reads it, and a pattern file with no room left saves the lock as CHORD too; passed on the unit. This contradicts mcte's claim that stock 1.13 opens an unknown machine as CHORD (O58).
- **Status:** fixed. On the unit, the PP03 project opened on stock 1.13 without a freeze and both tracks played CHORD (`docs/verification/2026-11-23-model-cycles-base.md`, case 24) {modwerk-1204} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1204}
- **Rule:** A130 (also A128)

### I292. Guests froze after a reset cut the panel link mid-command (Multitone and Wishes, Digitone II)
- **Unit:** Digitone II, OS 1.12 with Multitone stage 1 and Wishes guests, owner's unit, 2026-11-27
- **Seen:** Mixed pages, dead keys until a power cycle, then FAILED TWICE.
- **Cause:** From code reading and the emulator: the mod's soft resets cut the panel link in the middle of a command, without stock's wait for the UART transmitter to drain (stock's reset routine waits for it; the panel controller is not reset by the soft reset). Separately, SAFE MODE inside the guest counted failed boots beside stage 1's own counter.
- **Fix:** A panel-quiet step before every reset; SAFE MODE stands down inside a guest; after a reset the panel's full state is polled. 13 plus 50 restarts were clean on the unit.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (seen) / `[doc]` (cause) {dn2-wishes-1204}
- **Rule:** A129

### I293. Retargeting stock's per-voice stage calls hung the DSP; the runner passed it (Wishes FX 1/3 swap, Digitone II)
- **Unit:** Digitone II, OS 1.12, a Wishes test build, owner's unit, 2026-11-29
- **Seen:** No sound, and the ColdFire took no frame after block 0.
- **Cause:** The build redirected stock's three per-voice stage calls (delayed-branch calls at SHARC `0x1c9459`, `0x1c95c9`, `0x1c95b4`) to its own code. The SHARC runner passed it; the exact fault on the chip is not stated.
- **Fix:** The swap is off.
- **Status:** open (feature withdrawn)
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-wishes-1204}
- **Rule:** C4, G9

### I294. A note buzzed on until power-off because stock's DSP link push stalled (Wishes DRUM test build, Digitone II)
- **Unit:** Digitone II, OS 1.12, Wishes test build (DRUM KICK on track 9), owner's unit, 2026-11-25
- **Seen:** A continuous buzz; MUTE and a double STOP did nothing; the CPU meter read 100 %; only a power cycle cleared it.
- **Cause:** Stock's DSP link push waits for an end-of-queue flag with no timeout; one transfer that never ended stopped every later push, and the SHARC replayed the same frame every block (SB52). Mechanism from the emulator and code reading.
- **Fix:** Wishes added a guard against replayed frames (a frame counter), a link watchdog that re-arms after 16 skipped pushes, and a 32 ms fade. The watchdog is not yet confirmed on the unit.
- **Status:** mitigated
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (mechanism) {dn2-wishes-1204}
- **Rule:** A132

### I297. A first bounce build called a stock routine that did nothing, and the unit restarted after UNDO (Modwerk Bounce In Place 0.1.0, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk release base with 11 kept modules, Bounce prototype 0.1.0 in a RAM trial, 2026-12-02
- **Seen:** the bounce cleared FX1/FX2 and pointed the Flex slot at the recorder buffer, but the track stayed Grain (which then played the take) and kept its old trigs. YES while stopped started the recorder at once and then cancelled. UNDO gave a harsh sound, then no playback; about 60 s later the unit restarted with no crash record.
- **Cause:** stock `0x40029754`, called as `(src, pattern, track)` after second-hand notes that call it a track write, left the track record unchanged (our page reads it as TRACK COPY). Bounce also left Modwerk's machine signature in the Part. The cause of the restart is open. Found from the trial readout and the developer's report.
- **Fix:** 0.1.1 writes the pattern record itself, to the working and the battery-backed copy, runs the machine change only when the machine byte changes, and waits for PLAY. In 0.4.0, 6 UNDOs over about 9 minutes gave no restart on the unit (2026-12-03).
- **Status:** fixed; cause of the restart open
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1205}
- **Rule:** A134 (also A126)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I298. RESET TRACK's table of fresh values was one byte off, and reset tracks went silent (Modwerk Bounce In Place 0.2.0, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Bounce 0.2.0 RAM trials, 2026-12-02
- **Seen:** after a merge, unmute and RESET TRACK, two tracks made no sound with a new sample, nor in sample preview; trigs, levels, mute and cue looked normal. Still silent after a save and a power cycle; a project reload brought the sound back.
- **Cause:** the table had seven zeros where a fresh project has six, so from byte 14 of the page-2 group (Part `+0x2f2 + 30*track`) every byte landed one field late. Which field silences the voice was not isolated. Found in the emulator by comparing the reset track's Part bytes with untouched tracks.
- **Fix:** 0.2.1 corrects the table, and the build check now compares it range by range with all eight tracks of a fresh 1.40C project's Part 1. RESET TRACK worked on 0.3.0, and RESET then UNDO restored the Part byte for byte on 0.4.0 (unit, 2026-12-03).
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, fix) / `[emu]` (cause) {modwerk-1205}
- **Rule:** A135

### I299. ENV RESET AMP's fade did not reach silence before the next hit (Modwerk Improved AMP 0.1.2, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, author's unit, test rig from RAM in a 25-module private set, 2026-12-04
- **Seen:** with nine BD trigs 250 ms apart on a voice at the top of its hold (ATK 0, HLD 4 steps), the voice was still 6 to 17 dB above silence when the next hit sounded, on BD HARD (stock), BD ANALOG and a third BD machine.
- **Cause:** from the top of the hold the pre-fade took about 7.5 ms instead of the planned 4 ms, longer than its 10-block window (6.7 ms). Measured from the rig's recording.
- **Fix:** 0.1.3 doubles the fade rate (rate words `0xb006a7ec`/`0x3006a7ec` to `0xb005a7ec`/`0x3005a7ec`); silent 4-5 ms before every later hit, also at 120 and 200 BPM retrigs. The package has not run alone on a unit.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1205}
- **Rule:** A80

### I300. SEQ wrote pitch locks in Flex units on every machine, so UNGEMACH and Analog BD played off-key (Modwerk SEQ 0.1.1, Octatrack)
- **Unit:** Octatrack, OS 1.40C, SEQ 0.1.1; found by source reading (a Modwerk issue), fix checked on MKII twins, 2026-12-04
- **Seen:** UNGEMACH and Analog BD tracks came out off-key; in the host test of 0.1.1 an UNGEMACH 34 became 39 (want 36).
- **Cause:** every track except FM/SY/CX got Flex units (5 raw steps a semitone, C at 64), but UNGEMACH uses 2 steps a semitone with C2 at 34.
- **Fix:** 0.1.2 picks the scale from the Part's machine signature (FM/SY/CX 1 step, C 64; UNGEMACH 2 steps, C 34; unsigned tracks Flex); Analog BD and THRU get no Harmony page. The author checked it by ear on UNGEMACH, Flex, Static, FM and Analog BD.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[doc]` (cause) / `[hw]` (fix) {modwerk-1205}
- **Rule:** A126

### I301. A new empty project kept Clyps' names, and its temp saves were filled for the user (KYOTI CLYPS, octabam form, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, CLYPS octabam test image 2, author's unit, 2026-12-02/03
- **Seen:** PROJECT > CHANGE > CREATE EMPTY PROJECT still showed the previous project's sequence names, and in a new project TRACK + [NO] said TEMP RELOADED instead of SAVE FIRST!.
- **Cause:** found by a static audit of stock's storage task (handler `0x4008445c`, jump table `0x40084870`): stock's empty-project routine `0x400909d8` runs on CREATE NEW, UNLOAD, EXPORT TO SET, DELETE PROJECT and before every LOAD PROJECT, and Clyps had no reset there. Every retake of the originals also refilled the temp saves.
- **Fix:** C2-AG hooks `0x400909d8` with the same clean slate as a project load; C2-AH clears the temp saves at every retake, and SAVE AS NEW retakes the originals. Test images 4 and 5 passed on the unit (2026-12-03); promoted final.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (symptom, fix) / `[doc]` (routes) {kyoti-1205}
- **Rule:** A133
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I302. After SAVE AS NEW, Clyps' edit marks stayed on screen until a key was pressed (KYOTI CLYPS, octabam form, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, CLYPS octabam test image 4, author's unit, 2026-12-03
- **Seen:** the open Clyps view kept stale "x" (edited) marks after SAVE TO NEW until a key redrew it.
- **Cause:** the retake runs on the storage task and nothing told the UI to redraw; the emulator check showed no refresh on the old build.
- **Fix:** C2-AI: each retake posts one message on the system queue, and the UI loop's tail redraws an open view. Test image 5 passed on the unit; promoted final 2026-12-03. A post into a stock queue worked here, against the general caution of A50.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1205}
- **Rule:** A99

### I303. Previews played samples that are not 48 kHz a little sharp (dn2mk2 up to v0.84, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 up to v0.84, a tester's unit, reported by 2026-12-04
- **Seen:** in the +DRIVE browser's preview and the slice editor's, a 44.1 kHz sample played about a semitone and a half high, while on a track it played at its own pitch.
- **Cause:** the previews read every sample at 48 kHz instead of at its own rate.
- **Fix:** v0.85 reads the sample at its own rate, as a ONESHOT track does; the SHARC runner now plays 44.1, 96 and 22.05 kHz samples against the model with a negative control. Not yet reported from a unit.
- **Status:** fixed in v0.85
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {dn2mk2-1205}
- **Rule:** C2

### I304. LOAD TO PROJECT loaded only the first 16 ticked samples and dropped the rest without a word (dn2mk2 up to v0.83, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 up to v0.83, a tester's unit, reported by 2026-12-04
- **Seen:** with more than 16 samples ticked in the +DRIVE browser, LOAD TO PROJECT loaded 16 and quietly dropped the others; a full pool also gave no message.
- **Cause:** not stated beyond the limit of 16.
- **Fix:** v0.84 loads every ticked sample one after another and shows POOL FULL: n NOT LOADED; the gate asks for 20 samples at once and checks all land, then fills the pool. Not yet reported from a unit.
- **Later (v0.84-t7 notes, 2026-12):** a tester's report from a unit that long samples did not load (t4/t5 builds) was the pool filling up without a word; v0.84's POOL FULL message is the answer. {dn2mk2-1207}
- **Status:** fixed in v0.84
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {dn2mk2-1205}
- **Rule:** C2

### I307. Busy JUNCTION tracks sounded crushed when the DSP ran short, with no CPU sign (DN2-Rift up to v0.47, Digitone II)
- **Unit:** Digitone II, OS 1.11, DN2-Rift up to v0.47, the owner's unit, reported 2026-12-04
- **Seen:** with many JUNCTION tracks playing busy patterns, hits sounded broken up and crunchy when the DSP ran out of time; nothing on the screen showed it.
- **Cause:** a block the voice did run cleared the hit's strike count, so the load guard let the same hit in and out block by block, and a kept strike could outrank one already sounding. The CPU sign has been compiled out since v0.41.
- **Fix:** v0.48 (2026-12-05): JUNCTION and SILT keep their strikes and are stolen after 3 left-out blocks (forgiven after 64 clean blocks); a left-out block fades from the last sample over 32 samples; hits struck together keep their order; new runner gate steps. Still open for v0.50: under heavy load CLAP and TOM play one block and a fade.
- **Later (v0.49/v0.50, 2026-12-06):** v0.49 makes JUNCTION 15-19 % lighter and rebooks a block after a strike; v0.50 adds a DSP deadline in JUNCTION, SILT and FASCIA and fades a retriggered drum hit. Both ran in the emulator and SHARC runner only; the owner's test list asks for seven JUNCTION tracks struck together. {dn2-rift-1207}
- **Status:** fixed in v0.48; not yet reported from a unit
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {dn2-rift-1206}
- **Rule:** A44

### I308. A track switched to a drum machine with AMP OFF played a steady tone with no note (Wishes v1.0 candidate, Digitone II)
- **Unit:** Digitone II, OS 1.12, a Wishes v1.0.0 candidate as a Multitone guest, the owner's unit, 2026-12-04
- **Seen:** a track moved in MACHINE SEL from FM TONE (or DRONE) to DRUM or SOPHIE with AMP OFF and no note played a steady tone at -11 to -18 dB rms, whatever note was held. With AMP ON it was silent.
- **Cause (measured in the coupled emulator and the SHARC runner):** after a machine change with no note, the voice slots that played the stock machine stay routed to the track and keep the stock type; a slot's type changes only with a note. Stock's oscillators keep running, and only stock's AMP keeps a released voice silent. The AMP OFF hook picked slots by the track alone, so the stale stock slots skipped their AMP.
- **Fix:** the hook bypasses a slot only when that slot's own type is a drum machine; new runner cases. Measured silent on the unit on the branch build and shipped in v1.0 (2026-12-05).
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, fix) / `[emu]` (cause) {dn2-wishes-1206}
- **Rule:** A137

### I309. An effect pick showed in the chooser but the slot ran NONE, refused without a message (Modwerk Glitchbox 0.1.0 trials, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a RAM twin of the author's flashed base, the author's unit, about 2026-12-01/02
- **Seen:** in fresh RAM trials, picking GLITCHBOX on T1 or T2 FX2 left the chooser showing GLITCHBOX while the slot ran NONE; the tool's pick timed out after 5 s and the trial's refusal counter rose by about 260 per pick, with no message. Seen in three trials. A Part RELOAD in the same trial let both picks run. Dropouts heard earlier were most likely such refused picks being retried.
- **Cause:** not known.
- **Fix:** none for the cause. The development tool now repeats the pick at each trial start and fails the trial when it does not take.
- **Status:** open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1206}
- **Rule:** A58

### I310. A DSP effect returned with two modifier registers still set to its ring size, and glitches were heard at MIX 0 (Modwerk Glitchbox 0.1.0 builds, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, the author's flashed base and its RAM twin, the author's unit, 2026-12-01/02
- **Seen:** the author heard glitches with MIX 0 and ACT 0; in the model and the DSP host those settings give the dry track within 1 LSB.
- **Cause (found in the source, not confirmed on the unit):** the effect's routine returned with `m4` and `m5` still at its ring modulus (`$3dfd`), while every published effect sets the modifier registers it changed back to linear. Code that runs after the effect and addresses through `r4`/`r5` would wrap. Every earlier trial ran with this fault.
- **Fix:** the routine resets `m4` and `m5` before it returns, and a new build check fails a build that does not. With the fixed build at ACT 0 and MIX 0, T1 was clean on the unit.
- **Status:** fixed; cause not confirmed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[doc]` (cause) {modwerk-1206}
- **Rule:** A138

### I311. Glitches kept playing after STOP, one piece repeating without end (Modwerk Glitchbox 0.1.0 builds, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a RAM twin of the author's base, the author's unit, about 2026-12-01
- **Seen:** at TAIL 127 the sound kept going after STOP, and STUT C then repeated the same piece without end at any TIME. Not reproduced in the model or the DSP host, where every setting tried fell silent within 2.7 s.
- **Cause:** on the unit, not known. In the model, glitches keep firing on the tempo grid after STOP, because an effect gets no transport or step clock, and a long tail froze the ring and could bring back old audio.
- **Fix:** a silence watch: no glitch starts after 1 s of input under 64 LSB, and everything stops after 4 s. The next build was silent after STOP on the unit.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1206}
- **Rule:** A139

### I312. A Part held more than two OCTA-303 / WAVE machines after a cued Clyps load (KYOTI CLYPS octabam test image, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, an octabam CLYPS test image, the author's unit, 2026-12-04
- **Seen:** once, not reproduced, a Part held more than two OCTA-303 / WAVE machines. In the same image a refused card reload flashed both messages too fast to read.
- **Cause (code reading):** a load that waits for its cue (DIRECT JUMP off) was checked against the machine limit only at the key press; the limit check did not see Clyps' waiting loads. The refused path closed its own message early.
- **Fix:** waiting loads are checked again after every UI message and just before they land, and a refused one is cancelled with "Tn LOAD CANCELLED"; a refused card reload shows only the limit's message. Later test images passed these cases on the MKI, promoted FINAL 2026-12-05.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (symptom, fix runs) / `[?]` (cause) {kyoti-1206}
- **Rule:** A140
- **Later (2026-12-08):** octabam found a second path past the same limit, reported by KYOTI's author: copy and paste (and undo) of a whole track, a Part or a FLEX SRC page wrote the machine byte and signature without asking OCTA303 or WAVE CF, so a paste could put a third machine into a Part. octabam's HOOKS module now takes the five stock stores (paste_guard) and asks each machine's admit routine; a refused paste writes nothing and keeps the clipboard. Not stated on a unit. `[doc]` {octabam-1209}

### I313. A note from an external keyboard hung, and the first key after STOP was silent (MULTI-SAMPLER main 2026-12-05, Octatrack)
- **Unit:** Octatrack, OS 1.40C, MULTI-SAMPLER main of 2026-12-05 (README known issues)
- **Seen:** rarely, a note played from an external keyboard hung; separately, the first key after STOP could be silent while the second one played.
- **Cause:** not known (the project says so).
- **Fix:** none yet.
- **Status:** open
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[?]` (the README does not say whether this was seen on the unit) {multi-sampler-1206}
- **Rule:** A44

### I315. A DSP effect build that matched the host model bit for bit stopped the DSP until a power cycle (Modwerk Grainbox cost-pass build, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a RAM twin of flashed base `ddb56b72`, Grainbox package `d0f0c4e5`, the author's unit, 2026-12-06
- **Seen:** during test-procedure step 7 the DSP frames stopped while the knobs were swept; both cores' last packet was a PEEK and the host interrupt held a word the ColdFire never took. The DSP stayed stopped until a power cycle.
- **Cause:** not known. The build matched `dsp_host` bit for bit, but used register roles and instruction forms no shipped module had used (r2/m2/n2 and r6/n6/m6 in new roles, parallel moves, a `do #5` loop with `brkle`).
- **Fix:** a conservative rebuild (`808a2cdb`) with only the original register roles and instruction forms already shipped; it passed steps 1-11 on the unit and the author kept it on the flashed base.
- **Status:** fixed; cause not known
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (symptom, fix run) / `[?]` (cause) {modwerk-1207}
- **Rule:** A141

### I316. The recorder said NO ROOM in an empty project (DN2-Rift v0.38-v0.49, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.38-v0.49; reported by the owner, who could not record (2026-12-06)
- **Seen:** recording in an empty project was refused with NO ROOM.
- **Cause (from the project's notes):** every project's list, legacy and deleted projects' included, kept its takes reserved in the one recordings' area of the shared pool, so the area filled up.
- **Fix:** v0.50 gives the area to the open project only; a load deletes nothing, and takes come back from +DRIVE > RECORDED. The review before the gate found that the first version of the fix would have deleted every take with no RECORDED copy at the first load of each old project, that switching projects while takes came back dropped them, and that one project's takes could land in another; all three were fixed in the source. The fix ran in the emulator gate with the state set by hand. dn2mk2 v0.88 RECFIX (2026-12-07) makes the same fix (emulator gate only; a take another project recorded over stays silent, never another project's audio) {dn2mk2-1208}.
- **Status:** fixed in v0.50; not yet reported from a unit
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[?]` (symptom; the notes imply the owner's unit) / `[emu]` (fix) {dn2-rift-1207}
- **Rule:** A142

### I317. A FLEX recorder take could be saved over a manual recording (dn2mk2 v0.41-v0.86, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.41-v0.86 (release notes of v0.87, 2026-12-06)
- **Seen:** the notes say a recording from a session with FLEX trigs that sounds wrong at its end has this cause; in v0.86 every recorder trig was also refused. How it was first noticed is not stated.
- **Cause:** any other command the mod sent the DSP while a take recorded made the take look like a manual recording, so a trig take that ended after a manual recording could be written into that recording's slot.
- **Fix:** v0.87 keeps a manual recording from ever being re-saved by a buffer take, and a recorder trig into its own running take restarts it; proven in the emulator only.
- **Status:** fixed in v0.87; not yet reported from a unit
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[doc]` {dn2mk2-1207}
- **Rule:** A142

### I319. LOAD TO PROJECT said POOL FULL in a new project with an empty pool (dn2mk2 test build v0.84-t7, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 test build v0.84-t7 STEREO; a tester's report, named in the v0.84-t8 notes (2026-12-07)
- **Seen:** in a new project, loading samples with LOAD TO PROJECT was refused with POOL FULL although the project's own pool was empty. Deleting old projects did not free the room.
- **Cause (from the project's notes):** the shared sample pool's room was still held by the samples of the user's other projects, deleted projects included; the same kind of fault as the recorder's area (I316).
- **Fix:** v0.92 POOL (2026-12-09): only when the pool is otherwise full, a load may take the room of another project's samples, and only of samples the +Drive library still holds a copy of (recordings, samples without a library copy and slice tables keep their room). When that project opens again, each changed slot stays silent and is reloaded from the library (SAMPLES COMING BACK); a sample deleted from the library since cannot come back. Before that, the workaround was to load samples straight into the project's slots.
- **Status:** fixed in v0.92 (gated in the emulators; not yet on a unit)
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (a tester's unit, as reported) / `[doc]` (cause) {dn2mk2-1208} / `[emu]` (fix) {dn2mk2-1209}
- **Rule:** A142

### I318. BLACKPYRAMIDS 303 with eight DJ EQs stopped the sequencer on both cores (KYOTI V1.8BC, Octatrack)
- **Unit:** Octatrack, OS 1.40C, KYOTI final V1.8BC, the author's unit, 2026-12-07 (core 0 track) and 2026-12-08 (core 1 track)
- **Seen:** BLKPYRAMD on one track ran with up to seven DJ EQs in the FX slots; the eighth stopped the sequencer while the UI kept running, and only a restart recovered. On the standalone BP image the same scene had only crackled on core 0 and been clean on core 1 (author, 2026-11-17).
- **Cause (emulator cost model):** the sidechain compressor's always-on per-core work added about 45 modelled cycles a sample in V1.8BC; BP plus eight DJ EQs already sat at the edge, and those 45 cycles pushed both cores over (core 1 stops between 3,896 and 3,941, core 0 between 3,572 and 3,617 in KYOTI's model). The ColdFire frame was the same with 0, 7 or 8 DJ EQs. Why it now stops instead of crackling is not explained.
- **Fix:** partial. Test image BC_SCIDLE3 (2026-12-08) skips the sidechain's per-core work while no compressor is keyed (the gated form renders bit for bit like the final in the emulator) and trims BP's voice by bit-exact changes. On the author's unit BP on core 1 then ran beside eight DJ EQs; on core 0 seven work and the eighth (or DARK in its place) still stops the sequencer. Once, after a core 0 stop that recovered without a power cycle, turning a compressor's KEY stopped it again; KYOTI reads this as the unit's state after the first overload (no DSP reset on recovery), not the gate, and asked for a repeat from a power cycle. Re-measured with BP's voice always rendering, core 0's edge sits near 3,780 modelled cycles, so a reliable fit needs a lighter voice (a "lite" voice with a 2x ladder is built, emulator only). The image is set aside as a candidate, not promoted.
- **Status:** fixed with a lighter voice: on the unit it ran beside eight DJ EQs on either core (V1.9BC, 2026-12-11). The separate heavy studio voice still has a limit on core 0.
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (symptom, BC_SCIDLE3 result) / `[emu]` (cause, KYOTI's cost model) {kyoti-1208} {kyoti-1209} {octatrack-kyoti-fw-s0102}
- **Rule:** A65

### I320. A beat-repeat effect changed its pattern after STOP and PLAY, and its gate clicked (Modwerk Scat Johnson 0.1.1-0.1.2, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a development twin of base 0.8.5 in RAM, the owner's unit, 2026-12-07
- **Seen:** the owner heard another pattern after STOP and PLAY, and the gate clicked often. Two later packages still changed the pattern on PLAY.
- **Cause:** an effect gets no transport. The cycle restarted only after 4 s of silence, and its first hit became step 0 only in part of the grid; after a shorter stop the cycle had kept running; then the first step after PLAY depended on how long the input had been silent, and a hit before the transport flag gave a second step 0. The gate's release was checked once a call, so a repeat could start with the gate still open.
- **Fix:** 0.1.2/0.1.3 learn of PLAY through the base's new stream channel and clear the cycle on PLAY; a repeat due while the gate is open waits until it closes (at most about 1.5 ms). On the unit six PLAYs after stops of 0.3-9 s matched within 0.025 (10 ms envelopes; stock alone 0.002), and the owner released it.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1208}
- **Rule:** A139

### I321. KITS' unsaved edits were lost at the next project load or power-up (octabam KITS, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam with KITS; reported by Modwerk's author (#1366), fixed 2026-12-08; whether the report came from a unit is not stated
- **Seen:** when all four Part slots of a bank held unsaved edits and a fifth Kit was played, KITS moved the edits into its edit pool; after the next project load or power-up that Kit came back as saved and the edits were gone.
- **Cause:** the edit pool lived only in RAM; it was cleared at a project load and never written to the card, while the slots' own unsaved edits survive a load as stock's do.
- **Fix:** the pool is written to `kitsedit.work` beside `kits.work` (16-byte header `KTED` with version, record size and CRC-32, then only the entries in use) when it changes and on SAVE PROJECT, with a `kitsedit.strd` copy for RELOAD; it is read back after an accepted `kits.work`. A file with another record size (a remix with MIDI SCENES and one without) is refused and only the pooled edits are lost. Emulator checks poolsave, poolboot and poolpower.
- **Status:** fixed in a release; a run on a unit is not stated
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[doc]` {octabam-1209} {octabam-s0102}
- **Rule:** A95

### I322. Loud clicks on every track at a pattern change to another Part with module machines (Modwerk Octatrack base 0.8.5, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk base 0.8.5 (FM Synth with RESONATOR and a keyed COMPRESSOR on one Part, Amiga on another), a tester's unit (#998), reported before 2026-12-03
- **Seen:** random loud clicks on every track when a pattern change moved to the other Part while notes sat on the new pattern's first step. Moving those notes 1/192 of a step later stopped it.
- **Cause (from the tester's shared diagnostics and the code):** two busy moments came right after each other; a frame that entered late after a heavy one still passed the frame ceiling, which was measured from the frame's own stamp, so the next entry was held and one DSP frame was skipped (16 samples at full scale on both main outputs).
- **Fix:** base 0.8.6 judges the ceiling against the frame's own lateness and drops a module render in a frame that entered late; a later base change sees the second busy moment coming and leaves a module machine's track silent for about a third of a millisecond. Host tests only; "not yet heard on a unit".
- **Status:** fixed in source
- **Fix checked:** source
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, tester) / `[doc]` (cause, fix) {modwerk-1209}
- **Rule:** A65

### I323. A bank stopped loading Kits, and an old Kit reached the engine unclamped (octabam KITS, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam with KITS (octabam, octabam-verbs, octabam-bus); reported by a user, fixed 2026-12-09; whether the report came from a unit is not stated
- **Seen:** (1) in a bank whose four Part slots KITS had lost track of, a pattern change loaded no Kit and played whatever the slots held, on every switch; clearing a Kit or reloading a bank from its file could bring a bank there. (2) A Kit saved on an older image (VERBERATION's knobs moved on 2026-11-29) could reach the engine with a page byte outside its parameter's range.
- **Cause:** (1) KITS never overwrites a slot it cannot match to a Kit, so with all four slots unknown there was nowhere to load. (2) Stock's Part validator (`0x40002318`) clamps every page byte of a Part it loads, but KITS copied a Kit from its library into a slot without it; the clamped resident slot then no longer equalled the Kit, so it never counted as free either.
- **Fix:** when no slot is free, KITS first recognises a slot that still holds a Kit byte for byte; failing that it saves one slot as a new Kit named `RESCUED` and loads the Kit asked for. Every Kit runs through stock's validator after the project load, and each Kit or edit-pool entry again before it is copied into a slot. Gates `verify_kits` adopt, rescue, clearfree and clamp.
- **Status:** fixed in a release; a run on a unit is not stated
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[doc]` {octabam-1210} {octabam-s0102}
- **Rule:** A60

### I324. Holding a track for solo silenced MAIN with MASTER TRACK on (Modwerk Track Solo 0.2.5, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk base with Track Solo 0.2.5; a user's report (#2534), fixed in 0.2.6 on 2026-12-07
- **Seen:** with PROJECT > CONTROL > AUDIO > TRACK 8 = MASTER, holding a track for solo made MAIN go silent while the track stems still played.
- **Cause:** stock's own solo keeps T8 soloed beside the group, because T8 carries MAIN (a MIDI solo of T2 writes `0x82` to the live mute/solo word). Track Solo wrote only the group's bits, so T8 was cut. The developer's MKII did not show it because Mute Modes' OT+FX mode silences through the voices, and T8 as master has no voice.
- **Fix:** 0.2.6 also sets T8's solo bit while MASTER TRACK (`0x80000034`) is set, only while an audition is active; host tests for both settings and an emulator reproduction (MAIN RMS 0 on 0.2.5, as stock's MIDI solo on 0.2.6).
- **Status:** fixed
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` (symptom, reporter's MKI) / `[emu]` (cause, fix) {modwerk-1210}
- **Rule:** A59

### I325. A daily build crashed at boot with a loud fault tone (Digiwerk DW04, Digitone II)
- **Unit:** Digitone II, OS 1.12, Digiwerk daily build DW04 (compressor build plus the SPRD stereo filter), the author's unit, 2026-12-08
- **Seen:** a loud fault tone at start-up; the build was withdrawn. T001 (DW04 without the stereo filter) booted, so the stereo filter was the cause.
- **Cause (inferred from the A/B builds):** the stereo filter kept its per-voice state (SfSlot) in DDR, where the stock filter, coefficient and amp-envelope routines touch it every sample for 16 voices; no stock routine had worked on DDR state before. The instruction-counting emulator could not see DDR waits, and strict alignment ran clean there.
- **Fix:** SF4C puts every piece of the filter's state in L1, in 332-byte chunks per voice spread over the free gaps of the compressor build (layout checked: 19 blocks, no overlap). T002 on it booted, played in stereo and was stable on the unit.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {dn2-cfw-1211}
- **Rule:** A144

### I326. Loading a project or turning several reverb knobs at once stopped the DSP (Digiwerk T002-T007, Digitone II)
- **Unit:** Digitone II, OS 1.12, Digiwerk test builds T002 to T007 with the MRB reverb, the author's unit, 2026-12-08/09
- **Seen:** a single fault tone when a project was loaded while running (starting on a project worked), and with T005 also when knobs C, D and B were turned together. Three candidate fixes (a guard on the filter's plane-B writes, no C on the voice set-up path) did not help.
- **Cause:** fault-report builds (T005-T007, the fault code and frame drawn on screen) showed EMUI fault `0507` with the active frame in `mrb_set` (the reverb's knob routine) and no interrupt or breakpoint pending: the code jumped to interrupt vector slot 0 inside a compare chain that runs rarely and changes direction. The author attributes it to the SHARC+ branch predictor (BTB) at some code addresses; code that runs every block was fine anywhere.
- **Fix:** T008 calls the reverb glue through a wrapper that sets SHBTB_CFG.DIS, runs 12 non-branch 48-bit instructions, the glue, then clears DIS; it held on the unit with the exact pattern and project loads. Released as Digiwerk 0.5.0 (DW01). Cost: MRB about 0.5 % of a block.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-cfw-1211}
- **Rule:** A143

### I327. A setlist wrote its song's tempo into a pattern (Modwerk Songbook 0.2.0-0.2.1, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk base with Songbook 0.2.0/0.2.1, the developer's unit, reported 2026-12-09
- **Seen:** with per-pattern tempo on, pattern D02 stored at 70 BPM came back at 140 after a setlist rehearsal; the change was saved with the bank. Separately, book 1 twice showed book 2's arrangements after an update (the card files were intact; RELOAD brought book 1 back).
- **Cause:** a setlist left for pattern mode, or CUE + YES there, restarted the setlist with the arranger off, and stock's `select_arr` still applied the song's first row, tempo included, to the pattern in front. The book mix-up was not reproduced.
- **Fix:** 0.2.2: CUE + YES is the module's only in arranger mode; pattern mode only pauses a setlist; FUNC + PATTERN while one plays is refused (STOP TO LEAVE SETLIST); after every start the module compares the slots' names with book 1's files. Host gate 311 checks; the release package ran on the developer's MKI on 2026-12-09.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-1211}
- **Rule:** A95

### I328. A buzz on everything with the LONGHAND master drive on, even at knob 0 (RIFT v0.53-v0.55, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.54, the owner's unit, heard 2026-12-10
- **Seen:** with MSTR DRIVE on LONGHAND, a buzz on every sound, even with the master overdrive knob at 0.
- **Cause:** v0.53 to v0.55 kept the drive's glide words past the end of the sample scratch, on the recorder's staged block; with audio on the inputs the glide started from that audio every block.
- **Fix:** v0.56 gives the words their own place (`SM.MDRV`); the runner checks that a block with the stage full of audio equals one with it empty. LONGHAND itself is replaced by TAPE in v0.56.
- **Update 2027-01-02:** the owner flashed v0.56 and reported the buzz gone. {dn2-rift-s0102}
- **Status:** fixed in a release (v0.56, emulator-gated)
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[doc]` (cause) {dn2-rift-1211} {dn2-rift-s0102}
- **Rule:** A142

### I329. A switch to another image stopped on the boot screen, and the next power-on refused it with HASH (octabam REMIX SWITCH, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam remixes with REMIX SWITCH, the developers' units, reported before 2026-12-11
- **Seen:** after a switch to another image the unit stayed on the boot screen and needed a power cycle; switches between different images stopped far more often than a switch to the running image's own file. After the power cycle the flashed image's automatic switch was refused with STATUS `HASH`.
- **Cause:** probable, not confirmed: a card read that returned wrong bytes without an error. The hash was taken over what was read, so a bad read was hashed and booted. Leftover DRAM from the previous image and random DRAM did not hang the target in the port.
- **Fix:** v0.6.4 reads the file a second time and compares it with the stage (up to three tries, then `LAST SWITCH: CARD READ`), and arms the ColdFire watchdog for a target that disarms it in its boot, so a hung boot resets to the flashed image and shows `LAST SWITCH: HUNG`.
- **Status:** fixed in a release (v0.6.4)
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) / `[?]` (cause) {octabam-1212}
- **Rule:** A6

### I330. A stock-saved master COMPRESSOR turned MON on by itself and silenced MAIN (Modwerk SIDECHAIN_COMPRESSOR copy, Octatrack)
- **Unit:** Octatrack, OS 1.40C, a Modwerk build with the sidechain compressor module, a user's unit, reported 2026-12-09
- **Seen:** a master COMPRESSOR switched its MON (key audition) on without a touch, and MAIN went silent.
- **Cause:** the project held stock's page-2 defaults, with KEY 127 clamped to 8 at load; the module's page and DSP code tested only bit 0 of the MON byte, so stock's value 1 read as ON. The normaliser that turns stock values into the module's own ran only for KEY above 8, so it never fired. Every stock-saved COMPRESSOR also came up keyed from T8 and compressed far less than on stock.
- **Fix:** KYOTI's module (FINAL 2026-12-10): only the module's own value 3 means ON, and KEY 8 with the other key fields at 0 is reset like KEY above 8 (KEY OFF). Confirmed on an MKI with the factory demo project. Modwerk's copy was not yet updated when read. 2026-12-13: the KEY 8 rule gave a false alarm on the author's MKI (a user's KEY T8 with KGN -64 and KWID 0.5 on screen is the same bytes and snapped to OFF every frame), so the reset moved to the place stock clamps KEY 127 to 8, the Part validator's two stores at load; the every-frame KEY 8 rule is gone. {kyoti-1214}
- **Status:** fixed (KYOTI; Modwerk's copy open)
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {kyoti-1212}
- **Rule:** A145

### I331. A single FASCIA track started no notes on a busy unit with the voice guard on (RIFT v0.56-v0.57, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.56/v0.57, some testers' units, reported by 2026-12-12
- **Seen:** on some units one FASCIA track played no notes with GUARD SAFE or LOOSE; with GUARD OFF it played. Earlier reports of fades at "light load" on FASCIA, SILT and SPALL look related.
- **Cause:** reproduced: on those projects the stock voices leave RIFT very little of the DSP frame (the owner's unit read ENTRY 222K cycles against a guard limit near 272K), and one FASCIA voice costs more than the room left, so the guard never starts it. The emulator's load model had not shown this.
- **Fix:** partly, v0.58 (2026-12-13): repeated FASCIA notes no longer stop after the first on SAFE, and heavy patches check their time as they go; a first note can still be refused on a very busy unit, so GUARD OFF stays the workaround. A tester's one-track project read ENTRY 183-207K and a stock tail near 345K of the 667K frame, which leaves RIFT about 140K; the emulator reproduced 0 of 3 notes starting. A voice budget fed by the frame as measured on the unit is planned. {dn2-rift-1214}
- **Status:** open
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-rift-1213}
- **Rule:** A65

### I332. PERFORM macro setup crashed with an EXCEPTION screen (dn2mk2 v0.96, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.96, two testers' units, reported by 2026-12-14
- **Seen:** setting up a PERFORM macro (MODULATION SETUP) crashed the unit with an EXCEPTION screen; two reports.
- **Cause:** unknown; not reproduced in the emulator with any machine.
- **Fix:** none; v1.02 (2026-12-14) switches PERFORM off until the crash is found: its key combination does nothing of the mod's and macros change no sound, while saved macros are kept. {dn2mk2-1215}
- **Update 2027-01-02:** v1.14 switched PERFORM back on with its setup page hardened, and v1.15 fixed a crash path in it (I353). Whether that was the cause is not proven. {dn2mk2-s0102}
- **Status:** PERFORM is back since v1.14; no confirmation from a unit
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {dn2mk2-1214} {dn2mk2-s0102}
- **Rule:** C11

### I333. Two effect trials stalled the DSP and Undo did not bring it back (Modwerk Digitakt II development base)
- **Unit:** Digitakt II, OS 1.17, a Modwerk development base with the first USB effect receiver, the owner's unit, 2026-12-12
- **Seen:** trials of two unassigned effects (Midiverb and VCA160) each stopped the DSP block meter with failure bits set. The controller took Undo but the DSP did not acknowledge the reset. After a power cycle the meter moved again and the stored set was intact.
- **Cause:** not stated; the base was retired after the two failures and a revised receiver passed thirteen separate trials and Undo.
- **Fix:** revised receiver in the development base; all 14 effects later restored twice on the unit.
- **Status:** fixed in source
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-1214}
- **Rule:** A54

### I334. NO on an empty MODULES page raised a controller exception (Modwerk Digitakt II development base)
- **Unit:** Digitakt II, OS 1.17, a Modwerk development base with no modules kept, the owner's unit, 2026-12-12
- **Seen:** NO could not leave the empty MODULES page, and the unit showed a controller exception; after a restart the stored set was intact.
- **Cause:** the controller simulator reproduced a fault on NO from the empty MODULES and STATUS pages; with a row in SETTINGS, NO returned to the parent.
- **Fix:** a later base lets NO leave an empty Modwerk menu.
- **Status:** fixed in source
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1214}
- **Rule:** A83

### I335. Hiss after a sample preview, and tracks left distorted after heavy MIDI CC traffic (dn2mk2 v0.99, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v0.99 and later, testers' units, reported by 2026-12-14
- **Seen:** one report of the sound turning to hiss after a sample preview on v0.99, and one of tracks staying distorted after heavy MIDI CC traffic.
- **Cause:** unknown; under investigation. The project asks testers to save the project before rebooting and send it in. Three candidate causes were fixed in v1.04 and v1.05 (I336), not confirmed on units. {dn2mk2-1216}
- **Fix:** none confirmed
- **Status:** open
- **Fix checked:** none
- **Severity:** audio
- **Evidence:** `[hw]` {dn2mk2-1215}
- **Rule:** C11

### I336. A silent sample preview, then every track distorted until a reboot (dn2mk2 v1.03, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 up to v1.03, testers' units, reported by 2026-12-15
- **Seen:** reports of a sample preview that stayed silent, after which every track, stock machines included, sounded distorted ("8-bit") until a power cycle. See also I335.
- **Cause:** three faults found in the emulator and the source, none yet confirmed as the whole story. FUNC + YES on a sample in bank B, C or D previewed bank A's slot 127 and skipped the entry check that playback makes, so a stale entry could read sample memory at a random address. The sample machines had no output guard, so a non-finite or far too loud value reached the delay, reverb and master. And when the DSP fell a whole block behind, stock's audio task skipped the block without flipping its output page, so every later block was written into the page being played.
- **Fix:** v1.04 previews the slot's own bank and runs the entry check; v1.05 flips the page on a skipped block, clamps every sample voice to +-8.0 and silences a block with a non-finite sample, and makes the load guard ignore a block length outside 600,000..733,000 cycles.
- **Status:** fixed in v1.04 and v1.05, unconfirmed on units
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[hw]` for the reports, `[emu]` for the causes {dn2mk2-1216}
- **Rule:** A118

### I337. FASCIA notes after a cut heavy patch never started (RIFT v0.59, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.59, the project's emulator run, 2026-12-15
- **Seen:** on a moderately busy project, after the deadline guard cut a heavy FASCIA patch (snare wires), a lighter patch on the same slot started 0 of 7 notes.
- **Cause:** a strike was expected to cost what the cut voice before it on the slot had cost, grown, not what its own patch costs. A first fix then let a patch that can never fit tick for two blocks on every note and disturb a held neighbour, so the release was held back.
- **Fix:** v0.60 expects a strike at its own cost record, and keeps a fingerprint of the patch last cut per slot so that patch stays silent.
- **Status:** fixed in v0.60
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[emu]` {dn2-rift-1216}
- **Rule:** C11

### I338. The note after a pattern's first lost its ties and slide now and then (BLACKPYRAMIDS_303, Octatrack)
- **Unit:** Octatrack, OS 1.40C, BLACKPYRAMIDS_303 in octabam and KYOTI V1.9BC images, the author's unit, 2026-12-15
- **Seen:** hands-off, now and then, the note after a pattern's first note lost its ties and its slide hold: the tied steps fell silent after the note's own gate. The emulator never did it in 218 bars.
- **Cause:** at the pattern wrap a trig missed its queued note, or one note too many was queued, and the oldest-first pairing then gave each trig the note of the step before. Why the queue holds an extra note at the wrap on the unit is unknown (backlog item 39).
- **Fix:** each trig takes the note queued for the step stock is playing (the per-track byte at `0x800064e0 + t`) and drops older ones; a trig that arrives while the stepping word `0x800065b8` is not 1 still takes a note queued for that step within two steps.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1216} {octabam-1216}
- **Rule:** C11

### I339. A chromatic key held past AMP HOLD never released its note (octabam CX OSC, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam with CX OSC, a user's report, by 2026-12-15
- **Seen:** a CHROMATIC key or MIDI note held longer than the AMP page's HOLD kept sounding after the key was let go, until the next note or STOP. Sequencer trigs were not affected.
- **Cause:** nothing started the release once the key came up after HOLD had run out.
- **Fix:** the engine looks again every frame while the key is held and releases at REL once it is up.
- **Status:** fixed in source
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {octabam-1216}
- **Rule:** A110

### I340. A WAVE CF note after a silence held until the next trig (octabam, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam with WAVE CF since its silent-track saving, by 2026-12-15
- **Seen:** a WAVE note that followed a silence held until the next trig whatever the AMP page said, and that trig's note ended at once: one trig on a 16-step pattern played for a whole pattern, then was silent for one.
- **Cause:** on the trig's frame the silent path wrote the DSP's held AMP values (HOLD INF, REL INF) into the record before WAVE read the AMP page from it for the new note.
- **Fix:** every call of a frame with a START takes the full path.
- **Status:** fixed in source
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[?]` whether seen on a unit is not stated {octabam-1216}
- **Rule:** C11

### I341. EXCEPTION V04 at load or PLAY from code copied into USB SRAM (Synfact core 2.15.0 test builds, Syntakt)
- **Unit:** Syntakt, OS 1.42, first test builds of Synfact core 2.15.0, the owner's unit, by 2026-12-15
- **Seen:** a project whose mods turned the core's PUBLISH hook on raised EXCEPTION V04 at load or at PLAY.
- **Cause:** the core copies pieces of stock audio code into MAIN SRAM and mirrors its own later writes into the copy. It mirrored a whole aligned long, which also held the low half of a neighbouring `jsr` that the copy had rewritten, so that call went to `0x8000942a`.
- **Fix:** the core mirrors only the bytes that change; a change inside a rewritten field gives the window back and copies again.
- **Status:** fixed in source
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {synfact-1216}
- **Rule:** C11

### I342. Loading or previewing a sample while a pattern played cut off ringing samples (dn2mk2 v1.05, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 up to v1.06, the project's emulator gate, 2026-12-16
- **Seen:** with six long samples ringing, a sample load cut off all six (v1.05 in the gate's load scene). A sample voice was also stopped for good by its second skipped block, however far apart the two were, so a long loop could die after two busy moments.
- **Cause:** the sample link's receiver and the check that runs on every loaded sample worked in large pieces that the load guard did not see (a link packet cost 12,790 instructions, the check walked 1,024 words a block).
- **Fix:** v1.09 runs the receiver in registers (2,956 instructions a packet) and the check in 256-word pieces, and forgives a sample voice's skipped blocks every 64 blocks.
- **Status:** fixed in v1.09
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[emu]` {dn2mk2-1217}
- **Rule:** A25

### I343. The DSP peek's answer was overwritten by every ColdFire packet (DN2 WISHES, Digitone II)
- **Unit:** Digitone II, OS 1.12, DN2 WISHES 1.1.0 release candidate, the author's unit, by 2026-12-16
- **Seen:** a diagnostic read of DSP memory returned wrong data on the unit.
- **Cause:** the answer was placed inside the link's receive buffer, so every packet from the ColdFire overwrote it.
- **Fix:** the answer moved out of the receive buffer (in v1.1.0).
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {dn2-wishes-1217}
- **Rule:** C11

### I344. TRIG + BANK on pattern pages 2 to 4 opened page 1's step (octabam LOCK EDIT, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam with LOCK EDIT, by 2026-12-16
- **Seen:** holding a trig on pattern page 2, 3 or 4 and pressing BANK opened the slice or sample of the matching step on page 1.
- **Cause:** the module read the held page `0x460d174c` as a 16-bit word; it is a 32-bit long. It also read the playing pattern where it needed the edited one.
- **Fix:** read the long, and take the edited pattern from `0x100b14d0`.
- **Status:** fixed in source
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[?]` whether seen on a unit is not stated {octabam-1217}
- **Rule:** C11

### I345. A card save that failed part way shortened the kept module set file (Modwerk Octatrack base)
- **Unit:** Octatrack, Modwerk base before 0.8.7, reports #1830 and #2255, by 2026-12-09
- **Seen:** a save of the kept module set that failed part way through writing shortened the file when it was closed. A full card that retried every ten seconds could leave the file's tail linked to freed clusters.
- **Cause:** the close ran with the shorter length after a failed write.
- **Fix:** a failed save no longer shortens the file, and the unit's log names the step, stock's answer and the sector where the save stopped. The changelog says both wait for the next base build and are not yet on a unit.
- **Status:** fixed in source
- **Fix checked:** none
- **Severity:** data-loss
- **Evidence:** `[doc]` {modwerk-1217}
- **Rule:** C11

### I346. A VOICES-1 FASCIA line fell silent at a retrigger on a busy project (RIFT v0.61, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.61, the project's stability auditor (findings F79 and F83), 2026-12-17
- **Seen:** on a busy project, a FASCIA track set to VOICES 1 could go silent when a note retriggered while stock tracks were coming in. Listed as a known issue in v0.61's release notes.
- **Cause:** not stated beyond the auditor's findings; the overlap block after a retrigger was paid once a note and read lower than it cost.
- **Fix:** the v0.62-t1 LEAN test build, whose test list has "a VOICES-1 FASCIA line with stock tracks coming in: every note keeps playing"; it also halves FASCIA's DSP cost a voice.
- **Status:** fixed in the v0.62-t1 test build
- **Fix checked:** emulator
- **Severity:** audio
- **Evidence:** `[emu]` {dn2-rift-1218}
- **Rule:** C11

### I347. SAVE TO NEW left the new project without its Kits file (octabam v0.7, Octatrack)
- **Unit:** Octatrack, OS 1.40C, octabam, octabam-verbs and octabam-bus remixes up to v0.7, user report, by 2026-12-18
- **Seen:** after SAVE TO NEW, the new project had no Kits file; at its next load each pattern's Kit was rebuilt from the Part slots and looked random.
- **Cause:** SAVE TO NEW copies the module files (`kits.work`, `scenes.work`, `brain.work` and others) into the new folder. One name over 32 characters in the old folder (such as a long-named sample) or more than 256 files stopped the copy before it started, without a message.
- **Fix:** v0.7.1 passes over what it cannot copy, copies the module files first and carries everything else; a gate step with a 40-character sample name covers it.
- **Status:** fixed in v0.7.1
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[hw]` {octabam-1219}
- **Rule:** C11

### I348. The sequencer ran ahead of a USB or Overbridge MIDI clock for good after a short host pause (Overtone 2.0, Digitone II)
- **Unit:** Digitone II, OS 1.12, Overtone 2.0 and earlier, by 2026-12-19
- **Seen:** when the host paused its MIDI clock briefly (about 130 ms or more), the late clock ticks pushed the sequencer ahead, and it stayed ahead.
- **Cause:** not stated beyond the late ticks being counted as advance.
- **Fix:** Overtone 2.1 stays in sync after such a pause.
- **Status:** fixed in 2.1
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[doc]` {overtone-1219}
- **Rule:** C11

### I349. MIDI and the panel stopped responding near 100 % DSP load while audio played on (Overtone 2.0, Digitone II)
- **Unit:** Digitone II, OS 1.12, Overtone 2.0 and earlier, by 2026-12-19
- **Seen:** near 100 % DSP load, MIDI input and the panel could stop responding while the audio kept playing.
- **Cause:** not stated; 2.1 also cuts audio-interrupt work (PDLY and GRAN about 16 % cheaper).
- **Fix:** in Overtone 2.1 MIDI and the panel catch up under heavy load.
- **Status:** fixed in 2.1
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[doc]` {overtone-1219}
- **Rule:** C11

### I350. PRISM notes cracked on knob turns and left one-sided tails when other tracks took their voices (Overtone 2.1, Digitone II)
- **Unit:** Digitone II, OS 1.12, Overtone 2.0 and 2.1, by 2026-12-19
- **Seen:** after a pattern had played, turning SPAN, MORPH, SEED or SCAN on a held PRISM note could crack loudly until ALGO was changed. When another track's note took one of a PRISM note's two voices, the other kept playing on one side, and what was left could replay a short piece over and over as a high buzz. Held notes dropped out for a moment while SCAN turned.
- **Cause:** a PRISM note is a stereo pair of two voices that were taken apart one at a time; release tails of earlier notes kept running long after they were inaudible and used DSP time.
- **Fix:** Overtone 2.2 fades the whole note when one voice is taken, stops cleanly, smooths knob changes and ends inaudible tails.
- **Status:** fixed in 2.2
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[doc]` {overtone-1220}
- **Rule:** C11

### I351. The Sampling page stayed black on a Digitakt II with digikit's runtime (digikit, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, digikit runtime with a system package on the card, issue 1300, by 2026-12-19
- **Seen:** SAMPLING opened the stock Sampling page and the screen stayed black.
- **Cause:** stock's Project constructor (`0x40044e28`) never writes Project+0xd4, the recorder state, and stock's buddy allocator never zeroes; stock only works because its boot gives the Project a block untouched since the power-on clear. The runtime's heap claims moved the Project onto a block stock's decompressor had freed dirty, so the state read `0x00520204` and the page draw (`0x40021de0`, states 0-4 only) drew nothing.
- **Fix:** the runtime hooks operator new's exit (`0x4011e954`, offset `0x1ca`) and zeroes the requested size of every block once it claims memory.
- **Update 2027-01-02:** on one Digitakt II the same package showed a black page without the hook and the RECORDER page with it. Nothing was recorded in that test. {digikit-s0102}
- **Status:** fixed in source
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[emu]` {digikit-1220} {digikit-s0102}
- **Rule:** C11

### I352. FASCIA was silent after flashing until the Digitone was powered off and on (RIFT v0.62 test builds, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.62-t4 and t6 test builds, reproduced on a unit, 2026-12-20
- **Seen:** right after the update, FASCIA voices could stay silent; after one power cycle they played.
- **Cause:** per the release notes, the update's own restart seems to leave the DSP running the firmware from before the update.
- **Fix:** none yet; the notes tell users to power off and on once after flashing. Since v0.62-t9 (2026-12-22) RIFT asks the DSP for its build identity at start-up and shows UPDATE NOT FINISHED / POWER OFF AND ON on every RIFT machine page while the old DSP firmware runs {dn2-rift-1223}.
- **Status:** open
- **Fix checked:** none
- **Severity:** function
- **Evidence:** `[hw]` {dn2-rift-1221}
- **Rule:** C11

### I353. MODULATION SETUP crashed with EXCEPTION when a macro targeted a MIDI track's CC values (dn2mk2 v1.14, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 v1.14 PERFORM, found by the project's auditor after release (F59), 2026-12-21
- **Seen:** a macro target set to VAL1..VAL16 on the active track, when that track is a MIDI track, ends in an EXCEPTION at the next draw. A power cycle clears it; nothing saved is harmed.
- **Cause:** a MIDI track's CC value names come from a stock function that returns a string object; SETUP called it as if it returned a pointer and so wrote over the function's first instruction, which the next draw ran (vector 4) {dn2mk2-1223}.
- **Fix:** v1.15 (2026-12-22) takes those names from the parameter table and never calls the function; a gate walk of VAL16..VAL1 on MIDI tracks fails on v1.14 and passes on v1.15. It fits the two v0.96 reports; that it caused both is not proven. The same release hardened MODULATION SETUP against two earlier EXCEPTION reports on v0.96 that never reproduced in the emulator.
- **Status:** fixed in v1.15
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[doc]` {dn2mk2-1222} {dn2mk2-1223}
- **Rule:** C11

### I354. A new project started with the reverb or delay silent, because empty dials were read as knob turns (VERB+ 0.29, DELAY+ 0.28, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, VERB+ up to 0.29 and DELAY+ up to 0.28, by 2026-12-21
- **Seen:** in a new project, or one made without the mod, the mod's settings were overwritten: LPF went to 0, which silenced the effect, and page 2 was scrambled.
- **Cause:** the new project's empty dial values on the automation track (15 for the delay, 16 for the reverb) were taken for knob turns and written into the settings.
- **Fix:** DELAY+ 0.29 and VERB+ 0.30 start a new project at the stock effect; a project already saved that way stays as saved.
- **Status:** fixed in DELAY+ 0.29 and VERB+ 0.30
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[doc]` {delayplus-1222}
- **Rule:** C11

### I355. A lock taken with tas.b stayed taken from boot on the unit, so every save dropped the Wishes link (DN2 WISHES 1.1.0, Digitone II)
- **Unit:** Digitone II, OS 1.12, DN2 WISHES 1.1.0 to 2.0, on the DN2, by 2026-12-17
- **Seen:** every save stored sounds without their Wishes link: matrix routes were lost, a converted LFO's DEP was saved as A, and matrix edits did not go live. The emulator never showed it.
- **Cause:** the lock was taken with `tas.b` and released with a plain store. On the MCF5441x a `tas` that misses the RAMBAR goes to memory uncached and leaves a cached copy of the line alone, while stock 1.12's ACR0 (`0x4007e020`) makes DDR `0x40000000..0x47ffffff` copyback. The release went only to the cached line, so the CPU read the lock as free while every later `tas` saw it taken. The emulator has no data cache.
- **Fix:** v1.1.1 takes the lock with interrupts masked and no `tas`; the gate now refuses any `tas` in the project's code. A save that finds the lock busy still stores the link.
- **Status:** fixed in v1.1.1
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[hw]` {dn2-wishes-1222}
- **Rule:** A146

### I356. The DSP stopped for good in USB DISK MODE when the demand loader unloaded an idle effect (octabam, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, octabam images with the demand loader, before 2026-12-22
- **Seen:** during a DISK MODE session the DSP's frame count stopped and stayed stopped after it, also through project reloads; no sound while panel and USB still answered. REMIX SWITCH could refuse to restart (`DSP STOPPED: REBOOT`); a power cycle cleared it.
- **Cause (inferred from the stopped unit's readings):** an effect loaded on demand and then unused ran out its 10 s while DISK MODE was on, so the loader sent its withdrawal. In DISK MODE (`0x460bb422` set) the stock frame interrupt starts none of the frame's transfers, but DLPUMP ran before that test and still sent to the DSP. Why that stops the frame interrupt is open.
- **Fix:** DLPUMP sends and counts nothing while `0x460bb422` is set and for four ping-0 frames after; a cut message resumes.
- **Status:** fixed in octabam main (2026-12-22)
- **Fix checked:** emulator
- **Note:** the gate checks that nothing is sent; it cannot show the stop.
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) / `[?]` (mechanism) {octabam-1223}
- **Rule:** A147

### I357. Songbook lost book 1 when stock saved book 2 over its slots and the module then overwrote the backup (Modwerk Songbook 0.2.4, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk Songbook 0.2.4, the developer's unit, 2026-12-20
- **Seen:** book 1's arrangements were gone; its backup held book 2's.
- **Cause:** a start with no set ran while book 2 was in the arrangement slots, so stock saved book 2 over arr01..08; the next book switch took that copy for book 1 and wrote it over book 1's backup. Separately, a SAVE seen with no project open wrote `arrlists.strd` to the card's root (2026-12-15).
- **Fix:** 0.2.5 writes nothing when no project is open; on a start on book 1 whose slots hold another book's names (3 or more) and whose backup differs, it shows `BOOK 1 LOST: OPEN IT`, restores book 1 from the backup when opened, and keeps the backup instead of overwriting it.
- **Status:** fixed in 0.2.5
- **Fix checked:** emulator
- **Note:** a host gate covers the 2026-12-20 case; RAM trials on the developer's MKII ran without it.
- **Severity:** data-loss
- **Evidence:** `[hw]` {modwerk-1223}
- **Rule:** A148

### I358. A Syntakt did not come back from a software restart after a module upload (digikit runtime, Syntakt)
- **Unit:** Syntakt, OS 1.42 with the digikit runtime, 2026-12-18
- **Seen:** after a flash, an upload of about 250 KB of services and modules and a software restart, nothing answered over USB for at least 3 minutes; the sequencer picture stayed, keys did nothing and the output gave noise. A short power-off with USB still connected gave a black screen and noise; unplugged for 30 s, it started normally. Other restarts worked.
- **Cause:** open. Four emulator scenarios did not reproduce it. The stock image has no watchdog, so any hang is permanent, and no stock software reset stops the codec, audio DMA, peer CPU, display, panel or USB first.
- **Fix:** none yet.
- **Update 2027-01-02:** two mitigations were added: a note that lets the next boot log whether the reset took effect, and a wait of up to 500 ms for the card before a reset. The cause is still open. {digikit-s0102}
- **Status:** open
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) {digikit-1224} {digikit-s0102}
- **Rule:** C11

### I359. An Octatrack froze at 100 % CPU with a large Modwerk set (Modwerk, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk sets of 30 and 34 modules, two players' reports, by 2026-12-23
- **Seen:** the CPU meter at 100 % and a freeze during play; syncs failed with refusal 5 (busy).
- **Cause:** open. A review of unit records found most installed but unused modules cost next to nothing; FM Synth named on any Part in any bank stays awake (+25.9 points of the longest frame on a pattern without an FM track, 0.1.5) and 0.1.5 kept about 11 mean points a track after its notes ended. The CPU guard judges the longest frame, not the CPU meter. On an MKII with no modules, audio also stopped after frame entries forced about 100 µs late, a separate candidate.
- **Fix:** FM Synth 0.1.7 fixes the after-note cost; the site no longer claims modules are refused from 85 % CPU. Measurements on an MKII and the late-frame stop are next.
- **Status:** open
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` (reports and unit records) / `[?]` (cause) {modwerk-1224}
- **Note:** 2026-12-26: Octatrack base 0.8.11 counts seventeen effects at lower CPU cost and its CPU guard drops fewer notes; no new report on the freeze {modwerk-1226}
- **Rule:** C11

### I360. Octatrack audio stopped for good after a Part, bank or pattern change started an effect (Modwerk base, Octatrack)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk Octatrack base 0.8.10 and earlier, by 2026-12-25
- **Seen:** the sound stopped and did not come back after a Part, bank or pattern change that started a delay or reverb module.
- **Cause:** the change started the module in memory that another effect was still using. A related fault let T1 to T8's note data be sent while it was still being written after a late audio frame, which stopped the sound in the emulator.
- **Fix:** Octatrack base 0.8.11 keeps such an effect dry for a moment and then starts it clean, and sends the note data only when it is whole.
- **Status:** fixed
- **Fix checked:** unit
- **Note:** the final 0.8.11 code ran on one MKII from RAM and was flashed there; the note-data fault was seen in the emulator only.
- **Severity:** audio
- **Evidence:** `[hw]` (0.8.11 run) / `[emu]` (note data) {modwerk-1226}
- **Rule:** A149

### I361. A build hung right after the boot animation, very likely from compressed hardware loops (private test build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private test build, 2026-12-26
- **Seen:** the build was flashed, the boot animation ran, then nothing. The emulator had run the same image without a fault.
- **Cause (inferred, not proven alone):** very likely twelve compressed hardware loops in the build's SHARC code, the fault of I15. The next build held other changes too, so the loops were not isolated.
- **Fix:** loop bodies in 48-bit instructions, and a checker over the finished DSP stream that must report 0 before a build is given out. The next build started and ran.
- **Status:** fixed
- **Fix checked:** unit
- **Note:** no long run of the fixed build yet.
- **Severity:** no-boot
- **Evidence:** `[hw]` (symptom, next build) / `[?]` (cause) {own-findings-1227} (not independently checked)
- **Rule:** A45, C4

### I363. MIDI routing was dead after a machine change set at the start (private MPE module on digikit's runtime, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, digikit runtime 0.20.0 with a private MPE module, 2026-12-20
- **Seen:** after the restart the module's log ended after its first line. Notes on the member channels played as on stock, and 11 of 20 checks passed. No fault event and no crash record. The same files passed 20 of 20 in the emulator (DSP off).
- **Cause:** not known. Suspect: the module committed a machine and a filter type from its tick right after the firmware reported ready.
- **Fix:** the feature became a switch, off by default, with a log line before and after each commit. Later the same day filter type commits while the unit was running came back, and the unit passed 20 of 20. A machine change right after the start was not tried again.
- **Status:** worked around; the cause is open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (symptom, later run) / `[?]` (cause) {own-findings-1227} (not independently checked)
- **Rule:** C4, C11

### I364. Linked parameters jumped back, because several parameters share one storage index (private MPE module, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, the same private MPE module, 2026-12-20
- **Seen:** with several tracks linked, FLTR KEY TRACKING fell to 0 % while the encoder turned, and TUNE jumped and stuck.
- **Cause (read from the parameter table and an emulator log):** the table uses a storage index more than once. Index 48 is Key Tracking (largest raw value `0x6400`), Reverb FX Routing (`0x100`) and a MIDI machine's CC16 value; index 25 is Tune, chorus depth, MIDI channel and Trig Fill. Copying through every code cut the value to the smallest range, and the cut value came back as a change.
- **Fix:** compare the storage words, and set each one through a single code that belongs to the track's own machine, filter type or pages.
- **Status:** fixed; the unit's owner reports that it runs clean
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` (symptom, fix) / `[doc]` (static, cause) / `[emu]` (log) {own-findings-1227} (not independently checked)
- **Rule:** A150
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#parameter-writes-lock-rows-and-shared-storage-indexes-dt2-117-dn2-111112-2026-12-27-own-findings-1227)

### I365. CV track playback froze on entering a misaligned firmware hook (A4-D05 Mod, Analog Four MKI)
- **Unit:** Analog Four MKI, OS 1.56, A4-D05 Mod v0.1.0-alpha, by 2026-12-23
- **Seen:** CV/TRK6 sequencer playback could freeze.
- **Cause:** a firmware hook the mod entered was misaligned; the changelog does not say more.
- **Fix:** v0.1.0-alpha.2 fixes the hook entry.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[doc]` {a4-d05-1228}
- **Rule:** A151

### I366. Sending MIDI from the MIDI input and UI tasks froze the unit (Digi Expression 0.8, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, Digi Expression 0.8 on Modwerk, the author's unit, by 2026-11-05
- **Seen:** the unit froze when a MIDI track passed expression through.
- **Cause (as the author states it):** 0.8 sent MIDI itself from the MIDI input task and the UI task. That held everything back, or let a second task into the DIN driver.
- **Fix:** from 0.9 the mod posts one record to the MIDI tracks' own task and appends its bytes there; nothing else sends.
- **Status:** fixed; 0.9.2 passed 25 of 25 scripted checks on the unit, 0.12.4 a 20 s flood of 15,511 messages
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {digi-expression-1228}
- **Rule:** A50, A152
- **Fact:** [devices/digitakt.md](devices/digitakt.md)

### I367. A longer DSP section froze the unit at the boot loading bar (private build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private machine build, 2026-10
- **Seen:** after a 2,016-byte block was added to section 7 the unit froze at the loading bar.
- **Cause (the author's reading, doubtful):** the author says the ColdFire sends exactly 321,016 bytes, so any other length breaks the transfer. Other projects ship longer sections 7 that boot (A46, digitone-2-internals.md), so the length alone does not explain it; how the block was added is not described.
- **Fix:** the author keeps section 7 at its stock length and replaces code in place. The unit was recovered.
- **Status:** worked around; the cause is open
- **Fix checked:** not-stated
- **Severity:** no-boot
- **Evidence:** `[hw]` (symptom) / `[?]` (cause) {fadedlimes-kb-1228}
- **Rule:** A46, C4
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I368. A patch in the loop all voices share silenced every machine and stopped the sequencer (private build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private machine build, 2026-10
- **Seen:** the screen and menus worked, but PLAY did nothing and every machine was silent.
- **Cause (read from the disassembly afterwards):** two patched spots taken for a single call and for dead code (short-word addresses `0x1C6AF1`, `0x1C6EB7`) belong to the loop over all 32 voices and to a wavetable routine. The DSP crashed on the first voice, and without its frame interrupt (vector 191) the sequencer does not advance.
- **Fix:** patch only inside the replaced machine's own slot (STRETCH, short-word `0x1C6782` to `0x1C686E`, 472 bytes).
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) / `[doc]` (static, cause) {fadedlimes-kb-1228}
- **Rule:** C4, D11
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I369. An eighth machine stopped the cold start with an exception, though the emulator ran it (private build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private build with an added machine, 2026-10
- **Seen:** EXCEPTION screens at start: V04 (illegal instruction) at `0x40311A64`, V0B (Line-F) and stops in the start-up of the machine list.
- **Cause (the author's reading):** several faults in a row: a hand-made `move.l #imm,d16(sp)`, which the ColdFire lacks; code past `0x40310000`, which the author first blamed on the memory map and then on clearing at start; code in padding inside constant data; and a filter table built for six machines (`0x400522C4`) that an emulator run from a snapshot taken after the start never built.
- **Fix:** none that ran; the author advises to replace a machine in place.
- **Status:** open
- **Fix checked:** open
- **Severity:** no-boot
- **Evidence:** `[hw]` (symptom) / `[?]` (cause) {fadedlimes-kb-1228}
- **Rule:** A42, A43, A72, C4
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I370. A chord mod made other tracks lose notes (DigiGlide images 21-26, Digitone II)
- **Unit:** Digitone II, OS 1.12, DigiGlide image 25, the author's unit, 2026-11-16
- **Seen:** with DigiGlide on for one track, the bass and drums of other tracks lost notes; with it off the pattern was complete.
- **Cause (from emulator counts, not timed on the unit):** the mod did its chord work on the audio frames that carry note-ons: up to 66,160 code bytes on such a frame. A frame that comes too late is dropped with the note-ons of every track.
- **Fix:** image 28 works out a chord on the next frame without note-ons and reads one parameter per block; the worst note frame fell to 20,272. Image 30 also avoids frames with note-offs.
- **Update 2027-01-02:** with the fixed code on the unit (image 32) the author still lost sounds. Images 33 and 34, which spread the work further, were reported better; the manual still names running out of time as a limit. {digiglide-s0102}
- **Status:** better on the unit, not closed
- **Fix checked:** unit
- **Note:** the emulator never drops a late frame, so all notes came through there. The frame budget is 667 microseconds; stock already uses about 64 % by the author's estimate.
- **Severity:** audio
- **Evidence:** `[hw]` (symptom) / `[emu]` (cost) / `[?]` (cause) {digiglide-1228} {digiglide-s0102}
- **Rule:** A34, A153
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I371. Glides stopped a third of the way on every untouched sound (DigiGlide, Digitone II)
- **Unit:** Digitone II, OS 1.12, DigiGlide builds 3 and 4, 2026-11
- **Seen:** glides ended a third or half of the way, and presets sounded out of tune.
- **Cause (read from the unit and the emulator):** the mod kept settings in Sound slots it took for empty. Every stock sound holds `0x2700` (39) in slot 93, and slot 94 reads `0x3f00`, `0x0100` or 0 depending on the sound. The tests had always written the mod's own value first.
- **Fix:** a mark with values stock never uses (`0x0200`, `0x0300`) shows that the mod has set the slots; any other value means defaults.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {digiglide-1228}
- **Rule:** A145, A77
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I372. FUNC looked held for good after a FUNC chord (macro-mode, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, an early macro-mode build, by 2026-11
- **Seen:** pushing a knob alone opened the setup screen, and NO there reset the macros.
- **Cause (from a key log in the emulator):** the mod tracked FUNC from press and release events. FUNC's release comes with flags `0x00`, not `0x10` as for most keys, and after FUNC + NO it does not reach the key event at all.
- **Fix:** read held keys from the firmware's own query (`0x4011e150`, DN2 1.12 `0x4011fac4`).
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (cause) {digi-macro-1228}
- **Rule:** A50
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I373. A repaired splash lottery brought up a boot screen that ends in a loud noise (custom boot animation, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private boot-screen build, 2026-10
- **Seen:** a loud pop or screech when the sound came on after the start.
- **Cause (the author's reading):** stock almost always shows its first scene. With the random source repaired, the fifth scene ran too; it draws into 24 KB at `0x4314D5D8-0x431535D8`, which the author says the audio buffers share. Graphics written past file offset `0x3113D0` gave the same kind of noise.
- **Fix:** the fifth scene is switched off by its threshold.
- **Status:** fixed, says the author
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[doc]` {fadedlimes-kb-1228}
- **Rule:** A7, A92
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I378. A STRATA note could stop the sound on every track until a power cycle (RIFT test build 0.62-t17, Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT v0.62-t17 (test build), 2026-12-27/28
- **Seen:** a STRATA note could cut the sound on every track, or leave a constant tone, until the unit was switched off and on.
- **Cause:** a faulty instruction in STRATA's DSP code, per the project.
- **Fix:** v0.62-t18 corrects the instruction, and every build is now checked for that fault.
- **Update 2027-01-02:** the project now names the fault: a right shift beside a memory move was assembled without the sign of its count. The DSP refuses this form and the emulator does not check it. {dn2-rift-s0102}
- **Status:** fixed in code
- **Fix checked:** open
- **Note:** the release notes say nobody has tried the fix on a real Digitone yet, and do not say whether the fault was seen on a unit or in the emulator.
- **Severity:** audio
- **Evidence:** `[?]` {dn2-rift-1229} {dn2-rift-s0102}
- **Rule:** A154

### I379. One held key could play an unintended repeating sequence of pitches (DigiArp MIDI, Digitone mk1)
- **Unit:** Digitone mk1, stock OS 1.44, DigiArp MIDI DA27 0.9-dev11, by 2026-12-28
- **Seen:** with one key held, the transport stopped, RANGE 1 and zero offsets, the arpeggiator sometimes played a repeating sequence of different pitches.
- **Cause:** open; the emulator's exact MIDI traces did not reproduce it.
- **Fix:** none yet.
- **Status:** open
- **Fix checked:** none
- **Severity:** function
- **Evidence:** `[hw]` (seen on the unit) / `[emu]` (not reproduced) {digiarp-1229}
- **Rule:** A155

### I380. A new reverb stopped the DSP, raised alarms or crackled until its code left the cache blocks (Digiwerk, Digitone II)
- **Unit:** Digitone II, OS 1.12, Digiwerk test builds DW09, RV02 to RV05, MS02 and MS04, 2026-12-27 to 29
- **Seen:** DW09 gave no sound and the sequencer did not run; RV03 stopped with code 0x501 (an illegal instruction) read back over USB; other builds raised the alarm tone, and MS04 played for a while and then crackled all over.
- **Cause:** the reverb's hand-written DSP loops lay in L1 blocks 1 and 2, which hold the data caches; the SHARC manual forbids code there while the caches are on, and an instruction can be lost behind a cache miss.
- **Fix:** the loops moved to L2 (MS05 and later); a check in the project's tools now refuses code in those blocks. Digiwerk 0.7.0 ships the fixed reverb.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Note:** the fixed reverb ran 421,712 blocks (281 s) on the unit with no sample different from the reference.
- **Severity:** no-boot
- **Evidence:** `[hw]` {dn2-cfw-1230} {dn2-cfw-s0102}
- **Rule:** A156

### I381. A Digitone hung at boot once right after flashing (Drum Mode 0.12.0, Digitone mk1)
- **Unit:** Digitone mk1, Drum Mode build D120 (0.12.0), 2026-12-28/29
- **Seen:** right after flashing, the Digitone stuck on boot, and some synth Sounds had changed; after a few power cycles it booted, and the fault did not come back.
- **Cause:** open; the project parked the question.
- **Fix:** none; 0.12.1 and 0.12.2 followed without the fault being seen again.
- **Status:** open
- **Fix checked:** none
- **Severity:** no-boot
- **Evidence:** `[hw]` {drum-mode-1230}
- **Rule:** A157

### I382. Two of each added machine made the Octatrack sluggish, drift and crash (OCTABAM89, Octatrack MKI)
- **Unit:** Octatrack MKI, a Kyoti studio build of OCTABAM89 with BLACKPYRAMIDS_303, 2026-12-29
- **Seen:** with two of each added machine in a Part, the UI and sound got sluggish, timing drifted, it crackled and then crashed.
- **Cause:** with MACHINES each client counts only its own kind, but the hooks allow two added machines over all kinds (MC_LIMIT = 2); that limit was not kept.
- **Fix:** a per-Part limit that counts every added machine was asked for upstream (octabam#1641); not shipped yet.
- **Status:** fixed upstream (octabam#1652, merged 2027-01-01): on the MKI a third machine was refused in the list, in SRC SETUP and at TRACK PASTE
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {octatrack-kyoti-1230} {octatrack-kyoti-fw-s0102}
- **Rule:** A158

### I383. One added `rts` crashed the Octatrack (Modwerk base test twin)
- **Unit:** Octatrack MKI, a Modwerk base test twin in the Kyoti fork, by 2026-12-29
- **Seen:** the envelope-off twin crashed the unit.
- **Cause:** an `rts` was added to `mw_envelope_sent`, a routine that is reached by a jmp detour, not by a call, so the return went to a wrong place.
- **Fix:** the twin was dropped.
- **Status:** fixed in code
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {octatrack-kyoti-1230}
- **Rule:** A159

### I384. A group of all 16 tracks stayed silent, 15 played (private MIDI module, Digitakt II)
- **Unit:** Digitakt II, OS 1.17, a private MIDI module, 2026-12-28
- **Seen:** a group of all 16 tracks made no sound; 15 tracks played.
- **Cause:** the limit of 15 voices belongs to MPE, where one of the 16 channels is the manager. The module used it in every mode and refused the group as a whole.
- **Fix:** the limit counts for MPE only. All 16 tracks play in the emulator; not confirmed on a unit.
- **Status:** fixed in code
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` (symptom) / `[emu]` (fix) {own-findings-1230} (not independently checked)
- **Rule:** A160

### I391. A unit froze three times around USB (private test builds, Digitakt II)
- **Unit:** Digitakt II, OS 1.17 with private test builds, 2026-11-14, 11-15 and 11-16, a phone on USB each time
- **Seen:** once the screen froze and USB was gone, once there was no sound and a computer did not see the unit, once it froze while the phone was plugged and unplugged. No crash record; the log was healthy and then ended. heavylight has seen the freeze on the stock OS too.
- **Cause:** open. Stock's USB driver waits without a limit in several places (SB70); these waits are the suspects.
- **Fix:** none proven. A later test build gave up each wait after 1,000,000 passes and counted: on 2026-11-17, in 772 s with 13 connects, 9 bus resets and 3 stops, both flush waits reached the limit at all 3 stops and the two waits of the bus reset once each. The unit did not freeze, the screen hung briefly. So the flush bits do stay set for a long time on a unit; it does not show that stock would wait forever, nor that this caused the three freezes.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` (cause `[?]`) {heavylight-notes-1230} (not independently checked)
- **Rule:** A132
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I392. A frozen screen was a stopped DSP (private test build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17 with a private test build, 2026-10-29, the sequencer left running
- **Seen:** everything froze and the sound was a stuck buffer. A read-only probe over USB MIDI still answered: the UI task had waited in a DSP call for 61 s, the DSP had never taken the request (`0x40965b70` still held its length), and its reply no longer changed.
- **Cause:** the DSP had stopped before that call; why is open. The frozen screen was the consequence, because stock waits for the DSP's answer without a limit.
- **Fix:** none for the DSP stop. In the emulator a watch gave the semaphore once with the stock routine (`0x4000155c`) after a second of silence from the DSP and refused further calls, and the UI came back.
- **Status:** the freeze is explained, the DSP stop is open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` / `[emu]` (the watch) {heavylight-notes-1230} (not independently checked)
- **Rule:** A29
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I393. Two DSP stops in code in L1 bank 2 (private test builds, Digitakt II)
- **Unit:** Digitakt II, OS 1.17 with private test builds, 2026-11-10
- **Seen:** two builds stopped after 268 s and 101 s with an illegal-instruction trap, both times in the build's own code in bank 2 (`0x300000` to `0x31ffff`), below the cache. In the second case the instruction in memory was still right and the stacks had room.
- **Cause:** open. Rule A156 (no code in L1 blocks 1 and 2 while the data caches are on) fits both stops; that is our reading. Stops also happened in builds with nothing in bank 2.
- **Fix:** the next build had only data in bank 2 and held under the same playing.
- **Status:** avoided
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` (cause `[?]`) {heavylight-notes-1230} (not independently checked)
- **Rule:** A156
- **Fact:** [devices/digitakt-2-sharc-measured.md](devices/digitakt-2-sharc-measured.md)

### I394. A constant tone at 1.5 kHz in the USB sound (private test build, Digitakt II)
- **Unit:** Digitakt II, OS 1.17 with a private test build, December 2026
- **Seen:** a loud tone at 1.5 kHz and its multiples over USB, even in silence; the unit's own outputs were clean.
- **Cause:** the build's DSP part wrote status values into words 672 to 676 of its reply. These are samples of the last frame of every block, and 48,000 / 32 = 1,500: a tone at exactly 1.5 kHz means that something is wrong once per block. digikit made the same mistake with other words ([I406](#i406-diagnostic-words-in-the-reply-record-buzz-on-the-overbridge-effect-returns-digikit-digitakt-ii-and-digitone-ii-found-in-the-emulator)).
- **Fix:** the overwritten samples are put back before they are sent; the tone was gone.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {own-findings-1230} (not independently checked)
- **Rule:** A26
- **Fact:** [devices/digitakt-2-sharc-measured.md](devices/digitakt-2-sharc-measured.md)

### I395. After a boot-path fault the Digitakt would not turn on until it stayed unplugged (dt_og_plus_plus, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.52A, a dt_og_plus_plus test build, by 2026-12-30
- **Seen:** a fault in the boot path showed an exception screen and then left the unit refusing to turn on; switching it on twice in a row was not enough.
- **Cause:** the modded build's boot-path fault; why the unit then stays off is not known.
- **Fix:** leave the unit unplugged for a while, then the startup menu opens and stock goes back on over DIN MIDI (not USB).
- **Status:** fixed in code
- **Fix checked:** unit
- **Note:** the project keeps the boot loader, the updater and the update path's ranges of the main OS unchanged in every build, so this route stays open.
- **Severity:** no-boot
- **Evidence:** `[hw]` {dt-og-1231}
- **Rule:** A163

### I396. RAM kept its contents across an OS update, and a new build took the old build's data as its own (dt_og_plus_plus, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, dt_og_plus_plus test images, by 2026-12-30
- **Seen:** after an OS update the RAM above the OS's `.bss` still held the earlier build's state; a test image accepted the earlier stage's marker and called its table 8 bytes off.
- **Cause:** stock does not clear that RAM, and the marker did not tell the two builds' layouts apart.
- **Fix:** the marker now follows the code's layout; until it is this build's own, the first key event, kit save or kit load clears the state and writes it.
- **Status:** fixed in code
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {dt-og-1231}
- **Rule:** A164

### I397. New LFO waves did not show because the edits hit a table the OS had already copied away (FrankenDN2 V1.5, Digitone II)
- **Unit:** Digitone II, OS 1.11, FrankenDN2 V1.5 (first image), 2026-12-31
- **Seen:** the new wave's glyph drew, but the list of LFO shapes still ended at RAND.
- **Cause:** the base copies the live parameter table at boot (122,749 longwords, image `0x4033259c` to RAM `0x47a58000`); the three count edits were made at the stock addresses, in the copy nobody reads any more.
- **Fix:** the count bytes were patched in the table's source records that get copied; the fixed image was confirmed on the unit.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {frankendn2-0101}
- **Rule:** A166

### I398. A send-loop rewrite made the input meters lag and glitch (FrankenDN2 V1.0 to V1.1, Digitone II)
- **Unit:** Digitone II, OS 1.11, FrankenDN2 V1.0 to V1.1
- **Seen:** the recorder and track input meters lagged and glitched.
- **Cause:** dnfw's `sendloop`, a 24-byte rewrite at `0x400CF912`; a hardware A/B pinned it, while the emulator showed the interrupt about 9 % cheaper with it. The mechanism is unknown (bus or memory timing is suspected).
- **Fix:** V1.2 removed the rewrite.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` / `[emu]` (cheaper there) {frankendn2-0101}
- **Rule:** A167

### I399. A grafted page opener without the stock reference count gave DS0059 (FrankenDN2 V1.1c, Digitone II)
- **Unit:** Digitone II, OS 1.11, FrankenDN2 V1.1c
- **Seen:** error DS0059 when loading a new project, and on a page switch with a sample machine.
- **Cause:** the added registration skipped the `+8` page-slot reference count that the stock open path increments at `0x4005E8BE`, so a freed object was used again. The emulator never showed the crash.
- **Fix:** V1.1d adds the increment.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {frankendn2-0101}
- **Rule:** A168

### I400. MIDI TRACK to CHROMATIC crashed because a stock branch landed inside a detour (octabam-core, Octatrack MKII)
- **Unit:** Octatrack MKII, octabam-core, 2026-10-15
- **Seen:** MIDI TRACK set to CHROMATIC raised VEC 04 at `0x400bf10a`.
- **Cause:** an eight-byte detour at `0x400449b8` replaced a push that a stock MIDI branch from `0x400449b6` enters at `0x400449be`; the detour's runtime replayed the push for audio, but the MIDI path bypassed it.
- **Fix:** not stated in the note; reproduced under the project's emulator.
- **Update 2027-01-02:** the fix is a six-byte jump over the audio load only, which leaves the shared push in place; a gate selects CHROMATIC for audio and MIDI on both models. {ot-mods-hteah-s0102}
- **Status:** fixed in code
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` {ot-mods-0101} {ot-mods-hteah-s0102}
- **Rule:** A169

### I401. After the restart that follows an update, machines could start on old tables (dn2mk2, Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 builds before v1.22-t1
- **Seen:** right after an update the unit restarts without losing power, and PERC and Monomachine machines could then be silent, click or give a loud burst on each hit.
- **Cause:** tables left in RAM by the previous build survived the restart (see also I396).
- **Fix:** v1.22-t1 no longer starts machines on old tables; switching the unit off for a minute after flashing avoids it.
- **Status:** fixed in code
- **Fix checked:** open
- **Note:** the release notes say the fix is not yet confirmed on a real unit.
- **Severity:** audio
- **Evidence:** `[?]` {dn2mk2-0101}
- **Rule:** A164

### I402. A restart asked for from the computer left USB dead until a power cycle (Multitone, Digitone II)
- **Unit:** Digitone II, OS 1.12 with Multitone before 1.3.0, by 2026-12-31
- **Seen:** after a restart requested over USB, USB stayed dead in 9 of 71 restarts until the unit was switched off and on.
- **Cause:** the old restart did not leave USB cleanly first.
- **Fix:** Multitone 1.3.0 shuts USB down cleanly before the restart; none of 276 restarts failed on the unit.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {multitone-0102}
- **Rule:** A170

### I403. Sending drums through a new path made them late against their effects (Output Trim, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, Modwerk Output Trim build XX04, 2026-12
- **Seen:** MAIN changed by up to 9.2 dB in a third of an octave near 200 Hz.
- **Cause:** the build sent the drums through another stage, 2.58 ms late, while their effect returns were not delayed, so the two combined out of time.
- **Fix:** build XX05 holds the returns back as long (0.5 dB at most left).
- **Status:** fixed in code
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {modwerk-0102}
- **Rule:** A171

### I404. Pasting a source page gave a track another machine's knob values (OCTABAM90, Octatrack MKI)
- **Unit:** Octatrack MKI, OCTABAM90 test image, 2026-12-31
- **Seen:** a WAVE page pasted onto a FLEX track gave it WAVE's knob values, with no machine limit.
- **Cause:** the stock SRC page copy (`0x40026314`) and store (`0x40027e4c`) never carried an added machine's mark, per the project's reading.
- **Fix:** OCTABAM92; octabam v0.8.2 carries the fix.
- **Update 2027-01-02:** the form merged upstream (octabam#1655) also resets AMP and LFO as for a new machine; its own test image was not flashed. {octatrack-kyoti-fw-s0102}
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-0102} {octatrack-kyoti-fw-s0102}
- **Rule:** A172

### I405. Switching from a sample machine to a native one left blank parameters (FrankenDN2 before V1.6, Digitone II)
- **Unit:** Digitone II, OS 1.11, FrankenDN2 V1.0 to V1.5
- **Seen:** after switching a track from a sample machine to a native one, the parameter pages were blank until a page round trip.
- **Cause:** the base's graft replaces the stock machine-setter change path, so the old machine menu stayed current and the parameters were never read again.
- **Fix:** V1.6's switchfix; two earlier tries fixed the content but broke the menu, the third passed on the unit.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {frankendn2-0102}
- **Rule:** A173

### I407. A module that was never written crashed the first flash of TX machines v4 (Analog Rytm MK1)
- **Unit:** Analog Rytm MK1, hugz202's TX machines v4, 2026-10-11
- **Seen:** exception screen, vector 11 at PC `0x003c0000`, with garbled names.
- **Cause:** stub sections had no claim in the build's registry, so they were never written, while patches pointed into them. The check passed because nothing looked where a patch points.
- **Fix:** the build refuses sections without a claim and patches that point into unwritten space.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {rytm-mk1-mods-hugz202-s0102}
- **Rule:** A6

### I408. The screen of an Analog Four froze once with the Sidecar attached
- **Unit:** Analog Four MKII, OS 1.56, Sidecar 0.4.0's A4 mod
- **Seen:** audio and sequencer went on, the screen and keys stopped; ten tries did not bring it back.
- **Cause:** unknown.
- **Fix:** none; a power cycle clears it.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {sidecar-expander-s0102}

### I409. A Sidecar restarted after about a hundred USB disconnects
- **Unit:** Raspberry Pi 5 and 4 with an Analog Rytm, Sidecar before 0.6.0
- **Seen:** the Pi restarted after about 70 to 135 disconnects of the Rytm on a Pi 5.
- **Cause:** not stated in the release notes we read.
- **Fix:** 0.6.0; checked with 1,200 automatic disconnects and cables pulled by hand.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {sidecar-expander-s0102}

### I410. Screen and keys stopped while the delay played on (DELAY+, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, DELAY+ up to 0.23, user reports
- **Seen:** with a lot running, screen and keys stopped for good while the delay kept sounding.
- **Cause:** per the author, the audio render took all of the CPU, so the UI task never ran.
- **Fix:** 0.24 cut the cost; 0.27 drops AGE and RESO when the UI tick stops.
- **Status:** fixed in code; a check on a unit is not stated
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[doc]` {delayplus-dt-s0102}
- **Rule:** A34

### I411. A mono synth overran the stack of whatever task it interrupted (Digi Mono, Digitakt mk1)
- **Unit:** Digitakt mk1, Digi Mono with MACRO, builds up to 0.20
- **Seen:** random crashes: exception vector 4 at `0x00080000`, a dark screen with a held tone, or a freeze.
- **Cause:** the audio render is a level-5 interrupt and runs on the interrupted task's stack. One engine needed about 1.9 KB.
- **Fix:** 0.21 gives the render 4 KB of its own; 1.0 then played without a freeze on a unit.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {digi1-mods-s0102}
- **Rule:** A174

### I412. A long label froze the Digitakt when a knob was turned (Digi CMI, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, Digi CMI before 0.11 on machine-pages
- **Seen:** the unit froze at the turn of a knob; the emulator showed nothing.
- **Cause:** a label of 20 characters overran machine-pages' 16-byte pop-up buffer.
- **Fix:** 0.11 keeps these labels to 15 characters.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {digicmi-s0102}

### I413. A GRAIN track came back with the wrong sample after the power was cut (diginular, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.54, diginular before 0.9.0 on machine-pages 1.2
- **Seen:** wrong sample and wrong knob values after the next start.
- **Cause:** stock writes knob turns straight into the power-off copy at its own offsets, which breaks the packed record machine-pages keeps there. Other machines with extra values may have the same fault.
- **Fix:** 0.9.0 packs the record again on every tick.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[hw]` {diginular-s0102}

### I414. Two granular tracks froze the Digitakt mk1 (diginular 0.1.0)
- **Unit:** Digitakt mk1, OS 1.54, diginular 0.1.0
- **Seen:** two tracks took the CPU to 100 % and the UI froze, STOP included.
- **Cause:** the render had no limit.
- **Fix:** 0.2.0 gives the render a time budget, measured with a DMA timer.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {diginular-s0102}
- **Rule:** A34

### I415. An audio analysis in the UI task froze the screen (digirta test build, Digitakt mk1)
- **Unit:** Digitakt mk1, OS 1.53, digirta test build R001
- **Seen:** the UI froze.
- **Cause:** a filter bank ran on every sample in the UI task, which only gets the time the audio render leaves.
- **Fix:** the analysis now looks at short excerpts.
- **Status:** fixed in code
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {digirta-s0102}
- **Rule:** A34

### I416. Dense LFO movement froze a Digitakt that plays a Raspberry Pi voice (digitakt-sidecar-pi)
- **Unit:** Digitakt mk1, OS 1.54 patched, with a Pi 4B
- **Seen:** the unit stopped answering, all its counters at once. With the LFO's destination on NONE it runs on.
- **Cause:** open; the trigger is the USB traffic sent for every change.
- **Fix:** one fix was flashed and did not help.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {digitakt-sidecar-pi-s0102}

### I417. A malformed +Drive write took the Analog Four's SysEx down (digi-roll-studio probes)
- **Unit:** Analog Four MKI, 2026-08-29
- **Seen:** after a write request (`0x58`) it could not read, the unit answered no SysEx at all, not even the device request. It took four power cycles over the tests.
- **Cause:** the unit's SysEx API does not survive a body it cannot parse.
- **Fix:** use the layout Transfer sends: file handle, offset, CRC and length before the data.
- **Status:** understood; a power cycle brings the unit back
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {digi-roll-studio-s0102}

### I418. One lost take made every project save fail (Sketchbook, Digitakt II)
- **Unit:** Digitakt II, OS 1.16, a Flex recorder build of dt2-machine-lab
- **Seen:** QUICK SAVE and SAVE PROJECT AS ended with ERROR.
- **Cause:** the project pointed at a take in RAM that was gone after a restart, and stock aborts the whole save.
- **Fix:** such references are kept as missing samples; SAVE PROJECT AS then worked on the unit (2026-10-19).
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {dt2-machine-lab-s0102}

### I419. A recorder refused to arm because its checks described one emulator run (Sketchbook, Digitakt II)
- **Unit:** Digitakt II, OS 1.16
- **Seen:** the recorder refused to start, with REF CLOCK 0.
- **Cause:** its checks wanted both transport flags at 1 and compared twelve pattern bytes with one emulator project.
- **Fix:** it uses stock's own play test and checks only master length, mode and scale.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {dt2-machine-lab-s0102}

### I420. Drum Mode was off after a power cycle although it had been saved (Digitone mk1)
- **Unit:** Digitone mk1, OS 1.44, Drum Mode 0.11.0
- **Seen:** after power-on Drum Mode was off and its notes were the defaults.
- **Cause:** the unit starts from a copy of the project written at power-off, and the mod's data never reached that copy.
- **Fix:** 0.11.1 writes into the copy too.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** data-loss
- **Evidence:** `[hw]` {digitone-drum-mode-s0102}

### I421. A write during the boot report wiped the remembered firmware (Multitone kit before 1.3.0)
- **Unit:** Digitone II, OS 1.12
- **Seen:** the +Drive root held zeros and the picked firmware was forgotten.
- **Cause:** the boot report and the SysEx receiver shared one sector buffer.
- **Fix:** 1.3.0; repeated in the emulator first.
- **Status:** fixed in a release
- **Fix checked:** emulator
- **Severity:** data-loss
- **Evidence:** `[hw]` {multitone-s0102}

### I422. Multitone hung at power-on when the buttons answered late (Digitone II)
- **Unit:** Digitone II, OS 1.12, Multitone 1.3.0 and older
- **Seen:** Multitone did not load and the unit hung; off and on again helped.
- **Cause:** the panel did not answer in time.
- **Fix:** 1.3.1 loads anyway.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** no-boot
- **Evidence:** `[doc]` {multitone-s0102}

### I423. Insert effects appeared in a project that never had them (DN2 WISHES)
- **Unit:** Digitone II, OS 1.12, builds before 2026-12-05
- **Seen:** effects came back after restarts on a clean project.
- **Cause:** the mod loaded its own working copy at every power-on, whichever project stock restored.
- **Fix:** each record names its project and is loaded only for it.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[hw]` {dn2-wishes-s0102}

### I424. A first start with one mod erased another mod's data on the +Drive (DN2 WISHES, dn2mk2)
- **Unit:** Digitone II, OS 1.12, WISHES 2.0.1 and older on a +Drive used with dn2mk2
- **Seen:** every dn2mk2 project lost its microtuning and the sample lists of banks B to D.
- **Cause:** not stated in the text we read.
- **Fix:** 2.1.0; what an older build erased is lost.
- **Status:** fixed in code
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {dn2-wishes-s0102}
- **Rule:** A175

### I425. RIFT could record over samples that dn2mk2 had stored (Digitone II)
- **Unit:** Digitone II, OS 1.11, RIFT before v0.62-t17 on a +Drive shared with dn2mk2
- **Seen:** possible loss of samples when a unit moves between the two mods; no case is named.
- **Cause:** RIFT did not see banks B, C and D, nor the second half of a stereo sample.
- **Fix:** t17 finds these banks at power-on and leaves them alone.
- **Status:** fixed in a test build
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {dn2-rift-s0102}
- **Rule:** A175

### I426. Every knob turn on a held trig dropped the screen back (FrankenDN2 V1.1 to V1.3)
- **Unit:** Digitone II, OS 1.11
- **Seen:** with a trig held for a parameter lock, each encoder move brought the normal display back. The locks were still recorded.
- **Cause:** a fix of the mod cleared the busy byte at owner +0x268, which stock uses to decide whether to show the locked value.
- **Fix:** V1.4 takes that fix back.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {frankendn2-s0102}

### I427. A guard against late frames silenced a track (LFO4 1.0.5, Digitone II)
- **Unit:** Digitone II, OS 1.11, a tester's unit
- **Seen:** one track fell silent in a busy fast pattern while the others played.
- **Cause:** the guard held back a late frame to the DSP and carried over only the note-on and note-off masks; the rest of the frame was lost.
- **Fix:** 1.0.7 removes the guard; the same build without it was clean.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {dn2-firmware-explore-s0102}

### I428. The track wheel lagged after a busy pattern (Kitbasher private build, Machinedrum)
- **Unit:** Machinedrum, private build on X.14
- **Seen:** the track wheel and the display lagged.
- **Cause:** a wrapper in flash sat in front of a routine called about 20,000 times a second.
- **Fix:** after the first call the real target is written back into the call sites.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kitbasher-s0102}
- **Rule:** D16

### I429. A sample player was silent because its pitch knob was second (SMP-PL, Machinedrum)
- **Unit:** Machinedrum MKII, MDX X.20, a user machine
- **Seen:** no sound on the unit.
- **Cause:** the pitch parameter was second and read at the trig.
- **Fix:** pitch first, read in RENDER.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {machinedrum-usr-drelva-s0102}

### I430. One wrong mute-group byte stalled the Machinedrum for seconds (Machinedrum kit)
- **Unit:** Machinedrum, a build based on X.13
- **Seen:** incoming notes were not served for seconds at a time.
- **Cause:** a mute-group byte of 0x74 made each trig of its track damage another track's DSP counter (stock does not check it, see the Machinedrum section of STOCK-BUGS).
- **Fix:** all 32 group bytes set to none with the per-track commands.
- **Status:** understood
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {machinedrum-kit-s0102}

### I431. Changing pattern during play could crash a Model:Cycles (Techno Edition before v1.22)
- **Unit:** Model:Cycles, OS 1.13, user photos
- **Seen:** an EXCEPTION screen on a change of pattern, kit or project.
- **Cause:** the code of an added machine that still played was swapped out of fast memory.
- **Fix:** v1.22 leaves a playing machine in place and reloads the code after every swap.
- **Status:** fixed in code
- **Fix checked:** emulator
- **Severity:** crash
- **Evidence:** `[hw]` {modded-cycles-techno-s0102}

### I432. Model:Cycles builds hung at the start once the payload grew (Motor:Cycles)
- **Unit:** Model:Cycles, OS 1.13
- **Seen:** the start screen stayed.
- **Cause:** the boot payload with its trampoline reached past about `0x401d0000` in the image. Bytes there that nothing reads did no harm.
- **Fix:** keep the payload below that address.
- **Status:** understood
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {motorcycles-s0102}

### I433. Old projects switched a distortion on and the USB sound dropped (Motor:Cycles before RC11)
- **Unit:** Model:Cycles, OS 1.13
- **Seen:** distortion came on by itself, overloaded the audio and the USB connection dropped.
- **Cause:** the mod kept settings in spare bytes of the sound, and older projects held random values there.
- **Fix:** RC11.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[doc]` {motorcycles-s0102}

### I434. Moving screen code made the audio stutter (Motor:Cycles)
- **Unit:** Model:Cycles, OS 1.13
- **Seen:** playback stuttered on the unit.
- **Cause:** moving the UI code shifted the audio routines to other addresses.
- **Fix:** the release was withdrawn and rebuilt with the audio code where it was.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {motorcycles-s0102}

### I435. A build that was faster in the emulator was slower on the unit (SuperModel 2.73 and 2.74)
- **Unit:** Model:Cycles, OS 1.13, private builds
- **Seen:** clicks and slowdowns, worse than before.
- **Cause:** not known; the emulator had called the builds sample-exact and lighter.
- **Fix:** rejected.
- **Status:** open
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {supermodel-edition-s0102}
- **Rule:** A167

### I436. A mod's own USB DISK MODE damaged a CF card (octemu USB audio, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** the PRESETS folder and Sets came back as entries of zero bytes.
- **Cause:** the mod called stock's attach routine while the unit still had the card mounted. Stock unmounts first.
- **Fix:** unmount the card before the attach.
- **Status:** understood
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[hw]` {octemu-s0102}
- **Rule:** A176

### I437. Loaded samples overwrote mod code in the FLEX heap (octemu USB audio, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** vector 4 in the frame interrupt after a project change.
- **Cause:** the code sat at the bottom of the FLEX sample heap. Changing the start constants is not enough, because the heap is set up before.
- **Fix:** move the heap's base cursor up.
- **Status:** understood
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {octemu-s0102}
- **Rule:** A43

### I438. Switching on a USB input endpoint crashed an Octatrack twice (octemu USB audio)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** two crashes on a real unit.
- **Cause:** the endpoint's queue head was not cleared, so the controller followed the garbage left there at power-on.
- **Fix:** clear the queue head first.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {octemu-s0102}
- **Rule:** A177

### I439. A wait or a second heavy insert wedged the Octatrack (DISTORX)
- **Unit:** Octatrack MKI, OS 1.40C
- **Seen:** the unit stood still until a power cycle.
- **Cause:** the insert moved too far in core 1's frame: waits of 10 and 12 steps of 256 cycles were too long.
- **Fix:** 8 steps were enough to cure the noise the wait was for (next incident).
- **Status:** understood
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {acidtrack-modules-s0102}

### I440. Bursts of junk on track 1 with a sample playing (DISTORX, Octatrack)
- **Unit:** Octatrack MKI, OS 1.40C
- **Seen:** short blocks of 16 wrong samples, on T1 only.
- **Cause:** inferred: an insert that ends late in core 1's frame copies its block while the main CPU reads T1 back.
- **Fix:** a lighter insert.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {acidtrack-modules-s0102}

### I441. A grown code stub froze the logo screen (OCTAMAX, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** the unit stayed on the logo although every test of the single stubs had passed.
- **Cause:** one stub grew and a detour typed in by hand still jumped to the old address.
- **Fix:** targets come from the symbol table and are checked in the finished image.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** no-boot
- **Evidence:** `[hw]` {octamax-s0102}
- **Rule:** A6

### I442. A return address kept in one global slot crashed the unit (OCTAMAX, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** vector 0B while a scene key was held and a track level turned.
- **Cause:** the hook was entered a second time before the first had returned, and the saved address was overwritten.
- **Fix:** not stated; such a hook must save its return address per call.
- **Status:** understood
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {octamax-s0102}

### I443. Filters ran away on the unit when the low cut came in (MOCKTRON, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** the DSP master stage ran away; neither emulator showed it.
- **Cause:** direct-form biquads did not stay stable on the chip.
- **Fix:** one-pole filters with 48-bit state.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {octatrack-mocktron-s0102}
- **Rule:** A178

### I444. A low cut under 85 Hz silenced the Octatrack (MOCKTRON)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** silence on the unit, sound in both emulators.
- **Cause:** a filter coefficient below 2^-7.
- **Fix:** the coefficient is sent 32 times larger and scaled back on the DSP.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` {octatrack-mocktron-s0102}
- **Rule:** A178

### I445. Parameter locks landed in the wrong place (OCTASEQ builds 34 to 36, Octatrack)
- **Unit:** Octatrack, OS 1.40C; whether it was seen on a unit is not stated
- **Seen:** every lock on a held trig went into the step before, or into the trig masks and track settings.
- **Cause:** a guard added to the lock writer used the offset 0x3b in place of 0x59.
- **Fix:** build 37.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {octatrack-octaseq-s0102}

### I446. A crash while editing a filter with two CPU supersaws (radiohagen modules, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C
- **Seen:** an exception screen.
- **Cause:** not found; the emulator does not repeat it.
- **Fix:** none.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octatrack-modules-radiohagen-s0102}

### I447. A silent hang after 5 to 20 minutes (TrackPatterns 0.1.0, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, two test images
- **Seen:** the unit hung on the main screen with a pattern chosen per track.
- **Cause:** not found; an image without the trig lights was made to narrow it down.
- **Fix:** none.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {trackpatterns-s0102}

### I448. Four-in, four-out USB audio kept restarting on a Mac (octabam usb-io test build, Octatrack MKI)
- **Unit:** Octatrack MKI with macOS
- **Seen:** the Mac stopped and started the device hundreds of times and the sound was chopped; the stream ran at about half speed.
- **Cause:** not established.
- **Fix:** none stated.
- **Status:** open
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` {octalab-s0102}

### I449. A patcher's history names a bricked Octatrack (midisc 1.40MIDISC8.2)
- **Unit:** Octatrack, OS 1.40C; only a commit message tells it
- **Seen:** "hardware brick" with the build that sent CHAN T1-T8 elsewhere. How the unit was brought back is not stated.
- **Cause:** not stated.
- **Fix:** the route was switched off and the page later went back to 8.1.
- **Status:** withdrawn
- **Fix checked:** not-stated
- **Severity:** no-boot
- **Evidence:** `[doc]` {midisc-patcher-s0102}

### I450. A take could be replaced by a sample that was still loading (dn2mk2 up to v1.20-t1, Digitone II)
- **Unit:** Digitone II, OS 1.11; a case on a unit is not named
- **Seen:** a recording saved while LOAD TO PROJECT was copying could be lost, and the screen still said SAVED.
- **Cause:** both used the same slot.
- **Fix:** v1.21-t1 never lets them share one.
- **Status:** fixed in a test build
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {dn2mk2-s0102}

### I451. CONTROL ALL from a mod's page changed the wrong knobs on other tracks (dn2mk2, RIFT; Digitone II)
- **Unit:** Digitone II, OS 1.11, dn2mk2 up to v1.17-t1, RIFT up to v0.62-t13
- **Seen:** holding TRK and turning a knob set odd values on tracks with another machine, FM Tone tracks could show ERR on RATIO B, and the saved project kept it.
- **Cause:** the page's slot numbers mean something else on a track with another machine.
- **Fix:** dn2mk2 v1.19-t1 and RIFT t16 follow each track's own machine; RIFT also resets the spoiled values on load.
- **Status:** fixed in test builds
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {dn2mk2-s0102} {dn2-rift-s0102}
- **Rule:** A179

### I452. A new stereo file played in mono until a restart (dn2mk2 v1.17-t1, Digitone II)
- **Unit:** Digitone II, OS 1.11, a tester's unit
- **Seen:** one file in mono.
- **Cause:** not found.
- **Fix:** none.
- **Status:** open
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[doc]` {dn2mk2-s0102}

### I453. Some spoken consonants never reached their vowel (dn2mk2 before v1.16, Digitone II)
- **Unit:** Digitone II, OS 1.11
- **Seen:** some VO-6 notes stayed silent.
- **Cause:** voices were switched off after 32 silent blocks, and these sounds start 41 to 68 blocks after the strike.
- **Fix:** 128 blocks for a note that has not been heard yet.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** audio
- **Evidence:** `[doc]` {dn2mk2-s0102}

### I454. An encoder turn on an empty FX page crashed the unit (first KYOTI image, Octatrack MKI)
- **Unit:** Octatrack MKI, OS 1.40C, KYOTI V1.0
- **Seen:** crash on an FX page set to NONE, and on the PLAYBACK or LFO page of the master track.
- **Cause:** code and data lay in the tail of a stock page description that the page drawing reads.
- **Fix:** V1.1 was flashed and no longer crashed.
- **Status:** fixed in a release
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {octatrack-kyoti-fw-s0102}
- **Rule:** A43

### I455. Two measuring builds crashed about 35 seconds into a USB take (KYOTI, Octatrack)
- **Unit:** Octatrack, OS 1.40C, Modwerk base, 303 voice with timing probes
- **Seen:** the stock UI tick task went on at a wrong address.
- **Cause:** suspected, not proven: too little stack, because the frame interrupt runs on the interrupted task's stack.
- **Fix:** none stated.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octatrack-kyoti-fw-s0102}
- **Rule:** A174

### I456. A module loader that held interrupts off stopped the DSPs (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base
- **Seen:** about one install in ten stopped the DSPs.
- **Cause:** the loader held the frame interrupt (level 5) off for up to 760 µs. Holds of 100 to 200 µs did no harm, 300 µs stopped the frames.
- **Fix:** keep each hold under about 200 µs.
- **Status:** understood
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-s0102}
- **Rule:** A180

### I457. The unit ran a removed module's code (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base
- **Seen:** a crash some time after a machine module was removed.
- **Cause:** stock copies a track's renderer from the type table (`0x400d6434`) into per-track slots (`0x400d61f0`, then `0x400d61d0`); putting the table back leaves the slots on freed code.
- **Fix:** clear the slots as well.
- **Status:** understood
- **Fix checked:** not-stated
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-s0102}

### I458. Leaving USB DISK MODE on the unit while a Mac held the card froze it (Modwerk Songbook, octabam-bus; Octatrack)
- **Unit:** Octatrack, OS 1.40C; an MKI with Modwerk base 0.8.5, and twice a unit with octabam-bus
- **Seen:** the whole unit froze, on the MKI at the next card access.
- **Cause:** on the MKI stock's mass-storage reply waited for the host (PC `0x4001d078`); for octabam the cause is open.
- **Fix:** eject the card on the computer first, then leave DISK MODE.
- **Status:** open; the way round is known
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-s0102} {octabam-s0102}
- **Rule:** A181

### I459. Changing the buffer size in the DAW froze the Octatrack (octabam USB audio)
- **Unit:** Octatrack MKI, OS 1.40C, octabam
- **Seen:** USB stopped answering and the unit stood still until a power cycle.
- **Cause:** open; the host sent two interface changes 40 ms apart while the unit was its open input.
- **Fix:** do not change buffer size or sample rate while the unit is the open input.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-s0102}

### I460. The DSP stopped with USB audio, MIDI clock and a program change together (octabam CX OSC, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C
- **Seen:** the DSP's frame loop stopped.
- **Cause:** too much work in the frame, as the project reads it.
- **Fix:** the module was made lighter and is back in the releases; the recipe that showed the fault was not run again.
- **Status:** fixed in code
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-s0102}

### I461. Knob turns on a step with a sample lock were stored as hidden locks (octabam PLOCKS P2, Octatrack)
- **Unit:** Octatrack, OS 1.40C; a case on a unit is not named
- **Seen:** stray locks on page 2.
- **Cause:** the sample-lock pop-up was taken for the FX SETUP window.
- **Fix:** fixed; clear the locks of steps locked before.
- **Status:** fixed in a release
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[doc]` {octabam-s0102}

### I462. A burst of mixed-up samples soon after a USB stream opens (octabam USB audio, Octatrack)
- **Unit:** Octatrack, OS 1.40C
- **Seen:** most streams have one burst 0.5 to 1.5 s after the start and are clean after it.
- **Cause:** open.
- **Fix:** drop the first two seconds of a take, or keep the stream open.
- **Status:** open
- **Fix checked:** open
- **Severity:** audio
- **Evidence:** `[hw]` {octabam-s0102}

### I463. 128-step tracks were saved as their first half twice over (Synfact prototypes, Syntakt)
- **Unit:** Syntakt, OS 1.42
- **Seen:** steps 65 to 128 were written as steps 1 to 64.
- **Cause:** every save runs all 128 patterns through a routine (`0x400ae3b0`) that calls the encoder by a call of its own, past the calls the mod watched.
- **Fix:** prototype 0.21.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[hw]` {synfact-s0102}
- **Rule:** A182

### I464. The screen swapped a track's halves in the middle of a save (Synfact prototypes, Syntakt)
- **Unit:** Syntakt, OS 1.42
- **Seen:** parameter locks of both halves were mixed in the saved file.
- **Cause:** the save runs in the project manager's task, not in the UI task.
- **Fix:** prototype 0.23 swaps only under the state lock and never during a guarded call.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** data-loss
- **Evidence:** `[hw]` {synfact-s0102}
- **Rule:** A182

## E. Emulator or toolchain disagreed with the unit

### I36. The emulator undercounted DSP time by 2x to 12x
- **Unit:** Digitakt II (70b185's project; digimod's Plaits mod)
- **Seen:** device cycles about 2x the emulator's instruction count for code reading DDR; a hard stop the emulator showed overshooting by ~25k overshot by ~75k on the unit; digimod reports 7-12x on hardware for one case.
- **Cause:** the emulators model no memory stalls.
- **Fix:** budget with silicon costs; leave a margin; measure once per project on the unit.
- **Status:** known limit.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {own-dt2-notes} {digimod}
- **Rule:** A35, C4, C10
- **Fact:** [devices/digitakt-2-sharc-measured.md](devices/digitakt-2-sharc-measured.md)

### I37. A SHARC emulator shifted every fractional multiply
- **Unit:** Digitone II (complex-ping's emulator)
- **Seen:** found when the emulator was checked against stock routines.
- **Cause:** the emulator shifted every fractional multiply left; the PRM shifts only signed x signed.
- **Fix:** fixed in the emulator; `sharc_checks.py` calls stock routines and compares.
- **Status:** fixed.
- **Fix checked:** emulator
- **Severity:** none
- **Evidence:** `[emu]` {dn2-skill-md}
- **Rule:** C10
- **Fact:** [devices/digitone-2-os111-reference.md](devices/digitone-2-os111-reference.md)

### I38. Low-window flash pointers boot in the emulator and hang on the unit
- **Unit:** Machinedrum / Monomachine (Gearmulator board model)
- **Seen:** images boot in the emulator and hang on the unit.
- **Cause:** after the OS remaps CS0, nothing decodes the low window on hardware; the emulator maps flash at `0x0` and `0x10000000`.
- **Fix:** link and point through `0x10000000`; scan images for low pointers.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** no-boot
- **Evidence:** `[hw]` {mdkit-docs}
- **Rule:** A53
- **Fact:** [devices/machinedrum-monomachine.md](devices/machinedrum-monomachine.md)

### I39. The default compression level corrupted a DN2 image
- **Unit:** Digitone II
- **Seen:** corrupt image.
- **Cause:** section 4's in-place loader has a stock margin of +31,182 bytes; elektron-firmware-tool's `-l 3` gives -39,318. Stock DT2 1.17 also fails the in-place path (margin -31,912).
- **Fix:** check the margin at every loader stage; a dense packer.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {dn2-cfw-handoff}
- **Rule:** A14
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md)

### I40. A "no change" rebuild came out 2 bytes short
- **Unit:** Analog Rytm MK1
- **Seen:** the null repack failed.
- **Cause:** elektron-firmware-tool padded ELE2 containers to 2 bytes; stock pads to 4.
- **Fix:** pad to 4; always null-repack the stock file first.
- **Status:** fixed in hugz202's patch. The check is a host run: with the patch the untouched stock file rebuilds byte for byte (`docs/HAZARDS.md`) {rytm-mk1-mods} (checked 2026-12-14).
- **Fix checked:** emulator
- **Severity:** none
- **Evidence:** `[hw]` {rytm-mk1-mods}
- **Rule:** A6, A32
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I41. A label defined twice resolved to the wrong file
- **Unit:** Digitakt II (Plaits kernels, caught before a unit)
- **Seen:** each kernel's own test passed; the merged image jumped into the wrong file.
- **Cause:** a label defined in two sources resolves to one of them in the merged object.
- **Fix:** unique label prefixes per file.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[emu]` {dt2-plaits}
- **Rule:** D4
- **Fact:** [devices/digitakt-2-dsp-optimizing.md](devices/digitakt-2-dsp-optimizing.md)

### I42. Checks reported success about work they never did
- **Unit:** Digitone II (dnfw LFO4 bridge)
- **Seen:** the build passed every check and faulted on the unit.
- **Cause:** snapshot harnesses cleared code no real boot ran; a boot gate printed "Safe to flash" after its coverage section was deleted; an emulator call returned 0 for a present value.
- **Fix:** every check gets a control that must fail.
- **Status:** rule.
- **Fix checked:** none
- **Severity:** crash
- **Evidence:** `[hw]` {dn2-lfo4}
- **Rule:** C8
- **Fact:** [AGENT-RULES.md](AGENT-RULES.md)

### I53. Boot-screen frames were upright in the emulator and flipped on the panel
- **Unit:** Digitakt II, OS 1.17 (digikit, branch image), 2026-11-08
- **Seen:** a boot screen whose bar was at the bottom in the preview and the emulator appeared at the top on the panel; left-to-right fill was unchanged.
- **Cause (shown on the unit, plus a comparison of the stock logo with the bootloader picture: 0 mismatching pixels after a vertical flip):** the emulator decodes the intro bitmap as if the intro flush flipped like the main-UI blit. On the panel, intro rows are stored top-down mirrored. Why the intro path differs (flush routine or panel scan direction) is not established.
- **Fix:** digikit's `.dkbs` frames, safe screen and pixel helper use the panel's layout. The emulator decoder is not fixed yet.
- **Status:** worked around; emulator still wrong for intro frames.
- **Fix checked:** emulator
- **Severity:** function
- **Evidence:** `[hw]` {digikit-f117}
- **Rule:** C10, D13
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#the-stock-intro-and-boot-screens-digikit-finding-117-dt2-117-and-dn2-111112-digikit-f117)

### I56. A test plan pressed the wrong key, and the emulator reference did not match the unit
- **Unit:** Analog Rytm MKII, OS 1.74 (Modwerk, Kit A/B runs KBH7 and KBH8), 2026-11-08/09
- **Seen:** two runs tested only the KIT-menu path; another run stopped because the unit's kit list draws markers after kits 02-16 that the emulator's reference image lacks.
- **Cause (caught in review):** rytm2_mods' documentation gives the reload key as NO + PLAY, so the remote-key plan pressed transport PLAY; the OS 1.74 manual says NO + PLAY MODE.
- **Fix:** rerun with NO + PLAY MODE and narrow the screen check to the cursor row.
- **Status:** passed in KBH8 (CONFLICTS S18).
- **The markers (added 2026-12-28, read from the code):** they mark kits no pattern uses, and appear only after a background pass of about three minutes, so a freshly started emulator has none yet; leave that column out of a screen check ([analog-rytm.md](devices/analog-rytm.md#modwerk-rytm-modules-and-stock-behaviour-os-174-2026-11-10-modwerk-rytm-modtests)). `[doc]` {iced-cream-faults-1228}
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[hw]` {modwerk-rytm-modtests}
- **Rule:** C8, C10
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#modwerk-rytm-modules-and-stock-behaviour-os-174-2026-11-10-modwerk-rytm-modtests)

### I61. Odd jump targets froze a Digitakt II at boot; the emulator kept running
- **Unit:** Digitakt II, OS 1.17 (elekloader core-dt2 2.0), fixed 2026-11-08
- **Seen:** the unit froze at boot.
- **Cause (per the fix's commit message):** byte-aligned code sections put routines at odd addresses; a jsr/jmp to an odd address stops the ColdFire with an address error (vector 3), while the emulator keeps running.
- **Fix:** the linker refuses an odd-target absolute jsr/jmp into mod RAM; each code section starts with a 2-byte alignment.
- **Status:** guarded in the builder.
- **Fix checked:** source
- **Severity:** no-boot
- **Evidence:** `[hw]` (commit message only) {elekloader-oddjump}
- **Rule:** A42
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#sound-parameters-overdrive-and-run-time-machines-digikit-dt2-117--dn2-112-2026-11-10-digikit-f119)

### I67. Code built into .bss crashed a Digitakt II at boot; the emulator ran the zeros
- **Unit:** Digitakt II, OS 1.17 (gdeo607's Digi2Core, core-dt2 2.4-2.6), fixed in 2.6.1 on 2026-11-09
- **Seen:** right after boot the unit stopped with an illegal-instruction exception.
- **Cause (per the 2.6.1 note):** two new routines were placed in `.bss` instead of the code section, so the unit jumped into zero-filled memory. The emulator executed the zeros as no-ops and booted.
- **Fix:** the routines are code again in 2.6.1. The README says not to flash a 2.4, 2.5 or 2.6 build; Digi2MacroOSC and Digi2ElixirPotionsDRUM still name core 2.4.
- **Update 2027-01-02:** both mods have since moved to core-dt2 1.3 with machines-dt2. {digi2digiseq-s0102}
- **Status:** fixed in 2.6.1.
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {digi2core} {digi2digiseq-s0102}
- **Rule:** A42, C10
- **Fact:** [AGENT-RULES.md](AGENT-RULES.md)

### I66. A feature that crosses ColdFire and DSP passed the gate and failed on units
- **Unit:** Digitone II, OS 1.11 (dn2mk2 v0.45/v0.46, BOUNCE), 2026-11-08/09
- **Seen:** on testers' units BOUNCE recorded nothing, or recorded and never played back.
- **Cause:** unknown. The gate never ran the ColdFire and the DSP together. Per the v0.48 notes the recorder trigs fired and takes were made, but the track never played its buffer.
- **Fix:** BOUNCE removed from the menu in v0.47 and its code removed in v0.48 (old projects load, the track silent). v0.48 adds a coupled emulator that runs both processors one audio block at a time (faithful in order and content, not in timing margins) and the first gate step on it; FLEX, the replacement, is to be tested from recording to playback on it.
- **Status:** BOUNCE removed; its replacement FLEX shipped in v0.49 (2026-11-11). Why BOUNCE failed is unknown.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {dn2mk2-v046} {dn2mk2-v047} {dn2mk2-v048} {dn2mk2-s0102}
- **Rule:** C4, C2
- **Fact:** [devices/digitone-2-internals.md](devices/digitone-2-internals.md#dn2mk2-findings-v045-v048-os-111-2026-11-11)

### I84. Uninitialised shared-window memory crashed DSP core 1 on a cold boot; the emulator starts it at zero
- **Unit:** Octatrack MKII, AERIA OS bring-up builds, 2026-11-11
- **Seen:** after a cold boot core 1 sent one report and crashed; a crashed core 1 then blocked a DSP reload over USB until a power cycle.
- **Cause (found on the unit):** core 1's slot table in the shared window held random values at power-on; the emulator zeroes that memory.
- **Fix:** core 1 clears its table before it starts.
- **Status:** fixed. After the fix core 1 ran on the unit from a RAM-loaded test build and kept up with every block, as `docs/LOG.md` reports {aeria-log} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {aeria-log}
- **Rule:** C10
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I98. MIDI hits on a software voice were silent on a Rytm; the emulator could not show it
- **Unit:** Analog Rytm MKII, OS 1.74 (BD ANALOG development builds), 2026-11-05
- **Seen:** 39 of 40 MIDI hits were silent.
- **Cause (found on the unit, then from stock's code):** a MIDI trig sets the voice timer to a start tick of 0-15 or later, but the base took a hit only when it read 0; rytm-emu does not trigger track 1 from pads or MIDI, so only sequencer trigs had been tested.
- **Fix:** the voice waits for the scheduled tick, as stock BD CLASSIC does (`0x40110a06`).
- **Status:** fixed. Build AB07 passed the 808 run on the unit rig over USB on 2026-11-05 (select, switch, tune, decay, attack, sweep, LOW and velocity), as `TESTING.md` reports {modwerk-rytm-analogbd} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** audio
- **Evidence:** `[hw]` / `[emu]` {modwerk-rytm-analogbd}
- **Rule:** C10
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I106. A UI pointer the emulator filled stayed 0 on a Digitakt II
- **Unit:** Digitakt II, OS 1.17 (Modwerk's Track Names, first build, the author's unit), 2026-11-13
- **Seen:** the module loaded but never recognised the Internal Mixer, so no track names were drawn; in digikit's emulator it worked.
- **Cause (shown on the unit):** the module found the mixer through the view controller's page-set pointer at `+0x9c`, which was non-zero in the emulator and 0 on the unit.
- **Fix:** 0.1.3 recognises the mixer from the frame the OS has just drawn; about 2 h on the unit with core 1.0.
- **Status:** fixed.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-dt2-tracknames}
- **Rule:** C10
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I112. The compiler merged two stores and broke a step move (trig-seedr, emulator)
- **Unit:** none (analog-emu), trig-seedr 0.4.0 for Analog Rytm MKII OS 1.74, 2026-11-15
- **Seen:** a moved step lost its note and velocity and corrupted the step before it.
- **Cause (found in the emulator and the compiler output):** Homebrew m68k-elf-gcc 16.2 at -O2 miscompiled a struct copy followed by stores to its fields; with store merging one 4-byte store landed 6 bytes early.
- **Fix:** from 0.4.1 every ColdFire build (the mod, core-ar2, the device checks) uses `-fno-store-merging`. 0.4.0 had passed every emulator check, so the same fault may sit in code the checks do not reach.
- **Status:** fixed in 0.4.1; not run on a unit.
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[emu]` {trig-seedr-1116}
- **Rule:** A41
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#step-records-locks-and-the-stock-write-routines-trig-seedr-mkii-os-174-analog-emu-only-2026-11-14-trig-seedr-notes)

### I117. Two ColdFire instruction forms where GCC and ot_emu disagree (Octatrack, emulator)
- **Unit:** none (octabam's ot_emu), TELOS 0.1 for Octatrack OS 1.40C, 2026-11-14
- **Seen:** the boot linker misbehaved in the emulator until two code patterns were removed.
- **Cause (found in the emulator and the compiler output):** for `move.b (a0)+,(0,a0,a1)` GCC assumes the destination uses the old a0 and ot_emu the new one; for a byte push to `-(sp)` GCC assumes SP moves by 1 and ot_emu by 2.
- **Fix:** `dl_memcpy` kept out of line and `-fno-ipa-sra`, so neither form is in the build.
- **Status:** avoided; which reading the ColdFire takes is not checked on a unit (H29).
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[emu]` {telos-ot-1117}
- **Rule:** A42
- **Fact:** [devices/octatrack.md](devices/octatrack.md#telos-and-dspload-ot-boot-order-card-mount-run-time-dsp-code-os-140c-2026-11-1416-telos-ot-1117-elekloader-1117)

### I120. A landing on the boundary tick was exact in the emulator and sometimes a step off on the unit
- **Unit:** Octatrack MKI, OS 1.40C (KYOTI with Clyps, CL25), 2026-11-12
- **Seen:** with DIRECT JUMP on, a loaded sequence now and then came in one step off and fell into phase at the next step.
- **Cause (from the report and the code; the emulator's exact clock never shows it):** CL25 landed on the boundary tick and purged the old boundary event only if its fire time was at or after the sample clock; on the unit that clock runs in audio frames, so the comparison flipped by a frame and the old step stayed. Tick-level oracles in the emulator had passed.
- **Fix:** CL26 lands a tick before the boundary (ahead 2) and purges a full tick ahead (measured margin: one tick in every purge); RELOAD_FROM_PROJECT and DIRECT JUMP V7.1 took the same rule. CL29 "timing correct" on the unit.
- **Status:** fixed. CL26, CL28 and CL29 were flashed, and the user called CL29's timing correct (`NOTES.md`, 2026-11-12/13) {kyoti-1117} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {kyoti-1117}
- **Rule:** A70
- **Fact:** [devices/octatrack.md](devices/octatrack.md#kyoti-v18-clyps-and-direct-jump-v73-os-140c-2026-11-1316-kyoti-1117-kyoti-clyps-scope)

### I126. Two lock lanes on one parameter lost one lane's locks (trig-seedr, emulator)
- **Unit:** none (analog-emu), trig-seedr 0.5 for Analog Rytm MKII OS 1.74, found 2026-11-16 by the host fuzzer and the emulator sample
- **Seen:** a recipe with lane 1 at 100 % on the sample slot and lane 2 left on the sample slot too: the emulated Rytm stored lane 2's value (the original locks) and lane 1's new locks were lost, with no error; the host reference showed a lock on every trig.
- **Cause (shown in the emulator):** the Rytm keeps one lock per parameter and step; the second write replaced the first.
- **Fix:** 0.6.0 refuses such a recipe (SETTING OUT OF RANGE, nothing written) and LOCK's PARM skips the other lane's parameter; host test `test_found_lanes`.
- **Status:** fixed before any unit ran it.
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[emu]` {trig-seedr-1117}
- **Rule:** A71
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#trig-seedr-05-07-grid-recording-lock-lanes-redraw-cost-and-first-unit-passes-mkii-os-174-2026-11-16-trig-seedr-1117)

### I128. Idle CPU cost overstated five times: an instruction budget read as one second (trig-seedr, analog-emu)
- **Unit:** none (analog-emu), trig-seedr 0.4-0.5 for Analog Rytm MKII OS 1.74, found 2026-11-16 (status M2.3)
- **Seen:** the screen's idle cost was reported as 7.8 % and 9 % of the CPU and planned around.
- **Cause (found in the emulator's options):** `dtboot --instr 1000M` at the default `--ips 200M` runs 5 emulated seconds; the count was divided by one second.
- **Fix:** measured again per emulated second: 1.9 %, then 0.25 % after redrawing only on change; F10's status file carries a correction.
- **Status:** corrected.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[emu]` {trig-seedr-1117}
- **Rule:** C10
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md#trig-seedr-05-07-grid-recording-lock-lanes-redraw-cost-and-first-unit-passes-mkii-os-174-2026-11-16-trig-seedr-1117)

### I142. A function without a return value passed the emulator by chance (trig-seedr 0.7.0)
- **Unit:** Analog Rytm MKII OS 1.74 in analog-emu, trig-seedr 0.7.0, found 2026-11-17
- **Seen:** no failure seen; a code review for the manual found that `take()` is declared `int` but falls off its end on success, and YOLO tests its result. A successful roll could be treated as failed and the old recipe put back, depending on a leftover register value. Every emulator test passed.
- **Cause:** undefined return value in C (m68k-elf-gcc gives no error by default); the register happened to hold a non-zero value in the emulator runs.
- **Fix:** `return 1;` added; the mod builds with `-Werror=return-type`.
- **Status:** fixed in 0.7.1 (0.7.1 passed on a unit, 2026-11-17).
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[emu]` {trig-seedr-1118}
- **Rule:** A74
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I143. Gearmulator's DSP56300 JIT misexecuted `cmpm` and X/Y half writes (gearmulator-md-mm)
- **Unit:** Machinedrum / Monomachine emulator (gearmulator-md-mm before mdmm-v0.1.0-alpha.15; the same JIT is upstream Gearmulator's), 2026-11-10 to 2026-11-17
- **Seen:** two wrong results inside one JIT block: after `cmpm a,b` or `cmpm b,a` the source accumulator held its magnitude, so later instructions in the block read |S1|; and after a write to x0/x1 (or y0/y1) followed by a read of the whole 48-bit x (or y) in the same block, the halves were never stored back, so the next block read a stale x.
- **Cause:** JIT code generation bugs (the interpreter was right; the `cmpm` fix came from upstream dsp56300).
- **Fix:** dsp56300 submodule moved to the fixed release branch; an interpreter-versus-JIT test for X/Y half writes was added.
- **Status:** fixed in mdmm-v0.1.0-alpha.15.
- **Fix checked:** emulator
- **Severity:** none
- **Evidence:** `[emu]` {gearmulator-1118}
- **Rule:** C4 (re-run emulator checks made on an older pin, e.g. machinedrum-kit pins a gearmulator-md-mm commit, and test DSP code under the interpreter too)
- **Fact:** [devices/machinedrum-monomachine.md](devices/machinedrum-monomachine.md)

### I153. Live-recorded beats went into pattern A01: every emulator test had run on A01 (Drum Mode 0.8/0.8.1)
- **Unit:** Digitone MKI, OS 1.44, Drum Mode 0.8 and 0.8.1 on elekloader, 2026-11-17/18
- **Seen:** the pads, notes, pages and mutes worked, but beats recorded live on a Drum Mode track never played back; in the emulator they did.
- **Cause:** the project holds one set of track edit objects per pattern (128 sets `0x38c` apart); 0.8 always wrote through A01's set, 0.8.1 through A01's or A02's, so on H02 the beats went into A01. Found with three debug builds that printed the playback path's view on the unit's screen, then by hooking the stock trig setter in digiemu on the same pattern.
- **Fix:** 0.8.2 uses the active pattern's own set (checked by its data pointer, all 128 searched otherwise); a test now records on H02.
- **Status:** fixed in 0.8.2 (confirmed on the unit 2026-11-18)
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {drum-mode-1119}
- **Rule:** A79
- **Fact:** [devices/digitone.md](devices/digitone.md)

### I183. A full digikit image hung a Syntakt at the logo: the bootstrap's unpack overran its stream
- **Unit:** Syntakt, OS 1.42, digikit full `device` set (runtime, menu, HEALTH, input, section 7 packer), 2026-11-19
- **Seen:** after the flash the unit restarted and stayed at the Elektron logo on every power cycle. The smaller `device-peer` image (the section 7 packer only) booted. Every emulator boot of the same image had passed.
- **Cause (read from the bootstrap, reproduced by running its own depacker on the emulator core):** the Syntakt bootstrap stages packed MAIN at `0x40200000`, not at the `0x40400000` of the Digitakt II and Digitone II, and unpacks it in place with no bound. The full image's stream had an in-place margin of -42,486 bytes at that stage (stock +96,356), so the output overwrote unread stream bytes and the decoder ran away before MAIN started. The emulator installs MAIN directly and never runs that unpack; the device file had copied the Digitakt II stage value; the margin was checked only for the repacked section 7.
- **Fix:** the stage is per-device data read from section 2; patchkit writes the stream's last tokens as literals until the margin is at least 8 KiB and refuses an image below that in `verify`, `preflight` and `flash`, printing the margin. The repaired full image boots on the unit. Finding 159 (2026-11-23, static) adds that the 8 KiB floor is a safety default, not measured, and that the stored MAIN cannot go below unpacked MAIN - 2,096,128 B + floor whatever the packer does {digikit-1123}.
- **Status:** fixed (confirmed on the unit). How the hung unit was brought back is not stated; digikit's documented path is the startup menu (FUNC at power-on, TRIG 4, stock file over DIN).
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {digikit-1121} {digikit-1123}
- **Rule:** A14
- **Fact:** [devices/syntakt.md](devices/syntakt.md#digikit-on-a-syntakt-unit-section-7-packed-bootstrap-stage-key-ids-card-capacity-write-guard-os-142-2026-111921-digikit-1121)

### I208. OCTA303 v8.1 froze the Octatrack sequencer after one trig (aCiDtRacK)
- **Unit:** Octatrack MKI, OS 1.40C, octabam images with OCTA303 v8.1 (ACIDV87, 87A, 87B), about 2026-11-08 to 10
- **Seen:** the sequencer stopped after one trig; with CUT, RES or ENV high the voice stuttered, worse with dEVILish beside it. The emulator port played it fine.
- **Cause (inferred by the author):** CPU overload. v8.x costs about 50 % more instructions, and its tables need up to 17 KB of data per voice against the 16 KB data cache, which an instruction-counting emulator does not show.
- **Fix:** v8.2 goes back to v7.9's engine with skips that leave every output word the same.
- **Status:** fixed in source; v8.2 not yet on a unit.
- **Fix checked:** source
- **Severity:** crash
- **Evidence:** `[hw]` (symptom) {acidtrack-1125}
- **Rule:** A65 (and check a voice's data working set against the cache)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I215. A dn2mk2 build ported to OS 1.12 crashed at start-up (Digitone II, v0.73-t1)
- **Unit:** Digitone II, stock OS 1.12 with dn2mk2 v0.73-t1 OS112 (a test build; reported by the project, 2026-11-25)
- **Seen:** the unit crashed during the start-up animation with an exception whose program counter was `0x46708000`.
- **Cause:** the project says the animation's code was not in RAM. The build was v0.72 moved from 1.11 to 1.12 by a porter that translated edits, address operands and pointers but copied the mod's own chunks to their 1.11 RAM places. On 1.11 dnfw's bootscreen chunk sits at `0x46708000`; on 1.12 that address lies inside stock's DMA buffers (`0x466c0000-0x46709340`), and upstream dnfw moved its 1.12 bootscreen to `0x467e8000` for that reason. That this overlap is the cause is our reading, not the project's `[?]`.
- **How found:** a tester flashed the build; the full gate on 1.12 (emulator boot from reset included) had passed. The emulator has no DMA traffic into that range.
- **Fix:** build pulled the same day; releases stay on 1.11 until the start-up crash is found. Recovery: FUNC held at power-on, OS UPGRADE, stock 1.12.
- **Status:** open.
- **Fix checked:** open
- **Severity:** no-boot
- **Evidence:** `[hw]` {dn2mk2-1126}
- **Rule:** C7 (re-locate RAM chunks against the new OS's stock users), D11
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md), [RAM-TENANCY.md](RAM-TENANCY.md)

### I237. A conditional SHARC return froze a Digitakt II (Modwerk assembler, Morpha)
- **Unit:** Digitakt II, OS 1.17, a Modwerk development base with the Morpha machine (2026-11-23)
- **Seen:** setting Morpha's WARP to FOLD froze the unit.
- **Cause:** Modwerk's own SHARC assembler encoded `IF cond RTS` in a form the chip handled correctly only when the return was taken.
- **Fix:** the plain form, checked in the emulator; FOLD then passed on the unit with base 948be0c4.
- **Status:** fixed; confirmed on the unit.
- **Fix checked:** unit
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1127}
- **Rule:** A41
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I257. The first USB target test on a Digitone II met a save-before-loading dialog the emulator never showed (digikit)
- **Unit:** Digitone II, OS 1.12, digikit development image with the debug, remote and project-manager modules (the project's owner, 2026-11-28/29)
- **Seen:** the first hardware run of the Workbench target test could not restore the owner's project by itself and waited for a manual load. Loading over a project with unsaved changes opens a stock "Save '<name>' before loading? Y/N" dialog. YES saves, then loads; NO discards the changes, then loads; there is no cancel. The earlier flow answered any unexpected dialog NO, which on this dialog throws away the user's work.
- **Cause:** the emulator rehearsal never made the project dirty, so the dialog never appeared there. The dialog's text is not sent over USB; only its view class is visible.
- **Fix:** the flow now reads the dialog's two text lines by PEEK and answers only a text that matches the step; any other dialog stops the flow with no key pressed. It saves the current project to its own slot before CREATE NEW and re-saves the test project before the original is loaded again. On 2026-11-29 the full test (Ascend, 10 checks) ran on the unit and restored the owner's project automatically.
- **Status:** fixed. The full USB target test passed on the unit, all 10 ASCEND checks, and loaded the owner's project back by itself (`HANDOVER-2026-11-28-dsp-target-fixtures.md`) {digikit-1129} (checked 2026-12-14).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {digikit-1129}
- **Rule:** A114
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I270. Unrolled audio code ran fewer instructions and more ticks (rytm-mods-src, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.73, rytm-mods-src 0013 bus shaper, timing build (2026-11-28)
- **Seen:** a version of the shaper unrolled to about 980 fewer instructions a block took 6,117 ticks on the unit against 5,778 for the compact one.
- **Cause:** the code is bound by instruction fetch: stock's audio work leaves little of a mod's code in the cache, so more code bytes cost more than the instructions saved. An instruction count, as an emulator gives it, points the wrong way.
- **Fix:** keep the code compact; test a feature flag before calling its code, so the code is not fetched while the feature is off.
- **Status:** known limit.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {rytm-mods-src-1130}
- **Rule:** A119
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I271. rytm-emu's MAIN output changed with the interrupt's run time (rytm-mods-src, Analog Rytm MKII)
- **Unit:** none; rytm-emu with Analog Rytm MKII OS 1.73 (2026-11-28/29)
- **Seen:** with no arithmetic changed, a delay loop alone moved MAIN's samples, and code of a different length moved them by up to 2,000 16-bit steps in places.
- **Cause:** not found. Ruled out by the project: the output index does not change during the interrupt, stock's writer runs before the mod's in the same interrupt, the accumulators are saved losslessly, and nothing preempts the mod's pass.
- **Fix:** none; a speed-only change is checked against the old code padded with nops to the same length, and two code paths are not compared sample for sample.
- **Status:** open.
- **Fix checked:** open
- **Severity:** none
- **Evidence:** `[emu]` {rytm-mods-src-1130}
- **Rule:** A119
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I272. A flag in .bss was zero in the port and not on the unit: BRAIN halted at every power-on (octabam, Octatrack)
- **Unit:** Octatrack, OS 1.40C, an octabam image with BRAIN (date not given; documented 2026-11-30)
- **Seen:** `EXCEPTION VEC:04 ADDR:400D7790` at every power-on with nothing pressed, over one project; no log line, no project file changed. An image from the same tree without BRAIN booted and loaded on the same unit and card.
- **Cause:** BRAIN's first-snapshot flag was in `.bss`. The platform leaves a loaded unit's `.bss` as the boot left it, so on the unit the flag started nonzero, the snapshot was skipped and the restore wrote through uninitialised pointers and an uninitialised length, past MODE DEFAULTS' table (`0x400d765e`) into other caves. The port and the DSP host boot zeroed RAM, so neither showed it.
- **Fix:** the flag, the length and the counters moved to `.data`; image B0 boots and loads that project on the same unit and card. octabam's C-unit builder now refuses `.bss` and common symbols, and BRAIN's check verifies the sections.
- **Status:** fixed (B0 on the unit).
- **Fix checked:** unit
- **Severity:** no-boot
- **Evidence:** `[hw]` {octabam-1201}
- **Rule:** A123
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I289. GCC 15's late-combine pass built an off-by-one copy, and stock's Data router spun after boot (elekloader drive-loader-ar2 0.15, Analog Rytm MKII)
- **Unit:** Analog Rytm MKII, OS 1.74, elekloader drive-loader-ar2 0.15 built with GCC 15.2 (the source does not say whether a unit or the emulator showed it)
- **Seen:** Stock's Data router spun on the next +Drive listing after boot.
- **Cause:** Read in the compiler output: the late-combine pass folded an address computed from a register into a move that also post-increments that register (`move.b (%fp)+,(0,%fp,%d0.l)`, GCC PR 123853). The CPU takes the destination after the increment, so every route entry was copied one byte past its slot. This also answers H29's question about this exact form.
- **Fix:** elekloader v0.12.1 rebuilds every released core with `-fno-late-combine-instructions` (the SDK probes the flag); release notes must now name the gcc and binutils used.
- **Status:** fixed
- **Fix checked:** not-stated
- **Severity:** function
- **Evidence:** `[?]` {elekloader-1204}
- **Rule:** A42

### I305. A host tool's Part RELOAD keys landed on another module's menu (Modwerk device tool, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a twin of base 0.8.5 with Bounce installed, owner's unit, 2026-12-03
- **Seen:** the soak's put-back (FUNC+PART, UP x3, DOWN, YES) opened Bounce's RESET TRACK question; NO cancelled it and nothing was reset.
- **Cause:** with Bounce installed the base opens a two-column Part menu that remembers its cursor, which stood on BOUNCE > UNDO; the key sequence assumed stock's one-column menu. Found from the readout and screenshots.
- **Fix:** the tool first presses LEFT, UP x3, RIGHT; since 2026-12-04 it reads the popup cursor (`0x460e5e40`) and presses YES only on RELOAD or SAVE, otherwise NO, and a test checks after a save that no other Part's saved copy changed.
- **Status:** fixed
- **Fix checked:** unit
- **Severity:** function
- **Note:** the unit run covers the first fix; the cursor read is not stated as run.
- **Evidence:** `[hw]` {modwerk-1205}
- **Rule:** A114

### I306. Stock's PART menu was open with SAVE ALL highlighted, and no script had opened it (Modwerk Bounce test session, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, a twin of base 0.8.5 with Bounce 0.4.0, owner's unit, 2026-12-03
- **Seen:** twice in scripted sessions the PART menu (RENAME, RELOAD, SAVE, SAVE ALL) was open with SAVE ALL highlighted, although no script had sent PART or FUNC+PART. It was closed with NO; the saved Part was unchanged.
- **Cause:** unknown; a key pressed at the unit was not ruled out.
- **Fix:** none
- **Status:** open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1205}
- **Rule:** A114

### I362. Half an instruction was left behind the last jump of a patch (private build, Digitakt II, found in review)
- **Unit:** none; a private Digitakt II build (OS 1.17), found in review on 2026-12-26 and never seen on a unit
- **Seen:** nothing on a unit.
- **Cause (read from the code):** a patch over stock code ended inside an old instruction. The processor fetches past the jump, so it can read the torn half.
- **Fix:** overwrite up to the next instruction border. The build's checker now looks for it.
- **Status:** fixed
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[doc]` (static, review) {own-findings-1227} (not independently checked)
- **Rule:** D2

### I374. The compiler removed a safety check from a storage write guard (Voyce, Digitone II, found in the emulator)
- **Unit:** none; Digitone II OS 1.11 build in digikit's emulator, 2026-12-20
- **Seen:** the guard of the only routine that writes the +Drive accepted a write of 513 bytes, though the source refuses sizes that are not whole sectors.
- **Cause (shown in the emulator and the compiled code):** GCC saw that every caller in the same file passes whole sectors and left the test out of the compiled routine.
- **Fix:** `__attribute__((noipa))` on the guard and the write routine; a test calls the routine directly with 13 bad ranges, all refused.
- **Status:** fixed before anything was installed
- **Fix checked:** emulator
- **Severity:** none
- **Evidence:** `[emu]` {voyce-1228}
- **Rule:** A19
- **Fact:** [common/toolchain-and-emulators.md](common/toolchain-and-emulators.md)

### I385. Values were lost although the test was green (private build, Digitakt II, found in the emulator)
- **Unit:** none; a private Digitakt II build (OS 1.17), 2026-12-28
- **Seen:** when the computer did not read for a moment, values the mod sent over USB MIDI were gone.
- **Cause:** the sender looked for free places in 8 descriptors that belong to the clock; stock's MIDI sender uses 32 others. The test filled the same wrong 8, so it proved the mistake and not the firmware.
- **Fix:** not stated in the report. A sender must look at the 32 descriptors stock uses, keep its values and send them again.
- **Status:** found in the emulator; never reported from a unit
- **Fix checked:** not-stated
- **Severity:** none
- **Evidence:** `[emu]` {own-findings-1230} (not independently checked)
- **Rule:** C8
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I386. Orders were carried out twice, because a stock routine redrew before it returned (private build, Digitakt II, found in the emulator)
- **Unit:** none; a private Digitakt II build (OS 1.17), 2026-12-28
- **Seen:** a list of orders ran a second time.
- **Cause:** one order called the stock routine that leaves the song (`0x4004b2da`). It redraws before it returns, the redraw called the mod's code again, and the whole list started once more.
- **Fix:** a lock against a second entry.
- **Status:** fixed in code; never reported from a unit
- **Fix checked:** not-stated
- **Severity:** none
- **Evidence:** `[emu]` {own-findings-1230} (not independently checked)
- **Rule:** A117
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I387. Recorded controller data was wiped and jittered at every SCALE but 1x (private build, Digitakt II, found in the emulator)
- **Unit:** none; a private Digitakt II build (OS 1.17), 2026-12-26
- **Seen:** recording wiped what it had just written, and playback flipped between two values (347 turns in 16 steps at 1/8x).
- **Cause:** the code took a step as 6 ticks. At 3/4x and slower the position jumped back and forth inside the step, which looked like a new round of the pattern.
- **Fix:** ticks a step come from stock's table (3, 4, 6, 8, 12, 24, 48) at every place that counts ticks.
- **Status:** fixed in code; never reported from a unit
- **Fix checked:** not-stated
- **Severity:** none
- **Evidence:** `[emu]` {own-findings-1230} (not independently checked)
- **Rule:** A79
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I388. Linking sounds overwrote the kit of every pattern visited (private build, Digitakt II, found in review and in the emulator)
- **Unit:** none; a private Digitakt II build (OS 1.17), 2026-12-26
- **Seen:** tracks lost their sounds in every pattern that was opened. With LIVE RECORDING on, one such copy became up to about 400 parameter locks.
- **Cause:** every pattern has a kit of its own, and the link copied one track's sound to the others after each load. The setter's fifth argument records, so the copy went into the recording too.
- **Fix:** nothing is written into another pattern's kit before the user says yes, and the copy goes past the recorder.
- **Status:** fixed in code; never reported from a unit
- **Fix checked:** not-stated
- **Severity:** none
- **Evidence:** `[doc]` (static) / `[emu]` {own-findings-1230} (not independently checked)
- **Rule:** A162
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I389. A failed read would have emptied a settings file (private build, Digitakt II, found in review)
- **Unit:** none; a private Digitakt II build (OS 1.17), found in review on 2026-12-28
- **Seen:** nothing on a unit.
- **Cause:** the guard "the read failed, so do not write" could never act, because stock reports success after a failed card read (SB68).
- **Fix:** not stated in the report; the lesson is a checksum on the data.
- **Status:** found in review; never reported from a unit
- **Fix checked:** not-stated
- **Severity:** none
- **Evidence:** `[doc]` (static) {own-findings-1230} (not independently checked)
- **Rule:** A161
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md)

### I390. A data block of odd length moved a routine to an odd address (private build, Digitakt II, found by a checker)
- **Unit:** none; a private Digitakt II build (OS 1.17), 2026-12-29
- **Seen:** nothing on a unit; the emulator ran the code.
- **Cause:** a data block of odd length stood in front of a routine. The same fault froze a Digitakt II at boot in I61.
- **Fix:** a checker over the finished image found it before anything was flashed; align the code after every data block.
- **Status:** found before anything was flashed
- **Fix checked:** source
- **Severity:** none
- **Evidence:** `[doc]` (static) {own-findings-1230} (not independently checked)
- **Rule:** A42

### I406. Diagnostic words in the reply record buzz on the Overbridge effect returns (digikit, Digitakt II and Digitone II, found in the emulator)
- **Unit:** none yet; digikit images for Digitakt II OS 1.17 and Digitone II OS 1.12 built from 2026-10-18 on, before the fix of 2027-01-01
- **Seen:** with no note playing, the Overbridge returns reverb right and chorus left and right carry a buzz at 1.5 kHz, peaks up to 0 dBFS, where stock is silent. In USB AUDIO/MIDI mode these bytes are not sent (static reading).
- **Cause:** `core/dsp-link` wrote diagnostic words into bytes `+0x44` to `+0x4b` of the slot rows 1 to 16 in every block: 32 words between 45 and 361 of the reply, which are audio (rule A26). A comment in its source took these bytes for unread. It is the same mistake as in [I394](#i394-a-constant-tone-at-15-khz-in-the-usb-sound-private-test-build-digitakt-ii), where words 672 to 676 were written: words 674 and 675 there are the same two places of a row, in row 31.
- **Second fault, same source:** on the Digitakt II the image also wrote reply word 2 in every block (since 2026-12-16), which is stock's preview position, so the cursor stood still in the sampler's trim screen.
- **Fix:** only two bytes, `+0x1a` and `+0x1b`, are still written in every block; all other values go out only while asked for, in the lowest byte of samples (at most -90 dBFS). The fix is in the flashed core: a unit with an older digikit image needs a new flash.
- **Update 2027-01-02:** DigiDuo, built on digikit, had DSP diagnostics in the Overbridge audio too and moved them out in 0.1.4 (emulator). {digiduo-s0102}
- **Status:** fixed in code; the buzz was never reported from a unit
- **Fix checked:** emulator
- **Severity:** none
- **Evidence:** `[emu]` {digikit-f257} {digiduo-s0102}
- **Rule:** A26
- **Fact:** [devices/digitakt-2-sharc-measured.md](devices/digitakt-2-sharc-measured.md)

## R. Recovery and transfer links

### I43. Recovery stalled at ~80 %: the MIDI link, not the image
- **Unit:** Digitone II (dn2_firmware_explore), 2026-09-11
- **Seen:** Transfer showed 100 % sent; the unit's bar froze near 80 % (30/70/80 % on different tries).
- **Cause (shown by sending stock 1.10E over the same route):** a USB MIDI interface went idle mid-transfer and dropped packets.
- **Fix:** a MIDI interface that stays awake for the ~12-15 min transfer.
- **Status:** settled.
- **Fix checked:** none
- **Severity:** function
- **Evidence:** `[hw]` {dn2-firmware-explore} {dn2-flashing}
- **Rule:** A11, A20
- **Fact:** [common/recovery.md](common/recovery.md)

### I44. Recovery used on a Digitakt II after a crashing build; a cheap cable delivered nothing
- **Unit:** Digitakt II, OS 1.16 (dt2-machine-lab), 2026-10-06
- **Seen:** startup menu over DIN restored 1.16; a generic USB-MIDI cable (VID 1a86, PID 752d) showed no reception, a known-good interface worked.
- **Cause:** the cable.
- **Fix:** rehearse recovery with your exact cable and the stock file.
- **Status:** recovered.
- **Fix checked:** none
- **Severity:** no-boot
- **Evidence:** `[hw]` {dt2-lab-coldfire-fix}
- **Rule:** A11, A36
- **Fact:** [common/recovery.md](common/recovery.md)

### I45. Recovery used on a Digitone MK1 after a logo hang
- **Unit:** Digitone mk1, OS 1.44 (digitone-arp-mod), 2026-10-08
- **Seen:** a build hung on the logo; stock 1.44 restored over the startup menu and DIN.
- **Cause:** the build.
- **Fix:** startup menu; not EMPTY RESET or FACTORY RESET.
- **Update 2027-01-02:** likely cause: five `MOVE.L #imm,abs.L` stores in the early copier and ready flag. ColdFire excludes this form and the emulator takes it (rule A42). Not proven, no fault address was captured. {digitone-arp-mod-s0102}
- **Status:** recovered.
- **Fix checked:** none
- **Severity:** no-boot
- **Evidence:** `[hw]` {dn1-arpmod-e04} {digitone-arp-mod-s0102}
- **Rule:** A2, A36
- **Fact:** [common/recovery.md](common/recovery.md)

### I46. Syntakt startup-menu recovery tested over DIN
- **Unit:** Syntakt, OS 1.42 (Modwerk boot probe), 2026-11-04
- **Seen:** FUNC at power-on, TRIG 4, stock 1.42 from Transfer's legacy SysEx page through a generic USB-to-MIDI cable: the unit booted 1.42. A working unit; a unit that does not boot is untested.
- **Cause:** test.
- **Fix:** —
- **Status:** tested.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {modwerk-st-probe}
- **Rule:** A11, A36
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I47. Stock storage resets did not create the sample filesystem
- **Unit:** Digitone II, OS 1.11 (armio)
- **Seen:** per the author, FORMAT +DRIVE, EMPTY RESET and FACTORY RESET do not create the sample filesystem and can erase projects.
- **Cause:** stock has no such filesystem on the DN2.
- **Fix:** the mod's own FORMAT SAMPLES (R013).
- **Status:** see I12.
- **Fix checked:** none
- **Severity:** data-loss
- **Evidence:** `[doc]` {armio-samples}
- **Rule:** A3, A49
- **Fact:** [devices/digitone-2.md](devices/digitone-2.md)

### I54. Safe mode by REC at power-on, tested on a Digitakt II
- **Unit:** Digitakt II, OS 1.17 (digikit, branch image with loadable boot screens), 2026-11-08
- **Seen:** REC held from power-on gave digikit's safe mode (no modules loaded; the DIGIKIT menu showed "safe mode key held"). Without REC, the selected boot screen played about 1.8 s after the stock intro started, and the module setting survived power cycles.
- **Cause:** test. In the emulator, digikit's earlier queue scan missed the key (`safe:0`); reading the stock key state fixed it. On the unit, a key held at power-on does produce a report.
- **Fix:** —
- **Status:** tested on one DT2. Other panel firmware versions and the Digitone II are not measured. A fault during the intro still reaches stock's halting handler; the 30 s boot counter, not REC, catches that (emulator only).
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {digikit-f117}
- **Rule:** A29
- **Fact:** [devices/digitakt-2.md](devices/digitakt-2.md#the-stock-intro-and-boot-screens-digikit-finding-117-dt2-117-and-dn2-111112-digikit-f117)

### I76. A loader base update over USB said Done but did not stick
- **Unit:** Octatrack MKII, OS 1.40C (Modwerk beta base, the author's unit), 2026-11-09
- **Seen:** the web page's "Update over USB" reported Done, but the new base stalled at +0 s on its first start, and the next boot ran the old base. A second update held. In the same trials the loader's diagnostic log once showed a "hot" record (CPU 98.9 %) with the transport stopped, not explained.
- **Cause:** unknown.
- **Fix:** update again and check the base version after the reboot.
- **Status:** open.
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-syntiz}
- **Rule:** A23
- **Fact:** [devices/octatrack.md](devices/octatrack.md#modwerk-and-octabam-findings-2026-11-12)

### I100. A Windows PC could not open the Octatrack's vendor interface
- **Unit:** Octatrack MKII with the Modwerk base and a Windows 11 PC, 2026-11-12/13, after member reports
- **Seen:** with `DeviceInterfaceGUIDs` missing from the interface's registry key the USB bridge could not open the unit; a replug did not help.
- **Cause (found on the PC):** Windows writes that value only at an interface's first setup; why it was missing on members' PCs is unknown.
- **Fix:** the base reports `bcdDevice` 0x0101, which made Windows write the value again.
- **Status:** fixed by hand on one PC; not confirmed on an affected member's PC.
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-win-usb}
- **Rule:** A63
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I102. A repacked stock image ran on an Analog Rytm MKI, and stock came back over USB and DIN
- **Unit:** Analog Rytm MKI, OS 1.74 (elekloader's new ELE2 writer), reported 2026-11-13
- **Seen:** stock 1.74 rebuilt by the writer (version field EL01) was flashed with Transfer, booted and played; the stock file then restored the unit over USB and, from the startup menu, over DIN.
- **Cause (planned test):** a null repack before any mod, the first check of a new file writer.
- **Fix:** none needed.
- **Status:** passed.
- **Fix checked:** none
- **Severity:** none
- **Evidence:** `[hw]` {elekloader-ar1}
- **Rule:** A2, A6
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I148. OS UPGRADE from the card installed an older base .bin (Modwerk)
- **Unit:** Octatrack (MKI/MKII not stated), OS 1.40C, Modwerk base install from the CF card, reported up to 2026-11-17
- **Seen:** with an older Modwerk base `.bin` still on the card, OS UPGRADE installed that one; the unit came back on the base it ran before and the guide waited with no hint.
- **Cause:** stock's choice between several `.bin` files at the card's top level; the rule is unknown.
- **Fix:** the guide says to remove every other `.bin` and to rerun if the old base comes back.
- **Status:** workaround documented; stock behaviour open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (user reports) {modwerk-1118}
- **Rule:** A6
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I149. A trial rollback timed out halfway and left the unit in recovery (Modwerk)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base, 24-module timed trial, about 2026-11-17
- **Seen:** the rollback stopped at the tool's 3 s limit with 16 of 24 modules undone; the unit waited in recovery until `device recover`.
- **Cause:** the base undoes a set one module at a time; 24 modules need more than 3 s.
- **Fix:** the tool waits up to 20 s.
- **Status:** fixed (tooling)
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1118}
- **Rule:** A54
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I152. A Transfer install stalled at "Waiting for SysEx" on a Rytm MKII
- **Unit:** Analog Rytm MKII, OS 1.74 (running MIDI Engine ME17), installing MER1 with Transfer DROP, 2026-11-17
- **Seen:** the first DROP stalled at the startup screen's "Waiting for SysEx"; after a power cycle ME17 still booted; a second DROP installed MER1.
- **Cause:** unknown.
- **Fix:** power cycle and send again.
- **Status:** open (once)
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-rytm-1118}
- **Rule:** A23
- **Fact:** [devices/analog-rytm.md](devices/analog-rytm.md)

### I156. The first USB OS send to a Model:Samples stalls at 0-1 % (Modded-Cycles protocol flashers)
- **Unit:** Model:Samples, OS update over USB with model27's flasher and other flashers of the same protocol, a tester's report, 2026-11-18
- **Seen:** the first send stalls at 0-1 % with every such flasher; the second send always works.
- **Cause:** unknown; the guess is that the first reply after the MIDI ports are reopened is lost (macOS/Chrome), or that the unit answers slowly on its first start.
- **Fix:** model27 0.73 waits 2 s, reopens the ports, identifies the unit again and resends the whole file once (nothing is written before the user confirms on the unit).
- **Status:** open; the retry passed a simulated-machine test only
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` symptom, `[doc]` fix {model27-1119}
- **Rule:** A11
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I184. A memory canary held with all 64 sample slots loaded, then trig-seedr passed its first checks (Syntakt)
- **Unit:** Syntakt, OS 1.42, trig-seedr 0.7.1-labelled build (same code as 0.8.0) on a minimal elekloader hook-bus core, one unit, 2026-11-19
- **Seen:** in order: the STARTUP menu (FUNC at power-on) with TRIG 4 = OS UPGRADE was checked on stock; the stock file round-tripped by elektron-firmware-tool (`-r`, byte-identical) flashed and booted as stock; a canary build kept a pattern over `0x478b0000-0x47bf0000` intact (OK and a growing pass count) through a session with all 64 sample slots loaded, project load and save and a power cycle; then trig-seedr passed its 15 first checks, including an applied and a pending take kept across a power off.
- **Cause (planned test):** the project's staged first-flash plan: way back first, a null repack, a memory canary, then the mod.
- **Fix:** none needed.
- **Status:** passed on one unit; other units not yet.
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[hw]` {trig-seedr-1121}
- **Rule:** A11, A43
- **Fact:** [devices/syntakt.md](devices/syntakt.md)

### I192. A small USB staging transfer went unconfirmed, and a USB Audio trial rolled back at the reconnect (Modwerk, Windows)
- **Unit:** Octatrack (model not stated), OS 1.40C, Modwerk bases 0.7.12 and 0.7.13, a tester's unit on a Windows host with the Modwerk site open in a browser, reported 2026-11-22
- **Seen:** (1) a USB staging transfer went unconfirmed on both bases; on 0.7.13 the offer held only two removal headers, small enough for one chunk. All three failed attempts recorded one more primed USB receive than completed receives, and zero bus resets. (2) Other attempts with the same removals reached the trial, disconnected during the USB Audio configuration change and came back with the previous active set. Removing MIDI Scenes alone was then kept.
- **Cause:** (1) open; the released diagnostics do not say which command failed. (2) not proven on the unit: in Modwerk's host link test the first claim of the returning interface fails, and the installer then entered its ordinary busy state, ended the page's wait and released its lock on the open trial.
- **Fix:** (2) the installer retries the claim under the trial's existing lock and deadline (host tests cover Keep once the interface is free and expiry while it stays busy); diagnostic summaries now name USB Audio, and an opted-in report shows a failed claim during the trial. (1) none yet; the next record needs the upload command and the remaining receive length.
- **Status:** open (1); fix not yet tried on a physical Windows reconnect (2)
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` (tester's records) / `[emu]` (host link test) {modwerk-1123}
- **Rule:** A88
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I214. Modwerk's development tools left an Octatrack MKI needing recovery
- **Unit:** Octatrack MKI, OS 1.40C, Modwerk development bases 0.7.10-0.7.13, 2026-11-18 to 24
- **Seen:** a RAM boot of a development base over USB broke off with "chunk was not confirmed" (Errno 5, `--chunk 4096`) and the unit dropped off USB until replugged (2026-11-18 and 23); the price tool's trial of Ungemach did not roll back in three of three runs and needed `recover`; the PROJECT menu froze once with Songbook kept (no crash or stall record; not repeated).
- **Cause:** not established.
- **Fix:** none yet.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1125}
- **Rule:** A9 (transfer limits), A54 (give the loader a way out of its own recovery state)
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I219. RAM boots used up an unconfirmed base update's starts, and the Octatrack went back to its old base (Modwerk)
- **Unit:** Octatrack, OS 1.40C, Modwerk two-slot base (the owner's unit, 2026-11-20)
- **Seen:** a base update that was flashed but not yet confirmed was lost: the unit started its previous base again.
- **Cause:** the boot stub gives an unconfirmed slot two starts, clearing a tries bit at each; a RAM boot's soft reset is a start too, so RAM boots done after the flash spent both starts before the update confirmed itself.
- **How found:** the unit came back on the old base; read from the boot stub's design.
- **Fix:** `npm run device -- boot` now refuses while the newest slot is unconfirmed (waits when that update is the base running; `--spend-tries` overrides).
- **Status:** fixed in the tooling (2026-11-25).
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1126}
- **Rule:** A96
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I221. A refused RAM boot left "Upgrade OS now?" on a Model:Cycles, and YES flashed the image (Modwerk)
- **Unit:** Model:Cycles, OS 1.13, Modwerk development base with its USB MIDI link (a submitter's unit, 2026-11-24)
- **Seen:** with the link disarmed, `mc_link.py ramboot` uploaded the image with stock's OS upgrade first and the link then refused the boot (`not armed`); the unit kept the upload and asked "Upgrade OS now?". YES there flashed stock 1.13.
- **Cause:** the tool checked the arm only after the upload; stock's upgrade prompt stays once an image has arrived.
- **How found:** on the unit.
- **Fix:** `mc_link.py ramboot` reads the arm first and uploads nothing while the link is disarmed; if the unit asks anyway, answer NO (the running OS stays, no restart).
- **Status:** fixed in the tool (2026-11-24); checked on the unit (no question left).
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1126}
- **Rule:** A96
- **Fact:** [devices/model-cycles-samples.md](devices/model-cycles-samples.md)

### I231. REMIX SWITCH self-boots came back without USB, or stopped on SYNCING PROJECT or the boot screen (octabam, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, octabam main images, the author's unit (2026-11-26/27)
- **Seen:** a host told an idle unit (REMOTE command 3) to boot the running image's own `.RMX`; some boots did not come back on USB within 150 s, in three ways: (1) the new image ran with a normal screen and live keys but no USB device, and only a power cycle helped; (2) stock's SYNCING PROJECT dialog stayed up with dead keys; (3) the boot screen stayed up. Without a fix, 6 stops in 22 switches.
- **Cause:** for kind 1, inferred: the soft reset leaves the USB controller configured, and USBCMD.RS, which only stock's session-valid handler sets, stays 0 in the new image; good boots read BSVIS at the first frame and RS 1 right after. Kinds 2 and 3 unknown; in kind 2 the loader waits without a limit on a stock task's event word.
- **Fix:** before the soft reset REMIX SWITCH clears RS and sets RST (bounded wait): 3 stops in 170 afterwards (2 without USB, 1 boot screen). A longer delay after the panel command, clearing RS alone, or a 2 s bound on the event wait did not change the rate.
- **Status:** improved; open.
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {octabam-1127}
- **Rule:** A40, A101
- **Fact:** [devices/octatrack.md](devices/octatrack.md)
- **Update 2026-11-28:** the stops are two failures, neither a boot stall: a SYNCING PROJECT hang with dead keys, and a unit that keeps running without USB. Variant images (a 16x longer panel wait, RS cleared before a 10x longer delay, a 2 s sync limit) still stopped. On R1, 12 of 12 round-robin switches came back. A fix sends the panel's reset message before the reset on an MKI too (not tested on an MKI). `[hw]` {octabam-1128}

### I242. A host port reset met the base's own reconnect, and USB stayed dead until a power cycle (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk 0.8.2/0.8.3 twins, a Mac with a USB 2.0 hub (the owner, 2026-11-26/27)
- **Seen:** after an install, PLAY or rollback the unit stayed off USB; a replug and the attach watchdog did not help. Seen 3 times, about once in 5-32 cycles; about 1 in 30 cycles in the known-issue count.
- **Cause:** when the hub resets the port about 0.3 s after the unit leaves the bus, the controller stays in port reset or attached with its old address. Measured from the log records.
- **Fix:** base 0.8.3 stays off the bus for 10 s before a forced reconnect: 69 reconnects with no drop. A second way in is still open and shipped as a known issue.
- **Status:** partly fixed
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A106
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I243. The attach watchdog never re-offered a unit that had an address but no configuration (Modwerk, Octatrack)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk base 0.8.2 (the owner, 2026-11-26)
- **Seen:** four times the unit ran for about 26 minutes off USB; macOS had dropped it from its device tree.
- **Cause:** the watchdog took an assigned USB address as proof of enumeration; a host can address a device and then give up on it.
- **Fix:** base 0.8.3 keys the watchdog on SET_CONFIGURATION. That it heals on a unit is not shown yet.
- **Status:** fixed in source; healing not yet seen on a unit
- **Fix checked:** source
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1128}
- **Rule:** A106
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I254. A RAM boot right after a finished recovery failed (Modwerk, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, Modwerk 0.8.3 twins (the owner, 2026-11-26/27)
- **Seen:** a RAM boot started right after a recovery that had finished reported boot failed and needed a power cycle; a twin with a controller reset never came up. RAM boots fail to come up on USB about one time in six anyway.
- **Cause:** not known.
- **Fix:** power-cycle after a recovery before the next RAM boot.
- **Status:** open
- **Fix checked:** open
- **Severity:** crash
- **Evidence:** `[hw]` {modwerk-1128}
- **Update 2026-11-30:** with RS cleared alone about 5 of 16 RAM boots came back with no USB (2026-11-22); with a controller reset added, 2 of 2 twin boots came back; one release-to-twin boot did not and needed a power cycle. {modwerk-1130}
- **Rule:** A96
- **Fact:** [devices/octatrack.md](devices/octatrack.md)

### I314. A trial's rollback was refused as unsafe, and the unit needed a power cycle (Modwerk Glitchbox build, Octatrack MKII)
- **Unit:** Octatrack MKII, OS 1.40C, the author's flashed base, the author's unit, about 2026-12-01
- **Seen:** of four 120 s RAM trials of one build, the rollback of the second was refused by the unit ("unsafe"). After a power cycle the later trials rolled back cleanly.
- **Cause:** not stated. A stale recorder state gave the same refusal before (I233); no link is shown.
- **Fix:** none
- **Status:** open
- **Fix checked:** open
- **Severity:** function
- **Evidence:** `[hw]` {modwerk-1206}
- **Rule:** A54

### I375. A USB MIDI interface lost every message sent just after a clock byte (test setup of Digi Expression, Digitakt mk1)
- **Unit:** no unit needed: a 4-in, 4-out USB MIDI interface with its output cabled to its own input, 2026-11
- **Seen:** live input over DIN lost messages while a clock ran, which looked like a fault of the mod.
- **Cause (measured without the Digitakt):** the interface drops any message that follows a clock byte within about 0.3 ms on its DIN output: 300 of 300. A loose cable also set bits in the bytes.
- **Fix:** test the interface alone with a loop cable first; the test program now waits 0.4 ms after each clock byte.
- **Status:** worked around
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[hw]` {digi-expression-1228}
- **Rule:** A36, C12
- **Fact:** [common/sysex-and-midi.md](common/sysex-and-midi.md)

### I376. Closing a MIDI input port hung the computer's program while the Syntakt sent a lot (trigwire, Syntakt)
- **Unit:** Syntakt, OS 1.42, Overbridge mode, macOS, python-rtmidi 1.5.8, 2026-12-07
- **Seen:** applying a kit while a pattern played hung in 2 of 4 tries.
- **Cause (as the author states it):** closing the input port blocked in python-rtmidi while much data came in.
- **Fix:** commands that only send no longer open the input.
- **Status:** fixed; 6 of 6 tries passed
- **Fix checked:** unit
- **Severity:** none
- **Evidence:** `[hw]` {trigwire-1228}
- **Rule:** C12
- **Fact:** [common/sysex-and-midi.md](common/sysex-and-midi.md)
### I377. Windows' MIDI service got stuck and healthy units looked dead (Analog Four MKII, Analog Rytm MKII)
- **Unit:** Analog Four MKII, OS 1.56, and Analog Rytm MKII, OS 1.74, on one Windows PC, at least seven times from 2026-11-05 to 2026-12-23. In most cases a unit was connected through a Raspberry Pi running Sidecar
- **Seen:** a unit's MIDI port disappeared, or a program hung while opening or closing a port, while the unit itself was fine. Other units on the same PC were affected too.
- **Cause:** the Windows MIDI Service (`midisrv`) was stuck. Why is not known; several cases followed a unit leaving USB to restart, others came in the middle of an upload.
- **Fix:** restarting the service as administrator (`Restart-Service midisrv`) worked three times; it closes every open MIDI port. The other times the old service process would not end and the restart failed. It came free when the process was stopped by force (worked once, failed once) or when the Pi's USB devices left the PC (twice). Once the Rytm also needed a power cycle before Windows listed it again.
- **Status:** worked around
- **Fix checked:** unit
- **Severity:** function
- **Evidence:** `[hw]` {iced-cream-faults-1228} (not independently checked)
- **Rule:** C12
- **Fact:** [common/sysex-and-midi.md](common/sysex-and-midi.md)
