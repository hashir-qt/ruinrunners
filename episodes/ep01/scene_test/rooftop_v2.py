"""Scene test v2: Drowned Coast rooftop, overgrown ruin. Wren reads an OPEN notebook held in his palm.
PS2-era look. 3 shots, ~14 s @ 24 fps, 16:9.
blender -b characters/wren/wren_master.blend --python episodes/ep01/scene_test/rooftop_v2.py -- [0|hand|still|anim]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path.append(ROOT + "/tools/look")
import rr_look

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if argv else "0"
OUT = ROOT + "/episodes/ep01/scene_test"
FR = OUT + "/frames_v2"
os.makedirs(FR, exist_ok=True)
rnd = random.Random(7)
sc = bpy.context.scene
sc.render.fps = 24
SHOTS = [("wide", 1, 96), ("medium", 97, 216), ("close", 217, 336)]
sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]
SEA = -9.0          # water level: the roof is only ~9 m above the drowned city
FOG = (0.5, 0.38, 0.33)

# ---------------------------------------------------------------- render look on Wren
rr_look.ps2_render(sc, (854, 480), 8)
for ob in list(bpy.data.objects):
    if ob.type == "MESH" and ob.name.startswith("Wren"):
        dec = 0.35 if ob.name == "Wren_Body" else (1.0 if "Hair" in ob.name else 0.3)
        rr_look.ps2ify_object(ob, decimate=dec)
    if "Patch" in ob.name:
        ob.hide_render = True
    if "Hair" in ob.name:
        ob.visible_shadow = False
for ob in bpy.data.objects:
    if "casualsuit" in ob.name:
        for sl in ob.material_slots:
            nt = sl.material.node_tree
            for n in list(nt.nodes):
                if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].is_linked:
                    src = n.inputs["Base Color"].links[0].from_socket
                    hs = nt.nodes.new("ShaderNodeHueSaturation")
                    hs.inputs["Saturation"].default_value = 0.55; hs.inputs["Value"].default_value = 0.75
                    nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], n.inputs["Base Color"])
# old closed notebook out
for o in list(bpy.data.objects):
    if o.name.startswith("Notebook_") or o.name == "Wren_Notebook" or o.name.startswith("RR_"):
        bpy.data.objects.remove(o)


# ---------------------------------------------------------------- material helpers
def fogged(m, dist=(50.0, 700.0), mx_=0.8):
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    cd = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = dist
    mr.inputs["To Max"].default_value = mx_
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*FOG, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cd.outputs["View Distance"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


class N:
    """Tiny node-building helper."""
    def __init__(s, m): s.nt = m.node_tree
    def n(s, t, **kw):
        node = s.nt.nodes.new(t)
        for k, v in kw.items():
            if k in node.inputs: node.inputs[k].default_value = v
            else: setattr(node, k, v)
        return node
    def l(s, a, b): s.nt.links.new(a, b)
    def math(s, op, a, b=None):
        m = s.n("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: s.l(v, m.inputs[i])
        return m.outputs[0]
    def mix(s, fac, a, b, mode="MIX"):
        m = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for sock, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, tuple): sock.default_value = (*v, 1) if len(v) == 3 else v
            else: s.l(v, sock)
        return m.outputs[2]
    def ramp(s, fac, c1, c2, p1=0.35, p2=0.7):
        r = s.n("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        e[0].color = (*c1, 1); e[1].color = (*c2, 1); e[0].position = p1; e[1].position = p2
        s.l(fac, r.inputs["Fac"]); return r.outputs["Color"]
    def step(s, v, lo, hi):
        mr = s.n("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi
        s.l(v, mr.inputs["Value"]); return mr.outputs[0]


MOSS_A, MOSS_B = (0.06, 0.10, 0.03), (0.17, 0.22, 0.07)


def ruin_mat(name, c1, c2, scale=3.0, rough=0.9, windows=None, moss=0.5, cracks=True, fog=True):
    """Weathered concrete/rust: noise base, cracks, moss on up-facing surfaces, (towers) window grid,
    vine streaks from the top, green waterline. Everything in object space so tilted towers stay clean."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    k = N(m); b = m.node_tree.nodes["Principled BSDF"]
    tc = k.n("ShaderNodeTexCoord"); geo = k.n("ShaderNodeNewGeometry")
    sn = k.n("ShaderNodeSeparateXYZ"); k.l(tc.outputs["Normal"], sn.inputs[0])
    nz = k.n("ShaderNodeTexNoise", Scale=scale, Detail=6.0)
    if windows:
        mp = k.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.15)
        k.l(tc.outputs["Object"], mp.inputs["Vector"]); k.l(mp.outputs["Vector"], nz.inputs["Vector"])
        nz.inputs["Scale"].default_value = 0.3
    else:
        k.l(tc.outputs["Object"], nz.inputs["Vector"])
    col = k.ramp(nz.outputs["Fac"], c1, c2)
    if windows:
        sx = k.n("ShaderNodeSeparateXYZ"); k.l(tc.outputs["Object"], sx.inputs[0])
        u = k.math("ADD", k.math("MULTIPLY", sx.outputs["X"], k.math("ABSOLUTE", sn.outputs["Y"])),
                   k.math("MULTIPLY", sx.outputs["Y"], k.math("ABSOLUTE", sn.outputs["X"])))
        uv = k.n("ShaderNodeCombineXYZ"); k.l(u, uv.inputs["X"]); k.l(sx.outputs["Z"], uv.inputs["Y"])
        br = k.n("ShaderNodeTexBrick", offset=0.0, Scale=windows, **{"Mortar Size": 0.09, "Brick Width": 0.5, "Row Height": 0.25})
        br.inputs["Color1"].default_value = (0.02, 0.025, 0.03, 1); br.inputs["Color2"].default_value = (0.06, 0.055, 0.05, 1)
        br.inputs["Mortar"].default_value = (1, 1, 1, 1)
        k.l(uv.outputs[0], br.inputs["Vector"])
        side = k.math("LESS_THAN", k.math("ABSOLUTE", sn.outputs["Z"]), 0.5)   # windows only on walls
        win = k.mix(side, (1, 1, 1), br.outputs["Color"])
        col = k.mix(1.0, col, win, "MULTIPLY")
        # vines / moss streaks pouring down from the broken top
        gz = k.n("ShaderNodeSeparateXYZ"); k.l(tc.outputs["Generated"], gz.inputs[0])
        vn = k.n("ShaderNodeTexNoise", Scale=0.25, Detail=3.0)
        vm = k.n("ShaderNodeMapping"); vm.inputs["Scale"].default_value = (1.0, 1.0, 0.04)
        k.l(tc.outputs["Object"], vm.inputs["Vector"]); k.l(vm.outputs["Vector"], vn.inputs["Vector"])
        topfac = k.step(gz.outputs["Z"], 0.35, 0.95)
        streak = k.math("MULTIPLY", k.step(k.math("ADD", vn.outputs["Fac"], k.math("MULTIPLY", topfac, 0.12)), 0.6, 0.64), topfac)
        vcol = k.ramp(vn.outputs["Color"], MOSS_A, MOSS_B, 0.4, 0.6)
        col = k.mix(k.math("MINIMUM", streak, 0.85), col, vcol)
        # green-black waterline band
        wz = k.n("ShaderNodeSeparateXYZ"); k.l(geo.outputs["Position"], wz.inputs[0])
        wl = k.n("ShaderNodeMapRange"); wl.inputs["From Min"].default_value = SEA; wl.inputs["From Max"].default_value = SEA + 6
        wl.inputs["To Min"].default_value = 1.0; wl.inputs["To Max"].default_value = 0.0
        k.l(wz.outputs["Z"], wl.inputs["Value"])
        col = k.mix(wl.outputs[0], col, (0.14, 0.2, 0.12), "MULTIPLY")
    if cracks:
        vo = k.n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", Scale=1.3)
        k.l(tc.outputs["Object"], vo.inputs["Vector"])
        dn = k.n("ShaderNodeTexNoise", Scale=2.0)
        k.l(tc.outputs["Object"], dn.inputs["Vector"])
        crack = k.math("MULTIPLY", k.step(vo.outputs["Distance"], 0.025, 0.0), k.step(dn.outputs["Fac"], 0.52, 0.6))
        col = k.mix(crack, col, (0.03, 0.03, 0.025))
    if moss:
        mn = k.n("ShaderNodeTexNoise", Scale=1.2, Detail=8.0, Roughness=0.65)
        k.l(tc.outputs["Object"], mn.inputs["Vector"])
        up = k.step(sn.outputs["Z"], 0.3, 0.8)
        mask = k.math("MULTIPLY", k.step(mn.outputs["Fac"], 0.62 - moss * 0.2, 0.66 - moss * 0.2), up)
        mcol = k.ramp(mn.outputs["Color"], MOSS_A, MOSS_B, 0.4, 0.6)
        col = k.mix(mask, col, mcol)
    k.l(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    return fogged(m) if fog else m


def attr_mat(name, rough=0.8, fog=True, fogdist=(50.0, 700.0)):
    """Material driven by the per-corner color attribute 'col' (foliage, grass, debris)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    k = N(m); b = m.node_tree.nodes["Principled BSDF"]
    a = k.n("ShaderNodeAttribute", attribute_name="col")
    k.l(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = 0.15
    return fogged(m, fogdist) if fog else m


concrete = ruin_mat("RR_RoofConcrete", (0.17, 0.16, 0.145), (0.33, 0.31, 0.28), scale=2.5, moss=0.7, fog=False)
wallc = ruin_mat("RR_WallConcrete", (0.15, 0.14, 0.13), (0.30, 0.28, 0.25), scale=3.0, moss=0.4, fog=False)
rust = ruin_mat("RR_Rust", (0.10, 0.06, 0.045), (0.26, 0.13, 0.07), scale=2.5, moss=0.3, cracks=False, fog=False)
metal = ruin_mat("RR_Metal", (0.08, 0.085, 0.085), (0.2, 0.19, 0.17), scale=6.0, rough=0.6, moss=0.0, cracks=False, fog=False)
broken = ruin_mat("RR_Broken", (0.07, 0.065, 0.06), (0.2, 0.18, 0.16), scale=0.4, moss=0.5, cracks=False)
tower_mats = [ruin_mat(f"RR_Tower{i}", c1, c2, scale=0.06, windows=w, moss=0.5, cracks=False) for i, (c1, c2, w) in enumerate((
    ((0.10, 0.10, 0.095), (0.30, 0.28, 0.25), 0.16),
    ((0.13, 0.08, 0.05), (0.32, 0.21, 0.13), 0.14),
    ((0.07, 0.10, 0.10), (0.24, 0.27, 0.25), 0.18)))]
leaf_mat = attr_mat("RR_Leaves", 0.75, fog=True, fogdist=(30.0, 600.0))
grass_mat = attr_mat("RR_Grass", 0.9, fog=False)
blob_mat = attr_mat("RR_FarFoliage", 0.9, fog=True, fogdist=(40.0, 600.0))
bark = ruin_mat("RR_Bark", (0.06, 0.045, 0.03), (0.16, 0.11, 0.07), scale=8.0, moss=0.0, cracks=False, fog=False)


def box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    return o


def cyl(name, loc, r, h, mat, rot=(0, 0, 0), v=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- batched geometry (one mesh per kind)
class MB:
    def __init__(s): s.v, s.f, s.c = [], [], []
    def face(s, pts, cols):
        i = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(i, i + len(pts)))); s.c += cols
    def build(s, name, mat):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.update()
        at = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        for li, loop in enumerate(me.loops):
            at.data[li].color = (*s.c[li], 1.0)
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
        return o


def jit(c, a):
    return tuple(max(0, x * (1 + rnd.uniform(-a, a))) for x in c)


LEAF_COLS = [(0.07, 0.12, 0.03), (0.11, 0.17, 0.04), (0.16, 0.2, 0.05), (0.09, 0.14, 0.05), (0.2, 0.2, 0.06)]


def leaf(mb, p, d, s, col=None):
    """Diamond leaf at p, pointing along d."""
    d = Vector(d).normalized()
    u = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
    c = col or jit(rnd.choice(LEAF_COLS), 0.25)
    dark = tuple(x * 0.55 for x in c)
    p = Vector(p)
    mb.face([p, p + d * s * 0.45 + u * s * 0.28, p + d * s, p + d * s * 0.45 - u * s * 0.28], [dark, c, c, c])


def bush(mb, c, r, n, leaf_s=(0.05, 0.1), squash=0.75, core=None):
    c = Vector(c)
    for _ in range(n):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(0, 1)) * 0.8 + 0.1)).normalized()
        p = c + Vector((v.x * r, v.y * r, v.z * r * squash)) * rnd.uniform(0.55, 1.0)
        dd = (v + Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), rnd.uniform(-.3, .5)))).normalized()
        leaf(mb, p, dd, rnd.uniform(*leaf_s))
    if core is not None:
        blob(core, c + Vector((0, 0, r * 0.25)), r * 0.62, (0.04, 0.07, 0.02), squash)


def blob(mb, c, r, col, squash=0.8):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for f in bm.faces:
        cc = jit(col, 0.3)
        pts = []
        for v in f.verts:
            rr = r * rnd.uniform(0.85, 1.1)
            pts.append(Vector(c) + Vector((v.co.x * rr, v.co.y * rr, v.co.z * rr * squash)))
        mb.face(pts, [cc] * len(pts))
    bm.free()


def grass_tuft(mb, p, h=(0.08, 0.25), blades=7):
    p = Vector(p)
    for _ in range(blades):
        a = rnd.uniform(0, math.tau)
        u = Vector((math.cos(a), math.sin(a), 0))
        hh = rnd.uniform(*h)
        lean = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * hh * 0.45
        base = p + Vector((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), 0))
        w = rnd.uniform(0.008, 0.016)
        tip = jit((0.26, 0.28, 0.1), 0.25); root = (0.04, 0.06, 0.02)
        mb.face([base - u * w, base + u * w, base + Vector((0, 0, hh)) + lean], [root, root, tip])


def vine(mb, top, length, out=Vector((0, 0, 0)), leaf_s=(0.04, 0.08)):
    """Hanging vine: leaves along a swaying line falling from `top`."""
    p = Vector(top); steps = int(length / 0.045)
    ph = rnd.uniform(0, 6)
    for i in range(steps):
        p = p + Vector((math.sin(i * 0.15 + ph) * 0.008, math.cos(i * 0.11 + ph) * 0.008, -0.045)) + out * 0.004
        if rnd.random() < 0.8:
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1.2, 0.4))) + out
            leaf(mb, p, d, rnd.uniform(*leaf_s) * (1.0 - 0.4 * i / steps))


def rubble(mb, c, s, col=(0.25, 0.23, 0.2)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=0, radius=1.0)
    sq = (rnd.uniform(0.6, 1.3), rnd.uniform(0.6, 1.3), rnd.uniform(0.35, 0.8))
    for f in bm.faces:
        cc = jit(col, 0.25)
        mb.face([Vector(c) + Vector((v.co.x * s * sq[0], v.co.y * s * sq[1], v.co.z * s * sq[2] + s * sq[2] * 0.6)) for v in f.verts], [cc] * 3)
    bm.free()


# ================================================================= ROOFTOP (top at z=0, Wren faces +X)
WREN_XY = Vector((1.3, 0.4))
box("Roof_Slab", (-4, 0, -0.5), (14, 12, 1), concrete)
box("Roof_Building", (-4, 0, (-1 + SEA - 20) / 2), (14, 12, -1 - (SEA - 20)), tower_mats[0])
# front parapet with a collapsed gap (y 1.6 .. 3.8)
box("Roof_Parapet_F1", (2.6, -2.2, 0.45), (0.3, 7.6, 0.9), wallc)
box("Roof_Parapet_F2", (2.6, 4.9, 0.45), (0.3, 2.2, 0.9), wallc)
box("Roof_Parapet_Fstub", (2.6, 2.1, 0.15), (0.3, 1.0, 0.3), wallc, rot=(0.2, 0, 0))
box("Roof_Parapet_L", (-4, 5.85, 0.45), (14, 0.3, 0.9), wallc)
box("Roof_Parapet_R", (-4, -5.85, 0.45), (14, 0.3, 0.9), wallc)
box("Roof_Broken", (1.7, 2.9, 0.18), (0.32, 1.2, 0.36), wallc, rot=(0.1, 0.25, 0.6))
# rebar sticking out of the break, bent
for i, (y, z) in enumerate(((1.6, 0.7), (1.62, 0.35), (3.8, 0.75), (3.82, 0.45))):
    s_ = -1 if y < 2 else 1
    cyl(f"Rebar{i}a", (2.6, y + s_ * 0.18, z), 0.012, 0.36, metal, rot=(math.radians(90), 0, 0), v=5)
    cyl(f"Rebar{i}b", (2.6 + 0.08, y + s_ * 0.42, z - 0.09), 0.012, 0.25, metal, rot=(math.radians(60) * s_, math.radians(20), 0), v=5)
cyl("Roof_Tank", (-6.5, 3.2, 1.7), 1.3, 3.2, rust, v=14)
for i in range(4):
    cyl(f"Roof_TankLeg{i}", (-6.5 + (i % 2 - 0.5) * 1.6, 3.2 + (i // 2 - 0.5) * 1.6, 0.05), 0.08, 0.3, metal, v=6)
box("Roof_Vent", (-2.8, -3.6, 0.5), (1.4, 1.0, 1.0), metal)
box("Roof_Hut", (-8.5, -2.5, 1.3), (3, 3.5, 2.6), wallc)
box("Roof_HutDoor", (-6.98, -2.6, 1.0), (0.05, 1.0, 2.0), rust, rot=(0, 0, 0.0))
for i in range(3):
    cyl(f"Roof_Pipe{i}", (-3 - i * 0.35, 4.6, 0.12), 0.12, 9, rust, rot=(0, math.radians(90), 0), v=8)
cyl("Roof_Antenna", (-5, -4.5, 3.5), 0.05, 7, metal, rot=(0.12, 0.05, 0), v=6)
box("Roof_AntennaBar", (-4.6, -4.5, 6.4), (0.05, 1.6, 0.05), metal, rot=(0.12, 0.05, 0))
box("Roof_Crate", (1.2, -2.6, 0.3), (0.7, 0.7, 0.6), rust, rot=(0, 0, 0.3))
box("Roof_Crate2", (0.9, -3.3, 0.22), (0.5, 0.5, 0.45), rust, rot=(0, 0.0, -0.4))
pud = bpy.data.materials.new("RR_Puddle"); pud.use_nodes = True
pb = pud.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.02, 0.03, 0.03, 1); pb.inputs["Roughness"].default_value = 0.05
bpy.ops.mesh.primitive_circle_add(vertices=10, radius=1.1, fill_type="NGON", location=(-1.8, 1.6, 0.005))
p = bpy.context.active_object; p.name = "Roof_Puddle"; p.scale = (1.4, 0.8, 1); p.data.materials.append(pud)

# rooftop vegetation + debris
near_leaves, grass, rub, cores = MB(), MB(), MB(), MB()


def free_spot(x, y):
    return (Vector((x, y)) - WREN_XY).length > 0.9


for _ in range(420):   # grass in cracks and along parapet bases
    r_ = rnd.random()
    if r_ < 0.45:
        x, y = rnd.uniform(-10.8, 2.3), rnd.choice((5.55, -5.55)) + rnd.uniform(-0.15, 0.15)
    elif r_ < 0.7:
        x, y = 2.3 + rnd.uniform(-0.2, 0.15), rnd.uniform(-5.6, 5.6)
    else:
        x, y = rnd.uniform(-10.5, 2.2), rnd.uniform(-5.4, 5.4)
    if free_spot(x, y):
        grass_tuft(grass, (x, y, 0), h=(0.06, 0.28) if r_ < 0.7 else (0.04, 0.14))
for _ in range(70):     # rubble, thick near the break and corners
    if rnd.random() < 0.5:
        x, y = rnd.uniform(1.4, 2.4), rnd.uniform(1.2, 4.2)
    else:
        x, y = rnd.uniform(-10.5, 2.2), rnd.uniform(-5.4, 5.4)
    if free_spot(x, y):
        rubble(rub, (x, y, 0), rnd.uniform(0.04, 0.2))
# bushes in corners, on the hut, tank, parapets
for c, r, n in (((2.1, 5.3, 0.35), 0.6, 420), ((2.0, -5.2, 0.3), 0.5, 320), ((-10.4, 5.2, 0.4), 0.9, 600),
                ((-8.5, -2.5, 2.75), 0.9, 500), ((-9.4, -1.6, 2.7), 0.6, 300), ((-6.5, 3.2, 3.35), 0.8, 450),
                ((-1.0, 5.45, 0.95), 0.45, 220), ((-4.6, -5.45, 0.95), 0.5, 260), ((2.6, 3.9, 0.95), 0.32, 160),
                ((-3.4, -3.6, 1.05), 0.35, 150)):
    bush(near_leaves, c, r, n, (0.05, 0.1), core=cores)
# small tree growing out of a crack behind him
cyl("Tree_Trunk1", (-4.2, 2.6, 0.7), 0.07, 1.4, bark, rot=(0.15, -0.1, 0), v=7)
cyl("Tree_Trunk2", (-4.0, 2.75, 1.85), 0.05, 1.1, bark, rot=(0.35, 0.25, 0), v=7)
for c, r, n in (((-3.8, 3.0, 2.5), 0.8, 650), ((-4.3, 2.4, 2.1), 0.6, 380), ((-3.6, 3.4, 2.0), 0.5, 300)):
    bush(near_leaves, c, r, n, (0.06, 0.12), core=cores)
# vines over the parapets, down the front face of the building, off the tank and hut
for _ in range(40):
    y = rnd.uniform(-5.8, 5.8)
    if 1.6 < y < 3.8: continue
    vine(near_leaves, (2.76, y, 0.9), rnd.uniform(0.6, 6.0), out=Vector((1, 0, 0)))
for _ in range(16):
    vine(near_leaves, (rnd.uniform(-10.5, 2.0), 5.69, 0.9), rnd.uniform(0.2, 0.7), out=Vector((0, -1, 0)))
    vine(near_leaves, (rnd.uniform(-10.5, 2.0), -5.69, 0.9), rnd.uniform(0.2, 0.7), out=Vector((0, 1, 0)))
for _ in range(14):
    a = rnd.uniform(0, math.tau)
    vine(near_leaves, (-6.5 + math.cos(a) * 1.32, 3.2 + math.sin(a) * 1.32, 3.3), rnd.uniform(0.8, 2.6), out=Vector((math.cos(a), math.sin(a), 0)))
for _ in range(14):
    vine(near_leaves, (-6.98, rnd.uniform(-4.2, -0.8), 2.6), rnd.uniform(0.4, 2.0), out=Vector((1, 0, 0)))
near_leaves.build("Foliage_Near", leaf_mat)
grass.build("Grass", grass_mat)
rub.build("Rubble", wallc)
cores.build("Foliage_Cores", grass_mat)

# ================================================================= SEA
sea = bpy.data.materials.new("RR_Sea"); sea.use_nodes = True
k = N(sea); sb = sea.node_tree.nodes["Principled BSDF"]
sb.inputs["Roughness"].default_value = 0.35; sb.inputs["Specular IOR Level"].default_value = 0.06
stc = k.n("ShaderNodeTexCoord")
wnz = k.n("ShaderNodeTexNoise", Scale=1.5, Detail=8.0)
wmp = k.n("ShaderNodeMapping"); wmp.inputs["Scale"].default_value = (1.0, 4.0, 1.0)
k.l(stc.outputs["Object"], wmp.inputs["Vector"]); k.l(wmp.outputs["Vector"], wnz.inputs["Vector"])
bm_ = k.n("ShaderNodeBump", Strength=0.6); k.l(wnz.outputs["Fac"], bm_.inputs["Height"]); k.l(bm_.outputs["Normal"], sb.inputs["Normal"])
scol = k.ramp(wnz.outputs["Fac"], (0.012, 0.045, 0.05), (0.05, 0.11, 0.1), 0.35, 0.75)
crest = k.step(wnz.outputs["Fac"], 0.68, 0.74)
scol = k.mix(k.math("MULTIPLY", crest, 0.5), scol, (0.35, 0.38, 0.34))
alg = k.n("ShaderNodeTexNoise", Scale=0.04, Detail=4.0); k.l(stc.outputs["Object"], alg.inputs["Vector"])
scol = k.mix(k.math("MULTIPLY", k.step(alg.outputs["Fac"], 0.56, 0.62), 0.8), scol, (0.05, 0.08, 0.025))
k.l(scol, sb.inputs["Base Color"])
fogged(sea, (120.0, 900.0), 0.7)
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, SEA))
bpy.context.active_object.name = "Sea"; bpy.context.active_object.data.materials.append(sea)
# floating debris at the foot of the building
deb = MB()
for _ in range(30):
    x, y = rnd.uniform(3, 30), rnd.uniform(-20, 20)
    a = rnd.uniform(0, math.pi); L, W = rnd.uniform(0.6, 2.5), rnd.uniform(0.15, 0.4)
    u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    c0 = Vector((x, y, SEA + 0.03)); col = jit((0.12, 0.08, 0.05), 0.3)
    deb.face([c0 - u * L / 2 - v * W / 2, c0 + u * L / 2 - v * W / 2, c0 + u * L / 2 + v * W / 2, c0 - u * L / 2 + v * W / 2], [col] * 4)
deb.build("Debris_Float", grass_mat)

# ================================================================= DROWNED CITY: broken towers, overgrown
JAG = []


def cutter(name, w, d, h, depth):
    """A big box whose bottom face is subdivided and jittered: a jagged break line."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w * 1.6, d * 1.6, 60.0), verts=bm.verts)
    bot = [f for f in bm.faces if f.normal.z < -0.9]
    bmesh.ops.subdivide_edges(bm, edges=list({e for f in bot for e in f.edges}), cuts=5, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z < -29:
            v.co.z += rnd.uniform(-1, 1) * min(w, d) * 0.18
            v.co.x += rnd.uniform(-0.6, 0.6); v.co.y += rnd.uniform(-0.6, 0.6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(broken)
    return o


towers = []


def tower(name, x, y, w, d, h, tilt, mat, skeleton=False):
    t = box(name, (x, y, SEA - 20 + (h + 20) / 2), (w, d, h + 20), mat, rot=tilt)
    t.data.materials.append(broken)
    if rnd.random() < 0.8:   # broken top
        depth = rnd.uniform(3, min(18, h * 0.4))
        c = cutter(name + "_cut", w, d, h, depth)
        a = rnd.uniform(0.25, 0.6)
        c.matrix_world = t.matrix_world @ Matrix.Translation((0, 0, (h + 20) / 2 - depth + 30)) @ \
            Euler((rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(0, 3))).to_matrix().to_4x4()
        bo = t.modifiers.new("break", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = c
        bo.solver = "EXACT"; bo.material_mode = "TRANSFER"
        JAG.append((t, c))
    towers.append(t)
    return t


for i in range(140):
    ang = rnd.uniform(0, math.tau)
    if rnd.random() < 0.4:
        ang = rnd.uniform(-1.0, 1.0)
    dist = rnd.uniform(110 if abs(ang) < 1.1 else 85, 560)
    x, y = math.cos(ang) * dist, math.sin(ang) * dist
    tilt = (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), rnd.uniform(0, 3))
    if rnd.random() < 0.25:
        tilt = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), tilt[2])
    tower(f"Tower{i}", x, y, rnd.uniform(9, 26), rnd.uniform(9, 26), rnd.uniform(12, 95), tilt, tower_mats[i % 3])
# drowned low ruins just above the water (old rooftops), close in so the wide shot reads "drowned"
for i in range(34):
    ang = rnd.uniform(-1.3, 1.3) if rnd.random() < 0.7 else rnd.uniform(0, math.tau)
    dist = rnd.uniform(22, 200)
    x, y = math.cos(ang) * dist, math.sin(ang) * dist
    tower(f"Low{i}", x, y, rnd.uniform(5, 14), rnd.uniform(5, 14), rnd.uniform(0.6, 6),
          (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0, 3)), tower_mats[(i + 1) % 3])
