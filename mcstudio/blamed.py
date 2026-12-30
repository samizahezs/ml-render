"""They Blamed Herobrine / «تقصیر هیروبراین» - wordless Minecraft short, 56.0 s @ 30 fps, 1080x1920 (animatic 540x960).
Steve sets a house wall on fire, plants his flint & steel behind Herobrine (who put the fire out) and loots the house next door;
the golem beats Herobrine on the evidence; the baby villager who saw everything leads the golem to Steve.
Script /workspace/work/blamed/script_v1.md (v1.1 fixes), storyboard storyboard_v1.md (45 shots).
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 10 spp). PREVIEW=2 -> animatic res, only frames in blamed_frames.json (round robin).
PREVIEW=3 -> BVH clip audit.  World: 1 block = 1 m, +Y north, +X east, ground top z 0.
Village street runs WEST-EAST (y -3..3). North row (doors face south): F (x -14..-10), B chest house (x -8..-4, door -5),
A burning house (x -1..5, burning plank wall x 0..2 on its street face y 4). South row (doors face north): C the baby's house
(x -6..-2, window -4), D (x 3..7). East: the hill with Herobrine's wheat farm + pond. Rigs face -Y at yaw 0; yaw 90 faces +X.
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
START, END = (int(argv[0]) - 1, int(argv[1]) - 1) if len(argv) >= 2 else (0, 99999)
MODE = os.getenv("PREVIEW") or "0"
PREVIEW = MODE in ("1", "2")
random.seed(30)
sc = mc.fresh_scene()
sc.frame_start = 0
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

SHOT_LIST = [("hook", 33), ("smirk", 30), ("geo", 42), ("baby_win", 30), ("chest", 36), ("hill", 36), ("h_alarm", 30), ("h_run", 36),
             ("idea", 30), ("water", 42), ("hiss", 30), ("toss", 48), ("insert", 30), ("patrol", 30), ("scoop", 33), ("pickup", 36),
             ("g_stop", 30), ("g_pov", 48), ("understand", 30), ("charge_g", 30), ("fling1", 30), ("land1", 30), ("st_flinch", 30),
             ("wake", 36), ("h_rise", 36), ("fist_pov", 33), ("restraint", 45), ("blow2", 30), ("c_door", 30), ("head_shake", 45),
             ("lead", 36), ("caught", 33), ("punch", 30), ("b_out", 30), ("g_pov2", 39), ("fling2", 30), ("land2", 30), ("climax", 60),
             ("handback", 54), ("flee", 36), ("dawn", 30), ("return", 30), ("repair", 42), ("last_plank", 30), ("final", 135)]
CUTS = [0]
for _n, _d in SHOT_LIST:
    CUTS.append(CUTS[-1] + _d)
TOTAL = CUTS[-1]
SHOT_IX = {n: i for i, (n, _) in enumerate(SHOT_LIST)}
def S(n):
    return CUTS[SHOT_IX[n]]
def E(n):
    return CUTS[SHOT_IX[n] + 1] - 1
def shot_at(f):
    for i, (n, _) in enumerate(SHOT_LIST):
        if CUTS[i] <= f < CUTS[i + 1]:
            return n
    return SHOT_LIST[-1][0]
sc.frame_end = TOTAL - 1
END = min(END, TOTAL - 1)
EVENTS = []
# ================================================================== materials
def flat_mat(name, col, emission=0.0, alpha=1.0, rough=0.8):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*mc.srgb(col), 1); b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = (*mc.srgb(col), 1); b.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        out = nt.nodes["Material Output"]; tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        m["alpha_mix"] = mx.name
    return m

_tm = {}
def tex_mat(tex, alpha=True, emission=0.0, tint=None, vfrac=1.0, rough=0.85, key=None):
    """single texture (first frame of an animated strip via vfrac)."""
    k = key or (tex, alpha, emission, tint, vfrac, rough)
    if k in _tm:
        return _tm[k]
    m = bpy.data.materials.new(os.path.basename(tex)); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.35
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(tex); t.interpolation = "Closest"
    col = t.outputs["Color"]
    if tint:
        mt = N.new("ShaderNodeMixRGB"); mt.blend_type = "MULTIPLY"; mt.inputs[0].default_value = 1
        mt.inputs[2].default_value = (*mc.srgb(tint), 1); L.new(col, mt.inputs[1]); col = mt.outputs[0]
    L.new(col, b.inputs["Base Color"])
    if emission:
        L.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emission
    if alpha:
        L.new(t.outputs["Alpha"], b.inputs["Alpha"])
        try:
            m.blend_method = "HASHED"; m.shadow_method = "HASHED"
        except Exception:
            pass
    m["vfrac"] = vfrac
    _tm[k] = m
    return m

# ================================================================== block-model builder (Minecraft json-style elements)
# element: (from_px, to_px, faces) in MC model space (x east, y up, z south; 0..16 per block). faces: {name: (mat, uv|None)}
_DEF_UV = {
    "up": lambda a, b: (a[0], a[2], b[0], b[2]), "down": lambda a, b: (a[0], 16 - b[2], b[0], 16 - a[2]),
    "north": lambda a, b: (16 - b[0], 16 - b[1], 16 - a[0], 16 - a[1]), "south": lambda a, b: (a[0], 16 - b[1], b[0], 16 - a[1]),
    "west": lambda a, b: (a[2], 16 - b[1], b[2], 16 - a[1]), "east": lambda a, b: (16 - b[2], 16 - b[1], 16 - a[2], 16 - a[1]),
}
def _face_verts(fn, a, b):
    x1, y1, z1 = a; x2, y2, z2 = b
    X1, X2 = x1 / 16 - 0.5, x2 / 16 - 0.5
    Y1, Y2 = 0.5 - z2 / 16, 0.5 - z1 / 16          # MC z south -> Blender -Y; block centred on the cell
    Z1, Z2 = y1 / 16, y2 / 16
    return {
        "south": [(X1, Y1, Z1), (X2, Y1, Z1), (X2, Y1, Z2), (X1, Y1, Z2)],
        "north": [(X2, Y2, Z1), (X1, Y2, Z1), (X1, Y2, Z2), (X2, Y2, Z2)],
        "east": [(X2, Y1, Z1), (X2, Y2, Z1), (X2, Y2, Z2), (X2, Y1, Z2)],
        "west": [(X1, Y2, Z1), (X1, Y1, Z1), (X1, Y1, Z2), (X1, Y2, Z2)],
        "up": [(X1, Y1, Z2), (X2, Y1, Z2), (X2, Y2, Z2), (X1, Y2, Z2)],
        "down": [(X1, Y2, Z1), (X2, Y2, Z1), (X2, Y1, Z1), (X1, Y1, Z1)],
    }[fn]

class MB:
    """accumulates block-model elements into one mesh (many cells, many materials)."""
    def __init__(self, name):
        self.name = name; self.V = []; self.F = []; self.U = []; self.M = []; self.mats = []
    def add(self, cell, elements, rot=0, scale=1.0, dz=0.0):
        c, s_ = math.cos(R(rot)), math.sin(R(rot))
        for a, b, faces in elements:
            for fn, (mat, uv) in faces.items():
                if mat is None:
                    continue
                u0, v0, u1, v1 = uv if uv is not None else _DEF_UV[fn](a, b)
                vf = mat.get("vfrac", 1.0) if hasattr(mat, "get") else 1.0
                vs = _face_verts(fn, a, b)
                n = len(self.V)
                for (x, y, z) in vs:
                    x, y, z = x * scale, y * scale, z * scale
                    self.V.append((cell[0] + x * c - y * s_, cell[1] + x * s_ + y * c, cell[2] + z + dz))
                self.F.append([n, n + 1, n + 2, n + 3])
                uvs = [(u0, v1), (u1, v1), (u1, v0), (u0, v0)]
                self.U += [(u / 16, 1 - v / 16 * vf) for (u, v) in uvs]
                if mat not in self.mats:
                    self.mats.append(mat)
                self.M.append(self.mats.index(mat))
    def build(self, origin=None):
        V0 = V(origin) if origin is not None else V((0, 0, 0))
        me = bpy.data.meshes.new(self.name); me.from_pydata([tuple(V(q) - V0) for q in self.V], [], self.F); me.update()
        for m in self.mats:
            me.materials.append(m)
        uvl = me.uv_layers.new(name="UV")
        for i in range(len(me.loops)):
            uvl.data[i].uv = self.U[i]
        for i, p in enumerate(me.polygons):
            p.material_index = self.M[i]
        o = link(bpy.data.objects.new(self.name, me)); o.location = V0; o.rotation_mode = "XYZ"
        return o

def faces_all(mat, uvs=None, skip=()):
    uvs = uvs or {}
    return {f: (mat, uvs.get(f)) for f in ("up", "down", "north", "south", "east", "west") if f not in skip}

# ================================================================== blocks / voxel world
WET = 0.88                     # rain-wet roughness on outdoor blocks
BL = {
    "grass": {"top": "block/grass_block_top.png", "side": "block/grass_block_side.png", "bottom": "block/dirt.png", "tint_top": mc.GRASS_TINT},
    "dirt": {"all": "block/dirt.png"}, "stone": {"all": "block/stone.png"}, "gravel": {"all": "block/gravel.png"},
    "path": {"top": "block/dirt_path_top.png", "side": "block/dirt_path_side.png", "bottom": "block/dirt.png"},
    "cobble": {"all": "block/cobblestone.png"}, "mossy": {"all": "block/mossy_cobblestone.png"},
    "oak_planks": {"all": "block/oak_planks.png"}, "spruce_planks": {"all": "block/spruce_planks.png"},
    "dark_planks": {"all": "block/dark_oak_planks.png"},
    "oak_log": {"top": "block/oak_log_top.png", "side": "block/oak_log.png", "bottom": "block/oak_log_top.png"},
    "spruce_log": {"top": "block/spruce_log_top.png", "side": "block/spruce_log.png", "bottom": "block/spruce_log_top.png"},
    "oak_leaves": {"all": "block/oak_leaves.png", "tint": mc.LEAF_TINT, "alpha": True},
    "spruce_leaves": {"all": "block/spruce_leaves.png", "tint": (0.38, 0.6, 0.38), "alpha": True},
    "hay": {"top": "block/hay_block_top.png", "side": "block/hay_block_side.png", "bottom": "block/hay_block_top.png"},
    "bricks": {"all": "block/stone_bricks.png"}, "sand": {"all": "block/sand.png"},
}
TRANSPARENT = {"oak_leaves", "spruce_leaves"}
_vm = {}
def _bmat(bt, face):
    b = BL[bt]
    tex = b.get(face) or b.get("side" if face not in ("top", "bottom") else face) or b.get("all") or b.get("side")
    tint = b.get("tint_top") if face == "top" else b.get("tint")
    key = (tex, tint, bt in TRANSPARENT)
    if key not in _vm:
        _vm[key] = mc.material([tex], tint=tint, alpha=bt in TRANSPARENT, rough=WET)
    return _vm[key]

DIRS = {"top": (0, 0, 1), "bottom": (0, 0, -1), "front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0)}
QUADS = {
    "top": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], "bottom": [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)],
    "front": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], "back": [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)],
    "left": [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], "right": [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
}
def vox(cells, name, skip_outer=None):
    verts, faces, uvs, mats = [], [], [], []
    mi, ml = {}, []
    for (x, y, z), bt in cells.items():
        for f, (dx, dy, dz) in DIRS.items():
            nb = (x + dx, y + dy, z + dz)
            nbt = cells.get(nb)
            if nbt is not None and (nbt not in TRANSPARENT or nbt == bt):
                continue
            if nbt is None and skip_outer and skip_outer(nb):
                continue
            m = _bmat(bt, f)
            if m.name not in mi:
                mi[m.name] = len(ml); ml.append(m)
            n = len(verts)
            verts += [(x - 0.5 + a, y - 0.5 + b, z + c) for a, b, c in QUADS[f]]
            faces.append([n, n + 1, n + 2, n + 3]); mats.append(mi[m.name])
            uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in ml:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UV")
    for li in range(len(me.loops)):
        uvl.data[li].uv = uvs[li]
    for i, p in enumerate(me.polygons):
        p.material_index = mats[i]
    return link(bpy.data.objects.new(name, me))
# cross sprites (grass, flowers) batched per texture
def cross_batch(name, tex, pts, size=1.0, tint=None, emission=0.0):
    if not pts:
        return None
    m = mc.material([tex], tint=tint, alpha=True, emission=emission, rough=WET)
    Vv, F, U = [], [], []
    for (x, y, z) in pts:
        s = size
        for a in (45, 135):
            c, si = math.cos(R(a)) * s / 2, math.sin(R(a)) * s / 2
            n = len(Vv)
            Vv += [(x - c, y - si, z), (x + c, y + si, z), (x + c, y + si, z + s), (x - c, y - si, z + s)]
            F.append([n, n + 1, n + 2, n + 3]); U += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))
def plane(name, x0, y0, x1, y1, z, mat, uv_tile=1.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), ((x1 - x0) * uv_tile, 0), ((x1 - x0) * uv_tile, (y1 - y0) * uv_tile), (0, (y1 - y0) * uv_tile)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
SPRITES = []
def sprite(name, mat, size, vfrac=1.0, track=True):
    me = bpy.data.meshes.new(name)
    s = size / 2
    me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 1 - vfrac), (1, 1 - vfrac), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me))
    if track:
        SPRITES.append(o)
    return o

def hide(thing, frame, hidden):
    if isinstance(thing, mc.Rig):
        obs = [thing.root] + [p[0] for p in thing.parts.values()] + ATTACHED.get(thing.name, [])
    else:
        obs = [thing] + [c for c in thing.children if c.type != "LIGHT"]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)
ATTACHED = {}
def okey(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.keyframe_insert("scale", frame=f)
def lkey(lt, f, e):
    lt.data.energy = e; lt.data.keyframe_insert("energy", frame=f)

def face_variants(rig, skin, folder, variants):
    im0 = mc._img(skin); W0, H0 = im0.size; px0 = list(im0.pixels)
    mat = rig["head"].data.materials[0]
    nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
    socks = {}
    for vname, edits in variants.items():
        px = list(px0)
        for (x, y), col in edits:
            i = ((H0 - 1 - y) * W0 + x) * 4; px[i:i + 4] = [c / 255 for c in col] + [1.0]
        fn = f"{rig.name.lower()}_{vname}.png"
        im = bpy.data.images.new(fn, W0, H0, alpha=True); im.pixels = px
        im.filepath_raw = os.path.join(mc.TEX, folder, fn); im.file_format = "PNG"; im.save()
        base_out = [l for l in nt.links if l.to_socket == b.inputs["Base Color"]][0].from_socket
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = mc._img(f"{folder}/{fn}"); tn.interpolation = "Closest"
        mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[0].default_value = 0
        nt.links.new(base_out, mx.inputs[1]); nt.links.new(tn.outputs["Color"], mx.inputs[2])
        nt.links.new(mx.outputs[0], b.inputs["Base Color"])
        socks[vname] = mx.inputs[0]
    return socks
_SK = (0xAA, 0x72, 0x59); _SKD = (0x9B, 0x63, 0x49); _BR = (0x2B, 0x1E, 0x0D); _MO = (0x42, 0x1D, 0x0A); _LIP = (0x77, 0x42, 0x35)
_TEETH = (0xF4, 0xEC, 0xE2)
def _px_edits(rows):
    """rows: {y: "8 chars for x 8..15"}; codes: B brow, M mouth, T teeth, S skin, D dark skin, . keep."""
    cmap = {"B": _BR, "M": _MO, "T": _TEETH, "S": _SK, "D": _SKD}
    out = []
    for y, row in rows.items():
        for i, ch in enumerate(row):
            if ch in cmap:
                out.append(((8 + i, y), cmap[ch]))
    return out
def item_obj(name, tex, px_size=0.028, grip=None, tint=None):
    img = mc._img(tex)
    Wd, H = img.size
    pix = list(img.pixels)
    opaque = [(x, y) for y in range(H) for x in range(Wd) if pix[((H - 1 - y) * Wd + x) * 4 + 3] > 0.5]
    if grip is None:
        grip = (sum(q[0] for q in opaque) / max(1, len(opaque)), sum(q[1] for q in opaque) / max(1, len(opaque)))
    gx, gy = grip
    Vv, F, U = [], [], []
    s = px_size
    for (x, y) in opaque:
        x0 = (x - gx) * s; z0 = (gy - y - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(Vv); Vv += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc]); U += [((x + 0.5) / Wd, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.5, tint=tint))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o
def socket(rig, part, name, loc_px, rot):
    s = link(bpy.data.objects.new(name, None))
    s.parent = rig[part]; s.location = V(loc_px) * P; s.rotation_mode = "XYZ"; s.rotation_euler = [R(a) for a in rot]
    return s
def show_item(o, f0, f1):
    hide(o, f0, False); hide(o, f1 + 1, True)
_root = {}
ZLIFT = {"Herobrine": 0.018, "Entity303": 0.018}
def root(rig, f, loc=None, yaw=None, pitch=None, roll=None):
    st = _root.setdefault(rig.name, {"loc": V((0, 0, 0)), "yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    if loc is not None: st["loc"] = V(loc)
    if yaw is not None: st["yaw"] = yaw
    if pitch is not None: st["pitch"] = pitch
    if roll is not None: st["roll"] = roll
    rig.root.location = st["loc"] + V((0, 0, ZLIFT.get(rig.name, 0.0))); rig.root.keyframe_insert("location", frame=f)
    rig.root.rotation_euler = (R(st["pitch"]), R(st["roll"]), R(st["yaw"])); rig.root.keyframe_insert("rotation_euler", frame=f)
def where(rig):
    return V(_root[rig.name]["loc"])
def yaw_of(rig):
    return _root[rig.name]["yaw"]
def snap(rig, f, loc=None, yaw=None, pitch=0.0, roll=0.0):
    if rig.name in _root:
        root(rig, f - 1)
    root(rig, f, loc=loc, yaw=yaw, pitch=pitch, roll=roll)
def yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
def near(cur, tgt):
    while tgt - cur > 180: tgt -= 360
    while tgt - cur < -180: tgt += 360
    return tgt
def head_to(rig, b, hz=1.62, base_yaw=None, frm=None):
    p = (V(frm) if frm is not None else where(rig)) + V((0, 0, hz))
    d = V(b) - p
    yw = math.degrees(math.atan2(d.x, -d.y)) - (yaw_of(rig) if base_yaw is None else base_yaw)
    while yw > 180: yw -= 360
    while yw < -180: yw += 360
    pitch = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return pitch, max(-75, min(75, yw))
def rest(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts}
    kw.update(extra)
    rig.key(f, **kw)

def walk(rig, f0, f1, p0, p1, yaw=None, period=16, amp=32, bob=0.04, arms=True, lean=4, zf=None, head=None,
         ramp=True, arm_hold=None, arm_amp=0.85, sound=True):
    step = max(2, period // 4)
    if sound:
        for fs in range(f0 + period // 4, f1, max(2, period // 2)):
            t_ = (fs - f0) / max(1, f1 - f0)
            EVENTS.append((fs, "step", {"rig": rig.name, "y": round(p0[1] + (p1[1] - p0[1]) * t_, 2)}))
    frames = list(range(f0, f1, step)) + [f1]
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(rig) if rig.name in _root else 0, yaw_to(p0, p1))
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = 1.0
        if ramp and (f1 - f0) > period:
            k = max(0.0, min(1.0, t / 0.2, (1 - t) / 0.2))
        pos = p0.lerp(p1, t)
        ph = (f - f0) / period * 2 * math.pi
        base = zf(pos.x, pos.y) if zf else p0.z + (p1.z - p0.z) * t
        pos.z = base + abs(math.sin(ph)) * bob * k
        s = math.sin(ph) * amp * k
        if f == f1:
            s = 0.0; pos.z = base
        root(rig, f, loc=pos, yaw=yaw)
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0)}
        if "body" in rig.parts:
            kw["body"] = (lean, 0, 0)
        if head is not None:
            kw["head"] = head
        if arms and "arm_r" in rig.parts:
            ar = (-s * arm_amp, 0, 0)
            if arm_hold is not None:
                ar = (arm_hold[0] - s * 0.2, arm_hold[1], arm_hold[2])
            kw.update({"arm_r": ar, "arm_l": (s * arm_amp, 0, 0)})
        rig.key(f, **kw)

def quad_walk(rig, f0, f1, p0, p1, yaw=None, period=14, amp=30, head=None, bob=0.02):
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(rig) if rig.name in _root else 0, yaw_to(p0, p1))
    for fs in range(f0 + 3, f1, max(2, period // 2)):
        EVENTS.append((fs, "qstep", {"rig": rig.name}))
    for f in list(range(f0, f1, 2)) + [f1]:
        t = (f - f0) / max(1, f1 - f0)
        pos = p0.lerp(p1, t)
        ph = (f - f0) / period * 2 * math.pi
        s = 0.0 if f == f1 else math.sin(ph) * amp
        pos.z += 0 if f == f1 else abs(math.sin(ph)) * bob
        root(rig, f, loc=pos, yaw=yaw)
        kw = {"fr": (s, 0, 0), "hl": (s, 0, 0), "fl": (-s, 0, 0), "hr": (-s, 0, 0)}
        if head is not None:
            kw["head"] = head
        rig.key(f, **kw)

def hop(rig, f0, p0, p1, h=0.45, dur=10, arms=True):
    """anticipation crouch -> jump arc -> landing dip (players + villagers)."""
    p0, p1 = V(p0), V(p1)
    for k in range(0, dur + 1, 2):
        t = k / dur
        p = p0.lerp(p1, t); p.z = p0.z * (1 - t) + p1.z * t + 4 * h * t * (1 - t)
        root(rig, f0 + k, loc=p)
    root(rig, f0 - 3, loc=p0)                       # (v2) no root dip: it pushed the feet into the ground
    root(rig, f0 + dur + 2, loc=p1)
    root(rig, f0 + dur + 5, loc=p1)
    if "leg_r" in rig.parts:
        rig.key(f0 - 3, leg_r=(8, 0, 0), leg_l=(8, 0, 0))
        rig.key(f0 + 2, leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
        rig.key(f0 + dur, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    else:
        rig.key(f0 - 3, fl=(10, 0, 0), fr=(10, 0, 0), hl=(10, 0, 0), hr=(10, 0, 0))
        rig.key(f0 + 2, fl=(-40, 0, 0), fr=(-40, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))
        rig.key(f0 + dur, fl=(0, 0, 0), fr=(0, 0, 0), hl=(0, 0, 0), hr=(0, 0, 0))
    EVENTS.append((f0 + dur, "land", {"rig": rig.name}))

def clear_after(rig, a, b):
    ad = rig.root.animation_data
    if not (ad and ad.action):
        return
    for fc in ad.action.fcurves:
        if fc.data_path in ("location", "rotation_euler"):
            for k in [k for k in fc.keyframe_points if a < k.co.x <= b][::-1]:
                fc.keyframe_points.remove(k)

# ================================================================== particles
def box(name, size, mat, loc, origin_bottom=True):
    sx, sy, sz = size
    z0 = 0 if origin_bottom else -sz / 2
    vs = [(-sx / 2, -sy / 2, z0), (sx / 2, -sy / 2, z0), (sx / 2, sy / 2, z0), (-sx / 2, sy / 2, z0),
          (-sx / 2, -sy / 2, z0 + sz), (sx / 2, -sy / 2, z0 + sz), (sx / 2, sy / 2, z0 + sz), (-sx / 2, sy / 2, z0 + sz)]
    fs = [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_mode = "XYZ"
    return o
def cut_after(f):
    return min([c for c in CUTS if c > f] or [TOTAL])
def sprite_path(o, keys):
    for f, loc, s in keys:
        o.location = loc; o.scale = (s,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
def burst(frame, origin, n, mat, spread=1.0, up=2.5, size=0.09, life=24, gravity=9.0, floor=0.0, seed=None):
    rnd = random.Random(seed if seed is not None else frame)
    nxt = cut_after(frame) - 1
    for i in range(n):
        o = box("p", (1, 1, 1), mat, (0, 0, 0), origin_bottom=False)
        s = size * (0.6 + rnd.random() * 0.8)
        vel = V((rnd.uniform(-1, 1) * spread, rnd.uniform(-1, 1) * spread, rnd.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        last = frame
        for k in range(0, life + 1, 2):
            if frame + k >= nxt:
                break
            tt = k / 30
            o.location = V(origin) + vel * tt + V((0, 0, -gravity * tt * tt / 2))
            o.location.z = max(o.location.z, floor + s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.7),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
            last = frame + k
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=min(nxt, last + 1))
SMOKE_MATS = [tex_mat(f"particle/big_smoke_{i}.png", alpha=True, emission=0.25, key=f"smoke{i}") for i in (0, 3, 6, 9)]
def smoke(f, pos, n=4, size=0.16):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Smoke", SMOKE_MATS[q % 4], size)
        p0 = V(pos) + V((random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), 0.0))
        f0 = f + q * 2
        keys = [(f0 - 1, p0, 0.0), (f0, p0, 0.6), (f0 + 10, p0 + V((0.03, 0, 0.3)), 1.0), (f0 + 22, p0 + V((0.06, 0, 0.6)), 0.0)]
        keys = [k for k in keys if k[0] <= nxt]
        if keys and keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
SPARK_MAT = flat_mat("Spark", (1.0, 0.85, 0.45), emission=14.0)
def sparks(f, pos, n=8):
    burst(f, pos, n, SPARK_MAT, spread=0.5, up=0.9, size=0.025, life=8, gravity=4.0, floor=1.0)
CRUMB_MAT = mc.material(["block/cake_side.png"])
DRINK_MAT = flat_mat("Drink", (0.55, 0.58, 0.78), emission=1.2)
EFFECT_MATS = [tex_mat(f"particle/effect_{i}.png", alpha=True, emission=2.0, tint=(0.85, 0.88, 0.95), key=f"eff{i}") for i in range(0, 8, 2)]
def swirl(f, center, n=14, dur=26, r=0.45, h=2.0, size=0.16):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Swirl", EFFECT_MATS[q % 4], size)
        a0 = q / n * 6.28; f0 = f + (q % 7) * 2
        keys = [(f0 - 1, V(center), 0.0)]
        for k in range(0, dur + 1, 3):
            t = k / dur
            a = a0 + t * 4.0
            keys.append((f0 + k, V(center) + V((math.cos(a) * r, math.sin(a) * r, 0.2 + t * h)), 1.0 - t * 0.6))
        keys.append((f0 + dur + 1, keys[-1][1], 0.0))
        keys = [k for k in keys if k[0] <= nxt]
        if keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)

# ================================================================== WORLD: west-east village street, east hill with Herobrine's farm
def hnoise(i, j, s=0):
    return (math.sin(i * 12.9898 + j * 78.233 + s * 37.719) * 43758.5453) % 1.0
BL["farmland"] = {"top": "block/farmland_moist.png", "side": "block/dirt.png", "bottom": "block/dirt.png"}
BL["barrel"] = {"top": "block/barrel_top.png", "side": "block/barrel_side.png", "bottom": "block/barrel_bottom.png"}
W = {}
ST_X = (-30, 11)
ST_Y = (-3, 3)
def in_street(i, j):
    return ST_X[0] <= i <= ST_X[1] and ST_Y[0] <= j <= ST_Y[1]
def hill_h(i, j):
    """east hill: terraces rising toward +x (1 block per step), plateau z 5 for x >= 16."""
    if i < 12:
        return 0
    return max(0, min(5, i - 11, 15 - abs(j)))
for i in range(-40, 41):
    for j in range(-30, 31):
        W[(i, j, -1)] = ("path" if hnoise(i, j, 9) < 0.55 else "gravel") if in_street(i, j) else "grass"
        W[(i, j, -2)] = "dirt"
        h = hill_h(i, j)
        for k in range(h):
            W[(i, j, k)] = "grass" if k == h - 1 else "dirt"
DOORS = {}
WINDOWS = {}
HOUSE_YAW = {}
HOUSE_O = {}
HOUSE_W = {}
HOUSE_D = {}
WALL_SKIP = set()           # wall cells kept OUT of the world mesh (A's burnable planks are their own objects)
def _tr(O, yaw, lx, ly):
    c, s = round(math.cos(R(yaw))), round(math.sin(R(yaw)))
    return (O[0] + lx * c - ly * s, O[1] + lx * s + ly * c)
def house(name, O, yaw, w=5, depth=6, h=4, wall="oak_planks", door_lx=0, win_lx=(), lamp=True):
    """w wide x depth deep house in local coords (x -hw..hw, y -(depth-1)..0); front wall = local y 0 (faces local +Y);
    door at local (door_lx, 0); windows (1 block, z 1) at local x in win_lx."""
    hw = w // 2
    HOUSE_YAW[name] = yaw; HOUSE_O[name] = O; HOUSE_W[name] = w; HOUSE_D[name] = depth
    for lx in range(-hw, hw + 1):
        for ly in range(-(depth - 1), 1):
            edge = lx in (-hw, hw) or ly in (-(depth - 1), 0)
            corner = lx in (-hw, hw) and ly in (-(depth - 1), 0)
            x, y = _tr(O, yaw, lx, ly)
            for z in range(0, h):
                if edge:
                    W[(x, y, z)] = "oak_log" if corner else ("cobble" if z == 0 else wall)
                else:
                    W.pop((x, y, z), None)
            W[(x, y, -1)] = "spruce_planks"
    for s_ in range(0, 3):
        for lx in range(-hw - 1, hw + 2):
            for ly in range(-depth + s_, 2 - s_):
                x, y = _tr(O, yaw, lx, ly)
                W[(x, y, h + s_)] = "spruce_planks" if s_ < 2 else "dark_planks"
    for lx in range(-hw - 1, hw + 2):
        for ly in range(-depth + 3, -1):
            x, y = _tr(O, yaw, lx, ly)
            W[(x, y, h + 3)] = "dark_planks"
    dx, dy = _tr(O, yaw, door_lx, 0)
    W.pop((dx, dy, 0), None); W.pop((dx, dy, 1), None)
    hx, hy = _tr(O, yaw, door_lx - 0.5, 0.5)
    nx, ny = _tr((0, 0), yaw, 0, 1)
    DOORS[name] = {"hinge": (hx, hy), "yaw": yaw, "cell": (dx, dy), "n": (nx, ny)}
    for wx in win_lx:
        x, y = _tr(O, yaw, wx, 0)
        W.pop((x, y, 1), None)
        WINDOWS[f"{name}_{wx}"] = {"cell": (x, y), "yaw": yaw, "O": O, "lx": wx}
# north row: doors face SOUTH (yaw 180: local +Y = world -Y)
house("F", (-12, 4), 180, w=5, door_lx=0, win_lx=(-1, 1))
house("B", (-6, 4), 180, w=5, door_lx=-1, win_lx=(1,))          # chest house: door x -5, window x -7
house("A", (2, 4), 180, w=7, door_lx=-2, win_lx=())             # burning house: door x 4; plank wall x 0..2 is the fire's
# south row: doors face NORTH (yaw 0)
house("C", (-4, -4), 0, w=5, door_lx=1, win_lx=(0,))            # the baby's: door x -3, window x -4 (faces B's door + A's wall)
house("D", (5, -4), 0, w=5, door_lx=0, win_lx=(-1, 1))
house("G", (-16, -4), 0, w=5, door_lx=0, win_lx=(-1, 1))
# A's burnable street-face planks: (x, 4, z), x 0..2, z 1..3. Burnt HOLES = these cells removed (MC fire destroys planks)
A_WALL = [(x, 4, z) for x in (0, 1, 2) for z in (1, 2, 3)]
HOLES = [(1, 4, 1), (0, 4, 2), (2, 4, 2), (1, 4, 3)]             # (1,4,1) = the hook plank (hip height), the LAST one patched
for c_ in HOLES:
    WALL_SKIP.add(c_)
# Herobrine's farm on the hill plateau: farmland + wheat (stage 7) around a 2-cell pond (hydration)
FARM = [(x, y) for x in range(18, 22) for y in range(-3, 1)]
POND = [(19, 1), (20, 1)]
for (x, y) in FARM:
    W[(x, y, 4)] = "farmland"
for (x, y) in POND:
    W.pop((x, y, 4), None)
# trees: away from the street and every camera line
TREES = [(-20, 10, 6), (-26, -9, 5), (-9, 13, 6), (2, 13, 5), (11, 11, 6), (12, -10, 5), (-22, 3, 0), (-2, -13, 6), (9, -12, 5),
         (25, 8, 6), (24, -9, 5), (-30, 12, 6), (16, 13, 5)]
TREES = [t for t in TREES if t[2] > 0]
def tree(x, y, z=0, h=5):
    for k in range(h):
        W[(x, y, z + k)] = "oak_log"
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            for dz in range(h - 2, h + 1):
                if (abs(dx) + abs(dy) < 4 and (dx, dy) != (0, 0)) or (dz == h and abs(dx) + abs(dy) < 3):
                    if dz < h or abs(dx) + abs(dy) <= 1:
                        W.setdefault((x + dx, y + dy, z + dz), "oak_leaves")
    W[(x, y, z + h + 1)] = "oak_leaves"
for (tx, ty, th) in TREES:
    tree(tx, ty, hill_h(tx, ty), th)
def w_outer(nb):
    return nb[2] < -2 or abs(nb[0]) > 40 or abs(nb[1]) > 30
world = vox({k: v for k, v in W.items() if k not in WALL_SKIP}, "World", skip_outer=w_outer)
# the hole planks: one object each (hide = burnt away, show = patched)
M_PLANK = mc.material(["block/oak_planks.png"], rough=0.85)
PLANK_OB = {}
for c_ in HOLES:
    _mp = MB(f"Plank_{c_[0]}_{c_[2]}")
    _mp.add((c_[0], c_[1], c_[2]), [((0, 0, 0), (16, 16, 16), faces_all(M_PLANK))])
    PLANK_OB[c_] = _mp.build()
W.update({c_: "oak_planks" for c_ in HOLES})       # logical world (audits) keeps them; per-frame state is in PLANK_OB
def solid_at(x, y, z):
    return W.get((int(round(x)), int(round(y)), int(math.floor(z)))) not in (None, "oak_leaves")
def ground_z(x, y):
    return float(hill_h(int(round(x)), int(round(y))))

def busy(i, j):
    return in_street(i, j) or W.get((i, j, hill_h(i, j) - 1)) not in ("grass",) or (i, j, hill_h(i, j)) in W or (17 <= i <= 22 and -4 <= j <= 2)
GRASS_PTS, FLOWERS = [], {"poppy": [], "dandelion": [], "cornflower": [], "oxeye_daisy": [], "azure_bluet": []}
for i in range(-36, 36):
    for j in range(-26, 26):
        if busy(i, j):
            continue
        r = hnoise(i, j, 3); z_ = float(hill_h(i, j))
        if r < 0.28:
            GRASS_PTS.append((i + hnoise(i, j, 4) * 0.4 - 0.2, j + hnoise(i, j, 5) * 0.4 - 0.2, z_))
        elif r < 0.31:
            FLOWERS[list(FLOWERS)[int(hnoise(i, j, 6) * 5)]].append((i, j, z_))
cross_batch("Grass", "block/short_grass.png", GRASS_PTS, 1.0, tint=mc.GRASS_TINT)
for k, pts in FLOWERS.items():
    cross_batch("Flower_" + k, f"block/{k}.png", pts, 1.0)
# wheat: MC crop model = 4 planes in a # pattern (4 px in from each edge)
def crop_batch(name, tex, cells, z):
    m = mc.material([tex], alpha=True, rough=0.9)
    Vv, F, U = [], [], []
    for (x, y) in cells:
        for k_ in (4, 12):
            o = k_ / 16 - 0.5
            for a, b in (((x - 0.5, y + o), (x + 0.5, y + o)), ((x + o, y - 0.5), (x + o, y + 0.5))):
                n = len(Vv)
                Vv += [(a[0], a[1], z - 1 / 16), (b[0], b[1], z - 1 / 16), (b[0], b[1], z + 15 / 16), (a[0], a[1], z + 15 / 16)]
                F.append([n, n + 1, n + 2, n + 3]); U += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))
crop_batch("Wheat", "block/wheat_stage7.png", FARM, 5.0 - 1 / 16)

def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

# ---- water (MC still/flow texture, tinted plains water 0x3F76E4, translucent + glossy)
def water_mat(name, tex="block/water_still.png", alpha=0.72, emission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(tex); t.interpolation = "Closest"
    mp = N.new("ShaderNodeMapping"); tc = N.new("ShaderNodeTexCoord")
    mp.inputs["Scale"].default_value = (1.0, 1.0 / 32.0, 1.0)
    L.new(tc.outputs["UV"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], t.inputs["Vector"])
    mt = N.new("ShaderNodeMixRGB"); mt.blend_type = "MULTIPLY"; mt.inputs[0].default_value = 1
    mt.inputs[2].default_value = (*mc.srgb((0.25, 0.46, 0.89)), 1)
    L.new(t.outputs["Color"], mt.inputs[1]); L.new(mt.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.12
    if emission:
        L.new(mt.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emission
    b.inputs["Alpha"].default_value = alpha
    try:
        m.blend_method = "HASHED"; m.shadow_method = "NONE"
    except Exception:
        pass
    m["map"] = mp.name
    return m
M_WATER = water_mat("Water", alpha=0.85, emission=0.45)
M_WATER_FLOW = water_mat("WaterFlow", "block/water_flow.png", alpha=0.85, emission=0.45)
def anim_tex(mat, frames, every=2, total=None):
    """step the texture strip (UV offset, constant keys) through its frames over the whole film."""
    mp = mat.node_tree.nodes[mat["map"]]
    tot = total or TOTAL
    for f_ in range(0, tot + 1, every):
        k = (f_ // every) % frames
        mp.inputs["Location"].default_value = (0.0, k / frames, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f_)
    ANIM_MATS.append(mat)
ANIM_MATS = []
anim_tex(M_WATER, 32, every=2)
anim_tex(M_WATER_FLOW, 32, every=1)
POND_OB = []
for (x, y) in POND:
    _pw = MB(f"Pond_{x}_{y}")
    _pw.add((x, y, 4), [((0, 0, 0), (16, 14, 16), {"up": (M_WATER, None)})])
    POND_OB.append(_pw.build())

# ---- doors (2-block oak door, hinge on the local west edge, at the outer face); open swings OUT (+100 local)
M_DOOR_B = tex_mat("block/oak_door_bottom.png", alpha=True, rough=0.6); M_DOOR_T = tex_mat("block/oak_door_top.png", alpha=True, rough=0.6)
DOOR_OB = {}
for name, d in DOORS.items():
    hinge = link(bpy.data.objects.new("Door_" + name, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (d["hinge"][0], d["hinge"][1], 0.0)
    md = MB("DoorMesh_" + name)
    for k, mt in ((0, M_DOOR_B), (1, M_DOOR_T)):
        md.add((0.5, -0.5, k), [((0, 0, 0), (16, 16, 3), {"north": (mt, (0, 0, 16, 16)), "south": (mt, (16, 0, 0, 16)),
                                                            "east": (mt, (0, 0, 3, 16)), "west": (mt, (0, 0, 3, 16)),
                                                            "up": (mt, (0, 0, 16, 3)), "down": (mt, (0, 0, 16, 3))})])
    dm = md.build(); dm.parent = hinge
    DOOR_OB[name] = hinge
    okey(hinge, 0, rot=(0, 0, d["yaw"]))
DOOR_STATE = {}
DOOR_SIGN = {n_: -1 for n_ in ("A", "B", "C", "D", "F", "G")}                    # B's door swings INTO the house (clear street side for the golem + camera)
def door(name, f, open_, dur=5):
    o = DOOR_OB[name]; y0 = DOORS[name]["yaw"]; a_ = 100 * DOOR_SIGN.get(name, 1)
    okey(o, f, rot=(0, 0, y0 + (0 if open_ else a_)))
    okey(o, f + dur, rot=(0, 0, y0 + (a_ if open_ else 0)))
    DOOR_STATE[name] = open_
    EVENTS.append((f if open_ else f + dur, "door_open" if open_ else "door_close", {"name": name}))
def door_set(name, f, open_):
    o = DOOR_OB[name]; y0 = DOORS[name]["yaw"]
    okey(o, f, rot=(0, 0, y0 + (100 * DOOR_SIGN.get(name, 1) if open_ else 0)))

# ---- interiors: dim warm back wall seen through windows/doorways, a lamp per house
def quad4(name, pts, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
INTERIOR = {}
for hn, d in DOORS.items():
    p_ = _tr(HOUSE_O[hn], HOUSE_YAW[hn], 0, -2.5)
    INTERIOR[hn] = mc.point_light((p_[0], p_[1], 2.6), energy=60, color=mc.srgb((1.0, 0.7, 0.4)), name="Interior_" + hn, size=0.4)
# lanterns hanging inside B and C (the lamps' visible source)
M_LANT = tex_mat("block/lantern.png", alpha=True, emission=1.2, rough=0.5, key="lantern")
def lantern(name, loc):
    m_ = MB(name)
    m_.add(tuple(loc), [((5, 0, 5), (11, 7, 11), faces_all(M_LANT)), ((6, 7, 6), (10, 9, 10), faces_all(M_LANT))])
    return m_.build()
LANT_B = lantern("LanternB", (-7, 5, 3))
LANT_C = lantern("LanternC", (-5, -8, 3))
# wall torches above the doors (street side), lit at night
M_TORCH = tex_mat("block/torch.png", alpha=True, emission=0.0, rough=0.9)
TORCH_FLAME = flat_mat("TorchFlame", (1.0, 0.82, 0.45), emission=9.0)
TORCH_LT = []
for hn in ("F", "B", "A", "C", "D", "G"):
    d = DOORS[hn]; nx, ny = d["n"]
    cx, cy = d["cell"]
    p_ = V((cx + nx * 0.58, cy + ny * 0.58, 2.55))
    st_ = box("TorchStick_" + hn, (0.07, 0.07, 0.36), flat_mat("Stick", (0.42, 0.3, 0.16)), p_ + V((0, 0, -0.32)))
    st_.rotation_euler = (R(-22 * ny), R(22 * nx), 0)
    fl_ = box("TorchFlame_" + hn, (0.09, 0.09, 0.1), TORCH_FLAME, p_ + V((nx * 0.07, ny * 0.07, 0.0)))
    lt_ = mc.point_light(p_ + V((nx * 0.25, ny * 0.25, 0.15)), energy=0, color=mc.srgb((1.0, 0.66, 0.32)), name="Torch_" + hn, size=0.15)
    TORCH_LT.append(lt_)

# ---- furniture: B's chest (back wall, front faces south to the door), B's bed; C's bed + the baby's slab under the window
CHEST_SPEC = {
    "base": {"pivot": (0, 0, 0), "boxes": [{"box": (-7, 0, -7, 14, 10, 14), "uv": (0, 19)}]},
    "lid": {"pivot": (0, 9, -7), "parent": "base", "boxes": [{"box": (-7, 9, -7, 14, 5, 14), "uv": (0, 0)},
                                                             {"box": (-1, 7, 7, 2, 4, 1), "uv": (0, 0)}]},
}
def chest(name, tex, loc, yaw):
    m = mc.material([tex], alpha=True)
    c = mc.Rig(name, CHEST_SPEC, m, 64, 64)
    c.root.scale = (1, 1, -1)
    c.root.location = V(loc) + V((0, 0, 24 * P)); c.root.rotation_euler = (0, 0, R(yaw))
    return c
def lid(c, f, open_amt):
    c.key(f, lid=(-95 * open_amt, 0, 0))
CHEST_C = V((-5.0, 8.0, 0.0))
CHEST = chest("Chest", "entity/chest/normal.png", CHEST_C, 180)
lid(CHEST, 0, 0)
_M_RW = tex_mat("block/red_wool.png", alpha=False, rough=0.95); _M_WW = tex_mat("block/white_wool.png", alpha=False, rough=0.95)
_M_PL = tex_mat("block/oak_planks.png", alpha=False, rough=0.9)
def bed(name, head_cell, foot_cell):
    mb_ = MB(name)
    mb_.add((foot_cell[0], foot_cell[1], 0), [((0, 3, 0), (16, 9, 16), faces_all(_M_RW))])
    mb_.add((head_cell[0], head_cell[1], 0), [((0, 3, 0), (16, 9, 16), {"up": (_M_WW, None), "north": (_M_RW, None), "south": (_M_RW, None),
                                                                     "west": (_M_RW, None), "east": (_M_RW, None), "down": (_M_RW, None)})])
    for cx_, cy_ in (head_cell, foot_cell):
        for lx_ in (0, 13):
            mb_.add((cx_, cy_, 0), [((lx_, 0, 0), (lx_ + 3, 3, 3), faces_all(_M_PL)), ((lx_, 0, 13), (lx_ + 3, 3, 16), faces_all(_M_PL))])
    return mb_.build()
BED_B = bed("BedB", (-7, 8), (-7, 7))
BED_C = bed("BedC", (-5, -8), (-5, -7))                  # head against C's back wall (west side of the room)
_msl = MB("BabySlab")
_msl.add((-4, -5, 0), [((0, 0, 0), (16, 8, 16), faces_all(_M_PL))])
SLAB = _msl.build()
SLAB_TOP = 0.5
# ================================================================== CAST
def _skin_from(base_px, W_, H_, fills, name, folder="entity/player"):
    px = list(base_px)
    for (x0, y0, x1, y1), col in fills:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                i = ((H_ - 1 - y) * W_ + x) * 4
                px[i:i + 4] = list(col) if len(col) == 4 else [c / 255 for c in col] + [1.0]
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = px
    im.filepath_raw = os.path.join(mc.TEX, folder, name); im.file_format = "PNG"; im.save()
    return px

# ---- hurt tint helper (own material per rig)
def add_hurt(m):
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    src = [l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]][0].from_socket
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0
    mx.inputs[2].default_value = (1.0, 0.42, 0.42, 1)
    nt.links.new(src, mx.inputs[1]); nt.links.new(mx.outputs[0], bsdf.inputs["Base Color"])
    return mx.inputs[0]
def flash(sock, f, hold=3, amt=0.35):
    for ff, v in [(f - 1, 0.0), (f, amt), (f + hold, amt * 0.6), (f + hold + 3, 0.0)]:
        sock.default_value = v; sock.keyframe_insert("default_value", frame=ff)
def own_material(rig):
    first = next(iter(rig.parts.values()))[0].data.materials[0]
    m = first.copy()
    for ob, _, _ in rig.parts.values():
        for i, mm in enumerate(ob.data.materials):
            if mm == first:
                ob.data.materials[i] = m
    return m

# ---- Herobrine: Steve skin + glowing white eyes (emission mask)
_steve = mc._img("entity/player/wide/steve.png")
W_, H_ = _steve.size
_spx = list(_steve.pixels)
_EYES_H = [(9, 12), (10, 12), (13, 12), (14, 12)]
_skin_from(_spx, W_, H_, [((x, y, x, y), (255, 255, 255)) for (x, y) in _EYES_H], "herobrine.png")
_skin_from([0.0] * len(_spx), W_, H_, [((x, y, x, y), (255, 255, 255)) for (x, y) in _EYES_H], "herobrine_glow.png")
def glow_rig(rig, glow_tex, light_col):
    m = rig["head"].data.materials[0]
    b = m.node_tree.nodes["Principled BSDF"]
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = mc._img(glow_tex); t.interpolation = "Closest"
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    lt = mc.point_light((0, 0, 0), energy=0.0, color=light_col, name="EyeGlow_" + rig.name, size=0.04)
    lt.parent = rig["head"]; lt.location = (0, -0.36, 0.28)
    return b.inputs["Emission Strength"], lt
hero = mc.steve("Herobrine", skin="entity/player/herobrine.png")
_hm = own_material(hero)
H_EM, H_EYEL = glow_rig(hero, "entity/player/herobrine_glow.png", (0.85, 0.95, 1.0))
def eyes(f, v, light=None):
    H_EM.default_value = v; H_EM.keyframe_insert("default_value", frame=f)
    H_EYEL.data.energy = (light if light is not None else v * 0.35); H_EYEL.data.keyframe_insert("energy", frame=f)
HERO_FACES = face_variants(hero, "entity/player/herobrine.png", "entity/player", {
    "sad": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS", 13: ".S....S.", 14: "SSSMMSSS", 15: "SSMSSMSS"}),
    "smile2": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SSSSSSSS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),
    "set": _px_edits({10: "SBSSSSBS", 11: "SSBSSBSS"}),
    "puzzle": _px_edits({10: "SBBSSSSS", 11: "SSSSSBBS", 14: "SSSSSSSS", 15: "SSSMMSSS"}),          # one brow up, one down, small mouth
    "alarm": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSMMSSS", 15: "SSSMMSSS"}),           # brows up, mouth open
    "hurt": _px_edits({10: "SSBSSBSS", 11: "SBSSSSBS", 14: "SSMMMMSS", 15: "SSSSSSSS"}),            # grimace
})
def face(f, which=None):
    for k_, s_ in HERO_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
H_HURT = add_hurt(_hm)

# ---- Steve
steve = mc.steve("Steve")
_sm = own_material(steve)
_SSK = (0xAA, 0x72, 0x59); _SBR = (0x34, 0x25, 0x12); _SPU = (0x52, 0x3D, 0x89); _WH = (0xFF, 0xFF, 0xFF)
_DK = (0x28, 0x0F, 0x05); _TTH = (0xFF, 0xF4, 0xEA)
STEVE_FACES = face_variants(steve, "entity/player/wide/steve.png", "entity/player/wide", {
    "smirk": [((9, 11), _SBR), ((10, 11), _SBR), ((13, 10), _SBR), ((14, 10), _SBR), ((9, 12), _SSK), ((14, 12), (0xDD, 0xDD, 0xDD)),
              ((11, 14), _DK), ((12, 14), _TTH), ((13, 14), _TTH), ((14, 13), _DK), ((13, 13), _DK)],
    "grin": [((10, 14), _DK), ((11, 14), _TTH), ((12, 14), _TTH), ((13, 14), _DK), ((11, 15), _DK), ((12, 15), _DK),
             ((9, 11), _SBR), ((10, 11), _SBR), ((13, 11), _SBR), ((14, 11), _SBR)],
    "annoyed": [((9, 10), _SBR), ((10, 11), _SBR), ((13, 11), _SBR), ((14, 10), _SBR), ((11, 14), _DK), ((12, 14), _DK), ((10, 14), _DK), ((13, 14), _DK)],
    "fear": [((9, 11), _WH), ((10, 11), _WH), ((13, 11), _WH), ((14, 11), _WH), ((9, 12), _WH), ((10, 12), _SPU), ((13, 12), _SPU), ((14, 12), _WH),
             ((9, 10), _SBR), ((10, 10), _SBR), ((13, 10), _SBR), ((14, 10), _SBR),
             ((11, 14), _DK), ((12, 14), _DK), ((11, 15), _DK), ((12, 15), _DK), ((10, 15), _DK), ((13, 15), _DK)],
})
def sface(f, which=None):
    for k_, s_ in STEVE_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
S_HURT = add_hurt(_sm)

# ---- villagers: composite skin (base + biome + profession) with expression variants
def _composite(layers, out_name):
    base = None
    for lp in layers:
        im = mc._img(lp); w_, h_ = im.size; px = list(im.pixels)
        if base is None:
            base = px; continue
        for i in range(0, len(px), 4):
            a = px[i + 3]
            if a > 0:
                for c in range(3):
                    base[i + c] = base[i + c] * (1 - a) + px[i + c] * a
                base[i + 3] = max(base[i + 3], a)
    im = bpy.data.images.new(out_name, 64, 64, alpha=True); im.pixels = base
    im.filepath_raw = os.path.join(mc.TEX, "entity/villager", out_name); im.file_format = "PNG"; im.save()
    return "entity/villager/" + out_name
_VB, _VW, _VG, _VS, _VS2 = (0x33, 0x24, 0x11), (0xFF, 0xFF, 0xFF), (0x00, 0x96, 0x11), (0x90, 0x5E, 0x43), (0xBE, 0x88, 0x6C)
def _vedits(rows):
    cmap = {"B": _VB, "W": _VW, "G": _VG, "S": _VS, "L": _VS2}
    out = []
    for y, row in rows.items():
        for i, ch in enumerate(row):
            if ch in cmap:
                out.append(((8 + i, y), cmap[ch]))
    return out
VFACES = {
    "fear": _vedits({12: "SBBSSBBS", 13: "SWWSSWWS", 14: "LWG..GWL"}),
    "happy": _vedits({12: "SBBBBBBS", 13: "SSSSSSSS"}),
    "wonder": _vedits({12: "SSBBBBSS", 13: "SBSSSSBS", 14: "LWG..GWL"}),
    "sleep": _vedits({13: "SSSSSSSS", 14: "SBBSSBBS"}),
    "stern": _vedits({12: "SSSSSSSS", 13: "SBBSSBBS", 14: "LWG..GWL"}),          # brows low + level: resolve
}
VFACE_SOCKS = {}
VHURT = {}
def villager(name, profession, baby=False):
    layers = ["entity/villager/villager.png", "entity/villager/type/plains.png"] + ([f"entity/villager/profession/{profession}.png"] if profession else [])
    tex = _composite(layers, f"bl_{name.lower()}.png")
    m = mc.material([tex], alpha=True).copy()
    if baby:
        r = mc.Rig(name, mc.VILLAGER, m, 64, 64, overlay_mat=m, scale=0.5, head_scale=1.5)
    else:
        r = mc.Rig(name, mc.VILLAGER, m, 64, 64, overlay_mat=m)
        r.root.scale = (0.92,) * 3
    r["arms"].rotation_euler.x = math.radians(-43)
    VFACE_SOCKS[name] = face_variants(r, tex, "entity/villager", VFACES)
    VHURT[name] = add_hurt(m)
    return r
def vface(rig, f, which=None):
    for k_, s_ in VFACE_SOCKS[rig.name].items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
baby = villager("Baby", None, baby=True)
parent = villager("Parent", "farmer")        # asleep in C
vD = villager("VillagerD", "librarian")      # D's doorway
vA = villager("VillagerA", "cleric")         # A's resident (A's doorway)
VILLS = [parent, vD, vA]
def bface(f, which=None):
    vface(baby, f, which)

# ---- iron golem (+ hurt tint)
golem = mc.iron_golem("Golem")
G_HURT = add_hurt(own_material(golem))

PSCALE = 0.96                                # players at 96 %: 0.96 m arm span clears the 1-block doorways
hero.root.scale = (PSCALE,) * 3; steve.root.scale = (PSCALE,) * 3
RIGS = [hero, steve, baby, golem, parent, vD, vA]
# ================================================================== FK (pure python; same math as Blender: Euler XYZ = Rz Ry Rx)
def _mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def _mv(A, v):
    return [sum(A[i][k] * v[k] for k in range(3)) for i in range(3)]
def _rx(a):
    c, s = math.cos(R(a)), math.sin(R(a)); return [[1, 0, 0], [0, c, -s], [0, s, c]]
def _ry(a):
    c, s = math.cos(R(a)), math.sin(R(a)); return [[c, 0, s], [0, 1, 0], [-s, 0, c]]
def _rz(a):
    c, s = math.cos(R(a)), math.sin(R(a)); return [[c, -s, 0], [s, c, 0], [0, 0, 1]]
def _eul(r):
    return _mm(_rz(r[2]), _mm(_ry(r[1]), _rx(r[0])))
_SPEC = {"player": mc._player_parts(), "villager": mc.VILLAGER, "golem": mc.IRON_GOLEM}
def _piv(kind, part):
    pv = _SPEC[kind][part]["pivot"]; return [pv[0] * P, pv[2] * P, (24 - pv[1]) * P]
def fk(kind, root_loc, yaw, rots, part, local_px, scale=1.0, pitch=0.0, head_scale=1.0):
    """world position of a point given in part-local pixels (Blender part space), pose rots {part: (rx,ry,rz)}."""
    chain = []
    p_ = part
    while p_:
        chain.append(p_); p_ = _SPEC[kind][p_].get("parent")
    chain = chain[::-1]
    M = _mm(_rz(yaw), _rx(pitch)); T = list(root_loc); s = scale
    prev = None
    for q in chain:
        loc = _piv(kind, q)
        if prev is not None:
            pp = _piv(kind, prev); loc = [a - b for a, b in zip(loc, pp)]
        T = [a + b for a, b in zip(T, _mv(M, [c * s for c in loc]))]
        rest = (-43, 0, 0) if (kind == "villager" and q == "arms") else (0, 0, 0)
        M = _mm(M, _eul(rots.get(q, rest)))
        if q == "head":
            s = s * head_scale
        prev = q
    return V([a + b for a, b in zip(T, _mv(M, [c * P * s for c in local_px]))])
HAND_PX = (-1.0, -0.5, -10.5)
def hand_r(root_loc, yaw, rots, pitch=0.0):
    return fk("player", root_loc, yaw, rots, "arm_r", HAND_PX, pitch=pitch)
def solve_arm(root_loc, yaw, rots, target, arm="arm_r", px=HAND_PX, rx_rng=(-150, 20), rz_rng=(-60, 60), ry=0.0):
    """grid + refine: arm Euler (rx, ry, rz) placing the hand point at target."""
    best = None
    for st, ra, rb in ((5, rx_rng, rz_rng), (1, None, None), (0.25, None, None)):
        if ra is None:
            a0, a1, b0, b1 = best[1] - st * 6, best[1] + st * 6, best[2] - st * 6, best[2] + st * 6
        else:
            (a0, a1), (b0, b1) = ra, rb
        a = a0
        while a <= a1 + 1e-6:
            b = b0
            while b <= b1 + 1e-6:
                rr = dict(rots); rr[arm] = (a, ry, b)
                hp = fk("player", root_loc, yaw, rr, arm, px)
                d = (hp - V(target)).length
                if best is None or d < best[0]:
                    best = (d, a, b)
                b += st
            a += st
    return (round(best[1], 2), ry, round(best[2], 2)), best[0]

def ring_mesh(name, mat, r0=0.85, r1=1.0, n=48):
    Vv, F = [], []
    for k in range(n):
        a = k / n * 6.283
        Vv += [(math.cos(a) * r0, math.sin(a) * r0, 0), (math.cos(a) * r1, math.sin(a) * r1, 0)]
    for k in range(n):
        a, b = 2 * k, 2 * ((k + 1) % n)
        F.append([a, b, b + 1, a + 1])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update(); me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False
    return o

# ================================================================== SKY + time of day (keyed per shot, constant inside a shot)
world_sky = bpy.data.worlds.new("Sky"); sc.world = world_sky; world_sky.use_nodes = True
wn = world_sky.node_tree.nodes; wl = world_sky.node_tree.links
bg = wn["Background"]
tcw = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
wl.new(tcw.outputs["Generated"], sep.inputs[0]); wl.new(sep.outputs["Z"], mr.inputs[0])
mr.inputs[1].default_value = -0.02; mr.inputs[2].default_value = 0.55
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements.new(0.35)                       # k3 fix: elements[1] after new() IS the new one; the old white end stop stayed white (= the big white sky disc)
_els = ramp.color_ramp.elements
RAMP_E = [_els[0], _els[1], _els[2]]
RAMP_E[2].position = 1.0
wl.new(mr.outputs[0], ramp.inputs[0])
# stars: thresholded noise, faded in by STARS value (night only)
_nz = wn.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 240.0
wl.new(tcw.outputs["Generated"], _nz.inputs["Vector"])
_th = wn.new("ShaderNodeMath"); _th.operation = "GREATER_THAN"; _th.inputs[1].default_value = 0.76
wl.new(_nz.outputs["Fac"], _th.inputs[0])
STARS = wn.new("ShaderNodeValue"); STARS.outputs[0].default_value = 0.0
_sm = wn.new("ShaderNodeMath"); _sm.operation = "MULTIPLY"; wl.new(_th.outputs[0], _sm.inputs[0]); wl.new(STARS.outputs[0], _sm.inputs[1])
_hz = wn.new("ShaderNodeMath"); _hz.operation = "MULTIPLY"; wl.new(_sm.outputs[0], _hz.inputs[0]); wl.new(mr.outputs[0], _hz.inputs[1])
_smix = wn.new("ShaderNodeMixRGB"); _smix.blend_type = "ADD"
wl.new(_hz.outputs[0], _smix.inputs[0]); wl.new(ramp.outputs[0], _smix.inputs[1]); _smix.inputs[2].default_value = (0.9, 0.92, 1.0, 1)
wl.new(_smix.outputs[0], bg.inputs[0])
SKY_STR = bg.inputs[1]

def _dir_rot(az, el):
    """rotation for a sun lamp whose light comes FROM azimuth az (deg; 0 = east, 90 = north) at elevation el."""
    d = V((math.cos(R(el)) * math.cos(R(az)), math.cos(R(el)) * math.sin(R(az)), math.sin(R(el))))
    return (-d).to_track_quat("-Z", "Y").to_euler(), d
SUN = mc.sun(rot=(0, 0, 0), energy=3.4, color=(1.0, 0.85, 0.65), name="Sun"); SUN.data.angle = R(2.0)
MOON = mc.sun(rot=(0, 0, 0), energy=0.0, color=(0.62, 0.72, 1.0), name="Moon"); MOON.data.angle = R(1.5)
FILLSUN = mc.sun(rot=(0, 0, 0), energy=0.6, color=(0.7, 0.8, 1.0), name="SkyFill"); FILLSUN.data.use_shadow = False
FILLSUN.rotation_euler = _dir_rot(90, 70)[0]
# square MC sun + moon discs inside the 160 m clip
def _disc_img(name, edge, mid, pattern=None):
    im = bpy.data.images.new(name, 16, 16, alpha=True); px = []
    for y in range(16):
        for x in range(16):
            e = x in (0, 1, 14, 15) or y in (0, 1, 14, 15)
            c = edge if e else mid
            if pattern and pattern(x, y):
                c = tuple(v * 0.78 for v in mid)
            px += [c[0], c[1], c[2], 1.0]
    im.pixels = px
    return im
def _disc_mat(name, im, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree; n.nodes.remove(n.nodes["Principled BSDF"])
    t = n.nodes.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Closest"
    e = n.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = strength; n.links.new(t.outputs["Color"], e.inputs[0])
    n.links.new(e.outputs[0], n.nodes["Material Output"].inputs[0])
    return m
SUN_Q = _disc_mat("SunQ", _disc_img("sun16", (1.0, 0.78, 0.35), (1.0, 0.95, 0.7)), 9.0)
MOON_Q = _disc_mat("MoonQ", _disc_img("moon16", (0.72, 0.76, 0.86), (0.93, 0.95, 1.0),
                                      lambda x, y: (x, y) in ((5, 5), (6, 5), (5, 6), (10, 9), (11, 9), (10, 10), (8, 12), (4, 10))), 1.6)
sun_disc = sprite("SunDisc", SUN_Q, 7.0); sun_disc.visible_shadow = False
moon_disc = sprite("MoonDisc", MOON_Q, 4.5); moon_disc.visible_shadow = False

# real MC clouds: mesh from clouds.png (12 m cells, 4 m thick, face-culled)
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cb = CLOUD.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.95, 0.92, 0.9)), 1)
cb.inputs["Roughness"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (*mc.srgb((1.0, 0.9, 0.8)), 1); cb.inputs["Emission Strength"].default_value = 0.75
CLOUD_EM = cb.inputs["Emission Strength"]
_cimg = mc._img("environment/clouds.png"); _cw, _chh = _cimg.size; _cpx = list(_cimg.pixels)
def _cloud_px(i, j):
    i %= _cw; j %= _chh
    k = (j * _cw + i) * 4
    return _cpx[k] * _cpx[k + 3] > 0.5
CELL = 12.0
def cloud_mesh(name, cells, z0, th=4.0):
    cs = set(cells); Vv, F = [], []
    for (i, j) in cs:
        x0, y0 = i * CELL, j * CELL; x1, y1 = x0 + CELL, y0 + CELL; z1 = z0 + th
        quads = [((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        if (i - 1, j) not in cs: quads.append(((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)))
        if (i + 1, j) not in cs: quads.append(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)))
        if (i, j - 1) not in cs: quads.append(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)))
        if (i, j + 1) not in cs: quads.append(((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)))
        for q in quads:
            n = len(Vv); Vv += list(q); F.append([n, n + 1, n + 2, n + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update(); me.materials.append(CLOUD)
    o = link(bpy.data.objects.new(name, me))
    o.visible_shadow = False; o.visible_diffuse = False
    return o
CLOUDS = cloud_mesh("Clouds", [(i, j) for i in range(-8, 9) for j in range(-8, 9) if _cloud_px(i + 60, j + 40)], 48.0)
okey(CLOUDS, 0, loc=(0, 0, 0)); okey(CLOUDS, TOTAL, loc=(6.0, 0, 0))

# time-of-day states: horizon / mid / zenith colours, sky strength, stars, sun (az, el, energy, colour), moon energy, fill, practicals
NIGHT_C = (0.11, 0.14, 0.27)
TOD = {
    "afternoon": dict(ramp=((1.0, 0.82, 0.6), (0.72, 0.78, 0.9), (0.36, 0.56, 0.9)), sky=1.0, stars=0.0, sun=(225, 32, 3.4, (1.0, 0.86, 0.66)),
                      moon=0.0, fill=0.6, cloud=0.75, torch=0.0, interior=30.0, furnace=True),
    "sunset": dict(ramp=((1.0, 0.55, 0.32), (0.86, 0.52, 0.42), (0.32, 0.36, 0.62)), sky=0.9, stars=0.0, sun=(200, 7, 2.8, (1.0, 0.55, 0.3)),
                   moon=0.0, fill=0.45, cloud=0.6, torch=40.0, interior=60.0, furnace=True),
    "night": dict(ramp=((0.16, 0.2, 0.36), NIGHT_C, (0.06, 0.08, 0.18)), sky=0.95, stars=1.0, sun=None,
                  moon=1.7, fill=1.05, cloud=0.08, torch=140.0, interior=90.0, furnace=False),
    "dawn": dict(ramp=((1.0, 0.62, 0.42), (0.7, 0.55, 0.66), (0.28, 0.32, 0.6)), sky=0.9, stars=0.0, sun=(8, 5, 3.0, (1.0, 0.6, 0.36)),
                 moon=0.0, fill=0.7, cloud=0.5, torch=100.0, interior=80.0, furnace=False),
    "sunrise": dict(ramp=((1.0, 0.74, 0.5), (0.8, 0.72, 0.74), (0.36, 0.5, 0.86)), sky=0.95, stars=0.0, sun=(12, 13, 3.4, (1.0, 0.78, 0.55)),
                    moon=0.0, fill=0.7, cloud=0.65, torch=0.0, interior=40.0, furnace=False),
    "morning": dict(ramp=((0.95, 0.86, 0.72), (0.66, 0.78, 0.95), (0.33, 0.55, 0.95)), sky=1.0, stars=0.0, sun=(-25, 24, 3.6, (1.0, 0.9, 0.74)),
                    moon=0.0, fill=0.65, cloud=0.8, torch=0.0, interior=25.0, furnace=True),
}
MOON_AZ, MOON_EL = -5, 38            # moon in the NORTH sky: above A's roofline in the low climax POV; rims the north row
MOON.rotation_euler = _dir_rot(MOON_AZ, MOON_EL)[0]
moon_disc.location = _dir_rot(MOON_AZ, MOON_EL)[1] * 120 + V((2, 8, 0))
TOD_AT = {}
def tod(f, name):
    s = TOD[name]; TOD_AT[f] = name
    for e_, c_ in zip(RAMP_E, s["ramp"]):
        e_.color = (*mc.srgb(c_), 1); e_.keyframe_insert("color", frame=f)
    SKY_STR.default_value = s["sky"]; SKY_STR.keyframe_insert("default_value", frame=f)
    STARS.outputs[0].default_value = s["stars"]; STARS.outputs[0].keyframe_insert("default_value", frame=f)
    if s["sun"]:
        az, el, e, col = s["sun"]
        rot, d = _dir_rot(az, el)
        SUN.rotation_euler = rot; SUN.keyframe_insert("rotation_euler", frame=f)
        SUN.data.energy = e; SUN.data.color = mc.srgb(col)
        sun_disc.location = d * 120 + V((2, 8, 0)); sun_disc.keyframe_insert("location", frame=f)
        hide(sun_disc, f, el < 1.0)
    else:
        SUN.data.energy = 0.0
        hide(sun_disc, f, True)
    SUN.data.keyframe_insert("energy", frame=f); SUN.data.keyframe_insert("color", frame=f)
    MOON.data.energy = s["moon"]; MOON.data.keyframe_insert("energy", frame=f)
    hide(moon_disc, f, s["moon"] < 0.3)
    FILLSUN.data.energy = s["fill"]; FILLSUN.data.keyframe_insert("energy", frame=f)
    CLOUD_EM.default_value = s["cloud"]; CLOUD_EM.keyframe_insert("default_value", frame=f)
    for lt in TORCH_LT:
        lkey(lt, f, s["torch"])
    for lt in INTERIOR.values():
        lkey(lt, f, s["interior"])

# ================================================================== per-shot lights (keyed constant per shot) + camera + compositor
def spot(name):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.spot_size = R(60); l.spot_blend = 0.9; l.shadow_soft_size = 0.5
    return link(bpy.data.objects.new(name, l))
KEY, FILL = spot("Key"), spot("Fill")
CAM_FILL = mc.point_light((0, 0, -50), energy=0, color=mc.srgb((0.85, 0.88, 1.0)), name="CamFill", size=0.12)
for _lt in (KEY, FILL, CAM_FILL):
    _lt.visible_camera = False; _lt.visible_glossy = False; _lt.visible_transmission = False
def _aim(o, loc, tgt):
    o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
LIGHT_KEYS = []
def cam_fill(n, loc, e, col=(0.85, 0.88, 1.0)):
    CAM_FILL.location = loc; CAM_FILL.keyframe_insert("location", frame=S(n))
    CAM_FILL.data.color = mc.srgb(col); CAM_FILL.data.keyframe_insert("color", frame=S(n))
    lkey(CAM_FILL, S(n), e)
def key_light(n, loc, tgt, energy, color, o=None, size=60):
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.data.spot_size = R(size); o.data.keyframe_insert("spot_size", frame=f0)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
def lights_off(n):
    for o in (KEY, FILL):
        o.data.energy = 0; o.data.keyframe_insert("energy", frame=S(n))
    lkey(CAM_FILL, S(n), 0.0)

cam = mc.camera(lens=24)
cam.data.clip_start = 0.03; cam.data.clip_end = 160
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36.0
INTERP = {}
INNER_CUTS = set()
CK_LOG = []
def ck(f, loc, look, lens=None, interp="BEZIER"):
    CK_LOG.append((f, tuple(V(loc)), tuple(V(look)), lens))
    prev = cam.rotation_euler.copy()
    cam.location = loc
    q = (V(look) - V(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", prev)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    INTERP[f] = interp
CAMS = {}
def shot(n, a, la, b=None, lb=None, lens0=24, lens1=None, interp="BEZIER"):
    f0, f1 = S(n), E(n)
    ck(f0, a, la, lens0, interp); ck(f1, b if b is not None else a, lb if lb is not None else la, lens1 or lens0, interp)
    CAMS[n] = (V(a), V(la), lens0)
def fcam(center, az, H, lens=24, dz=0.0, look_dz=0.0):
    """camera on azimuth az (deg, from the subject toward the camera) at the distance where a frame H metres tall fits."""
    d = H * lens / 36.0
    c = V(center)
    return c + V((math.cos(R(az)) * d, math.sin(R(az)) * d, dz)), c + V((0, 0, look_dz))
def push(a, la, k):
    return V(a).lerp(V(la), k), V(la)
SHAKES = []
SHUTTER = {}
def shake(f, n=4, amt=0.04):
    SHAKES.append((f, f + n, amt))

sc.use_nodes = True
cnt = sc.node_tree; cnt.nodes.clear()
rl = cnt.nodes.new("CompositorNodeRLayers")
glare = cnt.nodes.new("CompositorNodeGlare"); glare.glare_type = "FOG_GLOW"; glare.quality = "MEDIUM"; glare.threshold = 0.9; glare.size = 7; glare.mix = -0.7
cnt.links.new(rl.outputs["Image"], glare.inputs[0])
GRADE = cnt.nodes.new("CompositorNodeColorBalance"); GRADE.correction_method = "LIFT_GAMMA_GAIN"
cnt.links.new(glare.outputs[0], GRADE.inputs[1])
ell = cnt.nodes.new("CompositorNodeEllipseMask"); ell.width = 0.95; ell.height = 0.9
blur = cnt.nodes.new("CompositorNodeBlur"); blur.use_relative = True; blur.factor_x = 22; blur.factor_y = 22; blur.filter_type = "GAUSS"
cnt.links.new(ell.outputs[0], blur.inputs[0])
vig = cnt.nodes.new("CompositorNodeMixRGB"); vig.blend_type = "MULTIPLY"; vig.inputs[0].default_value = 0.3
cnt.links.new(GRADE.outputs[0], vig.inputs[1]); cnt.links.new(blur.outputs[0], vig.inputs[2])
comp = cnt.nodes.new("CompositorNodeComposite")
cnt.links.new(vig.outputs[0], comp.inputs[0])
def grade(f, gain, lift=(1, 1, 1)):
    GRADE.gain = gain; GRADE.keyframe_insert("gain", frame=f)
    GRADE.lift = lift; GRADE.keyframe_insert("lift", frame=f)

# ================================================================== STORY HELPERS + ITEMS + FX (fire, water, smoke, charge)
RIG_HIDE = {}
def hide(thing, frame, hidden):
    """rigs: root + parts only (held items are combined with their rig's visibility in post_items)."""
    if isinstance(thing, mc.Rig):
        obs = [thing.root] + [p[0] for p in thing.parts.values()]
        RIG_HIDE.setdefault(thing.name, []).append((frame, hidden))
    else:
        obs = [thing] + [c for c in thing.children if c.type != "LIGHT"]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)
