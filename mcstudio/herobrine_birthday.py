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
             ("sky", 45), ("moonlit", 45), ("poppy", 63), ("firework", 57), ("sing", 78), ("sing2", 108), ("singcu", 84),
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
CLEAR_SHOTS = ("moonlit", "poppy", "firework", "sing", "sing2", "singcu", "final")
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

# ================================================================== props: table, chairs, candle cakes, lanterns, fences, doors, shutters
M_OAK = tex_mat("block/oak_planks.png", alpha=False, rough=WET)
M_SPRUCE_TD = tex_mat("block/spruce_trapdoor.png", alpha=True, rough=WET)
M_OAKTD = tex_mat("block/oak_trapdoor.png", alpha=True, rough=0.6)
M_SPRUCETD_SH = tex_mat("block/spruce_trapdoor.png", alpha=True, rough=0.6, key="shutter")
STAIRS = [((0, 0, 0), (16, 8, 16), faces_all(M_OAK)), ((8, 8, 0), (16, 16, 16), faces_all(M_OAK, skip=("down",)))]   # back step on +X
def stair_rot(facing):
    """rotation (deg) of the default model so a sitter faces `facing` (backrest behind him)."""
    return {"+X": 180, "-X": 0, "+Y": -90, "-Y": 90}[facing]
FENCE_POST = [((6, 0, 6), (10, 16, 10), faces_all(M_OAK))]
def fence_rail(axis):
    if axis == "x":
        return [((0, 12, 7), (16, 15, 9), faces_all(M_OAK)), ((0, 6, 7), (16, 9, 9), faces_all(M_OAK))]
    return [((7, 12, 0), (9, 15, 16), faces_all(M_OAK)), ((7, 6, 0), (9, 9, 16), faces_all(M_OAK))]
TD_TOP = [((0, 13, 0), (16, 16, 16), {"up": (M_SPRUCE_TD, (0, 0, 16, 16)), "down": (M_SPRUCE_TD, (0, 0, 16, 16)),
                                      "north": (M_SPRUCE_TD, (0, 0, 16, 3)), "south": (M_SPRUCE_TD, (0, 0, 16, 3)),
                                      "east": (M_SPRUCE_TD, (0, 0, 16, 3)), "west": (M_SPRUCE_TD, (0, 0, 16, 3))})]
TABLE_X = range(2, 5)                  # v3: a 3-block table, ONE cake in the middle (cell 3)
CAKE_X = [3]
CAKE_S = 0.42                          # v5c (user rule): the cake must read SMALL (<= 25-30 % of the frame width): 0.42 scale, top at z 1.21
CANDLE_S = 0.5                         # the candle a touch bigger than the cake scale so it stays readable; base on the cake top
CANDLE_DZ = 0.5 * (CAKE_S - CANDLE_S)
WICK_Z = 1.0 + 15 / 16 * CANDLE_S + CANDLE_DZ
CHAIRS = {"N2": ((1.65, 1), "-Y"),     # v5: the baby's chair 0.35 m further west: his right arm can rise past the baby
           "N3": ((3, 1), "-Y"), "N4": ((4, 1), "-Y"),      # baby, Herobrine, cat
          "W": ((0.6, 0), "+X"), "E": ((5, 0), "-X")}   # v5: A's chair 0.4 m west (it stood in front of the baby from every south camera)       # villagers A, C (v5: no south chair: B STANDS behind the north row, so no guest ever turns his back to the lens)
GUEST_X = [2, 4]
mb = MB("Furniture")
for x in TABLE_X:
    mb.add((x, 0, 0), TD_TOP)
for x in (2, 4):
    mb.add((x, 0, 0), [((6, 0, 6), (10, 13, 10), faces_all(M_OAK))])
for (cx, cy), fc in CHAIRS.values():
    mb.add((cx, cy, 0), STAIRS, rot=stair_rot(fc))
# lantern posts at the corners of the party, bridge rails
LANTERN_POSTS = [(-1, -3), (7, -2), (0, 2), (7, 3)]       # v3b: (0,-2) stood in the bread shot, (6,-2) in the firework shot
for (x, y) in LANTERN_POSTS:
    mb.add((x, y, 0), FENCE_POST); mb.add((x, y, 1), FENCE_POST)
for j in range(RIVER_Y[0], RIVER_Y[1] + 1):
    for x in (BRIDGE_X[0], BRIDGE_X[1]):
        mb.add((x, j, 0), FENCE_POST + fence_rail("y"))
# village fences / lantern posts on the bank
VLANT = [(-5, -11), (12, -11), (7, -18), (20, -11), (-13, -11)]   # v5: between the 7-wide houses, never in front of a door or window
for (x, y) in VLANT:
    mb.add((x, y, 0), FENCE_POST); mb.add((x, y, 1), FENCE_POST)
furniture = mb.build()

# lanterns (emissive body, warm point light)
M_LANT = tex_mat("block/lantern.png", alpha=True, emission=2.5, vfrac=1 / 3, rough=0.4)
LANTERN = [((5, 0, 5), (11, 7, 11), faces_all(M_LANT, {"north": (0, 2, 6, 9), "south": (0, 2, 6, 9), "east": (0, 2, 6, 9), "west": (0, 2, 6, 9),
                                                         "up": (0, 9, 6, 15), "down": (0, 9, 6, 15)})),
           ((6, 7, 6), (10, 9, 10), faces_all(M_LANT, {"north": (1, 10, 5, 12), "south": (1, 10, 5, 12), "east": (1, 10, 5, 12),
                                                         "west": (1, 10, 5, 12), "up": (1, 10, 5, 14), "down": (1, 10, 5, 14)}))]
ml = MB("Lanterns")
LANT_LIGHTS = []
for (x, y) in LANTERN_POSTS + VLANT:
    ml.add((x, y, 2), LANTERN)
    LANT_LIGHTS.append(mc.point_light((x, y, 2.3), energy=60 if y > -5 else 130, color=mc.srgb((1.0, 0.72, 0.38)), name="LanternL", size=0.15))
lanterns = ml.build()

# ---- candle cakes: full / bitten cake + candle (unlit / lit) + flame sprite + light, per cake
M_CTOP = tex_mat("block/cake_top.png", alpha=False, rough=0.55); M_CSIDE = tex_mat("block/cake_side.png", alpha=True, rough=0.55)
M_CBOT = tex_mat("block/cake_bottom.png", alpha=False); M_CIN = tex_mat("block/cake_inner.png", alpha=False, rough=0.55)
def cake_elems(bites=0):
    x0 = 1 + 2 * bites
    return [((x0, 0, 1), (15, 8, 15), {"up": (M_CTOP, (x0, 1, 15, 15)), "down": (M_CBOT, (x0, 1, 15, 15)),
                                        "north": (M_CSIDE, (1, 8, 15 - 2 * bites, 16)), "south": (M_CSIDE, (x0, 8, 15, 16)),
                                        "east": (M_CSIDE, (1, 8, 15, 16)), "west": (M_CIN if bites else M_CSIDE, (1, 8, 15, 16))})]
M_CANDLE = tex_mat("block/white_candle.png", alpha=True, rough=0.5)
M_CANDLE_LIT = tex_mat("block/white_candle_lit.png", alpha=True, emission=0.6, rough=0.5)
def candle_elems(mat):
    return [((7, 8, 7), (9, 14, 9), faces_all(mat, {"north": (0, 8, 2, 14), "south": (0, 8, 2, 14), "east": (0, 8, 2, 14), "west": (0, 8, 2, 14),
                                                     "up": (0, 6, 2, 8), "down": (0, 14, 2, 16)})),
            ((7.5, 14, 8), (8.5, 15, 8), {"south": (mat, (0, 5, 1, 6)), "north": (mat, (0, 5, 1, 6))})]
FLAME_MAT = tex_mat("particle/flame.png", alpha=True, emission=7.0, key="flame")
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

CAKES = {}
for x in CAKE_X:
    cell = (x, 0, 1)
    d = {}
    m1 = MB(f"Cake{x}"); m1.add(cell, cake_elems(0), scale=CAKE_S); d["full"] = m1.build()
    c1 = MB(f"Candle{x}"); c1.add(cell, candle_elems(M_CANDLE), scale=CANDLE_S, dz=CANDLE_DZ); d["off"] = c1.build()
    c2 = MB(f"CandleLit{x}"); c2.add(cell, candle_elems(M_CANDLE_LIT), scale=CANDLE_S, dz=CANDLE_DZ); d["on"] = c2.build()
    fl = sprite(f"Flame{x}", FLAME_MAT, 0.16 * CANDLE_S)
    fl.location = (x, 0, WICK_Z + (0.5 / 16 + 0.05) * CANDLE_S)
    d["flame"] = fl
    lt = mc.point_light((x, 0.0, WICK_Z + 0.08), energy=0, color=mc.srgb((1.0, 0.62, 0.28)), name=f"CandleL{x}", size=0.05)
    d["light"] = lt
    d["tip"] = V((x, 0, WICK_Z))
    CAKES[x] = d
CANDLE_E = 26.0
def candle(x, f, lit, snd=None):
    d = CAKES[x]
    hide(d["on"], f, not lit); hide(d["off"], f, lit); hide(d["flame"], f, not lit)
    lkey(d["light"], f - 1, CANDLE_E if not lit else 0.0)
    lkey(d["light"], f, CANDLE_E if lit else 0.0)
    if snd:
        EVENTS.append((f, snd, {"x": x}))
def candle_gone(x, f):
    """the candle pops off the cake (eaten slice): candle meshes + flame hidden."""
    d = CAKES[x]
    for o in (d["on"], d["off"], d["flame"]):
        hide(o, f, True)
    lkey(d["light"], f - 1, CANDLE_E); lkey(d["light"], f, 0.0)
for x in CAKE_X:
    d = CAKES[x]
    hide(d["full"], 0, False)
    lkey(d["light"], 0, 0.0)
    for o in (d["on"], d["flame"]):
        hide(o, 0, True)
    hide(d["off"], 0, False)

