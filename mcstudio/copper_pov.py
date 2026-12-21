"""Frozen Copper Golems - POV Minecraft short. 1080x1920, 30fps, 1080 frames (36 s).
First person: the player's own arms (black jacket, purple cuff, skin hands) mine into a sealed room,
find a fully oxidized copper golem STATUE frozen mid-wave, scrape it back to life with an axe
(the real game mechanic), earn its trust, then free its three friends. The smallest one sneezes.
Run: blender -b --python mcstudio/copper_pov.py -- START END
World: player looks +Y. Golem rigs face -Y (toward the player) at yaw 0. 1 block = 1 m.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Euler
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOTAL = 1080
START, END = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, TOTAL)
PREVIEW = os.getenv("PREVIEW") == "1"
random.seed(7)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 1, TOTAL
R = math.radians
P = mc.PX

def link(ob):
    sc.collection.objects.link(ob); return ob

# ================================================================== world
mc.BLOCKS.update({
    "moss": {"all": ("block/moss_block.png", None)},
    "tuff": {"all": ("block/tuff.png", None)},
    "ox_cut_copper": {"all": ("block/oxidized_cut_copper.png", None)},
    "copper_ore": {"all": ("block/copper_ore.png", None)},
})
AIR = set()
for y in range(-6, 0):                       # the player's mining tunnel
    for z in (0, 1):
        AIR.add((0, y, z))
for x in range(-2, 3):                       # room 1: the sealed copper room
    for y in range(1, 5):
        for z in range(0, 3):
            AIR.add((x, y, z))
for x in range(-1, 2):                       # room 2: the niche behind the back wall
    for y in range(6, 8):
        for z in (0, 1):
            AIR.add((x, y, z))
MINE = {"top": (0, 0, 1), "bot": (0, 0, 0), "btop": (0, 5, 1), "bbot": (0, 5, 0)}
B = {}
for x in range(-4, 5):
    for y in range(-7, 10):
        for z in range(-2, 5):
            p = (x, y, z)
            if p in AIR or p in MINE.values():
                continue
            h = (x * 73 + y * 31 + z * 17) % 23
            t = "stone"
            if h == 3: t = "tuff"
            if h == 7: t = "copper_ore"
            in_room1_shell = -3 <= x <= 3 and 0 <= y <= 5 and -1 <= z <= 3
            if in_room1_shell and z >= 0 and h in (1, 5, 9, 13, 18):
                t = "ox_cut_copper"          # an old copper room, long forgotten
            if z == -1 and ((-2 <= x <= 2 and 1 <= y <= 4) or (-1 <= x <= 1 and 6 <= y <= 7)):
                t = "moss" if h % 3 else "stone"
            B[p] = t
mc.voxels(B)

def cube(name, tex, center, size=1.0, alpha=False):
    me = bpy.data.meshes.new(name)
    s = size / P
    v, f, u = mc._box_mesh(name, -s / 2, -s / 2, -s / 2, s, s, s, 0, 0, 16, 16, 16, 64, 32)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = (float((i % 4) in (1, 2)), float((i % 4) in (2, 3)))
    me.materials.append(mc.material([tex], alpha=alpha))
    ob = link(bpy.data.objects.new(name, me)); ob.location = center
    return ob

def hide(thing, frame, hidden):
    obs = [thing.root] + [p[0] for p in thing.parts.values()] if isinstance(thing, mc.Rig) else [thing]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)

# the four mineable stone blocks, each with Minecraft's 10 crack stages
MINE_OB, CRACKS = {}, {}
for k, (x, y, z) in MINE.items():
    c = Vector((x + 0.5, y + 0.5, z + 0.5))
    MINE_OB[k] = cube("Mine_" + k, "block/stone.png", c)
    CRACKS[k] = [cube(f"Crack_{k}_{i}", f"block/destroy_stage_{i}.png", c, 1.004, alpha=True) for i in range(10)]
    for o in CRACKS[k]:                                    # cracks read as dark lines, like the game
        mt = o.data.materials[0].copy(); o.data.materials[0] = mt
        mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
        for l in list(mt.node_tree.links):
            if l.to_socket.name == "Base Color":
                mt.node_tree.links.remove(l)
    for o in CRACKS[k]:
        hide(o, 1, True)
    hide(MINE_OB[k], 1, False)

def mine(k, f0, f1):
    """crack stages spread over f0..f1, block gone at f1 with break particles."""
    st = CRACKS[k]
    for i, o in enumerate(st):
        fi = f0 + int(i * (f1 - f0) / 10)
        hide(o, fi, False); hide(o, f0 + int((i + 1) * (f1 - f0) / 10), True)
    hide(MINE_OB[k], f1, True)
    x, y, z = MINE[k]
    burst(f1, (x + 0.5, y + 0.3, z + 0.5), 14, "block/stone.png", spread=0.9, up=1.6, size=0.085, life=26)

# ================================================================== particles & sprites
def burst(frame, origin, n, tex, spread=1.0, up=2.5, size=0.09, life=24, tint=None, emission=0.0, gravity=4.9,
          vel_bias=(0, 0, 0), floor=0.0):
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
        vel = Vector((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up)) + Vector(vel_bias)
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

def sprite(tex, size_px, name, tint=None, emission=0.0):
    """vertical quad facing -Y (toward the player)."""
    m = mc.material([tex], alpha=True, tint=tint, emission=emission)
    s = size_px * P
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-s / 2, 0, -s / 2), (s / 2, 0, -s / 2), (s / 2, 0, s / 2), (-s / 2, 0, s / 2)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def cross_sprite(tex, size_px, name):
    m = mc.material([tex], alpha=True)
    s = size_px * P
    V, F = [], []
    for a in (45, 135):
        c, si = math.cos(R(a)) * s / 2, math.sin(R(a)) * s / 2
        n = len(V); V += [(-c, -si, 0), (c, si, 0), (c, si, s), (-c, -si, s)]; F.append([n, n + 1, n + 2, n + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def hearts(f, origin, n=3):
    for i in range(n):
        h = sprite("particle/heart.png", 2.2, "heart")
        o0 = Vector(origin) + Vector((random.uniform(-0.18, 0.18), -0.05, random.uniform(0, 0.1)))
        fs = f + i * 4
        h.scale = (0, 0, 0); h.keyframe_insert("scale", frame=fs - 1)
        for k, (dz, s) in enumerate([(0, 1.0), (0.12, 1.1), (0.24, 1.0), (0.34, 0.7), (0.42, 0.0)]):
            h.location = o0 + Vector((0, 0, dz)); h.scale = (s,) * 3
            h.keyframe_insert("location", frame=fs + k * 6); h.keyframe_insert("scale", frame=fs + k * 6)

for cx, cy, cz in [(-1.7, 4.6, 2.0), (2.6, 4.5, 0.0), (-1.8, 1.2, 0.0), (2.5, 1.3, 2.0), (-0.8, 7.6, 1.0)]:
    cw = cross_sprite("block/cobweb.png", 16, "Cobweb"); cw.location = (cx, cy, cz)

# ================================================================== copper golem (official Bedrock geometry, Mojang bedrock-samples)
def _bed(origin, size, uv, inflate=0.0):
    bx, by, bz = origin; w, h, d = size
    return {"box": (bx, 24 - (by + h), bz, w, h, d), "uv": uv}
COPPER = {
    "body": {"pivot": (0, 19, 0), "boxes": [_bed((-4, 5, -3), (8, 6, 6), (0, 15))]},
    "head": {"pivot": (0, 13, 0), "parent": "body", "boxes": [_bed((-4, 11, -5), (8, 5, 10), (0, 0)), _bed((-1, 10, -6), (2, 3, 2), (56, 0)),
                                                              _bed((-1, 16, -1), (2, 4, 2), (37, 8)), _bed((-2, 20, -2), (4, 4, 4), (37, 0))]},
    "arm_r": {"pivot": (-4, 13, 0), "parent": "body", "boxes": [_bed((-7, 2, -2), (3, 10, 4), (36, 16))]},
    "arm_l": {"pivot": (4, 13, 0), "parent": "body", "boxes": [_bed((4, 2, -2), (3, 10, 4), (50, 16))]},
    "leg_r": {"pivot": (-2, 19, 0), "boxes": [_bed((-3.9, 0, -1.99), (4, 5, 4), (0, 27))]},
    "leg_l": {"pivot": (2, 19, 0), "boxes": [_bed((-0.1, 0, -2), (4, 5, 4), (16, 27))]},
}
STAGES = ["oxidized", "weathered", "exposed", None]

def golem_material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]
    def tex(p):
        t = N.new("ShaderNodeTexImage"); t.image = mc._img(p); t.interpolation = "Closest"; return t
    def val(v):
        n = N.new("ShaderNodeValue"); n.outputs[0].default_value = v; return n
    col = tex("entity/copper_golem/copper_golem_oxidized.png").outputs["Color"]
    facs = []
    for st in ("weathered", "exposed", None):
        t = tex(f"entity/copper_golem/copper_golem_{st}.png" if st else "entity/copper_golem/copper_golem.png")
        mx = N.new("ShaderNodeMixRGB"); fv = val(0.0)
        L.new(fv.outputs[0], mx.inputs[0]); L.new(col, mx.inputs[1]); L.new(t.outputs["Color"], mx.inputs[2])
        col = mx.outputs[0]; facs.append(fv)
    L.new(col, bsdf.inputs["Base Color"])
    eyes = tex("entity/copper_golem/copper_golem_eyes.png"); ev = val(0.0)
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    L.new(eyes.outputs["Alpha"], mul.inputs[0]); L.new(ev.outputs[0], mul.inputs[1])
    L.new(eyes.outputs["Color"], bsdf.inputs["Emission Color"]); L.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    rough = val(0.92); metal = val(0.15)
    L.new(rough.outputs[0], bsdf.inputs["Roughness"]); L.new(metal.outputs[0], bsdf.inputs["Metallic"])
    return m, {"f": facs, "eye": ev, "rough": rough, "metal": metal}

def vkey(node, f, v):
    node.outputs[0].default_value = v; node.outputs[0].keyframe_insert("default_value", frame=f)

class Golem:
    def __init__(self, name, scale=1.0):
        self.mat, self.s = golem_material(name + "_mat")
        self.rig = mc.Rig(name, COPPER, self.mat, 64, 64, scale=scale)
        self.name = name
        self.stage_now = 0
        head = self.rig["head"]
        self.lids = []
        for x0, x1 in ((-3, -1), (1, 3)):            # eyelids: forehead-coloured, hang from the top of each eye
            me = bpy.data.meshes.new(name + "_lid")
            me.from_pydata([(x0 * P, 0, -2 * P), (x1 * P, 0, -2 * P), (x1 * P, 0, 0), (x0 * P, 0, 0)], [], [[0, 1, 2, 3]])
            uv = me.uv_layers.new(name="UV")
            for i in range(4):
                uv.data[i].uv = (13.5 / 64, 1 - 11.5 / 64)
            me.materials.append(self.mat)
            o = link(bpy.data.objects.new(name + "_lid", me)); o.parent = head
            o.location = (0, -5.06 * P, 3 * P)          # head pivot is at bedrock y 11; eyes span y 12..14
            self.lids.append(o)
        self.lid_v = 0.0
        self.setlid(1, 0.0)
        for i in range(3):
            vkey(self.s["f"][i], 1, 0.0)
        vkey(self.s["eye"], 1, 0.0); vkey(self.s["rough"], 1, 0.92); vkey(self.s["metal"], 1, 0.15)

    def __getitem__(self, k):
        return self.rig[k]

    def key(self, f, **kw):
        self.rig.key(f, **kw)

    def lids_to(self, f, v):
        for o in self.lids:
            o.scale = (1, 1, max(0.001, v)); o.keyframe_insert("scale", frame=f)

    def setlid(self, f, v):
        self.lid_v = v; self.lids_to(f, v)

    def blink(self, f):
        self.lids_to(f - 1, self.lid_v); self.lids_to(f + 1, 1.0); self.lids_to(f + 3, 1.0); self.lids_to(f + 6, self.lid_v)

    def scrape_to(self, f, stage, dur=6):
        """advance oxidation stage (0 oxidized .. 3 polished) between f and f+dur."""
        for i in range(3):
            vkey(self.s["f"][i], f, 1.0 if i < self.stage_now else 0.0)
            vkey(self.s["f"][i], f + dur, 1.0 if i < stage else 0.0)
        r0, r1 = [0.92, 0.8, 0.62, 0.38][self.stage_now], [0.92, 0.8, 0.62, 0.38][stage]
        m0, m1 = [0.15, 0.3, 0.45, 0.65][self.stage_now], [0.15, 0.3, 0.45, 0.65][stage]
        vkey(self.s["rough"], f, r0); vkey(self.s["rough"], f + dur, r1)
        vkey(self.s["metal"], f, m0); vkey(self.s["metal"], f + dur, m1)
        self.stage_now = stage

    def eyes_on(self, f, dur=8, strength=5.0):
        vkey(self.s["eye"], f, 0.0); vkey(self.s["eye"], f + 3, strength * 1.6); vkey(self.s["eye"], f + dur, strength)

    def chest(self):
        return self.rig.root.matrix_world @ Vector((0, -0.22, 0.5))

_root = {}
def root(g, f, loc=None, yaw=None, pitch=None, roll=None):
    rig = g.rig
    st = _root.setdefault(rig.name, {"loc": Vector((0, 0, 0)), "yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    if loc is not None: st["loc"] = Vector(loc)
    if yaw is not None: st["yaw"] = yaw
    if pitch is not None: st["pitch"] = pitch
    if roll is not None: st["roll"] = roll
    rig.root.location = st["loc"]; rig.root.keyframe_insert("location", frame=f)
    rig.root.rotation_euler = (R(st["pitch"]), R(st["roll"]), R(st["yaw"])); rig.root.keyframe_insert("rotation_euler", frame=f)

def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)

def walk(g, f0, f1, p0, p1, yaw, period=10, amp=30, bob=0.03):
    step = max(2, period // 4)
    frames = list(range(f0, f1, step)) + [f1]
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = max(0.0, min(1.0, t / 0.2, (1 - t) / 0.2))
        pos = Vector(p0).lerp(Vector(p1), t * 0.8 + smooth(t) * 0.2)
        ph = (f - f0) / period * 2 * math.pi
        pos.z = Vector(p0).z + abs(math.sin(ph)) * bob * k
        s = math.sin(ph) * amp * k
        root(g, f, loc=pos, yaw=yaw + math.sin(ph) * 4 * k)
        g.key(f, leg_r=(s, 0, 0), leg_l=(-s, 0, 0), body=(3 * k, 0, math.sin(ph) * 3 * k))

def hop(g, f, h=0.14, n=1, gap=8):
    st = _root[g.rig.name]; base = Vector(st["loc"])
    for i in range(n):
        fi = f + i * gap
        root(g, fi, loc=base)
        root(g, fi + gap // 2, loc=base + Vector((0, 0, h)))
        g.key(fi + gap // 2, leg_r=(-20, 0, 0), leg_l=(-20, 0, 0))
        root(g, fi + gap, loc=base)
        g.key(fi + gap, leg_r=(0, 0, 0), leg_l=(0, 0, 0))

def wave(g, f0, f1, side="r", period=14):
    arm = "arm_r" if side == "r" else "arm_l"; sg = 1 if side == "r" else -1
    f = f0
    while f <= f1:
        ph = (f - f0) / period * 2 * math.pi
        g.key(f, **{arm: (-10, sg * (152 + 16 * math.sin(ph)), 0)})
        f += 3

def tremble(g, f0, f1):
    for f in range(f0, f1, 3):
        root(g, f, roll=random.uniform(-2.5, 2.5))
    root(g, f1, roll=0)

# ---- cast
G1 = Golem("G1")
G2 = Golem("G2")
G3 = Golem("G3")
G4 = Golem("G4", scale=0.78)
GOLEMS = [G1, G2, G3, G4]

# antenna cobweb on the hero statue: it has been here a long time
web = cross_sprite("block/cobweb.png", 9, "AntennaWeb"); web.parent = G1["head"]; web.location = (0.03, 0, 10 * P)

# ================================================================== player: camera + first-person arms
cam = mc.camera(lens=22)
cam.data.clip_start = 0.02
CUTS = []
def ck(f, loc, look, lens=None):
    mc.cam_key(cam, f, loc, look, lens)

def skin_image():
    W = 64
    img = bpy.data.images.new("PlayerArms", W, W, alpha=True)
    px = [0.0] * (W * W * 4)
    rnd = random.Random(3)
    def put(x, y, c):
        i = ((W - 1 - y) * W + x) * 4
        n = rnd.uniform(-0.025, 0.025)
        px[i:i + 4] = [max(0, min(1, c[0] + n)), max(0, min(1, c[1] + n)), max(0, min(1, c[2] + n)), 1.0]
    JACKET = (0.10, 0.09, 0.12); JACKET2 = (0.16, 0.14, 0.19); CUFF = (0.45, 0.25, 0.72); SKIN = (0.86, 0.66, 0.53)
    for (u, v) in ((40, 16), (32, 48)):
        for x in range(u, u + 16):
            for y in range(v, v + 16):
                yy = y - v
                if yy < 4:                     # top (shoulder) black, bottom (hand) skin
                    c = SKIN if x >= u + 8 else JACKET
                elif yy < 12:
                    c = JACKET2 if (x + yy) % 5 == 0 else JACKET
                elif yy == 12:
                    c = CUFF
                else:
                    c = SKIN
                put(x, y, c)
    img.pixels = px
    img.pack()
    m = bpy.data.materials.new("ArmsMat"); m.use_nodes = True
    nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.interpolation = "Closest"
    b = nt.nodes["Principled BSDF"]; nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    return m
ARM_MAT = skin_image()

def arm_obj(name, uv, toward):
    me = bpy.data.meshes.new(name)
    v, f, u = mc._box_mesh(name, -2, -2, 0, 4, 4, 12, uv[0], uv[1], 4, 12, 4, 64, 64)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = u[i]
    me.materials.append(ARM_MAT)
    o = link(bpy.data.objects.new(name, me))
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(toward).normalized().to_track_quat("Z", "Y")
    o.scale = (0.55, 0.55, 0.55)                       # first-person arms are drawn smaller than world scale
    return o

def item_obj(name, tex, px_size=0.034, grip=None):
    """Minecraft held item: every opaque pixel extruded one pixel thick."""
    img = mc._img(tex)
    W, H = img.size
    pix = list(img.pixels)
    opaque = []
    for py in range(H):
        for pxx in range(W):
            i = ((H - 1 - py) * W + pxx) * 4
            if pix[i + 3] > 0.5:
                opaque.append((pxx, py))
    if grip is None:
        grip = max(opaque, key=lambda q: q[1] - q[0])          # bottom-left end of the handle
    gx, gy = grip
    V, F, U = [], [], []
    s = px_size
    for (pxx, py) in opaque:
        x0 = (pxx - gx - 0.5) * s; z0 = (gy - py - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(V); V += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc])
            U += [((pxx + 0.5) / W, 1 - (py + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.5))
    o = link(bpy.data.objects.new(name, me))
    top = min(opaque, key=lambda q: q[1])
    o["top_local"] = ((top[0] - gx) * s, 0.0, (gy - top[1]) * s)
    return o

def orient(shaft, normal):
    S = Vector(shaft).normalized(); N = Vector(normal).normalized()
    S = (S - S.dot(N) * N).normalized()
    Pp = N.cross(S).normalized()
    X = (S + Pp).normalized(); Z = (S - Pp).normalized()
    Y = Z.cross(X).normalized()
    return Matrix((X, Y, Z)).transposed().to_euler()

def hand(name, toward_shoulder, uv):
    h = bpy.data.objects.new(name, None); link(h); h.parent = cam
    a = arm_obj(name + "_arm", uv, toward_shoulder); a.parent = h
    return h

HR = hand("HandR", (0.14, -0.32, 0.62), (40, 16))
HL = hand("HandL", (-0.12, -0.32, 0.62), (32, 48))
PICK = item_obj("Pickaxe", "item/iron_pickaxe.png"); AXE = item_obj("Axe", "item/iron_axe.png")
TORCH = item_obj("Torch", "block/torch.png", px_size=0.032)
for it in (PICK, AXE):
    it.parent = HR; it.location = (0.018, -0.04, 0.079); it.rotation_euler = orient((-0.30, 0.72, -0.55), (0.62, 0.05, 0.78))
TORCH.parent = HL; TORCH.location = (0.0, 0.0, -0.02); TORCH.rotation_euler = orient((0.06, 0.95, -0.25), (0.0, 0.25, 0.97))
flame = mc.point_light((0, 0, 0), energy=16, color=(1.0, 0.68, 0.36), name="TorchLight", size=0.06)
flame.parent = TORCH; flame.location = Vector(TORCH["top_local"]) + Vector((0, -0.06, 0.0))
fcv = flame.data.animation_data_create()
flame.data.keyframe_insert("energy", frame=1)
for fc_ in flame.data.animation_data.action.fcurves:
    nm = fc_.modifiers.new("NOISE"); nm.scale = 6; nm.strength = 2.5
glow = mc.point_light((0, 0, 0), energy=4, color=(0.75, 0.8, 1.0), name="ArmFill", size=0.4); glow.parent = cam; glow.location = (0.0, 0.05, 0.1)

REST_R, REST_L = Vector((0.25, -0.33, -0.78)), Vector((-0.27, -0.36, -0.74))
DOWN = Vector((0, -0.75, 0.1))
def hk(h, f, loc, rot=(0, 0, 0)):
    h.location = loc; h.keyframe_insert("location", frame=f)
    h.rotation_euler = [R(a) for a in rot]; h.keyframe_insert("rotation_euler", frame=f)

def held(f, item):
    for it in (PICK, AXE):
        hide(it, f, it is not item)

def swing(f, period=10, base=None):
    b = Vector(base or REST_R)
    hk(HR, f, b)
    hk(HR, f + int(period * 0.25), b + Vector((0.0, 0.03, 0.03)), (14, 0, 4))
    hk(HR, f + int(period * 0.55), b + Vector((-0.05, -0.11, -0.10)), (-52, 0, -6))
    hk(HR, f + period, b)

def swap(f, item, base=None):
    b = Vector(base or REST_R)
    hk(HR, f, b); hk(HR, f + 6, b + DOWN, (25, 0, 0)); held(f + 6, item); hk(HR, f + 12, b)

def scrape(f, base=None):
    """axe stroke diagonally across the statue: wind up right, cut down-left, return."""
    b = Vector(base or REST_R)
    hk(HR, f, b)
    hk(HR, f + 5, b + Vector((0.06, 0.08, 0.02)), (18, 0, 22))
    hk(HR, f + 9, b + Vector((-0.08, -0.08, -0.12)), (-40, 0, -18))
    hk(HR, f + 13, b + Vector((-0.12, -0.12, -0.10)), (-30, 0, -24))
    hk(HR, f + 20, b)

# ================================================================== story
# -- initial state
root(G1, 1, loc=(0.5, 2.2, 0.0), yaw=0, pitch=0, roll=0)
G1.key(1, head=(0, 0, 8), body=(0, 0, 0), arm_r=(-10, 150, 0), arm_l=(0, 0, 4), leg_r=(0, 0, 0), leg_l=(0, 0, 0))   # frozen mid-wave
root(G2, 1, loc=(0.02, 6.95, 0.0), yaw=-38, pitch=0, roll=0)
G2.key(1, head=(4, 0, -10), body=(0, 0, 0), arm_r=(-62, 0, 30), arm_l=(-62, 0, -34), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(G3, 1, loc=(1.02, 6.95, 0.0), yaw=38, pitch=0, roll=0)
G3.key(1, head=(4, 0, 10), body=(0, 0, 0), arm_r=(-62, 0, 34), arm_l=(-62, 0, -30), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(G4, 1, loc=(0.52, 6.55, 0.0), yaw=0, pitch=0, roll=0)
G4.key(1, head=(6, 0, 0), body=(0, 0, 0), arm_r=(-20, 0, 25), arm_l=(-20, 0, -25), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
for g in GOLEMS:
    g.setlid(1, 0.0)
held(1, PICK); hide(TORCH, 1, False)
hk(HR, 1, REST_R); hk(HL, 1, REST_L)

# -- S1 (1-62) hook: mine the stone at eye level; torchlight finds a green statue waving in the dark
ck(1, (0.5, -0.82, 1.62), (0.5, 1.0, 1.30), 22); ck(44, (0.5, -0.80, 1.62), (0.5, 1.0, 1.28)); ck(62, (0.5, -0.66, 1.62), (0.5, 1.0, 1.22))
for f in (2, 12, 22, 32):
    swing(f)
mine("top", 4, 42)
hk(HL, 44, REST_L); hk(HL, 58, REST_L + Vector((0.05, 0.08, -0.05)))          # lifts the torch to see

# -- S2 (63-180) mine the block below, step inside, torch close: cobwebs, cold, motionless
ck(72, (0.5, -0.66, 1.61), (0.5, 0.6, 0.65)); ck(88, (0.5, -0.66, 1.60), (0.5, 0.6, 0.6))
for f in (64, 75):
    swing(f, period=10)
mine("bot", 64, 86)
for i, f in enumerate(range(92, 131, 8)):                                  # walk in through the hole
    t = (f - 92) / 38
    y = -0.66 + (0.45 + 0.66) * smooth(min(1, t))
    ck(f, (0.5, y, 1.60 + (0.03 if i % 2 else -0.01)), (0.5, 2.2, 0.62))
ck(131, (0.5, 0.45, 1.60), (0.5, 2.2, 0.62), 22)
ck(180, (0.5, 0.55, 1.50), (0.5, 2.2, 0.62), 22)
hk(HL, 92, REST_L + Vector((0.05, 0.08, -0.05)))
hk(HL, 140, REST_L + Vector((0.12, 0.10, -0.16)))                            # torch reaches toward the statue
hk(HL, 178, REST_L + Vector((0.12, 0.10, -0.16)))

# -- S3 (181-330) the axe: scrape the green off, layer by layer
ck(181, (0.5, 0.56, 1.46), (0.5, 2.2, 0.58), 22); ck(330, (0.5, 0.64, 1.42), (0.5, 2.2, 0.60), 22)
hk(HL, 186, REST_L + Vector((-0.04, -0.02, 0.02)))
swap(182, AXE)
for i, f in enumerate((205, 245, 285)):
    scrape(f)
    c = (0.5, 1.82, 0.62 - i * 0.08)
    G1.scrape_to(f + 9, i + 1, dur=6)
    burst(f + 9, c, 10, "block/oxidized_copper.png", spread=0.5, up=1.2, size=0.045, life=22, vel_bias=(0, -0.6, 0))
    root(G1, f + 8, roll=0); root(G1, f + 10, roll=1.8 * (-1) ** i); root(G1, f + 16, roll=0)
for f, loc, s in [(214, (0.03, 0, 10 * P), 1.0), (222, (0.03, -0.2, 0.0), 0.8), (232, (0.03, -0.3, -0.5), 0.0)]:   # web falls off
    web.location = loc; web.scale = (s,) * 3
    web.keyframe_insert("location", frame=f); web.keyframe_insert("scale", frame=f)

# -- S4 (331-420) it wakes: eyes light, double blink, looks up at you, finishes the wave
CUTS.append(330)
ck(331, (0.5, 0.92, 1.12), (0.5, 2.2, 0.80), 26); ck(420, (0.5, 1.02, 1.10), (0.5, 2.2, 0.82), 26)
hk(HR, 331, REST_R + Vector((0.04, -0.10, 0.0)), (10, 0, 0))                 # axe resting low at the edge of frame
hk(HL, 331, REST_L + Vector((0.02, 0.0, 0.0)))
G1.eyes_on(338)
G1.blink(352); G1.blink(362)
G1.key(338, head=(0, 0, 8)); G1.key(372, head=(-18, 0, 4)); G1.key(384, head=(-20, 0, 0))
G1.key(380, arm_r=(-10, 150, 0))
wave(G1, 384, 418)
G1.key(420, arm_r=(-10, 150, 0))

# -- S5 (421-540) a huge hand holding an axe: it panics and hides; you put the axe away and offer an open hand
CUTS.append(420)
ck(421, (0.5, 0.50, 1.48), (0.5, 2.2, 0.62), 22); ck(452, (0.5, 0.50, 1.48), (0.5, 2.2, 0.62), 22)
ck(488, (0.5, 0.60, 1.24), (0.5, 2.08, 0.45), 22); ck(540, (0.5, 0.62, 1.23), (0.5, 2.08, 0.45), 22)
hk(HR, 421, REST_R + Vector((0.04, -0.10, 0.0)), (10, 0, 0))
hk(HR, 427, REST_R + Vector((0.0, 0.02, -0.02)), (-8, 0, 0))                # the axe comes up into view...
root(G1, 428, loc=(0.5, 2.2, 0.0))
G1.key(428, head=(-20, 0, 0), arm_r=(-10, 150, 0), arm_l=(0, 0, 4), body=(0, 0, 0))
root(G1, 433, loc=(0.5, 2.36, 0.10)); root(G1, 438, loc=(0.5, 2.42, 0.0))   # ...it jumps back
G1.key(436, head=(8, 0, 0), body=(-8, 0, 0), arm_r=(-150, 0, -24), arm_l=(-150, 0, 24))   # hides its face
G1.setlid(436, 1.0)
tremble(G1, 440, 500)
hk(HR, 452, REST_R + Vector((0.0, 0.02, -0.02)), (-8, 0, 0))
hk(HR, 466, REST_R + DOWN, (25, 0, 0)); held(466, None)                      # axe away
hk(HR, 476, REST_R + DOWN + Vector((-0.1, 0, 0)), (20, 0, 0))
hk(HL, 470, REST_L + Vector((-0.04, -0.02, 0.03)))

# -- S6 (541-630) it peeks, blinks, steps closer, and hugs your finger
hearts(618, (0.5, 1.70, 1.12))
ck(541, (0.5, 0.58, 1.26), (0.5, 2.06, 0.42), 22); ck(630, (0.5, 0.60, 1.28), (0.5, 1.95, 0.40), 22)
G1.key(541, head=(8, 0, 0), body=(-8, 0, 0), arm_r=(-150, 0, -24), arm_l=(-150, 0, 24))
G1.key(556, arm_l=(-40, 0, 10), head=(0, 0, -6), body=(-3, 0, 0))          # one arm lowers: a peek
G1.setlid(552, 0.0)
G1.blink(566)
G1.key(578, arm_r=(-150, 0, -24)); G1.key(588, arm_r=(-10, 0, -4), arm_l=(-6, 0, 4), head=(-14, 0, 12), body=(0, 0, 0))
walk(G1, 596, 612, (0.5, 2.42, 0.0), (0.5, 1.86, 0.0), 0, period=8, amp=26)
G1.key(612, head=(-24, 0, 0), arm_r=(-10, 0, -4), arm_l=(-6, 0, 4), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
G1.key(620, arm_r=(-72, 0, 38), arm_l=(-72, 0, -38), body=(7, 0, 0), head=(-6, 0, 0))   # hug
G1.setlid(616, 0.0); G1.setlid(622, 0.75)                                    # happy squint
G1.key(630, arm_r=(-74, 0, 40), arm_l=(-74, 0, -40), body=(8, 0, 0), head=(-4, 0, 3))

# -- S7 (631-760) it remembers something, turns, leads you to the back wall; you dig
ck(631, (0.5, 0.60, 1.28), (0.5, 1.95, 0.40), 22)
ck(652, (0.5, 0.62, 1.28), (0.5, 2.2, 0.5), 22)
ck(664, (0.5, 0.75, 1.60), (0.5, 4.6, 0.75), 22)
for i, f in enumerate(range(670, 711, 8)):
    t = (f - 670) / 40
    ck(f, (0.5, 0.75 + (3.05 - 0.75) * smooth(t), 1.60 + (0.03 if i % 2 else -0.01)), (0.5, 4.7, 0.7))
ck(712, (0.5, 3.05, 1.60), (0.5, 4.7, 0.55))
ck(726, (0.5, 3.05, 1.62), (0.5, 5.4, 0.95))
ck(760, (0.5, 3.1, 1.62), (0.5, 5.4, 0.9))
G1.key(634, arm_r=(-10, 0, -4), arm_l=(-6, 0, 4), body=(0, 0, 0), head=(-20, 0, 0))
G1.setlid(636, 0.0)
G1.key(644, head=(-8, 0, 60)); G1.key(650, head=(-8, 0, 62))               # remembers: snaps toward the back wall
G1.blink(648)
root(G1, 650, loc=(0.5, 1.86, 0.0), yaw=0); root(G1, 660, yaw=180)
G1.key(660, head=(-8, 0, 0))
walk(G1, 662, 704, (0.5, 1.86, 0.0), (0.95, 4.25, 0.0), 180, period=8, amp=30)
G1.key(706, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0))
G1.key(708, arm_r=(-10, 0, -4)); G1.key(714, arm_r=(-95, 0, 0))             # points at the wall
hop(G1, 716, h=0.12, n=2, gap=8)
G1.key(734, arm_r=(-10, 0, -4))
walk(G1, 736, 752, (0.95, 4.25, 0.0), (1.75, 4.15, 0.0), 180, period=8, amp=24)   # steps aside
root(G1, 760, yaw=200)
hk(HR, 660, REST_R + DOWN + Vector((-0.1, 0, 0)), (20, 0, 0))
swap(712, PICK, base=REST_R)
hk(HR, 712, REST_R + DOWN, (25, 0, 0))
for f in (727, 733, 739, 745, 751):
    swing(f, period=6)
mine("btop", 728, 742); mine("bbot", 744, 756)

# -- S8 (761-900) behind the wall: three more statues frozen in a group hug. Scrape, scrape.
ck(761, (0.5, 3.1, 1.62), (0.5, 5.5, 0.9), 22)
ck(792, (0.5, 5.15, 1.25), (0.5, 6.85, 0.48), 18)
ck(900, (0.5, 5.2, 1.24), (0.5, 6.85, 0.48), 18)
CUTS.append(900)
hk(HR, 761, REST_R); hk(HR, 790, REST_R)
swap(798, AXE)
scrape(815, base=REST_R + Vector((-0.08, 0, 0)))
G2.scrape_to(823, 3, dur=10)
burst(823, (0.05, 6.75, 0.55), 12, "block/oxidized_copper.png", spread=0.4, up=1.0, size=0.04, life=20, vel_bias=(0, -0.5, 0))
G2.eyes_on(836); G2.blink(846)
scrape(850, base=REST_R + Vector((0.07, 0, 0)))
G3.scrape_to(858, 3, dur=10)
burst(858, (1.0, 6.75, 0.55), 12, "block/oxidized_copper.png", spread=0.4, up=1.0, size=0.04, life=20, vel_bias=(0, -0.5, 0))
G3.eyes_on(871); G3.blink(880)
G2.key(884, arm_r=(-62, 0, 30), arm_l=(-62, 0, -34), head=(4, 0, -10))
G3.key(884, arm_r=(-62, 0, 34), arm_l=(-62, 0, -30), head=(4, 0, 10))
for g in (G2, G3):
    g.key(896, arm_r=(-8, 0, -4), arm_l=(-8, 0, 4), head=(-14, 0, 0))     # let go, look up at you
root(G2, 884, yaw=-38); root(G2, 896, yaw=-12)
root(G3, 884, yaw=38); root(G3, 896, yaw=12)
G2.key(900, head=(-6, 0, 22)); G3.key(900, head=(-6, 0, -22))             # ...and at the little one, still green

# -- S9 (901-990) the smallest: scrape... it sneezes green dust right into your face
ck(901, (0.5, 5.42, 1.06), (0.52, 6.6, 0.40), 22); ck(952, (0.5, 5.5, 1.04), (0.52, 6.6, 0.40), 22)
ck(956, (0.5, 5.47, 1.05), (0.52, 6.6, 0.42), 22); ck(990, (0.5, 5.42, 1.06), (0.52, 6.6, 0.40), 22)
CUTS.append(990)
hk(HR, 901, REST_R); hk(HR, 990, REST_R)
scrape(905)
G4.scrape_to(913, 3, dur=10)
burst(913, (0.52, 6.4, 0.42), 8, "block/oxidized_copper.png", spread=0.3, up=0.8, size=0.035, life=18, vel_bias=(0, -0.4, 0))
G4.eyes_on(926); G4.blink(935)
G4.key(926, head=(6, 0, 0)); G4.key(940, head=(-14, 0, 0))
G4.key(944, head=(-26, 0, 0), body=(-10, 0, 0)); G4.key(952, head=(-30, 0, 0), body=(-12, 0, 0))   # aah...
G4.setlid(946, 0.6)
G4.key(955, head=(18, 0, 0), body=(10, 0, 0)); G4.setlid(955, 1.0)        # ...CHOO
G4.key(966, head=(0, 0, 0), body=(0, 0, 0)); G4.setlid(968, 0.0)
G4.blink(974); G4.blink(982)
# green dust cloud, aimed at the lens
for i in range(26):
    o = cube(f"dust{i}", "block/oxidized_copper.png", (0, 0, 0), 0.05)
    s = random.uniform(0.5, 1.4)
    a = Vector((0.52, 6.38, 0.42))
    b = Vector((0.5 + random.uniform(-0.25, 0.25), 5.62, 1.0 + random.uniform(-0.18, 0.18)))
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=954)
    for k in range(0, 13, 2):
        t = k / 12
        o.location = a.lerp(b, t) + Vector((random.uniform(-0.04, 0.04), 0, random.uniform(-0.04, 0.04)))
        o.scale = (s * (1 + t * 1.5),) * 3
        o.keyframe_insert("location", frame=955 + k); o.keyframe_insert("scale", frame=955 + k)
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=969)
for i in range(5):                                                         # soft puffs on the lens, then clear
    pf = sprite(f"particle/big_smoke_{3 + i}.png", 16, f"puff{i}", tint=(0.45, 0.85, 0.62))
    pf.parent = cam; pf.rotation_euler = (R(90), 0, 0)
    pf.location = (random.uniform(-0.12, 0.12), random.uniform(-0.18, 0.18), -0.34)
    for f, s in [(956, 0.0), (959, 1.6), (968, 1.9), (976, 0.0)]:
        pf.scale = (s,) * 3; pf.keyframe_insert("scale", frame=f + i)
for g, sg in ((G2, 1), (G3, -1)):                                          # the others flinch, then bounce with laughter
    g.key(955, head=(10, 0, 0), body=(-8, 0, 0))
    g.key(962, head=(-10, 0, 8 * sg), body=(0, 0, 0))
    hop(g, 964, h=0.08, n=3, gap=8)
    g.key(988, head=(-12, 0, 0))

# -- S10 (991-1080) all four together in the copper room, waving at you, the same wave as the first frame
ck(991, (0.55, 0.80, 1.36), (0.55, 3.1, 0.62), 20); ck(1080, (0.55, 0.95, 1.33), (0.55, 3.1, 0.64), 20)
hk(HR, 991, REST_R + DOWN, (25, 0, 0)); held(991, None)
hk(HL, 991, REST_L)
LINE = [(G2, (-0.32, 3.1)), (G4, (0.27, 2.85)), (G1, (0.86, 3.2)), (G3, (1.45, 3.1))]
def hold(g, f):
    sc.frame_set(f)
    for o in [p_[0] for p_ in g.rig.parts.values()]:
        o.keyframe_insert("rotation_euler", frame=f)
    root(g, f)
for g, (x, y) in LINE:
    hold(g, 990)                                     # hold, then jump-cut
    root(g, 991, loc=(x, y, 0.0), yaw=0, pitch=0, roll=0)
    g.key(991, head=(-14, 0, 0), body=(0, 0, 0), arm_r=(-8, 0, -4), arm_l=(-8, 0, 4), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    g.setlid(991, 0.0)
for i, (g, _) in enumerate(LINE):
    g.key(1004 + i * 3, arm_r=(-10, 150, 0))
    wave(g, 1008 + i * 3, 1080, period=14)
    g.blink(1022 + i * 7)
for g, _ in LINE:
    vkey(g.s["eye"], 990, 5.0); vkey(g.s["eye"], 991, 5.0)
G1.key(1000, head=(-16, 0, 6))

# ================================================================== motion polish
def constant_at(action, frames):
    for fc in getattr(action, "fcurves", []):
        for k in fc.keyframe_points:
            if int(round(k.co.x)) in frames:
                k.interpolation = "CONSTANT"
mc.ease_all()
constant_at(cam.animation_data.action, CUTS)
constant_at(cam.data.animation_data.action, CUTS)
# the open hand: placed in WORLD space in front of the golem's chest, so its hug really lands on the fingers
PALM = Vector((0.5, 1.56, 0.50))
for f in range(492, 631, 6):
    sc.frame_set(f)
    t = min(1.0, (f - 492) / 24)
    tgt = cam.matrix_world.inverted() @ PALM
    low = REST_R + DOWN + Vector((-0.1, 0, 0))
    hk(HR, f, low.lerp(tgt, smooth(t)), (-22 * smooth(t), 0, 0))
hk(HR, 646, REST_R + DOWN + Vector((-0.1, 0, 0)), (20, 0, 0))
for a in bpy.data.actions:                                     # the S9->S10 jump cut for every character
    constant_at(a, {990})
for fc in cam.animation_data.action.fcurves:
    if fc.data_path == "rotation_euler":
        n = fc.modifiers.new("NOISE"); n.scale = 40; n.strength = 0.003    # breathing handheld
    if fc.data_path == "location":
        for (fs, fe, s, st) in [(4, 42, 3, 0.006), (64, 86, 3, 0.006), (727, 756, 3, 0.006), (954, 966, 2, 0.03)]:
            n = fc.modifiers.new("NOISE"); n.scale = s; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 1, 4

# ================================================================== lighting & grade
mc.sky(color=(0.05, 0.07, 0.13), strength=0.6)
mc.point_light((0.5, 3.0, 2.6), energy=24, color=(0.55, 0.7, 1.0), name="Room1Fill", size=1.5)
mc.point_light((0.5, 7.6, 1.6), energy=10, color=(0.55, 0.85, 0.9), name="NicheFill", size=0.8)
end_light = mc.point_light((0.6, 1.8, 2.4), energy=0, color=(1.0, 0.75, 0.45), name="EndWarm", size=1.0)
for f, e in [(1, 0), (990, 0), (991, 90), (1080, 90)]:
    end_light.data.energy = e; end_light.data.keyframe_insert("energy", frame=f)

mc.setup_render(preview=PREVIEW, samples=40)
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Punchy"
except Exception:
    sc.view_settings.look = "None"
sc.view_settings.exposure = 0.45
sc.render.use_motion_blur = not PREVIEW
sc.render.motion_blur_shutter = 0.3
try:
    sc.render.motion_blur_position = "START"
except Exception:
    pass
sc.frame_start, sc.frame_end = START, END
sc.frame_step = int(os.getenv("STEP") or 1)
bpy.ops.render.render(animation=True)
