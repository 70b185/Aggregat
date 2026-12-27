"""Every statement of the knowledge base as one list, for the scripts that check content (no command of its own).

load() returns facts, rules, incidents, stock bugs, conflicts and hypotheses in the same shape: id, kind, file, line,
text, evidence, keys (source keys), devices, basis and severity. repos_of() says which GitHub repositories a source key
stands for, audited() which items already have a row in hardware/AUDIT.md.

basis() says what a statement rests on:
  public   at least one source key that a reader can open
  private  only the maintainer's unpublished notes (a row in hardware/SOURCES.md whose URL is "-"); nobody else can check it
  none     no source key at all
Standard library only, so mcp/ and the GitHub Action can use it.
"""
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "hardware" / "AUDIT.md"
VERDICTS = ("confirmed", "differs", "source-gone", "cannot-check")
ROW = re.compile(r"^\| (\d{4}-\d{2}-\d{2}) \| `?([^|`]+?)`? \| ([^|]*) \| (" + "|".join(VERDICTS) + r") \| (.*) \|\s*$", re.M)
UNCHECKED = "not independently checked"          # the words that mark a statement nobody else can check
KEYS = re.compile(r"\{([a-z0-9][a-z0-9-]*)\}")
GITHUB = re.compile(r"github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?(?:/(?:blob|tree)/([^/\s|)#]+)(?:/([^\s|)#,]*))?)?(?=[\s|)#,/]|$)")


def split(s):
    return [x for x in str(s or "").split(",") if x]


def basis(keys, private):
    if not keys:
        return "none"
    return "private" if all(k in private for k in keys) else "public"


def private_keys(sources):
    """Source keys whose URL column is '-': unpublished notes. sources: rows with key and url."""
    return {s["key"] for s in sources if (s["url"] or "").strip() in ("", "-")}


def audited():
    """{item id: (date, verdict)} of the newest row per item in hardware/AUDIT.md."""
    out = {}
    if LOG.exists():
        for m in ROW.finditer(LOG.read_text(encoding="utf-8")):
            out[m.group(2).strip()] = (m.group(1), m.group(4))
    return out


def _lines(rel, pattern):
    """{id: line number} for the lines of a Markdown file that start an item."""
    rx = re.compile(pattern)
    path = ROOT / rel
    return {m.group(1): n for n, l in enumerate(path.read_text(encoding="utf-8").split("\n"), 1) if (m := rx.match(l))} if path.exists() else {}


def connect():
    sys.path.insert(0, str(ROOT / "mcp"))
    import make_db
    con = sqlite3.connect(make_db.ensure(ROOT / "export" / "aggregat.sqlite", ROOT / "export" / "aggregat.json"))
    con.row_factory = sqlite3.Row
    return con


def load(con):
    q = lambda sql: [dict(r) for r in con.execute(sql)]
    private = private_keys(q("SELECT key, url FROM sources"))
    out = []

    def add(kind, id_, file, line, text, row, keys=None, devices=None):
        keys = split(row.get("sources")) if keys is None else keys
        out.append({"id": id_, "kind": kind, "file": file, "line": line, "text": text, "evidence": row.get("evidence") or "",
                    "keys": keys, "devices": set(split(row.get("devices")) if devices is None else devices),
                    "basis": row.get("basis") or basis(keys, private), "severity": row.get("severity") or "", "section": row.get("section") or "",
                    "title": row.get("title") or ""})

    for r in q("SELECT * FROM facts ORDER BY file, line"):
        add("fact", r["fid"], r["file"], r["line"], r["text"], r)
    at = _lines("hardware/AGENT-RULES.md", r"\*\*([A-Z]\d+)\.")
    for r in q("SELECT * FROM rules"):
        add("rule", r["id"], "hardware/AGENT-RULES.md", at.get(r["id"], 1), r["text"], r)
    at = _lines("hardware/INCIDENTS.md", r"### (I\d+)\.")
    for r in q("SELECT * FROM incidents"):
        text = ". ".join(r[k].rstrip(".") for k in ("title", "unit", "seen", "cause", "fix", "status") if r[k])
        add("incident", r["id"], "hardware/INCIDENTS.md", at.get(r["id"], 1), text, r)
    at = _lines("hardware/STOCK-BUGS.md", r"### (SB\d+)\.")
    for r in q("SELECT * FROM stock_bugs"):
        text = ". ".join(r[k].rstrip(".") for k in ("title", "device_os", "symptom", "trigger", "cause", "workaround", "status") if r[k])
        add("stock-bug", r["id"], "hardware/STOCK-BUGS.md", at.get(r["id"], 1), text, r)
    at = _lines("hardware/CONFLICTS.md", r"\| ([OS]\d+) ")
    for r in q("SELECT * FROM conflicts"):
        text = " | ".join(r[k] for k in ("topic", "a", "b", "details") if r[k])
        add("conflict", r["id"], "hardware/CONFLICTS.md", at.get(r["id"], 1), text, r, keys=sorted(set(KEYS.findall(text))))
    at = _lines("hardware/HYPOTHESES.md", r"\| (H\d+) ")
    for r in q("SELECT * FROM hypotheses"):
        text = " | ".join(r[k] for k in ("inference", "derived_from", "devices", "test") if r[k])
        add("hypothesis", r["id"], "hardware/HYPOTHESES.md", at.get(r["id"], 1), text, r, keys=sorted(set(KEYS.findall(text))), devices=[])
    return out


def source_urls(con):
    """{key: URL text}. A catalogue id is a valid source key too: it stands for the entry's repository."""
    urls = {r[0]: r[1] or "" for r in con.execute("SELECT id, repo FROM projects")}
    urls.update({r[0]: r[1] or "" for r in con.execute("SELECT key, url FROM sources")})
    return urls


def repos_of(url):
    """[(owner/repo, ref or None, path or None)] for every GitHub address in a source's URL column."""
    return [(m.group(1).lower(), m.group(2), (m.group(3) or "").rstrip("/") or None) for m in GITHUB.finditer(url or "")]
