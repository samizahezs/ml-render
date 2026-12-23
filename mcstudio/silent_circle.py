"""The Silent Circle (دایره‌ی سکوت) - 49.3 s wordless Minecraft short, 1479 frames @ 30 fps, 1080x1920.
Storyboard: /workspace/work/silent_circle_storyboard.md (36 shots). Frame convention: Blender frame == video frame (0-based);
the workflow passes 1-based START END, shifted by -1 here.
PREVIEW=1 -> animatic (540x960, Cycles 8 spp). PREVIEW=2 -> animatic res, only frames in silent_frames.json. PREVIEW=3 -> clip audit.
World: platform centre at the origin, tile tops at z=0, water surface z=-2, warden pit floor z=-14 right under the centre.
+X = Alex's booth and the shore where the golem comes back, NE rim = stands. Cameras mostly sit south (-Y) looking north.
Voxel cell (i,j,k) occupies [i-.5,i+.5] x [j-.5,j+.5] x [k,k+1]. Rigs face -Y at yaw 0; yaw -90 faces -X, +90 faces +X.
SECTION shots hide every block with j <= -2 (cut plane y=-1.5) and show the cut faces.
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Euler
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

SHOT_LIST = [("h1", 36), ("h2", 30), ("h3", 24), ("est", 57), ("prize", 42), ("look", 39), ("wmed", 27), ("wsec", 36),
             ("lev1", 27), ("flip1", 33), ("gsec", 39), ("a2", 33), ("a3", 42), ("boomA", 36), ("splA", 24), ("sneak", 33),
             ("geyes", 27), ("bB", 30), ("cC", 30), ("relief", 39), ("three", 33), ("shove", 36), ("stumble", 36),
             ("gwalk", 33), ("stomp", 39), ("foot", 30), ("roar", 30), ("boomG", 30), ("cracks", 33), ("punch", 36),
             ("fling", 36), ("splS", 27), ("boom2", 36), ("bye", 45), ("leave", 45), ("drop", 45), ("alone", 42),
             ("lev3", 30), ("bridge", 36), ("run", 48), ("choice", 45), ("edge", 42), ("emerge", 45), ("poppy", 60),
             ("final", 126)]
CUTS = [0]
for _n, _d in SHOT_LIST:
    CUTS.append(CUTS[-1] + _d)
TOTAL = CUTS[-1]
SHOT_IX = {n: i for i, (n, _) in enumerate(SHOT_LIST)}
def S(n):
    """first frame of shot n (name or 1-based number)."""
    return CUTS[SHOT_IX[n]] if isinstance(n, str) else CUTS[n - 1]
def E(n):
    """last frame of shot n."""
    return CUTS[SHOT_IX[n] + 1] - 1
SECTION = [(S("h2"), E("h3")), (S("est") + 40, E("est")), (S("wsec"), E("wsec")), (S("gsec"), E("gsec")),
           (S("a3"), E("boomA")), (S("stomp"), E("stomp")), (S("roar"), E("boomG")), (S("boom2"), E("boom2")),
           (S("leave"), E("drop"))]
sc.frame_end = TOTAL - 1
END = min(END, TOTAL - 1)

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

def water_mat():
    m = bpy.data.materials.new("Water"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N["Principled BSDF"]; out = N["Material Output"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1, 1 / 32, 1); mp.inputs["Location"].default_value = (0, 31 / 32, 0)
    t = N.new("ShaderNodeTexImage"); t.image = mc._img("block/water_still.png"); t.interpolation = "Closest"
    Lk.new(tc.outputs["UV"], mp.inputs[0]); Lk.new(mp.outputs[0], t.inputs[0])
    mt = N.new("ShaderNodeMixRGB"); mt.blend_type = "MULTIPLY"; mt.inputs[0].default_value = 1
    mt.inputs[2].default_value = (*mc.srgb((0.25, 0.46, 0.89)), 1)
    Lk.new(t.outputs["Color"], mt.inputs[1]); Lk.new(mt.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.08
    b.inputs["Emission Color"].default_value = (*mc.srgb((0.1, 0.2, 0.45)), 1); b.inputs["Emission Strength"].default_value = 0.15
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*mc.srgb((0.55, 0.7, 1.0)), 1)
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.8
    Lk.new(tr.outputs[0], mx.inputs[1]); Lk.new(b.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], out.inputs[0])
    return m
WATER = water_mat()

# ================================================================== blocks / world
BL = {
    "white_wool": {"all": "block/white_wool.png"},
    "blue_wool": {"all": "block/blue_wool.png"},
    "stone": {"all": "block/stone.png"},
    "deepslate": {"all": "block/deepslate.png"},
    "sculk": {"all": "block/sculk.png", "vfrac": 0.25},
    "dirt": {"all": "block/dirt.png"},
    "grass": {"top": "block/grass_block_top.png", "side": "block/grass_block_side.png", "bottom": "block/dirt.png", "tint_top": mc.GRASS_TINT},
    "piston": {"top": "block/piston_top_sticky.png", "side": "block/piston_side.png", "bottom": "block/piston_bottom.png"},
    "diamond": {"all": "block/diamond_block.png"},
    "water": {"water": True},
}
_vm = {}
def _bmat(bt, face):
    b = BL[bt]
    if b.get("water"):
        return WATER, 1.0
    tex = b.get(face) or b.get("side" if face not in ("top", "bottom") else face) or b.get("all")
    tint = b.get("tint_top") if face == "top" else None
    key = (tex, tint)
    if key not in _vm:
        _vm[key] = mc.material([tex], tint=tint)
    return _vm[key], b.get("vfrac", 1.0)

DIRS = {"top": (0, 0, 1), "bottom": (0, 0, -1), "front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0)}
QUADS = {
    "top": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], "bottom": [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)],
    "front": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], "back": [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)],
    "left": [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], "right": [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
}
def vox(cells, name, cull, face_ok=None):
    verts, faces, uvs, mats = [], [], [], []
    mi, ml = {}, []
    for (x, y, z), bt in cells.items():
        for f, (dx, dy, dz) in DIRS.items():
            nb = (x + dx, y + dy, z + dz)
            nbt = cull.get(nb)
            if face_ok is not None:
                if not face_ok(x, y, z, f, nb):
                    continue
            elif nbt is not None and (nbt != "water" or bt == "water"):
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

PLAT_R = 4.5
def in_disk(i, j):
    return i * i + j * j <= PLAT_R * PLAT_R + 0.01
def fl(r):
    """continuous pool-floor top height at radius r (blue wool lining)."""
    if r <= 9.0:
        return -10.0
    if r >= 14.6:
        return -3.0                                  # 1-block-deep ledge along the rim (dark water, golem can stand on it)
    return -10.0 + 7.0 * (r - 9.0) / 5.6
def ft_cell(i, j):
    return int(round(fl(math.hypot(i, j))))

W = {}
for i in range(-30, 31):
    for j in range(-30, 31):
        r = math.hypot(i, j)
        if r > 29.5:
            continue
        if in_disk(i, j):
            edge = any(not in_disk(i + a, j + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for k in range(-16, -1):
                if k == -2:
                    bt = "piston"
                elif abs(i) <= 2 and abs(j) <= 2 and -11 <= k <= -8:
                    continue                                    # the sealed pit
                elif abs(i) <= 2 and abs(j) <= 2 and k == -12:
                    bt = "sculk"
                elif abs(i) <= 3 and abs(j) <= 3 and -16 <= k <= -7:
                    bt = "deepslate"
                elif edge and -10 <= k <= -3:
                    bt = "white_wool"                           # wool skirt (occludes splashes / swimming)
                else:
                    bt = "stone" if k > -12 else "deepslate"
                W[(i, j, k)] = bt
        elif r < 17.0:
            ft = ft_cell(i, j)
            deep = -16 if r < 11 else -12
            for k in range(deep, ft):
                W[(i, j, k)] = "blue_wool" if k == ft - 1 else ("stone" if k > -12 else "deepslate")
            for k in range(ft, -2):
                W[(i, j, k)] = "water"
        else:
            deep = -16 if r < 19.5 else -5
            for k in range(deep, -1):
                W[(i, j, k)] = ("white_wool" if r < 18.2 else "grass") if k == -2 else "dirt"
# stands: white wool tiers on the NE rim
for i in range(8, 15):
    for j in (18, 19, 20):
        for k in range(-1, j - 18):
            W[(i, j, k)] = "white_wool"
def stand_pos(x, tier):
    return V((x, 18.0 + tier, float(tier)))
# Alex's booth: wool counter; the prize (diamond-block pile) right where the bridge will land
for j in (3, 4, 5):
    W[(18, j, -1)] = "white_wool"
for c in ((18, 1, -1), (19, 1, -1), (18, 2, -1), (19, 2, -1), (19, 1, 0)):
    W[c] = "diamond"

NEAR = {c: b for c, b in W.items() if c[1] <= -2}
FAR = {c: b for c, b in W.items() if c[1] > -2}
world_far = vox(FAR, "WorldFar", W)
world_near = vox(NEAR, "WorldNear", W)
def cap_ok(x, y, z, f, nb):
    return f == "front" and y == -1 and nb in NEAR
world_cap = vox({c: b for c, b in FAR.items() if c[1] == -1}, "WorldCap", FAR, face_ok=cap_ok)

# ---------------- flip tiles: 6 piston groups x (far, near), each its own wool<->stone mix
TILE_MIX = []
TILE_OBS = []
NEAR_TILES = []
def tile_material(g):
    m = bpy.data.materials.new(f"Tile{g}"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    t1 = N.new("ShaderNodeTexImage"); t1.image = mc._img("block/white_wool.png"); t1.interpolation = "Closest"
    t2 = N.new("ShaderNodeTexImage"); t2.image = mc._img("block/stone.png"); t2.interpolation = "Closest"
    mx = N.new("ShaderNodeMixRGB"); mx.name = "TileMix"
    nt.links.new(t1.outputs["Color"], mx.inputs[1]); nt.links.new(t2.outputs["Color"], mx.inputs[2])
    nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    return m, mx.inputs[0]
groups = {}
for i in range(-5, 6):
    for j in range(-5, 6):
        if in_disk(i, j):
            if i == 0 and j == 0:
                g = 0
            else:
                g = int(((math.atan2(j, i) + math.pi) / (2 * math.pi)) * 6 + (0.5 if math.hypot(i, j) > 2.3 else 0)) % 6
            groups.setdefault((g, j <= -2), []).append((i, j))
for g in range(6):
    m, sock = tile_material(g)
    TILE_MIX.append(sock)
    obs = []
    for near in (False, True):
        cells = groups.get((g, near), [])
        if not cells:
            continue
        verts, faces, uvs = [], [], []
        for (i, j) in cells:
            for f in DIRS:
                n = len(verts)
                verts += [(i - 0.5 + a, j - 0.5 + b, -1 + c) for a, b, c in QUADS[f]]
                faces.append([n, n + 1, n + 2, n + 3]); uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
        me = bpy.data.meshes.new(f"Tiles{g}{'N' if near else 'F'}"); me.from_pydata(verts, [], faces); me.update()
        me.materials.append(m)
        uvl = me.uv_layers.new(name="UV")
        for li in range(len(me.loops)):
            uvl.data[li].uv = uvs[li]
        o = link(bpy.data.objects.new(me.name, me))
        obs.append(o)
        if near:
            NEAR_TILES.append(o)
    TILE_OBS.append(obs)

def tiles_state(f, stone):
    for s in TILE_MIX:
        s.default_value = 1.0 if stone else 0.0; s.keyframe_insert("default_value", frame=f)
def flip(f, to_stone, stagger=3):
    """six sticky-piston groups pull their tiles down and push the other block up, one group after another."""
    for g in range(6):
        tf = f + g * stagger
        s = TILE_MIX[g]
        s.default_value = 0.0 if to_stone else 1.0; s.keyframe_insert("default_value", frame=tf + 1)
        s.default_value = 1.0 if to_stone else 0.0; s.keyframe_insert("default_value", frame=tf + 2)
        for o in TILE_OBS[g]:
            for ff, z in ((tf, 0.0), (tf + 2, -0.42), (tf + 5, 0.0)):
                o.location.z = z; o.keyframe_insert("location", frame=ff)

# ---------------- bridge columns (pistons on the pool floor push white wool up to z=-1)
BRIDGE = []
BRIDGE_X = list(range(5, 17))
for i in BRIDGE_X:
    ft = ft_cell(i, 0)
    h = -1 - ft
    verts, faces, uvs = [], [], []
    for k in range(ft, -1):
        for f in DIRS:
            n = len(verts)
            verts += [(i - 0.5 + a, -0.5 + b, k + c) for a, b, c in QUADS[f]]
            faces.append([n, n + 1, n + 2, n + 3]); uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(f"Bridge{i}"); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(_bmat("white_wool", "side")[0])
    uvl = me.uv_layers.new(name="UV")
    for li in range(len(me.loops)):
        uvl.data[li].uv = uvs[li]
    o = link(bpy.data.objects.new(me.name, me))
    BRIDGE.append((i, o, h))

# ================================================================== generic helpers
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

def add_hurt(mat):
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.name = "Hurt"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0
    mx.inputs[2].default_value = (1.0, 0.45, 0.45, 1)
    nt.links.new(src, mx.inputs[1]); nt.links.new(mx.outputs[0], bsdf.inputs["Base Color"])
    return mx.inputs[0]

def flash(sock, f, hold=3, amt=0.45):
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
        x0 = (x - gx - 0.5) * s; z0 = (gy - y - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(Vv); Vv += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc]); U += [((x + 0.5) / Wd, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.6))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

def cube(name, size, mat, loc, origin_bottom=True):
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

# ---------------- particles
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

VIB_MAT = mc.material(["particle/vibration.png"], alpha=True, emission=9.0)
VIB_MAT.name = "Vibration"
EVENTS = []                         # (frame, kind, info) for the sound sheet / debugging
def vibration(f, src, section=False, big=False, dur=18, wy=-0.6, carry=False):
    """the blue vibration particle: lifts off the source, then dives in a straight line to the warden's tendrils.
    Unless carry, the sprites are cut at the end of the shot so they never leak into the next framing."""
    nxt = min([c for c in CUTS if c > f] or [TOTAL])
    src = V(src)
    tgt = V((0.0, wy, -7.9))
    if section:
        src = V((src.x, -1.65, src.z)); tgt = V((0.0, -1.65, -8.0))
    lift = src + V((0, 0, 0.35))
    size = (0.8 if big else 0.55) * (1.8 if section else 1.4)
    for k, (delay, sc_) in enumerate(((0, 1.0), (2, 0.7), (4, 0.45))):
        o = sprite("Vib", VIB_MAT, size, vfrac=18 / 126)
        keys = [(f - 1 + delay, src, 0.0), (f + delay, src, sc_), (f + 3 + delay, lift, sc_)]
        n = 6
        for q in range(1, n + 1):
            t = q / n
            keys.append((f + 3 + delay + int(round(t * (dur - 3))), lift.lerp(tgt, t), sc_))
        keys.append((f + dur + delay + 1, tgt, 0.0))
        if not carry and keys[-1][0] >= nxt - 1:
            keys = [k for k in keys if k[0] < nxt - 1]
            if len(keys) < 2:
                continue
            keys.append((nxt - 1, keys[-1][1], 0.0))
        sprite_path(o, keys)
    EVENTS.append((f, "vibration", tuple(src)))
    return f + dur          # arrival frame

BOOM_MATS = [mc.material([f"particle/sonic_boom_{i}.png"], alpha=True, emission=5.0) for i in range(16)]
def sonic_boom(f_hit, a, b, n=9, span=7):
    """warden sonic boom: teal rings strung along the line a->b, rippling out toward the target, arriving at f_hit."""
    a, b = V(a), V(b)
    for i in range(n):
        t = (i + 1) / n
        fi = f_hit - span + int(round(t * span))
        o = sprite("Boom", BOOM_MATS[min(15, 6 + i)], 1.7)
        p = a.lerp(b, t)
        sprite_path(o, [(fi - 1, p, 0.0), (fi, p, 1.0), (fi + 4, p, 1.5), (fi + 7, p, 0.0)])
    EVENTS.append((f_hit, "boom", tuple(b)))

def burst(frame, origin, n, mat, spread=1.0, up=2.5, size=0.09, life=24, gravity=4.9, floor=-99.0):
    for i in range(n):
        o = cube("p", (1, 1, 1), mat, (0, 0, 0), origin_bottom=False)
        s = size * (0.6 + random.random() * 0.8)
        vel = V((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        for k in range(0, life + 1, 2):
            tt = k / 30
            o.location = V(origin) + vel * tt + V((0, 0, -gravity * tt * tt))
            o.location.z = max(o.location.z, floor + s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.8),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame + life + 1)

SPLASH_MAT = flat_mat("SplashMat", (0.62, 0.78, 1.0), emission=0.6)
FOAM_MAT = flat_mat("FoamMat", (0.95, 0.98, 1.0), emission=0.5)
RING_MAT = flat_mat("RingMat", (0.9, 0.96, 1.0), emission=0.8, alpha=0.7)
def ripple(f, c, n=2, big=1.0, z=-1.98):
    for q in range(n):
        segs = 40; verts, faces = [], []
        for s_ in range(segs):
            a = 2 * math.pi * s_ / segs
            verts += [(math.cos(a) * 0.9, math.sin(a) * 0.9, 0), (math.cos(a), math.sin(a), 0)]
        for s_ in range(segs):
            a0, a1 = 2 * s_, 2 * ((s_ + 1) % segs)
            faces.append([a0, a1, a1 + 1, a0 + 1])
        me = bpy.data.meshes.new("Ripple"); me.from_pydata(verts, [], faces); me.materials.append(RING_MAT)
        o = link(bpy.data.objects.new("Ripple", me)); o.location = (c[0], c[1], z)
        f0 = f + q * 6
        for ff, s_ in ((f0 - 1, 0.0), (f0, 0.3 * big), (f0 + 20, 2.4 * big), (f0 + 21, 0.0)):
            o.scale = (s_, s_, 1 if s_ else 0); o.keyframe_insert("scale", frame=ff)

def splash(f, c, big=1.0):
    c = V((c[0], c[1], -2.0))
    burst(f, c, int(22 * big), SPLASH_MAT, spread=1.1 * big, up=4.2 * big, size=0.12 * big, life=22)
    burst(f, c, int(10 * big), FOAM_MAT, spread=0.7 * big, up=3.0 * big, size=0.1 * big, life=18)
    ripple(f, c, n=2, big=big)
    EVENTS.append((f, "splash", tuple(c)))

DRIP_MAT = flat_mat("Drip", (0.35, 0.55, 1.0), emission=0.8)
def drips(f0, f1, rig, every=5, spread=0.35, top=1.6):
    for f in range(f0, f1, every):
        o = cube("drip", (0.05, 0.05, 0.08), DRIP_MAT, (0, 0, 0))
        FOLLOW.append((f, rig, o, V((random.uniform(-spread, spread), random.uniform(-0.15, 0.15), random.uniform(0.6, top)))))

TEAR_MAT = flat_mat("Tear", (0.45, 0.8, 1.0), emission=0.7)

# ================================================================== rigs
class Golem:
    def __init__(self, name, start="medium"):
        self.rig = mc.iron_golem(name)
        m = own_material(self.rig)
        nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
        col = bsdf.inputs["Base Color"].links[0].from_socket
        self.cr = {}
        for stage in ("low", "medium", "high"):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = mc._img(f"entity/iron_golem/iron_golem_crackiness_{stage}.png"); t.interpolation = "Closest"
            mul = nt.nodes.new("ShaderNodeMath"); mul.name = "Crack" + stage; mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
            nt.links.new(t.outputs["Alpha"], mul.inputs[0])
            mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[1]); nt.links.new(t.outputs["Color"], mx.inputs[2])
            col = mx.outputs[0]; self.cr[stage] = mul.inputs[1]
        nt.links.new(col, bsdf.inputs["Base Color"])
        self.stage = None
        self.hurt = add_hurt(m)
        self.crack(start, 0)
    def crack(self, stage, frame):
        if frame > 0:
            for s, sock in self.cr.items():
                sock.default_value = 1.0 if s == self.stage else 0.0; sock.keyframe_insert("default_value", frame=frame - 1)
        for s, sock in self.cr.items():
            sock.default_value = 1.0 if s == stage else 0.0; sock.keyframe_insert("default_value", frame=frame)
        self.stage = stage

GOL = Golem("Golem", "medium")
golem = GOL.rig
baby = mc.villager("Baby", baby=True, profession=None)
vA = mc.villager("VA", profession="farmer")
vB = mc.villager("VB", profession="librarian")
vC = mc.villager("VC", profession="fisherman")
for v_ in (vA, vB, vC):
    v_.root.scale = (0.94,) * 3
steve = mc.steve("Steve")
alex = mc.alex("Alex")
warden = mc.warden("Warden")
STEVE_HURT = add_hurt(own_material(steve))
BABY_HURT = add_hurt(own_material(baby))
VH = {v_.name: add_hurt(own_material(v_)) for v_ in (vA, vB, vC)}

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

def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)

def walk(rig, f0, f1, p0, p1, yaw=None, period=16, amp=32, bob=0.04, arms=True, lean=4, zf=None, head=None, ramp=True):
    step = max(2, period // 4)
    frames = list(range(f0, f1, step)) + [f1]
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = yaw_to(p0, p1)
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = 1.0
        if ramp and (f1 - f0) > period * 2:
            k = max(0.0, min(1.0, t / 0.15, (1 - t) / 0.15))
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
            kw.update({"arm_r": (-s * 0.85, 0, 0), "arm_l": (s * 0.85, 0, 0)})
        rig.key(f, **kw)

def walk_path(rig, f0, f1, pts, **kw):
    pts = [V(q) for q in pts]
    d = [(b - a).length for a, b in zip(pts[:-1], pts[1:])]
    tot = sum(d); f = f0
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        fe = f1 if i == len(d) - 1 else f0 + int(round((f1 - f0) * sum(d[:i + 1]) / tot))
        walk(rig, f, fe, a, b, ramp=False, **kw); f = fe

def rest(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts if k not in ("arms",)}
    kw.update(extra)
    rig.key(f, **kw)

def sneak_pose(f, hz=0.0):
    steve.key(f, body=(26, 0, 0), head=(-22, 0, hz))

def fling_water(rig, f, p0, p1, height, dur, spin=360, hurt=None, swim_z=-3.45):
    """thrown up and out, one tumble, splashes into the pool upright, sinks to swimming depth."""
    p0, p1 = V(p0), V(p1)
    if hurt is not None:
        flash(hurt, f)
        EVENTS.append((f, "hurt", rig.name))
    root(rig, f - 1, loc=p0, pitch=0, roll=0)
    for k in range(0, dur + 1, 2):
        t = k / dur
        p = p0.lerp(p1, t)
        p.z = p0.z * (1 - t) + (-2.2) * t + 4 * height * t * (1 - t)
        root(rig, f + k, loc=p, pitch=-spin * t)
    root(rig, f + dur, loc=V((p1.x, p1.y, -2.2)), pitch=-spin)
    rig.key(f, **{k: ((-60 if "arm" in k else 20 if k == "leg_r" else -20 if k == "leg_l" else 0), 0, 0) for k in rig.parts if k in ("arm_r", "arm_l", "leg_r", "leg_l")})
    root(rig, f + dur + 6, loc=V((p1.x, p1.y, swim_z)))
    splash(f + dur, p1)
    return f + dur + 6

def swim(rig, f0, f1, p0, p1, swim_z=-3.45, period=14):
    p0, p1 = V(p0), V(p1)
    yaw = yaw_to(p0, p1)
    for f in list(range(f0, f1, 3)) + [f1]:
        t = (f - f0) / max(1, f1 - f0)
        p = p0.lerp(p1, t); p.z = swim_z + math.sin(f * 0.45) * 0.05
        root(rig, f, loc=p, yaw=yaw)
        s = math.sin((f - f0) / period * 2 * math.pi) * 30
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0)}
        if "arm_r" in rig.parts:
            kw.update({"arm_r": (-150 + s, 0, 0), "arm_l": (-150 - s, 0, 0)})
        rig.key(f, **kw)

def clear_after(rig, a, b):
    """remove root location/rotation keys in (a, b] (a fling that would run past its shot)."""
    ad = rig.root.animation_data
    if not (ad and ad.action):
        return
    for fc in ad.action.fcurves:
        if fc.data_path in ("location", "rotation_euler"):
            for k in [k for k in fc.keyframe_points if a < k.co.x <= b][::-1]:
                fc.keyframe_points.remove(k)

def hand_world(rig, part, off=(0, 0, -27.5)):
    return rig[part].matrix_world @ (V(off) * P)

def golem_swing(f, splay=8):
    golem.key(f - 4, arm_r=(20, 0, 0), arm_l=(20, 0, 0), body=(-4, 0, 0))
    golem.key(f, arm_r=(-55, 0, -splay), arm_l=(-55, 0, splay), body=(6, 0, 0))
    golem.key(f + 3, arm_r=(-118, 0, -splay), arm_l=(-118, 0, splay), body=(8, 0, 0))
    golem.key(f + 8, arm_r=(-100, 0, -splay), arm_l=(-100, 0, splay), body=(5, 0, 0))
    golem.key(f + 17, arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))

def stomp(f, leg="leg_r"):
    """deliberate golem stomp: knee-less leg lifts forward, slams down on frame f."""
    golem.key(f - 9, **{leg: (0, 0, 0)}, body=(0, 0, 0))
    golem.key(f - 4, **{leg: (-38, 0, 0)}, body=(-4, 0, 0), arm_r=(10, 0, 0), arm_l=(10, 0, 0))
    golem.key(f, **{leg: (0, 0, 0)}, body=(5, 0, 0), arm_r=(-6, 0, 0), arm_l=(-6, 0, 0))
    golem.key(f + 6, body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))

def villager_step(v, f, p0, p1, dur=8):
    walk(v, f, f + dur, p0, p1, yaw=yaw_of(v), period=dur, amp=26, bob=0.03, arms=False, lean=0)
    return f + dur - 1     # foot lands

def tendril_twitch(f, amp=35):
    for k, a in ((0, 0), (2, amp), (5, -amp * 0.6), (8, amp * 0.4), (12, 0)):
        warden.key(f + k, tendril_r=(0, -a, 0), tendril_l=(0, a, 0))

def warden_roar(f, n=18, look=(-32, 0, 0), arms=True):
    warden.key(f, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    aw = 40 if arms else 8
    warden.key(f + 5, head=look, body=(-12, 0, 0), arm_r=(-15, 0, -aw), arm_l=(-15, 0, aw), tendril_r=(0, -40, 0), tendril_l=(0, 40, 0))
    for k in range(7, n, 3):
        j = 5 if (k // 3) % 2 else -5
        warden.key(f + k, head=(look[0], j, look[2]), tendril_r=(0, -40 - j, 0), tendril_l=(0, 40 + j, 0))
    warden.key(f + n + 4, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))

def warden_charge(f_hit, look=(-30, 0, 0)):
    """sonic boom: leans back, chest blazes, then snaps forward on the hit."""
    warden.key(f_hit - 12, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    warden.key(f_hit - 6, head=look, body=(-16, 0, 0), arm_r=(20, 0, -20), arm_l=(20, 0, 20))
    warden.key(f_hit, head=(look[0] * 0.6, 0, 0), body=(8, 0, 0), arm_r=(-25, 0, -30), arm_l=(-25, 0, 30))
    warden.key(f_hit + 10, head=(look[0] * 0.6, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    for ff, v in ((f_hit - 13, None), (f_hit - 6, 9.0), (f_hit, 14.0), (f_hit + 6, 3.0)):
        if v is not None:
            GLOW_OVERRIDE.append((ff, v))

GLOW_OVERRIDE = []
FOLLOW = []

# ================================================================== lighting
world = mc.sky(color=(0.47, 0.65, 1.0), strength=1.0)
sun = mc.sun(rot=(52, 0, 32), energy=3.6, color=(1.0, 0.96, 0.88), name="Sun")
fill = mc.sun(rot=(60, 0, -150), energy=0.8, color=(0.75, 0.85, 1.0), name="Fill"); fill.data.use_shadow = False
for (lx, ly, lz) in ((-1.9, -1.2, -10.5), (1.9, -1.2, -10.5), (-1.8, 1.8, -9.8), (1.8, 1.8, -9.8)):
    mc.point_light((lx, ly, lz), energy=95, color=(0.15, 0.75, 0.95), name="PitTeal", size=0.5)
mc.point_light((0.0, -2.1, -8.0), energy=70, color=(0.55, 0.65, 1.0), name="PitRim", size=0.6)
WKEY = mc.point_light((0.5, -3.1, -8.1), energy=0, color=(0.82, 0.92, 1.0), name="WardenKey", size=1.2)
def wkey(f0, f1, e=160):
    for ff, v in ((0, 0), (f0 - 1, 0), (f0, e), (f1, e), (f1 + 1, 0)):
        WKEY.data.energy = v; WKEY.data.keyframe_insert("energy", frame=ff)
    for fc in WKEY.data.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"
def sun_warm(f, warm):
    sun.data.color = mc.srgb((1.0, 0.8, 0.55) if warm else (1.0, 0.96, 0.88)); sun.data.keyframe_insert("color", frame=f)
    sun.data.energy = 4.0 if warm else 3.6; sun.data.keyframe_insert("energy", frame=f)
sun_warm(0, False)

# ================================================================== camera
cam = mc.camera(lens=24)
cam.data.clip_start = 0.05
SHOTS = {"interp": {}}
def ck(f, loc, look, lens=None, interp="LINEAR"):
    prev = cam.rotation_euler.copy()
    cam.location = loc
    q = (V(look) - V(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", prev)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    SHOTS["interp"][f] = interp
def shot(n, a, la, b=None, lb=None, lens0=24, lens1=None, interp="LINEAR"):
    f0, f1 = S(n), E(n) + 1
    ck(f0, a, la, lens0, interp); ck(f1 - 1, b or a, lb or la, lens1 or lens0, interp)
SHAKES = []
def shake(f, n=4, amt=0.06):
    SHAKES.append((f, f + n, amt))

# ================================================================== props
# lever on the booth counter (cobblestone plate + stick handle that tilts +-40 deg)
LEVER_POS = V((18.28, 4.28, 0.0))
lever_base = cube("LeverBase", (0.3, 0.42, 0.12), mc.material(["block/cobblestone.png"]), LEVER_POS)
lever = link(bpy.data.objects.new("LeverPivot", None)); lever.location = LEVER_POS + V((0, 0, 0.1)); lever.rotation_mode = "XYZ"
lh = cube("LeverHandle", (0.08, 0.08, 0.5), mc.material(["block/lever.png"]), (0, 0, 0)); lh.parent = lever
_lev = {"on": False}
def lever_pull(f):
    a0 = 40 if _lev["on"] else -40
    _lev["on"] = not _lev["on"]
    okey(lever, f - 1, rot=(0, a0, 0)); okey(lever, f + 2, rot=(0, -a0, 0))
okey(lever, 0, rot=(0, -40, 0))

POPPY_G = item_obj("PoppyGolem", "block/poppy.png", px_size=0.03)
POPPY_B = item_obj("PoppyBaby", "block/poppy.png", px_size=0.03)

# diamond glints (small white sparkle cubes popping on the prize pile)
GLINT_MAT = flat_mat("Glint", (1.0, 1.0, 1.0), emission=3.5)
def glints(f0, f1, every=5, seed=2):
    rnd = random.Random(seed)
    faces = [lambda: V((17.47, rnd.uniform(0.6, 2.4), rnd.uniform(-0.9, -0.1))),       # west face of the pile
             lambda: V((rnd.uniform(17.6, 18.4), rnd.uniform(0.6, 2.4), 0.03)),        # top of the pile
             lambda: V((rnd.uniform(18.6, 19.4), rnd.uniform(1.6, 2.4), 0.03)),
             lambda: V((18.47, rnd.uniform(0.6, 1.4), rnd.uniform(0.1, 0.9))),         # the top block
             lambda: V((rnd.uniform(18.6, 19.4), rnd.uniform(0.6, 1.4), 1.03))]
    for f in range(f0, f1, every):
        o = cube("glint", (0.05, 0.05, 0.05), GLINT_MAT, (0, 0, 0), origin_bottom=False)
        p = rnd.choice(faces)()
        okey(o, f - 1, loc=p, scale=0.0); okey(o, f, scale=1.0); okey(o, f + 3, scale=1.4); okey(o, f + 6, scale=0.0)

# ================================================================== positions
G0 = V((0.6, 1.7, 0))
BB0 = V((1.2, 1.25, 0))
BB = V((1.7, 0.4, 0))
BS = V((1.7, -0.05, 0))
A0, AW1, AW2 = V((-2.9, -0.6, 0)), V((-2.65, -0.6, 0)), V((-2.45, -0.62, 0))
A1, A2, A3 = V((-2.4, -0.5, 0)), V((-2.15, -0.42, 0)), V((-2.35, -0.3, 0))
B0, B1 = V((-2.0, 2.4, 0)), V((-2.25, 2.6, 0))
C0, C1 = V((2.7, 0.3, 0)), V((2.7, 0.6, 0))
S0 = V((-0.6, 3.4, 0))
S11 = V((-0.8, 2.55, 0))
SB = V((2.25, 1.26, 0))
SP = V((-1.55, 0.15, 0))
GC = V((0, 0, 0))
AL = V((19.15, 4.0, -1))
DIA = V((18.6, 1.5, -0.3))
B_END = V((16.75, -3.45, -1.0))
EDGE_W = V((-3.85, 0.25, 0))
ST_A, ST_B, ST_C, ST_S = stand_pos(9.6, 0), stand_pos(10.6, 1), stand_pos(11.7, 0), stand_pos(12.4, 2)
def face_centre(p):
    return 0.0
CAM_CU = V((0, -1.6, 0.95)); LOOK_CU = V((0, 0, 0.82))      # hook / stumble / final: the same close-up, relative to the baby
SEC_A = ((-1.5, -10.0, -4.3), (-1.1, 0.0, -4.3))            # wool-vs-stone A/B section framing
CAM_AMED = ((-2.55, -3.6, 1.25), (-2.5, -0.5, 0.95))         # wool-vs-stone A/B medium framing
CAM_PRIZE = ((16.1, 6.3, 1.65), (18.95, 3.3, 0.35))         # Alex + lever + diamonds in one frame
CAM_LEVER = ((16.4, 5.6, 0.85), (18.9, 3.9, 0.25))           # Alex close, diamonds out of frame
WFACE = ((0.0, -3.45, -8.95), (0.0, -0.6, -8.35))             # warden face, straight on through the cutaway

def gstep(x, y):
    return float(max(ft_cell(int(round(x + dx)), int(round(y + dy))) for dx in (-0.4, 0.4) for dy in (-0.3, 0.3)))
def gstep_wide(x, y):
    """highest floor cell under the golem's whole width, arms included (wading up the stepped slope)."""
    return float(max(ft_cell(int(round(x + dx)), int(round(y + dy))) for dx in (-0.5, 0.0, 0.5) for dy in (-0.8, -0.4, 0.0, 0.4, 0.8)))
