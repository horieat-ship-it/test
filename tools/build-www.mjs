/**
 * ネイティブアプリ（Capacitor）に渡すための www/ を作るスクリプト。
 * ゲーム本体はリポジトリ直下にあるので、必要なファイルだけを www/ にコピーします。
 *
 *   npm run build
 */
import { cpSync, mkdirSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(root, 'www');

const FILES = ['index.html', 'manifest.webmanifest', 'sw.js'];
const DIRS = ['icons'];

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

for (const f of FILES) cpSync(join(root, f), join(out, f));
for (const d of DIRS) cpSync(join(root, d), join(out, d), { recursive: true });

console.log(`www/ を作りました: ${[...FILES, ...DIRS.map((d) => d + '/')].join(', ')}`);
