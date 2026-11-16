"""Quick PS2 test sheet of a character master: body 3/4, face talk 0, face talk 1.
blender -b characters/x/x_master.blend --python tools/anim/test_char.py -- Title outpath"""
import bpy, sys, math
from mathutils import Vector
sys.path.append(r"D:/All Projects/Ruin-Runners/tools/look"); import rr_look
T, OUT = sys.argv[sys.argv.index("--")+1:][:2]
sc = bpy.context.scene
rr_look.ps2_render(sc, (480, 640), 8); rr_look.ps2_lightrig(); rr_look.grade(sc, "ps2")
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.22, 0.2, 1)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(T):
        rr_look.ps2ify_object(o, decimate=0.35 if o.name == T+"_Body" else (1.0 if "Hair" in o.name else 0.3))
    if "Hair" in o.name: o.visible_shadow = False
rig = bpy.data.objects[T+"_Rig"]; body = bpy.data.objects[T+"_Body"]
hb = rig.pose.bones["mixamorig:Head"]
E = rig.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted() @ Vector(rig["eye_mid"])
def cam(loc, tgt, lens):
    cd = bpy.data.cameras.new("c"); cd.lens = lens; c = bpy.data.objects.new("c", cd); sc.collection.objects.link(c)
    c.location = loc; c.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return c
shots = [(cam((1.6,-3.6,1.1),(0,0,0.9),40), 0.0, "a"), (cam(E+Vector((0.25,-0.75,-0.02)),E+Vector((0,0,-0.04)),85), 0.0, "b"),
         (cam(E+Vector((0.25,-0.75,-0.02)),E+Vector((0,0,-0.04)),85), 1.0, "c")]
for c, tk, n in shots:
    body.data.shape_keys.key_blocks["talk"].value = tk
    sc.camera = c; sc.render.filepath = f"{OUT}_{n}.png"; bpy.ops.render.render(write_still=True)
