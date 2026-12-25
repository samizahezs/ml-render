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

SHOT_LIST = [("hook", 75), ("wide", 66), ("shut1", 45), ("shut2", 45), ("clock", 96), ("trader", 72), ("hope", 36), ("vanish", 84),
             ("sad", 60), ("snuff", 84), ("door", 42), ("run", 45), ("bread", 96), ("lift", 66), ("babytilt", 45),
             ("doors", 40), ("doorsB", 54), ("golem", 42), ("sit", 96), ("relight", 78), ("clear", 72), ("poppy", 90),
             ("firework", 78), ("final", 120)]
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
CLEAR_SHOTS = ("poppy", "firework", "final")
SET_OF = {n: ("C" if n in CLEAR_SHOTS else "R") for n, _ in SHOT_LIST}
for n in ("shut1", "shut2", "door", "doors", "doorsB", "golem"):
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
for i in range(-9, 17):                      # village street along the houses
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
house("H1", -8, -4, -6, [-5, -7])
house("H2", -2, 2, 0, [-1, 1])
house("H3", 5, 9, 7, [6, 8])
house("H4", 11, 15, 13, [12, 14])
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
         (-12, -17, 7, "spruce"), (-3, -20, 7, "spruce"), (10, -19, 7, "spruce"), (18, -15, 7, "spruce"), (-15, -26, 7, "spruce"),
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
CAKE_S = 0.6                           # v4: the user reads a true-scale cake as BIG: 0.6 scale, top at z 1.30 (seated chin 1.44)
CHAIRS = {"N2": ((2, 1), "-Y"), "N3": ((3, 1), "-Y"), "N4": ((4, 1), "-Y"),      # baby, Herobrine, cat
          "W": ((1, 0), "+X"), "E": ((5, 0), "-X"), "S2": ((4, -1), "+Y")}       # villagers A, C, B (v4: B moved to the south-EAST chair, out of the strike-side cameras)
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
VLANT = [(-3, -11), (10, -11), (7, -18), (16, -11), (1, -11)]   # (3,-11) moved to (1,-11): it stood dead centre of the golem shot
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
    c1 = MB(f"Candle{x}"); c1.add(cell, candle_elems(M_CANDLE), scale=CAKE_S); d["off"] = c1.build()
    c2 = MB(f"CandleLit{x}"); c2.add(cell, candle_elems(M_CANDLE_LIT), scale=CAKE_S); d["on"] = c2.build()
    fl = sprite(f"Flame{x}", FLAME_MAT, 0.16 * CAKE_S)
    fl.location = (x, 0, 1.0 + (15.5 / 16 + 0.05) * CAKE_S)
    d["flame"] = fl
    lt = mc.point_light((x, 0.0, 1.0 + 1.08 * CAKE_S), energy=0, color=mc.srgb((1.0, 0.62, 0.28)), name=f"CandleL{x}", size=0.05)
    d["light"] = lt
    d["tip"] = V((x, 0, 1.0 + 15 / 16 * CAKE_S))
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

