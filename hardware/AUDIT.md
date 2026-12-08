# Audit: facts and incidents read again against their source

Aggregat is second-hand, and most of it is written by a daily update run that nobody reviews line by line.
`scripts/validate.py` checks form and cross-references, not content. This file is the content check: each week a
reader takes a random sample, opens the source each item cites and writes down what they found. The running totals
are in [ECOSYSTEM-STATS.md](../research/ECOSYSTEM-STATS.md#audit).

How to run it (a person or an agent session, about an hour):

1. `python3 scripts/audit_sample.py` prints this week's sample: 10 facts and 5 incidents that cite a GitHub source and
   have no row here yet. The same week gives everybody the same sample.
2. For each item open the cited source (a shallow clone is enough; read only, run nothing) and compare numbers,
   addresses, names and the evidence tag with what the source says today.
3. Add one row per item to the table below, newest week at the bottom.
4. Correct what differs in the Markdown or YAML it comes from, in the same change, and say so in the note.

Verdicts:

- `confirmed`: the source says what we say, and the evidence tag fits what the source reports.
- `differs`: a number, an address, a name, the meaning or the evidence tag does not match the source. The note says what.
- `source-gone`: the repo or file is gone or private, so the item rests on our reading alone.
- `cannot-check`: the source is there, but the passage was not found in the time given (a moved file, a rewritten
  page). Not a verdict on the item.

A note may add where the passage was found when it is not the file the source key names.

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
