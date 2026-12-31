#!/usr/bin/env node
// Render an HTML page that can draw any moment into an MP4, frame by frame.
//
//   node render.cjs PAGE.html OUT.mp4 --duration S [--width 1080] [--height 1920] [--fps 30]
//                   [--data DATA.json] [--still T --jpg OUT.jpg]
//   node render.cjs --batch LIST.json [--width W --height H]   many stills, one browser
//   --words FILE [--cues OUT.json] [--sheet OUT.jpg]: the words of the shot the page is a clip for (scripts/clips.py
//     draws it): the page asks cue('…'), and what it marks data-cue is measured against its word (wordClock, below)
//   --qa FILE (a video or a still): the text on the page measured (qaMeasure, below) into FILE
//
// The page defines window.renderAt(t) (t in seconds), which sets the whole picture for
// that moment and returns nothing or a promise. It is a pure function of t: no timers,
// no CSS animations, no Date.now(). If the page sets window.__ready (a promise), it is
// awaited first (fonts, pictures). DATA.json is given to the page as window.__DATA__
// before its scripts run. Each frame is a screenshot piped into ffmpeg (H.264, yuv420p).
// --still renders one frame at time T to a JPG instead (for looking).
// DATA.json "lead" (seconds): the video starts that far into the page's time, so its first frame is already
// settled (a film's first shot: frame 0 is the cover a feed shows, not a fade-in).
//
// Chrome: $VF_CHROME, else the first of the usual places that exists.
'use strict';
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const puppeteer = require('puppeteer-core');

function args() {
  const a = process.argv.slice(2), o = { _: [] };
  for (let i = 0; i < a.length; i++) {
    if (a[i].startsWith('--')) o[a[i].slice(2)] = a[i + 1] && !a[i + 1].startsWith('--') ? a[++i] : true;
    else o._.push(a[i]);
  }
  return o;
}

function chrome() {
  // VF_CHROME first, then the usual places on Linux, macOS and Windows, then any browser
  // that Playwright or Puppeteer downloaded into their caches.
  const home = process.env.HOME || process.env.USERPROFILE || '';
  const local = process.env.LOCALAPPDATA || '';
  const pf = [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], local].filter(Boolean);
  const c = [process.env.VF_CHROME];
  if (process.platform === 'win32') {
    for (const b of pf) c.push(path.join(b, 'Google/Chrome/Application/chrome.exe'), path.join(b, 'Microsoft/Edge/Application/msedge.exe'));
  } else if (process.platform === 'darwin') {
    c.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge');
  } else {
    c.push('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
      '/snap/bin/chromium', '/usr/bin/microsoft-edge');
  }
  const names = new Set(['chrome', 'chrome.exe', 'Chromium', 'Google Chrome for Testing']);
  const walk = (dir, depth) => {
    if (depth < 0 || !fs.existsSync(dir)) return [];
    const out = [];
    for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => b.name.localeCompare(a.name))) {
      const p = path.join(dir, e.name);
      if (e.isFile() && names.has(e.name)) out.push(p);
      else if (e.isDirectory()) out.push(...walk(p, depth - 1));
    }
    return out;
  };
  for (const cache of [path.join(home, '.cache/ms-playwright'), path.join(home, 'Library/Caches/ms-playwright'),
    path.join(local, 'ms-playwright'), path.join(home, '.cache/puppeteer/chrome')]) c.push(...walk(cache, 6));
  const hit = c.filter(Boolean).find((p) => fs.existsSync(p) && fs.statSync(p).isFile());
  if (!hit) throw new Error('no Chrome, Chromium or Edge found; install one, or set VF_CHROME to its program file');
  return hit;
}

