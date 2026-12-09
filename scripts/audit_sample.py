#!/usr/bin/env python3
"""Draw the weekly audit sample: facts and incidents to read again against the source they cite.

Aggregat is second-hand and most of it is written by an update run nobody reviews line by line. validate.py checks
form and cross-references, not content. The audit is the content check: each week a reader (a person or an agent
session) takes this sample, opens the cited source and writes one row per item into hardware/AUDIT.md
(confirmed | differs | source-gone | cannot-check). research/ECOSYSTEM-STATS.md shows the running totals.

The sample is drawn from the database with a seed, so the same week gives the same sample for everybody; items that
already have a row in hardware/AUDIT.md are left out. Only items whose source key resolves to a GitHub URL are drawn
(a reader can clone those; forum threads and PDFs are checked by hand when somebody has them open).

Usage: python3 scripts/audit_sample.py [--facts 10] [--incidents 5] [--seed 2026-W50]
Reads export/aggregat.sqlite (built from export/aggregat.json when missing). Prints Markdown.
"""
from pathlib import Path
import argparse
import datetime as dt
import random
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "export" / "aggregat.sqlite"
LOG = ROOT / "hardware" / "AUDIT.md"
ROW = re.compile(r"^\| (\d{4}-\d{2}-\d{2}) \| `?([^|`]+?)`? \| ([^|]*) \| (confirmed|differs|source-gone|cannot-check) \|", re.M)


def audited():
    """Ids (fact ids and incident numbers) that already have a row in hardware/AUDIT.md."""
    return {m.group(2).strip() for m in ROW.finditer(LOG.read_text(encoding="utf-8"))} if LOG.exists() else set()


def draw(con, seed, n_facts, n_incidents, done):
    urls = {k: u for k, u in con.execute("SELECT key, url FROM sources") if "github.com/" in (u or "")}
    pick = lambda srcs: [k for k in (srcs or "").split(",") if k in urls]
    facts = [(fid, file, line, ev, pick(src), text) for fid, file, line, ev, src, text in con.execute(
        "SELECT fid, file, line, evidence, sources, text FROM facts ORDER BY fid") if pick(src) and fid not in done]
    incs = [(iid, title, pick(src), seen, fix) for iid, title, src, seen, fix in con.execute(
        "SELECT id, title, sources, seen, fix FROM incidents ORDER BY id") if pick(src) and iid not in done]
    rnd = random.Random(seed)
    return (rnd.sample(facts, min(n_facts, len(facts))), rnd.sample(incs, min(n_incidents, len(incs))), urls,
            len(facts), len(incs))


def main():
    week = "{}-W{:02d}".format(*dt.date.today().isocalendar()[:2])
    ap = argparse.ArgumentParser()
    ap.add_argument("--facts", type=int, default=10)
    ap.add_argument("--incidents", type=int, default=5)
    ap.add_argument("--seed", default=week, help="default: the ISO week, so one week gives one sample")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "mcp"))
    import make_db
    con = sqlite3.connect(make_db.ensure(DB))
    facts, incs, urls, nf, ni = draw(con, a.seed, a.facts, a.incidents, audited())
    cut = lambda t, n: t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + " …"
    print(f"# Audit sample {a.seed}\n\n{len(facts)} of {nf} facts and {len(incs)} of {ni} incidents that cite a GitHub source "
          "and have no row in hardware/AUDIT.md yet. For each: open the source, compare, add a row to hardware/AUDIT.md.\n")
    for fid, file, line, ev, keys, text in facts:
        print(f"- `{fid}` [{ev or 'untagged'}] {file}:{line}\n  - {cut(text, 600)}\n  - sources: "
              + "; ".join(f"{k} {urls[k]}" for k in keys))
    for iid, title, keys, seen, fix in incs:
        print(f"- `{iid}` {title}\n  - seen: {cut(seen, 400)}\n  - fix: {cut(fix, 300)}\n  - sources: "
              + "; ".join(f"{k} {urls[k]}" for k in keys))


if __name__ == "__main__":
    main()