def pose(rig, f, **kw):
    rig.key(f, **kw)
def _hz(rig):
    return {"Golem": 2.45, "Baby": 0.98}.get(rig.name, 1.62 * (0.92 if rig in VILLS else 1.0))
def look(rig, f, tgt, hz=None, extra=(0, 0, 0), base_yaw=None, frm=None):
    p, y = head_to(rig, tgt, hz=hz if hz is not None else _hz(rig), base_yaw=base_yaw, frm=frm)
    rig.key(f, head=(p + extra[0], extra[1], y + extra[2]))
def _clamp_head(rig, lim, roll=8):
    k0 = rig.key
    def k(frame, loc=None, rot=None, **parts):
        if "head" in parts:
            h = list(parts["head"]); h[0] = min(h[0], lim); h[1] = max(-roll, min(roll, h[1])); parts["head"] = tuple(h)
        return k0(frame, loc=loc, rot=rot, **parts)
    rig.key = k
for _r in VILLS:
    _clamp_head(_r, 18)
_clamp_head(baby, 22)
def headp(p, h=1.62):
    return V(p) + V((0, 0, h))
def run(rig, f0, f1, p0, p1, **kw):
    kw.setdefault("period", 8); kw.setdefault("amp", 40); kw.setdefault("lean", 8)
    walk(rig, f0, f1, p0, p1, **kw)