// Text QA (--qa FILE; `qa` in a batch item): every piece of text on the page at a moment, where it is, and what a
// viewer would see wrong with it: cut by the box it sits in, covered by a picture or a filled box drawn over it, or
// running into another text. It only reads the layout (no style is set, nothing moves), so the frame is the same
// pixel for pixel; it runs on a shot's last frame, after that frame is saved. The caller judges the frame's edges
// and where the subtitles will go.
function qaMeasure() {
  const W = innerWidth, H = innerHeight, k = Math.min(W, H) / 1080;
  const seen = new Map();
  const opac = (e) => {
    if (seen.has(e)) return seen.get(e);
    let o = 1;
    for (let n = e; n && n.nodeType === 1; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility === 'hidden') { o = 0; break; }
      o *= +cs.opacity;
      if (o < 0.05) break;
    }
    seen.set(e, o);
    return o;
  };
  const name = (e) => {
    const c = typeof e.className === 'string' ? e.className.trim() : (e.className && e.className.baseVal) || '';
    return e.tagName.toLowerCase() + (c ? '.' + c.split(/\s+/).join('.') : '');
  };
  const holderOf = (e) => {
    const svgText = e.closest && e.closest('text');
    if (svgText && svgText.namespaceURI === 'http://www.w3.org/2000/svg') return svgText;
    let h = e;
    while (h.parentElement && h.parentElement !== document.body && getComputedStyle(h).display === 'inline') h = h.parentElement;
    return h;
  };
  // the pieces of text: their holder (the nearest block around them) and the boxes of their lines
  const groups = new Map();
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t = tw.nextNode(); t; t = tw.nextNode()) {
    if (!t.nodeValue.trim() || !t.parentElement || t.parentElement.closest('script,style,title')) continue;
    const r = document.createRange();
    r.selectNodeContents(t);
    // a line's box holds its leading too: keep the band its letters fill (0.8 em around the middle, scaled as drawn)
    const pe = t.parentElement, fs = parseFloat(getComputedStyle(pe).fontSize) || 0;
    const sc = pe.offsetHeight ? pe.getBoundingClientRect().height / pe.offsetHeight : 1;
    const rects = [...r.getClientRects()].filter((q) => q.width > 1 && q.height > 1).map((q) => {
      const half = Math.min(q.height / 2, 0.4 * fs * sc || q.height / 2), mid = q.top + q.height / 2;
      return { left: q.left, right: q.right, width: q.width, top: mid - half, bottom: mid + half, height: 2 * half };
    });
    if (!rects.length || opac(pe) < 0.5) continue;
    const h = holderOf(t.parentElement);
    if (!groups.has(h)) groups.set(h, []);
    groups.get(h).push(...rects);
  }
  const texts = [...groups.entries()].map(([h, rects]) => ({ h, rects,
    box: [Math.min(...rects.map((q) => q.left)), Math.min(...rects.map((q) => q.top)),
      Math.max(...rects.map((q) => q.right)), Math.max(...rects.map((q) => q.bottom))] }));
  const fullFrame = (q) => q.width >= W * 0.95 && q.height >= H * 0.95;
  const filled = (e) => {
    if (/^(img|video|canvas|image)$/i.test(e.tagName)) return true;
    if (e.namespaceURI === 'http://www.w3.org/2000/svg') {
      if (!/^(rect|path|circle|ellipse|polygon)$/i.test(e.tagName)) return false;
      const f = getComputedStyle(e).fill;
      return f && f !== 'none' && !/rgba\([^)]*,\s*0(\.0+)?\)$/.test(f);
    }
    const cs = getComputedStyle(e);
    const m = /rgba?\(([^)]+)\)/.exec(cs.backgroundColor || '');
    const alpha = m ? (m[1].split(',')[3] === undefined ? 1 : +m[1].split(',')[3]) : 0;
    return alpha >= 0.6 || /url\(/.test(cs.backgroundImage || '');   // a shade (a gradient, a veil) is not a cover
  };
  const out = [];
  texts.forEach((x, i) => {
    const { h, rects, box } = x;
    const f = { text: (h.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40), cls: name(h),
      box: box.map((v) => Math.round(v)) };
    // cut: a box around it that hides what overflows it (the frame itself is the caller's)
    for (let a = h; a && a !== document.body && a.nodeType === 1; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (!/(hidden|clip)/.test(cs.overflowX + cs.overflowY)) continue;
      const ar = a.getBoundingClientRect();
      if (fullFrame(ar)) continue;
      const tol = 2 + 2 * k;
      const over = { left: ar.left - box[0], right: box[2] - ar.right, top: ar.top - box[1], bottom: box[3] - ar.bottom };
      const side = Object.keys(over).filter((s) => over[s] > tol && /hidden|clip/.test(/left|right/.test(s) ? cs.overflowX : cs.overflowY));
      if (side.length) { f.cut = { by: name(a), sides: side, px: Math.round(Math.max(...side.map((s) => over[s]))) }; break; }
    }
    // covered: something filled drawn over the middle of its lines (a picture, a box, a sticker)
    let pts = 0, hit = 0, by = '';
    for (const q of rects) {
      for (const fx of [0.25, 0.5, 0.75]) {
        const px = q.left + q.width * fx, py = q.top + q.height / 2;
        if (px < 0 || py < 0 || px >= W || py >= H) continue;
        const stack = document.elementsFromPoint(px, py);
        const at = stack.findIndex((e) => e === h || h.contains(e) || e.contains(h));
        if (at < 0) continue;
        pts++;
        const top = stack.slice(0, at).find((e) => opac(e) >= 0.5 && !fullFrame(e.getBoundingClientRect()) && filled(e));
        if (top) { hit++; by = by || name(top); }
      }
    }
    if (pts && hit >= 2 && hit / pts >= 0.34) f.covered = { by, share: +(hit / pts).toFixed(2) };
    // overlap: its lines run into another text's lines
    for (let j = i + 1; j < texts.length; j++) {
      const y = texts[j];
      if (y.h.contains(h) || h.contains(y.h)) continue;
      const same = (y.h.textContent || '').trim() === (h.textContent || '').trim();
      let worst = 0;
      for (const a of rects) for (const b of y.rects) {
        const iw = Math.min(a.right, b.right) - Math.max(a.left, b.left), ih = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (iw > 0 && ih > 0) worst = Math.max(worst, (iw * ih) / Math.min(a.width * a.height, b.width * b.height));
      }
      if (worst > 0.2 && !(same && worst > 0.8)) (f.over ||= []).push({ text: (y.h.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40), share: +worst.toFixed(2) });
    }
    out.push(f);
  });
  return { w: W, h: H, texts: out, ...(window.__cues ? { cues: window.__cues() } : {}) };      // cues: when each text bound to a word is really seen
}

