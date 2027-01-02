"""Tests for the generators and the MCP server. Run: python3 -m pytest -q tests

The generators work on the whole repository, so most tests run them on a copy in a temporary folder and look at the
output. Nothing here needs the network.
"""
from pathlib import Path
import datetime
import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(script, cwd, *args):
    r = subprocess.run([PY, str(cwd / "scripts" / script), *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, f"{script} failed:\n{r.stdout}\n{r.stderr}"
    return r.stdout


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    """A copy of the repository without git history, with a fresh export."""
    dst = tmp_path_factory.mktemp("repo") / "Aggregat"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    run("export_db.py", dst)
    run("agent_packs.py", dst)
    return dst


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def facts(repo):
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    rows = con.execute("SELECT fid, text, file, line FROM facts").fetchall()
    con.close()
    return rows


# ------------------------------------------------------------------ export_db
def test_export_is_deterministic(repo):
    before = {p: sha(repo / p) for p in ("export/aggregat.json", "export/aggregat.sqlite", "export/web/core.json", "export/web/facts.json")}
    run("export_db.py", repo)
    after = {p: sha(repo / p) for p in before}
    assert before == after


def test_fact_ids_unique_and_well_formed(repo):
    rows = facts(repo)
    fids = [r[0] for r in rows]
    assert len(rows) > 500
    assert len(fids) == len(set(fids))
    assert all("#" in f and len(f.split("#")[1]) >= 8 for f in fids)


def test_fact_ids_survive_moved_lines(tmp_path, repo):
    """Inserting text above a fact moves its line number but must not change its id."""
    copy = tmp_path / "Aggregat"
    shutil.copytree(repo, copy)
    target = copy / "hardware" / "devices" / "digitone-2.md"
    lines = target.read_text(encoding="utf-8").split("\n")
    first_h2 = next(i for i, l in enumerate(lines) if l.startswith("## "))
    lines[first_h2:first_h2] = ["## Inserted section", "", "Some prose without bullets.", ""]
    target.write_text("\n".join(lines), encoding="utf-8")
    run("export_db.py", copy)
    old = {r[0]: r[3] for r in facts(repo) if r[2].endswith("digitone-2.md")}
    new = {r[0]: r[3] for r in facts(copy) if r[2].endswith("digitone-2.md")}
    assert set(old) == set(new)
    moved = [f for f in old if old[f] > first_h2]
    assert moved and all(new[f] == old[f] + 4 for f in moved)


def test_address_index_matches_facts(repo):
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    n = con.execute("SELECT COUNT(*) FROM addresses").fetchone()[0]
    bad = con.execute("SELECT COUNT(*) FROM addresses a LEFT JOIN facts f ON f.fid = a.fid WHERE f.fid IS NULL").fetchone()[0]
    sample = con.execute("SELECT address, value FROM addresses LIMIT 50").fetchall()
    con.close()
    assert n > 100 and bad == 0
    assert all(int(a, 16) == v for a, v in sample)


def test_web_split_has_everything_but_facts(repo):
    core = json.loads((repo / "export" / "web" / "core.json").read_text(encoding="utf-8"))
    full = json.loads((repo / "export" / "aggregat.json").read_text(encoding="utf-8"))
    assert "facts" not in core
    # addresses and own_mods are derived tables: the website reads them from facts and from projects[].own_mods
    assert set(full) - set(core) == {"facts", "addresses", "own_mods"}
    assert len(json.loads((repo / "export" / "web" / "facts.json").read_text(encoding="utf-8"))) == len(full["facts"])


# ------------------------------------------------------------------ agent_packs
def test_context_pack_per_device(repo):
    import yaml
    slugs = [d["slug"] for d in yaml.safe_load((repo / "data" / "devices.yml").read_text())["devices"]]
    for s in slugs:
        brief = (repo / "export" / "context" / f"{s}-brief.md").read_text(encoding="utf-8")
        full = (repo / "export" / "context" / f"{s}.md").read_text(encoding="utf-8")
        assert "## 1. Safety rules" in brief and "**A1**" in brief
        assert len(brief) / 4 <= 12_000, f"{s}-brief.md is over the brief limit"
        assert len(full) >= len(brief)
        assert "](../" not in full.replace("[`../", "")   # relative links are resolved to absolute URLs


def test_agent_packs_deterministic(repo):
    files = sorted((repo / "export" / "context").glob("*.md")) + [repo / "llms.txt", repo / "hardware" / "ADDRESS-MAP.md"]
    before = {f: sha(f) for f in files}
    run("agent_packs.py", repo)
    assert before == {f: sha(f) for f in files}


def test_llms_txt_format(repo):
    t = (repo / "llms.txt").read_text(encoding="utf-8")
    assert t.startswith("# Aggregat\n\n> ")
    assert "## Context packs" in t and "-brief.md" in t


# ------------------------------------------------------------------ validate
def test_validate_passes_on_repo():
    r = subprocess.run([PY, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_validate_catches_bad_data(tmp_path):
    copy = tmp_path / "Aggregat"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "export"))
    p = copy / "data" / "projects.yml"
    t = p.read_text(encoding="utf-8")
    t = t.replace("devices: [digitakt, digitone, digitakt-2", "devices: [no-such-device, digitone, digitakt-2", 1)
    t = t.replace("  - id: elekloader\n", "  - id: elekloader\n    colour: red\n", 1)
    p.write_text(t, encoding="utf-8")
    r = subprocess.run([PY, str(copy / "scripts" / "validate.py")], capture_output=True, text=True)
    assert r.returncode == 1
    assert "no-such-device" in r.stdout and "colour" in r.stdout


# ------------------------------------------------------------------ MCP server
def mcp_session(messages, db):
    env = {"AGGREGAT_DB": str(db), "PATH": "/usr/bin:/bin"}
    inp = "\n".join(json.dumps(m) for m in messages) + "\n"
    r = subprocess.run([PY, str(ROOT / "mcp" / "aggregat_mcp.py")], input=inp, capture_output=True, text=True, env=env, timeout=60)
    return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]


def test_mcp_protocol(repo):
    db = repo / "export" / "aggregat.sqlite"
    out = mcp_session([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                       "clientInfo": {"name": "t", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "search_facts", "arguments": {"query": "recovery", "device": "DN2"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "sql_query", "arguments": {"sql": "DROP TABLE facts"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "nope"},
    ], db)
    by_id = {m["id"]: m for m in out}
    assert set(by_id) == {1, 2, 3, 4, 5}            # the notification gets no answer
    assert by_id[1]["result"]["protocolVersion"] == "2025-06-18"
    names = {t["name"] for t in by_id[2]["result"]["tools"]}
    assert {"search_facts", "preflight", "check_address", "context_pack"} <= names
    res = json.loads(by_id[3]["result"]["content"][0]["text"])
    assert res["device"] == "digitone-2" and res["count"] > 0
    assert by_id[4]["result"]["isError"] is True
    assert by_id[5]["error"]["code"] == -32601


@pytest.mark.parametrize("name,slug", [("DN2", "digitone-2"), ("Digitakt II", "digitakt-2"), ("digitakt", "digitakt"),
                                       ("Syntakt", "syntakt"), ("A4", "analog-four-keys")])
def test_mcp_device_names(repo, monkeypatch, name, slug):
    monkeypatch.setenv("AGGREGAT_DB", str(repo / "export" / "aggregat.sqlite"))
    sys.path.insert(0, str(ROOT / "mcp"))
    import importlib
    import aggregat_mcp
    importlib.reload(aggregat_mcp)
    assert aggregat_mcp.dev_slug(name) == slug


def test_mcp_device_filter_is_exact(repo, monkeypatch):
    """'digitakt' must not match facts that only name 'digitakt-2'."""
    monkeypatch.setenv("AGGREGAT_DB", str(repo / "export" / "aggregat.sqlite"))
    sys.path.insert(0, str(ROOT / "mcp"))
    import importlib
    import aggregat_mcp
    importlib.reload(aggregat_mcp)
    res = aggregat_mcp.search_facts("SHARC", device="digitakt", limit=100)
    assert all("digitakt" in f["devices"].split(",") for f in res["facts"])


# ------------------------------------------------------------------ RAM tenancy, feed, share pages
def test_ram_tenancy_parsed(repo):
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    rows = con.execute('SELECT device, start, "end", user FROM ram_tenancy').fetchall()
    con.close()
    assert len(rows) > 30
    assert {r[0] for r in rows} == {"digitone-2", "digitakt-2", "model-cycles", "octatrack", "analog-rytm", "syntakt", "analog-four-keys", "digitone", "digitakt", "analog-heat"}
    assert all(e is None or e > s for _, s, e, _ in rows)
    assert any(u == "elekloader" and s == 0x47F00000 for _, s, _, u in rows)


def test_overlaps_listed(repo):
    t = (repo / "hardware" / "ADDRESS-MAP.md").read_text(encoding="utf-8")
    assert "## RAM tenancy overlaps" in t
    assert "armio" in t.split("## RAM tenancy overlaps")[1]


def test_mcp_ram_users(repo, monkeypatch):
    monkeypatch.setenv("AGGREGAT_DB", str(repo / "export" / "aggregat.sqlite"))
    sys.path.insert(0, str(ROOT / "mcp"))
    import importlib
    import aggregat_mcp
    importlib.reload(aggregat_mcp)
    res = aggregat_mcp.ram_users("DN2", "1.12")
    assert res["ranges"]
    # dn2-cfw and elekloader are disjoint on 1.12; the only overlaps are with Modwerk's proposed DN2 development
    # stack (2026-11-29), which shares dn2-cfw's range, and TELOS 0.4's link staging and heap (2026-12-02), which lie
    # inside dn2-cfw's mod area (separate firmwares). digitone-2-modding-skill's own mods start at 0x46800000 like dn2-cfw
    # (2027-01-02); they are another separate firmware.
    assert all("Modwerk" in o["a"] + o["b"] or "TELOS" in o["a"] + o["b"] or "digitone-2-modding-skill" in o["a"] + o["b"]
                   for o in res["overlaps"])
    assert not any("elekloader" in o["a"] + o["b"] for o in res["overlaps"])
    assert aggregat_mcp.ram_users("DN2", "1.11")["overlaps"]
    hit = aggregat_mcp.check_address("0x47f00010", device="DN2")
    assert any(t["user"] == "elekloader" for t in hit["ram_tenancy"])


def test_feed_and_share_pages(repo):
    run("feed.py", repo)
    run("site_pages.py", repo)
    import xml.etree.ElementTree as ET
    root = ET.parse(repo / "feed.xml").getroot()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    assert root.find("a:title", ns) is not None and root.findall("a:entry", ns)
    news = json.loads((repo / "export" / "web" / "news.json").read_text(encoding="utf-8"))
    assert news and all({"date", "type", "title", "link"} <= set(e) for e in news)
    page = (repo / "p" / "elekloader" / "index.html").read_text(encoding="utf-8")
    assert 'property="og:title"' in page and "?p=elekloader" in page
    assert "http-equiv" not in page and "location.replace" not in page       # a real page, not a redirect
    assert "<h1>" in page and "Mods it ships" in page
    dev = (repo / "d" / "digitakt-2" / "index.html").read_text(encoding="utf-8")
    assert "<h1>Digitakt II" in dev and "../../p/" in dev and "?t=mods&amp;d=digitakt-2" in dev
    sitemap = (repo / "sitemap.xml").read_text(encoding="utf-8")
    assert "/d/digitakt-2/</loc>" in sitemap and "/p/elekloader/</loc>" in sitemap
    ET.parse(repo / "sitemap.xml")


def test_every_device_has_a_recovery_status(repo):
    core = json.loads((repo / "export" / "web" / "core.json").read_text(encoding="utf-8"))
    assert all(d["recovery"] in ("proven", "reported", "documented", "unknown") for d in core["devices"])


# ------------------------------------------------------------------ anchor_translate (synthetic images, no firmware)
def test_anchor_translate(tmp_path):
    import random
    sys.path.insert(0, str(ROOT / "scripts"))
    import anchor_translate as at
    rnd = random.Random(7)
    blob = lambda n: bytes(rnd.randrange(256) for _ in range(n))
    a, b, c = blob(6000), blob(5000), blob(7000)
    changed_old, changed_new = blob(300), blob(420)          # a function that was rewritten and grew by 120 bytes
    old = a + changed_old + b + bytes(512) + c               # zero padding in the middle
    new = a + changed_new + b + bytes(512) + blob(64) + c    # and 64 new bytes before the last part
    anchors = at.build_map(old, new)
    segs = at.segments(anchors)
    assert [s[2] for s in segs] == [0, 120, 184]
    # inside the unchanged first part: exact, no shift
    assert at.translate(1000, old, new, anchors) == (1000, "exact")
    # inside the second part: moved by 120
    assert at.translate(6000 + 300 + 2000, old, new, anchors)[0] == 6000 + 300 + 2000 + 120
    # in the zero padding between two parts that moved differently: must not guess
    j, how = at.translate(6000 + 300 + 5000 + 256, old, new, anchors)
    assert j is None and how.startswith("ambiguous")
    # in the rewritten function: the bytes are gone; anchors on both sides disagree
    j, how = at.translate(6000 + 150, old, new, anchors)
    assert j is None and how.startswith("ambiguous")
    # command line, with a base address
    (tmp_path / "old.bin").write_bytes(old)
    (tmp_path / "new.bin").write_bytes(new)
    r = subprocess.run([PY, str(ROOT / "scripts" / "anchor_translate.py"), str(tmp_path / "old.bin"), str(tmp_path / "new.bin"),
                        "--base", "0x40000400", hex(0x40000400 + 8000)], capture_output=True, text=True)
    assert r.returncode == 0 and f"0x{0x40000400 + 8000 + 120:08x}" in r.stdout


# ------------------------------------------------------------------ stock OS register
def test_stock_os_page_and_tables(repo):
    """Every OS file in data/stock-os.yml reaches the page and the database, and the page is deterministic."""
    import yaml
    data = yaml.safe_load((repo / "data" / "stock-os.yml").read_text(encoding="utf-8"))
    run("stock_os.py", repo)
    page = repo / "hardware" / "STOCK-OS.md"
    first = sha(page)
    run("stock_os.py", repo)
    assert sha(page) == first
    text = page.read_text(encoding="utf-8")
    hashes = [r["sha256"] for d in data["devices"] for r in d["releases"]]
    assert all(h in text for h in hashes)
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    assert sorted(r[0] for r in con.execute("SELECT sha256 FROM stock_os")) == sorted(hashes)
    n = sum(len(d.get("support") or []) for d in data["devices"])
    assert con.execute("SELECT count(*) FROM os_support").fetchone()[0] == n
    con.close()


def test_ecosystem_stats_page(repo):
    """The numbers page is deterministic, names every device and agrees with the database on the incident count."""
    run("ecosystem_stats.py", repo)
    page = repo / "research" / "ECOSYSTEM-STATS.md"
    first = sha(page)
    run("ecosystem_stats.py", repo)
    assert sha(page) == first
    text = page.read_text(encoding="utf-8")
    assert text.startswith("<!-- generated by scripts/ecosystem_stats.py")
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    assert all(f"| {name} |" in text for (name,) in con.execute("SELECT name FROM devices"))
    n = con.execute("SELECT count(*) FROM incidents").fetchone()[0]
    con.close()
    assert f"of the {n} incidents" in text


def test_every_incident_says_where_its_fix_was_checked(repo):
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    vals = {c for (c,) in con.execute("SELECT fix_checked FROM incidents")}
    con.close()
    assert vals <= {"unit", "emulator", "source", "not-stated", "open", "none"}


def test_every_incident_has_a_severity(repo):
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    vals = {c for (c,) in con.execute("SELECT severity FROM incidents")}
    assert vals and vals <= {"no-boot", "data-loss", "crash", "audio", "function", "none"}
    brief = (repo / "export" / "context" / "octatrack-brief.md").read_text(encoding="utf-8")
    assert "[crash]" in brief and "[function]" in brief and "more: I" in brief


def test_validate_catches_missing_fix_checked(tmp_path):
    dst = tmp_path / "Aggregat"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "export"))
    inc = dst / "hardware" / "INCIDENTS.md"
    text = inc.read_text(encoding="utf-8")
    inc.write_text(text.replace("- **Fix checked:** ", "- **Fix checked:** maybe-", 1), encoding="utf-8")
    r = subprocess.run([PY, str(dst / "scripts" / "validate.py")], cwd=dst, capture_output=True, text=True)
    assert r.returncode != 0 and "Fix checked 'maybe-" in r.stdout + r.stderr


def test_fixes_waiting_reach_the_change_report(repo):
    sys.path.insert(0, str(repo / "scripts"))
    from ecosystem_stats import WAITING, incidents_by_project
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    by = incidents_by_project(con)
    con.close()
    assert any(c in WAITING for v in by.values() for _, c in v)
    text = (repo / "research" / "ECOSYSTEM-STATS.md").read_text(encoding="utf-8")
    assert "## Fixes waiting for a unit" in text


def test_validate_catches_bad_stock_os(tmp_path):
    dst = tmp_path / "Aggregat"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "export"))
    p = dst / "data" / "stock-os.yml"
    p.write_text(p.read_text(encoding="utf-8").replace("{id: elekloader, use: patch", "{id: no-such-project, use: patch", 1),
                 encoding="utf-8")
    r = subprocess.run([PY, str(dst / "scripts" / "validate.py")], cwd=dst, capture_output=True, text=True)
    assert r.returncode == 1 and "no-such-project" in r.stdout + r.stderr