def ev(f, kind, info=None):
    EVENTS.append((f, kind, info))
def fwd(yaw):
    return V((math.sin(R(yaw)), -math.cos(R(yaw)), 0.0))
def rightv(yaw):
    f_ = fwd(yaw); return V((f_.y, -f_.x, 0.0))
def place(r_, f, p, yaw, **pose_):
    hide(r_, f, False); snap(r_, f, loc=p, yaw=yaw); rest(r_, f, **pose_)
def offall(f, keep=()):
    for r_ in RIGS:
        if r_ not in keep:
            hide(r_, f, True)
def shot_lights(n, key=None, fill=None, cfill=None):
    if key:
        key_light(n, *key)
    else:
        KEY.data.energy = 0; KEY.data.keyframe_insert("energy", frame=S(n))
    if fill:
        key_light(n, *fill, o=FILL)
    else:
        FILL.data.energy = 0; FILL.data.keyframe_insert("energy", frame=S(n))
    if cfill:
        cam_fill(n, *cfill)
    else:
        lkey(CAM_FILL, S(n), 0.0)
def bwalk(f0, f1, p0, p1, period=8, **kw):
    kw.setdefault("amp", 30); kw.setdefault("arms", False); kw.setdefault("bob", 0.02); kw.setdefault("sound", False)
    walk(baby, f0, f1, p0, p1, period=period, **kw)
    baby.key(f1, arms=(-43, 0, 0))
    for k_ in range(f0 + 2, f1, max(2, period // 2)):
        ev(k_, "baby_step")
def fling(rig, f0, p0, p1, h=1.6, dur=12, end_pitch=-90, land_z=0.29, spin=0.0, roll=0.0):
    """knockback arc from p0 to p1, landing on its back (pitch end_pitch) at frame f0+dur."""
    p0, p1 = V(p0), V(p1)
    y0 = yaw_of(rig)
    for k_ in range(0, dur + 1, 1):
        t = k_ / dur
        e = 1 - (1 - t) ** 1.6
        p = p0.lerp(p1, e); p.z = p0.z + (land_z - p0.z) * e + 4 * h * t * (1 - t)
        root(rig, f0 + k_, loc=p, yaw=y0 + spin * t, pitch=end_pitch * min(1.0, t * 1.15), roll=roll * t)
    ev(f0 + dur, "land", {"rig": rig.name})
def gfling(f, victim, p1, h=2.6, dur=14, spin=0.0, end_pitch=-90, land_z=0.29, hurt=None, shake_amt=0.05):
    """the real golem attack: arms dip (anticipation) -> both arms swing UP on frame f -> the victim launches in a high arc."""
    golem.key(f - 9, arm_r=(0, 0, 6), arm_l=(0, 0, -6), body=(0, 0, 0))
    golem.key(f - 4, arm_r=(26, 0, 9), arm_l=(26, 0, -9), body=(8, 0, 0))
    golem.key(f, arm_r=(-70, 0, 9), arm_l=(-70, 0, -9), body=(-4, 0, 0))
    golem.key(f + 4, arm_r=(-122, 0, 9), arm_l=(-122, 0, -9), body=(-8, 0, 0))
    golem.key(f + 16, arm_r=(-20, 0, 5), arm_l=(-20, 0, -5), body=(0, 0, 0))
    root(victim, f - 1)
    fling(victim, f, where(victim), p1, h=h, dur=dur, spin=spin, end_pitch=end_pitch, land_z=land_z)
    if hurt is not None:
        flash(hurt, f)
    shake(f, 6, shake_amt)
    ev(f, "golem_attack", {"victim": victim.name})
SNEAK = 28
def sneak_walk(rig, f0, f1, p0, p1, yaw=None, period=20):
    walk(rig, f0, f1, p0, p1, yaw=yaw, period=period, amp=18, bob=0.0, arms=True, arm_amp=0.4, lean=SNEAK, sound=False,
         zf=lambda x, y: 0.0)

# ---- items (sprites built from the MC item textures; flat items face the camera via post_items)
ITEM_LOG = {}
ITEM_RIG = {}
def item_vis(o, f, vis):
    ITEM_LOG.setdefault(o.name, []).append((f, vis))
    o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)
HAND_R = (-1.0, -2.2, -10.8)
HAND_L = (1.0, -2.2, -10.8)
def held(rig, part, name, tex, px=0.021, loc=None, grip=None):
    s_ = socket(rig, part, name + "Sock", loc or (HAND_R if part == "arm_r" else HAND_L), (0, 0, 0))
    o = item_obj(name, tex, px, grip=grip); o.parent = s_
    ITEM_RIG[o.name] = rig
    return o
FLINT_S = held(steve, "arm_r", "FlintSteve", "item/flint_and_steel.png")
EM_S = held(steve, "arm_l", "EmeraldSteve", "item/emerald.png", 0.019)
FLINT_H = held(hero, "arm_r", "FlintHero", "item/flint_and_steel.png")
BUCKET_H = held(hero, "arm_r", "BucketHero", "item/bucket.png")
WBUCKET_H = held(hero, "arm_r", "WaterBucketHero", "item/water_bucket.png")
EM_H = held(hero, "arm_l", "EmeraldHero", "item/emerald.png", 0.019)
ALL_ITEMS = [FLINT_S, EM_S, FLINT_H, BUCKET_H, WBUCKET_H, EM_H]
# plank block items (mini cube, NOT camera-facing)
def block_item(rig, part, name, loc_px, size=0.24):
    s_ = socket(rig, part, name + "Sock", loc_px, (0, 0, 0))
    mb_ = MB(name)
    mb_.add((0, 0, 0), [((0, 0, 0), (16, 16, 16), faces_all(M_PLANK))], scale=size)
    o = mb_.build(); o.parent = s_; o.location = (0, 0, -size / 2)
    ITEM_RIG[o.name] = rig
    return o
PLANK_H = block_item(hero, "arm_r", "PlankHero", (-1.0, -3.0, -11.2))
PLANK_B = block_item(baby, "arms", "PlankBaby", (0.0, -3.0, -6.5), size=0.26)
BLOCK_ITEMS = [PLANK_H, PLANK_B]
ATTACHED["Herobrine"] = [FLINT_H, BUCKET_H, WBUCKET_H, EM_H, PLANK_H]
ATTACHED["Steve"] = [FLINT_S, EM_S]
ATTACHED["Baby"] = [PLANK_B]
# the dropped flint & steel (world item: spins + bobs like a Java item entity)
FLINT_G = item_obj("FlintGround", "item/flint_and_steel.png", 0.0165)
FLINT_G.rotation_mode = "XYZ"
def ground_item(o, f0, f1, p, phase=0.0):
    for f_ in range(f0, f1 + 1, 2):
        t = (f_ - f0) / 30.0
        okey(o, f_, loc=V(p) + V((0, 0, 0.18 + 0.05 * math.sin(t * 2.6 + phase))), rot=(0, 0, math.degrees(t * 2.2 + phase)))

# ---- FIRE: MC fire block on a wall face = flame planes 1.4 blocks tall leaning out 22.5 deg + one flat on the planks
def fire_mat(name, tex="block/fire_0.png", strength=3.2):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(tex); t.interpolation = "Closest"
    mp = N.new("ShaderNodeMapping"); tc = N.new("ShaderNodeTexCoord")
    mp.inputs["Scale"].default_value = (1.0, 1.0 / 32.0, 1.0)
    L.new(tc.outputs["UV"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], t.inputs["Vector"])
    em = N.new("ShaderNodeEmission"); em.inputs[1].default_value = strength; L.new(t.outputs["Color"], em.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(t.outputs["Alpha"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs[0])
    try:
        m.blend_method = "BLEND"; m.shadow_method = "NONE"
    except Exception:
        pass
    m["map"] = mp.name
    return m
M_FIRE0 = fire_mat("Fire0"); M_FIRE1 = fire_mat("Fire1", "block/fire_1.png")
anim_tex(M_FIRE0, 32, every=2); anim_tex(M_FIRE1, 32, every=2)
FIRE_ORDER = [(1, 1), (0, 1), (2, 1), (1, 2), (0, 2), (2, 2), (1, 3), (0, 3), (2, 3)]     # (x, z) cells in front of A's wall (y 3)
WALL_Y = 3.5                                   # A's street face
def _quad_mesh(name, pts, mat, flipu=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    us = [(1, 0), (0, 0), (0, 1), (1, 1)] if flipu else [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i, c in enumerate(us):
        uvl.data[i].uv = (c[0], c[1] * 1.0)
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False
    return o
FIRE_OB = {}
for (x_, z_) in FIRE_ORDER:
    lean = math.tan(R(22.5)) * 1.4
    y0 = WALL_Y - 0.012
    a = _quad_mesh(f"FireA_{x_}_{z_}", [(x_ - 0.5, y0, z_), (x_ + 0.5, y0, z_), (x_ + 0.5, y0 - lean * 0.9, z_ + 1.3), (x_ - 0.5, y0 - lean * 0.9, z_ + 1.3)],
                   M_FIRE0 if (x_ + z_) % 2 else M_FIRE1)
    b = _quad_mesh(f"FireB_{x_}_{z_}", [(x_ - 0.5, y0 + 0.004, z_), (x_ + 0.5, y0 + 0.004, z_), (x_ + 0.5, y0 + 0.004, z_ + 1.15), (x_ - 0.5, y0 + 0.004, z_ + 1.15)],
                   M_FIRE1 if (x_ + z_) % 2 else M_FIRE0, flipu=True)
    c = _quad_mesh(f"FireC_{x_}_{z_}", [(x_, y0, z_), (x_, y0 - 0.55, z_), (x_, y0 - 0.55, z_ + 1.15), (x_, y0, z_ + 1.15)], M_FIRE0)
    FIRE_OB[(x_, z_)] = [a, b, c]
    for o in (a, b):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
FIRE_LT = mc.point_light((1.0, 2.6, 2.0), energy=0, color=mc.srgb((1.0, 0.55, 0.22)), name="FireLight", size=0.9)
FIRE_LT2 = mc.point_light((1.0, 1.2, 1.2), energy=0, color=mc.srgb((1.0, 0.6, 0.28)), name="FireLight2", size=1.4)
FIRE_ON = {}
def fire_on(cell, f):
    FIRE_ON[cell] = (f, FIRE_ON.get(cell, (None, None))[1])
    for o in FIRE_OB[cell]:
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f)
def fire_off(cell, f):
    FIRE_ON[cell] = (FIRE_ON.get(cell, (None, None))[0], f)
    for o in FIRE_OB[cell]:
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f)
def fire_count(f):
    return sum(1 for c, (a, b) in FIRE_ON.items() if a is not None and a <= f and (b is None or f < b))
def fire_lights():
    """flickering fire light, scaled by the number of burning cells (keyed every 2 frames)."""
    rnd = random.Random(5)
    for f_ in range(0, TOTAL, 2):
        n = fire_count(f_)
        e = 0.0 if n == 0 else (130 + 95 * n) * (0.82 + 0.36 * rnd.random())
        lkey(FIRE_LT, f_, e); lkey(FIRE_LT2, f_, e * 0.55)
def plank(cell, f, vis):
    o = PLANK_OB[cell]
    o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)
for c_ in HOLES:
    plank(c_, 0, True)

# v2 CHAR: scorched planks around the burnt holes (the wall must read as BURNT in the golem POV): the oak plank texture darkened to
# charcoal (grain still visible) + a sparse ember mask (2 % dull orange pixels) as emission, on quads just in front of the surviving
# A_WALL cells, the cells beside the holes, and the 4 inner sides of every hole (burnt edges). Visible from the hiss until dawn.
_ci = bpy.data.images.new("ember16", 16, 16, alpha=True); _cpx = []
_cr = random.Random(77)
for _y in range(16):
    for _x in range(16):
        c = (0.9, 0.28, 0.05) if _cr.random() < 0.022 else (0.0, 0.0, 0.0)
        _cpx += [c[0], c[1], c[2], 1.0]
_ci.pixels = _cpx
M_CHAR = mc.material(["block/oak_planks.png"], name="CharPlanks", tint=(0.34, 0.26, 0.2), rough=0.95)
_cn = M_CHAR.node_tree; _cb = _cn.nodes["Principled BSDF"]
_ct = _cn.nodes.new("ShaderNodeTexImage"); _ct.image = _ci; _ct.interpolation = "Closest"
_cn.links.new(_ct.outputs["Color"], _cb.inputs["Emission Color"]); _cb.inputs["Emission Strength"].default_value = 1.6
CHAR_CELLS = [c_ for c_ in A_WALL if c_ not in HOLES] + [(-1, 4, 1), (-1, 4, 2), (3, 4, 1), (3, 4, 2)]
CHAR_OB = []
def _char_quad(nm, pts):
    _o = _quad_mesh(nm, pts, M_CHAR); CHAR_OB.append(_o)
    _o.hide_render = True; _o.keyframe_insert("hide_render", frame=0)
for c_ in CHAR_CELLS:
    _x, _z = c_[0], c_[2]; _y = WALL_Y - 0.006
    _char_quad(f"Char_{_x}_{_z}", [(_x - 0.5, _y, _z), (_x + 0.5, _y, _z), (_x + 0.5, _y, _z + 1.0), (_x - 0.5, _y, _z + 1.0)])
for c_ in HOLES:                          # burnt edges inside each hole (faces of the neighbouring planks)
    _x, _z = c_[0], c_[2]; e_ = 0.004; y0, y1 = WALL_Y, WALL_Y + 1.0
    _char_quad(f"CharW_{_x}_{_z}", [(_x - 0.5 + e_, y0, _z), (_x - 0.5 + e_, y1, _z), (_x - 0.5 + e_, y1, _z + 1), (_x - 0.5 + e_, y0, _z + 1)])
    _char_quad(f"CharE_{_x}_{_z}", [(_x + 0.5 - e_, y0, _z), (_x + 0.5 - e_, y1, _z), (_x + 0.5 - e_, y1, _z + 1), (_x + 0.5 - e_, y0, _z + 1)])
    _char_quad(f"CharB_{_x}_{_z}", [(_x - 0.5, y0, _z + e_), (_x + 0.5, y0, _z + e_), (_x + 0.5, y1, _z + e_), (_x - 0.5, y1, _z + e_)])
    _char_quad(f"CharT_{_x}_{_z}", [(_x - 0.5, y0, _z + 1 - e_), (_x + 0.5, y0, _z + 1 - e_), (_x + 0.5, y1, _z + 1 - e_), (_x - 0.5, y1, _z + 1 - e_)])
def char_vis(f, vis):
    for _o in CHAR_OB:
        _o.hide_render = not vis; _o.keyframe_insert("hide_render", frame=f)

# ---- WATER: falling sheet in front of the wall (cells x 0..2, y 3, z 0..3) + a shallow spread on the path
M_WATER_SIDE = water_mat("WaterSide", "block/water_flow.png", alpha=0.82, emission=0.5)
anim_tex(M_WATER_SIDE, 32, every=1)
WATER_COL = {}
for x_ in (0, 1, 2):
    for z_ in (0, 1, 2, 3):
        top = 14 if z_ == 3 else 16
        mw = MB(f"WaterCol_{x_}_{z_}")
        mw.add((x_, 3, z_), [((0.1, 0, 0.1), (15.9, top, 15.9), {"up": (M_WATER, None) if z_ == 3 else (None, None),
                                                                 "south": (M_WATER_SIDE, None), "west": (M_WATER_SIDE, None) if x_ == 0 else (None, None),
                                                                 "east": (M_WATER_SIDE, None) if x_ == 2 else (None, None)})])
        o = mw.build(); o.visible_shadow = False
        WATER_COL[(x_, z_)] = o
        o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
SPREAD = {}
for x_ in range(-1, 4):
    for y_ in (2, 1):
        dist = (3 - y_) + (1 if x_ in (-1, 3) else 0)
        hpx = max(1.5, 12.5 - 3.2 * dist)
        mw = MB(f"WaterSpread_{x_}_{y_}")
        mw.add((x_, y_, 0), [((0, 0, 0), (16, hpx, 16), {"up": (M_WATER_FLOW, None), "south": (M_WATER_SIDE, None) if y_ == 1 else (None, None),
                                                          "west": (M_WATER_SIDE, None) if x_ == -1 else (None, None), "east": (M_WATER_SIDE, None) if x_ == 3 else (None, None)})])
        o = mw.build(); o.visible_shadow = False
        SPREAD[(x_, y_)] = (o, dist)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
def water_place(f):
    """source at z 3 -> falls one block per ~5 frames (MC: 1 block / 5 ticks) -> spreads on the path."""
    for z_ in (3, 2, 1, 0):
        fz = f + (3 - z_) * 5
        for x_ in (0, 1, 2):
            o = WATER_COL[(x_, z_)]; o.hide_render = False; o.keyframe_insert("hide_render", frame=fz)
    for (x_, y_), (o, dist) in SPREAD.items():
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f + 20 + dist * 3)
    ev(f, "bucket_empty"); ev(f + 4, "water_flow")
def water_pickup(f):
    """bucket refilled: the column drains top-down, the spread recedes from the far edge in."""
    for z_ in (3, 2, 1, 0):
        for x_ in (0, 1, 2):
            o = WATER_COL[(x_, z_)]; o.hide_render = True; o.keyframe_insert("hide_render", frame=f + (3 - z_) * 2)
    for (x_, y_), (o, dist) in SPREAD.items():
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f + 6 + (6 - dist) * 2)
    ev(f, "bucket_fill")

