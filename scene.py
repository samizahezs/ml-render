import bpy, math, sys, os
from mathutils import Vector, Quaternion
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
start, end = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 300)
PREVIEW = os.environ.get("PREVIEW") == "1"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.abspath("ladybug.glb"))
objs = list(sc.objects)
arm = next((o for o in objs if o.type == 'ARMATURE'), None)
meshes = [o for o in objs if o.type == 'MESH' and any(md.type == 'ARMATURE' for md in o.modifiers)]
for o in objs:
    if o.type == 'MESH' and o not in meshes:
        o.hide_render = True; o.hide_viewport = True
print("ARM", arm and arm.name, "MESHES", [(m.name, [md.type for md in m.modifiers]) for m in meshes])
bpy.context.view_layer.update()
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for m in meshes:
    for c in m.bound_box:
        w = m.matrix_world @ Vector(c)
        mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
h = mx.z - mn.z; ctr = (mn + mx) / 2
print("BOUNDS", mn, mx, h)
root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root)
root.location = (ctr.x, ctr.y, mn.z)
bpy.context.view_layer.update()
for o in objs:
    if o.parent is None:
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 300
X, Y, Z = Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))

# ---------- bones ----------
pb = arm.pose.bones
def bone(key):
    for b in pb:
        if b.name.lower().startswith(key.lower()):
            return b
    print("MISSING BONE", key); return None
B = {k: bone(n) for k, n in {
    "RU": "Bip001 R UpperArm", "RF": "Bip001 R Forearm", "RH": "Bip001 R Hand",
    "LU": "Bip001 L UpperArm", "LF": "Bip001 L Forearm", "LH": "Bip001 L Hand",
    "Head": "Bip001 Head", "Neck": "Bip001 Neck", "Sp": "Bip001 Spine1",
    "Sp2": "Bip001 Spine2", "Pel": "Bip001 Pelvis",
    "RT": "Bip001 R Thigh", "LT": "Bip001 L Thigh", "RC": "Bip001 R Calf", "LC": "Bip001 L Calf",
}.items()}
print("BONES", {k: (v.name if v else None) for k, v in B.items()})
REST = {}
for k, b in B.items():
    if b:
        b.rotation_mode = 'QUATERNION'
        REST[k] = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).to_quaternion()

def wq(rots):
    q = Quaternion()
    for ax, a in rots:
        q = Quaternion(ax, a) @ q
    return q
def setpose(k, rots, f):
    b = B.get(k)
    if not b: return
    R = REST[k]
    b.rotation_quaternion = R.inverted() @ wq(rots) @ R
    b.keyframe_insert("rotation_quaternion", frame=f)

# character faces -Y; her right side is -X
DOWN = {"RU": [(Y, -0.75)], "LU": [(Y, 0.75)], "RF": [(X, -0.25)], "LF": [(X, -0.25)]}
YOYO_UP = {"RU": [(Y, -0.6), (X, -1.0)], "RF": [(X, -1.4)], "LU": [(Y, 0.75)], "LF": [(X, -0.3)]}
YOYO_FL = {"RU": [(Y, -0.6), (X, -1.35)], "RF": [(X, -0.25)], "LU": [(Y, 0.75)], "LF": [(X, -0.3)]}
def overhead(s):
    return {"RU": [(Y, -0.55 + s), (X, -2.7)], "RF": [(X, -0.4)], "LU": [(Y, 0.6)], "LF": [(X, -0.5)]}
