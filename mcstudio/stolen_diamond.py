"""The Stolen Diamond - wordless Minecraft short, 42 s, 1260 frames @ 30 fps, 1080x1920.
Script: /workspace/work/stolen_diamond_script.md (20 beats, 21 shots: beat 15 = arrow + impact).
Frame convention: Blender frame == video frame (0-based); the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 8 spp). PREVIEW=2 -> animatic res, only frames in stolen_frames.json. PREVIEW=3 -> clip audit.
World (1 block = 1 m, voxel cell (i,j,k) occupies [i-.5,i+.5]x[j-.5,j+.5]x[k,k+1], floors at z=0):
  ROOM A (mining room, torch-lit): x 6.5..17.5, y -4.5..3.5; stone pillar at cell column (14,0) with the diamond ore at (14,0,1).
  Entrance tunnel x 0.5..6.5 (y -1.5..1.5) leads WEST into the DEEP DARK cavern x -13.5..0.5, y -7.5..8.5.
  The far tunnel leaves the cavern's west wall diagonally (WNW) and ends at x=-22.5 (the arrow's wall).
  EXIT set: grassy land around x=100, a rock mound north with a cave mouth at x 98.5..101.5, y=9.5.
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
random.seed(7)
sc = mc.fresh_scene()
sc.frame_start = 0
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

SHOT_LIST = [("hook", 45), ("push", 45), ("smirk", 45), ("rise", 45), ("wide", 60), ("shriek1", 45), ("laugh", 45),
             ("jump2", 60), ("shake", 60), ("jump4", 36), ("crack", 24), ("emerge", 90), ("frozen", 60), ("sniff", 90), ("bow", 60),
             ("arrow", 19), ("impact", 27), ("turn", 60), ("sneak", 60), ("mouth", 75), ("toss", 75), ("final", 134)]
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
SET_OF = {}
for n, _ in SHOT_LIST:
    SET_OF[n] = "A" if n in ("hook", "push", "smirk", "rise") else ("X" if n in ("mouth", "toss", "final") else "D")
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
    return m

def tex_mat(tex, name=None, alpha=True, emission=0.0, tint=None, uv_scale=None, uv_off=None):
    """single texture material with an optional UV transform (animated strips: first frame)."""
    m = bpy.data.materials.new(name or os.path.basename(tex)); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.2
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(tex); t.interpolation = "Closest"
    if uv_scale or uv_off:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (*(uv_scale or (1, 1)), 1); mp.inputs["Location"].default_value = (*(uv_off or (0, 0)), 0)
        L.new(tc.outputs["UV"], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0])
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
    m["tex_node"] = t.name
    return m

# ================================================================== blocks / voxel world
BL = {
    "stone": {"all": "block/stone.png"}, "andesite": {"all": "block/andesite.png"}, "tuff": {"all": "block/tuff.png"},
    "gravel": {"all": "block/gravel.png"}, "coal_ore": {"all": "block/coal_ore.png"}, "iron_ore": {"all": "block/iron_ore.png"},
    "copper_ore": {"all": "block/copper_ore.png"}, "dripstone": {"all": "block/dripstone_block.png"},
    "deepslate": {"side": "block/deepslate.png", "top": "block/deepslate_top.png", "bottom": "block/deepslate_top.png"},
    "cobbled_deepslate": {"all": "block/cobbled_deepslate.png"}, "dcoal": {"all": "block/deepslate_coal_ore.png"},
    "sculk": {"all": "block/sculk.png", "vfrac": 0.25, "emit": 1.6},
    "catalyst": {"top": "block/sculk_catalyst_top.png", "side": "block/sculk_catalyst_side.png", "bottom": "block/sculk_catalyst_bottom.png", "emit": 1.0},
    "grass": {"top": "block/grass_block_top.png", "side": "block/grass_block_side.png", "bottom": "block/dirt.png", "tint_top": mc.GRASS_TINT},
    "dirt": {"all": "block/dirt.png"}, "oak_log": {"top": "block/oak_log_top.png", "side": "block/oak_log.png", "bottom": "block/oak_log_top.png"},
    "oak_leaves": {"all": "block/oak_leaves.png", "tint": mc.LEAF_TINT, "alpha": True},
    "birch_log": {"top": "block/birch_log_top.png", "side": "block/birch_log.png", "bottom": "block/birch_log_top.png"},
    "birch_leaves": {"all": "block/birch_leaves.png", "tint": (0.5, 0.65, 0.33), "alpha": True},
}
TRANSPARENT = {"oak_leaves", "birch_leaves"}
_vm = {}
def _bmat(bt, face):
    b = BL[bt]
    tex = b.get(face) or b.get("side" if face not in ("top", "bottom") else face) or b.get("all") or b.get("side")
    tint = b.get("tint_top") if face == "top" else b.get("tint")
    key = (tex, tint, bt in TRANSPARENT, b.get("emit", 0.0))
    if key not in _vm:
        _vm[key] = mc.material([tex], tint=tint, alpha=bt in TRANSPARENT, emission=b.get("emit", 0.0))
    return _vm[key], b.get("vfrac", 1.0)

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
            m, vf = _bmat(bt, f)
            if m.name not in mi:
                mi[m.name] = len(ml); ml.append(m)
            n = len(verts)
            verts += [(x - 0.5 + a, y - 0.5 + b, z + c) for a, b, c in QUADS[f]]
            faces.append([n, n + 1, n + 2, n + 3]); mats.append(mi[m.name])
            uvs += [(0, 1 - vf), (1, 1 - vf), (1, 1), (0, 1)]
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
def vnoise(x, y, scale=4.0, s=0):
    """smooth value noise 0..1"""
    x /= scale; y /= scale
    xi, yi = math.floor(x), math.floor(y); xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = hnoise(xi, yi, s), hnoise(xi + 1, yi, s), hnoise(xi, yi + 1, s), hnoise(xi + 1, yi + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

# ---------------- cave system: one solid block with carved air
AIR = set()
def carve(i0, i1, j0, j1, k0, k1):
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            for k in range(k0, k1 + 1):
                AIR.add((i, j, k))
# room A: ceiling 4-5 high, a few bumps
for i in range(7, 18):
    for j in range(-4, 4):
        edge = i in (7, 17) or j in (-4, 3)
        top = 3 if edge else 4
        if not edge and hnoise(i, j, 3) > 0.7:
            top = 5 if hnoise(i, j, 4) > 0.5 else 3
        carve(i, i, j, j, 0, top - 1)
carve(10, 12, 4, 8, 0, 2)                       # north passage (where Steve comes from)
carve(1, 6, -1, 1, 0, 2)                        # entrance tunnel to the Deep Dark
AIR.add((4, 0, 3)); AIR.add((2, -1, 3))         # ceiling notches
# Deep Dark cavern: dome
for i in range(-13, 1):
    for j in range(-7, 9):
        dx, dy = (i + 6.5) / 7.5, (j - 0.5) / 8.5
        d = max(0.0, 1 - dx * dx - dy * dy)
        top = 3 + int(round(5 * d + (vnoise(i, j, 3, 9) - 0.5) * 2))
        carve(i, i, j, j, 0, max(2, top))
# far tunnel: diagonal (WNW) along the arrow's line, then turning north (the warden leaves this way)
def far_jc(i):
    return -2.6 + (-3 - i) * 0.425
for i in range(-22, -13):
    jc = int(round(far_jc(i)))
    carve(i, i, jc - 2, jc + 2, 0, 4)
carve(-22, -19, 7, 12, 0, 4)
# solid rocks inside: pillar in room A, boulder near the cavern entrance, a deepslate column in the cavern
ROCK = [(14, -1, 0), (15, 1, 0), (15, 0, 0), (15, -1, 0), (15, 0, 1), (15, -1, 1), (16, 1, 0), (16, 0, 0), (16, -1, 0),
        (16, 0, 1), (16, -1, 1), (16, 0, 2), (16, 1, 1), (14, -2, 0)]
for c in ROCK:
    AIR.discard(c)
for c in ((-2, -5, 0), (-3, -5, 0), (-2, -5, 1), (-1, -6, 0), (-2, -6, 0), (-3, -6, 0), (-2, -6, 1), (-4, -6, 0)):
    AIR.discard(c)
for k in range(0, 9):
    AIR.discard((-11, 5, k))
for k in range(0, 2):
    AIR.discard((-12, 5, k)); AIR.discard((-11, 6, k))
AIR.discard((-4, 7, 0)); AIR.discard((-5, 7, 0))

ORE_CELL = (14, 0, 0)
CAVE = {}
for i in range(-25, 20):
    for j in range(-11, 15):
        for k in range(-4, 10):
            c = (i, j, k)
            if c in AIR or c == ORE_CELL:
                continue
            if i >= 4:
                n = vnoise(i + k * 0.7, j - k * 0.4, 3.0, 1)
                bt = "andesite" if n > 0.72 else ("tuff" if n < 0.16 else "stone")
                if k == -1 and vnoise(i, j, 2.2, 5) > 0.66:
                    bt = "gravel"
                if k >= 0 and vnoise(i * 1.3, j * 1.3 + k, 1.6, 7) > 0.83:
                    bt = random.choice(["coal_ore", "coal_ore", "iron_ore", "copper_ore"])
                if i >= 15 and j >= 1 and k >= 2:
                    bt = "dripstone" if vnoise(i, j + k, 2, 11) > 0.35 else bt
            elif i >= 1:
                bt = "deepslate" if i <= 2 else ("tuff" if vnoise(i, j + k, 2, 3) > 0.6 else "stone")
                if k == -1 and i <= 2 and vnoise(i, j, 1.5, 8) > 0.45:
                    bt = "sculk"
            else:
                bt = "deepslate"
                n = vnoise(i, j + k * 0.5, 2.0, 12)
                if n > 0.8:
                    bt = "cobbled_deepslate"
                elif n < 0.07 and k >= 0:
                    bt = "dcoal"
                if k == -1 and vnoise(i, j, 2.6, 2) > 0.42:
                    bt = "sculk"
                if 0 <= k <= 1 and vnoise(i + k, j, 2.0, 4) > 0.64:
                    bt = "sculk"
            CAVE[c] = bt
CAVE[(-12, -4, -1)] = "catalyst"
CAVE[(-6, 6, -1)] = "catalyst"
def cave_outer(nb):
    i, j, k = nb                                  # never draw the outside shell of the cave block
    return i < -25 or i > 19 or j < -11 or j > 14 or k < -4 or k > 9
world_cave = vox(CAVE, "WorldCave", skip_outer=cave_outer)

# ---------------- exit set: grass land, rock mound with the cave mouth
EX = {}
EX_AIR = set()
for i in range(99, 102):
    for j in range(10, 18):
        for k in range(0, 3):
            EX_AIR.add((i, j, k))
EX_AIR.add((100, 10, 3))
def mound_h(i, j):
    if j < 10:
        return 0
    h = 4.6 + (j - 10) * 0.55 - max(0, abs(i - 100) - 3) * 1.15 + (vnoise(i, j, 3, 21) - 0.5) * 2.2
    return max(0, int(round(h)))
def ground_h(i, j):
    if j >= 10:
        return mound_h(i, j)
    if 94 <= i <= 106 and -2 <= j <= 9:
        return 0
    n = vnoise(i, j, 7, 31)
    return 1 if n > 0.78 else 0
TREES = []
for i in range(72, 130):
    for j in range(-16, 34):
        h = ground_h(i, j)
        for k in range(-3, max(h, 0)):
            c = (i, j, k)
            if c in EX_AIR:
                continue
            if j >= 10 and h > 1:
                depth = h - 1 - k
                if depth == 0:
                    bt = "grass"
                elif depth <= 1 and abs(i - 100) > 4:
                    bt = "dirt"
                else:
                    bt = "stone" if vnoise(i, j + k, 2, 13) > 0.22 else ("andesite" if vnoise(i, k, 2, 14) > 0.5 else "coal_ore")
                if j == 10 and 97 <= i <= 103 and k >= 0:
                    bt = "stone" if hnoise(i, k, 5) > 0.25 else "andesite"
            else:
                bt = "grass" if k == h - 1 else "dirt"
            EX[c] = bt
for (tx, ty, th) in ((86, 5, 5), (88, 11, 6), (93, 16, 6), (107, 15, 5), (111, 3, 5), (84, -3, 5), (115, 12, 6),
                     (96, 21, 5), (104, 22, 6), (80, 6, 5), (119, -2, 5), (86, 18, 5), (110, 24, 6)):
    gz = ground_h(tx, ty)
    birch = hnoise(tx, ty, 2) > 0.6
    for q in range(th):
        EX[(tx, ty, gz + q)] = "birch_log" if birch else "oak_log"
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            for dz in range(th - 2, th + 1):
                if (abs(dx) + abs(dy) < 4 and (dx, dy) != (0, 0)) or dz == th:
                    if dz == th and abs(dx) + abs(dy) > 1:
                        continue
                    if abs(dx) == 2 and abs(dy) == 2:
                        continue
                    EX.setdefault((tx + dx, ty + dy, gz + dz), "birch_leaves" if birch else "oak_leaves")
    EX[(tx, ty, gz + th + 1)] = "birch_leaves" if birch else "oak_leaves"
    TREES.append((tx, ty, gz))
def ex_outer(nb):
    return nb[2] < -3 or nb[1] < -16 or nb[1] > 33 or nb[0] < 72 or nb[0] > 129
world_exit = vox(EX, "WorldExit", skip_outer=ex_outer)

# cross sprites (grass, flowers, dripstone) batched per texture
def cross_batch(name, tex, pts, size=1.0, tint=None, emission=0.0, flip=False, uvr=(0, 0, 1, 1)):
    if not pts:
        return None
    m = mc.material([tex], tint=tint, alpha=True, emission=emission)
    Vv, F, U = [], [], []
    u0, v0, u1, v1 = uvr
    for (x, y, z) in pts:
        s = size
        for a in (45, 135):
            c, si = math.cos(R(a)) * s / 2, math.sin(R(a)) * s / 2
            n = len(Vv)
            if flip:
                Vv += [(x - c, y - si, z), (x + c, y + si, z), (x + c, y + si, z - s), (x - c, y - si, z - s)]
            else:
                Vv += [(x - c, y - si, z), (x + c, y + si, z), (x + c, y + si, z + s), (x - c, y - si, z + s)]
            F.append([n, n + 1, n + 2, n + 3]); U += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def busy_exit(x, y):
    return (96.5 <= x <= 104.5 and 2.5 <= y <= 13) or (98.5 <= x <= 103.5 and -1 <= y <= 2.5)
GRASS_PTS, FLOWER_PTS = [], {"poppy": [], "dandelion": [], "cornflower": [], "oxeye_daisy": [], "azure_bluet": []}
for i in range(76, 126):
    for j in range(-12, 30):
        x, y = i + (hnoise(i, j, 41) - 0.5) * 0.4, j + (hnoise(i, j, 42) - 0.5) * 0.4
        h = ground_h(i, j)
        top = EX.get((i, j, h - 1))
        if top != "grass" or (i, j, h) in EX or busy_exit(x, y):
            continue
        r = hnoise(i, j, 43)
        if r < 0.36:
            GRASS_PTS.append((x, y, h))
        elif r < 0.43:
            FLOWER_PTS[random.choice(list(FLOWER_PTS))].append((x, y, h))
cross_batch("Grass", "block/short_grass.png", GRASS_PTS, 1.0, tint=mc.GRASS_TINT)
for k, pts in FLOWER_PTS.items():
    cross_batch("F_" + k, f"block/{k}.png", pts, 1.0)
# dripstone in room A: stalactites from the ceiling, a few stalagmites
DRIP_TIP, DRIP_MID, UP_TIP = [], [], []
for i in range(8, 17):
    for j in range(-3, 3):
        if (i, j, 0) in ROCK or (i, j) in ((14, 0),):
            continue
        if hnoise(i, j, 51) > 0.8:
            top = max(k for k in range(0, 7) if (i, j, k) in AIR) + 1
            if hnoise(i, j, 52) > 0.5:
                DRIP_MID.append((i, j, top)); DRIP_TIP.append((i, j, top - 1))
            else:
                DRIP_TIP.append((i, j, top))
for c in ((17, 2), (16, -3), (8, 2), (12, 3)):
    UP_TIP.append((c[0], c[1], 0))
cross_batch("DripMid", "block/pointed_dripstone_down_middle.png", DRIP_MID, 1.0, flip=True)
cross_batch("DripTip", "block/pointed_dripstone_down_tip.png", DRIP_TIP, 1.0, flip=True)
cross_batch("DripUp", "block/pointed_dripstone_up_tip.png", UP_TIP, 1.0)
# sculk veins: thin emissive decals on cavern wall faces near sculk
VEIN_MAT = tex_mat("block/sculk_vein.png", "Vein", alpha=True, emission=2.0, uv_scale=(1, 0.25), uv_off=(0, 0.75))
def veins():
    Vv, F, U = [], [], []
    for (i, j, k) in list(AIR):
        if i > 2 or k > 4:
            continue
        for f, (dx, dy, dz) in DIRS.items():
            if f == "top":
                continue
            nb = (i + dx, j + dy, k + dz)
            if CAVE.get(nb) not in ("deepslate", "cobbled_deepslate", "tuff", "stone"):
                continue
            if vnoise(i * 2 + dx, j * 2 + dy + k, 1.5, 61) < 0.62:
                continue
            q = QUADS[{"bottom": "top", "front": "back", "back": "front", "left": "right", "right": "left"}[f]]
            o = V((nb[0] - 0.5, nb[1] - 0.5, nb[2])); n_ = V((-dx, -dy, -dz)) * 0.012
            n = len(Vv)
            Vv += [tuple(o + V(p) + n_) for p in q]
            F.append([n + 3, n + 2, n + 1, n]); U += [(0, 1), (1, 1), (1, 0), (0, 0)]
    me = bpy.data.meshes.new("Veins"); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(VEIN_MAT)
    link(bpy.data.objects.new("Veins", me))
veins()

# clouds (flat, Minecraft style)
CLOUD_MAT = flat_mat("Cloud", (1.0, 1.0, 1.0), emission=0.55, rough=1.0)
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
for (cx, cy, w, d) in ((80, 40, 16, 8), (100, 52, 24, 10), (124, 38, 12, 12), (70, 22, 14, 6), (112, 70, 20, 8), (60, 60, 18, 10), (92, 30, 10, 6)):
    box("Cloud", (w, d, 2.0), CLOUD_MAT, (cx, cy, 28 + (cx % 5)))

# ================================================================== props: ore, torches, sensors, shriekers
def face_box(name, x0, y0, z0, sx, sy, sz, faces):
    """box in metres with per-face (material, (u0,v0,u1,v1)); faces missing from the dict are not built."""
    q = {"front": [(x0, y0, z0), (x0 + sx, y0, z0), (x0 + sx, y0, z0 + sz), (x0, y0, z0 + sz)],
         "back": [(x0 + sx, y0 + sy, z0), (x0, y0 + sy, z0), (x0, y0 + sy, z0 + sz), (x0 + sx, y0 + sy, z0 + sz)],
         "left": [(x0, y0 + sy, z0), (x0, y0, z0), (x0, y0, z0 + sz), (x0, y0 + sy, z0 + sz)],
         "right": [(x0 + sx, y0, z0), (x0 + sx, y0 + sy, z0), (x0 + sx, y0 + sy, z0 + sz), (x0 + sx, y0, z0 + sz)],
         "top": [(x0, y0, z0 + sz), (x0 + sx, y0, z0 + sz), (x0 + sx, y0 + sy, z0 + sz), (x0, y0 + sy, z0 + sz)],
         "bottom": [(x0, y0 + sy, z0), (x0 + sx, y0 + sy, z0), (x0 + sx, y0, z0), (x0, y0, z0)]}
    Vv, F, U, M, ml = [], [], [], [], []
    for f, (m, (u0, v0, u1, v1)) in faces.items():
        if m not in ml:
            ml.append(m)
        n = len(Vv); Vv += q[f]; F.append([n, n + 1, n + 2, n + 3]); M.append(ml.index(m))
        U += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    for m in ml:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    for i, p in enumerate(me.polygons):
        p.material_index = M[i]
    return link(bpy.data.objects.new(name, me))

ALL6 = ("front", "back", "left", "right", "top", "bottom")
def crack_mat(stage, name, glow=0.0):
    """destroy-stage overlay: the cracks are the dark pixels of the texture (white background = transparent)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = mc._img(f"block/destroy_stage_{stage}.png"); t.interpolation = "Closest"
    bw = N.new("ShaderNodeRGBToBW"); L.new(t.outputs["Color"], bw.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(bw.outputs[0], inv.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.15; mul.use_clamp = True
    L.new(inv.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], b.inputs["Alpha"])
    b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); b.inputs["Roughness"].default_value = 1.0
    if glow:   # sculk-blue light leaking up through the cracks
        b.inputs["Emission Color"].default_value = (*mc.srgb((0.25, 0.9, 1.0)), 1)
        gm = N.new("ShaderNodeMath"); gm.operation = "MULTIPLY"; gm.inputs[1].default_value = glow
        L.new(mul.outputs[0], gm.inputs[0]); L.new(gm.outputs[0], b.inputs["Emission Strength"])
    try:
        m.blend_method = "HASHED"; m.shadow_method = "NONE"
    except Exception:
        pass
    return m
