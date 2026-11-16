"""Build a character master .blend (PS2 style) from a SPEC below. Reuses Wren's pipeline.
D:\\Blender\\blender.exe -b --python "D:/All Projects/Ruin-Runners/characters/build_char.py" -- cass
Also: -- wrenpatch   (adds the talk shape key to wren_master.blend)
"""
import bpy, sys, os, math
from mathutils import Vector

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path += [ROOT + "/characters/wren", ROOT + "/tools/look", ROOT + "/props", ROOT + "/tools/hair", ROOT + "/tools/anim"]
import build_wren as bw
import rr_hair, rr_face
from bl_ext.blender_org.mpfb.services.humanservice import HumanService

FACE_M = {  # shared handsome/sharp game-face base
    "eyes/l-eye-bag-decr": 0.6, "eyes/r-eye-bag-decr": 0.6,
    "nose/nose-hump-decr": 0.3, "neck/neck-scale-vert-incr": 0.1,
}

SPECS = {
    "cass": {
        "title": "Cass",
        # charming, fast, captain: broader, confident, lighter brown hair, warm light skin
        "macro": {"gender": 1.0, "age": 0.45, "muscle": 0.66, "weight": 0.48, "proportions": 0.65,
                  "height": 0.68, "cupsize": 0.5, "firmness": 0.5,
                  "race": {"caucasian": 0.85, "asian": 0.05, "african": 0.1}},
        "targets": dict(FACE_M, **{
            "chin/chin-prominent-incr": 0.45, "chin/chin-width-incr": 0.25, "head/head-square": 0.45,
            "cheek/l-cheek-bones-incr": 0.3, "cheek/r-cheek-bones-incr": 0.3,
            "eyebrows/eyebrows-trans-down": 0.3, "mouth/mouth-scale-horiz-incr": 0.15,
            "nose/nose-scale-horiz-decr": 0.15, "nose/nose-greek-incr": 0.2}),
        "skin": "young_caucasian_male", "skin_tint": (0.86, 0.68, 0.56), "lip_rgb": (0.5, 0.3, 0.26),
        "eyes": "high-poly", "eyebrows": "eyebrow009", "brow_tint": (0.12, 0.08, 0.05), "eyelashes": "eyelashes01",
        "stock_hair": None,
        "clump_hair": {"seed": 21, "ring": 5, "points": 8, "subsurf": False, "clumps": 240,
                       "width_root": (0.02, 0.03), "roughness": 0.6,
                       "len_top": 0.09, "len_front": 0.1, "len_side": 0.02, "len_back": 0.03,
                       "lift_front": 2.4, "gravity": 0.3, "part_x": 0.035,
                       "fringe_locks": 5, "fringe_len": (0.04, 0.06),
                       "color": (0.07, 0.04, 0.02), "sheen": (0.16, 0.1, 0.06)},
        "clothes": ["male_casualsuit03", "shoes01"], "clothes_tint": {"casualsuit03": (0.85, 0.75, 0.7)},
        "arm_dir": {"Arm": (0.2, 0.0, -1.0), "ForeArm": (0.1, -0.15, -1.0)},
        "hunch_deg": {}, "chest_out": -3,
    },
    "mara": {
        "title": "Mara",
        # director 2026-11-16: the prettiest girl in the world, light brown hair, ice-white, cute + hot,
        # NOT showing skin: leather jacket. Soft oval face, big bright eyes, small nose, full lips.
        "macro": {"gender": 0.0, "age": 0.42, "muscle": 0.5, "weight": 0.42, "proportions": 0.8,
                  "height": 0.52, "cupsize": 0.5, "firmness": 0.6,
                  "race": {"caucasian": 0.92, "asian": 0.08, "african": 0.0}},
        "targets": {
            "head/head-oval": 0.4, "head/head-scale-vert-decr": 0.05,
            "eyes/l-eye-scale-incr": 0.35, "eyes/r-eye-scale-incr": 0.35,
            "eyes/l-eye-bag-decr": 0.9, "eyes/r-eye-bag-decr": 0.9,
            "eyes/l-eye-corner1-up": 0.25, "eyes/r-eye-corner1-up": 0.25,
            "eyes/l-eye-height2-incr": 0.15, "eyes/r-eye-height2-incr": 0.15,
            "nose/nose-scale-horiz-decr": 0.35, "nose/nose-scale-vert-decr": 0.2,
            "nose/nose-point-width-decr": 0.45, "nose/nose-hump-decr": 0.6, "nose/nose-scale-depth-decr": 0.15,
            "mouth/mouth-upperlip-volume-incr": 0.35, "mouth/mouth-lowerlip-volume-incr": 0.25,
            "mouth/mouth-scale-horiz-decr": 0.12,
            "chin/chin-width-decr": 0.35, "chin/chin-height-decr": 0.15,
            "cheek/l-cheek-bones-incr": 0.35, "cheek/r-cheek-bones-incr": 0.35,
            "cheek/l-cheek-volume-decr": 0.25, "cheek/r-cheek-volume-decr": 0.25,
            "neck/neck-scale-horiz-decr": 0.25, "neck/neck-scale-vert-incr": 0.1,
            "eyebrows/eyebrows-angle-up": 0.15},
        "skin": "young_caucasian_female", "skin_tint": (1.0, 0.9, 0.86), "lip_rgb": (0.62, 0.3, 0.3),
        "eyes": "high-poly", "iris": "brownlight_eye.png",
        "eyebrows": "eyebrow001", "brow_tint": (0.45, 0.32, 0.22), "eyelashes": "eyelashes01",
        "stock_hair": "long01", "hair_recolor": ((0.62, 0.43, 0.27), 3.4),
        "clump_hair": None,
        # leather jacket over shirt + jeans (only CC0 jacket); jacket -> light brown leather, jeans stay denim
        "clothes": ["male_casualsuit05", "shoes03"],
        "jacket_recolor": {"casualsuit05": ((0.05, 0.045, 0.045), 2.2)}, "tall_boots": True,
        "clothes_tint": {"shoes03": (0.35, 0.33, 0.33)},
        "arm_dir": {"Arm": (0.14, 0.02, -1.0), "ForeArm": (0.05, -0.2, -1.0)},
        "hunch_deg": {}, "chest_out": -2,
    },
}


