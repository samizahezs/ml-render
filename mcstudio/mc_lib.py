"""Minecraft-accurate rigs, voxel terrain and helpers for Blender (bpy).
Units: 1 Minecraft pixel = 1/16 m, 1 block = 1 m. Characters face -Y (toward a camera placed at -Y).
Textures come from fetch_assets.py (official Mojang assets fetched at build time).
"""
import bpy, os, math
from mathutils import Vector, Euler

PX = 1 / 16
ASSETS = os.environ.get("MC_ASSETS", os.path.abspath("mc_assets"))
TEX = os.path.join(ASSETS, "textures")

# ---------------------------------------------------------------- materials
_mat_cache = {}

def _img(path):
    path = os.path.join(TEX, path)
    for im in bpy.data.images:
        if im.filepath == path:
            return im
    return bpy.data.images.load(path)

def srgb(c):
    """sRGB 0-1 tuple -> linear (Blender color sockets are linear)."""
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def material(layers, name=None, tint=None, alpha=False, emission=0.0, rough=0.9):
    """layers: list of texture paths (relative to textures/), composited bottom->top by alpha.
    tint: (r,g,b) multiplied onto the result (grass tops, leaves)."""
    key = (tuple(layers), tint, alpha, emission)
    if key in _mat_cache:
        return _mat_cache[key]
    m = bpy.data.materials.new(name or os.path.basename(layers[-1]))
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.2
    col = alp = None
    for lp in layers:
        t = N.new("ShaderNodeTexImage"); t.image = _img(lp); t.interpolation = "Closest"
        if col is None:
            col, alp = t.outputs["Color"], t.outputs["Alpha"]
        else:
            mx = N.new("ShaderNodeMixRGB"); mx.blend_type = "MIX"
            L.new(t.outputs["Alpha"], mx.inputs[0]); L.new(col, mx.inputs[1]); L.new(t.outputs["Color"], mx.inputs[2])
            mxa = N.new("ShaderNodeMath"); mxa.operation = "MAXIMUM"
            L.new(alp, mxa.inputs[0]); L.new(t.outputs["Alpha"], mxa.inputs[1])
            col, alp = mx.outputs[0], mxa.outputs[0]
    if tint:
        mt = N.new("ShaderNodeMixRGB"); mt.blend_type = "MULTIPLY"; mt.inputs[0].default_value = 1
        mt.inputs[2].default_value = (*srgb(tint), 1)
        L.new(col, mt.inputs[1]); col = mt.outputs[0]
    L.new(col, bsdf.inputs["Base Color"])
    if emission:
        L.new(col, bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emission
    if alpha:
        L.new(alp, bsdf.inputs["Alpha"])
        try:
            m.blend_method = "HASHED"; m.shadow_method = "HASHED"
        except Exception:
            pass
    _mat_cache[key] = m
    return m

# ---------------------------------------------------------------- box with Minecraft UV layout
def _box_mesh(name, x0, y0, z0, sx, sy, sz, u, v, w, h, d, tw, th, inflate=0.0, mirror=False):
    """Geometry in Blender px coords (x right, y back, z up). UV in Minecraft box layout.
    sx,sy,sz = geometric size; w,h,d = texture size (normally same as sx,sz,sy)."""
    i = inflate
    X0, X1 = (x0 - i) * PX, (x0 + sx + i) * PX
    Y0, Y1 = (y0 - i) * PX, (y0 + sy + i) * PX
    Z0, Z1 = (z0 - i) * PX, (z0 + sz + i) * PX
    def uv(px, py):
        return (px / tw, 1 - py / th)
    # rectangles in texture space: (u0,v0,u1,v1)
    R = {
        "top":    (u + d, v, u + d + w, v + d),
        "bottom": (u + d + w, v, u + d + 2 * w, v + d),
        "right":  (u, v + d, u + d, v + d + h),           # character's right side (-X)
        "front":  (u + d, v + d, u + d + w, v + d + h),   # -Y
        "left":   (u + d + w, v + d, u + 2 * d + w, v + d + h),  # +X
        "back":   (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h),  # +Y
    }
    if mirror:
        R["right"], R["left"] = R["left"], R["right"]
        for k in R:
            a, b, c, e = R[k]; R[k] = (c, b, a, e)
    # each face: 4 verts CCW seen from outside, paired with uv corners (u0/u1, v0/v1)
    F = {
        "front":  ([(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1), (X0, Y0, Z1)], ["bl", "br", "tr", "tl"]),
        "back":   ([(X1, Y1, Z0), (X0, Y1, Z0), (X0, Y1, Z1), (X1, Y1, Z1)], ["bl", "br", "tr", "tl"]),
        "right":  ([(X0, Y1, Z0), (X0, Y0, Z0), (X0, Y0, Z1), (X0, Y1, Z1)], ["bl", "br", "tr", "tl"]),
        "left":   ([(X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X1, Y0, Z1)], ["bl", "br", "tr", "tl"]),
        "top":    ([(X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1), (X0, Y1, Z1)], ["bl", "br", "tr", "tl"]),
        "bottom": ([(X0, Y1, Z0), (X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, Z0)], ["bl", "br", "tr", "tl"]),
    }
    verts, faces, uvs = [], [], []
    for k, (vs, corners) in F.items():
        u0, v0, u1, v1 = R[k]
        cmap = {"bl": uv(u0, v1), "br": uv(u1, v1), "tr": uv(u1, v0), "tl": uv(u0, v0)}
        if k == "bottom":
            cmap = {"bl": uv(u0, v0), "br": uv(u1, v0), "tr": uv(u1, v1), "tl": uv(u0, v1)}
        n = len(verts); verts += vs; faces.append([n, n + 1, n + 2, n + 3]); uvs += [cmap[c] for c in corners]
    return verts, faces, uvs

def _java_to_blender(jx, jy, jz, w, h, d):
    """Java entity model box (absolute, y down, ground at y=24, front -z) -> blender px box origin."""
    return jx, jz, 24 - (jy + h)

class Rig:
    """A character: root empty + one object per part, each part pivoting at its joint."""
    def __init__(self, name, parts, mat, tw, th, overlay_mat=None, scale=1.0, head_scale=1.0):
        self.name = name
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.parts = {}
        for pname, spec in parts.items():
            pv = spec["pivot"]  # java abs (x,y,z)
            pivot = Vector((pv[0], pv[2], 24 - pv[1])) * PX
            parent_name = spec.get("parent")
            V, Fc, U, M = [], [], [], []
            mats = []
            for bx in spec["boxes"]:
                jx, jy, jz, w, h, d = bx["box"]
                bx0, by0, bz0 = _java_to_blender(jx, jy, jz, w, h, d)
                sx, sy, sz = bx.get("size", (w, d, h))
                v_, f_, u_ = _box_mesh(f"{name}_{pname}", bx0 - pv[0], by0 - pv[2], bz0 - (24 - pv[1]),
                                       sx, sy, sz, bx["uv"][0], bx["uv"][1], w, h, d, tw, th,
                                       bx.get("inflate", 0), bx.get("mirror", False))
                bm_ = overlay_mat if bx.get("overlay") and overlay_mat else mat
                if bm_ not in mats: mats.append(bm_)
                n = len(V); V += v_; Fc += [[i + n for i in f] for f in f_]; U += u_; M += [mats.index(bm_)] * len(f_)
            me = bpy.data.meshes.new(f"{name}_{pname}")
            me.from_pydata(V, [], Fc); me.update()
            for m_ in mats: me.materials.append(m_)
            uvl = me.uv_layers.new(name="UV")
            for li in range(len(me.loops)): uvl.data[li].uv = U[li]
            for i, p in enumerate(me.polygons): p.material_index = M[i]
            ob = bpy.data.objects.new(f"{name}_{pname}", me)
            bpy.context.scene.collection.objects.link(ob)
            ob.rotation_mode = "XYZ"
            self.parts[pname] = (ob, pivot, parent_name)
        for pname, (ob, pivot, parent_name) in self.parts.items():
            if parent_name:
                pob, ppiv, _ = self.parts[parent_name]
                ob.parent = pob; ob.location = pivot - ppiv
            else:
                ob.parent = self.root; ob.location = pivot
            ob["rest_loc"] = tuple(ob.location)
        self.root.scale = (scale,) * 3
        if head_scale != 1.0 and "head" in self.parts:
            self.parts["head"][0].scale = (head_scale,) * 3

    def __getitem__(self, k):
        return self.parts[k][0]

    def key(self, frame, loc=None, rot=None, **parts):
        """rot in degrees around Z (yaw). parts: name=(rx,ry,rz) degrees."""
        if loc is not None:
            self.root.location = loc; self.root.keyframe_insert("location", frame=frame)
        if rot is not None:
            self.root.rotation_euler = (0, 0, math.radians(rot)); self.root.keyframe_insert("rotation_euler", frame=frame)
        for p, r in parts.items():
            ob = self[p]
            ob.rotation_euler = [math.radians(a) for a in r]
            ob.keyframe_insert("rotation_euler", frame=frame)

# ---------------------------------------------------------------- model definitions (Java coords, absolute)
def _player_parts(slim=False):
    aw = 3 if slim else 4
    P = {
        "body": {"pivot": (0, 12, 0), "boxes": [{"box": (-4, 0, -2, 8, 12, 4), "uv": (16, 16)},
                                                 {"box": (-4, 0, -2, 8, 12, 4), "uv": (16, 32), "inflate": 0.25, "overlay": True}]},
        "head": {"pivot": (0, 0, 0), "parent": "body", "boxes": [{"box": (-4, -8, -4, 8, 8, 8), "uv": (0, 0)},
                                                                 {"box": (-4, -8, -4, 8, 8, 8), "uv": (32, 0), "inflate": 0.5, "overlay": True}]},
        "arm_r": {"pivot": (-5, 2, 0), "parent": "body", "boxes": [{"box": (-4 - aw + 4 - 4 + (4 - aw) * 0, -2 + 2, -2, aw, 12, 4), "uv": (40, 16)},
                                                                   {"box": (-4 - aw + 4 - 4, 0, -2, aw, 12, 4), "uv": (40, 32), "inflate": 0.25, "overlay": True}]},
        "arm_l": {"pivot": (5, 2, 0), "parent": "body", "boxes": [{"box": (4, 0, -2, aw, 12, 4), "uv": (32, 48)},
                                                                  {"box": (4, 0, -2, aw, 12, 4), "uv": (48, 48), "inflate": 0.25, "overlay": True}]},
        "leg_r": {"pivot": (-1.9, 12, 0), "boxes": [{"box": (-4, 12, -2, 4, 12, 4), "uv": (0, 16)},
                                                   {"box": (-4, 12, -2, 4, 12, 4), "uv": (0, 32), "inflate": 0.25, "overlay": True}]},
        "leg_l": {"pivot": (1.9, 12, 0), "boxes": [{"box": (0, 12, -2, 4, 12, 4), "uv": (16, 48)},
                                                  {"box": (0, 12, -2, 4, 12, 4), "uv": (0, 48), "inflate": 0.25, "overlay": True}]},
    }
    P["arm_r"]["boxes"][0]["box"] = (-4 - aw, 0, -2, aw, 12, 4)
    P["arm_r"]["boxes"][1]["box"] = (-4 - aw, 0, -2, aw, 12, 4)
    return P

VILLAGER = {
    "body": {"pivot": (0, 12, 0), "boxes": [{"box": (-4, 0, -3, 8, 12, 6), "uv": (16, 20)},
                                             {"box": (-4, 0, -3, 8, 18, 6), "uv": (0, 38), "inflate": 0.5, "overlay": True}]},
    "head": {"pivot": (0, 0, 0), "parent": "body", "boxes": [{"box": (-4, -10, -4, 8, 10, 8), "uv": (0, 0)},
                                                             {"box": (-1, -3, -6, 2, 4, 2), "uv": (24, 0)}]},
    "arms": {"pivot": (0, 3, -1), "parent": "body", "boxes": [{"box": (-8, 1, -3, 4, 8, 4), "uv": (44, 22)},
                                                              {"box": (4, 1, -3, 4, 8, 4), "uv": (44, 22), "mirror": True},
                                                              {"box": (-4, 5, -3, 8, 4, 4), "uv": (40, 38)}]},
    "leg_r": {"pivot": (-2, 12, 0), "boxes": [{"box": (-4, 12, -2, 4, 12, 4), "uv": (0, 22)}]},
    "leg_l": {"pivot": (2, 12, 0), "boxes": [{"box": (0, 12, -2, 4, 12, 4), "uv": (0, 22), "mirror": True}]},
}

IRON_GOLEM = {
    "body": {"pivot": (0, -7, 0), "boxes": [{"box": (-9, -9, -6, 18, 12, 11), "uv": (0, 40)},
                                             {"box": (-4.5, 3, -3, 9, 5, 6), "uv": (0, 70), "inflate": 0.5}]},
    "head": {"pivot": (0, -7, -2), "parent": "body", "boxes": [{"box": (-4, -19, -7.5, 8, 10, 8), "uv": (0, 0)},
                                                               {"box": (-1, -12, -9.5, 2, 4, 2), "uv": (24, 0)}]},
    "arm_r": {"pivot": (-11, -7, 0), "parent": "body", "boxes": [{"box": (-13, -9.5, -3, 4, 30, 6), "uv": (60, 21)}]},
    "arm_l": {"pivot": (11, -7, 0), "parent": "body", "boxes": [{"box": (9, -9.5, -3, 4, 30, 6), "uv": (60, 58)}]},
    "leg_r": {"pivot": (-4, 11, 0), "boxes": [{"box": (-7.5, 8, -2.5, 6, 16, 5), "uv": (37, 0)}]},
    "leg_l": {"pivot": (5, 11, 0), "boxes": [{"box": (1.5, 8, -2.5, 6, 16, 5), "uv": (60, 0), "mirror": True}]},
}

WARDEN = {
    "body": {"pivot": (0, 3, 0), "boxes": [{"box": (-9, -10, -4, 18, 21, 11), "uv": (0, 0)}]},
    "head": {"pivot": (0, -10, 0), "parent": "body", "boxes": [{"box": (-8, -26, -5, 16, 16, 10), "uv": (0, 32)}]},
    "tendril_r": {"pivot": (-8, -22, 0), "parent": "head", "boxes": [{"box": (-24, -35, 0, 16, 16, 0), "uv": (52, 32), "size": (16, 0.01, 16)}]},
    "tendril_l": {"pivot": (8, -22, 0), "parent": "head", "boxes": [{"box": (8, -35, 0, 16, 16, 0), "uv": (58, 0), "size": (16, 0.01, 16)}]},
    "arm_r": {"pivot": (-13, -10, 1), "parent": "body", "boxes": [{"box": (-17, -10, -3, 8, 28, 8), "uv": (44, 50)}]},
    "arm_l": {"pivot": (13, -10, 1), "parent": "body", "boxes": [{"box": (9, -10, -3, 8, 28, 8), "uv": (0, 58)}]},
    "leg_r": {"pivot": (-5.9, 11, 0), "boxes": [{"box": (-8.9, 11, -3, 6, 13, 6), "uv": (76, 48)}]},
    "leg_l": {"pivot": (5.9, 11, 0), "boxes": [{"box": (2.9, 11, -3, 6, 13, 6), "uv": (76, 76)}]},
}

def steve(name="Steve", skin="entity/player/wide/steve.png"):
    m = material([skin], alpha=True)
    return Rig(name, _player_parts(), m, 64, 64, overlay_mat=m)

def alex(name="Alex", skin="entity/player/slim/alex.png"):
    m = material([skin], alpha=True)
    return Rig(name, _player_parts(slim=True), m, 64, 64, overlay_mat=m)

def villager(name="Villager", biome="plains", profession="farmer", baby=False):
    layers = ["entity/villager/villager.png", f"entity/villager/type/{biome}.png"]
    if profession and not baby:
        layers.append(f"entity/villager/profession/{profession}.png")
    m = material(layers, alpha=True)
    r = Rig(name, VILLAGER, m, 64, 64, overlay_mat=m, scale=0.5 if baby else 1.0, head_scale=1.5 if baby else 1.0)
    r["arms"].rotation_euler.x = math.radians(-43)
    return r

def iron_golem(name="IronGolem", crack=None, scale=1.0):
    layers = ["entity/iron_golem/iron_golem.png"] + ([f"entity/iron_golem/iron_golem_crackiness_{crack}.png"] if crack else [])
    m = material(layers, alpha=True)
    return Rig(name, IRON_GOLEM, m, 128, 128, scale=scale)

def warden(name="Warden"):
    m = material(["entity/warden/warden.png", "entity/warden/warden_bioluminescent_layer.png"], alpha=True)
    return Rig(name, WARDEN, m, 128, 128, overlay_mat=m)

# ---------------------------------------------------------------- voxel terrain (face-culled, one mesh)
GRASS_TINT = (0.57, 0.74, 0.35)
LEAF_TINT = (0.47, 0.67, 0.18)
BLOCKS = {
    "grass": {"top": ("block/grass_block_top.png", GRASS_TINT), "side": ("block/grass_block_side.png", None), "bottom": ("block/dirt.png", None)},
    "dirt": {"all": ("block/dirt.png", None)},
    "stone": {"all": ("block/stone.png", None)},
    "cobblestone": {"all": ("block/cobblestone.png", None)},
    "oak_log": {"top": ("block/oak_log_top.png", None), "side": ("block/oak_log.png", None), "bottom": ("block/oak_log_top.png", None)},
    "oak_leaves": {"all": ("block/oak_leaves.png", LEAF_TINT), "alpha": True},
    "oak_planks": {"all": ("block/oak_planks.png", None)},
    "deepslate": {"all": ("block/deepslate.png", None)},
    "sculk": {"all": ("block/sculk.png", None)},
    "dirt_path": {"top": ("block/dirt_path_top.png", None), "side": ("block/dirt_path_side.png", None), "bottom": ("block/dirt.png", None)},
}

def _face_tex(btype, face):
    b = BLOCKS[btype]
    return b.get(face) or b.get("side" if face not in ("top", "bottom") else face) or b["all"]

def voxels(blocks, name="World"):
    """blocks: dict {(x,y,z): type}. x right, y depth (away from camera), z up. 1 block = 1 m."""
    dirs = {"top": (0, 0, 1), "bottom": (0, 0, -1), "front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0)}
    quads = {
        "top": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], "bottom": [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)],
        "front": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], "back": [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)],
        "left": [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], "right": [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
    }
    solid = lambda p: p in blocks and not BLOCKS[blocks[p]].get("alpha")
    verts, faces, uvs, mats = [], [], [], []
    mat_index = {}
    mat_list = []
    for (x, y, z), bt in blocks.items():
        for f, (dx, dy, dz) in dirs.items():
            nb = (x + dx, y + dy, z + dz)
            if solid(nb) or (nb in blocks and blocks[nb] == bt):
                continue
            tex, tint = _face_tex(bt, f)
            key = (tex, tint)
            if key not in mat_index:
                mat_index[key] = len(mat_list)
                mat_list.append(material([tex], tint=tint, alpha=bool(BLOCKS[bt].get("alpha"))))
            n = len(verts)
            verts += [(x + a, y + b, z + c) for a, b, c in quads[f]]
            faces.append([n, n + 1, n + 2, n + 3]); mats.append(mat_index[key])
            uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    for m in mat_list:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UV")
    for li, loop in enumerate(me.loops):
        uvl.data[li].uv = uvs[li]
    for i, p in enumerate(me.polygons):
        p.material_index = mats[i]
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def tree(blocks, x, y, z, h=5):
    for i in range(h):
        blocks[(x, y, z + i)] = "oak_log"
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            for dz in range(h - 2, h + 1):
                if abs(dx) + abs(dy) < 4 and (dx, dy) != (0, 0) or dz == h:
                    blocks.setdefault((x + dx, y + dy, z + dz), "oak_leaves")
    blocks[(x, y, z + h + 1)] = "oak_leaves"

