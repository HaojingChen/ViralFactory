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

  // ---------------------------------------------------------------- this week's hits: a list per platform, and a request to copy
  const hits = $('#hits');
  if (hits) {
    const zh = () => root.dataset.lang === 'zh';
    const PLACES = {
      youtube: { en: 'YouTube', zh: 'YouTube', at: /(^|\.)(youtube\.com|youtu\.be)$/ },
      bilibili: { en: 'Bilibili', zh: 'B 站', at: /(^|\.)(bilibili\.com|b23\.tv)$/ },
      tiktok: { en: 'TikTok', zh: 'TikTok', at: /(^|\.)tiktok\.com$/ },
      x: { en: 'X', zh: 'X', at: /(^|\.)(x\.com|twitter\.com)$/ },
      instagram: { en: 'Instagram', zh: 'Instagram', at: /(^|\.)instagram\.com$/ },
      facebook: { en: 'Facebook', zh: 'Facebook', at: /(^|\.)(facebook\.com|fb\.watch)$/ },
    };
    const HOW = {
      youtube: ['the most viewed videos that a fixed set of searches in several languages turned up. YouTube has no public chart of all videos, so a hit can be missing.',
        '用多种语言的固定关键词检索，按播放量排出。YouTube 没有公开的全站榜，可能有漏掉的爆款。'],
      bilibili: ['from Bilibili’s public ranking, by views.', '取自 B 站公开的全站排行榜，按播放量排。'],
    };
    const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
    const away = (href, cls, text) => { const n = el('a', cls, text); n.href = href; n.target = '_blank'; n.rel = 'noopener noreferrer'; return n; };
    const clock = (s) => `${s >= 3600 ? `${Math.floor(s / 3600)}:` : ''}${String(Math.floor(s / 60) % 60).padStart(s >= 3600 ? 2 : 1, '0')}:${String(Math.round(s) % 60).padStart(2, '0')}`;
    const many = (n) => (zh()
      ? (n >= 1e8 ? `${(n / 1e8).toFixed(1)}亿` : `${Math.round(n / 1e4)}万`)
      : (n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : `${Math.round(n / 1e3)}K`));
    const date = (d) => { const [, m, x] = d.split('-').map(Number); return zh() ? `${m}月${x}日` : `${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1]} ${x}`; };

    let lists = null, failed = false, place = '';
    const row = (v, i) => {
      const li = el('li', 'hit'), pic = away(v.url, 'pic'), img = el('img'), body = el('div');
      img.src = v.thumb; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async'; img.referrerPolicy = 'no-referrer';
      img.addEventListener('error', () => img.remove());
      pic.tabIndex = -1; pic.setAttribute('aria-hidden', 'true');
      pic.append(img, el('span', '', clock(v.seconds)));
      const m = el('p', 'm'); m.append(el('b', '', zh() ? `${many(v.views)}次播放` : `${many(v.views)} views`), document.createTextNode(zh() ? `，${v.by}，${date(v.date)}` : `, ${v.by}, ${date(v.date)}`));
      const go = el('button', 'go', zh() ? '做同款' : 'Make one like it'); go.type = 'button';
      go.setAttribute('aria-label', `${go.textContent}: ${v.title}`);
      go.addEventListener('click', () => open({ ...v, place }));
      body.append(away(v.url, 't', v.title), m, go);
      li.append(el('span', 'no', i + 1), pic, body);
      return li;
    };
    const draw = () => {
      $$('.plat').forEach((b) => { const on = b.dataset.plat === place; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; });
      hits.setAttribute('aria-labelledby', `t-${place}`);
      const l = lists && lists[place];
      if (l) {
        const ol = el('ol', 'hits'); ol.append(...l.videos.map(row));
        hits.replaceChildren(ol, el('p', 'how', zh()
          ? `${date(l.from)}至${date(l.to)}发布的视频，${HOW[place][1]}不含直播、预告片、广告和 30 分钟以上的视频。`
          : `Videos posted ${date(l.from)} to ${date(l.to)}: ${HOW[place][0]} No livestreams, trailers, adverts or videos over 30 minutes.`));
      } else hits.replaceChildren(el('p', 'nolist', failed ? (zh() ? '榜单没有加载出来，刷新页面再试一次。' : 'The list did not load. Reload the page to try again.') : (zh() ? '正在加载…' : 'Loading…')));
    };
    const tabs = $$('.plat');
    tabs.forEach((b, i) => {
      b.addEventListener('click', () => { place = b.dataset.plat; draw(); });
      b.addEventListener('keydown', (e) => {
        const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
        if (to === undefined) return;
        e.preventDefault(); const n = tabs[(to + tabs.length) % tabs.length]; n.focus(); n.click();
      });
    });
    place = zh() ? 'bilibili' : 'youtube'; draw();
    fetch('trending.json', { cache: 'no-cache' }).then((r) => { if (!r.ok) throw 0; return r.json(); })
      .then((d) => { lists = d.lists; }).catch(() => { failed = true; }).finally(draw);

    // the request
    const box = $('#same'), topic = $('#topic'), ask = $('#ask'), copy = $('#askCopy');
    let ref = null;
    const words = () => {
      const t = topic.value.trim(), P = PLACES[ref.place], from = zh() ? P.zh : P.en;
      ask.value = zh()
        ? `用 ViralFactory 做一条同款视频。\n参考视频：${ref.title ? `${ref.title}（${ref.by}，${from}）` : from}\n${ref.url}\n我的主题：${t || '（写上你的主题）'}\n\n先把参考视频拆解一遍：开头怎么抓人、节奏、画面、结构和声音。只学它的形式，不要用原片的画面、文字、音乐、人物和品牌。下载不了就告诉我，我把视频文件发给你。先给我看规划，我确认后再做。`
        : `Use ViralFactory to make a video like this one.\nReference: ${ref.title ? `${ref.title} (${ref.by}, ${from})` : from}\n${ref.url}\nMy topic: ${t || '(write your topic)'}\n\nStudy the reference first: how it opens, its pace, pictures, structure and sound. Learn the form only; use none of its footage, words, music, people or brands. If you cannot download it, tell me and I will send you the file. Show me the plan before you make anything.`;
    };
    const open = (v) => {
      ref = v; copy.classList.remove('ok');
      $('#sameRef').textContent = v.title || v.url;
      topic.placeholder = zh() ? topic.dataset.phZh : topic.dataset.phEn;
      words(); box.showModal(); topic.focus();
    };
    topic.addEventListener('input', () => { copy.classList.remove('ok'); words(); });
    topic.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); copy.click(); } });
    copy.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(ask.value); } catch { ask.focus(); ask.select(); if (!document.execCommand('copy')) return; }
      copy.classList.add('ok');
    });
    box.addEventListener('click', (e) => { if (e.target === box) box.close(); });
    $('#sameStart').addEventListener('click', () => box.close());

    const link = $('#link'), bad = $('#linkBad');
    $('#paste').addEventListener('submit', (e) => {
      e.preventDefault();
      const got = (link.value.match(/https?:\/\/[^\s，。）】]+/) || [link.value.trim() && `https://${link.value.trim()}`])[0];
      let u = null; try { u = new URL(got); } catch { /* not a link */ }
      const where = u && u.pathname.length > 1 && Object.keys(PLACES).find((k) => PLACES[k].at.test(u.hostname));
      bad.hidden = !!where;
      if (where) open({ url: u.href, place: where }); else link.focus();
    });
    link.addEventListener('input', () => { bad.hidden = true; });
    $('#lang').addEventListener('click', draw);
  }

  // ---------------------------------------------------------------- finished videos on Bilibili, from cases.json
  const shelf = $('#caseGrid');
  if (shelf) fetch('cases.json', { cache: 'no-cache' }).then((r) => { if (!r.ok) throw 0; return r.json(); }).then((d) => {
    const make = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
    const zh = () => root.dataset.lang === 'zh';
    const plays = (n) => (zh() ? (n >= 1e4 ? `${(n / 1e4).toFixed(1)}万` : `${n}`) : (n >= 1e3 ? `${(n / 1e3).toFixed(1)}K` : `${n}`));
    const two = (n) => String(n).padStart(2, '0');
    const ICON = '<svg viewBox="0 0 20 16" width="16" height="13" aria-hidden="true"><rect x="1" y="1" width="18" height="14" rx="3.4" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M8 5l5 3-5 3z" fill="currentColor"/></svg>';
    const paint = () => shelf.replaceChildren(...d.videos.map((v) => {
      const li = make('li'), a = make('a', 'case'), pic = make('span', 'shot-of'), img = make('img'), bar = make('span');
      a.href = v.url; a.target = '_blank'; a.rel = 'noopener';
      img.src = v.cover; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async'; img.width = 640; img.height = 360;
      if (v.views >= 100) {          // a new upload has no plays worth showing yet
        const n = make('i'); n.innerHTML = ICON;
        n.append(plays(v.views), make('b', 'vh', zh() ? '次播放' : ' views')); bar.append(n);
      }
      if (v.seconds) bar.append(make('i', '', `${two(Math.floor(v.seconds / 60))}:${two(Math.round(v.seconds) % 60)}`));
      pic.append(img, bar); a.append(pic, make('span', 't', v.title));
      if (d.by) a.append(make('span', 'by', d.by));
      li.append(a); return li;
    }));
    paint(); $('#lang').addEventListener('click', paint);
  }).catch(() => { $('#cases').hidden = true; });

  // ---------------------------------------------------------------- the skill shelf: subject chips, search, a moving cover
  const grid = $('#grid');
  if (grid) {
    const cards = $$('.card', grid), acts = $$('.act', grid), chips = $$('.chip'), find = $('#find'), none = $('#none'), found = $('#found');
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
      acts.forEach((x) => { x.hidden = !!(tag || q); });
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

    // with a mouse, a card plays its film while the pointer rests on it or it has focus
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
      cards.forEach((c) => {
        c.addEventListener('mouseenter', () => play(c)); c.addEventListener('mouseleave', () => stop(c));
        c.addEventListener('focusin', () => play(c)); c.addEventListener('focusout', () => stop(c));
      });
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