for t, c in JAG:
    with bpy.context.temp_override(object=t, active_object=t, selected_objects=[t]):
        bpy.ops.object.modifier_apply(modifier="break")
    bpy.data.objects.remove(c)
print("TOWERS BROKEN", len(JAG))

# foliage on top of every broken tower / low ruin: raycast down onto the real broken surface
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
far = MB()
for t in towers:
    bb = [t.matrix_world @ Vector(v) for v in t.bound_box]
    zmax = max(v.z for v in bb)
    cx_ = sum(v.x for v in bb) / 8; cy_ = sum(v.y for v in bb) / 8
    span = max(t.dimensions.x, t.dimensions.y) * 0.45
    near = t.name.startswith("Low")
    for _ in range(rnd.randint(5, 10) if near else rnd.randint(3, 8)):
        o = Vector((cx_ + rnd.uniform(-span, span), cy_ + rnd.uniform(-span, span), zmax + 5))
        ok, loc, nrm, idx, ob, _ = sc.ray_cast(deps, o, Vector((0, 0, -1)))
        if ok and ob == t:
            r = rnd.uniform(1.0, 3.2) if not near else rnd.uniform(0.8, 2.6)
            bush(far, loc + Vector((0, 0, r * 0.15)), r, int(r * r * 22) + 20, (r * 0.22, r * 0.45), 0.7, core=far)
    # some trees on the low ruins
    if near and rnd.random() < 0.6:
        o = Vector((cx_, cy_, zmax + 5))
        ok, loc, *_ = sc.ray_cast(deps, o, Vector((0, 0, -1)))
        if ok:
            th = rnd.uniform(3, 7)
            for j in range(3):
                r = rnd.uniform(1.5, 2.6)
                bush(far, loc + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), th + rnd.uniform(-0.5, 1.2))), r, int(r * r * 30), (0.35, 0.8), 0.75, core=far)
            cyl(f"{t.name}_tree", loc + Vector((0, 0, th / 2)), 0.25, th, bark, v=6)
