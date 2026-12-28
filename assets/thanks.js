/* A thank-you for one day: 2026-12-28 (Vienna time), for Analog Meat, the first public Analog Heat +FX mod we have found,
   and for ceredmeat, whose FLEXMODS three of its effects come from.
   A Drive knob turns up, its eight lights (one per circuit of the Heat) come on, the sine on the small screen saturates
   and ends as a heart. Shown on the mods list with only the Analog Heat picked, on the page of Analog Meat and on
   d/analog-heat/. After that day the file does nothing: delete it with its <script> tags in index.html and
   scripts/site_pages.py. */
(() => {
  const today = () => new Date().toLocaleDateString("sv-SE", {timeZone: "Europe/Vienna"}) === "2026-12-28";
  if (!today()) return;
  const W = 80, H = 40, N = 120, LOOP = 16;   // screen pixels, points of the line, seconds
  const still = matchMedia("(prefers-reduced-motion:reduce)");
  const ramp = (t, a, b) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x); };

  const css = document.createElement("style");
  css.textContent = `
  .ty { width:max-content; font:13px/1.4 system-ui, sans-serif; }
  .ty-unit { display:flex; align-items:center; gap:10px; padding:0 14px 0 4px; background:#17181a; border:1px solid #2c2d31; border-radius:6px; }
  .ty-unit svg { display:block; width:96px; height:104px; }
  .ty-unit canvas { width:${W * 2}px; height:${H * 2}px; background:#050506; border-radius:3px; image-rendering:pixelated; }
  .ty p { margin:6px 2px 0; text-align:right; }
  #out-ty { padding:16px 24px 0; }
  @media (min-width:1200px) { #out-ty { position:relative; height:0; padding:0; } #out-ty .ty { position:absolute; top:14px; right:24px; } }
  @media print { .ty { display:none; } }`;

  function build() {
    const el = document.createElement("div");
    el.className = "ty";
    const at = (i, r) => { const a = (-135 + i * 270 / 7) * Math.PI / 180; return [48 + r * Math.sin(a), 62 - r * Math.cos(a)]; };
    el.innerHTML = `<div class="ty-unit" aria-hidden="true"><svg viewBox="0 0 96 104">
        <defs><radialGradient id="ty-g"><stop offset=".3" stop-color="#ff5a1f" stop-opacity=".75"/><stop offset="1" stop-color="#f23d61" stop-opacity="0"/></radialGradient>
        <linearGradient id="ty-k" x2="0" y2="1"><stop stop-color="#4a4b50"/><stop offset="1" stop-color="#1f2023"/></linearGradient></defs>
        <circle class="ty-glow" cx="48" cy="62" r="42" fill="url(#ty-g)"/>
        ${Array.from({length: 8}, (_, i) => { const [x, y] = at(i, 32); return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.2" fill="#3a3b40"/><circle class="ty-led" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.4" fill="#ff7a45"/>`; }).join("")}
        <circle cx="48" cy="62" r="23" fill="#0c0c0e"/>
        <g class="ty-knob"><circle cx="48" cy="62" r="21" fill="none" stroke="#3b3c41" stroke-width="3" stroke-dasharray="2.2 2.2"/></g>
        <circle cx="48" cy="62" r="18.5" fill="url(#ty-k)"/>
        <g class="ty-knob"><path d="M48 58V44" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></g>
        <g fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"><path class="ty-steam"/><path class="ty-steam"/><path class="ty-steam"/></g>
      </svg><canvas width="${W}" height="${H}"></canvas></div>
      <p>Thank you, <a href="https://github.com/ceredmeat/FLEXMODS">ceredmeat</a> &amp; <a href="https://github.com/hillbillypolenta/analog-meat">hillbillypolenta</a></p>`;
    const all = s => [...el.querySelectorAll(s)];
    const glow = all(".ty-glow")[0], leds = all(".ty-led"), knobs = all(".ty-knob"), steam = all(".ty-steam");
    const px = all("canvas")[0].getContext("2d");
    px.fillStyle = "#fff";

    function draw(s) {
      const t = s % LOOP;
      const drive = ramp(t, 1, 6.5) - ramp(t, 13, 15.2), heat = ramp(t, 2.5, 8) - ramp(t, 12.5, 15.8), love = ramp(t, 7.6, 9) - ramp(t, 13, 14.2);
      knobs.forEach(k => k.setAttribute("transform", `rotate(${-135 + 270 * drive} 48 62)`));
      leds.forEach((l, i) => l.setAttribute("opacity", ramp(drive * 7, i - .7, i) * (i || drive > .01 ? 1 : 0)));
      glow.setAttribute("opacity", heat);
      steam.forEach((p, i) => {                 // each wisp rises, sways and thins out, one after the other
        const u = (s / 4 + i / 3) % 1, x = 38 + i * 10, y = 48 - u * 26, w = 3 * Math.sin(s * 1.3 + i * 2);
        p.setAttribute("d", `M${x} ${y}q${3 + w} -5 0 -10t0 -10`);
        p.setAttribute("opacity", heat * .5 * Math.sin(Math.PI * u));
      });
      // the line on the screen: a sine, driven until it is nearly square, then bent into a heart that beats
      const k = .3 + 7 * drive ** 2, amp = (8 + 7 * drive) / Math.tanh(k), size = 1 + .09 * Math.max(0, Math.sin((t - 9) * Math.PI * 1.6)) ** 4 * love;
      px.clearRect(0, 0, W, H);
      let ox, oy;
      for (let i = 0; i <= N; i++) {
        const a = (i / N * 2 - 1) * Math.PI;
        const wx = i / N * (W - 1), wy = H / 2 - amp * Math.tanh(k * Math.sin(a * 2.5 - s * 1.6));
        const hx = W / 2 + size * 16 * Math.sin(a) ** 3, hy = H / 2 - 1.5 - size * (13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a));
        const x = wx + (hx - wx) * love, y = wy + (hy - wy) * love, n = i ? Math.ceil(Math.max(Math.abs(x - ox), Math.abs(y - oy), 1)) : 1;
        for (let j = 1; j <= n; j++) px.fillRect(Math.round(i ? ox + (x - ox) * j / n : x), Math.round(i ? oy + (y - oy) * j / n : y), 1, 1);
        ox = x; oy = y;
      }
    }
    let start, last = -1;
    const frame = now => {
      if (!el.isConnected) { start = undefined; return; }
      start ??= now;
      const s = (now - start) / 1000;
      if (still.matches) { draw(10); return; }
      if (Math.floor(s / LOOP) !== Math.floor(last / LOOP) && !today()) { el.remove(); return; }
      if (s - last > .03) { draw(s); last = s; }
      requestAnimationFrame(frame);
    };
    el.play = () => { last = -1; requestAnimationFrame(frame); };
    return el;
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.head.append(css);
    const el = build(), out = document.getElementById("out");
    if (!out) { document.querySelector("h1").after(el); el.play(); return; }   // d/analog-heat/
    const box = document.createElement("div");
    box.id = "out-ty";
    const place = () => {
      const q = new URLSearchParams(location.search);
      const here = q.get("p") === "analog-meat" || (q.get("t") === "mods" && q.get("d") === "analog-heat");
      if (here === box.isConnected) return;
      if (here) { box.append(el); out.before(box); el.play(); } else box.remove();
    };
    new MutationObserver(place).observe(out, {childList: true});   // every view redraws #out
  });
})();