# ---- particles: dirt (landing), fire hiss steam, emerald glint, charge
M_DIRT = mc.material(["block/dirt.png"])
M_PATH = mc.material(["block/dirt_path_top.png"])
def dirt_burst(f, pos, n=16):
    burst(f, pos, n, M_DIRT, spread=1.1, up=2.0, size=0.08, life=16, gravity=7.0, floor=0.03, seed=f)
    burst(f + 1, pos, 8, M_PATH, spread=0.8, up=1.4, size=0.06, life=12, gravity=7.0, floor=0.03, seed=f + 7)
def hiss(f, pos, n=5, size=0.5):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Steam", SMOKE_MATS[q % 4], size)
        rnd = random.Random(f * 13 + q)
        p0 = V(pos) + V((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.15, 0.05), rnd.uniform(0.0, 0.5)))
        f0 = f + q
        keys = [(f0 - 1, p0, 0.0), (f0, p0, 0.7), (f0 + 10, p0 + V((0, -0.15, 0.5)), 1.1), (f0 + 24, p0 + V((0, -0.25, 1.1)), 0.0)]
        keys = [k for k in keys if k[0] <= nxt]
        if keys and keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
    ev(f, "fizz")
def smolder(f0, f1, cells, every=8, size=0.34):
    """thin smoke from the burnt holes (MC smoke particles), only inside shots that show the wall."""
    for k_, f_ in enumerate(range(f0, f1, every)):
        c_ = cells[k_ % len(cells)]
        smoke(f_, V((c_[0], WALL_Y - 0.1, c_[2] + 0.7)), n=2, size=size)
# v2: the charge no longer blows out to white: a 16x16 pixel texture (deep blue rim, cyan ring, pale core) with emission 1.0, so every
# displayed channel stays <= 1 (Standard view) and the colour + pixel detail survive; the point light is much weaker.
_gi = bpy.data.images.new("charge16", 16, 16, alpha=True); _gpx = []
for _y in range(16):
    for _x in range(16):
        d_ = max(abs(_x - 7.5), abs(_y - 7.5))
        if d_ > 6.5:
            c = (0.10, 0.28, 0.75)
        elif d_ > 4.5:
            c = (0.20, 0.62, 0.95) if (_x + _y) % 3 else (0.12, 0.42, 0.85)
        elif d_ > 2.5:
            c = (0.42, 0.85, 1.0)
        else:
            c = (0.78, 0.96, 1.0)
        _gpx += [c[0], c[1], c[2], 1.0]
_gi.pixels = _gpx
M_CHG = bpy.data.materials.new("Charge"); M_CHG.use_nodes = True
_gn = M_CHG.node_tree; _gb = _gn.nodes["Principled BSDF"]
_gt = _gn.nodes.new("ShaderNodeTexImage"); _gt.image = _gi; _gt.interpolation = "Closest"
_gn.links.new(_gt.outputs["Color"], _gb.inputs["Base Color"]); _gn.links.new(_gt.outputs["Color"], _gb.inputs["Emission Color"])
_gb.inputs["Emission Strength"].default_value = 0.85; _gb.inputs["Roughness"].default_value = 0.6
CHG_S = socket(hero, "arm_l", "ChargeSock", (1.0, -0.5, -11.0), (0, 0, 0))
CHG = box("ChargeCore", (0.2, 0.2, 0.2), M_CHG, (0, 0, 0), origin_bottom=False); CHG.parent = CHG_S; CHG.location = (0, 0, 0)
CHG.visible_shadow = False
CHG_LT = mc.point_light((0, 0, 0), energy=0, color=mc.srgb((0.8, 0.92, 1.0)), name="ChargeLight", size=0.1)
CHG_LT.parent = CHG_S; CHG_LT.location = (0, 0, 0)
def charge(f, amt, light=None):
    s_ = 0.05 + 1.05 * amt
    CHG.scale = (s_,) * 3; CHG.keyframe_insert("scale", frame=f)
    CHG.hide_render = amt < 0.02; CHG.keyframe_insert("hide_render", frame=f)
    lkey(CHG_LT, f, 0.3 * (light if light is not None else 160 * amt))
charge(0, 0.0)
def converge(f0, f1, target, n=14, r=1.2, size=0.07, seed=1):
    """white cubes spiral IN to a point (the charging fist)."""
    rnd = random.Random(seed); nxt = cut_after(f0) - 1
    for q in range(n):
        o = box("ChgP", (1, 1, 1), M_CHG, (0, 0, 0), origin_bottom=False); o.visible_shadow = False
        a0 = rnd.uniform(0, 6.283); z0 = rnd.uniform(-0.6, 0.9); s0 = f0 + int(rnd.uniform(0, max(1, f1 - f0 - 10)))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=s0 - 1)
        L_ = 10
        for k in range(0, L_ + 1, 2):
            if s0 + k > nxt:
                break
            t = k / L_
            rr = r * (1 - t); a = a0 + t * 3.2
            o.location = V(target) + V((math.cos(a) * rr, math.sin(a) * rr, z0 * (1 - t)))
            o.scale = (size * (1 - 0.5 * t),) * 3; o.rotation_euler = (k * 0.4, k * 0.3, 0)
            for pr in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(pr, frame=s0 + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=min(nxt, s0 + L_ + 1))
RING_M = flat_mat("ChargeRing", (0.35, 0.75, 1.0), emission=1.2)
def ripple(f, center, r1=2.2, dur=10):
    o = ring_mesh("Ripple", RING_M, 0.9, 1.0); o.location = V(center) + V((0, 0, 0.03))
    o.scale = (0.01,) * 3; o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=f - 1)
    nxt = cut_after(f) - 1
    for k_ in range(dur + 1):
        if f + k_ > nxt:
            break
        t = k_ / dur
        s_ = 0.3 + (r1 - 0.3) * (1 - (1 - t) ** 2)
        o.scale = (s_, s_, 1.0); o.keyframe_insert("scale", frame=f + k_)
    o.scale = (0.01,) * 3; o.keyframe_insert("scale", frame=min(nxt, f + dur + 1))
# ================================================================== STORY (storyboard_v1.md, 45 shots, 56.0 s)
# geography: street y -3..3 (west-east). A's burnt plank wall = x 0..2, street face y 3.5. B's door (-5, 4) faces south, chest at
# (-5, 8). C's window (-4, -4) faces north (baby on a slab behind it). Hill farm + pond at x 18..21, z 5.
NIGHT_KEY = (0.72, 0.8, 1.0)
FIRE_COL = (1.0, 0.62, 0.32)
ST_H = V((1.32, 2.42, 0.0))               # Steve lighting the wall (faces north)
HW = V((1.0, 1.62, 0.0))                  # Herobrine's water spot (faces north), clear of the falling water (y 2.5)
FL_P = V((0.72, -0.2, 0.0))              # where the tossed flint lands: 2 m behind his heels, outside the 1.3 m pickup reach
HB = V((0.8, 1.0, 0.0))                 # Herobrine after stepping back onto the flint
GS = V((-3.4, -2.0, 0.0))                # golem stops here (faces east)
B_IN = V((-5.15, 6.72, 0.0))               # Steve at the chest (faces north)
BD_OUT = V((-5.0, 2.7, 0.0))              # just outside B's door
BD_IN = V((-5.0, 5.0, 0.0))               # just inside B's door
WIN_B = V((-4.0, -4.84, SLAB_TOP))        # baby on the slab behind C's window
C_OUT = V((-3.0, -2.9, 0.0)); C_IN = V((-3.0, -5.2, 0.0))
HILL_P = V((19.55, 2.3, 5.0))             # Herobrine at his pond (pond cells (19,1),(20,1))
H_LAND1 = V((4.7, 0.25, 0.0))
SIT_POSE = dict(leg_r=(-86, 0, 6), leg_l=(-86, 0, -6), arm_r=(-30, 0, 12), arm_l=(-30, 0, -12), body=(6, 0, 0))
SIT_Z = 0.012 + (0.75 * math.cos(R(86)) + 0.125 * math.sin(R(86)) - 0.75) * PSCALE
LIE_Z = 0.29
HAND_LPX = (1.0, -0.5, -10.5)
def hand_pt(rig_loc, yaw, rots, arm="arm_r", pitch=0.0):
    return fk("player", rig_loc, yaw, rots, arm, HAND_PX if arm == "arm_r" else HAND_LPX, pitch=pitch, scale=PSCALE)
def solve(rig_loc, yaw, target, arm="arm_r", rots=None, ry=0.0, rx_rng=(-170, 30), rz_rng=(-70, 70)):
    px = HAND_PX if arm == "arm_r" else HAND_LPX; rots = rots or {}
    best = None
    for st, ra, rb in ((5, rx_rng, rz_rng), (1, None, None), (0.25, None, None)):
        if ra is None:
            a0, a1, b0, b1 = best[1] - st * 6, best[1] + st * 6, best[2] - st * 6, best[2] + st * 6
        else:
            (a0, a1), (b0, b1) = ra, rb
        a = a0
        while a <= a1 + 1e-6:
            b = b0
            while b <= b1 + 1e-6:
                rr = dict(rots); rr[arm] = (a, ry, b)
                d = (fk("player", rig_loc, yaw, rr, arm, px, scale=PSCALE) - V(target)).length
                if best is None or d < best[0]:
                    best = (d, a, b)
                b += st
            a += st
    return (round(best[1], 2), ry, round(best[2], 2))
def lie(rig, f, loc, yaw):
    snap(rig, f, loc=V((loc[0], loc[1], LIE_Z)), yaw=yaw, pitch=-90)
def sit(rig, f, loc, yaw, **extra):
    p_ = dict(SIT_POSE); p_.update(extra)
    snap(rig, f, loc=V((loc[0], loc[1], SIT_Z)), yaw=yaw, pitch=0); rig.key(f, **p_)
def sit_up(rig, f0, dur=8, **extra):
    """from lying on the back to sitting (legs forward), in place."""
    st = _root[rig.name]; p = V(st["loc"]) - fwd(st["yaw"]) * 0.75          # lying root = feet; the hips are 0.75 m behind
    root(rig, f0)
    p_ = dict(SIT_POSE); p_.update(extra)
    root(rig, f0 + dur // 2, loc=V((p.x, p.y, SIT_Z + 0.25)), pitch=-45.0)
    root(rig, f0 + dur, loc=V((p.x, p.y, SIT_Z)), pitch=0.0); rig.key(f0 + dur, **p_)
    rig.key(f0, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))
