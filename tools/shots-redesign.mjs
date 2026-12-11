// Screenshot 10 halaman KasirStok (desktop 1440 + HP 390) + cek overflow & console.
// Pakai: node tools/shots-redesign.mjs   (server harus sudah jalan di :5000)
import { chromium } from 'playwright';
import fs from 'node:fs';

const BASE = 'http://127.0.0.1:5000';
const OUT = '/home/hatch/workspace/kasir-stok/shots/';

const PAGES = [
  ['login', '/login', false],
  ['dashboard', '/dashboard', true],
  ['pos', '/kasir/', true],
  ['produk', '/produk/', true],
  ['stok', '/produk/stok', true],
  ['transaksi', '/kasir/transaksi', true],
  ['struk', '/kasir/struk/1', true],
  ['laporan', '/laporan/', true],
  ['laporan-harian', '/laporan/harian', true],
  ['laporan-menipis', '/laporan/stok-menipis', true],
];

const results = [];
const browser = await chromium.launch();
for (const [w, h, tag] of [[1440, 900, 'd1440'], [390, 844, 'm390']]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('requestfailed', (r) => errors.push('REQFAIL ' + r.url()));
  // login (kecuali halaman login itu sendiri)
  await page.goto(BASE + '/login', { waitUntil: 'domcontentloaded' });
  await page.fill('#username', 'admin');
  await page.fill('#password', 'admin123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {});
  for (const [name, path, needAuth] of PAGES) {
    await page.goto(BASE + path, { waitUntil: 'networkidle' }).catch(() => {});
    await page.waitForTimeout(500);
    const m = await page.evaluate(() => ({
      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      scrollW: document.documentElement.scrollWidth,
      clientW: document.documentElement.clientWidth,
    }));
    const file = `${OUT}${name}-${tag}.png`;
    await page.screenshot({ path: file, fullPage: false });
    results.push({ page: name, size: tag, overflow: m.overflow, errors: [...errors] });
    errors.length = 0;
  }
  await ctx.close();
}
await browser.close();
console.log(JSON.stringify(results, null, 2));
const bad = results.filter((r) => r.overflow !== 0 || r.errors.length > 0);
console.log(bad.length === 0 ? 'SEMUA BERSIH: overflow 0, 0 console error' : 'ADA MASALAH: ' + bad.length + ' halaman');
