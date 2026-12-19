"""Renders one exported moment (tools/compare.mjs -> C_<i>.glb + .json) in Blender.

  blender -b --factory-startup -P tools/blender_still.py -- cmp/C_0.glb cmp/C_0.json cmp/C_0.png [EEVEE|CYCLES] [samples]

Light is rebuilt from the film's own values (sun, fill, spot, point lights, hemisphere sky/ground, fog) because Three.js and
Blender measure light differently; the sky the camera sees is the film's gradient. Prints RENDER_SECONDS=<s>.
"""
import json, math, sys, time
import bpy
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, INFO, OUT = argv[:3]
ENGINE = (argv[3] if len(argv) > 3 else "EEVEE").upper()
SAMPLES = int(argv[4]) if len(argv) > 4 else 64
info = json.load(open(INFO))


def v3(a):  # three (x, y, z) Y-up -> Blender (x, -z, y) Z-up
    return Vector((a[0], -a[2], a[1]))


def rgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)  # sRGB -> linear


def setattrs(obj, **kw):
    for k, v in kw.items():
        try: setattr(obj, k, v)
        except Exception as e: print("skip", k, e)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type == "LIGHT": bpy.data.objects.remove(o, do_unlink=True)

# camera: placed from the film's camera (world pose), vertical field of view
cams = [o for o in sc.objects if o.type == "CAMERA"]
cam = cams[0] if cams else bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
if not cams: sc.collection.objects.link(cam)
cam.parent = None
cam.location = v3(info["cam"]["pos"])
x, y, z, w = info["cam"]["quat"]
q_three = Quaternion((w, x, y, z))
conv = Quaternion((1, 0, 0), math.radians(90))  # Y-up -> Z-up
cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = conv @ q_three
cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(info["fov"])
cam.data.clip_start = max(0.05, info["near"]); cam.data.clip_end = info["far"]
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100


def light(kind, name, pos, color, energy, target=None, **kw):
    d = bpy.data.lights.new(name, kind); d.color = rgb(color); d.energy = energy
    for k, v in kw.items(): setattrs(d, **{k: v})
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = v3(pos)
    if target is not None:
        e = bpy.data.objects.new(name + "_t", None); sc.collection.objects.link(e); e.location = v3(target)
        c = o.constraints.new("TRACK_TO"); c.target = e; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return o


s = info["sun"]
light("SUN", "sun", s["pos"], s["color"], s["i"] * 1.9, s["target"], angle=math.radians(2.5))
f = info["fill"]
light("SUN", "fill", f["pos"], f["color"], f["i"] * 1.2, [0, 0, 0], angle=math.radians(10))
sp = info["spot"]
if sp["i"] > 0:
    light("SPOT", "spot", sp["pos"], sp["color"], sp["i"] * 90, sp["target"], spot_size=sp["angle"] * 2, spot_blend=sp["pen"], shadow_soft_size=0.3)
for i, p in enumerate(info["points"]):
    if p["i"] > 0:
        light("POINT", f"pt{i}", p["pos"], p["color"], p["i"] * 70, shadow_soft_size=0.25)

# world: hemisphere light (sky above, ground below) for lighting; the film's sky gradient for what the camera sees
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
nt = world.node_tree; N = nt.nodes; L = nt.links
for n in list(N): N.remove(n)
out = N.new("ShaderNodeOutputWorld")
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])


def gradient(cols, z_in):
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.0; r.color_ramp.elements[1].position = 1.0
    r.color_ramp.elements[0].color = (*rgb(cols[0]), 1); r.color_ramp.elements[1].color = (*rgb(cols[-1]), 1)
    if len(cols) == 3:
        e = r.color_ramp.elements.new(0.5); e.color = (*rgb(cols[1]), 1)
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    L.new(z_in, mr.inputs["Value"]); L.new(mr.outputs["Result"], r.inputs["Fac"]); return r


hemi = gradient([info["hemi"]["ground"], info["hemi"]["sky"]], sep.outputs["Z"])
sky = gradient([info["sky"]["bot"], info["sky"]["mid"], info["sky"]["top"]], sep.outputs["Z"])
bg_light = N.new("ShaderNodeBackground"); L.new(hemi.outputs["Color"], bg_light.inputs["Color"]); bg_light.inputs["Strength"].default_value = info["hemi"]["i"] * 0.45
bg_cam = N.new("ShaderNodeBackground"); L.new(sky.outputs["Color"], bg_cam.inputs["Color"]); bg_cam.inputs["Strength"].default_value = 1.0
lp = N.new("ShaderNodeLightPath"); mix = N.new("ShaderNodeMixShader")
L.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"]); L.new(bg_light.outputs[0], mix.inputs[1]); L.new(bg_cam.outputs[0], mix.inputs[2])
L.new(mix.outputs[0], out.inputs["Surface"])