def test_mcp_check_ram(repo, monkeypatch):
    import importlib
    monkeypatch.setenv("AGGREGAT_DB", str(repo / "export" / "aggregat.sqlite"))
    sys.path.insert(0, str(ROOT / "mcp"))
    import aggregat_mcp
    importlib.reload(aggregat_mcp)
    # I215: a chunk kept at its 1.11 place lies inside stock's DMA buffers on 1.12
    res = aggregat_mcp.check_ram("DN2", ["0x46708000-0x46708140"], "1.12")["results"][0]
    assert res["hits_stock"] and res["overlaps"][0]["user"] == "stock"
    # the uncached alias names the same bytes
    alias = aggregat_mcp.check_ram("DN2", ["0x4e708000+0x140"], "1.12")["results"][0]
    assert alias["range"] == res["range"] and alias["hits_stock"]
    # a row for '1.73/1.74' applies to 1.74
    assert aggregat_mcp.os_matches("1.73/1.74", "1.74") and not aggregat_mcp.os_matches("1.11", "1.12")
    assert "nothing was checked" in aggregat_mcp.check_ram("Monomachine", ["0x40000000+4"])["note"]
    with pytest.raises(ValueError):
        aggregat_mcp.check_ram("DN2", ["0x20-0x10"])


def test_mcp_rules_query(repo, monkeypatch):
    import importlib
    monkeypatch.setenv("AGGREGAT_DB", str(repo / "export" / "aggregat.sqlite"))
    sys.path.insert(0, str(ROOT / "mcp"))
    import aggregat_mcp
    importlib.reload(aggregat_mcp)
    every = aggregat_mcp.rules_for("DN2")["count"]
    some = aggregat_mcp.rules_for("DN2", query="USB")
    assert 0 < some["count"] < every
    assert all("usb" in r["text"].lower() for r in some["rules"])


