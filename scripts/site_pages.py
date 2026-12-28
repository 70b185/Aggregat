#!/usr/bin/env python3
"""Static pages: p/<id>/index.html for every catalogue entry, d/<device>/index.html for every device, plus
sitemap.xml (no robots.txt: crawlers read it only at a domain root, not under /Aggregat/; submit the sitemap in a
search console instead).

The website is one page that draws everything in the browser, so a crawler or a link preview sees only the generic
page. These pages hold the same facts as plain HTML: each entry page has the entry's title, description (Open Graph
tags), test status, OS, features and links; each device page lists the mods and tools for that device. Both link to
the full website (?p=<id>, ?t=mods&d=<device>) for filters, relations and the knowledge base. Nothing redirects.
Deterministic. Usage: python3 scripts/site_pages.py   (run by scripts/rebuild.py)
"""
from html import escape
from pathlib import Path
import datetime
import json
import re
import shutil

import yaml

import entry_text
import own_mods

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://70b185.github.io/Aggregat/"
OUT = ROOT / "p"
DEV_OUT = ROOT / "d"
# a project in the mods list is a mod, whatever its repo calls itself (research notebook, custom OS, ...)
IN_MODS = lambda p: (p.get("list") or {"mod": "mods", "loader": "mods"}.get(p["kind"], "")) == "mods" or "mods" in (p.get("also_lists") or [])
KIND = {"mod": "Mod", "loader": "Loader / platform", "emulator": "Emulator", "editor": "Editor",
        "tool": "Tool", "research": "Research", "library": "Library", "agent-skill": "Agent skill", "resource": "Resource",
        "request": "Request"}
TESTED = {"unit": "tested on a unit", "partly": "partly tested on a unit", "emulator": "emulator only",
          "not-stated": "tests not stated"}
TABS = ["mods", "news", "stock_tests", "network", "community", "facts", "addresses", "projects", "rules",
        "incidents", "stock_bugs"]


REPO = "https://github.com/70b185/Aggregat/blob/master/"
CSS = """:root{--bg:#fafafa;--fg:#141414;--mute:#6a6a6a;--line:#e3e3e3}
@media (prefers-color-scheme:dark){:root{--bg:#0b0b0c;--fg:#ececee;--mute:#9b9ba3;--line:#26262a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
main{max-width:820px;margin:0 auto;padding:24px}h1{font-size:22px;margin:8px 0}h2{font-size:15px;text-transform:uppercase;margin:28px 0 8px}
a{color:var(--fg);text-underline-offset:2px}a:hover{background:var(--fg);color:var(--bg);text-decoration:none}
.m,dt{color:var(--mute)}dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 16px;margin:16px 0}dd{margin:0}
ul{padding-left:20px}li{margin:4px 0}.go{display:inline-block;border:1px solid var(--fg);padding:6px 12px;margin:8px 8px 0 0;text-decoration:none}
.lead{font-size:17px}.fig span{margin-right:24px}.fig b{font-size:20px}.know{border-left:3px solid var(--fg);padding-left:14px}summary{cursor:pointer;margin:12px 0}
footer{color:var(--mute);font-size:13px;border-top:1px solid var(--line);margin-top:32px;padding-top:12px}"""


def short(text, n):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + " …"


def what(p):
    """What the project is: its summary sentence; an entry without one falls back to the start of its notes."""
    return p.get("summary") or short(intro(p.get("notes")), 260)


def intro(notes):
    """The part of an entry's notes that says what the project is: notes grow by dated additions ("2026-11-20
    (README): ..."), so stop before the first one. An entry whose notes start with a date keeps its first sentences."""
    t = re.sub(r"\s+", " ", str(notes or "")).strip()
    m = re.search(r"(?<=[.)]) (?=20\d\d-\d\d-\d\d\b)", t)
    return t[: m.start()] if m and m.start() >= 80 else t