far.build("Foliage_Far", blob_mat)

# ================================================================= SKY + LIGHT
w = sc.world; w.use_nodes = True
wt = w.node_tree; wt.nodes.clear()
wo = wt.nodes.new("ShaderNodeOutputWorld"); bg = wt.nodes.new("ShaderNodeBackground")
tc = wt.nodes.new("ShaderNodeTexCoord"); sep = wt.nodes.new("ShaderNodeSeparateXYZ")
ramp = wt.nodes.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
el[0].position = 0.0; el[0].color = (0.8, 0.45, 0.25, 1)
el[1].position = 0.45; el[1].color = (0.06, 0.14, 0.2, 1)
el.new(0.12).color = (0.55, 0.36, 0.3, 1)
dot = wt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
dot.inputs[1].default_value = Vector((1, 0, 0.12)).normalized()
pw = wt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 24
add = wt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"
add.inputs[7].default_value = (2.2, 1.1, 0.45, 1)
wt.links.new(tc.outputs["Generated"], sep.inputs[0]); wt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
wt.links.new(tc.outputs["Generated"], dot.inputs[0]); wt.links.new(dot.outputs["Value"], pw.inputs[0])
wt.links.new(pw.outputs[0], add.inputs[0]); wt.links.new(ramp.outputs["Color"], add.inputs[6])
wt.links.new(add.outputs[2], bg.inputs["Color"]); wt.links.new(bg.outputs[0], wo.inputs[0])

sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.5; sun.color = (1.0, 0.7, 0.45); sun.angle = math.radians(2)
so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so)
so.rotation_euler = Euler((math.radians(80), 0, math.radians(90)))
sky = bpy.data.lights.new("SkyFill", "SUN"); sky.energy = 1.3; sky.color = (0.5, 0.7, 0.85); sky.use_shadow = False
ko = bpy.data.objects.new("SkyFill", sky); sc.collection.objects.link(ko)
ko.rotation_euler = Euler((math.radians(35), 0, math.radians(-120)))
rim = bpy.data.lights.new("Rim", "SUN"); rim.energy = 1.6; rim.color = (0.55, 0.75, 1.0); rim.use_shadow = False
ro = bpy.data.objects.new("Rim", rim); sc.collection.objects.link(ro)
ro.rotation_euler = Euler((math.radians(60), 0, math.radians(-60)))
rr_look.grade(sc, "ps2")

# ================================================================= WREN: placement, reading pose, open notebook
rig = bpy.data.objects["Wren_Rig"]
rig.location = (WREN_XY.x, WREN_XY.y, 0)
rig.rotation_euler = (0, 0, math.radians(90))
bpy.context.view_layer.update()
P = rig.pose.bones
W = lambda: rig.matrix_world


def wpos(bn, tail=False):
    pb = P[bn]; return rig.matrix_world @ (pb.tail if tail else pb.head)


