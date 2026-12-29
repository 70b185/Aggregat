# New repos to triage (2026-12-29)

Found by `scripts/find_new.py --since 2026-11-29 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

2 from the keyword search, 1 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-28 | 2026-12-28 | [Jickssa/A4-analog-four-modZiFkR](https://github.com/Jickssa/A4-analog-four-modZiFkR) | MODS experimentaux pour Ak mk1  |
| 2026-12-28 | 2026-12-28 | [bassimatte/digitakt-mod-index](https://github.com/bassimatte/digitakt-mod-index) | Independent directory of Elektron Digitakt and Digitakt II custom firmware mods, machines, effects, sequencers |

## New repos of catalogued authors

| created | repo | fork | description |
|---|---|---|---|
| 2026-12-28 | [Iced-Cream/Aggregat](https://github.com/Iced-Cream/Aggregat) | yes | One place to find Elektron mods and custom firmware (Digitakt, Digitone, Syntakt, Octatrack, Rytm and more), w |

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 719.672441ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search failed: `Digitakt_OS1`: HTTP 429: try again in 324.689976ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_OS1)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 261 s; the queries after it were not run
