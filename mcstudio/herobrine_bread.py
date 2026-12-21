"""Everyone Feared Herobrine Except Her - 44 s Minecraft short. 1080x1920, 30 fps, 1320 frames.
Rule of the film: the sky follows Herobrine's heart (lonely = clouds, rage = lightning, happy = sun).
Camera rules (learned from top refs): rock-steady calm shots with slow push-ins, close wide-lens framing,
low angles on the hero, shake ONLY in short bursts on impacts/lightning.
Run: blender -b --python mcstudio/herobrine_bread.py -- START END
Rigs face -Y at yaw 0. 1 block = 1 m.
Sets: VILLAGE around (0,0); PATH + HILL to the south (-Y); OUTPOST far east (x 40).
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOTAL = 1320
START, END = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, TOTAL)
PREVIEW = os.getenv("PREVIEW") == "1"
random.seed(5)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 1, TOTAL
R = math.radians
P = mc.PX

def link(ob):
    sc.collection.objects.link(ob); return ob

# ================================================================== world
mc.BLOCKS.update({
    "dark_oak_planks": {"all": ("block/dark_oak_planks.png", None)},
    "dark_oak_log": {"top": ("block/dark_oak_log_top.png", None), "side": ("block/dark_oak_log.png", None), "bottom": ("block/dark_oak_log_top.png", None)},
    "mossy_cobblestone": {"all": ("block/mossy_cobblestone.png", None)},
    "hay": {"top": ("block/hay_block_top.png", None), "side": ("block/hay_block_side.png", None), "bottom": ("block/hay_block_top.png", None)},
    "red_wool": {"all": ("block/red_wool.png", None)},
    "barrel": {"all": ("block/barrel_side.png", None)},
})
B = {}
for x in range(-22, 23):
    for y in range(-34, 22):
        B[(x, y, -1)] = "grass"; B[(x, y, -2)] = "dirt"
for x in range(-3, 4):                      # village square
    for y in range(-3, 4):
        B[(x, y, -1)] = "dirt_path"
for y in range(-26, -3):                    # path south to the hill
    for x in (0, 1):
        B[(x + (1 if y < -14 else 0), y, -1)] = "dirt_path"
# the hill (a raised grassy knoll south of the village)
for x in range(-6, 7):
    for y in range(-34, -27):
        h = 3 - max(0, abs(x) - 3) - max(0, -28 - y - 3)
        for z in range(0, max(0, h)):
            B[(x, y, z)] = "dirt"
        if h > 0:
            B[(x, y, h - 1)] = "grass"
HILL_TOP = 3.0                              # top surface of the knoll's north edge (x 0, y -28.6)
for tx, ty, h in [(-12, 8, 5), (12, 10, 6), (-14, -8, 5), (13, -12, 6), (-9, -22, 5), (9, -30, 5), (-16, 16, 6), (16, 0, 5)]:
    mc.tree(B, tx, ty, 0, h)

DOORS = {}
def house(name, x0, x1, y0, y1, door, h=4, window=None):
    """door: (x, y, facing) with facing 'S' (door on the y0 wall)."""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            corner = x in (x0, x1) and y in (y0, y1)
            for z in range(0, h):
                if edge:
                    B[(x, y, z)] = "oak_log" if corner else ("cobblestone" if z == 0 else "oak_planks")
            B[(x, y, h)] = "oak_planks"
    dx, dy = door
    B.pop((dx, dy, 0), None); B.pop((dx, dy, 1), None)
    if window:
        B.pop(window, None)
    DOORS[name] = (dx, dy)
house("trader", -7, -3, 5, 9, (-5, 5))
house("mother", 3, 7, 5, 9, (5, 5), window=(4, 5, 1))
house("third", -9, -5, -6, -2, (-5, -4))   # door on the east wall (x -5)
B.pop((-5, -4, 0), None); B.pop((-5, -4, 1), None)
# trading stall (barrel counter, red wool awning on fence posts)
for x in (-2, -1, 0):
    B[(x, 2, 0)] = "barrel"
for x in (-3, 1):
    B[(x, 2, 0)] = "oak_log"; B[(x, 2, 1)] = "oak_log"
for x in range(-3, 2):
    B[(x, 2, 2)] = "red_wool"
B[(2, 3, 0)] = "hay"; B[(3, 3, 0)] = "hay"; B[(2, 3, 1)] = "hay"

# pillager outpost far east: dark-oak tower + a cage beside it
OX, OY = 40, 0
for x in range(-20, 61):
    for y in range(-14, 15):
        if 28 <= x <= 52:
            B[(x, y, -1)] = "grass"; B[(x, y, -2)] = "dirt"
for x in range(OX + 3, OX + 8):
    for y in range(OY + 3, OY + 8):
        edge = x in (OX + 3, OX + 7) or y in (OY + 3, OY + 7)
        corner = x in (OX + 3, OX + 7) and y in (OY + 3, OY + 7)
        for z in range(0, 9):
            if corner:
                B[(x, y, z)] = "dark_oak_log"
            elif edge and z % 4 != 3:
                B[(x, y, z)] = "cobblestone" if z < 2 else "dark_oak_planks"
        B[(x, y, 9)] = "dark_oak_planks"
for x in range(OX - 3, OX + 1):            # cage floor
    for y in range(OY - 1, OY + 1):
        B[(x, y, -1)] = "dark_oak_planks"
mc.voxels(B)

def cube(name, size, tex, loc, emission=0.0, tint=None, alpha=False):
    me = bpy.data.meshes.new(name)
    v, f, u = mc._box_mesh(name, -size[0] / 2 / P, -size[1] / 2 / P, 0, size[0] / P, size[1] / P, size[2] / P, 0, 0, 16, 16, 16, 64, 32)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = (float((i % 4) in (1, 2)), float((i % 4) in (2, 3)))
    me.materials.append(mc.material([tex], emission=emission, tint=tint, alpha=alpha))
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc
    return ob

def quad(name, w, h, tex, alpha=True, emission=0.0, tint=None, origin=(0.5, 0.0)):
    """vertical quad in the XZ plane, facing -Y; origin as fraction of (w, h)."""
    ox, oz = origin[0] * w, origin[1] * h
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-ox, 0, -oz), (w - ox, 0, -oz), (w - ox, 0, h - oz), (-ox, 0, h - oz)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mc.material([tex], alpha=alpha, emission=emission, tint=tint))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

def hide(thing, frame, hidden):
    obs = [thing.root] + [p[0] for p in thing.parts.values()] if isinstance(thing, mc.Rig) else [thing]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)

def okey(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.keyframe_insert("scale", frame=f)

# doors: two-block oak door hinged on its west edge, closed = in the wall plane
DOOR_OB = {}
for name, (dx, dy) in DOORS.items():
    hinge = link(bpy.data.objects.new("Door_" + name, None)); hinge.rotation_mode = "XYZ"
    if name == "third":
        hinge.location = (dx + 1.0 - 0.05, dy, 0); hinge.rotation_euler = (0, 0, R(90))
    else:
        hinge.location = (dx, dy + 0.05, 0)
    for part, z in (("bottom", 0.0), ("top", 1.0)):
        q = quad(f"Door_{name}_{part}", 1.0, 1.0, f"block/oak_door_{part}.png", origin=(0.0, 0.0))
        q.parent = hinge; q.location = (0, 0, z)
        q2 = quad(f"Door_{name}_{part}_b", 1.0, 1.0, f"block/oak_door_{part}.png", origin=(0.0, 0.0))
        q2.parent = hinge; q2.location = (0, 0.18, z)
    DOOR_OB[name] = hinge
    okey(hinge, 1, rot=(0, 0, 90 if name == "third" else 0))
def door(name, f, open_, dur=4):
    base = 90 if name == "third" else 0
    o = DOOR_OB[name]
    okey(o, f, rot=(0, 0, base + (0 if open_ else -95)))
    okey(o, f + dur, rot=(0, 0, base + (-95 if open_ else 0)))
def door_state(name, f, open_):
    base = 90 if name == "third" else 0
    okey(DOOR_OB[name], f, rot=(0, 0, base + (-95 if open_ else 0)))

# mother's house window (glass pane she and the baby look through)
win = cube("MotherWindow", (1.0, 0.06, 1.0), "block/glass.png", Vector((4.5, 5.03, 1.0)), alpha=True)

# iron-bar cage at the outpost (4 walls of bar panes that Herobrine tears out)
CAGE_C = Vector((OX - 1.0, OY, 0))
BARS = []
for i, (dx, dy, rz) in enumerate([(0, -1.0, 0), (0, 1.0, 0), (-1.0, 0, 90), (1.0, 0, 90)]):
    for j in (-0.5, 0.5):
        for z in (0, 1):
            b = quad(f"Bars{i}{j}{z}", 1.0, 1.0, "block/iron_bars.png", origin=(0.5, 0.0))
            off = Vector((j, 0, 0)) if rz == 0 else Vector((0, j, 0))
            b.location = CAGE_C + Vector((dx, dy, z)) + off; b.rotation_euler = (0, 0, R(rz))
            BARS.append(b)
for y in (-1, 0):
    for x in (-1, 0):
        cube("CageTop", (1, 1, 0.1), "block/dark_oak_planks.png", CAGE_C + Vector((x + 0.5, y + 0.5, 2.0)))

# ================================================================== particles, sprites, items
def burst(frame, origin, n, tex, spread=1.0, up=2.5, size=0.09, life=24, tint=None, emission=0.0, gravity=4.9, floor=0.0):
    m = mc.material([tex], tint=tint, emission=emission)
    for i in range(n):
        me = bpy.data.meshes.new("p")
        v, fc, u = mc._box_mesh("p", -8, -8, -8, 16, 16, 16, 0, 0, 16, 16, 16, 64, 32)
        me.from_pydata(v, [], fc); uvl = me.uv_layers.new(name="UV")
        ru, rv = random.random() * 0.8, random.random() * 0.8
        for k in range(len(me.loops)):
            uvl.data[k].uv = (ru + 0.12 * ((k % 4) in (1, 2)), rv + 0.12 * ((k % 4) in (2, 3)))
        me.materials.append(m)
        o = link(bpy.data.objects.new("p", me))
        s = size * (0.6 + random.random() * 0.8)
        vel = Vector((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        for k in range(0, life + 1, 2):
            tt = k / 30
            o.location = Vector(origin) + vel * tt + Vector((0, 0, -gravity * tt * tt))
            o.location.z = max(o.location.z, floor + s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.8),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame + life + 1)

def kill(i, frame):
    """pillager i dies: white poof, body and everything it carried vanish together."""
    poof(frame, (_root[PIL[i].name]["loc"].x, _root[PIL[i].name]["loc"].y, 0.9))
    hide(PIL[i], frame, True); hide(XBOWS[i], frame, True); hide(PTORCH_IT[i], frame, True)
    PTORCH[i].data.energy = 60; PTORCH[i].data.keyframe_insert("energy", frame=frame - 1)
    PTORCH[i].data.energy = 0; PTORCH[i].data.keyframe_insert("energy", frame=frame)

def poof(frame, origin):
    """Minecraft death poof: soft white puffs rising, no blood."""
    burst(frame, origin, 16, "block/white_wool.png", spread=0.7, up=1.2, size=0.16, life=22, gravity=-0.6, emission=0.3)

def teleport(frame, origin):
    burst(frame, origin, 18, "block/gray_wool.png", spread=0.9, up=1.6, size=0.13, life=18, gravity=-0.4, tint=(0.25, 0.22, 0.3))

def item_obj(name, tex, px_size=0.028, grip=None):
    """held Minecraft item: every opaque pixel extruded one pixel thick, origin at the grip pixel."""
    img = mc._img(tex)
    W, H = img.size
    pix = list(img.pixels)
    opaque = [(x, y) for y in range(H) for x in range(W) if pix[((H - 1 - y) * W + x) * 4 + 3] > 0.5]
    if grip is None:
        cx = sum(q[0] for q in opaque) / len(opaque); cy = sum(q[1] for q in opaque) / len(opaque)
        grip = (cx, cy)
    gx, gy = grip
    V, F, U = [], [], []
    s = px_size
    for (x, y) in opaque:
        x0 = (x - gx - 0.5) * s; z0 = (gy - y - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(V); V += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc]); U += [((x + 0.5) / W, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.6))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

def bolt(frame, target, height=26, life=3, seed=0):
    """jagged lightning bolt from the sky to target + a flash light."""
    rnd = random.Random(seed)
    pts = [Vector(target) + Vector((0, 0, height))]
    while pts[-1].z > target[2] + 0.5:
        p = pts[-1]
        pts.append(Vector((target[0] + rnd.uniform(-1.2, 1.2) * (p.z - target[2]) / height * 2.5,
                           target[1] + rnd.uniform(-1.2, 1.2) * (p.z - target[2]) / height * 2.5, p.z - rnd.uniform(1.0, 2.6))))
    pts[-1] = Vector(target)
    V, F = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; L = d.length; q = d.to_track_quat("Z", "Y")
        w = 0.09
        cs = [Vector((-w, -w, 0)), Vector((w, -w, 0)), Vector((w, w, 0)), Vector((-w, w, 0))]
        n = len(V)
        V += [tuple(a + q @ c) for c in cs] + [tuple(a + q @ (c + Vector((0, 0, L)))) for c in cs]
        F += [[n, n + 1, n + 5, n + 4], [n + 1, n + 2, n + 6, n + 5], [n + 2, n + 3, n + 7, n + 6], [n + 3, n, n + 4, n + 7]]
    me = bpy.data.meshes.new("Bolt"); me.from_pydata(V, [], F)
    m = bpy.data.materials.new("BoltMat"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.75, 0.85, 1.0, 1); em.inputs[1].default_value = 40
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    me.materials.append(m)
    o = link(bpy.data.objects.new("Bolt", me))
    hide(o, 1, True); hide(o, frame, False); hide(o, frame + life, True)
    fl = mc.point_light(Vector(target) + Vector((0, -1.5, 4)), energy=0, color=(0.8, 0.88, 1.0), name="BoltFlash", size=3)
    for ff, e in [(frame - 1, 0), (frame, 9000), (frame + 1, 2500), (frame + 2, 7000), (frame + life + 2, 0)]:
        fl.data.energy = e; fl.data.keyframe_insert("energy", frame=ff)
    burst(frame, target, 10, "block/white_wool.png", spread=1.2, up=2.0, size=0.08, life=14, emission=4.0, tint=(0.8, 0.9, 1.0))
    FLASHES.append(frame)
FLASHES = []

# ================================================================== characters
_root = {}
def root(rig, f, loc=None, yaw=None, pitch=None, roll=None):
    st = _root.setdefault(rig.name, {"loc": Vector((0, 0, 0)), "yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    if loc is not None: st["loc"] = Vector(loc)
    if yaw is not None: st["yaw"] = yaw
    if pitch is not None: st["pitch"] = pitch
    if roll is not None: st["roll"] = roll
    rig.root.location = st["loc"]; rig.root.keyframe_insert("location", frame=f)
    rig.root.rotation_euler = (R(st["pitch"]), R(st["roll"]), R(st["yaw"])); rig.root.keyframe_insert("rotation_euler", frame=f)

def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)

def walk(rig, f0, f1, p0, p1, yaw, period=16, amp=32, bob=0.04, arms=True, carry=False):
    step = max(2, period // 4)
    frames = list(range(f0, f1, step)) + [f1]
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = max(0.0, min(1.0, t / 0.15, (1 - t) / 0.15)) if (f1 - f0) > period * 2 else 1.0
        pos = Vector(p0).lerp(Vector(p1), t * 0.85 + smooth(t) * 0.15)
        ph = (f - f0) / period * 2 * math.pi
        pos.z = Vector(p0).z + abs(math.sin(ph)) * bob * k
        s = math.sin(ph) * amp * k
        d = Vector(p1) - Vector(p0)
        root(rig, f, loc=pos, yaw=math.degrees(math.atan2(d.x, -d.y)) if d.length > 0.05 else yaw)
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0)}
        if arms and not carry and "arm_r" in rig.parts:
            kw.update({"arm_r": (-s * 0.8, 0, 0), "arm_l": (s * 0.8, 0, 0)})
        rig.key(f, **kw)

def rest_pose(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts if k not in ("arms",)}
    kw.update(extra)
    rig.key(f, **kw)

# Herobrine: Steve skin with white eyes (emissive) and a hidden smile
_steve = bpy.data.images.load(os.path.join(mc.TEX, "entity/player/wide/steve.png"))
W_, H_ = _steve.size
px = list(_steve.pixels); mask = [0.0] * len(px)
for (x, y) in [(9, 12), (10, 12), (13, 12), (14, 12)]:
    i = ((H_ - 1 - y) * W_ + x) * 4
    px[i:i + 4] = [1.0, 1.0, 1.0, 1.0]; mask[i:i + 4] = [1.0, 1.0, 1.0, 1.0]
for name, data in [("herobrine.png", px), ("herobrine_glow.png", mask)]:
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = data
    im.filepath_raw = os.path.join(mc.TEX, "entity/player", name); im.file_format = "PNG"; im.save()
hero = mc.steve("Herobrine", skin="entity/player/herobrine.png")
hmat = hero["head"].data.materials[0]
hb = hmat.node_tree.nodes["Principled BSDF"]
gt = hmat.node_tree.nodes.new("ShaderNodeTexImage"); gt.image = mc._img("entity/player/herobrine_glow.png"); gt.interpolation = "Closest"
hmat.node_tree.links.new(gt.outputs["Color"], hb.inputs["Emission Color"])
def eyes(f, v):
    hb.inputs["Emission Strength"].default_value = v; hb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
eyes(1, 6.0)
smile_mat = bpy.data.materials.new("Smile"); smile_mat.use_nodes = True
smile_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*mc.srgb((0.30, 0.18, 0.12)), 1)
SMILE = []
for x0 in (-2, 1):                                     # mouth corners lift one pixel: a Minecraft smile
    me = bpy.data.meshes.new("SmileQ")
    me.from_pydata([(x0 * P, 0, 2 * P), ((x0 + 1) * P, 0, 2 * P), ((x0 + 1) * P, 0, 3 * P), (x0 * P, 0, 3 * P)], [], [[0, 1, 2, 3]])
    me.materials.append(smile_mat)
    o = link(bpy.data.objects.new("SmileQ", me)); o.parent = hero["head"]; o.location = (0, -4.53 * P, 0)
    SMILE.append(o)
def smile(f, on):
    for o in SMILE:
        o.scale = (1, 1, 1) if on else (0, 0, 0); o.keyframe_insert("scale", frame=f)
smile(1, False)
eye_light = mc.point_light((0, 0, 0), energy=4, color=(0.92, 0.96, 1.0), name="EyeGlow", size=0.05)
eye_light.parent = hero["head"]; eye_light.location = (0, -0.42, 0.28)
def eyeglow(f, e):
    eye_light.data.energy = e; eye_light.data.keyframe_insert("energy", frame=f)
eyeglow(1, 3)

baby = mc.villager("Baby", baby=True, profession=None)
mom = mc.villager("Mom", profession=None)
trader = mc.villager("Trader", profession="librarian")
v3 = mc.villager("Villager3", profession="farmer")
v4 = mc.villager("Villager4", biome="plains", profession="fisherman")

ILLAGER = {
    "body": {"pivot": (0, 12, 0), "boxes": [{"box": (-4, 0, -3, 8, 12, 6), "uv": (16, 20)},
                                             {"box": (-4, 0, -3, 8, 20, 6), "uv": (0, 38), "inflate": 0.5, "overlay": True}]},
    "head": {"pivot": (0, 0, 0), "parent": "body", "boxes": [{"box": (-4, -10, -4, 8, 10, 8), "uv": (0, 0)},
                                                             {"box": (-1, -3, -6, 2, 4, 2), "uv": (24, 0)}]},
    "arm_r": {"pivot": (-5, 2, 0), "parent": "body", "boxes": [{"box": (-8, 0, -2, 4, 12, 4), "uv": (40, 46)}]},
    "arm_l": {"pivot": (5, 2, 0), "parent": "body", "boxes": [{"box": (4, 0, -2, 4, 12, 4), "uv": (40, 46), "mirror": True}]},
    "leg_r": {"pivot": (-2, 12, 0), "boxes": [{"box": (-4, 12, -2, 4, 12, 4), "uv": (0, 22)}]},
    "leg_l": {"pivot": (2, 12, 0), "boxes": [{"box": (0, 12, -2, 4, 12, 4), "uv": (0, 22), "mirror": True}]},
}
def pillager(name):
    m = mc.material(["entity/illager/pillager.png"], alpha=True)
    return mc.Rig(name, ILLAGER, m, 64, 64, overlay_mat=m)
PIL = [pillager(f"Pillager{i}") for i in range(3)]

def hand_item(rig, part, item, f_show, f_hide=None, loc=(0, -1.5, -10.5), rot=(0, 0, 0)):
    item.parent = rig[part]; item.location = Vector(loc) * P; item.rotation_euler = [R(a) for a in rot]
    hide(item, 1, True); hide(item, f_show, False)
    if f_hide:
        hide(item, f_hide, True)

# items
EMER = [item_obj(f"Emerald{i}", "item/emerald.png") for i in range(3)]
BREAD1 = item_obj("Bread1", "item/bread.png", px_size=0.026)       # the bread she gives him
BREAD2 = item_obj("Bread2", "item/bread.png", px_size=0.026)       # the bread she brings at dusk
HALF_A = item_obj("HalfA", "item/bread.png", px_size=0.018)
HALF_B = item_obj("HalfB", "item/bread.png", px_size=0.018)
XBOWS = [item_obj(f"Xbow{i}", "item/crossbow_standby.png", px_size=0.03) for i in range(3)]
for i, xb in enumerate(XBOWS):
    hand_item(PIL[i], "arm_r", xb, 1, loc=(-6, -2, -10.5), rot=(-90, 0, 90))
VBREAD = [item_obj(f"VBread{i}", "item/bread.png", px_size=0.024) for i in range(4)]

# torches carried by the patrol (lights)
PTORCH, PTORCH_IT = [], []
for i in range(3):
    t = item_obj(f"PTorch{i}", "block/torch.png", px_size=0.03); PTORCH_IT.append(t)
    hand_item(PIL[i], "arm_l", t, 1, loc=(6, -2, -10.5), rot=(-20, 0, 0))
    l = mc.point_light((0, 0, 0), energy=60, color=(1.0, 0.6, 0.28), name=f"PTorchL{i}", size=0.1)
    l.parent = t; l.location = (0, -0.05, 0.3)
    PTORCH.append(l)

# ================================================================== lighting rig (sky follows his heart)
world = mc.sky(color=(0.47, 0.65, 1.0), strength=1.0)
bg = world.node_tree.nodes["Background"]
sun = mc.sun(rot=(48, 0, 150), energy=4.5, color=(1.0, 0.94, 0.82), name="Sun")
fill = mc.sun(rot=(70, 0, -30), energy=0.6, color=(0.7, 0.8, 1.0), name="SkyFill")
fill.data.use_shadow = False
sun.data.angle = R(5)
def sky_key(f, col, strength, sun_e, sun_col=None, sun_rot=None, interp_const=False):
    bg.inputs[0].default_value = (*mc.srgb(col), 1); bg.inputs[0].keyframe_insert("default_value", frame=f)
    bg.inputs[1].default_value = strength; bg.inputs[1].keyframe_insert("default_value", frame=f)
    sun.data.energy = sun_e; sun.data.keyframe_insert("energy", frame=f)
    fill.data.energy = 0.1 + strength * 0.6; fill.data.keyframe_insert("energy", frame=f)
    if sun_col:
        sun.data.color = mc.srgb(sun_col); sun.data.keyframe_insert("color", frame=f)
    if sun_rot:
        sun.rotation_euler = [R(a) for a in sun_rot]; sun.keyframe_insert("rotation_euler", frame=f)
CLEAR, GREY, DUSK, NIGHT, DAWN = (0.47, 0.65, 1.0), (0.56, 0.60, 0.68), (0.36, 0.32, 0.50), (0.11, 0.14, 0.27), (0.66, 0.70, 0.80)
sky_key(1, CLEAR, 1.0, 4.5, (1.0, 0.94, 0.82), (48, 0, 150))
sky_key(92, CLEAR, 1.0, 4.5)
sky_key(104, GREY, 0.8, 1.3, (0.85, 0.88, 0.95))          # the cloud has covered the whole sky
sky_key(360, GREY, 0.8, 1.3, (0.85, 0.88, 0.95), (48, 0, 150))
sky_key(361, (0.62, 0.46, 0.44), 0.8, 2.2, (1.0, 0.55, 0.32), (78, 0, 170))   # sunset, still overcast
sky_key(480, (0.56, 0.42, 0.44), 0.75, 1.8, (1.0, 0.5, 0.3), (80, 0, 170))
sky_key(481, DUSK, 0.75, 1.1, (0.6, 0.65, 1.0), (60, 0, 200))
sky_key(690, DUSK, 0.7, 1.0)
sky_key(691, NIGHT, 0.7, 1.1, (0.6, 0.7, 1.0), (55, 0, 120))   # rage: storm night (moonlit, readable)
sky_key(1140, NIGHT, 0.7, 1.1)
sky_key(1141, DAWN, 0.8, 1.5, (0.9, 0.9, 1.0), (62, 0, 150))     # dawn under clouds
sky_key(1262, DAWN, 0.8, 1.5, (0.9, 0.9, 1.0), (62, 0, 150))
sky_key(1292, CLEAR, 1.05, 4.6, (1.0, 0.9, 0.72), (52, 0, 150))  # he smiles: the sun comes out
sky_key(1320, CLEAR, 1.05, 4.6)

# ================================================================== camera
cam = mc.camera(lens=24)
cam.data.clip_start = 0.05
CUTS = []
def ck(f, loc, look, lens=None):
    prev = cam.rotation_euler.copy()
    cam.location = loc
    q = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", prev)          # euler-compatible: no 360-degree spins
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
def shot(f0, f1, a, la, b, lb, lens0=24, lens1=None):
    ck(f0, a, la, lens0); ck(f1, b, lb, lens1 or lens0); CUTS.append(f1)
SHAKES = []
def shake(f, n=6, amt=0.05):
    SHAKES.append((f, f + n, amt))

# ================================================================== STORY
# ---- initial placements
SQ = Vector((0.5, 0.5, 0))
root(hero, 1, loc=(1.5, -16, 0), yaw=180)            # coming up the path from the south, facing +Y (north)
rest_pose(hero, 1)
root(trader, 1, loc=(-1.0, 3.0, 0), yaw=0)              # behind the stall, facing the square
root(mom, 1, loc=(3.0, 1.6, 0), yaw=200)
root(baby, 1, loc=(2.2, 0.4, 0), yaw=150)
root(v3, 1, loc=(-2.6, -1.0, 0), yaw=60)
root(v4, 1, loc=(1.8, -2.4, 0), yaw=-30)
for i, p in enumerate(PIL):
    root(p, 1, loc=(30 + i, -30, 0), yaw=0)              # parked out of sight
    rest_pose(p, 1)
for v in (trader, mom, baby, v3, v4):
    rest_pose(v, 1)
for r_ in (hero, trader, mom, baby, v3, v4):
    hide(r_, 1, False)                                  # visible unless a later key hides them
mc.point_light((5.0, 7.0, 2.2), energy=90, color=(1.0, 0.7, 0.4), name="MomInterior", size=0.5)
for name in DOOR_OB:
    door_state(name, 1, True)                           # village doors stand open in the sunny morning
for i, e in enumerate(EMER):
    hand_item(hero, "arm_r", e, 1, loc=(-1 + i * 0.8, -2.2 - i * 0.5, -10.5 + i * 0.6), rot=(0, 0, 25 * i))
hand_item(hero, "arm_r", BREAD1, 330, 1106, loc=(-1, -2.5, -10.5), rot=(0, 0, 20))

# ---- S1 (1-120) the arrival. sunny, busy village -> everyone freezes and turns -> far down the path a still figure with
#      glowing eyes -> as he takes his first step, a cloud shadow sweeps from under his feet across the whole village
HERO_FAR = Vector((1.5, -16.0, 0))
shot(1, 40, (6.5, -7.5, 3.2), (0.2, 2.0, 0.8), (6.2, -7.2, 3.1), (0.2, 2.0, 0.8), 24)       # establishing, steady drift
for v, a, b in [(v3, (-2.6, -1.0, 0), (-1.7, -0.1, 0)), (v4, (1.8, -2.4, 0), (2.2, -1.4, 0))]:
    walk(v, 1, 26, a, b, 0, period=18, amp=22, arms=False)
baby.key(1, head=(0, 0, 0))
for f in (6, 16):                                        # the baby hops around her mother
    root(baby, f, loc=(2.2, 0.4, 0)); root(baby, f + 5, loc=(2.2, 0.4, 0.25)); root(baby, f + 10, loc=(2.2, 0.4, 0))
okey(trader["arms"], 4, rot=(-43, 0, 0)); okey(trader["arms"], 12, rot=(-70, 0, 0)); okey(trader["arms"], 20, rot=(-43, 0, 0))   # busy at the stall
for v in (trader, mom, baby, v3, v4):                    # f28: all at once they stop and turn to the path
    st = _root[v.name]; d = HERO_FAR - Vector(st["loc"])
    root(v, 28, yaw=st["yaw"]); v.key(28, head=(0, 0, 0))
    root(v, 34, yaw=math.degrees(math.atan2(d.x, -d.y))); v.key(34, head=(-6, 0, 0))
root(hero, 1, loc=HERO_FAR, yaw=180); rest_pose(hero, 1)
eyes(1, 14); eyeglow(1, 10)
shot(41, 90, (3.0, 0.6, 1.6), (1.5, -16.0, 1.3), (2.97, 0.4, 1.6), (1.5, -16.0, 1.3), 40)   # over their shoulders: the figure; the shadow races toward us
root(hero, 62, loc=HERO_FAR, yaw=180); rest_pose(hero, 62)
walk(hero, 62, 120, HERO_FAR, (1.0, -6.0, 0), 180, period=18, amp=26)
shot(91, 120, (1.4, -3.2, 0.7), (1.2, -10.0, 1.55), (1.32, -3.5, 0.68), (1.05, -7.5, 1.62), 22, 26)   # low angle: he walks in under the shadow
eyes(100, 9); eyes(118, 9)
# the cloud: an invisible sky plane whose shadow edge starts at his feet and sweeps north over the village
from mathutils import Euler
sd = Euler((R(48), 0, R(150))).to_matrix() @ Vector((0, 0, -1)); sd.normalize()   # the sun's direction during S1
CH = 28.0
cloud = link(bpy.data.objects.new("Cloud", bpy.data.meshes.new("CloudMesh")))
cloud.data.from_pydata([(-80, -140, 0), (80, -140, 0), (80, 0, 0), (-80, 0, 0)], [], [[0, 1, 2, 3]])
cloud.visible_camera = False; cloud.visible_glossy = False; cloud.visible_diffuse = False; cloud.visible_transmission = False
def cloud_edge(f, y_edge):
    cloud.location = Vector((0, y_edge, 0)) - sd * (CH / -sd.z)      # plane edge at height CH whose shadow lands on y_edge
    cloud.keyframe_insert("location", frame=f)
cloud_edge(1, -16.3); cloud_edge(62, -16.3); cloud_edge(98, 14.0)     # he stands in shade while the village is in sun
hide(cloud, 1, False); hide(cloud, 361, True)
# ---- S2 (121-240) the village sees him: screams, doors slam, the emeralds fall
shot(121, 150, (-1.35, 0.9, 1.35), (-1.0, 3.0, 1.55), (-1.33, 1.0, 1.35), (-1.0, 3.0, 1.55), 26)        # trader's face: he sees him
trader.key(121, head=(0, 0, 0)); trader.key(125, head=(-12, 0, 0)); trader.key(129, head=(-12, 0, 18)); trader.key(132, head=(-12, 0, -18))
okey(trader["arms"], 122, rot=(-43, 0, 0)); okey(trader["arms"], 127, rot=(-115, 0, 0))              # arms fly up in fright
walk(trader, 134, 150, (-1.0, 3.0, 0), (-4.5, 6.3, 0), 40, period=8, amp=40, arms=False)
hide(trader, 151, True)
shot(151, 176, (-4.4, 2.4, 1.2), (-4.5, 5.0, 1.0), (-4.4, 2.5, 1.2), (-4.5, 5.0, 1.0), 26)          # SLAM: trader's door
door("trader", 158, False, dur=3); shake(161, 4, 0.02)
walk(mom, 121, 170, (3.0, 1.6, 0), (5.5, 6.2, 0), 20, period=8, amp=40, arms=False)
walk(baby, 121, 150, (2.2, 0.4, 0), (4.8, 4.0, 0), 25, period=6, amp=40)
root(baby, 151, loc=(4.8, 6.0, 0)); hide(baby, 152, True); hide(mom, 171, True)
walk(v3, 121, 180, (-1.4, 0.2, 0), (-4.5, -3.5, 0), 120, period=8, amp=40, arms=False)
walk(v4, 121, 175, (2.4, -1.0, 0), (5.4, 6.4, 0), 30, period=8, amp=40, arms=False)
hide(v3, 181, True); hide(v4, 176, True)
shot(177, 200, (4.4, 1.6, 1.2), (5.5, 5.0, 1.0), (4.4, 1.7, 1.2), (5.5, 5.0, 1.0), 26)              # mother's door slams
door("mother", 182, False, dur=3); door("third", 192, False, dur=3); shake(185, 4, 0.02)
root(hero, 121, loc=(1.0, -6.0, 0)); walk(hero, 122, 166, (1.0, -6.0, 0), (0.8, -1.2, 0), 180, period=18, amp=22)
rest_pose(hero, 168, arm_r=(-40, 0, 0))                                 # still holding the emeralds out
shot(201, 240, (2.6, 1.3, 1.15), (0.8, -1.2, 1.45), (2.5, 1.1, 1.15), (0.8, -1.2, 1.5), 24, 28)       # alone in the square
hero.key(205, arm_r=(-40, 0, 0), head=(0, 0, 0)); hero.key(222, arm_r=(-8, 0, 0), head=(18, 0, 0))   # arm lowers, head drops
for i, e in enumerate(EMER):                                             # emeralds slip from his hand
    hide(e, 214 + i * 2, True)
    d = item_obj(f"EmDrop{i}", "item/emerald.png")
    hide(d, 1, True); hide(d, 214 + i * 2, False)
    base = Vector((0.3 + i * 0.15, -1.55, 0.72))
    okey(d, 214 + i * 2, loc=base, rot=(0, 0, 0))
    okey(d, 222 + i * 2, loc=base + Vector((0.1 * i, -0.1, -0.70)), rot=(80, 0, 30 * i))
eyes(222, 4); eyeglow(222, 2)

# ---- S3 (241-360) a little face at the window; she comes out with bread; her mother pulls her back
shot(241, 262, (4.55, 3.5, 1.45), (4.5, 5.1, 1.45), (4.55, 3.65, 1.45), (4.5, 5.1, 1.45), 30)            # baby peeks through glass
hide(baby, 241, False); root(baby, 241, loc=(4.5, 5.55, 0.7), yaw=0); rest_pose(baby, 241)
baby.key(250, head=(0, 0, -12)); baby.key(258, head=(0, 0, 8))
door("mother", 262, True, dur=5)
shot(263, 318, (1.2, -3.2, 1.6), (1.9, 2.0, 0.4), (1.25, -2.9, 1.55), (1.6, 1.0, 0.4), 20)           # she walks to him (from behind him)
root(hero, 263, loc=(0.8, -1.2, 0), yaw=200); rest_pose(hero, 263, head=(14, 0, 0))
b_bread_hold = item_obj("BabyBread1", "item/bread.png", px_size=0.026)
hand_item(baby, "arms", b_bread_hold, 263, 318, loc=(0, -6.5, -3.0), rot=(0, 0, 0))
walk(baby, 266, 304, (5.5, 5.4, 0), (1.25, -0.55, 0), 200, period=8, amp=34)
baby.key(306, head=(-22, 0, 0)); baby["arms"].rotation_euler.x = R(-43)
okey(baby["arms"], 300, rot=(-43, 0, 0)); okey(baby["arms"], 310, rot=(-95, 0, 0))            # lifts the bread up to him
hero.key(296, head=(14, 0, 0)); hero.key(306, head=(34, 0, 0))                               # looks down at her
shot(319, 360, (-0.9, -0.1, 0.65), (1.35, -0.55, 0.95), (-0.8, -0.15, 0.65), (1.35, -0.55, 0.95), 20)     # close: he takes the bread
hero.key(319, arm_r=(-10, 0, 0)); hero.key(328, arm_r=(-62, 0, -12), body=(10, 0, 0))
okey(baby["arms"], 332, rot=(-95, 0, 0)); okey(baby["arms"], 336, rot=(-43, 0, 0))
hide(mom, 336, False); walk(mom, 336, 350, (4.0, 3.6, 0), (1.85, -0.15, 0), 210, period=6, amp=42, arms=False)
okey(mom["arms"], 346, rot=(-43, 0, 0)); okey(mom["arms"], 351, rot=(-85, 0, 0))                 # reaches for her
root(baby, 351, loc=(1.25, -0.55, 0), yaw=-35); root(baby, 355, loc=(1.75, -0.4, 0.55), yaw=160)   # snatched up
walk(mom, 355, 360, (1.85, -0.15, 0), (2.4, 0.7, 0), 20, period=6, amp=42, arms=False)
root(baby, 360, loc=(2.3, 0.45, 0.55), yaw=20)
hero.key(352, head=(20, 0, 0), arm_r=(-45, 0, -6), body=(0, 0, 0))
hide(baby, 361, True); hide(mom, 361, True); door_state("mother", 361, False)

# ---- S4 (361-480) sunset: he sits alone on the knoll, his back to the village that shut him out, her bread in his hand;
#      at dusk she slips out with another (he faces away, so he cannot see what happens on the path)
HILL = Vector((0.5, -28.6, HILL_TOP))
root(hero, 361, loc=HILL + Vector((0, 0, -0.75)), yaw=0)
hero.key(361, leg_r=(-88, 0, 6), leg_l=(-88, 0, -6), body=(10, 0, 0), arm_r=(-50, 0, 10), arm_l=(-30, 0, 0), head=(26, 0, 0))
shot(361, 420, (1.9, -31.5, 3.6), (0.5, -28.6, 3.6), (1.8, -31.3, 3.6), (0.5, -28.6, 3.6), 26)   # front-3/4: he looks down at the bread, village behind him
hero.key(420, head=(30, 0, 0))
hide(baby, 421, False); root(baby, 421, loc=(1.5, -5.0, 0), yaw=0); rest_pose(baby, 421)
hand_item(baby, "arms", BREAD2, 421, 536, loc=(0, -6.5, -3.0))
walk(baby, 421, 480, (1.5, -5.0, 0), (2.0, -11.5, 0), 180, period=8, amp=34)
shot(421, 480, (2.9, -13.2, 0.55), (1.7, -7.5, 0.7), (2.85, -13.3, 0.55), (1.9, -10.0, 0.5), 26)      # dusk: she walks toward us with the bread

# ---- S5 (481-600) the path at dusk: torches crest the rise; the patrol grabs her; the bread falls
root(baby, 481, loc=(2.0, -11.5, 0), yaw=0)
walk(baby, 481, 506, (2.0, -11.5, 0), (2.0, -13.0, 0), 180, period=8, amp=34)
baby.key(508, head=(0, 0, 0)); baby.key(514, head=(-10, 0, 0))                 # freezes, looks up
for i, p in enumerate(PIL):
    for o in (p, XBOWS[i], PTORCH_IT[i]):
        hide(o, 1, True); hide(o, 481, False)
    walk(p, 481, 528, (0.8 + i * 1.1, -19.5 - (i % 2) * 0.6, 0), (1.2 + i * 0.6, -14.2 - (i % 2) * 0.5, 0), 0, period=12, amp=26)
shot(481, 530, (2.3, -10.2, 0.45), (2.0, -16.0, 1.2), (2.3, -10.4, 0.45), (2.0, -16.0, 1.2), 22)    # over her shoulder (low): torches approach
# grab: pillager 0 lifts her under his arm and they leave east
shot(531, 580, (0.0, -11.0, 1.8), (2.2, -13.8, 0.7), (0.1, -11.1, 1.8), (3.2, -13.5, 0.7), 24)
PIL[0].key(531, arm_l=(0, 0, 0)); PIL[0].key(538, arm_l=(-70, 0, -20))
BREAD_DROP = Vector((2.05, -13.25, 0.02))
hide(BREAD2, 536, True)
drop = item_obj("BreadDrop", "item/bread.png", px_size=0.026); hide(drop, 1, True); hide(drop, 536, False)
okey(drop, 536, loc=(2.0, -13.15, 0.35), rot=(0, 0, 10)); okey(drop, 544, loc=BREAD_DROP, rot=(88, 0, 25)); okey(drop, 1320, loc=BREAD_DROP, rot=(88, 0, 25))
root(baby, 538, loc=(2.0, -13.0, 0)); root(baby, 542, loc=(1.5, -13.7, 0.55), yaw=90, pitch=0)
for i, p in enumerate(PIL):
    walk(p, 542, 600, (1.2 + i * 0.6, -14.2 - (i % 2) * 0.5, 0), (9.0 + i * 0.7, -13.0 - (i % 2) * 0.6, 0), 270, period=12, amp=30)
walk(baby, 542, 600, (1.5, -13.7, 0.55), (8.7, -12.5, 0.55), 270, period=12, amp=40)
shot(581, 600, (2.6, -12.7, 0.35), BREAD_DROP + Vector((0, 0, 0.05)), (2.45, -12.85, 0.33), BREAD_DROP + Vector((0, 0, 0.05)), 32)   # the bread in the dirt
hide(baby, 601, True)
for i, p in enumerate(PIL):
    for o in (p, XBOWS[i], PTORCH_IT[i]):
        hide(o, 601, True)

# ---- S6 (601-690) he hears the horn, comes down, finds the bread; their torches far away
shot(601, 628, (1.4, -26.2, 3.4), (0.5, -28.6, 3.75), (1.35, -26.4, 3.4), (0.5, -28.6, 3.75), 28)
hero.key(601, head=(26, 0, 0)); hero.key(608, head=(0, 0, 0))                # the horn: he lifts his head...
root(hero, 608, yaw=0); root(hero, 620, yaw=160); hero.key(620, head=(-4, 0, 0))   # ...and turns back toward the village and the path
teleport(626, HILL + Vector((0, 0, 0.6)))
hide(hero, 627, True); hide(hero, 629, False)
root(hero, 629, loc=BREAD_DROP + Vector((0.2, -0.9, -0.02)), yaw=180); rest_pose(hero, 629, head=(30, 0, 0))
teleport(629, BREAD_DROP + Vector((0.2, -0.9, 0.6)))
shot(629, 665, (2.6, -12.2, 0.6), (2.1, -14.2, 1.0), (2.5, -12.35, 0.58), (2.1, -14.2, 0.95), 24)   # kneels, picks up the bread
hero.key(640, body=(32, 0, 0), arm_l=(-75, 0, 0), arm_r=(-30, 0, 0), head=(30, 0, 0))   # her first bread stays in his right hand
root(hero, 640, loc=BREAD_DROP + Vector((0.2, -0.75, 0.0)))
hide(drop, 650, True)
bread_h = item_obj("HeroBreadPick", "item/bread.png", px_size=0.026)
hand_item(hero, "arm_l", bread_h, 650, 1062, loc=(1, -2.5, -10.5), rot=(0, 0, -20))   # picks up the fallen bread with his left
hero.key(656, body=(0, 0, 0), arm_l=(-30, 0, 0), arm_r=(-30, 0, 0), head=(10, 0, 0))
root(hero, 656, loc=BREAD_DROP + Vector((0.2, -0.9, -0.02)), yaw=180)
root(hero, 664, yaw=90); hero.key(664, head=(-6, 0, 0))                     # turns toward their torches (east)
for i, p in enumerate(PIL):                                              # far: their torches moving east
    for o in (p, XBOWS[i], PTORCH_IT[i]):
        hide(o, 666, False)
    root(p, 666, loc=(15 + i * 0.8, -12.5 - i * 0.5, 0), yaw=270)
    walk(p, 666, 690, (15 + i * 0.8, -12.5 - i * 0.5, 0), (18 + i * 0.8, -12.3 - i * 0.5, 0), 270, period=12, amp=26)
shot(666, 690, (0.9, -14.95, 1.9), (16.5, -12.6, 1.2), (1.0, -14.9, 1.9), (16.8, -12.6, 1.2), 30)   # his POV over the shoulder
for i, p in enumerate(PIL):
    for o in (p, XBOWS[i], PTORCH_IT[i]):
        hide(o, 691, True)
FLASH_EXPO = []

# ---- S7 (691-780) the twist: eyes flare, the sky breaks, lightning
shot(691, 780, (3.7, -15.1, 0.5), (2.25, -14.15, 1.62), (3.4, -14.95, 0.55), (2.25, -14.15, 1.62), 20, 26)   # low angle on his face, slow push
root(hero, 691, loc=BREAD_DROP + Vector((0.2, -0.9, -0.02)), yaw=90); rest_pose(hero, 691, head=(-6, 0, 0), arm_r=(-30, 0, 0))
eyes(700, 6); eyes(708, 30); eyeglow(700, 3); eyeglow(708, 4)
hero.key(706, head=(-6, 0, 0), arm_r=(-30, 0, 0), arm_l=(0, 0, 0)); hero.key(720, head=(-14, 0, 0), arm_r=(-14, 0, -18), arm_l=(-14, 0, 18))
bolt(716, (-2.0, -10.5, 0.0), seed=1); shake(716, 6, 0.06)
bolt(748, (-4.0, -16.0, 0.0), seed=2); shake(748, 6, 0.05)

# ---- S8 (781-1020) the outpost: teleport in front of the cage; the arrow breaks; lightning; the bars
for i, p in enumerate(PIL):
    for o in (p, XBOWS[i], PTORCH_IT[i]):
        hide(o, 781, False)
    root(p, 781, loc=(OX + 1.5 + i * 1.3, OY - 2.0 - (i % 2) * 0.8, 0), yaw=210 + i * 25); rest_pose(p, 781)
hide(baby, 781, False); root(baby, 781, loc=CAGE_C + Vector((0, 0, 0)), yaw=0, pitch=0); rest_pose(baby, 781, head=(0, 0, 0))
baby.key(781, head=(10, 0, 0))
shot(781, 820, (OX - 7.5, OY - 9.0, 2.6), (OX + 0.5, OY + 1.0, 2.0), (OX - 7.2, OY - 8.6, 2.5), (OX + 0.5, OY + 1.0, 2.0), 22)   # wide: tower, cage, guards
bolt(786, (OX - 6, OY + 6, 0), seed=3); shake(786, 5, 0.04)
teleport(800, CAGE_C + Vector((0.0, -2.4, 0.8)))
root(hero, 801, loc=CAGE_C + Vector((0.0, -2.4, 0)), yaw=90); rest_pose(hero, 801, head=(0, 0, 0))
hide(hero, 781, True); hide(hero, 801, False)
for i, p in enumerate(PIL):
    p.key(806, head=(0, 0, 0))
    d = (CAGE_C + Vector((0, -2.4, 0))) - Vector(_root[p.name]["loc"]); root(p, 810, yaw=math.degrees(math.atan2(d.x, -d.y)))
shot(821, 860, (OX + 2.9, OY - 4.9, 1.0), (OX + 1.5, OY - 2.0, 1.4), (OX + 2.8, OY - 4.7, 1.0), (OX + 1.5, OY - 2.0, 1.4), 26)  # pillager aims
root(PIL[0], 821, loc=(OX + 1.5, OY - 2.0, 0), yaw=265)
PIL[0].key(821, arm_r=(0, 0, 0)); PIL[0].key(830, arm_r=(-90, 0, 10), arm_l=(-80, 0, -30))
arrow = item_obj("Arrow", "item/arrow.png", px_size=0.03)
hide(arrow, 1, True); hide(arrow, 840, False); hide(arrow, 848, True)
A0 = Vector((OX + 1.0, OY - 2.2, 1.4)); A1 = CAGE_C + Vector((0.15, -2.25, 1.3))
okey(arrow, 840, loc=A0, rot=(0, 90, 200)); okey(arrow, 847, loc=A1, rot=(0, 90, 200))
shot(861, 900, (OX + 0.9, OY - 3.9, 1.3), (OX - 1.0, OY - 2.4, 1.35), (OX + 0.85, OY - 3.8, 1.3), (OX - 1.0, OY - 2.4, 1.35), 26)   # it breaks on him; he does not flinch
burst(847, CAGE_C + Vector((0.12, -2.3, 1.3)), 10, "block/oak_planks.png", spread=0.6, up=1.2, size=0.04, life=16)
burst(862, CAGE_C + Vector((0.1, -2.6, 1.3)), 10, "block/oak_planks.png", spread=0.6, up=1.2, size=0.04, life=16)
hero.key(861, head=(0, 0, 25)); hero.key(870, head=(0, 0, 40)); hero.key(880, arm_r=(-170, 0, 0))
bolt(884, (OX + 1.5, OY - 2.0, 0), seed=4); shake(884, 6, 0.06)
kill(0, 886)
shot(901, 940, (OX + 0.6, OY - 8.2, 1.4), (OX + 2.5, OY - 2.6, 1.1), (OX + 0.7, OY - 8.0, 1.4), (OX + 2.5, OY - 2.6, 1.1), 22)    # the other two
bolt(906, (OX + 2.8, OY - 2.8, 0), seed=5); shake(906, 5, 0.05)
kill(1, 908)
bolt(920, (OX + 4.1, OY - 2.0, 0), seed=6); shake(920, 5, 0.05)
kill(2, 922)
hero.key(930, arm_r=(-10, 0, 0))
shot(941, 1020, (OX - 1.0, OY - 4.6, 0.8), (OX - 1.0, OY - 0.5, 1.2), (OX - 1.0, OY - 4.2, 0.8), (OX - 1.0, OY - 0.5, 1.1), 22)  # tears the bars out
root(hero, 941, loc=CAGE_C + Vector((0.0, -1.6, 0)), yaw=180)
hero.key(941, arm_r=(-10, 0, 0), arm_l=(0, 0, 0)); hero.key(952, arm_r=(-90, 0, 0), arm_l=(-90, 0, 0))
hero.key(964, arm_r=(-60, 0, -30), arm_l=(-60, 0, 30), body=(-8, 0, 0)); shake(964, 5, 0.03)
front = [b for b in BARS if abs(b.location.y - (CAGE_C.y - 1.0)) < 0.01]
for k, b in enumerate(front):
    okey(b, 963, loc=b.location.copy(), rot=(0, 0, 0))
    okey(b, 978, loc=CAGE_C + Vector((-3.2 - 0.7 * k, -1.6 - 0.5 * k, 0.03 + 0.02 * k)), rot=(90, 0, 40 + 25 * k))
root(baby, 975, loc=CAGE_C); walk(baby, 978, 1018, CAGE_C, CAGE_C + Vector((0, -1.1, 0)), 0, period=8, amp=34)
baby.key(1018, head=(-25, 0, 0))

# ---- S9 (1021-1140) she hugs him; he gives back her bread; they eat together; first smile. the storm calms
shot(1021, 1140, (OX - 3.9, OY - 2.1, 0.8), (OX - 1.0, OY - 1.35, 0.85), (OX - 3.6, OY - 2.0, 0.8), (OX - 1.0, OY - 1.35, 0.85), 26, 28)
hug_key = mc.point_light((OX - 2.2, OY - 2.8, 2.0), energy=0, color=(0.75, 0.82, 1.0), name="HugKey", size=1.0)
for ff, e in [(1020, 0), (1021, 180), (1140, 180), (1141, 0)]:
    hug_key.data.energy = e; hug_key.data.keyframe_insert("energy", frame=ff)
root(hero, 1021, loc=CAGE_C + Vector((0.0, -1.6, 0)), yaw=180); rest_pose(hero, 1021, head=(30, 0, 0))
root(baby, 1021, loc=CAGE_C + Vector((0.0, -1.05, 0)), yaw=0)
okey(baby["arms"], 1022, rot=(-43, 0, 0)); okey(baby["arms"], 1030, rot=(-80, 0, 0))   # hugs his legs
root(hero, 1040, loc=CAGE_C + Vector((0.0, -1.6, 0)))
hero.key(1044, body=(30, 0, 0), head=(20, 0, 0), arm_r=(-70, 0, -10), arm_l=(-70, 0, 10))
hero.key(1052, arm_l=(-82, 0, 10))                                        # gives her back the bread she dropped
hide(bread_h, 1062, True)
b_full = item_obj("BabyBreadBack", "item/bread.png", px_size=0.026)
hand_item(baby, "arms", b_full, 1062, 1108, loc=(0, -6.5, -3.0))
okey(baby["arms"], 1056, rot=(-80, 0, 0)); okey(baby["arms"], 1064, rot=(-60, 0, 0))
hero.key(1066, arm_l=(-40, 0, 0), arm_r=(-70, 0, -10))
hero.key(1078, arm_r=(-118, 0, -28))                                     # they eat together: he lifts her first bread
MOUTH = CAGE_C + Vector((0.0, -1.42, 1.5))
for f in (1082, 1090, 1098):
    burst(f, MOUTH, 5, "item/bread.png", spread=0.25, up=0.6, size=0.03, life=12)
okey(baby["arms"], 1080, rot=(-60, 0, 0)); okey(baby["arms"], 1086, rot=(-105, 0, 0))
for f in (1088, 1096):
    burst(f, CAGE_C + Vector((0.0, -1.15, 0.8)), 4, "item/bread.png", spread=0.2, up=0.5, size=0.025, life=10)
hero.key(1104, arm_r=(-55, 0, -10)); okey(baby["arms"], 1106, rot=(-60, 0, 0))
smile(1100, True); eyes(1095, 30); eyes(1110, 7); eyeglow(1110, 4)
sky_key(1100, NIGHT, 0.7, 1.1); sky_key(1138, (0.16, 0.19, 0.33), 0.8, 1.4)

# ---- S10 (1141-1320) dawn: the same path into the village, now carrying her. doors open, bread for him, the sun
hide(PIL[0], 1141, True)
root(hero, 1141, loc=(1.5, -12.0, 0), yaw=180); smile(1141, False); smile(1250, True)
walk(hero, 1141, 1210, (1.5, -12.0, 0), (1.0, -3.6, 0), 180, period=18, amp=24, carry=True)
hero.key(1141, arm_r=(-62, 0, 12), arm_l=(-62, 0, -12), head=(8, 0, 0), body=(0, 0, 0))
hero.key(1210, arm_r=(-62, 0, 12), arm_l=(-62, 0, -12), head=(8, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
hide(HALF_A, 1141, True)
for f in range(1141, 1212, 6):                           # she rides in his arms
    t = (f - 1141) / 70
    p = Vector((1.5, -12.0, 0)).lerp(Vector((1.0, -3.6, 0)), t * 0.85 + smooth(t) * 0.15)
    root(baby, f, loc=p + Vector((0, 0.40, 0.38)), yaw=180)
baby.key(1141, head=(-10, 0, 0))
shot(1141, 1200, (1.4, -2.2, 0.75), (1.1, -9.0, 1.55), (1.3, -2.6, 0.72), (1.05, -6.0, 1.62), 22, 26)   # mirror of S1b
door_state("mother", 1141, False); door_state("trader", 1141, False); door_state("third", 1141, False)
hide(mom, 1141, False); root(mom, 1141, loc=(5.5, 6.0, 0), yaw=180); rest_pose(mom, 1141)
door("mother", 1192, True, dur=6)
shot(1201, 1250, (0.2, -2.5, 1.2), (3.6, 2.6, 0.9), (0.25, -2.45, 1.2), (2.6, 0.0, 0.9), 22)          # mother runs out, takes her
walk(mom, 1198, 1225, (5.5, 5.3, 0), (2.3, -2.4, 0), 200, period=8, amp=42, arms=False)
root(baby, 1226, loc=(1.0, -3.2, 0.38), yaw=180); root(baby, 1234, loc=(2.0, -2.9, 0.0), yaw=200)
okey(mom["arms"], 1228, rot=(-43, 0, 0)); okey(mom["arms"], 1234, rot=(-70, 0, 0))
hero.key(1226, arm_r=(-62, 0, 12), arm_l=(-62, 0, -12)); hero.key(1236, arm_r=(0, 0, 0), arm_l=(0, 0, 0))
door("trader", 1232, True, dur=5); door("third", 1240, True, dur=5)
hide(trader, 1232, False); hide(v3, 1240, False); hide(v4, 1244, False)
walk(trader, 1236, 1270, (-4.5, 5.6, 0), (-0.3, -2.7, 0), 210, period=10, amp=30, arms=False)
walk(v3, 1242, 1272, (-4.2, -3.5, 0), (-0.5, -4.1, 0), 250, period=10, amp=30, arms=False)
walk(v4, 1246, 1276, (6.5, 4.0, 0), (2.7, -4.2, 0), 200, period=10, amp=30, arms=False)
for i, (v, t0) in enumerate([(trader, 1236), (v3, 1242), (v4, 1246), (mom, 1236)]):
    hand_item(v, "arms", VBREAD[i], t0, None, loc=(0, -6.5, -3.0))
    okey(v["arms"], t0 + 34, rot=(-43, 0, 0)); okey(v["arms"], t0 + 42, rot=(-90, 0, 0))   # each holds out bread
shot(1251, 1278, (1.3, -0.3, 1.05), (1.0, -3.6, 1.3), (1.28, -0.45, 1.05), (1.0, -3.6, 1.3), 28)   # they hold out bread to him
shot(1279, 1320, (1.15, -1.75, 1.45), (1.0, -3.6, 1.45), (1.14, -1.9, 1.45), (1.0, -3.6, 1.45), 24)   # final: his smile as the sun breaks through
root(hero, 1251, loc=(1.0, -3.6, 0), yaw=180); rest_pose(hero, 1251, head=(6, 0, 0))
hero.key(1290, head=(-8, 0, 0))
eyes(1260, 6); eyes(1300, 5)

# ================================================================== polish & render
mc.ease_all()
for a in (cam.animation_data.action, cam.data.animation_data.action):
    for fc in a.fcurves:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) in CUTS:
                k.interpolation = "CONSTANT"
for rg in [hero, baby, mom, trader, v3, v4] + PIL:
    ad = rg.root.animation_data
    if not ad or not ad.action:
        continue
    fcs = [fc for fc in ad.action.fcurves if fc.data_path in ("location", "rotation_euler")]
    snap = set()
    for fc in fcs:
        kps = fc.keyframe_points
        for a_, b_ in zip(kps[:-1], kps[1:]):
            dv = abs(b_.co.y - a_.co.y); gap = b_.co.x - a_.co.x
            if (fc.data_path == "location" and dv > 1.0 and gap > 8) or (fc.data_path == "rotation_euler" and dv > R(50) and gap > 12):
                snap.add(int(round(a_.co.x)))
    for fc in fcs:
        for k in fc.keyframe_points:
            if int(round(k.co.x)) in snap:
                k.interpolation = "CONSTANT"
for rg in [hero, baby, mom, trader, v3, v4] + PIL:
    for part in rg.parts.values():
        ob = part[0]; ad = ob.animation_data
        if not ad or not ad.action:
            continue
        fcs = [fc for fc in ad.action.fcurves if fc.data_path == "rotation_euler"]
        snap = set()
        for fc in fcs:
            kps = fc.keyframe_points
            for a_, b_ in zip(kps[:-1], kps[1:]):
                if b_.co.x - a_.co.x > 30 and abs(b_.co.y - a_.co.y) > R(20):
                    snap.add(int(round(a_.co.x)))
        for fc in fcs:
            for k in fc.keyframe_points:
                if int(round(k.co.x)) in snap:
                    k.interpolation = "CONSTANT"
# sky/sun keys at cut frames jump (no fades across cuts)
for a in bpy.data.actions:
    if a.name.startswith(("Sky", "Sun", "Background", "World", "Shader")) or "Sky" in a.name or "Sun" in a.name:
        for fc in a.fcurves:
            for k in fc.keyframe_points:
                if int(round(k.co.x)) in (360, 480, 690, 1140):
                    k.interpolation = "CONSTANT"
for fc in cam.animation_data.action.fcurves:
    if fc.data_path == "location":
        for (fs, fe, st) in SHAKES:
            n = fc.modifiers.new("NOISE"); n.scale = 2.5; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 0, 3

mc.setup_render(preview=PREVIEW, samples=40)
sc.view_settings.exposure = 0.0
for f in FLASHES:
    for ff, e in [(f - 1, 0.0), (f, 1.2), (f + 3, 0.0)]:
        sc.view_settings.exposure = e; sc.view_settings.keyframe_insert("exposure", frame=ff)
sc.render.use_motion_blur = not PREVIEW
sc.render.motion_blur_shutter = 0.3
try:
    sc.render.motion_blur_position = "START"
except Exception:
    pass
sc.frame_start, sc.frame_end = START, END
sc.frame_step = int(os.getenv("STEP") or 1)
bpy.ops.render.render(animation=True)