ORE_MAT = mc.material(["block/diamond_ore.png"])
ore = face_box("DiamondOre", 13.501, -0.499, 0.001, 0.998, 0.998, 0.998, {f: (ORE_MAT, (0, 0, 1, 1)) for f in ALL6})
CRACKS = []
for s_ in range(10):
    cm = crack_mat(s_, f"Crack{s_}")
    o = face_box(f"OreCrack{s_}", 13.49, -0.51, 0.0, 1.02, 1.02, 1.01, {f: (cm, (0, 0, 1, 1)) for f in ("front", "back", "left", "right", "top")})
    CRACKS.append(o)

# wall torch: 2x10 px stick leaning away from the wall, emissive head, warm flickering light
TORCH_MAT = mc.material(["block/torch.png"], alpha=True)
TORCH_HEAD = mc.material(["block/torch.png"], alpha=True, emission=6.0)
TORCH_LIGHTS = []
def torch(name, base, out_dir, lean=22.5, energy=70.0):
    piv = link(bpy.data.objects.new(name, None)); piv.location = base
    yaw = math.degrees(math.atan2(out_dir[1], out_dir[0]))
    piv.rotation_mode = "ZYX"; piv.rotation_euler = (0, R(lean), R(yaw))
    st = face_box(name + "_stick", -P, -P, 0, 2 * P, 2 * P, 8 * P,
                  {f: (TORCH_MAT, (7 / 16, 0, 9 / 16, 8 / 16)) for f in ("front", "back", "left", "right")})
    hd = face_box(name + "_head", -P, -P, 8 * P, 2 * P, 2 * P, 2 * P,
                  {**{f: (TORCH_HEAD, (7 / 16, 8 / 16, 9 / 16, 10 / 16)) for f in ("front", "back", "left", "right")},
                   "top": (TORCH_HEAD, (7 / 16, 8 / 16, 9 / 16, 10 / 16))})
    st.parent = piv; hd.parent = piv
    lt = mc.point_light((0, 0, 0), energy=energy, color=mc.srgb((1.0, 0.66, 0.34)), name=name + "_light", size=0.08)
    lt.parent = piv; lt.location = (0, 0, 11 * P)
    TORCH_LIGHTS.append(lt)
    return piv
torch("TorchOre", (14.5, 0.05, 1.32), (-1, 0), energy=110.0)           # placed by Alex on the rock above the ore
torch("TorchWest", (6.5, 2.2, 1.9), (1, 0), energy=40.0)
torch("TorchNorth", (11.0, 3.5, 1.8), (0, -1), energy=25.0)
torch("TorchTunnel", (4.0, 1.5, 1.7), (0, -1), energy=18.0)

# sculk sensors (8 px slab + 4 crossed tendrils) and shriekers
SENSOR_TOP = mc.material(["block/sculk_sensor_top.png"], emission=0.8)
SENSOR_SIDE = mc.material(["block/sculk_sensor_side.png"], alpha=True, emission=0.8)
SENSOR_BOT = mc.material(["block/sculk_sensor_bottom.png"])
SENSORS = {}
def tendril_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    t1 = N.new("ShaderNodeTexImage"); t1.image = mc._img("block/sculk_sensor_tendril_inactive.png"); t1.interpolation = "Closest"
    t2 = N.new("ShaderNodeTexImage"); t2.image = mc._img("block/sculk_sensor_tendril_active.png"); t2.interpolation = "Closest"
    mx = N.new("ShaderNodeMixRGB"); mx.name = "Act"
    L.new(t1.outputs["Color"], mx.inputs[1]); L.new(t2.outputs["Color"], mx.inputs[2]); L.new(mx.outputs[0], b.inputs["Base Color"])
    L.new(mx.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0
    L.new(t1.outputs["Alpha"], b.inputs["Alpha"])
    try:
        m.blend_method = "HASHED"; m.shadow_method = "HASHED"
    except Exception:
        pass
    return m, mx.inputs[0], b.inputs["Emission Strength"]
def sensor(name, cx, cy):
    base = face_box(name, cx - 0.5, cy - 0.5, 0, 1, 1, 0.5,
                    {**{f: (SENSOR_SIDE, (0, 0, 1, 0.5)) for f in ("front", "back", "left", "right")},
                     "top": (SENSOR_TOP, (0, 0, 1, 1)), "bottom": (SENSOR_BOT, (0, 0, 1, 1))})
    m, act, emi = tendril_mat(name + "_T")
    tends = []
    for (tx, ty) in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)):
        piv = link(bpy.data.objects.new(name + "_tp", None)); piv.location = (cx + tx, cy + ty, 0.5); piv.rotation_mode = "XYZ"
        Vv, F, U = [], [], []
        s = 0.5
        for a in (45, 135):
            c, si = math.cos(R(a)) * s / 2, math.sin(R(a)) * s / 2
            n = len(Vv); Vv += [(-c, -si, 0), (c, si, 0), (c, si, s), (-c, -si, s)]; F.append([n, n + 1, n + 2, n + 3])
            U += [(4 / 16, 1 - 16 / 256), (12 / 16, 1 - 16 / 256), (12 / 16, 1 - 8 / 256), (4 / 16, 1 - 8 / 256)]
        me = bpy.data.meshes.new(name + "_t"); me.from_pydata(Vv, [], F); me.update()
        uvl = me.uv_layers.new(name="UV")
        for i in range(len(me.loops)):
            uvl.data[i].uv = U[i]
        me.materials.append(m)
        o = link(bpy.data.objects.new(name + "_t", me)); o.parent = piv
        tends.append(piv)
    lt = mc.point_light((cx, cy, 0.9), energy=0.0, color=mc.srgb((0.2, 0.85, 1.0)), name=name + "_glow", size=0.3)
    SENSORS[name] = {"pos": V((cx, cy, 0.5)), "act": act, "emi": emi, "tends": tends, "light": lt}
    return SENSORS[name]
def sensor_flare(name, f, dur=24):
    s = SENSORS[name]
    for ff, a, e, le in ((f - 1, 0, 1.0, 0), (f, 1, 6.0, 60), (f + dur, 1, 4.0, 30), (f + dur + 6, 0, 1.0, 0)):
        s["act"].default_value = a; s["act"].keyframe_insert("default_value", frame=ff)
        s["emi"].default_value = e; s["emi"].keyframe_insert("default_value", frame=ff)
        s["light"].data.energy = le; s["light"].data.keyframe_insert("energy", frame=ff)
    for q, piv in enumerate(s["tends"]):
        sgn = 1 if q % 2 else -1
        for k, a in ((-1, 0), (1, 22), (3, -16), (6, 14), (9, -9), (13, 6), (18, -3), (24, 0)):
            piv.rotation_euler = (R(a * sgn * 0.6), R(a * sgn), 0); piv.keyframe_insert("rotation_euler", frame=f + k)
    EVENTS.append((f, "sensor", name))

SHRIEK_SIDE = mc.material(["block/sculk_shrieker_side.png"], alpha=True, emission=0.6)
SHRIEK_BOT = mc.material(["block/sculk_shrieker_bottom.png"])
SHRIEK_TOP = mc.material(["block/sculk_shrieker_top.png"], alpha=True, emission=0.6)
SHRIEKERS = {}
def shrieker(name, cx, cy):
    inner = tex_mat("block/sculk_shrieker_can_summon_inner_top.png", name + "_inner", alpha=False, emission=0.8,
                    uv_scale=(1, 0.1), uv_off=(0, 0.9))
    face_box(name, cx - 0.5, cy - 0.5, 0, 1, 1, 0.5,
             {**{f: (SHRIEK_SIDE, (0, 0, 1, 0.5)) for f in ("front", "back", "left", "right")}, "bottom": (SHRIEK_BOT, (0, 0, 1, 1)),
              "top": (inner, (0, 0, 1, 1))})
    face_box(name + "_up", cx - 0.5, cy - 0.5, 0.5, 1, 1, 7 * P,
             {**{f: (SHRIEK_SIDE, (0, 0.5, 1, 0.5 + 7 / 16)) for f in ("front", "back", "left", "right")},
              "top": (SHRIEK_TOP, (0, 0, 1, 1))})
    lt = mc.point_light((cx, cy, 1.3), energy=0.0, color=mc.srgb((0.25, 0.9, 1.0)), name=name + "_glow", size=0.4)
    emi = inner.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    SHRIEKERS[name] = {"pos": V((cx, cy, 0.95)), "emi": emi, "light": lt}
    return SHRIEKERS[name]

SHRIEK_RING = tex_mat("particle/shriek.png", "ShriekRing", alpha=True, emission=2.2)
def ring_obj(name, size):
    me = bpy.data.meshes.new(name); s = size / 2
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(SHRIEK_RING)
    o = link(bpy.data.objects.new(name, me)); o.scale = (0, 0, 0)
    return o
SOUL_MATS = [mc.material([f"particle/sculk_soul_{i}.png"], alpha=True, emission=4.0) for i in (0, 3, 6, 9)]
SPRITES = []
def sprite(name, mat, size, vfrac=1.0):
    me = bpy.data.meshes.new(name)
    s = size / 2
    me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 1 - vfrac), (1, 1 - vfrac), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me))
    o.scale = (0, 0, 0)
    SPRITES.append(o)
    return o
def sprite_path(o, keys):
    for f, loc, s in keys:
        o.location = loc; o.scale = (s,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
def cut_after(f):
    return min([c for c in CUTS if c > f] or [TOTAL])

def shriek(name, f, rings=5, long=False, sfx=True, sound=True):
    s = SHRIEKERS[name]
    dur = 46 if long else 30
    for ff, e, le in ((f - 1, 0.8, 0), (f, 9.0, 140), (f + 6, 5.0, 90), (f + 12, 9.0, 140), (f + dur, 6.0, 80), (f + dur + 8, 0.8, 0)):
        if not sfx:
            break
        s["emi"].default_value = e; s["emi"].keyframe_insert("default_value", frame=ff)
        s["light"].data.energy = le; s["light"].data.keyframe_insert("energy", frame=ff)
    nxt = cut_after(f) - 1
    for q in range(rings + (3 if long else 0)):
        f0 = f + q * 5
        if f0 >= nxt - 2:
            break
        o = ring_obj("Ring", 0.9)
        p0 = s["pos"] + V((0, 0, 0.05))
        keys = [(f0 - 1, p0, 0.0), (f0, p0, 0.6), (f0 + 10, p0 + V((0, 0, 0.9)), 1.2), (f0 + 20, p0 + V((0, 0, 1.8)), 1.6), (f0 + 21, p0 + V((0, 0, 1.8)), 0.0)]
        keys = [k for k in keys if k[0] < nxt]
        if keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        for ff, loc, sc_ in keys:
            o.location = loc; o.scale = (sc_, sc_, 1 if sc_ else 0)
            o.keyframe_insert("location", frame=ff); o.keyframe_insert("scale", frame=ff)
    for q in range(5):
        f0 = f + 3 + q * 4
        if f0 >= nxt - 3:
            break
        o = sprite("Soul", SOUL_MATS[q % 4], 0.35)
        a = random.uniform(0, 6.28); r_ = random.uniform(0.1, 0.4)
        p0 = s["pos"] + V((math.cos(a) * r_, math.sin(a) * r_, 0.1))
        keys = [(f0 - 1, p0, 0.0), (f0, p0, 1.0), (f0 + 16, p0 + V((0, 0, 1.3)), 0.8), (f0 + 22, p0 + V((0, 0, 1.6)), 0.0)]
        keys = [k for k in keys if k[0] < nxt]
        if keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
    if sfx and sound:
        EVENTS.append((f, "shriek", {"name": name, "long": long}))

VIB_MAT = mc.material(["particle/vibration.png"], alpha=True, emission=9.0)
def vibration(f, src, tgt, dur=None, size=0.55, enter=False):
    """blue vibration particle: lifts off the source, flies in a straight line to the target (arrives f+dur).
    Cut at the end of the shot it starts in."""
    src, tgt = V(src), V(tgt)
    if dur is None:
        dur = max(10, int(round((tgt - src).length / 20 * 30)) + 4)
    nxt = cut_after(f) - 1
    lift = src + V((0, 0, 0.3)) if not enter else src
    for k, (delay, sc_) in enumerate(((0, 1.0), (2, 0.7), (4, 0.45))):
        o = sprite("Vib", VIB_MAT, size, vfrac=18 / 126)
        keys = [(f - 1 + delay, src, 0.0), (f + delay, src, sc_)]
        st = 0 if enter else 3
        if not enter:
            keys.append((f + 3 + delay, lift, sc_))
        n = 8
        for q in range(1, n + 1):
            t = q / n
            keys.append((f + st + delay + int(round(t * (dur - st))), lift.lerp(tgt, t), sc_))
        keys.append((f + dur + delay + 1, tgt, 0.0))
        if keys[-1][0] >= nxt:
            keys = [kk for kk in keys if kk[0] < nxt]
            if len(keys) < 2:
                continue
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
    EVENTS.append((f, "vibration", None))
    return f + dur

def burst(frame, origin, n, mat, spread=1.0, up=2.5, size=0.09, life=24, gravity=9.0, floor=0.0):
    nxt = cut_after(frame) - 1
    for i in range(n):
        o = box("p", (1, 1, 1), mat, (0, 0, 0), origin_bottom=False)
        s = size * (0.6 + random.random() * 0.8)
        vel = V((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up))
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

BREAK_ORE = mc.material(["block/diamond_ore.png"])
BREAK_DS = mc.material(["block/deepslate.png"])
BREAK_SC = mc.material(["block/sculk.png"], emission=1.5)

# ================================================================== items
def item_obj(name, tex, px_size=0.028, grip=None):
    img = mc._img(tex)
    Wd, H = img.size
    pix = list(img.pixels)
    opaque = [(x, y) for y in range(H) for x in range(Wd) if pix[((H - 1 - y) * Wd + x) * 4 + 3] > 0.5]
    if grip is None:
        grip = (sum(q[0] for q in opaque) / len(opaque), sum(q[1] for q in opaque) / len(opaque))
    gx, gy = grip
    Vv, F, U = [], [], []
    s = px_size
    for (x, y) in opaque:
        x0 = (x - gx - 0.5 + 0.5) * s; z0 = (gy - y - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(Vv); Vv += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc]); U += [((x + 0.5) / Wd, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.5))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