# engine
if ENGINE == "CYCLES":
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    setattrs(sc.cycles, denoiser="OPENIMAGEDENOISE", max_bounces=6)
else:
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    e = sc.eevee
    setattrs(e, taa_render_samples=SAMPLES, use_raytracing=True, ray_tracing_method="SCREEN", use_shadows=True, shadow_ray_count=2,
             shadow_step_count=8, use_gtao=True, gtao_distance=1.2, use_bloom=True, bloom_intensity=0.06, use_soft_shadows=True,
             fast_gi_method="GLOBAL_ILLUMINATION", use_fast_gi=True)
    try:
        e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.use_denoise = True
    except Exception as ex: print("skip rt options", ex)

# colour: AgX, a touch more saturation like the film's grade
vs = sc.view_settings
setattrs(vs, view_transform="AgX", look="AgX - Punchy", exposure=math.log2(max(info["post"]["exposure"], 0.05)) + 0.1)

# compositor: fog from the mist pass, bloom glare, vignette
sc.use_nodes = True
ct = sc.node_tree; CN = ct.nodes; CL = ct.links
for n in list(CN): CN.remove(n)
rl = CN.new("CompositorNodeRLayers"); comp = CN.new("CompositorNodeComposite")
last = rl.outputs["Image"]
if info.get("fog"):
    bpy.context.view_layer.use_pass_mist = True
    world.mist_settings.start = info["fog"]["near"]; world.mist_settings.depth = max(1, info["fog"]["far"] - info["fog"]["near"]); world.mist_settings.falloff = "LINEAR"
    fm = CN.new("CompositorNodeMixRGB"); fm.inputs[2].default_value = (*rgb(info["fog"]["color"]), 1)
    fk = CN.new("CompositorNodeMath"); fk.operation = "MULTIPLY"; fk.inputs[1].default_value = 0.8
    CL.new(rl.outputs["Mist"], fk.inputs[0]); CL.new(fk.outputs[0], fm.inputs[0]); CL.new(last, fm.inputs[1]); last = fm.outputs[0]
gl = CN.new("CompositorNodeGlare")
for t in ("BLOOM", "FOG_GLOW"):
    try: gl.glare_type = t; break
    except Exception: pass
setattrs(gl, quality="HIGH", threshold=0.8, mix=-0.6 + 0.3 * min(1.0, info["post"].get("bloom", 0.5)), size=8)
CL.new(last, gl.inputs["Image"]); last = gl.outputs["Image"]
# the film's grade on top: saturation, vignette, cinema bars
hs = CN.new("CompositorNodeHueSat"); hs.inputs["Saturation"].default_value = 1.0 + (info["post"]["sat"] - 1.0) * 2 + 0.08
CL.new(last, hs.inputs["Image"]); last = hs.outputs["Image"]
vg = CN.new("CompositorNodeEllipseMask"); setattrs(vg, width=0.95, height=0.78)
vb = CN.new("CompositorNodeBlur"); setattrs(vb, filter_type="FAST_GAUSS", size_x=260, size_y=260, use_relative=False)
CL.new(vg.outputs["Mask"], vb.inputs["Image"])
vm = CN.new("CompositorNodeMixRGB"); vm.blend_type = "MULTIPLY"; vm.inputs[0].default_value = min(1.0, info["post"]["vig"] * 2.2)
vr = CN.new("CompositorNodeMapRange"); vr.inputs["To Min"].default_value = 0.35
CL.new(vb.outputs["Image"], vr.inputs["Value"]); CL.new(last, vm.inputs[1]); CL.new(vr.outputs["Value"], vm.inputs[2]); last = vm.outputs[0]
bars = info["post"].get("bars", 0)
if bars > 0:
    bx = CN.new("CompositorNodeBoxMask"); setattrs(bx, x=0.5, y=0.5, width=1.0, height=1.0 - 2 * bars)
    bm = CN.new("CompositorNodeMixRGB"); bm.inputs[2].default_value = (0, 0, 0, 1)
    inv = CN.new("CompositorNodeInvert"); CL.new(bx.outputs["Mask"], inv.inputs["Color"])
    CL.new(inv.outputs["Color"], bm.inputs[0]); CL.new(last, bm.inputs[1]); last = bm.outputs[0]
CL.new(last, comp.inputs["Image"])

sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"RENDER_SECONDS={time.time() - t0:.1f} ENGINE={sc.render.engine}")