# ---- window shutters: spruce trapdoors hinged on the window's west edge; open = folded flat on the wall
SHUT = {}
for wname, (wx, wy) in WINDOWS.items():
    hinge = link(bpy.data.objects.new("Shutter_" + wname, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (wx - 0.5, wy + 0.5 + 3 / 16, 1.0)
    msh = MB("ShutterMesh_" + wname)
    msh.add((0.5, -0.5, 0), [((0, 0, 0), (16, 16, 3), {"north": (M_SPRUCETD_SH, (0, 0, 16, 16)), "south": (M_SPRUCETD_SH, (0, 0, 16, 16)),
                                                        "east": (M_SPRUCETD_SH, (0, 0, 3, 16)), "west": (M_SPRUCETD_SH, (0, 0, 3, 16)),
                                                        "up": (M_SPRUCETD_SH, (0, 0, 16, 3)), "down": (M_SPRUCETD_SH, (0, 0, 16, 3))})])
    sm = msh.build(); sm.parent = hinge
    SHUT[wname] = hinge
    okey(hinge, 0, rot=(0, 0, 178))           # open: swung round flat against the wall west of the window
def shutter(wname, f, dur=7):
    o = SHUT[wname]
    okey(o, f, rot=(0, 0, 178)); okey(o, f + 3, rot=(0, 0, 150)); okey(o, f + dur, rot=(0, 0, 0))
    EVENTS.append((f + dur, "trapdoor_close", {"name": wname}))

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
WIN_GLOW = flat_mat("WinGlow", (1.0, 0.7, 0.38), emission=1.6)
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
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSMMSSS", 15: "SSSSSSSS"}),
    # smile: default brows, small closed U smile (corners on row 14, centre on row 15)
    "smile": _px_edits({14: "SSMSSMSS", 15: "SSSMMSSS"}),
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
B_SOCK = socket(baby, "arms", "BabyArms", (0, -3.2, -4.0), (0, 0, 0))
BREAD_B = item_obj("BreadBaby", "item/bread.png", 0.026); BREAD_B.parent = B_SOCK
BREAD_T = item_obj("BreadTable", "item/bread.png", 0.022)                          # the bread laid on the table
T_SOCK = socket(trader, "arms", "TraderArms", (2.0, -3.2, -3.0), (0, 0, 0))   # v4b: in front of the crossed-arm bar (arms-local, below the pivot); (0,-6.5,1) put it behind the nose / inside the head
POTION = item_obj("Potion", "item/potion.png", 0.027, grip=(7.5, 9.0)); POTION.parent = T_SOCK
POTION_L = item_obj("PotionLiquid", "item/potion_overlay.png", 0.027, grip=(7.5, 9.0), tint=(0.50, 0.53, 0.70)); POTION_L.parent = T_SOCK
# v4: classic grey-blue invisibility liquid (reads as a potion, not water); bottle and liquid share one grip so they line up
POTION_L.location = (0, -0.003, 0)
_pm = POTION_L.data.materials[0]; _pb = _pm.node_tree.nodes["Principled BSDF"]          # v4: the liquid glows faintly (potion glint): reads at night
_pl = [l for l in _pm.node_tree.links if l.to_socket == _pb.inputs["Base Color"]]
if _pl:
    _pm.node_tree.links.new(_pl[0].from_socket, _pb.inputs["Emission Color"])
_pb.inputs["Emission Strength"].default_value = 1.4
G_SOCK = socket(golem, "arm_r", "GolemHand", (0, -3.6, -27.0), (0, 0, 0))
POPPY_G = item_obj("PoppyGolem", "block/poppy.png", 0.034, grip=(7.5, 14.0)); POPPY_G.parent = G_SOCK
CANDLE_ITEM = item_obj("CandleItem", "item/white_candle.png", 0.02)
ATTACHED["Herobrine"] = [FLINT, ROCKET_H, POPPY_H] + CLOCKS
ATTACHED["Baby"] = [BREAD_B]
ATTACHED["Trader"] = [POTION, POTION_L]
ATTACHED["Golem"] = [POPPY_G]
ALL_ITEMS = [FLINT, ROCKET_H, POPPY_H, BREAD_B, BREAD_T, POTION, POTION_L, POPPY_G, CANDLE_ITEM] + CLOCKS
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
SEATS = {"W": (V((1.2, 0.0, _VZ)), 90), "E": (V((4.8, 0.0, _VZ)), 270), "S2": (V((3.88, -0.8, _VZ)), 180)}
def guest_seat(k):
    return SEATS[k][0]
BABY_SEAT = V((2.0, 0.72, SEAT_Z + 0.0625 + 0.03 - 0.375 + 0.13))  # v3b: robe hem on the seat  # baby sits on chair (2,1) beside him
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
r_clear = _ramp((0.16, 0.22, 0.42), (0.02, 0.04, 0.13))
CLEAR = wn.new("ShaderNodeValue"); CLEAR.outputs[0].default_value = 0.0
skymix = wn.new("ShaderNodeMixRGB"); wl.new(CLEAR.outputs[0], skymix.inputs[0])
wl.new(r_rain.outputs[0], skymix.inputs[1]); wl.new(r_clear.outputs[0], skymix.inputs[2])
# stars: high-frequency noise thresholded, only above the horizon, faded in with CLEAR
nz = wn.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 240.0; nz.inputs["Detail"].default_value = 0.0
wl.new(tcw.outputs["Generated"], nz.inputs["Vector"])
sr = wn.new("ShaderNodeValToRGB"); sr.color_ramp.interpolation = "CONSTANT"
sr.color_ramp.elements[0].position = 0.0; sr.color_ramp.elements[0].color = (0, 0, 0, 1)
sr.color_ramp.elements[1].position = 0.762; sr.color_ramp.elements[1].color = (2.2, 2.2, 2.4, 1)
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

MOON = mc.sun(rot=(62, 0, 215), energy=0.55, color=(0.62, 0.72, 1.0), name="Moon")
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
_md = V((math.sin(R(215)) * -1, math.cos(R(215)) * -1, 0)).normalized()
moon_disc = sprite("MoonDisc", MOON_MAT, 26.0)       # (the full_moon tile is mostly black border: the disc is ~1/4 of it)
moon_disc.location = V((3.8, -4.3, 0.85)) + V((0.16, 1.0, 1.05)).normalized() * 88    # (inside the 100 m camera clip; z ~62, above the clouds)   # v4: in the clear shot's sky (north, high), above the cloud layer

# flat Minecraft cloud layer: during rain it covers everything (COVER=1); the halves slide apart when the sky clears
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cn_ = CLOUD.node_tree.nodes; cl_ = CLOUD.node_tree.links
cb = cn_["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.3, 0.32, 0.38)), 1)
cb.inputs["Emission Color"].default_value = (*mc.srgb((0.42, 0.45, 0.55)), 1); cb.inputs["Emission Strength"].default_value = 0.16
ct = cn_.new("ShaderNodeTexImage"); ct.image = mc._img("environment/clouds.png"); ct.interpolation = "Closest"
ctc = cn_.new("ShaderNodeTexCoord"); cmp_ = cn_.new("ShaderNodeMapping"); cmp_.inputs["Scale"].default_value = (0.2, 0.2, 1)
cl_.new(ctc.outputs["UV"], cmp_.inputs[0]); cl_.new(cmp_.outputs[0], ct.inputs[0])
COVER = cn_.new("ShaderNodeValue"); COVER.outputs[0].default_value = 1.0
# v4: the overcast BREAKS UP cell by cell (one random value per 12 m cloud cell, like MC cloud blocks): a cell of the overcast stays
# while its random value < COVER, so as COVER falls 1 -> 0 the grey sheet crumbles into the blocky clouds.png pattern
_cell = cn_.new("ShaderNodeVectorMath"); _cell.operation = "MULTIPLY"; _cell.inputs[1].default_value = (256.0, 256.0, 1.0)
cl_.new(cmp_.outputs[0], _cell.inputs[0])
_flr = cn_.new("ShaderNodeVectorMath"); _flr.operation = "FLOOR"; cl_.new(_cell.outputs[0], _flr.inputs[0])
_wn = cn_.new("ShaderNodeTexWhiteNoise"); _wn.noise_dimensions = "3D"; cl_.new(_flr.outputs[0], _wn.inputs["Vector"])
_lt = cn_.new("ShaderNodeMath"); _lt.operation = "LESS_THAN"; cl_.new(_wn.outputs["Value"], _lt.inputs[0]); cl_.new(COVER.outputs[0], _lt.inputs[1])
BREAK = cn_.new("ShaderNodeValue"); BREAK.outputs[0].default_value = 0.0          # later: the cloud blocks themselves thin out
_gt2 = cn_.new("ShaderNodeMath"); _gt2.operation = "GREATER_THAN"; cl_.new(_wn.outputs["Value"], _gt2.inputs[0]); cl_.new(BREAK.outputs[0], _gt2.inputs[1])
_tb2 = cn_.new("ShaderNodeRGBToBW"); cl_.new(ct.outputs["Color"], _tb2.inputs[0])
_tk = cn_.new("ShaderNodeMath"); _tk.operation = "MULTIPLY"; cl_.new(_tb2.outputs[0], _tk.inputs[0]); cl_.new(_gt2.outputs[0], _tk.inputs[1])
cmax = cn_.new("ShaderNodeMath"); cmax.operation = "MAXIMUM"
cl_.new(_tk.outputs[0], cmax.inputs[0]); cl_.new(_lt.outputs[0], cmax.inputs[1])
CLOUD_EMS = cb.inputs["Emission Strength"]; CLOUD_EMC = cb.inputs["Emission Color"]
def cloud_light(f, strength, col):
    CLOUD_EMS.default_value = strength; CLOUD_EMS.keyframe_insert("default_value", frame=f)
    CLOUD_EMC.default_value = (*mc.srgb(col), 1); CLOUD_EMC.keyframe_insert("default_value", frame=f)
def break_key(f, v):
    BREAK.outputs[0].default_value = v; BREAK.outputs[0].keyframe_insert("default_value", frame=f)
cloud_light(0, 0.16, (0.42, 0.45, 0.55)); break_key(0, 0.0)
cout = cn_["Material Output"]; ctr = cn_.new("ShaderNodeBsdfTransparent"); cmix = cn_.new("ShaderNodeMixShader")
cl_.new(cmax.outputs[0], cmix.inputs[0]); cl_.new(ctr.outputs[0], cmix.inputs[1]); cl_.new(cb.outputs[0], cmix.inputs[2])
cl_.new(cmix.outputs[0], cout.inputs[0])
CLOUD_W = plane("CloudsW", -300, -300, 4, 300, 48, CLOUD, uv_tile=1 / 600)
CLOUD_E = plane("CloudsE", 4, -300, 300, 300, 48, CLOUD, uv_tile=1 / 600)
for o in (CLOUD_W, CLOUD_E):
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = True
    okey(o, 0, loc=(0, 0, 0))
def cover_key(f, v):
    COVER.outputs[0].default_value = v; COVER.outputs[0].keyframe_insert("default_value", frame=f)
cover_key(0, 1.0)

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
    if not (abs(x - 3) < 0.12 and abs(y) < 0.12):
        _sp.append((x, y, z))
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
def swirl(f, center, n=14, dur=26, r=0.45, h=2.0):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Swirl", EFFECT_MATS[q % 4], 0.16)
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
FW_LIGHT = mc.point_light((0, 0, 0), energy=0, color=(1.0, 0.7, 0.6), name="FireworkFlash", size=2.0)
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
    for ff, e in ((f_burst - 1, 0), (f_burst, 60000), (f_burst + 5, 22000), (min(f_burst + 13, c_ - 1), 3000), (c_ - 1, 1500), (c_, 0)):
        lkey(FW_LIGHT, ff, e * (apex.z / 13.5) ** 2)       # v4: lower burst -> same light on the party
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

# ================================================================== v3 STORY (one cake, mid-table; every action whole in a medium shot)
# Geometry (fk-checked in /workspace/work/hb3): Herobrine sits on the north chair (3,1) facing south; the cake is on (3,0) right in front of
# him. A seated player's chin is level with the cake top, so: no body lean over the cake, the right arm rises at his RIGHT side and swings
# in over the cake only above z 1.62 (MC-style "use" reach: the hand stops ~0.3 m behind the flame, sparks/smoke happen at the wick).
HEAD_C = V((3.0, 0.845, 1.69))
FACE_C = V((3.0, 0.605, 1.66))
FLAME_C = V((3.0, 0.0, 1.61))                 # v4: 0.6-scale cake (top 1.30, wick 1.56)
WICK = V((3.0, 0.0, 1.565))
BREAD_POS = V((2.1, 0.05, 1.0 + 0.012))
ROCKET_POS = V((2.47, 0.20, 1.0))              # v4: open table spot under his right hand, between the bread and the cake
GOLEM_STAND = V((4.49, 3.25, 0.0)); GOLEM_YAW = 0         # behind the cat's chair, far enough back that its arm can rise past the stair back
GOLEM_GIVE = V((4.49, 2.8, 0.0))                          # one step in: the raised right hand reaches over his left shoulder (fk-solved)
G_GIVE = (-81, 0, 0)                                      # golem right hand at (3.80, 1.10, 1.90) holding the poppy
TR_STOP = V((3.6, -3.0, 0))
BABY_HEAD = BABY_SEAT + V((0, 0, 0.98))
# Herobrine arm poses (right arm, seated); all paths checked against cake/table/candle boxes with a 9 cm margin (hb3/armpath.py)
B_REST = (0, 0, 0)
# v3b: a hanging arm is boxed in by the table edge, the stair back and the baby/cat, so every raise from it clipped. Both forearms now
# rest forward over the table edge (hands 5+ cm clear of the cake, table and baby, OBB-checked in hb3/poses.py) and every action starts there.
A_REST = (-82, 0, -36)                   # right forearm over the table edge, hand at (2.28, 0.42, 1.23)
A_TL = (-82, 0, 38)                      # left forearm, hand at (3.72, 0.42, 1.23)
A_TREST = A_REST                         # (holding the flint) same pose
A_STRIKE = (-100, 20, -10)               # v4 "use" reach toward the low wick from his right side: hand (2.56, 0.27, 1.43), 0.53 m from the wick, OFF his face in every table camera (projection-searched)
B_STRIKE = (0, 0, 0)
STRIKE_PATH = [(-88, 5, -30), (-94, 12, -22), (-98, 18, -14)]  # v4: lifts from the table straight toward the wick (>= 6 cm everywhere, hb3/poses.py)
A_CLOCK = (-139, 0, -32)                 # clock beside his face on the right, off the cake (body (0,0,0))
A_ROCKET = (-85, 0, -15)                 # v4: hand at (2.47, 0.29, 1.26), right over the rocket spot (6 cm off the table)
L_UP = (-170, 40, 0); B_TAKE = (0, 0, 0)          # left hand up beside his head, under the golem's hand (12+ cm apart)
L_UP_PATH = [(-110, 10, 30), (-150, 30, 15)]
L_NEAR = (-141, -10, 18); B_NEAR = (0, 0, 0)    # poppy held up near his face (left hand)
def hero_arm(f, arm, body=None, head=None, arm_l=None):
    kw = {"arm_r": arm}
    if body is not None: kw["body"] = body
    if head is not None: kw["head"] = head
    if arm_l is not None: kw["arm_l"] = arm_l
    hero.key(f, **kw)
def raise_from_rest(f, dur=14, head=None):
    """v3b: the forearm already rests over the table (A_REST == A_TREST): a hold."""
    hero_arm(f, A_REST, B_REST)
    hero_arm(f + dur, A_TREST, B_REST, head=head)
def strike_from_trest(f, dur=12, head=None):
    """table-rest -> strike pose (raises beside the cake, then swings in above it)."""
    hero_arm(f, A_TREST, B_REST)
    for i_, w_ in enumerate(STRIKE_PATH):
        hero_arm(f + dur * (i_ + 1) // 4, w_, B_REST)
    hero_arm(f + dur, A_STRIKE, B_STRIKE, head=head)
def back_to_trest(f, dur=12, head=None):
    hero_arm(f, A_STRIKE, B_STRIKE)
    for i_, w_ in enumerate(reversed(STRIKE_PATH)):
        hero_arm(f + dur * (i_ + 1) // 4, w_, B_REST)
    hero_arm(f + dur, A_TREST, B_REST, head=head)
def trest_to_rest(f, dur=12):
    hero_arm(f, A_TREST, B_REST)
    hero_arm(f + dur, A_REST, B_REST)
def key_light(n, loc, tgt, energy, color, o=None):
    """extra hand-placed light for one shot (keyed constant on its first frame)."""
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
def hfcam(center, az, H, lens, dz=0.0):
    return fcam(V(center), az, H, lens, dz=dz)

# hook framing == the final's last frame (loop)
FIN_A, FIN_L = hfcam((3.1, 0.45, 1.65), 250, 4.2, 26, dz=1.2)   # v4: B moved to the SE chair -> lower, cake <= 29 % of the width  # v4: his right-front (striking hand), high + close so villager B's head stays below his face

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=0); sit_pose(hero, 0, body=B_REST, head=(6, 0, 0), arm_r=A_TREST, arm_l=A_TL)
face(0, None); eyes(0, 7.0); eyeglow(0, 2.0)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(0, -13.5, 0), yaw=180)
root(vA, 0, loc=(-6, -13.6, 0), yaw=180); root(vB, 0, loc=(6, -12.85, 0), yaw=180); root(vC, 0, loc=(12, -12.75, 0), yaw=180)
root(cat, 0, loc=(0.6, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(9.0, -3.25, 0), yaw=270); root(llama1, 0, loc=(10.8, -3.05, 0), yaw=270); root(llama2, 0, loc=(12.6, -3.35, 0), yaw=270)
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True); hide(moon_disc, S("clear") + 24, False)
hide(RAIN2, 0, True)
show_item(FLINT, 0, S("clock") + 13)
lkey(TABLE_POOL, 0, 0.0)
hide(BREAD_T, 0, True)
EVENTS.append((0, "rain_start", None))

# ---------------- 1 HOOK (2.5 s): darkness + rain, two glowing eyes; he lifts the flint and steel and strikes: the candle lights
f = S("hook")
A1, L1 = push(FIN_A, FIN_L, 0.10)
shot("hook", FIN_A, FIN_L, A1, L1, lens0=26)
shot_lights("hook", HEAD_C, FIN_A, side=1, kmul=0.22, rmul=0.6, fmul=0.25)   # v4: a faint cold key so his head reads
hero.key(f, head=(6, 0, 0))
strike_from_trest(f + 8, dur=14, head=(-4, 0, -4))             # raises the flint at his side, swings it in over the cake
hero.key(f + 23, arm_r=(-103, 22, -13), body=B_STRIKE)             # strike (small follow-through)
sparks(f + 24, WICK + V((-0.04, 0.1, 0.04)), n=14)
EVENTS.append((f + 24, "ignite", {"x": 3}))
candle(3, f + 26, True)
lkey(TABLE_POOL, f + 25, 0.0); lkey(TABLE_POOL, f + 34, 22.0)
hero.key(f + 30, arm_r=A_STRIKE, head=(-8, 0, -2))
back_to_trest(f + 40, dur=16, head=(-6, 0, 0))                 # draws the hand back, keeps staring at the flame
hero.key(E("hook"), head=(-5, 0, 0))
key_light("hook", HEAD_C + V((-1.6, -0.6, 0.9)), HEAD_C, 14, (0.55, 0.65, 1.0), o=FILL)   # faint moon fill: a silhouette, not black

# ---------------- 2 WIDE (2.2 s): one table in the rain, one cake, five empty chairs; he waits, facing the village
f = S("wide")
WA, WL = V((1.4, 5.4, 5.6)), V((3.0, -1.2, 0.6))       # v4: high and steady (vulnerable): the table, five empty chairs, him alone, the village beyond
shot("wide", WA, WL, WA + V((0.05, -0.1, -0.03)), WL, lens0=24)
shot_lights("wide", HEAD_C, WA, side=1, kmul=0.9, rmul=1.0, fmul=0.7, dist=2.4)
lkey(TABLE_POOL, f, 26)
hero.key(f, head=(-5, 0, 0), arm_r=A_TREST, body=B_REST)
hero.key(f + 30, head=(-4, 0, -4))                                # lifts his eyes to the village across the river (hoping)
hero.key(E("wide"), head=(-5, 0, -4))

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks straight at him, turns away, shuts the trapdoor
def window_villager(r_, n, wx, look_yaw, t_look, t_away):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -12.76, 0), yaw=180)          # v3b: inside the house, just behind the wall (was standing inside the wall block)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 22, 5, 20)
SH1_L = V((6.0, -12.45, 1.62)); SH1_A = SH1_L + V((-0.227, 0.974, 0)) * 5.2 + V((0, 0, 0.1))   # his true POV line (13 deg off the wall normal)
shot("shut1", SH1_A, SH1_L, SH1_A + V((0.06, -0.12, 0)), SH1_L, lens0=75)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((5.7, -9.9, 1.85)), SH1_L + V((0, -0.3, 0)), 130, (0.85, 0.9, 1.0))   # low enough to shine through the opening
shutter("H3_6", f + 26)
hero.key(f, head=(-5, 0, -4))

