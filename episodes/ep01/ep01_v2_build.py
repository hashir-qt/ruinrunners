"""Episode 1 'Finders' (3-min test). Run on the rooftop set with Wren:
blender -b episodes/ep01/scene_test/rooftop_v2.blend --python episodes/ep01/ep01_build.py -- [build|still|anim]
Timeline comes from voices/ep01/lines.json (real line durations). Writes episodes/ep01/timeline.json.
"""
import bpy, sys, os, math, json, wave, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from bpy_extras import anim_utils

ROOT = r"D:/All Projects/Ruin-Runners"
sys.path += [ROOT + "/tools/look", ROOT + "/tools/anim"]
import rr_face
import rr_look

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = argv[0] if argv else "build"
EP = ROOT + "/episodes/ep01"
FR = EP + "/renders/frames_v2"; os.makedirs(FR, exist_ok=True)
FPS = 24
sc = bpy.context.scene
sc.render.fps = FPS
rnd = random.Random(1)

# ================================================================ TIMELINE
ALL = json.load(open(os.environ.get("RR_LINES", ROOT + "/voices/ep01/lines.json")))
STINGER = [L for L in ALL if L["n"] == 119]
lines = {L["n"]: L for L in ALL if L["n"] != 119}
ORDER = [L["n"] for L in ALL if L["n"] != 119]
NOVO = (31, 101)      # heard but no mouth: off screen / voice over
INTRO = 0.5
GAP = 0.35
GAP_AFTER = {101: 1.5, 2: 1.3, 7: 0.5, 10: 0.6, 14: 0.8, 18: 0.5, 23: 0.05, 24: 2.2, 25: 0.5, 107: 0.25, 109: 0.25,
             120: 0.6, 121: 0.8, 26: 0.6, 27: 2.6, 29: 0.4, 30: 1.4, 31: 2.2, 32: 0.9, 33: 0.5, 110: 0.5, 111: 0.8,
             112: 0.5, 113: 0.5, 114: 0.5, 35: 0.7, 36: 1.7, 115: 1.0, 116: 3.0, 117: 1.2, 118: 1.0}
t = INTRO
for n in ORDER:
    L = lines[n]
    L["t0"] = t; L["t1"] = t + L["dur"]
    t = L["t1"] + GAP_AFTER.get(n, GAP)
END_T = t
for L in STINGER:
    L["t0"] = END_T + 1.6; L["t1"] = L["t0"] + L["dur"]
F = lambda s: int(round(s * FPS)) + 1
sc.frame_start, sc.frame_end = 1, F(END_T)
print("EPISODE LENGTH", END_T, "frames", sc.frame_end)

# ================================================================ CLEANUP + CAST
for o in list(bpy.data.objects):
    if o.type == "CAMERA" or o.name.startswith("Cam_"):
        bpy.data.objects.remove(o)
sc.timeline_markers.clear()
wrig = bpy.data.objects["Wren_Rig"]
wrig.animation_data_clear()
# back to Wren's build posture (the test scene left the head pitched down)
for bn, deg in (("mixamorig:Head", -4), ("mixamorig:Neck", 6), ("mixamorig:Spine2", 3)):
    pb_ = wrig.pose.bones[bn]; pb_.rotation_mode = "XYZ"; pb_.rotation_euler = (math.radians(deg), 0, 0)


def append_char(key, title):
    path = f"{ROOT}/characters/{key}/{key}_master.blend"
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(title + "_")]
    for o in dst.objects:
        sc.collection.objects.link(o)
        if o.type == "MESH":
            dec = 0.35 if o.name == title + "_Body" else (1.0 if "Hair" in o.name else 0.3)
            rr_look.ps2ify_object(o, decimate=dec)
        if "Hair" in o.name:
            o.visible_shadow = False
    return bpy.data.objects[title + "_Rig"]


crig = append_char("cass", "Cass")
mrig = append_char("mara", "Mara")
RIG = {"W": wrig, "C": crig, "M": mrig}
for _t, _r in (("Wren", wrig), ("Cass", crig), ("Mara", mrig)):
    rr_face.add_blink_key(bpy.data.objects[_t + "_Body"], _r["eye_l"], _r["eye_r"])
TITLE = {"W": "Wren", "C": "Cass", "M": "Mara"}
POS = {"W": Vector((1.3, 0.4, 0)), "C": Vector((-0.45, 0.25, 0)), "M": Vector((1.45, 2.35, 0))}
for k, r in RIG.items():
    r.location = POS[k]

# props: stacked crates between Wren and Cass, the fragment
cr1, cr2 = bpy.data.objects["Roof_Crate"], bpy.data.objects["Roof_Crate2"]
cr1.location = (0.15, -0.35, 0.3); cr1.rotation_euler = (0, 0, 0.25)
cr2.location = (0.17, -0.33, 0.825); cr2.rotation_euler = (0, 0, -0.15)
fm = bpy.data.materials.new("RR_Fragment"); fm.use_nodes = True
k_ = fm.node_tree; b_ = k_.nodes["Principled BSDF"]
b_.inputs["Base Color"].default_value = (0.35, 0.3, 0.22, 1); b_.inputs["Metallic"].default_value = 0.8
b_.inputs["Roughness"].default_value = 0.35
b_.inputs["Emission Color"].default_value = (0.3, 0.75, 0.9, 1)
wv = k_.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 6
wv.inputs["Distortion"].default_value = 4
mr = k_.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.85; mr.inputs["From Max"].default_value = 0.95
mr.inputs["To Max"].default_value = 3.0
k_.links.new(wv.outputs["Fac"], mr.inputs["Value"]); k_.links.new(mr.outputs[0], b_.inputs["Emission Strength"])


def fragment(name):
    bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.045, depth=0.008)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(fm)
    return o


