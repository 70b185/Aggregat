#!/usr/bin/env python3
"""The mods a loader or platform ships itself (own_mods in data/projects.yml), one card each, and their dates.

  python3 scripts/own_mods.py          add new mods to state/own_mods.json with today's date (no network; rebuild.py runs it)
  python3 scripts/own_mods.py --fetch  also read each platform's git history for the day its mods last changed

state/own_mods.json: {"<platform>:<path or name>": {"first_seen": day we listed it, "updated": day of the last commit
in its folder}}. A commit that touches the folders of more than SWEEP mods (a licence header, a version pin for
everything) says nothing about one mod and is skipped, so such a commit does not push a whole platform to the top of
"Recently updated". build.py, export_db.py and site_pages.py read the file through load(), cards() and helpers().
"""
import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "own_mods.json"
SWEEP = 5
SINCE_DAYS = 45      # how far back --fetch looks; older dates stay as they were recorded


def key(p, m):
    return f"{p['id']}:{m.get('path') or m['name']}"


def load():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def helpers(p):
    """Modules that do nothing on their own (a core, a hook bus): named on the platform's page only."""
    return [m for m in p.get("own_mods") or [] if m.get("role") == "helper"]


def cards(p):
    """The platform's mods that get a card: no helpers, and none that is a catalogue entry itself (own_entry)."""
    return [m for m in p.get("own_mods") or [] if m.get("role") != "helper" and not m.get("own_entry")]


def first_name(author):
    """The first person an author field names: "gdeo607 (port); Alez22 (STRING)" -> "gdeo607"."""
    return re.split(r"\s*[(;,]", str(author or "").strip())[0]


def maker(p):
    return (p.get("made_by") or [first_name(p.get("author"))])[0]


def by_maker(p, author):
    """Is this mod by the platform's own author? A mod without an author field is."""
    return not author or first_name(author).lower() in {n.lower() for n in p.get("made_by") or [first_name(p.get("author"))]}


def mod_url(p, m):
    """The mod's folder in the platform's repo, or the repo."""
    repo = str(p.get("repo") or "")
    return f"{repo}/tree/HEAD/{m['path']}" if m.get("path") and repo.startswith("https://github.com/") else repo


def last_changes(log, paths, sweep=SWEEP):
    """{path: day} from `git log --format=@%cs --name-only`, newest first, without commits that touch many mods."""
    out, day, hit = {}, None, set()

    def close():
        if 0 < len(hit) <= sweep:
            for x in hit:
                out.setdefault(x, day)
    for line in log.splitlines():
        if line.startswith("@"):
            close()
            day, hit = line[1:], set()
        elif line:
            hit.update(x for x in paths if line.startswith(x.rstrip("/") + "/"))
    close()
    return out


def fetch(p, since):
    paths = [m["path"] for m in p["own_mods"] if m.get("path")]
    if not paths or not p.get("repo"):
        return {}
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", "--single-branch", f"--shallow-since={since}",
                            p["repo"], tmp + "/r"], capture_output=True, text=True)
        if r.returncode:       # nothing newer than `since`, or the repo does not answer: the recorded dates stay
            print(f"own mods: {p['id']}: no commits read, dates kept")
            return {}
        git = ["git", "-C", tmp + "/r"]
        # the oldest commits of a shallow clone look as if they added every file: leave them out
        cut = Path(tmp, "r", "shallow")
        skip = [f"^{s}" for s in cut.read_text().split()] if cut.exists() else []
        return last_changes(subprocess.run(git + ["log", "--no-renames", "--no-merges", "--format=@%cs", "--name-only", "HEAD", *skip],
                                           capture_output=True, text=True).stdout, paths)


def main():
    data = yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))
    old, new = load(), {}
    today = datetime.date.today()
    for p in data["projects"]:
        if not p.get("own_mods"):
            continue
        got = fetch(p, (today - datetime.timedelta(days=SINCE_DAYS)).isoformat()) if "--fetch" in sys.argv else {}
        for m in p["own_mods"]:
            e = dict(old.get(key(p, m)) or {"first_seen": today.isoformat()})
            if got.get(m.get("path")):
                e["updated"] = max(got[m["path"]], e.get("updated") or "")
            new[key(p, m)] = e
    STATE.write_text(json.dumps(dict(sorted(new.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"own mods: {len(new)} -> {STATE.relative_to(ROOT)}, {sum(1 for e in new.values() if e.get('updated'))} with a date")


if __name__ == "__main__":
    main()