# ---------------- 3b SHUT2: same POV idea on H4: villager C looks, turns away, shuts its trapdoor too
f = S("shut2")
window_villager(vC, "shut2", 12.0, 25, 6, 20)
SH2_L = V((12.0, -12.45, 1.6)); SH2_A = SH2_L + V((-0.2, 0.98, 0)) * 5.4 + V((0, 0, 0.12))   # POV cheated to 12 deg so the 1 m reveal doesn't hide the head
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.1, -0.1, 0)), SH2_L, lens0=72)
shot_lights("shut2", SH2_L, SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((11.7, -9.9, 1.85)), SH2_L + V((0, -0.3, 0)), 130, (0.85, 0.9, 1.0))
shutter("H4_12", f + 26)

# ---------------- 4 CLOCK (3.2 s, medium): hotbar swap flint -> clock, he holds it up beside his face and watches the hands spin
f = S("clock")
eyes(f - 1, 7.0); eyes(f, 3.0); eyeglow(f - 1, 2.0); eyeglow(f, 1.0)
hide(vC, f, True)
hero.key(f, head=(-5, 0, -4), arm_r=A_TREST, body=B_REST)
hero.key(f + 6, head=(8, 0, -10))                                 # glances down at his hand (anticipation)
hero.key(f + 10, arm_r=(-90, 0, -34))                             # hotbar flick
hero.key(f + 16, arm_r=A_TREST)
hide(CLOCKS[0], 0, True); hide(CLOCKS[0], f + 14, False)
for q, o in enumerate(CLOCKS[1:]):
    hide(o, 0, True)
