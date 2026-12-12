import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { BOARD_SITES, BOARD_SKIN } from './boards.mjs';

const root = path.dirname(fileURLToPath(import.meta.url));
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

const MIME = {
  '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'
};

const notes = `ProjectFerry banner/workbench/Charon-Marsey art: Copyright (c) 2026 摆渡计划 / ProjectFerry contributors.\nBoard stickers: Trails character portraits (Rean/Estelle, Falcom / falcom.wiki) re-captioned as non-commercial parody memes; green postbox robot (Areyoucrazytom's avatar via RoboHash / moegirl Tentacle.jpg); Twemoji glyphs (CC BY 4.0, twitter/twemoji). All rights remain with their respective owners. SCP Foundation, SCP-2565 (Alison Eckhart) and SCP-3045 concepts are CC BY-SA 3.0 (scp-wiki.wikidot.com); kiseki-lang rules are Apache-2.0 (Vincent-the-gamer/skills). All four repositories belong to RedRea1ity.\n${read('project-license.txt')}\nNo third-party runtime, typeface or tracking script is fetched.`;

/** Evaluate catalog.cjs with this board's repo/api baked in, so both the
 *  build-time renderers and the inlined browser copy agree on link targets. */
function catalogFor(site) {
  const src = read('src/catalog.cjs')
    .replace("const repo = 'https://github.com/RedRea1ity/ProjectFerry';", () => `const repo = '${site.repo}';`)
    .replace("const api = 'https://api.github.com/repos/RedRea1ity/ProjectFerry';", () => `const api = '${site.api}';`);
  const ctx = { module: { exports: {} } };
  vm.runInNewContext(src, ctx, { filename: 'catalog.cjs' });
  const C = ctx.module.exports;
  if (!C) throw Error('catalog.cjs did not expose FerryCatalog');
  C.setHead(site.head);
  return { C, src };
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
  if (!current || !snapshot.notes[current.tag]) {
    console.warn(`${board}: no matching README notes or desktop release.`);
  }

  const iconDataUri = inline('ferry-icon.png', 'image/png');
  const css = [
    read('src/depot.css'),
    read('src/dispatch.css'),
    read('src/gallery.css')
  ].join('\n').replaceAll('../public/ferry-icon.png', () => iconDataUri);

  const inlineJs = `${catalogSrc}\n${read('src/depot.js')}\n${read('src/player.js')}`;

  let html = read('index.html')
    .replace('<!-- broadcast-items -->', () => C.broadcast(snapshot.rows, snapshot.notes, labels))
    .replace('<!-- release-head -->', () => C.head(snapshot.rows, labels))
    .replace('<!-- release-chain -->', () => C.chain(snapshot.rows, snapshot.notes, labels))
    .replace('<!-- readme-notes -->', () => C.noteHTML(snapshot.notes, current?.tag))
    .replace('<!-- snapshot-date -->', () => C.esc(snapshot.when))
    .replace('<link rel="stylesheet" href="./src/depot.css">', () => `<style>${css}</style>`)
    .replaceAll('./ferry-icon.png', () => iconDataUri)
    .replace('<script type="module" src="./src/depot.js"></script>', () => `<!-- ${notes} -->\n<script id="ferry-snapshot" type="application/json">${JSON.stringify(snapshot).replaceAll('<', '\\u003c')}</script>\n<script>${inlineJs}</script>`);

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

/** Same skin, different board: identity text, default BBS board, cross-site nav. */
function applyBoardSkin(html, site, board) {
  const skin = BOARD_SKIN[board] || {};
  let out = html
    .replace('<body id="top">', () => `<body id="top" data-home-board="${board}" data-site="${site.repo}">`)
    .replace(/<title>.*?<\/title>/, () => `<title>${site.title}</title>`)
    .replace(/(<meta name="description" content=")[^"]*(")/, () => `$1${site.description}$2`)
    .replace('<h1 id="title">/ferry/ - 摆渡计划</h1>', () => `<h1 id="title">${site.h1}</h1>`)
    .replace(/<p class="board-kicker">.*?<\/p>/, () => `<p class="board-kicker">${site.kicker}</p>`);

  if (skin.umbrella) out = out.replace(/<p class="board-umbrella">.*?<\/p>/s, () => `<p class="board-umbrella">${skin.umbrella}</p>`);
  if (skin.motto) out = out.replace(/<p class="motto">.*?<\/p>/s, () => `<p class="motto">${skin.motto}</p>`);
  if (skin.footer) out = out.replace('<strong>/index/ · RedRea1ity 地下综合发布所（主推 /ferry/ 摆渡计划）</strong>', () => `<strong>${skin.footer}</strong>`);
  if (skin.boardTag) out = out.replace('<span>[/f/ FERRY STICKY]</span>', () => `<span>${skin.boardTag}</span>`);
  if (skin.intro) out = out.replace(/<p class="greentext">&gt;be me，本来只想给一万个生肉发船票[^\n]*<\/p>/, () => `<p class="greentext">${skin.intro}</p>`);
  if (skin.intro2) out = out.replace(/<p>于是单板发布所就地扩建成.*?<\/p>/s, () => `<p>${skin.intro2}</p>`);
  // Replace the hub-only Charon lore / devlog with this board's own voice.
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
  out = out.replace('https://github.com/RedRea1ity/ProjectFerry#readme', () => `${site.repo}#readme`);
  // The sticky/main-push card stays the hub's /ferry/ OP on every site: the
  // hub is the designated flagship. Sibling sites keep their own board voice.
  if (skin.boardTag) out = out.replace('<span>[/f/ FERRY STICKY]</span>', () => `<span>${skin.boardTag}</span>`);

  for (const [key, target] of Object.entries(site.nav)) {
    out = out.replace(
      new RegExp(`<a href="#(?:index|top|scipnet|alison|bzzip|forum)" data-board="${key}"`),
      () => `<a href="${target}" data-board="${key}"`);
  }
  out = applyBoardVisuals(out, site, board);
  // Repoint hub-hardcoded HTML links (repo / releases / issue entry points) at
  // this board's repo. The inlined JS after the snapshot script keeps its own
  // BOARDS map, where /ferry/ must still point at the main hub.
  const cut = out.indexOf('<script id="ferry-snapshot"');
  if (cut > 0) {
    out = out.slice(0, cut).replaceAll('https://github.com/RedRea1ity/ProjectFerry', site.repo) + out.slice(cut);
  }
  return out;
}

/** Replace every ferry-only visual and its interaction copy with the board's
 *  own asset pack. Called before the generic ./image inliner, so paths stay
 *  readable here and become data: URIs at the very end of buildPage(). */
function applyBoardVisuals(html, site, board) {
  const v = site.visuals;
  if (!v) return html;
  const skin = BOARD_SKIN[board] || {};
  const base = path.basename;
  const keys = ['smug', 'panic', 'shill'];
  const label = { scipnet: 'RAISA', alison: 'KISEKI', bzzip: 'SCP-3045' }[board];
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
        `          <img data-marsey="${key}" src="./${v.stickers[i]}" width="320" height="320" alt="${v.stickerAlts[i]}">\n` +
        `          <span>${v.stickerCodes[i]}</span>\n` +
        `          <small>${v.stickerLabels[i]}</small>\n` +
        `        </button>`).join('\n') + `\n      </div>`)
    .replace('charon_ferry_dock.webp', () => base(v.hero))
    .replace('src="./ferry-last-boat-l10n.webp"', () => `src="./${v.hero}"`)
    .replace('alt="暮色中的渡口，身穿水色宽袖外套的看板娘卡戎递出译稿"', () => `alt="${site.h1} 主题插画"`)
    .replace('aria-label="放大或缩小卡戎渡口插画"', () => 'aria-label="放大或缩小项目主题插画"')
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
    .replace('<option value="./media/weather-night.mp3">The Greatest Bits — Wii Weather Forecast Channel (Night) (Instrumental)</option>', () =>
      `<option value="./media/theme-${board}.wav">${v.audioLabel}</option>`)
    .replace('src="./media/weather-night.mp3"', () => `src="./media/theme-${board}.wav"`)
    .replace('<label for="bonus-audio">揽佬 SKAI ISYOURGOD · 戒色</label>', () => `<label for="bonus-audio">${v.audioLabel}</label>`)
    .replace('src="./media/bonus-jiese.mp3"', () => `src="./media/bonus-${board}.wav"`)
    .replace('[SPOILER] /secret/ - 隐藏发癫彩蛋', () => `[SPOILER] /secret/ - ${site.h1.split(' - ')[0]} 隐藏彩蛋`)
    .replace(/<p id="board-toast"[^>]*>[\s\S]*?<\/p>/, () =>
      `<p id="board-toast" class="board-toast" role="status" aria-live="polite">${skin.intro || '>本板已接通对应仓库 Issues。'}</p>`);

  const ferryRescue = { scipnet: 'RAISA 不负责捞人', alison: '没有那个必要', bzzip: '收容失效不负责' }[board];
  const devlog = {
    scipnet: ['RAISA 终端值周日志 / SHIFT LOG', 'RAISA_Terminal', '!!LEVEL-3'],
    alison: ['双主线对线记录 / INTERVIEW 2565-K', 'Anonymous', '!!2565-K'],
    bzzip: ['异常压缩测试日志 / TEST LOG 3045.1', 'D-Class_Tester', '!!TEMPEST']
  }[board];
  out = out
    .replace('作者发癫自白 / SCHIZO DEVLOG', () => devlog[0])
    .replace('<span class="ib-name">Charon</span>', () => `<span class="ib-name">${devlog[1]}</span>`)
    .replace('<span class="ib-capcode">!!L10N-BOT</span>', () => `<span class="ib-capcode">${devlog[2]}</span>`)
    .replace('卡戎不负责捞人', () => ferryRescue)
    .replace('卡戎不负责打捞青春', () => ferryRescue)
    .replace('炸档卡戎只负责递单程船票', () => '出问题请去对应仓库 Issues 开串对线');
  // Keep the interaction model, swap every ferry-specific script constant.
  out = out
    .replace(/const QUIPS = \{[\s\S]*?\n  \};/, () => `const QUIPS = ${JSON.stringify(v.quips, null, 2)};`)
    .replace(/const SLIDES = \[[\s\S]*?\n  \];/, () => `const SLIDES = [null, ${v.slides.map(x => JSON.stringify(x)).join(', ')}];`)
    .replace(/const REACT_DEFS = \[[\s\S]*?\n  \];/, () => `const REACT_DEFS = ${JSON.stringify(v.reacts, null, 2)};`)
    .replace("const REACT_KEY = 'ferry-marsey-reacts-v1';", () => `const REACT_KEY = '${v.reactKey}';`);
  return out;
}

export function writeSite(dest, page, board = 'ferry') {
  fs.mkdirSync(dest, { recursive: true });
  fs.writeFileSync(path.join(dest, 'index.html'), page);
  fs.mkdirSync(path.join(dest, 'media'), { recursive: true });
  if (board === 'ferry') {
    for (const track of ['weather-night.mp3', 'bonus-jiese.mp3']) {
      fs.copyFileSync(path.join(root, 'public', 'media', track), path.join(dest, 'media', track));
    }
  } else {
    for (const stem of ['theme', 'bonus']) {
      fs.copyFileSync(path.join(root, 'public', 'boards', board, `${stem}.wav`),
        path.join(dest, 'media', `${stem}-${board}.wav`));
    }
  }
}

// CLI entry: unchanged behaviour for the main hub; FERRY_SITE_BOARD picks a sibling.
if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const board = process.env.FERRY_SITE_BOARD || 'ferry';
  const site = BOARD_SITES[board];
  const snapshot = JSON.parse(read(site.snapshot));
  const page = buildPage({ snapshot, board });
  const dest = process.env.FERRY_SITE_OUT
    ? path.resolve(process.env.FERRY_SITE_OUT)
    : path.resolve(root, '../../outputs/ferry-y2k');
  writeSite(dest, page, board);
  const primary = snapshot.rows.find(x => x.kind === 'app')?.tag || '—';
  console.log(`${board}: ${snapshot.rows.length} releases; primary: ${primary}; ${Buffer.byteLength(page)} bytes`);
}
