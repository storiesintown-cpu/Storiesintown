import pw from "/opt/npm-tools/node_modules/playwright/index.js"; const { chromium } = pw;
const [,, page_url, out, w, h, ...times] = process.argv;
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome", args: ["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"] });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on("console", m => { if (m.type()==="error") console.log("console:", m.text()); });
await p.goto(`${page_url}?w=${w}&h=${h}`);
await p.waitForFunction(() => window.END || window.err, null, { timeout: 120000 });
const err = await p.evaluate(() => window.err); if (err) { console.log(err); process.exit(1); }
for (const t of times) {
  await p.evaluate(t => { window.__t = window.__t || 0; for (let x = window.__t; x < +t; x += 1/30) TOWN.frame(x); TOWN.frame(+t); window.__t = +t; }, t);
  await p.waitForTimeout(300);
  await p.locator("#gl").screenshot({ timeout: 180000, path: `${out}_${t}.png` });
  console.log("shot", t);
}
await b.close();
