/* "In This Town" engine, saga extras: three new places (the Hall of Awakening, the capital of Aurel, a glowing night
   glade), mood skies, more magic effects (rune circle, ascension, relic, rule reading, earth spikes, dark orb, breath of
   fire, dropped object, shock lines, ambient air), more props (bone dragon, hero statue, army, poster, airship, banner,
   power crystal) and the on-screen titles (power counter, spell words, versus board, chapter card, end card).
   t_auto.js calls T.EXTRA.fx[type] for the effects and T.EXTRA.props[kind] for the props; T.hud draws the titles. */
(function () {
  const T = window.TOWN;
  const M = (c, o) => T.mat(c, o);
  const box = (p, w, h, d, mat, x, y, z, r = 0.1) => { const m = T.mesh(r > 0 ? T.rbox(w, h, d, r, 2) : T.box(w, h, d), mat, x, y, z); p.add(m); return m; };
  const W = () => T.WORLD;
  const ADD = THREE.AdditiveBlending;
  const X = (T.EXTRA = { fx: {}, props: {}, places: {} });

  Object.assign(T.SKIES, {
    awakening: { sat: 1.25, top: "#14204a", mid: "#2a3a7a", bot: "#3a3060", fog: "#2a2448", fogN: 120, fogF: 520, hemi: ["#ffe2b0", "#2a2040", 0.95], sun: ["#ffe0b0", 1.6], sunDir: [0.2, 0.9, 0.5], fill: 0.45, exp: 1.12, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 0 },
    capital: { sat: 1.25, top: "#2a6ad8", mid: "#8fc4ff", bot: "#e8f4ff", fog: "#d8e8ff", fogN: 220, fogF: 1100, hemi: ["#f0f8ff", "#7a9a5a", 1.1], sun: ["#fff2d8", 2.7], sunDir: [0.55, 0.8, 0.35], fill: 0.4, exp: 1.05, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 1 },
    glade: { sat: 1.3, top: "#020616", mid: "#0a1a44", bot: "#1a2a5a", fog: "#0a1430", fogN: 30, fogF: 220, hemi: ["#8fb0ff", "#101830", 0.55], sun: ["#bcd0ff", 0.9], sunDir: [-0.3, 0.8, 0.4], fill: 0.35, exp: 1.15, stars: 1, moon: 1, win: 0, lamps: 0, clouds: 0 },
    inferno: { sat: 1.35, top: "#2a0610", mid: "#a0201a", bot: "#ff8a30", fog: "#8a2a14", fogN: 70, fogF: 420, hemi: ["#ffb080", "#3a0a08", 0.9], sun: ["#ff9a50", 2.4], sunDir: [-0.6, 0.35, 0.5], fill: 0.35, exp: 1.1, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 1 },
    nightmagic: { sat: 1.3, top: "#03061a", mid: "#101f5a", bot: "#2a3a8a", fog: "#141c48", fogN: 60, fogF: 380, hemi: ["#9fb0ff", "#101030", 0.6], sun: ["#b8c8ff", 1.0], sunDir: [0.3, 0.8, 0.4], fill: 0.4, exp: 1.15, stars: 1, moon: 1, win: 1, lamps: 1, clouds: 0 },
  });

  // ---------------------------------------------------------------- helpers
  const glowTex = (() => { const c = T.canvas(128, 128), g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.35, "rgba(255,255,255,0.45)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return T.tex(c); })();
  const glow = (p, col, x, y, z, s) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, blending: ADD, depthWrite: false, transparent: true })); sp.position.set(x, y, z); sp.scale.set(s, s, 1); p.add(sp); return sp; };
  const lamp = (g, color, I, x, y, z, dist = 60) => { const l = new THREE.PointLight(color, I, dist, 1.6); l.position.set(x, y, z); g.add(l); return l; };
  function set(name, Xpos, size) { const g = T.group(T.scene, Xpos, 0, 0); T.reg(g); g.userData.size = size; g.userData.furniture = []; W().rooms[name] = g; return g; }
  const solid = (g, o) => { g.updateMatrixWorld(true); g.userData.furniture.push(new THREE.Box3().setFromObject(o)); return o; };
  // little blocky people, instanced: crowds on balconies and whole armies. pts = [[x,y,z,ry],...]
  function figures(g, pts, o = {}) {
    const n = pts.length, cols = o.cols || ["#3f6aa0", "#a3141e", "#2e7d32", "#e8b030", "#6a4a8a", "#c9772a", "#4a4a52"];
    const body = new THREE.InstancedMesh(T.box(0.9, 1.4, 0.6), new THREE.MeshStandardMaterial({ roughness: 0.8 }), n);
    const head = new THREE.InstancedMesh(T.box(0.62, 0.62, 0.62), M(o.skin || "#f1c27d", { r: 0.8 }), n);
    const legs = new THREE.InstancedMesh(T.box(0.8, 0.9, 0.5), M(o.legs || "#2a2a32", { r: 0.8 }), n);
    const hat = o.helmet ? new THREE.InstancedMesh(T.box(0.72, 0.4, 0.72), M("#a9b1bd", { m: 0.8, r: 0.3 }), n) : null;
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3(), c = new THREE.Color();
    pts.forEach(([x, y, z, ry], i) => { e.set(0, ry || 0, 0); q.setFromEuler(e); const k = o.s || 1; s.set(k, k, k);
      p.set(x, y + 0.45 * k, z); m4.compose(p, q, s); legs.setMatrixAt(i, m4);
      p.set(x, y + 1.6 * k, z); m4.compose(p, q, s); body.setMatrixAt(i, m4); body.setColorAt(i, c.set(o.color || cols[(i * 7 + 3) % cols.length]));
      p.set(x, y + 2.62 * k, z); m4.compose(p, q, s); head.setMatrixAt(i, m4);
      if (hat) { p.set(x, y + 3.05 * k, z); m4.compose(p, q, s); hat.setMatrixAt(i, m4); } });
    for (const im of [body, head, legs, hat]) if (im) { im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; im.castShadow = false; im.receiveShadow = true; g.add(im); }
    return { body, head, legs, hat, pts };
  }
  X.figures = figures;
  // canvas textures for stained glass, rune rings, text
  function runeTex(col) {
    const c = T.canvas(512, 512), x = c.getContext("2d"); x.translate(256, 256); x.strokeStyle = "#ffffff"; x.fillStyle = "#ffffff"; x.lineCap = "round";
    const ring = (r, w) => { x.lineWidth = w; x.beginPath(); x.arc(0, 0, r, 0, 7); x.stroke(); };
    ring(246, 9); ring(222, 4); ring(150, 6); ring(110, 3);
    x.font = "bold 30px serif"; x.textAlign = "center"; x.textBaseline = "middle"; const G = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ";
    for (let k = 0; k < 24; k++) { x.save(); x.rotate(k / 24 * 6.283); x.fillText(G[k % G.length], 0, -186); x.restore(); }
    x.lineWidth = 5; x.beginPath(); for (let k = 0; k <= 5; k++) { const a = -Math.PI / 2 + k * 4 * Math.PI / 5; x[k ? "lineTo" : "moveTo"](Math.cos(a) * 150, Math.sin(a) * 150); } x.stroke();
    for (let k = 0; k < 6; k++) { const a = k / 6 * 6.283; x.beginPath(); x.arc(Math.cos(a) * 222, Math.sin(a) * 222, 16, 0, 7); x.fill(); }
    return T.tex(c);
  }
  const RUNE = runeTex();
  function textCanvasTex(lines, o = {}) { return T.textTex(lines, o); }

  // ---------------------------------------------------------------- places
  T.onBoot(() => {
    const lib = T.texLib;
    // HALL OF AWAKENING (X 4000): stained-glass sun windows, chandeliers, a balcony with students, a crystal in an armillary sphere on a rune dais
    {
      const w = 56, d = 50, h = 34, g = set("awakening", 4000, [w, d, h]);
      const fl = T.mesh(T.plane(w, d + 30), M("#ffffff", { map: lib.tilesTex("#2a3a7a", "#e2b33c", 96, 96, 512, [8, 8], 4, 0.05), r: 0.35, m: 0.2 }), 0, 0, 12, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const carpet = T.mesh(T.plane(7, d + 24), M("#a3141e", { r: 0.9 }), 0, 0.03, 10, { cast: false }); carpet.rotation.x = -Math.PI / 2; g.add(carpet);
      const wall = M("#ffffff", { map: lib.tilesTex("#e8dcc0", "#b8a888", 140, 70, 512, [5, 4], 9, 0.08), r: 0.8 });
      box(g, w, h, 1, wall, 0, h / 2, -d / 2, 0); for (const sx of [-1, 1]) box(g, 1, h, d + 24, wall, sx * w / 2, h / 2, 10, 0);
      // three tall stained-glass windows with a sun
      const glassTex = (() => { const c = T.canvas(256, 512), x = c.getContext("2d"); const cols = ["#3fa7ff", "#1b3f8e", "#ffd23f", "#a66bff", "#4cd17a", "#ff8a2a"];
        for (let i = 0; i < 8; i++) for (let j = 0; j < 16; j++) { x.fillStyle = cols[(i * 3 + j * 5) % cols.length]; x.fillRect(i * 32, j * 32, 32, 32); }
        x.fillStyle = "#ffd23f"; x.beginPath(); x.arc(128, 200, 60, 0, 7); x.fill(); x.strokeStyle = "#ffd23f"; x.lineWidth = 10;
        for (let k = 0; k < 16; k++) { const a = k / 16 * 6.283; x.beginPath(); x.moveTo(128 + Math.cos(a) * 66, 200 + Math.sin(a) * 66); x.lineTo(128 + Math.cos(a) * 110, 200 + Math.sin(a) * 110); x.stroke(); }
        x.strokeStyle = "#1a1420"; x.lineWidth = 4; for (let i = 0; i <= 8; i++) { x.beginPath(); x.moveTo(i * 32, 0); x.lineTo(i * 32, 512); x.stroke(); } for (let j = 0; j <= 16; j++) { x.beginPath(); x.moveTo(0, j * 32); x.lineTo(256, j * 32); x.stroke(); }
        return T.tex(c); })();
      for (const sx of [-1, 0, 1]) { const ww = sx ? 8 : 11, hh = sx ? 18 : 22;
        const win = T.mesh(T.plane(ww, hh), M("#ffffff", { map: glassTex, e: "#ffffff", ei: 1.1 }), sx * 17, 8 + hh / 2, -d / 2 + 0.6, { cast: false }); g.add(win);
        const arch = T.mesh(new THREE.CircleGeometry(ww / 2, 24, 0, Math.PI), M("#ffffff", { map: glassTex, e: "#ffffff", ei: 1.1 }), sx * 17, 8 + hh, -d / 2 + 0.6, { cast: false }); g.add(arch);
        box(g, ww + 1.2, 0.8, 1.2, M("#c9a227", { m: 0.6, r: 0.4 }), sx * 17, 8, -d / 2 + 0.8, 0.1); }
      // gothic columns
      const col = M("#ffffff", { map: lib.tilesTex("#efe6d2", "#c8b898", 64, 128, 256, [1, 6], 3, 0.05), r: 0.7 });
      for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const z = -d / 2 + 7 + k * 11; solid(g, box(g, 2.4, h, 2.4, col, sx * 21, h / 2, z, 0.1)); box(g, 3.2, 1, 3.2, M("#c9a227", { m: 0.6, r: 0.4 }), sx * 21, 0.5, z, 0.1); }
      // balcony with students along both side walls
      for (const sx of [-1, 1]) { box(g, 6, 0.8, d + 10, M("#6b4226", { r: 0.8 }), sx * 25, 12, 4, 0.05); box(g, 0.4, 2.2, d + 10, M("#c9a227", { m: 0.6, r: 0.4 }), sx * 22.2, 13.4, 4, 0.05);
        const pts = []; for (let k = 0; k < 22; k++) pts.push([sx * (24 + (k % 2) * 1.6), 12.4, -d / 2 + 6 + k * 2.2, sx > 0 ? -Math.PI / 2 : Math.PI / 2]); figures(g, pts, { s: 0.8 }); }
      // chandeliers
      for (const z of [-10, 4, 18]) { const ch = T.group(g, 0, h - 8, z); box(ch, 0.2, 8, 0.2, M("#3a3020"), 0, 4, 0, 0);
        const ringm = T.mesh(new THREE.TorusGeometry(3, 0.25, 8, 24), M("#e2b33c", { m: 0.7, r: 0.3 }), 0, 0, 0); ringm.rotation.x = Math.PI / 2; ch.add(ringm);
        for (let k = 0; k < 8; k++) { const a = k / 8 * 6.283; ch.add(T.mesh(T.cyl(0.15, 0.15, 0.7, 6), M("#fff4d0", { e: "#ffd890", ei: 2 }), Math.cos(a) * 3, 0.5, Math.sin(a) * 3)); glow(ch, "#ffd890", Math.cos(a) * 3, 1.1, Math.sin(a) * 3, 1.6); }
        lamp(g, "#ffd8a0", 60, 0, h - 9, z, 40); }
      // the Awakening crystal: rune dais, armillary rings, floating crystal
      const dais = T.mesh(T.cyl(7, 7.5, 0.8, 40), M("#1b2a5a", { r: 0.4, m: 0.2 }), 0, 0.4, -d / 2 + 12); g.add(dais); solid(g, dais);
      const rune = T.mesh(T.plane(13, 13), new THREE.MeshBasicMaterial({ map: RUNE, color: "#7fd8ff", transparent: true, blending: ADD, depthWrite: false }), 0, 0.85, -d / 2 + 12, { cast: false }); rune.rotation.x = -Math.PI / 2; g.add(rune);
      const arm = T.group(g, 0, 6.5, -d / 2 + 12); const brass = M("#c9a227", { m: 0.8, r: 0.3 });
      const rings = [0, 1, 2].map((k) => { const r = T.mesh(new THREE.TorusGeometry(3.4 - k * 0.5, 0.12, 8, 40), brass, 0, 0, 0); arm.add(r); return r; });
      box(arm, 0.3, 6.5, 0.3, brass, 0, -3.3, 0, 0);
      const crys = T.mesh(new THREE.OctahedronGeometry(1.6, 0), M("#7fd8ff", { e: "#3fb7ff", ei: 1.6, r: 0.1, m: 0.1 }), 0, 0, 0); crys.scale.y = 1.6; arm.add(crys); glow(arm, "#7fd8ff", 0, 0, 0, 9);
      lamp(g, "#7fd8ff", 80, 0, 6.5, -d / 2 + 14, 30);
      T.animate(g, (t) => { rings.forEach((r, k) => { r.rotation.set(t * (0.4 + k * 0.2), t * (0.3 - k * 0.25), k * 0.7); }); crys.rotation.y = t * 0.8; crys.position.y = 0.25 * Math.sin(t * 1.5); rune.rotation.z = t * 0.15; });
      g.updateMatrixWorld(true);
    }
    // CAPITAL OF AUREL (X 4200): white walls, blue roofs, tall towers, a cobbled avenue, airships in the sky
    {
      const g = set("capital", 4200, [120, 120, 60]);
      const ground = T.mesh(T.plane(400, 400), M("#ffffff", { map: lib.noiseTex("#6cb24a", ["#5ca23a", "#7cc25a"], 900, 512, [30, 30], 3), r: 1 }), 0, -0.02, 0, { cast: false }); ground.rotation.x = -Math.PI / 2; g.add(ground);
      const road = T.mesh(T.plane(14, 160), M("#ffffff", { map: lib.tilesTex("#c8c0b0", "#8a8478", 40, 34, 512, [3, 40], 11, 0.12), r: 0.9 }), 0, 0.01, -40, { cast: false }); road.rotation.x = -Math.PI / 2; g.add(road);
      const white = M("#ffffff", { map: lib.tilesTex("#f4f0e8", "#d0c8b8", 120, 56, 512, [3, 3], 14, 0.06), r: 0.85 }), blue = M("#2e5fb0", { r: 0.6, flat: true }), gold = M("#e2b33c", { m: 0.6, r: 0.4 });
      const r = T.rng(42);
      const house = (x, z, w, hh, ry) => { const hg = T.group(g, x, 0, z); hg.rotation.y = ry; box(hg, w, hh, 8, white, 0, hh / 2, 0, 0.1);
        const roof = T.mesh(new THREE.ConeGeometry(w * 0.75, 6, 4), blue, 0, hh + 3, 0); roof.rotation.y = Math.PI / 4; roof.scale.z = 8 / w; hg.add(roof);
        for (let k = 0; k < Math.floor(hh / 5); k++) for (const sx of [-1, 1]) box(hg, 1.4, 2, 0.2, M("#7fb8ff", { e: "#3a6ac0", ei: 0.3 }), sx * w * 0.25, 3 + k * 5, 4.05, 0); solid(g, hg); return hg; };
      for (let k = 0; k < 9; k++) for (const sx of [-1, 1]) house(sx * (16 + r() * 4), 10 - k * 13, 10 + r() * 4, 9 + r() * 8, sx > 0 ? -Math.PI / 2 : Math.PI / 2);
      // the palace with white towers and blue cones at the end of the avenue
      const pal = T.group(g, 0, 0, -150); box(pal, 50, 26, 22, white, 0, 13, 0, 0.3);
      for (const [x, z, hh, rr] of [[-26, 8, 46, 5], [26, 8, 46, 5], [-14, -6, 60, 4], [14, -6, 60, 4], [0, -2, 78, 6]]) {
        pal.add(T.mesh(T.cyl(rr, rr * 1.1, hh, 16), white, x, hh / 2, z)); pal.add(T.mesh(new THREE.ConeGeometry(rr * 1.4, rr * 3, 16), blue, x, hh + rr * 1.5, z));
        box(pal, 0.25, 4, 0.25, M("#5a3a1a"), x, hh + rr * 3 + 1, z, 0); box(pal, 2.6, 1.6, 0.1, M("#ffd23f"), x + 1.4, hh + rr * 3 + 2.2, z, 0); }
      box(pal, 10, 12, 1, M("#6b4226"), 0, 6, 11.2, 0.2); for (let k = 0; k < 6; k++) box(pal, 52, 1, 2, gold, 0, 26.5, 0, 0);
      // airships drifting
      const ships = [];
      for (let k = 0; k < 3; k++) { const sh = T.group(g, -40 + k * 40, 55 + k * 12, -90 - k * 30); const bag = T.mesh(T.sph(1, 18, 12), M(["#e8d8b4", "#ffd23f", "#e8a0a0"][k], { r: 0.7 }), 0, 0, 0); bag.scale.set(10, 4, 4); sh.add(bag);
        for (let q = 0; q < 4; q++) box(sh, 0.15, 0.15, 7.8, M("#6b4226"), -6 + q * 4, 0, 0, 0);
        box(sh, 7, 1.6, 2.4, M("#6b4226", { r: 0.8 }), 0, -5.5, 0, 0.2); for (const sx of [-1, 1]) box(sh, 0.12, 4, 0.12, M("#3a2a1a"), sx * 3, -3.5, 0, 0);
        const fin = T.mesh(new THREE.ConeGeometry(1.6, 3, 3), M("#a3141e"), -10, 0, 0); fin.rotation.z = Math.PI / 2; sh.add(fin); ships.push([sh, k]); }
      T.animate(g, (t) => { for (const [sh, k] of ships) { sh.position.x = -40 + k * 40 + ((t * (2 + k)) % 120) - 60; sh.position.y = 55 + k * 12 + Math.sin(t * 0.6 + k) * 1.2; } });
      lamp(g, "#fff4dc", 0, 0, 20, 0, 10);
      g.updateMatrixWorld(true);
    }
    // GLOWING GLADE (X 4400): night meadow of glowing flowers, giant trees, fireflies, a pool reflecting the moon
    {
      const g = set("glade", 4400, [80, 70, 40]);
      const ground = T.mesh(T.plane(260, 260), M("#ffffff", { map: lib.noiseTex("#1a3a2a", ["#14301f", "#22462f"], 900, 512, [20, 20], 5), r: 1 }), 0, -0.02, 0, { cast: false }); ground.rotation.x = -Math.PI / 2; g.add(ground);
      const r = T.rng(9), petal = ["#ff8fd8", "#7fd8ff", "#ffd23f", "#b07bff", "#9bff6a"];
      for (const c of petal) { const n = 120, im = new THREE.InstancedMesh(new THREE.ConeGeometry(0.35, 0.5, 5), M(c, { e: c, ei: 1.4, r: 0.5 }), n), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
        for (let i = 0; i < n; i++) { let x = (r() - 0.5) * 80, z = -40 + r() * 70; if (Math.abs(x) < 6 && Math.abs(z) < 6) x += x < 0 ? -6 : 6; const k = 0.6 + r() * 0.8; s.set(k, k, k); p.set(x, 0.35 * k, z); q.setFromEuler(new THREE.Euler(Math.PI, r() * 6, 0)); m4.compose(p, q, s); im.setMatrixAt(i, m4); }
        im.instanceMatrix.needsUpdate = true; g.add(im); }
      const bark = M("#3a2a20", { r: 0.95 }), leaf = M("#1f5a3a", { r: 0.9 });
      for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283, R = 38 + r() * 12, x = Math.cos(a) * R, z = Math.sin(a) * R - 10; if (z > 18) continue;
        const tr = T.group(g, x, 0, z); tr.add(T.mesh(T.cyl(1.6, 2.4, 22, 8), bark, 0, 11, 0)); for (let q = 0; q < 3; q++) tr.add(T.mesh(T.sph(7 - q, 10, 8), leaf, (r() - 0.5) * 4, 22 + q * 4, (r() - 0.5) * 4)); }
      const pool = T.mesh(new THREE.CircleGeometry(7, 32), M("#1a3a8a", { e: "#2a5ad8", ei: 0.4, r: 0.05, m: 0.3 }), 10, 0.05, -14, { cast: false }); pool.rotation.x = -Math.PI / 2; g.add(pool);
      const flies = []; for (let k = 0; k < 40; k++) flies.push([glow(g, "#d8ff8a", 0, 0, 0, 0.9), r() * 6.28, (r() - 0.5) * 50, (r() - 0.5) * 40 - 5]);
      T.animate(g, (t) => { for (const [f, ph, x, z] of flies) f.position.set(x + Math.sin(t * 0.5 + ph) * 2, 2 + Math.sin(t * 0.9 + ph * 2) * 1.5, z + Math.cos(t * 0.4 + ph) * 2); });
      lamp(g, "#9fd0ff", 40, 10, 6, -14, 30); lamp(g, "#ff8fd8", 30, -8, 3, 4, 24);
      g.updateMatrixWorld(true);
    }
  });

  // ---------------------------------------------------------------- props (T.EXTRA.props[kind](group, o))
  // bone dragon: a dragon skeleton; o.rise makes the bones fly up from the ground and click together over 2 s
  X.props.bonedragon = (g, o) => {
    const bone = M(o.color || "#e9e2cc", { r: 0.7 }), parts = [], eyeM = M("#111", { e: o.eyes || "#7affd8", ei: 3 });
    const add = (m, x, y, z) => { m.position.set(x, y, z); g.add(m); parts.push([m, m.position.clone(), m.rotation.clone(), parts.length]); return m; };
    for (let k = 0; k < 14; k++) { const v = add(T.mesh(T.box(0.9, 0.9, 0.9), bone, 0, 0, 0), 0, 4 + Math.sin(k * 0.35) * 0.8, 5 - k * 1.1); v.scale.setScalar(1 - k * 0.04); }
    for (let k = 0; k < 6; k++) for (const sx of [-1, 1]) { const rb = add(T.mesh(new THREE.TorusGeometry(1.8 - k * 0.15, 0.12, 6, 16, Math.PI), bone, 0, 0, 0), sx * 0.1, 3.6, 3.5 - k * 1.1); rb.rotation.set(0, sx * Math.PI / 2, Math.PI); }
    for (let k = 0; k < 6; k++) add(T.mesh(T.box(0.7, 0.7, 0.9), bone, 0, 0, 0), 0, 5 + k * 0.9, 5.6 + k * 0.5);
    const skull = add(T.mesh(T.box(2.0, 1.6, 3.0), bone, 0, 0, 0), 0, 10.6, 8.6); const jaw = add(T.mesh(T.box(1.6, 0.4, 2.6), bone, 0, 0, 0), 0, 9.5, 8.9);
    for (const sx of [-1, 1]) { const e = add(T.mesh(T.box(0.4, 0.3, 0.1), eyeM, 0, 0, 0), sx * 0.55, 10.9, 10.1); const hn = add(T.mesh(new THREE.ConeGeometry(0.25, 1.8, 5), bone, 0, 0, 0), sx * 0.7, 11.8, 7.6); hn.rotation.x = -0.8; }
    for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { add(T.mesh(T.box(0.5, 3, 0.5), bone, 0, 0, 0), sx * 1.6, 2.4, sz * 2.2 + 0.4); add(T.mesh(T.box(0.45, 2.4, 0.45), bone, 0, 0, 0), sx * 1.6, 0.9, sz * 2.2 + 0.9); }
    for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const wb = add(T.mesh(T.box(0.3, 0.3, 4 + k * 0.6), bone, 0, 0, 0), sx * (2.4 + k * 1.3), 6.5 + k * 0.5, 2 - k * 0.6); wb.rotation.y = sx * (0.9 - k * 0.15); }
    glow(g, o.eyes || "#7affd8", 0, 10.9, 10.4, 2.2);
    T.animate(g, (t) => {
      const rise = o.rise ? Math.min(1, Math.max(0, (t - (o.riseT ?? 0)) / 2.0)) : 1;
      for (const [m, home, rot, i] of parts) { const k = Math.min(1, Math.max(0, rise * 1.6 - (i % 17) / 17 * 0.6)), e = k * k * (3 - 2 * k);
        const gx = Math.sin(i * 12.9) * 6, gz = Math.cos(i * 7.3) * 6; m.position.set(gx + (home.x - gx) * e, 0.3 + (home.y - 0.3) * e, gz + (home.z - gz) * e);
        m.rotation.set(rot.x + (1 - e) * i, rot.y + (1 - e) * i * 0.7, rot.z); }
      jaw.position.y = 9.5 - (o.roar ? 0.4 * Math.max(0, Math.sin(t * 3)) : 0) * rise; });
  };
  // a hero statue on a plinth (o.who: "rulewright" holds an open book up; "knight" a sword)
  X.props.statue = (g, o) => {
    const st = M(o.color || "#b8b4aa", { r: 0.95 }), base = M("#8a8478", { r: 0.95 }), s = o.big ? 1.8 : 1;
    box(g, 6 * s, 3 * s, 6 * s, base, 0, 1.5 * s, 0, 0.2); box(g, 7 * s, 0.6 * s, 7 * s, base, 0, 3.2 * s, 0, 0.1);
    const b = T.group(g, 0, 3.5 * s, 0); b.scale.setScalar(s * 1.6);
    box(b, 1.6, 2.2, 1.0, st, 0, 3.4, 0, 0.15); box(b, 1.5, 1.9, 0.9, st, 0, 1.2, 0, 0.1); box(b, 1.1, 1.1, 1.1, st, 0, 5.1, 0, 0.2);
    box(b, 2.6, 2.6, 1.4, st, 0, 1.0, -0.1, 0.3);   // robe
    const armL = T.group(b, -1.1, 4.3, 0), armR = T.group(b, 1.1, 4.3, 0); box(armL, 0.55, 2, 0.55, st, 0, -0.9, 0, 0.1); box(armR, 0.55, 2, 0.55, st, 0, -0.9, 0, 0.1);
    if (o.who === "knight") { armR.rotation.x = -0.3; box(armR, 0.2, 3.6, 0.1, st, 0, -2.6, 0.4, 0); }
    else { armL.rotation.set(-2.6, 0, -0.3); armR.rotation.set(-2.6, 0, 0.3); const bk = T.group(b, 0, 7.4, 0.3); box(bk, 1.4, 0.15, 1.0, st, -0.7, 0, 0, 0.03).rotation.z = 0.25; box(bk, 1.4, 0.15, 1.0, st, 0.7, 0, 0, 0.03).rotation.z = -0.25;
      if (o.glow !== false) glow(bk, o.glowColor || "#ffd890", 0, 0.6, 0, 4); }
  };
  // an army: rows of soldiers (o.rows, o.cols, o.spacing, o.color, o.helmet), facing +z unless o.ry
  X.props.army = (g, o) => {
    const rows = o.rows || 12, cols = o.cols || 30, sp = o.spacing || 2.2, pts = [];
    for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) pts.push([(j - cols / 2) * sp + (i % 2) * sp * 0.5, 0, -i * sp, 0]);
    const f = figures(g, pts, { color: o.color || "#8a929e", helmet: o.helmet !== false, s: o.unit || 1 });
    // spears
    const sp2 = new THREE.InstancedMesh(T.box(0.12, 5, 0.12), M("#6b4226"), pts.length), m4 = new THREE.Matrix4();
    pts.forEach(([x, y, z], i) => { m4.makeTranslation(x + 0.6, 2.5, z + 0.2); sp2.setMatrixAt(i, m4); }); sp2.instanceMatrix.needsUpdate = true; g.add(sp2);
    if (o.banner !== false) for (let k = 0; k < 4; k++) { const x = (k - 1.5) * cols * sp / 4; box(g, 0.2, 8, 0.2, M("#3a2a1a"), x, 4, -rows * sp / 2, 0); box(g, 2.6, 3.4, 0.1, M(o.flag || "#a3141e"), x + 1.4, 6.6, -rows * sp / 2, 0); }
  };
  // a wanted / missing poster on a board (o.text: up to 3 lines; o.title "MISSING"; o.glasses draws two round glasses)
  X.props.poster = (g, o) => {
    const c = T.canvas(512, 720), x = c.getContext("2d"); x.fillStyle = "#e8d8b4"; x.fillRect(0, 0, 512, 720); x.strokeStyle = "#6b4a2b"; x.lineWidth = 14; x.strokeRect(10, 10, 492, 700);
    x.fillStyle = "#3a2410"; x.textAlign = "center"; x.font = "900 96px TownDisplay, sans-serif"; x.fillText(o.title || "MISSING", 256, 130);
    if (o.glasses !== false) { x.lineWidth = 16; x.strokeStyle = "#2a1a10"; x.beginPath(); x.arc(170, 330, 80, 0, 7); x.stroke(); x.beginPath(); x.arc(342, 330, 80, 0, 7); x.stroke(); x.beginPath(); x.moveTo(250, 330); x.lineTo(262, 330); x.stroke(); }
    x.font = "900 50px TownDisplay, sans-serif"; (o.text || ["HAVE YOU SEEN", "HER?"]).slice(0, 3).forEach((l, i) => x.fillText(l, 256, 520 + i * 64));
    box(g, 0.4, 6, 0.4, M("#5a3a1a"), 0, 3, -0.1, 0); const p = T.mesh(T.plane(2.6, 3.65), M("#ffffff", { map: T.tex(c), r: 0.9 }), 0, 4.4, 0.12); g.add(p);
  };
  // an airship (o.color)
  X.props.airship = (g, o) => {
    const bag = T.mesh(T.sph(1, 18, 12), M(o.color || "#e8d8b4", { r: 0.7 }), 0, 6, 0); bag.scale.set(10, 4, 4); g.add(bag);
    box(g, 7, 1.6, 2.4, M("#6b4226", { r: 0.8 }), 0, 0.5, 0, 0.2); for (const sx of [-1, 1]) box(g, 0.12, 4, 0.12, M("#3a2a1a"), sx * 3, 2.5, 0, 0);
    const prop = T.mesh(T.box(0.2, 3, 0.4), M("#3a2a1a"), -11, 6, 0); g.add(prop);
    T.animate(g, (t) => { prop.rotation.x = t * 20; g.position.y = (o.y ?? 30) + Math.sin(t * 0.7) * 0.8; });
  };
  // a banner across the scene with text: o.text, o.color, o.w
  X.props.banner = (g, o) => {
    const w = o.w || 14, c = T.canvas(1024, 200), x = c.getContext("2d"); x.fillStyle = o.color || "#5a1c1e"; x.fillRect(0, 0, 1024, 200);
    x.strokeStyle = o.trim || "#e2b33c"; x.lineWidth = 16; x.strokeRect(8, 8, 1008, 184); x.fillStyle = o.ink || "#f3dfae"; x.textAlign = "center"; x.textBaseline = "middle";
    let fs = 110; x.font = `900 ${fs}px TownDisplay, sans-serif`; while (x.measureText(o.text || "").width > 940 && fs > 40) { fs -= 6; x.font = `900 ${fs}px TownDisplay, sans-serif`; }
    x.fillText((o.text || "").toUpperCase(), 512, 104);
    const b = T.mesh(T.plane(w, w * 200 / 1024), M("#ffffff", { map: T.tex(c), r: 0.9, side: THREE.DoubleSide }), 0, o.h || 9, 0); g.add(b);
    for (const sx of [-1, 1]) box(g, 0.3, (o.h || 9) + 1, 0.3, M("#3a2a1a"), sx * (w / 2 + 0.2), ((o.h || 9) + 1) / 2, -0.1, 0);
    T.animate(g, (t) => { b.rotation.x = 0.04 * Math.sin(t * 1.3); });
  };
  // the power crystal of the Awakening on its stand (smaller, for any room)
  X.props.crystal = (g, o) => {
    const brass = M("#c9a227", { m: 0.8, r: 0.3 }); box(g, 2.4, 0.6, 2.4, brass, 0, 0.3, 0, 0.1); box(g, 0.3, 3, 0.3, brass, 0, 1.8, 0, 0);
    const c = T.mesh(new THREE.OctahedronGeometry(0.9, 0), M(o.color || "#7fd8ff", { e: o.color || "#3fb7ff", ei: 1.8, r: 0.1 }), 0, 4.2, 0); c.scale.y = 1.6; g.add(c);
    const rg = T.mesh(new THREE.TorusGeometry(1.7, 0.08, 8, 32), brass, 0, 4.2, 0); g.add(rg); glow(g, o.color || "#7fd8ff", 0, 4.2, 0, 5);
    T.animate(g, (t) => { c.rotation.y = t; rg.rotation.set(t * 0.7, t * 0.4, 0); });
  };

  // ---------------------------------------------------------------- effects (T.EXTRA.fx[type](api)); api = {c, s, f, t, P, on, col, tp(who, part, t), light(pos, col, I, dist)}
  const pool = []; let nP = 0;
  T.onFrame((c, ph) => { if (ph === "pre") { nP = 0; for (const m of pool) m.visible = false; } });
  const flat = (tex, col, P, size, rotZ, op = 1, y = 0.06) => {   // a glowing decal on the ground
    if (nP >= pool.length) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, blending: ADD, depthWrite: false })); m.rotation.order = "YXZ"; m.renderOrder = 4; m.frustumCulled = false; T.scene.add(m); pool.push(m); }
    const m = pool[nP++]; m.visible = true; m.material.map = tex; m.material.color.set(col); m.material.opacity = op; m.position.set(P[0], (P[1] || 0) + y, P[2]); m.rotation.set(-Math.PI / 2, 0, 0); m.rotateZ(rotZ); m.scale.set(size, size, 1); return m;
  };
  const upright = (tex, col, P, size, rotZ, op, face) => { const m = flat(tex, col, P, size, rotZ, op, 0); m.rotation.set(0, 0, 0); if (face) m.quaternion.copy(T.cam.quaternion); m.rotateZ(rotZ); return m; };
  const k01 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / Math.max(1e-4, b - a)));
  // rune circle under the caster, turning; "size", "color"; with "rise": true a second circle floats up around the body
  X.fx.circle = ({ t, f, s, on, col, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.35), Pp = tp(f.on, "feet", t), sz = 7 * (f.size || 1) * (0.6 + 0.4 * k), cc = col || "#7fd8ff";
    flat(RUNE, cc, [Pp[0], 0, Pp[2]], sz, t * 0.6, k); flat(RUNE, "#ffffff", [Pp[0], 0, Pp[2]], sz * 0.55, -t * 0.9, 0.6 * k, 0.08);
    if (f.rise) { const u = (t * 0.5) % 1; flat(RUNE, cc, [Pp[0], u * 4, Pp[2]], sz * (0.7 - 0.2 * u), t, k * (1 - u)); }
    for (let q = 0; q < 10; q++) { const ph = ((t * 0.8 + T.hash(f.seed, q)) % 1), a = T.hash(q, 7) * 6.28; T.FX.sprite("star", [Pp[0] + Math.cos(a) * sz * 0.4, ph * 3, Pp[2] + Math.sin(a) * sz * 0.4], 0.35, k * (1 - ph), 0, cc); }
    light([Pp[0], 1.5, Pp[2]], cc, 30 * k, 16); };
  // ascension: a column of light from the sky with halo rings rising around the character
  X.fx.ascend = ({ t, f, on, col, tp, light, c }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.4), Pp = tp(f.on, "feet", t), cc = col || "#ffd23f";
    if (T.FX.column) T.FX.column(t, [Pp[0], 0, Pp[2]], { color: cc, k, h: 60, r: 0.9 * (f.size || 1), seed: f.seed, op: 0.3 });
    for (let q = 0; q < 3; q++) { const u = ((t - f.t0) * 0.45 + q / 3) % 1; const m = flat(T.FX.ringTex || RUNE, cc, [Pp[0], 1 + u * 14, Pp[2]], (5 + u * 4) * (f.size || 1), 0, k * (1 - u) * 0.9); }
    light([Pp[0], 6, Pp[2]], cc, 45 * k, 30); };
  // a relic glowing between the hands: "kind" book | page | stone | cube, "color"
  X.fx.relic = ({ t, f, on, col, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.4), H = tp(f.on, "hand", t), cc = col || "#ffd23f";
    const P2 = [H[0], H[1] + 0.6 + 0.15 * Math.sin(t * 3), H[2]];
    if (!X._relic) { X._relic = {}; for (const kind of ["book", "page", "stone", "cube"]) { const g = new THREE.Group(); T.scene.add(g); g.visible = false; X._relic[kind] = g;
      if (kind === "book") { box(g, 1.2, 0.25, 1.6, M("#7a1f2a"), -0.62, 0, 0, 0.05).rotation.z = 0.3; box(g, 1.2, 0.25, 1.6, M("#7a1f2a"), 0.62, 0, 0, 0.05).rotation.z = -0.3; box(g, 2.0, 0.12, 1.4, M("#fff4d8", { e: "#ffe0a0", ei: 0.6 }), 0, 0.22, 0, 0.02); }
      else if (kind === "page") { g.add(T.mesh(T.box(1.3, 1.8, 0.04), M("#fff4d8", { e: "#ffe8a0", ei: 0.9 }), 0, 0, 0)); }
      else if (kind === "stone") { const st = T.mesh(new THREE.OctahedronGeometry(0.7, 0), M("#7fd8ff", { e: "#3fb7ff", ei: 1.6 }), 0, 0, 0); st.scale.y = 1.5; g.add(st); }
      else { g.add(T.mesh(T.rbox(1.1, 1.1, 1.1, 0.12, 2), M("#ffd23f", { e: "#ffb000", ei: 1.4, m: 0.4, r: 0.3 }), 0, 0, 0)); } } }
    const g = X._relic[f.kind || "book"] || X._relic.book; g.visible = true; g.position.set(P2[0], P2[1], P2[2]); g.rotation.y = t * 0.8; g.scale.setScalar(0.6 + 0.4 * k);
    T.FX.sprite("glow", P2, 3.4 * k * (0.9 + 0.1 * Math.sin(t * 8)), 0.9, 0, cc); T.FX.twinkle(t, P2, { n: 8, r: 1.3, h: 1.4, size: 0.3, seed: f.seed, op: k, color: cc });
    light(P2, cc, 24 * k * (f.light ?? 1), 12); };
  T.onFrame((c, ph) => { if (ph === "pre" && X._relic) for (const k in X._relic) X._relic[k].visible = false; });
  // Hoodie reads a rule: his glasses flash and the hidden line floats out in golden letters ("text")
  const ruleTexCache = {};
  X.fx.readrule = ({ t, f, on, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.8), F = tp(f.on, "face", t), cc = f.color || "#ffd23f";
    if (t - f.t0 < 0.35) { T.FX.sprite("star", [F[0] - 0.35, F[1] + 0.1, F[2] + 0.5], 0.7 * (1 - (t - f.t0) / 0.35), 1, t * 4, "#ffffff"); T.FX.sprite("star", [F[0] + 0.35, F[1] + 0.1, F[2] + 0.5], 0.7 * (1 - (t - f.t0) / 0.35), 1, -t * 4, "#ffffff"); }
    const key = f.text || "..."; if (!ruleTexCache[key]) { const cv = T.canvas(1024, 160), x = cv.getContext("2d"); let fs = 96; x.font = `italic 900 ${fs}px TownSerif, Georgia, serif`; while (x.measureText(key).width > 960 && fs > 30) { fs -= 4; x.font = `italic 900 ${fs}px TownSerif, Georgia, serif`; } x.textAlign = "center"; x.textBaseline = "middle";
      x.shadowColor = "#ffb000"; x.shadowBlur = 24; x.fillStyle = "#fff1b0"; x.fillText(key, 512, 80); ruleTexCache[key] = T.tex(cv); }
    const fv = new THREE.Vector3(F[0], F[1], F[2]), d = fv.distanceTo(T.cam.position) * 0.6, fh = 2 * d * Math.tan(T.cam.fov * Math.PI / 360), fw = fh * T.cam.aspect;
    const pos = new THREE.Vector3(0, 0.62 - 0.06 * k, 0.5).unproject(T.cam).sub(T.cam.position).normalize().multiplyScalar(d).add(T.cam.position);
    const w = fw * 0.9 * (f.size || 1), m = upright(ruleTexCache[key], cc, [pos.x, pos.y, pos.z], w, 0, Math.min(1, k * 2), true);
    const n = Math.max(1, Math.round(key.length * k)); m.scale.set(w, w * 160 / 1024, 1); m.material.depthTest = false; m.renderOrder = 20;
    light([F[0], F[1] + 2, F[2]], cc, 6 * k, 6); };
  // earth spikes: rocks burst out of the ground in a line from "on" toward "to" (or around "on")
  X.fx.rocks = ({ t, f, on, s, tp, c }) => { if (t < f.t0) return; const A0 = tp(f.on, "feet", f.t0), B0 = f.to ? tp(f.to, "feet", f.t0) : [A0[0], 0, A0[2] + 8], n = 9;
    if (!X._rocks) { X._rocks = []; const rm = M("#7a6a58", { r: 0.95, flat: true }), lava = M("#3a2a20", { e: "#ff5a1f", ei: 1.4, flat: true });
      for (let i = 0; i < 24; i++) { const m = T.mesh(new THREE.ConeGeometry(0.9, 3, 5), i % 3 ? rm : lava, 0, 0, 0); m.visible = false; T.scene.add(m); X._rocks.push(m); } }
    const dt = t - f.t0, life = f.dur || 1.6; if (dt > life + 0.6) return;
    for (let i = 0; i < n; i++) { const u = (i + 1) / n, d = dt - u * 0.35; const m = X._rocks[(i + (f.seed || 0) * n) % 24]; if (d < 0) continue; m.visible = true;
      const up = Math.min(1, d / 0.12), down = Math.max(0, (dt - life) / 0.6), hgt = (2 + 2.5 * T.hash(i, f.seed)) * (f.size || 1);
      m.position.set(A0[0] + (B0[0] - A0[0]) * u + (T.hash(i, 3) - 0.5) * 1.6, -hgt / 2 + hgt * up * (1 - down) * 0.95, A0[2] + (B0[2] - A0[2]) * u + (T.hash(i, 5) - 0.5) * 1.6);
      m.scale.set(1, hgt / 3, 1); m.rotation.set((T.hash(i, 7) - 0.5) * 0.5, i, (T.hash(i, 9) - 0.5) * 0.5);
      if (d < 0.1) T.FX.burst(t, f.t0 + u * 0.35, [m.position.x, 0.5, m.position.z], { tex: "puff", n: 4, speed: 3, up: 2, life: 0.6, size: 1.4, seed: i, color: "#c8b898" }); }
    if (dt < 0.4) c.shake && c.shake(0.15); };
  T.onFrame((c, ph) => { if (ph === "pre" && X._rocks) for (const m of X._rocks) m.visible = false; });
  // dark orb: a black sphere with a purple rim and crackling purple lightning, growing over "on"'s hand (or at "at")
  X.fx.darkorb = ({ t, f, on, tp, light, c }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.8), H = tp(f.on, f.part || "above", t), cc = col0(f.color, "#9b5cff");
    const P2 = [H[0], H[1] + 1.2 * (f.size || 1) * k, H[2]], r = 1.1 * (f.size || 1) * k;
    if (!X._orb) { X._orb = T.mesh(T.sph(1, 24, 16), new THREE.MeshBasicMaterial({ color: "#05020a" }), 0, 0, 0); X._orb.renderOrder = 3; T.scene.add(X._orb); }
    X._orb.visible = true; X._orb.position.set(P2[0], P2[1], P2[2]); X._orb.scale.setScalar(r);
    T.FX.sprite("glow", P2, r * 3.2, 0.9, 0, cc); T.FX.sprite("glow", P2, r * 2.2, 0.6, 0, "#ff4dff");
    if (T.FX.bolt) for (let q = 0; q < 3; q++) { const a = Math.floor(t * 10) * 1.7 + q * 2.1; T.FX.bolt(t, [P2[0] + Math.cos(a) * r, P2[1] + Math.sin(a * 1.3) * r, P2[2] + Math.sin(a) * r], [P2[0] + Math.cos(a) * r * 2.4, P2[1] + Math.sin(a * 1.3) * r * 2.2, P2[2] + Math.sin(a) * r * 2.4], { color: cc, n: 5, jit: 0.5, branches: 0, w: 0.3 }); }
    light(P2, cc, 18 * k, 14); c.post({ bloom: 1.0 }); };
  const col0 = (a, b) => a || b;
  T.onFrame((c, ph) => { if (ph === "pre" && X._orb) X._orb.visible = false; });
  // breath of fire (or "color" for green poison / ice): a cone of fire from a creature's mouth ("on": "prop:<id>") or a character, toward "to"
  X.fx.breath = ({ t, f, on, tp, light, c }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.25), A0 = tp(f.on, f.part || "mouth", t), B0 = f.to ? tp(f.to, "body", t) : [A0[0], 0.5, A0[2] + 14], cc = f.color || "#ff7a1a";
    const d = [B0[0] - A0[0], B0[1] - A0[1], B0[2] - A0[2]];
    for (let q = 0; q < 26; q++) { const u = ((t * 2.2 + T.hash(q, f.seed)) % 1) * k, sp = 0.4 + u * 3.2 * (f.size || 1);
      T.FX.sprite("fire", [A0[0] + d[0] * u + (T.hash(q, 3) - 0.5) * sp, A0[1] + d[1] * u + (T.hash(q, 5) - 0.5) * sp, A0[2] + d[2] * u + (T.hash(q, 7) - 0.5) * sp], (1 + u * 4) * (f.size || 1), (1 - u * 0.6), q, cc); }
    if (T.FX.beam) T.FX.beam(t, A0, [A0[0] + d[0] * k, A0[1] + d[1] * k, A0[2] + d[2] * k], { color: cc, size: 0.6 * (f.size || 1), op: 0.7 });
    light([A0[0] + d[0] * 0.5, A0[1] + d[1] * 0.5, A0[2] + d[2] * 0.5], cc, 90 * k, 40); c.shake && c.shake(0.05); };
  // a dropped object: "item" hat | bread | book | cup falls from "on"'s hand and bounces
  X.fx.drop = ({ t, f, on, tp }) => { if (t < f.t0 || t > f.t0 + 2.5) return; const H = tp(f.on, "hand", f.t0), dt = t - f.t0;
    if (!X._drop) { X._drop = {}; const mk = (kind, m) => { m.visible = false; T.scene.add(m); X._drop[kind] = m; };
      mk("hat", (() => { const g = new THREE.Group(); g.add(T.mesh(T.cyl(0.7, 0.7, 0.08, 16), M("#2a2a3a"), 0, 0, 0)); g.add(T.mesh(T.cyl(0.45, 0.45, 0.6, 16), M("#2a2a3a"), 0, 0.3, 0)); return g; })());
      mk("bread", T.mesh(T.sph(0.45, 10, 8), M("#c98a3a", { r: 0.8 }), 0, 0, 0)); mk("book", T.mesh(T.box(0.8, 0.2, 1.0), M("#7a1f2a"), 0, 0, 0)); mk("cup", T.mesh(T.cyl(0.25, 0.2, 0.45, 10), M("#e8e8e8"), 0, 0, 0)); }
    const m = X._drop[f.item || "bread"] || X._drop.bread; m.visible = true; const g = 18, y0 = H[1]; let y, tt = dt; const tHit = Math.sqrt(2 * y0 / g);
    if (tt < tHit) y = y0 - 0.5 * g * tt * tt; else { const v = g * tHit * 0.35, t2 = tt - tHit; y = Math.max(0.2, v * t2 - 0.5 * g * t2 * t2) + 0.2; }
    m.position.set(H[0] + dt * 0.6, y, H[2] + dt * 0.4); m.rotation.set(dt * 6, dt * 3, 0); };
  T.onFrame((c, ph) => { if (ph === "pre" && X._drop) for (const k in X._drop) X._drop[k].visible = false; });
  // shock: anime speed lines + quick white flash + camera kick, for a comic or dramatic reaction (no colour inversion)
  X.fx.shock = ({ t, f, s, tp, c }) => { const dt = t - f.t0; if (dt < 0 || dt > (f.dur || 0.7)) return; const B0 = f.on ? tp(f.on, "face", t) : null;
    if (B0) { const v = new THREE.Vector3(B0[0], B0[1], B0[2]).project(T.cam); T.post.uniforms.impactPos.value.set(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5); } else T.post.uniforms.impactPos.value.set(0.5, 0.6);
    T.post.uniforms.impactMode.value = 4; c.post({ impact: 1 - dt / (f.dur || 0.7), flash: dt < 0.08 ? 0.22 : 0 }); c.shake && c.shake(0.18 * (1 - dt / (f.dur || 0.7))); };
  // ambient air for a whole shot: "kind" embers | petals | fireflies | sparkles | snow | ash around the camera's view
  X.fx.air = ({ t, f, s }) => { const kind = f.kind || "embers", n = f.n || 46, cp = T.cam.position, fw = new THREE.Vector3(); T.cam.getWorldDirection(fw);
    const spec = { embers: ["glow", "#ff8a2a", 0.35, 1.2, 0.8], petals: ["heart", "#ff9fc8", 0.35, -0.6, 0.6], fireflies: ["glow", "#d8ff8a", 0.45, 0.2, 0.6], sparkles: ["star", "#fff1b0", 0.35, 0.3, 0.4], snow: ["glow", "#ffffff", 0.25, -1.0, 0.3], ash: ["puff", "#8a8a8a", 0.3, -0.4, 0.5] }[kind] || ["glow", "#ff8a2a", 0.35, 1, 0.8];
    for (let q = 0; q < n; q++) { const h1 = T.hash(q, 11), h2 = T.hash(q, 23), h3 = T.hash(q, 37), D = 4 + h1 * 22;
      const C = [cp.x + fw.x * D, cp.y + fw.y * D, cp.z + fw.z * D], span = D * 0.8, ph = ((t * 0.08 * (0.5 + h2) + h3) % 1);
      const y = C[1] + (ph - 0.5) * span * Math.sign(spec[3] || 1) * 1.4;
      T.FX.sprite(spec[0], [C[0] + (h2 - 0.5) * span + Math.sin(t * spec[4] + q) * 0.8, y, C[2] + (h3 - 0.5) * span], spec[2] * (0.6 + h1), 0.85 * Math.sin(Math.PI * ph) * (f.op ?? 1), t * (q % 3), f.color || spec[1]); } };
  X.FX_TYPES = Object.keys(X.fx);

  // ---------------------------------------------------------------- on-screen titles (shot "hud": [...]) drawn over the film
  // { "type": "counter", "at": "word", "from": 0, "to": 1340, "label": "MAGIC POWER", "title": "RANK F", "color": "#ffd23f" }
  // { "type": "spell", "at": "word", "text": "Ignis... surge!" }           golden serif letters that light up one by one
  // { "type": "versus", "left": "HOODIE (F)", "right": "ROOK (B)" }        duel board on top
  // { "type": "chapter", "text": "THREE WEEKS EARLIER" }                  cold-open / time-jump card
  // { "type": "end", "title": "PART 2", "sub": "THE PIGEON" }             end card ("TO BE CONTINUED")
  let hud = null;
  T.hud = { items: [] };
  function hudSetup() {
    const cv = T.canvas(1080, 1920), tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace || tex.colorSpace;
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false });
    const sc = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); q.frustumCulled = false; sc.add(q);
    hud = { cv, x: cv.getContext("2d"), tex, sc };
  }
  const ease = (k) => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);
  function glowText(x, text, X0, Y0, size, fill, glowC, font = "TownDisplay, sans-serif", weight = "900", op = 1) {
    x.save(); x.globalAlpha = op; x.font = `${weight} ${size}px ${font}`; x.textAlign = "center"; x.textBaseline = "middle";
    x.shadowColor = glowC; x.shadowBlur = size * 0.45; x.lineWidth = size * 0.1; x.strokeStyle = "rgba(40,20,0,0.9)"; x.strokeText(text, X0, Y0); x.fillStyle = fill; x.fillText(text, X0, Y0); x.shadowBlur = size * 0.2; x.fillText(text, X0, Y0); x.restore();
  }
  function fmt(n) { return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  T.hudDraw = (time) => {
    const items = T.hud.items.filter((h) => time >= h.t0 && time < h.t1);
    if (!items.length) return false;
    if (!hud) hudSetup(); const x = hud.x; x.clearRect(0, 0, 1080, 1920);
    for (const h of items) { const dt = time - h.t0, life = h.t1 - h.t0, out = 1 - ease((time - (h.t1 - 0.25)) / 0.25), inn = ease(dt / 0.3), op = Math.min(inn, out);
      if (h.type === "counter") { const k = ease(dt / (h.dur || 1.6)), v = (h.from || 0) + ((h.to || 0) - (h.from || 0)) * k, pop = 1 + 0.25 * Math.max(0, 1 - Math.abs(dt - (h.dur || 1.6)) * 5);
        if (h.title) glowText(x, h.title, 540, 150, 70, "#ffe9a0", h.color || "#ffb000", undefined, "900", op);
        glowText(x, fmt(v), 540, 265, 150 * pop, "#ffffff", h.color || "#ff9a1a", undefined, "900", op);
        if (h.label) glowText(x, h.label, 540, 365, 42, "#ffe8c0", "#000000", undefined, "900", op); }
      else if (h.type === "spell") { const txt = h.text || "", n = Math.min(txt.length, Math.floor(dt / Math.max(0.04, (h.dur || 1.0) / Math.max(1, txt.length)))), show = txt.slice(0, n + 1);
        x.save(); x.font = `italic 900 ${h.size || 96}px TownSerif, Georgia, serif`; const wFull = x.measureText(txt).width; x.restore();
        x.save(); x.font = `italic 900 ${h.size || 96}px TownSerif, Georgia, serif`; x.textAlign = "left"; x.textBaseline = "middle"; x.globalAlpha = op;
        const X0 = 540 - wFull / 2, Y0 = h.y || 330; x.shadowColor = h.color || "#ff9a1a"; x.shadowBlur = 40; x.fillStyle = "#ffe9a0"; x.lineWidth = 8; x.strokeStyle = "rgba(60,20,0,0.85)";
        x.strokeText(show, X0, Y0); x.fillText(show, X0, Y0); x.shadowBlur = 12; x.fillText(show, X0, Y0); x.restore(); }
      else if (h.type === "versus") { const k = ease(dt / 0.35); x.save(); x.globalAlpha = op; x.fillStyle = "rgba(14,16,32,0.9)"; x.fillRect(0, 150 - 90 * (1 - k), 1080, 130); x.fillStyle = h.color || "#e2b33c"; x.fillRect(0, 276 - 90 * (1 - k), 1080, 10);
        x.font = "900 62px TownDisplay, sans-serif"; x.textBaseline = "middle"; x.fillStyle = "#ffffff"; x.textAlign = "right"; x.fillText(h.left || "", 470, 216 - 90 * (1 - k)); x.textAlign = "left"; x.fillText(h.right || "", 610, 216 - 90 * (1 - k));
        x.textAlign = "center"; x.fillStyle = h.color || "#e2b33c"; x.font = "900 56px TownDisplay, sans-serif"; x.fillText("VS", 540, 216 - 90 * (1 - k)); x.restore(); }
      else if (h.type === "chapter") { x.save(); x.globalAlpha = op * 0.55; x.fillStyle = "#000"; x.fillRect(0, 0, 1080, 1920); x.restore(); glowText(x, h.text || "", 540, 900, h.size || 86, "#ffffff", "#ffffff", undefined, "900", op); }
      else if (h.type === "end") { x.save(); x.globalAlpha = op * 0.6; x.fillStyle = "#000"; x.fillRect(0, 0, 1080, 1920); x.restore();
        glowText(x, h.top || "TO BE CONTINUED", 540, 820, 66, "#ffffff", "#ffffff", undefined, "900", op);
        glowText(x, h.title || "PART 2", 540, 960, 170 * (1 + 0.15 * Math.max(0, 1 - dt * 4)), "#ffd23f", h.color || "#ff9a00", undefined, "900", op);
        if (h.sub) glowText(x, h.sub, 540, 1090, 84, "#ffd23f", h.color || "#ff9a00", undefined, "900", op); } }
    hud.tex.needsUpdate = true; return true;
  };
  T.hudCanvas = () => { if (!hud) hudSetup(); return hud.cv; };
  T.hudTouch = () => { if (hud) hud.tex.needsUpdate = true; };
  T.hudRender = (time) => { if (!T.hudDraw(time)) return; const R = T.R; R.setRenderTarget(null); const a = R.autoClear; R.autoClear = false; R.render(hud.sc, T.postCam); R.autoClear = a; };
})();

