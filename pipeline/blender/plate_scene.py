"""Builds the photoreal plate scene in Blender (pipeline/plate.py prep), saves it and bakes the explosion.

  blender -b --factory-startup -P pipeline/blender/plate_scene.py -- <job_dir>

<job_dir> holds meta.json (frames, fps, camera relative to the actor, film look) and assets/ (Poly Haven CC0: hdri.hdr,
rock_*, snow_*, grass_* texture maps). Writes <job_dir>/scene.blend and the explosion cache in <job_dir>/cache_exp.

The shot: the actor stands on a floating rock that flies sideways, fast, over a mountain range; the camera rides along.
At the end the rock flies into an explosion (Mantaflow fire and smoke) that fills the frame.
"""
import json, math, os, sys, random
import bpy, bmesh
from mathutils import Vector, Quaternion, noise

JOB = sys.argv[sys.argv.index("--") + 1]
meta = json.load(open(os.path.join(JOB, "meta.json")))
A = os.path.join(JOB, "assets")
N, FPS = meta["frames"], meta["fps"]
SPEED = 62.0             # m/s sideways
ALT = 230.0              # flight height above the valley floor
FC = max(10, N - 6)      # frame the rock reaches the fireball (Blender frames are 1..N)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = N
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100


def v3(a):  # three (x, y, z) Y-up -> Blender (x, -z, y)
    return Vector((a[0], -a[2], a[1]))


def tex_nodes(nt, prefix, scale, coord):
    """PBR maps of one Poly Haven texture (box projected), returns (color, roughness, normal) sockets."""
    N_, L_ = nt.nodes, nt.links
    out = {}
    for key, cs in (("diff", "sRGB"), ("rough", "Non-Color"), ("nor", "Non-Color")):
        f = os.path.join(A, f"{prefix}_{key}.jpg")
        if not os.path.exists(f): f = f[:-4] + ".png"
        if not os.path.exists(f): continue
        n = N_.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f); n.image.colorspace_settings.name = cs
        n.projection = "BOX"; n.projection_blend = 0.25
        mp = N_.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
        L_.new(coord, mp.inputs["Vector"]); L_.new(mp.outputs[0], n.inputs["Vector"]); out[key] = n
    nm = None
    if "nor" in out:
        nm = N_.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2; L_.new(out["nor"].outputs[0], nm.inputs["Color"])
    return (out["diff"].outputs[0] if "diff" in out else None, out["rough"].outputs[0] if "rough" in out else None, nm.outputs[0] if nm else None)