MYBB_THREAD = """<html><body>
<div class="post " style="" id="post_301"><a href="https://github.com/someone/heatfx-mod">repo</a></div>
<div class="post " style="" id="post_305">see https://github.com/orgs/elektron and github.com/a/b.git</div>
<div class="pagination"><a href="thread-92-analog-heat-fx-multimode-beta-0-1.html?page=2">2</a>
<a href="showthread.php?tid=92&amp;page=3">3</a><a href="thread-17.html?page=9">other thread</a></div>
<span>Users browsing this thread: 4 Guest(s)</span></body></html>"""


def test_page_fingerprint_counts_posts_pages_and_repo_links():
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_updates as cu
    url = "https://elektronmods.com/thread-92-analog-heat-fx-multimode-beta-0-1"
    files = cu.page_fingerprint(MYBB_THREAD, url)
    assert set(files) == {"post 301", "post 305", "pages 3", "link github.com/someone/heatfx-mod"}
    # online users and other threads' pages do not count
    assert cu.page_fingerprint(MYBB_THREAD.replace("4 Guest", "9 Guest"), url) == files
    with pytest.raises(RuntimeError):
        cu.page_fingerprint("<html>no posts</html>", url)


def test_check_page_reports_new_posts_and_links():
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_updates as cu
    t = {"repo": "https://elektronmods.com/thread-92-x", "watch": ["posts"], "kind": "page"}
    first = cu.check_page("p", t, None, fetch=lambda u: MYBB_THREAD)
    assert first["status"] == "new"
    prev = {"head": first["head"], "files": first["files"]}
    assert cu.check_page("p", t, prev, fetch=lambda u: MYBB_THREAD)["status"] == "unchanged"
    more = MYBB_THREAD.replace("</body>", '<div id="post_310">https://github.com/x/y</div></body>')
    r = cu.check_page("p", t, prev, fetch=lambda u: more)
    assert r["status"] == "changed" and r["added"] == ["link github.com/x/y", "post 310"]
    def down(u):
        raise OSError("blocked")
    assert cu.check_page("p", t, prev, fetch=down)["status"] == "error"


