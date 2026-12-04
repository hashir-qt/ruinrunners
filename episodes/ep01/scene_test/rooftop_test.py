"""Scene test: Drowned Coast rooftop at sunset. Wren reads his notebook, looks up at the drowned city.
PS2-era look. 3 shots, ~14 s @ 24 fps, 16:9.
blender -b characters/wren/wren_master.blend --python episodes/ep01/scene_test/rooftop_test.py -- [render 0/1]
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix, Euler

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path.append(ROOT + "/tools/look")
import rr_look

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = argv[0] if argv else "0"   # "0" build only, "still" test stills, "anim" full
OUT = ROOT + "/episodes/ep01/scene_test"
FR = OUT + "/frames"
os.makedirs(FR, exist_ok=True)
rnd = random.Random(3)
sc = bpy.context.scene
FPS = 24
sc.render.fps = FPS
SHOTS = [("wide", 1, 96), ("medium", 97, 216), ("close", 217, 336)]
sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]

# ---------------------------------------------------------------- render look
rr_look.ps2_render(sc, (854, 480), 4)
for ob in list(bpy.data.objects):
    if ob.type == "MESH" and ob.name.startswith("Wren the Builder"):
        dec = 0.35 if ob.name == "Wren_Body" else (1.0 if "Hair" in ob.name else 0.3)
        rr_look.ps2ify_object(ob, decimate=dec)
    if "Patch" in ob.name:
        ob.hide_render = True
    if "Hair" in ob.name:
        ob.visible_shadow = False
# darker, dirtier jeans so they sit in the palette
for ob in bpy.data.objects:
    if "casualsuit" in ob.name:
        for sl in ob.material_slots:
            for n in sl.material.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].is_linked:
                    nt = sl.material.node_tree
                    src = n.inputs["Base Color"].links[0].from_socket
                    hs = nt.nodes.new("ShaderNodeHueSaturation")
                    hs.inputs["Saturation"].default_value = 0.55
                    hs.inputs["Value"].default_value = 0.75
                    nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], n.inputs["Base Color"])

# ---------------------------------------------------------------- materials
FOG = (0.5, 0.38, 0.33)   # sunset haze


def fogged(m, strength_dist=(60.0, 900.0)):
    """Mix surface toward haze by camera distance (cheap aerial perspective, era-appropriate)."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    cd = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = strength_dist
    mr.inputs["To Max"].default_value = 0.8
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*FOG, 1); em.inputs["Strength"].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cd.outputs["View Distance"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def noise_mat(name, c1, c2, scale=4.0, rough=0.9, detail=6, windows=None, fog=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
    if windows:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sxw = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sxw.inputs[0])
        sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sx.inputs[0])
        sn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Normal"], sn.inputs[0])
        def mabs(sock):
            a = nt.nodes.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; nt.links.new(sock, a.inputs[0]); return a.outputs[0]
        def mmul(a_, b_):
            m_ = nt.nodes.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; nt.links.new(a_, m_.inputs[0]); nt.links.new(b_, m_.inputs[1]); return m_.outputs[0]
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
        nt.links.new(mmul(sx.outputs["X"], mabs(sn.outputs["Y"])), ad.inputs[0])
        nt.links.new(mmul(sx.outputs["Y"], mabs(sn.outputs["X"])), ad.inputs[1])
        uv2 = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(ad.outputs[0], uv2.inputs["X"]); nt.links.new(sx.outputs["Z"], uv2.inputs["Y"])
        vec = uv2.outputs[0]
        st_ = nt.nodes.new("ShaderNodeMapping"); st_.inputs["Scale"].default_value = (1.0, 1.0, 0.12)
        nt.links.new(geo.outputs["Position"], st_.inputs["Vector"]); nt.links.new(st_.outputs["Vector"], nz.inputs["Vector"])
        nz.inputs["Scale"].default_value = 0.35
    else:
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if windows:
        # dark window grid on building faces (brick texture as window rows)
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Color1"].default_value = (0.03, 0.035, 0.04, 1)
        br.inputs["Color2"].default_value = (0.05, 0.05, 0.05, 1)
        br.inputs["Mortar"].default_value = (1, 1, 1, 1)
        br.inputs["Scale"].default_value = windows
        br.inputs["Mortar Size"].default_value = 0.09
        br.inputs["Brick Width"].default_value = 0.5
        br.inputs["Row Height"].default_value = 0.25
        br.offset = 0.0
        nt.links.new(vec, br.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
        nt.links.new(col, mul.inputs[6]); nt.links.new(br.outputs["Color"], mul.inputs[7])
        col = mul.outputs[2]
        # dark green waterline stain on the lower ~8 m above the sea (sea at z=-30)
        wl = nt.nodes.new("ShaderNodeMapRange")
        wl.inputs["From Min"].default_value = -29.0; wl.inputs["From Max"].default_value = -21.0
        wl.inputs["To Min"].default_value = 1.0; wl.inputs["To Max"].default_value = 0.0
        nt.links.new(sxw.outputs["Z"], wl.inputs["Value"])
        stain = nt.nodes.new("ShaderNodeMix"); stain.data_type = "RGBA"; stain.blend_type = "MULTIPLY"
        stain.inputs[7].default_value = (0.25, 0.32, 0.22, 1)
        nt.links.new(wl.outputs[0], stain.inputs[0]); nt.links.new(col, stain.inputs[6])
        col = stain.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    return fogged(m) if fog else m


concrete = noise_mat("RR_Concrete", (0.16, 0.15, 0.14), (0.32, 0.30, 0.27), scale=3.0, fog=False)
rust = noise_mat("RR_Rust", (0.10, 0.06, 0.045), (0.26, 0.13, 0.07), scale=2.5, detail=3, fog=False)
metal = noise_mat("RR_Metal", (0.10, 0.11, 0.11), (0.22, 0.2, 0.18), scale=6.0, rough=0.6, fog=False)
# brick scale on world meters: ~0.3 => a window column every ~1.7 m, a floor every ~3.3 m
tower_mats = [noise_mat(f"RR_Tower{i}", c1, c2, scale=0.06, windows=w) for i, (c1, c2, w) in enumerate((
    ((0.09, 0.09, 0.085), (0.30, 0.28, 0.25), 0.16),
    ((0.13, 0.07, 0.04), (0.33, 0.20, 0.12), 0.14),
    ((0.06, 0.10, 0.10), (0.24, 0.28, 0.26), 0.18)))]


def box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    o.data.materials.append(mat)
    return o


def cyl(name, loc, r, h, mat, rot=(0, 0, 0), v=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    return o

# ---------------------------------------------------------------- remove studio leftovers
for o in list(bpy.data.objects):
    if o.name.startswith("RR_"):
        bpy.data.objects.remove(o)

# ---------------------------------------------------------------- rooftop (top surface at z=0)
# Wren faces +X (out to sea / the sunset). Rooftop extends behind him (-X).
box("Roof_Slab", (-4, 0, -0.5), (14, 12, 1), concrete)
box("Roof_Parapet_Front", (2.6, 0, 0.45), (0.3, 12, 0.9), concrete)
box("Roof_Parapet_L", (-4, 5.85, 0.45), (14, 0.3, 0.9), concrete)
box("Roof_Parapet_R", (-4, -5.85, 0.45), (14, 0.3, 0.9), concrete)
# broken chunk of parapet
box("Roof_Broken", (2.6, 2.2, 0.2), (0.32, 1.4, 0.4), concrete, rot=(0.15, 0, 0.1))
cyl("Roof_Tank", (-6.5, 3.2, 1.6), 1.3, 3.2, rust, v=14)
for i in range(4):
    cyl(f"Roof_TankLeg{i}", (-6.5 + (i % 2 - 0.5) * 1.6, 3.2 + (i // 2 - 0.5) * 1.6, -0.1), 0.08, 0.4, metal, v=6)
box("Roof_Vent", (-2.8, -3.6, 0.5), (1.4, 1.0, 1.0), metal)
box("Roof_Hut", (-8.5, -2.5, 1.3), (3, 3.5, 2.6), concrete)
box("Roof_HutDoor", (-6.98, -2.5, 1.0), (0.05, 1.0, 2.0), rust)
for i in range(3):
    cyl(f"Roof_Pipe{i}", (-3 - i * 0.35, 4.6, 0.25), 0.12, 9, rust, rot=(0, math.radians(90), 0), v=8)
cyl("Roof_Antenna", (-5, -4.5, 3.5), 0.05, 7, metal, v=6)
box("Roof_AntennaBar", (-5, -4.5, 6.2), (0.05, 1.6, 0.05), metal)
box("Roof_Crate", (1.2, -2.6, 0.3), (0.7, 0.7, 0.6), rust, rot=(0, 0, 0.3))
# puddle
pud = bpy.data.materials.new("RR_Puddle"); pud.use_nodes = True
pb = pud.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.02, 0.03, 0.035, 1); pb.inputs["Roughness"].default_value = 0.05
bpy.ops.mesh.primitive_circle_add(vertices=10, radius=1.1, fill_type="NGON", location=(-1.5, 1.4, 0.005))
p = bpy.context.active_object; p.name = "Roof_Puddle"; p.scale = (1.4, 0.8, 1); p.data.materials.append(pud)

# building body below the roof down into the sea
box("Roof_Building", (-4, 0, -22), (14, 12, 44), tower_mats[0])

# ---------------------------------------------------------------- sea
sea = bpy.data.materials.new("RR_Sea"); sea.use_nodes = True
nt = sea.node_tree; sb = nt.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.02, 0.07, 0.075, 1)
sb.inputs["Roughness"].default_value = 0.12
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.25
nt.links.new(nz.outputs["Fac"], bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], sb.inputs["Normal"])
fogged(sea, (40.0, 900.0))
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, -30))
seao = bpy.context.active_object; seao.name = "Sea"; seao.data.materials.append(sea)