# ---- doors (two-block oak door, hinged on its west edge, at the outer face of the north wall)
M_DOOR_B = tex_mat("block/oak_door_bottom.png", alpha=True, rough=0.6); M_DOOR_T = tex_mat("block/oak_door_top.png", alpha=True, rough=0.6)
DOOR_OB = {}
for name, (dx, dy) in DOORS.items():
    hinge = link(bpy.data.objects.new("Door_" + name, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (dx - 0.5, dy + 0.5, 0.0)
    md = MB("DoorMesh_" + name)
    for k, mt in ((0, M_DOOR_B), (1, M_DOOR_T)):
        md.add((0.5, -0.5, k), [((0, 0, 0), (16, 16, 3), {"north": (mt, (0, 0, 16, 16)), "south": (mt, (16, 0, 0, 16)),
                                                            "east": (mt, (0, 0, 3, 16)), "west": (mt, (0, 0, 3, 16)),
                                                            "up": (mt, (0, 0, 16, 3)), "down": (mt, (0, 0, 16, 3))})])
    dm = md.build(); dm.parent = hinge
    DOOR_OB[name] = hinge
    okey(hinge, 0, rot=(0, 0, 0))
def door(name, f, open_, dur=6):
    o = DOOR_OB[name]
    okey(o, f, rot=(0, 0, 0 if open_ else 100))
    okey(o, f + dur, rot=(0, 0, 100 if open_ else 0))
    EVENTS.append((f, "door_open" if open_ else "door_close", {"name": name}))

# ---- window shutters: spruce trapdoors; open = folded flat on the wall AWAY from the door (v5: west windows hinge west, east windows
# hinge east, so an open shutter never hangs over the doorway)
SHUT = {}
SHUT_SIGN = {}
for wname, (wx, wy) in WINDOWS.items():
    hn_ = wname.split("_")[0]
    sg = 1 if wx < DOORS[hn_][0] else -1
    SHUT_SIGN[wname] = sg
    hinge = link(bpy.data.objects.new("Shutter_" + wname, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (wx - 0.5 * sg, wy + 0.5 + 3 / 16, 1.0)
    msh = MB("ShutterMesh_" + wname)
    msh.add((0.5 * sg, -0.5, 0), [((0, 0, 0), (16, 16, 3), {"north": (M_SPRUCETD_SH, (0, 0, 16, 16)), "south": (M_SPRUCETD_SH, (0, 0, 16, 16)),
                                                        "east": (M_SPRUCETD_SH, (0, 0, 3, 16)), "west": (M_SPRUCETD_SH, (0, 0, 3, 16)),
                                                        "up": (M_SPRUCETD_SH, (0, 0, 16, 3)), "down": (M_SPRUCETD_SH, (0, 0, 16, 3))})])
    sm = msh.build(); sm.parent = hinge
    SHUT[wname] = hinge
    okey(hinge, 0, rot=(0, 0, 178 * sg))
def shutter(wname, f, dur=4):
    """v5: SLAPS shut in 4 frames (the v4 7-frame swing smeared across the lens)."""
    o = SHUT[wname]; sg = SHUT_SIGN[wname]
    okey(o, f, rot=(0, 0, 178 * sg)); okey(o, f + 2, rot=(0, 0, 120 * sg)); okey(o, f + dur, rot=(0, 0, 0))
    for q in range(f, f + dur + 1):
        SHUTTER_FR[q] = 0.05
    EVENTS.append((f + dur, "trapdoor_close", {"name": wname}))
def shutter_open(wname, f, dur=5):
    o = SHUT[wname]; sg = SHUT_SIGN[wname]
    okey(o, f, rot=(0, 0, 0)); okey(o, f + dur, rot=(0, 0, 178 * sg))
    for q in range(f, f + dur + 1):
        SHUTTER_FR[q] = 0.05
    EVENTS.append((f, "trapdoor_open", {"name": wname}))
SHUTTER_FR = {}

# ---- house interiors: warm light inside each house shining out of the windows and doors
INTERIOR = {}
for hn, (dx, dy) in DOORS.items():
    INTERIOR[hn] = mc.point_light((dx, dy - 2.2, 2.4), energy=180, color=mc.srgb((1.0, 0.66, 0.32)), name="Interior_" + hn, size=0.4)
def vquad(name, x0, x1, y, z0, z1, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
WIN_GLOW = tex_mat("block/oak_planks.png", alpha=False, emission=0.35, tint=(1.0, 0.75, 0.5), key="winback")   # v5: a dim warm wall, not a lamp square
for wname, (wx, wy) in WINDOWS.items():
    vquad("WinBack", wx - 0.45, wx + 0.45, wy - 3.45, 1.05, 1.95, WIN_GLOW)    # far wall of the house, seen through the window

# ================================================================== cast
# Herobrine: Steve skin with white glowing eyes (emissive mask)
_steve = mc._img("entity/player/wide/steve.png")
W_, H_ = _steve.size
_px = list(_steve.pixels); _mask = [0.0] * len(_px)
for (x, y) in [(9, 12), (10, 12), (13, 12), (14, 12)]:
    i = ((H_ - 1 - y) * W_ + x) * 4
    _px[i:i + 4] = [1.0, 1.0, 1.0, 1.0]; _mask[i:i + 4] = [1.0, 1.0, 1.0, 1.0]
for name, data in [("herobrine.png", _px), ("herobrine_glow.png", _mask)]:
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = data
    im.filepath_raw = os.path.join(mc.TEX, "entity/player", name); im.file_format = "PNG"; im.save()
hero = mc.steve("Herobrine", skin="entity/player/herobrine.png")
hmat = hero["head"].data.materials[0]
hb_ = hmat.node_tree.nodes["Principled BSDF"]
_gt = hmat.node_tree.nodes.new("ShaderNodeTexImage"); _gt.image = mc._img("entity/player/herobrine_glow.png"); _gt.interpolation = "Closest"
hmat.node_tree.links.new(_gt.outputs["Color"], hb_.inputs["Emission Color"])
def eyes(f, v):
    hb_.inputs["Emission Strength"].default_value = v; hb_.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
EYE_LIGHT = mc.point_light((0, 0, 0), energy=2.5, color=(0.9, 0.95, 1.0), name="EyeGlow", size=0.04)
EYE_LIGHT.parent = hero["head"]; EYE_LIGHT.location = (0, -0.36, 0.28)
def eyeglow(f, e):
    EYE_LIGHT.data.energy = e; EYE_LIGHT.data.keyframe_insert("energy", frame=f)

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
# bold faces that read at phone size (v2): 2-px slanted brows, mouth shapes 4 px wide, the dark beard row cleared to skin
HERO_FACES = face_variants(hero, "entity/player/herobrine.png", "entity/player", {
    # v4 (user: the grin and the open sad mouth looked ridiculous): small closed Minecraft mouths, 2-4 px, no teeth
    # sad: brows slant up toward the middle, small closed frown (2-px line, corners one row lower)
    "sad": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS", 13: ".S....S.", 14: "SSSMMSSS", 15: "SSMSSMSS"}),
    # soft: brows raised, small closed mouth (tender surprise)
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSSSSSS", 15: "SSMMMMSS"}),      # v5: closed thin line (no open "oh" mouth)
    # smile: default brows, small closed U smile (corners on row 14, centre on row 15)
    "smile": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SDSSSSDS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),   # v5: relaxed raised brows, cheeks, shallow closed U (reads on a phone)
})
def face(f, which=None):
    for k_, s_ in HERO_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)

baby = mc.villager("Baby", baby=True, profession=None)
vA = mc.villager("VillagerA", profession="farmer")
vB = mc.villager("VillagerB", profession="librarian")
vC = mc.villager("VillagerC", profession="cleric")
for v_ in (vA, vB, vC):
    v_.root.scale = (0.91,) * 3           # heads clear the 2-block door lintel
_TRADER = dict(mc.VILLAGER)
_TRADER["head"] = {"pivot": (0, 0, 0), "parent": "body", "boxes": mc.VILLAGER["head"]["boxes"] +
                   [{"box": (-4, -10, -4, 8, 10, 8), "uv": (32, 0), "inflate": 0.51, "overlay": True}]}
_tm_ = mc.material(["entity/wandering_trader/wandering_trader.png"], alpha=True)
trader = mc.Rig("Trader", _TRADER, _tm_, 64, 64, overlay_mat=_tm_)
trader["arms"].rotation_euler.x = R(-43)
# v4: the trader FADES out (invisibility): skin alpha x TR_FADE (hashed alpha in Cycles = a ghostly dissolve)
_tnt = _tm_.node_tree; _tb_ = _tnt.nodes["Principled BSDF"]
TR_FADE = _tnt.nodes.new("ShaderNodeValue"); TR_FADE.outputs[0].default_value = 1.0
_tmul = _tnt.nodes.new("ShaderNodeMath"); _tmul.operation = "MULTIPLY"
_alink = [l for l in _tnt.links if l.to_socket == _tb_.inputs["Alpha"]]
if _alink:
    _tnt.links.new(_alink[0].from_socket, _tmul.inputs[0])
else:
    _tmul.inputs[0].default_value = 1.0
_tnt.links.new(TR_FADE.outputs[0], _tmul.inputs[1]); _tnt.links.new(_tmul.outputs[0], _tb_.inputs["Alpha"])
def trader_fade(f0, f1):
    TR_FADE.outputs[0].default_value = 1.0; TR_FADE.outputs[0].keyframe_insert("default_value", frame=f0)
    TR_FADE.outputs[0].default_value = 0.0; TR_FADE.outputs[0].keyframe_insert("default_value", frame=f1)
TR_FADE.outputs[0].keyframe_insert("default_value", frame=0)
golem = mc.iron_golem("Golem")

class RigX(mc.Rig):
    """mc.Rig with per-box rest rotation about X around the part pivot (Java xRot baked into the mesh): llama, cat."""
    def __init__(self, name, parts, mat, tw, th, scale=1.0):
        self.name = name
        self.root = link(bpy.data.objects.new(name, None))
        self.parts = {}
        for pname, spec in parts.items():
            pv = spec["pivot"]
            pivot = V((pv[0], pv[2], 24 - pv[1])) * P
            Vv, Fc, U = [], [], []
            for bx in spec["boxes"]:
                jx, jy, jz, w, h, d = bx["box"]
                bx0, by0, bz0 = mc._java_to_blender(jx, jy, jz, w, h, d)
                v_, f_, u_ = mc._box_mesh(name, bx0 - pv[0], by0 - pv[2], bz0 - (24 - pv[1]), w, d, h,
                                          bx["uv"][0], bx["uv"][1], w, h, d, tw, th, bx.get("inflate", 0), bx.get("mirror", False))
                if "rx" in bx:
                    M_ = Matrix.Rotation(R(bx["rx"]), 3, "X")
                    v_ = [tuple(M_ @ V(q)) for q in v_]
                n = len(Vv); Vv += v_; Fc += [[i + n for i in f] for f in f_]; U += u_
            me = bpy.data.meshes.new(f"{name}_{pname}"); me.from_pydata(Vv, [], Fc); me.update()
            me.materials.append(mat)
            uvl = me.uv_layers.new(name="UV")
            for li in range(len(me.loops)):
                uvl.data[li].uv = U[li]
            ob = link(bpy.data.objects.new(f"{name}_{pname}", me)); ob.rotation_mode = "XYZ"
            self.parts[pname] = (ob, pivot, spec.get("parent"))
        for pname, (ob, pivot, parent_name) in self.parts.items():
            if parent_name:
                pob, ppiv, _ = self.parts[parent_name]
                ob.parent = pob; ob.location = pivot - ppiv
            else:
                ob.parent = self.root; ob.location = pivot
            ob["rest_loc"] = tuple(ob.location)
        self.root.scale = (scale,) * 3

LLAMA = {
    "head": {"pivot": (0, 7, -6), "boxes": [{"box": (-2, -7, -16, 4, 4, 9), "uv": (0, 0)}, {"box": (-4, -9, -12, 8, 18, 6), "uv": (0, 14)},
                                            {"box": (-4, -12, -10, 3, 3, 2), "uv": (17, 0)}, {"box": (1, -12, -10, 3, 3, 2), "uv": (17, 0)}]},
    "body": {"pivot": (0, 5, 2), "boxes": [{"box": (-6, -5, -5, 12, 18, 10), "uv": (29, 0), "rx": 90}]},
    "hr": {"pivot": (-3.5, 10, 6), "boxes": [{"box": (-5.5, 10, 4, 4, 14, 4), "uv": (29, 29)}]},
    "hl": {"pivot": (3.5, 10, 6), "boxes": [{"box": (1.5, 10, 4, 4, 14, 4), "uv": (29, 29)}]},
    "fr": {"pivot": (-3.5, 10, -5), "boxes": [{"box": (-5.5, 10, -7, 4, 14, 4), "uv": (29, 29)}]},
    "fl": {"pivot": (3.5, 10, -5), "boxes": [{"box": (1.5, 10, -7, 4, 14, 4), "uv": (29, 29)}]},
}
CAT = {
    "head": {"pivot": (0, 15, -9), "boxes": [{"box": (-2.5, 13, -12, 5, 4, 5), "uv": (0, 0)}, {"box": (-1.5, 14.98, -13, 3, 2, 2), "uv": (0, 24)},
                                             {"box": (-2, 12, -9, 1, 1, 2), "uv": (0, 10)}, {"box": (1, 12, -9, 1, 1, 2), "uv": (6, 10)}]},
    "body": {"pivot": (0, 12, -10), "boxes": [{"box": (-2, 15, -18, 4, 16, 6), "uv": (20, 0), "rx": 90}]},
    "tail1": {"pivot": (0, 15, 8), "boxes": [{"box": (-0.5, 15, 8, 1, 8, 1), "uv": (0, 15), "rx": 51.6}]},
    "tail2": {"pivot": (0, 20, 14), "boxes": [{"box": (-0.5, 20, 14, 1, 8, 1), "uv": (4, 15)}]},
    "hl": {"pivot": (1.1, 18, 5), "boxes": [{"box": (0.1, 18, 6, 2, 6, 2), "uv": (8, 13)}]},
    "hr": {"pivot": (-1.1, 18, 5), "boxes": [{"box": (-2.1, 18, 6, 2, 6, 2), "uv": (8, 13)}]},
    "fl": {"pivot": (1.2, 14.1, -5), "boxes": [{"box": (0.2, 14.1, -5, 2, 10, 2), "uv": (40, 0)}]},
    "fr": {"pivot": (-1.2, 14.1, -5), "boxes": [{"box": (-2.2, 14.1, -5, 2, 10, 2), "uv": (40, 0)}]},
}
llama1 = RigX("Llama1", LLAMA, mc.material(["entity/llama/llama_creamy.png"], alpha=True), 128, 64)
llama2 = RigX("Llama2", LLAMA, mc.material(["entity/llama/llama_brown.png"], alpha=True), 128, 64)
cat = RigX("Cat", CAT, mc.material(["entity/cat/cat_tabby.png"], alpha=True), 64, 32, scale=0.8)
def ploc(rig, part, f, d_px=(0, 0, 0)):
    ob = rig[part]; ob.location = V(ob["rest_loc"]) + V(d_px) * P; ob.keyframe_insert("location", frame=f)
CAT_SIT = {"body": ((-45, 0, 0), (0, 5, 4)), "head": ((0, 0, 0), (0, 1, 3.3)), "tail1": ((47, 0, 0), (0, -2, -8)),
           "tail2": ((153, 0, 0), (0, -0.8, -2)), "fl": ((-9, 0, 0), (0, -2, -1.7)), "fr": ((-9, 0, 0), (0, -2, -1.7)),
           "hl": ((-90, 0, 0), (0, -4, -3)), "hr": ((-90, 0, 0), (0, -4, -3))}
def cat_pose(f, sitting, head=(0, 0, 0)):
    for p_ in CAT:
        rot, d = CAT_SIT.get(p_, ((0, 0, 0), (0, 0, 0)))
        if not sitting:
            rot, d = ((90, 0, 0), (0, 0, 0)) if p_ == "tail2" else ((0, 0, 0), (0, 0, 0))
        if p_ == "head":
            rot = head
        cat.key(f, **{p_: rot}); ploc(cat, p_, f, d)

# ================================================================== items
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
TOOL_ROT = (0, 45, -90)
H_SOCK = socket(hero, "arm_r", "HeroHand", (-1, -0.5, -10.5), TOOL_ROT)
H_FLAT = socket(hero, "arm_r", "HeroFlat", (-1, -1.0, -10.5), (0, 0, -90))
H_LSOCK = socket(hero, "arm_l", "HeroLHand", (1, -0.5, -10.5), (0, 0, 90))
FLINT = item_obj("Flint", "item/flint_and_steel.png", 0.022); FLINT.parent = H_SOCK
CLOCKS = []
for q in range(16):
    o = item_obj(f"Clock{q}", f"item/clock_{(q * 4 + 40) % 64:02d}.png", 0.022); o.parent = H_FLAT; CLOCKS.append(o)
ROCKET_H = item_obj("RocketHand", "item/firework_rocket.png", 0.024); ROCKET_H.parent = H_SOCK
POPPY_H = item_obj("PoppyHero", "block/poppy.png", 0.024, grip=(7.5, 14.0)); POPPY_H.parent = H_LSOCK
B_SOCK = link(bpy.data.objects.new("BabyBreadHold", None)); B_SOCK.parent = baby.root
B_SOCK.location = (0, -0.72, 1.12)   # v5b: root-local (rig scale 0.5): 0.36 m in front of the root, at the crossed arms, under the nose; on the arms socket it sat hidden inside the arms
BREAD_B = item_obj("BreadBaby", "item/bread.png", 0.03); BREAD_B.parent = B_SOCK
BREAD_T = item_obj("BreadTable", "item/bread.png", 0.022)                          # the bread laid on the table
T_SOCK = socket(trader, "arms", "TraderArms", (2.0, -3.2, -3.0), (0, 0, 0))   # v4b: in front of the crossed-arm bar (arms-local, below the pivot); (0,-6.5,1) put it behind the nose / inside the head
POTION = item_obj("Potion", "item/potion.png", 0.021, grip=(7.5, 9.0)); POTION.parent = T_SOCK
POTION_L = item_obj("PotionLiquid", "item/potion_overlay.png", 0.021, grip=(7.5, 9.0), tint=(0.36, 0.42, 0.68)); POTION_L.parent = T_SOCK
# v4: classic grey-blue invisibility liquid (reads as a potion, not water); bottle and liquid share one grip so they line up
POTION_L.location = (0, -0.003, 0)
_pm = POTION_L.data.materials[0]; _pb = _pm.node_tree.nodes["Principled BSDF"]          # v4: the liquid glows faintly (potion glint): reads at night
_pl = [l for l in _pm.node_tree.links if l.to_socket == _pb.inputs["Base Color"]]
if _pl:
    _pm.node_tree.links.new(_pl[0].from_socket, _pb.inputs["Emission Color"])
_pb.inputs["Emission Strength"].default_value = 0.45
G_SOCK = socket(golem, "arm_r", "GolemHand", (0, -3.6, -27.0), (0, 0, 0))
POPPY_G = item_obj("PoppyGolem", "block/poppy.png", 0.03, grip=(7.5, 14.0)); POPPY_G.parent = G_SOCK
POPPY_T = item_obj("PoppyTable", "block/poppy.png", 0.022, grip=(7.5, 14.0))           # v5: laid on the table after he looks at it
CANDLE_ITEM = item_obj("CandleItem", "item/white_candle.png", 0.02)
BREAD_H = item_obj("BreadHero", "item/bread.png", 0.022); BREAD_H.parent = H_SOCK        # v5: he picks the bread up and takes a bite
BREAD_BIT = item_obj("BreadBitten", "item/bread.png", 0.022); BREAD_BIT.parent = H_SOCK
ATTACHED["Herobrine"] = [FLINT, ROCKET_H, POPPY_H, BREAD_H, BREAD_BIT] + CLOCKS
ATTACHED["Baby"] = [BREAD_B]
ATTACHED["Trader"] = [POTION, POTION_L]
ATTACHED["Golem"] = [POPPY_G]
ALL_ITEMS = [POPPY_T, FLINT, ROCKET_H, POPPY_H, BREAD_B, BREAD_T, POTION, POTION_L, POPPY_G, CANDLE_ITEM, BREAD_H, BREAD_BIT] + CLOCKS
for o in ALL_ITEMS:
    hide(o, 0, True)

# ================================================================== motion helpers
_root = {}
def root(rig, f, loc=None, yaw=None, pitch=None, roll=None):
    st = _root.setdefault(rig.name, {"loc": V((0, 0, 0)), "yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    if loc is not None: st["loc"] = V(loc)
    if yaw is not None: st["yaw"] = yaw
    if pitch is not None: st["pitch"] = pitch
    if roll is not None: st["roll"] = roll
    rig.root.location = st["loc"]; rig.root.keyframe_insert("location", frame=f)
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
    d = V(b) - V(a)
    return math.degrees(math.atan2(d.x, -d.y))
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

# ---- seating: Java riding pose (legs forward and splayed, hips on the stair step)
SEAT_Z = 0.5
HERO_SEAT = V((3.0, 0.845, SEAT_Z + 0.185 - 0.75))          # north chair (3,1), facing south (yaw 0), the cake right in front
_VZ = SEAT_Z + 0.17 - 0.705 + 0.23              # v3b: robe hem ON the seat (legs angled down under the table edge)
SEATS = {"W": (V((0.8, 0.0, _VZ)), 90), "E": (V((4.8, 0.0, _VZ)), 270)}
B_STAND = V((1.45, 2.3, 0.0))                 # v5: villager B stands behind the north row (between the lantern post and the baby's chair), facing the party
def guest_seat(k):
    return SEATS[k][0]
BABY_SEAT = V((1.65, 0.72, SEAT_Z + 0.0625 + 0.03 - 0.375 + 0.13))  # v3b: robe hem on the seat  # baby sits on chair (2,1) beside him
CAT_SEAT = V((4.3, 1.47, 1.105))                            # v3b: cat sits on the high back step of chair (4,1), his left
def sit_pose(rig, f, splay=14, **extra):
    kw = {"leg_r": (-84, 0, -splay), "leg_l": (-84, 0, splay)}
    if "arms" in rig.parts and rig.name != "Baby":
        kw = {"leg_r": (-54, 0, 0), "leg_l": (-54, 0, 0)}     # adult villager: robe hem on the seat, legs under the table edge
    if "arm_r" in rig.parts:
        kw.update({"arm_r": (-24, 0, 0), "arm_l": (-24, 0, 0)})
    if "body" in rig.parts:
        kw["body"] = (0, 0, 0)
    kw.update(extra)
    rig.key(f, **kw)
def stand_pose(rig, f, **extra):
    kw = {"leg_r": (0, 0, 0), "leg_l": (0, 0, 0)}
    if "arm_r" in rig.parts:
        kw.update({"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)})
    kw.update(extra)
    rig.key(f, **kw)

# ================================================================== sky (follows his heart): rain night -> clear starry night
world_sky = bpy.data.worlds.new("Sky"); sc.world = world_sky; world_sky.use_nodes = True
wn = world_sky.node_tree.nodes; wl = world_sky.node_tree.links
bg = wn["Background"]
tcw = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
wl.new(tcw.outputs["Generated"], sep.inputs[0]); wl.new(sep.outputs["Z"], mr.inputs[0])
mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.6
def _ramp(c0, c1):
    r = wn.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*mc.srgb(c0), 1); r.color_ramp.elements[1].color = (*mc.srgb(c1), 1)
    wl.new(mr.outputs[0], r.inputs[0]); return r
r_rain = _ramp((0.13, 0.15, 0.21), (0.035, 0.045, 0.075))
r_clear = _ramp((0.17, 0.24, 0.45), (0.045, 0.075, 0.19))      # v5: deep night BLUE at the zenith, never near-black
CLEAR = wn.new("ShaderNodeValue"); CLEAR.outputs[0].default_value = 0.0
skymix = wn.new("ShaderNodeMixRGB"); wl.new(CLEAR.outputs[0], skymix.inputs[0])
wl.new(r_rain.outputs[0], skymix.inputs[1]); wl.new(r_clear.outputs[0], skymix.inputs[2])
# stars: high-frequency noise thresholded, only above the horizon, faded in with CLEAR
nz = wn.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 240.0; nz.inputs["Detail"].default_value = 0.0
wl.new(tcw.outputs["Generated"], nz.inputs["Vector"])
sr = wn.new("ShaderNodeValToRGB"); sr.color_ramp.interpolation = "CONSTANT"
sr.color_ramp.elements[0].position = 0.0; sr.color_ramp.elements[0].color = (0, 0, 0, 1)
sr.color_ramp.elements[1].position = 0.765; sr.color_ramp.elements[1].color = (1.3, 1.3, 1.45, 1)
wl.new(nz.outputs["Fac"], sr.inputs[0])
up = wn.new("ShaderNodeMath"); up.operation = "GREATER_THAN"; up.inputs[1].default_value = 0.08
wl.new(sep.outputs["Z"], up.inputs[0])
m1 = wn.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; wl.new(up.outputs[0], m1.inputs[0]); wl.new(CLEAR.outputs[0], m1.inputs[1])
stars = wn.new("ShaderNodeMixRGB"); stars.blend_type = "ADD"
wl.new(m1.outputs[0], stars.inputs[0]); wl.new(skymix.outputs[0], stars.inputs[1]); wl.new(sr.outputs[0], stars.inputs[2])
wl.new(stars.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
SKY_STR = bg.inputs[1]
def sky_key(f, clear=None, strength=None):
    if clear is not None:
        CLEAR.outputs[0].default_value = clear; CLEAR.outputs[0].keyframe_insert("default_value", frame=f)
    if strength is not None:
        SKY_STR.default_value = strength; SKY_STR.keyframe_insert("default_value", frame=f)
world_sky.mist_settings.start = 4.0; world_sky.mist_settings.depth = 45.0; world_sky.mist_settings.falloff = "QUADRATIC"

MOON = mc.sun(rot=(48, 0, 8), energy=0.55, color=(0.62, 0.72, 1.0), name="Moon")       # v5: from the moon in the SOUTH sky (front light on the party)
MOON.data.angle = R(1.5)
def moon_key(f, e):
    MOON.data.energy = e; MOON.data.keyframe_insert("energy", frame=f)
# moon disc far in the south-west sky (above the cloud layer: revealed when the clouds part)
MOON_MAT = bpy.data.materials.new("MoonMat"); MOON_MAT.use_nodes = True
_mn = MOON_MAT.node_tree; _mn.nodes.remove(_mn.nodes["Principled BSDF"])
_mt = _mn.nodes.new("ShaderNodeTexImage"); _mt.image = mc._img("environment/celestial/moon/full_moon.png"); _mt.interpolation = "Closest"
_me = _mn.nodes.new("ShaderNodeEmission"); _me.inputs[1].default_value = 5.0; _mn.links.new(_mt.outputs["Color"], _me.inputs[0])
_mtr = _mn.nodes.new("ShaderNodeBsdfTransparent"); _mmx = _mn.nodes.new("ShaderNodeMixShader")
_mbw = _mn.nodes.new("ShaderNodeRGBToBW"); _mn.links.new(_mt.outputs["Color"], _mbw.inputs[0])
_mgt = _mn.nodes.new("ShaderNodeMath"); _mgt.operation = "GREATER_THAN"; _mgt.inputs[1].default_value = 0.08
_mn.links.new(_mbw.outputs[0], _mgt.inputs[0]); _mn.links.new(_mgt.outputs[0], _mmx.inputs[0])
_mn.links.new(_mtr.outputs[0], _mmx.inputs[1]); _mn.links.new(_me.outputs[0], _mmx.inputs[2])
_mn.links.new(_mmx.outputs[0], _mn.nodes["Material Output"].inputs[0])
MOON_POS = V((3.0, -60.0, 62.0))                     # v5: south sky, ~45 deg up from the table, 86 m (inside the 100 m clip), above the cloud layers
# v5: the MC moon is a square: an emissive pixel quad (procedural 16x16 face, the palette full_moon.png read too small), ~5 % of the frame
_mi = bpy.data.images.new("moon16", 16, 16, alpha=True); _mp = []
for _y in range(16):
    for _x in range(16):
        edge = _x in (0, 15) or _y in (0, 15)
        crater = (_x, _y) in {(4, 4), (5, 4), (4, 5), (10, 6), (11, 6), (10, 7), (6, 10), (7, 10), (6, 11), (11, 11), (3, 9), (12, 3)}
        c = (0.55, 0.57, 0.6) if edge else ((0.62, 0.64, 0.68) if crater else (0.9, 0.92, 0.86))
        _mp += [c[0], c[1], c[2], 1.0]
_mi.pixels = _mp
MOON_Q = bpy.data.materials.new("MoonQ"); MOON_Q.use_nodes = True
_qn = MOON_Q.node_tree; _qn.nodes.remove(_qn.nodes["Principled BSDF"])
_qt = _qn.nodes.new("ShaderNodeTexImage"); _qt.image = _mi; _qt.interpolation = "Closest"
_qe = _qn.nodes.new("ShaderNodeEmission"); _qe.inputs[1].default_value = 6.0; _qn.links.new(_qt.outputs["Color"], _qe.inputs[0])
_qn.links.new(_qe.outputs[0], _qn.nodes["Material Output"].inputs[0])
moon_disc = sprite("MoonDisc", MOON_Q, 4.6)
moon_disc.visible_shadow = False
moon_disc.location = MOON_POS

# v5: REAL Minecraft clouds = meshes built from clouds.png: each cloud pixel -> a 12 x 12 m cell, 4 m thick, face-culled.
#  * PATTERN layer (z 54-58): the game's cloud pattern, always there, drifting slowly +X.
#  * OVERCAST layer (z 46-50): every cell filled during the rain; split along a jagged blocky line through the moon's sightline into
#    a WEST and an EAST half that slide apart in opposite directions when the sky clears (the moon emerges from behind the edge).
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cb = CLOUD.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.15, 0.16, 0.2)), 1)
cb.inputs["Roughness"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (*mc.srgb((0.2, 0.22, 0.28)), 1); cb.inputs["Emission Strength"].default_value = 0.35
CLOUD_EMS = cb.inputs["Emission Strength"]; CLOUD_EMC = cb.inputs["Emission Color"]
def cloud_light(f, strength, col):
    CLOUD_EMS.default_value = strength; CLOUD_EMS.keyframe_insert("default_value", frame=f)
    CLOUD_EMC.default_value = (*mc.srgb(col), 1); CLOUD_EMC.keyframe_insert("default_value", frame=f)
cloud_light(0, 0.35, (0.2, 0.22, 0.28))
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
_CI = range(-12, 13); _CJ = range(-12, 12)
CLOUD_PAT = cloud_mesh("CloudsPattern", [(i, j) for i in _CI for j in _CJ if _cloud_px(i + 40, j + 90)], 54.0)
def _split(j):                                       # jagged split column (in cells) of the overcast, through the moon's sightline (x ~3)
    return int(math.floor(3.0 / CELL)) + (0 if (j * 7) % 5 < 2 else (1 if (j * 3) % 4 == 0 else -1))
_ow = [(i, j) for i in range(-14, 15) for j in range(-14, 13) if i < _split(j)]
_oe = [(i, j) for i in range(-14, 15) for j in range(-14, 13) if i >= _split(j)]
CLOUD_W = cloud_mesh("OvercastW", _ow, 46.0)
CLOUD_E = cloud_mesh("OvercastE", _oe, 46.0)
for o in (CLOUD_W, CLOUD_E, CLOUD_PAT):
    okey(o, 0, loc=(0, 0, 0))
def cover_key(f, v):
    pass
def break_key(f, v):
    pass

# ================================================================== rain: falling streak volumes (cyclic), splashes
RAIN_MAT = bpy.data.materials.new("Rain"); RAIN_MAT.use_nodes = True
_rn = RAIN_MAT.node_tree.nodes; _rl = RAIN_MAT.node_tree.links
_re = _rn.new("ShaderNodeEmission"); _re.inputs[0].default_value = (*mc.srgb((0.66, 0.74, 0.9)), 1); _re.inputs[1].default_value = 0.9
_rt = _rn.new("ShaderNodeBsdfTransparent"); _rm = _rn.new("ShaderNodeMixShader")
RAIN_A = _rm.inputs[0]; RAIN_A.default_value = 0.42
_rl.new(_rt.outputs[0], _rm.inputs[1]); _rl.new(_re.outputs[0], _rm.inputs[2]); _rl.new(_rm.outputs[0], _rn["Material Output"].inputs[0])
RAIN_SPEED = 0.48                     # m per frame
RAIN_OBJS = []
RAIN_DATA = {}
def rain_volume(name, cx, cy, sx, sy, n, z0=-1.0, h=20.0, seed=1):
    rnd = random.Random(seed)
    Vv, F = [], []
    for copy in (0, 1):
        for _ in range(n):
            x = cx + rnd.uniform(-sx / 2, sx / 2); y = cy + rnd.uniform(-sy / 2, sy / 2); z = z0 + copy * h + rnd.uniform(0, h)
            L = rnd.uniform(0.32, 0.5); w = 0.011
            for a in (0, 90):
                c, s_ = math.cos(R(a)) * w, math.sin(R(a)) * w
                k = len(Vv)
                Vv += [(x - c, y - s_, z), (x + c, y + s_, z), (x + c + 0.04, y + s_, z + L), (x - c + 0.04, y - s_, z + L)]
                F.append([k, k + 1, k + 2, k + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update(); me.materials.append(RAIN_MAT)
    o = link(bpy.data.objects.new(name, me))
    RAIN_DATA[name] = (Vv, F)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    per = int(round(h / RAIN_SPEED))
    o.location = (0, 0, 0); o.keyframe_insert("location", index=2, frame=0)
    o.location = (0, 0, -h); o.keyframe_insert("location", index=2, frame=per)
    fc = o.animation_data.action.fcurves[0]
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"
    fc.modifiers.new("CYCLES")
    o["cyclic"] = 1
    RAIN_OBJS.append(o)
    return o
RAIN1 = rain_volume("RainHill", 3.5, 0.0, 30, 26, 2600, seed=1)
RAIN2 = rain_volume("RainHeavy", 3.5, 0.0, 22, 20, 2200, seed=2)          # heavier rain from the clock insert on
RAIN3 = rain_volume("RainVillage", 3.5, -15.0, 40, 16, 2200, seed=3)
RAIN4 = rain_volume("RainRiver", 3.5, -7.5, 40, 7, 900, seed=4)
def rain_alpha(f, a):
    RAIN_A.default_value = a; RAIN_A.keyframe_insert("default_value", frame=f)

SPLASH_MATS = [tex_mat(f"particle/splash_{i}.png", alpha=True, emission=0.9, key=f"splash{i}") for i in range(4)]
SPLASHES = []
SPLASH_XY = []
def splash_field(pts, size=0.14, seed=5):
    rnd = random.Random(seed)
    for (x, y, z) in pts:
        o = sprite("Splash", SPLASH_MATS[rnd.randrange(4)], size * rnd.uniform(0.7, 1.2))
        o.location = (x, y, z + size * 0.35)
        per = rnd.randint(14, 34); ph = rnd.randint(0, per - 1)
        for ff, s_ in ((0, 0.0), (ph, 0.0), (ph + 1, 1.0), (ph + 4, 0.7), (ph + 6, 0.0), (per, 0.0)):
            o.scale = (s_,) * 3; o.keyframe_insert("scale", frame=ff)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            m_ = fc.modifiers.new("CYCLES")
        SPLASHES.append(o); SPLASH_XY.append((x, y))
_rs = random.Random(9)
_sp = []
for _ in range(30):                                            # table top + the cake
    x = _rs.uniform(1.6, 4.4); y = _rs.uniform(-0.45, 0.45)
    _ch = 0.4375 * CAKE_S - 0.02                               # v4: the 0.6-scale cake (top 1.30): no splashes floating over the old top
    z = 1.0 + 0.5 * CAKE_S if (abs(x - 3) < _ch and abs(y) < _ch) else 1.0
    if abs(x - 3) < _ch + 0.06 and abs(y) < _ch + 0.06 and not (abs(x - 3) < _ch and abs(y) < _ch):
        continue                                                 # (and none hanging off the cake edge)
    pass                                                         # v5c: no splashes on the table top (read as blue specks)
for _ in range(24):                                            # chair steps (north row)
    _sp.append((_rs.choice((2, 3, 4)) + _rs.uniform(-0.4, 0.4), _rs.uniform(0.55, 0.95), 0.5))
for _ in range(220):                                           # wet grass around the table
    x = _rs.uniform(-4, 11); y = _rs.uniform(-5, 4)
    if not (0.4 < x < 5.6 and -1.6 < y < 1.6):
        _sp.append((x, y, 0.0))
for _ in range(140):                                           # the river and the bridge
    x = _rs.uniform(-12, 18); y = _rs.uniform(-10.4, -5.6)
    _sp.append((x, y, 0.0 if BRIDGE_X[0] - 0.5 < x < BRIDGE_X[1] + 0.5 else -0.31))
for _ in range(90):                                            # village street
    _sp.append((_rs.uniform(-9, 16), _rs.uniform(-11.4, -10.6), 0.0))
splash_field(_sp)

# ================================================================== lightning
FLASHES = []
BOLT_MAT = bpy.data.materials.new("BoltMat"); BOLT_MAT.use_nodes = True
_bn = BOLT_MAT.node_tree; _bn.nodes.remove(_bn.nodes["Principled BSDF"])
_be = _bn.nodes.new("ShaderNodeEmission"); _be.inputs[0].default_value = (0.78, 0.86, 1.0, 1); _be.inputs[1].default_value = 30
_bn.links.new(_be.outputs[0], _bn.nodes["Material Output"].inputs[0])
FLASH_SUN = mc.sun(rot=(38, 0, 160), energy=0.0, color=(0.62, 0.74, 1.0), name="BoltSun")
FLASH_SUN.data.angle = R(0.6)
def bolt(frame, target, height=40, life=3, seed=0, flash=9000, sun=None, sun_rot=None):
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
    o = link(bpy.data.objects.new("Bolt", me))
    hide(o, 0, True); hide(o, frame, False); hide(o, frame + life, True)
    fl = mc.point_light(V(target) + V((0, 0, 12)), energy=0, color=(0.8, 0.88, 1.0), name="BoltFlash", size=6)
    for ff, e in [(frame - 1, 0), (frame, flash), (frame + 1, flash * 0.3), (frame + 2, flash * 0.8), (frame + life + 3, 0)]:
        lkey(fl, ff, e)
    if sun:
        # a hard, cold, very short strike light (2 pulses, 4 frames): reads as lightning, not daylight
        if sun_rot:
            FLASH_SUN.rotation_euler = [R(a) for a in sun_rot]; FLASH_SUN.keyframe_insert("rotation_euler", frame=frame - 1)
        for ff, e in [(frame - 1, 0.0), (frame, sun), (frame + 1, sun * 0.2), (frame + 2, sun * 0.65), (frame + 3, 0.0)]:
            lkey(FLASH_SUN, ff, e)
    FLASHES.append(frame)
    EVENTS.append((frame, "thunder", {"near": bool(flash > 20000 or sun)}))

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

# firework: rocket climbs with a spark trail, then a big star burst with a coloured flash
FW_COLS = [(1.0, 0.3, 0.25), (1.0, 0.82, 0.3), (0.45, 0.8, 1.0), (1.0, 0.45, 0.85)]
FW_MATS = [flat_mat(f"FW{i}", c, emission=22.0) for i, c in enumerate(FW_COLS)]
SPARK_SPR = [tex_mat(f"particle/spark_{i}.png", alpha=True, emission=9.0, tint=FW_COLS[i % 4], key=f"sprk{i}") for i in range(4)]
ROCKET_F = item_obj("RocketFly", "item/firework_rocket.png", 0.024)
hide(ROCKET_F, 0, True)
FW_LIGHT = mc.point_light((0, 0, 0), energy=0, color=(1.0, 0.45, 0.75), name="FireworkFlash", size=2.0)
def firework(f_launch, base, apex, f_burst, n=90, radius=7.0, f_place=None):
    hide(ROCKET_F, f_place if f_place is not None else f_launch, False); hide(ROCKET_F, f_burst, True)
    base, apex = V(base), V(apex)
    if f_place is not None:                                      # v4: it stands on the table, fuse fizzing, before it lifts off
        okey(ROCKET_F, f_place, loc=base, rot=(0, 0, 0)); okey(ROCKET_F, f_launch - 1, loc=base, rot=(0, 0, 0))
        for ff in range(f_place + 1, f_launch, 2):
            sparks(ff, base - V((0, 0, 0.12)), n=3)
    for k in range(0, f_burst - f_launch + 1):
        t = k / max(1, f_burst - f_launch)
        e = t * t * (3 - 2 * t) * 0.35 + t * 0.65
        okey(ROCKET_F, f_launch + k, loc=base.lerp(apex, e), rot=(0, 0, k * 25))
        if k % 2 == 0:
            o = sprite("Trail", SPARK_SPR[1], 0.12)
            p = base.lerp(apex, e) - V((0, 0, 0.25))
            sprite_path(o, [(f_launch + k - 1, p, 0.0), (f_launch + k, p, 1.0), (min(f_launch + k + 6, cut_after(f_launch) - 1), p - V((0, 0, 0.3)), 0.0)])
    EVENTS.append((f_launch, "fw_launch", None))
    rnd = random.Random(42)
    nxt = cut_after(f_burst) + 140
    for i in range(n):
        u = rnd.uniform(-1, 1); a = rnd.uniform(0, 6.283)
        d = V((math.sqrt(1 - u * u) * math.cos(a), math.sqrt(1 - u * u) * math.sin(a), u))
        o = sprite("Star", SPARK_SPR[i % 4], 0.5)
        keys = [(f_burst - 1, apex, 0.0)]
        for k in range(0, 46, 3):
            t = k / 30
            p = apex + d * (radius * (1 - math.exp(-t * 3.2))) + V((0, 0, -1.6 * t * t))
            keys.append((f_burst + k, p, (1.0 - k / 50) * (0.7 + 0.5 * ((i + k) % 2))))
        keys.append((f_burst + 48, keys[-1][1], 0.0))
        c_cut = cut_after(f_burst) - 1                           # v4: no star sprites leaking into the next shot
        keys = [k for k in keys if k[0] < c_cut] + [(c_cut, keys[0][1], 0.0)]
        sprite_path(o, keys)
    FW_LIGHT.location = apex
    c_ = cut_after(f_burst)                     # the flash must die at the cut (v1 lit the final's first frames like daylight)
    for ff, e in ((f_burst - 1, 0), (f_burst, 5200), (f_burst + 2, 2600), (f_burst + 4, 700), (min(f_burst + 12, c_ - 1), 200), (c_ - 1, 0), (c_, 0)):
        lkey(FW_LIGHT, ff, e * (apex.z / 13.5) ** 2)       # v5: a coloured glow for 3-4 frames, never daylight
    EVENTS.append((f_burst, "fw_blast", None))

# ================================================================== per-shot key / rim / fill (keyed constant per shot)
def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
# soft cold sky bounce over the hill + warm pool over the table (candles alone are too small at 10 spp)
SKY_FILL = area("SkyFill", (3.0, 1.0, 9.0), 12.0, 160, (0.45, 0.55, 0.85), look=(3.0, 0.0, 0.0))
TABLE_POOL = area("TablePool", (3.0, 0.1, 3.0), 3.0, 30, (1.0, 0.66, 0.36), look=(3.0, 0.1, 0.0))
VILL_FILL = area("VillageFill", (3.5, -6.0, 9.0), 30.0, 1100, (0.42, 0.52, 0.88), look=(3.5, -14.0, 0.0))
def spot(name):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.spot_size = R(70); l.spot_blend = 0.9; l.shadow_soft_size = 0.4
    return link(bpy.data.objects.new(name, l))
KEY, RIM, FILL, RIM2 = spot("Key"), spot("Rim"), spot("Fill"), spot("Rim2")
CAM_FILL = mc.point_light((0, 0, -50), energy=0, color=mc.srgb((0.75, 0.82, 1.0)), name="CamFill", size=1.5)
def cam_fill(n, loc, e):
    CAM_FILL.location = loc; CAM_FILL.keyframe_insert("location", frame=S(n)); CAM_FILL.keyframe_insert("location", frame=E(n)); lkey(CAM_FILL, S(n), e)
    lkey(CAM_FILL, E(n), e)
    nxt = E(n) + 1
    if nxt < TOTAL:
        lkey(CAM_FILL, nxt, 0.0)
SET_LIGHT = {
    "R": {"key": ((1.0, 0.74, 0.48), 55), "rim": ((0.55, 0.7, 1.0), 150), "fill": ((0.4, 0.48, 0.7), 16)},
    "V": {"key": ((0.75, 0.82, 1.0), 70), "rim": ((1.0, 0.7, 0.4), 60), "fill": ((0.4, 0.48, 0.7), 20)},
    "C": {"key": ((1.0, 0.78, 0.55), 60), "rim": ((0.7, 0.8, 1.0), 120), "fill": ((0.5, 0.52, 0.72), 22)},
}
def _rot2(v, deg):
    c, s = math.cos(R(deg)), math.sin(R(deg))
    return V((v.x * c - v.y * s, v.x * s + v.y * c, 0))
def _aim(o, loc, tgt):
    o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
def shot_lights(n, subj, cam_loc, side=1, kmul=1.0, rmul=1.0, fmul=1.0, subj2=None, r2mul=0.0, dist=2.1):
    f0 = S(n)
    L_ = SET_LIGHT[SET_OF[n]]
    subj = V(subj); d = V(cam_loc) - subj; d.z = 0; d.normalize()
    k_loc = subj + _rot2(d, side * 40) * dist + V((0, 0, 0.7))
    r_loc = subj + _rot2(-d, -side * 30) * 1.9 + V((0, 0, 1.2))
    f_loc = subj + _rot2(d, -side * 35) * 2.4 + V((0, 0, 0.2))
    for o, loc, (col, e), mul in ((KEY, k_loc, L_["key"], kmul), (RIM, r_loc, L_["rim"], rmul), (FILL, f_loc, L_["fill"], fmul)):
        _aim(o, loc, subj)
        o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
        o.data.color = mc.srgb(col); o.data.energy = e * mul
        o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
    if subj2 is not None and r2mul > 0:
        s2 = V(subj2); d2 = V(cam_loc) - s2; d2.z = 0; d2.normalize()
        _aim(RIM2, s2 + _rot2(-d2, side * 25) * 1.8 + V((0, 0, 1.3)), s2)
        RIM2.data.color = mc.srgb(L_["rim"][0]); RIM2.data.energy = L_["rim"][1] * r2mul
    else:
        RIM2.data.energy = 0
    RIM2.keyframe_insert("location", frame=f0); RIM2.keyframe_insert("rotation_euler", frame=f0)
    RIM2.data.keyframe_insert("energy", frame=f0); RIM2.data.keyframe_insert("color", frame=f0)

# ================================================================== camera + compositor
cam = mc.camera(lens=24)
cam.data.clip_start = 0.03
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36.0
INTERP = {}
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
    ck(f0, a, la, lens0, interp); ck(f1, b or a, lb or la, lens1 or lens0, interp)
    CAMS[n] = (V(a), V(la), lens0)
def fcam(center, az, H, lens=24, dz=0.0, look_dz=0.0):
    """camera on azimuth az (deg, from the subject toward the camera) at the distance where a frame H metres tall fits."""
    d = H * lens / 36.0
    c = V(center)
    return c + V((math.cos(R(az)) * d, math.sin(R(az)) * d, dz)), c + V((0, 0, look_dz))
def push(a, la, k):
    """camera moved a fraction k toward its look point (slow push-in end key)."""
    return V(a).lerp(V(la), k), V(la)
SHAKES = []
SHUTTER = {}      # per-frame motion-blur shutter overrides (default 0.3)
def shake(f, n=4, amt=0.04):
    SHAKES.append((f, f + n, amt))

sc.use_nodes = True
cnt = sc.node_tree; cnt.nodes.clear()
sc.view_layers[0].use_pass_mist = True
rl = cnt.nodes.new("CompositorNodeRLayers")
FOG_RGB = cnt.nodes.new("CompositorNodeRGB")
FOG_AMT = cnt.nodes.new("CompositorNodeValue")
fm = cnt.nodes.new("CompositorNodeMath"); fm.operation = "MULTIPLY"
cnt.links.new(rl.outputs["Mist"], fm.inputs[0]); cnt.links.new(FOG_AMT.outputs[0], fm.inputs[1])
fogmix = cnt.nodes.new("CompositorNodeMixRGB")
cnt.links.new(fm.outputs[0], fogmix.inputs[0]); cnt.links.new(rl.outputs["Image"], fogmix.inputs[1]); cnt.links.new(FOG_RGB.outputs[0], fogmix.inputs[2])
glare = cnt.nodes.new("CompositorNodeGlare"); glare.glare_type = "FOG_GLOW"; glare.quality = "MEDIUM"; glare.threshold = 0.85; glare.size = 7; glare.mix = -0.62
cnt.links.new(fogmix.outputs[0], glare.inputs[0])
GRADE = cnt.nodes.new("CompositorNodeColorBalance"); GRADE.correction_method = "LIFT_GAMMA_GAIN"
cnt.links.new(glare.outputs[0], GRADE.inputs[1])
ell = cnt.nodes.new("CompositorNodeEllipseMask"); ell.width = 0.95; ell.height = 0.9
blur = cnt.nodes.new("CompositorNodeBlur"); blur.use_relative = True; blur.factor_x = 22; blur.factor_y = 22; blur.filter_type = "GAUSS"
cnt.links.new(ell.outputs[0], blur.inputs[0])
vig = cnt.nodes.new("CompositorNodeMixRGB"); vig.blend_type = "MULTIPLY"; vig.inputs[0].default_value = 0.4
cnt.links.new(GRADE.outputs[0], vig.inputs[1]); cnt.links.new(blur.outputs[0], vig.inputs[2])
comp = cnt.nodes.new("CompositorNodeComposite")
cnt.links.new(vig.outputs[0], comp.inputs[0])
FOGS = {"R": ((0.07, 0.085, 0.13), 0.42), "V": ((0.07, 0.085, 0.13), 0.5), "C": ((0.06, 0.08, 0.16), 0.3)}
GAINS = {"R": (0.96, 1.0, 1.08), "V": (0.96, 1.0, 1.08), "C": (1.06, 1.0, 0.95)}
def fog_key(f, set_):
    col, amt = FOGS[set_]
    FOG_RGB.outputs[0].default_value = (*mc.srgb(col), 1); FOG_RGB.outputs[0].keyframe_insert("default_value", frame=f)
    FOG_AMT.outputs[0].default_value = amt; FOG_AMT.outputs[0].keyframe_insert("default_value", frame=f)
    GRADE.gain = GAINS[set_]; GRADE.keyframe_insert("gain", frame=f)
for n, _ in SHOT_LIST:
    fog_key(S(n), SET_OF[n])

# ================================================================== v5 STORY (fixes every item of hb3/v4_defects.md)
# Geometry: Herobrine sits on the north chair (3,1) facing south; the 0.6 cake on (3,0). v5 rest pose = hands in his LAP under the table
# edge (no arm ever sticks out over the table); every gesture leaves the lap by a planned path (/workspace/work/hb5/plan.py: Dijkstra over
# an Euler grid, every pose >= 2 cm from table / cake / candle / chair backs) and the acting point (striker tip, fingertip, hand) is solved to
# its target (hb5/sol3.py).
HEAD_C = V((3.0, 0.845, 1.69))
FACE_C = V((3.0, 0.605, 1.66))
FLAME_C = V((3.0, 0.0, WICK_Z + 0.045))           # v5c: 0.42 cake + 0.5 candle (wick 1.429)
WICK = V((3.0, 0.0, WICK_Z))
BREAD_POS = V((2.37, 0.23, 1.0 + 0.012))          # in front of his right hand, west of the cake
ROCKET_POS = V((2.37, 0.23, 1.0))
CAT_TABLE = V((4.25, 0.05, 1.17)); CAT_YAW = 180   # v5c: the cat sits at the table's far EAST end, facing the lens (on the west end it was a low-left foreground block in relight/sing2; nearer the front it sat in front of the joy/poppy lenses)   # v5: on the table's west end, by the baby, facing him (tail over the south edge)  # v5: the cat sits on the table's east end (off every poppy / face line)
GOLEM_SIDE = V((5.1, 2.2, 0.0)); GOLEM_YAW = -45    # v5: the golem stands at his LEFT side (not looming behind his head)
G_GIVE = (-70, 0, 26)                              # golem right hand ~(4.10, 1.12, 1.56): the poppy offered at his chest height
G_PATH = [(-22, 0, -6), (-95, 0, -6)]              # straight up first, then in (clears the empty chair's back; fk-checked)
L_TAKE = (20, -110, -5)                            # his left hand up to (3.90, 0.99, 1.58)
L_HOLD = (-40, -100, 0)                            # poppy held up out front-left at shoulder height (3.78, 0.40, 1.46)
L_PLACE_PATH = [(-30, -30, 30), (-45, -45, 45), (-90, -30, 45)]
L_PLACE = (-82, 0, 24)                             # left hand over the table at (3.63, 0.23, 1.20): lays the poppy down
A_REST = (-14, 0, 0); A_TL = (-14, 0, 0)           # v5: hands in the lap (7 cm under the table edge)
B_REST = (0, 0, 0)
UP_R = [(-15, 60, 0), (-30, 75, 0)]                # out of the lap (planned, v5c aplan for the lower wick)
STRIKE_PATH = UP_R + [(-75, 60, 0), (-105, 45, 5)]     # v5c: up beside the cake first, then in at wick height (the held flint cleared the cake corner by < 1 cm)
A_STRIKE = (-102, 0, 24); B_STRIKE = (4, 0, 0)    # v5c: striker tip 1.7 cm from the lower wick (sparks spawn there)
STRIKE_TIP = V((2.963, 0.015, 1.46))
PINCH_PATH = list(UP_R)
A_PINCH = (-118, 60, 0); B_PINCH = (8, 0, 0)       # v5c: fingertip on the lower flame (3.02, 0.0, 1.47)
CLOCK_PATH = [(-30, 30, -30), (-45, 45, -45), (-60, 45, -45), (-75, 45, -30)]
A_CLOCK = (-86, 30, -6)                            # hand (2.56, 0.20, 1.33): clock held low in front of his chest
PICK_PATH = [(-30, 30, -30), (-45, 45, -45), (-90, 30, -45)]
A_PICK = (-82, 0, -24); B_PICK = (4, 0, 0)         # hand 17 cm over the bread / rocket spot
A_EAT = (-106, 0, -18)                             # bread held up before his mouth (MC eating pose)
BACK_PATH = [(-75, 45, -30), (-60, 45, -45), (-45, 45, -45), (-15, 15, -15)]
def hero_arm(f, arm, body=None, head=None, arm_l=None):
    kw = {"arm_r": arm}
    if body is not None: kw["body"] = body
    if head is not None: kw["head"] = head
    if arm_l is not None: kw["arm_l"] = arm_l
    hero.key(f, **kw)
def arm_path(f0, f1, path, end, body_end=B_REST, arm="arm_r", start=None):
    """keys the arm along the planned polyline (start -> waypoints -> end), DENSE keys every 2 frames with an ease-in-out on the
    arc length, so the Bezier curves can't leave the checked (linear) path."""
    pts_ = ([start] if start is not None else []) + list(path) + [end]
    if start is None:
        pts_ = [pts_[0]] + pts_
    seg = [sum(abs(a - b) for a, b in zip(p_, q_)) for p_, q_ in zip(pts_[:-1], pts_[1:])]
    tot = sum(seg) or 1.0
    for ff in range(f0, f1 + 1, 2):
        u = (ff - f0) / max(1, f1 - f0); u = u * u * (3 - 2 * u); d_ = u * tot
        k_ = 0
        while k_ < len(seg) - 1 and d_ > seg[k_]:
            d_ -= seg[k_]; k_ += 1
        t_ = d_ / seg[k_] if seg[k_] else 1.0
        a_ = tuple(pts_[k_][i] * (1 - t_) + pts_[k_ + 1][i] * t_ for i in range(3))
        if ff > f0 or start is not None:
            hero.key(ff, **{arm: a_})
    hero.key(f1, **{arm: end}); hero.key(f1, body=body_end)
def key_light(n, loc, tgt, energy, color, o=None):
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
def hfcam(center, az, H, lens, dz=0.0):
    return fcam(V(center), az, H, lens, dz=dz)
def face_fill(n, cam_loc, e, up=0.6):
    """v5: soft cold fill from the lens side for every face shot (phone brightness, faces never read by the eyes alone)."""
    cam_fill(n, V(cam_loc) + V((0, 0, up)), e)

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=0); sit_pose(hero, 0, body=B_REST, head=(6, 0, 0), arm_r=A_REST, arm_l=A_TL)
face(0, None); eyes(0, 3.0); eyeglow(0, 1.2)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(-0.85, -13.5, 0), yaw=180)
root(vA, 0, loc=(-9, -13.6, 0), yaw=180); root(vB, 0, loc=(8, -12.85, 0), yaw=180); root(vC, 0, loc=(16, -12.75, 0), yaw=180)
root(cat, 0, loc=(15.9, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(3.5, -7.0, 0), yaw=180); root(llama1, 0, loc=(2.72, -8.2, 0), yaw=180); root(llama2, 0, loc=(4.2, -8.7, 0), yaw=180)
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True)
hide(RAIN2, 0, True)
lkey(TABLE_POOL, 0, 0.0)
hide(BREAD_T, 0, True)
EVENTS.append((0, "rain_start", None))

# ---------------- 1 HOOK (1.8 s): the hand is already moving at frame 0: spark at the wick f8, flame f10; he looks at the lone flame
f = S("hook")
show_item(FLINT, f, E("hook"))
hero.key(f, body=B_REST, head=(4, 0, -6))
arm_path(f, f + 8, STRIKE_PATH[2:], A_STRIKE, body_end=B_STRIKE, start=UP_R[1])
hero.key(f + 8, head=(14, 0, -2))
sparks(f + 8, STRIKE_TIP, n=16)
EVENTS.append((f + 8, "ignite", {"x": 3}))
candle(3, f + 10, True)
lkey(TABLE_POOL, f + 9, 0.0); lkey(TABLE_POOL, f + 16, 30.0)
hero.key(f + 14, arm_r=A_STRIKE, body=B_STRIKE)
arm_path(f + 16, f + 34, list(reversed(STRIKE_PATH)), A_REST, start=A_STRIKE)
hero.key(f + 20, head=(16, 0, 0)); hero.key(E("hook"), head=(15, 0, 0))     # looks down at the lone flame
HKA, HKL = hfcam((2.85, 0.45, 1.45), 265, 3.2, 30, dz=1.4)          # (hb5/camsearch.py: cake <= 33 %, face centred, hand + wick in frame)
shot("hook", HKA, HKL, *push(HKA, HKL, 0.04), lens0=30)
shot_lights("hook", HEAD_C, HKA, side=1, kmul=0.35, rmul=0.7, fmul=0.4)
face_fill("hook", HKA, 35)

# ---------------- 2 WIDE (1.4 s): high front 3/4: one table in the rain, four EMPTY chairs, his face; he looks over to the village
f = S("wide")
hide(FLINT, f, True)
WA, WL = hfcam((3.0, 0.4, 0.9), 300, 5.6, 24, dz=3.6)
shot("wide", WA, WL, *push(WA, WL, 0.03), lens0=24)
shot_lights("wide", HEAD_C, WA, side=1, kmul=1.0, rmul=1.0, fmul=0.8, dist=2.4)
face_fill("wide", WA, 160)
lkey(TABLE_POOL, f, 32)
hero.key(f, head=(15, 0, 0), arm_r=A_REST, body=B_REST)
hero.key(f + 14, head=(2, 0, 10)); hero.key(f + 24, head=(-2, 0, 34))     # lifts his eyes to the houses across the river (south-east)
hero.key(E("wide"), head=(-2, 0, 35))

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks at him, turns away, SLAPS the shutter shut
def window_villager(r_, n, wx, look_yaw, t_look, t_away, z=0.0):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -12.78, z), yaw=180)          # flush in the opening (v5: was 0.26 m deeper -> half hidden by the reveal)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 20, 5, 20)
SH1_L = V((6.0, -12.3, 1.62)); SH1_A = SH1_L + V((0.24, 0.97, 0)).normalized() * 6.0 + V((0, 0, 0.15))   # east of the normal: the leaf folds in from the west
shot("shut1", SH1_A, SH1_L, SH1_A + V((-0.04, -0.12, 0)), SH1_L, lens0=80)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((6.25, -9.9, 1.95)), SH1_L + V((0, -0.3, 0)), 140, (0.85, 0.9, 1.0))
shutter("H3_6", f + 27)

# ---------------- 3b SHUT2 (1.1 s): a wider 3/4 of H4 (window + door): villager C glances, turns away, shuts its window too
f = S("shut2")
window_villager(vC, "shut2", 14.0, 26, 4, 15)
SH2_L = V((14.6, -12.2, 1.45)); SH2_A = SH2_L + V((-0.36, 0.93, 0)).normalized() * 6.6 + V((0, 0, 0.45))
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.05, -0.08, 0)), SH2_L, lens0=40)
shot_lights("shut2", V((14.0, -12.45, 1.6)), SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((13.6, -9.8, 1.95)), V((14.0, -12.6, 1.5)), 150, (0.85, 0.9, 1.0))
cam_fill("shut2", V((14.3, -9.6, 3.0)), 180)
shutter("H4_14", f + 21)