def stand_up(rig, f0, dur=10, to=None, yaw=None):
    """from sitting to standing (a push up: legs come back under, body leans forward first)."""
    st = _root[rig.name]; p = V(st["loc"]) if to is None else V(to)
    root(rig, f0); rig.key(f0, leg_r=(-86, 0, 6), leg_l=(-86, 0, -6))
    rig.key(f0 + dur // 2, leg_r=(-55, 0, 3), leg_l=(-55, 0, -3), body=(24, 0, 0), arm_r=(-20, 0, 10), arm_l=(-20, 0, -10))
    root(rig, f0 + dur // 2, loc=V((p.x, p.y, -0.06)))
    root(rig, f0 + (3 * dur) // 4, loc=V((p.x, p.y, 0.0)))
    rig.key(f0 + (3 * dur) // 4, leg_r=(-18, 0, 2), leg_l=(-18, 0, -2), body=(12, 0, 0))
    root(rig, f0 + dur, loc=V((p.x, p.y, 0.0)), yaw=yaw if yaw is not None else st["yaw"], pitch=0.0)
    rig.key(f0 + dur, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
def gwalk(f0, f1, p0, p1, yaw=None, period=26, amp=18):
    walk(golem, f0, f1, p0, p1, yaw=yaw, period=period, amp=amp, arms=True, arm_amp=0.45, bob=0.02, lean=0)
def head_shake(rig, f0, n=3, amp=26, per=6, base=(0, 0, 0)):
    for k_ in range(n * 2 + 1):
        a = 0 if k_ in (0, n * 2) else (amp if k_ % 2 else -amp)
        rig.key(f0 + k_ * per // 2, head=(base[0], base[1], base[2] + a))
    ev(f0, "villager_no", {"rig": rig.name})

# ================================================================== initial state
for r_ in RIGS:
    rest(r_, 0)
for r_ in (parent, vD, vA):
    hide(r_, 0, True)
hide(golem, 0, True)
hide(baby, 0, False); hide(steve, 0, False); hide(hero, 0, False)
for hn in DOORS:
    door_set(hn, 0, False)
for o in ALL_ITEMS + BLOCK_ITEMS:
    item_vis(o, 0, False)
item_vis(FLINT_S, 0, True)
FLINT_G.hide_render = True; FLINT_G.keyframe_insert("hide_render", frame=0)
face(0, None); eyes(0, 2.0); sface(0, "smirk")
for v_ in VILLS + [baby]:
    vface(v_, 0, None)
grade(0, (1.0, 1.0, 1.0))
lkey(KEY, 0, 0); lkey(FILL, 0, 0); lkey(CAM_FILL, 0, 0)
lid(CHEST, 0, 0)
snap(hero, 0, loc=HILL_P, yaw=0)
snap(steve, 0, loc=ST_H, yaw=180)
snap(baby, 0, loc=WIN_B, yaw=180)
snap(golem, 0, loc=V((-22, 0.6, 0)), yaw=90)
for r_ in (parent, vD, vA):
    snap(r_, 0, loc=V((0, -40, 0)), yaw=0)
tod(0, "night")
CAMS_LIST = {}

# ================================================================== ACT 1 — THE SPARK
# ---------------- 1 HOOK: a hand with flint & steel enters, strikes: sparks, fire catches the plank and starts to climb
f = S("hook")
T_STRIKE = V((1.02, 3.28, 1.42))                          # flint tip just off the plank face (cell (1,4,1) front at y 3.5)
A_REACH = solve(ST_H, 180, T_STRIKE + V((0.0, -0.12, -0.06)))
A_BACK = solve(ST_H, 180, T_STRIKE + V((0.05, -0.32, -0.02)))
rest(steve, f, arm_r=(-20, 0, 8)); look(steve, f, T_STRIKE, base_yaw=180)
pose(steve, f + 5, arm_r=A_BACK); pose(steve, f + 9, arm_r=A_REACH); pose(steve, f + 11, arm_r=A_BACK); pose(steve, f + 14, arm_r=A_REACH)
pose(steve, f + 18, arm_r=A_BACK); pose(steve, E("hook"), arm_r=A_BACK)
look(steve, f + 10, T_STRIKE, base_yaw=180); look(steve, E("hook"), T_STRIKE + V((0, 0, 0.6)), base_yaw=180)
sparks(f + 9, T_STRIKE, n=6); sparks(f + 14, T_STRIKE, n=10)
ev(f + 9, "flint_use"); ev(f + 14, "flint_use")
F_IGNITE = f + 15
fire_on((1, 1), F_IGNITE); ev(F_IGNITE, "fire_start")
C_HOOK = (V((-0.42, 1.62, 1.02)), V((1.22, 3.3, 1.42)), 30)
shot("hook", C_HOOK[0], C_HOOK[1], *push(C_HOOK[0], C_HOOK[1], 0.06), lens0=C_HOOK[2])
shot_lights("hook", key=(V((1.8, 1.4, 2.4)), V((1.0, 3.4, 1.4)), 160, NIGHT_KEY, None, 50), cfill=(C_HOOK[0] + V((0, -0.2, 0.3)), 6))

# ---------------- 2 SMIRK: Steve, fire key-lighting his face: smirk; glances LEFT toward dark B
f = S("smirk")
ST2 = V((1.55, 2.0, 0.0))
walk(steve, f - 3, f + 6, ST_H, ST2, yaw=near(180, 225), period=12, amp=14, ramp=False, sound=False)
pose(steve, f + 6, arm_r=(-38, 0, 14), arm_l=(0, 0, 0))
look(steve, f + 4, V((1.0, 3.5, 1.6)), base_yaw=225, frm=ST2)
look(steve, f + 16, V((1.0, 3.5, 1.7)), base_yaw=225, frm=ST2)
look(steve, f + 21, headp(V((-5.0, 3.6, 0)), 1.3), base_yaw=225, frm=ST2)
look(steve, E("smirk"), headp(V((-5.0, 3.6, 0)), 1.3), base_yaw=225, frm=ST2)
pose(steve, E("smirk"), arm_r=(-38, 0, 14))
fire_on((0, 1), f + 17)
_c, _l = fcam(ST2 + V((0, 0, 1.3)), 175, 2.9, 24, dz=-0.45, look_dz=0.15)
shot("smirk", _c, _l, lens0=24)
shot_lights("smirk", key=(V((1.0, 2.9, 1.2)), ST2 + V((0, 0, 1.6)), 120, FIRE_COL, None, 60), cfill=(_c + V((0, 0, 0.4)), 4))

# ---------------- 3 GEO: high, looking EAST down the street: B near left, A burning, Steve walking to B, C's lit window, hill + eyes
f = S("geo")
walk(steve, f, f + 26, ST2, BD_OUT, period=14, amp=26)
door("B", f + 26, True, dur=5)
root(steve, f + 28, loc=BD_OUT, yaw=near(yaw_of(steve), 180))
walk(steve, f + 31, f + 41, BD_OUT, BD_IN, yaw=near(yaw_of(steve), 180), period=14, amp=22, ramp=False)
fire_on((2, 1), f + 8); fire_on((1, 2), f + 30)
place(hero, f, HILL_P, 270, arm_r=(-6, 0, 4)); eyes(f, 7.0, light=1.5); face(f, "smile2")
item_vis(BUCKET_H, S("hill"), True)
look(baby, f, V((1.0, 3.5, 1.8)), base_yaw=180, frm=WIN_B)
# v2: closer, lower street-level wide from the west: Steve (>= 12 % of the frame) walks toward the lens past the burning wall into B;
# the hill with Herobrine's glowing eyes stays in the top right. The camera pans with him to B's door (mid key), then holds.
_c, _l = V((-7.0, -1.2, 2.4)), V((0.0, 2.6, 1.4))
shot("geo", _c, _l, V((-7.4, -0.8, 2.3)), V((-4.2, 3.4, 1.3)), lens0=20)
ck(f + 28, V((-7.4, -0.8, 2.3)), V((-4.2, 3.4, 1.3)), 20)
shot_lights("geo", key=(V((-3.5, 0.6, 3.2)), V((-3.0, 2.8, 1.2)), 140, NIGHT_KEY, None, 70), cfill=(V((-6.0, -0.6, 2.8)), 6))

# ---------------- 4 BABY_WIN: inside C beside the window: the baby on the slab, face lit orange; eyeline fire -> Steve entering B
f = S("baby_win")
bface(f, "fear")
look(baby, f, V((1.0, 3.5, 1.9)), base_yaw=180, frm=WIN_B)
look(baby, f + 9, V((1.0, 3.5, 1.9)), base_yaw=180, frm=WIN_B)
look(baby, f + 14, V((-5.0, 4.0, 1.2)), base_yaw=180, frm=WIN_B)
look(baby, E("baby_win"), V((-5.0, 4.0, 1.2)), base_yaw=180, frm=WIN_B)
place(parent, f, V((-5.0, -6.52, 0.5625 + 0.19)), 180); snap(parent, f, loc=V((-5.0, -6.52, 0.5625 + 0.19)), yaw=180, pitch=-90); vface(parent, f, "sleep")
hide(parent, E("baby_win") + 1, True)
ev(f + 4, "villager_sleep")
_c, _l = V((-2.75, -0.6, 1.62)), V((-4.0, -4.62, 1.5))
shot("baby_win", _c, _l, *push(_c, _l, 0.04), lens0=42)
shot_lights("baby_win", key=(V((-2.6, -2.4, 1.9)), WIN_B + V((0, 0, 1.0)), 160, FIRE_COL, None, 30), cfill=(_c + V((0.0, -0.3, 0.2)), 3, (1.0, 0.8, 0.6)))
lkey(INTERIOR["C"], f, 10.0); lkey(INTERIOR["C"], E("baby_win") + 1, 90.0)

# ---------------- 5 CHEST: inside B: Steve opens the chest, an EMERALD in his LEFT hand; flint stays in his RIGHT; grin
f = S("chest")
snap(steve, f, loc=B_IN, yaw=180); rest(steve, f, arm_r=(-38, 0, 14))
lid(CHEST, f + 3, 0); lid(CHEST, f + 9, 1); ev(f + 3, "chest_open")
_t_in = CHEST_C + V((0.05, 0.0, 0.9))
A_IN = solve(B_IN, 180, _t_in, arm="arm_l", rx_rng=(-120, 0))
pose(steve, f + 10, arm_l=(-30, 0, 0)); pose(steve, f + 16, arm_l=A_IN, body=(10, 0, 0)); pose(steve, f + 22, arm_l=A_IN, body=(10, 0, 0))
A_EMSHOW = (-62, 0, -26)
pose(steve, f + 28, arm_l=A_EMSHOW, body=(0, 0, 0))
item_vis(EM_S, f + 21, True); ev(f + 21, "pickup")
look(steve, f, _t_in, base_yaw=180); look(steve, f + 20, _t_in, base_yaw=180)
look(steve, f + 28, hand_pt(B_IN, 180, {"arm_l": A_EMSHOW}, "arm_l") + V((0, 0, 0.05)), base_yaw=180)
sface(f, "smirk"); sface(f + 24, "grin")
pose(steve, E("chest"), arm_l=A_EMSHOW, arm_r=(-38, 0, 14))
_c, _l = V((-6.42, 8.3, 1.35)), V((-5.0, 6.7, 1.3))
shot("chest", _c, _l, lens0=16)
shot_lights("chest", key=(V((-6.6, 5.3, 2.6)), B_IN + V((0, 0, 1.5)), 140, (1.0, 0.78, 0.5), None, 60), cfill=(_c + V((0, 0, 0.3)), 6, (1.0, 0.8, 0.6)))

MOON_FILL_HILL = mc.point_light((21.5, 4.6, 8.4), energy=0, color=mc.srgb((0.7, 0.8, 1.0)), name="HillRim", size=1.0)
lkey(MOON_FILL_HILL, 0, 0.0)
# ---------------- 6 HILL: hilltop farm: Herobrine dips the bucket into his pond (full), straightens, looks at the lit village: soft smile
f = S("hill")
snap(hero, f, loc=HILL_P, yaw=0); face(f, "smile2"); eyes(f, 2.0)
item_vis(BUCKET_H, f, True)
_pond_t = V((19.75, 1.25, 4.95))
pose(hero, f, arm_r=(-40, 0, 8), body=(0, 0, 0)); look(hero, f, _pond_t, base_yaw=0)
pose(hero, f + 6, arm_r=(-56, 0, 6), body=(26, 0, 0), leg_r=(0, 0, 0))
look(hero, f + 6, _pond_t, base_yaw=0, extra=(10, 0, 0))
item_vis(BUCKET_H, f + 11, False); item_vis(WBUCKET_H, f + 11, True); ev(f + 11, "bucket_fill")
pose(hero, f + 14, arm_r=(-56, 0, 6), body=(26, 0, 0))
root(hero, f + 20, loc=HILL_P, yaw=0); pose(hero, f + 20, arm_r=(-24, 0, 8), body=(0, 0, 0))
root(hero, f + 22, loc=HILL_P, yaw=0); root(hero, f + 28, loc=HILL_P, yaw=-60)
look(hero, f + 22, headp(V((0, 0, 0)), 1.0), base_yaw=0)
look(hero, f + 28, headp(V((-2.0, -1.0, 0)), 1.6), base_yaw=-60)
look(hero, E("hill"), headp(V((-2.0, -1.0, 0)), 1.6), base_yaw=-60)
pose(hero, E("hill"), arm_r=(-20, 0, 8))
fire_on((0, 2), f + 2); fire_on((2, 2), f + 30)
# v2: closer and brighter: from his front-left above the wheat (camera on the grass beside the farm); the dip into the pond reads
# from the side-front, the face reads when he straightens and looks toward the village.
_c, _l = V((17.5, 0.5, 6.95)), V((19.55, 2.25, 6.25))
shot("hill", _c, _l, *push(_c, _l, 0.05), lens0=24)
shot_lights("hill", key=(V((17.2, -0.6, 8.2)), HILL_P + V((0, 0, 1.5)), 1500, NIGHT_KEY, None, 45), cfill=(_c + V((0, 0, 0.5)), 70))
lkey(MOON_FILL_HILL, S("hill"), 260.0); lkey(MOON_FILL_HILL, E("hill") + 1, 0.0)

# ---------------- 7 H_ALARM: CU frontal: orange glow flickers on his face from below; smile drops, eyes flare, head snaps to the glow
f = S("h_alarm")
YW = -90.0
snap(hero, f, loc=HILL_P, yaw=YW); rest(hero, f, arm_r=(-20, 0, 8))
look(hero, f, headp(HILL_P + V((-6, 6, 0)), 4.5), base_yaw=YW)
look(hero, f + 9, headp(HILL_P + V((-6, 6, 0)), 4.5), base_yaw=YW)
look(hero, f + 13, V((1.0, 3.0, 1.5)), base_yaw=YW, frm=HILL_P)
look(hero, E("h_alarm"), V((1.0, 3.0, 1.5)), base_yaw=YW, frm=HILL_P)
face(f, "smile2"); face(f + 11, "alarm")
eyes(f, 2.0); eyes(f + 11, 2.0); eyes(f + 14, 3.5)
ev(f + 11, "eye_flare")
_c, _l = fcam(HILL_P + V((0, 0, 1.5)), 180, 2.1, 35, dz=0.0)
shot("h_alarm", _c, _l, *push(_c, _l, 0.05), lens0=35)
shot_lights("h_alarm", key=(HILL_P + V((-1.6, 0.4, 0.4)), HILL_P + V((0, 0, 1.62)), 50, FIRE_COL, None, 50), cfill=(_c + V((0, 0, 0.3)), 3))
for _k in range(0, 30, 3):
    lkey(KEY, f + _k, 110 + (_k * 17 % 60))

# ---------------- 8 H_RUN: wide from above/behind his right shoulder: A's wall in flames below; he sprints down the slope
f = S("h_run")
def hill_z(x, y):
    return float(max(hill_h(int(round(x + dx)), int(round(y + dy))) for dx in (-0.65, 0.0, 0.65) for dy in (-0.45, 0.45)))
P8a, P8b = HILL_P, V((12.6, 1.5, 1.0))
root(hero, f, loc=P8a, yaw=YW); pose(hero, f, arm_r=(-24, 0, 8))
run(hero, f + 3, E("h_run") + 1, P8a, P8b, zf=hill_z, arm_hold=(-35, 0, 10))
look(hero, f, V((1.0, 3.0, 2.0)), base_yaw=YW)
eyes(f, 3.5); face(f, "set")
fire_on((1, 3), f + 4); fire_on((0, 3), f + 18); fire_on((2, 3), f + 30)
# v2: the camera is SOUTH of the street now (v1 looked at the back of house A, so the fire was hidden). It tracks behind his right
# shoulder down the plateau; the look slides from him to the burning wall, so the fire is in frame by mid-shot and he stays >= 1/6.
_hc0, _hc1 = V((22.2, -0.3, 7.2)), V((17.8, -1.2, 6.4))
_fire_pt = V((1.0, 3.3, 1.7))
for _k in range(0, 36, 5):
    _t = _k / 35.0
    _hp = P8a.lerp(P8b, max(0.0, min(1.0, (_k - 3) / 33.0)))
    _hp = V((_hp.x, _hp.y, hill_z(_hp.x, _hp.y) + 1.5))
    _w = 0.02 + 0.6 * _t ** 1.6
    ck(f + _k, _hc0.lerp(_hc1, _t), _hp.lerp(_fire_pt, _w), 24)
ck(E("h_run"), _hc1, P8b.lerp(_fire_pt, 0.62) + V((0, 0, 0.6)), 24)
CAMS["h_run"] = (_hc0, P8a, 24)
shot_lights("h_run", cfill=(_hc0, 0))
# off-screen: down the last terraces and along the street to the fire
P_ST = V((7.2, 1.25, 0.0))
run(hero, E("h_run") + 1, S("water") + 4, P8b, P_ST, zf=hill_z, arm_hold=(-35, 0, 10), sound=False)

# ---------------- 9 IDEA: Steve leans out of B's doorway, emerald in left hand, looks RIGHT: someone runs to the fire; looks at the flint: idea
f = S("idea")
ST9 = V((-5.0, 3.85, 0.0))
snap(steve, f, loc=ST9, yaw=0); rest(steve, f, arm_r=(-20, 0, 0), arm_l=(-30, 0, 0), body=(0, 0, 0))
look(steve, f, headp(V((-2, 1, 0)), 1.4), base_yaw=0)
look(steve, f + 5, headp(V((8.0, 1.2, 0)), 1.5), base_yaw=0)
look(steve, f + 15, headp(V((8.0, 1.2, 0)), 1.5), base_yaw=0)
sface(f, "grin")
A_FLSHOW = (-62, 0, 8)
pose(steve, f + 16, arm_r=(-20, 0, 8)); pose(steve, f + 22, arm_r=A_FLSHOW)
look(steve, f + 23, hand_pt(ST9, 0, {"arm_r": A_FLSHOW}, "arm_r", pitch=0) + V((0, 0, 0.04)), base_yaw=0)
look(steve, E("idea"), hand_pt(ST9, 0, {"arm_r": A_FLSHOW}, "arm_r") + V((0, 0, 0.04)), base_yaw=0)
sface(f + 22, "smirk")
pose(steve, E("idea"), arm_r=A_FLSHOW, arm_l=(-30, 0, 0))
snap(steve, S("water"), loc=V((-5.15, 5.6, 0.0)), yaw=0); rest(steve, S("water"), arm_l=(-30, 0, 0))
_c, _l = fcam(ST9 + V((0, 0, 1.3)), 232, 2.9, 26, dz=-0.45)
shot("idea", _c, _l, lens0=24)
shot_lights("idea", key=(V((-3.0, 1.6, 2.2)), ST9 + V((0, 0, 1.5)), 140, FIRE_COL, None, 50), cfill=(_c + V((0, 0, 0.4)), 6))
# ================================================================== ACT 2 — FRAMED
# ---------------- 10 WATER: Herobrine skids in, aims at the TOP of the flames, places the water: a sheet pours down the wall
f = S("water")
YN = 180.0
run(hero, f + 4, f + 13, P_ST, HW + V((0.25, 0.0, 0)), arm_hold=(-35, 0, 10), ramp=False)
root(hero, f + 13, loc=HW + V((0.25, 0, 0)), yaw=near(yaw_of(hero), 270)); pose(hero, f + 13, body=(-10, 0, 0), arm_r=(-40, 0, 12))
root(hero, f + 16, loc=HW, yaw=near(yaw_of(hero), 270)); root(hero, f + 21, loc=HW, yaw=near(yaw_of(hero), YN))
YN = yaw_of(hero)
pose(hero, f + 16, body=(-4, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0)); pose(hero, f + 21, body=(0, 0, 0))
T_AIM = V((1.0, 3.0, 3.7))
A_AIM = solve(HW, YN, HW + (T_AIM - HW - V((0, 0, 1.4))).normalized() * 0.62 + V((0, 0, 1.4)), rx_rng=(-170, 0))
pose(hero, f + 21, arm_r=(-60, 0, 10)); pose(hero, f + 27, arm_r=A_AIM); pose(hero, E("water"), arm_r=A_AIM)
look(hero, f + 13, V((1.0, 3.5, 2.6)), base_yaw=YN); look(hero, f + 24, T_AIM, base_yaw=YN); look(hero, E("water"), T_AIM, base_yaw=YN)
F_WATER = f + 30
item_vis(WBUCKET_H, F_WATER, False); item_vis(BUCKET_H, F_WATER, True)
water_place(F_WATER)
eyes(f, 3.0); face(f, "set")
_c, _l = V((3.85, -1.25, 0.85)), V((0.9, 2.6, 1.95))
shot("water", _c, _l, lens0=22)
shot_lights("water", key=(V((2.6, 0.0, 3.0)), HW + V((0, 0, 1.4)), 120, NIGHT_KEY, None, 55), cfill=(_c + V((0, 0, 0.5)), 8))

# ---------------- 11 HISS: CU on the wall: under the flowing water each fire hisses out in white steam; burnt HOLES are left
f = S("hiss")
char_vis(f, True)
pose(hero, f, arm_r=A_AIM); pose(hero, E("hiss"), arm_r=(-40, 0, 10))
F_OUT = {3: f + 4, 2: f + 10, 1: f + 17}
for (x_, z_) in FIRE_ORDER:
    fire_off((x_, z_), F_OUT[z_])
for c_ in HOLES:
    plank(c_, F_OUT[c_[2]], False)
for z_, ff in F_OUT.items():
    hiss(ff, V((1.0, 3.2, z_ + 0.4)), n=5, size=0.55)
_c, _l = V((3.1, 0.6, 1.6)), V((0.2, 2.7, 1.7))
shot("hiss", _c, _l, *push(_c, _l, 0.05), lens0=24)
shot_lights("hiss", key=(V((0.4, 1.0, 3.6)), V((1.0, 3.4, 2.0)), 90, NIGHT_KEY, None, 50), cfill=(_c + V((0, 0, 0.3)), 5))

# ---------------- 12 TOSS: Herobrine side-on at the smoking wall; Steve sneaks out and tosses the flint behind his heels
f = S("toss")
pose(hero, f, arm_r=(-30, 0, 10)); look(hero, f, V((1.0, 3.5, 2.0)), base_yaw=YN); look(hero, E("toss"), V((1.0, 3.5, 1.6)), base_yaw=YN)
face(f, "set"); eyes(f, 2.6)
smolder(f, E("toss"), HOLES, every=7)
ST12a, ST12b, ST12c = V((-5.0, 4.4, 0.0)), V((-4.2, 2.3, 0.0)), V((-2.45, 0.62, 0.0))
_s12 = V((-5.0, 3.05, 0.0))
snap(steve, f, loc=ST12a, yaw=0); rest(steve, f, arm_r=(-20, 0, 0), arm_l=(-30, 0, 0), body=(SNEAK, 0, 0))
sneak_walk(steve, f + 1, f + 7, ST12a, _s12, yaw=0)
sneak_walk(steve, f + 7, f + 12, _s12, ST12b, yaw=near(0, yaw_to(_s12, ST12b)))
sneak_walk(steve, f + 12, f + 25, ST12b, ST12c, yaw=near(20, yaw_to(ST12b, ST12c)))
Y12 = near(yaw_of(steve), yaw_to(ST12c, FL_P))
root(steve, f + 27, loc=ST12c, yaw=Y12)
pose(steve, f + 25, body=(SNEAK, 0, 0), arm_r=(-20, 0, 8), arm_l=(-30, 0, -8))
look(steve, f + 25, headp(HW, 1.5), base_yaw=Y12, frm=ST12c)
F_TOSS = f + 31
pose(steve, F_TOSS - 4, arm_r=(-15, 0, 10), body=(SNEAK, 0, 0)); pose(steve, F_TOSS, arm_r=(-80, 0, 6), body=(SNEAK + 4, 0, 0))
pose(steve, F_TOSS + 5, arm_r=(-40, 0, 8))
item_vis(FLINT_S, F_TOSS + 1, False)
_h0 = hand_pt(ST12c, Y12, {"arm_r": (-80, 0, 6), "body": (SNEAK + 4, 0, 0)})
FLINT_G.hide_render = False; FLINT_G.keyframe_insert("hide_render", frame=F_TOSS + 1)
F_LAND = F_TOSS + 11
for k_ in range(0, 11):
    t = k_ / 10.0
    p = _h0.lerp(FL_P + V((0, 0, 0.18)), t); p.z = _h0.z + (0.18 - _h0.z) * t + 1.0 * t * (1 - t) * 1.6
    okey(FLINT_G, F_TOSS + 1 + k_, loc=p, rot=(0, 0, k_ * 28))
ev(F_LAND, "item_land")
ground_item(FLINT_G, F_LAND + 1, S("scoop") + 28, FL_P, phase=0.0)
sneak_walk(steve, F_TOSS + 8, E("toss"), ST12c, ST12c + (ST12b - ST12c) * 0.55, yaw=near(Y12, yaw_to(ST12c, ST12b)))
_c, _l = V((-4.2, -0.8, 1.6)), V((-0.3, 1.6, 0.6))
shot("toss", _c, _l, lens0=24)
shot_lights("toss", key=(V((-1.0, -1.5, 2.6)), V((-1.0, 1.2, 1.0)), 260, NIGHT_KEY, None, 70), cfill=(_c + V((0, 0, 0.6)), 10))

# ---------------- 13 INSERT: ground-level: the flint & steel bobbing and spinning on the path; behind it his legs and the holed wall
f = S("insert")
pose(hero, f, arm_r=(-30, 0, 10)); look(hero, f, V((1.0, 3.5, 1.6)), base_yaw=YN)
smolder(f, E("insert"), HOLES, every=8)
ST13 = ST12c + (ST12b - ST12c) * 0.55
sneak_walk(steve, f, f + 14, ST13, ST12b, yaw=near(yaw_of(steve), yaw_to(ST13, ST12b)))
sneak_walk(steve, f + 14, E("insert"), ST12b, V((-4.9, 2.7, 0.0)), yaw=near(yaw_of(steve), yaw_to(ST12b, V((-4.9, 2.7, 0.0)))))
_c, _l = V((0.42, -2.05, 0.16)), V((0.86, 1.2, 0.62))
shot("insert", _c, _l, *push(_c, _l, 0.08), lens0=28)
shot_lights("insert", key=(V((-0.6, -1.2, 1.6)), FL_P + V((0, 0, 0.2)), 260, NIGHT_KEY, None, 40), cfill=(_c + V((0, 0, 0.3)), 10))

# ---------------- 14 PATROL: Steve smirks toward Herobrine; heavy iron steps; far behind him the golem walks in on patrol; he slips inside
f = S("patrol")
ST14 = V((-4.9, 2.7, 0.0))
snap(steve, f, loc=ST14, yaw=80); rest(steve, f, arm_l=(-30, 0, -8), arm_r=(-10, 0, 6))
look(steve, f, headp(HW, 1.4), base_yaw=80, frm=ST14); sface(f, "smirk")
look(steve, f + 7, headp(HW, 1.4), base_yaw=80, frm=ST14)
look(steve, f + 10, headp(V((-14.0, 0.4, 0)), 2.0), base_yaw=80, frm=ST14)
look(steve, f + 16, headp(V((-14.0, 0.4, 0)), 2.0), base_yaw=80, frm=ST14)
sface(f + 13, "fear")
root(steve, f + 17, loc=ST14, yaw=80); root(steve, f + 20, loc=ST14, yaw=near(80, 180))
look(steve, f + 19, headp(V((-5, 6, 0)), 1.5), base_yaw=180, frm=ST14)
walk(steve, f + 20, f + 23, ST14, V((-5.0, 3.0, 0.0)), yaw=near(80, 180), period=8, amp=30, ramp=False)
walk(steve, f + 23, f + 29, V((-5.0, 3.0, 0.0)), BD_IN, yaw=near(80, 180), period=8, amp=30, ramp=False)
door("B", f + 26, False, dur=4)
hide(steve, E("patrol") + 1, True)
G_IN = V((-11.6, -1.7, 0.0))          # v2: starts closer + further south, so it reads beside Steve (not behind him)
hide(golem, f, False); snap(golem, f, loc=G_IN, yaw=90); rest(golem, f)
YG_IN = yaw_to(G_IN, GS)
gwalk(f, S("g_stop") + 8, G_IN, GS, yaw=YG_IN, period=26)
ev(f + 3, "golem_step_far"); ev(f + 16, "golem_step_far")
# v2: longer lens from the alley beside B: Steve (smirking toward Herobrine) on the right, the golem walking in behind him on the
# left, big enough to read (~25 %), never covered by Steve.
_c, _l = V((-2.1, 3.9, 1.7)), V((-6.8, 1.0, 1.7))
shot("patrol", _c, _l, lens0=34)
shot_lights("patrol", key=(V((-3.0, 1.5, 2.4)), ST14 + V((0, 0, 1.5)), 120, FIRE_COL, None, 50), cfill=(_c + V((0, 0, 0.3)), 6))

# ---------------- 15 SCOOP: he scoops the water back up (bucket refills, the flow drains); hotbar switch; steps back onto the flint
f = S("scoop")
T_SC = V((1.0, 2.75, 0.35))
A_SC = solve(HW, YN, HW + (T_SC - HW - V((0, 0, 1.4))).normalized() * 0.62 + V((0, 0, 1.4)), rx_rng=(-120, 10))
pose(hero, f, arm_r=(-30, 0, 10), body=(0, 0, 0)); look(hero, f, T_SC + V((0, 0, 0.6)), base_yaw=YN)
pose(hero, f + 6, arm_r=A_SC, body=(18, 0, 0)); look(hero, f + 6, T_SC, base_yaw=YN)
F_SCOOP = f + 8
water_pickup(F_SCOOP)
item_vis(BUCKET_H, F_SCOOP, False); item_vis(WBUCKET_H, F_SCOOP, True)
pose(hero, f + 13, arm_r=(-30, 0, 10), body=(0, 0, 0))
item_vis(WBUCKET_H, f + 17, False); ev(f + 17, "hotbar")
pose(hero, f + 17, arm_r=(-8, 0, 6))
walk(hero, f + 19, f + 30, HW, HB, yaw=YN, period=14, amp=-16, lean=-2, ramp=False, arm_hold=None)
look(hero, f + 20, V((1.0, 3.5, 1.8)), base_yaw=YN, frm=HB); look(hero, E("scoop"), V((1.0, 3.5, 1.8)), base_yaw=YN, frm=HB)
F_PICK = f + 31
_hp = hand_pt(HB, YN, {"arm_r": (-8, 0, 6)})
okey(FLINT_G, F_PICK - 2, loc=FL_P + V((0, 0, 0.2)))
okey(FLINT_G, F_PICK, loc=_hp)
FLINT_G.hide_render = True; FLINT_G.keyframe_insert("hide_render", frame=F_PICK + 1)
item_vis(FLINT_H, F_PICK + 1, True); ev(F_PICK, "pickup")
smolder(f, E("scoop"), HOLES, every=9)
_c, _l = V((-0.9, 2.35, 2.9)), V((1.0, 0.95, 0.8))
shot("scoop", _c, _l, lens0=24)
shot_lights("scoop", key=(V((2.6, 0.2, 3.0)), HW + V((0, 0, 1.2)), 110, NIGHT_KEY, None, 55), cfill=(_c + V((0, 0, 0.3)), 8))

# ---------------- 16 PICKUP: MCU high 3/4 from his right: the flint in his hand; he turns it over, puzzled; looks up the street LEFT
f = S("pickup")
A_FL = (-60, 0, 28)
pose(hero, f, arm_r=(-8, 0, 6)); pose(hero, f + 6, arm_r=A_FL)
pose(hero, f + 13, arm_r=(-60, 22, 28)); pose(hero, f + 19, arm_r=(-60, -18, 28)); pose(hero, f + 24, arm_r=A_FL)
_fp = hand_pt(HB, YN, {"arm_r": A_FL})
look(hero, f, V((1.0, 3.5, 1.5)), base_yaw=YN); look(hero, f + 6, _fp, base_yaw=YN); look(hero, f + 22, _fp, base_yaw=YN)
look(hero, f + 28, headp(V((-6.0, 0.6, 0)), 1.9), base_yaw=YN); look(hero, E("pickup"), headp(V((-6.0, 0.6, 0)), 1.9), base_yaw=YN)
face(f, None); face(f + 8, "puzzle"); eyes(f, 2.6)
pose(hero, E("pickup"), arm_r=A_FL)
_c, _l = fcam(HB + V((0, 0, 1.25)), 40, 2.9, 28, dz=0.5)
shot("pickup", _c, _l, lens0=28)
shot_lights("pickup", key=(V((2.4, -0.6, 2.6)), HB + V((0, 0, 1.5)), 140, NIGHT_KEY, None, 50), cfill=(_c + V((0, 0, 0.3)), 6))

# ---------------- 17 G_STOP: low at knee height, front 3/4: the golem stops dead mid-step; its head turns to him
f = S("g_stop")
look(golem, f, headp(GS + fwd(YG_IN) * 6, 2.4), base_yaw=YG_IN)
look(golem, f + 10, headp(GS + fwd(YG_IN) * 6, 2.4), base_yaw=YG_IN)
look(golem, f + 16, headp(HB, 1.5), base_yaw=YG_IN, frm=GS)
look(golem, E("g_stop"), headp(HB, 1.5), base_yaw=YG_IN, frm=GS)
pose(hero, f, arm_r=A_FL); look(hero, f, headp(GS, 2.3), base_yaw=YN); face(f, "puzzle")
_c, _l = fcam(GS + V((0, 0, 1.5)), YG_IN - 90 + 35, 4.3, 20, dz=-1.05, look_dz=0.25)
shot("g_stop", _c, _l, lens0=20)
shot_lights("g_stop", key=(V((-1.2, -1.6, 3.0)), GS + V((0, 0, 1.8)), 260, NIGHT_KEY, None, 55), cfill=(_c + V((0, 0, 0.4)), 18))

# ---------------- 18 G_POV: the golem's view: Herobrine centre, white eyes, flint in hand, the holed smoking wall behind
f = S("g_pov")
YHW = near(YN, yaw_to(HB, GS))
root(hero, f, loc=HB, yaw=YN); root(hero, f + 6, loc=HB, yaw=YHW)
pose(hero, f, arm_r=A_FL); pose(hero, f + 6, arm_r=(-30, 0, 12))
look(hero, f + 6, headp(GS, 2.4), base_yaw=YHW); look(hero, E("g_pov"), headp(GS, 2.4), base_yaw=YHW)
face(f, None); eyes(f, 3.2)
smolder(f, E("g_pov"), HOLES, every=4, size=0.55)
_gc = GS + (HB - GS).normalized() * 0.9 + V((0, 0, 2.62))
_gl = HB + V((-0.35, 0.55, 1.45))
shot("g_pov", _gc, _gl, _gc + (_gl - _gc).normalized() * 0.15, _gl, lens0=33)
shot_lights("g_pov", key=(V((-1.2, -1.2, 2.6)), HB + V((0, 0, 1.4)), 120, NIGHT_KEY, None, 40), cfill=(_gc + V((0, 0, 0.2)), 10))

# ---------------- 19 UNDERSTAND: CU from his LEFT: he looks from the golem down to the flint: he understands; lifts his empty LEFT palm
f = S("understand")
A_PALM = (-82, 0, -8)
pose(hero, f, arm_r=(-30, 0, 12), arm_l=(0, 0, 0)); face(f, None)
look(hero, f, headp(GS, 2.4), base_yaw=YHW)
_fp2 = hand_pt(HB, YHW, {"arm_r": (-30, 0, 12)})
look(hero, f + 7, _fp2, base_yaw=YHW); look(hero, f + 13, _fp2, base_yaw=YHW); face(f + 9, "sad")
look(hero, f + 18, headp(GS, 2.4), base_yaw=YHW); pose(hero, f + 18, arm_l=(-30, 0, -6)); pose(hero, f + 24, arm_l=A_PALM)
look(hero, E("understand"), headp(GS, 2.4), base_yaw=YHW); pose(hero, E("understand"), arm_l=A_PALM, arm_r=(-30, 0, 12))
face(f + 18, "alarm")
ev(f + 20, "golem_step")
_c, _l = fcam(HB + V((0, 0, 1.4)), YHW - 90 - 42, 2.3, 32, dz=0.05)
shot("understand", _c, _l, lens0=35)
shot_lights("understand", key=(HB + V((-1.4, -1.4, 2.4)), HB + V((0, 0, 1.6)), 120, NIGHT_KEY, None, 45), cfill=(_c + V((0, 0, 0.3)), 5))
# ================================================================== ACT 3 — THE BEATING
G_ATK = HB - V((1.95, 0.0, 0.0)) + V((0, 0.02, 0))
# ---------------- 20 CHARGE_G: low behind Herobrine's left leg: the golem CHARGES toward the lens: three heavy strides
f = S("charge_g")
YG_CH = yaw_to(GS, G_ATK)
walk(golem, f + 1, E("charge_g") - 4, GS, G_ATK, yaw=YG_CH, period=18, amp=30, arms=True, arm_amp=0.5, bob=0.03, lean=6)
root(golem, E("charge_g") - 4, loc=G_ATK, yaw=YG_CH); root(golem, E("charge_g"), loc=G_ATK, yaw=90)
for k_ in (f + 5, f + 14, f + 23):
    ev(k_, "golem_step_heavy")
shake(E("charge_g") - 4, 3, 0.03)
look(golem, f, headp(HB, 1.6), base_yaw=YG_CH, frm=GS); look(golem, E("charge_g"), headp(HB, 1.6), base_yaw=90, frm=G_ATK)
pose(hero, f, arm_l=A_PALM, arm_r=(-30, 0, 12)); look(hero, f, headp(GS, 2.4), base_yaw=YHW)
YHC = near(YHW, 270)
root(hero, f + 8, loc=HB, yaw=YHW); root(hero, f + 20, loc=HB, yaw=YHC)
pose(hero, f + 14, arm_l=(-60, 0, -10), body=(-6, 0, 0)); look(hero, E("charge_g"), headp(G_ATK, 2.4), base_yaw=YHC)
face(f, "alarm")
_c, _l = V((2.4, 0.2, 0.45)), V((-1.6, 0.41, 1.5))
shot("charge_g", _c, _l, lens0=20)
shot_lights("charge_g", key=(V((-0.6, -2.0, 3.0)), V((-2.0, 0.5, 1.6)), 300, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.5)), 14))

# ---------------- 21 FLING1: profile ~4 m: arms dip -> swing UP -> Herobrine launches high (hurt tint 3 f); the flint stays in his hand
f = S("fling1")
F_HIT1 = f + 9
root(golem, f, loc=G_ATK, yaw=90)
gfling(F_HIT1, hero, H_LAND1, h=3.0, dur=25, end_pitch=-90, land_z=LIE_Z, hurt=H_HURT, shake_amt=0.06)
pose(hero, F_HIT1 - 4, arm_l=(-60, 0, -10), arm_r=(-30, 0, 12), body=(-6, 0, 0)); pose(hero, F_HIT1 - 1, arm_l=(-14, 0, -4), arm_r=(-14, 0, 6), body=(-10, 0, 0))
pose(hero, F_HIT1 + 3, arm_l=(-150, 0, -20), arm_r=(-150, 0, 20), leg_r=(18, 0, 0), leg_l=(-12, 0, 0), body=(0, 0, 0))
face(F_HIT1, "hurt"); ev(F_HIT1 + 1, "player_hurt")
_c, _l = V((-0.1, -4.6, 1.05)), V((-0.1, 0.5, 2.15))
shot("fling1", _c, _l, lens0=22)
shot_lights("fling1", key=(V((-0.1, -2.6, 3.4)), V((-0.1, 0.5, 1.6)), 420, NIGHT_KEY, None, 70), cfill=(_c + V((0, 0, 0.6)), 14))

# ---------------- 22 LAND1: wide at ground level: he SLAMS down 5 m away; dirt burst; he skids; flint still in hand
f = S("land1")
F_L1 = F_HIT1 + 25
pose(hero, F_L1 - 2, arm_l=(-150, 0, -20), arm_r=(-150, 0, 20), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
pose(hero, F_L1 + 2, arm_l=(-170, 0, -14), arm_r=(-170, 0, 14), leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
pose(hero, F_HIT1 + 6, head=(10, 0, 0))
H_SKID = H_LAND1 + V((0.42, -0.03, 0))
root(hero, F_L1 + 7, loc=V((H_SKID.x, H_SKID.y, LIE_Z)))
dirt_burst(F_L1, H_LAND1 + V((-0.6, 0, 0.05)), n=18); shake(F_L1, 5, 0.05)
flash(H_HURT, F_L1, hold=2, amt=0.25)
ev(F_L1, "big_fall"); ev(F_L1 + 1, "player_hurt")
look(golem, f, headp(H_LAND1, 0.4), base_yaw=90)
_c, _l = V((8.4, -1.0, 1.45)), V((4.9, 0.2, 0.35))
shot("land1", _c, _l, lens0=20)
shot_lights("land1", key=(V((6.0, -2.0, 2.8)), H_LAND1 + V((0, 0, 0.4)), 750, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.5)), 10))

# ---------------- 23 ST_FLINCH: inside B: Steve at the chest flinches at the muffled thud... grins and keeps taking
f = S("st_flinch")
hide(steve, f, False); snap(steve, f, loc=B_IN, yaw=180); rest(steve, f, arm_l=A_IN, body=(10, 0, 0))
door_set("B", f, False)
look(steve, f, CHEST_C + V((0, 0, 0.9)), base_yaw=180); sface(f, "grin")
look(steve, f + 3, headp(V((-5.0, 2.0, 0)), 1.5), base_yaw=180, extra=(0, 0, 0)); pose(steve, f + 3, body=(-6, 0, 0), arm_l=(-40, 0, -10))
sface(f + 3, "fear")
look(steve, f + 12, headp(V((-5.0, 2.0, 0)), 1.5), base_yaw=180)
sface(f + 15, "grin")
look(steve, f + 18, CHEST_C + V((0, 0, 0.9)), base_yaw=180); pose(steve, f + 18, body=(10, 0, 0), arm_l=A_IN)
pose(steve, f + 24, arm_l=A_IN); pose(steve, E("st_flinch"), arm_l=A_EMSHOW, body=(0, 0, 0))
ev(f + 1, "muffled_fall"); ev(f + 24, "pickup")
_c, _l = V((-6.55, 7.55, 2.45)), V((-5.0, 6.6, 1.35))
shot("st_flinch", _c, _l, lens0=22)
shot_lights("st_flinch", key=(V((-6.6, 5.3, 2.6)), B_IN + V((0, 0, 1.5)), 140, (1.0, 0.78, 0.5), None, 60), cfill=(_c + V((0, 0, 0.3)), 6, (1.0, 0.8, 0.6)))
hide(steve, E("st_flinch") + 1, True)

# ---------------- 24 WAKE: high over the street: the crash wakes the village: doors swing open, villagers stare at him (flint in hand)
f = S("wake")
A_DOOR_IN = V((4.0, 4.55, 0.0)); D_DOOR_IN = V((5.0, -4.55, 0.0)); C_DOOR_IN = V((-3.0, -4.55, 0.0))
door("D", f + 3, True, dur=5); door("C", f + 10, True, dur=5)
place(vD, f + 9, D_DOOR_IN + V((0.12, 0.2, 0)), 180); vface(vD, f, "fear"); look(vD, f + 10, headp(H_SKID, 0.3), base_yaw=180)
place(parent, f + 16, C_DOOR_IN + V((0.12, 0, 0)), 180); vface(parent, f, "fear"); look(parent, f + 17, headp(H_SKID, 0.3), base_yaw=180)
ev(f + 16, "villager_no", {"rig": "VillagerD"})
look(baby, f, headp(H_SKID, -0.6), base_yaw=180, frm=WIN_B); bface(f, "fear")
_c, _l = V((6.0, 2.1, 1.5)), V((4.6, -4.0, 1.2))
shot("wake", _c, _l, lens0=22)
shot_lights("wake", key=(V((5.6, -1.2, 3.0)), V((5.0, -4.3, 1.3)), 550, NIGHT_KEY, None, 50), cfill=(_c + V((0, 0, 0.6)), 20))

# ---------------- 25 H_RISE: low from his front-left: he pushes himself up; eyes flare; his LEFT fist clenches and CHARGES
f = S("h_rise")
sit_up(hero, f + 1, dur=7)
H_UP = H_SKID - fwd(yaw_of(hero)) * 0.4
stand_up(hero, f + 9, dur=10, to=H_UP, yaw=yaw_of(hero))
YH2 = yaw_of(hero)
look(hero, f + 10, headp(G_ATK, 2.3), base_yaw=YH2, frm=H_UP); face(f + 8, "set")
eyes(f, 2.0); eyes(f + 20, 2.0); eyes(f + 24, 4.0)
A_FIST1 = (-95, 0, -4)
pose(hero, f + 21, arm_l=(-10, 0, -6)); pose(hero, f + 27, arm_l=A_FIST1)
pose(hero, E("h_rise"), arm_l=A_FIST1, arm_r=(-20, 0, 10))
_fist = hand_pt(H_UP, YH2, {"arm_l": A_FIST1}, "arm_l")
charge(f + 22, 0.0); charge(f + 32, 0.8, light=60)       # v2: weaker light (no white hot spot on the arm)
converge(f + 22, E("h_rise"), _fist, n=10, r=0.7, size=0.04, seed=3)
ripple(f + 26, H_UP, r1=2.4, dur=8)
ev(f + 23, "beacon_build")
_c, _l = fcam(H_UP + V((0, 0, 1.15)), YH2 - 90 + 32, 3.3, 22, dz=-0.55)
shot("h_rise", _c, _l, lens0=22)
shot_lights("h_rise", key=(H_UP + V((-1.2, -1.4, 2.6)), H_UP + V((0, 0, 1.4)), 160, NIGHT_KEY, None, 50), cfill=(_c + V((0, 0, 0.4)), 8))

# ---------------- 26 FIST_POV: his POV over the glowing left fist: the golem steps in; behind it the baby's mother backs away from her door
f = S("fist_pov")
G2 = V((H_UP.x - 1.82, H_UP.y + 0.05, 0.0))
G2W = G_ATK + (G2 - G_ATK) * 0.55
gwalk(f + 2, f + 31, G_ATK, G2W, yaw=90, period=24)
look(golem, f, headp(H_UP, 1.6), base_yaw=90)
pose(hero, f, arm_l=A_FIST1); charge(f, 0.85, light=190)
snap(parent, f, loc=C_DOOR_IN, yaw=180); snap(vD, f, loc=D_DOOR_IN + V((0.0, 0.2, 0)), yaw=180)    # v2: arms clear of the jambs
walk(parent, f + 10, f + 26, C_DOOR_IN, C_DOOR_IN + V((0.0, -1.0, 0)), yaw=180, period=14, amp=14, arms=False, lean=-4, sound=False)
hide(parent, f + 27, True)
look(vD, f, headp(H_UP, 1.4), base_yaw=180)
ev(f + 8, "golem_step")
_fh = V((_fist.x - H_UP.x, _fist.y - H_UP.y, 0.0))
_fwd = V((G2.x - H_UP.x, G2.y - H_UP.y, 0.0)).normalized()
_side = (_fh - _fwd * _fh.dot(_fwd)).normalized()
_eye = _fist - _fwd * 0.75 + _side * 0.32 + V((0, 0, 0.22))
shot("fist_pov", _eye, G2 + V((0, 0, 1.3)), lens0=24)
shot_lights("fist_pov", key=(V((0.5, -2.5, 3.0)), G2W + V((0, 0, 1.8)), 300, NIGHT_KEY, None, 60), cfill=(_eye + V((0.2, 0, 0.3)), 4))

# ---------------- 27 RESTRAINT: frontal MCU, slow push-in: the charged fist beside his face; brows soften, glow fades; he lowers the hand
f = S("restraint")
A_FIST2 = (-132, 0, 24)
pose(hero, f, arm_l=A_FIST2); pose(hero, f + 18, arm_l=A_FIST2)
charge(f, 1.0, light=230); charge(f + 14, 1.0, light=230); charge(f + 30, 0.0, light=0)
eyes(f, 4.0); eyes(f + 14, 4.0); eyes(f + 30, 2.0)
face(f, "set"); face(f + 16, "sad")
look(hero, f, headp(G2W, 2.3), base_yaw=YH2); look(hero, f + 14, headp(G2W, 2.3), base_yaw=YH2)
look(hero, f + 22, headp(V((-3.0, -4.0, 0)), 1.4), base_yaw=YH2); look(hero, f + 30, headp(G2W, 2.0), base_yaw=YH2)
pose(hero, f + 34, arm_l=(-70, 0, -14)); pose(hero, E("restraint"), arm_l=(-12, 0, -6))
look(hero, E("restraint"), headp(G2W, 2.1), base_yaw=YH2)
ev(f + 16, "beacon_off")
gwalk(f, f + 36, G2W, G2, yaw=90, period=24)
look(golem, E("restraint"), headp(H_UP, 1.6), base_yaw=90)
_fc = H_UP + V((0, 0, 1.62))
_c, _l = fcam(_fc + V((0, 0, -0.1)), YH2 - 90 + 22, 2.4, 28, dz=0.02)
shot("restraint", _c, _l, *push(_c, _l, 0.1), lens0=28)
shot_lights("restraint", key=(H_UP + V((-1.4, 1.2, 2.4)), _fc, 90, NIGHT_KEY, None, 45), cfill=(_c + V((0, 0, 0.3)), 4))

# ---------------- 28 BLOW2: high from behind-left: the second blow; he doesn't defend; short fling; he lands sitting, propped on his LEFT hand
f = S("blow2")
F_HIT2 = f + 9
H_DOWN = V((H_UP.x + 1.85, H_UP.y - 0.1, 0.0))
golem.key(f, arm_r=(-20, 0, 5), arm_l=(-20, 0, -5))
golem.key(F_HIT2 - 9, arm_r=(0, 0, 6), arm_l=(0, 0, -6), body=(0, 0, 0))
golem.key(F_HIT2 - 4, arm_r=(26, 0, 9), arm_l=(26, 0, -9), body=(8, 0, 0))
golem.key(F_HIT2, arm_r=(-70, 0, 9), arm_l=(-70, 0, -9), body=(-4, 0, 0))
golem.key(F_HIT2 + 4, arm_r=(-118, 0, 9), arm_l=(-118, 0, -9), body=(-8, 0, 0))
golem.key(F_HIT2 + 16, arm_r=(-20, 0, 5), arm_l=(-20, 0, -5), body=(0, 0, 0))
flash(H_HURT, F_HIT2); shake(F_HIT2, 5, 0.045); ev(F_HIT2, "golem_attack", {"victim": "Herobrine"}); ev(F_HIT2 + 1, "player_hurt")
face(F_HIT2, "hurt")
root(hero, F_HIT2 - 1, loc=H_UP, yaw=YH2)
root(hero, F_HIT2 + 4, loc=H_UP + (H_DOWN - H_UP) * 0.45 + V((0, 0, 0.75)), yaw=YH2, pitch=-24)
H_DOWN_S = V((H_DOWN.x, H_DOWN.y, SIT_Z))
A_PROP = (38, 0, 14)
root(hero, F_HIT2 + 9, loc=H_DOWN_S, yaw=YH2, pitch=0)
pose(hero, F_HIT2 - 1, arm_l=(-12, 0, -6), arm_r=(-30, 0, 12), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
pose(hero, F_HIT2 + 4, arm_l=(-110, 0, -20), arm_r=(-110, 0, 20), leg_r=(-40, 0, 6), leg_l=(-30, 0, -6), body=(10, 0, 0))
pose(hero, F_HIT2 + 9, leg_r=(-86, 0, 6), leg_l=(-86, 0, -6), arm_l=A_PROP, arm_r=(-30, 0, 14), body=(-10, 0, 0))
pose(hero, E("blow2"), leg_r=(-86, 0, 6), leg_l=(-86, 0, -6), arm_l=A_PROP, arm_r=(-30, 0, 14), body=(-10, 0, 0))
dirt_burst(F_HIT2 + 9, H_DOWN + V((0, 0, 0.05)), n=10); ev(F_HIT2 + 9, "land_hard")
look(hero, F_HIT2 + 12, headp(G2, 2.0), base_yaw=YH2, frm=H_DOWN_S); look(hero, E("blow2"), headp(G2, 2.0), base_yaw=YH2, frm=H_DOWN_S)
root(golem, f, loc=G2W, yaw=90); root(golem, F_HIT2 - 6, loc=G2, yaw=90)
_c, _l = V((8.6, -3.0, 3.9)), V((5.5, 0.2, 0.6))
shot("blow2", _c, _l, lens0=22)
shot_lights("blow2", key=(V((6.5, -1.0, 4.0)), H_DOWN + V((0, 0, 0.6)), 380, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.5)), 16))

# ---------------- 29 C_DOOR: low on C's open door from the street east: the BABY darts out and sprints toward them
f = S("c_door")
B29a, B29b = C_DOOR_IN + V((0, 0.05, 0)), V((-2.6, -2.0, 0.0))
B29c = V((1.6, -1.3, 0.0))
hide(baby, f, False); snap(baby, f, loc=B29a, yaw=180); bface(f, "stern")
rest(baby, f, arms=(-43, 0, 0))
bwalk(f + 2, f + 12, B29a, B29b, period=6, amp=34)
bwalk(f + 12, E("c_door") + 2, B29b, B29c, period=6, amp=34)
look(baby, f + 6, headp(H_DOWN, 0.6), base_yaw=yaw_to(B29b, B29c), frm=B29b)
# v2: the mother is in the doorway (she follows the baby to the threshold, fearful, watching it go); the camera sits NORTH of the
# baby's path (v1's camera stood on the path, so the baby ran into the lens) and closer to the door, so both read.
M29a, M29b = C_DOOR_IN + V((0.0, -1.0, 0.0)), C_DOOR_IN + V((0.0, -0.12, 0.0))
snap(vD, f, loc=D_DOOR_IN + V((0.0, 0.2, 0)), yaw=180)     # v2: arms clear of the door jamb
hide(parent, f, False); snap(parent, f, loc=M29a, yaw=180); rest(parent, f); vface(parent, f, "fear")
look(parent, f, headp(B29a + V((0, 1.0, 0)), 0.8), base_yaw=180, frm=M29a)
walk(parent, f + 6, f + 18, M29a, M29b, yaw=180, period=14, amp=14, arms=False, sound=False)
look(parent, f + 14, headp(B29b, 0.6), base_yaw=180, frm=M29b)
look(parent, E("c_door"), headp(B29c, 0.6), base_yaw=180, frm=M29b)
hide(parent, E("c_door") + 1, True)
_c, _l = V((-2.55, -0.55, 1.1)), V((-2.85, -4.0, 1.0))
shot("c_door", _c, _l, V((-2.5, -0.55, 1.08)), V((-2.6, -3.9, 0.95)), lens0=24)
shot_lights("c_door", key=(V((-1.0, -1.6, 2.6)), V((-2.8, -3.0, 0.8)), 220, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.4)), 10))

# ---------------- 30 HEAD_SHAKE: the golem's arms rise for a THIRD blow; the baby stops between them, faces it, SHAKES ITS HEAD
f = S("head_shake")
G3 = V((H_DOWN.x - 2.45, H_DOWN.y + 0.05, 0.0))
B30 = V((H_DOWN.x - 1.08, H_DOWN.y + 0.02, 0.0))
gwalk(f, f + 12, G2, G3, yaw=90, period=24)
golem.key(f + 6, arm_r=(-10, 0, 6), arm_l=(-10, 0, -6))
golem.key(f + 12, arm_r=(-150, 0, 10), arm_l=(-150, 0, -10), body=(-6, 0, 0))
golem.key(f + 31, arm_r=(-150, 0, 10), arm_l=(-150, 0, -10), body=(-6, 0, 0))
golem.key(E("head_shake"), arm_r=(-8, 0, 4), arm_l=(-8, 0, -4), body=(0, 0, 0))
_b30w = V((B30.x - 0.3, -1.3, 0.0))
bwalk(f, f + 12, B29c, _b30w, period=6, amp=34)
bwalk(f + 12, f + 17, _b30w, B30, period=6, amp=34)
YB30 = near(yaw_of(baby), 270)
root(baby, f + 17, loc=B30); root(baby, f + 20, loc=B30, yaw=YB30)
look(baby, f + 20, headp(G3, 2.4), base_yaw=YB30, frm=B30)
head_shake(baby, f + 22, n=3, amp=28, per=6, base=(-22, 0, 0))
look(baby, E("head_shake"), headp(G3, 2.4), base_yaw=YB30, frm=B30)
look(golem, f + 14, headp(B30, 0.9), base_yaw=90, frm=G3); look(golem, E("head_shake"), headp(B30, 0.9), base_yaw=90, frm=G3)
look(hero, f + 6, headp(G3, 2.4), base_yaw=YH2, frm=H_DOWN_S); look(hero, f + 20, headp(B30, 0.9), base_yaw=YH2, frm=H_DOWN_S)
face(f + 20, "sad")
ev(f + 14, "golem_step")
_c, _l = V((H_DOWN.x - 1.05, -3.25, 1.35)), V((H_DOWN.x - 1.05, 0.2, 1.15))
shot("head_shake", _c, _l, lens0=18)
shot_lights("head_shake", key=(V((H_DOWN.x - 1.0, -2.6, 3.4)), B30 + V((0, 0, 1.0)), 380, NIGHT_KEY, None, 70), cfill=(_c + V((0, 0, 0.5)), 12))

# ---------------- 31 LEAD: low side track: the baby runs LEFT toward B and looks back; the golem turns and follows; Herobrine watches
f = S("lead")
B31 = V((-0.6, 1.55, 0.0))
_bw = V((G3.x + 0.1, -0.95, 0.0))       # v2: 0.5 m further from the lens (no near-lens blur)
root(baby, f, loc=B30, yaw=YB30); root(baby, f + 4, loc=B30, yaw=near(YB30, yaw_to(B30, _bw)))
bwalk(f + 4, f + 13, B30, _bw, period=6, amp=34)
_bm = _bw + (B31 - _bw) * 0.45
bwalk(f + 13, f + 22, _bw, _bm, period=6, amp=34)
look(baby, f + 23, headp(G3, 2.2), base_yaw=yaw_of(baby), frm=_bm)
bwalk(f + 27, E("lead") + 1, _bm, B31, period=6, amp=34)
G31 = V((3.0, 0.45, 0.0))
_yg31 = near(90, yaw_to(G3, G31))           # v2: slower turn (v1/v2a: ~170 deg in 8 frames smeared the golem across the frame)
root(golem, f + 2, loc=G3, yaw=90); root(golem, f + 9, loc=G3, yaw=90 + (_yg31 - 90) * 0.5); root(golem, f + 16, loc=G3, yaw=_yg31)
gwalk(f + 16, E("lead") + 1, G3, G31, period=24)
look(golem, f + 6, headp(B30 + (B31 - B30) * 0.3, 0.9), base_yaw=near(90, yaw_to(G3, G31)))
look(hero, f + 4, headp(_bm, 0.8), base_yaw=YH2, frm=H_DOWN_S); look(hero, E("lead"), headp(G31, 1.6), base_yaw=YH2, frm=H_DOWN_S)
# v2: the camera no longer dollies PAST the golem (v1: it crossed the lens as a blur): higher, wider, a slow 1.6 m drift + pan LEFT
# with the baby; the golem stays >= 3.2 m from the lens and turns to follow.
_c0, _c1 = V((4.7, -3.15, 1.9)), V((3.1, -3.15, 1.9))
shot("lead", _c0, V((5.9, 0.3, 1.1)), _c1, V((0.9, 1.2, 0.9)), lens0=18)
shot_lights("lead", key=(V((2.5, -1.2, 3.2)), V((2.5, 0.8, 0.9)), 300, NIGHT_KEY, None, 70), cfill=(_c1 + V((0, 0, 0.5)), 12))
# ================================================================== ACT 4 — CAUGHT
B_DOOR_OUT = V((-5.0, 2.75, 0.0))
G_B = V((-6.85, 2.12, 0.0))                 # the golem waits beside B's door, WEST side, facing east (out of Steve's view)
H_ST = V((1.45, 2.25, 0.0))                 # Herobrine back on his feet in front of his wall
S_LAND = V((-2.1, 1.95, 0.0))               # Steve's feet when he lands (on his back, head EAST at Herobrine's feet)
# ---------------- 32 CAUGHT: inside B: the door opens; the baby steps in, eyes on Steve at the chest; Steve: caught -> annoyed
f = S("caught")
hide(steve, f, False); snap(steve, f, loc=B_IN, yaw=180); rest(steve, f, arm_l=A_EMSHOW, arm_r=(-20, 0, 8))
sface(f, "grin"); look(steve, f, CHEST_C + V((0, 0, 0.9)), base_yaw=180)
lid(CHEST, f, 1)
snap(baby, f, loc=B_DOOR_OUT, yaw=180); rest(baby, f, arms=(-43, 0, 0)); bface(f, "stern")
door("B", f + 1, True, dur=5)
bwalk(f + 5, f + 15, B_DOOR_OUT, BD_IN + V((0, 0.12, 0)), period=8, yaw=180)
look(baby, f + 6, headp(B_IN, 1.5), base_yaw=180, frm=BD_IN)
look(baby, E("caught"), headp(B_IN, 1.5), base_yaw=180, frm=BD_IN)
ev(f + 16, "villager_no", {"rig": "Baby"})
root(steve, f + 6, loc=B_IN, yaw=180); root(steve, f + 12, loc=B_IN, yaw=near(180, 360))
look(steve, f + 7, headp(BD_IN, 0.9), base_yaw=near(180, 360), frm=B_IN)
lid(CHEST, f + 6, 1); lid(CHEST, f + 11, 0); ev(f + 11, "chest_close")
sface(f + 8, "fear"); sface(f + 22, "annoyed")
look(steve, E("caught"), headp(BD_IN, 0.85), base_yaw=near(180, 360), frm=B_IN)
YS0 = near(180, 360)
hide(golem, f, False); snap(golem, f, loc=G_B, yaw=90); rest(golem, f)
look(golem, f, headp(B_DOOR_OUT, 0.9), base_yaw=90)
# Herobrine (off-screen): gets up and walks back to his wall
snap(hero, f, loc=H_DOWN, yaw=YH2); rest(hero, f, arm_r=(-30, 0, 12)); face(f, "set"); eyes(f, 2.0)
walk(hero, f + 6, S("g_pov2"), H_DOWN, H_ST, yaw=near(YH2, yaw_to(H_DOWN, H_ST)), period=16, amp=22, sound=False, arm_hold=(-30, 0, 12))
root(hero, S("g_pov2") + 4, loc=H_ST, yaw=near(yaw_of(hero), 270))
_c, _l = V((-6.85, 4.95, 1.75)), V((-5.0, 5.6, 1.15))
shot("caught", _c, _l, lens0=18)
shot_lights("caught", key=(V((-6.6, 7.6, 2.6)), V((-5.0, 5.6, 1.2)), 150, (1.0, 0.78, 0.5), None, 70), cfill=(_c + V((0.2, 0, 0.3)), 5, (1.0, 0.8, 0.6)))

# ---------------- 33 PUNCH: profile inside: Steve PUNCHES the baby (right fist): red flash 3 f; knockback hurls it back out the door
f = S("punch")
S33 = V((-5.1, 6.05, 0.0))
walk(steve, f, f + 6, B_IN, S33, yaw=YS0, period=12, amp=18, ramp=False, sound=False)
F_PUNCH = f + 9
pose(steve, F_PUNCH - 4, arm_r=(-30, 0, -14), body=(0, 0, 10)); pose(steve, F_PUNCH, arm_r=(-92, 0, 6), body=(8, 0, -8))
pose(steve, F_PUNCH + 6, arm_r=(-40, 0, 8), body=(0, 0, 0))
look(steve, F_PUNCH - 4, headp(BD_IN, 0.85), base_yaw=YS0, frm=S33)
B_HIT = BD_IN + V((0, 0.12, 0))
root(baby, F_PUNCH - 1, loc=B_HIT, yaw=180)
B_LAND = V((-5.0, 1.3, 0.0))
fling(baby, F_PUNCH, B_HIT, B_LAND, h=0.55, dur=22, end_pitch=-90, land_z=0.24)
baby.key(F_PUNCH + 6, head=(0, 0, 0))
baby.key(F_PUNCH + 1, arms=(-80, 0, 0), leg_r=(-20, 0, 0), leg_l=(10, 0, 0))
flash(VHURT["Baby"], F_PUNCH, hold=3, amt=0.32); shake(F_PUNCH, 3, 0.025)
bface(F_PUNCH, "fear")
ev(F_PUNCH, "punch"); ev(F_PUNCH + 1, "baby_hurt")
sface(F_PUNCH + 8, "annoyed")
_c, _l = V((-7.3, 5.1, 1.35)), V((-5.15, 5.85, 1.05))     # v2: lens 16 -> 20: Steve ~42 %, the baby ~27 %
shot("punch", _c, _l, lens0=20)
shot_lights("punch", key=(V((-5.6, 7.9, 2.6)), V((-5.0, 5.6, 1.2)), 150, (1.0, 0.78, 0.5), None, 70), cfill=(_c + V((0, 0, 0.3)), 5, (1.0, 0.8, 0.6)))

# ---------------- 34 B_OUT: exterior: the baby tumbles onto the path, tint fading, sits up; the golem looks down at it... then at the door
f = S("b_out")
F_BL = F_PUNCH + 22
dirt_burst(F_BL, B_LAND + V((0, 0, 0.03)), n=6); ev(F_BL, "land_small")
BSIT = dict(leg_r=(-70, 0, 10), leg_l=(-70, 0, -10), arms=(-60, 0, 0))
B_SITP = B_LAND + V((0, -0.08, -0.155))
root(baby, F_BL + 6, loc=B_LAND + V((0, 0, 0.24)), yaw=180, pitch=-90)
root(baby, F_BL + 9, loc=B_LAND + V((0, -0.05, 0.2)), yaw=180, pitch=-50); baby.key(F_BL + 9, leg_r=(-40, 0, 6), leg_l=(-40, 0, -6), arms=(-60, 0, 0))
root(baby, F_BL + 12, loc=B_SITP, yaw=180, pitch=0); baby.key(F_BL + 12, **BSIT)
look(baby, F_BL + 14, headp(G_B, 2.4), base_yaw=180, frm=B_SITP); bface(F_BL + 14, "fear")
look(golem, f, headp(B_SITP, 0.4), base_yaw=90); look(golem, f + 14, headp(B_SITP, 0.4), base_yaw=90)
look(golem, f + 21, headp(V((-5.0, 4.0, 0)), 1.6), base_yaw=90); look(golem, E("b_out"), headp(V((-5.0, 4.0, 0)), 1.6), base_yaw=90)
golem.key(f + 16, body=(0, 0, 0)); golem.key(f + 22, body=(4, 0, 0)); golem.key(E("b_out"), body=(4, 0, 0))
ev(f + 20, "golem_step")
hide(steve, f, True)
_c, _l = V((-2.75, -1.9, 1.35)), V((-5.6, 1.85, 1.2))
shot("b_out", _c, _l, lens0=22)
shot_lights("b_out", key=(V((-3.5, -0.6, 3.4)), V((-5.6, 1.6, 1.2)), 330, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.4)), 12))

