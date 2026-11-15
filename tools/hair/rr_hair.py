"""Procedural strand hair for MPFB characters (Blender hair curves, renders in EEVEE).

Grows guide strands from a scalp region on the basemesh, shapes them with a style flow field,
keeps them off the head with a BVH push-out (gives volume), adds waves + clumping + flyaways,
then spawns child strands around the guides.

All style parameters are in a dict so other characters can reuse this with a different style.
"""
import bpy, math, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WREN_STYLE = {
    "seed": 11,
    "guides": 800,
    "children_per_guide": 34,
    "points": 16,
    # hairline relative to eye-midpoint E (meters). dy>0 = toward back of head.
    "front_hairline_dz": 0.058,
    "temple_dz": -0.005,
    "nape_dz": -0.085,
    # lengths
    "len_top": 0.12, "len_front": 0.11, "len_side": 0.036, "len_back": 0.055,
    # volume: min distance from scalp at root and tip
    "off_root": 0.003, "off_tip": 0.026,
    # flow: sweep back with a soft side part (part on character's left, +X)
    "part_x": 0.028,
    "lift_front": 1.7,
    "gravity": 0.55,
    # waves
    "wave_amp": 0.010, "wave_freq": 1.4,
    "clump": 0.72, "messy": 0.0025, "flyaway_frac": 0.02,
    "radius_root": 0.00045, "radius_tip": 0.00016,
    "color": (0.028, 0.02, 0.016), "roughness": 0.42,
}


def _scalp_faces(body, E, st):
    """Return list of (v0,v1,v2) world triangles on the scalp, plus a BVH of the whole head."""
    deps = bpy.context.evaluated_depsgraph_get()
    mods = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in mods:
        m.show_viewport = False
    ev = body.evaluated_get(deps)
    me = ev.to_mesh()
    mw = body.matrix_world
    co = [mw @ v.co for v in me.vertices]
    vg = {g.name: g.index for g in body.vertex_groups}
    ears = vg.get("ears"); bodyg = vg.get("body")
    ear_v = set(); body_v = set()
    for v in body.data.vertices:
        for g in v.groups:
            if g.group == ears and g.weight > 0.1: ear_v.add(v.index)
            if g.group == bodyg and g.weight > 0.5: body_v.add(v.index)

    def is_scalp(i):
        if i in ear_v or i not in body_v:
            return False
        p = co[i]
        dz, dy, ax = p.z - E.z, p.y - E.y, abs(p.x - E.x)
        if dz < st["nape_dz"] or dz > 0.4:
            return False
        if dy < 0.035:                       # front of head: forehead hairline
            return dz > st["front_hairline_dz"] - (0.02 if ax > 0.045 else 0)
        if dy < 0.085:                       # temples / above ears
            return dz > st["temple_dz"] if ax > 0.05 else dz > st["front_hairline_dz"] - 0.02
        return True                          # back of head down to nape

    head_tris, tris = [], []
    for poly in me.polygons:
        vs = list(poly.vertices)
        cz = sum(co[i].z for i in vs) / len(vs)
        if cz < E.z - 0.16:
            continue
        for k in range(1, len(vs) - 1):
            t = (vs[0], vs[k], vs[k + 1])
            head_tris.append(t)
            if all(is_scalp(i) for i in t):
                tris.append(t)
    bvh = BVHTree.FromPolygons(co, head_tris)
    out = [(co[a], co[b], co[c]) for a, b, c in tris]
    ev.to_mesh_clear()
    for m, v in mods:
        m.show_viewport = v
    return out, bvh


def _sample(tris, n, rnd, E=None):
    areas = [((b - a).cross(c - a)).length * 0.5 for a, b, c in tris]
    if E is not None:  # denser at the front hairline so the lifted front covers the scalp
        areas = [ar * (1 + 1.8 * max(0.0, min(1.0, (0.05 - ((a + b + c) / 3 - E).y) / 0.06))) for ar, (a, b, c) in zip(areas, tris)]
    tot = sum(areas)
    acc, cum = 0, []
    for a in areas:
        acc += a; cum.append(acc / tot)
    import bisect
    pts = []
    for _ in range(n):
        i = min(bisect.bisect_left(cum, rnd.random()), len(tris) - 1)
        a, b, c = tris[i]
        r1, r2 = rnd.random(), rnd.random()
        if r1 + r2 > 1: r1, r2 = 1 - r1, 1 - r2
        p = a + (b - a) * r1 + (c - a) * r2
        nrm = (b - a).cross(c - a).normalized()
        pts.append((p, nrm))
    return pts


