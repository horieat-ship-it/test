/**
 * アプリアイコン（icons/*.png）を生成するスクリプト。
 * 猫の顔を Canvas で描いて PNG に書き出します。
 *
 *   npm i -D playwright
 *   node tools/make-icons.mjs
 *
 * 生成済みの PNG はリポジトリに入っているので、
 * アイコンのデザインを変えたいときだけ実行すれば十分です。
 */
import { chromium } from 'playwright';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const sizes = [1024, 512, 192, 180, 152, 120];

const page = `<!DOCTYPE html><meta charset="utf-8"><body style="margin:0">
<canvas id="c"></canvas>
<script>
function drawIcon(size) {
  const c = document.getElementById('c');
  c.width = c.height = size;
  const x = c.getContext('2d');
  const u = size / 100;              // 100 を基準にした単位
  const S = (n) => n * u;

  // 背景（夜空）
  const bg = x.createLinearGradient(0, 0, 0, size);
  bg.addColorStop(0, '#141a4a');
  bg.addColorStop(0.55, '#1b1748');
  bg.addColorStop(1, '#2a1140');
  x.fillStyle = bg;
  x.fillRect(0, 0, size, size);

  // 星
  x.fillStyle = 'rgba(255,255,255,0.85)';
  const stars = [[12,14,1.1],[26,8,0.7],[82,18,1.2],[90,40,0.8],[8,42,0.9],
                 [70,9,0.6],[18,80,0.8],[88,78,1.0],[50,6,0.7],[95,60,0.7]];
  for (const [sx, sy, sr] of stars) {
    x.beginPath(); x.arc(S(sx), S(sy), S(sr), 0, Math.PI * 2); x.fill();
  }

  // 月
  x.globalAlpha = 0.25;
  x.fillStyle = '#fff6d0';
  x.beginPath(); x.arc(S(80), S(24), S(12), 0, Math.PI * 2); x.fill();
  x.globalAlpha = 0.25;
  x.fillStyle = '#181c4c';
  x.beginPath(); x.arc(S(75), S(20), S(11), 0, Math.PI * 2); x.fill();
  x.globalAlpha = 1;

  // ここから猫（中心 50,54 / 顔の半径 30 くらい）
  x.save();
  x.translate(S(50), S(56));

  // 耳
  x.fillStyle = '#ffc078';
  x.beginPath(); x.moveTo(S(-27), S(-16)); x.lineTo(S(-17), S(-40)); x.lineTo(S(-5), S(-22)); x.closePath(); x.fill();
  x.beginPath(); x.moveTo(S(27), S(-16)); x.lineTo(S(17), S(-40)); x.lineTo(S(5), S(-22)); x.closePath(); x.fill();
  x.fillStyle = '#ff9ec4';
  x.beginPath(); x.moveTo(S(-22), S(-18)); x.lineTo(S(-16.5), S(-33)); x.lineTo(S(-10), S(-20)); x.closePath(); x.fill();
  x.beginPath(); x.moveTo(S(22), S(-18)); x.lineTo(S(16.5), S(-33)); x.lineTo(S(10), S(-20)); x.closePath(); x.fill();

  // 顔
  x.fillStyle = '#ffd9a8';
  x.beginPath(); x.ellipse(0, 0, S(30), S(26), 0, 0, Math.PI * 2); x.fill();

  // 目
  x.fillStyle = '#2b2b3d';
  x.beginPath(); x.ellipse(S(-11), S(-3), S(4.6), S(6.4), 0, 0, Math.PI * 2); x.fill();
  x.beginPath(); x.ellipse(S(11), S(-3), S(4.6), S(6.4), 0, 0, Math.PI * 2); x.fill();
  x.fillStyle = '#fff';
  x.beginPath(); x.arc(S(-9.4), S(-5.4), S(1.8), 0, Math.PI * 2); x.fill();
  x.beginPath(); x.arc(S(12.6), S(-5.4), S(1.8), 0, Math.PI * 2); x.fill();

  // 鼻と口
  x.fillStyle = '#ff8fb0';
  x.beginPath(); x.moveTo(0, S(8)); x.lineTo(S(-4), S(4)); x.lineTo(S(4), S(4)); x.closePath(); x.fill();
  x.strokeStyle = '#a9744a'; x.lineWidth = S(1.4); x.lineCap = 'round';
  x.beginPath();
  x.moveTo(0, S(8)); x.quadraticCurveTo(S(-5), S(12), S(-9), S(8));
  x.moveTo(0, S(8)); x.quadraticCurveTo(S(5), S(12), S(9), S(8));
  x.stroke();

  // ヒゲ
  x.strokeStyle = 'rgba(255,255,255,0.8)'; x.lineWidth = S(1.1);
  x.beginPath();
  x.moveTo(S(-15), S(6)); x.lineTo(S(-33), S(2));
  x.moveTo(S(-15), S(10)); x.lineTo(S(-33), S(12));
  x.moveTo(S(15), S(6)); x.lineTo(S(33), S(2));
  x.moveTo(S(15), S(10)); x.lineTo(S(33), S(12));
  x.stroke();
  x.restore();

  // 肉球ビーム（下のアクセント）
  x.fillStyle = '#ffb3d1';
  x.shadowColor = '#ff8fb0'; x.shadowBlur = S(6);
  x.beginPath(); x.ellipse(S(50), S(92), S(4.5), S(5.5), 0, 0, Math.PI * 2); x.fill();
  x.beginPath(); x.arc(S(45.5), S(86.5), S(2.2), 0, Math.PI * 2); x.fill();
  x.beginPath(); x.arc(S(50), S(84.5), S(2.2), 0, Math.PI * 2); x.fill();
  x.beginPath(); x.arc(S(54.5), S(86.5), S(2.2), 0, Math.PI * 2); x.fill();
  x.shadowBlur = 0;

  return c.toDataURL('image/png');
}
</script></body>`;

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined
});
const tab = await browser.newPage();
await tab.setContent(page);

mkdirSync(join(root, 'icons'), { recursive: true });
for (const size of sizes) {
  const dataUrl = await tab.evaluate((s) => drawIcon(s), size);
  const png = Buffer.from(dataUrl.split(',')[1], 'base64');
  writeFileSync(join(root, 'icons', `icon-${size}.png`), png);
  console.log(`icons/icon-${size}.png (${png.length} bytes)`);
}
await browser.close();