EVENTS.append((f + 14, "swap", None))
hero_arm(f + 24, (-108, 0, -40), (0, 0, 0), head=(0, 0, -18))
hero_arm(f + 30, (-128, 0, -38), (-2, 0, 0))
hero_arm(f + 36, A_CLOCK, (-2, 0, 0), head=(-2, 0, -32))              # clock beside his face, he turns to it
hero.key(f + 70, arm_r=(-137, 0, -32), head=(-2, 0, -33))
hero.key(E("clock"), arm_r=(-134, 0, -32), head=(2, 0, -30), body=(0, 0, 0))   # sinks a little as time passes
step_ = 3
cur = 0
for k, ff in enumerate(range(f + 40, E("clock") + 1, step_)):
    q = (k + 1) % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
    cur = q
hide(RAIN2, f + 46, False)
EVENTS.append((f + 46, "rain_heavy", None))
bolt(f + 74, (38, 40, 0), height=60, life=2, seed=3, flash=7000)
sky_key(f + 73, strength=1.0); sky_key(f + 74, strength=2.6); sky_key(f + 77, strength=1.0)
CKA, CKL = hfcam((2.62, 0.65, 1.72), 240, 2.6, 50, dz=0.45)       # his right-front: the clock on the camera side
shot("clock", CKA, CKL, *push(CKA, CKL, 0.05), lens0=50)
shot_lights("clock", HEAD_C, CKA, side=-1, kmul=0.9, rmul=1.1)

# ---------------- 5 TRADER (2.4 s, his POV over the candle): a wandering trader + 2 llamas come along the path; the trader stops and
# turns to look straight at him (into the lens)
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
hero.key(f, arm_r=(-120, 0, -40), head=(2, 0, -10), body=(0, 0, 0))   # (the clock is put away at the cut: empty hand)
hero.key(f + 7, arm_r=(-100, 0, -38)); hero.key(f + 13, arm_r=A_REST, body=B_REST)
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
walk(trader, f, f + 32, (7.4, -3.0, 0), TR_STOP, yaw=270, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 34, (9.2, -2.85, 0), (5.5, -2.85, 0), yaw=270)
quad_walk(llama2, f, f + 36, (11.8, -3.25, 0), (8.1, -3.25, 0), yaw=270)
TR_YAW = near(270, yaw_to(TR_STOP, HEAD_C))
root(trader, f + 34, loc=TR_STOP, yaw=270); root(trader, f + 42, loc=TR_STOP, yaw=TR_YAW)
trader.key(f + 34, head=(0, 0, 0)); trader.key(f + 44, head=(-10, 0, 0))   # turns and looks up at him
trader.key(E("trader"), head=(-10, 0, 0))
hero.key(f + 30, head=(2, 0, -10)); hero.key(E("trader"), head=(-4, 0, 8))
TA_ = V((3.12, 0.40, 1.74)); TL_ = V((3.55, -3.0, 1.45))                  # from his eyes, just in front of his face
shot("trader", TA_, TL_, TA_ + V((0, -0.06, 0)), TL_, lens0=38)
shot_lights("trader", V((3.6, -3.0, 1.5)), TA_, side=-1, kmul=1.3, rmul=1.0, dist=2.2)

# ---------------- 5b HOPE (1.2 s, close-up): a guest? his head lifts toward the trader, brows rise, the eyes brighten
f = S("hope")
hide(trader, f, False)
face(f, None); face(f + 10, "soft")
eyes(f, 3.0); eyes(f + 14, 3.8); eyeglow(f + 14, 1.3)
hero.key(f, head=(6, 0, 4), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 14, head=(-8, 0, 12)); hero.key(E("hope"), head=(-9, 0, 13))
HPA, HPL = hfcam((3.02, 0.70, 1.78), 300, 1.4, 70, dz=0.4)    # v4: off the candle line, the flame stays below his chin            # frontal-ish CU from the trader's side
shot("hope", HPA, HPL, *push(HPA, HPL, 0.06), lens0=70)
shot_lights("hope", HEAD_C, HPA, side=1, kmul=1.0, rmul=1.0)

# ---------------- 6 VANISH (2.8 s, medium on the trader from his eyeline): the trader holds up an invisibility potion, looks at him,
# drinks it (gulp particles), fades away; potion swirls keep rising from the empty spot; the llamas look at the empty air
f = S("vanish")
show_item(POTION, f + 2, f + 36); show_item(POTION_L, f + 2, f + 36)
trader.key(f, head=(-10, 0, 0), arms=(-43, 0, 0))
trader.key(f + 4, arms=(-48, 0, 0), head=(4, 0, 0))                      # lifts the bottle into view (chest height, face clear), glances at it
trader.key(f + 12, arms=(-50, 0, 0), head=(-12, 0, 0))                   # ... looks at him once more
trader.key(f + 18, arms=(-96, 0, 0), head=(-14, 0, 0))
trader.key(f + 23, arms=(-104, 0, 0), head=(-30, 0, 0))                  # tips it back (head leads, arms follow)
trader.key(f + 34, arms=(-106, 0, 0), head=(-32, 0, 0))
trader.key(f + 38, arms=(-80, 0, 0), head=(-12, 0, 0))
EVENTS.append((f + 22, "drink", None))
_mouth = TR_STOP + V((0, 0, 1.52)) + (HEAD_C - TR_STOP).normalized() * 0.32
for q, fq in enumerate((f + 23, f + 27, f + 31)):                     # three gulps: potion drops spray from the mouth
    burst(fq, _mouth, 5, DRINK_MAT, spread=0.35, up=0.8, size=0.03, life=10, gravity=6.0, floor=0.0, seed=fq)
trader_fade(f + 36, f + 44)
swirl(f + 30, TR_STOP + V((0, 0, 0.1)), n=22, dur=30, r=0.42, h=2.1)
swirl(f + 46, TR_STOP + V((0, 0, 0.1)), n=10, dur=30, r=0.3, h=1.8)
hide(trader, f + 45, True)
EVENTS.append((f + 38, "vanish", None))
llama1.key(f + 44, head=(0, 0, 0)); llama1.key(f + 52, head=(10, 0, -25))
llama2.key(f + 46, head=(0, 0, 0)); llama2.key(f + 54, head=(6, 0, 20))
VA_, VL_ = V((2.6, -1.45, 1.75)), V((3.6, -3.0, 1.45))
shot("vanish", VA_, VL_, VA_ + V((0.03, -0.03, 0)), VL_, lens0=30)
shot_lights("vanish", TR_STOP + V((0, 0, 1.6)), VA_, side=1, kmul=1.3, rmul=1.0)

