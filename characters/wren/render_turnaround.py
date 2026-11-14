"""Render Wren turnaround: full-body front, full-body 3/4, head front, head 3/4.
blender -b wren_master.blend --python render_turnaround.py -- [scale]   (scale 0.5 = test)
Then composites a sheet with grain in characters/wren/renders/.
"""
import bpy, sys, os, math
from mathutils import Vector

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path.append(ROOT + "/tools/look")
import rr_look

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SCALE = float(argv[0]) if argv else 1.0
SAMPLES = int(argv[1]) if len(argv) > 1 else 64
OUTDIR = ROOT + "/characters/wren/renders"
os.makedirs(OUTDIR, exist_ok=True)

sc = bpy.context.scene
rr_look.setup_render(sc, (int(1080 * SCALE), int(1920 * SCALE)), SAMPLES)
rr_look.character_lightrig()
rr_look.backdrop()
rr_look.grade(sc, "turnaround")

body = bpy.data.objects["Wren_Body"]
deps = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(deps)
zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
H = max(zs)
print("HEIGHT", H)
rig = bpy.data.objects["Wren_Rig"]
hb = rig.pose.bones["mixamorig:Head"]
rest = rig.matrix_world @ hb.bone.matrix_local
posed = rig.matrix_world @ hb.matrix
HEAD = posed @ rest.inverted() @ Vector(rig["eye_mid"])  # eye line, following the pose
print("HEAD", HEAD)


def cam(name, yaw_deg, target, dist, lens, res):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 5.6 if lens > 60 else 8.0
    c = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(c)
    a = math.radians(yaw_deg)
    t = Vector(target)
    c.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0.05))
    c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = (t - c.location).length
    return c, res


shots = {
    "body_front": cam("CamBodyFront", 0, (0, 0, H * 0.52), 5.2, 50, (1080, 1920)),
    "body_34": cam("CamBody34", 35, (0, 0, H * 0.52), 5.2, 50, (1080, 1920)),
    "head_front": cam("CamHeadFront", 0, tuple(HEAD + Vector((0, 0.03, 0.01))), 1.1, 85, (1080, 1080)),
    "head_34": cam("CamHead34", 35, tuple(HEAD + Vector((0, 0.03, 0.01))), 1.1, 85, (1080, 1080)),
}
only = argv[2].split(",") if len(argv) > 2 else list(shots)
for key in only:
    c, res = shots[key]
    sc.camera = c
    # keep the backdrop glow centred behind the character for every camera angle
    wall = bpy.data.objects["RR_Wall"]
    fwd = Vector((c.location.x, c.location.y, 0)).normalized()
    wall.location = -fwd * 3.2
    wall.rotation_euler = (math.radians(90), 0, math.atan2(fwd.x, -fwd.y))
    sc.render.resolution_x, sc.render.resolution_y = int(res[0] * SCALE), int(res[1] * SCALE)
    raw = f"{OUTDIR}/_raw_{key}.png"
    sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    rr_look.finish_still(raw, f"{OUTDIR}/wren_{key}.png")
    print("RENDERED", key)
