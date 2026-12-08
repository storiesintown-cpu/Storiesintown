import pw from "/opt/npm-tools/node_modules/playwright/index.js"; const { chromium } = pw;
const [,, url, out, w, h, mode, ...times] = process.argv;
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome", args: ["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"] });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
await p.goto(`${url}?w=${w}&h=${h}`);
await p.waitForFunction(() => window.END || window.err, null, { timeout: 120000 });
for (const t of times) {
  await p.evaluate(([t, mode]) => {
    const T = TOWN; window.__t = window.__t || 0;
    for (let x = window.__t; x < +t; x += 1/30) T.frame(x);
    T.frame(+t); window.__t = +t;
    if (mode !== "cut") return;
    for (const k of Object.keys(T.WORLD || {})) { const o = T.WORLD[k]; if (o && o.isObject3D) o.visible = false; }
    for (const o of [T.sky, T.stars, T.moon, T.clouds]) if (o) o.visible = false;
    const bg = T.scene.background, fog = T.scene.fog;
    T.scene.background = new THREE.Color("#00ff00"); T.scene.fog = null;
    T.R.setRenderTarget(T.rt); T.R.render(T.scene, T.cam); T.R.setRenderTarget(null); T.R.render(T.postScene, T.postCam);
    T.scene.background = bg; T.scene.fog = fog;
    for (const o of [T.sky, T.stars, T.moon, T.clouds]) if (o) o.visible = true;
  }, [t, mode]);
  await p.locator("#gl").screenshot({ timeout: 180000, path: `${out}_${t}.png` });
  console.log("shot", t);
}
await b.close();
