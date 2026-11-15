"""PS2-era look test (DMC3 / San Andreas feel): close-up + 3/4 medium + full body, 480p upscaled.
blender -b wren_master.blend --python render_ps2.py
"""
import bpy, sys, os, math, time
from mathutils import Vector
ROOT = r"D:/All Projects/Ruin-Runners"
sys.path.append(ROOT + "/tools/look")
import rr_look
OUT = ROOT + "/characters/wren/renders/ps2"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
rr_look.ps2_render(sc, (480, 854), 8)
for ob in list(bpy.data.objects):
    if ob.type == "MESH" and ob.name.startswith("Wren"):
        dec = 0.35 if ob.name == "Wren_Body" else (1.0 if "Hair" in ob.name else 0.3)
        rr_look.ps2ify_object(ob, decimate=dec)
    if "Patch" in ob.name:
        ob.hide_render = True          # vertex-parented patches break under decimation; TODO bake into jacket texture
    if "Hair" in ob.name:
        ob.visible_shadow = False      # PS2-era characters rarely self-shadowed; no hair stripes across the face
rig = bpy.data.objects["Wren_Rig"]; hb = rig.pose.bones["mixamorig:Head"]
E = (rig.matrix_world @ hb.matrix) @ (rig.matrix_world @ hb.bone.matrix_local).inverted() @ Vector(rig["eye_mid"])
rr_look.ps2_lightrig(face_z=E.z)
rr_look.backdrop(color_top=(0.05, 0.03, 0.03), color_floor=(0.03, 0.025, 0.025))
rr_look.grade(sc, "ps2")

def cam(name, yaw, target, dist, lens, dz=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    a = math.radians(yaw); t = Vector(target)
    c.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, dz))
    c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    return c

H = E.z + 0.12
shots = {
    "closeup": cam("CamClose", 0, E + Vector((0, 0, -0.04)), 0.62, 50),
    "medium34": cam("CamMed", -30, E + Vector((0, 0, -0.2)), 1.3, 50, 0.02),
    "body": cam("CamBody", -20, Vector((0, 0, H * 0.52)), 4.4, 50, 0.1),
}
for k, c in shots.items():
    sc.camera = c
    raw = f"{OUT}/_raw_{k}.png"; sc.render.filepath = raw
    t = time.time(); bpy.ops.render.render(write_still=True)
    print("RENDER_S", k, round(time.time() - t, 1))
    rr_look.ps2_finish(raw, f"{OUT}/wren_{k}.png")
    print("RENDERED", k)
