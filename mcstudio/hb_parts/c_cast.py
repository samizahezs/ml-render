
# ================================================================== cast
# Herobrine: Steve skin with white glowing eyes (emissive mask)
_steve = mc._img("entity/player/wide/steve.png")
W_, H_ = _steve.size
_px = list(_steve.pixels); _mask = [0.0] * len(_px)
for (x, y) in [(9, 12), (10, 12), (13, 12), (14, 12)]:
    i = ((H_ - 1 - y) * W_ + x) * 4
    _px[i:i + 4] = [1.0, 1.0, 1.0, 1.0]; _mask[i:i + 4] = [1.0, 1.0, 1.0, 1.0]
for name, data in [("herobrine.png", _px), ("herobrine_glow.png", _mask)]:
    im = bpy.data.images.new(name, W_, H_, alpha=True); im.pixels = data
    im.filepath_raw = os.path.join(mc.TEX, "entity/player", name); im.file_format = "PNG"; im.save()
hero = mc.steve("Herobrine", skin="entity/player/herobrine.png")
hmat = hero["head"].data.materials[0]
hb_ = hmat.node_tree.nodes["Principled BSDF"]
_gt = hmat.node_tree.nodes.new("ShaderNodeTexImage"); _gt.image = mc._img("entity/player/herobrine_glow.png"); _gt.interpolation = "Closest"
hmat.node_tree.links.new(_gt.outputs["Color"], hb_.inputs["Emission Color"])
def eyes(f, v):
    hb_.inputs["Emission Strength"].default_value = v; hb_.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
EYE_LIGHT = mc.point_light((0, 0, 0), energy=2.5, color=(0.9, 0.95, 1.0), name="EyeGlow", size=0.04)
EYE_LIGHT.parent = hero["head"]; EYE_LIGHT.location = (0, -0.36, 0.28)
def eyeglow(f, e):
    EYE_LIGHT.data.energy = e; EYE_LIGHT.data.keyframe_insert("energy", frame=f)

def face_variants(rig, skin, folder, variants):
    im0 = mc._img(skin); W0, H0 = im0.size; px0 = list(im0.pixels)
    mat = rig["head"].data.materials[0]
    nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
    socks = {}
    for vname, edits in variants.items():
        px = list(px0)
        for (x, y), col in edits:
            i = ((H0 - 1 - y) * W0 + x) * 4; px[i:i + 4] = [c / 255 for c in col] + [1.0]
        fn = f"{rig.name.lower()}_{vname}.png"
        im = bpy.data.images.new(fn, W0, H0, alpha=True); im.pixels = px
        im.filepath_raw = os.path.join(mc.TEX, folder, fn); im.file_format = "PNG"; im.save()
        base_out = [l for l in nt.links if l.to_socket == b.inputs["Base Color"]][0].from_socket
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = mc._img(f"{folder}/{fn}"); tn.interpolation = "Closest"
        mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[0].default_value = 0
        nt.links.new(base_out, mx.inputs[1]); nt.links.new(tn.outputs["Color"], mx.inputs[2])
        nt.links.new(mx.outputs[0], b.inputs["Base Color"])
        socks[vname] = mx.inputs[0]
    return socks
_SK = (0xAA, 0x72, 0x59); _SKD = (0x9B, 0x63, 0x49); _BR = (0x2B, 0x1E, 0x0D); _MO = (0x42, 0x1D, 0x0A); _LIP = (0x77, 0x42, 0x35)
_TEETH = (0xF4, 0xEC, 0xE2)
def _px_edits(rows):
    """rows: {y: "8 chars for x 8..15"}; codes: B brow, M mouth, T teeth, S skin, D dark skin, . keep."""
    cmap = {"B": _BR, "M": _MO, "T": _TEETH, "S": _SK, "D": _SKD}
    out = []
    for y, row in rows.items():
        for i, ch in enumerate(row):
            if ch in cmap:
                out.append(((8 + i, y), cmap[ch]))
    return out