fragW, fragCrate, fragC = fragment("Frag_Wren"), fragment("Frag_Crate"), fragment("Frag_Cass")
FRAG_LIGHTS = {}
for _fo in (fragW, fragCrate, fragC):
    _ld = bpy.data.lights.new(_fo.name + "_Glow", "POINT"); _ld.energy = 9.0; _ld.color = (0.35, 0.85, 1.0)
    _ld.shadow_soft_size = 0.05; _ld.use_shadow = False
    _lo = bpy.data.objects.new(_fo.name + "_Glow", _ld); sc.collection.objects.link(_lo)
    _lo.parent = _fo; _lo.location = (0, 0, 0.06)
    FRAG_LIGHTS[_fo.name] = _lo
fragCrate.location = (0.17, -0.33, 1.06); fragCrate.rotation_euler = (0, 0, 0.4)

# warm bounce fill so faces turned away from the sun still read
fl = bpy.data.lights.new("FaceFill", "SUN"); fl.energy = 1.1; fl.color = (1.0, 0.75, 0.6); fl.use_shadow = False
flo = bpy.data.objects.new("FaceFill", fl); sc.collection.objects.link(flo)
flo.rotation_euler = Euler((math.radians(70), 0, math.radians(-90)))

# ================================================================ HELPERS
def yaw_to(d):
    return math.atan2(d.x, -d.y)


def eye(k, at=None):
    r = RIG[k]
    loc = POS[k]
    yaw = r.rotation_euler.z if at is None else at
    return loc + Matrix.Rotation(yaw, 3, "Z") @ Vector(r["eye_mid"])


def basis(yaw):
    f = Vector((math.sin(yaw), -math.cos(yaw), 0)); u = Vector((0, 0, 1)); rt = f.cross(u)
    return f, rt, u


def aim(rig, bn, d):
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bn]; m = rig.matrix_world @ pb.matrix
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4())
    bpy.context.view_layer.update()


def wpos(rig, bn, tail=False):
    pb = rig.pose.bones[bn]; return rig.matrix_world @ (pb.tail if tail else pb.head)


def palm(rig, side):
    bpy.context.view_layer.update()
    s = "mixamorig:" + side + "Hand"
    wr = wpos(rig, s); mid = wpos(rig, s + "Middle1")
    f = (mid - wr).normalized()
    across = (wpos(rig, s + "Index1") - wpos(rig, s + "Pinky1")).normalized()
    n = f.cross(across).normalized()
    if (wpos(rig, s + "Thumb3", True) - wr).dot(n) < 0:
        n = -n
    return wr, f, n


def orient_hand(rig, side, f_t, n_t):
    wr, f, n = palm(rig, side)
    f_t = Vector(f_t).normalized(); n_t = (Vector(n_t) - f_t * Vector(n_t).dot(f_t)).normalized()
    R = Matrix((f_t, n_t, f_t.cross(n_t))).transposed() @ Matrix((f, n, f.cross(n))).transposed().inverted()
    pb = rig.pose.bones[f"mixamorig:{side}Hand"]; m = rig.matrix_world @ pb.matrix
    pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(m.translation) @ R.to_4x4() @ m.to_3x3().to_4x4())
    bpy.context.view_layer.update()


# pose library: (Arm dir, ForeArm dir) in (forward, outward, up); outward is mirrored per side
POSES = {
    "rest":    ((0.03, 0.16, -1.0), (0.22, 0.06, -1.0)),
    "read":    ((0.25, -0.08, -1.0), (0.8, -0.5, 0.42)),
    "inspect": ((0.4, 0.12, -0.85), (0.7, -0.35, 0.6)),
    "show":    ((0.55, 0.1, -0.8), (1.0, 0.05, 0.25)),
    "write":   ((0.3, -0.02, -0.95), (0.75, -0.6, 0.35)),
    "gesture": ((0.3, 0.25, -0.9), (0.85, 0.35, 0.2)),
    "shrug":   ((0.1, 0.35, -0.9), (0.75, 0.55, 0.12)),
    "point":   ((0.85, 0.15, -0.3), (1.0, 0.1, 0.05)),
    "hip":     ((-0.1, 0.6, -0.75), (0.25, -0.8, -0.4)),
    "cross":   ((0.35, 0.15, -0.9), (0.4, -0.95, 0.12)),
    "cross2":  ((0.35, 0.15, -0.9), (0.4, -0.95, 0.2)),
    "wave":    ((0.2, 0.55, 0.55), (0.15, 0.2, 1.0)),
    "reach":   ((0.75, 0.25, -0.65), (0.8, 0.15, -0.55)),
    "chest":   ((0.25, 0.2, -0.95), (0.55, -0.8, 0.3)),
}
ARMB = lambda s: [f"mixamorig:{s}Arm", f"mixamorig:{s}ForeArm", f"mixamorig:{s}Hand"]
_pose_cache = {}


def pose_values(k, side, name, yaw):
    key = (k, side, name, round(yaw, 3))
    if key in _pose_cache:
        return _pose_cache[key]
    rig = RIG[k]
    rig.rotation_euler.z = yaw; bpy.context.view_layer.update()
    for b in ARMB(side):
        rig.pose.bones[b].rotation_mode = "XYZ"; rig.pose.bones[b].rotation_euler = (0, 0, 0)
    f, rt, u = basis(yaw)
    sx = 1 if side == "Right" else -1
    a, fa = POSES[name]
    aim(rig, f"mixamorig:{side}Arm", f * a[0] + rt * a[1] * sx + u * a[2])
    aim(rig, f"mixamorig:{side}ForeArm", f * fa[0] + rt * fa[1] * sx + u * fa[2])
    if name == "read" and side == "Right":
        wr = wpos(rig, "mixamorig:RightHand")
        to_eye = (eye(k, yaw) - wr).normalized()
        orient_hand(rig, "Right", f * 0.45 - rt * 0.85 + u * 0.05, to_eye + Vector((0, 0, 0.6)))
    vals = [tuple(rig.pose.bones[b].rotation_euler) for b in ARMB(side)]
    _pose_cache[key] = vals
    return vals