# ---------------- 35 G_POV2: golem POV, high, into the doorway: Steve strides out to slip away, emerald in hand; looks UP: his face drops
f = S("g_pov2")
S35b = V((-4.95, 2.15, 0.0))
hide(steve, f, False); snap(steve, f, loc=S33, yaw=YS0); rest(steve, f, arm_l=A_EMSHOW, arm_r=(-20, 0, 8)); sface(f, "smirk")
_s35 = V((-5.0, 4.95, 0.0))
walk(steve, f + 2, f + 8, S33, _s35, yaw=YS0, period=14, amp=20, ramp=False, arm_hold=None)
walk(steve, f + 8, f + 24, _s35, S35b, yaw=YS0, period=14, amp=26, ramp=False, arm_hold=None)
pose(steve, f + 24, arm_l=A_EMSHOW)
look(steve, f + 4, headp(V((-2.0, -2.0, 0)), 1.5), base_yaw=YS0)
look(steve, f + 25, headp(G_B, 2.5), base_yaw=YS0, frm=S35b)
sface(f + 27, "fear"); ev(f + 26, "golem_step")
pose(steve, f + 27, body=(-8, 0, 0), arm_r=(-30, 0, 20)); look(steve, E("g_pov2"), headp(G_B, 2.5), base_yaw=YS0, frm=S35b)
look(golem, f, headp(V((-5.0, 4.5, 0)), 1.3), base_yaw=90); look(golem, E("g_pov2"), headp(S35b, 1.4), base_yaw=90)
_gc2 = G_B + V((-0.25, -1.3, 3.2))
shot("g_pov2", _gc2, V((-4.95, 4.0, 1.05)), _gc2, V((-4.95, 2.9, 1.2)), lens0=30)
shot_lights("g_pov2", key=(V((-3.6, 1.0, 3.2)), V((-5.0, 3.0, 1.3)), 200, NIGHT_KEY, None, 55), cfill=(_gc2 + V((0, -0.3, 0.2)), 6))

