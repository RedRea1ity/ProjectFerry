import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { BOARD_SITES, BOARD_SKIN, ARCHIVE_META } from './boards.mjs';

const root = path.dirname(fileURLToPath(import.meta.url));
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

const MIME = {
  '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'
};

const notes = `ProjectFerry banner/workbench/Charon-Marsey art: Copyright (c) 2026 摆渡计划 / ProjectFerry contributors.\nBoard art & emotes: SCP Foundation logo, RAISA emblem & ACS class badges (CC BY-SA 3.0, scp-wiki.wikidot.com); Trails character portraits (Rean/Estelle/Tita, Falcom / falcom.wiki) re-captioned as non-commercial parody memes; green postbox robot (Areyoucrazytom's avatar via RoboHash / moegirl Tentacle.jpg); Twemoji glyphs (CC BY 4.0, twitter/twemoji). All rights remain with their respective owners. SCP-2565 (Alison Eckhart) & SCP-3045 concepts are CC BY-SA 3.0; kiseki-lang rules are Apache-2.0 (Vincent-the-gamer/skills). All four repositories belong to RedRea1ity.\n${read('project-license.txt')}\nNo third-party runtime, typeface or tracking script is fetched.`;

/** Evaluate catalog.cjs with this board's repo/api baked in, so both the
 *  build-time renderers and the inlined browser copy agree on link targets. */
function catalogFor(site) {
  const src = read('src/catalog.cjs')
    .replace("const repo = 'https://github.com/RedRea1ity/ProjectFerry';", () => `const repo = '${site.repo}';`)
    .replace("const api = 'https://api.github.com/repos/RedRea1ity/ProjectFerry';", () => `const api = '${site.api}';`)
    .replace('let headConfig = null;', () => `let headConfig = ${JSON.stringify(site.head || null)};`);
  const ctx = { module: { exports: {} } };
  vm.runInNewContext(src, ctx, { filename: 'catalog.cjs' });
  const C = ctx.module.exports;
  if (!C) throw Error('catalog.cjs did not expose FerryCatalog');
  C.setHead(site.head);
  return { C, src };
}

function replaceBlock(html, tag, replacement) {
  const re = new RegExp(`<!-- ${tag} -->[\\s\\S]*?<!-- /${tag} -->`);
  return html.replace(re, () => replacement);
}

/**
 * Build one self-contained index.html.
 * @param {object} opts
 * @param {object} opts.snapshot  release/README snapshot for this board
 * @param {string} [opts.board]   board key; omit / 'ferry' for the main hub
 * @returns {string} the complete HTML
 */