# ---------------- 4 CLOCK (2.2 s, U-A): the clock is already in his hand at the cut; held LOW in front of his chest; he looks DOWN at it,
# the hands spin, then he lifts his head and looks at the empty road
f = S("clock")
hide(vC, f, True)
face(f, "sad"); eyes(f, 2.6); eyeglow(f, 0.9)
hero.key(f, body=B_REST, head=(26, 0, -16))
arm_path(f, f + 10, CLOCK_PATH[2:], A_CLOCK, start=CLOCK_PATH[1])
hero.key(f + 12, head=(32, 0, -24))                               # glances down at it
hero.key(f + 40, head=(31, 0, -23))
hero.key(f + 52, head=(-2, 0, 6), arm_r=(-84, 30, -6))            # lifts his head: looks down the empty road
hero.key(E("clock"), head=(-3, 0, 7), arm_r=(-84, 30, -6))
for q, o in enumerate(CLOCKS):
    hide(o, 0, True)
step_ = 3
for k, ff in enumerate(range(f, E("clock") + 1, step_)):
    q = k % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
hide(RAIN2, f + 30, False)
EVENTS.append((f + 30, "rain_heavy", None))
CKA, CKL = hfcam((2.74, 0.40, 1.45), 248, 3.3, 40, dz=1.35)      # v5c: a touch wider + gentler push: cake <= 27 %
shot("clock", CKA, CKL, *push(CKA, CKL, 0.03), lens0=40)
shot_lights("clock", HEAD_C, CKA, side=-1, kmul=1.0, rmul=1.1)
face_fill("clock", CKA, 40)