SPIN = {"RU": [(Y, 0.35)], "LU": [(Y, -0.35)], "RF": [(X, -0.15)], "LF": [(X, -0.15)]}
HERO = {"RU": [(Y, -0.5), (X, -1.9)], "RF": [(X, -0.7)], "LU": [(Y, 0.35), (X, 0.25)], "LF": [(X, -1.6)]}
timeline = [
    (1, YOYO_UP, [(X, 0.3)]), (8, YOYO_FL, [(X, 0.3)]), (15, YOYO_UP, [(X, 0.25)]),
    (22, YOYO_FL, [(X, 0.3), (Z, 0.2)]), (30, YOYO_UP, [(X, 0.2)]), (38, YOYO_FL, [(X, 0.2)]),
    (45, YOYO_UP, [(X, 0.1)]),
    (62, DOWN, [(Z, 0.0)]), (78, DOWN, [(Z, 0.35), (Y, 0.12)]), (95, DOWN, [(Z, -0.25)]),
    (110, DOWN, [(Z, 0.0), (Y, -0.1)]),
    (125, overhead(0.0), [(X, -0.15)]), (140, overhead(0.4), [(X, -0.15)]), (155, overhead(-0.2), [(X, -0.15)]),
    (170, overhead(0.4), [(X, -0.15)]), (185, overhead(-0.2), [(X, -0.15)]), (200, overhead(0.3), [(X, -0.1)]),
    (212, SPIN, []), (240, SPIN, [(Y, 0.15)]), (268, SPIN, []),
    (284, HERO, [(Y, 0.18), (Z, -0.15)]), (300, HERO, [(Y, 0.22), (Z, -0.18)]),
]
for f, pose, head in timeline:
    for k in ("RU", "RF", "LU", "LF"):
        setpose(k, pose.get(k, []), f)
    setpose("Head", head, f)
# breathing / sway on spine, every ~40 frames
for i, f in enumerate(range(1, 302, 20)):
    s = 1 if i % 2 else -1
    setpose("Sp", [(X, 0.03 * s), (Y, 0.04 * s)], f)
    setpose("Sp2", [(Z, 0.05 * s)], f)
# ---------- legs: steps, weight shifts, jump tuck, landing squash ----------
LEGK = [  # f, (R thigh, R calf), (L thigh, L calf), pelvis twist
    (1, (0, 0), (0, 0), 0), (48, (0, 0), (0, 0), 0),
    (56, (0.55, 1.0), (0.05, 0.1), 0.08), (64, (0.05, 0.1), (0.05, 0.1), 0.04),
    (72, (0.05, 0.1), (0.55, 1.0), -0.08), (80, (0.05, 0.1), (0.05, 0.1), -0.03),
    (95, (0.0, 0.05), (0.2, 0.35), -0.06), (110, (0.2, 0.35), (0.0, 0.05), 0.06),
    (125, (0.1, 0.2), (0.0, 0.05), 0.04), (140, (0.0, 0.05), (0.15, 0.3), -0.05),
    (155, (0.15, 0.3), (0.0, 0.05), 0.05), (170, (0.0, 0.05), (0.15, 0.3), -0.05),
    (185, (0.15, 0.3), (0.0, 0.05), 0.05), (200, (0.05, 0.1), (0.05, 0.1), 0),
    (210, (0.45, 0.9), (0.45, 0.9), 0), (218, (0.0, 0.05), (0.0, 0.05), 0),
    (238, (0.75, 1.5), (0.6, 1.3), 0), (258, (0.1, 0.2), (0.1, 0.2), 0),
    (270, (0.5, 1.0), (0.5, 1.0), 0), (280, (0.15, 0.3), (0.05, 0.1), 0.1),
    (300, (0.15, 0.3), (0.05, 0.1), 0.12),
]
for f, (rt, rc), (lt, lc), tw in LEGK:
    setpose("RT", [(X, -rt)], f); setpose("RC", [(X, rc)], f)
    setpose("LT", [(X, -lt)], f); setpose("LC", [(X, lc)], f)
    setpose("Pel", [(Z, tw)], f)

# ---------- extra bones ----------
def allb(prefix):
    return [b for b in pb if b.name.lower().startswith(prefix.lower())]
EXTRA = {}
for b in pb:
    if b.name not in [v.name for v in B.values() if v]:
        b.rotation_mode = 'QUATERNION'
        EXTRA[b.name] = (arm.matrix_world.to_3x3() @ b.bone.matrix_local.to_3x3()).to_quaternion()
def setb(b, rots, f):
    R = EXTRA.get(b.name)
    if R is None: return
    b.rotation_quaternion = R.inverted() @ wq(rots) @ R
    b.keyframe_insert("rotation_quaternion", frame=f)