def test_forum_only_candidates_are_watched():
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_updates as cu
    targets, _ = cu.load_targets()
    assert targets["heatfx-multimode"]["kind"] == "page"
    assert cu.is_page("https://elektronmods.com/thread-92-x") and not cu.is_page("https://elektronauts.com/t/x")


def test_validate_catches_bad_severity(tmp_path):
    dst = tmp_path / "Aggregat"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "export"))
    inc = dst / "hardware" / "INCIDENTS.md"
    text = inc.read_text(encoding="utf-8")
    inc.write_text(text.replace("- **Severity:** ", "- **Severity:** maybe-", 1), encoding="utf-8")
    r = subprocess.run([PY, str(dst / "scripts" / "validate.py")], cwd=dst, capture_output=True, text=True)
    assert r.returncode != 0 and "Severity 'maybe-" in r.stdout + r.stderr


def test_gaps_report(repo):
    run("gaps.py", repo)
    page = repo / "state" / "GAPS.md"
    first = sha(page)
    run("gaps.py", repo)
    assert sha(page) == first
    text = page.read_text(encoding="utf-8")
    assert text.startswith("<!-- generated by scripts/gaps.py") and "| base OS |" in text and "../p/" in text


def test_audit_sample_and_totals(repo):
    """One seed gives one sample, audited items are left out, and the numbers page counts the log's rows."""
    a = subprocess.run([PY, str(repo / "scripts" / "audit_sample.py"), "--seed", "t"], capture_output=True, text=True, check=True).stdout
    b = subprocess.run([PY, str(repo / "scripts" / "audit_sample.py"), "--seed", "t"], capture_output=True, text=True, check=True).stdout
    assert a == b
    a, entries = a.split("\n## Entries")
    assert a.count("\n- `") == 15 and entries.count("\n- `") == 3
    assert "\n## Rules\n" in a and "\n## Incidents that stopped a unit or lost data\n" in a and "\n## Random\n" in a
    log = (repo / "hardware" / "AUDIT.md").read_text(encoding="utf-8")
    done = re.findall(r"^\| \d{4}-\d{2}-\d{2} \| `?([^|`]+?)`? \|", log, re.M)
    assert done and not any(f"- `{i}`" in a for i in done)
    run("ecosystem_stats.py", repo)
    stats = (repo / "research" / "ECOSYSTEM-STATS.md").read_text(encoding="utf-8")
    assert f"## Audit" in stats and f"{len(done)} so far" in stats and "Drawn at random" in stats