# ---------------- 7 SAD (1.8 s, close-up for the emotion): his head sinks, the brows fall; the glow in his eyes dims
f = S("sad")
hide(llama1, f, True); hide(llama2, f, True)
face(f, "soft"); face(f + 14, "sad")
eyes(f, 3.8); eyes(f + 30, 2.0); eyeglow(f, 1.3); eyeglow(f + 30, 0.6)
hero.key(f, head=(-9, 0, 13), body=(0, 0, 0), arm_r=A_REST)               # still looking at the empty spot
hero.key(f + 12, head=(-6, 0, 10))
hero.key(f + 36, head=(16, 0, 0), body=(0, 0, 0))                        # slow drop
hero.key(E("sad"), head=(18, 0, 0), body=(0, 0, 0))
SDA, SDL = hfcam((3.0, 0.72, 1.8), 300, 1.25, 85, dz=0.28)   # v4: head CU, the cake out of frame
shot("sad", SDA, SDL, *push(SDA, SDL, 0.05), lens0=85)
shot_lights("sad", HEAD_C, SDA, side=-1, kmul=0.8, rmul=1.0)

# ---------------- 8 SNUFF (2.8 s, medium): party over: with an empty hand he puts the candle out (smoke), lightning, darkness
f = S("snuff")
hero.key(f, head=(18, 0, 0), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 6, head=(4, 0, 0))                                         # looks at the flame
raise_from_rest(f + 8, dur=14, head=(-2, 0, -4))
strike_from_trest(f + 22, dur=10, head=(-6, 0, -2))
hero.key(f + 34, arm_r=(-103, 22, -13), body=B_STRIKE)                      # "use" on the flame (MC reach)
candle(3, f + 35, False, snd="extinguish"); smoke(f + 35, WICK + V((0, 0, 0.08)), n=6, size=0.2)
lkey(TABLE_POOL, f + 34, 22.0); lkey(TABLE_POOL, f + 36, 3.0)
hero.key(f + 40, arm_r=A_STRIKE, body=B_STRIKE, head=(-7, 0, 0))
back_to_trest(f + 44, dur=10)
trest_to_rest(f + 54, dur=12)
hero.key(f + 66, head=(18, 0, 0), body=(0, 0, 0))
bolt(f + 62, (-6.0, 13.0, 0), height=50, life=2, seed=7, flash=2500, sun=3.6, sun_rot=(40, 0, 205))
sky_key(f + 61, strength=1.0); sky_key(f + 62, strength=2.0); sky_key(f + 63, strength=1.15); sky_key(f + 64, strength=1.7)
sky_key(f + 65, strength=1.0)
shake(f + 62, n=5, amt=0.03)
SNA, SNL = hfcam((2.95, 0.45, 1.6), 244, 4.4, 26, dz=1.2)
shot("snuff", SNA, SNL, *push(SNA, SNL, 0.04), lens0=26)
shot_lights("snuff", HEAD_C, SNA, side=1, kmul=0.6, rmul=1.0, fmul=0.7)

# ---------------- 9 DOOR (1.4 s): across the river the door of H2 opens; warm light; a baby villager steps out holding bread
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("bread") + 51)
root(baby, f, loc=(0, -13.2, 0), yaw=180); rest(baby, f)
door("H2", f + 3, True, dur=8)
walk(baby, f + 12, E("door"), (0.15, -13.2, 0), (0.15, -11.7, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-55, 0, 0))
lkey(INTERIOR["H2"], f, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((1.2, -5.2, 1.2)), V((0.05, -11.9, 0.85))
shot("door", DRA, DRL, DRA + V((-0.04, -0.12, 0)), DRL, lens0=55)
shot_lights("door", V((0.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)
key_light("door", V((0.9, -9.4, 1.5)), V((0.1, -12.0, 0.7)), 160, (1.0, 0.82, 0.6), o=FILL)   # v4: the baby + bread lit in the doorway

# ---------------- 10 RUN (1.5 s): the baby runs through the rain over the bridge, the bread held up in both hands
f = S("run")
snap(baby, f, loc=(3.5, -10.5, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.5, 0), (3.5, -5.4, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-55, 0, 0)); baby.key(E("run"), arms=(-55, 0, 0))
RNA, RNL = V((3.25, -3.9, 1.0)), V((3.5, -8.5, 0.75))     # v4: at the baby's eye height, tighter, lit from the front
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -6.6, 0.65)), lens0=30)
shot_lights("run", V((3.5, -7.5, 0.6)), RNA, side=1, kmul=2.2, rmul=1.2, dist=1.8)
hero.key(f, head=(18, 0, 0), body=(0, 0, 0), arm_r=A_REST)

# ---------------- 11 BREAD (3.2 s, medium-wide from the south-west): the baby comes round the end of the table, stops beside his chair,
# looks at him (he doesn't look up), tosses the bread onto the table next to the cake (villagers share bread), climbs onto the chair beside
# him and sits
f = S("bread")
BB0, BB1, BB2 = V((0.08, -1.55, 0)), V((0.08, 0.8, 0)), V((1.1, 0.8, 0))
snap(baby, f, loc=BB0, yaw=180)
walk(baby, f, f + 18, BB0, BB1, period=8, amp=34, arms=False, bob=0.04)
root(baby, f + 21, loc=BB1, yaw=near(180, 90))
walk(baby, f + 21, f + 30, BB1, BB2, yaw=near(180, 90), period=8, amp=30, arms=False, bob=0.03)
_yh = near(90, yaw_to(BB2, HEAD_C)); _yb = near(_yh, yaw_to(BB2, BREAD_POS))
root(baby, f + 34, loc=BB2, yaw=_yh)                                      # turns up to him
baby.key(f, arms=(-55, 0, 0)); baby.key(f + 30, arms=(-55, 0, 0), head=(0, 0, 0))
baby.key(f + 36, head=(-24, 0, 0)); baby.key(f + 46, head=(-22, 0, 4))      # looks at him, held (he doesn't look up)
root(baby, f + 46, loc=BB2, yaw=_yh); root(baby, f + 51, loc=BB2, yaw=_yb)
baby.key(f + 50, arms=(-70, 0, 0), head=(-12, 0, 0))
baby.key(f + 55, arms=(-130, 0, 0), head=(-18, 0, 0))                       # lifts the bread ...
baby.key(f + 58, arms=(-150, 0, 0))                                         # ... and tosses it onto the table
B_REL = f + 57
hide(BREAD_B, B_REL + 1, True)
hide(BREAD_T, B_REL + 1, False)
_b0 = BB2 + (BREAD_POS - BB2).normalized() * 0.0 + V((0.22, -0.23, 1.02))
_ap = (_b0 + BREAD_POS) / 2 + V((0, 0, 0.5))
for k in range(0, 11):
    t = k / 10
    p = _b0 * (1 - t) ** 2 + _ap * 2 * t * (1 - t) + BREAD_POS * t * t
    okey(BREAD_T, B_REL + 1 + k, loc=p, rot=(90 * t + 40 * (1 - t), 0, 90 + 200 * (1 - t)))
okey(BREAD_T, B_REL + 13, loc=BREAD_POS + V((0, 0, 0.02)), rot=(90, 0, 90))
okey(BREAD_T, B_REL + 15, loc=BREAD_POS, rot=(90, 0, 90))
EVENTS.append((B_REL + 1, "throw", None)); EVENTS.append((B_REL + 11, "place", None))
burst(B_REL + 11, BREAD_POS + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 64, arms=(-43, 0, 0), head=(-10, 0, 0))
_y0 = near(_yb, 90); _y1 = near(_y0, 0)
BABY_HOP = BABY_SEAT + V((0, 0, 0.06))
root(baby, f + 66, loc=BB2, yaw=_yb); root(baby, f + 70, loc=BB2, yaw=_y0)
stand_pose(baby, f + 70)
for k in range(0, 11, 2):                     # hops east onto the chair's step (legs along +X, away from the table), then turns to the table
    t = k / 10
    p = BB2.lerp(BABY_HOP, t); p.z = BB2.z * (1 - t) + BABY_HOP.z * t + 4 * 0.6 * t * (1 - t)
    root(baby, f + 72 + k, loc=p, yaw=_y0)