# ---------------------------------------------------------------- drowned towers, all around
for i in range(150):
    ang = rnd.uniform(0, 2 * math.pi)
    # extra towers toward the sunset side (+X) where he looks
    if rnd.random() < 0.35:
        ang = rnd.uniform(-1.0, 1.0)
    dist = rnd.uniform(70 if abs(ang) < 1.1 else 40, 520)
    x, y = math.cos(ang) * dist, math.sin(ang) * dist
    w, d = rnd.uniform(8, 26), rnd.uniform(8, 26)
    h = rnd.uniform(15, 110)
    tilt = (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), rnd.uniform(0, 3))
    if rnd.random() < 0.25:
        tilt = (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), tilt[2])
    t = box(f"Tower{i}", (x, y, -30 + h / 2), (w, d, h), tower_mats[i % 3], rot=tilt)
    bpy.ops.object.transform_apply(scale=True)   # object coords in meters -> windows sized in meters
    if rnd.random() < 0.5:   # setback upper block
        h2 = rnd.uniform(6, 30)
        top = box(f"Tower{i}_Top", (0, 0, h / 2 + h2 / 2), (w * 0.65, d * 0.6, h2), tower_mats[(i + 1) % 3])
        bpy.ops.object.transform_apply(scale=True)
        top.parent = t

