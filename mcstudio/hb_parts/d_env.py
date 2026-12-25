
# ================================================================== sky (follows his heart): rain night -> clear starry night
world_sky = bpy.data.worlds.new("Sky"); sc.world = world_sky; world_sky.use_nodes = True
wn = world_sky.node_tree.nodes; wl = world_sky.node_tree.links
bg = wn["Background"]
tcw = wn.new("ShaderNodeTexCoord"); sep = wn.new("ShaderNodeSeparateXYZ"); mr = wn.new("ShaderNodeMapRange")
wl.new(tcw.outputs["Generated"], sep.inputs[0]); wl.new(sep.outputs["Z"], mr.inputs[0])
mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.6
def _ramp(c0, c1):
    r = wn.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*mc.srgb(c0), 1); r.color_ramp.elements[1].color = (*mc.srgb(c1), 1)
    wl.new(mr.outputs[0], r.inputs[0]); return r
r_rain = _ramp((0.13, 0.15, 0.21), (0.035, 0.045, 0.075))
r_clear = _ramp((0.17, 0.24, 0.45), (0.045, 0.075, 0.19))      # v5: deep night BLUE at the zenith, never near-black
CLEAR = wn.new("ShaderNodeValue"); CLEAR.outputs[0].default_value = 0.0
skymix = wn.new("ShaderNodeMixRGB"); wl.new(CLEAR.outputs[0], skymix.inputs[0])
wl.new(r_rain.outputs[0], skymix.inputs[1]); wl.new(r_clear.outputs[0], skymix.inputs[2])
# stars: high-frequency noise thresholded, only above the horizon, faded in with CLEAR
nz = wn.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 240.0; nz.inputs["Detail"].default_value = 0.0
wl.new(tcw.outputs["Generated"], nz.inputs["Vector"])
sr = wn.new("ShaderNodeValToRGB"); sr.color_ramp.interpolation = "CONSTANT"
sr.color_ramp.elements[0].position = 0.0; sr.color_ramp.elements[0].color = (0, 0, 0, 1)
sr.color_ramp.elements[1].position = 0.765; sr.color_ramp.elements[1].color = (1.3, 1.3, 1.45, 1)
wl.new(nz.outputs["Fac"], sr.inputs[0])
up = wn.new("ShaderNodeMath"); up.operation = "GREATER_THAN"; up.inputs[1].default_value = 0.08
wl.new(sep.outputs["Z"], up.inputs[0])
m1 = wn.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; wl.new(up.outputs[0], m1.inputs[0]); wl.new(CLEAR.outputs[0], m1.inputs[1])
stars = wn.new("ShaderNodeMixRGB"); stars.blend_type = "ADD"
wl.new(m1.outputs[0], stars.inputs[0]); wl.new(skymix.outputs[0], stars.inputs[1]); wl.new(sr.outputs[0], stars.inputs[2])
wl.new(stars.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
SKY_STR = bg.inputs[1]
def sky_key(f, clear=None, strength=None):
    if clear is not None:
        CLEAR.outputs[0].default_value = clear; CLEAR.outputs[0].keyframe_insert("default_value", frame=f)
    if strength is not None:
        SKY_STR.default_value = strength; SKY_STR.keyframe_insert("default_value", frame=f)
world_sky.mist_settings.start = 4.0; world_sky.mist_settings.depth = 45.0; world_sky.mist_settings.falloff = "QUADRATIC"

MOON = mc.sun(rot=(48, 0, 8), energy=0.55, color=(0.62, 0.72, 1.0), name="Moon")       # v5: from the moon in the SOUTH sky (front light on the party)
MOON.data.angle = R(1.5)
def moon_key(f, e):
    MOON.data.energy = e; MOON.data.keyframe_insert("energy", frame=f)
# moon disc far in the south-west sky (above the cloud layer: revealed when the clouds part)
MOON_MAT = bpy.data.materials.new("MoonMat"); MOON_MAT.use_nodes = True
_mn = MOON_MAT.node_tree; _mn.nodes.remove(_mn.nodes["Principled BSDF"])
_mt = _mn.nodes.new("ShaderNodeTexImage"); _mt.image = mc._img("environment/celestial/moon/full_moon.png"); _mt.interpolation = "Closest"
_me = _mn.nodes.new("ShaderNodeEmission"); _me.inputs[1].default_value = 5.0; _mn.links.new(_mt.outputs["Color"], _me.inputs[0])
_mtr = _mn.nodes.new("ShaderNodeBsdfTransparent"); _mmx = _mn.nodes.new("ShaderNodeMixShader")
_mbw = _mn.nodes.new("ShaderNodeRGBToBW"); _mn.links.new(_mt.outputs["Color"], _mbw.inputs[0])
_mgt = _mn.nodes.new("ShaderNodeMath"); _mgt.operation = "GREATER_THAN"; _mgt.inputs[1].default_value = 0.08
_mn.links.new(_mbw.outputs[0], _mgt.inputs[0]); _mn.links.new(_mgt.outputs[0], _mmx.inputs[0])
_mn.links.new(_mtr.outputs[0], _mmx.inputs[1]); _mn.links.new(_me.outputs[0], _mmx.inputs[2])
_mn.links.new(_mmx.outputs[0], _mn.nodes["Material Output"].inputs[0])
MOON_POS = V((3.0, -60.0, 62.0))                     # v5: south sky, ~45 deg up from the table, 86 m (inside the 100 m clip), above the cloud layers
# v5: the MC moon is a square: an emissive pixel quad (procedural 16x16 face, the palette full_moon.png read too small), ~5 % of the frame
_mi = bpy.data.images.new("moon16", 16, 16, alpha=True); _mp = []
for _y in range(16):
    for _x in range(16):
        edge = _x in (0, 15) or _y in (0, 15)
        crater = (_x, _y) in {(4, 4), (5, 4), (4, 5), (10, 6), (11, 6), (10, 7), (6, 10), (7, 10), (6, 11), (11, 11), (3, 9), (12, 3)}
        c = (0.55, 0.57, 0.6) if edge else ((0.62, 0.64, 0.68) if crater else (0.9, 0.92, 0.86))
        _mp += [c[0], c[1], c[2], 1.0]
_mi.pixels = _mp
MOON_Q = bpy.data.materials.new("MoonQ"); MOON_Q.use_nodes = True
_qn = MOON_Q.node_tree; _qn.nodes.remove(_qn.nodes["Principled BSDF"])
_qt = _qn.nodes.new("ShaderNodeTexImage"); _qt.image = _mi; _qt.interpolation = "Closest"
_qe = _qn.nodes.new("ShaderNodeEmission"); _qe.inputs[1].default_value = 6.0; _qn.links.new(_qt.outputs["Color"], _qe.inputs[0])
_qn.links.new(_qe.outputs[0], _qn.nodes["Material Output"].inputs[0])
moon_disc = sprite("MoonDisc", MOON_Q, 4.6)
moon_disc.visible_shadow = False
moon_disc.location = MOON_POS

# v5: REAL Minecraft clouds = meshes built from clouds.png: each cloud pixel -> a 12 x 12 m cell, 4 m thick, face-culled.
#  * PATTERN layer (z 54-58): the game's cloud pattern, always there, drifting slowly +X.
#  * OVERCAST layer (z 46-50): every cell filled during the rain; split along a jagged blocky line through the moon's sightline into
#    a WEST and an EAST half that slide apart in opposite directions when the sky clears (the moon emerges from behind the edge).
CLOUD = bpy.data.materials.new("Clouds"); CLOUD.use_nodes = True
cb = CLOUD.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*mc.srgb((0.15, 0.16, 0.2)), 1)
cb.inputs["Roughness"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (*mc.srgb((0.2, 0.22, 0.28)), 1); cb.inputs["Emission Strength"].default_value = 0.35
CLOUD_EMS = cb.inputs["Emission Strength"]; CLOUD_EMC = cb.inputs["Emission Color"]
def cloud_light(f, strength, col):
    CLOUD_EMS.default_value = strength; CLOUD_EMS.keyframe_insert("default_value", frame=f)
    CLOUD_EMC.default_value = (*mc.srgb(col), 1); CLOUD_EMC.keyframe_insert("default_value", frame=f)
cloud_light(0, 0.35, (0.2, 0.22, 0.28))
_cimg = mc._img("environment/clouds.png"); _cw, _chh = _cimg.size; _cpx = list(_cimg.pixels)
def _cloud_px(i, j):
    i %= _cw; j %= _chh
    k = (j * _cw + i) * 4
    return _cpx[k] * _cpx[k + 3] > 0.5
CELL = 12.0
def cloud_mesh(name, cells, z0, th=4.0):
    cs = set(cells); Vv, F = [], []
    for (i, j) in cs:
        x0, y0 = i * CELL, j * CELL; x1, y1 = x0 + CELL, y0 + CELL; z1 = z0 + th
        quads = [((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        if (i - 1, j) not in cs: quads.append(((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)))
        if (i + 1, j) not in cs: quads.append(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)))
        if (i, j - 1) not in cs: quads.append(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)))
        if (i, j + 1) not in cs: quads.append(((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)))
        for q in quads:
            n = len(Vv); Vv += list(q); F.append([n, n + 1, n + 2, n + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update(); me.materials.append(CLOUD)
    o = link(bpy.data.objects.new(name, me))
    o.visible_shadow = False; o.visible_diffuse = False
    return o
_CI = range(-12, 13); _CJ = range(-12, 12)
CLOUD_PAT = cloud_mesh("CloudsPattern", [(i, j) for i in _CI for j in _CJ if _cloud_px(i + 40, j + 90)], 54.0)
def _split(j):                                       # jagged split column (in cells) of the overcast, through the moon's sightline (x ~3)
    return int(math.floor(3.0 / CELL)) + (0 if (j * 7) % 5 < 2 else (1 if (j * 3) % 4 == 0 else -1))
_ow = [(i, j) for i in range(-14, 15) for j in range(-14, 13) if i < _split(j)]
_oe = [(i, j) for i in range(-14, 15) for j in range(-14, 13) if i >= _split(j)]
CLOUD_W = cloud_mesh("OvercastW", _ow, 46.0)
CLOUD_E = cloud_mesh("OvercastE", _oe, 46.0)
for o in (CLOUD_W, CLOUD_E, CLOUD_PAT):
    okey(o, 0, loc=(0, 0, 0))
def cover_key(f, v):
    pass
def break_key(f, v):
    pass

# ================================================================== rain: falling streak volumes (cyclic), splashes
RAIN_MAT = bpy.data.materials.new("Rain"); RAIN_MAT.use_nodes = True
_rn = RAIN_MAT.node_tree.nodes; _rl = RAIN_MAT.node_tree.links
_re = _rn.new("ShaderNodeEmission"); _re.inputs[0].default_value = (*mc.srgb((0.66, 0.74, 0.9)), 1); _re.inputs[1].default_value = 0.9
_rt = _rn.new("ShaderNodeBsdfTransparent"); _rm = _rn.new("ShaderNodeMixShader")
RAIN_A = _rm.inputs[0]; RAIN_A.default_value = 0.42
_rl.new(_rt.outputs[0], _rm.inputs[1]); _rl.new(_re.outputs[0], _rm.inputs[2]); _rl.new(_rm.outputs[0], _rn["Material Output"].inputs[0])
RAIN_SPEED = 0.48                     # m per frame
RAIN_OBJS = []
RAIN_DATA = {}
def rain_volume(name, cx, cy, sx, sy, n, z0=-1.0, h=20.0, seed=1):
    rnd = random.Random(seed)
    Vv, F = [], []
    for copy in (0, 1):
        for _ in range(n):
            x = cx + rnd.uniform(-sx / 2, sx / 2); y = cy + rnd.uniform(-sy / 2, sy / 2); z = z0 + copy * h + rnd.uniform(0, h)
            L = rnd.uniform(0.32, 0.5); w = 0.011
            for a in (0, 90):
                c, s_ = math.cos(R(a)) * w, math.sin(R(a)) * w
                k = len(Vv)
                Vv += [(x - c, y - s_, z), (x + c, y + s_, z), (x + c + 0.04, y + s_, z + L), (x - c + 0.04, y - s_, z + L)]
                F.append([k, k + 1, k + 2, k + 3])
    me = bpy.data.meshes.new(name); me.from_pydata(Vv, [], F); me.update(); me.materials.append(RAIN_MAT)
    o = link(bpy.data.objects.new(name, me))
    RAIN_DATA[name] = (Vv, F)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    per = int(round(h / RAIN_SPEED))
    o.location = (0, 0, 0); o.keyframe_insert("location", index=2, frame=0)
    o.location = (0, 0, -h); o.keyframe_insert("location", index=2, frame=per)
    fc = o.animation_data.action.fcurves[0]
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"
    fc.modifiers.new("CYCLES")
    o["cyclic"] = 1
    RAIN_OBJS.append(o)
    return o
RAIN1 = rain_volume("RainHill", 3.5, 0.0, 30, 26, 2600, seed=1)
RAIN2 = rain_volume("RainHeavy", 3.5, 0.0, 22, 20, 2200, seed=2)          # heavier rain from the clock insert on
RAIN3 = rain_volume("RainVillage", 3.5, -15.0, 40, 16, 2200, seed=3)
RAIN4 = rain_volume("RainRiver", 3.5, -7.5, 40, 7, 900, seed=4)
def rain_alpha(f, a):
    RAIN_A.default_value = a; RAIN_A.keyframe_insert("default_value", frame=f)

SPLASH_MATS = [tex_mat(f"particle/splash_{i}.png", alpha=True, emission=0.9, key=f"splash{i}") for i in range(4)]
SPLASHES = []
SPLASH_XY = []
def splash_field(pts, size=0.14, seed=5):
    rnd = random.Random(seed)
    for (x, y, z) in pts:
        o = sprite("Splash", SPLASH_MATS[rnd.randrange(4)], size * rnd.uniform(0.7, 1.2))
        o.location = (x, y, z + size * 0.35)
        per = rnd.randint(14, 34); ph = rnd.randint(0, per - 1)
        for ff, s_ in ((0, 0.0), (ph, 0.0), (ph + 1, 1.0), (ph + 4, 0.7), (ph + 6, 0.0), (per, 0.0)):
            o.scale = (s_,) * 3; o.keyframe_insert("scale", frame=ff)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            m_ = fc.modifiers.new("CYCLES")
        SPLASHES.append(o); SPLASH_XY.append((x, y))
_rs = random.Random(9)
_sp = []
for _ in range(30):                                            # table top + the cake
    x = _rs.uniform(1.6, 4.4); y = _rs.uniform(-0.45, 0.45)
    _ch = 0.4375 * CAKE_S - 0.02                               # v4: the 0.6-scale cake (top 1.30): no splashes floating over the old top
    z = 1.0 + 0.5 * CAKE_S if (abs(x - 3) < _ch and abs(y) < _ch) else 1.0
    if abs(x - 3) < _ch + 0.06 and abs(y) < _ch + 0.06 and not (abs(x - 3) < _ch and abs(y) < _ch):
        continue                                                 # (and none hanging off the cake edge)
    pass                                                         # v5c: no splashes on the table top (read as blue specks)
for _ in range(24):                                            # chair steps (north row)
    _sp.append((_rs.choice((2, 3, 4)) + _rs.uniform(-0.4, 0.4), _rs.uniform(0.55, 0.95), 0.5))
for _ in range(220):                                           # wet grass around the table
    x = _rs.uniform(-4, 11); y = _rs.uniform(-5, 4)
    if not (0.4 < x < 5.6 and -1.6 < y < 1.6):
        _sp.append((x, y, 0.0))
for _ in range(140):                                           # the river and the bridge
    x = _rs.uniform(-12, 18); y = _rs.uniform(-10.4, -5.6)
    _sp.append((x, y, 0.0 if BRIDGE_X[0] - 0.5 < x < BRIDGE_X[1] + 0.5 else -0.31))
for _ in range(90):                                            # village street
    _sp.append((_rs.uniform(-9, 16), _rs.uniform(-11.4, -10.6), 0.0))
splash_field(_sp)

# ================================================================== lightning
FLASHES = []
BOLT_MAT = bpy.data.materials.new("BoltMat"); BOLT_MAT.use_nodes = True
_bn = BOLT_MAT.node_tree; _bn.nodes.remove(_bn.nodes["Principled BSDF"])
_be = _bn.nodes.new("ShaderNodeEmission"); _be.inputs[0].default_value = (0.78, 0.86, 1.0, 1); _be.inputs[1].default_value = 30
_bn.links.new(_be.outputs[0], _bn.nodes["Material Output"].inputs[0])
FLASH_SUN = mc.sun(rot=(38, 0, 160), energy=0.0, color=(0.62, 0.74, 1.0), name="BoltSun")
FLASH_SUN.data.angle = R(0.6)
def bolt(frame, target, height=40, life=3, seed=0, flash=9000, sun=None, sun_rot=None):
    rnd = random.Random(seed)
    pts = [V(target) + V((0, 0, height))]
    while pts[-1].z > target[2] + 0.5:
        p = pts[-1]
        pts.append(V((target[0] + rnd.uniform(-1.5, 1.5) * (p.z - target[2]) / height * 3,
                      target[1] + rnd.uniform(-1.5, 1.5) * (p.z - target[2]) / height * 3, p.z - rnd.uniform(1.5, 3.5))))
    pts[-1] = V(target)
    Vv, F = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; L = d.length; q = d.to_track_quat("Z", "Y"); w = 0.14
        cs = [V((-w, -w, 0)), V((w, -w, 0)), V((w, w, 0)), V((-w, w, 0))]
        n = len(Vv)
        Vv += [tuple(a + q @ c) for c in cs] + [tuple(a + q @ (c + V((0, 0, L)))) for c in cs]
        F += [[n, n + 1, n + 5, n + 4], [n + 1, n + 2, n + 6, n + 5], [n + 2, n + 3, n + 7, n + 6], [n + 3, n, n + 4, n + 7]]
    me = bpy.data.meshes.new("Bolt"); me.from_pydata(Vv, [], F); me.materials.append(BOLT_MAT)
    o = link(bpy.data.objects.new("Bolt", me))
    hide(o, 0, True); hide(o, frame, False); hide(o, frame + life, True)
    fl = mc.point_light(V(target) + V((0, 0, 12)), energy=0, color=(0.8, 0.88, 1.0), name="BoltFlash", size=6)
    for ff, e in [(frame - 1, 0), (frame, flash), (frame + 1, flash * 0.3), (frame + 2, flash * 0.8), (frame + life + 3, 0)]:
        lkey(fl, ff, e)
    if sun:
        # a hard, cold, very short strike light (2 pulses, 4 frames): reads as lightning, not daylight
        if sun_rot:
            FLASH_SUN.rotation_euler = [R(a) for a in sun_rot]; FLASH_SUN.keyframe_insert("rotation_euler", frame=frame - 1)
        for ff, e in [(frame - 1, 0.0), (frame, sun), (frame + 1, sun * 0.2), (frame + 2, sun * 0.65), (frame + 3, 0.0)]:
            lkey(FLASH_SUN, ff, e)
    FLASHES.append(frame)
    EVENTS.append((frame, "thunder", {"near": bool(flash > 20000 or sun)}))

# ================================================================== particles
def box(name, size, mat, loc, origin_bottom=True):
    sx, sy, sz = size
    z0 = 0 if origin_bottom else -sz / 2
    vs = [(-sx / 2, -sy / 2, z0), (sx / 2, -sy / 2, z0), (sx / 2, sy / 2, z0), (-sx / 2, sy / 2, z0),
          (-sx / 2, -sy / 2, z0 + sz), (sx / 2, -sy / 2, z0 + sz), (sx / 2, sy / 2, z0 + sz), (-sx / 2, sy / 2, z0 + sz)]
    fs = [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    uvl = me.uv_layers.new(name="UV")
    for i in range(len(me.loops)):
        uvl.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][i % 4]
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_mode = "XYZ"
    return o
def cut_after(f):
    return min([c for c in CUTS if c > f] or [TOTAL])
def sprite_path(o, keys):
    for f, loc, s in keys:
        o.location = loc; o.scale = (s,) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
def burst(frame, origin, n, mat, spread=1.0, up=2.5, size=0.09, life=24, gravity=9.0, floor=0.0, seed=None):
    rnd = random.Random(seed if seed is not None else frame)
    nxt = cut_after(frame) - 1
    for i in range(n):
        o = box("p", (1, 1, 1), mat, (0, 0, 0), origin_bottom=False)
        s = size * (0.6 + rnd.random() * 0.8)
        vel = V((rnd.uniform(-1, 1) * spread, rnd.uniform(-1, 1) * spread, rnd.uniform(0.4, 1) * up))
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=frame - 1)
        last = frame
        for k in range(0, life + 1, 2):
            if frame + k >= nxt:
                break
            tt = k / 30
            o.location = V(origin) + vel * tt + V((0, 0, -gravity * tt * tt / 2))
            o.location.z = max(o.location.z, floor + s / 2)
            o.scale = (s * (1 - (k / life) ** 2 * 0.7),) * 3
            o.rotation_euler = (k * 0.3, k * 0.2, 0)
            for prop in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(prop, frame=frame + k)
            last = frame + k
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=min(nxt, last + 1))
SMOKE_MATS = [tex_mat(f"particle/big_smoke_{i}.png", alpha=True, emission=0.25, key=f"smoke{i}") for i in (0, 3, 6, 9)]
def smoke(f, pos, n=4, size=0.16):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Smoke", SMOKE_MATS[q % 4], size)
        p0 = V(pos) + V((random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), 0.0))
        f0 = f + q * 2
        keys = [(f0 - 1, p0, 0.0), (f0, p0, 0.6), (f0 + 10, p0 + V((0.03, 0, 0.3)), 1.0), (f0 + 22, p0 + V((0.06, 0, 0.6)), 0.0)]
        keys = [k for k in keys if k[0] <= nxt]
        if keys and keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)