baby.key(f + 70, arms=(-178, 0, 0))                                        # happy hop, arms up (they clear the table and stair back)
baby.key(f + 72, leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
sit_pose(baby, f + 74, splay=10, arms=(-178, 0, 0), head=(-8, 0, 0), leg_r=(-60, 0, -10), leg_l=(-60, 0, 10))
root(baby, f + 83, loc=BABY_HOP, yaw=_y0)          # lands 6 cm high (crossed arms clear the table and the stair back), turns, settles
root(baby, f + 89, loc=BABY_HOP, yaw=_y1)
root(baby, f + 92, loc=BABY_SEAT, yaw=_y1)
baby.key(f + 89, arms=(-178, 0, 0), head=(-8, 0, 20), leg_r=(-60, 0, -10), leg_l=(-60, 0, 10))
baby.key(f + 92, leg_r=(-84, 0, -10), leg_l=(-84, 0, 10))
baby.key(E("bread"), arms=(-178, 0, 0))                                    # keeps cheering to the cut
root(baby, E("bread"), loc=BABY_SEAT, yaw=_y1)
EVENTS.append((f + 82, "land", {"rig": "Baby"}))
baby.key(E("bread"), head=(-12, 0, 26))
hero.key(f, head=(18, 0, 0), body=(0, 0, 0)); hero.key(E("bread"), head=(19, 0, 0), body=(0, 0, 0))
BRA = V((3.2, -2.4, 2.7))                                           # v4: from the south-east: the baby walks round the table end, then
shot("bread", BRA, V((0.9, -0.2, 0.9)), BRA + V((-0.05, 0.05, 0)), V((1.9, 0.5, 1.0)), lens0=28)   # faces the lens to toss the bread
ck(f + 28, BRA + V((-0.02, 0.02, 0)), V((1.6, 0.45, 1.0)), 28); ck(f + 52, BRA + V((-0.04, 0.04, 0)), V((1.85, 0.5, 1.0)), 28)
BRL = V((1.85, 0.5, 1.0))
shot_lights("bread", V((1.1, 0.8, 0.9)), BRA, side=-1, kmul=2.1, rmul=1.0, subj2=HEAD_C, r2mul=0.7, dist=2.3)
key_light("bread", V((2.4, -0.9, 2.0)), V((1.1, 0.8, 1.0)), 90, (1.0, 0.8, 0.6), o=FILL)   # warm on the baby's face from the lens side
lkey(TABLE_POOL, f, 8.0)

# ---------------- 12 LIFT (2.2 s, close-up): he slowly lifts his head, sees the bread beside the cake, turns to the baby; the brows soften
f = S("lift")
hide(RAIN2, f, True)
baby.key(f, arms=(-30, 0, 0))
hero.key(f, head=(19, 0, 0), body=(0, 0, 0))
hero.key(f + 8, head=(19, 0, 0))
hero.key(f + 26, head=(20, 0, -56), body=(0, 0, 0))                # notices the bread (down to his right)
eyes(f + 22, 2.4)
hero.key(f + 36, head=(20, 0, -57))
hero.key(f + 54, head=(18, 0, -66), body=(0, 0, 0))                # turns to the baby beside him
face(f + 38, "soft"); eyes(f + 42, 3.0); eyeglow(f + 42, 1.0)
hero.key(E("lift"), head=(17, 0, -67), body=(0, 0, 0))
LFA, LFL = hfcam((2.5, 0.5, 1.4), 220, 2.6, 38, dz=0.8)          # v4: medium from his right-front: his head, the bread on the table, the baby
shot("lift", LFA, LFL, *push(LFA, LFL, 0.06), lens0=38)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)

# ---------------- 13 BABYTILT (1.5 s, two-shot): the baby on the chair looks up at him and tilts its big head; he looks down at it
f = S("babytilt")
hero.key(f, head=(17, 0, -67), body=(0, 0, 0))
baby.key(f, head=(-12, 0, 26)); baby.key(f + 10, head=(-20, -16, 30)); baby.key(E("babytilt"), head=(-20, -18, 30))
BTA, BTL = hfcam((2.45, 0.8, 1.5), 262, 2.4, 45, dz=0.75)
shot("babytilt", BTA, BTL, BTA + V((0.02, 0.06, 0)), BTL, lens0=45)
shot_lights("babytilt", V((2.5, 0.8, 1.4)), BTA, side=1, kmul=0.9, rmul=1.0, subj2=HEAD_C, r2mul=0.5)

# ---------------- 14 DOORS (1.3 s): frontal on H3: the door opens and villager B steps out into the rain, looking up at the hill
def door_step(r_, n, hn, p0, p1, d0, look_yaw, wd=4):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    okey(r_["arms"], f0 - 1, scale=(1, 1, 1)); okey(r_["arms"], f0, scale=(0.85, 1, 1)); okey(r_["arms"], E(n), scale=(0.85, 1, 1)); okey(r_["arms"], E(n) + 1, scale=(1, 1, 1))
    # (crossed arms 0.91 m wide vs a 0.81 m gap between the jamb and the open leaf: narrowed 15% while passing the door)
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + wd, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (7.095, -12.9, 0), (7.095, -10.85, 0), 1, 24)
door("H1", S("doorsB") + 4, True, dur=7); lkey(INTERIOR["H1"], S("doorsB") + 4, 180); lkey(INTERIOR["H1"], S("doorsB") + 10, 320)
EVENTS.append((S("doorsB") + 9, "hmm", {"rig": "VillagerA"}))
DSA, DSL = V((7.75, -7.55, 1.55)), V((7.0, -11.3, 1.12))
shot("doors", DSA, DSL, DSA + V((-0.05, -0.12, 0)), DSL, lens0=24)
shot_lights("doors", V((7.0, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 15 DOORSB (1.2 s): frontal on H4: villager C comes out too; the cat trots out of the baby's house behind
f = S("doorsB")
door_step(vC, "doorsB", "H4", (13.095, -13.8, 0), (13.095, -10.95, 0), 0, 40, wd=12)   # v4: C waits for the cat
hide(vB, f, True)
hide(cat, f, True); hide(cat, f + 3, False)                      # v4: the door opens and the cat dashes out first, villager C follows
CB0, CB1 = V((12.95, -12.42, 0.035)), V((12.8, -10.0, 0.035))
snap(cat, f, loc=CB0, yaw=180); cat_pose(f, False)
root(cat, f + 4, loc=CB0, yaw=180)
quad_walk(cat, f + 4, f + 26, CB0, CB1, yaw=180, period=8, amp=34)
root(cat, f + 28, loc=CB1, yaw=180); cat_pose(f + 28, False)
cat.key(f + 30, head=(0, 0, 0)); cat.key(f + 38, head=(-10, 0, 30))     # looks back at C coming out
EVENTS.append((f + 12, "meow", None))
DBA, DBL = V((12.3, -7.7, 1.55)), V((13.0, -11.3, 1.12))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.12, 0)), DBL, lens0=24)
shot_lights("doorsB", V((13.0, -11.0, 1.5)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 16 GOLEM (1.4 s): low and frontal on the bank: the iron golem steps out between the houses, a poppy in its hand
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 40)
GOA, GOB = V((3.5, -15.2, 0)), V((3.5, -10.8, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem"), GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-52, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem"), head=(10, 0, -8))
for fs in range(f + 7, E("golem"), 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.4, 0.55)), V((3.5, -11.5, 1.75))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=2.2, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 2300, (0.78, 0.85, 1.0))   # v4: was blowing the golem out
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 850, (1.0, 0.72, 0.45), o=FILL)
cam_fill("doors", V((7.6, -8.6, 2.6)), 260); cam_fill("doorsB", V((12.4, -8.7, 2.6)), 260)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 17 SIT (3.2 s, high crane from the south): A, B and C already sit; the cat leaps onto the chair at his left; the golem walks up and stands behind him (too tall to sit)
f = S("sit")
for r_, k_ in ((vA, "W"), (vB, "S2")):
    hide(r_, f, False); snap(r_, f, loc=guest_seat(k_), yaw=SEATS[k_][1]); sit_pose(r_, f, splay=6, head=(-4, 0, 0))