def aim_world(bn, d):
    bpy.context.view_layer.update()
    pb = P[bn]; m = rig.matrix_world @ pb.matrix
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4())
    bpy.context.view_layer.update()


def palm_frame():
    """(wrist, finger dir, palm normal) in world space for the right hand, from the posed bones."""
    bpy.context.view_layer.update()
    wr = wpos("mixamorig:RightHand")
    mid = wpos("mixamorig:RightHandMiddle1")
    f = (mid - wr).normalized()
    across = (wpos("mixamorig:RightHandIndex1") - wpos("mixamorig:RightHandPinky1")).normalized()
    n = f.cross(across).normalized()
    # palm side = the side the thumb tip sits on
    if (wpos("mixamorig:RightHandThumb3", True) - wr).dot(n) < 0:
        n = -n
    return wr, f, n, mid


def orient_hand(f_t, n_t):
    """Rotate the hand bone so fingers point along f_t and the palm faces n_t (world)."""
    wr, f, n, _ = palm_frame()
    f_t = Vector(f_t).normalized(); n_t = (Vector(n_t) - f_t * Vector(n_t).dot(f_t)).normalized()
    A = Matrix((f, n, f.cross(n))).transposed()
    B = Matrix((f_t, n_t, f_t.cross(n_t))).transposed()
    R = B @ A.inverted()
    pb = P["mixamorig:RightHand"]; m = rig.matrix_world @ pb.matrix
    pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(m.translation) @ R.to_4x4() @ m.to_3x3().to_4x4())
    bpy.context.view_layer.update()


