"""Golems Awaken (بیداری گولم‌ها) - 40 s wordless Minecraft short, 1200 frames @ 30 fps.
Storyboard: mcstudio/golem_believer_storyboard.md (39 shots, every cut on a 125 BPM beat, drop at frame 720).
Frame convention: Blender frame == video frame (0-based). The workflow passes 1-based START END; we shift by -1.
Run: blender -b --python mcstudio/golem_believer.py -- START END
PREVIEW=1 -> animatic (540x960, Cycles 8 spp). PREVIEW=2 -> animatic res, only the frames listed in golem_frames.json.
World: +X = village (screen-right), -X = the hill the raid comes from (screen-left). +Y north. Cameras sit south of
the action looking north/west so the raid always enters from screen-left. Rigs face -Y at yaw 0; yaw -90 faces west.
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Euler
import mc_lib as mc

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TOTAL = 1200
START, END = (int(argv[0]) - 1, int(argv[1]) - 1) if len(argv) >= 2 else (0, TOTAL - 1)
MODE = os.getenv("PREVIEW") or "0"
PREVIEW = MODE in ("1", "2")
random.seed(7)
sc = mc.fresh_scene()
sc.frame_start, sc.frame_end = 0, TOTAL - 1
R = math.radians
P = mc.PX
V = Vector

def link(ob):
    sc.collection.objects.link(ob); return ob

# ================================================================== terrain
mc.BLOCKS.update({
    "dark_oak_log": {"top": ("block/dark_oak_log_top.png", None), "side": ("block/dark_oak_log.png", None), "bottom": ("block/dark_oak_log_top.png", None)},
    "hay": {"top": ("block/hay_block_top.png", None), "side": ("block/hay_block_side.png", None), "bottom": ("block/hay_block_top.png", None)},
    "glass": {"all": ("block/glass.png", None), "alpha": True},
    "spruce_planks": {"all": ("block/spruce_planks.png", None)},
})

def hill_h(fx, fy):
    """integer height of the grass column at block (fx, fy); the hill lies west (-X)."""
    h = max(0, min(4, (-15 - fx) // 2))
    h = min(h, max(0, 15 - abs(fy) - 1))
    return h

def gz(x, y):
    """ground height under a point (max over a small footprint so feet never sink into a step)."""
    return max(hill_h(math.floor(x + dx), math.floor(y)) for dx in (-0.3, 0.0, 0.3))

B = {}
for x in range(-44, 34):
    for y in range(-22, 34):
        h = hill_h(x, y)
        B[(x, y, -1)] = "grass" if h == 0 else "dirt"
        for z in range(0, h):
            B[(x, y, z)] = "grass" if z == h - 1 else "dirt"
for x in range(-15, 27):                     # the road from the hill into the village
    for y in (-1, 0):
        B[(x, y, -1)] = "dirt_path"
for x in range(3, 10):                       # village square
    for y in range(-3, 3):
        B[(x, y, -1)] = "dirt_path"

DOORS = {}
def house(name, x0, x1, y0, y1, door, h=4, windows=()):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            corner = x in (x0, x1) and y in (y0, y1)
            for z in range(0, h):
                if edge:
                    B[(x, y, z)] = "oak_log" if corner else ("cobblestone" if z == 0 else "oak_planks")
            B[(x, y, h)] = "spruce_planks"
            if not edge:
                B[(x, y, -1)] = "oak_planks"
    dx, dy = door
    B.pop((dx, dy, 0), None); B.pop((dx, dy, 1), None)
    for w in windows:
        B[w] = "glass"
    DOORS[name] = (dx, dy)
house("H3", 3, 7, 4, 8, (5, 4), windows=[(3, 6, 1), (7, 6, 1)])          # the baby's house (west, by the square)
house("WS", 9, 14, 3, 8, (11, 3), windows=[(13, 3, 1)])                  # weaponsmith (chest + grindstone inside)
house("H5", 16, 20, 3, 7, (18, 3), windows=[(16, 5, 1)])
house("H6", 22, 26, -4, 0, (24, -4))
for tx, ty, h in [(-6, 12, 5), (2, 15, 6), (11, 14, 5), (20, 13, 6), (-12, 9, 5), (27, 8, 5), (-9, -12, 5),
                  (25, -12, 5), (-30, 16, 6), (-36, 6, 5), (-34, -10, 6)]:
    mc.tree(B, tx, ty, hill_h(tx, ty), h)
B[(14, -3, 0)] = "hay"; B[(15, -3, 0)] = "hay"; B[(14, -3, 1)] = "hay"
mc.voxels(B)

# ================================================================== generic helpers
def cube(name, size, tex, loc, emission=0.0, tint=None, alpha=False):
    me = bpy.data.meshes.new(name)
    v, f, u = mc._box_mesh(name, -size[0] / 2 / P, -size[1] / 2 / P, 0, size[0] / P, size[1] / P, size[2] / P, 0, 0, 16, 16, 16, 64, 32)
    me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = (float((i % 4) in (1, 2)), float((i % 4) in (2, 3)))
    me.materials.append(mc.material([tex], emission=emission, tint=tint, alpha=alpha))
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_mode = "XYZ"
    return ob

def block(name, faces, loc, size=1.0, yaw=0.0):
    """a single Minecraft block, bottom-centre origin. faces: dict front/back/side/top/bottom -> texture."""
    s = size / 2
    Fd = {
        "front": [(-s, -s, 0), (s, -s, 0), (s, -s, size), (-s, -s, size)],
        "back": [(s, s, 0), (-s, s, 0), (-s, s, size), (s, s, size)],
        "left": [(-s, s, 0), (-s, -s, 0), (-s, -s, size), (-s, s, size)],
        "right": [(s, -s, 0), (s, s, 0), (s, s, size), (s, -s, size)],
        "top": [(-s, -s, size), (s, -s, size), (s, s, size), (-s, s, size)],
        "bottom": [(-s, s, 0), (s, s, 0), (s, -s, 0), (-s, -s, 0)],
    }
    verts, fcs, mats, mi = [], [], [], []
    for k, vs in Fd.items():
        tex = faces.get(k) or faces.get("side" if k not in ("top", "bottom") else k) or faces.get("all")
        if tex not in mats: mats.append(tex)
        n = len(verts); verts += vs; fcs.append([n, n + 1, n + 2, n + 3]); mi.append(mats.index(tex))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], fcs); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    for t in mats: me.materials.append(mc.material([t], alpha=True))
    for i, p in enumerate(me.polygons): p.material_index = mi[i]
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_mode = "XYZ"; ob.rotation_euler = (0, 0, R(yaw))
    return ob

def boxobj(name, boxes, tex, tw, th, loc, scale=1.0, emission=0.0, mat=None):
    """boxes: (x0,y0,z0, w,d,h, u,v) in px relative to the object origin (pivot)."""
    Vv, F, U = [], [], []
    for (x0, y0, z0, w, d, h, u, v) in boxes:
        v_, f_, u_ = mc._box_mesh(name, x0, y0, z0, w, d, h, u, v, w, h, d, tw, th)
        n = len(Vv); Vv += v_; F += [[i + n for i in f] for f in f_]; U += u_
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mat or mc.material([tex], emission=emission, alpha=True))
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc; ob.scale = (scale,) * 3
    ob.rotation_mode = "XYZ"
    return ob

def cross_sprite(tex, size_px, name):
    m = mc.material([tex], alpha=True)
    s = size_px * P
    Vv, F = [], []
    for a in (45, 135):
        c, si = math.cos(R(a)) * s / 2, math.sin(R(a)) * s / 2
        n = len(Vv); Vv += [(-c, -si, 0), (c, si, 0), (c, si, s), (-c, -si, s)]; F.append([n, n + 1, n + 2, n + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F)
    uv = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    me.materials.append(m)
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

def item_obj(name, tex, px_size=0.028, grip=None):
    """held Minecraft item: every opaque pixel extruded one pixel thick, origin at the grip pixel."""
    img = mc._img(tex)
    W, H = img.size
    pix = list(img.pixels)
    opaque = [(x, y) for y in range(H) for x in range(W) if pix[((H - 1 - y) * W + x) * 4 + 3] > 0.5]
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
            F.append([n + q for q in fc]); U += [((x + 0.5) / W, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.6))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o

ATTACHED = {}          # rig name -> objects that always vanish with it (crossbows)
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

def hand_item(rig, part, item, f_show=None, f_hide=None, loc=(0, -1.5, -10.5), rot=(0, 0, 0)):
    item.parent = rig[part]; item.location = V(loc) * P; item.rotation_euler = [R(a) for a in rot]
    if f_show is not None:
        hide(item, f_show, False)
    if f_hide is not None:
        hide(item, f_hide, True)

def add_hurt(mat):
    """Minecraft hurt flash: red multiply right before the BSDF base colour."""
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket
    mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0
    mx.inputs[2].default_value = (1.0, 0.42, 0.42, 1)        # final: softer hurt tint
    nt.links.new(src, mx.inputs[1]); nt.links.new(mx.outputs[0], bsdf.inputs["Base Color"])
    return mx.inputs[0]

def flash(sock, f, hold=4, amt=0.5):
    for ff, v in [(f - 1, 0.0), (f, amt), (f + hold, amt * 0.7), (f + hold + 3, 0.0)]:
        sock.default_value = v; sock.keyframe_insert("default_value", frame=ff)

def own_material(rig):
    """give a rig its own copy of its skin material (so hurt flashes / cracks are per mob)."""
    first = next(iter(rig.parts.values()))[0].data.materials[0]
    m = first.copy()
    for ob, _, _ in rig.parts.values():
        for i, mm in enumerate(ob.data.materials):
            if mm == first:
                ob.data.materials[i] = m
    return m

# ---------------------------------------------------------------- particles
def burst(frame, origin, n, tex, spread=1.0, up=2.5, size=0.09, life=24, tint=None, emission=0.0, gravity=4.9, floor=None):
    m = mc.material([tex], tint=tint, emission=emission)
    fl = gz(origin[0], origin[1]) if floor is None else floor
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
        vel = V((random.uniform(-1, 1) * spread, random.uniform(-1, 1) * spread, random.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        for k in range(0, life + 1, 2):
            tt = k / 30
            o.location = V(origin) + vel * tt + V((0, 0, -gravity * tt * tt))
            o.location.z = max(o.location.z, fl + s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.8),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame + life + 1)

def poof(frame, origin, big=False):
    """Minecraft death poof: soft white puffs rising, no blood."""
    burst(frame, origin, 34 if big else 16, "block/white_wool.png", spread=1.3 if big else 0.7, up=1.6 if big else 1.2,
          size=0.24 if big else 0.16, life=30 if big else 22, gravity=-0.6, emission=0.3)

SPRITES = []
def sprite(name, tex, size, tint=None, emission=2.0):
    """camera-facing particle quad (billboard) like Minecraft particles."""
    me = bpy.data.meshes.new(name)
    s = size / 2
    me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mc.material([tex], tint=tint, alpha=True, emission=emission))
    o = link(bpy.data.objects.new(name, me))
    SPRITES.append(o)
    return o

def sprite_path(o, keys):
    """keys: list of (frame, loc, scale). scale 0 = invisible."""
    for f, loc, s in keys:
        o.location = loc; o.scale = (s,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)

def crit_stars(frame, origin, n=10):
    for i in range(n):
        o = sprite("Crit", "particle/critical_hit.png", 0.22, tint=(0.75, 0.85, 1.0), emission=3.0)
        d = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.2, 1.2))).normalized()
        sprite_path(o, [(frame - 1, V(origin), 0.0), (frame, V(origin), 1.0), (frame + 5, V(origin) + d * 0.9, 1.0),
                        (frame + 8, V(origin) + d * 1.1 + V((0, 0, -0.2)), 0.0)])

def sweep_fx(frame, origin, yaw):
    """the sweep-attack arc: a big flat sprite that flashes in front of the attacker."""
    me = bpy.data.meshes.new("Sweep")
    s = 0.75
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mc.material(["particle/sweep_2.png"], alpha=True, emission=2.5))
    o = link(bpy.data.objects.new("Sweep", me)); o.rotation_mode = "XYZ"
    o.location = origin; o.rotation_euler = (R(-12), 0, R(yaw))
    for f, s_ in [(frame - 1, 0.0), (frame, 1.0), (frame + 4, 1.25), (frame + 7, 0.0)]:
        o.scale = (s_,) * 3; o.keyframe_insert("scale", frame=f)

def seeds(frame, origin):
    burst(frame, origin, 10, "item/pumpkin_seeds.png", spread=1.2, up=2.6, size=0.07, life=22)

def iron_burst(frame, origin):
    burst(frame, origin, 26, "block/iron_block.png", spread=1.4, up=2.6, size=0.11, life=22)
    burst(frame, origin + V((0, 0, 1.8)), 10, "block/pumpkin_side.png", spread=1.0, up=2.0, size=0.09, life=20)

# ================================================================== props
# ---- bell (Mojang bell model on a log frame)
BELL = V((7.5, 1.6, 0))
BEAM_Z = 2.3
for dx in (-0.8, 0.8):
    cube("BellPost", (0.3, 0.3, BEAM_Z + 0.15), "block/dark_oak_log.png", BELL + V((dx, 0, 0)))
cube("BellBeam", (1.9, 0.3, 0.3), "block/stone.png", BELL + V((0, 0, BEAM_Z)))
bell = boxobj("Bell", [(-3, -3, -9, 6, 6, 7, 0, 0), (-4, -4, -11, 8, 8, 2, 0, 13)], "entity/bell/bell_body.png", 32, 32,
              BELL + V((0, 0, BEAM_Z)), scale=1.35)

# ---- torches on log posts (warm practical lights for the night)
TORCHES = [(5.2, -2.8), (9.6, -2.6), (2.4, 6.2), (13.0, 1.9), (16.0, -2.0), (-0.8, 5.2)]
TORCH_LIGHTS = []
for tx, ty in TORCHES:
    cube("TorchPost", (0.25, 0.25, 1.0), "block/oak_log.png", V((tx, ty, 0)))
    t = cross_sprite("block/torch.png", 16, "Torch"); t.location = (tx, ty, 1.0)
    TORCH_LIGHTS.append(mc.point_light((tx, ty, 1.75), energy=110, color=(1.0, 0.62, 0.3), name="TorchL", size=0.25))
# interior lamps (lit windows at night)
WS_LAMP = mc.point_light((11.5, 5.6, 2.9), energy=140, color=(1.0, 0.7, 0.42), name="WSLamp", size=0.4)
for hx, hy in [(5.0, 6.0), (18.0, 5.0), (24.0, -2.0)]:
    mc.point_light((hx, hy, 2.6), energy=90, color=(1.0, 0.7, 0.42), name="HouseLamp", size=0.4)

# ---- doors (two-block oak doors hinged on their west edge, open = swung into the house)
DOOR_OB = {}
def quad(name, w, h, tex, origin=(0.0, 0.0)):
    ox, oz = origin[0] * w, origin[1] * h
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-ox, 0, -oz), (w - ox, 0, -oz), (w - ox, 0, h - oz), (-ox, 0, h - oz)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mc.material([tex], alpha=True))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o
for name, (dx, dy) in DOORS.items():
    hinge = link(bpy.data.objects.new("Door_" + name, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (dx, dy + 0.06, 0)
    for part, z in (("bottom", 0.0), ("top", 1.0)):
        for yo in (0.0, 0.18):
            q = quad(f"Door_{name}_{part}", 1.0, 1.0, f"block/oak_door_{part}.png")
            q.parent = hinge; q.location = (0, yo, z)
    DOOR_OB[name] = hinge
def door_state(name, f, open_):
    okey(DOOR_OB[name], f, rot=(0, 0, 95 if open_ else 0))
def door(name, f, open_, dur=4):
    door_state(name, f, not open_); door_state(name, f + dur, open_)
for name in DOOR_OB:
    door_state(name, 0, True)               # evening: doors stand open

# ---- chest / ender chest (Java ChestModel: base 14x10x14, lid 14x5x14, lock 2x4x1; model y is up -> flip)
CHEST_SPEC = {
    "base": {"pivot": (0, 0, 0), "boxes": [{"box": (-7, 0, -7, 14, 10, 14), "uv": (0, 19)}]},
    "lid": {"pivot": (0, 9, -7), "parent": "base", "boxes": [{"box": (-7, 9, -7, 14, 5, 14), "uv": (0, 0)},
                                                             {"box": (-1, 7, 7, 2, 4, 1), "uv": (0, 0)}]},
}
def chest(name, tex, loc, yaw):
    m = mc.material([tex], alpha=True)
    c = mc.Rig(name, CHEST_SPEC, m, 64, 64)
    c.root.scale = (1, 1, -1)
    c.root.location = V(loc) + V((0, 0, 24 * P)); c.root.rotation_euler = (0, 0, R(yaw))
    return c
def lid(c, f, open_amt):
    c.key(f, lid=(-95 * open_amt, 0, 0))

WS_CHEST = chest("WSChest", "entity/chest/normal.png", (12.5, 7.5, 0), 180)     # on the north wall, front faces south into the room
lid(WS_CHEST, 0, 0)
EC_POS = V((2.5, -2.6, 0))
ENDER = chest("EnderChest", "entity/chest/ender.png", EC_POS, 0)              # front faces north (toward Alex)
lid(ENDER, 0, 0)

# ---- grindstone (weaponsmith job block): two log legs + pivots + stone wheel
GS = V((10.6, 7.5, 0))
for sx in (-0.34, 0.34):
    cube("GSLeg", (0.13, 0.25, 0.45), "block/dark_oak_log.png", GS + V((sx, 0, 0)))
    cube("GSPivot", (0.13, 0.38, 0.38), "block/grindstone_pivot.png", GS + V((sx, 0, 0.42)))
gwheel = block("GSWheel", {"left": "block/grindstone_round.png", "right": "block/grindstone_round.png",
                           "front": "block/grindstone_side.png", "back": "block/grindstone_side.png",
                           "top": "block/grindstone_side.png", "bottom": "block/grindstone_side.png"}, GS + V((0, 0, 0.3)), size=0.75)
gwheel.scale = (0.55 / 0.75, 1, 1)

# ---- ominous banner: composite the real pattern layers (Java Raid.getLeaderBannerInstance)
import numpy as np
def _pix(path):
    im = mc._img(path); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    return a
DYE = {"white": (0xF9, 0xFF, 0xFE), "cyan": (0x16, 0x9C, 0x9C), "light_gray": (0x9D, 0x9D, 0x97),
       "gray": (0x47, 0x4F, 0x52), "black": (0x1D, 0x1D, 0x21)}
def dye(n):
    return np.array(tuple(c / 255 for c in DYE[n]), dtype=np.float32)
base = _pix("entity/banner/base.png")
out = base.copy(); out[..., :3] = base[..., :3] * dye("white")
for pat, col in [("rhombus", "cyan"), ("stripe_bottom", "light_gray"), ("stripe_center", "gray"), ("border", "light_gray"),
                 ("stripe_middle", "black"), ("half_horizontal", "light_gray"), ("circle", "light_gray"), ("border", "black")]:
    t = _pix(f"entity/banner/{pat}.png"); a = t[..., 3:4]
    out[..., :3] = out[..., :3] * (1 - a) + t[..., :3] * dye(col) * a
im = bpy.data.images.new("ominous_flag.png", base.shape[1], base.shape[0], alpha=True)
im.pixels = out.flatten().tolist()
im.filepath_raw = os.path.join(mc.TEX, "entity/banner/ominous_flag.png"); im.file_format = "PNG"; im.save()
if MODE == "2":
    os.makedirs("frames", exist_ok=True); im.filepath_raw = os.path.abspath("frames/zz_flag.png"); im.save()
_bb = "entity/banner/banner_base.png" if os.path.exists(os.path.join(mc.TEX, "entity/banner/banner_base.png")) else "entity/banner/base.png"
def make_banner(name):
    b = link(bpy.data.objects.new(name, None)); b.rotation_mode = "XYZ"
    pole = boxobj(name + "Pole", [(-1, -1, -14, 2, 2, 88, 44, 0)], _bb, 64, 64, (0, 0, 0))
    bar = boxobj(name + "Bar", [(-10, -1, 72, 20, 2, 2, 0, 42)], _bb, 64, 64, (0, 0, 0))
    flag = boxobj(name + "Flag", [(-10, -2.6, 32, 20, 1, 40, 0, 0)], "entity/banner/ominous_flag.png", 64, 64, (0, 0, 0),
                  mat=mc.material(["entity/banner/ominous_flag.png"], alpha=True, emission=0.35))
    for o in (pole, bar, flag):
        o.parent = b
    b.scale = (0.4,) * 3
    return b
banner = make_banner("Banner")
banner_drop = make_banner("BannerStow")            # the same banner, handed off to world space as it goes into the chest

# ---- arrows (entity/projectiles/arrow.png: 16x5 side strip, two crossed planes)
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
def arrow_fly(f0, f1, a, b, stick=None):
    """an arrow flies from a to b between f0 and f1 (slight arc); vanishes on hit unless stick=frame it stays until."""
    o = arrow_obj()
    a, b = V(a), V(b)
    hide(o, f0, False)
    n = max(1, f1 - f0)
    prev = a
    for k in range(0, n + 1):
        t = k / n
        p = a.lerp(b, t) + V((0, 0, 0.35 * 4 * t * (1 - t)))
        d = (p - prev) if k else (b - a)
        o.location = p; o.rotation_quaternion = d.to_track_quat("-X", "Z")
        o.keyframe_insert("location", frame=f0 + k); o.keyframe_insert("rotation_quaternion", frame=f0 + k)
        prev = p
    hide(o, (stick if stick else f1 + 1), True)
    return o

# ---- golem-building blocks
IRON = {"all": "block/iron_block.png"}
PUMPKIN = {"side": "block/pumpkin_side.png", "top": "block/pumpkin_top.png", "bottom": "block/pumpkin_top.png"}
CARVED = {"front": "block/carved_pumpkin.png", "side": "block/pumpkin_side.png", "top": "block/pumpkin_top.png", "bottom": "block/pumpkin_top.png"}

# ================================================================== rigs
class RigX(mc.Rig):
    """mc.Rig plus per-box rest rotation about X (Java xRot) around an absolute Java pivot: needed for the ravager."""
    def __init__(self, name, parts, mat, tw, th):
        self.name = name
        self.root = bpy.data.objects.new(name, None); sc.collection.objects.link(self.root)
        self.parts = {}
        for pname, spec in parts.items():
            pv = spec["pivot"]
            pivot = V((pv[0], pv[2], 24 - pv[1])) * P
            Vv, Fc, U = [], [], []
            for bx in spec["boxes"]:
                jx, jy, jz, w, h, d = bx["box"]
                bx0, by0, bz0 = mc._java_to_blender(jx, jy, jz, w, h, d)
                v_, f_, u_ = mc._box_mesh(name, bx0 - pv[0], by0 - pv[2], bz0 - (24 - pv[1]), w, d, h,
                                          bx["uv"][0], bx["uv"][1], w, h, d, tw, th, 0, bx.get("mirror", False))
                if "rx" in bx:
                    ang, rp = bx["rx"]
                    c = V((rp[0] - pv[0], rp[2] - pv[2], (24 - rp[1]) - (24 - pv[1])))
                    M = Matrix.Rotation(R(ang), 3, "X")
                    v_ = [tuple(M @ (V(q) - c) + c) for q in v_]
                n = len(Vv); Vv += v_; Fc += [[i + n for i in f] for f in f_]; U += u_
            me = bpy.data.meshes.new(f"{name}_{pname}")
            me.from_pydata([tuple(V(q) * P) for q in Vv], [], Fc); me.update()
            me.materials.append(mat)
            uvl = me.uv_layers.new(name="UV")
            for li in range(len(me.loops)): uvl.data[li].uv = U[li]
            ob = bpy.data.objects.new(f"{name}_{pname}", me); sc.collection.objects.link(ob)
            ob.rotation_mode = "XYZ"
            self.parts[pname] = (ob, pivot, spec.get("parent"))
        for pname, (ob, pivot, parent_name) in self.parts.items():
            if parent_name:
                pob, ppiv, _ = self.parts[parent_name]
                ob.parent = pob; ob.location = pivot - ppiv
            else:
                ob.parent = self.root; ob.location = pivot

# NB mc._box_mesh multiplies by PX itself; RigX feeds px and rescales, so undo that here
def _box_px(*a, **k):
    v, f, u = _orig_box(*a, **k)
    return [tuple(c / P for c in q) for q in v], f, u
_orig_box = mc._box_mesh

PILLAGER = {
    "body": {"pivot": (0, 12, 0), "boxes": [{"box": (-4, 0, -3, 8, 12, 6), "uv": (16, 20)},
                                             {"box": (-4, 0, -3, 8, 20, 6), "uv": (0, 38), "inflate": 0.5}]},
    "head": {"pivot": (0, 0, 0), "parent": "body", "boxes": [{"box": (-4, -10, -4, 8, 10, 8), "uv": (0, 0)},
                                                             {"box": (-1, -3, -6, 2, 4, 2), "uv": (24, 0)}]},
    "arm_r": {"pivot": (-5, 2, 0), "parent": "body", "boxes": [{"box": (-8, 0, -2, 4, 12, 4), "uv": (40, 46)}]},
    "arm_l": {"pivot": (5, 2, 0), "parent": "body", "boxes": [{"box": (4, 0, -2, 4, 12, 4), "uv": (40, 46), "mirror": True}]},
    "leg_r": {"pivot": (-2, 12, 0), "boxes": [{"box": (-4, 12, -2, 4, 12, 4), "uv": (0, 22)}]},
    "leg_l": {"pivot": (2, 12, 0), "boxes": [{"box": (0, 12, -2, 4, 12, 4), "uv": (0, 22), "mirror": True}]},
}
RAVAGER = {
    "body": {"pivot": (0, 1, 2), "boxes": [{"box": (-7, -9, -5, 14, 16, 20), "uv": (0, 55), "rx": (90, (0, 1, 2))},
                                            {"box": (-6, 7, -5, 12, 13, 18), "uv": (0, 91), "rx": (90, (0, 1, 2))}]},
    "neck": {"pivot": (0, -7, 5.5), "boxes": [{"box": (-5, -8, -12.5, 10, 10, 18), "uv": (68, 73)}]},
    "head": {"pivot": (0, 9, -11.5), "parent": "neck", "boxes": [
        {"box": (-8, -11, -25.5, 16, 20, 16), "uv": (0, 0)},
        {"box": (-2, 3, -29.5, 4, 8, 4), "uv": (0, 0)},
        {"box": (-10, -19, -21.5, 2, 14, 4), "uv": (74, 55), "rx": (63, (-10, -5, -19.5))},
        {"box": (8, -19, -21.5, 2, 14, 4), "uv": (74, 55), "mirror": True, "rx": (63, (8, -5, -19.5))}]},
    "mouth": {"pivot": (0, 7, -9.5), "parent": "head", "boxes": [{"box": (-8, 7, -25.5, 16, 3, 16), "uv": (0, 36)}]},
    "leg_rh": {"pivot": (-8, -13, 18), "boxes": [{"box": (-12, -13, 14, 8, 37, 8), "uv": (96, 0)}]},
    "leg_lh": {"pivot": (8, -13, 18), "boxes": [{"box": (4, -13, 14, 8, 37, 8), "uv": (96, 0), "mirror": True}]},
    "leg_rf": {"pivot": (-8, -13, -4), "boxes": [{"box": (-12, -13, -8, 8, 37, 8), "uv": (96, 0)}]},
    "leg_lf": {"pivot": (8, -13, -4), "boxes": [{"box": (4, -13, -8, 8, 37, 8), "uv": (96, 0), "mirror": True}]},
}

def pillager(name):
    m = mc.material(["entity/illager/pillager.png"], alpha=True)
    r = mc.Rig(name, PILLAGER, m, 64, 64, overlay_mat=m)
    hm = own_material(r)
    r.hurt = add_hurt(hm)
    xb = item_obj(name + "_crossbow", "item/crossbow_arrow.png", px_size=0.034)
    xb.parent = r["arm_r"]; xb.location = V((-1, -2.5, -10.5)) * P; xb.rotation_euler = (R(90), R(-45), 0)
    ATTACHED[name] = [xb]
    return r

def ravager(name):
    m = mc.material(["entity/illager/ravager.png"], alpha=True).copy()
    mc._box_mesh = _box_px
    try:
        r = RigX(name, RAVAGER, m, 128, 128)
    finally:
        mc._box_mesh = _orig_box
    r.hurt = add_hurt(m)
    return r

class Golem:
    def __init__(self, name):
        self.rig = mc.iron_golem(name)
        m = own_material(self.rig)
        nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
        col = bsdf.inputs["Base Color"].links[0].from_socket
        self.cr = {}
        for stage in ("low", "medium", "high"):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = mc._img(f"entity/iron_golem/iron_golem_crackiness_{stage}.png"); t.interpolation = "Closest"
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
            nt.links.new(t.outputs["Alpha"], mul.inputs[0])
            mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[1]); nt.links.new(t.outputs["Color"], mx.inputs[2])
            col = mx.outputs[0]; self.cr[stage] = mul.inputs[1]
        nt.links.new(col, bsdf.inputs["Base Color"])
        self.stage = None
        self.hurt = add_hurt(m)
        self.crack(None, 0)
    def crack(self, stage, frame):
        for s, sock in self.cr.items():
            sock.default_value = 1.0 if s == self.stage else 0.0; sock.keyframe_insert("default_value", frame=frame - 1)
        for s, sock in self.cr.items():
            sock.default_value = 1.0 if s == stage else 0.0; sock.keyframe_insert("default_value", frame=frame)
        self.stage = stage

alex = mc.alex("Alex")
def _face_variant(src, name, edits):
    im0 = mc._img(src); W_, H_ = im0.size; px = list(im0.pixels)
    for (x, y), col in edits:
        i = ((H_ - 1 - y) * W_ + x) * 4; px[i:i + 4] = [c / 255 for c in col] + [1.0]
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = px
    im.filepath_raw = os.path.join(mc.TEX, "entity/player/slim", name); im.file_format = "PNG"; im.save()
    return "entity/player/slim/" + name
_SK, _WH, _GR, _MO = (0xEF, 0xDA, 0xBF), (0xFF, 0xFF, 0xFF), (0x23, 0x62, 0x24), (0x6A, 0x2E, 0x22)
WIDE_TEX = _face_variant("entity/player/slim/alex.png", "alex_wide.png",
                         [((9, 11), _WH), ((10, 11), _WH), ((13, 11), _WH), ((14, 11), _WH),       # eyes two pixels tall
                          ((10, 11), _GR), ((13, 11), _GR),                                       # pupils taller too
                          ((11, 14), _MO), ((12, 14), _MO), ((11, 15), _MO), ((12, 15), _MO)])     # small open mouth (shock)
SMILE_TEX = _face_variant("entity/player/slim/alex.png", "alex_smile.png",
                          [((10, 14), _MO), ((13, 14), _MO), ((11, 15), _MO), ((12, 15), _MO),
                           ((11, 14), (0xFF, 0xF4, 0xEA)), ((12, 14), (0xFF, 0xF4, 0xEA))])        # corners up, teeth
_amat = alex["head"].data.materials[0]
_ant = _amat.node_tree; _ab = _ant.nodes["Principled BSDF"]
_FACE = {}
for key_, tex_ in (("wide", WIDE_TEX), ("smile", SMILE_TEX)):
    base_out = [l for l in _ant.links if l.to_socket == _ab.inputs["Base Color"]][0].from_socket
    tn = _ant.nodes.new("ShaderNodeTexImage"); tn.image = mc._img(tex_); tn.interpolation = "Closest"
    uv_src = [l.from_socket for l in _ant.links if l.to_node.type == "TEX_IMAGE" and l.to_socket.name == "Vector"]
    if uv_src:
        _ant.links.new(uv_src[0], tn.inputs["Vector"])
    mx = _ant.nodes.new("ShaderNodeMixRGB")
    _ant.links.new(base_out, mx.inputs[1]); _ant.links.new(tn.outputs["Color"], mx.inputs[2])
    _ant.links.new(mx.outputs[0], _ab.inputs["Base Color"])
    _FACE[key_] = mx.inputs[0]
def face(f, which=None):
    for k_, sock in _FACE.items():
        sock.default_value = 1.0 if k_ == which else 0.0; sock.keyframe_insert("default_value", frame=f)
face(0, None)
G0 = Golem("Golem"); GA = Golem("GolemA"); GB = Golem("GolemB")
g0, ga, gb = G0.rig, GA.rig, GB.rig
baby = mc.villager("Baby", baby=True, profession=None)
farmer = mc.villager("Farmer", profession="farmer")
smith = mc.villager("Smith", profession="weaponsmith")
libr = mc.villager("Librarian", profession="librarian")
fisher = mc.villager("Fisher", profession="fisherman")
for v_ in (farmer, smith, libr, fisher):
    v_.root.scale = (0.88, 0.88, 0.88)                                   # final: heads clear the 2-block door lintel
W1 = [pillager(f"P{i}") for i in (1, 2, 3)]
W2 = [pillager(f"P{i}") for i in (4, 5, 6, 7, 8, 9, 10)]
P4, P5, P6, P7, P8, P9, P10 = W2
rav = ravager("Ravager")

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

def g(x, y, dz=0.0):
    return V((x, y, gz(x, y) + dz))

def snap(rig, f, loc=None, yaw=None, pitch=0.0, roll=0.0):
    """teleport at a cut: hold the old transform until f-1, new one from f."""
    if rig.name in _root:
        root(rig, f - 1)
    root(rig, f, loc=loc, yaw=yaw, pitch=pitch, roll=roll)

def yaw_to(a, b):
    d = V(b) - V(a)
    return math.degrees(math.atan2(d.x, -d.y))

def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)

def walk(rig, f0, f1, p0, p1, yaw=None, period=16, amp=32, bob=0.04, arms=True, lean=4, ramp=True, legs=("leg_r", "leg_l")):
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
        pos = p0.lerp(p1, t * 0.85 + smooth(t) * 0.15)
        ph = (f - f0) / period * 2 * math.pi
        pos.z = gz(pos.x, pos.y) + abs(math.sin(ph)) * bob * k
        s = math.sin(ph) * amp * k
        root(rig, f, loc=pos, yaw=yaw)
        kw = {legs[0]: (s, 0, 0), legs[1]: (-s, 0, 0)}
        if "body" in rig.parts and legs[0] == "leg_r":
            kw["body"] = (lean * k, 0, 0)
        if arms and "arm_r" in rig.parts:
            kw.update({"arm_r": (-s * 0.85, 0, 0), "arm_l": (s * 0.85, 0, 0)})
        rig.key(f, **kw)

def walk_path(rig, f0, f1, pts, **kw):
    """walk through waypoints, frames split by distance."""
    pts = [V(q) for q in pts]
    d = [ (b - a).length for a, b in zip(pts[:-1], pts[1:]) ]
    tot = sum(d); f = f0
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        fe = f1 if i == len(d) - 1 else f0 + int(round((f1 - f0) * sum(d[:i + 1]) / tot))
        walk(rig, f, fe, a, b, ramp=False, **kw); f = fe

def rav_walk(f0, f1, p0, p1, period=12, amp=30):
    """ravager gait: diagonal pairs, head bobbing."""
    step = 3
    p0, p1 = V(p0), V(p1); yaw = yaw_to(p0, p1)
    for f in list(range(f0, f1, step)) + [f1]:
        t = (f - f0) / max(1, f1 - f0)
        pos = p0.lerp(p1, t); pos.z = gz(pos.x, pos.y)
        ph = (f - f0) / period * 2 * math.pi
        s = math.sin(ph) * amp
        root(rav, f, loc=pos, yaw=yaw)
        rav.key(f, leg_rf=(s, 0, 0), leg_lh=(s, 0, 0), leg_lf=(-s, 0, 0), leg_rh=(-s, 0, 0),
                neck=(math.sin(ph * 2) * 4, 0, 0))

def rest(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts if k not in ("arms", "lid")}
    kw.update(extra)
    rig.key(f, **kw)

def aim(p, f):
    """pillager crossbow hold (Java CROSSBOW_HOLD): right arm level, left arm reaching across to the stock."""
    p.key(f, arm_r=(-88, 0, 12), arm_l=(-82, 0, -38), head=(0, 0, 0))

def golem_swing(gr, f, double=True, splay=8):
    """Java iron-golem attack: both arms whip up from hanging to forward-up.
    final: the arms reach the target's hip height ON the beat frame f (contact), then carry on up while the target
    (launched at f by fling) is already rising; arms splay outward so they pass beside a target centred in front."""
    sl = (0, 0, splay) if double else (0, 0, 0)
    gr.key(f - 4, arm_r=(20, 0, 0), arm_l=(20, 0, 0), body=(-4, 0, 0))
    gr.key(f, arm_r=(-55, 0, -splay), arm_l=(-55, 0, splay) if double else (0, 0, 0), body=(6, 0, 0))
    gr.key(f + 3, arm_r=(-118, 0, -splay), arm_l=(-118, 0, splay) if double else (0, 0, 0), body=(8, 0, 0))
    gr.key(f + 8, arm_r=(-100, 0, -splay), arm_l=(-100, 0, splay) if double else (0, 0, 0), body=(5, 0, 0))
    gr.key(f + 17, arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))

def fling(rig, f, p0, p1, height, dur=16, spin=450, hurt=None, land_dz=0.32):   # final: one tumble, lands on its back (pitch -90) without a snap
    """launched by a golem: big upward arc, tumbling."""
    p0, p1 = V(p0), V(p1)
    if hurt is not None:
        flash(hurt, f)
    root(rig, f - 1, loc=p0)
    for k in range(0, dur + 1, 2):
        t = k / dur
        p = p0.lerp(p1, 1 - (1 - t) ** 2); p.z = p0.z * (1 - t) + p1.z * t + 4 * height * t * (1 - t) + land_dz * t
        root(rig, f + k, loc=p, pitch=-spin * t)
    root(rig, f + dur, loc=p1 + V((0, 0, land_dz)), pitch=-90 - 360 * round((spin - 90) / 360))

def die(rig, f, roll=90, big=False, hide_at=None, poof_at=None):
    """Java death: red tint, tips over sideways, then the white poof."""
    flash(rig.hurt, f, hold=8, amt=0.6)
    if roll is not None:
        root(rig, f)
        root(rig, f + 8, roll=roll, loc=where(rig) + V((0, 0, 0.58)))      # final: lies on its side ON the ground
    l = where(rig)
    pf = poof_at or f + 10
    poof(pf, (l.x, l.y, l.z + 0.4), big=big)
    hide(rig, hide_at or pf + 1, True)

def shoot_pose(p, f):
    aim(p, f - 6)
    p.key(f, arm_r=(-96, 0, 12), arm_l=(-90, 0, -38))       # small recoil kick
    p.key(f + 3, arm_r=(-88, 0, 12), arm_l=(-82, 0, -38))

def hand_world(rig, part="arm_r", off=(0, -1.0, -11.0)):
    return rig[part].matrix_world @ (V(off) * P)

# ================================================================== lighting (colour script)
world = mc.sky(color=(0.86, 0.52, 0.36), strength=0.9)
bg = world.node_tree.nodes["Background"]
sun = mc.sun(rot=(82, 0, -90), energy=3.0, color=(1.0, 0.55, 0.3), name="Sun")
fill = mc.sun(rot=(60, 0, 30), energy=0.6, color=(0.7, 0.8, 1.0), name="SkyFill")
fill.data.use_shadow = False
sun.data.angle = R(4)
def sky_key(f, col, strength, sun_e, sun_col=None, sun_rot=None, fill_e=None):
    bg.inputs[0].default_value = (*mc.srgb(col), 1); bg.inputs[0].keyframe_insert("default_value", frame=f)
    bg.inputs[1].default_value = strength; bg.inputs[1].keyframe_insert("default_value", frame=f)
    sun.data.energy = sun_e; sun.data.keyframe_insert("energy", frame=f)
    if fill_e is None:
        fill_e = 0.15 + strength * 0.55
        if col == NIGHT:
            fill_e = 1.05                                   # final: more night fill so faces read
    fill.data.energy = fill_e; fill.data.keyframe_insert("energy", frame=f)
    if sun_col:
        sun.data.color = mc.srgb(sun_col); sun.data.keyframe_insert("color", frame=f)
    if sun_rot:
        sun.rotation_euler = [R(a) for a in sun_rot]; sun.keyframe_insert("rotation_euler", frame=f)
SUNSET, DUSK, NIGHT, DAWN, SUNRISE, CLEAR = (0.86, 0.52, 0.36), (0.30, 0.36, 0.62), (0.11, 0.14, 0.27), (0.55, 0.50, 0.64), (0.92, 0.68, 0.52), (0.47, 0.65, 1.0)
SKY = [  # (first frame, colour, strength, sun energy, sun colour, sun rotation)
    (0, SUNSET, 0.9, 3.0, (1.0, 0.55, 0.3), (82, 0, -90)),
    (101, DUSK, 0.8, 1.4, (0.75, 0.72, 0.95), (76, 0, -80)),
    (274, NIGHT, 0.95, 1.7, (0.62, 0.72, 1.0), (55, 0, -45)),      # final: brighter moon
    (950, DAWN, 0.8, 1.5, (1.0, 0.78, 0.65), (80, 0, 90)),
    (1022, CLEAR, 1.0, 4.2, (1.0, 0.95, 0.85), (50, 0, 30)),
]
for i, (f, col, s, e, c, r_) in enumerate(SKY):
    if f > 0:
        pc = SKY[i - 1]
        sky_key(f - 1, pc[1], pc[2], pc[3], pc[4], pc[5]) if i - 1 != 3 else sky_key(f - 1, SUNRISE, 0.95, 3.0, (1.0, 0.8, 0.6), (78, 0, 95))
    sky_key(f, col, s, e, c, r_)
sky_key(979, DAWN, 0.8, 1.5, (1.0, 0.78, 0.65), (80, 0, 90))
sky_key(1021, SUNRISE, 0.95, 3.0, (1.0, 0.8, 0.6), (78, 0, 95))   # shot 37: the sky turns to sunrise
for tl in TORCH_LIGHTS:
    for f, e in [(0, 40), (100, 40), (101, 140), (1021, 140), (1022, 0)]:
        tl.data.energy = e; tl.data.keyframe_insert("energy", frame=f)

# ================================================================== camera
cam = mc.camera(lens=24)
cam.data.clip_start = 0.05
CUTS = [0, 43, 72, 101, 130, 173, 187, 202, 216, 245, 259, 274, 302, 346, 374, 432, 461, 490, 518, 576, 605, 634, 662, 691,
        720, 763, 778, 792, 806, 835, 850, 864, 893, 907, 922, 950, 979, 1022, 1066, 1200]
SHOTS = {}
def ck(f, loc, look, lens=None, interp="LINEAR"):
    prev = cam.rotation_euler.copy()
    cam.location = loc
    q = (V(look) - V(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", prev)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    SHOTS.setdefault("interp", {})[f] = interp
def shot(n, a, la, b=None, lb=None, lens0=24, lens1=None, interp="LINEAR"):
    f0, f1 = CUTS[n - 1], CUTS[n]
    ck(f0, a, la, lens0, interp); ck(f1 - 1, b or a, lb or la, lens1 or lens0, interp)
SHAKES = []
def shake(f, n=4, amt=0.06):
    SHAKES.append((f, f + n, amt))

# ================================================================== STORY
FOLLOW = []      # (f0, f1, fn(frame)) evaluated after all animation is keyed
for r_ in [alex, g0, ga, gb, baby, farmer, smith, libr, fisher, rav] + W1 + W2:
    rest(r_, 0)
# parking spots (hidden) for everyone who enters later
for i, p in enumerate(W1 + W2):
    snap(p, 0, loc=(-40, -18 + i, 0), yaw=-90); hide(p, 0, True)
snap(rav, 0, loc=(-40, 0, 0), yaw=-90); hide(rav, 0, True)
for gr in (ga, gb):
    snap(gr, 0, loc=(-40, 20, 0), yaw=-90); hide(gr, 0, True)
hide(ENDER, 0, True)
for v_, fin in ((farmer, 101), (smith, 130), (libr, 130), (fisher, 130), (baby, 130)):
    hide(v_, 0, True); hide(v_, fin, False)
snap(g0, 0, loc=g(6.2, -0.5), yaw=-90)

# ---------------- S1 (0-43) HOOK: Alex strides into the village with the captain's ominous banner, omen smoke around her
A1, A2 = g(-4.4, -0.55), g(-1.8, -0.55)
hide(alex, 0, False)
walk(alex, 0, 30, A1, A2 - V((0.3, 0, 0)), yaw=90, period=16, amp=30, bob=0.04, ramp=False)
for f in list(range(0, 31, 4)) + [30, 34]:
    alex.key(f, arm_r=(-28, 0, 0))                                       # the banner arm stays up while she walks
alex.key(0, head=(-8, 0, 0))                                              # chin up, proud
root(alex, 30); root(alex, 34, loc=A2)                                    # the horn: she freezes mid-step
alex.key(29, leg_r=(18, 0, 0), leg_l=(-18, 0, 0), head=(-8, 0, 0))
alex.key(34, leg_r=(6, 0, 0), leg_l=(-6, 0, 0), head=(0, 0, 18), body=(0, 0, 8))   # head snaps back over her shoulder
alex.key(40, head=(0, 0, 30), body=(0, 0, 10))
hand_item(alex, "arm_r", banner, None, None, loc=(-1.2, -1.5, -10.5))
banner.rotation_mode = "ZYX"; banner.rotation_euler = (R(28), 0, R(-90))     # upright in her fist, flag toward her right side
alex.key(42, arm_r=(-30, 0, 0))
ENDA = [(-9.0, -18.5)]
shot(1, (-0.9, -2.2, 0.78), (-3.4, -0.4, 1.35), (0.15, -2.1, 0.8), (-1.95, -0.45, 1.4), 22)

# ---------------- S2 (43-72) she turns: three pillagers rise on the hill top against the sunset
HILLTOP = -23.6
W1_TOP = [g(HILLTOP, -1.4), g(HILLTOP - 0.6, 0.0), g(HILLTOP, 1.4)]
for p, l in zip(W1, W1_TOP):
    snap(p, 43, loc=l - V((0, 0, 1.2)), yaw=90); hide(p, 44, False)       # they climb into view over the crest
    root(p, 50, loc=l); aim(p, 52)
root(alex, 42, loc=A2, yaw=90); root(alex, 43, yaw=-90)                 # final: she has already spun round at the cut
alex.key(43, head=(0, 0, 0), body=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
shot(2, (-0.45, -1.35, 1.72), (-23.6, 4.5, 4.4), (-0.5, -1.33, 1.71), (-23.6, 4.5, 4.4), 40)

# ---------------- S3 (72-101) close-up: she looks at the banner in her hand -> "I brought this"
alex.key(72, head=(0, 0, 0), arm_r=(-30, 0, 0))
alex.key(76, head=(-6, 0, 0))                                             # jolt
face(74, "wide"); face(100, "wide")                                       # final: eyes go wide
alex.key(84, head=(-16, 0, -28), arm_r=(-62, 0, 12))                      # brings the banner up beside her and stares UP at the flag
alex.key(96, head=(-18, 0, -30), arm_r=(-64, 0, 12))
alex.key(100, head=(-16, 0, -30), arm_r=(-64, 0, 12)); alex.key(101, arm_r=(-30, 0, 0), head=(0, 0, 0))
shot(3, (-3.05, -1.2, 1.3), (-1.8, -0.55, 1.72), (-2.85, -1.1, 1.32), (-1.8, -0.55, 1.72), 24, 26)

# ---------------- S4 (101-130) a farmer rings the village bell
snap(farmer, 101, loc=g(8.75, 1.0), yaw=yaw_to(g(8.75, 1.0), BELL))       # final: beside the bell, clear of the posts and its swing
for f in (99, 113):
    farmer.key(f, head=(0, 0, 0)); okey(farmer["arms"], f, rot=(-43, 0, 0))
    okey(farmer["arms"], f + 2, rot=(-75, 0, 0)); okey(farmer["arms"], f + 7, rot=(-43, 0, 0))
for f0 in (101, 115):
    for k, r in [(0, 0), (2, 22), (6, -18), (10, 12), (13, -6)]:
        okey(bell, f0 + k, rot=(r, 0, 0))
okey(bell, 129, rot=(0, 0, 0))
bell_light = mc.point_light(BELL + V((0, -0.6, 1.6)), energy=0, color=(1, 0.85, 0.45), name="BellFlash", size=0.4)
for f, e in [(0, 0), (100, 0), (101, 500), (106, 60), (114, 0), (115, 500), (120, 60), (128, 0)]:
    bell_light.data.energy = e; bell_light.data.keyframe_insert("energy", frame=f)
shot(4, (6.9, -1.4, 0.6), (8.0, 1.5, 1.7), (6.88, -1.42, 0.6), (8.0, 1.5, 1.75), 20)        # final: bell and farmer side by side, golem out of frame

# ---------------- S5 (130-173) wide geography: villagers flee indoors, doors shut on the beat, golem steps west,
#                  Alex in the middle, one baby villager left outside
face(101, None)
walk_path(farmer, 130, 150, [g(8.75, 1.0), g(8.4, 0.3), g(7.05, 0.4), g(6.0, 1.15), g(5.9, 2.6), g(5.5, 3.3), g(5.5, 3.95)], period=8, amp=40, arms=False); hide(farmer, 151, True)
door("H3", 154, False, dur=4)                                             # final: the farmer slams the baby's door on the beat: the baby is locked out
snap(smith, 130, loc=g(11.4, 1.6)); walk_path(smith, 130, 137, [g(11.4, 1.6), g(11.5, 3.05)], period=8, amp=40, arms=False)
door("WS", 140, False, dur=4); hide(smith, 138, True)                     # final: WS door shuts on the first beat
snap(libr, 130, loc=g(16.5, 0.5)); walk_path(libr, 130, 139, [g(16.5, 0.5), g(18.5, 2.2), g(18.5, 3.05)], period=8, amp=40, arms=False)
door("H5", 140, False, dur=4); hide(libr, 140, True)
snap(fisher, 130, loc=g(16.7, -1.5)); walk(fisher, 130, 156, g(16.7, -1.5), g(21.4, -1.5), period=8, amp=40, arms=False)
door("H6", 156, False, dur=3); hide(fisher, 157, True)
BABY_SPOT = g(4.7, 3.2)                                                   # final: right outside the baby's (shut) door
snap(baby, 130, loc=BABY_SPOT, yaw=-40)
for f in (134, 146, 158, 170):                                            # turning this way and that, lost
    root(baby, f, yaw=-40 if (f // 12) % 2 else 40)
G0_POS = g(4.6, -0.35)
snap(g0, 130, loc=g(6.2, -0.5), yaw=-90)
walk(g0, 140, 172, g(6.2, -0.5), G0_POS, yaw=-90, period=24, amp=22, bob=0.03)
snap(alex, 130, loc=g(4.0, 1.2), yaw=-90)                                 # final: clear of the golem's path
alex.key(130, head=(0, 0, 0), arm_r=(-30, 0, 0))
shot(5, (5.4, -2.4, 6.2), (5.8, 2.4, 0.5), (5.35, -2.35, 6.15), (5.8, 2.4, 0.5), 20)                 # final: high closer wide, baby at its shut door readable

# ---------------- S6 (173-187) wave 1 runs down the hill from the left, one fires
W1_RUN = [(g(-13.0, -1.6), g(-10.4, -1.6)), (g(-14.2, 0.2), g(-11.4, 0.2)), (g(-12.4, 1.4), g(-10.6, 1.4))]
for p, (a, b) in zip(W1, W1_RUN):
    snap(p, 173, loc=a, yaw=90)
    walk(p, 173, 186, a, b, yaw=90, period=8, amp=40, arms=False)
    aim(p, 173)
shoot_pose(W1[2], 181)
arrow_fly(181, 186, (-10.2, 1.3, 1.5), (-5.0, 1.0, 1.6))
shot(6, (-9.6, -4.4, 0.45), (-12.4, 0.2, 1.7), (-9.5, -4.35, 0.45), (-11.8, 0.2, 1.75), 24)

# ---------------- S7 (187-202) arrows strike the golem: red flash, cracks low -> medium, 4-frame shake
snap(g0, 187, loc=G0_POS, yaw=-90)
rest(g0, 187)
for fh, stage in [(190, "low"), (196, "medium")]:
    arrow_fly(fh - 4, fh, (G0_POS.x - 6, -0.6, 1.9), (G0_POS.x - 0.45, -0.35, 1.85))
    flash(G0.hurt, fh, hold=3); G0.crack(stage, fh)
    g0.key(fh, body=(-7, 0, 0), head=(-6, 0, 0)); g0.key(fh + 4, body=(0, 0, 0), head=(0, 0, 0))
shake(190, 4, 0.05)
shot(7, (3.0, -1.55, 1.85), (4.6, -0.35, 1.95), (3.05, -1.5, 1.85), (4.6, -0.35, 1.95), 22)

# ---------------- S8 (202-216) the golem swings and flings pillager 1 sky-high (whip pan up)
P1_AT = g(G0_POS.x - 1.75, G0_POS.y)                                      # final: centred between his arms, at arm's length
snap(W1[0], 202, loc=P1_AT, yaw=90); aim(W1[0], 202)
golem_swing(g0, 206)
fling(W1[0], 206, P1_AT, g(-1.2, -0.9), 4.2, dur=20, hurt=W1[0].hurt)
ck(202, (4.9, -3.6, 1.0), (3.9, -0.4, 1.7), 22)
ck(207, (4.9, -3.6, 1.0), (3.7, -0.4, 1.9), 22, "BEZIER")
ck(212, (4.9, -3.6, 1.2), (2.4, -0.6, 5.2), 22, "BEZIER")
ck(215, (4.9, -3.6, 1.2), (2.1, -0.65, 5.6), 22)

# ---------------- S9 (216-245) Alex shields the locked-out baby from a stray arrow; the baby opens its door (Java villagers
#                  open wooden doors) and darts in; Alex shuts the door behind it on the beat
SHIELD = g(4.0, 2.3)
snap(alex, 216, loc=g(5.0, 1.65), yaw=-50)
walk(alex, 216, 222, g(5.0, 1.65), SHIELD, period=8, amp=40, bob=0.05)        # leaps between the baby and the hill
root(alex, 222, yaw=-90)
arrow_fly(218, 223, (-2.0, 2.3, 1.8), (3.55, 2.35, 0.12), stick=1022)          # the arrow sticks in the ground by them
snap(baby, 216, loc=BABY_SPOT, yaw=-60)
for f in (216, 218):
    root(baby, f, loc=BABY_SPOT, yaw=-60 if f == 216 else 30)
root(baby, 220, loc=BABY_SPOT, pitch=0); root(baby, 221, loc=BABY_SPOT + V((0, 0, 0.16))); root(baby, 222, loc=BABY_SPOT)   # the baby jumps in fright
door("H3", 222, True, dur=2)                                                   # ...and opens its own door
DOORWAY = g(5.5, 4.65)
walk_path(baby, 222, 229, [BABY_SPOT, g(5.5, 3.6), DOORWAY], period=6, amp=44)   # final: straight through the middle of the doorway
hide(baby, 230, True)
alex.key(224, arm_l=(0, 0, 0))
root(alex, 225, yaw=-90); root(alex, 228, yaw=yaw_to(SHIELD, g(5.5, 4.0)))
alex.key(227, arm_l=(-20, 0, 0)); alex.key(230, arm_l=(-75, 0, 0)); alex.key(236, arm_l=(-10, 0, 0))   # pulls the door shut
door("H3", 230, False, dur=3)                                                  # she shuts the door on the beat
root(alex, 238); root(alex, 244, yaw=-90)
shot(9, (6.75, -0.95, 1.15), (4.85, 2.5, 0.95), (6.72, -0.93, 1.15), (4.85, 2.5, 0.95), 22)

# ---------------- S10 (245-259) a volley: cracks medium -> high; golem flings pillagers 2 and 3 with both arms
P2_AT, P3_AT = g(G0_POS.x - 1.75, G0_POS.y), g(G0_POS.x - 2.6, G0_POS.y + 1.2)    # final: P2 centred, P3 just behind
for p, l in ((W1[1], P2_AT), (W1[2], P3_AT)):
    snap(p, 245, loc=l, yaw=90); aim(p, 245)
snap(g0, 245, loc=G0_POS, yaw=-90)
arrow_fly(244, 247, (P2_AT.x + 0.9, P2_AT.y - 0.3, 1.45), (G0_POS.x - 0.45, -0.6, 1.6))
arrow_fly(245, 248, (P3_AT.x + 0.9, P3_AT.y - 0.1, 1.45), (G0_POS.x - 0.45, -0.1, 1.7))
flash(G0.hurt, 248, hold=3); G0.crack("high", 248)
g0.key(248, body=(-9, 0, 0), head=(-8, 0, 0)); g0.key(251, body=(0, 0, 0), head=(0, 0, 0))
shake(248, 3, 0.05)
golem_swing(g0, 254)
fling(W1[1], 254, P2_AT, g(-1.8, -2.3), 3.4, dur=12, hurt=W1[1].hurt)
fling(W1[2], 254, P3_AT, g(-2.2, 1.4), 3.0, dur=12, hurt=W1[2].hurt)
shot(10, (3.0, -3.7, 1.5), (3.5, -0.2, 1.7), (2.98, -3.68, 1.5), (3.5, -0.2, 1.75), 20)          # final: golem + both pillagers in frame

# ---------------- S11 (259-274) they land, flash red, tip over and puff away; the cracked golem staggers alone
LAND = [g(-1.2, -0.9), g(-1.8, -2.3), g(-2.2, 1.4)]
snap(W1[0], 259, loc=LAND[0] + V((0, 0, 0.32)), yaw=90, pitch=-90)
die(W1[0], 259, roll=None); die(W1[1], 266, roll=None, poof_at=270); die(W1[2], 267, roll=None, poof_at=271)
snap(g0, 259, loc=G0_POS, yaw=-90)
g0.key(259, body=(0, 0, 0), head=(0, 0, 0))
root(g0, 262, loc=G0_POS, roll=0); root(g0, 266, loc=G0_POS + V((0.15, 0.1, 0)), roll=-6); root(g0, 272, loc=G0_POS + V((0.25, 0.05, 0)), roll=3)
g0.key(266, body=(10, 0, -4), head=(14, 0, 0), arm_r=(6, 0, 0), arm_l=(6, 0, 0)); g0.key(273, body=(12, 0, 2), head=(16, 0, 0))
shot(11, (2.2, -6.8, 2.1), (0.6, -0.4, 1.0), (2.2, -6.75, 2.1), (0.6, -0.4, 1.0), 22)

# ---------------- S12 (274-302) the horn again: wave 2 crests the hill, with a ravager that roars
W2_TOP = [g(HILLTOP + 0.3, -3.2), g(HILLTOP - 0.2, -1.9), g(HILLTOP + 0.2, 2.0), g(HILLTOP - 0.4, 3.3),
          g(HILLTOP - 1.6, -2.6), g(HILLTOP - 1.6, 2.6), g(HILLTOP - 3.0, 0.0)]
RAV_TOP = g(HILLTOP + 0.4, 0.1)
for p, l in zip(W2, W2_TOP):
    snap(p, 274, loc=l - V((0, 0, 1.4)), yaw=90); hide(p, 274, False)
    root(p, 282, loc=l); aim(p, 284)
snap(rav, 274, loc=RAV_TOP - V((0, 0, 1.6)), yaw=90); hide(rav, 274, False)
root(rav, 283, loc=RAV_TOP)
def roar(f, n=14):
    rav.key(f, head=(0, 0, 0), mouth=(0, 0, 0))
    rav.key(f + 4, head=(-26, 0, 0), mouth=(38, 0, 0))
    for k in range(6, n, 3):
        rav.key(f + k, head=(-22, (6 if (k // 3) % 2 else -6), 0), mouth=(40, 0, 0))
    rav.key(f + n + 4, head=(0, 0, 0), mouth=(0, 0, 0))
roar(286)
snap(g0, 274, loc=G0_POS + V((0.25, 0.05, 0)), yaw=-90, roll=0)
g0.key(274, body=(10, 0, 0), head=(4, 0, 0))
shot(12, (7.3, -1.25, 2.0), (-23.0, 3.3, 4.6), (7.28, -1.24, 2.0), (-23.0, 3.3, 4.6), 35)

# ---------------- S13 (302-346) over Alex's shoulder (banner in frame): the broken golem hangs its head; wave 2 far behind
G0_LOW = g(3.8, -1.3)
snap(g0, 302, loc=G0_LOW, yaw=80, roll=0)
g0.key(302, body=(14, 0, 0), head=(30, 0, 0), arm_r=(4, 0, -3), arm_l=(4, 0, 3))
for f in range(306, 346, 10):
    g0.key(f, body=(14 + (f // 10 % 2) * 3, 0, 0))
snap(alex, 302, loc=g(5.7, -1.0), yaw=yaw_to(g(5.7, -1.0), G0_LOW))      # final: faces the golem; banner on the camera side
alex.key(302, head=(6, 0, 0), arm_r=(-40, 0, 0), arm_l=(0, 0, 0), leg_r=(0, 0, 0), leg_l=(0, 0, 0))
alex.key(340, head=(10, 0, 4))
for p, l in zip(W2, W2_TOP):                                              # they start down the hill (far)
    walk(p, 302, 345, l, l + V((2.2, 0, 0)), yaw=90, period=16, amp=28, arms=False)
rav_walk(302, 345, RAV_TOP, RAV_TOP + V((2.2, 0, 0)))
shot(13, (6.6, 0.3, 1.95), (4.0, -1.2, 1.7), (6.45, 0.12, 1.93), (4.0, -1.2, 1.7), 26, 28)     # final: over her right shoulder, banner in frame

# ---------------- S14 (346-374) in the weaponsmith's house: banner goes INTO the chest, four ingots come out
snap(alex, 346, loc=V((12.5, 6.35, 0)), yaw=180)
alex.key(346, head=(14, 0, 0), arm_r=(-30, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))
snap(smith, 346, loc=V((10.85, 5.1, 0)), yaw=-130); hide(smith, 346, False); hide(smith, 374, True)   # the smith cowers in the corner
smith.key(346, head=(10, 0, 0))
alex.key(348, arm_l=(-60, 0, 0)); lid(WS_CHEST, 348, 0); lid(WS_CHEST, 352, 1)                    # opens the lid
alex.key(352, arm_l=(-20, 0, 0))
alex.key(353, arm_r=(-70, 0, 0), body=(14, 0, 0))                                                 # lowers the banner in
hide(banner, 354, True); hide(banner_drop, 0, True); hide(banner_drop, 354, False); hide(banner_drop, 361, True)
banner_drop.rotation_euler = (0, 0, 0)
okey(banner_drop, 354, loc=(12.72, 6.95, 0.55), rot=(0, 0, 0), scale=0.4)
okey(banner_drop, 357, loc=(12.6, 7.3, 0.05), rot=(-25, 0, 0), scale=0.34)
okey(banner_drop, 360, loc=(12.5, 7.45, -0.6), rot=(-35, 0, 0), scale=0.2)          # slides down into the open chest
INGOT = item_obj("Ingot", "item/iron_ingot.png", px_size=0.022)
hand_item(alex, "arm_r", INGOT, 362, None, loc=(0, -2.2, -10.5), rot=(0, 0, 30))
alex.key(362, arm_r=(-62, 0, 0), body=(10, 0, 0)); alex.key(366, arm_r=(-14, 0, 8), body=(0, 0, 0))
alex.key(366, arm_l=(-55, 0, 0)); lid(WS_CHEST, 366, 1); lid(WS_CHEST, 370, 0); alex.key(371, arm_l=(0, 0, 0))
shot(14, (13.7, 4.3, 1.75), (12.2, 7.1, 0.8), (13.7, 4.32, 1.75), (12.2, 7.1, 0.8), 16)

# ---------------- S15 (374-432) side two-shot: one ingot per beat; cracks high->medium->low->none, the 4th tops him up
G0_REP = g(3.4, -0.6)
snap(g0, 374, loc=G0_REP, yaw=60)
g0.key(374, body=(14, 0, 0), head=(26, 0, 0), arm_r=(4, 0, -3), arm_l=(4, 0, 3))
snap(alex, 374, loc=g(4.75, -0.6), yaw=-60)
alex.key(374, head=(-4, 0, 0), arm_r=(-30, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))
STAGES = ["medium", "low", None, None]
POSTURE = [(10, 18), (6, 10), (2, 4), (-4, -8)]
for i, f in enumerate((374, 389, 403, 418)):
    alex.key(f - 4, arm_r=(-30, 0, 0)); alex.key(f, arm_r=(-82, 0, 0), body=(6, 0, 0)); alex.key(f + 6, arm_r=(-30, 0, 0), body=(0, 0, 0))
    G0.crack(STAGES[i], f)
    b_, h_ = POSTURE[i]
    g0.key(f + 2, body=(b_ + 3, 0, 0), head=(h_, 0, 0)); g0.key(f + 8, body=(b_, 0, 0), head=(h_, 0, 0))
    burst(f, V((G0_REP.x + 0.45, -0.6, 1.55)), 6, "block/iron_block.png", spread=0.5, up=1.2, size=0.06, life=12)
hide(INGOT, 419, True)                                                    # four ingots used up: her hand is empty
g0.key(426, body=(-5, 0, 0), head=(-10, 0, 0))                            # chest out, standing tall
root(g0, 418, loc=G0_REP); root(g0, 426, loc=G0_REP + V((0, 0, 0.04)))
shot(15, (4.05, -4.3, 1.6), (4.05, -0.5, 1.45), (4.05, -3.75, 1.6), (4.05, -0.5, 1.5), 22)

# ---------------- S16 (432-461) low-angle power close-up: whole again, he lifts his head and glares at the hill (left)
snap(g0, 432, loc=G0_REP, yaw=60)
snap(alex, 432, loc=g(5.1, -0.8), yaw=-60); rest(alex, 432)                 # final: clear of the turning golem
g0.key(432, body=(-5, 0, 0), head=(-10, 0, 0))
root(g0, 434, yaw=60); root(g0, 446, yaw=-90)
g0.key(446, head=(0, 0, 0), body=(0, 0, 0)); g0.key(452, head=(-6, 0, 0))
walk(g0, 448, 458, G0_REP, G0_REP + V((-0.3, 0, 0)), yaw=-90, period=20, amp=14, arms=False)
shot(16, (1.9, -2.95, 0.7), (3.3, -0.5, 2.3), (1.92, -2.92, 0.7), (3.3, -0.5, 2.3), 18)

# ---------------- S17 (461-490) Alex: the far wave... the empty ground beside the golem... an idea
snap(alex, 461, loc=g(4.75, -0.6), yaw=-90)
alex.key(461, head=(-4, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0), body=(0, 0, 0))
alex.key(470, head=(-4, 0, 0)); alex.key(476, head=(24, 0, 22))           # looks down at the open ground
alex.key(482, head=(24, 0, 22)); alex.key(486, head=(-6, 0, 0), body=(-4, 0, 0))   # snaps up: got it
face(461, None); face(484, None); face(485, "smile"); face(489, "smile"); face(490, None)   # final: the idea smile
alex.key(489, head=(-10, 0, 0))
shot(17, (3.3, -1.75, 1.55), (4.75, -0.6, 1.62), (3.3, -1.75, 1.55), (4.75, -0.6, 1.62), 28)     # final: her face (and the smile) in view

# ---------------- S18 (490-518) at the village edge she sets down her ender chest on the beat and takes the materials
snap(alex, 490, loc=g(2.5, -1.6), yaw=0)
alex.key(490, head=(20, 0, 0), arm_r=(-55, 0, 0), arm_l=(0, 0, 0), body=(6, 0, 0))
hide(ENDER, 490, False)
alex.key(494, arm_r=(-30, 0, 0)); alex.key(496, arm_l=(-50, 0, 0)); lid(ENDER, 496, 0); lid(ENDER, 500, 1)
for f in range(498, 518, 3):
    burst(f, EC_POS + V((0, 0, 0.7)), 3, "block/purple_wool.png", spread=0.5, up=0.9, size=0.05, life=16, emission=3.0, gravity=-0.3)
alex.key(502, arm_r=(-60, 0, 0), body=(10, 0, 0)); alex.key(506, arm_r=(-40, 0, 0), body=(6, 0, 0))
alex.key(509, arm_r=(-60, 0, 0), body=(10, 0, 0)); alex.key(513, arm_r=(-40, 0, 0), body=(4, 0, 0))
lid(ENDER, 512, 1); lid(ENDER, 516, 0)
shot(18, (4.4, -3.3, 1.25), (2.4, -2.0, 0.8), (4.36, -3.27, 1.25), (2.4, -2.0, 0.8), 20)      # final: from the side, her hands reach into the open chest

# ---------------- S19 (518-576) golem A: four iron blocks on the beats in a T (wave 2 far behind, approaching)
TA = V((1.0, 0.6, 0.0)); TB = V((1.0, 3.2, 0.0))
def t_blocks(T, tag):
    return [block(f"Iron{tag}{i}", IRON, T + V(o)) for i, o in enumerate([(0, 0, 0), (0, 0, 1), (0, -1, 1), (0, 1, 1)])]
IA = t_blocks(TA, "A"); IB = t_blocks(TB, "B")
for ob in IA + IB:
    hide(ob, 0, True)
HAND_BLOCK = cube("HandIron", (0.24, 0.24, 0.24), "block/iron_block.png", (0, 0, 0))
HAND_PUMP = block("HandPumpkin", PUMPKIN, (0, 0, 0), size=0.26)
hand_item(alex, "arm_r", HAND_BLOCK, 518, 563, loc=(-1, -3, -13))
hand_item(alex, "arm_r", HAND_PUMP, 570, 577, loc=(-1, -3, -13))
alex.key(575, arm_r=(-80, 0, 0))
alex.key(568, arm_r=(-80, 0, 0))
def place(f, ob):
    alex.key(f - 4, arm_r=(-20, 0, 0)); alex.key(f, arm_r=(-95, 0, 0)); alex.key(f + 5, arm_r=(-25, 0, 0))
    hide(ob, f, False)
    burst(f, ob.location + V((0, 0, 0.5)), 5, "block/iron_block.png", spread=0.6, up=1.0, size=0.05, life=10)
ALEX_TA = g(1.0, -2.05)                                                   # final: a full step back from the T (her head never enters the blocks)
snap(alex, 518, loc=ALEX_TA, yaw=180)
rest(alex, 518, head=(10, 0, 0))
for f, ob in zip((518, 533, 547, 562), IA):
    place(f, ob)
snap(g0, 518, loc=g(3.9, -3.7), yaw=-90)                                 # final: was standing inside the ender chest
rest(g0, 518)
for p, l in zip(W2, W2_TOP):                                             # wave 2 marching down the hill, far left
    snap(p, 518, loc=l + V((4.5, 0, 0)), yaw=90)
    walk(p, 518, 575, l + V((4.5, 0, 0)), l + V((7.0, 0, 0)), yaw=90, period=16, amp=28, arms=False)
snap(rav, 518, loc=RAV_TOP + V((4.5, 0, 0)), yaw=90); rav_walk(518, 575, RAV_TOP + V((4.5, 0, 0)), RAV_TOP + V((7.0, 0, 0)))
shot(19, (6.4, -2.3, 1.75), (-2.0, 0.6, 1.35), (6.35, -2.28, 1.75), (-2.0, 0.6, 1.35), 24)

# ---------------- S20 (576-605) pumpkin on top, shears carve it -> seeds pop, iron bursts, golem A stands up
def build_golem(T, gobj, tag, f_pump, f_shear, iron_list, face_yaw, alex_loc):
    pump = block(f"Pump{tag}", PUMPKIN, T + V((0, 0, 2)), yaw=face_yaw)
    carv = block(f"Carved{tag}", CARVED, T + V((0, 0, 2)), yaw=face_yaw)
    hide(pump, 0, True); hide(carv, 0, True)
    alex.key(f_pump - 4, arm_r=(-80, 0, 0)); alex.key(f_pump, arm_r=(-135, 0, 0)); alex.key(f_pump + 5, arm_r=(-40, 0, 0))
    hide(pump, f_pump, False)
    shears = item_obj(f"Shears{tag}", "item/shears.png", px_size=0.026)
    hand_item(alex, "arm_r", shears, f_pump + 6, None, loc=(0, -2.0, -11), rot=(0, 0, 45))
    alex.key(f_shear - 5, arm_r=(-110, 0, 0)); alex.key(f_shear, arm_r=(-140, 0, 0)); alex.key(f_shear + 4, arm_r=(-110, 0, 0))
    hide(pump, f_shear, True); hide(carv, f_shear, False)
    seeds(f_shear, T + V((0, 0, 2.6)))
    fs = f_shear + 3
    for ob in iron_list + [carv]:
        hide(ob, fs, True)
    iron_burst(fs, T + V((0, 0, 0.9)))
    snap(gobj.rig, fs, loc=g(T.x, T.y), yaw=face_yaw); hide(gobj.rig, fs, False)
    gobj.rig.key(fs, body=(26, 0, 0), head=(-10, 0, 0), arm_r=(-20, 0, 0), arm_l=(-20, 0, 0))
    gobj.rig.key(fs + 10, body=(0, 0, 0), head=(0, 0, 0), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    return shears
FACE_A = 18                                                               # final: the new golem faces the camera
snap(alex, 576, loc=ALEX_TA, yaw=180)
rest(alex, 576, head=(-35, 0, 0))
SHEARS_A = build_golem(TA, GA, "A", 576, 590, IA, FACE_A, None)
hide(SHEARS_A, 600, True)
alex.key(598, arm_r=(-30, 0, 0), head=(-30, 0, 0)); alex.key(604, head=(-38, 0, 0))
shot(20, (2.35, -3.5, 1.0), (0.0, 0.4, 1.9), (2.33, -3.46, 1.0), (0.0, 0.4, 1.9), 20)          # final: Alex left, T + pumpkin right

# ---------------- S21 (605-634) golem B, faster: four blocks on the eighth-notes
snap(ga, 605, loc=g(2.6, -0.9), yaw=-90); rest(ga, 605)                   # final: golem A stands guard, out of these frames
ALEX_TB = g(-0.9, 1.9)                                                    # final: south-west of T number two, a full step from every block
YAW_TB = yaw_to(ALEX_TB, TB)
snap(alex, 605, loc=ALEX_TB, yaw=YAW_TB)
rest(alex, 605, head=(10, 0, 0))
hand_item(alex, "arm_r", cube("HandIron2", (0.24, 0.24, 0.24), "block/iron_block.png", (0, 0, 0)), 605, 627, loc=(-1, -3, -13))
for f, ob in zip((605, 612, 619, 626), IB):
    place(f, ob)
shot(21, (5.2, 1.4, 1.7), (-1.5, 3.0, 1.35), (5.15, 1.41, 1.7), (-1.5, 3.0, 1.35), 24)     # final: the T face-on, Alex beside it

# ---------------- S22 (634-662) pumpkin, shears -> golem B
HAND_PUMP2 = block("HandPumpkin2", PUMPKIN, (0, 0, 0), size=0.26)
hand_item(alex, "arm_r", HAND_PUMP2, 628, 634, loc=(-1, -3, -13))
snap(alex, 634, loc=ALEX_TB, yaw=YAW_TB)
rest(alex, 634, head=(-35, 0, 0))
SHEARS_B = build_golem(TB, GB, "B", 634, 648, IB, 43, None)
alex.key(656, arm_r=(-30, 0, 0), head=(-30, 0, 0))
shot(22, (3.4, 0.6, 1.0), (0.0, 2.8, 2.0), (3.37, 0.62, 1.0), (0.0, 2.8, 2.0), 20)            # final: Alex visibly carves (she was hidden behind the T)

# ---------------- S23 (662-691) three golems turn their heads left as one; in the song's gap she swaps shears for a sword
FORM = {"g0": g(0.9, -1.68), "ga": g(0.9, 0.78), "gb": g(0.9, 2.6), "alex": g(0.2, -0.5)}   # final: no golem arm inside Alex
for gr, k in ((g0, "g0"), (ga, "ga"), (gb, "gb")):
    snap(gr, 662, loc=FORM[k], yaw=-25)
    rest(gr, 662)
    gr.key(668, head=(0, 0, 0)); gr.key(674, head=(0, 0, 0))
    root(gr, 668, yaw=-25); root(gr, 676, yaw=-90)
snap(alex, 662, loc=FORM["alex"], yaw=-60)
rest(alex, 662, arm_r=(-30, 0, 0))
root(alex, 668, yaw=-60); root(alex, 676, yaw=-90)
hide(SHEARS_B, 677, True)
SWORD = item_obj("Sword", "item/iron_sword.png", px_size=0.03, grip=(3, 12))
hand_item(alex, "arm_r", SWORD, 677, 1019, loc=(0, -1.5, -10.5), rot=(-90, 0, -45))   # final: put away (off-frame) before it meets her leg
alex.key(674, arm_r=(-24, 0, 6)); alex.key(677, arm_r=(-50, 0, 0)); alex.key(682, arm_r=(-34, 0, 0))
shot(23, (-2.0, -3.6, 1.1), (0.6, 0.5, 1.7), (-1.98, -3.58, 1.1), (0.6, 0.5, 1.7), 20)

# ---------------- S24 (691-720) extreme close on her eyes, low angle, push-in: resolve
snap(alex, 691, loc=FORM["alex"], yaw=-90)
alex.key(691, head=(-4, 0, 0), arm_r=(-34, 0, 0)); alex.key(712, arm_r=(-40, 0, 0)); alex.key(719, head=(-6, 0, 0))
shot(24, (-1.03, -0.96, 1.62), (FORM["alex"].x, FORM["alex"].y, 1.75), (-0.85, -0.88, 1.63), (FORM["alex"].x, FORM["alex"].y, 1.75), 35, 37)

# ---------------- S25 (720-763) THE DROP: heroic ground-level wide; all step forward on the beat, 4-frame stomp shake
for gr, k in ((g0, "g0"), (ga, "ga"), (gb, "gb")):
    snap(gr, 720, loc=FORM[k], yaw=-90)
    walk(gr, 720, 734, FORM[k], FORM[k] + V((-0.7, 0, 0)), yaw=-90, period=28, amp=24, bob=0.0, ramp=False, arms=False)
    rest(gr, 736)
snap(alex, 720, loc=FORM["alex"], yaw=-90)
walk(alex, 720, 732, FORM["alex"], FORM["alex"] + V((-0.5, 0, 0)), yaw=-90, period=24, amp=24, arms=False)
alex.key(720, arm_r=(-40, 0, 0)); alex.key(740, arm_r=(-40, 0, 0))
shake(720, 4, 0.08); shake(734, 3, 0.04)
for p, l in zip(W2, W2_TOP):
    snap(p, 720, loc=l + V((9.5, 0, 0)), yaw=90)
snap(rav, 720, loc=RAV_TOP + V((9.5, 0, 0)), yaw=90)
shot(25, (-2.5, -2.1, 0.25), (0.4, 0.4, 1.6), (-2.47, -2.07, 0.25), (0.4, 0.4, 1.6), 16)

# ---------------- S26 (763-778) wave 2 charges in from the left
F2 = {g0.name: FORM["g0"] + V((-0.7, 0, 0)), ga.name: FORM["ga"] + V((-0.7, 0, 0)), gb.name: FORM["gb"] + V((-0.7, 0, 0))}
CH = [(-8.0, -2.4), (-8.6, 1.3), (-7.4, 2.0), (-9.4, 4.0), (-9.6, -2.0), (-9.0, 2.9), (-10.6, 1.9)]   # final: nobody in the ravager's lane
for p, (x, y) in zip(W2, CH):
    snap(p, 763, loc=g(x, y), yaw=90); aim(p, 763)
    walk(p, 763, 777, g(x, y), g(x + 2.6, y), yaw=90, period=8, amp=40, arms=False)
for p_, f_ in ((P5, 792), (P6, 806), (P7, 893), (P8, 907), (P9, 907), (P10, 907)):
    hide(p_, 778, True); hide(p_, f_, False)
snap(rav, 763, loc=g(-10.5, -0.3), yaw=90)
rav_walk(763, 777, g(-10.5, -0.3), g(-7.4, -0.3), period=8, amp=34)
roar(763, n=10)
hide(rav, 778, True); hide(rav, 835, False)                                # final: off stage until its charge (no idle body in the fallen raiders)
shot(26, (-7.8, -5.6, 0.75), (-8.6, 0.0, 1.35), (-7.7, -5.55, 0.75), (-8.2, 0.0, 1.35), 22)

# ---------------- S27 (778-792) new golem A flings a pillager (whip pan up)
for gr in (g0, ga, gb):
    snap(gr, 778, loc=F2[gr.name], yaw=-90); rest(gr, 778)
P4_AT = F2[ga.name] + V((-1.75, 0, 0))                                  # final: centred between the golem's arms
snap(alex, 778, loc=g(0.95, -0.6), yaw=-90); rest(alex, 778, arm_r=(-40, 0, 0))
snap(P4, 778, loc=P4_AT, yaw=90); aim(P4, 778)
golem_swing(ga, 782)
fling(P4, 782, P4_AT, g(-4.0, 0.2), 4.4, dur=22, hurt=P4.hurt); die(P4, 804, roll=None)
ck(778, (-2.4, -2.6, 1.1), (-0.3, 0.5, 1.8), 22)
ck(783, (-2.4, -2.6, 1.1), (-0.4, 0.5, 2.0), 22, "BEZIER")
ck(788, (-2.4, -2.6, 1.3), (-1.6, 0.5, 5.3), 22, "BEZIER")
ck(791, (-2.4, -2.6, 1.3), (-1.9, 0.5, 5.7), 22)

# ---------------- S28 (792-806) two golems hit the same pillager at once -> it flies far higher
P5_AT = g(-0.75, 1.9)
GA28, GB28 = g(1.2, 1.9), g(-2.7, 1.9)                                    # final: face to face across it, arm tips 0.15 apart
snap(ga, 792, loc=GA28, yaw=yaw_to(GA28, P5_AT)); snap(gb, 792, loc=GB28, yaw=yaw_to(GB28, P5_AT))
rest(ga, 792); rest(gb, 792)
snap(P5, 792, loc=P5_AT, yaw=yaw_to(P5_AT, GA28)); aim(P5, 792)
golem_swing(ga, 796); golem_swing(gb, 796)
fling(P5, 796, P5_AT, g(-0.6, 4.6), 7.5, dur=26, hurt=P5.hurt); die(P5, 822, roll=None)
snap(g0, 792, loc=F2[g0.name], yaw=-90)
G0_29 = g(0.75, -1.8)                                                     # final: the old golem stands clear of Alex's sweep
snap(alex, 792, loc=g(0.95, -0.6), yaw=-90)
shot(28, (-3.6, -3.1, 1.3), (-0.8, 1.9, 2.3), (-3.6, -3.1, 1.4), (-0.8, 2.3, 4.4), 20)

# ---------------- S29 (806-835) Alex's sweep attack: sweep arc, red flash, poof (3-frame shake)
AX = FORM["alex"] + V((-0.5, 0, 0))
snap(alex, 806, loc=AX, yaw=-90)
rest(alex, 806, arm_r=(-40, 0, 0))
P6_AT = AX + V((-1.6, 0.1, 0))
snap(P6, 806, loc=P6_AT, yaw=90); aim(P6, 806)
snap(g0, 806, loc=G0_29, yaw=-90); rest(g0, 806)
alex.key(812, arm_r=(-115, 0, -50), body=(-4, 0, -14))                     # wind-up (out to her right)
alex.key(816, arm_r=(-88, 0, 30), body=(6, 0, 18))                          # sweep across, in front of her
alex.key(824, arm_r=(-40, 0, 0), body=(0, 0, 0))
sweep_fx(816, AX + V((-0.75, 0, 1.05)), -90)
shake(816, 3, 0.04)
flash(P6.hurt, 816)
root(P6, 816, loc=P6_AT); root(P6, 820, loc=P6_AT + V((-0.6, 0, 0.25))); root(P6, 823, loc=P6_AT + V((-0.8, 0, 0)))
die(P6, 823, roll=-90)
shot(29, (-0.9, -3.1, 1.2), (-0.8, -0.4, 1.25), (-0.9, -3.07, 1.2), (-0.8, -0.4, 1.25), 22)

# ---------------- S30 (835-850) the ravager thunders in from the left, straight at Alex
snap(rav, 835, loc=g(-9.5, -0.45), yaw=90)
rav_walk(835, 849, g(-9.5, -0.45), g(-3.4, -0.45), period=8, amp=36)
rav.key(835, head=(14, 0, 0))                                               # head down, horns forward
snap(alex, 835, loc=AX, yaw=-90); rest(alex, 835, arm_r=(-40, 0, 0))
snap(g0, 835, loc=G0_29, yaw=-90)
RIM30 = mc.point_light((-5.4, -2.6, 3.8), energy=0, color=(0.75, 0.82, 1.0), name="RavFill", size=1.5)   # final: moonlit fill on the ravager
for f_, e_ in [(0, 0), (834, 0), (835, 420), (849, 420), (850, 0)]:
    RIM30.data.energy = e_; RIM30.data.keyframe_insert("energy", frame=f_)
shot(30, (-4.8, -5.0, 0.5), (-7.0, -0.4, 1.3), (-4.9, -4.95, 0.5), (-4.4, -0.4, 1.3), 22)

# ---------------- S31 (850-864) the old golem leaps between them; the head-butt lands but he does not move an inch
GBLOCK = AX + V((-1.25, 0, 0))
snap(g0, 850, loc=GBLOCK + V((0.35, -0.9, 0)), yaw=-90)
root(g0, 853, loc=GBLOCK + V((0, 0, 0.25))); root(g0, 856, loc=GBLOCK)
g0.key(850, arm_r=(-20, 0, -8), arm_l=(-20, 0, 8)); g0.key(856, arm_r=(14, 0, -10), arm_l=(14, 0, 10), body=(6, 0, 0))   # final: braces, arms back (no arms through the ravager's head)
RAV_GAP = 2.75                                                            # nose (1.84 ahead of its root) just touches his chest
snap(rav, 850, loc=GBLOCK + V((-3.3, 0, 0)), yaw=90)
root(rav, 856, loc=GBLOCK + V((-RAV_GAP, 0, 0)))
rav.key(853, head=(18, 0, 0), neck=(6, 0, 0)); rav.key(857, head=(-26, 0, 0), neck=(-16, 0, 0)); rav.key(863, head=(4, 0, 0), neck=(0, 0, 0))
root(rav, 860, loc=GBLOCK + V((-3.0, 0, 0)))
flash(G0.hurt, 857, hold=3); G0.crack("low", 857)
shake(857, 6, 0.09)
snap(alex, 850, loc=AX, yaw=-90)
shot(31, (-1.7, -4.7, 1.05), (-2.0, -0.4, 1.35), (-1.7, -4.68, 1.05), (-2.0, -0.4, 1.35), 20)

# ---------------- S32 (864-893) low close-up: he heaves the ravager into the air and throws it back (whip pan)
RAV_AT = GBLOCK + V((-RAV_GAP, 0, 0))
snap(g0, 864, loc=GBLOCK, yaw=-90); rest(g0, 864)
snap(rav, 864, loc=RAV_AT, yaw=90, pitch=0)
golem_swing(g0, 871)
RAV_LAND = g(-7.8, -0.45)
fling(rav, 871, RAV_AT, RAV_LAND, 3.8, dur=18, spin=-40, hurt=rav.hurt)
root(rav, 889, loc=RAV_LAND + V((0, 0, 0.7)), pitch=0, roll=80)
shake(889, 4, 0.05)
ck(864, (-0.4, -2.6, 0.55), (-1.6, -0.4, 1.7), 20)
ck(870, (-0.4, -2.6, 0.55), (-1.8, -0.4, 1.9), 20, "BEZIER")
ck(878, (-0.4, -2.6, 0.75), (-4.6, -0.4, 4.3), 20, "BEZIER")
ck(886, (-0.4, -2.6, 0.7), (-6.6, -0.4, 1.5), 20, "BEZIER")
ck(892, (-0.4, -2.6, 0.7), (-6.9, -0.4, 1.3), 20)

# ---------------- S33 (893-907) Alex jumps and lands a critical hit: crit stars, poof
snap(alex, 893, loc=AX, yaw=-110)
snap(g0, 893, loc=GBLOCK + V((-0.3, 0.3, 0)), yaw=-90); rest(g0, 893)       # final: a step clear of her overhead swing
P7_AT = AX + V((-0.7, -1.5, 0))
snap(P7, 893, loc=P7_AT, yaw=60); aim(P7, 893)
root(alex, 895, loc=AX); root(alex, 898, loc=AX + V((-0.2, -0.25, 0.65))); root(alex, 903, loc=AX + V((-0.3, -0.4, 0)))
alex.key(895, arm_r=(-40, 0, 0)); alex.key(898, arm_r=(-120, 0, -25)); alex.key(900, arm_r=(-60, 0, 0)); alex.key(906, arm_r=(-40, 0, 0))
crit_stars(900, P7_AT + V((0, 0, 1.3)))
shake(900, 3, 0.05)
die(P7, 900, roll=-90, poof_at=904, hide_at=905)
shot(33, (1.7, -3.0, 1.1), (-0.68, -1.18, 1.35), (1.68, -2.98, 1.1), (-0.68, -1.18, 1.35), 22)

# ---------------- S34 (907-922) three golems fling the last three pillagers at once: three bodies in the air
TRIO = [(g0, g(-1.55, -0.9), P8, -1.4), (ga, g(-1.55, 0.85), P9, 1.6), (gb, g(-1.55, 2.6), P10, 1.0)]   # final: spaced, bodies land clear of the ravager's lane
for gr, l, p, side in TRIO:
    snap(gr, 907, loc=l, yaw=-90); rest(gr, 907)
    pl = l + V((-1.75, 0.0, 0))
    snap(p, 907, loc=pl, yaw=90); aim(p, 907)
    golem_swing(gr, 914, splay=0)
    fling(p, 914, pl, pl + V((-2.2, side, 0)), 4.6 + random.random(), dur=24, hurt=p.hurt)
    die(p, 938, roll=None)
snap(alex, 907, loc=g(0.15, -1.8), yaw=-90); rest(alex, 907, arm_r=(-40, 0, 0))
snap(rav, 907, loc=RAV_LAND + V((0, 0, 0.7)), yaw=90, pitch=0, roll=80)
shot(34, (0.6, -5.6, 1.4), (-1.6, 0.9, 2.6), (0.6, -5.58, 1.4), (-1.6, 0.9, 2.8), 20)

# ---------------- S35 (922-950) the ravager gets up and charges again; three golems strike together -> flung, falls, big poof
snap(rav, 922, loc=RAV_LAND + V((0, 0, 0.7)), yaw=90, pitch=0, roll=80)
root(rav, 926, loc=RAV_LAND, roll=0)
roar(924, n=4)
TRI = {g0.name: g(-1.0, -1.15), ga.name: g(-1.0, 0.7), gb.name: g(-1.0, 2.75)}     # final: a wall of three
RAV_HIT = g(-1.0 - 0.375 - 0.15 - 2.05, 0.7)                                       # horn tips stop at golem A's chest
rav_walk(928, 931, RAV_LAND, g(-5.6, 0.7), period=8, amp=36)
rav_walk(931, 935, g(-5.6, 0.7), RAV_HIT, period=8, amp=36)              # final: square on to golem A (head centred between his arms)
snap(alex, 922, loc=g(1.0, -0.6), yaw=-90); rest(alex, 922, arm_r=(-40, 0, 0))
for gr in (g0, ga, gb):
    snap(gr, 922, loc=TRI[gr.name], yaw=-90); rest(gr, 922)
    golem_swing(gr, 936, splay=6 if gr is ga else 0)
RAV_FALL = g(-6.4, 0.9)
fling(rav, 936, RAV_HIT, RAV_FALL, 3.4, dur=8, spin=-30, hurt=rav.hurt, land_dz=0.0)
root(rav, 944, loc=RAV_FALL, pitch=0, roll=0); root(rav, 948, loc=RAV_FALL + V((0, 0, 0.7)), roll=-90)
die(rav, 944, roll=None, big=True, poof_at=951)                             # v2: the big poof lands in shot 36 on beat 66
burst(951, (RAV_FALL.x, RAV_FALL.y, RAV_FALL.z + 0.6), 40, "block/white_wool.png", spread=2.2, up=2.2, size=0.36, life=30, gravity=-0.5, emission=0.4)
burst(952, (RAV_FALL.x, RAV_FALL.y, RAV_FALL.z + 1.0), 24, "block/light_gray_wool.png", spread=1.6, up=2.8, size=0.30, life=28, gravity=-0.4, emission=0.2)
shake(944, 6, 0.08)
ck(922, (-3.0, -4.7, 1.0), (-5.6, 0.6, 1.2), 20)
ck(928, (-3.0, -4.7, 1.0), (-5.0, 0.7, 1.2), 20, "BEZIER")
ck(934, (-2.6, -4.6, 1.05), (-2.0, 0.8, 1.6), 20, "BEZIER")
ck(940, (-2.6, -4.6, 1.05), (-5.2, 0.9, 1.6), 20, "BEZIER")
ck(949, (-2.6, -4.6, 1.05), (-5.8, 0.9, 1.0), 20)
for p in W2:
    hide(p, 950, True)

# ---------------- S36 (950-979) the smoke clears: Alex and three golems hold the square; first light on the horizon
ENDP = {"alex": g(-0.3, -0.4), "g0": g(-1.7, 0.3), "ga": g(1.0, 0.5), "gb": g(2.3, 1.3)}
# final: (v2 bug) a double snap at 950 overwrote the 949 hold key, so Alex and all golems slid through each other during S35
AFTER = dict(ENDP)   # v2: heroes stay at the square (behind this camera), facing the field
for gr, k in ((g0, "g0"), (ga, "ga"), (gb, "gb"), (alex, "alex")):
    snap(gr, 950, loc=AFTER[k], yaw=yaw_to(AFTER[k], RAV_FALL)); rest(gr, 950, **({"arm_r": (-40, 0, 0)} if k == "alex" else {}))
for i in range(10):                                                          # last wisps where the raiders fell, gone by 976
    o = sprite("Smoke", f"particle/big_smoke_{i % 12}.png", 0.6 + random.random() * 0.4, tint=(0.8, 0.8, 0.82), emission=0.25)
    s0 = V((random.uniform(-9.0, -3.5), random.uniform(-1.5, 2.5), random.uniform(0.3, 1.2)))
    sprite_path(o, [(949, s0, 0.0), (950, s0, 1.0), (962, s0 + V((0.3, 0.2, 0.8)), 0.6), (972, s0 + V((0.5, 0.3, 1.3)), 0.0)])
# v2 aftermath wide (high, from behind the heroes): the ravager's big poof on beat 66, then an empty field at dawn
shot(36, (-3.0, -1.8, 1.5), (-6.4, 0.9, 1.1), (-3.1, -1.7, 1.5), (-6.4, 0.9, 1.3), 22)

# ---------------- S37 (979-1022) close-up push-in: a deep breath, the sword lowers, Hero of the Village swirls green
snap(alex, 979, loc=ENDP["alex"], yaw=-40)
for gr, k in ((g0, "g0"), (ga, "ga"), (gb, "gb")):
    snap(gr, 979, loc=ENDP[k], yaw=-40); rest(gr, 979)                     # v2: back to the shot-37 layout
alex.key(979, arm_r=(-40, 0, 0), head=(-4, 0, 0), body=(0, 0, 0))
alex.key(990, body=(-5, 0, 0), head=(-10, 0, 0)); alex.key(1002, body=(2, 0, 0), head=(4, 0, 0))   # breath in... out
alex.key(1006, arm_r=(-40, 0, 0)); alex.key(1016, arm_r=(-40, 0, 6))
shot(37, (-1.25, -1.55, 1.6), (-0.3, -0.4, 1.68), (-1.0, -1.25, 1.62), (-0.3, -0.4, 1.68), 28, 30)
HERO_GREEN = (0.27, 1.0, 0.27)
def green_swirl(f0, f1, n):
    for i in range(n):
        o = sprite("Hero", f"particle/effect_{i % 8}.png", 0.11, tint=HERO_GREEN, emission=4.0)
        ph = random.random() * 6.28; t0 = f0 + int(random.random() * 20)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=t0 - 1)
        FOLLOW.append((t0, f1, (lambda o, ph, t0: lambda f: (o, ph, t0, f))(o, ph, t0)))
green_swirl(979, 1200, 18)

# ---------------- S38 (1022-1066) morning: doors open, villagers come out; the old golem offers its poppy to the baby;
#                  (Java) the baby does not take it, looks at it, then turns its head to Alex
for d in ("H3", "WS", "H5", "H6"):
    door_state(d, 1021, False); door_state(d, 1026, True)
BABY_OUT = g(5.74, 2.24)                                                  # final: in front of the golem's offering hand, not inside it
snap(baby, 1022, loc=g(5.5, 5.4), yaw=0); hide(baby, 1022, False)
walk(baby, 1026, 1037, g(5.5, 5.4), BABY_OUT, period=6, amp=40)
root(baby, 1038, yaw=yaw_to(BABY_OUT, g(3.55, 2.55)))                   # faces the golem
snap(farmer, 1022, loc=g(5.5, 6.6), yaw=0); hide(farmer, 1029, False)
walk_path(farmer, 1030, 1052, [g(5.5, 6.6), g(5.5, 3.6), g(6.6, 2.6)], period=16, amp=26, arms=False)
root(farmer, 1054, yaw=-60)
snap(smith, 1022, loc=g(11.5, 4.4), yaw=0); hide(smith, 1027, False)
walk_path(smith, 1027, 1060, [g(11.5, 4.4), g(11.5, 2.4), g(9.3, 1.0)], period=16, amp=26, arms=False)
G0_MORN = g(3.55, 2.55)
snap(g0, 1022, loc=G0_MORN, yaw=100); rest(g0, 1022)
POPPY_G = cross_sprite("block/poppy.png", 12, "PoppyGolem")
hand_item(g0, "arm_r", POPPY_G, 1041, None, loc=(0, -2, -29.5), rot=(90, 0, 0))
hide(POPPY_G, 0, True)
g0.key(1032, body=(0, 0, 0), head=(0, 0, 0), arm_r=(0, 0, 0))
g0.key(1042, body=(22, 0, 0), head=(20, 0, 0), arm_r=(-45, 0, 0))          # leans down, holds out the flower
g0.key(1066, body=(22, 0, 0), head=(20, 0, 0), arm_r=(-45, 0, 0))
baby.key(1040, head=(0, 0, 0)); baby.key(1046, head=(-14, 0, 0))            # looks up at the poppy
baby.key(1054, head=(-14, 0, 0)); baby.key(1060, head=(-4, 0, -28))         # ...and turns to Alex
ALEX_MORN = g(2.35, 0.75)
snap(alex, 1022, loc=ALEX_MORN, yaw=60); rest(alex, 1022)
snap(ga, 1022, loc=g(1.3, 3.5), yaw=40); rest(ga, 1022)
snap(gb, 1022, loc=g(1.9, 5.4), yaw=20); rest(gb, 1022)
shot(38, (6.0, -1.2, 0.65), (4.8, 2.3, 1.3), (6.0, -1.17, 0.65), (4.8, 2.3, 1.3), 22)

# ---------------- S39 (1066-1200) final, rock steady 4.5 s, mirroring shot 1: the baby toddles over and tosses its poppy
#                  gift to Alex; she picks it up and looks at the golem: both hold a poppy (banner -> flower)
snap(baby, 1066, loc=BABY_OUT, yaw=yaw_to(BABY_OUT, g(3.55, 2.55)))
baby.key(1066, head=(-4, 0, -28))
walk_path(baby, 1068, 1104, [BABY_OUT, g(5.95, 1.6), g(5.0, 1.0), g(3.4, 1.25)], period=8, amp=36)   # final: round the golem's hand, not through it
root(baby, 1106, yaw=yaw_to(g(3.4, 1.25), ALEX_MORN))
okey(baby["arms"], 1104, rot=(-43, 0, 0)); okey(baby["arms"], 1109, rot=(-100, 0, 0)); okey(baby["arms"], 1116, rot=(-43, 0, 0))
GIFT = cross_sprite("block/poppy.png", 12, "PoppyGift")
hide(GIFT, 0, True); hide(GIFT, 1110, False)
GA_ = g(3.1, 1.08, 0.55); GL_ = g(2.9, 1.0, 0.0)
for k in range(0, 9):
    t = k / 8
    p = GA_.lerp(GL_, t) + V((0, 0, 0.45 * 4 * t * (1 - t)))
    okey(GIFT, 1110 + k, loc=p, rot=(0, 0, 40 * t), scale=0.5)
okey(GIFT, 1122, loc=GL_, rot=(0, 0, 40), scale=0.5)
hide(GIFT, 1123, True)                                                       # picked up (entity.item.pickup)
POPPY_A = cross_sprite("block/poppy.png", 12, "PoppyAlex")
hand_item(alex, "arm_r", POPPY_A, 1123, None, loc=(0, -2, -11.5), rot=(90, 0, 0))
snap(alex, 1066, loc=ALEX_MORN, yaw=60); rest(alex, 1066)
alex.key(1090, head=(10, 0, 0)); alex.key(1112, head=(24, 0, 0))
alex.key(1118, body=(0, 0, 0), arm_r=(0, 0, 0)); alex.key(1123, body=(32, 0, 0), arm_r=(-70, 0, 0), head=(30, 0, 0))   # bends, picks it up
alex.key(1130, body=(0, 0, 0), arm_r=(-28, 0, 0), head=(4, 0, 0))                                                   # holds it where the banner was
root(alex, 1136, yaw=60); root(alex, 1146, yaw=20)
alex.key(1146, head=(-6, 0, -20)); alex.key(1199, head=(-6, 0, -20))
snap(g0, 1066, loc=G0_MORN, yaw=100)
g0.key(1066, body=(22, 0, 0), head=(20, 0, 0), arm_r=(-45, 0, 0))
g0.key(1080, body=(4, 0, 0), head=(6, 0, 0), arm_r=(-45, 0, 0))             # straightens, keeps his poppy up
root(g0, 1136, yaw=100); root(g0, 1148, yaw=60)                         # final: turns toward Alex, poppy arm clear of the baby
g0.key(1150, head=(4, 0, 0))
snap(ga, 1066, loc=g(1.3, 3.5), yaw=40); snap(gb, 1066, loc=g(1.9, 5.4), yaw=20)
snap(farmer, 1066, loc=g(6.6, 2.6), yaw=-60); snap(smith, 1066, loc=g(9.3, 1.0), yaw=-40)
shot(39, (4.8, -1.6, 1.1), (3.0, 1.9, 1.95), None, None, 20)

# ================================================================== per-frame followers (particles that ride a moving rig)
OMEN = []
for i in range(14):
    o = sprite("Omen", f"particle/effect_{i % 8}.png", 0.16, tint=(0.55, 0.12, 0.2), emission=1.2)
    OMEN.append((o, random.random() * 6.28, random.random() * 1.6))
mc.ease_all()
ALL_F = sorted(set(list(range(0, 44, 2)) + [f for (a, b, _) in FOLLOW for f in range(a, b + 1, 3)]))
for f in ALL_F:
    sc.frame_set(f)
    c = alex.root.matrix_world.translation
    if f <= 42:
        for o, ph, h in OMEN:
            a = ph + f * 0.16
            r = 0.55 + 0.1 * math.sin(f * 0.2 + ph)
            z = (h + f * 0.03) % 1.9 + 0.15
            s = 0.0 if f > 36 else 1.0
            o.location = c + V((math.cos(a) * r, math.sin(a) * r, z)); o.scale = (s,) * 3
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    for (a0, a1, fn) in FOLLOW:
        if a0 <= f <= a1:
            o, ph, t0, _ = fn(f)
            if f < t0:
                o.scale = (0, 0, 0)
            else:
                a = ph + f * 0.12
                z = 0.2 + ((f - t0) * 0.035 + ph) % 1.8
                o.location = c + V((math.cos(a) * 0.5, math.sin(a) * 0.5, z)); o.scale = (1, 1, 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
for o, _, _ in OMEN:
    o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=44)
sc.frame_set(0)

# billboards face the camera
for o in SPRITES:
    c_ = o.constraints.new("TRACK_TO"); c_.target = cam; c_.track_axis = "TRACK_NEGATIVE_Y"; c_.up_axis = "UP_Z"

# ================================================================== post: no drift across cuts, visibility, camera interpolation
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
                # final: hold the last in-shot value through c-1 (old: evaluate(prev) only for >6-frame gaps)
                adds.append((c - 1, fc.evaluate(prev[-1]) if nxt[0] - prev[-1] > 6 else fc.evaluate(c - 1)))
        for f, v in adds:
            k = fc.keyframe_points.insert(f, v, options={"FAST"})
        fc.update()
mc.ease_all()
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
        elif fc.data_path in ("location", "rotation_euler", "rotation_quaternion") and ob.name.startswith(("Arrow",)):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
# final: motion blur must never smear across a cut -> every key on the last frame of a shot holds (CONSTANT) until the cut
CUT_SET = set(CUTS[1:-1])
for a in bpy.data.actions:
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
# a hidden key at every cut for the sky so colours switch on the cut
for a in bpy.data.actions:
    if a.name.startswith(("Sky", "Sun", "SkyFill", "Shader", "World")) or "Sky" in a.name or "Sun" in a.name:
        for fc in a.fcurves:
            for k in fc.keyframe_points:
                if int(round(k.co.x)) + 1 in (101, 274, 950, 1022):
                    k.interpolation = "CONSTANT"

# ================================================================== clipping audit (PREVIEW=3): mesh-vs-mesh intersection per frame
def audit():
    from mathutils.bvhtree import BVHTree
    rigs = [alex, g0, ga, gb, baby, farmer, smith, libr, fisher, rav] + W1 + W2
    part_obs = {}
    groups = {}
    for r in rigs:
        groups[r.name] = [p[0] for p in r.parts.values()] + ATTACHED.get(r.name, [])
        for p_ in r.parts.values():
            part_obs[p_[0].name] = r.name
    items = {}
    ATTACH = {}
    in_groups = set(o.name for o in sum(groups.values(), []))
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name in in_groups:
            continue
        q = ob.parent
        while q is not None and q.name not in part_obs:
            q = q.parent
        if q is not None:
            items.setdefault(part_obs[q.name], []).append(ob); ATTACH[ob.name] = q.name
    static = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        nm = ob.name
        if nm.startswith(("IronA", "IronB", "PumpA", "PumpB", "CarvedA", "CarvedB", "Bell", "GSLeg", "GSPivot", "GSWheel", "TorchPost")):
            static.setdefault(nm.split(".")[0], []).append(ob)
        if nm.startswith(("EnderChest_", "WSChest_")):
            static.setdefault(nm.split("_")[0], []).append(ob)
        if nm.startswith("Door_"):
            static.setdefault(nm.split("_")[1] + "door", []).append(ob)
        if nm == "PoppyGift":
            static.setdefault("PoppyGift", []).append(ob)
    world = bpy.data.objects.get("World")
    def tree(ob, shrink):
        me = ob.data; mw = ob.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if shrink:
            c = sum(vs, V((0, 0, 0))) / max(1, len(vs))
            vs = [c + (v - c) * shrink for v in vs]
        return BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons]), vs
    def vis(ob):
        return not ob.hide_render
    wt = None
    if world:
        wt = tree(world, None)[0]
    hits = {}
    frames = range(START, END + 1, int(os.getenv("STEP") or 1))
    for f in frames:
        sc.frame_set(f)
        T = {}
        for gname, obs in list(groups.items()) + [(k + ":items", v) for k, v in items.items()] + list(static.items()):
            vv = [o for o in obs if vis(o) and len(o.data.polygons)]
            if not vv:
                continue
            shrink = 0.96 if (gname in groups or gname.endswith(":items")) else 0.999
            T[gname] = []
            for o in vv:
                t_, vs = tree(o, shrink)
                lo = V((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
                hi = V((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
                T[gname].append((o, t_, lo, hi))
        names = list(T)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                A_, B_ = names[i], names[j]
                if A_ in static and B_ in static:
                    continue
                own = A_.split(":")[0] == B_.split(":")[0]
                for (oa, ta, la, ha) in T[A_]:
                    for (ob_, tb, lb, hb) in T[B_]:
                        if own and (ATTACH.get(oa.name) == ob_.name or ATTACH.get(ob_.name) == oa.name):
                            continue
                        if own and not (A_.endswith(":items") or B_.endswith(":items")):
                            continue
                        if any(ha[q] < lb[q] or hb[q] < la[q] for q in range(3)):
                            continue
                        if ta.overlap(tb):
                            hits.setdefault((A_, B_), set()).add(f)
                            break
        if wt is not None:
            for gname in names:
                if gname in static:
                    continue
                for (o, t_, lo, hi) in T[gname]:
                    if o.name.endswith(("leg_r", "leg_l", "leg_rf", "leg_lf", "leg_rh", "leg_lh")):
                        continue                                   # feet stand on the ground
                    if t_.overlap(wt):
                        hits.setdefault((gname, "WORLD"), set()).add(f)
                        break
    def ranges(fs):
        fs = sorted(fs); out = []; a = b = fs[0]
        for x in fs[1:]:
            if x <= b + 2: b = x
            else: out.append((a, b)); a = b = x
        out.append((a, b))
        return ",".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)
    print("AUDIT_BEGIN", START, END)
    for (a_, b_), fs in sorted(hits.items(), key=lambda kv: min(kv[1])):
        print(f"AUDIT {a_} x {b_}: {ranges(fs)}")
    print("AUDIT_END")

# ================================================================== render
mc.setup_render(preview=False, samples=32)
sc.view_settings.exposure = 0.0
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_adaptive_sampling = True
if PREVIEW:
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
    sc.cycles.samples = 8
    sc.cycles.max_bounces = 2
sc.render.use_persistent_data = True
sc.render.use_motion_blur = MODE in ("0", "4", "5")                      # final: on (shutter opens at the frame, never over a cut)
sc.render.motion_blur_shutter = 0.2
try:
    sc.render.motion_blur_position = "START"
except Exception:
    pass
sc.render.filepath = os.path.abspath("frames/f_")
if MODE == "3":
    audit()
    sys.exit(0)
if MODE in ("2", "4"):
    # 2: animatic-res stills of golem_frames.json; 4: the same frames at full production quality (preview of the final)
    if MODE == "4":
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        sc.cycles.samples = 32; sc.cycles.max_bounces = 4
    want = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "golem_frames_hq.json" if MODE == "4" else "golem_frames.json")))
    for f in want:
        if START <= f <= END:
            sc.frame_set(f)
            sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
elif MODE == "0":
    # final: interleaved chunks (chunk k renders frames k, k+n, ...) so every runner gets the same mix of heavy/light shots
    size = END - START + 1
    n = max(1, TOTAL // size); k = START // size
    os.makedirs("frames", exist_ok=True)
    for f in range(k, TOTAL, n):
        sc.frame_set(f)
        sc.render.filepath = os.path.abspath(f"frames/f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    sc.frame_start, sc.frame_end = START, END
    sc.frame_step = int(os.getenv("STEP") or 1)
    bpy.ops.render.render(animation=True)