L_ARM = 1.74

# ================================================================== STORY
for r_ in (golem, baby, vA, vB, vC, steve, alex, warden):
    rest(r_, 0)
baby.key(0, arms=(-43, 0, 0))
WARDEN_AT = V((0, -0.6, -11.0))
root(warden, 0, loc=WARDEN_AT, yaw=0)
root(alex, 0, loc=AL, yaw=-90)
# the flash-forward hook happens late in the game: A, B, C are already wet in the stands
for v_, p in ((vA, ST_A), (vB, ST_B), (vC, ST_C)):
    root(v_, 0, loc=p, yaw=0)
hide(POPPY_G, 0, True); hide(POPPY_B, 0, True)
for (i, o, h) in BRIDGE:
    hide(o, 0, True)
glints(4, TOTAL - 1, every=7)

def idle_heads(rigs, f0, f1, amp=14, seed=0):
    rnd = random.Random(seed)
    for r_ in rigs:
        ph = rnd.random() * 6
        for f in range(f0, f1, 12):
            r_.key(f, head=(rnd.uniform(-4, 6), 0, math.sin(f * 0.07 + ph) * amp))

# ---------------- h1 / stumble: the baby stumbles on grey stone (hook = flash-forward of the stumble shot)
def stumble_beat(o, tag):
    snap(steve, o, loc=SB, yaw=0)
    sneak_pose(o); steve.key(o, arm_r=(-70, 0, -15), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    steve.key(o + 7, arm_r=(0, 0, 0)); sneak_pose(o + 7); sneak_pose(o + 35, hz=-12)
    snap(golem, o, loc=G0, yaw=0)
    rest(golem, o)
    golem.key(o + 6, head=(0, 0, 0)); golem.key(o + 14, head=(14, 0, 30)); golem.key(o + 35, head=(16, 0, 32))
    snap(baby, o, loc=BB + V((0, -0.2, 0)), yaw=0, pitch=14)
    baby.key(o, leg_r=(-30, 0, 0), leg_l=(20, 0, 0), head=(-10, 0, 0))
    root(baby, o + 5, loc=BB + V((0, -0.33, 0.02)), pitch=10)
    baby.key(o + 5, leg_r=(-10, 0, 0), leg_l=(28, 0, 0))
    root(baby, o + 9, loc=BS, pitch=3)
    baby.key(o + 9, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    root(baby, o + 12, loc=BS, pitch=0)
    vibration(o + 10, BS + V((0.06, -0.05, 0.05)))
    EVENTS.append((o + 9, "step_stone", tag))
    baby.key(o + 12, head=(0, 0, 0)); baby.key(o + 15, head=(-4, 0, 30)); baby.key(o + 19, head=(-4, 0, 30))
    baby.key(o + 22, head=(-4, 0, -30)); baby.key(o + 26, head=(-4, 0, -30)); baby.key(o + 30, head=(24, 0, 0)); baby.key(o + 35, head=(26, 0, 4))
stumble_beat(S("h1"), "hook")
tiles_state(0, True)
ck(S("h1"), BS + CAM_CU, BS + LOOK_CU, 24); ck(E("h1"), BS + CAM_CU, BS + LOOK_CU, 24)

# ---------------- h2 SECTION: the same particle dives through the cutaway; the warden below jerks awake
f = S("h2")
snap(steve, f, loc=SB, yaw=0); sneak_pose(f, hz=-12); steve.key(f, arm_r=(0, 0, 0))
snap(golem, f, loc=G0, yaw=0); golem.key(f, head=(16, 0, 32))
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(26, 0, 4))
rest(warden, f); warden.key(f, head=(12, 0, 0))
arr = vibration(f + 1, BS + V((0.06, -0.05, 0.05)), section=True, dur=15)
tendril_twitch(arr, 50)
warden.key(arr, head=(12, 0, 0), body=(0, 0, 0)); warden.key(arr + 4, head=(-28, 0, 10), body=(-6, 0, 0))
warden.key(E("h2"), head=(-30, 0, 10), body=(-6, 0, 0))
GLOW_OVERRIDE += [(arr, 1.0), (arr + 3, 10.0), (arr + 10, 4.0)]
EVENTS.append((arr, "tendril", "loud"))
shot("h2", (0.9, -11.0, -4.0), (0.6, 0.0, -4.4), lens0=22)

# ---------------- h3 warden face, straight on and lit: tendrils flare, chest pulses, it stares up toward the sound
f = S("h3")
rest(warden, f); warden.key(f, head=(-26, 0, 8), body=(-5, 0, 0))
warden.key(f + 5, head=(-12, 0, 2), body=(-3, 0, 0), arm_r=(-8, 0, -12), arm_l=(-8, 0, 12))
warden.key(E("h3"), head=(-14, 0, 0), body=(-3, 0, 0), arm_r=(-8, 0, -12), arm_l=(-8, 0, 12))
tendril_twitch(f + 1, 55); tendril_twitch(f + 12, 40)
GLOW_OVERRIDE += [(f + 1, 6.0), (f + 4, 12.0), (f + 12, 3.0), (f + 16, 11.0), (E("h3"), 5.0)]
EVENTS.append((f + 1, "listening_angry", None))
wkey(f, E("h3"))
shot("h3", WFACE[0], WFACE[1], V(WFACE[0]) + V((0, 0.35, 0.02)), WFACE[1], lens0=26)

# ---------------- est: the arena (floor WHITE): high wide, crane down and through the floor (SECTION)
f = S("est")
tiles_state(f, False)
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
snap(baby, f, loc=BB0, yaw=-10); rest(baby, f)
snap(steve, f, loc=S0, yaw=0); rest(steve, f)
for v_, p in ((vA, A0), (vB, B0), (vC, C0)):
    snap(v_, f, loc=p, yaw=0); rest(v_, f)
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
rest(warden, f); warden.key(f, head=(14, 0, 0))
idle_heads([vA, vB, vC, steve], f, E("est"), seed=3)
baby.key(f, head=(0, 0, -20)); baby.key(f + 30, head=(-6, 0, 10))
ck(f, (8.0, -21.0, 12.5), (3.0, 3.0, -1.0), 20, "BEZIER")
ck(f + 36, (2.0, -14.4, 1.0), (0.8, 0.0, -2.2), 21, "BEZIER")
ck(f + 40, (1.0, -12.4, -1.4), (0.4, 0.0, -3.6), 22, "BEZIER")
ck(E("est"), (0.0, -10.6, -4.4), (0.0, 0.0, -4.4), 22, "BEZIER")

# ---------------- prize: Alex holds up a diamond (the prize), then gestures to the diamond pile beside her
f = S("prize")
DIAM = item_obj("DiamondItem", "item/diamond.png", px_size=0.03)
DIAM.parent = alex["arm_r"]; DIAM.location = V((0, -0.03, -0.66)); DIAM.rotation_mode = "XYZ"
hide(DIAM, 0, True); hide(DIAM, f, False); hide(DIAM, E("prize") + 1, True)
def alex_arm_r(ff, ax, **kw):
    alex.key(ff, arm_r=(ax, 0, 0), **kw)
    okey(DIAM, ff, rot=(-ax, 0, 0))
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
alex_arm_r(f, -55, head=(0, 0, 0))
alex_arm_r(f + 6, -158, head=(-14, 0, 0), body=(-3, 0, 0))
alex_arm_r(f + 18, -156, head=(-12, 0, 0), body=(-3, 0, 0))
alex_arm_r(f + 25, -70, head=(4, 0, 34), body=(0, 0, 0))
alex.key(f + 20, arm_l=(0, 0, 0)); alex.key(f + 27, arm_l=(-30, -75, 0)); alex.key(E("prize"), arm_l=(-30, -75, 0), head=(4, 0, 36))
alex_arm_r(E("prize"), -70)
EVENTS.append((f + 6, "prize", None))
YD = yaw_to(AL, DIA)
shot("prize", CAM_PRIZE[0], CAM_PRIZE[1], V(CAM_PRIZE[0]) + V((0.1, -0.1, 0)), CAM_PRIZE[1], lens0=26)

# ---------------- look: the contestants look at the diamonds... then down at the floor they must stand on
f = S("look")
for r_, p in ((vA, A0), (vB, B0), (vC, C0), (steve, S0), (golem, G0), (baby, BB0)):
    snap(r_, f, loc=p, yaw=yaw_to(p, DIA)); rest(r_, f)
    r_.key(f + 2, head=(-6, 0, 0)); r_.key(f + 18, head=(-6, 0, 0)); r_.key(f + 24, head=(26, 0, 0)); r_.key(E("look"), head=(28, 0, 0))
steve.key(f + 4, body=(10, 0, 0), head=(-12, 0, 0)); steve.key(f + 20, body=(10, 0, 0), head=(-12, 0, 0))
steve.key(f + 26, body=(4, 0, 0), head=(22, 0, 0))
baby.key(f + 2, head=(-14, 0, 0)); baby.key(f + 18, head=(-14, 0, 0))
shot("look", (6.8, 1.8, 1.6), (-0.4, 0.9, 0.7), (6.6, 1.78, 1.58), (-0.4, 0.9, 0.7), lens0=22)

# ---------------- wmed: rule A - on WHITE wool, A takes a step: no particle, nothing
f = S("wmed")
snap(vA, f, loc=A0, yaw=0); rest(vA, f)
vA.key(f + 2, head=(0, 0, -16))
land = villager_step(vA, f + 4, A0, AW1, dur=9)
EVENTS.append((land, "step_wool", "A"))
vA.key(land + 4, head=(18, 0, 0)); vA.key(E("wmed"), head=(22, 0, 4))
shot("wmed", CAM_AMED[0], CAM_AMED[1], lens0=24)

# ---------------- wsec SECTION: A steps again on wool; below, the warden sleeps on, calm
f = S("wsec")
snap(vA, f, loc=AW1, yaw=0); rest(vA, f); vA.key(f, head=(10, 0, 0))
land = villager_step(vA, f + 5, AW1, AW2, dur=9)
EVENTS.append((land, "step_wool", "A"))
land2 = villager_step(vA, f + 20, AW2, AW1, dur=9)
EVENTS.append((land2, "step_wool", "A"))
rest(warden, f); warden.key(f, head=(14, 0, 0)); warden.key(E("wsec"), head=(16, 0, 2))
shot("wsec", SEC_A[0], SEC_A[1], lens0=22)

# ---------------- lev1: Alex pulls the lever (close, diamonds out of frame)
f = S("lev1")
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
alex.key(f + 3, head=(8, 0, 0), arm_r=(0, 0, 0))
alex.key(f + 9, arm_r=(-84, 0, 6), head=(16, 0, 0), body=(4, 0, 0))
alex.key(f + 12, arm_r=(-72, 0, 6))
lever_pull(f + 12)
EVENTS.append((f + 12, "lever", "close"))
alex.key(f + 19, arm_r=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0)); alex.key(E("lev1"), head=(-6, 0, 0))
shot("lev1", CAM_LEVER[0], CAM_LEVER[1], lens0=30)