# ---------------------------------------------------------------- sky + sun
w = sc.world
w.use_nodes = True
wt = w.node_tree; wt.nodes.clear()
wo = wt.nodes.new("ShaderNodeOutputWorld"); bg = wt.nodes.new("ShaderNodeBackground")
tc = wt.nodes.new("ShaderNodeTexCoord"); sep = wt.nodes.new("ShaderNodeSeparateXYZ")
ramp = wt.nodes.new("ShaderNodeValToRGB")
el = ramp.color_ramp.elements
el[0].position = 0.0; el[0].color = (0.75, 0.42, 0.24, 1)     # horizon orange
el[1].position = 0.45; el[1].color = (0.06, 0.14, 0.2, 1)     # upper teal
e2 = el.new(0.12); e2.color = (0.55, 0.36, 0.3, 1)
# sun glow toward +X
dot = wt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
dot.inputs[1].default_value = Vector((1, 0, 0.12)).normalized()
pw = wt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 24
add = wt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
add.inputs[7].default_value = (2.2, 1.1, 0.45, 1)
wt.links.new(tc.outputs["Generated"], sep.inputs[0])
wt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
wt.links.new(tc.outputs["Generated"], dot.inputs[0])
wt.links.new(dot.outputs["Value"], pw.inputs[0])
wt.links.new(pw.outputs[0], add.inputs[0])
wt.links.new(ramp.outputs["Color"], add.inputs[6])
wt.links.new(add.outputs[2], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
wt.links.new(bg.outputs[0], wo.inputs[0])

sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.5; sun.color = (1.0, 0.7, 0.45); sun.angle = math.radians(2)
so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so)
so.rotation_euler = Euler((math.radians(82), 0, math.radians(90)))   # low sun from +X
sky = bpy.data.lights.new("SkyFill", "SUN"); sky.energy = 1.3; sky.color = (0.5, 0.7, 0.85); sky.angle = math.radians(30)
sky.use_shadow = False
ko = bpy.data.objects.new("SkyFill", sky); sc.collection.objects.link(ko)
ko.rotation_euler = Euler((math.radians(35), 0, math.radians(-120)))
rim = bpy.data.lights.new("Rim", "SUN"); rim.energy = 1.6; rim.color = (0.55, 0.75, 1.0); rim.use_shadow = False
ro = bpy.data.objects.new("Rim", rim); sc.collection.objects.link(ro)
ro.rotation_euler = Euler((math.radians(60), 0, math.radians(-60)))

rr_look.grade(sc, "ps2")

# ---------------------------------------------------------------- Wren placement + acting
rig = bpy.data.objects["Wren_Rig"]
rig.location = (1.3, 0.4, 0)
rig.rotation_euler = (0, 0, math.radians(90))     # face +X (the sea)
bpy.context.view_layer.update()
P = rig.pose.bones


def key_rot(bn, frame, x=0.0, y=0.0, z=0.0, base=None):
    pb = P[bn]; pb.rotation_mode = "XYZ"
    b = base or (0, 0, 0)
    pb.rotation_euler = (b[0] + math.radians(x), b[1] + math.radians(y), b[2] + math.radians(z))
    pb.keyframe_insert("rotation_euler", frame=frame)


