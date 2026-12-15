# New repos to triage (2026-12-15)

Found by `scripts/find_new.py --since 2026-11-15 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

2 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-15 | 2026-12-15 | [miguelRivero/digitakt-project-visualizer](https://github.com/miguelRivero/digitakt-project-visualizer) |  |
| 2026-12-15 | 2026-12-15 | [water-feature/elektron-mods](https://github.com/water-feature/elektron-mods) | Elekloader mods for Elektron instruments |

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 10.803400971s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search failed: `Digitone_OS1`: HTTP 429: try again in 637.85644ms (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search stopped at query 6 of 15 (`Model_Cycles_OS`): GitHub asks to wait 732 s; the queries after it were not run