# ---------------- 36 FLING2: street profile, low: the golem's arms dip -> swing UP: Steve launches up and out in a high arc over the street
f = S("fling2")
F_HIT3 = f + 8
YS1 = near(YS0, 270)
root(steve, f, loc=S35b, yaw=YS0); root(steve, f + 4, loc=S35b, yaw=YS1)
pose(steve, F_HIT3 - 4, arm_r=(-40, 0, 20), arm_l=A_EMSHOW, body=(-6, 0, 0)); pose(steve, F_HIT3 - 1, arm_r=(-12, 0, 6), arm_l=(-30, 0, -6), body=(-8, 0, 0))
gfling(F_HIT3, steve, S_LAND, h=2.2, dur=26, spin=0, end_pitch=-90, land_z=LIE_Z, hurt=S_HURT, shake_amt=0.06)
pose(steve, F_HIT3 + 3, arm_r=(25, 0, 20), arm_l=(25, 0, -20), leg_r=(16, 0, 0), leg_l=(-14, 0, 0), body=(0, 0, 0))
pose(steve, F_HIT3 + 9, arm_r=(-150, 0, 20), arm_l=(-150, 0, -20))
ev(F_HIT3 + 1, "player_hurt_s")
look(golem, F_HIT3 + 6, headp(S_LAND, 1.6), base_yaw=90)
look(hero, f, headp(G_B, 2.0), base_yaw=yaw_of(hero), frm=H_ST)
look(baby, f + 4, headp(S35b, 2.6), base_yaw=180, frm=B_SITP)
_c, _l = V((-3.6, -3.15, 0.75)), V((-5.0, 1.8, 2.0))
shot("fling2", _c, _l, lens0=18)
shot_lights("fling2", key=(V((-4.5, -1.2, 3.6)), V((-5.0, 2.0, 1.5)), 400, NIGHT_KEY, None, 70), cfill=(_c + V((0, 0, 0.5)), 14))

