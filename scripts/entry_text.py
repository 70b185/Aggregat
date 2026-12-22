"""The short forms of an entry's fields that a reader sees first; the full text stays in data/projects.yml.

`version`, `base_os` and `features` grow with every update run. The website, the static pages and the device lists show
these short forms and keep the full text under "Details and change log". Used by build.py, export_db.py, site_pages.py.
"""
import re

NO_NAME = re.compile(r"^(main|master|untagged|unreleased|no\b|first (commit|version)|not\b)", re.I)


def _head(text, stops, limit):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    t = re.split(stops, t, maxsplit=1)[0].strip(" ,;:")
    return t if len(t) <= limit else ""


def short_version(text):
    """The name of the latest version: "v2.2 (tag, 2026-12-19): PRISM fixes" -> "v2.2"; "" when it has no plain name."""
    t = _head(text, r"[;:(]| - |, ", 34)
    plain = re.search(r"\d", t) and not re.search(r"\d{4}-\d{2}-\d{2}| (and|at|to|for|on) |^(mods?|builds) ", t, re.I)
    return t if plain and not NO_NAME.match(t) else ""


def short_os(text):
    """The OS versions an entry needs, in one line: a remark in brackets is left out, further conditions become "…"."""
    whole = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(whole) <= 60:
        return whole
    t = _head(whole, r";|,|\(", 60)
    return t + (" …" if t and whole[len(t):].lstrip()[:1] in (";", ",") else "")


def highlights(p):
    """What the page lists: `highlights`, or `features` when they are short enough to be read as such."""
    fs = p.get("features") or []
    return p.get("highlights") or (fs if 1 < len(fs) <= 5 and max(map(len, fs)) <= 100 else [])
