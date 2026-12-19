"""The Last Guardian - 30s Minecraft short. 1080x1920, 30fps, 900 frames.
Run: blender -b --python mcstudio/last_guardian.py -- START END
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
START, END = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 900)
PREVIEW = os.getenv("PREVIEW") == "1"
random.seed(7)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 1, 900

# ------------------------------------------------------------------ world
B = {}
for x in range(-14, 15):
    for y in range(-18, 24):
        dark = y >= 6 + (abs(x) % 3)          # deep-dark side (far), ragged border
        top = "sculk" if dark and (x * 7 + y * 3) % 5 else ("deepslate" if dark else "grass")
        B[(x, y, -1)] = top
        B[(x, y, -2)] = "deepslate" if dark else "dirt"
# village path to the bell
for y in range(-14, 2):
    for x in (-1, 0):
        B[(x, y, -1)] = "dirt_path"
# trees and a small house edge on the village side
for tx, ty, h in [(-6, -4, 5), (6, -8, 6), (-8, -13, 5), (7, 1, 5), (-9, 4, 6)]:
    mc.tree(B, tx, ty, 0, h)
for x in range(3, 8):
    for z in range(0, 4):
        B[(x, -14, z)] = "oak_planks" if z < 3 else "oak_log"
        B[(x, -18, z)] = "oak_planks"
# rocky walls of the deep dark
for x in range(-14, 15):
    for z in range(0, 3 + abs(x) % 4):
        if abs(x) > 4:
            B[(x, 18 + (x % 3), z)] = "deepslate"
mc.voxels(B)

# ------------------------------------------------------------------ props
def sprite(tex, size_px, name):
    m = mc.material([tex], alpha=True)
    s = size_px * mc.PX
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-s / 2, 0, 0), (s / 2, 0, 0), (s / 2, 0, s), (-s / 2, 0, s)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob

def cube(name, size, tex, loc, emission=0.0, tint=None):
    me = bpy.data.meshes.new(name)
    v, f, u = mc._box_mesh(name, -size[0] / 2 / mc.PX, -size[1] / 2 / mc.PX, 0, size[0] / mc.PX, size[1] / mc.PX, size[2] / mc.PX, 0, 0, 16, 16, 16, 64, 32)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = (float((i % 4) in (1, 2)), float((i % 4) in (2, 3)))
    me.materials.append(mc.material([tex], emission=emission, tint=tint))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = loc
    return ob

# bell: oak post frame + gold bell
BELL = Vector((1.2, -11.5, 0))
for dx in (-0.6, 0.6):
    p = cube("BellPost", (0.25, 0.25, 2.4), "block/oak_log.png", BELL + Vector((dx, 0, 0)))
cube("BellBeam", (1.5, 0.25, 0.25), "block/oak_planks.png", BELL + Vector((0, 0, 2.3)))
bell = cube("Bell", (0.5, 0.5, 0.6), "block/gold_block.png", BELL + Vector((0, 0, 1.6)), emission=0.3)
bell.rotation_mode = "XYZ"
# lanterns (warm practical lights)
for lp in [(-1.8, -3, 0), (2.2, -9, 0), (-2.2, -12, 0)]:
    cube("LampPost", (0.22, 0.22, 1.2), "block/oak_fence.png" if os.path.exists(os.path.join(mc.TEX, "block/oak_fence.png")) else "block/oak_planks.png", Vector(lp)); cube("Lamp", (0.4, 0.4, 0.4), "block/glowstone.png", Vector(lp) + Vector((0, 0, 1.2)), emission=5.0)
    mc.point_light(Vector(lp) + Vector((0, -0.5, 1.4)), energy=150, color=(1.0, 0.62, 0.25), size=0.3)
# poppy the golem holds/drops, and iron ingots
poppy = sprite("block/poppy.png", 16, "Poppy")
ingots = [sprite("item/iron_ingot.png", 10, f"Ingot{i}") for i in range(3)]

# ------------------------------------------------------------------ characters
golem = mc.iron_golem("Golem", crack=None)
warden = mc.warden("Warden")
baby = mc.villager("Baby", baby=True, profession=None)
steve = mc.steve("Steve")

# golem crack stages: separate materials swapped by keyframed visibility is costly;
# instead layer crack textures with animated mix factors.
gmat = golem["body"].data.materials[0]
nt = gmat.node_tree
bsdf = nt.nodes["Principled BSDF"]
base_link = bsdf.inputs["Base Color"].links[0]
col = base_link.from_socket
CRACK = {}
for stage in ("low", "medium", "high"):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = mc._img(f"entity/iron_golem/iron_golem_crackiness_{stage}.png"); t.interpolation = "Closest"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
    nt.links.new(t.outputs["Alpha"], mul.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[1]); nt.links.new(t.outputs["Color"], mx.inputs[2])
    col = mx.outputs[0]; CRACK[stage] = mul.inputs[1]
nt.links.new(col, bsdf.inputs["Base Color"])

_crack_state = {"stage": None}
def crack(stage, frame):
    for s, sock in CRACK.items():
        sock.default_value = 1.0 if s == _crack_state["stage"] else 0.0; sock.keyframe_insert("default_value", frame=frame - 1)
    for s, sock in CRACK.items():
        sock.default_value = 1.0 if s == stage else 0.0; sock.keyframe_insert("default_value", frame=frame)
    _crack_state["stage"] = stage

# warden glow: emission on bioluminescent layer pulsing with heartbeat
wmat = warden["body"].data.materials[0]
wb = wmat.node_tree.nodes["Principled BSDF"]
glow = wmat.node_tree.nodes.new("ShaderNodeTexImage"); glow.image = mc._img("entity/warden/warden_bioluminescent_layer.png"); glow.interpolation = "Closest"
wmat.node_tree.links.new(glow.outputs["Color"], wb.inputs["Emission Color"])
for f in range(1, 901, 24):  # heartbeat pulse every 0.8s
    wb.inputs["Emission Strength"].default_value = 0.6; wb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    wb.inputs["Emission Strength"].default_value = 4.0; wb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f + 4)
    wb.inputs["Emission Strength"].default_value = 0.6; wb.inputs["Emission Strength"].keyframe_insert("default_value", frame=f + 12)

def hide(ob_or_rig, frame, hidden):
    obs = [ob_or_rig.root] + [p[0] for p in ob_or_rig.parts.values()] if isinstance(ob_or_rig, mc.Rig) else [ob_or_rig]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)

def stepcycle(rig, f0, f1, p0, p1, rot, period=12, amp=32, arms=True, bob=0.03):
    """walk from p0 to p1 between frames with limb swing + bob."""
    for f in range(f0, f1 + 1, max(1, period // 4)):
        t = (f - f0) / max(1, (f1 - f0))
        pos = Vector(p0).lerp(Vector(p1), t)
        ph = (f - f0) / period * 2 * math.pi
        pos.z += abs(math.sin(ph)) * bob
        s = math.sin(ph) * amp
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0)}
        if arms and "arm_r" in rig.parts:
            kw.update({"arm_r": (-s * 0.8, 0, 0), "arm_l": (s * 0.8, 0, 0)})
        rig.key(f, loc=pos, rot=rot, **kw)

def burst(frame, origin, n, tex, spread=1.0, up=2.5, size=0.09, life=24, tint=None, emission=0.0):
    m = mc.material([tex], tint=tint, emission=emission)
    for i in range(n):
        me = bpy.data.meshes.new("p")
        v, fc, u = mc._box_mesh("p", -8, -8, -8, 16, 16, 16, 0, 0, 16, 16, 16, 64, 32)
        me.from_pydata(v, [], fc); uvl = me.uv_layers.new(name="UV")
        for k in range(len(me.loops)):
            uvl.data[k].uv = (random.random(), random.random())
        me.materials.append(m)
        o = bpy.data.objects.new("p", me); sc.collection.objects.link(o)
        s = size * (0.6 + random.random() * 0.8)
        vel = Vector((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        for k in range(0, life + 1, 3):
            tt = k / 30
            o.location = Vector(origin) + vel * tt + Vector((0, 0, -4.9 * tt * tt))
            o.location.z = max(o.location.z, 0.0 + s / 2)
            o.scale = (s * (1 - k / life * 0.7),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame + life + 1)

# ------------------------------------------------------------------ acting
# Baby: runs toward camera (S1), hides behind golem (S3-4), runs to bell (S6), rings, returns (S9)
baby.key(1, head=(0, 0, 0))
stepcycle(baby, 1, 45, (0.2, 5.2, 0), (0.0, 1.4, 0), 0, period=8, amp=45, arms=False, bob=0.04)
baby.key(46, loc=(0.0, 1.2, 0), rot=0, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(0, 0, 0))
baby.key(150, loc=(0.0, 1.2, 0), rot=180, head=(10, 0, 0))       # turns to look at warden
baby.key(215, loc=(0.0, 1.2, 0), rot=180, head=(0, 0, 0))
baby.key(240, loc=(0.0, 1.2, 0), rot=150, head=(-15, 0, 20))      # looks at golem
baby.key(262, loc=(0.0, 1.0, 0), rot=0, head=(0, 0, 0))           # turns to run
stepcycle(baby, 263, 420, (0.0, 1.0, 0), (0.9, -10.6, 0), 0, period=8, amp=45, arms=False, bob=0.04)
baby.key(421, loc=(0.9, -10.6, 0), rot=0, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(-20, 0, 0))
# ringing the bell: baby bumps it (head up)
for f, h in [(450, -35), (460, -10), (480, -35), (490, -10)]:
    baby.key(f, head=(h, 0, 0))
baby.key(700, loc=(0.9, -10.6, 0), rot=180)
stepcycle(baby, 781, 850, (0.4, -2.5, 0), (0.25, 2.6, 0), 180, period=10, amp=35, arms=False)
baby.key(851, loc=(0.25, 2.6, 0), rot=180, leg_r=(0, 0, 0), leg_l=(0, 0, 0), head=(25, 0, 0))
baby.key(880, head=(30, 0, 0))

# bell swing + flash
for f, r in [(440, 0), (450, 28), (462, -22), (474, 18), (486, -12), (500, 6), (520, 0)]:
    bell.rotation_euler = (math.radians(r), 0, 0); bell.keyframe_insert("rotation_euler", frame=f)
bell_light = mc.point_light(BELL + Vector((0, -0.6, 1.8)), energy=0, color=(1, 0.85, 0.4), name="BellFlash")
for f, e in [(449, 0), (452, 900), (470, 150), (480, 700), (500, 80), (540, 0)]:
    bell_light.data.energy = e; bell_light.data.keyframe_insert("energy", frame=f)

# Warden: emerges far, stalks forward, attacks, gets punched, digs down
warden.key(1, loc=(0.6, 13.5, 0), rot=0, head=(0, 0, 0), tendril_r=(0, 0, 0), tendril_l=(0, 0, 0))
stepcycle(warden, 46, 200, (0.6, 13.5, 0), (0.2, 6.2, 0), 0, period=24, amp=18, bob=0.06)
for f in range(46, 520, 6):   # tendrils twitch + head sway (sniffing)
    a = math.sin(f * 0.5) * 18
    warden.key(f, tendril_r=(0, -a, 0), tendril_l=(0, a, 0), head=(math.sin(f * 0.11) * 6, 0, math.sin(f * 0.07) * 14))
warden.key(201, loc=(0.2, 6.2, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
# attacks: arms raise then slam onto golem
ATT = [(275, 290), (318, 330), (362, 372), (395, 404)]
for a0, a1 in ATT:
    warden.key(a0 - 14, arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))
    warden.key(a0, arm_r=(-150, 0, -10), arm_l=(-150, 0, 10), body=(12, 0, 0))   # wind up (back)
    warden.key(a1, arm_r=(-40, 0, 0), arm_l=(-40, 0, 0), body=(-18, 0, 0))       # slam
    warden.key(a1 + 10, arm_r=(-10, 0, 0), arm_l=(-10, 0, 0), body=(-4, 0, 0))
warden.key(420, loc=(0.2, 5.6, 0))
# final: knocked back (slow-mo) and digs into the ground
warden.key(600, loc=(0.2, 5.6, 0), body=(-4, 0, 0), head=(0, 0, 0))
warden.key(620, loc=(0.2, 7.0, 0), body=(25, 0, 0), head=(20, 0, 0), arm_r=(20, 0, 25), arm_l=(20, 0, -25))
warden.key(640, loc=(0.2, 7.2, 0), body=(5, 0, 0), arm_r=(-20, 0, 0), arm_l=(-20, 0, 0))
warden.key(690, loc=(0.2, 7.2, -3.4), body=(-20, 0, 0))
hide(warden, 1, False); hide(warden, 691, True)

# Golem: walks in, plants himself, points "go", takes hits, final punch, kneels, falls
golem.key(1, loc=(-6, 3.0, 0), rot=90)
stepcycle(golem, 121, 190, (-6, 3.0, 0), (0.0, 3.0, 0), 90, period=20, amp=22, bob=0.03)
golem.key(191, loc=(0.0, 3.0, 0), rot=90, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
golem.key(208, rot=180, head=(0, 0, 0))                                  # turns to face warden
golem.key(222, head=(0, 0, 150))                                         # looks back at baby
golem.key(232, arm_r=(55, 0, -20))                                       # points back: go!
golem.key(255, arm_r=(55, 0, -20), head=(0, 0, 150))
golem.key(268, arm_r=(0, 0, 0), head=(0, 0, 0), body=(0, 0, 0))
crack(None, 2)
for i, (a0, a1) in enumerate(ATT):
    golem.key(a1, body=(0, 0, 0), head=(0, 0, 0), arm_r=(-20, 0, 0), arm_l=(-20, 0, 0))
    golem.key(a1 + 3, body=(-14, 0, 0), head=(-12, 0, 0), arm_r=(10, 0, 0), arm_l=(10, 0, 0))  # recoil
    golem.key(a1 + 14, body=(-3, 0, 0), head=(0, 0, 0), arm_r=(-25, 0, 0), arm_l=(-25, 0, 0))
    crack(["low", "medium", "high", "high"][i], a1 + 1)
    burst(a1 + 1, (0.0, 3.4, 1.8), 10, "entity/iron_golem/iron_golem.png", spread=1.2, up=2.0, size=0.07)
# final punch (slow motion feel: long anticipation)
golem.key(560, arm_r=(-25, 0, 0), body=(-3, 0, 0))
golem.key(596, arm_r=(-200, 0, -15), body=(10, 0, -12))   # wind up
golem.key(612, arm_r=(-95, 0, 0), body=(-22, 0, 8))       # PUNCH
golem.key(640, arm_r=(-60, 0, 0), body=(-8, 0, 0))
burst(613, (0.1, 5.2, 2.2), 24, "block/sculk.png", spread=1.6, up=3.0, size=0.1, emission=1.5)
burst(650, (0.2, 7.2, 0.2), 30, "block/deepslate.png", spread=1.0, up=3.5, size=0.12, life=30)
# kneel and fall
golem.key(700, loc=(0.0, 3.0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0), body=(5, 0, 0), arm_r=(-20, 0, 0))
golem.key(725, loc=(0.0, 3.0, -0.55), leg_r=(-85, 0, 0), leg_l=(-85, 0, 0), body=(15, 0, 0), arm_r=(-10, 0, 0), arm_l=(-10, 0, 0), head=(15, 0, 0))
golem.key(745, loc=(0.0, 3.0, -0.55), body=(25, 0, 0), head=(30, 0, 0))
golem.key(768, loc=(0.0, 3.2, -0.6), body=(80, 0, 0))
hide(golem, 1, False); hide(golem, 772, True)
burst(772, (0.0, 3.6, 0.5), 40, "particle/generic_0.png" if os.path.exists(os.path.join(mc.TEX, "particle/generic_0.png")) else "block/white_wool.png", spread=0.8, up=1.5, size=0.12, life=30, emission=0.8)
# drops appear where he fell
poppy.location = (0.15, 3.15, 0); poppy.rotation_euler = (0, 0, math.radians(15))
hide(poppy, 1, True); hide(poppy, 772, False)
for i, ig in enumerate(ingots):
    ig.location = (-0.35 + i * 0.3, 3.45 + (i % 2) * 0.15, 0.012); ig.rotation_euler = (math.radians(90), 0, math.radians(30 * i))
    hide(ig, 1, True); hide(ig, 772, False)

# Steve: hears the bell and arrives at the end
steve.key(1, loc=(-6, -6, 0), rot=0)
stepcycle(steve, 790, 860, (-3.8, -0.6, 0), (-1.4, 2.3, 0), 135, period=16, amp=35)
steve.key(861, loc=(-1.4, 2.3, 0), rot=150, leg_r=(0, 0, 0), leg_l=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), head=(0, 0, 0))
steve.key(875, arm_l=(-55, 0, -15), head=(20, 0, 0))   # hand toward the baby

mc.ease_all()

# ------------------------------------------------------------------ lighting & grade
mc.sky(color=(0.10, 0.16, 0.32), strength=1.6)
mc.sun(rot=(55, 0, -35), energy=3.2, color=(0.62, 0.74, 1.0), name="Moon")
rim = mc.sun(rot=(115, 0, 170), energy=4.0, color=(0.45, 0.75, 1.0), name="Rim")     # cold back light
# sculk glow from the deep dark
for gx in (-3, 2, 5):
    mc.point_light((gx, 9.0, 0.6), energy=350, color=(0.1, 0.8, 0.9), size=1.5)
# warm key on the heroes (lantern light), animated as story moves
key = mc.point_light((-1.8, 0.4, 3.0), energy=900, color=(1.0, 0.7, 0.4), name="HeroKey", size=0.6)

mc.point_light((2.0, 1.0, 2.2), energy=500, color=(0.75, 0.85, 1.0), name="Fill", size=1.5)
mc.point_light((0.0, -9.0, 3.0), energy=700, color=(1.0, 0.75, 0.45), name="VillageKey", size=1.0)

# ------------------------------------------------------------------ cameras (cuts = constant interpolation)
cam = mc.camera(lens=35)
SHOTS = []
def shot(f0, f1, a_loc, a_look, b_loc, b_look, lens0=35, lens1=None):
    mc.cam_key(cam, f0, a_loc, a_look, lens0)
    mc.cam_key(cam, f1, b_loc, b_look, lens1 or lens0)
    SHOTS.append((f0, f1))

shot(1, 45,   (0.1, -0.6, 0.55), (0.0, 3.0, 0.55),  (0.1, -1.6, 0.6), (0.0, 1.6, 0.55), 40)        # S1 hook: baby runs at us
shot(46, 120, (2.6, -2.5, 0.35), (0.3, 10.5, 2.4),  (2.4, -1.9, 0.3), (0.3, 8.5, 2.3), 24)         # S2 low wide: warden emerges
shot(121, 210, (2.0, -1.8, 0.45), (-1.0, 3.0, 2.0), (1.2, -0.6, 0.45), (0.0, 3.0, 2.0), 28, 32)    # S3 low push: golem arrives
shot(211, 270, (-1.0, -0.6, 1.0), (0.0, 3.0, 2.3), (-0.8, -0.2, 1.0), (0.0, 3.0, 2.3), 35)         # S4 over baby: golem points
shot(271, 345, (2.8, 1.0, 1.6), (0.1, 4.5, 2.0),  (2.6, 1.4, 1.5), (0.1, 4.6, 2.0), 30)            # S5a fight side
shot(346, 420, (-2.2, 1.2, 0.6), (0.1, 4.6, 2.4), (-1.9, 1.6, 0.6), (0.1, 4.6, 2.4), 26)           # S5b fight low reverse
shot(421, 540, (-3.2, -5.0, 6.0), (0.9, -10.5, 0.6), (-2.6, -6.2, 5.2), (0.9, -10.8, 0.6), 30)       # S6 high: bell
shot(541, 690, (5.8, 2.2, 1.5), (0.1, 4.6, 2.0),  (5.2, 2.8, 1.4), (0.1, 5.2, 1.6), 30)            # S7 final punch
shot(691, 780, (1.4, 0.6, 0.9), (0.0, 3.0, 0.9),  (1.0, 1.1, 0.7), (0.0, 2.8, 0.5), 40)            # S8 close: falls
shot(781, 900, (0.8, -0.2, 1.1), (0.0, 3.0, 0.3), (0.55, 1.6, 0.5), (0.1, 3.15, 0.15), 30, 45)    # S9 push to poppy
for fc in getattr(cam.animation_data.action, "fcurves", []):
    for k in fc.keyframe_points:
        if any(int(k.co.x) == f1 for _, f1 in SHOTS):
            k.interpolation = "CONSTANT"
        else:
            k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
# handheld shake during the fight + punch
for f in range(271, 421, 2):
    pass
shake = cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, "fcurves") else []
for fc in shake:
    if fc.data_path == "location":
        n = fc.modifiers.new("NOISE"); n.scale = 6; n.strength = 0.06; n.use_restricted_range = True
        n.frame_start, n.frame_end, n.blend_in, n.blend_out = 271, 420, 4, 4
        n2 = fc.modifiers.new("NOISE"); n2.scale = 3; n2.strength = 0.12; n2.use_restricted_range = True
        n2.frame_start, n2.frame_end, n2.blend_in, n2.blend_out = 610, 640, 1, 12

# fade to black at the end (loops into the dark opening)
mc.setup_render(preview=PREVIEW, samples=40)
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Punchy"
except Exception:
    sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.view_settings.keyframe_insert("exposure", frame=878)
sc.view_settings.exposure = -6.0
sc.view_settings.keyframe_insert("exposure", frame=900)
sc.view_settings.exposure = -6.0
sc.view_settings.keyframe_insert("exposure", frame=1)
sc.view_settings.exposure = 0.0
sc.view_settings.keyframe_insert("exposure", frame=6)
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.3

# ------------------------------------------------------------------ render range
sc.frame_start, sc.frame_end = START, END
sc.frame_step = int(os.getenv("STEP") or 1)
bpy.ops.render.render(animation=True)
