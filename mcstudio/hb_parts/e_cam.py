
# ================================================================== per-shot key / rim / fill (keyed constant per shot)
def area(name, loc, size, energy, color, look=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = mc.srgb(color); l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    if look is not None:
        o.rotation_euler = (V(look) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
# soft cold sky bounce over the hill + warm pool over the table (candles alone are too small at 10 spp)
SKY_FILL = area("SkyFill", (3.0, 1.0, 9.0), 12.0, 160, (0.45, 0.55, 0.85), look=(3.0, 0.0, 0.0))
TABLE_POOL = area("TablePool", (3.0, 0.1, 3.0), 3.0, 30, (1.0, 0.66, 0.36), look=(3.0, 0.1, 0.0))
VILL_FILL = area("VillageFill", (3.5, -6.0, 9.0), 30.0, 1100, (0.42, 0.52, 0.88), look=(3.5, -14.0, 0.0))
def spot(name):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.spot_size = R(70); l.spot_blend = 0.9; l.shadow_soft_size = 0.4
    return link(bpy.data.objects.new(name, l))
KEY, RIM, FILL, RIM2 = spot("Key"), spot("Rim"), spot("Fill"), spot("Rim2")
CAM_FILL = mc.point_light((0, 0, -50), energy=0, color=mc.srgb((0.75, 0.82, 1.0)), name="CamFill", size=1.5)
def cam_fill(n, loc, e):
    CAM_FILL.location = loc; CAM_FILL.keyframe_insert("location", frame=S(n)); CAM_FILL.keyframe_insert("location", frame=E(n)); lkey(CAM_FILL, S(n), e)
    lkey(CAM_FILL, E(n), e)
    nxt = E(n) + 1
    if nxt < TOTAL:
        lkey(CAM_FILL, nxt, 0.0)
SET_LIGHT = {
    "R": {"key": ((1.0, 0.74, 0.48), 55), "rim": ((0.55, 0.7, 1.0), 150), "fill": ((0.4, 0.48, 0.7), 16)},
    "V": {"key": ((0.75, 0.82, 1.0), 70), "rim": ((1.0, 0.7, 0.4), 60), "fill": ((0.4, 0.48, 0.7), 20)},
    "C": {"key": ((1.0, 0.78, 0.55), 60), "rim": ((0.7, 0.8, 1.0), 120), "fill": ((0.5, 0.52, 0.72), 22)},
}
def _rot2(v, deg):
    c, s = math.cos(R(deg)), math.sin(R(deg))
    return V((v.x * c - v.y * s, v.x * s + v.y * c, 0))
def _aim(o, loc, tgt):
    o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
def shot_lights(n, subj, cam_loc, side=1, kmul=1.0, rmul=1.0, fmul=1.0, subj2=None, r2mul=0.0, dist=2.1):
    f0 = S(n)
    L_ = SET_LIGHT[SET_OF[n]]
    subj = V(subj); d = V(cam_loc) - subj; d.z = 0; d.normalize()
    k_loc = subj + _rot2(d, side * 40) * dist + V((0, 0, 0.7))
    r_loc = subj + _rot2(-d, -side * 30) * 1.9 + V((0, 0, 1.2))
    f_loc = subj + _rot2(d, -side * 35) * 2.4 + V((0, 0, 0.2))
    for o, loc, (col, e), mul in ((KEY, k_loc, L_["key"], kmul), (RIM, r_loc, L_["rim"], rmul), (FILL, f_loc, L_["fill"], fmul)):
        _aim(o, loc, subj)
        o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
        o.data.color = mc.srgb(col); o.data.energy = e * mul
        o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
    if subj2 is not None and r2mul > 0:
        s2 = V(subj2); d2 = V(cam_loc) - s2; d2.z = 0; d2.normalize()
        _aim(RIM2, s2 + _rot2(-d2, side * 25) * 1.8 + V((0, 0, 1.3)), s2)
        RIM2.data.color = mc.srgb(L_["rim"][0]); RIM2.data.energy = L_["rim"][1] * r2mul
    else:
        RIM2.data.energy = 0
    RIM2.keyframe_insert("location", frame=f0); RIM2.keyframe_insert("rotation_euler", frame=f0)
    RIM2.data.keyframe_insert("energy", frame=f0); RIM2.data.keyframe_insert("color", frame=f0)

# ================================================================== camera + compositor
cam = mc.camera(lens=24)
cam.data.clip_start = 0.03
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36.0
INTERP = {}
CK_LOG = []
def ck(f, loc, look, lens=None, interp="BEZIER"):
    CK_LOG.append((f, tuple(V(loc)), tuple(V(look)), lens))
    prev = cam.rotation_euler.copy()
    cam.location = loc
    q = (V(look) - V(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", prev)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    INTERP[f] = interp
CAMS = {}
def shot(n, a, la, b=None, lb=None, lens0=24, lens1=None, interp="BEZIER"):
    f0, f1 = S(n), E(n)
    ck(f0, a, la, lens0, interp); ck(f1, b or a, lb or la, lens1 or lens0, interp)
    CAMS[n] = (V(a), V(la), lens0)
def fcam(center, az, H, lens=24, dz=0.0, look_dz=0.0):
    """camera on azimuth az (deg, from the subject toward the camera) at the distance where a frame H metres tall fits."""
    d = H * lens / 36.0
    c = V(center)
    return c + V((math.cos(R(az)) * d, math.sin(R(az)) * d, dz)), c + V((0, 0, look_dz))
def push(a, la, k):
    """camera moved a fraction k toward its look point (slow push-in end key)."""
    return V(a).lerp(V(la), k), V(la)
SHAKES = []
SHUTTER = {}      # per-frame motion-blur shutter overrides (default 0.3)
def shake(f, n=4, amt=0.04):
    SHAKES.append((f, f + n, amt))

sc.use_nodes = True
cnt = sc.node_tree; cnt.nodes.clear()
sc.view_layers[0].use_pass_mist = True
rl = cnt.nodes.new("CompositorNodeRLayers")
FOG_RGB = cnt.nodes.new("CompositorNodeRGB")
FOG_AMT = cnt.nodes.new("CompositorNodeValue")
fm = cnt.nodes.new("CompositorNodeMath"); fm.operation = "MULTIPLY"
cnt.links.new(rl.outputs["Mist"], fm.inputs[0]); cnt.links.new(FOG_AMT.outputs[0], fm.inputs[1])
fogmix = cnt.nodes.new("CompositorNodeMixRGB")
cnt.links.new(fm.outputs[0], fogmix.inputs[0]); cnt.links.new(rl.outputs["Image"], fogmix.inputs[1]); cnt.links.new(FOG_RGB.outputs[0], fogmix.inputs[2])
glare = cnt.nodes.new("CompositorNodeGlare"); glare.glare_type = "FOG_GLOW"; glare.quality = "MEDIUM"; glare.threshold = 0.85; glare.size = 7; glare.mix = -0.62
cnt.links.new(fogmix.outputs[0], glare.inputs[0])
GRADE = cnt.nodes.new("CompositorNodeColorBalance"); GRADE.correction_method = "LIFT_GAMMA_GAIN"
cnt.links.new(glare.outputs[0], GRADE.inputs[1])
ell = cnt.nodes.new("CompositorNodeEllipseMask"); ell.width = 0.95; ell.height = 0.9
blur = cnt.nodes.new("CompositorNodeBlur"); blur.use_relative = True; blur.factor_x = 22; blur.factor_y = 22; blur.filter_type = "GAUSS"
cnt.links.new(ell.outputs[0], blur.inputs[0])
vig = cnt.nodes.new("CompositorNodeMixRGB"); vig.blend_type = "MULTIPLY"; vig.inputs[0].default_value = 0.4
cnt.links.new(GRADE.outputs[0], vig.inputs[1]); cnt.links.new(blur.outputs[0], vig.inputs[2])
comp = cnt.nodes.new("CompositorNodeComposite")
cnt.links.new(vig.outputs[0], comp.inputs[0])
FOGS = {"R": ((0.07, 0.085, 0.13), 0.42), "V": ((0.07, 0.085, 0.13), 0.5), "C": ((0.06, 0.08, 0.16), 0.3)}
GAINS = {"R": (0.96, 1.0, 1.08), "V": (0.96, 1.0, 1.08), "C": (1.06, 1.0, 0.95)}
def fog_key(f, set_):
    col, amt = FOGS[set_]
    FOG_RGB.outputs[0].default_value = (*mc.srgb(col), 1); FOG_RGB.outputs[0].keyframe_insert("default_value", frame=f)
    FOG_AMT.outputs[0].default_value = amt; FOG_AMT.outputs[0].keyframe_insert("default_value", frame=f)
    GRADE.gain = GAINS[set_]; GRADE.keyframe_insert("gain", frame=f)
for n, _ in SHOT_LIST:
    fog_key(S(n), SET_OF[n])
