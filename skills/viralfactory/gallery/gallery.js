// ViralFactory gallery: skills by category, their example films, make a video with one, share one.
'use strict';

const STYLE = { pop: '波普', news: '新闻', paper: '手账', neon: '霓虹', bold: '撞色', minimal: '极简', cinema: '电影感', gold: '黑金', navy: '科技蓝',
  hand: '手写', terminal: '终端绿', dossier: '档案', ink: '水墨', glass: '玻璃紫', graphite: '石墨', lime: '荧光绿', night: '夜色插画', pixel: '像素', chalk: '黑板' };
// what a skill's pictures look like: its own look's name, or the style it uses ('' for a recast)
const styleName = (t, card) => {
  const ex = t.explainer || {}, look = ex.look || null, base = (look && look.base) || ex.style;
  if (look && look.name) return look.name;
  if (look) return card ? '自定' : `自定${base ? `（以${STYLE[base] || base}为底）` : ''}`;
  return ex.style ? STYLE[ex.style] || ex.style : '';
};
// every layout types/explainer/layout.html draws (its L.* functions), by its Chinese name
const LAYOUT = { cover: '封面', photo: '全屏图', number: '数字', quote: '金句', list: '要点', split: '上图下文', headline: '头条',
  compare: '对比', rank: '排行', timeline: '时间线', chart: '柱状图', keyword: '关键词', grid: '拼图', qa: '问答', tier: '分档',
  line: '折线图', steps: '步骤', route: '路线图' };
const RATIO = { '9:16': '9:16 竖屏', '16:9': '16:9 横屏', '3:4': '3:4 竖屏', '1:1': '1:1 方形', '4:3': '4:3 横屏' };
const STEPS = {
  explainer: [
    ['写稿分镜', 'agent 按技能的写法把题目写成十句左右的口播稿，每句配一种版式'],
    ['本地配音', '用你选的音色逐句配音，镜头时长跟着声音走'],
    ['找图', '从 Wikimedia Commons 等免费图库找真实图片，按许可署名'],
    ['排版出片', '每镜用代码排版、做动画，拼成 1080P 成片'],
    ['在编辑器里改', '改字、换图、换音色或让 agent 重做某一镜，满意再导出'],
  ],
  recast: [
    ['拆镜头', '切出每个镜头，认出每个角色在哪些镜头里'],
    ['确认方案', '一张卡片确认谁换成谁、换哪些镜头、用哪个视频模型、花多少'],
    ['逐镜生成', '保留原片的动作和运镜，视频模型逐镜换成新角色'],
    ['质检重做', '逐镜检查，不对的镜头单独重做'],
    ['拼回原片', '按原时间线拼回去，配上原声，在编辑器里还能改'],
  ],
  watch: [
    ['找脸跟脸', '程序逐帧找到每张脸，切镜头也跟得上'],
    ['读戏', 'agent 看着画面逐段写下角色的状态、占比和强度'],
    ['画面板', '脸上的圈和标签、十种状态的占比、实时走势图，按时间画出来'],
    ['检查', '标签太短、挡脸、数字不动都会提示，改到没有问题'],
    ['出片', '配回原声，导出 1080P 成片'],
  ],
};

const $ = (s, el = document) => el.querySelector(s);
const h = (tag, attrs = {}, ...kids) => {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'html') el.innerHTML = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) el.append(c.nodeType ? c : document.createTextNode(c));
  return el;
};
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
// whole seconds, cut down like the video player does (and never 0:60)
const mmss = (s) => { const r = Math.floor(s); return `${Math.floor(r / 60)}:${String(r % 60).padStart(2, '0')}`; };
const editorURL = (port) => `${location.protocol}//${location.hostname}:${port}/`;
const PLAY = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1l9 5-9 5z" fill="currentColor"/></svg>';
const PAUSE = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1h3v10H2zM7 1h3v10H7z" fill="currentColor"/></svg>';

let CAT = null;
let filter = '全部';
let audio = null;

async function load() {
  const r = await fetch('/api/catalog');
  if (!r.ok) throw new Error(`读取技能失败（${r.status}）`);
  CAT = await r.json();
  CAT.byId = Object.fromEntries(CAT.skills.map((t) => [t.id, t]));
  updateBar();
}

function updateBar() {
  const n = CAT.works.length;
  $('#work-count').textContent = n ? n : '';
  const pill = $('#editor-pill');
  const ed = CAT.editor;
  if (ed.running) {
    pill.hidden = false;
    pill.href = editorURL(ed.port);
    // the work's title (or the example's), not its folder name
    const w = CAT.works.find((x) => x.id === ed.name);
    const ex = CAT.skills.flatMap((t) => t.examples).find((x) => x.id === ed.name);
    const name = (w && w.title) || (ex && ex.title) || ed.name;
    pill.textContent = `编辑器里：${name.length > 14 ? name.slice(0, 13) + '…' : name}`;
    pill.title = `在新标签页打开编辑器（端口 ${ed.port}）`;
  } else pill.hidden = true;
}