# ---------------- flip1: tiles flip white -> grey; everyone freezes
f = S("flip1")
flip(f + 4, True)
EVENTS.append((f + 4, "flip", None))
for r_, p in ((vA, AW1), (vB, B0), (vC, C0), (steve, S0), (golem, G0), (baby, BB0)):
    snap(r_, f, loc=p, yaw=0); rest(r_, f)
    r_.key(f + 16, head=(0, 0, 0)); r_.key(f + 22, head=(18, 0, 0))
shot("flip1", (0.4, -8.2, 1.5), (0.4, 0.5, 0.4), lens0=20)

# ---------------- gsec SECTION (same framing as wsec): rule B - the same step on GREY stone: particle dives, warden twitches
f = S("gsec")
snap(vA, f, loc=AW1, yaw=0); rest(vA, f); vA.key(f, head=(10, 0, 0))
land = villager_step(vA, f + 6, AW1, A1, dur=9)
arr = vibration(land + 1, A1 + V((0, 0, 0.05)), section=True)
EVENTS.append((land, "step_stone", "A1"))
rest(warden, f); warden.key(f, head=(14, 0, 0))
tendril_twitch(arr, 45)
warden.key(arr, head=(14, 0, 0)); warden.key(arr + 4, head=(-20, 0, -8))
GLOW_OVERRIDE += [(arr, 1.0), (arr + 3, 8.0)]
EVENTS.append((arr, "tendril", "loud"))
vA.key(land + 6, head=(22, 0, 0))
shot("gsec", SEC_A[0], SEC_A[1], lens0=22)

