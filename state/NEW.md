# New repos to triage (2026-12-11)

Found by `scripts/find_new.py --since 2026-11-11 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

0 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Problems

- code search failed: `Digitakt_II_OS1`: HTTP 429: try again in 2.796205698s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_II_OS1)
- code search failed: `Syntakt_OS1`: HTTP 429: try again in 12.839750589s (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search failed: `Digitone_OS1`: HTTP 429: try again in 12.451942469s (https://api.github.com/search/code?page=1&per_page=60&q=Digitone_OS1)
- code search stopped at query 8 of 15 (`Octatrack_OS`): GitHub asks to wait 736 s; the queries after it were not run
