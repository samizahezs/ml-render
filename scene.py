import bpy, math, sys, os
from mathutils import Vector, Euler
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
start, end = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 300)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.abspath("ladybug.glb"))
for a in bpy.data.actions:  # drop any baked clips; we animate ourselves
    pass
objs = [o for o in sc.objects]
arm = next((o for o in objs if o.type == 'ARMATURE'), None)
meshes = [o for o in objs if o.type == 'MESH']
# bounds
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for m in meshes:
    for c in m.bound_box:
        w = m.matrix_world @ Vector(c)
        mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
h = mx.z - mn.z; ctr = (mn + mx) / 2
# root empty for whole-body motion
root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root)
root.location = (ctr.x, ctr.y, mn.z)
for o in objs:
    if o.parent is None:
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 300
def kf(obj, path, frame, val, idx=-1):
    setattr(obj, path, val) if idx < 0 else getattr(obj, path).__setitem__(idx, val)
    obj.keyframe_insert(path, frame=frame, index=idx)
# body: idle, step back, spin 7-9s
for f, y in [(1,0),(45,0),(90,0.15*h),(300,0.15*h)]:
    kf(root, "location", f, ctr.y + y, 1)
for f, r in [(1,0),(210,0),(270,math.tau),(300,math.tau)]:
    kf(root, "rotation_euler", f, r, 2)
# bones
if arm:
    pb = arm.pose.bones
    def find(*keys):
        return [b for b in pb if any(k in b.name.lower() for k in keys)]
    for b in find("head")[:1]:
        b.rotation_mode = 'XYZ'
        for f, r in [(45,0),(75,0.35),(105,0.35),(120,0)]:
            b.rotation_euler = (0, 0, r); b.keyframe_insert("rotation_euler", frame=f)
    for b in find("upperarm", "upper_arm", "arm.l", "arm.r", "shoulder")[:2]:
        b.rotation_mode = 'XYZ'
        for f, r in [(120,0),(150,-1.2),(210,-1.2),(240,0)]:
            b.rotation_euler = (r, 0, 0); b.keyframe_insert("rotation_euler", frame=f)
# yo-yo stand-in: glowing sphere near hand height
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04*h, location=(ctr.x+0.25*h, ctr.y-0.2*h, mn.z+0.6*h))
yo = bpy.context.object; yo.name = "Yoyo"
mat = bpy.data.materials.new("YoyoMat"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.8,0.02,0.02,1)
bsdf.inputs["Emission Color"].default_value = (1,0.05,0.2,1)
yo.data.materials.append(mat)
es = bsdf.inputs["Emission Strength"]
for f, v in [(1,0),(20,0),(22,25),(26,0),(30,20),(33,0),(120,0),(135,8),(150,1),(165,10),(180,1),(195,12),(210,30),(240,0),(300,0)]:
    es.default_value = v; es.keyframe_insert("default_value", frame=f)
for f, z in [(1,0.45),(10,0.6),(20,0.5),(300,0.5)]:
    kf(yo, "location", f, mn.z + z*h, 2)
for f, r in [(1,0),(20,math.tau*3),(300,math.tau*3)]:
    kf(yo, "rotation_euler", f, r, 2)
# lights
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.02,0.01,0.04,1)
for f, v in [(1,0.4),(21,0.4),(22,3),(25,0.4),(210,0.4),(225,6),(240,0.4),(300,0.4)]:
    bg.inputs[1].default_value = v; bg.inputs[1].keyframe_insert("default_value", frame=f)
def light(name, typ, loc, energy, color):
    d = bpy.data.lights.new(name, typ); d.energy = energy; d.color = color
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    tr = o.constraints.new('TRACK_TO'); tr.target = root; return o
light("Key", 'AREA', (ctr.x+1.5*h, ctr.y-1.5*h, mn.z+1.6*h), 400*h*h, (1,0.95,0.9))
light("Rim", 'AREA', (ctr.x-1.2*h, ctr.y+1.5*h, mn.z+1.4*h), 300*h*h, (0.6,0.3,1))
# camera
cd = bpy.data.cameras.new("Cam"); cd.lens = 50
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt
def camkey(f, ang, dist, z, tz):
    cam.location = (ctr.x + dist*h*math.sin(ang), ctr.y - dist*h*math.cos(ang), mn.z + z*h)
    cam.keyframe_insert("location", frame=f)
    tgt.location = (ctr.x, ctr.y, mn.z + tz*h); tgt.keyframe_insert("location", frame=f)
camkey(1, 0.35, 0.7, 0.6, 0.55)     # close on yo-yo
camkey(45, 0.35, 0.7, 0.6, 0.55)
camkey(120, 0.1, 2.6, 0.7, 0.5)     # pull back
for i, f in enumerate(range(120, 211, 15)):  # orbit
    camkey(f, 0.1 + (f-120)/90*1.2, 2.6, 0.7, 0.5)
camkey(270, 1.3, 2.0, 0.6, 0.5)
camkey(300, 1.3, 1.6, 0.6, 0.55)
# shake on glitch
for f in range(21, 28):
    cam.rotation_euler = (0,0,0)
# render settings
r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 100
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get("SAMPLES", "24"))
sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath("frames/f_")
sc.frame_start, sc.frame_end = start, end
bpy.ops.render.render(animation=True)
