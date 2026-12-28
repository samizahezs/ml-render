"""Ironheart / «آهن هیروبراین» - wordless Minecraft short, 49.7 s @ 30 fps, 1080x1920 (animatic 540x960).
Herobrine brings 3 iron ingots to sell to the armorer; the village flees; at night zombies crack the lone golem 3 stages;
he spends the 3 ingots healing it (3 -> 0 cracks); at dawn the armorer pays him the emerald anyway.
Story v3: script_v3.md, storyboard_v3.md (49 shots, 57.3 s).
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 10 spp). PREVIEW=2 -> animatic res, only frames in ironheart_frames.json (round robin).
PREVIEW=3 -> BVH clip audit.  World: 1 block = 1 m, +Y north, +X east, ground top z 0.
Village street runs north-south (x -3..3); west row doors face east, east row doors face west. West field = zombies (screen left),
east hill (north-east) = Herobrine. Rigs face -Y at yaw 0; yaw 90 faces +X, 180 +Y, 270 -X.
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
random.seed(27)
sc = mc.fresh_scene()
sc.frame_start = 0
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

SHOT_LIST = [('hook', 45), ('offer', 45), ('eyes_pov', 18), ('fear', 24), ('flee', 39), ('poppy_slam', 48), ('two_alone', 33), ('sad', 30), ('hill_walk', 30), ('window', 39), ('door_out', 39), ('night_wide', 42), ('baby_cu', 27), ('hill_snap', 30), ('golem_in', 36), ('g_attack', 30), ('slope_run', 24), ('more_z', 30), ('crack1', 33), ('crack2', 33), ('fence', 24), ('collapse', 42), ('impact', 36), ('skid', 30), ('build', 30), ('g_flinch', 24), ('cutoff', 18), ('sneak', 33), ('repair1', 45), ('misread', 39), ('arm_horror', 21), ('topdown', 39), ('repair3', 39), ('door_ots', 30), ('arm_wonder', 21), ('rise', 39), ('climax', 60), ('cost', 24), ('both_ends', 27), ('b2b', 42), ('g_burst', 24), ('h_burst', 24), ('dawn', 36), ('burn', 36), ('reunite', 33), ('poppy_give', 42), ('give_cu', 27), ('take', 24), ('final', 135)]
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
WET = 0.85                     # rain-wet roughness on outdoor blocks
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

# ================================================================== WORLD: north-south village street, west field, north-east hill
def hnoise(i, j, s=0):
    return (math.sin(i * 12.9898 + j * 78.233 + s * 37.719) * 43758.5453) % 1.0
W = {}
ST_X = (-3, 3)                        # street cells (path/gravel)
ST_Y = (-14, 30)
def in_street(i, j):
    return ST_X[0] <= i <= ST_X[1] and ST_Y[0] <= j <= ST_Y[1]
def hill_h(i, j):
    """north-east hill: terraces rising toward x+ / y+ (1 block per step), plateau z 7."""
    if i < 7 or j < 17:
        return 0
    return max(0, min(7, i - 6, j - 16, 40 - j))
for i in range(-32, 33):
    for j in range(-26, 40):
        W[(i, j, -1)] = ("path" if hnoise(i, j, 9) < 0.55 else "gravel") if in_street(i, j) else "grass"
        W[(i, j, -2)] = "dirt"
        h = hill_h(i, j)
        for k in range(h):
            W[(i, j, k)] = "grass" if k == h - 1 else "dirt"
# the zombies' gap (between W1 and W2) is a worn path into the field
for i in range(-9, -3):
    for j in (7, 8, 9):
        if hnoise(i, j, 4) < 0.5:
            W[(i, j, -1)] = "path"
DOORS = {}          # name -> dict(hinge world, yaw, door cell, front normal)
WINDOWS = {}
HOUSE_YAW = {}
HOUSE_O = {}
HOUSE_W = {}
def _tr(O, yaw, lx, ly):
    c, s = round(math.cos(R(yaw))), round(math.sin(R(yaw)))
    return (O[0] + lx * c - ly * s, O[1] + lx * s + ly * c)
def house(name, O, yaw, w=5, h=4, wall="oak_planks"):
    """w wide x 5 deep house in local coords (x -hw..hw, y -4..0), door at local (0,0) on the front wall (local +Y face),
    windows at local x +-(hw-1)."""
    hw = w // 2
    HOUSE_YAW[name] = yaw; HOUSE_O[name] = O; HOUSE_W[name] = w
    for lx in range(-hw, hw + 1):
        for ly in range(-4, 1):
            edge = lx in (-hw, hw) or ly in (-4, 0)
            corner = lx in (-hw, hw) and ly in (-4, 0)
            x, y = _tr(O, yaw, lx, ly)
            for z in range(0, h):
                if edge:
                    W[(x, y, z)] = "oak_log" if corner else ("cobble" if z == 0 else wall)
                else:
                    W.pop((x, y, z), None)
            W[(x, y, -1)] = "spruce_planks"
    for s_ in range(0, 3):
        for lx in range(-hw - 1, hw + 2):
            for ly in range(-5 + s_, 2 - s_):
                x, y = _tr(O, yaw, lx, ly)
                W[(x, y, h + s_)] = "spruce_planks" if s_ < 2 or ly in (-3, -1) else "dark_planks"
    for lx in range(-hw - 1, hw + 2):
        x, y = _tr(O, yaw, lx, -2)
        W[(x, y, h + 3)] = "dark_planks"
    dx, dy = _tr(O, yaw, 0, 0)
    W.pop((dx, dy, 0), None); W.pop((dx, dy, 1), None)
    hx, hy = _tr(O, yaw, -0.5, 0.5)
    nx, ny = _tr((0, 0), yaw, 0, 1)
    DOORS[name] = {"hinge": (hx, hy), "yaw": yaw, "cell": (dx, dy), "n": (nx, ny)}
    for wx in (-(hw - 1), hw - 1):
        x, y = _tr(O, yaw, wx, 0)
        W.pop((x, y, 1), None)
        WINDOWS[f"{name}_{wx}"] = {"cell": (x, y), "yaw": yaw, "O": O, "lx": wx}
# east row (doors face WEST into the street, yaw 90): E0 south, HA = the armorer, E2 = two witnesses
house("E0", (4, 3), 90, w=5)
house("HA", (4, 10), 90, w=5)          # armorer: door (4,10), windows y 9 / 11; blast furnace at (3, 11)
house("E2", (4, 14), 90, w=5)          # shares the y=12 wall with HA: windows y 13 / 15
# west row (doors face EAST, yaw 270)
house("W1", (-4, 3), 270, w=5)
house("W2", (-4, 14), 270, w=7)        # gap y 6..10 between W1 and W2 = the zombies' way in from the west field
house("W3", (-4, 21), 270, w=5)
# blast furnace (the armorer's job site) against HA's front wall, under its north window
FURN_C = (3, 11)
# trees: west field edges + east, away from the zombies' gap and every camera line
TREES = [(-16, 20, 6), (-18, 1, 5), (-14, -9, 6), (-22, 12, 6), (-12, 30, 5), (14, 4, 6), (12, -8, 5), (18, 12, 6),
         (-8, -18, 6), (8, -20, 5), (24, 30, 6), (2, 36, 6), (-26, -4, 5), (21, -2, 6)]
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
    return nb[2] < -2 or abs(nb[0]) > 32 or nb[1] < -26 or nb[1] > 39
world = vox(W, "World", skip_outer=w_outer)
def solid_at(x, y, z):
    return W.get((int(round(x)), int(round(y)), int(math.floor(z)))) not in (None, "oak_leaves")
def ground_z(x, y):
    return float(hill_h(int(round(x)), int(round(y))))

def busy(i, j):
    return (i >= 3 and j >= 16) or in_street(i, j) or W.get((i, j, hill_h(i, j) - 1)) not in ("grass",) or (i, j, hill_h(i, j)) in W or (-10 <= i <= -3 and 5 <= j <= 11)
GRASS_PTS, FLOWERS = [], {"poppy": [], "dandelion": [], "cornflower": [], "oxeye_daisy": [], "azure_bluet": []}
for i in range(-28, 29):
    for j in range(-22, 36):
        if busy(i, j):
            continue
        r = hnoise(i, j, 3); z_ = float(hill_h(i, j))
        if r < 0.3:
            GRASS_PTS.append((i + hnoise(i, j, 4) * 0.4 - 0.2, j + hnoise(i, j, 5) * 0.4 - 0.2, z_))
        elif r < 0.33:
            FLOWERS[list(FLOWERS)[int(hnoise(i, j, 6) * 5)]].append((i, j, z_))
cross_batch("Grass", "block/short_grass.png", GRASS_PTS, 1.0, tint=mc.GRASS_TINT)
for k, pts in FLOWERS.items():
    cross_batch("Flower_" + k, f"block/{k}.png", pts, 1.0)

def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

# ---- blast furnace (front faces west = the street); lit front + warm glow in daylight, dark at night
M_BF_SIDE = tex_mat("block/blast_furnace_side.png", alpha=False, rough=0.8)
M_BF_TOP = tex_mat("block/blast_furnace_top.png", alpha=False, rough=0.8)
M_BF_FRONT = tex_mat("block/blast_furnace_front.png", alpha=False, rough=0.8)
M_BF_ON = tex_mat("block/blast_furnace_front_on.png", alpha=False, emission=1.6, vfrac=1.0, rough=0.8, key="bf_on")
_mbf = MB("BlastFurnace")
_mbf.add((FURN_C[0], FURN_C[1], 0), [((0, 0, 0), (16, 16, 16), {"west": (M_BF_FRONT, None), "east": (M_BF_SIDE, None), "north": (M_BF_SIDE, None),
                                                               "south": (M_BF_SIDE, None), "up": (M_BF_TOP, None), "down": (M_BF_TOP, None)})])
FURNACE = _mbf.build()
_mbo = MB("BlastFurnaceOn")
_mbo.add((FURN_C[0] - 0.003, FURN_C[1], 0), [((0, 0, 0), (16, 16, 16), {"west": (M_BF_ON, None)})])
FURNACE_ON = _mbo.build()
FURN_LT = mc.point_light((FURN_C[0] - 0.9, FURN_C[1], 0.6), energy=0, color=mc.srgb((1.0, 0.6, 0.3)), name="FurnaceGlow", size=0.3)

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
def door(name, f, open_, dur=5):
    o = DOOR_OB[name]; y0 = DOORS[name]["yaw"]
    okey(o, f, rot=(0, 0, y0 + (0 if open_ else 100)))
    okey(o, f + dur, rot=(0, 0, y0 + (100 if open_ else 0)))
    DOOR_STATE[name] = open_
    EVENTS.append((f if open_ else f + dur, "door_open" if open_ else "door_close", {"name": name}))
def door_set(name, f, open_):
    o = DOOR_OB[name]; y0 = DOORS[name]["yaw"]
    okey(o, f, rot=(0, 0, y0 + (100 if open_ else 0)))
# door break overlay on HA's door: destroy-stage quads on the street face (stages 0-4; heavier = stacked layers)
def dcrack_mat(stage, name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(f"block/destroy_stage_{stage}.png"); t.interpolation = "Closest"
    bw = N.new("ShaderNodeRGBToBW"); L.new(t.outputs["Color"], bw.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(bw.outputs[0], inv.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.3; mul.use_clamp = True
    L.new(inv.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], b.inputs["Alpha"])
    b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); b.inputs["Roughness"].default_value = 1.0
    try:
        m.blend_method = "HASHED"; m.shadow_method = "NONE"
    except Exception:
        pass
    return m
DCRACK_MATS = [dcrack_mat(s_, f"DoorCrack{s_}") for s_ in range(5)]
DCRACK_LEVELS = {1: [1], 2: [2], 3: [3], 4: [4], 5: [4, 2], 6: [4, 3, 1]}
DCRACK = {}
for lvl, stages in DCRACK_LEVELS.items():
    obs_ = []
    for q, st in enumerate(stages):
        for k in (0, 1):
            o = plane(f"DCrack{lvl}_{q}_{k}", 0.0, 0.0, 1.0, 1.0, 0.0, DCRACK_MATS[st])
            o.parent = DOOR_OB["HA"]
            # door-local: leaf spans local x 0..1 (from the hinge), the street face is local -y (south face before yaw)
            o.rotation_euler = (R(90), 0, R(90 * ((q + k) % 2) * 0))
            o.location = (0.0, 0.003 + 0.0015 * q, k * 1.0)
            o.visible_shadow = False
            obs_.append(o)
    DCRACK[lvl] = obs_
def door_crack(f, lvl):
    for l_, obs_ in DCRACK.items():
        for o in obs_:
            o.hide_render = (l_ != lvl); o.keyframe_insert("hide_render", frame=f)
    if lvl:
        EVENTS.append((f, "door_crack", {"lvl": lvl}))

# dim warm interior wall seen through every window and doorway
def quad4(name, pts, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
WIN_BACK = tex_mat("block/oak_planks.png", alpha=False, emission=0.18, tint=(1.0, 0.8, 0.6), key="winback")
for hn in DOORS:
    O_ = HOUSE_O[hn]; yw = HOUSE_YAW[hn]; hw = HOUSE_W[hn] // 2 - 0.55
    a = _tr(O_, yw, hw, -3.45); b = _tr(O_, yw, -hw, -3.45)
    quad4("Back_" + hn, [(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], 3.0), (a[0], a[1], 3.0)], WIN_BACK)
INTERIOR = {}
for hn, d in DOORS.items():
    p_ = _tr(HOUSE_O[hn], HOUSE_YAW[hn], 0, -2.0)
    INTERIOR[hn] = mc.point_light((p_[0], p_[1], 2.2), energy=60, color=mc.srgb((1.0, 0.7, 0.4)), name="Interior_" + hn, size=0.5)
# wall torches beside the doors (street side), lit at night
M_TORCH = tex_mat("block/torch.png", alpha=True, emission=0.0, rough=0.9)
TORCH_FLAME = flat_mat("TorchFlame", (1.0, 0.82, 0.45), emission=9.0)
TORCH_LT = []
for hn in ("E0", "HA", "E2", "W1", "W2", "W3"):
    d = DOORS[hn]; nx, ny = d["n"]
    cx, cy = d["cell"]
    p_ = V((cx + nx * 0.58, cy + ny * 0.58, 2.55))                      # above the door (windows sit beside every door)
    st_ = box("TorchStick_" + hn, (0.07, 0.07, 0.36), flat_mat("Stick", (0.42, 0.3, 0.16)), p_ + V((0, 0, -0.32)))
    st_.rotation_euler = (R(-22 * ny), R(22 * nx), 0)
    fl_ = box("TorchFlame_" + hn, (0.09, 0.09, 0.1), TORCH_FLAME, p_ + V((nx * 0.07, ny * 0.07, 0.0)))
    lt_ = mc.point_light(p_ + V((nx * 0.25, ny * 0.25, 0.15)), energy=0, color=mc.srgb((1.0, 0.66, 0.32)), name="Torch_" + hn, size=0.15)
    TORCH_LT.append(lt_)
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
H_EM, H_EYEL = glow_rig(hero, "entity/player/herobrine_glow.png", (0.85, 0.95, 1.0))
def eyes(f, v, light=None):
    H_EM.default_value = v; H_EM.keyframe_insert("default_value", frame=f)
    H_EYEL.data.energy = (light if light is not None else v * 0.35); H_EYEL.data.keyframe_insert("energy", frame=f)
HERO_FACES = face_variants(hero, "entity/player/herobrine.png", "entity/player", {
    "sad": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS", 13: ".S....S.", 14: "SSSMMSSS", 15: "SSMSSMSS"}),
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSSSSSS", 15: "SSMMMMSS"}),
    "smile": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SDSSSSDS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),
    "smile2": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SSSSSSSS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),   # final hold: clean closed U
    "set": _px_edits({10: "SBSSSSBS", 11: "SSBSSBSS"}),                 # inner brow ends low = resolve (not anger: no mouth change)
})
def face(f, which=None):
    for k_, s_ in HERO_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)

# ---- villagers: composite skin (base + biome + profession) per villager, with expression variants (brows + eyes)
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
    # rows 8-17 = the 8x10 face; row 13 = unibrow, row 14 = eyes (white outer, green pupil inner)
    "fear": _vedits({12: "SBBSSBBS", 13: "SWWSSWWS", 14: "LWG..GWL"}),          # brows up + split, tall white eyes, small pupils
    "happy": _vedits({12: "SBBBBBBS", 13: "SSSSSSSS"}),                          # brows lifted: delight
    "wonder": _vedits({12: "SSBBBBSS", 13: "SBSSSSBS", 14: "LWG..GWL"}),         # soft arch: wonder / gratitude
    "sleep": _vedits({13: "SSSSSSSS", 14: "SBBSSBBS"}),                          # eyes shut: two dark lid lines
}
VFACE_SOCKS = {}
def villager(name, profession):
    tex = _composite(["entity/villager/villager.png", "entity/villager/type/plains.png", f"entity/villager/profession/{profession}.png"],
                     f"ih_{name.lower()}.png")
    m = mc.material([tex], alpha=True).copy()
    r = mc.Rig(name, mc.VILLAGER, m, 64, 64, overlay_mat=m)
    r["arms"].rotation_euler.x = math.radians(-43)
    r.root.scale = (0.92,) * 3
    VFACE_SOCKS[name] = face_variants(r, tex, "entity/villager", VFACES)
    return r
def vface(rig, f, which=None):
    for k_, s_ in VFACE_SOCKS[rig.name].items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
arm = villager("Armorer", "armorer")
vA = villager("VillagerA", "farmer")          # W2
vB = villager("VillagerB", "librarian")       # E2 (window witness)
vD = villager("VillagerD", "cleric")          # E2 (window witness)
vC = villager("VillagerC", "fisherman")       # W3
vE = villager("VillagerE", "shepherd")        # W1 (hook background)
vF = villager("VillagerF", "mason")           # E0 (hook background)
VILLS = [arm, vA, vB, vD, vC, vE, vF]

# ---- hurt tint helper (own material per mob)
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

# ---- iron golem with keyed crack stages (0 none, 1 low, 2 medium, 3 high) + hurt tint
class Golem:
    def __init__(self, name):
        self.rig = mc.iron_golem(name)
        m = own_material(self.rig)
        nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
        col = bsdf.inputs["Base Color"].links[0].from_socket
        self.cr = {}
        for stage in ("low", "medium", "high"):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = mc._img(f"entity/iron_golem/iron_golem_crackiness_{stage}.png"); t.interpolation = "Closest"
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
            nt.links.new(t.outputs["Alpha"], mul.inputs[0])
            mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[1]); nt.links.new(t.outputs["Color"], mx.inputs[2])
            col = mx.outputs[0]; self.cr[stage] = mul.inputs[1]
        nt.links.new(col, bsdf.inputs["Base Color"])
        self.stage = 0
        self.hurt = add_hurt(m)
        self.crack(0, 0)
    def crack(self, stage, frame):
        names = {1: "low", 2: "medium", 3: "high"}
        for s, sock in self.cr.items():
            sock.default_value = 1.0 if names.get(self.stage) == s else 0.0; sock.keyframe_insert("default_value", frame=frame - 1)
        for s, sock in self.cr.items():
            sock.default_value = 1.0 if names.get(stage) == s else 0.0; sock.keyframe_insert("default_value", frame=frame)
        if frame > 0:
            EVENTS.append((frame, "crack", {"from": self.stage, "to": stage}))
        self.stage = stage
GOL = Golem("Golem")
golem = GOL.rig

# ---- zombies (Java zombie = player model + zombie.png; arms held forward when hunting)
ZOMBIES = []
ZHURT = {}
for _i in range(10):
    z_ = mc.steve(f"Zombie{_i}", skin="entity/zombie/zombie.png")
    ZHURT[z_.name] = add_hurt(own_material(z_))
    ZOMBIES.append(z_)
Zd, Z1, Z2, Z3, Z4, Z5, Z6, Z7, Z8, Z9 = ZOMBIES
_btex = _composite(["entity/villager/villager.png", "entity/villager/type/plains.png"], "ih_baby.png")
_bm = mc.material([_btex], alpha=True).copy()
baby = mc.Rig("Baby", mc.VILLAGER, _bm, 64, 64, overlay_mat=_bm, scale=0.5, head_scale=1.5)
baby["arms"].rotation_euler.x = math.radians(-43)
BFACE = face_variants(baby, _btex, "entity/villager", {"fear": VFACES["fear"], "happy": VFACES["happy"]})
def bface(f, which=None):
    for k_, s_ in BFACE.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
bz = mc.Rig("BabyZombie", mc._player_parts(), mc.material(["entity/zombie/zombie.png"], alpha=True), 64, 64, scale=0.5, head_scale=1.5)
bz.root.scale = (0.5,) * 3
ZHURT[bz.name] = add_hurt(own_material(bz))
ZOMBIES.append(bz)

RIGS = [hero, arm, vA, vB, vD, vC, vE, vF, golem, baby] + ZOMBIES
ZARMS = (-90, 0, 0)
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
    "dawn": dict(ramp=((1.0, 0.66, 0.46), (0.62, 0.55, 0.68), (0.26, 0.32, 0.58)), sky=0.85, stars=0.0, sun=(40, 4, 2.6, (1.0, 0.62, 0.38)),
                 moon=0.35, fill=0.7, cloud=0.5, torch=100.0, interior=80.0, furnace=False),
    "sunrise": dict(ramp=((1.0, 0.74, 0.5), (0.8, 0.72, 0.74), (0.36, 0.5, 0.86)), sky=0.95, stars=0.0, sun=(40, 11, 3.2, (1.0, 0.76, 0.52)),
                    moon=0.0, fill=0.7, cloud=0.65, torch=0.0, interior=40.0, furnace=False),
    "morning": dict(ramp=((0.9, 0.9, 0.86), (0.66, 0.78, 0.95), (0.33, 0.55, 0.95)), sky=1.0, stars=0.0, sun=(30, 30, 3.6, (1.0, 0.94, 0.82)),
                    moon=0.0, fill=0.65, cloud=0.8, torch=0.0, interior=25.0, furnace=True),
}
MOON_AZ, MOON_EL = 250, 42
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
    hide(FURNACE_ON, f, not s["furnace"]); lkey(FURN_LT, f, 90.0 if s["furnace"] else 0.0)

# ================================================================== lightning (Herobrine's arrival: one summoned bolt, no storm)
BOLT_MAT = bpy.data.materials.new("BoltMat"); BOLT_MAT.use_nodes = True
_bn = BOLT_MAT.node_tree; _bn.nodes.remove(_bn.nodes["Principled BSDF"])
_be = _bn.nodes.new("ShaderNodeEmission"); _be.inputs[0].default_value = (0.78, 0.86, 1.0, 1); _be.inputs[1].default_value = 30
_bn.links.new(_be.outputs[0], _bn.nodes["Material Output"].inputs[0])
FLASH_SUN = mc.sun(rot=(30, 0, 180), energy=0.0, color=(0.62, 0.74, 1.0), name="BoltSun")
FLASH_SUN.data.angle = R(0.6)
def bolt(frame, target, height=40, life=3, seed=0, flash=6000, sun=3.6, sun_rot=None):
    rnd = random.Random(seed)
    pts = [V(target) + V((0, 0, height))]
    while pts[-1].z > target[2] + 0.5:
        p = pts[-1]
        pts.append(V((target[0] + rnd.uniform(-1.5, 1.5) * (p.z - target[2]) / height * 3,
                      target[1] + rnd.uniform(-1.5, 1.5) * (p.z - target[2]) / height * 3, p.z - rnd.uniform(1.5, 3.5))))
    pts[-1] = V(target)
    Vv, F = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; L = d.length; q = d.to_track_quat("Z", "Y"); w = 0.14
        cs = [V((-w, -w, 0)), V((w, -w, 0)), V((w, w, 0)), V((-w, w, 0))]
        n = len(Vv)
        Vv += [tuple(a + q @ c) for c in cs] + [tuple(a + q @ (c + V((0, 0, L)))) for c in cs]
        F += [[n, n + 1, n + 5, n + 4], [n + 1, n + 2, n + 6, n + 5], [n + 2, n + 3, n + 7, n + 6], [n + 3, n, n + 4, n + 7]]
    me = bpy.data.meshes.new("Bolt"); me.from_pydata(Vv, [], F); me.materials.append(BOLT_MAT)
    o = link(bpy.data.objects.new("Bolt", me)); o.visible_shadow = False
    hide(o, 0, True); hide(o, frame, False); hide(o, frame + life, True)
    fl = mc.point_light(V(target) + V((0, 0, 6)), energy=0, color=(0.8, 0.88, 1.0), name="BoltFlash", size=3)
    nxt = cut_after(frame)
    for ff, e in [(frame - 1, 0), (frame, flash), (frame + 1, flash * 0.2), (frame + 2, flash * 0.65), (frame + life + 1, 0), (nxt, 0)]:
        lkey(fl, ff, e)
    if sun_rot:
        FLASH_SUN.rotation_euler = [R(a) for a in sun_rot]; FLASH_SUN.keyframe_insert("rotation_euler", frame=frame - 1)
    for ff, e in [(frame - 1, 0.0), (frame, sun), (frame + 1, sun * 0.2), (frame + 2, sun * 0.65), (frame + 3, 0.0)]:
        lkey(FLASH_SUN, ff, e)
    EVENTS.append((frame, "thunder", {"near": True}))
    return o, fl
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

# ================================================================== STORY v3 (script_v3.md / storyboard_v3.md): 49 shots, 57.3 s
# geography: street x -3..3 (north-south). East row: E0 (door 4,3), HA armorer (door 4,10, furnace 3,11, windows y 9/11),
# E2 (door 4,14). West row: W1, W2 (door -4,14), W3. Zombies' gap y 6..10 (west field = screen left). Hill NE (screen right).
# Night fight: the golem stands at G_F facing west, the baby behind its right; it collapses facing NORTH at GC over the
# sitting baby (BABY_C, between its planted arms, under its head). Herobrine repairs from the golem's back (south side).
ARM_W = V((1.92, 11.05, 0.0))
H0 = V((0.0, 8.2, 0.0))
SNEAK = 28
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
def look(rig, f, tgt, hz=None, extra=(0, 0, 0), base_yaw=None, frm=None):
    if hz is None:
        hz = {"Golem": 2.45}.get(rig.name, 1.62 * (0.92 if rig in VILLS else 1.0))
    p, y = head_to(rig, tgt, hz=hz, base_yaw=base_yaw, frm=frm)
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

# ---- items: 3 iron ingots fanned in Herobrine's right hand, the emerald (armorer -> Herobrine), the poppy (golem -> Herobrine left)
ING_S = socket(hero, "arm_r", "IngotSock", (-1.0, -2.2, -10.8), (0, 0, 0))
INGOTS = []
for _k, _off in enumerate(((-0.085, 0.012, 0.0), (0.0, -0.03, 0.01), (0.085, 0.012, 0.0))):
    _o = item_obj(f"Ingot{_k}", "item/iron_ingot.png", 0.0128, grip=(8.0, 8.0)); _o.parent = ING_S; _o.location = _off
    INGOTS.append(_o)
EM_SOCK = (0.0, -2.2, -8.0)
EM_A_S = socket(arm, "arms", "EmArmSock", EM_SOCK, (0, 0, 0))
EM_A = item_obj("EmeraldArm", "item/emerald.png", 0.0145, grip=(8.0, 9.0)); EM_A.parent = EM_A_S
EM_H_S = socket(hero, "arm_r", "EmHeroSock", (-1.0, -2.2, -10.8), (0, 0, 0))
EM_H = item_obj("EmeraldHero", "item/emerald.png", 0.0135, grip=(8.0, 8.0)); EM_H.parent = EM_H_S
POP_G_S = socket(golem, "arm_r", "PopGolemSock", (0.0, -3.6, -25.0), (0, 0, 0))
POP_G = item_obj("PoppyGolem", "block/poppy.png", 0.026, grip=(7.5, 14.0)); POP_G.parent = POP_G_S
POP_H_S = socket(hero, "arm_l", "PopHeroSock", (1.0, -1.0, -11.0), (0, 0, 0))
POP_H = item_obj("PoppyHero", "block/poppy.png", 0.022, grip=(7.5, 14.0)); POP_H.parent = POP_H_S
ALL_ITEMS = INGOTS + [EM_A, EM_H, POP_G, POP_H]
ATTACHED["Herobrine"] = INGOTS + [EM_H, POP_H]
ATTACHED["Armorer"] = [EM_A]
ATTACHED["Golem"] = [POP_G]
N_ING = {}
def ingots(f, n):
    """show exactly n ingots from frame f (count kept in N_ING for the continuity check)."""
    N_ING[f] = n
    for k_, o in enumerate(INGOTS):
        item_vis(o, f, k_ < n)
ITEM_LOG = {}
def item_vis(o, f, vis):
    ITEM_LOG.setdefault(o.name, []).append((f, vis))
    o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)

# ---- particles: iron puff, death poof, fire on burning zombies, blast ring
M_IRON = mc.material(["block/iron_block.png"])
def iron_puff(f, pos):
    burst(f, pos, 10, M_IRON, spread=0.55, up=1.1, size=0.07, life=14, gravity=3.0, floor=0.05, seed=f)
    smoke(f, pos, n=3, size=0.22)
    ev(f, "repair")
POOF_M = flat_mat("Poof", (0.86, 0.86, 0.86), emission=0.6)
def poof(f, pos, n=10):
    for q in range(n):
        o = sprite("Poof", SMOKE_MATS[q % 4], 0.5)
        rnd = random.Random(f * 31 + q)
        p0 = V(pos) + V((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), rnd.uniform(0.0, 1.4)))
        nxt = cut_after(f) - 1
        keys = [(f - 1, p0, 0.0), (f, p0, 0.9), (f + 8, p0 + V((0, 0, 0.35)), 1.2), (f + 18, p0 + V((0, 0, 0.7)), 0.0)]
        keys = [k for k in keys if k[0] <= nxt]
        if keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
    ev(f, "poof")
FIRE_M = tex_mat("block/fire_0.png", alpha=True, emission=4.0, vfrac=1 / 32, key="fire0")
def burn(rig, f0, f1):
    """MC entity fire: fire quads around the body (parented to the root) from f0 until the poof at f1."""
    obs_ = []
    for q, (dx, dy, rz) in enumerate(((0, -0.2, 0), (0.2, 0, 90), (0, 0.2, 180), (-0.2, 0, 270))):
        for k_ in (0, 1):
            o = plane(f"Fire_{rig.name}_{q}_{k_}", -0.36, 0.0, 0.36, 0.0, 0.0, FIRE_M)
            me = o.data
            me.vertices[0].co = (-0.36, 0.0, 0.0); me.vertices[1].co = (0.36, 0.0, 0.0)
            me.vertices[2].co = (0.36, 0.0, 0.95); me.vertices[3].co = (-0.36, 0.0, 0.95)
            uv = me.uv_layers[0]
            for i_, c_ in enumerate([(0, 1 - 1 / 32), (1, 1 - 1 / 32), (1, 1), (0, 1)]):
                uv.data[i_].uv = c_
            o.parent = rig.root; o.location = (dx, dy, 0.05 + k_ * 0.9); o.rotation_euler = (0, 0, R(rz))
            o.visible_shadow = False
            hide(o, 0, True); hide(o, f0, False); hide(o, f1, True)
            obs_.append(o)
    ATTACHED.setdefault(rig.name + "_fire", []).extend(obs_)
    lt = mc.point_light((0, 0, 1.0), energy=0, color=mc.srgb((1.0, 0.6, 0.25)), name="FireL_" + rig.name, size=0.4)
    lt.parent = rig.root; lt.location = (0, 0, 1.1)
    lkey(lt, 0, 0); lkey(lt, f0 - 1, 0); lkey(lt, f0, 60); lkey(lt, f1 - 1, 60); lkey(lt, f1, 0)
    ev(f0, "burn")
RING_M = flat_mat("BlastRing", (0.85, 0.96, 1.0), emission=9.0)
def blast_ring(f, center, r1=7.0, dur=8):
    o = ring_mesh("BlastRing", RING_M, 0.82, 1.0); o.location = V(center) + V((0, 0, 0.35))
    o.scale = (0.01,) * 3; o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=f - 1)
    for k_ in range(dur + 1):
        t = k_ / dur
        s_ = 0.3 + (r1 - 0.3) * (1 - (1 - t) ** 2)
        o.scale = (s_, s_, 1.0); o.keyframe_insert("scale", frame=f + k_)
    o.scale = (0.01,) * 3; o.keyframe_insert("scale", frame=f + dur + 1)
    lt = mc.point_light(V(center) + V((0, 0, 1.4)), energy=0, color=mc.srgb((0.8, 0.92, 1.0)), name="BlastL", size=1.0)
    for ff, e in [(f - 1, 0), (f, 3000), (f + 3, 1500), (f + dur, 0)]:
        lkey(lt, ff, e)
    ev(f, "blast")

# ---- motion helpers
def zwalk(z, f0, f1, p0, p1, period=14, amp=24, **kw):
    walk(z, f0, f1, p0, p1, period=period, amp=amp, arms=False, lean=2, **kw)
    for f_ in list(range(f0, f1, 4)) + [f1]:
        s_ = math.sin((f_ - f0) / period * 6.283) * 5
        z.key(f_, arm_r=(-90 + s_, 0, 0), arm_l=(-90 - s_, 0, 0))
    ev(f0 + 2, "zombie_say", {"rig": z.name})
def zstand(z, f, p, yaw):
    snap(z, f, loc=p, yaw=yaw); rest(z, f, arm_r=ZARMS, arm_l=ZARMS)
def zhit(z, f, target=None):
    """zombie strike: both arms rise (anticipation) then swing down onto the target on frame f."""
    z.key(f - 7, arm_r=(-92, 0, 0), arm_l=(-92, 0, 0))
    z.key(f - 3, arm_r=(-122, 0, 0), arm_l=(-118, 0, 0), body=(-4, 0, 0))
    z.key(f, arm_r=(-84, 0, 0), arm_l=(-86, 0, 0), body=(5, 0, 0))
    z.key(f + 6, arm_r=(-90, 0, 0), arm_l=(-90, 0, 0), body=(0, 0, 0))
    ev(f, "zombie_hit", {"rig": z.name})
def fling(rig, f0, p0, p1, h=1.6, dur=12, end_pitch=-90, land_z=0.29, spin=0.0):
    """knockback arc from p0 to p1, landing on its back (pitch -90) at frame f0+dur."""
    p0, p1 = V(p0), V(p1)
    y0 = yaw_of(rig)
    for k_ in range(0, dur + 1, 1):
        t = k_ / dur
        e = 1 - (1 - t) ** 1.6
        p = p0.lerp(p1, e); p.z = p0.z + (land_z - p0.z) * e + 4 * h * t * (1 - t)
        root(rig, f0 + k_, loc=p, yaw=y0 + spin * t, pitch=end_pitch * min(1.0, t * 1.15))
    rig.key(f0, arm_r=(-150, 0, 0), arm_l=(-150, 0, 0)) if rig in ZOMBIES else None
    rig.key(f0 + dur, arm_r=(-170, 0, 12), arm_l=(-170, 0, -12)) if rig in ZOMBIES else None
    ev(f0 + dur, "land", {"rig": rig.name})
def get_up(rig, f0, dur=12):
    st = _root[rig.name]; p = V(st["loc"]); p.z = 0.0
    root(rig, f0); root(rig, f0 + dur, loc=p, pitch=0.0)
    rig.key(f0, arm_r=(-170, 0, 12), arm_l=(-170, 0, -12)); rig.key(f0 + dur, arm_r=ZARMS, arm_l=ZARMS)
def toss_up(rig, f0, p0, p1, h=4.5, dur=14):
    """golem throw: straight up high and away (lands outside the shot)."""
    p0, p1 = V(p0), V(p1)
    for k_ in range(0, dur + 1):
        t = k_ / dur
        p = p0.lerp(p1, t); p.z = p0.z + h * (1 - (1 - t) ** 2)
        root(rig, f0 + k_, loc=p, pitch=-40 * t, roll=25 * t)
    rig.key(f0, arm_r=(-160, 0, 0), arm_l=(-160, 0, 0))
def golem_swing(f, arm_="arm_r", reach=-62):
    golem.key(f - 6, **{arm_: (14, 0, 0)}); golem.key(f, **{arm_: (reach, 0, 0)}); golem.key(f + 4, **{arm_: (reach + 30, 0, 0)})
    golem.key(f + 12, **{arm_: (0, 0, 0)})
    ev(f, "golem_attack")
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

# ---- v3 additions
def _hz(rig):
    return {"Golem": 2.45, "Baby": 0.98, "BabyZombie": 1.0}.get(rig.name, 1.62 * (0.92 if rig in VILLS else 1.0))
_look_v1 = look
def look(rig, f, tgt, hz=None, extra=(0, 0, 0), base_yaw=None, frm=None):
    return _look_v1(rig, f, tgt, hz=hz if hz is not None else _hz(rig), extra=extra, base_yaw=base_yaw, frm=frm)
_clamp_head(baby, 20)
ATTACHED.setdefault("Baby", [])
def bstand(f, p, yaw):
    snap(baby, f, loc=p, yaw=yaw); rest(baby, f, arms=(-43, 0, 0))
BABY_SIT = dict(leg_r=(-70, 0, 10), leg_l=(-70, 0, -10), arms=(-60, 0, 0))
BABY_SIT_Z = -0.155                                     # hips 0.22 m up: the robe hem rests on the grass
def bsit(f, p, yaw, look_at=None):
    snap(baby, f, loc=V((p[0], p[1], BABY_SIT_Z)), yaw=yaw); rest(baby, f, **BABY_SIT)
def bwalk(f0, f1, p0, p1, period=8, **kw):
    kw.setdefault("amp", 30); kw.setdefault("arms", False); kw.setdefault("bob", 0.02); kw.setdefault("sound", False)
    walk(baby, f0, f1, p0, p1, period=period, **kw)
    baby.key(f1, arms=(-43, 0, 0))
    ev(f0 + 2, "baby_steps")
def zlunge(z, f, d=0.35):
    """zombie lunge: a quick step at the target with the arms thrust forward on frame f."""
    p_ = where(z); y_ = yaw_of(z); q_ = p_ + fwd(y_) * d
    root(z, f - 3, loc=p_); root(z, f, loc=q_); root(z, f + 7, loc=q_)
    z.key(f - 5, arm_r=(-100, 0, 0), arm_l=(-100, 0, 0), body=(-4, 0, 0)); z.key(f, arm_r=(-82, 0, 0), arm_l=(-84, 0, 0), body=(10, 0, 0))
    z.key(f + 7, arm_r=ZARMS, arm_l=ZARMS, body=(0, 0, 0))
    ev(f, "zombie_hit", {"rig": z.name})
def gfling(f, z, p1, h=3.2, dur=14, spin=0.0):
    """the real golem attack: arms dip (anticipation) -> both arms swing UP on frame f -> the zombie launches in a high arc."""
    golem.key(f - 8, arm_r=(0, 0, 4), arm_l=(0, 0, -4), body=(0, 0, 0))
    golem.key(f - 4, arm_r=(22, 0, 8), arm_l=(22, 0, -8), body=(6, 0, 0))
    golem.key(f, arm_r=(-70, 0, 8), arm_l=(-70, 0, -8), body=(-4, 0, 0))
    golem.key(f + 4, arm_r=(-118, 0, 8), arm_l=(-118, 0, -8), body=(-8, 0, 0))
    golem.key(f + 14, arm_r=(-20, 0, 4), arm_l=(-20, 0, -4), body=(0, 0, 0))
    root(z, f - 3)
    fling(z, f - 2, where(z), p1, h=h, dur=dur, spin=spin)
    flash(ZHURT[z.name], f - 2); shake(f, 4, 0.035)
    ev(f, "golem_attack"); ev(f + 1, "zombie_hurt", {"rig": z.name})
# collapsed golem pose (solved offline, v3/gpose.py): root pitch 45 fwd, legs -14, arms -78, root lift 0.202
GCOL = dict(leg_r=(-14, 0, 0), leg_l=(-14, 0, 0), arm_r=(-78, 0, 4), arm_l=(-78, 0, -4), body=(0, 0, 0), head=(-28, 0, 0))
GCOL_PITCH, GCOL_DZ = 45.0, 0.202
def gcollapsed(f, loc, yaw, **extra):
    snap(golem, f, loc=V(loc) + V((0, 0, GCOL_DZ)), yaw=yaw, pitch=GCOL_PITCH); p_ = dict(GCOL); p_.update(extra); golem.key(f, **p_)
def zback(z, f0, f1, hits, target_yaw=None):
    for h_ in hits:
        zhit(z, h_)

# ---- per-rig quick placements
def place(r_, f, p, yaw, **pose_):
    hide(r_, f, False); snap(r_, f, loc=p, yaw=yaw); rest(r_, f, **pose_)
def zplace(z, f, p, yaw):
    hide(z, f, False); zstand(z, f, p, yaw)
def offall(f, keep=()):
    for r_ in RIGS:
        if r_ not in keep:
            hide(r_, f, True)

# ================================================================== initial state
for r_ in RIGS:
    rest(r_, 0)
for z_ in ZOMBIES:
    hide(z_, 0, True); rest(z_, 0, arm_r=ZARMS, arm_l=ZARMS)
hide(golem, 0, True); hide(baby, 0, True)
YAW_H0 = yaw_to(H0, ARM_W)
root(hero, 0, loc=H0 - fwd(YAW_H0) * 0.5, yaw=YAW_H0)
root(arm, 0, loc=ARM_W, yaw=90)
for r_, p_, y_ in ((vA, V((-2.55, 13.3, 0)), 110), (vB, V((2.45, 14.9, 0)), 230), (vD, V((2.1, 16.3, 0)), 200),
                   (vC, V((-2.4, 20.2, 0)), 120), (vE, V((-2.55, 2.55, 0)), 60), (vF, V((2.2, 3.3, 0)), 290)):
    root(r_, 0, loc=p_, yaw=y_)
for hn in ("E0", "HA", "E2", "W1", "W2", "W3"):
    door_set(hn, 0, True)
door_crack(0, None)
for o in ALL_ITEMS:
    item_vis(o, 0, False)
ingots(0, 3)
face(0, None); eyes(0, 3.0)
for v_ in VILLS:
    vface(v_, 0, None)
bface(0, None)
GOL.crack(0, 0)
grade(0, (1.0, 1.0, 1.0))
lkey(KEY, 0, 0); lkey(FILL, 0, 0); lkey(CAM_FILL, 0, 0)
H_ARM_CHEST = (-55, 0, 41)
H_ARM_OFFER = (-84, 0, 14)
H_ARM_LOW = (-44, 0, 10)
H_ARM_SHOW = (-64, 0, 28)
NIGHT_KEY = (0.72, 0.8, 1.0)

def solve_golem_arm(root_loc, yaw, rots, target, arm_="arm_r", px=(0.0, -3.6, -25.0)):
    best = None
    for st, rng in ((4, None), (1, 6), (0.25, 2)):
        if rng is None:
            ra, rb = (-130, 10), (-50, 50)
        else:
            ra, rb = (best[1] - rng, best[1] + rng), (best[2] - rng, best[2] + rng)
        a = ra[0]
        while a <= ra[1] + 1e-6:
            b = rb[0]
            while b <= rb[1] + 1e-6:
                rr = dict(rots); rr[arm_] = (a, 0, b)
                d = (fk("golem", root_loc, yaw, rr, arm_, px) - V(target)).length
                if best is None or d < best[0]:
                    best = (d, a, b)
                b += st
            a += st
    return (round(best[1], 2), 0, round(best[2], 2)), best[0]
def arms_slim(r_, f0, f1):
    if "arms" not in r_.parts:
        return
    ob = r_["arms"]
    for ff, sx in ((f0 - 3, 1.0), (f0, 0.78), (f1, 0.78), (f1 + 3, 1.0)):
        ob.scale = (sx, 1.0, 1.0); ob.keyframe_insert("scale", frame=ff)
def door_pts(hn, side=0.07):
    d = DOORS[hn]; cx, cy = d["cell"]; nx, ny = d["n"]
    hx, hy = d["hinge"]
    sx, sy = (cx - hx, cy - hy)
    L_ = math.hypot(sx, sy); sx, sy = sx / L_ * side, sy / L_ * side
    sx, sy = (sx * abs(ny), sy * abs(nx))
    return V((cx + nx * 1.0 + sx, cy + ny * 1.0 + sy, 0)), V((cx - nx * 1.5 + sx, cy - ny * 1.5 + sy, 0))
def go_inside(r_, hn, f0, f_out, f_in, p0=None, run_=True):
    po, pi = door_pts(hn)
    p0 = V(p0) if p0 is not None else where(r_)
    mv = run if run_ else walk
    mv(r_, f0, f_out, p0, po, period=8 if run_ else 14)
    mv(r_, f_out, f_in, po, pi, period=8 if run_ else 14, ramp=False, bob=0.0)
    arms_slim(r_, f_out, f_in + 1)
    hide(r_, f_in + 1, True)
HA_OUT, HA_IN = door_pts("HA")
H6 = V((1.15, 9.0, 0.0))
B0 = V((2.15, 10.1, 0.0))                  # the baby beside the armorer (south-east of him, by the door)
POP_G_S2 = None

# ================================================================== ACT 1 — REJECTION + THREE PLANTS (afternoon)
# ---------------- 1 HOOK
f = S("hook"); tod(f, "afternoon")
walk(hero, f, f + 7, H0 - fwd(YAW_H0) * 0.5, H0, yaw=YAW_H0, period=14, amp=26, ramp=False, arm_hold=(-30, 0, 6))
pose(hero, f + 8, arm_r=(-30, 0, 6), arm_l=(0, 0, 0))
pose(hero, f + 13, arm_r=(-58, 0, 10)); pose(hero, f + 18, arm_r=H_ARM_CHEST); pose(hero, f + 34, arm_r=H_ARM_CHEST); pose(hero, E("hook"), arm_r=H_ARM_SHOW)
look(hero, f, ARM_W + V((0, 0, 1.4)), base_yaw=YAW_H0, frm=H0); look(hero, f + 16, ARM_W + V((0, 0, 1.4)), base_yaw=YAW_H0, frm=H0)
look(hero, f + 22, H0 + fwd(YAW_H0) * 0.6 + V((0, 0, 1.2)), base_yaw=YAW_H0, frm=H0)
look(hero, f + 34, ARM_W + V((0, 0, 1.4)), base_yaw=YAW_H0, frm=H0)
face(f, "soft"); eyes(f, 3.0)
for r_ in (vE, vF):
    rest(r_, f)
pose(arm, f, arms=(-43, 0, 0), head=(18, 0, 0)); pose(arm, f + 20, head=(22, 0, 4)); pose(arm, E("hook"), head=(18, 0, 0))
place(baby, f, B0, 120, arms=(-43, 0, 0)); look(baby, f, ARM_W + V((0, 0, 1.0)), frm=B0)
ev(f + 3, "step", {"rig": "Herobrine"}); ev(f + 16, "ingots_rustle")
HA_, HL_ = fcam(H0 + V((0, 0, 1.34)), YAW_H0 - 90 + 1, 2.45, 24, dz=-0.32)
shot("hook", HA_, HL_, *push(HA_, HL_, 0.12), lens0=24)
shot_lights("hook", key=(H0 + fwd(YAW_H0) * 3.0 + rightv(YAW_H0) * -1.2 + V((0, 0, 3.0)), H0 + V((0, 0, 1.4)), 700, (1.0, 0.88, 0.7)),
            cfill=(HA_ + V((0, 0, 0.5)), 25))

# ---------------- 2 OFFER: past his hand: the armorer turns, eyes drop to the ingots, lifts an emerald; the baby looks UP at Herobrine
f = S("offer")
YAW_AH = near(90, yaw_to(ARM_W, H0))
ING_PT = hand_r(H0, YAW_H0, {"arm_r": H_ARM_SHOW}) + V((0, 0, 0.15))
pose(hero, f, arm_r=H_ARM_SHOW); pose(hero, E("offer"), arm_r=H_ARM_SHOW)
look(hero, f, ARM_W + V((0, 0, 1.45)), base_yaw=YAW_H0, frm=H0); look(hero, E("offer"), ARM_W + V((0, 0, 1.45)), base_yaw=YAW_H0, frm=H0)
root(arm, f, loc=ARM_W, yaw=90); pose(arm, f, head=(20, 0, 0), arms=(-43, 0, 0))
root(arm, f + 4, loc=ARM_W, yaw=90); root(arm, f + 14, loc=ARM_W, yaw=YAW_AH)
look(arm, f + 8, headp(H0, 1.5), base_yaw=YAW_AH)
look(arm, f + 16, ING_PT, base_yaw=YAW_AH)
vface(arm, f, None); vface(arm, f + 18, "happy")
pose(arm, f + 22, arms=(-43, 0, 0)); pose(arm, f + 30, arms=(-78, 0, 0))
item_vis(EM_A, f + 25, True)
look(arm, f + 30, ING_PT + V((0, 0, 0.1)), base_yaw=YAW_AH); look(arm, E("offer"), ING_PT + V((0, 0, 0.1)), base_yaw=YAW_AH)
pose(arm, E("offer"), arms=(-80, 0, 0))
YB0 = yaw_to(B0, H0)
root(baby, f, loc=B0, yaw=120); root(baby, f + 6, loc=B0, yaw=near(120, YB0))
look(baby, f + 8, headp(H0, 1.62), base_yaw=YB0, frm=B0); look(baby, E("offer"), headp(H0, 1.62), base_yaw=YB0, frm=B0, extra=(0, 0, 6))
ev(f + 2, "furnace"); ev(f + 26, "villager_trade")
OFA_, OFL_ = V((0.66, 7.55, 2.01)), V((0.98, 9.45, 1.22))
shot("offer", OFA_, OFL_, lens0=24)
shot_lights("offer", key=(ARM_W + V((-2.2, -2.2, 2.6)), ARM_W + V((0, 0, 1.3)), 500, (1.0, 0.86, 0.66)), cfill=(OFA_ + V((0, 0, 0.4)), 18))

# ---------------- 3 EYES_POV
f = S("eyes_pov")
pose(hero, f, arm_r=H_ARM_SHOW); pose(hero, E("eyes_pov"), arm_r=H_ARM_SHOW)
look(hero, f, headp(ARM_W, 1.5), base_yaw=YAW_H0, frm=H0); look(hero, E("eyes_pov"), headp(ARM_W, 1.5), base_yaw=YAW_H0, frm=H0)
face(f, None); eyes(f, 3.2)
_pc = H0 + fwd(YAW_H0) * 1.75 + rightv(YAW_H0) * 0.15 + V((0, 0, 1.47))
shot("eyes_pov", _pc, ING_PT + V((0, 0, 0.12)), _pc + V((0, 0, 0.02)), H0 + V((0, 0, 1.6)), lens0=40, lens1=42)
ev(f + 2, "villager_no_pre")
shot_lights("eyes_pov", key=(H0 + fwd(YAW_H0) * 2.0 + V((0, 0, 2.4)), H0 + V((0, 0, 1.6)), 260, (1.0, 0.88, 0.72)), cfill=(_pc + V((0, 0, 0.3)), 10))

# ---------------- 4 FEAR
f = S("fear")
root(arm, f, loc=ARM_W, yaw=YAW_AH); pose(arm, f, arms=(-80, 0, 0))
look(arm, f, H0 + V((0, 0, 1.62)), base_yaw=YAW_AH, extra=(-4, 0, 0))
vface(arm, f, "fear")
pose(arm, f + 5, arms=(-80, 0, 0)); pose(arm, f + 11, arms=(-40, 0, 0)); item_vis(EM_A, f + 10, False)
ARM_BACK = ARM_W + V((0.08, 0.42, 0.0))
walk(arm, f + 8, f + 20, ARM_W, ARM_BACK, yaw=YAW_AH, period=12, amp=16, arms=False, lean=-4, ramp=False, sound=False)
pose(arm, f + 20, arms=(-40, 0, 0))
look(arm, f + 12, H0 + V((0, 0, 1.62)), base_yaw=YAW_AH, frm=ARM_BACK, extra=(-6, 0, 0))
look(arm, E("fear"), H0 + V((0, 0, 1.62)), base_yaw=YAW_AH, frm=ARM_BACK, extra=(-6, 0, 0))
pose(hero, f, arm_r=H_ARM_SHOW); pose(hero, E("fear"), arm_r=H_ARM_SHOW)
ev(f + 1, "villager_no")
_fa, _fl = fcam(ARM_W + V((0, 0, 1.42)), YAW_AH - 90 - 35, 1.75, 36, dz=0.1)
shot("fear", _fa, _fl, _fa + (_fl - _fa) * 0.05 + (ARM_BACK - ARM_W) * 0.6, _fl + (ARM_BACK - ARM_W) * 0.95, lens0=40)
shake(f + 2, 3, 0.012)
shot_lights("fear", key=(ARM_W + fwd(YAW_AH) * 2.0 + V((0.4, 0, 2.4)), ARM_W + V((0, 0, 1.5)), 260, (1.0, 0.88, 0.72)), cfill=(_fa + V((0, 0, 0.3)), 10))

# ---------------- 5 FLEE: wide behind him: villagers look AT HIM and run inside; doors slam one-two. The armorer runs in too;
#                  the baby stays by the furnace, looking at Herobrine (curious)
f = S("flee")
YH6 = yaw_to(H6, HA_OUT)
for r_ in (vA, vB, vD, vC):
    look(r_, f + 1, headp(H0, 1.0), base_yaw=yaw_of(r_), frm=where(r_))
    vface(r_, f + 2, "fear")
    look(r_, f + 7, headp(H0, 1.4), base_yaw=yaw_of(r_), frm=where(r_))
ev(f + 6, "villager_no"); ev(f + 10, "villager_no")
go_inside(vA, "W2", f + 9, f + 13, f + 19); door("W2", f + 20, False, dur=4)
go_inside(vB, "E2", f + 8, f + 14, f + 21); go_inside(vD, "E2", f + 11, f + 19, f + 25); door("E2", f + 28, False, dur=4)
go_inside(vC, "W3", f + 9, f + 25, f + 32); door("W3", f + 33, False, dur=4)
root(arm, f, loc=ARM_BACK, yaw=YAW_AH); pose(arm, f, arms=(-40, 0, 0)); vface(arm, f, "fear")
look(arm, f, H0 + V((0, 0, 1.62)), base_yaw=YAW_AH, frm=ARM_BACK); look(arm, E("flee"), H6 + V((0, 0, 1.62)), base_yaw=YAW_AH, frm=ARM_BACK)
walk(hero, f + 12, E("flee") - 2, H0, H6, yaw=near(YAW_H0, YH6), period=16, amp=22, arm_hold=H_ARM_OFFER)
pose(hero, f, arm_r=H_ARM_SHOW); pose(hero, f + 10, arm_r=H_ARM_OFFER)
look(hero, f, headp(V((-2.5, 13.3, 0)), 1.5), base_yaw=YAW_H0, frm=H0)
look(hero, f + 14, headp(B0, 1.0), base_yaw=YH6, frm=H6)
root(baby, f, loc=B0, yaw=YB0); look(baby, f, headp(H0, 1.62), base_yaw=YB0, frm=B0)
look(baby, f + 8, headp(HA_OUT, 1.2), base_yaw=YB0, frm=B0); look(baby, f + 20, headp(H6, 1.62), base_yaw=YB0, frm=B0)
go_inside(vE, "W1", f + 4, f + 12, f + 20); door("W1", f + 21, False, dur=4)
go_inside(vF, "E0", f + 5, f + 12, f + 20); door("E0", f + 21, False, dur=4)
FLA_, FLL_ = V((-0.8, 2.4, 2.25)), V((0.45, 16.0, 0.9))
shot("flee", FLA_, FLL_, lens0=32)
shot_lights("flee", cfill=(FLA_ + V((0, 0, 0.5)), 0))

# ---------------- 6 POPPY_SLAM: the golem offers a poppy to the baby; the armorer rushes to the door and beckons; the baby goes in,
#                  looks back at Herobrine from the doorway; the door SLAMS; the golem is left holding the poppy out to nobody
f = S("poppy_slam")
G6 = V((0.55, 12.25, 0.0))
B6 = V((1.55, 10.75, 0.0))
YG6 = yaw_to(G6, B6)
place(golem, f, G6, YG6)
snap(hero, f, loc=H6, yaw=YH6); pose(hero, f, arm_r=H_ARM_OFFER)
look(hero, f, headp(B0, 1.0), base_yaw=YH6, frm=H6)
_bh = fk("villager", B6, yaw_to(B6, G6), {}, "head", (0, -6, 0), scale=0.5, head_scale=1.5)
_pt6 = _bh + (G6 - _bh).normalized() * 0.55 + V((0, 0, 0.35))
GARM6, _ge6 = solve_golem_arm(G6, YG6, {}, _pt6)
print("GOLEM_POPPY6", GARM6, round(_ge6, 3))
golem.key(f, arm_r=(0, 0, 0)); golem.key(f + 8, arm_r=(GARM6[0] - 16, 0, GARM6[2])); golem.key(f + 14, arm_r=GARM6)
item_vis(POP_G, f + 9, True)
look(golem, f, headp(B6, 0.9), base_yaw=YG6, frm=G6); look(golem, f + 14, headp(B6, 0.9), base_yaw=YG6, frm=G6)
snap(baby, f, loc=B0, yaw=YB0); rest(baby, f, arms=(-43, 0, 0)); look(baby, f, headp(H6, 1.62), base_yaw=YB0, frm=B0)
YBG = yaw_to(B0, G6)
root(baby, f + 6, loc=B0, yaw=YB0); root(baby, f + 11, loc=B0, yaw=near(YB0, YBG)); look(baby, f + 10, _pt6, base_yaw=YBG, frm=B0)
bwalk(f + 12, f + 19, B0, B6, period=10, amp=26, yaw=near(YB0, YBG))
bface(f + 12, "happy"); look(baby, f + 19, _pt6, base_yaw=YBG, frm=B6)
# the armorer bursts out to his doorway, beckons; the baby turns and goes in; he backs in after it
hide(arm, f, True); hide(arm, f + 14, False); snap(arm, f + 14, loc=HA_IN, yaw=270); rest(arm, f + 14, arms=(-43, 0, 0)); vface(arm, f + 14, "fear")
A6 = V((2.45, 10.07, 0))
run(arm, f + 14, f + 20, HA_IN, HA_OUT, period=8, ramp=False, bob=0.0); arms_slim(arm, f + 14, f + 21)
run(arm, f + 20, f + 23, HA_OUT, A6, period=8, ramp=False, bob=0.0)
look(arm, f + 22, headp(B6, 1.0), base_yaw=270, frm=A6)
pose(arm, f + 24, arms=(-43, 0, 0)); pose(arm, f + 27, arms=(-60, 0, 0)); pose(arm, f + 30, arms=(-43, 0, 0))          # beckons
ev(f + 16, "door_open"); ev(f + 22, "villager_no")
YBD = yaw_to(B6, V((1.85, 10.07, 0)))
root(baby, f + 23, loc=B6, yaw=near(YBG, YBG)); root(baby, f + 26, loc=B6, yaw=near(YBG, YBD)); bface(f + 23, None)
B6b = V((1.75, 10.1, 0))
bwalk(f + 26, f + 31, B6, B6b, period=8, yaw=near(YBG, YBD))
root(baby, f + 33, loc=B6b, yaw=near(YBG, 270)); look(baby, f + 33, headp(H6, 1.62), base_yaw=270, frm=B6b, extra=(0, 0, -30))   # looks back at Herobrine
look(arm, f + 31, V((-3.0, 10.07, 1.5)), base_yaw=270, frm=A6)
walk(arm, f + 31, f + 39, A6, HA_IN + V((0.2, 0, 0)), yaw=270, period=12, amp=16, arms=False, ramp=False, sound=False, bob=0.0)
arms_slim(arm, f + 32, f + 40); hide(arm, f + 40, True)
bwalk(f + 35, f + 41, B6b, HA_OUT + V((0, 0.07, 0)), period=8, yaw=near(270, 90 + 180) if False else yaw_to(B6b, HA_OUT))
hide(baby, f + 42, True)
door("HA", f + 42, False, dur=3); shake(f + 45, 3, 0.03)
golem.key(f + 40, arm_r=GARM6); golem.key(E("poppy_slam"), arm_r=GARM6)
look(golem, f + 30, headp(HA_OUT, 1.0), base_yaw=YG6, frm=G6); look(golem, E("poppy_slam"), V((4.0, 10.0, 1.3)), base_yaw=YG6, frm=G6)
look(hero, f + 30, headp(HA_OUT, 1.2), base_yaw=YH6, frm=H6)
face(f + 44, "sad")
PSA_, PSL_ = V((-3.15, 10.75, 1.75)), V((2.3, 10.9, 1.05))
shot("poppy_slam", PSA_, PSL_, lens0=24)
shot_lights("poppy_slam", key=(V((0.0, 8.0, 3.2)), V((2.0, 11.0, 1.2)), 420, (1.0, 0.86, 0.68)), cfill=(PSA_ + V((0, 0, 0.4)), 14))

# ---------------- 7 TWO_ALONE: the only two left: profile two-shot; the golem turns its head to him; arm lowers, poppy gone
f = S("two_alone")
snap(golem, f, loc=G6, yaw=YG6); golem.key(f, arm_r=GARM6)
snap(hero, f, loc=H6, yaw=YH6); pose(hero, f, arm_r=(-78, 0, 2))
look(golem, f, V((4.0, 10.0, 1.3)), base_yaw=YG6, frm=G6); look(golem, f + 10, headp(H6, 1.7), base_yaw=YG6, frm=G6)
look(hero, f + 4, headp(G6, 2.4), base_yaw=YH6, frm=H6)
golem.key(f + 16, arm_r=GARM6); golem.key(f + 28, arm_r=(0, 0, 0)); item_vis(POP_G, f + 24, False)
ev(f + 10, "golem_step_soft")
TAA_, TAL_ = V((-5.2, 9.55, 0.95)), V((1.0, 10.6, 1.75))
shot("two_alone", TAA_, TAL_, lens0=26)
shot_lights("two_alone", key=(V((-1.0, 8.0, 3.4)), V((0.9, 10.6, 1.4)), 500, (1.0, 0.86, 0.68)), cfill=(TAA_ + V((0, 0, 0.4)), 30))

# ---------------- 8 SAD: MCU, closed doors behind: he looks down at the 3 ingots, lowers the hand; brows sad; glow dims
f = S("sad")
YH7 = near(YH6, yaw_to(H6, V((3.5, 10.1, 0))))
snap(hero, f, loc=H6, yaw=YH7); pose(hero, f, arm_r=(-78, 0, 2), body=(0, 0, 0))
look(hero, f, V((3.5, 10.1, 1.5)), base_yaw=YH7, frm=H6)
look(hero, f + 6, hand_r(H6, YH7, {"arm_r": (-62, 0, 4)}), base_yaw=YH7, frm=H6)
pose(hero, f + 8, arm_r=(-62, 0, 4)); pose(hero, f + 22, arm_r=H_ARM_LOW)
look(hero, f + 22, hand_r(H6, YH7, {"arm_r": H_ARM_LOW}), base_yaw=YH7, frm=H6); look(hero, E("sad"), hand_r(H6, YH7, {"arm_r": H_ARM_LOW}), base_yaw=YH7, frm=H6)
face(f, "sad"); eyes(f, 3.0); eyes(f + 10, 3.0); eyes(f + 26, 2.0)
hide(golem, f, True)
_aa, _al = fcam(H6 + V((0, 0, 1.25)), YH7 - 90 - 38, 2.5, 26, dz=0.05)
shot("sad", _aa, _al, *push(_aa, _al, 0.1), lens0=26)
shot_lights("sad", key=(H6 + fwd(YH7) * 2.2 + V((0, 0, 2.2)), H6 + V((0, 0, 1.5)), 300, (1.0, 0.86, 0.7)), cfill=(_aa + V((0, 0, 0.3)), 12))

# ================================================================== ACT 2 — THE BABY OUTSIDE + THE GOLEM'S FIGHT
YAW_HILL = 325.0
SEAT = V((13.15, 24.45, 7.0 + 0.19 - 0.75))
STAND = V((13.15, 24.45, 7.0))
SIT_POSE = dict(leg_r=(-86, 0, 6), leg_l=(-86, 0, -6), arm_r=(-50, 0, 34), arm_l=(-30, 0, -6), body=(6, 0, 0))
def sit_root(th):
    return 7.0 + 0.012 + 0.75 * math.cos(R(th)) + 0.125 * math.sin(R(th)) - 0.75
# fight geography
G_F = V((-0.25, 12.3, 0.0))               # golem fighting stance, faces west (270)
B_F = V((0.98, 13.3, 0.0))                # baby behind the golem's right (north-east)
BABY_C = V((0.15, 13.5, 0.0))             # baby sitting under the collapsed golem
GC = V((0.3, 11.55, 0.0))                 # collapsed golem root (faces north, 180)
HR = V((0.3, 11.3, 0.0))                  # Herobrine's repair spot at the golem's back (faces north)
def hill_z(x, y):
    return float(max(hill_h(int(round(x + dx)), int(round(y + dy))) for dx in (-0.3, 0.3) for dy in (-0.3, 0.3)))

# ---------------- 9 HILL_WALK: sunset, high from behind the village: he climbs the last terrace and sits facing the village
f = S("hill_walk"); tod(f, "sunset")
P9a, P9b = V((11.92, 22.42, 6.0)), V((13.0, 23.5, 7.0))
snap(hero, f, loc=P9a, yaw=45); face(f, "sad"); eyes(f, 2.0); rest(hero, f, arm_r=H_ARM_LOW)
hop(hero, f + 3, P9a, P9b, h=0.95, dur=8)
pose(hero, f + 1, arm_r=H_ARM_LOW, arm_l=(10, 0, -3)); pose(hero, f + 13, arm_r=H_ARM_LOW, arm_l=(10, 0, -3))
root(hero, f + 14, loc=P9b, yaw=45); root(hero, f + 18, loc=V((13.1, 24.2, 7.0)), yaw=YAW_HILL)
pose(hero, f + 18, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
for _k, _th in enumerate((25, 45, 62, 76)):
    _ff = f + 19 + _k * 2
    root(hero, _ff, loc=V((13.1 + 0.05 * (_k + 1) / 5, 24.2 + 0.25 * (_k + 1) / 5, sit_root(_th))), yaw=YAW_HILL)
    pose(hero, _ff, leg_r=(-_th, 0, 6), leg_l=(-_th, 0, -6))
root(hero, f + 27, loc=SEAT, yaw=YAW_HILL); pose(hero, f + 27, **SIT_POSE)
look(hero, f + 18, headp(H0, 1.2), base_yaw=YAW_HILL, frm=SEAT); look(hero, E("hill_walk"), headp(H0, 1.2), base_yaw=YAW_HILL, frm=SEAT)
HWA_ = V((8.9, 19.6, 9.0))
shot("hill_walk", HWA_, P9a + V((0.6, 0.6, 1.2)), HWA_, SEAT + V((-0.2, -0.3, 1.1)), lens0=24)
shot_lights("hill_walk", cfill=(HWA_, 0))

# ---------------- 10 WINDOW: night, INSIDE the armorer's house: the armorer asleep in his bed (big, foreground), the baby on a
#                  barrel at the moonlit window (small, big head); it looks back at the sleeping armorer, then toward the door
f = S("window"); tod(f, "night")
snap(hero, f, loc=SEAT, yaw=YAW_HILL); pose(hero, f, **SIT_POSE)
_M_RW = tex_mat("block/red_wool.png", alpha=False, rough=0.95); _M_WW = tex_mat("block/white_wool.png", alpha=False, rough=0.95)
_M_PL = tex_mat("block/oak_planks.png", alpha=False, rough=0.9)
_mbed = MB("ArmorerBed")
_mbed.add((7, 9, 0), [((0, 3, 0), (16, 9, 16), faces_all(_M_RW))])                                  # foot (east, by the camera)
_mbed.add((6, 9, 0), [((0, 3, 0), (16, 9, 16), {"up": (_M_WW, None), "north": (_M_RW, None), "south": (_M_RW, None),
                                                 "west": (_M_RW, None), "east": (_M_RW, None), "down": (_M_RW, None)})])   # head (west): white pillow
for _cx in (6, 7):
    for _lx in (0, 13):
        _mbed.add((_cx, 9, 0), [((_lx, 0, 0), (_lx + 3, 3, 3), faces_all(_M_PL)), ((_lx, 0, 13), (_lx + 3, 3, 16), faces_all(_M_PL))])
BED = _mbed.build()
_mbar = MB("WindowCrate")
_mbar.add((5, 11, 0), [((2, 0, 2), (14, 16, 14), faces_all(_M_PL))])
CRATE = _mbar.build()
hide(CRATE, 0, True); hide(CRATE, f, False); hide(CRATE, E("window") + 1, True)
WIN_B = V((4.92, 11.0, 1.0))              # the baby stands on the crate, its whole small body in the window opening
YB_OUT = 270.0
place(baby, f, WIN_B, near(0, yaw_to(WIN_B, V((0.0, 11.0, 0)))), arms=(-43, 0, 0))
YB_OUT = yaw_of(baby)
look(baby, f, V((-2.0, 11.6, 1.8)), base_yaw=YB_OUT, frm=WIN_B)
ARM_BED = V((7.36, 9.0, 0.5625 + 0.19))
hide(arm, f, False); snap(arm, f, loc=ARM_BED, yaw=90, pitch=-90); rest(arm, f, arms=(-43, 0, 0), head=(0, 0, 0)); vface(arm, f, "sleep")
_ahead = ARM_BED + V((-1.45, 0, 0.12))
YB_BACK = near(YB_OUT, yaw_to(WIN_B, _ahead))
root(baby, f + 10, loc=WIN_B, yaw=YB_OUT); root(baby, f + 16, loc=WIN_B, yaw=YB_BACK)
look(baby, f + 10, V((-2.0, 11.6, 1.8)), base_yaw=YB_OUT, frm=WIN_B); look(baby, f + 15, _ahead, base_yaw=YB_BACK, frm=WIN_B)
look(baby, f + 30, _ahead, base_yaw=YB_BACK, frm=WIN_B); look(baby, E("window"), HA_IN + V((0, 0, 0.9)), base_yaw=YB_BACK, frm=WIN_B)
bface(f, None)
ev(f + 4, "villager_sleep")
WNA_, WNL_ = V((7.3, 8.7, 2.4)), V((5.0, 10.2, 1.1))
shot("window", WNA_, WNL_, *push(WNA_, WNL_, 0.04), lens0=16)
shot_lights("window", key=(V((2.0, 11.4, 2.6)), V((5.0, 11.0, 1.2)), 320, NIGHT_KEY, None, 35), cfill=(WNA_ + V((-0.3, -0.4, 0.1)), 14, (1.0, 0.8, 0.6)))
lkey(INTERIOR["HA"], f, 12.0); lkey(INTERIOR["HA"], E("window") + 1, 90.0)           # lamp turned low: bedtime; moonlight through the window

# ---------------- 11 DOOR_OUT: the door opens, the baby steps out, the door swings shut, the baby toddles off RIGHT
f = S("door_out")
hide(arm, f, True)
snap(baby, f, loc=HA_IN + V((0, 0.12, 0)), yaw=270); rest(baby, f, arms=(-43, 0, 0))
door("HA", f + 2, True, dur=5)
B11a = HA_OUT + V((0, 0.12, 0)); B11w = V((2.05, 10.3, 0)); B11b = V((1.6, 11.6, 0))
bwalk(f + 5, f + 15, HA_IN + V((0, 0.12, 0)), B11a, period=8, yaw=270)
door("HA", f + 26, False, dur=5)
YB11 = yaw_to(B11a, B11b)
root(baby, f + 16, loc=B11a, yaw=270); root(baby, f + 19, loc=B11a, yaw=near(270, YB11))
bwalk(f + 20, f + 26, B11a, B11w, period=8, yaw=near(270, yaw_to(B11a, B11w)))
bwalk(f + 26, E("door_out"), B11w, B11b, period=8, yaw=near(270, YB11))
look(baby, f + 16, headp(V((-1.0, 17.0, 0)), 2.0), base_yaw=YB11, frm=B11a)
DOA_, DOL_ = V((0.3, 10.9, 0.95)), V((3.2, 10.1, 0.85))
shot("door_out", DOA_, DOL_, lens0=24)
shot_lights("door_out", key=(V((1.4, 9.0, 2.8)), V((3.2, 10.3, 0.8)), 300, (1.0, 0.75, 0.5)), cfill=(DOA_ + V((0, 0, 0.4)), 25, (0.75, 0.82, 1.0)))

# ---------------- 12 NIGHT_WIDE: geography: the baby small in the centre walking right; zombies out of the field on the LEFT;
#                  the golem patrolling far back; on the hill far right two white dots
f = S("night_wide")
snap(hero, f, loc=SEAT, yaw=YAW_HILL); pose(hero, f, **SIT_POSE)
look(hero, f, headp(H0, 1.0), base_yaw=YAW_HILL, frm=SEAT); look(hero, E("night_wide"), headp(H0, 1.0), base_yaw=YAW_HILL, frm=SEAT)
eyes(f, 40.0, light=6.0)
B12a = B11b; B12b = V((1.05, 12.9, 0))
bwalk(f, E("night_wide") - 6, B12a, B12b, period=8, yaw=yaw_to(B12a, B12b))
hide(golem, f, False)
G12a, G12b = V((0.6, 3.6, 0.0)), V((0.6, 5.4, 0.0))
snap(golem, f, loc=G12a, yaw=180); walk(golem, f, E("night_wide"), G12a, G12b, yaw=180, period=30, amp=16, arms=True, arm_amp=0.4, bob=0.02)
Z12 = {Z1: (V((-6.4, 8.6, 0)), V((-2.5, 8.9, 0))), Z2: (V((-7.6, 7.2, 0)), V((-3.3, 8.0, 0))), Z3: (V((-6.0, 6.2, 0)), V((-2.5, 6.25, 0))),
       bz: (V((-5.4, 9.6, 0)), V((-1.9, 9.8, 0)))}
for k_, (z_, (p0_, p1_)) in enumerate(Z12.items()):
    zplace(z_, f, p0_, yaw_to(p0_, p1_)); zwalk(z_, f + k_ * 3, E("night_wide"), p0_, p1_)
    look(z_, E("night_wide") - 8, headp(B12b, 1.0), base_yaw=yaw_to(p0_, p1_), frm=p1_)
NWA_, NWL_ = V((2.2, 0.5, 6.0)), V((-2.0, 12.5, 0.8))                 # down the street, over the golem: every zombie reads in the gap (left)
shot("night_wide", NWA_, NWL_, lens0=16)
shot_lights("night_wide", key=(V((1.5, 4.5, 6.5)), V((-3.0, 8.0, 0.8)), 700, NIGHT_KEY, None, 55), cfill=(V((-0.5, 6.0, 4.5)), 140, (0.7, 0.78, 1.0)))

# ---------------- 13 BABY_CU: the baby turns: fear. A BABY ZOMBIE sprints in ahead of three adults
f = S("baby_cu")
eyes(f, 2.0)
hide(golem, f, True)
YB13 = yaw_to(B12a, B12b)
snap(baby, f, loc=B12b, yaw=YB13); rest(baby, f, arms=(-43, 0, 0))
ZSRC = V((-4.0, 9.3, 0))
look(baby, f + 2, headp(ZSRC, 1.0), base_yaw=YB13, frm=B12b)
YB13b = yaw_to(B12b, ZSRC)
look(baby, f + 8, headp(ZSRC, 1.0), base_yaw=YB13, frm=B12b); look(baby, f + 18, headp(B12b + fwd(YB13) * 3, 1.0), base_yaw=YB13, frm=B12b)
bface(f + 6, "fear"); ev(f + 6, "baby_no")
for k_, (z_, p0_, p1_) in enumerate(((bz, V((-1.9, 9.8, 0)), V((0.0, 11.3, 0))), (Z1, V((-2.5, 8.9, 0)), V((-1.4, 10.0, 0))),
                                      (Z2, V((-3.1, 7.6, 0)), V((-2.0, 8.7, 0))), (Z3, V((-2.6, 6.6, 0)), V((-1.6, 7.7, 0))))):
    zplace(z_, f, p0_, yaw_to(p0_, p1_))
    if z_ is bz:
        run(bz, f, E("baby_cu"), p0_, p1_, period=6, amp=40, arms=False); bz.key(f, arm_r=ZARMS, arm_l=ZARMS)
        for ff in range(f, E("baby_cu") + 1, 3):
            bz.key(ff, arm_r=ZARMS, arm_l=ZARMS)
        ev(f + 2, "baby_zombie")
    else:
        zwalk(z_, f, E("baby_cu"), p0_, p1_)
BCA_, BCL_ = fcam(B12b + V((0, 0, 0.92)), YB13 - 90 - 20, 2.1, 30, dz=0.12)
shot("baby_cu", BCA_, BCL_, *push(BCA_, BCL_, 0.06), lens0=30)
shot_lights("baby_cu", key=(B12b + V((1.6, 1.2, 2.2)), B12b + V((0, 0, 0.9)), 160, NIGHT_KEY), cfill=(BCA_ + V((0, 0, 0.3)), 14, (0.75, 0.82, 1.0)))

# ---------------- 14 HILL_SNAP: low MCU on the hill, moon rim: his eyes snap to the baby; he stands, eyes flare, he sprints
f = S("hill_snap")
snap(hero, f, loc=SEAT, yaw=YAW_HILL); pose(hero, f, **SIT_POSE)
face(f, "sad"); eyes(f, 2.0)
look(hero, f, headp(H0, 1.0), base_yaw=YAW_HILL, frm=SEAT)
look(hero, f + 3, headp(B12b, 0.8), base_yaw=YAW_HILL, frm=SEAT)
face(f + 4, "set"); eyes(f + 4, 2.2); eyes(f + 8, 4.0, light=2.4)
for _k, _th in enumerate((76, 62, 45, 25, 8)):
    _ff = f + 7 + _k
    root(hero, _ff, loc=V((SEAT.x, SEAT.y, max(sit_root(_th), 7.012 if _th < 10 else 0))), yaw=YAW_HILL)
    pose(hero, _ff, leg_r=(-_th, 0, 4), leg_l=(-_th, 0, -4), body=(6 + (86 - _th) * 0.1, 0, 0))
root(hero, f + 6, loc=SEAT, yaw=YAW_HILL); pose(hero, f + 6, **SIT_POSE)
root(hero, f + 12, loc=STAND, yaw=YAW_HILL); pose(hero, f + 12, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(4, 0, 0), arm_r=(-40, 0, 6), arm_l=(0, 0, 0))
YRUN = yaw_to(STAND, V((8.0, 19.0, 0)))
H14b = STAND + fwd(YRUN) * 1.6
run(hero, f + 16, E("hill_snap"), STAND, H14b, yaw=near(YAW_HILL, YRUN), period=8, amp=50, lean=12, arm_hold=(-20, 0, 8))
look(hero, f + 12, headp(B12b, 0.8), base_yaw=YAW_HILL, frm=STAND)
ev(f + 4, "eye_snap"); ev(f + 9, "eye_flare")
_hc = SEAT + V((0, 0, 1.55))
HSA_, HSL_ = fcam(_hc, YAW_HILL - 90 + 55, 2.6, 24, dz=-0.55)
shot("hill_snap", HSA_, HSL_, HSA_ + V((0, 0, 0.3)), HSL_ + V((0, 0, 0.6)), lens0=24)
shot_lights("hill_snap", key=(SEAT + V((-2.5, 1.5, 3.0)), SEAT + V((0, 0, 1.6)), 160, NIGHT_KEY), cfill=(HSA_ + V((0, 0, 0.3)), 20, (0.75, 0.82, 1.0)))

# ---------------- 15 GOLEM_IN: low, from behind the zombies' line: the golem CHARGES in and plants itself between the zombies
#                  and the baby (foot slam, shake); the baby hides behind its leg
f = S("golem_in")
eyes(f, 2.6)
hide(hero, f, True)
G15a = V((1.4, 7.2, 0))
place(golem, f, G15a, yaw_to(G15a, G_F))
run(golem, f, f + 16, G15a, G_F + V((0.2, -0.2, 0)), period=12, amp=30, lean=8, bob=0.03)
root(golem, f + 20, loc=G_F, yaw=270); golem.key(f + 20, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(4, 0, 0), arm_r=(0, 0, 6), arm_l=(0, 0, -6))
golem.key(f + 24, body=(0, 0, 0)); ev(f + 20, "golem_slam"); shake(f + 20, 3, 0.04)
for k_ in range(6):
    smoke(f + 20, G_F + V((math.cos(k_) * 0.6, math.sin(k_) * 0.6, 0.1)), n=1, size=0.3)
look(golem, f + 20, V((-3.0, 11.0, 1.4)), base_yaw=270, frm=G_F)
snap(baby, f, loc=B12b, yaw=YB13b); rest(baby, f, arms=(-43, 0, 0)); bface(f, "fear")
bwalk(f + 14, f + 22, B12b, B_F, period=8, yaw=near(YB13b, yaw_to(B12b, B_F)))
root(baby, f + 25, loc=B_F, yaw=270); look(baby, f + 26, headp(G_F, 2.2), base_yaw=270, frm=B_F)
Z15 = {bz: V((-2.0, 11.6, 0)), Z1: V((-2.35, 12.9, 0))}
hide(Z2, f, True)
for z_, p_ in Z15.items():
    p0_ = p_ + V((-1.6, -0.6, 0))
    zplace(z_, f, p0_, yaw_to(p0_, G_F)); zwalk(z_, f, f + 26, p0_, p_)
    z_.key(f + 26, arm_r=ZARMS, arm_l=ZARMS)
GIA_, GIL_ = V((-3.3, 9.85, 0.75)), V((0.0, 12.3, 1.35))
shot("golem_in", GIA_, GIL_, lens0=22)
shot_lights("golem_in", key=(V((1.6, 8.6, 3.4)), V((-0.1, 12.2, 1.4)), 700, NIGHT_KEY), cfill=(GIA_ + V((0, 0, 0.6)), 40, (0.75, 0.82, 1.0)))

# ---------------- 16 G_ATTACK: medium PROFILE ~4 m: THE REAL GOLEM ATTACK: arms dip, swing UP, a zombie launches high
f = S("g_attack")
snap(golem, f, loc=G_F, yaw=270); rest(golem, f)
look(golem, f, V((-2.0, 12.3, 1.6)), base_yaw=270, frm=G_F)
snap(baby, f, loc=B_F, yaw=270); rest(baby, f, arms=(-43, 0, 0)); bface(f, "fear")
Z16 = G_F + V((-1.62, 0.0, 0))
zplace(Z1, f, Z16 + V((-0.5, 0.1, 0)), 90); zwalk(Z1, f, f + 6, Z16 + V((-0.5, 0.1, 0)), Z16, yaw=90)
zlunge(Z1, f + 9, d=0.12)
F16 = f + 14
gfling(F16, Z1, Z16 + V((-2.4, -4.5, 0)), h=2.6, dur=16, spin=40)
for z_, p_ in ((bz, V((-2.4, 11.1, 0))), (Z2, V((-2.8, 10.4, 0)))):
    zplace(z_, f, p_, yaw_to(p_, G_F))
hide(hero, f, True)
GAA_, GAL_ = V((-0.95, 8.05, 1.05)), V((-0.95, 12.3, 1.75))
shot("g_attack", GAA_, GAL_, lens0=22)
shot_lights("g_attack", key=(V((1.4, 9.0, 3.6)), V((-0.6, 12.3, 1.5)), 700, NIGHT_KEY), cfill=(GAA_ + V((0, 0, 0.6)), 40, (0.75, 0.82, 1.0)))

# ---------------- 17 SLOPE_RUN: side tracking down the moonlit slope; the fight tiny in the background
f = S("slope_run")
hide(hero, f, False)
P17a, P17b = V((11.6, 22.6, 0)), V((8.3, 19.3, 0))
P17a.z = hill_z(P17a.x, P17a.y); P17b.z = hill_z(P17b.x, P17b.y)
YR17 = yaw_to(P17a, P17b)
snap(hero, f, loc=P17a, yaw=YR17)
_d17 = (P17b - P17a); _d17.z = 0; _d17.normalize()
def _zf17(x_, y_):                         # the trailing foot keeps him up until it clears each terrace edge (no foot in the grass)
    return max(hill_z(x_, y_), hill_z(x_ - _d17.x * 0.5, y_ - _d17.y * 0.5)) + 0.2
run(hero, f, E("slope_run"), P17a, P17b, yaw=YR17, period=8, amp=38, lean=12, zf=_zf17, arm_hold=(-20, 0, 8), ramp=False)
face(f, "set"); eyes(f, 3.6, light=2.0)
for k_ in range(0, 24, 4):
    t_ = k_ / 23; p_ = P17a.lerp(P17b, t_); p_.z = hill_z(p_.x, p_.y)
    smoke(f + k_, p_ + V((0, 0, 0.1)), n=1, size=0.22)
_m0 = P17a.lerp(P17b, 0.15) + V((0, 0, 1.2)); _m1 = P17a.lerp(P17b, 0.85) + V((0, 0, 1.0))
_side = V((math.cos(R(YR17)), math.sin(R(YR17)), 0)) * 3.6                    # to his right side (south-east)
shot("slope_run", _m0 + _side + V((0, 0, -0.3)), _m0 + V((0, 0, -0.1)), _m1 + _side + V((0, 0, -0.3)), _m1 + V((0, 0, -0.1)), lens0=24)
shot_lights("slope_run", key=(P17a.lerp(P17b, 0.5) + V((2.5, -2.5, 4.0)), P17a.lerp(P17b, 0.5) + V((0, 0, 1.0)), 900, NIGHT_KEY, None, 70))

# ---------------- 18 MORE_Z: high wide from the field side: more zombies keep coming; the golem turns to keep the baby behind it
f = S("more_z")
hide(hero, f, True)
snap(golem, f, loc=G_F, yaw=270); rest(golem, f)
root(golem, f + 8, loc=G_F, yaw=270); root(golem, f + 16, loc=G_F, yaw=250); root(golem, f + 26, loc=G_F, yaw=280)
snap(baby, f, loc=B_F, yaw=270); rest(baby, f, arms=(-43, 0, 0))
Z18 = [(Z2, V((-5.5, 8.6, 0)), V((-2.4, 10.6, 0))), (Z3, V((-7.0, 8.8, 0)), V((-3.4, 9.4, 0))), (Z4, V((-8.4, 7.2, 0)), V((-4.8, 8.0, 0))),
       (Z5, V((-9.6, 9.4, 0)), V((-6.0, 9.6, 0))), (Z6, V((-6.6, 6.4, 0)), V((-3.6, 7.4, 0))), (Z7, V((-10.8, 8.2, 0)), V((-7.4, 8.4, 0))),
       (bz, V((-3.0, 12.4, 0)), V((-2.0, 12.0, 0)))]
for k_, (z_, p0_, p1_) in enumerate(Z18):
    zplace(z_, f, p0_, yaw_to(p0_, p1_)); zwalk(z_, f + (k_ % 3), E("more_z"), p0_, p1_)
hide(Z1, f, True)
MZA_, MZL_ = V((2.6, 13.8, 5.4)), V((-4.5, 9.0, -1.0))                 # high, behind the golem's shoulder: golem + baby near, the waves pouring through the gap
shot("more_z", MZA_, MZL_, *push(MZA_, MZL_, 0.04), lens0=18)
shot_lights("more_z", key=(V((1.0, 10.0, 6.0)), V((-3.5, 9.0, 0.8)), 800, NIGHT_KEY, None, 60), cfill=(V((-1.0, 11.0, 4.0)), 200, (0.7, 0.78, 1.0)))

# ---------------- 19 CRACK1: low OTS behind the BABY: a zombie hits the golem from the side -> crack 1; it swings round and flings it
f = S("crack1")
snap(golem, f, loc=G_F, yaw=270); rest(golem, f)
snap(baby, f, loc=B_F, yaw=270); rest(baby, f, arms=(-43, 0, 0)); bface(f, "fear")
look(baby, f, headp(G_F, 2.0), base_yaw=270, frm=B_F)
Z19 = G_F + V((-0.6, -1.62, 0))           # from the golem's left side (south-west)
zplace(Z2, f, Z19 + V((-0.8, -0.6, 0)), yaw_to(Z19, G_F)); zwalk(Z2, f, f + 8, Z19 + V((-0.8, -0.6, 0)), Z19, yaw=yaw_to(Z19, G_F))
F_C1 = f + 12
zhit(Z2, F_C1)
GOL.crack(1, F_C1); flash(GOL.hurt, F_C1, hold=2, amt=0.3); shake(F_C1, 4, 0.03); ev(F_C1, "golem_hurt")
golem.key(F_C1, body=(0, 0, 0)); golem.key(F_C1 + 2, body=(0, -6, 0))
YG19 = near(270, yaw_to(G_F, Z19))
root(golem, F_C1 + 2, loc=G_F, yaw=270); root(golem, F_C1 + 8, loc=G_F, yaw=YG19)
look(golem, F_C1 + 4, headp(Z19, 1.6), base_yaw=YG19, frm=G_F)
gfling(F_C1 + 16, Z2, Z19 + (Z19 - G_F).normalized() * 3.4, h=3.0, dur=12, spin=-30)
for z_, p_ in ((Z3, V((-2.9, 10.6, 0))), (bz, V((-2.2, 12.6, 0))), (Z4, V((-4.4, 9.2, 0)))):
    zplace(z_, f, p_, yaw_to(p_, G_F))
for z_ in (Z5, Z6, Z7):
    hide(z_, f, True)
C1A_, C1L_ = V((2.45, 14.45, 0.85)), V((-0.6, 12.05, 1.65))
shot("crack1", C1A_, C1L_, lens0=20)
shot_lights("crack1", key=(V((-1.4, 9.0, 3.6)), V((-0.3, 12.2, 1.6)), 800, NIGHT_KEY), cfill=(C1A_ + V((0, 0, 0.6)), 30, (0.75, 0.82, 1.0)))

# ---------------- 20 CRACK2: front 3/4 low from the golem's right front: two zombies hit at once -> crack 2; it hunches, holds
f = S("crack2")
snap(golem, f, loc=G_F, yaw=270); rest(golem, f)
look(golem, f, V((-2.0, 12.0, 1.5)), base_yaw=270, frm=G_F)
snap(baby, f, loc=B_F, yaw=270); rest(baby, f, arms=(-43, 0, 0)); bface(f, "fear")
hide(Z2, f, True)
ZA20, ZB20 = G_F + V((-1.1, -0.62, 0)), G_F + V((-1.1, 0.62, 0))
for z_, p_ in ((Z3, ZA20), (Z4, ZB20)):
    zplace(z_, f, p_ + V((-0.7, 0, 0)), 90); zwalk(z_, f, f + 8, p_ + V((-0.7, 0, 0)), p_, yaw=90)
F_C2 = f + 13
zhit(Z3, F_C2); zhit(Z4, F_C2)
GOL.crack(2, F_C2); flash(GOL.hurt, F_C2, hold=2, amt=0.3); shake(F_C2, 5, 0.035); ev(F_C2, "golem_hurt"); ev(F_C2 + 1, "golem_hurt")
golem.key(F_C2, body=(0, 0, 0), head=(0, 0, 0), arm_r=(0, 0, 4), arm_l=(0, 0, -4))
golem.key(F_C2 + 3, body=(10, 0, 0), head=(14, 0, 0), arm_r=(-8, 0, 10), arm_l=(-8, 0, -10), leg_r=(-6, 0, 3), leg_l=(6, 0, -3))
golem.key(E("crack2"), body=(8, 0, 0), head=(4, 0, 0), arm_r=(-14, 0, 8), arm_l=(-14, 0, -8), leg_r=(-6, 0, 3), leg_l=(6, 0, -3))
root(baby, F_C2 + 2, loc=B_F); root(baby, F_C2 + 6, loc=B_F + V((-0.12, -0.08, 0))); look(baby, F_C2 + 3, headp(G_F, 2.4), base_yaw=270, frm=B_F)
for z_, p_ in ((bz, V((-2.6, 13.8, 0))), (Z5, V((-3.6, 10.4, 0))), (Z6, V((-3.0, 14.6, 0)))):
    zplace(z_, f, p_, yaw_to(p_, G_F))
C2A_, C2L_ = fcam(G_F + V((-0.4, 0.1, 1.2)), 165, 4.6, 22, dz=1.5)
shot("crack2", C2A_, C2L_, lens0=22)
shot_lights("crack2", key=(V((-2.0, 15.0, 3.6)), V((-0.4, 12.2, 1.5)), 700, NIGHT_KEY), cfill=(C2A_ + V((0, 0, 0.6)), 30, (0.75, 0.82, 1.0)))

# ---------------- 21 FENCE: low frontal: he leaps the last terrace of the hill toward the lens, closing in
f = S("fence")
hide(hero, f, False)
P21a, P21b, P21c = V((8.2, 20.8, 2.0)), V((7.0, 20.5, 1.0)), V((5.5, 20.0, 0.0))
YR21 = yaw_to(P21a, P21c)
snap(hero, f, loc=P21a, yaw=YR21)
run(hero, f, f + 6, P21a, P21b + V((0, 0, 0)), yaw=YR21, period=8, amp=50, lean=12, zf=lambda x_, y_: hill_z(x_, y_) + 0.2, ramp=False, arm_hold=(-20, 0, 8))
hop(hero, f + 8, P21b, P21c, h=0.9, dur=10)
pose(hero, f + 9, arm_r=(-120, 0, 12), arm_l=(-110, 0, -12), body=(10, 0, 0)); pose(hero, f + 18, arm_r=(-30, 0, 8), arm_l=(-20, 0, -8), body=(14, 0, 0))
run(hero, f + 19, E("fence"), P21c, P21c + fwd(YR21) * 1.0, yaw=YR21, period=8, amp=50, lean=12, ramp=False, arm_hold=(-20, 0, 8))
ev(f + 18, "land_thud")
FNA_, FNL_ = V((3.9, 19.45, 0.55)), V((6.9, 20.4, 1.85))
shot("fence", FNA_, FNL_, lens0=22)
shot_lights("fence", key=(V((3.0, 18.0, 4.0)), V((6.6, 17.6, 1.4)), 600, NIGHT_KEY), cfill=(FNA_ + V((0, 0, 0.5)), 40, (0.75, 0.82, 1.0)))

# ---------------- 22 COLLAPSE: wide-medium 3/4: arms up flinging one zombie, three zombies AND the baby zombie hit at once ->
#                  crack 3; the golem turns over the baby and COLLAPSES onto its hands, a roof over the child
f = S("collapse")
hide(hero, f, True)
snap(golem, f, loc=G_F, yaw=270); rest(golem, f, body=(6, 0, 0))
look(golem, f, V((-2.0, 12.3, 1.5)), base_yaw=270, frm=G_F)
snap(baby, f, loc=B_F, yaw=270); rest(baby, f, arms=(-43, 0, 0)); bface(f, "fear")
Z22 = G_F + V((-1.6, 0.05, 0))
zplace(Z5, f, Z22, 90)
gfling(f + 8, Z5, Z22 + V((-0.7, -3.8, 0)), h=1.7, dur=14, spin=35)
F_C3 = f + 14
ATT = [(Z7, G_F + V((-1.95, 0.0, 0))), (Z4, G_F + V((0.1, -1.5, 0))), (Z6, G_F + V((-0.2, 1.5, 0))), (bz, G_F + V((-1.3, 0.85, 0)))]
hide(Z3, f, True)
for z_, p_ in ATT:
    y_ = yaw_to(p_, G_F); p0_ = p_ - fwd(y_) * 1.2; pw_ = p_ - fwd(y_) * 0.45
    if z_ is Z7:
        p0_ = p_ + V((-0.9, -1.0, 0)); hide(z_, f, True); hide(z_, f + 9, False); zstand(z_, f + 9, p0_, y_); zwalk(z_, f + 9, F_C3 - 4, p0_, pw_, yaw=y_)
    else:
        zplace(z_, f, p0_, y_); zwalk(z_, f, F_C3 - 6, p0_, pw_, yaw=y_)
    root(z_, F_C3 - 3, loc=pw_); root(z_, F_C3, loc=p_)
    zhit(z_, F_C3)
    p2_ = p_ - fwd(y_) * 0.85
    root(z_, F_C3 + 1, loc=p_); root(z_, F_C3 + 5, loc=p2_)
GOL.crack(3, F_C3); flash(GOL.hurt, F_C3, hold=2, amt=0.35); shake(F_C3, 4, 0.04); ev(F_C3, "golem_hurt")
golem.key(F_C3, arm_r=(-100, 0, 8), arm_l=(-100, 0, -8), body=(-6, 0, 0))
golem.key(F_C3 + 4, arm_r=(-40, 0, 8), arm_l=(-40, 0, -8), body=(10, 0, 0), head=(16, 0, 0))     # the stagger
# anticipation (sags), then the heavy fall onto its hands over the baby (turning to face it, north)
root(golem, F_C3 + 4, loc=G_F, yaw=270, pitch=0)
root(golem, F_C3 + 10, loc=G_F.lerp(GC, 0.3) + V((0, 0, 0.03)), yaw=215, pitch=6)
golem.key(F_C3 + 10, arm_r=(-20, 0, 6), arm_l=(-20, 0, -6), body=(4, 0, 0), leg_r=(-4, 0, 0), leg_l=(-4, 0, 0))
_fall = [(0.0, 6), (0.25, 14), (0.55, 28), (0.85, 40), (1.0, 45)]
for k_, (t_, pt_) in enumerate(_fall):
    ff = F_C3 + 14 + k_ * 2
    p_ = G_F.lerp(GC, 0.3 + 0.7 * t_); p_.z = max(GCOL_DZ * t_, 0.17 * math.sin(R(pt_)) + 0.09)
    root(golem, ff, loc=p_, yaw=215 + (180 - 215) * min(1.0, t_ * 3.0), pitch=pt_)
    golem.key(ff, arm_r=(-20 - 58 * t_, 0, 4), arm_l=(-20 - 58 * t_, 0, -4), leg_r=(-14 * t_, 0, 0), leg_l=(-14 * t_, 0, 0),
              body=(0, 0, 0), head=(-28 * t_, 0, 0))
F_LAND = F_C3 + 22
gcollapsed(F_LAND + 1, GC, 180)
root(golem, F_LAND + 1); 
shake(F_LAND, 6, 0.06); ev(F_LAND, "golem_land")
# the baby ducks under its chest and sits
YBC = 180
root(baby, F_C3 + 2, loc=B_F, yaw=270)
bwalk(F_C3 + 3, F_C3 + 9, B_F, BABY_C, period=6, yaw=near(270, yaw_to(B_F, BABY_C)))
root(baby, F_C3 + 11, loc=BABY_C, yaw=YBC); rest(baby, F_C3 + 11, arms=(-43, 0, 0))
root(baby, F_C3 + 12, loc=V((BABY_C.x, BABY_C.y, BABY_SIT_Z)), yaw=YBC); baby.key(F_C3 + 12, **BABY_SIT)
iron_flakes = None
burst(F_LAND, GC + V((0, 2.2, 0.1)), 14, flat_mat("Dirt", (0.45, 0.32, 0.2)), spread=1.4, up=1.6, size=0.08, life=16, gravity=8.0, floor=0.0, seed=22)
burst(F_LAND, GC + V((0, 1.0, 1.4)), 10, M_IRON, spread=1.0, up=1.4, size=0.06, life=14, gravity=8.0, floor=0.0, seed=23)
for k_ in range(5):
    smoke(F_LAND + k_, GC + V((-0.8 + 0.4 * k_, 2.3, 0.15)), n=2, size=0.4)
COA_, COL_ = V((3.1, 8.3, 1.75)), V((-0.5, 12.5, 1.05))
shot("collapse", COA_, COL_, lens0=22)
shot_lights("collapse", key=(V((2.4, 10.4, 3.6)), V((-0.2, 12.2, 1.2)), 700, NIGHT_KEY), cfill=(COA_ + V((0, 0, 0.6)), 50, (0.75, 0.82, 1.0)))

# ---------------- 23 IMPACT: ground-level close beside the planted hand: shake, dirt + iron flakes, then a held pause;
#                  under its chest the baby's eyes look out
f = S("impact")
gcollapsed(f, GC, 180)
golem.key(f + 2, head=(-24, 0, 0)); golem.key(f + 30, head=(-24, 0, 0))
bsit(f, BABY_C, YBC); bface(f, "fear")
look(baby, f, V((3.0, 15.0, 0.6)), base_yaw=YBC, frm=BABY_C); look(baby, f + 20, V((2.4, 15.2, 0.4)), base_yaw=YBC, frm=BABY_C)
for z_, p_ in ATT:
    zstand(z_, f, p_ - fwd(yaw_to(p_, G_F)) * 0.85, yaw_to(p_, GC))
hide(Z5, f, True)
shake(f, 6, 0.05); ev(f, "anvil_thud")
burst(f, GC + V((0.7, 2.45, 0.05)), 12, flat_mat("Dirt2", (0.45, 0.32, 0.2)), spread=1.2, up=1.5, size=0.07, life=18, gravity=8.0, floor=0.0, seed=31)
burst(f + 1, GC + V((0.3, 1.3, 1.3)), 8, M_IRON, spread=0.8, up=0.8, size=0.05, life=24, gravity=4.0, floor=0.0, seed=32)
for k_ in range(4):
    smoke(f + 1 + k_ * 2, GC + V((0.9 - 0.5 * k_, 2.5, 0.1)), n=2, size=0.35)
ev(f + 24, "golem_groan")
IMA_, IML_ = V((2.05, 14.55, 0.32)), V((0.3, 13.25, 0.78))
shot("impact", IMA_, IML_, lens0=20)
shot_lights("impact", key=(V((2.2, 16.0, 2.4)), V((0.3, 13.4, 0.8)), 260, NIGHT_KEY), cfill=(IMA_ + V((0, 0, 0.4)), 20, (0.75, 0.82, 1.0)))

# ================================================================== ACT 3 — THE IRON HEART
HHURT = add_hurt(hero["head"].data.materials[0])
GCR = GC + V((0, 0, GCOL_DZ))
def gback(px=(0, 6.2, -11.0), extra=None):
    rr = dict(GCOL); rr.update(extra or {})
    return fk("golem", GCR, 180, rr, "body", px, pitch=GCOL_PITCH)
def hflinch(f, amt=0.3):
    flash(HHURT, f, hold=2, amt=amt)
    hero.key(f, body=(SNEAK + 10, 0, 0), head=(-10, 0, 0)); hero.key(f + 4, body=(SNEAK, 0, 0), head=(0, 0, 0))
    ev(f, "player_hurt")
ZBACK = {Z3: HR + V((math.cos(R(225)) * 1.45, math.sin(R(225)) * 1.45, 0)), Z4: HR + V((math.cos(R(300)) * 1.45, math.sin(R(300)) * 1.45, 0)),
         Z6: HR + V((math.cos(R(160)) * 1.45, math.sin(R(160)) * 1.45, 0)), bz: HR + V((-1.3, 0.1, 0))}
def zring_back(f, n=4):
    for z_, p_ in list(ZBACK.items())[:n]:
        zplace(z_, f, p_, yaw_to(p_, HR))

# ---------------- 24 SKID: high angle over the golem's back: a zombie's arms rise for the final blow — Herobrine skids in and
#                  shoves it away with an open palm; he lands between the zombies and the golem
f = S("skid")
hide(Z7, f, True)
gcollapsed(f, GC, 180)
bsit(f, BABY_C, YBC); bface(f, "fear")
Z24 = V((0.3, 10.45, 0))
zplace(Z3, f, Z24 + V((-0.3, -0.4, 0)), 0); zwalk(Z3, f, f + 6, Z24 + V((-0.3, -0.4, 0)), Z24, yaw=0)
Z3.key(f + 7, arm_r=(-92, 0, 0), arm_l=(-92, 0, 0)); Z3.key(f + 13, arm_r=(-150, 0, 0), arm_l=(-146, 0, 0), body=(-6, 0, 0))
ev(f + 8, "zombie_windup")
H24a = V((3.0, 8.4, 0)); H24b = V((1.5, 10.75, 0))
place(hero, f, H24a, yaw_to(H24a, H24b))
run(hero, f, f + 11, H24a, H24b, period=8, amp=50, lean=12, arm_hold=(-20, 0, 8), ramp=False)
root(hero, f + 13, loc=V((1.3, 10.85, 0)), yaw=yaw_to(H24b, Z24) + 20)
pose(hero, f + 11, body=(-10, 0, 0), leg_r=(-30, 0, 0), leg_l=(10, 0, 0))                 # skid: leaning back, front leg out
F_PUSH = f + 15
YPH = yaw_to(V((1.3, 10.85, 0)), Z24)
root(hero, F_PUSH - 2, loc=V((1.3, 10.85, 0)), yaw=YPH)
pose(hero, F_PUSH - 4, arm_r=(-40, 0, 10), body=(-4, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0)); pose(hero, F_PUSH, arm_r=(-92, 0, 8), body=(8, 0, 0))
pose(hero, F_PUSH + 6, arm_r=(-60, 0, 6), body=(0, 0, 0))
root(Z3, F_PUSH - 2); fling(Z3, F_PUSH - 1, Z24, Z24 + (Z24 - HR).normalized() * 0 + V((-0.8, -2.2, 0)), h=0.6, dur=9, end_pitch=0, land_z=0.0)
flash(ZHURT[Z3.name], F_PUSH); ev(F_PUSH, "knockback"); shake(F_PUSH, 3, 0.03)
face(f, "set"); eyes(f, 3.0)
for z_, p_ in ((Z4, V((-1.6, 9.6, 0))), (Z6, V((-2.0, 11.4, 0)))):
    zplace(z_, f, p_, yaw_to(p_, GC))
hide(bz, f, True)
SKA_, SKL_ = V((-1.9, 13.6, 4.6)), V((0.5, 10.6, 0.6))
shot("skid", SKA_, SKL_, lens0=22)
shot_lights("skid", key=(V((-2.0, 9.0, 4.0)), V((0.4, 11.0, 1.0)), 700, NIGHT_KEY), cfill=(SKA_, 120, (0.7, 0.78, 1.0)))

# ---------------- 25 BUILD: low MCU from his front-left: his eyes flare; the white blast builds: a ring ripples at his feet
f = S("build")
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
YHS = 0.0                                        # faces south, toward the zombies
H25 = HR + V((0.0, -0.1, 0))
place(hero, f, H25, YHS)
pose(hero, f + 6, arm_r=(-14, 0, 22), arm_l=(-14, 0, -22), body=(-3, 0, 0), head=(-4, 0, 0))
look(hero, f + 2, V((0.0, 7.0, 1.4)), base_yaw=YHS, frm=H25)
face(f, "set"); eyes(f, 3.0); eyes(f + 14, 6.0, light=3.0); eyes(E("build"), 9.0, light=4.5)
BLD_L = mc.point_light(H25 + V((0, 0, 0.5)), energy=0, color=mc.srgb((0.8, 0.92, 1.0)), name="BuildL", size=0.6)
for ff, e in [(f - 1, 0), (f + 6, 0), (E("build"), 900), (S("g_flinch") + 4, 900), (S("cutoff") + 3, 0), (S("cutoff") + 4, 0)]:
    lkey(BLD_L, ff, e)
for k_ in range(3):
    o = ring_mesh("BuildRing", RING_M, 0.9, 1.0); o.location = H25 + V((0, 0, 0.04))
    hide(o, 0, True); hide(o, f + 6 + k_ * 7, False); hide(o, S("cutoff") + 3, True)
    for kk in range(0, 30, 3):
        ff = f + 6 + k_ * 7 + kk
        if ff > S("cutoff") + 3:
            break
        s_ = 0.3 + 1.4 * (kk % 21) / 21
        o.scale = (s_, s_, 1); o.keyframe_insert("scale", frame=ff)
for z_, p_ in ((Z4, V((-1.0, 8.6, 0))), (Z6, V((1.4, 8.4, 0))), (Z3, V((-0.1, 7.1, 0)))):
    zplace(z_, f, p_, yaw_to(p_, H25))
hide(bz, f, True)
ev(f + 4, "beacon_build")
BDA_, BDL_ = fcam(H25 + V((0, 0, 1.3)), YHS - 90 + 40, 2.4, 22, dz=-0.85)
shot("build", BDA_, BDL_, *push(BDA_, BDL_, 0.12), lens0=22)
shot_lights("build", key=(H25 + V((2.0, -2.2, 2.6)), H25 + V((0, 0, 1.5)), 160, NIGHT_KEY), cfill=(BDA_ + V((0, 0, 0.3)), 14, (0.75, 0.82, 1.0)))

# ---------------- 26 G_FLINCH: CU golem face + chest from its right: the glow hits it: cracks flash, a chip breaks off, it winces;
#                  under it the baby flinches
f = S("g_flinch")
gcollapsed(f, GC, 180, head=(-24, 0, 0)); bsit(f, BABY_C, YBC); bface(f, "fear")
snap(hero, f, loc=H25, yaw=YHS); rest(hero, f, arm_r=(-14, 0, 22), arm_l=(-14, 0, -22), body=(-3, 0, 0))
F_CHIP = f + 6
flash(GOL.hurt, F_CHIP, hold=3, amt=0.0)
golem.key(F_CHIP, head=(-24, 0, 0)); golem.key(F_CHIP + 2, head=(-10, -8, 6)); golem.key(F_CHIP + 10, head=(-18, -4, 4))
_sh = fk("golem", GCR, 180, GCOL, "arm_r", (0, 0, -2), pitch=GCOL_PITCH)
burst(F_CHIP, _sh, 6, M_IRON, spread=0.6, up=1.2, size=0.07, life=18, gravity=8.0, floor=0.0, seed=26)
sparks(F_CHIP, _sh, n=6)
root(baby, F_CHIP + 1, loc=V((BABY_C.x, BABY_C.y, BABY_SIT_Z))); baby.key(F_CHIP + 1, head=(0, 0, 0)); baby.key(F_CHIP + 3, head=(12, 0, 0)); baby.key(F_CHIP + 10, head=(4, 0, 0))
ev(F_CHIP, "golem_damage_quiet")
_gh = fk("golem", GCR, 180, GCOL, "head", (0, -5, 4), pitch=GCOL_PITCH)
GFA_ = _gh + V((1.75, 0.55, -0.35)); GFL_ = _gh + V((0, -0.15, -0.35))
shot("g_flinch", GFA_, GFL_, *push(GFA_, GFL_, 0.06), lens0=24)
shot_lights("g_flinch", key=(H25 + V((0, 0, 1.6)), _gh, 300, (0.85, 0.94, 1.0)), cfill=(GFA_ + V((0, 0, 0.3)), 12, (0.75, 0.82, 1.0)))

# ---------------- 27 CUTOFF: CU, frontal: he sees it and cuts the glow off (eyes 9 -> 2). Decision.
f = S("cutoff")
gcollapsed(f, GC, 180, head=(-18, -4, 4)); bsit(f, BABY_C, YBC)
snap(hero, f, loc=H25, yaw=180); rest(hero, f, arm_r=(-14, 0, 22), arm_l=(-14, 0, -22), body=(-3, 0, 0))
look(hero, f, headp(GC + V((0, 1.0, 0)), 0.9), base_yaw=180, frm=H25)
eyes(f, 9.0, light=4.5); eyes(f + 3, 9.0, light=4.5); eyes(f + 5, 2.0, light=0.7)
face(f + 5, "sad")
pose(hero, f + 5, arm_r=(-6, 0, 4), arm_l=(-6, 0, -4), body=(0, 0, 0))
ev(f + 4, "beacon_cut")
_hh = H25 + V((0, 0, 1.62))
CTA_ = V((0.62, 12.15, 2.05)); CTL_ = _hh + V((0, 0, -0.05))
shot("cutoff", CTA_, CTL_, lens0=30)
shot_lights("cutoff", key=(H25 + V((0.8, 1.6, 2.4)), _hh, 120, NIGHT_KEY), cfill=(CTA_ + V((0, 0, 0.3)), 8, (0.75, 0.82, 1.0)))

# ---------------- 28 SNEAK: medium profile from the left: he turns his back to the zombies, sneaks over the golem's back and
#                  raises his hand: the 3 ingots in the moonlight
f = S("sneak")
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
snap(hero, f, loc=H25, yaw=180); rest(hero, f, arm_r=(-6, 0, 4), arm_l=(-6, 0, -4))
root(hero, f + 3, loc=H25, yaw=180); root(hero, f + 10, loc=HR, yaw=180)
H_SNK = dict(body=(SNEAK, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
ARM_SHOW = (-140, 0, 12)
pose(hero, f + 10, body=(0, 0, 0), arm_r=(-30, 0, 8))
pose(hero, f + 16, arm_r=ARM_SHOW, **H_SNK); pose(hero, E("sneak"), arm_r=ARM_SHOW, **H_SNK)
_iup = hand_r(HR, 180, {"arm_r": ARM_SHOW, "body": (SNEAK, 0, 0)})
look(hero, f + 12, _iup, base_yaw=180, frm=HR); look(hero, E("sneak"), _iup, base_yaw=180, frm=HR)
face(f, "set"); eyes(f, 2.4)
for z_, p_ in ((Z4, V((-0.9, 8.4, 0))), (Z6, V((1.5, 8.6, 0))), (Z3, V((-0.2, 7.6, 0)))):
    zplace(z_, f, p_, yaw_to(p_, HR)); zwalk(z_, f + 4, E("sneak"), p_, p_ + (HR - p_).normalized() * 0.6)
ev(f + 6, "sneak"); ev(f + 16, "ingots_rustle")
SNA_, SNL_ = V((-3.1, 11.0, 1.25)), V((0.3, 11.15, 1.15))
shot("sneak", SNA_, SNL_, lens0=24)
shot_lights("sneak", key=(V((-1.8, 13.5, 3.4)), V((0.3, 11.0, 1.2)), 600, NIGHT_KEY), cfill=(SNA_ + V((0, 0, 0.5)), 40, (0.75, 0.82, 1.0)))

ARM_COUNT = (-150, 0, -25)                  # hand out beside his head on the right: the ingot count reads against the sky
def repair(f0, f_hit, i, hits=(), show=None):
    """repair i: the ingot presses on the golem's back at f_hit -> it vanishes, cracks 3-i -> 2-i; zombies hit his back."""
    show = show or ARM_SHOW
    snap(hero, f0, loc=HR, yaw=180); pose(hero, f0, arm_r=show, **H_SNK)
    tgt = gback()
    tgt = tgt + (HR + V((0, 0, 1.4)) - tgt).normalized() * 0.16
    arm_hit, err = solve_arm(HR + V((0, 0, 0.018)), 180, {"body": (SNEAK, 0, 0)}, tgt, rx_rng=(-175, 0), rz_rng=(-70, 70))
    pose(hero, f_hit - 8, arm_r=(show[0] - 18, 0, show[2]))
    pose(hero, f_hit - 5, arm_r=(arm_hit[0] - 34, 0, arm_hit[2] - 8))
    pose(hero, f_hit - 2, arm_r=(arm_hit[0] - 12, 0, arm_hit[2] - 2))
    pose(hero, f_hit, arm_r=arm_hit)
    pose(hero, f_hit + 5, arm_r=(arm_hit[0] - 24, 0, arm_hit[2]))
    pose(hero, f_hit + 13, arm_r=show if i < 2 else (-96, 0, 6))
    if show is ARM_COUNT:
        _hc = hand_r(HR, 180, {"arm_r": ARM_COUNT, "body": (SNEAK, 0, 0)})
        look(hero, f0, _hc, base_yaw=180, frm=HR); look(hero, f_hit - 7, _hc, base_yaw=180, frm=HR)
        look(hero, f_hit - 3, tgt, base_yaw=180, frm=HR)
    else:
        look(hero, f0, tgt, base_yaw=180, frm=HR)
    look(hero, f_hit + 8, tgt + V((0, 0, 0.3)), base_yaw=180, frm=HR)
    ingots(f_hit, 2 - i)
    iron_puff(f_hit, tgt)
    GOL.crack(2 - i, f_hit)
    ev(f_hit, "repair_n", {"n": i})
    for h_ in hits:
        hflinch(h_)
    print("REPAIR_ARM", i, arm_hit, round(err, 3))
    return arm_hit, tgt