# head yaw/pitch calibration (which local axis turns the head left/right)
def calibrate(rig):
    rig.rotation_euler.z = 0; bpy.context.view_layer.update()
    pb = rig.pose.bones["mixamorig:Head"]; pb.rotation_mode = "XYZ"; base = tuple(pb.rotation_euler)
    fwd0 = Vector((0, -1, 0))
    m0 = (rig.matrix_world @ pb.matrix).to_3x3()
    local_f = m0.inverted() @ fwd0
    best = None
    for ax in (1, 2):
        e = list(base); e[ax] += 0.3; pb.rotation_euler = e; bpy.context.view_layer.update()
        fw = (rig.matrix_world @ pb.matrix).to_3x3() @ local_f
        dyaw = math.atan2(fw.x, -fw.y)
        if best is None or abs(dyaw) > abs(best[1]):
            best = (ax, dyaw)
    pb.rotation_euler = base; bpy.context.view_layer.update()
    return best[0], (1 if best[1] > 0 else -1)


# ================================================================ DIRECTION (per line)
# who speaks to whom, poses (R/L), shots. Shot = (kind, args, fraction of the line's slot)
D = {
    101: dict(to="frag", W=("read", "inspect"), shots=[("CITY", 0.42), ("EST", 0.58)]),
    106: dict(to="C", C=("rest", "rest"), shots=[("CU", "W", 1.0)]),
    107: dict(to="W", C=("shrug", "shrug"), shots=[("CU", "C", 1.0)]),
    108: dict(to="C", W=("rest", "gesture"), shots=[("OTS", "W", "C", 0.55), ("CU", "C", 0.45)]),
    109: dict(to="W", C=("gesture", "gesture"), W=("rest", "rest"), shots=[("MED", "C", 1.0)]),
    120: dict(to="C", C=("hip", "rest"), shots=[("CU", "W", 1.0)]),
    121: dict(to="C", M=("cross", "cross2"), shots=[("CU", "M", 1.0)]),
    110: dict(to="down", shots=[("CUP", "W", 1.0)]),
    111: dict(to="W", M=("rest", "rest"), shots=[("CU", "M", 1.0)]),
    112: dict(to="M", shots=[("OTS", "W", "M", 1.0)]),
    113: dict(to="W", M=("hip", "rest"), shots=[("CU", "M", 1.0)]),
    114: dict(to="M", W=("read", "rest"), shots=[("OTS", "W", "M", 0.5), ("CUP", "W", 0.5)]),
    115: dict(to="W", M=("rest", "rest"), shots=[("CUP", "M", 1.0)]),
    116: dict(to="down", shots=[("CU", "W", 0.3), ("BEAMWIDE", 0.7)]),
    117: dict(to="beam", shots=[("CUP", "M", 1.0)]),
    118: dict(to="beam", shots=[("BEAMREV", 0.55), ("BEAMWIDE", 0.45)]),
    1: dict(to="frag", W=("read", "inspect"), shots=[("READ", "W", 1.0)]),
    2: dict(to="down", shots=[("CU", "W", 1.0)]),
    3: dict(to="W", C=("wave", "rest"), W=("rest", "rest"), shots=[("CU", "W", 0.3), ("MED", "C", 0.7)], turn="W@cut"),
    4: dict(to="C", C=("hip", "rest"), shots=[("OTS", "W", "C", 1.0)]),
    5: dict(to="W", C=("gesture", "rest"), shots=[("OTS", "C", "W", 1.0)]),
    6: dict(to="C", shots=[("CU", "W", 1.0)]),
    7: dict(to="W", C=("shrug", "shrug"), shots=[("CU", "W", 1.0)]),
    8: dict(to="C", W=("rest", "show"), C=("rest", "rest"), shots=[("OTS", "W", "C", 0.45), ("MED", "W", 0.55)]),
    9: dict(to="W", shots=[("CU", "C", 1.0)]),
    10: dict(to="C", W=("rest", "rest"), shots=[("CUP", "W", 1.0)]),
    11: dict(to="W", shots=[("CU", "C", 1.0)]),
    12: dict(to="C", W=("rest", "gesture"), shots=[("TWO", 1.0)]),
    13: dict(to="W", C=("shrug", "gesture"), W=("rest", "rest"), shots=[("MED", "C", 0.6), ("CU", "W", 0.4)]),
    14: dict(to="C", C=("hip", "rest"), W=("rest", "gesture"), shots=[("OTS", "W", "C", 1.0)]),
    15: dict(to="W", W=("rest", "rest"), M=("cross", "cross2"), shots=[("TWO", 0.4), ("MED", "M", 0.6)], enter="M"),
    16: dict(to="M", C=("point", "rest"), shots=[("CU", "C", 1.0)]),
    17: dict(to="C", C=("hip", "rest"), shots=[("MED", "M", 1.0)]),
    18: dict(to="W", M=("gesture", "rest"), shots=[("OTS", "M", "W", 0.6), ("CU", "W", 0.4)]),
    19: dict(to="M", shots=[("CU", "W", 1.0)]),
    20: dict(to="M", C=("hip", "rest"), shots=[("CU", "C", 1.0)]),
    21: dict(to="C", M=("cross", "cross2"), shots=[("CU", "M", 1.0)]),
    22: dict(to="M", W=("rest", "gesture"), shots=[("OTS", "W", "M", 1.0)]),
    23: dict(to="W", M=("rest", "rest"), W=("rest", "rest"), shots=[("CUP", "M", 1.0)]),
    24: dict(to="down", shots=[("CUP", "W", 0.5), ("WIDE3", 0.5)]),
    25: dict(to="W", C=("chest", "rest"), shots=[("OTS", "C", "W", 0.5), ("CU", "C", 0.5)]),
    26: dict(to="down", shots=[("CU", "W", 1.0)], drop=True),
    27: dict(to="W", W=("read", "write"), C=("reach", "rest"), shots=[("TWO", 1.0)], take=True),
    28: dict(to="W", M=("rest", "rest"), shots=[("CU", "M", 1.0)]),
    29: dict(to="down", shots=[("CU", "W", 1.0)]),
    30: dict(to="W", M=("point", "rest"), shots=[("MED", "M", 1.0)]),
    31: dict(to="none", W=("read", "rest"), shots=[("CRATE", 0.45), ("CU", "W", 0.55)]),
    32: dict(to="sea", shots=[("CUP", "W", 1.0)]),
    33: dict(to="W", M=("cross", "cross2"), shots=[("MED", "M", 1.0)]),
    34: dict(to="M", shots=[("OTS", "W", "M", 1.0)]),
    35: dict(to="W", M=("rest", "rest"), shots=[("CU", "M", 1.0)]),
    36: dict(to="M", shots=[("CUP", "W", 1.0)]),
}

