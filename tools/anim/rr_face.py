"""Procedural face controls for MPFB characters (PS2-era limited animation).
add_talk_key: a 'talk' shape key that opens the jaw (rotation of the lower face around the jaw hinge),
plus a dark mouth-cavity blob so the opening reads as a mouth, not a hole.
"""
import bpy, math
from mathutils import Vector, Matrix


def _eval_positions(body):
    mods = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in mods:
        m.show_viewport = False
    deps = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(deps); me = ev.to_mesh()
    pts = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    for m, v in mods:
        m.show_viewport = v
    return pts


def add_talk_key(body, rig, angle_deg=10.0, prefix="Char"):
    if body.data.shape_keys and "talk" in body.data.shape_keys.key_blocks:
        print("TALK KEY EXISTS"); return
    pts = _eval_positions(body)          # object space (body sits at the origin in master files)
    lg = body.vertex_groups["lips"].index
    lip_v = {v.index for v in body.data.vertices if any(g.group == lg and g.weight > 0.5 for g in v.groups)}
    # ignore helper geometry (masked away) by keeping only verts in the 'body' group
    gi = body.vertex_groups["body"].index if "body" in body.vertex_groups else None
    def is_body(v):
        return gi is None or any(g.group == gi and g.weight > 0.5 for g in body.data.vertices[v].groups)
    lip_v = {v for v in lip_v if is_body(v)}
    M = sum((pts[v] for v in lip_v), Vector()) / max(1, len(lip_v))
    J = Vector((M.x, M.y + 0.075, M.z + 0.03))
    print("MOUTH", M, "LIPVERTS", len(lip_v))
    if not body.data.shape_keys:
        body.shape_key_add(name="Basis")
    basis = body.data.shape_keys.key_blocks[0]
    k = body.shape_key_add(name="talk", from_mix=False)
    th = math.radians(angle_deg)
    W = {}
    for i, p in enumerate(pts):
        if not is_body(i):
            continue
        d = p - M
        if abs(d.x) > 0.08 or d.z > 0.004 or d.z < -0.12 or p.y > J.y:
            continue
        if i in lip_v:
            w = 1.0 if d.z < -0.0015 else 0.0
        else:
            w = 1.0 if d.z < -0.003 else 0.0
        w *= max(0.0, min(1.0, (J.y - 0.01 - p.y) / 0.05))        # fade toward the ear hinge
        w *= max(0.0, min(1.0, (d.z + 0.12) / 0.035))              # fade into the neck
        w *= max(0.0, min(1.0, (0.08 - abs(d.x)) / 0.025))         # fade at the cheeks
        W[i] = w
        if w <= 0:
            continue
        R = Matrix.Rotation(th * w, 3, "X")
        delta = (R @ (p - J) + J) - p
        k.data[i].co = basis.data[i].co + delta
    k.value = 0.0
    mat = bpy.data.materials.new(f"RR_{prefix}_MouthIn"); mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.04, 0.012, 0.01, 1)
    b.inputs["Roughness"].default_value = 1.0
    # lip seam faces (span the moving lower lip and the static upper lip) + inner lip lining -> dark mouth
    front_y = min(pts[v].y for v in lip_v)
    body.data.materials.append(mat); mi = len(body.data.materials) - 1
    nd = 0
    for poly in body.data.polygons:
        vs = poly.vertices
        if all(v in lip_v for v in vs):
            ws = [W.get(v, 0.0) for v in vs]
            inner = min(pts[v].y for v in vs) > front_y + 0.009
            if max(ws) - min(ws) > 0.3:
                poly.material_index = mi; nd += 1
    print("DARK MOUTH FACES", nd)
    # mouth cavity
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1.0,
                                         location=body.matrix_world @ (M + Vector((0, 0.05, -0.006))))
    cav = bpy.context.active_object; cav.name = f"{prefix}_MouthCavity"
    cav.scale = (0.018, 0.02, 0.012); cav.data.materials.append(mat)
    bpy.context.view_layer.update()
    mw = cav.matrix_world.copy()
    cav.parent = rig; cav.parent_type = "BONE"; cav.parent_bone = "mixamorig:Head"
    cav.matrix_world = mw
    return k


def seam_material(body, prefix, lip_rgb=(0.5, 0.28, 0.24)):
    """Lip-seam material: lip colored when the mouth is shut, dark as the jaw opens (driven by 'talk')."""
    m = bpy.data.materials.new(f"RR_{prefix}_Seam"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*lip_rgb, 1); mix.inputs[7].default_value = (0.03, 0.01, 0.008, 1)
    val = nt.nodes.new("ShaderNodeValue")
    nt.links.new(val.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    fc = val.outputs[0].driver_add("default_value")
    dv = fc.driver; dv.type = "SCRIPTED"
    v = dv.variables.new(); v.name = "t"; v.type = "SINGLE_PROP"
    v.targets[0].id_type = "KEY"; v.targets[0].id = body.data.shape_keys
    v.targets[0].data_path = 'key_blocks["talk"].value'
    dv.expression = "min(1.0, t * 5.0)"
    for i, s in enumerate(body.material_slots):
        if s.material and s.material.name.startswith(f"RR_{prefix}_MouthIn"):
            body.material_slots[i].material = m
            print("SEAM DRIVEN", prefix, i)
    return m


def add_blink_key(body, eye_l, eye_r, angle_deg=38.0):
    """'blink' shape key: upper-lid verts rotate down around each eyeball centre (stay on the eye sphere)."""
    if body.data.shape_keys and "blink" in body.data.shape_keys.key_blocks:
        return
    pts = _eval_positions(body)
    gi = body.vertex_groups["body"].index if "body" in body.vertex_groups else None
    basis = body.data.shape_keys.key_blocks[0]
    k = body.shape_key_add(name="blink", from_mix=False)
    n = 0
    for E in (Vector(eye_l), Vector(eye_r)):
        for i, p in enumerate(pts):
            d = p - E
            if d.length > 0.03 or d.z < 0.001 or abs(d.x) > 0.02 or d.y > 0.004:
                continue
            if gi is not None and not any(g.group == gi and g.weight > 0.5 for g in body.data.vertices[i].groups):
                continue
            w = max(0.0, min(1.0, 1.0 - (d.z - 0.003) / 0.011))
            w *= max(0.0, min(1.0, (0.02 - abs(d.x)) / 0.006))
            if w <= 0:
                continue
            R = Matrix.Rotation(math.radians(angle_deg) * w, 3, "X")
            k.data[i].co = basis.data[i].co + ((R @ d) + E - p)
            n += 1
    k.value = 0.0
    print("BLINK VERTS", body.name, n)