// --words FILE: a page drawn for one shot of a film, timed by what its line says (scripts/clips.py, which explains it
// to the one who writes the page). Put into the page before its scripts run; find() in clips.py looks a phrase up in
// the same way.
function wordClock(C) {
  const asked = [], letters = (x) => Array.from(String(x).toLowerCase()).filter((c) => /[\p{L}\p{N}]/u.test(c));
  const digit = (c) => c !== undefined && /\p{Nd}/u.test(c);
  window.shotSeconds = C.seconds;
  for (const f of C.fonts || []) document.fonts.add(new FontFace(f.name, `url("${f.url}")`, f.more));      // the library's faces, by name
  window.cue = (phrase) => {
    const later = /\s*([+-]\d*\.?\d+)s$/.exec(String(phrase)), plain = later ? String(phrase).slice(0, later.index) : String(phrase);
    const [w, n] = plain.split('#'), want = letters(w), nth = /^\d+$/.test(n || '') ? +n : 1;
    for (const list of want.length ? ['chars', 'form'] : []) {
      const rows = C[list];
      for (let i = 0, seen = 0; i + want.length <= rows.length; i++) {
        const end = i + want.length;
        if (!rows[i][2] || want.some((c, j) => rows[i + j][0] !== c)) continue;
        if ((digit(want[0]) && i && digit(rows[i - 1][0])) || (digit(want[want.length - 1]) && end < rows.length && digit(rows[end][0]))) continue;
        if (++seen === nth) {
          const t = later ? Math.max(0, +(rows[i][1] + +later[1]).toFixed(3)) : rows[i][1];
          if (!asked.some((a) => a.w === String(phrase))) asked.push({ w: String(phrase), list, i, t });
          return t;
        }
      }
    }
    throw new Error(`the line does not say “${phrase}”: ${C.line}`);
  };
  const things = () => (things.all ||= [...document.querySelectorAll('[data-cue]')].map((e) => ({ e, w: e.dataset.cue, t: window.cue(e.dataset.cue), rows: [] })));
  const smooth = (x) => { const p = Math.min(1, Math.max(0, x)); return p * p * (3 - 2 * p); };
  window.__clip = {
    ready: () => { if (!window.renderAt && document.querySelector('[data-cue][data-in]')) window.renderAt = () => {}; return things().length; },
    // what is marked data-in comes in by itself, half visible on its word
    enter: (t) => things().forEach(({ e, t: at }) => {
      const how = e.dataset.in;
      if (how === undefined) return;
      const p = smooth((t - at) / 0.3 + 0.5), html = e instanceof HTMLElement;
      e.style.opacity = p;
      if (html && how === 'pop') e.style.scale = String(0.6 + 0.4 * p + 0.18 * Math.sin(Math.PI * Math.min(1, Math.max(0, (t - at) / 0.35))));
      if (html && how === 'rise') e.style.translate = `0 ${(1 - p) * 0.5}em`;
    }),
    look: () => things().forEach((x) => {
      let o = 1;
      for (let n = x.e; n && n.nodeType === 1 && o > 0.02; n = n.parentElement) {
        const cs = getComputedStyle(n);
        o = cs.display === 'none' || (n === x.e && cs.visibility === 'hidden') ? 0 : o * +cs.opacity;
      }
      const r = x.e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      x.rows.push([o, cx < 0 || cy < 0 || cx > innerWidth || cy > innerHeight ? 0 : Math.max(r.width, r.height)]);
    }),
    // the frame each marked thing is first half visible in: half its opacity, half its size, inside the picture
    done: (fps) => {
      const cues = asked.map((a) => ({ ...a }));
      things().forEach((x) => {
        const big = Math.max(...x.rows.map((r) => r[1]), 1), k = x.rows.findIndex((r) => r[0] >= 0.5 && r[1] >= big / 2);
        const c = cues.find((a) => a.w === x.w), seen = k < 0 ? null : +(k / fps).toFixed(3);
        if (c && x.rows.length && (c.seen === undefined || seen === null || (c.seen !== null && Math.abs(seen - c.t) > Math.abs(c.seen - c.t)))) c.seen = seen;
      });
      return cues.sort((a, b) => a.t - b.t);
    },
  };
}

// The share of pixels that differ between two frames of the same moment (a page must draw a moment the same each time).
async function differs(browser, a, b) {
  if (a.equals(b)) return 0;
  const p = await browser.newPage();
  const share = await p.evaluate(async (x, y) => {
    const px = async (u) => {
      const i = new Image(); i.src = 'data:image/jpeg;base64,' + u; await i.decode();
      const c = new OffscreenCanvas(i.width, i.height), g = c.getContext('2d'); g.drawImage(i, 0, 0);
      return g.getImageData(0, 0, i.width, i.height).data;
    };
    const m = await px(x), n = await px(y); let k = 0;
    for (let i = 0; i < m.length; i += 4) if (Math.abs(m[i] - n[i]) + Math.abs(m[i + 1] - n[i + 1]) + Math.abs(m[i + 2] - n[i + 2]) > 48) k++;
    return k / (m.length / 4);
  }, a.toString('base64'), b.toString('base64'));
  await p.close();
  return share;
}

// The moments to look at: each word's picture just before it is said and just after, side by side, on one JPG.
async function wordSheet(browser, p, moment, shot, cues, last, out) {
  const cells = [];
  for (const c of cues.slice(0, 8)) {
    const pair = [];
    for (const t of [Math.max(0, c.t - 0.2), Math.min(last, c.t + 0.25)]) { await moment(t); pair.push({ t, src: 'data:image/jpeg;base64,' + Buffer.from(await shot()).toString('base64') }); }
    cells.push({ w: c.w, at: c.t, pair });
  }
  if (!cells.length) return;
  const q = await browser.newPage();
  await q.setViewport({ width: 1720, height: 400 });
  await q.setContent('<body style="margin:0;background:#fff;font:600 20px sans-serif;display:flex;flex-wrap:wrap;gap:16px;padding:16px;width:1688px"></body>');
  await q.evaluate(async (cs) => {
    for (const c of cs) {
      const d = document.createElement('div');
      d.innerHTML = '<div style="padding:4px 0"></div><div style="display:flex;gap:4px"></div>';
      d.firstChild.textContent = `“${c.w}” ${c.at.toFixed(2)} s`;
      for (const x of c.pair) {
        const f = document.createElement('div'); f.innerHTML = '<img style="max-height:480px;max-width:410px;display:block;border:1px solid #bbb"><div style="font:15px sans-serif"></div>';
        f.firstChild.src = x.src; f.lastChild.textContent = x.t.toFixed(2) + ' s'; d.lastChild.append(f);
      }
      document.body.append(d);
    }
    await Promise.all([...document.images].map((i) => i.decode()));
  }, cells);
  fs.writeFileSync(out, await q.screenshot({ type: 'jpeg', quality: 86, fullPage: true }));
  await q.close();
}