// ---------------------------------------------------------------- routing
function route() {
  stopAudio();
  const hash = (location.hash || '#/').split('?')[0];
  const [, page, id] = hash.match(/^#\/?([^/]*)\/?(.*)$/) || [];
  document.querySelectorAll('[data-nav]').forEach((a) => a.removeAttribute('aria-current'));
  const view = $('#view');
  view.replaceChildren();
  if (page === 't' && CAT.byId[decodeURIComponent(id)]) {
    renderDetail(view, CAT.byId[decodeURIComponent(id)]);
    $('[data-nav="home"]').setAttribute('aria-current', 'page');
  } else if (page === 'works') {
    renderWorks(view);
    $('[data-nav="works"]').setAttribute('aria-current', 'page');
  } else if (page === 'make') {
    renderMakeSkill(view);
    $('[data-nav="make"]').setAttribute('aria-current', 'page');
  } else {
    renderHome(view);
    $('[data-nav="home"]').setAttribute('aria-current', 'page');
  }
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------- home
function allExamples() {
  return CAT.skills.flatMap((t) => t.examples.map((e) => ({ ...e, t })));
}

function renderHome(view) {
  view.append($('#tpl-home').content.cloneNode(true));
  $('[data-k="tpl"]', view).textContent = CAT.skills.length;
  $('[data-k="ex"]', view).textContent = allExamples().length;
  renderWall($('.wall', view));
  renderFilters($('.filters', view));
  renderGrid($('.grid', view));
}

function renderWall(wall) {
  // three portrait examples in three different looks; the middle one plays
  const seen = new Set();
  const picks = [];
  for (const id of ['quick-science--octopus', 'history-story--dunhuang', 'study-notes--forgetting-curve']) {
    const e = allExamples().find((x) => x.id === id && x.h > x.w);
    if (e) { picks.push(e); seen.add(e.t.id); }
  }
  for (const e of allExamples()) {
    if (picks.length >= 3) break;
    if (e.h > e.w && !seen.has(e.t.id)) { picks.push(e); seen.add(e.t.id); }
  }
  const order = picks.length === 3 ? [picks[1], picks[0], picks[2]] : picks;
  order.forEach((e, i) => {
    const live = i === 1 && !reduced;
    const frame = h('div', { class: 'frame' }, h('img', { src: e.poster, alt: '' }));
    if (live) {
      const v = h('video', { src: e.video, poster: e.poster, muted: true, loop: true, playsinline: true, autoplay: true, preload: 'auto' });
      v.muted = true;
      frame.replaceChildren(v);
    }
    wall.append(h('figure', { class: `wall-item${live ? ' live' : ''}`, onclick: () => { location.hash = `#/t/${e.t.id}?${e.id}`; } },
      frame, h('figcaption', {}, h('b', {}, e.title), `${e.t.name}技能`,
        live ? h('span', { class: 'live-tag' }, '正在播放') : '')));
  });
}

function tagsCount() {
  // only tags that narrow the list: on two skills or more, and not on (nearly) all of them
  const n = CAT.skills.length, c = new Map();
  for (const t of CAT.skills) for (const g of t.tags || []) c.set(g, (c.get(g) || 0) + 1);
  const keep = [...c].filter(([, k]) => k >= 2 && k < n - 1).sort((a, b) => b[1] - a[1]);
  if (filter !== '全部' && !keep.some(([g]) => g === filter)) filter = '全部';
  return new Map([['全部', n], ...keep]);
}

function renderFilters(el) {
  for (const [tag, n] of tagsCount()) {
    el.append(h('button', {
      role: 'tab', 'aria-selected': String(tag === filter),
      onclick: () => { filter = tag; el.querySelectorAll('button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.tag === tag))); renderGrid($('.grid')); },
      'data-tag': tag,
    }, tag, h('span', {}, n)));
  }
}

function matches(t, q) {
  if (filter !== '全部' && !(t.tags || []).includes(filter)) return false;
  if (!q) return true;
  const hay = [t.name, t.tagline, t.summary, ...(t.tags || []), ...t.examples.map((e) => e.title)].join(' ').toLowerCase();
  return q.toLowerCase().split(/\s+/).every((w) => hay.includes(w));
}

function renderGrid(grid) {
  const q = $('#q').value.trim();
  grid.replaceChildren();
  const list = CAT.skills.filter((t) => matches(t, q));
  if (!list.length) {
    grid.append(h('p', { class: 'empty' }, q ? `没有和「${q}」有关的技能。换个词，或者看看全部技能。` : '这个分类下还没有技能。'));
    return;
  }
  for (const t of list) grid.append(card(t));
}

function card(t) {
  // the skill's colour only stands in for a missing cover; while a cover loads the frame stays dark
  const frame = h('div', { class: 'frame', style: `background:${t.cover ? 'var(--stage)' : t.accent || 'var(--stage)'}` },
    t.cover ? h('img', { src: t.cover, alt: '', loading: 'lazy' }) : h('div', { class: 'blank' }, t.name),
    t.examples.length ? h('span', { class: 'badge' }, `${t.examples.length} 条示例`) : null,
    t.mine ? h('span', { class: 'mine' }, '我的') : null);
  const a = h('a', { class: 'card', href: `#/t/${t.id}` }, frame,
    h('h3', {}, t.name), h('p', { class: 'line' }, t.tagline),
    h('p', { class: 'meta' }, h('span', {}, minutesText(t)), h('span', {}, t.type !== 'explainer' ? '要自带视频' : `${styleName(t, true)}风格`)));
  if (t.cover_video && !reduced) {
    let v = null;
    a.addEventListener('mouseenter', () => {
      v = h('video', { src: t.cover_video, muted: true, loop: true, playsinline: true, autoplay: true });
      v.muted = true;
      frame.insertBefore(v, frame.children[1] || null);
    });
    a.addEventListener('mouseleave', () => { v?.remove(); v = null; });
  }
  return a;
}

function minutesText(t) {
  const m = (t.minute || {}).minutes;
  if (!m) return '';
  if (m[1] >= 60) return `约 ${Math.round(m[0] / 60)}–${Math.round(m[1] / 60)} 小时出片`;
  return m[0] === m[1] ? `渲染约 ${m[0]} 分钟` : `渲染约 ${m[0]}–${m[1]} 分钟`;
}

// ---------------------------------------------------------------- detail
function renderDetail(view, t) {
  view.append($('#tpl-detail').content.cloneNode(true));
  document.title = `${t.name}｜ViralFactory 技能`;
  $('.t-name', view).textContent = t.name;
  $('.t-tagline', view).textContent = t.tagline;
  $('.t-summary', view).textContent = t.summary;

  // player + reel
  const player = $('.player', view);
  const reel = $('.reel', view);
  const want = decodeURIComponent((location.hash.split('?')[1] || ''));
  const flip = h('div', { class: 'seg flip', role: 'group', 'aria-label': '看哪一版', hidden: true });
  $('.stage-col', view).insertBefore(flip, reel);
  const play = (e, auto) => {
    player.poster = e.poster;
    player.src = e.video;
    $('.stage', view).classList.toggle('wide', e.w > e.h);
    reel.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === e.id)));
    flip.replaceChildren();
    flip.hidden = !e.before;
    if (e.before) {
      // same moment in the other version, so the swap is easy to compare
      for (const [label, src] of [['换角后', e.video], ['原片', e.before]]) {
        flip.append(h('button', { type: 'button', 'aria-pressed': String(src === e.video), onclick: (ev) => {
          const at = player.currentTime, on = !player.paused;
          player.src = src;
          player.addEventListener('loadedmetadata', () => { player.currentTime = at; if (on) player.play().catch(() => {}); }, { once: true });
          flip.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === ev.currentTarget)));
        } }, label));
      }
    }
    renderScript(e);
    if (auto) player.play().catch(() => {});
  };
  // the film line by line: what is said and how the shot is drawn; a line jumps the player there
  const sc = $('.script', view);
  let rows = [];
  const renderScript = (e) => {
    const list = e.script || [];
    sc.hidden = !list.length;
    $('h2', sc).textContent = t.type !== 'explainer' ? '这条片子的镜头' : '这条片子的文稿';
    rows = list.map((r, i) => h('li', {},
      h('button', { type: 'button', onclick: () => { player.currentTime = r.t + 0.05; player.play().catch(() => {}); } },
        h('span', { class: 'at' }, mmss(r.t)),
        h('span', { class: 'say' }, r.text),
        r.layout ? h('span', { class: 'lay' }, LAYOUT[r.layout] || r.layout) : '')));
    $('ol', sc).replaceChildren(...rows);
    rows.forEach((li, i) => { li.dataset.t = list[i].t; });
  };
  player.addEventListener('timeupdate', () => {
    let cur = -1;
    rows.forEach((li, i) => { if (player.currentTime + 0.01 >= +li.dataset.t) cur = i; });
    rows.forEach((li, i) => li.classList.toggle('now', i === cur));
  });
  t.examples.forEach((e) => {
    reel.append(h('button', { type: 'button', 'data-id': e.id, onclick: () => play(e, true), 'aria-pressed': 'false' },
      h('div', { class: `thumb ${e.h > e.w ? 'portrait' : 'landscape'}` }, h('img', { src: e.poster, alt: '', loading: 'lazy' }), h('span', { class: 'dur' }, mmss(e.duration))),
      h('span', { class: 'cap' }, e.title)));
  });
  if (t.examples.length) play(t.examples.find((e) => e.id === want) || t.examples[0], false);
  else $('.stage', view).replaceChildren(t.cover ? h('img', { src: t.cover, alt: '', class: 'still' }) : h('p', { style: 'color:#fff' }, '这个技能没有带示例片。'));

  // facts
  const ex = t.explainer || {};
  const facts = [
    t.type === 'recast'
      ? ['出片时间', h('span', {}, minutesText(t).replace('出片', ''), '（一条 1 分钟左右的片子）')]
      : ['渲染时间', h('span', {}, minutesText(t).replace('渲染', ''), t.type === 'watch' ? '（1 分钟成片，在本机跟脸和渲染；agent 读戏的时间另算）' : '（1 分钟成片，在本机配音和渲染；agent 写稿、找图的时间另算）')],
    ['花费', (t.minute || {}).cost || ''],
    ['画面比例', (t.ratios || []).map((r) => RATIO[r] || r).join('、')],
    ['清晰度', '1080P'],
  ];
  if (styleName(t)) facts.push(['画面风格', styleName(t)]);
  if (ex.voice?.off) facts.push(['声音', '无配音：字幕讲故事，配音乐']);
  else if (ex.voice?.speaker) facts.push(['默认音色', (CAT.default_voice || ex.voice.speaker).replace('_', ' ')]);
  if (t.examples.length) facts.push(['示例片', h('span', {}, h('b', {}, t.examples.length), ' 条，点下面的缩略图切换')]);
  if (t.mine) facts.push(['来源', t.made_from ? `从你的作品「${t.made_from}」做成` : `导入的技能包${t.author && t.author !== '我' ? `，作者 ${t.author}` : ''}`]);
  const dl = $('.facts', view);
  for (const [k, v] of facts) dl.append(h('dt', {}, k), h('dd', {}, v));

  // make
  const form = $('.make', view);
  if (t.type === 'recast') { $('.make-panel .panel-title', view).textContent = '怎么开始'; renderRecastHow(form, t); }
  else if (t.type === 'watch') { $('.make-panel .panel-title', view).textContent = '怎么开始'; renderWatchHow(form); }
  else renderMake(form, t);

  // share: the skill as one package
  const n = t.examples.length;
  $('.share-size', view).replaceChildren(h('b', {}, t.pack_mb >= 1 ? Math.round(t.pack_mb) : t.pack_mb), ' MB 的 .zip');
  $('.share-what', view).textContent = `里面是给 agent 的写法说明、介绍页${n ? `和 ${n} 条示例片` : ''}。对方在自己的 ViralFactory 里点「导入技能包」，就能用它做同款。`;
  const get = $('.share-get', view);
  get.href = `/api/skill/${t.id}.zip`;
  get.addEventListener('click', () => toast(t.pack_mb > 40 ? '正在打包，示例片比较大，稍等一下下载就会开始。' : '正在打包，下载马上开始。'));

  // steps
  const ol = $('.steps', view);
  for (const [b, s] of STEPS[t.type] || STEPS.explainer) ol.append(h('li', {}, h('b', {}, b), h('span', {}, s)));
}