# ---------------- a2 (same framing as wmed): A shifts again on stone -> particle 2; he looks down, scared
f = S("a2")
snap(vA, f, loc=A1, yaw=0); rest(vA, f); vA.key(f, head=(14, 0, 0))
land = villager_step(vA, f + 6, A1, A2, dur=9)
vibration(land + 1, A2 + V((0.05, 0, 0.05)))
EVENTS.append((land, "step_stone", "A2"))
EVENTS.append((land + 12, "tendril", "soft"))
vA.key(land + 5, head=(24, 0, 0)); vA.key(land + 12, head=(24, 0, -20)); vA.key(E("a2"), head=(24, 0, -22))
shot("a2", CAM_AMED[0], CAM_AMED[1], lens0=24)

# ---------------- a3 SECTION low: third step, vibration 3, the warden roars
f = S("a3")
snap(vA, f, loc=A2, yaw=0); rest(vA, f)
land = villager_step(vA, f + 5, A2, A3)
arr = vibration(land + 1, A3 + V((0, 0, 0.05)), section=True)
EVENTS.append((land, "step_stone", "A3"))
warden.key(f, head=(-18, 0, -8))
tendril_twitch(arr, 45)
EVENTS.append((arr, "tendril", "loud"))
warden_roar(arr + 2, n=14, look=(-34, 0, -10))
EVENTS.append((arr + 2, "roar", None))
GLOW_OVERRIDE += [(arr + 2, 2.0), (arr + 7, 11.0), (arr + 16, 9.0)]
shot("a3", (0.3, -10.0, -9.5), (-0.3, 0.0, -4.0), lens0=20)