# presence + facing
CASS_IN = F(lines[3]["t0"] + 0.3 * lines[3]["dur"])
MARA_IN = F(lines[15]["t0"])
CASS_OUT = F(lines[27]["t1"] + 0.8)
WREN_TURN = CASS_IN
DROP = F(lines[26]["t1"] + 0.1)
TAKE = F(lines[27]["t0"] + 0.55 * lines[27]["dur"])
REACH0 = F(lines[27]["t0"] + 0.15 * lines[27]["dur"])
BEAM_DIR = (POS["W"] - POS["M"]); BEAM_DIR.z = 0; BEAM_DIR.normalize()
BEAM_POS = POS["W"] + BEAM_DIR * 1400
BEAM_F0 = F(lines[116]["t1"] + 0.7)
W_SEES = F(lines[118]["t0"])
DUSK0, DUSK1 = F(lines[27]["t1"]), F(lines[114]["t0"])


def present(k, f):
    if k == "C": return CASS_IN <= f < CASS_OUT
    if k == "M": return f >= MARA_IN
    return True


def face_target(k, f):
    others = [o for o in "WCM" if o != k and present(o, f)]
    if k == "W" and f < WREN_TURN:
        return None
    if k in ("W", "M") and f >= W_SEES:
        return BEAM_POS
    if not others:
        return None
    if len(others) == 1:
        return POS[others[0]]
    return (POS["W"] + POS["C"] + POS["M"]) / 3


FACING = {}
for k in "WCM":
    prev = None; keys = []
    for f in range(1, sc.frame_end + 1):
        tg = face_target(k, f)
        yaw = math.radians(90) if tg is None else yaw_to(tg - POS[k])
        if k == "M" and tg is None: yaw = yaw_to(Vector((0.5, 0.3, 0)) - POS["M"])
        if prev is None or abs(yaw - prev) > 1e-4:
            keys.append((f, yaw)); prev = yaw
    FACING[k] = keys


def yaw_at(k, f):
    y = FACING[k][0][1]
    for ff, yy in FACING[k]:
        if ff <= f: y = yy
    return y


# ================================================================ KEYFRAME UTIL
def fc_set(idb, path, index, frames, values, interp="BEZIER"):
    """Write a dense fcurve in one go."""
    idb.keyframe_insert(path, index=index, frame=frames[0]) if index >= 0 else idb.keyframe_insert(path, frame=frames[0])
    ad = idb.animation_data
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    fc = cb.fcurves.find(path, index=max(index, 0))
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(frames))
    fc.keyframe_points.foreach_set("co", [c for fv in zip(frames, values) for c in fv])
    for kp in fc.keyframe_points:
        kp.interpolation = interp
    fc.update()
    return fc


def key_hide(obs, events):
    """events: list of (frame, hidden)"""
    for o in obs:
        fr = [e[0] for e in events]; vals = [1.0 if e[1] else 0.0 for e in events]
        fc_set(o, "hide_render", -1, fr, vals, "CONSTANT")
        o.hide_viewport = False


def char_objs(k):
    T = TITLE[k]
    return [o for o in bpy.data.objects if o.name.startswith(T + "_") and o.type in ("MESH",)]


# ================================================================ BUILD ANIMATION
N = sc.frame_end
frames = list(range(1, N + 1))

# rig yaw (constant keys at cuts)
for k, r in RIG.items():
    fc_set(r, "rotation_euler", 2, [f for f, _ in FACING[k]], [y for _, y in FACING[k]], "CONSTANT")

# arm pose events
ev = {k: [(1, {"Right": "read" if k == "W" else "rest", "Left": "inspect" if k == "W" else ("cross" if k == "M" else "rest")})] for k in "WCM"}
for n in ORDER:
    d = D[n]; L = lines[n]
    for k in "WCM":
        if k in d:
            R_, L_ = d[k]
            f0 = F(L["t0"]) if not (n == 27 and k == "C") else REACH0
            ev[k].append((f0, {"Right": R_, "Left": L_ if not (k == "M" and R_ == "cross") else "cross2"}))
    if n == 27:
        ev["C"].append((TAKE + 10, {"Right": "rest", "Left": "rest"}))
    if n == 2:  # Wren lowers the notebook when Cass calls
        ev["W"].append((F(L["t1"] + 0.3), {"Right": "rest", "Left": "rest"}))
for k in "WCM":
    ev[k].sort(key=lambda e: e[0])
    rig = RIG[k]
    for side in ("Right", "Left"):
        chans = {(b, i): ([], []) for b in ARMB(side) for i in range(3)}
        cur = None
        for f0, poses in ev[k]:
            name = poses[side]
            vals = pose_values(k, side, name, yaw_at(k, f0))
            blend = 7 if f0 > 1 else 0
            for bi, b in enumerate(ARMB(side)):
                for i in range(3):
                    fr, vv = chans[(b, i)]
                    if cur is not None and f0 > 1:
                        fr.append(f0); vv.append(cur[bi][i])
                    fr.append(f0 + blend); vv.append(vals[bi][i])
            cur = vals
        for (b, i), (fr, vv) in chans.items():
            # drop duplicates in time
            pts = {}
            for a, v in zip(fr, vv): pts[a] = v
            ks = sorted(pts)
            fc_set(rig, f'pose.bones["{b}"].rotation_euler', i, ks, [pts[a] for a in ks])

