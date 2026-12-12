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

  // ---------------------------------------------------------------- the phone
  const phone = $('#phone'), reel = $('#reel'), art = $('#reelArt'), bar = $('#reelBar'), sound = $('#sound');
  const skills = $$('.skill[data-skill]');
  const explainers = skills.filter((b) => b.dataset.video);
  let current = skills[0], inView = false, userPaused = false;

  function play() {
    if (!inView || userPaused || still || !current.dataset.video) return;
    reel.play().catch(() => {});
  }
  function pause() { reel.pause(); }

  function choose(btn, { start = true } = {}) {
    current = btn;
    skills.forEach((b) => { b.classList.toggle('on', b === btn); b.setAttribute('aria-selected', b === btn); });
    phone.style.setProperty('--acc', getComputedStyle(btn).getPropertyValue('--acc'));
    $$('.caption [data-for]').forEach((p) => { p.hidden = p.dataset.for !== btn.dataset.skill; });
    const recast = btn.dataset.skill === 'recast';
    phone.classList.toggle('recast', recast);
    art.hidden = !recast; reel.hidden = recast;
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
