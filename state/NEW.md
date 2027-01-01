# New repos to triage (2027-01-01)

Found by `scripts/find_new.py --since 2026-12-02 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

1 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2027-01-01 | 2027-01-01 | [DigiDuo/DigiDuo](https://github.com/DigiDuo/DigiDuo) | Firmware builder for DigiDuo on Digitakt II |

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 1.749913348s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search stopped at query 2 of 15 (`Digitone_II_OS1`): GitHub asks to wait 733 s; the queries after it were not run
