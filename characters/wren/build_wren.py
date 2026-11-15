"""Build Wren Asher master .blend from the bible. Run:
D:\\Blender\\blender.exe -b --python "D:/All Projects/Ruin-Runners/characters/wren/build_wren.py"
Every look decision is a number in SPEC below. Change, rerun, rerender.
"""
import bpy, sys, os, glob, math
from mathutils import Vector, Matrix, Euler

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path += [ROOT + "/tools/look", ROOT + "/props", ROOT + "/tools/hair"]
import rr_hair
import rr_props
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService
from bl_ext.blender_org.mpfb.services.locationservice import LocationService

DATA = LocationService.get_user_data()
OUT = ROOT + "/characters/wren/wren_master.blend"

SPEC = {
    # early 20s (age 0.5 = 25y, 0.1875 = 11y), lean, tall-ish, mixed light olive
    "macro": {"gender": 1.0, "age": 0.43, "muscle": 0.52, "weight": 0.40, "proportions": 0.62,
              "height": 0.60, "cupsize": 0.5, "firmness": 0.5,
              "race": {"caucasian": 0.7, "asian": 0.1, "african": 0.2}},
    # face: director note 2026-11-15 (handsome, clean-shaven) + LOOK REF reel (JRPG CGI):
    # long sharp face, narrow eyes, strong low brows, high nose bridge, defined jaw, long neck
    "targets": {
        "head/head-scale-vert-incr": 0.08,
        "head/head-square": 0.2,
        "head/head-invertedtriangular": 0.1,
        "chin/chin-prominent-incr": 0.35,
        "chin/chin-height-incr": 0.25,
        "chin/chin-width-decr": 0.1,
        "cheek/l-cheek-bones-incr": 0.35, "cheek/r-cheek-bones-incr": 0.35,
        "cheek/l-cheek-volume-decr": 0.6, "cheek/r-cheek-volume-decr": 0.6,
        "nose/nose-scale-vert-incr": 0.12,
        "nose/nose-scale-depth-incr": 0.25,
        "nose/nose-point-width-decr": 0.4,
        "nose/nose-scale-horiz-decr": 0.25,
        "nose/nose-hump-decr": 0.3,
        "nose/nose-greek-incr": 0.3,
        "eyes/l-eye-bag-decr": 0.7, "eyes/r-eye-bag-decr": 0.7,
        "eyes/l-eye-height1-decr": 0.3, "eyes/r-eye-height1-decr": 0.3,
        "eyes/l-eye-height2-decr": 0.3, "eyes/r-eye-height2-decr": 0.3,
        "eyes/l-eye-corner1-up": 0.2, "eyes/r-eye-corner1-up": 0.2,
        "eyes/l-eye-scale-incr": 0.15, "eyes/r-eye-scale-incr": 0.15,
        "eyes/l-eye-trans-out": 0.15, "eyes/r-eye-trans-out": 0.15,
        "eyebrows/eyebrows-trans-down": 0.45,
        "eyebrows/eyebrows-angle-down": 0.25,
        "eyebrows/eyebrows-trans-forward": 0.3,
        "mouth/mouth-upperlip-volume-decr": 0.5,
        "mouth/mouth-lowerlip-volume-decr": 0.2,
        "mouth/mouth-scale-horiz-decr": 0.45,
        "neck/neck-scale-vert-incr": 0.12,
        "neck/neck-scale-horiz-decr": 0.1,
    },
    # stylized skin (JRPG CGI): smooth, warm, slightly glossy. linear RGB
    "skin_color": (0.50, 0.30, 0.20),
    "lip_color": (0.32, 0.15, 0.10),
    # "ps2": DMC3 / San Andreas era (director 2026-11-15). "cgi": polished 2000s cutscene (reel).
    "style": "ps2",
    "skin": "young_caucasian_male",
    "ps2_skin_tint": (0.80, 0.62, 0.50),
    "ps2_hair": {"ring": 5, "points": 8, "subsurf": False, "clumps": 260, "width_root": (0.02, 0.032), "roughness": 0.7,
                 "fringe_locks": 9, "fringe_len": (0.045, 0.07)},
    "eyes": "high-poly",
    "eyebrows": "eyebrow009",
    "brow_tint": (0.05, 0.04, 0.035),
    "skin_tint": (0.84, 0.72, 0.62),
    "eyelashes": "eyelashes01",
    "hair": None,  # procedural strand hair, tools/hair/rr_hair.py
    "hair_tint": (0.16, 0.11, 0.08),
    # arm aim directions (world, character faces -Y): down, slightly out, slightly forward
    "arm_dir": {"Arm": (0.16, 0.02, -1.0), "ForeArm": (0.06, -0.22, -1.0)},
    "clothes": ["male_casualsuit05", "shoes03"],
    "hunch_deg": {"mixamorig:Spine1": 2, "mixamorig:Spine2": 3, "mixamorig:Neck": 6, "mixamorig:Head": -4},
    "shoulder_roll_deg": 3,
}