const MIC = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/></svg>';
const REC_EXT = /\.(mp3|m4a|wav|aac|flac|ogg|opus|mp4|mov|m4v|webm|mkv)$/i;
const MINE_EXT = /\.(jpe?g|png|webp|gif|bmp|tiff?|heic|heif|avif|mp4|mov|m4v|webm|mkv)$/i;
const PICS = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="14" height="12" rx="2"/><circle cx="8" cy="9.5" r="1.6"/><path d="M3.5 15.5l4.2-3.7 3 2.6 2.3-1.9 3.5 3"/><path d="M20 8v11a2 2 0 0 1-2 2H7"/></svg>';

function renderMake(form, t) {
  const ex = t.explainer || {};
  let ratio = (t.ratios || ['9:16'])[0];
  let voice = CAT.default_voice || ex.voice?.speaker || 'Serena';
  let kind = 'topic';
  const HINT = { topic: (t.input || {}).hint || '写一个题目', script: '把稿子贴在这里。每句话会成为一个镜头，字一个不改。' };
  const NOTE = {
    topic: `会新建一个作品，在编辑器（端口 ${CAT.editor.port}）里打开，并让 agent 开始写稿、配音、找图、出片。agent 用的是 Codex 额度；配音和渲染在本机运行，不花钱。`,
    script: `会新建一个作品，在编辑器（端口 ${CAT.editor.port}）里打开，并让 agent 按你的稿子分镜、配音、找图、出片。稿子一个字不改。`,
    recording: `会先把录音听写成一句一句，一句一个镜头，再在编辑器（端口 ${CAT.editor.port}）里让 agent 改正听错的字、找图、出片。旁白就是你的录音，不配音。`,
  };
  const ta = h('textarea', { id: 'topic', name: 'topic', placeholder: HINT.topic, maxlength: 8000, required: true });
  const label = h('span', {}, '题目');
  const textField = h('label', { class: 'field' }, label, ta);

  // a recording: the user's own voice is the narration
  let rec = null, recBusy = false;
  const recInput = h('input', { type: 'file', name: 'recording', accept: 'audio/*,.mp3,.m4a,.wav,.aac,.flac,.ogg,.opus,video/mp4,video/quicktime,.mp4,.mov,.m4v,.webm,.mkv' });
  const recSay = h('span', { class: 'drop-say', html: '<b>把录音拖到这里</b>，或者点一下选文件' });
  const recDrop = h('label', { class: 'drop' }, recInput, h('span', { html: MIC }), recSay, h('small', {}, 'mp3、m4a、wav，或带声音的视频，3\u00a0秒到 10\u00a0分钟'));
  const recName = h('b', { class: 'ref-name' }), recInfo = h('small', { class: 'ref-info' });
  const recShow = h('div', { class: 'ref rec-got', hidden: true }, h('span', { class: 'rec-ico', html: MIC }),
    h('div', { class: 'ref-meta' }, recName, recInfo),
    h('button', { class: 'btn', type: 'button', onclick: () => { rec = null; recShow.hidden = true; recDrop.hidden = false; recInput.click(); } }, '换一个'));
  const recMissing = h('p', { class: 'rec-missing' }, '这台电脑还没装听写环境（约 700 MB，装一次就行）。在 ViralFactory 文件夹里运行 ',
    h('code', {}, 'python3 scripts/vf.py setup --install --study'), '，再刷新这一页。');
  const recField = h('div', { class: 'field', hidden: true }, h('span', {}, '录音'), ...(CAT.recording ? [recDrop, recShow] : [recMissing]));
  async function takeRec(file) {
    if (!file || recBusy) return;
    err.textContent = '';
    if (!REC_EXT.test(file.name)) { err.textContent = '录音要是 mp3、m4a、wav、aac、flac、ogg，或者带声音的 mp4、mov 视频。'; return; }
    recBusy = true; rec = null;
    recDrop.classList.add('loading');
    recSay.textContent = `正在上传 ${file.name}…`;
    try {
      const r = await fetch(`/api/create/upload?name=${encodeURIComponent(file.name)}`, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || `上传失败（${r.status}）`);
      rec = d;
      recName.textContent = d.name;
      recInfo.textContent = d.duration >= 60 ? `${Math.floor(d.duration / 60)} 分 ${Math.round(d.duration % 60)} 秒` : `${Math.round(d.duration)} 秒`;
      recShow.hidden = false; recDrop.hidden = true;
    } catch (e) {
      err.textContent = e.message;
    } finally {
      recBusy = false;
      recDrop.classList.remove('loading');
      recSay.innerHTML = '<b>把录音拖到这里</b>，或者点一下选文件';
    }
  }
  recInput.addEventListener('change', () => { const f = recInput.files[0]; recInput.value = ''; takeRec(f); });
  for (const ev of ['dragenter', 'dragover']) recDrop.addEventListener(ev, (e) => { e.preventDefault(); recDrop.classList.add('over'); });
  for (const ev of ['dragleave', 'drop']) recDrop.addEventListener(ev, () => recDrop.classList.remove('over'));
  recDrop.addEventListener('drop', (e) => { e.preventDefault(); takeRec(e.dataTransfer.files[0]); });

  // the user's own pictures and clips: used in the shots first, searched pictures fill the rest
  const mine = [];            // {upload, kind, name, thumb, duration} in the order given
  let mineBusy = 0;
  const mineInput = h('input', { type: 'file', name: 'media', multiple: true, accept: 'image/*,video/*,.heic,.heif,.mkv' });
  const mineSay = h('span', { class: 'drop-say', html: '<b>把图片和视频拖到这里</b>，或者点一下选文件' });
  const mineDrop = h('label', { class: 'drop drop-sm' }, mineInput, h('span', { html: PICS }), mineSay,
    h('small', {}, '可以多选。会优先用在镜头里，不够的再找图'));
  const mineGrid = h('ul', { class: 'mine-grid', 'aria-label': '已放进来的图片和视频' });
  const mineField = h('div', { class: 'field' }, h('span', {}, '我的图片和视频（可选）'), mineDrop, mineGrid);
  function mineShow() {
    mineGrid.replaceChildren(...mine.map((m, i) => h('li', { class: `mine-item${m.upload ? '' : ' wait'}`, title: m.name },
      m.thumb ? h('img', { src: m.thumb, alt: '' }) : h('span', { class: 'mine-ph' }),
      m.kind === 'video' && m.duration ? h('small', {}, mmss(m.duration)) : null,
      h('button', { type: 'button', class: 'mine-x', 'aria-label': `去掉 ${m.name}`, onclick: () => { mine.splice(i, 1); mineShow(); } }, '×'))));
    mineGrid.hidden = !mine.length;
  }
  async function takeMine(files) {
    err.textContent = '';
    for (const file of [...files]) {
      if (!MINE_EXT.test(file.name)) { err.textContent = `${file.name} 不是图片或视频。`; continue; }
      if (mine.length >= 40) { err.textContent = '一次最多 40 个图片和视频。'; break; }
      const m = { name: file.name, kind: /^video\//.test(file.type) || /\.(mp4|mov|m4v|webm|mkv)$/i.test(file.name) ? 'video' : 'image' };
      mine.push(m); mineShow();
      mineBusy++;
      mineSay.textContent = `正在上传 ${file.name}…`;
      try {
        const r = await fetch(`/api/create/media?name=${encodeURIComponent(file.name)}`, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
        const d = await r.json();
        if (!r.ok) throw new Error(d.error || `上传失败（${r.status}）`);
        Object.assign(m, d);
      } catch (e) {
        err.textContent = e.message;
        const k = mine.indexOf(m); if (k >= 0) mine.splice(k, 1);
      } finally {
        mineBusy--;
        mineShow();
      }
    }
    mineSay.innerHTML = '<b>把图片和视频拖到这里</b>，或者点一下选文件';
  }
  mineInput.addEventListener('change', () => { const fs = [...mineInput.files]; mineInput.value = ''; takeMine(fs); });
  for (const ev of ['dragenter', 'dragover']) mineDrop.addEventListener(ev, (e) => { e.preventDefault(); mineDrop.classList.add('over'); });
  for (const ev of ['dragleave', 'drop']) mineDrop.addEventListener(ev, () => mineDrop.classList.remove('over'));
  mineDrop.addEventListener('drop', (e) => { e.preventDefault(); takeMine(e.dataTransfer.files); });
  mineShow();

  const kinds = h('div', { class: 'seg kinds', role: 'group', 'aria-label': '从哪里开始' });
  // a skill without a voice takes no recording (the recording would be its narration)
  for (const [k, name] of [['topic', '给题目'], ['script', '贴稿子'], ...(ex.voice?.off ? [] : [['recording', '用我的录音']])]) {
    kinds.append(h('button', { type: 'button', 'aria-pressed': String(k === kind), onclick: (ev) => {
      kind = k;
      if (k !== 'recording') { ta.placeholder = HINT[k]; label.textContent = k === 'script' ? '稿子' : '题目'; }
      ta.style.minHeight = k === 'script' ? '200px' : '';
      textField.hidden = k === 'recording';
      recField.hidden = k !== 'recording';
      voiceField.hidden = k === 'recording';
      note.textContent = handoffIn.checked ? HANDOFF : NOTE[k];
      err.textContent = '';
      kinds.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === ev.currentTarget)));
    } }, name));
  }
  const segs = h('div', { class: 'seg', role: 'group', 'aria-label': '画面比例' });
  for (const r of t.ratios || []) {
    segs.append(h('button', { type: 'button', 'aria-pressed': String(r === ratio), onclick: (ev) => {
      ratio = r; segs.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b === ev.currentTarget)));
    } }, RATIO[r] || r));
  }
  const vlist = h('div', { class: 'voices', role: 'radiogroup', 'aria-label': '音色' });
  const zh = CAT.voices.filter((v) => v.lang.startsWith('Chinese'));
  const other = CAT.voices.filter((v) => !v.lang.startsWith('Chinese'));
  for (const v of [...zh, ...other]) {
    const pb = h('button', { type: 'button', class: 'play', html: PLAY, disabled: !v.sample, 'aria-label': `试听 ${v.id}`,
      onclick: (ev) => { ev.stopPropagation(); toggleSample(v, ev.currentTarget); } });
    const item = h('div', { class: 'voice', role: 'radio', tabindex: '0', 'aria-checked': String(v.id === voice), 'data-id': v.id,
      onclick: () => pick(v.id), onkeydown: (ev) => { if (ev.key === ' ' || ev.key === 'Enter') { ev.preventDefault(); pick(v.id); } } },
      h('b', {}, v.id.replace('_', ' ')), h('small', {}, v.desc), pb);
    vlist.append(item);
  }
  const voiceField = h('div', { class: 'field' }, h('span', {}, '音色'), vlist);
  function pick(id) { voice = id; vlist.querySelectorAll('.voice').forEach((x) => x.setAttribute('aria-checked', String(x.dataset.id === id))); }
  // 你定，直接做: the user hands every decision over; no plan to confirm, no questions, a word at the end on what was decided
  const handoffIn = h('input', { type: 'checkbox', class: 'sr', onchange: () => { note.textContent = handoffIn.checked ? HANDOFF : NOTE[kind]; } });
  const handoff = h('label', { class: 'handoff' }, handoffIn, h('span', { class: 'handoff-sw', 'aria-hidden': 'true' }),
    h('span', { class: 'handoff-say' }, h('b', {}, '你定，直接做'), h('small', {}, '不出创作规划，也不问我；agent 自己定方向和画面，一口气做完，最后告诉我它替我定了什么')));
  const HANDOFF = `会新建一个作品，在编辑器（端口 ${CAT.editor.port}）里打开；agent 不停下来问你，直接做完。做的时候编辑器里能看着它一镜一镜出来。`;
  const err = h('p', { class: 'err', role: 'alert' });
  const GO = '用这个技能做视频';
  const go = h('button', { type: 'submit', class: 'go' }, GO);
  const note = h('p', { class: 'note' }, NOTE.topic);
  form.append(...[
    kinds,
    textField,
    recField,
    mineField,
    (t.ratios || []).length > 1 ? h('div', { class: 'field' }, h('span', {}, '画面比例'), segs) : null,
    ex.voice?.off ? null : voiceField,
    handoff,
    go, err,
    note,
  ].filter(Boolean));
  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    err.textContent = '';
    const topic = ta.value.trim();
    if (mineBusy) { err.textContent = '图片和视频还在上传，等一下。'; return; }
    const media = mine.filter((m) => m.upload).map((m) => m.upload);
    let body;
    if (kind === 'recording') {
      if (!CAT.recording) { err.textContent = '先装听写环境（方法写在上面）。'; return; }
      if (recBusy) { err.textContent = '录音还在上传。'; return; }
      if (!rec) { err.textContent = '先放一段录音进来。'; recDrop.focus(); return; }
      body = { skill: t.id, kind, upload: rec.upload, ratio, media, handoff: handoffIn.checked };
    } else {
      if (topic.length < 2 && !(kind === 'topic' && media.length)) {
        err.textContent = kind === 'script' ? '先把稿子贴进来。' : '先写一个题目，或者放几张图片、视频进来。'; ta.focus(); return;
      }
      body = { skill: t.id, topic, ratio, voice, kind, media, handoff: handoffIn.checked };
    }
    go.disabled = true; go.textContent = kind === 'recording' ? '正在听写录音' : '正在新建作品';
    try {
      const r = await fetch('/api/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || `新建失败（${r.status}）`);
      await load();
      const url = editorURL(d.editor.port);
      form.replaceChildren(h('div', { class: 'started' },
        h('h3', {}, d.handoff ? '作品已新建，agent 会自己定、直接做完' : '作品已新建，agent 开始做了'),
        h('p', {}, d.sent ? `在编辑器里能看到它的每一步，镜头做好一个就出现一个。编辑器在端口 ${d.editor.port}，没转发的话先在 VS Code 的端口面板里转发它。`
          : `编辑器已打开，但第一条消息没发出去：在编辑器右边的对话里告诉 agent「按技能开始做」。`),
        h('a', { class: 'open', href: url, target: '_blank', rel: 'noopener' }, '打开编辑器'),
        h('p', { class: 'note', style: 'margin-top:12px' }, `作品文件夹：works/${d.work}，之后在「我的作品」里也能打开。`)));
    } catch (e) {
      err.textContent = e.message;
      go.disabled = false; go.textContent = GO;
      if (kind === 'recording' && /先上传录音/.test(e.message)) { rec = null; recShow.hidden = true; recDrop.hidden = false; }
    }
  });
}

