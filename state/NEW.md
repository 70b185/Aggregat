# New repos to triage (2026-12-21)

Found by `scripts/find_new.py --since 2026-11-21 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

1 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-21 | 2026-12-21 | [tnecul/dt2-advanced-sequencer](https://github.com/tnecul/dt2-advanced-sequencer) | Elekloader-native Advanced Sequencer mods for the Digitakt II (official core-dt2 1.2) |

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 5.275421556s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search stopped at query 3 of 15 (`Syntakt_OS1`): GitHub asks to wait 736 s; the queries after it were not run
