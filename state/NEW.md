# New repos to triage (2026-12-28)

Found by `scripts/find_new.py --since 2026-11-28 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

0 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Problems

- code search failed: `elemod`: HTTP 429: try again in 16.285285057s (https://api.github.com/search/code?page=1&per_page=60&q=elemod)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 736 s; the queries after it were not run
