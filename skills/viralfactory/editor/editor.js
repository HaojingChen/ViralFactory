/* ViralFactory editor: preview, per-segment editing and export of one project.json.
 * The interface reuses OpenCut's editor (MIT, github.com/OpenCut-app/opencut-classic): its layout,
 * Tailwind class names, theme, Hugeicons and timeline geometry (track heights, ruler, playhead,
 * element look). The data model is ours: a magnetic main track of shots with versions and redo
 * marks, text tracks and audio tracks; every element has startTime, duration, trimStart and trimEnd
 * in seconds. Plain JavaScript, no build step at run time (editor.css is prebuilt from tailwind.css). */
(() => {
  'use strict';

  // ------------------------------------------------------------------ state & helpers
  const S = {
    doc: null, base: 0, sel: null,              // sel: {kind:'main'|'text'|'audio', track, id}
    time: 0, playing: false, clock0: 0, perf0: 0,
    pps: 40, zoom: 1, history: [], future: [], lastKey: '', lastAt: 0,
    saveTimer: 0, saving: false, dirty: false, conflict: false, uploads: {},
    tab: 'media', ptab: {}, closed: new Set(JSON.parse(localStorage.getItem('vf-closed') || '[]')),
  };
  const $ = (id) => document.getElementById(id);
  const h = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === 'class') e.className = v;
      else if (k === 'style' && typeof v === 'object') Object.assign(e.style, v);
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else if (k === 'value') e.value = v;
      else if (v === true) e.setAttribute(k, '');
      else if (v !== false && v != null) e.setAttribute(k, v);
    }
    for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
    return e;
  };
  const NS = 'http://www.w3.org/2000/svg';
  function ic(name, cls = '') {
    const def = window.VF_ICONS[name], s = document.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', def.viewBox || '0 0 24 24'); s.setAttribute('width', '24'); s.setAttribute('height', '24');
    s.setAttribute('fill', 'none'); if (cls) s.setAttribute('class', cls);
    s.innerHTML = def.body || def; return s;
  }
  const cx = (...a) => a.filter(Boolean).join(' ');

  // OpenCut ui/button.tsx (cva) — base, variants and sizes, verbatim.
  const BTN = 'inline-flex items-center cursor-pointer justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium focus-visible:outline-hidden focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0';
  const V = {
    default: 'bg-foreground text-background hover:bg-foreground/90',
    outline: 'border border-border bg-background hover:bg-accent',
    secondary: 'bg-secondary text-secondary-foreground border border-secondary-border',
    text: 'bg-transparent rounded-none opacity-100 hover:opacity-75',
    ghost: 'bg-transparent hover:bg-accent',
    danger: 'border bg-background hover:bg-destructive/15 text-destructive',
    primary: 'bg-primary text-primary-foreground hover:bg-primary/90',
  };
  const SZ = { default: 'h-9 px-4 py-2', sm: 'h-7 p-1 px-2.5 text-sm rounded-sm', icon: 'size-7 rounded-sm' };
  const btn = (variant, size, attrs, ...kids) => h('button', { type: 'button', ...attrs, class: cx(BTN, V[variant], SZ[size], attrs.class) }, ...kids);

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const fpsNum = () => { const [a, b] = String(S.doc.settings.fps).split('/').map(Number); return b ? a / b : a; };
  const frame = () => 1 / fpsNum();
  const snap = (t) => Math.round(t * fpsNum()) / fpsNum();
  const r4 = (v) => Math.round(v * 10000) / 10000;
  const tc = (t) => {
    const f = fpsNum(), n = Math.round(Math.max(0, t) * f), fr = n % Math.round(f), sec = Math.floor(n / f);
    const p = (v) => String(v).padStart(2, '0');
    return `${p(Math.floor(sec / 3600))}:${p(Math.floor(sec / 60) % 60)}:${p(sec % 60)}:${p(fr)}`;
  };
  const short = (t) => { const m = Math.floor(t / 60), s = Math.floor(t % 60); return `${m}:${String(s).padStart(2, '0')}`; };
  // A clip rewritten under the same id gets a new fingerprint, so the browser fetches it again.
  const ver = (id) => { const f = (S.doc?.media?.[id] || S.uploads?.[id])?.fingerprint; return f ? `&v=${encodeURIComponent(f)}` : ''; };
  const mediaUrl = (id, q = 'proxy') => `/media/${encodeURIComponent(id)}?q=${q}${ver(id)}`;
  const thumbUrl = (id, k = '') => `/thumb/${encodeURIComponent(id)}?k=${k}${ver(id)}`;
  // Segments still being made (project.py reconcile): label, icon, spinning.
  const ST = { pending: ['排队中', 'clock', false], generating: ['生成中', 'spin', true], failed: ['生成失败', 'alert', false] };
  const making = (e) => !!(e && ST[e.status]);
  const statusPill = (e, iconOnly = false) => h('span', { title: ST[e.status][0], class: cx('inline-flex items-center gap-1 rounded-full py-0.5 text-[0.7rem] leading-4 whitespace-nowrap [&_svg]:size-3', iconOnly ? 'px-1' : 'px-2', e.status === 'failed' ? 'bg-destructive/85 text-white' : 'bg-black/70 text-white') },
    ic(ST[e.status][1], ST[e.status][2] ? 'animate-spin' : ''), iconOnly ? null : ST[e.status][0]);
  const M = (id) => S.doc.media[id] || S.uploads[id];
  const main = () => S.doc.tracks.main;
  const total = () => main().elements.reduce((a, e) => a + e.duration, 0);
  const srcLen = (e) => { const m = M(e.mediaId); return m && m.kind !== 'image' && m.duration ? m.duration : Infinity; };
  const uid = (p) => `${p}-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
  const allMedia = () => ({ ...S.uploads, ...S.doc.media });
  const variantName = (m) => (!m ? '' : m.variant === 'plan' ? '预览图' : m.variant === 'draft' ? '画面草稿' : m.variant === 'source' ? '原片' : m.variant === 'attempt' ? `尝试 ${(m.attempt || '').split('/').pop()}` : m.variant === 'upload' ? '上传' : m.variant === 'render' ? '' : '换角版');
  // wording that depends on the kind of project (project.json "type": recast by default, or explainer)
  const KIND = {
    recast: { hints: '比如："第 5 镜女主的脸不像，重做一下"，"把结尾换成慢动作"，"加一句片头标题"。', redo: '女主的脸不像，伞不见了' },
    explainer: { hints: '比如："第 3 镜换一张图"，"换个男声，语速快一点"，"开头标题再大一点"，"这句改成……"。', redo: '换一张图，标题改成……' },
  };
  const kind = () => KIND[S.doc?.type] || KIND.recast;

  function relayout() {
    let t = 0;
    const at = {};
    for (const e of main().elements) { e.startTime = r4(t); t += e.duration; at[e.origin?.shot || e.id] ||= e; }
    // a text tied to a shot (a subtitle) moves with it
    for (const tr of S.doc.tracks.overlay) for (const e of tr.elements) {
      const seg = e.attach && at[e.attach.shot];
      if (seg) e.startTime = r4(seg.startTime + (e.attach.offset || 0) - (seg.trimStart || 0));
    }
    for (const e of main().elements) e.trimEnd = isFinite(srcLen(e)) ? r4(Math.max(0, srcLen(e) - e.trimStart - e.duration)) : 0;
    for (const tr of S.doc.tracks.audio) for (const e of tr.elements) e.trimEnd = r4(Math.max(0, srcLen(e) - e.trimStart - e.duration));
  }
  const listOf = (sel) => (sel.kind === 'main' ? main().elements
    : (sel.kind === 'text' ? S.doc.tracks.overlay : S.doc.tracks.audio).find((t) => t.id === sel.track)?.elements);
  function find(sel = S.sel) { if (!sel) return null; const l = listOf(sel); return l ? l.find((e) => e.id === sel.id) || null : null; }

  // ------------------------------------------------------------------ history + save
  // soft: a live change from a slider or text box; redraw the timeline but keep the panel (and its focus).
  function commit(fn, key = '', soft = false) {
    const now = performance.now();
    if (!(key && key === S.lastKey && now - S.lastAt < 800)) {
      S.history.push(JSON.stringify(S.doc));
      if (S.history.length > 200) S.history.shift();
      S.future = [];
    }
    S.lastKey = key; S.lastAt = now;
    fn();
    relayout();
    S.time = clamp(S.time, 0, total());
    if (soft) { renderBottom(); renderHeader(); } else renderAll();
    scheduleSave();
  }
  const restore = (json) => { const d = JSON.parse(json); d.revision = S.doc.revision; return d; };
  function undo() { if (!S.history.length) return; S.future.push(JSON.stringify(S.doc)); S.doc = restore(S.history.pop()); S.lastKey = ''; afterRestore(); }
  function redo() { if (!S.future.length) return; S.history.push(JSON.stringify(S.doc)); S.doc = restore(S.future.pop()); S.lastKey = ''; afterRestore(); }
  function afterRestore() { if (!find()) S.sel = null; relayout(); renderAll(); scheduleSave(); }

  function scheduleSave() { S.dirty = true; setSave('未保存'); clearTimeout(S.saveTimer); S.saveTimer = setTimeout(save, 700); }
  async function save() {
    if (S.conflict) return false;
    if (S.saving) { clearTimeout(S.saveTimer); S.saveTimer = setTimeout(save, 300); return false; }
    if (!S.dirty) return true;
    S.saving = true; S.dirty = false; setSave('保存中…');
    try {
      const r = await fetch('/api/project', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project: S.doc, baseRevision: S.base }) });
      const j = await r.json();
      if (r.status === 409) { S.conflict = true; setSave('冲突'); toast(j.error, true); return false; }
      if (!r.ok) throw new Error(j.error || r.statusText);
      S.base = j.revision; S.doc.revision = j.revision;
      // The server merged a background sync into this save (or settled a shot): take its copy.
      if (j.project && !S.dirty) { S.doc = j.project; relayout(); if (!find()) S.sel = null; renderAll(); }
      setSave(S.dirty ? '未保存' : '已保存');
      $('saveState').title = j.problems?.length ? j.problems.join('\n') : '';
      return true;
    } catch (e) { S.dirty = true; setSave('保存失败'); toast('保存失败：' + e.message, true); return false; }
    finally { S.saving = false; }
  }
  const setSave = (t) => { $('saveState').textContent = t; };
  window.addEventListener('beforeunload', (ev) => { if (S.dirty) { ev.preventDefault(); ev.returnValue = ''; } });

  // ------------------------------------------------------------------ preview
  const canvas = $('canvas'), ctx = canvas.getContext('2d');
  const frameBuf = document.createElement('canvas'), fctx = frameBuf.getContext('2d');
  const vids = new Map(), auds = new Map(), imgs = new Map();

  function setupCanvas() {
    const { width: W, height: H } = S.doc.settings, k = Math.min(1, 1280 / W);
    canvas.width = frameBuf.width = Math.round(W * k);
    canvas.height = frameBuf.height = Math.round(H * k);
    fitCanvas();
  }
  // OpenCut preview-viewport: the scene box is fitted inside the stage and placed absolutely.
  function fitCanvas() {
    const st = $('stage'), bw = st.clientWidth, bh = st.clientHeight, { width: W, height: H } = S.doc.settings;
    const k = Math.min(bw / W, bh / H), w = Math.floor(W * k), hh = Math.floor(H * k);
    Object.assign(canvas.style, { width: `${w}px`, height: `${hh}px`, left: `${Math.round((bw - w) / 2)}px`, top: `${Math.round((bh - hh) / 2)}px` });
  }
  function videoFor(e) {
    let v = vids.get(e.id); const url = mediaUrl(e.mediaId);
    if (!v) { v = document.createElement('video'); v.preload = 'auto'; v.playsInline = true; vids.set(e.id, v); }
    if (v.dataset.src !== url) { v.dataset.src = url; v.src = url; v.load(); }
    return v;
  }
  function imageFor(id) { let im = imgs.get(id); if (!im) { im = new Image(); im.src = mediaUrl(id, 'orig'); imgs.set(id, im); } return im; }
  function audioFor(e) {
    let a = auds.get(e.id); const url = mediaUrl(e.mediaId);
    if (!a) { a = new Audio(); a.preload = 'auto'; auds.set(e.id, a); }
    if (a.dataset.src !== url) { a.dataset.src = url; a.src = url; }
    return a;
  }
  function pruneMedia() {
    const ids = new Set(main().elements.map((e) => e.id));
    for (const [k, v] of vids) if (!ids.has(k)) { v.pause(); v.removeAttribute('src'); v.load(); vids.delete(k); }
    const aids = new Set(S.doc.tracks.audio.flatMap((t) => t.elements.map((e) => e.id)));
    for (const [k, a] of auds) if (!aids.has(k)) { a.pause(); a.removeAttribute('src'); auds.delete(k); }
  }
  // Decide in whole frames: startTime is stored rounded, so comparing seconds puts the
  // first frame of a segment into the previous one.
  function activeMain(t) {
    const els = main().elements, f = fpsNum(), tf = Math.floor(t * f + 1e-3);
    for (const e of els) { const a = Math.round(e.startTime * f), n = Math.max(1, Math.round(e.duration * f)); if (tf >= a && tf < a + n) return e; }
    return els.length && t > 0 ? els[els.length - 1] : els[0] || null;
  }
  function syncMedia() {
    const t = S.time, act = activeMain(t), els = main().elements, idx = act ? els.indexOf(act) : -1, tr = main();
    els.forEach((e, i) => {
      const m = M(e.mediaId); if (!m || m.kind !== 'video') return;
      const v = videoFor(e);
      v.muted = !!tr.muted || !m.hasAudio; v.volume = clamp(e.volume ?? 1, 0, 1);
      if (e === act) {
        const want = e.trimStart + (t - e.startTime);
        if (S.playing) {
          if (v.paused) { if (Math.abs(v.currentTime - want) > 0.04) v.currentTime = want; v.play().catch(() => {}); }
          else if (Math.abs(v.currentTime - want) > 0.3) v.currentTime = want;
        } else {
          if (!v.paused) v.pause();
          if (!v.seeking && Math.abs(v.currentTime - want) > frame() / 2) v.currentTime = want;
        }
      } else {
        if (!v.paused) v.pause();
        if (i === idx + 1 && !v.seeking && Math.abs(v.currentTime - e.trimStart) > 0.05) v.currentTime = e.trimStart;
      }
    });
    for (const track of S.doc.tracks.audio) for (const e of track.elements) {
      const a = audioFor(e);
      a.volume = clamp(e.volume ?? 1, 0, 1); a.muted = !!track.muted;
      const inside = t >= e.startTime && t < e.startTime + e.duration, want = e.trimStart + (t - e.startTime);
      if (S.playing && inside) { if (a.paused) { a.currentTime = want; a.play().catch(() => {}); } else if (Math.abs(a.currentTime - want) > 0.2) a.currentTime = want; }
      else if (!a.paused) a.pause();
    }
    return act;
  }
  function draw(act) {
    const W = canvas.width, H = canvas.height, st = S.doc.settings;
    let drew = false;
    if (act && !main().hidden) {
      const m = M(act.mediaId), isImg = m?.kind === 'image';
      const src = isImg ? imageFor(act.mediaId) : vids.get(act.id);
      if (isImg ? src.complete && src.naturalWidth : src && src.readyState >= 2) {
        const sw = src.videoWidth || src.naturalWidth, sh = src.videoHeight || src.naturalHeight, k = Math.min(W / sw, H / sh);
        fctx.fillStyle = st.background || '#000'; fctx.fillRect(0, 0, W, H);
        fctx.drawImage(src, (W - sw * k) / 2, (H - sh * k) / 2, sw * k, sh * k); drew = true;
      }
    } else { fctx.fillStyle = st.background || '#000'; fctx.fillRect(0, 0, W, H); drew = true; }
    ctx.drawImage(frameBuf, 0, 0);
    // while the film is made (explainer.py Live) the timeline is the plan's stills, each replaced as its shot is done
    const lv = S.doc.live, made = lv ? `${lv.stopped ? '制作停下了' : '正在制作'} · 做好 ${lv.done}/${lv.shots} 镜` : '';
    $('stageNote').textContent = !drew ? '加载中…' : making(act) ? `${made || ST[act.status][0]} · 现在放的是${variantName(M(act.mediaId))}` : made;
    for (const tr of S.doc.tracks.overlay) {
      if (tr.hidden) continue;
      for (const e of tr.elements) if (S.time >= e.startTime && S.time < e.startTime + e.duration && e.text?.trim()) drawText(e, H / 1080, W, H);
    }
  }
  function drawText(e, scale, W, H) {
    const s = e.style || {}, size = (s.fontSize || 64) * scale;   // fontSize: pixels of a 1080-high frame, as in export
    ctx.font = `${s.bold === false ? 400 : 700} ${size}px "Noto Sans CJK SC","Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const lines = e.text.split('\n'), lh = size * 1.2, cxp = (s.x ?? 0.5) * W, cy = (s.y ?? 0.85) * H, top = cy - (lines.length * lh) / 2 + lh / 2;
    if (s.box) {
      const w = Math.max(...lines.map((l) => ctx.measureText(l).width)) + size * 0.7;
      ctx.fillStyle = hexA(s.boxColor || '#000000', 0.55);
      ctx.fillRect(cxp - w / 2, cy - (lines.length * lh) / 2 - size * 0.35, w, lines.length * lh + size * 0.7);
    }
    lines.forEach((l, i) => {
      const y = top + i * lh, bw = (s.strokeWidth ?? 4) * scale;
      if (bw > 0) { ctx.strokeStyle = s.stroke || '#000'; ctx.lineWidth = bw * 2; ctx.strokeText(l, cxp, y); }
      ctx.fillStyle = s.color || '#fff'; ctx.fillText(l, cxp, y);
    });
  }
  const hexA = (x, a) => { const n = parseInt(x.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };

  function tick(now) {
    if (S.playing) { S.time = S.clock0 + (now - S.perf0) / 1000; if (S.time >= total()) { S.time = total(); pause(); } }
    draw(syncMedia()); updateClock();
    requestAnimationFrame(tick);
  }
  function setPlayIcon() { const b = $('playBtn'); b.replaceChildren(ic(S.playing ? 'pause' : 'play')); }
  function play() { if (S.time >= total() - 1e-3) S.time = 0; S.playing = true; S.clock0 = S.time; S.perf0 = performance.now(); setPlayIcon(); }
  function pause() { S.playing = false; setPlayIcon(); for (const v of vids.values()) v.pause(); for (const a of auds.values()) a.pause(); }
  function seek(t) { S.time = clamp(snap(t), 0, total()); if (S.playing) { S.clock0 = S.time; S.perf0 = performance.now(); } updateClock(); }
  let lastSeg = null;
  function updateClock() {
    $('tcNow').textContent = hms(S.time); $('tcTotal').textContent = hms(total());
    $('scrubFill').style.width = `${(total() ? S.time / total() : 0) * 100}%`;
    $('playhead').style.left = `${S.time * S.pps}px`;
    stripHead();
    const act = activeMain(S.time);
    if (act !== lastSeg) { lastSeg = act; const i = main().elements.indexOf(act); $('segCounter').textContent = act ? `${shotLabel(i)} · ${i + 1}/${main().elements.length}` : ''; }
    followScript(act);
    if (S.playing && view() === 'tracks') { const sc = $('tlScroll'), x = S.time * S.pps; if (x > sc.scrollLeft + sc.clientWidth - 40 || x < sc.scrollLeft) sc.scrollLeft = x - 80; }
  }

  // ------------------------------------------------------------------ timeline (OpenCut timeline/components)
  const TH = { text: 25, main: 65, audio: 50 };   // TIMELINE_TRACK_HEIGHTS_PX: text 25, video 65, audio 50
  const GAP = 6, RING = 1.5;                       // TIMELINE_TRACK_GAP_PX, ELEMENT_RING_WIDTH_PX
  const THEME = { text: 'bg-[#5DBAA0]', audio: 'bg-[#8F5DBA]' };
  const rows = () => [
    ...S.doc.tracks.overlay.map((t) => ({ kind: 'text', track: t, h: TH.text })),
    { kind: 'main', track: main(), h: TH.main },
    ...S.doc.tracks.audio.map((t) => ({ kind: 'audio', track: t, h: TH.audio })),
  ];
  function fitZoom() { const w = $('tlScroll').clientWidth - 40; S.pps = Math.max(4, (w / Math.max(1, total())) * S.zoom); }
  function renderTimeline() {
    fitZoom();
    const T = total(), inner = $('tlInner');
    inner.style.width = `${T * S.pps + 160}px`;
    // ruler: labels text-[10px] text-muted-foreground/85 at top-1, ticks border-l border-muted-foreground/25 top-1.5 h-1.5
    const ruler = $('ruler'); ruler.replaceChildren();
    const steps = [0.25, 0.5, 1, 2, 5, 10, 15, 30, 60], major = steps.find((s) => s * S.pps >= 90) || 60, minor = major / 5;
    for (let i = 0, t = 0; t <= T + major * 2; i++, t = i * minor) {
      const x = `${t * S.pps}px`;
      if (i % 5 === 0) ruler.append(h('span', { class: 'text-muted-foreground/85 absolute top-1 select-none text-[10px] leading-none', style: { left: x } }, short(t) + (major < 1 && t % 1 ? `.${Math.round((t % 1) * 100)}` : '')));
      else ruler.append(h('div', { class: 'border-muted-foreground/25 absolute top-1.5 h-1.5 border-l', style: { left: x } }));
    }
    const heads = $('tlHeadRows'), tracks = $('tracks');
    heads.replaceChildren(); tracks.replaceChildren();
    let top = 0;
    const toggle = (off, on, offIc, tip, fn) => h('button', { type: 'button', 'data-tip': tip, class: cx('inline-flex cursor-pointer [&_svg]:size-4', off ? 'text-destructive' : 'text-muted-foreground hover:text-foreground'), onclick: fn }, ic(off ? offIc : on));
    for (const r of rows()) {
      const t = r.track, selRow = S.sel && S.sel.track === t.id;
      const btns = [];
      if (r.kind !== 'text') btns.push(toggle(t.muted, 'vol', 'mute', t.muted ? `${t.name}：已静音` : `${t.name}：静音`, () => commit(() => { t.muted = !t.muted; })));
      if (r.kind !== 'audio') btns.push(toggle(t.hidden, 'eye', 'eyeoff', t.hidden ? `${t.name}：已隐藏` : `${t.name}：隐藏`, () => commit(() => { t.hidden = !t.hidden; })));
      const typeIc = r.kind === 'main' ? ic('track_video', 'text-muted-foreground size-4 shrink-0') : ic(r.kind === 'text' ? 'text' : 'music', 'text-muted-foreground size-4 shrink-0');
      heads.append(h('div', { class: cx('group flex flex-col', selRow && 'bg-accent/50'), style: { height: `${r.h}px` }, 'data-tip': t.name },
        h('div', { class: 'flex shrink-0 items-center justify-end gap-2 px-3', style: { height: `${r.h}px` } }, ...btns, typeIc)));
      const row = h('div', { class: cx('absolute right-0 left-0 transition-colors', selRow && 'bg-accent/50'), style: { top: `${top}px`, height: `${r.h}px` } });
      row.addEventListener('pointerdown', (ev) => { if (ev.target === row) { S.sel = null; seek(xToTime(ev)); renderAll(); } });
      for (const e of t.elements) row.append(elementBox(r, t, e));
      tracks.append(row);
      top += r.h + GAP;
    }
    tracks.style.height = `${top + 40}px`;
    $('sceneName').textContent = `主时间线 · ${main().elements.length} 段 · ${short(T)}`;
    updateClock();
  }
  // OpenCut timeline-element.tsx: outer ring box, inner rounded-sm overflow-hidden, coloured body, header strip.
  function elementBox(r, track, e) {
    const kind = r.kind, sel = S.sel && S.sel.id === e.id && S.sel.track === track.id;
    const outer = h('div', { 'data-el': kind, class: 'absolute top-0 bottom-0 cursor-pointer select-none', style: { left: `${e.startTime * S.pps}px`, width: `${Math.max(4, e.duration * S.pps)}px` } });
    const ring = h('div', { class: 'absolute top-0 bottom-0', style: { left: `${RING}px`, right: `${RING}px` } });
    const box = h('div', { class: 'absolute inset-0 rounded-sm', style: sel ? { boxShadow: `0 0 0 ${RING}px var(--primary)` } : {} });
    const body = h('div', { class: cx('absolute inset-0 overflow-hidden rounded-sm', kind !== 'main' && THEME[kind], track.hidden && 'opacity-50') });
    if (kind === 'main') {
      const m = M(e.mediaId), L = srcLen(e);
      const tile = h('div', { class: 'pointer-events-none absolute inset-0', style: { backgroundColor: 'var(--muted)' } });
      if (m?.kind === 'video') {
        // film strip: 10 frames over the whole source clip, tiles of trackHeight×16/9, shifted by the trim
        const fw = TH.main * 16 / 9, stripW = fw * 10;
        Object.assign(tile.style, { backgroundImage: `url("${thumbUrl(e.mediaId, 'strip')}")`, backgroundSize: `${stripW}px ${TH.main}px`,
          backgroundRepeat: 'repeat-x', backgroundPosition: `${-(isFinite(L) ? e.trimStart / L : 0) * stripW}px center` });
      } else Object.assign(tile.style, { backgroundImage: `url("${thumbUrl(e.mediaId)}")`, backgroundSize: `${TH.main * 16 / 9}px ${TH.main}px`, backgroundRepeat: 'repeat-x', backgroundPosition: 'left center' });
      body.append(tile, mediaHeader(e.name, true));
      const tags = [];
      if (m && m.variant && m.variant !== 'result' && variantName(m)) tags.push(h('span', { class: 'rounded-[3px] bg-black/60 px-1 text-[0.6rem] leading-tight text-white/90' }, variantName(m)));
      if (e.redo) tags.push(h('span', { class: 'rounded-[3px] bg-caution px-1 text-[0.6rem] leading-tight text-caution-foreground' }, '待修改'));
      if (making(e)) tags.unshift(h('span', { class: cx('rounded-[3px] px-1 text-[0.6rem] leading-tight text-white', e.status === 'failed' ? 'bg-destructive' : 'bg-black/70') }, ST[e.status][0]));
      if (tags.length) body.append(h('div', { class: 'pointer-events-none absolute bottom-1 left-1 flex gap-1' }, ...tags));
    } else if (kind === 'text') {
      body.append(h('div', { class: 'flex size-full items-center justify-start gap-1 pl-2 [&_svg]:size-3.5 [&_svg]:shrink-0 [&_svg]:text-white' }, ic('text'), h('span', { class: 'truncate text-xs text-white' }, e.text.replace(/\n/g, ' ') || '（空文字）')));
    } else {
      const L = srcLen(e);
      body.append(mediaHeader(`${e.name || M(e.mediaId)?.label || '音频'} · ${Math.round((e.volume ?? 1) * 100)}%`, false),
        h('div', { class: 'absolute inset-x-0 top-5 bottom-0 overflow-hidden' },
          h('div', { class: 'pointer-events-none absolute inset-0 opacity-70 [filter:brightness(0)_invert(1)]', style: {
            backgroundImage: `url("${thumbUrl(e.mediaId, 'wave')}")`, backgroundRepeat: 'no-repeat',
            backgroundSize: `${L * S.pps}px 100%`, backgroundPosition: `${-e.trimStart * S.pps}px center` } })));
    }
    box.append(body); ring.append(box); outer.append(ring);
    // resize handles exist only on the selected element, as in OpenCut (invisible, w-2 at each edge)
    let hl = null, hr = null;
    if (sel) {
      hl = h('div', { class: 'absolute top-0 bottom-0 -left-1 w-2 cursor-w-resize' });
      hr = h('div', { class: 'absolute top-0 bottom-0 -right-1 w-2 cursor-e-resize' });
      ring.append(hl, hr);
    }
    outer.addEventListener('pointerdown', (ev) => startDrag(ev, kind, track, e, ev.target === hl ? 'l' : ev.target === hr ? 'r' : 'move'));
    return outer;
  }
  const mediaHeader = (name, fade) => h('div', { class: cx('pointer-events-none absolute top-0 left-0 flex h-5 w-full bg-linear-to-b pt-1', fade && 'from-black/30 to-transparent') },
    h('span', { class: 'truncate px-1.5 text-[0.6rem] leading-tight text-white/75' }, name));
  const xToTime = (ev) => (ev.clientX - $('tlInner').getBoundingClientRect().left) / S.pps;
  function startDrag(ev, kind, track, e, mode) {
    ev.preventDefault(); ev.stopPropagation();
    const was = S.sel && S.sel.id === e.id;
    S.sel = { kind, track: track.id, id: e.id };
    const x0 = ev.clientX, orig = { ...e }, key = `drag-${e.id}-${mode}-${Date.now()}`;
    let moved = false;
    const onMove = (mv) => {
      if (!moved && Math.abs(mv.clientX - x0) < 3) return;
      if (kind === 'main' && mode === 'move') return;        // order of the main track: the buttons
      moved = true;
      const dt = snap((mv.clientX - x0) / S.pps);
      commit(() => applyDrag(kind, e, orig, mode, dt), key, true);
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove); window.removeEventListener('pointerup', onUp);
      if (!moved && kind === 'main' && !was) seek(e.startTime + 0.001);
      if (!moved) { setPop('assetsPop', false); setPop('quickPop', true); }
      renderAll();
    };
    window.addEventListener('pointermove', onMove); window.addEventListener('pointerup', onUp);
    renderAll();
  }
  // a tied text that the person moves is tied again to the shot it now starts in
  function reanchor(e) {
    if (!e?.attach) return;
    const seg = activeMain(e.startTime + 1e-4) || main().elements.at(-1);
    if (seg) e.attach = { shot: seg.origin?.shot || seg.id, offset: r4(e.startTime - seg.startTime + (seg.trimStart || 0)) };
  }
  function applyDrag(kind, e, o, mode, dt) {
    const f = frame();
    if (kind === 'text') {
      if (mode === 'move') e.startTime = r4(clamp(o.startTime + dt, 0, total() - f));
      else if (mode === 'l') { const ns = clamp(o.startTime + dt, 0, o.startTime + o.duration - 0.1); e.duration = r4(o.duration - (ns - o.startTime)); e.startTime = r4(ns); }
      else e.duration = r4(Math.max(0.1, o.duration + dt));
      reanchor(e);
      return;
    }
    const L = srcLen(e);
    if (mode === 'l') {
      const d = clamp(dt, -o.trimStart, o.duration - f);
      e.trimStart = r4(o.trimStart + d); e.duration = r4(o.duration - d);
      if (kind === 'audio') e.startTime = r4(Math.max(0, o.startTime + d));
      if (!isFinite(L)) e.trimStart = 0;
    } else if (mode === 'r') e.duration = r4(clamp(o.duration + dt, f, isFinite(L) ? L - o.trimStart : 3600));
    else if (kind === 'audio') e.startTime = r4(Math.max(0, o.startTime + dt));
  }

  // ------------------------------------------------------------------ timeline actions
  function splitAtPlayhead() {
    let sel = S.sel, e = find();
    const inside = (x) => x && S.time > x.startTime + frame() / 2 && S.time < x.startTime + x.duration - frame() / 2;
    if (!inside(e)) { e = activeMain(S.time); sel = e && { kind: 'main', track: 'main', id: e.id }; }
    if (!inside(e)) return toast('把播放头放到要分割的那一段中间');
    const d1 = r4(snap(S.time - e.startTime)), list = listOf(sel), c = JSON.parse(JSON.stringify(e));
    commit(() => {
      c.id = uid(sel.kind === 'main' ? (e.origin?.shot || 'seg') : sel.kind);
      if (sel.kind === 'text') { c.startTime = r4(e.startTime + d1); c.duration = r4(e.duration - d1); reanchor(c); }
      else { c.trimStart = r4(e.trimStart + d1); c.duration = r4(e.duration - d1); c.startTime = r4(e.startTime + d1); }
      if (sel.kind === 'main') { c.name = `${e.name.replace(/ ·\d+$/, '')} ·2`; c.redo = null; }
      e.duration = d1;
      list.splice(list.indexOf(e) + 1, 0, c);
    });
    S.sel = { ...sel, id: c.id }; renderAll();
  }
  function duplicateSel() {
    const e = find(); if (!e) return;
    const list = listOf(S.sel), c = JSON.parse(JSON.stringify(e));
    commit(() => {
      c.id = uid(S.sel.kind);
      if (S.sel.kind === 'main') { c.name = `${e.name} 副本`; c.redo = null; list.splice(list.indexOf(e) + 1, 0, c); }
      else { c.startTime = r4(e.startTime + e.duration); reanchor(c); list.push(c); }
    });
    S.sel = { ...S.sel, id: c.id }; renderAll();
  }
  function removeSel() {
    const e = find(); if (!e) return;
    if (S.sel.kind === 'main' && main().elements.length < 2) return toast('至少要留一段', true);
    commit(() => { const l = listOf(S.sel); l.splice(l.indexOf(e), 1); });
    S.sel = null; pruneMedia(); renderAll();
  }
  function addText(preset = PRESETS[1], focusPanel = true) {
    const tr = S.doc.tracks.overlay[0] || (S.doc.tracks.overlay[0] = { id: 'text-1', name: '文字', type: 'text', hidden: false, elements: [] });
    const id = uid('text');
    commit(() => tr.elements.push({ id, type: 'text', name: '文字', text: preset.text, startTime: r4(snap(Math.min(S.time, Math.max(0, total() - 1)))),
      duration: preset.duration || 3, style: { ...preset.style } }));
    S.sel = { kind: 'text', track: tr.id, id }; S.ptab.text = 'content';
    if (focusPanel) { setPop('assetsPop', false); setPop('quickPop', true); }
    renderAll();
    const ta = focusPanel ? $('propsPanel').querySelector('textarea') : document.querySelector(`#scriptList textarea:focus, #scriptList [data-shot] textarea`);
    if (focusPanel && ta) { ta.focus(); ta.select(); }
  }
  const PRESETS = [
    { name: '大标题', desc: '画面上方，醒目', text: '大标题', style: { fontSize: 104, color: '#ffffff', stroke: '#000000', strokeWidth: 7, bold: true, box: false, x: 0.5, y: 0.2 } },
    { name: '字幕', desc: '画面底部，白字黑边', text: '字幕文字', style: { fontSize: 56, color: '#ffffff', stroke: '#000000', strokeWidth: 4, bold: true, box: false, x: 0.5, y: 0.88 } },
    { name: '说明条', desc: '底部半透明底框', text: '说明文字', style: { fontSize: 44, color: '#ffffff', stroke: '#000000', strokeWidth: 0, bold: false, box: true, boxColor: '#000000', x: 0.5, y: 0.9 } },
    { name: '黄字强调', desc: '综艺风黄字', text: '重点！', style: { fontSize: 88, color: '#ffd400', stroke: '#1a1a1a', strokeWidth: 8, bold: true, box: false, x: 0.5, y: 0.5 } },
  ];

  // ------------------------------------------------------------------ properties (OpenCut panels/properties + components/section.tsx)
  // Section: h-11 header px-3.5 with a chevron button, content p-4 pt-0, sections separated by border-t.
  function section(id, title, ...body) {
    const closed = S.closed.has(id);
    const chev = btn('ghost', 'icon', { 'aria-label': closed ? '展开' : '收起' }, ic('chev', cx('size-4 shrink-0 transition-transform duration-200 ease-out', closed ? '-rotate-90 text-muted-foreground' : 'rotate-0 text-foreground')));
    const toggle = () => { S.closed[closed ? 'delete' : 'add'](id); localStorage.setItem('vf-closed', JSON.stringify([...S.closed])); renderProps(); };
    chev.addEventListener('click', toggle);
    return h('div', { class: 'flex flex-col border-t first:border-t-0' },
      h('div', { class: 'flex h-11 w-full items-center gap-2 px-3.5' },
        h('button', { type: 'button', class: 'min-w-0 flex-1 flex items-center gap-2 h-full cursor-pointer text-left', onclick: toggle }, h('span', { class: 'text-sm font-medium' }, title)),
        h('div', { class: 'flex items-center' }, chev)),
      closed ? null : h('div', { class: 'p-4 pt-0' }, h('div', { class: 'flex flex-col gap-3.5' }, ...body)));
  }
  const label = (t, ...x) => h('div', { class: 'flex h-4 items-center gap-1.5' }, h('label', { class: 'text-xs text-muted-foreground font-medium leading-none' }, t), ...x);
  const field = (t, ...kids) => h('div', { class: 'flex flex-col gap-2' }, label(t), ...kids);
  const grid2 = (...kids) => h('div', { class: 'grid grid-cols-2 gap-2' }, ...kids);
  // OpenCut ui/number-field.tsx
  function numBox(pre, value, step, on, suf = '秒') {
    return h('div', { class: 'border-border bg-accent flex h-7 w-full min-w-0 items-center rounded-md border text-sm outline-none cursor-text focus-within:border-primary' },
      pre ? h('span', { class: 'text-muted-foreground shrink-0 select-none pl-2.5 text-sm leading-none' }, pre) : null,
      h('input', { type: 'number', step, value: (+value).toFixed(2), class: 'text-sm leading-none bg-transparent outline-none min-w-0 flex-1 px-2.5 tabular-nums', onchange: (ev) => on(parseFloat(ev.target.value) || 0) }),
      suf ? h('span', { class: 'text-muted-foreground shrink-0 select-none pr-2.5 text-xs leading-none' }, suf) : null);
  }
  function slider(value, min, max, step, on, fmtv = (v) => v) {
    const pct = (v) => `${((v - min) / (max - min)) * 100}%`;
    const val = h('span', { class: 'text-muted-foreground w-12 shrink-0 text-right text-xs tabular-nums' }, fmtv(value));
    const input = h('input', { type: 'range', min, max, step, value, class: 'oc-slider', style: { '--p': pct(value) },
      oninput: (ev) => { const v = +ev.target.value; ev.target.style.setProperty('--p', pct(v)); val.textContent = fmtv(v); on(v); } });
    input.style.setProperty('--p', pct(value));
    return h('div', { class: 'flex items-center gap-3' }, input, val);
  }
  const TEXTAREA = 'placeholder:text-muted-foreground border-input bg-accent flex min-h-[60px] w-full rounded-md border px-3 py-2 resize-none text-sm shadow-xs outline-none focus-visible:border-primary';
  const color = (value, on) => h('input', { type: 'color', value, class: 'oc-color size-7 shrink-0', oninput: (ev) => on(ev.target.value) });
  const check = (checked, text, on) => h('label', { class: 'flex cursor-pointer items-center gap-2 text-sm' },
    h('input', { type: 'checkbox', checked, class: 'size-4 accent-[var(--primary)]', onchange: (ev) => on(ev.target.checked) }), text);
  const note = (...kids) => h('div', { class: 'bg-accent/60 text-foreground/85 rounded-md border px-3 py-2 text-xs leading-relaxed' }, ...kids);

  // A properties panel = a vertical icon tab bar (p-1, h-8 w-8 secondary/ghost buttons) + the active tab's sections.
  function propsShell(type, tabs) {
    const p = $('propsPanel'); p.replaceChildren();
    let cur = S.ptab[type]; if (!tabs.some((t) => t.id === cur)) cur = tabs[0].id;
    const bar = h('div', { class: 'flex shrink-0 flex-col gap-0.5 border-r p-1 scrollbar-hidden overflow-y-auto' },
      ...tabs.map((t) => btn(t.id === cur ? 'secondary' : 'ghost', 'icon', { 'aria-label': t.label, 'data-tip': t.label, 'data-tip-side': 'right',
        class: cx('shrink-0 h-8 w-8', t.id !== cur && 'text-muted-foreground'), onclick: () => { S.ptab[type] = t.id; renderProps(); } }, ic(t.icon))));
    const scroll = h('div', { class: 'scrollbar-hidden min-w-0 flex-1 overflow-y-auto' });
    p.append(bar, scroll);
    return { cur, scroll };
  }
  function renderProps() {
    const e = find();
    if (!e) return emptyProps();
    if (S.sel.kind === 'main') return mainProps(e);
    if (S.sel.kind === 'text') return textProps(e);
    return audioProps(e);
  }
  function emptyProps() {
    const p = $('propsPanel'); p.replaceChildren();
    p.append(h('div', { class: 'bg-background flex h-full w-full flex-col items-center justify-center gap-3 p-4' },
      ic('empty', 'text-muted-foreground/75 size-10 [&_*]:[stroke-width:1]'),
      h('div', { class: 'flex flex-col gap-2 text-center' },
        h('p', { class: 'text-lg font-medium' }, '这里还是空的'),
        h('p', { class: 'text-muted-foreground text-sm text-balance' }, '在时间轴上点一段，就能在这里换版本、剪辑或标记重做'))));
  }
  const elemHead = (title, e, ...badges) => h('div', { class: 'flex flex-col gap-1 border-b px-3.5 py-3' },
    h('div', { class: 'flex items-center gap-2 text-sm font-medium' }, title, ...badges),
    h('div', { class: 'text-muted-foreground font-mono text-xs tabular-nums' }, `${tc(e.startTime)} → ${tc(e.startTime + e.duration)} · ${e.duration.toFixed(2)}s`));
  const badge = (t, tone = '') => h('span', { class: cx('inline-flex h-5 items-center rounded-sm px-1.5 text-xs font-normal', tone === 'warn' ? 'bg-caution/15 text-caution' : 'bg-secondary text-secondary-foreground border border-secondary-border') }, t);
  const actionsRow = (...kids) => h('div', { class: 'flex flex-wrap gap-2 border-t p-3.5' }, ...kids);

  function mainProps(e) {
    const els = main().elements, i = els.indexOf(e), m = M(e.mediaId), o = e.origin || {}, L = srcLen(e);
    const { cur, scroll } = propsShell('main', [
      { id: 'versions', icon: 'layers', label: '版本' }, { id: 'trim', icon: 'crop', label: '剪辑' },
      { id: 'audio', icon: 'vol', label: '声音' }, { id: 'redo', icon: 'refresh', label: '重做这一镜' }, { id: 'info', icon: 'info', label: '镜头说明' }]);
    scroll.append(elemHead(e.name, e, variantName(m) ? badge(variantName(m)) : null, making(e) ? badge(ST[e.status][0], 'warn') : null, e.redo ? badge('待修改', 'warn') : null));
    if (cur === 'versions') {
      const vers = [...(e.versions || [])]; if (!vers.includes(e.mediaId)) vers.push(e.mediaId);
      const grid = h('div', { class: 'grid grid-cols-2 gap-3' });
      for (const id of vers) {
        const mm = M(id); if (!mm) continue;
        const on = id === e.mediaId;
        grid.append(h('button', { type: 'button', class: 'group flex min-w-0 cursor-pointer flex-col gap-1 text-left', onclick: () => setMedia(e, id) },
          h('div', { class: cx('bg-accent relative aspect-video overflow-hidden rounded-sm', on ? 'ring-primary ring-2' : 'ring-1 ring-transparent group-hover:ring-border') },
            h('img', { src: thumbUrl(id), class: 'size-full object-cover', loading: 'lazy' }),
            on ? h('span', { class: 'bg-primary absolute top-1 right-1 grid size-4 place-items-center rounded-full text-white [&_svg]:size-3' }, ic('check')) : null),
          h('span', { class: cx('w-full truncate text-[0.7rem]', on ? 'text-foreground' : 'text-muted-foreground') }, mm.label)));
      }
      const ups = Object.entries(allMedia()).filter(([id, mm]) => mm.variant === 'upload' && mm.kind !== 'audio' && !vers.includes(id));
      const body = [grid];
      if (ups.length) body.push(field('换成上传的素材', h('select', { class: 'border-border bg-accent h-7 w-full rounded-md border px-2 text-sm outline-none focus:border-primary', onchange: (ev) => { if (ev.target.value) setMedia(e, ev.target.value, true); } },
        h('option', { value: '' }, '选择…'), ...ups.map(([id, mm]) => h('option', { value: id }, mm.label)))));
      scroll.append(section('versions', '版本', ...body));
    } else if (cur === 'trim') {
      const body = [];
      if (isFinite(L)) {
        body.push(grid2(field('剪掉开头', numBox('', e.trimStart, frame(), (v) => commit(() => { const d = clamp(snap(v), 0, e.trimStart + e.duration - frame()) - e.trimStart; e.trimStart = r4(e.trimStart + d); e.duration = r4(e.duration - d); }))),
          field('剪掉结尾', numBox('', e.trimEnd, frame(), (v) => commit(() => { e.duration = r4(clamp(L - e.trimStart - snap(v), frame(), L - e.trimStart)); })))));
        body.push(field('时长', h('div', { class: 'text-sm tabular-nums' }, `${e.duration.toFixed(2)} / ${L.toFixed(2)} 秒`)));
      } else body.push(field('时长（图片）', numBox('', e.duration, 0.1, (v) => commit(() => { e.duration = r4(Math.max(frame(), snap(v))); }))));
      scroll.append(section('trim', '剪辑', ...body));
      scroll.append(section('order', '顺序',
        h('div', { class: 'flex flex-wrap gap-2' },
          btn('outline', 'sm', { disabled: i === 0, onclick: () => commit(() => { els.splice(i, 1); els.splice(i - 1, 0, e); }) }, ic('left'), '前移'),
          btn('outline', 'sm', { disabled: i === els.length - 1, onclick: () => commit(() => { els.splice(i, 1); els.splice(i + 1, 0, e); }) }, '后移', ic('right')),
          (e.trimStart || e.trimEnd > 0.001) && isFinite(L) ? btn('ghost', 'sm', { onclick: () => commit(() => { e.trimStart = 0; e.duration = r4(L); }) }, '复原剪辑') : null)));
    } else if (cur === 'audio') {
      scroll.append(section('audio', '声音', field('镜头原声音量', slider(e.volume ?? 1, 0, 1, 0.05, (v) => commit(() => { e.volume = v; }, `vol-${e.id}`, true), (v) => `${Math.round(v * 100)}%`)),
        main().muted ? note('镜头原声目前关着。打开：时间轴主视频轨左边的喇叭，或"设置"里的"镜头原声"。') : null));
    } else if (cur === 'redo') {
      const body = [];
      if (e.redo) {
        body.push(note(e.redo.note || '（没有写要求）'), h('p', { class: 'text-muted-foreground text-xs leading-relaxed' }, '交给 agent 时只重做这一镜，做好后会作为新版本出现在"版本"里。'),
          h('div', {}, btn('outline', 'sm', { onclick: () => commit(() => { e.redo = null; }) }, ic('x'), '取消标记')));
      } else {
        const ta = h('textarea', { rows: 3, id: 'redoText', class: TEXTAREA, placeholder: `哪里不对？比如：${kind().redo}` });
        body.push(field('要求', ta), h('div', {}, btn('primary', 'sm', { onclick: () => commit(() => { e.redo = { note: ta.value.trim(), status: 'requested', requestedAt: new Date().toISOString(), from: e.mediaId }; }) }, ic('refresh'), '标记重做')));
      }
      scroll.append(section('redo', '重做这一镜', ...body));
    } else {
      scroll.append(section('info', '镜头说明', note(o.characters?.length ? `角色 ${o.characters.join('、')}。` : '', o.note || '没有说明。'),
        h('div', { class: 'text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 text-xs' },
          '原片镜头', h('span', { class: 'text-foreground' }, o.shot || '—'), '来源', h('span', { class: 'text-foreground truncate' }, m?.label || '—'))));
    }
    scroll.append(actionsRow(btn('outline', 'sm', { onclick: duplicateSel }, ic('copy'), '复制这一段'),
      btn('danger', 'sm', { disabled: els.length < 2, onclick: removeSel }, ic('trash'), '删除')));
  }
  function setMedia(e, id, addVersion = false) {
    commit(() => {
      const m = M(id);
      if (addVersion && !(e.versions || []).includes(id)) e.versions = [...(e.versions || []), id];
      if (!S.doc.media[id] && S.uploads[id]) S.doc.media[id] = S.uploads[id];
      e.mediaId = id;
      if (m.kind === 'image') e.trimStart = 0;
      else { e.trimStart = r4(Math.min(e.trimStart, Math.max(0, m.duration - frame()))); e.duration = r4(Math.min(e.duration, m.duration - e.trimStart)); }
    });
  }
  function textProps(e) {
    const s = e.style || (e.style = {}), upd = (fn, key) => commit(fn, key, !!key);
    const { cur, scroll } = propsShell('text', [{ id: 'content', icon: 'text', label: '内容' }, { id: 'style', icon: 'adjust', label: '样式' }, { id: 'pos', icon: 'full', label: '位置' }, { id: 'time', icon: 'crop', label: '时间' }]);
    scroll.append(elemHead('文字', e));
    if (cur === 'content') {
      const ta = h('textarea', { rows: 4, class: TEXTAREA, oninput: (ev) => upd(() => { e.text = ev.target.value; }, `txt-${e.id}`) }); ta.value = e.text;
      scroll.append(section('t-content', '内容', ta));
    } else if (cur === 'style') {
      scroll.append(section('t-style', '样式',
        field('字号', slider(s.fontSize ?? 64, 20, 200, 1, (v) => upd(() => { s.fontSize = v; }, `fs-${e.id}`))),
        grid2(field('文字颜色', h('div', { class: 'flex items-center gap-3' }, color(s.color || '#ffffff', (v) => upd(() => { s.color = v; }, `c-${e.id}`)), check(s.bold !== false, '粗体', (v) => upd(() => { s.bold = v; })))),
          field('底框', h('div', { class: 'flex items-center gap-3' }, color(s.boxColor || '#000000', (v) => upd(() => { s.boxColor = v; }, `bc-${e.id}`)), check(!!s.box, '半透明底', (v) => upd(() => { s.box = v; }))))),
        field('描边', h('div', { class: 'flex items-center gap-3' }, color(s.stroke || '#000000', (v) => upd(() => { s.stroke = v; }, `sc-${e.id}`)), slider(s.strokeWidth ?? 4, 0, 12, 1, (v) => upd(() => { s.strokeWidth = v; }, `sw-${e.id}`))))));
    } else if (cur === 'pos') {
      const chip = (name, y) => { const on = Math.abs((s.y ?? 0.85) - y) < 0.02 && Math.abs((s.x ?? 0.5) - 0.5) < 0.02; return btn(on ? 'secondary' : 'outline', 'sm', { onclick: () => upd(() => { s.x = 0.5; s.y = y; }) }, name); };
      scroll.append(section('t-pos', '位置', h('div', { class: 'flex gap-2' }, chip('顶部', 0.15), chip('中间', 0.5), chip('底部', 0.85)),
        field('左右', slider(s.x ?? 0.5, 0, 1, 0.01, (v) => upd(() => { s.x = v; }, `x-${e.id}`), (v) => `${Math.round(v * 100)}%`)),
        field('上下', slider(s.y ?? 0.85, 0, 1, 0.01, (v) => upd(() => { s.y = v; }, `y-${e.id}`), (v) => `${Math.round(v * 100)}%`))));
    } else {
      scroll.append(section('t-time', '时间',
        grid2(field('开始', numBox('', e.startTime, 0.1, (v) => upd(() => { e.startTime = r4(clamp(snap(v), 0, total())); reanchor(e); }))),
          field('时长', numBox('', e.duration, 0.1, (v) => upd(() => { e.duration = r4(Math.max(0.1, snap(v))); })))),
        h('div', {}, btn('outline', 'sm', { onclick: () => upd(() => { e.startTime = r4(S.time); reanchor(e); }) }, '移到播放头'))));
    }
    scroll.append(actionsRow(btn('outline', 'sm', { onclick: duplicateSel }, ic('copy'), '复制'), btn('danger', 'sm', { onclick: removeSel }, ic('trash'), '删除')));
  }
  function audioProps(e) {
    const tr = S.doc.tracks.audio.find((t) => t.id === S.sel.track), L = srcLen(e);
    const { cur, scroll } = propsShell('audio', [{ id: 'vol', icon: 'vol', label: '音量' }, { id: 'time', icon: 'crop', label: '时间' }]);
    scroll.append(elemHead(e.name || '音频', e));
    if (cur === 'vol') {
      scroll.append(section('a-vol', '音量', field('音量', slider(e.volume ?? 1, 0, 1, 0.05, (v) => commit(() => { e.volume = v; }, `av-${e.id}`, true), (v) => `${Math.round(v * 100)}%`)),
        h('div', {}, btn('outline', 'sm', { onclick: () => commit(() => { tr.muted = !tr.muted; }) }, ic(tr.muted ? 'vol' : 'mute'), tr.muted ? '取消静音这一轨' : '静音这一轨'))));
    } else {
      scroll.append(section('a-time', '时间',
        grid2(field('开始', numBox('', e.startTime, 0.1, (v) => commit(() => { e.startTime = r4(Math.max(0, snap(v))); }))),
          field('剪掉开头', numBox('', e.trimStart, 0.1, (v) => commit(() => { const d = clamp(snap(v), 0, e.trimStart + e.duration - frame()) - e.trimStart; e.trimStart = r4(e.trimStart + d); e.duration = r4(e.duration - d); })))),
        field('时长', numBox('', e.duration, 0.1, (v) => commit(() => { e.duration = r4(clamp(snap(v), frame(), L - e.trimStart)); }), `/ ${L.toFixed(1)}s`))));
    }
    scroll.append(actionsRow(btn('danger', 'sm', { onclick: removeSel }, ic('trash'), '删除')));
  }

  // ------------------------------------------------------------------ assets panel (OpenCut panels/assets)
  const TABS = [['media', 'media', '素材'], ['sounds', 'sounds', '音频'], ['text', 'text', '文字'], ['settings', 'settings', '设置']];
  function renderAssets() {
    const tabs = $('assetTabs'); tabs.replaceChildren();
    for (const [id, icn, name] of TABS) tabs.append(btn(S.tab === id ? 'secondary' : 'ghost', 'icon', { 'aria-label': name, 'data-tip': name, 'data-tip-side': 'right',
      class: cx('shrink-0 h-8 w-8', S.tab !== id && 'text-muted-foreground'), onclick: () => { S.tab = id; renderAssets(); } }, ic(icn)));
    $('assetTitle').textContent = TABS.find((t) => t[0] === S.tab)[2];
    const acts = $('assetHeadActions'); acts.replaceChildren();
    const body = $('assetBody'); body.replaceChildren();
    if (S.tab === 'media' || S.tab === 'sounds') acts.append(btn('outline', 'sm', { class: 'items-center justify-center gap-1.5', onclick: () => $('uploadInput').click() }, ic('upload'), '导入'));
    ({ media: mediaTab, sounds: audioTab, text: textTab, settings: settingsTab })[S.tab](body);
  }
  // OpenCut draggable-item.tsx "card": w-28, aspect-video bg-accent, duration badge, label text-[0.7rem].
  function mediaCard(id, m, actions) {
    const isA = m.kind === 'audio';
    const preview = isA
      ? h('div', { class: 'text-muted-foreground bg-muted/30 flex size-full flex-col items-center justify-center rounded [&_svg]:size-6' }, ic('music'), h('span', { class: 'text-xs' }, '音频'))
      : h('div', { class: 'relative size-full' }, h('img', { src: thumbUrl(id), class: 'size-full rounded object-cover', loading: 'lazy' }));
    const tag = m.variant && m.variant !== 'upload' && !isA && variantName(m)
      ? h('span', { class: cx('absolute top-1 left-1 rounded px-1 text-[0.65rem] leading-4 text-white', m.variant === 'result' ? 'bg-primary' : 'bg-black/70') }, variantName(m)) : null;
    return h('div', { class: 'group relative w-28', title: m.label },
      h('div', { class: 'relative flex h-auto w-full cursor-default flex-col gap-1' },
        h('div', { class: 'bg-accent relative aspect-video overflow-hidden rounded-sm' }, preview, tag,
          m.kind !== 'image' && m.duration ? h('div', { class: 'absolute right-1 bottom-1 rounded bg-black/70 px-1 text-xs text-white group-hover:opacity-0' }, short(m.duration)) : null,
          h('div', { class: 'absolute inset-x-1 bottom-1 flex gap-1 opacity-0 group-hover:opacity-100' }, ...actions)),
        h('span', { class: 'text-muted-foreground w-full truncate text-left text-[0.7rem]' }, m.label)));
  }
  const cardAct = (label, attrs) => h('button', { type: 'button', ...attrs, class: 'flex-1 cursor-pointer rounded-sm bg-black/75 px-1 py-0.5 text-[0.65rem] text-white hover:bg-primary disabled:cursor-default disabled:opacity-50 disabled:hover:bg-black/75' }, label);
  const cardGrid = (cards) => h('div', { class: 'grid gap-4', style: { gridTemplateColumns: 'repeat(auto-fill, 7rem)' } }, ...cards);
  const groupTitle = (t, right = '') => h('div', { class: 'text-muted-foreground mt-4 mb-2 flex items-center justify-between text-xs first:mt-1' }, h('span', {}, t), right ? h('span', {}, right) : null);
  function mediaTab(body) {
    const media = allMedia(), mainSel = S.sel?.kind === 'main' ? find() : null;
    const replace = (id) => cardAct('替换', { disabled: !mainSel, title: mainSel ? `替换${mainSel.name}` : '先在时间轴选中一段', onclick: (ev) => { ev.stopPropagation(); mainSel && setMedia(mainSel, id, true); } });
    const append = (id) => cardAct('片尾', { title: '接到片尾', onclick: (ev) => { ev.stopPropagation(); appendMain(id); } });
    const ups = Object.entries(media).filter(([, m]) => m.variant === 'upload' && m.kind !== 'audio');
    body.append(groupTitle('我的素材'));
    if (!ups.length) body.append(h('button', { type: 'button', class: 'text-muted-foreground hover:border-primary/60 hover:text-foreground flex w-full cursor-pointer flex-col items-center justify-center gap-1 rounded-md border border-dashed px-3 py-6 text-center [&_svg]:size-6', onclick: () => $('uploadInput').click() },
      ic('upload'), h('span', { class: 'text-sm' }, '点击或拖入视频、图片'), h('span', { class: 'text-xs' }, '可以替换任意一段，或接到片尾')));
    else body.append(cardGrid(ups.map(([id, m]) => mediaCard(id, m, [replace(id), append(id)]))));
    const byShot = new Map();
    for (const [id, m] of Object.entries(media)) if (m.shot) { if (!byShot.has(m.shot)) byShot.set(m.shot, []); byShot.get(m.shot).push([id, m]); }
    const nameOf = new Map(main().elements.map((e) => [e.origin?.shot, e.name]));
    for (const [shot, list] of byShot) {
      body.append(groupTitle(nameOf.get(shot) || shot, `${list.length} 个版本`));
      body.append(cardGrid(list.map(([id, m]) => mediaCard(id, m, [replace(id), append(id)]))));
    }
  }
  function textTab(body) {
    body.append(groupTitle('点一下，加到播放头的位置'));
    body.append(cardGrid(PRESETS.map((pr) => {
      const s = pr.style;
      return h('button', { type: 'button', class: 'group flex w-28 cursor-pointer flex-col gap-1 text-left', onclick: () => addText(pr) },
        h('div', { class: 'bg-accent group-hover:ring-primary/60 flex aspect-video size-full items-center justify-center rounded ring-1 ring-transparent' },
          h('span', { class: 'select-none font-bold', style: { fontSize: `${Math.max(12, Math.min(20, s.fontSize / 5))}px`, color: s.color, background: s.box ? 'rgb(0 0 0 / .55)' : 'none', padding: s.box ? '1px 6px' : 0, borderRadius: '3px',
            textShadow: s.strokeWidth ? `0 0 2px ${s.stroke}, 0 0 2px ${s.stroke}, 0 0 2px ${s.stroke}` : 'none' } }, pr.name)),
        h('span', { class: 'text-muted-foreground w-full truncate text-[0.7rem]' }, pr.desc));
    })));
  }
  function audioTab(body) {
    const media = Object.entries(allMedia()).filter(([, m]) => m.kind === 'audio');
    body.append(groupTitle('点"加入"放到播放头位置'));
    body.append(h('div', { class: 'flex flex-col gap-1.5' }, ...media.map(([id, m]) => h('div', { class: 'group hover:bg-accent flex h-9 items-center gap-2 rounded-sm px-2' },
      h('div', { class: 'bg-accent text-muted-foreground grid size-6 shrink-0 place-items-center rounded-sm [&_svg]:size-3.5' }, ic('music')),
      h('span', { class: 'min-w-0 flex-1 truncate text-sm' }, m.label),
      h('span', { class: 'text-muted-foreground text-xs tabular-nums group-hover:hidden' }, short(m.duration || 0)),
      btn('outline', 'sm', { class: 'hidden h-6 group-hover:inline-flex', onclick: () => addAudio(id) }, '加入')))));
    body.append(h('button', { type: 'button', class: 'text-muted-foreground hover:border-primary/60 hover:text-foreground mt-4 flex w-full cursor-pointer flex-col items-center justify-center gap-1 rounded-md border border-dashed px-3 py-6 [&_svg]:size-6', onclick: () => $('uploadInput').click() },
      ic('music'), h('span', { class: 'text-sm' }, '导入自己的音乐'), h('span', { class: 'text-xs' }, 'mp3 / wav / m4a')));
  }
  function settingsTab(body) {
    const st = S.doc.settings;
    const row = (k, v) => h('div', { class: 'flex h-9 items-center justify-between gap-3 border-b text-sm last:border-b-0' }, h('span', { class: 'text-muted-foreground' }, k), v);
    body.append(h('div', { class: 'flex flex-col px-1' },
      row('画面', h('span', { class: 'tabular-nums' }, `${st.width} × ${st.height}`)),
      row('帧率', h('span', { class: 'tabular-nums' }, `${st.fps} fps`)),
      row('总长', h('span', { class: 'font-mono text-xs tabular-nums' }, tc(total()))),
      row('段数', h('span', { class: 'tabular-nums' }, `${main().elements.length}`)),
      row('背景色', h('input', { type: 'color', value: st.background || '#000000', class: 'oc-color size-6', onchange: (ev) => commit(() => { st.background = ev.target.value; }) })),
      row('镜头原声', check(!main().muted, '播放', (v) => commit(() => { main().muted = !v; })))));
    const redos = main().elements.filter((e) => e.redo);
    body.append(groupTitle(`标记重做的镜头（${redos.length}）`));
    body.append(redos.length ? h('div', { class: 'flex flex-col gap-1.5' }, redos.map((e) => h('button', { type: 'button', class: 'bg-accent/60 hover:bg-accent cursor-pointer rounded-md border px-3 py-2 text-left text-xs leading-relaxed',
      onclick: () => { S.sel = { kind: 'main', track: 'main', id: e.id }; S.ptab.main = 'redo'; seek(e.startTime + 0.001); renderAll(); } }, h('b', { class: 'font-medium' }, e.name), '：', e.redo.note || '（没写要求）')))
      : h('div', { class: 'text-muted-foreground text-xs' }, '没有。'));
  }
  function ensureMedia(id) { if (!S.doc.media[id] && S.uploads[id]) S.doc.media[id] = S.uploads[id]; }
  function appendMain(id) {
    const m = M(id), nid = uid('seg');
    commit(() => {
      ensureMedia(id);
      main().elements.push({ id: nid, type: 'video', name: m.label.replace(/\.[^.]+$/, ''), mediaId: id, startTime: 0,
        duration: r4(m.kind === 'image' ? 3 : m.duration), trimStart: 0, trimEnd: 0, volume: 1, origin: { upload: m.variant === 'upload' }, versions: [id], status: 'done', redo: null });
    });
    S.sel = { kind: 'main', track: 'main', id: nid }; seek(total() - 0.01); renderAll();
  }
  function addAudio(id) {
    const m = M(id), nid = uid('aud');
    let tr = S.doc.tracks.audio.find((t) => !t.elements.some((e) => S.time < e.startTime + e.duration && S.time + m.duration > e.startTime));
    commit(() => {
      ensureMedia(id);
      if (!tr) { tr = { id: uid('audio'), name: `音频 ${S.doc.tracks.audio.length + 1}`, type: 'audio', muted: false, elements: [] }; S.doc.tracks.audio.push(tr); }
      tr.elements.push({ id: nid, type: 'audio', name: m.label, mediaId: id, startTime: r4(S.time), duration: r4(Math.min(m.duration, Math.max(frame(), total() - S.time))), trimStart: 0, trimEnd: 0, volume: 1 });
    });
    S.sel = { kind: 'audio', track: tr.id, id: nid }; renderAll();
  }
  function upload(files) {
    const list = [...files];
    const next = () => {
      const f = list.shift(); if (!f) return;
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `/api/upload?name=${encodeURIComponent(f.name)}`);
      xhr.upload.onprogress = (ev) => toast(`上传 ${f.name}　${Math.round(ev.loaded / ev.total * 100)}%`);
      xhr.onload = () => {
        let j = {}; try { j = JSON.parse(xhr.responseText); } catch (_) { /* not json */ }
        if (xhr.status !== 200) toast(`上传失败：${j.error || xhr.status}`, true);
        else { S.uploads[j.id] = j.media; toast(`已导入 ${f.name}`); S.tab = j.media.kind === 'audio' ? 'sounds' : 'media'; renderAssets(); }
        next();
      };
      xhr.onerror = () => { toast(`上传失败：${f.name}`, true); next(); };
      toast(`上传 ${f.name}…`); xhr.send(f);
    };
    next();
  }

  // ------------------------------------------------------------------ export (popover under the button, as OpenCut's export-button.tsx)
  const showPop = (on) => { $('modal').classList.toggle('hidden', !on); $('modal').classList.toggle('block', on); };
  async function doExport() {
    pause(); clearTimeout(S.saveTimer);
    if (S.dirty && !(await save())) return toast('先保存成功才能导出', true);
    const box = $('modalBox'); box.replaceChildren();
    const bar = h('div', { class: 'bg-primary size-full flex-1 transition-transform', style: { transform: 'translateX(-100%)' } });
    const msg = h('p', { class: 'text-muted-foreground text-sm' }, '正在合成…');
    const actions = h('div', { class: 'flex justify-end gap-2' });
    box.append(h('div', { class: 'flex items-center justify-between border-b p-3' }, h('h3', { class: 'text-sm font-medium' }, '导出 MP4'),
      btn('ghost', 'icon', { 'aria-label': '关闭', onclick: () => showPop(false) }, ic('x'))),
    h('div', { class: 'flex flex-col gap-4 p-3' },
      h('div', { class: 'text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 text-xs' },
        '尺寸', h('span', { class: 'text-foreground tabular-nums' }, `${S.doc.settings.width} × ${S.doc.settings.height}`),
        '时长', h('span', { class: 'text-foreground font-mono tabular-nums' }, tc(total())), '格式', h('span', { class: 'text-foreground' }, 'MP4 · H.264 · AAC')),
      main().elements.some(making) ? h('p', { class: 'text-caution bg-caution/10 rounded-md px-2.5 py-2 text-xs leading-relaxed' },
        `还有 ${main().elements.filter(making).length} 镜没生成完，导出会用它们现在放的版本（一般是原片）。`) : null,
      h('div', { class: 'bg-accent relative h-2 w-full overflow-hidden rounded-full' }, bar), msg, actions));
    showPop(true);
    const r = await fetch('/api/export', { method: 'POST' }), j = await r.json();
    if (!r.ok) { msg.textContent = '无法导出：' + (j.error || r.statusText); return; }
    const poll = async () => {
      const s = await (await fetch('/api/export')).json(), pc = Math.round((s.progress || 0) * 100);
      bar.style.transform = `translateX(-${100 - pc}%)`;
      if (s.state === 'running') { msg.textContent = `正在合成… ${pc}%`; return setTimeout(poll, 800); }
      if (s.state === 'done') {
        msg.textContent = `完成，用时 ${s.seconds} 秒。`;
        actions.append(h('a', { href: `/exports/${encodeURIComponent(s.file)}`, download: '' }, btn('primary', 'sm', {}, ic('download'), '下载 MP4')));
      } else msg.textContent = '导出失败：' + (s.error || '未知错误');
    };
    poll();
  }
  let toastTimer = 0;
  function toast(t, err = false) {
    const d = $('toast'); d.textContent = t; d.classList.toggle('text-destructive', err); d.classList.remove('hidden');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { d.classList.add('hidden'); }, err ? 5000 : 2200);
  }
  // Tooltips: OpenCut TooltipContent look (bg-popover border px-3 py-1.5 text-sm), shown after a short delay.
  function bindTips() {
    const tip = $('tip'); let timer = 0, cur = null;
    const hide = () => { clearTimeout(timer); tip.classList.add('hidden'); cur = null; };
    document.addEventListener('pointerover', (ev) => {
      const el = ev.target.closest?.('[data-tip]'); if (el === cur) return; hide(); if (!el) return;
      cur = el;
      timer = setTimeout(() => {
        tip.textContent = el.dataset.tip; tip.classList.remove('hidden');
        const r = el.getBoundingClientRect(), tr = tip.getBoundingClientRect();
        if (el.dataset.tipSide === 'right') { tip.style.left = `${r.right + 8}px`; tip.style.top = `${r.top + r.height / 2 - tr.height / 2}px`; }
        else { tip.style.left = `${clamp(r.left + r.width / 2 - tr.width / 2, 4, innerWidth - tr.width - 4)}px`; tip.style.top = `${r.bottom + 6}px`; }
      }, 350);
    });
    document.addEventListener('pointerdown', hide);
  }

  // ------------------------------------------------------------------ popovers
  const popOpen = (id) => !$(id).classList.contains('hidden');
  function setPop(id, on) {
    $(id).classList.toggle('hidden', !on); $(id).classList.toggle('flex', on);
    $('quickBtn').classList.toggle('on', popOpen('quickPop')); $('assetsBtn').classList.toggle('on', popOpen('assetsPop'));
  }
  function openQuick() {
    if (!find()) { const a = activeMain(S.time); if (a) S.sel = { kind: 'main', track: 'main', id: a.id }; }
    setPop('assetsPop', false); setPop('quickPop', true); renderAll();
  }

  // ------------------------------------------------------------------ script (left): one block per shot, its note and subtitles
  const hms = (t) => { t = Math.max(0, Math.round(t)); const p = (v) => String(v).padStart(2, '0'); return `${p(Math.floor(t / 3600))}:${p(Math.floor(t / 60) % 60)}:${p(t % 60)}`; };
  const shotLabel = (i) => `分镜${String(i + 1).padStart(2, '0')}`;
  const textsIn = (e) => S.doc.tracks.overlay.flatMap((tr) => tr.elements.filter((x) => x.startTime >= e.startTime - 1e-3 && x.startTime < e.startTime + e.duration - 1e-3).map((x) => [tr, x]));
  function renderScript() {
    const els = main().elements;
    const left = els.filter(making).length;
    const stat = (icon, t, cls = '') => h('span', { class: cx('flex items-center gap-1 whitespace-nowrap', cls) }, ic(icon, icon === 'spin' ? 'animate-spin' : ''), t);
    const sep = () => h('span', { class: 'bg-border h-3 w-px shrink-0' });
    $('scriptStats').replaceChildren(stat('film', `分镜 ${els.length}`), sep(), stat('clock', `时长 ${total() >= 3600 ? hms(total()) : hms(total()).slice(3)}`),
      ...(left ? [sep(), stat('spin', `已完成 ${els.length - left}/${els.length}`, 'text-foreground')] : []));
    const list = $('scriptList'), keep = list.scrollTop; list.replaceChildren();
    const act = activeMain(S.time);
    if (!els.length) list.append(h('div', { class: 'text-muted-foreground flex flex-col gap-2 px-2 py-6 text-sm leading-relaxed' },
      h('span', { class: 'text-foreground flex items-center gap-2 [&_svg]:size-4' }, ic('spin', 'animate-spin'), '还没有分镜'),
      h('span', {}, 'agent 写好稿子、配好音以后，每一镜会出现在这里，视频也会一镜一镜出来。进度在右边的对话里。')));
    els.forEach((e, i) => {
      const on = e === act, sel = S.sel?.kind === 'main' && S.sel.id === e.id, o = e.origin || {}, m = M(e.mediaId);
      const subs = textsIn(e).map(([tr, x]) => {
        const inp = h('textarea', { rows: 1, class: 'w-full resize-none bg-transparent text-[0.95rem] leading-relaxed text-foreground outline-none [field-sizing:content] placeholder:text-muted-foreground', placeholder: '（空字幕）',
          onclick: (ev) => ev.stopPropagation(), onfocus: () => { S.sel = { kind: 'text', track: tr.id, id: x.id }; seek(x.startTime + 0.001); renderBottom(); renderHeader(); },
          oninput: (ev) => commit(() => { x.text = ev.target.value; }, `txt-${x.id}`, true) });
        inp.value = x.text;
        return h('div', { class: 'flex items-start gap-2' }, h('span', { class: 'text-muted-foreground mt-1.5 flex shrink-0 [&_svg]:size-3.5' }, ic('text')), inp);
      });
      list.append(h('div', { 'data-shot': e.id, class: cx('group mb-1.5 flex cursor-pointer flex-col gap-1.5 rounded-lg border px-3 py-2.5 transition-colors', on ? 'border-foreground/30 bg-accent/60' : sel ? 'border-primary/40' : 'border-transparent hover:bg-accent/40'),
        onclick: () => { S.sel = { kind: 'main', track: 'main', id: e.id }; seek(e.startTime + 0.001); renderAll(); } },
        h('div', { class: 'flex items-center gap-2' },
          h('span', { class: 'bg-accent text-foreground/90 rounded-sm px-1.5 py-0.5 text-xs' }, shotLabel(i)),
          h('span', { class: 'text-muted-foreground text-xs tabular-nums' }, `${short(e.startTime)} – ${short(e.startTime + e.duration)}`),
          m && m.variant && m.variant !== 'result' && variantName(m) ? h('span', { class: 'text-muted-foreground text-xs' }, `· ${variantName(m)}`) : null,
          making(e) ? h('span', { class: cx('ml-auto flex items-center gap-1 rounded-sm px-1.5 py-0.5 text-xs [&_svg]:size-3', e.status === 'failed' ? 'bg-destructive/15 text-destructive' : 'bg-accent text-muted-foreground') },
            ic(ST[e.status][1], ST[e.status][2] ? 'animate-spin' : ''), ST[e.status][0]) : null,
          e.redo ? h('span', { class: cx('bg-caution/15 text-caution rounded-sm px-1.5 py-0.5 text-xs', !making(e) && 'ml-auto') }, '待修改') : null),
        (o.summary || o.note) ? h('p', { class: cx('text-foreground/75 text-sm leading-relaxed', !on && 'line-clamp-3'), title: o.summary && o.note ? o.note : null }, o.summary || o.note) : null,
        e.redo ? h('p', { class: 'text-caution/90 text-xs leading-relaxed' }, `要改：${e.redo.note || '（没写）'}`) : null,
        ...subs,
        h('button', { type: 'button', class: 'text-muted-foreground hover:text-foreground hidden w-fit cursor-pointer items-center gap-1 text-xs group-hover:flex [&_svg]:size-3.5',
          onclick: (ev) => { ev.stopPropagation(); seek(e.startTime + 0.001); addText({ ...PRESETS[1], duration: Math.min(3, e.duration) }, false); } }, ic('plus'), '加字幕')));
    });
    list.scrollTop = keep;
  }
  let lastScriptAct = null;
  function followScript(act) {
    if (act === lastScriptAct) return; lastScriptAct = act;
    for (const b of $('scriptList').children) {
      const on = act && b.dataset.shot === act.id;
      b.classList.toggle('border-foreground/30', on); b.classList.toggle('bg-accent/60', on);
      if (on && !b.classList.contains('border-primary/40')) b.classList.remove('border-transparent'); else if (!on && !b.classList.contains('border-primary/40')) b.classList.add('border-transparent');
      if (on && S.playing) b.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }

  // ------------------------------------------------------------------ storyboard strip (bottom)
  const STRIP = { gap: 4, min: 54 };
  let stripBoxes = [];
  function renderStrip() {
    const inner = $('stripInner'), els = main().elements, H = Math.max(40, $('stripScroll').clientHeight - 24);
    const avail = $('stripScroll').clientWidth - 16 - STRIP.gap * els.length;
    let pps = avail / Math.max(1, total());           // shrink long shots so that short ones keep STRIP.min
    for (let k = 0; k < 6; k++) {
      let fixed = 0, flex = 0;
      for (const e of els) { if (e.duration * pps < STRIP.min) fixed += STRIP.min; else flex += e.duration; }
      if (flex <= 0) break; pps = Math.max(6, (avail - fixed) / flex);
    }
    inner.replaceChildren(); stripBoxes = [];
    let x = 8;
    els.forEach((e, i) => {
      const w = Math.max(STRIP.min, e.duration * pps), m = M(e.mediaId);
      const sel = S.sel?.kind === 'main' && S.sel.id === e.id;
      const card = h('div', { 'data-el': 'main', class: cx('group absolute cursor-pointer overflow-hidden rounded-md bg-muted', sel ? 'ring-2 ring-foreground' : 'ring-1 ring-black/40 hover:ring-foreground/40'),
        style: { left: `${x}px`, top: '12px', width: `${w}px`, height: `${H}px` } });
      const tile = h('div', { class: 'pointer-events-none absolute inset-0 transition-transform duration-300 group-hover:scale-105' });
      Object.assign(tile.style, { backgroundImage: `url("${thumbUrl(e.mediaId)}")`, backgroundSize: 'cover', backgroundPosition: 'center' });
      card.append(...[tile,
        h('div', { class: 'pointer-events-none absolute inset-x-0 bottom-0 h-8 bg-linear-to-t from-black/70 to-transparent' }),
        h('span', { class: 'pointer-events-none absolute bottom-1.5 left-1.5 rounded-sm bg-black/55 px-1.5 text-[0.7rem] leading-5 whitespace-nowrap text-white' }, w < 76 ? String(i + 1).padStart(2, '0') : shotLabel(i)),
        w > 110 ? h('span', { class: 'pointer-events-none absolute right-2 bottom-1.5 text-[0.7rem] leading-5 text-white/90 tabular-nums' }, `00:${String(Math.round(e.duration)).padStart(2, '0')}`) : null,
        making(e) ? h('div', { class: 'pointer-events-none absolute inset-0 flex items-center justify-center bg-black/50' }, statusPill(e, w < 84)) : null,
        e.redo ? h('span', { class: 'bg-caution text-caution-foreground pointer-events-none absolute top-1.5 left-2 rounded-sm px-1.5 text-[0.65rem] leading-4' }, '待修改') : null,
        m && m.variant && m.variant !== 'result' && variantName(m) && !making(e) ? h('span', { class: 'pointer-events-none absolute top-1.5 right-2 rounded-sm bg-black/60 px-1.5 text-[0.65rem] leading-4 text-white/90' }, variantName(m)) : null]
        .filter(Boolean));   // Element.append() would print a null as the text "null"
      card.addEventListener('click', () => { S.sel = { kind: 'main', track: 'main', id: e.id }; seek(e.startTime + 0.001); renderAll(); });
      card.addEventListener('dblclick', () => openQuick());
      inner.append(card); stripBoxes.push({ e, x, w });
      x += w + STRIP.gap;
    });
    inner.style.width = `${x + 8}px`;
    inner.append(h('div', { id: 'stripHead', class: 'pointer-events-none absolute top-1 bottom-1 z-10 w-0.5 -translate-x-1/2 rounded-full bg-white shadow-[0_0_0_1px_rgba(0,0,0,.4)]' },
      h('div', { class: 'absolute -top-0.5 left-1/2 size-2.5 -translate-x-1/2 rounded-full bg-white' })));
    stripHead();
  }
  function stripX(t) {
    for (const b of stripBoxes) if (t < b.e.startTime + b.e.duration - 1e-6) return b.x + clamp((t - b.e.startTime) / b.e.duration, 0, 1) * b.w;
    const b = stripBoxes[stripBoxes.length - 1]; return b ? b.x + b.w : 0;
  }
  function stripHead() {
    const hd = $('stripHead'); if (!hd) return;
    const x = stripX(S.time); hd.style.left = `${x}px`;
    if (S.playing) { const sc = $('stripScroll'); if (x > sc.scrollLeft + sc.clientWidth - 40 || x < sc.scrollLeft) sc.scrollLeft = x - 80; }
  }
  const view = () => localStorage.getItem('vf-view') || 'strip';
  function setView(v) {
    localStorage.setItem('vf-view', v);
    $('stripView').classList.toggle('hidden', v !== 'strip'); $('stripView').classList.toggle('flex', v === 'strip');
    $('tracksView').classList.toggle('hidden', v !== 'tracks'); $('tracksView').classList.toggle('flex', v === 'tracks');
    $('viewStrip').classList.toggle('on', v === 'strip'); $('viewTracks').classList.toggle('on', v === 'tracks');
    setBottom(+localStorage.getItem(`vf-bh-${v}`) || (v === 'tracks' ? 260 : 128), false);
    renderBottom();
  }
  function setBottom(px, keep = true) { document.documentElement.style.setProperty('--bh', `${px}px`); if (keep) localStorage.setItem(`vf-bh-${view()}`, px); }
  function renderBottom() { if (view() === 'tracks') renderTimeline(); else renderStrip(); }

  // ------------------------------------------------------------------ agent chat (right)
  const C = { data: { messages: [], cards: {} }, chips: [], pollTimer: 0, shown: '', atBottom: true,
    drafts: {}, extra: {}, note: {}, noteOpen: {} };   // per card: values being chosen, uploaded choices, change note
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  function md(text) {   // a small Markdown subset: paragraphs, lists, **bold**, `code`, [label](link)
    const inline = (t) => esc(t).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b class="font-semibold">$1</b>')
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m0, a, u) => `<span class="underline decoration-dotted underline-offset-2" title="${u}">${a}</span>`);
    const out = []; let list = null;
    for (const line of String(text).split('\n')) {
      const li = line.match(/^\s*(?:[-*]|\d+[.)])\s+(.*)$/);
      if (li) { if (!list) { list = /^\s*\d/.test(line) ? 'ol' : 'ul'; out.push(`<${list}>`); } out.push(`<li>${inline(li[1])}</li>`); continue; }
      if (list) { out.push(`</${list}>`); list = null; }
      if (line.trim()) out.push(`<p>${inline(line)}</p>`);
    }
    if (list) out.push(`</${list}>`);
    return out.join('');
  }
  const cmdText = (c) => String(c || '').replace(/^\/bin\/(?:ba)?sh -lc '?/, '').replace(/'$/, '');
  function stepRow(it) {
    const running = it.status === 'in_progress', bad = it.exit_code != null && it.exit_code !== 0 || it.status === 'failed';
    let label, detail = '';
    if (it.type === 'command_execution') { label = cmdText(it.command); detail = it.aggregated_output || ''; }
    else if (it.type === 'file_change') label = `修改 ${(it.changes || []).map((c) => c.path.split('/').pop()).join('、')}`;
    else if (it.type === 'web_search') label = `搜索 ${it.query || ''}`;
    else if (it.type === 'todo_list') { label = '计划'; detail = (it.items || []).map((x) => `${x.completed ? '✓' : '·'} ${x.text}`).join('\n'); }
    else if (it.type === 'mcp_tool_call') label = `${it.server || ''} ${it.tool || ''}`;
    else label = it.type;
    const row = h('div', { class: 'group/step flex flex-col' });
    const head = h('button', { type: 'button', class: 'text-muted-foreground hover:text-foreground flex min-w-0 cursor-pointer items-center gap-2 text-left text-xs [&_svg]:size-3.5 [&_svg]:shrink-0' },
      ic(running ? 'spin' : bad ? 'alert' : it.type === 'file_change' ? 'file' : 'cmd', running ? 'animate-spin' : bad ? 'text-destructive' : ''),
      h('span', { class: 'truncate font-mono' }, label));
    row.append(head);
    if (detail) {
      const pre = h('pre', { class: 'bg-accent/50 text-muted-foreground mt-1.5 hidden max-h-48 overflow-auto rounded-md p-2 font-mono text-[0.7rem] leading-snug whitespace-pre-wrap' }, detail);
      head.addEventListener('click', () => pre.classList.toggle('hidden')); row.append(pre);
    }
    return row;
  }
  // ------------------------------------------------------------------ decision cards (card.py)
  const fileUrl = (p) => `/file/${String(p).split('/').map(encodeURIComponent).join('/')}`;
  const CARD_STATUS = { open: ['待确认', 'bg-primary/15 text-primary'], confirmed: ['已确认', 'bg-constructive/15 text-constructive'],
    changes: ['要改', 'bg-caution/15 text-caution'], superseded: ['已过期', 'bg-accent text-muted-foreground'] };
  function cardDefaults(card) {
    const v = {};
    for (const sec of card.sections || []) if (['cast', 'shots', 'choices', 'options'].includes(sec.type)) {
      v[sec.id] = {}; for (const it of sec.items) v[sec.id][it.id] = it.value;
    } else if (sec.type === 'storyboard' && sec.edit) v[sec.id] = {};   // the user's edits by shot (card.py board_edits)
    return v;
  }
  // how many shots the user changed on a card's editable storyboards (a line, deleted, merged, a picture note)
  const boardEdits = (card, vals) => (card.sections || []).filter((s) => s.type === 'storyboard' && s.edit)
    .reduce((n, s) => n + Object.values(vals[s.id] || {}).filter((e) => e && Object.keys(e).length).length, 0);
  function lightbox(src, caption = '') {
    const box = h('div', { class: 'fixed inset-0 z-50 flex cursor-zoom-out flex-col items-center justify-center gap-3 bg-black/85 p-8', onclick: () => box.remove() },
      h('img', { src, class: 'max-h-[85vh] max-w-[92vw] rounded-md object-contain' }), caption ? h('p', { class: 'text-sm text-white/80' }, caption) : null);
    document.body.append(box);
  }
  const shotThumb = (it) => (it.shot && M(`${it.shot}.source`) ? thumbUrl(`${it.shot}.source`) : it.shot && M(`${it.shot}.result`) ? thumbUrl(`${it.shot}.result`) : it.image ? fileUrl(it.image) : '');
  const sw = (on, onclick, disabled) => h('button', { type: 'button', role: 'switch', 'aria-checked': on ? 'true' : 'false', disabled,
    class: cx('relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full transition-colors disabled:cursor-default', on ? 'bg-primary' : 'bg-accent'), onclick },
    h('span', { class: cx('absolute top-0.5 left-0.5 size-4 rounded-full bg-white shadow transition-transform', on && 'translate-x-4') }));
  function rerenderCard(id) {
    const old = document.querySelector(`[data-card="${id}"]`), c = C.data.cards?.[id];
    if (old && c) old.replaceWith(renderCard(c));
  }
  function renderCard(card) {
    if (!card) return null;
    if (card.status === 'superseded') return h('div', { 'data-card': card.id, class: 'text-muted-foreground flex items-center gap-2 rounded-lg border border-dashed px-3 py-2 text-xs' },
      ic('file'), `「${card.title}」已过期`, card.supersededBy ? `，换成了新的卡片` : '');
    const open = card.status === 'open', id = card.id;
    const vals = open ? (C.drafts[id] ||= cardDefaults(card)) : (card.decision?.values || cardDefaults(card));
    const set = (sid, iid, v) => { if (!open) return; vals[sid][iid] = v; rerenderCard(id); };
    const ASKED = { open: ['待回答', CARD_STATUS.open[1]], confirmed: ['已回答', CARD_STATUS.confirmed[1]] };   // a one-question card (card.py ask)
    const [stLabel, stCls] = (card.kind === 'ask' && ASKED[card.status]) || CARD_STATUS[card.status] || [card.status, ''];
    const root = h('div', { 'data-card': id, class: cx('bg-background flex flex-col overflow-hidden rounded-xl border text-sm', open && 'border-primary/40 shadow-[0_0_0_3px_rgba(37,103,236,.08)]') });
    root.append(h('div', { class: 'flex flex-col gap-1.5 border-b px-3.5 py-3' },
      h('div', { class: 'flex items-center gap-2' }, h('span', { class: 'font-medium' }, card.title),
        h('span', { class: cx('ml-auto rounded-sm px-1.5 py-0.5 text-xs', stCls) }, stLabel)),
      card.intro ? h('p', { class: 'text-muted-foreground text-[0.82rem] leading-relaxed' }, card.intro) : null));
    const head = (sec, right) => h('div', { class: 'mb-2 flex items-start gap-2' },
      h('div', { class: 'flex min-w-0 flex-col gap-0.5' }, h('span', { class: 'text-muted-foreground text-xs font-medium' }, sec.title || ''),
        sec.hint ? h('span', { class: 'text-muted-foreground/70 text-[0.7rem]' }, sec.hint) : null),
      right ? h('div', { class: 'ml-auto flex shrink-0 items-center gap-1 text-xs whitespace-nowrap' }, right) : null);
    const onEdit = [];      // what follows the user's edits on an editable storyboard without drawing the card again
    const edited = () => onEdit.forEach((f) => f());
    for (const sec of card.sections || []) {
      const box = h('div', { class: 'border-b px-3.5 py-3 last:border-b-0' });
      const v = vals[sec.id] || {};
      if (sec.type === 'text') box.append(...[sec.title ? head(sec) : null, h('p', { class: 'text-foreground/85 text-[0.82rem] leading-relaxed whitespace-pre-wrap' }, sec.text)].filter(Boolean));
      else if (sec.type === 'facts') box.append(head(sec), h('div', { class: 'grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 text-[0.82rem]' },
        ...sec.items.flatMap((it) => [h('span', { class: 'text-muted-foreground whitespace-nowrap' }, it.label), h('span', { class: 'text-foreground/90' }, String(it.value))])));
      else if (sec.type === 'gallery') box.append(head(sec), h('div', { class: cx('grid gap-2', sec.items.length > 1 ? 'grid-cols-2' : 'grid-cols-1') },
        ...sec.items.map((it) => h('button', { type: 'button', class: 'group flex cursor-zoom-in flex-col gap-1 text-left', onclick: () => lightbox(fileUrl(it.image), it.caption) },
          h('img', { src: fileUrl(it.image), loading: 'lazy', class: 'bg-muted aspect-video w-full rounded-md object-cover ring-1 ring-black/30 transition group-hover:brightness-110' }),
          it.caption ? h('span', { class: 'text-muted-foreground text-xs leading-snug' }, it.caption) : null))));
      else if (sec.type === 'ask') {
        // one question (card.py ask): a click on an answer is the decision, sent as the user's message; or they write one
        const busy = !!C.data.running, picked = card.decision?.values?.[sec.id] || {};
        const send = (choice, text) => { C.drafts[id] = { [sec.id]: { choice, text } }; decideCard(card, { id: 'confirm' }); };
        box.append(h('div', { class: 'flex flex-col overflow-hidden rounded-md border' }, ...(sec.options || []).map((o) => {
          const on = picked.choice === o.id;
          return h('button', { type: 'button', disabled: !open || busy,
            class: cx('flex items-start gap-2.5 border-b px-2.5 py-2 text-left last:border-b-0 disabled:cursor-default', on ? 'bg-primary/10' : open && !busy && 'hover:bg-accent/60', !open && !on && 'opacity-45'),
            onclick: () => send(o.id, '') },
            h('span', { class: cx('mt-0.5 size-3.5 shrink-0 rounded-full border-2', on ? 'border-primary bg-primary shadow-[inset_0_0_0_2px_var(--background)]' : 'border-muted-foreground/50') }),
            h('span', { class: 'flex min-w-0 flex-col gap-0.5' }, h('span', { class: cx('text-[0.82rem]', on && 'font-medium') }, o.label),
              o.text ? h('span', { class: 'text-muted-foreground text-xs leading-snug' }, o.text) : null));
        })));
        if (open && sec.free !== false) {
          const ta = h('textarea', { rows: 1, placeholder: '都不是？写下你想要的', class: 'bg-accent/40 placeholder:text-muted-foreground w-full resize-none rounded-md border px-2.5 py-1.5 text-[0.82rem] outline-none focus:border-primary/60',
            oninput: (ev) => { C.note[id] = ev.target.value; },
            onkeydown: (ev) => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); if (!busy && ta.value.trim()) send(null, ta.value.trim()); } } });
          ta.value = C.note[id] || '';
          box.append(h('div', { class: 'mt-2 flex items-end gap-2' }, ta, btn('outline', 'sm', { disabled: busy, onclick: () => (ta.value.trim() ? send(null, ta.value.trim()) : toast('先写一下', true)) }, '发送')));
        } else if (picked.text) box.append(h('p', { class: 'text-foreground/85 mt-2 text-[0.82rem] leading-relaxed' }, `“${picked.text}”`));
        if (open && busy) box.append(h('p', { class: 'text-muted-foreground mt-2 text-xs' }, 'agent 说完才能点'));
      }
      else if (sec.type === 'cast') {
        box.append(head(sec));
        for (const it of sec.items) {
          const choices = [...it.choices, ...((C.extra[id] || {})[it.id] || [])];
          const pick = choices.find((c) => c.id === v[it.id]) || choices[0];
          const pic = (src, cls = 'size-16') => src ? h('img', { src: fileUrl(src), class: cx('bg-muted shrink-0 cursor-zoom-in rounded-lg object-cover ring-1 ring-black/30', cls), onclick: () => lightbox(fileUrl(src)) })
            : h('div', { class: cx('bg-muted shrink-0 rounded-lg', cls) });
          const row = h('div', { class: 'mb-3 flex flex-col gap-2 last:mb-0' },
            h('div', { class: 'flex items-center gap-2.5' }, pic(it.original),
              h('span', { class: 'text-muted-foreground flex [&_svg]:size-4' }, ic('right')), pic(pick?.image),
              h('div', { class: 'flex min-w-0 flex-col gap-0.5' }, h('span', { class: 'text-foreground font-medium' }, it.label || it.id),
                h('span', { class: 'text-muted-foreground truncate text-xs' }, `→ ${pick?.label || ''}`))));
          if (open && (choices.length > 1 || it.upload)) {
            const strip = h('div', { class: 'flex flex-wrap items-center gap-1.5 pl-[4.6rem]' },
              ...choices.map((c) => h('button', { type: 'button', title: c.label, onclick: () => set(sec.id, it.id, c.id),
                class: cx('size-10 cursor-pointer overflow-hidden rounded-md ring-offset-1 ring-offset-background', c.id === pick?.id ? 'ring-primary ring-2' : 'ring-1 ring-black/30 opacity-70 hover:opacity-100') },
                h('img', { src: fileUrl(c.image), class: 'size-full object-cover' }))));
            if (it.upload) strip.append(h('button', { type: 'button', title: '上传一张照片', class: 'text-muted-foreground hover:text-foreground hover:border-foreground/40 flex size-10 cursor-pointer items-center justify-center rounded-md border border-dashed [&_svg]:size-4',
              onclick: () => cardUpload(id, sec.id, it.id) }, ic('plus')));
            row.append(strip);
          }
          box.append(row);
        }
      } else if (sec.type === 'storyboard' && sec.edit) {
        // an editable plan (card.py board_edits): per shot its line in place, 删掉, 和下一镜合并, a note for its picture
        const all = C.extra[`${id}:${sec.id}:all`], shown = all ? sec.items : sec.items.slice(0, 8);
        const ed = vals[sec.id] ||= {};
        const tidy = (iid) => { if (ed[iid] && !Object.keys(ed[iid]).length) delete ed[iid]; };
        const tog = (iid, k) => { const e = (ed[iid] ||= {}); if (e[k]) delete e[k]; else e[k] = true;
          if (k === 'drop' && e.drop) { delete e.merge; delete e.line; delete e.picture; } tidy(iid); rerenderCard(id); };
        const count = h('span', { class: 'text-muted-foreground' });
        const recount = () => { const n = boardEdits(card, vals); count.textContent = n ? `改了 ${n} 镜 · 共 ${sec.items.length} 镜` : `${sec.items.length} 镜`;
          count.className = n ? 'text-caution' : 'text-muted-foreground'; };
        recount(); onEdit.push(recount);
        box.append(head({ ...sec, hint: open ? '直接改台词；删掉、和下一镜合并、换图在每镜右上角' : sec.hint }, [count]));
        const chip = (label, on, onclick) => h('button', { type: 'button', class: cx('seg-btn h-5 px-1.5 text-[0.7rem]', on && 'on'), onclick }, label);
        const mark = (text) => h('span', { class: 'bg-caution/15 text-caution rounded-sm px-1 text-[0.62rem]' }, text);
        const row = (it) => {
          const k = sec.items.indexOf(it), e = ed[it.id] || {}, last = k === sec.items.length - 1;
          const intoPrev = k > 0 && (ed[sec.items[k - 1].id] || {}).merge, pk = `${id}:pic:${it.id}`, picOpen = C.extra[pk] || e.picture;
          let line;
          if (open && !e.drop) {
            line = h('textarea', { rows: 2, class: cx('sb-line bg-accent/40 w-full resize-none rounded-md border px-2 py-1 text-xs leading-snug outline-none focus:border-primary/60', 'line' in e && 'sb-changed'),
              oninput: (ev) => { const x = (ed[it.id] ||= {}), v = ev.target.value;
                if (v.trim() === String(it.text || '').trim()) delete x.line; else x.line = v;
                ev.target.classList.toggle('sb-changed', 'line' in x); tidy(it.id); edited(); } });
            line.value = e.line ?? it.text ?? '';
          } else line = h('span', { class: 'sb-line text-foreground/90 text-xs leading-snug' }, e.line ?? it.text ?? '（无台词）');
          let pic = null;
          if (picOpen && !e.drop) {
            if (open) {
              pic = h('input', { type: 'text', placeholder: '画面要怎么改？比如：换一张图，要夜景', class: 'bg-background placeholder:text-muted-foreground w-full rounded-md border px-2 py-1 text-xs outline-none focus:border-primary/60',
                oninput: (ev) => { const x = (ed[it.id] ||= {}), v = ev.target.value.trim(); if (v) x.picture = ev.target.value; else delete x.picture; tidy(it.id); edited(); } });
              pic.value = e.picture || '';
              if (C.extra[pk] === 'focus') { C.extra[pk] = true; setTimeout(() => pic.focus(), 0); }
            } else pic = h('span', { class: 'text-caution text-[0.7rem] leading-snug' }, `画面：${e.picture}`);
          }
          return h('div', { class: cx('sb-row flex items-start gap-2.5 border-b py-2 last:border-b-0', e.drop && 'sb-drop') },
            h('button', { type: 'button', class: 'sb-thumb group shrink-0 cursor-zoom-in', onclick: () => lightbox(fileUrl(it.image), `${it.label}　${e.line ?? it.text ?? ''}`) },
              h('img', { src: fileUrl(it.image), loading: 'lazy', class: 'bg-muted aspect-video w-full rounded-md object-cover ring-1 ring-black/30 transition group-hover:brightness-110' })),
            h('div', { class: 'flex min-w-0 flex-1 flex-col gap-1' },
              h('div', { class: 'flex flex-wrap items-center gap-1' },
                h('span', { class: 'text-muted-foreground mr-1 text-[0.7rem] tabular-nums' }, it.label || it.id),
                intoPrev && !e.drop ? mark('并入上一镜') : null, e.drop ? mark('删掉') : null, !open && 'line' in e ? mark('改了台词') : null,
                open ? h('div', { class: 'ml-auto flex shrink-0 items-center gap-1' },
                  chip(e.drop ? '恢复' : '删掉', !!e.drop, () => tog(it.id, 'drop')),
                  !last && !e.drop ? chip('合并下一镜', !!e.merge, () => tog(it.id, 'merge')) : null,
                  !e.drop ? chip('换图', !!picOpen, () => { if (picOpen) { delete (ed[it.id] || {}).picture; tidy(it.id); C.extra[pk] = false; } else C.extra[pk] = 'focus'; rerenderCard(id); }) : null) : null),
              line,
              !open && 'line' in e ? h('span', { class: 'text-muted-foreground text-[0.7rem] leading-snug' }, `原来：${it.text || ''}`) : null,
              it.brief && !e.drop ? h('span', { class: 'text-muted-foreground text-[0.7rem] leading-snug' }, it.brief) : null,
              pic,
              e.merge && !e.drop ? h('span', { class: 'text-caution text-[0.7rem]' }, '↓ 和下一镜合成一镜，用这一镜的画面') : null));
        };
        box.append(h('div', { class: 'flex flex-col' }, ...shown.map(row)));
        if (sec.items.length > 8) box.append(h('button', { type: 'button', class: 'seg-btn mt-2 h-6 w-full text-xs',
          onclick: () => { C.extra[`${id}:${sec.id}:all`] = !all; rerenderCard(id); } }, all ? '收起' : `展开全部 ${sec.items.length} 镜`));
      } else if (sec.type === 'storyboard') {
        // the plan's shots: still, number and time, the line, what it shows; long boards open on demand
        const all = C.extra[`${id}:${sec.id}:all`], shown = all ? sec.items : sec.items.slice(0, 8);
        box.append(head(sec, [h('span', { class: 'text-muted-foreground' }, `${sec.items.length} 镜`)]));
        box.append(h('div', { class: 'grid grid-cols-2 gap-3' }, ...shown.map((it) => h('div', { class: 'flex min-w-0 flex-col gap-1' },
          h('button', { type: 'button', class: 'group cursor-zoom-in', onclick: () => lightbox(fileUrl(it.image), `${it.label}　${it.text || ''}`) },
            h('img', { src: fileUrl(it.image), loading: 'lazy', class: 'bg-muted aspect-video w-full rounded-md object-cover ring-1 ring-black/30 transition group-hover:brightness-110' })),
          h('span', { class: 'text-muted-foreground text-[0.7rem] tabular-nums' }, it.label || it.id),
          it.text ? h('span', { class: 'text-foreground/90 text-xs leading-snug' }, it.text) : null,
          it.brief ? h('span', { class: 'text-muted-foreground text-[0.7rem] leading-snug' }, it.brief) : null))));
        if (sec.items.length > 8) box.append(h('button', { type: 'button', class: 'seg-btn mt-2 h-6 w-full text-xs',
          onclick: () => { C.extra[`${id}:${sec.id}:all`] = !all; rerenderCard(id); } }, all ? '收起' : `展开全部 ${sec.items.length} 镜`));
      } else if (sec.type === 'shots') {
        const opts = sec.options || [], count = {};
        for (const it of sec.items) count[v[it.id]] = (count[v[it.id]] || 0) + 1;
        const right = [h('span', { class: 'text-muted-foreground mr-1' }, opts.filter((o) => count[o.id]).map((o) => `${o.short || o.label} ${count[o.id]}`).join(' · '))];
        if (open && opts.length === 2) right.push(...opts.map((o) => h('button', { type: 'button', class: 'seg-btn h-5 px-1.5 text-xs', onclick: () => { for (const it of sec.items) vals[sec.id][it.id] = o.id; rerenderCard(id); } }, `全${o.short || o.label}`)));
        box.append(head(sec, right));
        box.append(h('div', { class: 'grid grid-cols-4 gap-1.5' }, ...sec.items.map((it) => {
          const k = opts.findIndex((o) => o.id === v[it.id]), first = k <= 0, src = shotThumb(it);
          return h('button', { type: 'button', title: `${it.label || it.id}${it.text ? ` · ${it.text}` : ''}${open ? '\n点一下切换' : ''}`,
            onclick: () => open && set(sec.id, it.id, opts[(k + 1) % opts.length].id),
            class: cx('group bg-muted relative aspect-video overflow-hidden rounded-md text-left', open ? 'cursor-pointer' : 'cursor-default', first ? 'ring-1 ring-black/30' : 'ring-caution/70 ring-1') },
            src ? h('img', { src, loading: 'lazy', class: cx('absolute inset-0 size-full object-cover transition', !first && 'opacity-35 grayscale') }) : null,
            h('span', { class: 'absolute bottom-0.5 left-1 text-[0.62rem] leading-4 text-white drop-shadow-[0_1px_1px_rgba(0,0,0,.9)]' }, (it.label || it.id).replace(/^分镜/, '')),
            !first ? h('span', { class: 'bg-caution text-caution-foreground absolute top-0.5 right-0.5 rounded-sm px-1 text-[0.58rem] leading-3.5' }, opts[k]?.label || v[it.id]) : null);
        })));
        const notes = sec.items.filter((it) => it.text && v[it.id] !== opts[0]?.id);
        if (notes.length) box.append(h('div', { class: 'text-muted-foreground mt-2 flex flex-col gap-0.5 text-xs' }, ...notes.map((it) => h('span', {}, `${it.label}：${it.text}`))));
      } else if (sec.type === 'choices') {
        box.append(head(sec));
        for (const it of sec.items) {
          const opts = it.options || sec.options || [];
          box.append(h('div', { class: 'mb-2.5 flex items-center gap-2.5 last:mb-0' },
            it.image ? h('img', { src: fileUrl(it.image), class: 'bg-muted size-11 shrink-0 cursor-zoom-in rounded-md object-cover', onclick: () => lightbox(fileUrl(it.image), it.label) }) : null,
            h('div', { class: 'flex min-w-0 flex-1 flex-col' }, h('span', {}, it.label || it.id), it.text ? h('span', { class: 'text-muted-foreground text-xs' }, it.text) : null),
            h('div', { class: 'bg-background flex shrink-0 rounded-md border p-0.5' }, ...opts.map((o) => h('button', { type: 'button', disabled: !open,
              class: cx('seg-btn h-6 px-2 text-xs disabled:cursor-default', v[it.id] === o.id && 'on'), onclick: () => set(sec.id, it.id, o.id) }, o.label)))));
        }
      } else if (sec.type === 'options') {
        box.append(head(sec));
        for (const it of sec.items) {
          const label = h('div', { class: 'flex min-w-0 flex-1 flex-col' }, h('span', {}, it.label || it.id), it.hint ? h('span', { class: 'text-muted-foreground text-xs' }, it.hint) : null);
          if (it.kind === 'toggle') box.append(h('div', { class: 'mb-2.5 flex items-center gap-3 last:mb-0' }, label, sw(!!v[it.id], () => set(sec.id, it.id, !v[it.id]), !open)));
          else if (it.kind === 'select' && ((it.options || []).length > 3 || (it.options || []).some((o) => o.text || o.disabled))) {
            // a long or described choice (e.g. the video model, from card.py models): one row per option
            const opts = it.options || [];
            const list = h('div', { class: 'flex flex-col overflow-hidden rounded-md border' }, ...opts.map((o) => {
              const on = v[it.id] === o.id, off = !!o.disabled;
              return h('button', { type: 'button', disabled: !open || off, title: off ? o.text : '',
                class: cx('flex items-start gap-2.5 border-b px-2.5 py-2 text-left last:border-b-0 disabled:cursor-default', on ? 'bg-primary/10' : open && !off && 'hover:bg-accent/60', off && 'opacity-45'),
                onclick: () => set(sec.id, it.id, o.id) },
                h('span', { class: cx('mt-0.5 size-3.5 shrink-0 rounded-full border-2', on ? 'border-primary bg-primary shadow-[inset_0_0_0_2px_var(--background)]' : 'border-muted-foreground/50') }),
                h('span', { class: 'flex min-w-0 flex-col gap-0.5' }, h('span', { class: cx('text-[0.82rem]', on && 'font-medium') }, o.label),
                  o.text ? h('span', { class: 'text-muted-foreground text-xs leading-snug' }, o.text) : null));
            }));
            const changed = it.replan && open && v[it.id] !== it.value;
            box.append(h('div', { class: 'mb-2.5 flex flex-col gap-1.5 last:mb-0' }, label, list,
              changed ? h('p', { class: 'text-caution text-xs leading-snug' }, '换了之后，agent 会先按新的重新规划和报价，再给你一张新卡片，确认后才开始生成。') : null));
          }
          else if (it.kind === 'select') box.append(h('div', { class: 'mb-2.5 flex items-center gap-3 last:mb-0' }, label,
            h('div', { class: 'flex shrink-0 flex-wrap justify-end rounded-md border p-0.5' }, ...(it.options || []).map((o) => h('button', { type: 'button', disabled: !open || !!o.disabled,
              class: cx('seg-btn h-6 px-2 text-xs disabled:cursor-default', v[it.id] === o.id && 'on'), onclick: () => set(sec.id, it.id, o.id) }, o.label)))));
          else {
            const ta = h('textarea', { rows: 2, disabled: !open, placeholder: it.hint || '', class: 'bg-accent/40 placeholder:text-muted-foreground w-full resize-none rounded-md border px-2.5 py-1.5 text-[0.82rem] outline-none focus:border-primary/60 disabled:opacity-80',
              oninput: (ev) => { vals[sec.id][it.id] = ev.target.value; } });
            ta.value = v[it.id] || '';
            box.append(h('div', { class: 'mb-2.5 flex flex-col gap-1.5 last:mb-0' }, h('span', {}, it.label || it.id), ta));
          }
        }
      }
      root.append(box);
    }
    // actions, or what was decided
    if (open && card.kind !== 'ask') {      // a question is answered by its own buttons
      const foot = h('div', { class: 'bg-accent/30 flex flex-col gap-2 border-t px-3.5 py-3' });
      if (C.noteOpen[id]) {
        const ta = h('textarea', { rows: 2, placeholder: '哪里要改？', class: 'bg-background placeholder:text-muted-foreground w-full resize-none rounded-md border px-2.5 py-1.5 text-[0.82rem] outline-none focus:border-primary/60',
          oninput: (ev) => { C.note[id] = ev.target.value; } });
        ta.value = C.note[id] || ''; foot.append(ta); setTimeout(() => ta.focus(), 0);
      }
      const busy = !!C.data.running;
      // with edits on an editable storyboard, 开始制作 waits: the edits go first (按修改重出规划, an action with `edits`)
      const board = (card.sections || []).some((x) => x.type === 'storyboard' && x.edit);
      const hint = h('span', { class: 'text-caution mr-auto text-xs' });
      const acts = (card.actions || []).slice().reverse().map((a) => [a, btn(a.primary || a.edits ? 'primary' : 'outline', 'sm', { disabled: busy,
        onclick: () => (a.note && !C.noteOpen[id] ? (C.noteOpen[id] = true, rerenderCard(id)) : decideCard(card, a)) }, a.primary ? ic('check') : null, a.label)]);
      const gate = () => { const n = board ? boardEdits(card, vals) : 0;
        for (const [a, b] of acts) { if (a.edits) b.style.display = n ? '' : 'none'; b.disabled = busy || (a.id === 'confirm' && n > 0); }
        hint.textContent = n && !busy ? `改了 ${n} 镜` : ''; };
      gate(); onEdit.push(gate);
      foot.append(h('div', { class: 'flex flex-wrap items-center justify-end gap-2' },
        busy ? h('span', { class: 'text-muted-foreground mr-auto text-xs' }, 'agent 说完才能点') : hint,
        ...acts.map(([, b]) => b)));
      root.append(foot);
    } else if (card.decision) {
      const d = card.decision;
      root.append(h('div', { class: 'text-muted-foreground flex flex-col gap-1 border-t px-3.5 py-2.5 text-xs' },
        h('span', { class: 'flex items-center gap-1.5 [&_svg]:size-3.5' }, ic(d.action === 'confirm' ? 'ok' : 'edit'),
          `${d.label} · ${String(d.at || '').slice(5, 16).replace('T', ' ')}${d.by === 'chat' ? ' · 在对话里回复的' : ''}`),
        d.note ? h('span', { class: 'text-foreground/80' }, `“${d.note}”`) : null));
    }
    return root;
  }
  async function decideCard(card, action) {
    const note = (C.note[card.id] || '').trim();
    if (action.note && action.id !== 'confirm' && !note) return toast('先写一下哪里要改', true);
    const r = await fetch(`/api/cards/${encodeURIComponent(card.id)}`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: action.id, values: C.drafts[card.id] || cardDefaults(card), note, revision: card.revision }) });
    const j = await r.json();
    if (!r.ok) return toast(j.error || '没能提交', true);
    delete C.drafts[card.id]; delete C.note[card.id]; delete C.noteOpen[card.id];
    C.data.cards[card.id] = j.card; C.shown = ''; pollChat();
  }
  function cardUpload(id, sid, iid) {
    const inp = h('input', { type: 'file', accept: 'image/*', class: 'hidden' });
    inp.onchange = () => {
      const f = inp.files[0]; if (!f) return;
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `/api/upload?name=${encodeURIComponent(f.name)}`);
      xhr.onload = () => {
        let j = {}; try { j = JSON.parse(xhr.responseText); } catch (_) { /* not json */ }
        if (xhr.status !== 200) return toast(`上传失败：${j.error || xhr.status}`, true);
        S.uploads[j.id] = j.media;
        ((C.extra[id] ||= {})[iid] ||= []).push({ id: j.media.path, label: j.media.label || f.name, image: j.media.path, uploaded: true });
        (C.drafts[id] ||= cardDefaults(C.data.cards[id]))[sid][iid] = j.media.path;
        rerenderCard(id);
      };
      toast(`上传 ${f.name}…`); xhr.send(f);
    };
    document.body.append(inp); inp.click(); setTimeout(() => inp.remove(), 60000);
  }

  function renderChat() {
    const d = C.data, list = $('chatList'), sc = $('chatScroll');
    const sig = JSON.stringify([d.messages.length, d.running, d.messages[d.messages.length - 1],
      Object.values(d.cards || {}).map((c) => [c.id, c.status, c.revision])]);
    if (sig === C.shown) return; C.shown = sig;
    const stick = sc.scrollHeight - sc.scrollTop - sc.clientHeight < 60;
    list.replaceChildren();
    if (!d.messages.length) list.append(h('div', { class: 'text-muted-foreground flex flex-col gap-2 pt-6 text-sm leading-relaxed' },
      h('p', { class: 'text-foreground font-medium' }, '有什么想改的，直接告诉我。'),
      h('p', {}, kind().hints),
      h('p', {}, '先在左边或下面点中一个分镜，或者点视频上方的"标记修改"，我就知道你说的是哪一镜。')));
    const placed = new Set(d.messages.flatMap((m) => (m.items || []).filter((it) => it.type === 'card').map((it) => it.card)));
    const loose = Object.values(d.cards || {}).filter((c) => !placed.has(c.id)).sort((a, b) => (a.created || 0) - (b.created || 0));
    const flush = (until) => { while (loose.length && (loose[0].created || 0) <= until) list.append(renderCard(loose.shift())); };
    for (const m of d.messages) {
      flush(m.at || 0);
      if (m.role === 'user') {
        list.append(h('div', { class: 'flex flex-col items-end gap-1' },
          m.context ? h('span', { class: 'text-muted-foreground max-w-[90%] truncate text-[0.7rem]' }, m.context) : null,
          h('div', { class: 'chat-user bg-accent max-w-[90%] rounded-2xl rounded-tr-sm px-3.5 py-2 text-sm leading-relaxed whitespace-pre-wrap' }, m.text)));
        continue;
      }
      const box = h('div', { class: 'flex flex-col gap-2.5' });
      let steps = null;
      for (const it of m.items || []) {
        if (it.type === 'card') { steps = null; const cd = renderCard(d.cards?.[it.card]); if (cd) box.append(cd); continue; }
        if (it.type === 'agent_message') { steps = null; const p = h('div', { class: 'chat-md text-[0.9rem] leading-relaxed' }); p.innerHTML = md(it.text || ''); box.append(p); }
        else { if (!steps) { steps = h('div', { class: 'border-border flex flex-col gap-1.5 border-l-2 pl-3' }); box.append(steps); } steps.append(stepRow(it)); }
      }
      if (m.status === 'running') box.append(h('div', { class: 'text-muted-foreground flex items-center gap-2 text-xs [&_svg]:size-3.5' }, ic('spin', 'animate-spin'), '正在处理…'));
      if (m.error) box.append(h('div', { class: 'text-destructive bg-destructive/10 rounded-md px-3 py-2 text-xs' }, m.error));
      if (m.status === 'stopped') box.append(h('div', { class: 'text-muted-foreground text-xs' }, '已停止'));
      if (m.synced?.length) box.append(h('div', { class: 'bg-secondary text-secondary-foreground border-secondary-border rounded-md border px-3 py-2 text-xs leading-relaxed' }, h('div', { class: 'mb-0.5 font-medium' }, '已更新到时间轴'), ...m.synced.map((x) => h('div', {}, x))));
      if (m.usage) box.append(h('div', { class: 'text-muted-foreground flex items-center gap-3 text-[0.7rem] tabular-nums' },
        `本次消耗 输入 ${fmtTok(m.usage.input_tokens)}（缓存 ${fmtTok(m.usage.cached_input_tokens)}）· 输出 ${fmtTok(m.usage.output_tokens)} tokens`,
        m.finished ? h('span', {}, `用时 ${Math.round(m.finished - m.at)} 秒`) : null));
      list.append(box);
    }
    flush(Infinity);    // cards made outside a chat turn (e.g. by the agent in a terminal), in time order
    $('chatStop').classList.toggle('hidden', !d.running); $('chatStop').classList.toggle('inline-flex', !!d.running);
    $('chatState').textContent = d.running ? '· 工作中' : '';
    $('sendBtn').disabled = !!d.running;
    if (stick || d.running) sc.scrollTop = sc.scrollHeight;
  }
  const fmtTok = (n) => (n == null ? '—' : n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : `${n}`);
  async function pollChat() {
    clearTimeout(C.pollTimer);
    try {
      const d = await (await fetch('/api/chat')).json();
      const was = C.data.running; C.data = d; renderChat();
      if (d.revision != null && d.revision > S.base && !S.saving) await reloadDoc(was && !d.running);
    } catch (_) { /* server restarting */ }
    C.pollTimer = setTimeout(pollChat, C.data.running ? 1500 : 5000);
  }
  async function reloadDoc(fromAgent) {
    if (S.dirty) { if (await save()) return; }
    const doc = await (await fetch('/api/project')).json();
    if (doc.revision <= S.base) return;
    S.doc = doc; S.base = doc.revision; S.conflict = false; S.history = []; S.future = [];
    relayout(); if (!find()) S.sel = null; renderAll(); setSave('已保存');
    if (fromAgent) toast('agent 的改动已同步到时间轴');
  }
  function renderChips() {
    $('chips').replaceChildren(...C.chips.map((c, i) => h('span', { class: cx('inline-flex h-6 items-center gap-1 rounded-md border px-2 text-xs [&_svg]:size-3', c.mark ? 'border-caution/40 bg-caution/10 text-caution' : 'bg-background/60') },
      c.mark ? ic('mark') : c.kind === 'file' ? ic('attach') : ic('film'), c.label,
      h('button', { type: 'button', class: 'ml-0.5 cursor-pointer opacity-60 hover:opacity-100', onclick: () => { C.chips.splice(i, 1); renderChips(); } }, ic('x')))));
  }
  function shotChip(e, mark) {
    const i = main().elements.indexOf(e);
    C.chips = C.chips.filter((c) => c.kind !== 'shot');
    C.chips.unshift({ kind: 'shot', id: e.id, mark, label: `${mark ? '修改 ' : ''}${shotLabel(i)} ${short(e.startTime)}–${short(e.startTime + e.duration)}` });
    renderChips();
  }
  function markShot() {
    const e = (S.sel?.kind === 'main' && find()) || activeMain(S.time); if (!e) return;
    S.sel = { kind: 'main', track: 'main', id: e.id }; renderAll();
    shotChip(e, true);
    const ta = $('chatInput'); ta.placeholder = `${shotLabel(main().elements.indexOf(e))} 哪里要改？比如：${kind().redo}`; ta.focus();
  }
  // Where the user is, sent with their message as one bracketed line, so "这里换张图" or "12 秒那张" lands on the
  // right shot: the playhead and the shot under it (id, time, line), the shot or text they selected, the chips.
  function editorContext() {
    const act = activeMain(S.time), els = main().elements;
    const secs = (t) => `${(Math.round(t * 10) / 10).toFixed(1)} 秒`;
    const cut = (x, n) => { const l = String(x || '').replace(/\s+/g, ' ').trim(); return l.length > n ? `${l.slice(0, n)}…` : l; };
    const where = (e) => { const l = cut(e.origin?.line || e.origin?.summary, 28);
      return `${shotLabel(els.indexOf(e))}（${e.origin?.shot || e.id}，${secs(e.startTime)}–${secs(e.startTime + e.duration)}）${l ? `「${l}」` : ''}`; };
    const parts = [`播放头 ${secs(S.time)}，在 ${act ? where(act) : '—'}`];
    const sel = S.sel && find();
    if (sel && S.sel.kind === 'main') parts.push(sel === act ? '选中的就是这一镜' : `选中 ${where(sel)}`);
    else if (sel && S.sel.kind === 'text') parts.push(`选中文字「${cut(sel.text, 20)}」（${secs(sel.startTime)}–${secs(sel.startTime + sel.duration)}）`);
    for (const c of C.chips) {
      if (c.kind === 'shot') { const e = els.find((x) => x.id === c.id); if (e && !(e === sel && !c.mark)) parts.push(`${c.mark ? '要修改' : '说的是'} ${where(e)}，当前用 ${e.mediaId}`); }
      else if (c.kind === 'file') parts.push(`附件 ${c.path}`);
    }
    return cut(parts.join('；'), 480);
  }
  async function sendChat() {
    const ta = $('chatInput'), text = ta.value.trim();
    if (!text || C.data.running) return;
    $('sendBtn').disabled = true;
    const mark = C.chips.find((c) => c.kind === 'shot' && c.mark);
    if (mark) { const e = main().elements.find((x) => x.id === mark.id); if (e) commit(() => { e.redo = { note: text, status: 'requested', requestedAt: new Date().toISOString(), from: e.mediaId }; }); }
    clearTimeout(S.saveTimer);
    if (S.dirty && !(await save())) { $('sendBtn').disabled = false; return toast('先保存成功才能发给 agent', true); }
    const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, context: editorContext() }) });
    const j = await r.json();
    if (!r.ok) { $('sendBtn').disabled = false; return toast(j.error || '发送失败', true); }
    ta.value = ''; ta.placeholder = '输入你的任何想法'; C.chips = []; renderChips();
    C.shown = ''; pollChat();
  }
  function attach(files) {
    for (const f of files) {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `/api/upload?name=${encodeURIComponent(f.name)}`);
      xhr.onload = () => {
        let j = {}; try { j = JSON.parse(xhr.responseText); } catch (_) { /* not json */ }
        if (xhr.status !== 200) return toast(`上传失败：${j.error || xhr.status}`, true);
        S.uploads[j.id] = j.media; C.chips.push({ kind: 'file', path: j.media.path, label: j.media.label }); renderChips(); renderAssets();
      };
      toast(`上传 ${f.name}…`); xhr.send(f);
    }
  }

  // ------------------------------------------------------------------ wiring
  function renderHeader() {
    const pn = $('projName'); if (document.activeElement !== pn) pn.value = S.doc.name || '';
    $('undoBtn').disabled = !S.history.length; $('redoBtn').disabled = !S.future.length;
    const e = find(); $('tlRedo').disabled = !(S.sel?.kind === 'main' && e); $('tlDup').disabled = !e; $('tlDelete').disabled = !e;
  }
  function renderAll() { renderHeader(); pruneMedia(); renderBottom(); renderScript(); lastScriptAct = null; renderProps(); renderAssets(); }
  function stepSeg(dir) {
    const els = main().elements, act = activeMain(S.time), i = els.indexOf(act);
    const j = clamp(dir > 0 ? i + 1 : (S.time - act.startTime > 0.2 ? i : i - 1), 0, els.length - 1);
    seek(els[j].startTime + 0.001);
  }
  function setZoom(z) { S.zoom = clamp(z, 1, 16); const zi = $('zoom'); zi.value = S.zoom; zi.style.setProperty('--p', `${((S.zoom - 1) / 15) * 100}%`); if (view() === 'tracks') renderTimeline(); }
  function bind() {
    for (const el of document.querySelectorAll('[data-icon]')) el.replaceChildren(ic(el.dataset.icon));
    $('playBtn').onclick = () => (S.playing ? pause() : play());
    $('prevBtn').onclick = () => stepSeg(-1); $('nextBtn').onclick = () => stepSeg(1);
    $('undoBtn').onclick = undo; $('redoBtn').onclick = redo;
    $('exportBtn').onclick = doExport;
    $('tlSplit').onclick = splitAtPlayhead; $('tlDup').onclick = duplicateSel; $('tlDelete').onclick = removeSel;
    $('tlAddText').onclick = () => addText();
    $('tlRedo').onclick = markShot; $('markBtn').onclick = markShot;
    $('quickBtn').onclick = () => (popOpen('quickPop') ? setPop('quickPop', false) : openQuick());
    $('quickClose').onclick = () => setPop('quickPop', false);
    $('assetsBtn').onclick = () => { const on = !popOpen('assetsPop'); setPop('quickPop', false); setPop('assetsPop', on); };
    $('assetsClose').onclick = () => setPop('assetsPop', false);
    $('viewStrip').onclick = () => setView('strip'); $('viewTracks').onclick = () => setView('tracks');
    $('scriptCollapse').onclick = () => { $('scriptPanel').classList.add('hidden'); $('scriptOpen').classList.remove('hidden'); localStorage.setItem('vf-script', '0'); };
    $('scriptOpen').onclick = () => { $('scriptPanel').classList.remove('hidden'); $('scriptOpen').classList.add('hidden'); localStorage.setItem('vf-script', '1'); };
    if (localStorage.getItem('vf-script') === '0') $('scriptCollapse').onclick();
    $('fullBtn').onclick = () => $('stage').requestFullscreen?.();
    $('uploadInput').onchange = (ev) => { upload(ev.target.files); ev.target.value = ''; };
    $('attachBtn').onclick = () => $('attachInput').click();
    $('attachInput').onchange = (ev) => { attach([...ev.target.files]); ev.target.value = ''; };
    $('sendBtn').onclick = sendChat;
    $('chatStop').onclick = async () => { await fetch('/api/chat/stop', { method: 'POST' }); pollChat(); };
    const ta = $('chatInput');
    ta.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); sendChat(); } });
    const pn = $('projName');
    pn.onclick = () => { if (!pn.readOnly) return; pn.readOnly = false; pn.select(); };
    pn.onblur = () => { pn.readOnly = true; const v = pn.value.trim(); if (v && v !== S.doc.name) commit(() => { S.doc.name = v; }); else pn.value = S.doc.name; };
    pn.onkeydown = (ev) => { if (ev.key === 'Enter') pn.blur(); else if (ev.key === 'Escape') { pn.value = S.doc.name; pn.blur(); } };
    $('zoom').oninput = (ev) => setZoom(+ev.target.value); setZoom(1);
    $('zoomIn').onclick = () => setZoom(S.zoom * 1.4); $('zoomOut').onclick = () => setZoom(S.zoom / 1.4);
    $('ruler').addEventListener('pointerdown', (ev) => { seek(xToTime(ev)); scrub(ev); });
    $('playKnob').addEventListener('pointerdown', scrub);
    const scrubAt = (e) => { const r = $('scrub').getBoundingClientRect(); seek(clamp((e.clientX - r.left) / r.width, 0, 1) * total()); };
    $('scrub').addEventListener('pointerdown', (ev) => {
      ev.preventDefault(); scrubAt(ev);
      const up = () => { window.removeEventListener('pointermove', scrubAt); window.removeEventListener('pointerup', up); };
      window.addEventListener('pointermove', scrubAt); window.addEventListener('pointerup', up);
    });
    $('tlScroll').addEventListener('scroll', () => { $('tlHeadRows').style.transform = `translateY(${-$('tlScroll').scrollTop}px)`; });
    $('tlScroll').addEventListener('wheel', (ev) => { if (ev.ctrlKey || ev.metaKey) { ev.preventDefault(); setZoom(S.zoom * (ev.deltaY < 0 ? 1.15 : 1 / 1.15)); } }, { passive: false });
    $('stripScroll').addEventListener('wheel', (ev) => { if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX)) { ev.preventDefault(); $('stripScroll').scrollLeft += ev.deltaY; } }, { passive: false });
    for (const el of [$('assetsPanel'), $('composer')]) {
      el.addEventListener('dragover', (ev) => { ev.preventDefault(); el.classList.add('border-primary'); });
      el.addEventListener('dragleave', () => el.classList.remove('border-primary'));
    }
    $('assetsPanel').addEventListener('drop', (ev) => { ev.preventDefault(); $('assetsPanel').classList.remove('border-primary'); if (ev.dataTransfer.files.length) upload(ev.dataTransfer.files); });
    $('composer').addEventListener('drop', (ev) => { ev.preventDefault(); $('composer').classList.remove('border-primary'); if (ev.dataTransfer.files.length) attach([...ev.dataTransfer.files]); });
    document.addEventListener('pointerdown', (ev) => { if (!$('modal').contains(ev.target) && !$('exportBtn').contains(ev.target)) showPop(false); });
    // bottom height
    $('hResize').addEventListener('pointerdown', (ev) => {
      ev.preventDefault();
      const mv = (e) => { setBottom(Math.round(clamp(window.innerHeight - e.clientY - 2, 96, window.innerHeight - 320))); renderBottom(); };
      const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); };
      window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);
    });
    bindTips();
    new ResizeObserver(() => fitCanvas()).observe($('stage'));
    window.addEventListener('resize', () => renderBottom());
    window.addEventListener('keydown', (ev) => {
      const tag = (ev.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
      const mod = ev.ctrlKey || ev.metaKey, k = ev.key.toLowerCase();
      if (ev.code === 'Space') { ev.preventDefault(); S.playing ? pause() : play(); }
      else if (mod && k === 'z') { ev.preventDefault(); ev.shiftKey ? redo() : undo(); }
      else if (mod && k === 'y') { ev.preventDefault(); redo(); }
      else if (mod && k === 'd') { ev.preventDefault(); duplicateSel(); }
      else if (!mod && k === 's') { ev.preventDefault(); splitAtPlayhead(); }
      else if (!mod && k === 't') { ev.preventDefault(); addText(); }
      else if (ev.key === 'Delete' || ev.key === 'Backspace') { ev.preventDefault(); removeSel(); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); seek(S.time - (ev.shiftKey ? 1 : frame())); }
      else if (ev.key === 'ArrowRight') { ev.preventDefault(); seek(S.time + (ev.shiftKey ? 1 : frame())); }
      else if (ev.key === 'Escape') { S.sel = null; showPop(false); setPop('quickPop', false); setPop('assetsPop', false); renderAll(); }
    });
  }
  function scrub(ev) {
    ev.preventDefault();
    const mv = (e) => seek(xToTime(e));
    const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); };
    window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);
  }

  async function start() {
    try {
      const [doc, ups] = await Promise.all([fetch('/api/project').then((r) => r.json()), fetch('/api/uploads').then((r) => r.json())]);
      S.doc = doc; S.base = doc.revision; S.uploads = ups || {};
      document.title = `${doc.name} · ViralFactory`;
      relayout(); bind(); setupCanvas(); setPlayIcon(); setView(view()); renderAll(); setSave('已保存');
      renderChips(); pollChat();
      requestAnimationFrame(tick);
    } catch (e) { document.body.innerHTML = `<p style="padding:20px">打不开工程：${e.message}</p>`; console.error(e); }
  }
  start();
})();