vA.key(f + 20, head=(-8, 0, 10)); vB.key(f + 14, head=(-10, 0, 8))
hide(vC, f, False)                                                 # v4: C already sits too (B's chair moved; the hop clipped);
snap(vC, f, loc=guest_seat("E"), yaw=SEATS["E"][1]); sit_pose(vC, f, splay=6, head=(-4, 0, -10))   # the cat's leap is the arrival beat
vC.key(f + 30, head=(-8, 0, -20)); vC.key(f + 44, head=(-6, 0, -30))
EVENTS.append((f + 44, "hmm", {"rig": "VillagerC"}))
hide(cat, f, False)
CT0, CT1 = V((5.9, 2.35, 0.035)), V((4.3, 2.35, 0.035))       # the cat trots in behind the chairs, then leaps onto the cat chair's high step
snap(cat, f, loc=CT0, yaw=450); cat_pose(f, False)
quad_walk(cat, f, f + 18, CT0, CT1, yaw=450, period=10, amp=34)
root(cat, f + 20, loc=CT1, yaw=450); root(cat, f + 24, loc=CT1, yaw=360)   # turns to face the table
cat_pose(f + 24, False)
for k in range(0, 11, 2):
    t = k / 10
    p = CT1.lerp(CAT_SEAT, t); p.z = CT1.z * (1 - t) + CAT_SEAT.z * t + 4 * 0.75 * t * (1 - t)
    root(cat, f + 26 + k, loc=p, yaw=360)
cat.key(f + 26, fl=(30, 0, 0), fr=(30, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))     # paws tucked back over the stair back
root(cat, f + 40, loc=CAT_SEAT, yaw=360)
cat_pose(f + 34, True)
EVENTS.append((f + 36, "land", {"rig": "Cat"})); EVENTS.append((f + 42, "meow", None))
hide(golem, f, False)
GW0 = V((6.9, 4.7, 0))                                           # from behind the party (north-east), well clear of the cat's chair
snap(golem, f, loc=GW0, yaw=near(270, yaw_to(GW0, GOLEM_STAND)))
walk(golem, f + 10, f + 64, GW0, GOLEM_STAND, period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
root(golem, f + 72, loc=GOLEM_STAND, yaw=near(yaw_of(golem), GOLEM_YAW))
rest(golem, f + 72, arm_r=(-22, 0, 4), head=(14, 0, 0))
for fs in range(f + 17, f + 64, 15):
    EVENTS.append((fs, "golem_step", None))
hide(baby, f, False); snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-30, 0, 0), head=(-12, 0, 20))
hide(BREAD_B, f, True)                                                     # (unhiding the rig re-shows its attached bread)
snap(hero, f, loc=HERO_SEAT, yaw=0)
hero.key(f, head=(4, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
hero.key(f + 16, head=(2, 0, -50), body=(0, 0, 0))                 # looks at the villager on his right ...
hero.key(f + 36, head=(-3, 0, 40))                                  # ... and at the one sitting down on his left
hero.key(E("sit"), head=(-2, 0, 30))
STA, STL = V((3.6, -3.6, 5.2)), V((3.6, 0.9, 0.9))     # v4: high crane on the table filling up (C hops on, the cat leaps, the golem arrives)
shot("sit", STA, STL, STA + V((0, 0.08, -0.05)), STL, lens0=24)
shot_lights("sit", V((3.0, 0.0, 1.5)), STA, side=1, kmul=1.6, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=3.0)
key_light("sit", V((3.4, -2.6, 3.6)), V((3.6, 1.0, 1.2)), 420, (1.0, 0.8, 0.6), o=FILL)   # v4: brighter crane
lkey(TABLE_POOL, f, 8.0)

# ---------------- 18 RELIGHT (2.6 s, medium-wide): flint and steel again: the candle lights, everyone's faces turn warm
f = S("relight")
show_item(FLINT, f, E("relight"))
face(f, "soft"); eyes(f, 3.2); eyeglow(f, 1.0)
hero.key(f, head=(-2, 0, 0), body=B_REST, arm_r=A_TREST)
strike_from_trest(f + 10, dur=14, head=(-6, 0, -2))
hero.key(f + 25, arm_r=(-103, 22, -13), body=B_STRIKE)
sparks(f + 26, WICK + V((-0.04, 0.1, 0.04)), n=14)
EVENTS.append((f + 26, "ignite", {"x": 3}))
candle(3, f + 28, True)
lkey(TABLE_POOL, f + 27, 8.0); lkey(TABLE_POOL, f + 36, 28.0)
hero.key(f + 32, arm_r=A_STRIKE)
back_to_trest(f + 40, dur=14, head=(-4, 0, 0))
hero.key(E("relight"), head=(-3, 0, 6))
face(f + 44, "smile"); eyes(f + 44, 2.2); eyeglow(f + 44, 0.8)          # v4: subtle smile, softer glow
for r_ in (vA, vB, vC):
    r_.key(f + 30, head=(-4, 0, 0)); r_.key(f + 38, head=(6, 0, 0)); r_.key(f + 46, head=(-2, 0, 0))   # nods
EVENTS.append((f + 40, "hmm", {"rig": "VillagerA"}))
RLA, RLL = FIN_A, FIN_L
shot("relight", RLA, RLL, *push(RLA, RLL, 0.04), lens0=26)
shot_lights("relight", HEAD_C, RLA, side=1, kmul=0.8, rmul=1.0, subj2=V((3.88, -0.82, 1.7)), r2mul=0.5)

# ---------------- 19 CLEAR (2.2 s, low from the south looking up): the rain stops, the clouds part, stars: everyone looks up
f = S("clear")
hide(FLINT, f, True)
rain_alpha(f, 0.42); rain_alpha(f + 26, 0.0)
for o in RAIN_OBJS:
    hide(o, f + 27, True)
for o in SPLASHES:
    hide(o, f + 20, True)
EVENTS.append((f, "rain_stop", None))
cover_key(f + 4, 1.0); cover_key(f + 40, 0.0)                    # v4: the overcast crumbles cell by cell (no sliding half-planes)
cloud_light(f + 4, 0.16, (0.42, 0.45, 0.55)); cloud_light(f + 34, 0.75, (0.66, 0.72, 0.9))   # moonlight catches the breaking clouds
break_key(f + 30, 0.0); break_key(E("final"), 0.35)
for o_ in (CLOUD_W, CLOUD_E):
    okey(o_, f, loc=(0, 0, 0)); okey(o_, E("final"), loc=(14, 0, 0))    # slow MC cloud drift
sky_key(f, clear=0.0); sky_key(f + 40, clear=1.0); moon_key(f, 0.35); moon_key(f + 40, 1.5)
hero.key(f, head=(-3, 0, 6), arm_r=A_TREST, arm_l=A_TL)
for r_, d in ((hero, 18), (vA, 12), (vB, 16), (vC, 14), (baby, 20), (golem, 22)):
    r_.key(f + d, head=(-6, 0, 0) if r_ is not golem else (6, 0, 0))
    r_.key(f + d + 14, head=(-30, 0, 0) if r_ is not golem else (-24, 0, 0))
    r_.key(E("clear"), head=(-34, 0, 2) if r_ is not golem else (-28, 0, 0))
cat.key(f + 20, head=(-30, 0, 0))
CLA, CLL = V((3.8, -4.3, 0.85)), V((3.0, 0.6, 4.0))
shot("clear", CLA, CLL, CLA + V((0, 0, 0.05)), CLL + V((0, 0, 0.6)), lens0=20)
shot_lights("clear", V((3.0, 0.3, 1.6)), CLA, side=1, kmul=0.8, rmul=0.9, dist=2.8)
lkey(TABLE_POOL, f, 28)

# ---------------- 20 POPPY (3.0 s, medium-wide from the south-east): the golem behind him holds its poppy out over his shoulder;
# he turns, takes it in his left hand, looks at it and smiles
f = S("poppy")
face(f, "soft")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-6, 0, 0))
vC.key(f + 24, head=(-6, 0, -30)); vB.key(f + 26, head=(-6, 0, 24))
baby.key(f, head=(-10, 0, 20)); baby.key(f + 30, head=(-16, 0, 34))
hero.key(f, head=(-6, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
snap(golem, f, loc=GOLEM_STAND, yaw=GOLEM_YAW)
golem.key(f, arm_r=(-22, 0, 4), head=(14, 0, 0), body=(0, 0, 0))
golem.key(f + 4, arm_r=(-26, 0, 4))
golem.key(f + 16, arm_r=G_GIVE, head=(20, 0, 0))                        # raises the poppy (standing back: the arm clears the stair back)
walk(golem, f + 12, f + 24, GOLEM_STAND, GOLEM_GIVE, yaw=GOLEM_YAW, period=24, amp=14, arms=False, sound=False, ramp=False, lean=0)
golem.key(f + 24, head=(26, 0, 0))                                      # one step in: the poppy over his left shoulder
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(72, 0, 0))
EVENTS.append((f + 18, "golem_step", None))
hero.key(f + 10, head=(-6, 0, 0))
hero.key(f + 18, head=(-22, 0, 30), body=(0, 0, 0))                    # notices, looks up at it over his shoulder
hero.key(f + 18, arm_l=A_TL)
hero.key(f + 23, arm_l=L_UP_PATH[0])
hero.key(f + 28, arm_l=L_UP_PATH[1])
hero.key(f + 33, arm_l=L_UP)                                           # reaches up under the golem's hand: takes it
hide(POPPY_H, 0, True); hide(POPPY_H, f + 35, False)
hide(POPPY_G, f + 35, True)
EVENTS.append((f + 35, "pop_soft", None))
hero.key(f + 38, arm_l=L_UP, head=(-20, 0, 26))
hero.key(f + 50, arm_l=L_NEAR, head=(-6, 0, 30), body=B_NEAR)           # brings it in beside his face, looks at it
hero.key(f + 70, arm_l=L_NEAR, head=(-4, 0, 22))
golem.key(f + 40, arm_r=G_GIVE)
walk(golem, f + 40, f + 52, GOLEM_GIVE, GOLEM_STAND, yaw=GOLEM_YAW, period=24, amp=14, arms=False, sound=False, ramp=False, lean=0)
golem.key(f + 54, arm_r=G_GIVE)
golem.key(f + 68, arm_r=(-18, 0, 4), body=(0, 0, 0), head=(18, 0, 0))   # steps back, lowers the arm
face(f + 48, "smile"); eyes(f + 48, 2.0); eyeglow(f + 48, 0.8)
PPA, PPL = hfcam((3.35, 1.3, 1.85), 245, 3.8, 35, dz=1.6)       # v4: from his right-front (B's chair moved into the old az 280 line)          # high front: hero, golem behind, cat between; over villager C
shot("poppy", PPA, PPL, *push(PPA, PPL, 0.05), lens0=26)
shot_lights("poppy", V((3.6, 1.0, 1.9)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=GOLEM_STAND + V((0, 0, 2.2)), r2mul=0.7, dist=2.8)

# ---------------- 21 FIREWORK (2.6 s): close on his right hand: he sets a rocket on the table, it launches at once (MC "use"); the camera
# pulls back and tilts up with it; it bursts low over the party, everyone looks up
f = S("firework")
show_item(ROCKET_H, f, f + 16)
hero.key(f, arm_r=A_REST, arm_l=L_NEAR, head=(-4, 0, 10), body=B_NEAR)
hero.key(f + 3, arm_r=A_REST, head=(10, 0, -22))                        # looks down at the rocket in his hand
hero.key(f + 10, arm_r=(-100, 0, -22), head=(14, 0, -24), body=B_NEAR)  # lifts it a little ...
hero.key(f + 17, arm_r=A_ROCKET, head=(16, 0, -26))                     # ... and sets it down on the table
hero.key(f + 21, arm_r=(-92, 0, -22), head=(14, 0, -24)); hero.key(f + 27, arm_r=(-90, 0, -26), head=(-8, 0, -10)); hero.key(f + 36, arm_r=A_REST, head=(-32, 0, -4))
EVENTS.append((f + 17, "place", None))
firework(f + 25, ROCKET_POS + V((0, 0, 0.18)), (2.7, 0.1, 9.5), f + 48, radius=5.0, f_place=f + 17)
for r_ in (vA, vB, vC):
    r_.key(f + 28, head=(-8, 0, 0)); r_.key(f + 40, head=(-40, 0, 4))
baby.key(f + 30, head=(-40, 0, 0)); cat.key(f + 32, head=(-34, 0, 0))
golem.key(f + 28, head=(-26, 0, 0))
FWA0, FWL0 = V((2.6, -2.6, 3.2)), V((2.65, 0.45, 1.4))       # v4: high front medium (searched: rocket + face in frame, cake 22 %)
FWA1, FWL1 = V((2.4, -3.0, 1.7)), V((2.65, 0.3, 3.6))
ck(f, FWA0, FWL0, 24); ck(f + 25, FWA0 + V((-0.02, 0.04, -0.02)), FWL0, 24)
ck(f + 44, FWA1, FWL1, 18); ck(E("firework"), FWA1 + V((-0.02, -0.03, 0)), FWL1, 18)
CAMS["firework"] = (FWA0, FWL0, 24)
for _q in range(f + 24, E("firework") + 1):
    SHUTTER[_q] = 0.03                                                   # v4b: the fast tilt smeared the stars into rain streaks
shot_lights("firework", V((2.6, 0.4, 1.5)), FWA0, side=1, kmul=0.9, rmul=0.8, dist=2.2)

# ---------------- 22 FINAL (4 s, rock steady, eases onto the hook's framing): candle light, his smile, the poppy, the baby beside him
f = S("final")
snap(hero, f, loc=HERO_SEAT, yaw=0)
sit_pose(hero, f, body=B_NEAR, head=(10, 0, -55), arm_l=L_NEAR, arm_r=A_REST)
face(f, "smile"); eyes(f, 2.0); eyeglow(f, 0.8)
hero.key(f + 50, head=(12, 0, -58)); hero.key(f + 84, head=(2, 0, -24)); hero.key(E("final"), head=(-2, 0, -8))
snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-30, 0, 0), head=(-22, 0, 40))
baby.key(f + 46, head=(-24, -12, 42)); baby.key(f + 90, head=(-24, -12, 42))
snap(golem, f, loc=GOLEM_STAND, yaw=GOLEM_YAW); rest(golem, f, arm_r=(-18, 0, 4), head=(16, 0, 0))
for r_ in (vA, vB, vC):
    r_.key(f, head=(-4, 0, 0))