def aim_world(bn, d):
    bpy.context.view_layer.update()
    pb = P[bn]
    m = rig.matrix_world @ pb.matrix
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    new_w = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4()
    pb.matrix = rig.matrix_world.inverted() @ new_w
    bpy.context.view_layer.update()


def snapshot(names):
    return {n: tuple(P[n].rotation_quaternion) if P[n].rotation_mode == "QUATERNION" else tuple(P[n].rotation_euler) for n in names}


ARM = ["mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:RightHand"]
for n in ARM:
    P[n].rotation_mode = "XYZ"
rest_arm = {n: tuple(P[n].rotation_euler) for n in ARM}
# reading pose: right hand brings the notebook up in front of the chest (world dirs, he faces +X)
aim_world("mixamorig:RightArm", (0.25, 0.05, -1.0))
aim_world("mixamorig:RightForeArm", (0.75, 0.45, 0.35))
read_arm = {n: tuple(P[n].rotation_euler) for n in ARM}


def set_arm(pose, frame):
    for n in ARM:
        P[n].rotation_euler = pose[n]
        P[n].keyframe_insert("rotation_euler", frame=frame)


base = {n: tuple(P[n].rotation_euler) if P[n].rotation_mode != "QUATERNION" else (0, 0, 0)
        for n in ("mixamorig:Head", "mixamorig:Neck", "mixamorig:Spine2")}
for n in base:
    P[n].rotation_mode = "XYZ"
# arm: reading from the start; lowers the notebook in the close-up after he looks up
set_arm(read_arm, 1); set_arm(read_arm, 252); set_arm(rest_arm, 286); set_arm(rest_arm, 336)
# head: reads (down), small nod, then looks up slowly to the horizon (the beat)
H, N, S = "mixamorig:Head", "mixamorig:Neck", "mixamorig:Spine2"
for f, hx, hz, nx in ((1, 18, 0, 8), (60, 20, -4, 9), (120, 17, 3, 8), (190, 19, 0, 9),
                      (228, 18, 0, 8), (262, -2, 4, 0), (300, -4, 6, -2), (336, -4, 6, -2)):
    key_rot(H, f, x=hx, z=hz, base=base[H])
    key_rot(N, f, x=nx, base=base[N])
# breathing on the upper spine
for f in range(1, 337, 36):
    key_rot(S, f, x=0, base=base[S]); key_rot(S, f + 18, x=1.5, base=base[S])
for fc in (rig.animation_data.action.fcurves if rig.animation_data and rig.animation_data.action and hasattr(rig.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"

# ---------------------------------------------------------------- cameras (one per shot, switched by markers)
def camera(name, keys, lens, frames):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 3000
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    for f, loc, tgt in keys:
        c.location = loc
        c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_euler", frame=f)
    m = sc.timeline_markers.new(name, frame=frames[0]); m.camera = c
    return c


eye = rig.matrix_world @ Vector(rig["eye_mid"])
cx, cy, cz = rig.location.x, rig.location.y, eye.z
# 1 WIDE: low, behind his right shoulder, looking out over the drowned city into the sun; slow push
camera("Cam_Wide", [(1, (cx - 6.5, cy - 3.0, 1.9), (80, 8, 9)), (96, (cx - 5.2, cy - 2.3, 1.75), (80, 8, 8))], 24, (1, 96))
# 2 MEDIUM: side 3/4 from the sea-left, he reads; drowned towers behind him (+Y side)
camera("Cam_Medium", [(97, (cx + 1.5, cy - 2.4, cz - 0.25), (cx - 0.2, cy + 0.5, cz - 0.3)),
                      (216, (cx + 1.1, cy - 2.2, cz - 0.2), (cx - 0.2, cy + 0.5, cz - 0.28))], 40, (97, 216))
# 3 CLOSE: near-profile, slow push-in while he looks up at the horizon, city soft behind
camera("Cam_Close", [(217, (cx + 0.45, cy - 1.0, cz - 0.02), (cx - 0.05, cy + 0.3, cz - 0.02)),
                     (336, (cx + 0.35, cy - 0.72, cz - 0.0), (cx - 0.05, cy + 0.3, cz + 0.0))], 50, (217, 336))
sc.camera = bpy.data.objects["Cam_Wide"]

bpy.ops.wm.save_as_mainfile(filepath=OUT + "/rooftop_test.blend")
print("SAVED SCENE")

if DO_RENDER == "still":
    for name, a, b in SHOTS:
        f = (a + b) // 2
        sc.frame_set(f)
        sc.render.filepath = f"{OUT}/still_{name}.png"
        bpy.ops.render.render(write_still=True)
        print("STILL", name)
elif DO_RENDER == "anim":
    sc.render.filepath = FR + "/f_"
    bpy.ops.render.render(animation=True)
    print("ANIM DONE")
