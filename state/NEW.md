# New repos to triage (2026-12-14)

Found by `scripts/find_new.py --since 2026-11-14 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

0 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Problems

- code search failed: `Model_Cycles_OS`: HTTP 429: try again in 671.47224ms (https://api.github.com/search/code?page=1&per_page=60&q=Model_Cycles_OS)
- code search failed: `Model_Samples_OS`: HTTP 429: try again in 190.738926ms (https://api.github.com/search/code?page=1&per_page=60&q=Model_Samples_OS)
- code search stopped at query 8 of 15 (`Octatrack_OS`): GitHub asks to wait 736 s; the queries after it were not run