# ---------------------------------------------------------------- animation helpers
def walk_cycle(rig, f0, f1, period=16, amp=35, arms=True):
    """Classic Minecraft limb swing between frames f0..f1."""
    f = f0
    while f <= f1:
        ph = ((f - f0) % period) / period
        s = math.sin(ph * 2 * math.pi) * amp
        kw = {"leg_r": (s, 0, 0), "leg_l": (-s, 0, 0)}
        if arms and "arm_r" in rig.parts:
            kw.update({"arm_r": (-s * 0.8, 0, 0), "arm_l": (s * 0.8, 0, 0)})
        rig.key(f, **kw)
        f += period // 4

def ease_all(ease="AUTO_CLAMPED"):
    for a in bpy.data.actions:
        for fc in getattr(a, "fcurves", []):
            for k in fc.keyframe_points:
                k.handle_left_type = k.handle_right_type = ease

# ---------------------------------------------------------------- scene / render setup
def setup_render(preview=False, samples=48, fps=30):
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y = 1080, 1920
    r.resolution_percentage = 33 if preview else 100
    r.fps = fps
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 8 if preview else samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    # Standard keeps Minecraft's saturated palette; AgX/Filmic wash it out
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    r.image_settings.file_format = "PNG"
    r.filepath = os.path.abspath("frames/f_")

def sky(color=(0.47, 0.65, 1.0), strength=1.0):
    w = bpy.data.worlds.new("Sky"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*srgb(color), 1); bg.inputs[1].default_value = strength
    return w

def sun(rot=(50, 0, 30), energy=3.5, color=(1, 0.95, 0.85), name="Sun"):
    l = bpy.data.lights.new(name, "SUN"); l.energy = energy; l.color = srgb(color); l.angle = math.radians(3)
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o

def point_light(loc, energy=200, color=(1, 1, 1), name="Light", size=0.5):
    l = bpy.data.lights.new(name, "POINT"); l.energy = energy; l.color = color; l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o

def camera(name="Cam", lens=35):
    c = bpy.data.cameras.new(name); c.lens = lens
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o

def cam_key(cam, frame, loc, look_at, lens=None):
    cam.location = loc
    d = Vector(look_at) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=frame); cam.keyframe_insert("rotation_euler", frame=frame)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=frame)

def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene
