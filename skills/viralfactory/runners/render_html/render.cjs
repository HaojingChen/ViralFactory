#!/usr/bin/env node
// Render an HTML page that can draw any moment into an MP4, frame by frame.
//
//   node render.cjs PAGE.html OUT.mp4 --duration S [--width 1080] [--height 1920] [--fps 30]
//                   [--data DATA.json] [--still T --jpg OUT.jpg]
//
// The page defines window.renderAt(t) (t in seconds), which sets the whole picture for
// that moment and returns nothing or a promise. It is a pure function of t: no timers,
// no CSS animations, no Date.now(). If the page sets window.__ready (a promise), it is
// awaited first (fonts, pictures). DATA.json is given to the page as window.__DATA__
// before its scripts run. Each frame is a screenshot piped into ffmpeg (H.264, yuv420p).
// --still renders one frame at time T to a JPG instead (for looking).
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

(async () => {
  const o = args();
  const [page, out] = o._;
  if (!page || (!out && !o.still)) throw new Error('usage: render.cjs PAGE.html OUT.mp4 --duration S [--width W --height H --fps F --data D]');
  const W = +(o.width || 1080), H = +(o.height || 1920), fps = +(o.fps || 30);
  const data = o.data ? JSON.parse(fs.readFileSync(o.data, 'utf8')) : null;
  const browser = await puppeteer.launch({ executablePath: chrome(), headless: true,
    args: ['--no-sandbox', '--allow-file-access-from-files', '--font-render-hinting=none', '--hide-scrollbars'],
    defaultViewport: { width: W, height: H, deviceScaleFactor: 1 } });
  const p = await browser.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  p.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  if (data) await p.evaluateOnNewDocument((d) => { window.__DATA__ = d; }, data);
  await p.goto('file://' + path.resolve(page), { waitUntil: 'load' });
  await p.evaluate(async () => { await document.fonts.ready; if (window.__ready) await window.__ready; });
  const has = await p.evaluate(() => typeof window.renderAt === 'function');
  if (!has) throw new Error('the page has no window.renderAt(t)' + (errors.length ? ': ' + errors.join('; ') : ''));
  const shot = () => p.screenshot({ type: 'jpeg', quality: 94, clip: { x: 0, y: 0, width: W, height: H }, optimizeForSpeed: true });

  if (o.still !== undefined) {
    await p.evaluate((t) => window.renderAt(t), +o.still);
    fs.writeFileSync(o.jpg || out, await shot());
    await browser.close();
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
  for (let i = 0; i < n; i++) {
    await p.evaluate((t) => window.renderAt(t), i / fps);
    const buf = await shot();
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await done;
  fs.renameSync(tmp, out);
  await browser.close();
  const s = (Date.now() - t0) / 1000;
  console.log(JSON.stringify({ out, frames: n, seconds: +(n / fps).toFixed(3), render_s: +s.toFixed(1), errors }));
})().catch((e) => { console.error('error: ' + e.message); process.exit(1); });