export function buildPage({ snapshot, board = 'ferry' }) {
  const site = BOARD_SITES[board];
  if (!site) throw Error(`unknown board: ${board}`);
  const { C, src: catalogSrc } = catalogFor(site);
  const uriCache = new Map();
  const inline = (file, mime) => {
    if (uriCache.has(file)) return uriCache.get(file);
    const resolvedMime = mime || MIME[path.extname(file).toLowerCase()] || 'image/png';
    const uri = `data:${resolvedMime};base64,${fs.readFileSync(path.join(root, 'public', file)).toString('base64')}`;
    uriCache.set(file, uri);
    return uri;
  };

  const labels = snapshot.labels || {};
  const current = snapshot.rows.find(x => x.kind === 'app');
  if (!current && !site.head?.sourceOnly) {
    console.warn(`${board}: no matching desktop/app release.`);
  } else if (current && !snapshot.notes[current.tag]) {
    console.warn(`${board}: README has no notes entry for ${current.tag}.`);
  }

  const iconFile = site.visuals?.icon || 'ferry-icon.png';
  const iconDataUri = inline(iconFile, 'image/png');
  const css = [
    read('src/depot.css'),
    read('src/dispatch.css'),
    read('src/gallery.css')
  ].join('\n').replaceAll('../public/ferry-icon.png', () => iconDataUri);

  const allSnapshots = {};
  const reactPacks = {};
  const emoteItems = [];
  for (const k of Object.keys(BOARD_SITES)) {
    if (k === board) {
      allSnapshots[k] = snapshot;
    } else {
      try {
        allSnapshots[k] = JSON.parse(read(BOARD_SITES[k].snapshot));
      } catch {
        allSnapshots[k] = { when: '', rows: [], notes: {}, labels: {} };
      }
    }
    const v = BOARD_SITES[k].visuals || {};
    reactPacks[k] = {
      votes: v.votes || null,
      reacts: v.reacts || [],
      hint: BOARD_SKIN[k]?.reactPrompt || '马西猫表态'
    };
    for (const [ek, file] of Object.entries(v.emotes || {})) {
      emoteItems.push(`<img data-emote="${k}:${ek}" src="./${file}" width="96" height="96" alt="">`);
      if (k === board) {
        emoteItems.push(`<img data-emote="${ek}" src="./${file}" width="96" height="96" alt="">`);
      }
    }
  }
  if (board === 'alison') {
    emoteItems.push('<img data-emote="acs-euclid" src="./boards/scp/acs-euclid.svg" width="38" height="38" alt="">');
    emoteItems.push('<img data-emote="acs-keter" src="./boards/scp/acs-keter.svg" width="38" height="38" alt="">');
  }
  const emoteBankHtml = `<div id="emote-bank" hidden aria-hidden="true">${emoteItems.join('')}</div>`;

  const inlineJs = `${catalogSrc}\n${read('src/depot.js')}`
    .replace('const REACT_PACKS = null;', () => `const REACT_PACKS = ${JSON.stringify(reactPacks)};`)
    .replace('const ARCHIVE_META = null;', () => `const ARCHIVE_META = ${JSON.stringify(ARCHIVE_META)};`) +
    `\n${read('src/player.js')}`;

  let html = read('index.html')
    .replace('<!-- broadcast-items -->', () => C.broadcast(snapshot.rows, snapshot.notes, labels))
    .replace('<!-- release-head -->', () => C.head(snapshot.rows, labels))
    .replace('<!-- release-chain -->', () => C.chain(snapshot.rows, snapshot.notes, labels, { repo: site.repo, board }))
    .replace('<!-- readme-notes -->', () => C.noteHTML(snapshot.notes, current?.tag))
    .replace('<!-- snapshot-date -->', () => C.esc(snapshot.when))
    .replace('<!-- emote-bank -->', () => emoteBankHtml)
    .replace('<link rel="stylesheet" href="./src/depot.css">', () => `<style>${css}</style>`)
    .replaceAll('./ferry-icon.png', () => iconDataUri)
    .replace('<script type="module" src="./src/depot.js"></script>', () => `<!-- ${notes} -->\n<script id="ferry-snapshot" type="application/json">${JSON.stringify(snapshot).replaceAll('<', '\\u003c')}</script>\n<script id="ferry-all-snapshots" type="application/json">${JSON.stringify(allSnapshots).replaceAll('<', '\\u003c')}</script>\n<script>${inlineJs}</script>`);

  if (board !== 'ferry') html = applyBoardSkin(html, site, board);

  return html.replace(
    /src="\.\/((?:[a-z0-9._-]+\/)*[a-z0-9._-]+\.(?:webp|png|svg|jpg|jpeg))"/gi,
    (full, file) => {
      const assetPath = path.join(root, 'public', file);
      if (!fs.existsSync(assetPath)) return full;
      return `src="${inline(file)}"`;
    }
  );
}

