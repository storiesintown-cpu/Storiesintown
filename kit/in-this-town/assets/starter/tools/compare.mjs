// Render comparison stills (used by pipeline/render_compare.py, needs `npm i puppeteer three@0.159.0` in the project).
//   node tools/compare.mjs --times 3.2,11.8,25.4 --out cmp
// For every time writes cmp/A_<i>.png (the approved look), cmp/B_<i>.png (TOWN_FX: supersampling + AO + bloom),
// and cmp/C_<i>.glb + cmp/C_<i>.json (the 3D scene at that moment and its light, for tools/blender_still.py).
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import vm from "node:vm";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const require = createRequire(path.join(ROOT, "package.json"));
const puppeteer = require("puppeteer");
const arg = (n, d) => { const i = process.argv.indexOf(n); return i > 0 ? process.argv[i + 1] : d; };
const TIMES = arg("--times", "1").split(",").map(Number);
const OUT = path.join(ROOT, arg("--out", "cmp"));
fs.mkdirSync(OUT, { recursive: true });

// 1) ES-module shim so the official three@0.159 GLTFExporter can use the kit's global THREE build
const fx = path.join(ROOT, "fx");
fs.mkdirSync(fx, { recursive: true });
const sb = { console, Math, Date, JSON, Float32Array, Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Int32Array, Float64Array,
  Uint8ClampedArray, ArrayBuffer, DataView, Map, Set, WeakMap, Promise, Symbol, Object, Array, Number, String, Error, Proxy, Reflect, performance };
sb.window = sb; sb.self = sb; sb.globalThis = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(path.join(ROOT, "assets/lib/three.min.js"), "utf8"), sb);
const names = Object.keys(sb.THREE).filter((k) => /^[A-Za-z_$][\w$]*$/.test(k) && k !== "default");
fs.writeFileSync(path.join(fx, "three_shim.mjs"), `const T = window.THREE;\nexport const { ${names.join(", ")} } = T;\nexport default T;\n`);
const jsm = path.join(ROOT, "node_modules", "three", "examples", "jsm");
fs.cpSync(jsm, path.join(fx, "jsm"), { recursive: true });

// 2) the comparison page: the film's libraries, one canvas, the exporter
const index = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");
const libs = [...index.matchAll(/<script src="(assets\/lib\/[^"]+)"><\/script>/g)].map((m) => `<script src="/${m[1]}"></script>`).join("\n");
fs.writeFileSync(path.join(ROOT, "compare.html"), `<!doctype html><html><head><meta charset="utf-8">
<script>window.TOWN_FX = new URLSearchParams(location.search).get("fx") === "1" ? 1 : 0;</script>
<script type="importmap">{"imports": {"three": "/fx/three_shim.mjs"}}</script>
${libs}
<style>html,body{margin:0;background:#000}#gl{width:1080px;height:1920px}</style></head>
<body><canvas id="gl" width="1080" height="1920"></canvas>
<script type="module">
import { GLTFExporter } from "/fx/jsm/exporters/GLTFExporter.js";
window.CMP = {
  async boot() { await TOWN.boot(document.getElementById("gl")); return TOWN.END; },
  shot(t) { TOWN.frame(t); return document.getElementById("gl").toDataURL("image/png"); },
  async glb(t) {
    const T = TOWN; T.frame(t);
    const hide = [T.sky, T.stars, T.moon].filter(Boolean), was = hide.map((o) => o.visible);
    hide.forEach((o) => (o.visible = false));
    T.scene.add(T.cam);
    const c = (x) => "#" + x.getHexString();
    const info = { t, fov: T.cam.fov, near: T.cam.near, far: T.cam.far,
      sky: { top: c(T.skyMat.uniforms.top.value), mid: c(T.skyMat.uniforms.mid.value), bot: c(T.skyMat.uniforms.bot.value) },
      fog: T.scene.fog ? { color: c(T.scene.fog.color), near: T.scene.fog.near, far: T.scene.fog.far } : null,
      hemi: { sky: c(T.hemi.color), ground: c(T.hemi.groundColor), i: T.hemi.intensity },
      sun: { pos: T.sun.position.toArray(), target: T.sun.target.position.toArray(), color: c(T.sun.color), i: T.sun.intensity },
      fill: { pos: T.fill.position.toArray(), color: c(T.fill.color), i: T.fill.intensity },
      spot: { pos: T.spot.position.toArray(), target: T.spot.target.position.toArray(), color: c(T.spot.color), i: T.spot.intensity, angle: T.spot.angle, pen: T.spot.penumbra, dist: T.spot.distance },
      points: T.points.map((p) => ({ pos: p.getWorldPosition(new THREE.Vector3()).toArray(), color: c(p.color), i: p.intensity, dist: p.distance })),
      post: { exposure: T.post.uniforms.exposure.value, sat: T.post.uniforms.sat.value, vig: T.post.uniforms.vig.value, tint: c(T.post.uniforms.tint.value),
              flash: T.post.uniforms.flash.value, dark: T.post.uniforms.dark.value, sepia: T.post.uniforms.sepia.value,
              bars: T.post.uniforms.bars ? T.post.uniforms.bars.value : 0, bloom: T.post.uniforms.bloom ? T.post.uniforms.bloom.value : 0 },
      cam: { pos: T.cam.getWorldPosition(new THREE.Vector3()).toArray(), quat: T.cam.getWorldQuaternion(new THREE.Quaternion()).toArray() } };
    const buf = await new GLTFExporter().parseAsync(T.scene, { binary: true, onlyVisible: true, maxTextureSize: 2048 });
    T.scene.remove(T.cam); hide.forEach((o, i) => (o.visible = was[i]));
    let s = ""; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
    return { glb: btoa(s), info };
  },
};
window.CMP_READY = true;
</script></body></html>`);

