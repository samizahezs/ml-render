"""True Aura / «هاله‌ی واقعی» - wordless Minecraft short, 56.0 s (v4) @ 30 fps, 1080x1920. Herobrine vs Entity 303; the BABY is the stake.
Script /workspace/work/aura/script_v4.md, storyboard /workspace/work/aura/storyboard_v4.md.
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

SHOT_LIST = [('e_eyes', 30), ('e_arrive', 39), ('e_scare', 45), ('flee', 48), ('doors', 30), ('baby_alone', 30), ('bolt_h', 30), ('h_stand', 36), ('h_power', 36), ('e_power', 36), ('lines_race', 36), ('meet', 36), ('ring_swirl', 36), ('ring2_fall', 45), ('island', 27), ('ring1_fall', 30), ('pillar_reveal', 30), ('crack1', 36), ('tremble', 42), ('e_passes', 48), ('crack2', 30), ('h_hesitate', 90), ('balance', 30), ('crack3_look', 48), ('h_decide', 36), ('aura_off', 42), ('e_smirk', 18), ('run_pickup', 36), ('bridge', 39), ('pillar_gives', 21), ('catch', 24), ('pull_up', 36), ('breath', 24), ('back_to_rim', 36), ('gift_a', 48), ('gift_b', 54), ('h_smile', 42), ('baby_relief', 30), ('doors_open', 42), ('gather_golem', 42), ('e_fade', 36), ('final', 150)]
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
LAVA_Z = -2.125                     # lava fills k=-3 under the pit; surface (MC 14/16 height) at -2.125
PIT = [(i, j) for i in range(-2, 3) for j in range(-2, 3)]          # cells that break away (rings + pillar)
RING2 = [(i, j) for (i, j) in PIT if max(abs(i), abs(j)) == 2]
RING1 = [(i, j) for (i, j) in PIT if max(abs(i), abs(j)) == 1]
FLOWER_PATCH = [(i, j) for i in range(2, 5) for j in range(-6, -3)]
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
# pit zone: 7x7 dirt path (dirt path drops dirt when broken), cells |i|,|j|<=2 are separate breakable columns; lava pocket under them
for i in range(-3, 4):
    for j in range(-3, 4):
        W[(i, j, -1)] = "path"
for (i, j) in PIT:
    W.pop((i, j, -1), None); W.pop((i, j, -2), None)
    W[(i, j, -4)] = "stone"
for i in range(-3, 4):
    for j in range(-3, 4):
        if max(abs(i), abs(j)) == 3:
            W[(i, j, -3)] = "stone"
for (i, j) in FLOWER_PATCH:
    W[(i, j, -1)] = "grass"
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

# ---- lava: emissive plane per pit cell, warm light shining up out of the pit (off until Ring 2 falls)
LAVA_M = tex_mat("block/lava_still.png", alpha=False, emission=2.6, vfrac=1 / 20, rough=0.6, key="lava")
LAVA_OB = {}
for (i, j) in PIT:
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
LAVA_GLOW = area("LavaGlow", (0.0, 0.0, -1.7), 4.2, 0, (1.0, 0.45, 0.12), look=(0.0, 0.0, 3.0))   # shines UP out of the pit
LAVA_PT = mc.point_light((0.0, 0.0, -1.2), energy=0, color=mc.srgb((1.0, 0.5, 0.18)), name="LavaPt", size=1.0)

# ---- breakable columns (2 blocks: path top k=-1 + dirt k=-2), the pillar, the bridge blocks, dirt items
def column_obj(name, i, j, top="path", n=2):
    mb_ = MB(name)
    for q, bt in enumerate([top, "dirt", "dirt"][:n]):
        mats = {f: _bmat(bt, f2) for f, f2 in (("up", "top"), ("down", "bottom"), ("north", "side"), ("south", "side"), ("east", "side"), ("west", "side"))}
        mb_.add((0, 0, -q), [((0, 0, 0), (16, 16, 16), {f: (m, None) for f, m in mats.items()})])
    o = mb_.build(origin=(0, 0, 0)); o.location = (i, j, -1)
    return o
COL_OB = {(i, j): column_obj(f"Col_{i}_{j}", i, j) for (i, j) in PIT}
BREAK_OB = {f"C{i}_{j}": o for (i, j), o in COL_OB.items()}
PILLAR = COL_OB[(0, 0)]
D1 = column_obj("D1", 0, 2, top="dirt", n=1); D2 = column_obj("D2", 0, 1, top="dirt", n=1)
BREAK_OB["D1"] = D1; BREAK_OB["D2"] = D2
def dirt_item(name):
    mb_ = MB(name)
    m_ = _bmat("dirt", "side")
    mb_.add((0, 0, 0), [((6, 6, 6), (10, 10, 10), {f: (m_, None) for f in ("up", "down", "north", "south", "east", "west")})])
    return mb_.build(origin=(0.0, 0.0, 0.5))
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

# ================================================================== STORY v4 (script_v4.md / storyboard_v4.md): 42 shots, 56.0 s
# geography: 303 from the south street, Herobrine from the north street, the pit (5x5 breakable columns over lava) at the square centre.
E0 = V((0.0, -9.5, 0.0)); E_SC = V((0.0, -6.4, 0.0)); E_DUEL = V((0.0, -5.2, 0.0))
E_RIM = V((0.0, -3.3, 0.0)); E_PAST = V((-3.2, -3.6, 0.0))
HP0 = V((0.0, 6.8, 0.0)); H_DUEL = V((0.0, 5.2, 0.0))
B0 = V((2.50, -5.23, 0.0))                 # flower patch, far (south-east) side of the square
BM = V((-0.38, 0.05, 0.0))                 # where it stops: centre of the square, the pillar cell later
H1_OUT = V((-6.10, 9.55, 0.0)); H1_IN = V((-6.10, 12.35, 0.0))
H2_OUT = V((5.90, 9.55, 0.0)); H2_IN = V((5.90, 12.35, 0.0))
H5_OUT = V((10.6, 3.10, 0.0)); H5_IN = V((13.35, 3.10, 0.0))
VA0, VB0, VC0 = V((3.5, 6.0, 0)), V((6.4, 1.6, 0)), V((-4.4, 5.6, 0))
IT1 = V((0.32, 4.15, 0.0)); IT2 = V((-0.22, 3.25, 0.0))
H_RIM = V((0.0, 2.80, 0.0)); H_D1 = V((0.0, 1.66, 0.0))
H_PRONE = V((0.34, 1.595, 0.125))          # feet point while lying prone on D2/D1 (ZLIFT adds 0.018)
A_CATCH = (-90, 0, -10)                    # planned with v4/plan/catch3.py: hand beside the head, on the bar's east end
B_CATCH = V((-0.548, 0.039, -1.087))       # baby root at the catch (faces north)
HE = V((0.30, 3.30, 0.0)); B_GIFT = V((-0.45, 2.95, 0.0))
G0 = V((9.6, 0.4, 0.0)); GOL = V((1.15, 4.75, 0.0))
SNEAK = 28

def pose(rig, f, **kw):
    rig.key(f, **kw)
def look(rig, f, tgt, hz=None, extra=(0, 0, 0), base_yaw=None, frm=None):
    if hz is None:
        hz = {"Baby": 0.78, "Golem": 2.4}.get(rig.name, 1.62 * (0.92 if rig.name.startswith("Villager") else 1.0))
    p, y = head_to(rig, tgt, hz=hz, base_yaw=base_yaw, frm=frm)
    rig.key(f, head=(p + extra[0], extra[1], y + extra[2]))
# (anim1 review) big head pitches hide MC villager faces (huge head, face on the front): clamp look-down pitch + roll
def _clamp_head(rig, lim, roll=8):
    k0 = rig.key
    def k(frame, loc=None, rot=None, **parts):
        if "head" in parts:
            h = list(parts["head"]); h[0] = min(h[0], lim); h[1] = max(-roll, min(roll, h[1])); parts["head"] = tuple(h)
        return k0(frame, loc=loc, rot=rot, **parts)
    rig.key = k
_clamp_head(baby, 14)
for _r in (vA, vB, vC, vW):
    _clamp_head(_r, 16)
def headp(p, h=1.62):
    return V(p) + V((0, 0, h))
def run(rig, f0, f1, p0, p1, **kw):
    kw.setdefault("period", 8); kw.setdefault("amp", 40); kw.setdefault("lean", 8)
    walk(rig, f0, f1, p0, p1, **kw)
def ev(f, kind, info=None):
    EVENTS.append((f, kind, info))

# ---- items: poppy (baby arms socket -> Herobrine's right hand), dirt items, dirt block in hand
B_POP_S = socket(baby, "arms", "BabyPoppySock", (0.0, -2.5, -8.0), (43, 0, 0))
POPPY_B = item_obj("PoppyBaby", "block/poppy.png", 0.036, grip=(7.5, 14.0)); POPPY_B.parent = B_POP_S
H_POP_S = socket(hero, "arm_r", "HeroPoppySock", (-1, -0.5, -10.5), (90, 0, 0))
POPPY_H = item_obj("PoppyHero", "block/poppy.png", 0.022, grip=(7.5, 14.0)); POPPY_H.parent = H_POP_S
H_DIRT_S = socket(hero, "arm_r", "HeroDirtSock", (-1, -2.6, -10.6), (20, 0, 45))
DIRT_H = dirt_item("DirtHand"); DIRT_H.parent = H_DIRT_S; DIRT_H.location = (0, 0, 0)
ITEM1 = dirt_item("DirtItem1"); ITEM2 = dirt_item("DirtItem2")
ATTACHED["Baby"] = [POPPY_B]; ATTACHED["Herobrine"] = [POPPY_H, DIRT_H]
ALL_ITEMS = [POPPY_B, POPPY_H, DIRT_H, ITEM1, ITEM2]

# ---- ground glow: one shader plane over the square; crimson disc round 303, white disc round Herobrine, split by a border line y = B
GLOW_M = bpy.data.materials.new("GroundGlow"); GLOW_M.use_nodes = True
_gn = GLOW_M.node_tree; _gN = _gn.nodes; _gL = _gn.links
_gb = _gN["Principled BSDF"]
_tc = _gN.new("ShaderNodeTexCoord"); _sx = _gN.new("ShaderNodeSeparateXYZ"); _gL.new(_tc.outputs["Object"], _sx.inputs[0])
def _val(name, v):
    n = _gN.new("ShaderNodeValue"); n.label = name; n.outputs[0].default_value = v; return n
G_B, G_RR, G_RW, G_PIT, G_A = _val("B", 30.0), _val("RR", 0.0), _val("RW", 0.0), _val("PIT", 0.0), _val("A", 1.0)
def _math(op, a, b):
    n = _gN.new("ShaderNodeMath"); n.operation = op
    for i_, s_ in enumerate((a, b)):
        if isinstance(s_, (int, float)):
            n.inputs[i_].default_value = s_
        else:
            _gL.new(s_, n.inputs[i_])
    return n.outputs[0]
def _dist(cx, cy):
    dx = _math("SUBTRACT", _sx.outputs["X"], cx); dy = _math("SUBTRACT", _sx.outputs["Y"], cy)
    return _math("SQRT", _math("ADD", _math("MULTIPLY", dx, dx), _math("MULTIPLY", dy, dy)), 0.0)
_dR = _dist(0.0, -6.0); _dW = _dist(0.0, 5.2)
_soft = lambda d, r: _math("MINIMUM", _math("MAXIMUM", _math("DIVIDE", _math("SUBTRACT", r, d), 1.6), 0.0), 1.0)
_inR = _math("MULTIPLY", _soft(_dR, G_RR.outputs[0]), _math("LESS_THAN", _sx.outputs["Y"], G_B.outputs[0]))
_inW = _math("MULTIPLY", _soft(_dW, G_RW.outputs[0]), _math("GREATER_THAN", _sx.outputs["Y"], G_B.outputs[0]))
_pit = _math("MULTIPLY", _math("LESS_THAN", _math("ABSOLUTE", _sx.outputs["X"], 0.0), 2.52), _math("LESS_THAN", _math("ABSOLUTE", _sx.outputs["Y"], 0.0), 2.52))
_keep = _math("SUBTRACT", 1.0, _math("MULTIPLY", _pit, G_PIT.outputs[0]))
_vz = _gN.new("ShaderNodeTexVoronoi"); _vz.inputs["Scale"].default_value = 1.35
try:
    _vz.feature = "DISTANCE_TO_EDGE"
except Exception:
    pass
_gL.new(_tc.outputs["Object"], _vz.inputs["Vector"])
_vein = _math("LESS_THAN", _vz.outputs["Distance"], 0.036)
_pat = _math("ADD", 0.03, _math("MULTIPLY", _vein, 0.45))
_edge = _math("MULTIPLY", _math("LESS_THAN", _math("ABSOLUTE", _math("SUBTRACT", _sx.outputs["Y"], G_B.outputs[0]), 0.0), 0.06),
              _math("MAXIMUM", _soft(_dR, G_RR.outputs[0]), _soft(_dW, G_RW.outputs[0])))
_alpha = _math("MULTIPLY", _math("MULTIPLY", _math("ADD", _math("MULTIPLY", _math("ADD", _inR, _inW), _pat), _math("MULTIPLY", _edge, 0.7)), _keep), G_A.outputs[0])
_mix = _gN.new("ShaderNodeMixRGB"); _mix.inputs[1].default_value = (*mc.srgb((1.0, 0.1, 0.07)), 1); _mix.inputs[2].default_value = (*mc.srgb((0.75, 0.95, 1.0)), 1)
_gL.new(_inW, _mix.inputs[0])
_gL.new(_mix.outputs[0], _gb.inputs["Base Color"]); _gL.new(_mix.outputs[0], _gb.inputs["Emission Color"])
_gb.inputs["Emission Strength"].default_value = 3.0
_gL.new(_math("MINIMUM", _alpha, 0.85), _gb.inputs["Alpha"])
try:
    GLOW_M.blend_method = "HASHED"; GLOW_M.shadow_method = "NONE"
except Exception:
    pass
GLOW = plane("GroundGlow", -9.5, -10.5, 9.5, 10.5, 0.012, GLOW_M)
GLOW.visible_shadow = False
try:
    GLOW.visible_diffuse = False; GLOW.visible_glossy = False
except Exception:
    pass
def gk(node, f, v):
    node.outputs[0].default_value = v; node.outputs[0].keyframe_insert("default_value", frame=f)
for n_, v_ in ((G_B, 30.0), (G_RR, 0.0), (G_RW, 0.0), (G_PIT, 0.0), (G_A, 1.0)):
    gk(n_, 0, v_)

# flower patch (where the baby plays when 303 arrives)
_pp = [(i_ + 0.18 * ((i_ * 7 + j_ * 3) % 3 - 1), j_ + 0.2 * ((i_ * 5 + j_) % 3 - 1), 0.0) for (i_, j_) in FLOWER_PATCH]
cross_batch("PatchPoppy", "block/poppy.png", _pp[::2], 1.0)
cross_batch("PatchDandelion", "block/dandelion.png", [(x + 0.35, y - 0.3, z) for (x, y, z) in _pp[1::2]], 1.0)
cross_batch("PatchCorn", "block/cornflower.png", [(x - 0.3, y + 0.32, z) for (x, y, z) in _pp[::3]], 1.0)
# ---- crack overlays on the pillar sides (3 stages)
def vquad(name, p0, p1, z0, z1, mat, parent=None):
    o = quad4(name, [(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z1), (p0[0], p0[1], z1)], mat)
    o.visible_shadow = False
    if parent is not None:
        o.parent = parent
    return o
CR1, CR1_EM = crack_mat("CrackP1", (1.0, 0.42, 0.12), 2.2)
CR3, CR3_EM = crack_mat("CrackP3", (1.0, 0.25, 0.06), 6.0)
for _m, _t in ((CR1, "block/destroy_stage_2.png"), (CR3, "block/destroy_stage_4.png")):
    for _n in _m.node_tree.nodes:
        if _n.type == "TEX_IMAGE":
            _n.image = mc._img(_t)
def pillar_cracks(mat, z0, z1, f, tag, lift=0.004):
    out = []
    e = 0.5 + lift
    sides = [((-e, -e), (e, -e)), ((e, -e), (e, e)), ((e, e), (-e, e)), ((-e, e), (-e, -e))]
    for k_, (a_, b_) in enumerate(sides):
        o = vquad(f"PCrack{tag}{k_}", a_, b_, z0, z1, mat, parent=PILLAR)
        hide(o, 0, True); hide(o, f, False); out.append(o)
    return out
# PILLAR object origin is at (0,0,-1): its top block spans local z 0..1, the lower one -1..0

# ================================================================== initial state
for r_ in RIGS:
    rest(r_, 0)
root(hero, 0, loc=HP0, yaw=0); root(ent, 0, loc=E0, yaw=180)
root(baby, 0, loc=B0, yaw=200)
for r_, p_, y_ in ((vA, VA0, 210), (vB, VB0, 240), (vC, VC0, 160)):
    root(r_, 0, loc=p_, yaw=y_)
root(vW, 0, loc=(12.95, 1.0, 0.0), yaw=270)
root(golem, 0, loc=G0, yaw=300)
hide(hero, 0, True); hide(ent, 0, False); hide(vW, 0, True); hide(golem, 0, True)
hide(POPPY_B, 0, False); hide(POPPY_H, 0, True); hide(DIRT_H, 0, True); hide(ITEM1, 0, True); hide(ITEM2, 0, True)
hide(D1, 0, True); hide(D2, 0, True)
face(hero, 0, "stern"); face(ent, 0, None)
eyes(hero, 0, 7.0); eyes(ent, 0, 0.0)
E_FADE.outputs[0].default_value = 1.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=0)
sun_key(0, 3.6, (1.0, 0.8, 0.56)); grade(0, (0.98, 1.0, 1.05))
baby.key(0, arms=(-60, 0, 0), head=(26, 0, 0))
lkey(LAVA_GLOW, 0, 0.0); lkey(LAVA_PT, 0, 0.0)
for (i_, j_), o_ in COL_OB.items():
    okey(o_, 0, loc=(i_, j_, -1))

# ================================================================== BEAT 1 — DUEL (f0-359)
# ---------------- 1 E_EYES: crimson eyes open in smoke (hook)
f = S("e_eyes")
for k_ in range(4):
    smoke(f + k_ * 6, E0 + V((random.uniform(-0.5, 0.5), random.uniform(-0.4, 0.1), 0.9 + 0.3 * k_)), n=4, size=0.55)
eyes(ent, f + 3, 0.0); eyes(ent, f + 5, 3.4); eyes(ent, E("e_eyes"), 3.4); eyes(ent, S("e_arrive"), 6.0)
pose(ent, f, head=(6, 0, 0)); pose(ent, E("e_eyes"), head=(2, 0, 0))
face(ent, f, "grim")
ev(f + 4, "anchor_charge"); ev(f, "smoke_hiss")
A_, L_ = fcam(E0 + V((0, 0, 1.6)), 95, 1.45, 50, dz=0.0)
shot("e_eyes", A_, L_, *push(A_, L_, 0.12), lens0=50)
cam_fill("e_eyes", A_ + V((0.3, 0, 0.4)), 10)

# ---------------- 2 E_ARRIVE: 303 strides into the square; villagers + the baby (flower patch) turn to him
f = S("e_arrive")
walk(ent, f, E("e_arrive") - 2, E0, E_SC, yaw=180, period=14, amp=30, lean=3, head=(2, 0, 0))
for r_, d_ in ((vA, 10), (vB, 13), (vC, 8)):
    look(r_, f + d_, headp(E_SC + V((0, -1.5, 0))))
look(baby, f + 6, headp(E0 + V((0, 1.5, 0))), frm=B0)
look(baby, E("e_arrive"), headp(E_SC), frm=B0)
ev(f + 12, "hmm", {"rig": "VillagerA"}); ev(f + 24, "hmm", {"rig": "VillagerC"})
shot("e_arrive", V((3.0, -2.2, 0.95)), V((1.8, -8.4, 1.2)), lens0=26)
cam_fill("e_arrive", V((2.6, -2.6, 2.0)), 40)

# ---------------- 3 E_SCARE: arms up, crimson helix, the crimson glow floods across the square
f = S("e_scare")
root(ent, f, loc=E_SC, yaw=180)
pose(ent, f, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(2, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
pose(ent, f + 3, arm_r=(-10, 0, 0), arm_l=(-10, 0, 0))
pose(ent, f + 13, arm_r=(-100, 0, -48), arm_l=(-100, 0, 48), head=(-6, 0, 0))
pose(ent, f + 34, arm_r=(-96, 0, -44), arm_l=(-96, 0, 44))
pose(ent, E("e_scare") - 2, arm_r=(-10, 18, 0), arm_l=(-10, -18, 0), head=(2, 0, 0))
eyes(ent, f + 10, 6.0); eyes(ent, f + 14, 8.0); eyes(ent, f + 24, 5.0)
face(ent, f + 22, "smirk")
aura(ent, f + 8, S("e_fade") + 14, AURA_R, seed=12, fade_from=S("e_fade") + 2)
gk(G_RR, f + 9, 0.0); gk(G_RR, f + 41, 7.0)
shake(f + 13, 4, 0.04)
ev(f + 8, "power_up", {"who": "ent"})
A_, L_ = fcam(E_SC + V((0, 0, 1.3)), 112, 2.9, 22, dz=-0.6)
shot("e_scare", A_, L_ + V((0, 0, 0.25)), *push(A_, L_ + V((0, 0, 0.25)), 0.09), lens0=22)
cam_fill("e_scare", A_ + V((0, 0, 0.6)), 40)

# ---------------- 4 FLEE: each villager runs into its OWN house; the baby runs from the flower patch for home (H1)
f = S("flee")
def flee(r_, p0, p_out, p_in, f0, f_door, f_in, house):
    walk(r_, f0, f_door, p0, p_out, period=10, amp=40, arms=False, lean=6)
    okey(r_["arms"], f_door - 6, scale=(1, 1, 1)); okey(r_["arms"], f_door - 2, scale=(0.7, 1, 1))
    walk(r_, f_door, f_in, p_out, p_in, period=10, amp=36, arms=False, lean=4)
    door(house, f_door - 8, True, dur=5)
    door(house, f_in + 1, False, dur=3)
    hide(r_, f_in + 1, True)
flee(vA, VA0, H2_OUT, H2_IN, f + 2, f + 32, f + 44, "H2")
flee(vB, VB0, H5_OUT, H5_IN, f + 0, f + 32, f + 44, "H5")
flee(vC, VC0, H1_OUT, H1_IN, f + 18, f + 50, f + 60, "H1")      # its parent: H1 slams at f175-178, the baby is still ~11 m away
ev(f + 2, "hmm_scared", {"rig": "VillagerB"}); ev(f + 6, "hmm_scared", {"rig": "VillagerA"}); ev(f + 20, "hmm_scared", {"rig": "VillagerC"})
B_RUN_DIR = (H1_OUT - B0); B_RUN_DIR.z = 0; B_RUN_DIR.normalize()
YAW_RUN = yaw_to(B0, H1_OUT)
root(baby, f + 2, loc=B0, yaw=near(200, YAW_RUN))
B_SKID = BM - B_RUN_DIR * 0.55
run(baby, f + 4, f + 56, B0, B_SKID, yaw=near(200, YAW_RUN), period=8, amp=40, arms=False, lean=6)
ev(f + 8, "baby_hmm")
shot("flee", V((1.0, 2.6, 2.2)), V((5.2, 9.6, 1.0)), lens0=24)      # (anim1) follow A into H2: readable size
cam_fill("flee", V((0, -4, 6)), 0)

# ---------------- 5 DOORS: behind the running baby: H1's door slams shut before it gets there; it skids to a stop
f = S("doors")
walk(baby, S("flee") + 56, f + 20, B_SKID, BM, yaw=near(200, YAW_RUN), period=8, amp=18, arms=False, lean=-6)
pose(baby, f + 20, body=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
look(baby, f + 14, headp(H1_OUT, 1.2), frm=BM, base_yaw=near(200, YAW_RUN))
look(baby, E("doors"), headp(H1_OUT, 1.2), frm=BM, base_yaw=near(200, YAW_RUN))
ev(f + 20, "baby_hmm")
DOA = V((3.4, -6.5, 3.5))
shot("doors", DOA, V((-6.1, 10.5, -0.3)), *push(DOA, V((-6.1, 10.5, -0.3)), 0.02), lens0=60)
cam_fill("doors", DOA + V((0, 0, 0.5)), 30)

# ---------------- 6 BABY_ALONE: high CU: alone, it turns to look back at 303, then at its shut door
f = S("baby_alone")
YAW_B1 = near(near(200, YAW_RUN), 15)
root(baby, f, loc=BM, yaw=near(200, YAW_RUN)); root(baby, f + 8, loc=BM, yaw=YAW_B1)
look(baby, f + 8, headp(E_SC, 1.5), frm=BM, base_yaw=YAW_B1)
look(baby, f + 20, headp(E_SC, 1.5), frm=BM, base_yaw=YAW_B1)
look(baby, E("baby_alone"), headp(H1_OUT, 1.2), frm=BM, base_yaw=YAW_B1)
ev(f + 10, "baby_hmm")
A_, L_ = fcam(BM + V((0, 0, 0.85)), 225, 1.45, 35, dz=0.7)
shot("baby_alone", A_, L_, *push(A_, L_, 0.05), lens0=35)
cam_fill("baby_alone", A_ + V((0, 0, 0.4)), 25)
def tremble(f0, f1, yaw, amp=1.2, loc=None):
    """fear: +-amp deg at 15 Hz on head roll + body roll (no root motion)."""
    for ff in range(f0, f1 + 1, 2):
        s_ = amp if (ff // 2) % 2 else -amp
        baby.key(ff, body=(0, 0, s_ * 0.6))

# 303 advances to his duel spot (off screen, before h_stand shows him far behind Herobrine)
walk(ent, S("bolt_h") + 4, S("bolt_h") + 30, E_SC, E_DUEL, yaw=180, period=14, amp=28, lean=3)
pose(ent, S("bolt_h") + 31, arm_r=(-10, 18, 0), arm_l=(-10, -18, 0))

# ---------------- 7 BOLT_H: thunder in the north street: Herobrine stands in the smoke
f = S("bolt_h")
bolt(f + 2, (HP0.x, HP0.y, 0.0), seed=3, sun=3.2, sun_rot=(35, 0, 200))
hide(hero, f + 3, False); hide(POPPY_H, f + 3, True); hide(DIRT_H, f + 3, True)
smoke(f + 3, HP0 + V((0, 0, 0.2)), n=6, size=0.5); smoke(f + 5, HP0 + V((0.4, 0.2, 0.6)), n=4, size=0.45)
burst(f + 2, HP0 + V((0, 0, 0.3)), 14, AURA_W, spread=2.0, up=3.0, size=0.08, life=14, seed=4)
shake(f + 2, 5, 0.05)
pose(hero, f, head=(-4, 0, 0))
look(baby, f + 6, headp(HP0), frm=BM, base_yaw=YAW_B1)
A_, L_ = fcam(HP0 + V((0, 0, 1.25)), 252, 4.8, 20, dz=-0.65)
shot("bolt_h", A_, L_ + V((0, 0, 0.6)), *push(A_, L_ + V((0, 0, 0.6)), 0.05), lens0=20)
cam_fill("bolt_h", A_ + V((0, 0, 0.5)), 60)

# ---------------- 8 H_STAND: he walks forward and plants himself between 303 and the houses
f = S("h_stand")
walk(hero, f + 2, f + 24, HP0, H_DUEL, yaw=0, period=14, amp=28, lean=2)
pose(hero, f + 26, leg_l=(0, 0, 0), leg_r=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(0, 0, 0))
look(hero, f + 28, headp(E_DUEL), frm=H_DUEL, base_yaw=0)
eyes(hero, f, 5.0)
A_, L_ = fcam(H_DUEL + V((0, 0, 1.3)), 245, 2.9, 22, dz=-0.7)
shot("h_stand", A_, L_ + V((0, 0, 0.2)), *push(A_, L_ + V((0, 0, 0.2)), 0.06), lens0=22)
cam_fill("h_stand", A_ + V((0, 0, 0.6)), 40)

# ---------------- 9 H_POWER: arms out, white helix, white glow pushes the crimson back, controlled side bolts
f = S("h_power")
pose(hero, f, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(0, 0, 0))
pose(hero, f + 10, arm_r=(-12, 0, 24), arm_l=(-12, 0, -24), head=(4, 0, 0))
A_AURA_R, A_AURA_L = (-10, 18, 0), (-10, -18, 0)
eyes(hero, f + 6, 4.0); eyes(hero, f + 12, 6.5); eyes(hero, f + 22, 4.0)
aura(hero, f + 4, S("aura_off") + 2, AURA_W, seed=11)
gk(G_RW, f + 4, 0.0); gk(G_RW, f + 22, 5.5)
gk(G_B, f + 4, 30.0); gk(G_B, f + 5, 1.0); gk(G_B, f + 24, -1.0)
bolt(f + 12, (-2.2, 6.0, 0.0), seed=13, flash=2500, sun=1.6, sun_rot=(35, 0, 160))
bolt(f + 18, (2.4, 6.5, 0.0), seed=17, flash=2500, sun=1.6, sun_rot=(35, 0, 220))
shake(f + 12, 5, 0.045)
ev(f + 4, "power_up", {"who": "hero"})
A_, L_ = fcam(H_DUEL + V((0, 0, 1.3)), 290, 3.3, 20, dz=-0.8)
shot("h_power", A_, L_ + V((0, 0, 0.35)), *push(A_, L_ + V((0, 0, 0.35)), 0.04), lens0=20)
cam_fill("h_power", A_ + V((0, 0, 0.6)), 40)

# ---------------- 10 E_POWER: 303 answers bigger: second helix, smoke ring, the crimson back to the centre line
f = S("e_power")
root(ent, f, loc=E_DUEL, yaw=180)
pose(ent, f, arm_r=(-10, 18, 0), arm_l=(-10, -18, 0), head=(2, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
pose(ent, f + 10, arm_r=(-102, 0, -50), arm_l=(-102, 0, 50), head=(-8, 0, 0))
pose(ent, E("e_power") - 3, arm_r=(-12, 0, 22), arm_l=(-12, 0, -22), head=(2, 0, 0))
eyes(ent, f + 8, 8.0)
aura(ent, f + 8, S("e_fade") + 14, AURA_R, n=14, r=0.75, seed=19, fade_from=S("e_fade") + 2)
RING_R = ring_mesh("RingR", AURA_R, 0.82, 1.0)
hide(RING_R, 0, True); hide(RING_R, f + 10, False); hide(RING_R, f + 24, True)
for k_ in range(0, 15, 2):
    okey(RING_R, f + 10 + k_, loc=(E_DUEL.x, E_DUEL.y, 0.08), scale=(0.4 + k_ * 0.35, 0.4 + k_ * 0.35, 1.0))
smoke(f + 10, E_DUEL + V((0.8, 0, 0.2)), n=3, size=0.5); smoke(f + 11, E_DUEL + V((-0.8, 0, 0.2)), n=3, size=0.5)
gk(G_RR, f + 10, 7.0); gk(G_RR, f + 26, 11.0); gk(G_B, f + 12, -1.0); gk(G_B, f + 26, 0.0)
shake(f + 12, 5, 0.045)
ev(f + 8, "power_up2", {"who": "ent"}); ev(f + 10, "boom_low")
A_, L_ = fcam(E_DUEL + V((0, 0, 1.3)), 110, 3.3, 20, dz=-0.8)
shot("e_power", A_, L_ + V((0, 0, 0.35)), *push(A_, L_ + V((0, 0, 0.35)), 0.04), lens0=20)
cam_fill("e_power", A_ + V((0, 0, 0.6)), 40)

# ================================================================== BEAT 2 — TRAPPED (f360-599)
LINE_W = flat_mat("CrackLineW", (0.8, 0.97, 1.0), emission=10.0)
LINE_R = flat_mat("CrackLineR", (1.0, 0.16, 0.1), emission=10.0)
for _m in (LINE_W, LINE_R):
    _m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
LINE_OBS = []; LINE_MAT = []
def energy_line(pts, fr, mat, seed=0, w0=0.13, w1=0.08, branches=True, tip=True, z=0.006):
    """thin emissive segments revealed one per frame along pts (fr[i] = frame segment i appears), bright tip cube on the front."""
    rnd = random.Random(seed); obs = []
    tp = box("CrackTip", (1, 1, 1), mat, pts[0], origin_bottom=False) if tip else None
    if tp:
        tp.scale = (0, 0, 0); tp.keyframe_insert("scale", frame=fr[0] - 1)
    n = len(pts) - 1
    for i in range(n):
        a_, b_ = V(pts[i]), V(pts[i + 1]); d_ = b_ - a_
        w_ = w0 + (w1 - w0) * i / max(1, n - 1)
        o = box("CrackLine", (w_, d_.length + 0.04, 0.012), mat, (a_ + b_) * 0.5 + V((0, 0, z)))
        o.rotation_euler = (0, 0, math.atan2(-d_.x, d_.y)); o.visible_shadow = False
        hide(o, 0, True); hide(o, fr[i], False); obs.append(o)
        if tp:
            tp.location = b_ + V((0, 0, 0.08)); tp.scale = (0.16,) * 3
            tp.keyframe_insert("location", frame=fr[i]); tp.keyframe_insert("scale", frame=fr[i])
        if branches and i % 4 == 2:
            ang = math.atan2(-d_.x, d_.y) + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.0); L2 = rnd.uniform(0.2, 0.4)
            br = box("CrackLine", (0.05, L2, 0.012), mat, a_ + V((-math.sin(ang) * L2 / 2, math.cos(ang) * L2 / 2, z)))
            br.rotation_euler = (0, 0, ang); br.visible_shadow = False
            hide(br, 0, True); hide(br, fr[i] + 2, False); obs.append(br)
    if tp:
        tp.scale = (0, 0, 0); tp.keyframe_insert("scale", frame=fr[-1] + 1)
    LINE_OBS.extend(obs); LINE_MAT.extend([mat] * len(obs))
    return obs
def jitter_line(p0, p1, n, amp, seed):
    rnd = random.Random(seed); p0, p1 = V(p0), V(p1); d_ = p1 - p0; nrm = V((-d_.y, d_.x, 0)).normalized()
    return [p0 + d_ * (i / n) + (nrm * rnd.uniform(-amp, amp) if 0 < i < n else V((0, 0, 0))) for i in range(n + 1)]
def ease_frames(f0, f1, n, power=1.0):
    return [int(round(f0 + (f1 - f0) * ((i + 1) / n) ** power)) for i in range(n)]

# ---------------- 11 LINES_RACE: white from the north, crimson from the south race along the axis toward the baby
f = S("lines_race")
F_MEET = S("meet") + 6
MEET_PT = BM + V((0.17, 0.0, 0.0))
LW = energy_line(jitter_line((0, 4.35, 0), MEET_PT + V((0, 0.13, 0)), 20, 0.16, 41), ease_frames(f + 2, F_MEET, 20, 0.85), LINE_W, seed=41)
LR = energy_line(jitter_line((0, -4.35, 0), MEET_PT + V((0, -0.13, 0)), 20, 0.16, 43), ease_frames(f + 2, F_MEET, 20, 0.85), LINE_R, seed=43)
for (yy, fq) in ((4, f + 8), (3, f + 18), (2, f + 28)):
    crack_at(0, yy, fq, CRACK_W, z=0.004, seed=yy, layers=1, parent=COL_OB.get((0, yy))); crack_at(0, -yy, fq, CRACK_R, z=0.004, seed=yy + 5, layers=1, parent=COL_OB.get((0, -yy)))
ev(f + 2, "crackle", {"n": 7})
look(baby, f + 4, headp(H_DUEL, 0.2), frm=BM, base_yaw=YAW_B1)
look(baby, f + 18, headp(E_DUEL, 0.2), frm=BM, base_yaw=YAW_B1)
look(baby, E("lines_race"), headp(V((0, 1.5, 0)), 0.0), frm=BM, base_yaw=YAW_B1)
shot("lines_race", V((-3.5, -2.5, 4.5)), V((-0.5, 0.6, 0.3)), lens0=20)
cam_fill("lines_race", V((0, 0, -50)), 0)

# ---------------- 12 MEET: both tips arrive at its feet: spark, it jumps, looks down at white on one side, crimson on the other
f = S("meet")
burst(F_MEET, MEET_PT + V((0, 0, 0.1)), 10, AURA_W, spread=0.8, up=1.4, size=0.05, life=12, seed=21)
burst(F_MEET, MEET_PT + V((0, 0, 0.1)), 10, AURA_R, spread=0.8, up=1.4, size=0.05, life=12, seed=22)
ev(F_MEET, "crack_hiss")
hop(baby, F_MEET + 3, BM, BM, h=0.16, dur=6)
ev(F_MEET + 3, "baby_no")
look(baby, F_MEET + 8, MEET_PT + V((0, 1.4, 0)), frm=BM, base_yaw=YAW_B1, hz=0.78)
look(baby, F_MEET + 18, MEET_PT + V((0, -1.4, 0)), frm=BM, base_yaw=YAW_B1, hz=0.78)
look(baby, E("meet"), MEET_PT + V((0, 1.2, 0)), frm=BM, base_yaw=YAW_B1, hz=0.78)
tremble(F_MEET + 12, E("meet"), YAW_B1)
A_, L_ = fcam(BM + V((0.05, 0, 0.6)), 305, 1.75, 35, dz=0.45)
shot("meet", A_, L_, lens0=35)
cam_fill("meet", A_ + V((0, 0, 0.4)), 25)

# ---------------- 13 RING_SWIRL: neither tip can pass: they shoot outward and chase each other round Ring 2's outer edge
f = S("ring_swirl")
def rsq(t, r=2.42, rc=0.7):
    """point on a rounded square (half side r, corner radius rc), t in [0,1) from the north middle, clockwise."""
    s_ = r - rc; L_ = 8 * s_ + 2 * math.pi * rc; d = (t % 1.0) * L_
    segs = [("l", (0, r), (s_, r)), ("a", (s_, s_), 90), ("l", (r, s_), (r, -s_)), ("a", (s_, -s_), 0), ("l", (s_, -r), (-s_, -r)),
            ("a", (-s_, -s_), -90), ("l", (-r, -s_), (-r, s_)), ("a", (-s_, s_), 180), ("l", (-s_, r), (0, r))]
    for sg in segs:
        if sg[0] == "l":
            a_, b_ = V((*sg[1], 0)), V((*sg[2], 0)); ln = (b_ - a_).length
            if d <= ln:
                return a_.lerp(b_, d / ln)
            d -= ln
        else:
            ln = math.pi / 2 * rc
            if d <= ln:
                ang = math.radians(sg[2] - 90 * d / ln)
                return V((sg[1][0] + rc * math.cos(ang), sg[1][1] + rc * math.sin(ang), 0))
            d -= ln
    return V((0, r, 0))
F_OUT = f + 6; F_CLOSE = f + 23
energy_line(jitter_line(MEET_PT + V((0, 0.13, 0)), V((0, 2.42, 0)), 6, 0.08, 51), ease_frames(f, F_OUT, 6), LINE_W, seed=51, branches=False)
energy_line(jitter_line(MEET_PT + V((0, -0.13, 0)), V((0, -2.42, 0)), 6, 0.08, 53), ease_frames(f, F_OUT, 6), LINE_R, seed=53, branches=False)
NR = 24
energy_line([rsq(i / NR * 0.5) for i in range(NR + 1)], ease_frames(F_OUT + 1, F_CLOSE, NR), LINE_W, seed=55, w0=0.17, w1=0.17)
energy_line([rsq(0.5 + i / NR * 0.5) for i in range(NR + 1)], ease_frames(F_OUT + 1, F_CLOSE, NR), LINE_R, seed=57, w0=0.17, w1=0.17)
RING2_GLOW = []
_rmat, RING_EM = crack_mat("CrackRing", (1.0, 0.45, 0.15), 1.8)
for (i_, j_) in RING2:
    RING2_GLOW += crack_at(i_, j_, F_CLOSE + 1 + abs(i_ + j_) % 3, _rmat, z=0.004, parent=COL_OB[(i_, j_)], seed=i_ * 7 + j_, layers=1)
burst(F_CLOSE, V((0, 0, 0.2)), 18, AURA_W, spread=2.6, up=2.0, size=0.06, life=14, seed=61)
burst(F_CLOSE, V((0, 0, 0.2)), 18, AURA_R, spread=2.6, up=2.0, size=0.06, life=14, seed=62)
ev(f + 2, "crackle", {"n": 6}); ev(F_CLOSE, "ring_close")
YAW_B2 = near(YAW_B1, 270)       # it turns on the spot and ends facing west (the sun side) for the island CU
root(baby, f + 6, loc=BM, yaw=YAW_B1); root(baby, f + 26, loc=BM, yaw=YAW_B1 + (YAW_B2 - YAW_B1) * 0.6); root(baby, E("ring_swirl"), loc=BM, yaw=YAW_B2)
pose(baby, f + 8, head=(20, 0, 30)); pose(baby, f + 20, head=(20, 0, -30)); pose(baby, E("ring_swirl"), head=(24, 0, 0))
shot("ring_swirl", V((0.0, -0.45, 9.2)), V((0.0, 0.0, 0.0)), lens0=24)
cam_fill("ring_swirl", V((0, 0, -50)), 0)

# ---------------- 14 RING2_FALL: the outer ring crumbles into the lava 2 blocks down; two dirt items pop out onto the north rim
f = S("ring2_fall")
F_R2 = f + 6
def fall_column(key, f0, seed=0, drop=4.6, dur=16, parts=10, smoke_z=LAVA_Z):
    o_ = COL_OB[key] if key in COL_OB else key
    x_, y_ = o_.location[0], o_.location[1]
    okey(o_, f0, loc=(x_, y_, -1))
    for k_ in range(1, dur + 1, 2):
        t_ = k_ / dur
        okey(o_, f0 + k_, loc=(x_, y_, -1 - drop * t_ * t_))
    hide(o_, f0 + dur + 1, True)
    for ch in o_.children:
        if ch.type != "LIGHT":
            hide(ch, f0 + dur + 1, True)
    burst(f0, V((x_, y_, 0.05)), parts, _bmat("path", "side"), spread=0.9, up=1.4, size=0.13, life=22, gravity=11.0, floor=LAVA_Z - 0.4, seed=seed)
    fz = f0 + int(dur * 0.55)
    smoke(fz, V((x_, y_, smoke_z + 0.1)), n=3, size=0.45)
    return fz
for k_, (i_, j_) in enumerate(sorted(RING2, key=lambda c: math.atan2(c[0], c[1]) % 6.283)):
    fz = fall_column((i_, j_), F_R2 + int(k_ * 12 / 16), seed=70 + k_)
    if k_ % 3 == 0:
        ev(F_R2 + int(k_ * 12 / 16), "block_break", {"bt": "dirt"})
    if k_ % 5 == 0:
        ev(fz, "lava_fizz")
gk(G_PIT, F_R2, 0.0); gk(G_PIT, F_R2 + 1, 1.0)
for x_ in RING2_GLOW:
    pass
lkey(LAVA_GLOW, F_R2 + 4, 0.0); lkey(LAVA_GLOW, F_R2 + 12, 230.0); lkey(LAVA_PT, F_R2 + 4, 0.0); lkey(LAVA_PT, F_R2 + 12, 55.0)
shake(F_R2 + 2, 6, 0.045)
# dirt items: fly out of the broken north cells, land on the rim, then spin + bob (item entities)
def item_fly(o, f0, p0, p1, f_land, f_end):
    hide(o, f0, False)
    for k_ in range(0, f_land - f0 + 1, 2):
        t_ = k_ / (f_land - f0)
        okey(o, f0 + k_, loc=V(p0).lerp(V(p1), t_) + V((0, 0, 1.2 * 4 * t_ * (1 - t_) + 0.12)), rot=(0, 0, 40 * k_))
    for ff in range(f_land, f_end + 1, 4):
        okey(o, ff, loc=V(p1) + V((0, 0, 0.13 + 0.05 * math.sin((ff - f_land) / 9.0))), rot=(0, 0, 40 * (f_land - f0) + (ff - f_land) * 7.5))
item_fly(ITEM1, F_R2 + 16, V((0.0, 2.0, 0.0)), IT1, F_R2 + 28, S("run_pickup") + 12)
item_fly(ITEM2, F_R2 + 20, V((-0.8, 2.1, 0.0)), IT2, F_R2 + 32, S("run_pickup") + 22)
ev(F_R2 + 16, "item_pop"); ev(F_R2 + 20, "item_pop")
pose(baby, F_R2 + 2, arms=(-60, 0, 0), body=(0, 0, 0)); pose(baby, F_R2 + 6, arms=(-74, 0, 0), body=(0, 0, 0))
look(baby, F_R2 + 6, V((-2.0, 0.05, -0.5)), frm=BM, base_yaw=YAW_B2)
A_, L_ = V((-3.0, -2.6, 2.0)), V((-0.4, 0.4, -0.3))      # (anim1) above the rim: no glow slab in front of the lens
shot("ring2_fall", A_, L_, *push(A_, L_, 0.03), lens0=20)
cam_fill("ring2_fall", A_ + V((0, 0, 0.6)), 40)

# ---------------- 15 ISLAND: CU on the baby (sun side): it looks at the edge, hugs the poppy, trembling starts
f = S("island")
look(baby, f, V((-1.6, 0.05, -0.6)), frm=BM, base_yaw=YAW_B2)
look(baby, f + 14, V((-1.4, -0.9, -0.5)), frm=BM, base_yaw=YAW_B2)
look(baby, E("island"), V((-1.4, 0.9, -0.5)), frm=BM, base_yaw=YAW_B2)
pose(baby, f + 4, arms=(-74, 0, 0)); pose(baby, f + 12, arms=(-66, 0, 0))
tremble(f + 6, E("island"), YAW_B2)
ev(f + 6, "baby_whimper")
A_, L_ = fcam(BM + V((0, 0, 0.82)), 188, 1.35, 40, dz=0.3)
shot("island", A_, L_, lens0=40)
cam_fill("island", A_ + V((0, 0, 0.3)), 25)

# ---------------- 16 RING1_FALL: a new crack ring at its feet, the inner ring crumbles: one block left
f = S("ring1_fall")
RING1_GLOW = []
for (i_, j_) in RING1:
    RING1_GLOW += crack_at(i_, j_, f + 1 + (abs(i_) + abs(j_)) * 2, _rmat, z=0.004, parent=COL_OB[(i_, j_)], seed=i_ * 5 + j_ + 3, layers=1)
F_R1 = f + 10
for k_, (i_, j_) in enumerate(sorted(RING1, key=lambda c: math.atan2(c[0], c[1]) % 6.283)):
    fz = fall_column((i_, j_), F_R1 + int(k_ * 10 / 8), seed=90 + k_)
    if k_ % 3 == 0:
        ev(F_R1 + int(k_ * 10 / 8), "block_break", {"bt": "dirt"})
    if k_ % 4 == 0:
        ev(fz, "lava_fizz")
ev(f + 1, "crackle", {"n": 3})
pose(baby, F_R1, arms=(-66, 0, 0), body=(0, 0, 0)); pose(baby, F_R1 + 2, arms=(-82, 0, 0), body=(-6, 0, 0)); pose(baby, F_R1 + 10, arms=(-74, 0, 0), body=(0, 0, 0))
look(baby, F_R1 + 2, V((-0.5, 1.2, -0.8)), frm=BM, base_yaw=YAW_B2); look(baby, F_R1 + 12, V((0.6, -1.2, -0.8)), frm=BM, base_yaw=YAW_B2)
shake(F_R1 + 2, 5, 0.04)
ev(F_R1 + 2, "baby_no")
A_, L_ = fcam(BM + V((0.3, 0, 0.2)), 135, 3.7, 24, dz=3.0)
shot("ring1_fall", A_, L_, lens0=24)
cam_fill("ring1_fall", A_ + V((0, 0, 0.5)), 40)

# ---------------- 17 PILLAR_REVEAL: the baby tiny on one block over the lava, 2 m to every edge
f = S("pillar_reveal")
look(baby, f, V((0, 2.5, 0.2)), frm=BM, base_yaw=YAW_B2)
look(baby, E("pillar_reveal"), V((0, -2.5, 0.2)), frm=BM, base_yaw=YAW_B2)
tremble(f, E("pillar_reveal"), YAW_B2)
ev(f + 8, "lava_pop")
A_, L_ = V((0.0, -3.6, 9.6)), V((0.0, 0.1, -0.5))
shot("pillar_reveal", A_, L_, *push(A_, L_, 0.06), lens0=22)
cam_fill("pillar_reveal", V((0, 0, -50)), 0)

# energy-line segments lying on a breakable cell ride (and fall) with that column
for _o in LINE_OBS:
    _c = (int(round(_o.location[0])), int(round(_o.location[1])))
    if _c in COL_OB:
        _p = COL_OB[_c]; _o.parent = _p; _o.location = V(_o.location) - V(_p.location)

# line segments still lying on the pillar top would float over the baby's feet: gone with the ring collapse
for _o in LINE_OBS:
    if _o.parent is PILLAR or _o.parent in [COL_OB[c] for c in RING1]:
        hide(_o, F_R2, True)

# ================================================================== BEAT 3 — SUSPENSE (f600-959)
# ---------------- 18 CRACK1: low inside the pit: crack stage 1 on the pillar's lower block, a chunk drops into the lava
f = S("crack1")
F_C1 = f + 6
PCR1 = pillar_cracks(CR1, -1.0, 0.0, F_C1, "a")
burst(f + 18, V((-0.45, -0.3, -1.55)), 5, _bmat("dirt", "side"), spread=0.25, up=0.3, size=0.12, life=18, gravity=10.0, floor=LAVA_Z - 0.3, seed=111)
smoke(f + 26, V((-0.6, -0.4, LAVA_Z + 0.1)), n=3, size=0.4)
ev(F_C1, "stone_hit"); ev(f + 12, "stone_hit"); ev(f + 27, "lava_fizz")
tremble(f, E("crack1"), YAW_B2)
shot("crack1", V((-2.15, -1.25, -1.05)), V((0.0, 0.0, -0.5)), lens0=20)
cam_fill("crack1", V((-1.3, -0.6, -0.6)), 30, (1.0, 0.75, 0.55))

# ---------------- 19 TREMBLE: high CU: it trembles, hugs the poppy, looks down at the lava, then up
f = S("tremble")
YAW_B3 = near(YAW_B2, 225)
root(baby, f, loc=BM, yaw=YAW_B3)
look(baby, f + 4, V((-0.4, 0.4, -2.1)), frm=BM, base_yaw=YAW_B3)
look(baby, f + 20, V((-0.6, -0.7, -2.1)), frm=BM, base_yaw=YAW_B3)
look(baby, f + 30, V((-3.0, 2.0, 1.6)), frm=BM, base_yaw=YAW_B3)
look(baby, E("tremble"), V((-3.0, 2.0, 1.6)), frm=BM, base_yaw=YAW_B3)
pose(baby, f, arms=(-74, 0, 0)); pose(baby, f + 16, arms=(-80, 0, 0))
tremble(f, E("tremble"), YAW_B3, amp=1.4)
ev(f + 8, "baby_whimper"); ev(f + 24, "lava_pop")
A_, L_ = fcam(BM + V((0, 0, 0.82)), 168, 1.25, 40, dz=0.65)
shot("tremble", A_, L_, lens0=40)
cam_fill("tremble", A_ + V((0, 0, 0.3)), 25)

# ---------------- 20 E_PASSES: 303 walks along the south rim, glances at the baby, smirks, keeps walking (aura up)
f = S("e_passes")
root(ent, f, loc=E_DUEL, yaw=180)
pose(ent, f, arm_r=(-12, 0, 22), arm_l=(-12, 0, -22), head=(2, 0, 0))
walk(ent, f + 2, f + 18, E_DUEL, E_RIM, yaw=180, period=14, amp=28, lean=3, arms=False)
YAW_EW = near(180, yaw_to(E_RIM, E_PAST))
root(ent, f + 21, loc=E_RIM, yaw=YAW_EW)
walk(ent, f + 21, E("e_passes") - 1, E_RIM, E_PAST, yaw=YAW_EW, period=14, amp=28, lean=3, arms=False)
for ff in (f + 6, f + 30, E("e_passes")):
    pose(ent, ff, arm_r=(-12, 0, 22), arm_l=(-12, 0, -22))
look(ent, f + 20, headp(BM, 0.8), frm=E_RIM, base_yaw=YAW_EW)
look(ent, f + 30, headp(BM, 0.8), frm=E_RIM + (E_PAST - E_RIM) * 0.3, base_yaw=YAW_EW)
pose(ent, f + 38, head=(2, 0, 0)); pose(ent, E("e_passes"), head=(2, 0, 0))
face(ent, f + 26, "smirk")
tremble(f, E("e_passes"), YAW_B3)
ev(f + 10, "ent_ambient")
EPA, EPL = V((-4.9, -5.4, 0.95)), V((-0.7, -2.4, 1.05))
shot("e_passes", EPA, EPL, EPA + V((-0.15, 0.25, 0)), V((-1.8, -2.5, 1.05)), lens0=22)
cam_fill("e_passes", EPA + V((0.6, 0.6, 0.8)), 50)

# ---------------- 21 CRACK2: medium on the pillar: crack stage 2 on both blocks, a corner chunk falls, the baby wobbles
f = S("crack2")
F_C2 = f + 4
PCR2 = pillar_cracks(CRACK_D, -1.0, 1.0, F_C2, "b", lift=0.007)
burst(f + 14, V((0.42, 0.4, -0.15)), 4, _bmat("path", "side"), spread=0.2, up=0.4, size=0.12, life=20, gravity=10.0, floor=LAVA_Z - 0.3, seed=121)
smoke(f + 24, V((0.5, 0.4, LAVA_Z + 0.1)), n=2, size=0.4)
ev(F_C2, "stone_break"); ev(f + 25, "lava_fizz")
YAW_B4 = near(YAW_B3, 180)
root(baby, f + 4, loc=BM, yaw=YAW_B3); root(baby, f + 14, loc=BM, yaw=YAW_B4)
pose(baby, F_C2 + 1, body=(0, 0, -6), arms=(-84, 0, 0)); pose(baby, F_C2 + 5, body=(0, 0, 5)); pose(baby, F_C2 + 9, body=(0, 0, -3)); pose(baby, F_C2 + 13, body=(0, 0, 0))
look(baby, f + 6, V((0.0, 0.0, -1.5)), frm=BM, base_yaw=YAW_B3); look(baby, E("crack2"), V((0.4, 0.3, -1.5)), frm=BM, base_yaw=YAW_B4)
A_, L_ = V((2.15, 0.45, -0.2)), V((-0.1, 0.0, -0.3))
shot("crack2", A_, L_, lens0=20)
cam_fill("crack2", A_ + V((0, 0, 0.4)), 30, (1.0, 0.8, 0.6))

# ---------------- 22 H_HESITATE: held CU: baby -> 303 -> baby, stern -> worry, a swallow (his aura still up)
f = S("h_hesitate")
root(hero, f, loc=H_DUEL, yaw=0)
eyes(hero, f, 2.8); eyes(hero, E("h_hesitate"), 2.8); eyes(hero, S("balance"), 4.0)
look(hero, f + 4, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
look(hero, f + 30, headp(E_PAST), frm=H_DUEL, base_yaw=0)
look(hero, f + 50, headp(E_PAST), frm=H_DUEL, base_yaw=0)
look(hero, f + 60, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
look(hero, f + 68, headp(BM, 0.8), frm=H_DUEL, base_yaw=0, extra=(3, 0, 0))
look(hero, f + 74, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
face(hero, f + 44, "worry")
tremble(f, E("h_hesitate"), YAW_B4)
A_, L_ = fcam(H_DUEL + V((0, 0, 1.68)), 238, 1.55, 50, dz=-0.12)
shot("h_hesitate", A_, L_, *push(A_, L_, 0.13), lens0=50)
cam_fill("h_hesitate", A_ + V((0.2, 0, 0.3)), 18, (1.0, 0.85, 0.75))

# ---------------- 23 BALANCE -> "h_tries": he pushes a hand at the pillar: his aura can only blast: a white pulse flies off, the crimson creeps in
f = S("balance")
pose(hero, f, arm_r=(-12, 0, 24), arm_l=(-12, 0, -24))
pose(hero, f + 4, arm_r=(-40, 0, 20))
pose(hero, f + 10, arm_r=(-88, 0, 4), body=(4, 0, 0))
pose(hero, f + 22, arm_r=(-86, 0, 4), body=(4, 0, 0))
look(hero, f + 6, headp(BM, 0.5), frm=H_DUEL, base_yaw=0)
eyes(hero, f + 8, 4.0); eyes(hero, f + 14, 7.0); eyes(hero, f + 20, 4.0)
F_PULSE = f + 14; F_HIT = S("crack3_look") + 4
HAND_T = hand_r(H_DUEL, 0.0, {"arm_r": (-88, 0, 4), "body": (4, 0, 0)})
PULSE_TGT = V((0.0, 0.42, -0.25))
PULSE = []
for q in range(5):
    o_ = box("Pulse", (1, 1, 1), AURA_W, (0, 0, 0), origin_bottom=False); PULSE.append(o_)
    s_ = 0.26 * (1 - q * 0.17); lag = q * 1
    okey(o_, F_PULSE - 1 + lag, loc=HAND_T, scale=0)
    nk = F_HIT - F_PULSE
    for k_ in range(0, nk + 1):
        t_ = k_ / nk
        okey(o_, F_PULSE + k_ + lag, loc=HAND_T.lerp(PULSE_TGT, t_) + V((0, 0, 0.25 * math.sin(t_ * math.pi))), scale=s_, rot=(k_ * 0.5, k_ * 0.3, 0))
    okey(o_, F_HIT + lag + 1, scale=0)
ev(F_PULSE, "pulse")
gk(G_B, f + 8, 0.0); gk(G_B, E("balance"), 1.4)
face(hero, f + 2, "stern"); face(hero, f + 24, "worry")
A_, L_ = fcam(H_DUEL + V((0, 0, 1.3)), 200, 3.4, 24, dz=-0.3)
shot("balance", A_, L_ + V((0, -0.4, 0.15)), lens0=24)
cam_fill("balance", A_ + V((0, 0, 0.5)), 35)

# ---------------- 24 CRACK3_LOOK: the pulse hits the pillar: red-hot cracks, it shivers; inner cut: the baby looks up straight at him
f = S("crack3_look")
F_C3 = F_HIT
PCR3 = pillar_cracks(CR3, -1.0, 1.0, F_C3, "c", lift=0.010)
burst(F_C3, PULSE_TGT + V((0, 0.05, 0)), 14, AURA_W, spread=1.2, up=1.0, size=0.06, life=12, seed=131)
burst(F_C3 + 2, V((0.0, 0.0, -0.4)), 6, _bmat("dirt", "side"), spread=0.35, up=0.2, size=0.09, life=20, gravity=10.0, floor=LAVA_Z - 0.3, seed=132)
for k_ in range(0, 12, 2):
    okey(PILLAR, F_C3 + 2 + k_, loc=(0.02 * (1 if k_ % 4 else -1), 0.0, -1))
okey(PILLAR, F_C3 + 14, loc=(0, 0, -1))
shake(F_C3, 4, 0.035)
ev(F_C3, "stone_break_hot"); ev(F_C3 + 6, "lava_pop")
pose(baby, F_C3 + 1, body=(0, 0, 0), arms=(-88, 0, 0)); pose(baby, F_C3 + 6, arms=(-78, 0, 0))
pose(baby, F_C3 + 1, head=(14, 0, 0))      # (anim1) straight-down target gave an arbitrary 75 deg head yaw
F_IC3 = f + 22
INNER_CUTS.add(F_IC3)
pose(baby, F_IC3 - 2, head=(14, 0, 0))
look(baby, F_IC3 + 4, headp(H_DUEL), frm=BM, base_yaw=YAW_B4)
look(baby, E("crack3_look"), headp(H_DUEL), frm=BM, base_yaw=YAW_B4)
tremble(F_C3 + 6, E("crack3_look"), YAW_B4, amp=1.6)
ev(F_IC3 + 4, "baby_hmm")
CA_, CL_ = fcam(V((-0.15, 0.0, -0.05)), 222, 2.9, 28, dz=0.5)
ck(f, CA_, CL_, 28); ck(F_IC3 - 1, CA_, CL_, 28)
CB_, CLB_ = fcam(BM + V((0, 0, 0.82)), 84, 1.3, 40, dz=0.55)
ck(F_IC3, CB_, CLB_, 40); ck(E("crack3_look"), *push(CB_, CLB_, 0.04), 40)
CAMS["crack3_look"] = (V(CB_), V(CLB_), 40)
cam_fill("crack3_look", CA_ + V((0, 0, 0.5)), 30, (1.0, 0.8, 0.6))
CAM_FILL.location = CB_ + V((0, 0, 0.4)); CAM_FILL.keyframe_insert("location", frame=F_IC3); lkey(CAM_FILL, F_IC3, 22)

# ---------------- 25 H_DECIDE: ECU: he meets the look; the hand comes down, the brows soften, a small nod
f = S("h_decide")
pose(hero, f, arm_r=(-60, 0, 10), body=(2, 0, 0))
pose(hero, f + 12, arm_r=(-12, 0, 24), body=(0, 0, 0))
look(hero, f, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
face(hero, f + 10, "soft")
look(hero, f + 20, headp(BM, 0.8), frm=H_DUEL, base_yaw=0, extra=(6, 0, 0)); look(hero, f + 26, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
look(hero, E("h_decide"), headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
eyes(hero, f, 2.6); eyes(hero, f + 24, 2.3); eyes(hero, E("h_decide"), 2.3); eyes(hero, S("aura_off"), 4.0)
A_, L_ = fcam(H_DUEL + V((0, 0, 1.7)), 236, 1.35, 50, dz=-0.02)
shot("h_decide", A_, L_, lens0=50)
cam_fill("h_decide", A_ + V((0.2, 0, 0.3)), 14, (1.0, 0.85, 0.75))

# ================================================================== BEAT 4 — CHOICE (f960-1199)
ZL = V((0, 0, 0.018))
def solve_arm_p(root_loc, yaw, rots, target, pitch=0.0, arm="arm_r", px=HAND_PX, rx_rng=(-180, 30), rz_rng=(-70, 70)):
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
                rr = dict(rots); rr[arm] = (a, 0.0, b)
                d = (fk("player", root_loc, yaw, rr, arm, px, pitch=pitch) - V(target)).length
                if best is None or d < best[0]:
                    best = (d, a, b)
                b += st
            a += st
    return (round(best[1], 2), 0.0, round(best[2], 2)), best[0]

# ---------------- 26 AURA_OFF: he kills his aura: cubes drop, eyes dim, the white glow dies, the crimson floods to his feet; total silence
f = S("aura_off")
F_OFF = f + 2
burst(F_OFF, H_DUEL + V((0, 0, 1.1)), 16, AURA_W, spread=0.75, up=0.3, size=0.07, life=26, gravity=9.0, floor=0.035, seed=141)
pose(hero, f, arm_r=(-12, 0, 24), arm_l=(-12, 0, -24), head=(0, 0, 0))
pose(hero, F_OFF + 10, arm_r=(0, 0, 3), arm_l=(0, 0, -3))
eyes(hero, F_OFF, 4.0); eyes(hero, F_OFF + 10, 2.2)
face(hero, f, "soft")
gk(G_RW, F_OFF, 5.5); gk(G_RW, F_OFF + 22, 0.0)
gk(G_B, f + 14, 1.4); gk(G_B, f + 36, 5.9); gk(G_B, f + 37, 30.0)
gk(G_RR, f + 14, 11.0); gk(G_RR, f + 36, 13.0)
for s_, v_ in ((CRACK_W_EM, 3.5),):
    s_.default_value = v_; s_.keyframe_insert("default_value", frame=F_OFF)
    s_.default_value = 0.0; s_.keyframe_insert("default_value", frame=F_OFF + 14)
_lw = LINE_W.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
_lw.default_value = 7.0; _lw.keyframe_insert("default_value", frame=F_OFF); _lw.default_value = 0.0; _lw.keyframe_insert("default_value", frame=F_OFF + 14)
sun_key(f, 3.6, (1.0, 0.8, 0.56)); sun_key(f + 40, 3.9, (1.0, 0.72, 0.45))
grade(f, (0.98, 1.0, 1.05)); grade(f + 30, (1.05, 1.0, 0.94))
look(hero, f, headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
look(hero, f + 24, V((0.0, 4.4, 0.0)), frm=H_DUEL, base_yaw=0)        # eyes drop to the crimson at his feet
look(hero, E("aura_off"), headp(BM, 0.8), frm=H_DUEL, base_yaw=0)
ev(f, "silence_begin"); ev(f + 19, "power_off_soft")
A_, L_ = fcam(H_DUEL + V((0, 0, 1.25)), 228, 2.9, 22, dz=-0.7)
shot("aura_off", A_, L_ + V((0, 0, 0.2)), *push(A_, L_ + V((0, 0, 0.2)), 0.07), lens0=22)
cam_fill("aura_off", A_ + V((0, 0, 0.6)), 35)

# ---------------- 27 E_SMIRK: 303 sees it and smirks: he thinks he has won
f = S("e_smirk")
YAW_EP = near(YAW_EW, yaw_to(E_PAST, H_DUEL))
root(ent, f, loc=E_PAST, yaw=YAW_EP)
pose(ent, f, arm_r=(-12, 0, 22), arm_l=(-12, 0, -22), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
look(ent, f, headp(H_DUEL), frm=E_PAST, base_yaw=YAW_EP)
look(ent, E("e_smirk"), headp(H_DUEL), frm=E_PAST, base_yaw=YAW_EP, extra=(-4, 0, 6))
face(ent, f, "smirk"); eyes(ent, f, 3.2); eyes(ent, f + 4, 4.0); eyes(ent, E("e_smirk"), 4.0); eyes(ent, S("run_pickup"), 6.0)
ev(f + 2, "ent_ambient")
A_, L_ = fcam(E_PAST + V((0, 0, 1.6)), 52, 1.8, 45, dz=-0.1)
shot("e_smirk", A_, L_, lens0=45)
cam_fill("e_smirk", A_ + V((0, 0, 0.3)), 22)

# ---------------- 28 RUN_PICKUP: he runs to the rim, picking up the two dirt items on the way; ends sneaking at the edge
f = S("run_pickup")
F_RUN0, F_RUN1 = f + 2, f + 26
walk(hero, F_RUN0, F_RUN1, H_DUEL, H_RIM, yaw=0, period=10, amp=46, bob=0.05, lean=12, arm_amp=1.0)
def t_at(y):
    return F_RUN0 + (H_DUEL.y - y) / (H_DUEL.y - H_RIM.y) * (F_RUN1 - F_RUN0)
F_PK1, F_PK2 = int(round(t_at(IT1.y + 0.7))), int(round(t_at(IT2.y + 0.7)))
for o_, fp, p_ in ((ITEM1, F_PK1, IT1), (ITEM2, F_PK2, IT2)):
    okey(o_, fp - 1, loc=p_ + V((0, 0, 0.15)))
    okey(o_, fp + 2, loc=V((p_.x * 0.3, p_.y + 0.5, 0.9)))
    hide(o_, fp + 3, True)
    ev(fp + 3, "pickup")
hide(DIRT_H, F_PK1 + 3, False)
pose(hero, F_RUN1, body=(SNEAK, 0, 0), arm_r=(-20, 0, 0), arm_l=(-10, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
pose(hero, F_RUN1 + 6, body=(SNEAK, 0, 0), arm_r=(-22, 0, 0), arm_l=(-12, 0, 0))
look(hero, F_RUN1 + 2, V((0.0, 1.6, -0.6)), frm=H_RIM, base_yaw=0)
face(hero, f, "worry")
ev(F_RUN0 + 2, "sprint")
ck(f, V((-3.3, 5.6, 1.3)), V((0.0, 4.4, 1.0)), 24)
ck(f + 18, V((-3.0, 4.3, 1.25)), V((0.0, 3.2, 0.9)), 24)
ck(E("run_pickup"), V((-2.8, 3.4, 1.2)), V((0.0, 2.6, 0.75)), 24)
CAMS["run_pickup"] = (V((-3.3, 5.6, 1.3)), V((0.0, 4.4, 1.0)), 24)
cam_fill("run_pickup", V((-2.4, 4.6, 2.0)), 40)

# ---------------- 29 BRIDGE: sneaking at the edge he places D1, steps onto it, places D2, then reaches out: "come"
f = S("bridge")
F_D1, F_D2 = f + 6, f + 27
pose(hero, F_D1 - 5, arm_r=(-25, 0, 0)); pose(hero, F_D1 - 1, arm_r=(-72, 0, 8)); pose(hero, F_D1 + 1, arm_r=(-78, 0, 8)); pose(hero, F_D1 + 6, arm_r=(-30, 0, 0))
hide(D1, F_D1, False); ev(F_D1, "place")
look(hero, F_D1 - 4, V((0.0, 2.0, -0.6)), frm=H_RIM, base_yaw=0)
walk(hero, F_D1 + 6, F_D1 + 18, H_RIM, H_D1, yaw=0, period=12, amp=12, bob=0.0, lean=SNEAK, arms=False)
pose(hero, F_D1 + 18, body=(SNEAK, 0, 0), arm_r=(-30, 0, 0), arm_l=(-12, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
look(hero, F_D1 + 16, V((0.0, 1.0, -0.6)), frm=H_D1, base_yaw=0)
pose(hero, F_D2 - 4, arm_r=(-28, 0, 0)); pose(hero, F_D2 - 1, arm_r=(-70, 0, 8)); pose(hero, F_D2 + 1, arm_r=(-76, 0, 8)); pose(hero, F_D2 + 5, arm_r=(-20, 0, 0))
hide(D2, F_D2, False); hide(DIRT_H, F_D2, True); ev(F_D2, "place")
pose(hero, F_D2 + 3, arm_l=(-12, 0, 0)); pose(hero, F_D2 + 10, arm_l=(-74, 0, -6)); pose(hero, E("bridge"), arm_l=(-70, 0, -6))
look(hero, F_D2 + 4, headp(BM, 0.85), frm=H_D1, base_yaw=0)
face(hero, F_D2 + 4, "soft")
look(baby, f, headp(H_RIM, 1.0), frm=BM, base_yaw=YAW_B4)
look(baby, F_D2 + 2, V((0, 1.0, -0.2)), frm=BM, base_yaw=YAW_B4)
look(baby, E("bridge"), headp(H_D1, 1.1), frm=BM, base_yaw=YAW_B4)
tremble(f, E("bridge"), YAW_B4)
A_, L_ = V((-3.1, -0.3, 1.5)), V((0.0, 1.4, 0.25))
shot("bridge", A_, L_, lens0=18)
cam_fill("bridge", A_ + V((0, 0, 0.6)), 40)

# ---------------- 30 PILLAR_GIVES: it looks at D2, lifts a foot, and the pillar breaks; it drops
f = S("pillar_gives")
F_BRK = f + 14
look(baby, f + 1, V((0.0, 0.95, 0.0)), frm=BM, base_yaw=YAW_B4)
pose(baby, f + 6, leg_r=(0, 0, 0), leg_l=(0, 0, 0)); pose(baby, f + 10, leg_r=(-26, 0, 0))
pose(baby, F_BRK, leg_r=(-30, 0, 0))
fall_column((0, 0), F_BRK, seed=151, drop=4.8, dur=16, parts=14)
ev(F_BRK, "pillar_break"); ev(F_BRK + 10, "lava_fizz")
# the fall: from the pillar top to the catch point in 8 frames (MC gravity ~1 m in 8 frames), drifting a little west
for k_ in range(0, 9):
    t_ = k_ / 8.0
    p_ = BM.lerp(V((B_CATCH.x, B_CATCH.y, 0.0)), min(1.0, k_ / 2.0)); p_.z = B_CATCH.z * (0.4 * t_ + 0.6 * t_ * t_)
    root(baby, F_BRK + 1 + k_, loc=p_, yaw=YAW_B4)
    sw = 22 * math.sin(k_ * 1.3)
    baby.key(F_BRK + 1 + k_, leg_r=(sw, 0, 0), leg_l=(-sw, 0, 0), body=(0, 0, 0), arms=(-60, 0, 0))
look(baby, F_BRK + 2, headp(H_D1, 1.0), frm=BM, base_yaw=YAW_B4)
ev(F_BRK + 1, "baby_no")
# Herobrine dives: sneak on D1 -> prone on D2/D1 (rigid MC body pivots on the feet), the right arm reaching down
F_DIVE0, F_DIVE1 = f + 9, S("catch") + 0
root(hero, F_DIVE0, loc=H_D1, yaw=0, pitch=0)
pose(hero, F_DIVE0, body=(SNEAK, 0, 0), arm_r=(-20, 0, 0), arm_l=(-70, 0, -6), head=(14, 0, 0))
pose(hero, F_DIVE0 + 3, body=(SNEAK + 6, 0, 0), arm_r=(-40, 0, -6), arm_l=(-30, 0, -6))
for k_, (pt, bd) in enumerate(((10, 30), (34, 18), (62, 8), (82, 2), (90, 0))):
    ff = F_DIVE0 + 5 + k_ * 2 if k_ < 4 else F_DIVE1
    u_ = (k_ + 1) / 5
    p_ = H_D1.lerp(H_PRONE, u_); p_.z = 0.13 * math.sin(R(pt)) + 0.004 if k_ < 4 else H_PRONE.z
    root(hero, ff, loc=p_, yaw=0, pitch=pt)
    arx = -(pt + bd) + (0, 6, 9, -6)[k_] if k_ < 4 else A_CATCH[0]
    pose(hero, ff, body=(bd, 0, 0), arm_r=(arx, 0, 0 if k_ < 4 else -10), arm_l=(-30 + 30 * u_, 0, -6 + 6 * u_), head=(14 - 14 * u_, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
face(hero, F_DIVE0, "worry")
ev(F_DIVE0 + 6, "dive")
A_, L_ = fcam(V((-0.25, 0.25, 0.25)), 126, 2.3, 28, dz=0.75)
shot("pillar_gives", A_, L_, lens0=28)
cam_fill("pillar_gives", A_ + V((0, 0, 0.4)), 30)

# ---------------- 31 CATCH: low in the pit looking up: the hand closes on the crossed arms; the baby jerks to a stop; the poppy still in its arms
f = S("catch")
F_CATCH = f + 2
root(hero, F_CATCH, loc=H_PRONE, yaw=0, pitch=90)
pose(hero, F_CATCH, arm_r=A_CATCH, body=(0, 0, 0), arm_l=(0, 0, 0), head=(0, 0, 0))
H_HAND0 = fk("player", H_PRONE + ZL, 0.0, {"arm_r": A_CATCH}, "arm_r", HAND_PX, pitch=90.0)
G_OFF = H_HAND0 - B_CATCH
print("CATCH hand", tuple(round(c, 3) for c in H_HAND0), "grip offset", tuple(round(c, 3) for c in G_OFF))
root(baby, F_CATCH, loc=B_CATCH, yaw=YAW_B4)
for k_ in range(0, 22, 2):
    sw = 18 * math.exp(-k_ / 10.0) * math.cos(k_ * 0.55)
    baby.key(F_CATCH + k_, leg_r=(sw, 0, 0), leg_l=(sw * 0.8, 0, 0), arms=(-60, 0, 0), body=(0, 0, 0))
look(baby, F_CATCH + 2, headp(H_PRONE + V((0, -1.4, 0)), 0.3), frm=B_CATCH, base_yaw=YAW_B4, hz=0.78)
shake(F_CATCH, 4, 0.035)
smoke(f + 6, V((0.1, 0.0, LAVA_Z + 0.1)), n=4, size=0.5)
burst(f + 5, V((0.0, 0.0, LAVA_Z + 0.05)), 6, flat_mat("LavaPopC", (1.0, 0.55, 0.12), emission=8.0), spread=0.5, up=2.0, size=0.06, life=12, gravity=9.0, floor=LAVA_Z, seed=161)
ev(F_CATCH, "catch")
A_, L_ = V((-1.5, -1.7, -1.0)), V((-0.2, 0.2, -0.3))
shot("catch", A_, L_, lens0=22)
cam_fill("catch", V((-1.2, -0.4, -0.7)), 28, (1.0, 0.8, 0.6))

# ---------------- 32 PULL_UP: struggle, then he heaves it up to the edge; it scrambles onto D2; he pushes up to a sneak
f = S("pull_up")
for k_ in range(0, 12, 2):
    pose(hero, f + k_, arm_r=(A_CATCH[0] + (0.8 if k_ % 4 else -0.8), 0, A_CATCH[2]), head=(-6 if k_ % 4 else -3, 0, 0))
F_HV0, F_HV1 = f + 12, f + 24
# heave: a rigid arm keeps the hand 0.66 m from the shoulder, so the baby swings in an arc: out in front of his face, up over, onto D2
RX_END = -310.0
HV_OFF = [(0, 0, 0), (0.01, -0.01, -0.02), (0.02, 0, -0.03), (0.01, 0.03, -0.03), (0, 0.01, -0.02), (0, 0, 0.0), (0, 0, 0.03), (0, 0, 0.06), (0, 0, 0.06), (0, 0, 0.06), (0, 0, 0.06), (0, 0, 0.06), (0, 0, 0.06)]   # v4/plan/heave2.py: keeps the hand 1.5-2.5 cm off the bar
_ar = A_CATCH
for ff in range(F_HV0, F_HV1 + 1):
    t_ = (ff - F_HV0) / (F_HV1 - F_HV0); u_ = t_ * t_ * (3 - 2 * t_)
    _ar = (A_CATCH[0] + (RX_END - A_CATCH[0]) * u_, 0.0, A_CATCH[2])
    hp_ = fk("player", H_PRONE + ZL, 0.0, {"arm_r": _ar}, "arm_r", HAND_PX, pitch=90.0)
    bp_ = hp_ - G_OFF + V(HV_OFF[ff - F_HV0])
    root(baby, ff, loc=bp_, yaw=YAW_B4)
    pose(hero, ff, arm_r=_ar, head=(-10 * math.sin(u_ * math.pi), 0, 0))
    baby.key(ff, leg_r=(14 * math.sin(ff * 0.9), 0, 0), leg_l=(-14 * math.sin(ff * 0.9), 0, 0), arms=(-60, 0, 0), body=(0, 0, 0))
BPATH = [(F_HV1, bp_)]
print("HEAVE end baby", tuple(round(c, 3) for c in bp_))
ev(F_HV0, "strain"); ev(F_HV0 + 4, "baby_hmm")
# release: it scrambles onto D2 (hop north), he pushes up to a sneak on the bridge
B_ON_D2 = V((-0.40, 0.88, 0.0))
hop(baby, F_HV1 + 1, BPATH[-1][1], B_ON_D2, h=0.14, dur=6)
root(baby, F_HV1 + 1, loc=BPATH[-1][1], yaw=YAW_B4)
H_UP = V((0.44, 1.52, 0.0))
pose(hero, F_HV1, arm_r=_ar); pose(hero, F_HV1 + 2, arm_r=(-240, 0, -10)); pose(hero, F_HV1 + 4, arm_r=(-120, 0, -6)); root(hero, F_HV1 + 4, loc=H_PRONE, yaw=0, pitch=90)
for k_, (pt, bd) in enumerate(((70, 0), (45, 8), (20, 16), (0, 20))):
    ff = F_HV1 + 5 + k_ * 2
    u_ = (k_ + 1) / 4
    _p = H_PRONE.lerp(H_UP, u_); _p.z = 0.13 * math.sin(R(pt)) + 0.004
    root(hero, ff, loc=_p, yaw=0, pitch=pt)
    pose(hero, ff, body=(bd, 0, 0), arm_r=(-(pt + bd), 0, 0), arm_l=(-(pt + bd) * 0.9, 0, 0), head=(-10 + 20 * u_, 0, 0))
root(hero, E("pull_up"), loc=H_UP, yaw=0, pitch=0)
pose(hero, E("pull_up"), body=(20, 0, 0), arm_r=(-10, 0, 0), arm_l=(-10, 0, 0), head=(10, 0, 0))
look(baby, F_HV1 + 8, headp(H_UP, 1.4), frm=B_ON_D2, base_yaw=YAW_B4)
ev(F_HV1 + 7, "land_soft")
A_, L_ = V((-2.3, 1.3, 0.9)), V((-0.1, 0.6, 0.25))
shot("pull_up", A_, L_, lens0=18)
cam_fill("pull_up", A_ + V((0, 0, 0.4)), 30)

# ---------------- 33 BREATH: both on the bridge catching their breath
f = S("breath")
for k_ in range(0, 24, 6):
    pose(hero, f + k_, head=(12, 0, 0), arm_r=(-10, 0, 0), arm_l=(-10, 0, 0), body=(20, 0, 0))
    pose(hero, f + k_ + 3, head=(4, 0, 0), arm_r=(-14, 0, 2), arm_l=(-14, 0, -2), body=(16, 0, 0))
look(hero, f + 4, headp(B_ON_D2, 0.85), frm=H_UP, base_yaw=0)
look(baby, f, headp(H_UP, 1.45), frm=B_ON_D2, base_yaw=YAW_B4)
pose(baby, f, arms=(-74, 0, 0))
tremble(f + 1, E("breath"), YAW_B4)
A_, L_ = V((-1.6, -1.6, 2.4)), V((0.15, 1.2, 0.75))      # (anim1) baby left-low, his face clear
shot("breath", A_, L_, lens0=24)
cam_fill("breath", A_ + V((0, 0, 0.5)), 30)

# ================================================================== BEAT 5 — THANKS (f1200-1409)
# ---------------- 34 BACK_TO_RIM: side by side along the bridge to the solid rim; they turn to each other
f = S("back_to_rim")
YAW_N = near(0, 180)
root(hero, f, loc=H_UP, yaw=0); root(hero, f + 3, loc=H_UP, yaw=YAW_N)
pose(hero, f + 3, body=(4, 0, 0))
walk(hero, f + 4, f + 26, H_UP, HE, yaw=YAW_N, period=14, amp=24, lean=2, arms=False)
for ff in range(f + 4, f + 27, 2):
    pose(hero, ff, arm_l=(-24, 0, -10), arm_r=(0, 0, 0))
YAW_G = near(YAW_N, yaw_to(HE, B_GIFT))
root(hero, f + 30, loc=HE, yaw=YAW_G)
pose(hero, f + 30, body=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0), arm_l=(0, 0, 0), arm_r=(0, 0, 0))
YAW_BN = near(YAW_B4, 180)
root(baby, f + 2, loc=B_ON_D2, yaw=YAW_BN)
walk(baby, f + 3, f + 30, B_ON_D2, B_GIFT, yaw=YAW_BN, period=8, amp=28, arms=False, lean=2)
YAW_BG = near(YAW_BN, yaw_to(B_GIFT, HE))
root(baby, E("back_to_rim"), loc=B_GIFT, yaw=YAW_BG)
pose(baby, E("back_to_rim"), leg_l=(0, 0, 0), leg_r=(0, 0, 0), body=(0, 0, 0), arms=(-66, 0, 0))
look(hero, f + 10, headp(B_GIFT + V((0, -0.6, 0)), 0.8), frm=H_UP.lerp(HE, 0.4), base_yaw=YAW_N)
look(hero, E("back_to_rim"), headp(B_GIFT, 0.85), frm=HE, base_yaw=YAW_G)
look(baby, E("back_to_rim"), headp(HE), frm=B_GIFT, base_yaw=YAW_BG)
face(hero, f, "soft")
A_ = V((-3.0, 0.6, 1.8))      # (anim1) side-on pan: both leave the bridge in frame
shot("back_to_rim", A_, V((0.0, 1.4, 0.6)), A_, V((0.0, 2.9, 0.6)), lens0=20)
cam_fill("back_to_rim", A_ + V((0, 0, 0.6)), 35)

# ---------------- 35 GIFT_A: CU on the baby from his side: it looks up at him and holds out its poppy
f = S("gift_a")
F_OFFER = f + 18
look(baby, f + 4, headp(HE), frm=B_GIFT, base_yaw=YAW_BG)
tremble(f, F_OFFER, YAW_BG, amp=0.8)
pose(baby, F_OFFER, arms=(-66, 0, 0), body=(0, 0, 0)); pose(baby, F_OFFER + 14, arms=(-86, 0, 0))
okey(POPPY_B, f - 1, scale=(1, 1, 1)); okey(POPPY_B, f, scale=(1.3, 1.3, 1.3))
ev(F_OFFER + 6, "baby_hmm")
POP_PT = fk("villager", B_GIFT, YAW_BG, {"arms": (-86, 0, 0)}, "arms", (0.0, -2.5, -8.0), scale=0.5)
look(hero, f, headp(B_GIFT, 0.85), frm=HE, base_yaw=YAW_G)
A_, L_ = V((-0.05, 3.9, 2.3)), V((-0.45, 2.95, 0.95))
shot("gift_a", A_, L_, *push(A_, L_, 0.04), lens0=32)
cam_fill("gift_a", A_ + V((0, 0, 0.4)), 40)
key_light("gift_a", B_GIFT + V((1.3, 1.2, 1.7)), B_GIFT + V((0, 0, 0.95)), 260, (1.0, 0.85, 0.7), size=40)

# ---------------- 36 GIFT_B: reverse over the baby's shoulder: his hand comes down and takes the poppy; green sparkles; to his chest
f = S("gift_b")
F_TAKE = f + 18
_dd = HE - B_GIFT; _dd.z = 0; _dd.normalize()
LEAN_TAKE = 22
A_TAKE, _err3 = solve_arm(HE, YAW_G, {"body": (LEAN_TAKE, 0, 0)}, POP_PT + _dd * 0.16, rz_rng=(-90, 90))
print("SOLVE take", A_TAKE, round(_err3, 3), "pop", tuple(round(c, 3) for c in POP_PT))
look(hero, f + 2, POP_PT, base_yaw=YAW_G, frm=HE)
pose(hero, F_TAKE - 12, arm_r=(-20, 0, 8), body=(8, 0, 0)); pose(hero, F_TAKE, arm_r=A_TAKE, body=(LEAN_TAKE, 0, 0))
hide(POPPY_B, F_TAKE - 1, True); hide(POPPY_H, F_TAKE - 1, False)
okey(POPPY_H, F_TAKE - 1, scale=(1.4, 1.4, 1.4)); okey(POPPY_H, F_TAKE + 20, scale=(1.4, 1.4, 1.4)); okey(POPPY_H, E("gift_b"), scale=(1, 1, 1))
ev(F_TAKE, "take")
A_HOLD = (-55, 0, 35); A_GHOLD = (-40, 0, -14); A_MID = (-50, 0, 12)
pose(hero, F_TAKE + 5, arm_r=(-45, 0, 2), body=(14, 0, 0))
pose(hero, F_TAKE + 12, arm_r=A_GHOLD, body=(4, 0, 0)); pose(hero, F_TAKE + 22, arm_r=A_GHOLD, body=(4, 0, 0))
pose(hero, E("gift_b"), arm_r=A_MID, body=(4, 0, 0))
pose(baby, F_TAKE + 2, arms=(-86, 0, 0)); pose(baby, F_TAKE + 10, arms=(-60, 0, 0))
HAPPY = tex_mat("particle/glint.png", alpha=True, emission=3.0, tint=(0.3, 1.0, 0.35), key="happy")
for q in range(7):
    o_ = sprite("Happy", HAPPY, 0.12)
    p0_ = B_GIFT + V((random.uniform(-0.35, 0.35), random.uniform(-0.35, 0.35), 1.25 + random.uniform(0, 0.3)))
    f0_ = F_TAKE + 4 + q * 2
    sprite_path(o_, [(f0_ - 1, p0_, 0.0), (f0_, p0_, 1.0), (f0_ + 12, p0_ + V((0, 0, 0.25)), 0.8), (min(f0_ + 16, E("gift_b")), p0_ + V((0, 0, 0.3)), 0.0)])
ev(F_TAKE + 4, "baby_yes")
for q, pp in enumerate((-14, 4, -12, 2)):
    look(baby, F_TAKE + 12 + 4 * q, headp(HE), frm=B_GIFT, base_yaw=YAW_BG, extra=(pp * 0.6, 0, 0))
face(hero, F_TAKE + 8, "smile")
def look_cap(f_, tgt_, body_p, cap):
    p_, y_ = head_to(hero, tgt_, hz=1.62, base_yaw=YAW_G, frm=HE)
    p_ = min(p_, cap - body_p); hero.key(f_, head=(p_, 0, y_)); return (p_, 0, y_)
look_cap(f + 4, POP_PT, 8, 34); look_cap(F_TAKE, POP_PT, LEAN_TAKE, 36); look_cap(F_TAKE + 5, B_GIFT + V((0, 0, 0.8)), 14, 32)
look_cap(F_TAKE + 14, B_GIFT + V((0, 0, 0.8)), 4, 28); look_cap(F_TAKE + 22, B_GIFT + V((0, 0, 0.8)), 4, 28)
_HH = hand_r(HE, YAW_G, {"body": (4, 0, 0), "arm_r": A_MID})
_p, _y = head_to(hero, _HH, hz=1.62, base_yaw=YAW_G, frm=HE); GIFT_END_HEAD = (min(_p - 14, 34), 0, _y)
hero.key(E("gift_b"), head=GIFT_END_HEAD)
A_, L_ = V((-0.08, 0.82, 1.4)), V((-0.08, 3.12, 1.0))
shot("gift_b", A_, L_, *push(A_, L_, 0.04), lens0=30)
cam_fill("gift_b", A_ + V((0, 0, 0.5)), 40)
lights_off("gift_b"); lkey(CAM_FILL, S("gift_b"), 40)

# ---------------- 37 H_SMILE: CU: the poppy at his chest, a small closed smile
f = S("h_smile")
HAND_HOLD = hand_r(HE, YAW_G, {"body": (4, 0, 0), "arm_r": A_HOLD})
pose(hero, f, arm_r=A_MID, body=(4, 0, 0)); pose(hero, f + 6, arm_r=A_HOLD, body=(4, 0, 0))
hero.key(f, head=GIFT_END_HEAD)
look(hero, f + 8, HAND_HOLD, base_yaw=YAW_G, frm=HE, extra=(-14, 0, 0)); look(hero, f + 18, headp(B_GIFT, 0.85), base_yaw=YAW_G, frm=HE, extra=(-12, 0, 0))
eyes(hero, f, 2.0)
A_, L_ = fcam(HE + V((0, 0, 1.6)), 232, 1.8, 45, dz=0.0)
shot("h_smile", A_, L_, *push(A_, L_, 0.06), lens0=45)
cam_fill("h_smile", A_ + V((0, 0, 0.4)), 24)

# ---------------- 38 BABY_RELIEF: the trembling stops, it nods twice
f = S("baby_relief")
pose(baby, f, body=(0, 0, 0), arms=(-60, 0, 0))
look(baby, f, headp(HE, 1.0), frm=B_GIFT, base_yaw=YAW_BG, extra=(0, 0, 20))      # (anim2) eyes to his chest/hand: a -50 deg look-up hid the face
for q, pp in enumerate((-12, 2, -12, 2)):
    look(baby, f + 6 + 4 * q, headp(HE, 1.0), frm=B_GIFT, base_yaw=YAW_BG, extra=(pp, 0, 20))
look(baby, E("baby_relief"), headp(HE, 1.0), frm=B_GIFT, base_yaw=YAW_BG, extra=(0, 0, 20))
ev(f + 6, "baby_yes_quiet")
A_, L_ = fcam(B_GIFT + V((0, 0, 0.85)), 85, 1.5, 35, dz=0.3)      # (anim1) from his side: the face it lifts to him looks into the lens
shot("baby_relief", A_, L_, lens0=35)
cam_fill("baby_relief", A_ + V((0, 0, 0.4)), 45)

# ================================================================== BEAT 6 — END (f1410-1679)
f = S("doors_open")
F_IC39 = f + 18
INNER_CUTS.add(F_IC39)
WIN_P = V((12.78, 1.0, 0.0)); WIN_C = V((12.78, 1.0, 1.55))
hide(vB, f, False); rest(vB, f); snap(vB, f, loc=WIN_P, yaw=270)
look(vB, f, V((0.3, 1.0, 0.8))); pose(vB, f + 10, head=(4, 0, -6)); pose(vB, F_IC39 - 1, head=(4, 0, 30))
ev(f + 6, "hmm", {"rig": "VillagerB"})
WNA = V((2.6, 0.9, 1.75))
ck(f, WNA, WIN_C + V((-0.4, 0, 0.05)), 100); ck(F_IC39 - 1, WNA + V((0.12, 0.0, 0)), WIN_C + V((-0.4, 0, 0.05)), 100)
key_light("doors_open", V((10.2, 1.0, 1.75)), WIN_C, 220, (1.0, 0.85, 0.65), size=40)
cam_fill("doors_open", V((11.6, 1.0, 1.4)), 0)
# inner cut: the doors open, the villagers come out (side away from the hinge) and walk to the group
DOA2, DOL2 = V((4.2, -5.6, 3.9)), V((1.3, 6.4, 1.2))
ck(F_IC39, DOA2, DOL2, 20); ck(E("doors_open"), *push(DOA2, DOL2, 0.03), 20)
CAMS["doors_open"] = (DOA2, DOL2, 20)
lights_off_f = F_IC39
KEY.data.energy = 0; KEY.data.keyframe_insert("energy", frame=F_IC39)
door("H5", F_IC39 + 2, True, dur=5); door("H2", F_IC39 + 6, True, dur=5); door("H1", F_IC39 + 10, True, dur=5)
AZF = 247.0
_c = V((math.cos(R(AZF)), math.sin(R(AZF)), 0)); _r = V((-_c.y, _c.x, 0))
def _lay(lat, dep):
    return V((HE.x, HE.y, 0)) + _r * lat - _c * dep
VB_E = _lay(1.1, 0.05); VA_E = _lay(-1.75, 2.3); VC_E = _lay(-1.15, 1.05); G_END = _lay(0.72, 1.55)
def come_out(r_, f0, p_in, p_out, p_end, route=None, dur=60):
    hide(r_, f0, False); rest(r_, f0); snap(r_, f0, loc=p_in, yaw=yaw_to(p_in, p_out))
    okey(r_["arms"], f0, scale=(0.7, 1, 1))
    walk(r_, f0 + 2, f0 + 14, p_in, p_out, period=12, amp=26, arms=False)
    okey(r_["arms"], f0 + 18, scale=(1, 1, 1))
    pts_ = [p_out] + (route or []) + [p_end]
    segl = [(b_ - a_).length for a_, b_ in zip(pts_[:-1], pts_[1:])]; tot_ = sum(segl); fa = f0 + 14
    for (a_, b_), L_ in zip(zip(pts_[:-1], pts_[1:]), segl):
        fb = fa + max(6, int(round(dur * L_ / tot_)))
        walk(r_, fa, fb, a_, b_, period=12, amp=30, arms=False, ramp=False)
        fa = fb
    y_ = near(yaw_of(r_), yaw_to(p_end, HE))
    root(r_, fa + 3, loc=p_end, yaw=y_)
    look(r_, fa + 6, headp(HE), frm=p_end, base_yaw=y_)
    return fa
F_VB = come_out(vB, F_IC39, H5_IN, H5_OUT, VB_E, route=[V((6.0, 3.9, 0))], dur=56)
F_VA = come_out(vA, F_IC39 + 4, H2_IN, H2_OUT, VA_E, route=[V((3.6, 7.4, 0))], dur=58)
F_VC = come_out(vC, F_IC39 + 8, H1_IN, H1_OUT, VC_E, route=[V((-6.3, 8.0, 0)), V((-3.4, 6.4, 0))], dur=60)
print("VILLAGERS arrive", F_VB, F_VA, F_VC)
hide(golem, f, False); rest(golem, f)
G_START = V((7.4, -1.3, 0.0))
root(golem, f, loc=G_START, yaw=yaw_to(G_START, G_END))
walk(golem, f + 2, S("gather_golem") + 34, G_START, G_END, period=30, amp=22, bob=0.03, lean=3, arm_amp=0.5)
YAW_GF = near(yaw_of(golem), yaw_to(G_END, E_PAST))
root(golem, S("gather_golem") + 38, loc=G_END, yaw=YAW_GF)
shake(S("gather_golem") + 36, 3, 0.03); ev(S("gather_golem") + 36, "golem_plant")
look(golem, S("gather_golem") + 40, headp(E_PAST, 1.6), base_yaw=YAW_GF, frm=G_END)
look(hero, F_IC39 + 4, headp(V((4, 8, 0))), frm=HE, base_yaw=YAW_G)
look(baby, F_IC39 + 8, headp(V((4, 8, 0)), 1.0), frm=B_GIFT, base_yaw=YAW_BG)
cam_fill("doors_open", V((0, 0, -50)), 0)

# ---------------- 40 GATHER_GOLEM: high wide: the village gathers round them; the golem plants itself behind him, facing 303
f = S("gather_golem")
look(hero, f + 10, headp(E_PAST), frm=HE, base_yaw=YAW_G)
A_, L_ = V((5.6, -1.9, 4.7)), V((0.2, 2.2, 0.3))
shot("gather_golem", A_, L_, *push(A_, L_, 0.03), lens0=20)
cam_fill("gather_golem", A_ + V((0, 0, 0.5)), 50)

# ---------------- 41 E_FADE: 303 alone across the lava: the smirk gone, his eyes die, he dissolves into grey smoke
f = S("e_fade")
YAW_EF = near(YAW_EP, yaw_to(E_PAST, HE))
root(ent, f, loc=E_PAST, yaw=YAW_EF)
look(ent, f, headp(HE), frm=E_PAST, base_yaw=YAW_EF)
face(ent, f + 4, "confused"); face(ent, f + 12, "grim")
pose(ent, f + 4, arm_r=(-12, 0, 22), arm_l=(-12, 0, -22)); pose(ent, f + 14, arm_r=(0, 0, 3), arm_l=(0, 0, -3))
eyes(ent, f, 3.4); eyes(ent, f + 10, 3.4); eyes(ent, f + 14, 0.0)
E_FADE.outputs[0].default_value = 1.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=f + 14)
E_FADE.outputs[0].default_value = 0.0; E_FADE.outputs[0].keyframe_insert("default_value", frame=f + 32)
for k_ in range(5):
    smoke(f + 14 + 3 * k_, E_PAST + V((random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0.5 + 0.3 * k_)), n=4, size=0.45)
CRACK_R_EM.default_value = 3.5; CRACK_R_EM.keyframe_insert("default_value", frame=f + 14)
CRACK_R_EM.default_value = 0.0; CRACK_R_EM.keyframe_insert("default_value", frame=f + 32)
_lr = LINE_R.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
_lr.default_value = 7.0; _lr.keyframe_insert("default_value", frame=f + 14); _lr.default_value = 0.0; _lr.keyframe_insert("default_value", frame=f + 32)
gk(G_RR, f + 12, 13.0); gk(G_RR, f + 32, 0.0)
ev(f + 12, "fade")
hide(ent, f + 34, True)
for o_ in ATTACHED.get("Entity303_aura", []):
    hide(o_, f + 34, True)
A_, L_ = fcam(E_PAST + V((0, 0, 1.55)), 52, 1.75, 45, dz=-0.1)
shot("e_fade", A_, L_, lens0=45)
cam_fill("e_fade", A_ + V((0, 0, 0.4)), 22)

# ---------------- 42 FINAL: rock-steady 5 s across the pit: Herobrine with the poppy, the baby beside him, the golem behind, the village around
f = S("final")
FNA, FNL = V((-0.9, -0.2, 2.0)), V((0.5, 3.65, 1.1))
YAW_HF = near(YAW_G, yaw_to(HE, FNA) + 14)
snap(hero, f, loc=HE, yaw=YAW_HF)
pose(hero, f, body=(0, 0, 0), arm_r=A_HOLD, arm_l=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0))
face(hero, f, "smile"); eyes(hero, f, 2.0)
look(hero, f, headp(B_GIFT, 1.0), base_yaw=YAW_HF, frm=HE); look(hero, f + 24, headp(B_GIFT, 1.0), base_yaw=YAW_HF, frm=HE)
look(hero, f + 38, FNA + V((0.3, 0, 0)), base_yaw=YAW_HF, frm=HE); look(hero, E("final"), FNA + V((0.3, 0, 0)), base_yaw=YAW_HF, frm=HE)
_by0 = YAW_BG; _by1 = near(_by0, yaw_to(B_GIFT, FNA) - 20)
snap(baby, f, loc=B_GIFT, yaw=_by0); rest(baby, f, arms=(-60, 0, 0))
look(baby, f, headp(HE), frm=B_GIFT, base_yaw=_by0)
root(baby, f + 40, loc=B_GIFT, yaw=_by0); root(baby, f + 50, loc=B_GIFT, yaw=_by1)
look(baby, f + 40, headp(HE), frm=B_GIFT, base_yaw=_by0)
look(baby, f + 50, FNA, frm=B_GIFT, base_yaw=_by1); look(baby, E("final"), FNA, frm=B_GIFT, base_yaw=_by1)
_gy = near(yaw_of(golem), yaw_to(G_END, FNA) + 10)
snap(golem, f, loc=G_END, yaw=_gy); rest(golem, f)
pose(golem, f, head=(4, 0, 4)); pose(golem, E("final"), head=(4, 0, 4))
for r_, p_ in ((vA, VA_E), (vB, VB_E), (vC, VC_E)):
    y_ = near(yaw_of(r_), yaw_to(p_, FNA) + 0.5 * (yaw_to(p_, HE) - yaw_to(p_, FNA)))
    snap(r_, f, loc=p_, yaw=y_); rest(r_, f)
    look(r_, f + 8, headp(HE), frm=p_, base_yaw=y_)
    look(r_, f + 60, FNA, frm=p_, base_yaw=y_); look(r_, E("final"), FNA, frm=p_, base_yaw=y_)
ev(f + 30, "baby_yes"); ev(f + 70, "hmm", {"rig": "VillagerA"})
shot("final", FNA, FNL, *push(FNA, FNL, 0.025), lens0=24)
cam_fill("final", FNA + V((0, 0, 0.6)), 70)
EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST]}))

# ================================================================== v4 post: clouds off in low CUs (pale wedges), hidden-by-default checks
CLOUDS.hide_render = False; CLOUDS.keyframe_insert("hide_render", frame=0)
for _n in sorted(("e_eyes", "e_scare", "h_stand", "h_power", "e_power", "h_hesitate", "balance", "h_decide", "aura_off", "e_smirk", "e_fade", "h_smile", "gift_b", "catch", "final", "gift_a", "baby_relief"), key=S):
    CLOUDS.hide_render = True; CLOUDS.keyframe_insert("hide_render", frame=S(_n))
    if _n != "final":
        CLOUDS.hide_render = False; CLOUDS.keyframe_insert("hide_render", frame=E(_n) + 1)

# hero aura cubes pass right in front of the lens in the face CUs: hidden there (eyes + the next shots carry the aura)
for _o in ATTACHED.get("Herobrine_aura", []):
    for _n, _h in (("h_hesitate", True), ("balance", False), ("h_decide", True), ("aura_off", False)):
        hide(_o, S(_n), _h)
for _o in ATTACHED.get("Entity303_aura", []):
    hide(_o, S("e_smirk"), True); hide(_o, S("run_pickup"), False)
# lava light softer on the faces in the pit close-ups
lkey(LAVA_GLOW, S("catch") - 1, 230.0); lkey(LAVA_GLOW, S("catch"), 60.0); lkey(LAVA_GLOW, E("catch"), 60.0); lkey(LAVA_GLOW, S("pull_up"), 120.0); lkey(LAVA_GLOW, E("pull_up"), 120.0); lkey(LAVA_GLOW, S("breath"), 230.0)

# (anim1 review) energy lines: segments riding ring columns flew into the sky in ring2_fall -> gone at its cut;
# rim segments faded to black ribbons -> hidden at the cut after they die (white: e_smirk, crimson: final)
for _o, _m in zip(LINE_OBS, LINE_MAT):
    if _o.parent is not None:
        hide(_o, S("ring2_fall"), True)
    else:
        hide(_o, S("e_smirk") if _m is LINE_W else S("final"), True)

# (anim1) the dive lunge smeared into a skin-coloured blob: short shutter on the lunge frames
for _f in range(S("pillar_gives") + 10, E("catch") + 1):
    SHUTTER[_f] = 0.08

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
            k.interpolation = "CONSTANT" if (int(round(k.co.x)) + 1 in CUTS or int(round(k.co.x)) + 1 in INNER_CUTS) else "LINEAR"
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
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aura_v4_frames.json")))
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
