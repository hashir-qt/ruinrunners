"""Look test vs reel: Wren close-up (like reel 0:13) and a 3/4 medium, warm night-restaurant light.
blender -b wren_master.blend --python render_looktest.py -- [scale] [samples]
"""
import bpy, sys, os, math
from mathutils import Vector
ROOT = r"D:/All Projects/Ruin-Runners"
sys.path.append(ROOT + "/tools/look")
import rr_look
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCALE = float(argv[0]) if argv else 0.5
SAMPLES = int(argv[1]) if len(argv) > 1 else 32
OUT = ROOT + "/characters/wren/renders/looktest"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
rr_look.setup_render(sc, (1080, 1920), SAMPLES)
rig = bpy.data.objects["Wren_Rig"]; hb = rig.pose.bones["mixamorig:Head"]
E = (rig.matrix_world @ hb.matrix) @ (rig.matrix_world @ hb.bone.matrix_local).inverted() @ Vector(rig["eye_mid"])
rr_look.jrpg_lightrig(face_z=E.z)
rr_look.restaurant_backdrop(face_z=E.z)
rr_look.grade(sc, "jrpg_warm")

def cam(name, yaw, target, dist, lens, fstop, dz=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    a = math.radians(yaw); t = Vector(target)
    c.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, dz))
    c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = (t - c.location).length
    return c

shots = {
    "closeup": cam("CamClose", 0, E + Vector((0, 0, -0.04)), 0.62, 50, 2.8),
    "medium34": cam("CamMed", -28, E + Vector((0, 0, -0.18)), 1.25, 50, 2.8, 0.02),
}
for k, c in shots.items():
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * SCALE), int(1920 * SCALE)
    raw = f"{OUT}/_raw_{k}.png"; sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    rr_look.finish_still(raw, f"{OUT}/wren_{k}.png", grain=0.006, vignette=0.25)
    print("RENDERED", k)
