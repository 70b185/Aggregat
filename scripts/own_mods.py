#!/usr/bin/env python3
"""The mods a loader or platform ships itself (own_mods in data/projects.yml), one card each, and their dates.

  python3 scripts/own_mods.py          add new mods to state/own_mods.json with today's date (no network; rebuild.py runs it)
  python3 scripts/own_mods.py --fetch  also read each platform's git history for the day its mods came out and last changed

state/own_mods.json: {"<platform>:<path or name>": {"first_seen": day we listed it, "updated": day of the last commit
in its folder, "published": day the folder first appeared in the public repo}}. A commit that touches the folders of more than SWEEP mods (a licence header, a version pin for
everything) says nothing about one mod and is skipped, so such a commit does not push a whole platform to the top of
the list. A folder that was only moved keeps its first day; one that comes out of a drafts folder came out on the day
it left it. build.py, export_db.py and site_pages.py read the file through load(), cards() and helpers().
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
DRAFTS = {"drafts", "_submissions"}      # folders where a platform keeps mods it has not released yet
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


def first_days(log, paths):
    """{path: day} from `git log --reverse --format=@%cs --name-status -M100%`: the day each folder first appeared.

    A folder moved under the same name keeps the day it had before, unless it comes out of a drafts folder.
    """
    names = {x.rstrip("/").rsplit("/", 1)[-1] for x in paths}
    born, day = {}, None

    def folders(f):
        """{rest of the path: folder} for every folder in the path that is named like one of the mods."""
        parts = f.split("/")
        return {"/".join(parts[i + 1:]): "/".join(parts[:i + 1]) for i, n in enumerate(parts[:-1]) if n in names}

    for line in log.splitlines():
        if line.startswith("@"):
            day = line[1:]
            continue
        cells = line.split("\t")
        if len(cells) < 2 or cells[0] == "D":
            continue
        moved = folders(cells[1]) if cells[0].startswith("R") else {}
        for rest, folder in folders(cells[-1]).items():
            src = moved.get(rest)
            if src and src.rsplit("/", 1)[-1] == folder.rsplit("/", 1)[-1] and not DRAFTS & set(src.split("/")):
                born[folder] = min(born.get(folder, day), born.get(src, day))
            else:
                born.setdefault(folder, day)
    return {x: born[x.rstrip("/")] for x in paths if x.rstrip("/") in born}


def fetch(p, since, whole=False):
    """({path: day of the last change}, {path: day it came out}); the second only with whole=True (the full history)."""
    paths = [m["path"] for m in p["own_mods"] if m.get("path")]
    if not paths or not p.get("repo"):
        return {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", "--single-branch",
                            *([] if whole else [f"--shallow-since={since}"]), p["repo"], tmp + "/r"], capture_output=True, text=True)
        if r.returncode:       # nothing newer than `since`, or the repo does not answer: the recorded dates stay
            print(f"own mods: {p['id']}: no commits read, dates kept")
            return {}, {}
        git = ["git", "-C", tmp + "/r"]
        # the oldest commits of a shallow clone look as if they added every file: leave them out
        cut = Path(tmp, "r", "shallow")
        skip = [f"^{s}" for s in cut.read_text().split()] if cut.exists() else []

        def log(*args):
            return subprocess.run(git + ["log", "--no-merges", "--format=@%cs", *args, "HEAD", *skip],
                                  capture_output=True, text=True).stdout
        return (last_changes(log("--no-renames", "--name-only"), paths),
                first_days(log("--reverse", "--name-status", "-M100%"), paths) if whole else {})


def main():
    data = yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))
    old, new = load(), {}
    today = datetime.date.today()
    meta = ROOT / "state" / "repo_meta.json"
    repos = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    for p in data["projects"]:
        if not p.get("own_mods"):
            continue
        # the day a mod came out never changes: the whole history is read only when a mod has none yet
        whole = any(m.get("path") and not old.get(key(p, m), {}).get("published") for m in p["own_mods"])
        got, out = fetch(p, (today - datetime.timedelta(days=SINCE_DAYS)).isoformat(), whole) if "--fetch" in sys.argv else ({}, {})
        # a history can be older than the repo it was published in: nothing came out before the repo did
        created = repos.get("/".join(str(p.get("repo") or "").lower().split("/")[-2:]), {}).get("created") or ""
        for m in p["own_mods"]:
            e = dict(old.get(key(p, m)) or {"first_seen": today.isoformat()})
            if got.get(m.get("path")):
                e["updated"] = max(got[m["path"]], e.get("updated") or "")
            if out.get(m.get("path")) and not e.get("published"):
                e["published"] = max(out[m["path"]], created)
            new[key(p, m)] = e
    STATE.write_text(json.dumps(dict(sorted(new.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"own mods: {len(new)} -> {STATE.relative_to(ROOT)}, {sum(1 for e in new.values() if e.get('updated'))} with a date")


if __name__ == "__main__":
    main()