/* Saga extras, batch 2: the mage's attic study, the Royal Library, a night field camp;
   many magic circles at once, shield bubble, wind tornado, glowing ground cracks, mana in the hand, a giant circle in
   the sky; staffs (crook, crystal, bandaged, candy, orb), a sealed door with a magic lock, striped tents, a campfire;
   on-screen letter (recommendation) and PASS/FAIL stamp. */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o), ADD = THREE.AdditiveBlending;
  const box = (p, w, h, d, mat, x, y, z, r = 0.1) => { const m = T.mesh(r > 0 ? T.rbox(w, h, d, r, 2) : T.box(w, h, d), mat, x, y, z); p.add(m); return m; };
  const lamp = (g, color, I, x, y, z, dist = 60) => { const l = new THREE.PointLight(color, I, dist, 1.6); l.position.set(x, y, z); g.add(l); return l; };
  function set(name, Xpos, size) { const g = T.group(T.scene, Xpos, 0, 0); T.reg(g); g.userData.size = size; g.userData.furniture = []; T.WORLD.rooms[name] = g; return g; }
  const solid = (g, o) => { g.updateMatrixWorld(true); g.userData.furniture.push(new THREE.Box3().setFromObject(o)); return o; };
  const k01 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / Math.max(1e-4, b - a)));
  // a detailed magic circle (rings, runes, star, small orbit circles), white on transparent, tinted by the material
  function circleTex(seed) {
    const c = T.canvas(512, 512), x = c.getContext("2d"); x.translate(256, 256); x.strokeStyle = "#fff"; x.fillStyle = "#fff"; x.lineCap = "round";
    const ring = (r, w) => { x.lineWidth = w; x.beginPath(); x.arc(0, 0, r, 0, 7); x.stroke(); };
    ring(244, 8); ring(232, 2); ring(200, 5); ring(120, 3); ring(70, 2);
    x.font = "bold 26px serif"; x.textAlign = "center"; x.textBaseline = "middle"; const G = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ";
    for (let k = 0; k < 28; k++) { x.save(); x.rotate(k / 28 * 6.283); x.fillText(G[(k + seed * 5) % G.length], 0, -216); x.restore(); }
    const n = 5 + (seed % 3); x.lineWidth = 4; x.beginPath(); for (let k = 0; k <= n; k++) { const a = -Math.PI / 2 + k * (n === 6 ? 2 : 2) * Math.PI / n * (n === 5 ? 2 : 1); x[k ? "lineTo" : "moveTo"](Math.cos(a) * 200, Math.sin(a) * 200); } x.stroke();
    for (let k = 0; k < 8; k++) { const a = k / 8 * 6.283; x.lineWidth = 3; x.beginPath(); x.arc(Math.cos(a) * 160, Math.sin(a) * 160, 22, 0, 7); x.stroke(); x.beginPath(); x.moveTo(Math.cos(a) * 120, Math.sin(a) * 120); x.lineTo(Math.cos(a) * 200, Math.sin(a) * 200); x.stroke(); }
    return T.tex(c);
  }
  const CIRC = [0, 1, 2].map(circleTex);
  const crackTex = (() => { const c = T.canvas(512, 512), x = c.getContext("2d"), r = T.rng(7); x.strokeStyle = "#fff"; x.lineCap = "round";
    const br = (px, py, a, len, w, d) => { if (d > 5 || len < 8) return; const nx = px + Math.cos(a) * len, ny = py + Math.sin(a) * len; x.lineWidth = w; x.beginPath(); x.moveTo(px, py); x.lineTo(nx, ny); x.stroke();
      br(nx, ny, a + (r() - 0.5) * 0.9, len * 0.8, w * 0.75, d + 1); if (r() < 0.55) br(nx, ny, a + (r() - 0.5) * 2, len * 0.6, w * 0.6, d + 1); };
    for (let k = 0; k < 9; k++) br(256, 256, k / 9 * 6.283 + r() * 0.4, 50, 7, 0); return T.tex(c); })();
  const pool = []; let nP = 0;
  T.onFrame((c, ph) => { if (ph === "pre") { nP = 0; for (const m of pool) m.visible = false; } });
  const quad = (tex, col, pos, size, op) => {
    if (nP >= pool.length) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, blending: ADD, depthWrite: false, side: THREE.DoubleSide })); m.renderOrder = 5; m.frustumCulled = false; T.scene.add(m); pool.push(m); }
    const m = pool[nP++]; m.visible = true; m.material.map = tex; m.material.color.set(col); m.material.opacity = op; m.position.set(pos[0], pos[1], pos[2]); m.rotation.set(0, 0, 0); m.scale.set(size, size, 1); return m;
  };
  const hexMix = (a, b) => (Math.random() < 0.5 ? a : b);

  // ------------------------------------------------------------------ places
  T.onBoot(() => {
    const lib = T.texLib;
    // MAGE'S STUDY (X 4600): attic room with beams, an arched window, a rune circle painted on the floor, a chalkboard, books, candles, potions
    {
      const w = 26, d = 22, h = 16, g = set("study", 4600, [w, d, h]);
      const fl = T.mesh(T.plane(w, d + 20), M("#ffffff", { map: lib.planksTex("#8a5a32", 512, [3, 4]), r: 0.85 }), 0, 0, 6, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const wallM = M("#efe2c4", { r: 0.9 }), beam = M("#6b4226", { r: 0.85 });
      box(g, w, h, 1, wallM, 0, h / 2, -d / 2, 0); for (const sx of [-1, 1]) box(g, 1, h, d + 20, wallM, sx * w / 2, h / 2, 6, 0);
      for (let k = 0; k < 5; k++) box(g, w, 0.8, 0.8, beam, 0, h - 1, -d / 2 + 2 + k * 6, 0);
      for (const sx of [-1, 1]) { const rf = box(g, 0.8, 0.8, d + 20, beam, sx * 6, h - 0.6, 6, 0); }
      // arched window with sunset / night sky behind
      const win = T.group(g, 0, 7, -d / 2 + 0.6); box(win, 8.4, 0.5, 0.4, beam, 0, -4, 0, 0);
      const glass = T.mesh(T.plane(7.6, 7.6), M("#ffb070", { e: "#ff9a50", ei: 1.0 }), 0, 0, -0.1); win.add(glass);
      win.add(T.mesh(new THREE.CircleGeometry(3.8, 24, 0, Math.PI), M("#ffb070", { e: "#ff9a50", ei: 1.0 }), 0, 3.8, -0.1));
      for (const x of [-1.9, 0, 1.9]) box(win, 0.25, 11, 0.3, beam, x, 1.4, 0, 0); for (const y of [-1.5, 1.5]) box(win, 7.6, 0.25, 0.3, beam, 0, y, 0, 0);
      // rune circle on the floor
      const rc = T.mesh(T.plane(12, 12), new THREE.MeshBasicMaterial({ map: CIRC[0], color: "#f3e6c8", transparent: true, depthWrite: false, opacity: 0.9 }), 0, 0.03, 0, { cast: false }); rc.rotation.x = -Math.PI / 2; g.add(rc);
      // chalkboard on the left wall: circles diagram, one crossed out
      const cb = (() => { const c = T.canvas(512, 320), x = c.getContext("2d"); x.fillStyle = "#23352c"; x.fillRect(0, 0, 512, 320); x.strokeStyle = "#e8e8e0"; x.lineWidth = 4;
        for (let r = 0; r < 4; r++) { const y = 50 + r * 72; x.beginPath(); x.moveTo(40, y); x.lineTo(200, y); x.stroke(); x.beginPath(); x.moveTo(200, y); x.lineTo(185, y - 8); x.moveTo(200, y); x.lineTo(185, y + 8); x.stroke();
          for (let q = 0; q <= r; q++) { x.beginPath(); x.arc(260 + q * 56, y, 22, 0, 7); x.stroke(); x.beginPath(); x.arc(260 + q * 56, y, 10, 0, 7); x.stroke(); } }
        x.strokeStyle = "#ff5a5a"; x.lineWidth = 9; x.beginPath(); x.moveTo(40, 24); x.lineTo(200, 80); x.moveTo(40, 80); x.lineTo(200, 24); x.stroke(); return T.tex(c); })();
      const board = T.group(g, -w / 2 + 0.7, 5.5, -2); board.rotation.y = Math.PI / 2; box(board, 9, 5.8, 0.3, beam, 0, 0, -0.1, 0.05); board.add(T.mesh(T.plane(8.4, 5.2), M("#ffffff", { map: cb, r: 0.95 }), 0, 0, 0.08));
      // bookshelves and desk
      for (const z of [-7, 2]) { const sh = T.group(g, w / 2 - 1.4, 0, z); box(sh, 2.4, 9, 6, beam, 0, 4.5, 0, 0.05); solid(g, sh);
        const r = T.rng(z + 20); for (let row = 0; row < 4; row++) for (let k = 0; k < 9; k++) box(sh, 1.8, 1.4 + r() * 0.4, 0.5, M(["#7a1f2a", "#2e5fb0", "#2e7d32", "#c9a227", "#5a3a8a"][(k + row) % 5], { r: 0.8 }), -0.2, 1.2 + row * 2.1, -2.4 + k * 0.6, 0); }
      const desk = T.group(g, -6, 0, -7); box(desk, 6, 0.5, 3, beam, 0, 3, 0, 0.05); for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(desk, 0.4, 3, 0.4, beam, sx * 2.6, 1.5, sz * 1.2, 0); solid(g, desk);
      for (let k = 0; k < 4; k++) { const c = ["#7fd8ff", "#ff8fd8", "#9bff6a", "#ffd23f"][k]; desk.add(T.mesh(T.cyl(0.35, 0.45, 0.9, 10), M(c, { e: c, ei: 0.8, t: 1, op: 0.85 }), -2 + k * 0.9, 3.7, 0.4)); }
      box(desk, 1.6, 0.4, 2.2, M("#7a1f2a"), 1.6, 3.45, 0, 0.04);
      for (const [x, z] of [[-8.5, -7.5], [3, -10], [10, 5], [-10, 6]]) { g.add(T.mesh(T.cyl(0.18, 0.18, 1.1, 8), M("#fff4d0", { e: "#ffd890", ei: 1.6 }), x, 3.9, z)); lamp(g, "#ffb060", 10, x, 4.8, z, 14); }
      lamp(g, "#ffb070", 30, 0, 8, -d / 2 + 3, 30);
      g.updateMatrixWorld(true);
    }
    // ROYAL LIBRARY (X 4800): white and blue hall, gold trims, a compass star on the floor, blue banners, tall shelves, the sealed door
    {
      const w = 50, d = 46, h = 30, g = set("royallib", 4800, [w, d, h]);
      const ftex = (() => { const c = T.canvas(1024, 1024), x = c.getContext("2d"); x.fillStyle = "#f4ecd8"; x.fillRect(0, 0, 1024, 1024); x.translate(512, 512);
        x.fillStyle = "#1b3f8e"; for (let k = 0; k < 16; k++) { x.save(); x.rotate(k / 16 * 6.283); x.beginPath(); x.moveTo(0, -(k % 2 ? 300 : 470)); x.lineTo(34, -80); x.lineTo(-34, -80); x.fill(); x.restore(); }
        x.strokeStyle = "#e2b33c"; x.lineWidth = 14; x.beginPath(); x.arc(0, 0, 480, 0, 7); x.stroke(); x.beginPath(); x.arc(0, 0, 120, 0, 7); x.stroke(); x.fillStyle = "#e2b33c"; x.beginPath(); x.arc(0, 0, 50, 0, 7); x.fill(); return T.tex(c); })();
      const fl = T.mesh(T.plane(w, d + 26), M("#ffffff", { map: lib.tilesTex("#f4ecd8", "#d8c8a8", 96, 96, 512, [6, 8], 3, 0.04), r: 0.4 }), 0, 0, 12, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const star = T.mesh(T.plane(22, 22), M("#ffffff", { map: ftex, r: 0.4 }), 0, 0.02, 4, { cast: false }); star.rotation.x = -Math.PI / 2; g.add(star);
      const white = M("#f7f1e2", { r: 0.7 }), blue = M("#1b3f8e", { r: 0.7 }), gold = M("#e2b33c", { m: 0.6, r: 0.35 });
      box(g, w, h, 1, white, 0, h / 2, -d / 2, 0); for (const sx of [-1, 1]) box(g, 1, h, d + 26, white, sx * w / 2, h / 2, 12, 0);
      box(g, w, 1.2, 1.4, gold, 0, h - 3, -d / 2 + 0.8, 0.1);
      // tall shelves along the side walls with a gold rail
      for (const sx of [-1, 1]) { const sh = T.group(g, sx * (w / 2 - 1.6), 0, 6); box(sh, 3, 22, d + 6, M("#6b4226", { r: 0.8 }), 0, 11, 0, 0.05); solid(g, sh);
        const r = T.rng(sx + 5); for (let row = 0; row < 7; row++) for (let k = 0; k < 22; k++) box(sh, 0.6, 2.2 + r() * 0.6, 1.9, M(["#7a1f2a", "#1b3f8e", "#2e7d32", "#c9a227", "#5a3a8a", "#e8d8b4"][(k * 3 + row) % 6], { r: 0.8 }), -sx * 1.3, 1.6 + row * 3, -d / 2 + 1.8 + k * 2.1, 0);
        box(g, 0.25, 0.25, d + 6, gold, sx * (w / 2 - 3.4), 8, 6, 0); }
      // blue banners with a gold emblem
      const bTex = (() => { const c = T.canvas(128, 384), x = c.getContext("2d"); x.fillStyle = "#1b3f8e"; x.fillRect(0, 0, 128, 384); x.fillStyle = "#e2b33c"; x.fillRect(0, 0, 128, 14);
        x.strokeStyle = "#e2b33c"; x.lineWidth = 8; x.beginPath(); x.arc(64, 130, 34, 0, 7); x.stroke(); x.beginPath(); x.moveTo(64, 90); x.lineTo(64, 240); x.stroke(); x.beginPath(); x.moveTo(30, 384); x.lineTo(64, 330); x.lineTo(98, 384); x.fillStyle = "#f7f1e2"; x.fill(); return T.tex(c); })();
      for (const x of [-15, -8, 8, 15]) g.add(T.mesh(T.plane(3, 9), M("#ffffff", { map: bTex, r: 0.8, side: THREE.DoubleSide }), x, 17, -d / 2 + 0.7));
      // the sealed door at the back
      X.props.sealdoor(T.group(g, 0, 0, -d / 2 + 0.6), { sign: false });
      for (const z of [-8, 10]) { const ch = T.group(g, 0, h - 7, z); const rg = T.mesh(new THREE.TorusGeometry(3.5, 0.25, 8, 28), gold, 0, 0, 0); rg.rotation.x = Math.PI / 2; ch.add(rg);
        for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283; ch.add(T.mesh(T.cyl(0.15, 0.15, 0.7, 6), M("#fff4d0", { e: "#ffd890", ei: 2 }), Math.cos(a) * 3.5, 0.5, Math.sin(a) * 3.5)); } lamp(g, "#fff0d0", 50, 0, h - 8, z, 40); }
      // crystal pedestals
      for (const sx of [-1, 1]) X.props.crystal(T.group(g, sx * 9, 0, -12), { color: "#7fd8ff" });
      g.updateMatrixWorld(true);
    }
    // FIELD CAMP (X 5000): night clearing in the forest, blue-and-white striped tents, a campfire with logs, banners on poles, the moon
    {
      const g = set("camp", 5000, [90, 80, 40]);
      const ground = T.mesh(T.plane(300, 300), M("#ffffff", { map: lib.noiseTex("#6a4a30", ["#5a3e28", "#7a5a3a", "#4a6a30"], 900, 512, [24, 24], 5), r: 1 }), 0, -0.02, 0, { cast: false }); ground.rotation.x = -Math.PI / 2; g.add(ground);
      const r = T.rng(31), bark = M("#3a2a20", { r: 0.95 }), leaf = M("#1f4a2a", { r: 0.9 });
      for (let k = 0; k < 26; k++) { const a = r() * 6.283, R = 34 + r() * 30, x = Math.cos(a) * R, z = Math.sin(a) * R - 6; if (z > 22) continue;
        const tr = T.group(g, x, 0, z); tr.add(T.mesh(T.cyl(0.9, 1.3, 14, 7), bark, 0, 7, 0)); for (let q = 0; q < 4; q++) tr.add(T.mesh(new THREE.ConeGeometry(6 - q * 1.2, 6, 8), leaf, 0, 11 + q * 3.5, 0)); }
      for (const [x, z, s, ry] of [[-14, -14, 1.2, 0.4], [12, -16, 1.4, -0.3], [-22, 2, 1, 1.2], [24, 0, 1.1, -1.1], [0, -26, 1.6, 0]]) X.props.tent(T.group(g, x, 0, z), { s, ry });
      X.props.campfire(T.group(g, 0, 0, -2), {});
      for (const [x, z] of [[-18, -6], [18, -8]]) { box(g, 0.3, 10, 0.3, M("#3a2a20"), x, 5, z, 0); g.add(T.mesh(T.plane(2.4, 5), M("#1b3f8e", { r: 0.8, side: THREE.DoubleSide }), x + 1.3, 7.4, z)); }
      g.updateMatrixWorld(true);
    }
  });
  T.SKIES.camp = { sat: 1.2, top: "#030818", mid: "#0c1a44", bot: "#1c2c5c", fog: "#0e1a3a", fogN: 50, fogF: 300, hemi: ["#9fb4ff", "#1a1410", 0.6], sun: ["#c8d4ff", 1.1], sunDir: [-0.3, 0.8, 0.4], fill: 0.4, exp: 1.12, stars: 1, moon: 1, win: 0, lamps: 0, clouds: 0 };
  T.SKIES.study = { sat: 1.2, top: "#3a1a40", mid: "#c8603a", bot: "#ffb070", fog: "#5a3020", fogN: 60, fogF: 300, hemi: ["#ffd8b0", "#3a2418", 0.9], sun: ["#ffb070", 1.6], sunDir: [0.2, 0.5, 0.8], fill: 0.45, exp: 1.08, stars: 0, moon: 0, win: 1, lamps: 0, clouds: 0 };
  T.SKIES.royallib = { sat: 1.15, top: "#5a8ad8", mid: "#b8d4ff", bot: "#f0f4ff", fog: "#f0ecdf", fogN: 120, fogF: 520, hemi: ["#fffaf0", "#6a6050", 1.15], sun: ["#fff4e0", 2.2], sunDir: [0.3, 0.9, 0.4], fill: 0.5, exp: 1.08, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 0 };

  // ------------------------------------------------------------------ props
  // a staff to hold ("hold": "me"): o.style crook | crystal | bandaged | candy | orb; o.color = the crystal/orb colour
  X.props.staff = (g, o) => {
    const s = T.group(g, 0, -1.6, 0), wood = M(o.wood || "#7a5230", { r: 0.8 }), L = 6.4, cc = o.color || "#7fd8ff", st = o.style || "crook";
    if (st === "candy") { for (let k = 0; k < 16; k++) box(s, 0.32, L / 16, 0.32, M(k % 2 ? "#ffffff" : "#e23b3b"), 0, k * L / 16 + L / 32, 0, 0); }
    else if (st === "bandaged") { box(s, 0.3, L, 0.3, wood, 0, L / 2, 0, 0.05); for (let k = 0; k < 10; k++) { const b = box(s, 0.42, 0.28, 0.42, M("#f2ecdc", { r: 0.9 }), 0, 0.5 + k * 0.55, 0, 0.04); b.rotation.z = 0.15 * (k % 2 ? 1 : -1); } }
    else box(s, 0.3, L, 0.3, wood, 0, L / 2, 0, 0.05);
    if (st === "crook" || st === "bandaged") { const hook = T.mesh(new THREE.TorusGeometry(0.7, 0.15, 8, 16, Math.PI * 1.3), wood, 0.7, L + 0.1, 0); hook.rotation.z = Math.PI * 0.05; s.add(hook); }
    if (st === "crystal" || st === "crook") { const cr = T.mesh(new THREE.OctahedronGeometry(st === "crystal" ? 0.8 : 0.45, 0), M(cc, { e: cc, ei: 1.6, r: 0.1 }), st === "crook" ? 1.4 : 0, st === "crook" ? L - 0.4 : L + 1.2, 0); cr.scale.y = 1.6; s.add(cr);
      if (st === "crystal") for (const sx of [-1, 1]) { const p = box(s, 0.14, 1.2, 0.14, M("#e2b33c", { m: 0.6, r: 0.3 }), sx * 0.45, L + 0.4, 0, 0); p.rotation.z = -sx * 0.4; }
      T.animate(g, (t) => { cr.rotation.y = t * 1.2; }); }
    if (st === "orb") { box(s, 0.8, 0.25, 0.8, M("#e2b33c", { m: 0.6, r: 0.3 }), 0, L, 0, 0.05); s.add(T.mesh(T.sph(0.55, 16, 12), M(cc, { e: cc, ei: 1.8, r: 0.1 }), 0, L + 0.6, 0)); }
  };
  // wizard's pointed hat as a prop (to drop, to hold, on a table): o.color
  X.props.wizardhat = (g, o) => { g.add(T.mesh(T.cyl(1.4, 1.4, 0.12, 20), M(o.color || "#2e3f8e"), 0, 0.06, 0)); const c = T.mesh(new THREE.ConeGeometry(0.9, 2.6, 16), M(o.color || "#2e3f8e"), 0, 1.4, 0); c.rotation.z = 0.15; g.add(c); g.add(T.mesh(T.sph(0.18, 8, 6), M("#ffd23f", { e: "#ffd23f", ei: 1 }), 0.25, 2.65, 0)); };
  // the sealed door: double door with a glowing magic circle and a padlock; o.sign adds "OFFICIAL ROYAL MAGES ONLY"
  X.props.sealdoor = (g, o) => {
    const gold = M("#e2b33c", { m: 0.6, r: 0.35 }), dm = M("#1b3f8e", { r: 0.6 }), W2 = 12, H2 = 16;
    box(g, W2 + 2, H2 + 1, 1, M("#f7f1e2", { r: 0.7 }), 0, (H2 + 1) / 2, -0.4, 0.1); for (const sx of [-1, 1]) box(g, W2 / 2 - 0.15, H2, 0.5, dm, sx * W2 / 4, H2 / 2, 0, 0.05);
    g.add(T.mesh(new THREE.CircleGeometry(W2 / 2, 24, 0, Math.PI), dm, 0, H2, 0.01)); box(g, 0.3, H2, 0.6, gold, 0, H2 / 2, 0.1, 0);
    const lt = (() => { const c = T.canvas(512, 128), x = c.getContext("2d"); x.fillStyle = "#1b3f8e"; x.fillRect(0, 0, 512, 128); x.strokeStyle = "#e2b33c"; x.lineWidth = 8; x.strokeRect(6, 6, 500, 116);
      x.fillStyle = "#f3dfae"; x.font = "900 64px TownSerif, Georgia, serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(o.title || "ROYAL LIBRARY", 256, 68); return T.tex(c); })();
    g.add(T.mesh(T.plane(9, 2.25), M("#ffffff", { map: lt, r: 0.6 }), 0, H2 + 3.3, 0.1));
    const seal = T.mesh(T.plane(9, 9), new THREE.MeshBasicMaterial({ map: CIRC[1], color: o.color || "#8fd8ff", transparent: true, blending: ADD, depthWrite: false }), 0, H2 * 0.55, 0.35); g.add(seal);
    const lock = T.group(g, 0, H2 * 0.45, 0.5); box(lock, 1.2, 1.1, 0.4, M("#c9c9d6", { m: 0.9, r: 0.3 }), 0, 0, 0, 0.1); const sh = T.mesh(new THREE.TorusGeometry(0.4, 0.12, 8, 16, Math.PI), M("#c9c9d6", { m: 0.9, r: 0.3 }), 0, 0.55, 0); lock.add(sh);
    T.animate(g, (t) => { seal.rotation.z = t * 0.25; seal.material.opacity = 0.75 + 0.25 * Math.sin(t * 2); });
    if (o.sign !== false && T.EXTRA.props.banner) { /* use the kit sign prop if wanted */ }
  };
  // a striped tent: o.colors [a, b], o.s, o.ry
  X.props.tent = (g, o) => {
    const s = o.s || 1, [ca, cb] = o.colors || ["#2e5fb0", "#f4efe2"], t = T.group(g, 0, 0, 0); t.scale.setScalar(s); t.rotation.y = o.ry || 0;
    for (let k = 0; k < 12; k++) { const seg = T.mesh(new THREE.ConeGeometry(4, 5, 12, 1, true, k / 12 * 6.283, 6.283 / 12), M(k % 2 ? ca : cb, { r: 0.85, side: THREE.DoubleSide }), 0, 6.5, 0); t.add(seg);
      const wall = T.mesh(new THREE.CylinderGeometry(4, 4, 4, 12, 1, true, k / 12 * 6.283, 6.283 / 12), M(k % 2 ? ca : cb, { r: 0.85, side: THREE.DoubleSide }), 0, 2, 0); t.add(wall); }
    box(t, 2, 3.4, 0.1, M("#1a1410"), 0, 1.7, 4.02, 0); box(t, 0.15, 2, 0.15, M("#3a2a20"), 0, 9.8, 0, 0); box(t, 1.4, 0.8, 0.05, M(ca), 0.75, 10.4, 0, 0);
  };
  // a campfire with stones and logs, flickering light
  X.props.campfire = (g, o) => {
    const st = M("#8a8478", { r: 0.95, flat: true }); for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283; const s2 = T.mesh(new THREE.DodecahedronGeometry(0.55, 0), st, Math.cos(a) * 1.8, 0.3, Math.sin(a) * 1.8); g.add(s2); }
    for (let k = 0; k < 4; k++) { const l = box(g, 0.45, 0.45, 2.8, M("#5a3a1a"), 0, 0.5, 0, 0.1); l.rotation.y = k * 0.8; l.rotation.x = 0.3; }
    for (const [x, z, ry] of [[-4, 2, 0.3], [4, 1.5, -0.4]]) { const lg = T.mesh(T.cyl(0.6, 0.6, 4, 10), M("#6b4226"), x, 0.6, z); lg.rotation.set(0, ry, Math.PI / 2); g.add(lg); }
    const fl = [0, 1, 2].map((k) => { const m = T.mesh(new THREE.ConeGeometry(0.9 - k * 0.2, 2.4 - k * 0.4, 7), M(["#ff5a1f", "#ff9a2a", "#ffe08a"][k], { e: ["#ff5a1f", "#ff9a2a", "#ffe08a"][k], ei: 2.5 }), 0, 1.4, 0); g.add(m); return m; });
    const L = lamp(g, "#ff9a40", 60, 0, 3, 0, 30);
    T.animate(g, (t) => { fl.forEach((m, k) => { m.scale.y = 1 + 0.18 * Math.sin(t * (9 + k * 3) + k); m.rotation.y = t * (1 + k); }); L.intensity = 55 + 12 * Math.sin(t * 13) * Math.sin(t * 7); });
  };

  // ------------------------------------------------------------------ effects
  // many magic circles at once: "n" circles (1–20) appear one by one in an arc behind and around "on", facing the camera, each with a glowing core
  X.fx.circles = ({ t, f, on, tp, light, c }) => { if (!on) return; const H = tp(f.on, "body", t), n = Math.min(20, f.n || 6), cc = f.color || "#ffd28a", core = f.core || "#8fd8ff";
    const camR = new THREE.Vector3().subVectors(new THREE.Vector3(H[0], H[1], H[2]), T.cam.position).normalize(), right = new THREE.Vector3().crossVectors(camR, new THREE.Vector3(0, 1, 0)).normalize();
    for (let i = 0; i < n; i++) { const k = k01(t, f.t0 + i * (f.every ?? 0.08), f.t0 + i * (f.every ?? 0.08) + 0.25); if (k <= 0) continue;
      const ring = Math.floor(i / 8), a = (i % 8) / 8 * Math.PI * 1.6 - Math.PI * 0.8 + ring * 0.2, R = 3.2 + ring * 2.4, sz = (2.4 - ring * 0.3) * (f.size || 1) * (0.4 + 0.6 * k);
      const P = new THREE.Vector3(H[0], H[1] + 1.2, H[2]).addScaledVector(right, Math.sin(a) * R).add(new THREE.Vector3(0, Math.cos(a) * R * 0.7, 0)).addScaledVector(camR, 1.5 + ring);
      const m = quad(CIRC[i % 3], cc, [P.x, P.y, P.z], sz, k); m.quaternion.copy(T.cam.quaternion); m.rotateZ(t * (i % 2 ? 0.6 : -0.6));
      T.FX.sprite("glow", [P.x, P.y, P.z], sz * 0.55, k, 0, core); T.FX.sprite("star", [P.x, P.y, P.z], sz * 0.25, k * (0.6 + 0.4 * Math.sin(t * 9 + i)), t, "#ffffff"); }
    light([H[0], H[1] + 2, H[2] - 1], core, 30 * (f.light ?? 1), 20); c.post({ bloom: 1.0 }); };
  // shield bubble around "on" with a circle under the feet
  X.fx.shield = ({ t, f, on, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.3), P = tp(f.on, "feet", t), cc = f.color || "#8fd8ff";
    T.FX.dome(t, [P[0], P[1], P[2]], { r: 3.4 * (f.size || 1), k: 0.5 + 0.5 * k, color: cc, op: 1.4 });
    const m = quad(CIRC[2], cc, [P[0], 0.06, P[2]], 7 * (f.size || 1) * k, k); m.rotation.set(-Math.PI / 2, 0, t * 0.5);
    if (t - f.t0 < 0.25) T.FX.sprite("glow", [P[0], 2, P[2]], 10 * (1 - (t - f.t0) / 0.25), 1, 0, "#ffffff"); light([P[0], 2, P[2]], cc, 25 * k, 14); };
  // wind tornado: green spiral ribbons around "on", who rises a little (pair with do "float"); "color"
  X.fx.tornado = ({ t, f, on, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.4), P = tp(f.on, "feet", t), cc = f.color || "#6affc8", Hh = 10 * (f.size || 1);
    for (let hlx = 0; hlx < 2; hlx++) { let prev = null; for (let i = 0; i <= 16; i++) { const u = i / 16, a = t * 6 + u * 12 + hlx * Math.PI, r = (1.2 + u * 3) * (f.size || 1);
      const Q = [P[0] + Math.cos(a) * r, P[1] + u * Hh * k, P[2] + Math.sin(a) * r]; if (prev) T.FX.ribbon(prev, Q, 0.35, cc, t, { op: k * (1 - u * 0.5), flow: 1 }); prev = Q; } }
    const m = quad(CIRC[0], "#ffd28a", [P[0], 0.06, P[2]], 6 * k, k); m.rotation.set(-Math.PI / 2, 0, -t);
    for (let q = 0; q < 8; q++) { const u = ((t * 0.7 + q / 8) % 1), a = t * 5 + q; T.FX.sprite("leaf" in (T.FX.TEX || {}) ? "leaf" : "puff", [P[0] + Math.cos(a) * (1.5 + u * 3), u * Hh, P[2] + Math.sin(a) * (1.5 + u * 3)], 0.5, k * (1 - u), a, cc); }
    light([P[0], 3, P[2]], cc, 30 * k, 16); };
  // glowing cracks spreading on the ground from "on" (power leaking out, a huge spell charging): "color"
  X.fx.cracks = ({ t, f, on, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.6), P = tp(f.on, "feet", t), cc = f.color || "#8fd8ff";
    const m = quad(crackTex, cc, [P[0], 0.05, P[2]], 18 * (f.size || 1) * (0.2 + 0.8 * k), (0.7 + 0.3 * Math.sin(t * 12)) * k); m.rotation.set(-Math.PI / 2, 0, 0.3);
    light([P[0], 1, P[2]], cc, 30 * k, 18); };
  // mana in the hand: a small swirl of glowing sparks and little cubes over the palm (first magic, practice): "color"
  X.fx.mana = ({ t, f, on, tp, light }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 0.4), H = tp(f.on, "hand", t), cc = f.color || "#8fd8ff";
    T.FX.sprite("glow", [H[0], H[1] + 0.4, H[2]], 2.2 * k, 0.9, 0, cc);
    for (let q = 0; q < 14; q++) { const a = t * 3 + q * 0.9, r = 0.4 + 0.5 * T.hash(q, 3), y = ((t * 0.8 + T.hash(q, 5)) % 1);
      T.FX.sprite(q % 3 ? "star" : "glow", [H[0] + Math.cos(a) * r, H[1] + 0.2 + y * 1.6, H[2] + Math.sin(a) * r], 0.28, k * (1 - y), a, q % 2 ? "#ffffff" : cc); }
    light([H[0], H[1] + 0.6, H[2]], cc, 10 * k, 8); };
  // a giant magic circle in the sky above "on" (the final spell); with "beam": true a column of light comes down
  X.fx.skycircle = ({ t, f, on, tp, light, c }) => { if (!on) return; const k = k01(t, f.t0, f.t0 + 1.0), P = tp(f.on, "feet", t), cc = f.color || "#ffd28a", sz = 28 * (f.size || 1) * (0.3 + 0.7 * k);
    for (let q = 0; q < 3; q++) { const m = quad(CIRC[q], q === 1 ? "#8fd8ff" : cc, [P[0], 22 + q * 1.5, P[2]], sz * (1 - q * 0.22), k * 0.9); m.rotation.set(Math.PI / 2, 0, t * (q % 2 ? -0.3 : 0.3)); }
    if (f.beam && T.FX.column) { const kb = k01(t, f.t0 + 1.0, f.t0 + 1.3); if (kb > 0) { T.FX.column(t, [P[0], 0, P[2]], { color: "#ffe9a0", k: kb, h: 24, r: 1.4, op: 0.35, seed: f.seed }); c.post({ flash: t - f.t0 < 1.4 ? 0.3 : 0, bloom: 1.2 }); } }
    light([P[0], 12, P[2]], cc, 60 * k, 50); };
  for (const k of ["circles", "shield", "tornado", "cracks", "mana", "skycircle"]) if (!X.FX_TYPES.includes(k)) X.FX_TYPES.push(k);

  // ------------------------------------------------------------------ on-screen: letter and stamp
  // { "type": "letter", "title": "ROYAL MAGE TRAINING", "sub": "You are recommended" }   parchment letter with crown and wax seal
  // { "type": "stamp", "text": "PASS", "color": "#2ec27e" }                                big stamp slammed on screen
  const prevDraw = T.hudDraw;
  T.hudDraw = (time) => {
    const extra = T.hud.items.filter((h) => (h.type === "letter" || h.type === "stamp") && time >= h.t0 && time < h.t1);
    const drew = prevDraw(time); if (!extra.length) return drew;
    const cv = T.hudCanvas(), x = cv.getContext("2d"); if (!drew) x.clearRect(0, 0, 1080, 1920);
    for (const h of extra) { const dt = time - h.t0, inn = Math.min(1, dt / 0.35), out = Math.min(1, (h.t1 - time) / 0.25), op = Math.min(inn, out);
      if (h.type === "letter") { const y = 1920 * (1 - (1 - Math.pow(1 - inn, 3))) * 0.6; x.save(); x.globalAlpha = op; x.translate(540, 900 + y); x.rotate(-0.03);
        x.shadowColor = "rgba(0,0,0,0.5)"; x.shadowBlur = 40; x.fillStyle = "#f4e6c4"; x.fillRect(-380, -520, 760, 1040); x.shadowBlur = 0; x.strokeStyle = "#c9a227"; x.lineWidth = 6; x.strokeRect(-350, -490, 700, 980);
        x.fillStyle = "#e2b33c"; x.beginPath(); x.moveTo(-70, -330); x.lineTo(-70, -400); x.lineTo(-35, -360); x.lineTo(0, -410); x.lineTo(35, -360); x.lineTo(70, -400); x.lineTo(70, -330); x.fill();
        x.fillStyle = "#4a3218"; x.textAlign = "center"; x.font = "900 76px TownSerif, Georgia, serif"; const tl = (h.title || "ACADEMY OF AUREL").split(/\s+/); const mid = Math.ceil(tl.length / 2);
        x.fillText(tl.slice(0, mid).join(" "), 0, -220); x.fillText(tl.slice(mid).join(" "), 0, -130); x.font = "italic 900 46px TownSerif, Georgia, serif"; x.fillStyle = "#7a5a32"; x.fillText(h.sub || "You are recommended", 0, -40);
        x.strokeStyle = "#c8b48a"; x.lineWidth = 4; for (let k = 0; k < 5; k++) { x.beginPath(); x.moveTo(-260, 60 + k * 70); x.lineTo(260, 60 + k * 70); x.stroke(); }
        x.fillStyle = "#c0262d"; x.beginPath(); x.arc(250, 400, 70, 0, 7); x.fill(); x.fillStyle = "#e8b030"; x.beginPath(); x.moveTo(215, 425); x.lineTo(215, 385); x.lineTo(232, 405); x.lineTo(250, 375); x.lineTo(268, 405); x.lineTo(285, 385); x.lineTo(285, 425); x.fill(); x.restore(); }
      else { const s = 1 + 1.6 * Math.max(0, 1 - dt / 0.18); x.save(); x.globalAlpha = op; x.translate(540, h.y || 760); x.rotate(-0.14); x.scale(s, s); const col = h.color || "#2ec27e";
        x.font = "900 190px TownDisplay, sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; const wd = x.measureText(h.text || "PASS").width + 80;
        x.strokeStyle = col; x.lineWidth = 18; x.strokeRect(-wd / 2, -125, wd, 250); x.fillStyle = col; x.shadowColor = "rgba(0,0,0,0.5)"; x.shadowBlur = 20; x.fillText(h.text || "PASS", 0, 8); x.restore(); } }
    T.hudTouch(); return true;
  };
})();