// 3) a tiny static server (modules don't load from file://)
const MIME = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".png": "image/png",
  ".jpg": "image/jpeg", ".otf": "font/otf", ".ttf": "font/ttf", ".woff2": "font/woff2", ".svg": "image/svg+xml" };
const server = http.createServer((q, r) => {
  const f = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "Content-Type": MIME[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
}).listen(0);
const port = server.address().port;

const browser = await puppeteer.launch({ headless: true, protocolTimeout: 900000,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox", "--window-size=1080,1920"] });
const timing = {};
for (const mode of ["A", "B"]) {
  const page = await browser.newPage();
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") console.log(`[${mode}]`, m.text().slice(0, 300)); });
  page.on("pageerror", (e) => console.log(`[${mode}] pageerror`, e.message));
  await page.setViewport({ width: 1080, height: 1920 });
  await page.goto(`http://127.0.0.1:${port}/compare.html?fx=${mode === "B" ? 1 : 0}`, { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction("window.CMP_READY === true", { timeout: 300000 });
  await page.evaluate("CMP.boot()");
  for (let i = 0; i < TIMES.length; i++) {
    await page.evaluate(`CMP.shot(${TIMES[i]})`); // warm-up (shaders, shadow maps)
    const t0 = Date.now();
    const url = await page.evaluate(`CMP.shot(${TIMES[i]})`);
    timing[`${mode}_${i}`] = (Date.now() - t0) / 1000;
    fs.writeFileSync(path.join(OUT, `${mode}_${i}.png`), Buffer.from(url.split(",")[1], "base64"));
    if (mode === "A") {
      const r = await page.evaluate(`CMP.glb(${TIMES[i]})`);
      fs.writeFileSync(path.join(OUT, `C_${i}.glb`), Buffer.from(r.glb, "base64"));
      fs.writeFileSync(path.join(OUT, `C_${i}.json`), JSON.stringify(r.info, null, 1));
    }
    console.log(mode, i, TIMES[i], timing[`${mode}_${i}`], "s");
  }
  await page.close();
}
fs.writeFileSync(path.join(OUT, "timing_browser.json"), JSON.stringify(timing, null, 1));
await browser.close(); server.close();