def recolor(mat, rgb, gain, keep_blue=False):
    """Recolor a texture by its luminance (can go lighter than multiply). keep_blue: denim stays."""
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "BSDF_PRINCIPLED" or not n.inputs["Base Color"].is_linked:
            continue
        src = n.inputs["Base Color"].links[0].from_socket
        bw_ = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw_.inputs[0])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0; mul.inputs[7].default_value = (rgb[0] * gain, rgb[1] * gain, rgb[2] * gain, 1)
        nt.links.new(bw_.outputs[0], mul.inputs[6])
        out = mul.outputs[2]
        if keep_blue:
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(src, sep.inputs[0])
            d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"
            nt.links.new(sep.outputs[2], d.inputs[0]); nt.links.new(sep.outputs[0], d.inputs[1])
            m = nt.nodes.new("ShaderNodeMapRange"); m.inputs["From Min"].default_value = 0.02; m.inputs["From Max"].default_value = 0.1
            nt.links.new(d.outputs[0], m.inputs["Value"])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
            nt.links.new(m.outputs[0], mx.inputs[0]); nt.links.new(out, mx.inputs[6]); nt.links.new(src, mx.inputs[7])
            out = mx.outputs[2]
        nt.links.new(out, n.inputs["Base Color"])
        n.inputs["Roughness"].default_value = 0.45