# ---- lip sync from audio
def envelope(path):
    with wave.open(path) as w:
        sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels(); sw = w.getsampwidth()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype=np.int16 if sw == 2 else np.int32).astype(np.float32)
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    hop = sr // FPS
    rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)] or [0.0])
    p = np.percentile(rms, 92) + 1e-6
    return np.clip(rms / p, 0, 1) ** 0.8


talk = {k: np.zeros(N + 2) for k in "WCM"}
for n, L in lines.items():
    if n in (3, 15, 31) and False:
        pass
    who = L["who"][0]
    if n in NOVO:
        continue  # Cass shouting off screen: no mouth
    e = envelope(L["file"].replace("\\", "/"))
    f0 = F(L["t0"])
    for i, v in enumerate(e):
        if f0 + i < N: talk[who][f0 + i] = max(talk[who][f0 + i], v)
for k in "WCM":
    tk = talk[k]
    tk2 = tk.copy()
    for i in range(1, len(tk)): tk2[i] = max(tk[i], tk2[i - 1] * 0.55)   # quick close, no jitter
    vals = [float(min(0.75, tk2[f] * 0.75)) for f in frames]
    vals = [vals[i] if i % 2 == 0 else vals[i - 1] for i in range(len(vals))]   # on twos: era feel
    body = bpy.data.objects[TITLE[k] + "_Body"]
    fc_set(body.data.shape_keys, 'key_blocks["talk"].value', -1, frames, vals, "CONSTANT")

# ---- blinks
for k in "WCM":
    body = bpy.data.objects[TITLE[k] + "_Body"]
    fr_, vv_ = [1], [0.0]
    f = rnd.randint(20, 60)
    while f < N - 5:
        fr_ += [f, f + 2, f + 3, f + 4]; vv_ += [1.0, 1.0, 0.45, 0.0]
        f += rnd.randint(55, 130)
    fc_set(body.data.shape_keys, 'key_blocks["blink"].value', -1, fr_, vv_, "CONSTANT")

# ---- heads: look targets, eased, plus talking nods; breathing
def look_point(k, n):
    d = D[n]; L = lines[n]; spk = L["who"][0]
    if k == spk:
        to = d["to"]
        if to in "WCM" and len(to) == 1: return eye(to)
        if to == "frag": return eye("W") + basis(math.radians(90))[0] * 0.35 + Vector((0, 0, -0.35))
        if to == "down": return eye(k, yaw_at(k, F(L["t0"]))) + basis(yaw_at(k, F(L["t0"])))[0] * 0.6 + Vector((0, 0, -0.28))
        if to == "sea": return eye(k) + Vector((20, 3, 0.5))
        if to == "beam": return Vector((BEAM_POS.x, BEAM_POS.y, 260.0))
        return None
    # listeners look at the speaker (if present)
    if spk in RIG and present(spk, F(L["t0"])) and n != 31:
        return eye(spk)
    return None


for k in "WCM":
    rig = RIG[k]
    ax, sg = calibrate(rig)
    pb = rig.pose.bones["mixamorig:Head"]; nb = rig.pose.bones["mixamorig:Neck"]; sp = rig.pose.bones["mixamorig:Spine2"]
    for b in (pb, nb, sp): b.rotation_mode = "XYZ"
    hb, nbb, spb = tuple(pb.rotation_euler), tuple(nb.rotation_euler), tuple(sp.rotation_euler)
    tgt_yaw = np.zeros(N + 2); tgt_pitch = np.zeros(N + 2)
    cur_y, cur_p = 0.0, math.radians(10)
    events = []
    for n in ORDER:
        events.append((F(lines[n]["t0"]) - 4, look_point(k, n)))
    # special: Wren reads at start, looks up/out after the drop, looks at crate on 31
    ty, tp = 0.0, math.radians(16 if k == "W" else 2)
    ei = 0
    for f in frames:
        while ei < len(events) and events[ei][0] <= f:
            p = events[ei][1]
            if p is not None:
                yaw = yaw_at(k, f + 8); e_ = eye(k, yaw)
                d = p - e_
                ty = math.atan2(d.x, -d.y) - yaw
                ty = (ty + math.pi) % (2 * math.pi) - math.pi
                ty = max(-1.1, min(1.1, ty))
                tp = max(math.radians(-14), min(math.radians(20), -math.atan2(d.z, d.xy.length)))
            ei += 1
        if k == "W" and DROP <= f < F(lines[30]["t1"] + 0.5):
            ty, tp = 0.15, math.radians(20)      # writing in the notebook
        if k == "W" and F(lines[31]["t0"]) <= f < F(lines[31]["t0"] + 0.5 * lines[31]["dur"]):
            d = Vector((0.17, -0.33, 1.06)) - eye("W", yaw_at("W", f))
            ty = max(-1.1, min(1.1, ((math.atan2(d.x, -d.y) - yaw_at("W", f) + math.pi) % (2 * math.pi)) - math.pi)); tp = math.radians(12)
        # critically damped-ish follow
        cur_y += (ty - cur_y) * 0.18
        cur_p += (tp - cur_p) * 0.18
        tgt_yaw[f] = cur_y; tgt_pitch[f] = cur_p
    tk = talk[k]
    sm = np.convolve(tk, np.ones(5) / 5, mode="same")
    phase = rnd.uniform(0, 6)
    hx, hy, nx, ny, sx_ = [], [], [], [], []
    for f in frames:
        nod = math.radians(3.0) * sm[f] * math.sin(f * 0.45 + phase) + math.radians(1.5) * sm[f]
        idle = math.radians(1.2) * math.sin(f * 0.031 + phase)
        p = tgt_pitch[f] + nod; y = tgt_yaw[f] + idle
        hx.append(hb[0] + p * 0.6); nx.append(nbb[0] + p * 0.4)
        hy.append(y * 0.6 * sg); ny.append(y * 0.4 * sg)
        sx_.append(spb[0] + math.radians(1.3) * math.sin(f * 2 * math.pi / (3.6 * FPS) + phase))
    step = 2
    fs = frames[::step]
    fc_set(rig, 'pose.bones["mixamorig:Head"].rotation_euler', 0, fs, hx[::step])
    fc_set(rig, 'pose.bones["mixamorig:Neck"].rotation_euler', 0, fs, nx[::step])
    fc_set(rig, f'pose.bones["mixamorig:Head"].rotation_euler', ax, fs, [hb[ax] + v for v in hy[::step]])
    fc_set(rig, f'pose.bones["mixamorig:Neck"].rotation_euler', ax, fs, [nbb[ax] + v for v in ny[::step]])
    fc_set(rig, 'pose.bones["mixamorig:Spine2"].rotation_euler', 0, fs, sx_[::step])