/** Same Ferrychan shell, 100% project-native content, assets, and Repo links. */
function applyBoardSkin(html, site, board) {
  const skin = BOARD_SKIN[board] || {};
  const ferryUrl = BOARD_SITES.ferry.url;
  const blotterTag = { scipnet: '/raisa/', alison: '/alison/', bzzip: '/bzzip/' }[board] || `/${board}/`;
  let out = html
    .replace('<body id="top">', () => `<body id="top" data-home-board="${board}" data-site="${site.repo}">`)
    .replace('■ /index/ 大字报 · BLOTTER', () => `■ ${blotterTag} 大字报 · BLOTTER`)
    .replace(/<title>.*?<\/title>/, () => `<title>${site.title}</title>`)
    .replace(/<meta name="description" content="[^"]*">/, () => `<meta name="description" content="${site.description}">`)
    .replace('<h1 id="title">/ferry/ - 摆渡计划</h1>', () => `<h1 id="title">${site.h1}</h1>`)
    .replace(/<p class="board-kicker">.*?<\/p>/, () => `<p class="board-kicker">${site.kicker}</p>`);

  if (skin.bannerNotice) {
    out = out.replace('<!-- board-banner-notice -->', () => skin.bannerNotice);
  }
  if (skin.umbrella) out = out.replace(/<p class="board-umbrella">.*?<\/p>/s, () => `<p class="board-umbrella">${skin.umbrella}</p>`);
  if (skin.motto) out = out.replace(/<p class="motto">.*?<\/p>/s, () => `<p class="motto">${skin.motto}</p>`);
  if (skin.dlTitle) out = out.replace(/<h2 id="dl-title">.*?<\/h2>/, () => `<h2 id="dl-title">${skin.dlTitle}</h2>`);
  if (skin.footer) out = out.replace('<strong>/index/ · RedRea1ity 地下综合发布所（主推 /ferry/ 摆渡计划）</strong>', () => `<strong>${skin.footer}</strong>`);
  if (skin.boardTag) out = out.replace('<span>[/f/ FERRY STICKY]</span>', () => `<span>${skin.boardTag}</span>`);
  if (skin.intro) out = out.replace(/<p class="greentext">&gt;be me，本来只想给一万个生肉发船票[^\n]*<\/p>/, () => `<p class="greentext">${skin.intro}</p>`);
  if (skin.intro2) out = out.replace(/<p>于是单板发布所就地扩建成.*?<\/p>/s, () => `<p>${skin.intro2}</p>`);

  if (skin.subNav) {
    const subHtml = `<div class="board-sub">\n` +
      `        <span class="nav-sublabel">${skin.subNav.label}</span>\n` +
      `        <span class="nav-brackets">[</span>\n` +
      skin.subNav.links.map(l => `        <a href="${l.href}" data-board="${l.board}" title="${l.title}">${l.label}</a>`).join(' /\n') +
      `\n        <span class="nav-brackets">]</span>\n      </div>`;
    out = replaceBlock(out, 'board-sub', subHtml);
  }
  if (skin.stats) {
    const statsHtml = `<div class="chaos-stats" aria-label="分站状态梗栏">\n` +
      skin.stats.map(s => `        <span>${s}</span>`).join('\n') +
      `\n      </div>`;
    out = replaceBlock(out, 'chaos-stats', statsHtml);
  }
  if (skin.rules) {
    const rulesHtml = `<div class="board-rules">\n` +
      skin.rules.map(r => `        <p class="${r.cls}">${r.html}</p>`).join('\n') +
      `\n        <p id="board-toast" class="board-toast" role="status" aria-live="polite">${skin.toast || skin.intro || '>本板已接通对应仓库 Issues。'}</p>\n` +
      `      </div>`;
    out = replaceBlock(out, 'board-rules', rulesHtml);
  }
  if (skin.guide) out = replaceBlock(out, 'reply-guide', skin.guide);
  if (skin.rollcall) out = replaceBlock(out, 'reply-rollcall', skin.rollcall);
  if (skin.notebookMeta) out = replaceBlock(out, 'notebook-meta', `<p class="greentext">${skin.notebookMeta}</p>`);

  if (skin.lore_head) {
    const lore = `<aside class="charon-lore" aria-label="分站设定档案">\n` +
      `                <div class="charon-lore-head">\n` +
      `                  <strong>${skin.lore_head}</strong>\n` +
      `                  <span>${skin.lore_class || ''}</span>\n` +
      `                </div>\n` +
      (skin.lore_lines || []).map(line => `                <p class="greentext">${line}</p>`).join('\n') +
      `\n              </aside>`;
    out = out.replace(/<aside class="charon-lore"[\s\S]*?<\/aside>/, () => lore);
  }
  if (skin.notebook) out = out.replace(/<p class="notebook-copy">[\s\S]*?<\/p>/, () => `<p class="notebook-copy">${skin.notebook}</p>`);

  if (skin.archiveChapter || skin.archiveTitle) {
    out = replaceBlock(out, 'archive-head',
      `<div class="section-bar">\n` +
      `          <span class="chapter">${skin.archiveChapter || ''}</span>\n` +
      `          <h2 id="arc-title">${skin.archiveTitle || ''}</h2>\n` +
      `          <div class="dashes"></div>\n        </div>`);
  }
  if (skin.archiveIntro) {
    out = replaceBlock(out, 'archive-intro', `<p>${skin.archiveIntro}</p>`);
  }
  if (skin.archiveFilters === null) {
    out = replaceBlock(out, 'archive-filters', `<div id="filters" class="filters" hidden role="group" aria-label="筛选版本"></div>`);
  } else if (Array.isArray(skin.archiveFilters)) {
    const btns = skin.archiveFilters.map((f, i) =>
      `              <button type="button" data-pick="${f.pick}" aria-pressed="${i === 0 ? 'true' : 'false'}">${f.label}</button>`
    ).join('\n');
    out = replaceBlock(out, 'archive-filters',
      `<div id="filters" class="filters" hidden role="group" aria-label="筛选版本">\n${btns}\n            </div>`);
  }

  if (skin.banner88) {
    out = replaceBlock(out, 'footer-banner88',
      `<div class="banner88" aria-hidden="true"><span>${skin.banner88.tag}</span><b>${skin.banner88.title}<small>${skin.banner88.sub}</small></b></div>`);
  }
  if (skin.footerDisclaimer) {
    out = replaceBlock(out, 'footer-disclaimer', `<small>${skin.footerDisclaimer}</small>`);
  }
  if (skin.badges) {
    out = replaceBlock(out, 'footer-badges',
      `<div class="status-cell micro-badges" aria-hidden="true">\n` +
      skin.badges.map(b => `        <span>${b}</span>`).join('\n') +
      `\n      </div>`);
  }

  // Rewrite board-owned chrome links WITHOUT clobbering the #ferry-index cross-link card!
  out = out
    .replace(
      '<a href="https://github.com/RedRea1ity/ProjectFerry" target="_blank" rel="noopener">[Repo ↗]</a>',
      () => `<a href="${site.repo}" target="_blank" rel="noopener">[Repo ↗]</a>`
    )
    .replace(
      '<a class="doclink" href="https://github.com/RedRea1ity/ProjectFerry#readme"',
      () => `<a class="doclink" href="${site.repo}#readme"`
    )
    .replace(
      '<a id="archive-all-link" href="https://github.com/RedRea1ity/ProjectFerry/releases" target="_blank" rel="noopener">[去 GitHub Releases 看全部发版 ↗]</a>',
      () => `<a id="archive-all-link" href="${site.repo}/releases" target="_blank" rel="noopener">[去 GitHub Releases 看全部发版 ↗]</a>`
    )
    .replace(
      'href="https://github.com/RedRea1ity/ProjectFerry/issues/new"',
      () => `href="${site.repo}/issues/new"`
    )
    .replace(
      'href="https://github.com/RedRea1ity/ProjectFerry/issues?q=is%3Aissue"',
      () => `href="${site.repo}/issues?q=is%3Aissue"`
    )
    .replace('data-arc-board="ferry" aria-pressed="true"', 'data-arc-board="ferry" aria-pressed="false"')
    .replace(`data-arc-board="${board}" aria-pressed="false"`, `data-arc-board="${board}" aria-pressed="true"`);

  // In #index table & #ferry-index cross-link card, point /ferry/ anchors to the main ProjectFerry Pages site.
  out = out
    .replace(
      '<td><span class="tbl-badge badge-pin">STICKY ★</span></td>\n                <td><a href="#downloads">[提货]</a>',
      () => `<td><span class="tbl-badge badge-pin">MAIN HUB ★</span></td>\n                <td><a href="${ferryUrl}#downloads" target="_blank" rel="noopener">[发布页 ↗]</a>`
    )
    .replace(
      '<a class="repo-dl" href="#downloads">↑ 回置顶发车串提货</a>',
      () => `<a class="repo-dl" href="${ferryUrl}#downloads" target="_blank" rel="noopener">↗ 去 /ferry/ 主站提货</a>`
    );

  for (const [key, target] of Object.entries(site.nav)) {
    out = out.replace(
      new RegExp(`<a href="#(?:index|top|scipnet|alison|bzzip|forum)" data-board="${key}"`),
      () => `<a href="${target}" data-board="${key}"`);
  }

  return applyBoardVisuals(out, site, board);
}

