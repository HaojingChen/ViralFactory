// A component owns an SVG inside the layout's subtitle-safe area. All motion is seekable.
window.MG = (() => {
  const library = new Map();
  function register(spec, build) {
    if (library.has(spec.name)) throw Error('Duplicate component ' + spec.name);
    library.set(spec.name, { spec, build });
  }

  function draw(api) {
    const { S, D, W, u, wide, zoneTop, zoneBot, sv, dur, ease, clamp, SPD, backdrop } = api;
    const { spec, build } = library.get(S.layout);
    const bgAt = backdrop(.82);
    if (api.light && !S.image) api.el('div', 'shade', { background: 'var(--bg)', opacity: .40 });
    const w = wide ? 1600 : 900, h = wide ? 640 : 1200;
    const svg = sv('svg', { width: W - 176*u, height: zoneBot-zoneTop, viewBox: '0 0 '+w+' '+h }, null,
      { position: 'absolute', left: 88*u+'px', top: zoneTop+'px', overflow: 'visible' });
    const fg = 'var(--fg)', bg = 'var(--bg)', a = api.ink;
    const b = D.style === 'bold' ? '#40205d' : ['paper', 'minimal', 'cinema', 'gold'].includes(D.style) ? fg : 'var(--accent2)';
    const on = ['news', 'paper', 'minimal', 'bold'].includes(D.style) ? '#fff' : '#10131b';
    const mix = (color, n, base = bg) => `color-mix(in srgb, ${color} ${n}%, ${base})`;
    const line = mix(fg, 24), soft = mix(fg, 74), panel = mix(fg, 8);
    const group = (p = svg) => sv('g', {}, p);
    const rect = (p, x, y, width, height, fill, rx = 0, attrs) =>
      sv('rect', { x, y, width, height, fill, rx, ...attrs }, p);
    const dot = (p, cx, cy, r, fill, attrs) => sv('circle', { cx, cy, r, fill, ...attrs }, p);
    const path = (p, d, stroke, width = 3, fill = 'none', attrs) =>
      sv('path', { d, fill, stroke, 'stroke-width': width, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', ...attrs }, p);
    const fits = [], frames = [];
    const afterFit = fn => fits.push(fn);
    const text = (p, value, x, y, size, max, color = fg, anchor = 'middle', face = 'ft', weight = 800) => {
      const node = sv('text', { x, y: y + size*.34, fill: color, 'text-anchor': anchor },
        p, { fontSize: size+'px', fontWeight: weight, fontFamily: 'var(--'+face+')', fontVariantNumeric: 'tabular-nums' });
      node.textContent = value;
      fits.push(() => {
        const k = Math.min(1, max / (node.getComputedTextLength() || 1));
        node.style.fontSize = size*k+'px';
        node.setAttribute('y', y + size*k*.34);
      });
      return node;
    };
    const still = !!D.still || matchMedia('(prefers-reduced-motion: reduce)').matches;
    const reveal = S.reveal || (S.items || [S]).map((_, i) => .12 + i*.36);
    const at = i => reveal[i] ?? 0;
    // Start in speech seconds. Compress the finish on short shots, leaving a frame to settle.
    const tween = (start, seconds, fn) => {
      const end = Math.max(0, dur-.06);
      start = Math.min(start, end*.88);
      const span = Math.min(seconds/SPD, end-start);
      frames.push(t => fn(still || t >= end ? 1 : clamp((t-start)/span), t));
    };
    const enter = (node, start = 0, dx = 0, dy = 36, seconds = .44) => tween(start, seconds, q => {
      const k = 1-ease(q);
      node.setAttribute('opacity', 1-k);
      node.setAttribute('transform', `translate(${k*dx} ${k*dy})`);
    });
    const trace = (node, start, seconds = .48, share = 1) => {
      node.setAttribute('pathLength', 1);
      tween(start, seconds, q => {
        node.style.visibility = q && share ? 'visible' : 'hidden';
        node.setAttribute('stroke-dasharray', share*ease(q)+' 2');
      });
    };
    const count = (p, v, x, y, size, max, start, seconds, color = a, suffix = '', anchor = 'middle', digits) => {
      const places = digits ?? (v.toFixed(6).replace(/0+$/, '').split('.')[1] || '').length;
      const fmt = n => n.toLocaleString('en-US', {minimumFractionDigits:places, maximumFractionDigits:places}) + suffix;
      const node = text(p, fmt(v), x, y, size, max, color, anchor, 'fn', 900);
      tween(start, seconds, q => { node.textContent = fmt(v*ease(q)); });
      return node;
    };
    const title = value => {
      const g = group();
      rect(g, 8, 10, 13, 68, a, 5);
      text(g, value, 52, 42, wide ? 67 : 72, w-64, fg, 'start');
      enter(g, 0, -45, 0);
    };
    // A short heading can break at a word or between CJK glyphs.
    const wrap = (value, length) => {
      const chars = Array.from(value.trim());
      if (chars.length <= length) return [value];
      const mid = Math.ceil(chars.length/2);
      const spaces = chars.map((c,i) => c === ' ' ? i : -1).filter(i => i > 0);
      let cut = spaces.sort((x,y) => Math.abs(x-mid)-Math.abs(y-mid))[0] || mid;
      while (cut < chars.length-1 && /[，。？！、；：,.!?)）”]/.test(chars[cut])) cut++;
      return [chars.slice(0,cut).join(''), chars.slice(cut).join('').trim()];
    };
    const tick = build({ ...api, spec, svg, w, h, fg, bg, a, b, on, mix, line, soft, panel,
      group, rect, dot, path, text, title, wrap, count, afterFit, still, reveal, at, tween, enter, trace });
    let fitted = false;
    return t => {
      if (!fitted && document.fonts.status === 'loaded') { fits.forEach(fn => fn()); fitted = true; }
      if (still) t = dur;
      if (bgAt) bgAt(t);
      frames.forEach(fn => fn(t));
      if (tick) tick(t);
    };
  }
  return { register, draw, has: name => library.has(name) };
})();
