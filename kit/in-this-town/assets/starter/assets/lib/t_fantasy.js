/* "In This Town" engine, fantasy sets: the arena (crowd on the stands, magic barrier, braziers), the academy's great hall
   (stone, tall glowing windows, banners, floating candles), the library (book walls, lamps, globe) and the night forest
   (glowing mushrooms, fireflies, moonlight). Each is a "room" far from the town (x 2600..2900), shown by the shots that use it.
   Light presets in T.SKIES: arena, hall, library, forest. */
(function () {
  const T = window.TOWN;
  const M = (c, o) => T.mat(c, o);
  const box = (p, w, h, d, mat, x, y, z, r = 0.1) => { const m = T.mesh(r > 0 ? T.rbox(w, h, d, r, 2) : T.box(w, h, d), mat, x, y, z); p.add(m); return m; };
  const W = () => T.WORLD;

  // ---------------------------------------------------------------- light presets for the new sets
  Object.assign(T.SKIES, {
    arena: { sat: 1.28, top: "#2f6fd6", mid: "#9fd0ff", bot: "#ffe2b8", fog: "#f2d9b5", fogN: 160, fogF: 700, hemi: ["#fff1dc", "#8a6a44", 1.05], sun: ["#ffe2b0", 3.0], sunDir: [0.6, 0.75, 0.35], fill: 0.45, exp: 1.0, stars: 0, moon: 0, win: 0, lamps: 0, clouds: 1 },
    hall: { sat: 1.28, top: "#0b0f24", mid: "#1c2450", bot: "#2a2040", fog: "#2a1e2e", fogN: 120, fogF: 600, hemi: ["#ffcf95", "#3a2a3a", 0.75], sun: ["#9fb8ff", 1.1], sunDir: [-0.4, 0.8, 0.5], fill: 0.32, exp: 1.18, stars: 0, moon: 0, win: 1, lamps: 1, clouds: 0 },
    library: { sat: 1.28, top: "#0b0f24", mid: "#1c2450", bot: "#2a2040", fog: "#3a2a1e", fogN: 120, fogF: 600, hemi: ["#ffd9a8", "#4a3020", 0.85], sun: ["#ffd29a", 1.2], sunDir: [0.4, 0.8, 0.6], fill: 0.35, exp: 1.12, stars: 0, moon: 0, win: 1, lamps: 1, clouds: 0 },
    forest: { sat: 1.2, top: "#03050f", mid: "#0e1a3a", bot: "#16223e", fog: "#0e1a2e", fogN: 30, fogF: 220, hemi: ["#7f9cff", "#0a1a14", 0.6], sun: ["#9fb8ff", 1.15], sunDir: [-0.35, 0.8, -0.45], fill: 0.22, exp: 1.3, stars: 1, moon: 1, win: 0, lamps: 0, clouds: 0 },
  });

  // ---------------------------------------------------------------- textures
  function stoneTex(base, line, size = 512, rep = [1, 1], seed = 7) {
    const c = T.canvas(size, size), g = c.getContext("2d"), r = T.rng(seed), bh = size / 8;
    for (let y = 0; y < 8; y++) { const off = (y % 2) * size / 8; for (let x = -1; x < 5; x++) {
      const k = 0.85 + r() * 0.3, col = new THREE.Color(base).multiplyScalar(k);
      g.fillStyle = "#" + col.getHexString(); g.fillRect(x * size / 4 + off, y * bh, size / 4, bh); } }
    g.strokeStyle = line; g.lineWidth = 4;
    for (let y = 0; y <= 8; y++) { g.beginPath(); g.moveTo(0, y * bh); g.lineTo(size, y * bh); g.stroke(); }
    for (let y = 0; y < 8; y++) { const off = (y % 2) * size / 8; for (let x = -1; x < 5; x++) { g.beginPath(); g.moveTo(x * size / 4 + off, y * bh); g.lineTo(x * size / 4 + off, (y + 1) * bh); g.stroke(); } }
    return T.tex(c, { repeat: rep });
  }
  function hexTex(col) {
    const c = T.canvas(256, 256), g = c.getContext("2d"), R = 24;
    g.clearRect(0, 0, 256, 256); g.strokeStyle = col; g.lineWidth = 3;
    for (let row = -1; row < 8; row++) for (let q = -1; q < 7; q++) {
      const cx = q * R * 1.732 + (row % 2) * R * 0.866, cy = row * R * 1.5;
      g.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 6 + k * Math.PI / 3; g[k ? "lineTo" : "moveTo"](cx + R * Math.cos(a), cy + R * Math.sin(a)); } g.closePath(); g.stroke();
    }
    return T.tex(c, { repeat: [16, 2] });
  }
  function glowTex(inner, outer) {
    const c = T.canvas(128, 128), g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, inner); r.addColorStop(0.35, outer); r.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = r; g.fillRect(0, 0, 128, 128); return T.tex(c);
  }
  const glowSprite = (parent, tex, x, y, z, s) => {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, color: new THREE.Color(2.2, 2.2, 2.2) }));
    sp.position.set(x, y, z); sp.scale.set(s, s, 1); parent.add(sp); return sp;
  };
  const flames = []; // [sprite, base scale, seed] flicker every frame
  T.onFrame((c, phase) => { if (phase !== "pre") return; for (const [sp, s, k] of flames) { if (!sp.parent || !sp.parent.visible) continue; const f = 1 + 0.12 * T.wob(c.T, 2.4, k); sp.scale.set(s * f, s * f * 1.15, 1); } });

  // a set: a group far from the town, hidden unless a shot uses it; size = camera box [w, d, h]
  function set(name, X, size) {
    const g = T.group(T.scene, X, 0, 0); T.reg(g);
    g.userData.size = size; g.userData.furniture = [];
    W().rooms[name] = g; return g;
  }
  const lamp = (g, color, I, x, y, z, dist = 60) => { const l = new THREE.PointLight(color, I, dist, 1.6); l.position.set(x, y, z); g.add(l); return l; };
  const solid = (g, o) => { g.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o); g.userData.furniture.push(b); return o; };

  // ---------------------------------------------------------------- crowd on the stands (two instanced meshes: bodies + heads)
  function crowd(g, rings, seed = 3) {
    const r = T.rng(seed), n = rings.reduce((a, k) => a + k.n, 0);
    const bodyG = new THREE.BoxGeometry(1.5, 1.9, 1.0), headG = new THREE.BoxGeometry(1.15, 1.15, 1.15);
    const bodies = new THREE.InstancedMesh(bodyG, new THREE.MeshStandardMaterial({ roughness: 0.8 }), n);
    const heads = new THREE.InstancedMesh(headG, new THREE.MeshStandardMaterial({ roughness: 0.8 }), n);
    const pal = ["#e74c3c", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6", "#e67e22", "#1abc9c", "#ecf0f1", "#34495e", "#ff6fae"];
    const skins = ["#f6c79a", "#d9a06b", "#a86b3c", "#6b4226", "#ffe0bd"];
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3(), col = new THREE.Color();
    let i = 0;
    for (const ring of rings) for (let k = 0; k < ring.n; k++) {
      const a = (k / ring.n) * Math.PI * 2 + r() * 0.02;
      if (ring.gap && Math.abs(Math.atan2(Math.sin(a - ring.gap[0]), Math.cos(a - ring.gap[0]))) < ring.gap[1]) { m.makeScale(0, 0, 0); bodies.setMatrixAt(i, m); heads.setMatrixAt(i, m); i++; continue; }
      const R = ring.r + (r() - 0.5) * 0.4, yb = ring.y + 0.95 + (r() < 0.3 ? 0.5 : 0);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), -a - Math.PI / 2 + (r() - 0.5) * 0.4);
      p.set(Math.cos(a) * R, yb, Math.sin(a) * R); m.compose(p, q, s); bodies.setMatrixAt(i, m);
      bodies.setColorAt(i, col.set(pal[Math.floor(r() * pal.length)]));
      p.y = yb + 1.55; m.compose(p, q, s); heads.setMatrixAt(i, m);
      heads.setColorAt(i, col.set(skins[Math.floor(r() * skins.length)]));
      i++;
    }
    for (const im of [bodies, heads]) { im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; im.castShadow = false; im.receiveShadow = true; g.add(im); }
  }

  // ---------------------------------------------------------------- magic effects: bolts, beams, domes, columns (pools reset every frame)
  T.onBoot(() => {
    const FX = T.FX, add = THREE.AdditiveBlending;
    const segs = [], tubes = [], domes = [], cols = [];
    for (let i = 0; i < 90; i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ transparent: true, blending: add, depthWrite: false })); m.visible = false; m.frustumCulled = false; T.scene.add(m); segs.push(m); }
    for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 16, 1, true), new THREE.MeshBasicMaterial({ transparent: true, blending: add, depthWrite: false, side: THREE.DoubleSide })); m.visible = false; m.frustumCulled = false; T.scene.add(m); tubes.push(m); }
    for (let i = 0; i < 3; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), new THREE.MeshBasicMaterial({ transparent: true, blending: add, depthWrite: false, side: THREE.DoubleSide, map: hexTex("rgba(255,255,255,0.9)") })); m.material.map.repeat.set(8, 4); m.visible = false; T.scene.add(m); domes.push(m); }
    let nS = 0, nT = 0, nD = 0;
    T.onFrame((c, ph) => { if (ph !== "pre") return; nS = nT = nD = 0; for (const a of [segs, tubes, domes]) for (const m of a) m.visible = false; });
    const hdr = (col, k) => new THREE.Color(col).multiplyScalar(k);
    const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
    // ribbons: camera-facing quads with a soft core, flowing energy along the length (additive, HDR -> bloom)
    const ribMat = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: add, side: THREE.DoubleSide,
      uniforms: { col: { value: new THREE.Color() }, core: { value: 1 }, time: { value: 0 }, flow: { value: 1 }, op: { value: 1 } },
      vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: `uniform vec3 col; uniform float core, time, flow, op; varying vec2 vUv;
        float n(float x){ return fract(sin(x * 12.9898) * 43758.5453); }
        void main(){ float y = abs(vUv.y - 0.5) * 2.0;
          float wob = 0.12 * sin(vUv.x * 40.0 - time * 30.0 * flow) + 0.08 * sin(vUv.x * 93.0 + time * 51.0);
          float yy = clamp(y + wob * (1.0 - y), 0.0, 1.0);
          float halo = exp(-yy * yy * 6.0), hot = exp(-yy * yy * 140.0) * core;
          float streak = 0.75 + 0.25 * sin(vUv.x * 60.0 - time * 45.0 * flow);
          float ends = smoothstep(0.0, 0.04, vUv.x) * smoothstep(1.0, 0.96, vUv.x);
          vec3 c = col * halo * streak * 1.25 + mix(col, vec3(1.0), 0.6) * hot * 1.8;
          gl_FragColor = vec4(c * ends * op, 1.0); }` });
    const ribs = []; for (let i = 0; i < 70; i++) { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(12), 3)); g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
      const m = new THREE.Mesh(g, ribMat()); m.visible = false; m.frustumCulled = false; m.renderOrder = 5; T.scene.add(m); ribs.push(m); }
    let nR = 0; T.onFrame((c, ph) => { if (ph === "pre") { nR = 0; for (const m of ribs) m.visible = false; } });
    const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3(), _v = new THREE.Vector3(), _s = new THREE.Vector3();
    const ribbon = (A, B, w, col, T0, o = {}) => {
      if (nR >= ribs.length) return; const m = ribs[nR++]; _a.set(A[0], A[1], A[2]); _b.set(B[0], B[1], B[2]);
      _d.subVectors(_b, _a); _v.subVectors(T.cam.position, _a.clone().add(_b).multiplyScalar(0.5)); _s.crossVectors(_d, _v).normalize().multiplyScalar(w / 2);
      const P = m.geometry.attributes.position.array;
      P.set([_a.x - _s.x, _a.y - _s.y, _a.z - _s.z, _b.x - _s.x, _b.y - _s.y, _b.z - _s.z, _b.x + _s.x, _b.y + _s.y, _b.z + _s.z, _a.x + _s.x, _a.y + _s.y, _a.z + _s.z]);
      m.geometry.attributes.position.needsUpdate = true; m.geometry.computeBoundingSphere();
      const u = m.material.uniforms; u.col.value.copy(hdr(col, o.k || 1.7)); u.core.value = o.core ?? 1; u.time.value = T0; u.flow.value = o.flow ?? 1; u.op.value = o.op ?? 1; m.visible = true;
    };
    FX.ribbon = ribbon;
    // a jagged bolt from A to B; the zig-zag changes every 1/15 s
    FX.bolt = (T0, A, B, o = {}) => {
      const n = o.n || 9, jit = o.jit ?? 0.9, k = Math.floor(T0 * 15), col = o.color || "#9fd8ff", op = o.op ?? 1, branches = o.branches ?? 2, w = o.w || 0.5;
      const pts = [A]; const d = [B[0] - A[0], B[1] - A[1], B[2] - A[2]];
      for (let i = 1; i < n; i++) { const f = i / n, j = jit * Math.sin(Math.PI * f); pts.push([A[0] + d[0] * f + (T.hash(k, i) - 0.5) * 2 * j, A[1] + d[1] * f + (T.hash(k, i + 30) - 0.5) * 2 * j, A[2] + d[2] * f + (T.hash(k, i + 60) - 0.5) * 2 * j]); }
      pts.push(B);
      for (let i = 0; i < pts.length - 1; i++) ribbon(pts[i], pts[i + 1], w, col, T0, { op, flow: 0 });
      for (let b = 0; b < branches; b++) { const i = 2 + Math.floor(T.hash(k, b + 90) * (n - 3)), P = pts[i], L = 1.2 + T.hash(k, b + 95) * 1.6;
        const Q = [P[0] + (T.hash(k, b + 100) - 0.5) * 2 * L, P[1] + (T.hash(k, b + 110) - 0.3) * L, P[2] + (T.hash(k, b + 120) - 0.5) * 2 * L]; ribbon(P, Q, w * 0.6, col, T0, { op: op * 0.8, flow: 0 }); }
      FX.sprite("glow", B, 2.6 * (o.size || 1), op, 0, col); FX.sprite("glow", A, 1.6 * (o.size || 1), op, 0, col);
    };
    // a beam from A to B: soft ribbon (wide halo + white core), a spiral of sparks around it, hot spots at both ends
    FX.beam = (T0, A, B, o = {}) => {
      const col = o.color || "#ff9f43", w = (o.w || 1.1) * (o.size || 1) * (1 + 0.1 * Math.sin(T0 * 40));
      ribbon(A, B, w * 2.2, col, T0, { op: 0.55 * (o.op ?? 1), core: 0 }); ribbon(A, B, w, col, T0, { op: o.op ?? 1 });
      const d = [B[0] - A[0], B[1] - A[1], B[2] - A[2]];
      for (let k = 0; k < 10; k++) { const f = ((T0 * 2.5 + k / 10) % 1), a = f * 25 + k; FX.sprite("star", [A[0] + d[0] * f + Math.cos(a) * w * 0.7, A[1] + d[1] * f + Math.sin(a) * w * 0.7, A[2] + d[2] * f], 0.45, (o.op ?? 1) * (1 - f * 0.5), 0, col); }
      FX.sprite("glow", B, 3.4 * (o.size || 1), o.op ?? 1, 0, col); FX.sprite("glow", A, 2.0 * (o.size || 1), o.op ?? 1, 0, col);
    };
    // a column of light/fire from the ground at P
    FX.column = (T0, P, o = {}) => {
      if (nT >= tubes.length) return; const col = o.color || "#ff7a1a", h = (o.h || 18) * (o.k ?? 1), r = (o.r || 1.6) * (0.92 + 0.08 * Math.sin(T0 * 30));
      const m = tubes[nT++]; m.visible = true; m.position.set(P[0], h / 2, P[2]); m.quaternion.identity(); m.scale.set(r, h, r); m.material.color.copy(hdr(col, 2.2)); m.material.opacity = 0.75 * (o.op ?? 1);
      for (let k = 0; k < 14; k++) { const ph = ((T0 * 1.8 + T.hash(o.seed || 5, k)) % 1); FX.sprite("fire", [P[0] + (T.hash(k, 3) - 0.5) * r * 1.6, ph * h, P[2] + (T.hash(k, 5) - 0.5) * r * 1.6], r * 2.2 * (1.2 - ph * 0.6), (1 - ph) * (o.op ?? 1), 0, col); }
      FX.sprite("glow", [P[0], 0.6, P[2]], r * 5, o.op ?? 1, 0, col);
    };
    // a see-through hexagon dome around P
    FX.dome = (T0, P, o = {}) => { if (nD >= domes.length) return; const m = domes[nD++], r = (o.r || 4) * (o.k ?? 1); m.visible = true; m.position.set(P[0], P[1], P[2]); m.scale.set(r, r, r); m.rotation.y = T0 * 0.4; m.material.color.copy(hdr(o.color || "#7fd8ff", 1.6)); m.material.opacity = 0.3 * (o.op ?? 1); };
  });

  // ---------------------------------------------------------------- the sets
  T.onBoot(() => {
    const lib = T.texLib, fire = glowTex("rgba(255,250,220,1)", "rgba(255,140,40,0.55)"), blue = glowTex("rgba(230,245,255,1)", "rgba(90,160,255,0.5)"),
      green = glowTex("rgba(220,255,230,1)", "rgba(60,255,160,0.5)"), warm = glowTex("rgba(255,245,215,1)", "rgba(255,190,90,0.45)");

    // ---- ARENA: sand floor r 30, inner wall + magic barrier, 7 tiers of stands with a crowd, banners, braziers
    {
      const X = 2600, g = set("arena", X, [64, 64, 60]);
      const sand = lib.noiseTex("#d9b27a", ["#c49a62", "#e8c690", "#b88a55"], 900, 512, [10, 10], 11);
      const fl = T.mesh(new THREE.CircleGeometry(31, 72), M("#ffffff", { map: sand, r: 1 }), 0, 0, 0, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const ring = T.mesh(new THREE.RingGeometry(14.6, 15.1, 96), M("#fff6e0", { r: 0.9 }), 0, 0.04, 0, { cast: false }); ring.rotation.x = -Math.PI / 2; g.add(ring);
      const ring2 = T.mesh(new THREE.RingGeometry(3.6, 3.9, 64), M("#fff6e0", { r: 0.9 }), 0, 0.04, 0, { cast: false }); ring2.rotation.x = -Math.PI / 2; g.add(ring2);
      const stone = stoneTex("#a98e6e", "#6e5a44", 512, [14, 1]);
      const wall = T.mesh(new THREE.CylinderGeometry(31.5, 31.5, 5, 96, 1, true), M("#ffffff", { map: stone, r: 0.9, side: THREE.BackSide }), 0, 2.5, 0); g.add(wall);
      const trim = T.mesh(new THREE.CylinderGeometry(31.4, 31.4, 0.7, 96, 1, true), M("#8e1c1c", { r: 0.6, side: THREE.BackSide }), 0, 4.4, 0, { cast: false }); g.add(trim);
      const barrier = T.mesh(new THREE.CylinderGeometry(31.2, 31.2, 16, 96, 1, true), new THREE.MeshBasicMaterial({ map: hexTex("rgba(255,230,140,0.9)"), transparent: true, opacity: 0.1, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending, color: new THREE.Color(1.6, 1.3, 0.7) }), 0, 13, 0, { cast: false, recv: false });
      g.add(barrier);
      const tierM = M("#ffffff", { map: stoneTex("#b9a385", "#7d6a52", 512, [16, 1], 9), r: 0.95 });
      const tiers = [];
      for (let k = 0; k < 7; k++) {
        const r0 = 33 + k * 3.2, y = 5 + k * 2.6;
        const t = T.mesh(new THREE.CylinderGeometry(r0 + 3.2, r0 + 3.2, 2.6, 96, 1, true), tierM, 0, y - 1.3 + 2.6, 0, { cast: false }); t.material.side = THREE.DoubleSide; g.add(t);
        const top = T.mesh(new THREE.RingGeometry(r0, r0 + 3.2, 96), tierM, 0, y, 0, { cast: false }); top.rotation.x = -Math.PI / 2; g.add(top);
        tiers.push({ r: r0 + 1.2, y, n: Math.round(2 * Math.PI * (r0 + 1.2) / 1.75), gap: [-Math.PI / 2, 0.12] });
      }
      crowd(g, tiers, 5);
      // royal box over the far side + banners on the rim
      box(g, 12, 6, 4, M("#6b1414", { r: 0.7 }), 0, 30, -58, 0.2);
      const bcols = ["#b3202a", "#1f4fb3", "#d4a017", "#1e8a4a"];
      for (let k = 0; k < 16; k++) {
        const a = (k / 16) * Math.PI * 2, R = 57;
        const pole = T.mesh(T.cyl(0.25, 0.25, 12, 8), M("#4a3a2a"), Math.cos(a) * R, 29, Math.sin(a) * R); g.add(pole);
        const fl2 = T.mesh(T.plane(4, 6), M(bcols[k % 4], { r: 0.8, side: THREE.DoubleSide }), Math.cos(a) * R, 31.5, Math.sin(a) * R, { cast: false });
        fl2.rotation.y = -a + Math.PI / 2; g.add(fl2);
      }
      // gate with portcullis at the back (the gap in the crowd) and braziers by the wall
      box(g, 10, 9, 2, M("#5a4632", { r: 0.9 }), 0, 4.5, -31.8, 0.1);
      for (let k = 0; k < 6; k++) box(g, 0.4, 8, 0.4, M("#2b2b2b", { m: 0.6, r: 0.4 }), -3.75 + k * 1.5, 4, -30.9, 0);
      for (const a of [3.4, 3.95, 5.45, 6.0]) {
        const R = 29, x = Math.cos(a) * R, z = Math.sin(a) * R, b = T.group(g, x, 0, z);
        box(b, 0.5, 3.2, 0.5, M("#3a3a3a", { m: 0.5 }), 0, 1.6, 0, 0); box(b, 1.6, 0.8, 1.6, M("#4a4a4a", { m: 0.6 }), 0, 3.4, 0, 0.1);
        const f = glowSprite(b, fire, 0, 4.6, 0, 3.2); flames.push([f, 3.2, a * 7]);
        solid(g, b);
      }
      g.updateMatrixWorld(true);
    }

    // ---- GREAT HALL of the academy: stone, tall glowing windows, long tables, banners, floating candles
    {
      const X = 2700, w = 40, d = 34, h = 30, g = set("hall", X, [w, d, h]);
      const stone = stoneTex("#8a7a6c", "#4a3c34", 512, [6, 4], 13);
      const floor = T.mesh(T.plane(w, d + 30), M("#ffffff", { map: lib.tilesTex("#4a4250", "#2a2430", 128, 128, 512, [6, 8], 8, 0.08), r: 0.55 }), 0, 0, 15, { cast: false }); floor.rotation.x = -Math.PI / 2; g.add(floor);
      const wm = M("#ffffff", { map: stone, r: 0.95 });
      box(g, w, h, 0.8, wm, 0, h / 2, -d / 2, 0); box(g, 0.8, h, d + 24, wm, -w / 2, h / 2, 12, 0); box(g, 0.8, h, d + 24, wm, w / 2, h / 2, 12, 0);
      const winM = M("#9fc4ff", { e: "#8fb6ff", ei: 1.6, r: 0.3 });
      for (const [x, z, ry] of [[-12, -d / 2 + 0.5, 0], [0, -d / 2 + 0.5, 0], [12, -d / 2 + 0.5, 0], [-w / 2 + 0.5, -6, Math.PI / 2], [-w / 2 + 0.5, 8, Math.PI / 2], [w / 2 - 0.5, -6, -Math.PI / 2], [w / 2 - 0.5, 8, -Math.PI / 2]]) {
        const wg = T.group(g, x, 0, z); wg.rotation.y = ry;
        box(wg, 4.4, 13, 0.3, winM, 0, 15, 0, 0);
        const arch = T.mesh(new THREE.CircleGeometry(2.2, 24, 0, Math.PI), winM, 0, 21.5, 0, { cast: false }); wg.add(arch);
        box(wg, 0.3, 13, 0.4, M("#2a2630"), 0, 15, 0.1, 0); box(wg, 4.4, 0.3, 0.4, M("#2a2630"), 0, 15, 0.1, 0);
      }
      // banners of four houses on the back wall
      const hc = [["#8e1b1b", "#d4a017"], ["#1b3f8e", "#c0c6cf"], ["#1e6a3a", "#c0c6cf"], ["#c49a1b", "#1a1a1a"]];
      hc.forEach(([a, b], i) => { const x = -15 + i * 10; box(g, 5, 11, 0.2, M(a, { r: 0.85 }), x, 21, -d / 2 + 1, 0); box(g, 5, 0.6, 0.25, M(b, { m: 0.4, r: 0.4 }), x, 15.8, -d / 2 + 1.05, 0);
        const em = T.mesh(new THREE.CircleGeometry(1.4, 6), M(b, { m: 0.5, r: 0.4 }), x, 21.5, -d / 2 + 1.15, { cast: false }); g.add(em); });
      // two long tables with benches
      for (const x of [-9, 9]) {
        solid(g, box(g, 4.6, 0.5, 26, M("#6b4326", { r: 0.7 }), x, 3.2, -1, 0.1));
        for (const z of [-12, -1, 10]) box(g, 0.6, 3, 0.6, M("#5a3820"), x, 1.5, z, 0);
        for (const s of [-1, 1]) box(g, 1.4, 0.4, 26, M("#5a3820", { r: 0.8 }), x + s * 3.4, 1.9, -1, 0.08);
        for (let k = 0; k < 6; k++) { const z = -12 + k * 4.4; box(g, 0.9, 0.2, 0.9, M("#d4a017", { m: 0.7, r: 0.3 }), x, 3.55, z, 0.05); }
      }
      // headmaster's lectern at the back
      solid(g, box(g, 3, 4.5, 2, M("#4a2c18", { r: 0.6 }), 0, 2.25, -d / 2 + 5, 0.15));
      const owl = T.mesh(new THREE.SphereGeometry(0.8, 12, 8), M("#d4a017", { m: 0.8, r: 0.3 }), 0, 5.2, -d / 2 + 5); g.add(owl);
      // floating candles
      const r = T.rng(21), cM = M("#f4ecd8", { r: 0.6 });
      for (let k = 0; k < 46; k++) {
        const x = (r() - 0.5) * (w - 6), z = -d / 2 + 3 + r() * (d + 4), y = 16 + r() * 9;
        const cg = T.group(g, x, y, z); box(cg, 0.35, 1.2 + r() * 0.6, 0.35, cM, 0, 0, 0, 0);
        const f = glowSprite(cg, warm, 0, 1.0, 0, 1.4); flames.push([f, 1.4, k]);
        cg.userData.bob = [y, r() * 6];
      }
      T.onFrame((c, ph) => { if (ph !== "pre" || !g.visible) return; for (const o of g.children) if (o.userData.bob) o.position.y = o.userData.bob[0] + 0.35 * Math.sin(c.T * 0.9 + o.userData.bob[1]); });
      lamp(g, "#ffa04a", 220, 0, 22, -4, 80); lamp(g, "#ffb768", 90, -12, 14, 8, 50); lamp(g, "#ffb768", 90, 12, 14, 8, 50); lamp(g, "#8fb0ff", 60, 0, 16, -d / 2 + 3, 40);
      // two wall torches by the lectern
      for (const x of [-6, 6]) { box(g, 0.4, 1.6, 0.4, M("#3a2a1a"), x, 9, -d / 2 + 1, 0); const f = glowSprite(g, fire, x, 10.4, -d / 2 + 1.4, 2.6); flames.push([f, 2.6, x]); }
      g.updateMatrixWorld(true);
    }

    // ---- LIBRARY: walls of books, a round reading table with a globe, hanging lamps, a ladder
    {
      const X = 2800, w = 30, d = 26, h = 22, g = set("library", X, [w, d, h]);
      const floor = T.mesh(T.plane(w, d + 30), M("#ffffff", { map: lib.planksTex("#6e4526", 512, [4, 6]), r: 0.7 }), 0, 0, 15, { cast: false }); floor.rotation.x = -Math.PI / 2; g.add(floor);
      const wm = M("#3a2418", { r: 0.8 });
      box(g, w, h, 0.8, wm, 0, h / 2, -d / 2, 0); box(g, 0.8, h, d + 24, wm, -w / 2, h / 2, 12, 0); box(g, 0.8, h, d + 24, wm, w / 2, h / 2, 12, 0);
      // book walls: instanced books on 7 shelves, back + side walls
      const bookG = new THREE.BoxGeometry(0.5, 1, 1.3), bm = new THREE.MeshStandardMaterial({ roughness: 0.75 });
      const spots = [], rs = T.rng(29);
      const shelf = (x0, x1, z, side) => { for (let s = 0; s < 7; s++) { const y = 1 + s * 2.6; box(g, side ? 1.6 : x1 - x0, 0.3, side ? x1 - x0 : 1.6, M("#5a3820"), side ? x0 : (x0 + x1) / 2, y - 0.15, side ? (z) : z, 0);
        let p = x0 + 0.3; while (p < x1 - 0.4) { const th = 0.35 + rs() * 0.3, hh = 1.5 + rs() * 0.8; spots.push([side, p + th / 2, y, z, th, hh]); p += th + 0.04; } } };
      shelf(-w / 2 + 1, w / 2 - 1, -d / 2 + 1.2, false);
      const bi = new THREE.InstancedMesh(bookG, bm, spots.length), m4 = new THREE.Matrix4(), col = new THREE.Color(), rr = T.rng(31);
      const bc = ["#8e1b1b", "#1b3f8e", "#1e6a3a", "#c49a1b", "#5a2a6e", "#7a4a20", "#2a6e6e", "#b0503a"];
      spots.forEach(([side, p, y, z, th, hh], i) => { m4.makeScale(th / 0.5, hh, 1); m4.setPosition(p, y + hh / 2, z); bi.setMatrixAt(i, m4); bi.setColorAt(i, col.set(bc[Math.floor(rr() * bc.length)])); });
      bi.instanceMatrix.needsUpdate = true; bi.instanceColor.needsUpdate = true; g.add(bi);
      for (const sx of [-1, 1]) { // side bookcases
        const sg = T.group(g, sx * (w / 2 - 1.2), 0, -2); sg.rotation.y = -sx * Math.PI / 2;
        box(sg, 14, 18, 1.6, M("#5a3820", { r: 0.8 }), 0, 9, -0.2, 0);
        for (let s = 0; s < 6; s++) for (let k = 0; k < 22; k++) box(sg, 0.5, 1.6 + (k % 3) * 0.3, 1.2, M(bc[(k + s * 3) % bc.length], { r: 0.75 }), -6.3 + k * 0.6, 1.9 + s * 2.8 + (k % 3) * 0.15, 0.5, 0);
        solid(g, sg);
      }
      // round table, globe, open book, candles
      solid(g, box(g, 0.8, 3, 0.8, M("#4a2c18"), 0, 1.5, -3, 0));
      const top = T.mesh(T.cyl(4, 4, 0.4, 32), M("#5a3820", { r: 0.5 }), 0, 3.1, -3); g.add(top); solid(g, top);
      const globe = T.mesh(new THREE.SphereGeometry(1.1, 24, 16), M("#2e6eb3", { r: 0.5 }), 2, 4.6, -3.6); g.add(globe);
      box(g, 2.2, 0.15, 1.6, M("#f4ecd8"), -1.2, 3.4, -2.4, 0.02);
      lamp(g, "#ffc27a", 110, 0, 14, 0, 50); lamp(g, "#6fc8ff", 25, -2.4, 4.6, -4.2, 16);
      const orb = T.mesh(new THREE.SphereGeometry(0.6, 20, 14), M("#9fdcff", { e: "#6fc8ff", ei: 2.2 }), -2.4, 3.9, -4.2); g.add(orb); glowSprite(g, blue, -2.4, 3.9, -4.2, 3.6);
      for (const [x, z] of [[-8, 2], [8, 2], [0, -9]]) { box(g, 0.1, 6, 0.1, M("#222"), x, h - 3, z, 0); const l = T.mesh(new THREE.SphereGeometry(0.7, 14, 10), M("#ffe2a8", { e: "#ffc870", ei: 2.4 }), x, h - 6.2, z); g.add(l); glowSprite(g, warm, x, h - 6.2, z, 4); }
      g.updateMatrixWorld(true);
    }

    // ---- NIGHT FOREST: clearing among tall dark trees, glowing mushrooms, fireflies, a stone circle
    {
      const X = 2900, g = set("forest", X, [80, 70, 40]);
      const fl = T.mesh(T.plane(160, 160), M("#ffffff", { map: lib.noiseTex("#1e3a24", ["#16301c", "#2a4a2e", "#13261a"], 900, 512, [12, 12], 17), r: 1 }), 0, 0, 0, { cast: false }); fl.rotation.x = -Math.PI / 2; g.add(fl);
      const r = T.rng(41), trunkM = M("#3a2a20", { r: 0.95 }), leafM = [M("#16351f", { r: 0.95 }), M("#1d4228", { r: 0.95 }), M("#12301c", { r: 0.95 })];
      for (let k = 0; k < 70; k++) {
        const a = r() * Math.PI * 2, R = 18 + r() * 45, x = Math.cos(a) * R, z = Math.sin(a) * R - 6;
        if (z > 14 && Math.abs(x) < 14) continue; // keep the camera side open
        const s = 0.8 + r() * 0.7, tg = T.group(g, x, 0, z);
        box(tg, 1.6 * s, 16 * s, 1.6 * s, trunkM, 0, 8 * s, 0, 0.1);
        for (let j = 0; j < 3; j++) box(tg, (7 - j * 1.8) * s, 3.2 * s, (7 - j * 1.8) * s, leafM[(k + j) % 3], 0, (14 + j * 3) * s, 0, 0.3);
        solid(g, tg);
      }
      // stone circle around the clearing centre
      for (let k = 0; k < 9; k++) { const a = (k / 9) * Math.PI * 2, x = Math.cos(a) * 11, z = Math.sin(a) * 11 - 6; if (z > 3) continue; solid(g, box(g, 1.6, 4 + r() * 2, 1.2, M("#6a6e78", { r: 0.95 }), x, 2.4, z, 0.2)); }
      // glowing mushrooms
      const mc = ["#57ffd0", "#8f7bff", "#ff7bd8"];
      for (let k = 0; k < 40; k++) {
        const a = r() * Math.PI * 2, R = 9 + r() * 22, x = Math.cos(a) * R, z = Math.sin(a) * R - 6; if (z > 10 && Math.abs(x) < 10) continue;
        const c = mc[k % 3], s = 0.5 + r() * 0.8, mg = T.group(g, x, 0, z);
        box(mg, 0.3 * s, 1.0 * s, 0.3 * s, M("#e8e0d0"), 0, 0.5 * s, 0, 0);
        const cap = T.mesh(new THREE.SphereGeometry(0.75 * s, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), M(c, { e: c, ei: 1.8 }), 0, 1.0 * s, 0, { cast: false }); mg.add(cap);
        glowSprite(mg, k % 3 === 0 ? green : blue, 0, 1.2 * s, 0, 2.4 * s);
      }
      lamp(g, "#7f9cff", 220, -10, 30, -20, 120); lamp(g, "#57ffd0", 30, -6, 2, -2, 22); lamp(g, "#8f7bff", 30, 7, 2, -9, 22);
      // fireflies: 160 points that drift (computed from time)
      const N = 160, pos = new Float32Array(N * 3), seeds = [];
      for (let k = 0; k < N; k++) seeds.push([(r() - 0.5) * 60, 1 + r() * 9, (r() - 0.5) * 50 - 6, r() * 10]);
      const pg = new THREE.BufferGeometry(); pg.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      const pts = new THREE.Points(pg, new THREE.PointsMaterial({ color: new THREE.Color(2.4, 2.6, 1.2), size: 0.35, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
      pts.frustumCulled = false; g.add(pts);
      T.onFrame((c, ph) => { if (ph !== "pre" || !g.visible) return; seeds.forEach(([x, y, z, k], i) => { pos[i * 3] = x + 1.6 * T.wob(c.T, 0.25, k); pos[i * 3 + 1] = y + 0.8 * T.wob(c.T, 0.3, k + 3); pos[i * 3 + 2] = z + 1.6 * T.wob(c.T, 0.22, k + 7); }); pg.attributes.position.needsUpdate = true; });
      g.updateMatrixWorld(true);
    }
  });
})();
