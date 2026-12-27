#!/usr/bin/env python3
"""Build export/aggregat.sqlite from export/aggregat.json. Standard library only.

The SQLite file is not kept in git (a binary that changed with every update and made every clone heavier);
export/aggregat.json holds the same tables as text and is the committed form. Whoever needs the database builds it
in a second or two:

  python3 mcp/make_db.py                 writes export/aggregat.sqlite next to the JSON
  python3 mcp/make_db.py IN.json OUT.sqlite

scripts/export_db.py calls build() with the tables it has just collected; the MCP server and the scripts that read the
database call ensure(), which builds the file when it is missing or older than the JSON. Deterministic: the same
JSON gives a byte-identical file.
"""
from pathlib import Path
import json
import os
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
JSON = ROOT / "export" / "aggregat.json"
DB = ROOT / "export" / "aggregat.sqlite"

SCHEMA = {
    "meta": "key TEXT PRIMARY KEY, value TEXT",
    "devices": "slug TEXT PRIMARY KEY, name TEXT, family TEXT, phase INTEGER, recovery TEXT, recovery_note TEXT",
    "projects": "id TEXT PRIMARY KEY, name TEXT, summary TEXT, author TEXT, kind TEXT, list TEXT, own_mods TEXT, library TEXT, devices TEXT, repo TEXT, "
                "license TEXT, status TEXT, base_os TEXT, version TEXT, last_activity TEXT, tested TEXT, tested_note TEXT, install TEXT, contains TEXT, features TEXT, brings TEXT, made_by TEXT, part_of TEXT, packs INTEGER, first_seen TEXT, notes TEXT, links TEXT, "
                "sources TEXT, owner TEXT, created TEXT, pushed TEXT, stars INTEGER, forks INTEGER, language TEXT, gh_fork INTEGER, gh_license TEXT, "
                "story TEXT, highlights TEXT, figures TEXT, good_to_know TEXT, version_short TEXT, os_short TEXT",
    "relations": "project TEXT, type TEXT, target TEXT, evidence TEXT",
    "rules": "id TEXT PRIMARY KEY, section TEXT, title TEXT, text TEXT, evidence TEXT, sources TEXT, devices TEXT, basis TEXT",
    "sources": "key TEXT PRIMARY KEY, what TEXT, url TEXT",
    "conflicts": "id TEXT PRIMARY KEY, status TEXT, topic TEXT, a TEXT, b TEXT, details TEXT, devices TEXT",
    "facts": "id INTEGER PRIMARY KEY, fid TEXT UNIQUE, file TEXT, line INTEGER, section TEXT, text TEXT, evidence TEXT, "
             "sources TEXT, devices TEXT, addresses TEXT, basis TEXT",
    "ram_tenancy": "device TEXT, space TEXT, start INTEGER, \"end\" INTEGER, user TEXT, use TEXT, os TEXT, evidence TEXT, sources TEXT",
    "addresses": "address TEXT, value INTEGER, fid TEXT, file TEXT, line INTEGER, section TEXT, devices TEXT, evidence TEXT",
    "goals": "id TEXT PRIMARY KEY, goal TEXT, status TEXT, moved_by TEXT",
    "tasks": "id TEXT PRIMARY KEY, task TEXT, devices TEXT, needs TEXT, effort TEXT, value TEXT, status TEXT",
    "hypotheses": "id TEXT PRIMARY KEY, goals TEXT, inference TEXT, derived_from TEXT, devices TEXT, test TEXT, "
                  "kind TEXT, status TEXT",
    "research_links": "item TEXT, goal TEXT, via TEXT",
    "participants": "project TEXT, repo TEXT",
    "incidents": "id TEXT PRIMARY KEY, \"group\" TEXT, title TEXT, unit TEXT, seen TEXT, cause TEXT, cause_found_by TEXT, "
                 "fix TEXT, status TEXT, fix_checked TEXT, severity TEXT, evidence TEXT, sources TEXT, rules TEXT, fact_file TEXT, devices TEXT, basis TEXT",
    "incident_rules": "incident TEXT, rule TEXT",
    "own_mods": "platform TEXT, name TEXT, author TEXT, devices TEXT, version TEXT, path TEXT, tested TEXT, note TEXT, origin TEXT, access TEXT, what TEXT, role TEXT, own_entry INTEGER, updated TEXT, published TEXT",
    "stock_os": "device TEXT, model TEXT, os TEXT, file TEXT, sha256 TEXT, released TEXT, sources TEXT, pinned_by TEXT, "
                "pinned_count INTEGER, other_sha256 TEXT",
    "os_support": "device TEXT, project TEXT, use TEXT, os TEXT, ported TEXT, evidence TEXT, note TEXT",
    "stock_bugs": "id TEXT PRIMARY KEY, title TEXT, device_os TEXT, area TEXT, symptom TEXT, \"trigger\" TEXT, cause TEXT, "
                  "workaround TEXT, test_tip TEXT, found_by TEXT, status TEXT, evidence TEXT, sources TEXT, incidents TEXT, devices TEXT, basis TEXT",
}


def columns(table):
    return [c.strip().split()[0].strip('"') for c in SCHEMA[table].split(",")]


def build(data, db_path):
    """Write the database at db_path from data, a dict of table name -> rows (the shape of aggregat.json; meta is a dict)."""
    db_path = Path(db_path)
    tmp = db_path.with_name(db_path.name + ".tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    for t, cols in SCHEMA.items():
        con.execute(f"CREATE TABLE {t} ({cols})")
    meta = data.get("meta") or {}
    con.executemany("INSERT INTO meta VALUES (?, ?)",
                    [(k, v if isinstance(v, str) else json.dumps(v)) for k, v in meta.items()])
    for t in SCHEMA:
        rows = data.get(t) or []
        if t == "meta" or not rows:
            continue
        cols = columns(t)
        con.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(cols))})", [[r.get(c) for c in cols] for r in rows])
    con.execute("CREATE INDEX stock_os_sha ON stock_os(sha256)")
    con.execute("CREATE INDEX addresses_value ON addresses(value)")
    # full-text search over facts, if this SQLite has FTS5
    try:
        con.execute("CREATE VIRTUAL TABLE facts_fts USING fts5(text, section, devices, content='facts', content_rowid='id')")
        con.execute("INSERT INTO facts_fts(rowid, text, section, devices) SELECT id, text, section, devices FROM facts")
    except sqlite3.OperationalError:
        pass
    con.commit()
    con.execute("VACUUM")
    con.close()
    os.replace(tmp, db_path)
    return db_path


def ensure(db_path=DB, json_path=JSON):
    """Return a database that is at least as new as the JSON, building it if needed. When the folder cannot be
    written (a read-only checkout), the file goes to the temp folder instead."""
    db_path, json_path = Path(db_path), Path(json_path)
    if not json_path.exists():
        if db_path.exists():
            return db_path
        raise RuntimeError(f"neither {db_path} nor {json_path} exists; run python3 scripts/export_db.py")
    if db_path.exists() and db_path.stat().st_mtime >= json_path.stat().st_mtime:
        return db_path
    data = json.loads(json_path.read_text(encoding="utf-8"))
    try:
        return build(data, db_path)
    except (OSError, sqlite3.OperationalError):
        alt = Path(tempfile.gettempdir()) / f"aggregat-{int(json_path.stat().st_mtime)}.sqlite"
        return alt if alt.exists() else build(data, alt)


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else JSON
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else DB
    build(json.loads(src.read_text(encoding="utf-8")), dst)
    print(f"wrote {dst}")