/* Christmas tree: layered pine, golden star, twinkling lights, presents underneath (o.s scale) */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o);
  X.props.xmastree = (g, o) => {
    const s = o.s || 1, t = T.group(g, 0, 0, 0); t.scale.setScalar(s);
    t.add(T.mesh(T.cyl(0.5, 0.6, 1.4, 8), M("#5a3a1a"), 0, 0.7, 0));
    const green = M("#1f6a3a", { r: 0.85, flat: true });
    for (let k = 0; k < 4; k++) t.add(T.mesh(new THREE.ConeGeometry(3.2 - k * 0.7, 2.6, 8), green, 0, 2.2 + k * 1.5, 0));
    const star = T.mesh(new THREE.OctahedronGeometry(0.55, 0), M("#ffd23f", { e: "#ffd23f", ei: 2.5 }), 0, 8.3, 0); t.add(star);
    const cols = ["#ff3b3b", "#ffd23f", "#3fa7ff", "#ff8fd8", "#9bff6a"], bulbs = [];
    for (let k = 0; k < 36; k++) { const h = 1.6 + (k / 36) * 5.6, r = (3.0 - (h - 1.6) * 0.48) * 0.95, a = k * 2.4;
      const b = T.mesh(T.sph(0.17, 8, 6), M(cols[k % 5], { e: cols[k % 5], ei: 2 }), Math.cos(a) * r, h, Math.sin(a) * r); t.add(b); bulbs.push(b); }
    for (const [x, z, c, w] of [[-1.6, 1.4, "#e23b3b", 1.2], [1.4, 1.6, "#2e5fb0", 1.0], [0.2, 2.2, "#2e7d32", 0.9], [-0.4, -1.8, "#ffd23f", 1.1]]) {
      t.add(T.mesh(T.rbox(w, w * 0.8, w, 0.08, 2), M(c, { r: 0.6 }), x, w * 0.4, z)); t.add(T.mesh(T.box(w + 0.02, 0.18, 0.2), M("#ffffff"), x, w * 0.8, z)); }
    const L = new THREE.PointLight("#ffd890", 25, 18, 1.6); L.position.set(0, 4, 2); t.add(L);
    T.animate(g, (tt) => { star.rotation.y = tt * 1.5; bulbs.forEach((b, k) => b.material.emissiveIntensity = 1 + 1.5 * (0.5 + 0.5 * Math.sin(tt * 3 + k))); });
  };
})();