# ---------------- 29 REPAIR1: front CU low from the golem's back (his hand in the foreground, his face and the zombies behind):
#                  COUNT 3 -> one ingot pressed -> iron puff -> CRACKS 3->2; a zombie hits his back: he jolts but holds; 2 left
f = S("repair1")
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
face(f, "set"); eyes(f, 2.6)
F_R1 = f + 16
_a1, _t1 = repair(f, F_R1, 0, hits=(F_R1 + 2,), show=ARM_COUNT)
_hc1 = hand_r(HR, 180, {"arm_r": ARM_COUNT, "body": (SNEAK, 0, 0)})
pose(hero, F_R1 + 20, arm_r=ARM_COUNT); pose(hero, E("repair1"), arm_r=ARM_COUNT)                   # shows the 2 left, beside his face
look(hero, F_R1 + 19, _hc1, base_yaw=180, frm=HR); look(hero, E("repair1"), _hc1, base_yaw=180, frm=HR)
zring_back(f, 3); zhit(Z3, F_R1 + 2); zhit(Z4, F_R1 + 24)
R1A_ = V((0.9, 13.9, 2.6)); R1L_ = V((0.42, 11.9, 1.6))                     # over the golem's cracked back: face, ingots, cracks in one frame
shot("repair1", R1A_, R1L_, lens0=30)
shot_lights("repair1", key=(HR + V((1.4, 1.6, 2.4)), HR + V((0, 0, 1.4)), 140, NIGHT_KEY), cfill=(R1A_ + V((0, 0, 0.3)), 10, (0.75, 0.82, 1.0)))

