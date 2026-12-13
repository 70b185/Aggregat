# New repos to triage (2026-12-13)

Found by `scripts/find_new.py --since 2026-11-13 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

1 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-13 | 2026-12-13 | [Ekaterinayoung/elektron-transfer](https://github.com/Ekaterinayoung/elektron-transfer) | For DJs and producers managing song libraries, Elektron Transfer is the Windows app that moves samples and pro |

## Problems

- code search failed: `Syntakt_OS1`: HTTP 429: try again in 530.154773ms (https://api.github.com/search/code?page=1&per_page=60&q=Syntakt_OS1)
- code search failed: `Digitakt_OS1`: HTTP 429: try again in 2.723855808s (https://api.github.com/search/code?page=1&per_page=60&q=Digitakt_OS1)
- code search stopped at query 9 of 15 (`0x403117c4`): GitHub asks to wait 730 s; the queries after it were not run