# bold faces that read at phone size (v2): 2-px slanted brows, mouth shapes 4 px wide, the dark beard row cleared to skin
HERO_FACES = face_variants(hero, "entity/player/herobrine.png", "entity/player", {
    # v4 (user: the grin and the open sad mouth looked ridiculous): small closed Minecraft mouths, 2-4 px, no teeth
    # sad: brows slant up toward the middle, small closed frown (2-px line, corners one row lower)
    "sad": _px_edits({10: "S.BSSB.S", 11: "SBSSSSBS", 13: ".S....S.", 14: "SSSMMSSS", 15: "SSMSSMSS"}),
    # soft: brows raised, small closed mouth (tender surprise)
    "soft": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 14: "SSSSSSSS", 15: "SSMMMMSS"}),      # v5: closed thin line (no open "oh" mouth)
    # smile: default brows, small closed U smile (corners on row 14, centre on row 15)
    "smile": _px_edits({10: "SBBSSBBS", 11: "SSSSSSSS", 13: "SDSSSSDS", 14: "SMSSSSMS", 15: "SSMMMMSS"}),   # v5: relaxed raised brows, cheeks, shallow closed U (reads on a phone)
})
def face(f, which=None):
    for k_, s_ in HERO_FACES.items():
        s_.default_value = 1.0 if k_ == which else 0.0; s_.keyframe_insert("default_value", frame=f)

baby = mc.villager("Baby", baby=True, profession=None)
vA = mc.villager("VillagerA", profession="farmer")
vB = mc.villager("VillagerB", profession="librarian")
vC = mc.villager("VillagerC", profession="cleric")
for v_ in (vA, vB, vC):
    v_.root.scale = (0.91,) * 3           # heads clear the 2-block door lintel
_TRADER = dict(mc.VILLAGER)
_TRADER["head"] = {"pivot": (0, 0, 0), "parent": "body", "boxes": mc.VILLAGER["head"]["boxes"] +
                   [{"box": (-4, -10, -4, 8, 10, 8), "uv": (32, 0), "inflate": 0.51, "overlay": True}]}
_tm_ = mc.material(["entity/wandering_trader/wandering_trader.png"], alpha=True)
trader = mc.Rig("Trader", _TRADER, _tm_, 64, 64, overlay_mat=_tm_)
trader["arms"].rotation_euler.x = R(-43)
# v4: the trader FADES out (invisibility): skin alpha x TR_FADE (hashed alpha in Cycles = a ghostly dissolve)
_tnt = _tm_.node_tree; _tb_ = _tnt.nodes["Principled BSDF"]
TR_FADE = _tnt.nodes.new("ShaderNodeValue"); TR_FADE.outputs[0].default_value = 1.0
_tmul = _tnt.nodes.new("ShaderNodeMath"); _tmul.operation = "MULTIPLY"
_alink = [l for l in _tnt.links if l.to_socket == _tb_.inputs["Alpha"]]
if _alink:
    _tnt.links.new(_alink[0].from_socket, _tmul.inputs[0])
else:
    _tmul.inputs[0].default_value = 1.0
_tnt.links.new(TR_FADE.outputs[0], _tmul.inputs[1]); _tnt.links.new(_tmul.outputs[0], _tb_.inputs["Alpha"])
def trader_fade(f0, f1):
    TR_FADE.outputs[0].default_value = 1.0; TR_FADE.outputs[0].keyframe_insert("default_value", frame=f0)
    TR_FADE.outputs[0].default_value = 0.0; TR_FADE.outputs[0].keyframe_insert("default_value", frame=f1)
TR_FADE.outputs[0].keyframe_insert("default_value", frame=0)
golem = mc.iron_golem("Golem")