def test_private_sources_are_marked(repo):
    """What rests only on unpublished notes says so in the database, the context pack and the MCP answer."""
    import sqlite3
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    private = {k for k, u in con.execute("SELECT key, url FROM sources") if u == "-"}
    assert private
    for table in ("rules", "facts", "incidents", "stock_bugs"):
        for keys, basis in con.execute(f"SELECT sources, basis FROM {table}"):
            keys = set(filter(None, (keys or "").split(",")))
            assert basis == ("none" if not keys else "private" if keys <= private else "public")
    brief = (repo / "export" / "context" / "digitakt-2-brief.md").read_text(encoding="utf-8")
    assert re.search(r"\*\*A25\*\*.*\(not independently checked\)", brief)
    out = subprocess.run([PY, str(repo / "mcp" / "aggregat_mcp.py"), "--call", "rules_for", '{"device": "DT2", "query": "guard each block"}'],
                         capture_output=True, text=True, check=True).stdout
    assert "not independently checked: rests only on unpublished notes" in out


def test_withdrawn_claims_do_not_come_back(repo, tmp_path):
    """Every pattern of data/corrections.yml catches its own wrong claim and lets a sentence through that calls it wrong."""
    import yaml
    sys.path.insert(0, str(ROOT / "scripts"))
    import find_places
    page = repo / "hardware" / "common" / "memory-maps.md"
    before = page.read_text(encoding="utf-8")
    try:
        page.write_text(before + "\n- Reply words `670-676` are free for mod data on the DT2. `[hw]`\n", encoding="utf-8")
        r = subprocess.run([PY, str(repo / "scripts" / "validate.py")], capture_output=True, text=True)
        assert r.returncode and "withdrawn claim 'reply-words-free'" in r.stdout
        page.write_text(before + "\n- Until 2026-12-27 we said that words `670-676` are free. That was wrong.\n", encoding="utf-8")
        assert "reply-words-free" not in subprocess.run([PY, str(repo / "scripts" / "validate.py")], capture_output=True, text=True).stdout
    finally:
        page.write_text(before, encoding="utf-8")
    for c in yaml.safe_load((ROOT / "data" / "corrections.yml").read_text(encoding="utf-8"))["corrections"]:
        assert re.search(c["pattern"], c["wrong"], re.I), c["id"]
        assert not re.search(c["pattern"], c["right"], re.I) or find_places.said_wrong(c["right"]), c["id"]


def test_differs_row_names_the_other_places(repo):
    log = repo / "hardware" / "AUDIT.md"
    before = log.read_text(encoding="utf-8")
    try:
        log.write_text(before + "| 2099-01-04 | A1 | digikit | differs | a number was wrong |\n", encoding="utf-8")
        assert "Other places" in subprocess.run([PY, str(repo / "scripts" / "validate.py")], capture_output=True, text=True).stdout
    finally:
        log.write_text(before, encoding="utf-8")