ATTACHED = {}
def hide(thing, frame, hidden):
    if isinstance(thing, mc.Rig):
        obs = [thing.root] + [p[0] for p in thing.parts.values()] + ATTACHED.get(thing.name, [])
    else:
        obs = [thing] + list(thing.children)
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)

def okey(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.keyframe_insert("scale", frame=f)

steve = mc.steve("Steve")
alex = mc.alex("Alex")
warden = mc.warden("Warden")

def socket(rig, part, name, loc_px, rot):
    s = link(bpy.data.objects.new(name, None))
    s.parent = rig[part]; s.location = V(loc_px) * P; s.rotation_mode = "XYZ"; s.rotation_euler = [R(a) for a in rot]
    s["rest_rot"] = tuple(rot)
    return s
TOOL_ROT = (0, 45, -90)        # tools/flat items lie in the arm's side plane, handle pointing out of the fist
BOW_ROT = (0, 225, -90)      # bow vertical with the string toward the archer when the arm points at the target
BOW_IDLE = (0, -45, -90)     # bow upright when the arm hangs
A_SOCK = socket(alex, "arm_r", "AlexHand", (-0.5, 0, -9.5), TOOL_ROT)
A_BOWS = socket(alex, "arm_r", "AlexBowHand", (-0.5, 0, -9.5), BOW_IDLE)
A_DSOCK = socket(alex, "arm_r", "AlexDiaHand", (-0.5, -0.5, -10.5), (0, 0, -90))
S_SOCK = socket(steve, "arm_r", "SteveHand", (-1, -0.5, -10.5), (0, 0, -90))
PICK = item_obj("Pickaxe", "item/iron_pickaxe.png", 0.03, grip=(3.5, 12.5)); PICK.parent = A_SOCK
BOW = {}
for k_, t_ in (("idle", "item/bow.png"), ("p0", "item/bow_pulling_0.png"), ("p1", "item/bow_pulling_1.png"), ("p2", "item/bow_pulling_2.png")):
    o = item_obj("Bow_" + k_, t_, 0.032, grip=(4.0, 4.0)); o.parent = A_BOWS; BOW[k_] = o
DIA_S = item_obj("DiamondSteve", "item/diamond.png", 0.024); DIA_S.parent = S_SOCK
DIA_A = item_obj("DiamondAlex", "item/diamond.png", 0.024); DIA_A.parent = A_DSOCK
DIA_E = item_obj("DiamondEntity", "item/diamond.png", 0.02)          # the dropped item (hook -> push)
DIA_T = item_obj("DiamondToss", "item/diamond.png", 0.02)            # thrown by Steve (toss)
ATTACHED["Alex"] = [PICK] + list(BOW.values()) + [DIA_A]
ATTACHED["Steve"] = [DIA_S]
for o in [PICK, DIA_S, DIA_A, DIA_E, DIA_T] + list(BOW.values()):
    hide(o, 0, True)
VIS = {}
def show_item(o, f0, f1):
    """visible on [f0, f1] (inclusive)"""
    hide(o, f0, False); hide(o, f1 + 1, True)

ARROW_MAT = mc.material(["entity/projectiles/arrow.png"], alpha=True)
def arrow_obj(name="Arrow"):
    L, Hh = 0.62, 0.2
    Vv, F, U = [], [], []
    for rot in (0, 90):
        c, s = math.cos(R(rot)), math.sin(R(rot))
        n = len(Vv)
        Vv += [(-L / 2, -Hh / 2 * c, -Hh / 2 * s), (L / 2, -Hh / 2 * c, -Hh / 2 * s), (L / 2, Hh / 2 * c, Hh / 2 * s), (-L / 2, Hh / 2 * c, Hh / 2 * s)]
        F.append([n, n + 1, n + 2, n + 3]); U += [(0, 1 - 5 / 32), (0.5, 1 - 5 / 32), (0.5, 1), (0, 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(ARROW_MAT)
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "QUATERNION"
    return o

# ================================================================== faces (painted skin swaps)
def face_variants(rig, skin, folder, variants):
    im0 = mc._img(skin); W_, H_ = im0.size; px0 = list(im0.pixels)
    mat = rig["head"].data.materials[0]
    nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
    socks = {}
    for vname, edits in variants.items():
        px = list(px0)
        for (x, y), col in edits:
            i = ((H_ - 1 - y) * W_ + x) * 4; px[i:i + 4] = [c / 255 for c in col] + [1.0]
        fn = f"{rig.name.lower()}_{vname}.png"
        im = bpy.data.images.new(fn, W_, H_, alpha=True); im.pixels = px
        im.filepath_raw = os.path.join(mc.TEX, folder, fn); im.file_format = "PNG"; im.save()
        base_out = [l for l in nt.links if l.to_socket == b.inputs["Base Color"]][0].from_socket
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = mc._img(f"{folder}/{fn}"); tn.interpolation = "Closest"
        mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[0].default_value = 0
        nt.links.new(base_out, mx.inputs[1]); nt.links.new(tn.outputs["Color"], mx.inputs[2])
        nt.links.new(mx.outputs[0], b.inputs["Base Color"])
        socks[vname] = mx.inputs[0]
    return socks
_SK = (0xEF, 0xDA, 0xBF); _WH = (0xFF, 0xFF, 0xFF); _GR = (0x23, 0x62, 0x24); _MO = (0x6A, 0x2E, 0x22)
_TEETH = (0xFF, 0xF4, 0xEA); _DK = (0x28, 0x0F, 0x05)
_ABR = (0x9A, 0x55, 0x22)
ALEX_FACES = face_variants(alex, "entity/player/slim/alex.png", "entity/player/slim", {
    "happy": [((10, 14), _MO), ((13, 14), _MO), ((11, 15), _MO), ((12, 15), _MO), ((11, 14), _TEETH), ((12, 14), _TEETH),
              ((9, 12), _SK), ((14, 12), _SK)],
    "smile": [((10, 14), _MO), ((13, 14), _MO), ((11, 15), _MO), ((12, 15), _MO), ((11, 14), _SK), ((12, 14), _SK)],
    # worried: brows pulled up in the middle, eyes taller, small tense mouth
    "worried": [((9, 11), _WH), ((10, 11), _GR), ((13, 11), _GR), ((14, 11), _WH), ((10, 10), _ABR), ((13, 10), _ABR),
                ((11, 14), _MO), ((12, 14), _MO), ((10, 15), _MO), ((13, 15), _MO)],
    "wide": [((9, 11), _WH), ((10, 11), _GR), ((13, 11), _GR), ((14, 11), _WH), ((10, 10), _ABR), ((13, 10), _ABR),
             ((11, 14), _MO), ((12, 14), _MO), ((11, 15), _MO), ((12, 15), _MO)],
})
_SSK = (0xAA, 0x72, 0x59); _SBR = (0x34, 0x25, 0x12); _SPU = (0x52, 0x3D, 0x89)
STEVE_FACES = face_variants(steve, "entity/player/wide/steve.png", "entity/player/wide", {
    # smug: one brow down over a half-lidded eye, lopsided toothy grin pulled up on one side
    "smirk": [((9, 11), _SBR), ((10, 11), _SBR), ((13, 10), _SBR), ((14, 10), _SBR), ((9, 12), _SSK), ((14, 12), (0xDD, 0xDD, 0xDD)),
              ((11, 14), _DK), ((12, 14), _TEETH), ((13, 14), _TEETH), ((14, 13), _DK), ((13, 13), _DK)],
    "laugh": [((10, 14), _DK), ((11, 14), _TEETH), ((12, 14), _TEETH), ((13, 14), _DK), ((10, 15), _DK), ((11, 15), _DK), ((12, 15), _DK), ((13, 15), _DK),
              ((9, 12), _SBR), ((10, 12), _SBR), ((13, 12), _SBR), ((14, 12), _SBR), ((9, 11), _SSK), ((14, 11), _SSK)],
    # terror: tall white eyes with tiny pupils, brows shot up, mouth open
    "fear": [((9, 11), _WH), ((10, 11), _WH), ((13, 11), _WH), ((14, 11), _WH), ((9, 12), _WH), ((10, 12), _SPU), ((13, 12), _SPU), ((14, 12), _WH),
             ((9, 10), _SBR), ((10, 10), _SBR), ((13, 10), _SBR), ((14, 10), _SBR),
             ((11, 14), _DK), ((12, 14), _DK), ((11, 15), _DK), ((12, 15), _DK), ((10, 15), _DK), ((13, 15), _DK)],
})
def face(rig, f, which=None):
    socks = ALEX_FACES if rig is alex else STEVE_FACES
    for k_, s_ in socks.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)
face(alex, 0, None); face(steve, 0, None)

# warden bioluminescent heartbeat
wmat = warden["body"].data.materials[0]
wb = wmat.node_tree.nodes["Principled BSDF"]
glow = wmat.node_tree.nodes.new("ShaderNodeTexImage"); glow.image = mc._img("entity/warden/warden_bioluminescent_layer.png"); glow.interpolation = "Closest"
wmat.node_tree.links.new(glow.outputs["Color"], wb.inputs["Emission Color"])
GLOW = wb.inputs["Emission Strength"]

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
def face_to(rig, b, frm=None):
    return near(yaw_of(rig), yaw_to(frm if frm is not None else where(rig), b))
def head_to(rig, b, base_yaw=None, hz=1.62):
    """head yaw (deg, relative to the root yaw) and pitch to look at world point b."""
    p = where(rig) + V((0, 0, hz))
    d = V(b) - p
    yw = math.degrees(math.atan2(d.x, -d.y)) - (yaw_of(rig) if base_yaw is None else base_yaw)
    while yw > 180: yw -= 360
    while yw < -180: yw += 360
    pitch = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return max(-75, min(75, yw)), pitch

def rest(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts}
    kw.update(extra)
    rig.key(f, **kw)

def walk(rig, f0, f1, p0, p1, yaw=None, period=16, amp=32, bob=0.04, arms=True, lean=4, zf=None, head=None,
         ramp=True, arm_hold=None, arm_amp=0.85, legs_back=0.0):
    step = max(2, period // 4)
    for fs in range(f0 + period // 4, f1, max(2, period // 2)):
        t_ = (fs - f0) / max(1, f1 - f0)
        pp = V(p0).lerp(V(p1), t_)
        EVENTS.append((fs, "step", {"rig": rig.name, "x": round(pp.x, 2), "run": period <= 8}))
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
        kw = {"leg_r": (s + legs_back, 0, 0), "leg_l": (-s + legs_back, 0, 0)}
        if "body" in rig.parts:
            kw["body"] = (lean, 0, 0)
        if head is not None:
            kw["head"] = head
        if arms and "arm_r" in rig.parts:
            ar = (-s * arm_amp, 0, 0)
            if arm_hold is not None:
                ar = (arm_hold[0] - s * 0.25, arm_hold[1], arm_hold[2])
            kw.update({"arm_r": ar, "arm_l": (s * arm_amp, 0, 0)})
        rig.key(f, **kw)

SNEAK_BODY = 28
def sneak(rig, f, hz=0.0, hp=0.0, arm_r=None, arm_l=None):
    rig.key(f, body=(SNEAK_BODY, 0, 0), head=(-SNEAK_BODY + hp, 0, hz))
    rig.key(f, arm_r=arm_r if arm_r is not None else (-26, 0, 0), arm_l=arm_l if arm_l is not None else (-26, 0, 0))
    rig.key(f, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
def sneak_walk(rig, f0, f1, p0, p1, yaw=None, head=None, arm_r=None, arm_l=None):
    """slow crouched walk: body pitched, short steps, arms forward."""
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(rig) if rig.name in _root else 0, yaw_to(p0, p1))
    period = 18
    frames = list(range(f0, f1, 4)) + [f1]
    for fs in range(f0 + 4, f1, 9):
        EVENTS.append((fs, "step", {"rig": rig.name, "x": round(p0.x, 2), "sneak": True}))
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        pos = p0.lerp(p1, t); pos.z = p0.z + (p1.z - p0.z) * t - 0.08
        s = math.sin((f - f0) / period * 2 * math.pi) * 22 * (0 if f == f1 else 1)
        if f == f1:
            pos.z = p1.z - 0.08
        root(rig, f, loc=pos, yaw=yaw)
        rig.key(f, leg_r=(s + 8, 0, 0), leg_l=(-s + 8, 0, 0), body=(SNEAK_BODY, 0, 0),
                head=head if head is not None else (-SNEAK_BODY + 4, 0, 0),
                arm_r=arm_r if arm_r is not None else (-28 - s * 0.4, 0, 0), arm_l=arm_l if arm_l is not None else (-28 + s * 0.4, 0, 0))

def hop(rig, f0, p0, p1, h=0.55, dur=10, land_z=None):
    """anticipation crouch -> jump arc -> landing dip."""
    p0, p1 = V(p0), V(p1)
    lz = p1.z if land_z is None else land_z
    rig.key(f0 - 5, body=(4, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    rig.key(f0 - 1, body=(14, 0, 0), arm_r=(28, 0, 0), arm_l=(28, 0, 0))
    root(rig, f0 - 1, loc=p0 - V((0, 0, 0.06)))
    for k in range(0, dur + 1, 2):
        t = k / dur
        p = p0.lerp(p1, t); p.z = p0.z * (1 - t) + lz * t + 4 * h * t * (1 - t)
        root(rig, f0 + k, loc=p)
    rig.key(f0 + 2, body=(-4, 0, 0), arm_r=(-40, 0, -8), arm_l=(-40, 0, 8), leg_r=(-12, 0, 0), leg_l=(10, 0, 0))
    rig.key(f0 + dur, body=(10, 0, 0), arm_r=(-12, 0, 0), arm_l=(-12, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    root(rig, f0 + dur + 2, loc=V((p1.x, p1.y, lz - 0.05)))
    root(rig, f0 + dur + 6, loc=V((p1.x, p1.y, lz)))
    rig.key(f0 + dur + 6, body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    return f0 + dur

def clear_after(rig, a, b):
    ad = rig.root.animation_data
    if not (ad and ad.action):
        return
    for fc in ad.action.fcurves:
        if fc.data_path in ("location", "rotation_euler"):
            for k in [k for k in fc.keyframe_points if a < k.co.x <= b][::-1]:
                fc.keyframe_points.remove(k)

def tendril_twitch(f, amp=35):
    for k, a in ((0, 0), (2, amp), (5, -amp * 0.6), (8, amp * 0.4), (12, 0)):
        warden.key(f + k, tendril_r=(0, -a, 0), tendril_l=(0, a, 0))

GLOW_OVERRIDE = []
ZIPS = []            # (item object, frame, rig) pickups resolved after all rig keys
def item_spin(o, f0, f1, base, phase=0.0, bob=0.06):
    """dropped-item idle: slow spin around Z and a gentle bob (Minecraft item entity)."""
    for f in range(f0, f1 + 1, 3):
        t = (f - f0) / 30.0
        okey(o, f, loc=V(base) + V((0, 0, 0.13 + bob * (1 + math.sin(t * 3.0 + phase)) / 2)), rot=(0, 0, math.degrees(phase + t * 2.2)))

# ================================================================== lighting
world = bpy.data.worlds.new("Sky"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn["Background"]
tcw = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
ramp_ = wn.new("ShaderNodeValToRGB")
wl.new(tcw.outputs["Generated"], sep.inputs[0]); wl.new(sep.outputs["Z"], mr.inputs[0])
mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.55
wl.new(mr.outputs[0], ramp_.inputs[0])
ramp_.color_ramp.elements[0].color = (*mc.srgb((0.86, 0.9, 0.98)), 1)
ramp_.color_ramp.elements[1].color = (*mc.srgb((0.36, 0.58, 0.96)), 1)
wl.new(ramp_.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.25
world.mist_settings.start = 1.5; world.mist_settings.depth = 20.0; world.mist_settings.falloff = "QUADRATIC"
sun = mc.sun(rot=(52, 0, 40), energy=5.2, color=(1.0, 0.88, 0.66), name="Sun")
sun.data.angle = R(2.5)

def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
# room A ambience: warm bounce from the torch side, cool spill from the Deep Dark tunnel
area("A_amb", (12.0, -0.5, 4.6), 7.0, 210, (1.0, 0.82, 0.64), look=(12.0, -0.5, 0.0))
ORE_FILL = mc.point_light((13.9, 1.25, 1.55), energy=35, color=mc.srgb((1.0, 0.7, 0.42)), name="OreFill", size=0.4)
mc.point_light((6.0, 0.0, 1.5), energy=70, color=mc.srgb((0.2, 0.72, 0.95)), name="TunnelGlow", size=0.8)
mc.point_light((1.5, 0.0, 1.2), energy=90, color=mc.srgb((0.15, 0.7, 0.95)), name="TunnelGlow2", size=0.8)
# Deep Dark: dim soul-blue sky glow from the dome + scattered sculk glows near the floor
area("D_amb", (-6.5, 0.5, 7.5), 12.0, 260, (0.3, 0.62, 0.85), look=(-6.5, 0.5, 0.0))
for (gx, gy) in ((-2, 3), (-5, -4), (-9, 5), (-12, -1), (-7, 0), (-3, -1), (-10, -5), (-1, 6), (-13, 3), (-6, 7)):
    mc.point_light((gx, gy, 0.35), energy=28, color=mc.srgb((0.15, 0.75, 0.95)), name="SculkGlow", size=0.6)
for (gx, gy) in ((-16, 2.5), (-19, 4.0)):
    mc.point_light((gx, gy, 1.2), energy=20, color=mc.srgb((0.15, 0.7, 0.95)), name="FarGlow", size=0.6)

# per-shot three-point rig (key / rim / fill), keyed constant per shot
def spot(name):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.spot_size = R(75); l.spot_blend = 0.85; l.shadow_soft_size = 0.5
    return link(bpy.data.objects.new(name, l))
KEY, RIM, FILL, RIM2 = spot("Key"), spot("Rim"), spot("Fill"), spot("Rim2")
SET_LIGHT = {
    "A": {"key": ((1.0, 0.78, 0.55), 70), "rim": ((0.45, 0.78, 1.0), 150), "fill": ((0.6, 0.62, 0.7), 22)},
    "D": {"key": ((0.72, 0.86, 1.0), 55), "rim": ((0.2, 0.85, 1.0), 190), "fill": ((0.35, 0.55, 0.7), 22)},
    "X": {"key": ((1.0, 0.9, 0.75), 0), "rim": ((1.0, 0.86, 0.62), 160), "fill": ((0.7, 0.8, 1.0), 40)},
}
def _rot2(v, deg):
    c, s = math.cos(R(deg)), math.sin(R(deg))
    return V((v.x * c - v.y * s, v.x * s + v.y * c, 0))
def _aim(o, loc, tgt):
    o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
def shot_lights(n, subj, cam_loc, side=1, kmul=1.0, rmul=1.0, fmul=1.0, subj2=None, r2mul=0.0):
    f0 = S(n)
    L_ = SET_LIGHT[SET_OF[n]]
    subj = V(subj); d = V(cam_loc) - subj; d.z = 0; d.normalize()
    k_loc = subj + _rot2(d, side * 42) * 2.1 + V((0, 0, 1.0))
    r_loc = subj + _rot2(-d, -side * 28) * 1.9 + V((0, 0, 1.3))
    f_loc = subj + _rot2(d, -side * 35) * 2.4 + V((0, 0, 0.2))
    for o, loc, (col, e), mul in ((KEY, k_loc, L_["key"], kmul), (RIM, r_loc, L_["rim"], rmul), (FILL, f_loc, L_["fill"], fmul)):
        _aim(o, loc, subj)
        o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
        o.data.color = mc.srgb(col); o.data.energy = e * mul
        o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
    if subj2 is not None and r2mul > 0:
        s2 = V(subj2); d2 = V(cam_loc) - s2; d2.z = 0; d2.normalize()
        _aim(RIM2, s2 + _rot2(-d2, side * 25) * 1.8 + V((0, 0, 1.4)), s2)
        RIM2.data.color = mc.srgb(L_["rim"][0]); RIM2.data.energy = L_["rim"][1] * r2mul
    else:
        RIM2.data.energy = 0
    RIM2.keyframe_insert("location", frame=f0); RIM2.keyframe_insert("rotation_euler", frame=f0)
    RIM2.data.keyframe_insert("energy", frame=f0); RIM2.data.keyframe_insert("color", frame=f0)

WKEY = mc.point_light((0, 0, 0), energy=0, color=mc.srgb((0.8, 0.92, 1.0)), name="WardenKey", size=1.0)
def wkey(n, loc, e=120):
    f0 = S(n)
    WKEY.location = loc; WKEY.keyframe_insert("location", frame=f0)
    WKEY.data.energy = e; WKEY.data.keyframe_insert("energy", frame=f0)

# ================================================================== camera + compositor
cam = mc.camera(lens=24)
cam.data.clip_start = 0.03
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
    CAMS[n] = (V(a), V(la))
SHAKES = []
def shake(f, n=4, amt=0.04):
    SHAKES.append((f, f + n, amt))

sc.use_nodes = True
cn = sc.node_tree; cn.nodes.clear()
sc.view_layers[0].use_pass_mist = True
rl = cn.nodes.new("CompositorNodeRLayers")
FOG_RGB = cn.nodes.new("CompositorNodeRGB")
FOG_AMT = cn.nodes.new("CompositorNodeValue")
fm = cn.nodes.new("CompositorNodeMath"); fm.operation = "MULTIPLY"
cn.links.new(rl.outputs["Mist"], fm.inputs[0]); cn.links.new(FOG_AMT.outputs[0], fm.inputs[1])
fogmix = cn.nodes.new("CompositorNodeMixRGB")
cn.links.new(fm.outputs[0], fogmix.inputs[0]); cn.links.new(rl.outputs["Image"], fogmix.inputs[1]); cn.links.new(FOG_RGB.outputs[0], fogmix.inputs[2])
glare = cn.nodes.new("CompositorNodeGlare"); glare.glare_type = "FOG_GLOW"; glare.quality = "MEDIUM"; glare.threshold = 0.9; glare.size = 7; glare.mix = -0.72
cn.links.new(fogmix.outputs[0], glare.inputs[0])
DARK = cn.nodes.new("CompositorNodeValue")
dmix = cn.nodes.new("CompositorNodeMixRGB"); dmix.inputs[2].default_value = (0, 0, 0, 1)
cn.links.new(DARK.outputs[0], dmix.inputs[0]); cn.links.new(glare.outputs[0], dmix.inputs[1])
ell = cn.nodes.new("CompositorNodeEllipseMask"); ell.width = 0.95; ell.height = 0.9
blur = cn.nodes.new("CompositorNodeBlur"); blur.use_relative = True; blur.factor_x = 22; blur.factor_y = 22; blur.filter_type = "GAUSS"
cn.links.new(ell.outputs[0], blur.inputs[0])
vig = cn.nodes.new("CompositorNodeMixRGB"); vig.blend_type = "MULTIPLY"; vig.inputs[0].default_value = 0.42
cn.links.new(dmix.outputs[0], vig.inputs[1]); cn.links.new(blur.outputs[0], vig.inputs[2])
comp = cn.nodes.new("CompositorNodeComposite")
cn.links.new(vig.outputs[0], comp.inputs[0])
FOGS = {"A": ((0.07, 0.055, 0.045), 0.28), "D": ((0.02, 0.085, 0.11), 0.55), "X": ((0.78, 0.86, 1.0), 0.12)}
def fog_key(f, set_):
    col, amt = FOGS[set_]
    FOG_RGB.outputs[0].default_value = (*mc.srgb(col), 1); FOG_RGB.outputs[0].keyframe_insert("default_value", frame=f)
    FOG_AMT.outputs[0].default_value = amt; FOG_AMT.outputs[0].keyframe_insert("default_value", frame=f)
for n, _ in SHOT_LIST:
    fog_key(S(n), SET_OF[n])
DARK.outputs[0].default_value = 0.0; DARK.outputs[0].keyframe_insert("default_value", frame=0)
DARK_KEYS = []
def darkness(f, peak=0.82, dur=18):
    peak = min(0.95, peak + 0.12)
    """Darkness effect: brief whole-frame dark pulse (ease in fast, hold, ease out)."""
    nxt = cut_after(f) - 1
    for ff, v in ((f - 1, 0.0), (f + 4, peak), (f + 4 + dur // 3, peak * 0.9), (f + dur, 0.0)):
        if ff <= nxt:
            DARK_KEYS.append((ff, v))
    if f + dur > nxt:
        DARK_KEYS.append((nxt, 0.0))
    EVENTS.append((f, "darkness", None))

# ================================================================== world placements
SN1 = sensor("SN1", -4, 0)
SN2 = sensor("SN2", -7, -2)
for i_, (x_, y_) in enumerate(((-12, -4), (-2, 5), (-10, 6), (-5, -6), (-9, -6), (1, 1))):
    if (x_, y_) == (1, 1):
        continue
    sensor(f"SNd{i_}", x_, y_)
SH1 = shrieker("SH1", -8, 2)
SH2 = shrieker("SH2", -1, -1)
shrieker("SHd1", -13, -5); shrieker("SHd2", -3, 7); shrieker("SHd3", -11, -6)
# crack overlay at the warden's spawn (3x3 floor cells), destroy stages 0-9
WP = V((-10.0, -3.5, 0.0))
FLOOR_CRACK = []
# destroy_stage_5..9 PNGs are palette images that Blender misreads (the whole tile turns into crack = a flat glowing
# sheet); only stages 0-4 (LA) are used, and heavier stages are built by stacking rotated stage-4/3/2 layers.
FC_MATS = [crack_mat(s_, f"FCrack{s_}", glow=5.0) for s_ in range(5)]
FC_LAYERS = {0: [(0, 0)], 1: [(1, 0)], 2: [(2, 0)], 3: [(3, 0)], 4: [(4, 0)], 5: [(4, 0), (2, 1)], 6: [(4, 0), (3, 1)],
             7: [(4, 0), (4, 1)], 8: [(4, 0), (4, 1), (2, 2)], 9: [(4, 0), (4, 1), (4, 2), (3, 3)]}
_UVR = [(0, 0), (1, 0), (1, 1), (0, 1)]
for s_ in range(10):
    Vv, F, U, MI = [], [], [], []
    for li, (st, rot) in enumerate(FC_LAYERS[s_]):
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                if abs(di) == 2 and abs(dj) == 2:
                    continue
                x0, y0 = WP.x + di - 0.5, WP.y + dj - 0.5; z0 = 0.004 + li * 0.002
                n = len(Vv); Vv += [(x0, y0, z0), (x0 + 1, y0, z0), (x0 + 1, y0 + 1, z0), (x0, y0 + 1, z0)]
                F.append([n, n + 1, n + 2, n + 3]); U += [_UVR[(q + rot + di + dj) % 4] for q in range(4)]
                MI.append(st)
    me = bpy.data.meshes.new(f"FloorCrack{s_}"); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    for m_ in FC_MATS:
        me.materials.append(m_)
    for pi_, p_ in enumerate(me.polygons):
        p_.material_index = MI[pi_]
    o = link(bpy.data.objects.new(me.name, me)); hide(o, 0, True)
    FLOOR_CRACK.append(o)
def crack_stage(objs, f, stage):
    """show destroy stage `stage` (None hides all) from frame f."""
    for q, o in enumerate(objs):
        hide(o, f, q != stage)
for o in CRACKS:
    hide(o, 0, True)

# ================================================================== positions
AL0 = V((12.95, 0.0, 0.0))                  # Alex mining the ore at the foot of the rock (faces +X)
ORE_C = V((14.0, 0.0, 0.5)); ORE_W = V((13.6, 0.0, 0.75))
D0 = V((12.3, 1.25, 0.0))                   # the diamond pops out, arcs past her face and lands a step to her left
A1 = AL0 + (D0 - AL0).normalized() * 0.3    # she turns and leans toward it
_fA = (D0 - A1).normalized(); _leftA = V((-_fA.y, _fA.x, 0))
P_S = A1 + _leftA * 0.95                    # Steve punches her left side
S_START = P_S + _leftA * 1.25 - _fA * 0.2
_kb = (A1 - P_S).normalized()
A_FLY = A1 + _kb * 0.45; A3 = A1 + _kb * 0.66
S2 = D0 + (P_S - D0).normalized() * 0.38    # Steve after stepping onto the diamond
SIT_Z = -0.58
ALX = V((-3.0, -2.6, 0.0))                  # Alex's hiding spot in the Deep Dark
STOP1 = V((-6.0, 0.35, 0.0))
NEAR2 = V((-6.35, -1.45, 0.0))
SN2P = V((-7.0, -2.0, 0.5))                 # standing on SN2
W2 = V((SN2P.x, SN2P.y, 0)) + (V((WP.x, WP.y, 0)) - V((SN2P.x, SN2P.y, 0))).normalized() * 1.12
TGT = V((-22.47, far_jc(-22.47), 1.5))      # the arrow's wall
TUN_IN = V((-13.2, 1.9, 0.0)); TUN_DEEP = V((-15.6, 2.95, 0.0))
AF = V((99.2, 7.4, 0.0)); SF = V((101.0, 7.6, 0.0))
def fcam(center, az, H, lens=24, dz=0.0, look_dz=0.0):
    """camera on azimuth az (deg, from the subject toward the camera) at the distance where a frame H metres tall fits."""
    d = H * lens / 36.0
    c = V(center)
    return c + V((math.cos(R(az)) * d, math.sin(R(az)) * d, dz)), c + V((0, 0, look_dz))
HOOK_C = V((13.42, 0.08, 1.3))
HOOK_CAM = fcam(HOOK_C, 44, 2.05, 24, dz=0.12)
def rel_cam(base, yaw_deg, rel):
    c = _rot2(V((rel.x, rel.y, 0)), yaw_deg - 90)
    return base + V((c.x, c.y, rel.z))

# ================================================================== STORY
for r_ in (steve, alex, warden):
    rest(r_, 0)
root(warden, 0, loc=V((WP.x, WP.y, -3.4)), yaw=yaw_to(WP, SN2P))
hide(warden, 0, True)
root(steve, 0, loc=V((11.0, 6.0, 0)), yaw=0)
hide(steve, 0, True); hide(steve, S("push"), False)
root(alex, 0, loc=AL0, yaw=90)
crack_stage(FLOOR_CRACK, 0, None)
GLOW.default_value = 0.8; GLOW.keyframe_insert("default_value", frame=0)
for nm_, s_ in SENSORS.items():
    s_["act"].default_value = 0; s_["act"].keyframe_insert("default_value", frame=0)
    s_["emi"].default_value = 1.0; s_["emi"].keyframe_insert("default_value", frame=0)
for nm_, s_ in SHRIEKERS.items():
    s_["emi"].default_value = 0.8; s_["emi"].keyframe_insert("default_value", frame=0)
    s_["light"].data.energy = 0; s_["light"].data.keyframe_insert("energy", frame=0)

def pick_swing(f_strike, wind_from=None):
    """pickaxe strike: arm winds up high, chops down onto the ore on f_strike, follows through."""
    if wind_from is not None:
        alex.key(wind_from, arm_r=(-150, 0, -6), body=(-4, 0, 0))
    alex.key(f_strike - 2, arm_r=(-120, 0, -6), body=(4, 0, 0))
    alex.key(f_strike, arm_r=(-61, 0, -4), body=(11, 0, 0), head=(16, 0, 0))
    alex.key(f_strike + 2, arm_r=(-55, 0, -4), body=(12, 0, 0))
    EVENTS.append((f_strike, "pick", None))

# ---------------- 1 HOOK: Alex's pickaxe breaks the diamond ore; the diamond pops out; her face lights up
f = S("hook")
show_item(PICK, 0, S("bow") + 9)
snap(alex, f, loc=AL0, yaw=90); rest(alex, f)
alex.key(f, arm_r=(-96, 0, -6), body=(6, 0, 0), head=(12, 0, 0), arm_l=(-12, 0, 6))
crack_stage(CRACKS, f, 2)          # stages >= 5 are palette PNGs that Blender misreads: stay on 0-4
pick_swing(f + 3)
crack_stage(CRACKS, f + 3, 4)
# the ore must read as diamond ore on frame 0: a warm key on its camera-facing faces during the hook only
for ff_, e_ in ((0, 160.0), (E("hook"), 160.0), (S("push"), 35.0)):
    ORE_FILL.data.energy = e_; ORE_FILL.data.keyframe_insert("energy", frame=ff_)
ORE_FILL.location = V((14.6, 1.35, 1.75))   # just behind the hook camera
alex.key(f + 8, arm_r=(-150, 0, -6), body=(-2, 0, 0), head=(12, 0, 0))
pick_swing(f + 12)
crack_stage(CRACKS, f + 12, None)
hide(ore, 0, False); hide(ore, f + 12, True)
EVENTS.append((f + 12, "ore_break", None))
burst(f + 12, ORE_C + V((-0.2, 0, 0.2)), 16, BREAK_ORE, spread=1.0, up=2.6, size=0.08, life=22)
# the diamond item pops out of the broken ore, arcs past her and lands a step to her right
DIA_START = ORE_C + V((-0.15, 0.05, 0.1))
show_item(DIA_E, f + 12, S("push") + 40)
for k in range(0, 17):
    t = k / 16
    p = DIA_START.lerp(D0 + V((0, 0, 0.13)), t); p.z = DIA_START.z * (1 - t) + 0.13 * t + 2.05 * 4 * t * (1 - t)
    okey(DIA_E, f + 12 + k, loc=p, rot=(k * 6, 0, k * 22))
okey(DIA_E, f + 31, loc=D0 + V((0, 0, 0.27)), rot=(0, 0, 400))
okey(DIA_E, f + 34, loc=D0 + V((0, 0, 0.14)), rot=(0, 0, 430))
item_spin(DIA_E, f + 36, S("push") + 30, D0, phase=R(430))
EVENTS.append((f + 28, "item_land", None))
alex.key(f + 18, arm_r=(-22, 0, 0), body=(4, 0, 0))
alex.key(f + 14, head=(4, 0, 6))
face(alex, f + 14, "wide")
alex.key(f + 19, head=(-16, 0, 22), body=(2, 0, 4))              # watches it fly up past her face
face(alex, f + 20, "happy")
alex.key(f + 24, head=(-8, 0, 40), body=(4, 0, 8))
alex.key(f + 30, head=(20, 0, 50), body=(8, 0, 12), arm_l=(-16, 0, 8))     # ...and land beside her
alex.key(E("hook"), head=(24, 0, 52), body=(9, 0, 14))
shot("hook", HOOK_CAM[0], HOOK_CAM[1], HOOK_CAM[0] + (HOOK_CAM[1] - HOOK_CAM[0]) * 0.06, HOOK_CAM[1], lens0=24)
shot_lights("hook", AL0 + V((0, 0, 1.4)), HOOK_CAM[0], side=-1, kmul=0.9, rmul=1.0)
shake(f + 12, 4, 0.015)

# ---------------- 2 PUSH: she turns to it; Steve's fist knocks her back, she falls; he walks over the diamond: picked up
f = S("push")
Y_D = near(90, yaw_to(A1, D0))
snap(alex, f, loc=AL0, yaw=100); face(alex, f, "happy")
alex.key(f, head=(20, 0, 40), body=(6, 0, 10), arm_r=(-22, 0, 0), arm_l=(-12, 0, 0))
root(alex, f + 5, loc=AL0, yaw=Y_D)
alex.key(f + 5, head=(14, 0, -6), body=(4, 0, 0))
walk(alex, f + 5, f + 12, AL0, A1, yaw=Y_D, period=10, amp=22, lean=6, arm_hold=(-18, 0, 0))
alex.key(f + 13, head=(28, 0, 0), body=(20, 0, 0), arm_l=(-48, 0, 6), arm_r=(-22, 0, 0))     # bends to reach for it
face(alex, f + 13, "happy")
F_PUNCH = f + 14
snap(steve, f, loc=S_START, yaw=yaw_to(S_START, P_S)); rest(steve, f)
walk(steve, f, f + 11, S_START, P_S, yaw=yaw_to(S_START, P_S), period=10, amp=30, lean=5)
Y_SP = near(yaw_of(steve), yaw_to(P_S, A1) + 19)
root(steve, f + 11, yaw=Y_SP)
steve.key(f + 11, arm_r=(10, 0, 0), body=(-2, 0, 8), head=(6, 0, 0))
steve.key(F_PUNCH - 3, arm_r=(32, 0, 8), body=(-4, 0, 18), arm_l=(-10, 0, 0))                # wind-up
steve.key(F_PUNCH, arm_r=(-92, 0, -2), body=(8, 0, -14), arm_l=(16, 0, 0))                   # contact
steve.key(F_PUNCH + 4, arm_r=(-80, 0, -2), body=(6, 0, -10))
steve.key(F_PUNCH + 12, arm_r=(-10, 0, 0), body=(0, 0, 0), arm_l=(0, 0, 0))
face(steve, f + 6, "smirk")
EVENTS.append((F_PUNCH, "punch", None))
# knockback: she flies back (east), lands sitting on the floor facing him
Y_SIT = near(Y_D, yaw_to(A3, P_S))
root(alex, F_PUNCH, loc=A1, yaw=Y_D, pitch=0)
alex.key(F_PUNCH, body=(20, 0, 0), head=(28, 0, 0))
face(alex, F_PUNCH + 1, "wide")
root(alex, F_PUNCH + 3, loc=A1.lerp(A_FLY, 0.45) + V((0, 0, 0.16)), yaw=Y_D + 30, pitch=-10)
alex.key(F_PUNCH + 3, body=(-16, 0, 0), head=(-14, 0, 0), arm_r=(-60, 0, -20), arm_l=(-70, 0, 20), leg_r=(-30, 0, 0), leg_l=(-12, 0, 0))
root(alex, F_PUNCH + 7, loc=A_FLY + V((0, 0, 0.04)), yaw=Y_SIT - 10, pitch=-14)
root(alex, F_PUNCH + 10, loc=V((A3.x, A3.y, SIT_Z - 0.04)), yaw=Y_SIT, pitch=-6)
alex.key(F_PUNCH + 10, body=(-18, 0, 0), head=(-6, 0, 0), arm_r=(24, 0, -14), arm_l=(24, 0, 14), leg_r=(-90, 0, 4), leg_l=(-90, 0, -4))
root(alex, F_PUNCH + 14, loc=V((A3.x, A3.y, SIT_Z)), yaw=Y_SIT, pitch=0)
alex.key(F_PUNCH + 14, body=(-10, 0, 0), head=(6, 0, 0), arm_r=(-38, 0, -10), arm_l=(20, 0, 12))
alex.key(E("push"), body=(-10, 0, 0), head=(4, 0, -12), arm_r=(-38, 0, -10), arm_l=(20, 0, 12), leg_r=(-90, 0, 4), leg_l=(-90, 0, -4))
EVENTS.append((F_PUNCH + 10, "fall", None))
shake(F_PUNCH, 5, 0.03)
# Steve steps onto the diamond: it zips into him (entity.item.pickup) and appears in his hand
Y_S2 = near(Y_SP, yaw_to(P_S, S2))
root(steve, F_PUNCH + 8, yaw=Y_SP)
walk(steve, F_PUNCH + 10, F_PUNCH + 21, P_S, S2, yaw=Y_S2, period=12, amp=26, lean=3, arms=False)
steve.key(F_PUNCH + 21, arm_l=(0, 0, 0), head=(18, 0, 0))
F_PICK1 = F_PUNCH + 18
ZIPS.append((DIA_E, F_PICK1, steve, S2))
show_item(DIA_S, F_PICK1 + 3, S("toss") + 15)
okey(S_SOCK, F_PICK1 + 3, rot=(0, 0, -90))
steve.key(F_PICK1 + 3, arm_r=(-10, 0, 0))
steve.key(F_PICK1 + 9, arm_r=(-46, 0, 8), head=(30, 0, -6), body=(2, 0, 0))           # looks at the prize in his hand
steve.key(E("push"), arm_r=(-48, 0, 8), head=(30, 0, -8))
face(steve, F_PICK1 + 6, "smirk")
EVENTS.append((F_PICK1 + 2, "pickup", None))
CAM_PUSH = fcam((A1 + P_S + D0 + A3 * 1.6) / 4.6 + V((0, 0, 1.0)), 104, 3.9, 22, dz=0.15)
shot("push", CAM_PUSH[0], CAM_PUSH[1], CAM_PUSH[0] + V((0.05, 0.1, 0.0)), CAM_PUSH[1], lens0=22)
shot_lights("push", A1 + V((0, 0, 1.0)), CAM_PUSH[0], side=1, subj2=P_S + V((0, 0, 1.0)), r2mul=0.7)

# ---------------- 3 SMIRK: low angle on Steve: smirks, tosses the diamond, runs off toward the blue-glowing tunnel
f = S("smirk")
Y_TO_A = near(Y_S2, yaw_to(S2, A3))
snap(steve, f, loc=S2, yaw=Y_TO_A); rest(steve, f)
face(steve, f, "smirk")
hz, hp = head_to(steve, A3 + V((0, 0, 0.9)), base_yaw=Y_TO_A)
steve.key(f, head=(hp, 6, hz), arm_r=(-62, 0, 10), body=(-5, 0, 6))
# two little tosses with anticipation (hand dips) and follow-through (hand rises after the catch); hand stays below the chin
for (ff, up) in ((f + 5, 0.0), (f + 10, 0.32), (f + 15, 0.0), (f + 19, 0.28), (f + 24, 0.0)):
    okey(DIA_S, ff, loc=V((0, 0, up)), rot=(0, 0, (ff - f) * 24))
for ff, ax in ((3, -54), (6, -74), (10, -64), (15, -60), (17, -53), (19, -73), (24, -60), (26, -55)):
    steve.key(f + ff, arm_r=(ax, 0, 10))                         # dip (anticipation) -> flick -> catch -> give (follow-through)
okey(DIA_S, f + 25, loc=V((0, 0, 0)), rot=(0, 0, 0))
steve.key(f + 8, head=(hp - 6, 12, hz), body=(-8, 0, 8))          # leans back, chin up: smug
steve.key(f + 22, head=(hp - 2, 8, hz), body=(-6, 0, 6))
Y_RUN = near(Y_TO_A, -90)
steve.key(f + 26, head=(0, 0, -50), body=(0, 0, -10))
root(steve, f + 26, yaw=Y_TO_A)
root(steve, f + 31, yaw=Y_RUN)
walk(steve, f + 30, E("smirk"), S2, V((9.1, 0.25, 0)), yaw=Y_RUN, period=8, amp=55, lean=12, bob=0.06, ramp=False,
     arm_hold=(-30, 0, 0), head=(0, 0, 0))
u_ = (A3 - S2); u_.z = 0; u_.normalize(); u_ = _rot2(u_, 34)
CAM_SMIRK = (S2 + u_ * 1.62 + V((0, 0, 0.95)), S2 + V((0, 0, 1.5)))
shot("smirk", CAM_SMIRK[0], CAM_SMIRK[1], CAM_SMIRK[0] - u_ * 0.08, S2 + V((-0.5, -0.2, 1.45)), lens0=24)
shot_lights("smirk", S2 + V((0, 0, 1.4)), CAM_SMIRK[0], side=-1, kmul=0.9, rmul=1.1)
snap(alex, f, loc=V((A3.x, A3.y, SIT_Z)), yaw=Y_SIT)
alex.key(f, body=(-10, 0, 0), head=(4, 0, -12), arm_r=(-38, 0, -10), arm_l=(20, 0, 12), leg_r=(-90, 0, 4), leg_l=(-90, 0, -4))

# ---------------- 4 RISE: Alex gets up, sees the sculk glow, worried, crouches (sneaking = silent)
f = S("rise")
snap(alex, f, loc=V((A3.x, A3.y, SIT_Z)), yaw=Y_SIT)
face(alex, f, "wide")
alex.key(f, body=(-10, 0, 0), head=(0, 0, -24), arm_r=(-38, 0, -10), arm_l=(20, 0, 12), leg_r=(-90, 0, 4), leg_l=(-90, 0, -4))
alex.key(f + 5, body=(24, 0, 0), head=(-14, 0, -18), arm_r=(-44, 0, -10), arm_l=(10, 0, 12))
root(alex, f + 5, loc=V((A3.x, A3.y, SIT_Z + 0.04)))
alex.key(f + 9, leg_r=(-60, 0, 0), leg_l=(-30, 0, 0))
root(alex, f + 12, loc=V((A3.x, A3.y, -0.28)))
alex.key(f + 12, body=(30, 0, 0), head=(-26, 0, -14), leg_r=(-30, 0, 0), leg_l=(-10, 0, 0))
root(alex, f + 17, loc=A3)
alex.key(f + 17, body=(4, 0, 0), head=(-4, 0, -20), leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(-18, 0, 0), arm_l=(0, 0, 0))
Y_W = near(Y_SIT, 270)
root(alex, f + 19, yaw=Y_SIT)
root(alex, f + 25, yaw=Y_W)
alex.key(f + 21, head=(-2, 0, -16))
alex.key(f + 26, head=(-4, 0, 4), body=(0, 0, 0))
face(alex, f + 22, "worried")
alex.key(f + 30, head=(-2, 0, -2))
alex.key(f + 32, body=(6, 0, 0))
sneak(alex, f + 37, hz=6)
sneak(alex, E("rise"), hz=2, hp=2)
EVENTS.append((f + 36, "sneak_down", None))
CAM_RISE = fcam(A3 + V((0, 0, 1.15)), 128, 3.4, 24, dz=0.05)
shot("rise", CAM_RISE[0], CAM_RISE[1], CAM_RISE[0] + (CAM_RISE[1] - CAM_RISE[0]) * 0.12, CAM_RISE[1], lens0=24)
shot_lights("rise", A3 + V((0, 0, 1.0)), CAM_RISE[0], side=1, kmul=0.7, rmul=1.0)
_aim(RIM2, A3 + V((-2.2, -0.4, 1.4)), A3 + V((0, 0, 1.4)))
RIM2.data.color = mc.srgb((0.2, 0.75, 1.0))
for ff, e in ((S("rise"), 0.0), (S("rise") + 18, 0.0), (S("rise") + 24, 160.0), (E("rise"), 170.0)):
    RIM2.data.energy = e; RIM2.data.keyframe_insert("energy", frame=ff)
RIM2.keyframe_insert("location", frame=S("rise")); RIM2.keyframe_insert("rotation_euler", frame=S("rise"))
RIM2.data.keyframe_insert("color", frame=S("rise"))
snap(steve, f, loc=V((-30.0, -9.0, 0)), yaw=0)

# ---------------- 5 WIDE: the Deep Dark; Steve runs in; his foot hits a sensor: tendrils flare, vibration -> shrieker
f = S("wide")
snap(steve, f, loc=V((0.8, 0.35, 0)), yaw=270); face(steve, f, "smirk")
okey(S_SOCK, f, rot=(0, 0, -90))
def zf_sn1(x, y):
    return 0.5 if abs(x - SN1["pos"].x) < 0.55 and abs(y - SN1["pos"].y) < 0.55 else 0.0
walk(steve, f, f + 26, V((0.8, 0.35, 0)), V((-4.0, 0.0, 0)), yaw=270, period=8, amp=55, lean=12, bob=0.06, ramp=False,
     arm_hold=(-30, 0, 0), zf=zf_sn1)
F_SN1 = f + 23
root(steve, F_SN1, loc=V((-3.85, 0.0, 0.5)))
sensor_flare("SN1", F_SN1)
walk(steve, f + 26, f + 40, V((-4.0, 0.0, 0)), STOP1, yaw=270, period=10, amp=35, lean=6, bob=0.04, ramp=False, arm_hold=(-26, 0, 0))
root(steve, f + 44, loc=STOP1, yaw=262)
steve.key(f + 44, head=(-6, 0, 40), body=(0, 0, 8), arm_r=(-24, 0, 0), arm_l=(0, 0, 0))
steve.key(E("wide"), head=(-4, 0, 62), body=(0, 0, 10))
arr1 = vibration(F_SN1 + 1, SN1["pos"] + V((0, 0, 0.3)), SH2["pos"] + V((0, 0, 0.1)), dur=14)
shriek("SH2", arr1 + 1)
CAM_WIDE = (V((2.55, -0.95, 2.25)), V((-6.0, 0.7, 0.7)))
shot("wide", CAM_WIDE[0], CAM_WIDE[1], V((1.35, -0.85, 2.15)), V((-6.5, 0.9, 0.7)), lens0=18)
shot_lights("wide", V((-3.0, 0.2, 1.2)), CAM_WIDE[0], side=1, kmul=0.4, rmul=1.4)
snap(alex, f, loc=V((-30, -9, 0)), yaw=0)

# ---------------- 6 SHRIEK 1: the shrieker shrieks (warning 1), soul particles rise; the screen pulses dark
f = S("shriek1")
shriek("SH2", f, sound=False)
darkness(f + 10, 0.8, 22)
CAM_SH = (V((1.45, -0.6, 1.05)), V((-1.6, -0.85, 1.1)))
shot("shriek1", CAM_SH[0], CAM_SH[1], CAM_SH[0] + (CAM_SH[1] - CAM_SH[0]) * 0.1, CAM_SH[1] + V((0, 0, 0.1)), lens0=22)
shot_lights("shriek1", SH2["pos"], CAM_SH[0], side=1, kmul=0.5, rmul=0.8)
snap(steve, f, loc=STOP1, yaw=262); steve.key(f, head=(-4, 0, 30), body=(0, 0, 6))
steve.key(f + 6, head=(4, 0, 66), body=(-6, 0, 16), arm_r=(-40, 0, -8), arm_l=(-36, 0, 8))      # spins round at the shriek

# ---------------- 7 LAUGH: Steve flinches, then shrugs and laughs; behind him Alex, crouched, waves "stop!"
f = S("laugh")
CAM_LAUGH = (STOP1 + V((math.cos(R(160)) * 2.2, math.sin(R(160)) * 2.2, 1.25)), STOP1.lerp(ALX, 0.25) + V((0, 0, 1.5)))
Y_LA = yaw_to(STOP1, CAM_LAUGH[0])
snap(steve, f, loc=STOP1, yaw=Y_LA); rest(steve, f)
face(steve, f, "fear")
steve.key(f, head=(14, 0, 40), body=(-8, 0, 14), arm_r=(-46, 0, -10), arm_l=(-40, 0, 10))     # flinch, glances back at it
steve.key(f + 6, head=(4, 0, 62), body=(-4, 0, 18))
steve.key(f + 11, head=(-2, 0, 10), body=(0, 0, 0))
face(steve, f + 15, None)
steve.key(f + 15, head=(0, 0, 0), body=(0, 0, 0), arm_r=(-28, 0, 0), arm_l=(-10, 0, 0))
steve.key(f + 19, arm_r=(-14, 26, 0), arm_l=(-14, -26, 0), head=(-8, 8, 0))                 # shrug
steve.key(f + 22, arm_r=(-14, 30, 0), arm_l=(-14, -30, 0))
face(steve, f + 22, "laugh")
for q, ff in enumerate(range(f + 24, E("laugh"), 4)):
    steve.key(ff, body=(-15 if q % 2 == 0 else 4, 0, 0), head=(-24 if q % 2 == 0 else -6, 0, 0), arm_r=(-38, 0, -18), arm_l=(-38, 0, 18))   # big belly laugh
EVENTS.append((f + 22, "laugh", None))
snap(alex, f, loc=ALX, yaw=yaw_to(ALX, STOP1)); face(alex, f, "worried")
sneak(alex, f, hz=0)
for q, ff in enumerate(range(f + 8, E("laugh") + 1, 5)):
    a = 22 if q % 2 == 0 else -6
    alex.key(ff, arm_r=(-156, a, 0), arm_l=(-156, -a, 0), head=(-SNEAK_BODY - 6, 0, 4 if q % 2 else -4))
shot("laugh", CAM_LAUGH[0], CAM_LAUGH[1], CAM_LAUGH[0] + V((0.06, -0.1, 0.0)), CAM_LAUGH[1], lens0=28)
shot_lights("laugh", STOP1 + V((0, 0, 1.3)), CAM_LAUGH[0], side=1, subj2=ALX + V((0, 0, 1.0)), r2mul=0.8)

# ---------------- 8 JUMP 2 (time passes): Steve hops on another sensor on purpose to mock her: shriek 2 + dark pulse
f = S("jump2")
snap(steve, f, loc=NEAR2, yaw=yaw_to(NEAR2, ALX)); rest(steve, f)
face(steve, f, "smirk")
steve.key(f, head=(0, 0, 0), arm_r=(-30, 0, 0))
steve.key(f + 6, arm_r=(-70, 0, 20), head=(10, 0, -30))                  # points down at the sensor: "watch"
steve.key(f + 12, arm_r=(-20, 0, 0), head=(0, 0, 0))
root(steve, f + 12, yaw=yaw_to(NEAR2, ALX))
F_LAND2 = hop(steve, f + 17, NEAR2, SN2P, h=0.5, dur=9)
sensor_flare("SN2", F_LAND2)
EVENTS.append((F_LAND2, "land", "sensor"))
arr2 = vibration(F_LAND2 + 1, SN2["pos"] + V((0, 0, 0.3)), SH1["pos"] + V((0, 0, 0.1)))
shriek("SH1", arr2 + 1)
darkness(arr2 + 5, 0.78, 18)
face(steve, F_LAND2 + 2, "laugh")
for q, ff in enumerate(range(F_LAND2 + 8, E("jump2"), 4)):
    steve.key(ff, body=(-14 if q % 2 == 0 else 4, 0, 0), head=(-22 if q % 2 == 0 else -5, 0, 0), arm_r=(-26, 30, 0), arm_l=(-26, -30, 0))
CAM_J2 = (V((-5.0, -3.45, 1.0)), V((-7.2, -0.9, 1.25)))
shot("jump2", CAM_J2[0], CAM_J2[1], V((-5.05, -3.35, 1.0)), V((-7.25, -0.85, 1.25)), lens0=20)
shot_lights("jump2", SN2P + V((0, 0, 1.0)), CAM_J2[0], side=1)
snap(alex, f, loc=ALX, yaw=yaw_to(ALX, SN2P)); sneak(alex, f); face(alex, f, "worried")

# ---------------- 9 SHAKE: close on Alex shaking her head; behind her shriek 3 lights up (montage cut)
f = S("shake")
snap(alex, f, loc=ALX, yaw=yaw_to(ALX, SN2P)); sneak(alex, f); face(alex, f, "worried")
for q, ff in enumerate(range(f + 4, f + 32, 5)):
    alex.key(ff, head=(-SNEAK_BODY + 2, 0, 26 if q % 2 == 0 else -26))
alex.key(f + 34, head=(-SNEAK_BODY + 4, 0, 0))
arr3 = vibration(f + 16, SN2["pos"] + V((0.2, 0.0, 0.6)), SH2["pos"] + V((0, 0, 0.1)), dur=18)
EVENTS.append((f + 14, "sensor_far", None))
shriek("SH2", arr3 + 1)
darkness(arr3 + 6, 0.8, 18)
alex.key(arr3 + 3, head=(-SNEAK_BODY - 4, 0, 62), body=(SNEAK_BODY - 6, 0, 14))           # flinches, glances back at it
alex.key(arr3 + 14, head=(-SNEAK_BODY - 4, 0, 64), body=(SNEAK_BODY - 6, 0, 14))
alex.key(E("shake"), head=(-SNEAK_BODY + 2, 0, 6), body=(SNEAK_BODY, 0, 0))
snap(steve, f, loc=SN2P, yaw=yaw_to(SN2P, ALX)); rest(steve, f)
CAM_SHAKE = fcam(ALX + V((0, 0, 1.05)), 195, 2.55, 24, dz=-0.05)
CAM_SHAKE = (CAM_SHAKE[0], ALX.lerp(SH2["pos"], 0.5) + V((0, 0, 1.1)))
shot("shake", CAM_SHAKE[0], CAM_SHAKE[1], CAM_SHAKE[0] + (CAM_SHAKE[1] - CAM_SHAKE[0]) * 0.08, CAM_SHAKE[1], lens0=20)
shot_lights("shake", ALX + V((0, 0, 1.0)), CAM_SHAKE[0], side=-1, kmul=0.8, rmul=1.0)

# ---------------- 10 JUMP 4: fourth jump, a longer shriek (warning 4)
f = S("jump4")
NEAR4 = V((-6.4, -1.3, 0.0))
snap(steve, f, loc=NEAR4, yaw=yaw_to(NEAR4, ALX)); rest(steve, f)
face(steve, f, "laugh")
steve.key(f, head=(-10, 0, 0), arm_r=(-20, 24, 0), arm_l=(-20, -24, 0))
F_LAND4 = hop(steve, f + 7, NEAR4, SN2P, h=0.55, dur=9)
sensor_flare("SN2", F_LAND4)
EVENTS.append((F_LAND4, "land", "sensor"))
arr4 = vibration(F_LAND4 + 1, SN2["pos"] + V((0, 0, 0.3)), SH1["pos"] + V((0, 0, 0.1)), dur=10)
shriek("SH1", arr4 + 1, long=True)
steve.key(F_LAND4 + 6, head=(-12, 0, 0), arm_r=(-20, 26, 0), arm_l=(-20, -26, 0))
steve.key(E("jump4"), head=(-14, 0, 0), arm_r=(-20, 28, 0), arm_l=(-20, -28, 0))
CAM_J4 = (V((-5.55, -5.05, 1.15)), V((-7.6, -1.2, 1.05)))
shot("jump4", CAM_J4[0], CAM_J4[1], V((-5.6, -4.95, 1.12)), V((-7.7, -1.0, 1.05)), lens0=18)
shot_lights("jump4", SN2P + V((0, 0, 1.0)), CAM_J4[0], side=1)

# ---------------- 10b CRACK: the ground in the middle trembles and cracks; Steve's grin drops
f = S("crack")
snap(steve, f, loc=SN2P, yaw=yaw_of(steve)); face(steve, f, "laugh")
steve.key(f, head=(-14, 0, 0), arm_r=(-20, 28, 0), arm_l=(-20, -28, 0), body=(0, 0, 0))
shriek("SH1", f, long=True, sfx=False)
darkness(f + 1, 0.8, 16)
F_RUMBLE = f + 2
EVENTS.append((F_RUMBLE, "rumble", None))
for q, ff in enumerate(range(F_RUMBLE, E("crack"), 4)):
    crack_stage(FLOOR_CRACK, ff, min(5, q))
    burst(ff, WP + V((random.uniform(-1.1, 1.1), random.uniform(-1.1, 1.1), 0.05)), 6, BREAK_DS if q % 2 else BREAK_SC, spread=0.6, up=1.9, size=0.085, life=14)
shake(F_RUMBLE, 6, 0.03); shake(F_RUMBLE + 10, 8, 0.035)
face(steve, F_RUMBLE + 4, None)
steve.key(F_RUMBLE + 5, head=(6, 0, -36), body=(0, 0, -8), arm_r=(-10, 0, 0), arm_l=(-10, 0, 0))     # the grin drops
face(steve, F_RUMBLE + 8, "fear")
steve.key(F_RUMBLE + 10, body=(-12, 0, -10), head=(-4, 0, -40), arm_r=(-58, 0, -14), arm_l=(-52, 0, 14))   # recoils, arms come up
Y_TO_WP = near(yaw_of(steve), yaw_to(SN2P, WP))
root(steve, F_RUMBLE + 9, yaw=yaw_of(steve))
root(steve, F_RUMBLE + 17, yaw=Y_TO_WP)
steve.key(F_RUMBLE + 17, head=(12, 0, 0), body=(-4, 0, 0), arm_r=(-30, 0, -6), arm_l=(-24, 0, 6))
steve.key(E("crack"), head=(14, 0, 0), body=(-5, 0, 0), arm_r=(-30, 0, -6), arm_l=(-24, 0, 6))
# over Steve's shoulder toward the spawn: his face (turned to Alex) reads first, then he turns to the glowing cracks
_dcr = (V((WP.x, WP.y, 0)) - V((SN2P.x, SN2P.y, 0))).normalized(); _pcr = V((_dcr.y, -_dcr.x, 0))
CAM_CR = (V((SN2P.x, SN2P.y, 0)) - _dcr * 1.95 + _pcr * 0.6 + V((0, 0, 2.45)), WP.lerp(V((SN2P.x, SN2P.y, 0)), 0.3) + V((0, 0, 0.55)))
shot("crack", CAM_CR[0], CAM_CR[1], CAM_CR[0] + _dcr * 0.25, CAM_CR[1], lens0=22)
CRACK_LIGHT = mc.point_light(WP + V((0.0, -0.4, 2.2)), energy=0, color=mc.srgb((0.55, 0.8, 1.0)), name="CrackLight", size=0.8)
for ff, e in ((0, 0), (S("crack") - 1, 0), (S("crack"), 140), (E("emerge") - 30, 140), (E("emerge") - 29, 0)):
    CRACK_LIGHT.data.energy = e; CRACK_LIGHT.data.keyframe_insert("energy", frame=ff)
shot_lights("crack", SN2P + V((0, 0, 1.6)), CAM_CR[0], side=1, kmul=1.8)

# ---------------- 11 EMERGE: low angle: the warden digs out of the ground; heartbeat; dark pulse
f = S("emerge")
hide(warden, f, False)
Y_WS = yaw_to(WP, SN2P)
snap(warden, f, loc=V((WP.x, WP.y, -3.3)), yaw=Y_WS, pitch=8); rest(warden, f)
warden.key(f, head=(20, 0, 0), arm_r=(-150, 0, -10), arm_l=(-150, 0, 10))
RISE = [(f, -3.3), (f + 12, -2.35), (f + 26, -1.55), (f + 40, -0.9), (f + 54, -0.35), (f + 66, -0.05), (f + 72, 0.0)]
for q, (ff, zz) in enumerate(RISE):
    root(warden, ff, loc=V((WP.x, WP.y, zz)), pitch=max(0.0, 8 - q * 1.6))
    if 0 < q < len(RISE) - 1:
        burst(ff - 2, WP + V((0, 0, 0.05)), 10, BREAK_DS if q % 2 else BREAK_SC, spread=0.9, up=2.4, size=0.09, life=20)
        shake(ff - 2, 4, 0.03)
        EVENTS.append((ff - 2, "dig", q))
for q, ff in enumerate(range(f + 6, f + 62, 7)):
    a, b = (-170, -40) if q % 2 == 0 else (-40, -170)
    warden.key(ff, arm_r=(a, 0, -14), arm_l=(b, 0, 14), head=(16 if q % 2 else 8, 0, 6 if q % 2 else -6))   # claws its way up
warden.key(f + 66, arm_r=(-20, 0, -6), arm_l=(-20, 0, 6), head=(10, 0, 0), body=(10, 0, 0))
warden.key(f + 74, arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(-14, 0, 0), body=(-4, 0, 0))
warden.key(E("emerge"), head=(-8, 0, 0), body=(0, 0, 0))
tendril_twitch(f + 74, 45)
GLOW_OVERRIDE += [(f + 74, 1.0), (f + 77, 9.0), (f + 84, 3.0)]
darkness(f + 76, 0.82, 14)
EVENTS.append((f + 2, "emerge", None))
crack_stage(FLOOR_CRACK, f, 6); crack_stage(FLOOR_CRACK, f + 6, 7); crack_stage(FLOOR_CRACK, f + 12, 8); crack_stage(FLOOR_CRACK, f + 18, 9)
crack_stage(FLOOR_CRACK, f + 70, None)
_ue = (V((SN2P.x, SN2P.y, 0)) - V((WP.x, WP.y, 0))).normalized()
CAM_EM = (V((WP.x, WP.y, 0.42)) + _ue * 2.85 + V((0.25, -0.5, 0)), WP + V((0, 0, 1.6)))
shot("emerge", CAM_EM[0], CAM_EM[1], V((WP.x, WP.y, 0.4)) + _ue * 2.65 + V((0.25, -0.5, 0)), WP + V((0, 0, 1.85)), lens0=18)
shot_lights("emerge", WP + V((0, 0, 1.8)), CAM_EM[0], side=1, kmul=0.7, rmul=1.2)
wkey("emerge", WP + V((1.8, 0.6, 1.4)), 200)
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
steve.key(f, head=(14, 0, 0), body=(-5, 0, 0), arm_r=(-30, 0, -6), arm_l=(-24, 0, 6))

# ---------------- 12 FROZEN: close on Steve, terrified, the diamond trembling in his hand; he doesn't move
f = S("frozen")
snap(warden, f, loc=V((WP.x, WP.y, 0)), yaw=Y_WS); rest(warden, f); warden.key(f, head=(-6, 0, 0))
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
steve.key(f, head=(-4, 0, 0), body=(-4, 0, 0), arm_r=(-34, 0, -6), arm_l=(-12, 0, 6), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
for q, ff in enumerate(range(f + 2, E("frozen"), 2)):
    j = 1 if q % 2 else -1
    steve.key(ff, arm_r=(-34 + j * 1.6, 0, -6 + j), head=(-4 + j * 0.6, 0, j * 0.5))
    okey(S_SOCK, ff, rot=(j * 5, 0, -90 + j * 4))
okey(S_SOCK, E("frozen"), rot=(0, 0, -90))
CF = SN2P + V((0, 0, 1.56))
d_ = (V((WP.x, WP.y, 0)) - V((SN2P.x, SN2P.y, 0))).normalized()
CAM_FR = (CF + d_ * 2.0 + V((0.3, -0.3, -0.3)), CF + V((0, 0, -0.32)))
shot("frozen", CAM_FR[0], CAM_FR[1], CF + d_ * 1.7 + V((0.25, -0.25, -0.26)), CF + V((0, 0, -0.28)), lens0=26)
shot_lights("frozen", CF, CAM_FR[0], side=1, kmul=0.7, rmul=1.0)
EVENTS.append((f + 4, "heart_close", None))

# ---------------- 13 SNIFF: the warden walks up and sniffs, face inches from Steve's; chest pulses faster
f = S("sniff")
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
steve.key(f, head=(-4, 0, 0), body=(-4, 0, 0), arm_r=(-34, 0, -6), arm_l=(-12, 0, 6))
snap(warden, f, loc=V((WP.x, WP.y, 0)), yaw=Y_WS); rest(warden, f); warden.key(f, head=(-6, 0, 0))
def warden_walk(f0, f1, p0, p1, period=30, amp=22, yaw=None):
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(warden), yaw_to(p0, p1))
    for ff in list(range(f0, f1, 5)) + [f1]:
        t = (ff - f0) / max(1, f1 - f0)
        ph = (ff - f0) / period * 2 * math.pi
        s = math.sin(ph) * amp * (0 if ff == f1 else 1)
        pos = p0.lerp(p1, t); pos.z = abs(math.sin(ph)) * 0.05 * (0 if ff == f1 else 1)
        root(warden, ff, loc=pos, yaw=yaw, roll=math.sin(ph) * 2.5 * (0 if ff == f1 else 1))
        warden.key(ff, leg_r=(s, 0, 0), leg_l=(-s, 0, 0), arm_r=(-s * 0.6, 0, -4), arm_l=(s * 0.6, 0, 4))
    for ff in range(f0 + period // 2, f1, period // 2):
        EVENTS.append((ff, "warden_step", None))
warden_walk(f + 2, f + 36, V((WP.x, WP.y, 0)), W2, period=34, amp=20, yaw=Y_WS)
warden.key(f + 36, body=(0, 0, 0), head=(-6, 0, 0))
warden.key(f + 44, body=(14, 0, 0), head=(16, 0, 0), arm_r=(-8, 0, -6), arm_l=(-8, 0, 6))        # leans in
for fs in (f + 48, f + 68):
    warden.key(fs - 3, head=(16, 0, 0))
    warden.key(fs, head=(4, 0, 4))
    warden.key(fs + 3, head=(18, 0, -3))
    warden.key(fs + 6, head=(8, 0, 2))
    warden.key(fs + 10, head=(16, 0, 0))
    tendril_twitch(fs, 40)
    EVENTS.append((fs, "sniff", None))
warden.key(E("sniff"), body=(14, 0, 0), head=(16, 0, 0))
GLOW_OVERRIDE += [(f + 48, 2.0), (f + 51, 10.0), (f + 56, 3.0), (f + 68, 2.0), (f + 71, 12.0), (f + 77, 4.0)]
steve.key(f + 40, body=(-4, 0, 0), head=(-4, 0, 0))
steve.key(f + 48, body=(-9, 0, 0), head=(-10, 0, 0), arm_r=(-30, 0, -6))
for q, ff in enumerate(range(f + 50, E("sniff"), 2)):
    j = 1 if q % 2 else -1
    steve.key(ff, arm_r=(-30 + j * 1.4, 0, -6 + j))
    okey(S_SOCK, ff, rot=(j * 5, 0, -90 + j * 4))
okey(S_SOCK, E("sniff"), rot=(0, 0, -90))
MID = (W2 + V((SN2P.x, SN2P.y, 0))) / 2
dl = (V((SN2P.x, SN2P.y, 0)) - W2).normalized(); perp = _rot2(V((dl.y, -dl.x, 0)), 20)
CAM_SN = (MID + perp * 3.9 + V((0, 0, 1.4)), MID + V((0, 0, 1.8)))
shot("sniff", CAM_SN[0], CAM_SN[1], MID + perp * 3.45 + V((0, 0, 1.45)), MID + V((0, 0, 1.9)), lens0=18)
shot_lights("sniff", MID + V((0, 0, 1.9)), CAM_SN[0], side=1, kmul=0.7, rmul=1.0)
wkey("sniff", W2 + perp * 1.4 + V((0, 0, 2.4)), 80)
EVENTS.append((f + 30, "heart_close", None))

# ---------------- 14 BOW: in the shadows Alex swaps pickaxe -> bow, draws, aims down the far tunnel (sneaking = no vibration)
f = S("bow")
Y_AIM = yaw_to(ALX, TGT)
snap(alex, f, loc=ALX, yaw=near(0, yaw_to(ALX, SN2P))); face(alex, f, "worried")
sneak(alex, f, hz=0)
alex.key(f + 5, head=(-SNEAK_BODY, 0, -38))                   # glances at the far tunnel
alex.key(f + 8, arm_r=(6, 0, 0))                               # hotbar switch: arm dips
alex.key(f + 13, arm_r=(-14, 0, 0))
show_item(BOW["idle"], f + 10, f + 21)
show_item(BOW["p0"], f + 22, f + 27); show_item(BOW["p1"], f + 28, f + 33); show_item(BOW["p2"], f + 34, S("arrow") + 2)
show_item(BOW["idle"], S("arrow") + 3, S("toss") + 52)
EVENTS.append((f + 10, "switch", None))
root(alex, f + 14, yaw=yaw_of(alex))
Y_AIM = near(yaw_of(alex), Y_AIM)
root(alex, f + 22, yaw=Y_AIM)
face(alex, f + 16, None)
alex.key(f + 18, arm_r=(-70, 0, 0), arm_l=(-50, 0, 0), head=(-SNEAK_BODY, 0, -10))
AIM_R = (-90 - SNEAK_BODY, 0, 0); AIM_L = (-90 - SNEAK_BODY, 0, -32)
okey(A_BOWS, f + 17, rot=BOW_IDLE); okey(A_BOWS, f + 20, rot=BOW_ROT)
alex.key(f + 24, arm_r=AIM_R, arm_l=(-100, 0, -22), head=(-SNEAK_BODY + 2, 0, 0))
alex.key(f + 34, arm_r=AIM_R, arm_l=AIM_L)
EVENTS.append((f + 22, "draw", None))
alex.key(E("bow"), arm_r=(AIM_R[0] - 0.8, 0, 0), arm_l=AIM_L, head=(-SNEAK_BODY + 2, 0, 0))
aim_d = (TGT - ALX); aim_d.z = 0; aim_d.normalize()
CAM_BOW = (ALX + _rot2(aim_d, -72) * 2.45 + V((0, 0, 1.0)), ALX + aim_d * 0.32 + V((0, 0, 1.0)))
shot("bow", CAM_BOW[0], CAM_BOW[1], ALX + _rot2(aim_d, -72) * 2.15 + V((0, 0, 1.0)), CAM_BOW[1], lens0=24)
shot_lights("bow", ALX + V((0, 0, 1.0)), CAM_BOW[0], side=1, kmul=0.45, rmul=1.3)
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
steve.key(f, head=(-10, 0, 0), body=(-9, 0, 0), arm_r=(-30, 0, -6), arm_l=(-12, 0, 6))
snap(warden, f, loc=W2, yaw=near(Y_WS, yaw_to(W2, SN2P))); warden.key(f, body=(14, 0, 0), head=(16, 0, 0))

# ---------------- 15a ARROW: the arrow streaks past the warden (whip pan following it)
f = S("arrow")
snap(alex, f, loc=ALX, yaw=Y_AIM); sneak(alex, f, arm_r=AIM_R, arm_l=AIM_L)
alex.key(f + 3, arm_l=(-96, 0, -14))
okey(A_BOWS, f + 6, rot=BOW_ROT); okey(A_BOWS, f + 12, rot=BOW_IDLE)
alex.key(f + 12, arm_r=(-40, 0, 0), arm_l=(-26, 0, 0))
EVENTS.append((f + 2, "shoot", None))
ARROW = arrow_obj()
hide(ARROW, 0, True); hide(ARROW, f + 2, False)
# light streak behind the arrow so it reads in the dark (local +X = tail side; the arrow flies along local -X)
TRAIL = box("ArrowTrail", (0.9, 0.025, 0.025), flat_mat("Trail", (0.75, 0.95, 1.0), emission=4.0, alpha=0.55), (0, 0, 0), origin_bottom=False)
TRAIL.parent = ARROW; TRAIL.location = V((0.72, 0, 0))
hide(TRAIL, 0, True); hide(TRAIL, f + 2, False)
A_FROM = ALX + aim_d * 0.6 + V((0, 0, 1.25))
def _apath(t):
    return A_FROM.lerp(TGT, t) + V((0, 0, 0.5 * 4 * t * (1 - t)))
# arc-length table, closest approach to the warden's head
_ts = [i_ / 2000 for i_ in range(2001)]; _ps = [_apath(t_) for t_ in _ts]; _sl = [0.0]
for i_ in range(1, 2001):
    _sl.append(_sl[-1] + (_ps[i_] - _ps[i_ - 1]).length)
A_LEN = _sl[-1]
_wh = W2 + V((0, 0, 2.3))
_ic = min(range(2001), key=lambda i_: (_ps[i_] - _wh).length)
S_C = _sl[_ic]
def _p_at_s(sv):
    sv = max(0.0, min(A_LEN, sv))
    lo = 0
    while lo < 2000 and _sl[lo + 1] < sv:
        lo += 1
    u = 0 if lo >= 2000 else (sv - _sl[lo]) / max(1e-9, _sl[lo + 1] - _sl[lo])
    return _ps[lo].lerp(_ps[min(2000, lo + 1)], u)
# slow-motion speed ramp: fast -> ~0.16 m/frame for about 8 frames beside the warden -> fast
VF, VS, RR = 1.7, 0.16, 6.0
def _v(k):
    return VS + (VF - VS) * min(1.0, (abs(k) / RR) ** 2)
_back = [S_C]
while _back[-1] > 0:
    _back.append(_back[-1] - _v(-len(_back)))
_fwd = [S_C]
while _fwd[-1] < A_LEN:
    _fwd.append(_fwd[-1] + _v(len(_fwd)))
SCHED = [max(0.0, x) for x in reversed(_back[1:])] + [min(A_LEN, x) for x in _fwd]
print("ARROW_SCHED", len(_back) - 1, len(_fwd) - 1, round(S_C, 2), round(A_LEN, 2), round(min((_ps[i_] - _wh).length for i_ in range(2001)), 2))
F_HIT = f + 2 + len(SCHED) - 1
assert F_HIT == S("impact") + 2, ("retime arrow shot", F_HIT - S("impact"))
for k, sv in enumerate(SCHED):
    p = _p_at_s(sv)
    d = _p_at_s(min(A_LEN, sv + 0.05)) - _p_at_s(max(0.0, sv - 0.05))
    ARROW.location = p - (d.normalized() * 0.22 if k == len(SCHED) - 1 else V((0, 0, 0)))
    ARROW.rotation_quaternion = d.to_track_quat("-X", "Z")
    ARROW.keyframe_insert("location", frame=f + 2 + k); ARROW.keyframe_insert("rotation_quaternion", frame=f + 2 + k)
hide(TRAIL, F_HIT, True)
Q_HIT = ARROW.rotation_quaternion.copy()
for k, a in ((2, 9), (4, -7), (6, 5), (8, -3), (10, 2), (13, 0)):      # quiver in the wall
    q = Q_HIT @ Quaternion((0, 0, 1), R(a))
    ARROW.rotation_quaternion = q; ARROW.keyframe_insert("rotation_quaternion", frame=F_HIT + k)
hide(ARROW, E("sneak") + 1, True)
EVENTS.append((F_HIT, "arrow_hit", None))
# camera square to the flight line at the warden: the arrow crosses the frame just in front of its head, in slow motion
P_C = _ps[_ic]
_fl = (_ps[min(2000, _ic + 5)] - _ps[max(0, _ic - 5)]); _fl.z = 0; _fl.normalize()
_nrm = V((-_fl.y, _fl.x, 0))
if _nrm.dot(V((P_C.x, P_C.y, 0)) - V((W2.x, W2.y, 0))) < 0:
    _nrm = -_nrm                                   # camera on the arrow's side of the warden
_lk = P_C.lerp(_wh, 0.35) + V((0, 0, -0.35))
CAM_AR0 = _lk + _nrm * 3.3 + V((0, 0, 0.1))
shot("arrow", CAM_AR0, _lk, CAM_AR0 + _nrm * -0.12, _lk + _fl * -0.05, lens0=22)
shot_lights("arrow", W2 + V((0, 0, 1.9)), CAM_AR0, side=1, kmul=1.0, rmul=1.6)
wkey("arrow", _lk + _nrm * 1.6 + V((0, 0, 1.0)), 160)
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
snap(warden, f, loc=W2, yaw=near(Y_WS, yaw_to(W2, SN2P))); warden.key(f, body=(14, 0, 0), head=(16, 0, 0))

# ---------------- 15b IMPACT: the arrow thunks into the far wall; a vibration lifts off it toward the warden
f = S("impact")
arr5 = vibration(F_HIT + 5, TGT + V((0.15, 0, 0.0)), W2 + V((0, 0, 3.2)), dur=26)
CAM_IMP = (V((-20.55, 5.95, 1.6)), TGT + V((0.45, 0, 0.0)))
shot("impact", CAM_IMP[0], CAM_IMP[1], V((-20.9, 5.85, 1.55)), CAM_IMP[1], lens0=24)
shot_lights("impact", TGT, CAM_IMP[0], side=1, kmul=0.8, rmul=0.5)
shake(F_HIT, 3, 0.01)

# ---------------- 16 TURN: the vibration reaches the warden; its head snaps to the sound; it turns and walks away
f = S("turn")
snap(steve, f, loc=SN2P, yaw=Y_TO_WP); face(steve, f, "fear")
steve.key(f, head=(-10, 0, 0), body=(-9, 0, 0), arm_r=(-30, 0, -6), arm_l=(-12, 0, 6))
Y_W0 = near(Y_WS, yaw_to(W2, SN2P))
snap(warden, f, loc=W2, yaw=Y_W0); rest(warden, f); warden.key(f, body=(14, 0, 0), head=(16, 0, 0))
src_ = W2 + (TGT - W2).normalized() * 3.0 + V((0, 0, 1.4))
F_ARR = vibration(f, src_, W2 + V((0, 0, 3.25)), dur=5, enter=True)
tendril_twitch(F_ARR, 55)
EVENTS.append((F_ARR, "tendril", None))
Y_TUN = near(Y_W0, yaw_to(W2, TUN_IN))
dh = max(-75, min(75, Y_TUN - Y_W0))
warden.key(F_ARR + 1, head=(10, 0, 0), body=(10, 0, 0))
warden.key(F_ARR + 4, head=(-14, 0, 0), body=(-3, 0, 0))                    # rears back as the sound hits its tendrils
warden.key(F_ARR + 7, head=(-6, 0, dh * 1.08), body=(1, 0, dh * 0.15))      # head snaps toward the sound
warden.key(F_ARR + 11, head=(-4, 0, dh * 0.96))
GLOW_OVERRIDE += [(F_ARR, 3.0), (F_ARR + 3, 11.0), (F_ARR + 10, 4.0)]
_ut = (TUN_IN - W2); _ut.z = 0; _ut.normalize()
_back = (W2 - V((SN2P.x, SN2P.y, 0))); _back.z = 0; _back.normalize()
W2B = W2 + _back * 0.55
root(warden, F_ARR + 1, loc=W2, yaw=Y_W0)
root(warden, F_ARR + 6, loc=W2B, yaw=Y_W0)                                       # steps back off him as it rears
warden.key(F_ARR + 2, leg_l=(16, 0, 0)); warden.key(F_ARR + 6, leg_l=(0, 0, 0))
root(warden, F_ARR + 10, loc=W2B, yaw=Y_W0)
root(warden, F_ARR + 22, loc=W2B + _ut * 0.7, yaw=Y_TUN)
warden.key(F_ARR + 16, leg_r=(-14, 0, 0), leg_l=(10, 0, 0))
warden.key(F_ARR + 22, head=(-2, 0, 0), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
EVENTS.append((F_ARR + 2, "listen", None))
EVENTS.append((F_ARR + 16, "warden_step", None))
W_END16 = W2B + _ut * 2.9
warden_walk(F_ARR + 22, E("turn"), W2B + _ut * 0.7, W_END16, period=22, amp=26, yaw=Y_TUN)
steve.key(F_ARR + 30, body=(-9, 0, 0), head=(-8, 0, 20))
steve.key(F_ARR + 40, body=(6, 0, 0), head=(14, 0, 30), arm_r=(-14, 0, 0), arm_l=(0, 0, 0))            # exhales
face(steve, F_ARR + 40, None)
CAM_TURN = (V((-4.2, -4.9, 1.4)), V((-8.4, -1.4, 1.7)))
shot("turn", CAM_TURN[0], CAM_TURN[1], V((-4.25, -4.8, 1.38)), V((-9.2, -0.8, 1.65)), lens0=20)
shot_lights("turn", SN2P + V((0, 0, 1.2)), CAM_TURN[0], side=-1, subj2=W2 + V((0, 0, 2.0)), r2mul=2.2)
wkey("turn", W2 + V((0.4, -2.2, 2.6)), 230)   # cool front key on the warden so its face and ribs read
snap(alex, f, loc=ALX, yaw=Y_AIM); sneak(alex, f)

# ---------------- 17 SNEAK: Alex beckons; Steve crouches and sneaks to her; both creep out silently
f = S("sneak")
snap(warden, f, loc=W_END16, yaw=Y_TUN); rest(warden, f)
F_MID17 = f + 34
warden_walk(f, F_MID17, W_END16, TUN_IN, period=22, amp=26, yaw=near(Y_TUN, yaw_to(W_END16, TUN_IN)))
warden_walk(F_MID17, E("sneak"), TUN_IN, TUN_DEEP, period=22, amp=26, yaw=near(yaw_of(warden), yaw_to(TUN_IN, TUN_DEEP)))
Y_AS = near(Y_AIM, yaw_to(ALX, SN2P))
snap(alex, f, loc=ALX, yaw=Y_AS); sneak(alex, f, hz=0)
for q, ff in enumerate(range(f + 2, f + 26, 6)):
    alex.key(ff, arm_l=((-150 if q % 2 == 0 else -96), 0, -12), head=(-SNEAK_BODY + (0 if q % 2 else 6), 0, 0))
face(alex, f, "worried")
STEVE_SNEAK_END = ALX + (V((SN2P.x, SN2P.y, 0)) - ALX).normalized() * 1.65
snap(steve, f, loc=SN2P, yaw=near(Y_TO_WP, yaw_to(SN2P, STEVE_SNEAK_END))); face(steve, f, "fear")
sneak(steve, f + 1)
root(steve, f + 4, loc=SN2P)
root(steve, f + 9, loc=V((SN2P.x + 0.45, SN2P.y + 0.0, 0.0)))
sneak_walk(steve, f + 9, f + 42, V((SN2P.x + 0.45, SN2P.y, 0.0)), STEVE_SNEAK_END, yaw=near(yaw_of(steve), yaw_to(SN2P, STEVE_SNEAK_END)))
EVENTS.append((f + 9, "sneak_steps", 33))
EXIT_DIR = V((0.5, -1.0, 0.0))
Y_EX = near(Y_AS, yaw_to(ALX, ALX + V((3.0, 1.4, 0))))
root(alex, f + 40, yaw=Y_AS); root(alex, f + 46, yaw=Y_EX)
sneak_walk(alex, f + 46, E("sneak"), ALX, ALX + V((0.28, 0.12, 0)), yaw=Y_EX)
sneak_walk(steve, f + 46, E("sneak"), STEVE_SNEAK_END, STEVE_SNEAK_END + V((0.28, 0.12, 0)), yaw=near(yaw_of(steve), Y_EX))
root(steve, f + 42, yaw=yaw_of(steve))
CAM_SNK = (V((-1.0, -4.1, 1.15)), V((-5.0, -1.75, 1.0)))
shot("sneak", CAM_SNK[0], CAM_SNK[1], V((-1.05, -4.0, 1.13)), V((-4.8, -1.8, 0.98)), lens0=22)
shot_lights("sneak", ALX + V((0, 0, 1.0)), CAM_SNK[0], side=-1, subj2=SN2P + V((0, 0, 1.0)), r2mul=0.8)
wkey("sneak", V((-11.5, 1.0, 2.5)), 60)

# ---------------- 18 MOUTH (cut): out of the cave into sunlight; they stand up; Steve looks at the diamond, then at Alex
f = S("mouth")
hide(warden, f, True)
A18a, A18b = V((99.6, 12.2, 0)), V((99.2, 7.7, 0))
S18a, S18b = V((100.5, 13.3, 0)), V((101.0, 8.25, 0))
snap(alex, f, loc=A18a, yaw=0); face(alex, f, None)
sneak_walk(alex, f, f + 30, A18a, A18b, yaw=near(0, yaw_to(A18a, A18b)))
snap(steve, f, loc=S18a, yaw=0); face(steve, f, None)
sneak_walk(steve, f, f + 34, S18a, S18b, yaw=near(0, yaw_to(S18a, S18b)))
EVENTS.append((f, "sneak_steps_grass", 34))
rest(alex, f + 40, arm_r=(-14, 0, 0)); root(alex, f + 40, loc=A18b)
alex.key(f + 44, head=(-14, 0, 10))                                   # looks up at the sky, relieved
face(alex, f + 44, "smile")
alex.key(f + 56, head=(0, 0, -38))
face(alex, f + 58, None)
rest(steve, f + 42, arm_r=(-14, 0, 0)); root(steve, f + 42, loc=S18b)
steve.key(f + 48, arm_r=(-52, 0, 4), head=(30, 0, -8))                # looks at the diamond
steve.key(f + 60, head=(30, 0, -8))
steve.key(f + 66, head=(4, 0, 36))                                    # ...then at Alex
steve.key(E("mouth"), head=(4, 0, 40), arm_r=(-48, 0, 4))
EVENTS.append((f + 38, "stand", None))
CAM_MO = (V((101.4, 3.7, 0.95)), V((100.05, 9.0, 1.45)))
shot("mouth", CAM_MO[0], CAM_MO[1], V((101.35, 3.95, 0.97)), V((100.05, 8.8, 1.4)), lens0=22)
shot_lights("mouth", V((100.1, 8.0, 1.2)), CAM_MO[0], side=1, subj2=None)

# ---------------- 19 TOSS: Steve tosses the diamond; it lands at Alex's feet and is picked up; she switches to it, surprised
f = S("toss")
snap(alex, f, loc=AF, yaw=90); rest(alex, f, arm_r=(-14, 0, 0)); face(alex, f, None)
alex.key(f, head=(2, 0, 0))
snap(steve, f, loc=SF, yaw=-90 + 360 - 360); rest(steve, f, arm_r=(-48, 0, 4))
steve.key(f, head=(24, 0, 0))
steve.key(f + 6, head=(10, 0, 0), arm_r=(-40, 0, 4))
steve.key(f + 11, arm_r=(26, 0, 4), body=(-3, 0, 0))                     # underhand toss
steve.key(f + 16, arm_r=(-64, 0, 2), body=(5, 0, 0))
steve.key(f + 24, arm_r=(-20, 0, 0), body=(0, 0, 0), head=(14, 0, 0))
steve.key(E("toss"), arm_r=(-6, 0, 0), head=(6, 0, 0))
D1 = V((99.62, 7.15, 0.0))
F_REL = f + 16
show_item(DIA_T, F_REL, f + 50)
TOSS_FROM = SF + V((-0.55, 0.32, 1.12))
for k in range(0, 15):
    t = k / 14
    p = TOSS_FROM.lerp(D1 + V((0, 0, 0.13)), t); p.z = TOSS_FROM.z * (1 - t) + 0.13 * t + 0.9 * t * (1 - t)
    okey(DIA_T, F_REL + k, loc=p, rot=(0, 0, k * 26))
okey(DIA_T, F_REL + 16, loc=D1 + V((0, 0, 0.24)), rot=(0, 0, 400))
okey(DIA_T, F_REL + 18, loc=D1 + V((0, 0, 0.14)), rot=(0, 0, 420))
item_spin(DIA_T, F_REL + 19, f + 46, D1, phase=R(420))
EVENTS.append((F_REL, "throw", None)); EVENTS.append((F_REL + 14, "item_land", None))
F_PICK2 = f + 46
ZIPS.append((DIA_T, F_PICK2, alex, AF))
EVENTS.append((F_PICK2 + 2, "pickup", None))
face(alex, f + 18, "wide")
alex.key(f + 20, head=(24, 0, 10))
alex.key(F_REL + 14, head=(36, 0, 4))
alex.key(F_PICK2 + 6, arm_r=(8, 0, 0))                                   # hotbar switch bow -> diamond
show_item(DIA_A, f + 53, TOTAL - 1)
okey(A_DSOCK, f + 53, rot=(0, 0, -90))
alex.key(f + 58, arm_r=(-60, 0, 6), head=(26, 0, 4))
alex.key(f + 66, arm_r=(-66, 0, 6), head=(24, 0, 2))
alex.key(f + 70, head=(2, 0, -6))
alex.key(E("toss"), head=(2, 0, -8), arm_r=(-66, 0, 6))
EVENTS.append((f + 53, "switch", None))
CAM_TO = (V((100.1, 3.85, 1.0)), V((100.1, 7.5, 1.12)))
shot("toss", CAM_TO[0], CAM_TO[1], V((100.1, 3.95, 1.0)), CAM_TO[1], lens0=22)
shot_lights("toss", V((100.1, 7.5, 1.2)), CAM_TO[0], side=1)

# ---------------- 20 FINAL: rock steady, same framing as shot 1: the diamond in Alex's hand in sunlight, a small smile
f = S("final")
snap(alex, f, loc=AF, yaw=90); rest(alex, f)
alex.key(f, arm_r=(-80, 0, 38), head=(20, 0, -6), arm_l=(-8, 0, 4))
okey(A_DSOCK, f, rot=(0, 0, -62))
face(alex, f, "wide")
alex.key(f + 20, head=(16, 0, -12))
alex.key(f + 30, head=(4, 0, -4))
face(alex, f + 33, "smile")
alex.key(f + 60, head=(2, 0, -6), arm_r=(-82, 0, 38))
alex.key(TOTAL - 1, head=(2, 0, -6), arm_r=(-82, 0, 38))
snap(steve, f, loc=SF, yaw=-90); rest(steve, f)
FIN_CAM = rel_cam(AF, 90, HOOK_CAM[0] - AL0)
FIN_LOOK = rel_cam(AF, 90, HOOK_CAM[1] - AL0)
shot("final", FIN_CAM, FIN_LOOK, FIN_CAM, FIN_LOOK, lens0=24)
shot_lights("final", AF + V((0, 0, 1.3)), FIN_CAM, side=-1)
GLINT = flat_mat("Glint", (1.0, 1.0, 1.0), emission=6.0)
for q, ff in enumerate(range(f + 8, TOTAL - 6, 17)):
    o = box("glint", (0.035, 0.035, 0.035), GLINT, (0, 0, 0), origin_bottom=False)
    o.parent = DIA_A; o.location = V(((q % 3 - 1) * 0.07, -0.02, ((q * 7) % 5 - 2) * 0.05))
    okey(o, ff - 1, scale=0.0); okey(o, ff, scale=1.0); okey(o, ff + 3, scale=1.5); okey(o, ff + 6, scale=0.0)

# ================================================================== warden heartbeat (anger rises)
HB = [(S("emerge"), None), (S("frozen"), 30), (S("sniff") + 40, 24), (S("sniff") + 90, 15), (S("turn"), 15), (S("mouth"), 26), (10 ** 9, None)]
def period_at(f):
    for until, p in HB:
        if f < until:
            return p
    return None
over = sorted(GLOW_OVERRIDE)
def near_override(f, w=8):
    return any(abs(f - fo) < w for fo, _ in over)
f = S("emerge") + 20
while f < S("mouth"):
    p = period_at(f)
    if p and not near_override(f):
        for ff, v in ((f, 0.8), (f + 3, 4.5 if p > 20 else 7.0), (f + max(6, p // 2), 0.8)):
            if not near_override(ff, 3):
                GLOW.default_value = v; GLOW.keyframe_insert("default_value", frame=ff)
        EVENTS.append((f + 1, "heartbeat", p))
    f += p or 30
for ff, v in over:
    GLOW.default_value = v; GLOW.keyframe_insert("default_value", frame=ff)
for ff in (0, 14, 32):
    EVENTS.append((ff, "heartbeat_faint", None))

for ff, v in sorted(DARK_KEYS):
    DARK.outputs[0].default_value = v; DARK.outputs[0].keyframe_insert("default_value", frame=ff)

# torch flicker
for lt in TORCH_LIGHTS:
    e0 = lt.data.energy
    lt.data.keyframe_insert("energy", frame=0)
    fc = lt.data.animation_data.action.fcurves[0]
    nm = fc.modifiers.new("NOISE"); nm.scale = 3.0; nm.strength = e0 * 0.35; nm.phase = random.uniform(0, 50)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))

# ================================================================== post: holds at cuts, interpolation, pickups, shakes
def post_holds():
    for a in bpy.data.actions:
        if cam.animation_data and a == cam.animation_data.action:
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
mc.ease_all()
CONST_TAGS = ("energy", "nodes[", "default_value")
for a in bpy.data.actions:
    for fc in a.fcurves:
        if fc.data_path == "hide_render" or ("default_value" in fc.data_path):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT" if fc.data_path == "hide_render" or "Mix" in fc.data_path else k.interpolation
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
        if ob.name.startswith(("Vib", "Arrow")) and fc.data_path in ("location", "rotation_quaternion"):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
# face swaps snap
for m in bpy.data.materials:
    ad = m.node_tree.animation_data if m.node_tree else None
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                if "Mix" in fc.data_path or "Act" in fc.data_path:
                    k.interpolation = "CONSTANT"
for lt in [KEY, RIM, FILL, RIM2, WKEY]:
    for ad in (lt.animation_data, lt.data.animation_data):
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"
cad = sc.node_tree.animation_data
if cad and cad.action:
    for fc in cad.action.fcurves:
        if "RGB" in fc.data_path or fc.data_path.startswith('nodes["Value"]'):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
CUT_SET = set(CUTS[1:-1])
for a in bpy.data.actions:
    if cam.animation_data and a == cam.animation_data.action:
        continue
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) + 1 in CUT_SET and abs(k.co.x - round(k.co.x)) < 1e-3:
                k.interpolation = "CONSTANT"

# pickups: the item zips into the player's chest over 3 frames, shrinking (evaluated after the rig keys exist)
for (o, f, rig, _p) in ZIPS:
    sc.frame_set(f)
    p0 = o.matrix_world.translation.copy()
    for k, t in ((1, 0.35), (2, 0.75), (3, 1.0)):
        sc.frame_set(f + k)
        tgt = rig["body"].matrix_world.translation + V((0, 0, 0.35))
        o.location = p0.lerp(tgt, t); o.scale = (1 - 0.75 * t,) * 3
        o.keyframe_insert("location", frame=f + k); o.keyframe_insert("scale", frame=f + k)
    o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=f)
    hide(o, f + 4, True)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path == "hide_render":
            for kk in fc.keyframe_points:
                kk.interpolation = "CONSTANT"
        else:
            for kk in [kk for kk in fc.keyframe_points if f < kk.co.x < f + 3.5 and abs(kk.co.x - round(kk.co.x)) > 0]:
                pass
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
face_cam(DIA_S, [(S("smirk"), E("smirk") - 16), (S("frozen"), E("frozen")), (S("mouth"), E("mouth"))])
face_cam(DIA_A, [(S("toss") + 56, E("final"))])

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
    print("NUMBERS TOTAL", TOTAL, "CUTS", CUTS, "W2", tuple(W2), "TGT", tuple(TGT), "FIN_CAM", tuple(FIN_CAM), "AR", tuple(CAM_AR0), tuple(_lk), tuple(P_C), "CR", tuple(CAM_CR[0]), tuple(CAM_CR[1]))

# ================================================================== clip audit (PREVIEW=3)
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = [steve, alex, warden]
    groups = {r.name: [p[0] for p in r.parts.values()] for r in rigs}
    groups["Alex"] += [PICK] + list(BOW.values()) + [DIA_A]
    groups["Steve"] += [DIA_S]
    def tree(ob, shrink):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons]), vs
    def wtree(ob):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])
    props = [ore] + [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("SN", "SH")) or "_stick" in o.name)
                     and "_t" not in o.name]
    wt = [wtree(world_cave), wtree(world_exit)]
    hits = {}
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f)
        T = {}
        for gname, obs in groups.items():
            vv = [o for o in obs if not o.hide_render]
            T[gname] = [(o, tree(o, 0.94)[0]) for o in vv]
        pt = [(o, tree(o, 0.999)[0]) for o in props if not o.hide_render]
        names = list(T)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                for oa, ta in T[names[i]]:
                    hit = [ob.name for ob, tb in T[names[j]] if ta.overlap(tb)]
                    if hit:
                        hits.setdefault((oa.name, hit[0]), set()).add(f); break
        sh = shot_at(f)
        for gname, lst in T.items():
            for o, t_ in lst:
                if gname == "Warden" and sh == "emerge":
                    continue
                if o.name.endswith(("leg_r", "leg_l")) and gname != "Warden":
                    continue
                if any(t_.overlap(w) for w in wt):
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
sc.cycles.transparent_max_bounces = 12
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
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stolen_frames.json" if MODE == "2" else "stolen_stills.json")))
    for f in want:
        if START <= f <= END:
            sc.frame_set(f)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
else:
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
