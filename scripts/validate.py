#!/usr/bin/env python3
"""Check the data before it is committed: schema, cross-references, generated files in sync.

  python3 scripts/validate.py            schema + cross-references (fast; needs PyYAML and jsonschema)
  python3 scripts/validate.py --sync     also rebuild everything and warn about generated files that changed (a
                                         warning, not an error: the scheduled Action regenerates them on master, and
                                         the feed and "new" dates depend on the commit itself)

Checks
  - data/projects.yml and data/candidates.yml against data/projects.schema.json
  - ids unique across both files; every device slug is in data/devices.yml; every relation target exists
  - mods and loaders in projects.yml say what was tested (`tested`)
  - every {source-key} cited in hardware/ resolves in hardware/SOURCES.md
  - data/stock-os.yml: devices, project ids and source keys exist; SHA-256 values are well formed and unique
  - every rule an incident names exists in hardware/AGENT-RULES.md; incident and stock-bug ids are unique; every incident says where its fix was checked
  - data/corrections.yml: no withdrawn claim stands in a hand-written file again; data/reviewed.yml names items that exist
  - hardware/AUDIT.md: a `differs` row from 2026-12-28 on says which other places were looked at
  - a rule or an incident that rests only on unpublished notes says "not independently checked"
  - no firmware-like binaries are tracked (the repository holds metadata only)
Exit code 1 on any error; warnings do not fail.
"""
from pathlib import Path
import datetime
import json
import re
import subprocess
import sys

import yaml

import find_places
import items

ROOT = Path(__file__).resolve().parent.parent
errors, warnings = [], []


