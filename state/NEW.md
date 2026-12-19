# New repos to triage (2026-12-19)

Found by `scripts/find_new.py --since 2026-11-19 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

1 from the keyword search, 1 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-19 | 2026-12-19 | [TeD0R/tvai](https://github.com/TeD0R/tvai) | Elektron Tonverk workflow automation with local AI models: samples, loops, songs, stems and project files |

## New repos of catalogued authors

| created | repo | fork | description |
|---|---|---|---|
| 2026-12-19 | [nerazin/mono4k](https://github.com/nerazin/mono4k) | yes | Same mono2k but sounds closer to monomachine |

## Problems

- code search failed: `Digitone_OS1`: HTTP 429: try again in 511.130462ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search failed: `Model_Samples_OS`: HTTP 429: try again in 11.485214027s (https://api.github.com/search/code?page=1&per_page=60&q=Model_Samples_OS)
- code search failed: `Octatrack_OS`: HTTP 429: try again in 14.53702418s (https://api.github.com/search/code?page=1&per_page=60&q=Octatrack_OS)
- code search stopped at query 9 of 15 (`0x403117c4`): GitHub asks to wait 736 s; the queries after it were not run