# ---------------- 5 TRADER (1.7 s, his POV over the candle): a wandering trader and his two llamas are already coming up the path
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
face(f, None)
hero.key(f, head=(-3, 0, 7), body=B_REST)
arm_path(f, f + 12, list(reversed(CLOCK_PATH)), A_REST, start=A_CLOCK)       # puts the clock away (empty hand after the cut)
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
TR_STOP = V((3.55, -3.2, 0))
walk(trader, f, f + 34, (3.45, -6.6, 0), TR_STOP, yaw=180, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 36, (2.72, -8.2, 0), (2.68, -4.7, 0), yaw=180)     # v5c: both llamas stop inside the frame
quad_walk(llama2, f, f + 38, (4.2, -8.7, 0), (4.32, -4.8, 0), yaw=180)
TR_YAW = near(180, yaw_to(TR_STOP, HEAD_C))
root(trader, f + 36, loc=TR_STOP, yaw=TR_YAW)
trader.key(f + 34, head=(0, 0, 0)); trader.key(f + 42, head=(-12, 0, 0))    # stops and looks up at him
trader.key(E("trader"), head=(-12, 0, 0))
TA_ = V((3.3, 0.45, 1.95)); TL_ = V((3.5, -4.6, 1.25))           # v5c: 32 mm: the trader whole, both llamas inside the frame
shot("trader", TA_, TL_, TA_ + V((0, -0.08, 0)), TL_, lens0=32)
shot_lights("trader", V((3.55, -3.2, 1.5)), TA_, side=-1, kmul=1.4, rmul=1.0, dist=2.2)