# fingers: right hand grips yo-yo (fist), left hand relaxed / opens on reactions
rf = [b for b in allb("Bip001 R Finger")]; lf = [b for b in allb("Bip001 L Finger")]
for f, rc, lc in [(1, 1.0, 0.35), (20, 1.0, 0.35), (24, 0.6, 0.0), (32, 1.0, 0.35), (120, 1.0, 0.4),
                  (212, 0.7, 0.0), (240, 0.9, 0.1), (268, 0.7, 0.0), (284, 1.0, 0.8), (300, 1.0, 0.8)]:
    for b in rf:
        setb(b, [(Z, 0.4 * rc)] if "finger0" in b.name.lower() else [(Y, -rc)], f)
    for b in lf:
        setb(b, [(Z, -0.4 * lc)] if "finger0" in b.name.lower() else [(Y, lc)], f)
# clavicle shrugs on reactions
rcl = allb("Bip001 R Clavicle"); lcl = allb("Bip001 L Clavicle")
for f, s_ in [(1, 0), (20, 0), (25, 0.3), (36, 0), (72, 0), (80, 0.12), (92, 0), (270, 0), (276, 0.15), (300, 0.05)]:
    for b in rcl: setb(b, [(Y, s_)], f)
    for b in lcl: setb(b, [(Y, -s_)], f)
# neck follows head a little
nk = B.get("Neck")
# jaw: mouth opens with each voice clip (start sec, dur sec, openness)
VOICE = [(0.15, 0.35, 0.6), (0.75, 0.22, 1.0), (2.55, 0.40, 0.4), (4.1, 0.38, 0.8),
         (6.95, 0.18, 0.7), (7.4, 0.35, 1.0), (9.1, 0.43, 0.9), (9.5, 0.49, 0.7)]
jaw = allb("Bone_Jaw")
for b in jaw:
    setb(b, [], 1)
    for st, du, o in VOICE:
        f0 = int(st * 30) + 1; f1 = int((st + du) * 30) + 2
        setb(b, [], max(1, f0 - 1)); setb(b, [(X, 0.22 * o)], f0 + 2)
        if f1 - f0 > 6: setb(b, [(X, 0.12 * o)], (f0 + f1) // 2 + 1)
        setb(b, [], f1 + 1)
# blinks
lids = allb("Bone_Eye_L_Up") + allb("Bone_Eye_R_Up")
for b in lids:
    setb(b, [], 1)
    for f in (50, 104, 160, 205, 262, 292):
        setb(b, [], f - 2); setb(b, [(X, 0.55)], f); setb(b, [], f + 3)
    # wide eyes on "huh"
    setb(b, [], 21); setb(b, [(X, -0.15)], 24); setb(b, [], 34)
# hair: secondary motion, flies out during spin/jump
hair = allb("Bone_Hair")
for i, b in enumerate(hair):
    ph = i * 0.9
    for f in range(1, 302, 6):
        amp = 0.06
        if 205 <= f <= 272: amp = 0.35
        elif 120 <= f <= 205: amp = 0.12
        a = amp * math.sin(f * 0.21 + ph); c = amp * 0.6 * math.cos(f * 0.17 + ph)
        lift = 0.3 if 215 <= f <= 262 else 0.0
        setb(b, [(X, a + lift), (Y, c)], f)

def kf(obj, path, frame, val, idx):
    getattr(obj, path)[idx] = val
    obj.keyframe_insert(path, frame=frame, index=idx)
# root: bob, weight shift, spin+jump
for f, z in [(1, 0), (40, -0.01), (80, 0), (120, -0.01), (200, 0), (210, -0.06), (216, 0.02), (240, 0.16), (264, 0.02), (270, -0.07), (280, -0.02), (300, -0.02)]:
    kf(root, "location", f, mn.z + z * h, 2)
for f, x in [(1, 0), (95, 0), (110, 0.03), (200, 0.03), (212, 0), (300, 0)]:
    kf(root, "location", f, ctr.x + x * h, 0)
for f, r in [(1, 0), (212, 0), (268, math.tau), (300, math.tau)]:
    kf(root, "rotation_euler", f, r, 2)

# ---------- yo-yo in right hand ----------
bpy.ops.mesh.primitive_cylinder_add(radius=0.022 * h, depth=0.012 * h)
yo = bpy.context.object; yo.name = "Yoyo"
yo.parent = arm; yo.parent_type = 'BONE'; yo.parent_bone = B["RH"].name
yo.location = (0, 0.02 * h / max(arm.scale), 0)
mat = bpy.data.materials.new("YoyoMat"); mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.8, 0.02, 0.02, 1)
bsdf.inputs["Emission Color"].default_value = (1, 0.0, 0.05, 1)
yo.data.materials.append(mat)
es = bsdf.inputs["Emission Strength"]
for f, v in [(1, 1), (8, 5), (12, 1), (22, 10), (26, 1), (38, 5), (42, 1), (125, 2), (140, 5), (155, 2), (170, 5), (185, 2), (200, 6), (212, 8), (268, 3), (284, 8), (300, 4)]:
    es.default_value = v; es.keyframe_insert("default_value", frame=f)