cat.key(f, head=(0, 0, 0))
FA0, FL0 = hfcam((2.5, 0.8, 1.6), 235, 2.6, 30, dz=0.9)              # v4: close on him + the baby from his right-front ...
shot("final", FA0, FL0, FIN_A, FIN_L, lens0=30, lens1=26)
ck(f + 44, FA0 + V((0.03, -0.06, 0.02)), FL0, 30)                       # ... hold the smile, then ease back to the hook framing
_fm = 0.4                                                                # v4b: mid key pulled back away from the cake and up, wide lens:
_fmA = FA0.lerp(FIN_A, _fm); _fmD = V((_fmA.x - 3.0, _fmA.y - 0.0, 0)).normalized()   # the cake stays <= ~33 % of the width during the move (was 45 %)
ck(f + 80, _fmA + _fmD * 1.5 + V((0, 0, 0.5)), FL0.lerp(FIN_L, _fm), 22)
ck(E("final") - 10, FIN_A, FIN_L, 26)                                    # settles on the hook framing (loop)
shot_lights("final", HEAD_C, FIN_A, side=1, kmul=0.7, rmul=0.8, subj2=BABY_HEAD, r2mul=0.5)
lkey(TABLE_POOL, f, 26)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))

# ================================================================== rain: drop streaks near any camera (they read as big white bars)
CAM_PTS = []
for n_, (a_, la_, l_) in CAMS.items():
    CAM_PTS.append(V(a_))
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
face_cam(FLINT, [(S("hook"), E("hook")), (S("snuff"), E("snuff")), (S("relight"), E("relight"))])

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
            [c for h in DOOR_OB.values() for c in h.children] + [BREAD_T]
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
            T[gname] = [(o, tree(o, 0.94)) for o in vv]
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
mc.setup_render(preview=False, samples=40)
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
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f); sc.render.motion_blur_shutter = SHUTTER.get(f, 0.3)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