# ---------------- 6 UNEASY (1.1 s): the trader looks at him, at the lone cake, glances away: uneasy (the motive for leaving)
f = S("uneasy")
trader.key(f, head=(-12, 0, 0))
trader.key(f + 8, head=(10, 0, 8))                                # down at the cake
trader.key(f + 16, head=(-10, 0, 0))                              # back at him
trader.key(f + 24, head=(4, 0, -38)); trader.key(E("uneasy"), head=(4, 0, -40))   # looks away
root(trader, f + 20, loc=TR_STOP, yaw=TR_YAW); root(trader, E("uneasy"), loc=TR_STOP + V((0.05, -0.08, 0)), yaw=TR_YAW - 6)  # a half step back
llama1.key(f, head=(0, 0, 0)); llama2.key(f, head=(0, 0, 0))
UNA, UNL = V((2.45, -1.2, 1.85)), V((3.55, -3.3, 1.5))
shot("uneasy", UNA, UNL, *push(UNA, UNL, 0.05), lens0=40)
shot_lights("uneasy", TR_STOP + V((0, 0, 1.6)), UNA, side=1, kmul=1.4, rmul=1.0)

# ---------------- 7 HOPE (1.0 s, close-up): a guest? brows rise (closed mouth), the eyes brighten
f = S("hope")
face(f, None); face(f + 8, "soft")
eyes(f, 2.6); eyes(f + 12, 3.4); eyeglow(f + 12, 1.2)
hero.key(f, head=(-3, 0, 7), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 12, head=(-8, 0, 10)); hero.key(E("hope"), head=(-9, 0, 11))
HPA, HPL = hfcam((3.02, 0.70, 1.81), 300, 1.35, 70, dz=0.35)    # v5c: framed 5 cm higher: no cake strip at the bottom edge
shot("hope", HPA, HPL, *push(HPA, HPL, 0.06), lens0=70)
shot_lights("hope", HEAD_C, HPA, side=1, kmul=1.0, rmul=1.0)
face_fill("hope", HPA, 25)

# ---------------- 8 VANISH (2.2 s): he lifts an invisibility potion to his chest, looks at it, drinks with his head tipped back
# (the bottle beside the snout), FADES out over 12 frames; small grey effect swirls rise from the empty spot; the llamas look at the air
f = S("vanish")
show_item(POTION, f + 2, f + 40); show_item(POTION_L, f + 2, f + 40)
okey(T_SOCK, f, loc=V((2.0, -3.2, -3.0)) * P); okey(T_SOCK, f + 16, loc=V((2.0, -3.2, -3.0)) * P)
okey(T_SOCK, f + 22, loc=V((3.0, -4.6, 2.5)) * P); okey(T_SOCK, f + 36, loc=V((3.0, -4.6, 2.5)) * P)   # up beside the snout
okey(T_SOCK, f + 40, loc=V((2.0, -3.2, -3.0)) * P)
okey(T_SOCK, f, rot=(0, 0, 0)); okey(T_SOCK, f + 16, rot=(0, 0, 0)); okey(T_SOCK, f + 22, rot=(0, -40, 0)); okey(T_SOCK, f + 36, rot=(0, -40, 0))
trader.key(f, head=(4, 0, -40), arms=(-43, 0, 0))
trader.key(f + 6, arms=(-48, 0, 0), head=(14, 0, -6))                     # lifts the bottle, looks down at it
trader.key(f + 14, head=(-10, 0, 0))                                      # one more look at him
trader.key(f + 20, arms=(-50, 0, 0), head=(-26, 0, 0))                    # tips his head back (arm bar stays on the body)
trader.key(f + 36, arms=(-50, 0, 0), head=(-28, 0, 0))
trader.key(f + 40, arms=(-44, 0, 0), head=(-6, 0, 0))
EVENTS.append((f + 22, "drink", None))
_mouth = TR_STOP + V((0.1, 0.25, 1.45))
for q, fq in enumerate((f + 24, f + 28, f + 32)):
    burst(fq, _mouth, 4, DRINK_MAT, spread=0.25, up=0.6, size=0.025, life=10, gravity=6.0, floor=0.0, seed=fq)
swirl(f + 30, TR_STOP + V((0, 0, 0.2)), n=7, dur=30, r=0.34, h=1.9, size=0.09)
trader_fade(f + 34, f + 46)
swirl(f + 48, TR_STOP + V((0, 0, 0.1)), n=5, dur=26, r=0.26, h=1.6, size=0.09)
hide(trader, f + 47, True)
EVENTS.append((f + 36, "vanish", None))
llama1.key(f + 44, head=(0, 0, 0)); llama1.key(f + 52, head=(10, 0, 28))
llama2.key(f + 46, head=(0, 0, 0)); llama2.key(f + 54, head=(6, 0, -24))
VA_, VL_ = V((2.7, -1.35, 1.8)), V((3.55, -3.3, 1.35))
shot("vanish", VA_, VL_, VA_ + V((0.03, -0.05, 0)), VL_, lens0=32)
shot_lights("vanish", TR_STOP + V((0, 0, 1.6)), VA_, side=1, kmul=1.4, rmul=1.0)

# ---------------- 9 SAD (1.7 s, close-up): his head sinks, the brows fall, the glow dims; the camera tilts down WITH the head
f = S("sad")
hide(llama1, f, True); hide(llama2, f, True)
face(f, "soft"); face(f + 12, "sad")
eyes(f, 3.4); eyes(f + 30, 2.0); eyeglow(f, 1.2); eyeglow(f + 30, 0.6)
hero.key(f, head=(-9, 0, 11), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 12, head=(-6, 0, 9))
hero.key(f + 36, head=(18, 0, 0))
hero.key(E("sad"), head=(19, 0, 0))
SDA, SDL = hfcam((3.0, 0.70, 1.86), 300, 1.3, 85, dz=0.3)        # v5c: higher + a smaller tilt: the cake stays below the frame
shot("sad", SDA, SDL, SDA + V((0, 0, -0.06)), SDL + V((0, -0.04, -0.06)), lens0=85)
shot_lights("sad", HEAD_C, SDA, side=-1, kmul=0.9, rmul=1.0)
face_fill("sad", SDA, 22)

# ---------------- 10 SNUFF (1.9 s, medium on his acting side): his hand comes in and PINCHES the wick: the flame dies at the touch, smoke
f = S("snuff")
hero.key(f, head=(19, 0, 0), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 6, head=(12, 0, -4))                                  # looks at the flame
arm_path(f + 8, f + 26, PINCH_PATH, A_PINCH, body_end=B_PINCH, start=A_REST)
hero.key(f + 8, body=B_REST); hero.key(f + 22, body=B_REST)                # leans in only for the last frames (planned at body 0)
hero.key(f + 30, arm_r=A_PINCH, body=B_PINCH, head=(14, 0, -3))
candle(3, f + 28, False, snd="extinguish"); smoke(f + 28, WICK + V((0, 0, 0.06)), n=6, size=0.18)
lkey(TABLE_POOL, f + 27, 30.0); lkey(TABLE_POOL, f + 29, 6.0)
arm_path(f + 34, f + 50, list(reversed(PINCH_PATH)), A_REST, start=A_PINCH)
hero.key(f + 34, body=B_PINCH); hero.key(f + 38, body=B_REST)
hero.key(f + 50, head=(20, 0, 0)); hero.key(E("snuff"), head=(21, 0, 0))
SNA, SNL = hfcam((2.9, 0.4, 1.45), 258, 3.2, 32, dz=1.4)
shot("snuff", SNA, SNL, *push(SNA, SNL, 0.04), lens0=32)
shot_lights("snuff", HEAD_C, SNA, side=1, kmul=0.8, rmul=1.0, fmul=0.8)
face_fill("snuff", SNA, 45)