# ---- presence + fragment handoff
key_hide(char_objs("C"), [(1, True), (CASS_IN, False), (CASS_OUT, True)])
key_hide(char_objs("M"), [(1, True), (MARA_IN, False)])
for fo, side, rig in ((fragW, "Left", wrig), (fragC, "Right", crig)):
    # park in the palm of the pose it is shown in
    yaw = yaw_at("W", F(lines[8]["t0"])) if fo is fragW else yaw_at("C", TAKE)
    k = "W" if fo is fragW else "C"
    rig.rotation_euler.z = yaw
    for b in ARMB(side):
        rig.pose.bones[b].rotation_euler = pose_values(k, side, "show" if fo is fragW else "reach", yaw)[ARMB(side).index(b)]
    bpy.context.view_layer.update()
    wr, f, n = palm(rig, side)
    fo.matrix_world = Matrix.Translation(wr + f * 0.075 + n * 0.02) @ Matrix((f.cross(n), f, n)).transposed().to_4x4()
    mw = fo.matrix_world.copy()
    fo.parent = rig; fo.parent_type = "BONE"; fo.parent_bone = f"mixamorig:{side}Hand"; fo.matrix_world = mw
key_hide([fragW, FRAG_LIGHTS["Frag_Wren"]], [(1, False), (DROP, True)])
key_hide([fragCrate, FRAG_LIGHTS["Frag_Crate"]], [(1, True), (DROP, False), (TAKE, True)])
key_hide([fragC, FRAG_LIGHTS["Frag_Cass"]], [(1, True), (TAKE, False), (CASS_OUT, True)])

# ================================================================ LOOK: golden hour -> dusk -> the beam
rr_look.GRADES["ep"] = dict(lift=(0.985, 1.0, 1.035), gamma=(1.0, 1.0, 1.0), gain=(1.1, 1.0, 0.9), sat=1.12, bloom=0.4, contrast=4)
ng = rr_look.grade(sc, "ep")
for nd in ng.nodes:
    if nd.bl_idname == "CompositorNodeGlare":
        nd.inputs["Threshold"].default_value = 0.85; nd.inputs["Size"].default_value = 0.75
sc.view_settings.exposure = 0.2
L_ = bpy.data.lights
L_["Sun"].color = (1.0, 0.7, 0.46)
dk = [DUSK0, DUSK1]
fc_set(L_["Sun"], "energy", -1, [1] + dk, [4.0, 4.0, 0.25])
fc_set(L_["SkyFill"], "energy", -1, [1] + dk, [1.3, 1.3, 1.5])
fc_set(L_["Rim"], "energy", -1, [1] + dk, [1.6, 1.6, 1.0])
fc_set(L_["FaceFill"], "energy", -1, [1] + dk, [1.1, 1.1, 0.5])
for i_, (a_, b_) in enumerate(zip((1.0, 0.75, 0.6), (0.45, 0.6, 1.0))):
    fc_set(L_["FaceFill"], "color", i_, [1] + dk, [a_, a_, b_])
wt_ = sc.world.node_tree
bg_ = [n_ for n_ in wt_.nodes if n_.type == "BACKGROUND"][0]
src_ = bg_.inputs["Color"].links[0].from_socket
dm = wt_.nodes.new("ShaderNodeMix"); dm.name = "DuskMix"; dm.data_type = "RGBA"
dm.inputs[7].default_value = (0.03, 0.055, 0.11, 1)
wt_.links.new(src_, dm.inputs[6]); wt_.links.new(dm.outputs[2], bg_.inputs["Color"])
fc_set(wt_, 'nodes["DuskMix"].inputs[0].default_value', -1, [1] + dk, [0.0, 0.0, 0.8])
DUSK_FOG = (0.07, 0.1, 0.17)
for m_ in bpy.data.materials:
    if not m_.use_nodes: continue
    for n_ in m_.node_tree.nodes:
        if n_.type == "EMISSION" and abs(n_.inputs[0].default_value[0] - 0.5) < 0.01 and abs(n_.inputs[0].default_value[2] - 0.33) < 0.01:
            for i_ in range(3):
                c0 = n_.inputs[0].default_value[i_]
                fc_set(m_.node_tree, f'nodes["{n_.name}"].inputs[0].default_value', i_, [1] + dk, [c0, c0, DUSK_FOG[i_]])