/** Swap every project visual, emote bank, and inline JS reaction/quip table. */
function applyBoardVisuals(html, site, board) {
  const v = site.visuals;
  if (!v) return html;
  const skin = BOARD_SKIN[board] || {};
  const base = path.basename;
  const label = { scipnet: 'RAISA', alison: 'KISEKI', bzzip: 'SCP-3045' }[board];
  const keys = v.stickerKeys || ['smug', 'panic', 'shill'];

  const deckFile = v.audioFile || `theme-${board}.wav`;
  const bonusFile = v.bonusFile || `bonus-${board}.wav`;
  const bonusLabel = v.bonusLabel || v.audioLabel;
  let out = html
    .replace(/<img id="banner-img"[^>]*>/, () =>
      `<img id="banner-img" src="./${v.banner}" width="600" height="150" alt="${site.h1} 项目 Banner">`)
    .replace(/<img draggable="false" class="cover-disc"[^>]*>/, () =>
      `<img draggable="false" class="cover-disc" src="./${v.cover}" width="256" height="256" alt="${v.discAria}">`)
    .replace(/<button class="disc-trigger"[^>]*>/, () =>
      `<button class="disc-trigger" type="button" disabled aria-label="${v.discAria}" aria-haspopup="dialog" aria-controls="bonus-track" title="${v.discTitle}">`)
    .replace(/<div class="marsey-strip"[\s\S]*?<\/div>/, () =>
      `<div class="marsey-strip" role="group" aria-label="${site.h1} 项目表情贴纸">\n` +
      keys.map((key, i) =>
        `        <button type="button" class="marsey-card" data-marsey-btn="${key}">\n` +
        `          <img data-marsey="${key}" data-emote="${key}" src="./${v.stickers[i]}" width="220" height="220" alt="${v.stickerAlts[i]}">\n` +
        `          <span>${v.stickerCodes[i]}</span>\n` +
        `          <small>${v.stickerLabels[i]}</small>\n` +
        `        </button>`).join('\n') + `\n      </div>`)
    .replace('charon_ferry_dock.webp', () => base(v.hero))
    .replace('src="./ferry-last-boat-l10n.webp"', () => `src="./${v.hero}"`)
    .replace('alt="暮色中的渡口，身穿水色宽袖外套的看板娘卡戎递出译稿"', () => `alt="${site.h1} 主题插画"`)
    .replace('aria-label="放大或缩小卡戎渡口插画"', () => 'aria-label="放大或缩小项目主题插画"')
    .replace('aria-label="马西猫表情回应"', () => `aria-label="${skin.reactPrompt || '帖子表态'}"`)
    .replace(/<div class="notebook-media">[\s\S]*?<\/div>/, () =>
      `<div class="notebook-media">\n` +
      `                <figure class="ib-thumb ib-thumb-sm" data-expandable>\n` +
      `                  <figcaption class="ib-fileline">\n` +
      `                    File: <a href="#notebook" class="thumb-toggle">${base(v.shot1)}</a> (920×555) <span class="thumb-state">[点击放大]</span>\n` +
      `                  </figcaption>\n` +
      `                  <button type="button" class="thumb-btn" aria-label="放大或缩小项目梗图">\n` +
      `                    <img width="920" height="555" loading="lazy" src="./${v.shot1}" alt="${site.h1} 匿名版梗图板">\n` +
      `                  </button>\n` +
      `                </figure>\n` +
      `                <figure class="ib-thumb ib-thumb-sm" data-expandable>\n` +
      `                  <figcaption class="ib-fileline">\n` +
      `                    File: <a href="#notebook" class="thumb-toggle">${base(v.shot2)}</a> (1024×1024) <span class="thumb-state">[点击放大]</span>\n` +
      `                  </figcaption>\n` +
      `                  <button type="button" class="thumb-btn" aria-label="放大或缩小项目贴纸墙">\n` +
      `                    <img width="1024" height="1024" loading="lazy" src="./${v.shot2}" alt="${site.h1} 项目贴纸墙">\n` +
      `                  </button>\n` +
      `                </figure>\n` +
      `              </div>`)
    .replace('src="./bonus-point.webp"', () => `src="./${v.bonus1}"`)
    .replace('alt="第一张表情包：戴护目镜的角色指向屏幕"', () => `alt="${site.h1} 隐藏表情包 1"`)
    .replace('src="./bonus-phone.webp"', () => `src="./${v.bonus2}"`)
    .replace('alt="第二张表情包：戴贝雷帽的角色坐在水里举起手机，下方配着一行吐槽"', () => `alt="${site.h1} 隐藏表情包 2"`)
    .replace('<small aria-hidden="true">FERRY // BGM_BOX</small>', () => `<small aria-hidden="true">${label} // BGM_BOX</small>`)
    .replace('<option value="./media/jelly-bass.mp3">FREE STUFF — JELLY BASS</option>', () =>
      `<option value="./media/${deckFile}">${v.audioLabel}</option>`)
    .replace('src="./media/jelly-bass.mp3"', () => `src="./media/${deckFile}"`)
    .replace('<label for="bonus-audio">揽佬 SKAI ISYOURGOD · 戒色</label>', () => `<label for="bonus-audio">${bonusLabel}</label>`)
    .replace('src="./media/bonus-jiese.mp3"', () => `src="./media/${bonusFile}"`)
    .replace('[SPOILER] /secret/ - 隐藏发癫彩蛋', () => `[SPOILER] /secret/ - ${site.h1.split(' - ')[0]} 隐藏彩蛋`);

  const devlog = {
    scipnet: ['RAISA 终端值周日志 / SHIFT LOG', 'RAISA_Terminal', '!!LEVEL-3'],
    alison: ['双主线对线记录 / INTERVIEW 2565-K', 'Anonymous', '!!2565-K'],
    bzzip: ['异常压缩测试日志 / TEST LOG 3045.1', 'D-Class_Tester', '!!TEMPEST']
  }[board];
  out = out
    .replace('作者发癫自白 / SCHIZO DEVLOG', () => devlog[0])
    .replace('<span class="ib-name">Charon</span>', () => `<span class="ib-name">${devlog[1]}</span>`)
    .replace('<span class="ib-capcode">!!L10N-BOT</span>', () => `<span class="ib-capcode">${devlog[2]}</span>`);

  const boardNotes = {
    index: { emote: 'up', text: '>/index/ 全仓库总目录在 ProjectFerry 主站；四块分站各讲各的黑话，别串台。' },
    ferry: { emote: 'up', text: '>/ferry/ 主站是 ProjectFerry 摆渡计划，欢迎回去围观卡戎马西猫。' },
    scipnet: { emote: 'up', text: '>/raisa/ 基金会终端：13 语言站 x 17 分部解耦，正文严格不镜像。' },
    alison: { emote: 'down', text: '>/alison/ 双主线对撞：轨迹表情包占 2 席、SCP-2565 占 1 席。没有那个必要。' },
    bzzip: { emote: 'r1', text: '>/bzzip/ SCP-3045 严禁用于任何直接提及蜜蜂的媒体文件，迭代 10 次变 0 字节。' },
    bbs: { emote: 'up', text: `>/bbs/ 匿名版已绑定 ${site.repo} Issues，可随时切换四分部对线（no samefagging）。` },
    ...(skin.subNav?.notes || {})
  };

  out = out
    .replace(/const QUIPS = \{[\s\S]*?\n  \};/, () => `const QUIPS = ${JSON.stringify(v.quips, null, 2)};`)
    .replace(/const BOARD_NOTES = \{[\s\S]*?\n  \};/, () => `const BOARD_NOTES = ${JSON.stringify(boardNotes, null, 2)};`)
    .replace(/const SLIDES = \[[\s\S]*?\n  \];/, () => `const SLIDES = [null, ${v.slides.map(x => JSON.stringify(x)).join(', ')}];`)
    .replace(/const VOTE_DEF = \{[\s\S]*?\n  \};/, () => `const VOTE_DEF = ${JSON.stringify(v.votes, null, 2)};`)
    .replace(/const REACT_DEFS = \[[\s\S]*?\n  \];/, () => `const REACT_DEFS = ${JSON.stringify(v.reacts, null, 2)};`)
    .replace("const REACT_KEY = 'ferry-marsey-reacts-v1';", () => `const REACT_KEY = '${v.reactKey}';`)
    .replace("const REACT_HINT = '马西猫表态';", () => `const REACT_HINT = '${skin.reactPrompt || '表情表态'}';`);

  return out;
}