# ---------------- 37 LAND2: ground level from the east: Steve slams down right at Herobrine's feet; dirt burst; emerald still in hand
f = S("land2")
F_L2 = F_HIT3 + 26
pose(steve, F_L2 - 1, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
pose(steve, F_L2 + 2, arm_r=(-170, 0, 14), arm_l=(-170, 0, -14), leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
dirt_burst(F_L2, S_LAND + V((0.9, 0, 0.05)), n=18); shake(F_L2, 5, 0.05)
flash(S_HURT, F_L2, hold=2, amt=0.25); ev(F_L2, "big_fall"); ev(F_L2 + 1, "player_hurt_s")
YH3 = near(yaw_of(hero), 270)
root(hero, f, loc=H_ST, yaw=YH3); rest(hero, f, arm_r=(-30, 0, 12))
look(hero, F_L2 + 3, headp(S_LAND + V((1.6, 0, 0)), 0.3), base_yaw=YH3)
pose(hero, F_L2 + 2, body=(0, 0, 0)); pose(hero, F_L2 + 6, body=(-4, 0, 0))
sface(F_L2, "fear")
G_END = V((2.6, 1.05, 0.0))
_gw0, _gw1, _gw2, _gw2b = V((-6.2, 0.05, 0.0)), V((-3.5, 0.05, 0.0)), V((0.6, 0.0, 0.0)), V((2.0, 0.3, 0.0))
gwalk(S("fling2") + 15, f + 2, G_B, _gw0, yaw=near(90, yaw_to(G_B, _gw0)), period=22)
gwalk(f + 2, f + 14, _gw0, _gw1, yaw=near(yaw_of(golem), 90), period=22)
gwalk(f + 14, S("climax") + 18, _gw1, _gw2, yaw=near(yaw_of(golem), 90), period=22)
gwalk(S("climax") + 18, S("climax") + 26, _gw2, _gw2b, yaw=near(yaw_of(golem), yaw_to(_gw2, _gw2b)), period=22)
gwalk(S("climax") + 26, S("climax") + 40, _gw2b, G_END, yaw=near(yaw_of(golem), yaw_to(_gw2b, G_END)), period=22)
YG_END = near(yaw_of(golem), yaw_to(G_END, S_LAND - fwd(270) * 1.7))
root(golem, S("climax") + 46, loc=G_END, yaw=YG_END)
B_END = V((1.3, 0.98, 0.0))
_bw1, _bw2 = V((-3.0, 1.05, 0.0)), V((0.9, 1.05, 0.0))
root(baby, f, loc=B_SITP, yaw=180)
snap(baby, f + 6, loc=B_LAND, yaw=near(180, yaw_to(B_LAND, _bw1))); rest(baby, f + 6, arms=(-43, 0, 0))
bwalk(f + 8, f + 26, B_LAND, _bw1, period=8, amp=28)
bwalk(f + 26, S("climax") + 30, _bw1, _bw2, period=8, amp=28)
bwalk(S("climax") + 30, S("climax") + 42, _bw2, B_END, period=8, amp=28)
_c, _l = V((0.6, 0.7, 0.42)), V((-2.0, 2.1, 0.45))
shot("land2", _c, _l, lens0=20)
shot_lights("land2", key=(V((1.5, 0.0, 2.8)), S_LAND + V((0.9, 0, 0.4)), 750, NIGHT_KEY, None, 60), cfill=(_c + V((0, 0, 0.5)), 10))

# ---------------- 38 CLIMAX: Steve's POV, extreme low, slow push-in: Herobrine over him, white eyes, moon above; the golem steps in
f = S("climax")
S_HEAD = S_LAND - fwd(270) * 1.7
look(hero, f, S_HEAD + V((0, 0, 0.3)), base_yaw=YH3, frm=H_ST); look(hero, E("climax"), S_HEAD + V((0, 0, 0.3)), base_yaw=YH3, frm=H_ST)
eyes(f, 3.4); face(f, None)
pose(hero, f, arm_r=(-30, 0, 12), arm_l=(0, 0, 0), body=(0, 0, 0)); pose(hero, E("climax"), arm_r=(-30, 0, 12))
ev(f + 34, "golem_step_heavy"); shake(f + 34, 3, 0.02)
look(golem, f + 48, headp(S_HEAD, 0.3), base_yaw=YG_END, frm=G_END)
hide(steve, f, True); hide(steve, S("handback"), False)   # his POV: his own body is not in the lens
_cc = S_HEAD + V((0.0, 0.0, 0.55))
_cl = H_ST + V((0.0, 0.05, 1.42))
shot("climax", _cc, _cl, *push(_cc, _cl, 0.12), lens0=16)
# v2: the moon reads BIG beside his head (upper right, screen ~(0.76, 0.20)): the disc alone moves for this shot (moonlight unchanged)
_mloc0 = V(moon_disc.location)
for _fr, _sc, _lc in ((S("climax") - 1, 1.0, _mloc0), (S("climax"), 4.0, V((73.95, -20.82, 114.14))), (E("climax"), 4.0, V((73.95, -20.82, 114.14))),
                      (E("climax") + 1, 1.0, _mloc0)):
    moon_disc.scale = (_sc,) * 3; moon_disc.keyframe_insert("scale", frame=_fr)
    moon_disc.location = _lc; moon_disc.keyframe_insert("location", frame=_fr)
for _fc in (moon_disc.animation_data.action.fcurves if moon_disc.animation_data and moon_disc.animation_data.action else []):
    for _kp in _fc.keyframe_points:
        _kp.interpolation = "CONSTANT"
shot_lights("climax", key=(V((2.6, 0.4, 0.6)), H_ST + V((0, 0, 1.5)), 120, NIGHT_KEY, None, 50), cfill=(_cc + V((0.3, 0, 0.3)), 6))

# ---------------- 39 HANDBACK: low over Steve's right shoulder: Herobrine holds out the flint and opens his LEFT palm; the emerald goes
#                  into the palm; Steve takes the flint
f = S("handback")
sit_up(steve, f - 12, dur=8)            # v2: done (hidden) inside his own POV shot; the handback opens on him sitting, scared
S_SIT = V(_root["Steve"]["loc"])
root(steve, f + 10, loc=S_SIT, yaw=yaw_of(steve)); root(steve, f + 17, loc=S_SIT, yaw=near(yaw_of(steve), 90))
YS2 = yaw_of(steve)
look(steve, f + 18, headp(H_ST, 1.6), base_yaw=YS2, frm=S_SIT)
H_ST2 = S_SIT + V((1.37, 0.2, 0.0)); H_ST2.z = 0.0
walk(hero, f + 9, f + 19, H_ST, H_ST2, yaw=YH3, period=14, amp=18, ramp=False, arm_hold=(-30, 0, 12))
pose(hero, f + 19, body=(0, 0, 0)); pose(hero, f + 24, body=(20, 0, 0))
T_FLINT = S_SIT + V((0.77, 0.33, 0.0)); T_FLINT.z = 0.86; T_PALM = S_SIT + V((0.71, 0.0, 0.0)); T_PALM.z = 0.76
_hr = {"body": (20, 0, 0)}
A_HFL = solve(H_ST2, YH3, T_FLINT, arm="arm_r", rots=_hr, rx_rng=(-130, 10))
A_HPA = solve(H_ST2, YH3, T_PALM, arm="arm_l", rots=_hr, rx_rng=(-130, 10))
pose(hero, f + 19, arm_r=(-30, 0, 12), arm_l=(-10, 0, -4)); pose(hero, f + 25, arm_r=A_HFL); pose(hero, f + 30, arm_l=A_HPA)
look(hero, f + 20, S_SIT + V((0, 0, 0.8)), base_yaw=YH3, frm=H_ST2)
_sr = dict(SIT_POSE)
A_SEM = solve(S_SIT, YS2, T_PALM + V((0, 0, 0.1)), arm="arm_l", rots=_sr, rx_rng=(-140, 10))
A_STK = solve(S_SIT, YS2, T_FLINT + V((-0.02, 0, -0.02)), arm="arm_r", rots=_sr, rx_rng=(-140, 10))
pose(steve, f + 28, arm_l=(-40, 0, 0)); pose(steve, f + 33, arm_l=A_SEM)
F_GIVE = f + 35
item_vis(EM_S, F_GIVE, False); item_vis(EM_H, F_GIVE, True); ev(F_GIVE, "pickup")
look(steve, f + 29, T_PALM, base_yaw=YS2, frm=S_SIT)
pose(steve, f + 38, arm_l=(-30, 0, 0)); pose(hero, f + 37, arm_l=A_HPA); pose(hero, f + 42, arm_l=(-50, 0, -20))
pose(steve, f + 40, arm_r=(-30, 0, 0)); pose(steve, f + 46, arm_r=A_STK)
F_TAKE = f + 48
item_vis(FLINT_H, F_TAKE, False); item_vis(FLINT_S, F_TAKE, True); ev(F_TAKE, "pickup")
look(steve, f + 42, T_FLINT, base_yaw=YS2, frm=S_SIT)
pose(steve, E("handback"), arm_r=(-50, 0, 10)); pose(hero, E("handback"), arm_r=(-30, 0, 12), body=(10, 0, 0))
look(hero, f + 40, T_FLINT, base_yaw=YH3, frm=H_ST2); look(hero, E("handback"), S_SIT + V((0, 0, 1.0)), base_yaw=YH3, frm=H_ST2)
eyes(f, 3.0); face(f, None); sface(f, "fear")
_c, _l = S_SIT + V((-1.0, 1.38, 1.3)), S_SIT + V((0.75, 0.12, 0.0)); _l.z = 0.95
shot("handback", _c, _l, lens0=24)
shot_lights("handback", key=(V((0.3, 0.2, 2.6)), V((0.9, 2.2, 1.0)), 160, NIGHT_KEY, None, 50), cfill=(_c + V((0, 0, 0.3)), 6))

# ---------------- 40 FLEE: wide, high: Steve scrambles up and sprints off RIGHT into the dark, the golem lumbering after him
f = S("flee")
S_UP = V((S_SIT.x, S_SIT.y, 0.0))
walk(hero, f, f + 8, H_ST2, H_ST, yaw=YH3, period=14, amp=-16, lean=-2, ramp=False, arm_hold=None, sound=False)
pose(hero, f + 4, body=(0, 0, 0), arm_r=(-20, 0, 8), arm_l=(-30, 0, -10))
stand_up(steve, f, dur=8, to=S_UP, yaw=YS2)
S_FAR = V((6.4, -1.4, 0.0)); _sw = V((-0.3, -1.4, 0.0))
run(steve, f + 9, f + 14, S_UP, _sw, period=7, amp=50, lean=12, arm_hold=None, ramp=False)
run(steve, f + 14, E("flee") + 1, _sw, S_FAR, period=7, amp=50, lean=12, arm_hold=None, ramp=False)
sface(f, "fear")
_gw3 = V((5.6, 0.2, 0.0))
root(golem, f + 14, loc=G_END, yaw=YG_END); root(golem, f + 19, loc=G_END, yaw=near(YG_END, yaw_to(G_END, _gw3)))
gwalk(f + 19, E("flee") + 1, G_END, _gw3, yaw=near(YG_END, yaw_to(G_END, _gw3)), period=22)
look(hero, f + 8, headp(S_FAR, 1.6), base_yaw=YH3, frm=H_ST)
look(baby, f + 10, headp(S_FAR, 1.2), base_yaw=yaw_of(baby), frm=B_END)
look(baby, E("flee"), headp(S_FAR, 1.2), base_yaw=yaw_of(baby), frm=B_END)
# v2: closer, from the EAST down the street: Steve scrambles up and sprints TOWARD the lens (fear face grows), the golem lumbers
# after him; Herobrine and the baby watch in the background.
_c, _l = V((8.6, -2.9, 1.9)), V((0.6, -0.4, 1.0))
shot("flee", _c, _l, _c + V((-0.2, 0.0, 0.0)), V((5.0, -0.7, 1.3)), lens0=28)
shot_lights("flee", key=(V((3.0, -2.0, 6.0)), V((4.0, 1.4, 0.6)), 650, NIGHT_KEY, None, 70), cfill=(V((3.0, -1.0, 4.0)), 50))

# ================================================================== ACT 5 — DAWN
# ---------------- 41 DAWN: wide toward the east hill: the sun clears the hill (his farm on top); gold light sweeps down the street
f = S("dawn"); tod(f, "dawn")
char_vis(f, False)
offall(f, keep=(hero, baby))
snap(hero, f, loc=H_ST2 + V((0.4, -0.5, 0)), yaw=90); rest(hero, f); face(f, "soft") if "soft" in HERO_FACES else face(f, None); eyes(f, 2.0)
snap(baby, f, loc=H_ST2 + V((0.95, -1.15, 0)), yaw=90); rest(baby, f, arms=(-43, 0, 0)); bface(f, None)
for hn in ("A", "D", "C"):
    door_set(hn, f, True)
_rot0, _d0 = _dir_rot(8, 3.0); _rot1, _d1 = _dir_rot(8, 9.5)
SUN.rotation_euler = _rot0; SUN.keyframe_insert("rotation_euler", frame=f)
sun_disc.location = _d0 * 120 + V((2, 8, 0)); sun_disc.keyframe_insert("location", frame=f)
SUN.rotation_euler = _rot1; SUN.keyframe_insert("rotation_euler", frame=E("dawn"))
sun_disc.location = _d1 * 120 + V((2, 8, 0)); sun_disc.keyframe_insert("location", frame=E("dawn"))
hide(sun_disc, f, False)
SUN.data.energy = 0.6; SUN.data.keyframe_insert("energy", frame=f); SUN.data.energy = 3.0; SUN.data.keyframe_insert("energy", frame=E("dawn"))
ev(f, "dawn")
# v2: their FACES in the first gold light (camera on the sun side, looking back west at them), no moon
_c, _l = V((3.4, 0.2, 1.45)), V((0.6, 1.45, 1.2))
shot("dawn", _c, _l, *push(_c, _l, 0.05), lens0=28)
shot_lights("dawn", cfill=(_c, 0))

# ---------------- 42 RETURN: inside B, morning light: Herobrine opens the chest and puts the emerald back; the baby watches; lid closes
f = S("return"); tod(f, "sunrise")
B_IN2 = B_IN + V((-0.3, 0.0, 0.0))        # v2: a step west, so the baby on his right stays clear of his arm in the low front camera
A_IN2 = solve(B_IN2, 180, _t_in, arm="arm_l", rx_rng=(-120, 0))
snap(hero, f, loc=B_IN2, yaw=180); rest(hero, f, arm_l=(-40, 0, -10)); face(f, None); eyes(f, 2.0)
item_vis(EM_H, f, True)
BR = V((-4.82, 5.3, 0.0))                 # v2: on his right (camera-left), clear of him in the new lower front camera
snap(baby, f, loc=BR, yaw=near(0, yaw_to(BR, CHEST_C))); rest(baby, f, arms=(-43, 0, 0))
look(baby, f, CHEST_C + V((0, 0, 0.6)), base_yaw=yaw_to(BR, CHEST_C), frm=BR)
look(baby, f + 20, headp(B_IN2, 1.6), base_yaw=yaw_to(BR, CHEST_C), frm=BR); bface(f + 20, "happy")
lid(CHEST, f, 1); ev(f, "chest_open")      # v2: already open at the cut (the swinging lid passed through the low lens)
pose(hero, f + 8, arm_l=(-40, 0, -10)); pose(hero, f + 13, arm_l=A_IN2, body=(10, 0, 0))
item_vis(EM_H, f + 15, False); ev(f + 15, "pickup")
pose(hero, f + 19, arm_l=(-20, 0, -6), body=(0, 0, 0))
lid(CHEST, E("return"), 1)
look(hero, f, CHEST_C + V((0, 0, 0.8)), base_yaw=180, frm=B_IN2); look(hero, f + 22, headp(BR, 0.9), base_yaw=180, frm=B_IN2)
look(hero, E("return"), headp(BR, 0.9), base_yaw=180, frm=B_IN2)
door_set("B", f, True)
_c, _l = V((-4.64, 8.22, 1.38)), V((-5.25, 6.4, 1.15))     # v2: low beside the chest: his face (looking down at it) reads
shot("return", _c, _l, lens0=18)
shot_lights("return", key=(V((-4.8, 2.0, 2.2)), V((-5.0, 6.8, 1.2)), 300, (1.0, 0.86, 0.66), None, 50), cfill=(_c + V((0, 0, 0.3)), 6, (1.0, 0.85, 0.7)))

# ---------------- 43 REPAIR: street west, low: he places planks into the burnt holes; the baby toddles up holding a plank up; he takes it
f = S("repair"); tod(f, "morning")
HR = V((1.0, 2.38, 0.0))
snap(hero, f, loc=HR, yaw=180); rest(hero, f, arm_r=(-30, 0, 10)); face(f, None); eyes(f, 2.0)
item_vis(PLANK_H, f, True)
for k_, (c_, ff) in enumerate((((1, 4, 3), f + 6), ((0, 4, 2), f + 13), ((2, 4, 2), f + 20))):
    tgt = V((c_[0], 3.5, c_[2] + 0.5))
    a_ = solve(HR, 180, HR + (tgt - HR - V((0, 0, 1.4))).normalized() * 0.62 + V((0, 0, 1.4)), rx_rng=(-175, 0))
    pose(hero, ff - 4, arm_r=(-60, 0, 10)); pose(hero, ff - 1, arm_r=a_); pose(hero, ff + 2, arm_r=(-60, 0, 10))
    look(hero, ff - 4, tgt, base_yaw=180)
    plank(c_, ff, True); ev(ff, "wood_place")
item_vis(PLANK_H, f + 22, False)
B43a, B43b = V((3.4, 0.45, 0.0)), V((1.78, 1.55, 0.0))
snap(baby, f, loc=B43a, yaw=yaw_to(B43a, B43b)); rest(baby, f, arms=(-80, 0, 0)); bface(f, "happy")
item_vis(PLANK_B, f, True)
bwalk(f + 4, f + 24, B43a, B43b, period=8, amp=26)
baby.key(f + 24, arms=(-100, 0, 0))
look(baby, f + 24, headp(HR, 1.5), base_yaw=yaw_of(baby), frm=B43b)
YH43 = near(180, yaw_to(HR, B43b))
root(hero, f + 24, loc=HR, yaw=180); root(hero, f + 29, loc=HR, yaw=YH43)
look(hero, f + 28, headp(B43b, 0.9), base_yaw=YH43)
_tb = fk("villager", B43b, yaw_of(baby), {"arms": (-100, 0, 0)}, "arms", (0.0, -3.0, -6.5), scale=0.5)
A_TAKE = solve(HR, YH43, _tb + V((0, 0, 0.12)), rots={"body": (18, 0, 0)}, rx_rng=(-120, 10))
pose(hero, f + 30, arm_r=(-30, 0, 10), body=(0, 0, 0)); pose(hero, f + 35, arm_r=A_TAKE, body=(18, 0, 0))
item_vis(PLANK_B, f + 36, False); item_vis(PLANK_H, f + 36, True); ev(f + 36, "pickup")
baby.key(f + 37, arms=(-100, 0, 0)); baby.key(f + 41, arms=(-43, 0, 0))
pose(hero, E("repair"), arm_r=(-40, 0, 10), body=(0, 0, 0)); face(f + 30, "smile2")
ev(f + 26, "villager_yes")
_c, _l = V((-2.9, -0.35, 0.95)), V((0.7, 2.4, 1.55))
shot("repair", _c, _l, lens0=22)
shot_lights("repair", cfill=(_c + V((0, 0, 0.4)), 6, (1.0, 0.9, 0.8)))

# ---------------- 44 LAST_PLANK: v2: (A) 3/4 FRONT from the wall side: his face as he lifts the LAST plank toward the hole where the
#                  fire started; (B) match cut on the action to shot 1's exact framing (C_HOOK): his hand sets the plank into that very
#                  spot, where Steve's hand struck the spark (the hook rhyme), and withdraws.
f = S("last_plank")
LP_P = V((0.5, 2.75, 0.0)); YLP = 150.0                  # west of the hole, facing NE toward it
snap(hero, f, loc=LP_P, yaw=YLP); rest(hero, f, arm_r=(-20, 0, 8)); item_vis(PLANK_H, f, True); face(f, None); eyes(f, 2.0)
T_LP = V((1.02, 3.3, 1.5))
A_LPa = solve(LP_P, YLP, T_LP + V((-0.05, -0.36, -0.06)))
A_LPb = solve(LP_P, YLP, T_LP + V((-0.02, -0.22, -0.05)))
pose(hero, f + 5, arm_r=A_LPa); pose(hero, f + 13, arm_r=A_LPb)
look(hero, f, T_LP, base_yaw=YLP, frm=LP_P); look(hero, f + 13, T_LP, base_yaw=YLP, frm=LP_P)
LP_B = V((3.2, 1.6, 0.0))
snap(baby, f, loc=LP_B, yaw=yaw_to(LP_B, LP_P)); rest(baby, f, arms=(-43, 0, 0)); bface(f, "happy")
LP_CUT = f + 14
INNER_CUTS.add(LP_CUT)
A_LP = solve(ST_H, 180, T_LP + V((0, -0.1, -0.04)))
A_LP0 = solve(ST_H, 180, T_LP + V((0.05, -0.36, -0.06)))
snap(hero, LP_CUT, loc=ST_H, yaw=180); rest(hero, LP_CUT, arm_r=A_LP0)
pose(hero, LP_CUT + 4, arm_r=A_LP); pose(hero, LP_CUT + 9, arm_r=A_LP0); pose(hero, E("last_plank"), arm_r=(-25, 0, 8))
look(hero, LP_CUT, T_LP, base_yaw=180); look(hero, E("last_plank"), T_LP + V((0, 0, 0.6)), base_yaw=180)
F_LAST = LP_CUT + 4
plank((1, 4, 1), F_LAST, True); item_vis(PLANK_H, F_LAST, False); ev(F_LAST, "wood_place")
face(F_LAST + 2, "smile2")
_lpc, _lpl = V((2.4, 3.1, 1.75)), V((0.9, 3.1, 1.55))
ck(f, _lpc, _lpl, 20); ck(LP_CUT - 1, _lpc.lerp(_lpl, 0.03), _lpl, 20)
ck(LP_CUT, C_HOOK[0], C_HOOK[1], C_HOOK[2]); ck(E("last_plank"), *push(C_HOOK[0], C_HOOK[1], 0.04), C_HOOK[2])
CAMS["last_plank"] = (_lpc, _lpl, 20)
shot_lights("last_plank", cfill=(_lpc + V((0, -0.2, 0.3)), 4, (1.0, 0.9, 0.8)))

# ---------------- 45 FINAL: 4.5 s rock steady: the mended wall; Herobrine's subtle smile; the baby at his leg; the golem walks in, stands
f = S("final")
HF = V((1.05, 1.55, 0.0))
snap(hero, f, loc=HF, yaw=0); rest(hero, f, arm_r=(0, 0, 4), arm_l=(0, 0, -4)); face(f, "smile2"); eyes(f, 2.0)
BF = V((1.82, 1.08, 0.0))
YBF = yaw_to(BF, HF)
snap(baby, f, loc=BF, yaw=YBF); rest(baby, f, arms=(-43, 0, 0)); bface(f, "happy")
look(baby, f, headp(HF, 1.6), base_yaw=YBF, frm=BF); look(baby, f + 56, headp(HF, 1.6), base_yaw=YBF, frm=BF)
look(baby, f + 66, headp(BF + V((-0.6, -6, 0)), 1.2), base_yaw=YBF, frm=BF); look(baby, E("final"), headp(BF + V((-0.6, -6, 0)), 1.2), base_yaw=YBF, frm=BF)
look(hero, f, headp(BF, 0.9), base_yaw=0, frm=HF); look(hero, f + 50, headp(BF, 0.9), base_yaw=0, frm=HF)
look(hero, f + 62, headp(HF + V((0, -6, 0)), 1.6), base_yaw=0, frm=HF); look(hero, E("final"), headp(HF + V((0, -6, 0)), 1.6), base_yaw=0, frm=HF)
G45a, G45b = V((7.8, 0.9, 0.0)), V((2.2, 2.5, 0.0))      # v2: the golem ends BEHIND his right shoulder (tight 9:16 group)
hide(golem, f, False); snap(golem, f, loc=G45a, yaw=270); rest(golem, f)
gwalk(f, f + 36, G45a, G45b, yaw=near(270, yaw_to(G45a, G45b)), period=24)
root(golem, f + 38, loc=G45b, yaw=yaw_of(golem)); root(golem, f + 48, loc=G45b, yaw=near(yaw_of(golem), 360))
look(golem, f + 50, headp(G45b + V((0, -6, 0)), 2.4), base_yaw=near(yaw_of(golem), 360))
hide(vA, f, True); snap(vA, f, loc=A_DOOR_IN, yaw=0); rest(vA, f); vface(vA, f, "happy")      # v2: off (half-cut at the edge of the tight frame)
look(vA, f + 10, headp(HF, 1.5), base_yaw=0, frm=A_DOOR_IN)
door_set("A", f, True); door_set("B", f, True)
ev(f + 64, "villager_ambient")
_c, _l = V((1.106, -0.989, 1.2)), V((1.35, 1.8, 1.2))      # v2: tight group (projection search): his face ~half the frame, smile reads
shot("final", _c, _l, lens0=26)
shot_lights("final", key=(V((-0.6, -1.0, 2.9)), V((1.45, 1.4, 1.35)), 260, (1.0, 0.9, 0.76), None, 60), cfill=(_c + V((0, 0, 0.4)), 10, (1.0, 0.9, 0.8)))   # v2: warm key on the faces
# ================================================================== post: fire light, items follow their rig's visibility + face the camera
fire_lights()
def _state(lst, f, default):
    v = default
    for ff, x in sorted(lst, key=lambda t: t[0]):
        if ff <= f:
            v = x
    return v
def post_items():
    for o in ALL_ITEMS + BLOCK_ITEMS:
        rg = ITEM_RIG[o.name]
        il = ITEM_LOG.get(o.name, []); rl = RIG_HIDE.get(rg.name, [])
        frames = sorted(set([f_ for f_, _ in il] + [f_ for f_, _ in rl] + [0]))
        ad = o.animation_data
        if ad and ad.action:
            for fc in list(ad.action.fcurves):
                if fc.data_path == "hide_render":
                    ad.action.fcurves.remove(fc)
        for f_ in frames:
            vis = _state(il, f_, False) and not _state(rl, f_, False)
            o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f_)
            if ad and ad.action:
                for fc in ad.action.fcurves:
                    if fc.data_path == "hide_render":
                        for k in fc.keyframe_points:
                            k.interpolation = "CONSTANT"
    for o in ALL_ITEMS:
        c_ = o.constraints.new("TRACK_TO"); c_.target = cam; c_.track_axis = "TRACK_NEGATIVE_Y"; c_.up_axis = "UP_Z"
CLOUDS.hide_render = True; CLOUDS.keyframe_insert("hide_render", frame=0)
ANIM_ACTION_NAMES = set()
for _m in ANIM_MATS:
    _ad = _m.node_tree.animation_data
    if _ad and _ad.action:
        ANIM_ACTION_NAMES.add(_ad.action.name)
        for _fc in _ad.action.fcurves:
            for _k in _fc.keyframe_points:
                _k.interpolation = "CONSTANT"
EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "fire_on": F_IGNITE,
                           "fire_out": max(b for a, b in FIRE_ON.values() if b is not None), "water": [F_WATER, F_SCOOP + 14],
                           "charge": [S("h_rise") + 22, S("restraint") + 30]}))
# ================================================================== overlap: heads trail the body by 2 frames (less mechanical motion)
def overlap_heads(rigs, lag=2):
    cuts = sorted(CUTS)
    for rg in rigs:
        ob = rg["head"]
        ad = ob.animation_data
        if not (ad and ad.action):
            continue
        for fc in ad.action.fcurves:
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            upper = None
            for k in reversed(kps):
                f0 = k.co.x
                c_next = min([c for c in cuts if c > f0 + 1e-3] or [TOTAL])
                if any(abs(f0 - c) < 1e-3 for c in cuts) or f0 >= c_next - 4:
                    upper = f0; continue
                tgt = min(f0 + lag, c_next - 4, (upper - 1) if upper is not None else 1e9)
                if tgt > f0:
                    d_ = tgt - f0
                    k.co.x = tgt; k.handle_left.x += d_; k.handle_right.x += d_
                upper = k.co.x
            fc.update()
overlap_heads(RIGS)

# ================================================================== post: holds at cuts, interpolation, flicker, sprites
def _cyclic(a):
    return any(fc.modifiers for fc in a.fcurves)
CYC_ACTIONS = set(ANIM_ACTION_NAMES)

def post_holds():
    for a in bpy.data.actions:
        if (cam.animation_data and a == cam.animation_data.action) or a.name in CYC_ACTIONS:
            continue
        for fc in a.fcurves:
            if fc.data_path == "hide_render":
                continue
            ks = sorted(k.co.x for k in fc.keyframe_points)
            if len(ks) < 2:
                continue
            adds = []
            for c in CUTS[1:-1]:
                prev = [x for x in ks if x < c]; nxt = [x for x in ks if x >= c]
                if prev and nxt and prev[-1] < c - 1:
                    adds.append((c - 1, fc.evaluate(prev[-1]) if nxt[0] - prev[-1] > 6 else fc.evaluate(c - 1)))
            for f_, v in adds:
                fc.keyframe_points.insert(f_, v, options={"FAST"})
            fc.update()
post_holds()
for a in bpy.data.actions:
    if a.name in CYC_ACTIONS:
        continue
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
for ob in bpy.data.objects:
    ad = ob.animation_data
    if not (ad and ad.action):
        continue
    for fc in ad.action.fcurves:
        if fc.data_path == "hide_render":
            ks = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            if ks[0].co.x > 0:
                fc.keyframe_points.insert(-5, 0.0 if ks[0].co.y > 0.5 else 1.0)
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
        if ob.name.startswith(("Ripple",)) and fc.data_path in ("location",):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
# face swaps, sky clear / cloud cover keys, shot lights: snap or ease as appropriate
for m in bpy.data.materials:
    ad = m.node_tree.animation_data if m.node_tree else None
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                if "Mix" in fc.data_path:
                    k.interpolation = "CONSTANT"
for lt in [KEY, FILL, CAM_FILL]:
    for ad in (lt.animation_data, lt.data.animation_data):
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"
cad = sc.node_tree.animation_data
if cad and cad.action:
    for fc in cad.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"
CUT_SET = set(CUTS[1:-1]) | set(INNER_CUTS)
for a in bpy.data.actions:
    if (cam.animation_data and a == cam.animation_data.action) or a.name in CYC_ACTIONS:
        continue
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) + 1 in CUT_SET and abs(k.co.x - round(k.co.x)) < 1e-3:
                k.interpolation = "CONSTANT"
# pickup zip for the candle item and sprites facing the camera
sc.frame_set(0)
for o in SPRITES:
    c_ = o.constraints.new("TRACK_TO"); c_.target = cam; c_.track_axis = "TRACK_NEGATIVE_Y"; c_.up_axis = "UP_Z"
def face_cam(o, ranges):
    c_ = o.constraints.new("TRACK_TO"); c_.target = cam; c_.track_axis = "TRACK_NEGATIVE_Y"; c_.up_axis = "UP_Z"
    c_.influence = 0.0; c_.keyframe_insert("influence", frame=0)
    for a, b in ranges:
        c_.influence = 0.0; c_.keyframe_insert("influence", frame=a - 1)
        c_.influence = 1.0; c_.keyframe_insert("influence", frame=a)
        c_.influence = 1.0; c_.keyframe_insert("influence", frame=b)
        c_.influence = 0.0; c_.keyframe_insert("influence", frame=b + 1)
    for fc in o.animation_data.action.fcurves:
        if "influence" in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
post_items()

for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        f = int(round(k.co.x))
        if f + 1 in CUTS or f + 1 in INNER_CUTS:
            k.interpolation = "CONSTANT"
        elif False:
            pass
        else:
            k.interpolation = "LINEAR"
    if fc.data_path == "location":
        for (fs, fe, st) in SHAKES:
            n = fc.modifiers.new("NOISE"); n.scale = 1.2; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 0, 1
if cam.data.animation_data and cam.data.animation_data.action:
    for fc in cam.data.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT" if (int(round(k.co.x)) + 1 in CUTS or int(round(k.co.x)) + 1 in INNER_CUTS) else "LINEAR"
# ================================================================== clip audit (PREVIEW=3)
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = RIGS
    groups = {r.name: [p[0] for p in r.parts.values()] for r in rigs}
    for k_, v_ in ATTACHED.items():
        if k_ in groups:
            groups[k_] += v_
    def tree(ob, shrink, dz=0.0):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co + V((0, 0, dz)) for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])
    props = [c for h in DOOR_OB.values() for c in h.children] + list(PLANK_OB.values()) + [p[0] for p in CHEST.parts.values()] + [BED_B, BED_C, SLAB]
    wt = tree(world, None, dz=-0.008)
    hits = {}
    dbg_done = set()
    def _dbg(f, o, other):
        k = (o.name, other)
        if k in dbg_done:
            return
        dbg_done.add(k)
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        lo = [round(min(v[i] for v in vs), 3) for i in range(3)]; hi = [round(max(v[i] for v in vs), 3) for i in range(3)]
        rt = o
        while rt.parent is not None:
            rt = rt.parent
        print("AUDIT_DBG", f, o.name, "x", other, "bbox", lo, hi, "rot", [round(math.degrees(a_), 1) for a_ in o.rotation_euler],
              "root", [round(c_, 3) for c_ in rt.location], [round(math.degrees(a_), 1) for a_ in rt.rotation_euler])
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        T = {}
        for gname, obs in groups.items():
            vv = [o for o in obs if not o.hide_render and o.type == "MESH"]
            T[gname] = [(o, tree(o, 0.97)) for o in vv]
        pt = [(o, tree(o, None)) for o in props if not o.hide_render]      # exact (a 0.999 shrink about a far centroid shifted props ~6 mm)
        names = list(T)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                for oa, ta in T[names[i]]:
                    hit = [ob.name for ob, tb in T[names[j]] if ta.overlap(tb)]
                    if hit:
                        hits.setdefault((oa.name, hit[0]), set()).add(f); break
        for gname, lst in T.items():
            for o, t_ in lst:
                if t_.overlap(wt):
                    hits.setdefault((o.name, "WORLD"), set()).add(f)
                for po, ptree in pt:
                    if t_.overlap(ptree):
                        hits.setdefault((o.name, po.name), set()).add(f); _dbg(f, o, po.name)
    def ranges(fs):
        fs = sorted(fs); out = []; a = b = fs[0]
        for x in fs[1:]:
            if x <= b + 3: b = x
            else: out.append((a, b)); a = b = x
        out.append((a, b))
        return ",".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)
    print("AUDIT_BEGIN", START, END)
    for (a_, b_), fs in sorted(hits.items(), key=lambda kv: min(kv[1])):
        print(f"AUDIT {a_} x {b_}: {ranges(fs)} [{shot_at(min(fs))}]")
    print("AUDIT_END")

# ================================================================== render
os.makedirs("frames", exist_ok=True)
if START == 0:
    def _js(o):
        if isinstance(o, dict):
            return {k: _js(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [_js(v) for v in o]
        if isinstance(o, (int, float, str, bool)) or o is None:
            return o
        return float(o)
    print("EVENTS_JSON " + json.dumps(_js(sorted(EVENTS, key=lambda e: e[0]))))
    print("NUMBERS TOTAL", TOTAL, "CUTS", CUTS)
mc.setup_render(preview=False, samples=32)
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
sc.cycles.max_bounces = 4
if PREVIEW:
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
    sc.cycles.samples = 10
    sc.cycles.max_bounces = 3
sc.cycles.transparent_max_bounces = 16
sc.cycles.light_tree = True
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.3
try:
    sc.render.motion_blur_position = "START"
except Exception:
    pass
sc.render.film_transparent = False
sc.render.filepath = os.path.abspath("frames/f_")
if MODE == "3":
    audit()
    sys.exit(0)
if MODE == "2":
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blamed_frames.json")))
    N_ = 1
    for _n in range(1, 401):
        if START == (START * _n // TOTAL) * TOTAL // _n and any(START == c * TOTAL // _n for c in range(_n)) and END + 1 == ([c * TOTAL // _n for c in range(_n)] + [TOTAL])[[c * TOTAL // _n for c in range(_n)].index(START) + 1]:
            N_ = _n; break
    C_ = [c * TOTAL // N_ for c in range(N_)].index(START)
    for i_, f in enumerate(want):
        if (i_ % N_) == C_:
            sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