class RigX(mc.Rig):
    """mc.Rig with per-box rest rotation about X around the part pivot (Java xRot baked into the mesh): llama, cat."""
    def __init__(self, name, parts, mat, tw, th, scale=1.0):
        self.name = name
        self.root = link(bpy.data.objects.new(name, None))
        self.parts = {}
        for pname, spec in parts.items():
            pv = spec["pivot"]
            pivot = V((pv[0], pv[2], 24 - pv[1])) * P
            Vv, Fc, U = [], [], []
            for bx in spec["boxes"]:
                jx, jy, jz, w, h, d = bx["box"]
                bx0, by0, bz0 = mc._java_to_blender(jx, jy, jz, w, h, d)
                v_, f_, u_ = mc._box_mesh(name, bx0 - pv[0], by0 - pv[2], bz0 - (24 - pv[1]), w, d, h,
                                          bx["uv"][0], bx["uv"][1], w, h, d, tw, th, bx.get("inflate", 0), bx.get("mirror", False))
                if "rx" in bx:
                    M_ = Matrix.Rotation(R(bx["rx"]), 3, "X")
                    v_ = [tuple(M_ @ V(q)) for q in v_]
                n = len(Vv); Vv += v_; Fc += [[i + n for i in f] for f in f_]; U += u_
            me = bpy.data.meshes.new(f"{name}_{pname}"); me.from_pydata(Vv, [], Fc); me.update()
            me.materials.append(mat)
            uvl = me.uv_layers.new(name="UV")
            for li in range(len(me.loops)):
                uvl.data[li].uv = U[li]
            ob = link(bpy.data.objects.new(f"{name}_{pname}", me)); ob.rotation_mode = "XYZ"
            self.parts[pname] = (ob, pivot, spec.get("parent"))
        for pname, (ob, pivot, parent_name) in self.parts.items():
            if parent_name:
                pob, ppiv, _ = self.parts[parent_name]
                ob.parent = pob; ob.location = pivot - ppiv
            else:
                ob.parent = self.root; ob.location = pivot
            ob["rest_loc"] = tuple(ob.location)
        self.root.scale = (scale,) * 3

LLAMA = {
    "head": {"pivot": (0, 7, -6), "boxes": [{"box": (-2, -7, -16, 4, 4, 9), "uv": (0, 0)}, {"box": (-4, -9, -12, 8, 18, 6), "uv": (0, 14)},
                                            {"box": (-4, -12, -10, 3, 3, 2), "uv": (17, 0)}, {"box": (1, -12, -10, 3, 3, 2), "uv": (17, 0)}]},
    "body": {"pivot": (0, 5, 2), "boxes": [{"box": (-6, -5, -5, 12, 18, 10), "uv": (29, 0), "rx": 90}]},
    "hr": {"pivot": (-3.5, 10, 6), "boxes": [{"box": (-5.5, 10, 4, 4, 14, 4), "uv": (29, 29)}]},
    "hl": {"pivot": (3.5, 10, 6), "boxes": [{"box": (1.5, 10, 4, 4, 14, 4), "uv": (29, 29)}]},
    "fr": {"pivot": (-3.5, 10, -5), "boxes": [{"box": (-5.5, 10, -7, 4, 14, 4), "uv": (29, 29)}]},
    "fl": {"pivot": (3.5, 10, -5), "boxes": [{"box": (1.5, 10, -7, 4, 14, 4), "uv": (29, 29)}]},
}
CAT = {
    "head": {"pivot": (0, 15, -9), "boxes": [{"box": (-2.5, 13, -12, 5, 4, 5), "uv": (0, 0)}, {"box": (-1.5, 14.98, -13, 3, 2, 2), "uv": (0, 24)},
                                             {"box": (-2, 12, -9, 1, 1, 2), "uv": (0, 10)}, {"box": (1, 12, -9, 1, 1, 2), "uv": (6, 10)}]},
    "body": {"pivot": (0, 12, -10), "boxes": [{"box": (-2, 15, -18, 4, 16, 6), "uv": (20, 0), "rx": 90}]},
    "tail1": {"pivot": (0, 15, 8), "boxes": [{"box": (-0.5, 15, 8, 1, 8, 1), "uv": (0, 15), "rx": 51.6}]},
    "tail2": {"pivot": (0, 20, 14), "boxes": [{"box": (-0.5, 20, 14, 1, 8, 1), "uv": (4, 15)}]},
    "hl": {"pivot": (1.1, 18, 5), "boxes": [{"box": (0.1, 18, 6, 2, 6, 2), "uv": (8, 13)}]},
    "hr": {"pivot": (-1.1, 18, 5), "boxes": [{"box": (-2.1, 18, 6, 2, 6, 2), "uv": (8, 13)}]},
    "fl": {"pivot": (1.2, 14.1, -5), "boxes": [{"box": (0.2, 14.1, -5, 2, 10, 2), "uv": (40, 0)}]},
    "fr": {"pivot": (-1.2, 14.1, -5), "boxes": [{"box": (-2.2, 14.1, -5, 2, 10, 2), "uv": (40, 0)}]},
}
llama1 = RigX("Llama1", LLAMA, mc.material(["entity/llama/llama_creamy.png"], alpha=True), 128, 64)
llama2 = RigX("Llama2", LLAMA, mc.material(["entity/llama/llama_brown.png"], alpha=True), 128, 64)
cat = RigX("Cat", CAT, mc.material(["entity/cat/cat_tabby.png"], alpha=True), 64, 32, scale=0.8)
def ploc(rig, part, f, d_px=(0, 0, 0)):
    ob = rig[part]; ob.location = V(ob["rest_loc"]) + V(d_px) * P; ob.keyframe_insert("location", frame=f)