/* Batch 3 (VFX lessons): rim light behind the subject; slashes with torn strands, petals and a ground bloom; explosions that
   pull in, flash, shoot crystal spikes, crack the floor and throw debris; afterimages for dashes and teleports; dash streaks;
   katana and other blades to hold. Every effect works for swordsmen and for mages (pick a style and a colour). */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o), ADD = THREE.AdditiveBlending;
  const k01 = (t, a, b) => Math.min(1, Math.max(0, (t - a) / Math.max(1e-4, b - a)));
  const ease = (k) => 1 - Math.pow(1 - k, 3);
  // ---------------------------------------------------------------- rim light: a cool light from behind the subject, so the blocks get a bright edge
  let rim = null;
  T.onBoot(() => { rim = new THREE.DirectionalLight("#d8e6ff", 0); rim.castShadow = false; T.scene.add(rim); T.scene.add(rim.target); });
  const fw = new THREE.Vector3(), tg = new THREE.Vector3();
  T.onFrame((c, ph) => { if (ph !== "post" || !rim) return;
    T.cam.getWorldDirection(fw); tg.copy(T.cam.position).addScaledVector(fw, 18);
    rim.target.position.copy(tg); rim.position.copy(tg).addScaledVector(fw, 40).add(new THREE.Vector3(0, 28, 0));
    rim.intensity = (T.RIM ?? 2.4) * Math.min(1.2, (T.sun ? T.sun.intensity : 2) / 2.2 + 0.35);
    const sk = typeof T.ctx?.s?.sky === "string" ? T.SKIES[T.ctx.s.sky] : null; rim.color.set(sk && sk.hemi ? sk.hemi[0] : "#d8e6ff"); });
  // ---------------------------------------------------------------- textures
  T.onBoot(() => {
    const mk = (name, w, h, draw) => { const c = T.canvas(w, h), g = c.getContext("2d"); draw(g, w, h); T.FX.tex[name] = T.tex(c); };
    mk("petal", 128, 128, (g) => { g.fillStyle = "#ffffff"; g.beginPath(); g.moveTo(64, 118); g.bezierCurveTo(8, 80, 20, 14, 52, 10); g.lineTo(64, 26); g.lineTo(76, 10); g.bezierCurveTo(108, 14, 120, 80, 64, 118); g.fill(); });
    mk("shard", 128, 128, (g) => { g.fillStyle = "#ffffff"; g.beginPath(); g.moveTo(64, 4); g.lineTo(84, 64); g.lineTo(64, 124); g.lineTo(44, 64); g.closePath(); g.fill(); });
    mk("leaf", 128, 128, (g) => { g.fillStyle = "#ffffff"; g.beginPath(); g.ellipse(64, 64, 18, 54, 0.6, 0, 7); g.fill(); });
  });
  // the crescent of a slash: a bright core and torn strands that thin out toward the tail
  const slashTex = (() => { let t = null; return () => { if (t) return t; const W = 1024, H = 256, c = T.canvas(W, H), g = c.getContext("2d"), r = T.rng(5);
    for (let i = 0; i < 90; i++) { const y = H * (0.18 + r() * 0.64), len = W * (0.35 + r() * 0.65), w = 1 + r() * 7; const gr = g.createLinearGradient(W - len, 0, W, 0);
      gr.addColorStop(0, "rgba(255,255,255,0)"); gr.addColorStop(0.8, `rgba(255,255,255,${0.35 + r() * 0.5})`); gr.addColorStop(1, "rgba(255,255,255,0.9)"); g.fillStyle = gr; g.fillRect(W - len, y - w / 2, len, w); }
    const core = g.createLinearGradient(0, 0, W, 0); core.addColorStop(0, "rgba(255,255,255,0)"); core.addColorStop(0.55, "rgba(255,255,255,0.7)"); core.addColorStop(1, "rgba(255,255,255,1)");
    g.fillStyle = core; g.fillRect(0, H * 0.42, W, H * 0.16); t = T.tex(c); return t; }; })();
  const slashes = []; let nS = 0;
  T.onFrame((c, ph) => { if (ph === "pre") { nS = 0; for (const m of slashes) m.visible = false; } });
  function crescent(center, r, width, a0, sweep, normal, col, op) {   // a partial ring facing `normal`
    if (nS >= slashes.length) { const m = new THREE.Mesh(new THREE.RingGeometry(0.75, 1, 48, 1, 0, Math.PI), new THREE.MeshBasicMaterial({ map: slashTex(), transparent: true, blending: ADD, depthWrite: false, depthTest: false, side: THREE.DoubleSide }));
      m.frustumCulled = false; m.renderOrder = 6; T.scene.add(m); slashes.push(m); }
    const m = slashes[nS++]; m.visible = true;
    m.geometry.dispose(); m.geometry = new THREE.RingGeometry(1 - width, 1, 48, 1, a0, sweep);
    // map u along the arc: tail (start) transparent, head (end) bright
    const uv = m.geometry.attributes.uv, pos = m.geometry.attributes.position;
    for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), a = Math.atan2(y, x), rr = Math.hypot(x, y);
      let u = (a - a0) / sweep; u = u - Math.floor(u); uv.setXY(i, u, (rr - (1 - width)) / width); }
    uv.needsUpdate = true;
    m.position.set(center[0], center[1], center[2]); m.scale.setScalar(r); m.lookAt(center[0] + normal[0], center[1] + normal[1], center[2] + normal[2]);
    m.material.color.set(col); m.material.opacity = op; return m;
  }
  const STYLE = { petals: ["#ff7eb6", "petal", "#ffd1e6"], wind: ["#6affc8", "leaf", "#d8fff0"], fire: ["#ff7a1a", "fire", "#ffd27a"], magic: ["#b07bff", "shard", "#e6d4ff"], steel: ["#cfe6ff", "star", "#ffffff"], ice: ["#8fd8ff", "shard", "#e8f8ff"] };
  // blade: one cutting slash by "on" (toward "to"): a white crescent with torn strands, a white hit, sparks, petals / leaves / embers / shards
  // and a bloom on the ground at the target. "style": petals | wind | fire | magic | steel | ice; "color" overrides; "big": true for a finisher
  X.fx.blade = ({ t, f, tp, light, c }) => { const dt = t - f.t0; if (dt < -0.2 || dt > 1.4) return;
    const [cc0, tex, soft] = STYLE[f.style || "steel"] || STYLE.steel, cc = f.color || cc0, big = f.big ? 1.6 : 1;
    const A = tp(f.on, "body", t), B = f.to ? tp(f.to, "body", f.t0) : [A[0], A[1], A[2] + 4];
    if (dt < 0) { T.FX.sprite("star", [A[0] + 0.6, A[1] + 1.2, A[2] + 0.4], 1.4 * (1 + dt / 0.2), 1, t * 6, "#ffffff"); return; }   // the blade gleams
    const mid = [A[0] * 0.15 + B[0] * 0.85, B[1] - 0.2, A[2] * 0.15 + B[2] * 0.85], toCam = new THREE.Vector3().subVectors(T.cam.position, new THREE.Vector3(...mid)).normalize();
    const n = [toCam.x, 0.25, toCam.z], sw = ease(k01(dt, 0, 0.12)), fade = 1 - k01(dt, 0.18, 0.6);
    if (fade > 0) { crescent(mid, 3.6 * big, 0.5, -0.6 + (f.dir === "up" ? Math.PI : 0), 2.6 * sw, n, cc, fade); crescent(mid, 3.4 * big, 0.16, -0.5 + (f.dir === "up" ? Math.PI : 0), 2.4 * sw, n, "#ffffff", fade * 0.9); }
    if (dt > 0.1 && dt < 0.22) T.FX.sprite("glow", B, 7 * big * (1 - (dt - 0.1) / 0.12), 1, 0, "#ffffff");                   // white hit
    T.FX.burst(t, f.t0 + 0.1, B, { n: 16, speed: 14, up: 2, life: 0.4, size: 0.5, seed: f.seed, color: "#fff4c0" });                         // sparks
    T.FX.burst(t, f.t0 + 0.08, B, { tex, n: 26, speed: 7 * big, up: 4, grav: 3, life: 1.2, size: 0.8, seed: (f.seed || 1) + 5, color: cc, spin: 4 });   // petals / leaves / embers
    const G = [B[0], 0.05, B[2]], kb = k01(dt, 0.15, 0.55);                                                                               // the ground blooms
    if (kb > 0 && kb < 1) for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283, rr = 0.6 + kb * 3.2 * big;
      const s2 = T.FX.sprite(tex === "fire" ? "fire" : "shard", [G[0] + Math.cos(a) * rr, 0.6 + kb * 1.6 * Math.abs(Math.sin(i * 1.7)), G[2] + Math.sin(a) * rr], 1.4 * big * (1 - kb * 0.5), 1 - kb, a + Math.PI / 2, i % 2 ? cc : soft); }
    if (dt < 0.5) light(B, cc, 70 * (1 - dt / 0.5) * big, 24);
    if (dt < 0.1) c.shake && c.shake(0.12 * big); };
  // shatter: the big explosion. Pull in (0.35 s), white flash, crystal spikes shoot out of the ground, the floor cracks, debris flies, then settles.
  const spikes = [], debris = [];
  T.onFrame((c, ph) => { if (ph === "pre") { for (const m of spikes) m.visible = false; for (const m of debris) m.visible = false; } });
  X.fx.shatter = ({ t, f, tp, light, c }) => { const dt = t - f.t0, cc = f.color || "#b07bff", S = f.size || 1; if (dt < -0.4 || dt > 2.4) return;
    const P = tp(f.on, "feet", f.t0);
    if (!spikes.length) { for (let i = 0; i < 18; i++) { const m = T.mesh(new THREE.ConeGeometry(0.5, 1, 5), new THREE.MeshStandardMaterial({ color: "#ffffff", emissive: "#ffffff", emissiveIntensity: 2.2, roughness: 0.2, transparent: true, opacity: 0.9 }), 0, 0, 0); m.visible = false; T.scene.add(m); spikes.push(m); }
      for (let i = 0; i < 24; i++) { const m = T.mesh(T.box(0.5, 0.5, 0.5), M("#6e6a78", { r: 0.9, flat: true }), 0, 0, 0); m.visible = false; T.scene.add(m); debris.push(m); } }
    if (dt < 0) { const k = 1 + dt / 0.4; for (let i = 0; i < 20; i++) { const a = i * 2.4 + t, r = (1 - k) * 7 * S + 0.3;   // pull it in
        T.FX.sprite("glow", [P[0] + Math.cos(a) * r, 1.2 + Math.sin(i) * r * 0.3, P[2] + Math.sin(a) * r], 0.5, k, 0, cc); } light([P[0], 1.5, P[2]], cc, 30 * k, 14); return; }
    if (dt < 0.12) c.post({ flash: 0.85 * (1 - dt / 0.12) });                                                                              // white flash
    const grow = ease(k01(dt, 0, 0.18)), gone = k01(dt, 1.1, 1.6);
    spikes.forEach((m, i) => { if (gone >= 1) return; m.visible = true; m.material.color.set(cc); m.material.emissive.set(cc); m.material.opacity = 0.92 * (1 - gone);
      const a = i / spikes.length * 6.283 + T.hash(i, 3), tilt = 0.45 + T.hash(i, 5) * 0.5, L = (3.5 + T.hash(i, 7) * 5) * S * grow, d = (0.8 + T.hash(i, 9) * 1.8) * S;
      m.position.set(P[0] + Math.cos(a) * d, L * 0.4, P[2] + Math.sin(a) * d); m.scale.set(1.6 * S, L, 1.6 * S); m.rotation.set(0, -a, 0); m.rotateZ(-tilt); });
    if (gone > 0 && gone < 1) T.FX.burst(t, f.t0 + 1.1, [P[0], 2, P[2]], { tex: "shard", n: 30, speed: 9, up: 3, life: 0.9, size: 0.8, seed: f.seed, color: cc, spin: 6 });   // spikes break into shards
    debris.forEach((m, i) => { const tau = dt - T.hash(i, 11) * 0.08; if (tau < 0 || tau > 1.8) return; m.visible = true;                        // chunks of floor fly and land
      const a = T.hash(i, 13) * 6.283, v = (5 + T.hash(i, 17) * 7) * S, vy = 6 + T.hash(i, 19) * 6, yy = Math.max(0.25, 0.3 + vy * tau - 9 * tau * tau), k = Math.min(tau, vy / 9 * 1.9);
      m.position.set(P[0] + Math.cos(a) * v * k * 0.5, yy, P[2] + Math.sin(a) * v * k * 0.5); m.rotation.set(tau * 7 * (i % 2 ? 1 : -1), tau * 5, 0); m.scale.setScalar((0.5 + T.hash(i, 23)) * S); });
    if (X.fx.cracks) X.fx.cracks({ t, f: { ...f, t0: f.t0, size: 1.2 * S, color: cc }, on: true, tp, light: () => {} });
    if (dt < 0.6) { c.shake && c.shake(0.3 * (1 - dt / 0.6)); light([P[0], 2, P[2]], cc, 120 * (1 - dt / 0.6), 40); } };
  // afterimage: see-through copies of "on" trailing behind, for dashes and teleports ("n" copies, "color", "dur")
  const ghosts = {};
  T.onFrame((c, ph) => { if (ph === "pre") for (const k in ghosts) for (const g of ghosts[k]) g.visible = false; });
  function syncPose(src, dst) { dst.position.copy(src.position); dst.quaternion.copy(src.quaternion); dst.scale.copy(src.scale); for (let i = 0; i < src.children.length && i < dst.children.length; i++) syncPose(src.children[i], dst.children[i]); }
  X.fx.afterimage = ({ t, f, tp }) => { const dt = t - f.t0, dur = f.dur || 0.6; if (dt < 0 || dt > dur) return;
    let a; try { a = T.AUTO.actor(f.on); } catch (e) { return; } if (!a || !a.root) return;
    const n = f.n || 3, cc = f.color || "#b07bff", key = f.on + ":" + n;
    if (!ghosts[key]) { ghosts[key] = []; for (let i = 0; i < n; i++) { const g = a.root.clone(true); g.traverse((o) => { if (o.isMesh) { o.material = new THREE.MeshBasicMaterial({ color: cc, transparent: true, opacity: 0.4, blending: ADD, depthWrite: false }); o.castShadow = false; } }); g.visible = false; T.scene.add(g); ghosts[key].push(g); } }
    const from = f.from ? tp(f.from, "feet", f.t0) : null, P = tp(f.on, "feet", t);
    const dir = from ? new THREE.Vector3(from[0] - P[0], 0, from[2] - P[2]).normalize() : new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), T.cam.getWorldDirection(new THREE.Vector3())).normalize();
    ghosts[key].forEach((g, i) => { syncPose(a.root, g); g.visible = true; const d = (i + 1) * (f.step || 1.1) * (1 - 0.3 * dt / dur);
      g.position.addScaledVector(dir, d); g.traverse((o) => { if (o.isMesh) { o.material.color.set(cc); o.material.opacity = 0.42 * (1 - i / n) * (1 - dt / dur); } }); }); };
  // dash: horizontal speed streaks over the frame and dust at the feet ("on"), colours kept
  X.fx.dash = ({ t, f, tp, c }) => { const dt = t - f.t0, dur = f.dur || 0.45; if (dt < 0 || dt > dur) return;
    const F = f.on ? tp(f.on, "feet", t) : null;
    if (F) { const v = new THREE.Vector3(F[0], F[1] + 1, F[2]).project(T.cam); T.post.uniforms.impactPos.value.set(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5);
      T.FX.burst(t, f.t0, F, { tex: "dust", n: 10, speed: 4, up: 1, life: 0.6, size: 2, seed: f.seed, color: "#e8dcc8", grow: true, op: 0.7 }); }
    T.post.uniforms.impactMode.value = 5; c.post({ impact: 1 - dt / dur }); };
  // a katana (or "kind": sword | greatsword | staff-blade) to hold: "hold": "<who>", "color" = blade glow ("none" = plain steel)
  X.props.katana = (g, o) => { const s = T.group(g, 0, -0.2, 0), steel = M("#e8eef6", { m: 0.9, r: 0.15 }), L = o.kind === "greatsword" ? 4.4 : 3.2;
    s.add(T.mesh(T.box(0.2, 1.1, 0.2), M(o.grip || "#2a1a2e"), 0, 0, 0)); s.add(T.mesh(T.box(0.6, 0.1, 0.5), M("#c9a227", { m: 0.7, r: 0.3 }), 0, 0.6, 0));
    const bl = T.mesh(T.box(o.kind === "greatsword" ? 0.5 : 0.18, L, 0.06), steel, 0, 0.65 + L / 2, 0); if (o.kind !== "greatsword") bl.rotation.z = -0.06; s.add(bl);
    if (o.color && o.color !== "none") { const gl = T.mesh(T.box(0.08, L, 0.08), M(o.color, { e: o.color, ei: 2.2 }), 0.1, 0.65 + L / 2, 0); s.add(gl); } };
  for (const k of ["blade", "shatter", "afterimage", "dash"]) if (!X.FX_TYPES.includes(k)) X.FX_TYPES.push(k);
})();