function renderRecastHow(form, t) {
  form.replaceWith(h('div', { class: 'recast-how' },
    h('p', {}, h('b', {}, '这个技能要从一段原视频开始。'), ' 网页上传还没做好，现在在 Codex 或 Claude Code 里说一句就行，比如：'),
    h('p', {}, h('code', {}, '用 viralfactory 把 原视频.mp4 里的女主换成 照片1.jpg，男主换成 照片2.png')),
    h('p', { class: 'note' }, `agent 会先拆镜头、出一张确认卡片（谁换成谁、换哪些镜头、用哪个模型、花多少），你在编辑器里点确认才开始生成。${(t.minute || {}).cost || ''}。`),
    h('p', { class: 'note' }, '请用你自己拥有或已获授权的视频。ViralFactory 不去除水印、台标或平台标识：原片里有的，成片里也会有。')));
}

function renderWatchHow(form) {
  form.replaceWith(h('div', { class: 'recast-how' },
    h('p', {}, h('b', {}, '这个技能要从一段有脸的视频开始。'), ' 网页上传还没做好，现在在 Codex 或 Claude Code 里说一句就行，比如：'),
    h('p', {}, h('code', {}, '用 viralfactory 的 AI 看戏，给 片段.mp4 做一条实时状态监测')),
    h('p', { class: 'note' }, '全部在本机运行，不花钱，也不用显卡。占比是 AI 对表演的解读，不是心理测量，成片底部会写明。'),
    h('p', { class: 'note' }, '请用你自己拍的、已获授权的，或者公有领域的影片。')));
}

