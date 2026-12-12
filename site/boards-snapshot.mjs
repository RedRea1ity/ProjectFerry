/**
 * Build per-board release snapshots via api.github.com only.
 * raw.githubusercontent.com is unreachable on this machine, so READMEs come
 * from the contents API (base64) instead of the raw host.
 */
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { BOARD_SITES, BOARD_KEYS } from './boards.mjs';

const root = path.dirname(fileURLToPath(import.meta.url));
const token = process.env.FERRY_GITHUB_TOKEN || '';

const get = async (url, raw = false) => {
  const headers = { 'User-Agent': 'RedRea1ity-Boards', Accept: 'application/vnd.github+json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  const r = await fetch(url, { headers, signal: AbortSignal.timeout(25000) });
  if (!r.ok) throw Error(`GitHub ${r.status} ${url}`);
  return raw ? r.text() : r.json();
};

const ctx = { module: { exports: {} } };
vm.runInNewContext(fs.readFileSync(path.join(root, 'src/catalog.cjs'), 'utf8'), ctx, { filename: 'catalog.cjs' });
const C = ctx.module.exports;

// Which tag is the "desktop/app" head for each board; catalog.normalize only
// recognises /^v?\d+\./ so prefixed tags need an explicit promotion.
const APP_RULE = {
  ferry: () => null,
  scipnet: () => null,
  alison: rows => rows.find(r => /^kiseki-v/i.test(r.tag)),
  bzzip: () => null
};

async function readme(repoName) {
  try {
    const j = await get(`https://api.github.com/repos/RedRea1ity/${repoName}/readme`);
    if (!j.content) return '';
    return Buffer.from(j.content.replace(/\s/g, ''), 'base64').toString('utf8');
  } catch (e) {
    console.warn(`${repoName}: README unavailable (${e.message})`);
    return '';
  }
}

for (const key of BOARD_KEYS) {
  if (key === 'ferry') continue; // main hub keeps its own snapshot.mjs pipeline
  const site = BOARD_SITES[key];
  const repoName = site.repo.split('/').pop();
  const [releases, md] = await Promise.all([
    get(`${site.api}/releases?per_page=100`),
    readme(repoName)
  ]);
  const rows = C.normalize(releases);
  const promoted = APP_RULE[key]?.(rows);
  if (promoted) rows.forEach(r => { r.kind = r === promoted ? 'app' : 'other'; });
  const snapshot = {
    when: C.date(new Date().toISOString()).slice(0, 10),
    rows,
    notes: C.readNotes(md),
    labels: C.readLabels(md)
  };
  const out = path.join(root, site.snapshot);
  fs.writeFileSync(out, JSON.stringify(snapshot, null, 2) + '\n');
  console.log(`${key}: ${rows.length} releases; app=${promoted?.tag || (rows.find(r => r.kind === 'app')?.tag || '—')}; notes=${Object.keys(snapshot.notes).length}; labels=${Object.keys(snapshot.labels).length}`);
}
