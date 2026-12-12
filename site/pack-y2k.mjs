import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import C from './src/catalog.cjs';

const root = path.dirname(fileURLToPath(import.meta.url));
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

const uriCache = new Map();
const MIME = {
  '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'
};
const inline = (file, mime) => {
  if (uriCache.has(file)) return uriCache.get(file);
  const resolvedMime = mime || MIME[path.extname(file).toLowerCase()] || 'image/png';
  const uri = `data:${resolvedMime};base64,${fs.readFileSync(path.join(root, 'public', file)).toString('base64')}`;
  uriCache.set(file, uri);
  return uri;
};

const notes = `ProjectFerry banner/workbench/Charon-Marsey art: Copyright (c) 2026 摆渡计划 / ProjectFerry contributors.\nBoard stickers: Trails character portraits (Rean/Estelle, Falcom / falcom.wiki) re-captioned as non-commercial parody memes; green postbox robot (Areyoucrazytom's avatar via RoboHash / moegirl Tentacle.jpg); Twemoji glyphs (CC BY 4.0, twitter/twemoji). All rights remain with their respective owners. SCP Foundation, SCP-2565 (Alison Eckhart) and SCP-3045 concepts are CC BY-SA 3.0 (scp-wiki.wikidot.com); kiseki-lang rules are Apache-2.0 (Vincent-the-gamer/skills). All four repositories belong to RedRea1ity.\n${read('project-license.txt')}\nNo third-party runtime, typeface or tracking script is fetched.`;

const snapshot = JSON.parse(read('src/snapshot.json'));
const labels = snapshot.labels || {};
const current = snapshot.rows.find(x => x.kind === 'app');
if (!current || !snapshot.notes[current.tag]) {
  console.warn('No matching README notes or desktop release.');
}

const iconDataUri = inline('ferry-icon.png', 'image/png');

const css = [
  read('src/depot.css'),
  read('src/dispatch.css'),
  read('src/gallery.css')
].join('\n').replaceAll('../public/ferry-icon.png', () => iconDataUri);

const html = read('index.html')
  .replace('<!-- broadcast-items -->', () => C.broadcast(snapshot.rows, snapshot.notes, labels))
  .replace('<!-- release-head -->', () => C.head(snapshot.rows, labels))
  .replace('<!-- release-chain -->', () => C.chain(snapshot.rows, snapshot.notes, labels))
  .replace('<!-- readme-notes -->', () => C.noteHTML(snapshot.notes, current?.tag))
  .replace('<!-- snapshot-date -->', () => C.esc(snapshot.when))
  .replace('<link rel="stylesheet" href="./src/depot.css">', () => `<style>${css}</style>`)
  .replaceAll('./ferry-icon.png', () => iconDataUri)
  .replace('<script type="module" src="./src/depot.js"></script>', () => `<!-- ${notes} -->\n<script id="ferry-snapshot" type="application/json">${JSON.stringify(snapshot).replaceAll('<', '\\u003c')}</script>\n<script>${read('src/catalog.cjs')}\n${read('src/depot.js')}\n${read('src/player.js')}</script>`);

const page = html.replace(
  /src="\.\/([a-z0-9._-]+\.(?:webp|png|svg|jpg|jpeg))"/gi,
  (full, file) => {
    const assetPath = path.join(root, 'public', file);
    if (!fs.existsSync(assetPath)) return full;
    return `src="${inline(file)}"`;
  }
);

const dest = process.env.FERRY_SITE_OUT ? path.resolve(process.env.FERRY_SITE_OUT) : path.resolve(root, '../../outputs/ferry-y2k');
fs.mkdirSync(dest, { recursive: true });
fs.writeFileSync(path.join(dest, 'index.html'), page);
console.log(`${snapshot.rows.length} releases; primary: ${current?.tag}; ${Buffer.byteLength(page)} bytes`);

fs.mkdirSync(path.join(dest, 'media'), { recursive: true });
for (const track of ['weather-night.mp3', 'bonus-jiese.mp3']) {
  fs.copyFileSync(path.join(root, 'public', 'media', track), path.join(dest, 'media', track));
}