FIX_CHECKED = ("unit", "emulator", "source", "not-stated", "open", "none")
SEVERITY = ("no-boot", "data-loss", "crash", "audio", "function", "none")      # worst first; agent_packs.py sorts by it


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def load_yaml(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def to_json(o):
    """YAML dates -> ISO strings, so the JSON schema sees what the scripts see."""
    if isinstance(o, dict):
        return {k: to_json(v) for k, v in o.items()}
    if isinstance(o, list):
        return [to_json(v) for v in o]
    if isinstance(o, (datetime.date, datetime.datetime)):
        return o.isoformat()
    return o


def check_schema(data, rel, relaxed=()):
    try:
        import jsonschema
    except ImportError:
        warn("jsonschema not installed (pip install jsonschema); schema check skipped")
        return
    schema = json.loads((ROOT / "data" / "projects.schema.json").read_text(encoding="utf-8"))
    req = schema["$defs"]["project"]["required"]
    schema["$defs"]["project"]["required"] = [r for r in req if r not in relaxed]
    v = jsonschema.Draft202012Validator(schema)
    for e in sorted(v.iter_errors(to_json(data)), key=lambda e: list(e.absolute_path)):
        path = list(e.absolute_path)
        where = rel
        if len(path) >= 2 and path[0] == "projects":
            pid = (data["projects"][path[1]] or {}).get("id", f"#{path[1]}")
            where += f" [{pid}] " + ".".join(str(p) for p in path[2:])
        err(f"{where}: {e.message}")


LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def broken_links():
    """(file, line, target) for every relative Markdown link whose target file or folder is missing."""
    out = []
    skip = ("export/context/", "p/", "d/")          # generated with absolute URLs, or HTML
    for f in sorted(ROOT.rglob("*.md")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith((".git/", ".pytest_cache/")) or rel.startswith(skip):
            continue
        text = f.read_text(encoding="utf-8")
        in_code = False
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
                if re.match(r"^(https?:|mailto:|#|\?|<)", target):
                    continue
                path = target.split("#")[0].split("?")[0]
                if path and not (f.parent / path).exists():
                    out.append((rel, n, target))
    return out


USES = {"patch", "donor", "analysis", "runs-on"}


def check_content():
    """Checks on what the pages say: withdrawn claims, corrections made in one place only, rules nobody else can check."""
    corrections = load_yaml("data/corrections.yml").get("corrections") or []
    for c in corrections:
        missing = [k for k in ("id", "date", "wrong", "right", "pattern") if not c.get(k)]
        if missing:
            err(f"data/corrections.yml {c.get('id')}: no {', '.join(missing)}")
            return
    for rel, line, c, sentence in find_places.withdrawn(corrections):
        err(f"{rel}:{line}: withdrawn claim '{c['id']}' ({c['date']}): \"{sentence.strip()[:120]}\". Right: {c['right']}")
    for p in load_yaml("data/reviewed.yml").get("pairs") or []:
        if len(p.get("ids") or []) < 2 or not p.get("date") or not p.get("note"):
            err(f"data/reviewed.yml: {p.get('ids')}: needs two or more ids, a date and a note")

    for m in items.ROW.finditer((ROOT / "hardware" / "AUDIT.md").read_text(encoding="utf-8")):
        date, item, _, verdict, note = m.groups()
        if verdict == "differs" and date >= "2026-12-28" and "other places:" not in note.lower():
            err(f"hardware/AUDIT.md {item} ({date}): a 'differs' row ends with 'Other places: ...' "
                f"(run python3 scripts/find_places.py '{item}' and say what you corrected there, or none)")

    private = {k for k, url in re.findall(r"(?m)^\| `?([a-z0-9][\w-]*)`? \|.*\| (\S+) \|\s*$", (ROOT / "hardware" / "SOURCES.md").read_text(encoding="utf-8")) if url == "-"}
    text = (ROOT / "hardware" / "AGENT-RULES.md").read_text(encoding="utf-8")
    for block in re.split(r"(?m)^(?=\*\*[A-G]\d+\.|## )", text):
        h = re.match(r"\*\*([A-G]\d+)\.", block)
        if h and items.basis(set(items.KEYS.findall(block)), private) == "private" and items.UNCHECKED not in block:
            err(f"hardware/AGENT-RULES.md {h.group(1)}: rests only on unpublished notes; write '({items.UNCHECKED})' at its end")
    for block in re.split(r"(?m)^(?=### |## )", (ROOT / "hardware" / "INCIDENTS.md").read_text(encoding="utf-8")):
        h = re.match(r"### (I\d+)\.", block)
        if h and items.basis(set(items.KEYS.findall(block)), private) == "private" and items.UNCHECKED not in block:
            err(f"hardware/INCIDENTS.md {h.group(1)}: rests only on unpublished notes; write '({items.UNCHECKED})' after its evidence")


def check_stock_os(devices, ids, known):
    rel = "data/stock-os.yml"
    data = load_yaml(rel)
    if not data.get("pinned_checked"):
        err(f"{rel}: pinned_checked (the date the pins were counted) is missing")
    seen = {}
    for d in data.get("devices") or []:
        dev = d.get("device")
        if dev not in devices:
            err(f"{rel}: unknown device {dev!r}")
        oses = set()
        for r in d.get("releases") or []:
            where = f"{rel} [{dev} {r.get('os')}]"
            for k in ("os", "file", "sha256", "sources"):
                if not r.get(k):
                    err(f"{where}: {k} is missing")
            for h in (r.get("sha256"), r.get("other_sha256")):
                if h and not re.fullmatch(r"[0-9a-f]{64}", str(h)):
                    err(f"{where}: {h!r} is not a lower-case SHA-256")
            h = r.get("sha256")
            if h in seen:
                err(f"{where}: SHA-256 also given for {seen[h]}")
            seen[h] = f"{dev} {r.get('os')}"
            key = (r.get("model"), r.get("os"))
            if key in oses:
                err(f"{where}: listed twice")
            oses.add(key)
            if r.get("released") and not r.get("released_note"):
                err(f"{where}: a release date needs released_note (where it comes from)")
            for k in r.get("sources") or []:
                if k not in known:
                    err(f"{where}: source key {k!r} is not in hardware/SOURCES.md")
            for i in r.get("pinned_by") or []:
                if i not in ids:
                    err(f"{where}: pinned_by {i!r} is not a catalogue id")
        versions = {r.get("os") for r in d.get("releases") or []}
        for s in d.get("support") or []:
            where = f"{rel} [{dev} support {s.get('id')}]"
            if s.get("id") not in ids:
                err(f"{where}: not a catalogue id")
            if s.get("use") not in USES:
                err(f"{where}: use must be one of {sorted(USES)}")
            if not s.get("os") or not s.get("evidence"):
                err(f"{where}: os and evidence are required")
            for v in s.get("os") or []:
                if v not in versions:
                    err(f"{where}: OS {v!r} has no release entry for {dev}")
            if s.get("ported"):
                try:
                    datetime.date.fromisoformat(str(s["ported"]))
                except ValueError:
                    err(f"{where}: ported {s['ported']!r} is not YYYY-MM-DD")


# Fields every entry first seen since this day must fill. A third of the 638 corrections of 2027-01-02 filled an empty field.
COMPLETE_SINCE = "2027-01-03"
COMPLETE = {True: ("version", "base_os", "tested", "license", "features", "good_to_know", "described"), False: ("version", "license", "features", "described")}


def main(sync=False):
    devices = {d["slug"] for d in load_yaml("data/devices.yml")["devices"]}
    proj = load_yaml("data/projects.yml")
    cand = load_yaml("data/candidates.yml")
    check_schema(proj, "data/projects.yml")
    check_schema(cand, "data/candidates.yml", relaxed=("sources", "story"))   # candidates are unverified by definition
    entries = [(p, "data/projects.yml") for p in proj["projects"] or []] + [(p, "data/candidates.yml") for p in cand["projects"] or []]
    ids = {}
    first_seen = json.loads((ROOT / "state" / "first_seen.json").read_text(encoding="utf-8"))
    for p, rel in entries:
        if p["id"] in ids:
            err(f"{rel}: duplicate id {p['id']} (also in {ids[p['id']]})")
        ids[p["id"]] = rel
    installs_via = {(p["id"], r["id"]) for p, _ in entries for r in p.get("relations") or [] if r["type"] == "mod_for"}
    for p, rel in entries:
        for d in p.get("devices") or []:
            if d not in devices:
                err(f"{rel} [{p['id']}]: unknown device {d!r} (add it to data/devices.yml)")
        for m in p.get("own_mods") or []:
            for d in m.get("devices") or []:
                if d not in devices:
                    err(f"{rel} [{p['id']}] own_mods {m['name']}: unknown device {d!r}")
            if m.get("access") not in (None, "beta"):
                err(f"{rel} [{p['id']}] own_mods {m['name']}: access {m['access']!r} is not 'beta' (leave it out for open mods)")
            if m.get("origin") and m["origin"] not in ids:
                err(f"{rel} [{p['id']}] own_mods {m['name']}: origin {m['origin']!r} is not a catalogue id")
            if m.get("own_entry") and (m.get("origin"), p["id"]) not in installs_via:
                err(f"{rel} [{p['id']}] own_mods {m['name']}: own_entry needs an `origin` whose entry has `mod_for` {p['id']}")
        if p.get("part_of") and p["part_of"] not in ids:
            err(f"{rel} [{p['id']}]: part_of {p['part_of']!r} is not a catalogue id")
        if p.get("packs") and (not p.get("contains") or not any(i == p["id"] for i, _ in installs_via)):
            err(f"{rel} [{p['id']}]: packs needs `contains` and a `mod_for` relation to its platform")
        for r in p.get("relations") or []:
            if r["id"] not in ids:
                err(f"{rel} [{p['id']}]: relation {r['type']} -> {r['id']!r}, which is not in the catalogue")
            if r["id"] == p["id"]:
                err(f"{rel} [{p['id']}]: relation to itself")
        if not p.get("devices"):
            warn(f"{rel} [{p['id']}]: no devices; it will not show under any device filter")
        if rel == "data/projects.yml" and p["kind"] in ("mod", "loader") and not p.get("tested") and not p.get("own_mods"):
            err(f"{rel} [{p['id']}]: a {p['kind']} needs `tested` (unit | partly | emulator | not-stated)")
        if rel == "data/projects.yml" and first_seen.get(p["id"], "9") >= COMPLETE_SINCE and p.get("status") not in ("unreachable", "request"):
            for f in COMPLETE[p["kind"] in ("mod", "loader")]:
                if not p.get(f):
                    err(f"{rel} [{p['id']}]: a new entry needs `{f}`; when the project does not say, write that (docs/UPDATING.md, \"Rules against drift\")")
        for f in ("story", "good_to_know"):
            if re.search(r"\d{4}-\d{2}-\d{2}|0x[0-9a-fA-F]{4}|https?://", str(p.get(f) or "")):
                err(f"{rel} [{p['id']}]: {f} holds a date, an address or a link; those belong in notes and links (docs/ENTRY-TEMPLATE.md)")
        if p.get("status") == "unverified" and rel == "data/projects.yml":
            err(f"{rel} [{p['id']}]: status unverified belongs in data/candidates.yml")

    ignore = load_yaml("data/ignore.yml").get("ignore") or []
    lower_repos = {re.sub(r"^https?://github\.com/", "", (p.get("repo") or "").lower()).rstrip("/") for p, _ in entries}
    for r in ignore:
        if str(r).lower() in lower_repos:
            warn(f"data/ignore.yml: {r} is ignored and catalogued at the same time")

    # source keys
    src = (ROOT / "hardware" / "SOURCES.md").read_text(encoding="utf-8")
    known = set(re.findall(r"^\|\s*([a-z0-9][a-z0-9-]*)\s*\|", src, re.M)) - {"key"}
    known |= set(ids)   # a catalogue id is a valid source key too: it points to the entry and its repo
    gen = ("DUPLICATES.md", "WEAK-EVIDENCE.md", "ADDRESS-MAP.md")
    for f in sorted((ROOT / "hardware").rglob("*.md")):
        if f.name in gen or f.name == "SOURCES.md":
            continue
        text = re.sub(r"```.*?```", "", f.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r"`[^`\n]*`", "", text)          # inline code may contain braces
        for n, line in enumerate(text.splitlines(), 1):
            for k in re.findall(r"(?<![\w$]){([a-z0-9][a-z0-9-]*)}", line):
                if k not in known:
                    err(f"{f.relative_to(ROOT)}:{n}: source key {{{k}}} is not in hardware/SOURCES.md")

    check_stock_os(devices, ids, known)
    check_content()

    # incidents, stock bugs, rules
    rules = set(re.findall(r"^\*\*([A-G]\d+)\.", (ROOT / "hardware" / "AGENT-RULES.md").read_text(encoding="utf-8"), re.M))
    inc = (ROOT / "hardware" / "INCIDENTS.md").read_text(encoding="utf-8")
    # new incidents appended at the end of the file all land in the last group (it happened to I185-I240)
    last = inc.split("\n## ")[-1]
    nums = sorted(int(n) for n in re.findall(r"(?m)^### I(\d+)\.", inc))
    tail = {int(n) for n in re.findall(r"(?m)^### I(\d+)\.", last)}
    if last.startswith("R.") and len(nums) >= 3 and set(nums[-3:]) <= tail:
        warn("hardware/INCIDENTS.md: the three newest incidents are all under R (recovery); "
             "put each one at the end of its own group (docs/UPDATING.md)")
    inc_ids = re.findall(r"^### (I\d+)\.", inc, re.M)
    for i in {x for x in inc_ids if inc_ids.count(x) > 1}:
        err(f"hardware/INCIDENTS.md: duplicate incident id {i}")
    for block in re.split(r"^(?=### )", inc, flags=re.M):
        h = re.match(r"^### (I\d+)\.", block)
        m = re.search(r"^- \*\*Rule[^:]*:\*\* (.+)$", block, re.M)
        fc = re.search(r"^- \*\*Fix checked:\*\* (\S+)\s*$", block, re.M)
        if h and not fc:
            err(f"hardware/INCIDENTS.md {h.group(1)}: no '- **Fix checked:** ...' line (unit, emulator, source, "
                "not-stated, open or none; see the file's intro)")
        elif h and fc.group(1) not in FIX_CHECKED:
            err(f"hardware/INCIDENTS.md {h.group(1)}: Fix checked '{fc.group(1)}' is not one of {', '.join(FIX_CHECKED)}")
        sv = re.search(r"^- \*\*Severity:\*\* (\S+)\s*$", block, re.M)
        if h and not sv:
            err(f"hardware/INCIDENTS.md {h.group(1)}: no '- **Severity:** ...' line ({', '.join(SEVERITY)}; see the file's intro)")
        elif h and sv.group(1) not in SEVERITY:
            err(f"hardware/INCIDENTS.md {h.group(1)}: Severity '{sv.group(1)}' is not one of {', '.join(SEVERITY)}")
        if h and m:
            for r in re.findall(r"\b([A-G]\d+)\b", m.group(1)):
                if r not in rules:
                    err(f"hardware/INCIDENTS.md {h.group(1)}: names rule {r}, which is not in AGENT-RULES.md")
    sb = re.findall(r"^### (SB\d+)\.", (ROOT / "hardware" / "STOCK-BUGS.md").read_text(encoding="utf-8"), re.M)
    for i in {x for x in sb if sb.count(x) > 1}:
        err(f"hardware/STOCK-BUGS.md: duplicate id {i}")

    # relative links in Markdown must point at files that exist (anchors are not checked)
    for f, n, target in broken_links():
        err(f"{f}:{n}: link to {target}, which does not exist")

    # metadata only: no binaries that look like firmware
    try:
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        tracked = []
    for t in tracked:
        if re.search(r"\.(syx|bin|hex|elf|img|fw|dfu|ldr)$", t, re.I):
            err(f"{t}: binary file types that could be firmware do not belong in this repository")

    if sync and not errors:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "rebuild.py")], check=True)
        diff = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
        noisy = ("feed.xml", "export/web/news.json", "state/first_seen.json")
        changed = [l[3:] for l in diff.splitlines() if l[3:] not in noisy]
        if changed:
            warn("generated files differ after a rebuild (run python3 scripts/rebuild.py and commit them, or let the "
                 "scheduled Action do it): " + ", ".join(changed[:20]) + (" ..." if len(changed) > 20 else ""))

    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print(f"validate: {len(entries)} entries, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sync="--sync" in sys.argv))