def _grow(root, nrm, E, st, bvh, rnd, phase):
    dz, dy, x = root.z - E.z, root.y - E.y, root.x - E.x
    side = 1 if x > st["part_x"] else -1
    front = max(0.0, min(1.0, (0.06 - dy) / 0.08))     # 1 at hairline front, 0 at crown
    back = max(0.0, min(1.0, (dy - 0.09) / 0.05))
    low = max(0.0, min(1.0, (st["front_hairline_dz"] + 0.02 - dz) / 0.06))
    if back > 0.5:
        L = st["len_back"]
    elif low > 0.6:
        L = st["len_side"]
    else:
        L = st["len_top"] * (1 - 0.15 * front) + (st["len_front"] - st["len_top"]) * front * 0.0
    L *= rnd.uniform(0.85, 1.12)
    # flow direction: front sweeps up+back and away from the part, crown/back fall down and back
    # flow: front/top sweep back and away from the part; sides go back+down; back falls down
    flow = Vector((side * (0.1 + 0.3 * front) * (1 - back) * (1 - low), 1.0 - 0.4 * back, -0.1 - 0.7 * back - 0.15 * low)).normalized()
    n = st["points"]
    seg = L / (n - 1)
    pts = [root.copy()]
    p = root.copy()
    d = (nrm * 0.6 + flow).normalized()
    prev_wave = Vector()
    for k in range(1, n):
        t = k / (n - 1)
        loc, hn, _, dist = bvh.find_nearest(p)
        hn = hn if loc is not None else nrm
        desired = flow + Vector((0, 0, -st["gravity"] * t * (1 - 0.5 * front)))
        tang = desired - hn * desired.dot(hn)
        if tang.length < 1e-5:
            tang = flow
        lift = st["lift_front"] * front * (1 - t) ** 2 + 0.12 * (1 - t)
        d = (d * 0.45 + (tang.normalized() + hn * lift).normalized() * 0.55).normalized()
        p = p + d * seg
        # waves across the flow, growing toward the tip
        w_ax = d.cross(hn)
        if w_ax.length > 1e-5:
            w_ax.normalize()
            wave = w_ax * math.sin(t * st["wave_freq"] * math.pi * 2 + phase) * st["wave_amp"] * min(1, t * 1.8) * min(1.0, L / st["len_top"]) ** 1.5
            p = p + (wave - prev_wave)
            prev_wave = wave
        # keep inside a volume band over the scalp: [minoff, maxoff]
        loc, hn2, _, dist = bvh.find_nearest(p)
        if loc is not None:
            vol = (1 - 0.85 * low) * (1 - 0.35 * back)
            minoff = st["off_root"] + (st["off_tip"] - st["off_root"]) * math.sqrt(t) * 0.6 * vol
            maxoff = st["off_root"] + (st["off_tip"] - st["off_root"]) * math.sqrt(t) * 1.4 * vol + 0.003
            side_sign = (p - loc).dot(hn2)
            if side_sign < 0 or dist < minoff:
                p = loc + hn2 * minoff
            elif dist > maxoff and loc.z > E.z - 0.11:
                p = loc + (p - loc).normalized() * maxoff
        pts.append(p.copy())
    return pts


