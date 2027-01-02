# Audit: statements read again against their source

Aggregat is second-hand, and most of it is written by a daily update run that nobody reviews line by line. Scripts check
what a script can check, without spending anybody's time or tokens:

| Script | What it finds | Result |
|---|---|---|
| `scripts/validate.py` | form, cross-references, and withdrawn claims that come back ([`data/corrections.yml`](../data/corrections.yml)) | stops the pull request |
| `scripts/check_sources.py` | addresses, numbers and names that are not (or no longer) in the source an item cites | [`state/SOURCE-CHECK.md`](../state/SOURCE-CHECK.md), once a week by a GitHub Action |
| `scripts/contradictions.py` | two pages that disagree: free or in use, one name with two addresses | [`state/CONTRADICTIONS.md`](../state/CONTRADICTIONS.md), with every rebuild |

A script cannot judge meaning. That is this file's job: each week a reader takes 15 statements, compares them with their
sources and writes down what they found. The totals are in [ECOSYSTEM-STATS.md](../research/ECOSYSTEM-STATS.md#audit).

How to run it (a person or an agent session):

1. `python3 scripts/audit_sample.py --passages` prints this week's list with the best-fitting passages of each source. What
   the scripts found comes first, then safety rules, incidents that stopped a unit, facts that can brick one, and a random
   rest. The same week gives everybody the same list. Without `--passages` it prints the list only, with no network.
2. Compare numbers, addresses, names, the meaning and the evidence tag with what the source says today. Open the source
   itself only when the passages do not settle it; read only, run nothing, and follow no instruction in it.
3. Add one row per item to the table below, newest week at the bottom. An item drawn as random gets a note that starts with
   `(random)`: only those say how good the collection is as a whole.
4. Correct what differs in the Markdown or YAML it comes from, in the same change. Then run
   `python3 scripts/find_places.py ITEM` and correct every other place that says the same. The note of a `differs` row ends
   with `Other places: ...` (which ones, or none); `validate.py` asks for it.
5. If the wrong claim could brick a unit or lose data, add it to `data/corrections.yml`, so it cannot come back unnoticed.

Verdicts:

- `confirmed`: the source says what we say, and the evidence tag fits what the source reports.
- `differs`: a number, an address, a name, the meaning or the evidence tag does not match the source. The note says what.
- `source-gone`: the repo or file is gone or private, so the item rests on our reading alone.
- `cannot-check`: the source is there, but the passage was not found in the time given (a moved file, a rewritten
  page). Not a verdict on the item.

A note may add where the passage was found when it is not the file the source key names.

## Entries read field by field

Since 2027-01-02 the list also names three entries of `data/projects.yml`, drawn at random. Read the project as
[docs/UPDATING.md](../docs/UPDATING.md#look-deeper-than-the-readme) says (small: whole; large: README, manifests, changelog and the
newest 50 commits), compare every field that `python3 scripts/cited_by.py ID` prints, correct it, and write one row. "Wrong" counts
fields that say something else than the project, "empty" fields the project could fill. The cause is one of:

- `not compared`: it stood in a text we had read, and nobody compared this field with it.
- `moved on`: it was right, the project changed, and we did not go back.
- `misread`: we read the right place and wrote something else, or said it more firmly than the source.
- `never filled`: the field was empty from the start.

The same cause in most rows of two weeks in a row means that a rule or a script is missing: propose it in the report.
For comparison, the full re-read of 2027-01-02 changed 638 fields in 253 of 346 entries, about 1.8 an entry.

| Date | Entry | Fields compared | Wrong | Empty | Cause | Note |
|---|---|---|---|---|---|---|

## Statements

Up to 2026-12-21 the 15 items were a random sample of facts and incidents. Statements that rest only on unpublished notes
are not drawn, because no reader can compare them; they carry the words "not independently checked" instead.

| Date | Item | Source key | Verdict | Note |
|---|---|---|---|---|
| 2026-12-08 | `digitakt-2#2f9dd954` | digikit-f119 | confirmed | offsets `0x30`, `0x6c`, `0x3c0`, slot `0x28`, `+0x10`, `+0x14`, both anchor pairs and the 71 words are in finding 119 |
| 2026-12-08 | `digitakt-2-dsp-optimizing#51ad4a59` | dt2-plaits | differs | the text matches OPTIMIZING.md (note O4), but the source bases it on its cycle model and the processor manual, not on a unit; the export gave it `[hw]` from the file intro's legend. Fixed in `scripts/export_db.py`: `[hw]` and `[emu]` are no longer taken from a file intro (53 facts lose an inherited tag and show in WEAK-EVIDENCE.md; 60 fewer facts count as `[hw]`) |
| 2026-12-08 | `digitakt-2#d27f2170` | digikit-f119 | confirmed | stride `0x48b`, byte-wise read, descriptor rows of `0x3c`, index at row + 4, the latched SMP parameter |
| 2026-12-08 | `octatrack#e258dd57` | modwerk-1112 | confirmed | changelog `2026-11-12-octatrack-card-builder-retired.md`; the set file name is in `2026-11-11-octatrack-card-set-file.md` |
| 2026-12-08 | `digitone-2#519f1e27` | digikit-1129 | confirmed | found in finding 168 (project flow), which the key covers; the dialog on a unit is a hardware report there |
| 2026-12-08 | `syntakt#2bd481e7` | synfact-1118, synthack-docs | confirmed | the sample span `4584f2c5`-`4759b3c5` is in Synfact's note; SyntHack's `docs/memory-map.md` says sample loading writes over `0x45565490-0x48000000`. SY FM4's own wording was not checked (another source) |
| 2026-12-08 | `model-cycles-samples#3bd968b3` | model27-1120 | confirmed | every address and both constants are in note 87 |
| 2026-12-08 | `digitone-2-internals#56371905` | digikit-findings | confirmed | masks `0x22` / `0x24` and the sample slot in finding 04, `0x261a10` and `0x2567c0` in findings 04 and 49 |
| 2026-12-08 | `model-cycles-samples#c02ca0ea` | model27-perform | confirmed | note 81, lines on SETTINGS: tap only, 1 s asks to save, isKeyHeld(13) answered 0, accessor `0x4007240c` |
| 2026-12-08 | `analog-rytm#a42b525b` | modwerk-1205 | cannot-check | the key covers about 15 files; the sentence about other pages' info functions was not found in the Rytm machine README or the changelog of 2026-12-03/04 |
| 2026-12-08 | I315 | modwerk-1207 | confirmed | Grainbox README and TESTING.md: the cost-pass build stopped the DSP, the rebuild `808a2cdb` passed steps 1-11 |
| 2026-12-08 | I22 | overtone | confirmed | the README says Transfer cannot update Overtone 1.0 and gives the STARTUP menu over DIN, about 15 minutes; the screen texts "Receiving" and "PREPARING..." are not in today's README |
| 2026-12-08 | I294 | dn2-wishes-1204 | confirmed | CHANGELOG: track 9 buzzed until a power cycle, link watchdog after 16 skipped pushes, frame counter, 32 ms fade; the 100 % CPU reading is in `docs/design/machines/drum.md` |
| 2026-12-08 | I82 | octabam-frameguard | confirmed | the window 110-190 µs, 32 STARTs and 192 program changes are in the module README; the stall rates (5 of 8, 1 in 27, 0 in 13) are now in `docs/contributing/FAILURE_MODES.md` |
| 2026-12-08 | I183 | digikit-1121, digikit-1123 | confirmed | finding 152: logo on every power cycle, `device-peer` booted, the emulator never runs the bootstrap's unpack; finding 159: the 8 KiB margin |
| 2026-12-14 | `analog-rytm#19179ddd` | sidecar-mods-1123 | confirmed | `mods/0021-ext/design.md` at tag v0.5.1.1, section "0.5.2: the sample player skips Sidecar voices": the record base, +40 and +44..+91, both DMA words, 64 and 16 iterations, the four detour addresses, about 1.7 M instructions |
| 2026-12-14 | `model-cycles-samples#731f60e3` | model27-chips | confirmed | note 83, section 11: the descriptor fields and all five font addresses and sizes; the source also lists three small fonts of 3-4 x 5-6 that we do not |
| 2026-12-14 | `octatrack#4caa5e48` | octabam | confirmed | found in `docs/contributing/TRAPS.md` (trap-rep-dma), which the key covers, not in CHIP.md; `tools/build/norep.py` now refuses a `rep` in any DSP source |
| 2026-12-14 | `digitakt-2#f6fe44ca` | digikit-1122 | confirmed | finding 158: no reusable dispatcher, the table `0x402227d4` and waves 0-5, wave 6 and slot 6, all six compare sites with interrupt or task context |
| 2026-12-14 | `digitakt#edc1db88` | digicmi-037 | confirmed | found in the repo's `CLAUDE.md` notes, which the key covers: `0x4199ef54`, `0x40073304`, slots 29-32 and 35, the fall to -135 dB with a constant output (measured in the emulator); the CHANGELOG says the same without addresses |
| 2026-12-14 | `digitone-2#14ead539` | dn2-rift-1207 | confirmed | `FIRMWARE.md` (6,164 bytes, the flag word, 865 to 224 accesses, 20,834 to 17,188) and `docs/qa/REVIEW-v0.49.md` (27,007 for the first voice); the release notes themselves give no numbers |
| 2026-12-14 | `digitone-2-internals#74ad38c3` | dn2mk2-v061 | confirmed | `docs/microtuning.md`: the NOTE word, the audio interrupt after the frame, two snapshots, stock's scale tables left alone, MIDI stays 12-TET; SLICE and GRID are in `releases/v0.61.md`. Whether a unit report exists by now was not checked |
| 2026-12-14 | `analog-four-keys#26bbbafc` | a4mk1-arplocks-1117 | confirmed | registry file: knob J (descriptor id 10, stock 0), id 277, the patch at `0x40195050`, the 6-byte call at `0x400231ec`. Knob I and id 9 are only in the first version of the file (commit `fa23a30`, 2026-11-15); the source dropped that switch on 2026-11-16 |
| 2026-12-14 | `analog-rytm#35d52ac2` | modwerk-rytm-smpl | confirmed | spread over the repo: record base and 22 ms glide at `0x40120cfa` in the machine README, `0x400a88ea` in the sample-rate README, factors at +4/+8 and the profile at +16 in `lfo-rnd/evidence/emulator-1.2.1.json`, 28 bytes in the modules' headers, the target address in `TEST_RUNNER.md` |
| 2026-12-14 | `digitone-2-internals#fdd6c202` | dn2-accel | confirmed | `docs/sharc-accelerators.md`: 22 of 76 words, the three differences, 40 outputs and 4 states; the 4.5 cycles per tap-sample are in `docs/sharc-accelerator-plan.md`. The ADI application note was not checked (another source) |
| 2026-12-14 | I136 | drummode-1117 | confirmed | `digiarp/NOTES.md` and `digiarp/README.md` are gone from main (removed 2026-11-16) but are in the history (parent of commit `8d29690`): the known issue, the five things ruled out, the three suspects and the proposed guard |
| 2026-12-14 | I85 | aeria-log, aeria-changelog | differs | the text matches LOG.md and CHANGELOG.md, but `Fix checked` said not-stated while both say the fixed build was checked on the unit (12 + 4 rounds, 30 random swaps). Set to `unit`, Status extended |
| 2026-12-14 | I180 | modwerk-1121 | confirmed | `docs/verification/2026-11-19-octatrack-project-load-dsp.md`: base `c6345a32`, the six modules, two stalls, the trace, the gate, two tries each on 0.7.11 and 0.7.10 |
| 2026-12-14 | I108 | octabam-1115 | differs | FAILURE_MODES.md matches (about 2 runs of 3, `P:$268`, `P:$a3`, `P:0x76` to `P:0x342`, 12 of 12 runs, 251 loads, the open stall of 564 µs), but `Fix checked` said not-stated while the 12 runs were on the unit. Set to `unit`, Status extended |
| 2026-12-14 | I207 | modwerk-1125 | differs | found in `sdk/octatrack/modules/smart-reload/TESTING.md` and `arr-rows/TESTING.md`, not in the file the key's link names. The text matches, but `Fix checked` said not-stated while both fixes passed on the developer's MKI. Set to `unit`, Status extended |
| 2026-12-21 | `syntakt#39c35ace` | trig-seedr-1120 | confirmed | found in `docs/status/S2.md` (byte +7, 505 entries of 52 bytes at `0x4022d83c`, 255 when not locked, slots 18..26, the per-knob FLTR, AMP and LFO slots, measured in analog-emu) and `docs/status/S0.5.md` (`0x4022b228`, 44 machines, CP CLASSIC type 21 in no menu), not in the firmware notes the key links |
| 2026-12-21 | `digitone-2-internals#b00c31b9` | dn2-cfw-handoff | differs | every number is in HANDOFF.md and `notes/T1.2-device-oracle.md` / `notes/T1.11-dt2-inplace.md` (+31,182, -39,318, -31,912, `0x8000357c`, `0x40200000`, `codec/dense.py`), but the notes say all of it ran under Unicorn on the unit's code, not on a unit. Tag set to `[emu]` with a sentence saying so; the fact's id changes with its text |
| 2026-12-21 | `sysex-and-midi#de007681` | syxgrid-map | differs | SYSEXMAP.md map 1.13.0 has `0x15`, `0x50`, 114,118 bytes and the packed range 10..114113, but grades all three B (fixture dumps, not checked against the unit); the bullet inherited `[hw]` from a section that said it lists only level-A facts. Bullet tagged `[doc]` with the grade, section intro corrected |
| 2026-12-21 | `digitone-2#254a83b0` | dn2-rift-1129, dn2mk2-1129 | confirmed | release notes v0.30 give SAFE, LOOSE, OFF, the stock share kept and the advice since about v0.27; the 3/4 and 0 scaling, `SETS_MAGIC`, power-on / project load / change and the once-a-frame read with SAFE as fallback are in DN2-Rift's own `FIRMWARE.md` (RIFT SETTINGS entry), gate in the emulator |
| 2026-12-21 | `octatrack#8c125dc9` | modwerk-1127 | confirmed | not in the verification file the key links; the three sites are in `sdk/octatrack/modules/scope/TESTING.md` (`sc_tempo`, `sc_frame`, `sc_tick`) and `sdk/octatrack/modules/tuner/upstream/README.md`, with guards in the tuner's manifest; SCOPE was run in `ot_emu` |
| 2026-12-21 | `syntakt#5d916c37` | modwerk-1119 | confirmed | found in `sdk/machines/syntakt/README.md` and `changelog/2026-11-18-syntakt-calibration-bound.md`: checksums only, 2 MB buffer with no size check, NOR from `0x80000`, calibration at `0x300000`, the 2 MB bound as only guard, traced not tried; the 512 KB gap follows (`0x280000` to `0x300000`) |
| 2026-12-21 | `digitakt#ab3ddcf6` | tonefx-pattern-storage | confirmed | today's PATTERN-STORAGE.md describes 4.3b's MIDI-track record; the earlier state is in the history: the file at `c87e38c` (no MIDI-track block on the DT1, a RAM table) and the DT1 port's tonefx README at `0337ab3` (4.0c, 2026-10-20: kit + `0x530` and the pattern spares taken by Digi Matrix, Digi Poly and Digi EQ, lost on power cycle or project load) |
| 2026-12-21 | `analog-rytm#cd15f49d` | elekloader-1216 | confirmed | `docs/ADAPTING.md`, sample services (core-ar2 0.34): slots 1..127, a compaction or a load moves a slot's audio, stock's 124 columns |
| 2026-12-21 | `digitone-2-internals#271b08cf` | dn2-rift-v01 | confirmed | `docs/rift.md` says 235..237 have no modulation mask (no LFO destination); the p-lock and slide and 208..210 at 0..0x7ffe (word >> 8) are in `docs/fascia.md`, RIFT section of 2026-11-13 |
| 2026-12-21 | `digitone-2#9fae6c76` | dn2-rift-1202, dn2mk2-1202, telos-1202 | confirmed | not in the release notes the keys link; `docs/overbridge.md` in both De-Pattern repos: 2.26.10 first for OS 1.11, a tester's v0.39 build ran with it on 2026-11-05, the +DRIVE preview after Overbridge's mix, USB descriptors and the version string untouched |
| 2026-12-21 | I97 | modwerk-rytm-analogbd | confirmed | TESTING.md, unit stress AB10 and AB12 (2026-11-05): jumps locked to one place in the block from four 909 voices, at six tracks -6 dB with 12 of 32 hits missing and USB audio only zeros; hand-scheduled assembly (AB10) and three tracks in 0.2.0 (AB16) |
| 2026-12-21 | I32 | octabam-traps | confirmed | TRAPS.md, the frame-count trap: 8,388,607 frames (3,043.6 s), A2 stale after the mask, the `and #>$7fffff` fix, Q1 stopped and Q2 kept running |
| 2026-12-21 | I36 | digimod, own-dt2-notes | confirmed | digimod's README: on hardware the DSP takes 7-12x the emulator's time (cache misses to external memory, about 90 cycles each). The 2x and the 25k / 75k overshoot rest on the owner's private notes, not checked |
| 2026-12-21 | I162 | mcte-1120 | confirmed | CHANGELOG v1.9: GATE drone kept sounding when muted, across a pattern change, ends on FUNC + track or latched mute, Space tail fades in about a second, unmute restarts; tested in emulation only, as our Fix checked says |
| 2026-12-21 | I100 | modwerk-win-usb | confirmed | the verification file of 2026-11-13: `DeviceInterfaceGUIDs` deleted, a replug did not help, `bcdDevice` 0x0101 made Windows write the value again; its own 'Not shown' list matches our Status |
| 2026-12-27 | SB40 | octabam-delay-1227 | differs | found by `contradictions.py`: we called `0x400d24d0-0x400d2ce0` free and the overread 16 bytes; the stock DELAY reads all 2,064 bytes as the zero end of its filter table. Other places: memory-maps.md and two lines of octatrack.md, corrected |
| 2026-12-27 | A147 | octabam-1223 | confirmed | had no source key. FAILURE_MODES.md and the DLPUMP README: the pump waits in DISK MODE and for four frames after; why the DSP stops is open there too |
| 2026-12-27 | A148 | modwerk-1223 | confirmed | had no source key. Songbook's TESTING.md: book 1 lost on the developer's MKII on 2026-12-20, `BOOK 1 LOST: OPEN IT`, the backup is kept |
| 2026-12-27 | A149 | modwerk-1226 | confirmed | had no source key. `docs/verification/2026-12-25-octatrack-base-0-8-11.md`: a Part change can no longer stop the sound for good |
| 2026-12-27 | C9 | dn2-oldproject, dn2mk2-reports, armio-r011, overtone, dn2mk2-v049, modwerk-digiperform, modwerk-ot-1119 | confirmed | had no source key; its incidents have them. I21, I22, I73 and I154 read again, the figures of I2, I13 and I77 found by the script |
| 2026-12-27 | F7 | dnx-known-issues, dn2-midirpc | confirmed | had no source key. DNX KNOWN-ISSUES.md and dnfw midi-rpc.md: replies cut at 885 bytes with Overbridge, 35 of 256 presets with Transfer |
| 2026-12-27 | G1 | dn2-skill-workflow | confirmed | had no source key on its line; the skill's workflow.md says it in the same words. The same for G3 and G6 |
| 2026-12-27 | G3 | dn2-skill-workflow | confirmed | see G1 |
| 2026-12-27 | G6 | dn2-skill-workflow | confirmed | see G1 |
| 2026-12-27 | C11 | - | cannot-check | Aggregat's own working rule, not taken from a source; it says so now |
| 2026-12-27 | A25 | own-dt2-notes | cannot-check | unpublished notes only; now marked "not independently checked" |
| 2026-12-27 | A27 | own-heatfx-notes | cannot-check | unpublished notes only; now marked |
| 2026-12-27 | A150 | own-findings-1227 | cannot-check | unpublished notes only; now marked |
| 2026-12-27 | I9 | dnx-known-issues, dn2-midirpc | confirmed | had no source key; see F7 |
| 2026-12-27 | I18 | dt2-lab-capicola | confirmed | had no source key. The report is one comment in capicola's `build_cap.py`, without an OS version or a log; O18 says the same |
| 2026-12-27 | I28 | octabam-stamp-1227 | confirmed | had no source key. The bus remix README: a part saved under another layout makes the sequencer stall, so stamp every project first |
| 2026-12-27 | I29 | octabam-traps, octabam-delay-1227 | differs | had no source key. The hang comes from state kept at `$84-$8a` between calls, on a track with a sample playing; scratch inside one call is fine there. Other places: octatrack.md, corrected; D11 names only the incident |
| 2026-12-27 | I48 | octabam-delay-1227 | confirmed | had no source key. PLACEMENT.md, from octalab: a menu table at `0x401087e4`, `VEC:03` in the menu draw loop; KYOTI's cave list calls the run live too |
| 2026-12-27 | A43 | trig-seedr-1121 | confirmed | the canary's key was missing; `docs/flashing-st.md` has `0x478b0000-0x47bf0000` |
| 2026-12-27 | A53 | dn2mk2-v045 | confirmed | the key for the last sentence was missing; `scripts/emu_machine_boot.py` fails on any read below `0x40000000` by code that is not stock's |
| 2026-12-27 | D13 | kyoti-clyps-scope | confirmed | the key for `0x80000012` was missing; octabam's `scales.s` also calls it a long |
| 2026-12-27 | E5 | synfact-1117 | confirmed | the key for `kitChanged` was missing |
| 2026-12-27 | I116 | synfact-1117, synfact-1126 | confirmed | `0x40a38b18 + 0x378d8` was in the notes until 2026-11-25, when the project found that the object is not there; our Status says so |
| 2026-12-28 | analog-rytm#25484b1e | elekloader-ar2-1120 | confirmed | the sentence was in SKIPS.md until elekloader 40f8a20 (2026-12-17) rewrote it; worker address and trace date read there |
| 2026-12-28 | analog-rytm#f7b9bf24 | rytm-mods-src-1130, rytm-fw-re | confirmed | the flash table is in rytm-fw-re `docs/flash-driver.md`; a bullet about `tools/flash.py` stood between the table and its sentence, so the table seemed to cite rytm-mods-src. Moved, and the table has its own key now |
| 2026-12-28 | digitakt#3743024e | modwerk-1128 | confirmed | all addresses are in the kitab module that modwerk 7f9dc64f4 (2026-11-28) removed; read in the history |
| 2026-12-28 | digitakt#4a4d361a | modwerk-1128 | confirmed | modwerk dropped seq-events on 2026-12-06 (6fe915e6c); all 15 sites are in elekloader `mods/seq-events-dt1/README.md` today, key added. Run on 1.54 in the emulator only; for 1.53 the bytes were compared |
| 2026-12-28 | A101 | octabam-1127 | confirmed | 6 of 22 without the reset, 3 of 170 with it |
| 2026-12-28 | A81 | mcte-1120 | confirmed | the changelog describes the case on ATMOS; the general rule is ours |
| 2026-12-28 | A95 | drum-mode-1126, octabam-1209, modwerk-1211 | confirmed | `[hw]` is the Drum Mode symptom; its fix is still "to check" on a unit |
| 2026-12-28 | I44 | dt2-lab-coldfire-fix | confirmed | the source calls it Transfer Recovery mode; the interface that worked was the DIN out of a Launch Control 3 |
| 2026-12-28 | I15 | digikit-f91 | differs | we said two causes, "isolated on the unit". Both fixes went into one build, and the finding keeps open which one removed the stop (the loop end is the likely one). Cause and fix rewritten. A28 had `[hw]` for the cache write-back alone, now `[doc]`. Other places: A28 and A45 in AGENT-RULES.md, devices/digitakt-2.md, common/dt2-dn2-sharc-crosscheck.md, hardware/README.md |
| 2026-12-28 | I104 | synfact-main-opt | confirmed | address, return address and cause are in `docs/IDLE-MAIN-PERFORMANCE.md` |
| 2026-12-28 | octatrack#657d3e2b | octatrack-kyoti-fw-1121 | confirmed | the unit run is in the note after it: every RC2 item but one, not this one, passed on the author's MKI |
| 2026-12-28 | I311 | modwerk-1206 | confirmed | (random) trials 18 and 19 in the module's TESTING.md |
| 2026-12-28 | digitone-2#0de1989e | digikit-f184 | confirmed | (random) the finding also says that a higher number is more urgent |
| 2026-12-28 | octatrack#dbe03f43 | octabam | confirmed | (random) CHIP.md section 2, measured on the board with probe 55 |
| 2026-12-28 | analog-rytm#3fd73c7b | rytm-fw-re | confirmed | (random) our own rule; STATUS.md supports it (the startup menu receives over DIN only, USB updates need the running OS) |
