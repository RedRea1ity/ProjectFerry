// The cover is an enhancement: reading and downloading never wait for motion.
// CD bonus track. Keep normal clicks inert; assistive activation has no click count.
(() => {
  const trigger = document.querySelector('.disc-trigger');
  const dialog = document.querySelector('#bonus-track');
  if (!trigger || !dialog?.showModal) return;
  const pictures = dialog.querySelectorAll('.bonus-screen img');
  const letter = dialog.querySelector('.bonus-letter');
  const count = dialog.querySelector('.bonus-count');
  const next = dialog.querySelector('.bonus-next');
  let timer, track = 0, lastTap = null;

  function show(index) {
    clearTimeout(timer);
    track = index;
    pictures[0].hidden = index !== 0;
    pictures[1].hidden = index === 0;
    letter.hidden = index !== 2;
    count.textContent = ['01 / 03', '02 / 03', '03 / 03'][index];
    next.textContent = index === 2 ? '重播 ↺' : '下一轨 ▸';
    if (index < 2) timer = setTimeout(() => { if (dialog.open) show(index + 1); }, index === 0 ? 1800 : 2600);
  }
  function playBonus() {
    if (dialog.open) return;
    lastTap = null;
    dialog.showModal();
    dialog.dispatchEvent(new Event('bonusplay'));
    show(0);
  }
  trigger.disabled = false;
  trigger.addEventListener('click', event => {
    const tap = { time: event.timeStamp, x: event.clientX, y: event.clientY };
    const nearby = lastTap && tap.time - lastTap.time <= 750 &&
      Math.hypot(tap.x - lastTap.x, tap.y - lastTap.y) <= 32;
    if (event.detail === 0 || event.detail >= 2 || nearby) playBonus();
    else lastTap = tap;
  });
  trigger.addEventListener('dblclick', playBonus);
  trigger.addEventListener('pointercancel', () => { lastTap = null; });
  next.addEventListener('click', () => show((track + 1) % 3));
  dialog.addEventListener('close', () => { clearTimeout(timer); if (!dialog.open) trigger.focus({ preventScroll: true }); });
})();

(() => {
  const button = document.querySelector('#fx-switch');
  if (!button) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let off = false;
  try { off = localStorage.getItem('ferry-fx') === 'off'; } catch {}
  function sync() {
    const on = !off && !motion.matches;
    document.documentElement.classList.toggle('fx-on', on);
    button.hidden = false;
    button.disabled = motion.matches;
    button.setAttribute('aria-pressed', String(on));
    button.textContent = motion.matches ? '系统已减弱动态' : `CRT特效：${on ? '开' : '关'}`;
  }
  button.addEventListener('click', () => {
    off = !off;
    try { localStorage.setItem('ferry-fx', off ? 'off' : 'on'); } catch {}
    sync();
  });
  motion.addEventListener('change', sync);
  sync();
})();