# ---------------- 11 WINDOW (1.1 s): across the river a baby villager watches from the H2 window; the light on the hill went out; it
# turns away from the window (it's going to him)
f = S("window")
hide(baby, f, False); rest(baby, f); hide(BREAD_B, f, True)
snap(baby, f, loc=(1.0, -12.85, 1.0), yaw=180)
baby.key(f, head=(-6, 0, 0)); baby.key(f + 10, head=(-8, 0, 6)); baby.key(f + 18, head=(-8, 0, 6))
root(baby, f + 22, loc=(1.0, -12.85, 1.0), yaw=180); root(baby, f + 28, loc=(1.0, -12.9, 1.0), yaw=90)   # turns away inside
baby.key(f + 28, head=(0, 0, 0))
hide(baby, E("window") + 1, True)
WNL = V((1.0, -12.3, 1.78)); WNA = WNL + V((0.22, 0.975, 0)).normalized() * 5.6 + V((0, 0, 0.2))
shot("window", WNA, WNL, WNA + V((0, -0.1, 0)), WNL, lens0=85)
shot_lights("window", WNL, WNA, side=1, kmul=0.0, rmul=0.5, fmul=0.6, dist=1.4)
# v5c: the 70 deg key from outside blew out the plank wall above the window; the baby's key is now a small soft area light INSIDE the
# window reveal, 0.3 m in front of its face (the outer wall face is behind the light, so it stays unlit)
WINKEY = area("WinKey", (1.0, -12.42, 1.74), 0.22, 0.0, (0.88, 0.92, 1.0), look=(1.0, -12.72, 1.9))
lkey(WINKEY, 0, 0.0); lkey(WINKEY, S("window"), 1.8); lkey(WINKEY, E("window") + 1, 0.0)
face_fill("window", WNA, 60, up=0.3)
lkey(INTERIOR["H2"], f, 180)

# ---------------- 12 DOOR (1.2 s): the door of H2 opens; the baby steps out into the rain holding a loaf of bread
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("bread") + 40)
snap(baby, f, loc=(-0.85, -13.3, 0), yaw=180); rest(baby, f)
door("H2", f + 2, True, dur=7)
walk(baby, f + 10, E("door"), (-0.85, -13.3, 0), (-0.85, -11.4, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-72, 0, 0))
lkey(INTERIOR["H2"], f + 2, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((-0.25, -7.6, 1.35)), V((-1.0, -12.1, 0.95))
shot("door", DRA, DRL, DRA + V((0.0, -0.12, 0)), DRL, lens0=42)
shot_lights("door", V((-1.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)
key_light("door", V((-0.2, -9.6, 1.6)), V((-1.0, -12.0, 0.7)), 170, (1.0, 0.82, 0.6), o=FILL)

# ---------------- 13 RUN (1.3 s): the baby runs over the bridge through the rain, the bread held out in front
f = S("run")
snap(baby, f, loc=(3.5, -10.6, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.6, 0), (3.5, -5.6, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-72, 0, 0)); baby.key(E("run"), arms=(-72, 0, 0))
RNA, RNL = V((3.25, -3.9, 1.05)), V((3.5, -8.5, 0.8))
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -6.6, 0.7)), lens0=30)
shot_lights("run", V((3.5, -7.5, 0.7)), RNA, side=1, kmul=6.0, rmul=1.8, fmul=3.0, dist=1.8)
key_light("run", V((5.2, -6.2, 3.6)), V((3.5, -8.4, 0.3)), 1400, (0.78, 0.85, 1.0), o=FILL)
face_fill("run", RNA, 160, up=0.9)
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST)

# ---------------- 14 BREAD (2.3 s): the baby comes round the table end into frame (whole body), stops beside the chair, looks at him,
# tosses the bread: it lands and slides to a stop right in front of HIS hand; the baby hops onto the chair beside him
f = S("bread")
BB0, BB1, BB2 = V((-0.15, -1.7, 0)), V((-0.15, 0.92, 0)), V((0.78, 0.92, 0))   # v5c: rounds the table end 25 cm tighter (stays in the panning frame)
snap(baby, f, loc=BB0, yaw=180)
walk(baby, f, f + 16, BB0, BB1, period=8, amp=34, arms=False, bob=0.04)
root(baby, f + 18, loc=BB1, yaw=near(180, 90))
walk(baby, f + 18, f + 26, BB1, BB2, yaw=near(180, 90), period=8, amp=30, arms=False, bob=0.03)
_yh = near(90, yaw_to(BB2, HEAD_C)); _yb = near(_yh, yaw_to(BB2, BREAD_POS))
root(baby, f + 29, loc=BB2, yaw=_yh)
baby.key(f, arms=(-72, 0, 0)); baby.key(f + 26, arms=(-72, 0, 0), head=(0, 0, 0))
baby.key(f + 30, head=(-24, 0, 0)); baby.key(f + 38, head=(-22, 0, 4))      # looks at him (he doesn't look up)
root(baby, f + 38, loc=BB2, yaw=_yh); root(baby, f + 42, loc=BB2, yaw=_yb)
baby.key(f + 41, arms=(-80, 0, 0), head=(-10, 0, 0))
baby.key(f + 45, arms=(-125, 0, 0), head=(-16, 0, 0))
baby.key(f + 47, arms=(-140, 0, 0))
B_REL = f + 46
okey(B_SOCK, f + 24, loc=(0, -0.72, 1.12)); okey(B_SOCK, f + 27, loc=(-0.3, -0.72, 1.4))   # v5b: beside the chair the loaf lifts above the seat and in from the chair back
hide(BREAD_B, B_REL + 1, True); hide(BREAD_T, B_REL + 1, False)
_b0 = BB2 + V((0.3, -0.12, 1.08)); _land = BREAD_POS + V((-0.16, 0.03, 0)); _ap = (_b0 + _land) / 2 + V((0, 0, 0.35))
for k in range(0, 9):
    t = k / 8
    p = _b0 * (1 - t) ** 2 + _ap * 2 * t * (1 - t) + _land * t * t
    okey(BREAD_T, B_REL + 1 + k, loc=p, rot=(90 * t + 40 * (1 - t), 0, 90 + 160 * (1 - t)), scale=(1.55, 1.55, 1.55))
okey(BREAD_T, B_REL + 12, loc=BREAD_POS, rot=(90, 0, 90), scale=(1.15, 1.15, 1.15))
okey(BREAD_T, E("bread"), scale=(1.15, 1.15, 1.15)); okey(BREAD_T, E("bread") + 1, scale=(1, 1, 1)); okey(BREAD_T, S("eat") + 13, scale=(1, 1, 1))                    # slides to a stop in front of his hand
EVENTS.append((B_REL + 1, "throw", None)); EVENTS.append((B_REL + 9, "place", None))
burst(B_REL + 9, _land + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 50, arms=(-43, 0, 0), head=(-10, 0, 0))
_y0 = near(_yb, 90); _y1 = near(_y0, 0)
BABY_HOP = V((BABY_SEAT.x, BABY_SEAT.y, 0.5))           # v5: hops UP onto the chair step and stands there (legs never cross the table)
root(baby, f + 48, loc=BB2, yaw=_yb); root(baby, f + 52, loc=BB2, yaw=_y1)
stand_pose(baby, f + 52)
for k in range(0, 9, 2):
    t = k / 8
    p = BB2.lerp(BABY_HOP, t); p.z = BB2.z * (1 - t) + BABY_HOP.z * t + 4 * 0.35 * t * (1 - t)
    root(baby, f + 54 + k, loc=p, yaw=_y1)
baby.key(f + 54, leg_r=(-14, 0, 0), leg_l=(12, 0, 0), arms=(-43, 0, 0)); baby.key(f + 62, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(baby, E("bread"), loc=BABY_HOP, yaw=_y1)
baby.key(f + 64, head=(-14, 0, 20)); baby.key(E("bread"), head=(-16, 0, 26))
EVENTS.append((f + 62, "land", {"rig": "Baby"}))
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST); hero.key(E("bread"), head=(21, 0, 0), body=(0, 0, 0))
# v5c: the camera follows the baby round the table end, then pans right onto both (Herobrine was cut at the right edge at 92-95 %)
_BRK = [(f, (-0.2, -0.6, 0.95), 290), (f + 14, (0.3, 0.3, 0.95), 276), (f + 30, (2.0, 0.5, 0.95), 262)]   # (az swings 290 -> 262: the lens path stays clear of the lantern post at (-1, -3))
for _fk, _c, _az in _BRK:
    _a, _l = hfcam(_c, _az, 5.6, 24, dz=2.4); ck(_fk, _a, _l, 24)
BRA, BRL = hfcam(_BRK[-1][1], 262, 5.6, 24, dz=2.4)
ck(E("bread"), *push(BRA, BRL, 0.03), 24)
CAMS["bread"] = (BRA, BRL, 24); CAMS["bread_a"] = (hfcam(_BRK[0][1], 290, 5.6, 24, dz=2.4)) + (24,)
shot_lights("bread", V((1.12, 0.78, 0.9)), BRA, side=-1, kmul=2.2, rmul=1.0, subj2=HEAD_C, r2mul=0.7, dist=2.3)
key_light("bread", V((2.0, -1.2, 2.1)), V((1.2, 0.8, 0.9)), 110, (1.0, 0.8, 0.6), o=FILL)
face_fill("bread", BRA, 70)
lkey(TABLE_POOL, f, 12.0)

# ---------------- 15 LIFT (1.4 s): he slowly lifts his head: the bread in front of his hand; he turns to the baby; the brows soften
f = S("lift")
hide(RAIN2, f, True)
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST)
snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=6, arms=(-43, 0, 0), head=(-12, 0, 24))
hero.key(f + 6, head=(21, 0, 0))
hero.key(f + 18, head=(30, 0, -26))                                 # notices the bread in front of his hand
eyes(f + 16, 2.4)
hero.key(f + 26, head=(30, 0, -27))
hero.key(f + 38, head=(16, 0, -62))                                 # turns to the baby beside him
face(f + 30, "soft"); eyes(f + 32, 3.0); eyeglow(f + 32, 1.0)
hero.key(E("lift"), head=(15, 0, -63))
baby.key(f, head=(-12, 0, 24))
LFA, LFL = hfcam((2.6, 0.5, 1.45), 254, 2.16, 40, dz=1.0)        # v5c: same distance, framed higher: cake <= 27 %
shot("lift", LFA, LFL, *push(LFA, LFL, 0.03), lens0=40)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)
face_fill("lift", LFA, 40)

# ---------------- 16 EAT (1.9 s): he picks the bread up and takes a bite (crumbs, eating sound); looks at the baby: the gift paid off
f = S("eat")
hero.key(f, head=(15, 0, -63), arm_r=A_REST, body=B_REST)
hero.key(f + 4, head=(26, 0, -24))
arm_path(f + 4, f + 16, PICK_PATH, A_PICK, body_end=B_PICK, start=A_REST)
hide(BREAD_T, f + 13, True); hide(BREAD_H, 0, True); hide(BREAD_H, f + 13, False); hide(BREAD_BIT, 0, True)
EVENTS.append((f + 17, "pop_soft", None))
arm_path(f + 17, f + 24, [], A_EAT, start=A_PICK); hero.key(f + 24, head=(8, 0, -26))
for q, fq in enumerate((f + 26, f + 31, f + 36)):
    EVENTS.append((fq, "eat", None))
    burst(fq, V((2.48, 0.32, 1.48)), 5, CRUMB_MAT, spread=0.25, up=0.6, size=0.022, life=12, floor=1.0, seed=fq)
hide(BREAD_H, f + 37, True); hide(BREAD_BIT, f + 37, False)
okey(BREAD_BIT, 0, scale=(0.62, 1, 1))
face(f + 38, "smile"); eyes(f + 40, 2.2); eyeglow(f + 40, 0.8)
hero.key(f + 40, head=(10, 0, -58))                                 # ... smiles at the baby
arm_path(f + 44, E("eat"), [], A_PICK, start=A_EAT); hero.key(E("eat"), head=(10, 0, -60))
baby.key(f + 26, head=(-14, 0, 26)); baby.key(f + 42, head=(-18, -10, 28))
EAA, EAL = hfcam((2.55, 0.5, 1.38), 250, 3.0, 36, dz=1.25)
shot("eat", EAA, EAL, *push(EAA, EAL, 0.04), lens0=40)
shot_lights("eat", HEAD_C, EAA, side=-1, kmul=1.0, rmul=1.0, subj2=BABY_SEAT + V((0, 0, 1.0)), r2mul=0.5)
face_fill("eat", EAA, 45)

# ---------------- 17 BABYTILT (1.1 s): the baby looks up at him and tilts its big head; he smiles down at it
f = S("babytilt")
show_item(BREAD_BIT, f, E("babytilt")); hero.key(f, arm_r=A_PICK, head=(10, 0, -60))
hero.key(f + 12, arm_r=A_PICK); hide(BREAD_BIT, f + 14, True); hide(BREAD_T, f + 14, False)       # lays the rest of the loaf down
okey(BREAD_T, f + 14, loc=BREAD_POS, rot=(90, 0, 90), scale=(0.62, 1, 1))
arm_path(f + 14, E("babytilt"), [(-90, 30, -45), (-45, 45, -45), (-30, 30, -30)], A_REST, start=A_PICK)
baby.key(f, head=(-18, -10, 28)); baby.key(f + 10, head=(-20, -18, 30)); baby.key(E("babytilt"), head=(-20, -18, 30))
BTA, BTL = hfcam((2.3, 0.78, 1.45), 268, 2.8, 30, dz=1.2)
shot("babytilt", BTA, BTL, *push(BTA, BTL, 0.05), lens0=26)
shot_lights("babytilt", V((2.5, 0.8, 1.4)), BTA, side=1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.5)
face_fill("babytilt", BTA, 35)

# ---------------- 18 WATCH (1.2 s): the same H3 window: villager B opens his shutter again, sees the baby sitting with Herobrine, nods
f = S("watch")
hide(BREAD_BIT, f, True)
hide(vB, f, False); rest(vB, f); snap(vB, f, loc=(6.0, -12.86, 0), yaw=180)
shutter_open("H3_6", f + 2)
vB.key(f, head=(6, 0, -14)); vB.key(f + 8, head=(-4, 0, 14)); vB.key(f + 16, head=(-6, 0, 18))
vB.key(f + 20, head=(6, 0, 18)); vB.key(f + 24, head=(-4, 0, 18)); vB.key(f + 28, head=(4, 0, 16))   # nods
EVENTS.append((f + 22, "hmm", {"rig": "VillagerB"}))
shot("watch", SH1_A, SH1_L, SH1_A + V((-0.04, -0.16, 0)), SH1_L, lens0=80)
shot_lights("watch", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("watch", V((6.25, -9.9, 1.95)), SH1_L + V((0, -0.3, 0)), 150, (0.85, 0.9, 1.0))
hero.key(f, arm_r=A_REST)

# ---------------- 19 DOORS (1.2 s): H3's door opens and B steps out into the rain, looking up at the hill (3/4 from the east)
def door_step(r_, n, hn, p0, p1, d0, look_yaw, wd=4):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    okey(r_["arms"], f0 - 1, scale=(1, 1, 1)); okey(r_["arms"], f0, scale=(0.85, 1, 1)); okey(r_["arms"], E(n), scale=(0.85, 1, 1)); okey(r_["arms"], E(n) + 1, scale=(1, 1, 1))
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + wd, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (8.1, -12.9, 0), (8.1, -10.85, 0), 1, -24)
DSA, DSL = V((10.4, -8.2, 1.5)), V((8.1, -11.6, 1.15))
shot("doors", DSA, DSL, DSA + V((-0.06, -0.1, 0)), DSL, lens0=28)
shot_lights("doors", V((8.1, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)
cam_fill("doors", V((9.9, -8.9, 2.6)), 260)

# ---------------- 20 DOORSB (1.4 s): H4 (wider, from the north-west): the cat dashes out first and waits on the path; villager C follows
f = S("doorsB")
door_step(vC, "doorsB", "H4", (16.12, -13.8, 0), (16.12, -11.05, 0), 0, 30, wd=12)
hide(vB, f, True)
hide(cat, f, False)
CB0, CB1 = V((16.2, -12.42, 0.035)), V((17.4, -10.15, 0.035))      # east of the hinge (the open leaf is on the west)
CBA = V((16.2, -11.2, 0.035)); CBM = V((16.6, -10.0, 0.035))   # straight out of the doorway, then clear of the open leaf before it turns east (tail stays off the leaf)
snap(cat, f, loc=CB0, yaw=180); cat_pose(f, False)
root(cat, f + 4, loc=CB0, yaw=180)
quad_walk(cat, f + 4, f + 10, CB0, CBA, period=8, amp=34); quad_walk(cat, f + 10, f + 14, CBA, CBM, period=8, amp=34); quad_walk(cat, f + 16, f + 22, CBM, CB1, period=8, amp=34)   # turns on the spot at CBM (past the leaf tip)
root(cat, f + 22, loc=CB1); cat_pose(f + 22, False)
cat.key(f + 24, head=(0, 0, 0)); cat.key(f + 32, head=(-10, 0, 30))
EVENTS.append((f + 12, "meow", None))
DBA, DBL = V((18.9, -7.5, 1.9)), V((16.3, -11.6, 0.95))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.1, 0)), DBL, lens0=28)
shot_lights("doorsB", V((16.0, -11.0, 1.3)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)
cam_fill("doorsB", V((18.5, -8.2, 2.8)), 260)

# ---------------- 21 GOLEM (1.3 s): low and frontal: the iron golem steps out from between the houses, a poppy held up, turns to the hill
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 40)
GOA, GOB = V((3.5, -15.0, 0)), V((3.5, -11.0, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem") - 6, GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-78, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem") - 6, head=(6, 0, 0)); golem.key(E("golem"), head=(-12, 0, 0))   # looks up at the hill
for fs in range(f + 7, E("golem") - 6, 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.6, 0.6)), V((3.5, -11.5, 1.8))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=1.6, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 1500, (0.78, 0.85, 1.0))
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 600, (1.0, 0.72, 0.45), o=FILL)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 22 ARRIVE (1.7 s, medium from the south, high): the guests arrive: C hops onto the east chair, the cat leaps onto
# the table end, B walks up behind the baby, the golem stops at his left side; A is already sitting
f = S("arrive")
hide(vA, f, False); snap(vA, f, loc=guest_seat("W"), yaw=SEATS["W"][1]); sit_pose(vA, f, splay=6, head=(-4, 0, 8))
hide(vC, f, False); snap(vC, f, loc=guest_seat("E"), yaw=SEATS["E"][1]); sit_pose(vC, f, splay=6, head=(-4, 0, -10))
vC.key(f + 20, head=(-6, 0, -16))
EVENTS.append((f + 30, "hmm", {"rig": "VillagerC"}))
hide(cat, f, False)
CT0 = V((4.05, 2.55, 0.12))                         # v5c: from behind the chair row, it leaps over the empty chair onto the table end, already facing the lens
snap(cat, f, loc=CT0, yaw=0); cat_pose(f, False)
root(cat, f + 16, loc=CT0, yaw=0); root(cat, f + 20, loc=CT0, yaw=0)
for k in range(0, 11, 2):
    t = k / 10
    p = CT0.lerp(CAT_TABLE, t); p.z = CT0.z * (1 - t) + CAT_TABLE.z * t + 4 * 1.2 * t * (1 - t)   # v5c: high arc over the chair back
    root(cat, f + 22 + k, loc=p, yaw=0)
