# RAM tenancy: who uses which memory (Digitone II, Digitone mk1, Digitakt II, Model:Cycles, Octatrack, Analog Rytm, Syntakt, Analog Heat +FX)

Task T23 of the [research map](../research/RESEARCH-MAP.md), first full pass 2026-11-11. Every mod platform puts its code and
data in RAM that stock leaves alone, and each picked its own addresses. This page lists every range we could find, so a
new project can pick free space and two mods can be checked for a clash before anyone flashes them. Read with rule area
G8 (mods that coexist) and [`common/memory-maps.md`](common/memory-maps.md), which explains how the ranges were found.

**Check a whole plan** with `python3 mcp/aggregat_mcp.py --call check_ram '{"device": "DN2", "os_version": "1.12", "ranges":
["0x46708000-0x46708140"]}'` (also an MCP tool). Run it again after every move to another OS version: stock's DMA
buffers move, and an emulator gate may not see the clash ([I215](INCIDENTS.md#i215-a-dn2mk2-build-ported-to-os-112-crashed-at-start-up-digitone-ii-v073-t1)).

**Declare yours.** If you ship a mod or a platform for these units, open a pull request that adds your ranges here (or
a [test result](https://github.com/70b185/Aggregat/issues/new?template=test-result.yml) issue). The table is
machine-readable: the MCP server's `check_address` and the website's Addresses tab read it, and
[ADDRESS-MAP.md](ADDRESS-MAP.md) lists the overlaps it finds.

How to read the tables
- One row per range: start (inclusive), end (exclusive), user, what it holds, OS version, evidence and source.
- `end` is `?` where the project names a start but no size; overlap checks treat such a row as a single address.
- **envelope** means the project uses several chunks inside the range and publishes no per-chunk size; the envelope
  is the smallest range we can vouch for from the published addresses, not a claim that every byte is used.
- Addresses are the cached view (`0x4.......`). Stock reaches some buffers through the uncached alias
  (`0x4e......` = `0x46......` + `0x08000000`); both name the same bytes.
- **OS matters.** Two rows overlap only on the same OS version: a 1.11 mod and a 1.12 mod cannot run together anyway
  ([rule A10](AGENT-RULES.md)). `both` means the row holds on 1.11 and 1.12 (DN2) or 1.16 and 1.17 (DT2).

## Digitone II ColdFire DDR (`digitone-2`)

The reset clears `0x402fd000-0x466b84d0` (1.12; 1.11: to `0x466b74d0`). Everything above that is outside stock's
static map; it is where every platform below lives. Stock's DMA buffers sit just above the clear and must be avoided.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x402fd000` | `0x466b84d0` | stock | cleared at reset: data, BSS, the 32 MiB heap `0x4464bbf0-0x4664bbf0` (1.11: `0x4464abf0`, S22) | 1.12 | `[doc]` {dn2-cfw-t13} {elekloader-dn2-device} |
| `0x466b8000` | `0x46701340` | stock | DMA section, including the MMC bounce buffer `0x466f1300-0x46701300` that carries every project save and load | 1.11 | `[doc]` {dnfw-mem-regions} {dn2-cfw-prior} |
| `0x466c0000` | `0x46709340` | stock | DMA buffers, including a 64 KB MMC bounce buffer | 1.12 | `[doc]` {dn2-cfw-t13} {elekloader-dn2-profile} |
| `0x47fe0000` | `0x48000000` | stock | stack reserve, 128 KiB below the reset SP `0x48000000` (convention of dnfw and digikit; the stack's real depth is unmeasured) | both | `[doc]` {dnfw-mem-regions} {dn2-cfw-t19} |
| `0x46708000` | `0x46708140` | dnfw | bootscreen (320 B); inside 1.12's DMA buffers above, so a build ported to 1.12 must move it (dn2mk2's v0.73-t1 crashed at `0x46708000` during the start-up animation, I215) | 1.11 | `[doc]` {dnfw-mem-regions} {dn2mk2-1126} |
| `0x4670a000` | `0x4670f000` | dnfw | Waverider pages chunk | 1.11 | `[doc]` {dnfw-mem-regions} {dn2mk2-ram} |
| `0x46710000` | `0x46740000` | dnfw | the platform's data window (runtime of data chunks) | 1.11 | `[doc]` {dnfw-mem-regions} {dn2-caves} |
| `0x46740000` | `0x467a0000` | dnfw | lfowaves, envelope (chunks at `0x46740000`, `0x46750000`, `0x46780000`; 11,716 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x46790000` | `0x467904ac` | dnfw | directjump code (1,196 B; inside the lfowaves span above, whose chunks end lower) | 1.11 | `[doc]` {dnfw-mem-regions} {dnfw-directjump} |
| `0x467e8000` | `0x467e8140` | dnfw | bootscreen (320 B) on 1.12, moved out of 1.12's DMA section | 1.12 | `[doc]` {dnfw-mem-regions} {dnfw-osport} |
| `0x46798000` | ? | dnfw | MODS page: code, then a count and 32 B per row (at most 64 rows); in every dnfw build (inside the lfowaves span above) | 1.11 | `[doc]` {dn2fe-sendloop} |
| `0x405cd8ae` | `0x405cd8c2` | dnfw | mod switches in spare bytes of the stock settings block (reloadconfirm `+0`, arpscale `+1`, directjump `+0x13`; early degreetranspose builds `+2..+0x12`) | 1.11 | `[doc]` {dnfw-directjump} |
| `0x467a0000` | `0x467a0910` | dnfw | arpmodes (2,320 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467a8000` | `0x467a8688` | dnfw | arpscale (1,672 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467b0000` | `0x467b0104` | dnfw | lfolength (260 B; at `0x467f8000` until 2026-10-15) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467b8000` | `0x467b8684` | dnfw | degreetranspose (1,668 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467c0000` | `0x467d0000` | dnfw | arpplocks, envelope (chunks at `0x467c0000`, `0x467c4900`, `0x467c8000`; 20,936 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467d0000` | `0x467d0250` | dnfw | midiarp (592 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467d8000` | `0x467d8144` | dnfw | layermidi (324 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467e0000` | `0x467e04b8` | dnfw | reloadconfirm (1,208 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x467f0000` | ? | dnfw | Waverider, second chunk | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x46800000` | `0x46900000` | dnfw | LFO4 code and extension table, envelope (`0x46800000` to `0x468fffcc`; 30,724 B); the C code of every dnfw mod links here | 1.11 | `[doc]` {dnfw-mem-regions} {dn2-caves} |
| `0x46a00000` | `0x46a70000` | dnfw | Waverider, envelope (chunks at `0x46a00000`, `0x46a60000`; with the two chunks above 458,144 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x46e00000` | ? | dnfw | the platform, second chunk | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x46f00000` | `0x46f00900` | dnfw | usbprobe scratch: request, reply, packed reply (2,304 B) | 1.11 | `[doc]` {dnfw-mem-regions} |
| `0x46700000` | `0x46702a00` | dn2mk2 | LFO4 state LIVE, SECOND, BACKUP (3 x 2,560 B), as declared in its `lfo4.py`. dn2mk2 forked dnfw on 2026-10-06; dnfw moved this state into stock's heap on 2026-10-11 because the range is inside stock's bounce buffer and corrupted saved projects. dn2mk2's README lists no LFO4, so whether a shipped build contains it is not stated | 1.11 | `[?]` {dn2mk2-ram} {dnfw-mem-regions} |
| `0x4670c000` | `0x4670f000` | dn2mk2 | Waverider pages assembly | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x4670f800` | `0x46710000` | dn2mk2 | Waverider ColdFire chunk | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46710000` | ? | dn2mk2 | the platform runtime (data chunks run here, as in dnfw) | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46800000` | ? | dn2mk2 | compiled C (the `CODE` chunk the loader copies at boot) | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46ac0000` | `0x46af0000` | dn2mk2 | Waverider renderer C (span `0x30000` since v0.41) | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46af0000` | `0x46af8000` | dn2mk2 | Machinedrum screen graphics (6.8 KB) | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46b00000` | `0x47000000` | dn2mk2 | sampler: the ColdFire's 5 MB mirror of the sample pool, fed to the DSP | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46b79000` | ? | dn2mk2 | v0.62 slice editor's FINE buffer (int16 frames read from the +Drive for the deepest zoom), "mirror + 0x79000, below META"; the absolute address assumes the mirror still starts at `0x46b00000`; size not stated | 1.11 | `[?]` {dn2mk2-1120} {dn2mk2-ram} |
| `0x47000000` | ? | dn2mk2 | sampler machine tables (a `CODE` chunk: magic, length, data) | 1.11 | `[doc]` {dn2mk2-ram} |
| `0x46afc000` | ? | RIFT | Machinedrum screen graphics, moved here in v0.13 when the page renderer's span grew to `0x3C000` (ported from dn2mk2's slice editor; if the renderer still starts at `0x46ac0000`, it now ends here). Size not stated | 1.11 | `[doc]` {dn2-rift-1121} |
| `0x46800000` | ? | cfmod / cfkit | code (default link address) | 1.11 | `[doc]` {dn2-skill-scripts} |
| `0x46a00000` | ? | cfmod / cfkit | stacks, rings and scratch | 1.11 | `[doc]` {dn2-skill-scripts} |
| `0x46800000` | `0x47ad0000` | armio T1E2 / R012 / R022 | the transplanted Digitakt II runtime, envelope: graft base `0x46800000`, private state `0x46816f8c-0x47a19ca0` (BSS flag at `0x46b9608c`), extension `0x47a36000`, scratch `0x47a58000`, startup status `0x47a9cd7c`, R022's autosave helper at `0x47acee98`; the end moves with each build | 1.11 | `[doc]` {armio-ram} {armio-r012} |
| `0x46800000` | `0x47e00000` | dn2-cfw (Digiwerk) | mod area | 1.12 | `[doc]` {dn2-cfw-t13} {dn2-cfw-t19} |
| `0x46800000` | `0x46a00000` | Modwerk (DN2 development stack) | module runtime pool (2 MiB), proposed in the shared DT2/DN2 link design; not qualified; lies inside dn2-cfw's range, so the two cannot run together | 1.12 | `[doc]` {modwerk-1129} |
| `0x46a00000` | `0x46a40000` | Modwerk (DN2 development stack) | staging (256 KiB) beside the pool | 1.12 | `[doc]` {modwerk-1129} |
| `0x47d00000` | `0x47d05a00` | dn2-cfw (Digiwerk) | grown parameter table, 384 rows of 60 B (inside the mod area) | 1.12 | `[hw]` {dn2-cfw-param-table} |
| `0x47e00000` | `0x47f00000` | dn2-cfw (Digiwerk) | core run image (the core's boot copies it here and zeroes `.bss`) | 1.12 | `[doc]` {dn2-cfw-t13} |
| `0x47f00000` | `0x47f40000` | elekloader | core-dn2 and every elekloader mod (256 KB, the same area as on the Digitakt II) | 1.12 | `[doc]` {elekloader-dn2-device} {elekloader-dn2-profile} |
| `0x402fc7a8` | `0x402fd000` | digikit patchkit | `cf.flash_cave` (2,136 B at the end of the flashed MAIN) | 1.12 | `[doc]` {digikit-1118} |
| `0x402fb7a8` | `0x402fc000` | digikit patchkit | `cf.flash_cave` | 1.11 | `[doc]` {digikit-1118} |
| `0x467a8000` | `0x467a8688` | DN2-Rift (v0.27) | arpscale code chunk, dnfw's 1.11 layout taken over through dn2mk2 | 1.11 | `[doc]` {dn2-rift-1127} |
| `0x467b8000` | `0x467b8684` | DN2-Rift (v0.27) | degreetranspose code chunk, same origin | 1.11 | `[doc]` {dn2-rift-1127} |
| `0x405cd8af` | `0x405cd8b0` | DN2-Rift (v0.27) | ARP OFS IN SCALE switch byte in the stock settings block (dnfw's arpscale byte) | 1.11 | `[doc]` {dn2-rift-1127} |
| `0x47000000` | `0x47080000` | TELOS 0.4 | link staging during the boot link (inside dn2-cfw's mod area; separate firmware) | 1.12 | `[doc]` {telos-1202} |
| `0x47080000` | `0x47180000` | TELOS 0.4 | link heap | 1.12 | `[doc]` {telos-1202} |
| `0x405cd96c` | `0x41218a80` | stock | RAM mirror of the working project (`0x110`-byte header; dumped to eMMC banks at power fail, restored at boot) | 1.11 | `[doc]` {dn2mk2-1203} |
| `0x405cd858` | `0x405cd85c` | stock | power-on image refused flag | 1.11 | `[doc]` {dn2mk2-1203} |
| `0x40295b0c` | `0x40295b10` | stock | bank read at boot (0 A, 1 B, -1 none) | 1.11 | `[doc]` {dn2mk2-1203} |
| `0x42431d44` | `0x42431d48` | stock | power-on header rejected flag | 1.11 | `[doc]` {dn2mk2-1203} |
| `0x466b8420` | ? | stock | LED shadow bytes (pulse values at `0x466b8456`, flags at `0x466b848c`); stock sends an LED only when its value differs from these | 1.12 | `[doc]` {digikit-f186} |
| `0x80001000` | `0x80001a20` | Wishes | on-chip SRAM: LFO/envelope outputs and route tables in stock's link overflow source (used only for frames over 2,800 B) | 1.12 | `[hw]` {dn2-wishes-1204} |
| `0x80005f50` | `0x800068e0` | Wishes | on-chip SRAM: per-frame scratch inside stock's DSP frame, written and used before stock rebuilds it | 1.12 | `[hw]` {dn2-wishes-1204} |
| `0x8000f980` | `0x80010000` | Wishes | on-chip SRAM free tail: route tables (stock's smoother state ends at `0x8000f978`) | 1.12 | `[hw]` {dn2-wishes-1204} |
| `0x46800000` | `0x46B00000` | digitone-2-modding-skill | the skill's own mods: code from `0x46800000`, data at `0x46900000` and `0x46A00000` (end not stated; `0x46B00000` is ours) | 1.12 | `[hw]` {digitone-2-modding-skill-s0102} |

What this shows (2026-11-11)
- **On 1.11, `0x46800000` has four claimants**: dnfw (and its fork dn2mk2), cfmod, and armio's transplanted runtime,
  which spans most of the space up to `0x47ad0000`. armio's builds therefore cannot be combined with any dnfw, dn2mk2
  or cfmod mod without moving one of them. `[doc]`
- **On 1.12 the two platforms are disjoint**: dn2-cfw ends at `0x47f00000`, where elekloader starts. Nothing in the
  sources says whether their boot hooks chain. `[doc]`
- **Open: dn2mk2's LFO4 state at `0x46700000`.** If any dn2mk2 build includes the LFO4 code it inherited, it would
  write into stock's bounce buffer, which is what corrupted projects saved on dnfw's LFO4 units until 2026-10-11 (see
  [`common/memory-maps.md`](common/memory-maps.md)). dn2mk2's own docs do not say whether LFO4 ships; its maintainer
  could settle it in one line. `[?]`
- Free on both OS versions, as far as these tables go: `0x47e00000-0x47f00000` on 1.11 (above armio's envelope; check
  stock's use first, rule A43), and nothing large on 1.12 outside the two platforms' own areas.

Kept as text, not as table rows, because these are separate firmwares that clash with the platforms above only when
combined in one build (OS 1.12): Wishes, which runs only as a Multitone guest, uses `0x4670c000-0x47800000` (code and
data to `0x476e5000`, record `0x47280000-0x476e4200`, frame ring `0x476e5000-0x476f0000`, matrix
`0x476f0000-0x476f8000`, SAFE MODE `0x476f8000-0x47700000`, profiler `0x47700000-0x47800000`) {dn2-wishes-1204}; the
Multitone kernel uses `0x47800000-0x47f10000` (head `0x47f00000`, progress record `0x47f0ffc0`; it replaces the earlier
`0x476f8000-0x47700000`) and so overlaps dn2-cfw's core and elekloader's area {multitone-1204}; digikit's DN2
`cf.expansion` is `0x4671a000-0x47fe0000` (keep page `0x47fe0000`) and its DSP area `dsp.l2` `0x2008823c-0x20100000`,
as dn2-cfw's paper check reads digikit {dn2-cfw-1203}. Since 2026-12-04 digikit takes its module arena (512 KiB then, 2 MiB in January 2027) and the system-package block from inside the stock 32 MiB heap (`0x4464bbf0-0x4664bbf0`) on the DN2 too, claimed once at boot, guarded and never freed; the addresses come from the allocator {digikit-1205}. Digiwerk keeps its own bytes ('D','W',1,flags) at
`0x405ce940`, in the unnamed tail `0x405ce8ae-0x405ce95b` of stock's settings record 'COKi'; dnfw uses `0x405ce8ae`,
`0x405ce8af` and `0x405ce8c1` in the same tail {dn2-cfw-1203}. `[doc]`

## Digitone II SHARC L2 (`digitone-2`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x20090000` | `0x20098000` | elekloader | SHARC mod area (32 KiB) | 1.12 | `[doc]` {elekloader-dn2-profile} |
| `0x200e9000` | `0x200fa000` | dn2mk2 | unused in dn2mk2's image (68 KB), listed as room | 1.11 | `[doc]` {dn2mk2-fascia-plan} |
| `0x200c4000` | `0x200d9000` | RIFT | fascia.asm (84 KB, FASCIA/ORGAN/SILT; end computed from the size), moved into the PERC code's former room | 1.11 | `[doc]` {dn2-rift-1118} |
| `0x200a0000` | ? | RIFT (v0.16) | SMEAR's voice scratch, stage words, mailboxes and guard cost words (the Machinedrum voices' former room) | 1.11 | `[doc]` {dn2-rift-1122} |
| `0x200b7800` | `0x200bb800` | RIFT (v0.16) | SMEAR vocoder lane 0 working frames (16 KB) | 1.11 | `[doc]` {dn2-rift-1122} |
| `0x200bc000` | ? | RIFT (v0.15) | perc.asm, moved 16 KB lower | 1.11 | `[doc]` {dn2-rift-1122} |
| `0x20088400` | `0x20089e00` | Wishes | FILTER 2 code, moved out of L1 block 2 | 1.12 | `[doc]` {dn2-wishes-1204} |
| `0x200b4000` | ? | RIFT (v0.44) | `wr_rz` routing code (data words at `0x200b4700`) | 1.11 | `[doc]` {dn2-rift-1204} |
| `0x200b4000` | `0x200b46c0` | RIFT (v0.48) | `wr_rz` routing code room (1,728 B; the build keeps the code plus 128 B under it) | 1.11 | `[doc]` {dn2-rift-1206} |
| `0x200b46c0` | `0x200b4800` | RIFT (v0.48) | routing data words, UP and CS among them (79 of 80 words used), moved from `0x200b4700`; perc.asm's words follow at `0x200b4800` | 1.11 | `[doc]` {dn2-rift-1206} |
| `0x200ab000` | ? | dn2mk2 (v0.91) | master plate reverb `wr_plt` code (3.7 KB, after the DT2 reader's coefficients); its 29 saved registers at `0x200aff00` | 1.11 | `[doc]` {dn2mk2-1209} |
| `0x20098400` | `0x2009c400` | dn2mk2 (v0.91) | plate reverb's five short lines (input diffusers and one modulated allpass, 16 KB) | 1.11 | `[doc]` {dn2mk2-1209} |
| `0x200a9c90` | `0x200aa000` | Wishes | `ampsw.asm` (AMP OFF bypass for drum machines, 346 B), in L2's gap after PI-RS's table; its data in L1 `0x2e1b40-0x2e1c00` | 1.12 | `[doc]` {dn2-wishes-1206} |

## Digitone II SHARC L1 (`digitone-2`)

From dn2-cfw's paper check UF01 (2026-11-16, OS 1.12; kept as text, not as table rows, because the two are separate
firmwares and only clash when combined in one build): elekloader core 0.4 uses `0x2dd600-0x2e0800` (bridge and state,
pitch table, synth and filter stacks, DSP peek, busy record at `0x2e0630`); Digiwerk uses `0x2dd600-0x2e1c36` (hook
stubs, flanger, MRB code, ran on the unit), `0x2e2900-0x2e4f46` (compressor glue, MRB part 2), `0x2e6000-0x2e7000`
(data and register save area), `0x308400-0x30ff76` (compressor) and `0x310000-0x315f8c` (tape delay). Both start at
`0x2dd600`, so a build with both needs one of them moved. `[doc]` {dn2-cfw-1122}

Digiwerk's stereo-filter slot (6.4 KB) sits at L1 `0x300000`, in the DWK1 build at `0x308400`; RIFT v0.45 runs its filter pass (ANALOG 2's filters from dn2-wishes) at `0x2e1000` with its state at `0x2e4000` {dn2-rift-1205}, which overlap Digiwerk's `0x2dd600-0x2e1c36` and `0x2e2900-0x2e4f46` (separate firmwares); RIFT v0.44 keeps JUNCTION's HAT words at `0x2e5000`, between Digiwerk's `0x2e2900-0x2e4f46` and `0x2e6000` (separate firmwares). Code in L1 block 2 (from `0x31c000`, the PM cache) stopped the DSP in a Wishes build. `[doc]` {dn2-cfw-1203} {dn2-rift-1204} {dn2-wishes-1204}

RIFT v0.48 keeps the guard's last samples (`LASTS`, 16 words) at L1 `0x2E4F00-0x2E4F40`, with `AT` and `RUN` beside them, below JUNCTION's metal words; this overlaps the end of Digiwerk's `0x2e2900-0x2e4f46` (separate firmwares). The kittito fork's test build 0.648-t3 (1.11) puts the sample decimator's four coefficients in L1 scratch `0x2e00a0-0x2e00b0`. Wishes (1.12) keeps `ampsw.asm`'s data at `0x2e1b40-0x2e1c00` and its machine lookup `LOOKUP16_DM` at `0x2dee04` (63 words, types 0..62) before the sample voices' state at `0x2def00`. `[doc]` {dn2-rift-1206} {mnm-fx-routing-1206} {dn2-wishes-1206}

dn2mk2 v0.91's plate reverb keeps 48 words at L1 `0x2e6c00-0x2e6cc0` (the tail of its REGION area). `[doc]` {dn2mk2-1209}

RIFT v0.50's frame guard keeps its hard deadline word `guard.HARD` at L1 `0x2DE15C` and `guard.KILLS` (deadline kills plus dropped trigs) at `0x2DE160`, with spare guard words up to `0x2DE180` (OS 1.11). `[doc]` {dn2-rift-1207}

## Digitone II SHARC DDR (`digitone-2`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x81000000` | ? | dn2mk2 / RIFT | DSP tables (W5 tables), in a span measured clear of stock's init | 1.11 | `[doc]` {dn2-rift-1118} |
| `0x82200000` | `0x82220000` | dn2mk2 / RIFT | Machinedrum P-I delay lines (128 KB) | 1.11 | `[doc]` {dn2-rift-1118} |
| `0x82400000` | `0x824c0000` | RIFT | SILT waveguide and filament delay lines, 48 KB per track slot x 16 (v0.6) | 1.11 | `[doc]` {dn2-rift-1118} |
| `0x84000000` | ? | dn2mk2 / RIFT | sample pool (directory magic `SMP1`, then frames) | 1.11 | `[doc]` {dn2-rift-1118} |
| `0x82690000` | `0x826ce100` | dn2mk2 (v0.91) | plate reverb state and long lines (254 KB; the first 256 bytes load as zeros, so each power-on starts fresh) | 1.11 | `[doc]` {dn2mk2-1209} |
| `0x82700000` | ? | RIFT (v0.16) | SMEAR's state, ring and computed tables; PLATEAU (v0.17) reuses THOLET's former DDR ring | 1.11 | `[doc]` {dn2-rift-1122} |

## Digitone II +Drive sectors (`digitone-2`)

Not RAM: sector numbers on the +Drive (512-byte sectors; `0x6E0400 + 2p + c` is one sector per copy), as the mods'
own memory maps give them (dn2mk2 `docs/memory-map.md` and `docs/erase-mod-data.md`, the same files in RIFT). Stock's
data and the free gaps are listed so a new region can be placed. dn2mk2 and RIFT are separate firmwares and never run
together; a region marked "dn2mk2 / RIFT" means the same layout in both. Another mod that writes the +Drive below the
stock file system (as these do) must stay out of all of these. dn2mk2's own table left out the tunings and the library
extension and called them free until v0.65.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x0` | `0x458000` | stock | the stock store (the +Drive file system), per the mods' erase notes | 1.11 | `[doc]` {dn2-rift-1121} |
| `0x458000` | `0x5d8000` | stock | factory buffer | 1.11 | `[doc]` {dn2-rift-1121} |
| `0x600001` | `0x6c8001` | dn2mk2 / RIFT | the sample link's pool image (400 MB, `POOL_BYTES`) | 1.11 | `[doc]` {dn2mk2-1121} {dn2-rift-1121} |
| `0x6d0000` | `0x6d0002` | dn2mk2 / RIFT | per-project sample pools: superblock `DN2J`, two copies | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6d0100` | `0x6e0300` | dn2mk2 / RIFT | per-project sample pools: 129 lists (128 projects and the legacy list) x 2 copies x 256 sectors (`DN2K`) | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6e0400` | `0x6e0500` | dn2mk2 (v0.61) / RIFT (v0.14) | microtuning: one record per project, two copies (`DN2T`); ERASE MOD DATA does not clear it yet | 1.11 | `[doc]` {dn2mk2-1121} {dn2-rift-1121} |
| `0x6e0500` | ? | dn2mk2 (v0.69) | PERFORM macros, one record per project, two copies with a check word; ERASE PROJECT does not clear them; end not stated | 1.11 | `[doc]` {dn2mk2-1122} |
| `0x6e0600` | `0x6ee600` | dn2mk2 (v0.65) | PROJECT RAM banks B..D, lists of projects 0..63, 2 copies x 464 sectors (`DN2B`, header last) | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6f0000` | `0x6f0701` | dn2mk2 (v0.45) | +Drive library extension, entries 2,048..16,383 (`DN2X`); RIFT's map does not list it | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6f0800` | `0x6ff000` | dn2mk2 (v0.65) | PROJECT RAM banks B..D, lists of projects 64..127 | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6ff000` | `0x6ff001` | dn2mk2 / RIFT | the mod's settings sector (`DN2S`; bit 0 DIRECT JUMP, bit 1 AUTO-PREVIEW since v0.80) | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x6ff800` | `0x6ff805` | dn2mk2 (v0.43) | +Drive library folders 64..127 | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x700000` | ? | dn2mk2 / RIFT | +Drive library to the device's end: superblock `DN2L`, index, folders, sample frames | 1.11 | `[doc]` {dn2mk2-1121} |
| `0x7fe000` | `0x7ff000` | TELOS 0.4 | the mod store (2 MB), below `0x800000` against rule A24 (O55) | 1.12 | `[doc]` {telos-1202} |
| `0x7ff000` | ? | TELOS 0.4 | one project-list sector each | 1.12 | `[doc]` {telos-1202} |
| `0x7ff000` | `0x7ff002` | macro-mode (digi_macro) | two copies of its setup; TELOS uses the same start (O60) | 1.12 | `[emu]` {digi-macro-1228} |
| `0x700000` | `0x702000` | Voyce | its sound store: two header copies, four parts; dn2mk2 and RIFT start their library here (O61) | 1.11 | `[hw]` {voyce-1228} |
| `0x40000` | `0x50000` | stock | the two power-fail banks of the working-project image (A at `0x40000`, B at `0x48000`; `COKi` header), inside the stock area above | 1.11 | `[doc]` {dn2mk2-1203} |
| `0x4d8000` | `0x5d8000` | Multitone | root `MTRO`, 64 parts of `0x4000` sectors (slot headers, kernel records, header log `MTHL` at `0x4d80e0`), inside what the 1.11 notes call the factory buffer (O56) | 1.12 | `[doc]` {multitone-1204} |
| `0x5d8000` | `0x5ee800` | Multitone shared cells (`DN2W`) | shared data records of guests | 1.12 | `[doc]` {multitone-1204} |
| `0x5ee800` | `0x600000` | Wishes | stock 1.12 DSP program copy at `0x5ee800-0x5ef000`, settings `WSET` at `0x5ffd00` | 1.12 | `[doc]` {dn2-wishes-1204} {multitone-1204} |

Free in dn2mk2 v0.65's map: `0x6C8001-0x6CFFFF`, `0x6D0002-0x6D00FF`, `0x6E0300-0x6E03FF`, `0x6E0500-0x6E05FF` (taken by PERFORM in v0.69),
`0x6EE600-0x6EFFFF`, `0x6F0701-0x6F07FF`; the gap `0x5D8000-0x5FFFFF` is left alone by both mods. Multitone and Wishes (OS 1.12, separate firmwares) now use `0x5D8000-0x5FFFFF`.

## Digitakt II flash cave (`digitakt-2`)

From the six-project comparison of 2026-11-02 in [`common/memory-maps.md`](common/memory-maps.md) (task T21). The cave
is the last 2,108 flashed bytes below the reset clear, the most contested 2 KB on the unit: five users fit only
because each checked the bytes the others left.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x403117c4` | `0x40312000` | digikit patchkit | `flash_cave`: the last 2,108 flashed bytes below the clear, home of its reset loader and shared by the rows below | 1.17 | `[hw]` {digikit-f01} |
| `0x403117c4` | `0x40311fb2` | Deja Vu | payload | 1.17 | `[hw]` {dt2-aio-src} |
| `0x40311fb4` | `0x40311fd0` | 70b185 (private) | 28 bytes between Deja Vu's payload and its latches | 1.17 | `[hw]` {own-dt2-notes} |
| `0x40311fe4` | `0x40311ff4` | Deja Vu | run-time latches | 1.17 | `[hw]` {dt2-aio-src} |
| `0x40311c92` | ? | All-in-One (digitakt-ii-research) | its loader, copied within the cave | 1.17 | `[doc]` {dt2-aio-src} |
| `0x40311944` | `0x40311ac4` | dt2-machine-lab | control tables | 1.16 | `[doc]` {dt2-lab-cpu} |
| `0x40311b80` | `0x40312000` | dt2-machine-lab | Plaits rows and code | 1.16 | `[doc]` {dt2-lab-cpu} |

## Digitakt II ColdFire RAM (`digitakt-2`)

The reset copies `0x40312000-0x4031ff60` to SRAM and clears `0x40312000-0x47e28470`; stock's DSP buffers are
`0x47e30000-0x47e7ae80` in the cached view. Same comparison as above.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x40312000` | `0x47e28470` | stock | cleared at reset | 1.17 | `[doc]` {elekloader-dt2-profile} |
| `0x44f39c40` | `0x46f39c40` | stock | 32 MiB buddy heap (descriptor `0x402b45ac`); about 5.2 MiB used at rest in the emulator; digikit takes its arena and system package (about 832 KiB) from here at boot (heap on every device since 2026-12-04; the switch is removed {digikit-1205}) | 1.17 | `[emu]` {digikit-1129} {digikit-1130} |
| `0x44f39c40` | `0x46f39c40` | digikit | inside the stock heap: the module arena (2 MiB since January 2027, 512 KiB before) and the system-package block, each claimed once at boot from the firmware's allocator with 16-byte guard lines and never freed; the addresses are what the allocator gives (read `DKRT_MEM`); a NULL claim boots core-only | 1.17 | `[doc]` {digikit-1130} |
| `0x46f39c40` | `0x47e28470` | stock | sample-loader state after the heap (15.7 MB, a 14,745,600 B block at `0x46f63ed0`); mostly untouched at idle but used by the loader, not free | 1.17 | `[doc]` {digikit-1129} |
| `0x43f54ca4` | `0x44d2e2ac` | stock | ProjectCache slot B (14,521,864 B, end is our sum); 0.1 % touched at idle, but a stock double buffer, not free | 1.17 | `[emu]` {digikit-1129} |
| `0x47e30000` | `0x47e7ae80` | stock | DSP buffers (reached through the uncached alias) | 1.17 | `[doc]` {elekloader-dt2-profile} |
| `0x47e8b000` | `0x47fe0000` | digikit | `cf.expansion`: modules (1.33 MiB of unreferenced RAM above the DSP buffers); the `device` patch set uses 1,345,464 B of it, 51,272 B left (2026-11-29) | both | `[doc]` {digikit-patching} {digikit-1129} |
| `0x47e8b000` | ? | All-in-One (digitakt-ii-research) | zoom and Musical WAVE code | 1.17 | `[doc]` {dt2-aio-src} |
| `0x47e91000` | ? | All-in-One (digitakt-ii-research) | One-Shot Zoom V11 code | 1.17 | `[doc]` {dt2-aio-src} |
| `0x47e8b000` | `0x47e9b000` | dt2-machine-lab | opt-in 64 KiB | 1.16 | `[doc]` {dt2-lab-cpu} |
| `0x47e8b000` | `0x47fe0000` | dt2-machine-lab (Sketch OS 1.17) | placed by digikit inside `cf.expansion`; exact range not published | 1.17 | `[doc]` {dt2-lab-sketch} |
| `0x47f00000` | `0x47f40000` | elekloader | core-dt2 and every elekloader mod (digitakt2-perform's among them) | 1.17 | `[doc]` {elekloader-dt2-profile} {dt2-perform} |
| `0x47fe0000` | `0x47fe1000` | digikit | keep area: crash and hang records that survive a soft reset | both | `[doc]` {digikit-f46} |
| `0x406658c0` | `0x4066d8c0` | stock | 32 KiB scratch of the +Drive close (firmware-owned) | 1.17 | `[doc]` {digikit-f124} |
| `0x4066d8c0` | `0x406758c0` | stock / digikit | the firmware's 32 KiB close-hash scratch; digikit's core/plusdrive-write borrows it while it holds the filesystem mutex | 1.17 | `[doc]` {digikit-f124} |
| `0x80003362` | `0x80003c42` | stock | per-track parameter targets, 71 int16 a track, 16 tracks (end is our sum) | 1.17 | `[emu]` {modwerk-1127} |
| `0x80000200` | `0x80000a00` | stock | USB transfer descriptor pool, 32 descriptors of 64 B (free head at `0x40965b1c`); not for mods | 1.17 | `[doc]` {modwerk-1128} |
| `0x4fe3c000` | ? | stock | USB ring (uncached view) | 1.17 | `[doc]` {modwerk-1128} |
| `0x47db406c` | ? | stock | USB MIDI mutex | 1.17 | `[doc]` {modwerk-1128} |
| `0x47e80000` | `0x47f00000` | TELOS 0.4 | link staging (512 KB) during the boot link; overlaps digikit's `cf.expansion` (separate firmware) | 1.17 | `[doc]` {telos-1202} |
| `0x47f40000` | `0x47fe0000` | TELOS 0.4 | link heap (640 KB); overlaps digikit's `cf.expansion` (separate firmware) | 1.17 | `[doc]` {telos-1202} |
| `0x47fd8000` | `0x47fddeb0` | Digitakt II QoL (digitakt-ii-research) | QoL runtime (24,240 B), top of digikit's `cf.expansion` | 1.17 | `[doc]` {dt2-qol-1204} |
| `0x47fdf400` | `0x47fe0000` | Digitakt II QoL (digitakt-ii-research) | grid block | 1.17 | `[doc]` {dt2-qol-1204} |
| `0x47e8b000` | `0x47fe0000` | digimod | its mods' segments: Plaits UI `0x47ea0000`, Musical WAVE `0x47ec0000`, One-Shot Zoom `0x47ec1000`, System Load `0x47ec2000`, Polyphony `0x47f00000`, a voices word at `0x47fdfff8`; the range digikit and elekloader use | 1.16 | `[doc]` {digimod-s0102} |
| `0x47ea0000` | ? | digitakt-ii-research | All-in-One source checkpoint: Plaits UI; panel graphics at `0x47eb0000`, DV/Zoom code at `0x47ec0000` | 1.17 | `[doc]` {digitakt-ii-research-s0102} |

## Digitakt II SHARC L2 (`digitakt-2`)

Stock loads up to `0x2001ab7c`; `0x200fa000-0x200fdfff` is referenced by stock.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x2001ab7c` | `0x200fa000` | digikit | L2 offered to modules | both | `[doc]` {digikit-f100} |
| `0x20020000` | `0x200fa000` | 70b185 (private) | linked range; data kept at or below `0x200f5a74`, because going past it gave clicks and leaks into the delay on a unit | 1.17 | `[hw]` {own-dt2-notes} |
| `0x20080000` | ? | dt2-machine-lab | Plaits code | 1.16 | `[doc]` {dt2-lab-capicola} |
| `0x200a0000` | ? | dt2-machine-lab | Capicola cold code | 1.16 | `[doc]` {dt2-lab-capicola} |
| `0x200e0000` | `0x200e8000` | dt2-machine-lab | voice state | 1.16 | `[doc]` {dt2-lab-capicola} |
| `0x200c0100` | `0x200c3000` | Modwerk Digitakt II base | added-machine selector table, player and frame slots, view state | 1.17 | `[doc]` {modwerk-1127} |
| `0x200c3000` | `0x200c4800` | Modwerk Digitakt II base (proposed) | effect-slot and filter dispatchers (designs approved, no code yet) | 1.17 | `[doc]` {modwerk-1127} |
| `0x200d0000` | ? | Modwerk machine modules | machine player code and state | 1.17 | `[doc]` {modwerk-1127} |

## Model:Cycles SDRAM payload area (`model-cycles`)

The area where Model:Cycles mods place added machines; the Syntakt engine ports and MACRO use the same area (see [`devices/model-cycles-samples.md`](devices/model-cycles-samples.md)).

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x43000000` | `0x43003eb0` | model27 | SOLID machine when it is the only added machine (13,216 B code + 2,832 B variables; end is our sum; release 0.64 grows SOLID's image part to 20,512 B, so the end moves) | 1.13 | `[doc]` {model27-solid} {model27-perform} |
| `0x43009680` | ? | model27 | SOLID as machine 7, beside SAMPLE | 1.13 | `[doc]` {model27-solid} |
| `0x43000000` | ? | model27 | CHIPS code when it is the only added machine (image payload 15,776 B, code 7,846 B, tables about 2 KB) | 1.13 | `[doc]` {model27-chips} |
| `0x43036000` | `0x430363e0` | model27 | CHIPS variables when it is the only added machine (992 B for six voices; end is our sum) | 1.13 | `[doc]` {model27-chips} |
| `0x43000000` | `0x43002162` | model27 | MAXSAW code when it is the only added machine (8,546 B in release 0.69; end is our sum; image payload 16,468 B) | 1.13 | `[doc]` {model27-maxsaw} |
| `0x43000000` | `0x43033000` | model27 | code window for added machines and the builder's parts (204 KiB, `gs.STUBS`); the registrar's part follows | 1.13 | `[doc]` {model27-1118} |
| `0x43000000` | `0x43004aea` | model27 | TERRA code when it is the only added machine (19,178 B) | 1.13 | `[doc]` {model27-1118} |
| `0x43036000` | `0x43042780` | model27 | TERRA far table (50,688 B of Plaits wavetable data) and variables, 51,072 B, when it is the only added machine | 1.13 | `[emu]` {model27-1118} |
| `0x43000000` | `0x43176c58` | model27 | the whole payload with every offered card and TERRA (release 0.72) | 1.13 | `[doc]` {model27-1118} |
| `0x43400000` | ? | model27 | CHORD Tables' RAM claim | 1.13 | `[doc]` {model27-1118} |
| `0x43800000` | ? | model27 | SAMPLE's (Cycles One-Shot) sample pool | 1.13 | `[doc]` {model27-1118} |
| `0x43036000` | `0x43036344` | model27 | MAXSAW variables when it is the only added machine (836 B, among them 92 B of state a track and a 128-byte shared buffer; end is our sum) | 1.13 | `[doc]` {model27-maxsaw} |
| `0x43000000` | `0x43000d4e` | model27 | VOSIM code when it is the only added machine (3,406 B, release 0.75) | 1.13 | `[emu]` {model27-1119} |
| `0x43036000` | `0x43038170` | model27 | VOSIM far table (8,224 B) and variables, 8,560 B, when it is the only added machine | 1.13 | `[emu]` {model27-1119} |
| `0x43000000` | `0x43178a84` | model27 | the whole payload with every offered card and VOSIM (release 0.75; replaces the 0.72 end `0x43176c58`) | 1.13 | `[doc]` {model27-1119} |
| `0x46000000` | ? | Modwerk (Model:Cycles development bases) | RAM-boot mailbox at `0x46000000`, the uploaded container from `0x46000040`; written only at a RAM boot, read once at the next soft reset | 1.13 | `[hw]` {modwerk-1126} |
| `0x47E00000` | `0x47E40000` | Modwerk (Model:Cycles base on core-mc 0.3) | the 256 KiB core and mod area: release base 646706ff takes 38,214 B `.run` and 115,796 B `.bss`, 96 KB of it the 64 KiB module pool and the upload staging (a development base 42,258 / 116,596 B) | 1.13 | `[hw]` {modwerk-1126} |
| `0x42800000` | ? | Modded Cycles Techno Edition | SMP's inode buffer | 1.13 | `[doc]` {mcte-1202} |
| `0x42900000` | `0x42960000` | Modded Cycles Techno Edition | ATMOS plate lines, 64 KiB per track (`+ track×0x10000`), cleared over 8 blocks when picked (end is our sum) | 1.13 | `[doc]` {mcte-1202} |
| `0x44080000` | `0x440b0000` | Modded Cycles Techno Edition | RUMBL delay lines, 32 KiB per track (`+ track×0x8000`), in the Model:Samples sample zone the Cycles OS does not use (end is our sum) | 1.13 | `[doc]` {mcte-1202} |

## Digitone mk1 DDR (`digitone`)

The ranges the imported Digitone mk1 modules in Modwerk declare for their bulk buffers (each module's README), and
the elekloader core's own use. Not checked on a unit by Modwerk.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x43ec0000` | `0x44000000` | elekloader core-dn1 5.x | the 1.25 MB area shared by every mod's code and data | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x44000000` | `0x45b00000` | DigiSwarm 0.2.0 | effect bulk buffer, 27 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x44200000` | ? | elekloader core-dn1 5.4 (`core_stock_info`) | copy of the OS image made before the OS runs; inside DigiSwarm's range (O53) | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x45b00000` | `0x46200000` | DigiPrism 0.2.0 | effect bulk buffer, 7 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x46200000` | `0x47300000` | DigiHoard 0.2.0 | effect bulk buffer, 17 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x47300000` | `0x47700000` | DigiTide 0.2.0 | effect bulk buffer, 4 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x47700000` | `0x47900000` | DigiReel 0.2.0 | effect bulk buffer, 2 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x47b00000` | `0x47be0000` | DigiTriad 0.2.0 | effect bulk buffer, 0.9 MB | 1.43/1.44 | `[doc]` {modwerk-1128} |
| `0x47bc0000` | `0x47be0000` | elekloader (Digitakt mk1 build for Taktone, core 4.0+) | the linker's mods' area, 128 KB, kept below Taktone's payload | DT1 1.53/1.54 on a DN1 (Taktone) | `[doc]` {elekloader-1209} |
| `0x47be0000` | ? | Taktone | converter payload, about 1.2 KB (placed past the build's RAM instead when that ends higher) | DT1 1.53/1.54 on a DN1 (Taktone) | `[doc]` {elekloader-1209} |
| `0x47900000` | `0x47B00000` | DigiHalo | reverb buffers, cleared in the first ticks after power-up | 1.43/1.44 | `[doc]` {digihalo-s0102} |

## Digitakt mk1 DDR (`digitakt`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x42380000` | `0x42480000` | MASHUP | borrowed from the recorder's buffer (from `0x4237ef90`) | 1.54 | `[emu]` {mashup-digitakt-s0102} |
| `0x431b8000` | `0x43580000` | taktone-scenes | its memory; Monomachine Voices takes the range from `0x43580000` on | 1.53/1.54 | `[doc]` {elektron-mods-water-feature-s0102} |

## Digitakt mk1 SRAM (`digitakt`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x80009a80` | `0x8000bf40` | stock (Overbridge mode) / USB MULTI | stock's USB buffer area, used only in Overbridge mode; USB MULTI keeps its 12-channel packets there in USB AUDIO/MIDI mode | 1.54 | `[doc]` {usbmulti-1225} |

## Octatrack DSP X memory (`octatrack`)

DSP56300 X-memory words, written `$xxxx` in the projects' notes.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x7c00` | `0x7c4c` | aCiDtRacK OCTA303 SEAM | 303 state (X words); the README calls X `$7a92-$7fff` stock-unreferenced (O50) | 1.40C | `[doc]` {acidtrack-1125} |
| `0x2840` | `0x2841` | octabam / Modwerk | core-1 load counter | 1.40C | `[doc]` {modwerk-analogbd} |
| `0x2841` | `0x3201` | Modwerk (Analog BD 0.1.7) | 909 tables and voices | 1.40C | `[doc]` {modwerk-analogbd} |
| `0x2900` | `0x3d55` | octabam (DLCOPY) | demand-loader staging; doorbell word at `0x2900` = `0xa55a` (overlaps Analog BD's range above in a different build) | 1.40C | `[doc]` {octabam-1115} |
| `0x3dc0` | `0x3e3f` | octabam (DLCOPY) | guard state words and base cells | 1.40C | `[doc]` {octabam-1115} |
| `0x3f00` | `0x3f4f` | octabam (DLCOPY) | stub tables | 1.40C | `[doc]` {octabam-1115} |
| `0x3fd0` | `0x3fea` | octabam (DLCOPY) | reverb trampoline words, guard scratch, the copier's saved b | 1.40C | `[doc]` {octabam-1115} |
| `0x28f0` | `0x28f4` | elekloader (dspload-ot 0.2) | core 1's kept registers for the copier | 1.40C | `[emu]` {elekloader-1117} |
| `0x2900` | `0x2db2` | elekloader (dspload-ot 0.2) | core 1's staging for run-time DSP code; doorbell `0xa55a` at `0x2900` (the same layout as octabam's DLCOPY, so the two cannot share a build) | 1.40C | `[emu]` {elekloader-1117} |
| `0x33da3` | `0x34000` | elekloader (dspload-ot 0.2; TELOS card mods) | shared window (P/X/Y aliased): four slot pairs at `0x33da3`, code gap `P:0x33dab..0x33fff` (597 words); a reverb past its default knobs can reach it | 1.40C | `[emu]` {elekloader-1117} |
| `0x33f36` | `0x34000` | octabam | reverb guard body and SIDECHAIN_COMPRESSOR hook stubs (end at `0x33ffe` since 2026-11-23, {octabam-1123}), inside the same gap; the next words belong to the FX2 slot at `0x34000` that DARK REV fills; the other free gap is `0x37da3..0x37eff` (I188) | 1.40C | `[hw]` {octabam-1122} |
| `0x37f60` | `0x37f6f` | octabam (KEYBUS) | per-track key words, rewritten every block: peak at `+0..7`, mean square at `+8..15` (CHARACTER KEY and VCA160 read them; VOID no longer does since 2026-12-02, {octabam-1203}); no stock writer per octabam's ledger | 1.40C | `[doc]` {octabam-1123} |
| `0x33dcb` | `0x33e55` | octabam (DLCOPY) | the demand-loader copier in the shared window (138 words; `0x33dc3..0x33e4d` in `test/dlspike`) | 1.40C | `[doc]` {octabam-1123} |
| `0x33e55` | `0x33e70` | octabam (KEYBUS) | KEYBUS's tap code, 27 words, one copy for both payloads (`octabam`, `octabam-verbs`); the loader stub `window_loader` follows at `0x33e70` | 1.40C | `[doc]` {octabam-1123} |
| `0x7b04` | `0x7bfc` | KYOTI BLACKPYRAMIDS_303 (V1.8BC) | the 303 voice's X run 1, inside SPRING REV's five X records (both payloads); voice Y `$7a5..$feb`, SIDE-CHAIN Y `$7df0..$7fff` | 1.40C | `[doc]` {kyoti-1120} |
| `0x7c00` | `0x7d00` | octabam (OCTA303 SEAM, test remix only) | per-voice state and control blocks, four blocks of 64 words; wider than aCiDtRacK's own SEAM row above, same basis (O50) | 1.40C | `[doc]` {octabam-1128} |
| `0x4840` | ? | octabam (OCTA303 SEAM and other modules' tables) | the stock DJ EQ curve bank, reused for 2,755 words of SEAM tables in remixes that leave DJ EQ out | 1.40C | `[doc]` {octabam-1128} |
| `0x0207` | `0x0208` | stock | the frame's host bank base (`$2000` or `$4000`) on each core; Modwerk's stream blocks are offsets from it | 1.40C | `[doc]` {modwerk-1130} |
| `0x7fb0` | `0x7ff0` | Modwerk base 0.8.4 | a record per FX slot for program areas and stream blocks, 4 words a slot (16 slots); inside the range aCiDtRacK calls stock-unreferenced (O50) | 1.40C | `[doc]` {modwerk-1130} |
| `0x7a92` | `0x7b92` | Modwerk base | FX dispatch tables (128 ids) | 1.40C | `[doc]` {modwerk-1203} |
| `0x7c04` | `0x7cfc` | BLACKPYRAMIDS_303 (Modwerk-base form, WIP) | X block; overlaps octabam's OCTA303 SEAM row (O50) | 1.40C | `[doc]` {modwerk-1203} |

## Octatrack ColdFire DDR (`octatrack`)

The sample arena (6,144-byte pages, 14,602 of them) starts at `0x40a955e0`; DRAM units take its first pages, and the
MEMORY page does not show the loss.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x4ec98000` | `0x4ecb8000` | stock | USB mass-storage host-write banks (2 x 64 KB, picked by `0x460bb3c0 & 1`) | 1.40C | `[doc]` {octabam-1125} |
| `0x4ecb8000` | ? | stock | USB mass-storage READ staging buffer; contains stock's unused USB-MIDI packet (`0x4ecc8000`) and receive (`0x4ecc9000`) buffers, so a mod that brings those into use corrupts DISK MODE reads (I203) | 1.40C | `[doc]` {octabam-1125} |
| `0x40a955e0` | `0x40aa5de0` | KYOTI | KYOTI V1.8: RELOAD_FROM_PROJECT and DIRECT JUMP DRAM units, 11 arena pages (end is our sum) | 1.40C | `[doc]` {kyoti-1117} |
| `0x40a955e0` | `0x41498de0` | KYOTI | KYOTI V1.8C and the CLYPS image: Clyps and DIRECT JUMP code (32,496 B) plus Clyps' buffers (every bank's originals, temp saves, Part shadow), 1,709 arena pages (end is our sum) | 1.40C | `[doc]` {kyoti-1117} {kyoti-clyps-scope} |
| `0x40a955e0` | `0x414aade0` | KYOTI | KYOTI V1.8BC: DIRECT JUMP (4,012 B at `0x40a955e0`), the BLACKPYRAMIDS_303 runtime (46,268 B from `0x40a9658c`), then Clyps and its buffers, 1,721 arena pages (end is our sum) | 1.40C | `[doc]` {kyoti-1120} |
| `0x40a955e0` | `0x40aa75e0` | KYOTI | KYOTI V1.8 final promoted 2026-11-25: RELOAD_FROM_PROJECT and DIRECT JUMP with VARISPEED's UI code and EMPTY_PATTERN_LED_FIX in DRAM, 12 arena pages (72 KB; end is our sum) | 1.40C | `[doc]` {kyoti-1126} |
| `0x40a955e0` | `0x4149bde0` | KYOTI | KYOTI V1.8C final promoted 2026-11-25 (Clyps CL47c, a select box per track and pattern): 1,711 arena pages; the CLYPS image 1,710 (end `0x4149a5e0`); ends are our sums | 1.40C | `[doc]` {kyoti-1126} |
| `0x40a955e0` | `0x414adde0` | KYOTI | KYOTI V1.8BC final promoted 2026-11-25 (= the flashed test image, all unit tests passed): DIRECT JUMP, the BLACKPYRAMIDS_303 runtime and Clyps, 1,723 arena pages (end is our sum) | 1.40C | `[doc]` {kyoti-1126} |
| `0x40a955e0` | `0x40a96de0` | KYOTI | VARISPEED_EMUS VEM11 feature image: the guard's UI-task code and the bug fixes' DRAM pieces, one arena page (end is our sum) | 1.40C | `[doc]` {kyoti-1120} |
| `0x40a955e0` | `0x40a985e0` | KYOTI | VARISPEED_EMUS final promoted 2026-11-20 (`140C_VEM11`, mainos `f3b08c79…`): its UI-task code, PART_CHANGE_CARRYOVER_FIX and the 318 B EMPTY_PATTERN_LED_FIX predicate (at `0x40a963b0` in RC1), two arena pages (end is our sum) | 1.40C | `[doc]` {octatrack-kyoti-fw-1121} |
| `0x40a955e0` | `0x414c15e0` | KYOTI | KYOTI V1.8C and CLYPS finals 2026-12-01 (Clyps 2): 1,736 arena pages (end from the image's literal) | 1.40C | `[doc]` {kyoti-1202} |
| `0x40a955e0` | `0x414d4de0` | KYOTI | KYOTI V1.8BC final 2026-12-01 (Clyps 2): 1,749 arena pages; flashed on an MKI | 1.40C | `[hw]` {kyoti-1202} |
| `0x46c938c4` | ? | stock | track recorder records, 44 B per recorder id | 1.40C | `[emu]` {modwerk-1127} |
| `0x40a9d850` | ? | Modwerk base 0.8.2 | controller write lease (was `0x40a9d794`/`0x40a9d7b0` in 0.8.1) | 1.40C | `[doc]` {modwerk-1127} |
| `0x40a955e0` | `0x40a9e8b0` | octabam SCOPE (as Modwerk's Scope draft reads it) | SCOPE's unit, 37,584 B (end is our sum) | 1.40C | `[emu]` {modwerk-1127} |
| `0x46c95000` | ? | stock | USB transfer descriptor pool; slots 4-15 carry the mass-storage replies, and stock's ring reset never clears slot 15 (I241, I295, SB56); octabam addresses the same pool through its uncached alias `0x4ec95000`; not for mods | 1.40C | `[hw]` {modwerk-1128} {octabam-1205} |
| `0x80006924` | `0x80007874` | stock | SRAM: the timestretch task's work area (priority 1, entry `0x40098a5c`); its splice search refills it with audio while tracks play, so no mod state there (MUTE_MODES moved a byte out of `0x80006c66`) | 1.40C | `[doc]` {octabam-1204} |
| `0x4127fc30` | `0x41495fc8` | OType | DRAM block of 2,187,688 B in its example placement, code at `0x40a955e0`; end is our sum | 1.40C | `[doc]` {otype-s0102} |

## Octatrack battery RAM (`octatrack`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x100ff800` | `0x100ff900` | Modwerk | crash record (end: where the next record starts) | 1.40C | `[doc]` {modwerk-ot-driving} |
| `0x100ff900` | `0x100ffb30` | Modwerk | DSP stall record | 1.40C | `[doc]` {modwerk-ot-driving} |
| `0x100ffb30` | ? | Modwerk | timings of the 128 frames before a stall | 1.40C | `[doc]` {modwerk-ot-driving} |
| `0x100f85a0` | ? | Modwerk Kits / octabam KITS | Kits' battery record (`KCS1`, RESID); same address in octabam | 1.40C | `[hw]` {modwerk-ot-kits} |
| `0x100f859c` | `0x100f85a0` | octabam CHORDS | the flag 'MIDI trig mode is CHORDS', restored at the first display tick; stock writes `0x100f8598` next to it (width unknown) | 1.40C | `[hw]` {octabam-1202} |
| `0x100f9710` | ? | Modwerk base 0.8 | `MWLR` stall-lateness record (late frame entries before a stall) | 1.40C | `[doc]` {modwerk-1124} |
| `0x100f9800` | `0x100fbf00` | Modwerk MIDI Scenes | current bank's packed MIDI scene locks (`SCS2`, 9,984 B) | 1.40C | `[hw]` {modwerk-ot-midiscenes} |
| `0x100f8600` | `0x100fbdc0` | octabam PLOCKS P2 | current bank's page-2 locks (`P2NV`, 4,752 locks, 14,272 B; was to `0x100fbdf0` before 2026-11-17) | 1.40C | `[doc]` {octabam-1118} |
| `0x100fbdc0` | `0x100fbdf0` | octabam PATTERN MUTE | current bank's PATTERN-layer mutes (`PMCS`, 48 B, since 2026-11-17) | 1.40C | `[doc]` {octabam-pmute-1118} |
| `0x100f85e8` | `0x100f85f0` | octabam TRACK TRIG MODE | each audio track's trig mode (8 B, one per track) | 1.40C | `[hw]` {octabam-1120} |
| `0x100f8598` | ? | stock | written 1 when stock's TRACK PASTE marks a Part edited (width not given) | 1.40C | `[emu]` {kyoti-1120} |
| `0x100ffe00` | `0x100fff00` | octabam KITS | ASSIGN (256 B); stock references nothing in `0x100f859c..0x100fff00` per octabam | 1.40C | `[doc]` {octabam-1118} |
| `0x100b14dd` | `0x100b14de` | octabam PATTERN MUTE | bit 0 = layer (mirror of `0x80000011`, unused by stock) | 1.40C | `[emu]` {octabam-pmute-1118} |
| `0x100fbdf0` | `0x100ffe00` | octabam MIDI SCENES | power-cycle copy of the MIDI scene locks (16,400 B; per Modwerk's notes, under Modwerk's own records) | 1.40C | `[doc]` {modwerk-ot-midiscenes} |
| `0x100fbf00` | ? | Modwerk Kits | Kits' pattern assignments (ASSIGN), moved from octabam's `0x100ffe00` | 1.40C | `[doc]` {modwerk-ot-kits} |
| `0x10000000` | `0x100c0000` | AERIA OS (own OS, replaces stock) | 8 projects of `0x18000` bytes each; stock's battery data is overwritten while AERIA runs, so back it up before switching | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100c0000` | ? | AERIA OS | sequence | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100cc400` | ? | AERIA OS | MIDI tracks | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100e0000` | ? | AERIA OS | UI state and scenes | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100f9000` | ? | AERIA OS | bring-up logs | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100fba00` | ? | AERIA OS | loaded-sample list | AERIA 0.9.5 | `[doc]` {aeria-1120} |
| `0x100ffd40` | ? | Modwerk base 0.7.3+ | machine map (each machine's module and name); covers octabam KITS' ASSIGN at `0x100ffe00` | 1.40C | `[doc]` {modwerk-1117} |
| `0x100f8f10` | `0x100f8f20` | Modwerk Songbook (draft) | book state (README: 16 B; TESTING mentions a 20-byte record); Modwerk calls `0x100f8f06-0x100f8ffc` free, but it lies inside octabam PLOCKS P2 (O49) | 1.40C | `[doc]` {modwerk-1125} |
| `0x100fc000` | ? | Modwerk base | diagnostic incident log (`diaglog`: start, base, set, `shed` and other incidents); size not published | 1.40C | `[emu]` {modwerk-1120} |
| `0x100d38f0` | ? | stock | track recorder control records, 1,096 B per recorder id; stock rewrites six fields about 1.5 times a frame while a track records | 1.40C | `[emu]` {modwerk-1127} |
| `0x800000dc` | `0x800000e0` | KYOTI MUTE_MODES 0.2.5 | MUTE MODE word (0 = OT) in a free PERSONALIZE word; the boot battery restore is widened from `0x64` to `0x70` bytes at `0x4001f322` | 1.40C | `[hw]` {kyoti-1203} |
| `0x100b14ec` | `0x100b14ee` | Octatrick | SCALE and GLIDE settings, in padding `0x100b14e2`-`0x100b14f0` | 1.40C | `[emu]` {octa-panel-s0102} |
| `0x100f85f0` | `0x100f8600` | MOCKTRON | settings | 1.40C | `[doc]` {octatrack-mocktron-s0102} |
| `0x100f8600` | `0x100f8f07` | Octaplay | play modes; the range octabam PLOCKS P2 uses | 1.40C | `[doc]` {octaplay-s0102} |
| `0x100fff38` | `0x100fff3c` | PassOS | STOP guard setting (live copy at `0x800000a8`) | 1.40C | `[doc]` {passos-s0102} |

## Analog Four MK1 DDR (`analog-four-keys`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x46803000` | `0x46810000` | hugz202's A4 MK1 mods | mod state, between the FX delay buffers; uncached | 1.56 | `[hw]` {a4-mk1-mods-s0102} |
| `0x4680e000` | `0x4680e100` | a4mk1-mpe | MPE state; ARP locks from `0x4680e200`. Inside hugz202's range | 1.56 | `[doc]` {a4mk1-mpe-s0102} |

## Analog Four MKII DDR (`analog-four-keys`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x45650000` | `0x47c00000` | elekloader (core-a4mk2 0.6+) | mods' area: flashed mods' code and `.bss`, then the +Drive area from the build's RAM end (4 KB aligned) to the top; no `resources.regions` for +Drive mods | 1.56 | `[doc]` {elekloader-core-a4} {elekloader-1118} |
| `0x47be0000` | `0x47c00000` | elekloader (core-a4 0.5 and older) | the old 128 KB mods' area | 1.56 | `[doc]` {elekloader-core-a4} |

## Analog Four MKII eMMC (`analog-four-keys`)

Not RAM: byte offsets on the Analog Four MKII's eMMC, OS 1.56, from elekloader's documentation. The stock rows are a
static reading of every read, write and trim found in the stock OS {iced-cream-behaviour-1228} (not independently checked). **A range without a
stock row means "no stock use found", not "free":** nothing was read back from a unit, and mods may use it. No stock use
was found from `0x20000000` up; the Analog Four has no sample file system there, unlike the Rytm.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x00000000` | `0x00000200` | stock | card header | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x00100000` | `0x00100400` | stock | sound table | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x00200000` | `0x00600000` | stock | sound library, 4,096 slots of 1 KiB | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x0f400000` | `0x0f5f8000` | stock | unsaved working state, copy A | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x0f800000` | `0x0f9f8000` | stock | unsaved working state, copy B | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x10000000` | `0x20000000` | stock | projects 1-128, 2 MiB each | 1.56 | `[doc]` {iced-cream-behaviour-1228} |
| `0x30000000` | `0x351c2000` | elekloader (core-a4mk2 0.15) | cold blobs: 130 areas of the Rytm's layout, above the project slots' extension records | 1.56 | `[doc]` {elekloader-1214} |

## Analog Rytm MKI DDR (`analog-rytm`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x47be0000` | `0x47c00000` | elekloader | mods' area reserved by the MKI profile; no core uses it yet (a canary read back unchanged on a unit) | 1.74 | `[hw]` {elekloader-ar1} |
| `0x47b00000` | `0x47f00000` | Modwerk (MW02 canary) | test fill address ^ 0xC0DEF00D, never written by stock with sample memory full, locks, play and save | 1.74 | `[hw]` {modwerk-rytm-1118} |
| `0x47be0000` | `0x47c00000` | Modwerk (MKI base, core-ar2 0.7 at MKI addresses) | module area, the same range as elekloader's MKI profile | 1.74 | `[hw]` {modwerk-rytm-1118} |

## Analog Rytm MKII DDR and SRAM (`analog-rytm`)

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x47be0000` | `0x47c00000` | elekloader (core-ar2) / Modwerk / Sidecar | the shared 128 KiB mod area (Sidecar's rui_key at `0x47bedd14` lies inside) | 1.74 | `[hw]` {modwerk-rytm-link} {sidecar-mods-1116} |
| `0x47bfffbc` | `0x47c00000` | Modwerk development link | RAM-boot diagnostics in the top 68 B of the mod area (the top 8 B are reset marks); development bases built before 2026-11-17 only (later bases use `0x47feffbc`, {modwerk-rytm-1118}); nothing checks that a set leaves these bytes free | 1.74 | `[hw]` {modwerk-rytm-link} |
| `0x403c8b00` | `0x403c8b20` | Modwerk development link | RAM-boot mailbox written over the header of stock's upload buffer just before the software reset (transient) | 1.74 | `[hw]` {modwerk-rytm-link} |
| `0x405c8e84` | ? | rytm2_mods ctrl-in-perf 1.0 | PERF DEST setting (tag `CIPF`) in the power-fail image's 140-byte gap | 1.73, 1.74 | `[hw]` {rytm2-mods-1201} |
| `0x8000f774` | ? | Sidecar 0.5.0 | adds offsets to the effective sound words (index 26 + 42 x track + word) every audio block; another mod that writes these words after stage A collides | 1.73/1.74 | `[emu]` {sidecar-mods-1116} |
| `0x479372e0` | `0x47b47480` | stock | end of heap allocations, 352 B bookkeeping, fixed buffers (mostly a factory test console) to `0x47b47440`, a 16-word DMA list | 1.74 | `[doc]` {modwerk-rytm-1118} |
| `0x47b47440` | `0x47b47480` | stock | USB audio feedback ring, rewritten while a host has the audio alternate setting selected (the end of the block above) | 1.74 | `[doc]` {elekloader-1125} |
| `0x47938000` | `0x47b10000` | elekloader (core-ar2 0.11+) | step tag tables at fixed addresses | 1.74 | `[doc]` {elekloader-1125} |
| `0x47b10000` | `0x47fff000` | elekloader (core-ar2 0.11-0.20) | mods' area (code, tables, payloads, `.bss`); reaches the USB feedback ring once a build passes 221 KB | 1.74 | `[doc]` {elekloader-1125} |
| `0x47b48000` | `0x47fff000` | elekloader (core-ar2 0.21) | mods' area, 4.7 MB, starting above stock's USB feedback ring | 1.74 | `[doc]` {elekloader-1125} |
| `0x47b50000` | `0x47c00000` | Modwerk (own linker) | 704 KiB module area for sets over 128 KiB (includes the shared 128 KiB area) | 1.74 | `[hw]` {modwerk-rytm-1118} |
| `0x47c00000` | `0x47f00000` | Modwerk (own linker, no send-bus base) | extends the 3.7 MiB area; the send bus's work area otherwise ends at `0x47c00000` | 1.74 | `[hw]` {modwerk-rytm-1118} |
| `0x47b50000` | `0x47f00000` | Modwerk (Rytm base 0.7.1 and later) | module area of every set, site-built or own linker (3.7 MiB); the send bus's work area ends at `0x47f00000`; a full 15-module set past the old 128 KiB end was flashed and ran (O51) | 1.74 | `[hw]` {modwerk-1202} |
| `0x47feffbc` | `0x47ff0000` | Modwerk development link | RAM-boot diagnostics (68 B) moved here from the top of the mod area; `ident` names the place | 1.74 | `[doc]` {modwerk-rytm-1118} |
| `0x800067f8` | `0x80006bf8` | stock / Sidecar 0.5.1.1 | sample layer output S, 128 B per voice; stock's sample_render writes every voice every block, Sidecar's mixer detour zeroes S of voices under a Sidecar machine | 1.73/1.74 | `[emu]` {sidecar-mods-1123} |
| `0x80005b30` | `0x80005e10` | stock / Sidecar 0.5.1.1 | sample voice records, 92 B per voice; Sidecar clears +40 (playing) and +44..+91 (filter state) of skipped voices | 1.73/1.74 | `[emu]` {sidecar-mods-1123} |
| `0x47c00000` | `0x47f00000` | Sidecar 0.5.2 (Rytm firmware, pool `sidecar_buffers`) | 3 MB declared as the bundle's buffer region; UI and MIDI task buffers only, never read by the audio interrupt, each zeroed on first use (DDR holds noise at power-on); claims so far: remote UI shadow, staging, text and UX buffers `0x47c00000-0x47c04080`, send-FX UI `0x47c04080-0x47c07210`; the same range as Modwerk's own-linker area above (O51); inside elekloader core-ar2 0.11-0.21's mods' area, but Sidecar refuses every core newer than 0.1 | 1.74 | `[emu]` (Sidecar's canary) {sidecar-mods-1128} |
| `0x8000ed74` | `0x8000ed78` | stock (read by Sidecar 0.5.2) | QUICK PERF mute gate, copied each audio block from kit+2495 | 1.74 | `[emu]` {sidecar-mods-1128} |
| `0x401ba980` | `0x401bac70` | rytm-mods-src (0000 shared runtime, 0013) | cave24 in the OS image: the shared runtime, moved here from cave1 on 2026-11-29, then 0013's run-time words | 1.73 | `[doc]` {rytm-mods-src-1130} |
| `0x4000f9ee` | `0x4000fb14` | rytm-mods-src (0013) | cave25 in the OS image (an unreachable stock helper): bus shaper idle refresh and texts | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x4002583e` | `0x400258e6` | rytm-mods-src (0013) | cave26 (unreachable stock code): MIX blend | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401b8ed2` | `0x401b8fc0` | rytm-mods-src (0013) | cave27 (unreachable library code): the voice sum trimmed by OUT | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401b983a` | `0x401b9956` | rytm-mods-src (0013) | cave28 (an unreachable C++ string helper): shaper popup text | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401ba59a` | `0x401ba700` | rytm-mods-src (0013) | cave29 (unreachable string helpers): detector filter coefficients | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401bb7b0` | `0x401bb900` | rytm-mods-src (0013) | cave30 (unreachable string helpers): follower times and their text | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401bc530` | `0x401bc6be` | rytm-mods-src (0013) | cave31 (an unreachable string helper): soft clip and tanh table | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x401bcbec` | `0x401bcd4c` | rytm-mods-src (0013) | cave32 (an unreachable string helper): bus follower coefficients | 1.73 | `[emu]` {rytm-mods-src-1130} |
| `0x400a7580` | `0x400a8000` | rytm-mods-src (0013) | caves 14 and 15 in the OS image (claims `0x400a7580-0x400a7738`, `0x400a7e58-0x400a8000`): bus detector, followers and gain | 1.73 | `[doc]` {rytm-mods-src-1130} |
| `0x40136520` | `0x40137a48` | rytm-mods-src (0013) | caves 20 and 21 in the OS image (claims `0x40136520-0x401366d6`, `0x40137890-0x40137a48`): SHAPER page knobs, the bus pass | 1.73 | `[doc]` {rytm-mods-src-1130} |
| `0x401b70d8` | `0x401b726c` | rytm-mods-src (0013) | cave22: the bus buffer and detector samples, written each block the shaper runs | 1.73 | `[doc]` {rytm-mods-src-1130} |
| `0x402d7390` | `0x402d7398` | stock / Sidecar 0.5.3 | USB request list tail and head; Sidecar's `usbq_link` writes them when the tail is 0 (SB50) | 1.73 | `[doc]` {sidecar-mods-1203} |
| `0x419ca2ac` | `0x419ca2b0` | stock (read by Sidecar 0026) | audio block counter | 1.73 | `[doc]` {sidecar-mods-1203} |
| `0x8000586c` | `0x80005870` | stock (read by Sidecar 0021) | next block's sample start mask | 1.74 | `[doc]` {sidecar-mods-1203} |
| `0x80007b44` | ? | stock | reverb return, written each block, read by the return mixer in the next block | 1.74 | `[emu]` {modwerk-1203} |
| `0x80007c44` | ? | stock | delay return, written each block, read by the return mixer in the next block | 1.74 | `[emu]` {modwerk-1203} |
| `0x8000fb98` | ? | stock | live FX words (2 B per word, locks applied) | 1.74 | `[hw]` {modwerk-1203} |

## Analog Rytm MKII eMMC (`analog-rytm`)

Not RAM: byte offsets on the Rytm MKII's eMMC, OS 1.74, from elekloader's documentation. The stock rows are a static
reading of every read, write and trim found in the stock OS {iced-cream-behaviour-1228} (not independently checked). **A range without a stock
row means "no stock use found", not "free":** nothing was read back from a unit, and mods may use it. The card's size
differs between units, so do not count on space after the +Drive.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x00000000` | `0x00000200` | stock | card header | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x00100000` | `0x00100400` | stock | per-project flags | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x00200000` | `0x00600000` | stock | sound library, 4,096 slots of 1 KiB | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x0f400000` | `0x0f5ffbbb` | stock | unsaved working state, copy A | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x0f800000` | `0x0f9ffbbb` | stock | unsaved working state, copy B | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x10000000` | `0x20000000` | stock | projects 1-128, 2 MiB each | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x30000000` | `0x38000000` | stock | factory samples; read only, but needed for a factory reset | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x38000000` | `0x7478a000` | stock | +Drive sample file system, as OS 1.74 formats it | 1.74 | `[doc]` {iced-cream-behaviour-1228} |
| `0x00600000` | `0x00608000` | elekloader (drive-loader-ar2 0.21) | kept clear: the docs say a refused sound upload overruns into it | 1.74 | `[doc]` {elekloader-1218} |
| `0x00608000` | `0x00659000` | elekloader (drive-loader-ar2 0.21) | the mods store's two directory copies (A at `0x00608000`, B at `0x00630000`, 320 sectors each) and a scratch sector at `0x00658000` | 1.74 | `[doc]` {elekloader-1218} |
| `0x00659000` | `0x0a23e000` | elekloader (drive-loader-ar2 0.21) | the mods store's files (about 156 MiB), each one run of sectors from a 4 KB boundary; also TELOS 0.6's store | 1.74 | `[doc]` {elekloader-1218} {telos-1218} |
| `0x0a23e000` | `0x0f400000` | elekloader (core-ar2 0.29) | cold blobs: 130 areas of 1,288 sectors (128 project slots, then one beside each working-state slot), above the Drive Loader's mods store and below the working states | 1.74 | `[doc]` {elekloader-1212} |
| `0x0fc00000` | `0x10000000` | elekloader (core-ar2 0.30) | a record per +Drive sound library slot (4,096 slots, one sector each, two copies), outside every project | 1.74 | `[doc]` {elekloader-1214} |

## Syntakt MAIN DDR (`syntakt`)

OS 1.42, from digikit's static reading (2026-11-18). The reset clears `0x4033a000-0x45566490`; nothing above it.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x4404ff70` | ? | Synfact core 2.2+ | AUDIO cursor record `{0x454c4301, fn}` in the pool service, found through the ABI directory (samplers-st used the old `0x42100770` by mistake up to core 2.6, I212) | 1.42 | `[doc]` {synfact-1125} |
| `0x444e48c0` | `0x454e48c0` | stock | OS heap (buddy allocator, 16 MiB, descriptor `0x402d5324`); 15.6 MiB free at the main-OS hook and about 2.8 MiB used at rest in the emulator | 1.42 | `[doc]` {digikit-st-1118} {digikit-1129} |
| `0x444e48c0` | `0x454e48c0` | digikit | inside the stock 16 MiB heap: the module arena and the system-package block, claimed once at boot, guarded, never freed (heap on every device since 2026-12-04; the switch is removed {digikit-1205}); addresses from the allocator, read `DKRT_MEM` | 1.42 | `[doc]` {digikit-1130} |
| `0x4584f2c0` | `0x4784f2c0` | stock | sample stage buffer before the upload to the voice CPU (extent inferred) | 1.42 | `[?]` {digikit-st-1118} |
| `0x4584f2c0` | `0x4784f2c0` | Synfact core-st 2.0.1+ | the retired sample blob, handed out in fixed windows by `<syntakt/high-ram.h>`, one owner each (Recorder 1.4.3's 5.76 MB take first); excludes the resident core at `0x46000000`; static evidence only | 1.42 | `[doc]` {synfact-1201} |
| `0x4784f2c1` | `0x478af2cb` | stock | section-7 transmit buffer (the voice CPU's program) | 1.42 | `[doc]` {digikit-st-1118} |
| `0x4584f2c5` | `0x4759b3c5` | stock | sample blob of the 64 stock slots, built at boot (64 frame counts + PCM16; 29.30 MiB when every slot holds 5 s; uncached alias `0x4d84f2c5`); not built by Synfact core 2.0.1 | 1.42 | `[emu]` {synfact-1118} |
| `0x46000000` | `0x46010000` | Synfact core-st | 64 KiB resident core; safe only with core 2.0.1, which stops stock building the blob above | 1.42 | `[hw]` {synfact-1118} |
| `0x46010000` | `0x46020000` | Synfact core-st 2.13.0+ | second 64 KiB of the resident core (128 KiB from 2.13.0), from the retired sample buffer; only 216 bytes of linked BSS used with a Microtune bank; emulator only | 1.42 | `[emu]` {synfact-1208} |
| `0x46000000` | `0x46010000` | Modwerk (Syntakt OS 1.42 development base) | 64 KiB resident core; a replacement sample loader feeds the audio CPU 2 KiB pages from the +Drive, so stock no longer builds the sample copy over it; a unit played all 64 full slots and the window read back intact through both views (separate firmware from Synfact) | 1.42 | `[hw]` {modwerk-1208} |
| `0x478c0000` | `0x47bf0000` | digikit | `cf.expansion`: runtime object (981,036 B used, 2026-11-18); the full `device` image with runtime, menu and store booted and ran on one unit (2026-11-20); no canary run | 1.42 | `[hw]` (one unit) {digikit-st-1118} {digikit-1121} |
| `0x47bf0000` | `0x47bf1000` | digikit | keep area (crash records across a reset) | 1.42 | `[doc]` {digikit-st-1118} |
| `0x478af2ca` | `0x47c00000` | (none) | no code operand points here; an emulator canary over `0x478b0000-0x47c00000` stayed unchanged (no samples loaded); on one unit (2026-11-19) a canary over `0x478b0000-0x47bf0000` stayed unchanged with all 64 sample slots loaded, project load and save and a power cycle (I184) | 1.42 | `[hw]` (one unit) {trig-seedr-1120} {trig-seedr-1121} |
| `0x47a00000` | `0x47b00000` | trig-seedr | Syntakt build's mods' area (`ST_AREA` default): hook-bus core and seedr code and data; buffers (~163 KB) from the OS heap; inside digikit's `cf.expansion`; trig-seedr 0.7.1/0.8.0 ran on one unit (2026-11-19) | 1.42 | `[hw]` (one unit) {trig-seedr-1120} {trig-seedr-1121} |
| `0x478b0000` | `0x47c00000` | trig-seedr | `canary-st` test build: pattern over `0x478b0000-0x47bf0000`, its own code at `0x47bf0000-0x47c00000` (overlaps digikit's keep area); ran on one unit 2026-11-19: OK (I184) | 1.42 | `[hw]` (one unit) {trig-seedr-1121} |
| `0x47c00000` | `0x48000000` | stock | 4 MiB ring (through `0x4fc00000`), cleared at boot, written every frame | 1.42 | `[doc]` {digikit-st-1118} |
| `0x47fe0000` | `0x48000000` | Modwerk | freed by lowering the stack 128 KB; overlaps the ring (O35); **retention failed 2026-11-27:** intact after boot, all 32,768 words changed while running (I255); not usable | 1.42 | `[hw]` {modwerk-st-goal} {modwerk-1129} |
| `0x40339730` | `0x4033a000` | digikit | loader in the flash cave after the init table (56 of 2,256 B) | 1.42 | `[emu]` {digikit-st-1118} |

## Syntakt voice CPU DDR (`syntakt`)

The second ColdFire's own RAM (section 7), a separate address space from MAIN's. The `0x8000....` rows are its
internal SRAM. Section 7 is the same in 1.41 and 1.42. Synfact's full AUDIO map is `docs/AUDIO-MEMORY-MAP.md` {synfact-1120}.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x4004f750` | `0x4404f750` | stock | sample pool (64 MB), filled at boot from MAIN's sender | 1.42 | `[doc]` {syncrackd-mm} {synfact-1118} |
| `0x42100750` | `0x42101750` | Synfact core-st | service code and 128 PCM descriptors (inside the stock pool's span); core 2.0-2.1 only | 1.42 | `[doc]` {synfact-1118} |
| `0x42101750` | `0x4404f750` | Synfact core-st | HZFS long-sample PCM, about 31.30 MiB; the SMZ machine region ends below at `0x42100000`; core 2.0-2.1 only | 1.42 | `[doc]` {synfact-1118} |
| `0x40040860` | `0x40041050` | Synfact core-st | AUDIO services (zero bytes in the stock image) | 1.42 | `[doc]` {synfact-1120} |
| `0x4204f750` | `0x4244f750` | Synfact core-st | SMZ4 bank's AUDIO section (machine and module code), up to 4 MiB from core 2.2 (sample-store pages `0x4000-0x47ff`; up to 723,120 bytes before) | 1.42 | `[doc]` {synfact-1120} |
| `0x4404f750` | `0x4404ff50` | stock | AUDIO's own variables and the 64-entry sample table (page `0x8000` of the unbounded receiver; never send it) | 1.42 | `[doc]` {synfact-1120} |
| `0x4404ff50` | `0x44050f50` | Synfact core-st | sample-pool service, channel table (+`0xb80`) and 128 PCM descriptors, core 2.2+ | 1.42 | `[doc]` {synfact-1120} |
| `0x44050f50` | `0x47feff50` | Synfact core-st | HZFS long-sample PCM, 63.62 MiB, core 2.2+; nothing in the stock image names this zone (probe on a unit pending) | 1.42 | `[doc]` {synfact-1120} |
| `0x47feff50` | `0x48000000` | stock | left to the AUDIO stack (SP `0x48000000`; at most 3,140 bytes by static count) | 1.42 | `[doc]` {synfact-1120} |
| `0x47d10800` | `0x48000000` | digikit (peer audio, until 2026-12-11) | voice-CPU renderer `0x47d10800`, receiver `0x47d11000` (6 KB), state `0x47d12800`, voice arena `0x47d13800` (4 x `0x4000`), PCM heap `0x47d23800` + 3,000,000 B; overlaps Synfact's HZFS zone and the AUDIO stack row above; emulator only | 1.42 | `[doc]` {digikit-1201} |
| `0x44200800` | `0x48000000` | digikit (peer audio, from 2026-12-11) | the reservation moved down: renderer `0x44200800`, receiver `0x44201000`, state `0x44202800`, voice arena `0x44203800` (4 x `0x4000`), PCM heap `0x44213800` + 64,931,840 B to the end of DDR; the stack now starts at `0x44200800` with 1.69 MiB of room above stock's block end `0x4404f980`; overlaps Synfact's HZFS zone and Syntakt MAX's `0x47000000`; emulator only, hardware read-back pending | 1.42 | `[emu]` {digikit-1215} |
| `0x40042000` | `0x4004f5c0` | Syntakt MAX (Synthack-OS) | borrowed at startup only: packed module input (54,720 B, zero in stock, also the FPGA bitstream's unpack target); must be all zero again before native init at `0x400004bc` | 1.42 | `[emu]` {modwerk-1129} |
| `0x47000000` | `0x47020000` | Syntakt MAX (Synthack-OS) | runtime code and BSS of its voice-CPU modules (128 KiB; the mixed probe used 110,340 B); stack depth and aliasing unverified | 1.42 | `[emu]` {modwerk-1129} |
| `0x8000e8a0` | `0x8000f398` | Synfact FM TONE | scratch in AUDIO's SRAM | 1.42 | `[doc]` {synfact-1120} |
| `0x8000e8a0` | `0x8000f398` | Synfact FM TONE (study, 2026-12-01) | the 2,808-byte scratch: a 756 B prefix `0x8000e8a0-0x8000eb94` and a 1,028 B high half `0x8000ef94-0x8000f398`; each of the eight FM DTONE voices keeps a context at `0x80000570` (stride `0x708`); moving the prefix or the whole scratch to DDR kept the PCM identical in a benchmark | 1.42 | `[emu]` {synfact-1202} |
| `0x8000f398` | `0x80010000` | Synfact stereo engine (core-st, samplers-st) | stereo tracks in AUDIO's SRAM (tail checked free on a unit with a probe, 2026-11-10); samplers-st 1.6 layout: R buffers `0x8000f400` (8 x 128 B), R's chain memory `0x8000f800` (40 words), drive state from before L `0x8000f8a0` (40 words), window block staging `0x8000fb50` (560 B, read by eDMA channel 46), R's render filter memory `0x8000fe00`, scratch and fused-multimode buffers `0x8000fe80..0x8000ffff` | 1.42 | `[hw]` {synfact-memprobe} {synfact-1120} {synfact-1123} |
| `0x44080000` | `0x47c80000` | SynCrackd | recorded takes, `0xf0000` bytes a slot; far code at `0x47d70000`. Covers `0x47000000`, which Syntakt MAX uses | 1.42 | `[doc]` {syncrackd-s0102} |

## Syntakt MAIN SRAM (`syntakt`)

Synfact's optional mods share two windows of CPU #1's internal SRAM. The source says exclusive use has not been proven
on hardware; samplers checks its code there every 60 UI ticks and falls back to DDR on a mismatch.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x80007340` | `0x80007680` | Synfact lfo3-st | LFO3 renderer copy, 822 bytes of code plus 10 alignment bytes (1.3.3 narrowed the old 1,152-byte window, which had 330 bytes unused) | 1.42 | `[doc]` {synfact-1121} |
| `0x80007680` | `0x800077c0` | Synfact comp-st | 244 bytes of code (four-sample peak, SCF loop, curve, VCA), 68 bytes of state (SCF coefficient and L/R state added in 0.3), 8 bytes of guards; falls back to DDR when the window is not empty or a periodic check fails | 1.42 | `[doc]` {synfact-1121} {synfact-1123} |
| `0x800077c0` | `0x80008000` | Synfact | Chorus window; when Chorus is absent and the window is zero, samplers' stereo code takes all 2,112 bytes | 1.41 | `[doc]` {synfact-main-opt} |
| `0x8000fc20` | `0x8000ff94` | Synfact | Chorus window; without Chorus the samplers' stereo mix kernel uses 790 of its 884 bytes | 1.41 | `[doc]` {synfact-main-opt} |
| `0x80008000` | `0x8000c100` | stock USB drivers; Synfact core-st 2.15.0+ | stock's buffers for USB AUDIO/MIDI (driver 5, up to `0x800096ff`) and OVERBRIDGE (driver 6, all of it); zero and unused in USB MIDI. Synfact lends the free part (all 16,640 bytes in USB MIDI, `0x80009700..0x8000c100` in USB AUDIO/MIDI, nothing in OVERBRIDGE) to copies of stock audio code and gives it back when the driver changes; an early build crashed (I341) | 1.42 | `[hw]` {synfact-1216} |

## Syntakt eMMC sectors (`syntakt`)

Not RAM: 512-byte sectors of the +Drive card, OS 1.42, from digikit's reading (findings 138 and 154). Nothing in stock
is sized from the card's capacity; the smallest capacity the firmware's part table lists is `0x3a4000` sectors, and one
unit has exactly that.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x0` | `0x1000` | stock | MmcFs header (sector 0), write-protect tables (`0x800`) | 1.42 | `[doc]` {digikit-1121} |
| `0x1000` | `0x2000` | stock | 2,048 sound presets of 2 sectors | 1.42 | `[doc]` {digikit-1121} |
| `0x2000` | `0x12000` | stock | 64 sample slots of `0x400` sectors | 1.42 | `[doc]` {digikit-1121} |
| `0x7a000` | `0x7e000` | stock | two COKi copies of the persistent state | 1.42 | `[doc]` {digikit-1121} |
| `0x7e000` | `0x80000` | stock | working project, rewritten at boot | 1.42 | `[doc]` {digikit-1121} |
| `0x80000` | `0x180000` | stock | 128 project slots of `0x2000` sectors; MmcFs refuses any sector from `0x180000` up | 1.42 | `[doc]` {digikit-1121} |
| `0x200000` | `0x300000` | digikit | module store (512 MiB; header copy B at `0x2fffdd`, settings and selection records at the end); worked on one unit | 1.42 | `[hw]` (one unit) {digikit-1121} |
| `0x03400200` | `0x0f400000` | Synfact 128 steps | keeps its store in this gap; one unit had a 512 KiB leftover of study firmware at `0x0e400000` | 1.42 | `[hw]` {synfact-s0102} |

## Analog Heat +FX main OS image (`analog-heat`)

OS 1.02. Everything from `0x40206000` up to `0x426383d0` is cleared at boot (rule A27), so mods live inside the image.

| start | end | user | use | OS | evidence |
|---|---|---|---|---|---|
| `0x4014479c` | `0x4017f11c` | stock | warble's noise recording, 240,000 bytes; needed as long as warble stays | 1.02 | `[doc]` {analog-meat-1228} |
| `0x4014479c` | `0x4017f11c` | Analog Meat | code and tables of its effects, about 97 KB still free; warble is replaced | 1.02 | `[hw]` (one unit) {analog-meat-1228} |
| `0x402057c4` | `0x40206000` | Analog Meat | load meter, in the zero run at the end of the image | 1.02 | `[hw]` (one unit) {analog-meat-1228} |