def tall_boots(rig, T):
    """Knee-high black leather boot shafts over the jeans, rigid on each shin bone."""
    import bmesh
    m = bpy.data.materials.new(f"RR_{T}_BootLeather"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.012, 0.011, 0.011, 1)
    b.inputs["Roughness"].default_value = 0.32; b.inputs["Specular IOR Level"].default_value = 0.6
    bpy.context.view_layer.update()
    W = rig.matrix_world
    for side in ("Left", "Right"):
        pb = rig.pose.bones[f"mixamorig:{side}Leg"]
        knee, ankle = W @ pb.head, W @ pb.tail
        axis = (knee - ankle).normalized()
        bot = ankle - axis * 0.02; top = knee - axis * 0.07
        bm = bmesh.new()
        ring = 14
        u = axis.orthogonal().normalized(); v = axis.cross(u)
        rows = []
        for t, r, fwd in ((0.0, 0.058, 0.012), (0.35, 0.064, 0.008), (0.75, 0.066, 0.0), (1.0, 0.07, -0.004)):
            c = bot.lerp(top, t)
            row = []
            for i in range(ring):
                a = 2 * math.pi * i / ring
                row.append(bm.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * r))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(ring):
                bm.faces.new((r0[i], r0[(i + 1) % ring], r1[(i + 1) % ring], r1[i]))
        me = bpy.data.meshes.new(f"{T}_Boot{side}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"{T}_Boot{side}", me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(m)
        sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.006
        for poly in me.polygons: poly.use_smooth = True
        mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = f"mixamorig:{side}Leg"; o.matrix_world = mw


def build(key):
    S = SPECS[key]; T = S["title"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    h = HumanService.create_human(macro_detail_dict=S["macro"])
    h.name = f"{T}_Body"
    for rel, w in S["targets"].items():
        bw.load_target(h, rel, w)
    rig = HumanService.add_builtin_rig(h, "mixamo"); rig.name = f"{T}_Rig"
    sk = bw.find("skins", S["skin"], ".mhmat")
    if sk:
        HumanService.set_character_skin(sk, h, skin_type="GAMEENGINE")
    for sub, k, typ in (("eyes", "eyes", "Eyes"), ("eyebrows", "eyebrows", "Eyebrows"),
                        ("eyelashes", "eyelashes", "Eyelashes"), ("hair", "stock_hair", "Hair")):
        if S.get(k):
            f = bw.find(sub, S[k], ".mhclo")
            if f:
                HumanService.add_mhclo_asset(f, h, asset_type=typ, subdiv_levels=0, material_type="MAKESKIN")
    for pat in S["clothes"]:
        f = bw.find("clothes", pat, ".mhclo")
        if f:
            HumanService.add_mhclo_asset(f, h, asset_type="Clothes", subdiv_levels=0, material_type="MAKESKIN")
    bpy.context.view_layer.update()
    # eyes / eye line
    mods = [(m, m.show_viewport) for m in h.modifiers]
    for m, _ in mods: m.show_viewport = False
    el = bw.center(bw.shape_points(h, "helper-l-eye")); er = bw.center(bw.shape_points(h, "helper-r-eye"))
    for m, v in mods: m.show_viewport = v
    rig["eye_mid"] = list((el + er) / 2); rig["eye_l"], rig["eye_r"] = list(el), list(er)
    if S.get("clump_hair"):
        rr_hair.build_hair_clumps(h, (el + er) / 2, name=f"{T}_Hair", parent_rig=rig, bone="mixamorig:Head", style=S["clump_hair"])
    # posture
    bw.SPEC = dict(bw.SPEC, arm_dir=S["arm_dir"], hunch_deg=S["hunch_deg"], shoulder_roll_deg=0)
    for bn, deg in (("mixamorig:Spine2", S["chest_out"]),):
        pb = rig.pose.bones[bn]; pb.rotation_mode = "XYZ"; pb.rotation_euler.x += math.radians(deg)
    bw.relax_arms(rig)
    # materials
    for o in bpy.data.objects:
        low = o.name.lower()
        if "eyebrow" in low:
            for sl in o.material_slots:
                if sl.material: bw.tint(sl.material, S["brow_tint"])
        if S.get("stock_hair") and S["stock_hair"] in low:
            for sl in o.material_slots:
                if not sl.material: continue
                if S.get("hair_recolor"): recolor(sl.material, *S["hair_recolor"])
                else: bw.tint(sl.material, S["hair_tint"])
            o.name = f"{T}_Hair"
        for pat, (rgb, g) in S.get("jacket_recolor", {}).items():
            if pat in low:
                for sl in o.material_slots:
                    if sl.material: recolor(sl.material, rgb, g, keep_blue=True)
        if S.get("iris") and "high-poly" in low:
            for sl in o.material_slots:
                for nd in (sl.material.node_tree.nodes if sl.material and sl.material.node_tree else []):
                    if nd.type == "TEX_IMAGE" and nd.image and "_eye" in nd.image.name:
                        nd.image = bpy.data.images.load(os.path.join(bw.DATA, "eyes", "materials", S["iris"]))
        for pat, rgb in S.get("clothes_tint", {}).items():
            if pat in low:
                for sl in o.material_slots:
                    if sl.material: bw.tint(sl.material, rgb)
        if o.name == f"{T}_Body":
            bw.bake_eye_mask(o, [rig["eye_l"], rig["eye_r"]])
            for sl in o.material_slots:
                if sl.material and sl.material.name.split(".")[-1] in ("body", "ears", "lips", "fingernails"):
                    bw.tint(sl.material, S["skin_tint"])
                    if sl.material.name.split(".")[-1] == "body":
                        bw.paint_eye_shading(sl.material, 0.4)
    # every mesh of this character gets the name prefix (scene scripts find them by prefix)
    for o in bpy.data.objects:
        if not o.name.startswith(T + "_"):
            o.name = f"{T}_{o.name}"
    if S.get("tall_boots"):
        tall_boots(rig, T)
    rr_face.add_talk_key(h, rig, prefix=T)
    rr_face.seam_material(h, T, S.get("lip_rgb", (0.5, 0.28, 0.24)))
    out = f"{ROOT}/characters/{key}/{key}_master.blend"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("SAVED", out, [o.name for o in bpy.data.objects])


def wren_patch():
    bpy.ops.wm.open_mainfile(filepath=ROOT + "/characters/wren/wren_master.blend")
    rr_face.add_talk_key(bpy.data.objects["Wren_Body"], bpy.data.objects["Wren_Rig"], prefix="Wren")
    rr_face.seam_material(bpy.data.objects["Wren_Body"], "Wren", (0.42, 0.22, 0.17))
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/characters/wren/wren_master.blend")
    print("SAVED wren patch")


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if argv and argv[0] == "wrenpatch":
    wren_patch()
else:
    build(argv[0] if argv else "cass")