cat.key(f + 21, fl=(0, 0, 0), fr=(0, 0, 0), hl=(0, 0, 0), hr=(0, 0, 0)); cat.key(f + 25, fl=(-40, 0, 0), fr=(-40, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))
root(cat, f + 34, loc=CAT_TABLE, yaw=0)
cat_pose(f + 36, True)
root(cat, f + 45, loc=CAT_TABLE, yaw=0)
EVENTS.append((f + 32, "land", {"rig": "Cat"})); EVENTS.append((f + 38, "meow", None))
hide(vB, f, False)
BW0 = V((-0.4, 3.6, 0))
B_YAW = near(0, yaw_to(B_STAND, HEAD_C))
snap(vB, f, loc=BW0, yaw=near(0, yaw_to(BW0, B_STAND)))
walk(vB, f, f + 30, BW0, B_STAND, period=14, amp=26, arms=False)
root(vB, f + 36, loc=B_STAND, yaw=B_YAW)
hide(golem, f, False)
GW0 = V((6.6, 4.4, 0))
snap(golem, f, loc=GW0, yaw=near(180, yaw_to(GW0, GOLEM_SIDE)))
walk(golem, f, f + 36, GW0, GOLEM_SIDE, period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
root(golem, f + 44, loc=GOLEM_SIDE, yaw=near(yaw_of(golem), GOLEM_YAW))
rest(golem, f + 44, arm_r=(-22, 0, 4), head=(14, 0, 0))
for fs in range(f + 7, f + 36, 15):
    EVENTS.append((fs, "golem_step", None))
hide(baby, f, False); snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-43, 0, 0), head=(-6, 0, 30))
hide(BREAD_B, f, True)
baby.key(f + 20, head=(-6, 0, -30)); baby.key(E("arrive"), head=(-8, 0, -36))
snap(hero, f, loc=HERO_SEAT, yaw=0)
hero.key(f, head=(20, 0, -20), body=B_REST, arm_r=A_REST, arm_l=A_TL)
hero.key(E("arrive"), head=(18, 0, -16))
ARA, ARL = hfcam((3.2, 0.7, 1.0), 262, 6.6, 24, dz=2.6)        # v5c: wider: the cat (now on the east table end), B, the golem and the baby all inside the frame
shot("arrive", ARA, ARL, *push(ARA, ARL, 0.03), lens0=24)
shot_lights("arrive", V((3.0, 0.4, 1.4)), ARA, side=1, kmul=1.6, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=3.0)
key_light("arrive", V((3.2, -2.6, 3.6)), V((3.0, 0.8, 1.2)), 520, (1.0, 0.8, 0.6), o=FILL)
lkey(TABLE_POOL, f, 14.0)

# ---------------- 23 JOY (1.5 s, close-up): he lifts his head and looks from one guest to the other: brows up, then a soft smile
f = S("joy")
face(f, "sad"); face(f + 12, "soft"); face(f + 29, "smile")
eyes(f, 2.0); eyes(f + 14, 3.2); eyes(f + 36, 2.4); eyeglow(f + 14, 1.0); eyeglow(f + 36, 0.8)
hero.key(f, head=(18, 0, -16))
hero.key(f + 9, head=(-4, 0, 34))                                  # left: C, the cat, the golem
hero.key(f + 17, head=(-4, 0, 30))
hero.key(f + 26, head=(-6, 0, -32))                                # right: A, the baby, B
hero.key(f + 35, head=(-6, -5, 18))                                # back toward the lens: the smile reads
hero.key(E("joy"), head=(-6, -6, 20))
JYA, JYL = hfcam((3.0, 0.75, 1.80), 266, 1.65, 55, dz=0.6)      # v5c: frontal (the cat on the east table end sat in front of the 292 lens), 4 cm higher: no cake strip
shot("joy", JYA, JYL, *push(JYA, JYL, 0.06), lens0=62)
shot_lights("joy", HEAD_C, JYA, side=1, kmul=1.0, rmul=1.0)
face_fill("joy", JYA, 28)

# ---------------- 24 RELIGHT (1.9 s, frontal-high medium-wide): flint and steel again: the candle lights, the guests nod; the rain starts
# to fade right after the flame comes back
f = S("relight")
show_item(FLINT, f + 12, f + 35)                                   # v5c: the flint appears in his hand once it is up beside him (out of the lap it passed under the table edge)
face(f, "smile"); eyes(f, 2.4); eyeglow(f, 0.9)
hero.key(f, head=(-2, 0, 0), body=B_REST, arm_r=A_REST)
arm_path(f + 4, f + 22, STRIKE_PATH, A_STRIKE, body_end=B_STRIKE, start=A_REST)
hero.key(f + 18, body=B_REST)                                    # final: lean only in the last 4 frames of the reach (CI audit hit arm_r x table at f+10 with the lean spread over the path)
hero.key(f + 22, head=(14, 0, -2))
sparks(f + 22, STRIKE_TIP, n=16)
EVENTS.append((f + 22, "ignite", {"x": 3}))
candle(3, f + 24, True)
lkey(TABLE_POOL, f + 23, 14.0); lkey(TABLE_POOL, f + 30, 34.0)
hero.key(f + 28, arm_r=A_STRIKE, body=B_STRIKE)
arm_path(f + 30, f + 46, list(reversed(STRIKE_PATH)), A_REST, start=A_STRIKE)
hero.key(E("relight"), head=(-2, 0, 8))
for r_ in (vA, vC, vB):
    r_.key(f + 26, head=(-4, 0, 0)); r_.key(f + 32, head=(8, 0, 0)); r_.key(f + 38, head=(-2, 0, 0))
vA.key(f, head=(-6, 0, 10)); vC.key(f, head=(-6, 0, -10)); vB.key(f, head=(8, 0, 0))
EVENTS.append((f + 34, "hmm", {"rig": "VillagerA"}))
RLA, RLL = hfcam((3.1, 0.8, 1.5), 238, 3.7, 28, dz=1.6)          # v5c: further on his acting side: golem whole in the upper right, no cat/guest in the foreground
shot("relight", RLA, RLL, *push(RLA, RLL, 0.04), lens0=28)
shot_lights("relight", HEAD_C, RLA, side=1, kmul=0.9, rmul=1.0, subj2=B_STAND + V((0, 0, 1.6)), r2mul=0.5)
face_fill("relight", RLA, 90)
# U-C rain fade: starts after the flame (f+34), heavy layer first, ends ~1.5 s into the sky insert
RF0 = f + 34
rain_alpha(RF0, 0.42); rain_alpha(E("relight"), 0.25); rain_alpha(S("sky") + 18, 0.08); rain_alpha(S("sky") + 40, 0.0)
hide(RAIN2, RF0, True)
EVENTS.append((RF0, "rain_fade", {"end": S("sky") + 40}))
_sp_half = SPLASHES[::2]
for o in _sp_half:
    hide(o, E("relight"), True)
for o in SPLASHES:
    hide(o, S("sky") + 20, True)
for o in RAIN_OBJS:
    hide(o, S("sky") + 41, True)

# ---------------- 25 SKY (1.5 s, insert from the party's eye line): the overcast splits and the two halves slide apart; the moon
# emerges from behind the cloud edge; stars
f = S("sky")
hide(FLINT, f, True)
hide(moon_disc, f, False)
for o_, dx in ((CLOUD_W, -1.0), (CLOUD_E, 1.0)):
    okey(o_, f + 2, loc=(0, 0, 0)); okey(o_, f + 14, loc=(dx * 9, 0, 0)); okey(o_, E("sky"), loc=(dx * 58, 0, 0))
    okey(o_, S("moonlit") + 40, loc=(dx * 160, 0, 0)); okey(o_, S("poppy") + 10, loc=(dx * 220, 0, 0))
    hide(o_, S("poppy") + 11, True)
okey(CLOUD_PAT, 0, loc=(0, 0, 0)); okey(CLOUD_PAT, TOTAL - 1, loc=(60, 0, 0))
sky_key(f, clear=0.0, strength=1.55); sky_key(f + 30, clear=1.0, strength=1.55)   # v5c: brighter night sky (the insert graded at luma 36)
cloud_light(f, 0.6, (0.26, 0.28, 0.36)); cloud_light(f + 30, 0.85, (0.42, 0.46, 0.6))
moon_key(f, 0.35)
SKA = V((3.4, -0.9, 1.75)); SKL = SKA + (MOON_POS - SKA).normalized() * 10 + V((-0.6, 0, -1.6))
shot("sky", SKA, SKL, SKA, SKL + V((0, 0, 0.5)), lens0=24)
shot_lights("sky", HEAD_C, SKA, kmul=0.0, rmul=0.0, fmul=0.0)

# ---------------- 26 MOONLIT (1.5 s, frontal-high): everyone looks up; the cold moonlight sweeps over the faces, the table, the grass
f = S("moonlit")
moon_key(f, 0.35); moon_key(f + 22, 1.7)
cloud_light(f, 0.55, (0.36, 0.4, 0.52))
sky_key(f, strength=1.0); sky_key(f + 22, strength=1.25)
lkey(SKY_FILL, f, 160); lkey(SKY_FILL, f + 22, 300)
for r_, d in ((hero, 4), (vA, 2), (vB, 6), (vC, 3), (baby, 5), (golem, 8)):
    r_.key(f, head=(-6, 0, 0) if r_ is not golem else (6, 0, 0))
    r_.key(f + d + 10, head=(-34, 0, 0) if r_ is not golem else (-20, 0, 0))
    r_.key(E("moonlit"), head=(-36, 0, 0) if r_ is not golem else (-22, 0, 0))
vA.key(f + 12, head=(-30, 0, -40)); vA.key(E("moonlit"), head=(-32, 0, -42))      # A and C turn their heads south, toward the moon
vC.key(f + 13, head=(-30, 0, 40)); vC.key(E("moonlit"), head=(-32, 0, 42))
cat.key(f + 8, head=(-30, 0, 0))
face(f, "soft"); eyes(f, 2.6)
MLA, MLL = hfcam((3.0, 0.85, 1.4), 266, 4.0, 24, dz=1.2)
shot("moonlit", MLA, MLL, *push(MLA, MLL, 0.03), lens0=24)
shot_lights("moonlit", V((3.0, 0.6, 1.5)), MLA, side=1, kmul=0.7, rmul=1.0, dist=2.8)
face_fill("moonlit", MLA, 70)
lkey(TABLE_POOL, f, 32)

