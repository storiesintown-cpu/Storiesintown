// Exports a cast member, frame by frame, for a Blender plate (pipeline/plate.py; needs `npm i puppeteer three@0.159.0`).
//   node tools/plate_export.mjs --who me --until 3.6 --fps 30 --out plate
// Writes plate/who_0000.glb ... (the actor alone, in its own local space: pose, face and mouth of that frame) and
// plate/meta.json (frames, fps, and the film's camera relative to the actor at the middle of the plate).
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
const WHO = arg("--who", "me"), UNTIL = +arg("--until", "3"), FPS = +arg("--fps", "30");
const OUT = path.join(ROOT, arg("--out", "plate"));
fs.mkdirSync(OUT, { recursive: true });

const fx = path.join(ROOT, "fx");
fs.mkdirSync(fx, { recursive: true });
const sb = { console, Math, Date, JSON, Float32Array, Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Int32Array, Float64Array,
  Uint8ClampedArray, ArrayBuffer, DataView, Map, Set, WeakMap, Promise, Symbol, Object, Array, Number, String, Error, Proxy, Reflect, performance };
sb.window = sb; sb.self = sb; sb.globalThis = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(path.join(ROOT, "assets/lib/three.min.js"), "utf8"), sb);
const names = Object.keys(sb.THREE).filter((k) => /^[A-Za-z_$][\w$]*$/.test(k) && k !== "default");
fs.writeFileSync(path.join(fx, "three_shim.mjs"), `const T = window.THREE;\nexport const { ${names.join(", ")} } = T;\nexport default T;\n`);
fs.cpSync(path.join(ROOT, "node_modules", "three", "examples", "jsm"), path.join(fx, "jsm"), { recursive: true });

const index = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");
const libs = [...index.matchAll(/<script src="(assets\/lib\/[^"]+)"><\/script>/g)].map((m) => `<script src="/${m[1]}"></script>`).join("\n");
fs.writeFileSync(path.join(ROOT, "plate.html"), `<!doctype html><html><head><meta charset="utf-8">
<script type="importmap">{"imports": {"three": "/fx/three_shim.mjs"}}</script>
${libs}
</head><body><canvas id="gl" width="1080" height="1920"></canvas>
<script type="module">
import { GLTFExporter } from "/fx/jsm/exporters/GLTFExporter.js";
window.PL = {
  async boot() { await TOWN.boot(document.getElementById("gl")); return { end: TOWN.END, plate: TOWN.PLATE || null }; },
  rel(t, who) {  // camera pose in the actor's local space at time t
    TOWN.frame(t); const a = TOWN.AUTO.actor(who).root; a.updateMatrixWorld(true); TOWN.cam.updateMatrixWorld(true);
    const ap = new THREE.Vector3(), aq = new THREE.Quaternion(), as = new THREE.Vector3(); a.matrixWorld.decompose(ap, aq, as);
    const frame = new THREE.Matrix4().compose(ap, aq, new THREE.Vector3(1, 1, 1));  // unscaled: the glb keeps the actor's size
    const m = frame.invert().multiply(TOWN.cam.matrixWorld);
    const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); m.decompose(p, q, s);
    const U = TOWN.post.uniforms;
    return { pos: p.toArray(), quat: q.toArray(), fov: TOWN.cam.fov, scale: new THREE.Vector3().setFromMatrixScale(a.matrixWorld).toArray(),
             look: { bars: U.bars ? U.bars.value : 0, vig: U.vig ? U.vig.value : 0 } };
  },
  async glb(t, who) {
    TOWN.frame(t);
    const a = TOWN.AUTO.actor(who).root;
    const keep = [a.position.clone(), a.quaternion.clone(), a.scale.clone(), a.visible];
    const ws = new THREE.Vector3().setFromMatrixScale(a.matrixWorld);
    a.position.set(0, 0, 0); a.quaternion.identity(); a.scale.copy(ws); a.visible = true; a.updateMatrixWorld(true);
    const buf = await new GLTFExporter().parseAsync(a, { binary: true, onlyVisible: true, maxTextureSize: 1024 });
    a.position.copy(keep[0]); a.quaternion.copy(keep[1]); a.scale.copy(keep[2]); a.visible = keep[3];
    let s = ""; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
    return btoa(s);
  },
};
window.PL_READY = true;
</script></body></html>`);

const MIME = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".png": "image/png",
  ".jpg": "image/jpeg", ".otf": "font/otf", ".ttf": "font/ttf", ".woff2": "font/woff2", ".svg": "image/svg+xml" };
const server = http.createServer((q, r) => {
  const f = path.join(ROOT, decodeURIComponent(q.url.split("?")[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "Content-Type": MIME[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
}).listen(0);
const browser = await puppeteer.launch({ headless: true, protocolTimeout: 900000,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-sandbox"] });
const page = await browser.newPage();
page.on("pageerror", (e) => console.log("pageerror", e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/plate.html`, { waitUntil: "load", timeout: 300000 });
await page.waitForFunction("window.PL_READY === true", { timeout: 300000 });
const info = await page.evaluate("PL.boot()");
const until = info.plate || UNTIL;
const n = Math.round(until * FPS);
const cam = await page.evaluate(`PL.rel(${(until * 0.3).toFixed(3)}, ${JSON.stringify(WHO)})`);
for (let f = 0; f < n; f++) {
  const b64 = await page.evaluate(`PL.glb(${(f / FPS).toFixed(4)}, ${JSON.stringify(WHO)})`);
  fs.writeFileSync(path.join(OUT, `who_${String(f).padStart(4, "0")}.glb`), Buffer.from(b64, "base64"));
  if (f % 20 === 0) console.log("frame", f, "/", n);
}
fs.writeFileSync(path.join(OUT, "meta.json"), JSON.stringify({ who: WHO, fps: FPS, frames: n, until, cam, look: cam.look }, null, 1));
console.log("plate export:", n, "frames until", until.toFixed(2), "s");
await browser.close(); server.close();
