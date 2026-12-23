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
TOTAL = 1479
START, END = (int(argv[0]) - 1, int(argv[1]) - 1) if len(argv) >= 2 else (0, TOTAL - 1)
MODE = os.getenv("PREVIEW") or "0"
PREVIEW = MODE in ("1", "2")
random.seed(11)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 0, TOTAL - 1
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

CUTS = [0, 36, 66, 126, 156, 195, 231, 267, 312, 348, 378, 414, 444, 474, 504, 546, 582, 618, 654, 690, 732, 762, 792,
        822, 858, 894, 930, 966, 1002, 1056, 1098, 1140, 1200, 1242, 1284, 1344, 1479]
def S(n):
    return CUTS[n - 1]
SECTION = [(107, 125), (231, 347), (690, 731), (792, 821), (966, 1001)]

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
    return min(-2.0, -10.0 + 8.0 * (r - 9.0) / 6.0)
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
# Alex's booth: counter, posts, back wall, roof; diamond pile beside it
for j in (4, 5, 6):
    W[(18, j, -1)] = "white_wool"
for c in ((18, 2, -1), (19, 2, -1), (18, 1, -1), (19, 1, -1)):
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
def vibration(f, src, section=False, big=False, dur=18, wy=-0.6):
    """the blue vibration particle: lifts off the source, then dives in a straight line to the warden's tendrils."""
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
    f0, f1 = CUTS[n - 1], CUTS[n]
    ck(f0, a, la, lens0, interp); ck(f1 - 1, b or a, lb or la, lens1 or lens0, interp)
SHAKES = []
def shake(f, n=4, amt=0.06):
    SHAKES.append((f, f + n, amt))

# ================================================================== props
# lever on the booth counter (cobblestone plate + stick handle that tilts +-40 deg)
LEVER_POS = V((18.28, 5.28, 0.0))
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

# ================================================================== positions
G0 = V((0.6, 1.7, 0))
BB0 = V((1.2, 1.25, 0))
BB = V((1.7, 0.4, 0))
BS = V((1.7, -0.05, 0))
A0, A1, A2, A3 = V((-2.5, -0.6, 0)), V((-2.2, -0.6, 0)), V((-2.0, -0.45, 0)), V((-2.25, -0.3, 0))
B0, B1 = V((-2.0, 2.4, 0)), V((-2.25, 2.6, 0))
C0, C1 = V((3.0, -0.4, 0)), V((3.0, -0.1, 0))
S0 = V((-0.6, 3.4, 0))
S11 = V((-0.8, 2.55, 0))
SB = V((2.25, 1.26, 0))
SP = V((-1.55, 0.15, 0))
GC = V((0, 0, 0))
AL = V((18.95, 5.0, -1))
B_END = V((16.75, -3.45, -1.0))
ST_A, ST_B, ST_C, ST_S = stand_pos(9.6, 0), stand_pos(10.6, 1), stand_pos(11.7, 0), stand_pos(12.4, 2)
def face_centre(p):
    return 0.0
CAM_CU = V((0, -1.6, 0.95)); LOOK_CU = V((0, 0, 0.82))      # shots 1 / 18 / 36: the same close-up, relative to the baby

# ================================================================== STORY
for r_ in (golem, baby, vA, vB, vC, steve, alex, warden):
    rest(r_, 0)
baby.key(0, arms=(-43, 0, 0))
WARDEN_AT = V((0, -0.6, -11.0))
root(warden, 0, loc=WARDEN_AT, yaw=0)
root(alex, 0, loc=AL, yaw=-90)
hide(POPPY_G, 0, True); hide(POPPY_B, 0, True)
for (i, o, h) in BRIDGE:
    hide(o, 0, True)

def idle_heads(rigs, f0, f1, amp=14, seed=0):
    rnd = random.Random(seed)
    for r_ in rigs:
        ph = rnd.random() * 6
        for f in range(f0, f1, 12):
            r_.key(f, head=(rnd.uniform(-4, 6), 0, math.sin(f * 0.07 + ph) * amp))

# ---------------- S1 (0-35) / S18 (618-653): the stumble (hook = flash-forward of S18)
def stumble_beat(o, tag):
    # Steve right behind, still crouched from the shove; the golem at G0; the baby lurches one step forward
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
    # eyes dart: looks left, right, then down at his feet as the particle sinks
    baby.key(o + 12, head=(0, 0, 0)); baby.key(o + 15, head=(-4, 0, 30)); baby.key(o + 19, head=(-4, 0, 30))
    baby.key(o + 22, head=(-4, 0, -30)); baby.key(o + 26, head=(-4, 0, -30)); baby.key(o + 30, head=(24, 0, 0)); baby.key(o + 35, head=(26, 0, 4))
stumble_beat(S(1), "hook")
tiles_state(0, True)
ck(S(1), BS + CAM_CU, BS + LOOK_CU, 24); ck(S(2) - 1, BS + CAM_CU, BS + LOOK_CU, 24)

# ---------------- S2 (36-65) the warden below: tendrils flare, chest glows once
tiles_state(S(2), False)
rest(warden, S(2))
tendril_twitch(S(2) + 6, 40)
warden.key(S(2) + 4, head=(0, 0, 0)); warden.key(S(2) + 12, head=(-10, 0, 6)); warden.key(S(2) + 29, head=(-8, 0, 4))
GLOW_OVERRIDE += [(S(2) + 7, 1.0), (S(2) + 12, 8.0), (S(2) + 22, 1.0)]
shot(2, (2.2, -2.3, -10.4), (0.0, -0.6, -9.0), lens0=16)