function toggleSample(v, btn) {
  if (audio && audio.dataset.id === v.id && !audio.paused) { stopAudio(); return; }
  stopAudio();
  audio = new Audio(v.sample);
  audio.dataset.id = v.id;
  btn.innerHTML = PAUSE;
  audio.addEventListener('ended', stopAudio);
  audio.play().catch(stopAudio);
  audio._btn = btn;
}
function stopAudio() {
  if (!audio) return;
  audio.pause();
  if (audio._btn) audio._btn.innerHTML = PLAY;
  audio = null;
}

// ---------------------------------------------------------------- works
function renderWorks(view) {
  view.append($('#tpl-works').content.cloneNode(true));
  document.title = '我的作品｜ViralFactory';
  const list = $('.works', view);
  if (!CAT.works.length) {
    list.append(h('p', { class: 'empty' }, '还没有作品。挑一个技能，写下题目就能开始：'),
      h('div', { class: 'starts' }, ...CAT.skills.map((t) => h('a', { href: `#/t/${t.id}` },
        h('span', { class: 'pic', style: `background:${t.cover ? 'var(--stage)' : t.accent || 'var(--stage)'}` },
          t.cover ? h('img', { src: t.cover, alt: '' }) : null),
        h('b', {}, t.name), h('small', {}, t.tagline)))));
    return;
  }
  for (const w of CAT.works) {
    const t = CAT.byId[w.template] || { name: w.template || '未知技能', accent: '' };
    const pic = h('div', { class: `pic${w.w > w.h ? ' wide' : ''}`, style: t.accent ? `background:${t.accent}` : null },
      w.poster ? h('img', { src: w.poster, alt: '' }) : (CAT.byId[w.template] ? t.name : w.title.replace(/^做技能：/, '')).slice(0, 1));
    const made = w.made_skill && CAT.byId[w.made_skill];
    const making = w.making && !made;
    const acts = h('div', { class: 'acts' },
      w.video ? h('button', { class: 'btn', type: 'button', onclick: () => playFilm(w.video) }, '播放成片') : null,
      w.video ? h('a', { class: 'btn', href: `${w.video}?download=1`, download: '' }, '下载 MP4') : null,
      made ? h('a', { class: 'btn', href: `#/t/${made.id}` }, '看它的技能')
        : w.video ? h('button', { class: 'btn', type: 'button', onclick: () => makeSkill(w) }, '做成技能') : null,
      h('button', { class: 'btn solid', type: 'button', onclick: (ev) => openInEditor('work', w.id, ev.currentTarget) }, w.open ? '去编辑器' : '在编辑器打开'));
    list.append(h('article', { class: 'work' }, pic,
      h('div', {}, h('h3', {}, w.title),
        h('p', {}, h('span', { class: `state ${w.open ? 'open' : w.state}` }, w.open ? `编辑器里打开着，${w.state_name}` : w.state_name),
          making ? h('span', { class: 'state making' }, '在做技能') : null,
          [making ? (w.making.from === 'video' ? '从参考视频' : '从描述') : w.template ? t.name : '',
            w.shots ? `${w.shots} 镜` : '',
            new Date(w.created * 1000).toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })]
            .filter(Boolean).join('，')),
        w.topic && w.topic !== w.title ? h('p', {}, `题目：${w.topic}`) : null),
      acts));
  }
}

