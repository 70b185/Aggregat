# New repos to triage (2026-12-20)

Found by `scripts/find_new.py --since 2026-11-20 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

2 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-20 | 2026-12-20 | [c0remusic/Lockstep](https://github.com/c0remusic/Lockstep) | Lockstep: a drum instrument VST3 playing the Elektron Machinedrum's and Syntakt's machines, 16 Tracks edited i |
| 2026-12-20 | 2026-12-20 | [junelectric/Digitakt-Sample-Manager](https://github.com/junelectric/Digitakt-Sample-Manager) | A native macOS sample manager for Elektron Digitakt and Digitakt II. |

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 13.403053599s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search failed: `Digitone_II_OS1`: HTTP 429: try again in 14.017381948s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_II_OS1)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 230 s; the queries after it were not run