def page(title, desc, canonical, body, og_type="article"):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} - Aggregat</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{escape(canonical)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Aggregat - Elektron mods and hardware knowledge">
<meta property="og:title" content="{escape(short(title, 90))}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{escape(canonical)}">
<meta property="og:image" content="{SITE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
</head>
<body><main>
<p class="m"><a href="../../">Aggregat</a> · Elektron mods and hardware knowledge</p>
{body}
<footer>Second-hand information, in our own words; the project's own pages decide. Custom firmware can brick a unit and
may affect your warranty: read the project's instructions before you flash anything. Not affiliated with Elektron. Data CC0.</footer>
</main></body>
</html>
"""


def link(url, text=None):
    return f'<a href="{escape(url)}" rel="nofollow">{escape(text or re.sub(r"^https?://", "", url).rstrip("/"))}</a>'


IN_PROGRESS = ("active", "wip", "beta", "alpha", "pre-release")
PUSHED, CHECKED = {}, None          # filled in main(): last push per GitHub repo, and the date of the last check


def last_push(p):
    """(date, days before the last check) of the repo's last push, or (None, 0) when GitHub's numbers do not have it."""
    m = re.match(r"https?://github\.com/([^/]+/[^/#?]+)", p.get("repo") or "")
    d = PUSHED.get(m.group(1).removesuffix(".git").lower()) if m else None
    return (d, (CHECKED - datetime.date.fromisoformat(d)).days) if d and CHECKED else (None, 0)


def quiet(p):
    """'no push since YYYY-MM' for an entry whose status says work goes on and whose repo has been still for 90 days."""
    d, days = last_push(p)
    return f"no push since {d[:7]}" if d and days >= 90 and p["status"] in IN_PROGRESS else ""


BRINGS = {"hot-load": "adds mods without a new flash", "safe-boot": "safe boot when a mod fails", "web-builder": "builds in the browser",
          "desktop-app": "desktop app", "emulator": "own emulator", "sdk": "SDK for mod authors", "tests": "automated tests for mods",
          "profiling": "profiling and logs"}   # as in scripts/build.py


def story(p):
    """The part a reader sees first: the story, its highlights, the figures and what to know before trying it."""
    out = [f"<p>{escape(p['story'])}</p>"] if p.get("story") else []
    if p.get("figures"):
        out.append('<p class="fig">' + " ".join(f"<span><b>{escape(str(v))}</b> {escape(k)}</span>" for k, v in p["figures"].items()) + "</p>")
    if entry_text.highlights(p):
        out += ["<h2>Highlights</h2>", "<ul>" + "".join(f"<li>{escape(h)}</li>" for h in entry_text.highlights(p)) + "</ul>"]
    if p.get("good_to_know"):
        out.append(f'<p class="know"><b>Good to know</b><br>{escape(p["good_to_know"])}</p>')
    return out


def entry_page(p, devs, by_id):
    pid = p["id"]
    is_mod = IN_MODS(p) and p["kind"] != "loader"
    kind = "Mod packs" if p.get("packs") else "Mod" if is_mod else KIND.get(p["kind"], p["kind"])
    names = ", ".join(devs.get(s, s) for s in p.get("devices") or [])
    title = f"{p['name']} - {kind}" + (f" for {names}" if names else "")
    bits = [TESTED.get(p.get("tested"), ""), f"needs {short(p['base_os'], 60)}" if p.get("base_os") else ""]
    desc = short(" · ".join(b for b in bits if b) + (". " if any(bits) else "") + what(p), 260)
    rows = [("Kind", escape(kind)), ("By", escape(short(p["author"], 120)))]
    if p.get("devices"):
        rows.append(("Devices", ", ".join(f'<a href="../../d/{escape(s)}/">{escape(devs.get(s, s))}</a>' for s in p["devices"])))
    rows.append(("Status", escape(p["status"]) + ' <span class="m">(the author\'s word, or ours when the project gives none)</span>'))
    if p.get("tested"):
        rows.append(("Tested", escape(TESTED[p["tested"]]) + ' <span class="m">(a claim we read, not our own test)</span>'))
    for label, value in (("Needs OS", entry_text.short_os(p.get("base_os"))), ("Version", entry_text.short_version(p.get("version"))),
                         ("Install", short(p.get("install"), 220)), ("Licence", short(p.get("license"), 220)),
                         ("Last activity seen", str(p.get("last_activity") or ""))):
        if value:
            rows.append((label, escape(value)))
    pushed, days = last_push(p)
    if pushed:
        rows.append(("Last push", escape(pushed) + (f' <span class="m">({days // 30} months before the last check'
                     + (f'; the status "{escape(p["status"])}" is from the project\'s pages' if quiet(p) else "") + ")</span>"
                     if days >= 60 else "")))
    via = [by_id[r["id"]] for r in p.get("relations") or [] if r["type"] == "mod_for" and r["id"] in by_id]
    if via:
        rows.append(("Installs with", ", ".join(f'<a href="../{escape(v["id"])}/">{escape(v["name"])}</a>' for v in via)))
    if p.get("repo"):
        rows.append(("Source", link(p["repo"])))
    for k, v in sorted((p.get("links") or {}).items()):
        for u in (v if isinstance(v, list) else [v]):
            if re.match(r"https?://\S+$", str(u)):
                rows.append((k.replace("_", " ").capitalize(), link(u)))
    body = [f"<h1>{escape(p['name'])}</h1>", f'<p class="m">{escape(kind)}' + (f" for {escape(names)}" if names else "") + "</p>",
            f'<p class="lead">{escape(what(p))}</p>'] + story(p) + [
            f'<p><a class="go" href="../../?p={escape(pid)}">Open in the catalogue</a>'
            + (f'<a class="go" href="{escape(p["repo"])}" rel="nofollow">Project page</a>' if p.get("repo") else "") + "</p>",
            "<dl>" + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>"]
    for q in ([by_id[p["part_of"]]] if p.get("part_of") else []):
        body += [f'<p>Part of <a href="../{escape(q["id"])}/">{escape(q["name"])}</a>.</p>']
    for q in by_id.values():
        if q.get("part_of") == pid:
            body += [f'<p>Includes <a href="../{escape(q["id"])}/">{escape(q["name"])}</a>: {escape(q["summary"])}</p>']
    for q in by_id.values():
        if q.get("packs") and any(r["type"] == "mod_for" and r["id"] == pid for r in q.get("relations") or []):
            body += [f'<p>Ready packs of its mods: <a href="../{escape(q["id"])}/">{escape(q["name"])}</a>.</p>']
    if p.get("brings"):
        body += ["<p>Beside its mods it brings: " + escape(", ".join(BRINGS[b] for b in p["brings"])) + ".</p>"]
    if p.get("library"):
        lib = p["library"]
        body += [f"<p>Its own library holds <b>{lib['modules']} modules</b> (counted {escape(str(lib['counted']))}: "
                 f"{escape(str(lib['how']))}).</p>"]
    if p.get("own_mods"):
        body += ["<h2>Mods it ships</h2>", "<ul>" + "".join(
            f"<li><b>{escape(str(m['name']))}</b>" + (f" by {escape(m['author'])}" if m.get("author") else "") + f": {escape(str(m['what']))}"
            + (' <span class="m">(helper module)</span>' if m.get("role") == "helper" else "")
            + (f' <span class="m">({escape(TESTED[m["tested"]])})</span>' if m.get("tested") else "")
            + (' <span class="m">(closed beta, sign-up needed)</span>' if m.get("access") == "beta" else "")
            + (f' <span class="m">(from <a href="../{escape(m["origin"])}/">{escape(m["origin"])}</a>)</span>' if m.get("origin") else "") + "</li>"
            for m in p["own_mods"]) + "</ul>"]
    if p.get("contains"):
        body += [f"<details><summary>What is inside</summary><p>{escape(short(p['contains'], 900))}</p></details>"]
    if p.get("features") and p["features"] != entry_text.highlights(p):
        body += ["<details><summary>All features</summary><ul>" + "".join(f"<li>{escape(f)}</li>" for f in p["features"]) + "</ul></details>"]
    body.append(f'<p class="m">Sources: {escape(short("; ".join(str(s) for s in p["sources"]), 400))}</p>')
    return page(title, desc, f"{SITE}p/{pid}/", "\n".join(body))


def device_page(d, projects):
    slug, name = d["slug"], d["name"]
    here = sorted((p for p in projects if slug in (p.get("devices") or []) and p["status"] != "unreachable"),
                  key=lambda p: p["name"].lower())
    mods = [p for p in here if IN_MODS(p)]
    rest = [p for p in here if not IN_MODS(p)]

    def item(p):
        bits = [TESTED.get(p.get("tested"), ""), f"needs {short(p['base_os'], 70)}" if p.get("base_os") else "", quiet(p)]
        return (f'<li><a href="../../p/{escape(p["id"])}/">{escape(p["name"])}</a> <span class="m">by {escape(short(p["author"], 50))}'
                + "".join(f" · {escape(b)}" for b in bits if b) + f"</span><br>{escape(what(p))}</li>")

    own = sorted(((p, m) for p in projects if p["status"] != "unreachable" for m in own_mods.cards(p)
                  if slug in (m.get("devices") or p.get("devices") or [])), key=lambda x: (x[0]["name"].lower(), x[1]["name"].lower()))

    def own_item(p, m):
        bits = [TESTED.get(m.get("tested"), ""), "closed beta" if m.get("access") == "beta" else ""]
        return (f'<li><a href="{escape(own_mods.mod_url(p, m) or "../../p/" + p["id"] + "/")}" rel="nofollow">{escape(m["name"])}</a> '
                f'<span class="m">via <a href="../../p/{escape(p["id"])}/">{escape(p["name"])}</a>'
                + (f" · by {escape(short(m['author'], 50))}" if m.get("author") else "")
                + "".join(f" · {escape(b)}" for b in bits if b) + f"</span><br>{escape(m['what'])}</li>")

    title = f"{name.split(' (')[0]} mods and custom firmware"
    desc = short(f"{len(mods)} mods and custom firmware projects for the Elektron {name}, each with how far it was tested and "
                 f"which OS it needs, plus {len(rest)} tools, emulators and research projects.", 260)
    body = [f"<h1>{escape(name)}: mods and custom firmware</h1>",
            f"<p>{len(mods)} mods and custom firmware projects and {len(rest)} tools, emulators and research projects for the "
            f"Elektron {escape(name)}, collected from public sources"
            + (f", plus {len(own)} mods that loaders and platforms ship themselves" if own else "") + ". Each entry says how far its author tested it.</p>",
            f'<p><a class="go" href="../../?t=mods&amp;d={escape(slug)}">Browse and filter in the catalogue</a></p>']
    if d.get("recovery"):
        body.append(f"<p><b>Way back to stock OS:</b> {escape(d['recovery'])}. {escape(str(d.get('recovery_note') or ''))}</p>")
    if mods:
        body += ["<h2>Mods</h2>", "<ul>" + "".join(item(p) for p in mods) + "</ul>"]
    if own:
        body += ["<h2>Mods that ship with a platform</h2>", "<ul>" + "".join(own_item(p, m) for p, m in own) + "</ul>"]
    if rest:
        body += ["<h2>Tools, emulators and research</h2>", "<ul>" + "".join(item(p) for p in rest) + "</ul>"]
    body += ["<h2>For mod developers</h2>",
             f'<ul><li><a href="{REPO}export/context/{escape(slug)}-brief.md">Context pack</a>: safety rules, recovery, stock '
             f'bugs and incidents for this device</li><li><a href="{REPO}catalog/{escape(slug)}.md">The same list as Markdown</a></li></ul>']
    if slug == "analog-heat":
        body.append('<script src="../../assets/thanks.js"></script>')   # only shows until 2026-12-29, see the file
    return page(title, desc, f"{SITE}d/{slug}/", "\n".join(body), "website")


def main():
    devices = yaml.safe_load((ROOT / "data/devices.yml").read_text(encoding="utf-8"))["devices"]
    devs = {d["slug"]: d["name"].split(" (")[0] for d in devices}
    global CHECKED
    catalogue = yaml.safe_load((ROOT / "data/projects.yml").read_text(encoding="utf-8"))
    projects = catalogue["projects"]
    CHECKED = datetime.date.fromisoformat(str(catalogue["checked"]))
    meta = ROOT / "state" / "repo_meta.json"
    if meta.exists():
        PUSHED.update({k.lower(): v["pushed"] for k, v in json.loads(meta.read_text(encoding="utf-8")).items() if v.get("pushed")})
    by_id = {p["id"]: p for p in projects}
    for out in (OUT, DEV_OUT):
        if out.exists():
            shutil.rmtree(out)      # entries that left the catalogue lose their page
    for p in projects:
        d = OUT / p["id"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(entry_page(p, devs, by_id), encoding="utf-8")
    for dv in devices:
        d = DEV_OUT / dv["slug"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(device_page(dv, projects), encoding="utf-8")
    urls = ([SITE] + [f"{SITE}?t={t}" for t in TABS] + [f"{SITE}d/{d['slug']}/" for d in devices]
            + [f"{SITE}p/{p['id']}/" for p in projects])
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{escape(u)}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    print(f"site_pages: {len(projects)} entry pages, {len(devices)} device pages, sitemap with {len(urls)} urls")


if __name__ == "__main__":
    main()
