import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
console.log('=== [1/2] Regenerating board stickers & assets ===');
execFileSync('python', [path.join(root, 'make-board-assets.py')], { cwd: root, stdio: 'inherit' });

console.log('=== [2/2] Packing all 4 sites into dist/<board> ===');
for (const board of ['ferry', 'scipnet', 'alison', 'bzzip']) {
  const outDir = path.join(root, 'dist', board);
  execFileSync('node', [path.join(root, 'pack-y2k.mjs')], {
    cwd: root,
    stdio: 'inherit',
    env: { ...process.env, FERRY_SITE_BOARD: board, FERRY_SITE_OUT: outDir }
  });
}
console.log('=== Done: ferry, scipnet, alison, bzzip ===');
