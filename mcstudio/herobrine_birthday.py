"""Nobody Came to Herobrine's Birthday - wordless Minecraft short, 42 s, 1260 frames @ 30 fps, 1080x1920.
Script: /workspace/work/herobrine_birthday_script.md, storyboard /workspace/work/herobrine_birthday_storyboard.md.
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 10 spp). PREVIEW=2 -> animatic res, only frames in hb_frames.json.
PREVIEW=3 -> clip audit. PREVIEW=4 -> stills (hb_stills.json) at 1080x1920.
World (1 block = 1 m, cell (i,j,k) = [i-.5,i+.5]x[j-.5,j+.5]x[k,k+1], ground top z=0):
  HILL: trapdoor table on cells x 1..7, y 0 (top z 1.0); candle cakes on x 1..6. Herobrine's oak-stair chair at the head (0,0) facing +X.
  Guest chairs (2..6,-1) facing +Y. North walkway y ~0.7. RIVER y -10.5..-5.5 (water z -0.3). BRIDGE x 2..5.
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

SHOT_LIST = [("hook", 60), ("wide", 60), ("look", 15), ("shut1", 30), ("shut2", 45), ("clock", 45), ("clockcu", 45),
             ("trader", 48), ("vanish", 42), ("eat", 45), ("snuff", 35), ("dark", 40), ("door", 30), ("back", 30),
             ("run", 40), ("bread", 28), ("breadin", 22), ("lift", 60), ("baby", 30), ("doors", 20), ("doorsB", 20), ("golem", 35), ("sit", 45),
             ("relight", 45), ("relight2", 45), ("clear", 45), ("stars", 45), ("poppy", 45), ("firework", 45), ("final", 120)]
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
CLEAR_SHOTS = ("clear", "stars", "poppy", "firework", "final")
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
# puddles on the hill: dark glossy patches that pick up candle and lantern light
PUDDLE = flat_mat("Puddle", (0.05, 0.06, 0.09), rough=0.04)
for (px_, py_, sx_, sy_) in ((-1.2, -2.3, 1.4, 0.9), (2.6, -3.1, 1.1, 0.7), (5.4, -2.6, 1.6, 0.8), (3.4, -4.4, 0.9, 1.3),
                              (0.4, 1.6, 1.2, 0.7), (4.6, 1.9, 1.5, 0.6), (8.6, -1.0, 0.9, 1.1), (3.5, -11.3, 1.4, 0.6),
                              (-2.6, -11.2, 1.8, 0.5), (8.8, -11.0, 1.2, 0.6)):
    plane("Puddle", px_ - sx_ / 2, py_ - sy_ / 2, px_ + sx_ / 2, py_ + sy_ / 2, 0.004, PUDDLE)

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
TABLE_X = range(1, 8)
CAKE_X = [1, 2, 3, 4, 5, 6]            # 1 = Herobrine's, 2..6 = the guests'
GUEST_X = [2, 3, 4, 5, 6]
mb = MB("Furniture")
for x in TABLE_X:
    mb.add((x, 0, 0), TD_TOP)
for x in (1, 7):
    mb.add((x, 0, 0), [((6, 0, 6), (10, 13, 10), faces_all(M_OAK))])
mb.add((0, 0, 0), STAIRS, rot=stair_rot("+X"))
for x in GUEST_X:
    mb.add((x, -1, 0), STAIRS, rot=stair_rot("+Y"))
# lantern posts at the corners of the party, bridge rails
LANTERN_POSTS = [(-1, -2), (8, -2), (-1, 2), (8, 2)]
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
    m1 = MB(f"Cake{x}"); m1.add(cell, cake_elems(0)); d["full"] = m1.build()
    if x == 1:
        m2 = MB(f"Cake{x}_bit"); m2.add(cell, cake_elems(1)); d["bit"] = m2.build()
    c1 = MB(f"Candle{x}"); c1.add(cell, candle_elems(M_CANDLE)); d["off"] = c1.build()
    c2 = MB(f"CandleLit{x}"); c2.add(cell, candle_elems(M_CANDLE_LIT)); d["on"] = c2.build()
    fl = sprite(f"Flame{x}", FLAME_MAT, 0.16)
    fl.location = (x, 0, 1.0 + 15.5 / 16 + 0.05)
    d["flame"] = fl
    lt = mc.point_light((x, 0.0, 2.08), energy=0, color=mc.srgb((1.0, 0.62, 0.28)), name=f"CandleL{x}", size=0.06)
    d["light"] = lt
    d["tip"] = V((x, 0, 1.0 + 15 / 16))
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
    if "bit" in d:
        hide(d["bit"], 0, True)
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
    # sad: brows slant up toward the middle, big frown (arch) with the corners dropping to row 15
    "sad": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS", 13: ".S....S.", 14: "SSMMMMSS", 15: "SMSSSSMS"}),
    # soft: both brows raised high, small round open mouth (surprise / tenderness)
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSMMSSS", 15: "SSSMMSSS"}),
    # smile: relaxed raised brows, wide U smile with teeth (corners up on row 13)
    "smile": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: ".M....M.", 14: "SSMTTMSS", 15: "SSSMMSSS"}),
})
def face(f, which=None):
    for k_, s_ in HERO_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)

baby = mc.villager("Baby", baby=True, profession=None)
vA = mc.villager("VillagerA", profession="farmer")
vB = mc.villager("VillagerB", profession="librarian")
vC = mc.villager("VillagerC", profession="cleric")
for v_ in (vA, vB, vC):
    v_.root.scale = (0.94,) * 3           # heads clear the 2-block doors
_TRADER = dict(mc.VILLAGER)
_TRADER["head"] = {"pivot": (0, 0, 0), "parent": "body", "boxes": mc.VILLAGER["head"]["boxes"] +
                   [{"box": (-4, -10, -4, 8, 10, 8), "uv": (32, 0), "inflate": 0.51, "overlay": True}]}
_tm_ = mc.material(["entity/wandering_trader/wandering_trader.png"], alpha=True)
trader = mc.Rig("Trader", _TRADER, _tm_, 64, 64, overlay_mat=_tm_)
trader["arms"].rotation_euler.x = R(-43)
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
            rot, d = (0, 0, 0), (0, 0, 0)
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
BREAD_B = item_obj("BreadBaby", "item/bread.png", 0.04); BREAD_B.parent = B_SOCK
BREAD_T = item_obj("BreadTable", "item/bread.png", 0.022)                          # the bread laid on the table
T_SOCK = socket(trader, "arms", "TraderArms", (0, -3.2, -3.5), (0, 0, 0))
POTION = item_obj("Potion", "item/potion.png", 0.026); POTION.parent = T_SOCK
POTION_L = item_obj("PotionLiquid", "item/potion_overlay.png", 0.026, grip=None, tint=(0.88, 0.9, 0.96)); POTION_L.parent = T_SOCK
POTION_L.location = (0, -0.002, 0)
G_SOCK = socket(golem, "arm_r", "GolemHand", (0, -3.6, -27.0), (0, 0, 0))
POPPY_G = item_obj("PoppyGolem", "block/poppy.png", 0.04, grip=(7.5, 14.0)); POPPY_G.parent = G_SOCK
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
HERO_SEAT = V((0.15, 0.0, SEAT_Z + 0.185 - 0.75))
def guest_seat(x):
    return V((x, -0.76, SEAT_Z + 0.17 - 0.705))
BABY_SPOT = V((2.0, -0.74, SEAT_Z))             # stands on the step of chair 2
CAT_SPOT = V((4.0, -1.25, 1.07))                 # sits on top of the backrest of chair 4
def sit_pose(rig, f, splay=14, **extra):
    kw = {"leg_r": (-84, 0, -splay), "leg_l": (-84, 0, splay)}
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
moon_disc = sprite("MoonDisc", MOON_MAT, 16.0)
moon_disc.location = V((3, 0, 0)) + V((-0.62, -0.78, 0)) * 150 + V((0, 0, 82))

# flat Minecraft cloud layer: during rain it covers everything (COVER=1); the halves slide apart when the sky clears
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cn_ = CLOUD.node_tree.nodes; cl_ = CLOUD.node_tree.links
cb = cn_["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.3, 0.32, 0.38)), 1)
cb.inputs["Emission Color"].default_value = (*mc.srgb((0.42, 0.45, 0.55)), 1); cb.inputs["Emission Strength"].default_value = 0.16
ct = cn_.new("ShaderNodeTexImage"); ct.image = mc._img("environment/clouds.png"); ct.interpolation = "Closest"
ctc = cn_.new("ShaderNodeTexCoord"); cmp_ = cn_.new("ShaderNodeMapping"); cmp_.inputs["Scale"].default_value = (0.2, 0.2, 1)
cl_.new(ctc.outputs["UV"], cmp_.inputs[0]); cl_.new(cmp_.outputs[0], ct.inputs[0])
COVER = cn_.new("ShaderNodeValue"); COVER.outputs[0].default_value = 1.0
cmax = cn_.new("ShaderNodeMath"); cmax.operation = "MAXIMUM"
cl_.new(ct.outputs["Color"], cmax.inputs[0]); cl_.new(COVER.outputs[0], cmax.inputs[1])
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
for _ in range(70):                                            # table top + cakes
    x = _rs.uniform(0.6, 7.4); y = _rs.uniform(-0.45, 0.45)
    z = 1.5 if (round(x) in CAKE_X and abs(x - round(x)) < 0.42 and abs(y) < 0.42) else 1.0
    if not (round(x) == 1 and z == 1.5):
        _sp.append((x, y, z))
for _ in range(36):                                            # chair steps + backrests
    x = _rs.choice(GUEST_X) + _rs.uniform(-0.4, 0.4); y = _rs.uniform(-1.45, -0.55)
    _sp.append((x, y, 1.0 if y < -1.0 else 0.5))
for _ in range(220):                                           # wet grass around the table
    x = _rs.uniform(-4, 11); y = _rs.uniform(-5, 4)
    if not (0.5 < x < 7.5 and -1.5 < y < 0.5):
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
def firework(f_launch, base, apex, f_burst, n=90):
    hide(ROCKET_F, f_launch, False); hide(ROCKET_F, f_burst, True)
    base, apex = V(base), V(apex)
    for k in range(0, f_burst - f_launch + 1):
        t = k / max(1, f_burst - f_launch)
        e = t * t * (3 - 2 * t) * 0.35 + t * 0.65
        okey(ROCKET_F, f_launch + k, loc=base.lerp(apex, e), rot=(0, 0, k * 25))
        if k % 2 == 0:
            o = sprite("Trail", SPARK_SPR[1], 0.12)
            p = base.lerp(apex, e) - V((0, 0, 0.25))
            sprite_path(o, [(f_launch + k - 1, p, 0.0), (f_launch + k, p, 1.0), (f_launch + k + 6, p - V((0, 0, 0.3)), 0.0)])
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
            p = apex + d * (7.0 * (1 - math.exp(-t * 3.2))) + V((0, 0, -1.6 * t * t))
            keys.append((f_burst + k, p, (1.0 - k / 50) * (0.7 + 0.5 * ((i + k) % 2))))
        keys.append((f_burst + 48, keys[-1][1], 0.0))
        sprite_path(o, keys)
    FW_LIGHT.location = apex
    c_ = cut_after(f_burst)                     # the flash must die at the cut (v1 lit the final's first frames like daylight)
    for ff, e in ((f_burst - 1, 0), (f_burst, 60000), (f_burst + 5, 22000), (min(f_burst + 13, c_ - 1), 3000), (c_ - 1, 1500), (c_, 0)):
        lkey(FW_LIGHT, ff, e)
    EVENTS.append((f_burst, "fw_blast", None))

# ================================================================== per-shot key / rim / fill (keyed constant per shot)
def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
# soft cold sky bounce over the hill + warm pool over the table (candles alone are too small at 10 spp)
SKY_FILL = area("SkyFill", (3.5, 1.0, 9.0), 14.0, 160, (0.45, 0.55, 0.85), look=(3.5, 0.0, 0.0))
TABLE_POOL = area("TablePool", (3.5, 0.0, 3.2), 6.0, 40, (1.0, 0.66, 0.36), look=(3.5, 0.0, 0.0))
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
def ck(f, loc, look, lens=None, interp="BEZIER"):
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

# ================================================================== positions
HEAD_C = V((0.32, 0.0, 1.62))                  # Herobrine's face (seated)
WALK_Y = 0.72 
LANE_Y = 0.95                                  # north walkway (in front of the table's north edge)
BREAD_POS = V((0.63, -0.24, 1.0 + 0.012))       # in the bite gap of his cake, the bite faces him (west side)
FIN_A, FIN_L = V((2.3, 1.55, 2.15)), V((0.6, 0.3, 1.35))      # shot 1 start == final frame (loop)
def guest_head(x):
    return V((x, -0.76, 1.62))

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=90); sit_pose(hero, 0, body=(8, 0, 0), head=(6, 0, 0))
face(0, None); eyes(0, 7.0); eyeglow(0, 2.0)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(0, -13.5, 0), yaw=180)
root(vA, 0, loc=(-6, -13.6, 0), yaw=180); root(vB, 0, loc=(6, -12.85, 0), yaw=180); root(vC, 0, loc=(12, -12.75, 0), yaw=180)
root(cat, 0, loc=(0.6, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(9.0, -3.2, 0), yaw=270); root(llama1, 0, loc=(10.8, -3.0, 0), yaw=270); root(llama2, 0, loc=(12.6, -3.3, 0), yaw=270)
for x in GUEST_X:
    pass
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True); hide(moon_disc, S("clear") + 20, False)
hide(RAIN2, 0, True)
show_item(FLINT, 0, S("clock") + 11)
lkey(TABLE_POOL, 0, 40)
EVENTS.append((0, "rain_start", None))

def hero_breathe(f0, f1, base_body=8, amp=1.5, period=60):
    for f in range(f0, f1, period // 2):
        k = ((f - f0) // (period // 2)) % 2
        hero.key(f, body=(base_body + (amp if k else 0), 0, 0))

# ---------------- 1 HOOK: darkness + rain, two glowing eyes; flint and steel lights his candle; the flame reveals his face
f = S("hook")
A1, L1 = push(FIN_A, FIN_L, 0.30)
shot("hook", FIN_A, FIN_L, A1, L1, lens0=28)
shot_lights("hook", HEAD_C, FIN_A, side=1, kmul=0.0, rmul=0.7, fmul=0.3)
hero.key(f, body=(12, 0, 0), head=(-6, 0, 6), arm_r=(-128, 0, 24), arm_l=(-24, 0, 0))
hero.key(f + 7, arm_r=(-136, 0, 22))                      # wind up
hero.key(f + 10, arm_r=(-146, 0, 26))                     # strike
sparks(f + 10, CAKES[1]["tip"] + V((-0.12, -0.08, 0.06)), n=10)
EVENTS.append((f + 10, "ignite", {"x": 1}))
candle(1, f + 12, True)
hero.key(f + 16, arm_r=(-128, 0, 22))
hero.key(f + 30, body=(10, 0, 0), arm_r=(-50, 0, 8), head=(-8, 0, 4))     # draws the hand back, keeps staring at the flame
hero.key(f + 54, body=(9, 0, 0), arm_r=(-34, 0, 6), head=(-8, 0, 3))
lkey(TABLE_POOL, f, 0.0); lkey(TABLE_POOL, f + 11, 0.0); lkey(TABLE_POOL, f + 20, 14.0)
for x in GUEST_X:                                         # the guest candles are lit before the film starts (seen in the wide)
    candle(x, S("wide"), True)
    hide(CAKES[x]["on"], 0, True); hide(CAKES[x]["off"], 0, False)

# ---------------- 2 WIDE: long table in the rain, 5 empty chairs, lit candle cakes, Herobrine alone at the head
f = S("wide")
WA, WL = V((7.4, 3.2, 3.4)), V((1.6, -0.2, 1.0))
shot("wide", WA, WL, WA + V((-0.2, -0.1, -0.06)), WL, lens0=26)
shot_lights("wide", HEAD_C, WA, side=1, kmul=0.9, rmul=0.9, fmul=0.6, dist=2.4)
lkey(TABLE_POOL, f, 40)
hero.key(f, body=(6, 0, 0), head=(4, 0, -8), arm_r=(-22, 0, 2), arm_l=(-22, 0, 0))
hero.key(f + 30, head=(2, 0, -24))                       # looks down the path toward the village (hoping)
hero.key(f + 58, head=(2, 0, -26))

# ---------------- 3 LOOK: rim-lit over his shoulder: he turns his head toward the village across the river
f = S("look")
hero.key(f, head=(2, 0, -26), body=(6, 0, 0))
hero.key(f + 9, head=(-2, 0, -60), body=(6, 0, -6))                 # turns to the lit windows (eased, body follows)
hero.key(E("look"), head=(-3, 0, -63), body=(6, 0, -7))
LKA, LKL = V((1.62, -0.85, 1.85)), V((0.4, -0.08, 1.6))
shot("look", LKA, LKL, *push(LKA, LKL, 0.06), lens0=30)
shot_lights("look", HEAD_C, LKA, side=-1, kmul=1.0, rmul=1.4, fmul=1.0, dist=1.6)
def key_light(n, loc, tgt, energy, color, size=45, o=None):
    """extra hand-placed key for one shot (keyed constant on its first frame)."""
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
key_light("look", HEAD_C + V((-0.9, 0.8, 0.6)), HEAD_C, 90, (0.62, 0.74, 1.0), o=RIM2)    # cold rim on the hair edge   # cold kicker on cheek + hair edge

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks straight at him, frowns, shuts the trapdoor
def window_villager(r_, n, wx, look_yaw, t_look, t_away):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -11.86, 0), yaw=180)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 26, 5, 15)
SH1_L = V((6.0, -11.8, 1.66)); SH1_A = SH1_L + V((-0.447, 0.894, 0)) * 4.6 + V((0, 0, 0.12))
shot("shut1", SH1_A, SH1_L, SH1_A + V((0.06, -0.12, 0)), SH1_L, lens0=75)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((5.2, -10.3, 2.45)), SH1_L, 95, (0.85, 0.9, 1.0))
shutter("H3_6", f + 17)
hero.key(f, head=(-3, 0, -63))

# ---------------- 3b SHUT2: same POV idea on H4: villager C looks, turns away, shuts its trapdoor too
f = S("shut2")
window_villager(vC, "shut2", 12.0, 25, 8, 22)
SH2_L = V((12.0, -11.8, 1.62)); SH2_A = SH2_L + V((-0.42, 0.907, 0)) * 4.9 + V((0, 0, 0.16))
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.1, -0.1, 0)), SH2_L, lens0=72)
shot_lights("shut2", SH2_L, SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((11.3, -10.3, 2.45)), SH2_L, 95, (0.85, 0.9, 1.0))
shutter("H4_12", f + 25)

# ---------------- 4a CLOCK: he swaps the flint and steel for a clock and looks at it
f = S("clock")
eyes(f - 1, 7.0); eyes(f, 3.2); eyeglow(f - 1, 2.0); eyeglow(f, 1.0)          # close-ups: less bloom so the face acts
hide(vC, f, True)
hero.key(f, head=(-2, 0, -50), body=(6, 0, 0), arm_r=(-22, 0, 2), arm_l=(-22, 0, 0))
hero.key(f + 6, head=(10, 0, -6))
hero.key(f + 8, arm_r=(-14, 0, 2))                        # hotbar dip
hero.key(f + 14, arm_r=(-22, 0, 4))
for q, o in enumerate(CLOCKS):
    hide(o, f + 12 if q == 0 else 0, q != 0 or False)
hide(CLOCKS[0], 0, True); hide(CLOCKS[0], f + 12, False)
EVENTS.append((f + 12, "swap", None))
hero.key(f + 20, arm_r=(-60, 0, -45), head=(6, 0, -30), body=(6, 0, 0))   # brings it up beside the cake (eased, overlaps the head)
hero.key(f + 28, arm_r=(-110, 0, -40), head=(7, 0, -44), body=(5, 0, 0))
hero.key(f + 44, arm_r=(-111, 0, -40), head=(8, 0, -48))
CLOCK_P = V((0.8, -0.7, 1.5)); FACE_P = V((0.52, -0.15, 1.53))
CA_, CL_ = V((2.25, -1.05, 2.0)), V((0.62, -0.36, 1.5))
shot("clock", CA_, CL_, CA_ + V((-0.06, -0.02, 0)), CL_, lens0=26)
shot_lights("clock", HEAD_C, CA_, side=-1, kmul=1.0, rmul=1.2)
CC_A, CC_L = V((1.62, -1.12, 2.08)), V((0.55, -0.45, 1.56))
shot("clockcu", CC_A, CC_L, *push(CC_A, CC_L, 0.08), lens0=30)
shot_lights("clockcu", V((0.62, -0.4, 1.55)), CC_A, side=-1, kmul=0.9, rmul=1.2)

# ---------------- 4b CLOCKCU: insert on the clock in his hand, the hands turning: time passes; the rain gets heavier
f = S("clockcu")
hero.key(f, arm_r=(-111, 0, -40), head=(8, 0, -48), body=(5, 0, 0))
hero.key(f + 20, arm_r=(-112, 0, -40), head=(9, 0, -48))
hero.key(E("clockcu"), arm_r=(-110, 0, -39), head=(11, 0, -46), body=(6, 0, 0))     # sinks a little as time passes
step_ = 3
for k, ff in enumerate(range(f, E("clockcu") + 1, step_)):
    q = (k + 1) % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
hide(RAIN2, f, False)
EVENTS.append((f, "rain_heavy", None))
bolt(f + 28, (38, 40, 0), height=60, life=2, seed=3, flash=7000)
sky_key(f + 27, strength=1.0); sky_key(f + 28, strength=2.6); sky_key(f + 31, strength=1.0)
lkey(TABLE_POOL, f, 26)

# ---------------- 5a TRADER: a wandering trader and his llamas pass below; he stops and stares; Herobrine looks up, hopeful
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
TR_STOP = V((3.1, -3.25, 0))
walk(trader, f, f + 30, (7.4, -3.25, 0), TR_STOP, yaw=270, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 32, (9.2, -3.05, 0), (5.0, -3.1, 0), yaw=270)
quad_walk(llama2, f, f + 34, (11.0, -3.35, 0), (6.8, -3.35, 0), yaw=270)
root(trader, f + 36, yaw=near(270, yaw_to(TR_STOP, HEAD_C)))
trader.key(f + 30, head=(0, 0, 0)); trader.key(f + 38, head=(-8, 0, 20))
hero.key(f, arm_r=(-22, 0, 2), head=(20, 0, -4), body=(10, 0, 0))
hero.key(f + 26, head=(16, 0, -30))
hero.key(f + 38, head=(-4, 0, -50), body=(4, 0, -4))                # lifts his head toward the trader: maybe a guest?
TA_, TL_ = V((3.2, 6.4, 5.4)), V((2.6, -2.2, 0.7))
shot("trader", TA_, TL_, TA_ + V((-0.2, -0.1, -0.05)), TL_, lens0=24)
shot_lights("trader", V((3.6, -3.2, 1.5)), TA_, side=-1, kmul=0.8, rmul=1.0, subj2=HEAD_C, r2mul=0.6, dist=2.6)

# ---------------- 5b VANISH: he drinks an invisibility potion and vanishes; the llamas look at the empty air
f = S("vanish")
show_item(POTION, f + 4, f + 22); show_item(POTION_L, f + 4, f + 16)
trader.key(f, head=(-8, 0, 20), arms=(0, 0, 0))
trader.key(f + 3, head=(-2, 0, 12))                                      # glances down at the bottle (anticipation)
trader.key(f + 5, arms=(-40, 0, 0), head=(4, 0, 6))
trader.key(f + 9, arms=(-84, 0, 0), head=(-10, 0, 4))
trader.key(f + 13, arms=(-108, 0, 0), head=(-26, 0, 2))                  # tips it back (head leads, arms follow)
trader.key(f + 17, arms=(-116, 0, 0), head=(-36, 0, 0))
trader.key(f + 21, arms=(-112, 0, 0), head=(-33, 0, 0))
EVENTS.append((f + 12, "drink", None))
swirl(f + 14, TR_STOP + V((0, 0, 0.1)), n=16, dur=24)
hide(trader, f + 22, True)
EVENTS.append((f + 22, "vanish", None))
llama1.key(f + 22, head=(0, 0, 0)); llama1.key(f + 28, head=(10, 0, -25))
llama2.key(f + 24, head=(0, 0, 0)); llama2.key(f + 30, head=(6, 0, 20))
quad_walk(llama1, f + 32, E("vanish"), (5.0, -3.1, 0), (4.2, -3.1, 0), yaw=270, head=(10, 0, -10))
TRH = TR_STOP + V((0, 0, 1.6))
VA_, VL_ = fcam(TRH, 128, 2.5, 24, dz=0.0, look_dz=-0.15)
shot("vanish", VA_, VL_, VA_ + V((0.04, -0.04, 0)), VL_, lens0=24)
shot_lights("vanish", TRH, VA_, side=1, kmul=1.0, rmul=1.0)

# ---------------- 6a EAT: his head drops; he eats one slice of his own cake; his candle pops off and is picked up
f = S("eat")
hide(llama1, f, True); hide(llama2, f, True)
face(f, None); face(f + 8, "sad")
eyes(f, 3.2); eyes(f + 20, 2.2); eyeglow(f, 1.0); eyeglow(f + 20, 0.7)
hero.key(f, head=(-2, 0, -44), body=(4, 0, -4), arm_r=(-22, 0, 2))
hero.key(f + 6, head=(4, 0, -30))
hero.key(f + 18, head=(12, 0, -4), body=(6, 0, 0))                  # slow drop
hero.key(f + 16, arm_r=(-22, 0, 2))
hero.key(f + 23, arm_r=(-74, 0, 14), body=(10, 0, 0))              # reaches into the cake
hide(CAKES[1]["full"], f + 24, True); hide(CAKES[1]["bit"], f + 24, False)
candle_gone(1, f + 24)
burst(f + 24, V((0.62, 0.0, 1.45)), 7, CRUMB_MAT, spread=0.3, up=0.6, size=0.03, life=12, floor=1.0)
show_item(CANDLE_ITEM, f + 24, f + 29)
_cp = CAKES[1]["tip"] - V((0, 0, 0.2))
okey(CANDLE_ITEM, f + 24, loc=_cp, rot=(0, 0, 0)); okey(CANDLE_ITEM, f + 26, loc=_cp + V((0, 0, 0.18)), rot=(0, 0, 60))
okey(CANDLE_ITEM, f + 28, loc=V((0.4, 0.0, 1.2)), rot=(0, 0, 120), scale=1.0); okey(CANDLE_ITEM, f + 29, scale=0.3)
EVENTS.append((f + 27, "pop", None))
hero.key(f + 30, arm_r=(-124, 0, 12), head=(8, 0, 0))              # to his mouth
for k in (30, 36, 42):
    burst(f + k, HEAD_C + V((0.3, -0.02, -0.12)), 4, CRUMB_MAT, spread=0.25, up=0.5, size=0.025, life=10, floor=1.0)
    EVENTS.append((f + k, "eat", None))
hero.key(f + 38, arm_r=(-120, 0, 12), head=(10, 0, 0))
hero.key(f + 44, arm_r=(-60, 0, 10), head=(14, 0, 0))
EA_, EL_ = V((1.62, -0.42, 1.88)), V((0.5, -0.08, 1.52))
shot("eat", EA_, EL_, *push(EA_, EL_, 0.06), lens0=26)
shot_lights("eat", HEAD_C, EA_, side=-1, kmul=0.8)

def side_step(f0, x, y0, y1, ya, yb):
    """a small step (with a turn) between the walking lane and the reach stance at the table edge."""
    root(hero, f0, loc=(x, y0, 0), yaw=ya); root(hero, f0 + 4, loc=(x, y1, 0), yaw=yb)
    hero.key(f0 + 2, leg_r=(-14, 0, 0), leg_l=(10, 0, 0)); hero.key(f0 + 4, leg_r=(0, 0, 0), leg_l=(0, 0, 0))

# ---------------- 6b SNUFF: he walks the north side and pinches out the guests' candles with an empty hand
f = S("snuff")
snap(hero, f, loc=(2.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(10, 0, 0), head=(24, 0, 0))
hero.key(f, arm_r=(-90, 0, 6))
hero.key(f + 5, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(2, f + 6, False, snd="extinguish"); smoke(f + 6, CAKES[2]["tip"] + V((0, 0, 0.08)))
hero.key(f + 10, arm_r=(-20, 0, 0), body=(8, 0, 0))
side_step(f + 10, 2.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 15, f + 25, (2.25, LANE_Y, 0), (3.25, LANE_Y, 0), yaw=90, period=22, amp=18, bob=0.02, lean=8, head=(26, 0, 0))
side_step(f + 26, 3.25, LANE_Y, WALK_Y, 90, 0)
hero.key(f + 28, arm_r=(-40, 0, 0), body=(10, 0, 0), head=(26, 0, 0))
hero.key(f + 32, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(3, f + 33, False, snd="extinguish"); smoke(f + 33, CAKES[3]["tip"] + V((0, 0, 0.08)))
hero.key(E("snuff"), arm_r=(-140, 0, 6))
SNA, SNL = V((-0.25, 0.25, 1.95)), V((2.7, 0.4, 1.6))
shot("snuff", SNA, SNL, SNA + V((0.12, 0, 0)), SNL + V((0.4, 0, 0)), lens0=30)
shot_lights("snuff", V((2.3, WALK_Y, 1.55)), SNA, side=-1, kmul=0.9, rmul=1.0)

# ---------------- 6c DARK: the last candles go out; lightning; the darkest frame
f = S("dark")
candle(4, f, False)
snap(hero, f, loc=(5.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(7, 0, 0), head=(16, 0, 0), arm_r=(-90, 0, 6))
hero.key(f + 4, arm_r=(-150, 0, 6), body=(7, 0, 0))
candle(5, f + 5, False, snd="extinguish"); smoke(f + 5, CAKES[5]["tip"] + V((0, 0, 0.08)))
hero.key(f + 8, arm_r=(-30, 0, 0))
side_step(f + 7, 5.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 12, f + 19, (5.25, LANE_Y, 0), (6.25, LANE_Y, 0), yaw=90, period=20, amp=16, bob=0.02, lean=6, head=(22, 0, 0))
side_step(f + 20, 6.25, LANE_Y, WALK_Y, 90, 0)
hero.key(f + 21, arm_r=(-60, 0, 0)); hero.key(f + 25, arm_r=(-150, 0, 6), body=(7, 0, 0), head=(16, 0, 0))
candle(6, f + 26, False, snd="extinguish"); smoke(f + 26, CAKES[6]["tip"] + V((0, 0, 0.08)))
hero.key(f + 31, arm_r=(-6, 0, 0), body=(6, 0, 0), head=(26, 0, 0))
hero.key(E("dark"), arm_r=(-4, 0, 0), head=(28, 0, 0))
bolt(f + 30, (-6.0, 13.0, 0), height=50, life=2, seed=7, flash=2500, sun=3.6, sun_rot=(40, 0, 225))
sky_key(f + 29, strength=1.0); sky_key(f + 30, strength=2.0); sky_key(f + 31, strength=1.15); sky_key(f + 32, strength=1.7)
sky_key(f + 33, strength=1.0)
shake(f + 30, n=5, amt=0.06)
lkey(TABLE_POOL, f, 26); lkey(TABLE_POOL, f + 26, 4.0)
DKA, DKL = V((10.2, -5.6, 5.6)), V((4.4, 0.4, 0.9))
shot("dark", DKA, DKL, DKA + V((0.1, -0.1, 0.12)), DKL, lens0=22)
shot_lights("dark", V((5.4, WALK_Y, 1.5)), DKA, side=1, kmul=0.6, rmul=1.2, dist=2.6)

# ---------------- 7a DOOR: across the river, a door creaks open; a tiny figure
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("breadin") - 1)
root(baby, f, loc=(0, -13.2, 0), yaw=180); rest(baby, f)
door("H2", f + 3, True, dur=8)
walk(baby, f + 10, E("door"), (0, -13.2, 0), (0, -12.0, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-55, 0, 0))
lkey(INTERIOR["H2"], f, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((1.6, -4.3, 1.25)), V((0.0, -11.8, 0.95))
shot("door", DRA, DRL, DRA + V((-0.05, -0.12, 0)), DRL, lens0=50)
shot_lights("door", V((0.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)

# ---------------- 7b BACK: he walks back to his seat, head down; he does not look up
f = S("back")
snap(hero, f, loc=(4.2, LANE_Y, 0), yaw=270)
walk(hero, f, E("back"), (4.2, LANE_Y, 0), (3.1, LANE_Y, 0), yaw=270, period=26, amp=16, bob=0.02, lean=10, head=(34, 0, 0))
BKA, BKL = V((0.2, 2.0, 1.75)), V((3.6, WALK_Y, 1.35))
shot("back", BKA, BKL, BKA + V((0.15, -0.02, 0)), BKL, lens0=32)
shot_lights("back", V((3.5, WALK_Y, 1.5)), BKA, side=-1, kmul=0.6, rmul=1.2)

# ---------------- 8a RUN: the baby runs through the rain across the bridge, bread in its arms
f = S("run")
snap(baby, f, loc=(3.5, -10.5, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.5, 0), (3.5, -5.8, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-55, 0, 0)); baby.key(E("run"), arms=(-55, 0, 0))
RNA, RNL = V((3.2, -4.4, 0.55)), V((3.5, -8.5, 0.8))
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -7.0, 0.7)), lens0=24)
shot_lights("run", V((3.5, -8.0, 0.6)), RNA, side=1, kmul=0.8, rmul=1.2)
# Herobrine got back to his seat during the run
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(6, 0, 0), head=(22, 0, 0), arm_r=(-14, 0, 0), arm_l=(-14, 0, 0))

# ---------------- 8b BREAD: seen from across the table (high, his side): the baby walks up to him and lifts the bread (face to camera)
f = S("bread")
BB0, BB1 = V((2.55, -2.95, 0)), V((0.62, -0.9, 0))
snap(baby, f, loc=BB0, yaw=near(180, yaw_to(BB0, BB1)))
walk(baby, f, f + 13, BB0, BB1, period=8, amp=36, arms=False, bob=0.04)
_yh = near(yaw_of(baby), yaw_to(BB1, HEAD_C)); _yc = near(_yh, yaw_to(BB1, BREAD_POS))
root(baby, f + 13, loc=BB1, yaw=near(yaw_of(baby), yaw_to(BB0, BB1)))
root(baby, f + 16, loc=BB1, yaw=_yh)                                      # stops at his knee, turns up to him
baby.key(f, arms=(-55, 0, 0)); baby.key(f + 13, arms=(-55, 0, 0), head=(-10, 0, 0))
baby.key(f + 18, head=(-30, 0, 6))                                        # looks up at his face (held)
baby.key(f + 21, head=(-30, 0, 4))
root(baby, f + 21, loc=BB1, yaw=_yh); root(baby, f + 25, loc=BB1, yaw=_yc)
baby.key(f + 24, arms=(-110, 0, 0), head=(-18, 0, 0))                     # turns to the cake and lifts the bread
baby.key(f + 27, arms=(-150, 0, 0), head=(-24, 0, 0))
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
hero.key(E("bread"), body=(6, 0, 0), head=(22, 0, 0))
BRA, BRL = V((-0.78, -0.5, 1.2)), V((1.45, -1.95, 0.62))
shot("bread", BRA, BRL, BRA + V((0.0, 0.0, 0.05)), V((0.8, -1.2, 0.68)), lens0=27, lens1=23)
shot_lights("bread", V((0.9, -1.2, 0.8)), BRA, side=1, kmul=1.2, rmul=1.0, subj2=HEAD_C, r2mul=0.8)
key_light("bread", V((-0.3, -1.4, 1.9)), V((1.0, -1.3, 0.7)), 70, (1.0, 0.8, 0.6), o=FILL)   # warm table-side fill on the baby's face
lkey(TABLE_POOL, f, 14.0)

# ---------------- 8c BREADIN: insert: the little hands push the bread up into the gap the missing slice left
f = S("breadin")
hop(baby, f - 1, BB1, BB1, h=0.16, dur=6)
baby.key(f + 2, arms=(-158, 0, 0), head=(-26, 0, 0))
hide(BREAD_T, 0, True); hide(BREAD_T, f, False)
okey(BREAD_T, f, loc=V((0.64, -0.7, 1.34)), rot=(60, 0, 90))
okey(BREAD_T, f + 4, loc=BREAD_POS + V((0.02, -0.2, 0.24)), rot=(75, 0, 90))
okey(BREAD_T, f + 7, loc=BREAD_POS + V((0, 0, 0.03)), rot=(90, 0, 90))
okey(BREAD_T, f + 9, loc=BREAD_POS, rot=(90, 0, 90))
EVENTS.append((f + 7, "place", None))
burst(f + 7, BREAD_POS + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 10, arms=(-60, 0, 0), head=(-14, 0, 0))
BB2 = V((1.3, -1.02, 0))
walk(baby, f + 12, f + 18, BB1, BB2, period=8, amp=30, arms=False)
root(baby, f + 19, yaw=near(yaw_of(baby), 90))
hop(baby, f + 20, BB2, BABY_SPOT, h=0.42, dur=6)
clear_after(baby, f + 26, f + 40)
root(baby, f + 27, loc=BABY_SPOT, yaw=90); root(baby, f + 29, loc=BABY_SPOT, yaw=180)
baby.key(f + 29, head=(-6, 0, 30))
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
BIL = BREAD_POS + V((0.02, -0.06, 0.04)); BIA = V((0.22, -1.28, 2.08))
shot("breadin", BIA, BIL, *push(BIA, BIL, 0.07), lens0=40)
shot_lights("breadin", BREAD_POS, BIA, side=1, kmul=0.9, rmul=0.9)
key_light("breadin", BREAD_POS + V((0.3, -0.9, 0.8)), BREAD_POS, 55, (1.0, 0.8, 0.6), o=FILL)

# ---------------- 9a LIFT: he slowly lifts his head, sees the bread, then the baby (slow push-in)
f = S("lift")
hide(RAIN2, f, True)
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
hero.key(f + 8, head=(22, 0, 0))
hero.key(f + 24, head=(24, 0, -22), body=(6, 0, 0))               # notices the bread
eyes(f + 22, 2.4)
hero.key(f + 34, head=(23, 0, -22))
hero.key(f + 52, head=(2, 0, -26), body=(6, 0, -4))               # lifts his head to the baby
face(f + 30, "soft"); eyes(f + 36, 3.6); eyeglow(f + 36, 1.1)
hero.key(E("lift"), head=(0, 0, -26))
baby.key(f, head=(-6, 0, 30)); baby.key(f + 40, head=(-6, 0, 34))
LFA, LFL = V((1.35, -1.0, 2.05)), V((0.42, -0.08, 1.5))
shot("lift", LFA, LFL, *push(LFA, LFL, 0.2), lens0=24)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)

# ---------------- 9b BABY: the baby tilts its big head at him
f = S("baby")
baby.key(f, head=(-6, 0, 34)); baby.key(f + 8, head=(-10, 18, 36)); baby.key(f + 20, head=(-10, 20, 36))
BYA, BYL = V((1.35, 0.45, 2.25)), V((2.0, -0.65, 1.35))
shot("baby", BYA, BYL, BYA + V((-0.03, -0.03, 0)), BYL, lens0=24)
shot_lights("baby", V((2.0, -0.74, 1.4)), BYA, side=1, kmul=0.9, rmul=1.0)
hero.key(f, head=(0, 0, -26))

# ---------------- 10a DOORS: frontal medium on H3: the door opens and villager B steps out into the rain, looking up at the hill
def door_step(r_, n, hn, p0, p1, d0, look_yaw):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + 4, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))   # looks over toward the table
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (7.15, -12.9, 0), (7.15, -10.85, 0), 1, 24)
hide(vA, f, False); rest(vA, f); snap(vA, f, loc=(-6, -12.9, 0), yaw=180)
door("H1", S("doorsB") + 4, True, dur=7); lkey(INTERIOR["H1"], S("doorsB") + 4, 180); lkey(INTERIOR["H1"], S("doorsB") + 10, 320)
EVENTS.append((S("doorsB") + 9, "hmm", {"rig": "VillagerA"}))
DSA, DSL = V((7.75, -7.55, 1.55)), V((7.0, -11.3, 1.12))
shot("doors", DSA, DSL, DSA + V((-0.05, -0.12, 0)), DSL, lens0=24)
shot_lights("doors", V((7.0, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 10a2 DOORSB: frontal medium on H4: villager C comes out too; the cat's meow from H2 off screen
f = S("doorsB")
door_step(vC, "doorsB", "H4", (13.15, -12.9, 0), (13.15, -10.9, 0), 0, 40)
hide(vB, f, True)
hide(cat, f, False)
snap(cat, f, loc=(0, -12.6, 0), yaw=180)
quad_walk(cat, f + 2, E("doorsB"), (0, -12.6, 0), (0, -10.9, 0), period=10, amp=34)
EVENTS.append((f + 8, "meow", None))
DBA, DBL = V((12.3, -7.7, 1.55)), V((13.0, -11.3, 1.12))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.12, 0)), DBL, lens0=24)
shot_lights("doorsB", V((13.0, -11.0, 1.5)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 10b GOLEM: low and frontal on the open bank: the iron golem steps out of the lane between the houses, poppy held out
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 21)
GOA, GOB = V((3.5, -15.2, 0)), V((3.5, -10.6, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem"), GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-52, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem"), head=(10, 0, -8))
for fs in range(f + 7, E("golem"), 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.4, 0.55)), V((3.5, -11.5, 1.75))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=2.2, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 3800, (0.78, 0.85, 1.0))           # moonlit key from the river side
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 1300, (1.0, 0.72, 0.45), o=FILL)    # warm lantern fill on the shadow side

cam_fill("doors", V((7.6, -8.6, 2.6)), 260); cam_fill("doorsB", V((12.4, -8.7, 2.6)), 260)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 10c SIT: at the table: the guests sit down, the cat hops onto a backrest
f = S("sit")
for r_, x in ((vA, 3), (vB, 5)):
    hide(r_, f, False); snap(r_, f, loc=guest_seat(x), yaw=180); sit_pose(r_, f, splay=8, head=(4, 0, 0))
hide(vC, f, False)
snap(vC, f, loc=(7.6, -1.05, 0), yaw=270)
walk(vC, f, f + 10, (7.6, -1.05, 0), (7.05, -1.05, 0), period=16, amp=20, arms=False, sound=False)
hop(vC, f + 12, (7.05, -1.05, 0), (6.2, -0.75, 0.5), h=0.35, dur=8)
clear_after(vC, f + 20, f + 40)
root(vC, f + 21, loc=(6.2, -0.75, 0.5), yaw=270); root(vC, f + 24, loc=(6.0, -0.75, 0.5), yaw=180); stand_pose(vC, f + 24)
root(vC, f + 32, loc=guest_seat(6)); sit_pose(vC, f + 32, splay=8)
EVENTS.append((f + 30, "sit", None))
hide(cat, f, False)
snap(cat, f, loc=(4.0, -2.4, 0), yaw=180); cat_pose(f, False)
cat_pose(f + 12, False)
hop(cat, f + 14, (4.0, -2.4, 0), CAT_SPOT, h=0.5, dur=8)
cat_pose(f + 24, True)
EVENTS.append((f + 22, "meow", None))
vA.key(f + 6, head=(4, 0, -16)); vA.key(f + 28, head=(2, 0, -26))
vB.key(f + 10, head=(2, 0, -30))
EVENTS.append((f + 8, "hmm", {"rig": "VillagerA"}))
baby.key(f, head=(-6, 0, 20))
hero.key(f, head=(-6, 0, 30), body=(4, 0, 0))
hero.key(f + 30, head=(-4, 0, 40))
STA, STL = V((7.4, 2.3, 2.9)), V((4.3, -0.85, 1.25))
shot("sit", STA, STL, STA + V((-0.12, -0.06, 0)), STL, lens0=24)
shot_lights("sit", V((4.5, -0.8, 1.5)), STA, side=1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=2.8)

# ---------------- 11a RELIGHT: he walks the table with his flint and steel; candles light one by one
f = S("relight")
show_item(FLINT, f, E("relight2"))
snap(hero, f, loc=(2.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(6, 0, 0), head=(16, 0, 0), arm_r=(-70, 0, 8))
face(f, "soft")
snap(golem, f, loc=(9.4, 3.0, 0), yaw=225); rest(golem, f, arm_r=(-20, 0, 4))
def strike(x, ff):
    hero.key(ff - 5, arm_r=(-86, 0, 10), body=(10, 0, 0))
    hero.key(ff, arm_r=(-104, 0, 14), body=(12, 0, 0))
    sparks(ff, CAKES[x]["tip"] + V((0, 0.1, 0.06)), n=8)
    EVENTS.append((ff, "ignite", {"x": x}))
    candle(x, ff + 2, True)
    hero.key(ff + 6, arm_r=(-70, 0, 8), body=(6, 0, 0))
strike(2, f + 6)
side_step(f + 12, 2.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 17, f + 25, (2.25, LANE_Y, 0), (3.25, LANE_Y, 0), yaw=90, period=16, amp=22, bob=0.03, lean=4, head=(12, 0, 0),
     arm_hold=(-60, 0, 6))
side_step(f + 26, 3.25, LANE_Y, WALK_Y, 90, 0)
strike(3, f + 34)
vA.key(f + 36, head=(-8, 0, 0)); vA.key(f + 42, head=(6, 0, 0))
EVENTS.append((f + 38, "hmm", {"rig": "VillagerA"}))
baby.key(f + 10, head=(-12, 0, 0))
RLA, RLL = V((8.6, 1.1, 2.4)), V((2.6, -0.1, 1.45))
shot("relight", RLA, RLL, RLA + V((-0.35, 0.0, 0)), RLL, lens0=28)
shot_lights("relight", V((2.6, 0.0, 1.6)), RLA, side=1, kmul=0.7, rmul=0.9)

# ---------------- 11b RELIGHT2: closer on the guests as candles 4-6 light; nods
f = S("relight2")
snap(hero, f, loc=(4.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(6, 0, 0), head=(14, 0, 0), arm_r=(-70, 0, 8))
strike(4, f + 4)
side_step(f + 10, 4.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 15, f + 21, (4.25, LANE_Y, 0), (5.25, LANE_Y, 0), yaw=90, period=16, amp=22, bob=0.03, lean=4, head=(12, 0, 0),
     arm_hold=(-60, 0, 6))
side_step(f + 22, 5.25, LANE_Y, WALK_Y, 90, 0)
strike(5, f + 27)
hero.key(f + 33, arm_r=(-96, 0, 30), body=(14, 0, 8))            # leans on to reach the last one
strike(6, f + 38)
vB.key(f + 30, head=(-8, 0, 0)); vB.key(f + 36, head=(6, 0, 0))
vC.key(f + 40, head=(-8, 0, 0)); vC.key(E("relight2"), head=(4, 0, 0))
cat.key(f + 8, head=(-14, 0, 10))
EVENTS.append((f + 33, "hmm", {"rig": "VillagerB"})); EVENTS.append((f + 30, "purr", None))
R2A, R2L = V((6.7, 2.6, 2.4)), V((4.6, -0.85, 1.45))
shot("relight2", R2A, R2L, R2A + V((0.15, -0.05, 0)), R2L + V((0.25, 0, 0)), lens0=24)
shot_lights("relight2", V((4.7, -0.8, 1.55)), R2A, side=-1, kmul=0.6, rmul=0.9)

# ---------------- 12a CLEAR: the rain stops, the clouds part, the moon: the sky follows his heart. He walks back to his seat
f = S("clear")
rain_alpha(f, 0.42); rain_alpha(f + 30, 0.0)
for o in RAIN_OBJS:
    hide(o, f + 31, True)
for o in SPLASHES:
    hide(o, f + 22, True)
EVENTS.append((f, "rain_stop", None))
cover_key(f, 1.0); cover_key(f + 36, 0.0)
okey(CLOUD_W, f, loc=(0, 0, 0)); okey(CLOUD_W, E("stars"), loc=(-70, 0, 0))
okey(CLOUD_E, f, loc=(0, 0, 0)); okey(CLOUD_E, E("stars"), loc=(70, 0, 0))
sky_key(f, clear=0.0); sky_key(f + 40, clear=1.0); moon_key(f, 0.35); moon_key(f + 40, 1.5)
snap(hero, f, loc=(6.0, LANE_Y, 0), yaw=270); stand_pose(hero, f, head=(-10, 0, 0))
walk(hero, f + 4, E("clear"), (6.0, LANE_Y, 0), (3.6, LANE_Y, 0), yaw=270, period=16, amp=24, head=(-18, 0, 0))
snap(golem, f, loc=(9.4, 3.0, 0), yaw=270)
walk(golem, f + 6, E("clear"), (9.4, 3.0, 0), (5.6, 2.7, 0), period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2)
for fs in range(f + 13, E("clear"), 15):
    EVENTS.append((fs, "golem_step", None))
for r_ in (vA, vB, vC):
    r_.key(f + 20, head=(-30, 0, 0))
baby.key(f + 16, head=(-34, 0, 0))
CLA, CLL = V((8.0, 4.2, 5.8)), V((3.0, -1.2, 1.4))
shot("clear", CLA, CLL, CLA + V((0, 0, 0.6)), CLL + V((0, 0, 1.4)), lens0=21)
shot_lights("clear", V((4.0, 0.0, 1.5)), CLA, side=1, kmul=0.6, rmul=0.9, dist=2.6)
lkey(TABLE_POOL, f, 26)

# ---------------- 12b STARS: low angle up past the guests: stars come out; everyone looks up
f = S("stars")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-34, 0, 0)); r_.key(E("stars"), head=(-38, 0, 4))
baby.key(f, head=(-40, 0, 0)); baby.key(E("stars"), head=(-44, 0, 6))
cat.key(f, head=(-30, 0, 0))
snap(hero, f, loc=(2.7, LANE_Y, 0), yaw=270)
walk(hero, f, E("stars"), (2.7, LANE_Y, 0), (0.9, LANE_Y, 0), yaw=270, period=16, amp=22, head=(-20, 0, 0))
walk(golem, f, E("stars"), (5.6, 2.7, 0), (2.0, 2.75, 0), period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
SRA, SRL = V((3.8, -3.7, 0.6)), V((3.4, 0.5, 3.4))
shot("stars", SRA, SRL, SRA + V((0, 0, 0.08)), SRL + V((0, 0, 0.5)), lens0=18)
shot_lights("stars", V((4.0, -0.8, 1.6)), SRA, side=1, kmul=0.8, rmul=0.8)

# ---------------- 13a POPPY: the golem offers its poppy; Herobrine takes it in his left hand
f = S("poppy")
HP = V((0.35, 1.05, 0)); GP = V((0.35, 2.78, 0))
snap(hero, f, loc=HP, yaw=180); stand_pose(hero, f, head=(-30, 0, 0), arm_r=(-8, 0, 0))
hide(FLINT, f, True)
face(f, "soft")
snap(golem, f, loc=GP, yaw=0); rest(golem, f, arm_r=(-20, 0, 4), head=(14, 0, 0))
golem.key(f + 4, arm_r=(-20, 0, 4))
golem.key(f + 16, arm_r=(-66, 0, 10), body=(8, 0, 0), head=(22, 0, 0))      # holds the poppy out
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(62, 0, 0))
hero.key(f + 12, arm_l=(-10, 0, 0))
hero.key(f + 21, arm_l=(-62, 0, 6), head=(-34, 0, 0))
hide(POPPY_H, 0, True); hide(POPPY_H, f + 22, False)
EVENTS.append((f + 22, "pop_soft", None))
hero.key(f + 30, arm_l=(-58, 0, 4), head=(-30, 0, 0))
golem.key(f + 28, arm_r=(-40, 0, 0), body=(4, 0, 0))
golem.key(f + 40, arm_r=(-14, 0, 4), body=(0, 0, 0), head=(16, 0, 0))
face(f + 30, "smile")
PPA, PPL = V((-1.7, 0.2, 1.0)), V((0.35, 1.85, 1.75))
shot("poppy", PPA, PPL, PPA + V((0.06, 0.02, 0.02)), PPL, lens0=20)
shot_lights("poppy", V((0.35, 1.9, 1.9)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=V((0.35, 1.05, 1.6)), r2mul=0.6)

# ---------------- 13b FIREWORK: he sets off a firework rocket; it bursts over the table
f = S("firework")
show_item(ROCKET_H, f, f + 9)
hero.key(f, arm_r=(-20, 0, 0), arm_l=(-50, 0, -8), head=(16, 0, 0), body=(6, 0, 0))
hero.key(f + 6, arm_r=(-58, 0, 6), body=(18, 0, 0), head=(26, 0, 0))     # sets it on the grass
hero.key(f + 14, arm_r=(-10, 0, 0), body=(-4, 0, 0), head=(-36, 0, 0))
firework(f + 10, (0.35, 1.78, 0.05), (1.8, 0.2, 13.5), f + 30)
for r_ in (vA, vB, vC):
    r_.key(f + 14, head=(-10, 0, 0)); r_.key(f + 26, head=(-40, 0, 8))
baby.key(f + 16, head=(-44, 0, 0)); cat.key(f + 18, head=(-34, 0, 0))
golem.key(f + 18, head=(-30, 0, 0))
FWA, FWL = V((6.6, 4.4, 0.9)), V((2.2, -0.6, 5.0))
shot("firework", FWA, FWL, FWA + V((-0.1, -0.05, 0.05)), FWL, lens0=20)
shot_lights("firework", V((2.6, -0.8, 1.6)), FWA, side=1, kmul=0.6, rmul=0.8, dist=2.8)

# ---------------- 14 FINAL: rock steady, the camera of shot 1: candle light, his smile, the poppy, the baby beside him
f = S("final")
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(2, 0, 0), head=(6, 0, 48), arm_l=(-86, 0, 34), arm_r=(-14, 0, 0))
face(f, "smile"); eyes(f, 2.6); eyeglow(f, 0.9)
hero.key(f + 40, head=(5, 0, 50)); hero.key(f + 80, head=(7, 0, 46)); hero.key(E("final"), head=(7, 0, 47))
FB = V((0.68, 0.9, 0))
snap(baby, f, loc=FB, yaw=100); rest(baby, f, head=(-22, 0, -12), arms=(-43, 0, 0))
baby.key(f + 50, head=(-26, 10, -16)); baby.key(f + 90, head=(-26, 10, -16))
snap(golem, f, loc=(2.3, 2.9, 0), yaw=200); rest(golem, f, head=(18, 0, -10))
for r_, x in ((vA, 3), (vB, 5), (vC, 6)):
    snap(r_, f, loc=guest_seat(x) - V((0, 0.09, 0)), yaw=180); r_.key(f, head=(-2, 0, -20))        # noses clear of the cakes
cat.key(f, head=(0, 0, -20))
FA0, FL0 = push(FIN_A, FIN_L, 0.22); FA0 = FA0 + V((0, 0, 0.18)); FL0 = FL0 + V((0, 0, 0.08))
shot("final", FA0, FL0, FIN_A, FIN_L, lens0=28)
shot_lights("final", HEAD_C, FIN_A, side=1, kmul=0.8, rmul=0.8, subj2=V((0.68, 0.9, 1.0)), r2mul=0.5)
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
    face_cam(o, [(S("clock"), E("clockcu"))])
face_cam(POPPY_G, [(S("golem"), E("golem")), (S("poppy"), E("poppy"))])
face_cam(POPPY_H, [(S("poppy"), E("final"))])
face_cam(POTION, [(S("vanish"), E("vanish"))]); face_cam(POTION_L, [(S("vanish"), E("vanish"))])
face_cam(BREAD_B, [(S("door"), E("bread"))])
face_cam(CANDLE_ITEM, [(S("eat"), E("eat"))])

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
    props = [furniture, lanterns] + [d["full"] for d in CAKES.values()] + [CAKES[1]["bit"]] + \
            [c for h in DOOR_OB.values() for c in h.children] + [BREAD_T]
    wt = tree(world, None)
    hits = {}
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f)
        T = {}
        for gname, obs in groups.items():
            vv = [o for o in obs if not o.hide_render and o.type == "MESH"]
            T[gname] = [(o, tree(o, 0.94)) for o in vv]
        pt = [(o, tree(o, 0.999)) for o in props if not o.hide_render]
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
                        hits.setdefault((o.name, po.name), set()).add(f)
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
            sc.frame_set(f)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