def test_find_places(tmp_path):
    """An address is found in the other files that carry it, also when a correction took it out of only one of them."""
    for d in ("scripts", "mcp", "data", "hardware", "research", "docs"):
        shutil.copytree(ROOT / d, tmp_path / d, ignore=shutil.ignore_patterns("__pycache__"))
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.org", *a], check=True, capture_output=True)
    git("init", "-q"), git("add", "-A"), git("commit", "-qm", "t")
    page = tmp_path / "hardware" / "STOCK-BUGS.md"
    page.write_text(page.read_text(encoding="utf-8").replace("0x400d24d0", "0x400d24e0"), encoding="utf-8")
    out = subprocess.run([PY, str(tmp_path / "scripts" / "find_places.py"), "--diff"], capture_output=True, text=True, check=True).stdout
    assert "0x400d24d0 (taken out of hardware/STOCK-BUGS.md)" in out
    assert "hardware/common/memory-maps.md" in out and "hardware/devices/octatrack.md" in out


def test_contradictions(repo):
    """Deterministic, and a range one page calls free while another uses it is reported."""
    page, run_ = repo / "state" / "CONTRADICTIONS.md", lambda: run("contradictions.py", repo)
    run_()
    first = sha(page)
    run_()
    assert sha(page) == first
    sys.path.insert(0, str(ROOT / "scripts"))
    import contradictions
    base = {"kind": "fact", "file": "f", "line": 1, "evidence": "doc", "keys": [], "devices": {"octatrack"}, "basis": "public", "severity": "", "section": "", "title": ""}
    con = sqlite3.connect(repo / "export" / "aggregat.sqlite")
    con.row_factory = sqlite3.Row
    free, used = contradictions.claims([{**base, "id": "a", "text": "RAM `0x46111000-0x46112000` is free for mods."},
                                        {**base, "id": "b", "text": "Stock overwrites `0x46111800-0x46111900` at every load."}], con)
    assert [x[2] for x in free] == ["a"] and used[0][2] == "b"


def test_source_check_tokens():
    """What the source check looks up: addresses, numbers and code names, no dates, no keys, no rounded values."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_sources
    t = check_sources.tokens("The table at `0x400D24D0` has 2,064 bytes, read by `delay_update` since 2026-12-27, about 9000 times. {octabam-1227}")
    assert ("address", "400d24d0") in t and ("number", "2064") in t and ("name", "delay_update") in t
    assert not any(v in ("2026", "1227", "9000") for _, v in t)


def test_database_is_built_from_the_json(repo, tmp_path):
    """export/aggregat.sqlite is not in git: mcp/make_db.py rebuilds the same file from export/aggregat.json."""
    sys.path.insert(0, str(repo / "mcp"))
    import importlib
    make_db = importlib.import_module("make_db")
    src, built = repo / "export" / "aggregat.json", repo / "export" / "aggregat.sqlite"
    again = make_db.build(json.loads(src.read_text(encoding="utf-8")), tmp_path / "again.sqlite")
    assert sha(again) == sha(built)
    missing = tmp_path / "x" / "aggregat.sqlite"
    missing.parent.mkdir()
    shutil.copy(src, missing.with_name("aggregat.json"))
    assert make_db.ensure(missing, missing.with_name("aggregat.json")) == missing and sha(missing) == sha(built)
    assert "export/aggregat.sqlite" in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_every_entry_has_a_summary():
    for name in ("projects.yml", "candidates.yml"):
        for p in yaml.safe_load((ROOT / "data" / name).read_text(encoding="utf-8"))["projects"]:
            s = p.get("summary") or ""
            assert 20 <= len(s) <= 160 and s.endswith(".") and "\n" not in s, p["id"]
            assert not re.search(r"\d{4}-\d{2}-\d{2}", s), p["id"]


def test_weekly_digest_takes_new_entries_and_dated_notes():
    sys.path.insert(0, str(ROOT / "scripts"))
    import weekly_digest as w
    assert w.additions("A machine. 2026-12-01 (README): v2 adds a filter (0x40001234, tested). More. 2026-12-05: gone.") == [
        ("2026-12-01", "v2 adds a filter (0x40001234, tested). More."), ("2026-12-05", "gone.")]
    assert w.sentence("v2 adds a filter (0x40001234, tested). More.") == "v2 adds a filter"
    base = {"kind": "mod", "devices": ["digitakt"], "status": "active", "summary": "A thing."}
    projects = [dict(base, id="new", name="New One", notes="Fresh."),
                dict(base, id="old", name="Old One", notes="A machine. 2026-12-05 (README): v2 adds a filter. More."),
                dict(base, id="still", name="Still One", notes="A machine. 2026-11-01: old news."),
                dict(base, id="gone", name="Gone One", status="unreachable", notes="2026-12-06: the repo no longer answers.")]
    text = w.build(projects, {"digitakt": "Digitakt (mk1)"}, {"new": "2026-12-07", "old": "2026-10-01"}, datetime.date(2026, 12, 8))
    assert "- New One (mod, Digitakt): A thing." in text and "- Old One (mod, Digitakt), 2026-12-05: v2 adds a filter." in text
    assert "Still One" not in text and "Gone One" not in text and "`" not in text.split("---")[1]
    assert text.rstrip().endswith("---") and "\n70b185\n" in text


def test_update_run_stamps_checked(tmp_path, monkeypatch):
    """`check_updates.py --update` sets `checked:` itself, so the daily run cannot forget it (2026-12-12 to 12-18)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_updates
    f = tmp_path / "projects.yml"
    f.write_text('# `checked` is the date\nchecked: "2026-12-11"\n\nprojects:\n  - id: x\n    checked: keep\n')
    monkeypatch.setattr(check_updates, "PROJECTS", f)
    check_updates.stamp_checked("2026-12-19")
    assert f.read_text() == '# `checked` is the date\nchecked: "2026-12-19"\n\nprojects:\n  - id: x\n    checked: keep\n'