# ---------------- boomA SECTION wide: the sonic boom hits A, flung up and out
f = S("boomA")
HITA = f + 18
snap(vA, f, loc=A3, yaw=0); rest(vA, f)
vA.key(f + 6, head=(20, 0, 0))
warden_charge(HITA, look=(-30, 0, -10))
sonic_boom(HITA, (0.0, -1.7, -9.3), (A3.x, -1.7, 1.2))
shake(HITA, 4, 0.07)
fling_water(vA, HITA, A3, V((-9.5, -0.8, -2.0)), 4.5, 20, hurt=VH["VA"])
shot("boomA", (-2.6, -13.5, -3.0), (-2.8, 0.0, -3.0), lens0=22)

# ---------------- splA wide high: A splashes in, swims off toward the stands
swim(vA, HITA + 26, E("splA"), V((-9.5, -0.8, 0)), V((-9.0, 2.2, 0)))
shot("splA", (-5.0, -8.5, 3.0), (-9.0, 0.8, -2.2), lens0=24)

# ---------------- sneak: Steve sneaks to the middle: no particles; smug side-eye
f = S("sneak")
snap(steve, f, loc=S0, yaw=0)
for ff in range(f, f + 29, 4):
    sneak_pose(ff)
walk(steve, f + 2, f + 26, S0, S11, yaw=0, period=16, amp=16, bob=0.0, arms=True, lean=26, head=(-22, 0, 0), ramp=False)
steve.key(f + 26, arm_r=(0, 0, 0), arm_l=(0, 0, 0))
sneak_pose(f + 27); sneak_pose(f + 30, hz=32); sneak_pose(E("sneak"), hz=34)
for r_ in (vB, vC, baby):
    r_.key(f, head=(0, 0, 0))
ck(f, (-1.6, 0.7, 0.55), (-0.55, 3.1, 0.15), 24, "BEZIER")
ck(f + 11, (-1.6, 0.7, 0.55), (-0.55, 2.9, 0.2), 24, "BEZIER")
ck(f + 25, (-1.6, 0.7, 0.6), (-0.5, 2.45, 1.3), 24, "BEZIER")
ck(E("sneak"), (-1.6, 0.7, 0.6), (-0.5, 2.45, 1.32), 24, "BEZIER")

# ---------------- geyes: low CU golem: his eyes follow Steve, brow lowers
f = S("geyes")
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
golem.key(f + 3, head=(0, 0, 0)); golem.key(f + 11, head=(0, 0, -38)); golem.key(f + 16, head=(0, 0, -38))
golem.key(f + 21, head=(10, 0, -36)); golem.key(E("geyes"), head=(11, 0, -36))
shot("geyes", (0.2, -0.1, 0.9), (0.6, 1.7, 2.25), lens0=24)

# ---------------- bB: montage: B steps -> particle -> boom from below -> flung; whip pan out
f = S("bB")
snap(vA, f, loc=ST_A, yaw=0); rest(vA, f)
snap(vB, f, loc=B0, yaw=0); rest(vB, f)
root(vB, f + 1, yaw=0); root(vB, f + 3, yaw=-40)
land = villager_step(vB, f + 3, B0, B1, dur=7)
vibration(land + 1, B1 + V((0, 0, 0.05)), dur=12)
EVENTS.append((land, "step_stone", "B"))
HITB = f + 22
sonic_boom(HITB, B1 + V((0.1, -0.1, -0.6)), B1 + V((0, 0, 1.3)), n=6, span=5)
vB.key(HITB - 4, head=(26, 0, 0))
fling_water(vB, HITB, B1, V((-8.0, 9.0, -2.0)), 5.0, 22, hurt=VH["VB"])
clear_after(vB, E("bB"), E("bB") + 60)
ck(f, (-1.7, -0.7, 1.3), (-2.05, 2.4, 1.0), 24)
ck(HITB, (-1.7, -0.7, 1.3), (-2.1, 2.45, 1.05), 24, "BEZIER")
ck(E("bB"), (-1.7, -0.7, 1.4), (-5.0, 6.5, 8.0), 24, "BEZIER")

# ---------------- cC: whip in: C the same; splash; A and B already wet in the stands
f = S("cC")
snap(vB, f, loc=ST_B, yaw=0); rest(vB, f)
snap(vA, f, loc=ST_A, yaw=0)
drips(f, E("three"), vA, every=6); drips(f, E("three"), vB, every=6)
snap(vC, f, loc=C0, yaw=0); rest(vC, f)
land = villager_step(vC, f + 2, C0, C1, dur=7)
vibration(land + 1, C1 + V((0, 0, 0.05)), dur=10)
EVENTS.append((land, "step_stone", "C"))
HITC = f + 17
sonic_boom(HITC, C1 + V((0.1, -0.1, -0.6)), C1 + V((0, 0, 1.3)), n=6, span=5)
vC.key(HITC - 4, head=(26, 0, 0))
fling_water(vC, HITC, C1, V((9.0, 3.0, -2.0)), 3.0, 11, hurt=VH["VC"])
clear_after(vC, E("cC"), E("cC") + 60)
ck(f, (9.0, -9.5, 5.5), (12.0, -1.0, 9.0), 20, "BEZIER")
ck(f + 5, (9.0, -9.5, 5.5), (3.6, 4.0, 0.4), 20, "BEZIER")
ck(E("cC"), (9.0, -9.5, 5.5), (3.6, 4.0, 0.4), 20)

# ---------------- relief: warm push-in: floor flips white; the baby skips and leans on the golem
f = S("relief")
sun_warm(f - 1, False); sun_warm(f, True); sun_warm(E("relief"), True); sun_warm(S("three"), False)
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
alex.key(f + 1, arm_r=(-84, 0, 6), body=(4, 0, 0)); alex.key(f + 4, arm_r=(-72, 0, 6))
lever_pull(f + 4)
EVENTS.append((f + 4, "lever", "far"))
alex.key(f + 10, arm_r=(0, 0, 0), body=(0, 0, 0))
flip(f + 5, False)
EVENTS.append((f + 5, "flip", None))
snap(vC, f, loc=ST_C, yaw=0); rest(vC, f)
drips(f, E("three"), vC, every=6)
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
snap(baby, f, loc=BB0 + V((0.25, -0.35, 0)), yaw=-10); rest(baby, f)
for k, (dz, f_) in enumerate(((0.0, 20), (0.22, 23), (0.0, 26), (0.2, 29), (0.0, 32))):
    root(baby, f + f_, loc=BB0 + V((0.25 - 0.125 * min(k, 2), -0.5 + 0.175 * min(k, 2), dz)), yaw=-10 + 3 * k)
EVENTS.append((f + 20, "baby_happy", None))
root(baby, f + 36, loc=BB0 - V((0, 0.24, 0)), yaw=0, pitch=-3)
baby.key(f + 32, head=(0, 0, 0)); baby.key(E("relief"), head=(-14, 0, 0))
golem.key(f + 24, head=(0, 0, 0)); golem.key(f + 32, head=(28, 0, 22))
golem.key(f + 32, arm_l=(0, 0, 0)); golem.key(E("relief"), arm_l=(-5, 0, 2))
ck(f, (-2.2, -0.1, 1.5), (1.8, 1.3, 1.25), 18, "BEZIER")
ck(E("relief"), (-1.8, 0.05, 1.48), (1.8, 1.3, 1.25), 18, "BEZIER")

# ---------------- three: high wide: lever again, floor back to grey; three left
f = S("three")
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
alex.key(f + 1, arm_r=(-84, 0, 6)); alex.key(f + 4, arm_r=(-72, 0, 6)); alex.key(f + 10, arm_r=(0, 0, 0))
lever_pull(f + 4)
EVENTS.append((f + 4, "lever", "far"))
flip(f + 7, True)
EVENTS.append((f + 7, "flip", None))
snap(baby, f, loc=BB, yaw=0); rest(baby, f)
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
snap(steve, f, loc=S11, yaw=0); rest(steve, f)
for r_ in (baby, golem, steve):
    r_.key(f + 19, head=(0, 0, 0)); r_.key(f + 23, head=(8, 0, 0))
shot("three", (0.6, -6.6, 9.6), (0.6, 0.8, 0.0), lens0=24)

