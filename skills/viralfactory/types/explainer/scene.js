/*
  The `scene` layout: a flat (MG) illustration drawn by code. layout.html calls window.VFScene(C) with its helpers and
  draws what it returns at every moment. Pure function of t, like every layout: no timers, no randomness but a seed.

  A scene is a set (the place, drawn here), people (flat figures in a pose), props (icons from the flat emoji set,
  resolved by explainer.py to files), tags (price tags, stickers, signs, labels, big words, words struck through),
  speech bubbles, and a screen (a report board whose number counts up and whose curve draws itself). The whole
  picture comes slowly closer over the shot; people walk, wave and breathe; props drift when told to.

  Fields (types/explainer/README.md, "scene"): set, sign, planet, people, props, tags, screen, title, kicker.
  Places are shares of the frame: x from the left, y from the top; a person's y is where their feet are.

  A tall frame (H > W, a 9:16 film) is composed for itself: the floor higher (0.76, so the subtitles sit on it and the
  action in the middle of the phone), the furniture and screens of each set laid out for a narrow frame, words sized
  from 1.25 × the width instead of the height, and tags and bubbles kept inside the frame. A wide frame is drawn
  exactly as before: every change below is gated on TALL.
*/
window.VFScene = (C) => {
  const { S, W, H, u, el, sv, esc, prog, ease, back, clamp, dur, idx, kenEase, LK } = C;
  const SC = LK.scene || {};
  // ---------------------------------------------------------------- colours (a look may change any of them)
  const P = Object.assign({
    wall: '#ebe8e1', wall2: '#f4f2ed', floor: '#d5cfc3', floor2: '#c5beb0', sky: '#d3e4ea', sky2: '#eef3f1',
    ground: '#ccc5b5', road: '#5d616d', bldg: ['#cad4db', '#b9c5ce', '#d9dee3', '#adbac5'], bldg2: ['#9fb0bd', '#8ea1b0', '#a9b8c3'],
    space: '#0c0a22', space2: '#1d1742', night: '#141a36', night2: '#2b3060', lit: '#f6d18a',
    ink: '#2a2c38', green: '#2f7d5b', red: '#d9485f', teal: '#3aa39a', yellow: '#f2c14e', purple: '#8c7ae6', blue: '#4f86c6',
    shirt: ['#3f8f6b', '#e08a5a', '#8c6cc8', '#e2b84a', '#4f86c6', '#d9576b', '#7a8a99', '#c98c6c'],
    pants: ['#3a3f4f', '#5a4636', '#2f4858', '#44404a', '#6b7280'],
    skin: ['#f2c9a5', '#dba783', '#bf8560', '#f6d6bd', '#a86e4c'],
    hair: ['#2b2523', '#4a3328', '#6e4426', '#1f1f2e', '#8a8f99'],
    screen: '#171a30', screenLine: '#39406b', screenTitle: '#5fd3c4', screenValue: '#f2c14e',
  }, SC.colors || {});
  const NS = 'http://www.w3.org/2000/svg';
  let seed = (idx + 1) * 9301 + 49297;
  const rnd = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
  const X = (x) => x * W, Y = (y) => y * H, uu = (n) => n * u;
  const TALL = H > W;                              // a portrait frame (see the top): everything gated on it
  const TU = TALL ? Math.min(H, W * 1.25) : H;     // what text sizes are shares of
  const TY = (y) => y * TU;
  const markup = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<span class="sm">$1</span>').replace(/\n/g, '<br>');
  const num = (v, d) => (v == null || v === '' || isNaN(+v) ? d : +v);

  const set = String(S.set || 'plain');
  const DARK = new Set(['space', 'night', 'control']);
  const dark = DARK.has(set);
  // where feet stand: the floor or the ground of the set
  const GY = num(SC.ground, TALL ? ({ space: 0.84, control: 0.86, field: 0.78, sea: 0.78, sunset: 0.78 }[set] || 0.76)
    : ({ space: 0.9, control: 0.9, field: 0.86, sea: 0.86, sunset: 0.88 }[set] || 0.87));

  // ---------------------------------------------------------------- the picture, slowly closer
  const box = el('div', 'abs', { inset: 0, overflow: 'hidden' });
  const cam = el('div', 'abs', { inset: 0, transformOrigin: `${W / 2}px ${H * 0.55}px` }, null, box);
  const back_ = sv('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, cam, { position: 'absolute', left: 0, top: 0 });
  const drift = [];     // layers of the set that move by themselves (stars, clouds)
  const g = (parent, attrs) => sv('g', attrs || {}, parent);
  const rect = (p, x, y, w, h, fill, r = 0, extra = {}) => sv('rect', { x, y, width: Math.max(0, w), height: Math.max(0, h), rx: r, fill, ...extra }, p);
  const circ = (p, cx, cy, r, fill, extra = {}) => sv('circle', { cx, cy, r, fill, ...extra }, p);
  const path = (p, d, fill, extra = {}) => sv('path', { d, fill, ...extra }, p);
  const grad = (id, stops, vertical = true) => {
    const defs = back_.querySelector('defs') || sv('defs', {}, back_);
    const lg = sv('linearGradient', { id, x1: 0, y1: 0, x2: vertical ? 0 : 1, y2: vertical ? 1 : 0 }, defs);
    stops.forEach(([o, c]) => sv('stop', { offset: o, 'stop-color': c }, lg));
    return `url(#${id})`;
  };
  const stars = (n, y1 = 1) => {
    const lay = g(back_);
    for (let i = 0; i < n; i++) {
      const r = (0.5 + rnd() * rnd() * 2.2) * u, x = rnd() * W * 1.1, y = rnd() * H * y1;
      circ(lay, x, y, r, rnd() < 0.12 ? '#cdb8ff' : '#ffffff', { opacity: (0.35 + rnd() * 0.65).toFixed(2) });
    }
    drift.push((tt) => lay.setAttribute('transform', `translate(${(-tt * 6 * u).toFixed(2)} 0)`));
    return lay;
  };
  const skyline = (y0, hMin, hMax, colors, opacity = 1, windows = null) => {
    const lay = g(back_, { opacity });
    let x = -20 * u;
    while (x < W + 20 * u) {
      const w = (60 + rnd() * 110) * u, h = (hMin + rnd() * (hMax - hMin)) * H, c = colors[Math.floor(rnd() * colors.length)];
      rect(lay, x, y0 - h, w, h + 2, c);
      if (rnd() < 0.3) rect(lay, x + w * 0.3, y0 - h - 18 * u, w * 0.08, 18 * u, c);
      if (windows) for (let wy = y0 - h + 16 * u; wy < y0 - 20 * u; wy += 26 * u)
        for (let wx = x + 12 * u; wx < x + w - 18 * u; wx += 22 * u)
          if (rnd() < windows) rect(lay, wx, wy, 10 * u, 13 * u, P.lit, 1, { opacity: 0.85 });
      x += w + rnd() * 14 * u;
    }
    return lay;
  };
  const clouds = (n, y0, y1, color = '#ffffff', op = 0.8) => {
    const lay = g(back_, { opacity: op });
    for (let i = 0; i < n; i++) {
      const cx = rnd() * W, cy = Y(y0 + rnd() * (y1 - y0)), s = (0.6 + rnd() * 0.8) * u;
      const c = g(lay); [[0, 0, 46], [44, 8, 34], [-42, 10, 30], [18, -18, 30]].forEach(([dx, dy, r]) => circ(c, cx + dx * s, cy + dy * s, r * s, color));
      rect(c, cx - 70 * s, cy + 8 * s, 140 * s, 36 * s, color, 18 * s);
    }
    drift.push((tt) => lay.setAttribute('transform', `translate(${(tt * 10 * u).toFixed(2)} 0)`));
  };
  const floorBand = (y, c1, c2) => { rect(back_, 0, Y(y), W, H - Y(y), c1); rect(back_, 0, Y(y), W, 6 * u, c2); };
  const shelfRow = (x0, x1, y, depth = 1) => {
    rect(back_, x0, y, x1 - x0, 10 * u, '#b9ad99', 2);
    const cols = ['#2f3442', '#e9e2d6', '#8aa5b8', '#d98b7a', '#c9c2b6', '#2f3442'];
    for (let x = x0 + 14 * u; x < x1 - 40 * u; x += (46 + rnd() * 26) * u) {
      const h = (34 + rnd() * 26) * u * depth, w = (26 + rnd() * 14) * u;
      rect(back_, x, y - h, w, h, cols[Math.floor(rnd() * cols.length)], 4 * u);
    }
  };

  const SETS = {
    plain() { rect(back_, 0, 0, W, H, grad('pl', [[0, P.wall2], [1, P.wall]])); floorBand(GY + 0.02, P.floor, P.floor2); },
    room() {
      rect(back_, 0, 0, W, H, grad('rm', [[0, P.wall2], [1, P.wall]]));
      const wx = X(TALL ? 0.54 : 0.62), wy = Y(TALL ? 0.2 : 0.16), ww = X(TALL ? 0.38 : 0.26), wh = Y(TALL ? 0.22 : 0.36);
      rect(back_, wx - 10 * u, wy - 10 * u, ww + 20 * u, wh + 20 * u, '#ffffff', 6 * u);
      rect(back_, wx, wy, ww, wh, grad('rmw', [[0, '#bcd9e6'], [1, '#e3eef0']]));
      rect(back_, wx + ww / 2 - 5 * u, wy, 10 * u, wh, '#ffffff');
      if (TALL) { rect(back_, X(0.1), Y(0.25), X(0.26), Y(0.12), '#d7cfbf', 4 * u); rect(back_, X(0.12), Y(0.262), X(0.22), Y(0.096), '#9fb7a6', 2 * u); }
      else { rect(back_, X(0.14), Y(0.22), X(0.13), Y(0.17), '#d7cfbf', 4 * u); rect(back_, X(0.15), Y(0.24), X(0.11), Y(0.13), '#9fb7a6', 2 * u); }
      floorBand(GY + 0.01, P.floor, P.floor2);
    },
    shop() {
      rect(back_, 0, 0, W, H, grad('sh', [[0, P.wall2], [1, P.wall]]));
      const sy = Y(0.0), sh = TALL ? 150 * u : Y(0.085);
      rect(back_, 0, sy, W, sh, P.green);
      if (S.sign) { const t = sv('text', { x: W / 2, y: sy + sh * 0.68, 'text-anchor': 'middle', fill: '#ffffff', 'font-size': sh * 0.55,
        'font-weight': 900, 'letter-spacing': `${0.2}em` }, back_); t.textContent = S.sign; t.style.fontFamily = 'var(--ft)'; }
      const cy = TALL ? GY - 0.13 : 0.7;      // the counter's top
      (TALL ? [0.27, 0.37, 0.47, 0.57] : [0.3, 0.46, 0.62]).forEach((y) => shelfRow(X(0.06), X(0.94), Y(y)));
      floorBand(GY + 0.01, P.floor, P.floor2);
      rect(back_, X(0.06), Y(cy), X(0.88), Y(GY + 0.01 - cy), '#f3efe7', 8 * u, { stroke: '#d8d0c2', 'stroke-width': 3 * u });
      rect(back_, X(0.06), Y(cy), X(0.88), 12 * u, '#b9ad99', 4 * u);
    },
    office() {
      rect(back_, 0, 0, W, H, grad('of', [[0, '#eef1f3'], [1, '#dfe4e8']]));
      floorBand(GY + 0.01, '#cfd3d6', '#bfc5ca');
      if (TALL) {   // two desks, their monitors wide, not stretched tall
        for (let i = 0; i < 2; i++) {
          const cx = X(0.26 + i * 0.48), dy = Y(GY + 0.01) - 150 * u, dw = X(0.4);
          rect(back_, cx - dw / 2, dy, dw, 14 * u, '#c9b8a0', 3 * u);
          rect(back_, cx - dw / 2 + 10 * u, dy + 14 * u, 8 * u, Y(GY + 0.01) - dy - 14 * u, '#a99a86');
          rect(back_, cx + dw / 2 - 18 * u, dy + 14 * u, 8 * u, Y(GY + 0.01) - dy - 14 * u, '#a99a86');
          rect(back_, cx - 110 * u, dy - 150 * u, 220 * u, 136 * u, '#2f3442', 6 * u);
          rect(back_, cx - 98 * u, dy - 140 * u, 196 * u, 114 * u, '#7fa8d9', 3 * u, { opacity: 0.9 });
          rect(back_, cx - 4 * u, dy - 22 * u, 8 * u, 22 * u, '#2f3442');
        }
        // a window band of sky above the desks
        rect(back_, X(0.08), Y(0.18), X(0.84), Y(0.2), '#ffffff', 6 * u); rect(back_, X(0.09), Y(0.185), X(0.82), Y(0.19), grad('ofw', [[0, '#bcd9e6'], [1, '#e3eef0']]));
        rect(back_, X(0.5) - 5 * u, Y(0.185), 10 * u, Y(0.19), '#ffffff');
      }
      for (let i = 0; i < (TALL ? 0 : 3); i++) {
        const cx = X(0.2 + i * 0.3), dy = Y(0.66);
        rect(back_, cx - X(0.1), dy, X(0.2), 14 * u, '#c9b8a0', 3 * u);
        rect(back_, cx - X(0.09), dy + 14 * u, 8 * u, Y(GY + 0.01) - dy - 14 * u, '#a99a86');
        rect(back_, cx + X(0.09) - 8 * u, dy + 14 * u, 8 * u, Y(GY + 0.01) - dy - 14 * u, '#a99a86');
        rect(back_, cx - X(0.055), dy - Y(0.15), X(0.11), Y(0.13), '#2f3442', 6 * u);
        rect(back_, cx - X(0.047), dy - Y(0.14), X(0.094), Y(0.11), '#7fa8d9', 3 * u, { opacity: 0.9 });
        rect(back_, cx - 4 * u, dy - Y(0.02), 8 * u, Y(0.02), '#2f3442');
      }
    },
    lab() {
      rect(back_, 0, 0, W, H, grad('lb', [[0, '#eef3f4'], [1, '#dde6e8']]));
      // the board: in a tall frame wide and short, not a tall strip
      const [bx, by, bw, bh] = TALL ? [0.3, 0.2, 0.62, 0.18] : [0.55, 0.12, 0.36, 0.32];
      rect(back_, X(bx), Y(by), X(bw), Y(bh), '#ffffff', 6 * u, { stroke: '#c5ced2', 'stroke-width': 4 * u });
      path(back_, TALL ? `M${X(0.35)} ${Y(0.35)} C ${X(0.5)} ${Y(0.345)}, ${X(0.62)} ${Y(0.25)}, ${X(0.87)} ${Y(0.22)}`
        : `M${X(0.58)} ${Y(0.38)} C ${X(0.66)} ${Y(0.37)}, ${X(0.74)} ${Y(0.2)}, ${X(0.88)} ${Y(0.16)}`, 'none', { stroke: P.teal, 'stroke-width': 5 * u, 'stroke-linecap': 'round' });
      floorBand(GY + 0.01, '#cdd5d8', '#bcc6ca');
      const by0 = TALL ? GY - 0.09 : 0.64;   // the bench's top
      rect(back_, X(0.04), Y(by0), X(TALL ? 0.5 : 0.4), 14 * u, '#d7dde0', 3 * u);
      rect(back_, X(0.06), Y(by0) + 14 * u, X(TALL ? 0.46 : 0.36), Y(GY + 0.01 - by0) - 14 * u, '#bfc8cc', 3 * u);
      (TALL ? [[0.12, '#7fd1c6'], [0.27, '#f2c14e'], [0.42, '#d98bb0']] : [[0.1, '#7fd1c6'], [0.18, '#f2c14e'], [0.26, '#d98bb0']]).forEach(([x, c]) => {
        path(back_, `M${X(x) - 10 * u} ${Y(by0) - 60 * u} h${20 * u} v${22 * u} l${18 * u} ${38 * u} h${-56 * u} l${18 * u} ${-38 * u} z`, '#ffffff', { stroke: '#9fb0b6', 'stroke-width': 3 * u, opacity: 0.95 });
        path(back_, `M${X(x) - 22 * u} ${Y(by0) - 18 * u} h${44 * u} l${8 * u} ${16 * u} h${-60 * u} z`, c);
      });
    },
    city() {
      rect(back_, 0, 0, W, H, grad('ct', [[0, P.sky], [1, P.sky2]]));
      clouds(4, 0.08, 0.3);
      skyline(Y(GY - 0.02), 0.18, 0.42, P.bldg, 0.75);
      skyline(Y(GY + 0.005), 0.1, 0.26, P.bldg2, 1, 0.12);
      floorBand(GY, P.ground, '#bdb5a3');
    },
    street() {
      SETS.city();
      rect(back_, 0, Y(GY + 0.035), W, H - Y(GY + 0.035), P.road);
      const my = TALL ? Y((GY + 0.035 + 1) / 2) : Y(0.955);   // the lane marks, in the middle of the road
      for (let x = 0; x < W; x += 120 * u) rect(back_, x + 20 * u, my, 60 * u, 7 * u, '#e9e6df', 3 * u);
      for (let x = 60 * u; x < W; x += 340 * u) { rect(back_, x, Y(GY) - 150 * u, 6 * u, 150 * u, '#6b7280'); circ(back_, x + 3 * u, Y(GY) - 150 * u, 30 * u, '#7fae72'); circ(back_, x + 24 * u, Y(GY) - 130 * u, 24 * u, '#6c9f63'); }
    },
    field() {
      rect(back_, 0, 0, W, H, grad('fd', [[0, '#bfdcec'], [1, '#eaf2ee']]));
      clouds(3, 0.06, 0.26);
      circ(back_, X(0.82), Y(0.18), 52 * u, '#ffe7a3');
      path(back_, `M0 ${Y(0.62)} Q ${X(0.25)} ${Y(0.52)} ${X(0.5)} ${Y(0.6)} T ${W} ${Y(0.58)} V ${H} H 0 Z`, '#a8c98f');
      path(back_, `M0 ${Y(0.7)} Q ${X(0.35)} ${Y(0.64)} ${X(0.7)} ${Y(0.7)} T ${W} ${Y(0.69)} V ${H} H 0 Z`, '#8fbb78');
      rect(back_, 0, Y(GY), W, H - Y(GY), '#7fae6a');
    },
    sea() {
      rect(back_, 0, 0, W, H, grad('se', [[0, '#bcdcea'], [1, '#e6f0ef']]));
      clouds(3, 0.06, 0.24);
      rect(back_, 0, Y(0.55), W, H - Y(0.55), grad('se2', [[0, '#5fa5c6'], [1, '#2f6f97']]));
      const lay = g(back_);
      for (let i = 0; i < 26; i++) rect(lay, rnd() * W * 1.2, Y(0.58 + rnd() * 0.3), (40 + rnd() * 80) * u, 5 * u, '#ffffff', 3 * u, { opacity: 0.35 });
      drift.push((tt) => lay.setAttribute('transform', `translate(${(-tt * 14 * u).toFixed(2)} 0)`));
      rect(back_, 0, Y(GY), W, H - Y(GY), '#e3d6b5');
    },
    night() {
      rect(back_, 0, 0, W, H, grad('nt', [[0, P.night], [1, P.night2]]));
      stars(90, 0.6);
      circ(back_, X(0.84), Y(0.16), 40 * u, '#f3ecd2');
      skyline(Y(GY + 0.005), 0.16, 0.4, ['#20264a', '#252b54', '#1b2042'], 1, 0.28);
      floorBand(GY, '#1a1e3a', '#262b52');
    },
    sunset() {
      rect(back_, 0, 0, W, H, grad('sn', [[0, '#4a3f7a'], [0.55, '#c98a9a'], [1, '#f3c89a']]));
      circ(back_, X(0.5), Y(0.62), 80 * u, '#ffe0a8', { opacity: 0.95 });
      path(back_, `M0 ${Y(0.7)} Q ${X(0.3)} ${Y(0.6)} ${X(0.55)} ${Y(0.7)} T ${W} ${Y(0.66)} V ${H} H 0 Z`, '#6c5a8e');
      rect(back_, 0, Y(GY), W, H - Y(GY), '#4f4270');
    },
    space() {
      rect(back_, 0, 0, W, H, grad('sp', [[0, P.space], [1, P.space2]]));
      stars(170);
      const pl = S.planet;
      if (pl === 'earth' || pl === 'globe') {
        const r = H * 0.95, cx = W * 0.42, cy = H + r * 0.62;
        circ(back_, cx, cy, r + 22 * u, '#6fb7ff', { opacity: 0.18 });
        circ(back_, cx, cy, r, '#3f7fc8');
        const land = g(back_);
        [[-0.42, -0.86, 0.22, 0.09], [-0.05, -0.93, 0.18, 0.06], [0.28, -0.84, 0.2, 0.1], [0.55, -0.7, 0.12, 0.07], [-0.7, -0.66, 0.12, 0.08]]
          .forEach(([dx, dy, rx, ry]) => sv('ellipse', { cx: cx + dx * r, cy: cy + dy * r, rx: rx * r, ry: ry * r, fill: '#7dbf6a' }, land));
        [[-0.25, -0.9, 0.14], [0.12, -0.88, 0.1], [0.42, -0.78, 0.09]].forEach(([dx, dy, rx]) => sv('ellipse', { cx: cx + dx * r, cy: cy + dy * r, rx: rx * r, ry: 0.022 * r, fill: '#ffffff', opacity: 0.85 }, land));
      } else if (pl === 'moon' || pl === 'mars' || pl === 'planet') {
        const c = pl === 'moon' ? '#d9d6cc' : pl === 'mars' ? '#c96a4a' : '#7a8fd6', r = 90 * u;
        circ(back_, X(0.78), Y(0.3), r + 16 * u, c, { opacity: 0.15 }); circ(back_, X(0.78), Y(0.3), r, c);
        circ(back_, X(0.78) - r * 0.3, Y(0.3) - r * 0.2, r * 0.18, '#000', { opacity: 0.12 }); circ(back_, X(0.78) + r * 0.35, Y(0.3) + r * 0.25, r * 0.12, '#000', { opacity: 0.12 });
      } else if (pl === 'sun') {
        circ(back_, X(0.75), Y(0.32), 140 * u, '#ffd27a', { opacity: 0.18 }); circ(back_, X(0.75), Y(0.32), 90 * u, '#ffd27a');
      }
    },
    control() {
      rect(back_, 0, 0, W, H, '#1b1838');
      const wx = X(0.04), wy = Y(TALL ? 0.11 : 0.06), ww = X(0.92), wh = Y(TALL ? 0.5 : 0.62);
      const defs = sv('defs', {}, back_), cp = sv('clipPath', { id: 'cw' }, defs);
      rect(cp, wx, wy, ww, wh, 0, 26 * u);
      const view = g(back_, { 'clip-path': 'url(#cw)' });
      rect(view, wx, wy, ww, wh, grad('cv', [[0, P.space], [1, P.space2]]));
      const lay = g(view);
      for (let i = 0; i < 120; i++) circ(lay, wx + rnd() * ww * 1.1, wy + rnd() * wh, (0.5 + rnd() * rnd() * 2) * u, '#fff', { opacity: (0.3 + rnd() * 0.7).toFixed(2) });
      drift.push((tt) => lay.setAttribute('transform', `translate(${(-tt * 5 * u).toFixed(2)} 0)`));
      rect(back_, wx, wy, ww, wh, 'none', 26 * u, { stroke: '#4b4680', 'stroke-width': 10 * u });
      const dk = TALL ? 0.66 : 0.72;   // the desk under the window
      rect(back_, 0, Y(dk), W, H - Y(dk), '#2a2650');
      rect(back_, X(0.1), Y(TALL ? 0.68 : 0.74), X(0.8), TALL ? 90 * u : Y(0.05), '#3a3570', 10 * u);
    },
  };
  (SETS[set] || SETS.plain)();

  // ---------------------------------------------------------------- people
  const people = (Array.isArray(S.people) ? S.people : []).flatMap((p) => {
    if (!p || typeof p !== 'object') return [];
    const n = Math.max(1, Math.min(8, Math.round(num(p.n, 1))));
    if (n === 1) return [p];
    const x0 = num(p.x0, 0.15), x1 = num(p.x1, 0.85);
    return Array.from({ length: n }, (_, i) => ({ ...p, n: 1, x: x0 + (x1 - x0) * (n > 1 ? i / (n - 1) : 0.5), k: (p.k || 0) + i * 3 + 1, say: i === 0 ? p.say : null }));
  });
  const PEOPLE = people.map((p, i) => {
    const k = num(p.k, i + idx * 2);
    const role = p.role || '';
    const kid = role === 'kid', elder = role === 'elder';
    const h = Y(num(p.size, kid ? 0.3 : elder ? 0.42 : 0.46));
    const col = {
      shirt: p.color || (role === 'scientist' ? '#ffffff' : role === 'worker' ? '#f08a3c' : role === 'office' ? '#f4f4f2' : P.shirt[k % P.shirt.length]),
      pants: P.pants[(k * 3 + 1) % P.pants.length], skin: P.skin[(k * 7 + 2) % P.skin.length],
      hair: elder ? '#c9c9c9' : P.hair[(k * 5 + 1) % P.hair.length],
    };
    const hair = p.hair != null ? p.hair : ['short', 'bun', 'long', 'short', 'pony', 'short', 'bald'][(k * 11 + 3) % 7];
    const x0 = X(num(p.x, 0.5)), to = p.to != null ? X(+p.to) : null;
    const dir = p.flip ? -1 : to != null && to < x0 ? -1 : 1;
    const pose = String(p.pose || (to != null ? 'walk' : 'stand'));
    return { p, k, role, kid, h, col, hair, x0, to, dir, pose, at: num(p.at, 0.05 + i * 0.12), y: Y(num(p.y, GY)) };
  });
  const figs = sv('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, cam, { position: 'absolute', left: 0, top: 0, overflow: 'visible' });
  // furniture a pose needs, drawn under the figures
  const under = g(figs);
  const limb = (pp, x1, y1, x2, y2, x3, y3, w, c) => sv('path', { d: `M${x1} ${y1} L${x2} ${y2} L${x3} ${y3}`, fill: 'none', stroke: c, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, pp);
  const rad = (d) => (d * Math.PI) / 180;
  const POSES = {
    stand: { arms: [[-9, 4], [9, -4]] }, point: { arms: [[-9, 4], [92, -6]] }, cheer: { arms: [[-150, 10], [150, -10]] },
    think: { arms: [[-9, 4], [14, -196]] }, phone: { arms: [[-9, 4], [18, -150]] }, wave: { arms: [[-9, 4], [150, 0]] },
    shrug: { arms: [[-42, -70], [42, 70]] }, walk: { arms: [[0, 0], [0, 0]] }, run: { arms: [[0, 0], [0, 0]] },
    sit: { arms: [[-9, 30], [30, 40]] }, sad: { arms: [[-4, 2], [4, -2]] }, carry: { arms: [[-60, -70], [60, 70]] },
  };
  const drawPerson = (F, tt) => {
    const { h, col, dir, kid } = F;
    const q = prog(tt, F.at, 0.45);
    const walking = F.pose === 'walk' || F.pose === 'run';
    let x = F.x0;
    if (F.to != null) { const a = F.at, b = Math.max(a + 0.5, num(F.p.until, dur)); x = F.x0 + (F.to - F.x0) * clamp((tt - a) / (b - a)); }
    else if (walking && F.p.to == null && F.p.stay !== true) x = F.x0 + F.dir * X(0.08) * clamp(tt / dur);
    const moving = walking && (F.to == null || tt < num(F.p.until, dur));
    const ph = tt * (F.pose === 'run' ? 11 : 7.2) + F.k;
    const sw = moving ? Math.sin(ph) : 0;
    const sit = F.pose === 'sit';
    const bob = moving ? Math.abs(Math.cos(ph)) * h * 0.012 : Math.sin(tt * 2.2 + F.k) * h * 0.004;
    const legL = h * 0.24, armL = h * 0.165;
    const hipY = F.y - (sit ? legL * 1.05 : legL * 2) - bob;
    const sh = [hipY - h * 0.3, h * 0.08];
    const G = sv('g', { opacity: ease(q).toFixed(3) }, figs);
    const slide = (1 - ease(q)) * h * 0.08 * -dir;
    G.setAttribute('transform', `translate(${slide.toFixed(2)} 0)`);
    if (sit) { // a stool under them
      rect(G, x - h * 0.13, hipY + h * 0.02, h * 0.26, h * 0.035, '#8b7b66', h * 0.01);
      rect(G, x - h * 0.1, hipY + h * 0.05, h * 0.03, F.y - hipY - h * 0.05, '#8b7b66'); rect(G, x + h * 0.08, hipY + h * 0.05, h * 0.03, F.y - hipY - h * 0.05, '#8b7b66');
    }
    // legs: back one first
    const legW = h * (kid ? 0.095 : 0.085);
    const leg = (side, s) => {
      const hx = x + side * h * 0.035;
      let a1, a2;
      if (sit) { a1 = 90 * dir; a2 = 0; }
      else if (moving) { a1 = s * (F.pose === 'run' ? 30 : 19) * dir; a2 = a1 - Math.max(0, -s) * 22 * dir; }
      else { a1 = side * 3; a2 = side * 3; }
      const kx = hx + legL * Math.sin(rad(a1)), ky = hipY + legL * Math.cos(rad(a1));
      const fx = kx + legL * Math.sin(rad(a2)), fy = ky + legL * Math.cos(rad(a2));
      limb(G, hx, hipY, kx, ky, fx, fy, legW, col.pants);
      sv('ellipse', { cx: fx + dir * h * 0.035, cy: fy + h * 0.004, rx: h * 0.06, ry: h * 0.025, fill: '#2a2c38' }, G);
    };
    leg(-dir, -sw);
    // arms (back one under the body)
    const pz = POSES[F.pose] || POSES.stand;
    const arm = (side, front) => {
      let [a, b] = pz.arms[front ? 1 : 0];
      if (moving) { a = (front ? 1 : -1) * sw * 24; b = 12; }
      if (F.pose === 'wave' && front) a = 140 + Math.sin(tt * 9 + F.k) * 18;
      if (F.pose === 'cheer') { a += Math.sin(tt * 7 + F.k) * 8 * (front ? 1 : -1); }
      const sx = x + side * h * 0.085, sy = sh[0] + h * 0.03;
      const A = a * dir, B = (a + b) * dir;
      const ex = sx + armL * Math.sin(rad(A)), ey = sy + armL * Math.cos(rad(A));
      const hx2 = ex + armL * Math.sin(rad(B)), hy2 = ey + armL * Math.cos(rad(B));
      limb(G, sx, sy, ex, ey, hx2, hy2, h * 0.062, col.shirt === '#ffffff' || col.shirt === '#f4f4f2' ? '#e3e3df' : col.shirt);
      circ(G, hx2, hy2, h * 0.031, col.skin);
      if (F.pose === 'phone' && front) rect(G, hx2 - h * 0.022, hy2 - h * 0.07, h * 0.044, h * 0.075, '#2a2c38', h * 0.008);
      return [hx2, hy2];
    };
    arm(-dir, false);
    // body
    const tw = h * 0.2, top = sh[0], bot = hipY + h * 0.035;
    const coat = F.role === 'scientist';
    rect(G, x - tw / 2, top, tw, (coat ? hipY + h * 0.17 : bot) - top, col.shirt, h * 0.07, coat ? { stroke: '#d8dde0', 'stroke-width': h * 0.006 } : {});
    if (F.role === 'office') path(G, `M${x} ${top + h * 0.02} l${h * 0.016} ${h * 0.03} l${-h * 0.016} ${h * 0.12} l${-h * 0.016} ${-h * 0.12} z`, P.red);
    if (F.role === 'worker') rect(G, x - tw / 2, top + h * 0.12, tw, h * 0.03, '#f6e27a');
    leg(dir, sw);
    // head
    const hr = h * (kid ? 0.088 : 0.072), hy = top - hr * 1.12 - h * 0.012;
    rect(G, x - h * 0.018, top - h * 0.03, h * 0.036, h * 0.04, col.skin);
    const tilt = F.pose === 'sad' ? 10 * dir : F.pose === 'think' ? -6 * dir : 0;
    const head = sv('g', { transform: `rotate(${tilt} ${x} ${hy + hr})` }, G);
    if (F.hair === 'long') rect(head, dir > 0 ? x - hr * 1.08 : x - hr * 0.35, hy - hr * 0.3, hr * 1.43, hr * 1.9, col.hair, hr * 0.55);
    circ(head, x, hy, hr, col.skin);
    if (F.hair !== 'bald') path(head, `M${x - hr * 1.04} ${hy + hr * 0.05} A ${hr * 1.04} ${hr * 1.04} 0 0 1 ${x + hr * 1.04} ${hy + hr * 0.05} Q ${x + dir * hr * 0.2} ${hy - hr * 0.45} ${x - hr * 1.04} ${hy + hr * 0.05} Z`, col.hair);
    if (F.hair === 'bun') circ(head, x - dir * hr * 0.75, hy - hr * 0.75, hr * 0.42, col.hair);
    if (F.hair === 'pony') sv('ellipse', { cx: x - dir * hr * 1.1, cy: hy + hr * 0.3, rx: hr * 0.3, ry: hr * 0.7, fill: col.hair }, head);
    if (F.role === 'worker') path(head, `M${x - hr * 1.15} ${hy - hr * 0.1} A ${hr * 1.15} ${hr * 1.2} 0 0 1 ${x + hr * 1.15} ${hy - hr * 0.1} Z`, '#f2c14e');
    circ(head, x + dir * hr * 0.42, hy + hr * 0.05, hr * 0.09, '#2a2c38', { opacity: 0.75 });
    arm(dir, true);
    F.head = [x, hy - hr * 1.1];
    return G;
  };

  // ---------------------------------------------------------------- props (icons), tags, bubbles, screen, title
  const front = el('div', 'abs', { inset: 0 }, null, cam);
  const PROPS = (Array.isArray(S.props) ? S.props : []).flatMap((p, i) => {
    if (!p || !p.src) return [];
    const n = Math.max(1, Math.min(12, Math.round(num(p.n, 1))));
    const sz = Y(num(p.size, 0.14)), gap = num(p.gap, 1.15) * sz;
    return Array.from({ length: n }, (_, j) => {
      const im = C.img(p.src, 'scene-prop', front);
      Object.assign(im.style, { position: 'absolute', width: `${sz}px`, height: `${sz}px`, objectFit: 'contain', left: 0, top: 0,
        filter: 'drop-shadow(0 6px 10px rgba(0,0,0,.18))' });
      return { p, im, sz, x: X(num(p.x, 0.5)) + (j - (n - 1) / 2) * gap, y: Y(num(p.y, 0.5)), at: num(p.at, 0.15 + i * 0.12) + j * 0.06,
        to: Array.isArray(p.to) ? [X(+p.to[0]), Y(+p.to[1])] : null, rot: num(p.rot, 0), spin: num(p.spin, 0), k: i * 3 + j };
    });
  });
  const TAGS = (Array.isArray(S.tags) ? S.tags : []).map((t, i) => {
    if (!t) return null;
    // a price with no old value has nothing to strike through: show it as a plain tag
    const kind = t.kind === 'price' && t.old == null ? 'tag' : (t.kind || (t.old != null ? 'price' : 'tag'));
    const n = el('div', `scene-tag st-${kind}`, { position: 'absolute', left: 0, top: 0, whiteSpace: 'nowrap', fontFamily: 'var(--ft)' }, null, front);
    const big = kind === 'big' || kind === 'strike';
    const size = num(t.size, big ? 0.085 : kind === 'label' ? 0.04 : 0.05) * TU;
    n.style.fontSize = `${size}px`;
    let strike = null;
    if (kind === 'price') {
      n.innerHTML = `${t.label ? `<div class="tl">${markup(t.label)}</div>` : ''}<div class="old"><span>${markup(String(t.old))}</span><i></i></div><div class="new">${markup(String(t.text ?? ''))}</div>`;
      strike = n.querySelector('.old i');
    } else if (kind === 'sign') {
      const rows = Array.isArray(t.rows) ? t.rows : [[t.text || '', t.sub || '']];
      n.innerHTML = rows.map((r) => `<div class="row"><b>${markup(String(r[0] ?? ''))}</b><span>${markup(String(r[1] ?? ''))}</span></div>`).join('');
    } else if (kind === 'badge') {
      n.innerHTML = `${t.sub ? `<small>${markup(t.sub)}</small>` : ''}<b>${markup(String(t.text ?? ''))}</b>`;
    } else {
      n.innerHTML = `<b>${markup(String(t.text ?? ''))}</b>${t.sub ? `<small>${markup(t.sub)}</small>` : ''}${kind === 'strike' ? '<i></i>' : ''}`;
      if (kind === 'strike') strike = n.querySelector('i');
    }
    const color = t.color || (kind === 'price' ? P.red : kind === 'sticker' ? P.yellow : kind === 'label' ? P.ink : P.green);
    n.style.setProperty('--c', color);
    return { t, n, kind, strike, x: X(num(t.x, 0.5)), y: Y(num(t.y, 0.3)), at: num(t.at, 0.35 + i * 0.2), rot: num(t.rot, kind === 'sticker' ? -6 : kind === 'tag' || kind === 'price' ? (i % 2 ? 4 : -4) : 0) };
  }).filter(Boolean);
  const BUBBLES = PEOPLE.filter((F) => F.p.say).map((F, i) => {
    const n = el('div', `scene-bubble${F.p.think ? ' think' : ''}`, { position: 'absolute', left: 0, top: 0, fontFamily: 'var(--ft)', fontSize: `${TY(num(F.p.saySize, 0.042))}px` }, null, front);
    n.innerHTML = `${markup(F.p.say)}<i></i>`;
    return { F, n, at: num(F.p.sayAt, F.at + 0.45 + i * 0.15) };
  });
  let SCR = null;
  if (S.screen && typeof S.screen === 'object') {
    const s = S.screen;
    const [dy, dw, dh] = TALL ? [0.36, 0.84, 0.3] : [0.42, 0.5, 0.5];   // in a tall frame a wide board, not a tall strip
    const n = el('div', 'scene-screen', { position: 'absolute', fontFamily: 'var(--ft)', left: `${X(num(s.x, 0.5) - num(s.w, dw) / 2)}px`, top: `${Y(num(s.y, dy) - num(s.h, dh) / 2)}px`,
      width: `${X(num(s.w, dw))}px`, height: `${Y(num(s.h, dh))}px`, fontSize: `${TY(0.034)}px` }, null, front);
    n.innerHTML = `<div class="hd"><b>${markup(s.title || '')}</b><span>${markup(s.note || '')}</span></div><div class="val"></div>${s.label ? `<div class="lab">${markup(s.label)}</div>` : ''}`;
    const val = n.querySelector('.val');
    const cv = sv('svg', { width: '100%', height: '100%', viewBox: '0 0 100 100', preserveAspectRatio: 'none' }, n, { position: 'absolute', left: '6%', width: '88%', bottom: '10%', height: '42%', overflow: 'visible' });
    const curve = s.curve === false ? null : sv('path', { d: '', fill: 'none', stroke: s.down ? P.red : P.screenTitle, 'stroke-width': 1.6, 'vector-effect': 'non-scaling-stroke',
      'stroke-linecap': 'round' }, cv, { strokeWidth: `${Math.max(2, 4 * u)}px` });
    const v = String(s.value ?? ''), m = /-?\d[\d,]*(\.\d+)?/.exec(v);
    const dec = m && m[1] ? m[1].length - 1 : 0, to = m ? +m[0].replace(/,/g, '') : null;
    const fromV = s.from != null && !isNaN(+s.from) ? +s.from : to != null ? 0 : null;
    SCR = { s, n, val, curve, v, m, dec, to, fromV, at: num(s.at, 0.1) };
  }
  let TITLE = null;
  if (S.title) {
    TITLE = el('div', `scene-title${dark ? ' on-dark' : ''}`, { position: 'absolute', left: `${X(0.08)}px`, right: `${X(0.08)}px`, top: `${Y(num(S.title_y, 0.12))}px`,
      textAlign: 'center', fontFamily: 'var(--ft)', fontSize: `${TY(num(S.size, 0.1))}px` }, markup(S.title));
  }
  let KICK = null;
  if (S.kicker) KICK = el('div', 'scene-kicker', { position: 'absolute', left: `${X(0.012)}px`, top: `${Y(S.hud ? 0.175 : 0.03)}px`, fontFamily: 'var(--ft)', fontSize: `${TY(0.045)}px` }, esc(S.kicker), box);

  // ---------------------------------------------------------------- styles of the pieces
  if (!document.getElementById('scene-css')) {
    const st = document.createElement('style'); st.id = 'scene-css';
    st.textContent = `
      .scene-tag { line-height: 1.15; font-weight: 900; transform-origin: 50% 50%; }
      .scene-tag .sm, .scene-title .sm, .scene-bubble .sm, .scene-screen .sm { color: var(--sm, ${P.red}); }
      .st-tag, .st-price { background: #fbf8f1; color: var(--c); border: .07em solid #3a3a44; border-radius: .22em; padding: .3em .75em .34em 1.05em; text-align: center;
        box-shadow: 0 .12em .3em rgba(0,0,0,.12); }
      .st-tag::before, .st-price::before { content: ''; position: absolute; left: .32em; top: 50%; width: .22em; height: .22em; margin-top: -.11em; border-radius: 50%; background: #cfc8bb; }
      .st-tag small, .st-price .tl { display: block; font-size: .5em; color: #6b6b74; font-weight: 700; margin-top: .2em; }
      .st-price .tl { margin: 0 0 .15em; }
      .st-price .old { position: relative; display: inline-block; font-size: .62em; color: #8b8b93; font-weight: 700; }
      .st-price .old i, .st-strike i { position: absolute; left: -6%; top: 52%; height: .12em; width: 0; background: ${P.red}; border-radius: .06em; }
      .st-price .new { font-size: 1.12em; color: var(--c); }
      .st-sticker { background: var(--c); color: #3a2e12; border-radius: .26em; padding: .22em .6em; box-shadow: .08em .1em 0 rgba(0,0,0,.18); }
      .st-sticker small { font-size: .55em; margin-left: .25em; }
      .st-label { background: var(--c); color: #fff; border-radius: .2em; padding: .2em .55em; }
      .st-label small { font-size: .7em; margin-left: .3em; opacity: .8; }
      .st-sign { background: #23263a; color: #fff; border-radius: .25em; padding: .5em .9em; box-shadow: 0 .2em .5em rgba(0,0,0,.25); }
      .st-sign .row { display: flex; justify-content: space-between; gap: 2.2em; padding: .12em 0; }
      .st-sign .row span { color: ${P.yellow}; }
      .st-badge { width: 3.4em; height: 3.4em; border-radius: 50%; background: #23263a; color: #8ee6c8; display: flex; flex-direction: column; align-items: center; justify-content: center;
        border: .12em solid #3e4566; box-shadow: 0 .2em .5em rgba(0,0,0,.25); }
      .st-badge small { font-size: .42em; color: #c8cbd8; font-weight: 700; }
      .st-badge b { font-size: .95em; }
      .st-big, .st-strike { color: var(--c); -webkit-text-stroke: .09em #fff; paint-order: stroke fill; text-shadow: 0 .06em .18em rgba(0,0,0,.25); }
      .st-big small { display: block; font-size: .5em; text-align: center; }
      .st-strike { color: #fff; -webkit-text-stroke: .09em #22213a; }
      .st-strike i { height: .1em; top: 50%; }
      .scene-bubble { background: #fff; color: #23232c; border: .08em solid #2a2c38; border-radius: 1em; padding: .25em .75em; font-weight: 900; white-space: nowrap; }
      .scene-bubble i { position: absolute; left: 50%; bottom: -.42em; width: .6em; height: .6em; background: #fff; border-right: .08em solid #2a2c38; border-bottom: .08em solid #2a2c38;
        transform: translateX(-50%) rotate(45deg); }
      .scene-bubble.think i { transform: translateX(-50%); width: .38em; height: .38em; border-radius: 50%; border: .08em solid #2a2c38; bottom: -.62em; }
      .scene-screen { background: ${P.screen}; border: .18em solid ${P.screenLine}; border-radius: .5em; box-shadow: 0 0 1.2em rgba(95,211,196,.18), 0 .4em 1.4em rgba(0,0,0,.35); color: #fff; overflow: hidden; }
      .scene-screen .hd { position: absolute; left: 6%; right: 6%; top: 7%; display: flex; justify-content: space-between; align-items: baseline; }
      .scene-screen .hd b { color: ${P.screenTitle}; font-size: 1em; }
      .scene-screen .hd span { color: #9aa0bf; font-size: .62em; font-weight: 700; }
      .scene-screen .val { position: absolute; left: 6%; top: 21%; font-size: 1.9em; font-weight: 900; color: ${P.screenValue}; font-variant-numeric: tabular-nums; }
      .scene-screen .lab { position: absolute; right: 6%; top: 25%; font-size: .66em; font-weight: 900; color: ${P.red}; }
      .scene-title { font-weight: 900; line-height: 1.22; color: ${P.ink}; -webkit-text-stroke: .1em #fff; paint-order: stroke fill; text-shadow: 0 .05em .2em rgba(0,0,0,.18); }
      .scene-title.on-dark { color: #fff; -webkit-text-stroke: .08em rgba(10,10,30,.85); }
      .scene-title .sm { color: ${P.teal}; }
      .scene-kicker { background: #2a2c38; color: #fff; font-weight: 900; padding: .16em .5em; border-radius: .18em; z-index: 6; box-shadow: 0 .1em .3em rgba(0,0,0,.2); }
    `;
    document.head.append(st);
  }
  for (const n of [...TAGS.map((t) => t.n), ...BUBBLES.map((b) => b.n), TITLE, KICK]) if (n) n.style.zIndex = 5;

  // ---------------------------------------------------------------- the moment tt
  const placeC = (n, cx, cy) => { n.style.left = `${cx - n.offsetWidth / 2}px`; n.style.top = `${cy - n.offsetHeight / 2}px`; };
  // a tall frame keeps a tag whole: its centre moved in so that it sits inside the frame (a wide one places it as given)
  const keepIn = (c, half, size) => { const m = 0.03 * W; return half * 2 + 2 * m >= size ? size / 2 : Math.min(Math.max(c, half + m), size - half - m); };
  const placeT = TALL ? (n, cx, cy) => placeC(n, keepIn(cx, n.offsetWidth / 2, W), keepIn(cy, n.offsetHeight / 2, H)) : placeC;
  return (tt) => {
    const k = kenEase(tt / dur), side = idx % 2 ? -1 : 1;
    cam.style.transform = `translate(${(side * k * 0.012 * W).toFixed(2)}px, 0) scale(${(1 + 0.045 * k).toFixed(4)})`;
    for (const f of drift) f(tt);
    // people are drawn again each moment (they walk and breathe)
    while (figs.lastChild && figs.lastChild !== under) figs.lastChild.remove();
    PEOPLE.slice().sort((a, b) => a.y - b.y).forEach((F) => drawPerson(F, tt));
    for (const pr of PROPS) {
      const q = prog(tt, pr.at, 0.45);
      let x = pr.x, y = pr.y;
      if (pr.to) { const m = smoothstep(clamp((tt - pr.at) / Math.max(0.5, num(pr.p.until, dur) - pr.at))); x += (pr.to[0] - pr.x) * m; y += (pr.to[1] - pr.y) * m; }
      const fl = pr.p.float === false ? 0 : Math.sin(tt * 2 + pr.k) * pr.sz * 0.03;
      pr.im.style.opacity = clamp(q * 3).toFixed(3);
      pr.im.style.transform = `translate(${(x - pr.sz / 2).toFixed(1)}px, ${(y - pr.sz / 2 + fl).toFixed(1)}px) scale(${(0.6 + 0.4 * back(q)).toFixed(4)}) rotate(${(pr.rot + pr.spin * tt).toFixed(2)}deg)${pr.p.flip ? ' scaleX(-1)' : ''}`;
    }
    for (const T of TAGS) {
      const q = prog(tt, T.at, 0.4);
      placeT(T.n, T.x, T.y);
      T.n.style.opacity = clamp(q * 3).toFixed(3);
      T.n.style.transform = `translateY(${((1 - ease(q)) * -0.04 * H).toFixed(1)}px) rotate(${T.rot}deg) scale(${(0.8 + 0.2 * back(q)).toFixed(4)})`;
      if (T.strike) T.strike.style.width = `${(112 * ease(prog(tt, T.at + (T.kind === 'strike' ? 0.5 : 0.45), 0.35))).toFixed(1)}%`;
    }
    for (const B of BUBBLES) {
      const q = prog(tt, B.at, 0.3), hd = B.F.head || [B.F.x0, B.F.y - B.F.h];
      B.n.style.left = TALL ? `${keepIn(hd[0] + B.F.dir * B.F.h * 0.1, B.n.offsetWidth / 2, W) - B.n.offsetWidth / 2}px`
        : `${hd[0] - B.n.offsetWidth / 2 + B.F.dir * B.F.h * 0.1}px`;
      B.n.style.top = `${hd[1] - B.n.offsetHeight - B.F.h * 0.08}px`;
      B.n.style.opacity = clamp(q * 3).toFixed(3); B.n.style.transform = `scale(${(0.7 + 0.3 * back(q)).toFixed(4)})`;
    }
    if (SCR) {
      const q = prog(tt, SCR.at, 0.4);
      SCR.n.style.opacity = ease(q).toFixed(3); SCR.n.style.transform = `scale(${(0.94 + 0.06 * ease(q)).toFixed(4)})`;
      const c = clamp((tt - SCR.at - 0.25) / Math.max(0.6, dur * 0.72 - SCR.at - 0.25));
      const cc = 1 - Math.pow(1 - c, 2.2);
      if (SCR.to != null) {
        const v = SCR.fromV + (SCR.to - SCR.fromV) * cc;
        const txt = v.toFixed(SCR.dec).replace(/\B(?=(\d{3})+(?!\d))/g, SCR.m[0].includes(',') ? ',' : '');
        SCR.val.innerHTML = esc(SCR.v.slice(0, SCR.m.index)) + esc(txt) + esc(SCR.v.slice(SCR.m.index + SCR.m[0].length));
      } else SCR.val.innerHTML = markup(SCR.v);
      if (SCR.curve) {
        const pts = []; const N = 40, end = Math.max(0.02, cc);
        for (let i = 0; i <= N; i++) { const s = (i / N) * end; const yv = SCR.s.down ? (Math.exp(-3.2 * s) - Math.exp(-3.2)) / (1 - Math.exp(-3.2)) : (Math.exp(3.2 * s) - 1) / (Math.exp(3.2) - 1);
          pts.push(`${(s * 100).toFixed(2)} ${(100 - yv * 100).toFixed(2)}`); }
        SCR.curve.setAttribute('d', `M${pts.join(' L')}`);
      }
    }
    if (TITLE) { const q = prog(tt, num(S.title_at, 0.05), 0.5); TITLE.style.opacity = ease(q).toFixed(3); TITLE.style.transform = `translateY(${((1 - ease(q)) * 0.03 * H).toFixed(1)}px)`; }
    if (KICK) { const q = prog(tt, 0, 0.3); KICK.style.opacity = ease(q).toFixed(3); KICK.style.transform = `translateX(${((1 - ease(q)) * -0.03 * W).toFixed(1)}px)`; }
  };
  function smoothstep(x) { return x * x * (3 - 2 * x); }
};