def test_platform_table_is_no_ranking():
    """Loaders and platforms: alphabetical, own mods counted one by one, and a platform with an emulator is under Emulators too."""
    mods = (ROOT / "catalog" / "MODS.md").read_text(encoding="utf-8")
    table = mods.split("## Loaders and platforms")[1].split("\n## ")[0]
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in table.splitlines() if line.startswith("| **")]
    names = [re.match(r"\*\*(.+?)\*\*", r[0]).group(1).lower() for r in rows]
    top = [n for n, r in zip(names, rows) if "_part of" not in r[0]]
    assert top == sorted(top) and len(top) > 5
    # a part of a platform stands right below it
    assert next(n for n in names if n.startswith("telos")) == names[names.index("elekloader") + 1]
    dk = next(r for r in rows if r[0].startswith("**digikit**"))
    data = {p["id"]: p for p in yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"]}
    others = sum(1 for m in data["digikit"]["own_mods"] if m.get("author") and m["author"] != "Em D")
    # entries of their own that install through digikit (mod_for) count as mods by others too
    others += sum(1 for p in data.values() if p.get("author") != "Em D" and not p.get("packs")
                  and any(x["type"] == "mod_for" and x["id"] == "digikit" for x in p.get("relations") or []))
    # mods by other authors are never counted as the platform author's
    assert others
    mine = sum(1 for m in data["digikit"]["own_mods"] if not (m.get("author") and m["author"] != "Em D"))
    assert dk[4] == f"{mine} by Em D" and dk[5] == str(others)
    assert "own emulator" in dk[3]
    emulators = (ROOT / "catalog" / "DEV-TOOLS.md").read_text(encoding="utf-8").split("## Emulators")[1].split("\n## ")[0]
    assert "| **digikit**" in emulators


def test_platform_mods_are_listed_one_by_one():
    """Every mod a platform ships has a row of its own; helpers and mods with an entry of their own do not get a second one."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import own_mods
    projects = yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"]
    text = (ROOT / "catalog" / "MODS.md").read_text(encoding="utf-8")
    dt2 = text.split("\n## Digitakt II\n")[1].split("\n## ")[0]
    dk = next(p for p in projects if p["id"] == "digikit")
    for m in own_mods.cards(dk):
        if "digitakt-2" in (m.get("devices") or dk["devices"]):
            assert f"| **{m['name']}" in dt2, m["name"]
    assert "digikit mods" not in text
    el = next(p for p in projects if p["id"] == "elekloader")
    shown = {m["name"] for m in own_mods.cards(el)}
    assert "core-dn1" not in shown and "DigiHalo" not in shown and "usb-audio-ot" in shown
    assert text.count("| **DigiHalo**") == 1
    state = own_mods.load()
    assert all(own_mods.key(p, m) in state for p in projects for m in p.get("own_mods") or [])


def test_own_mod_dates_skip_sweeps():
    """A commit that touches many mods (a licence header) does not date any of them."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import own_mods
    paths = [f"mods/m{i}" for i in range(8)]
    log = ("@2026-12-20\n\n" + "\n".join(f"{p}/LICENSE" for p in paths) + "\n@2026-12-10\n\nmods/m1/a.c\nREADME.md\n"
           "@2026-12-01\n\nmods/m1/b.c\nmods/m2/a.c\nmods/m10/a.c\n")
    assert own_mods.last_changes(log, paths) == {"mods/m1": "2026-12-10", "mods/m2": "2026-12-01"}


def test_own_mod_release_day_survives_a_move():
    """A mod's folder that is moved keeps its first day; one that leaves a drafts folder came out on that day."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import own_mods
    log = ("@2026-10-01\nA\told/modules/echo/a.c\nA\tsdk/drafts/tape/a.c\n"
           "@2026-11-12\nR100\told/modules/echo/a.c\tsdk/modules/echo/a.c\nM\tREADME.md\n"
           "@2026-12-01\nR100\tsdk/drafts/tape/a.c\tsdk/modules/tape/a.c\nA\tsdk/modules/new/a.c\n")
    paths = ["sdk/modules/echo", "sdk/modules/tape", "sdk/modules/new", "sdk/modules/absent"]
    assert own_mods.first_days(log, paths) == {"sdk/modules/echo": "2026-10-01", "sdk/modules/tape": "2026-12-01",
                                               "sdk/modules/new": "2026-12-01"}
    state = own_mods.load()
    assert all(e["published"] <= e.get("updated", "9") for e in state.values() if e.get("published"))


def test_mods_can_be_sorted_by_release_date():
    """The website gets a release day for the mods: the repo's creation day, or the day a platform's mod came out."""
    core = json.loads((ROOT / "export" / "web" / "core.json").read_text(encoding="utf-8"))
    own = [m for p in core["projects"] for m in json.loads(p["own_mods"] or "[]") if m.get("path")]
    assert own and all(m.get("published") for m in own)
    js = (ROOT / "assets" / "mods.js").read_text(encoding="utf-8")
    for key in ("updated:", "released:", "found:", "name:"):
        assert key in js.split("const SORTS = {")[1].split("};")[0]


def test_every_entry_has_a_story():
    """The part people read is short, is not the summary again, and holds no dates, addresses or links."""
    for p in yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"]:
        s = p.get("story") or ""
        assert 80 <= len(s) <= 480 and s != p["summary"], p["id"]
        assert not re.search(r"\d{4}-\d{2}-\d{2}|0x[0-9a-fA-F]{4}|https?://", s + (p.get("good_to_know") or "")), p["id"]


def test_validate_wants_a_story(tmp_path):
    dst = tmp_path / "Aggregat"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    f = dst / "data" / "projects.yml"
    f.write_text(re.sub(r"^ +story: .*\n", "", f.read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
    r = subprocess.run([PY, str(dst / "scripts" / "validate.py")], cwd=dst, capture_output=True, text=True)
    assert r.returncode != 0 and "story" in r.stdout + r.stderr


def test_short_forms():
    sys.path.insert(0, str(ROOT / "scripts"))
    import entry_text
    assert entry_text.highlights({"highlights": ["a"], "features": ["b", "c"]}) == ["a"]
    assert entry_text.highlights({"features": ["b", "c"]}) == ["b", "c"]
    assert entry_text.highlights({"features": ["x" * 200, "c"]}) == []
    projects = yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"]
    for p in projects:
        assert not re.search(r"\d{4}-\d{2}-\d{2}", entry_text.short_version(p.get("version")) or ""), p["id"]


def test_entry_page_leads_with_the_story():
    page = (ROOT / "p" / "elekloader" / "index.html").read_text(encoding="utf-8")
    p = next(p for p in yaml.safe_load((ROOT / "data" / "projects.yml").read_text(encoding="utf-8"))["projects"] if p["id"] == "elekloader")
    import html
    assert html.escape(p["story"]) in page and page.index(html.escape(p["story"])) < page.index("<dl>")


def test_first_generation_boxes_get_their_device():
    """"Digitakt (mk1)" names the device too; seven incidents had none in the database until 2026-12-28."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import export_db
    assert export_db.devices_in("Digitakt (mk1), OS 1.54") == export_db.devices_in("Digitakt mk1") == ["digitakt"]
    assert export_db.devices_in("Digitone (mk1) and Digitakt II") == ["digitakt-2", "digitone"]


def test_unread_notes_finds_what_a_first_baseline_hides():
    sys.path.insert(0, str(ROOT / "scripts"))
    import unread_notes as u
    assert [u.kind_of(p) for p in ("docs/HARDWARE-TESTS.md", "docs/findings/01-boot.md", "HANDOFF.md")] == [0, 1, 2]
    assert not any(u.kind_of(p) is not None for p in ("README.md", "CHANGELOG.md", "vendor/x/TESTING.md", "mod.json", "MANUAL.md"))
    prints = {"new": {"files": {"README.md": "a", "TESTING.md": "b"}}, "old": {"files": {"docs/STATUS.md": "c"}},
              "fork": {"files": {"docs/STATUS.md": "c"}}, "dir-x": {"files": {"TESTING.md": "d"}}}
    notes = u.notes_by_project(prints, {"old": "2026-11-01", "fork": "2026-12-01", "new": "2026-12-28"})
    assert notes == {"new": {"TESTING.md": 0}, "old": {"docs/STATUS.md": 2}}      # a copied file counts once
    assert u.unread(notes, {"old": ["docs/STATUS.md"]}) == {"new": {"TESTING.md": 0}}
    left = {"a": {"STATUS.md": 2}, "b": {"TESTING.md": 0}, "c": {"TESTING.md": 0}}
    assert u.ranked(left, {"c": ["x.md"]}, {"a": ["digitakt"], "b": ["octatrack"], "c": ["digitakt"]}) == ["b", "a", "c"]


def test_marking_notes_as_read(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import unread_notes as u
    monkeypatch.setattr(u, "REGISTER", tmp_path / "read.json")
    assert u.mark("p", ["TESTING.md", "src/main.c"]) == 1 and u.mark("p", ["TESTING.md"]) == 0
    assert u.load(u.REGISTER) == {"p": ["TESTING.md"]}


def test_cited_by_finds_statements_that_age():
    sys.path.insert(0, str(ROOT / "scripts"))
    import cited_by
    assert cited_by.ages({}, "The fix is not yet on a unit.")
    assert cited_by.ages({}, "- **Status:** fixed\n- **Fix checked:** emulator")
    assert not cited_by.ages({}, "The routine at `0x40012345` writes the note word.")
    items = [{"id": "a", "keys": ["foo-1201"], "title": "", "text": "x"}, {"id": "b", "keys": ["bar"], "title": "", "text": "x"},
             {"id": "c", "keys": [], "title": "", "text": "The mod foo-mod crashed."}]
    urls = {"foo-1201": "https://github.com/me/foo/blob/HEAD/a.md", "bar": "https://github.com/me/bar"}
    assert [i["id"] for i in cited_by.citing(items, urls, "foo-mod", "https://github.com/me/foo")] == ["a", "c"]


def test_readme_lag_compares_version_and_licence():
    sys.path.insert(0, str(ROOT / "scripts"))
    import readme_lag as r
    assert r.differs({"license": "MIT", "version": "v1.2 (2026-12-01)"}, {"licence": "MIT", "version": "1.2"}) == []
    assert r.differs({"license": "GPL-2.0-or-later", "version": "2.0"}, {"licence": "GPL-2", "version": "1.9"}) == []
    assert len(r.differs({"license": "MIT", "version": "1.2"}, {"licence": "GPL-3", "version": "1.10"})) == 2
    assert len(r.differs({}, {"licence": "MIT", "version": "0.1"})) == 2
    rec = {"manifests": ["mods/a", "mods/b", "mods/c"], "read_manifests": ["mods/b"]}
    assert r.unlisted({"own_mods": [{"path": "mods/a"}]}, rec) == ["mods/c"]