SPARK_MAT = flat_mat("Spark", (1.0, 0.85, 0.45), emission=14.0)
def sparks(f, pos, n=8):
    burst(f, pos, n, SPARK_MAT, spread=0.5, up=0.9, size=0.025, life=8, gravity=4.0, floor=1.0)
CRUMB_MAT = mc.material(["block/cake_side.png"])
DRINK_MAT = flat_mat("Drink", (0.55, 0.58, 0.78), emission=1.2)
EFFECT_MATS = [tex_mat(f"particle/effect_{i}.png", alpha=True, emission=2.0, tint=(0.85, 0.88, 0.95), key=f"eff{i}") for i in range(0, 8, 2)]
def swirl(f, center, n=14, dur=26, r=0.45, h=2.0, size=0.16):
    nxt = cut_after(f) - 1
    for q in range(n):
        o = sprite("Swirl", EFFECT_MATS[q % 4], size)
        a0 = q / n * 6.28; f0 = f + (q % 7) * 2
        keys = [(f0 - 1, V(center), 0.0)]
        for k in range(0, dur + 1, 3):
            t = k / dur
            a = a0 + t * 4.0
            keys.append((f0 + k, V(center) + V((math.cos(a) * r, math.sin(a) * r, 0.2 + t * h)), 1.0 - t * 0.6))
        keys.append((f0 + dur + 1, keys[-1][1], 0.0))
        keys = [k for k in keys if k[0] <= nxt]
        if keys[-1][2] > 0:
            keys.append((nxt, keys[-1][1], 0.0))
        sprite_path(o, keys)