# ---------------- S3 (66-125) the arena: high wide, crane down and through the floor (SECTION)
f3 = S(3)
snap(golem, f3, loc=G0, yaw=0); rest(golem, f3)
snap(baby, f3, loc=BB0, yaw=-10); rest(baby, f3)
snap(steve, f3, loc=S0, yaw=0); rest(steve, f3)
for v_, p in ((vA, A0), (vB, B0), (vC, C0)):
    snap(v_, f3, loc=p, yaw=0); rest(v_, f3)
snap(alex, f3, loc=AL, yaw=-90); rest(alex, f3)
idle_heads([vA, vB, vC, steve, alex], f3, S(5) + 6, seed=3)
baby.key(f3, head=(0, 0, -20)); baby.key(f3 + 30, head=(-6, 0, 10))
ck(f3, (8.0, -21.0, 12.5), (3.0, 3.0, -1.0), 20, "BEZIER")
ck(104, (2.0, -14.4, 1.0), (0.8, 0.0, -2.2), 21, "BEZIER")
ck(108, (1.0, -12.4, -1.4), (0.4, 0.0, -3.6), 22, "BEZIER")
ck(S(4) - 1, (0.0, -10.6, -4.4), (0.0, 0.0, -4.4), 22, "BEZIER")

# ---------------- S4 (126-155) Alex pulls the lever, diamonds in frame
f4 = S(4)
snap(alex, f4, loc=AL, yaw=-90); rest(alex, f4)
alex.key(f4 + 4, head=(8, 0, 0), arm_r=(0, 0, 0))
alex.key(f4 + 10, arm_r=(-82, 0, 8), head=(14, 0, 0), body=(6, 0, 0))
alex.key(f4 + 13, arm_r=(-70, 0, 8))
lever_pull(f4 + 13)
EVENTS.append((f4 + 13, "lever", None))
alex.key(f4 + 20, arm_r=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
alex.key(f4 + 26, head=(-4, 0, 0))
shot(4, (16.0, -0.5, 1.0), (18.7, 4.3, 0.3), lens0=30)

# ---------------- S5 (156-194) tiles flip white -> grey; everyone freezes
f5 = S(5)
flip(f5 + 6, True)
EVENTS.append((f5 + 6, "flip", None))
for r_ in (vA, vB, vC, steve, baby):
    r_.key(f5 + 18, head=(0, 0, 0))
    r_.key(f5 + 22, head=(0, 0, 0))
golem.key(f5 + 18, head=(0, 0, 0)); golem.key(f5 + 24, head=(12, 0, 0))
shot(5, (0.4, -8.2, 1.5), (0.4, 0.5, 0.4), lens0=20)

# ---------------- S6 (195-230) villager A idly shifts one step -> vibration 1
f6 = S(6)
snap(vA, f6, loc=A0, yaw=0); rest(vA, f6)
vA.key(f6 + 6, head=(0, 0, -20))
root(vA, f6 + 10, yaw=0); root(vA, f6 + 12, yaw=60)
land = villager_step(vA, f6 + 12, A0, A1)
vibration(land + 1, A1 + V((0.05, 0, 0.05)))
EVENTS.append((land, "step_stone", "A1"))
vA.key(land + 6, head=(10, 0, 0)); vA.key(land + 14, head=(22, 0, 0))     # looks down at the floor
shot(6, (-2.3, -3.5, 1.25), (-2.3, -0.5, 1.0), lens0=24)

# ---------------- S7 (231-266) SECTION: A shifts again, vibration 2 dives, warden's heart speeds up
f7 = S(7)
snap(vA, f7, loc=A1, yaw=60); rest(vA, f7)
root(vA, f7 + 4, yaw=60); root(vA, f7 + 7, yaw=0)
land = villager_step(vA, f7 + 7, A1, A2)
arr = vibration(land + 1, A2 + V((0, 0, 0.05)), section=True)
EVENTS.append((land, "step_stone", "A2"))
rest(warden, f7)
tendril_twitch(arr, 40)
warden.key(arr, head=(0, 0, 0)); warden.key(arr + 5, head=(-18, 0, -8))
shot(7, (-1.0, -10.0, -4.3), (-0.6, 0.0, -4.3), lens0=22)

# ---------------- S8 (267-311) SECTION low: third step, vibration 3, the warden roars
f8 = S(8)
snap(vA, f8, loc=A2, yaw=0); rest(vA, f8)
land = villager_step(vA, f8 + 5, A2, A3)
arr = vibration(land + 1, A3 + V((0, 0, 0.05)), section=True)
EVENTS.append((land, "step_stone", "A3"))
warden.key(f8, head=(-18, 0, -8))
tendril_twitch(arr, 45)
warden_roar(arr + 2, n=14, look=(-34, 0, -10))
EVENTS.append((arr + 2, "roar", None))
GLOW_OVERRIDE += [(arr + 2, 2.0), (arr + 7, 11.0), (arr + 16, 9.0)]
shot(8, (0.3, -10.0, -9.5), (-0.3, 0.0, -4.0), lens0=20)

# ---------------- S9 (312-347) SECTION wide: the sonic boom hits A, flung up and out
f9 = S(9)
HIT9 = f9 + 18
snap(vA, f9, loc=A3, yaw=0); rest(vA, f9)
vA.key(f9 + 6, head=(20, 0, 0))
warden_charge(HIT9, look=(-30, 0, -10))
EVENTS.append((HIT9 - 12, "charge", None))
sonic_boom(HIT9, (0.0, -1.7, -9.3), (A3.x, -1.7, 1.2))
shake(HIT9, 4, 0.07)
fling_water(vA, HIT9, A3, V((-9.5, -0.8, -2.0)), 4.5, 20, hurt=VH["VA"])
EVENTS.append((HIT9, "villager_hurt", None))
shot(9, (-2.6, -13.5, -3.0), (-2.8, 0.0, -3.0), lens0=22)

# ---------------- S10 (348-377) wide high: A splashes in, swims off toward the stands
f10 = S(10)
swim(vA, HIT9 + 26, S(11) - 1, V((-9.5, -0.8, 0)), V((-9.0, 2.6, 0)))
shot(10, (-5.0, -8.5, 3.0), (-9.0, 0.8, -2.2), lens0=24)

# ---------------- S11 (378-413) Steve sneaks to the middle: no particles; smug side-eye
f11 = S(11)
snap(steve, f11, loc=S0, yaw=0)
for f in range(f11, f11 + 31, 4):
    sneak_pose(f)
walk(steve, f11 + 2, f11 + 28, S0, S11, yaw=0, period=16, amp=16, bob=0.0, arms=True, lean=26, head=(-22, 0, 0), ramp=False)
steve.key(f11 + 28, arm_r=(0, 0, 0), arm_l=(0, 0, 0))
sneak_pose(f11 + 29); sneak_pose(f11 + 33, hz=32); sneak_pose(f11 + 35, hz=34)
for r_ in (vB, vC, baby):
    r_.key(f11, head=(0, 0, 0))
ck(f11, (-1.6, 0.7, 0.55), (-0.55, 3.1, 0.15), 24, "BEZIER")
ck(f11 + 12, (-1.6, 0.7, 0.55), (-0.55, 2.9, 0.2), 24, "BEZIER")
ck(f11 + 27, (-1.6, 0.7, 0.6), (-0.5, 2.45, 1.3), 24, "BEZIER")
ck(S(12) - 1, (-1.6, 0.7, 0.6), (-0.5, 2.45, 1.32), 24, "BEZIER")

# ---------------- S12 (414-443) low CU golem: his eyes follow Steve, brow lowers
f12 = S(12)
snap(golem, f12, loc=G0, yaw=0); rest(golem, f12)
golem.key(f12 + 4, head=(0, 0, 0)); golem.key(f12 + 12, head=(0, 0, -38)); golem.key(f12 + 18, head=(0, 0, -38))
golem.key(f12 + 23, head=(10, 0, -36)); golem.key(f12 + 29, head=(11, 0, -36))
shot(12, (0.2, -0.1, 0.9), (0.6, 1.7, 2.25), lens0=24)

# ---------------- S13 (444-473) montage: B steps -> particle -> boom from below -> flung; whip pan out
f13 = S(13)
snap(vA, f13, loc=ST_A, yaw=face_centre(ST_A)); rest(vA, f13)
snap(vB, f13, loc=B0, yaw=0); rest(vB, f13)
root(vB, f13 + 1, yaw=0); root(vB, f13 + 3, yaw=-40)
land = villager_step(vB, f13 + 3, B0, B1, dur=7)
arr = vibration(land + 1, B1 + V((0, 0, 0.05)), dur=12)
EVENTS.append((land, "step_stone", "B"))
HIT13 = f13 + 22
sonic_boom(HIT13, B1 + V((0.1, -0.1, -0.6)), B1 + V((0, 0, 1.3)), n=6, span=5)
vB.key(HIT13 - 4, head=(26, 0, 0))
fling_water(vB, HIT13, B1, V((-8.0, 9.0, -2.0)), 5.0, 22, hurt=VH["VB"])
ck(f13, (-1.7, -0.7, 1.3), (-2.05, 2.4, 1.0), 24)
ck(HIT13, (-1.7, -0.7, 1.3), (-2.1, 2.45, 1.05), 24, "BEZIER")
ck(S(14) - 1, (-1.7, -0.7, 1.4), (-5.0, 6.5, 8.0), 24, "BEZIER")

# ---------------- S14 (474-503) whip in: C the same; splash; A and B already wet in the stands
f14 = S(14)
snap(vB, f14, loc=ST_B, yaw=face_centre(ST_B)); rest(vB, f14)
snap(vA, f14, loc=ST_A, yaw=face_centre(ST_A))
drips(f14, S(16), vA, every=6); drips(f14, S(16), vB, every=6)
snap(vC, f14, loc=C0, yaw=0); rest(vC, f14)
land = villager_step(vC, f14 + 2, C0, C1, dur=7)
arr = vibration(land + 1, C1 + V((0, 0, 0.05)), dur=10)
EVENTS.append((land, "step_stone", "C"))
HIT14 = f14 + 17
sonic_boom(HIT14, C1 + V((0.1, -0.1, -0.6)), C1 + V((0, 0, 1.3)), n=6, span=5)
vC.key(HIT14 - 4, head=(26, 0, 0))
fling_water(vC, HIT14, C1, V((9.0, 3.0, -2.0)), 3.0, 11, hurt=VH["VC"])
ck(f14, (9.0, -9.5, 5.5), (12.0, -1.0, 9.0), 20, "BEZIER")
ck(f14 + 5, (9.0, -9.5, 5.5), (3.6, 4.0, 0.4), 20, "BEZIER")
ck(S(15) - 1, (9.0, -9.5, 5.5), (3.6, 4.0, 0.4), 20)

# ---------------- S15 (504-545) warm push-in: lever (far) -> floor flips white; the baby skips and leans on the golem
f15 = S(15)
sun_warm(f15 - 1, False); sun_warm(f15, True); sun_warm(S(16) - 1, True); sun_warm(S(16), False)
snap(alex, f15, loc=AL, yaw=-90); rest(alex, f15)
alex.key(f15 + 1, arm_r=(-82, 0, 8), body=(6, 0, 0)); alex.key(f15 + 4, arm_r=(-70, 0, 8))
lever_pull(f15 + 4)
EVENTS.append((f15 + 4, "lever", None))
alex.key(f15 + 10, arm_r=(0, 0, 0), body=(0, 0, 0))
flip(f15 + 7, False)
EVENTS.append((f15 + 7, "flip", None))
snap(vC, f15, loc=ST_C, yaw=face_centre(ST_C)); rest(vC, f15)
drips(f15, S(16), vC, every=6)
snap(golem, f15, loc=G0, yaw=0); rest(golem, f15)
snap(baby, f15, loc=BB0 + V((0.25, -0.35, 0)), yaw=-10); rest(baby, f15)
for k, (dz, f_) in enumerate(((0.0, 22), (0.22, 25), (0.0, 28), (0.2, 31), (0.0, 34))):
    root(baby, f15 + f_, loc=BB0 + V((0.25 - 0.125 * min(k, 2), -0.35 + 0.175 * min(k, 2), dz)), yaw=-10 + 3 * k)
EVENTS.append((f15 + 22, "baby_happy", None))
root(baby, f15 + 38, loc=BB0 - V((0, 0.1, 0)), yaw=0, pitch=-3)
baby.key(f15 + 34, head=(0, 0, 0)); baby.key(f15 + 40, head=(-14, 0, 0))
golem.key(f15 + 26, head=(0, 0, 0)); golem.key(f15 + 34, head=(28, 0, 22))
golem.key(f15 + 34, arm_l=(0, 0, 0)); golem.key(f15 + 40, arm_l=(-5, 0, 2))
ck(f15, (-2.2, -0.1, 1.5), (1.8, 1.3, 1.25), 18, "BEZIER")
ck(S(16) - 1, (-1.8, 0.05, 1.48), (1.8, 1.3, 1.25), 18, "BEZIER")

# ---------------- S16 (546-581) high wide: lever again, floor back to grey; three left
f16 = S(16)
snap(alex, f16, loc=AL, yaw=-90); rest(alex, f16)
alex.key(f16 + 1, arm_r=(-82, 0, 8)); alex.key(f16 + 4, arm_r=(-70, 0, 8)); alex.key(f16 + 10, arm_r=(0, 0, 0))
lever_pull(f16 + 4)
EVENTS.append((f16 + 4, "lever", None))
flip(f16 + 8, True)
EVENTS.append((f16 + 8, "flip", None))
snap(baby, f16, loc=BB, yaw=0); rest(baby, f16)
snap(golem, f16, loc=G0, yaw=0); rest(golem, f16)
snap(steve, f16, loc=S11, yaw=0); rest(steve, f16)
for r_ in (baby, golem, steve):
    r_.key(f16 + 20, head=(0, 0, 0)); r_.key(f16 + 24, head=(8, 0, 0))
shot(16, (0.6, -6.6, 9.6), (0.6, 0.8, 0.0), lens0=24)

# ---------------- S17 (582-617) Steve sneaks behind the baby and shoves him
f17 = S(17)
snap(steve, f17, loc=S11, yaw=0)
sneak_pose(f17)
path = [S11, V((0.6, 2.75, 0)), V((2.6, 2.3, 0)), SB]
walk_path(steve, f17 + 1, f17 + 21, path, period=16, amp=16, bob=0.0, lean=26, head=(-22, 0, 0))
root(steve, f17 + 22, yaw=0)
sneak_pose(f17 + 22)
steve.key(f17 + 22, arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
SHOVE = f17 + 25
steve.key(SHOVE - 3, arm_r=(10, 0, 0)); steve.key(SHOVE, arm_r=(-85, 0, -15)); steve.key(f17 + 35, arm_r=(-70, 0, -15))
EVENTS.append((SHOVE, "baby_hurt", None))
snap(baby, f17, loc=BB, yaw=0); rest(baby, f17)
baby.key(f17 + 8, head=(8, 0, 0))
root(baby, SHOVE, loc=BB, pitch=0)
root(baby, f17 + 35, loc=BB + V((0, -0.2, 0)), pitch=14)
baby.key(SHOVE, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(8, 0, 0)); baby.key(f17 + 35, leg_r=(-30, 0, 0), leg_l=(20, 0, 0), head=(-10, 0, 0))
snap(golem, f17, loc=G0, yaw=0); rest(golem, f17)
golem.key(f17 + 20, head=(0, 0, 0)); golem.key(f17 + 30, head=(8, 0, 20))
shot(17, (3.6, -1.6, 1.25), (1.6, 0.9, 0.9), lens0=24)

# ---------------- S18 (618-653) the hook, explained
stumble_beat(S(18), "s18")
ck(S(18), BS + CAM_CU, BS + LOOK_CU, 24); ck(S(19) - 1, BS + CAM_CU, BS + LOOK_CU, 24)

# ---------------- S19 (654-689) the golem looks at the baby, at the floor, walks to the exact centre
f19 = S(19)
snap(golem, f19, loc=G0, yaw=0); rest(golem, f19)
golem.key(f19, head=(16, 0, 32)); golem.key(f19 + 8, head=(16, 0, 32)); golem.key(f19 + 14, head=(34, 0, 0))
yw = yaw_to(G0, GC)
root(golem, f19 + 15, yaw=0); root(golem, f19 + 18, yaw=yw)
walk(golem, f19 + 18, f19 + 32, G0, GC, yaw=yw, period=14, amp=20, bob=0.02, lean=0, head=(20, 0, 0), ramp=False)
EVENTS.append((f19 + 25, "golem_step", None)); EVENTS.append((f19 + 32, "golem_step", None))
vibration(f19 + 33, GC + V((0.25, -0.1, 0.05)), dur=14)
root(golem, f19 + 34, yaw=0)
baby.key(f19, head=(26, 0, 4))
snap(baby, f19, loc=BS, yaw=0)
shot(19, (1.5, -2.8, 0.45), (0.35, 0.8, 1.6), lens0=22)

# ---------------- S20 (690-731) SECTION: deliberate stomp -> big vibration; warden's head turns to the centre
f20 = S(20)
snap(golem, f20, loc=GC, yaw=0); rest(golem, f20)
golem.key(f20, head=(14, 0, 0))
ST20 = f20 + 13
stomp(ST20)
EVENTS.append((ST20, "golem_stomp", None))
arr = vibration(ST20 + 1, V((-0.28, -0.1, 0.05)), section=True, big=True)
rest(warden, f20); warden.key(f20, head=(-18, 0, -10))
tendril_twitch(arr, 45)
warden.key(arr, head=(-18, 0, -10)); warden.key(arr + 6, head=(-36, 0, 0))
shot(20, (0.4, -10.0, -4.4), (0.1, 0.0, -4.4), lens0=22)

# ---------------- S21 (732-761) low CU golem foot: third stomp -> particle
f21 = S(21)
snap(golem, f21, loc=GC, yaw=0); rest(golem, f21)
ST21 = f21 + 14
stomp(ST21)
EVENTS.append((ST21, "golem_stomp", None))
vibration(ST21 + 1, V((-0.28, -0.25, 0.05)), big=True, dur=12)
shot(21, (0.75, -1.3, 0.3), (-0.22, 0.0, 0.32), lens0=24)

# ---------------- S22 (762-791) low CU warden: roars upward, at the golem
f22 = S(22)
rest(warden, f22); warden.key(f22, head=(-36, 0, 0))
warden_roar(f22 + 2, n=22, look=(-24, 0, 0), arms=False)
EVENTS.append((f22 + 2, "roar", None))
GLOW_OVERRIDE += [(f22 + 2, 3.0), (f22 + 8, 12.0), (f22 + 26, 10.0)]
shot(22, (2.2, -2.3, -10.5), (0.0, -0.6, -8.8), lens0=16)

# ---------------- S23 (792-821) SECTION wide: the boom rises through the floor and hits the golem
f23 = S(23)
HIT23 = 810
snap(golem, f23, loc=GC, yaw=0); rest(golem, f23)
warden_charge(HIT23, look=(-40, 0, 0))
EVENTS.append((HIT23 - 12, "charge", None))
sonic_boom(HIT23, (0.0, -1.7, -9.3), (0.0, -1.7, 1.6), n=10)
flash(GOL.hurt, HIT23)
golem.key(HIT23, body=(0, 0, 0), head=(0, 0, 0)); golem.key(HIT23 + 2, body=(-6, 0, 0), head=(-10, 0, 0)); golem.key(HIT23 + 8, body=(0, 0, 0), head=(0, 0, 0))
shake(HIT23, 3, 0.07)
shot(23, (0.3, -11.5, -4.2), (0.0, 0.0, -4.2), lens0=22)

# ---------------- S24 (822-857) low angle: cracks jump medium -> high; he doesn't move an inch
f24 = S(24)
snap(golem, f24, loc=GC, yaw=0); rest(golem, f24)
CR24 = f24 + 4
GOL.crack("high", CR24); flash(GOL.hurt, CR24, hold=2, amt=0.35)
EVENTS.append((CR24, "golem_damage", None))
shake(CR24, 3, 0.05)
golem.key(CR24 + 10, head=(0, 0, 0)); golem.key(CR24 + 18, head=(-6, 0, 0))
shot(24, (0.55, -1.75, 0.35), (0.0, 0.0, 1.95), lens0=22)

# ---------------- S25 (858-893) Steve sneaks up and punches the golem to push him off: nothing moves
f25 = S(25)
snap(golem, f25, loc=GC, yaw=0); rest(golem, f25)
golem.key(f25, head=(-6, 0, 0))
snap(steve, f25, loc=SB, yaw=0)
sneak_pose(f25)
walk_path(steve, f25 + 1, f25 + 19, [SB, V((0.4, 1.35, 0)), V((-1.35, 0.95, 0)), SP], period=16, amp=16, bob=0.0, lean=26, head=(-22, 0, 0))
root(steve, f25 + 20, yaw=90)
rest(steve, f25 + 21)
for fp in (f25 + 24, f25 + 31):
    steve.key(fp - 3, arm_r=(-20, 0, 0)); steve.key(fp, arm_r=(-88, 0, 0)); steve.key(fp + 3, arm_r=(-25, 0, 0))
    flash(GOL.hurt, fp, hold=1, amt=0.2)
    EVENTS.append((fp, "punch", None))
steve.key(f25 + 35, arm_r=(0, 0, 0), head=(-8, 0, 0))
snap(baby, f25, loc=BS, yaw=0); baby.key(f25, head=(10, 0, 0))
shot(25, (-0.3, -3.6, 1.25), (-0.6, 0.2, 1.15), lens0=24)

# ---------------- S26 (894-929) CU golem: slow head turn, both arms swing up: Steve flung skyward (whip pan up)
f26 = S(26)
snap(golem, f26, loc=GC, yaw=0); rest(golem, f26)
snap(steve, f26, loc=SP, yaw=90); rest(steve, f26)
golem.key(f26 + 2, head=(0, 0, 0)); golem.key(f26 + 10, head=(6, 0, -60))
root(golem, f26 + 10, yaw=0); root(golem, f26 + 18, yaw=-90)
golem.key(f26 + 18, head=(4, 0, 0))
HIT26 = f26 + 24
golem_swing(HIT26)
EVENTS.append((HIT26, "golem_attack", None))
steve.key(HIT26 - 6, head=(-20, 0, 0))
fling_water(steve, HIT26, SP, V((-12.0, 2.5, -2.0)), 8.0, 30, spin=360, hurt=STEVE_HURT, swim_z=-3.5)
shake(HIT26, 4, 0.08)
ck(f26, (-0.7, -4.2, 1.4), (-0.7, 0.0, 1.4), 24)
ck(HIT26, (-0.7, -4.2, 1.4), (-0.72, 0.0, 1.45), 24, "BEZIER")
ck(S(27) - 1, (-0.7, -4.2, 1.5), (-5.0, 1.0, 6.4), 24, "BEZIER")

# ---------------- S27 (930-965) wide: Steve splashes far out, surfaces soaked, swims for the stands
swim(steve, HIT26 + 36, S(28) - 1, V((-12.0, 2.5, 0)), V((-11.4, 4.6, 0)), swim_z=-3.5)
shot(27, (-6.5, -6.5, 2.0), (-11.5, 3.0, -1.0), lens0=24)

# ---------------- S28 (966-1001) SECTION wide: boom 2 (5.5 s after boom 1); golem sags; the warden's heart races
f28 = S(28)
HIT28 = 975
snap(golem, f28, loc=GC, yaw=-90)
golem.key(f28, head=(4, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
warden.key(f28, head=(-30, 0, 0))
warden_charge(HIT28, look=(-40, 0, 0))
EVENTS.append((HIT28 - 10, "charge", None))
sonic_boom(HIT28, (0.0, -1.7, -9.3), (0.0, -1.7, 1.6), n=10, span=6)
flash(GOL.hurt, HIT28)
EVENTS.append((HIT28, "golem_damage", None))
shake(HIT28, 4, 0.08)
SAG = dict(body=(13, 0, 0), head=(18, 0, 0), leg_r=(14, 0, 0), leg_l=(-10, 0, 0), arm_r=(6, 0, 0), arm_l=(6, 0, 0))
golem.key(HIT28 + 2, body=(-6, 0, 0), head=(-8, 0, 0))
golem.key(HIT28 + 10, **SAG)
root(golem, HIT28 + 2, loc=GC); root(golem, HIT28 + 10, loc=GC - V((0, 0, 0.03)))
shot(28, (0.3, -11.5, -4.2), (0.0, 0.0, -4.2), lens0=22)

# ---------------- S29 (1002-1055) slow push-in: he looks at the baby, rests his hand on its head, straightens
f29 = S(29)
L_ARM = 1.74
TOP = V((BS.x, BS.y, 1.42))
cth = (1.94 - TOP.z) / L_ARM; th = math.degrees(math.acos(cth)); dfw = L_ARM * math.sin(R(th))
local = V((0.69, -dfw)); wv = V((TOP.x, TOP.y))
YAW29 = math.degrees(math.atan2(wv.y, wv.x) - math.atan2(local.y, local.x))
snap(golem, f29, loc=GC - V((0, 0, 0.03)), yaw=-90); golem.key(f29, **SAG)
snap(baby, f29, loc=BS, yaw=0); rest(baby, f29); baby.key(f29, head=(10, 0, 0))
golem.key(f29 + 8, head=(18, 0, 50))
root(golem, f29 + 10, yaw=-90); root(golem, f29 + 20, yaw=YAW29, loc=GC)
golem.key(f29 + 20, head=(26, 0, 0), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_l=(6, 0, 0))
golem.key(f29 + 32, arm_l=(-th, 0, 0))
golem.key(f29 + 42, arm_l=(-th, 0, 0))
baby.key(f29 + 26, head=(-30, 0, 0)); baby.key(f29 + 32, head=(-22, 0, 0))
golem.key(f29 + 46, head=(-8, 0, 0)); golem.key(f29 + 50, arm_l=(0, 0, 0))
EVENTS.append((f29 + 34, "golem_soft", None))
ck(f29, (0.15, -3.05, 1.3), (0.95, -0.1, 1.15), 24, "BEZIER")
ck(S(30) - 1, (0.32, -2.55, 1.28), (0.95, -0.1, 1.15), 24, "BEZIER")

# ---------------- S30 (1056-1097) wide side: he turns, walks to the edge, steps off, splashes, sinks
f30 = S(30)
snap(golem, f30, loc=GC, yaw=YAW29); rest(golem, f30)
root(golem, f30 + 2, yaw=YAW29); root(golem, f30 + 8, yaw=0)
EDGE = V((0.2, -4.1, 0))
walk(golem, f30 + 8, f30 + 24, GC, EDGE, yaw=0, period=16, amp=22, bob=0.02, lean=0, ramp=False)
for ff in (f30 + 12, f30 + 16, f30 + 20, f30 + 24):
    EVENTS.append((ff, "golem_step", None))
FALL = f30 + 25
for k, (dy, dz, pitch) in enumerate(((0.0, 0.0, 0), (-0.85, -0.2, 10), (-1.35, -0.8, 16), (-1.6, -2.0, 18), (-1.7, -3.2, 14))):
    root(golem, FALL + k * 2, loc=EDGE + V((0.05 * k, dy, dz)), pitch=pitch)
golem.key(FALL + 2, leg_r=(-30, 0, 0), leg_l=(10, 0, 0), arm_r=(-30, 0, 0), arm_l=(-30, 0, 0))
splash(FALL + 5, EDGE + V((0.15, -1.2, 0)), big=1.5)
root(golem, FALL + 16, loc=EDGE + V((0.3, -1.8, -6.5)), pitch=6)
hide(golem, FALL + 12, True)
golem.key(FALL + 16, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
snap(baby, f30, loc=BS, yaw=0); baby.key(f30, head=(0, 0, -30)); baby.key(f30 + 14, head=(10, 0, -20)); baby.key(FALL + 8, head=(28, 0, -10))
shot(30, (9.5, -5.0, 0.6), (0.5, -3.2, -1.6), lens0=24)

# ---------------- S31 (1098-1139) CU baby alone on the grey circle; a single pixel tear
f31 = S(31)
snap(baby, f31, loc=BS, yaw=0); rest(baby, f31); baby.key(f31, head=(20, 0, -6)); baby.key(f31 + 20, head=(14, 0, 0))
HEAD = baby["head"]
o = cube("TearCube", (0.8 * P, 0.5 * P, 1.0 * P), TEAR_MAT, (0, 0, 0)); o.parent = HEAD
o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f31 + 9)
for k, z in enumerate((5.0, 4.0, 2.6, 1.2, 0.2)):
    o.location = (-2.6 * P, -4.2 * P, z * P); o.scale = (1, 1, 1)
    o.keyframe_insert("location", frame=f31 + 10 + k * 6); o.keyframe_insert("scale", frame=f31 + 10 + k * 6)
o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f31 + 36)
ck(f31, BS + V((0, -1.8, 0.98)), BS + V((0, 0, 0.88)), 24, "BEZIER")
ck(S(32) - 1, BS + V((0, -1.35, 0.97)), BS + V((0, 0, 0.9)), 24, "BEZIER")

# ---------------- S32 (1140-1199) wide: lever, floor goes white, the bridge rises; Alex points at the diamonds;
#                  the baby runs across, past the diamonds, to the pool edge
f32 = S(32)
snap(alex, f32, loc=AL, yaw=-90); rest(alex, f32)
alex.key(f32 + 1, arm_r=(-82, 0, 8), body=(6, 0, 0)); alex.key(f32 + 4, arm_r=(-70, 0, 8)); alex.key(f32 + 10, arm_r=(0, 0, 0), body=(0, 0, 0))
lever_pull(f32 + 4)
EVENTS.append((f32 + 4, "lever", None))
flip(f32 + 7, False, stagger=2)
EVENTS.append((f32 + 7, "flip", None))
BR0 = f32 + 8
for (i, ob, h) in BRIDGE:
    hide(ob, f32, False)
    fs = BR0 + int((i - 5) * 1.3)
    okey(ob, f32, loc=(0, 0, -h - 0.05)); okey(ob, fs, loc=(0, 0, -h - 0.05)); okey(ob, fs + 7, loc=(0, 0, 0))
EVENTS.append((BR0, "bridge", None))
alex.key(f32 + 20, arm_l=(0, 0, 0)); alex.key(f32 + 26, arm_l=(-30, -75, 0), head=(6, 0, 25)); alex.key(S(33) - 1, arm_l=(-30, -75, 0), head=(6, 0, 25))
snap(baby, f32, loc=BS, yaw=0); rest(baby, f32)
RUN0 = f32 + 6
def bz(x, y):
    return 0.0 if math.hypot(x, y) <= 4.55 else -1.0
walk_path(baby, RUN0, S(33) - 2, [BS, V((4.2, 0.0, 0)), V((16.6, 0.0, -1)), V((16.9, -1.1, -1))], period=6, amp=50, bob=0.06,
          arms=False, lean=10, zf=bz)
EVENTS.append((RUN0, "baby_run", None))
shot(32, (-0.8, -0.9, 2.0), (14.0, 0.0, -0.6), lens0=24)

# ---------------- S33 (1200-1241) low at water level: the baby leans over the edge, staring at still dark water
f33 = S(33)
snap(baby, f33, loc=B_END, yaw=-90, pitch=16); rest(baby, f33)
baby.key(f33, head=(26, 0, 0)); baby.key(f33 + 30, head=(30, 0, 6))
CAM33 = ((12.6, -9.0, -1.5), (15.0, -3.2, -0.9))
shot(33, CAM33[0], CAM33[1], lens0=22)

# ---------------- S34 (1242-1283) same framing: ripples, the golem's head rises; he walks up the slope, dripping
f34 = S(34)
snap(baby, f34, loc=B_END, yaw=-90, pitch=16); baby.key(f34, head=(30, 0, 6))
UP0 = V((12.6, -2.75, 0)); G35 = V((14.6, -2.8, 0))
def gfl(x, y):
    return fl(math.hypot(x, y))
def gstep(x, y):
    return float(max(ft_cell(int(round(x + dx)), int(round(y + dy))) for dx in (-0.45, 0.45) for dy in (-0.3, 0.3)))
hide(golem, f34, False)
snap(golem, f34, loc=V((UP0.x, UP0.y, gstep(UP0.x, UP0.y))), yaw=90); rest(golem, f34)
GOL.crack("high", f34)
walk(golem, f34 + 2, S(35) - 2, UP0, G35, yaw=90, period=20, amp=20, bob=0.02, lean=0, zf=gstep, head=(10, 0, 0), ramp=False, arms=False)
ripple(f34 + 6, (13.0, -2.8), n=3, big=1.2)
drips(f34 + 12, S(36), golem, every=3, spread=0.5, top=2.6)
root(baby, f34 + 10, pitch=16); root(baby, f34 + 16, pitch=4)
baby.key(f34 + 10, head=(30, 0, 6)); baby.key(f34 + 16, head=(-8, 0, 0))
for ff in range(f34 + 12, S(35), 10):
    EVENTS.append((ff, "golem_step_water", None))
EVENTS.append((f34 + 6, "emerge", None))
shot(34, CAM33[0], CAM33[1], lens0=22)

# ---------------- S35 (1284-1343) two-shot: poppy hand-off; villagers hop in the stands; Steve stands soaked
f35 = S(35)
snap(baby, f35, loc=B_END, yaw=-90); rest(baby, f35); baby.key(f35, head=(-12, 0, 0))
# golem on the slope facing +X, right arm (-Y side) offers the poppy at the baby's crossed arms
gz35 = gfl(G35.x, G35.y)
HAND35 = V((B_END.x - 0.32, B_END.y, B_END.z + 0.48))
c35 = (gz35 + 1.94 - 0.03 - HAND35.z) / L_ARM
th35 = math.degrees(math.acos(max(-1, min(1, c35))))
G35b = V((HAND35.x - L_ARM * math.sin(R(th35)), HAND35.y + 0.69, 0))
gz35 = gfl(G35b.x, G35b.y)
snap(golem, f35, loc=V((G35b.x, G35b.y, gz35)), yaw=90); rest(golem, f35)
golem.key(f35, head=(14, 0, 0))
LOW = dict(leg_r=(18, 0, 0), leg_l=(-4, 0, 0), body=(6, 0, 0), head=(22, 0, 0))
golem.key(f35 + 6, **LOW, arm_r=(0, 0, 0))
root(golem, f35 + 6, loc=V((G35b.x, G35b.y, gz35 - 0.03)))
golem.key(f35 + 12, arm_r=(-(th35 - 6), 0, 0))
POPPY_G.parent = golem["arm_r"]; POPPY_G.location = V((0, -1.5, -31.0)) * P; POPPY_G.rotation_euler = (R(th35 - 6), 0, 0)
hide(POPPY_G, f35 + 9, False); hide(POPPY_G, f35 + 34, True)
EVENTS.append((f35 + 9, "poppy", None))
root(baby, f35 + 26, pitch=0); root(baby, f35 + 32, pitch=12); root(baby, f35 + 38, pitch=0)
baby.key(f35 + 32, head=(10, 0, 0)); baby.key(f35 + 40, head=(-14, 0, 0))
POPPY_B.parent = baby["arms"]; POPPY_B.location = V((0, -3.4, -3.0)) * P; POPPY_B.rotation_euler = (R(43), 0, 0); POPPY_B.scale = (1.25, 1.25, 1.25)
hide(POPPY_B, f35 + 34, False)
EVENTS.append((f35 + 34, "take", None))
golem.key(f35 + 40, arm_r=(-(th35 - 6), 0, 0)); golem.key(f35 + 50, arm_r=(0, 0, 0), head=(16, 0, 0))
for v_, p in ((vA, ST_A), (vB, ST_B), (vC, ST_C)):
    snap(v_, f35, loc=p, yaw=face_centre(p)); rest(v_, f35)
    for k in range(4):
        fh = f35 + 36 + k * 6 + (hash(v_.name) % 3)
        root(v_, fh, loc=p); root(v_, fh + 3, loc=p + V((0, 0, 0.35))); root(v_, fh + 6, loc=p)
snap(steve, f35, loc=ST_S, yaw=face_centre(ST_S)); rest(steve, f35); steve.key(f35, head=(14, 0, 0))
drips(f35, S(36), steve, every=4)
EVENTS.append((f35 + 36, "celebrate", None))
shot(35, (15.5, -7.8, 0.3), (15.7, -3.1, -0.4), lens0=24)

# ---------------- S36 (1344-1478) rock-steady 4.5 s close-up (= shot 1 framing): baby on white wool with the poppy,
#                  calm; the golem's cracked arm rests behind him
f36 = S(36)
snap(baby, f36, loc=B_END, yaw=0); rest(baby, f36); baby.key(f36, head=(-4, 0, 0)); baby.key(f36 + 60, head=(-6, 0, 6)); baby.key(TOTAL - 1, head=(-6, 0, 6))
BACK = V((B_END.x, B_END.y + 0.42, B_END.z + 0.55))
G36 = V((BACK.x - 1.6, BACK.y - 0.69, 0))
gz36 = gfl(G36.x, G36.y)
c36 = (gz36 + 1.94 - BACK.z) / L_ARM
th36 = math.degrees(math.acos(max(-1, min(1, c36))))
G36 = V((BACK.x - L_ARM * math.sin(R(th36)), BACK.y - 0.69, 0))
gz36 = gfl(G36.x, G36.y)
snap(golem, f36, loc=V((G36.x, G36.y, gz36)), yaw=90); rest(golem, f36, arm_l=(-th36, 0, 0), head=(18, 0, 0))
golem.key(TOTAL - 1, arm_l=(-th36, 0, 0), head=(18, 0, 0))
ck(f36, B_END + CAM_CU, B_END + LOOK_CU, 24); ck(TOTAL - 1, B_END + CAM_CU, B_END + LOOK_CU, 24)

# Alex idles at the booth between her beats
for f in (S(5), S(15) - 2, S(32) - 2):
    rest(alex, f)

# ================================================================== warden heartbeat (anger curve)
def period_at(f):
    if f < 195: return 48
    if f < 231: return 40
    if f < 267: return 30
    if f < 312: return 22
    if f < 504: return 20
    if f < 690: return 34
    if f < 762: return 24
    if f < 1056: return 14
    if f < 1200: return 26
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
CONST_TAGS = ("TileMix", "Crackl", "Crackm", "Crackh")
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
    print("NUMBERS", "th35", th35, "G35b", tuple(G35b), "th36", th36, "G36", tuple(G36), "YAW29", YAW29, "th29", th)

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