def pbr_mix(name, layers):
    """layers: [(prefix, tile_m, factor_socket_builder or None)] mixed bottom-up into one Principled BSDF."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links
    bsdf = N_["Principled BSDF"]
    tc = N_.new("ShaderNodeTexCoord"); coord = tc.outputs["Object"]
    geo = N_.new("ShaderNodeNewGeometry")
    col = rough = nor = None
    for prefix, tile, fac in layers:
        c, r, n = tex_nodes(nt, prefix, 1.0 / tile, coord)
        if c is None: continue
        if col is None: col, rough, nor = c, r, n; continue
        f = fac(nt, geo)
        mc = N_.new("ShaderNodeMix"); mc.data_type = "RGBA"; L_.new(f, mc.inputs["Factor"]); L_.new(col, mc.inputs[6]); L_.new(c, mc.inputs[7]); col = mc.outputs[2]
        if r is not None and rough is not None:
            mr = N_.new("ShaderNodeMix"); L_.new(f, mr.inputs["Factor"]); L_.new(rough, mr.inputs[2]); L_.new(r, mr.inputs[3]); rough = mr.outputs[0]
        if n is not None and nor is not None:
            mn = N_.new("ShaderNodeMix"); mn.data_type = "VECTOR"; L_.new(f, mn.inputs["Factor"]); L_.new(nor, mn.inputs[4]); L_.new(n, mn.inputs[5]); nor = mn.outputs[1]
    if col is not None: L_.new(col, bsdf.inputs["Base Color"])
    if rough is not None: L_.new(rough, bsdf.inputs["Roughness"])
    if nor is not None: L_.new(nor, bsdf.inputs["Normal"])
    return m


def by_height(lo, hi, flat_only=False):
    def f(nt, geo):
        N_, L_ = nt.nodes, nt.links
        sep = N_.new("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Position"], sep.inputs[0])
        nz = N_.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02
        add = N_.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; L_.new(nz.outputs["Fac"], add.inputs[0]); add.inputs[1].default_value = 60; L_.new(sep.outputs["Z"], add.inputs[2])
        mr = N_.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi
        L_.new(add.outputs[0], mr.inputs["Value"]); out = mr.outputs["Result"]
        if flat_only:  # snow and grass stay on gentle slopes
            sn = N_.new("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Normal"], sn.inputs[0])
            sl = N_.new("ShaderNodeMapRange"); sl.inputs["From Min"].default_value = 0.55; sl.inputs["From Max"].default_value = 0.8
            L_.new(sn.outputs["Z"], sl.inputs["Value"])
            mul = N_.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L_.new(out, mul.inputs[0]); L_.new(sl.outputs["Result"], mul.inputs[1]); out = mul.outputs[0]
        return out
    return f


def steep_or_high(lo, hi):
    """Rock: on steep slopes anywhere, and everywhere above lo..hi metres."""
    f0 = by_height(lo, hi)
    def f(nt, geo):
        N_, L_ = nt.nodes, nt.links
        h = f0(nt, geo)
        sn = N_.new("ShaderNodeSeparateXYZ"); L_.new(geo.outputs["Normal"], sn.inputs[0])
        st = N_.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.82; st.inputs["From Max"].default_value = 0.62
        L_.new(sn.outputs["Z"], st.inputs["Value"])
        mx = N_.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L_.new(h, mx.inputs[0]); L_.new(st.outputs["Result"], mx.inputs[1]); return mx.outputs[0]
    return f


# ---------------------------------------------------------------- terrain: ridged mountains on both sides of a wide valley
size, res = 3600.0, 700
bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=(0, 1300, 0))
terrain = bpy.context.active_object; terrain.name = "terrain"
me = terrain.data
co = [0.0] * (len(me.vertices) * 3); me.vertices.foreach_get("co", co)
for i in range(0, len(co), 3): co[i + 1] += 1300           # grid verts are local: move them to world Y
# a green valley under the flight, a snowy range 1.5-3 km behind the actor; peaks scaled to PEAK metres
PEAK = meta.get("peak", 560.0)
ridges = []
for i in range(0, len(co), 3):
    x, y = co[i], co[i + 1]
    ridges.append(noise.ridged_multi_fractal(Vector((x / 650, y / 650, 0.3)), 0.9, 2.1, 5, 1.0, 2.2, noise_basis="PERLIN_ORIGINAL"))
rmax = max(ridges) or 1.0
for k, i in enumerate(range(0, len(co), 3)):
    x, y = co[i], co[i + 1]
    hills = noise.fractal(Vector((x / 260, y / 260, 1.7)), 0.8, 2.0, 4, noise_basis="PERLIN_ORIGINAL")
    t = min(1.0, max(0.0, (y - 1000) / 700)); t = t * t * (3 - 2 * t)
    co[i + 2] = 22 * hills + t * (140 + (PEAK - 140) * ridges[k] / rmax)
for i in range(0, len(co), 3): co[i + 1] -= 1300
me.vertices.foreach_set("co", co); me.update()
for p in me.polygons: p.use_smooth = True
sub = terrain.modifiers.new("smooth", "SUBSURF"); sub.levels = 0; sub.render_levels = 1
terrain.data.materials.append(pbr_mix("terrain", [("grass", 40.0, None), ("rock", 60.0, steep_or_high(150, 280)), ("snow", 45.0, by_height(380, 470, True))]))

# ---------------------------------------------------------------- the flying rock and the rig
rig = bpy.data.objects.new("rig", None); sc.collection.objects.link(rig)
x0 = -SPEED * (FC - 1) / FPS                 # the rock is at x = 0 on the contact frame
for f, x in ((1, x0), (N + 1, x0 + SPEED * N / FPS)):
    rig.location = (x, 0, ALT); rig.keyframe_insert("location", frame=f)
for fc in rig.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
# gentle bob and bank, so it feels like flying
rig.rotation_euler = (0, 0, 0)
for f in range(1, N + 2, 6):
    rig.rotation_euler = (0.02 * math.sin(f * 0.21), 0.035 * math.sin(f * 0.13), 0); rig.keyframe_insert("rotation_euler", frame=f)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.0, location=(0, 0, 0))
rock = bpy.context.active_object; rock.name = "rock"
bm = bmesh.new(); bm.from_mesh(rock.data)
for v in bm.verts:
    p = v.co.copy(); n = noise.fractal(p * 1.6, 0.7, 2.0, 5)
    p.x *= 2.3; p.y *= 2.0; p.z *= 1.6 if p.z < 0 else 0.25
    p *= 1 + 0.22 * n
    if p.z > -0.05: p.z = -0.06 - 0.03 * noise.noise(p * 3)
    v.co = p
bm.to_mesh(rock.data); bm.free()
for p in rock.data.polygons: p.use_smooth = True
rock.location = (0, 0, -0.02); rock.parent = rig
rock.data.materials.append(pbr_mix("rock_m", [("rock", 1.2, None)]))

# rock spires close to the flight path: they rush past (motion blur) and sell the speed
spire_mat = pbr_mix("spire_m", [("rock", 6.0, None)])
rnd = random.Random(11)
x_start, x_end = x0 - 60, x0 + SPEED * N / FPS + 60
for k in range(8):
    sx = x_start + (x_end - x_start) * (k + rnd.random() * 0.6) / 8
    sy = rnd.choice([rnd.uniform(75, 130), rnd.uniform(180, 380)])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=(sx, sy, 0))
    sp = bpy.context.active_object; sp.name = f"spire{k}"
    bm = bmesh.new(); bm.from_mesh(sp.data)
    for v in bm.verts:
        q = v.co.copy(); q *= 1 + 0.3 * noise.fractal(q * 2.2 + Vector((k, 0, 0)), 0.7, 2.0, 4); v.co = q
    bm.to_mesh(sp.data); bm.free()
    for p in sp.data.polygons: p.use_smooth = True
    top = ALT + rnd.uniform(-60, 10)
    sp.scale = (rnd.uniform(9, 18), rnd.uniform(9, 18), (top + 10) / 2); sp.location.z = (top - 10) / 2
    sp.rotation_euler = (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), rnd.uniform(0, 6.3))
    sp.data.materials.append(spire_mat)

# camera: the film's framing of the actor, held for the whole flight
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cr = meta["cam"]
x, y, z, w = cr["quat"]
cam.parent = rig
cam.rotation_mode = "QUATERNION"
CAM_BACK = meta.get("cam_back", 1.9)  # wider than the film's close-up, so the landscape reads
head = Vector((0, 0, 1.6)); cam.location = head + (v3(cr["pos"]) - head) * CAM_BACK
cam.rotation_quaternion = Quaternion((1, 0, 0), math.radians(90 + meta.get("cam_tilt", 8))) @ Quaternion((w, x, y, z))
cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(cr["fov"]); cam.data.clip_start = 0.05; cam.data.clip_end = 6000
for f in range(1, N + 1, 3):  # small handheld shake, more right before the hit
    k = 1 + 3 * max(0, (f - (FC - 15)) / 15)
    cam.delta_location = (0.03 * k * noise.noise(Vector((f * 0.31, 0, 0))), 0, 0.03 * k * noise.noise(Vector((0, f * 0.27, 0))))
    cam.keyframe_insert("delta_location", frame=f)

# ---------------------------------------------------------------- sky: photographic HDRI (light and background), sun aligned
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
nt = world.node_tree; Nw, Lw = nt.nodes, nt.links
env = Nw.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(A, "hdri.hdr"))
mp = Nw.new("ShaderNodeMapping"); tc = Nw.new("ShaderNodeTexCoord"); Lw.new(tc.outputs["Generated"], mp.inputs["Vector"]); Lw.new(mp.outputs[0], env.inputs["Vector"])
# find the sun in the HDRI (brightest pixel of a small copy) and turn it behind the camera, a little to the left
small = env.image.copy(); small.scale(256, 128); px = list(small.pixels)
best = max(range(256 * 128), key=lambda i: px[4 * i] + px[4 * i + 1] + px[4 * i + 2])
u = (best % 256 + 0.5) / 256                         # 0..1 across the panorama
sun_az = (u - 0.5) * 2 * math.pi                     # Blender equirect: u = atan2(y, -x) / 2pi + 0.5
# the mapping rotation adds to that angle; the camera looks along +Y, so "behind the camera, a bit to its left" is
# the direction (-0.4, -1, 0): atan2(-1, 0.4) = -68 deg
want = math.radians(meta.get("sun_from", -68))
rot = want - sun_az if "hdri_rot" not in meta or meta.get("hdri_auto", True) else math.radians(meta["hdri_rot"])
print("HDRI sun at u=%.3f, rotating %.1f deg" % (u, math.degrees(rot)))
mp.inputs["Rotation"].default_value = (0, 0, rot)
bg = Nw["Background"]; Lw.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
world.mist_settings.start = 200; world.mist_settings.depth = 3800; world.mist_settings.falloff = "QUADRATIC"

# ---------------------------------------------------------------- explosion: fire and smoke right on the flight path
P = Vector((2.0, 12.0, ALT + 0.5))   # behind the actor, on his path: it grows in the background, then swallows the camera
bpy.ops.mesh.primitive_cube_add(size=1, location=P + Vector((0, -10, 6)))
dom = bpy.context.active_object; dom.name = "explosion"; dom.scale = (70, 76, 56)
md = dom.modifiers.new("Fluid", "FLUID"); md.fluid_type = "DOMAIN"; ds = md.domain_settings
ds.domain_type = "GAS"; ds.resolution_max = 128; ds.use_adaptive_domain = False
ds.cache_directory = "//cache_exp"; ds.cache_type = "ALL"; ds.cache_data_format = "OPENVDB"
ds.cache_frame_start = max(1, FC - 26); ds.cache_frame_end = N
for k, v in dict(vorticity=0.35, flame_vorticity=0.8, burning_rate=0.55, flame_smoke=1.4, alpha=0.6, beta=1.4,
                 use_dissolve_smoke=True, dissolve_speed=45, time_scale=1.0).items():
    try: setattr(ds, k, v)
    except Exception as e: print("skip", k, e)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=3.0, location=P)
src = bpy.context.active_object; src.name = "burst"
mf = src.modifiers.new("Fluid", "FLUID"); mf.fluid_type = "FLOW"; fs = mf.flow_settings
fs.flow_type = "BOTH"; fs.flow_behavior = "INFLOW"; fs.surface_distance = 1.6; fs.use_initial_velocity = True; fs.velocity_normal = 26
fs.temperature = 2.5
for f, fuel, dens in ((FC - 27, 0, 0), (FC - 25, 3.0, 1.2), (FC - 6, 3.0, 1.2), (FC - 3, 0, 0)):
    fs.fuel_amount = fuel; fs.density = dens
    fs.keyframe_insert("fuel_amount", frame=f); fs.keyframe_insert("density", frame=f)
src.hide_render = True
for f, h in ((1, True), (FC - 27, True), (FC - 26, False)):  # the empty domain must not veil the shot before the blast
    dom.hide_render = h; dom.keyframe_insert("hide_render", frame=f)
vm = bpy.data.materials.new("fire"); vm.use_nodes = True; vn = vm.node_tree; VN, VL = vn.nodes, vn.links
for n in list(VN): VN.remove(n)
vo = VN.new("ShaderNodeOutputMaterial"); pv = VN.new("ShaderNodeVolumePrincipled")
pv.inputs["Color"].default_value = (0.012, 0.011, 0.01, 1); pv.inputs["Density"].default_value = 18
af = VN.new("ShaderNodeAttribute"); af.attribute_name = "flame"
mul = VN.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 18
VL.new(af.outputs["Fac"], mul.inputs[0]); VL.new(mul.outputs[0], pv.inputs["Blackbody Intensity"])
pv.inputs["Temperature"].default_value = 1550
VL.new(pv.outputs[0], vo.inputs["Volume"]); dom.data.materials.append(vm)

# ---------------------------------------------------------------- chaos: the realm is falling apart around the flight
# burning debris tumbling past, meteors streaking down the sky, distant blasts flashing on the peaks, embers whipping by.
CH = random.Random(23)
T_END = (N + 1) / FPS


def emission_mat(name, rgb, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt_ = m.node_tree
    for n in list(nt_.nodes): nt_.nodes.remove(n)
    o = nt_.nodes.new("ShaderNodeOutputMaterial"); e = nt_.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*rgb, 1); e.inputs["Strength"].default_value = strength
    nt_.links.new(e.outputs[0], o.inputs["Surface"]); return m, e


def lumpy(name, r, sub=2, amt=0.35, seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(0, 0, 0))
    ob = bpy.context.active_object; ob.name = name
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for v in bm.verts:
        q = v.co.copy(); q *= 1 + amt * noise.fractal(q * (2.0 / r) + Vector((seed, seed * 0.3, 0)), 0.7, 2.0, 3); v.co = q
    bm.to_mesh(ob.data); bm.free()
    return ob


def fly(ob, p0, vel, spin, f0=1, f1=N + 1):
    """Straight line + steady spin, keyed at both ends with linear interpolation."""
    for f in (f0, f1):
        t = (f - f0) / FPS
        ob.location = p0 + vel * t
        ob.rotation_euler = (spin[0] * t, spin[1] * t, spin[2] * t)
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def rig_at(f):
    return Vector((x0 + SPEED * (f - 1) / FPS, 0, ALT))


lava_m, _ = emission_mat("lava", (1.0, 0.32, 0.05), 6.0)
debris_mat = pbr_mix("debris_m", [("rock", 2.0, None)])
# 1) debris: rocks of all sizes tumbling across and past the flight, some of them on fire
for k in range(int(meta.get("debris", 46))):
    f_mid = CH.uniform(1, N)
    side = CH.choice([-1, 1])
    near = k % 3 == 0
    off = Vector((CH.uniform(-25, 40), CH.uniform(6, 22) if near else CH.uniform(25, 240), CH.uniform(-28, 30)))
    p_mid = rig_at(f_mid) + off
    vel = Vector((SPEED * CH.uniform(-0.25, 0.55), side * CH.uniform(2, 14), CH.uniform(-22, 6)))
    p0 = p_mid - vel * ((f_mid - 1) / FPS)
    r = CH.uniform(0.25, 0.9) if near else CH.uniform(0.8, 5.5)
    ob = lumpy(f"debris{k}", r, 2, 0.4, k)
    ob.data.materials.append(debris_mat)
    if k % 4 == 0:   # burning: a glowing core shell slightly inside, so the cracks glow
        ob.data.materials.append(lava_m)
        for i, poly in enumerate(ob.data.polygons): poly.material_index = 1 if (i * 7 + k) % 5 == 0 else 0
    fly(ob, p0, vel, (CH.uniform(-3, 3), CH.uniform(-3, 3), CH.uniform(-3, 3)))
# 2) meteors: fireballs with long glowing tails, streaking down behind the mountains
for k in range(int(meta.get("meteors", 9))):
    f0 = int(CH.uniform(1, max(2, N - 12)))
    dist = CH.uniform(500, 1800)
    start = rig_at(f0) + Vector((CH.uniform(-700, 900), dist, CH.uniform(350, 700)))
    vel = Vector((CH.uniform(-140, 140), CH.uniform(-60, 60), -CH.uniform(260, 420)))
    head, _ = emission_mat(f"meteor{k}", (1.0, 0.55, 0.18), 40.0)
    tailm, _ = emission_mat(f"tail{k}", (1.0, 0.3, 0.06), 9.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=CH.uniform(5, 12), location=(0, 0, 0)); hd = bpy.context.active_object; hd.data.materials.append(head)
    bpy.ops.mesh.primitive_cone_add(radius1=1.0, radius2=0.0, depth=1.0, location=(0, 0, 0)); tl = bpy.context.active_object; tl.data.materials.append(tailm)
    L = CH.uniform(120, 260)
    tl.scale = (hd.dimensions.x * 0.45, hd.dimensions.x * 0.45, L); tl.parent = hd
    d = (-vel).normalized(); tl.location = d * (L / 2); tl.rotation_mode = "QUATERNION"; tl.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(-d)
    for f, h in ((1, True), (f0, False)): hd.hide_render = h; hd.keyframe_insert("hide_render", frame=f); tl.hide_render = h; tl.keyframe_insert("hide_render", frame=f)
    fly(hd, start - vel * ((f0 - 1) / FPS), vel, (0, 0, 0))
# 3) distant blasts: flashes that bloom on the peaks and light the clouds
for k in range(int(meta.get("blasts", 4))):
    fb = int(CH.uniform(4, max(5, N - 10)))
    pos = rig_at(fb) + Vector((CH.uniform(-500, 600), CH.uniform(700, 1700), CH.uniform(80, 260)))
    m, em = emission_mat(f"blast{k}", (1.0, 0.6, 0.25), 0.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=pos); b = bpy.context.active_object; b.data.materials.append(m)
    for f, sz, st in ((fb - 1, 0.1, 0.0), (fb, 20, 80.0), (fb + 4, 55, 30.0), (fb + 12, 85, 0.0)):
        b.scale = (sz, sz, sz); b.keyframe_insert("scale", frame=max(1, f)); em.inputs["Strength"].default_value = st; em.inputs["Strength"].keyframe_insert("default_value", frame=max(1, f))
    lt = bpy.data.lights.new(f"blastL{k}", "POINT"); lo = bpy.data.objects.new(f"blastL{k}", lt); sc.collection.objects.link(lo); lo.location = pos
    lt.color = (1.0, 0.6, 0.3); lt.shadow_soft_size = 40
    for f, e in ((fb - 1, 0), (fb, 4e8), (fb + 6, 1e8), (fb + 14, 0)):
        lt.energy = e; lt.keyframe_insert("energy", frame=max(1, f))
# 4) embers: hundreds of tiny sparks whipping past the camera (motion blur turns them into streaks)
ember_m, _ = emission_mat("ember", (1.0, 0.45, 0.1), 25.0)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.05, location=(0, 0, 0)); proto = bpy.context.active_object; proto.data.materials.append(ember_m)
for k in range(int(meta.get("embers", 160))):
    ob = proto.copy(); ob.data = proto.data; sc.collection.objects.link(ob)
    f_mid = CH.uniform(1, N)
    p_mid = rig_at(f_mid) + Vector((CH.uniform(-14, 20), CH.uniform(-6, 30), CH.uniform(-6, 10)))
    vel = Vector((SPEED * CH.uniform(-0.6, 0.2), CH.uniform(-6, 6), CH.uniform(-4, 14)))
    s_ = CH.uniform(0.6, 2.2); ob.scale = (s_, s_, s_)
    fly(ob, p_mid - vel * ((f_mid - 1) / FPS), vel, (0, 0, 0))
proto.hide_render = True
# 5) the sky darkens toward red and the camera shakes harder: something is very wrong with this world
for f in range(1, N + 1, 2):
    k = 2.2 + 3 * max(0, (f - (FC - 15)) / 15)
    cam.delta_location = (0.05 * k * noise.noise(Vector((f * 0.41, 3, 0))), 0, 0.05 * k * noise.noise(Vector((5, f * 0.37, 0))))
    cam.delta_rotation_euler = (0.004 * k * noise.noise(Vector((f * 0.29, 7, 1))), 0.006 * k * noise.noise(Vector((2, f * 0.33, 4))), 0)
    cam.keyframe_insert("delta_location", frame=f); cam.keyframe_insert("delta_rotation_euler", frame=f)
tint = Nw.new("ShaderNodeMixRGB"); tint.blend_type = "MULTIPLY"; tint.inputs[2].default_value = (1.0, 0.62, 0.5, 1)
Lw.new(env.outputs["Color"], tint.inputs[1]); Lw.new(tint.outputs[0], bg.inputs["Color"])
for f, v in ((1, 0.25), (N, 0.6)):
    tint.inputs[0].default_value = v; tint.inputs[0].keyframe_insert("default_value", frame=f)

# ---------------------------------------------------------------- render settings (Cycles, CPU)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 32; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.006
sc.cycles.use_denoising = True
for k, v in dict(denoiser="OPENIMAGEDENOISE", max_bounces=6, volume_bounces=1, volume_step_rate=3.0, caustics_reflective=False,
                 caustics_refractive=False, blur_glossy=1.0).items():
    try: setattr(sc.cycles, k, v)
    except Exception as e: print("skip", k, e)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.use_persistent_data = False  # True mixes up the per-frame actor textures
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.2
bpy.context.view_layer.use_pass_mist = True; bpy.context.view_layer.use_pass_z = True
# compositor: aerial haze from the mist pass, tinted like the horizon
sc.use_nodes = True; ct = sc.node_tree
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new("CompositorNodeRLayers"); comp = ct.nodes.new("CompositorNodeComposite")
hz = ct.nodes.new("CompositorNodeMixRGB"); hz.inputs[2].default_value = (0.62, 0.72, 0.86, 1)
k = ct.nodes.new("CompositorNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.3
zl = ct.nodes.new("CompositorNodeMath"); zl.operation = "LESS_THAN"; zl.inputs[1].default_value = 20000
ct.links.new(rl.outputs["Depth"], zl.inputs[0])
k2 = ct.nodes.new("CompositorNodeMath"); k2.operation = "MULTIPLY"; ct.links.new(rl.outputs["Mist"], k2.inputs[0]); ct.links.new(zl.outputs[0], k2.inputs[1])
ct.links.new(k2.outputs[0], k.inputs[0]); ct.links.new(k.outputs[0], hz.inputs[0]); ct.links.new(rl.outputs["Image"], hz.inputs[1])
gl = ct.nodes.new("CompositorNodeGlare")
for t in ("BLOOM", "FOG_GLOW"):
    try: gl.glare_type = t; break
    except Exception: pass
for kk, vv in dict(quality="HIGH", threshold=1.2, mix=-0.7, size=8).items():
    try: setattr(gl, kk, vv)
    except Exception: pass
ct.links.new(hz.outputs[0], gl.inputs["Image"]); ct.links.new(gl.outputs["Image"], comp.inputs["Image"])

out = os.path.join(JOB, "scene.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, "frames", N, "contact", FC)
# bake the explosion (the cache goes next to the .blend)
with bpy.context.temp_override(object=dom, active_object=dom, selected_objects=[dom], scene=sc):
    bpy.ops.fluid.bake_all()
bpy.ops.wm.save_as_mainfile(filepath=out)
print("BAKED", os.listdir(os.path.join(JOB, "cache_exp")) if os.path.exists(os.path.join(JOB, "cache_exp")) else "no cache")