def build_hair(body, eye_mid, name="Hair", style=None, parent_rig=None, bone=None):
    st = dict(WREN_STYLE); st.update(style or {})
    rnd = random.Random(st["seed"])
    E = Vector(eye_mid)
    tris, bvh = _scalp_faces(body, E, st)
    print("HAIR scalp tris", len(tris))
    guides_r = _sample(tris, st["guides"], rnd, E)
    guides = []
    for p, nrm in guides_r:
        guides.append((p, _grow(p, nrm, E, st, bvh, rnd, rnd.uniform(0, 6.28))))
    # children
    n = st["points"]
    child_roots = _sample(tris, st["guides"] * st["children_per_guide"], rnd, E)
    strands = []
    groots = [g[0] for g in guides]
    from mathutils.kdtree import KDTree
    kd = KDTree(len(groots))
    for i, p in enumerate(groots): kd.insert(p, i)
    kd.balance()
    for p, nrm in child_roots:
        _, gi, _ = kd.find(p)
        gp, gs = guides[gi]
        off = p - gp
        fly = rnd.random() < st["flyaway_frac"]
        s = []
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        for k, q in enumerate(gs):
            t = k / (n - 1)
            c = st["clump"] * t ** 0.8
            m = st["messy"] * t * (3.0 if fly else 1.0)
            s.append(q + off * (1 - c) + jit * m)
        strands.append(s)
    for gp, gs in guides:
        strands.append(gs)
    # write curves
    cv = bpy.data.hair_curves.new(name)
    cv.add_curves([n] * len(strands))
    flat = [c for s in strands for q in s for c in q]
    cv.position_data.foreach_set("vector", flat)
    rad = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")
    rr = []
    for s in strands:
        for k in range(n):
            t = k / (n - 1)
            rr.append(st["radius_root"] + (st["radius_tip"] - st["radius_root"]) * t)
    rad.data.foreach_set("value", rr)
    ob = bpy.data.objects.new(name, cv)
    bpy.context.scene.collection.objects.link(ob)
    # material
    m = bpy.data.materials.new(name + "_Mat")
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    # Principled BSDF reads better in EEVEE than the hair BSDF: real highlights, not a black mass
    hb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    hb.inputs["Base Color"].default_value = (*st["color"], 1)
    hb.inputs["Roughness"].default_value = st["roughness"]
    hb.inputs["Specular IOR Level"].default_value = 0.2
    hb.inputs["Coat Weight"].default_value = 0.06
    hb.inputs["Coat Roughness"].default_value = 0.25
    nt.links.new(hb.outputs[0], out.inputs["Surface"])
    ob.data.materials.append(m)
    if parent_rig and bone:
        mw = ob.matrix_world.copy()
        ob.parent = parent_rig; ob.parent_type = "BONE"; ob.parent_bone = bone
        ob.matrix_world = mw
    print("HAIR strands", len(strands))
    return ob


# ---------------------------------------------------------------------------------------------
# JRPG-CGI sculpted hair: chunky tapered locks (mesh), the 2000s cutscene look (look ref reel).
# ---------------------------------------------------------------------------------------------
WREN_CLUMPS = {
    "seed": 5,
    "clumps": 380,
    "points": 12,
    "front_hairline_dz": 0.056, "temple_dz": -0.01, "nape_dz": -0.08,
    "len_top": 0.13, "len_front": 0.12, "len_side": 0.025, "len_back": 0.042,
    "off_root": 0.004, "off_tip": 0.03,
    "part_x": 0.03, "lift_front": 1.5, "gravity": 0.6,
    "wave_amp": 0.003, "wave_freq": 1.0,
    "width_root": (0.016, 0.026), "flat": 0.38, "ring": 8,
    "fringe_locks": 16,          # locks that fall forward over the forehead, spiky, like the ref
    "fringe_len": (0.07, 0.10),
    "color": (0.008, 0.007, 0.007), "sheen": (0.04, 0.036, 0.036), "roughness": 0.36,
}


def _lock_mesh(bm, pts, nrms, w0, flat, ring, twist, uv_layer):
    """Tapered elliptical tube along pts, flat side facing the scalp normal, pointed tip."""
    import bmesh
    n = len(pts)
    rings = []
    for k in range(n):
        t = k / (n - 1)
        if k < n - 1:
            tan = (pts[k + 1] - pts[k]).normalized()
        else:
            tan = (pts[k] - pts[k - 1]).normalized()
        nn = nrms[k] - tan * nrms[k].dot(tan)
        if nn.length < 1e-6:
            nn = Vector((0, 0, 1)) - tan * tan.z
        nn.normalize()
        bx = tan.cross(nn).normalized()
        # width: swell slightly, then taper to a point
        w = w0 * (1.0 + 0.25 * math.sin(min(t, 0.4) / 0.4 * math.pi / 2)) * (1 - t) ** 0.85
        w = max(w, 0.0004)
        a0 = twist * t
        rv = []
        for j in range(ring):
            a = 2 * math.pi * j / ring + a0
            off = bx * math.cos(a) * w + nn * math.sin(a) * w * flat
            rv.append(bm.verts.new(pts[k] + off))
        rings.append(rv)
    faces = []
    for k in range(n - 1):
        for j in range(ring):
            j2 = (j + 1) % ring
            f = bm.faces.new((rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]))
            faces.append((f, k, j))
    # cap root
    bm.faces.new(list(reversed(rings[0])))
    for f, k, j in faces:
        for li, lp in enumerate(f.loops):
            kk = k + (1 if li >= 2 else 0)
            jj = j + (1 if li in (1, 2) else 0)
            lp[uv_layer].uv = (jj / ring, kk / (n - 1))


