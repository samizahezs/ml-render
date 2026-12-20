"""The Last Guardian v2 - 30s Minecraft short. 1080x1920, 30fps, 900 frames.
Rewritten for story clarity (establishing geography, visible contact + reaction on every hit,
motivated bell, readable defeat/retreat, readable death and ending) and smooth eased motion.
Run: blender -b --python mcstudio/last_guardian_v2.py -- START END
World axes: +Y = deep dark (threat), -Y = village (safety). Rigs face -Y at yaw 0.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
START, END = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 900)
PREVIEW = os.getenv("PREVIEW") == "1"
random.seed(11)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 1, 900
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
for f, e in [(1, 0.05), (498, 0.05), (504, 7.0), (900, 7.0)]:
    wb.inputs["Emission Strength"].default_value = e; wb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
win_lights = []
for (loc, size), d in zip(WINDOWS, [(0, 0.8, 0), (0.8, 0, 0), (0, 0.8, 0)]):
    wl = mc.point_light(Vector(loc) + Vector(d) + Vector((0, 0, 0.5)), energy=0, color=(1.0, 0.7, 0.35), size=0.6)
    for f, e in [(1, 0), (499, 0), (506, 260), (900, 260)]:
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

# warden: bioluminescent pulse (heartbeat) + hurt flash
wmat = warden["body"].data.materials[0]
wbsdf = wmat.node_tree.nodes["Principled BSDF"]
glow = wmat.node_tree.nodes.new("ShaderNodeTexImage"); glow.image = mc._img("entity/warden/warden_bioluminescent_layer.png"); glow.interpolation = "Closest"
wmat.node_tree.links.new(glow.outputs["Color"], wbsdf.inputs["Emission Color"])
for f in range(1, 901, 24):
    for ff, v in [(f, 0.8), (f + 4, 4.5), (f + 14, 0.8)]:
        wbsdf.inputs["Emission Strength"].default_value = v; wbsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=ff)
W_HURT = add_hurt(wmat)

def tendrils(f0, f1, speed=0.5, amp=15):
    for f in range(f0, f1 + 1, 3):
        a = math.sin(f * speed) * amp
        warden.key(f, tendril_r=(0, -a, 0), tendril_l=(0, a, 0))

# ================================================================== ACTING
# ---------------- BABY
root(baby, 1, loc=(0.1, 9.5, 0), yaw=0, pitch=0, roll=0)
baby.key(1, head=(0, 0, 0), body=(0, 0, 0), arms=(-43, 0, 0))
walk(baby, 1, 112, (0.1, 9.5, 0), (0.4, 1.5, 0), 0, period=8, amp=50, bob=0.05, lean=10, arms=False, ramp=False, head=False)
baby.key(30, head=(-6, 0, 0)); baby.key(36, head=(-4, 0, 75)); baby.key(44, head=(-4, 0, 70)); baby.key(50, head=(-6, 0, 0))   # glance back
# trip at 112: falls forward on the face (toward the village)
root(baby, 112, loc=(0.4, 1.5, 0), yaw=0, pitch=0)
root(baby, 117, loc=(0.4, 1.35, 0.04), pitch=40)
root(baby, 122, loc=(0.4, 1.2, 0.12), pitch=82)
root(baby, 126, loc=(0.4, 1.15, 0.10), pitch=76)
baby.key(112, leg_r=(40, 0, 0), leg_l=(-30, 0, 0)); baby.key(122, leg_r=(-10, 0, 0), leg_l=(-15, 0, 0), head=(-20, 0, 0))
# gets up, turns to see the warden, trembles
root(baby, 140, pitch=76); root(baby, 156, loc=(0.4, 1.2, 0.0), pitch=0)
baby.key(156, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
root(baby, 160, yaw=0); root(baby, 172, yaw=170)
for i, f in enumerate(range(174, 214, 3)):
    baby.key(f, head=(-12 + (i % 2) * 4, 0, (i % 2) * 6 - 3), body=(-4, 0, 0))   # shaking, looking up
baby.key(214, head=(-20, 0, 0), body=(-4, 0, 0))
# golem points: baby nods, turns, runs to the village
baby.key(250, head=(-22, 0, 0)); baby.key(256, head=(8, 0, 0)); baby.key(261, head=(-18, 0, 0)); baby.key(266, head=(5, 0, 0))
root(baby, 266, yaw=170); root(baby, 274, yaw=0)
walk(baby, 276, 455, (0.4, 1.2, 0), (1.5, -7.45, 0), 0, period=8, amp=50, bob=0.05, lean=10, arms=False)
# rings the bell: crouch, jump, head bumps the bell twice
root(baby, 455, loc=(1.5, -7.45, 0), yaw=0)
baby.key(455, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), head=(-25, 0, 0))
for j0 in (464, 484):
    root(baby, j0, loc=(1.5, -7.45, 0.0)); baby.key(j0, head=(-25, 0, 0), body=(6, 0, 0))
    root(baby, j0 + 3, loc=(1.5, -7.45, -0.05)); baby.key(j0 + 3, leg_r=(-20, 0, 0), leg_l=(-20, 0, 0))
    root(baby, j0 + 8, loc=(1.5, -7.55, 0.18)); baby.key(j0 + 8, leg_r=(10, 0, 0), leg_l=(10, 0, 0), head=(-35, 0, 0), body=(-6, 0, 0))
    root(baby, j0 + 14, loc=(1.5, -7.45, 0.0)); baby.key(j0 + 14, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(-20, 0, 0), body=(0, 0, 0))
root(baby, 505, yaw=0); root(baby, 515, yaw=170)            # looks back toward the fight
baby.key(515, head=(-5, 0, 0))
breathe(baby, 516, 780, period=36, arms=False)
# ending: returns to the drops, picks the poppy and plants it
walk(baby, 790, 830, (-1.6, -0.9, 0), (-1.6, 2.4, 0), 180, period=8, amp=45, bob=0.05, lean=8, arms=False)
root(baby, 830, loc=(-1.6, 2.4, 0), yaw=180)
baby.key(830, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
root(baby, 840, yaw=95)                                     # turns to the drops (toward +X)
baby.key(844, head=(25, 0, 0))                              # looks down at them
walk(baby, 846, 856, (-1.6, 2.4, 0), (-1.25, 2.4, 0), 95, period=10, amp=25, bob=0.02, lean=0, arms=False, ramp=False)
baby.key(858, body=(0, 0, 0), head=(25, 0, 0)); baby.key(864, body=(38, 0, 0), head=(20, 0, 0))   # bends to pick up
baby.key(870, body=(0, 0, 0), head=(10, 0, 0))
baby.key(874, body=(32, 0, 0), head=(25, 0, 0))             # plants it
baby.key(880, body=(0, 0, 0), head=(30, 0, 0))
root(baby, 880, loc=(-1.25, 2.4, 0)); root(baby, 890, loc=(-1.45, 2.4, 0))
baby.key(900, head=(34, 0, 0))

# ---------------- WARDEN
root(warden, 1, loc=(0.3, 14.0, 0), yaw=0, pitch=0, roll=0)
warden.key(1, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
walk(warden, 1, 129, (0.3, 14.0, 0), (0.25, 10.2, 0), 0, period=26, amp=20, bob=0.06, lean=6, sway=6, head=False)
walk(warden, 130, 198, (0.25, 10.2, 0), (0.1, 5.3, 0), 0, period=24, amp=22, bob=0.06, lean=8, sway=6, head=False)
tendrils(1, 198, speed=0.45, amp=14)
for f in range(1, 198, 10):                                 # sniffing head sway
    warden.key(f, head=(math.sin(f * 0.13) * 6, 0, math.sin(f * 0.07) * 16))
# roar 200-222
root(warden, 199, loc=(0.1, 5.3, 0), yaw=0)
warden.key(199, head=(0, 0, 0), body=(4, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))
warden.key(204, body=(10, 0, 0), head=(12, 0, 0))                                                   # anticipation
warden.key(210, body=(-14, 0, 0), head=(-30, 0, 0), arm_r=(-20, 0, -45), arm_l=(-20, 0, 45), tendril_r=(0, -35, 0), tendril_l=(0, 35, 0))
warden.key(224, body=(-12, 0, 0), head=(-26, 0, 0), arm_r=(-15, 0, -40), arm_l=(-15, 0, 40), tendril_r=(0, -30, 0), tendril_l=(0, 30, 0))
warden.key(234, body=(2, 0, 0), head=(0, 0, 0), arm_r=(0, 0, -5), arm_l=(0, 0, 5), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))
breathe(warden, 236, 296, period=40, amt=2.5)
tendrils(236, 296, speed=0.4, amp=10)

# fight: helper for an overhead double slam by the warden onto the golem
def warden_slam(f, lunge_to=4.95, base=5.3):
    root(warden, f - 14, loc=(0.1, base, 0))
    warden.key(f - 14, arm_r=(0, 0, -5), arm_l=(0, 0, 5), body=(2, 0, 0), head=(0, 0, 0))
    warden.key(f - 5, arm_r=(-200, 0, -8), arm_l=(-200, 0, 8), body=(-16, 0, 0), head=(-14, 0, 0))   # wind up, lean back
    root(warden, f - 5, loc=(0.1, base + 0.15, 0))
    warden.key(f - 2, arm_r=(-150, 0, -6), arm_l=(-150, 0, 6))
    warden.key(f, arm_r=(-88, 0, -4), arm_l=(-88, 0, 4), body=(18, 0, 0), head=(10, 0, 0))            # contact
    root(warden, f, loc=(0.1, lunge_to, 0))
    warden.key(f + 5, arm_r=(-70, 0, -4), arm_l=(-70, 0, 4), body=(12, 0, 0))
    warden.key(f + 16, arm_r=(-10, 0, -5), arm_l=(-10, 0, 5), body=(3, 0, 0), head=(0, 0, 0))
    root(warden, f + 16, loc=(0.1, base, 0))

def golem_hit(f, push=0.3, stage=None, y_from=3.0):
    """golem takes a hit: flash red, recoil back (+ toward village), cracks grow, debris."""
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
    """golem right-hand punch: wind back, step in, contact at f."""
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

# E1 warden slams (contact 316)
warden_slam(316); golem_hit(316, push=0.3, stage="low", y_from=3.0)
# E2 golem counter-punch (contact 350): warden rocks back
golem_punch(350, 2.7, lunge=0.6); warden_hit(350, 5.3, knock=0.45)
# E3 warden furious double slam (contact 380)
warden_slam(380, lunge_to=4.75, base=5.75); golem_hit(380, push=0.35, stage="medium", y_from=2.94)
# E4 in close-up (contact 404): cracks high
warden_slam(404, lunge_to=4.55, base=5.75); golem_hit(404, push=0.25, stage="high", y_from=2.53)
# golem, hurt, looks down then up again: still standing
golem.key(412, head=(20, 0, 0), body=(8, 0, 0)); golem.key(428, head=(-6, 0, 0), body=(-2, 0, 0))
breathe(golem, 430, 560, period=30, amt=3)
breathe(warden, 430, 530, period=34, amt=3)
tendrils(296, 530, speed=0.5, amp=12)

# bell rings (468, 488): warden hears it -> tendrils go wild, turns to the sound and steps around the golem
tendrils(536, 600, speed=1.6, amp=40)
root(warden, 536, loc=(0.1, 5.75, 0), yaw=0)
warden.key(536, head=(0, 0, 0), body=(2, 0, 0))
warden.key(546, head=(-18, 0, 38), body=(-4, 0, 8))      # jerks toward the sound (village, over golem's shoulder)
warden.key(566, head=(-14, 0, 42))
root(warden, 572, yaw=0); root(warden, 584, yaw=28)       # turns to go around
walk(warden, 584, 604, (0.1, 5.75, 0), (1.0, 5.35, 0), 28, period=20, amp=18, bob=0.05, lean=8, ramp=False)

# THE punch (contact 608): long anticipation, slow-mo feel, warden launched backwards
golem.key(560, arm_r=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
root(golem, 572, loc=(0, 2.53, 0), yaw=180)
golem.key(578, head=(0, 0, -14))                            # golem tracks the warden
golem.key(582, arm_r=(10, 0, -6), body=(-4, 0, -6))
golem.key(600, arm_r=(62, 0, -14), body=(-14, 0, -14), head=(-4, 0, 6), leg_r=(-14, 0, 0), leg_l=(12, 0, 0))   # big wind up
root(golem, 600, loc=(0.15, 2.4, 0), yaw=176)
golem.key(608, arm_r=(-104, 0, -4), body=(20, 0, 5), head=(10, 0, -10), leg_r=(22, 0, 0), leg_l=(-16, 0, 0))   # PUNCH
root(golem, 608, loc=(0.45, 3.35, 0), yaw=184)
golem.key(620, arm_r=(-96, 0, -4), body=(16, 0, 4))
golem.key(650, arm_r=(-20, 0, 0), body=(6, 0, 2), head=(4, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(golem, 650, loc=(0.4, 3.2, 0), yaw=182)
flash(W_HURT, 608, hold=8)
burst(609, (0.9, 4.9, 1.9), 28, "block/sculk.png", spread=1.8, up=3.0, size=0.1, emission=1.5)
# warden flies back (arc), lands on its back, dust
root(warden, 604, loc=(1.0, 5.35, 0), yaw=28, pitch=0)
warden.key(604, body=(0, 0, 0), head=(-10, 0, 20), arm_r=(0, 0, -5), arm_l=(0, 0, 5), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
warden.key(610, body=(-25, 0, 0), head=(-35, 0, 10), arm_r=(40, 0, -60), arm_l=(40, 0, 60), leg_r=(-30, 0, 0), leg_l=(-20, 0, 0))
root(warden, 610, loc=(1.15, 6.0, 0.3), pitch=-18)
root(warden, 620, loc=(1.15, 6.9, 0.8), pitch=-48)
root(warden, 630, loc=(1.2, 7.5, 0.35), pitch=-80)
root(warden, 634, loc=(1.2, 7.6, 0.22), pitch=-86)
root(warden, 640, loc=(1.2, 7.65, 0.25), pitch=-82)
warden.key(634, arm_r=(10, 0, -70), arm_l=(10, 0, 70), leg_r=(-10, 0, 0), leg_l=(5, 0, 0), head=(-10, 0, 0))
burst(631, (1.2, 7.7, 0.2), 30, "block/deepslate.png", spread=1.6, up=2.2, size=0.11, life=26)
# gets up slowly, stares at the golem, then digs away into the ground
root(warden, 650, pitch=-82); root(warden, 668, loc=(1.2, 7.5, 0.0), pitch=0, yaw=-8)
warden.key(668, arm_r=(0, 0, -5), arm_l=(0, 0, 5), leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(6, 0, 0), head=(14, 0, 0))
tendrils(650, 700, speed=0.25, amp=6)
warden.key(676, head=(4, 0, 0), body=(10, 0, 0))
root(warden, 676, loc=(1.2, 7.5, 0.0)); root(warden, 699, loc=(1.2, 7.5, -3.2))   # sinks (Minecraft dig)
warden.key(699, body=(25, 0, 0), arm_r=(-30, 0, -10), arm_l=(-30, 0, 10))
for f in range(676, 700, 5):
    burst(f, (1.2, 7.5, 0.05), 8, "block/sculk.png", spread=1.0, up=1.8, size=0.08, life=18)
hide(warden, 1, False); hide(warden, 700, True)

# ---------------- GOLEM
root(golem, 1, loc=(-8.0, 2.9, 0), yaw=90, pitch=0, roll=0)
golem.key(1, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
walk(golem, 150, 212, (-8.0, 2.9, 0), (0.0, 3.0, 0), 90, period=14, amp=32, bob=0.05, lean=10, sway=3, head=False)
root(golem, 212, loc=(0.0, 3.0, 0), yaw=90)
golem.key(212, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0))
golem.key(208, head=(0, 0, 40)); golem.key(214, head=(0, 0, 70))                      # head leads the turn
root(golem, 213, yaw=90); root(golem, 222, yaw=180)
golem.key(224, head=(0, 0, 0), body=(-4, 0, 0))
golem.key(230, body=(2, 0, 0))
# looks back at the baby and points to the village: GO!
golem.key(236, head=(0, 0, 0), body=(0, 0, 0), arm_r=(0, 0, 0))
golem.key(246, head=(-8, 0, -112), body=(0, 0, -22))
golem.key(252, arm_r=(78, 0, -18))                       # arm points back (toward the village)
golem.key(256, arm_r=(84, 0, -18))
golem.key(270, arm_r=(80, 0, -18), head=(-6, 0, -110))
golem.key(282, arm_r=(0, 0, -6), head=(0, 0, 0), body=(-4, 0, 0))                   # turns back to face the warden
golem.key(290, body=(6, 0, 0), arm_r=(-12, 0, -10), arm_l=(-12, 0, 10), leg_r=(-6, 0, 0), leg_l=(6, 0, 0))  # stance
golem.key(300, body=(4, 0, 0))
# death 700-772: wobble, looks back at the safe village, kneels, tips over like Minecraft, poof
root(golem, 690, loc=(0.4, 3.2, 0), yaw=182, pitch=0, roll=0)
golem.key(690, body=(4, 0, 0), head=(0, 0, 0), arm_r=(-6, 0, 0), arm_l=(-6, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
golem.key(702, body=(10, 0, -6), head=(12, 0, 0))
root(golem, 704, roll=4); root(golem, 712, roll=-3); root(golem, 720, roll=0)
golem.key(722, body=(2, 0, -18), head=(-4, 0, -105))         # looks back at the village lights
golem.key(740, head=(12, 0, -105))                         # small nod: she's safe
golem.key(748, head=(14, 0, 30), body=(14, 0, 0))
root(golem, 748, loc=(0.4, 3.2, 0)); root(golem, 758, loc=(0.4, 3.2, -0.42))         # knees buckle
golem.key(758, leg_r=(-75, 0, 0), leg_l=(-75, 0, 0), body=(22, 0, 0), arm_r=(-14, 0, 0), arm_l=(-14, 0, 0), head=(20, 0, 0))
flash(G_HURT, 760, hold=14, amt=0.8)
root(golem, 760, loc=(0.4, 3.2, -0.42), roll=0)
root(golem, 770, loc=(0.1, 3.2, -0.2), roll=90)           # tips over sideways (away from camera)
root(golem, 773, loc=(0.1, 3.2, -0.24), roll=86)
hide(golem, 1, False); hide(golem, 782, True)
burst(782, (-1.0, 3.2, 0.5), 46, "block/white_wool.png", spread=1.2, up=1.6, size=0.13, life=30, emission=0.6, gravity=0.8)
# drops pop out
DROP = [(-0.85, 2.15), (-0.45, 2.55), (-0.95, 2.75)]
for i, ig in enumerate(ingots):
    x, y = DROP[i]
    ig.rotation_euler = (0, 0, R(25 + 40 * i)); hide(ig, 1, True); hide(ig, 782, False)
    for f, z in [(782, 0.6), (788, 0.75), (794, 0.3), (798, 0.02), (900, 0.02)]:
        ig.location = (x, y, z); ig.keyframe_insert("location", frame=f)
hide(poppy, 1, True); hide(poppy, 782, False)
for f, loc, rot in [(782, (-0.7, 2.45, 0.6), (R(90), 0, 0)), (790, (-0.7, 2.45, 0.05), (R(90), 0, 0)), (862, (-0.7, 2.45, 0.05), (R(90), 0, 0)),
                    (866, (-0.95, 2.4, 0.45), (0, 0, 0)), (872, (-0.95, 2.4, 0.42), (0, 0, 0)), (876, (-0.78, 2.4, 0.0), (0, 0, 0)), (900, (-0.78, 2.4, 0.0), (0, 0, 0))]:
    poppy.location = loc; poppy.rotation_euler = rot
    poppy.keyframe_insert("location", frame=f); poppy.keyframe_insert("rotation_euler", frame=f)

# ---------------- ELDER (village wakes up; comes to stand behind the baby at the end)
root(elder, 1, loc=(-3.6, -1.0, 0), yaw=180)
hide(elder, 1, True); hide(elder, 834, False)
elder.key(1, head=(0, 0, 0), body=(0, 0, 0))
walk(elder, 836, 884, (-3.6, -1.0, 0), (-3.3, 2.9, 0), 175, period=16, amp=30, bob=0.03, lean=4, arms=False)
root(elder, 884, loc=(-3.3, 2.9, 0), yaw=110)
elder.key(884, leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(0, 0, 0)); elder.key(896, head=(22, 0, 0))

mc.ease_all()

# ================================================================== lighting & grade
mc.sky(color=(0.09, 0.14, 0.30), strength=1.5)
mc.sun(rot=(55, 0, -35), energy=3.0, color=(0.62, 0.74, 1.0), name="Moon")
mc.sun(rot=(115, 0, 170), energy=3.6, color=(0.45, 0.75, 1.0), name="Rim")
for gx in (-4, 0, 4):
    mc.point_light((gx, 11.0, 0.6), energy=380, color=(0.1, 0.8, 0.9), size=1.5)
mc.point_light((-1.8, 0.8, 3.2), energy=850, color=(1.0, 0.7, 0.4), name="HeroKey", size=0.6)
mc.point_light((2.4, 2.0, 2.4), energy=450, color=(0.75, 0.85, 1.0), name="Fill", size=1.5)
bell_light = mc.point_light(BELL + Vector((0, 0.7, 1.6)), energy=0, color=(1, 0.85, 0.4), name="BellFlash", size=0.4)
for f, e in [(1, 0), (471, 0), (473, 700), (482, 120), (491, 650), (505, 80), (530, 0)]:
    bell_light.data.energy = e; bell_light.data.keyframe_insert("energy", frame=f)
for f, r in [(1, 0), (471, 0), (474, 32), (481, -24), (488, 18), (492, 30), (499, -22), (507, 14), (516, -7), (526, 3), (536, 0)]:
    bell.rotation_euler = (R(r), 0, 0); bell.keyframe_insert("rotation_euler", frame=f)

# ================================================================== cameras
cam = mc.camera(lens=35)
SHOTS = []
def shot(f0, f1, a_loc, a_look, b_loc, b_look, lens0=35, lens1=None):
    mc.cam_key(cam, f0, a_loc, a_look, lens0)
    mc.cam_key(cam, f1, b_loc, b_look, lens1 or lens0)
    SHOTS.append((f0, f1))
# S1 hook: baby runs at us, warden glowing far behind
shot(1, 54, (0.35, 7.0, 0.62), (0.2, 12.0, 0.85), (0.4, 3.4, 0.6), (0.3, 10.0, 0.8), 30)
# S2 establishing: high, behind the warden -> baby -> village with bell + lanterns
shot(55, 129, (2.4, 16.0, 5.2), (0.2, 1.0, 0.2), (2.1, 14.6, 4.6), (0.3, 0.5, 0.3), 26)
# S3 low behind the fallen baby: warden comes, roars; golem steps in from the left
shot(130, 219, (1.5, -1.3, 0.45), (0.1, 5.0, 1.5), (1.2, -0.9, 0.5), (0.0, 4.6, 1.6), 24)
# S4 side: golem looks back and points "go"; baby nods and runs (warden right, village left)
shot(220, 299, (4.4, 2.0, 1.35), (0.0, 2.15, 1.4), (4.1, 2.2, 1.35), (0.0, 2.25, 1.4), 35)
# S5a fight wide side
shot(300, 381, (5.2, 6.2, 1.7), (0.0, 3.9, 1.6), (4.9, 6.0, 1.65), (0.0, 3.8, 1.6), 28)
# S5b close 3/4 on the golem's face: last hit, cracks high
shot(382, 425, (3.0, 3.9, 2.2), (0.0, 2.55, 2.2), (2.8, 3.8, 2.15), (0.0, 2.5, 2.2), 38)
# S5c wide: hurt but standing
shot(426, 455, (4.9, 6.0, 1.65), (0.0, 3.6, 1.6), (4.7, 5.9, 1.6), (0.0, 3.5, 1.6), 28)
# S6 the bell: baby jumps and rings it; house windows light up behind
shot(456, 535, (4.6, -5.4, 1.15), (1.3, -8.3, 1.05), (4.2, -5.8, 1.1), (1.2, -8.5, 1.05), 30)
# S7a warden hears the bell
shot(536, 574, (2.7, 3.6, 2.6), (0.1, 5.8, 2.6), (2.5, 3.8, 2.55), (0.1, 5.8, 2.6), 34)
# S7b THE punch, wide, warden launched (pan follows)
shot(575, 645, (6.6, 4.5, 1.6), (0.3, 4.5, 1.6), (6.4, 5.6, 1.55), (0.6, 5.7, 1.2), 26, 22)
# S7c over the golem's shoulder: warden gets up and digs away
shot(646, 699, (-1.0, 1.5, 3.0), (1.2, 7.5, 1.0), (-0.9, 1.8, 2.9), (1.2, 7.5, 0.7), 32)
# S8 the golem falls (full body, side)
shot(700, 789, (4.4, 1.7, 1.4), (-0.2, 3.1, 1.25), (4.0, 2.0, 1.1), (-0.4, 3.1, 0.8), 30)
# S9 the baby plants the poppy (low side, drops in front, nothing blocking)
shot(790, 900, (2.5, 0.9, 0.55), (-1.0, 2.45, 0.5), (1.6, 1.6, 0.48), (-1.1, 2.45, 0.45), 30, 36)

for fc in getattr(cam.animation_data.action, "fcurves", []):
    for k in fc.keyframe_points:
        if any(int(k.co.x) == f1 for _, f1 in SHOTS):
            k.interpolation = "CONSTANT"
        else:
            k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
# camera noise: gentle handheld everywhere, stronger on impacts
for fc in cam.animation_data.action.fcurves:
    if fc.data_path == "rotation_euler":
        n = fc.modifiers.new("NOISE"); n.scale = 45; n.strength = 0.004
    if fc.data_path == "location":
        for (fs, fe, s, st) in [(312, 330, 5, 0.05), (348, 362, 5, 0.04), (378, 394, 5, 0.06), (402, 416, 4, 0.05), (606, 640, 4, 0.09), (630, 642, 3, 0.07), (758, 774, 4, 0.04)]:
            n = fc.modifiers.new("NOISE"); n.scale = s; n.strength = st; n.use_restricted_range = True
            n.frame_start, n.frame_end, n.blend_in, n.blend_out = fs, fe, 1, 8

# ================================================================== render
mc.setup_render(preview=PREVIEW, samples=40)
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Punchy"
except Exception:
    sc.view_settings.look = "None"
for f, e in [(1, -6.0), (8, 0.0), (884, 0.0), (900, -6.0)]:
    sc.view_settings.exposure = e; sc.view_settings.keyframe_insert("exposure", frame=f)
sc.render.use_motion_blur = not PREVIEW
sc.render.motion_blur_shutter = 0.35
try:
    sc.render.motion_blur_position = "START"     # shutter opens at the frame: no smear across cuts
except Exception:
    pass
sc.frame_start, sc.frame_end = START, END
sc.frame_step = int(os.getenv("STEP") or 1)
bpy.ops.render.render(animation=True)