# ---------------- shove: Steve sneaks behind the baby and shoves him
f = S("shove")
snap(steve, f, loc=S11, yaw=0)
sneak_pose(f)
walk_path(steve, f + 1, f + 21, [S11, V((0.6, 2.75, 0)), V((2.6, 2.3, 0)), SB], period=16, amp=16, bob=0.0, lean=26, head=(-22, 0, 0))
root(steve, f + 22, yaw=0)
sneak_pose(f + 22)
steve.key(f + 22, arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
SHOVE = f + 25
steve.key(SHOVE - 3, arm_r=(10, 0, 0)); steve.key(SHOVE, arm_r=(-70, 0, -15)); steve.key(E("shove"), arm_r=(-62, 0, -15))
EVENTS.append((SHOVE, "baby_hurt", None))
snap(baby, f, loc=BB, yaw=0); rest(baby, f)
baby.key(f + 8, head=(8, 0, 0))
root(baby, SHOVE - 1, loc=BB, pitch=0)
root(baby, SHOVE, loc=BB + V((0, -0.05, 0)), pitch=4)
root(baby, SHOVE + 2, loc=BB + V((0, -0.12, 0)), pitch=10)
root(baby, E("shove"), loc=BB + V((0, -0.2, 0)), pitch=14)
baby.key(SHOVE, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(8, 0, 0)); baby.key(E("shove"), leg_r=(-30, 0, 0), leg_l=(20, 0, 0), head=(-10, 0, 0))
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
golem.key(f + 20, head=(0, 0, 0)); golem.key(f + 30, head=(8, 0, 20))
shot("shove", (3.6, -1.6, 1.25), (1.6, 0.9, 0.9), lens0=24)

# ---------------- stumble: the hook, explained
stumble_beat(S("stumble"), "stumble")
ck(S("stumble"), BS + CAM_CU, BS + LOOK_CU, 24); ck(E("stumble"), BS + CAM_CU, BS + LOOK_CU, 24)

# ---------------- gwalk: the golem looks at the baby, at the floor, walks to the exact centre
f = S("gwalk")
snap(golem, f, loc=G0, yaw=0); rest(golem, f)
golem.key(f, head=(16, 0, 32)); golem.key(f + 6, head=(16, 0, 32)); golem.key(f + 10, head=(34, 0, 0))
yw = yaw_to(G0, GC)
root(golem, f + 9, yaw=0); root(golem, f + 12, yaw=yw)
walk(golem, f + 12, f + 24, G0, GC, yaw=yw, period=12, amp=20, bob=0.02, lean=0, head=(20, 0, 0), ramp=False)
EVENTS.append((f + 18, "golem_step", None)); EVENTS.append((f + 24, "golem_step", None))
vibration(f + 25, GC + V((0.25, -0.1, 0.05)), dur=10)
root(golem, f + 27, yaw=0)
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(26, 0, 4))
shot("gwalk", (1.5, -2.8, 0.45), (0.35, 0.8, 1.6), lens0=22)

# ---------------- stomp SECTION: deliberate stomp -> big vibration; warden's head turns to the centre
f = S("stomp")
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
golem.key(f, head=(14, 0, 0))
STA = f + 12
stomp(STA)
EVENTS.append((STA, "golem_stomp", None))
arr = vibration(STA + 1, V((-0.28, -0.1, 0.05)), section=True, big=True)
rest(warden, f); warden.key(f, head=(-18, 0, -10))
tendril_twitch(arr, 45)
EVENTS.append((arr, "tendril", "loud"))
warden.key(arr, head=(-18, 0, -10)); warden.key(arr + 6, head=(-36, 0, 0))
GLOW_OVERRIDE += [(arr, 2.0), (arr + 3, 10.0)]
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(10, 0, -30))
shot("stomp", (0.4, -10.0, -4.4), (0.1, 0.0, -4.4), lens0=22)

# ---------------- foot: low CU golem foot: third stomp -> particle
f = S("foot")
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
STB = f + 13
stomp(STB)
EVENTS.append((STB, "golem_stomp", None))
vibration(STB + 1, V((-0.28, -0.25, 0.05)), big=True, dur=12)
EVENTS.append((STB + 13, "tendril", "soft"))
shot("foot", (0.75, -1.3, 0.3), (-0.22, 0.0, 0.32), lens0=24)

# ---------------- roar: warden face straight on through the cutaway, lit: it roars (at the golem)
f = S("roar")
rest(warden, f); warden.key(f, head=(-20, 0, 0))
warden_roar(f + 2, n=22, look=(-12, 0, 0), arms=True)
EVENTS.append((f + 2, "roar", None))
GLOW_OVERRIDE += [(f + 2, 3.0), (f + 8, 12.0), (f + 26, 10.0)]
wkey(f, E("roar"))
shot("roar", WFACE[0], WFACE[1], V(WFACE[0]) + V((0, 0.4, 0.0)), WFACE[1], lens0=26)

# ---------------- boomG SECTION wide: the boom rises through the floor and hits the golem
f = S("boomG")
HITG = f + 18
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
warden_charge(HITG, look=(-40, 0, 0))
sonic_boom(HITG, (0.0, -1.7, -9.3), (0.0, -1.7, 1.6), n=10)
flash(GOL.hurt, HITG)
golem.key(HITG, body=(0, 0, 0), head=(0, 0, 0)); golem.key(HITG + 2, body=(-6, 0, 0), head=(-10, 0, 0)); golem.key(HITG + 8, body=(0, 0, 0), head=(0, 0, 0))
shake(HITG, 3, 0.07)
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(10, 0, -30))
shot("boomG", (0.3, -11.5, -4.2), (0.0, 0.0, -4.2), lens0=22)

# ---------------- cracks: low angle: cracks jump medium -> high; he doesn't move an inch
f = S("cracks")
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
CR = f + 4
GOL.crack("high", CR); flash(GOL.hurt, CR, hold=2, amt=0.35)
EVENTS.append((CR, "golem_damage", None))
shake(CR, 3, 0.05)
golem.key(CR + 10, head=(0, 0, 0)); golem.key(CR + 18, head=(-6, 0, 0))
shot("cracks", (0.55, -1.75, 0.35), (0.0, 0.0, 1.95), lens0=22)

# ---------------- punch: Steve sneaks up and punches the golem to push him off: nothing moves
f = S("punch")
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
golem.key(f, head=(-6, 0, 0))
snap(steve, f, loc=SB, yaw=0)
sneak_pose(f)
walk_path(steve, f + 1, f + 19, [SB, V((0.4, 1.35, 0)), V((-1.35, 0.95, 0)), SP], period=16, amp=16, bob=0.0, lean=26, head=(-22, 0, 0))
root(steve, f + 20, yaw=90)
rest(steve, f + 21)
for fp in (f + 24, f + 31):
    steve.key(fp - 3, arm_r=(-20, 0, 0)); steve.key(fp, arm_r=(-88, 0, 0)); steve.key(fp + 3, arm_r=(-25, 0, 0))
    flash(GOL.hurt, fp, hold=1, amt=0.2)
    EVENTS.append((fp, "punch", None))
steve.key(E("punch"), arm_r=(0, 0, 0), head=(-8, 0, 0))
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(10, 0, 0))
shot("punch", (-0.3, -3.6, 1.25), (-0.6, 0.2, 1.15), lens0=24)

# ---------------- fling: CU golem: slow head turn, both arms swing up: Steve flung skyward (whip pan up)
f = S("fling")
snap(golem, f, loc=GC, yaw=0); rest(golem, f)
snap(steve, f, loc=SP, yaw=90); rest(steve, f)
golem.key(f + 2, head=(0, 0, 0)); golem.key(f + 10, head=(6, 0, -60))
root(golem, f + 10, yaw=0); root(golem, f + 18, yaw=-90)
golem.key(f + 18, head=(4, 0, 0))
HITS = f + 24
golem_swing(HITS)
EVENTS.append((HITS, "golem_attack", None))
steve.key(HITS - 6, head=(-20, 0, 0))
fling_water(steve, HITS, SP, V((-12.0, 2.5, -2.0)), 8.0, 30, spin=360, hurt=STEVE_HURT, swim_z=-3.5)
shake(HITS, 4, 0.08)
ck(f, (-0.7, -4.2, 1.4), (-0.7, 0.0, 1.4), 24)
ck(HITS, (-0.7, -4.2, 1.4), (-0.72, 0.0, 1.45), 24, "BEZIER")
ck(E("fling"), (-0.7, -4.2, 1.5), (-5.0, 1.0, 6.4), 24, "BEZIER")

# ---------------- splS: wide: Steve splashes far out, surfaces soaked, swims for the stands
swim(steve, HITS + 36, E("splS"), V((-12.0, 2.5, 0)), V((-11.6, 3.8, 0)), swim_z=-3.5)
shot("splS", (-6.5, -6.5, 2.0), (-11.5, 3.0, -1.0), lens0=24)