for f, r in [(1, 0), (300, math.tau * 40)]:
    kf(yo, "rotation_euler", f, r, 1)
for fc in yo.animation_data.action.fcurves:
    if fc.data_path == "rotation_euler":
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# ---------- world + lights ----------
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.02, 0.01, 0.04, 1)
for f, v in [(1, 0.4), (21, 0.4), (22, 3), (25, 0.4), (210, 0.4), (226, 5), (240, 0.4), (300, 0.4)]:
    bg.inputs[1].default_value = v; bg.inputs[1].keyframe_insert("default_value", frame=f)
def light(name, typ, loc, energy, color):
    d = bpy.data.lights.new(name, typ); d.energy = energy; d.color = color
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    tr = o.constraints.new('TRACK_TO'); tr.target = root; return o
light("Key", 'AREA', (ctr.x + 1.5 * h, ctr.y - 1.5 * h, mn.z + 1.6 * h), 400 * h * h, (1, 0.95, 0.9))
light("Rim", 'AREA', (ctr.x - 1.2 * h, ctr.y + 1.5 * h, mn.z + 1.4 * h), 300 * h * h, (0.6, 0.3, 1))

# ---------- camera ----------
cd = bpy.data.cameras.new("Cam"); cd.lens = 50
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt
def camkey(f, ang, dist, z, tz, jx=0.0):
    cam.location = (ctr.x + dist * h * math.sin(ang), ctr.y - dist * h * math.cos(ang), mn.z + z * h)
    cam.keyframe_insert("location", frame=f)
    tgt.location = (ctr.x + jx * h, ctr.y, mn.z + tz * h); tgt.keyframe_insert("location", frame=f)
camkey(1, 0.3, 0.95, 0.72, 0.66, -0.08)
for f, j in [(21, 0), (22, 0.04), (23, -0.05), (24, 0.03), (25, -0.02), (27, 0)]:
    camkey(f, 0.3, 0.92, 0.72, 0.66, -0.08 + j)
camkey(45, 0.28, 0.85, 0.72, 0.66, -0.06)
camkey(110, 0.15, 1.55, 0.62, 0.5)
for f in range(125, 211, 15):
    camkey(f, 0.15 + (f - 125) / 85 * 0.9, 1.6, 0.62, 0.55)
camkey(268, 0.5, 1.5, 0.55, 0.5)
camkey(300, 0.35, 1.0, 0.65, 0.62)

# ---------- vivid colors ----------
for m in bpy.data.materials:
    if not m.use_nodes or m.name == "YoyoMat": continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'BSDF_PRINCIPLED': continue
        inp = n.inputs["Base Color"]
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 2.0
        hsv.inputs["Value"].default_value = 1.08
        if inp.is_linked:
            src = inp.links[0].from_socket
            nt.links.new(src, hsv.inputs["Color"])
        else:
            hsv.inputs["Color"].default_value = inp.default_value
        nt.links.new(hsv.outputs["Color"], inp)
try:
    sc.view_settings.look = 'AgX - Punchy'
except Exception as e:
    print("LOOK", e)

# ---------- render ----------
r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920
r.resolution_percentage = 25 if PREVIEW else 100
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = 6 if PREVIEW else int(os.environ.get("SAMPLES", "24"))
sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Punchy'
except Exception as e:
    print('LOOK2', e)
r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath("frames/f_")
sc.frame_start, sc.frame_end = start, end
sc.frame_step = int(os.environ.get("STEP", "1"))
bpy.ops.render.render(animation=True)
