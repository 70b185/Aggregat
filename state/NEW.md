# New repos to triage (2026-12-17)

Found by `scripts/find_new.py --since 2026-11-17 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

2 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-17 | 2026-12-17 | [Casabonitaproductions/tonverk-multisampler](https://github.com/Casabonitaproductions/tonverk-multisampler) | Convert Kontakt, SFZ/WAV, Serum and Falcon packs into Elektron Tonverk multi-sampled instruments (.elmulti), c |
| 2026-12-17 | 2026-12-05 | [sticknobills/bluebox-tanzanite](https://github.com/sticknobills/bluebox-tanzanite) | Tanzanite: unofficial firmware for the 1010music bluebox desktop — a blackbox-style pads view, octatrack-style |

## Problems

- code search failed: `Digitone_II_OS1`: HTTP 429: try again in 11.126451533s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_II_OS1)
- code search failed: `Syntakt_OS1`: HTTP 429: try again in 2.755746521s (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search failed: `Digitone_OS1`: HTTP 429: try again in 2.800831341s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search failed: `Octatrack_OS`: HTTP 429: try again in 3.366649843s (https://api.github.com/search/code?page=1&per_page=60&q=Octatrack_OS)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 275 s; the queries after it were not run