(() => {
  // One dock, four boards. Forum reads/writes follow the selected board;
  // the pinned /ferry/ release catalog always uses FerryCatalog.api.
  const BOARDS = {
    ferry: { label: '/ferry/', repo: 'https://github.com/RedRea1ity/ProjectFerry', api: 'https://api.github.com/repos/RedRea1ity/ProjectFerry' },
    scipnet: { label: '/scipnet/', repo: 'https://github.com/RedRea1ity/SCiPNET', api: 'https://api.github.com/repos/RedRea1ity/SCiPNET' },
    alison: { label: '/alison/', repo: 'https://github.com/RedRea1ity/alison-vs-kiseki', api: 'https://api.github.com/repos/RedRea1ity/alison-vs-kiseki' },
    bzzip: { label: '/bzzip/', repo: 'https://github.com/RedRea1ity/bzzip', api: 'https://api.github.com/repos/RedRea1ity/bzzip' }
  };
  let activeBoard = 'ferry';
  try {
    const home = document.body?.dataset?.homeBoard;
    if (home && BOARDS[home]) activeBoard = home;
  } catch {}
  // Per-site memory: a board picked on the hub must not leak into a sibling site.
  const boardKey = document.body?.dataset?.homeBoard
    ? `ferry-bbs-board-${document.body.dataset.homeBoard}` : 'ferry-bbs-board';
  try {
    const savedBoard = localStorage.getItem(boardKey);
    if (BOARDS[savedBoard]) activeBoard = savedBoard;
  } catch {}
  const C = new Proxy(FerryCatalog, {
    get(target, key) {
      if (key === 'repo' || key === 'api') return BOARDS[activeBoard][key];
      return Reflect.get(target, key);
    }
  });
  const $ = s => document.querySelector(s);
  const el = (name, value, cls) => {
    const n = document.createElement(name);
    if (value !== undefined && value !== null) n.textContent = value;
    if (cls) n.className = cls;
    return n;
  };

  const homeBoard = document.body?.dataset?.homeBoard || 'ferry';
  const snapshotEl = $('#ferry-snapshot');
  const snapshot = snapshotEl ? JSON.parse(snapshotEl.textContent) : { when: '', rows: [], notes: {}, labels: {} };
  const allSnapEl = $('#ferry-all-snapshots');
  const allSnapshots = allSnapEl ? JSON.parse(allSnapEl.textContent) : { [homeBoard]: snapshot };

  function normalizeRowsForBoard(boardKey, rows) {
    if (!Array.isArray(rows)) return [];
    if (boardKey !== 'alison') return rows;
    return rows.map(r => {
      if (/^kiseki[-/]/i.test(r.tag)) return { ...r, kind: 'app' };
      if (/^alison[-/]/i.test(r.tag)) return { ...r, kind: 'alison' };
      return r;
    });
  }
  for (const k of Object.keys(allSnapshots)) {
    allSnapshots[k].rows = normalizeRowsForBoard(k, allSnapshots[k].rows || []);
  }

  // --- Inlined Multi-Board Mascot / Emote Asset Helper ---
  const REACT_PACKS = null;
  const ARCHIVE_META = null;
  const getMarseySrc = key => document.querySelector(`img[data-marsey="${key}"]`)?.src || '';
  const getEmoteSrc = (key, boardKey = homeBoard) =>
    document.querySelector(`img[data-emote="${boardKey}:${key}"]`)?.src ||
    document.querySelector(`img[data-emote="${key}"]`)?.src ||
    getMarseySrc(key);

  // --- Theme Switcher ---
  const THEME_COLORS = {
    tomorrow: '#1d1f21',
    yotsuba: '#ffffee',
    'yotsuba-b': '#eef2ff',
    lain: '#0b0e0b'
  };
  const themeSelect = $('#theme-select');
  function applyTheme(theme) {
    const mapped = theme === 'wpl' ? 'tomorrow' : theme;
    const next = THEME_COLORS[mapped] ? mapped : 'tomorrow';
    document.documentElement.dataset.theme = next;
    if (themeSelect) themeSelect.value = next;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', THEME_COLORS[next]);
    try { localStorage.setItem('ferry-theme', next); } catch {}
  }
  applyTheme(document.documentElement.dataset.theme || 'tomorrow');
  themeSelect?.addEventListener('change', () => applyTheme(themeSelect.value));

  // --- Tap-to-Reveal 4chan Black-Bar Spoilers on Mobile ---
  document.querySelectorAll('.spoiler').forEach(sp => {
    sp.addEventListener('click', () => sp.classList.toggle('is-revealed'));
  });

  // --- Board Toast & Marsey Sticker Quips ---
  const toastEl = $('#board-toast');
  const QUIPS = {
    smug: [
      '>be me，导出 ferry_tl.tsv 自己手翻完标题画面，零额度一键重打包成功。kino. 别来抢 OP 沙发。',
      '>别人熬夜翻的字一个都不敢碰；正主回来自己滚（自我削除谢谢喵）。',
      '>24×24 点阵新字直接给你现渲写进 KNJ_ALL.KNJ 了，这把稳了。'
    ],
    panic: [
      '>没备份原游戏目录直接按写回，结果 1997 年老光盘镜像当场冒烟…… IT\'S SO OVER',
      '>把 {LV_FN} 和控制码一起喂给机翻？恭喜，女主从头到尾都叫「□□」了。',
      '>正在塞班/黑莓古董二进制里打捞 Shift-JIS 乱码，谁把我的 3.5 寸软盘拔了？！'
    ],
    shill: [
      '>/ferry/ 招工：别只当 lurker，拿船票把盘里吃灰生肉拖进来测一遍。',
      '>Alpha 测试版不保证每台古董实机都肯开机认盘，副本试写完速去 /bbs/ 报信。',
      '>已经硬塞了 35 种奇异搞笑引擎进去了，作者半夜想起来哪台老古董还会继续塞。'
    ]
  };
  const BOARD_NOTES = {
    index: { icon: 'shill', text: '>/index/ 全仓库目录已展开：主推在置顶串领船票，另外三块分板按各自 README 排队，别串台。' },
    scipnet: { icon: 'smug', text: '>【RAISA 档案摘录】/scipnet/ 已归档：13 语言站 × 17 分部解耦，Level 3 权限，访问记录已保存 [数据删除]。' },
    alison: { icon: 'panic', text: '>【访谈 2565-K】/alison/ 台面下双线对撞：轨迹表情包占 2 席、艾莉森 1 席。没有那个必要。' },
    bzzip: { icon: 'shill', text: '>【SCP-3045 特殊收容措施】/bzzip/ 与 /scipnet/ 同属基金会；严禁用于任何直接提及蜜蜂的媒体文件。' },
    ferry: { icon: 'smug', text: '>/ferry/ 置顶：先体检再校对，先留原档再上船，别逼卡戎下水捞人（不备份直接 Sage）。' },
    app: { icon: 'shill', text: '>/l10n/ 过滤已开：桌面端通用游戏黑作坊——视觉小说、独立游、掌机与复古镜像。' },
    bridge: { icon: 'smug', text: '>/mc/ 过滤已开：Forge 1.20.1 物品悬浮提示已实机验明正身；聊天栏还在画饼。' },
    pc98: { icon: 'panic', text: '>/pc98/ 电波区：.hdi/.fdi/.nhd 镜像 + 内置点阵字库修补，务必先复制副本！' },
    jvav: { icon: 'shill', text: '>/jvav/ 功能机考古：纯标准库重建 .class CONSTANT_Utf8 常量池并同步改写 .jad 字节数。' },
    symbian: { icon: 'panic', text: '>/symbian/ 停尸房：塞班 S60 与黑莓 .cod/.bar 缺实机验证，能打出包和能开机是两码事。' },
    saturn: { icon: 'shill', text: '>/saturn/ 考古区：土星/PS1/PS2 .chd + N64 CIC 硬件 CRC 重算，冷门字库直接丢 Thingy .tbl。' },
    rawbin: { icon: 'panic', text: '>/rawbin/ 盲扫禁区：单文件超过 64MB 或光盘镜像别往 rawbin 里丢，先用 Thingy .tbl 相对搜索。' },
    kusoge: { icon: 'smug', text: '>/kusoge/ 电波老游收容所：专门拯救汉化组永远不会开坑的那一万部奇异搞笑生肉。' },
    bbs: { icon: 'smug', text: '>/bbs/ 匿名版可切四个分部对线，挂 GitHub ID 顶着头像发串；别拿换板当换马甲 (no samefagging)。' }
  };
  const quipIdx = Object.create(null);

  function showToast(iconKey, text) {
    if (!toastEl) return;
    const frag = document.createDocumentFragment();
    const src = getEmoteSrc(iconKey);
    if (src) {
      const img = document.createElement('img');
      img.src = src;
      img.alt = '';
      img.className = 'toast-icon';
      frag.append(img);
    }
    frag.append(document.createTextNode(text));
    toastEl.replaceChildren(frag);
  }

  document.querySelectorAll('[data-marsey-btn]').forEach(btn => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.marseyBtn;
      const list = QUIPS[key] || Object.values(QUIPS)[0] || [];
      if (!list.length) return;
      const idx = (quipIdx[key] || 0) % list.length;
      quipIdx[key] = (quipIdx[key] || 0) + 1;
      showToast(key, list[idx]);
      if (key === 'alison_meme') window.__alisonBreach?.bump?.();
    });
  });

  // --- Rotating 4chan-style Chaos Banner ---
  const bannerBox = $('#banner-box');
  const bannerImg = $('#banner-img');
  const bannerSlide = $('#banner-slide');
  const bannerHint = $('#banner-hint');
  const SLIDES = [
    null,
    {
      cls: 'slide-2',
      marsey: 'panic',
      title: "IT'S SO OVER // 动手前不备份原档的后果",
      sub: '>没复制副本就原地覆写？卡戎马西猫正在把你的存档和软盘一起捞起来'
    },
    {
      cls: 'slide-3',
      marsey: 'shill',
      title: 'STOP PLAYING RAW KUSOGE // 35+ 邪典引擎上船',
      sub: '>PC-98 · Leaf LVNS3 · 土星/PS1/PS2 · N64 · jvav · 塞班 · 黑莓'
    },
    {
      cls: 'slide-4',
      marsey: 'smug',
      title: 'ZERO TOKEN LOOP // 零额度双语表手翻回录 · BASED',
      sub: '>先导出 ferry_tl.tsv 把标题画面改明白，没缺字没出框再谈全篇'
    }
  ];
  const BANNER_MS = 4500;
  let slideIdx = 0;
  let bannerTimer = null;
  let bannerPaused = false;

  function renderBanner() {
    if (!bannerBox || !bannerImg || !bannerSlide) return;
    const slide = SLIDES[slideIdx];
    if (!slide) {
      bannerImg.hidden = false;
      bannerSlide.hidden = true;
      bannerSlide.replaceChildren();
    } else {
      bannerImg.hidden = true;
      bannerSlide.hidden = false;
      bannerSlide.className = `banner-slide ${slide.cls}`;
      const frag = document.createDocumentFragment();
      const src = getEmoteSrc(slide.emote || slide.marsey);
      if (src) {
        const img = document.createElement('img');
        img.src = src;
        img.alt = '';
        img.className = 'banner-slide-art';
        frag.append(img);
      }
      const copy = el('div', '', 'banner-slide-copy');
      copy.append(el('strong', slide.title), el('span', slide.sub));
      frag.append(copy);
      bannerSlide.replaceChildren(frag);
    }
    if (bannerHint) bannerHint.textContent = `[BANNER ${slideIdx + 1}/${SLIDES.length} · AUTO · CLICK]`;
  }
  function scheduleBanner() {
    clearInterval(bannerTimer);
    bannerTimer = setInterval(() => {
      if (!bannerPaused && !document.hidden) {
        slideIdx = (slideIdx + 1) % SLIDES.length;
        renderBanner();
      }
    }, BANNER_MS);
  }
  bannerBox?.addEventListener('mouseenter', () => { bannerPaused = true; });
  bannerBox?.addEventListener('mouseleave', () => { bannerPaused = false; });
  bannerBox?.addEventListener('focusin', () => { bannerPaused = true; });
  bannerBox?.addEventListener('focusout', () => { bannerPaused = false; });
  bannerBox?.addEventListener('click', () => {
    slideIdx = (slideIdx + 1) % SLIDES.length;
    renderBanner();
    scheduleBanner();
  });
  scheduleBanner();

  // --- Click-to-Expand Imageboard Thumbnails ---
  document.querySelectorAll('.ib-thumb[data-expandable]').forEach(fig => {
    const state = fig.querySelector('.thumb-state');
    const toggle = e => {
      e.preventDefault();
      const open = fig.classList.toggle('is-expanded');
      if (state) state.textContent = open ? '[点击收起]' : '[点击放大]';
    };
    fig.querySelector('.thumb-btn')?.addEventListener('click', toggle);
    fig.querySelector('.thumb-toggle')?.addEventListener('click', toggle);
  });

  // --- Local Forum Upvote/Downvote + Meme Reaction Pills ---
  const REACT_KEY = 'ferry-marsey-reacts-v1';
  const REACT_HINT = '马西猫表态';
  const VOTE_DEF = {
    up: { emote: 'smug', label: '顶 · 已过河', base: 19 },
    down: { emote: 'panic', label: '踩 · 炸档红温', base: 4 }
  };
  const REACT_DEFS = [
    { id: 'ticket', marsey: 'shill', label: '发船票 BASED', base: 14 },
    { id: 'panic', marsey: 'panic', label: '红温了 OVER', base: 5 },
    { id: 'smug', marsey: 'smug', label: '已过河 KINO', base: 23 }
  ];
  function readReacts() {
    try { return JSON.parse(localStorage.getItem(REACT_KEY) || '{}'); } catch { return {}; }
  }
  function saveReacts(map) {
    try { localStorage.setItem(REACT_KEY, JSON.stringify(map)); } catch {}
  }
  function mountReactions(container, targetId, boardKey) {
    if (!container) return;
    const rawBk = boardKey || container.dataset.reactBoard || homeBoard;
    const bk = (rawBk && rawBk !== 'home' && REACT_PACKS?.[rawBk]) ? rawBk : homeBoard;
    const pack = REACT_PACKS?.[bk] || { votes: VOTE_DEF, reacts: REACT_DEFS, hint: REACT_HINT };
    const voteDef = pack.votes || VOTE_DEF;
    const reactList = pack.reacts || REACT_DEFS;
    const saved = readReacts();
    const active = saved[targetId] || {};
    const frag = document.createDocumentFragment();

    // Upvote / Downvote pair (mutually exclusive)
    if (voteDef && voteDef.up && voteDef.down) {
      const pair = el('div', '', 'vote-pair');
      const upDef = voteDef.up;
      const downDef = voteDef.down;
      const mkVote = (kind, def, arrow) => {
        const activeVote = active.vote === kind;
        const btn = el('button', '', `vote-btn is-${kind}`);
        btn.type = 'button';
        btn.setAttribute('aria-pressed', String(activeVote));
        const src = getEmoteSrc(def.emote, bk);
        if (src) {
          const img = document.createElement('img');
          img.src = src;
          img.alt = '';
          img.className = 'vote-icon';
          btn.append(img);
        }
        const lbl = el('span', `${arrow} ${def.label}`);
        const cnt = el('b', String(def.base + (activeVote ? 1 : 0)));
        btn.append(lbl, cnt);
        return { btn, cnt, def, kind };
      };
      const up = mkVote('up', upDef, '▲');
      const down = mkVote('down', downDef, '▼');
      const syncPair = voteVal => {
        up.btn.setAttribute('aria-pressed', String(voteVal === 'up'));
        up.cnt.textContent = String(up.def.base + (voteVal === 'up' ? 1 : 0));
        down.btn.setAttribute('aria-pressed', String(voteVal === 'down'));
        down.cnt.textContent = String(down.def.base + (voteVal === 'down' ? 1 : 0));
      };
      for (const side of [up, down]) {
        side.btn.addEventListener('click', () => {
          const cur = readReacts();
          cur[targetId] ??= {};
          const next = cur[targetId].vote === side.kind ? '' : side.kind;
          cur[targetId].vote = next;
          saveReacts(cur);
          syncPair(next);
        });
      }
      pair.append(up.btn, down.btn);
      frag.append(pair, el('span', '', 'react-sep'));
    }

    for (const def of reactList) {
      const pressed = !!active[def.id];
      const pill = el('button', '', 'react-pill');
      pill.type = 'button';
      pill.setAttribute('aria-pressed', String(pressed));
      const src = getEmoteSrc(def.emote || def.marsey, bk);
      if (src) {
        const img = document.createElement('img');
        img.src = src;
        img.alt = '';
        pill.append(img);
      }
      const lbl = el('span', def.label);
      const count = el('b', String(def.base + (pressed ? 1 : 0)));
      pill.append(lbl, count);
      pill.addEventListener('click', () => {
        const cur = readReacts();
        cur[targetId] ??= {};
        const next = !cur[targetId][def.id];
        cur[targetId][def.id] = next;
        saveReacts(cur);
        pill.setAttribute('aria-pressed', String(next));
        count.textContent = String(def.base + (next ? 1 : 0));
        if (next && def.id === 'breach' && homeBoard === 'alison') window.__alisonBreach?.bump?.();
      });
      frag.append(pill);
    }
    container.replaceChildren(frag);
  }
  document.querySelectorAll('.marsey-react-bar[data-react-id]').forEach(bar => {
    mountReactions(bar, bar.dataset.reactId, bar.dataset.reactBoard);
  });

  // --- Multi-Project Release Archive, Filters, Catalog Mode & Broadcast Ticker ---
  let pick = 'all';
  let archiveBoard = homeBoard;
  const archiveFetched = Object.create(null);
  const filters = $('#filters');
  const chainEl = $('#chain');
  const viewToggle = $('#view-toggle');

  if (filters) {
    filters.hidden = !filters.querySelector('button');
    filters.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (b) {
        pick = b.dataset.pick;
        filter();
      }
    });
  }

  viewToggle?.addEventListener('click', () => {
    if (!chainEl) return;
    const catalog = chainEl.classList.toggle('is-catalog');
    viewToggle.setAttribute('aria-pressed', String(catalog));
    viewToggle.textContent = catalog ? '[切回列表模式]' : '[切换图录 /catalog]';
  });

  document.querySelectorAll('.board-links a[data-board]').forEach(link => {
    link.addEventListener('click', () => {
      const b = link.dataset.board;
      if (b === 'app' || b === 'bridge') {
        pick = b;
        filter();
      }
      const note = BOARD_NOTES[b];
      if (note) showToast(note.emote || note.icon, note.text);
    });
  });

  function filter() {
    let count = 0;
    for (const row of document.querySelectorAll('#chain li')) {
      row.hidden = pick !== 'all' && row.dataset.kind !== pick;
      if (!row.hidden) count++;
    }
    const empty = $('#archive-empty');
    if (empty) empty.hidden = count > 0;
    filters?.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pick === pick)));
  }

  function renderArchive(boardKey = archiveBoard) {
    const snap = allSnapshots[boardKey] || { when: '', rows: [], notes: {}, labels: {} };
    const meta = ARCHIVE_META?.[boardKey];
    const bInfo = BOARDS[boardKey] || BOARDS[homeBoard];

    document.querySelectorAll('[data-arc-board]').forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.dataset.arcBoard === boardKey));
    });

    if (meta) {
      const ch = $('#archive .chapter');
      if (ch && meta.chapter) ch.textContent = meta.chapter;
      const tit = $('#arc-title');
      if (tit && meta.title) tit.textContent = meta.title;
      const intro = $('#archive-intro-text');
      if (intro && meta.intro) intro.textContent = meta.intro;
      const empty = $('#archive-empty');
      if (empty && meta.empty) empty.textContent = meta.empty;
      if (filters) {
        if (Array.isArray(meta.filters) && meta.filters.length) {
          const frag = document.createDocumentFragment();
          for (const f of meta.filters) {
            const btn = el('button', f.label);
            btn.type = 'button';
            btn.dataset.pick = f.pick;
            btn.setAttribute('aria-pressed', String(f.pick === 'all'));
            frag.append(btn);
          }
          filters.replaceChildren(frag);
          filters.hidden = false;
        } else {
          filters.replaceChildren();
          filters.hidden = true;
        }
      }
    }

    const allLink = $('#archive-all-link');
    if (allLink && bInfo) allLink.href = `${bInfo.repo}/releases`;

    pick = 'all';
    if (chainEl) {
      chainEl.innerHTML = FerryCatalog.chain(snap.rows || [], snap.notes || {}, snap.labels || {}, {
        repo: bInfo.repo,
        board: boardKey
      });
    }
    filter();

    const statusEl = $('#catalog-status');
    if (statusEl) {
      statusEl.textContent = archiveFetched[boardKey]
        ? `${bInfo.label} 已与 GitHub 发行目录同步`
        : `${bInfo.label} 本地快照 · ${snap.when || '—'}`;
    }
  }

  async function setArchiveBoard(boardKey) {
    if (!BOARDS[boardKey]) return;
    archiveBoard = boardKey;
    renderArchive(boardKey);
    if (!isOnline || archiveFetched[boardKey]) return;
    try {
      const rs = await fetchBoardReleases(boardKey);
      let notes = allSnapshots[boardKey]?.notes || {};
      let labels = allSnapshots[boardKey]?.labels || {};
      try {
        const md = await fetchBoardReadme(boardKey);
        notes = C.readNotes(md);
        labels = C.readLabels(md);
      } catch {}
      const prevRows = allSnapshots[boardKey]?.rows || [];
      const finalRows = (!rs.length && prevRows.length && boardKey !== 'bzzip') ? prevRows : rs;
      allSnapshots[boardKey] = {
        when: FerryCatalog.date(new Date().toISOString()).slice(0, 10),
        rows: finalRows,
        notes,
        labels
      };
      archiveFetched[boardKey] = true;
      if (archiveBoard === boardKey) renderArchive(boardKey);
    } catch {}
  }

  function syncTickerSpeed() {
    const track = $('#broadcast-track');
    if (!track) return;
    const groups = track.querySelectorAll('.ticker-group');
    const first = groups[0];
    const second = groups[1];
    if (!first || !second) return;
    if (!track.dataset.baseTicker) track.dataset.baseTicker = first.innerHTML;
    const base = track.dataset.baseTicker;
    first.innerHTML = base;
    second.innerHTML = base;
    const minW = (track.closest('.ticker')?.clientWidth || 900) + 64;
    let repeats = 1;
    while (first.getBoundingClientRect().width < minW && repeats < 4) {
      first.insertAdjacentHTML('beforeend', base);
      second.insertAdjacentHTML('beforeend', base);
      repeats++;
    }
    const w = first.getBoundingClientRect().width || 900;
    const secs = Math.max(16, Math.min(85, Math.round(w / 55)));
    track.style.setProperty('--ticker-dur', `${secs}s`);
  }

  function display(rows, notes, labels = {}) {
    const track = $('#broadcast-track');
    if (track) {
      track.innerHTML = C.broadcast(rows, notes, labels);
      delete track.dataset.baseTicker;
    }
    const headEl = $('#release-head');
    if (headEl) headEl.innerHTML = C.head(rows, labels);
    allSnapshots[homeBoard] = {
      when: snapshot.when || FerryCatalog.date(new Date().toISOString()).slice(0, 10),
      rows: normalizeRowsForBoard(homeBoard, rows),
      notes,
      labels
    };
    if (archiveBoard === homeBoard) renderArchive(homeBoard);
    const notesEl = $('#readme-notes');
    if (notesEl) notesEl.innerHTML = C.noteHTML(notes, rows.find(x => x.kind === 'app')?.tag);
    requestAnimationFrame(syncTickerSpeed);
  }
  syncTickerSpeed();
  window.addEventListener('resize', () => requestAnimationFrame(syncTickerSpeed));

  // --- Safe Greentext & Quotelink Body Renderer (zero innerHTML) ---
  function appendLineWithQuotes(parent, line) {
    const re = />>\d+F?/g;
    let last = 0;
    let match;
    while ((match = re.exec(line)) !== null) {
      if (match.index > last) {
        parent.append(document.createTextNode(line.slice(last, match.index)));
      }
      parent.append(el('span', match[0], 'quotelink'));
      last = match.index + match[0].length;
    }
    if (last < line.length) {
      parent.append(document.createTextNode(line.slice(last)));
    }
  }

  function renderFormattedBody(rawText) {
    const trimmed = (rawText || '').trim();
    const body = trimmed
      ? trimmed.slice(0, 1800) + (trimmed.length > 1800 ? '\n……（正文较长，请点右上角查看完整原文）' : '')
      : '（没有正文内容）';
    const p = el('p', '', 'post-text');
    const lines = body.split(/\r?\n/);
    lines.forEach((line, idx) => {
      if (/^>(?!>)/.test(line)) {
        const span = el('span', '', 'greentext');
        appendLineWithQuotes(span, line);
        p.append(span);
      } else {
        appendLineWithQuotes(p, line);
      }
      if (idx + 1 < lines.length) p.append(document.createTextNode('\n'));
    });
    return p;
  }

  function insertGreentext(ta) {
    if (!ta) return;
    const start = ta.selectionStart ?? ta.value.length;
    const val = ta.value;
    const lineStart = val.lastIndexOf('\n', Math.max(0, start - 1)) + 1;
    ta.value = `${val.slice(0, lineStart)}>${val.slice(lineStart)}`;
    ta.focus();
    ta.setSelectionRange(start + 1, start + 1);
  }

  document.querySelectorAll('.quote-helper-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const target = document.getElementById(btn.dataset.target);
      insertGreentext(target);
    });
  });

  // --- GitHub Identity & Forum Avatar System ---
  const USER_KEY = 'ferry-gh-user-v1';
  const TOKEN_KEY = 'ferry-gh-token-v1';

  let ghUser = null;
  let ghToken = '';

  function safeAvatarUrl(url) {
    if (typeof url !== 'string') return '';
    try {
      const u = new URL(url);
      if (u.protocol !== 'https:' || u.hostname !== 'avatars.githubusercontent.com') return '';
      u.searchParams.set('s', '96');
      return u.toString();
    } catch {
      return '';
    }
  }

  function profileUrl(login) {
    return `https://github.com/${encodeURIComponent(login)}`;
  }

  function loadAuth() {
    try {
      const raw = sessionStorage.getItem(USER_KEY) || localStorage.getItem(USER_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed.login === 'string' && parsed.login) {
          ghUser = {
            login: parsed.login,
            name: parsed.name || '',
            avatar_url: safeAvatarUrl(parsed.avatar_url),
            mode: parsed.mode === 'token' ? 'token' : 'handle'
          };
        }
      }
      ghToken = sessionStorage.getItem(TOKEN_KEY) || localStorage.getItem(TOKEN_KEY) || '';
      if (ghUser && ghUser.mode === 'token' && !ghToken) {
        ghUser.mode = 'handle';
      }
    } catch {
      ghUser = null;
      ghToken = '';
    }
  }

  function saveAuth(user, token, sessionOnly) {
    ghUser = user;
    ghToken = token || '';
    try {
      sessionStorage.removeItem(USER_KEY);
      sessionStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
      localStorage.removeItem(TOKEN_KEY);
      if (user) {
        const store = (token && sessionOnly) ? sessionStorage : localStorage;
        store.setItem(USER_KEY, JSON.stringify(user));
        if (token) store.setItem(TOKEN_KEY, token);
      }
    } catch {}
  }

  function clearAuth() {
    saveAuth(null, '', true);
    renderUserState();
  }

  function makeAvatar(user, sizeClass = '', boardKey = activeBoard) {
    const box = el('span', '', `avatar-box${sizeClass ? ' ' + sizeClass : ''}${user ? '' : ' avatar-guest'}`);
    if (!user) {
      const guestMarsey = getEmoteSrc('guest', boardKey) || getMarseySrc('smug');
      if (guestMarsey) {
        const img = document.createElement('img');
        img.src = guestMarsey;
        img.alt = 'Anonymous';
        box.append(img);
      } else {
        box.textContent = '?';
      }
      return box;
    }
    const src = safeAvatarUrl(user.avatar_url);
    const initial = (user.login || '?').slice(0, 1).toUpperCase();
    if (src) {
      const img = document.createElement('img');
      img.src = src;
      img.alt = `${user.login} 的 GitHub 头像`;
      img.loading = 'lazy';
      img.decoding = 'async';
      img.referrerPolicy = 'no-referrer';
      img.addEventListener('error', () => {
        img.remove();
        box.textContent = initial;
      }, { once: true });
      box.append(img);
    } else {
      box.textContent = initial;
    }
    return box;
  }

  function makeAuthorCol(user, opts = {}) {
    const col = el('div', '', 'post-author');
    col.append(makeAvatar(user, 'avatar-lg', opts.boardKey || activeBoard));
    if (user && user.login) {
      const link = el('a', user.login, 'post-author-name');
      link.href = profileUrl(user.login);
      link.target = '_blank';
      link.rel = 'noopener';
      col.append(link);
    } else {
      col.append(el('span', 'Anonymous', 'post-author-name'));
    }

    const badges = el('div', '', 'post-badges');
    if (opts.isOwner) badges.append(el('span', '## 站长', 'user-badge badge-owner'));
    if (opts.isOp) badges.append(el('span', 'OP', 'user-badge badge-op'));
    if (opts.isMe) badges.append(el('span', 'YOU', 'user-badge badge-me'));
    if (opts.modeBadge) badges.append(el('span', opts.modeBadge, 'user-badge badge-mode'));
    if (badges.childElementCount) col.append(badges);

    if (opts.showLoginBtn && !user) {
      const btn = el('button', '[绑定 GitHub]', 'win-btn win-btn-sm');
      btn.type = 'button';
      btn.addEventListener('click', openLoginDialog);
      col.append(btn);
    }
    return col;
  }

  const req = async (url, opts = {}) => {
    const { raw = false, method = 'GET', body, token } = opts;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 14000);
    const headers = {
      Accept: raw ? 'text/plain' : 'application/vnd.github+json'
    };
    const activeToken = token !== undefined ? token : (url.startsWith('https://api.github.com/') ? ghToken : '');
    if (activeToken) headers.Authorization = `Bearer ${activeToken}`;
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    try {
      const res = await fetch(url, {
        method,
        credentials: 'omit',
        signal: ctrl.signal,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined
      });
      if (!res.ok) {
        const err = Error(`HTTP ${res.status}`);
        err.status = res.status;
        throw err;
      }
      return raw ? await res.text() : await res.json();
    } finally {
      clearTimeout(timer);
    }
  };

  function renderComposerAuthor(target) {
    if (!target) return;
    const col = makeAuthorCol(ghUser, {
      isMe: !!ghUser,
      modeBadge: ghUser ? (ghUser.mode === 'token' ? '直发' : 'GitHub') : '',
      boardKey: activeBoard
    });
    if (!ghUser) {
      const btn = el('button', '[绑定 GitHub]', 'win-btn win-btn-sm');
      btn.type = 'button';
      btn.addEventListener('click', openLoginDialog);
      col.append(btn);
    }
    target.replaceChildren(...col.childNodes);
  }

  function renderUserState() {
    const bar = $('#bbs-userbar');
    if (bar) {
      bar.replaceChildren();
      const card = el('div', '', 'bbs-user-card');
      card.append(makeAvatar(ghUser, '', activeBoard));
      const meta = el('div', '', 'bbs-user-meta');
      const ops = el('div', '', 'bbs-user-ops');

      if (ghUser) {
        const title = el('strong', '');
        const link = el('a', `@${ghUser.login}`);
        link.href = profileUrl(ghUser.login);
        link.target = '_blank';
        link.rel = 'noopener';
        title.append(link);
        if (ghUser.name && ghUser.name !== ghUser.login) {
          title.append(document.createTextNode(` (${ghUser.name})`));
        }
        title.append(el('span', ghUser.mode === 'token' ? '站内直发已就绪' : 'GitHub 身份已绑定', 'user-badge badge-mode'));
        meta.append(title);
        meta.append(el('small', ghUser.mode === 'token'
          ? '已通过 GitHub Token 鉴权，可直接在下方讨论串发表主题或楼层回复。'
          : '回帖栏与发帖栏已挂载你的 GitHub 头像与用户名；提交时将跳转 GitHub 完成发布。'));

        const writeBtn = el('button', '[写新反馈]', 'win-btn win-btn-sm');
        writeBtn.type = 'button';
        writeBtn.addEventListener('click', () => toggleNewTopic(true));
        const switchBtn = el('button', '[切换账号…]', 'win-btn win-btn-sm');
        switchBtn.type = 'button';
        switchBtn.addEventListener('click', openLoginDialog);
        const outBtn = el('button', '[退出]', 'win-btn win-btn-sm');
        outBtn.type = 'button';
        outBtn.addEventListener('click', clearAuth);
        ops.append(writeBtn, switchBtn, outBtn);
      } else {
        meta.append(el('strong', 'Anonymous（未绑定 GitHub Tripcode）'));
        meta.append(el('small', '挂上 GitHub ID 或 Token 后，讨论串与回帖栏将展示你的 GitHub 头像与用户名。'));
        const loginBtn = el('button', '[绑定 GitHub Tripcode…]', 'win-btn');
        loginBtn.id = 'bbs-login-btn';
        loginBtn.type = 'button';
        loginBtn.addEventListener('click', openLoginDialog);
        ops.append(loginBtn);
      }

      card.append(meta);
      bar.append(card, ops);
    }

    renderComposerAuthor($('#new-topic-author'));
    const newSubmit = $('#new-topic-submit');
    if (newSubmit) {
      newSubmit.textContent = (ghUser && ghUser.mode === 'token') ? '直接发表到 GitHub Issues' : '前往 GitHub 预填发表 ↗';
    }

    document.querySelectorAll('.reply-compose-author').forEach(node => renderComposerAuthor(node));
    document.querySelectorAll('.reply-submit-btn').forEach(btn => {
      btn.textContent = (ghUser && ghUser.mode === 'token') ? '直接回复此串' : '复制内容并去 GitHub 回复 ↗';
    });
  }

  // --- Imageboard GitHub Login Dialog ---
  const dlg = $('#gh-login-dialog');
  const dlgClose = $('#gh-dlg-close');
  const dlgStatus = $('#gh-dlg-status');
  const handleForm = $('#gh-handle-form');
  const tokenForm = $('#gh-token-form');
  const handleInput = $('#gh-handle-input');
  const tokenInput = $('#gh-token-input');
  const tokenSession = $('#gh-token-session');
  const tabs = document.querySelectorAll('.dlg-tabs [role="tab"]');

  function setDlgStatus(msg, isErr = false) {
    if (!dlgStatus) return;
    dlgStatus.textContent = msg || '';
    dlgStatus.classList.toggle('is-err', isErr);
  }

  function switchTab(mode) {
    tabs.forEach(t => t.setAttribute('aria-selected', String(t.dataset.mode === mode)));
    if (handleForm) handleForm.hidden = mode !== 'handle';
    if (tokenForm) tokenForm.hidden = mode !== 'token';
    setDlgStatus('');
  }

  tabs.forEach(t => t.addEventListener('click', () => switchTab(t.dataset.mode)));

  function openLoginDialog() {
    if (!dlg) return;
    setDlgStatus('');
    if (handleInput && ghUser?.login) handleInput.value = ghUser.login;
    if (tokenInput) tokenInput.value = '';
    if (typeof dlg.showModal === 'function') {
      if (!dlg.open) dlg.showModal();
    } else {
      dlg.setAttribute('open', '');
    }
    const activeInput = handleForm?.hidden ? tokenInput : handleInput;
    activeInput?.focus();
  }

  function closeLoginDialog() {
    if (!dlg) return;
    if (typeof dlg.close === 'function' && dlg.open) dlg.close();
    else dlg.removeAttribute('open');
  }

  dlgClose?.addEventListener('click', closeLoginDialog);
  dlg?.addEventListener('click', e => {
    if (e.target === dlg) closeLoginDialog();
  });

  handleForm?.addEventListener('submit', async e => {
    e.preventDefault();
    const raw = (handleInput?.value || '').trim().replace(/^@/, '');
    if (!/^[a-z\d](?:[a-z\d]|-(?=[a-z\d])){0,38}$/i.test(raw)) {
      setDlgStatus('请输入有效的 GitHub 用户名（字母、数字或连字符）。', true);
      return;
    }
    setDlgStatus(`正在向 GitHub 查询 @${raw} 的头像与资料……`);
    try {
      const u = await req(`https://api.github.com/users/${encodeURIComponent(raw)}`, { token: '' });
      const user = {
        login: String(u.login || raw),
        name: String(u.name || ''),
        avatar_url: safeAvatarUrl(u.avatar_url),
        mode: 'handle'
      };
      saveAuth(user, '', false);
      renderUserState();
      setDlgStatus(`已绑定 @${user.login}！`);
      setTimeout(closeLoginDialog, 260);
    } catch (err) {
      setDlgStatus(err.status === 404
        ? `未找到 GitHub 用户 @${raw}，请检查拼写。`
        : '暂时无法连接 GitHub 接口，请稍后重试。', true);
    }
  });

  tokenForm?.addEventListener('submit', async e => {
    e.preventDefault();
    const tok = (tokenInput?.value || '').trim();
    if (!tok) {
      setDlgStatus('请输入 GitHub Token。', true);
      return;
    }
    setDlgStatus('正在向 GitHub 验证令牌并读取头像……');
    try {
      const u = await req('https://api.github.com/user', { token: tok });
      const user = {
        login: String(u.login || ''),
        name: String(u.name || ''),
        avatar_url: safeAvatarUrl(u.avatar_url),
        mode: 'token'
      };
      if (!user.login) throw Error('invalid user');
      saveAuth(user, tok, !!tokenSession?.checked);
      renderUserState();
      setDlgStatus(`登录成功：@${user.login}（站内直发已启用）`);
      setTimeout(() => {
        closeLoginDialog();
        forum();
      }, 280);
    } catch (err) {
      setDlgStatus(err.status === 401
        ? 'Token 无效或已过期，请重新生成后再试。'
        : '验证失败，请检查网络或令牌权限。', true);
    }
  });

  // --- New Topic Composer ---
  const newTopicBox = $('#new-topic-box');
  const newTopicBtn = $('#bbs-new-btn');
  const newTopicForm = $('#new-topic-form');
  const newTopicCancel = $('#new-topic-cancel');
  const newTopicTitle = $('#new-topic-title');
  const newTopicBody = $('#new-topic-body');
  const newTopicStatus = $('#new-topic-status');

  function toggleNewTopic(forceOpen) {
    if (!newTopicBox) return;
    const next = forceOpen === undefined ? newTopicBox.hidden : !!forceOpen;
    newTopicBox.hidden = !next;
    if (next) {
      renderComposerAuthor($('#new-topic-author'));
      newTopicTitle?.focus();
    }
  }

  newTopicBtn?.addEventListener('click', () => toggleNewTopic());
  newTopicCancel?.addEventListener('click', () => {
    toggleNewTopic(false);
    if (newTopicStatus) newTopicStatus.textContent = '';
  });

  newTopicForm?.addEventListener('submit', async e => {
    e.preventDefault();
    const title = (newTopicTitle?.value || '').trim();
    const body = (newTopicBody?.value || '').trim();
    if (!title || !body) return;

    if (ghUser && ghUser.mode === 'token' && ghToken) {
      if (newTopicStatus) newTopicStatus.textContent = '正在提交到 GitHub Issues……';
      try {
        const created = await req(`${C.api}/issues`, {
          method: 'POST',
          body: { title, body }
        });
        if (newTopicTitle) newTopicTitle.value = '';
        if (newTopicBody) newTopicBody.value = '';
        if (newTopicStatus) newTopicStatus.textContent = `已发表 #${created.number}！`;
        setTimeout(() => {
          toggleNewTopic(false);
          if (newTopicStatus) newTopicStatus.textContent = '';
          forum();
        }, 500);
      } catch (err) {
        if (newTopicStatus) {
          newTopicStatus.textContent = err.status === 403 || err.status === 404
            ? 'Token 缺少写入 Issues 权限，请检查 public_repo / Issues 写权限。'
            : '提交失败，可点右上角「GitHub 发帖 ↗」手动发表。';
        }
      }
      return;
    }

    const url = `${C.repo}/issues/new?title=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
    window.open(url, '_blank', 'noopener');
    if (newTopicStatus) {
      newTopicStatus.textContent = '已在新标签页打开 GitHub 发帖页，提交后点上方「刷新线程」即可同步显示你的头像与主题。';
    }
  });

  // --- Imageboard Post Floor Builder ---
  function buildPostRow(post, { floor, opLogin, issueUrl, onQuote, reactId, boardKey }) {
    const bk = boardKey || activeBoard;
    const u = post.user ? {
      login: String(post.user.login || 'GitHub 用户'),
      avatar_url: safeAvatarUrl(post.user.avatar_url)
    } : { login: 'GitHub 用户', avatar_url: '' };

    const isOwner = post.author_association === 'OWNER' || u.login.toLowerCase() === 'redrea1ity';
    const isOp = !!opLogin && u.login === opLogin;
    const isMe = !!ghUser && u.login.toLowerCase() === ghUser.login.toLowerCase();

    const row = el('article', '', `post-row${floor === 1 ? ' post-op' : ' post-reply'}`);
    row.append(makeAuthorCol(u, { isOwner, isOp, isMe, boardKey: bk }));

    const main = el('div', '', 'post-main');
    const head = el('div', '', 'post-head');
    const metaLeft = el('span', `${C.date(post.created_at)} UTC+8`);
    const metaRight = el('span', '', 'post-head-right');

    const floorBtn = el('button', `No.${floor}F`, 'post-floor');
    floorBtn.type = 'button';
    floorBtn.title = `引用 >>${floor}F`;
    floorBtn.addEventListener('click', () => onQuote?.(floor));
    metaRight.append(floorBtn);

    if (issueUrl) {
      const ext = el('a', '[原帖 ↗]');
      ext.href = issueUrl;
      ext.target = '_blank';
      ext.rel = 'noopener';
      metaRight.append(ext);
    }
    head.append(metaLeft, metaRight);

    main.append(head, renderFormattedBody(post.body));
    if (reactId) {
      const reactBar = el('div', '', 'marsey-react-bar');
      mountReactions(reactBar, reactId, bk);
      main.append(reactBar);
    }
    row.append(main);
    return row;
  }

  function buildReplyComposer(topic, repliesBox, metaEl) {
    const row = el('div', '', 'post-row post-compose');
    const authorCol = el('div', '', 'post-author reply-compose-author');
    renderComposerAuthor(authorCol);

    const form = el('form', '', 'post-main');
    const head = el('div', '', 'post-head');
    head.append(el('strong', `[Reply >>#${topic.number}]`), el('span', 'POST', 'post-floor'));

    const field = el('label', '', 'win-field');
    field.append(el('span', '快速回帖 / 补充反馈（支持 >绿字 与 >>楼层）：'));
    const ta = document.createElement('textarea');
    ta.rows = 3;
    ta.placeholder = '输入你的回复或问题补充（点击楼层 No.XF 可直接引用）…';
    ta.required = true;
    field.append(ta);

    const actions = el('div', '', 'compose-actions');
    const submitBtn = el('button', (ghUser && ghUser.mode === 'token') ? '直接回复此串' : '复制内容并去 GitHub 回复 ↗', 'win-btn win-btn-primary reply-submit-btn');
    submitBtn.type = 'submit';
    const quoteBtn = el('button', '[> 绿字]', 'win-btn win-btn-sm');
    quoteBtn.type = 'button';
    quoteBtn.addEventListener('click', () => insertGreentext(ta));
    const fullLink = el('a', '[GitHub 完整讨论 ↗]', 'win-btn win-btn-sm');
    fullLink.href = `${C.repo}/issues/${topic.number}`;
    fullLink.target = '_blank';
    fullLink.rel = 'noopener';
    const status = el('span', '', 'compose-status');
    status.setAttribute('role', 'status');
    actions.append(submitBtn, quoteBtn, fullLink, status);

    form.append(head, field, actions);
    row.append(authorCol, form);

    const quoteFloor = floor => {
      const prefix = ta.value && !ta.value.endsWith('\n') ? '\n' : '';
      ta.value += `${prefix}>>${floor}F\n`;
      ta.focus();
    };

    form.addEventListener('submit', async e => {
      e.preventDefault();
      const text = ta.value.trim();
      if (!text) return;

      if (ghUser && ghUser.mode === 'token' && ghToken) {
        status.textContent = '正在发送回复……';
        submitBtn.disabled = true;
        try {
          const created = await req(`${C.api}/issues/${topic.number}/comments`, {
            method: 'POST',
            body: { body: text }
          });
          ta.value = '';
          repliesBox.querySelector('.replies-note')?.remove();
          const nextFloor = repliesBox.querySelectorAll('.post-row').length + 2;
          repliesBox.append(buildPostRow(created, {
            floor: nextFloor,
            opLogin: topic.user?.login,
            issueUrl: created.html_url || `${C.repo}/issues/${topic.number}`,
            onQuote: quoteFloor,
            reactId: created.id ? `comment-${created.id}` : '',
            boardKey: activeBoard
          }));
          topic.comments = (topic.comments || 0) + 1;
          if (metaEl) metaEl.textContent = `${topic.state === 'closed' ? '[已结串]' : '[讨论中]'} · ${topic.comments} 回复`;
          status.textContent = `已回复至 ${nextFloor}F！`;
        } catch (err) {
          status.textContent = err.status === 403 || err.status === 404
            ? 'Token 缺少写权限，无法直接回复。'
            : '回复失败，请点旁边的链接前往 GitHub 提交。';
        } finally {
          submitBtn.disabled = false;
        }
        return;
      }

      try {
        await navigator.clipboard?.writeText(text);
        status.textContent = '已复制回复内容并打开 GitHub 页面，粘贴提交后点「刷新线程」即可同步显示你的头像与楼层。';
      } catch {
        status.textContent = '已打开 GitHub 页面，提交后点「刷新线程」即可同步显示你的头像与楼层。';
      }
      window.open(`${C.repo}/issues/${topic.number}#new_comment_field`, '_blank', 'noopener');
    });

    return { row, quoteFloor };
  }

  async function loadComments(topic, repliesBox, quoteFloor) {
    if (repliesBox.dataset.loaded === '1') return;
    repliesBox.dataset.loaded = '1';
    if (!topic.comments) {
      repliesBox.replaceChildren(el('div', '这串还没人搭理（0 replies），速抢 2F 沙发。', 'replies-note'));
      return;
    }
    repliesBox.replaceChildren(el('div', `正在接收 ${topic.comments} 条跟帖回复……`, 'replies-note'));
    try {
      const rows = await req(`${C.api}/issues/${topic.number}/comments?per_page=30`);
      if (!Array.isArray(rows) || !rows.length) {
        repliesBox.replaceChildren(el('div', '暂无公开跟帖回复。', 'replies-note'));
        return;
      }
      const frag = document.createDocumentFragment();
      rows.forEach((c, idx) => {
        frag.append(buildPostRow(c, {
          floor: idx + 2,
          opLogin: topic.user?.login,
          issueUrl: c.html_url || `${C.repo}/issues/${topic.number}`,
          onQuote: quoteFloor,
          reactId: c.id ? `comment-${c.id}` : `issue-${topic.number}-f${idx + 2}`,
          boardKey: activeBoard
        }));
      });
      if (topic.comments > rows.length) {
        const more = el('div', `仅展示前 ${rows.length} 条回复，共 ${topic.comments} 条。`, 'replies-note');
        const link = el('a', ' 查看全部回复 ↗');
        link.href = `${C.repo}/issues/${topic.number}`;
        link.target = '_blank';
        link.rel = 'noopener';
        more.append(link);
        frag.append(more);
      }
      repliesBox.replaceChildren(frag);
    } catch {
      repliesBox.dataset.loaded = '0';
      repliesBox.replaceChildren(el('div', '楼层加载失败，请直接点上方链接去 GitHub 原站查看。', 'replies-note'));
    }
  }

  async function forum() {
    const state = $('#forum-state');
    const box = $('#threads');
    if (!state || !box) return;
    state.textContent = `正在从 ${BOARDS[activeBoard].label} 同步 Issues 讨论串……`;
    try {
      let topics = [];
      for (let page = 1; topics.length < 8; page++) {
        const rows = await req(`${C.api}/issues?state=all&sort=updated&direction=desc&per_page=30&page=${page}`);
        if (!Array.isArray(rows)) throw Error('issue list');
        topics.push(...rows.filter(x => !x.pull_request && Number.isSafeInteger(x.number)));
        if (rows.length < 30) break;
      }
      const frag = document.createDocumentFragment();
      for (const t of topics.slice(0, 8)) {
        const d = el('details', '');
        const s = el('summary', '');
        const num = el('span', `#${t.number}`, 'sum-num');

        const center = el('div', '', 'sum-center');
        center.append(el('strong', t.title, 'sum-title'));
        const by = el('div', '', 'sum-by');
        const opUser = t.user ? {
          login: String(t.user.login || 'GitHub 用户'),
          avatar_url: safeAvatarUrl(t.user.avatar_url)
        } : null;
        by.append(makeAvatar(opUser, 'avatar-sm'));
        by.append(el('span', `${opUser?.login || 'Anonymous'} · ${C.date(t.created_at)}`, 'sum-user'));
        center.append(by);

        const meta = el('small', `${t.state === 'closed' ? '[已结串]' : '[讨论中]'} · ${t.comments} 回复`, 'sum-meta');
        s.append(num, center, meta);
        d.append(s);

        const inner = el('div', '', 'thread-body');
        const repliesBox = el('div', '', 'thread-replies');
        const composer = buildReplyComposer(t, repliesBox, meta);
        inner.append(buildPostRow(t, {
          floor: 1,
          opLogin: t.user?.login,
          issueUrl: `${C.repo}/issues/${t.number}`,
          onQuote: composer.quoteFloor,
          reactId: `issue-${t.number}`,
          boardKey: activeBoard
        }));
        inner.append(repliesBox);
        inner.append(composer.row);
        d.append(inner);

        d.addEventListener('toggle', () => {
          if (d.open) loadComments(t, repliesBox, composer.quoteFloor);
        });
        frag.append(d);
      }
      box.replaceChildren(frag);
      const hintLabel = REACT_PACKS?.[activeBoard]?.hint || REACT_HINT;
      state.textContent = topics.length
        ? `已同步最近更新的 ${Math.min(topics.length, 8)} 串（点开看楼层、>>引用与${hintLabel}）。`
        : '目前 0 帖，点上方「＋ Start a Thread / 开新串」发第一帖。';
    } catch {
      state.textContent = '读不到帖子（网络受限或接口限流）。可直接前往 GitHub Issues 查看。';
    }
  }

  $('#bbs-refresh')?.addEventListener('click', () => forum());

  loadAuth();
  renderUserState();

  const isOnline = /^https?:$/.test(location.protocol);

  async function fetchBoardReleases(boardKey) {
    const api = (BOARDS[boardKey] || BOARDS[homeBoard]).api;
    const out = [];
    for (let page = 1; ; page++) {
      const part = await req(`${api}/releases?per_page=100&page=${page}`);
      if (!Array.isArray(part)) throw Error('invalid');
      out.push(...part);
      if (part.length < 100) return normalizeRowsForBoard(boardKey, C.normalize(out));
    }
  }

  function decodeB64Utf8(b64) {
    const bin = atob(String(b64 || '').replace(/\s/g, ''));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder('utf-8').decode(bytes);
  }

  async function fetchBoardReadme(boardKey) {
    if (boardKey === 'ferry') {
      try {
        return await req('https://raw.githubusercontent.com/RedRea1ity/ProjectFerry/main/README.md', { raw: true, token: '' });
      } catch {}
    }
    const api = (BOARDS[boardKey] || BOARDS[homeBoard]).api;
    const meta = await req(`${api}/readme`, { token: '' });
    if (!meta?.content) throw Error('readme unavailable');
    return decodeB64Utf8(meta.content);
  }

  async function refresh() {
    const [rs, ms] = await Promise.allSettled([
      fetchBoardReleases(homeBoard),
      fetchBoardReadme(homeBoard)
    ]);
    let rows = rs.status === 'fulfilled' ? rs.value : snapshot.rows;
    if (!rows.length && snapshot.rows.length && homeBoard !== 'bzzip') rows = snapshot.rows;
    if (rs.status === 'fulfilled') archiveFetched[homeBoard] = true;
    const notes = ms.status === 'fulfilled' ? C.readNotes(ms.value) : snapshot.notes;
    const labels = ms.status === 'fulfilled' ? C.readLabels(ms.value) : (snapshot.labels || {});
    display(rows, notes, labels);
  }

  if (isOnline) refresh().catch(() => {
    const statusEl = $('#catalog-status');
    if (statusEl) statusEl.textContent = '暂未同步上 GitHub，退回本地快照';
  });

  // --- /index/ release sync: keep the other three boards' download buttons honest ---
  async function syncBoards() {
    const nodes = [...document.querySelectorAll('[data-release]')];
    const repos = [...new Set(nodes.map(n => n.dataset.release))];
    await Promise.allSettled(repos.map(async repo => {
      const rs = await req(`https://api.github.com/repos/RedRea1ity/${encodeURIComponent(repo)}/releases?per_page=30`, { token: '' });
      if (!Array.isArray(rs) || !rs.length) return;
      const sorted = rs
        .filter(r => !r.draft && r.tag_name && Number.isFinite(Date.parse(r.published_at)))
        .sort((a, b) => Date.parse(b.published_at) - Date.parse(a.published_at));
      if (!sorted.length) return;
      const latest = document.querySelector(`[data-latest="${repo}"]`);
      if (latest) {
        const prefixes = (latest.dataset.prefixes || '').split(',').map(x => x.trim()).filter(Boolean);
        const tags = prefixes.length
          ? prefixes.map(p => sorted.find(x => x.tag_name.startsWith(p))?.tag_name).filter(Boolean)
          : [sorted[0].tag_name];
        if (tags.length) latest.textContent = `最新发版 ${[...new Set(tags)].join(' / ')} · ${FerryCatalog.date(sorted[0].published_at).slice(0, 10)}`;
      }
      for (const node of nodes.filter(n => n.dataset.release === repo)) {
        const r = sorted.find(x => x.tag_name.startsWith(node.dataset.prefix || ''));
        if (!r) continue;
        const assets = (r.assets || []).filter(a => a.name);
        const hint = node.dataset.asset || '';
        const a = assets.find(x => hint && x.name.includes(hint)) || assets[0];
        if (!a) continue;
        node.href = `https://github.com/RedRea1ity/${repo}/releases/download/${encodeURIComponent(r.tag_name)}/${encodeURIComponent(a.name)}`;
        const verb = { 'SCiPNET': '↓ 调档', 'alison-vs-kiseki': '↓ 领收容物', 'bzzip': '↓ 领源码' }[repo] || '↓ 提货';
        node.textContent = `${verb} ${r.tag_name} · ${a.name} (${(Number(a.size) / 1048576).toFixed(2)} MiB)`;
      }
    }));
  }

  // --- BBS board switcher: chrome + every forum read/write follows activeBoard ---
  function syncBoardChrome() {
    const b = BOARDS[activeBoard];
    document.querySelectorAll('[data-bbs-board]').forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.dataset.bbsBoard === activeBoard));
    });
    const title = $('#bbs-board-title');
    if (title) title.textContent = `BOARD: ${b.label} — 吹水 / 对线 / Bug 求救串 (直连该仓库 Issues)`;
    const gh = $('#bbs-gh-link');
    if (gh) gh.href = `${b.repo}/issues/new`;
    const all = $('#bbs-all-link');
    if (all) all.href = `${b.repo}/issues?q=is%3Aissue`;
    const composer = $('#new-topic-title');
    if (composer) composer.placeholder = `例如：【求助】${b.label} 某功能炸了 / 求加某某奇怪引擎（记得带版本号）`;
  }

  function setBoard(key) {
    if (!BOARDS[key] || key === activeBoard) return;
    activeBoard = key;
    try { localStorage.setItem(boardKey, key); } catch {}
    syncBoardChrome();
    renderUserState();
    const note = BOARD_NOTES[key];
    if (note) showToast(note.emote || note.icon, note.text);
    forum();
  }

  document.querySelectorAll('[data-bbs-board]').forEach(btn => {
    btn.addEventListener('click', () => setBoard(btn.dataset.bbsBoard));
  });
  document.querySelectorAll('[data-jump-board]').forEach(btn => {
    btn.addEventListener('click', () => {
      setBoard(btn.dataset.jumpBoard);
      $('#forum')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
  document.querySelectorAll('[data-arc-board]').forEach(btn => {
    btn.addEventListener('click', () => setArchiveBoard(btn.dataset.arcBoard));
  });
  document.querySelectorAll('[data-jump-archive]').forEach(btn => {
    btn.addEventListener('click', () => {
      setArchiveBoard(btn.dataset.jumpArchive);
      $('#archive')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
  renderArchive(homeBoard);
  syncBoardChrome();
  if (isOnline) syncBoards();

  // --- Visitor Counter (Vercount JSON API, zero third-party script) ---
  async function loadVisitCounter() {
    const uvEl = $('#visit-uv');
    const pvEl = $('#visit-pv');
    const box = $('#visit-counter');
    if (!uvEl || !pvEl) return;

    const CACHE_KEY = 'ferry-visit-cache-v1';
    const SEEN_KEY = 'ferry-uv-seen-v1';
    const fmt = n => String(Math.max(0, Math.floor(Number(n) || 0))).padStart(6, '0');
    const render = (uv, pv) => {
      uvEl.textContent = fmt(uv);
      pvEl.textContent = fmt(pv);
      if (box) box.title = `累计访客 ${Math.floor(uv).toLocaleString()} 人 · 总访问 ${Math.floor(pv).toLocaleString()} 次`;
    };

    try {
      const cached = JSON.parse(localStorage.getItem(CACHE_KEY) || 'null');
      if (cached && Number.isFinite(cached.uv) && Number.isFinite(cached.pv)) {
        render(cached.uv, cached.pv);
      }
    } catch {}

    if (/^(localhost|127\.0\.0\.1|\[::1\])$/i.test(location.hostname)) return;

    let isNewUv = true;
    try { isNewUv = !localStorage.getItem(SEEN_KEY); } catch {}

    const payload = JSON.stringify({
      url: `${location.origin}${location.pathname}`,
      isNewUv
    });
    const endpoints = [
      'https://cn.vercount.one/api/v2/log',
      'https://events.vercount.one/api/v2/log'
    ];

    for (const ep of endpoints) {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 8000);
      try {
        const res = await fetch(ep, {
          method: 'POST',
          credentials: 'omit',
          signal: ctrl.signal,
          headers: { 'Content-Type': 'application/json' },
          body: payload
        });
        if (!res.ok) continue;
        const json = await res.json();
        const data = json?.data || json;
        const uv = Number(data?.site_uv);
        const pv = Number(data?.site_pv);
        if (Number.isFinite(uv) && Number.isFinite(pv)) {
          const safeUv = Math.max(uv, pv > 0 ? 1 : 0);
          render(safeUv, pv);
          try {
            localStorage.setItem(SEEN_KEY, '1');
            localStorage.setItem(CACHE_KEY, JSON.stringify({ uv: safeUv, pv }));
          } catch {}
          return;
        }
      } catch {
        // try next endpoint
      } finally {
        clearTimeout(timer);
      }
    }
  }
  if (isOnline) loadVisitCounter();

  if (isOnline) {
    if ('IntersectionObserver' in window) {
      const seen = new IntersectionObserver(entries => {
        if (entries.some(e => e.isIntersecting)) {
          seen.disconnect();
          forum();
        }
      }, { rootMargin: '480px' });
      const forumEl = $('#forum');
      if (forumEl) seen.observe(forumEl);
    } else {
      forum();
    }
  }

  // --- SCP-2565 Alison Eckhart Progressive Containment Breach (/alison/ only; links strictly immune) ---
  (() => {
    if (homeBoard !== 'alison') return;
    const hud = $('#alison-breach-hud');
    if (!hud) return;

    const IMMUNE_SEL = [
      'a', 'button', 'input', 'textarea', 'select', 'option', 'label',
      'code', 'pre', 'script', 'style', 'noscript', 'time', 'dialog',
      '.board-nav', '.actions', '.repo-actions', '.slip', '.disc-deck',
      '.bbs-boards', '.archive-boards', '.boardbar', '.boardlinks', '.friend-links',
      '.archive-controls', '.sync-status', '.footlinks', '.byline',
      '.marsey-react-bar', '.marsey-strip', '#alison-breach-hud',
      '#banner-box', '.ticker',
      '#threads summary', '.board-dir-table', '.ib-time', '.ib-postno'
    ].join(', ');

    // Inline tokens inside prose (URLs, filenames, tags, paths, SCP IDs) that must NEVER be assimilated.
    const SAFE_INLINE_RE = /(https?:\/\/[^\s<>]+|(?:github\.com|redrea1ity\.github\.io|wikidot\.com|scp-wiki\.wikidot\.com|falcom\.wiki)[^\s<>]*|\/(?:index|ferry|scipnet|alison|bzzip|raisa|bbs|catalog|secret|kiseki|2565|scene|auto-ai|dual|breach)\b\/?|(?:kiseki|alison)?-?v\d+\.\d+(?:\.\d+)?[\w.-]*|[\w.-]+\.(?:exe|apk|zip|png|webp|svg|wav|mp3|json|md|py|cjs|mjs)\b|(?:Alt|Ctrl|Shift)\+[A-Za-z0-9+]+|SCP-\d+[-\w]*|2565-K)/gi;

    const TIERS = [
      null,
      /(工具|脚本|客户端|软件|系统|程序|档案|信息|剪贴板|词条|热键)/g,
      /(终端|面板|词库|规则|接口|引擎|模型|场景|版本|消息|内容|功能|磁贴|菜单|配方)/g,
      /(朋友|那个人|群聊|手机|电脑|桌面|页面|匿名版|秘密|真相|异常|模因|双线|主线|轨迹)/g,
      /(我们|你们|他们|大家|问题|回复|说明|简介|记录|故事|东西|一切|家伙|说话)/g
    ];
    const AE = '艾莉森·埃卡尔特';
    const origTitle = document.title;
    const tracked = [];
    const seen = new WeakSet();

    function scanEligible() {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
          const p = node.parentElement;
          if (!p || p.closest(IMMUNE_SEL)) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      });
      let n;
      while ((n = walker.nextNode())) {
        if (!seen.has(n)) {
          seen.add(n);
          tracked.push({ node: n, orig: n.nodeValue });
        }
      }
    }

    function assimilateProse(str, stage) {
      if (stage <= 0) return str;
      let out = str;
      for (let s = 1; s <= stage; s++) {
        out = out.replace(TIERS[s], AE);
      }
      if (stage >= 4) {
        out = out.replace(/艾莉森·埃卡尔特(?:的|与|和)?艾莉森·埃卡尔特/g, '艾莉森·埃卡尔特的艾莉森·埃卡尔特');
      }
      return out;
    }

    function assimilateText(orig, stage) {
      if (stage <= 0) return orig;
      SAFE_INLINE_RE.lastIndex = 0;
      let out = '';
      let last = 0;
      let m;
      while ((m = SAFE_INLINE_RE.exec(orig)) !== null) {
        if (m.index > last) out += assimilateProse(orig.slice(last, m.index), stage);
        out += m[0];
        last = m.index + m[0].length;
      }
      if (last < orig.length) out += assimilateProse(orig.slice(last), stage);
      return out;
    }

    let stage = 0;
    let locked = false;
    const statusEl = $('#breach-status');
    const pctEl = $('#breach-pct');
    const fillEl = $('#breach-fill');
    const iconEl = $('#breach-acs-icon');
    const stepBtn = $('#breach-step');
    const resetBtn = $('#breach-reset');
    const lockBtn = $('#breach-lock');

    const STAGE_META = [
      { pct: 0, cls: 'EUCLID', msg: '阶段 0/4 [EUCLID] · 语义完整 100% · 向下滚动或互动将逐步触发自动提喻同化（所有超链接与下载按钮免疫）' },
      { pct: 25, cls: 'EUCLID', msg: '阶段 1/4 [EUCLID] · 轻度溢出 · 非核心名词开始出现「艾莉森·埃卡尔特」同化（链接免疫）' },
      { pct: 50, cls: 'EUCLID -> KETER', msg: '阶段 2/4 [收容松动] · 中度提喻扩散 · 词库与终端字段已被艾莉森·埃卡尔特覆盖（链接免疫）' },
      { pct: 75, cls: 'KETER', msg: '阶段 3/4 [KETER] · 高度收容失效 · 艾莉森·埃卡尔特正接管周边正文，请勿在群聊复制艾莉森·埃卡尔特' },
      { pct: 100, cls: 'KETER / AE-BREACH', msg: '阶段 4/4 [全面收容失效] · 一切艾莉森·埃卡尔特均已艾莉森·埃卡尔特——唯独超链接与下载按钮仍坚守原状' }
    ];

    function applyStage(next) {
      const clamped = Math.max(0, Math.min(4, Number(next) || 0));
      scanEligible();
      stage = clamped;
      document.documentElement.dataset.breach = String(stage);
      for (const item of tracked) {
        if (!item.node.isConnected) continue;
        item.node.nodeValue = assimilateText(item.orig, stage);
      }
      const meta = STAGE_META[stage];
      if (statusEl) statusEl.textContent = meta.msg;
      if (pctEl) pctEl.textContent = `同化率 ${meta.pct}%`;
      if (fillEl) fillEl.style.width = `${meta.pct}%`;
      if (iconEl) {
        const iconKey = stage >= 3 ? 'acs-keter' : 'acs-euclid';
        const src = getEmoteSrc(iconKey);
        if (src) iconEl.src = src;
      }
      document.title = stage >= 4 ? `/alison/ - 艾莉森·埃卡尔特的艾莉森·埃卡尔特 (SCP-2565)` : origTitle;
      if (stepBtn) stepBtn.disabled = stage >= 4;
    }

    function bump() {
      if (locked) return;
      if (stage < 4) applyStage(stage + 1);
    }

    function reset() {
      locked = false;
      if (lockBtn) {
        lockBtn.setAttribute('aria-pressed', 'false');
        lockBtn.textContent = '[锁定当前阶段]';
      }
      applyStage(0);
    }

    stepBtn?.addEventListener('click', () => {
      if (stage < 4) applyStage(stage + 1);
    });
    resetBtn?.addEventListener('click', reset);
    lockBtn?.addEventListener('click', () => {
      locked = !locked;
      lockBtn.setAttribute('aria-pressed', String(locked));
      lockBtn.textContent = locked ? '[已锁定阶段]' : '[锁定当前阶段]';
    });

    window.addEventListener('scroll', () => {
      if (locked || stage >= 4) return;
      const denom = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const ratio = window.scrollY / denom;
      const auto = ratio >= 0.78 ? 4 : ratio >= 0.50 ? 3 : ratio >= 0.25 ? 2 : ratio >= 0.08 ? 1 : 0;
      if (auto > stage) applyStage(auto);
    }, { passive: true });

    setInterval(() => {
      if (!document.hidden && !locked && stage < 4) applyStage(stage + 1);
    }, 24000);

    scanEligible();
    window.__alisonBreach = { setStage: applyStage, reset, bump, getStage: () => stage };
  })();
})();