# ---------------- 30 MISREAD: the armorer's POV through his window: white eyes over the fallen golem; the arm rises and comes
#                  down; a grey burst. From here it looks like he is finishing it off. (repair 2)
f = S("misread")
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
eyes(f, 3.4)
F_R2 = f + 18
repair(f, F_R2, 1)
pose(hero, F_R2 - 10, arm_r=(-160, 0, 10))                                               # big wind-up: reads as a strike
zring_back(f, 3); zhit(Z4, f + 8); zhit(Z3, F_R2 + 6)
MRA_, MRL_ = V((5.7, 11.05, 1.55)), V((0.3, 11.2, 1.15))
shot("misread", MRA_, MRL_, lens0=40)
shot_lights("misread", key=(V((1.8, 13.0, 3.0)), V((0.3, 11.0, 1.2)), 500, NIGHT_KEY), cfill=(V((2.2, 11.0, 2.0)), 40, (0.75, 0.82, 1.0)))
INTERIOR_OFF = (f, E("misread"))
lkey(INTERIOR["HA"], f, 0.0); lkey(INTERIOR["HA"], E("misread") + 1, 90.0)

# ---------------- 31 ARM_HORROR: CU of the armorer at the window, frontal telephoto from the street: horror
f = S("arm_horror")
ARM_WIN = V((4.86, 11.0, 0.0))
place(arm, f, ARM_WIN, 270, arms=(-44, 0, 0)); vface(arm, f, "fear")
look(arm, f, HR + V((0, 0, 1.2)), base_yaw=270, frm=ARM_WIN); look(arm, E("arm_horror"), HR + V((0, 0, 1.1)), base_yaw=270, frm=ARM_WIN, extra=(0, 0, 4))
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
snap(hero, f, loc=HR, yaw=180); pose(hero, f, arm_r=ARM_SHOW, **H_SNK)
ev(f + 1, "villager_no")
AHA_, AHL_ = V((1.9, 11.25, 1.85)), V((4.75, 11.0, 1.48))
shot("arm_horror", AHA_, AHL_, *push(AHA_, AHL_, 0.05), lens0=55)
shot_lights("arm_horror", key=(V((3.0, 11.6, 2.3)), V((4.8, 11.0, 1.5)), 170, NIGHT_KEY, None, 40))

