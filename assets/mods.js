// Aggregat mod browser: every mod, custom OS and loader we know, as cards with filters.
// Plain HTML; data from export/web/core.json. Exposes window.AggMods.draw(container, D, {words, dev, devName}).
(function () {
  "use strict";
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const list = s => String(s || "").split(",").filter(Boolean);
  const DAY = 864e5;
  // what the user picked, kept while the page is open
  const S = {via: "", sort: "updated", rev: false, all: false};

  const updated = p => [p.last_activity || "", p.pushed || ""].sort().pop();
  const found = p => p.first_seen || "";
  // the day a mod came out: the day its repo was created on GitHub, or for a platform's mod the day its folder first
  // appeared in the platform's repo (state/own_mods.json). Empty when we do not know it.
  const released = p => String(p.published || p.created || "").slice(0, 10);
  // the orders the list offers: the date each one sorts by and shows on the card, and the word in front of it
  const SORTS = {
    updated: {label: "Last updated", date: updated, word: "updated", title: "last update (release, forum post or push)", turn: ["newest first", "oldest first"]},
    released: {label: "Release date", date: released, word: "released", title: "first published: the day the repo was created, or the day the mod's folder appeared in its platform's repo", turn: ["newest first", "oldest first"]},
    found: {label: "Added to Aggregat", date: found, word: "added", title: "added to Aggregat", turn: ["newest first", "oldest first"]},
    name: {label: "Name", turn: ["A to Z", "Z to A"]}
  };
  const byName = (a, b) => a.name.localeCompare(b.name, "en", {sensitivity: "base"});
  // newest first, or oldest first when turned; a mod without the date always comes last, and equal days go by name
  function sorter(key, rev) {
    const date = SORTS[key].date;
    if (!date) return (a, b) => rev ? byName(b, a) : byName(a, b);
    return (a, b) => { const x = date(a), y = date(b);
      return !x !== !y ? (x ? -1 : 1) : (rev ? x.localeCompare(y) : y.localeCompare(x)) || byName(a, b); };
  }
  function short(s, n) {
    let t = String(s || "").replace(/\s+/g, " ").trim();
    const m = t.match(/^(.{40,}?[a-z0-9)\]])\. /);
    if (m && m[1].length < n) t = m[1] + ".";
    return t.length <= n ? t : t.slice(0, n - 1).replace(/\s+\S*$/, "") + " …";
  }
  const isMod = p => list(p.list).includes("mods");
  const isLoader = p => p.kind === "loader" || (isMod(p) && p.kind === "tool");
  // mods a loader or platform ships itself (projects.yml own_mods), stored as a JSON list
  const own = p => { try { return JSON.parse(p.own_mods || "[]"); } catch (e) { return []; } };
  // how many modules a platform's own library holds, counted from its repo (projects.yml library); null if not counted
  const lib = p => { try { const l = JSON.parse(p.library || "{}"); return l.modules ? l : null; } catch (e) { return null; } };
  // what the mod does, in a few points read from its README (projects.yml features), stored as a JSON list
  const feats = p => { try { return JSON.parse(p.features || "[]"); } catch (e) { return []; } };
  const TESTED = {"unit": "tested on a unit", "partly": "partly tested on a unit", "emulator": "emulator only", "not-stated": "tests not stated"};
  const isHelper = m => m.role === "helper";
  const parts = (D, id) => D.projects.filter(p => p.part_of === id);     // telos is part of elekloader
  // entries that only offer a platform's mods again as ready packs: named with it, not counted as its mods
  const packsFor = (D, id) => D.projects.filter(p => p.packs && D.relations.some(r => r.type === "mod_for" && r.project === p.id && r.target === id));
  // the first person an author field names; a mod counts as the platform author's when it names that person or nobody
  const firstName = a => String(a || "").trim().split(/\s*[(;,]/)[0];
  const makers = p => list(p.made_by).length ? list(p.made_by) : [firstName(p.author)];
  const byMaker = (p, m) => makers(p).some(n => n.toLowerCase() === firstName(m.author).toLowerCase());
  const shortAuthor = a => String(a || "").split(/\s*[(;]/)[0];
  // a platform's own mods are one card each, installed via it. Left out: helper modules (cores, hook buses), named on
  // the platform's page, and mods that are catalogue entries themselves (own_entry). scripts/build.py does the same.
  function ownMods(D) {
    return D.projects.filter(p => own(p).length).flatMap(p => own(p).filter(m => !isHelper(m) && !m.own_entry).map(m => ({
      id: `${p.id}:${m.path || m.name}`, name: m.name, author: m.author || shortAuthor(p.author), kind: "mod", list: "mods",
      devices: (m.devices || list(p.devices)).join(","), status: p.status, summary: m.what, notes: "", version: m.version,
      tested: m.tested, access: m.access, origin: m.origin, last_activity: m.updated || "", first_seen: m.first_seen || "",
      published: m.published || "",
      base_os: "", links: "{}", platform: p.id,
      repo: m.path && /^https:\/\/github\.com\//.test(p.repo || "") ? `${p.repo}/tree/HEAD/${m.path}` : p.repo})));
  }

  // The one list of mods every view counts from (mods tab, device bar): catalogue mods plus one card for
  // each mod a platform ships itself, without loaders; unreachable repos and unverified leads only when asked for.
  const HIDDEN = ["unreachable", "unverified", "request"];
  const SHOWN_STATUS = {unreachable: "repo unreachable", archived: "repo archived", unverified: "unverified lead", request: "request"};
  function catalogue(D, withHidden) {
    const all = D.projects.filter(isMod).concat(ownMods(D)).filter(p => !isLoader(p) && !own(p).length);
    return withHidden ? all : all.filter(p => !HIDDEN.includes(p.status));
  }

  // mod id -> [loader ids it installs through]
  function hostsOf(D) {
    const hosts = {};
    D.relations.forEach(r => { if (r.type === "mod_for") (hosts[r.project] = hosts[r.project] || []).push(r.target); });
    ownMods(D).forEach(m => { hosts[m.id] = [m.platform]; });
    // a mod for a part of a platform is found under the platform too
    Object.values(hosts).forEach(hs => hs.slice().forEach(h => { const up = (D.projects.find(p => p.id === h) || {}).part_of; if (up && !hs.includes(up)) hs.push(up); }));
    return hosts;
  }
  // every filter of the mods view except the device: the device bar counts from this, so its numbers follow the
  // search, the chosen platform and the "unreachable too" box
  // how a mod is installed, as shown on its card
  function viaOf(D) {
    const byId = Object.fromEntries(D.projects.concat(ownMods(D)).map(p => [p.id, p])), hosts = hostsOf(D);
    return p => p.install || (hosts[p.id] || []).map(h => byId[h] ? byId[h].name.replace(/\s*\(.*\)$/, "") : h).join(", ")
      || (p.kind === "loader" || p.links && p.links !== "{}" ? "own patcher" : "see repo");
  }
  function filtered(D, words) {
    const hosts = hostsOf(D), via = viaOf(D);
    let rows = catalogue(D, S.all);
    if (words.length) rows = rows.filter(p => words.every(w => [p.id, p.name, p.author, p.origin, p.summary, p.story, p.notes, p.contains, feats(p).join(" "), p.base_os, p.version, via(p)]
      .join(" ").toLowerCase().includes(w)));
    if (S.via) rows = rows.filter(p => (hosts[p.id] || []).includes(S.via));
    return rows;
  }

  function draw(root, D, ctx) {
    const extra = ownMods(D);
    const byId = Object.fromEntries(D.projects.concat(extra).map(p => [p.id, p]));
    const hosts = hostsOf(D);
    const via = viaOf(D);
    const checked = D.meta.checked, cutNew = [new Date(Date.parse(checked) - 7 * DAY).toISOString().slice(0, 10), "2026-11-03"].sort().pop();  // BULK_UNTIL in build.py

    const all = D.projects.filter(isMod).concat(extra);
    // loaders: mod loaders and patchers, plus any platform that ships mods of its own (e.g. digikit)
    const loaders = D.projects.filter(p => (isMod(p) && isLoader(p)) || own(p).length);
    let mods = catalogue(D, true);
    const nHidden = mods.length - catalogue(D, false).length;
    const words = ctx.words || [];
    if (S.via && !byId[S.via]) S.via = "";            // a link with a platform that is no longer listed
    let rows = filtered(D, words).filter(p => ctx.devOk(list(p.devices)));
    rows = rows.slice().sort(sorter(S.sort, S.rev));
    const nNew = catalogue(D, false).filter(p => found(p) > cutNew).length;
    const total = catalogue(D, S.all).length, nOwn = catalogue(D, S.all).filter(p => p.platform).length;

    const loaderCount = id => catalogue(D, S.all).filter(p => (hosts[p.id] || []).includes(id)).length;
    // what a tile says: the mods it leads to, by who wrote them, never one bare number
    const BRINGS = {"hot-load": "no new flash per mod", "safe-boot": "safe boot", "web-builder": "browser builder", "desktop-app": "desktop app",
      "emulator": "emulator", "sdk": "SDK", "tests": "tests", "profiling": "profiling"};   // long labels: scripts/build.py
    const tileCount = l => { const ms = catalogue(D, S.all).filter(p => !p.packs && (hosts[p.id] || []).includes(l.id)), own = ms.filter(m => byMaker(l, m)).length;
      return [own ? `${own} by ${makers(l)[0]}` : "", ms.length - own ? `${ms.length - own} by others` : ""].filter(Boolean).join(", ") || "no mods listed"; };
    const tileBrings = l => list(l.brings).map(b => BRINGS[b] || b).join(" · ");
    // the picker lists platforms with catalogued mods for the chosen devices; the chosen one always stays visible,
    // so a device filter can never hide the way back. Platforms whose mods are not catalogued one by one get tiles of their own below.
    // a part of a platform (part_of) has no tile of its own: it is named on the platform's
    const ls = loaders.filter(l => l.id === S.via || !l.part_of && (loaderCount(l.id) && ctx.devOk(list(l.devices))))
      .sort((a, b) => a.name.localeCompare(b.name, "en", {sensitivity: "base"}));   // by name: the counts are no ranking
    const quiet = loaders.filter(l => !l.part_of && !loaderCount(l.id) && l.id !== S.via && ctx.devOk(list(l.devices)))
      .sort((a, b) => a.name.localeCompare(b.name, "en", {sensitivity: "base"}));
    const devSummary = l => { const ds = list(l.devices).map(d => (ctx.devName[d] || d).replace(/ \(.*\)$/, ""));
      return ds.length > 2 ? `${ds.length} devices` : ds.join(", "); };
    const nHelp = S.via ? own(byId[S.via]).filter(isHelper).length : 0;
    const nPacks = S.via ? rows.filter(p => p.packs).length : 0;
    // the card shows the date the list is sorted by, and says which one it is; sorted by name it shows the last update
    const shown = SORTS[S.sort].date ? SORTS[S.sort] : SORTS.updated;
    const shownDate = p => shown.date(p) ? `${shown.word} ${shown.date(p)}` : shown === SORTS.released ? "release date not known" : "";
    const dateTitle = shown.title;

    const devs = p => list(p.devices).map(d => `<span class="md-tag" style="--dc:var(--c-${esc(d)})">${esc((ctx.devName[d] || d).replace(/ \(.*\)$/, ""))}</span>`).join("");
    const card = p => {
      const isNew = p.status !== "unverified" && found(p) > cutNew;
      // maturity words (wip, beta, stable...) are the authors' own and not checkable: only checkable facts are shown
      const st = SHOWN_STATUS[p.status] && p.status !== "unverified" ? `<span class="md-st">${SHOWN_STATUS[p.status]}</span>` : "";
      // a platform's mod: its own version and test state, and where it comes from; the OS is the platform's
      const os = p.platform ? [p.version ? `version ${p.version}` : "", TESTED[p.tested] || "tests not stated", p.access === "beta" ? "closed beta" : ""].filter(Boolean).join(" · ")
        : p.base_os ? short(p.base_os, 70) : "";
      const from = p.platform && p.origin && byId[p.origin] ? ` · from <a href="?p=${esc(p.origin)}">${esc(byId[p.origin].name.replace(/\s*\(.*\)$/, ""))}</a>` : "";
      return `<article style="--dc:var(--c-${esc(list(p.devices)[0] || "")})" class="md-card md-k-${esc(p.kind)}${["unreachable", "unverified"].includes(p.status) ? " md-dim" : ""}">
        <div class="md-top">${isNew ? `<span class="md-new">new</span>` : ""}${p.status === "unverified" ? `<span class="md-st">unverified lead</span>` : st}${p.packs ? `<span class="md-st">ready packs</span>` : ""}
          <a class="md-perma" href="?p=${esc(p.platform || p.id)}" title="Page of this entry, with a link you can share">details</a><span class="md-date" title="${dateTitle}">${esc(shownDate(p) || "")}</span></div>
        <h3>${p.repo ? `<a href="${esc(p.repo)}">${esc(p.name)}</a>` : esc(p.name)}</h3>
        <div class="md-by">${esc(short(p.author, 60))}${from}</div>
        <p>${esc(p.summary || short(p.notes, feats(p).length ? 130 : 190))}</p>
        ${feats(p).length ? `<ul class="md-feat">${feats(p).slice(0, 4).map(f => `<li>${esc(f)}</li>`).join("")}${feats(p).length > 4
          ? `<li class="md-more"><a href="?p=${esc(p.id)}">${feats(p).length - 4} more</a></li>` : ""}</ul>` : ""}
        ${parts(D, p.id).map(q => `<p class="md-note">with <a href="?p=${esc(q.id)}">${esc(q.name)}</a></p>`).join("")}
        ${p.contains ? `<details><summary>What is inside</summary><div>${esc(p.contains)}</div></details>` : ""}
        <div class="md-foot">${devs(p)}<span class="md-via">via ${esc(via(p))}</span></div>
        ${os ? `<div class="md-os">${esc(os)}</div>` : ""}
      </article>`;
    };

    root.innerHTML = `
      <p class="md-lead">${total} mods: ${total - nOwn} projects of their own and ${nOwn} that ship with a platform. ${nNew} new in the last 7 days${S.all ? "" : nHidden ? ` (${nHidden} more are unreachable or not yet checked by us; tick the box below to see them)` : ""}.
        Mods are unofficial: <a href="https://github.com/70b185/aggregat/blob/master/hardware/common/recovery.md">read the recovery notes</a> before you flash anything.</p>
      <div class="md-ctl">
        <label class="md-chk"><input type="checkbox" id="md-all"${S.all ? " checked" : ""}> unreachable and unverified too</label>
      </div>
      <h2 class="md-h">Loaders and platforms <span>pick one to see its mods</span></h2>
      <div class="md-loaders">
        ${ls.map(l => `<button class="md-ld${S.via === l.id ? " on" : ""}" data-v="${esc(l.id)}" title="${esc(l.summary || short(l.notes, 220))}">
          <b>${esc(short(l.name, 48))}</b><span>${tileCount(l)} · ${esc(devSummary(l))}</span>${tileBrings(l) ? `<span>${esc(tileBrings(l))}</span>` : ""}${parts(D, l.id).map(q =>
            `<span>with <b>${esc(q.name.replace(/\s*\(.*\)$/, ""))}</b>: ${esc(tileBrings(q))}</span>`).join("")}</button>`).join("")}
      </div>
      ${quiet.length ? `<h2 class="md-h">More loaders and patchers <span>the name opens the repo, "details" our entry; we list no separate mods for them</span></h2>
      <div class="md-loaders md-more-ld">
        ${quiet.map(l => { const name = esc(l.name.replace(/\s*\(.*\)$/, ""));     // like a mod's card: name -> repo, details -> our entry
          return `<div class="md-ld md-ld-card">
          <div class="md-ld-top"><b>${l.repo ? `<a href="${esc(l.repo)}">${name}</a>` : name}</b><a class="md-perma" href="?p=${esc(l.id)}" title="Page of this entry, with a link you can share">details</a></div>
          <span>${esc(devSummary(l))}${tileBrings(l) ? ` · ${esc(tileBrings(l))}` : ""}</span><span>${esc(l.summary || short(l.notes, 140))}</span></div>`; }).join("")}
      </div>` : ""}
      <h2 class="md-h">${S.via ? `Mods for ${esc(byId[S.via].name)} <button class="md-x" id="md-clear">show all</button>` : "Mods"} <span>${rows.length - nPacks} shown${nPacks ? ", plus ready packs of them" : ""}${nHelp ? `; <a href="?p=${esc(S.via)}">${nHelp} helper modules</a> are on the platform's page` : ""}</span>
        <span class="md-sort"><label for="md-sort">Sort by</label>
          <select id="md-sort">${Object.entries(SORTS).map(([k, s]) => `<option value="${k}"${S.sort === k ? " selected" : ""}>${s.label}</option>`).join("")}</select>
          <button class="md-x" id="md-rev" title="Turn the order round">${SORTS[S.sort].turn[S.rev ? 1 : 0]}</button></span></h2>
      ${S.via ? parts(D, S.via).map(q => `<p class="md-note"><a href="?p=${esc(q.id)}">${esc(q.name)}</a> is part of ${esc(byId[S.via].name)}: ${esc(q.summary)}</p>`).join("")
        + packsFor(D, S.via).map(q => `<p class="md-note"><a href="?p=${esc(q.id)}">${esc(q.name)}</a> by ${esc(q.author)}: ${esc(q.summary)}</p>`).join("") : ""}
      <div class="md-grid">${rows.map(card).join("") || `<div class="empty">${S.via && ctx.devs.length
        ? `${esc(byId[S.via].name)} has no catalogued mods for the chosen device. <button class="md-x" id="md-clear2">show all of its mods</button>`
        : "Nothing matches."}</div>`}</div>`;

    const c = document.getElementById("count"); if (c) c.textContent = rows.length === total ? `${total} mods` : `${rows.length} of ${total} mods`;
    const redraw = () => draw(root, D, ctx);
    // the list is drawn anew: give the control its focus back, so the keyboard can go on choosing
    const again = id => { (ctx.rerender || redraw)(); const el = document.getElementById(id); if (el) el.focus(); };
    root.querySelector("#md-sort").onchange = e => { S.sort = e.target.value; S.rev = false; again("md-sort"); };
    root.querySelector("#md-rev").onclick = () => { S.rev = !S.rev; again("md-rev"); };
    root.querySelector("#md-all").onchange = e => { S.all = e.target.checked; (ctx.rerender || redraw)(); };   // the device bar counts follow
    root.querySelector(".md-loaders").onclick = e => { const b = e.target.closest("button"); if (!b) return;
      S.via = S.via === b.dataset.v ? "" : b.dataset.v; (ctx.rerender || redraw)(); };
    const x = root.querySelector("#md-clear"); if (x) x.onclick = () => { S.via = ""; (ctx.rerender || redraw)(); };
    const x2 = root.querySelector("#md-clear2"); if (x2) x2.onclick = () => (ctx.clearDevices || redraw)();
  }
  // state for the page address (?via=, ?sort=, ?rev=1, ?all=1), so a filtered view can be shared
  const getState = () => ({via: S.via, sort: S.sort === "updated" ? "" : S.sort, rev: S.rev ? "1" : "", all: S.all ? "1" : ""});
  const setState = st => { if (st.via) S.via = st.via; if (SORTS[st.sort]) S.sort = st.sort; if (st.rev === "1") S.rev = true; if (st.all === "1") S.all = true; };
  window.AggMods = {draw, ownMods, catalogue, feats, showsHidden: () => S.all, filtered, getState, setState, sorter, released};
})();