# the beam at the center of the Sunder
bm_ = bpy.data.materials.new("RR_Beam"); bm_.use_nodes = True
nt_ = bm_.node_tree; nt_.nodes.clear()
eo = nt_.nodes.new("ShaderNodeOutputMaterial"); ee = nt_.nodes.new("ShaderNodeEmission")
ee.inputs[0].default_value = (0.45, 0.9, 1.0, 1); ee.inputs[1].default_value = 60.0
nt_.links.new(ee.outputs[0], eo.inputs[0])
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=9.0, depth=1.0, location=(BEAM_POS.x, BEAM_POS.y, -9))
beam = bpy.context.active_object; beam.name = "Beam"; beam.data.materials.append(bm_)
for v_ in beam.data.vertices: v_.co.z += 0.5
beam.visible_shadow = False
fc_set(beam, "scale", 2, [1, BEAM_F0, BEAM_F0 + 40, BEAM_F0 + 300], [0.001, 0.001, 2600.0, 2600.0])
fc_set(beam, "scale", 0, [1, BEAM_F0, BEAM_F0 + 40, BEAM_F0 + 300], [0.2, 0.2, 1.0, 1.6])
fc_set(beam, "scale", 1, [1, BEAM_F0, BEAM_F0 + 40, BEAM_F0 + 300], [0.2, 0.2, 1.0, 1.6])
key_hide([beam], [(1, True), (BEAM_F0, False)])
bl = bpy.data.lights.new("BeamLight", "SUN"); bl.color = (0.4, 0.85, 1.0); bl.use_shadow = False
blo = bpy.data.objects.new("BeamLight", bl); sc.collection.objects.link(blo)
blo.rotation_euler = (Vector((-BEAM_DIR.x, -BEAM_DIR.y, -0.12))).to_track_quat("-Z", "Y").to_euler()
fc_set(bl, "energy", -1, [1, BEAM_F0, BEAM_F0 + 45, BEAM_F0 + 300], [0.0, 0.0, 2.2, 2.8])

# ================================================================ CAMERAS
SHOTLIST = []
SHAKE = [0.006]


