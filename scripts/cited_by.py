#!/usr/bin/env python3
"""Everything in Aggregat that hangs on a project, so that a change there is compared with all of it.

  python3 scripts/cited_by.py ID [ID ..]        the entry's fields, then every fact, rule, incident and stock bug that cites the project
  python3 scripts/cited_by.py ID --aging        only the statements that a new version is likely to overtake
  python3 scripts/cited_by.py ID --words W ..   only the statements that hold one of these words (for the large projects: the names of
                                                the modules, functions or addresses that the diff touches)

Why: the full re-read of 2027-01-02 found 84 wrong or old statements, and most had been right when they were written. The project
had gone on ("not yet on a unit", "fixed, not released", "needs core 2.4"), its change was noted in the entry, and nobody went
back to the facts and incidents. Run this for every changed project, with the diff beside it (docs/UPDATING.md, "When a project
changes, go back to what we wrote"). Statements that age come first: open or untested fixes, "not yet", "only", versions, limits.
Reads the database, no network.
"""
from pathlib import Path
import re
import sys

import yaml

import items as kb

AGING = re.compile(r"\bnot (?:yet|released|flashed|built|tested|tried|confirmed|read|supported|stated)\b|\bno (?:fix|unit|release|longer)\b|\buntested\b|"
                   r"\bunreleased\b|\bstill\b|\bso far\b|\bopen\b|\bplanned\b|\bshelved\b|\bnewest\b|\bneeds (?:core|OS|base)\b|\bonly (?:OS|on|for|in)\b|"
                   r"\bemulat(?:or|ion)[- ]only\b|\bemulator only\b|\bfree\b|\bunused\b|\b[vV]?\d+\.\d+(?:\.\d+)?[a-z]?\b", re.I)
WAITING = re.compile(r"\*\*Fix checked:\*\* (?:emulator|source|open|not-stated|none)|\*\*Status:\*\* (?:open|not )")
FIELDS = ("summary", "story", "highlights", "figures", "good_to_know", "version", "base_os", "tested", "tested_note", "license", "install",
          "devices", "features", "contains", "relations", "described")


def blocks():
    """{incident or stock bug id: its whole text}; the database keeps the parts in columns."""
    out = {}
    for f in ("INCIDENTS.md", "STOCK-BUGS.md"):
        for b in re.split(r"(?m)^(?=### )", (kb.ROOT / "hardware" / f).read_text(encoding="utf-8"))[1:]:
            if m := re.match(r"### (I\d+|SB\d+)\b", b):
                out[m[1]] = re.split(r"(?m)^#{1,2} ", b[4:])[0]
    return out


def citing(everything, urls, pid, repo, name=""):
    """The items that cite the project (its id as source key, or a source whose URL is in its repository) or name it."""
    want = {r for r, _, _ in kb.repos_of(repo)}
    keys = {k for k, u in urls.items() if k == pid or want & {r for r, _, _ in kb.repos_of(u)}}
    names = [n for n in (pid, name) if len(n) >= 6 and not n.lower() in ("digitakt", "digitone", "syntakt", "octatrack")]
    named = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, names)) + r")(?![\w-])", re.I) if names else None
    return [i for i in everything if keys & set(i["keys"]) or named and named.search(f"{i['title']} {i['text']}")]


def ages(item, text):
    return bool(WAITING.search(text) or AGING.search(re.sub(r"`[^`]*`|\{[^}]*\}", " ", text)))


def main():
    args = sys.argv[1:]
    words = [w.lower() for w in args[args.index("--words") + 1:]] if "--words" in args else []
    args = [a for a in (args[:args.index("--words")] if words else args) if not a.startswith("-")]
    if not args:
        sys.exit(__doc__)
    projects = {p["id"]: p for p in yaml.safe_load((kb.ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"]}
    con = kb.connect()
    everything, urls, whole = kb.load(con), kb.source_urls(con), blocks()
    for pid in args:
        if pid not in projects:
            sys.exit(f"cited_by: {pid} is not an entry of data/projects.yml")
        p = projects[pid]
        print(f"# {pid}: {p['name']} ({p.get('repo') or 'no repo'})\n")
        if "--aging" not in sys.argv:
            for f in FIELDS:
                print(f"- {f}: {p[f] if p.get(f) else '(EMPTY: fill it, or write that the project does not say)'}")
            for m in p.get("own_mods") or []:
                print(f"- own mod {m['name']}: version {m.get('version')}, tested {m.get('tested')}, {m.get('what')}")
        rows = [(i, whole.get(i["id"], i["text"])) for i in citing(everything, urls, pid, p.get("repo"), p["name"])]
        if words:
            rows = [r for r in rows if any(w in r[1].lower() for w in words)]
        old = [r for r in rows if ages(*r)]
        groups = [("Likely to age: compare each with the project as it is today", old)]
        if "--aging" not in sys.argv:
            groups.append(("The other statements that cite it", [r for r in rows if r not in old]))
        for title, part in groups:
            print(f"\n## {title} ({len(part)})\n")
            for i, text in part:
                print(f"- `{i['id']}` [{i['evidence'] or 'untagged'}] {i['file']}:{i['line']}: {' '.join(text.split())}")
        print()


if __name__ == "__main__":
    main()