export function writeSite(dest, page, board = 'ferry') {
  fs.mkdirSync(dest, { recursive: true });
  fs.writeFileSync(path.join(dest, 'index.html'), page);
  const mediaDir = path.join(dest, 'media');
  fs.mkdirSync(mediaDir, { recursive: true });
  const v = BOARD_SITES[board]?.visuals;
  const tracks = board === 'ferry'
    ? [['media/jelly-bass.mp3', 'jelly-bass.mp3'], ['media/bonus-jiese.mp3', 'bonus-jiese.mp3']]
    : [
        [v?.audioSrc || `boards/${board}/theme.wav`, v?.audioFile || `theme-${board}.wav`],
        [v?.bonusSrc || `boards/${board}/bonus.wav`, v?.bonusFile || `bonus-${board}.wav`]
      ];
  const expected = new Map();
  for (const [srcRel, outName] of tracks) expected.set(outName, srcRel);
  for (const existing of fs.readdirSync(mediaDir)) {
    if (!expected.has(existing)) fs.rmSync(path.join(mediaDir, existing), { force: true });
  }
  for (const [outName, srcRel] of expected) {
    fs.copyFileSync(path.join(root, 'public', srcRel), path.join(mediaDir, outName));
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const board = process.env.FERRY_SITE_BOARD || 'ferry';
  const site = BOARD_SITES[board];
  const snapshot = JSON.parse(read(site.snapshot));
  const page = buildPage({ snapshot, board });
  const dest = process.env.FERRY_SITE_OUT
    ? path.resolve(process.env.FERRY_SITE_OUT)
    : path.resolve(root, '../../outputs/ferry-y2k');
  writeSite(dest, page, board);
  const primary = snapshot.rows.find(x => x.kind === 'app')?.tag || (site.head?.sourceOnly ? 'source-only' : '—');
  console.log(`${board}: ${snapshot.rows.length} releases; primary: ${primary}; ${Buffer.byteLength(page)} bytes`);
}