// ---------------------------------------------------------------- 做技能
function renderMakeSkill(view) {
  view.append($('#tpl-makeskill').content.cloneNode(true));
  document.title = '做技能｜ViralFactory';
  const ed = CAT.editor;

  // sessions under way: open them again
  function renderNow() {
    const now = CAT.works.filter((w) => w.making && !(w.made_skill && CAT.byId[w.made_skill]));
    $('.making-now', view).hidden = !now.length;
    $('.mn-list', view).replaceChildren(...now.map((w) => h('div', { class: 'mn' },
      h('span', { class: `pic${w.w > w.h ? ' wide' : ''}` }, w.poster ? h('img', { src: w.poster, alt: '' }) : null),
      h('b', {}, w.title.replace(/^做技能：/, '')),
      h('small', {}, `${w.making.from === 'video' ? '从参考视频' : '从描述'}，${new Date(w.created * 1000).toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })}`),
      h('button', { class: 'btn', type: 'button', onclick: (ev) => openInEditor('work', w.id, ev.currentTarget) }, w.open ? '去编辑器' : '在编辑器打开'))));
  }
  renderNow();

  // from a reference video
  const fv = $('.way-video', view);
  const drop = $('.drop', fv), input = $('input[type=file]', fv), ref = $('.ref', fv);
  const errV = $('.err', fv), goV = $('.go', fv);
  let upload = null, busy = false;
  const fmt = (s) => (s >= 60 ? `${Math.floor(s / 60)} 分 ${Math.round(s % 60)} 秒` : `${Math.round(s)} 秒`);
  async function take(file) {
    if (!file || busy) return;
    errV.textContent = '';
    if (!/\.(mp4|mov|m4v|webm|mkv)$/i.test(file.name)) { errV.textContent = '参考视频要是 mp4、mov、webm 或 mkv 文件。'; return; }
    busy = true; upload = null;
    drop.classList.add('loading');
    $('.drop-say', drop).textContent = `正在上传 ${file.name}…`;
    try {
      const r = await fetch(`/api/make/upload?name=${encodeURIComponent(file.name)}`, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || `上传失败（${r.status}）`);
      upload = d;
      $('.ref-still', ref).src = d.still || '';
      $('.ref-still', ref).hidden = !d.still;
      $('.ref-still', ref).classList.toggle('wide', d.w > d.h);
      $('.ref-name', ref).textContent = d.name;
      $('.ref-info', ref).textContent = `${fmt(d.duration)}，${d.w}×${d.h}（${RATIO[d.ratio] || d.ratio}）`;
      ref.hidden = false; drop.hidden = true;
    } catch (e) {
      errV.textContent = e.message;
    } finally {
      busy = false;
      drop.classList.remove('loading');
      $('.drop-say', drop).innerHTML = '<b>把视频拖到这里</b>，或者点一下选文件';
    }
  }
  input.addEventListener('change', () => { const f = input.files[0]; input.value = ''; take(f); });
  for (const ev of ['dragenter', 'dragover']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); });
  for (const ev of ['dragleave', 'drop']) drop.addEventListener(ev, () => drop.classList.remove('over'));
  drop.addEventListener('drop', (e) => { e.preventDefault(); take(e.dataTransfer.files[0]); });
  $('.ref-change', ref).addEventListener('click', () => { upload = null; ref.hidden = true; drop.hidden = false; input.click(); });

  async function start(form, body, go, err, label) {
    err.textContent = '';
    go.disabled = true; go.textContent = '正在新建';
    try {
      const r = await fetch('/api/make', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || `没开始（${r.status}）`);
      await load();
      updateBar();
      renderNow();
      const url = editorURL(d.editor.port);
      form.replaceChildren($('.panel-title', form), h('div', { class: 'started' },
        h('h3', {}, 'agent 开始做技能了'),
        h('p', {}, d.sent ? `在编辑器里看它拆镜头。方案出来后，编辑器右边会出一张卡片，你确认了它才写技能、试做。编辑器在端口 ${d.editor.port}，没转发的话先在 VS Code 的端口面板里转发它。`
          : '编辑器已打开，但第一条消息没发出去：在编辑器右边的对话里告诉 agent「照 MAKING.md 开始做技能」。'),
        h('a', { class: 'open', href: url, target: '_blank', rel: 'noopener' }, '打开编辑器'),
        h('p', { class: 'note', style: 'margin-top:12px' }, `项目在 works/${d.work}，之后在这一页的「正在做」和「我的作品」里都能打开。`)));
    } catch (e) {
      err.textContent = e.message;
      go.disabled = false; go.textContent = label;
    }
  }
  fv.addEventListener('submit', (ev) => {
    ev.preventDefault();
    if (busy) { errV.textContent = '视频还在上传。'; return; }
    if (!upload) { errV.textContent = '先放一条参考视频进来。'; drop.focus(); return; }
    const f = fv.elements;
    start(fv, { from: 'video', upload: upload.upload, note: f.note.value, topic: f.topic.value, name: f.name.value }, goV, errV, '开始拆解');
  });

  // from a description
  const fd = $('.way-describe', view);
  fd.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const f = fd.elements, err = $('.err', fd);
    if (f.describe.value.trim().length < 6) { err.textContent = '写几句你想要的视频是什么样的。'; f.describe.focus(); return; }
    start(fd, { from: 'describe', describe: f.describe.value, topic: f.topic.value, name: f.name.value }, $('.go', fd), err, '开始做');
  });

  // from a finished work: the quick path (no agent)
  const list = $('.fw-list', view);
  const done = CAT.works.filter((w) => w.video && !w.making);
  if (!done.length) {
    list.append(h('p', { class: 'note' }, '还没有导出过的作品。用一个技能做一条，导出以后就能在这里存成技能。'));
  }
  for (const w of done.slice(0, 6)) {
    const made = w.made_skill && CAT.byId[w.made_skill];
    list.append(h('div', { class: 'fw' },
      h('span', { class: `pic${w.w > w.h ? ' wide' : ''}` }, w.poster ? h('img', { src: w.poster, alt: '' }) : null),
      h('span', { class: 'fw-t' }, h('b', {}, w.title), h('small', {}, made ? `已经是「${made.name}」` : (CAT.byId[w.template]?.name || ''))),
      made ? h('a', { class: 'btn', href: `#/t/${made.id}` }, '看技能') : h('button', { class: 'btn', type: 'button', onclick: () => makeSkill(w) }, '做成技能')));
  }
  if (done.length > 6) list.append(h('a', { class: 'more', href: '#/works' }, `全部 ${done.length} 条在「我的作品」里`));
  $('[data-import]', view).addEventListener('click', () => $('#import-file').click());
}