# ---------------- 32 TOPDOWN: the truth of repair 2: cracks at stage 1, ONE ingot in his hand; three zombies pound his back;
#                  pushed down onto one hand he stays over the golem like a shield; the baby peeks out
f = S("topdown")
hide(arm, f, True)
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC); bface(f, None)
snap(hero, f, loc=HR, yaw=180); pose(hero, f, arm_r=ARM_SHOW, **H_SNK)
zring_back(f, 3)
for k_, (z_, h_) in enumerate(((Z3, f + 8), (Z4, f + 14), (Z6, f + 20))):
    zhit(z_, h_); hflinch(h_, 0.25)
pose(hero, f + 16, body=(SNEAK + 16, 0, 0), arm_l=(-40, 0, -48), arm_r=(-176, 0, 10)); pose(hero, f + 30, body=(SNEAK + 12, 0, 0), arm_l=(-40, 0, -48), arm_r=(-176, 0, 10))
look(baby, f + 10, V((1.5, 15.5, 0.6)), base_yaw=YBC, frm=BABY_C)
TDA_, TDL_ = V((0.35, 11.6, 8.2)), V((0.3, 11.65, 0.0))
shot("topdown", TDA_, TDL_, *push(TDA_, TDL_, 0.06), lens0=26)
shot_lights("topdown", key=(V((0.3, 11.6, 6.5)), V((0.3, 11.6, 0.5)), 900, NIGHT_KEY, None, 50), cfill=(TDA_, 0))

