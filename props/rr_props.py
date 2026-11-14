"""Ruinrunners procedural props. Each builder returns the root object.

Wren's glasses: old-world round wire frames, left lens cracked and taped.
Wren's notebook: thick, worn leather, elastic strap, page edges.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def _mat(name, color, rough=0.5, metal=0.0, alpha=None, transmission=0.0, ior=1.45):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = ior
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    return m


def _link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def _ring(name, radius, wire, segs=40):
    """Torus-like wire ring via curve bevel (round wire frame)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = wire
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(segs - 1)
    for i in range(segs):
        a = 2 * math.pi * i / segs
        # slightly wider than tall, game-era "panto" shape
        sp.points[i].co = (math.cos(a) * radius * 1.06, 0, math.sin(a) * radius * 0.92, 1)
    sp.use_cyclic_u = True
    return _link(bpy.data.objects.new(name, cu))


def _wire(name, pts, wire):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = wire
    cu.bevel_resolution = 3
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
    return _link(bpy.data.objects.new(name, cu))


def wren_glasses(eye_l, eye_r, ear_y, lens_r=0.0185, forward=0.022):
    """eye_l/eye_r: world centers of the eyeballs (character's left = +X). ear_y: Y of ear front."""
    frame = _mat("RR_GlassesFrame", (0.12, 0.09, 0.06), rough=0.35, metal=1.0)
    lens = _mat("RR_GlassesLens", (0.9, 0.95, 0.95), rough=0.03, alpha=0.12)
    tape = _mat("RR_Tape", (0.78, 0.74, 0.62), rough=0.85)
    crack = _mat("RR_Crack", (0.95, 0.97, 1.0), rough=0.1, alpha=0.6)
    wire = 0.0011
    root = _link(bpy.data.objects.new("Wren_Glasses", None))
    parts = []
    centers = {}
    for side, eye in (("L", eye_l), ("R", eye_r)):
        c = Vector(eye) + Vector((0, -forward, 0.002))
        centers[side] = c
        ring = _ring("Glasses_Rim_" + side, lens_r, wire)
        ring.location = c
        ring.data.materials.append(frame)
        parts.append(ring)
        bpy.ops.mesh.primitive_circle_add(vertices=40, radius=lens_r, fill_type="NGON", location=c, rotation=(math.radians(90), 0, 0))
        ln = bpy.context.active_object
        ln.name = "Glasses_Lens_" + side
        ln.scale = (1.06, 0.92, 1)
        ln.data.materials.append(lens)
        parts.append(ln)
        # temple arm: from outer rim back to ear
        sx = 1 if side == "L" else -1
        outer = c + Vector((sx * lens_r * 1.06, 0, 0.002))
        back = Vector((outer.x + sx * 0.012, ear_y, outer.z + 0.004))
        hook = Vector((back.x - sx * 0.002, ear_y + 0.018, back.z - 0.022))
        t = _wire("Glasses_Temple_" + side, [outer, outer + Vector((sx * 0.006, 0.01, 0)), back, hook], wire * 1.1)
        t.data.materials.append(frame)
        parts.append(t)
    # bridge: keyhole arc
    l, r = centers["L"], centers["R"]
    a = l + Vector((-lens_r * 1.06, 0, 0.004))
    b = r + Vector((lens_r * 1.06, 0, 0.004))
    mid = (a + b) / 2 + Vector((0, -0.002, 0.006))
    br = _wire("Glasses_Bridge", [a, mid, b], wire)
    br.data.materials.append(frame)
    parts.append(br)

    # TAPE on the LEFT lens: a band wrapped over the outer-top of the rim + a diagonal strip
    def tape_strip(name, center, w, h, rot_y):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center)
        s = bpy.context.active_object
        s.name = name
        s.scale = (w, 0.0012, h)
        s.rotation_euler = (0, rot_y, 0)
        bev = s.modifiers.new("bev", "BEVEL"); bev.width = 0.0004; bev.segments = 2
        s.data.materials.append(tape)
        return s
    cl = centers["L"]
    parts.append(tape_strip("Glasses_Tape_Diag", cl + Vector((0.004, -0.0012, 0.004)), 0.007, 0.044, math.radians(38)))
    parts.append(tape_strip("Glasses_Tape_Wrap", cl + Vector((lens_r * 0.9, 0, lens_r * 0.55)), 0.009, 0.012, math.radians(-50)))
    parts.append(tape_strip("Glasses_Tape_Wrap2", cl + Vector((lens_r * 0.95, 0.0016, lens_r * 0.5)), 0.009, 0.012, math.radians(-50)))
    # crack lines on left lens
    for i, (ang, ln_) in enumerate(((0.3, 0.017), (2.2, 0.012), (4.0, 0.014))):
        p0 = cl + Vector((-0.004, -0.0006, -0.003))
        p1 = p0 + Vector((math.cos(ang) * ln_, 0, math.sin(ang) * ln_))
        k = _wire("Glasses_Crack_%d" % i, [p0, (p0 + p1) / 2 + Vector((0.001, 0, 0.0015)), p1], 0.00018)
        k.data.materials.append(crack)
        parts.append(k)
    for p in parts:
        p.parent = root
        p.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def wren_notebook(size=(0.105, 0.148, 0.024)):
    """Worn leather notebook, closed, with strap and visible page block. Origin at its center."""
    leather = _mat("RR_NotebookLeather", (0.16, 0.085, 0.045), rough=0.7)
    pages = _mat("RR_NotebookPages", (0.78, 0.72, 0.58), rough=0.9)
    strap = _mat("RR_NotebookStrap", (0.03, 0.03, 0.03), rough=0.6)
    w, h, d = size
    root = _link(bpy.data.objects.new("Wren_Notebook", None))
    bpy.ops.mesh.primitive_cube_add(size=1)
    cover = bpy.context.active_object; cover.name = "Notebook_Cover"
    cover.scale = (w, d, h)
    bpy.ops.object.transform_apply(scale=True)
    bv = cover.modifiers.new("bev", "BEVEL"); bv.width = 0.004; bv.segments = 3
    cover.data.materials.append(leather)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.004, 0, 0))
    pg = bpy.context.active_object; pg.name = "Notebook_Pages"
    pg.scale = (w * 0.94, d * 0.8, h * 0.95)
    pg.data.materials.append(pages)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(w * 0.3, 0, 0))
    st = bpy.context.active_object; st.name = "Notebook_Strap"
    st.scale = (0.008, d * 1.08, h * 1.01)
    st.data.materials.append(strap)
    # loose page sticking out
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.01, 0, h * 0.5))
    lp = bpy.context.active_object; lp.name = "Notebook_LoosePage"
    lp.scale = (w * 0.7, 0.0008, 0.03); lp.rotation_euler = (0, math.radians(8), 0)
    lp.data.materials.append(pages)
    for p in (cover, pg, st, lp):
        p.parent = root
    return root
