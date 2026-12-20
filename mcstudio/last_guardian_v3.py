"""The Last Guardian v3 - 40s Minecraft short. 1080x1920, 30fps, 1200 frames. Longer fight, sonic boom, baby face rig + tears, Herobrine twist.
Rewritten for story clarity (establishing geography, visible contact + reaction on every hit,
motivated bell, readable defeat/retreat, readable death and ending) and smooth eased motion.
Run: blender -b --python mcstudio/last_guardian_v3.py -- START END
World axes: +Y = deep dark (threat), -Y = village (safety). Rigs face -Y at yaw 0.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
START, END = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 1170)
PREVIEW = os.getenv("PREVIEW") == "1"
random.seed(11)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 1, 1170
R = math.radians

# ================================================================== world
B = {}
for x in range(-16, 17):
    for y in range(-22, 26):
        dark = y >= 8 + (abs(x * 5 + y) % 3)
        top = ("sculk" if (x * 7 + y * 3) % 4 else "deepslate") if dark else "grass"
        B[(x, y, -1)] = top
        B[(x, y, -2)] = "deepslate" if dark else "dirt"
for y in range(-14, 3):                      # path from the meadow to the village
    for x in (0, 1):
        B[(x, y, -1)] = "dirt_path"
for x in range(-3, 6):                       # small village square around the bell
    for y in range(-10, -6):
        B[(x, y, -1)] = "dirt_path"
for tx, ty, h in [(-11, -4, 5), (11, -9, 6), (-12, 5, 6), (11, 4, 5), (10, -18, 5), (-12, -17, 6)]:
    mc.tree(B, tx, ty, 0, h)

def house(x0, x1, y0, y1, h=4):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            corner = x in (x0, x1) and y in (y0, y1)
            for z in range(0, h):
                if edge:
                    B[(x, y, z)] = "oak_log" if corner else ("cobblestone" if z == 0 else "oak_planks")
            B[(x, y, h)] = "oak_planks"
house(3, 7, -17, -13)      # H1, window faces +Y (seen from the meadow)
house(-7, -3, -15, -11)    # H2, window faces +X (seen behind the bell)
for x in range(-16, 17):   # deepslate cliffs closing the deep dark
    for z in range(0, 3 + abs(x) % 4):
        if abs(x) > 3:
            B[(x, 21 + (x % 3), z)] = "deepslate"
mc.voxels(B)

# ================================================================== helpers
def link(ob):
    sc.collection.objects.link(ob); return ob

def boxobj(name, boxes, tex, tw, th, loc, scale=1.0, emission=0.0):
    """boxes: (x0,y0,z0, w,d,h, u,v) in px relative to the object origin (pivot)."""
    V, F, U = [], [], []
    for (x0, y0, z0, w, d, h, u, v) in boxes:
        v_, f_, u_ = mc._box_mesh(name, x0, y0, z0, w, d, h, u, v, w, h, d, tw, th)
        n = len(V); V += v_; F += [[i + n for i in f] for f in f_]; U += u_
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], emission=emission))
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.scale = (scale,) * 3
    ob.rotation_mode = "XYZ"
    return ob

def cube(name, size, tex, loc, emission=0.0, tint=None):
    me = bpy.data.meshes.new(name)
    v, f, u = mc._box_mesh(name, -size[0] / 2 / mc.PX, -size[1] / 2 / mc.PX, 0, size[0] / mc.PX, size[1] / mc.PX, size[2] / mc.PX, 0, 0, 16, 16, 16, 64, 32)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = (float((i % 4) in (1, 2)), float((i % 4) in (2, 3)))
    me.materials.append(mc.material([tex], emission=emission, tint=tint))
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc
    return ob

def cross_sprite(tex, size_px, name):
    """Two crossed quads, like Minecraft plants: readable from any angle."""
    m = mc.material([tex], alpha=True)
    s = size_px * mc.PX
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

def flat_sprite(tex, size_px, name):
    m = mc.material([tex], alpha=True)
    s = size_px * mc.PX
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-s / 2, -s / 2, 0), (s / 2, -s / 2, 0), (s / 2, s / 2, 0), (-s / 2, s / 2, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me))

def hide(thing, frame, hidden):
    obs = [thing.root] + [p[0] for p in thing.parts.values()] if isinstance(thing, mc.Rig) else [thing]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)

# root transform with full control (yaw, pitch forward, roll sideways)
_root = {}
def root(rig, f, loc=None, yaw=None, pitch=None, roll=None):
    st = _root.setdefault(rig.name, {"loc": Vector((0, 0, 0)), "yaw": 0.0, "pitch": 0.0, "roll": 0.0})
    if loc is not None:
        st["loc"] = Vector(loc)
    if yaw is not None: st["yaw"] = yaw
    if pitch is not None: st["pitch"] = pitch
    if roll is not None: st["roll"] = roll
    rig.root.location = st["loc"]; rig.root.keyframe_insert("location", frame=f)
    rig.root.rotation_euler = (R(st["pitch"]), R(st["roll"]), R(st["yaw"])); rig.root.keyframe_insert("rotation_euler", frame=f)

def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)

def walk(rig, f0, f1, p0, p1, yaw, period=16, amp=35, bob=0.04, lean=4, arms=True, sway=4, ramp=True, head=True):
    """Eased walk/run: amplitude ramps in/out, position eased, body lean, hip sway, bob."""
    step = max(2, period // 4)
    frames = list(range(f0, f1, step)) + [f1]
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = 1.0
        if ramp:
            k = min(1.0, t / 0.18, (1 - t) / 0.18) if (f1 - f0) > period * 2 else 1.0
            k = max(0.0, k)
        tp = t * 0.86 + smooth(t) * 0.14
        pos = Vector(p0).lerp(Vector(p1), tp)
        ph = (f - f0) / period * 2 * math.pi
        pos.z = Vector(p0).z + abs(math.sin(ph)) * bob * k
        s = math.sin(ph) * amp * k
        root(rig, f, loc=pos, yaw=yaw + math.sin(ph) * sway * k * 0.5)
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0), "body": (lean * k, 0, math.sin(ph) * sway * k)}
        if head and "head" in rig.parts:
            kw["head"] = (-lean * k * 0.6, 0, -math.sin(ph) * sway * k)
        if arms and "arm_r" in rig.parts:
            kw.update({"arm_r": (-s * 0.85, 0, 0), "arm_l": (s * 0.85, 0, 0)})
        rig.key(f, **kw)

def breathe(rig, f0, f1, period=48, amt=1.5, arms=True):
    for f in range(f0, f1 + 1, period // 4):
        p = math.sin((f - f0) / period * 2 * math.pi)
        kw = {"body": (p * amt, 0, 0)}
        if "head" in rig.parts:
            kw["head"] = (-p * amt * 0.8, 0, 0)
        if arms and "arm_r" in rig.parts:
            kw.update({"arm_r": (0, 0, -1.5 - p), "arm_l": (0, 0, 1.5 + p)})
        rig.key(f, **kw)

def burst(frame, origin, n, tex, spread=1.0, up=2.5, size=0.09, life=24, tint=None, emission=0.0, gravity=4.9):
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
            o.location.z = max(o.location.z, s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.8),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame + life + 1)

def add_hurt(mat):
    """Minecraft 'hurt' red flash: a red multiply right before the BSDF base colour."""
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0
    mx.inputs[2].default_value = (1.0, 0.18, 0.18, 1)
    nt.links.new(src, mx.inputs[1]); nt.links.new(mx.outputs[0], bsdf.inputs["Base Color"])
    return mx.inputs[0]

def flash(sock, f, hold=6, amt=0.75):
    for ff, v in [(f - 1, 0.0), (f, amt), (f + hold, amt * 0.6), (f + hold + 3, 0.0)]:
        sock.default_value = v; sock.keyframe_insert("default_value", frame=ff)

# ================================================================== props
# Bell: Mojang bell model (body 6x7x6 + rim 8x2x8, 32x32 texture), hanging from a beam
BELL = Vector((1.5, -8.0, 0))
BEAM_Z = 2.2
for dx in (-0.75, 0.75):
    cube("BellPost", (0.28, 0.28, BEAM_Z + 0.1), "block/dark_oak_log.png" if os.path.exists(os.path.join(mc.TEX, "block/dark_oak_log.png")) else "block/oak_log.png", BELL + Vector((dx, 0, 0)))
cube("BellBeam", (1.8, 0.28, 0.28), "block/stone.png", BELL + Vector((0, 0, BEAM_Z)))
bell = boxobj("Bell", [(-3, -3, -9, 6, 6, 7, 0, 0), (-4, -4, -11, 8, 8, 2, 0, 13)], "entity/bell/bell_body.png", 32, 32,
              BELL + Vector((0, 0, BEAM_Z)), scale=1.35)
# lanterns on posts (warm practical lights)
LANTERNS = [(-1.7, -3.0), (2.8, -5.5), (-1.4, -11.0), (3.0, -11.5)]
for lx, ly in LANTERNS:
    cube("LampPost", (0.2, 0.2, 1.3), "block/oak_planks.png", Vector((lx, ly, 0)))
    cube("Lamp", (0.36, 0.36, 0.36), "block/glowstone.png", Vector((lx, ly, 1.3)), emission=4.0)
    mc.point_light((lx, ly + 0.3, 1.6), energy=120, color=(1.0, 0.62, 0.28), size=0.3)
# house windows (dark until the bell rings, then the village wakes up)
win_mat = mc.material(["block/yellow_stained_glass.png"], emission=0.02)
wb = win_mat.node_tree.nodes["Principled BSDF"]
def window(loc, size):
    o = cube("Window", size, "block/yellow_stained_glass.png", loc, emission=0.02)
    o.data.materials[0] = win_mat
WINDOWS = [((5.0, -12.98, 1.0), (1.0, 0.06, 1.0)), ((-2.98, -13.0, 1.0), (0.06, 1.0, 1.0)), ((-5.0, -10.98, 1.0), (1.0, 0.06, 1.0))]
for loc, size in WINDOWS:
    window(Vector(loc), size)
for f, e in [(1, 0.05), (563, 0.05), (569, 7.0), (1200, 7.0)]:
    wb.inputs["Emission Strength"].default_value = e; wb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
win_lights = []
for (loc, size), d in zip(WINDOWS, [(0, 0.8, 0), (0.8, 0, 0), (0, 0.8, 0)]):
    wl = mc.point_light(Vector(loc) + Vector(d) + Vector((0, 0, 0.5)), energy=0, color=(1.0, 0.7, 0.35), size=0.6)
    for f, e in [(1, 0), (564, 0), (571, 260), (1200, 260)]:
        wl.data.energy = e; wl.data.keyframe_insert("energy", frame=f)

poppy = cross_sprite("block/poppy.png", 11, "Poppy")
ingots = [flat_sprite("item/iron_ingot.png", 9, f"Ingot{i}") for i in range(3)]

# ================================================================== characters
golem = mc.iron_golem("Golem")
warden = mc.warden("Warden")
baby = mc.villager("Baby", baby=True, profession=None)
elder = mc.villager("Elder", profession="farmer")

# golem crack stages layered with keyed mix factors
gmat = golem["body"].data.materials[0]
nt = gmat.node_tree; gbsdf = nt.nodes["Principled BSDF"]
col = gbsdf.inputs["Base Color"].links[0].from_socket
CRACK = {}
for stage in ("low", "medium", "high"):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = mc._img(f"entity/iron_golem/iron_golem_crackiness_{stage}.png"); t.interpolation = "Closest"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
    nt.links.new(t.outputs["Alpha"], mul.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[1]); nt.links.new(t.outputs["Color"], mx.inputs[2])
    col = mx.outputs[0]; CRACK[stage] = mul.inputs[1]
nt.links.new(col, gbsdf.inputs["Base Color"])
_crack = {"stage": None}
def crack(stage, frame):
    for s, sock in CRACK.items():
        sock.default_value = 1.0 if s == _crack["stage"] else 0.0; sock.keyframe_insert("default_value", frame=frame - 1)
    for s, sock in CRACK.items():
        sock.default_value = 1.0 if s == stage else 0.0; sock.keyframe_insert("default_value", frame=frame)
    _crack["stage"] = stage
crack(None, 2)
G_HURT = add_hurt(gmat)
_lz = [v.co.z for v in golem["leg_r"].data.vertices]
KNEEL_Z = -((-min(_lz)) * golem.root.scale.z - 0.17)
print("KNEEL_Z", KNEEL_Z)

# warden: bioluminescent pulse (heartbeat) + hurt flash
wmat = warden["body"].data.materials[0]
wbsdf = wmat.node_tree.nodes["Principled BSDF"]
glow = wmat.node_tree.nodes.new("ShaderNodeTexImage"); glow.image = mc._img("entity/warden/warden_bioluminescent_layer.png"); glow.interpolation = "Closest"
wmat.node_tree.links.new(glow.outputs["Color"], wbsdf.inputs["Emission Color"])
for f in list(range(1, 721, 24)) + list(range(1045, 1200, 24)):
    for ff, v in [(f, 0.8), (f + 4, 4.5), (f + 14, 0.8)]:
        wbsdf.inputs["Emission Strength"].default_value = v; wbsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=ff)
W_HURT = add_hurt(wmat)

def tendrils(f0, f1, speed=0.5, amp=15):
    for f in range(f0, f1 + 1, 3):
        a = math.sin(f * speed) * amp
        warden.key(f, tendril_r=(0, -a, 0), tendril_l=(0, a, 0))


# ================================================================== the cave (hidden under the world) for the twist
CV = {}
CZ = -31                                    # cave floor layer (characters stand at z = -30)
for x in range(-6, 7):
    for y in range(-3, 12):
        CV[(x, y, CZ)] = "sculk" if (x * 5 + y * 3) % 3 else "deepslate"
        CV[(x, y, CZ + 7)] = "deepslate"   # ceiling
        for z in range(CZ + 1, CZ + 7):
            if x in (-6, 6) or y in (-3, 11):
                CV[(x, y, z)] = "deepslate"
for (x, y, h) in [(-4, 8, 3), (4, 9, 4), (-3, 2, 2), (5, 4, 2), (3, 10, 5)]:   # pillars
    for z in range(CZ + 1, CZ + 1 + h):
        CV[(x, y, z)] = "deepslate"
mc.voxels(CV, name="Cave")
CAVE_Z = CZ + 1.0
for gx, gy in [(-3, 1), (3, 2), (-2, 9), (2, 9)]:
    mc.point_light((gx, gy, CAVE_Z + 0.3), energy=220, color=(0.1, 0.8, 0.9), size=0.8)
mc.point_light((0.5, 10.2, CAVE_Z + 2.6), energy=160, color=(0.5, 0.65, 1.0), name="HeroRim", size=0.4)
mc.point_light((2.2, 1.0, CAVE_Z + 2.4), energy=120, color=(0.3, 0.75, 0.9), name="WardenRim", size=0.6)

# ================================================================== Herobrine: Steve skin with white glowing eyes
_steve = bpy.data.images.load(os.path.join(mc.TEX, "entity/player/wide/steve.png"))
W_, H_ = _steve.size
px = list(_steve.pixels)
mask = [0.0] * len(px)
for (x, y) in [(9, 12), (10, 12), (13, 12), (14, 12)]:
    i = ((H_ - 1 - y) * W_ + x) * 4
    px[i:i + 4] = [1.0, 1.0, 1.0, 1.0]
    mask[i:i + 4] = [1.0, 1.0, 1.0, 1.0]
for name, data in [("herobrine.png", px), ("herobrine_glow.png", mask)]:
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = data
    im.filepath_raw = os.path.join(mc.TEX, "entity/player", name); im.file_format = "PNG"; im.save()
hero = mc.steve("Herobrine", skin="entity/player/herobrine.png")
hmat = hero["head"].data.materials[0]
hb = hmat.node_tree.nodes["Principled BSDF"]
gt = hmat.node_tree.nodes.new("ShaderNodeTexImage"); gt.image = mc._img("entity/player/herobrine_glow.png"); gt.interpolation = "Closest"
hmat.node_tree.links.new(gt.outputs["Color"], hb.inputs["Emission Color"])
for f, v in [(1, 0.0), (1076, 0.0), (1082, 6.0), (1088, 3.0), (1094, 18.0), (1170, 18.0)]:
    hb.inputs["Emission Strength"].default_value = v; hb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
eye_light = mc.point_light((0.5, 6.9, CAVE_Z + 1.75), energy=0, color=(0.9, 0.95, 1.0), name="EyeGlow", size=0.1)
for f, e in [(1, 0), (1076, 0), (1094, 25), (1170, 25)]:
    eye_light.data.energy = e; eye_light.data.keyframe_insert("energy", frame=f)

# ================================================================== baby face rig (eyelids, sad brows, tears)
def colmat(rgb, name, emission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*mc.srgb(rgb), 1); b.inputs["Roughness"].default_value = 0.9
    if emission:
        b.inputs["Emission Color"].default_value = (*mc.srgb(rgb), 1); b.inputs["Emission Strength"].default_value = emission
    return m
SKIN = colmat((0xbe / 255, 0x88 / 255, 0x6c / 255), "BabySkin")
BROW = colmat((0x33 / 255, 0x24 / 255, 0x11 / 255), "BabyBrow")
TEAR = colmat((0.45, 0.8, 1.0), "Tear", emission=0.6)
HEAD = baby["head"]
P = mc.PX
def face_quad(name, x0, x1, z0, z1, mat, origin, y=-4.03):
    """quad on the face plane (head-local px), mesh relative to origin (px)."""
    ox, oz = origin
    me = bpy.data.meshes.new(name)
    me.from_pydata([((x0 - ox) * P, 0, (z0 - oz) * P), ((x1 - ox) * P, 0, (z0 - oz) * P), ((x1 - ox) * P, 0, (z1 - oz) * P), ((x0 - ox) * P, 0, (z1 - oz) * P)], [], [[0, 1, 2, 3]])
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); o.parent = HEAD; o.location = (ox * P, y * P, oz * P); o.rotation_mode = "XYZ"
    return o
# cover the painted unibrow, then two movable brows; eyelids hang from the top of each eye (z 3..4 px)
face_quad("BrowCover", -3, 3, 4, 5, SKIN, (0, 4.5), y=-4.02)
brow_r = face_quad("BrowR", -3.2, 0, 4, 5, BROW, (0, 4.5), y=-4.04)       # character's right (viewer's left)
brow_l = face_quad("BrowL", 0, 3.2, 4, 5, BROW, (0, 4.5), y=-4.04)
lid_r = face_quad("LidR", -3, -1, 3, 4, SKIN, (-2, 4), y=-4.05)
lid_l = face_quad("LidL", 1, 3, 3, 4, SKIN, (2, 4), y=-4.05)
def lids(f, amt):                       # 0 open .. 1 closed
    for o in (lid_r, lid_l):
        o.scale = (1, 1, max(0.001, amt)); o.keyframe_insert("scale", frame=f)
def brows(f, sad):                      # sad: degrees, inner ends up
    for o, s in ((brow_r, -1), (brow_l, 1)):
        o.rotation_euler = (0, R(sad) * s, 0); o.keyframe_insert("rotation_euler", frame=f)
        o.location.z = (4.5 + sad / 40) * P; o.keyframe_insert("location", frame=f)
def blink(f):
    lids(f - 1, _lid["v"]); lids(f + 1, 1.0); lids(f + 4, _lid["v"])
_lid = {"v": 0.0}
def setlid(f, v):
    _lid["v"] = v; lids(f, v)
def tear(f, side, life=22):
    x = -2.0 if side < 0 else 2.0
    me = bpy.data.meshes.new("tear")
    v, fc, u = mc._box_mesh("tear", -0.5, -0.5, -0.6, 1.0, 0.6, 1.2, 0, 0, 1, 1, 1, 16, 16)
    me.from_pydata(v, [], fc); me.materials.append(TEAR)
    o = link(bpy.data.objects.new("tear", me)); o.parent = HEAD
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f - 1)
    for k, (z, s) in enumerate([(2.6, 1.0), (1.8, 1.0), (1.0, 0.95), (0.2, 0.9), (-0.6, 0.6)]):
        ff = f + int(k * life / 4)
        o.location = (x * P, -4.15 * P, z * P); o.scale = (s * 0.6, s * 0.6, s * 0.6)
        o.keyframe_insert("location", frame=ff); o.keyframe_insert("scale", frame=ff)
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f + life + 1)
lids(1, 0.0); brows(1, 0)

# ================================================================== sonic boom rings (Minecraft particle textures)
def sonic_boom(f, a, b, n=9):
    a, b = Vector(a), Vector(b); d = (b - a)
    q = d.normalized().to_track_quat("Z", "Y")
    for i in range(n):
        t = (i + 1) / (n + 1)
        o = flat_sprite(f"particle/sonic_boom_{min(15, 3 + i)}.png", 16, "boom")
        o.data.materials[0] = mc.material([f"particle/sonic_boom_{min(15, 3 + i)}.png"], alpha=True, emission=4.0)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
        o.location = a + d * t
        fi = f + int(i * 0.9)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=fi - 1)
        o.scale = (1.4, 1.4, 1.4); o.keyframe_insert("scale", frame=fi)
        o.scale = (2.2, 2.2, 2.2); o.keyframe_insert("scale", frame=fi + 5)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=fi + 7)

# ================================================================== ACTING
# ---------------- BABY
root(baby, 1, loc=(0.1, 9.5, 0), yaw=0, pitch=0, roll=0)
baby.key(1, head=(0, 0, 0), body=(0, 0, 0), arms=(-43, 0, 0))
setlid(1, 0.0); brows(1, 6)
walk(baby, 1, 112, (0.1, 9.5, 0), (0.4, 1.5, 0), 0, period=8, amp=50, bob=0.05, lean=10, arms=False, ramp=False, head=False)
baby.key(30, head=(-6, 0, 0)); baby.key(36, head=(-4, 0, 75)); baby.key(44, head=(-4, 0, 70)); baby.key(50, head=(-6, 0, 0))
brows(26, 6); brows(34, 16); setlid(34, 0.0)                      # scared look back
# trip
root(baby, 112, loc=(0.4, 1.5, 0), yaw=0, pitch=0)
root(baby, 117, loc=(0.4, 1.35, 0.04), pitch=40)
root(baby, 122, loc=(0.4, 1.2, 0.12), pitch=82)
root(baby, 126, loc=(0.4, 1.15, 0.10), pitch=76)
baby.key(112, leg_r=(40, 0, 0), leg_l=(-30, 0, 0)); baby.key(122, leg_r=(-10, 0, 0), leg_l=(-15, 0, 0), head=(-20, 0, 0))
setlid(118, 0.9); setlid(140, 0.0)
root(baby, 140, pitch=76); root(baby, 156, loc=(0.4, 1.2, 0.0), pitch=0)
baby.key(156, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
root(baby, 160, yaw=0); root(baby, 172, yaw=170)
for i, f in enumerate(range(174, 214, 3)):
    baby.key(f, head=(-12 + (i % 2) * 4, 0, (i % 2) * 6 - 3), body=(-4, 0, 0))
baby.key(214, head=(-20, 0, 0), body=(-4, 0, 0))
brows(200, 22)
# golem offers a poppy; baby takes it, nods, runs
baby.key(226, head=(-24, 0, 0)); blink(232)
baby.key(240, head=(-28, 0, 0), body=(-4, 0, 0)); baby.key(245, body=(6, 0, 0), head=(-18, 0, 0))
brows(238, 8); brows(246, 14)
baby.key(252, head=(-22, 0, 0)); baby.key(258, head=(8, 0, 0)); baby.key(263, head=(-16, 0, 0)); baby.key(268, head=(5, 0, 0))
root(baby, 266, yaw=170); root(baby, 274, yaw=0)
walk(baby, 276, 520, (0.4, 1.2, 0), (1.5, -7.45, 0), 0, period=8, amp=50, bob=0.05, lean=10, arms=False)
brows(280, 14)
# rings the bell twice
root(baby, 520, loc=(1.5, -7.45, 0), yaw=0)
baby.key(520, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), head=(-25, 0, 0))
for j0 in (529, 549):
    root(baby, j0, loc=(1.5, -7.45, 0.0)); baby.key(j0, head=(-25, 0, 0), body=(6, 0, 0))
    root(baby, j0 + 3, loc=(1.5, -7.45, -0.05)); baby.key(j0 + 3, leg_r=(-20, 0, 0), leg_l=(-20, 0, 0))
    root(baby, j0 + 8, loc=(1.5, -7.55, 0.18)); baby.key(j0 + 8, leg_r=(10, 0, 0), leg_l=(10, 0, 0), head=(-35, 0, 0), body=(-6, 0, 0))
    root(baby, j0 + 14, loc=(1.5, -7.45, 0.0)); baby.key(j0 + 14, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(-20, 0, 0), body=(0, 0, 0))
    setlid(j0 + 7, 0.6); setlid(j0 + 13, 0.0)
root(baby, 570, yaw=0); root(baby, 580, yaw=170)
baby.key(580, head=(-5, 0, 0))
breathe(baby, 582, 758, period=36, arms=False)
# runs back to the golem when the boom hits
root(baby, 760, loc=(1.5, -7.45, 0), yaw=180)
walk(baby, 762, 840, (1.5, -7.45, 0), (0.73, 2.07, 0), 175, period=7, amp=52, bob=0.05, lean=12, arms=False)
brows(762, 24)
# hugs the kneeling golem (he faces her)
root(baby, 840, loc=(0.73, 2.07, 0), yaw=175); root(baby, 846, yaw=225)
baby.key(840, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
root(baby, 848, loc=(0.62, 2.18, 0))
baby.key(850, body=(10, 0, 0), head=(-8, 0, 0))
for i, f in enumerate(range(852, 880, 3)):                              # sobbing tremble
    baby.key(f, body=(10 + (i % 2) * 3, 0, 0), head=(-6 - (i % 2) * 3, 0, (i % 2) * 2 - 1))
setlid(850, 1.0); brows(850, 26)
tear(858, -1); tear(864, 1)
# golem tips over: baby flinches back, turns to where he fell
root(baby, 880, loc=(0.62, 2.18, 0), yaw=225); root(baby, 892, loc=(0.6, 1.9, 0), yaw=150)
baby.key(882, body=(-10, 0, 0), head=(-14, 0, 0)); baby.key(894, body=(0, 0, 0), head=(4, 0, 0))
setlid(881, 0.0); brows(881, 30)
# close-up: crying
setlid(912, 0.55); brows(912, 28)
baby.key(910, head=(10, 0, 0))
for i, f in enumerate(range(914, 962, 4)):
    baby.key(f, body=((i % 2) * 3, 0, 0), head=(14 + (i % 2) * 3, 0, (i % 2) * 3 - 1.5))
for f, s in [(916, -1), (922, 1), (934, -1), (941, 1), (952, -1), (958, 1)]:
    tear(f, s)
blink(930); setlid(944, 1.0); setlid(952, 0.55)
# plants HIS poppy by the iron he left
walk(baby, 966, 990, (0.6, 1.9, 0), (0.85, 2.55, 0), 159, period=10, amp=28, bob=0.02, lean=4, arms=False)
root(baby, 990, loc=(0.85, 2.55, 0), yaw=159)
baby.key(990, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), head=(18, 0, 0))
baby.key(1004, body=(0, 0, 0), head=(22, 0, 0)); baby.key(1010, body=(36, 0, 0), head=(26, 0, 0)); baby.key(1020, body=(0, 0, 0), head=(28, 0, 0))
for f, s_ in [(996, 1), (1022, -1), (1032, 1)]:
    tear(f, s_)
setlid(1024, 0.65); baby.key(1036, head=(34, 0, 0))

# ---------------- WARDEN
root(warden, 1, loc=(0.3, 14.0, 0), yaw=0, pitch=0, roll=0)
warden.key(1, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
walk(warden, 1, 129, (0.3, 14.0, 0), (0.25, 10.2, 0), 0, period=26, amp=20, bob=0.06, lean=6, sway=6, head=False)
walk(warden, 130, 198, (0.25, 10.2, 0), (0.1, 5.3, 0), 0, period=24, amp=22, bob=0.06, lean=8, sway=6, head=False)
tendrils(1, 198, speed=0.45, amp=14)
for f in range(1, 198, 10):
    warden.key(f, head=(math.sin(f * 0.13) * 6, 0, math.sin(f * 0.07) * 16))
root(warden, 199, loc=(0.1, 5.3, 0), yaw=0)
warden.key(199, head=(0, 0, 0), body=(4, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))
warden.key(204, body=(10, 0, 0), head=(12, 0, 0))
warden.key(210, body=(-14, 0, 0), head=(-30, 0, 0), arm_r=(-20, 0, -45), arm_l=(-20, 0, 45), tendril_r=(0, -35, 0), tendril_l=(0, 35, 0))
warden.key(224, body=(-12, 0, 0), head=(-26, 0, 0), arm_r=(-15, 0, -40), arm_l=(-15, 0, 40), tendril_r=(0, -30, 0), tendril_l=(0, 30, 0))
warden.key(234, body=(2, 0, 0), head=(0, 0, 0), arm_r=(0, 0, -5), arm_l=(0, 0, 5), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))
breathe(warden, 236, 296, period=40, amt=2.5)
tendrils(236, 296, speed=0.4, amp=10)

def warden_slam(f, lunge_to=4.95, base=5.3):
    root(warden, f - 14, loc=(0.1, base, 0))
    warden.key(f - 14, arm_r=(0, 0, -5), arm_l=(0, 0, 5), body=(2, 0, 0), head=(0, 0, 0))
    warden.key(f - 5, arm_r=(-200, 0, -8), arm_l=(-200, 0, 8), body=(-16, 0, 0), head=(-14, 0, 0))
    root(warden, f - 5, loc=(0.1, base + 0.15, 0))
    warden.key(f - 2, arm_r=(-150, 0, -6), arm_l=(-150, 0, 6))
    warden.key(f, arm_r=(-88, 0, -4), arm_l=(-88, 0, 4), body=(18, 0, 0), head=(10, 0, 0))
    root(warden, f, loc=(0.1, lunge_to, 0))
    warden.key(f + 5, arm_r=(-70, 0, -4), arm_l=(-70, 0, 4), body=(12, 0, 0))
    warden.key(f + 16, arm_r=(-10, 0, -5), arm_l=(-10, 0, 5), body=(3, 0, 0), head=(0, 0, 0))
    root(warden, f + 16, loc=(0.1, base, 0))

def golem_hit(f, push=0.3, stage=None, y_from=3.0):
    root(golem, f, loc=(0, y_from, 0))
    golem.key(f, body=(0, 0, 0), head=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    golem.key(f + 3, body=(-16, 0, 6), head=(-14, 0, -8), arm_r=(25, 0, -10), arm_l=(25, 0, 10))
    root(golem, f + 4, loc=(0, y_from - push, 0.02))
    golem.key(f + 10, body=(-6, 0, 2), head=(-4, 0, 0), arm_r=(8, 0, -4), arm_l=(8, 0, 4))
    golem.key(f + 18, body=(2, 0, 0), head=(2, 0, 0), arm_r=(-4, 0, -2), arm_l=(-4, 0, 2))
    root(golem, f + 18, loc=(0, y_from - push, 0))
    flash(G_HURT, f)
    if stage:
        crack(stage, f + 1)
    burst(f + 1, (0.0, y_from + 0.45, 1.8), 14, "entity/iron_golem/iron_golem.png", spread=1.3, up=2.2, size=0.07)

def golem_punch(f, y_from, lunge=0.4, big=False):
    wind = 28 if big else 10
    root(golem, f - wind, loc=(0, y_from, 0), yaw=180)
    golem.key(f - wind, arm_r=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    golem.key(f - 3, arm_r=(55 if big else 40, 0, -12), body=(-10 if big else -6, 0, -16 if big else -10), head=(-4, 0, 10), leg_r=(-12, 0, 0), leg_l=(10, 0, 0))
    root(golem, f - 3, loc=(0, y_from - 0.12, 0))
    golem.key(f, arm_r=(-100, 0, -2), body=(16, 0, 4), head=(8, 0, -8), leg_r=(18, 0, 0), leg_l=(-14, 0, 0))
    root(golem, f, loc=(0, y_from + lunge, 0), yaw=195)
    golem.key(f + 6, arm_r=(-92, 0, -2), body=(12, 0, 3))
    golem.key(f + 22, arm_r=(-8, 0, 0), body=(2, 0, 0), head=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    root(golem, f + 22, loc=(0, y_from + lunge * 0.4, 0), yaw=180)

def warden_hit(f, y_from, knock=0.45):
    root(warden, f, loc=(0.1, y_from, 0))
    warden.key(f, body=(2, 0, 0), head=(0, 0, 0), arm_r=(0, 0, -5), arm_l=(0, 0, 5))
    warden.key(f + 3, body=(-16, 0, -6), head=(-24, 0, 14), arm_r=(25, 0, -20), arm_l=(25, 0, 20))
    root(warden, f + 5, loc=(0.1, y_from + knock, 0.03))
    warden.key(f + 12, body=(-6, 0, -2), head=(-8, 0, 4), arm_r=(8, 0, -8), arm_l=(8, 0, 8))
    warden.key(f + 22, body=(3, 0, 0), head=(0, 0, 0), arm_r=(0, 0, -5), arm_l=(0, 0, 5))
    root(warden, f + 22, loc=(0.1, y_from + knock, 0))
    flash(W_HURT, f)
    burst(f + 1, (0.1, y_from - 0.3, 1.9), 12, "block/sculk.png", spread=1.1, up=2.0, size=0.07, emission=1.0)

# ---------------- THE FIGHT (7 exchanges)
warden_slam(316); golem_hit(316, push=0.3, stage="low", y_from=3.0)                     # E1
golem_punch(350, 2.7, lunge=0.6); warden_hit(350, 5.3, knock=0.45)                      # E2
warden_slam(380, lunge_to=4.75, base=5.75); golem_hit(380, push=0.35, stage="medium", y_from=2.94)   # E3
warden_slam(404, lunge_to=4.6, base=5.75); golem_hit(404, push=0.25, stage="high", y_from=2.53)     # E4 (close-up)
golem.key(424, head=(18, 0, 0), body=(8, 0, 0))                    # looks down at his cracks
# warden closes in, golem fights back hard
walk(warden, 422, 438, (0.1, 5.75, 0), (0.1, 4.95, 0), 0, period=16, amp=16, bob=0.04, lean=10, ramp=False, head=False)
golem_punch(444, 2.28, lunge=0.6); warden_hit(444, 4.95, knock=0.4)                     # E5 punch
golem_punch(476, 2.52, lunge=0.8); warden_hit(476, 5.35, knock=0.8)                     # E6 second punch, warden thrown back
warden_slam(514, lunge_to=4.85, base=6.15)                                              # E7 furious counter
golem_hit(514, push=0.35, stage="high", y_from=2.84)
breathe(golem, 534, 636, period=30, amt=3)
breathe(warden, 532, 600, period=34, amt=3)
tendrils(296, 600, speed=0.5, amp=12)

# the bell: warden hears it, turns toward the village, steps around the golem
tendrils(601, 665, speed=1.6, amp=40)
root(warden, 601, loc=(0.1, 6.15, 0), yaw=0)
warden.key(601, head=(0, 0, 0), body=(2, 0, 0), arm_r=(0, 0, -5), arm_l=(0, 0, 5))
warden.key(611, head=(-18, 0, 38), body=(-4, 0, 8))
warden.key(631, head=(-14, 0, 42))
root(warden, 637, yaw=0); root(warden, 649, yaw=28)
walk(warden, 649, 669, (0.1, 6.15, 0), (1.0, 5.35, 0), 28, period=20, amp=18, bob=0.05, lean=8, ramp=False, head=False)
# THE punch (contact 673): warden launched
root(golem, 637, loc=(0, 2.49, 0), yaw=180)
golem.key(640, arm_r=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
golem.key(643, head=(0, 0, -14))
golem.key(647, arm_r=(10, 0, -6), body=(-4, 0, -6))
golem.key(665, arm_r=(62, 0, -14), body=(-14, 0, -14), head=(-4, 0, 6), leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
root(golem, 665, loc=(0.15, 2.4, 0), yaw=176)
golem.key(673, arm_r=(-104, 0, -4), body=(20, 0, 5), head=(10, 0, -10), leg_r=(22, 0, 0), leg_l=(-16, 0, 0))
root(golem, 673, loc=(0.45, 3.35, 0), yaw=184)
golem.key(685, arm_r=(-96, 0, -4), body=(16, 0, 4))
golem.key(715, arm_r=(-20, 0, 0), body=(6, 0, 2), head=(4, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(golem, 715, loc=(0.4, 3.2, 0), yaw=182)
flash(W_HURT, 673, hold=8)
burst(674, (0.9, 4.9, 1.9), 28, "block/sculk.png", spread=1.8, up=3.0, size=0.1, emission=1.5)
root(warden, 669, loc=(1.0, 5.35, 0), yaw=28, pitch=0)
warden.key(669, body=(0, 0, 0), head=(-10, 0, 20), arm_r=(0, 0, -5), arm_l=(0, 0, 5), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
warden.key(675, body=(-25, 0, 0), head=(-35, 0, 10), arm_r=(40, 0, -60), arm_l=(40, 0, 60), leg_r=(-30, 0, 0), leg_l=(-20, 0, 0))
root(warden, 675, loc=(1.15, 6.0, 0.3), pitch=-18)
root(warden, 685, loc=(1.15, 6.9, 0.8), pitch=-48)
root(warden, 695, loc=(1.2, 7.5, 0.35), pitch=-80)
root(warden, 699, loc=(1.2, 7.6, 0.22), pitch=-86)
root(warden, 705, loc=(1.2, 7.65, 0.25), pitch=-82)
warden.key(699, arm_r=(10, 0, -70), arm_l=(10, 0, 70), leg_r=(-10, 0, 0), leg_l=(5, 0, 0), head=(-10, 0, 0))
burst(696, (1.2, 7.7, 0.2), 30, "block/deepslate.png", spread=1.6, up=2.2, size=0.11, life=26)
# gets up, glares, CHARGES the sonic boom
root(warden, 715, pitch=-82); root(warden, 733, loc=(1.2, 7.5, 0.0), pitch=0, yaw=-10)
warden.key(733, arm_r=(0, 0, -5), arm_l=(0, 0, 5), leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(6, 0, 0), head=(14, 0, 0))
tendrils(715, 737, speed=0.25, amp=6)
warden.key(740, body=(-6, 0, 0), head=(-4, 0, 0))
warden.key(752, body=(-18, 0, 0), head=(-10, 0, 0), arm_r=(20, 0, -35), arm_l=(20, 0, 35))      # chest out, charging
warden.key(766, body=(-22, 0, 0), head=(-14, 0, 0), arm_r=(30, 0, -45), arm_l=(30, 0, 45))
warden.key(770, body=(16, 0, 0), head=(12, 0, 0), arm_r=(10, 0, -30), arm_l=(10, 0, 30))         # BOOM
warden.key(782, body=(4, 0, 0), head=(4, 0, 0), arm_r=(0, 0, -6), arm_l=(0, 0, 6))
tendrils(738, 770, speed=2.2, amp=30)
for f, v in [(721, 0.8), (738, 1.0), (766, 14.0), (770, 20.0), (776, 1.0), (1044, 1.0)]:
    wbsdf.inputs["Emission Strength"].default_value = v; wbsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
charge = mc.point_light((1.0, 6.9, 1.9), energy=0, color=(0.2, 0.9, 1.0), name="Charge", size=0.3)
for f, e in [(1, 0), (738, 0), (768, 900), (772, 1500), (778, 0)]:
    charge.data.energy = e; charge.data.keyframe_insert("energy", frame=f)
sonic_boom(770, (1.1, 6.95, 1.9), (0.35, 3.35, 1.9))
# golem takes the boom: blown back, last cracks, drops to his knees
root(golem, 777, loc=(0.4, 3.2, 0), yaw=182)
golem.key(777, body=(2, 0, 0), head=(0, 0, 0), arm_r=(-6, 0, 0), arm_l=(-6, 0, 0))
golem.key(780, body=(-24, 0, 4), head=(-22, 0, 0), arm_r=(40, 0, -25), arm_l=(40, 0, 25))
root(golem, 782, loc=(0.32, 2.55, 0.05))
golem.key(790, body=(-8, 0, 0), head=(-6, 0, 0), arm_r=(10, 0, -8), arm_l=(10, 0, 8))
root(golem, 792, loc=(0.3, 2.5, 0))
flash(G_HURT, 778, hold=10, amt=0.85)
burst(779, (0.35, 3.0, 1.9), 26, "entity/iron_golem/iron_golem.png", spread=1.6, up=2.4, size=0.08)
golem.key(798, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(6, 0, 0))
root(golem, 798, loc=(0.3, 2.5, 0), yaw=182); root(golem, 812, loc=(0.3, 2.5, KNEEL_Z), yaw=45)
golem.key(812, leg_r=(85, 0, 0), leg_l=(85, 0, 0), body=(12, 0, 0), arm_r=(-8, 0, 0), arm_l=(-8, 0, 0), head=(10, 0, 0))
# warden, satisfied, digs away into the ground
root(warden, 790, loc=(1.2, 7.5, 0.0), yaw=-10); root(warden, 812, loc=(1.2, 7.5, -3.2))
warden.key(812, body=(25, 0, 0), arm_r=(-30, 0, -10), arm_l=(-30, 0, 10))
for f in range(790, 813, 5):
    burst(f, (1.2, 7.5, 0.05), 8, "block/sculk.png", spread=1.0, up=1.8, size=0.08, life=18)
hide(warden, 1, False); hide(warden, 813, True)

# ---------------- GOLEM: entrance, "go!", last moments
root(golem, 1, loc=(-8.0, 2.9, 0), yaw=90, pitch=0, roll=0)
golem.key(1, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
walk(golem, 150, 212, (-8.0, 2.9, 0), (0.0, 3.0, 0), 90, period=14, amp=32, bob=0.05, lean=10, sway=3, head=False)
root(golem, 212, loc=(0.0, 3.0, 0), yaw=90)
golem.key(212, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
golem.key(208, head=(0, 0, 40)); golem.key(214, head=(0, 0, 0))
root(golem, 213, yaw=90); root(golem, 224, yaw=0)                         # turns to the baby
golem.key(224, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
golem.key(232, body=(16, 0, 0), head=(26, 0, 0), arm_r=(-50, 0, 0))       # leans down, offers his poppy
golem.key(242, body=(20, 0, 0), head=(30, 0, 0), arm_r=(-55, 0, 0))
golem.key(250, body=(4, 0, 0), head=(8, 0, 0), arm_r=(-8, 0, 0))
golem.key(256, arm_r=(-86, 0, 0), head=(-2, 0, 0))                        # points to the village: GO
golem.key(270, arm_r=(-84, 0, 0))
golem.key(278, arm_r=(0, 0, 0), head=(0, 0, 0))
root(golem, 280, yaw=0); root(golem, 294, yaw=180)                        # turns back to face the warden
golem.key(294, body=(6, 0, 0), arm_r=(-12, 0, -10), arm_l=(-12, 0, 10), leg_r=(-6, 0, 0), leg_l=(6, 0, 0))
golem.key(300, body=(4, 0, 0))
# kneeling, breathing hard; sees her coming; holds her; falls sideways away from her
root(golem, 812, loc=(0.3, 2.5, KNEEL_Z), yaw=45, pitch=0, roll=0)
for i, f in enumerate(range(812, 845, 7)):
    golem.key(f, body=(12 + (i % 2) * 5, 0, 0))
golem.key(826, head=(4, 0, 12)); golem.key(838, head=(16, 0, 0))
golem.key(848, head=(30, 0, 0), body=(16, 0, 0), arm_r=(-8, 0, 0), arm_l=(-8, 0, 0))
golem.key(860, arm_r=(-48, 0, 0), arm_l=(-48, 0, 0))
golem.key(876, head=(32, 0, 0), body=(18, 0, 0), arm_r=(-50, 0, 0), arm_l=(-50, 0, 0))
flash(G_HURT, 877, hold=10, amt=0.8)
golem.key(882, head=(18, 0, 0), arm_r=(-10, 0, 0), arm_l=(-10, 0, 0))
root(golem, 880, loc=(0.3, 2.5, KNEEL_Z), roll=0)
root(golem, 891, loc=(0.5, 2.7, KNEEL_Z + 0.2), roll=90)
root(golem, 894, loc=(0.5, 2.7, KNEEL_Z + 0.16), roll=86)
hide(golem, 1, False); hide(golem, 902, True)
burst(902, (0.95, 3.15, 0.5), 40, "block/white_wool.png", spread=0.9, up=1.3, size=0.12, life=20, emission=0.6, gravity=0.8)
DROP = [(0.6, 3.3), (1.35, 3.1), (1.15, 3.6)]
for i, ig in enumerate(ingots):
    x, y = DROP[i]
    ig.rotation_euler = (0, 0, R(25 + 40 * i)); hide(ig, 1, True); hide(ig, 902, False)
    for f, z in [(902, 0.6), (908, 0.75), (914, 0.3), (918, 0.02), (1050, 0.02)]:
        ig.location = (x, y, z); ig.keyframe_insert("location", frame=f)
    hide(ig, 1051, True)
hide(poppy, 1, True); hide(poppy, 214, False); hide(poppy, 1051, True)
poppy.rotation_euler = (0, 0, 0)
for f, sc_ in [(1, 0.45), (1010, 0.45), (1017, 0.75)]:
    poppy.scale = (sc_, sc_, sc_); poppy.keyframe_insert("scale", frame=f)

# ---------------- ELDER (the village woke up)
root(elder, 1, loc=(1.8, -2.5, 0), yaw=180)
hide(elder, 1, True); hide(elder, 984, False); hide(elder, 1051, True)
elder.key(1, head=(0, 0, 0), body=(0, 0, 0))
walk(elder, 986, 1028, (1.8, -2.5, 0), (-0.2, 1.7, 0), 205, period=16, amp=30, bob=0.03, lean=4, arms=False)
root(elder, 1028, loc=(-0.2, 1.7, 0), yaw=205); root(elder, 1038, yaw=128)
elder.key(1028, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0)); elder.key(1040, head=(22, 0, 0))

# ---------------- TWIST: under the ground, the warden kneels before Herobrine
root(warden, 1050, loc=(0.5, 3.6, CAVE_Z - 3.0), yaw=180, pitch=0, roll=0)
hide(warden, 1051, False)
root(warden, 1051, loc=(0.5, 3.6, CAVE_Z - 0.6))
root(warden, 1066, loc=(0.5, 3.6, CAVE_Z - 0.62))
warden.key(1051, leg_r=(85, 0, 0), leg_l=(85, 0, 0), body=(10, 0, 0), head=(0, 0, 0), arm_r=(-10, 0, -6), arm_l=(-10, 0, 6))
for f in range(1052, 1076, 6):
    burst(f, (0.5, 3.6, CAVE_Z + 0.05), 5, "block/sculk.png", spread=0.8, up=1.2, size=0.07, life=14)
warden.key(1064, body=(24, 0, 0), head=(26, 0, 0))                     # bows
tendrils(1051, 1200, speed=0.3, amp=8)
root(hero, 1, loc=(0.5, 7.6, CAVE_Z), yaw=0, pitch=0, roll=0)
hero.key(1, head=(4, 0, 0), body=(0, 0, 0), arm_r=(0, 0, -3), arm_l=(0, 0, 3), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
hero.key(1100, head=(4, 0, 0)); hero.key(1128, head=(-6, 0, 0))        # slowly raises his head to the camera

mc.ease_all()

# the poppy follows the golem's hand, passes to the baby, rides with her, and is planted
def _local_pt(part, mode):
    vs = [v.co for v in part.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    cx = (min(xs) + max(xs)) / 2; cy = (min(ys) + max(ys)) / 2
    if mode == "hand":
        return Vector((cx, cy, min(zs) + 0.05))
    return Vector((cx, min(ys) - 0.04, min(zs)))
GH = _local_pt(golem["arm_r"], "hand"); BA = _local_pt(baby["arms"], "front")
PLANT = Vector((0.98, 2.9, 0.0))
for f in range(214, 1011):
    sc.frame_set(f)
    g = golem["arm_r"].matrix_world @ GH + Vector((0, 0, -0.18))
    b = baby["arms"].matrix_world @ BA
    if f <= 240:
        p_ = g
    elif f <= 246:
        t = (f - 240) / 6; t = t * t * (3 - 2 * t); p_ = g.lerp(b, t)
    else:
        p_ = b
    poppy.location = p_; poppy.keyframe_insert("location", frame=f)
for f, loc in [(1016, PLANT + Vector((0, 0, 0.05))), (1018, PLANT), (1170, PLANT)]:
    poppy.location = loc; poppy.keyframe_insert("location", frame=f)
sc.frame_set(1)

# ================================================================== lighting & grade
mc.sky(color=(0.09, 0.14, 0.30), strength=1.5)
mc.sun(rot=(55, 0, -35), energy=3.0, color=(0.62, 0.74, 1.0), name="Moon")
mc.sun(rot=(115, 0, 170), energy=3.6, color=(0.45, 0.75, 1.0), name="Rim")
for gx in (-4, 0, 4):
    mc.point_light((gx, 11.0, 0.6), energy=380, color=(0.1, 0.8, 0.9), size=1.5)
mc.point_light((-1.8, 0.8, 3.2), energy=850, color=(1.0, 0.7, 0.4), name="HeroKey", size=0.6)
mc.point_light((2.4, 2.0, 2.4), energy=450, color=(0.75, 0.85, 1.0), name="Fill", size=1.5)
mc.point_light((1.6, 0.9, 1.4), energy=160, color=(1.0, 0.75, 0.5), name="BabyFaceKey", size=0.5)
end_key = mc.point_light((1.7, 4.0, 1.3), energy=0, color=(1.0, 0.78, 0.55), name="EndKey", size=0.6)
for f, e in [(1, 0), (955, 0), (966, 260), (1050, 260), (1051, 0)]:
    end_key.data.energy = e; end_key.data.keyframe_insert("energy", frame=f)
bell_light = mc.point_light(BELL + Vector((0, 0.7, 1.6)), energy=0, color=(1, 0.85, 0.4), name="BellFlash", size=0.4)
for f, e in [(1, 0), (536, 0), (538, 700), (547, 120), (556, 650), (570, 80), (595, 0)]:
    bell_light.data.energy = e; bell_light.data.keyframe_insert("energy", frame=f)
for f, r in [(1, 0), (536, 0), (539, 32), (546, -24), (553, 18), (557, 30), (564, -22), (572, 14), (581, -7), (591, 3), (601, 0)]:
    bell.rotation_euler = (R(r), 0, 0); bell.keyframe_insert("rotation_euler", frame=f)
thunder = mc.point_light((0.5, 5.0, CAVE_Z + 4.0), energy=0, color=(0.85, 0.9, 1.0), name="Thunder", size=2.0)
for f, e in [(1, 0), (1134, 0), (1135, 6000), (1137, 1500), (1138, 7000), (1140, 0)]:
    thunder.data.energy = e; thunder.data.keyframe_insert("energy", frame=f)

# ================================================================== cameras
cam = mc.camera(lens=35)
SHOTS = []
def shot(f0, f1, a_loc, a_look, b_loc, b_look, lens0=35, lens1=None):
    mc.cam_key(cam, f0, a_loc, a_look, lens0)
    mc.cam_key(cam, f1, b_loc, b_look, lens1 or lens0)
    SHOTS.append((f0, f1))
C = CAVE_Z
shot(1, 54, (0.35, 7.0, 0.62), (0.2, 12.0, 0.85), (0.4, 3.4, 0.6), (0.3, 10.0, 0.8), 30)                # S1 hook
shot(55, 129, (2.4, 16.0, 5.2), (0.2, 1.0, 0.2), (2.1, 14.6, 4.6), (0.3, 0.5, 0.3), 26)                 # S2 establishing
shot(130, 219, (1.5, -1.3, 0.45), (0.1, 5.0, 1.5), (1.2, -0.9, 0.5), (0.0, 4.6, 1.6), 24)               # S3 roar, golem arrives
shot(220, 299, (4.4, 2.0, 1.35), (0.0, 2.15, 1.4), (4.1, 2.2, 1.35), (0.0, 2.25, 1.4), 35)              # S4 "go!"
shot(300, 381, (5.2, 6.2, 1.7), (0.0, 3.9, 1.6), (4.9, 6.0, 1.65), (0.0, 3.8, 1.6), 28)                 # S5a fight 3/4
shot(382, 421, (3.0, 3.9, 2.2), (0.0, 2.55, 2.2), (2.8, 3.8, 2.15), (0.0, 2.5, 2.2), 38)                # S5b close: cracks
shot(422, 520, (5.0, 6.0, 1.65), (0.0, 3.7, 1.6), (4.6, 6.2, 1.6), (0.0, 4.0, 1.6), 27)                 # S5c golem fights back
shot(521, 600, (4.6, -5.4, 1.15), (1.3, -8.3, 1.05), (4.2, -5.8, 1.1), (1.2, -8.5, 1.05), 30)           # S6 bell
shot(601, 639, (2.7, 4.0, 2.6), (0.1, 6.2, 2.6), (2.5, 4.2, 2.55), (0.1, 6.2, 2.6), 34)                 # S7a warden hears it
shot(640, 710, (6.6, 4.5, 1.6), (0.3, 4.5, 1.6), (6.4, 5.6, 1.55), (0.6, 5.7, 1.2), 26, 22)             # S7b THE punch
shot(711, 769, (-1.0, 1.5, 3.0), (1.2, 7.5, 1.4), (-0.85, 2.0, 2.85), (1.2, 7.5, 1.6), 32, 36)          # S7c warden rises, charges
shot(770, 786, (-1.7, 0.4, 2.5), (0.9, 6.2, 1.7), (-1.9, 0.2, 2.4), (0.8, 5.8, 1.6), 26)                  # S7d the boom flies at us
shot(787, 812, (6.8, 5.2, 1.9), (0.6, 5.0, 1.1), (6.6, 5.0, 1.8), (0.5, 4.8, 1.0), 20)                    # S7e warden digs away, golem drops
shot(813, 918, (4.2, 1.2, 1.15), (0.45, 2.4, 0.95), (3.6, 1.5, 1.0), (0.5, 2.35, 0.9), 30, 34)            # S8 hug, he falls
shot(919, 965, (1.62, 2.5, 0.78), (0.6, 1.9, 0.88), (1.55, 2.44, 0.8), (0.6, 1.9, 0.88), 30, 34)         # S9a baby crying
shot(966, 1035, (1.9, 4.6, 0.62), (0.9, 2.6, 0.5), (1.6, 4.2, 0.56), (0.9, 2.6, 0.48), 30, 34)            # S9b plants his poppy
shot(1036, 1050, (1.25, 3.45, 0.5), (0.98, 2.9, 0.08), (1.04, 3.0, 0.22), (0.98, 2.88, -0.3), 40, 55)     # S9c down into the ground
shot(1051, 1095, (1.3, 0.4, C + 2.2), (0.5, 4.5, C + 3.4), (1.15, 0.7, C + 0.95), (0.5, 7.6, C + 1.45), 28, 30)   # S10a cave reveal
shot(1096, 1170, (0.5, 5.7, C + 1.65), (0.5, 7.6, C + 1.72), (0.5, 6.15, C + 1.7), (0.5, 7.6, C + 1.74), 38, 48)  # S10b Herobrine

for fc in getattr(cam.animation_data.action, "fcurves", []):
    for k in fc.keyframe_points:
        if any(int(k.co.x) == f1 for _, f1 in SHOTS):
            k.interpolation = "CONSTANT"
        else:
            k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
for fc in cam.animation_data.action.fcurves:
    if fc.data_path == "rotation_euler":
        n = fc.modifiers.new("NOISE"); n.scale = 45; n.strength = 0.004
    if fc.data_path == "location":
        for (fs, fe, s, st) in [(312, 330, 5, 0.05), (348, 362, 5, 0.04), (378, 394, 5, 0.06), (402, 416, 4, 0.05),
                                (442, 456, 5, 0.04), (474, 488, 5, 0.05), (512, 521, 4, 0.05), (671, 705, 4, 0.09), (695, 707, 3, 0.07),
                                (758, 770, 3, 0.02), (770, 790, 3, 0.11), (888, 898, 4, 0.03), (1134, 1141, 3, 0.06)]:
            n = fc.modifiers.new("NOISE"); n.scale = s; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 1, 8

# ================================================================== render
mc.setup_render(preview=PREVIEW, samples=40)
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Punchy"
except Exception:
    sc.view_settings.look = "None"
for f, e in [(1, -6.0), (8, 0.0), (1044, 0.0), (1050, -2.5), (1051, 0.8), (1134, 0.8), (1135, 3.0), (1138, 3.0), (1140, -10.0), (1170, -10.0)]:
    sc.view_settings.exposure = e; sc.view_settings.keyframe_insert("exposure", frame=f)
sc.render.use_motion_blur = not PREVIEW
sc.render.motion_blur_shutter = 0.35
try:
    sc.render.motion_blur_position = "START"
except Exception:
    pass
sc.frame_start, sc.frame_end = START, END
sc.frame_step = int(os.getenv("STEP") or 1)
bpy.ops.render.render(animation=True)