# ---------------- 33 REPAIR3: front close-up, low, from the golem's shoulder (his face above, lit by his own eyes):
#                  the last ingot -> CRACKS 1->0; the golem's eyes brighten; he turns his EMPTY hand palm-out: 0
f = S("repair3")
gcollapsed(f, GC, 180); bsit(f, BABY_C, YBC)
F_R3 = f + 16                                                                   # hold the last ingot (1) long enough to count it
repair(f, F_R3, 2, show=ARM_COUNT)
H_PALM0 = (ARM_COUNT[0] - 6, -22, ARM_COUNT[2])                                  # the same count spot, now EMPTY, turned a little toward the lens: 0
pose(hero, F_R3 + 13, arm_r=ARM_COUNT); pose(hero, F_R3 + 16, arm_r=H_PALM0); pose(hero, E("repair3"), arm_r=H_PALM0)
_hc3 = hand_r(HR, 180, {"arm_r": ARM_COUNT, "body": (SNEAK, 0, 0)})
look(hero, F_R3 + 11, _hc3, base_yaw=180, frm=HR); look(hero, E("repair3") - 6, _hc3, base_yaw=180, frm=HR)
look(hero, E("repair3"), headp(GC + V((0, 1.5, 0)), 1.6), base_yaw=180, frm=HR)
golem.key(F_R3 + 2, head=(-28, 0, 0)); golem.key(F_R3 + 10, head=(-14, 6, 0))
eyes(f, 2.8); face(F_R3 + 6, "soft")
zring_back(f, 3); zhit(Z6, f + 6)
R3A_ = V((0.95, 13.85, 2.5)); R3L_ = V((0.4, 11.9, 1.58))
shot("repair3", R3A_, R3L_, *push(R3A_, R3L_, 0.05), lens0=30)
shot_lights("repair3", key=(HR + V((1.4, 1.6, 2.4)), HR + V((0, 0, 1.4)), 170, NIGHT_KEY), cfill=(R3A_ + V((0, 0, 0.3)), 10, (0.75, 0.82, 1.0)))

