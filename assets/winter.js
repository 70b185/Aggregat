/* Winter theme: falling snow behind the page, a string of lights with one bulb per device colour, a small snowman.
   Shows itself from 1 December to 31 January and does nothing for the rest of the year; the button in the header
   turns it off (kept in localStorage). To remove it for good, delete this file and its <script> tag in index.html.
   Cheap on purpose: no canvas, no timers, no work per frame in JavaScript. Everything that moves is a CSS animation of
   transform, translate or opacity, which the browser runs outside the main thread and pauses in a hidden tab. */
(() => {
  const month = new Date().getMonth();
  if (month !== 11 && month !== 0) return;
  const root = document.documentElement, KEY = "aggregat-winter";
  const saved = () => { try { return localStorage.getItem(KEY); } catch (e) { return null; } };
  const svg = (w, h, body) => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${body}</svg>`)}")`;

  // The lights: the --c-<device> colours of index.html, so a new device gets its bulb by itself.
  const vars = document.querySelector("style").sheet.cssRules[0].style;
  const bulbs = [...vars].filter(n => n.startsWith("--c-")).map(n => vars.getPropertyValue(n).trim());
  const STEP = 44, ARCS = 4, W = bulbs.length * STEP, ARC = W / ARCS, H = 34;
  const wireY = x => { const t = (x % ARC) / ARC; return 1 + 40 * t * (1 - t); };   // each arc sags 10 px
  const bulb = (c, i, glow) => {
    const x = (i + .5) * STEP, y = wireY(x);
    return glow ? `<circle cx="${x}" cy="${y + 9}" r="12" fill="url(#g${i})"/><ellipse cx="${x}" cy="${y + 9}" rx="3.6" ry="5" fill="${c}"/><ellipse cx="${x - 1}" cy="${y + 7.5}" rx="1" ry="1.8" fill="#fff" opacity=".7"/>`
      : `<rect x="${x - 1.8}" y="${y}" width="3.6" height="5" fill="#7d8088"/><ellipse cx="${x}" cy="${y + 9}" rx="3.6" ry="5" fill="${c}" opacity=".35"/>`;
  };
  const glowDefs = bulbs.map((c, i) => `<radialGradient id="g${i}"><stop offset="0" stop-color="${c}" stop-opacity=".55"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`).join("");
  const wire = Array.from({length: ARCS}, (_, i) => `M${i * ARC} 1q${ARC / 2} 20 ${ARC} 0`).join("");
  const string = svg(W, H, `<path d="${wire}" fill="none" stroke="#7d8088" stroke-width="1.2"/>` + bulbs.map((c, i) => bulb(c, i, false)).join(""));
  const lit = odd => svg(W, H, `<defs>${glowDefs}</defs>` + bulbs.map((c, i) => i % 2 === odd ? bulb(c, i, true) : "").join(""));

  // Snow lying on the platform tiles.
  const DRIFT = "C122 5 120 9 112 9S102 5 94 6 84 10 74 9 62 4 54 5 44 8 36 8 26 5 18 6 8 5 0 5";
  const cap = (fill, edge) => svg(130, 11, [`M0 0H130V5${DRIFT}Z" fill="${fill}`, `M130 5${DRIFT}" fill="none" stroke="${edge}`].map(p => `<path d="${p}"/>`).join(""));

  const css = document.createElement("style");
  css.textContent = `
  :root { --w-snow:#a9bed6; --w-tree:#2f7a57; --w-tree2:#4c9a75; --w-ball:#fff; --w-edge:#a9bed6; --w-cap:${cap("#e6eef7", "#b4c7dc")}; }
  @media (prefers-color-scheme:dark) { :root { --w-snow:#fff; --w-tree:#1d4a37; --w-tree2:#2a6349; --w-ball:#e6edf5; --w-edge:#8fa3b8; --w-cap:${cap("#dbe4ee", "#dbe4ee")}; } }
  header { position:relative; }
  .w-btn { position:absolute; top:12px; right:20px; width:32px; height:32px; padding:0; border:0; background:none; color:var(--mute); font:18px/32px var(--sans); cursor:pointer; opacity:.6; }
  .w-btn:hover, .winter .w-btn { opacity:1; } .w-btn:hover { color:var(--fg); }
  h1 { padding-right:36px; }
  .w-snow, .w-scene { display:none; }
  .winter header { padding-top:42px; background:${string} repeat-x 0 0; }
  .winter header::before, .winter header::after { content:""; position:absolute; inset:0 0 auto; height:${H}px; pointer-events:none;
    background:${lit(0)} repeat-x 0 0; animation:w-blink 5s ease-in-out infinite; }
  .winter header::after { background-image:${lit(1)}; animation-delay:-2.5s; }
  @keyframes w-blink { 0%, 40%, 100% { opacity:1; } 55%, 85% { opacity:.25; } }
  .winter .w-btn { top:36px; }
  .winter .devbar { background:none; } .winter .net-wrap, .winter .md-x { background:var(--bg); }
  .winter .w-snow { display:block; position:fixed; inset:0; z-index:-1; overflow:hidden; pointer-events:none; color:var(--w-snow); }
  .w-snow i { position:absolute; top:-20px; animation:w-fall 20s linear infinite, w-sway 5s ease-in-out infinite alternate; }
  .w-dot { border-radius:50%; background:currentColor; } .w-snow svg { display:block; }
  @keyframes w-fall { to { transform:translate3d(0, calc(100vh + 40px), 0); } }
  @keyframes w-sway { from { translate:-14px; } to { translate:14px; } }
  .winter .md-ld { position:relative; }
  .winter .md-ld::before { content:""; position:absolute; top:-5px; left:-2px; right:-2px; height:11px; border-radius:5px 5px 0 0; background:var(--w-cap) repeat-x 0 0; pointer-events:none; }
  .winter .md-ld:nth-child(even)::before { background-position:-57px 0; }
  .winter .w-scene { display:block; position:absolute; right:28px; bottom:-1px; pointer-events:none; }
  .winter header:has(.subnav:not(:empty), nav:empty) .w-scene { display:none; }
  @media (max-width:760px) { .winter .w-scene, .w-snow i:nth-child(2n) { display:none; } }
  @media (prefers-reduced-motion:reduce) { .winter .w-snow { display:none; } .winter header::before, .winter header::after { animation:none; } }
  @media print { .winter .w-snow { display:none; } }`;
  document.head.append(css);
  root.classList.toggle("winter", saved() !== "off");

  document.addEventListener("DOMContentLoaded", () => {
    const rnd = (a, b) => a + Math.random() * (b - a);
    const snow = document.createElement("div");
    snow.className = "w-snow";
    snow.setAttribute("aria-hidden", "true");
    // (a star is an <svg> inside an <i>: Chrome runs the two animations on the main thread when they sit on the <svg> itself)
    snow.innerHTML = Array.from({length: 36}, (_, i) => {
      // near flakes are larger, brighter and faster; every sixth one is drawn as a star
      const near = Math.random(), star = i % 6 === 0, size = star ? rnd(10, 15) : 2 + near * 4, t = 26 - near * 12;
      const style = `left:${rnd(0, 100).toFixed(1)}%;width:${size.toFixed(1)}px;height:${size.toFixed(1)}px;opacity:${(.3 + near * .5).toFixed(2)};`
        + `animation-duration:${t.toFixed(1)}s,${rnd(3, 6).toFixed(1)}s;animation-delay:${(-rnd(0, t)).toFixed(1)}s,${(-rnd(0, 6)).toFixed(1)}s`;
      return star ? `<i style="${style}"><svg viewBox="-8 -8 16 16" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round">${[0, 60, 120].map(a =>
        `<path transform="rotate(${a})" d="M0-7V7M-2-6L0-4 2-6M-2 6L0 4 2 6"/>`).join("")}</svg></i>` : `<i class="w-dot" style="${style}"></i>`;
    }).join("");
    document.body.append(snow);

    const header = document.querySelector("header");
    const fir = (x, h, c) => `<g transform="translate(${x} 60) scale(${h / 50})" fill="var(${c})"><path d="M-2 0h4v-6h-4z" fill="#7a5a3c"/><path d="M0-50L10-34H5L14-20H8L18-5H-18L-8-20H-14L-5-34H-10Z"/>
      <path d="M0-50L10-34Q5-36 2-33T-5-35-10-34ZM-14-20L-9-27Q-3-22 1-25T9-27L14-20Q8-22 3-19T-6-21-14-20Z" fill="var(--w-ball)" opacity=".9"/></g>`;
    header.insertAdjacentHTML("beforeend", `<svg class="w-scene" width="190" height="62" viewBox="0 0 190 62" aria-hidden="true">
      ${fir(34, 34, "--w-tree2")}${fir(62, 50, "--w-tree")}${fir(158, 40, "--w-tree2")}
      <g stroke="var(--w-edge)" fill="var(--w-ball)"><circle cx="112" cy="46" r="13"/><circle cx="112" cy="25" r="9.5"/></g>
      <path d="M102 24a10 10 0 0 1 20 0" fill="none" stroke="#5b6470" stroke-width="2.4"/><rect x="99.5" y="21" width="5" height="9" rx="2" fill="var(--accent)"/><rect x="119.5" y="21" width="5" height="9" rx="2" fill="var(--accent)"/>
      <circle cx="108.5" cy="23" r="1.2" fill="#222"/><circle cx="115" cy="23" r="1.2" fill="#222"/><path d="M111 26l8 1.5-8 1.5z" fill="#f07a1f"/>
      <g fill="#222"><circle cx="112" cy="41" r="1.2"/><circle cx="112" cy="46" r="1.2"/><circle cx="112" cy="51" r="1.2"/></g>
      <path d="M0 62Q20 54 48 57T100 57 150 56 190 62Z" fill="var(--w-ball)" stroke="var(--w-edge)" stroke-width=".8"/></svg>
      <button type="button" class="w-btn">❄︎</button>`);
    const btn = header.querySelector(".w-btn");
    const label = () => { const on = root.classList.contains("winter"); btn.title = `Winter theme: ${on ? "on" : "off"}`; btn.setAttribute("aria-label", "Winter theme"); btn.setAttribute("aria-pressed", on); };
    label();
    btn.onclick = () => {
      const on = root.classList.toggle("winter");
      try { localStorage.setItem(KEY, on ? "on" : "off"); } catch (e) {}
      label();
    };
  });
})();