// --batch LIST.json: many stills with one browser. LIST is [{page, jpg, t?, data?, width?, height?, full?, qa?}]:
// each page is opened with its data, drawn at t (when given) and saved; `full` saves the whole page
// (a page without renderAt, such as a storyboard sheet); `qa` (a file) gets the text measured at t (qaMeasure).
// Prints {done, errors} as JSON.
async function batch(browser, list, W, H) {
  const errors = [];
  let next = 0;
  const one = async () => {
    while (next < list.length) {
      const it = list[next++];
      const w = +(it.width || W), h = +(it.height || H);
      const p = await browser.newPage();
      await p.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
      p.on('pageerror', (e) => errors.push(`${path.basename(it.jpg || it.qa || it.page)}: ${e.message}`));
      if (it.data) await p.evaluateOnNewDocument((d) => { window.__DATA__ = d; }, it.data);
      await p.goto('file://' + path.resolve(it.page), { waitUntil: 'load' });
      await p.evaluate(async () => { await document.fonts.ready; if (window.__ready) await window.__ready; });
      if (it.t !== undefined && it.t !== null) await p.evaluate((t) => window.renderAt(t), +it.t);
      if (it.jpg) {
        const buf = it.full ? await p.screenshot({ type: 'jpeg', quality: 90, fullPage: true })
          : await p.screenshot({ type: 'jpeg', quality: 90, clip: { x: 0, y: 0, width: w, height: h } });
        fs.writeFileSync(it.jpg, buf);
      }
      if (it.qa) fs.writeFileSync(it.qa, JSON.stringify({ moments: [{ t: +it.t || 0, ...(await p.evaluate(qaMeasure)) }] }));
      await p.close();
    }
  };
  await Promise.all(Array.from({ length: Math.min(2, list.length) }, one));
  return errors;
}