# ---------------- 34 DOOR_OTS: over the armorer's shoulder from INSIDE his doorway (door open a crack): the golem, uncracked,
#                  lifts its head; the baby's face under it; Herobrine hunched over them, taking the blows
f = S("door_ots")
A34 = HA_IN + V((-0.55, 0.1, 0))
place(arm, f, A34, 270, arms=(-44, 0, 0)); vface(arm, f, "fear")
look(arm, f, GC + V((0, 1.0, 1.2)), base_yaw=270, frm=A34)
okey(DOOR_OB["HA"], f, rot=(0, 0, DOORS["HA"]["yaw"])); okey(DOOR_OB["HA"], f + 10, rot=(0, 0, DOORS["HA"]["yaw"] + 55)); ev(f + 2, "door_open_slow")
gcollapsed(f, GC, 180, head=(-14, 6, 0)); golem.key(f + 8, head=(-14, 6, 0)); golem.key(f + 22, head=(-2, 10, 0))
bsit(f, BABY_C, YBC); bface(f, None); look(baby, f + 6, V((4.0, 10.5, 1.4)), base_yaw=YBC, frm=BABY_C)
snap(hero, f, loc=HR, yaw=180); pose(hero, f, arm_r=H_PALM0, **H_SNK); pose(hero, f + 4, arm_r=(-100, 0, -35)); pose(hero, f + 9, arm_r=(-12, 0, -22))      # lowers on the outside, clear of the golem
zring_back(f, 3); zhit(Z3, f + 10); hflinch(f + 10, 0.22); zhit(Z4, f + 20)
DTA_, DTL_ = V((5.8, 9.05, 1.7)), V((0.3, 12.0, 0.95))
shot("door_ots", DTA_, DTL_, lens0=28)
shot_lights("door_ots", key=(V((2.0, 12.5, 3.0)), GC + V((0, 0.6, 1.0)), 450, NIGHT_KEY), cfill=(V((3.2, 10.0, 1.8)), 20, (0.75, 0.82, 1.0)))