def find(sub, pattern, ext):
    hits = sorted(glob.glob(os.path.join(DATA, sub, "**", pattern + ext), recursive=True))
    print("FIND", sub, pattern, "->", hits[:3])
    return hits[0] if hits else None


def load_target(h, rel, w):
    path = os.path.join(LocationService.get_mpfb_data("targets"), rel + ".target.gz")
    if os.path.exists(path):
        TargetService.load_target(h, path, weight=w)
    else:
        print("MISSING TARGET", rel)


def build():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    h = HumanService.create_human(macro_detail_dict=SPEC["macro"])
    h.name = "Wren_Body"
    for rel, w in SPEC["targets"].items():
        load_target(h, rel, w)
    rig = HumanService.add_builtin_rig(h, "mixamo")
    rig.name = "Wren_Rig"

    sk = find("skins", SPEC["skin"], ".mhmat")
    if sk:
        HumanService.set_character_skin(sk, h, skin_type="GAMEENGINE" if SPEC["style"] == "ps2" else "ENHANCED_SSS")
    for sub, key, typ in (("eyes", "eyes", "Eyes"), ("eyebrows", "eyebrows", "Eyebrows"),
                          ("eyelashes", "eyelashes", "Eyelashes"), ("hair", "hair", "Hair")):
        if not SPEC[key]:
            continue
        f = find(sub, SPEC[key], ".mhclo")
        if f:
            HumanService.add_mhclo_asset(f, h, asset_type=typ, subdiv_levels=0, material_type="MAKESKIN")
    for pat in SPEC["clothes"]:
        f = find("clothes", pat, ".mhclo")
        if f:
            HumanService.add_mhclo_asset(f, h, asset_type="Clothes", subdiv_levels=0, material_type="MAKESKIN")
    return h, rig


def vg_points(ob, group):
    deps = bpy.context.evaluated_depsgraph_get()
    gi = ob.vertex_groups[group].index
    me = ob.data
    return [ob.matrix_world @ v.co for v in me.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]


