"""Nobody Came to Herobrine's Birthday - wordless Minecraft short, 42 s, 1260 frames @ 30 fps, 1080x1920.
Script: /workspace/work/herobrine_birthday_script.md, storyboard /workspace/work/herobrine_birthday_storyboard.md.
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
v3 (2026-12-24): ONE cake mid-table, Herobrine on the north side facing it. PREVIEW=1 -> animatic (540x960, Cycles 10 spp). PREVIEW=2 -> animatic res, only frames in hb_frames.json.
PREVIEW=3 -> clip audit. PREVIEW=4 -> stills (hb_stills.json) at 1080x1920.
World (1 block = 1 m, cell (i,j,k) = [i-.5,i+.5]x[j-.5,j+.5]x[k,k+1], ground top z=0):
  HILL: trapdoor table on cells x 1..5, y 0 (top z 1.0); ONE candle cake on cell (3,0). Oak-stair chairs: north row (2..4, 1) facing -Y
  (baby, Herobrine at (3,1), cat), south row (2..4,-1) facing +Y (villagers A, C, B). RIVER y -10.5..-5.5 (water z -0.3). BRIDGE x 2..5.
  VILLAGE on the south bank (ground z 0), houses with north walls at y=-12, doors facing the river.
Rigs face -Y at yaw 0; yaw 90 faces +X, 180 faces +Y, 270 faces -X.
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
random.seed(11)
sc = mc.fresh_scene()
sc.frame_start = 0
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

SHOT_LIST = [("hook", 54), ("wide", 42), ("shut1", 40), ("shut2", 33), ("clock", 66), ("trader", 50), ("uneasy", 33), ("hope", 30),
             ("vanish", 66), ("sad", 51), ("snuff", 57), ("window", 33), ("door", 36), ("run", 39), ("bread", 69), ("lift", 42), ("eat", 57),
             ("babytilt", 33), ("watch", 36), ("doors", 36), ("doorsB", 42), ("golem", 39), ("arrive", 51), ("joy", 45), ("relight", 57),
             ("sky", 45), ("moonlit", 45), ("poppy", 63), ("firework", 57), ("sing", 78), ("sing2", 72), ("sing3", 72), ("singcu", 48),
             ("final", 156)]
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
CLEAR_SHOTS = ("moonlit", "poppy", "firework", "sing", "sing2", "sing3", "singcu", "final")
SET_OF = {n: ("C" if n in CLEAR_SHOTS else "R") for n, _ in SHOT_LIST}
for n in ("shut1", "shut2", "window", "door", "watch", "doors", "doorsB", "golem"):
    SET_OF[n] = "V"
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
WET = 0.42                     # rain-wet roughness on outdoor blocks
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

def hnoise(i, j, s=0):
    return (math.sin(i * 12.9898 + j * 78.233 + s * 37.719) * 43758.5453) % 1.0

W = {}
RIVER_Y = (-10, -6)                 # water cells y -10..-6 (5 wide)
BRIDGE_X = (2, 5)
def ground_top(i, j):
    """top surface z of the terrain column (0 everywhere except the river bed)."""
    if RIVER_Y[0] <= j <= RIVER_Y[1]:
        return -2
    return 0
for i in range(-26, 34):
    for j in range(-40, 24):
        if RIVER_Y[0] <= j <= RIVER_Y[1]:
            W[(i, j, -3)] = "gravel" if hnoise(i, j) < 0.5 else "sand"
            continue
        W[(i, j, -1)] = "grass"; W[(i, j, -2)] = "dirt"
        if j in (RIVER_Y[0] - 1, RIVER_Y[1] + 1):
            W[(i, j, -3)] = "dirt"
# paths: table <- hill <- bridge <- village
for j in range(-5, -1):
    for i in (3, 4):
        W[(i, j, -1)] = "path"
for i in range(-1, 8):                       # trodden strip along the south side of the chairs
    if hnoise(i, 3) < 0.7:
        W[(i, -2, -1)] = "path"
for j in range(-12, -10):
    for i in (3, 4):
        W[(i, j, -1)] = "path"
for i in range(-13, 21):                     # village street along the houses (v5: 7-wide houses)
    W[(i, -11, -1)] = "path"
for j in range(-24, -16):
    for i in (3, 4):
        W[(i, j, -1)] = "path"
for i in range(0, 8):                        # village square
    for j in range(-25, -20):
        W[(i, j, -1)] = "path"

DOORS = {}
WINDOWS = {}
def house(name, x0, x1, door_x, windows, y0=-16, y1=-12, h=4, wall="oak_planks"):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            corner = x in (x0, x1) and y in (y0, y1)
            for z in range(0, h):
                if edge:
                    W[(x, y, z)] = "oak_log" if corner else ("cobble" if z == 0 else wall)
            W[(x, y, -1)] = "spruce_planks"
    # stepped roof
    for s_ in range(0, 3):
        for x in range(x0 - 1, x1 + 2):
            for y in range(y0 - 1 + s_, y1 + 2 - s_):
                W[(x, y, h + s_)] = "spruce_planks" if s_ < 2 or y in (y0 + 1, y1 - 1) else "dark_planks"
    for x in range(x0 - 1, x1 + 2):
        W[(x, (y0 + y1) // 2, h + 3)] = "dark_planks"
    W.pop((door_x, y1, 0), None); W.pop((door_x, y1, 1), None)
    DOORS[name] = (door_x, y1)
    for wx in windows:
        W.pop((wx, y1, 1), None)
        WINDOWS[f"{name}_{wx}"] = (wx, y1)
# v5: houses 7 wide, windows at door +-2 with a plank column between window and door (proper MC door frame;
# v4 had windows at door+-1 and the east window's open shutter folded over the doorway)
house("H1", -12, -6, -9, [-11, -7])
house("H2", -4, 2, -1, [-3, 1])
house("H3", 5, 11, 8, [6, 10])
house("H4", 13, 19, 16, [14, 18])
W[(1, -13, 0)] = "spruce_planks"            # v5: a step inside H2 under the east window: the baby stands on it to look out
# bell post in the square
for z in range(0, 3):
    W[(3, -23, z)] = "spruce_log"; W[(5, -23, z)] = "spruce_log"
for x in (3, 4, 5):
    W[(x, -23, 3)] = "spruce_planks"
W[(1, -22, 0)] = "hay"; W[(1, -21, 0)] = "hay"; W[(2, -22, 0)] = "hay"
# bridge: planks deck over the river at z -1..0 with log posts
for i in range(BRIDGE_X[0], BRIDGE_X[1] + 1):
    for j in range(RIVER_Y[0], RIVER_Y[1] + 1):
        W[(i, j, -1)] = "spruce_planks"
for j in (RIVER_Y[0], RIVER_Y[1] + 1 - 1):
    W[(BRIDGE_X[0], j, -2)] = "spruce_log"; W[(BRIDGE_X[1], j, -2)] = "spruce_log"

def tree(x, y, z=0, h=5, kind="oak"):
    log, leaf = (kind + "_log", kind + "_leaves")
    for k in range(h):
        W[(x, y, z + k)] = log
    if kind == "oak":
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                for dz in range(h - 2, h + 1):
                    if (abs(dx) + abs(dy) < 4 and (dx, dy) != (0, 0)) or (dz == h and abs(dx) + abs(dy) < 3):
                        if dz < h or abs(dx) + abs(dy) <= 1:
                            W.setdefault((x + dx, y + dy, z + dz), leaf)
        W[(x, y, z + h + 1)] = leaf
    else:
        for dz, r in ((2, 2), (3, 1), (4, 2), (5, 1), (6, 1), (7, 0)):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if abs(dx) + abs(dy) <= r + (1 if r == 2 else 0) and (dx, dy) != (0, 0) or dz == 7:
                        W.setdefault((x + dx, y + dy, z + dz), leaf)
TREES = [(-6, 5, 6, "oak"), (-9, -1, 5, "oak"), (11, 6, 6, "oak"), (14, 0, 5, "oak"), (4, 10, 6, "oak"), (-3, 12, 5, "oak"),
         (18, 9, 6, "oak"), (-14, 8, 6, "oak"), (9, 15, 5, "oak"), (-10, 16, 6, "oak"), (20, -2, 5, "oak"), (-16, -3, 5, "oak"),
         (-15, -19, 7, "spruce"), (-3, -20, 7, "spruce"), (12, -20, 7, "spruce"), (22, -15, 7, "spruce"), (-15, -26, 7, "spruce"),
         (8, -30, 7, "spruce"), (22, -24, 7, "spruce"), (-6, -32, 7, "spruce"), (16, -33, 7, "spruce"), (-20, -12, 7, "spruce"),
         (26, -9, 6, "oak"), (-22, 2, 6, "oak"), (28, 6, 6, "oak"), (-19, 14, 5, "oak")]
for (tx, ty, th, kd) in TREES:
    tree(tx, ty, 0, th, kd)

def w_outer(nb):
    return nb[2] < -3 or nb[0] < -26 or nb[0] > 33 or nb[1] < -40 or nb[1] > 23
world = vox(W, "World", skip_outer=w_outer)

def solid_at(x, y, z):
    return W.get((int(round(x)), int(round(y)), int(math.floor(z)))) not in (None, "oak_leaves", "spruce_leaves")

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

def busy(i, j):
    """cells kept clear of plants: table area, walkways, paths."""
    if -2 <= i <= 9 and -3 <= j <= 2:
        return True
    return W.get((i, j, -1)) != "grass" or (i, j, 0) in W
GRASS_PTS, FLOWERS = [], {"poppy": [], "dandelion": [], "cornflower": [], "oxeye_daisy": [], "azure_bluet": []}
for i in range(-22, 30):
    for j in range(-36, 20):
        if busy(i, j):
            continue
        r = hnoise(i, j, 3)
        if r < 0.34:
            GRASS_PTS.append((i + hnoise(i, j, 4) * 0.4 - 0.2, j + hnoise(i, j, 5) * 0.4 - 0.2, 0.0))
        elif r < 0.39:
            k = list(FLOWERS)[int(hnoise(i, j, 6) * 5)]
            FLOWERS[k].append((i, j, 0.0))
cross_batch("Grass", "block/short_grass.png", GRASS_PTS, 1.0, tint=mc.GRASS_TINT)
for k, pts in FLOWERS.items():
    cross_batch("Flower_" + k, f"block/{k}.png", pts, 1.0)

# river water: glossy, reflects the village windows; rain rings come from the splash sprites
WATER = bpy.data.materials.new("Water"); WATER.use_nodes = True
_wn = WATER.node_tree.nodes; _wb = _wn["Principled BSDF"]
_wt = _wn.new("ShaderNodeTexImage"); _wt.image = mc._img("block/water_still.png"); _wt.interpolation = "Closest"
_wtc = _wn.new("ShaderNodeTexCoord"); _wmp = _wn.new("ShaderNodeMapping"); _wmp.inputs["Scale"].default_value = (1, 1 / 32, 1)
WATER.node_tree.links.new(_wtc.outputs["UV"], _wmp.inputs[0]); WATER.node_tree.links.new(_wmp.outputs[0], _wt.inputs[0])
_wmul = _wn.new("ShaderNodeMixRGB"); _wmul.blend_type = "MULTIPLY"; _wmul.inputs[0].default_value = 1
_wmul.inputs[2].default_value = (*mc.srgb((0.16, 0.3, 0.62)), 1)
WATER.node_tree.links.new(_wt.outputs["Color"], _wmul.inputs[1]); WATER.node_tree.links.new(_wmul.outputs[0], _wb.inputs["Base Color"])
_wb.inputs["Roughness"].default_value = 0.06
_wnz = _wn.new("ShaderNodeTexNoise"); _wnz.inputs["Scale"].default_value = 9.0
_wbump = _wn.new("ShaderNodeBump"); _wbump.inputs["Strength"].default_value = 0.08
WATER.node_tree.links.new(_wnz.outputs["Fac"], _wbump.inputs["Height"]); WATER.node_tree.links.new(_wbump.outputs[0], _wb.inputs["Normal"])
def plane(name, x0, y0, x1, y1, z, mat, uv_tile=1.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), ((x1 - x0) * uv_tile, 0), ((x1 - x0) * uv_tile, (y1 - y0) * uv_tile), (0, (y1 - y0) * uv_tile)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
river = plane("River", -26.5, RIVER_Y[0] - 0.5, 33.5, RIVER_Y[1] + 0.5, -0.32, WATER)
# puddles: REMOVED in v4 (they reflected the night sky as flat black squares in the wide, trader and run shots)
PUDDLE = flat_mat("Puddle", (0.05, 0.06, 0.09), rough=0.04)
for (px_, py_, sx_, sy_) in ((-1.2, -2.3, 1.4, 0.9), (2.6, -3.1, 1.1, 0.7), (5.4, -2.6, 1.6, 0.8), (3.4, -4.4, 0.9, 1.3),
                              (0.4, 1.6, 1.2, 0.7), (4.6, 1.9, 1.5, 0.6), (8.6, -1.0, 0.9, 1.1), (3.5, -11.3, 1.4, 0.6),
                              (-2.6, -11.2, 1.8, 0.5), (8.8, -11.0, 1.2, 0.6)):
    pass
