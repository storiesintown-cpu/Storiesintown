/* "In This Town" engine, the realm beyond the town: more fantasy sets (throne room, dragon cave, castle courtyard, volcano,
   ice kingdom, swamp, sky islands, market village, temple ruins) and fantasy creatures as props (dragon, wolf, phoenix,
   unicorn, golem, slime, owl, spider, egg, griffin). Sets sit at x 3000..3800; creatures animate from time alone. */
(function () {
  const T = window.TOWN;
  const M = (c, o) => T.mat(c, o);
  const box = (p, w, h, d, mat, x, y, z, r = 0.1) => { const m = T.mesh(r > 0 ? T.rbox(w, h, d, r, 2) : T.box(w, h, d), mat, x, y, z); p.add(m); return m; };
  const W = () => T.WORLD;
  const ADD = THREE.AdditiveBlending;

  Object.assign(T.SKIES, {
    throne: { sat: 1.25, top: "#0b0f24", mid: "#1c2450", bot: "#2a2040", fog: "#2a1a1a", fogN: 120, fogF: 600, hemi: ["#ffcf95", "#3a2020", 0.8], sun: ["#ffd29a", 1.3], sunDir: [0.3, 0.8, 0.5], fill: 0.35, exp: 1.15, stars: 0, moon: 0, win: 1, lamps: 1, clouds: 0 },
    cave: { sat: 1.25, top: "#05060c", mid: "#0c1020", bot: "#141020", fog: "#140c10", fogN: 40, fogF: 260, hemi: ["#8fa0d0", "#201010", 0.45], sun: ["#ffb060", 0.8], sunDir: [0.3, 0.9, 0.4], fill: 0.25, exp: 1.35, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 0 },
    castle: { sat: 1.2, top: "#3a7be0", mid: "#b5d8ff", bot: "#e8f0ff", fog: "#d8e6f5", fogN: 160, fogF: 700, hemi: ["#e8f2ff", "#6a7a4a", 1.05], sun: ["#fff0d2", 2.8], sunDir: [0.55, 0.85, 0.4], fill: 0.45, exp: 1.0, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 1 },
    volcano: { sat: 1.3, top: "#1a0606", mid: "#6a1a0a", bot: "#ff6a20", fog: "#5a1a0a", fogN: 60, fogF: 360, hemi: ["#ff9a60", "#2a0a06", 0.8], sun: ["#ff8040", 1.8], sunDir: [-0.3, 0.6, 0.6], fill: 0.3, exp: 1.1, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 0 },
    ice: { sat: 1.15, top: "#06122e", mid: "#1d3d7a", bot: "#7fb0e0", fog: "#9fc0e8", fogN: 90, fogF: 480, hemi: ["#cfe6ff", "#8aa8d0", 1.0], sun: ["#cfe0ff", 1.8], sunDir: [-0.4, 0.7, 0.5], fill: 0.45, exp: 1.1, stars: 1, moon: 1, win: 0, lamps: 0, clouds: 0 },
    swamp: { sat: 1.1, top: "#10180e", mid: "#2a3a22", bot: "#4a5a3a", fog: "#3a4a30", fogN: 25, fogF: 160, hemi: ["#b0c890", "#1a2010", 0.75], sun: ["#d0e0a0", 1.1], sunDir: [0.3, 0.8, 0.5], fill: 0.3, exp: 1.15, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 0 },
    skyland: { sat: 1.2, top: "#2a6ad8", mid: "#9fd0ff", bot: "#ffffff", fog: "#e8f4ff", fogN: 200, fogF: 900, hemi: ["#f0f8ff", "#9ab0d0", 1.1], sun: ["#fff4dc", 2.6], sunDir: [0.5, 0.8, 0.3], fill: 0.5, exp: 1.0, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 1 },
    market: { sat: 1.25, top: "#2b3a7a", mid: "#ff9a6a", bot: "#ffb48a", fog: "#e8957a", fogN: 90, fogF: 460, hemi: ["#ffd8b0", "#5a4a30", 1.0], sun: ["#ffc890", 2.2], sunDir: [0.6, 0.45, 0.4], fill: 0.4, exp: 1.05, stars: 0, moon: 0, win: 1, lamps: 1, clouds: 0 },
    ruins: { sat: 1.2, top: "#2a1a4a", mid: "#7a5aa0", bot: "#d0a0c0", fog: "#8a6a9a", fogN: 80, fogF: 420, hemi: ["#e0d0ff", "#4a4030", 0.9], sun: ["#ffd0e0", 1.8], sunDir: [-0.5, 0.6, 0.4], fill: 0.35, exp: 1.1, stars: 1, moon: 1, win: 0, lamps: 0, clouds: 0 },
  });

  // ---------------------------------------------------------------- helpers
  const anims = []; T.animate = (o, fn) => { anims.push([o, fn]); return o; };
  T.onFrame((c, ph) => { if (ph !== "pre") return; for (const [o, fn] of anims) { let v = true; for (let x = o; x; x = x.parent) if (x.visible === false) { v = false; break; } if (v || !o.parent) fn(c.T, o); } });
  function glowTex(inner, outer) {
    const c = T.canvas(128, 128), g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, inner); r.addColorStop(0.35, outer); r.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return T.tex(c);
  }
  const glows = {};
  const glow = (p, col, x, y, z, s, k = 2) => {
    if (!glows[col]) { const c = new THREE.Color(col); glows[col] = glowTex("rgba(255,255,255,1)", `rgba(${(c.r * 255) | 0},${(c.g * 255) | 0},${(c.b * 255) | 0},0.55)`); }
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glows[col], transparent: true, depthWrite: false, blending: ADD, color: new THREE.Color(k, k, k) }));
    sp.position.set(x, y, z); sp.scale.set(s, s, 1); p.add(sp); return sp;
  };
  const lamp = (g, color, I, x, y, z, dist = 60) => { const l = new THREE.PointLight(color, I, dist, 1.6); l.position.set(x, y, z); g.add(l); return l; };
  function set(name, X, size) { const g = T.group(T.scene, X, 0, 0); T.reg(g); g.userData.size = size; g.userData.furniture = []; W().rooms[name] = g; return g; }
  const solid = (g, o) => { g.updateMatrixWorld(true); g.userData.furniture.push(new THREE.Box3().setFromObject(o)); return o; };
  function stoneTex(base, line, rep, seed = 7) {
    const size = 512, c = T.canvas(size, size), g = c.getContext("2d"), r = T.rng(seed), bh = size / 8;
    for (let y = 0; y < 8; y++) { const off = (y % 2) * size / 8; for (let x = -1; x < 5; x++) { const col = new THREE.Color(base).multiplyScalar(0.85 + r() * 0.3); g.fillStyle = "#" + col.getHexString(); g.fillRect(x * size / 4 + off, y * bh, size / 4, bh); } }
    g.strokeStyle = line; g.lineWidth = 4;
    for (let y = 0; y <= 8; y++) { g.beginPath(); g.moveTo(0, y * bh); g.lineTo(size, y * bh); g.stroke(); }
    for (let y = 0; y < 8; y++) { const off = (y % 2) * size / 8; for (let x = -1; x < 5; x++) { g.beginPath(); g.moveTo(x * size / 4 + off, y * bh); g.lineTo(x * size / 4 + off, (y + 1) * bh); g.stroke(); } }
    return T.tex(c, { repeat: rep });
  }
  const ground = (g, tex, size = 200) => { const f = T.mesh(T.plane(size, size), M("#ffffff", { map: tex, r: 1 }), 0, 0, 0, { cast: false }); f.rotation.x = -Math.PI / 2; g.add(f); return f; };
  const rock = (g, col, x, z, s, r) => { const m = T.mesh(new THREE.DodecahedronGeometry(s, 0), M(col, { r: 0.95, flat: true }), x, s * 0.55, z); m.rotation.set(r() * 3, r() * 3, r() * 3); g.add(m); return m; };
  const crystal = (g, col, x, y, z, h, tilt = 0) => { const m = T.mesh(new THREE.OctahedronGeometry(1, 0), M(col, { e: col, ei: 1.4, r: 0.2 }), x, y + h * 0.5, z, { cast: false }); m.scale.set(h * 0.28, h, h * 0.28); m.rotation.z = tilt; g.add(m); return m; };
  const tower = (g, x, z, r, h, wall, roof) => { const t = T.group(g, x, 0, z); t.add(T.mesh(T.cyl(r, r * 1.05, h, 16), wall, 0, h / 2, 0)); t.add(T.mesh(new THREE.ConeGeometry(r * 1.25, r * 2.2, 16), roof, 0, h + r * 1.1, 0));
    for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2; box(t, 0.8, 1.2, 0.8, wall, Math.cos(a) * r, h + 0.3, Math.sin(a) * r, 0); } return t; };
  const deadTree = (g, col, x, z, s, r) => { const t = T.group(g, x, 0, z); box(t, 1.0 * s, 10 * s, 1.0 * s, M(col), 0, 5 * s, 0, 0.1);
    for (let k = 0; k < 4; k++) { const b = box(t, 0.5 * s, 4 * s, 0.5 * s, M(col), 0, (6 + k * 1.2) * s, 0, 0.05); b.rotation.z = (k % 2 ? 1 : -1) * (0.7 + r() * 0.3); b.rotation.y = r() * 3; b.position.x = (k % 2 ? -1 : 1) * 1.2 * s; } return t; };
  const pine = (g, x, z, s, col, snow) => { const t = T.group(g, x, 0, z); box(t, 0.9 * s, 3 * s, 0.9 * s, M("#4a3222"), 0, 1.5 * s, 0, 0);
    for (let k = 0; k < 3; k++) { t.add(T.mesh(new THREE.ConeGeometry((3.4 - k * 0.9) * s, 3.6 * s, 7), M(col, { flat: true }), 0, (3.6 + k * 2.4) * s, 0)); if (snow) t.add(T.mesh(new THREE.ConeGeometry((2.2 - k * 0.6) * s, 1.4 * s, 7), M("#f4f8ff", { flat: true }), 0, (4.6 + k * 2.4) * s, 0)); } return t; };


  // low details near the camera side (z 0..24) so the ground in front of the cast isn't empty; never tall enough to hide anyone
  const GEO = { pebble: () => new THREE.DodecahedronGeometry(0.5, 0), blade: () => new THREE.ConeGeometry(0.12, 1, 4), flower: () => new THREE.SphereGeometry(0.22, 6, 4),
    coin: () => new THREE.CylinderGeometry(0.4, 0.4, 0.1, 10), mound: () => new THREE.SphereGeometry(1, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2), shard: () => new THREE.OctahedronGeometry(0.5, 0), pad: () => new THREE.CylinderGeometry(0.7, 0.7, 0.05, 10) };
  function scatter(g, items, seed, n = 140, x0 = -26, x1 = 26, z0 = -4, z1 = 26) {
    const r = T.rng(seed);
    for (const it of items) {
      const k = Math.round(n * it.w), im = new THREE.InstancedMesh(GEO[it.geo](), M(it.col, it.o || {}), k), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), sc = new THREE.Vector3(), p = new THREE.Vector3();
      for (let i = 0; i < k; i++) {
        let x = x0 + r() * (x1 - x0), z = z0 + r() * (z1 - z0);
        if (Math.abs(x) < 7 && z < 6) x += (x < 0 ? -7 : 7);   // keep the acting spot clear
        const s = it.s[0] + r() * (it.s[1] - it.s[0]), sy = it.sy || 1;
        e.set(it.tilt ? (r() - 0.5) * it.tilt : 0, r() * 6.28, it.tilt ? (r() - 0.5) * it.tilt : 0); q.setFromEuler(e);
        sc.set(s, s * sy, s); p.set(x, (it.y || 0) + s * sy * (it.lift ?? 0.5), z); m4.compose(p, q, sc); im.setMatrixAt(i, m4);
      }
      im.instanceMatrix.needsUpdate = true; im.castShadow = false; im.receiveShadow = true; g.add(im);
    }
  }

  // ---------------------------------------------------------------- sets
  T.onBoot(() => {
    const lib = T.texLib;
    // THRONE ROOM: red carpet, stone pillars, throne on steps, braziers, banners, stained-glass window
    {
      const w = 40, d = 40, h = 30, g = set("throne", 3000, [w, d, h]);
      const fl = T.mesh(T.plane(w, d + 30), M("#ffffff", { map: lib.tilesTex("#bfb3a0", "#7a6e5e", 128, 128, 512, [6, 8], 4, 0.06), r: 0.45 }), 0, 0, 15, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const wm = M("#ffffff", { map: stoneTex("#a89a86", "#6a5e4e", [6, 4], 3), r: 0.9 });
      box(g, w, h, 0.8, wm, 0, h / 2, -d / 2, 0); box(g, 0.8, h, d + 24, wm, -w / 2, h / 2, 12, 0); box(g, 0.8, h, d + 24, wm, w / 2, h / 2, 12, 0);
      const carpet = T.mesh(T.plane(6, d + 26), M("#a3141e", { r: 0.9 }), 0, 0.03, 12, { cast: false }); carpet.rotation.x = -Math.PI / 2; g.add(carpet);
      for (const sx of [-1, 1]) { const e = T.mesh(T.plane(0.5, d + 26), M("#d4a017", { r: 0.4, m: 0.5 }), sx * 3.1, 0.04, 12, { cast: false }); e.rotation.x = -Math.PI / 2; g.add(e); }
      for (let k = 0; k < 3; k++) solid(g, box(g, 14 - k * 3, 0.8, 5 - k * 0.9, M("#9a8c78", { r: 0.7 }), 0, 0.4 + k * 0.8, -d / 2 + 4.5 - k * 0.2, 0.05));
      const tg = T.group(g, 0, 2.4, -d / 2 + 4); const gold = M("#e2b33c", { r: 0.3, m: 0.8 }), vel = M("#7a1020", { r: 0.8 });
      box(tg, 5, 1.4, 3.6, gold, 0, 0.7, 0, 0.1); box(tg, 4.2, 0.4, 3, vel, 0, 1.5, 0.2, 0.1); box(tg, 5, 8, 0.8, gold, 0, 4.5, -1.5, 0.15); box(tg, 4, 6.4, 0.3, vel, 0, 4.4, -1.05, 0.1);
      for (const sx of [-1, 1]) { box(tg, 0.8, 3, 3.6, gold, sx * 2.6, 2, 0, 0.1); tg.add(T.mesh(T.sph(0.55, 12, 8), gold, sx * 2.1, 9, -1.5)); }
      solid(g, tg);
      const pm = M("#ffffff", { map: stoneTex("#c8bca8", "#8a7e6a", [1, 4], 5), r: 0.8 });
      for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const z = -d / 2 + 8 + k * 9; solid(g, box(g, 2.6, h, 2.6, pm, sx * 11, h / 2, z, 0.1));
        box(g, 3.4, 0.8, 3.4, M("#8a7e6a"), sx * 11, 0.4, z, 0.1); if (k < 3) { box(g, 3.4, 9, 0.2, M(k % 2 ? "#1b3f8e" : "#a3141e", { r: 0.85 }), sx * 11, 17, z + 1.45, 0);
          const br = T.group(g, sx * 8.6, 0, z + 4.5); box(br, 0.5, 3.4, 0.5, M("#2b2b2b", { m: 0.6 }), 0, 1.7, 0, 0); box(br, 1.6, 0.7, 1.6, M("#3b3b3b", { m: 0.6 }), 0, 3.6, 0, 0.1); glow(br, "#ff8a2a", 0, 4.8, 0, 3.2); } }
      const win = T.mesh(new THREE.CircleGeometry(5, 32), M("#ffffff", { e: "#ffffff", ei: 1.4, map: (() => { const c = T.canvas(256, 256), x = c.getContext("2d"); const cols = ["#ff4d6d", "#3fa7ff", "#ffd23f", "#4cd17a", "#a66bff"];
        for (let k = 0; k < 12; k++) { x.fillStyle = cols[k % 5]; x.beginPath(); x.moveTo(128, 128); x.arc(128, 128, 128, k / 12 * 6.28, (k + 1) / 12 * 6.28); x.fill(); } x.strokeStyle = "#222"; x.lineWidth = 8; for (let k = 0; k < 12; k++) { x.beginPath(); x.moveTo(128, 128); x.lineTo(128 + 128 * Math.cos(k / 12 * 6.28), 128 + 128 * Math.sin(k / 12 * 6.28)); x.stroke(); }
        x.beginPath(); x.arc(128, 128, 40, 0, 7); x.fillStyle = "#ffd23f"; x.fill(); x.stroke(); return T.tex(c); })() }), 0, 21, -d / 2 + 0.5, { cast: false }); g.add(win);
      lamp(g, "#ffb060", 200, 0, 18, -6, 70); lamp(g, "#ffb060", 90, 0, 10, 12, 50);
      g.updateMatrixWorld(true);
    }
    // DRAGON CAVE: rocky cavern, piles of gold, glowing crystals, lava crack
    {
      const g = set("cave", 3100, [60, 50, 36]);
      ground(g, lib.noiseTex("#3a3236", ["#2a2428", "#4a4044", "#30282c"], 700, 512, [10, 10], 23), 160);
      const r = T.rng(51), rm = ["#4a4248", "#3a3438", "#57505a"];
      for (let k = 0; k < 60; k++) { const a = r() * Math.PI * 2, R = 26 + r() * 10, x = Math.cos(a) * R, z = Math.sin(a) * R - 6; if (z > 0 && Math.abs(x) < 30) continue; solid(g, rock(g, rm[k % 3], x, z, 5 + r() * 6, r)); }
      for (let k = 0; k < 22; k++) { const m = T.mesh(new THREE.ConeGeometry(1 + r() * 1.5, 6 + r() * 8, 6), M("#3a3438", { flat: true }), (r() - 0.5) * 50, 34 - r() * 4, (r() - 0.5) * 40 - 6); m.rotation.x = Math.PI; g.add(m); }
      const roof = T.mesh(T.plane(160, 160), M("#2a2428", { side: THREE.DoubleSide }), 0, 36, 0, { cast: false }); roof.rotation.x = Math.PI / 2; g.add(roof);
      const gold = M("#f2c230", { r: 0.25, m: 0.85, e: "#a06a00", ei: 0.25 });
      for (const [x, z, s] of [[-12, -16, 5], [10, -18, 6], [0, -22, 7], [-18, -6, 3.5], [17, -8, 4]]) { const pile = T.mesh(new THREE.SphereGeometry(s, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), gold, x, 0, z); pile.scale.y = 0.5; g.add(pile); solid(g, pile);
        for (let k = 0; k < 10; k++) { const c = T.mesh(T.cyl(0.5, 0.5, 0.12, 14), gold, x + (r() - 0.5) * s * 1.4, s * 0.42 * r() + 0.1, z + (r() - 0.5) * s); c.rotation.set(r() * 3, 0, r() * 3); g.add(c); } }
      for (let k = 0; k < 14; k++) { const a = r() * Math.PI * 2, R = 15 + r() * 12; crystal(g, k % 2 ? "#7a5cff" : "#3fd0ff", Math.cos(a) * R, 0, Math.sin(a) * R - 6, 2 + r() * 4, (r() - 0.5) * 0.6); }
      const lava = T.mesh(T.plane(3, 40), M("#ff5a10", { e: "#ff4a00", ei: 2.2 }), 6, 0.05, -6, { cast: false }); lava.rotation.set(-Math.PI / 2, 0, 0.5); g.add(lava);
      lamp(g, "#ff7a30", 120, 6, 4, -6, 50); lamp(g, "#7a5cff", 45, -14, 6, -14, 35); lamp(g, "#ffd070", 140, 0, 14, -14, 60); lamp(g, "#8fa0ff", 70, 0, 10, 14, 60);
      scatter(g, [{ geo: "pebble", col: "#4a4248", o: { flat: true }, w: 0.6, s: [0.4, 1.1] }, { geo: "coin", col: "#f2c230", o: { m: 0.8, r: 0.3 }, w: 0.3, s: [0.7, 1], lift: 0, y: 0.05 }, { geo: "shard", col: "#7a5cff", o: { e: "#7a5cff", ei: 1.2 }, w: 0.1, s: [0.4, 0.8], sy: 2, tilt: 0.6 }], 201);
      g.updateMatrixWorld(true);
    }
    // CASTLE COURTYARD: grass and stone path, high walls with towers, gate, flags of the kingdom, well
    {
      const g = set("castle", 3200, [90, 80, 60]);
      ground(g, lib.noiseTex("#6a9a4a", ["#5a8a3a", "#7aaa5a"], 700, 512, [16, 16], 31), 220);
      const path = T.mesh(T.plane(8, 120), M("#ffffff", { map: lib.tilesTex("#b0a898", "#7a7268", 96, 96, 512, [2, 20], 6, 0.08), r: 0.9 }), 0, 0.03, 0, { cast: false }); path.rotation.x = -Math.PI / 2; g.add(path);
      const wm = M("#ffffff", { map: stoneTex("#b8ae9c", "#7e7464", [8, 2], 9), r: 0.9 }), roof = M("#2e4fa8", { r: 0.6 });
      box(g, 90, 16, 3, wm, 0, 8, -40, 0); for (let k = 0; k < 22; k++) box(g, 2, 2, 3, wm, -42 + k * 4, 17, -40, 0);
      for (const sx of [-1, 1]) { box(g, 3, 16, 70, wm, sx * 44, 8, -5, 0); }
      for (const [x, z] of [[-44, -40], [44, -40], [-44, 30], [44, 30]]) tower(g, x, z, 5, 24, wm, roof);
      const keep = T.group(g, 0, 0, -58); box(keep, 30, 34, 16, wm, 0, 17, 0, 0); tower(keep, -15, 4, 4.5, 40, wm, roof); tower(keep, 15, 4, 4.5, 40, wm, roof);
      box(keep, 8, 12, 1, M("#4a3020"), 0, 6, 8.1, 0);
      for (const [x, c] of [[-20, "#a3141e"], [-8, "#d4a017"], [8, "#a3141e"], [20, "#d4a017"]]) { box(g, 0.4, 22, 0.4, M("#3a2a1a"), x, 11, -38, 0); const f = T.mesh(T.plane(5, 3.2), M(c, { side: THREE.DoubleSide, r: 0.8 }), x + 2.6, 20, -38, { cast: false }); g.add(f); T.animate(f, (t, o) => { o.rotation.y = 0.25 * Math.sin(t * 2 + x); }); }
      const well = T.group(g, 14, 0, -10); well.add(T.mesh(T.cyl(2.4, 2.6, 2.4, 16), wm, 0, 1.2, 0)); box(well, 0.4, 5, 0.4, M("#5a3a20"), -2, 3.5, 0, 0); box(well, 0.4, 5, 0.4, M("#5a3a20"), 2, 3.5, 0, 0); well.add(T.mesh(new THREE.ConeGeometry(3.4, 2, 4), M("#8a3a20"), 0, 7, 0)); solid(g, well);
      scatter(g, [{ geo: "blade", col: "#4a8a3a", w: 0.7, s: [0.5, 1.1], tilt: 0.5 }, { geo: "flower", col: "#ffd23f", w: 0.15, s: [0.8, 1.2], y: 0.4 }, { geo: "flower", col: "#ff6fae", w: 0.15, s: [0.8, 1.2], y: 0.4 }], 202, 260);
      g.updateMatrixWorld(true);
    }
    // VOLCANO: black rock plain, lava rivers, the cone smoking far away, ember particles
    {
      const g = set("volcano", 3300, [90, 80, 60]);
      ground(g, lib.noiseTex("#2a2224", ["#1a1416", "#3a2e2e", "#221a1c"], 900, 512, [16, 16], 41), 260);
      for (const [x, z, w, rot] of [[-30, -40, 4, 0.3], [30, -36, 3, -0.6], [0, -50, 6, 1.4]]) { const l = T.mesh(T.plane(w, 90), M("#ff5a10", { e: "#ff4a00", ei: 2.4 }), x, 0.06, z, { cast: false }); l.rotation.set(-Math.PI / 2, 0, rot); g.add(l); }
      const cone = T.mesh(new THREE.ConeGeometry(60, 70, 10, 1, true), M("#2a2020", { flat: true }), 0, 30, -150); g.add(cone);
      const cap = T.mesh(T.cyl(9, 9, 2, 10), M("#ff6a10", { e: "#ff5a00", ei: 3 }), 0, 64, -150, { cast: false }); g.add(cap); glow(g, "#ff6a20", 0, 70, -150, 60, 1.6);
      const r = T.rng(71); for (let k = 0; k < 40; k++) { const a = r() * Math.PI * 2, R = 20 + r() * 40, x = Math.cos(a) * R, z = Math.sin(a) * R - 10; if (z > 12 && Math.abs(x) < 16) continue; solid(g, rock(g, k % 2 ? "#2e2628" : "#3a3032", x, z, 2 + r() * 5, r)); }
      const N = 120, pos = new Float32Array(N * 3), seeds = []; for (let k = 0; k < N; k++) seeds.push([(r() - 0.5) * 70, r() * 20, (r() - 0.5) * 60 - 10, r() * 10]);
      const pg = new THREE.BufferGeometry(); pg.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      const pts = new THREE.Points(pg, new THREE.PointsMaterial({ color: new THREE.Color(3, 1.2, 0.3), size: 0.3, transparent: true, depthWrite: false, blending: ADD })); pts.frustumCulled = false; g.add(pts);
      T.animate(pts, (t) => { seeds.forEach(([x, y, z, k], i) => { pos[i * 3] = x + 2 * T.wob(t, 0.2, k); pos[i * 3 + 1] = (y + t * 1.6) % 22; pos[i * 3 + 2] = z + 2 * T.wob(t, 0.2, k + 4); }); pg.attributes.position.needsUpdate = true; });
      lamp(g, "#ff6a20", 160, -10, 6, -12, 80); lamp(g, "#ff8a40", 120, 14, 8, 4, 60);
      scatter(g, [{ geo: "pebble", col: "#2a2224", o: { flat: true }, w: 0.8, s: [0.4, 1.4] }, { geo: "shard", col: "#ff5a10", o: { e: "#ff4a00", ei: 2 }, w: 0.2, s: [0.2, 0.5] }], 203);
      g.updateMatrixWorld(true);
    }
    // ICE KINGDOM: snow, ice spikes, frozen lake, snowy pines, ice palace far away, aurora, falling snow
    {
      const g = set("ice", 3400, [90, 80, 60]);
      ground(g, lib.noiseTex("#eef4ff", ["#dce8f8", "#ffffff", "#cfdcef"], 600, 512, [16, 16], 81), 260);
      const lake = T.mesh(new THREE.CircleGeometry(14, 40), M("#9fd0f0", { r: 0.08, m: 0.2 }), -6, 0.05, -16, { cast: false }); lake.rotation.x = -Math.PI / 2; g.add(lake);
      const r = T.rng(91);
      for (let k = 0; k < 30; k++) { const a = r() * Math.PI * 2, R = 24 + r() * 30, x = Math.cos(a) * R, z = Math.sin(a) * R - 10; if (z > 12 && Math.abs(x) < 16) continue; solid(g, pine(g, x, z, 1 + r() * 0.8, "#1f4a3a", true)); }
      for (let k = 0; k < 16; k++) { const a = r() * Math.PI * 2, R = 16 + r() * 10; crystal(g, "#bfe8ff", Math.cos(a) * R, 0, Math.sin(a) * R - 10, 3 + r() * 6, (r() - 0.5) * 0.4); }
      const pal = T.group(g, 0, 0, -120); const im = M("#cfeaff", { e: "#6fb0ff", ei: 0.5, r: 0.15, m: 0.1 });
      box(pal, 40, 26, 12, im, 0, 13, 0, 0); for (const [x, hh] of [[-22, 50], [22, 50], [-10, 62], [10, 62], [0, 78]]) { pal.add(T.mesh(T.cyl(4, 4.4, hh, 8), im, x, hh / 2, 4)); pal.add(T.mesh(new THREE.ConeGeometry(5, 12, 8), im, x, hh + 6, 4)); }
      const ac = T.canvas(512, 128), ax = ac.getContext("2d"), gr = ax.createLinearGradient(0, 0, 0, 128); gr.addColorStop(0, "rgba(80,255,180,0)"); gr.addColorStop(0.6, "rgba(80,255,180,0.8)"); gr.addColorStop(1, "rgba(140,90,255,0)"); ax.fillStyle = gr; ax.fillRect(0, 0, 512, 128);
      const aur = T.mesh(T.plane(320, 70), new THREE.MeshBasicMaterial({ map: T.tex(ac), transparent: true, depthWrite: false, blending: ADD, color: new THREE.Color(1.3, 1.3, 1.3), side: THREE.DoubleSide, fog: false }), 0, 110, -220, { cast: false, recv: false }); g.add(aur);
      T.animate(aur, (t, o) => { o.position.x = 20 * Math.sin(t * 0.1); o.material.opacity = 0.7 + 0.3 * Math.sin(t * 0.5); });
      const N = 260, pos = new Float32Array(N * 3), seeds = []; for (let k = 0; k < N; k++) seeds.push([(r() - 0.5) * 70, r() * 30, (r() - 0.5) * 60, r() * 10]);
      const pg = new THREE.BufferGeometry(); pg.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      const pts = new THREE.Points(pg, new THREE.PointsMaterial({ color: "#ffffff", size: 0.28, transparent: true, depthWrite: false })); pts.frustumCulled = false; g.add(pts);
      T.animate(pts, (t) => { seeds.forEach(([x, y, z, k], i) => { pos[i * 3] = x + 1.5 * T.wob(t, 0.3, k); pos[i * 3 + 1] = 30 - ((30 - y + t * 2.2) % 30); pos[i * 3 + 2] = z; }); pg.attributes.position.needsUpdate = true; });
      scatter(g, [{ geo: "mound", col: "#f4f8ff", w: 0.6, s: [0.8, 1.8], sy: 0.4, lift: 0 }, { geo: "shard", col: "#bfe8ff", o: { e: "#9fd8ff", ei: 0.6 }, w: 0.4, s: [0.3, 0.7], sy: 2, tilt: 0.5 }], 204);
      g.updateMatrixWorld(true);
    }
    // SWAMP: murky water, dead trees, fog patches, a witch's hut on stilts, green wisps
    {
      const g = set("swamp", 3500, [80, 70, 50]);
      ground(g, lib.noiseTex("#3a4a2a", ["#2a3a1e", "#4a5a34", "#30402a"], 800, 512, [14, 14], 101), 220);
      for (const [x, z, s] of [[-8, -12, 10], [14, -20, 12], [-20, 4, 7]]) { const p = T.mesh(new THREE.CircleGeometry(s, 32), M("#2a3a2a", { r: 0.15, m: 0.1 }), x, 0.05, z, { cast: false }); p.rotation.x = -Math.PI / 2; g.add(p); }
      const r = T.rng(111); for (let k = 0; k < 24; k++) { const a = r() * Math.PI * 2, R = 18 + r() * 30, x = Math.cos(a) * R, z = Math.sin(a) * R - 8; if (z > 12 && Math.abs(x) < 14) continue; solid(g, deadTree(g, "#3a3024", x, z, 1 + r() * 0.8, r)); }
      const hut = T.group(g, 10, 0, -22); for (const [x, z] of [[-3, -3], [3, -3], [-3, 3], [3, 3]]) box(hut, 0.5, 5, 0.5, M("#4a3a28"), x, 2.5, z, 0);
      box(hut, 8, 6, 8, M("#5a4a30", { map: lib.planksTex("#5a4a30", 256) }), 0, 8, 0, 0.1); hut.add(T.mesh(new THREE.ConeGeometry(7, 6, 4), M("#3a4a2a"), 0, 14, 0)); box(hut, 1.6, 1.4, 0.2, M("#ffcc66", { e: "#ffb040", ei: 1.8 }), 1.8, 8.4, 4.05, 0); solid(g, hut);
      for (let k = 0; k < 12; k++) { const w = glow(g, "#7aff9a", (r() - 0.5) * 50, 2 + r() * 5, (r() - 0.5) * 40 - 8, 1.6, 1.8); const s = r() * 10; T.animate(w, (t, o) => { o.position.y = 3 + 1.2 * Math.sin(t * 0.8 + s); }); }
      lamp(g, "#9aff9a", 60, 0, 6, -10, 50);
      scatter(g, [{ geo: "blade", col: "#5a6a3a", w: 0.7, s: [0.8, 1.6], sy: 2, tilt: 0.4 }, { geo: "pad", col: "#3a7a3a", w: 0.3, s: [0.8, 1.4], lift: 0, y: 0.06 }], 205, 220);
      g.updateMatrixWorld(true);
    }
    // SKY ISLANDS: floating rock islands with grass over a sea of clouds, waterfalls
    {
      const g = set("skyland", 3600, [80, 70, 60]);
      const top = T.mesh(new THREE.CylinderGeometry(80, 80, 2, 16), M("#6aaa4a", { flat: true }), 0, -1, -4); g.add(top);
      const under = T.mesh(new THREE.ConeGeometry(80, 50, 16), M("#8a7a6a", { flat: true }), 0, -27, -4); under.rotation.x = Math.PI; g.add(under);
      const r = T.rng(121);
      for (const [x, y, z, s] of [[-50, 8, -60, 9], [45, 14, -70, 12], [-25, 24, -110, 14], [30, -6, -40, 6], [70, 30, -140, 18]]) { const t2 = T.mesh(new THREE.CylinderGeometry(s, s, 1.4, 10), M("#6aaa4a", { flat: true }), x, y, z); g.add(t2);
        const u = T.mesh(new THREE.ConeGeometry(s, s * 1.4, 10), M("#8a7a6a", { flat: true }), x, y - s * 0.75, z); u.rotation.x = Math.PI; g.add(u); T.animate(t2, (t, o) => { o.position.y = y + 0.8 * Math.sin(t * 0.4 + x); u.position.y = o.position.y - s * 0.75; }); }
      for (let k = 0; k < 40; k++) { const c = T.mesh(T.rbox(14 + r() * 16, 4 + r() * 4, 10 + r() * 10, 2, 2), M("#ffffff", { e: "#ffffff", ei: 0.3, r: 1 }), (r() - 0.5) * 220, -26 - r() * 10, (r() - 0.5) * 200 - 40, { cast: false }); g.add(c); }
      for (let k = 0; k < 9; k++) { const x = (r() - 0.5) * 60, z = -22 - r() * 18; solid(g, pine(g, x, z, 0.9 + r() * 0.5, "#2a6a3a", false)); }
      const fall = T.mesh(T.plane(3, 30), M("#bfe8ff", { e: "#bfe8ff", ei: 0.6, t: true, op: 0.8 }), -45, -14, -10, { cast: false }); fall.rotation.y = Math.PI / 2; g.add(fall);
      scatter(g, [{ geo: "blade", col: "#5a9a3a", w: 0.6, s: [0.5, 1], tilt: 0.5 }, { geo: "flower", col: "#ffffff", w: 0.2, s: [0.8, 1.2], y: 0.4 }, { geo: "flower", col: "#9b5cff", w: 0.2, s: [0.8, 1.2], y: 0.4 }], 206, 420, -34, 34, -6, 46);
      g.updateMatrixWorld(true);
    }
    // MARKET VILLAGE: cobbles, timber houses, stalls with awnings, lanterns at dusk, a fountain
    {
      const g = set("market", 3700, [80, 70, 50]);
      ground(g, lib.tilesTex("#9a8a76", "#5a4e42", 64, 64, 512, [12, 12], 3, 0.1), 220);
      const r = T.rng(131), cols = ["#e6d2a8", "#d8c098", "#f0dcc0"], roofs = ["#8a3a20", "#6a2a1a", "#3a4a6a"];
      for (let k = 0; k < 10; k++) { const side = k % 2 ? 1 : -1, z = -30 + Math.floor(k / 2) * 12, x = side * (16 + r() * 2), h = 10 + r() * 6;
        const hg = T.group(g, x, 0, z); box(hg, 10, h, 10, M(cols[k % 3], { r: 0.9 }), 0, h / 2, 0, 0.1);
        for (const yy of [h * 0.3, h * 0.7]) box(hg, 10.2, 0.4, 10.2, M("#4a3020"), 0, yy, 0, 0);
        const rf = T.mesh(new THREE.ConeGeometry(8.2, 6, 4), M(roofs[k % 3], { flat: true }), 0, h + 3, 0); rf.rotation.y = Math.PI / 4; hg.add(rf);
        box(hg, 1.8, 1.6, 0.2, M("#ffd890", { e: "#ffb050", ei: 1.6 }), -side * 2, h * 0.5, side * -5.1 * 0 + 5.05, 0); solid(g, hg); }
      const aw = ["#c0392b", "#2e86de", "#27ae60", "#f39c12"];
      for (let k = 0; k < 4; k++) { const sx = k % 2 ? 1 : -1, z = -14 + Math.floor(k / 2) * 12, st = T.group(g, sx * 8, 0, z);
        box(st, 6, 3, 3, M("#6b4326"), 0, 1.5, 0, 0.05); for (const xx of [-2.8, 2.8]) box(st, 0.3, 6, 0.3, M("#4a2c18"), xx, 3, 1.4, 0);
        const a = T.mesh(T.box(6.4, 0.2, 4), M(aw[k], { r: 0.8 }), 0, 6.2, 0.6); a.rotation.x = 0.25; st.add(a);
        for (let q = 0; q < 6; q++) st.add(T.mesh(T.sph(0.45, 10, 8), M(["#e63946", "#ffd23f", "#4cd17a", "#ff8a3d"][q % 4]), -2 + q * 0.8, 3.4, 0)); solid(g, st); }
      const fo = T.group(g, 0, 0, -26); fo.add(T.mesh(T.cyl(5, 5.4, 1.6, 24), M("#a89a86"), 0, 0.8, 0)); fo.add(T.mesh(T.cyl(4.4, 4.4, 0.2, 24), M("#6fc8ff", { r: 0.1, e: "#3fa0ff", ei: 0.3 }), 0, 1.5, 0)); fo.add(T.mesh(T.cyl(0.8, 1, 5, 12), M("#a89a86"), 0, 3, 0)); solid(g, fo);
      for (let k = 0; k < 10; k++) { const x = (k % 2 ? 1 : -1) * 11, z = -32 + k * 5; box(g, 0.25, 6, 0.25, M("#2b2b2b"), x, 3, z, 0); g.add(T.mesh(T.rbox(0.8, 1, 0.8, 0.1, 2), M("#ffd890", { e: "#ffb050", ei: 2 }), x, 6.4, z, { cast: false })); glow(g, "#ffb050", x, 6.4, z, 2.4); }
      lamp(g, "#ffb060", 90, 0, 8, -14, 50);
      scatter(g, [{ geo: "pebble", col: "#8a7a66", o: { flat: true }, w: 1, s: [0.2, 0.4] }], 208, 60, -10, 10, 0, 20);
      g.updateMatrixWorld(true);
    }
    // TEMPLE RUINS: broken pillars, a glowing rune circle, a portal arch, vines, twilight
    {
      const g = set("ruins", 3800, [80, 70, 50]);
      ground(g, lib.noiseTex("#6a7a5a", ["#5a6a4a", "#7a8a6a", "#4a5a3a"], 700, 512, [14, 14], 141), 220);
      const plat = T.mesh(T.cyl(18, 19, 1.2, 24), M("#ffffff", { map: lib.tilesTex("#b8b0a0", "#7a7264", 96, 96, 512, [6, 6], 4, 0.1), r: 0.9 }), 0, -0.55, -6); g.add(plat);
      const rc = T.canvas(512, 512), rx = rc.getContext("2d"); rx.strokeStyle = "#ffffff"; rx.lineWidth = 10; rx.beginPath(); rx.arc(256, 256, 230, 0, 7); rx.stroke(); rx.beginPath(); rx.arc(256, 256, 180, 0, 7); rx.stroke();
      for (let k = 0; k < 6; k++) { const a = k / 6 * 6.28; rx.beginPath(); rx.moveTo(256 + 230 * Math.cos(a), 256 + 230 * Math.sin(a)); rx.lineTo(256 + 230 * Math.cos(a + 2.09), 256 + 230 * Math.sin(a + 2.09)); rx.stroke(); }
      const rune = T.mesh(T.plane(20, 20), new THREE.MeshBasicMaterial({ map: T.tex(rc), transparent: true, depthWrite: false, blending: ADD, color: new THREE.Color(0.8, 1.6, 2.4) }), 0, 0.1, -6, { cast: false, recv: false }); rune.rotation.x = -Math.PI / 2; g.add(rune);
      T.animate(rune, (t, o) => { o.rotation.z = t * 0.15; o.material.opacity = 0.75 + 0.25 * Math.sin(t * 2); });
      const pm = M("#c8c0b0", { r: 0.9 }), r = T.rng(151);
      for (let k = 0; k < 10; k++) { const a = k / 10 * Math.PI * 2, x = Math.cos(a) * 15, z = Math.sin(a) * 15 - 6; if (z > 6) continue; const hh = k % 3 === 0 ? 4 + r() * 4 : 14; solid(g, box(g, 2.2, hh, 2.2, pm, x, 0.05 + hh / 2, z, 0.1)); if (hh > 10) box(g, 3, 1, 3, pm, x, 0.05 + hh + 0.5, z, 0.1); }
      const arch = T.group(g, 0, 0.05, -20); box(arch, 2.4, 16, 2.4, pm, -7, 8, 0, 0.1); box(arch, 2.4, 16, 2.4, pm, 7, 8, 0, 0.1); box(arch, 17, 2.4, 2.6, pm, 0, 17, 0, 0.1); solid(g, arch);
      const pc = T.canvas(256, 256), px = pc.getContext("2d"), pgr = px.createRadialGradient(128, 128, 10, 128, 128, 128); pgr.addColorStop(0, "rgba(255,255,255,1)"); pgr.addColorStop(0.4, "rgba(160,90,255,0.9)"); pgr.addColorStop(1, "rgba(40,0,90,0.2)"); px.fillStyle = pgr; px.fillRect(0, 0, 256, 256);
      const portal = T.mesh(T.plane(11.6, 14.6), new THREE.MeshBasicMaterial({ map: T.tex(pc), transparent: true, depthWrite: false, blending: ADD, color: new THREE.Color(1.6, 1.6, 1.6) }), 0, 8.5, 0, { cast: false, recv: false }); arch.add(portal);
      T.animate(portal, (t, o) => { o.material.opacity = 0.8 + 0.2 * Math.sin(t * 3); });
      for (let k = 0; k < 20; k++) { const v = T.mesh(T.box(0.25, 3 + r() * 4, 0.25), M("#3a7a3a"), (r() - 0.5) * 30, 1.5, (r() - 0.5) * 20 - 8); v.rotation.z = (r() - 0.5) * 0.8; g.add(v); }
      lamp(g, "#9a6aff", 120, 0, 8, -18, 50); lamp(g, "#6ad0ff", 60, 0, 3, -6, 30);
      scatter(g, [{ geo: "pebble", col: "#b8b0a0", o: { flat: true }, w: 0.6, s: [0.4, 1.2] }, { geo: "blade", col: "#5a7a3a", w: 0.4, s: [0.5, 1.1], tilt: 0.5 }], 207);
      g.updateMatrixWorld(true);
    }
  });

  // ---------------------------------------------------------------- creatures (props): built at the origin, facing +z, animated from time
  const C = (T.CREATURES = {});
  const eyes = (p, col, x, y, z, s = 0.25, k = 2) => { for (const sx of [-1, 1]) { p.add(T.mesh(T.box(s, s, 0.1), M(col, { e: col, ei: k }), x + sx * s * 1.4, y, z, { cast: false })); } };
  C.dragon = (g, o) => {
    const col = o.color || "#2e8b57", belly = o.color2 || "#e8c46a", m = M(col, { r: 0.5 }), b2 = M(belly, { r: 0.7 }), horn = M("#f4ecd8", { r: 0.5 }), dark = M(new THREE.Color(col).multiplyScalar(0.6), { r: 0.6 });
    const H0 = 4.2, body = T.group(g, 0, H0, 0);
    box(body, 5.4, 4.4, 8.4, m, 0, 0, 0, 0.9); box(body, 4.4, 1.3, 7.2, b2, 0, -1.9, 0.3, 0.5);   // body + belly
    box(body, 4.2, 3.6, 3.2, m, 0, 0.5, 3.6, 0.8);                                                  // chest
    // neck: three segments curving up and forward
    const neck = T.group(body, 0, 1.4, 4.4); let seg = neck;
    for (let k = 0; k < 3; k++) { const n2 = T.group(seg, 0, k ? 1.7 : 0, k ? 0.9 : 0); box(n2, 2.4 - k * 0.15, 2.3, 2.6, m, 0, 0.9, 0.5, 0.6); box(n2, 1.6, 0.6, 2, b2, 0, 0.1, 1.2, 0.2); n2.rotation.x = -0.32; seg = n2; }
    const head = T.group(seg, 0, 1.9, 1.4); head.rotation.x = 0.85;
    box(head, 3.2, 2.6, 3.4, m, 0, 0, 0, 0.6);                       // skull
    box(head, 2.5, 1.5, 3.2, m, 0, -0.45, 2.6, 0.5);                 // snout
    const jaw = T.group(head, 0, -1.2, 0.8); box(jaw, 2.3, 0.6, 3.6, b2, 0, 0, 1.5, 0.25);
    for (const sx of [-1, 1]) {
      const h = T.mesh(new THREE.ConeGeometry(0.42, 2.8, 6), horn, sx * 1.0, 1.5, -1.3); h.rotation.x = -1.0; h.rotation.z = -sx * 0.25; head.add(h);
      head.add(T.mesh(T.box(0.3, 0.22, 0.1), M("#1a1a1a"), sx * 0.55, -0.15, 4.22));   // nostrils
      for (let k = 0; k < 3; k++) { const tt = T.mesh(new THREE.ConeGeometry(0.13, 0.45, 4), horn, sx * (0.4 + k * 0.3), -1.25, 3.9 - k * 0.55); tt.rotation.x = Math.PI; head.add(tt); }
      const brow = box(head, 1.3, 0.4, 1.0, dark, sx * 0.85, 1.25, 1.2, 0.1); brow.rotation.z = sx * 0.3;
    }
    eyes(head, o.eyes || "#ffd23f", 0, 0.55, 1.72, 0.42);
    // wings: bone arm + big membrane, folded up when standing, flapping when flying
    const wings = [];
    for (const sx of [-1, 1]) {
      const w = T.group(body, sx * 2.5, 2.0, 0.8);
      const sh = new THREE.Shape([new THREE.Vector2(0, 0.6), new THREE.Vector2(sx * 4, 2.6), new THREE.Vector2(sx * 10, 3.4), new THREE.Vector2(sx * 9, -1), new THREE.Vector2(sx * 6.5, -3.4), new THREE.Vector2(sx * 4, -4.2), new THREE.Vector2(sx * 1.5, -3.6)]);
      const mem = T.mesh(new THREE.ShapeGeometry(sh), M(o.wing || "#7a2a2a", { side: THREE.DoubleSide, r: 0.8 }), 0, 0, 0); mem.rotation.x = -Math.PI / 2; w.add(mem);
      const arm = box(w, 10, 0.5, 0.5, m, sx * 5, 0.05, -2.9, 0.2); arm.rotation.y = sx * 0.3;
      for (const [x2, z2] of [[9, 1], [6.5, 3.4], [4, 4.2]]) { const f = box(w, 0.25, 0.25, 3.6, m, sx * x2 * 0.8, 0.05, z2 * 0.45 - 1.2, 0.08); f.rotation.y = sx * 0.4; }
      wings.push([w, sx]);
    }
    // tail with tip, legs, back spikes
    const tail = T.group(body, 0, -0.2, -4.3);
    for (let k = 0; k < 6; k++) box(tail, 2.2 - k * 0.3, 2 - k * 0.28, 2.6, m, 0, -k * 0.35, -1.2 - k * 2.1, 0.35);
    const tip = T.mesh(new THREE.ConeGeometry(0.9, 2, 4), dark, 0, -2.2, -14.4); tip.rotation.x = -Math.PI / 2; tail.add(tip);
    for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { box(body, 1.9, 3.2, 2.2, m, sx * 2.3, -2.6, sz * 2.7, 0.4); box(body, 2.1, 0.8, 2.8, dark, sx * 2.3, -3.8, sz * 2.7 + 0.3, 0.2); }
    for (let k = 0; k < 7; k++) { const sp = T.mesh(new THREE.ConeGeometry(0.5, 1.4, 4), horn, 0, 2.7, 3.4 - k * 1.4); body.add(sp); }
    T.animate(g, (t) => {
      const fly = !!o.fly, f = Math.sin(t * (fly ? 5 : 1.4));
      for (const [w, sx] of wings) { w.rotation.z = sx * (fly ? 0.75 * f + 0.15 : 0.75 + 0.08 * f); w.rotation.y = fly ? 0 : -sx * 0.35; }
      body.position.y = H0 + (fly ? 2.5 + 1.2 * Math.sin(t * 5 - 0.6) : 0.12 * Math.sin(t * 1.4));
      neck.rotation.y = 0.12 * Math.sin(t * 0.6); jaw.rotation.x = (o.roar ? 0.5 : 0.18) * Math.max(0, Math.sin(t * 1.1)); tail.rotation.y = 0.28 * Math.sin(t * 1.2);
    });
  };
  C.wolf = (g, o) => {
    const col = o.color || "#5a5a6a", m = M(col, { r: 0.8 }), body = T.group(g, 0, 2.6, 0);
    box(body, 2.2, 2, 4.6, m, 0, 0, 0, 0.3); const head = T.group(body, 0, 1, 2.6); box(head, 1.8, 1.7, 1.8, m, 0, 0, 0, 0.3); box(head, 1, 0.8, 1.3, m, 0, -0.35, 1.2, 0.2); box(head, 0.4, 0.3, 0.2, M("#111"), 0, -0.1, 1.9, 0.05);
    for (const sx of [-1, 1]) { const e = T.mesh(new THREE.ConeGeometry(0.35, 0.9, 4), m, sx * 0.55, 1.2, -0.2); head.add(e); }
    eyes(head, o.eyes || "#ffd23f", 0, 0.25, 0.92, 0.22, 2.4);
    const legs = []; for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const l = T.group(body, sx * 0.7, -0.6, sz * 1.6); box(l, 0.6, 2.2, 0.6, m, 0, -1, 0, 0.15); legs.push([l, sx * sz]); }
    const tail = T.group(body, 0, 0.4, -2.3); box(tail, 0.6, 0.6, 2.2, m, 0, 0.3, -1, 0.2); tail.rotation.x = 0.6;
    T.animate(g, (t) => { const run = o.run ? 1 : 0; for (const [l, k] of legs) l.rotation.x = (run ? 0.7 : 0.05) * Math.sin(t * (run ? 12 : 2) * (k > 0 ? 1 : -1)); body.position.y = 2.6 + (run ? 0.25 * Math.abs(Math.sin(t * 12)) : 0.05 * Math.sin(t * 2)); tail.rotation.y = 0.4 * Math.sin(t * 4); head.rotation.x = o.howl ? -0.8 : 0; });
  };
  C.phoenix = (g, o) => {
    const col = o.color || "#ff6a10", m = M(col, { e: col, ei: 1.2, r: 0.5 }), body = T.group(g, 0, 6, 0);
    box(body, 1.6, 1.6, 3, m, 0, 0, 0, 0.5); const head = box(body, 1.2, 1.2, 1.2, m, 0, 0.8, 1.6, 0.4); { const bk = T.mesh(new THREE.ConeGeometry(0.3, 0.9, 4), M("#ffd23f"), 0, -0.1, 0.9); bk.rotation.x = Math.PI / 2; head.add(bk); }
    eyes(head, "#ffffff", 0, 0.2, 0.62, 0.16, 3);
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(body, sx * 0.8, 0.3, 0); for (let k = 0; k < 4; k++) box(w, 1.6, 0.25, 1.4 - k * 0.2, M(k % 2 ? "#ffd23f" : col, { e: k % 2 ? "#ffb000" : col, ei: 1.5 }), sx * (0.9 + k * 1.4), 0, -k * 0.3, 0.1); wings.push([w, sx]); }
    const tail = T.group(body, 0, 0, -1.6); for (let k = 0; k < 3; k++) { const f = box(tail, 0.4, 0.2, 3.5, M("#ffd23f", { e: "#ff9000", ei: 1.8 }), (k - 1) * 0.5, 0, -1.6, 0.05); f.rotation.y = (k - 1) * 0.3; }
    glow(body, col, 0, 0, 0, 9, 1.6);
    T.animate(g, (t) => { for (const [w, sx] of wings) w.rotation.z = sx * 0.7 * Math.sin(t * 5); body.position.y = 6 + 0.8 * Math.sin(t * 5 - 0.5); tail.rotation.x = 0.2 * Math.sin(t * 3); });
  };
  C.unicorn = (g, o) => {
    const col = o.color || "#ffffff", m = M(col, { r: 0.6 }), mane = M(o.mane || "#ff8fd8", { r: 0.7 }), body = T.group(g, 0, 3.6, 0);
    box(body, 2.4, 2.4, 5, m, 0, 0, 0, 0.5); const neck = T.group(body, 0, 1, 2.2); box(neck, 1.4, 3, 1.6, m, 0, 1.3, 0.3, 0.3); neck.rotation.x = 0.35;
    const head = T.group(neck, 0, 2.8, 0.6); box(head, 1.4, 1.4, 2.6, m, 0, 0, 0.6, 0.3); const horn = T.mesh(new THREE.ConeGeometry(0.25, 2.2, 8), M("#ffe680", { e: "#ffd23f", ei: 1.6 }), 0, 1.4, 0.6); horn.rotation.x = 0.4; head.add(horn); glow(head, "#ffe680", 0, 2.2, 1, 2.2);
    eyes(head, "#5a3aa0", 0, 0.3, 1.92, 0.2, 0.4);
    box(neck, 0.4, 3.2, 1.6, mane, 0, 1.4, -0.6, 0.15); const tail = box(body, 0.5, 2.8, 0.6, mane, 0, -0.4, -2.8, 0.2); tail.rotation.x = -0.4;
    const legs = []; for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const l = T.group(body, sx * 0.8, -1, sz * 1.8); box(l, 0.6, 2.8, 0.6, m, 0, -1.3, 0, 0.15); box(l, 0.7, 0.4, 0.7, M("#d4a017", { m: 0.6 }), 0, -2.6, 0, 0.1); legs.push([l, sx * sz]); }
    T.animate(g, (t) => { for (const [l, k] of legs) l.rotation.x = (o.run ? 0.6 : 0.04) * Math.sin(t * (o.run ? 10 : 1.5) * (k > 0 ? 1 : -1)); neck.rotation.x = 0.35 + 0.06 * Math.sin(t * 1.2); });
  };
  C.golem = (g, o) => {
    const col = o.color || "#7a7468", rune = o.rune || "#3fd0ff", m = M(col, { r: 0.95, flat: true }), rm = M(rune, { e: rune, ei: 2 });
    const body = T.group(g, 0, 0, 0); box(body, 6, 6, 4, m, 0, 9, 0, 0.4); box(body, 4, 1, 0.2, rm, 0, 9.5, 2.05, 0);
    const head = box(body, 3, 2.6, 2.8, m, 0, 13.4, 0.3, 0.3); eyes(head, rune, 0, 0.2, 1.42, 0.45, 2.4);
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 4, 11.2, 0); box(a, 2.2, 7, 2.2, m, 0, -3.2, 0, 0.3); box(a, 2.8, 2.4, 2.8, m, 0, -7.2, 0, 0.3); arms.push([a, sx]); }
    for (const sx of [-1, 1]) box(body, 2.4, 6, 2.6, m, sx * 1.6, 3, 0, 0.3);
    T.animate(g, (t) => { for (const [a, sx] of arms) a.rotation.x = (o.smash ? -1.2 * Math.max(0, Math.sin(t * 2)) : 0.06 * Math.sin(t * 1.2 + sx)); body.position.y = 0.1 * Math.sin(t * 1.2); });
  };
  C.slime = (g, o) => {
    const col = o.color || "#4cd17a", mm = new THREE.MeshStandardMaterial({ color: col, roughness: 0.15, transparent: true, opacity: 0.82, emissive: new THREE.Color(col), emissiveIntensity: 0.25 });
    const b = T.mesh(T.rbox(3, 2.6, 3, 0.9, 3), mm, 0, 1.3, 0); g.add(b); const face = T.group(b, 0, 0.2, 1.52);
    for (const sx of [-1, 1]) face.add(T.mesh(T.box(0.35, 0.55, 0.05), M("#111"), sx * 0.55, 0.2, 0));
    T.animate(g, (t) => { const k = Math.abs(Math.sin(t * 3)); b.scale.set(1 + 0.12 * (1 - k), 0.85 + 0.25 * k, 1 + 0.12 * (1 - k)); b.position.y = 1.3 * b.scale.y + (o.hop ? 2 * k : 0); });
  };
  C.owl = (g, o) => {   // round body, big flat face disc with two huge eyes, ear tufts, folded wings, feet on the ground
    const col = o.color || "#8a6a4a", m = M(col, { r: 0.8 }), dark = M(o.color2 || "#5a4030", { r: 0.85 }), light = M("#e8d8b8", { r: 0.9 });
    const body = T.group(g, 0, 0, 0);
    const torso = T.mesh(T.sph(1, 14, 10), m, 0, 1.25, 0); torso.scale.set(1.0, 1.25, 0.9); body.add(torso);
    const chest = T.mesh(T.sph(1, 12, 8), light, 0, 1.1, 0.42); chest.scale.set(0.7, 0.9, 0.55); body.add(chest);
    for (let k = 0; k < 3; k++) for (const sx of [-1, 0, 1]) { const v = T.mesh(new THREE.ConeGeometry(0.07, 0.16, 3), dark, sx * 0.22 + (k % 2) * 0.11, 1.45 - k * 0.3, 0.92); v.rotation.x = Math.PI; body.add(v); }
    for (const sx of [-1, 1]) { const w = T.mesh(T.sph(1, 10, 8), dark, sx * 0.88, 1.2, -0.05); w.scale.set(0.28, 0.95, 0.7); w.rotation.z = sx * 0.12; body.add(w);
      for (const k of [-1, 0, 1]) body.add(T.mesh(T.box(0.1, 0.22, 0.3), M("#d8a020"), sx * 0.3 + k * 0.1, 0.08, 0.5)); }
    const head = T.group(body, 0, 2.55, 0);
    const hd = T.mesh(T.sph(1, 14, 10), m, 0, 0, 0); hd.scale.set(0.95, 0.8, 0.85); head.add(hd);
    const face = T.mesh(T.sph(1, 14, 10), light, 0, -0.02, 0.45); face.scale.set(0.82, 0.62, 0.42); head.add(face);
    for (const sx of [-1, 1]) {
      const ring = T.mesh(T.cyl(0.33, 0.33, 0.08, 18), M("#5a4030"), sx * 0.36, 0.05, 0.84); ring.rotation.x = Math.PI / 2; head.add(ring);
      const iris = T.mesh(T.cyl(0.26, 0.26, 0.1, 18), M("#ffb000", { e: "#ff9000", ei: 0.7 }), sx * 0.36, 0.05, 0.88); iris.rotation.x = Math.PI / 2; head.add(iris);
      const pup = T.mesh(T.cyl(0.13, 0.13, 0.1, 14), M("#111111"), sx * 0.36, 0.05, 0.93); pup.rotation.x = Math.PI / 2; head.add(pup);
      head.add(T.mesh(T.sph(0.04, 6, 4), M("#ffffff", { e: "#ffffff", ei: 1 }), sx * 0.36 + 0.06, 0.12, 0.99));
      const tuft = T.mesh(new THREE.ConeGeometry(0.2, 0.6, 4), dark, sx * 0.6, 0.7, 0.05); tuft.rotation.z = -sx * 0.45; head.add(tuft);
    }
    const beak = T.mesh(new THREE.ConeGeometry(0.11, 0.3, 4), M("#d8a020"), 0, -0.22, 0.95); beak.rotation.x = Math.PI * 0.62; head.add(beak);
    T.animate(g, (t) => { const k = t % 6; head.rotation.y = k < 4 ? 0 : 0.6 * Math.sin((k - 4) * Math.PI); head.rotation.z = 0.06 * Math.sin(t * 1.3); body.position.y = 0.03 * Math.sin(t * 2); });
  };
  C.pigeon = (g, o) => {   // the kingdom's post: grey pigeon with a green-violet neck, a tiny satchel and a rolled letter
    const col = o.color || "#9aa0ac", m = M(col, { r: 0.8 }), body = T.group(g, 0, o.fly ? 5 : 0, 0);
    const torso = T.mesh(T.sph(1, 12, 9), m, 0, 0.9, 0); torso.scale.set(0.7, 0.62, 1.0); body.add(torso);
    const neck = T.mesh(T.sph(1, 10, 8), M("#5f8f7a", { r: 0.4, m: 0.3 }), 0, 1.35, 0.55); neck.scale.set(0.45, 0.45, 0.4); body.add(neck);
    const head = T.group(body, 0, 1.75, 0.75); const hd = T.mesh(T.sph(0.38, 10, 8), m, 0, 0, 0); head.add(hd);
    const bk = T.mesh(new THREE.ConeGeometry(0.1, 0.32, 4), M("#3a3a3a"), 0, -0.04, 0.45); bk.rotation.x = Math.PI / 2; head.add(bk);
    for (const sx of [-1, 1]) { head.add(T.mesh(T.sph(0.09, 8, 6), M("#ff7a1a", { e: "#ff5a00", ei: 0.4 }), sx * 0.26, 0.08, 0.22)); head.add(T.mesh(T.sph(0.045, 6, 4), M("#111"), sx * 0.31, 0.09, 0.26)); }
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(body, sx * 0.55, 0.95, -0.1); const f = T.mesh(T.sph(1, 8, 6), M("#7d838f", { r: 0.8 }), sx * 0.08, -0.05, -0.1); f.scale.set(0.16, 0.38, 0.85); w.add(f);
      box(w, 0.08, 0.3, 0.9, M("#3e424a"), sx * 0.2, -0.15, -0.55, 0.03); wings.push([w, sx]); }
    const tail = box(body, 0.6, 0.12, 0.8, M("#6e737e"), 0, 0.85, -0.95, 0.04); tail.rotation.x = -0.25;
    for (const sx of [-1, 1]) box(body, 0.08, 0.4, 0.08, M("#d8505a"), sx * 0.22, 0.2, 0.1, 0);
    box(body, 0.42, 0.34, 0.2, M("#8a5a2a"), -0.55, 0.75, 0.15, 0.05);   // satchel
    const letter = T.mesh(T.cyl(0.06, 0.06, 0.5, 8), M("#f3e2b8"), 0.0, -0.05, 0.55); letter.rotation.z = Math.PI / 2; head.add(letter);
    letter.visible = o.letter !== false;
    T.animate(g, (t) => { const fl = o.fly ? 1 : 0;
      for (const [w, sx] of wings) w.rotation.z = fl ? sx * (0.2 + 0.9 * Math.sin(t * 16)) : -sx * 0.08;
      head.position.z = 0.75 + (fl ? 0 : 0.12 * Math.max(0, Math.sin(t * 6)));   // the pigeon head bob
      body.position.y = (o.fly ? 5 : 0) + (fl ? 0.4 * Math.sin(t * 3) : 0); });
  };
  C.cat = (g, o) => {   // Inchiostro, the headmaster's black cat: sits, tail curling, slow blink
    const col = o.color || "#1c1a22", m = M(col, { r: 0.7 }), body = T.group(g, 0, 0, 0);
    const torso = T.mesh(T.sph(1, 12, 9), m, 0, 1.0, -0.1); torso.scale.set(0.75, 1.0, 0.85); body.add(torso);
    for (const sx of [-1, 1]) { box(body, 0.32, 1.0, 0.32, m, sx * 0.32, 0.5, 0.5, 0.1); box(body, 0.36, 0.14, 0.45, m, sx * 0.32, 0.07, 0.62, 0.06); }
    const head = T.group(body, 0, 2.15, 0.25); const hd = T.mesh(T.sph(1, 12, 9), m, 0, 0, 0); hd.scale.set(0.62, 0.55, 0.55); head.add(hd);
    for (const sx of [-1, 1]) { const ear = T.mesh(new THREE.ConeGeometry(0.2, 0.45, 4), m, sx * 0.36, 0.55, 0); ear.rotation.z = -sx * 0.25; head.add(ear);
      const eye = T.mesh(T.sph(1, 10, 8), M(o.eyes || "#9bff6a", { e: o.eyes || "#7aff3a", ei: 0.9 }), sx * 0.24, 0.05, 0.46); eye.scale.set(0.13, 0.15, 0.06); head.add(eye);
      head.add(T.mesh(T.box(0.04, 0.2, 0.02), M("#000"), sx * 0.24, 0.05, 0.5));
      for (const k of [-1, 1]) { const wh = T.mesh(T.box(0.5, 0.02, 0.02), M("#dddddd"), sx * 0.45, -0.12 + k * 0.05, 0.42); wh.rotation.z = sx * k * 0.15; head.add(wh); } }
    head.add(T.mesh(T.sph(0.06, 6, 4), M("#ff8fb0"), 0, -0.1, 0.55));
    const tail = T.group(body, 0, 0.3, -0.85); const segs = []; let par = tail;
    for (let k = 0; k < 6; k++) { const sg = T.group(par, 0, 0, k ? -0.32 : 0); sg.add(T.mesh(T.sph(0.13, 8, 6), m, 0, 0, -0.16)); segs.push(sg); par = sg; }
    const eyesG = head.children.filter((c) => c.geometry && c.geometry.type === "SphereGeometry" && c.scale.x < 0.2);
    T.animate(g, (t) => { segs.forEach((sg, k) => { sg.rotation.y = 0.35 * Math.sin(t * 1.6 - k * 0.5); sg.rotation.x = k === 0 ? -1.2 : -0.18; });
      const blink = (t % 4) < 0.15 ? 0.15 : 1; for (const e of eyesG) e.scale.y = 0.15 * blink; head.rotation.z = 0.08 * Math.sin(t * 0.8); });
  };
  C.chimera = (g, o) => {   // Blaze, Rook's chimera: lion body and mane of fire, goat horns, bat wings, a serpent for a tail. o.s 0.4 = the cub
    const col = o.color || "#c9772a", m = M(col, { r: 0.75 }), mane = M(o.color2 || "#ff5a1f", { e: "#ff3a00", ei: 1.1, r: 0.6 });
    const body = T.group(g, 0, 3.2, 0);
    box(body, 2.8, 2.4, 5.2, m, 0, 0, 0, 0.5);
    const head = T.group(body, 0, 1.2, 3.0); box(head, 2.0, 1.9, 1.9, m, 0, 0, 0, 0.4); box(head, 1.2, 0.9, 1.2, m, 0, -0.4, 1.2, 0.25);
    box(head, 0.5, 0.3, 0.2, M("#2a1a10"), 0, -0.15, 1.85, 0.05);
    const jaw = box(head, 1.0, 0.3, 1.0, M("#8a3a1a"), 0, -0.95, 1.1, 0.1);
    eyes(head, o.eyes || "#ffe14d", 0, 0.35, 0.98, 0.24, 2.6);
    for (let k = 0; k < 14; k++) { const a = k / 14 * 6.28; const sp = T.mesh(new THREE.ConeGeometry(0.42, 1.4, 5), mane, Math.cos(a) * 1.15, Math.sin(a) * 1.15, -0.55); sp.rotation.order = "ZXY"; sp.rotation.z = a - Math.PI / 2; sp.rotation.x = -0.5; head.add(sp); }
    for (const sx of [-1, 1]) { const hn = T.mesh(new THREE.TorusGeometry(0.55, 0.15, 6, 12, Math.PI * 1.1), M("#e8dcc0", { r: 0.6 }), sx * 0.85, 1.1, -0.3); hn.rotation.y = Math.PI / 2; hn.rotation.z = sx * 0.6; head.add(hn); }
    const legs = []; for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const l = T.group(body, sx * 0.95, -0.8, sz * 1.8); box(l, 0.9, 2.6, 0.9, m, 0, -1.2, 0, 0.2); box(l, 1.0, 0.4, 1.2, M("#8a4a1a"), 0, -2.4, 0.15, 0.1); legs.push([l, sx * sz]); }
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(body, sx * 1.2, 1.0, 0.4);
      const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(4.6, 1.6); sh.lineTo(4.0, -0.4); sh.lineTo(2.8, 0.3); sh.lineTo(2.0, -1.2); sh.lineTo(1.0, -0.6); sh.lineTo(0, -1.0);
      const wm = T.mesh(new THREE.ShapeGeometry(sh), M("#6a1f1a", { r: 0.8, side: THREE.DoubleSide }), 0, 0, 0); wm.rotation.x = -Math.PI / 2; wm.scale.x = sx; w.add(wm); wings.push([w, sx]); }
    const tail = T.group(body, 0, 0.4, -2.6); const tsegs = []; let par = tail;
    for (let k = 0; k < 7; k++) { const sg = T.group(par, 0, 0, k ? -0.5 : 0); sg.add(T.mesh(T.sph(0.3 - k * 0.02, 8, 6), M("#3f7a3a", { r: 0.6 }), 0, 0, -0.25)); tsegs.push(sg); par = sg; }
    const snake = T.group(par, 0, 0, -0.5); box(snake, 0.6, 0.45, 0.8, M("#3f7a3a"), 0, 0, -0.35, 0.15); eyes(snake, "#ffe14d", 0, 0.15, -0.78, 0.1, 2);
    T.animate(g, (t) => { const run = o.run ? 1 : 0, roar = o.roar ? Math.max(0, Math.sin(t * 2.2)) : 0;
      for (const [l, k] of legs) l.rotation.x = (run ? 0.7 : 0.04) * Math.sin(t * (run ? 11 : 2) * (k > 0 ? 1 : -1));
      body.position.y = 3.2 + (run ? 0.3 * Math.abs(Math.sin(t * 11)) : 0.06 * Math.sin(t * 1.8));
      for (const [w, sx] of wings) w.rotation.z = sx * ((o.fly ? 0.6 * Math.sin(t * 6) : 0.12 * Math.sin(t * 1.5)) + 0.25);
      tsegs.forEach((sg, k) => { sg.rotation.x = k === 0 ? 0.9 : -0.2; sg.rotation.y = 0.3 * Math.sin(t * 2 - k * 0.6); });
      jaw.position.y = -0.95 - 0.35 * roar; head.rotation.x = -0.25 * roar; });
  };
  C.skeleton = (g, o) => {   // skeleton warrior (sword + round shield) or archer (o.bow): rattles while it waits
    const bone = M(o.color || "#e9e2cc", { r: 0.75 }), dark = M("#2a2420"), body = T.group(g, 0, 0, 0);
    const pel = box(body, 1.2, 0.5, 0.6, bone, 0, 2.2, 0, 0.12);
    for (let k = 0; k < 4; k++) box(body, 1.5 - k * 0.12, 0.16, 0.8, bone, 0, 2.9 + k * 0.35, 0, 0.06);
    box(body, 0.22, 1.6, 0.22, bone, 0, 3.2, -0.3, 0.05);
    const head = T.group(body, 0, 4.85, 0); box(head, 1.3, 1.1, 1.2, bone, 0, 0, 0, 0.3); box(head, 0.95, 0.35, 0.9, bone, 0, -0.65, 0.1, 0.1);
    for (const sx of [-1, 1]) head.add(T.mesh(T.box(0.32, 0.32, 0.1), M("#120a0a"), sx * 0.3, 0.05, 0.6));
    eyes(head, o.eyes || "#7affd8", 0, 0.05, 0.64, 0.12, 2.2);
    for (let k = 0; k < 4; k++) head.add(T.mesh(T.box(0.1, 0.16, 0.05), bone, -0.24 + k * 0.16, -0.72, 0.58));
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 0.85, 4.2, 0); box(a, 0.22, 1.2, 0.22, bone, 0, -0.6, 0, 0.05); box(a, 0.2, 1.1, 0.2, bone, 0, -1.7, 0.1, 0.05); arms.push([a, sx]); }
    const legs = []; for (const sx of [-1, 1]) { const l = T.group(body, sx * 0.35, 2.0, 0); box(l, 0.24, 1.0, 0.24, bone, 0, -0.5, 0, 0.05); box(l, 0.22, 1.0, 0.22, bone, 0, -1.45, 0, 0.05); box(l, 0.4, 0.15, 0.6, bone, 0, -1.95, 0.15, 0.04); legs.push([l, sx]); }
    if (o.bow) { const bw = T.mesh(new THREE.TorusGeometry(1.1, 0.07, 6, 16, Math.PI), M("#6b4226"), 0, -1.9, 0.3); bw.rotation.z = -Math.PI / 2; arms[0][0].add(bw); box(body, 0.5, 1.2, 0.5, M("#5a3a1a"), 0.4, 3.6, -0.6, 0.08); }
    else { box(arms[1][0], 0.12, 2.4, 0.06, M("#b8c0c8", { m: 0.8, r: 0.3 }), 0, -3.0, 0.15, 0); box(arms[1][0], 0.6, 0.12, 0.15, dark, 0, -1.8, 0.15, 0);
      const sh = T.mesh(T.cyl(0.85, 0.85, 0.15, 14), M("#6b4226"), -0.15, -1.6, 0.3); sh.rotation.z = Math.PI / 2; arms[0][0].add(sh); }
    T.animate(g, (t) => { const w = o.walk ? 1 : 0;
      for (const [l, sx] of legs) l.rotation.x = w ? 0.6 * Math.sin(t * 7 + (sx > 0 ? 0 : Math.PI)) : 0;
      for (const [a, sx] of arms) a.rotation.x = o.bow ? (sx < 0 ? -1.4 : -1.2) : (w ? 0.4 * Math.sin(t * 7 + (sx > 0 ? Math.PI : 0)) : -0.15);
      head.rotation.z = 0.05 * Math.sin(t * 9); head.position.y = 4.85 + 0.03 * Math.sin(t * 17); });
  };
  C.werewolf = (g, o) => {   // Tobia on full-moon nights: a hulking wolf on two legs, torn baker's apron still on
    const col = o.color || "#6b5a4a", m = M(col, { r: 0.85 }), dark = M("#3e3228"), body = T.group(g, 0, 0, 0);
    const chest = box(body, 2.6, 2.6, 1.8, m, 0, 4.6, 0, 0.6); box(body, 2.0, 1.4, 1.5, m, 0, 3.0, 0, 0.4);
    box(body, 2.1, 2.2, 0.15, M(o.apron || "#f0ead8", { r: 0.9 }), 0, 3.2, 0.82, 0.02);   // the apron
    for (let k = 0; k < 6; k++) { const f = T.mesh(new THREE.ConeGeometry(0.3, 0.8, 4), m, -1.1 + k * 0.44, 6.0, -0.4); f.rotation.x = -0.6; body.add(f); }
    const head = T.group(body, 0, 6.4, 0.3); box(head, 1.6, 1.4, 1.6, m, 0, 0, 0, 0.35); box(head, 0.9, 0.7, 1.2, m, 0, -0.3, 1.2, 0.2); box(head, 0.35, 0.25, 0.2, M("#111"), 0, -0.05, 1.85, 0.05);
    const jaw = box(head, 0.8, 0.22, 1.0, dark, 0, -0.75, 1.05, 0.06);
    for (const sx of [-1, 1]) { const e = T.mesh(new THREE.ConeGeometry(0.3, 0.85, 4), m, sx * 0.5, 1.05, -0.2); head.add(e); { const fang = T.mesh(new THREE.ConeGeometry(0.06, 0.22, 4), M("#ffffff"), sx * 0.25, -0.62, 1.55); fang.rotation.x = Math.PI; head.add(fang); } }
    eyes(head, o.eyes || "#ffd23f", 0, 0.25, 0.82, 0.2, 3);
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 1.6, 5.4, 0); box(a, 0.8, 2.0, 0.8, m, 0, -1.0, 0, 0.2); box(a, 0.7, 1.6, 0.7, m, 0, -2.7, 0.2, 0.2);
      for (let k = 0; k < 3; k++) { const c = T.mesh(new THREE.ConeGeometry(0.08, 0.35, 4), M("#f0ead8"), -0.2 + k * 0.2, -3.6, 0.35); c.rotation.x = Math.PI; a.add(c); } arms.push([a, sx]); }
    const legs = []; for (const sx of [-1, 1]) { const l = T.group(body, sx * 0.7, 2.4, 0); box(l, 0.9, 1.4, 1.0, m, 0, -0.6, 0.1, 0.2); box(l, 0.7, 1.2, 0.7, m, 0, -1.6, -0.3, 0.2); box(l, 0.8, 0.3, 1.3, dark, 0, -2.25, 0.1, 0.1); legs.push([l, sx]); }
    T.animate(g, (t) => { const howl = o.howl ? 1 : 0;
      head.rotation.x = howl ? -0.9 : 0.08 * Math.sin(t * 2); jaw.position.y = -0.75 - (howl ? 0.3 : 0.12 * Math.max(0, Math.sin(t * 3)));
      for (const [a, sx] of arms) { a.rotation.x = howl ? -0.3 : -0.25 + 0.12 * Math.sin(t * 2 + sx); a.rotation.z = sx * 0.25; }
      body.position.y = 0.08 * Math.sin(t * 2.4); body.rotation.x = howl ? -0.15 : 0.12; });
  };
  C.horse = (g, o) => {   // destriero: the guards' horse; o.armor puts plate and a red caparison on it
    const col = o.color || "#6b4a2b", m = M(col, { r: 0.8 }), dark = M(o.color2 || "#2a1a10", { r: 0.85 });
    const body = T.group(g, 0, 3.4, 0); box(body, 2.2, 2.2, 5.0, m, 0, 0, 0, 0.6);
    const neck = T.group(body, 0, 0.8, 2.2); neck.rotation.x = 0.55; box(neck, 1.3, 2.8, 1.3, m, 0, 1.2, 0, 0.4);
    const head = T.group(neck, 0, 2.7, 0.2); head.rotation.x = 1.3; box(head, 1.1, 2.3, 1.2, m, 0, 0.6, 0.3, 0.35); box(head, 0.6, 0.3, 0.5, dark, 0, 1.75, 0.45, 0.1);
    for (const sx of [-1, 1]) { const ear = T.mesh(new THREE.ConeGeometry(0.18, 0.5, 4), m, sx * 0.3, -0.45, -0.3); ear.rotation.x = -1.4; head.add(ear); }
    eyes(head, "#111111", 0, 0.1, 0.62, 0.16, 0.2);
    for (let k = 0; k < 6; k++) box(neck, 0.3, 0.6, 0.5, dark, 0, 0.3 + k * 0.45, -0.75, 0.05);   // mane
    const tail = T.group(body, 0, 0.5, -2.5); tail.rotation.x = 0.6; box(tail, 0.4, 2.2, 0.4, dark, 0, -1.0, 0, 0.1);
    const legs = []; for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { const l = T.group(body, sx * 0.7, -1.0, sz * 1.8); box(l, 0.55, 2.4, 0.55, m, 0, -1.2, 0, 0.12); box(l, 0.65, 0.35, 0.7, dark, 0, -2.35, 0.05, 0.05); legs.push([l, sx * sz]); }
    if (o.armor) { const pl = M("#b8c0c8", { m: 0.8, r: 0.3 }); box(head, 1.2, 1.4, 1.3, pl, 0, 0.3, 0.3, 0.2); box(neck, 1.45, 1.8, 1.45, pl, 0, 1.6, 0, 0.2);
      const cap = M(o.cloth || "#a3141e", { r: 0.9 }); for (const sx of [-1, 1]) box(body, 0.1, 1.9, 4.6, cap, sx * 1.15, -0.6, 0, 0.02); box(body, 2.4, 0.1, 4.6, cap, 0, 1.12, 0, 0.02);
      box(body, 1.6, 0.4, 1.4, M("#5a3a1a"), 0, 1.3, 0.2, 0.1); }   // saddle
    T.animate(g, (t) => { const w = o.walk ? 1 : o.run ? 2 : 0, f = w === 2 ? 10 : 5;
      for (const [l, k] of legs) l.rotation.x = w ? (w === 2 ? 0.7 : 0.35) * Math.sin(t * f * (k > 0 ? 1 : -1)) : 0;
      body.position.y = 3.4 + (w === 2 ? 0.3 * Math.abs(Math.sin(t * f)) : 0.03 * Math.sin(t * 1.5));
      head.rotation.x = 1.3 + 0.08 * Math.sin(t * (w ? f : 1.2)); tail.rotation.z = 0.25 * Math.sin(t * 2.1); });
  };
  C.ghost = (g, o) => {   // a floating sheet-ghost with a wavy hem and hollow glowing eyes, see-through
    const col = o.color || "#dfe9ff", m = M(col, { e: col, ei: 0.35, r: 0.9, t: true, op: o.opacity ?? 0.72 });
    const body = T.group(g, 0, 2.6, 0); const hd = T.mesh(T.sph(1.2, 16, 12), m, 0, 1.0, 0); body.add(hd);
    const sk = T.mesh(T.cyl(1.2, 1.6, 2.4, 16, 1, true), m, 0, -0.2, 0); body.add(sk);
    const hem = []; for (let k = 0; k < 8; k++) { const a = k / 8 * 6.28; const c = T.mesh(new THREE.ConeGeometry(0.45, 0.9, 6), m, Math.cos(a) * 1.35, -1.6, Math.sin(a) * 1.35); c.rotation.x = Math.PI; body.add(c); hem.push(c); }
    for (const sx of [-1, 1]) { const e = T.mesh(T.sph(1, 10, 8), M("#101826", { e: o.eyes || "#7fd8ff", ei: 0.6 }), sx * 0.42, 1.15, 1.02); e.scale.set(0.24, 0.34, 0.1); body.add(e); }
    const mouth = T.mesh(T.sph(1, 10, 8), M("#101826"), 0, 0.55, 1.1); mouth.scale.set(0.22, 0.28, 0.1); body.add(mouth);
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 1.25, 0.4, 0.2); const ar = T.mesh(T.sph(1, 8, 6), m, sx * 0.4, -0.2, 0.3); ar.scale.set(0.5, 0.25, 0.25); a.add(ar); arms.push([a, sx]); }
    T.animate(g, (t) => { body.position.y = 2.6 + 0.35 * Math.sin(t * 1.6); body.rotation.z = 0.06 * Math.sin(t * 1.1);
      hem.forEach((c, k) => { c.position.y = -1.6 + 0.12 * Math.sin(t * 4 + k); });
      for (const [a, sx] of arms) a.rotation.z = sx * (o.boo ? 0.9 + 0.3 * Math.sin(t * 8) : 0.2 * Math.sin(t * 2 + sx));
      mouth.scale.y = o.boo ? 0.45 : 0.28; });
  };
  C.goblin = (g, o) => {   // small green market thief: big ears, pointy nose, sack of stolen things
    const skin = M(o.color || "#6aa83a", { r: 0.8 }), rag = M(o.color2 || "#7a5a3a", { r: 0.95 }), body = T.group(g, 0, 0, 0);
    box(body, 1.4, 1.3, 1.0, rag, 0, 1.6, 0, 0.25); box(body, 1.5, 0.3, 1.1, M("#4a3020"), 0, 1.05, 0, 0.05);
    const head = T.group(body, 0, 2.9, 0.1); box(head, 1.4, 1.2, 1.2, skin, 0, 0, 0, 0.35);
    const nose = T.mesh(new THREE.ConeGeometry(0.16, 0.7, 4), skin, 0, -0.05, 0.85); nose.rotation.x = Math.PI / 2; head.add(nose);
    for (const sx of [-1, 1]) { const ear = T.mesh(new THREE.ConeGeometry(0.28, 1.2, 4), skin, sx * 1.0, 0.2, 0); ear.rotation.z = -sx * 1.25; head.add(ear); }
    eyes(head, o.eyes || "#ffe14d", 0, 0.2, 0.62, 0.2, 1.8);
    head.add(T.mesh(T.box(0.6, 0.08, 0.05), M("#2a1a10"), 0, -0.38, 0.62));
    const legs = []; for (const sx of [-1, 1]) { const l = T.group(body, sx * 0.35, 1.0, 0); box(l, 0.35, 1.0, 0.35, skin, 0, -0.5, 0, 0.08); legs.push([l, sx]); }
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 0.85, 2.1, 0); box(a, 0.3, 1.1, 0.3, skin, 0, -0.55, 0, 0.08); arms.push([a, sx]); }
    if (o.sack !== false) { const sk = T.mesh(T.sph(0.75, 10, 8), M("#b8945a", { r: 1 }), 0.1, -0.2, -0.9); arms[1][0].add(sk); }
    T.animate(g, (t) => { const w = o.run ? 1 : 0; for (const [l, sx] of legs) l.rotation.x = w ? 0.8 * Math.sin(t * 12 + (sx > 0 ? 0 : Math.PI)) : 0;
      for (const [a, sx] of arms) a.rotation.x = sx > 0 ? -0.6 : (w ? 0.6 * Math.sin(t * 12) : 0.1 * Math.sin(t * 3));
      body.position.y = w ? 0.15 * Math.abs(Math.sin(t * 12)) : 0; head.rotation.y = 0.3 * Math.sin(t * 1.7); });
  };
  C.troll = (g, o) => {   // the bridge troll: huge, mossy, slow, with a club and a toll sign
    const skin = M(o.color || "#7a8a6a", { r: 0.9 }), moss = M("#4f7a3a", { r: 1 }), body = T.group(g, 0, 0, 0);
    box(body, 4.2, 3.6, 2.8, skin, 0, 4.6, 0, 0.9); box(body, 3.6, 1.6, 2.4, M("#6b4a2b"), 0, 2.7, 0, 0.4);
    for (let k = 0; k < 5; k++) box(body, 0.9, 0.4, 0.6, moss, -1.6 + k * 0.8, 6.4, -0.6 + (k % 2) * 0.8, 0.15);
    const head = T.group(body, 0, 6.9, 0.6); box(head, 2.0, 1.6, 1.8, skin, 0, 0, 0, 0.5); box(head, 0.7, 0.6, 0.6, skin, 0, -0.1, 1.05, 0.25);
    eyes(head, o.eyes || "#ffb020", 0, 0.35, 0.92, 0.18, 1.4);
    for (const sx of [-1, 1]) { const tk = T.mesh(new THREE.ConeGeometry(0.15, 0.5, 4), M("#f0ead8"), sx * 0.45, -0.75, 0.9); head.add(tk); }
    const arms = []; for (const sx of [-1, 1]) { const a = T.group(body, sx * 2.5, 5.8, 0); box(a, 1.2, 3.6, 1.2, skin, 0, -1.8, 0, 0.35); box(a, 1.3, 0.9, 1.3, skin, 0, -3.8, 0.1, 0.35); arms.push([a, sx]); }
    const club = T.mesh(T.cyl(0.3, 0.7, 4.2, 8), M("#5a3a1a"), 0, -4.4, 1.6); club.rotation.x = Math.PI / 2.4; arms[1][0].add(club);
    for (const sx of [-1, 1]) { box(body, 1.3, 2.0, 1.4, skin, sx * 1.0, 1.0, 0, 0.3); box(body, 1.5, 0.4, 1.8, skin, sx * 1.0, 0.1, 0.2, 0.1); }
    T.animate(g, (t) => { arms[1][0].rotation.x = o.smash ? -1.5 + 1.5 * Math.abs(Math.sin(t * 2.5)) : -0.4 + 0.08 * Math.sin(t * 1.2);
      arms[0][0].rotation.x = 0.1 * Math.sin(t * 1.2); body.rotation.z = 0.04 * Math.sin(t * 1.2); head.rotation.y = 0.15 * Math.sin(t * 0.7); });
  };
  C.gargoyle = (g, o) => {   // stone gargoyle: crouched on a plinth by day; o.awake opens glowing eyes and spreads the wings
    const st = M(o.color || "#8a8a92", { r: 0.95, map: undefined }), body = T.group(g, 0, 0, 0);
    if (o.plinth !== false) box(body, 2.6, 1.4, 2.6, M("#6f6f78"), 0, 0.7, 0, 0.1);
    const core = T.group(body, 0, o.plinth !== false ? 1.4 : 0, 0);
    box(core, 1.8, 1.8, 1.6, st, 0, 1.4, 0, 0.4); const head = T.group(core, 0, 2.7, 0.4); box(head, 1.2, 1.0, 1.1, st, 0, 0, 0, 0.3);
    for (const sx of [-1, 1]) { const h = T.mesh(new THREE.ConeGeometry(0.15, 0.6, 4), st, sx * 0.4, 0.65, -0.1); h.rotation.x = -0.4; head.add(h); }
    const eyeM = M("#222228", { e: o.eyes || "#ff3b2f", ei: 0 }).clone(); for (const sx of [-1, 1]) head.add(T.mesh(T.box(0.22, 0.14, 0.05), eyeM, sx * 0.28, 0.1, 0.57));
    head.add(T.mesh(T.box(0.7, 0.12, 0.05), M("#333338"), 0, -0.25, 0.57));
    for (const sx of [-1, 1]) { box(core, 0.5, 1.0, 0.9, st, sx * 0.6, 0.4, 0.4, 0.15); box(core, 0.35, 1.2, 0.35, st, sx * 0.75, 1.1, 0.75, 0.08); }
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(core, sx * 0.8, 2.0, -0.6);
      const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(2.6, 1.4); sh.lineTo(2.2, -0.3); sh.lineTo(1.5, 0.1); sh.lineTo(1.0, -0.8); sh.lineTo(0, -0.6);
      const wm = T.mesh(new THREE.ShapeGeometry(sh), M("#7a7a82", { r: 0.95, side: THREE.DoubleSide }), 0, 0, 0); wm.scale.x = sx; w.add(wm); wings.push([w, sx]); }
    T.animate(g, (t) => { const aw = o.awake ? 1 : 0; eyeM.emissiveIntensity = aw ? 2.2 + 0.6 * Math.sin(t * 6) : 0;
      for (const [w, sx] of wings) w.rotation.y = sx * (aw ? -0.2 + 0.5 * Math.sin(t * 5) : 0.9);
      head.rotation.y = aw ? 0.3 * Math.sin(t * 1.3) : 0; core.position.y = (o.plinth !== false ? 1.4 : 0) + (aw ? 0.15 * Math.sin(t * 5) : 0); });
  };
  C.mandrake = (g, o) => {   // a root with a grumpy face and leaves on top; o.scream: pops out of the ground screaming
    const root = M(o.color || "#c9a06a", { r: 0.9 }), leaf = M("#3f8a3a", { r: 0.8 }), body = T.group(g, 0, 0, 0);
    const b = T.mesh(T.sph(1, 12, 10), root, 0, 0.9, 0); b.scale.set(0.75, 1.0, 0.7); body.add(b);
    for (const sx of [-1, 1]) { const l = T.mesh(new THREE.ConeGeometry(0.2, 0.9, 5), root, sx * 0.35, 0.05, 0); l.rotation.x = Math.PI; body.add(l); const a = T.mesh(new THREE.ConeGeometry(0.15, 0.7, 5), root, sx * 0.85, 1.0, 0); a.rotation.z = sx * 1.9; body.add(a); }
    for (let k = 0; k < 5; k++) { const lf = T.mesh(T.sph(1, 8, 6), leaf, (k - 2) * 0.22, 2.2, 0); lf.scale.set(0.18, 0.7, 0.08); lf.rotation.z = (k - 2) * 0.35; body.add(lf); }
    eyes(body, "#222222", 0, 1.25, 0.66, 0.13, 0.1);
    const mouth = T.mesh(T.sph(1, 10, 8), M("#3a1a10"), 0, 0.8, 0.68); mouth.scale.set(0.2, 0.12, 0.06); body.add(mouth);
    T.animate(g, (t) => { const sc = o.scream ? 1 : 0; mouth.scale.set(sc ? 0.3 : 0.2, sc ? 0.32 + 0.06 * Math.sin(t * 30) : 0.08, 0.06);
      body.position.y = sc ? 0.3 + 0.05 * Math.sin(t * 40) : -0.8; body.rotation.z = sc ? 0.05 * Math.sin(t * 35) : 0; });
  };
  C.mimic = (g, o) => {   // a treasure chest with teeth and a tongue: opens and snaps
    const wood = M(o.color || "#7a4a22", { r: 0.85 }), gold = M("#e2b33c", { m: 0.7, r: 0.35 }), body = T.group(g, 0, 0, 0);
    box(body, 2.6, 1.3, 1.7, wood, 0, 0.65, 0, 0.1); for (const x of [-1.1, 1.1]) box(body, 0.18, 1.35, 1.75, gold, x, 0.66, 0, 0.03);
    const lid = T.group(body, 0, 1.3, -0.85); box(lid, 2.6, 0.8, 1.7, wood, 0, 0.4, 0.85, 0.15); box(lid, 0.4, 0.4, 0.15, gold, 0, 0.1, 1.72, 0.05);
    for (let k = 0; k < 7; k++) { const tth = T.mesh(new THREE.ConeGeometry(0.11, 0.3, 4), M("#f0ead8"), -1.05 + k * 0.35, -0.12, 1.6); tth.rotation.x = Math.PI; lid.add(tth); body.add(T.mesh(new THREE.ConeGeometry(0.11, 0.3, 4), M("#f0ead8"), -1.05 + k * 0.35, 1.42, 0.75)); }
    const tongue = T.mesh(T.box(0.7, 0.12, 1.4), M("#d8505a"), 0, 1.35, 0.6); body.add(tongue);
    eyes(lid, o.eyes || "#ffe14d", 0, 0.45, 1.72, 0.14, 2.2);
    T.animate(g, (t) => { const op = o.snap ? Math.max(0, Math.sin(t * 6)) : (o.open ? 0.7 : 0.05 + 0.04 * Math.sin(t * 2)); lid.rotation.x = -op * 1.0; tongue.visible = op > 0.2; });
  };
  C.wisp = (g, o) => {   // will-o'-the-wisp: a little flame-ghost of light that bobs and leads people astray
    const col = o.color || "#7fd8ff", m = M(col, { e: col, ei: 3, r: 0.4 }); const body = T.group(g, 0, 2.4, 0);
    const c = T.mesh(T.sph(0.45, 14, 10), m, 0, 0, 0); body.add(c); const tail = T.mesh(new THREE.ConeGeometry(0.4, 1.0, 10), m, 0, 0.55, 0); body.add(tail);
    const halo = T.mesh(T.sph(0.9, 14, 10), M(col, { e: col, ei: 1, r: 1, t: true, op: 0.25, depthWrite: false }), 0, 0, 0); body.add(halo);
    eyes(body, "#ffffff", 0, 0.05, 0.42, 0.08, 4);
    const li = new THREE.PointLight(new THREE.Color(col), 6, 9, 2); body.add(li);
    T.animate(g, (t) => { body.position.set(0.6 * Math.sin(t * 0.9), 2.4 + 0.4 * Math.sin(t * 2.3), 0.4 * Math.cos(t * 1.1)); tail.rotation.z = 0.3 * Math.sin(t * 5); halo.scale.setScalar(1 + 0.15 * Math.sin(t * 6)); });
  };
  C.crow = (g, o) => {   // Nyx's shadow crow: black, purple sheen, red eyes; o.fly
    const col = o.color || "#1a1622", m = M(col, { r: 0.5, m: 0.2 }), body = T.group(g, 0, o.fly ? 5 : 0.4, 0);
    const torso = T.mesh(T.sph(1, 12, 9), m, 0, 0.9, 0); torso.scale.set(0.6, 0.6, 1.1); body.add(torso);
    const head = T.group(body, 0, 1.55, 0.85); head.add(T.mesh(T.sph(0.42, 10, 8), m, 0, 0, 0));
    const bk = T.mesh(new THREE.ConeGeometry(0.13, 0.6, 4), M("#2a2a30"), 0, -0.05, 0.6); bk.rotation.x = Math.PI / 2; head.add(bk);
    eyes(head, o.eyes || "#ff2a4a", 0, 0.1, 0.36, 0.1, 3);
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(body, sx * 0.52, 1.05, 0.1); const f = T.mesh(T.box(1.8, 0.08, 0.9), M("#2a1f3a", { r: 0.5, m: 0.3 }), sx * 0.9, 0, 0); w.add(f); wings.push([w, sx]); }
    const tail = box(body, 0.5, 0.1, 0.9, m, 0, 0.8, -1.2, 0.02); tail.rotation.x = -0.2;
    for (const sx of [-1, 1]) box(body, 0.07, 0.45, 0.07, M("#2a2a30"), sx * 0.2, 0.2, 0.15, 0);
    T.animate(g, (t) => { const fl = o.fly ? 1 : 0; for (const [w, sx] of wings) { w.rotation.z = fl ? sx * 0.8 * Math.sin(t * 10) : -sx * 0.25; w.rotation.y = fl ? 0 : sx * 1.45; }
      head.rotation.y = fl ? 0 : 0.5 * Math.sin(t * 1.4); body.position.y = (o.fly ? 5 : 0.4) + (fl ? 0.3 * Math.sin(t * 3) : 0); });
  };
  C.axolotl = (g, o) => {   // Mira's pink axolotl Bacca: feathery gills, smile, waddles
    const col = o.color || "#ffadc8", m = M(col, { r: 0.6 }), gill = M(o.color2 || "#ff5a8a", { r: 0.6 }), body = T.group(g, 0, 0.5, 0);
    const torso = T.mesh(T.sph(1, 14, 10), m, 0, 0.3, -0.3); torso.scale.set(0.7, 0.55, 1.3); body.add(torso);
    const head = T.group(body, 0, 0.45, 1.0); const hd = T.mesh(T.sph(1, 14, 10), m, 0, 0, 0); hd.scale.set(0.9, 0.6, 0.7); head.add(hd);
    for (const sx of [-1, 1]) for (let k = 0; k < 3; k++) { const gl = T.mesh(T.sph(1, 8, 6), gill, sx * 0.85, 0.3 - k * 0.22, -0.1); gl.scale.set(0.35, 0.08, 0.1); gl.rotation.z = sx * (0.5 - k * 0.4); head.add(gl); }
    for (const sx of [-1, 1]) { head.add(T.mesh(T.sph(0.09, 8, 6), M("#111"), sx * 0.45, 0.12, 0.6)); }
    const smile = T.mesh(new THREE.TorusGeometry(0.22, 0.03, 4, 12, Math.PI), M("#7a2a3a"), 0, -0.12, 0.66); smile.rotation.z = Math.PI; head.add(smile);
    const tail = T.mesh(T.box(0.08, 0.5, 1.4), m, 0, 0.35, -1.9); body.add(tail);
    const legs = []; for (const [sx, sz] of [[1, 0.6], [-1, 0.6], [1, -0.9], [-1, -0.9]]) { const l = T.group(body, sx * 0.6, 0, sz); box(l, 0.2, 0.5, 0.2, m, sx * 0.1, -0.25, 0, 0.05); legs.push([l, sx * (sz > 0 ? 1 : -1)]); }
    T.animate(g, (t) => { for (const [l, k] of legs) l.rotation.x = 0.4 * Math.sin(t * 6 * (k > 0 ? 1 : -1)); body.rotation.y = 0.12 * Math.sin(t * 3); tail.rotation.y = 0.3 * Math.sin(t * 4);
      head.children.forEach((c, i) => { if (c.material === gill) c.rotation.x = 0.2 * Math.sin(t * 3 + i); }); });
  };
  C.salamander = (g, o) => {   // fire salamander that lives in ovens and forges: orange with glowing spots
    const col = o.color || "#ff7a1a", m = M(col, { r: 0.5, e: "#ff3a00", ei: 0.3 }), body = T.group(g, 0, 0.3, 0);
    const segs = []; let par = body; for (let k = 0; k < 6; k++) { const sg = T.group(par, 0, 0, k ? -0.55 : 0); sg.add(T.mesh(T.sph(0.38 - k * 0.04, 10, 8), m, 0, 0, 0)); if (k % 2 === 0) sg.add(T.mesh(T.sph(0.1, 6, 4), M("#ffe14d", { e: "#ffd000", ei: 2 }), 0, 0.3, 0)); segs.push(sg); par = sg; }
    const head = T.group(body, 0, 0.05, 0.55); const hd = T.mesh(T.sph(1, 10, 8), m, 0, 0, 0); hd.scale.set(0.45, 0.3, 0.55); head.add(hd); eyes(head, "#111111", 0, 0.15, 0.4, 0.09, 0.1);
    const legs = []; for (const [sx, k] of [[1, 0], [-1, 0], [1, 3], [-1, 3]]) { const l = T.group(segs[k], sx * 0.35, -0.1, 0); box(l, 0.35, 0.12, 0.12, m, sx * 0.18, 0, 0, 0.03); legs.push(l); }
    T.animate(g, (t) => { segs.forEach((sg, k) => { sg.rotation.y = 0.25 * Math.sin(t * 5 - k * 0.7); }); legs.forEach((l, i) => { l.rotation.y = 0.6 * Math.sin(t * 5 + i * 1.6); }); head.rotation.y = -0.2 * Math.sin(t * 5); });
  };
  C.toad = (g, o) => {   // the herbalist's talking toad: warty, wide mouth, little scarf, throat that puffs
    const col = o.color || "#7a8a3a", m = M(col, { r: 0.9 }), belly = M("#d8d2a0", { r: 0.9 }), body = T.group(g, 0, 0, 0);
    const torso = T.mesh(T.sph(1, 14, 10), m, 0, 0.75, 0); torso.scale.set(1.0, 0.7, 0.9); body.add(torso);
    const throat = T.mesh(T.sph(1, 12, 8), belly, 0, 0.55, 0.55); throat.scale.set(0.6, 0.4, 0.4); body.add(throat);
    for (let k = 0; k < 9; k++) { const a = k * 2.4; body.add(T.mesh(T.sph(0.09, 6, 4), M("#5a6a2a"), Math.cos(a) * 0.75, 1.05 + (k % 3) * 0.1, Math.sin(a) * 0.6 - 0.1)); }
    for (const sx of [-1, 1]) { const e = T.mesh(T.sph(0.24, 10, 8), m, sx * 0.45, 1.3, 0.45); body.add(e); body.add(T.mesh(T.sph(0.13, 8, 6), M("#ffb000"), sx * 0.45, 1.36, 0.64)); body.add(T.mesh(T.box(0.18, 0.05, 0.03), M("#111"), sx * 0.45, 1.36, 0.76)); }
    const mouth = T.mesh(T.box(1.0, 0.05, 0.05), M("#3a2a10"), 0, 0.85, 0.86); body.add(mouth);
    const scarf = T.mesh(new THREE.TorusGeometry(0.75, 0.12, 6, 16), M(o.scarf || "#a3141e"), 0, 0.5, 0); scarf.rotation.x = Math.PI / 2; body.add(scarf);
    for (const sx of [-1, 1]) { box(body, 0.5, 0.2, 0.9, m, sx * 0.85, 0.15, -0.2, 0.08); box(body, 0.25, 0.5, 0.25, m, sx * 0.5, 0.25, 0.55, 0.05); }
    T.animate(g, (t) => { throat.scale.set(0.6, 0.4, 0.4 + (o.talk ? 0.15 * Math.abs(Math.sin(t * 9)) : 0.2 * Math.max(0, Math.sin(t * 1.7)))); body.position.y = o.hop ? 0.8 * Math.abs(Math.sin(t * 3)) : 0; });
  };
  C.spider = (g, o) => {
    const col = o.color || "#2a2030", m = M(col, { r: 0.7 }), body = T.group(g, 0, 2.4, 0);
    box(body, 3.4, 2.4, 3.6, m, 0, 0, -1.6, 0.8); box(body, 2.2, 1.6, 2, m, 0, -0.1, 1.2, 0.5); eyes(body, o.eyes || "#ff3030", 0, 0.1, 2.22, 0.24, 2.6); eyes(body, o.eyes || "#ff3030", 0, 0.5, 2.15, 0.16, 2.6);
    const legs = []; for (let k = 0; k < 4; k++) for (const sx of [-1, 1]) { const l = T.group(body, sx * 1.1, 0, 1 - k * 0.7); const a = box(l, 3, 0.35, 0.35, m, sx * 1.4, 0.6, 0, 0.1); a.rotation.z = sx * -0.5; const b = box(l, 0.35, 3, 0.35, m, sx * 2.9, -0.6, 0, 0.1); b.rotation.z = sx * 0.25; l.rotation.y = sx * (k - 1.5) * 0.35; legs.push([l, k, sx]); }
    T.animate(g, (t) => { for (const [l, k, sx] of legs) l.rotation.x = 0.15 * Math.sin(t * 8 + k * 1.5 + sx); });
  };
  C.egg = (g, o) => {
    const col = o.color || "#9b5cff", m = M(col, { e: col, ei: 0.6, r: 0.3 }), e = T.mesh(T.sph(1.2, 24, 18), m, 0, 1.6, 0); e.scale.y = 1.35; g.add(e);
    for (let k = 0; k < 5; k++) { const s = T.mesh(T.sph(0.22, 8, 6), M("#ffe680", { e: "#ffd23f", ei: 1.2 }), Math.cos(k * 1.3) * 1.05, 1 + k * 0.3, Math.sin(k * 1.3) * 1.05); g.add(s); }
    glow(g, col, 0, 1.6, 0, 6, 1.4);
    T.animate(g, (t) => { e.rotation.z = o.shake ? 0.12 * Math.sin(t * 18) * (Math.sin(t * 1.5) > 0.3 ? 1 : 0) : 0.03 * Math.sin(t * 1.4); });
  };
  C.griffin = (g, o) => {
    const fur = M(o.color || "#c89a5a", { r: 0.8 }), fea = M(o.color2 || "#f4ecd8", { r: 0.8 }), body = T.group(g, 0, 3.6, 0);
    box(body, 2.6, 2.4, 5, fur, 0, 0, 0, 0.5); const head = T.group(body, 0, 1.6, 2.8); box(head, 1.8, 1.8, 1.8, fea, 0, 0, 0, 0.4); const bk = T.mesh(new THREE.ConeGeometry(0.4, 1.2, 4), M("#ffb000"), 0, -0.2, 1.3); bk.rotation.x = Math.PI / 2 + 0.4; head.add(bk);
    eyes(head, "#111111", 0, 0.3, 0.92, 0.2, 0);
    const wings = []; for (const sx of [-1, 1]) { const w = T.group(body, sx * 1.3, 1, 0.4); for (let k = 0; k < 4; k++) box(w, 1.6, 0.25, 2.4 - k * 0.3, fea, sx * (0.9 + k * 1.4), 0, -k * 0.2, 0.1); wings.push([w, sx]); }
    for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) box(body, 0.6, 2.6, 0.6, sz > 0 ? fea : fur, sx * 0.8, -2, sz * 1.8, 0.15);
    T.animate(g, (t) => { for (const [w, sx] of wings) w.rotation.z = sx * (o.fly ? 0.7 * Math.sin(t * 5) : 0.2 + 0.05 * Math.sin(t)); body.position.y = 3.6 + (o.fly ? 1 * Math.sin(t * 5 - 0.5) + 3 : 0); });
  };
})();
