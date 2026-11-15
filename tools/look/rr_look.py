"""Ruinrunners shared look: EEVEE settings, character lighting rig, compositor grade.

Import from any build/render script:
    import sys; sys.path.append(r"D:/All Projects/Ruin-Runners/tools/look")
    import rr_look; rr_look.setup_render(scene); rr_look.character_lightrig(); rr_look.grade(scene, "turnaround")
Grain + final crush happen in post (see finish_still).
"""
import bpy, math
from mathutils import Vector

GRADES = {
    # lift/gamma/gain as RGB tints, plus saturation, bloom strength
    "turnaround":    dict(lift=(0.985, 1.0, 1.02), gamma=(1.0, 1.0, 0.99), gain=(1.04, 1.0, 0.95), sat=1.05, bloom=0.15, contrast=8),
    "drowned_coast": dict(lift=(0.96, 1.01, 1.04), gamma=(0.98, 1.0, 1.01), gain=(1.06, 0.99, 0.92), sat=0.95, bloom=0.5, contrast=10),
    "green_maw":     dict(lift=(0.98, 1.02, 0.97), gamma=(1.0, 1.02, 0.97), gain=(1.05, 1.03, 0.88), sat=1.1, bloom=0.55, contrast=8),
    "white_mile":    dict(lift=(0.96, 0.99, 1.06), gamma=(0.98, 1.0, 1.03), gain=(1.03, 1.0, 0.97), sat=0.85, bloom=0.45, contrast=10),
    "glass_flats":   dict(lift=(1.02, 1.0, 0.96), gamma=(1.02, 1.0, 0.95), gain=(1.08, 1.0, 0.86), sat=0.9, bloom=0.6, contrast=6),
    "failing":       dict(lift=(0.99, 1.0, 1.02), gamma=(1.0, 1.0, 1.0), gain=(1.0, 1.0, 1.0), sat=0.6, bloom=0.2, contrast=6),
    "light_moment":  dict(lift=(1.0, 0.99, 0.97), gamma=(1.02, 1.0, 0.97), gain=(1.1, 1.02, 0.9), sat=1.25, bloom=0.7, contrast=6),
}


def setup_render(scene, res=(1920, 1080), samples=64):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    e = scene.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count = 2
    e.shadow_step_count = 8
    e.use_raytracing = True
    e.use_fast_gi = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"