# ---------------- boom2 SECTION wide: boom 2 (5 s after boom 1); golem sags; the warden is STILL locked on him
f = S("boom2")
HIT2 = f + 9
snap(golem, f, loc=GC, yaw=-90)
golem.key(f, head=(4, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
warden.key(f, head=(-30, 0, 0))
warden_charge(HIT2, look=(-40, 0, 0))
sonic_boom(HIT2, (0.0, -1.7, -9.3), (0.0, -1.7, 1.6), n=10, span=6)
flash(GOL.hurt, HIT2)
EVENTS.append((HIT2, "golem_damage", None))
shake(HIT2, 4, 0.08)
SAG = dict(body=(13, 0, 0), head=(18, 0, 0), leg_r=(14, 0, 0), leg_l=(-10, 0, 0), arm_r=(6, 0, 0), arm_l=(6, 0, 0))
golem.key(HIT2 + 2, body=(-6, 0, 0), head=(-8, 0, 0))
golem.key(HIT2 + 10, **SAG)
root(golem, HIT2 + 2, loc=GC); root(golem, HIT2 + 10, loc=GC - V((0, 0, 0.03)))
# the warden does not calm down: head stays up at the golem, tendrils flick, chest racing (next boom coming)
warden.key(HIT2 + 14, head=(-34, 0, 0), body=(-4, 0, 0)); warden.key(E("boom2"), head=(-36, 0, 2), body=(-6, 0, 0))
tendril_twitch(HIT2 + 14, 40)
GLOW_OVERRIDE += [(HIT2 + 16, 2.0), (HIT2 + 19, 10.0), (HIT2 + 24, 2.0), (HIT2 + 27, 10.0)]
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(10, 0, -30))
shot("boom2", (0.3, -11.5, -4.2), (0.0, 0.0, -4.2), lens0=22)

# ---------------- bye: slow push-in: he looks at the baby, rests his hand on its head, straightens (goodbye)
f = S("bye")
TOP = V((BS.x, BS.y, 1.46))
cth = (1.94 - TOP.z) / L_ARM; th = math.degrees(math.acos(cth)); dfw = L_ARM * math.sin(R(th))
local = V((0.69, -dfw)); wv = V((TOP.x, TOP.y))
YAW29 = math.degrees(math.atan2(wv.y, wv.x) - math.atan2(local.y, local.x))
snap(golem, f, loc=GC - V((0, 0, 0.03)), yaw=-90); golem.key(f, **SAG)
snap(baby, f, loc=BS, yaw=0); rest(baby, f); baby.key(f, head=(10, 0, 0))
golem.key(f + 7, head=(18, 0, 50))
root(golem, f + 8, yaw=-90); root(golem, f + 17, yaw=YAW29, loc=GC)
golem.key(f + 17, head=(26, 0, 0), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
golem.key(f + 8, arm_l=(6, 0, 0)); golem.key(f + 15, arm_l=(-(th + 28), 0, 0))
golem.key(f + 22, arm_l=(-(th + 28), 0, 0))
golem.key(f + 29, arm_l=(-th, 0, 0))
golem.key(f + 37, arm_l=(-th, 0, 0))
baby.key(f + 22, head=(-30, 0, 0)); baby.key(f + 28, head=(-22, 0, 0))
golem.key(f + 39, head=(-8, 0, 0)); golem.key(f + 41, arm_l=(-(th + 22), 0, 0)); golem.key(E("bye"), arm_l=(-(th + 22), 0, 0))
EVENTS.append((f + 29, "golem_soft", None))
ck(f, (0.15, -3.05, 1.3), (0.95, -0.1, 1.15), 24, "BEZIER")
ck(E("bye"), (0.3, -2.6, 1.28), (0.95, -0.1, 1.15), 24, "BEZIER")

# ---------------- leave SECTION: he walks AWAY from the baby to the far edge; every heavy step on stone sends a particle;
#                  the warden's head follows him, away from the baby, and it starts charging the next boom
f = S("leave")
snap(golem, f, loc=GC, yaw=YAW29); rest(golem, f)
YW = yaw_to(GC, EDGE_W)
root(golem, f + 2, yaw=YAW29); root(golem, f + 7, yaw=YW)
walk(golem, f + 7, f + 43, GC, EDGE_W, yaw=YW, period=18, amp=22, bob=0.02, lean=0, head=(4, 0, 0), ramp=False)
for k, fs_ in enumerate((f + 16, f + 25, f + 34, f + 43)):
    EVENTS.append((fs_, "golem_step", None))
    pos = GC.lerp(EDGE_W, (fs_ - f - 7) / 36.0)
    arr = vibration(fs_ + 1, pos + V((0, 0, 0.05)), section=True, dur=14)
    if arr < E("leave") - 2:
        tendril_twitch(arr, 30)
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(-14, 0, 0)); baby.key(f + 14, head=(0, 0, 40)); baby.key(E("leave"), head=(4, 0, 60))
rest(warden, f); warden.key(f, head=(-36, 0, 2), body=(-6, 0, 0))
warden.key(f + 20, head=(-34, 0, -12), body=(-8, 0, 0)); warden.key(E("leave"), head=(-30, 0, -26), body=(-14, 0, 0), arm_r=(16, 0, -16), arm_l=(16, 0, 16))
GLOW_OVERRIDE += [(f + 4, 2.0), (f + 8, 9.0), (f + 14, 2.0), (f + 19, 9.0), (f + 26, 3.0), (f + 32, 11.0), (E("leave"), 13.0)]
EVENTS.append((f + 30, "charge_start", None))
shot("leave", (-1.1, -12.0, -4.2), (-1.4, 0.0, -4.2), lens0=22)

# ---------------- drop SECTION: he steps off into the silent water and sinks; mid-charge, the warden loses him:
#                  head searching, tendrils twitching, chest dimming. No more particles.
f = S("drop")
snap(golem, f, loc=EDGE_W, yaw=YW); rest(golem, f)
FALLW = f + 6
golem.key(f + 2, leg_r=(-26, 0, 0), leg_l=(0, 0, 0))
for k, (dx, dz, pitch) in enumerate(((0.0, 0.0, 0), (-0.8, -0.15, 10), (-1.3, -0.8, 16), (-1.6, -2.0, 18), (-1.75, -3.2, 14))):
    root(golem, FALLW + k * 2, loc=EDGE_W + V((dx, 0.0, dz)), pitch=pitch)
golem.key(FALLW + 2, leg_r=(-30, 0, 0), leg_l=(10, 0, 0), arm_r=(-30, 0, 0), arm_l=(-30, 0, 0))
splash(FALLW + 5, EDGE_W + V((-1.6, 0.0, 0)), big=1.5)
root(golem, FALLW + 30, loc=EDGE_W + V((-2.0, 0.0, -7.6)), pitch=6)
golem.key(FALLW + 30, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
hide(golem, FALLW + 30, True)
EVENTS.append((FALLW + 7, "underwater", None))
warden.key(f, head=(-30, 0, -26), body=(-14, 0, 0), arm_r=(16, 0, -16), arm_l=(16, 0, 16))
warden.key(FALLW + 6, head=(-30, 0, -30), body=(-14, 0, 0), arm_r=(16, 0, -16), arm_l=(16, 0, 16))
warden.key(FALLW + 13, head=(-20, 0, -8), body=(-2, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
warden.key(FALLW + 21, head=(-22, 0, 22)); warden.key(FALLW + 29, head=(-18, 0, -14)); warden.key(E("drop"), head=(-10, 0, 0))
tendril_twitch(FALLW + 14, 30); tendril_twitch(FALLW + 27, 22)
GLOW_OVERRIDE += [(f + 1, 13.0), (FALLW + 7, 13.0), (FALLW + 12, 4.0), (FALLW + 18, 1.5), (FALLW + 26, 3.0), (FALLW + 32, 1.0)]
EVENTS.append((FALLW + 14, "sniff", None))
snap(baby, f, loc=BS, yaw=0); baby.key(f, head=(4, 0, 60)); baby.key(FALLW + 8, head=(20, 0, 64)); baby.key(E("drop"), head=(22, 0, 60))
shot("drop", (-2.6, -11.6, -4.4), (-2.9, 0.0, -4.6), lens0=22)

# ---------------- alone: CU baby alone on the grey circle; a single pixel tear
f = S("alone")
snap(baby, f, loc=BS, yaw=0); rest(baby, f); baby.key(f, head=(20, 0, -6)); baby.key(f + 20, head=(14, 0, 0))
HEAD = baby["head"]
o = cube("TearCube", (0.8 * P, 0.5 * P, 1.0 * P), TEAR_MAT, (0, 0, 0)); o.parent = HEAD
o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f + 9)
for k, z in enumerate((5.0, 4.0, 2.6, 1.2, 0.2)):
    o.location = (-2.6 * P, -4.2 * P, z * P); o.scale = (1, 1, 1)
    o.keyframe_insert("location", frame=f + 10 + k * 6); o.keyframe_insert("scale", frame=f + 10 + k * 6)
o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f + 36)
ck(f, BS + V((0, -1.8, 0.98)), BS + V((0, 0, 0.88)), 24, "BEZIER")
ck(E("alone"), BS + V((0, -1.35, 0.97)), BS + V((0, 0, 0.9)), 24, "BEZIER")

# ---------------- lev3 (prize framing): Alex pulls the lever and points at the diamonds - the last one standing won them
f = S("lev3")
snap(alex, f, loc=AL, yaw=-90); rest(alex, f)
alex.key(f + 1, arm_r=(-84, 0, 6), body=(4, 0, 0)); alex.key(f + 4, arm_r=(-72, 0, 6))
lever_pull(f + 4)
EVENTS.append((f + 4, "lever", "close"))
alex.key(f + 9, arm_r=(0, 0, 0), body=(0, 0, 0))
alex.key(f + 12, arm_l=(0, 0, 0), head=(0, 0, 0)); alex.key(f + 18, arm_l=(-30, -75, 0), head=(4, 0, 36))
alex.key(E("lev3"), arm_l=(-30, -75, 0), head=(4, 0, 36))
shot("lev3", CAM_PRIZE[0], CAM_PRIZE[1], lens0=26)

# ---------------- bridge: behind the baby: the floor flips white under him and a wool bridge rises toward the prize
f = S("bridge")
flip(f + 2, False, stagger=2)
EVENTS.append((f + 2, "flip", None))
BR0 = f + 6
for (i, ob, h) in BRIDGE:
    hide(ob, f, False)
    fs_ = BR0 + int((i - 5) * 1.2)
    okey(ob, f, loc=(0, 0, -h - 0.05)); okey(ob, fs_, loc=(0, 0, -h - 0.05)); okey(ob, fs_ + 6, loc=(0, 0, 0))
EVENTS.append((BR0, "bridge", None))
snap(baby, f, loc=BS, yaw=0); rest(baby, f); baby.key(f, head=(16, 0, 0))
baby.key(f + 4, head=(16, 0, 0)); baby.key(f + 8, head=(-6, 0, 50))
root(baby, f + 10, yaw=0); root(baby, f + 16, yaw=90)
baby.key(f + 16, head=(-8, 0, 0))
RUN0 = f + 21
BR_ON = V((4.3, 0.0, 0.0))
walk(baby, RUN0, E("bridge"), BS, BR_ON, yaw=90, period=6, amp=50, bob=0.06, arms=False, lean=10, ramp=False)
EVENTS.append((RUN0, "baby_run", 15))
shot("bridge", (0.0, -1.0, 1.85), (7.0, 0.25, -0.9), (0.12, -0.97, 1.82), (7.0, 0.25, -0.9), lens0=26)

# ---------------- run: tracking alongside the baby across the bridge (he stays big in frame); the stands watch behind
f = S("run")
def bz(x, y):
    return 0.0 if math.hypot(x, y) <= 4.55 else -1.0
RA, RB = V((5.1, 0.0, -1.0)), V((14.8, 0.0, -1.0))
snap(baby, f, loc=RA, yaw=90)
walk(baby, f, E("run"), RA, RB, yaw=90, period=6, amp=50, bob=0.06, arms=False, lean=10, zf=bz, ramp=False)
EVENTS.append((f, "baby_run", 48))
for k in range(0, 49, 6):
    ff = min(f + k, E("run")); t = (ff - f) / (E("run") - f)
    bx = RA.x + (RB.x - RA.x) * t
    ck(ff, (bx - 0.7, -2.35, 0.35), (bx + 0.45, 0.0, -0.65), 24)
for v_, p in ((vA, ST_A), (vB, ST_B), (vC, ST_C)):
    snap(v_, f, loc=p, yaw=0); rest(v_, f)
snap(steve, f, loc=ST_S, yaw=0); rest(steve, f)

# ---------------- choice: at the bridge end, the diamonds right in front of him... he looks... then turns and runs past to the water
f = S("choice")
CH0, CH1 = V((15.5, 0.0, -1.0)), V((16.85, 0.0, -1.0))
snap(baby, f, loc=CH0, yaw=90)
walk(baby, f, f + 8, CH0, CH1, yaw=90, period=8, amp=40, bob=0.05, arms=False, lean=6, ramp=False)
rest(baby, f + 9); baby.key(f + 9, head=(6, 0, 0))
baby.key(f + 13, head=(14, 0, 8)); baby.key(f + 23, head=(14, 0, 10))
baby.key(f + 27, head=(4, 0, -55))
CH2 = V((16.8, -2.6, -1.0))
YS = yaw_to(CH1, CH2)
root(baby, f + 28, yaw=90); root(baby, f + 32, yaw=YS)
walk(baby, f + 32, E("choice"), CH1, CH2, yaw=YS, period=6, amp=50, bob=0.06, arms=False, lean=10, ramp=False, head=(0, 0, 0))
EVENTS.append((f + 32, "baby_run", 13))
snap(alex, f, loc=AL, yaw=-90); alex.key(f, arm_l=(-30, -75, 0), head=(4, 0, 36), arm_r=(0, 0, 0), body=(0, 0, 0))
alex.key(f + 28, arm_l=(-30, -75, 0), head=(4, 0, 36)); alex.key(f + 36, arm_l=(0, 0, 0), head=(6, 0, 10))
shot("choice", (15.55, -1.95, -0.3), (17.45, 0.45, -0.5), lens0=24)

# ---------------- edge: over the baby's shoulder: he leans over the edge, staring into still, dark water. Nothing.
f = S("edge")
snap(baby, f, loc=B_END, yaw=-90, pitch=0); rest(baby, f)
root(baby, f + 6, pitch=14); baby.key(f, head=(10, 0, 0)); baby.key(f + 8, head=(26, 0, 0)); baby.key(E("edge"), head=(30, 0, 6))
CAM_EDGE = ((18.2, -5.6, 0.3), (14.86, -2.59, -1.4))
shot("edge", CAM_EDGE[0], CAM_EDGE[1], V(CAM_EDGE[0]) + V((-0.12, 0.1, 0)), CAM_EDGE[1], lens0=24)

# ---------------- emerge: same framing: ripples, the golem's head breaks the surface; he walks up the slope toward him
f = S("emerge")
snap(baby, f, loc=B_END, yaw=-90, pitch=14); baby.key(f, head=(30, 0, 6))
# golem position for the poppy: right hand (-Y side, facing +X) at the baby's crossed arms; solve x on the stepped floor
HANDP = V((B_END.x - 0.55, B_END.y, B_END.z + 0.5))
GYP = HANDP.y + 0.69
best = None
for q in range(0, 160):
    gx = 13.6 + q * 0.016
    gz = gstep(gx, GYP)
    dz = HANDP.z - (gz + 1.94); dx = HANDP.x - gx
    err = abs(math.hypot(dx, dz) - L_ARM)
    if dx > 0.2 and (best is None or err < best[0]):
        best = (err, gx, gz, math.degrees(math.atan2(dx, -dz)))
_, GPX, GPZ, THP = best
GP = V((GPX, GYP, GPZ))
UP0 = V((12.0, GYP - 0.1, 0))
hide(golem, f, False)
snap(golem, f, loc=V((UP0.x, UP0.y, gstep_wide(UP0.x, UP0.y))), yaw=90); rest(golem, f)
GOL.crack("high", f)
golem.key(f, arm_r=(14, 0, 3), arm_l=(14, 0, -3))
walk(golem, f + 2, E("emerge"), UP0, GP, yaw=90, period=20, amp=20, bob=0.02, lean=0, zf=gstep_wide, head=(-6, 0, 0), ramp=False, arms=False)
golem.key(E("emerge"), arm_r=(14, 0, 3), arm_l=(14, 0, -3))
ripple(f + 4, (UP0.x + 0.5, UP0.y), n=3, big=1.2)
drips(f + 12, E("poppy"), golem, every=3, spread=0.5, top=2.6)
root(baby, f + 12, pitch=14); root(baby, f + 18, pitch=2)
baby.key(f + 12, head=(30, 0, 6)); baby.key(f + 18, head=(4, 0, 0))
for ff in range(f + 10, E("emerge"), 10):
    EVENTS.append((ff, "golem_step_water", None))
EVENTS.append((f + 4, "emerge", None))
shot("emerge", V(CAM_EDGE[0]) + V((-0.12, 0.1, 0)), CAM_EDGE[1], lens0=24)

# ---------------- poppy: side two-shot: golem waist-deep reaches UP with a poppy; the baby takes it; the stands cheer
f = S("poppy")
snap(baby, f, loc=B_END, yaw=-90); rest(baby, f); baby.key(f, head=(14, 0, 0))
snap(golem, f, loc=GP, yaw=90); rest(golem, f)
golem.key(f, head=(-10, 0, 0))
golem.key(f + 4, arm_r=(0, 0, 0))
golem.key(f + 12, arm_r=(-THP, 0, 0), head=(-14, 0, 0))
POPPY_G.parent = golem["arm_r"]; POPPY_G.location = V((0, -1.5, -29.5)) * P; POPPY_G.rotation_mode = "ZYX"; POPPY_G.rotation_euler = (R(THP), 0, R(90))
hide(POPPY_G, f + 9, False); hide(POPPY_G, f + 34, True)
EVENTS.append((f + 9, "poppy", None))
root(baby, f + 24, pitch=0); root(baby, f + 30, pitch=12); root(baby, f + 38, pitch=0)
baby.key(f + 30, head=(20, 0, 0)); baby.key(f + 40, head=(-6, 0, 0))
POPPY_B.parent = baby["arms"]; POPPY_B.location = V((0, -3.4, -3.0)) * P; POPPY_B.rotation_euler = (R(43), 0, 0); POPPY_B.scale = (1.25, 1.25, 1.25)
hide(POPPY_B, f + 34, False)
EVENTS.append((f + 34, "take", None))
golem.key(f + 40, arm_r=(-THP, 0, 0)); golem.key(f + 50, arm_r=(0, 0, 0), head=(-12, 0, 0))
root(baby, f + 42, yaw=-90); root(baby, f + 50, yaw=-30)
for v_, p in ((vA, ST_A), (vB, ST_B), (vC, ST_C)):
    snap(v_, f, loc=p, yaw=0); rest(v_, f)
    for k in range(4):
        fh = f + 36 + k * 6 + (hash(v_.name) % 3)
        root(v_, fh, loc=p); root(v_, fh + 3, loc=p + V((0, 0, 0.35))); root(v_, fh + 6, loc=p)
snap(steve, f, loc=ST_S, yaw=0); rest(steve, f); steve.key(f, head=(14, 0, 0))
EVENTS.append((f + 36, "celebrate", None))
shot("poppy", (16.0, -7.0, 0.45), (16.15, -3.2, -0.75), lens0=24)

# ---------------- final: rock-steady close-up (= hook framing): baby on white wool with the poppy, calm;
#                  the golem's cracked arm rests behind him
f = S("final")
snap(baby, f, loc=B_END, yaw=0); rest(baby, f); baby.key(f, head=(-4, 0, 0)); baby.key(f + 60, head=(-6, 0, 6)); baby.key(TOTAL - 1, head=(-6, 0, 6))
BACK = V((B_END.x, B_END.y + 0.42, B_END.z + 0.55))
GYF = BACK.y - 0.69
best = None
for q in range(0, 160):
    gx = 13.6 + q * 0.016
    gz = gstep(gx, GYF)
    dz = BACK.z - (gz + 1.94); dx = BACK.x - gx
    err = abs(math.hypot(dx, dz) - L_ARM)
    if dx > 0.2 and (best is None or err < best[0]):
        best = (err, gx, gz, math.degrees(math.atan2(dx, -dz)))
_, GFX, GFZ, THF = best
snap(golem, f, loc=V((GFX, GYF, GFZ)), yaw=90); rest(golem, f, arm_l=(-THF, 0, 0), head=(4, 0, 0))
golem.key(TOTAL - 1, arm_l=(-THF, 0, 0), head=(4, 0, 0))
ck(f, B_END + CAM_CU, B_END + LOOK_CU, 24); ck(TOTAL - 1, B_END + CAM_CU, B_END + LOOK_CU, 24)

# Alex idles at the booth between her beats
for ff in (S("flip1"), S("relief") - 2, S("lev3") - 2):
    rest(alex, ff)

# ================================================================== warden heartbeat (anger curve)
HB = [(S("gsec") + 25, 48), (S("a2"), 40), (S("a3"), 30), (S("boomA"), 22), (S("relief"), 20), (S("gwalk"), 34),
      (S("roar"), 24), (S("bye"), 14), (S("leave"), 16), (S("drop") + 18, 12), (S("alone"), 26), (S("edge"), 34), (10 ** 9, 44)]
def period_at(f):
    for until, p in HB:
        if f < until:
            return p
    return 44
f = 0
GLOW.default_value = 0.8; GLOW.keyframe_insert("default_value", frame=0)
over = sorted(GLOW_OVERRIDE)
def near_override(f, w=8):
    return any(abs(f - fo) < w for fo, _ in over)
while f < TOTAL:
    p = period_at(f)
    if not near_override(f):
        for ff, v in ((f, 0.8), (f + 3, 4.5 if p > 20 else 6.0), (f + max(6, p // 2), 0.8)):
            if not near_override(ff, 3):
                GLOW.default_value = v; GLOW.keyframe_insert("default_value", frame=ff)
        EVENTS.append((f + 1, "heartbeat", p))
    f += p
for ff, v in over:
    GLOW.default_value = v; GLOW.keyframe_insert("default_value", frame=ff)

# meta for the sound sheet
EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "section": SECTION}))


# ================================================================== section visibility
def vis_ranges(obs, ranges, visible_inside):
    for o in obs:
        o.hide_render = visible_inside; o.keyframe_insert("hide_render", frame=0)
        for a, b in ranges:
            o.hide_render = not visible_inside; o.keyframe_insert("hide_render", frame=a)
            o.hide_render = visible_inside; o.keyframe_insert("hide_render", frame=b + 1)
vis_ranges([world_near] + NEAR_TILES, SECTION, visible_inside=False)
vis_ranges([world_cap], SECTION, visible_inside=True)

# ================================================================== followers (drips riding a moving rig)
sc.frame_set(0)
for (f, rig, o, off) in FOLLOW:
    sc.frame_set(f)
    m = rig.root.matrix_world
    start = m @ off
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f - 1)
    for k in range(0, 13, 2):
        o.location = start + V((0, 0, -4.9 * (k / 30) ** 2 * 3)); o.scale = (1, 1, 1)
        o.keyframe_insert("location", frame=f + k); o.keyframe_insert("scale", frame=f + k)
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f + 13)
sc.frame_set(0)

