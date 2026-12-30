# New repos to triage (2026-12-30)

Found by `scripts/find_new.py --since 2026-11-30 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

4 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-30 | 2026-12-30 | [jaktoniejaktak/octatrack-kazmix-a1.31](https://github.com/jaktoniejaktak/octatrack-kazmix-a1.31) |  |
| 2026-12-30 | 2026-12-30 | [bento909/syntakt-workbench](https://github.com/bento909/syntakt-workbench) | Crossbreed patterns, tracks and sounds from syntakt |
| 2026-12-30 | 2026-12-13 | [NiKoV35/FrankenDN2](https://github.com/NiKoV35/FrankenDN2) | Digitone II firmware mod |
| 2026-12-30 | 2026-12-04 | [MarcAlx/model-re-cycles](https://github.com/MarcAlx/model-re-cycles) | A firmware mod for the Elektron Model:Cycles, adding machines and effects and changing parts of the user inter |

## Problems

- code search failed: `Syntakt_OS1`: HTTP 429: try again in 10.304885647s (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search failed: `Digitakt_OS1`: HTTP 429: try again in 9.295115887s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_OS1)
- code search failed: `Digitone_OS1`: HTTP 429: try again in 6.659239328s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search stopped at query 9 of 15 (`0x403117c4`): GitHub asks to wait 736 s; the queries after it were not run