def _area(name, loc, target, energy, color, size, spot=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    ld.shape = "RECTANGLE"
    ld.size_y = size * 1.6
    if spot is not None:
        ld.spread = math.radians(spot)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def character_lightrig(center_z=1.0, warm_key=True):
    """Game-era hero lighting: warm key, cool weak fill, two strong rims, top kicker."""
    key_col = (1.0, 0.82, 0.62) if warm_key else (0.9, 0.95, 1.0)
    _area("RR_Key", (2.2, -2.6, 2.6), (0, 0, center_z + 0.4), 160, key_col, 1.2)
    _area("RR_Fill", (-3.0, -2.2, 1.4), (0, 0, center_z), 30, (0.55, 0.72, 1.0), 2.5)
    _area("RR_RimL", (-1.8, 2.4, 2.5), (0, 0, center_z + 0.6), 380, (0.6, 0.85, 1.0), 0.5, spot=60)
    _area("RR_RimR", (1.9, 2.2, 2.3), (0, 0, center_z + 0.5), 300, (1.0, 0.75, 0.5), 0.5, spot=60)
    _area("RR_Top", (0, 0.6, 4.0), (0, 0, center_z + 0.6), 50, (1.0, 0.95, 0.9), 1.0)


def backdrop(color_top=(0.035, 0.06, 0.07), color_floor=(0.008, 0.009, 0.01)):
    """Dark teal studio sweep with a soft floor so feet read and get contact shadow."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*color_top, 1)
    bg.inputs[1].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = "RR_Floor"
    m = bpy.data.materials.new("RR_FloorMat")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color_floor, 1)
    b.inputs["Roughness"].default_value = 0.9
    fl.data.materials.append(m)
    # back wall with a gradient glow behind the character
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 6, 0), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.name = "RR_Wall"
    wm = bpy.data.materials.new("RR_WallMat")
    wm.use_nodes = True
    nt = wm.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0, -0.42, 0)   # glow centred ~1.4 m up, behind head/torso
    mp.inputs["Scale"].default_value = (0.3, 0.3, 0.3)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.012, 0.016, 0.02, 1)
    ramp.color_ramp.elements[1].color = (0.20, 0.30, 0.32, 1)
    ramp.color_ramp.elements[1].position = 0.9
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    wall.data.materials.append(wm)
    wall.visible_shadow = False


def _set(node, name, value):
    for i in node.inputs:
        if i.name == name and i.type != "RGBA" or (i.name == name and isinstance(value, tuple)):
            try:
                i.default_value = value
                return
            except Exception:
                continue


def grade(scene, preset="turnaround"):
    g = GRADES[preset]
    ng = bpy.data.node_groups.new("RR_Grade_" + preset, "CompositorNodeTree")
    scene.compositing_node_group = ng
    N = ng.nodes
    L = ng.links
    rl = N.new("CompositorNodeRLayers")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    out = N.new("NodeGroupOutput")

    glare = N.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.2
    glare.inputs["Strength"].default_value = g["bloom"]
    glare.inputs["Size"].default_value = 0.6

    cb = N.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    for nm, key in (("Lift", "lift"), ("Gamma", "gamma"), ("Gain", "gain")):
        for i in cb.inputs:
            if i.name == nm and i.type == "RGBA":
                i.default_value = (*g[key], 1)

    hs = N.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = g["sat"]

    bc = N.new("CompositorNodeBrightContrast")
    bc.inputs["Contrast"].default_value = g["contrast"]

    ld = N.new("CompositorNodeLensdist")
    ld.inputs["Dispersion"].default_value = 0.012
    ld.inputs["Distortion"].default_value = -0.008

    L.new(rl.outputs["Image"], glare.inputs["Image"])
    L.new(glare.outputs["Image"], cb.inputs["Image"])
    L.new(cb.outputs["Image"], hs.inputs["Image"])
    L.new(hs.outputs["Image"], bc.inputs["Image"])
    L.new(bc.outputs["Image"], ld.inputs["Image"])
    L.new(ld.outputs["Image"], out.inputs[0])
    return ng


def finish_still(path_in, path_out, grain=0.016, vignette=0.35, seed=7):
    """Post: film grain + vignette. Runs inside Blender (numpy + bpy image I/O)."""
    import numpy as np
    img = bpy.data.images.load(path_in, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    im = px.reshape(h, w, 4)[..., :3].copy()  # bottom-up rows; vignette is symmetric, fine
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.414
    vig = 1.0 - vignette * np.clip(r, 0, 1) ** 2.2
    im = im * vig[..., None]
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h, w, 1)).astype(np.float32)
    lum = im.mean(axis=2, keepdims=True)
    im = im + n * grain * (0.35 + 0.65 * (1 - np.abs(lum - 0.5) * 2))
    out = np.concatenate([np.clip(im, 0, 1), np.ones((h, w, 1), np.float32)], axis=2)
    img.pixels.foreach_set(out.astype(np.float32).ravel())
    img.filepath_raw = path_out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# ---------------------------------------------------------------------------------------------
# LOOK REF (reel, 2026-11-15): 2000s JRPG cutscene CGI. Warm soft "baked" light, practical lamps,
# night city through windows, heavy shallow DOF, gentle rim. Clean image (very light grain).
# ---------------------------------------------------------------------------------------------
GRADES["jrpg_warm"] = dict(lift=(1.0, 0.99, 0.98), gamma=(1.01, 1.0, 0.98), gain=(1.03, 1.0, 0.95),
                           sat=1.0, bloom=0.3, contrast=6)


def _emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def jrpg_lightrig(face_z=1.65, facing=(0, -1, 0)):
    """Soft warm key from camera-left above, warm low fill, warm-white rim behind, bounce from table.
    Character faces -Y by default."""
    _area("RR_Key", (-1.0, -1.6, face_z + 0.7), (0, 0, face_z), 55, (1.0, 0.88, 0.74), 1.6)
    _area("RR_Fill", (1.4, -1.4, face_z - 0.1), (0, 0, face_z), 18, (1.0, 0.9, 0.8), 2.5)
    _area("RR_RimL", (-1.2, 1.4, face_z + 0.5), (0, 0, face_z), 70, (1.0, 0.86, 0.7), 0.6)
    _area("RR_RimR", (1.3, 1.2, face_z + 0.3), (0, 0, face_z), 45, (0.8, 0.86, 1.0), 0.6)
    _area("RR_Bounce", (0, -0.8, face_z - 0.7), (0, 0, face_z), 9, (1.0, 0.86, 0.72), 1.2)


def restaurant_backdrop(face_z=1.65, depth=3.2):
    """Out-of-focus background: dark wood wall, brass wall sconces, a window onto a night city grid,
    table lamps. Built to sit behind a character facing -Y, seen by cameras on the -Y side."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.012, 0.008, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.3
    wood = bpy.data.materials.new("RR_Wood")
    wood.use_nodes = True
    b = wood.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.09, 0.035, 0.018, 1)
    b.inputs["Roughness"].default_value = 0.35
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, depth, 1.6), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object; wall.name = "RR_BG_Wall"; wall.scale = (8, 4, 1)
    wall.data.materials.append(wood)
    # window with night city: brick texture as lit windows
    city = bpy.data.materials.new("RR_City")
    city.use_nodes = True
    nt = city.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (1.0, 0.75, 0.4, 1)
    br.inputs["Color2"].default_value = (0.6, 0.45, 0.3, 1)
    br.inputs["Mortar"].default_value = (0.004, 0.006, 0.012, 1)
    br.inputs["Scale"].default_value = 9.0
    br.inputs["Mortar Size"].default_value = 0.06
    br.inputs["Brick Width"].default_value = 0.4
    br.inputs["Row Height"].default_value = 0.35
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30
    gate = nt.nodes.new("ShaderNodeMath"); gate.operation = "GREATER_THAN"; gate.inputs[1].default_value = 0.52
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    nt.links.new(nz.outputs["Fac"], gate.inputs[0])
    nt.links.new(br.outputs["Color"], mul.inputs[6])
    nt.links.new(gate.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], e.inputs["Color"])
    e.inputs["Strength"].default_value = 0.6
    nt.links.new(e.outputs[0], o.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.9, depth - 0.02, 1.9), rotation=(math.radians(90), 0, 0))
    win = bpy.context.active_object; win.name = "RR_BG_Window"; win.scale = (1.8, 2.2, 1)
    win.data.materials.append(city)
    # sconces and lamps: emissive bulbs + point lights (become bokeh balls)
    bulb = _emit_mat("RR_Bulb", (1.0, 0.72, 0.4), 6)
    for i, (x, z) in enumerate(((-1.3, 2.3), (-0.95, 2.35), (2.3, 2.25), (-2.2, 1.2), (1.6, 1.15), (0.2, 1.1))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, depth - 0.25, z))
        s = bpy.context.active_object; s.name = f"RR_BG_Bulb{i}"; s.data.materials.append(bulb)
        s.visible_shadow = False
        ld = bpy.data.lights.new(f"RR_BG_Lamp{i}", "POINT"); ld.energy = 6; ld.color = (1, 0.7, 0.4)
        ld.shadow_soft_size = 0.1
        lo = bpy.data.objects.new(f"RR_BG_Lamp{i}", ld); bpy.context.scene.collection.objects.link(lo)
        lo.location = (x, depth - 0.4, z)