def curl(prefix, deg):
    """Curl a finger toward the palm; picks the rotation sign that moves the tip to the palm side."""
    _, _, n, _ = palm_frame()
    bones = [f"mixamorig:RightHand{prefix}{i}" for i in (1, 2, 3)]
    tip0 = wpos(bones[-1], True)
    sgn = 1
    P[bones[0]].rotation_mode = "XYZ"
    P[bones[0]].rotation_euler.x += math.radians(10); bpy.context.view_layer.update()
    if (wpos(bones[-1], True) - tip0).dot(n) < 0:
        sgn = -1
    P[bones[0]].rotation_euler.x -= math.radians(10)
    for b, k_ in zip(bones, (1.0, 1.2, 0.8)):
        P[b].rotation_mode = "XYZ"; P[b].rotation_euler.x += sgn * math.radians(deg * k_)
    bpy.context.view_layer.update()


ARM = ["mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:RightHand"]
for n_ in ARM:
    P[n_].rotation_mode = "XYZ"
rest_arm = {n_: tuple(P[n_].rotation_euler) for n_ in ARM}
eye = rig.matrix_world @ Vector(rig["eye_mid"])
aim_world("mixamorig:RightArm", (0.25, 0.08, -1.0))
aim_world("mixamorig:RightForeArm", (0.8, 0.5, 0.42))
wr = wpos("mixamorig:RightHand")
to_eye = (eye - wr).normalized()
orient_hand(f_t=(0.45, 0.85, 0.05), n_t=to_eye + Vector((0, 0, 0.6)))
read_arm = {n_: tuple(P[n_].rotation_euler) for n_ in ARM}
# fingers: gentle grip under the far cover, thumb lies over the near page
for fn, d in (("Index", 30), ("Middle", 34), ("Ring", 38), ("Pinky", 42)):
    curl(fn, d)

