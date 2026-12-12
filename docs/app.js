(() => {
  const root = document.documentElement;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // language and theme
  const setLang = (l) => { root.dataset.lang = l; root.lang = l === 'zh' ? 'zh-CN' : 'en'; localStorage.setItem('cav-lang', l); };
  setLang(root.dataset.lang === 'zh' ? 'zh' : 'en');
  $('#lang').onclick = () => setLang(root.dataset.lang === 'zh' ? 'en' : 'zh');
  $('#theme').onclick = () => { const t = root.dataset.theme === 'light' ? 'dark' : 'light'; root.dataset.theme = t; localStorage.setItem('cav-theme', t); };

  const load = (v) => { if (v.dataset.src && !v.getAttribute('src')) { v.src = v.dataset.src; v.preload = 'auto'; } };

  // before/after slider: drag the divider; the two videos share the "after" clock
  $$('[data-compare]').forEach((box) => {
    const before = $('.before', box), after = $('.after', box);
    box.dataset.view = 'split';
    const set = (p) => box.style.setProperty('--pos', Math.max(0, Math.min(100, p)) + '%');
    set(+box.dataset.start || 50);
    let drag = false;
    const move = (e) => {
      if (box.dataset.view !== 'split') return;
      const r = box.getBoundingClientRect();
      set(((e.touches ? e.touches[0].clientX : e.clientX) - r.left) / r.width * 100);
    };
    box.addEventListener('pointerdown', (e) => { drag = true; move(e); });
    addEventListener('pointerup', () => { drag = false; });
    box.addEventListener('pointermove', (e) => { if (drag || e.pointerType === 'mouse') move(e); });
    after.addEventListener('timeupdate', () => { if (!after.paused && Math.abs(before.currentTime - after.currentTime) > 0.06) before.currentTime = after.currentTime; });
    after.addEventListener('seeked', () => { before.currentTime = after.currentTime; });
    after.addEventListener('play', () => before.play().catch(() => {}));
    after.addEventListener('pause', () => before.pause());
    box._play = () => { load(before); load(after); after.play().catch(() => {}); };
    box._pause = () => after.pause();
  });

  // ---------------------------------------------------------------- the phone
  const phone = $('#phone'), reel = $('#reel'), cmp = $('#reelCompare'), bar = $('#reelBar'), sound = $('#sound');
  const skills = $$('.skill[data-skill]');
  const explainers = skills.filter((b) => b.dataset.video);
  let current = skills[0], inView = false, userPaused = false;

  function play() {
    if (!inView || userPaused || still) return;
    if (current.dataset.skill === 'recast') cmp._play(); else reel.play().catch(() => {});
  }
  function pause() { reel.pause(); cmp._pause(); }

  function choose(btn, { start = true } = {}) {
    current = btn;
    skills.forEach((b) => { b.classList.toggle('on', b === btn); b.setAttribute('aria-selected', b === btn); });
    phone.style.setProperty('--acc', getComputedStyle(btn).getPropertyValue('--acc'));
    $$('.caption [data-for]').forEach((p) => { p.hidden = p.dataset.for !== btn.dataset.skill; });
    const recast = btn.dataset.skill === 'recast';
    phone.classList.toggle('recast', recast);
    cmp.hidden = !recast; reel.hidden = recast;
    pause();
    if (!recast && reel.getAttribute('src') !== btn.dataset.video) {
      reel.poster = btn.dataset.poster; reel.src = btn.dataset.video; bar.style.width = '0';
    }
    if (start) { userPaused = false; play(); }
  }
  skills.forEach((b) => b.addEventListener('click', () => choose(b)));

  reel.addEventListener('timeupdate', () => { if (reel.duration) bar.style.width = (reel.currentTime / reel.duration * 100) + '%'; });
  reel.addEventListener('ended', () => {            // on to the next explainer, like changing channels
    const i = explainers.indexOf(current);
    choose(explainers[(i + 1) % explainers.length]);
  });
  reel.addEventListener('click', () => { if (reel.paused) { userPaused = false; reel.play().catch(() => {}); } else { userPaused = true; reel.pause(); } });
  sound.addEventListener('click', () => {
    reel.muted = !reel.muted; sound.classList.toggle('on', !reel.muted);
    userPaused = false; inView = true; reel.play().catch(() => {});
  });
  new IntersectionObserver((es) => es.forEach((e) => { inView = e.isIntersecting; inView ? play() : pause(); }), { threshold: 0.4 }).observe(phone);

  // arrow keys move along the skill list
  $('.skills').addEventListener('keydown', (e) => {
    const i = skills.indexOf(document.activeElement);
    if (i < 0 || !['ArrowDown', 'ArrowUp', 'ArrowRight', 'ArrowLeft'].includes(e.key)) return;
    e.preventDefault();
    const n = skills[(i + (e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : -1) + skills.length) % skills.length];
    n.focus(); choose(n);
  });

  // ---------------------------------------------------------------- recast section
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    const el = e.target;
    if (el._play) e.isIntersecting ? el._play() : el._pause();
    else if (e.isIntersecting) { load(el); el.play().catch(() => {}); } else el.pause();
  }), { threshold: 0.35 });
  $$('.case [data-compare]').forEach((b) => { if (!b.closest('[hidden]')) io.observe(b); });
  $$('.pipeline video').forEach((v) => io.observe(v));

  const tabs = $$('.tabs button');
  tabs.forEach((t) => t.addEventListener('click', () => {
    tabs.forEach((x) => x.classList.toggle('on', x === t));
    $$('.case').forEach((c) => {
      const show = c.dataset.case === t.dataset.case, box = $('[data-compare]', c);
      c.hidden = !show;
      if (show) { io.observe(box); box._play(); } else { io.unobserve(box); box._pause(); }
    });
  }));
  $$('.case').forEach((c) => {
    const box = $('[data-compare]', c), after = $('.after', box);
    $$('[data-view]', c).forEach((b) => b.addEventListener('click', () => {
      $$('[data-view]', c).forEach((x) => x.classList.toggle('on', x === b));
      box.dataset.view = b.dataset.view;
    }));
    const s = $('[data-sound]', c);
    s.addEventListener('click', () => { after.muted = !after.muted; s.classList.toggle('on', !after.muted); box._play(); });
  });

  $$('[data-sync]').forEach((g) => {
    const [lead, ...rest] = $$('video', g);
    lead.addEventListener('timeupdate', () => rest.forEach((v) => { if (Math.abs(v.currentTime - lead.currentTime) > 0.08) v.currentTime = lead.currentTime; }));
  });
  $$('[data-sheets]').forEach((box) => $$('.who button', box).forEach((b) => b.addEventListener('click', () => {
    $$('[data-who]', box).forEach((x) => x.classList.toggle('on', x.dataset.who === b.dataset.who));
  })));

  // ---------------------------------------------------------------- get started
  const osTabs = $$('.os button');
  const showOs = (os) => {
    osTabs.forEach((b) => b.classList.toggle('on', b.dataset.os === os));
    $$('.term pre').forEach((p) => { p.hidden = p.dataset.os !== os; });
  };
  osTabs.forEach((b) => b.addEventListener('click', () => showOs(b.dataset.os)));
  const ua = navigator.userAgent;
  showOs(/Windows/i.test(ua) ? 'win' : /Mac OS X|Macintosh/i.test(ua) && !/iPhone|iPad/i.test(ua) ? 'mac' : 'linux');
  $$('[data-copy]').forEach((b) => b.addEventListener('click', async () => {
    const pre = $$('pre', b.parentElement).find((p) => !p.hidden);
    try { await navigator.clipboard.writeText(pre.innerText.trim() + '\n'); b.classList.add('done'); setTimeout(() => b.classList.remove('done'), 1400); } catch { /* no clipboard: the text is selectable */ }
  }));

  choose(current, { start: false });
})();