# ---------------- 27 POPPY (2.1 s, from his LEFT front): the golem at his side offers the poppy at his chest height; he turns toward it
# (toward the lens), takes it in his left hand, looks at it and smiles
f = S("poppy")
lkey(SKY_FILL, f, 300)
face(f, "soft")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-6, 0, 0))
vA.key(f, head=(-6, 0, 12)); vC.key(f, head=(-6, 0, -12))
baby.key(f, head=(-10, 0, 20)); baby.key(f + 30, head=(-16, 0, 34))
hero.key(f, head=(-6, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
snap(golem, f, loc=GOLEM_SIDE, yaw=GOLEM_YAW)
golem.key(f, arm_r=(-22, 0, 4), head=(14, 0, 0), body=(0, 0, 0))
golem.key(f + 4, arm_r=G_PATH[0]); golem.key(f + 10, arm_r=G_PATH[1]); golem.key(f + 16, arm_r=G_GIVE, head=(22, 0, 0))
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(60, 0, 0))
hero.key(f + 10, head=(-6, 0, 0))
hero.key(f + 18, head=(-6, 0, 50), body=(0, 0, 0))                # turns to his left: to the golem, toward the lens
hero.key(f + 18, arm_l=A_TL)
hero.key(f + 23, arm_l=(-10, -50, 0)); hero.key(f + 28, arm_l=(10, -90, -2)); hero.key(f + 32, arm_l=L_TAKE)
hide(POPPY_H, 0, True); hide(POPPY_H, f + 33, False); hide(POPPY_G, f + 33, True)
EVENTS.append((f + 33, "pop_soft", None))
hero.key(f + 36, arm_l=L_TAKE, head=(-4, 0, 46))
hero.key(f + 42, arm_l=L_HOLD, head=(10, 0, 30))                   # holds it up in front of him, looks at it
golem.key(f + 36, arm_r=G_GIVE); golem.key(f + 40, arm_r=G_PATH[1]); golem.key(f + 46, arm_r=G_PATH[0]); golem.key(f + 52, arm_r=(-22, 0, 4), head=(16, 0, 0))
face(f + 44, "smile"); eyes(f + 44, 2.2); eyeglow(f + 44, 0.8)
hero.key(f + 50, arm_l=L_HOLD, head=(12, 0, 28))
arm_path(f + 50, f + 58, L_PLACE_PATH[2:], L_PLACE, arm="arm_l", start=L_HOLD)   # lays it on the table in front of him
hide(POPPY_H, f + 58, True); hide(POPPY_T, f + 58, False)
okey(POPPY_T, f + 58, loc=V((3.6, 0.24, 1.012)), rot=(90, 0, 120))
EVENTS.append((f + 58, "place", None))
hero.key(E("poppy"), head=(8, 0, 16))
PPA, PPL = hfcam((3.8, 1.2, 1.65), 268, 4.0, 24, dz=2.4)   # v5b: 286/4.8/3.2 put villager C's head as a big block in the lower right       # from the east, high over villager C: he turns TOWARD the lens to take it
shot("poppy", PPA, PPL, *push(PPA, PPL, 0.05), lens0=24)
shot_lights("poppy", V((3.6, 0.9, 1.7)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=GOLEM_SIDE + V((0, 0, 2.2)), r2mul=0.7, dist=2.6)
face_fill("poppy", PPA, 55)

# ---------------- 28 FIREWORK (1.9 s, close on his right hand): rocket in hand, he sets it on the table (it stands and fizzes for 9 frames),
# it launches; the camera tilts up to a low coloured burst over the party
f = S("firework")
hide(CLOUD_PAT, 0, False); hide(CLOUD_PAT, f, True); hide(CLOUD_PAT, S("sing"), False)   # v5c: no flat cloud slabs in the tilt-up
root(cat, S("firework"), loc=CAT_TABLE, yaw=0); root(cat, TOTAL - 1, loc=CAT_TABLE, yaw=0)   # v5b: from here on it faces the lens (in profile its head sat on the rocket and it lay across the sing2 frame)
show_item(ROCKET_H, f, f + 16)
hero.key(f, arm_r=(-45, 45, -45), head=(12, 0, -14), body=B_REST)
arm_path(f, f + 18, list(reversed(L_PLACE_PATH)), A_TL, arm="arm_l", start=L_PLACE)
arm_path(f, f + 14, [(-90, 30, -45)], A_PICK, body_end=B_PICK, start=(-45, 45, -45))
hero.key(f + 6, head=(22, 0, -22)); hero.key(f + 14, head=(24, 0, -24))     # sets it down on the table
EVENTS.append((f + 16, "place", None))
arm_path(f + 17, f + 36, [(-90, 30, -45), (-45, 45, -45), (-30, 30, -30)], A_REST, start=A_PICK)
hero.key(f + 28, head=(4, 0, -10)); hero.key(f + 38, head=(-30, 0, -4))
firework(f + 26, ROCKET_POS + V((0, 0, 0.18)), (2.6, -0.4, 8.5), f + 44, radius=4.5, f_place=f + 17)
for r_ in (vA, vB, vC):
    r_.key(f + 28, head=(-8, 0, 0)); r_.key(f + 40, head=(-38, 0, 0))
baby.key(f + 30, head=(-38, 0, 0)); cat.key(f + 32, head=(-30, 0, 0)); golem.key(f + 28, head=(-22, 0, 0))
FWA0, FWL0 = hfcam((2.6, 0.4, 1.35), 268, 3.2, 32, dz=1.4)
FWA1, FWL1 = V((2.8, -3.2, 2.0)), V((2.75, 0.4, 3.9))
ck(f, FWA0, FWL0, 32); ck(f + 27, FWA0 + V((0.0, -0.03, 0.0)), FWL0, 32)
ck(f + 42, FWA1, FWL1, 20); ck(E("firework"), FWA1 + V((0, -0.03, 0)), FWL1, 20)
CAMS["firework"] = (FWA0, FWL0, 32); CAMS["firework_b"] = (FWA1, FWL1, 20)
for _q in range(f + 27, E("firework") + 1):
    SHUTTER[_q] = 0.03
shot_lights("firework", V((2.6, 0.4, 1.5)), FWA0, side=1, kmul=1.0, rmul=0.8, dist=2.2)
face_fill("firework", FWA0, 40)

# ---------------- 29-32 SING (U-B, 10 s): Happy Birthday on note blocks; every guest bobs on the beat (keyed from the same note grid as
# the audio); the cat and the golem sway once per bar. 3/4 at 150 bpm: 12 frames per beat.
BEAT = 12
SONG0 = S("sing") + 6
_SONG = [("G4", .75, 1), ("G4", .25, 0), ("A4", 1, 1), ("G4", 1, 0), ("C5", 1, 0), ("B4", 2, 1),
         ("G4", .75, 1), ("G4", .25, 0), ("A4", 1, 1), ("G4", 1, 0), ("D5", 1, 0), ("C5", 2, 1),
         ("G4", .75, 1), ("G4", .25, 0), ("G5", 1, 1), ("E5", 1, 0), ("C5", 1, 0), ("B4", 1, 1), ("A4", 1, 0),
         ("F5", .75, 0), ("F5", .25, 0), ("E5", 1, 1), ("C5", 1, 0), ("D5", 1, 0), ("C5", 3, 1)]
NOTES = []
_b = 0.0
for i_, (nt, d_, down) in enumerate(_SONG):
    fn = SONG0 + int(round(_b * BEAT))
    NOTES.append((fn, nt, d_, down))
    EVENTS.append((fn, "note", {"n": nt, "d": d_ * BEAT / 30.0, "i": i_, "down": down}))
    _b += d_
SONG_END = SONG0 + int(round(_b * BEAT))            # last note ends here
LAST_NOTE = NOTES[-1][0]
SINGERS = [(vA, guest_seat("W"), SEATS["W"][1], (-6, 0, 12)), (vC, guest_seat("E"), SEATS["E"][1], (-6, 0, -12)),
           (vB, B_STAND, B_YAW, (8, 0, 0)), (baby, BABY_SEAT, 0, (-10, 0, -30))]
f = S("sing")
eyes(f, 2.4); eyeglow(f, 0.8); face(f, "soft")
hero.key(f, head=(-4, 0, 0), arm_r=A_REST, arm_l=A_TL, body=B_REST)
for k_, (r_, base, yw, hd) in enumerate(SINGERS):
    snap(r_, f, loc=base, yaw=yw)
    r_.key(f, head=hd)
for i_, (fn, nt, d_, down) in enumerate(NOTES):
    for k_, (r_, base, yw, hd) in enumerate(SINGERS):
        if fn + 5 > SONG_END + 2:
            break
        tilt = 7 if (i_ // 3 + k_) % 2 else -7
        if r_ is vB:
            amp = 0.045 if down else 0.025
            root(r_, fn, loc=base + V((0, 0, amp)), yaw=yw); root(r_, fn + 5, loc=base, yaw=yw)
        else:
            r_.key(fn, arms=(-49 if down else -47, 0, 0)); r_.key(fn + 5, arms=(-43, 0, 0))
        r_.key(fn, head=(hd[0] - 7, tilt, hd[2]))
        r_.key(fn + 5, head=(hd[0] + 2, tilt * 0.5, hd[2]))
        if i_ % 3 == 0:
            EVENTS.append((fn + 1, "hum", {"rig": r_.name, "n": nt, "k": k_}))
BAR = 3 * BEAT
for q in range(0, 9):
    fb = SONG0 + q * BAR
    golem.key(fb, body=(0, 4 if q % 2 else -4, 0), head=(12, 0, 0)); cat.key(fb, head=(0, 12 if q % 2 else -12, 0))
hero.key(SONG0 + 2 * BAR, head=(-4, 0, 30)); hero.key(SONG0 + 4 * BAR, head=(-4, 0, -32))
SGA, SGL = hfcam((3.0, 1.0, 1.35), 264, 4.5, 24, dz=1.5)
shot("sing", SGA, SGL, *push(SGA, SGL, 0.03), lens0=24)
shot_lights("sing", V((3.0, 0.9, 1.5)), SGA, side=1, kmul=0.8, rmul=1.0, dist=2.8)
face_fill("sing", SGA, 80)
f = S("sing2")
S2A, S2L = hfcam((2.4, 1.1, 1.45), 262, 4.0, 28, dz=2.6)          # v5c: higher; cat now on the east end (was low foreground); Herobrine at ~73 %, not cut
shot("sing2", S2A, S2L, *push(S2A, S2L, 0.03), lens0=28)
shot_lights("sing2", V((2.0, 1.2, 1.4)), S2A, side=1, kmul=0.9, rmul=1.0)
face_fill("sing2", S2A, 55)
f = S("singcu")
face(f, "soft"); face(f + 24, "smile"); eyes(f, 2.4); eyes(f + 30, 2.0); eyeglow(f + 30, 0.7)
hero.key(f, head=(-4, 0, -28)); hero.key(f + 16, head=(-2, -6, 4)); hero.key(f + 40, head=(2, 6, 0)); hero.key(E("singcu"), head=(4, 6, 0))
SCA, SCL = hfcam((3.0, 0.75, 1.77), 270, 1.6, 55, dz=0.75)      # v5c: frontal (cat now on the east end), 5 cm higher: no cake strip
shot("singcu", SCA, SCL, *push(SCA, SCL, 0.06), lens0=62)
shot_lights("singcu", HEAD_C, SCA, side=1, kmul=1.0, rmul=1.0)
face_fill("singcu", SCA, 26)

# ---------------- 33 FINAL (5.2 s, rock steady): the last note: he leans in and BLOWS the candle out (a wish), smoke curls up; everyone
# cheers; 4 s hold on the whole party under the moon (loops into the hook: he lights it again)
f = S("final")
face(f, "smile"); eyes(f, 2.2); eyeglow(f, 0.8)
hero.key(f, head=(4, 0, 0), body=B_REST)
hero.key(LAST_NOTE + 8, head=(14, 0, 0), body=(9, 0, 0))            # leans in over the cake
BLOW = LAST_NOTE + 20
for q in range(6):
    o = sprite("Breath", SMOKE_MATS[q % 4], 0.07)
    p0 = V((3.0, 0.40, 1.47)) + V((random.uniform(-0.03, 0.03), 0, random.uniform(-0.02, 0.02)))
    sprite_path(o, [(BLOW - 6 + q - 1, p0, 0.0), (BLOW - 6 + q, p0, 0.6), (BLOW - 6 + q + 6, V((3.0, 0.06, WICK_Z + 0.04)), 0.9), (BLOW - 6 + q + 9, V((3.0, -0.08, WICK_Z + 0.08)), 0.0)])
EVENTS.append((BLOW - 6, "blow", None))
candle(3, BLOW, False, snd="extinguish"); smoke(BLOW, WICK + V((0, 0, 0.06)), n=7, size=0.18)
lkey(TABLE_POOL, BLOW - 1, 32.0); lkey(TABLE_POOL, BLOW + 1, 12.0)
hero.key(BLOW + 10, head=(-2, 0, 0), body=B_REST)
for r_, base, yw, hd in SINGERS:
    if r_ is vB:
        root(r_, BLOW + 4, loc=base, yaw=yw)
        root(r_, BLOW + 9, loc=base + V((0, 0, 0.07)), yaw=yw); root(r_, BLOW + 15, loc=base, yaw=yw)   # cheer hop
        root(r_, BLOW + 21, loc=base + V((0, 0, 0.05)), yaw=yw); root(r_, BLOW + 27, loc=base, yaw=yw)
    else:
        pass
    r_.key(BLOW + 9, head=(hd[0] - 12, 0, hd[2])); r_.key(BLOW + 40, head=hd)
baby.key(BLOW + 6, head=(-10, 0, -30)); baby.key(BLOW + 12, head=(-24, 8, -34)); baby.key(BLOW + 30, head=(-20, -8, -30))
golem.key(BLOW + 10, arm_r=(-20, 0, 4), arm_l=(0, 0, 0), head=(12, 0, 0)); golem.key(BLOW + 16, head=(-6, 0, 0)); golem.key(BLOW + 24, head=(16, 0, 0)); golem.key(BLOW + 32, head=(-4, 0, 0)); golem.key(BLOW + 42, head=(12, 0, 0))   # v5c: the golem cheers with two big nods (its raised arm swept through the empty chair, villager C and the cat's tail)
EVENTS.append((BLOW + 8, "cheer", None))
shot("final", SGA, SGL, *push(SGA, SGL, 0.02), lens0=24)
shot_lights("final", V((3.0, 0.9, 1.5)), SGA, side=1, kmul=0.8, rmul=1.0, dist=2.8)
face_fill("final", SGA, 80)
lkey(TABLE_POOL, f, 32)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))

# ================================================================== rain: drop streaks near any camera (they read as big white bars)
CAM_PTS = []
for n_, (a_, la_, l_) in CAMS.items():
    CAM_PTS.append(V(a_))
for (f_, a_, la_, l_) in CK_LOG:                 # v5: every camera key (moves included), not only shot starts
    CAM_PTS.append(V(a_))
SHUTTER.update(SHUTTER_FR)
for fc in cam.animation_data.action.fcurves:
    pass
def _near_cam(x, y, r=1.6):
    return any((x - c.x) ** 2 + (y - c.y) ** 2 < r * r for c in CAM_PTS)
for o, (Vv, F) in zip(RAIN_OBJS, list(RAIN_DATA.values())):
    keepF = [fc for fc in F if not _near_cam(Vv[fc[0]][0], Vv[fc[0]][1])]
    used = sorted({i for fc in keepF for i in fc}); remap = {old: k for k, old in enumerate(used)}
    me = bpy.data.meshes.new("RainF"); me.from_pydata([Vv[i] for i in used], [], [[remap[i] for i in fc] for fc in keepF]); me.update()
    me.materials.append(RAIN_MAT); o.data = me
for o, (sx_, sy_) in zip(SPLASHES, SPLASH_XY):
    if _near_cam(sx_, sy_, 0.9):
        o.hide_render = True; o.hide_viewport = True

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
overlap_heads([hero, baby, vA, vB, vC, trader, golem])

# ================================================================== post: holds at cuts, interpolation, flicker, sprites
def _cyclic(a):
    return any(fc.modifiers for fc in a.fcurves)
CYC_ACTIONS = set()
for o in RAIN_OBJS + SPLASHES:
    if o.animation_data and o.animation_data.action:
        CYC_ACTIONS.add(o.animation_data.action.name)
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
        if ob.name.startswith(("Star", "Trail", "RocketFly")) and fc.data_path in ("location",):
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
for lt in [KEY, RIM, FILL, RIM2]:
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
# candle + lantern flicker (noise on energy), flame sprite flicker
for x in CAKE_X:
    lt = CAKES[x]["light"]
    if lt.data.animation_data and lt.data.animation_data.action:
        for fc in lt.data.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    fl = CAKES[x]["flame"]
    fl.scale = (1, 1, 1); fl.keyframe_insert("scale", frame=0)
    for fc in fl.animation_data.action.fcurves:
        nm = fc.modifiers.new("NOISE"); nm.scale = 2.0; nm.strength = 0.18; nm.phase = random.uniform(0, 80)
for lt in LANT_LIGHTS:
    lt.data.keyframe_insert("energy", frame=0)
    fc = lt.data.animation_data.action.fcurves[0]
    nm = fc.modifiers.new("NOISE"); nm.scale = 4.0; nm.strength = lt.data.energy * 0.12; nm.phase = random.uniform(0, 50)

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
for o in CLOCKS:
    face_cam(o, [(S("clock"), E("clock"))])
face_cam(POPPY_G, [(S("golem"), E("golem")), (S("poppy"), E("poppy"))])
face_cam(POPPY_H, [(S("poppy"), E("final"))])
face_cam(POTION, [(S("vanish"), E("vanish"))]); face_cam(POTION_L, [(S("vanish"), E("vanish"))])
face_cam(BREAD_B, [(S("door"), E("bread"))])
face_cam(FLINT, [(S("hook"), E("hook")), (S("relight"), E("relight"))])
face_cam(BREAD_T, [(S("lift"), E("eat"))])
face_cam(BREAD_H, [(S("eat"), E("eat"))]); face_cam(BREAD_BIT, [(S("eat"), E("babytilt"))])
face_cam(ROCKET_H, [(S("firework"), E("firework"))])

for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        f = int(round(k.co.x))
        if f + 1 in CUTS:
            k.interpolation = "CONSTANT"
        elif INTERP.get(f) == "BEZIER":
            k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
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

os.makedirs("frames", exist_ok=True)
if START == 0:
    print("EVENTS_JSON " + json.dumps(sorted(EVENTS, key=lambda e: e[0])))
    print("NUMBERS TOTAL", TOTAL, "CUTS", CUTS)

# ================================================================== clip audit (PREVIEW=3)
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = [hero, baby, vA, vB, vC, trader, golem, llama1, llama2, cat]
    groups = {r.name: [p[0] for p in r.parts.values()] for r in rigs}
    for k_, v_ in ATTACHED.items():
        groups[k_] += v_
    def tree(ob, shrink):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])
    props = [furniture, lanterns] + [d[k] for d in CAKES.values() for k in ("full", "off", "on")] + \
            [c for h in DOOR_OB.values() for c in h.children] + [c for h in SHUT.values() for c in h.children] + [BREAD_T, ROCKET_F]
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
mc.setup_render(preview=False, samples=32)          # final: 32 spp adaptive + OIDN (same as the posted golem final)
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
if MODE in ("2", "4"):
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hb_frames.json" if MODE == "2" else "hb_stills.json")))
    span_ = max(1, END - START + 1); n_ = max(1, round(TOTAL / span_)); c_ = round(START / span_)
    for i_, f in enumerate(want):
        if (i_ % n_) == c_ if MODE == "2" else START <= f <= END:     # mode 2: frames dealt round-robin to all runners
            sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
elif MODE == "0":
    # FINAL: interleaved chunks (chunk k renders frames k, k+n, ...) so every runner gets the same mix of heavy/light shots
    n_, k_ = 1, 0
    for nn_ in range(1, 400):                       # recover (chunks, chunk index) from the workflow's S/E split: S = C*T//N + 1, E = (C+1)*T//N
        kk_ = [c for c in range(nn_) if c * TOTAL // nn_ == START and (c + 1) * TOTAL // nn_ == END + 1]
        if kk_ and abs((END - START + 1) - TOTAL / nn_) < 1.01:
            n_, k_ = nn_, kk_[0]; break
    print("FINAL_INTERLEAVE", n_, k_)
    os.makedirs("frames", exist_ok=True)
    for f in (range(k_, TOTAL, n_) if n_ > 1 else range(START, min(END, TOTAL - 1) + 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