async function openInEditor(kind, id, btn) {
  const win = window.open('about:blank', '_blank');
  btn.disabled = true;
  try {
    const r = await fetch('/api/open', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind, id }) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || `打开失败（${r.status}）`);
    if (win) win.location = editorURL(d.editor.port);
    await load();
    route();
  } catch (e) {
    win?.close();
    alert(e.message);
  } finally { btn.disabled = false; }
}

// a finished work → a new skill: its look, voice and shot structure, the film as its example
function makeSkill(w) {
  const d = $('dialog.mk-skill');
  const f = $('form', d);
  const err = $('.err', d);
  f.reset();
  err.textContent = '';
  f.elements.name.value = w.title.slice(0, 16);
  $('.mk-what', d).textContent = `新技能会照着「${w.title}」的画面风格、音色和镜头结构来做，这条片子就是它的示例。之后用它写新题目，或者打包发给别人。`;
  const ok = $('button[value="ok"]', d);
  ok.disabled = false; ok.textContent = '做成技能';
  f.onsubmit = async (ev) => {
    if (ev.submitter?.value !== 'ok') return;
    ev.preventDefault();
    const name = f.elements.name.value.trim();
    if (name.length < 2) { err.textContent = '技能名字写 2–16 个字。'; f.elements.name.focus(); return; }
    ok.disabled = true; ok.textContent = '正在做';
    try {
      const r = await fetch('/api/skill/from-work', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ work: w.id, name, tagline: f.elements.tagline.value.trim() }) });
      const res = await r.json();
      if (!r.ok) throw new Error(res.error || `没做成（${r.status}）`);
      d.close();
      await load();
      location.hash = `#/t/${res.skill}`;
      toast(`「${res.name}」做好了。用它做新视频，或者下载技能包发给别人。`);
    } catch (e) {
      err.textContent = e.message;
      ok.disabled = false; ok.textContent = '做成技能';
    }
  };
  d.showModal();
}