for o in SPRITES:
    c_ = o.constraints.new("TRACK_TO"); c_.target = cam; c_.track_axis = "TRACK_NEGATIVE_Y"; c_.up_axis = "UP_Z"

# ================================================================== post: holds at cuts, interpolation, shakes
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
        for f, v in adds:
            fc.keyframe_points.insert(f, v, options={"FAST"})
        fc.update()
mc.ease_all()
CONST_TAGS = ("TileMix", "Crackl", "Crackm", "Crackh", "energy")
for a in bpy.data.actions:
    for fc in a.fcurves:
        if fc.data_path == "hide_render" or any(t in fc.data_path for t in CONST_TAGS):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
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
        if ob.name.startswith(("Vib", "Boom")) and fc.data_path == "location":
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
CUT_SET = set(CUTS[1:-1])
for a in bpy.data.actions:
    if cam.animation_data and a == cam.animation_data.action:
        continue
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) + 1 in CUT_SET and abs(k.co.x - round(k.co.x)) < 1e-3:
                k.interpolation = "CONSTANT"
for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        f = int(round(k.co.x))
        if f + 1 in CUTS:
            k.interpolation = "CONSTANT"
        elif SHOTS["interp"].get(f) == "BEZIER":
            k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        else:
            k.interpolation = "LINEAR"
    if fc.data_path == "location":
        for (fs, fe, st) in SHAKES:
            n = fc.modifiers.new("NOISE"); n.scale = 1.5; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 0, 1
if cam.data.animation_data and cam.data.animation_data.action:
    for fc in cam.data.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT" if int(round(k.co.x)) + 1 in CUTS else "LINEAR"

os.makedirs("frames", exist_ok=True)
if START == 0:
    print("EVENTS_JSON " + json.dumps(sorted(EVENTS, key=lambda e: e[0])))
    print("NUMBERS", "THP", THP, "GP", tuple(GP), "THF", THF, "GF", (GFX, GYF, GFZ), "YAW29", YAW29, "TOTAL", TOTAL, "CUTS", CUTS)

# ================================================================== clip audit (PREVIEW=3)
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = [golem, baby, vA, vB, vC, steve, alex, warden]
    groups = {r.name: [p[0] for p in r.parts.values()] for r in rigs}
    def tree(ob, shrink):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons]), vs
    def solid_tree(ob):
        me = ob.data; mw = ob.matrix_world
        wi = [i for i, m in enumerate(me.materials) if m and m.name.startswith("Water")]
        vs = [mw @ v.co for v in me.vertices]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons if p.material_index not in wi])
    wt = [solid_tree(world_far), solid_tree(world_near)]
    hits = {}
    for f in range(START, END + 1, int(os.getenv("STEP") or 1)):
        sc.frame_set(f)
        T = {}
        for gname, obs in groups.items():
            vv = [o for o in obs if not o.hide_render]
            T[gname] = [tree(o, 0.94) for o in vv]
        tl = [tree(o, 0.999)[0] for obs in TILE_OBS for o in obs]
        names = list(T)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                for ta, _ in T[names[i]]:
                    if any(ta.overlap(tb) for tb, _ in T[names[j]]):
                        hits.setdefault((names[i], names[j]), set()).add(f); break
        for gname, lst in T.items():
            for o, (t_, vs) in zip([o for o in groups[gname] if not o.hide_render], lst):
                if o.name.endswith(("leg_r", "leg_l")):
                    continue
                if any(t_.overlap(w) for w in wt) or any(t_.overlap(w) for w in tl):
                    hits.setdefault((gname, "WORLD:" + o.name.split("_", 1)[-1]), set()).add(f); break
    def ranges(fs):
        fs = sorted(fs); out = []; a = b = fs[0]
        for x in fs[1:]:
            if x <= b + 3: b = x
            else: out.append((a, b)); a = b = x
        out.append((a, b))
        return ",".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)
    print("AUDIT_BEGIN", START, END)
    for (a_, b_), fs in sorted(hits.items(), key=lambda kv: min(kv[1])):
        print(f"AUDIT {a_} x {b_}: {ranges(fs)}")
    print("AUDIT_END")

# ================================================================== render
mc.setup_render(preview=False, samples=32)
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
if PREVIEW:
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
    sc.cycles.samples = 8
    sc.cycles.max_bounces = 2
sc.cycles.transparent_max_bounces = 10
sc.render.use_persistent_data = True
sc.render.use_motion_blur = False
sc.render.filepath = os.path.abspath("frames/f_")
if MODE == "3":
    audit()
    sys.exit(0)
if MODE == "2":
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "silent_frames.json")))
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