/* Batch 4 (technical-art pass): image-based reflections on every surface (metal shines, block edges catch light), relief on
   bricks, sand, stone and tiles, a low mist effect, and two detailed creatures in the blocky style: a stone golem with glowing
   seams and embers, a dragon with overlapping plates, faceted horns and claws, and wings that glow when the light is behind them. */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o);
  // ---------------------------------------------------------------- reflections + relief, applied to every material once it exists
  let envTex = null; const mats = []; const seen = new WeakSet(); let frameN = 0;
  T.onBoot(() => {
    if (T.HEADLESS || !T.R) return;
    const es = new THREE.Scene(), geo = new THREE.SphereGeometry(50, 32, 16), col = [], p = geo.attributes.position;
    const top = new THREE.Color("#9cc4ff"), hor = new THREE.Color("#ffe3bf"), gnd = new THREE.Color("#4a4038"), tmp = new THREE.Color();
    for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 50; if (y > 0) tmp.copy(hor).lerp(top, Math.pow(y, 0.6)); else tmp.copy(hor).lerp(gnd, Math.min(1, -y * 3)); col.push(tmp.r, tmp.g, tmp.b); }
    geo.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    es.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
    for (const [x, y, z, w, h, c] of [[30, 30, 25, 26, 14, "#fff6e8"], [-35, 18, -20, 18, 10, "#cfe0ff"], [0, 40, -30, 30, 8, "#ffffff"]]) {   // bright panels = crisp highlights on edges
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(3.5), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); es.add(m); }
    const pm = new THREE.PMREMGenerator(T.R); envTex = pm.fromScene(es, 0.02).texture; pm.dispose();
  });
  // world-space stone grain: colour variation + relief computed in the shader from the surface position (no UVs needed, works on any block)
  const GRAIN = `
    float gH(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
    float gN(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(mix(gH(i), gH(i + vec3(1,0,0)), f.x), mix(gH(i + vec3(0,1,0)), gH(i + vec3(1,1,0)), f.x), f.y),
                 mix(mix(gH(i + vec3(0,0,1)), gH(i + vec3(1,0,1)), f.x), mix(gH(i + vec3(0,1,1)), gH(i + vec3(1,1,1)), f.x), f.y), f.z); }
    float gF(vec3 p){ return gN(p * 0.7) * 0.6 + gN(p * 2.3) * 0.4; }`;
  const grain = (m, amt) => {
    m.onBeforeCompile = (sh) => {
      sh.uniforms.gAmt = { value: amt };
      sh.vertexShader = "varying vec3 vGW;\n" + sh.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\n vGW = (modelMatrix * vec4(transformed, 1.0)).xyz;");
      sh.fragmentShader = "varying vec3 vGW; uniform float gAmt;\n" + GRAIN + "\n" + sh.fragmentShader
        .replace("#include <color_fragment>", "#include <color_fragment>\n float gv = gF(vGW); diffuseColor.rgb *= 1.0 + (gv - 0.5) * 0.1 * gAmt;")
        .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
          { float hh = gF(vGW * 1.2) * gAmt; vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition); float dhx = dFdx(hh), dhy = dFdy(hh);
            vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx); float det = dot(dpx, r1);
            vec3 gr = sign(det) * (dhx * r1 + dhy * r2); normal = normalize(abs(det) * normal - gr * 0.3); }`);
    };
    m.customProgramCacheKey = () => "grain" + amt;
  };
  const actorMats = new WeakSet();
  const touch = (m, actor) => {
    if (!m || !m.isMeshStandardMaterial) return;
    if (actor) actorMats.add(m);
    if (seen.has(m)) return; seen.add(m);
    if (T.LOOK4 === false) return;
    const metal = m.metalness || 0, rough = m.roughness ?? 0.7;
    m.envMap = envTex; m.userData.env = metal > 0.35 ? 1.1 : (0.35 * (1 - rough * 0.55));
    if (metal > 0.35) m.roughness = Math.min(rough, 0.32);
    if (!actor && m.map && m.map.userData && m.map.userData.surf && !m.bumpMap) { m.bumpMap = m.map; m.bumpScale = 0.9; }   // mortar, grain, cracks sink in
    if (!actor && !m.map && rough > 0.55 && !m.transparent && metal < 0.3 && (!m.emissive || m.emissiveIntensity < 0.5 || m.emissive.getHex() === 0)) grain(m, rough > 0.85 ? 1.0 : 0.6);
    m.needsUpdate = true; mats.push(m);
  };
  const walk = (o, actor) => {
    const a = actor || !!(o.userData && o.userData.actor);
    const tm = (m) => { if (!a && actorMats.has(m)) return; touch(m, a); };
    if (o.material) { if (Array.isArray(o.material)) for (const m of o.material) tm(m); else tm(o.material); }
    for (const ch of o.children) walk(ch, a); };
  T.onFrame((c, ph) => { if (ph !== "post" || !envTex) return;
    if (frameN++ % 24 === 0) { const act = []; (function f(o) { if (o.userData && o.userData.actor) act.push(o); else for (const ch of o.children) f(ch); })(T.scene);
      for (const a of act) walk(a, true); walk(T.scene, false); }
    const hk = T.hemi ? Math.min(1.3, T.hemi.intensity * (0.35 + 0.65 * Math.max(T.hemi.color.r, T.hemi.color.g, T.hemi.color.b))) : 1;   // night scenes reflect less
    for (const m of mats) m.envMapIntensity = m.userData.env * hk; });

  // ---------------------------------------------------------------- low mist: soft drifting haze near the ground ("color", "op", "size" = radius)
  X.fx.mist = ({ t, f, tp }) => {
    const at = f.on ? tp(f.on, "feet", t) : [0, 0, 0], R = f.size || 9, n = f.n || 14, col = f.color || "#d9d2ff";
    const fade = Math.min(1, (t - f.t0) / 0.8) * Math.min(1, (f.t1 - t) / 0.6);
    for (let i = 0; i < n; i++) { const a = T.hash(i, 11) * 6.283, r = R * (0.25 + 0.75 * T.hash(i, 13)), dr = t * (0.15 + T.hash(i, 17) * 0.2);
      T.FX.sprite("puff", [at[0] + Math.cos(a + dr) * r, at[1] + 0.25 + T.hash(i, 19) * 0.5, at[2] + Math.sin(a + dr) * r], 5 + T.hash(i, 23) * 4, (f.op ?? 0.28) * fade, t * 0.05 * (i % 2 ? 1 : -1), col); }
  };
  if (!X.FX_TYPES.includes("mist")) X.FX_TYPES.push("mist");

  // ---------------------------------------------------------------- shared bits for creatures
  // a curved horn, claw or talon: faceted rings, each one sitting on the tip of the one before (a continuous curve)
  const facetHorn = (len, r, sides = 5, bend = 0.35, segs = 5) => {
    const root = new THREE.Group(); let par = root, rr = r;
    for (let k = 0; k < segs; k++) { const h = len / segs, top = k === segs - 1 ? 0.002 : rr * 0.74;
      const m = new THREE.Mesh(new THREE.CylinderGeometry(top, rr, h, sides), null); m.position.y = h / 2; par.add(m);
      const nx = new THREE.Group(); nx.position.y = h; nx.rotation.x = bend; par.add(nx); par = nx; rr = top; }
    return root; };
  const paint = (g, mat) => g.traverse((o) => { if (o.isMesh && !o.material) o.material = mat; if (o.isMesh) o.castShadow = true; });
  // a block stretched from point A to point B (bones, fingers, veins); thick = [w, h]
  const bar = (par, A, B, w, h, mat, rb) => {
    const a = new THREE.Vector3(...A), b = new THREE.Vector3(...B), d = b.clone().sub(a), L = d.length();
    const m = T.mesh(rb ? T.rbox(L, h, w, Math.min(w, h) * 0.3, 3) : T.box(L, h, w), mat, 0, 0, 0);
    m.position.copy(a).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), d.normalize()); par.add(m); return m; };
  // a flat membrane from a list of points (a fan around the first one)
  const membrane = (par, pts, mat) => { const v = []; pts.forEach((q) => v.push(q[0], q[1], q[2])); const idx = [];
    for (let i = 1; i < pts.length - 1; i++) idx.push(0, i, i + 1);
    const gg = new THREE.BufferGeometry(); gg.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); gg.setIndex(idx); gg.computeVertexNormals();
    const m = new THREE.Mesh(gg, mat); m.castShadow = true; par.add(m); return m; };
  const backlit = (mat, base = 0.12, gain = 0.9) => { const cd = new THREE.Vector3(), sd = new THREE.Vector3();
    return () => { T.cam.getWorldDirection(cd); if (T.sun) sd.copy(T.sun.position).sub(T.sun.target.position).normalize(); else sd.set(0, 1, 0);
      mat.emissiveIntensity = base + gain * Math.max(0, cd.dot(sd)); }; };

  // ---------------------------------------------------------------- stone golem: every body part = a molten core wrapped in 8-16 stone plates with gaps,
  // set-in rocks, glowing runes on the chest, crystal shards on the shoulders, three-fingered hands, knee and elbow guards, embers and ash.
  // o: color (stone), glow (seams, "#ff7a1a" lava | "#7cf3ff" arcane), crystal, size, awake ("<phrase>": eyes, seams and runes light up), embers (false = none)
  X.props.stonegolem = (g, o) => {
    const S = o.size || 1, stone = M(o.color || "#7d776e", { r: 0.92 }), dark = M(new THREE.Color(o.color || "#7d776e").multiplyScalar(0.62).getStyle(), { r: 0.95 });
    const moss = M("#4f6b3a", { r: 1 }), gc = o.glow || "#ff7a1a";
    const core = M("#2a1408", { e: gc, ei: 4, r: 0.6 }), rune = M("#000", { e: gc, ei: 5 }), cry = M(o.crystal || "#8fe3ff", { e: o.crystal || "#3fb7ff", ei: 1.6, r: 0.1, m: 0.1 });
    const body = T.group(g, 0, 0, 0); body.scale.setScalar(S * 1.4);
    const rng = T.rng(o.seed || 7);
    const chunk = (p, w, h, d, x, y, z) => {
      const grp = T.group(p, x, y, z); grp.add(T.mesh(T.box(w * 0.86, h * 0.86, d * 0.86), core, 0, 0, 0));
      const gap = 0.05, size = [w, h, d];
      for (const [ax, sgn] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) {
        const a1 = (ax + 1) % 3, a2 = (ax + 2) % 3, n1 = size[a1] > 1.2 ? 3 : 2, n2 = size[a2] > 1.2 ? 2 : 1;
        for (let u = 0; u < n1; u++) for (let v2 = 0; v2 < n2; v2++) { if (rng() < 0.08) continue;   // a missing plate shows the core
          const s2 = [0, 0, 0]; s2[ax] = 0.14 + rng() * 0.08; s2[a1] = size[a1] / n1 - gap; s2[a2] = size[a2] / n2 - gap;
          const pos = [0, 0, 0]; pos[ax] = sgn * (size[ax] / 2 - s2[ax] / 2 + 0.02 + rng() * 0.04);
          pos[a1] = -size[a1] / 2 + (u + 0.5) * size[a1] / n1; pos[a2] = -size[a2] / 2 + (v2 + 0.5) * size[a2] / n2;
          const pl = T.mesh(T.rbox(s2[0], s2[1], s2[2], 0.035, 3), rng() < 0.22 ? dark : stone, pos[0], pos[1], pos[2]);
          pl.rotation.set((rng() - 0.5) * 0.1, (rng() - 0.5) * 0.1, (rng() - 0.5) * 0.1); grp.add(pl);
          if (ax === 1 && sgn > 0 && rng() < 0.35) { const ms = T.mesh(T.box(s2[0] * 0.7, 0.05, s2[2] * 0.6), moss, pos[0], pos[1] + s2[1] / 2 + 0.02, pos[2]); grp.add(ms); } } }
      for (let k = 0; k < 4; k++) { const r0 = 0.1 + rng() * 0.15, rk = T.mesh(new THREE.DodecahedronGeometry(r0, 0), rng() < 0.5 ? dark : stone, (rng() - 0.5) * w, (rng() - 0.5) * h, (rng() < 0.5 ? -1 : 1) * (d / 2 + r0 * 0.3)); rk.rotation.set(rng() * 3, rng() * 3, 0); grp.add(rk); }
      return grp; };
    const legs = [-0.75, 0.75].map((x) => { const L = T.group(body, x, 0, 0); chunk(L, 0.95, 0.9, 1.0, 0, 0.45, 0.05); chunk(L, 0.9, 1.0, 0.9, 0, 1.35, 0);
      L.add(T.mesh(T.rbox(0.7, 0.5, 0.2, 0.05, 3), dark, 0, 0.95, 0.55)); return L; });   // knee guard
    chunk(body, 2.2, 0.7, 1.2, 0, 2.2, 0); const torso = chunk(body, 2.8, 2.0, 1.6, 0, 3.6, 0); const head = chunk(body, 1.1, 0.9, 1.0, 0, 5.2, 0.15);
    head.add(T.mesh(T.rbox(1.3, 0.25, 0.5, 0.06, 3), dark, 0, 0.32, 0.4));   // brow ridge
    // runes on the chest: short glowing strokes in a ring
    for (let k = 0; k < 7; k++) { const a = k / 7 * 6.283, st = T.mesh(T.box(0.08, 0.32, 0.03), rune, Math.cos(a) * 0.45, Math.sin(a) * 0.45 + 0.1, 0.83); st.rotation.z = a; torso.add(st); }
    torso.add(T.mesh(new THREE.OctahedronGeometry(0.2, 0), rune, 0, 0.1, 0.86));
    const arms = [-1, 1].map((sx) => { const sh = T.group(body, sx * 1.85, 4.3, 0); chunk(sh, 1.1, 1.0, 1.1, sx * 0.15, 0, 0);
      for (let k = 0; k < 4; k++) { const c = T.mesh(new THREE.OctahedronGeometry(0.16 + rng() * 0.14, 0), cry, sx * (0.2 + rng() * 0.4), 0.55 + rng() * 0.3, (rng() - 0.5) * 0.7); c.scale.y = 2.2; c.rotation.z = -sx * (0.2 + rng() * 0.4); sh.add(c); }
      chunk(sh, 0.8, 1.5, 0.8, sx * 0.2, -1.3, 0); sh.add(T.mesh(T.rbox(0.25, 0.6, 0.6, 0.05, 3), dark, sx * 0.62, -1.3, 0));   // elbow guard
      const hand = chunk(sh, 1.2, 0.9, 1.1, sx * 0.2, -2.5, 0.1);
      for (let f = -1; f <= 1; f++) { const fg = T.group(hand, f * 0.35, -0.5, 0.35); fg.add(T.mesh(T.rbox(0.28, 0.5, 0.3, 0.05, 3), stone, 0, -0.2, 0)); fg.add(T.mesh(T.rbox(0.24, 0.4, 0.26, 0.05, 3), dark, 0, -0.62, 0.05)); }
      return sh; });
    const eyeM = M("#000", { e: gc, ei: 6 }); for (const sx of [-1, 1]) head.add(T.mesh(T.box(0.22, 0.12, 0.05), eyeM, sx * 0.25, 0.08, 0.53));
    g.userData.sockets = { mouth: T.group(head, 0, -0.2, 0.6), head, chest: T.group(torso, 0, 0.1, 0.9), hand: T.group(arms[1], 0.4, -2.8, 0.4) };
    const lamp = new THREE.PointLight(gc, 0, 14, 1.6); lamp.position.set(0, 3.6 * 1.4 * S, 1.8 * S); g.add(lamp);
    const embers = []; if (o.embers !== false) for (let i = 0; i < 40; i++) { const e = T.mesh(T.box(0.07, 0.07, 0.07), M("#000", { e: i % 3 ? gc : "#ffd27a", ei: 5 }), 0, 0, 0); e.userData.k = i; g.add(e); embers.push(e); }
    const ash = M("#2b2b2b", { r: 1 }); for (let i = 0; i < 28; i++) { const a = T.mesh(T.box(0.05, 0.05, 0.05), ash, 0, 0, 0); a.userData.k = 100 + i; a.userData.ash = 1; g.add(a); embers.push(a); }
    body.traverse((m) => { if (m.isMesh) m.castShadow = true; });
    T.animate(g, (t) => {
      const aw = o.awake ? Math.min(1, Math.max(0, (t - (o.awakeT ?? 0)) / 1.2)) : 1, pulse = (0.75 + 0.25 * Math.sin(t * 3.1)) * aw;
      core.emissiveIntensity = 4.5 * pulse; rune.emissiveIntensity = 6 * pulse; eyeM.emissiveIntensity = 7 * aw; lamp.intensity = 22 * pulse;
      torso.position.y = 3.6 + 0.04 * Math.sin(t * 1.3); head.rotation.y = 0.15 * Math.sin(t * 0.5);
      arms.forEach((a, i) => { a.rotation.x = 0.1 * Math.sin(t * 1.1 + i * 2); });
      for (const e of embers) { const k = e.userData.k, life = e.userData.ash ? 5 : 2.4, ph = ((t + T.hash(k, 3) * life) % life) / life;
        const r = (e.userData.ash ? 3.5 : 2.2) * S * T.hash(k, 5), a = T.hash(k, 7) * 6.283 + ph * 1.5;
        e.position.set(Math.cos(a) * r, (1 + T.hash(k, 9) * 5) * S + ph * (e.userData.ash ? 4 : 3) * S, Math.sin(a) * r);
        e.scale.setScalar((e.userData.ash ? 1 : 1 - ph) * aw + 1e-3); e.rotation.set(t * 2 + k, t * 3, 0); } });
  };

  // ---------------------------------------------------------------- dragon: a chain of body segments, each with 5 overlapping back plates, two rows of flank
  // scales, belly bands and a spine spike; a head with brow ridges, cheek frills, nostrils, teeth and faceted horns; four-toed clawed legs; wings built
  // bone by bone (arm, forearm, 4 fingers, thumb claw) with a membrane panel between each pair of fingers, scalloped trailing edge and veins.
  // o: color, belly, wing (membrane), glow (fire), size, flap (speed), fly, roar ("<phrase>")
  X.props.greatdragon = (g, o) => {
    const S = o.size || 1, col = new THREE.Color(o.color || "#2f6f4a"), skin = M(col.getStyle(), { r: 0.55 });
    const plateM = M(col.clone().multiplyScalar(0.7).getStyle(), { r: 0.42, m: 0.15 }), scaleM = M(col.clone().multiplyScalar(1.18).getStyle(), { r: 0.5 });
    const belly = M(o.belly || "#d9c38a", { r: 0.7 }), hornM = M("#e8dcc0", { r: 0.5 }), gc = o.glow || "#ff8a2a";
    const fire = M("#331000", { e: gc, ei: 3, r: 0.5 }), eyeM = M("#000", { e: "#ffd84a", ei: 6 }), dk = M("#15110c", { r: 0.8 });
    const memCol = new THREE.Color(o.wing || col.getStyle()).lerp(new THREE.Color("#ff9a5a"), 0.25);
    const mem = new THREE.MeshStandardMaterial({ color: memCol, emissive: memCol, emissiveIntensity: 0, roughness: 0.6, side: THREE.DoubleSide });
    const glowMem = backlit(mem);
    const root = T.group(g, 0, 0, 0); root.scale.setScalar(S * 1.2);
    const path = (u) => [0, 3.2 + Math.sin(u * 3.1) * 0.6 + (u > 0.62 ? (u - 0.62) * 9 : 0), -7 + u * 14 - (u > 0.62 ? (u - 0.62) * 4 : 0)];
    const seg = [], N = 22;
    for (let i = 0; i < N; i++) { const u = i / (N - 1), p = path(u), th = u < 0.35 ? 0.35 + u * 2.6 : u < 0.62 ? 1.25 : 1.25 - (u - 0.62) * 1.6;
      const sg = T.group(root, p[0], p[1], p[2]); seg.push([sg, p, u]);
      sg.add(T.mesh(T.rbox(th * 1.5, th * 1.2, 0.95, 0.12, 4), skin, 0, 0, 0));
      sg.add(T.mesh(T.rbox(th * 1.1, th * 0.45, 0.8, 0.08, 3), belly, 0, -th * 0.45, 0.05)); sg.add(T.mesh(T.box(th * 1.0, 0.05, 0.08), dk, 0, -th * 0.67, -0.38));   // belly band
      for (let k = 0; k < 5; k++) { const pl = T.mesh(T.rbox(th * (1.05 - k * 0.17), 0.09, 0.4, 0.03, 3), k % 2 ? plateM : scaleM, 0, th * 0.58 + k * 0.045, -0.32 + k * 0.16); pl.rotation.x = -0.32; sg.add(pl); }
      if (u > 0.04 && u < 0.92) { const sp = facetHorn(0.35 + th * 0.5, 0.1 + th * 0.1, 4, -0.18, 3); paint(sp, hornM); sp.position.set(0, th * 0.66, -0.05); sp.rotation.x = -0.55; sg.add(sp); }
      for (const sx of [-1, 1]) for (let r = 0; r < 2; r++) { const fp = T.mesh(T.rbox(0.07, th * 0.32, 0.42, 0.02, 3), r ? scaleM : plateM, sx * th * (0.76 - r * 0.02), th * (0.22 - r * 0.32), -0.1 + r * 0.2); fp.rotation.set(0, sx * 0.08, sx * 0.18); sg.add(fp); } }
    const chest = seg[Math.round(N * 0.56)][0]; for (const sx of [-1, 1]) for (let k = 0; k < 3; k++) chest.add(T.mesh(T.box(0.04, 0.8, 0.12), fire, sx * 0.97, -0.1, -0.3 + k * 0.3));   // glowing seams
    { const tp = path(0); const tail = T.group(root, tp[0], tp[1], tp[2] - 0.5);
      for (const [x, ry] of [[0, 0], [0.45, 0.6], [-0.45, -0.6]]) { const bl = T.mesh(new THREE.OctahedronGeometry(0.55, 0), plateM, x, 0, -0.3); bl.scale.set(0.9, 0.22, 1.6); bl.rotation.y = ry; tail.add(bl); } }
    // head
    const hp = path(1), head = T.group(root, hp[0], hp[1] + 0.4, hp[2] + 0.9);
    head.add(T.mesh(T.rbox(1.5, 1.2, 1.8, 0.12, 4), skin, 0, 0, 0)); head.add(T.mesh(T.rbox(1.1, 0.7, 1.4, 0.1, 4), skin, 0, -0.15, 1.4));
    head.add(T.mesh(T.rbox(1.0, 0.12, 1.3, 0.04, 3), plateM, 0, 0.22, 1.35));   // snout plate
    for (const sx of [-1, 1]) { head.add(T.mesh(T.box(0.12, 0.1, 0.05), dk, sx * 0.25, 0.05, 2.11));   // nostrils
      head.add(T.mesh(T.rbox(0.55, 0.18, 0.5, 0.05, 3), plateM, sx * 0.48, 0.45, 0.7));   // brow ridge
      head.add(T.mesh(T.box(0.26, 0.14, 0.05), eyeM, sx * 0.45, 0.22, 0.91));
      for (let k = 0; k < 3; k++) { const fr = facetHorn(0.6 - k * 0.12, 0.08, 4, 0.2, 3); paint(fr, plateM); fr.position.set(sx * 0.75, -0.1 - k * 0.22, -0.3 - k * 0.15); fr.rotation.set(-1.9, 0, sx * 1.2); head.add(fr); }   // cheek frill
      const hn = facetHorn(1.8, 0.2, 6, 0.22, 6); paint(hn, hornM); hn.position.set(sx * 0.5, 0.5, -0.6); hn.rotation.set(-1.2, 0, sx * 0.3); head.add(hn);
      const hn2 = facetHorn(0.9, 0.12, 5, 0.25, 4); paint(hn2, hornM); hn2.position.set(sx * 0.78, 0.2, -0.4); hn2.rotation.set(-1.35, 0, sx * 0.7); head.add(hn2); }
    const jaw = T.group(head, 0, -0.45, 0.3); jaw.add(T.mesh(T.rbox(1.0, 0.3, 2.0, 0.06, 3), belly, 0, -0.1, 0.9)); jaw.add(T.mesh(T.box(0.8, 0.12, 1.6), fire, 0, 0.08, 0.9));
    for (const sx of [-1, 1]) for (let k = 0; k < 5; k++) { const up = T.mesh(new THREE.ConeGeometry(0.05, 0.2, 4), hornM, sx * 0.42, -0.52, 0.9 + k * 0.28); up.rotation.x = Math.PI; head.add(up);
      jaw.add(T.mesh(new THREE.ConeGeometry(0.045, 0.16, 4), hornM, sx * 0.38, 0.1, 0.3 + k * 0.3)); }
    // legs: thigh, shin, foot, four faceted claws
    const legs = [];
    for (const [sx, u] of [[1, 0.45], [-1, 0.45], [1, 0.64], [-1, 0.64]]) { const p = path(u), L = T.group(root, sx * 1.1, p[1] - 0.4, p[2]); legs.push(L);
      L.add(T.mesh(T.rbox(0.75, 1.6, 0.85, 0.1, 4), skin, 0, -0.6, 0)); L.add(T.mesh(T.rbox(0.8, 0.5, 0.15, 0.04, 3), plateM, 0, -0.3, 0.45));
      L.add(T.mesh(T.rbox(0.55, 1.4, 0.6, 0.08, 4), skin, 0, -1.9, 0.2)); L.add(T.mesh(T.rbox(0.85, 0.35, 0.95, 0.06, 3), skin, 0, -2.6, 0.35));
      for (let k = -1.5; k <= 1.5; k++) { const cl = facetHorn(0.5, 0.08, 4, 0.45, 4); paint(cl, hornM); cl.position.set(k * 0.2, -2.72, 0.8); cl.rotation.x = 1.25; L.add(cl); } }
    // wings: bones from the shoulder, a membrane panel between each pair of fingers, scalloped trailing edge, veins
    const wings = [];
    for (const sx of [-1, 1]) { const p = path(0.56), W = T.group(root, sx * 0.95, p[1] + 0.7, p[2]); wings.push([W, sx]);
      const sh = [0, 0, 0], el = [sx * 2.6, 0.9, 0.3], wr = [sx * 4.6, 0.4, -0.2];
      bar(W, sh, el, 0.34, 0.34, skin, true); bar(W, el, wr, 0.26, 0.26, skin, true); W.add(T.mesh(new THREE.SphereGeometry(0.2, 6, 4), skin, ...el));
      const thumb = facetHorn(0.45, 0.08, 4, 0.5, 3); paint(thumb, hornM); thumb.position.set(...wr); thumb.rotation.set(0.3, 0, -sx * 0.6); W.add(thumb);
      const tips = [[sx * 8.4, 1.2, -0.9], [sx * 8.0, -0.3, -2.6], [sx * 6.6, -1.3, -4.2], [sx * 4.6, -1.8, -5.2]];
      tips.forEach((tp, i) => { const mid = [wr[0] + (tp[0] - wr[0]) * 0.5, wr[1] + (tp[1] - wr[1]) * 0.5 + 0.15, wr[2] + (tp[2] - wr[2]) * 0.5];
        bar(W, wr, mid, 0.16 - i * 0.015, 0.16 - i * 0.015, skin, true); bar(W, mid, tp, 0.12 - i * 0.015, 0.12 - i * 0.015, skin, true); });
      // panels: wrist -> tip i -> scallop -> tip i+1; the last one closes back to the body
      const edge = [[sx * 2.2, -0.9, -3.4], [sx * 0.4, -0.3, -2.2]];
      const inner = (A, B, k) => [A[0] + (B[0] - A[0]) * 0.5 + (wr[0] - (A[0] + B[0]) / 2) * k, A[1] + (B[1] - A[1]) * 0.5 + (wr[1] - (A[1] + B[1]) / 2) * k, A[2] + (B[2] - A[2]) * 0.5 + (wr[2] - (A[2] + B[2]) / 2) * k];
      for (let i = 0; i < tips.length - 1; i++) membrane(W, [wr, tips[i], inner(tips[i], tips[i + 1], 0.18), tips[i + 1]], mem);
      membrane(W, [wr, tips[3], inner(tips[3], edge[0], 0.15), edge[0], edge[1], sh, el], mem);
      for (const tp of tips) { const v1 = [wr[0] + (tp[0] - wr[0]) * 0.3, wr[1] + (tp[1] - wr[1]) * 0.3 - 0.02, wr[2] + (tp[2] - wr[2]) * 0.3];   // veins branching off each finger
        const off = [(tp[0] - wr[0]) * 0.75 + wr[0], tp[1] * 0.6 - 0.35, (tp[2] - wr[2]) * 0.75 + wr[2] - 0.5]; bar(W, v1, off, 0.04, 0.04, plateM); }
      for (const tp of tips) { const cl = facetHorn(0.3, 0.06, 4, 0.4, 3); paint(cl, hornM); cl.position.set(...tp); cl.rotation.set(-0.6, 0, -sx * 1.3); W.add(cl); } }
    const throat = new THREE.PointLight(gc, 0, 10, 1.6); head.add(throat); throat.position.set(0, -0.3, 1.4);
    const mouthS = T.group(head, 0, -0.35, 2.4); g.userData.sockets = { mouth: mouthS, head, chest };
    root.traverse((m) => { if (m.isMesh) m.castShadow = true; });
    T.animate(g, (t) => {
      const fl = o.flap ?? 1, wa = Math.sin(t * 2.2 * fl);
      for (const [W, sx] of wings) W.rotation.set(0.05, sx * 0.1, sx * (o.fly ? 0.2 + 0.55 * wa : 0.35 + 0.12 * wa));
      root.position.y = (o.fly ? 1.5 + 0.5 * -wa : 0) + 0.06 * Math.sin(t * 1.4);
      for (const [sg, p, u] of seg) { sg.position.x = p[0] + Math.sin(t * 1.3 - u * 5) * 0.3 * (1 - u); sg.rotation.y = Math.cos(t * 1.3 - u * 5) * 0.1 * (1 - u); }
      head.rotation.set(-0.1 + 0.06 * Math.sin(t * 0.9), 0.18 * Math.sin(t * 0.6), 0);
      const rr = o.roar ? Math.max(0, Math.sin(Math.min(Math.PI, Math.max(0, t - (o.roarT ?? 0)) * 2.2))) : 0;
      jaw.rotation.x = 0.1 + 0.55 * rr; throat.intensity = 8 + 40 * rr; fire.emissiveIntensity = 2.5 + 4 * rr + 0.6 * Math.sin(t * 4);
      legs.forEach((L, i) => { L.rotation.x = 0.06 * Math.sin(t * 1.1 + i); }); glowMem(); });
  };

  // ---------------------------------------------------------------- griffin: eagle front (faceted beak, feather crest, chest feather plates, talons) and lion back
  // (paws, tail with a tuft), wings made of three layers of blocky feathers (coverts, secondaries, long primaries) that fan out.
  // o: color (feathers), color2 (lion body), beak, size, flap, fly, screech ("<phrase>")
  X.props.greatgriffin = (g, o) => {
    const S = o.size || 1, fc = new THREE.Color(o.color || "#8a5a2b"), feather = M(fc.getStyle(), { r: 0.75 }), featherD = M(fc.clone().multiplyScalar(0.7).getStyle(), { r: 0.75 });
    const white = M("#f1ece0", { r: 0.8 }), lion = M(o.color2 || "#c9a15a", { r: 0.8 }), lionD = M(new THREE.Color(o.color2 || "#c9a15a").multiplyScalar(0.75).getStyle(), { r: 0.85 });
    const beak = M(o.beak || "#f2b632", { r: 0.4 }), claw = M("#2a2520", { r: 0.5 }), eyeM = M("#000", { e: "#ffcc33", ei: 4 });
    const root = T.group(g, 0, 0, 0); root.scale.setScalar(S * 1.3);
    // lion body and back legs
    const bodyG = T.group(root, 0, 2.6, 0);
    bodyG.add(T.mesh(T.rbox(2.0, 1.7, 3.6, 0.3, 4), lion, 0, 0, -0.6)); bodyG.add(T.mesh(T.rbox(1.6, 0.4, 3.0, 0.1, 3), lionD, 0, -0.8, -0.6));
    for (let k = 0; k < 6; k++) bodyG.add(T.mesh(T.rbox(1.8 - k * 0.05, 0.12, 0.3, 0.04, 3), lionD, 0, 0.86, -2 + k * 0.5));   // fur ridges
    const legs = [];
    for (const sx of [-1, 1]) { const L = T.group(bodyG, sx * 0.75, -0.6, -1.8); legs.push(L); L.add(T.mesh(T.rbox(0.7, 1.4, 1.0, 0.15, 4), lion, 0, -0.5, 0));
      L.add(T.mesh(T.rbox(0.45, 1.0, 0.5, 0.1, 3), lion, 0, -1.5, 0.15)); L.add(T.mesh(T.rbox(0.6, 0.3, 0.75, 0.08, 3), lion, 0, -2.0, 0.35));
      for (let k = -1; k <= 1; k++) L.add(T.mesh(T.box(0.14, 0.12, 0.12), claw, k * 0.2, -2.1, 0.75)); }
    const tail = T.group(bodyG, 0, 0.3, -2.4); for (let k = 0; k < 7; k++) tail.add(T.mesh(T.rbox(0.22, 0.22, 0.5, 0.05, 3), lion, 0, -k * 0.18, -k * 0.42));
    for (let k = 0; k < 5; k++) { const tf = T.mesh(T.rbox(0.18, 0.5, 0.18, 0.04, 3), featherD, (k - 2) * 0.1, -1.35, -3.0 - (k % 2) * 0.1); tf.rotation.z = (k - 2) * 0.3; tail.add(tf); }   // tuft
    // eagle chest: overlapping feather plates
    const chestG = T.group(root, 0, 3.0, 1.2);
    for (let r = 0; r < 5; r++) for (let c = -2; c <= 2; c++) { const fp = T.mesh(T.rbox(0.45, 0.42, 0.12, 0.05, 3), r < 2 ? white : (c + r) % 2 ? feather : featherD, c * 0.36, 0.9 - r * 0.38, 0.55 + Math.abs(c) * -0.08 - r * 0.02); fp.rotation.x = 0.25; chestG.add(fp); }
    chestG.add(T.mesh(T.rbox(1.9, 2.2, 1.2, 0.3, 4), feather, 0, 0.2, -0.1));
    // front legs with talons
    for (const sx of [-1, 1]) { const L = T.group(root, sx * 0.7, 2.2, 1.3); legs.push(L); L.add(T.mesh(T.rbox(0.55, 1.2, 0.6, 0.12, 4), feather, 0, -0.3, 0));
      L.add(T.mesh(T.rbox(0.3, 1.1, 0.3, 0.06, 3), beak, 0, -1.3, 0.05));
      for (let k = -1; k <= 1; k++) { const tl = facetHorn(0.4, 0.06, 4, 0.5, 4); paint(tl, claw); tl.position.set(k * 0.16, -1.85, 0.15); tl.rotation.x = 1.3; L.add(tl); }
      const back = facetHorn(0.3, 0.05, 4, 0.5, 3); paint(back, claw); back.position.set(0, -1.85, -0.1); back.rotation.x = -1.3; L.add(back); }
    // head: white feathers, faceted hooked beak, crest
    const head = T.group(root, 0, 5.0, 1.6);
    head.add(T.mesh(T.rbox(1.1, 1.1, 1.2, 0.2, 4), white, 0, 0, 0));
    for (let k = 0; k < 6; k++) { const cr = T.mesh(T.rbox(0.16, 0.6 - k * 0.05, 0.12, 0.04, 3), k % 2 ? white : feather, (k - 2.5) * 0.15, 0.55, -0.45 - Math.abs(k - 2.5) * 0.05); cr.rotation.x = -0.7; head.add(cr); }   // crest
    const bk = facetHorn(0.8, 0.28, 4, 0.5, 4); paint(bk, beak); bk.position.set(0, -0.05, 0.55); bk.rotation.x = 1.45; head.add(bk);
    head.add(T.mesh(T.rbox(0.5, 0.2, 0.45, 0.05, 3), beak, 0, -0.32, 0.7));
    for (const sx of [-1, 1]) { head.add(T.mesh(T.box(0.2, 0.18, 0.05), eyeM, sx * 0.35, 0.15, 0.6)); head.add(T.mesh(T.box(0.3, 0.08, 0.06), featherD, sx * 0.35, 0.3, 0.6)); }
    // wings: three layers of feathers fanned along an arm
    const wings = [];
    for (const sx of [-1, 1]) { const W = T.group(root, sx * 0.9, 3.8, 0.6); wings.push([W, sx]);
      bar(W, [0, 0, 0], [sx * 2.4, 0.5, -0.3], 0.4, 0.3, feather, true); bar(W, [sx * 2.4, 0.5, -0.3], [sx * 4.4, 0.3, -0.8], 0.3, 0.22, feather, true);
      const layers = [[9, 1.0, white, 0.18], [10, 1.8, feather, 0.1], [9, 3.0, featherD, 0.02]];   // [count, length, mat, y]
      layers.forEach(([n, len, mat, yy], li) => { for (let k = 0; k < n; k++) { const u = k / (n - 1), ax = sx * (0.5 + u * 3.9), az = -0.2 - u * 0.6;
        const ang = (li === 2 ? -0.2 - u * 0.9 : -0.1 - u * 0.5), L2 = len * (li === 2 ? 0.7 + u * 0.6 : 1);
        const fg = T.group(W, ax, 0.45 - u * 0.15 + yy, az); fg.rotation.set(-0.45 - li * 0.1, sx * ang, 0, 'YXZ');
        fg.add(T.mesh(T.rbox(0.5, 0.07, L2, 0.025, 2), mat, 0, 0, -L2 / 2)); fg.add(T.mesh(T.box(0.04, 0.07, L2 * 0.9), featherD, 0, 0.01, -L2 / 2)); } }); }
    g.userData.sockets = { mouth: T.group(head, 0, -0.2, 1.3), head, chest: T.group(chestG, 0, 0, 0.6) };
    root.traverse((m) => { if (m.isMesh) m.castShadow = true; });
    T.animate(g, (t) => {
      const wa = Math.sin(t * 2.6 * (o.flap ?? 1));
      for (const [W, sx] of wings) W.rotation.set(0, sx * 0.15, sx * (o.fly ? 0.15 + 0.6 * wa : 0.45 + 0.1 * wa));
      root.position.y = (o.fly ? 1.5 - 0.5 * wa : 0) + 0.05 * Math.sin(t * 1.5);
      const sc = o.screech ? Math.max(0, Math.sin(Math.min(Math.PI, Math.max(0, t - (o.screechT ?? 0)) * 2.5))) : 0;
      head.rotation.set(-0.15 * sc + 0.05 * Math.sin(t * 0.8), 0.25 * Math.sin(t * 0.5), 0); tail.rotation.y = 0.3 * Math.sin(t * 1.2);
      legs.forEach((L, i) => { L.rotation.x = 0.05 * Math.sin(t * 1.2 + i); }); });
  };
  // showcase camera for creature test renders (tools only): window.__SHOW = {id, r, h, ty, ang, fov} orbits the prop <id> of the current shot
  T.onFrame((c, ph) => { const sh = typeof window !== "undefined" && window.__SHOW; if (ph !== "post" || !sh) return;
    const pr = (c.shot && c.shot.props && c.shot.props[sh.id]) || (T.ctx && T.ctx.s && T.ctx.s.props && T.ctx.s.props[sh.id]); if (!pr) return; const w = new THREE.Vector3(); pr.g.getWorldPosition(w);
    T.cam.position.set(w.x + Math.sin(sh.ang) * sh.r, w.y + sh.h, w.z + Math.cos(sh.ang) * sh.r); T.cam.lookAt(w.x, w.y + sh.ty, w.z);
    if (sh.fov) { T.cam.fov = sh.fov; T.cam.updateProjectionMatrix(); } c._tgt = [w.x, w.y + sh.ty, w.z]; });
})();


/* Batch 5 (set dressing): every place gets small detail around where the action is, found by looking at the set itself.
   Rays from above find the floors: grass gets tufts of blocky blades, flowers and clover; sand gets pebbles, clumps and
   footprint dents; stone and tiles get pebbles, moss between the slabs, broken chips and cracks; wood gets planks' nails and dust;
   snow gets lumps and ice chips. Rays sideways find the walls: loose bricks sticking out, moss, ivy strands and cracks.
   Dust motes float in the light everywhere. Off with T.DRESS = false or "dress": false on a shot. */
(function () {
  const T = window.TOWN, M = (c, o) => T.mat(c, o);
  const done = new Map();
  const merge = (parts) => {   // [[geometry, x, y, z, rx, ry, rz, sx, sy, sz]] -> one geometry
    const pos = [], nor = [], idx = []; let off = 0; const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), nm = new THREE.Matrix3();
    for (const [g0, x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1] of parts) { const g = g0.index ? g0 : g0; q.setFromEuler(e.set(rx, ry, rz)); m4.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(sx, sy, sz)); nm.getNormalMatrix(m4);
      const p = g.attributes.position, n = g.attributes.normal, v = new THREE.Vector3();
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m4); pos.push(v.x, v.y, v.z); v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); nor.push(v.x, v.y, v.z); }
      const ix = g.index ? g.index.array : [...Array(p.count).keys()]; for (const i of ix) idx.push(i + off); off += p.count; }
    const out = new THREE.BufferGeometry(); out.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); out.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)); out.setIndex(idx); return out; };
  const B = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  // the pieces (each one geometry, drawn many times with a colour per copy)
  let G = null;
  const geos = () => G || (G = {
    tuft: merge([[B(0.06, 0.5, 0.06), 0, 0.25, 0, 0, 0, 0.18], [B(0.06, 0.4, 0.06), 0.08, 0.2, 0.04, 0.1, 0, -0.3], [B(0.06, 0.36, 0.06), -0.07, 0.18, -0.05, -0.2, 0, 0.35], [B(0.05, 0.3, 0.05), 0.02, 0.15, -0.09, 0.3, 0, 0.1], [B(0.05, 0.42, 0.05), -0.03, 0.21, 0.08, -0.25, 0, -0.12]]),
    flower: merge([[B(0.04, 0.34, 0.04), 0, 0.17, 0], [B(0.16, 0.05, 0.16), 0, 0.35, 0, 0, 0.78, 0], [B(0.1, 0.07, 0.1), 0, 0.37, 0]]),
    clover: merge([[B(0.12, 0.03, 0.12), 0.06, 0.03, 0], [B(0.12, 0.03, 0.12), -0.05, 0.03, 0.05, 0, 0.6, 0], [B(0.12, 0.03, 0.12), -0.02, 0.03, -0.07, 0, 1.1, 0]]),
    pebble: new THREE.DodecahedronGeometry(0.12, 0),
    chip: merge([[B(0.3, 0.06, 0.22), 0, 0.03, 0, 0, 0.3, 0.05]]),
    clump: merge([[B(0.28, 0.1, 0.24), 0, 0.05, 0], [B(0.16, 0.14, 0.14), 0.05, 0.09, 0.02, 0, 0.5, 0]]),
    moss: merge([[B(0.5, 0.025, 0.36), 0, 0.012, 0], [B(0.3, 0.03, 0.22), 0.18, 0.015, 0.1, 0, 0.7, 0]]),
    crack: merge([[B(0.5, 0.012, 0.035), 0, 0.006, 0, 0, 0.3, 0], [B(0.35, 0.012, 0.03), 0.38, 0.006, 0.12, 0, -0.5, 0], [B(0.25, 0.012, 0.025), -0.32, 0.006, -0.05, 0, 0.9, 0]]),
    leaf: merge([[B(0.16, 0.015, 0.1), 0, 0.008, 0, 0, 0.4, 0]]),
    snow: merge([[B(0.4, 0.14, 0.34), 0, 0.07, 0], [B(0.2, 0.1, 0.2), 0.12, 0.15, 0.05]]),
    brick: B(0.5, 0.22, 0.22),
    wallmoss: merge([[B(0.5, 0.36, 0.03), 0, 0, 0], [B(0.3, 0.24, 0.035), 0.24, -0.2, 0.004]]),
    ivy: merge([[B(0.05, 1.6, 0.04), 0, -0.8, 0], [B(0.2, 0.14, 0.04), 0.08, -0.3, 0.01], [B(0.18, 0.13, 0.04), -0.09, -0.7, 0.01], [B(0.2, 0.14, 0.04), 0.07, -1.1, 0.01], [B(0.16, 0.12, 0.04), -0.07, -1.45, 0.01]]),
    wcrack: merge([[B(0.03, 0.5, 0.02), 0, 0, 0, 0, 0, 0.3], [B(0.03, 0.35, 0.02), 0.1, -0.35, 0, 0, 0, -0.4], [B(0.025, 0.25, 0.02), -0.08, 0.3, 0, 0, 0, 0.8]]),
  });
  const matCache = {}; const baseM = (k, rough) => matCache[k] || (matCache[k] = new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: rough }));
  // what a floor is made of, from its colour
  const avgCache = new WeakMap();
  const texAvg = (tx) => { if (avgCache.has(tx)) return avgCache.get(tx); let c = null; try { const im = tx.image; const cv = T.canvas(8, 8), g = cv.getContext("2d"); g.drawImage(im, 0, 0, 8, 8); const d = g.getImageData(0, 0, 8, 8).data; let r = 0, gg = 0, b = 0; for (let i = 0; i < d.length; i += 4) { r += d[i]; gg += d[i + 1]; b += d[i + 2]; } c = new THREE.Color(r / 16320, gg / 16320, b / 16320); } catch (e) { c = null; } avgCache.set(tx, c); return c; };
  const pixCache = new WeakMap();   // the texture's colour where the ray landed (a floor texture can paint both a path and grass)
  const texAt = (tx, uv) => { let P = pixCache.get(tx); if (P === undefined) { try { const cv = T.canvas(64, 64), g = cv.getContext("2d"); g.drawImage(tx.image, 0, 0, 64, 64); P = g.getImageData(0, 0, 64, 64).data; } catch (e) { P = null; } pixCache.set(tx, P); }
    if (!P || !uv) return null; const u0 = uv.clone(); tx.updateMatrix(); u0.applyMatrix3(tx.matrix); let u = u0.x - Math.floor(u0.x), v = u0.y - Math.floor(u0.y); if (tx.flipY) v = 1 - v;
    const i = (Math.min(63, Math.floor(v * 64)) * 64 + Math.min(63, Math.floor(u * 64))) * 4; return new THREE.Color(P[i] / 255, P[i + 1] / 255, P[i + 2] / 255); };
  const kindOf = (mat, uv) => { if (!mat || !mat.color) return null; const c = mat.color.clone(); if (mat.map && mat.map.image) { const a = (uv && texAt(mat.map, uv)) || texAvg(mat.map); if (a) c.multiply(a); }
    const hsl = {}; c.getHSL(hsl); const h = hsl.h * 360, s = hsl.s, l = hsl.l;
    if (l > 0.82 && s < 0.25) return "snow";
    if (h > 65 && h < 190 && s > 0.15 && l > 0.08) return "grass";
    if (h > 30 && h < 60 && s > 0.3 && l > 0.45) return "sand";
    if (h > 15 && h < 45 && s > 0.25 && l < 0.45) return "wood";
    if (s < 0.22) return "stone";
    return null; };
  const blocked = (o) => { for (let p = o; p; p = p.parent) { if (!p.visible) return true; const u = p.userData || {}; if (u.actor || u.prop || u.dress) return true; if (p === T.sky || p === T.clouds || p === T.stars || p === T.moon) return true; } return false; };
  const candidates = (center, R) => { const list = [], v = new THREE.Vector3(), bx = new THREE.Box3();
    T.scene.traverse((o) => { if (!o.isMesh || o.isInstancedMesh) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!m || m.transparent || m.blending === THREE.AdditiveBlending || m.isMeshBasicMaterial) return;
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); v.copy(o.geometry.boundingSphere.center).applyMatrix4(o.matrixWorld); const rr = o.geometry.boundingSphere.radius * o.matrixWorld.getMaxScaleOnAxis();
      if (Math.hypot(v.x - center.x, v.z - center.z) - rr > R) return; if (blocked(o)) return; list.push(o); });
    return list; };
  const palette = {
    grass: ["#4f8f3a", "#5fa544", "#3f7a31", "#6bb04c", "#4a8a2e"], flower: ["#ffd23f", "#ff6b9a", "#ffffff", "#9b7bff", "#ff8a3d"], sand: ["#c9a66b", "#b8925a", "#d8bb82", "#a98850"],
    stone: ["#8b8780", "#9a968f", "#77736c", "#a7a39b"], moss: ["#4f6b3a", "#5d7d40", "#3f5a30"], dark: ["#2b2724", "#3a342f"], wood: ["#6b4a2e", "#5a3d25"], snow: ["#f4f8ff", "#e6eefa"], leaf: ["#b5651d", "#d4a017", "#8b4513", "#a0522d"] };
  const pick = (arr, r) => arr[Math.floor(r * arr.length) % arr.length];
  const INDOOR = new Set(["greathall", "dungeon", "portalroom", "hall", "library", "throne", "study", "royallib", "shopIn", "jewelIn", "classroom", "living", "office", "awakening"]);
  function dress(shotKey, center, placeName) {
    const grp = new THREE.Group(); grp.userData.dress = 1; T.scene.add(grp);
    const R = 26, meshes = candidates(center, R + 4); if (!meshes.length) return grp;
    const rc = new THREE.Raycaster(), rng = T.rng(7 + shotKey.length * 31 + Math.round(center.x * 7 + center.z * 13));
    const inst = {}; const put = (kind, mat, m4, col) => { (inst[kind] || (inst[kind] = { mat, list: [] })).list.push([m4.clone(), new THREE.Color(col)]); };
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), tmpN = new THREE.Vector3(), sc = new THREE.Vector3();
    const place = (kind, mat, p, n, s, yaw, col, tilt = 0) => { q.setFromUnitVectors(up, n); const qy = new THREE.Quaternion().setFromAxisAngle(up, yaw); q.multiply(qy); if (tilt) q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), tilt)); sc.set(s, s, s); m4.compose(p, q, sc); put(kind, mat, m4, col); };
    // indoors = something overhead: no moss, leaves or grass there
    rc.set(new THREE.Vector3(center.x, center.y + 2.5, center.z), new THREE.Vector3(0, 1, 0)); rc.far = 40; const indoor = INDOOR.has(placeName) || rc.intersectObjects(meshes, false).length > 0;
    // floors
    const N = 900;
    for (let i = 0; i < N; i++) { const a = rng() * 6.283, r = Math.sqrt(rng()) * R, x = center.x + Math.cos(a) * r, z = center.z + Math.sin(a) * r;
      rc.set(new THREE.Vector3(x, center.y + 40, z), new THREE.Vector3(0, -1, 0)); rc.far = 80; const hit = rc.intersectObjects(meshes, false)[0]; if (!hit || !hit.face) continue;
      tmpN.copy(hit.face.normal).transformDirection(hit.object.matrixWorld); if (tmpN.y < 0.85) continue;
      const mat = Array.isArray(hit.object.material) ? hit.object.material[hit.face.materialIndex || 0] : hit.object.material; const k = kindOf(mat, hit.uv); if (!k) continue;
      const p = hit.point.clone(); p.y += 0.005; const yaw = rng() * 6.283, u = rng();
      if (k === "grass") { if (u < 0.7) place("tuft", baseM("tuft", 0.8), p, tmpN, 0.7 + rng() * 0.8, yaw, pick(palette.grass, rng())); else if (u < 0.82) place("flower", baseM("flower", 0.6), p, tmpN, 0.8 + rng() * 0.6, yaw, pick(palette.flower, rng()));
        else if (u < 0.93) place("clover", baseM("clover", 0.8), p, tmpN, 1 + rng(), yaw, pick(palette.grass, rng())); else place("pebble", baseM("pebble", 0.9), p, tmpN, 0.6 + rng() * 0.9, yaw, pick(palette.stone, rng()), rng()); }
      else if (k === "sand") { if (u < 0.55) place("pebble", baseM("pebble", 0.9), p, tmpN, 0.5 + rng() * 0.8, yaw, pick(palette.stone, rng()), rng()); else if (u < 0.9) place("clump", baseM("clump", 0.95), p, tmpN, 0.6 + rng() * 0.8, yaw, pick(palette.sand, rng())); else place("tuft", baseM("tuft", 0.8), p, tmpN, 0.5 + rng() * 0.4, yaw, "#9a8a4a"); }
      else if (k === "stone") { if (indoor && rng() < 0.92) continue;
        if (u < 0.4) place("pebble", baseM("pebble", 0.9), p, tmpN, 0.5 + rng() * 0.8, yaw, pick(palette.stone, rng()), rng()); else if (u < 0.66) place("chip", baseM("chip", 0.9), p, tmpN, 0.7 + rng() * 0.8, yaw, pick(palette.stone, rng()));
        else if (indoor ? u < 0.9 : u < 0.8) { if (indoor) place("chip", baseM("chip", 0.9), p, tmpN, 0.5 + rng() * 0.5, yaw, pick(palette.stone, rng())); else place("moss", baseM("moss", 1), p, tmpN, 0.6 + rng() * 1.0, yaw, pick(palette.moss, rng())); } else place("crack", baseM("crack", 1), p, tmpN, 0.8 + rng() * 1.2, yaw, pick(palette.dark, rng())); }
      else if (k === "wood") { if (indoor && rng() < 0.6) continue;
        if (u < 0.5 && !indoor) place("leaf", baseM("leaf", 0.9), p, tmpN, 1 + rng(), yaw, pick(palette.leaf, rng())); else if (u < 0.75) place("crack", baseM("crack", 1), p, tmpN, 0.6 + rng() * 0.6, yaw, pick(palette.dark, rng())); else place("chip", baseM("chip", 0.9), p, tmpN, 0.4 + rng() * 0.4, yaw, pick(palette.wood, rng())); }
      else if (k === "snow") { if (u < 0.7) place("snow", baseM("snow", 0.9), p, tmpN, 0.6 + rng() * 0.9, yaw, pick(palette.snow, rng())); else place("pebble", baseM("pebble", 0.2), p, tmpN, 0.5 + rng() * 0.6, yaw, "#cfe8ff", rng()); } }
    // walls: rays outwards from the middle at several heights
    for (let i = 0; i < 360; i++) { const a = rng() * 6.283, y = center.y + 0.4 + rng() * 7, dir = new THREE.Vector3(Math.cos(a), 0, Math.sin(a));
      rc.set(new THREE.Vector3(center.x, y, center.z), dir); rc.far = R + 6; const hit = rc.intersectObjects(meshes, false)[0]; if (!hit || !hit.face) continue;
      tmpN.copy(hit.face.normal).transformDirection(hit.object.matrixWorld); if (Math.abs(tmpN.y) > 0.3) continue;
      const mat = Array.isArray(hit.object.material) ? hit.object.material[hit.face.materialIndex || 0] : hit.object.material; const k = kindOf(mat); if (k !== "stone" && k !== "sand" && k !== "wood") continue;
      const p = hit.point.clone().addScaledVector(tmpN, 0.01), yaw = Math.atan2(tmpN.x, tmpN.z), u = rng();
      q.setFromAxisAngle(up, yaw); const s = 0.8 + rng() * 0.7; sc.set(s, s, s);
      if (u < 0.35) { const pb = p.clone().addScaledVector(tmpN, 0.06); m4.compose(pb, q, sc.set(1, 1, 1)); const c = mat.color.clone(); if (mat.map) { const av = texAvg(mat.map); if (av) c.multiply(av); } c.multiplyScalar(0.85 + rng() * 0.3); put("brick", baseM("brick", 0.9), m4, c.getStyle()); }
      else if (u < 0.6 && !indoor) { m4.compose(p, q, sc); put("wallmoss", baseM("wallmoss", 1), m4, pick(palette.moss, rng())); }
      else if (u < 0.78 && y > center.y + 2.5 && !indoor) { m4.compose(p, q, sc); put("ivy", baseM("ivy", 0.8), m4, pick(palette.grass, rng())); }
      else { m4.compose(p, q, sc); put("wcrack", baseM("wcrack", 1), m4, pick(palette.dark, rng())); } }
    const gg = geos();
    for (const [k, v] of Object.entries(inst)) { const im = new THREE.InstancedMesh(gg[k], v.mat, v.list.length); v.list.forEach(([mm, c], i) => { im.setMatrixAt(i, mm); im.setColorAt(i, c); });
      im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; im.castShadow = k === "brick" || k === "tuft" || k === "pebble" || k === "clump" || k === "snow"; im.receiveShadow = true; im.frustumCulled = false; grp.add(im); }
    return grp;
  }
  // dust motes drifting in the light near the camera
  const motes = []; let moteG = null;
  T.onBoot(() => { moteG = new THREE.Group(); moteG.userData.dress = 1; T.scene.add(moteG); const mm = new THREE.MeshBasicMaterial({ color: "#fff6dc", transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending });
    for (let i = 0; i < 45; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.014, 0.014), mm); m.userData.k = i; moteG.add(m); motes.push(m); } });
  const fw = new THREE.Vector3();
  T.onFrame((c, ph) => { if (ph !== "post") return; const s = c.shot; if (!s) return;
    const off = T.DRESS === false || (s.data && s.data.dress === false);
    for (const [k, g] of done) g.visible = false;
    if (moteG) moteG.visible = !off;
    if (off) return;
    const key = s.id || String(s.idx);
    if (!done.has(key)) { const tg = c._tgt ? new THREE.Vector3(c._tgt[0], 0, c._tgt[2]) : new THREE.Vector3(); tg.y = 0; T.scene.updateMatrixWorld(true); done.set(key, dress(key, tg, s.data && s.data.place)); }
    done.get(key).visible = true;
    if (moteG) { T.cam.getWorldDirection(fw); const base = T.cam.position.clone().addScaledVector(fw, 6); const t = c.T;
      for (const m of motes) { const k = m.userData.k; m.position.set(base.x + (T.hash(k, 1) - 0.5) * 9 + Math.sin(t * 0.3 + k) * 0.4, base.y + (T.hash(k, 2) - 0.5) * 7 + Math.sin(t * 0.21 + k * 2) * 0.5, base.z + (T.hash(k, 3) - 0.5) * 9 + Math.cos(t * 0.25 + k) * 0.4); m.rotation.set(t + k, t * 0.7, 0); } } });
})();

/* Batch 6 (showcase interiors): three castle/dungeon sets built like modern showcase builds: bevelled blocks, stone trims,
   fluted pilasters, exposed beams, deep window reveals with stained glass and light shafts, warm torches and candles,
   and lived-in clutter. greathall (X 5200): the castle dining hall. dungeon (X 5400): vaulted cells under the castle.
   portalroom (X 5600): a round chamber around a great rune portal. */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o), ADD = THREE.AdditiveBlending;
  const box = (p, w, h, d, mat, x, y, z, r = 0.06) => { const m = T.mesh(r > 0 ? T.rbox(w, h, d, r, 2) : T.box(w, h, d), mat, x, y, z); p.add(m); return m; };
  const cyl = (p, rt, rb, h, mat, x, y, z, s = 12) => { const m = T.mesh(T.cyl(rt, rb, h, s), mat, x, y, z); p.add(m); return m; };
  function set(name, Xpos, size) { const g = T.group(T.scene, Xpos, 0, 0); T.reg(g); g.userData.size = size; g.userData.furniture = []; T.WORLD.rooms[name] = g; return g; }
  const solid = (g, o) => { g.updateMatrixWorld(true); g.userData.furniture.push(new THREE.Box3().setFromObject(o)); return o; };
  const glowTex = (() => { const c = T.canvas(128, 128), g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.35, "rgba(255,255,255,0.4)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return T.tex(c); })();
  const glow = (p, col, x, y, z, s, op = 1) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, blending: ADD, depthWrite: false, transparent: true, opacity: op })); sp.position.set(x, y, z); sp.scale.set(s, s, 1); p.add(sp); return sp; };
  const shaftTex = (() => { const c = T.canvas(64, 256), g = c.getContext("2d"), gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, "rgba(255,255,255,0.9)"); gr.addColorStop(0.6, "rgba(255,255,255,0.35)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 256);
    const sg = g.createLinearGradient(0, 0, 64, 0); sg.addColorStop(0, "rgba(0,0,0,1)"); sg.addColorStop(0.2, "rgba(0,0,0,0)"); sg.addColorStop(0.8, "rgba(0,0,0,0)"); sg.addColorStop(1, "rgba(0,0,0,1)");
    g.globalCompositeOperation = "destination-out"; g.fillStyle = sg; g.fillRect(0, 0, 64, 256); return T.tex(c); })();
  // a beam of light from a window: a long soft quad, crossed with a second one so it reads from any side
  const shaft = (p, from, to, w, col, op = 0.22) => { const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to), d = b.clone().sub(a), L = d.length();
    const mat = new THREE.MeshBasicMaterial({ map: shaftTex, color: col, transparent: true, opacity: op, blending: ADD, depthWrite: false, side: THREE.DoubleSide, fog: false });
    const gg = T.group(p, 0, 0, 0); gg.position.copy(a).addScaledVector(d, 0.5); gg.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), d.normalize());
    for (const ry of [0, Math.PI / 2]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, L), mat); m.rotation.y = ry; gg.add(m); } return gg; };
  // a torch with an animated flame; real light only when light = true (lights are expensive)
  const flames = [];
  const flame = (p, x, y, z, s = 1, light = false, col = "#ffb347") => { const fg = T.group(p, x, y, z);
    const inner = T.mesh(new THREE.OctahedronGeometry(0.16 * s, 0), M("#fff2c0", { e: "#ffe08a", ei: 4 }), 0, 0.12 * s, 0); fg.add(inner);
    const outer = T.mesh(new THREE.OctahedronGeometry(0.26 * s, 0), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.75, blending: ADD, depthWrite: false }), 0, 0.2 * s, 0); fg.add(outer);
    glow(fg, col, 0, 0.25 * s, 0, 2.2 * s, 0.9); let l = null; if (light) { l = new THREE.PointLight(col, 18 * s, 14 * s, 1.6); l.position.set(0, 0.4 * s, 0); fg.add(l); }
    flames.push([inner, outer, l, flames.length, s]); return fg; };
  const sconce = (p, x, y, z, ry, light) => { const sg = T.group(p, x, y, z); sg.rotation.y = ry; const iron = M("#2b2622", { m: 0.6, r: 0.5 });
    box(sg, 0.3, 0.6, 0.12, iron, 0, 0, 0, 0.02); box(sg, 0.1, 0.1, 0.7, iron, 0, -0.1, 0.35, 0.02); box(sg, 0.1, 0.5, 0.1, iron, 0, 0.12, 0.68, 0.02);
    cyl(sg, 0.22, 0.14, 0.3, iron, 0, 0.45, 0.68, 8); for (const a of [0, 1.57, 3.14, 4.71]) box(sg, 0.04, 0.3, 0.04, iron, Math.cos(a) * 0.2, 0.62, 0.68 + Math.sin(a) * 0.2, 0);
    flame(sg, 0, 0.62, 0.68, 1.1, light); return sg; };
  const candle = (p, x, y, z, h = 0.45, light = false) => { cyl(p, 0.07, 0.08, h, M("#f4ecd8", { r: 0.7 }), x, y + h / 2, z, 8); flame(p, x, y + h + 0.02, z, 0.35, light); };
  T.onFrame((c, ph) => { if (ph !== "post") return; const t = c.T || 0;
    for (const [a, b, l, k, s] of flames) { const f = 1 + 0.18 * Math.sin(t * 13 + k * 1.7) + 0.1 * Math.sin(t * 23 + k); a.scale.set(1, f * 1.4, 1); b.scale.set(1 / f, f * 1.6, 1 / f); b.rotation.y = t * 2 + k; if (l) l.intensity = 18 * s * (0.85 + 0.15 * f); } });
  // fluted pilaster / column: core + shallow grooves + base and capital
  const pilaster = (p, x, z, h, ry, stone, dark) => { const pg = T.group(p, x, 0, z); pg.rotation.y = ry;
    box(pg, 1.6, 0.6, 0.9, stone, 0, 0.3, 0, 0.05); box(pg, 1.4, 0.3, 0.8, dark, 0, 0.75, 0, 0.04);
    box(pg, 1.1, h - 2.2, 0.6, stone, 0, h / 2, 0, 0.04); for (const gx of [-0.3, 0, 0.3]) box(pg, 0.1, h - 2.6, 0.08, dark, gx, h / 2, 0.31, 0);
    box(pg, 1.5, 0.35, 0.85, dark, 0, h - 0.95, 0, 0.04); box(pg, 1.7, 0.45, 0.95, stone, 0, h - 0.55, 0, 0.05); return pg; };
  const column = (p, x, z, h, r, stone, dark) => { const cg = T.group(p, x, 0, z);
    box(cg, r * 2.6, 0.5, r * 2.6, stone, 0, 0.25, 0, 0.05); cyl(cg, r * 1.15, r * 1.2, 0.4, dark, 0, 0.7, 0, 16);
    cyl(cg, r, r, h - 2, stone, 0, h / 2, 0, 16); for (let k = 0; k < 12; k++) { const a = k / 12 * 6.283; box(cg, 0.08, h - 2.4, 0.08, dark, Math.cos(a) * r * 0.98, h / 2, Math.sin(a) * r * 0.98, 0); }
    cyl(cg, r * 1.25, r * 1.05, 0.5, dark, 0, h - 0.75, 0, 16); box(cg, r * 2.8, 0.45, r * 2.8, stone, 0, h - 0.25, 0, 0.05); return cg; };
  // arched stone window in a wall facing +z (local): jambs, sill, voussoirs, stained glass, lead cames
  const glassTex = (cols, seed) => { const c = T.canvas(128, 256), x = c.getContext("2d"), r = T.rng(seed);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 8; j++) { x.fillStyle = cols[Math.floor(r() * cols.length)]; x.fillRect(i * 32, j * 32, 32, 32); }
    x.fillStyle = "#ffe27a"; x.beginPath(); x.arc(64, 70, 22, 0, 7); x.fill(); x.strokeStyle = "#1a1420"; x.lineWidth = 4;
    for (let i = 0; i <= 4; i++) { x.beginPath(); x.moveTo(i * 32, 0); x.lineTo(i * 32, 256); x.stroke(); } for (let j = 0; j <= 8; j++) { x.beginPath(); x.moveTo(0, j * 32); x.lineTo(128, j * 32); x.stroke(); }
    x.beginPath(); x.arc(64, 70, 22, 0, 7); x.stroke(); return T.tex(c); };
  const archWindow = (p, x, y, z, ry, w, h, stone, dark, gtex) => { const wg = T.group(p, x, y, z); wg.rotation.y = ry; const r = w / 2;
    box(wg, w + 1.2, 0.35, 0.9, stone, 0, -0.15, 0.2, 0.05); box(wg, w + 0.9, 0.2, 0.7, dark, 0, -0.42, 0.15, 0.03);   // sill
    for (const sx of [-1, 1]) { for (let k = 0; k < 4; k++) box(wg, 0.6, h / 4 - 0.06, 0.8, k % 2 ? dark : stone, sx * (r + 0.3), (k + 0.5) * h / 4, 0.1, 0.05); }   // jamb blocks
    for (let k = 0; k <= 8; k++) { const a = Math.PI * k / 8; const vb = box(wg, 0.62, 0.5, 0.8, k % 2 ? dark : stone, Math.cos(a) * (r + 0.3), h + Math.sin(a) * (r + 0.3), 0.1, 0.05); vb.rotation.z = a - Math.PI / 2; }   // voussoirs
    const gm = M("#ffffff", { map: gtex, e: "#ffffff", ei: 1.25, r: 0.2 });
    const pane = T.mesh(T.plane(w, h), gm, 0, h / 2, -0.15, { cast: false }); wg.add(pane);
    const top = T.mesh(new THREE.CircleGeometry(r, 20, 0, Math.PI), gm, 0, h, -0.15, { cast: false }); wg.add(top);
    box(wg, 0.08, h + r, 0.08, M("#2a2420", { m: 0.5 }), 0, (h + r) / 2, -0.1, 0); box(wg, w, 0.08, 0.08, M("#2a2420", { m: 0.5 }), 0, h * 0.55, -0.1, 0);
    return wg; };
  const banner = (p, x, y, z, ry, col, acc) => { const bg = T.group(p, x, y, z); bg.rotation.y = ry; const c = T.canvas(128, 256), g = c.getContext("2d");
    g.fillStyle = col; g.fillRect(0, 0, 128, 256); g.fillStyle = acc; g.fillRect(0, 0, 128, 14); g.fillRect(0, 0, 10, 256); g.fillRect(118, 0, 10, 256);
    g.beginPath(); g.moveTo(34, 70); g.lineTo(94, 70); g.lineTo(94, 130); g.lineTo(64, 160); g.lineTo(34, 130); g.closePath(); g.fill();
    g.fillStyle = col; g.beginPath(); g.moveTo(64, 85); g.lineTo(80, 110); g.lineTo(64, 140); g.lineTo(48, 110); g.closePath(); g.fill();
    const cm = T.mesh(T.plane(1.6, 3.2), M("#ffffff", { map: T.tex(c), r: 0.9, side: THREE.DoubleSide }), 0, -1.7, 0.02, { cast: false }); bg.add(cm);
    for (const sx of [-1, 0, 1]) { const tip = T.mesh(new THREE.ConeGeometry(0.28, 0.5, 4), M(col, { r: 0.9 }), sx * 0.53, -3.5, 0.02); tip.rotation.z = Math.PI; tip.rotation.y = Math.PI / 4; bg.add(tip); }
    box(bg, 2.0, 0.12, 0.12, M("#c9a227", { m: 0.7, r: 0.35 }), 0, 0, 0.05, 0.02); for (const sx of [-1, 1]) cyl(bg, 0.1, 0.1, 0.1, M("#c9a227", { m: 0.7, r: 0.35 }), sx * 1.05, 0, 0.05, 8); return bg; };
  const books = (p, x, y, z, n, ry = 0) => { const bg = T.group(p, x, y, z); bg.rotation.y = ry; const cols = ["#7a1f1f", "#1f3f7a", "#2e6b3a", "#6b4a1f", "#4a2e6b"];
    let yy = 0; for (let k = 0; k < n; k++) { const h = 0.12 + (k % 3) * 0.03; const b = box(bg, 0.7 - (k % 2) * 0.1, h, 0.5, M(cols[k % cols.length], { r: 0.8 }), (k % 2) * 0.05, yy + h / 2, 0, 0.02); b.rotation.y = (k % 3 - 1) * 0.15; yy += h; } return bg; };
  const barrel = (p, x, z, s = 1) => { const bg = T.group(p, x, 0, z); bg.scale.setScalar(s); const wood = M("#7a5230", { r: 0.8 }), iron = M("#3a3430", { m: 0.6, r: 0.5 });
    for (let k = 0; k < 10; k++) { const a = k / 10 * 6.283; const st = box(bg, 0.34, 1.6, 0.12, wood, Math.cos(a) * 0.55, 0.8, Math.sin(a) * 0.55, 0.02); st.rotation.y = -a + Math.PI / 2; }
    cyl(bg, 0.55, 0.55, 0.05, wood, 0, 1.58, 0, 12); for (const y of [0.25, 1.35]) { const rg = T.mesh(new THREE.TorusGeometry(0.6, 0.04, 4, 16), iron, 0, y, 0); rg.rotation.x = Math.PI / 2; bg.add(rg); } return bg; };
  const crate = (p, x, y, z, s = 1, ry = 0) => { const cg = T.group(p, x, y, z); cg.rotation.y = ry; cg.scale.setScalar(s); const w1 = M("#8a6238", { r: 0.85 }), w2 = M("#6b4a2a", { r: 0.85 });
    box(cg, 1.2, 1.2, 1.2, w1, 0, 0.6, 0, 0.03); for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(cg, 0.14, 1.24, 0.14, w2, sx * 0.55, 0.6, sz * 0.55, 0.02);
    for (const sy of [0.08, 1.12]) { box(cg, 1.24, 0.14, 0.14, w2, 0, sy, 0.55, 0.02); box(cg, 1.24, 0.14, 0.14, w2, 0, sy, -0.55, 0.02); } const dg = box(cg, 1.5, 0.12, 0.05, w2, 0, 0.6, 0.62, 0.02); dg.rotation.z = 0.8; return cg; };

  T.onBoot(() => {
    const lib = T.texLib;
    // ============================================================ GREAT DINING HALL (X 5200)
    {
      const w = 34, d = 56, h = 16, g = set("greathall", 5200, [w, d, h]);
      const stone = M("#ffffff", { map: lib.tilesTex("#d9d4cc", "#a8a298", 128, 128, 512, [1, 1], 5, 0.06), r: 0.85 }), dark = M("#a9a39a", { r: 0.9 });
      const floor = T.mesh(T.plane(w, d), M("#ffffff", { map: lib.tilesTex("#dcd8d0", "#9d978d", 170, 110, 512, [5, 8], 21, 0.09), r: 0.8 }), 0, 0, 0, { cast: false }); floor.rotation.x = -Math.PI / 2; g.add(floor);
      const brick = M("#ffffff", { map: lib.tilesTex("#c67a4a", "#8e5232", 96, 44, 512, [4, 3], 17, 0.16), r: 0.85 });
      box(g, w, h, 1, brick, 0, h / 2, -d / 2, 0); for (const sx of [-1, 1]) box(g, 1, h, d, brick, sx * w / 2, h / 2, 0, 0);
      // trims: plinth and cornice all round
      for (const sx of [-1, 1]) { box(g, 0.5, 1.0, d, dark, sx * (w / 2 - 0.7), 0.5, 0, 0.04); box(g, 0.7, 0.6, d, stone, sx * (w / 2 - 0.8), h - 1.4, 0, 0.05); }
      box(g, w, 1.0, 0.5, dark, 0, 0.5, -d / 2 + 0.7, 0.04); box(g, w, 0.6, 0.7, stone, 0, h - 1.4, -d / 2 + 0.8, 0.05);
      // ceiling with exposed beams and corbels
      const wood = M("#6b4526", { r: 0.75 }), woodD = M("#4e321c", { r: 0.8 });
      const ceil = T.mesh(T.plane(w, d), M("#e8e0d0", { r: 0.95 }), 0, h, 0, { cast: false }); ceil.rotation.x = Math.PI / 2; g.add(ceil);
      for (let k = 0; k < 9; k++) { const z = -d / 2 + 3 + k * 6.2; box(g, w - 1, 0.9, 0.9, wood, 0, h - 0.55, z, 0.08); for (const sx of [-1, 1]) { box(g, 0.9, 1.6, 1.0, woodD, sx * (w / 2 - 1.1), h - 1.6, z, 0.06); const br = box(g, 0.35, 2.4, 0.5, woodD, sx * (w / 2 - 2.1), h - 2.0, z, 0.03); br.rotation.z = sx * 0.7; } }
      for (const sx of [-1, 0, 1]) box(g, 0.7, 0.6, d - 1, woodD, sx * 7, h - 1.25, 0, 0.05);
      // pilasters between the windows, arched windows with light shafts, sconces
      const gcols = ["#3f7fd6", "#c23b3b", "#e8b830", "#3aa065", "#8a4fc4", "#5cb8e6"];
      for (let k = 0; k < 4; k++) { const z = -d / 2 + 9 + k * 11;
        pilaster(g, -w / 2 + 0.9, z - 5.5, h - 1, Math.PI / 2, stone, dark); pilaster(g, w / 2 - 0.9, z - 5.5, h - 1, -Math.PI / 2, stone, dark);
        archWindow(g, -w / 2 + 0.6, 3.2, z, Math.PI / 2, 3.0, 5.5, stone, dark, glassTex(gcols, 11 + k));
        shaft(g, [-w / 2 + 1, 7.5, z], [-w / 2 + 11, 0, z + 3], 3.2, "#ffe2a8", 0.2);
        sconce(g, w / 2 - 0.6, 5.2, z, -Math.PI / 2, k % 2 === 0); sconce(g, -w / 2 + 0.6, 5.2, z - 5.5 + 0.0, Math.PI / 2, false); }
      banner(g, 0, 11.5, -d / 2 + 0.7, 0, "#8e1c22", "#e2b33c"); banner(g, -8, 11.5, -d / 2 + 0.7, 0, "#1f3f8e", "#e2b33c"); banner(g, 8, 11.5, -d / 2 + 0.7, 0, "#1f3f8e", "#e2b33c");
      // fireplace on the back wall
      { const fp = T.group(g, 0, 0, -d / 2 + 0.6); box(fp, 7, 0.6, 2.2, dark, 0, 0.3, 1.0, 0.05); for (const sx of [-1, 1]) { box(fp, 1.2, 4.2, 1.6, stone, sx * 3.0, 2.7, 0.8, 0.06); box(fp, 1.0, 0.5, 1.4, dark, sx * 3.0, 0.85, 0.8, 0.05); }
        box(fp, 8, 1.0, 2.0, stone, 0, 5.2, 0.9, 0.08); box(fp, 8.6, 0.4, 2.3, dark, 0, 5.85, 1.0, 0.05); box(fp, 4.8, 3.6, 0.4, M("#1a1410", { r: 1 }), 0, 2.4, 0.2, 0);
        for (let k = 0; k < 3; k++) { const lg = box(fp, 2.4, 0.35, 0.35, woodD, (k - 1) * 0.3, 0.8 + k * 0.25, 1.0, 0.04); lg.rotation.y = (k - 1) * 0.6; }
        flame(fp, -0.5, 1.0, 1.0, 2.2, true, "#ff9a3c"); flame(fp, 0.5, 1.0, 1.1, 1.8, false, "#ffb347"); }
      // long tables with benches, plates, goblets, candles
      const gold = M("#d9a93a", { m: 0.85, r: 0.3 }), plateM = M("#e0c070", { m: 0.7, r: 0.35 });
      for (const tx of [-7.5, 7.5]) for (const tz of [-9, 7]) { const tg = T.group(g, tx, 0, tz);
        solid(g, box(tg, 3.2, 0.25, 12, wood, 0, 2.3, 0, 0.06)); box(tg, 3.0, 0.1, 11.8, woodD, 0, 2.13, 0, 0.02);
        for (const sz of [-5, 0, 5]) for (const sx of [-1, 1]) box(tg, 0.35, 2.1, 0.35, woodD, sx * 1.2, 1.05, sz, 0.04);
        box(tg, 0.2, 0.2, 10.5, woodD, 0, 0.5, 0, 0.02);
        for (const sx of [-1, 1]) { box(tg, 1.0, 0.18, 11, wood, sx * 2.6, 1.3, 0, 0.05); for (const sz of [-4.5, 0, 4.5]) box(tg, 0.2, 1.2, 0.8, woodD, sx * 2.6, 0.6, sz, 0.03); }
        for (let k = 0; k < 5; k++) for (const sx of [-1, 1]) { const pz = -4.6 + k * 2.3;
          cyl(tg, 0.42, 0.38, 0.05, plateM, sx * 0.9, 2.45, pz, 14); const gx = sx * 0.9 + sx * -0.55, gz = pz + 0.6;
          cyl(tg, 0.08, 0.16, 0.1, gold, gx, 2.48, gz, 8); cyl(tg, 0.04, 0.04, 0.3, gold, gx, 2.68, gz, 6); cyl(tg, 0.2, 0.1, 0.3, gold, gx, 2.98, gz, 10); }
        for (const cz of [-3.5, 0, 3.5]) { cyl(tg, 0.22, 0.28, 0.12, gold, 0, 2.48, cz, 10); candle(tg, 0, 2.54, cz, 0.55, cz === 0 && tx < 0); }
        box(tg, 0.9, 0.3, 0.5, M("#b07a3a", { r: 0.8 }), 0.3, 2.55, -1.6, 0.12); const sc = box(tg, 0.9, 0.06, 0.7, M("#efe3c2", { r: 0.9 }), -0.4, 2.46, 2.0, 0.02); sc.rotation.y = 0.3; }
      // rug with fringe down the aisle, clutter
      const rug = T.mesh(T.plane(4.4, 30), M("#8e1c22", { r: 0.95 }), 0, 0.02, -1, { cast: false }); rug.rotation.x = -Math.PI / 2; g.add(rug);
      for (const sx of [-1, 1]) { const bd = T.mesh(T.plane(0.35, 30), M("#e2b33c", { r: 0.9 }), sx * 1.85, 0.025, -1, { cast: false }); bd.rotation.x = -Math.PI / 2; g.add(bd); }
      for (const ez of [-16, 14]) for (let k = 0; k < 18; k++) box(g, 0.06, 0.03, 0.35, M("#e8d8a8", { r: 1 }), -2.1 + k * 0.25, 0.02, ez + (ez < 0 ? -0.15 : 0.15), 0);
      barrel(g, w / 2 - 2.2, -d / 2 + 3, 1); barrel(g, w / 2 - 3.6, -d / 2 + 2.6, 0.9); crate(g, -w / 2 + 2.4, 0, -d / 2 + 2.6, 1.1, 0.3); crate(g, -w / 2 + 2.3, 1.32, -d / 2 + 2.7, 0.8, -0.2);
      books(g, -w / 2 + 4.2, 0, -d / 2 + 2.4, 6, 0.4);
      for (let k = 0; k < 6; k++) { const pl = box(g, 1.4 - k * 0.1, 0.1, 0.35, woodD, -10 + k * 4, 0.05, 14 + (k % 3) * 2, 0.02); pl.rotation.y = k * 1.1; }
      g.updateMatrixWorld(true);
    }
    // ============================================================ DUNGEON (X 5400)
    {
      const w = 22, d = 56, h = 12, g = set("dungeon", 5400, [w, d, h]);
      const stone = M("#ffffff", { map: lib.tilesTex("#6f6a63", "#3e3a36", 110, 64, 512, [4, 3], 23, 0.2), r: 0.9 }), dark = M("#4a4540", { r: 0.95 }), wet = M("#2e2b28", { r: 0.2, m: 0.1 });
      const floor = T.mesh(T.plane(w, d + 50), M("#ffffff", { map: lib.tilesTex("#6a655e", "#35312d", 90, 90, 512, [5, 22], 29, 0.2), r: 0.85 }), 0, 0, 25, { cast: false }); floor.rotation.x = -Math.PI / 2; g.add(floor);
      box(g, w, h, 1, stone, 0, h / 2, -d / 2, 0); for (const sx of [-1, 1]) box(g, 1, h, d + 50, stone, sx * w / 2, h / 2, 25, 0);   // the corridor runs on behind the camera
      // barrel vault: ribs of stone blocks over the corridor
      for (let k = 0; k < 8; k++) { const z = -d / 2 + 3 + k * 7; for (let i = 0; i <= 10; i++) { const a = Math.PI * i / 10, R = w / 2 - 0.4; const vb = box(g, 1.2, 0.8, 1.2, i % 2 ? dark : stone, Math.cos(a) * R, 7 + Math.sin(a) * (h - 7) * 0.9, z, 0.08); vb.rotation.z = a - Math.PI / 2; }
        for (const sx of [-1, 1]) { box(g, 1.4, 7, 1.4, stone, sx * (w / 2 - 0.9), 3.5, z, 0.08); box(g, 1.7, 0.5, 1.7, dark, sx * (w / 2 - 0.9), 0.25, z, 0.05); } }
      const ceil = T.mesh(T.plane(w, d + 50), M("#3a3632", { r: 1 }), 0, h - 0.5, 25, { cast: false }); ceil.rotation.x = Math.PI / 2; g.add(ceil);
      // cells with iron bars on both sides
      const iron = M("#2d2a28", { m: 0.7, r: 0.45 });
      for (const sx of [-1, 1]) for (let k = 0; k < 3; k++) { const z = -d / 2 + 6.5 + k * 14, x = sx * (w / 2 - 3.2);
        for (let b = 0; b < 9; b++) cyl(g, 0.07, 0.07, 6.2, iron, x, 3.1, z - 2.4 + b * 0.6, 6); box(g, 0.18, 0.2, 5.4, iron, x, 6.1, z, 0.02); box(g, 0.18, 0.2, 5.4, iron, x, 0.2, z, 0.02); box(g, 0.18, 0.2, 5.4, iron, x, 3.2, z, 0.02);
        box(g, 0.3, 0.5, 0.25, M("#6b5a2a", { m: 0.8, r: 0.35 }), x + sx * -0.15, 3.3, z + 1.2, 0.03);   // lock
        const st = box(g, 2.2, 0.35, 1.6, M("#a8924a", { r: 1 }), sx * (w / 2 - 1.5), 0.18, z - 1.5, 0.1); st.rotation.y = 0.4;   // straw
        for (let c = 0; c < 2; c++) { const chg = T.group(g, sx * (w / 2 - 0.7), 5.5, z + c * 1.6); for (let L = 0; L < 7; L++) { const lk = T.mesh(new THREE.TorusGeometry(0.12, 0.035, 4, 8), iron, 0, -L * 0.2, 0); lk.rotation.y = L % 2 ? Math.PI / 2 : 0; chg.add(lk); }
          box(chg, 0.35, 0.2, 0.35, iron, 0, -1.5, 0, 0.04); } }
      // torches (some lit), puddles, barrels, crates, rubble, moss
      for (let k = 0; k < 8; k++) { const z = -d / 2 + 3 + k * 7; sconce(g, (k % 2 ? 1 : -1) * (w / 2 - 1.7), 4.6, z + 1.0, k % 2 ? -Math.PI / 2 : Math.PI / 2, k % 2 === 0 && k < 7); }
      for (const [x, z, s] of [[-2, -6, 3], [2.5, 4, 2], [-1, 14, 2.6], [1.5, -18, 2]]) { const pd = T.mesh(new THREE.CircleGeometry(s, 10), wet, x, 0.015, z, { cast: false }); pd.rotation.x = -Math.PI / 2; pd.scale.y = 0.6; g.add(pd); }
      barrel(g, -w / 2 + 2.2, d / 2 - 6, 1); barrel(g, -w / 2 + 3.5, d / 2 - 5, 0.85); crate(g, w / 2 - 2.5, 0, d / 2 - 5, 1.2, 0.4); crate(g, w / 2 - 2.4, 1.45, d / 2 - 5.1, 0.8, -0.3);
      const rr = T.rng(77); for (let k = 0; k < 40; k++) { const rk = T.mesh(new THREE.DodecahedronGeometry(0.15 + rr() * 0.35, 0), k % 3 ? dark : stone, (rr() - 0.5) * (w - 4), 0.1, (rr() - 0.5) * (d - 6)); rk.rotation.set(rr() * 3, rr() * 3, 0); g.add(rk); }
      // the heavy door at the far end with iron straps and a glowing rune above
      { const dg = T.group(g, 0, 0, -d / 2 + 0.6); box(dg, 5, 7, 0.5, M("#4e321c", { r: 0.85 }), 0, 3.5, 0.2, 0.05); for (const y of [1.2, 3.5, 5.8]) box(dg, 5.2, 0.35, 0.2, iron, 0, y, 0.5, 0.03);
        for (let i = 0; i <= 8; i++) { const a = Math.PI * i / 8; const vb = box(dg, 0.9, 0.7, 1.0, i % 2 ? dark : stone, Math.cos(a) * 3.3, 7 + Math.sin(a) * 2.0, 0.3, 0.05); vb.rotation.z = a - Math.PI / 2; }
        for (const sx of [-1, 1]) for (let k = 0; k < 5; k++) box(dg, 0.9, 1.35, 1.0, k % 2 ? dark : stone, sx * 3.0, 0.7 + k * 1.4, 0.3, 0.05);
        box(dg, 0.6, 0.6, 0.1, M("#000", { e: "#7cf3ff", ei: 3 }), 0, 9.6, 0.82, 0.02); glow(dg, "#7cf3ff", 0, 9.6, 1.0, 2.5); }
      const cold = new THREE.PointLight("#7fa8ff", 14, 40, 1.4); cold.position.set(0, 9, 0); g.add(cold);
      g.updateMatrixWorld(true);
    }
    // ============================================================ PORTAL CHAMBER (X 5600)
    {
      const R = 25, h = 22, g = set("portalroom", 5600, [R * 2, R * 2, h]);
      const stone = M("#ffffff", { map: lib.tilesTex("#c9c3d6", "#8a839c", 128, 70, 512, [2, 2], 31, 0.1), r: 0.8 }), dark = M("#7a7390", { r: 0.85 }), gold = M("#d9a93a", { m: 0.8, r: 0.3 });
      const floor = T.mesh(new THREE.CircleGeometry(R + 2, 48), M("#ffffff", { map: lib.tilesTex("#b8b2c8", "#6e6884", 128, 128, 512, [8, 8], 37, 0.08), r: 0.6 }), 0, 0, 0, { cast: false }); floor.rotation.x = -Math.PI / 2; g.add(floor);
      // round wall of blocks with fluted columns in front of it
      const segs = 40; for (let k = 0; k < segs; k++) { const a = k / segs * 6.283; const wb = box(g, 2 * Math.PI * R / segs + 0.05, h, 1.2, stone, Math.sin(a) * (R + 0.6), h / 2, Math.cos(a) * (R + 0.6), 0); wb.rotation.y = a; }
      for (let k = 0; k < 14; k++) { const a = (k + 0.5) / 14 * 6.283; if (Math.abs(Math.cos(a) + 1) < 0.25) continue; column(g, Math.sin(a) * (R - 1.6), Math.cos(a) * (R - 1.6), h - 2, 0.7, stone, dark);
        flame(g, Math.sin(a) * (R - 3.2), 2.6, Math.cos(a) * (R - 3.2), 1.6, k % 3 === 0, "#b07bff");
        const br = T.group(g, Math.sin(a) * (R - 3.2), 0, Math.cos(a) * (R - 3.2)); cyl(br, 0.15, 0.3, 1.6, M("#2b2622", { m: 0.6, r: 0.5 }), 0, 0.8, 0, 8); cyl(br, 0.7, 0.3, 0.6, gold, 0, 1.9, 0, 10); }
      const ring = T.mesh(new THREE.TorusGeometry(R - 1, 0.5, 6, 48), dark, 0, h - 2.5, 0); ring.rotation.x = Math.PI / 2; g.add(ring);
      // stepped dais with a glowing rune ring
      for (let s = 0; s < 3; s++) { const st = cyl(g, 7.5 - s * 1.4, 7.8 - s * 1.4, 0.4, s % 2 ? dark : stone, 0, 0.2 + s * 0.4, -4, 40); solid(g, st); }
      const rc = T.canvas(512, 512), x = rc.getContext("2d"); x.translate(256, 256); x.strokeStyle = "#fff"; x.fillStyle = "#fff";
      for (const [r0, lw] of [[240, 8], [225, 3], [160, 5], [100, 3]]) { x.lineWidth = lw; x.beginPath(); x.arc(0, 0, r0, 0, 7); x.stroke(); }
      x.font = "bold 28px serif"; x.textAlign = "center"; const G = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ"; for (let k = 0; k < 24; k++) { x.save(); x.rotate(k / 24 * 6.283); x.fillText(G[k], 0, -186); x.restore(); }
      x.lineWidth = 4; x.beginPath(); for (let k = 0; k <= 6; k++) { const a = k / 6 * 6.283; x[k ? "lineTo" : "moveTo"](Math.cos(a) * 160, Math.sin(a) * 160); } x.stroke();
      const rune = T.mesh(T.plane(12, 12), new THREE.MeshBasicMaterial({ map: T.tex(rc), color: "#b48cff", transparent: true, blending: ADD, depthWrite: false }), 0, 1.23, -4, { cast: false }); rune.rotation.x = -Math.PI / 2; g.add(rune);
      // the portal: a great arch of voussoirs with gold keystone, a swirling energy disc, floating crystals
      const pg = T.group(g, 0, 1.2, -8); const PR = 4.2;
      for (const sx of [-1, 1]) for (let k = 0; k < 6; k++) box(pg, 1.3, 1.0, 1.4, k % 2 ? dark : stone, sx * (PR + 0.65), 0.5 + k * 1.02, 0, 0.08);
      for (let k = 0; k <= 12; k++) { const a = Math.PI * k / 12; const vb = box(pg, 1.35, 1.0, 1.45, k === 6 ? gold : k % 2 ? dark : stone, Math.cos(a) * (PR + 0.65), 6.1 + Math.sin(a) * (PR + 0.65), 0, 0.08); vb.rotation.z = a - Math.PI / 2; }
      const swirl = (() => { const c = T.canvas(256, 256), y = c.getContext("2d"); y.translate(128, 128); for (let k = 0; k < 7; k++) { y.rotate(0.9); const gr = y.createLinearGradient(0, 0, 120, 0); gr.addColorStop(0, "rgba(255,255,255,0.9)"); gr.addColorStop(1, "rgba(255,255,255,0)"); y.strokeStyle = gr; y.lineWidth = 14 - k; y.beginPath(); y.arc(0, 0, 30 + k * 13, 0, 2.2); y.stroke(); } return T.tex(c); })();
      const discs = []; for (const [col, op, s] of [["#5a2aa8", 0.95, 1], ["#b07bff", 0.7, 0.85], ["#ffffff", 0.5, 0.55]]) { const dm = new THREE.Mesh(new THREE.CircleGeometry(PR, 40), new THREE.MeshBasicMaterial({ map: swirl, color: col, transparent: true, opacity: op, blending: ADD, depthWrite: false, side: THREE.DoubleSide }));
        dm.position.set(0, 6.1 - PR * 0.15, 0.05 + discs.length * 0.02); dm.scale.set(s, s * 1.35, 1); pg.add(dm); discs.push(dm); }
      const pl = new THREE.PointLight("#b07bff", 60, 30, 1.5); pl.position.set(0, 5, 2.5); pg.add(pl); glow(pg, "#b07bff", 0, 5.5, 0.5, 14, 0.6);
      const crys = []; for (let k = 0; k < 6; k++) { const cm = T.mesh(new THREE.OctahedronGeometry(0.45, 0), M("#cfa8ff", { e: "#9b5cff", ei: 2, r: 0.1 }), 0, 0, 0); cm.scale.y = 1.8; pg.add(cm); crys.push(cm); }
      banner(g, -9, 16, -13.5, 0.55, "#4a2a8a", "#e2b33c"); banner(g, 9, 16, -13.5, -0.55, "#4a2a8a", "#e2b33c");
      // shafts of light from a high oculus
      shaft(g, [0, h, 2], [0, 0, 3], 6, "#e8d8ff", 0.16);
      const dome = T.mesh(new THREE.CircleGeometry(R + 1, 48), M("#3a3450", { r: 1 }), 0, h, 0, { cast: false }); dome.rotation.x = Math.PI / 2; g.add(dome);
      const oc = T.mesh(new THREE.CircleGeometry(2.5, 24), M("#ffffff", { e: "#e8d8ff", ei: 2 }), 0, h - 0.05, 2, { cast: false }); oc.rotation.x = Math.PI / 2; g.add(oc);
      for (let k = 0; k < 4; k++) books(g, -12 + k * 0.2 + (k % 2) * 24, 0, 4 + k * 2, 4 + k, k);
      T.animate(g, (t) => { discs.forEach((dm, i) => { dm.rotation.z = t * (0.8 + i * 0.5) * (i % 2 ? -1 : 1); }); rune.rotation.z = t * 0.12; pl.intensity = 55 + 10 * Math.sin(t * 3);
        crys.forEach((cm, k) => { const a = t * 0.6 + k / 6 * 6.283; cm.position.set(Math.cos(a) * (PR + 2.4), 6 + Math.sin(a) * (PR + 2.4) * 0.9, 0.8); cm.rotation.y = t * 2 + k; }); });
      g.updateMatrixWorld(true);
    }
  });
  Object.assign(T.SKIES, {
    greathall: { sat: 1.12, top: "#8fb8e8", mid: "#c9dcf0", bot: "#f0e6d0", fog: "#e8dcc8", fogN: 80, fogF: 300, hemi: ["#fff0dc", "#8a6a50", 1.25], sun: ["#ffe6b8", 2.4], sunDir: [-0.9, 0.7, 0.2], fill: 0.55, exp: 1.08, stars: 0, moon: 0, win: 1, lamps: 1, clouds: 0 },
    dungeon: { sat: 1.05, top: "#1a1c24", mid: "#24262e", bot: "#2e2a26", fog: "#2a2824", fogN: 40, fogF: 180, hemi: ["#c8d4ff", "#6a5a48", 1.2], sun: ["#ffd8a8", 0.9], sunDir: [0.2, 0.9, 0.3], fill: 0.55, exp: 1.35, stars: 0, moon: 0, win: 0, lamps: 1, clouds: 0 },
    portalroom: { sat: 1.18, top: "#2a1f4a", mid: "#3a2e66", bot: "#4a3a70", fog: "#3a2e5a", fogN: 60, fogF: 240, hemi: ["#e8dcff", "#3a2a50", 1.05], sun: ["#e8d8ff", 1.2], sunDir: [0.1, 1, 0.2], fill: 0.5, exp: 1.12, stars: 0, moon: 0, win: 0, lamps: 1, clouds: 0 },
  });
})();

/* Shields to hold in the left hand ({"kind": "shield", "hold": "<who>", "hand": "L"}): "style" round (wooden planks, iron rim and
   boss), kite (knight's shield with an emblem), tower (big rectangular), rune (a mage's crystal buckler that glows); color, emblem colour "acc". */
(function () {
  const T = window.TOWN, X = T.EXTRA, M = (c, o) => T.mat(c, o);
  X.props.shield = (g, o) => {
    const s = T.group(g, 0, 0, 0), col = o.color || "#8e1c22", acc = o.acc || "#e2b33c", iron = M("#8a8f96", { m: 0.85, r: 0.3 }), st = o.style || "kite";
    if (st === "round") { const wood = M("#8a5a32", { r: 0.75 }), woodD = M("#6b4526", { r: 0.8 });
      for (let k = -3; k <= 3; k++) { const L = 2 * Math.sqrt(Math.max(0.01, 1.1 * 1.1 - (k * 0.3) ** 2)); s.add(T.mesh(T.rbox(0.29, L, 0.12, 0.02, 2), k % 2 ? wood : woodD, k * 0.3, 0, 0)); }
      const rim = T.mesh(new THREE.TorusGeometry(1.1, 0.07, 6, 28), iron, 0, 0, 0.02); s.add(rim);
      const boss = T.mesh(new THREE.SphereGeometry(0.28, 10, 6, 0, 6.283, 0, 1.6), iron, 0, 0, 0.06); boss.rotation.x = Math.PI / 2; s.add(boss);
      for (let k = 0; k < 8; k++) { const a = k / 8 * 6.283; s.add(T.mesh(T.cyl(0.05, 0.05, 0.05, 6), iron, Math.cos(a) * 0.95, Math.sin(a) * 0.95, 0.08)); } }
    else if (st === "tower") { s.add(T.mesh(T.rbox(1.5, 2.4, 0.16, 0.06, 2), M(col, { r: 0.6 }), 0, 0, 0)); s.add(T.mesh(T.rbox(1.62, 0.14, 0.2, 0.03, 2), iron, 0, 1.2, 0.02)); s.add(T.mesh(T.rbox(1.62, 0.14, 0.2, 0.03, 2), iron, 0, -1.2, 0.02));
      for (const sx of [-1, 1]) s.add(T.mesh(T.rbox(0.14, 2.5, 0.2, 0.03, 2), iron, sx * 0.78, 0, 0.02)); s.add(T.mesh(T.rbox(0.18, 2.0, 0.06, 0.02, 2), M(acc, { m: 0.6, r: 0.35 }), 0, 0, 0.1)); s.add(T.mesh(T.rbox(1.2, 0.18, 0.06, 0.02, 2), M(acc, { m: 0.6, r: 0.35 }), 0, 0.3, 0.1)); }
    else if (st === "rune") { const gm = M(o.color || "#8fd8ff", { e: o.color || "#3fb7ff", ei: 1.5, r: 0.15, m: 0.1 });
      const hex = T.mesh(new THREE.CylinderGeometry(0.85, 0.85, 0.12, 6), gm, 0, 0, 0); hex.rotation.x = Math.PI / 2; s.add(hex);
      const fr = T.mesh(new THREE.TorusGeometry(0.9, 0.08, 4, 6), M("#d9a93a", { m: 0.8, r: 0.3 }), 0, 0, 0.04); s.add(fr);
      s.add(T.mesh(new THREE.OctahedronGeometry(0.22, 0), M("#ffffff", { e: "#ffffff", ei: 2 }), 0, 0, 0.12)); }
    else {   // kite
      const shape = new THREE.Shape(); shape.moveTo(-0.85, 0.9); shape.lineTo(0.85, 0.9); shape.quadraticCurveTo(0.9, -0.3, 0, -1.4); shape.quadraticCurveTo(-0.9, -0.3, -0.85, 0.9);
      const body = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.12, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.05, bevelSegments: 1 }), M(col, { r: 0.55 })); body.position.z = -0.06; s.add(body);
      const rimS = new THREE.Shape(); rimS.moveTo(-0.95, 1.0); rimS.lineTo(0.95, 1.0); rimS.quadraticCurveTo(1.0, -0.35, 0, -1.55); rimS.quadraticCurveTo(-1.0, -0.35, -0.95, 1.0);
      const hole = new THREE.Path(); hole.moveTo(-0.85, 0.9); hole.quadraticCurveTo(-0.9, -0.3, 0, -1.4); hole.quadraticCurveTo(0.9, -0.3, 0.85, 0.9); hole.lineTo(-0.85, 0.9); rimS.holes.push(hole);
      const rim = new THREE.Mesh(new THREE.ExtrudeGeometry(rimS, { depth: 0.16, bevelEnabled: false }), iron); rim.position.z = -0.06; s.add(rim);
      const em = M(acc, { m: 0.7, r: 0.35 }); s.add(T.mesh(T.rbox(0.2, 1.6, 0.06, 0.02, 2), em, 0, -0.1, 0.13)); s.add(T.mesh(T.rbox(1.2, 0.2, 0.06, 0.02, 2), em, 0, 0.35, 0.13));
      const gem = T.mesh(new THREE.OctahedronGeometry(0.14, 0), M("#ffffff", { e: acc, ei: 1.2 }), 0, 0.35, 0.18); s.add(gem); }
    s.scale.setScalar(o.big ? 1.2 : 0.85);
  };
})();



/* Spell kit (T.SPELL): element looks built from 3D pieces in the blocky style (embers, ice shards, rocks, crystals, dark cubes) plus soft glows,
   scaled to the size of what is hit and to the power of the caster (1 minor, 2 major, 3 monumental). Used by the "attack" effect. */
(function () {
  const T = window.TOWN, FX = T.FX;
  const EL = {
    fire: { core: "#fff1c0", glow: "#ff6a1a", frag: "ember", fc: ["#ffb347", "#ff6a1a", "#ffe08a"], emis: 3, puff: "fire", smoke: "#3a2c28", trail: "fire" },
    ice: { core: "#f2fdff", glow: "#7fd8ff", frag: "shard", fc: ["#d8f6ff", "#9fe4ff", "#ffffff"], emis: 0.9, puff: "puff", smoke: "#e6f8ff", trail: "glow" },
    nature: { core: "#fff0c8", glow: "#d9b46b", frag: "rock", fc: ["#7a6a55", "#8e7c62", "#5e5244", "#6b7a3a"], emis: 0, puff: "dust", smoke: "#c9b48f", trail: "dust" },
    lightning: { core: "#ffffff", glow: "#7cf3ff", frag: "cube", fc: ["#e8ffff", "#9ff8ff"], emis: 4, puff: "glow", smoke: "#cfe8ff", trail: "star" },
    arcane: { core: "#f6ecff", glow: "#9b5cff", frag: "shard", fc: ["#d9b8ff", "#9b5cff", "#f2e4ff"], emis: 2, puff: "glow", smoke: "#cdb8f0", trail: "star" },
    holy: { core: "#fffbe8", glow: "#ffd84a", frag: "shard", fc: ["#fff0b0", "#ffd84a", "#ffffff"], emis: 2.5, puff: "glow", smoke: "#fff4d0", trail: "star" },
    shadow: { core: "#e8d4ff", glow: "#6a2aa8", frag: "cube", fc: ["#1c1226", "#3a1f5a", "#5a2a8a"], emis: 0.6, puff: "puff", smoke: "#1a1024", trail: "puff" },
  };
  EL.earth = EL.nature;
  // pooled 3D pieces
  const GEO = {}, POOL = {}, USED = {}, MATS = {};
  const geo = (k) => GEO[k] || (GEO[k] = k === "shard" ? new THREE.OctahedronGeometry(0.5, 0).scale(0.55, 1.6, 0.55) : k === "rock" ? new THREE.DodecahedronGeometry(0.5, 0) : k === "ember" ? new THREE.BoxGeometry(0.5, 0.5, 0.5) : new THREE.BoxGeometry(0.6, 0.6, 0.6));
  const mat = (col, emis) => { const key = col + "|" + emis; return MATS[key] || (MATS[key] = new THREE.MeshStandardMaterial({ color: col, emissive: emis > 0 ? col : "#000000", emissiveIntensity: emis, roughness: 0.35, metalness: 0.05, flatShading: true })); };
  T.onFrame((c, ph) => { if (ph === "pre") for (const k in POOL) { USED[k] = 0; for (const m of POOL[k]) m.visible = false; } });
  const frag = (k, P, size, rot, col, emis) => { const pool = POOL[k] || (POOL[k] = []); let i = USED[k] || 0; if (i >= 420) return;
    let m = pool[i]; if (!m) { m = new THREE.Mesh(geo(k), mat(col, emis)); m.castShadow = false; T.scene.add(m); pool.push(m); } USED[k] = i + 1;
    m.material = mat(col, emis); m.visible = true; m.position.set(P[0], P[1], P[2]); m.scale.setScalar(size); m.rotation.set(rot[0], rot[1], rot[2]); };
  const H = (a, b) => T.hash(a, b);
  const S = (T.SPELL = { EL, frag });
  S.el = (name) => EL[name] || EL.arcane;
  // a glowing projectile with its element's body and trail: fire ball, ice spear, boulder, spark, crystal, holy light, shadow mass
  S.projectile = (t, P, dir, el, size, seed, prevs) => { const E = S.el(el);
    FX.sprite("glow", P, 2.2 * size, 0.95, 0, E.glow); FX.sprite("glow", P, 1.0 * size, 1, 0, E.core);
    if (E.frag === "rock") frag("rock", P, 0.9 * size, [t * 6, t * 4, 0], E.fc[0], 0);
    else if (E.frag === "shard") { const yaw = Math.atan2(dir[0], dir[2]); frag("shard", P, 0.8 * size, [Math.PI / 2, yaw, t * 8], E.fc[0], E.emis); }
    else if (el === "shadow") for (let i = 0; i < 5; i++) frag("cube", [P[0] + (H(seed, i) - 0.5) * size, P[1] + (H(seed, i + 9) - 0.5) * size, P[2] + (H(seed, i + 19) - 0.5) * size], 0.5 * size, [t * 3 + i, t * 2, i], E.fc[i % 3], E.emis);
    (prevs || []).forEach((Q, j) => { const k = 1 - j / prevs.length; FX.sprite(E.trail, Q, (1.6 - j * 0.12) * size, 0.7 * k, t * 2 + j, j % 2 ? E.glow : E.core);
      if (E.frag === "ember" && j % 2 === 0) frag("ember", [Q[0] + (H(seed + j, 3) - 0.5) * size, Q[1] + (H(seed + j, 5) - 0.5) * size, Q[2] + (H(seed + j, 7) - 0.5) * size], 0.18 * size * k, [j, t * 5, 0], E.fc[j % 3], E.emis); });
  };
  // the hit: flash, a ring on the ground as wide as the target, pieces and smoke flying out, then the element's signature, all scaled to R and power
  S.impact = (t, t0, P, G, R, el, pw, dir, seed, c) => { const a = t - t0; if (a < 0 || a > 2.6) return; const E = S.el(el), sc = 0.75 + 0.35 * pw, k = Math.min(1, a / 0.9), Rv = Math.min(R, 2.2);   // Rv: glows and smoke never swallow the frame
    if (a < 0.16) { FX.sprite("glow", P, Rv * 2.2 * sc * (1 - a / 0.16 * 0.4), 0.85, 0, "#ffffff"); FX.sprite("glow", P, Rv * 2.8 * sc, 0.6, 0, E.glow); }
    FX.sprite("glow", P, Rv * 1.6 * sc * (1 - k * 0.6), 0.55 * (1 - k), 0, E.glow);
    if (FX.ring) { FX.ring(t, t0, [G[0], G[1] + 0.08, G[2]], { r: R * 2.4 * sc, life: 0.55 + 0.15 * pw, flat: true, color: E.glow, op: 0.9 });
      if (pw >= 2) FX.ring(t, t0 + 0.08, [G[0], G[1] + 0.1, G[2]], { r: R * 4 * sc, life: 0.8, flat: true, color: E.core, op: 0.6 });
      if (pw >= 3) FX.ring(t, t0 + 0.05, P, { r: R * 5 * sc, life: 0.6, color: E.core, op: 0.7 }); }
    const n = 8 + 7 * pw, life = 0.9 + 0.2 * pw;
    for (let i = 0; i < n; i++) { const tau = a - H(seed, i) * 0.08; if (tau < 0 || tau > life) continue; const q = tau / life;
      const az = H(seed, i + 100) * 6.283, el2 = 0.2 + H(seed, i + 200) * 1.1, v = R * (3 + 4 * H(seed, i + 300)) * sc;
      const bx = Math.cos(az) * Math.cos(el2) - dir[0] * 0.6, bz = Math.sin(az) * Math.cos(el2) - dir[2] * 0.6;
      const x = P[0] + bx * v * tau, y = P[1] + Math.sin(el2) * v * tau - 9 * tau * tau, z = P[2] + bz * v * tau;
      if (y < G[1] + 0.1) continue;
      frag(E.frag, [x, y, z], Math.min(1.1, R * (0.12 + 0.1 * H(seed, i + 400)) * sc) * (E.frag === "ember" ? 1 - q : 1), [tau * 7 + i, tau * 5, i], E.fc[i % E.fc.length], E.emis * (E.frag === "ember" ? 1 - q * 0.5 : 1)); }
    const np = 4 + 2 * pw;
    for (let i = 0; i < np; i++) { const q = Math.min(1, (a - H(seed, i + 500) * 0.15) / (1.2 + 0.3 * pw)); if (q < 0) continue; const az = H(seed, i + 600) * 6.283, rr = R * (0.6 + 1.6 * q) * sc;
      FX.sprite(E.puff === "fire" && q > 0.45 ? "puff" : E.puff, [G[0] + Math.cos(az) * rr, G[1] + 0.4 + q * Rv * 1.4 + H(seed, i) * Rv * 0.6, G[2] + Math.sin(az) * rr], Rv * (1.0 + 1.4 * q) * sc, 0.45 * (1 - q), q, q > 0.45 && el === "fire" ? E.smoke : E.puff === "fire" ? "#ffffff" : E.smoke); }
    // signatures
    if (el === "ice" || el === "nature" || el === "earth") { const m = 6 + 3 * pw, grow = Math.min(1, a / 0.18), melt = a > 1.4 ? 1 - Math.min(1, (a - 1.4) / 0.8) : 1;   // a crown of ice spears or rock spikes round the target
      for (let i = 0; i < m; i++) { const az = i / m * 6.283 + H(seed, i) * 0.4, rr = R * (0.9 + 0.5 * H(seed, i + 50)), hh = Math.min(4.5, Rv * (0.8 + 0.8 * H(seed, i + 60)) * sc) * grow * melt;
        if (hh <= 0.01) continue; frag(el === "ice" ? "shard" : "rock", [G[0] + Math.cos(az) * rr, G[1] + hh * 0.45, G[2] + Math.sin(az) * rr], hh * (el === "ice" ? 0.62 : 0.8), [Math.cos(az) * 0.5, az, Math.sin(az) * 0.5], E.fc[i % E.fc.length], E.emis); } }
    if (el === "holy" && FX.column) FX.column(t, G, { color: E.glow, r: Rv * 0.45 * sc, h: 14 + 6 * pw, k: Math.min(1, a / 0.12) * (1 - Math.max(0, (a - 0.5) / 0.6)), op: a < 1.1 ? 0.55 : 0 });
    if (el === "lightning" && FX.bolt && a < 0.5) for (let i = 0; i < 2 + pw; i++) { const az = H(seed, i + 70) * 6.283; FX.bolt(t, P, [P[0] + Math.cos(az) * R * 2.2 * sc, G[1] + 0.2, P[2] + Math.sin(az) * R * 2.2 * sc], { color: E.glow, n: 5, jit: 0.5, size: 0.5, w: 0.25, branches: 0 }); }
    if (el === "lightning" && pw >= 3 && FX.bolt && a < 0.35) FX.bolt(t, [P[0], P[1] + 40, P[2]], P, { color: "#ffffff", n: 10, jit: 1.6, size: 1.6, w: 0.9 });
    if (el === "fire") for (let i = 0; i < 6 + 4 * pw; i++) { const q = ((a * 0.7 + H(seed, i + 800)) % 1); if (a < 0.2) break; frag("ember", [G[0] + (H(seed, i + 810) - 0.5) * R * 3, G[1] + q * R * 3, G[2] + (H(seed, i + 820) - 0.5) * R * 3], 0.12 * (1 - q) * sc, [q * 9, i, 0], E.fc[i % 3], 3 * (1 - q)); }
    if (el === "shadow" && a < 0.5) for (let i = 0; i < 10; i++) { const q = a / 0.5, az = i / 10 * 6.283; FX.sprite("puff", [P[0] + Math.cos(az) * Rv * 2.5 * (1 - q), P[1] + Math.sin(az * 2) * Rv * 0.5, P[2] + Math.sin(az) * Rv * 2.5 * (1 - q)], Rv * 1.2, 0.6 * q, 0, E.smoke); }   // dark pulls in first
    if (c) { if (a < 0.08) c.post({ flash: (0.12 + 0.08 * pw) * (1 - a / 0.08) }); c.shake && c.shake(Rv * 0.05 * pw * Math.max(0, 1 - a / (0.3 + 0.1 * pw))); }
  };
  // energy gathering: pieces and motes of the element spiral into the socket; bigger and louder with power
  S.charge = (t, k, A0, el, pw, seed) => { const E = S.el(el);
    for (let i = 0; i < 10 + 5 * pw; i++) { const ph = (k * 1.3 + H(seed, i)) % 1, r = (1 - ph) * (1.4 + 0.8 * pw), az = H(seed, i + 2) * 6.283 + ph * 5, y = (H(seed, i + 3) - 0.5) * r;
      const P = [A0[0] + Math.cos(az) * r, A0[1] + y, A0[2] + Math.sin(az) * r];
      if (i % 3 === 0 && E.frag !== "cube") frag(E.frag === "rock" ? "rock" : E.frag, P, 0.14 * (0.5 + ph), [ph * 6, i, 0], E.fc[i % E.fc.length], E.emis); else FX.sprite("star", P, 0.3 + 0.3 * ph, Math.min(1, k * 2) * ph, 0, E.glow); }
    FX.sprite("glow", A0, (0.5 + (1.2 + 0.5 * pw) * k), 0.5 + 0.5 * k, 0, E.glow); FX.sprite("glow", A0, 0.5 + 0.6 * k, k, 0, E.core); };
})();
