"""Renders one chunk of the plate (pipeline/plate.py render): the saved scene plus the actor of each frame.

  blender -b <job>/scene.blend -P pipeline/blender/plate_render.py -- <job_dir> <first> <last> [samples]
  blender -b <job>/scene.blend -P pipeline/blender/plate_render.py -- <job_dir> 0,60,110 - [samples]   (only these frames)

Frames are 0-based like the exported actor (who_0000.glb = Blender frame 1). PNGs go to <job_dir>/frames/.
"""
import os, sys, time
import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
JOB = argv[0]
FRAMES = [int(x) for x in argv[1].split(",") if x] if "," in argv[1] else list(range(int(argv[1]), int(argv[2]) + 1))
if len(argv) > 3: bpy.context.scene.cycles.samples = int(argv[3])
sc = bpy.context.scene
rig = bpy.data.objects["rig"]
os.makedirs(os.path.join(JOB, "frames"), exist_ok=True)
for f in FRAMES:
    glb = os.path.join(JOB, "plate", f"who_{f:04d}.glb")
    if not os.path.exists(glb): continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o, do_unlink=True)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.parent = rig; o.matrix_parent_inverse = Matrix.Identity(4)
    sc.frame_set(f + 1)
    sc.render.filepath = os.path.join(JOB, "frames", f"f_{f:04d}.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t0:.1f}s", flush=True)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