(async () => {
  const o = args();
  const [page, out] = o._;
  if (!o.batch && (!page || (!out && !o.still))) throw new Error('usage: render.cjs PAGE.html OUT.mp4 --duration S [--width W --height H --fps F --data D]');
  const W = +(o.width || 1080), H = +(o.height || 1920), fps = +(o.fps || 30);
  const data = o.data ? JSON.parse(fs.readFileSync(o.data, 'utf8')) : null;
  const browser = await puppeteer.launch({ executablePath: chrome(), headless: true, protocolTimeout: 600000,
    args: ['--no-sandbox', '--allow-file-access-from-files', '--font-render-hinting=none', '--hide-scrollbars'],
    defaultViewport: { width: W, height: H, deviceScaleFactor: 1 } });
  if (o.batch) {
    const list = JSON.parse(fs.readFileSync(o.batch, 'utf8'));
    const errors = await batch(browser, list, W, H);
    await browser.close();
    console.log(JSON.stringify({ done: list.length, errors }));
    return;
  }
  const p = await browser.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  p.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  if (data) await p.evaluateOnNewDocument((d) => { window.__DATA__ = d; }, data);
  const words = o.words ? JSON.parse(fs.readFileSync(o.words, 'utf8')) : null;
  if (words) {
    await p.evaluateOnNewDocument(wordClock, words);
    // such a page is drawn again by itself when the voice changes: it draws from the project's files alone, never the network
    await p.setRequestInterception(true);
    p.on('request', (r) => {
      if (/^(file|data|blob|about):/.test(r.url())) return r.continue();
      errors.push(`it loads ${r.url().slice(0, 120)}: a clip uses files of the project only`);
      return r.abort();
    });
  }
  await p.goto('file://' + path.resolve(page), { waitUntil: 'load' });
  await p.evaluate(async () => { await document.fonts.ready; if (window.__ready) await window.__ready; });
  if (words && !errors.length) await p.evaluate(() => window.__clip.ready());
  const has = await p.evaluate(() => typeof window.renderAt === 'function');
  if (!has) throw new Error('the page has no window.renderAt(t)' + (errors.length ? ': ' + errors.join('; ') : ''));
  const shot = () => p.screenshot({ type: 'jpeg', quality: 94, clip: { x: 0, y: 0, width: W, height: H }, optimizeForSpeed: true });
  const moment = (t, look) => (words ? p.evaluate(async (t, look) => { await window.renderAt(t); window.__clip.enter(t); if (document.body.offsetWidth) await document.fonts.ready; if (look) window.__clip.look(); }, t, !!look)
    : p.evaluate((t) => window.renderAt(t), t));

  if (o.still !== undefined) {
    await moment(+o.still);
    fs.writeFileSync(o.jpg || out, await shot());
    if (o.qa) fs.writeFileSync(o.qa, JSON.stringify({ moments: [{ t: +o.still, ...(await p.evaluate(qaMeasure)) }] }));
    await browser.close();
    if (o.cues) fs.writeFileSync(o.cues, JSON.stringify({ cues: [], errors }));
    if (errors.length) console.error('page errors:\n  ' + errors.join('\n  '));
    return;
  }
  const dur = +o.duration;
  if (!(dur > 0)) throw new Error('--duration must be a positive number of seconds');
  const n = Math.max(1, Math.round(dur * fps));
  const tmp = out + '.part.mp4';
  const ff = spawn(process.env.VF_FFMPEG || 'ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(fps),
    // a few encoder threads: the default (~1.5 per core) spends its time in the kernel on a loaded machine
    '-threads', process.env.VF_FFMPEG_THREADS || '4', '-movflags', '+faststart', tmp],
  { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg exit ' + c)))));
  const t0 = Date.now();
  const lead = data && +data.lead > 0 ? +data.lead : 0;
  // the text is measured (--qa) as the shot settles, on its last frame, after that frame is saved
  const qaAt = o.qa ? new Set([n - 1]) : new Set(), moments = [];
  const kept = new Map([[0, null], [Math.floor(n * 0.6), null]]);      // two frames drawn again at the end (below)
  for (let i = 0; i < n; i++) {
    await moment(i / fps + lead, words);
    const buf = await shot();
    if (words && kept.has(i)) kept.set(i, Buffer.from(buf));
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (qaAt.has(i)) moments.push({ t: +(i / fps).toFixed(3), ...(await p.evaluate(qaMeasure)) });
  }
  ff.stdin.end();
  await done;
  fs.renameSync(tmp, out);
  if (o.qa) fs.writeFileSync(o.qa, JSON.stringify({ moments }));
  if (words) {      // drawn again from the end: a page that keeps something from frame to frame shows here
    let impure = false;
    for (const [i, was] of [...kept].reverse()) {
      await moment(i / fps + lead);
      impure ||= (await differs(browser, was, Buffer.from(await shot()))) > 0.002;
    }
    const cues = await p.evaluate((f) => window.__clip.done(f), fps);
    if (o.sheet) await wordSheet(browser, p, moment, shot, cues, (n - 1) / fps, o.sheet);
    if (o.cues) fs.writeFileSync(o.cues, JSON.stringify({ cues, impure, errors }));
  }
  await browser.close();
  const s = (Date.now() - t0) / 1000;
  console.log(JSON.stringify({ out, frames: n, seconds: +(n / fps).toFixed(3), render_s: +s.toFixed(1), errors }));
})().catch((e) => { console.error('error: ' + e.message); process.exit(1); });
