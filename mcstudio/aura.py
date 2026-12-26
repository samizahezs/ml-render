"""True Aura / «هاله‌ی واقعی» - wordless Minecraft short, ~40.6 s @ 30 fps, 1080x1920. Herobrine vs Entity 303; the BABY is the stake.
Script /workspace/work/aura/script.md, storyboard /workspace/work/aura/storyboard.md.
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 10 spp). PREVIEW=2 -> animatic res, only frames in aura_frames.json (round robin).
PREVIEW=3 -> BVH clip audit.  World: 1 block = 1 m, +Y north, +X east, ground top z 0; cell (i,j,k) = [i-.5,i+.5]x[j-.5,j+.5]x[k,k+1].
Golden hour: MC sun ~22.5 deg above the WEST horizon (light travels +X). Rigs face -Y at yaw 0; yaw 90 faces +X, 180 +Y, 270 -X.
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
random.seed(23)
sc = mc.fresh_scene()
sc.frame_start = 0
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

SHOT_LIST = [("bolt_h", 21), ("bolt_e", 21), ("axis", 45), ("flee", 42), ("alone", 33), ("h_aura", 42), ("e_aura", 42), ("cracks", 33),
             ("blocked", 42), ("clash", 27), ("reach", 36), ("collapse", 48), ("danger", 33), ("h_sees", 27), ("e_sees", 30),
             ("e_walks", 54), ("h_drops", 42), ("h_run", 36), ("rescue", 54), ("e_back", 27), ("window", 36), ("gift", 57),
             ("h_smile", 30), ("doors", 51), ("golem", 51), ("gather", 36), ("e_alone", 45), ("e_fade", 42), ("final", 135)]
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
WET = 0.9                     # rain-wet roughness on outdoor blocks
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

# ================================================================== WORLD: village square, houses N/S/E, sunken lava pool on the east half
def hnoise(i, j, s=0):
    return (math.sin(i * 12.9898 + j * 78.233 + s * 37.719) * 43758.5453) % 1.0
W = {}
SQ_X, SQ_Y = (-9, 9), (-10, 10)
LAVA_CELLS = [(i, j) for i in range(3, 7) for j in range(-3, 0)] + [(2, -2)]      # lava at k=-2 (surface z -1.125)
OPEN_LAVA = [(i, j) for i in range(4, 7) for j in range(-3, 0)]                  # visible from the start (no block above)
BREAK = {"B1": ((3, -2), "cobble"), "B2": ((3, -1), "cobble"), "B3": ((2, -2), "gravel")}   # breakable cells at k=-1 (separate objects)
RIM = [(i, j) for i in range(3, 8) for j in (-4, 0)] + [(7, j) for j in range(-3, 0)] + [(3, -3)]
LAVA_Z = -1.125
def in_square(i, j):
    return SQ_X[0] <= i <= SQ_X[1] and SQ_Y[0] <= j <= SQ_Y[1]
for i in range(-34, 35):
    for j in range(-34, 35):
        if in_square(i, j):
            W[(i, j, -1)] = "path" if hnoise(i, j, 9) < 0.22 else "gravel"
        else:
            W[(i, j, -1)] = "grass"
        W[(i, j, -2)] = "dirt"
# streets: north gap (x -2..2, y 11..34), south gap, east street to H5's door
for j in list(range(11, 35)) + list(range(-34, -10)):
    for i in range(-1, 2):
        W[(i, j, -1)] = "path" if hnoise(i, j, 2) < 0.75 else "gravel"
for i in range(10, 12):
    for j in (2, 3, 4):
        W[(i, j, -1)] = "path"
# the pool: stone walls/bed, cobblestone rim, lava cells left empty in W (lava = emissive plane)
for (i, j) in LAVA_CELLS:
    W.pop((i, j, -2), None)
    W[(i, j, -3)] = "stone"
    for (di, dj) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = (i + di, j + dj)
        if nb not in LAVA_CELLS:
            W[(nb[0], nb[1], -2)] = "stone"
for (i, j) in OPEN_LAVA:
    W.pop((i, j, -1), None)
for (i, j) in RIM:
    W[(i, j, -1)] = "cobble"
for k_, ((i, j), bt) in BREAK.items():
    W.pop((i, j, -1), None)

DOORS = {}          # name -> dict(hinge world, yaw, door cell, front normal)
WINDOWS = {}
HOUSE_YAW = {}
def _tr(O, yaw, lx, ly):
    c, s = round(math.cos(R(yaw))), round(math.sin(R(yaw)))
    return (O[0] + lx * c - ly * s, O[1] + lx * s + ly * c)
def house(name, O, yaw, h=4, wall="oak_planks"):
    """7 wide x 5 deep house in local coords (x -3..3, y -4..0), door at local (0,0) on the front wall (local +Y face), windows at x +-2."""
    HOUSE_YAW[name] = yaw
    for lx in range(-3, 4):
        for ly in range(-4, 1):
            edge = lx in (-3, 3) or ly in (-4, 0)
            corner = lx in (-3, 3) and ly in (-4, 0)
            x, y = _tr(O, yaw, lx, ly)
            for z in range(0, h):
                if edge:
                    W[(x, y, z)] = "oak_log" if corner else ("cobble" if z == 0 else wall)
            W[(x, y, -1)] = "spruce_planks"
    for s_ in range(0, 3):
        for lx in range(-4, 5):
            for ly in range(-5 + s_, 2 - s_):
                x, y = _tr(O, yaw, lx, ly)
                W[(x, y, h + s_)] = "spruce_planks" if s_ < 2 or ly in (-3, -1) else "dark_planks"
    for lx in range(-4, 5):
        x, y = _tr(O, yaw, lx, -2)
        W[(x, y, h + 3)] = "dark_planks"
    dx, dy = _tr(O, yaw, 0, 0)
    W.pop((dx, dy, 0), None); W.pop((dx, dy, 1), None)
    hx, hy = _tr(O, yaw, -0.5, 0.5)
    nx, ny = _tr((0, 0), yaw, 0, 1)
    DOORS[name] = {"hinge": (hx, hy), "yaw": yaw, "cell": (dx, dy), "n": (nx, ny)}
    for wx in (-2, 2):
        x, y = _tr(O, yaw, wx, 0)
        W.pop((x, y, 1), None)
        WINDOWS[f"{name}_{wx}"] = {"cell": (x, y), "yaw": yaw, "O": O, "lx": wx}
house("H1", (-6, 11), 180)          # north-west: the baby's home (+ the villagers who flee)
house("H2", (6, 11), 180)
house("H3", (-6, -11), 0)
house("H4", (6, -11), 0)
house("H5", (12, 3), 90)            # east, faces WEST (sun into its windows): the witness house
# bell on a post (meeting point, west half)
BELL_C = V((-5.5, 3.0, 0.0))
for z in range(0, 3):
    W[(-7, 3, z)] = "spruce_log"; W[(-4, 3, z)] = "spruce_log"
for x in (-7, -6, -5, -4):
    W[(x, 3, 3)] = "spruce_planks"
# hay + a composter-ish barrel corner (decor away from every path)
for (x, y) in ((-9, 7), (-9, 8), (-8, 8)):
    W[(x, y, 0)] = "hay"
for (x, y) in ((9, 8), (9, 9)):
    W[(x, y, 0)] = "hay"
# trees: north, south, east only (nothing tall west of the square: low west sun)
TREES = [(-12, 21, 6), (4, 22, 6), (14, 19, 5), (21, 9, 6), (22, -7, 5), (15, -20, 6), (-3, -22, 5), (-14, -21, 6), (25, 15, 6),
         (19, -15, 6), (-20, 24, 5), (10, 27, 6), (27, 2, 6), (8, -27, 6)]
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
    tree(tx, ty, 0, th)
def w_outer(nb):
    return nb[2] < -3 or abs(nb[0]) > 34 or abs(nb[1]) > 34
world = vox(W, "World", skip_outer=w_outer)
def solid_at(x, y, z):
    return W.get((int(round(x)), int(round(y)), int(math.floor(z)))) not in (None, "oak_leaves")

def busy(i, j):
    return in_square(i, j) or W.get((i, j, -1)) != "grass" or (i, j, 0) in W or abs(i) <= 2
GRASS_PTS, FLOWERS = [], {"poppy": [], "dandelion": [], "cornflower": [], "oxeye_daisy": [], "azure_bluet": []}
for i in range(-30, 31):
    for j in range(-30, 31):
        if busy(i, j):
            continue
        r = hnoise(i, j, 3)
        if r < 0.3:
            GRASS_PTS.append((i + hnoise(i, j, 4) * 0.4 - 0.2, j + hnoise(i, j, 5) * 0.4 - 0.2, 0.0))
        elif r < 0.34:
            FLOWERS[list(FLOWERS)[int(hnoise(i, j, 6) * 5)]].append((i, j, 0.0))
cross_batch("Grass", "block/short_grass.png", GRASS_PTS, 1.0, tint=mc.GRASS_TINT)
for k, pts in FLOWERS.items():
    cross_batch("Flower_" + k, f"block/{k}.png", pts, 1.0)

# ---- lava: emissive plane per cell (first frame of the strip), warm light from the pool
LAVA_M = tex_mat("block/lava_still.png", alpha=False, emission=2.6, vfrac=1 / 20, rough=0.6, key="lava")
LAVA_OB = {}
for (i, j) in LAVA_CELLS:
    LAVA_OB[(i, j)] = plane(f"Lava_{i}_{j}", i - 0.5, j - 0.5, i + 0.5, j + 0.5, LAVA_Z, LAVA_M)
    _uv = LAVA_OB[(i, j)].data.uv_layers[0]
    for _k, _c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        _uv.data[_k].uv = (_c[0], 1 - 1 / 20 + _c[1] / 20)
def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
LAVA_GLOW = area("LavaGlow", (5.0, -2.0, -0.6), 3.0, 380, (1.0, 0.45, 0.12), look=(5.0, -2.0, 3.0))   # shines UP out of the pool
LAVA_PT = mc.point_light((4.0, -1.8, 0.2), energy=100, color=mc.srgb((1.0, 0.5, 0.18)), name="LavaPt", size=1.0)

# ---- breakable cells (separate cube objects so they can crumble into the lava)
def cube_obj(name, cell, bt):
    i, j, k = cell
    mb_ = MB(name)
    mats = {f: _bmat(bt, f2) for f, f2 in (("up", "top"), ("down", "bottom"), ("north", "side"), ("south", "side"), ("east", "side"), ("west", "side"))}
    mb_.add((0, 0, 0), [((0, 0, 0), (16, 16, 16), {f: (m, None) for f, m in mats.items()})])
    o = mb_.build(origin=(0, 0, 0)); o.location = (i, j, k)
    return o
BREAK_OB = {k: cube_obj("Break_" + k, (c[0], c[1], -1), bt) for k, (c, bt) in BREAK.items()}

# ---- doors (2-block oak door, hinge on the local west edge, at the outer face); open swings OUT (+100 local)
M_DOOR_B = tex_mat("block/oak_door_bottom.png", alpha=True, rough=0.6); M_DOOR_T = tex_mat("block/oak_door_top.png", alpha=True, rough=0.6)
DOOR_OB = {}
def okey(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.keyframe_insert("scale", frame=f)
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
def door(name, f, open_, dur=5):
    o = DOOR_OB[name]; y0 = DOORS[name]["yaw"]
    okey(o, f, rot=(0, 0, y0 + (0 if open_ else 100)))
    okey(o, f + dur, rot=(0, 0, y0 + (100 if open_ else 0)))
    EVENTS.append((f if open_ else f + dur, "door_open" if open_ else "door_close", {"name": name}))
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
    O_ = {"H1": (-6, 11), "H2": (6, 11), "H3": (-6, -11), "H4": (6, -11), "H5": (12, 3)}[hn]; yw = HOUSE_YAW[hn]
    a = _tr(O_, yw, 2.45, -3.45); b = _tr(O_, yw, -2.45, -3.45)
    quad4("Back_" + hn, [(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], 3.0), (a[0], a[1], 3.0)], WIN_BACK)
INTERIOR = {}
for hn, d in DOORS.items():
    O_ = {"H1": (-6, 11), "H2": (6, 11), "H3": (-6, -11), "H4": (6, -11), "H5": (12, 3)}[hn]
    p_ = _tr(O_, HOUSE_YAW[hn], 0, -2.0)
    INTERIOR[hn] = mc.point_light((p_[0], p_[1], 2.2), energy=60, color=mc.srgb((1.0, 0.7, 0.4)), name="Interior_" + hn, size=0.5)

# ---- bell (gold body hanging under the beam)
M_GOLD = tex_mat("block/gold_block.png", alpha=False, rough=0.3)
mbell = MB("Bell")
mbell.add((-5.5, 3, 2), [((5, 9, 5), (11, 15, 11), faces_all(M_GOLD)), ((4, 7, 4), (12, 9, 12), faces_all(M_GOLD))])
bell = mbell.build()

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

# ---- Entity 303 (original fan skin): off-white hood + hoodie, ash-grey face, crimson eyes, charcoal trousers, black shoes
OFF = (0xE4, 0xE4, 0xE4); FOLD = (0xBD, 0xBD, 0xBD); ASH = (0xB9, 0xB5, 0xAE); ASHD = (0x8E, 0x8A, 0x84); CRIM = (0xFF, 0x2A, 0x2A)
CHAR = (0x2E, 0x2E, 0x33); SHOE = (0x14, 0x14, 0x16); DARK = (0x3A, 0x36, 0x34); TR = (0.0, 0.0, 0.0, 0.0)
_e = [((0, 0, 63, 63), TR),
      ((8, 0, 15, 7), OFF), ((16, 0, 23, 7), FOLD), ((0, 8, 7, 15), OFF), ((16, 8, 23, 15), OFF), ((24, 8, 31, 15), FOLD),   # hood top/bottom/sides/back
      ((8, 8, 15, 15), ASH), ((8, 8, 15, 8), OFF), ((8, 9, 15, 9), ASHD), ((8, 8, 8, 15), OFF), ((15, 8, 15, 15), OFF),       # face in the hood opening
      ((9, 11, 10, 11), DARK), ((13, 11, 14, 11), DARK),                                                                       # flat brows
      ((9, 12, 10, 12), CRIM), ((13, 12, 14, 12), CRIM), ((10, 14, 13, 14), DARK),                                             # eyes + mouth line
      ((16, 16, 39, 31), OFF), ((20, 20, 27, 31), OFF), ((21, 21, 21, 23), CRIM), ((26, 21, 26, 23), CRIM), ((20, 28, 27, 28), FOLD),  # hoodie
      ((40, 16, 55, 31), OFF), ((44, 30, 47, 31), ASH), ((32, 48, 47, 63), OFF), ((36, 62, 39, 63), ASH),                     # sleeves + hands
      ((0, 16, 15, 31), CHAR), ((0, 29, 15, 31), SHOE), ((16, 48, 31, 63), CHAR), ((16, 61, 31, 63), SHOE),                   # trousers + shoes
      ((40, 0, 47, 7), OFF), ((32, 8, 39, 15), OFF), ((48, 8, 55, 15), OFF), ((56, 8, 63, 15), FOLD),                         # hood OVERLAY (silhouette)
      ((40, 8, 47, 8), OFF), ((40, 8, 40, 13), OFF), ((47, 8, 47, 13), OFF)]
_e += [((x, 12, x, 12), CRIM) for x in (9, 10, 13, 14)]
_skin_from(_spx, W_, H_, _e, "entity303.png")
_skin_from([0.0] * len(_spx), W_, H_, [((x, 12, x, 12), CRIM) for x in (9, 10, 13, 14)], "entity303_glow.png")
ent = mc.steve("Entity303", skin="entity/player/entity303.png")
E_EM, E_EYEL = glow_rig(ent, "entity/player/entity303_glow.png", (1.0, 0.15, 0.12))
# 303 fade (alpha x value) for the dissolve at the end
_em = ent["head"].data.materials[0]; _ent_nt = _em.node_tree; _eb = _ent_nt.nodes["Principled BSDF"]
E_FADE = _ent_nt.nodes.new("ShaderNodeValue"); E_FADE.outputs[0].default_value = 1.0
_emul = _ent_nt.nodes.new("ShaderNodeMath"); _emul.operation = "MULTIPLY"
_al = [l for l in _ent_nt.links if l.to_socket == _eb.inputs["Alpha"]]
if _al:
    _ent_nt.links.new(_al[0].from_socket, _emul.inputs[0])
_ent_nt.links.new(E_FADE.outputs[0], _emul.inputs[1]); _ent_nt.links.new(_emul.outputs[0], _eb.inputs["Alpha"])
E_FADE.outputs[0].keyframe_insert("default_value", frame=0)
def eyes(rig, f, v, light=None):
    s_, lt = (H_EM, H_EYEL) if rig is hero else (E_EM, E_EYEL)
    s_.default_value = v; s_.keyframe_insert("default_value", frame=f)
    lt.data.energy = (light if light is not None else v * 0.35); lt.data.keyframe_insert("energy", frame=f)

_SK = (0xAA, 0x72, 0x59); _SKD = (0x9B, 0x63, 0x49); _BR = (0x2B, 0x1E, 0x0D); _MO = (0x42, 0x1D, 0x0A)
def _px_edits(rows, cmap=None):
    cmap = cmap or {"B": _BR, "M": _MO, "S": _SK, "D": _SKD}
    out = []
    for y, row in rows.items():
        for i, ch in enumerate(row):
            if ch in cmap:
                out.append(((8 + i, y), cmap[ch]))
    return out
HERO_FACES = face_variants(hero, "entity/player/herobrine.png", "entity/player", {
    "stern": _px_edits({10: "SBSSSSBS", 11: "SSBSSBSS"}),                                     # inner brow ends low = stern
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSSSSSS", 15: "SSMMMMSS"}),
    "smile": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SDSSSSDS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),
    "worry": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS"}),
})
_E303 = {"A": ASH, "D": DARK, "K": ASHD}
ENT_FACES = face_variants(ent, "entity/player/entity303.png", "entity/player", {
    "smirk": _px_edits({10: ".DD.....", 11: ".AA..DD.", 13: ".AAAA.D.", 14: ".ADDDA.."}, _E303),   # one brow up, lopsided mouth (corner up)
    "confused": _px_edits({10: ".DD..DD.", 11: ".AA..AA.", 14: ".AADDAA."}, _E303),
    "grim": _px_edits({11: ".AD..DA.", 10: ".D....D."}, _E303),
})
def face(rig, f, which=None):
    D = HERO_FACES if rig is hero else ENT_FACES
    for k_, s_ in D.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)

baby = mc.villager("Baby", baby=True, profession=None)
vA = mc.villager("VillagerA", profession="farmer")
vB = mc.villager("VillagerB", profession="librarian")
vC = mc.villager("VillagerC", profession="cleric")
vW = mc.villager("VillagerW", profession="mason")        # the witness in H5's window
for v_ in (vA, vB, vC, vW):
    v_.root.scale = (0.92,) * 3
golem = mc.iron_golem("Golem", crack="low")
RIGS = [hero, ent, baby, vA, vB, vC, vW, golem]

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

# ================================================================== aura particles (cube spirals) + ground cracks + shockwave ring
AURA_W = flat_mat("AuraWhite", (0.78, 0.95, 1.0), emission=5.0)
AURA_R = flat_mat("AuraRed", (1.0, 0.12, 0.1), emission=4.5)
def aura(rig, f0, f1, mat, n=16, r=0.55, h=2.3, period=40, size=0.07, fade_from=None, seed=1):
    """cube particles rising in a helix around the rig (parented to its root): scale 0 outside [f0, f1]."""
    rnd = random.Random(seed)
    for q in range(n):
        o = box("Aura", (1, 1, 1), mat, (0, 0, 0), origin_bottom=False); o.parent = rig.root
        ph = rnd.random(); r_ = r * rnd.uniform(0.75, 1.2); s_ = size * rnd.uniform(0.6, 1.3); spd = rnd.uniform(0.8, 1.25)
        a0 = rnd.uniform(0, 6.283)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f0 - 1)
        for f in range(f0, f1 + 1, 2):
            t = ((f - f0) / period * spd + ph) % 1.0
            a = a0 + t * 6.283 * 1.3
            o.location = (math.cos(a) * r_, math.sin(a) * r_, 0.1 + t * h)
            k = min(1.0, t / 0.12, (1 - t) / 0.12)
            if fade_from is not None and f >= fade_from:
                k *= max(0.0, 1 - (f - fade_from) / 12)
            if f + 2 > f1:
                k = 0.0
            o.scale = (s_ * k,) * 3; o.rotation_euler = (t * 7, t * 5, 0)
            for p_ in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(p_, frame=f)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f1 + 1)
        ATTACHED.setdefault(rig.name + "_aura", []).append(o)

def crack_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = mc._img("block/destroy_stage_4.png"); t.interpolation = "Closest"
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs["Emission Color"].default_value = (*mc.srgb(col), 1); b.inputs["Emission Strength"].default_value = strength
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    L.new(t.outputs["Alpha"], gt.inputs[0]); L.new(gt.outputs[0], b.inputs["Alpha"])
    try:
        m.blend_method = "HASHED"; m.shadow_method = "NONE"
    except Exception:
        pass
    return m, b.inputs["Emission Strength"]
CRACK_W, CRACK_W_EM = crack_mat("CrackWhite", (0.75, 0.95, 1.0), 3.5)
CRACK_R, CRACK_R_EM = crack_mat("CrackRed", (1.0, 0.13, 0.1), 3.5)
CRACK_D, CRACK_D_EM = crack_mat("CrackDark", (1.0, 0.13, 0.1), 0.0)       # unlit (plain) cracks on the doomed cell
def crack_tile(name, x, y, z, mat, rot=0, size=1.0, parent=None):
    o = plane(name, -size / 2, -size / 2, size / 2, size / 2, 0.0, mat)
    o.location = (x, y, z); o.rotation_euler = (0, 0, R(rot))
    o.visible_shadow = False
    if parent is not None:
        o.parent = parent; o.location = (x - parent.location[0], y - parent.location[1], z - parent.location[2])
    return o
CRACKS = []
def crack_at(x, y, f, mat, z=0.004, parent=None, layers=2, seed=0):
    out = []
    for q in range(layers):
        o = crack_tile("Crack", x, y, z + q * 0.002, mat, rot=90 * ((seed + q) % 4), parent=parent)
        hide(o, 0, True); hide(o, f, False); out.append(o)
    CRACKS.extend(out)
    return out
def crack_patch(cx, cy, f, mat, seed=0):
    out = []
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if abs(dx) == 2 and abs(dy) == 2:
                continue
            out += crack_at(cx + dx, cy + dy, f + 2 * (abs(dx) + abs(dy)), mat, seed=seed + dx * 3 + dy)
    return out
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

# ================================================================== SKY: golden hour, clear, real MC clouds; low sun in the WEST
world_sky = bpy.data.worlds.new("Sky"); sc.world = world_sky; world_sky.use_nodes = True
wn = world_sky.node_tree.nodes; wl = world_sky.node_tree.links
bg = wn["Background"]
tcw = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
wl.new(tcw.outputs["Generated"], sep.inputs[0]); wl.new(sep.outputs["Z"], mr.inputs[0])
mr.inputs[1].default_value = -0.02; mr.inputs[2].default_value = 0.55
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (*mc.srgb((1.0, 0.72, 0.48)), 1)          # warm horizon
ramp.color_ramp.elements[1].color = (*mc.srgb((0.36, 0.56, 0.9)), 1)          # blue zenith
ramp.color_ramp.elements[1].position = 1.0
_mid = ramp.color_ramp.elements.new(0.35); _mid.color = (*mc.srgb((0.72, 0.74, 0.86)), 1)
wl.new(mr.outputs[0], ramp.inputs[0]); wl.new(ramp.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 1.0
SKY_STR = bg.inputs[1]
SUN_ROT = (67.5, 0, -90)               # light travels +X, 22.5 deg above the west horizon
SUN = mc.sun(rot=SUN_ROT, energy=3.6, color=(1.0, 0.8, 0.56), name="Sun")
SUN.data.angle = R(2.0)
def sun_key(f, e=None, col=None):
    if e is not None:
        SUN.data.energy = e; SUN.data.keyframe_insert("energy", frame=f)
    if col is not None:
        SUN.data.color = mc.srgb(col); SUN.data.keyframe_insert("color", frame=f)
SKY_FILL = area("SkyFill", (0.0, 0.0, 14.0), 30.0, 900, (0.55, 0.65, 0.95), look=(0.0, 0.0, 0.0))     # soft cool sky bounce on the square
# sun disc (MC sun is a square) low in the west, inside the 100 m clip
_si = bpy.data.images.new("sun16", 16, 16, alpha=True); _sp = []
for _y in range(16):
    for _x in range(16):
        edge = _x in (0, 1, 14, 15) or _y in (0, 1, 14, 15)
        c = (1.0, 0.78, 0.35) if edge else (1.0, 0.95, 0.7)
        _sp += [c[0], c[1], c[2], 1.0]
_si.pixels = _sp
SUN_Q = bpy.data.materials.new("SunQ"); SUN_Q.use_nodes = True
_qn = SUN_Q.node_tree; _qn.nodes.remove(_qn.nodes["Principled BSDF"])
_qt = _qn.nodes.new("ShaderNodeTexImage"); _qt.image = _si; _qt.interpolation = "Closest"
_qe = _qn.nodes.new("ShaderNodeEmission"); _qe.inputs[1].default_value = 9.0; _qn.links.new(_qt.outputs["Color"], _qe.inputs[0])
_qn.links.new(_qe.outputs[0], _qn.nodes["Material Output"].inputs[0])
sun_disc = sprite("SunDisc", SUN_Q, 7.0)
sun_disc.visible_shadow = False
sun_disc.location = (-80.0, 0.0, 33.0)

# real MC clouds: mesh from clouds.png (12 m cells, 4 m thick, face-culled), warm-lit underside
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cb = CLOUD.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.95, 0.92, 0.9)), 1)
cb.inputs["Roughness"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (*mc.srgb((1.0, 0.86, 0.74)), 1); cb.inputs["Emission Strength"].default_value = 0.75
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
CLOUDS = cloud_mesh("Clouds", [(i, j) for i in range(-8, 9) for j in range(-8, 9) if _cloud_px(i + 60, j + 40)], 44.0)
okey(CLOUDS, 0, loc=(0, 0, 0)); okey(CLOUDS, 1300, loc=(4.0, 0, 0))

# ================================================================== lightning (the rivals' summoning bolts: no storm, so no rain)
BOLT_MAT = bpy.data.materials.new("BoltMat"); BOLT_MAT.use_nodes = True
_bn = BOLT_MAT.node_tree; _bn.nodes.remove(_bn.nodes["Principled BSDF"])
_be = _bn.nodes.new("ShaderNodeEmission"); _be.inputs[0].default_value = (0.78, 0.86, 1.0, 1); _be.inputs[1].default_value = 30
_bn.links.new(_be.outputs[0], _bn.nodes["Material Output"].inputs[0])
FLASH_SUN = mc.sun(rot=(30, 0, 180), energy=0.0, color=(0.62, 0.74, 1.0), name="BoltSun")
FLASH_SUN.data.angle = R(0.6)
def lkey(lt, f, e):
    lt.data.energy = e; lt.data.keyframe_insert("energy", frame=f)
def bolt(frame, target, height=40, life=3, seed=0, flash=6000, sun=3.0, sun_rot=None):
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
    for ff, e in [(frame - 1, 0), (frame, flash), (frame + 1, flash * 0.3), (frame + 2, flash * 0.7), (frame + life + 2, 0), (nxt, 0)]:
        lkey(fl, ff, e)
    if sun_rot:
        FLASH_SUN.rotation_euler = [R(a) for a in sun_rot]; FLASH_SUN.keyframe_insert("rotation_euler", frame=frame - 1)
    for ff, e in [(frame - 1, 0.0), (frame, sun), (frame + 1, sun * 0.2), (frame + 2, sun * 0.65), (frame + 3, 0.0)]:
        lkey(FLASH_SUN, ff, e)
    EVENTS.append((frame, "thunder", {"near": True}))

# ================================================================== per-shot lights (keyed constant per shot) + camera + compositor
def spot(name):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.spot_size = R(60); l.spot_blend = 0.9; l.shadow_soft_size = 0.5
    return link(bpy.data.objects.new(name, l))
KEY, FILL = spot("Key"), spot("Fill")
CAM_FILL = mc.point_light((0, 0, -50), energy=0, color=mc.srgb((0.85, 0.88, 1.0)), name="CamFill", size=1.5)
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

# ================================================================== STORY (v1 with the user-approved change: the BABY is the stake)
HP0 = V((0.0, 6.8, 0.0)); EP0 = V((0.0, -6.8, 0.0))
B_PLAY = V((2.7, 0.5, 0.0))
B_EDGE0 = V((2.05, -1.95, 0.0))         # on the gravel cell B3 (2,-2), the cobble rim B1 (3,-2) behind it, lava beyond
B_TEETER = V((2.36, -1.95, 0.0))        # heels at the new edge (x 2.5) once the rim is gone
B_SAFE = V((1.35, -1.9, 0.0))           # cell (1,-2): pulled clear before B3 drops
B_GIFT = V((1.14, -1.29, 0.0))           # cell (1,-1): it steps up to him to give the poppy
KP = V((1.95, -1.15, 0.0))              # Herobrine kneels on cell (2,-1) (knees + shins behind him, away from the edge)
RUN_END = V((1.72, -0.62, 0.0))
E_STOP = V((-1.2, 2.4, 0.0)); E_BACK = V((-1.55, 2.78, 0.0))
HS = V((1.4, -0.5, 0.0))                # Herobrine standing spot after the rescue
G0 = V((9.3, -2.6, 0.0)); G1 = V((8.6, 1.4, 0.0)); G2 = V((6.3, 1.7, 0.0)); G3 = V((3.06, 2.03, 0.0)); G4 = V((2.46, 2.08, 0.0))
DOOR_H1_OUT = V((-6.10, 9.55, 0.0)); DOOR_H1_IN = V((-6.10, 12.35, 0.0))
WPT1 = V((-5.6, 4.6, 0.0)); WPT2 = V((-4.6, -0.4, 0.0))
VA_T = V((-0.3, -2.3, 0.0)); VB_T = V((2.02, 0.75, 0.0)); VC_T = V((0.3, -3.2, 0.0))
KNEEL = {"leg_l": (64, 0, 6), "leg_r": (64, 0, -6)}       # MC rigid legs: kneeling = legs angled back, hips low (head stays above the baby's)
KNEEL_DZ = -0.30

def leg_ang(h):
    """smallest back-tilt of the rigid MC legs so the leg box stays above the ground with the hips at height h."""
    for a in range(0, 90):
        if 0.75 * math.cos(R(a)) + 0.125 * math.sin(R(a)) <= h - 0.004:
            return a
    return 89
def kneel_move(f0, f1, p0, p1, dz0, dz1, yaw0, yaw1, body0, body1):
    """hips go down/up with the legs tilting exactly enough to clear the ground (dense keys)."""
    for ff in range(f0, f1 + 1):
        t = (ff - f0) / max(1, f1 - f0); u = t * t * (3 - 2 * t)
        dz = dz0 + (dz1 - dz0) * u; a = leg_ang(0.75 + dz + 0.018)
        root(hero, ff, loc=V(p0).lerp(V(p1), u) + V((0, 0, dz)), yaw=yaw0 + (yaw1 - yaw0) * u)
        hero.key(ff, leg_l=(a, 0, 6 * min(1, a / 30)), leg_r=(a, 0, -6 * min(1, a / 30)), body=(body0 + (body1 - body0) * u, 0, 0))
def pose(rig, f, **kw):
    rig.key(f, **kw)
def look(rig, f, tgt, hz=None, extra=(0, 0, 0), base_yaw=None, frm=None):
    if hz is None:
        hz = {"Baby": 0.78, "Golem": 2.4}.get(rig.name, 1.62 * (0.92 if rig.name.startswith("Villager") else 1.0))
    p, y = head_to(rig, tgt, hz=hz, base_yaw=base_yaw, frm=frm)
    rig.key(f, head=(p + extra[0], extra[1], y + extra[2]))
def head_pt(rig):
    return where(rig) + V((0, 0, {"Baby": 0.8, "Golem": 2.4}.get(rig.name, 1.6)))
HERO_HEAD = HP0 + V((0, 0, 1.62)); ENT_HEAD = EP0 + V((0, 0, 1.62))
BABY_HEAD_PLAY = B_PLAY + V((0, 0, 0.8))

# ---- items: the poppy (baby's arms socket, then Herobrine's right hand)
B_POP_S = socket(baby, "arms", "BabyPoppySock", (0.0, -2.5, -8.0), (43, 0, 0))
POPPY_B = item_obj("PoppyBaby", "block/poppy.png", 0.036, grip=(7.5, 14.0)); POPPY_B.parent = B_POP_S
H_POP_S = socket(hero, "arm_r", "HeroPoppySock", (-1, -0.5, -10.5), (90, 0, 0))
POPPY_H = item_obj("PoppyHero", "block/poppy.png", 0.022, grip=(7.5, 14.0)); POPPY_H.parent = H_POP_S
ATTACHED["Baby"] = [POPPY_B]; ATTACHED["Herobrine"] = [POPPY_H]
ALL_ITEMS = [POPPY_B, POPPY_H]

# ================================================================== initial state
for r_ in RIGS:
    rest(r_, 0)
root(hero, 0, loc=HP0, yaw=0); root(ent, 0, loc=EP0, yaw=180)
root(baby, 0, loc=B_PLAY, yaw=270)
VA0, VB0, VC0 = V((-4.35, 4.0, 0)), V((-6.7, 4.25, 0)), V((-5.3, 1.55, 0))
root(vA, 0, loc=VA0, yaw=yaw_to(VA0, BELL_C)); root(vB, 0, loc=VB0, yaw=yaw_to(VB0, BELL_C)); root(vC, 0, loc=VC0, yaw=yaw_to(VC0, BELL_C))
root(vW, 0, loc=(12.78, 1.0, 0.0), yaw=270)
root(golem, 0, loc=G0, yaw=270)
hide(hero, 0, True); hide(ent, 0, True); hide(vW, 0, True)
hide(POPPY_B, 0, False); hide(POPPY_H, 0, True)
face(hero, 0, "stern"); face(ent, 0, None)
eyes(hero, 0, 7.0); eyes(ent, 0, 6.0)
E_FADE.outputs[0].default_value = 1.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=0)
for m_, s_, v_ in ((CRACK_W, CRACK_W_EM, 3.5), (CRACK_R, CRACK_R_EM, 3.5)):
    s_.default_value = v_; s_.keyframe_insert("default_value", frame=0)
sun_key(0, 3.6, (1.0, 0.8, 0.56)); grade(0, (0.98, 1.0, 1.05))
baby.key(0, arms=(-43, 0, 0))

# ---------------- 1 BOLT_H (0.7 s): bolt hits the north street; Herobrine stands in the smoke, white eyes
f = S("bolt_h")
bolt(f + 2, (HP0.x, HP0.y, 0.0), seed=3, sun=3.2, sun_rot=(35, 0, 200))
hide(hero, f + 3, False); hide(POPPY_H, f + 3, True)
smoke(f + 3, HP0 + V((0, 0, 0.2)), n=6, size=0.5); smoke(f + 5, HP0 + V((0.4, 0.2, 0.6)), n=4, size=0.45)
burst(f + 2, HP0 + V((0, 0, 0.3)), 14, AURA_W, spread=2.0, up=3.0, size=0.08, life=14, seed=4)
shake(f + 2, 4, 0.05)
pose(hero, f, head=(-4, 0, 0))
A1, L1 = fcam(HP0 + V((0, 0, 1.25)), 252, 4.8, 20, dz=-0.65)
shot("bolt_h", A1, L1 + V((0, 0, 0.6)), *push(A1, L1 + V((0, 0, 0.6)), 0.05), lens0=20)
cam_fill("bolt_h", A1 + V((0, 0, 0.5)), 60)

# ---------------- 2 BOLT_E (0.7 s): the second bolt hits the south street: Entity 303, hood, crimson eyes
f = S("bolt_e")
bolt(f + 2, (EP0.x, EP0.y, 0.0), seed=7, sun=3.2, sun_rot=(35, 0, 20))
hide(ent, f + 3, False)
smoke(f + 3, EP0 + V((0, 0, 0.2)), n=6, size=0.5); smoke(f + 5, EP0 + V((-0.4, -0.2, 0.6)), n=4, size=0.45)
burst(f + 2, EP0 + V((0, 0, 0.3)), 14, AURA_R, spread=2.0, up=3.0, size=0.08, life=14, seed=8)
shake(f + 2, 4, 0.05)
pose(ent, f, head=(-4, 0, 0))
A2, L2 = fcam(EP0 + V((0, 0, 1.25)), 72, 4.8, 20, dz=-0.65)
shot("bolt_e", A2, L2 + V((0, 0, 0.6)), *push(A2, L2 + V((0, 0, 0.6)), 0.05), lens0=20)
cam_fill("bolt_e", A2 + V((0, 0, 0.5)), 60)
eyes(hero, S("axis"), 5.0); eyes(ent, S("axis"), 4.5)

# ---------------- 3 AXIS (1.5 s): high behind Herobrine's right shoulder down the axis: 303 far, the baby with its poppy, lava pool
f = S("axis")
AXA = V((3.0, 3.2, 2.6)); AXL = V((2.5, -1.6, 0.35))   # v2: high over the baby from the hero side: baby + lava edge big, 303 far behind
shot("axis", AXA, AXL, *push(AXA, AXL, 0.06), lens0=28)
cam_fill("axis", AXA + V((0, 0, 0.5)), 40)
look(baby, f, HERO_HEAD, frm=B_PLAY); look(baby, f + 16, ENT_HEAD, frm=B_PLAY); look(baby, f + 34, HERO_HEAD, frm=B_PLAY)
for r_ in (vA, vB, vC):
    look(r_, f + 8, HERO_HEAD)
EVENTS.append((f + 10, "hmm", {"rig": "VillagerA"}))
# the villagers flee into H1 (the baby's home); the door shuts after the last one
def flee(r_, p0, f0, f_door, f_in):
    walk(r_, f0, f_door, p0, DOOR_H1_OUT, period=10, amp=40, arms=False, lean=6)
    okey(r_["arms"], f_door - 6, scale=(1, 1, 1)); okey(r_["arms"], f_door - 2, scale=(0.7, 1, 1))
    walk(r_, f_door, f_in, DOOR_H1_OUT, DOOR_H1_IN, yaw=180, period=10, amp=36, arms=False, lean=4)
    hide(r_, f_in + 1, True)
flee(vA, VA0, f + 20, S("flee") + 13, S("flee") + 25)
flee(vB, VB0, f + 24, S("flee") + 19, S("flee") + 31)
flee(vC, VC0, f + 28, S("flee") + 25, S("flee") + 37)
door("H1", S("flee") + 7, True, dur=5)
door("H1", S("flee") + 38, False, dur=3)
EVENTS.append((f + 22, "hmm_scared", {"rig": "VillagerB"}))

# ---------------- 4 FLEE (1.4 s): they run into H1, the 2-tall oak door slams
f = S("flee")
FLA, FLL = V((-2.7, 5.4, 1.45)), V((-6.0, 9.4, 1.0))
shot("flee", FLA, FLL, FLA + V((-0.1, 0.12, 0)), FLL, lens0=20)
cam_fill("flee", V((-3.6, 6.6, 2.4)), 160)

# ---------------- 5 ALONE (1.1 s): the baby alone in the middle, poppy at its chest, looks from 303 to Herobrine
f = S("alone")
look(baby, f, ENT_HEAD, frm=B_PLAY); look(baby, f + 12, ENT_HEAD, frm=B_PLAY); look(baby, f + 24, HERO_HEAD, frm=B_PLAY)
BAA, BAL = fcam(B_PLAY + V((0, 0, 0.8)), 196, 1.5, 30, dz=0.55)
shot("alone", BAA, BAL, *push(BAA, BAL, 0.06), lens0=24)
cam_fill("alone", BAA + V((0, 0, 0.4)), 30)
EVENTS.append((f + 6, "baby_hmm", None))

# ---------------- 6 H_AURA (1.4 s): Herobrine powers up (white-cyan cubes, glowing crack patch, eyes flare)
f = S("h_aura")
pose(hero, f, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(-2, 0, 0))
pose(hero, f + 10, arm_r=(-8, 18, 0), arm_l=(-8, -18, 0), head=(6, 0, 0))
eyes(hero, f + 8, 4.0); eyes(hero, f + 14, 6.5); eyes(hero, f + 22, 4.0)
aura(hero, f + 8, S("h_drops") + 30, AURA_W, seed=11, fade_from=S("h_drops") + 8)
crack_patch(HP0.x, HP0.y, f + 10, CRACK_W, seed=1)
EVENTS.append((f + 8, "power_up", {"who": "hero"}))
HAA, HAL = fcam(HP0 + V((0, 0, 1.45)), 250, 2.7, 24, dz=-0.35)
shot("h_aura", HAA, HAL, *push(HAA, HAL, 0.1), lens0=22)
cam_fill("h_aura", HAA + V((0, 0, 0.6)), 40)

# ---------------- 7 E_AURA (1.4 s): 303 answers in crimson, smirks
f = S("e_aura")
pose(ent, f, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(-2, 0, 0))
pose(ent, f + 10, arm_r=(-8, 18, 0), arm_l=(-8, -18, 0), head=(6, 0, 4))
eyes(ent, f + 8, 4.0); eyes(ent, f + 14, 6.0); eyes(ent, f + 22, 4.0)
face(ent, f + 22, "smirk")
aura(ent, f + 8, S("e_fade") + 30, AURA_R, seed=12, fade_from=S("e_fade") + 12)
crack_patch(EP0.x, EP0.y, f + 10, CRACK_R, seed=2)
EVENTS.append((f + 8, "power_up", {"who": "ent"}))
pose(ent, f + 30, head=(4, 0, 10)); pose(ent, E("e_aura"), head=(4, 0, 10))
EAA, EAL = fcam(EP0 + V((0, 0, 1.45)), 70, 2.7, 24, dz=-0.35)
shot("e_aura", EAA, EAL, *push(EAA, EAL, 0.1), lens0=22)
cam_fill("e_aura", EAA + V((0, 0, 0.6)), 40)

# ---------------- 8 CRACKS (1.1 s): top-down: two thin glowing crack lines race from the auras along x = 0 toward the centre
LINE_W = flat_mat("CrackLineW", (0.8, 0.97, 1.0), emission=7.0)
LINE_R = flat_mat("CrackLineR", (1.0, 0.16, 0.1), emission=7.0)
LINE_OBS = {"W": [], "R": []}
for _m in (LINE_W, LINE_R):
    _m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
def _front_frame(d):
    """frame at which the crack front is d metres from its patch edge (y 4.3): races in the top-down shot, creeps, then meets at the clash."""
    if d <= 2.4:
        return S("cracks") + 4 + d / 2.4 * 26.0           # 4.3 -> 1.9 over 26 frames (top-down shot)
    if d <= 2.6:
        return S("cracks") + 30 + (d - 2.4) / 0.2 * 16.0  # creeps 1.9 -> 1.7 (the flash in front of the baby is at S("blocked") + 13)
    return S("blocked") + 13 + (d - 2.6) / 1.7 * 31.0    # 1.7 -> 0 at the clash
def crack_line(sgn, mat, key, seed):
    rnd = random.Random(seed)
    y0 = 4.3; n = 22; pts = [V((0.0, sgn * y0, 0.0))]
    for i in range(1, n + 1):
        yy = y0 * (1 - i / n)
        xx = 0.0 if i == n else rnd.uniform(-0.2, 0.2)
        pts.append(V((xx, sgn * yy, 0.0)))
    tip = box("CrackTip", (1, 1, 1), mat, pts[0], origin_bottom=False); tip.scale = (0, 0, 0)
    tip.keyframe_insert("scale", frame=_front_frame(0) - 1)
    for i in range(n):
        a_, b_ = pts[i], pts[i + 1]; d_ = b_ - a_
        fi = int(round(_front_frame(y0 * i / n)))
        w_ = 0.13 - 0.05 * i / n
        o = box("CrackLine", (w_, d_.length + 0.04, 0.012), mat, (a_ + b_) * 0.5 + V((0, 0, 0.006)))
        o.rotation_euler = (0, 0, math.atan2(-d_.x, d_.y)); o.visible_shadow = False
        hide(o, 0, True); hide(o, fi, False); LINE_OBS[key].append(o)
        tip.location = a_ + V((0, 0, 0.08)); tip.scale = (0.16, 0.16, 0.16)
        tip.keyframe_insert("location", frame=fi); tip.keyframe_insert("scale", frame=fi)
        if i % 4 == 2:            # short side branches
            ang = math.atan2(-d_.x, d_.y) + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.0)
            L2 = rnd.uniform(0.25, 0.45)
            br = box("CrackLine", (0.06, L2, 0.012), mat, a_ + V((-math.sin(ang) * L2 / 2, math.cos(ang) * L2 / 2, 0.006)))
            br.rotation_euler = (0, 0, ang); br.visible_shadow = False
            hide(br, 0, True); hide(br, fi + 2, False); LINE_OBS[key].append(br)
    fe = int(round(_front_frame(y0)))
    tip.location = pts[-1] + V((0, 0, 0.08)); tip.keyframe_insert("location", frame=fe)
    tip.scale = (0, 0, 0); tip.keyframe_insert("scale", frame=fe + 1)
crack_line(1, LINE_W, "W", 41); crack_line(-1, LINE_R, "R", 43)
for _o in LINE_OBS["W"] + LINE_OBS["R"]:          # the racing energy lines end in the clash burst; the block cracks along x = 0 stay
    hide(_o, S("clash") + 2, True)
f = S("cracks")
for yy in (4, 3):
    fq = int(round(_front_frame(4.3 - yy)))
    crack_at(0, yy, fq, CRACK_W, seed=yy); crack_at(0, -yy, fq, CRACK_R, seed=yy + 5)
EVENTS.append((f + 6, "crackle", {"n": 6}))
CRA, CRL = V((0.9, -1.3, 8.2)), V((0.9, 0.25, 0.0))
shot("cracks", CRA, CRL, lens0=24)
cam_fill("cracks", V((0, 0, 0)) + V((0, 0, -50)), 0)
# the baby starts for home (north-west)
walk(baby, f + 14, f + 44, B_PLAY, V((1.1, 1.62, 0)), period=10, amp=30, arms=False, lean=2)

# ---------------- 9 BLOCKED (1.4 s): the white line shoots across in front of it: hop back, "no", it backs away
f = S("blocked")
walk(baby, f + 9, f + 14, V((1.1, 1.62, 0)), V((0.86, 1.88, 0)), period=10, amp=30, arms=False)
pose(baby, f, head=(0, 0, 0)); pose(baby, f + 13, head=(0, 0, 0))       # eyes on its path home (3/4 face to the lens)
look(baby, f + 16, V((0.0, 1.9, 0.0)), frm=V((0.86, 1.88, 0)), base_yaw=near(270, yaw_to(V((1.1, 1.62)), V((0.86, 1.88)))), extra=(-18, 0, 0))   # the crack: face to the lens
for k_, yy in enumerate((2, 1)):
    fq = f + 13 if yy == 2 else int(round(_front_frame(4.3 - yy)))
    crack_at(0, yy, fq, CRACK_W, seed=k_ + 9); crack_at(0, -yy, fq, CRACK_R, seed=k_ + 3)
burst(f + 13, V((0.05, 1.9, 0.1)), 10, AURA_W, spread=1.0, up=1.5, size=0.05, life=10, seed=21)
EVENTS.append((f + 13, "crack_hiss", None))
hop(baby, f + 16, V((0.86, 1.88, 0)), V((1.32, 1.4, 0)), h=0.3, dur=8)
# lands, turns to face the lens (west, toward the crack) on landing, shakes "no" facing us, then turns for the edge path
_P1 = V((1.32, 1.4, 0))
root(baby, f + 26, loc=_P1, yaw=256); root(baby, f + 27, loc=_P1, yaw=270)
root(baby, f + 29, loc=_P1, yaw=270); root(baby, f + 33, loc=_P1, yaw=270)
for fq, yy in ((f + 26, 22), (f + 29, -22), (f + 32, 16)):
    pose(baby, fq, head=(4, 0, yy))
EVENTS.append((f + 26, "baby_no", None))
pose(baby, f + 34, head=(0, 0, 0)); pose(baby, f + 38, head=(0, 0, 0))
BLA, BLL = V((-1.1, 1.45, 1.1)), V((1.0, 1.55, 0.5))
shot("blocked", BLA, BLL, *push(BLA, BLL, 0.05), lens0=26)
ck(f + 30, BLA.lerp(BLA.lerp(BLL, 0.05), 30 / 41), BLL, 26)
ck(E("blocked"), BLA.lerp(BLL, 0.05), V((1.2, 1.0, 0.5)), 26)
cam_fill("blocked", V((-0.6, 1.2, 1.7)), 40)
walk(baby, f + 36, S("clash") + 21, V((1.32, 1.4, 0)), B_EDGE0, period=8, amp=34, arms=False, lean=4)
root(baby, S("clash") + 21, loc=B_EDGE0); root(baby, S("clash") + 25, loc=B_EDGE0, yaw=270)

# ---------------- 10 CLASH (0.9 s): the lines meet in the middle: white + crimson burst, shockwave ring (shake)
f = S("clash")
crack_at(0, 0, f + 2, CRACK_W, seed=4); crack_at(0, 0, f + 2, CRACK_R, seed=6, layers=1)
burst(f + 2, V((0, 0, 0.4)), 22, AURA_W, spread=2.6, up=4.0, size=0.09, life=20, seed=31)
burst(f + 2, V((0, 0, 0.4)), 22, AURA_R, spread=2.6, up=4.0, size=0.09, life=20, seed=32)
RING_W = ring_mesh("RingW", AURA_W); RING_R = ring_mesh("RingR", AURA_R, 0.7, 0.85)
for o_, dz_ in ((RING_W, 0.06), (RING_R, 0.08)):
    hide(o_, 0, True); hide(o_, f + 2, False); hide(o_, f + 14, True)
    for k_ in range(0, 13, 2):
        okey(o_, f + 2 + k_, loc=(0, 0, dz_), scale=(0.3 + k_ * 0.75, 0.3 + k_ * 0.75, 1.0))
shake(f + 2, 5, 0.06)
EVENTS.append((f + 2, "clash", None))
CLA, CLL = V((-3.6, -4.4, 2.3)), V((0.7, -0.5, 0.4))
shot("clash", CLA, CLL, CLA + V((0.05, 0.25, 0)), CLL, lens0=20)
cam_fill("clash", V((-1.0, -8.5, 2.2)), 60)
look(baby, f + 24, V((0, 0, 0.5)), frm=B_EDGE0, base_yaw=270)

# ---------------- 11 REACH (1.2 s): a crack branch races from the burst to the baby's feet; the rim behind it lights up
f = S("reach")
crack_at(1, -1, f + 3, CRACK_R, seed=2)
B3_MAT, B3_EM = crack_mat("CrackB3", (1.0, 0.35, 0.25), 3.0)
crack_at(2, -2, f + 9, B3_MAT, z=0.004, parent=BREAK_OB["B3"], seed=5)
crack_at(3, -2, f + 13, CRACK_W, z=0.004, parent=BREAK_OB["B1"], seed=7)
crack_at(3, -1, f + 15, CRACK_R, z=0.004, parent=BREAK_OB["B2"], seed=1)
EVENTS.append((f + 3, "crackle", {"n": 4}))
look(baby, f, V((0, 0, 0.5)), frm=B_EDGE0, base_yaw=270)
pose(baby, f + 10, head=(38, 0, 0)); pose(baby, f + 24, head=(34, 0, 8)); pose(baby, E("reach"), head=(10, 0, 30))
RCA, RCL = V((-0.75, -1.15, 0.95)), V((3.6, -2.1, 0.45))
shot("reach", RCA, RCL, *push(RCA, RCL, 0.05), lens0=24)
cam_fill("reach", V((0.3, -0.6, 1.3)), 40)

# ---------------- 12 COLLAPSE (1.6 s): the rim crumbles into the lava; the baby skids back to the edge and teeters
f = S("collapse")
F_BRK = f + 8
def crumble(key, f0, seed=0):
    o_ = BREAK_OB[key]; c_ = V(o_.location) + V((0, 0, 0.5))
    hide(o_, f0, True)
    for ch in o_.children:
        hide(ch, f0, True)
    bt = BREAK[key][1]
    burst(f0, c_, 16, _bmat(bt, "side"), spread=1.2, up=1.6, size=0.16, life=22, gravity=11.0, floor=LAVA_Z - 0.3, seed=seed)
    smoke(f0 + 4, V((c_.x, c_.y, LAVA_Z + 0.05)), n=5, size=0.4)
    EVENTS.append((f0, "block_break", {"bt": bt})); EVENTS.append((f0 + 8, "lava_fizz", None))
crumble("B1", F_BRK, seed=41); crumble("B2", F_BRK + 2, seed=42)
# skid: heels slide to the new edge, body pitched back, arms jolt up (poppy still clutched)
walk(baby, F_BRK + 1, F_BRK + 9, B_EDGE0, B_TEETER, yaw=270, period=8, amp=14, arms=False, lean=0, sound=False)
pose(baby, F_BRK, body=(0, 0, 0), arms=(-43, 0, 0), head=(10, 0, 20))
pose(baby, F_BRK + 4, body=(-14, 0, 0), arms=(-66, 0, 0), head=(-6, 0, 0))
pose(baby, F_BRK + 9, body=(-20, 0, 0), arms=(-58, 0, 0), head=(-12, 0, 0))
EVENTS.append((F_BRK + 2, "baby_hurt_free_gasp", None))
WOB = [(-20, 0.0), (-13, 0.01), (-21, 0.0), (-15, -0.01)]
def wobble(f0, f1):
    q = 0
    for ff in range(f0, f1, 5):
        pt, dx_ = WOB[q % 4]; q += 1
        pose(baby, ff, body=(pt, 0, (q % 2) * 4 - 2))
        root(baby, ff, loc=B_TEETER + V((dx_, 0, 0)), yaw=270)
wobble(F_BRK + 12, S("rescue") + 18)
pose(baby, F_BRK + 16, head=(30, 0, 70)); pose(baby, F_BRK + 26, head=(36, 0, 72)); pose(baby, E("collapse"), head=(20, 0, 50))
crack_at(2, -2, F_BRK + 14, CRACK_D, z=0.008, parent=BREAK_OB["B3"], seed=3, layers=1)
EVENTS.append((F_BRK + 20, "lava_pop", None))
COA, COL = V((-0.6, 0.9, 1.9)), V((3.32, -1.95, 0.3))
shot("collapse", COA, COL, *push(COA, COL, 0.04), lens0=20)
cam_fill("collapse", V((0.6, 0.4, 2.0)), 50)
# the golem (across the lava) starts around the pool: too slow, and villagers' path-finding avoids lava
look(golem, F_BRK + 4, B_TEETER + V((0, 0, 0.6)))
walk(golem, F_BRK + 12, F_BRK + 12 + 200, G0, G1, period=30, amp=22, bob=0.03, lean=3, arm_amp=0.5)
walk(golem, F_BRK + 212, F_BRK + 212 + 116, G1, G2, period=30, amp=22, bob=0.03, lean=3, arm_amp=0.5)

# ---------------- 13 DANGER (1.1 s): CU: teetering at the edge, lava below; its own block cracks (countdown)
f = S("danger")
B3_EM.default_value = 3.0; B3_EM.keyframe_insert("default_value", frame=f)
for k_, ff in enumerate(range(f, S("rescue") + 18, 6)):
    B3_EM.default_value = 3.0 + k_ * 0.45 + (1.5 if k_ % 2 else 0.0); B3_EM.keyframe_insert("default_value", frame=ff)
crack_at(2, -2, f + 10, CRACK_D, z=0.010, parent=BREAK_OB["B3"], seed=6, layers=1)
pose(baby, f, head=(34, 0, 70)); pose(baby, f + 14, head=(30, 0, 66)); pose(baby, f + 22, head=(-4, 0, -6))
for k_ in range(3):
    burst(f + 4 + 9 * k_, V((3.0 + 0.3 * k_, -1.6 - 0.25 * k_, LAVA_Z + 0.05)), 5, flat_mat("LavaPop%d" % k_, (1.0, 0.55, 0.12), emission=8.0),
          spread=0.4, up=2.2, size=0.05, life=12, gravity=9.0, floor=LAVA_Z, seed=50 + k_)
    EVENTS.append((f + 4 + 9 * k_, "lava_pop", None))
DGA, DGL = fcam(B_TEETER + V((0, 0, 0.8)), 196, 1.55, 30, dz=0.2)
shot("danger", DGA, DGL, *push(DGA, DGL, 0.05), lens0=24)
cam_fill("danger", DGA + V((0, 0, 0.5)), 25)

# ---------------- 14 H_SEES (0.9 s): Herobrine sees the baby at the edge: eyes and head to it, brows tilt
f = S("h_sees")
pose(hero, f, head=(6, 0, 0), arm_r=(-8, 18, 0), arm_l=(-8, -18, 0))
look(hero, f + 6, B_TEETER + V((0, 0, 0.6)))
face(hero, f + 12, "worry")
HSA, HSL = fcam(HP0 + V((0, 0, 1.62)), 248, 1.6, 35, dz=-0.05)
shot("h_sees", HSA, HSL, lens0=24)
cam_fill("h_sees", HSA + V((0, 0, 0.5)), 35)

# ---------------- 15 E_SEES (1.0 s): 303 sees it too: glance, smirk widens
f = S("e_sees")
look(ent, f + 4, B_TEETER + V((0, 0, 0.6)))
face(ent, f + 4, "smirk")
pose(ent, f + 20, head=(4, 0, 0))
ESA, ESL = fcam(EP0 + V((0, 0, 1.62)), 40, 1.6, 35, dz=-0.05)
shot("e_sees", ESA, ESL, lens0=24)
cam_fill("e_sees", ESA + V((0, 0, 0.5)), 35)

# ---------------- 16 E_WALKS (1.8 s): 303 walks on toward Herobrine, past the teetering baby, head forward
f = S("e_walks")
pose(ent, f, arm_r=(-8, 18, 0), arm_l=(-8, -18, 0))
walk(ent, f - 4, f + 84, EP0, E_STOP, period=14, amp=32, lean=3, head=(2, 0, 0))
# he holds his spot to the cut (the walk keys from e_walks - 4 would carry him into the lens over the last frames)
root(ent, E("e_sees") - 3, loc=EP0); root(ent, E("e_sees"), loc=EP0)
pose(ent, E("e_sees") - 3, leg_l=(0, 0, 0), leg_r=(0, 0, 0)); pose(ent, E("e_sees"), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
pose(ent, f + 86, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(0, 0, 0))
EWA = V((1.0, 1.5, 1.4))   # v2: closer, dolly back + pan with 303 (both faces toward the lens)
ck(S("e_walks"), V((2.0, 0.3, 1.0)), V((1.65, -3.67, 0.69)), 20); ck(S("e_walks") + 26, V((0.8, 1.4, 1.0)), V((1.06, -2.59, 0.82)), 20)
ck(E("e_walks"), V((-0.5, 2.6, 1.0)), V((0.32, -1.31, 0.88)), 20); CAMS["e_walks"] = (V((2.0, 0.3, 1.0)), V((1.65, -3.67, 0.69)), 20)
cam_fill("e_walks", V((0.2, 0.4, 1.9)), 40)

# ---------------- 17 H_DROPS (1.4 s): Herobrine drops his aura: brows soften, glow dims, cubes stop, cracks go dark; the sun warms
f = S("h_drops")
face(hero, f + 6, "soft")
eyes(hero, f + 6, 4.0); eyes(hero, f + 18, 2.2)
pose(hero, f + 8, arm_r=(-8, 18, 0), arm_l=(-8, -18, 0)); pose(hero, f + 20, arm_r=(0, 0, 0), arm_l=(0, 0, 0))
CRACK_W_EM.default_value = 3.5; CRACK_W_EM.keyframe_insert("default_value", frame=f + 8)
CRACK_W_EM.default_value = 0.0; CRACK_W_EM.keyframe_insert("default_value", frame=f + 22)
_lw = LINE_W.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
_lw.default_value = 7.0; _lw.keyframe_insert("default_value", frame=f + 8); _lw.default_value = 0.0; _lw.keyframe_insert("default_value", frame=f + 22)
EVENTS.append((f + 8, "power_off", {"who": "hero"}))
sun_key(f, 3.6, (1.0, 0.8, 0.56)); sun_key(f + 30, 3.8, (1.0, 0.72, 0.45))
grade(f, (0.98, 1.0, 1.05)); grade(f + 20, (1.05, 1.0, 0.94))
look(hero, f, B_TEETER + V((0, 0, 0.6))); pose(hero, f + 34, head=(10, 0, 6)); pose(hero, E("h_drops") - 2, body=(10, 0, 0))
HDA, HDL = fcam(HP0 + V((0, 0, 1.5)), 247, 2.3, 26, dz=-0.3)
shot("h_drops", HDA, HDL, *push(HDA, HDL, 0.08), lens0=22)
cam_fill("h_drops", HDA + V((0, 0, 0.6)), 35)

# ---------------- 18 H_RUN (1.2 s): he sprints past his rival
f = S("h_run")
RUN_F1 = S("rescue") + 4
P_GRAB = V((2.2, -1.05, 0.0)); YAW_GR = 30.0          # sneak spot on cell (2,-1), off the cracking block B3
P_BACK = V((1.9, -0.31, 0.0))                          # where the pull ends (two steps back)
walk(hero, f, RUN_F1, HP0, P_GRAB, period=12, amp=48, bob=0.06, lean=14, arm_amp=1.0)
EVENTS.append((f + 2, "sprint", None))
look(ent, f, HERO_HEAD); pose(ent, f + 14, head=(0, 0, -30)); pose(ent, E("h_run"), head=(0, 0, -62))
RNA, RNL = V((-3.8, -0.4, 1.35)), V((-0.35, 3.95, 1.0))
RNA2, RNL2 = V((-5.2, 0.6, 1.35)), V((2.8, -0.6, 0.8))
shot("h_run", RNA, RNL, RNA2, RNL2, lens0=22)
cam_fill("h_run", V((-4.0, 2.0, 2.2)), 30)

# ---------------- 19 RESCUE (1.8 s): he stops at the edge in a SNEAK (MC: can't fall), reaches, grabs the baby, steps back pulling it - B3 falls in
f = S("rescue")
F_GRAB = f + 18; F_PULL = f + 32
root(hero, RUN_F1, loc=P_GRAB, yaw=near(yaw_of(hero), YAW_GR))
root(hero, RUN_F1 + 4, loc=P_GRAB, yaw=near(yaw_of(hero), YAW_GR))
pose(hero, RUN_F1, leg_l=(0, 0, 0), leg_r=(0, 0, 0), arm_l=(-10, 0, 0), arm_r=(-20, 0, 0), body=(8, 0, 0))
pose(hero, RUN_F1 + 6, body=(30, 0, 0), arm_l=(-6, 0, 0), arm_r=(-35, 0, 25), head=(-6, 0, 0))
EVENTS.append((RUN_F1 + 3, "kneel", None))
def grab_pt(bp):
    return V(bp) + V((0.01, 0.38, 0.72))     # beside the baby's crossed arms, on Herobrine's side
A_GRAB, _err = solve_arm(P_GRAB, YAW_GR, {"body": (30, 0, 0)}, grab_pt(B_TEETER), rz_rng=(-90, 90))
print("SOLVE grab", A_GRAB, round(_err, 3))
pose(hero, F_GRAB - 4, arm_r=(-47, 0, 31))
pose(hero, F_GRAB, arm_r=A_GRAB, body=(30, 0, 0))
look(hero, F_GRAB - 6, B_TEETER + V((0, 0, 0.75)), base_yaw=YAW_GR, frm=P_GRAB)
face(hero, F_GRAB - 10, "worry")
# pull: two steps back, body straightens, the hand keeps its hold (re-solved every 2 frames), the baby rides on it
D_PULL = P_BACK - P_GRAB
for ff in range(F_GRAB, F_PULL + 1, 2):
    t = (ff - F_GRAB) / (F_PULL - F_GRAB); u = t * t * (3 - 2 * t)
    rp = P_GRAB + D_PULL * u; bd = 30 - 18 * u
    bp_ = B_TEETER + D_PULL * u; bp_.z = 0.05 * math.sin(u * math.pi)
    ar, _e = solve_arm(rp, YAW_GR, {"body": (bd, 0, 0)}, grab_pt(bp_), rz_rng=(-90, 90))
    pose(hero, ff, arm_r=ar, body=(bd, 0, 0)); root(hero, ff, loc=rp, yaw=YAW_GR)
    root(baby, ff, loc=bp_, yaw=270)
    pose(baby, ff, body=(-20 * (1 - u), 0, 0), arms=(-58 * (1 - u) - 43 * u, 0, 0))
for ff, ll, lr in ((F_GRAB, 0, 0), (F_GRAB + 4, -10, 24), (F_GRAB + 8, 0, 0), (F_GRAB + 11, 22, -8), (F_PULL, 0, 0)):
    pose(hero, ff, leg_l=(ll, 0, 0), leg_r=(lr, 0, 0))
EVENTS.append((F_GRAB + 4, "step", {"rig": "Herobrine", "y": -0.8})); EVENTS.append((F_GRAB + 11, "step", {"rig": "Herobrine", "y": -0.5}))
BP_END = B_TEETER + D_PULL
EVENTS.append((F_GRAB, "grab", None)); EVENTS.append((F_PULL - 4, "baby_hmm", None))
crumble("B3", F_PULL + 4, seed=43)
pose(hero, F_PULL + 8, arm_r=(-14, 0, 4), body=(6, 0, 0)); pose(hero, F_PULL + 14, arm_r=(-4, 0, 0), body=(4, 0, 0))
look(hero, F_PULL + 6, BP_END + V((0, 0, 0.75)), base_yaw=YAW_GR, frm=P_BACK)
root(baby, F_PULL + 2, loc=BP_END, yaw=270)
pose(baby, F_PULL + 2, body=(0, 0, 0), arms=(-43, 0, 0))
look(baby, F_PULL + 4, V((3.0, -2.0, -0.6)), frm=BP_END, base_yaw=270)        # looks back at the hole
B_GIFT = V((2.02, -1.30, 0.0)); YAW_BG = yaw_to(B_GIFT, P_BACK)
root(baby, F_PULL + 12, loc=BP_END, yaw=270)
root(baby, F_PULL + 18, loc=B_GIFT, yaw=near(270, YAW_BG))
look(baby, F_PULL + 18, P_BACK + V((0, 0, 1.62)), frm=B_GIFT, base_yaw=near(270, YAW_BG))
# camera: south-south-west, both faces (he faces SSE, the baby faces W), the lava and the hole on the right
RSA, RSL = V((0.6, -3.68, 1.05)), V((2.33, -1.64, 0.9))
RSB, RSLB = V((0.67, -3.41, 1.05)), V((2.2, -1.24, 0.9))
shot("rescue", RSA, RSL, RSB, RSLB, lens0=24)
cam_fill("rescue", RSA + V((0, 0, 0.5)), 60)

# ---------------- 20 E_BACK (0.9 s): 303 stops, looks back over his right shoulder: confused
f = S("e_back")
root(ent, f, loc=E_STOP, yaw=180); root(ent, f + 6, loc=E_STOP, yaw=125)
look(ent, f + 8, P_BACK + V((0, 0, 0.9)), base_yaw=125, frm=E_STOP)
face(ent, f + 8, "confused")
eyes(ent, f + 10, 3.0); eyes(ent, f + 13, 4.5); eyes(ent, f + 16, 3.2); eyes(ent, f + 20, 4.2)
EVENTS.append((f + 10, "crackle_stutter", None))
EBA, EBL = fcam(E_STOP + V((0, 0, 1.62)), 330, 1.6, 35, dz=-0.05)
shot("e_back", EBA, EBL, lens0=24)
cam_fill("e_back", EBA + V((0, 0, 0.5)), 35)

# ---------------- 21 WINDOW (1.2 s): POV telephoto: a villager in H5's window saw it all
f = S("window")
hide(vW, f, False)
WIN_C = V((12.78, 1.0, 1.55))
look(vW, f, V((2.0, -1.0, 0.9))); pose(vW, f + 14, head=(4, 0, -8)); pose(vW, f + 24, head=(6, 0, 12))
EVENTS.append((f + 12, "hmm", {"rig": "VillagerW"}))
WNA = V((2.4, -0.6, 1.75))
shot("window", WNA, V((12.2, 1.0, 1.6)), WNA + V((0.15, 0.03, 0)), V((12.2, 1.0, 1.6)), lens0=110)
key_light("window", V((10.0, 1.0, 1.75)), WIN_C, 220, (1.0, 0.85, 0.65), size=40)
cam_fill("window", V((11.2, 1.0, 1.4)), 0)
hide(vW, E("window") + 1, True)

# ---------------- 22 GIFT (1.9 s): the baby, safe, holds its poppy out to him; he takes it: happy-villager sparkles
f = S("gift")
KROOT = P_BACK; KP = P_BACK; YAW_G = YAW_GR
root(hero, f, loc=P_BACK, yaw=YAW_G)
pose(hero, f, body=(4, 0, 0), arm_r=(-4, 0, 0), arm_l=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
root(baby, f, loc=B_GIFT, yaw=near(270, YAW_BG))
look(baby, f, P_BACK + V((0, 0, 1.62)), frm=B_GIFT, base_yaw=near(270, YAW_BG))
look(hero, f, B_GIFT + V((0, 0, 0.8)), base_yaw=YAW_G, frm=P_BACK)
F_OFFER = f + 8; F_TAKE = f + 28
okey(POPPY_B, f - 1, scale=(1, 1, 1)); okey(POPPY_B, f, scale=(1.3, 1.3, 1.3))   # the poppy reads bigger in its own shot only
pose(baby, F_OFFER, arms=(-43, 0, 0)); pose(baby, F_OFFER + 10, arms=(-80, 0, 0))
EVENTS.append((F_OFFER + 6, "baby_hmm", None))
POP_PT = fk("villager", B_GIFT, near(270, YAW_BG), {"arms": (-80, 0, 0)}, "arms", (0.0, -2.5, -8.0), scale=0.5)
_dd = P_BACK - B_GIFT; _dd.z = 0; _dd.normalize()
A_TAKE, _err3 = solve_arm(P_BACK, YAW_G, {"body": (26, 0, 0)}, POP_PT + _dd * 0.2, rz_rng=(-90, 90))
LEAN_TAKE = 26
print("SOLVE take", A_TAKE, round(_err3, 3), "pop", tuple(round(c, 3) for c in POP_PT))
look(hero, F_OFFER + 6, POP_PT, base_yaw=YAW_G, frm=P_BACK)
pose(hero, F_TAKE - 12, arm_r=(-20, 0, 8), body=(8, 0, 0)); pose(hero, F_TAKE, arm_r=A_TAKE, body=(LEAN_TAKE, 0, 0))
hide(POPPY_B, F_TAKE, True); hide(POPPY_H, F_TAKE, False)
okey(POPPY_H, F_TAKE - 1, scale=(1.4, 1.4, 1.4)); okey(POPPY_H, E("gift"), scale=(1.4, 1.4, 1.4)); okey(POPPY_H, S("h_smile"), scale=(1.4, 1.4, 1.4)); okey(POPPY_H, E("h_smile"), scale=(1.4, 1.4, 1.4))
EVENTS.append((F_TAKE, "take", None))
A_HOLD = (-55, 0, 35)
pose(hero, F_TAKE + 5, arm_r=(-45, 0, 2), body=(14, 0, 0))
A_GHOLD = (-40, 0, -14)         # gift shot only: hand ahead of him on the lens side so the poppy stays in view (A_HOLD hides it behind the arm)
pose(hero, F_TAKE + 12, arm_r=A_GHOLD, body=(4, 0, 0)); pose(hero, E("gift"), arm_r=A_GHOLD, body=(4, 0, 0))
# v3: h_smile opens on the exact gift end pose (A_GHOLD) and lifts the poppy to his chest inside the CU (no pose jump at the cut)
pose(hero, S("h_smile"), arm_r=A_GHOLD, body=(4, 0, 0)); pose(hero, S("h_smile") + 3, arm_r=A_GHOLD, body=(4, 0, 0))
pose(hero, S("h_smile") + 8, arm_r=(-50, 0, 12), body=(4, 0, 0)); pose(hero, S("h_smile") + 13, arm_r=A_HOLD, body=(4, 0, 0))
pose(baby, F_TAKE + 2, arms=(-80, 0, 0)); pose(baby, F_TAKE + 10, arms=(-43, 0, 0))
HAPPY = tex_mat("particle/glint.png", alpha=True, emission=3.0, tint=(0.3, 1.0, 0.35), key="happy")
for q in range(7):
    o_ = sprite("Happy", HAPPY, 0.12)
    p0_ = B_GIFT + V((random.uniform(-0.35, 0.35), random.uniform(-0.35, 0.35), 1.25 + random.uniform(0, 0.3)))
    f0_ = F_TAKE + 4 + q * 2
    sprite_path(o_, [(f0_ - 1, p0_, 0.0), (f0_, p0_, 1.0), (f0_ + 12, p0_ + V((0, 0, 0.25)), 0.8), (min(f0_ + 16, E("gift")), p0_ + V((0, 0, 0.3)), 0.0)])
EVENTS.append((F_TAKE + 4, "baby_yes", None))
for q, pp in enumerate((-14, 4, -12, 2)):      # nods keep its gaze on him (a bare head=(p,0,0) turned it away)
    look(baby, F_TAKE + 12 + 4 * q, P_BACK + V((0, 0, 1.62)), frm=B_GIFT, base_yaw=near(270, YAW_BG), extra=(pp * 0.6, 0, 0))
face(hero, F_TAKE + 8, "smile")
def look_cap(f_, tgt_, body_p, cap):
    p_, y_ = head_to(hero, tgt_, hz=1.62, base_yaw=YAW_G, frm=P_BACK)
    p_ = min(p_, cap - body_p); hero.key(f_, head=(p_, 0, y_)); return (p_, 0, y_)
# v3: gift B keeps his head lifted (world pitch <= ~34 deg) so the reverse sees his face, not the top of his head
look_cap(S("gift") + 18, POP_PT, 9.5, 34); look_cap(F_TAKE, POP_PT, LEAN_TAKE, 36); look_cap(F_TAKE + 5, B_GIFT + V((0, 0, 0.8)), 14, 32)
GIFT_END_HEAD = look_cap(F_TAKE + 14, B_GIFT + V((0, 0, 0.8)), 4, 28); hero.key(E("gift"), head=GIFT_END_HEAD)
GMID = (P_BACK + B_GIFT) * 0.5 + V((0, 0, 0.95))
# profile two-shot from the west (his acting right arm on the lens side): baby's face in profile/3/4, the poppy and the hand-off in clear silhouette
# v2: two angles inside the shot (an internal cut at the reach, no SFX change):
#  A (offer): close on the baby from his right side: its face up to him, the poppy held out
#  B (take + smile): low from the south-west, looking up past the baby's shoulder at his face as he takes it
F_GCUT = S("gift") + 18
INNER_CUTS.add(F_GCUT)
GFA, GFL = V((0.7, -0.6, 1.6)), V((2.05, -1.25, 0.8))
GFB, GFLB = V((1.2, -2.9, 1.4)), V((1.9, -0.55, 1.25))   # v3: lower + further: his lifted face to the lens, golem fully out of frame right, the take hand clear of the baby head   # reverse over the baby's shoulder: his face looks down toward the lens
ck(S("gift"), GFA, GFL, 28); ck(F_GCUT - 1, *push(GFA, GFL, 0.04), 28)
ck(F_GCUT, GFB, GFLB, 22); ck(E("gift"), *push(GFB, GFLB, 0.05), 22)
CAMS["gift"] = (V(GFB), V(GFLB), 22)
cam_fill("gift", GFA + V((0, 0, 0.6)), 30)
CAM_FILL.location = GFB + V((0, 0, 0.7)); CAM_FILL.keyframe_insert("location", frame=F_GCUT); lkey(CAM_FILL, F_GCUT, 40)

# ---------------- 23 H_SMILE (1.0 s): CU: he looks at the poppy, then at the baby: a small closed smile (baby moves to his right side)
f = S("h_smile")
HAND_HOLD = hand_r(P_BACK, YAW_G, {"body": (4, 0, 0), "arm_r": A_HOLD})
hero.key(f, head=GIFT_END_HEAD); hero.key(f + 4, head=GIFT_END_HEAD); look(hero, f + 13, HAND_HOLD, base_yaw=YAW_G, frm=P_BACK, extra=(-14, 0, 0)); look(hero, f + 20, HAND_HOLD, base_yaw=YAW_G, frm=P_BACK, extra=(-20, 0, 6))   # stays on the poppy (no eyeline flip after the west two-shot), head lifts as the smile comes
# chest-up from the south-east, a little below his eyes: poppy in front of his chest, face 3/4 above it (from the west his raised arm covers the mouth)
HMA, HML = V((3.6, -1.6, 1.1)), V((1.98, -0.28, 1.35))
shot("h_smile", HMA, HML, *push(HMA, HML, 0.05), lens0=28)
# v3: the CU opens framed on the outstretched poppy hand (gift end pose) and eases back onto his face as he lifts it to his chest
_hb, _hlb = push(HMA, HML, 0.05); _fw = (HML - HMA).normalized(); _rt = V((_fw.y, -_fw.x, 0.0)).normalized()
for _ff in range(S("h_smile"), S("h_smile") + 15, 2):
    _t = (_ff - S("h_smile")) / (E("h_smile") - S("h_smile")); _u = min(1.0, (_ff - S("h_smile")) / 14.0); _u = 1 - _u * _u * (3 - 2 * _u)
    ck(_ff, V(HMA).lerp(_hb, _t), V(HML).lerp(_hlb, _t) - _rt * 0.25 * _u, 28)
CLOUDS.hide_render = False; CLOUDS.keyframe_insert("hide_render", frame=0)
CLOUDS.hide_render = True; CLOUDS.keyframe_insert("hide_render", frame=F_GCUT)
for _a, _b in (("e_sees", "e_walks"), ("e_back", "window")):    # v3: pale cloud wedge in the low CUs of 303
    CLOUDS.hide_render = True; CLOUDS.keyframe_insert("hide_render", frame=S(_a))
    CLOUDS.hide_render = False; CLOUDS.keyframe_insert("hide_render", frame=S(_b))
CLOUDS.hide_render = False; CLOUDS.keyframe_insert("hide_render", frame=S("doors"))
cam_fill("h_smile", HMA + V((0, 0, 0.5)), 30)
walk(golem, f + 15, S("golem") + 36, G2, G3, period=30, amp=22, bob=0.03, lean=3, arm_amp=0.5)
B_AFTER = B_GIFT

# ---------------- 24 DOORS (1.7 s): H1's door opens: the villagers step out (they saw it); H5's door opens too
f = S("doors")
door("H1", f + 4, True, dur=5)
def step_out(r_, f0, p_last, hold_to):
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=DOOR_H1_IN, yaw=0)
    okey(r_["arms"], f0, scale=(0.7, 1, 1))
    walk(r_, f0 + 1, f0 + 16, DOOR_H1_IN, DOOR_H1_OUT, yaw=0, period=14, amp=26, arms=False)
    okey(r_["arms"], f0 + 20, scale=(1, 1, 1))
    walk(r_, f0 + 16, f0 + 52, DOOR_H1_OUT, WPT1, period=12, amp=34, arms=False)
for r_, f0 in ((vA, f + 8), (vB, f + 18), (vC, f + 28)):
    step_out(r_, f0, None, None)
door("H5", f + 20, True, dur=5)
hide(vW, f + 20, False); snap(vW, f + 20, loc=(12.6, 3.12, 0), yaw=270); rest(vW, f + 20)
okey(vW["arms"], f + 19, scale=(1, 1, 1)); okey(vW["arms"], f + 20, scale=(0.7, 1, 1))
walk(vW, f + 24, f + 44, V((12.6, 3.12, 0)), V((10.3, 3.12, 0)), yaw=270, period=14, amp=26, arms=False)
okey(vW["arms"], f + 48, scale=(1, 1, 1))
walk(vW, f + 46, S("final") - 10, V((10.3, 3.12, 0)), V((6.4, 3.4, 0)), period=16, amp=24, arms=False)
DRA, DRL = V((-3.6, 5.0, 1.4)), V((-6.0, 8.6, 1.0))   # v2: close 3/4 on the doorway, faces lit
shot("doors", DRA, DRL, *push(DRA, DRL, 0.04), lens0=24)
cam_fill("doors", DRA + V((0.3, 0, 0.6)), 110, (1.0, 0.9, 0.78))
key_light("doors", V((-4.0, 7.2, 2.8)), V((-6.1, 9.4, 1.3)), 380, (1.0, 0.82, 0.6), size=55)
key_light("golem", V((10.0, 1.0, 1.75)), WIN_C, 220, (1.0, 0.85, 0.65), size=40)   # restore the pre-v2 key state for the later shots
look(hero, f + 10, V((-6, 10.5, 1.5)), base_yaw=YAW_G, frm=KP)

# ---------------- 25 GOLEM (1.7 s): he walks off the edge toward his rival (poppy in hand); the golem plants itself behind him
f = S("golem")
HS = V((0.9, 0.5, 0.0))
YAW_E = yaw_to(HS, E_STOP)
G3 = V((1.9, 1.7, 0.0)); YAW_GE = yaw_to(G3, E_STOP)
G4 = G3 + (V((E_STOP.x, E_STOP.y, 0)) - G3).normalized() * 0.55
B_FIN = V((0.5, -0.28, 0.0))
root(hero, f, loc=P_BACK, yaw=YAW_G)
pose(hero, f, body=(4, 0, 0), arm_r=A_HOLD, arm_l=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
root(hero, f + 3, loc=P_BACK, yaw=near(YAW_G, YAW_E))
walk(hero, f + 4, f + 24, P_BACK, HS, yaw=near(YAW_G, YAW_E), period=14, amp=24, arms=False)
for ff in range(f + 4, f + 25, 2):
    pose(hero, ff, arm_r=A_HOLD)
pose(hero, f + 26, leg_l=(0, 0, 0), leg_r=(0, 0, 0), body=(0, 0, 0), arm_r=A_HOLD, arm_l=(0, 0, 0))
look(hero, f + 26, E_STOP + V((0, 0, 1.6)), base_yaw=near(YAW_G, YAW_E), frm=HS)
face(hero, f + 12, None)
eyes(hero, f, 2.2)
# the baby follows him and stands at his left side
walk(baby, f + 8, f + 34, B_GIFT, B_FIN, period=10, amp=28, arms=False)
root(baby, f + 38, loc=B_FIN, yaw=near(yaw_of(baby), yaw_to(B_FIN, E_STOP)))
look(baby, f + 40, E_STOP + V((0, 0, 1.4)), frm=B_FIN, base_yaw=near(yaw_of(baby), yaw_to(B_FIN, E_STOP)))
# golem
root(golem, S("golem") + 36, loc=G3, yaw=near(yaw_of(golem), YAW_GE))
shake(S("golem") + 36, 2, 0.03)
EVENTS.append((S("golem") + 36, "golem_plant", None))
look(golem, S("golem") + 40, E_STOP + V((0, 0, 1.6)), base_yaw=near(yaw_of(golem), YAW_GE), frm=G3)
GOA, GOL = V((-2.3, 0.7, 1.1)), V((1.0, 0.6, 1.3))
shot("golem", GOA, GOL, GOA + V((0, 0, 0.15)), GOL, lens0=22)
cam_fill("golem", GOA + V((0.4, -0.2, 0.6)), 40)

# ---------------- 26 GATHER (1.2 s): the villagers walk PAST 303 (>= 1.6 m, heads forward) and gather around Herobrine and the baby
f = S("gather")
VA_T = V((1.6, 0.15, 0.0)); VB_T = V((-0.5, -2.0, 0.0)); VC_T = V((2.25, -0.25, 0.0))
ROUTE = {"VillagerA": [V((-1.0, -1.3, 0)), V((1.3, -1.2, 0))], "VillagerB": [V((-2.8, -2.0, 0))], "VillagerC": [V((-1.0, -1.3, 0)), V((1.3, -1.2, 0))]}
for r_, t_, f0, dur in ((vA, VA_T, S("doors") + 60, 62), (vB, VB_T, S("doors") + 70, 90), (vC, VC_T, S("doors") + 92, 72)):
    walk(r_, f0, f0 + 30, WPT1, WPT2, period=12, amp=32, arms=False)
    pts_ = [WPT2] + ROUTE[r_.name] + [t_]
    segl = [(b_ - a_).length for a_, b_ in zip(pts_[:-1], pts_[1:])]; tot_ = sum(segl); fa = f0 + 30
    for (a_, b_), L_ in zip(zip(pts_[:-1], pts_[1:]), segl):
        fb = fa + max(6, int(round(dur * L_ / tot_)))
        walk(r_, fa, fb, a_, b_, period=14, amp=28, arms=False, head=(0, 0, 0), ramp=False)
        fa = fb
    root(r_, f0 + 34 + dur, loc=t_, yaw=near(yaw_of(r_), yaw_to(t_, HS)))
    look(r_, f0 + 38 + dur, HS + V((0, 0, 1.6)), frm=t_, base_yaw=near(yaw_of(r_), yaw_to(t_, HS)))
# 303 watches them walk past: body eased toward the street (yaw 80), head follows villager A across, then settles on Herobrine
# (global 48, the same gaze e_alone opens on). High camera south of the street: A crosses the foreground below his face.
f = S("gather")
YAW_EG = 80
root(ent, f - 1, loc=E_STOP, yaw=125); root(ent, f, loc=E_STOP, yaw=YAW_EG); root(ent, E("gather"), loc=E_STOP, yaw=YAW_EG)
def _gaze(g, pitch=4):
    rel = g - YAW_EG
    return (pitch, 0, max(-90, min(60, rel)))
pose(ent, f, head=_gaze(50))
for ff_, g_ in ((f + 6, -10), (f + 12, -8), (f + 18, -1), (f + 24, 14), (f + 30, 36), (f + 35, 48)):
    pose(ent, ff_, head=_gaze(g_, 5 if g_ < 20 else 2))
root(ent, E("gather") + 1, loc=E_STOP, yaw=125)
GAA, GAL = V((-0.5, -5.0, 3.8)), V((-2.2, 0.0, 0.9))   # v3: +0.8 m so villager A crosses below 303's face   # v2: closer, pans with villager A from 303 to the group
shot("gather", GAA, GAL, GAA + V((0.1, 0.2, -0.05)), V((0.35, 0.2, 0.95)), lens0=30, lens1=27)   # high wide: 303 alone at left, the villager crossing past him to the group at right   # look shifted east: keeps the bell post out of the left edge
cam_fill("gather", V((-1.1, 0.2, 3.0)), 45)

# ---------------- 27 E_ALONE (1.5 s): 303 alone; the golem takes one heavy step toward him; he steps back
f = S("e_alone")
walk(golem, f + 10, f + 24, G3, G4, yaw=near(yaw_of(golem), YAW_GE), period=28, amp=26, bob=0.03, lean=6, arm_amp=0.4)
shake(f + 24, 2, 0.04); EVENTS.append((f + 24, "golem_plant", None))
look(ent, f, HS + V((0, 0, 1.6)), base_yaw=125, frm=E_STOP)
YAW_EB = 125
walk(ent, f + 26, f + 40, E_STOP, E_BACK, yaw=YAW_EB, period=14, amp=-22, lean=-3, head=(-4, 0, 0))
eyes(ent, f + 26, 4.2); eyes(ent, f + 40, 2.6); face(ent, f + 26, "grim")
EAL_A, EAL_L = V((-5.3, 0.4, 2.3)), V((0.2, 2.0, 1.2))
shot("e_alone", EAL_A, EAL_L, lens0=20)
cam_fill("e_alone", V((-3.6, 0.6, 2.4)), 50)

# ---------------- 28 E_FADE (1.4 s): he turns away into the sun, his eyes die and he dissolves into grey smoke
f = S("e_fade")
root(ent, f, loc=E_BACK, yaw=YAW_EB); root(ent, f + 8, loc=E_BACK, yaw=270)
pose(ent, f + 8, head=(4, 0, 0))
eyes(ent, f + 10, 2.6); eyes(ent, f + 22, 0.0)
E_FADE.outputs[0].default_value = 1.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=f + 12)
E_FADE.outputs[0].default_value = 0.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=f + 34)
for k_ in range(5):
    smoke(f + 12 + 4 * k_, E_BACK + V((random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0.5 + 0.3 * k_)), n=4, size=0.45)
CRACK_R_EM.default_value = 3.5; CRACK_R_EM.keyframe_insert("default_value", frame=f + 14)
CRACK_R_EM.default_value = 0.0; CRACK_R_EM.keyframe_insert("default_value", frame=f + 34)
_lr = LINE_R.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
_lr.default_value = 7.0; _lr.keyframe_insert("default_value", frame=f + 14); _lr.default_value = 0.0; _lr.keyframe_insert("default_value", frame=f + 34)
EVENTS.append((f + 12, "fade", None))
hide(ent, f + 36, True)
for o_ in ATTACHED.get("Entity303_aura", []):
    hide(o_, f + 36, True)
EFA, EFL = fcam(E_BACK + V((0, 0, 1.5)), 232, 2.0, 40, dz=0.0)
shot("e_fade", EFA, EFL, lens0=40)
cam_fill("e_fade", EFA + V((0, 0, 0.5)), 20)

# ---------------- 29 FINAL (4.5 s): rock-steady medium-wide: Herobrine (poppy in front of his chest) in the middle with space round him,
# the baby at his right-front, the golem behind his right shoulder (screen left), villagers spread in depth (B left, C and A right)
f = S("final")
AZF = 205.0
_c = V((math.cos(R(AZF)), math.sin(R(AZF)), 0)); _r = V((-_c.y, _c.x, 0))
def _lay(lat, dep):
    return V((HS.x, HS.y, 0)) + _r * lat - _c * dep
B_END = _lay(0.85, -0.05); VA_E = _lay(-1.75, 2.8); VB_E = _lay(1.75, 2.2); VC_E = _lay(0.95, 3.4); G_END = _lay(-0.55, 1.4)
FNA = V((HS.x, HS.y, 1.05)) + _c * 3.0; FNL = V((HS.x, HS.y, 1.25)) + _r * 0.1
YAW_HF = yaw_to(HS, FNA) + 18
snap(hero, f, loc=HS, yaw=YAW_HF)
pose(hero, f, body=(0, 0, 0), arm_r=A_HOLD, arm_l=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
face(hero, f + 10, "smile")
look(hero, f, B_END + V((0, 0, 1.3)), base_yaw=YAW_HF, frm=HS); look(hero, f + 24, B_END + V((0, 0, 1.3)), base_yaw=YAW_HF, frm=HS)   # a glance down at the baby (face still reads), then out to us
look(hero, f + 38, FNA + V((0.3, 0, 0)), base_yaw=YAW_HF, frm=HS); look(hero, E("final"), FNA + V((0.3, 0, 0)), base_yaw=YAW_HF, frm=HS)
_by0 = near(yaw_of(baby), yaw_to(B_END, HS)); _by1 = near(_by0, yaw_to(B_END, FNA) - 25)
snap(baby, f, loc=B_END, yaw=_by0); rest(baby, f, arms=(-43, 0, 0))
look(baby, f, HS + V((0, 0, 1.6)), frm=B_END, base_yaw=_by0)
root(baby, f + 40, loc=B_END, yaw=_by0); root(baby, f + 50, loc=B_END, yaw=_by1)
look(baby, f + 40, HS + V((0, 0, 1.6)), frm=B_END, base_yaw=_by0)
look(baby, f + 50, FNA, frm=B_END, base_yaw=_by1); look(baby, E("final"), FNA, frm=B_END, base_yaw=_by1)
_gy = near(yaw_of(golem), yaw_to(G_END, FNA) + 12)        # the golem faces out toward the lens (his face reads), guarding
snap(golem, f, loc=G_END, yaw=_gy); rest(golem, f)
pose(golem, f, head=(4, 0, 6)); pose(golem, E("final"), head=(4, 0, 6))
for r_, p_ in ((vA, VA_E), (vB, VB_E), (vC, VC_E)):
    y_ = yaw_to(p_, HS)
    snap(r_, f, loc=p_, yaw=near(yaw_of(r_), y_)); rest(r_, f)
    look(r_, f + 8, HS + V((0, 0, 1.6)), frm=p_, base_yaw=near(yaw_of(r_), y_))
hide(vW, f, True)
EVENTS.append((f + 30, "baby_yes", None)); EVENTS.append((f + 70, "hmm", {"rig": "VillagerA"}))
shot("final", FNA, FNL, *push(FNA, FNL, 0.05), lens0=22)
cam_fill("final", FNA + V((0, 0, 0.6)), 30)
EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST]}))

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
overlap_heads([hero, ent, baby, vA, vB, vC, vW, golem])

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
        if ob.name.startswith(("Aura",)) and fc.data_path in ("location",):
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
CUT_SET = set(CUTS[1:-1])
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
face_cam(POPPY_B, [(0, TOTAL - 1)])
face_cam(POPPY_H, [(0, TOTAL - 1)])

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
            k.interpolation = "CONSTANT" if int(round(k.co.x)) + 1 in CUTS else "LINEAR"
# ================================================================== clip audit (PREVIEW=3)
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = RIGS
    groups = {r.name: [p[0] for p in r.parts.values()] for r in rigs}
    for k_, v_ in ATTACHED.items():
        if k_ in groups:
            groups[k_] += v_
    def tree(ob, shrink):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])
    props = [c for h in DOOR_OB.values() for c in h.children] + list(BREAK_OB.values()) + [bell]
    wt = tree(world, None)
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
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aura_frames.json")))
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
