# New repos to triage (2026-12-29)

Found by `scripts/find_new.py --since 2026-11-29 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

5 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-29 | 2026-12-29 | [Eshansky/Mashverk---Digitone-2-custom-firmware](https://github.com/Eshansky/Mashverk---Digitone-2-custom-firmware) |  |
| 2026-12-29 | 2026-12-29 | [reuteste/schwung-movy-xd](https://github.com/reuteste/schwung-movy-xd) | 16-track groovebox for Schwung modules on Ableton Move, with parameter locks, audio tracks, macros and stems.  |
| 2026-12-29 | 2026-12-04 | [nerazin/mono-super](https://github.com/nerazin/mono-super) | Six-track synth modelled after monomachine |
| 2026-12-29 | 2026-12-29 | [reuteste/schwung-bitlock](https://github.com/reuteste/schwung-bitlock) | Parameter locks for Bitwig Studio 6.2 on Ableton Move: an Elektron-style step sequencer (Schwung module + Bitw |
| 2026-12-28 | 2026-12-28 | [bassimatte/digitakt-mod-index](https://github.com/bassimatte/digitakt-mod-index) | Independent directory of Elektron Digitakt and Digitakt II custom firmware mods, machines, effects, sequencers |

## Problems

- code search failed: `Syntakt_OS1`: HTTP 429: try again in 864.251939ms (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search failed: `Digitakt_OS1`: HTTP 429: try again in 637.347254ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_OS1)
- code search failed: `Digitone_OS1`: HTTP 429: try again in 502.859511ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search failed: `Model_Cycles_OS`: HTTP 429: try again in 6.644774871s (https://api.github.com/search/code?page=1&per_page=60&q=Model_Cycles_OS)
- code search failed: `0x403117c4`: HTTP 429: try again in 2.692126474s (https://api.github.com/search/code?page=1&per_page=60&q=0x403117c4)
- code search failed: `elemod`: HTTP 429: try again in 2.709910152s (https://api.github.com/search/code?page=1&per_page=60&q=elemod)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 124 s; the queries after it were not run
