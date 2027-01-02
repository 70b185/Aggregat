#!/usr/bin/env python3
"""Draw the weekly audit list: 15 statements to read again against the source they cite, the riskiest first.

Aggregat is second-hand and most of it is written by an update run nobody reviews line by line. The scripts check what a
script can check (validate.py: form and withdrawn claims; check_sources.py: is every figure in the source;
contradictions.py: do two pages disagree). The audit is the reading: each week a person or an agent session takes this
list, compares, and writes one row per item into hardware/AUDIT.md.

The 15 places are filled in this order (at most so many from each group; what stays empty goes to the last one):
  2  open pairs of state/CONTRADICTIONS.md
  4  findings of state/SOURCE-CHECK.md: what vanished from its source first, then missing addresses
  3  rules nobody has read against their source yet, section A (safety) first
  3  incidents that stopped a unit or lost data (no-boot, then data-loss and crash)
  1  facts about recovery, flashing, the bootstrap or free memory
  2+ random, from everything else. Only these say how good the collection is as a whole, so their note in AUDIT.md starts
     with "(random)" and research/ECOSYSTEM-STATS.md counts them apart.
Then three entries of data/projects.yml, drawn at random, to compare field by field with the project itself (--entries 0: none).
Drawn with a seed (the ISO week), so the same week gives the same list for everybody. Left out: items with a row in
hardware/AUDIT.md (a fact's id changes with its text, so a changed fact comes back) and items that rest only on
unpublished notes, which nobody else can read.

Usage: python3 scripts/audit_sample.py [--total 15] [--seed 2026-W50] [--passages [--cache DIR]]
--passages  also prints, for each item with a GitHub source, the passages of the source that fit best (clones the cited
            repositories, under a minute; about 1,000 tokens an item, far less than opening the files).
Reads export/aggregat.json, state/source_check.json. Prints Markdown.
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import tempfile

import contradictions
import items as kb
import readme_lag

DANGER = re.compile(r"bootstrap|bootloader|\bbrick|recovery|updater|erase[sd]?\b|\bfree (RAM|memory|space)|\bis free\b|\bunused by stock|flash_cave", re.I)
ORDER = ("no-boot", "data-loss", "crash")


def findings(by_id, done):
    """Ids of state/source_check.json that still need a reader, worst first."""
    f = kb.ROOT / "state" / "source_check.json"
    missing = json.loads(f.read_text(encoding="utf-8"))["missing"] if f.exists() else {}
    todo = [i for i, e in missing.items() if i in by_id and not e.get("other") and (i not in done or done[i][0] < e["since"])]
    kind = {"rule": 0, "incident": 1, "stock-bug": 2, "fact": 3}
    return sorted(todo, key=lambda i: (not (missing[i].get("vanished") or missing[i].get("history")),
                                       not any(t.startswith("address") for t in missing[i]["tokens"]), kind.get(by_id[i]["kind"], 4), i)), missing


def draw(everything, seed, total=15):
    """[(group title, reason or "", item)]"""
    done, by_id, out, used = kb.audited(), {i["id"]: i for i in everything}, [], set()
    rnd = random.Random(seed)

    def take(title, ids, most, why=lambda i: ""):
        n = 0
        for i in ids:
            if n < most and len(out) < total and i not in used and i in by_id:
                out.append((title, why(i), by_id[i]))
                used.add(i)
                n += 1

    def mixed(pool, key=lambda i: 0):
        ids = [i["id"] for i in pool]
        rnd.shuffle(ids)
        return sorted(ids, key=lambda i: key(by_id[i]))

    fresh = sorted((i for i in everything if i["id"] not in done and i["basis"] == "public"), key=lambda i: i["id"])
    pairs = contradictions.open_pairs()[0]
    other = {}
    for a, b, *_ in pairs:
        other.setdefault(a, b), other.setdefault(b, a)
    take("Two pages may contradict each other", [x for p in pairs for x in p[:2]], 2, lambda i: f"compare with {other[i]}")
    todo, missing = findings(by_id, done)
    take("A figure is not in the source", todo, 4, lambda i: "not found: " + ", ".join(t.split(":", 1)[1] for t in missing[i]["tokens"][:6])
         + ("; last changed in " + ", ".join(missing[i]["history"][:2]) if missing[i].get("history") else "")
         + ("; also in " + ", ".join(missing[i]["also"][:3]) if missing[i].get("also") else ""))
    take("Rules", mixed([i for i in fresh if i["kind"] == "rule"], lambda i: i["id"][0] != "A"), 3)
    take("Incidents that stopped a unit or lost data", mixed([i for i in fresh if i["kind"] == "incident" and i["severity"] in ORDER],
                                                            lambda i: i["severity"] != "no-boot"), 3)
    take("Facts that can brick a unit when they are wrong", mixed([i for i in fresh if i["kind"] == "fact" and i["evidence"] not in ("", "?")
                                                                   and (i["file"].endswith(("recovery.md", "flash-procedure.md")) or DANGER.search(i["text"]))]), 1)
    take("Random", mixed(fresh), total, lambda i: "start the note with (random)")
    return out, len(fresh)


def draw_entries(seed, n):
    """n entries of data/projects.yml to read field by field; those with a row in the entries table of AUDIT.md come last."""
    ids = sorted(p["id"] for p in readme_lag.entries())
    random.Random("entries " + seed).shuffle(ids)
    done = set(re.findall(r"^\| \d{4}-\d\d-\d\d \| entry `([^`]+)`", kb.LOG.read_text(encoding="utf-8"), re.M))
    return sorted(ids, key=lambda i: i in done)[:n]


def main():
    week = "{}-W{:02d}".format(*dt.date.today().isocalendar()[:2])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--total", type=int, default=15)
    ap.add_argument("--seed", default=week, help="default: the ISO week, so one week gives one list")
    ap.add_argument("--entries", type=int, default=3, help="project entries to compare field by field")
    ap.add_argument("--passages", action="store_true")
    ap.add_argument("--cache", default=os.path.join(tempfile.gettempdir(), "aggregat-sources"))
    a = ap.parse_args()
    con = kb.connect()
    everything, urls = kb.load(con), kb.source_urls(con)
    rows, left = draw(everything, a.seed, a.total)
    cut = lambda t, n: t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + " …"
    print(f"# Audit list {a.seed}\n\n{len(rows)} of {left} statements that cite a public source and have no row in hardware/AUDIT.md yet. "
          "For each: compare it with the source, add a row to hardware/AUDIT.md (the file says how), correct what differs everywhere "
          "(python3 scripts/find_places.py ID).")
    group = None
    for title, why, i in rows:
        if title != group:
            print(f"\n## {title}\n")
            group = title
        print(f"- `{i['id']}` [{i['evidence'] or 'untagged'}] {i['file']}:{i['line']}" + (f" ({why})" if why else ""))
        if not a.passages:
            print(f"  - {cut(i['text'], 600)}\n  - sources: " + "; ".join(f"{k} {urls.get(k, '?')}" for k in i["keys"][:6]))
    print("\n## Entries: every field against the project itself\n\nOne row each in the table \"Entries read field by field\" of hardware/AUDIT.md; "
          "`python3 scripts/cited_by.py ID` prints the fields.\n")
    projects = {p["id"]: p for p in readme_lag.entries()}
    for i in draw_entries(a.seed, a.entries):
        print(f"- `{i}` {projects[i]['repo']} (last compared {projects[i].get('described') or 'never'})")
    if a.passages:
        import check_sources
        print("\n# Passages\n")
        check_sources.show(check_sources.Checker(a.cache), [i["id"] for _, _, i in rows], True)


if __name__ == "__main__":
    main()