# ---------------- 35 ARM_WONDER: CU of the armorer in the door gap, 3/4 from the street side: horror melts to wonder
f = S("arm_wonder")
snap(arm, f, loc=A34, yaw=270); rest(arm, f, arms=(-44, 0, 0)); vface(arm, f, "fear"); vface(arm, f + 8, "wonder")
look(arm, f, GC + V((0, 1.0, 1.2)), base_yaw=270, frm=A34)
okey(DOOR_OB["HA"], f, rot=(0, 0, DOORS["HA"]["yaw"] + 55))
gcollapsed(f, GC, 180, head=(-2, 10, 0)); bsit(f, BABY_C, YBC)
snap(hero, f, loc=HR, yaw=180); pose(hero, f, arm_r=(-10, 0, 38), **H_SNK)
_ah = A34 + V((0, 0, 1.45))
AWA_, AWL_ = _ah + V((-1.55, -0.75, 0.05)), _ah + V((0, 0, -0.02))
shot("arm_wonder", AWA_, AWL_, lens0=32)
shot_lights("arm_wonder", key=(V((2.4, 10.4, 2.2)), _ah, 120, (0.82, 0.9, 1.0), None, 40), cfill=(AWA_ + V((0, 0, 0.2)), 8, (0.75, 0.82, 1.0)))
ev(f + 6, "villager_ambient")

# ================================================================== ACT 4 — BACK TO BACK (night -> first light)
H36 = V((0.3, 10.55, 0.0))
GSTAND = dict(leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 4), arm_l=(0, 0, -4), body=(0, 0, 0), head=(0, 0, 0))
# ---------------- 36 RISE: low two-shot: the golem pushes itself up to FULL HEIGHT; Herobrine steps back, sways, turns to the zombies
f = S("rise")
gcollapsed(f, GC, 180, head=(-2, 10, 0)); bsit(f, BABY_C, YBC); bface(f, None)
hide(arm, f, True)
for k_, t_ in enumerate((0.0, 0.2, 0.45, 0.75, 0.92, 1.0)):
    ff = f + 6 + k_ * 3
    p_ = V((GC.x, GC.y, GCOL_DZ * (1 - t_)))
    root(golem, ff, loc=p_, yaw=180, pitch=GCOL_PITCH * (1 - t_) ** 1.3)
    golem.key(ff, arm_r=(-78 * (1 - t_), 0, 4), arm_l=(-78 * (1 - t_), 0, -4), leg_r=(-14 * (1 - t_), 0, 0), leg_l=(-14 * (1 - t_), 0, 0),
              head=(-2 * (1 - t_), 10 * (1 - t_), 0), body=(0, 0, 0))
root(golem, f + 4, loc=GCR, yaw=180, pitch=GCOL_PITCH); golem.key(f + 4, head=(8, 10, 0))     # anticipation: head down
golem.key(f + 22, **GSTAND); ev(f + 16, "golem_step"); ev(f + 22, "golem_step"); shake(f + 22, 3, 0.03)
root(baby, f + 13, loc=V((BABY_C.x, BABY_C.y, BABY_SIT_Z)), yaw=YBC); baby.key(f + 13, **BABY_SIT)
root(baby, f + 14, loc=BABY_C, yaw=YBC); rest(baby, f + 14, arms=(-43, 0, 0))
snap(hero, f, loc=HR, yaw=180); pose(hero, f, arm_r=(-140, 0, 8), **H_SNK)
walk(hero, f + 4, f + 14, HR, H36, yaw=180, period=14, amp=18, arms=False, lean=0, ramp=False)
pose(hero, f + 14, body=(0, 0, 0), arm_r=(-10, 0, 6), arm_l=(-6, 0, -4))
hero.key(f + 18, body=(-6, 0, 5)); hero.key(f + 24, body=(3, 0, -3)); hero.key(f + 28, body=(0, 0, 0))                   # one sway
root(hero, f + 26, loc=H36, yaw=180); root(hero, f + 34, loc=H36, yaw=360)
look(hero, f + 16, headp(GC, 2.45), base_yaw=180, frm=H36); look(hero, f + 34, V((0.3, 7.0, 1.5)), base_yaw=360, frm=H36)
face(f + 20, "set"); eyes(f + 20, 3.0)
look(golem, f + 24, headp(H36, 1.7), base_yaw=180, frm=GC)
Z36 = {Z3: V((-1.4, 8.6, 0)), Z4: V((0.3, 7.9, 0)), Z6: V((1.8, 8.4, 0)), bz: V((-2.0, 9.7, 0)), Z1: V((-2.3, 11.6, 0))}
hide(Z2, f, True)
for z_, p_ in Z36.items():
    zplace(z_, f, p_ + (p_ - H36).normalized() * 0.8, yaw_to(p_, H36)); zwalk(z_, f + 6, E("rise"), p_ + (p_ - H36).normalized() * 0.8, p_)
RSA_, RSL_ = V((2.95, 9.6, 0.7)), V((0.35, 11.6, 1.7))
shot("rise", RSA_, RSL_, lens0=20)
shot_lights("rise", key=(V((-1.6, 8.6, 3.8)), V((0.3, 11.2, 1.5)), 700, NIGHT_KEY), cfill=(RSA_ + V((0, 0, 0.6)), 40, (0.75, 0.82, 1.0)))

# ---------------- 37 CLIMAX: WIDE, extreme low (0.3 m, 17 mm), Herobrine centre, the golem behind him shielding the baby, the zombie
#                  ring, the moon above. Eyes blaze; a white shockwave ring; every zombie flung; the golem leans into the wave
f = S("climax")
H37 = H36
snap(hero, f, loc=H37, yaw=0); rest(hero, f, arm_r=(-10, 0, 6), arm_l=(-6, 0, -4))
snap(golem, f, loc=GC, yaw=180); rest(golem, f)
bstand(f, BABY_C + V((0, -0.25, 0)), YBC); bface(f, "fear")
RING37 = {Z1: 55, Z2: 125, Z3: 165, Z4: 205, bz: 235, Z6: 318}
hide(Z7, f, True); hide(Z8, f, True)
for z_, a_ in RING37.items():
    p_ = H37 + V((math.cos(R(a_)) * 2.3, math.sin(R(a_)) * 2.3, 0))
    p0_ = H37 + V((math.cos(R(a_)) * 3.0, math.sin(R(a_)) * 3.0, 0))
    zplace(z_, f, p0_, yaw_to(p0_, H37)); zwalk(z_, f, f + 14, p0_, p_, yaw=yaw_to(p0_, H37))
F_BL = f + 22
pose(hero, f + 10, arm_r=(-10, 0, 6), arm_l=(-6, 0, -4), body=(4, 0, 0))
pose(hero, F_BL - 3, arm_r=(-8, 0, 12), arm_l=(-8, 0, -12), body=(8, 0, 0), head=(6, 0, 0))                 # gathers
pose(hero, F_BL, arm_r=(-20, 0, 50), arm_l=(-20, 0, -50), body=(-8, 0, 0), head=(-10, 0, 0))
pose(hero, F_BL + 16, arm_r=(-16, 0, 30), arm_l=(-16, 0, -30), body=(-4, 0, 0), head=(-4, 0, 0))
face(f, "set"); eyes(f, 3.0); eyes(F_BL - 6, 5.0, light=2.5); eyes(F_BL, 12.0, light=6.0); eyes(F_BL + 12, 9.0, light=4.0); eyes(E("climax"), 6.0, light=3.0)
blast_ring(F_BL, H37 + V((0, 0, -0.25)), r1=9.0, dur=10)
for z_, a_ in RING37.items():
    p_ = H37 + V((math.cos(R(a_)) * 2.3, math.sin(R(a_)) * 2.3, 0))
    ff = F_BL + 2
    d_ = V((math.cos(R(a_)), math.sin(R(a_)), 0)); r_ = 6.0
    if abs(d_.x) > 1e-3:
        r_ = min(r_, ((2.75 if d_.x > 0 else -2.75) - H37.x) / d_.x - (0.0 if abs(d_.x) < 0.5 else 0.2))
    r_ = max(min(r_, 3.2 if abs(d_.x) < 0.8 else 2.7), 2.5)
    p1_ = H37 + d_ * r_
    root(z_, ff - 1)
    fling(z_, ff, p_, p1_, h=1.3, dur=13, end_pitch=0, land_z=0.0)
    flash(ZHURT[z_.name], ff)
golem.key(F_BL, body=(0, 0, 0), arm_r=(0, 0, 4), arm_l=(0, 0, -4)); golem.key(F_BL + 3, body=(-9, 0, 0), arm_r=(10, 0, 14), arm_l=(10, 0, -14))
golem.key(F_BL + 16, body=(-3, 0, 0), arm_r=(4, 0, 8), arm_l=(4, 0, -8))
shake(F_BL, 8, 0.07)
for k_ in range(8):
    a_ = k_ * 45
    smoke(F_BL + 2, H37 + V((math.cos(R(a_)) * 1.6, math.sin(R(a_)) * 1.6, 0.15)), n=2, size=0.45)
_cam37 = V((0.75, 6.3, 0.3)); _look37 = V((0.3, 11.2, 2.7))
_mdir = (_look37 - _cam37).normalized(); _mdir = (_mdir + V((0.12, 0, 0.45))).normalized()
moon_disc.keyframe_insert("location", frame=0)
moon_disc.keyframe_insert("location", frame=f - 1)
_orig_moon = moon_disc.location.copy()
moon_disc.location = _cam37 + _mdir * 95; moon_disc.keyframe_insert("location", frame=f)
moon_disc.location = _orig_moon; moon_disc.keyframe_insert("location", frame=E("climax") + 1)
shot("climax", _cam37, _look37, lens0=17)
shot_lights("climax", key=(V((2.5, 7.5, 3.0)), H37 + V((0, 0, 1.4)), 350, NIGHT_KEY), cfill=(_cam37 + V((0, 0, 1.2)), 60, (0.75, 0.82, 1.0)))
ev(F_BL - 10, "beacon_build")

# ---------------- 38 COST: CU from his right: the glow flickers down to faint; he sways
f = S("cost")
snap(hero, f, loc=H37, yaw=0); rest(hero, f, arm_r=(-16, 0, 30), arm_l=(-16, 0, -30), body=(-4, 0, 0))
pose(hero, f + 6, arm_r=(-4, 0, 4), arm_l=(-4, 0, -4), body=(2, 0, -4)); pose(hero, f + 14, body=(-2, 0, 4)); pose(hero, E("cost"), body=(1, 0, 0))
for ff, v_ in ((f, 5.0), (f + 3, 2.0), (f + 5, 4.0), (f + 8, 1.4), (f + 10, 2.6), (f + 13, 1.0), (E("cost"), 1.0)):
    eyes(ff, v_, light=v_ * 0.4)
face(f + 8, "sad")
snap(golem, f, loc=GC, yaw=180); rest(golem, f)
ev(f + 2, "beacon_off")
_hh = H37 + V((0, 0, 1.6))
COSA_, COSL_ = fcam(_hh, 0 - 90 - 45, 1.6, 30, dz=0.05)
shot("cost", COSA_, COSL_, *push(COSA_, COSL_, 0.06), lens0=30)
shot_lights("cost", key=(H37 + V((-1.0, -1.6, 2.4)), _hh, 130, NIGHT_KEY), cfill=(COSA_ + V((0, 0, 0.2)), 10, (0.75, 0.82, 1.0)))

# ---------------- 39 BOTH_ENDS: high wide over the street: new zombies from BOTH ends (left field and right street)
f = S("both_ends")
for z_ in ZOMBIES:
    hide(z_, f, True)
snap(hero, f, loc=H37, yaw=0); rest(hero, f)
snap(golem, f, loc=GC, yaw=180); rest(golem, f)
bstand(f, BABY_C + V((0, -0.25, 0)), YBC)
root(hero, f + 8, loc=H37, yaw=0); root(hero, f + 16, loc=H37, yaw=-60)
look(golem, f + 14, V((-4.0, 9.0, 1.5)), base_yaw=180, frm=GC)
NEWZ = [(Z8, V((-8.0, 8.4, 0)), V((-4.5, 9.6, 0))), (Z3, V((-8.8, 7.0, 0)), V((-5.4, 8.4, 0))), (Z9, V((-0.6, 22.0, 0)), V((-0.2, 17.6, 0))),
        (Z4, V((1.4, 23.0, 0)), V((1.1, 18.4, 0)))]
for z_, p0_, p1_ in NEWZ:
    zplace(z_, f, p0_, yaw_to(p0_, p1_)); zwalk(z_, f, E("both_ends"), p0_, p1_)
BEA_, BEL_ = V((3.0, 3.2, 8.5)), V((-0.6, 14.0, 0.0))
shot("both_ends", BEA_, BEL_, lens0=20)
shot_lights("both_ends", cfill=(V((0.0, 10.0, 6.0)), 220, (0.7, 0.78, 1.0)))

# ---------------- 40 B2B: medium low, frontal-oblique: back to back, the baby between them; zombies close from both sides
f = S("b2b")
GB = V((-0.55, 12.4, 0)); HB = V((1.17, 12.4, 0)); BB = V((0.3, 12.4, 0))
snap(golem, f, loc=GB + V((0.15, -0.6, 0)), yaw=240); rest(golem, f)
walk(golem, f + 2, f + 14, GB + V((0.15, -0.6, 0)), GB, yaw=near(240, 270), period=20, amp=14, arms=False, bob=0.0, ramp=False)
snap(hero, f, loc=HB + V((-0.4, -0.7, 0)), yaw=40); rest(hero, f)
walk(hero, f + 2, f + 14, HB + V((-0.4, -0.7, 0)), HB, yaw=near(40, 90), period=14, amp=22, ramp=False)
bstand(f, BB + V((0, -0.55, 0)), 180); bface(f, "fear")
bwalk(f + 4, f + 12, BB + V((0, -0.55, 0)), BB, period=8, yaw=180)
look(baby, f + 14, headp(HB, 1.6), base_yaw=180, frm=BB); look(baby, f + 26, headp(GB, 2.4), base_yaw=180, frm=BB)
face(f, "set"); eyes(f, 1.8)
look(golem, f + 14, V((-3.5, 12.4, 1.5)), base_yaw=270, frm=GB); look(hero, f + 14, V((4.0, 12.6, 1.5)), base_yaw=90, frm=HB)
for z_, p0_, p1_ in ((Z8, V((-4.4, 11.5, 0)), V((-2.7, 12.1, 0))), (Z3, V((-4.6, 13.6, 0)), V((-2.9, 13.1, 0))),
                     (Z9, V((2.6, 15.2, 0)), V((2.4, 13.1, 0))), (Z4, V((3.2, 10.6, 0)), V((2.6, 11.7, 0)))):
    zplace(z_, f, p0_, yaw_to(p0_, BB)); zwalk(z_, f + 2, E("b2b"), p0_, p1_)
B2A_, B2L_ = V((0.3, 8.35, 0.8)), V((0.3, 12.4, 1.45))
shot("b2b", B2A_, B2L_, *push(B2A_, B2L_, 0.08), lens0=22)
shot_lights("b2b", key=(V((0.3, 9.5, 3.8)), V((0.3, 12.4, 1.4)), 700, NIGHT_KEY), cfill=(B2A_ + V((0, 0, 0.5)), 40, (0.75, 0.82, 1.0)))