def mkcam(name, keys, lens, f0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 3000; cd.clip_start = 0.03
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    prev_e = None
    for fr, loc, tg in keys:
        c.location = loc
        q_ = (Vector(tg) - Vector(loc)).to_track_quat("-Z", "Y")
        prev_e = q_.to_euler("XYZ", prev_e) if prev_e is not None else q_.to_euler("XYZ")
        c.rotation_euler = prev_e
        c.keyframe_insert("location", frame=fr); c.keyframe_insert("rotation_euler", frame=fr)
    m = sc.timeline_markers.new(name, frame=f0); m.camera = c
    ad = c.animation_data
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:      # handheld breathing
        if fc.data_path == "rotation_euler":
            md = fc.modifiers.new("NOISE"); md.scale = 22 + 6 * fc.array_index; md.strength = SHAKE[0]
            md.phase = rnd.uniform(0, 100); md.depth = 1
    return c


def side_vec(a, b, prefer=Vector((0, -1, 0))):
    d = (b - a); d.z = 0; d.normalize()
    s = d.cross(Vector((0, 0, 1)))
    return s if s.dot(prefer) > 0 else -s


def shot(spec, f0, f1, idx):
    kind = spec[0]; name = f"Cam_{idx:03d}_{kind}"
    SHOTLIST.append((f0, f1, kind, spec[1:-1]))
    dur = f1 - f0
    if kind == "EST":
        return mkcam(name, [(f0, (-5.5, -2.8, 2.9), (80, 14, -2)), (f1, (-4.2, -2.1, 2.7), (80, 14, -2.5))], 24, f0)
    if kind == "CITY":
        return mkcam(name, [(f0, (-9.0, -7.5, 7.5), (60, 30, -6)), (f1, (-7.5, -5.5, 6.2), (60, 26, -6))], 22, f0)
    if kind == "NOTE":
        sc.frame_set(f0 + 3); bpy.context.view_layer.update()
        nbp = bpy.data.objects["Wren_NotebookOpen"].matrix_world.translation.copy()
        fw = basis(yaw_at("W", f0 + 1))[0]; rt_ = basis(yaw_at("W", f0 + 1))[1]
        a = nbp - fw * 0.16 + rt_ * 0.1 + Vector((0, 0, 0.36)); b = nbp - fw * 0.13 + rt_ * 0.08 + Vector((0, 0, 0.3))
        return mkcam(name, [(f0, a, nbp), (f1, b, nbp)], 50, f0)
    if kind == "BEAMWIDE":
        mid = (POS["W"] + POS["M"]) / 2
        a = mid - BEAM_DIR * 6.0 + Vector((1.1, 0, 1.75)); b = mid - BEAM_DIR * 5.2 + Vector((1.0, 0, 1.7))
        tg = mid + BEAM_DIR * 40 + Vector((0, 0, 11))
        return mkcam(name, [(f0, a, tg), (f1, b, tg + Vector((0, 0, 2)))], 22, f0)
    if kind == "BEAMREV":
        e = eye("W", yaw_at("W", f0 + 1))
        a = e + BEAM_DIR * 1.25 + Vector((-0.3, 0, -0.12)); b = e + BEAM_DIR * 0.95 + Vector((-0.25, 0, -0.1))
        return mkcam(name, [(f0, a, e + Vector((0, 0, -0.03))), (f1, b, e + Vector((0, 0, -0.02)))], 55, f0)
    if kind == "READ":
        e = eye("W", math.radians(90))
        return mkcam(name, [(f0, e + Vector((1.2, -1.9, -0.25)), e + Vector((-0.1, 0.1, -0.35))),
                            (f1, e + Vector((0.95, -1.6, -0.22)), e + Vector((-0.1, 0.1, -0.33)))], 45, f0)
    if kind in ("CU", "CUP"):
        k = spec[1]; yaw = yaw_at(k, f0 + 1); e = eye(k, yaw)
        fw = basis(yaw)[0]
        Ln = CUR_LINE[0]; spk = lines[Ln]["who"][0]; tgt = D[Ln]["to"] if k == spk else spk
        if tgt in ("W", "C", "M") and tgt != k and present(tgt, f0 + 1):
            dl = POS[tgt] - POS[k]; dl.z = 0; dl.normalize()
            fw = (dl * 0.75 + fw * 0.25).normalized()
        others = [o for o in "WCM" if o != k and present(o, f0 + 1)]
        ref = POS[others[0]] if others else POS[k] + fw
        s = side_vec(POS[k], ref)
        d0, d1 = (0.95, 0.85) if kind == "CU" else (1.15, 0.7)
        lens = 70
        a = e + fw * d0 + s * 0.28 * d0 + Vector((0, 0, -0.02))
        b = e + fw * d1 + s * 0.28 * d1 + Vector((0, 0, -0.01))
        return mkcam(name, [(f0, a, e + Vector((0, 0, -0.04))), (f1, b, e + Vector((0, 0, -0.035)))], lens, f0)
    if kind == "MED":
        k = spec[1]; yaw = yaw_at(k, f0 + 1); e = eye(k, yaw); fw = basis(yaw)[0]
        s = side_vec(POS[k], POS[k] + fw, Vector((0, -1, 0)))
        a = e + fw * 2.3 + s * 0.6 + Vector((0, 0, -0.35)); b = e + fw * 2.0 + s * 0.5 + Vector((0, 0, -0.33))
        return mkcam(name, [(f0, a, e + Vector((0, 0, -0.45))), (f1, b, e + Vector((0, 0, -0.42)))], 40, f0)
    if kind == "OTS":
        spk, lis = spec[1], spec[2]
        es, el = eye(spk, yaw_at(spk, f0 + 1)), eye(lis, yaw_at(lis, f0 + 1))
        u = (es - el); u.z = 0; u.normalize()
        third = [o for o in "WCM" if o not in (spk, lis) and present(o, f0 + 1)]
        pref = (POS[spk] + POS[lis]) / 2 - POS[third[0]] if third else Vector((0, -1, 0))
        s = side_vec(el, es, pref)
        a = el - u * 0.8 + s * 0.55 + Vector((0, 0, 0.03)); b = el - u * 0.7 + s * 0.52 + Vector((0, 0, 0.03))
        return mkcam(name, [(f0, a, es + Vector((0, 0, -0.06))), (f1, b, es + Vector((0, 0, -0.05)))], 45, f0)
    if kind == "TWO":
        a_, b_ = eye("W", yaw_at("W", f0 + 1)), eye("C", yaw_at("C", f0 + 1))
        mid = (a_ + b_) / 2
        c0 = mid + Vector((-0.3, -3.4, -0.25)); c1 = mid + Vector((-0.2, -3.1, -0.25))
        return mkcam(name, [(f0, c0, mid + Vector((0, 0, -0.45))), (f1, c1, mid + Vector((0, 0, -0.45)))], 32, f0)
    if kind == "WIDE3":
        cen = (POS["W"] + POS["C"] + POS["M"]) / 3
        return mkcam(name, [(f0, cen + Vector((-6.5, -5.0, 3.2)), cen + Vector((0, 0, 0.8))),
                            (f1, cen + Vector((-6.9, -5.3, 3.4)), cen + Vector((0, 0, 0.8)))], 28, f0)
    if kind == "FRAG":
        p = wrig.matrix_world.translation  # placeholder; aim at the fragment's evaluated position later
        sc.frame_set(f0 + 2); bpy.context.view_layer.update()
        fp = fragW.matrix_world.translation.copy(); e = eye("W")
        tc = (POS["C"] - POS["W"]).normalized()
        a = fp + Vector((0, 0, 0.42)) + tc * 0.22 + Vector((0, -0.08, 0)); b = fp + Vector((0, 0, 0.34)) + tc * 0.18 + Vector((0, -0.06, 0))
        return mkcam(name, [(f0, a, fp), (f1, b, fp)], 45, f0)
    if kind == "CRATE":
        fp = Vector((0.17, -0.33, 1.06))
        return mkcam(name, [(f0, fp + Vector((0.9, -1.6, 0.45)), fp + Vector((-2.5, 0.6, 0.2))),
                            (f1, fp + Vector((0.85, -1.5, 0.42)), fp + Vector((-2.5, 0.6, 0.2)))], 30, f0)
    raise ValueError(kind)


CUR_LINE = [1]
idx = 0
order = ORDER
for i, n in enumerate(order):
    L = lines[n]
    s0 = F(L["t0"]) if i > 0 else 1
    s1 = (F(lines[order[i + 1]]["t0"]) if i + 1 < len(order) else N + 1)
    span = s1 - s0
    acc = s0
    CUR_LINE[0] = n
    for j, sp in enumerate(D[n]["shots"]):
        frac = sp[-1]
        e_ = s1 if j == len(D[n]["shots"]) - 1 else acc + int(round(span * frac))
        if n in (24, 27, 30) and j == len(D[n]["shots"]) - 1 and False:
            pass
        shot(sp, acc, e_, idx); idx += 1
        acc = e_
# Wren lifts his head after the long write (gap after 30 is inside shot of 30): fine.
sc.camera = bpy.data.objects[sorted([o.name for o in bpy.data.objects if o.name.startswith("Cam_000")])[0]]

json.dump({"fps": FPS, "end": END_T, "lines": [{k: v for k, v in L.items()} for L in list(lines.values()) + STINGER],
           "shots": SHOTLIST}, open(EP + "/timeline_v2.json", "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=EP + "/ep01_v2.blend")
print("SAVED EP", N, "frames,", len(SHOTLIST), "shots")

if MODE == "still":
    which = [int(x) for x in argv[1].split(",")] if len(argv) > 1 else [s[0] + (s[1] - s[0]) // 2 for s in SHOTLIST]
    for f in which:
        sc.frame_set(f)
        sc.render.filepath = f"{EP}/renders/v2still_{f:05d}.png"
        bpy.ops.render.render(write_still=True)
        print("STILL", f)
elif MODE == "anim":
    sc.render.use_overwrite = False; sc.render.use_placeholder = True
    sc.render.filepath = FR + "/f_"
    bpy.ops.render.render(animation=True)
    print("ANIM DONE")