# firework: rocket climbs with a spark trail, then a big star burst with a coloured flash
FW_COLS = [(1.0, 0.3, 0.25), (1.0, 0.82, 0.3), (0.45, 0.8, 1.0), (1.0, 0.45, 0.85)]
FW_MATS = [flat_mat(f"FW{i}", c, emission=22.0) for i, c in enumerate(FW_COLS)]
SPARK_SPR = [tex_mat(f"particle/spark_{i}.png", alpha=True, emission=9.0, tint=FW_COLS[i % 4], key=f"sprk{i}") for i in range(4)]
ROCKET_F = item_obj("RocketFly", "item/firework_rocket.png", 0.024)
hide(ROCKET_F, 0, True)
FW_LIGHT = mc.point_light((0, 0, 0), energy=0, color=(1.0, 0.45, 0.75), name="FireworkFlash", size=2.0)
def firework(f_launch, base, apex, f_burst, n=90, radius=7.0, f_place=None):
    hide(ROCKET_F, f_place if f_place is not None else f_launch, False); hide(ROCKET_F, f_burst, True)
    base, apex = V(base), V(apex)
    if f_place is not None:                                      # v4: it stands on the table, fuse fizzing, before it lifts off
        okey(ROCKET_F, f_place, loc=base, rot=(0, 0, 0)); okey(ROCKET_F, f_launch - 1, loc=base, rot=(0, 0, 0))
        for ff in range(f_place + 1, f_launch, 2):
            sparks(ff, base - V((0, 0, 0.12)), n=3)
    for k in range(0, f_burst - f_launch + 1):
        t = k / max(1, f_burst - f_launch)
        e = t * t * (3 - 2 * t) * 0.35 + t * 0.65
        okey(ROCKET_F, f_launch + k, loc=base.lerp(apex, e), rot=(0, 0, k * 25))
        if k % 2 == 0:
            o = sprite("Trail", SPARK_SPR[1], 0.12)
            p = base.lerp(apex, e) - V((0, 0, 0.25))
            sprite_path(o, [(f_launch + k - 1, p, 0.0), (f_launch + k, p, 1.0), (min(f_launch + k + 6, cut_after(f_launch) - 1), p - V((0, 0, 0.3)), 0.0)])
    EVENTS.append((f_launch, "fw_launch", None))
    rnd = random.Random(42)
    nxt = cut_after(f_burst) + 140
    for i in range(n):
        u = rnd.uniform(-1, 1); a = rnd.uniform(0, 6.283)
        d = V((math.sqrt(1 - u * u) * math.cos(a), math.sqrt(1 - u * u) * math.sin(a), u))
        o = sprite("Star", SPARK_SPR[i % 4], 0.5)
        keys = [(f_burst - 1, apex, 0.0)]
        for k in range(0, 46, 3):
            t = k / 30
            p = apex + d * (radius * (1 - math.exp(-t * 3.2))) + V((0, 0, -1.6 * t * t))
            keys.append((f_burst + k, p, (1.0 - k / 50) * (0.7 + 0.5 * ((i + k) % 2))))
        keys.append((f_burst + 48, keys[-1][1], 0.0))
        c_cut = cut_after(f_burst) - 1                           # v4: no star sprites leaking into the next shot
        keys = [k for k in keys if k[0] < c_cut] + [(c_cut, keys[0][1], 0.0)]
        sprite_path(o, keys)
    FW_LIGHT.location = apex
    c_ = cut_after(f_burst)                     # the flash must die at the cut (v1 lit the final's first frames like daylight)
    for ff, e in ((f_burst - 1, 0), (f_burst, 5200), (f_burst + 2, 2600), (f_burst + 4, 700), (min(f_burst + 12, c_ - 1), 200), (c_ - 1, 0), (c_, 0)):
        lkey(FW_LIGHT, ff, e * (apex.z / 13.5) ** 2)       # v5: a coloured glow for 3-4 frames, never daylight
    EVENTS.append((f_burst, "fw_blast", None))