CAT_SIT = {"body": ((-45, 0, 0), (0, 5, 4)), "head": ((0, 0, 0), (0, 1, 3.3)), "tail1": ((47, 0, 0), (0, -2, -8)),
           "tail2": ((153, 0, 0), (0, -0.8, -2)), "fl": ((-9, 0, 0), (0, -2, -1.7)), "fr": ((-9, 0, 0), (0, -2, -1.7)),
           "hl": ((-90, 0, 0), (0, -4, -3)), "hr": ((-90, 0, 0), (0, -4, -3))}
def cat_pose(f, sitting, head=(0, 0, 0)):
    for p_ in CAT:
        rot, d = CAT_SIT.get(p_, ((0, 0, 0), (0, 0, 0)))
        if not sitting:
            rot, d = ((90, 0, 0), (0, 0, 0)) if p_ == "tail2" else ((0, 0, 0), (0, 0, 0))
        if p_ == "head":
            rot = head
        cat.key(f, **{p_: rot}); ploc(cat, p_, f, d)

# ================================================================== items
def item_obj(name, tex, px_size=0.028, grip=None, tint=None):
    img = mc._img(tex)
    Wd, H = img.size
    pix = list(img.pixels)
    opaque = [(x, y) for y in range(H) for x in range(Wd) if pix[((H - 1 - y) * Wd + x) * 4 + 3] > 0.5]
    if grip is None:
        grip = (sum(q[0] for q in opaque) / max(1, len(opaque)), sum(q[1] for q in opaque) / max(1, len(opaque)))
    gx, gy = grip
    Vv, F, U = [], [], []
    s = px_size
    for (x, y) in opaque:
        x0 = (x - gx) * s; z0 = (gy - y - 0.5) * s; y0 = -s / 2
        cs = [(x0, y0, z0), (x0 + s, y0, z0), (x0 + s, y0 + s, z0), (x0, y0 + s, z0),
              (x0, y0, z0 + s), (x0 + s, y0, z0 + s), (x0 + s, y0 + s, z0 + s), (x0, y0 + s, z0 + s)]
        n = len(Vv); Vv += cs
        for fc in ((0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            F.append([n + q for q in fc]); U += [((x + 0.5) / Wd, 1 - (y + 0.5) / H)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = U[i]
    me.materials.append(mc.material([tex], alpha=True, rough=0.5, tint=tint))
    o = link(bpy.data.objects.new(name, me)); o.rotation_mode = "XYZ"
    return o
def socket(rig, part, name, loc_px, rot):
    s = link(bpy.data.objects.new(name, None))
    s.parent = rig[part]; s.location = V(loc_px) * P; s.rotation_mode = "XYZ"; s.rotation_euler = [R(a) for a in rot]
    return s
def show_item(o, f0, f1):
    hide(o, f0, False); hide(o, f1 + 1, True)
TOOL_ROT = (0, 45, -90)
H_SOCK = socket(hero, "arm_r", "HeroHand", (-1, -0.5, -10.5), TOOL_ROT)
H_FLAT = socket(hero, "arm_r", "HeroFlat", (-1, -1.0, -10.5), (0, 0, -90))
H_LSOCK = socket(hero, "arm_l", "HeroLHand", (1, -0.5, -10.5), (0, 0, 90))
FLINT = item_obj("Flint", "item/flint_and_steel.png", 0.022); FLINT.parent = H_SOCK
CLOCKS = []
for q in range(16):
    o = item_obj(f"Clock{q}", f"item/clock_{(q * 4 + 40) % 64:02d}.png", 0.022); o.parent = H_FLAT; CLOCKS.append(o)
ROCKET_H = item_obj("RocketHand", "item/firework_rocket.png", 0.024); ROCKET_H.parent = H_SOCK
POPPY_H = item_obj("PoppyHero", "block/poppy.png", 0.024, grip=(7.5, 14.0)); POPPY_H.parent = H_LSOCK
B_SOCK = link(bpy.data.objects.new("BabyBreadHold", None)); B_SOCK.parent = baby.root
B_SOCK.location = (0, -0.72, 1.12)   # v5b: root-local (rig scale 0.5): 0.36 m in front of the root, at the crossed arms, under the nose; on the arms socket it sat hidden inside the arms
BREAD_B = item_obj("BreadBaby", "item/bread.png", 0.03); BREAD_B.parent = B_SOCK
BREAD_T = item_obj("BreadTable", "item/bread.png", 0.022)                          # the bread laid on the table
T_SOCK = socket(trader, "arms", "TraderArms", (2.0, -3.2, -3.0), (0, 0, 0))   # v4b: in front of the crossed-arm bar (arms-local, below the pivot); (0,-6.5,1) put it behind the nose / inside the head
POTION = item_obj("Potion", "item/potion.png", 0.021, grip=(7.5, 9.0)); POTION.parent = T_SOCK
POTION_L = item_obj("PotionLiquid", "item/potion_overlay.png", 0.021, grip=(7.5, 9.0), tint=(0.36, 0.42, 0.68)); POTION_L.parent = T_SOCK
# v4: classic grey-blue invisibility liquid (reads as a potion, not water); bottle and liquid share one grip so they line up
POTION_L.location = (0, -0.003, 0)
_pm = POTION_L.data.materials[0]; _pb = _pm.node_tree.nodes["Principled BSDF"]          # v4: the liquid glows faintly (potion glint): reads at night
_pl = [l for l in _pm.node_tree.links if l.to_socket == _pb.inputs["Base Color"]]
if _pl:
    _pm.node_tree.links.new(_pl[0].from_socket, _pb.inputs["Emission Color"])
_pb.inputs["Emission Strength"].default_value = 0.45
G_SOCK = socket(golem, "arm_r", "GolemHand", (0, -3.6, -27.0), (0, 0, 0))
POPPY_G = item_obj("PoppyGolem", "block/poppy.png", 0.03, grip=(7.5, 14.0)); POPPY_G.parent = G_SOCK
POPPY_T = item_obj("PoppyTable", "block/poppy.png", 0.022, grip=(7.5, 14.0))           # v5: laid on the table after he looks at it
CANDLE_ITEM = item_obj("CandleItem", "item/white_candle.png", 0.02)
BREAD_H = item_obj("BreadHero", "item/bread.png", 0.022); BREAD_H.parent = H_SOCK        # v5: he picks the bread up and takes a bite
BREAD_BIT = item_obj("BreadBitten", "item/bread.png", 0.022); BREAD_BIT.parent = H_SOCK
ATTACHED["Herobrine"] = [FLINT, ROCKET_H, POPPY_H, BREAD_H, BREAD_BIT] + CLOCKS
ATTACHED["Baby"] = [BREAD_B]
ATTACHED["Trader"] = [POTION, POTION_L]
ATTACHED["Golem"] = [POPPY_G]
ALL_ITEMS = [POPPY_T, FLINT, ROCKET_H, POPPY_H, BREAD_B, BREAD_T, POTION, POTION_L, POPPY_G, CANDLE_ITEM, BREAD_H, BREAD_BIT] + CLOCKS
for o in ALL_ITEMS:
    hide(o, 0, True)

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
def near(cur, tgt):
    while tgt - cur > 180: tgt -= 360
    while tgt - cur < -180: tgt += 360
    return tgt
def head_to(rig, b, hz=1.62, base_yaw=None, frm=None):
    p = (V(frm) if frm is not None else where(rig)) + V((0, 0, hz))
    d = V(b) - p
    yw = math.degrees(math.atan2(d.x, -d.y)) - (yaw_of(rig) if base_yaw is None else base_yaw)
    while yw > 180: yw -= 360
    while yw < -180: yw += 360
    pitch = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return pitch, max(-75, min(75, yw))
def rest(rig, f, **extra):
    kw = {k: (0, 0, 0) for k in rig.parts}
    kw.update(extra)
    rig.key(f, **kw)

def walk(rig, f0, f1, p0, p1, yaw=None, period=16, amp=32, bob=0.04, arms=True, lean=4, zf=None, head=None,
         ramp=True, arm_hold=None, arm_amp=0.85, sound=True):
    step = max(2, period // 4)
    if sound:
        for fs in range(f0 + period // 4, f1, max(2, period // 2)):
            t_ = (fs - f0) / max(1, f1 - f0)
            EVENTS.append((fs, "step", {"rig": rig.name, "y": round(p0[1] + (p1[1] - p0[1]) * t_, 2)}))
    frames = list(range(f0, f1, step)) + [f1]
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(rig) if rig.name in _root else 0, yaw_to(p0, p1))
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        k = 1.0
        if ramp and (f1 - f0) > period:
            k = max(0.0, min(1.0, t / 0.2, (1 - t) / 0.2))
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
            ar = (-s * arm_amp, 0, 0)
            if arm_hold is not None:
                ar = (arm_hold[0] - s * 0.2, arm_hold[1], arm_hold[2])
            kw.update({"arm_r": ar, "arm_l": (s * arm_amp, 0, 0)})
        rig.key(f, **kw)

def quad_walk(rig, f0, f1, p0, p1, yaw=None, period=14, amp=30, head=None, bob=0.02):
    p0, p1 = V(p0), V(p1)
    if yaw is None:
        yaw = near(yaw_of(rig) if rig.name in _root else 0, yaw_to(p0, p1))
    for fs in range(f0 + 3, f1, max(2, period // 2)):
        EVENTS.append((fs, "qstep", {"rig": rig.name}))
    for f in list(range(f0, f1, 2)) + [f1]:
        t = (f - f0) / max(1, f1 - f0)
        pos = p0.lerp(p1, t)
        ph = (f - f0) / period * 2 * math.pi
        s = 0.0 if f == f1 else math.sin(ph) * amp
        pos.z += 0 if f == f1 else abs(math.sin(ph)) * bob
        root(rig, f, loc=pos, yaw=yaw)
        kw = {"fr": (s, 0, 0), "hl": (s, 0, 0), "fl": (-s, 0, 0), "hr": (-s, 0, 0)}
        if head is not None:
            kw["head"] = head
        rig.key(f, **kw)

def hop(rig, f0, p0, p1, h=0.45, dur=10, arms=True):
    """anticipation crouch -> jump arc -> landing dip (players + villagers)."""
    p0, p1 = V(p0), V(p1)
    for k in range(0, dur + 1, 2):
        t = k / dur
        p = p0.lerp(p1, t); p.z = p0.z * (1 - t) + p1.z * t + 4 * h * t * (1 - t)
        root(rig, f0 + k, loc=p)
    root(rig, f0 - 3, loc=p0)                       # (v2) no root dip: it pushed the feet into the ground
    root(rig, f0 + dur + 2, loc=p1)
    root(rig, f0 + dur + 5, loc=p1)
    if "leg_r" in rig.parts:
        rig.key(f0 - 3, leg_r=(8, 0, 0), leg_l=(8, 0, 0))
        rig.key(f0 + 2, leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
        rig.key(f0 + dur, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
    else:
        rig.key(f0 - 3, fl=(10, 0, 0), fr=(10, 0, 0), hl=(10, 0, 0), hr=(10, 0, 0))
        rig.key(f0 + 2, fl=(-40, 0, 0), fr=(-40, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))
        rig.key(f0 + dur, fl=(0, 0, 0), fr=(0, 0, 0), hl=(0, 0, 0), hr=(0, 0, 0))
    EVENTS.append((f0 + dur, "land", {"rig": rig.name}))

def clear_after(rig, a, b):
    ad = rig.root.animation_data
    if not (ad and ad.action):
        return
    for fc in ad.action.fcurves:
        if fc.data_path in ("location", "rotation_euler"):
            for k in [k for k in fc.keyframe_points if a < k.co.x <= b][::-1]:
                fc.keyframe_points.remove(k)

# ---- seating: Java riding pose (legs forward and splayed, hips on the stair step)
SEAT_Z = 0.5
HERO_SEAT = V((3.0, 0.845, SEAT_Z + 0.185 - 0.75))          # north chair (3,1), facing south (yaw 0), the cake right in front
_VZ = SEAT_Z + 0.17 - 0.705 + 0.23              # v3b: robe hem ON the seat (legs angled down under the table edge)
SEATS = {"W": (V((0.8, 0.0, _VZ)), 90), "E": (V((4.8, 0.0, _VZ)), 270)}
B_STAND = V((1.45, 2.3, 0.0))                 # v5: villager B stands behind the north row (between the lantern post and the baby's chair), facing the party
def guest_seat(k):
    return SEATS[k][0]
BABY_SEAT = V((1.65, 0.72, SEAT_Z + 0.0625 + 0.03 - 0.375 + 0.13))  # v3b: robe hem on the seat  # baby sits on chair (2,1) beside him
CAT_SEAT = V((4.3, 1.47, 1.105))                            # v3b: cat sits on the high back step of chair (4,1), his left
def sit_pose(rig, f, splay=14, **extra):
    kw = {"leg_r": (-84, 0, -splay), "leg_l": (-84, 0, splay)}
    if "arms" in rig.parts and rig.name != "Baby":
        kw = {"leg_r": (-54, 0, 0), "leg_l": (-54, 0, 0)}     # adult villager: robe hem on the seat, legs under the table edge
    if "arm_r" in rig.parts:
        kw.update({"arm_r": (-24, 0, 0), "arm_l": (-24, 0, 0)})
    if "body" in rig.parts:
        kw["body"] = (0, 0, 0)
    kw.update(extra)
    rig.key(f, **kw)
def stand_pose(rig, f, **extra):
    kw = {"leg_r": (0, 0, 0), "leg_l": (0, 0, 0)}
    if "arm_r" in rig.parts:
        kw.update({"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)})
    kw.update(extra)
    rig.key(f, **kw)