# ---------------- 41 G_BURST: from behind an attacking zombie: the golem's arms swing up, the zombie flies up past the lens
f = S("g_burst")
snap(golem, f, loc=GB, yaw=270); rest(golem, f)
snap(hero, f, loc=HB, yaw=90); rest(hero, f); bstand(f, BB, 180)
Z41 = GB + V((-1.3, 0.0, 0))
zplace(Z8, f, Z41 + V((-0.6, -0.1, 0)), 90); zwalk(Z8, f, f + 4, Z41 + V((-0.6, -0.1, 0)), Z41, yaw=90)
zlunge(Z8, f + 7, d=0.1)
gfling(f + 11, Z8, Z41 + V((-1.6, -2.6, 0)), h=4.2, dur=12, spin=50)
hide(Z3, f, True); hide(Z9, f, True); hide(Z4, f, True)
GBA_, GBL_ = V((-3.05, 12.1, 1.25)), GB + V((0.0, 0.0, 1.85))
shot("g_burst", GBA_, GBL_, lens0=22)
shot_lights("g_burst", key=(V((-1.0, 9.6, 3.6)), GB + V((0, 0, 1.6)), 700, NIGHT_KEY), cfill=(GBA_ + V((0, 0, 0.5)), 30, (0.75, 0.82, 1.0)))

# ---------------- 42 H_BURST: 3/4 on his free-hand side: a zombie lunges for the baby; he shoves it back with an open palm
f = S("h_burst")
snap(hero, f, loc=HB, yaw=90); rest(hero, f)
snap(golem, f, loc=GB, yaw=270); rest(golem, f, arm_r=(-100, 0, 6), arm_l=(-96, 0, -6)); golem.key(f + 8, arm_r=(0, 0, 4), arm_l=(0, 0, -4))
bstand(f, BB, 180); bface(f, "fear")
hide(Z8, f, True)
Z42 = HB + V((1.08, 0.0, 0))
zplace(Z9, f, Z42 + V((0.55, 0.2, 0)), 270); zwalk(Z9, f, f + 5, Z42 + V((0.55, 0.2, 0)), Z42, yaw=270)
Z9.key(f + 5, arm_r=(-90, 0, -32), arm_l=(-90, 0, 32))
F_HP = f + 9
pose(hero, F_HP - 5, arm_r=(-40, 0, 10), body=(-4, 0, 0)); pose(hero, F_HP, arm_r=(-92, 0, 12), body=(8, 0, 0))
pose(hero, F_HP + 6, arm_r=(-80, 0, 0), body=(2, 0, 0)); pose(hero, E("h_burst"), arm_r=(-60, 0, 4), body=(0, 0, 0))
look(hero, f, headp(Z42, 1.6), base_yaw=90, frm=HB)
root(Z9, F_HP - 1); fling(Z9, F_HP, Z42, Z42 + V((1.6, 0.2, 0)), h=0.55, dur=9, end_pitch=0, land_z=0.0); flash(ZHURT[Z9.name], F_HP)
Z9.key(F_HP + 9, arm_r=(-150, 0, 0), arm_l=(-150, 0, 0)); Z9.key(F_HP + 14, arm_r=ZARMS, arm_l=ZARMS)
ev(F_HP, "knockback"); shake(F_HP, 3, 0.025)
HBA_, HBL_ = fcam(HB + V((0.45, 0.0, 1.35)), 312, 2.9, 24, dz=0.05)
shot("h_burst", HBA_, HBL_, lens0=24)
shot_lights("h_burst", key=(HB + V((1.5, -2.5, 3.0)), HB + V((0, 0, 1.4)), 420, NIGHT_KEY), cfill=(HBA_ + V((0, 0, 0.4)), 30, (0.75, 0.82, 1.0)))

# ================================================================== ACT 5 — DAWN + TRUST
# ---------------- 43 DAWN: wide toward the east hill: the sun clears the hill; gold light sweeps down the street
f = S("dawn"); tod(f, "dawn")
snap(hero, f, loc=HB, yaw=90); rest(hero, f); snap(golem, f, loc=GB, yaw=270); rest(golem, f); bstand(f, BB, 180)
root(hero, f + 8, loc=HB, yaw=90); root(hero, f + 18, loc=HB, yaw=135)
look(hero, f + 18, V((14, 30, 8)), base_yaw=135, frm=HB); look(golem, f + 22, V((14, 30, 8)), base_yaw=270, frm=GB)
look(baby, f + 14, V((14, 30, 8)), base_yaw=180, frm=BB)
Z43 = {Z8: V((1.6, 16.6, 0)), Z9: V((-0.9, 16.9, 0)), bz: V((0.3, 15.9, 0)), Z3: V((-2.1, 17.8, 0))}
for z_ in ZOMBIES:
    hide(z_, f, True)
for z_, p_ in Z43.items():
    zplace(z_, f, p_, yaw_to(p_, BB)); look(z_, f + 16, V((14, 30, 8)), base_yaw=yaw_to(p_, BB), frm=p_)
for k_ in range(0, 36, 4):
    el = 12.0 + 14.0 * k_ / 34
    rot, d = _dir_rot(40, el)
    SUN.rotation_euler = rot; SUN.keyframe_insert("rotation_euler", frame=f + k_)
    SUN.data.energy = 0.6 + 2.4 * k_ / 34; SUN.data.keyframe_insert("energy", frame=f + k_)
    sun_disc.location = d * 120 + V((2, 8, 0)); sun_disc.keyframe_insert("location", frame=f + k_)
hide(sun_disc, f, False)
DWA_, DWL_ = V((0.5, 9.0, 8.6)), V((13.0, 26.0, 11.0))
shot("dawn", DWA_, DWL_, lens0=22)
shot_lights("dawn", cfill=(DWA_, 0))
ev(f + 6, "dawn_swell")

# ---------------- 44 BURN: medium on the remaining zombies, incl. the baby zombie: they catch fire, flail, vanish in smoke puffs
f = S("burn"); tod(f, "sunrise")
snap(hero, f, loc=HB, yaw=135); rest(hero, f); snap(golem, f, loc=GB, yaw=270); rest(golem, f); bstand(f, BB, 180)
for z_, p_ in Z43.items():
    zstand(z_, f, p_, yaw_to(p_, BB))
BURN_AT = {Z8: (f + 2, f + 24), Z9: (f + 4, f + 28), bz: (f + 3, f + 26), Z3: (f + 5, f + 31)}
for z_, (b0, b1) in BURN_AT.items():
    burn(z_, b0, b1)
    for k_ in range(b0, b1, 4):
        a_ = 25 * math.sin((k_ - b0) * 0.9)
        z_.key(k_, arm_r=(-90 + a_, 0, 10), arm_l=(-90 - a_, 0, -10), head=(0, 0, a_ * 0.6))
    flash(ZHURT[z_.name], b0 + 2, hold=b1 - b0 - 6, amt=0.25)
    poof(b1, where(z_) + V((0, 0, 0.2)))
    hide(z_, b1, True)
    ev(b0, "zombie_hurt", {"rig": z_.name}); ev(b1, "zombie_death", {"rig": z_.name})
BRA_, BRL_ = V((0.45, 13.45, 1.15)), V((0.25, 16.8, 1.0))
shot("burn", BRA_, BRL_, lens0=24)
shot_lights("burn", cfill=(BRA_ + V((0, 0, 0.4)), 20, (1.0, 0.85, 0.7)))

# ---------------- 45 REUNITE: the half-open door swings wide; the armorer runs out; the baby runs to him and presses against his leg
f = S("reunite")
for z_ in ZOMBIES:
    hide(z_, f, True)
snap(hero, f, loc=HB, yaw=135); rest(hero, f); snap(golem, f, loc=GB, yaw=270); rest(golem, f)
okey(DOOR_OB["HA"], f, rot=(0, 0, DOORS["HA"]["yaw"] + 55)); okey(DOOR_OB["HA"], f + 5, rot=(0, 0, DOORS["HA"]["yaw"] + 100)); ev(f + 1, "door_open")
place(arm, f, A34, 270, arms=(-44, 0, 0)); vface(arm, f, "happy")
A45 = V((1.95, 10.1, 0))
run(arm, f + 4, f + 14, A34, HA_OUT, period=8, ramp=False, bob=0.0); arms_slim(arm, f + 4, f + 13)
run(arm, f + 14, f + 20, HA_OUT, A45, period=8, ramp=False)
look(arm, f + 20, headp(BB, 1.0), base_yaw=yaw_to(HA_OUT, A45), frm=A45)
bstand(f, BB, 180); bface(f, "happy")
YBR = yaw_to(BB, A45)
root(baby, f + 6, loc=BB, yaw=180); root(baby, f + 10, loc=BB, yaw=near(180, YBR))
B45 = A45 + (BB - A45).normalized() * 0.85
bwalk(f + 11, f + 24, BB, B45, period=6, yaw=near(180, YBR))
look(baby, f + 25, headp(A45, 1.5), base_yaw=YBR, frm=B45)
pose(arm, f + 24, arms=(-60, 0, 0)); look(arm, f + 26, headp(B45, 0.9), base_yaw=yaw_to(HA_OUT, A45), frm=A45)
ev(f + 18, "villager_yes")
REA_, REL_ = V((-0.6, 9.4, 1.45)), V((2.4, 11.0, 0.95))
shot("reunite", REA_, REL_, lens0=24)
shot_lights("reunite", cfill=(REA_ + V((0, 0, 0.4)), 15, (1.0, 0.95, 0.85)))

# ---------------- 46-49 POPPY_GIVE, GIVE_CU, TAKE, FINAL (morning, Herobrine back on his hook spot)
LEFTV = lambda yaw: -rightv(yaw)
# ---------------- 34 POPPY: the golem raises its arm, a poppy appears in its hand, he takes it in his LEFT hand
f = S("poppy_give"); tod(f, "morning")
hide(baby, f, True); hide(arm, f, True)
for z_ in ZOMBIES:
    hide(z_, f, True)
G34 = H0 + LEFTV(YAW_H0) * 1.85 + fwd(YAW_H0) * 0.5
YG34 = yaw_to(G34, H0)
snap(hero, f, loc=H0, yaw=near(YAW_H0, YAW_H0 - 25)); rest(hero, f)
snap(golem, f, loc=G34, yaw=YG34); rest(golem, f)
H_LHAND = (-62, 0, -12)
_ht = fk("player", H0, YAW_H0 - 25, {"arm_l": H_LHAND}, "arm_l", (1.0, -0.5, -10.5))
GARM, _ge = solve_golem_arm(G34, YG34, {}, _ht + V((0, 0, 0.16)))
print("GOLEM_POPPY_ARM", GARM, round(_ge, 3))
golem.key(f + 2, arm_r=(0, 0, 0)); golem.key(f + 12, arm_r=(GARM[0] - 18, 0, GARM[2])); golem.key(f + 20, arm_r=GARM)
item_vis(POP_G, f + 13, True)
look(golem, f, headp(H0, 1.6), base_yaw=YG34, frm=G34, hz=2.45); look(golem, f + 20, _ht, base_yaw=YG34, frm=G34, hz=2.45)
pose(hero, f + 16, arm_l=(-20, 0, -6)); pose(hero, f + 24, arm_l=H_LHAND)
item_vis(POP_G, f + 25, False); item_vis(POP_H, f + 25, True); ev(f + 25, "pickup")
golem.key(f + 25, arm_r=GARM); golem.key(f + 36, arm_r=(0, 0, 0))
pose(hero, f + 34, arm_l=(-48, 0, -8)); pose(hero, E("poppy_give"), arm_l=(-48, 0, -8))
look(hero, f, headp(G34, 2.45), base_yaw=YAW_H0 - 25, frm=H0); look(hero, f + 14, _ht + V((0, 0, 0.2)), base_yaw=YAW_H0 - 25, frm=H0)
look(hero, f + 30, headp(G34, 2.45), base_yaw=YAW_H0 - 25, frm=H0)
face(f, "soft"); face(f + 28, "smile"); eyes(f, 2.2)
_pm = (H0 + G34) * 0.5 + V((0, 0, 1.5))
PPA_, PPL_ = V((1.89, 10.61, 1.38)), V((-0.38, 8.93, 1.68))
shot("poppy_give", PPA_, PPL_, lens0=20)
shot_lights("poppy_give", cfill=(PPA_ + V((0, 0, 0.4)), 20, (1.0, 0.95, 0.85)))

_cf = V(HL_) - V(HA_); _cf.z = 0; _cf.normalize(); _cr = V((_cf.y, -_cf.x, 0))
def _lay(lat, dep):
    return H0 + _cf * dep + _cr * lat
FINAL_V = {arm: _lay(-0.9, 4.2), vA: V((-2.25, 6.1, 0)), vC: _lay(-2.0, 4.4), vB: _lay(-2.6, 7.0),
           vD: _lay(2.9, 7.2), vE: V((-2.55, 4.4, 0)), vF: V((1.7, 5.5, 0))}
GF = _lay(1.2, 1.8)
# ---------------- 37 GIVE_CU: CU of the armorer from his side: the emerald held up; soft brows; a small nod
f = S("give_cu")
hide(arm, f, False); item_vis(EM_A, f, True)
AG = H0 + fwd(YAW_H0) * 1.2 + rightv(YAW_H0) * 0.05
YAG = yaw_to(AG, H0)
snap(arm, f, loc=AG, yaw=YAG); rest(arm, f, arms=(-80, 0, 0)); vface(arm, f, "wonder"); vface(arm, f + 10, "happy")
look(arm, f, headp(H0, 1.62), base_yaw=YAG, frm=AG)
arm.key(f + 9, head=(4, 0, 0)); arm.key(f + 13, head=(14, 0, 0)); arm.key(f + 17, head=(2, 0, 0)); arm.key(f + 21, head=(10, 0, 0)); arm.key(E("give_cu"), head=(4, 0, 0))
snap(hero, f, loc=H0, yaw=YAW_H0); rest(hero, f, arm_l=(-30, 0, -6))
look(hero, f, headp(AG, 1.4), base_yaw=YAW_H0, frm=H0)
_af = AG + V((0, 0, 1.45))
GVA_, GVL_ = V((-1.02, 8.68, 2.15)), V((0.52, 8.96, 1.43))          # high on Herobrine's left: the armorer's face + the emerald at his arm tips
shot("give_cu", GVA_, GVL_, lens0=28)
shot_lights("give_cu", cfill=(GVA_ + V((0, 0, 0.3)), 10, (1.0, 0.95, 0.85)))
ev(f + 4, "villager_yes")

# ---------------- 38 TAKE: reverse over the armorer's shoulder, slightly above: he looks at the emerald, at his empty hand, and takes it
f = S("take")
INNER_CUTS.add(f)
snap(arm, f, loc=AG, yaw=YAG); rest(arm, f, arms=(-80, 0, 0)); vface(arm, f, "happy")
look(arm, f, headp(H0, 1.62), base_yaw=YAG, frm=AG)
snap(hero, f, loc=H0, yaw=YAW_H0); rest(hero, f, arm_l=(-30, 0, -6))
_em = fk("villager", AG, YAG, {"arms": (-80, 0, 0)}, "arms", EM_SOCK, scale=0.92)
H_PALM = (-58, -60, 8)
look(hero, f, _em, base_yaw=YAW_H0, frm=H0)
pose(hero, f + 4, arm_r=(0, 0, 0)); pose(hero, f + 10, arm_r=H_PALM)
look(hero, f + 11, hand_r(H0, YAW_H0, {"arm_r": H_PALM}), base_yaw=YAW_H0, frm=H0)
_reach, _re = solve_arm(H0 + V((0, 0, 0.018)), YAW_H0, {}, _em + (H0 + V((0, 0, _em.z)) - _em).normalized() * 0.09, rx_rng=(-130, 0), rz_rng=(-40, 40))
print("TAKE_ARM", _reach, round(_re, 3))
pose(hero, f + 17, arm_r=_reach); look(hero, f + 16, _em, base_yaw=YAW_H0, frm=H0)
item_vis(EM_A, f + 19, False); item_vis(EM_H, f + 19, True); ev(f + 19, "pickup"); ev(f + 2, "villager_trade")
pose(hero, f + 27, arm_r=H_ARM_CHEST); pose(hero, E("take"), arm_r=H_ARM_CHEST)
arm.key(f + 22, arms=(-80, 0, 0)); arm.key(f + 28, arms=(-43, 0, 0))
look(hero, f + 26, headp(AG, 1.4), base_yaw=YAW_H0, frm=H0)
face(f, "soft"); face(f + 24, "smile")
TKA_, TKL_ = V((0.22, 11.76, 2.41)), V((0.33, 8.65, 1.61))          # high over the armorer: his face down-pitched to the lens
shot("take", TKA_, TKL_, lens0=28)
shot_lights("take", cfill=(TKA_ + V((0, 0, 0.2)), 10, (1.0, 0.95, 0.85)))

# ---------------- 39 FINAL: 4.5 s, shot 1's exact camera: emerald where the ingots were, poppy in the left hand, small smile;
#                  the golem behind his shoulder; the villagers fill the street behind
f = S("final")
HFIN = H0 - fwd(YAW_H0) * 0.5                     # exactly where he stands on frame 1: the loop lands on the same spot
snap(hero, f, loc=HFIN, yaw=YAW_H0); rest(hero, f, arm_r=H_ARM_CHEST, arm_l=(-40, 0, -8))
look(hero, f, ARM_W + V((0, 0, 1.4)), base_yaw=YAW_H0, frm=HFIN); look(hero, f + 40, HA_ + V((0, 0, 0.3)), base_yaw=YAW_H0, frm=HFIN)
look(hero, E("final"), HA_ + V((0, 0, 0.3)), base_yaw=YAW_H0, frm=HFIN)
face(f, "smile2"); eyes(f, 2.0)
snap(golem, f, loc=GF, yaw=YAW_H0); rest(golem, f)
look(golem, f + 20, headp(H0, 1.7), base_yaw=YAW_H0, frm=GF, hz=2.45); look(golem, E("final"), headp(H0, 1.7), base_yaw=YAW_H0, frm=GF, hz=2.45)

for r_, p_ in FINAL_V.items():
    hide(r_, f, False); y_ = yaw_to(p_, H0); snap(r_, f, loc=p_, yaw=y_); rest(r_, f)
    vface(r_, f, "happy"); look(r_, f + 6, headp(H0, 1.5), base_yaw=y_, frm=p_)
item_vis(EM_A, f, False); item_vis(EM_H, f, True); item_vis(POP_H, f, True)
for hn in ("E0", "HA", "E2", "W1", "W2", "W3"):
    door_set(hn, f, True)
shot("final", HA_, HL_, lens0=24)
shot_lights("final", key=(H0 + fwd(YAW_H0) * 3.0 + rightv(YAW_H0) * -1.2 + V((0, 0, 3.0)), H0 + V((0, 0, 1.4)), 500, (1.0, 0.95, 0.85)),
            cfill=(HA_ + V((0, 0, 0.5)), 25))
ev(f + 10, "villager_ambient"); ev(f + 60, "golem_step")
EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST]}))

# the baby beside his leg in the final hold, looking up at him
BFIN = HFIN + _cr * (-0.56) + _cf * (0.12)
f = S("final")
place(baby, f, BFIN, yaw_to(BFIN, HFIN), arms=(-43, 0, 0)); bface(f, "happy")
look(baby, f + 4, headp(HFIN, 1.7), base_yaw=yaw_to(BFIN, HFIN), frm=BFIN)
door_set("HA", f, True)
# ================================================================== post: items face the camera
ITEM_RIG = {o.name: hero for o in INGOTS + [EM_H, POP_H]}
ITEM_RIG.update({EM_A.name: arm, POP_G.name: golem})
def _state(lst, f, default):
    v = default
    for ff, x in sorted(lst, key=lambda t: t[0]):
        if ff <= f:
            v = x
    return v
def post_items():
    for o in ALL_ITEMS:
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
CLOUDS.hide_render = True; CLOUDS.keyframe_insert("hide_render", frame=0)       # k1: a cloud slab read as a huge white disc in low angles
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
CYC_ACTIONS = set()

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
        if ob.name.startswith(("BlastRing",)) and fc.data_path in ("location",):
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
    props = [c for h in DOOR_OB.values() for c in h.children] + [FURNACE]
    wt = tree(world, None, dz=-0.008)          # feet / pants overlay resting exactly on the ground are not hits (local audit uses the same epsilon)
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
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ironheart_v3_frames.json")))
    span_ = max(1, END - START + 1); n_ = max(1, round(TOTAL / span_)); c_ = round(START / span_)
    for i_, f in enumerate(want):
        if (i_ % n_) == c_:
            sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