def shape_points(ob, group):
    """Vertex positions with shape keys applied (targets live as shape keys)."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    gi = ob.vertex_groups[group].index
    pts = [ob.matrix_world @ me.vertices[v.index].co for v in ob.data.vertices
           if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    ev.to_mesh_clear()
    return pts


def center(pts):
    return sum(pts, Vector()) / len(pts)


def add_props(h, rig):
    # evaluate without the armature modifier/mask so helper verts are present
    mods = [(m, m.show_viewport) for m in h.modifiers]
    for m, _ in mods:
        m.show_viewport = False
    el = center(shape_points(h, "helper-l-eye"))
    er = center(shape_points(h, "helper-r-eye"))
    ears = shape_points(h, "ears")
    for m, v in mods:
        m.show_viewport = v
    ear_front_y = min(p.y for p in ears) + 0.012
    print("EYES", el, er, "EAR_Y", ear_front_y)
    # director note 2026-11-15: no glasses
    eye_mid = (el + er) / 2
    rig["eye_mid"] = list(eye_mid)
    rig["eye_l"], rig["eye_r"] = list(el), list(er)
    g = rr_hair.build_hair_clumps(h, eye_mid, name="Wren_Hair", parent_rig=rig, bone="mixamorig:Head",
                                  style=SPEC["ps2_hair"] if SPEC["style"] == "ps2" else None)
    nb = rr_props.wren_notebook()
    nb.name = "Wren_Notebook"
    return g, nb


def hunch(rig):
    for bn, deg in SPEC["hunch_deg"].items():
        pb = rig.pose.bones[bn]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler.x += math.radians(deg)
    for bn, sx in (("mixamorig:LeftShoulder", 1), ("mixamorig:RightShoulder", -1)):
        pb = rig.pose.bones[bn]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler.z += math.radians(SPEC["shoulder_roll_deg"]) * sx


def aim_bone(rig, name, d):
    from mathutils import Matrix
    bpy.context.view_layer.update()
    pb = rig.pose.bones[name]
    m = pb.matrix.copy()
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    new = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4()
    pb.matrix = new
    bpy.context.view_layer.update()


def relax_arms(rig):
    for side, sx in (("Left", 1), ("Right", -1)):
        for part in ("Arm", "ForeArm"):
            x, y, z = SPEC["arm_dir"][part]
            aim_bone(rig, f"mixamorig:{side}{part}", (x * sx, y, z))


def tint(mat, rgb):
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            inp = n.inputs["Base Color"]
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            mix.inputs[7].default_value = (*rgb, 1)
            if inp.is_linked:
                src = inp.links[0].from_socket
                nt.links.new(src, mix.inputs[6])
            else:
                mix.inputs[6].default_value = inp.default_value
            nt.links.new(mix.outputs[2], inp)


def stylized_skin(name, color, rough=0.42, sss=0.25, coat=0.12):
    """Smooth airbrushed CGI skin: flat warm base, soft SSS, gentle gloss. Faint large-scale
    color variation only (no pores), so it reads like 2000s pre-rendered cutscenes."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.08
    mix.inputs[6].default_value = (*color, 1)
    nt.links.new(nz.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    b.inputs["Subsurface Scale"].default_value = 0.01
    b.inputs["Specular IOR Level"].default_value = 0.45
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.35
    return m


def bake_eye_mask(h, eyes, radius=0.026, inner=0.55):
    """Per-vertex soft mask around each eye (rest shape incl. face targets), stored as a color
    attribute so it deforms with the mesh."""
    mods = [(m, m.show_viewport) for m in h.modifiers]
    for m, _ in mods:
        m.show_viewport = False
    deps = bpy.context.evaluated_depsgraph_get()
    ev = h.evaluated_get(deps); me = ev.to_mesh()
    W = h.matrix_world
    vals = []
    for v in me.vertices:
        p = W @ v.co
        d = min((p - Vector(e)).length for e in eyes)
        t = (radius - d) / (radius * (1 - inner))
        vals.append(max(0.0, min(1.0, t)))
    ev.to_mesh_clear()
    for m, v in mods:
        m.show_viewport = v
    attr = h.data.color_attributes.new("eye_shade", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", [c for x in vals for c in (x, x, x, 1.0)])


def paint_eye_shading(mat, strength=0.6):
    """Stylized 'makeup' like 2000s CGI faces: soft darkening around each eye socket."""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "eye_shade"
    f = nt.nodes.new("ShaderNodeMath"); f.operation = "MULTIPLY"; f.inputs[1].default_value = strength
    nt.links.new(at.outputs["Fac"], f.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    nt.links.new(f.outputs[0], mix.inputs[0])
    nt.links.new(src, mix.inputs[6])
    mix.inputs[7].default_value = (0.35, 0.2, 0.16, 1)
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])


def apply_stylized_skin(h, eyes=None):
    skin = stylized_skin("RR_Skin_Wren", SPEC["skin_color"])
    if eyes:
        bake_eye_mask(h, eyes)
        paint_eye_shading(skin)
    lips = stylized_skin("RR_Lips_Wren", SPEC["lip_color"], rough=0.35, coat=0.25)
    for sl in h.material_slots:
        if not sl.material:
            continue
        key = sl.material.name.split(".")[-1]
        if key == "lips":
            sl.material = lips
        elif key in ("body", "ears", "nipple", "genitals", "fingernails", "toenails"):
            sl.material = skin


def hold_notebook(rig, nb):
    bpy.context.view_layer.update()
    pb = rig.pose.bones["mixamorig:RightHand"]
    W = rig.matrix_world
    hand = W @ pb.head
    mid = W @ rig.pose.bones["mixamorig:RightHandMiddle1"].head
    f = (mid - hand).normalized()                      # along the fingers
    n = Vector((1, 0, 0)); n = (n - f * n.dot(f)).normalized()   # palm faces the body (+X for right hand)
    side = f.cross(n).normalized()
    c = (hand + mid) / 2 + f * 0.03 + n * 0.024        # notebook sits in the palm, against the fingers
    from mathutils import Matrix as M
    rot = M((side, n, f)).transposed()                 # local X=side, Y=thickness->palm normal, Z=height->fingers
    nb.matrix_world = M.Translation(c) @ rot.to_4x4()
    mw = nb.matrix_world.copy()
    nb.parent = rig; nb.parent_type = "BONE"; nb.parent_bone = "mixamorig:RightHand"
    nb.matrix_world = mw


def jacket_patches(h):
    """Fabric patches stuck onto the outfit by raycast, vertex-parented so they ride the deformation."""
    clothes = [o for o in bpy.data.objects if "casualsuit" in o.name.lower()]
    if not clothes:
        print("NO JACKET"); return
    j = clothes[0]
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    cols = [(0.22, 0.16, 0.10), (0.10, 0.12, 0.16), (0.30, 0.26, 0.18), (0.18, 0.08, 0.06)]
    # (origin, direction, size, color index): rays shot at the jacket
    spots = [((0.20, -1, 1.18), (0, 1, 0), (0.07, 0.05), 0),   # left chest below pocket flap
             ((-0.18, -1, 1.02), (0, 1, 0), (0.06, 0.06), 2),  # right lower front
             ((-1, 0.0, 1.30), (1, 0, 0), (0.08, 0.06), 1),    # right upper sleeve, side
             ((1, 0.02, 1.02), (-1, 0, 0), (0.07, 0.09), 3),   # left elbow area, side
             ((0.05, 1, 1.25), (0, -1, 0), (0.11, 0.08), 0)]   # back, between shoulders
    from bl_ext.blender_org.mpfb.services.objectservice import ObjectService
    for i, (o, d, (w, hgt), ci) in enumerate(spots):
        ok, loc, nrm, idx, ob, _ = bpy.context.scene.ray_cast(deps, Vector(o), Vector(d))
        if not ok or ob.name != j.name:
            print("PATCH MISS", i, ob.name if ok else None); continue
        m = bpy.data.materials.new(f"RR_Patch{i}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*cols[ci], 1)
        b.inputs["Roughness"].default_value = 0.95
        bpy.ops.mesh.primitive_plane_add(size=1)
        p = bpy.context.active_object; p.name = f"Wren_Patch{i}"
        p.scale = (w, hgt, 1)
        bpy.ops.object.transform_apply(scale=True)
        sol = p.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.003; sol.offset = 1
        bev = p.modifiers.new("bev", "BEVEL"); bev.width = 0.002; bev.segments = 2
        p.data.materials.append(m)
        p.location = loc + nrm * 0.004
        p.rotation_euler = nrm.to_track_quat("Z", "Y").to_euler()
        p.rotation_euler.rotate_axis("Z", math.radians((i * 23) % 17 - 8))
        # vertex parent to the 3 closest jacket verts
        ev = j.evaluated_get(deps); me = ev.data
        vs = sorted(range(len(me.vertices)), key=lambda k: ((j.matrix_world @ me.vertices[k].co) - loc).length)[:3]
        mw = p.matrix_world.copy()
        p.parent = j; p.parent_type = "VERTEX_3"; p.parent_vertices = vs
        bpy.context.view_layer.update()
        p.matrix_world = mw


if __name__ == "__main__":
    h, rig = build()
    bpy.context.view_layer.update()
    g, nb = add_props(h, rig)
    hunch(rig)
    relax_arms(rig)
    hold_notebook(rig, nb)
    for o in bpy.data.objects:
        low = o.name.lower()
        if "eyebrow" in low:
            for sl in o.material_slots:
                if sl.material: tint(sl.material, SPEC["brow_tint"])
        if o.name == "Wren_Body":
            if SPEC["style"] == "ps2":
                # painted game texture skin (MPFB game-engine material), warmed, plus eye definition
                bake_eye_mask(o, [rig["eye_l"], rig["eye_r"]])
                for sl in o.material_slots:
                    if sl.material and sl.material.name.split(".")[-1] in ("body", "ears", "lips", "fingernails"):
                        tint(sl.material, SPEC["ps2_skin_tint"])
                        if sl.material.name.split(".")[-1] == "body":
                            paint_eye_shading(sl.material, 0.45)
            else:
                apply_stylized_skin(o, [rig["eye_l"], rig["eye_r"]])
        if "high-poly" in low:  # lighter hazel-brown irises like the look ref
            for sl in o.material_slots:
                for nd in (sl.material.node_tree.nodes if sl.material and sl.material.node_tree else []):
                    if nd.type == "TEX_IMAGE" and nd.image and "brown_eye" in nd.image.name:
                        nd.image = bpy.data.images.load(os.path.join(DATA, "eyes", "materials", "brownlight_eye.png"))
    jacket_patches(h)
    print("OBJECTS", [o.name for o in bpy.data.objects])
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("SAVED", OUT)
