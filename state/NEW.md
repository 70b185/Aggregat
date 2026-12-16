# New repos to triage (2026-12-16)

Found by `scripts/find_new.py --since 2026-11-16 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

0 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 13.223392453s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search failed: `Digitone_II_OS1`: HTTP 429: try again in 15.131205772s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_II_OS1)
- code search failed: `Syntakt_OS1`: HTTP 429: try again in 2.776166537s (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search stopped at query 4 of 15 (`Digitakt_OS1`): GitHub asks to wait 736 s; the queries after it were not run