// a package from someone else → your skills (the server checks it holds only text, data, pictures and films)
async function importSkill(file, force = false) {
  if (!file) return;
  if (!/\.zip$/i.test(file.name)) { toast('技能包是一个 .zip 文件。'); return; }
  toast(`正在导入 ${file.name}…`, 0);
  try {
    const r = await fetch(`/api/skill/install${force ? '?force=1' : ''}`, { method: 'POST', headers: { 'Content-Type': 'application/zip' }, body: file });
    const res = await r.json();
    if (r.status === 409 && res.exists) {
      toast('');
      if (confirm(`${res.error}。用导入的这个替换它吗？`)) return importSkill(file, true);
      return;
    }
    if (!r.ok) throw new Error(res.error || `导入失败（${r.status}）`);
    await load();
    if (location.hash === `#/t/${res.skill}`) route(); else location.hash = `#/t/${res.skill}`;
    toast(`导入了「${res.name}」。`);
  } catch (e) {
    toast(`没导入：${e.message}`, 9000);
  }
}

let toastTimer = null;
function toast(msg, ms = 5000) {
  const el = $('.toast');
  clearTimeout(toastTimer);
  el.textContent = msg;
  el.hidden = !msg;
  if (msg && ms) toastTimer = setTimeout(() => { el.hidden = true; }, ms);
}

function playFilm(src) {
  const d = h('dialog', { class: 'play' }, h('video', { src, controls: true, autoplay: true, playsinline: true }));
  d.addEventListener('click', (ev) => { if (ev.target === d) d.close(); });
  d.addEventListener('close', () => d.remove());
  document.body.append(d);
  d.showModal();
}

// ---------------------------------------------------------------- start
$('#q').addEventListener('input', () => {
  if (location.hash && !/^#\/?$/.test(location.hash)) { location.hash = '#/'; return; }
  const g = $('.grid');
  if (g) renderGrid(g);
});
window.addEventListener('hashchange', route);
$('#import').addEventListener('click', () => $('#import-file').click());
$('#import-file').addEventListener('change', (ev) => { const f = ev.target.files[0]; ev.target.value = ''; importSkill(f); });
load().then(route).catch((e) => {
  $('#view').replaceChildren(h('p', { class: 'empty' }, `${e.message}。确认 gallery.py 还在运行，然后刷新。`));
});