# ---------------------------------------------------------------------------------------------
# PS2 ERA LOOK (director 2026-11-15): Devil May Cry 3 / San Andreas era real-time look.
# Low-poly silhouettes, detail painted in small soft textures, matte surfaces, one punchy key +
# flat ambient, no DOF, rendered at ~480p and upscaled (also ~5-10x faster to render).
# ---------------------------------------------------------------------------------------------
GRADES["ps2"] = dict(lift=(1.0, 0.99, 1.0), gamma=(1.0, 1.0, 1.0), gain=(1.02, 1.0, 0.97),
                     sat=0.9, bloom=0.12, contrast=8)


def ps2_render(scene, res=(480, 854), samples=8):
    setup_render(scene, res, samples)
    e = scene.eevee
    e.use_raytracing = False
    e.use_fast_gi = False
    e.shadow_ray_count = 1
    e.shadow_step_count = 2
    scene.render.filter_size = 1.0
    try:
        scene.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass


def ps2_lightrig(face_z=1.65, key_color=(1.0, 0.86, 0.7), ambient=(0.3, 0.28, 0.3)):
    """One hard key (sun), a colored kicker from behind, flat world ambient. Like vertex-lit games."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*ambient, 1)
    bg.inputs[1].default_value = 1.0
    sd = bpy.data.lights.new("RR_Sun", "SUN"); sd.energy = 3.2; sd.color = key_color; sd.angle = math.radians(3)
    so = bpy.data.objects.new("RR_Sun", sd); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(55), 0, math.radians(-35))
    kd = bpy.data.lights.new("RR_Kick", "SUN"); kd.energy = 2.0; kd.color = (0.55, 0.65, 1.0); kd.angle = math.radians(5)
    ko = bpy.data.objects.new("RR_Kick", kd); bpy.context.scene.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(70), 0, math.radians(160))
    fd = bpy.data.lights.new("RR_Fill", "SUN"); fd.energy = 0.9; fd.color = (1.0, 0.9, 0.82); fd.angle = math.radians(20)
    fo = bpy.data.objects.new("RR_Fill", fd); bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(70), 0, math.radians(40))
    fd.use_shadow = False


def ps2_finish(path_in, path_out, out_res=(1080, 1920), colors=48):
    """Upscale the ~480p render with soft bilinear filtering + slight color depth reduction.
    Runs inside Blender (bpy image scale) with numpy."""
    import numpy as np
    img = bpy.data.images.load(path_in, check_existing=False)
    img.scale(*out_res)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    rgb = np.round(px[..., :3] * colors) / colors        # PS2-ish banding, subtle
    px[..., :3] = rgb
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw = path_out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def ps2ify_object(ob, decimate=0.28, tex_size=256):
    """Lower the polycount (game-era silhouette) and make every material matte with small textures."""
    if ob.type == "MESH" and decimate < 1.0:
        dm = ob.modifiers.new("PS2_Decimate", "DECIMATE")
        dm.ratio = decimate
        dm.use_collapse_triangulate = False
        # put it right after any mask modifier, before armature, so it deforms correctly
        mods = list(ob.modifiers)
        idx = 1 if mods and mods[0].type == "MASK" else 0
        ob.modifiers.move(ob.modifiers.find(dm.name), idx)
    for sl in ob.material_slots:
        m = sl.material
        if not m or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.75)
                n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.25)
                if "Coat Weight" in n.inputs:
                    n.inputs["Coat Weight"].default_value = 0.0
                if "Subsurface Weight" in n.inputs:
                    n.inputs["Subsurface Weight"].default_value = 0.0
            if n.type == "TEX_IMAGE" and n.image and max(n.image.size) > tex_size:
                if n.image.get("ps2_scaled"):
                    continue
                sx, sy = n.image.size
                f = tex_size / max(sx, sy)
                n.image.scale(max(8, int(sx * f)), max(8, int(sy * f)))
                n.image["ps2_scaled"] = True
            if n.type == "TEX_IMAGE":
                n.interpolation = "Linear"