def build_hair_clumps(body, eye_mid, name="Hair", style=None, parent_rig=None, bone=None):
    import bmesh
    st = dict(WREN_STYLE); st.update(WREN_CLUMPS); st.update(style or {})
    rnd = random.Random(st["seed"])
    E = Vector(eye_mid)
    tris, bvh = _scalp_faces(body, E, st)
    print("HAIR scalp tris", len(tris))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # 1) base cap: scalp triangles pushed out a little, so gaps between locks show hair, not skin
    vmap = {}
    def cap_vert(p, nrm):
        key = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
        if key not in vmap:
            loc, hn, _, _ = bvh.find_nearest(p)
            vmap[key] = bm.verts.new(p + (hn if loc is not None else nrm) * 0.0025)
        return vmap[key]
    for a, b, c in tris:
        nrm = (b - a).cross(c - a).normalized()
        vs = [cap_vert(p, nrm) for p in (a, b, c)]
        try:
            f = bm.faces.new(vs)
            f.material_index = 1
        except ValueError:
            pass
    # 2) main locks
    roots = _sample(tris, st["clumps"], rnd, E)
    for p, nrm in roots:
        pts = _grow(p, nrm, E, st, bvh, rnd, rnd.uniform(0, 6.28))
        nrms = []
        for q in pts:
            loc, hn, _, _ = bvh.find_nearest(q)
            nrms.append(hn if loc is not None else nrm)
        w0 = rnd.uniform(*st["width_root"])
        _lock_mesh(bm, pts, nrms, w0, st["flat"], st["ring"], rnd.uniform(-0.8, 0.8), uv)
    # 3) fringe: spiky locks from the front hairline that fall forward/down over the forehead
    front = [(p, n) for p, n in _sample(tris, 400, rnd, E) if (p - E).y < 0.03]
    rnd.shuffle(front)
    for p, nrm in front[: st["fringe_locks"]]:
        L = rnd.uniform(*st["fringe_len"])
        side = 1 if p.x - E.x > 0 else -1
        d = (nrm * 0.9 + Vector((side * 0.25, -0.35, 0.5))).normalized()
        pts = [p.copy()]
        q = p.copy()
        n = st["points"]
        for k in range(1, n):
            t = k / (n - 1)
            d = (d + Vector((side * 0.05, -0.12, -0.32)) * (0.6 + t)).normalized()
            q = q + d * (L / (n - 1))
            loc, hn, _, dist = bvh.find_nearest(q)
            if loc is not None and ((q - loc).dot(hn) < 0 or dist < 0.006 + 0.01 * t):
                q = loc + hn * (0.006 + 0.01 * t)
            pts.append(q.copy())
        nrms = [Vector((0, -1, 0.3)).normalized()] * n
        _lock_mesh(bm, pts, nrms, rnd.uniform(0.012, 0.018), 0.35, st["ring"], rnd.uniform(-0.5, 0.5), uv)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if st.get("subsurf", True):
        sub = ob.modifiers.new("smooth", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    ob.data.materials.append(_clump_material(name + "_Mat", st))
    cap = bpy.data.materials.new(name + "_Cap"); cap.use_nodes = True
    cb = cap.node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (*st["color"], 1); cb.inputs["Roughness"].default_value = 0.6
    ob.data.materials.append(cap)
    if parent_rig and bone:
        mw = ob.matrix_world.copy()
        ob.parent = parent_rig; ob.parent_type = "BONE"; ob.parent_bone = bone
        ob.matrix_world = mw
    print("HAIR clumps", st["clumps"], "verts", len(me.vertices))
    return ob


def _clump_material(name, st):
    """Glossy dark hair with strand streaks along each lock (UV v = along the lock)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (40.0, 1.5, 1.0)   # streaks run along v
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*st["color"], 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*st["sheen"], 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = st["roughness"]
    b.inputs["Specular IOR Level"].default_value = 0.4
    b.inputs["Coat Weight"].default_value = 0.2
    b.inputs["Coat Roughness"].default_value = 0.2
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m