# ---- open notebook built in the palm frame
wr, f, n, mid = palm_frame()
side = f.cross(n).normalized()
ink_mat = bpy.data.materials.new("RR_NotebookPage"); ink_mat.use_nodes = True
k = N(ink_mat); pb_ = ink_mat.node_tree.nodes["Principled BSDF"]
uvn = k.n("ShaderNodeTexCoord")
wave = k.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y", Scale=9.0, Distortion=0.6)
k.l(uvn.outputs["UV"], wave.inputs["Vector"])
words = k.n("ShaderNodeTexNoise", Scale=28.0, Detail=1.0)
wmap = k.n("ShaderNodeMapping"); wmap.inputs["Scale"].default_value = (1.0, 0.15, 1.0)
k.l(uvn.outputs["UV"], wmap.inputs["Vector"]); k.l(wmap.outputs["Vector"], words.inputs["Vector"])
lines = k.math("MULTIPLY", k.step(wave.outputs["Fac"], 0.82, 0.92), k.step(words.outputs["Fac"], 0.42, 0.5))
pc = k.mix(lines, (0.72, 0.65, 0.5), (0.08, 0.07, 0.09))
k.l(pc, pb_.inputs["Base Color"]); pb_.inputs["Roughness"].default_value = 0.9
leather = ruin_mat("RR_NotebookLeather", (0.12, 0.06, 0.03), (0.22, 0.12, 0.06), scale=12, moss=0.0, cracks=False, fog=False)
PW, PH, open_deg = 0.10, 0.145, 14
nb_root = bpy.data.objects.new("Wren_NotebookOpen", None); sc.collection.objects.link(nb_root)
spine = wr + f * 0.095 + n * 0.024          # spine rests in the middle of the palm
nb_root.matrix_world = Matrix.Translation(spine) @ Matrix((side, f, n)).transposed().to_4x4()
for s_ in (-1, 1):
    a = math.radians(open_deg) * s_
    for nm, thick, z0, mat_, inset in (("Cover", 0.003, 0.0, leather, 1.0), ("Pages", 0.007, 0.005, ink_mat, 0.96)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.active_object; o.name = f"NB_{nm}{'L' if s_ < 0 else 'R'}"
        o.scale = (PW * inset, PH * inset, thick); bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(mat_)
        o.parent = nb_root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Euler((0, -a, 0)).to_matrix().to_4x4() @ Matrix.Translation((s_ * PW * inset / 2, 0, z0 + thick / 2))
mw = nb_root.matrix_world.copy()
nb_root.parent = rig; nb_root.parent_type = "BONE"; nb_root.parent_bone = "mixamorig:RightHand"
nb_root.matrix_world = mw
# thumb onto the near page
P["mixamorig:RightHandThumb1"].rotation_mode = "XYZ"

# ---- keyframes
def set_arm(pose, frame):
    for n_ in ARM:
        P[n_].rotation_euler = pose[n_]; P[n_].keyframe_insert("rotation_euler", frame=frame)


def key_rot(bn, frame, x=0.0, z=0.0, base=(0, 0, 0)):
    pb = P[bn]; pb.rotation_mode = "XYZ"
    pb.rotation_euler = (base[0] + math.radians(x), base[1], base[2] + math.radians(z))
    pb.keyframe_insert("rotation_euler", frame=frame)


H, Nk, S = "mixamorig:Head", "mixamorig:Neck", "mixamorig:Spine2"
base = {}
for n_ in (H, Nk, S):
    P[n_].rotation_mode = "XYZ"; base[n_] = tuple(P[n_].rotation_euler)
set_arm(read_arm, 1); set_arm(read_arm, 252); set_arm(rest_arm, 290); set_arm(rest_arm, 336)
for f_, hx, hz, nx in ((1, 18, 0, 8), (60, 20, -4, 9), (120, 17, 3, 8), (190, 19, 0, 9),
                       (228, 18, 0, 8), (262, -2, 4, 0), (300, -4, 6, -2), (336, -4, 6, -2)):
    key_rot(H, f_, x=hx, z=hz, base=base[H]); key_rot(Nk, f_, x=nx, base=base[Nk])
for f_ in range(1, 337, 36):
    key_rot(S, f_, base=base[S]); key_rot(S, f_ + 18, x=1.5, base=base[S])


# ================================================================= CAMERAS
def camera(name, keys, lens, frames):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 3000; cd.clip_start = 0.05
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    for f_, loc, tgt in keys:
        c.location = loc
        c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        c.keyframe_insert("location", frame=f_); c.keyframe_insert("rotation_euler", frame=f_)
    if frames:
        m = sc.timeline_markers.new(name, frame=frames[0]); m.camera = c
    return c


cx, cy, cz = WREN_XY.x, WREN_XY.y, eye.z
# 1 WIDE: higher, behind his right shoulder, through the broken parapet onto the drowned city
camera("Cam_Wide", [(1, (cx - 6.8, cy - 3.2, 2.9), (80, 14, -2)), (96, (cx - 5.4, cy - 2.5, 2.7), (80, 14, -2.5))], 24, (1, 96))
camera("Cam_Medium", [(97, (cx + 1.5, cy - 2.4, cz - 0.25), (cx - 0.2, cy + 0.5, cz - 0.35)),
                      (216, (cx + 1.1, cy - 2.2, cz - 0.2), (cx - 0.2, cy + 0.5, cz - 0.33))], 40, (97, 216))
camera("Cam_Close", [(217, (cx + 0.45, cy - 1.0, cz - 0.02), (cx - 0.05, cy + 0.3, cz - 0.02)),
                     (336, (cx + 0.35, cy - 0.72, cz), (cx - 0.05, cy + 0.3, cz))], 50, (217, 336))
sc.camera = bpy.data.objects["Cam_Wide"]

bpy.ops.wm.save_as_mainfile(filepath=OUT + "/rooftop_v2.blend")
print("SAVED SCENE")

if MODE == "hand":
    sc.timeline_markers.clear(); hw = palm_frame()[0]
    for i, (off) in enumerate(((0.35, -0.25, 0.25), (0.05, 0.4, 0.3), (-0.3, -0.1, 0.45))):
        c = camera(f"Cam_Hand{i}", [(100, tuple(hw + Vector(off)), tuple(hw + n * 0.03 + f * 0.06))], 50, None)
        sc.camera = c; sc.frame_set(100)
        sc.render.filepath = f"{OUT}/hand_{i}.png"; bpy.ops.render.render(write_still=True)
elif MODE == "still":
    for name, a, b in SHOTS:
        sc.frame_set((a + b) // 2)
        sc.render.filepath = f"{OUT}/v2_{name}.png"; bpy.ops.render.render(write_still=True)
        print("STILL", name)
elif MODE == "anim":
    sc.render.filepath = FR + "/f_"
    bpy.ops.render.render(animation=True)
    print("ANIM DONE")
