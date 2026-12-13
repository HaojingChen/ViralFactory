(() => {
  const root = document.documentElement;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------------------------------------------------------------- language
  const setLang = (l) => {
    root.dataset.lang = l; root.lang = l === 'zh' ? 'zh-CN' : 'en';
    try { localStorage.setItem('vf-lang', l); } catch { /* private mode */ }
  };
  setLang(root.dataset.lang === 'zh' ? 'zh' : 'en');
  $('#lang').addEventListener('click', () => setLang(root.dataset.lang === 'zh' ? 'en' : 'zh'));

  // ---------------------------------------------------------------- nav gets a floor once the page moves
  const nav = $('#nav');
  const onScroll = () => nav.classList.toggle('solid', scrollY > 24);
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  // ---------------------------------------------------------------- sound: one film at a time
  const films = new Set();
  function soundOnly(video) {          // unmute this one, mute every other
    films.forEach((v) => { if (v !== video) { v.muted = true; mark(v, false); } });
    video.muted = false; mark(video, true);
    video.play().catch(() => {});
  }
  function mark(video, on) {
    const f = video.closest('.film'); if (f) f.classList.toggle('sounding', on);
    if (video === reel) { reelSound.setAttribute('aria-pressed', on); }
  }

  // ---------------------------------------------------------------- the screen in the hero
  const reel = $('#reel'), reelSound = $('#reelSound'), screen = $('#screen');
  films.add(reel);
  let reelSeen = false;
  if (!still) new IntersectionObserver(([e]) => {
    reelSeen = e.isIntersecting;
    if (reelSeen) reel.play().catch(() => {}); else reel.pause();
  }, { threshold: 0.25 }).observe(screen);
  reelSound.addEventListener('click', () => {
    if (reel.muted) soundOnly(reel); else { reel.muted = true; mark(reel, false); }
  });
  reel.addEventListener('click', () => { if (reel.paused) reel.play().catch(() => {}); else reel.pause(); });

  // the film's light on the room: the average colour of the frame, kept saturated, eased
  const glow = (() => {
    const c = document.createElement('canvas'); c.width = 32; c.height = 18;
    const g = c.getContext('2d', { willReadFrequently: true });
    let cur = [150, 110, 70], want = cur.slice(), last = 0;
    function sample() {
      try { g.drawImage(reel, 0, 0, 32, 18); } catch { return; }
      const d = g.getImageData(0, 0, 32, 18).data;
      let r = 0, gg = 0, b = 0, w = 0;
      for (let i = 0; i < d.length; i += 4) {
        const mx = Math.max(d[i], d[i + 1], d[i + 2]), mn = Math.min(d[i], d[i + 1], d[i + 2]);
        const k = 0.15 + (mx - mn) / 255 + mx / 510;        // coloured and bright pixels count more
        r += d[i] * k; gg += d[i + 1] * k; b += d[i + 2] * k; w += k;
      }
      want = lift([r / w, gg / w, b / w]);
    }
    function lift([r, g2, b]) {          // to HSL, keep the hue, give it some body
      r /= 255; g2 /= 255; b /= 255;
      const mx = Math.max(r, g2, b), mn = Math.min(r, g2, b), l = (mx + mn) / 2, dl = mx - mn;
      let h = 0, s = 0;
      if (dl) {
        s = dl / (1 - Math.abs(2 * l - 1));
        h = mx === r ? ((g2 - b) / dl) % 6 : mx === g2 ? (b - r) / dl + 2 : (r - g2) / dl + 4;
        h *= 60; if (h < 0) h += 360;
      }
      s = Math.min(0.85, Math.max(0.42, s)); const L = Math.min(0.58, Math.max(0.42, l));
      const C = (1 - Math.abs(2 * L - 1)) * s, X = C * (1 - Math.abs((h / 60) % 2 - 1)), m = L - C / 2;
      const [a1, a2, a3] = h < 60 ? [C, X, 0] : h < 120 ? [X, C, 0] : h < 180 ? [0, C, X] : h < 240 ? [0, X, C] : h < 300 ? [X, 0, C] : [C, 0, X];
      return [(a1 + m) * 255, (a2 + m) * 255, (a3 + m) * 255];
    }
    function tick(t) {
      if (!reel.paused && reelSeen && t - last > 150) { sample(); last = t; }
      cur = cur.map((v, i) => v + (want[i] - v) * 0.06);
      root.style.setProperty('--glow', cur.map((v) => Math.round(v)).join(' '));
      requestAnimationFrame(tick);
    }
    return { start: () => requestAnimationFrame(tick) };
  })();
  if (!still) glow.start();

  // ---------------------------------------------------------------- the example films
  const lazy = $$('video[data-src]:not(.peek)');
  const load = (v) => { if (!v.src && v.dataset.src) { v.src = v.dataset.src; v.preload = 'metadata'; } };
  const near = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) { load(e.target); near.unobserve(e.target); }
  }), { rootMargin: '400px 0px' });
  lazy.forEach((v) => near.observe(v));

  const inView = new IntersectionObserver((es) => es.forEach((e) => {
    const v = e.target;
    if (e.isIntersecting) { load(v); if (!still) v.play().catch(() => {}); }
    else { v.pause(); if (!v.muted) { v.muted = true; mark(v, false); } }
  }), { threshold: 0.55 });

  $$('.film video').forEach((v) => {
    films.add(v); inView.observe(v);
    v.tabIndex = 0;
    v.setAttribute('role', 'button');
    v.setAttribute('aria-label', (root.dataset.lang === 'zh' ? '有声播放：' : 'Play with sound: ') + v.closest('.film').querySelector('figcaption').innerText.split('\n')[0]);
    const toggle = () => { load(v); if (v.muted || v.paused) soundOnly(v); else { v.muted = true; mark(v, false); } };
    v.addEventListener('click', toggle);
    v.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
  });

  // ---------------------------------------------------------------- the skill shelf: subject chips, search, a moving cover
  const grid = $('#grid');
  if (grid) {
    const cards = $$('.card', grid), chips = $$('.chip'), find = $('#find'), none = $('#none'), found = $('#found');
    const play = (c) => {
      const v = $('video', c); if (!v || still || c.hidden) return;
      if (!v.src) { v.src = v.dataset.src; v.addEventListener('playing', () => { if (c.dataset.want) c.classList.add('on'); }); }
      c.dataset.want = '1'; v.play().catch(() => {});
    };
    const stop = (c) => {
      const v = $('video', c); delete c.dataset.want; c.classList.remove('on');
      if (v && !v.paused) v.pause();
    };
    let tag = '';
    const say = (n) => { found.textContent = root.dataset.lang === 'zh' ? `显示 ${n} 个技能` : `${n} skill${n === 1 ? '' : 's'} shown`; };
    const apply = () => {
      const q = find.value.trim().toLowerCase();
      let n = 0;
      cards.forEach((c) => {
        const ok = (!tag || c.dataset.tags.split(' ').includes(tag)) && (!q || c.dataset.q.includes(q));
        c.hidden = !ok;
        if (ok) n++; else stop(c);
      });
      none.hidden = n > 0;
      say(n);
    };
    chips.forEach((b) => b.addEventListener('click', () => {
      tag = b.dataset.tag;
      chips.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      apply();
    }));
    find.addEventListener('input', apply);
    const ph = () => { find.placeholder = root.dataset.lang === 'zh' ? find.dataset.phZh : find.dataset.phEn; };
    ph(); $('#lang').addEventListener('click', ph);

    // with a mouse, a card plays its film while the pointer rests on it or it has focus;
    // on a touch screen, only the card crossing the middle of the view plays
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
      cards.forEach((c) => {
        c.addEventListener('mouseenter', () => play(c)); c.addEventListener('mouseleave', () => stop(c));
        c.addEventListener('focusin', () => play(c)); c.addEventListener('focusout', () => stop(c));
      });
    } else if (!still) {
      const crossing = new Set();
      const middle = new IntersectionObserver((es) => {
        es.forEach((e) => (e.isIntersecting ? crossing.add(e.target) : crossing.delete(e.target)));
        const first = cards.find((c) => crossing.has(c) && !c.hidden);
        cards.forEach((c) => (c === first ? play(c) : stop(c)));
      }, { rootMargin: '-45% 0px -45% 0px' });
      cards.forEach((c) => middle.observe(c));
    }
  }

  // the same film in two shapes, playing side by side
  const pair = $$('#pair video');
  if (pair.length === 2) {
    const [a, b] = pair;
    new IntersectionObserver(([e]) => {
      if (e.isIntersecting) {
        pair.forEach(load);
        if (!still) { b.currentTime = a.currentTime; Promise.all(pair.map((v) => v.play().catch(() => {}))); }
      } else pair.forEach((v) => v.pause());
    }, { threshold: 0.4 }).observe($('#pair'));
    setInterval(() => { if (!a.paused && Math.abs(a.currentTime - b.currentTime) > 0.15) b.currentTime = a.currentTime; }, 1000);
    pair.forEach((v) => v.addEventListener('click', () => {
      if (a.paused) { b.currentTime = a.currentTime; a.play().catch(() => {}); b.play().catch(() => {}); }
      else { a.pause(); b.pause(); }
    }));
  }

  // ---------------------------------------------------------------- get started
  const osTabs = $$('.os button');
  const showOs = (os) => {
    osTabs.forEach((b) => { b.classList.toggle('on', b.dataset.os === os); b.setAttribute('aria-selected', b.dataset.os === os); });
    $$('.term pre').forEach((p) => { p.hidden = p.dataset.os !== os; });
  };
  osTabs.forEach((b) => b.addEventListener('click', () => showOs(b.dataset.os)));
  const ua = navigator.userAgent;
  showOs(/Windows/i.test(ua) ? 'win' : /Mac OS X|Macintosh/i.test(ua) && !/iPhone|iPad/i.test(ua) ? 'mac' : 'linux');
  $$('[data-copy]').forEach((b) => b.addEventListener('click', async () => {
    const pre = $$('pre', b.parentElement).find((p) => !p.hidden);
    try {
      await navigator.clipboard.writeText(pre.innerText.trim() + '\n');
      b.classList.add('ok'); setTimeout(() => b.classList.remove('ok'), 1400);
    } catch { /* no clipboard: the text can still be selected */ }
  }));
})();
