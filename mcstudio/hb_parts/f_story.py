
# ================================================================== v5 STORY (fixes every item of hb3/v4_defects.md)
# Geometry: Herobrine sits on the north chair (3,1) facing south; the 0.6 cake on (3,0). v5 rest pose = hands in his LAP under the table
# edge (no arm ever sticks out over the table); every gesture leaves the lap by a planned path (/workspace/work/hb5/plan.py: Dijkstra over
# an Euler grid, every pose >= 2 cm from table / cake / candle / chair backs) and the acting point (striker tip, fingertip, hand) is solved to
# its target (hb5/sol3.py).
HEAD_C = V((3.0, 0.845, 1.69))
FACE_C = V((3.0, 0.605, 1.66))
FLAME_C = V((3.0, 0.0, WICK_Z + 0.045))           # v5c: 0.42 cake + 0.5 candle (wick 1.429)
WICK = V((3.0, 0.0, WICK_Z))
BREAD_POS = V((2.37, 0.23, 1.0 + 0.012))          # in front of his right hand, west of the cake
ROCKET_POS = V((2.37, 0.23, 1.0))
CAT_TABLE = V((4.25, 0.05, 1.17)); CAT_YAW = 180   # v5c: the cat sits at the table's far EAST end, facing the lens (on the west end it was a low-left foreground block in relight/sing2; nearer the front it sat in front of the joy/poppy lenses)   # v5: on the table's west end, by the baby, facing him (tail over the south edge)  # v5: the cat sits on the table's east end (off every poppy / face line)
GOLEM_SIDE = V((5.1, 2.2, 0.0)); GOLEM_YAW = -45    # v5: the golem stands at his LEFT side (not looming behind his head)
G_GIVE = (-70, 0, 26)                              # golem right hand ~(4.10, 1.12, 1.56): the poppy offered at his chest height
G_PATH = [(-22, 0, -6), (-95, 0, -6)]              # straight up first, then in (clears the empty chair's back; fk-checked)
L_TAKE = (20, -110, -5)                            # his left hand up to (3.90, 0.99, 1.58)
L_HOLD = (-40, -100, 0)                            # poppy held up out front-left at shoulder height (3.78, 0.40, 1.46)
L_PLACE_PATH = [(-30, -30, 30), (-45, -45, 45), (-90, -30, 45)]
L_PLACE = (-82, 0, 24)                             # left hand over the table at (3.63, 0.23, 1.20): lays the poppy down
A_REST = (-14, 0, 0); A_TL = (-14, 0, 0)           # v5: hands in the lap (7 cm under the table edge)
B_REST = (0, 0, 0)
UP_R = [(-15, 60, 0), (-30, 75, 0)]                # out of the lap (planned, v5c aplan for the lower wick)
STRIKE_PATH = UP_R + [(-75, 60, 0), (-105, 45, 5)]     # v5c: up beside the cake first, then in at wick height (the held flint cleared the cake corner by < 1 cm)
A_STRIKE = (-102, 0, 24); B_STRIKE = (4, 0, 0)    # v5c: striker tip 1.7 cm from the lower wick (sparks spawn there)
STRIKE_TIP = V((2.963, 0.015, 1.46))
PINCH_PATH = list(UP_R)
A_PINCH = (-118, 60, 0); B_PINCH = (8, 0, 0)       # v5c: fingertip on the lower flame (3.02, 0.0, 1.47)
CLOCK_PATH = [(-30, 30, -30), (-45, 45, -45), (-60, 45, -45), (-75, 45, -30)]
A_CLOCK = (-86, 30, -6)                            # hand (2.56, 0.20, 1.33): clock held low in front of his chest
PICK_PATH = [(-30, 30, -30), (-45, 45, -45), (-90, 30, -45)]
A_PICK = (-82, 0, -24); B_PICK = (4, 0, 0)         # hand 17 cm over the bread / rocket spot
A_EAT = (-106, 0, -18)                             # bread held up before his mouth (MC eating pose)
BACK_PATH = [(-75, 45, -30), (-60, 45, -45), (-45, 45, -45), (-15, 15, -15)]
def hero_arm(f, arm, body=None, head=None, arm_l=None):
    kw = {"arm_r": arm}
    if body is not None: kw["body"] = body
    if head is not None: kw["head"] = head
    if arm_l is not None: kw["arm_l"] = arm_l
    hero.key(f, **kw)
def arm_path(f0, f1, path, end, body_end=B_REST, arm="arm_r", start=None):
    """keys the arm along the planned polyline (start -> waypoints -> end), DENSE keys every 2 frames with an ease-in-out on the
    arc length, so the Bezier curves can't leave the checked (linear) path."""
    pts_ = ([start] if start is not None else []) + list(path) + [end]
    if start is None:
        pts_ = [pts_[0]] + pts_
    seg = [sum(abs(a - b) for a, b in zip(p_, q_)) for p_, q_ in zip(pts_[:-1], pts_[1:])]
    tot = sum(seg) or 1.0
    for ff in range(f0, f1 + 1, 2):
        u = (ff - f0) / max(1, f1 - f0); u = u * u * (3 - 2 * u); d_ = u * tot
        k_ = 0
        while k_ < len(seg) - 1 and d_ > seg[k_]:
            d_ -= seg[k_]; k_ += 1
        t_ = d_ / seg[k_] if seg[k_] else 1.0
        a_ = tuple(pts_[k_][i] * (1 - t_) + pts_[k_ + 1][i] * t_ for i in range(3))
        if ff > f0 or start is not None:
            hero.key(ff, **{arm: a_})
    hero.key(f1, **{arm: end}); hero.key(f1, body=body_end)
def key_light(n, loc, tgt, energy, color, o=None):
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
def hfcam(center, az, H, lens, dz=0.0):
    return fcam(V(center), az, H, lens, dz=dz)
def face_fill(n, cam_loc, e, up=0.6):
    """v5: soft cold fill from the lens side for every face shot (phone brightness, faces never read by the eyes alone)."""
    cam_fill(n, V(cam_loc) + V((0, 0, up)), e)

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=0); sit_pose(hero, 0, body=B_REST, head=(6, 0, 0), arm_r=A_REST, arm_l=A_TL)
face(0, None); eyes(0, 3.0); eyeglow(0, 1.2)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(-0.85, -13.5, 0), yaw=180)
root(vA, 0, loc=(-9, -13.6, 0), yaw=180); root(vB, 0, loc=(8, -12.85, 0), yaw=180); root(vC, 0, loc=(16, -12.75, 0), yaw=180)
root(cat, 0, loc=(15.9, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(3.5, -7.0, 0), yaw=180); root(llama1, 0, loc=(2.72, -8.2, 0), yaw=180); root(llama2, 0, loc=(4.2, -8.7, 0), yaw=180)
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True)
hide(RAIN2, 0, True)
lkey(TABLE_POOL, 0, 0.0)
hide(BREAD_T, 0, True)
EVENTS.append((0, "rain_start", None))

# ---------------- 1 HOOK (1.8 s): the hand is already moving at frame 0: spark at the wick f8, flame f10; he looks at the lone flame
f = S("hook")
show_item(FLINT, f, E("hook"))
hero.key(f, body=B_REST, head=(4, 0, -6))
arm_path(f, f + 8, STRIKE_PATH[2:], A_STRIKE, body_end=B_STRIKE, start=UP_R[1])
hero.key(f + 8, head=(14, 0, -2))
sparks(f + 8, STRIKE_TIP, n=16)
EVENTS.append((f + 8, "ignite", {"x": 3}))
candle(3, f + 10, True)
lkey(TABLE_POOL, f + 9, 0.0); lkey(TABLE_POOL, f + 16, 30.0)
hero.key(f + 14, arm_r=A_STRIKE, body=B_STRIKE)
arm_path(f + 16, f + 34, list(reversed(STRIKE_PATH)), A_REST, start=A_STRIKE)
hero.key(f + 20, head=(16, 0, 0)); hero.key(E("hook"), head=(15, 0, 0))     # looks down at the lone flame
HKA, HKL = hfcam((2.85, 0.45, 1.45), 265, 3.2, 30, dz=1.4)          # (hb5/camsearch.py: cake <= 33 %, face centred, hand + wick in frame)
shot("hook", HKA, HKL, *push(HKA, HKL, 0.04), lens0=30)
shot_lights("hook", HEAD_C, HKA, side=1, kmul=0.35, rmul=0.7, fmul=0.4)
face_fill("hook", HKA, 35)

# ---------------- 2 WIDE (1.4 s): high front 3/4: one table in the rain, four EMPTY chairs, his face; he looks over to the village
f = S("wide")
hide(FLINT, f, True)
WA, WL = hfcam((3.0, 0.4, 0.9), 300, 5.6, 24, dz=3.6)
shot("wide", WA, WL, *push(WA, WL, 0.03), lens0=24)
shot_lights("wide", HEAD_C, WA, side=1, kmul=1.0, rmul=1.0, fmul=0.8, dist=2.4)
face_fill("wide", WA, 160)
lkey(TABLE_POOL, f, 32)
hero.key(f, head=(15, 0, 0), arm_r=A_REST, body=B_REST)
hero.key(f + 14, head=(2, 0, 10)); hero.key(f + 24, head=(-2, 0, 34))     # lifts his eyes to the houses across the river (south-east)
hero.key(E("wide"), head=(-2, 0, 35))

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks at him, turns away, SLAPS the shutter shut
def window_villager(r_, n, wx, look_yaw, t_look, t_away, z=0.0):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -12.78, z), yaw=180)          # flush in the opening (v5: was 0.26 m deeper -> half hidden by the reveal)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 20, 5, 20)
SH1_L = V((6.0, -12.3, 1.62)); SH1_A = SH1_L + V((0.24, 0.97, 0)).normalized() * 6.0 + V((0, 0, 0.15))   # east of the normal: the leaf folds in from the west
shot("shut1", SH1_A, SH1_L, SH1_A + V((-0.04, -0.12, 0)), SH1_L, lens0=80)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((6.25, -9.9, 1.95)), SH1_L + V((0, -0.3, 0)), 140, (0.85, 0.9, 1.0))
shutter("H3_6", f + 27)

# ---------------- 3b SHUT2 (1.1 s): a wider 3/4 of H4 (window + door): villager C glances, turns away, shuts its window too
f = S("shut2")
window_villager(vC, "shut2", 14.0, 26, 4, 15)
SH2_L = V((14.6, -12.2, 1.45)); SH2_A = SH2_L + V((-0.36, 0.93, 0)).normalized() * 6.6 + V((0, 0, 0.45))
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.05, -0.08, 0)), SH2_L, lens0=40)
shot_lights("shut2", V((14.0, -12.45, 1.6)), SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((13.6, -9.8, 1.95)), V((14.0, -12.6, 1.5)), 150, (0.85, 0.9, 1.0))
cam_fill("shut2", V((14.3, -9.6, 3.0)), 180)
shutter("H4_14", f + 21)

# ---------------- 4 CLOCK (2.2 s, U-A): the clock is already in his hand at the cut; held LOW in front of his chest; he looks DOWN at it,
# the hands spin, then he lifts his head and looks at the empty road
f = S("clock")
hide(vC, f, True)
face(f, "sad"); eyes(f, 2.6); eyeglow(f, 0.9)
hero.key(f, body=B_REST, head=(26, 0, -16))
arm_path(f, f + 10, CLOCK_PATH[2:], A_CLOCK, start=CLOCK_PATH[1])
hero.key(f + 12, head=(32, 0, -24))                               # glances down at it
hero.key(f + 40, head=(31, 0, -23))
hero.key(f + 52, head=(-2, 0, 6), arm_r=(-84, 30, -6))            # lifts his head: looks down the empty road
hero.key(E("clock"), head=(-3, 0, 7), arm_r=(-84, 30, -6))
for q, o in enumerate(CLOCKS):
    hide(o, 0, True)
step_ = 3
for k, ff in enumerate(range(f, E("clock") + 1, step_)):
    q = k % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
hide(RAIN2, f + 30, False)
EVENTS.append((f + 30, "rain_heavy", None))
CKA, CKL = hfcam((2.74, 0.40, 1.45), 248, 3.3, 40, dz=1.35)      # v5c: a touch wider + gentler push: cake <= 27 %
shot("clock", CKA, CKL, *push(CKA, CKL, 0.03), lens0=40)
shot_lights("clock", HEAD_C, CKA, side=-1, kmul=1.0, rmul=1.1)
face_fill("clock", CKA, 40)

# ---------------- 5 TRADER (1.7 s, his POV over the candle): a wandering trader and his two llamas are already coming up the path
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
face(f, None)
hero.key(f, head=(-3, 0, 7), body=B_REST)
arm_path(f, f + 12, list(reversed(CLOCK_PATH)), A_REST, start=A_CLOCK)       # puts the clock away (empty hand after the cut)
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
TR_STOP = V((3.55, -3.2, 0))
walk(trader, f, f + 34, (3.45, -6.6, 0), TR_STOP, yaw=180, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 36, (2.72, -8.2, 0), (2.68, -4.7, 0), yaw=180)     # v5c: both llamas stop inside the frame
quad_walk(llama2, f, f + 38, (4.2, -8.7, 0), (4.32, -4.8, 0), yaw=180)
TR_YAW = near(180, yaw_to(TR_STOP, HEAD_C))
root(trader, f + 36, loc=TR_STOP, yaw=TR_YAW)
trader.key(f + 34, head=(0, 0, 0)); trader.key(f + 42, head=(-12, 0, 0))    # stops and looks up at him
trader.key(E("trader"), head=(-12, 0, 0))
TA_ = V((3.3, 0.45, 1.95)); TL_ = V((3.5, -4.6, 1.25))           # v5c: 32 mm: the trader whole, both llamas inside the frame
shot("trader", TA_, TL_, TA_ + V((0, -0.08, 0)), TL_, lens0=32)
shot_lights("trader", V((3.55, -3.2, 1.5)), TA_, side=-1, kmul=1.4, rmul=1.0, dist=2.2)

# ---------------- 6 UNEASY (1.1 s): the trader looks at him, at the lone cake, glances away: uneasy (the motive for leaving)
f = S("uneasy")
trader.key(f, head=(-12, 0, 0))
trader.key(f + 8, head=(10, 0, 8))                                # down at the cake
trader.key(f + 16, head=(-10, 0, 0))                              # back at him
trader.key(f + 24, head=(4, 0, -38)); trader.key(E("uneasy"), head=(4, 0, -40))   # looks away
root(trader, f + 20, loc=TR_STOP, yaw=TR_YAW); root(trader, E("uneasy"), loc=TR_STOP + V((0.05, -0.08, 0)), yaw=TR_YAW - 6)  # a half step back
llama1.key(f, head=(0, 0, 0)); llama2.key(f, head=(0, 0, 0))
UNA, UNL = V((2.45, -1.2, 1.85)), V((3.55, -3.3, 1.5))
shot("uneasy", UNA, UNL, *push(UNA, UNL, 0.05), lens0=40)
shot_lights("uneasy", TR_STOP + V((0, 0, 1.6)), UNA, side=1, kmul=1.4, rmul=1.0)

# ---------------- 7 HOPE (1.0 s, close-up): a guest? brows rise (closed mouth), the eyes brighten
f = S("hope")
face(f, None); face(f + 8, "soft")
eyes(f, 2.6); eyes(f + 12, 3.4); eyeglow(f + 12, 1.2)
hero.key(f, head=(-3, 0, 7), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 12, head=(-8, 0, 10)); hero.key(E("hope"), head=(-9, 0, 11))
HPA, HPL = hfcam((3.02, 0.70, 1.81), 300, 1.35, 70, dz=0.35)    # v5c: framed 5 cm higher: no cake strip at the bottom edge
shot("hope", HPA, HPL, *push(HPA, HPL, 0.06), lens0=70)
shot_lights("hope", HEAD_C, HPA, side=1, kmul=1.0, rmul=1.0)
face_fill("hope", HPA, 25)

# ---------------- 8 VANISH (2.2 s): he lifts an invisibility potion to his chest, looks at it, drinks with his head tipped back
# (the bottle beside the snout), FADES out over 12 frames; small grey effect swirls rise from the empty spot; the llamas look at the air
f = S("vanish")
show_item(POTION, f + 2, f + 40); show_item(POTION_L, f + 2, f + 40)
okey(T_SOCK, f, loc=V((2.0, -3.2, -3.0)) * P); okey(T_SOCK, f + 16, loc=V((2.0, -3.2, -3.0)) * P)
okey(T_SOCK, f + 22, loc=V((3.0, -4.6, 2.5)) * P); okey(T_SOCK, f + 36, loc=V((3.0, -4.6, 2.5)) * P)   # up beside the snout
okey(T_SOCK, f + 40, loc=V((2.0, -3.2, -3.0)) * P)
okey(T_SOCK, f, rot=(0, 0, 0)); okey(T_SOCK, f + 16, rot=(0, 0, 0)); okey(T_SOCK, f + 22, rot=(0, -40, 0)); okey(T_SOCK, f + 36, rot=(0, -40, 0))
trader.key(f, head=(4, 0, -40), arms=(-43, 0, 0))
trader.key(f + 6, arms=(-48, 0, 0), head=(14, 0, -6))                     # lifts the bottle, looks down at it
trader.key(f + 14, head=(-10, 0, 0))                                      # one more look at him
trader.key(f + 20, arms=(-50, 0, 0), head=(-26, 0, 0))                    # tips his head back (arm bar stays on the body)
trader.key(f + 36, arms=(-50, 0, 0), head=(-28, 0, 0))
trader.key(f + 40, arms=(-44, 0, 0), head=(-6, 0, 0))
EVENTS.append((f + 22, "drink", None))
_mouth = TR_STOP + V((0.1, 0.25, 1.45))
for q, fq in enumerate((f + 24, f + 28, f + 32)):
    burst(fq, _mouth, 4, DRINK_MAT, spread=0.25, up=0.6, size=0.025, life=10, gravity=6.0, floor=0.0, seed=fq)
swirl(f + 30, TR_STOP + V((0, 0, 0.2)), n=7, dur=30, r=0.34, h=1.9, size=0.09)
trader_fade(f + 34, f + 46)
swirl(f + 48, TR_STOP + V((0, 0, 0.1)), n=5, dur=26, r=0.26, h=1.6, size=0.09)
hide(trader, f + 47, True)
EVENTS.append((f + 36, "vanish", None))
llama1.key(f + 44, head=(0, 0, 0)); llama1.key(f + 52, head=(10, 0, 28))
llama2.key(f + 46, head=(0, 0, 0)); llama2.key(f + 54, head=(6, 0, -24))
VA_, VL_ = V((2.7, -1.35, 1.8)), V((3.55, -3.3, 1.35))
shot("vanish", VA_, VL_, VA_ + V((0.03, -0.05, 0)), VL_, lens0=32)
shot_lights("vanish", TR_STOP + V((0, 0, 1.6)), VA_, side=1, kmul=1.4, rmul=1.0)

# ---------------- 9 SAD (1.7 s, close-up): his head sinks, the brows fall, the glow dims; the camera tilts down WITH the head
f = S("sad")
hide(llama1, f, True); hide(llama2, f, True)
face(f, "soft"); face(f + 12, "sad")
eyes(f, 3.4); eyes(f + 30, 2.0); eyeglow(f, 1.2); eyeglow(f + 30, 0.6)
hero.key(f, head=(-9, 0, 11), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 12, head=(-6, 0, 9))
hero.key(f + 36, head=(18, 0, 0))
hero.key(E("sad"), head=(19, 0, 0))
SDA, SDL = hfcam((3.0, 0.70, 1.86), 300, 1.3, 85, dz=0.3)        # v5c: higher + a smaller tilt: the cake stays below the frame
shot("sad", SDA, SDL, SDA + V((0, 0, -0.06)), SDL + V((0, -0.04, -0.06)), lens0=85)
shot_lights("sad", HEAD_C, SDA, side=-1, kmul=0.9, rmul=1.0)
face_fill("sad", SDA, 22)

# ---------------- 10 SNUFF (1.9 s, medium on his acting side): his hand comes in and PINCHES the wick: the flame dies at the touch, smoke
f = S("snuff")
hero.key(f, head=(19, 0, 0), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 6, head=(12, 0, -4))                                  # looks at the flame
arm_path(f + 8, f + 26, PINCH_PATH, A_PINCH, body_end=B_PINCH, start=A_REST)
hero.key(f + 8, body=B_REST); hero.key(f + 22, body=B_REST)                # leans in only for the last frames (planned at body 0)
hero.key(f + 30, arm_r=A_PINCH, body=B_PINCH, head=(14, 0, -3))
candle(3, f + 28, False, snd="extinguish"); smoke(f + 28, WICK + V((0, 0, 0.06)), n=6, size=0.18)
lkey(TABLE_POOL, f + 27, 30.0); lkey(TABLE_POOL, f + 29, 6.0)
arm_path(f + 34, f + 50, list(reversed(PINCH_PATH)), A_REST, start=A_PINCH)
hero.key(f + 34, body=B_PINCH); hero.key(f + 38, body=B_REST)
hero.key(f + 50, head=(20, 0, 0)); hero.key(E("snuff"), head=(21, 0, 0))
SNA, SNL = hfcam((2.9, 0.4, 1.45), 258, 3.2, 32, dz=1.4)
shot("snuff", SNA, SNL, *push(SNA, SNL, 0.04), lens0=32)
shot_lights("snuff", HEAD_C, SNA, side=1, kmul=0.8, rmul=1.0, fmul=0.8)
face_fill("snuff", SNA, 45)

# ---------------- 11 WINDOW (1.1 s): across the river a baby villager watches from the H2 window; the light on the hill went out; it
# turns away from the window (it's going to him)
f = S("window")
hide(baby, f, False); rest(baby, f); hide(BREAD_B, f, True)
snap(baby, f, loc=(1.0, -12.85, 1.0), yaw=180)
baby.key(f, head=(-6, 0, 0)); baby.key(f + 10, head=(-8, 0, 6)); baby.key(f + 18, head=(-8, 0, 6))
root(baby, f + 22, loc=(1.0, -12.85, 1.0), yaw=180); root(baby, f + 28, loc=(1.0, -12.9, 1.0), yaw=90)   # turns away inside
baby.key(f + 28, head=(0, 0, 0))
hide(baby, E("window") + 1, True)
WNL = V((1.0, -12.3, 1.78)); WNA = WNL + V((0.22, 0.975, 0)).normalized() * 5.6 + V((0, 0, 0.2))
shot("window", WNA, WNL, WNA + V((0, -0.1, 0)), WNL, lens0=85)
shot_lights("window", WNL, WNA, side=1, kmul=0.0, rmul=0.5, fmul=0.6, dist=1.4)
# v5c: the 70 deg key from outside blew out the plank wall above the window; the baby's key is now a small soft area light INSIDE the
# window reveal, 0.3 m in front of its face (the outer wall face is behind the light, so it stays unlit)
WINKEY = area("WinKey", (1.0, -12.42, 1.74), 0.22, 0.0, (0.88, 0.92, 1.0), look=(1.0, -12.72, 1.9))
lkey(WINKEY, 0, 0.0); lkey(WINKEY, S("window"), 1.8); lkey(WINKEY, E("window") + 1, 0.0)
face_fill("window", WNA, 60, up=0.3)
lkey(INTERIOR["H2"], f, 180)

# ---------------- 12 DOOR (1.2 s): the door of H2 opens; the baby steps out into the rain holding a loaf of bread
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("bread") + 40)
snap(baby, f, loc=(-0.85, -13.3, 0), yaw=180); rest(baby, f)
door("H2", f + 2, True, dur=7)
walk(baby, f + 10, E("door"), (-0.85, -13.3, 0), (-0.85, -11.4, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-72, 0, 0))
lkey(INTERIOR["H2"], f + 2, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((-0.25, -7.6, 1.35)), V((-1.0, -12.1, 0.95))
shot("door", DRA, DRL, DRA + V((0.0, -0.12, 0)), DRL, lens0=42)
shot_lights("door", V((-1.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)
key_light("door", V((-0.2, -9.6, 1.6)), V((-1.0, -12.0, 0.7)), 170, (1.0, 0.82, 0.6), o=FILL)

# ---------------- 13 RUN (1.3 s): the baby runs over the bridge through the rain, the bread held out in front
f = S("run")
snap(baby, f, loc=(3.5, -10.6, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.6, 0), (3.5, -5.6, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-72, 0, 0)); baby.key(E("run"), arms=(-72, 0, 0))
RNA, RNL = V((3.25, -3.9, 1.05)), V((3.5, -8.5, 0.8))
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -6.6, 0.7)), lens0=30)
shot_lights("run", V((3.5, -7.5, 0.7)), RNA, side=1, kmul=6.0, rmul=1.8, fmul=3.0, dist=1.8)
key_light("run", V((5.2, -6.2, 3.6)), V((3.5, -8.4, 0.3)), 1400, (0.78, 0.85, 1.0), o=FILL)
face_fill("run", RNA, 160, up=0.9)
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST)

# ---------------- 14 BREAD (2.3 s): the baby comes round the table end into frame (whole body), stops beside the chair, looks at him,
# tosses the bread: it lands and slides to a stop right in front of HIS hand; the baby hops onto the chair beside him
f = S("bread")
BB0, BB1, BB2 = V((-0.15, -1.7, 0)), V((-0.15, 0.92, 0)), V((0.78, 0.92, 0))   # v5c: rounds the table end 25 cm tighter (stays in the panning frame)
snap(baby, f, loc=BB0, yaw=180)
walk(baby, f, f + 16, BB0, BB1, period=8, amp=34, arms=False, bob=0.04)
root(baby, f + 18, loc=BB1, yaw=near(180, 90))
walk(baby, f + 18, f + 26, BB1, BB2, yaw=near(180, 90), period=8, amp=30, arms=False, bob=0.03)
_yh = near(90, yaw_to(BB2, HEAD_C)); _yb = near(_yh, yaw_to(BB2, BREAD_POS))
root(baby, f + 29, loc=BB2, yaw=_yh)
baby.key(f, arms=(-72, 0, 0)); baby.key(f + 26, arms=(-72, 0, 0), head=(0, 0, 0))
baby.key(f + 30, head=(-24, 0, 0)); baby.key(f + 38, head=(-22, 0, 4))      # looks at him (he doesn't look up)
root(baby, f + 38, loc=BB2, yaw=_yh); root(baby, f + 42, loc=BB2, yaw=_yb)
baby.key(f + 41, arms=(-80, 0, 0), head=(-10, 0, 0))
baby.key(f + 45, arms=(-125, 0, 0), head=(-16, 0, 0))
baby.key(f + 47, arms=(-140, 0, 0))
B_REL = f + 46
okey(B_SOCK, f + 24, loc=(0, -0.72, 1.12)); okey(B_SOCK, f + 27, loc=(-0.3, -0.72, 1.4))   # v5b: beside the chair the loaf lifts above the seat and in from the chair back
hide(BREAD_B, B_REL + 1, True); hide(BREAD_T, B_REL + 1, False)
_b0 = BB2 + V((0.3, -0.12, 1.08)); _land = BREAD_POS + V((-0.16, 0.03, 0)); _ap = (_b0 + _land) / 2 + V((0, 0, 0.35))
for k in range(0, 9):
    t = k / 8
    p = _b0 * (1 - t) ** 2 + _ap * 2 * t * (1 - t) + _land * t * t
    okey(BREAD_T, B_REL + 1 + k, loc=p, rot=(90 * t + 40 * (1 - t), 0, 90 + 160 * (1 - t)), scale=(1.55, 1.55, 1.55))
okey(BREAD_T, B_REL + 12, loc=BREAD_POS, rot=(90, 0, 90), scale=(1.15, 1.15, 1.15))
okey(BREAD_T, E("bread"), scale=(1.15, 1.15, 1.15)); okey(BREAD_T, E("bread") + 1, scale=(1, 1, 1)); okey(BREAD_T, S("eat") + 13, scale=(1, 1, 1))                    # slides to a stop in front of his hand
EVENTS.append((B_REL + 1, "throw", None)); EVENTS.append((B_REL + 9, "place", None))
burst(B_REL + 9, _land + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 50, arms=(-43, 0, 0), head=(-10, 0, 0))
_y0 = near(_yb, 90); _y1 = near(_y0, 0)
BABY_HOP = V((BABY_SEAT.x, BABY_SEAT.y, 0.5))           # v5: hops UP onto the chair step and stands there (legs never cross the table)
root(baby, f + 48, loc=BB2, yaw=_yb); root(baby, f + 52, loc=BB2, yaw=_y1)
stand_pose(baby, f + 52)
for k in range(0, 9, 2):
    t = k / 8
    p = BB2.lerp(BABY_HOP, t); p.z = BB2.z * (1 - t) + BABY_HOP.z * t + 4 * 0.35 * t * (1 - t)
    root(baby, f + 54 + k, loc=p, yaw=_y1)
baby.key(f + 54, leg_r=(-14, 0, 0), leg_l=(12, 0, 0), arms=(-43, 0, 0)); baby.key(f + 62, leg_r=(0, 0, 0), leg_l=(0, 0, 0))
root(baby, E("bread"), loc=BABY_HOP, yaw=_y1)
baby.key(f + 64, head=(-14, 0, 20)); baby.key(E("bread"), head=(-16, 0, 26))
EVENTS.append((f + 62, "land", {"rig": "Baby"}))
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST); hero.key(E("bread"), head=(21, 0, 0), body=(0, 0, 0))
# v5c: the camera follows the baby round the table end, then pans right onto both (Herobrine was cut at the right edge at 92-95 %)
_BRK = [(f, (-0.2, -0.6, 0.95), 290), (f + 14, (0.3, 0.3, 0.95), 276), (f + 30, (2.0, 0.5, 0.95), 262)]   # (az swings 290 -> 262: the lens path stays clear of the lantern post at (-1, -3))
for _fk, _c, _az in _BRK:
    _a, _l = hfcam(_c, _az, 5.6, 24, dz=2.4); ck(_fk, _a, _l, 24)
BRA, BRL = hfcam(_BRK[-1][1], 262, 5.6, 24, dz=2.4)
ck(E("bread"), *push(BRA, BRL, 0.03), 24)
CAMS["bread"] = (BRA, BRL, 24); CAMS["bread_a"] = (hfcam(_BRK[0][1], 290, 5.6, 24, dz=2.4)) + (24,)
shot_lights("bread", V((1.12, 0.78, 0.9)), BRA, side=-1, kmul=2.2, rmul=1.0, subj2=HEAD_C, r2mul=0.7, dist=2.3)
key_light("bread", V((2.0, -1.2, 2.1)), V((1.2, 0.8, 0.9)), 110, (1.0, 0.8, 0.6), o=FILL)
face_fill("bread", BRA, 70)
lkey(TABLE_POOL, f, 12.0)

# ---------------- 15 LIFT (1.4 s): he slowly lifts his head: the bread in front of his hand; he turns to the baby; the brows soften
f = S("lift")
hide(RAIN2, f, True)
hero.key(f, head=(21, 0, 0), body=(0, 0, 0), arm_r=A_REST)
snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=6, arms=(-43, 0, 0), head=(-12, 0, 24))
hero.key(f + 6, head=(21, 0, 0))
hero.key(f + 18, head=(30, 0, -26))                                 # notices the bread in front of his hand
eyes(f + 16, 2.4)
hero.key(f + 26, head=(30, 0, -27))
hero.key(f + 38, head=(16, 0, -62))                                 # turns to the baby beside him
face(f + 30, "soft"); eyes(f + 32, 3.0); eyeglow(f + 32, 1.0)
hero.key(E("lift"), head=(15, 0, -63))
baby.key(f, head=(-12, 0, 24))
LFA, LFL = hfcam((2.6, 0.5, 1.45), 254, 2.16, 40, dz=1.0)        # v5c: same distance, framed higher: cake <= 27 %
shot("lift", LFA, LFL, *push(LFA, LFL, 0.03), lens0=40)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)
face_fill("lift", LFA, 40)

# ---------------- 16 EAT (1.9 s): he picks the bread up and takes a bite (crumbs, eating sound); looks at the baby: the gift paid off
f = S("eat")
hero.key(f, head=(15, 0, -63), arm_r=A_REST, body=B_REST)
hero.key(f + 4, head=(26, 0, -24))
arm_path(f + 4, f + 16, PICK_PATH, A_PICK, body_end=B_PICK, start=A_REST)
hide(BREAD_T, f + 13, True); hide(BREAD_H, 0, True); hide(BREAD_H, f + 13, False); hide(BREAD_BIT, 0, True)
EVENTS.append((f + 17, "pop_soft", None))
arm_path(f + 17, f + 24, [], A_EAT, start=A_PICK); hero.key(f + 24, head=(8, 0, -26))
for q, fq in enumerate((f + 26, f + 31, f + 36)):
    EVENTS.append((fq, "eat", None))
    burst(fq, V((2.48, 0.32, 1.48)), 5, CRUMB_MAT, spread=0.25, up=0.6, size=0.022, life=12, floor=1.0, seed=fq)
hide(BREAD_H, f + 37, True); hide(BREAD_BIT, f + 37, False)
okey(BREAD_BIT, 0, scale=(0.62, 1, 1))
face(f + 38, "smile"); eyes(f + 40, 2.2); eyeglow(f + 40, 0.8)
hero.key(f + 40, head=(10, 0, -58))                                 # ... smiles at the baby
arm_path(f + 44, E("eat"), [], A_PICK, start=A_EAT); hero.key(E("eat"), head=(10, 0, -60))
baby.key(f + 26, head=(-14, 0, 26)); baby.key(f + 42, head=(-18, -10, 28))
EAA, EAL = hfcam((2.55, 0.5, 1.38), 250, 3.0, 36, dz=1.25)
shot("eat", EAA, EAL, *push(EAA, EAL, 0.04), lens0=40)
shot_lights("eat", HEAD_C, EAA, side=-1, kmul=1.0, rmul=1.0, subj2=BABY_SEAT + V((0, 0, 1.0)), r2mul=0.5)
face_fill("eat", EAA, 45)

# ---------------- 17 BABYTILT (1.1 s): the baby looks up at him and tilts its big head; he smiles down at it
f = S("babytilt")
show_item(BREAD_BIT, f, E("babytilt")); hero.key(f, arm_r=A_PICK, head=(10, 0, -60))
hero.key(f + 12, arm_r=A_PICK); hide(BREAD_BIT, f + 14, True); hide(BREAD_T, f + 14, False)       # lays the rest of the loaf down
okey(BREAD_T, f + 14, loc=BREAD_POS, rot=(90, 0, 90), scale=(0.62, 1, 1))
arm_path(f + 14, E("babytilt"), [(-90, 30, -45), (-45, 45, -45), (-30, 30, -30)], A_REST, start=A_PICK)
baby.key(f, head=(-18, -10, 28)); baby.key(f + 10, head=(-20, -18, 30)); baby.key(E("babytilt"), head=(-20, -18, 30))
BTA, BTL = hfcam((2.3, 0.78, 1.45), 268, 2.8, 30, dz=1.2)
shot("babytilt", BTA, BTL, *push(BTA, BTL, 0.05), lens0=26)
shot_lights("babytilt", V((2.5, 0.8, 1.4)), BTA, side=1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.5)
face_fill("babytilt", BTA, 35)

# ---------------- 18 WATCH (1.2 s): the same H3 window: villager B opens his shutter again, sees the baby sitting with Herobrine, nods
f = S("watch")
hide(BREAD_BIT, f, True)
hide(vB, f, False); rest(vB, f); snap(vB, f, loc=(6.0, -12.86, 0), yaw=180)
shutter_open("H3_6", f + 2)
vB.key(f, head=(6, 0, -14)); vB.key(f + 8, head=(-4, 0, 14)); vB.key(f + 16, head=(-6, 0, 18))
vB.key(f + 20, head=(6, 0, 18)); vB.key(f + 24, head=(-4, 0, 18)); vB.key(f + 28, head=(4, 0, 16))   # nods
EVENTS.append((f + 22, "hmm", {"rig": "VillagerB"}))
shot("watch", SH1_A, SH1_L, SH1_A + V((-0.04, -0.16, 0)), SH1_L, lens0=80)
shot_lights("watch", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("watch", V((6.25, -9.9, 1.95)), SH1_L + V((0, -0.3, 0)), 150, (0.85, 0.9, 1.0))
hero.key(f, arm_r=A_REST)

# ---------------- 19 DOORS (1.2 s): H3's door opens and B steps out into the rain, looking up at the hill (3/4 from the east)
def door_step(r_, n, hn, p0, p1, d0, look_yaw, wd=4):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    okey(r_["arms"], f0 - 1, scale=(1, 1, 1)); okey(r_["arms"], f0, scale=(0.85, 1, 1)); okey(r_["arms"], E(n), scale=(0.85, 1, 1)); okey(r_["arms"], E(n) + 1, scale=(1, 1, 1))
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + wd, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (8.1, -12.9, 0), (8.1, -10.85, 0), 1, -24)
DSA, DSL = V((10.4, -8.2, 1.5)), V((8.1, -11.6, 1.15))
shot("doors", DSA, DSL, DSA + V((-0.06, -0.1, 0)), DSL, lens0=28)
shot_lights("doors", V((8.1, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)
cam_fill("doors", V((9.9, -8.9, 2.6)), 260)

# ---------------- 20 DOORSB (1.4 s): H4 (wider, from the north-west): the cat dashes out first and waits on the path; villager C follows
f = S("doorsB")
door_step(vC, "doorsB", "H4", (16.12, -13.8, 0), (16.12, -11.05, 0), 0, 30, wd=12)
hide(vB, f, True)
hide(cat, f, False)
CB0, CB1 = V((16.2, -12.42, 0.035)), V((17.4, -10.15, 0.035))      # east of the hinge (the open leaf is on the west)
CBA = V((16.2, -11.2, 0.035)); CBM = V((16.6, -10.0, 0.035))   # straight out of the doorway, then clear of the open leaf before it turns east (tail stays off the leaf)
snap(cat, f, loc=CB0, yaw=180); cat_pose(f, False)
root(cat, f + 4, loc=CB0, yaw=180)
quad_walk(cat, f + 4, f + 10, CB0, CBA, period=8, amp=34); quad_walk(cat, f + 10, f + 14, CBA, CBM, period=8, amp=34); quad_walk(cat, f + 16, f + 22, CBM, CB1, period=8, amp=34)   # turns on the spot at CBM (past the leaf tip)
root(cat, f + 22, loc=CB1); cat_pose(f + 22, False)
cat.key(f + 24, head=(0, 0, 0)); cat.key(f + 32, head=(-10, 0, 30))
EVENTS.append((f + 12, "meow", None))
DBA, DBL = V((18.9, -7.5, 1.9)), V((16.3, -11.6, 0.95))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.1, 0)), DBL, lens0=28)
shot_lights("doorsB", V((16.0, -11.0, 1.3)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)
cam_fill("doorsB", V((18.5, -8.2, 2.8)), 260)

# ---------------- 21 GOLEM (1.3 s): low and frontal: the iron golem steps out from between the houses, a poppy held up, turns to the hill
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 40)
GOA, GOB = V((3.5, -15.0, 0)), V((3.5, -11.0, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem") - 6, GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-78, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem") - 6, head=(6, 0, 0)); golem.key(E("golem"), head=(-12, 0, 0))   # looks up at the hill
for fs in range(f + 7, E("golem") - 6, 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.6, 0.6)), V((3.5, -11.5, 1.8))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=1.6, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 1500, (0.78, 0.85, 1.0))
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 600, (1.0, 0.72, 0.45), o=FILL)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 22 ARRIVE (1.7 s, medium from the south, high): the guests arrive: C hops onto the east chair, the cat leaps onto
# the table end, B walks up behind the baby, the golem stops at his left side; A is already sitting
f = S("arrive")
hide(vA, f, False); snap(vA, f, loc=guest_seat("W"), yaw=SEATS["W"][1]); sit_pose(vA, f, splay=6, head=(-4, 0, 8))
hide(vC, f, False); snap(vC, f, loc=guest_seat("E"), yaw=SEATS["E"][1]); sit_pose(vC, f, splay=6, head=(-4, 0, -10))
vC.key(f + 20, head=(-6, 0, -16))
EVENTS.append((f + 30, "hmm", {"rig": "VillagerC"}))
hide(cat, f, False)
CT0 = V((4.05, 2.55, 0.12))                         # v5c: from behind the chair row, it leaps over the empty chair onto the table end, already facing the lens
snap(cat, f, loc=CT0, yaw=0); cat_pose(f, False)
root(cat, f + 16, loc=CT0, yaw=0); root(cat, f + 20, loc=CT0, yaw=0)
for k in range(0, 11, 2):
    t = k / 10
    p = CT0.lerp(CAT_TABLE, t); p.z = CT0.z * (1 - t) + CAT_TABLE.z * t + 4 * 1.2 * t * (1 - t)   # v5c: high arc over the chair back
    root(cat, f + 22 + k, loc=p, yaw=0)
cat.key(f + 21, fl=(0, 0, 0), fr=(0, 0, 0), hl=(0, 0, 0), hr=(0, 0, 0)); cat.key(f + 25, fl=(-40, 0, 0), fr=(-40, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))
root(cat, f + 34, loc=CAT_TABLE, yaw=0)
cat_pose(f + 36, True)
root(cat, f + 45, loc=CAT_TABLE, yaw=0)
EVENTS.append((f + 32, "land", {"rig": "Cat"})); EVENTS.append((f + 38, "meow", None))
hide(vB, f, False)
BW0 = V((-0.4, 3.6, 0))
B_YAW = near(0, yaw_to(B_STAND, HEAD_C))
snap(vB, f, loc=BW0, yaw=near(0, yaw_to(BW0, B_STAND)))
walk(vB, f, f + 30, BW0, B_STAND, period=14, amp=26, arms=False)
root(vB, f + 36, loc=B_STAND, yaw=B_YAW)
hide(golem, f, False)
GW0 = V((6.6, 4.4, 0))
snap(golem, f, loc=GW0, yaw=near(180, yaw_to(GW0, GOLEM_SIDE)))
walk(golem, f, f + 36, GW0, GOLEM_SIDE, period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
root(golem, f + 44, loc=GOLEM_SIDE, yaw=near(yaw_of(golem), GOLEM_YAW))
rest(golem, f + 44, arm_r=(-22, 0, 4), head=(14, 0, 0))
for fs in range(f + 7, f + 36, 15):
    EVENTS.append((fs, "golem_step", None))
hide(baby, f, False); snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-43, 0, 0), head=(-6, 0, 30))
hide(BREAD_B, f, True)
baby.key(f + 20, head=(-6, 0, -30)); baby.key(E("arrive"), head=(-8, 0, -36))
snap(hero, f, loc=HERO_SEAT, yaw=0)
hero.key(f, head=(20, 0, -20), body=B_REST, arm_r=A_REST, arm_l=A_TL)
hero.key(E("arrive"), head=(18, 0, -16))
ARA, ARL = hfcam((3.2, 0.7, 1.0), 262, 6.6, 24, dz=2.6)        # v5c: wider: the cat (now on the east table end), B, the golem and the baby all inside the frame
shot("arrive", ARA, ARL, *push(ARA, ARL, 0.03), lens0=24)
shot_lights("arrive", V((3.0, 0.4, 1.4)), ARA, side=1, kmul=1.6, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=3.0)
key_light("arrive", V((3.2, -2.6, 3.6)), V((3.0, 0.8, 1.2)), 520, (1.0, 0.8, 0.6), o=FILL)
lkey(TABLE_POOL, f, 14.0)

# ---------------- 23 JOY (1.5 s, close-up): he lifts his head and looks from one guest to the other: brows up, then a soft smile
f = S("joy")
face(f, "sad"); face(f + 12, "soft"); face(f + 29, "smile")
eyes(f, 2.0); eyes(f + 14, 3.2); eyes(f + 36, 2.4); eyeglow(f + 14, 1.0); eyeglow(f + 36, 0.8)
hero.key(f, head=(18, 0, -16))
hero.key(f + 9, head=(-4, 0, 34))                                  # left: C, the cat, the golem
hero.key(f + 17, head=(-4, 0, 30))
hero.key(f + 26, head=(-6, 0, -32))                                # right: A, the baby, B
hero.key(f + 35, head=(-6, -5, 18))                                # back toward the lens: the smile reads
hero.key(E("joy"), head=(-6, -6, 20))
JYA, JYL = hfcam((3.0, 0.75, 1.80), 266, 1.65, 55, dz=0.6)      # v5c: frontal (the cat on the east table end sat in front of the 292 lens), 4 cm higher: no cake strip
shot("joy", JYA, JYL, *push(JYA, JYL, 0.06), lens0=62)
shot_lights("joy", HEAD_C, JYA, side=1, kmul=1.0, rmul=1.0)
face_fill("joy", JYA, 28)

# ---------------- 24 RELIGHT (1.9 s, frontal-high medium-wide): flint and steel again: the candle lights, the guests nod; the rain starts
# to fade right after the flame comes back
f = S("relight")
show_item(FLINT, f + 12, f + 35)                                   # v5c: the flint appears in his hand once it is up beside him (out of the lap it passed under the table edge)
face(f, "smile"); eyes(f, 2.4); eyeglow(f, 0.9)
hero.key(f, head=(-2, 0, 0), body=B_REST, arm_r=A_REST)
arm_path(f + 4, f + 22, STRIKE_PATH, A_STRIKE, body_end=B_STRIKE, start=A_REST)
hero.key(f + 22, head=(14, 0, -2))
sparks(f + 22, STRIKE_TIP, n=16)
EVENTS.append((f + 22, "ignite", {"x": 3}))
candle(3, f + 24, True)
lkey(TABLE_POOL, f + 23, 14.0); lkey(TABLE_POOL, f + 30, 34.0)
hero.key(f + 28, arm_r=A_STRIKE, body=B_STRIKE)
arm_path(f + 30, f + 46, list(reversed(STRIKE_PATH)), A_REST, start=A_STRIKE)
hero.key(E("relight"), head=(-2, 0, 8))
for r_ in (vA, vC, vB):
    r_.key(f + 26, head=(-4, 0, 0)); r_.key(f + 32, head=(8, 0, 0)); r_.key(f + 38, head=(-2, 0, 0))
vA.key(f, head=(-6, 0, 10)); vC.key(f, head=(-6, 0, -10)); vB.key(f, head=(8, 0, 0))
EVENTS.append((f + 34, "hmm", {"rig": "VillagerA"}))
RLA, RLL = hfcam((3.1, 0.8, 1.5), 238, 3.7, 28, dz=1.6)          # v5c: further on his acting side: golem whole in the upper right, no cat/guest in the foreground
shot("relight", RLA, RLL, *push(RLA, RLL, 0.04), lens0=28)
shot_lights("relight", HEAD_C, RLA, side=1, kmul=0.9, rmul=1.0, subj2=B_STAND + V((0, 0, 1.6)), r2mul=0.5)
face_fill("relight", RLA, 90)
# U-C rain fade: starts after the flame (f+34), heavy layer first, ends ~1.5 s into the sky insert
RF0 = f + 34
rain_alpha(RF0, 0.42); rain_alpha(E("relight"), 0.25); rain_alpha(S("sky") + 18, 0.08); rain_alpha(S("sky") + 40, 0.0)
hide(RAIN2, RF0, True)
EVENTS.append((RF0, "rain_fade", {"end": S("sky") + 40}))
_sp_half = SPLASHES[::2]
for o in _sp_half:
    hide(o, E("relight"), True)
for o in SPLASHES:
    hide(o, S("sky") + 20, True)
for o in RAIN_OBJS:
    hide(o, S("sky") + 41, True)

# ---------------- 25 SKY (1.5 s, insert from the party's eye line): the overcast splits and the two halves slide apart; the moon
# emerges from behind the cloud edge; stars
f = S("sky")
hide(FLINT, f, True)
hide(moon_disc, f, False)
for o_, dx in ((CLOUD_W, -1.0), (CLOUD_E, 1.0)):
    okey(o_, f + 2, loc=(0, 0, 0)); okey(o_, f + 14, loc=(dx * 9, 0, 0)); okey(o_, E("sky"), loc=(dx * 58, 0, 0))
    okey(o_, S("moonlit") + 40, loc=(dx * 160, 0, 0)); okey(o_, S("poppy") + 10, loc=(dx * 220, 0, 0))
    hide(o_, S("poppy") + 11, True)
okey(CLOUD_PAT, 0, loc=(0, 0, 0)); okey(CLOUD_PAT, TOTAL - 1, loc=(60, 0, 0))
sky_key(f, clear=0.0, strength=1.55); sky_key(f + 30, clear=1.0, strength=1.55)   # v5c: brighter night sky (the insert graded at luma 36)
cloud_light(f, 0.6, (0.26, 0.28, 0.36)); cloud_light(f + 30, 0.85, (0.42, 0.46, 0.6))
moon_key(f, 0.35)
SKA = V((3.4, -0.9, 1.75)); SKL = SKA + (MOON_POS - SKA).normalized() * 10 + V((-0.6, 0, -1.6))
shot("sky", SKA, SKL, SKA, SKL + V((0, 0, 0.5)), lens0=24)
shot_lights("sky", HEAD_C, SKA, kmul=0.0, rmul=0.0, fmul=0.0)

# ---------------- 26 MOONLIT (1.5 s, frontal-high): everyone looks up; the cold moonlight sweeps over the faces, the table, the grass
f = S("moonlit")
moon_key(f, 0.35); moon_key(f + 22, 1.7)
cloud_light(f, 0.55, (0.36, 0.4, 0.52))
sky_key(f, strength=1.0); sky_key(f + 22, strength=1.25)
lkey(SKY_FILL, f, 160); lkey(SKY_FILL, f + 22, 300)
for r_, d in ((hero, 4), (vA, 2), (vB, 6), (vC, 3), (baby, 5), (golem, 8)):
    r_.key(f, head=(-6, 0, 0) if r_ is not golem else (6, 0, 0))
    r_.key(f + d + 10, head=(-34, 0, 0) if r_ is not golem else (-20, 0, 0))
    r_.key(E("moonlit"), head=(-36, 0, 0) if r_ is not golem else (-22, 0, 0))
vA.key(f + 12, head=(-30, 0, -40)); vA.key(E("moonlit"), head=(-32, 0, -42))      # A and C turn their heads south, toward the moon
vC.key(f + 13, head=(-30, 0, 40)); vC.key(E("moonlit"), head=(-32, 0, 42))
cat.key(f + 8, head=(-30, 0, 0))
face(f, "soft"); eyes(f, 2.6)
MLA, MLL = hfcam((3.0, 0.85, 1.4), 266, 4.0, 24, dz=1.2)
shot("moonlit", MLA, MLL, *push(MLA, MLL, 0.03), lens0=24)
shot_lights("moonlit", V((3.0, 0.6, 1.5)), MLA, side=1, kmul=0.7, rmul=1.0, dist=2.8)
face_fill("moonlit", MLA, 70)
lkey(TABLE_POOL, f, 32)

# ---------------- 27 POPPY (2.1 s, from his LEFT front): the golem at his side offers the poppy at his chest height; he turns toward it
# (toward the lens), takes it in his left hand, looks at it and smiles
f = S("poppy")
lkey(SKY_FILL, f, 300)
face(f, "soft")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-6, 0, 0))
vA.key(f, head=(-6, 0, 12)); vC.key(f, head=(-6, 0, -12))
baby.key(f, head=(-10, 0, 20)); baby.key(f + 30, head=(-16, 0, 34))
hero.key(f, head=(-6, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
snap(golem, f, loc=GOLEM_SIDE, yaw=GOLEM_YAW)
golem.key(f, arm_r=(-22, 0, 4), head=(14, 0, 0), body=(0, 0, 0))
golem.key(f + 4, arm_r=G_PATH[0]); golem.key(f + 10, arm_r=G_PATH[1]); golem.key(f + 16, arm_r=G_GIVE, head=(22, 0, 0))
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(60, 0, 0))
hero.key(f + 10, head=(-6, 0, 0))
hero.key(f + 18, head=(-6, 0, 50), body=(0, 0, 0))                # turns to his left: to the golem, toward the lens
hero.key(f + 18, arm_l=A_TL)
hero.key(f + 23, arm_l=(-10, -50, 0)); hero.key(f + 28, arm_l=(10, -90, -2)); hero.key(f + 32, arm_l=L_TAKE)
hide(POPPY_H, 0, True); hide(POPPY_H, f + 33, False); hide(POPPY_G, f + 33, True)
EVENTS.append((f + 33, "pop_soft", None))
hero.key(f + 36, arm_l=L_TAKE, head=(-4, 0, 46))
hero.key(f + 42, arm_l=L_HOLD, head=(10, 0, 30))                   # holds it up in front of him, looks at it
golem.key(f + 36, arm_r=G_GIVE); golem.key(f + 40, arm_r=G_PATH[1]); golem.key(f + 46, arm_r=G_PATH[0]); golem.key(f + 52, arm_r=(-22, 0, 4), head=(16, 0, 0))
face(f + 44, "smile"); eyes(f + 44, 2.2); eyeglow(f + 44, 0.8)
hero.key(f + 50, arm_l=L_HOLD, head=(12, 0, 28))
arm_path(f + 50, f + 58, L_PLACE_PATH[2:], L_PLACE, arm="arm_l", start=L_HOLD)   # lays it on the table in front of him
hide(POPPY_H, f + 58, True); hide(POPPY_T, f + 58, False)
okey(POPPY_T, f + 58, loc=V((3.6, 0.24, 1.012)), rot=(90, 0, 120))
EVENTS.append((f + 58, "place", None))
hero.key(E("poppy"), head=(8, 0, 16))
PPA, PPL = hfcam((3.8, 1.2, 1.65), 268, 4.0, 24, dz=2.4)   # v5b: 286/4.8/3.2 put villager C's head as a big block in the lower right       # from the east, high over villager C: he turns TOWARD the lens to take it
shot("poppy", PPA, PPL, *push(PPA, PPL, 0.05), lens0=24)
shot_lights("poppy", V((3.6, 0.9, 1.7)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=GOLEM_SIDE + V((0, 0, 2.2)), r2mul=0.7, dist=2.6)
face_fill("poppy", PPA, 55)

# ---------------- 28 FIREWORK (1.9 s, close on his right hand): rocket in hand, he sets it on the table (it stands and fizzes for 9 frames),
# it launches; the camera tilts up to a low coloured burst over the party
f = S("firework")
hide(CLOUD_PAT, 0, False); hide(CLOUD_PAT, f, True); hide(CLOUD_PAT, S("sing"), False)   # v5c: no flat cloud slabs in the tilt-up
root(cat, S("firework"), loc=CAT_TABLE, yaw=0); root(cat, TOTAL - 1, loc=CAT_TABLE, yaw=0)   # v5b: from here on it faces the lens (in profile its head sat on the rocket and it lay across the sing2 frame)
show_item(ROCKET_H, f, f + 16)
hero.key(f, arm_r=(-45, 45, -45), head=(12, 0, -14), body=B_REST)
arm_path(f, f + 18, list(reversed(L_PLACE_PATH)), A_TL, arm="arm_l", start=L_PLACE)
arm_path(f, f + 14, [(-90, 30, -45)], A_PICK, body_end=B_PICK, start=(-45, 45, -45))
hero.key(f + 6, head=(22, 0, -22)); hero.key(f + 14, head=(24, 0, -24))     # sets it down on the table
EVENTS.append((f + 16, "place", None))
arm_path(f + 17, f + 36, [(-90, 30, -45), (-45, 45, -45), (-30, 30, -30)], A_REST, start=A_PICK)
hero.key(f + 28, head=(4, 0, -10)); hero.key(f + 38, head=(-30, 0, -4))
firework(f + 26, ROCKET_POS + V((0, 0, 0.18)), (2.6, -0.4, 8.5), f + 44, radius=4.5, f_place=f + 17)
for r_ in (vA, vB, vC):
    r_.key(f + 28, head=(-8, 0, 0)); r_.key(f + 40, head=(-38, 0, 0))
baby.key(f + 30, head=(-38, 0, 0)); cat.key(f + 32, head=(-30, 0, 0)); golem.key(f + 28, head=(-22, 0, 0))
FWA0, FWL0 = hfcam((2.6, 0.4, 1.35), 268, 3.2, 32, dz=1.4)
FWA1, FWL1 = V((2.8, -3.2, 2.0)), V((2.75, 0.4, 3.9))
ck(f, FWA0, FWL0, 32); ck(f + 27, FWA0 + V((0.0, -0.03, 0.0)), FWL0, 32)
ck(f + 42, FWA1, FWL1, 20); ck(E("firework"), FWA1 + V((0, -0.03, 0)), FWL1, 20)
CAMS["firework"] = (FWA0, FWL0, 32); CAMS["firework_b"] = (FWA1, FWL1, 20)
for _q in range(f + 27, E("firework") + 1):
    SHUTTER[_q] = 0.03
shot_lights("firework", V((2.6, 0.4, 1.5)), FWA0, side=1, kmul=1.0, rmul=0.8, dist=2.2)
face_fill("firework", FWA0, 40)

# ---------------- 29-32 SING (U-B, 10 s): Happy Birthday on note blocks; every guest bobs on the beat (keyed from the same note grid as
# the audio); the cat and the golem sway once per bar. 3/4 at 150 bpm: 12 frames per beat.
BEAT = 12
SONG0 = S("sing") + 6
_SONG = [("G4", .75, 1), ("G4", .25, 0), ("A4", 1, 1), ("G4", 1, 0), ("C5", 1, 0), ("B4", 2, 1),
         ("G4", .75, 1), ("G4", .25, 0), ("A4", 1, 1), ("G4", 1, 0), ("D5", 1, 0), ("C5", 2, 1),
         ("G4", .75, 1), ("G4", .25, 0), ("G5", 1, 1), ("E5", 1, 0), ("C5", 1, 0), ("B4", 1, 1), ("A4", 1, 0),
         ("F5", .75, 0), ("F5", .25, 0), ("E5", 1, 1), ("C5", 1, 0), ("D5", 1, 0), ("C5", 3, 1)]
NOTES = []
_b = 0.0
for i_, (nt, d_, down) in enumerate(_SONG):
    fn = SONG0 + int(round(_b * BEAT))
    NOTES.append((fn, nt, d_, down))
    EVENTS.append((fn, "note", {"n": nt, "d": d_ * BEAT / 30.0, "i": i_, "down": down}))
    _b += d_
SONG_END = SONG0 + int(round(_b * BEAT))            # last note ends here
LAST_NOTE = NOTES[-1][0]
SINGERS = [(vA, guest_seat("W"), SEATS["W"][1], (-6, 0, 12)), (vC, guest_seat("E"), SEATS["E"][1], (-6, 0, -12)),
           (vB, B_STAND, B_YAW, (8, 0, 0)), (baby, BABY_SEAT, 0, (-10, 0, -30))]
f = S("sing")
eyes(f, 2.4); eyeglow(f, 0.8); face(f, "soft")
hero.key(f, head=(-4, 0, 0), arm_r=A_REST, arm_l=A_TL, body=B_REST)
for k_, (r_, base, yw, hd) in enumerate(SINGERS):
    snap(r_, f, loc=base, yaw=yw)
    r_.key(f, head=hd)
for i_, (fn, nt, d_, down) in enumerate(NOTES):
    for k_, (r_, base, yw, hd) in enumerate(SINGERS):
        if fn + 5 > SONG_END + 2:
            break
        tilt = 7 if (i_ // 3 + k_) % 2 else -7
        if r_ is vB:
            amp = 0.045 if down else 0.025
            root(r_, fn, loc=base + V((0, 0, amp)), yaw=yw); root(r_, fn + 5, loc=base, yaw=yw)
        else:
            r_.key(fn, arms=(-49 if down else -47, 0, 0)); r_.key(fn + 5, arms=(-43, 0, 0))
        r_.key(fn, head=(hd[0] - 7, tilt, hd[2]))
        r_.key(fn + 5, head=(hd[0] + 2, tilt * 0.5, hd[2]))
        if i_ % 3 == 0:
            EVENTS.append((fn + 1, "hum", {"rig": r_.name, "n": nt, "k": k_}))
BAR = 3 * BEAT
for q in range(0, 9):
    fb = SONG0 + q * BAR
    golem.key(fb, body=(0, 4 if q % 2 else -4, 0), head=(12, 0, 0)); cat.key(fb, head=(0, 12 if q % 2 else -12, 0))
hero.key(SONG0 + 2 * BAR, head=(-4, 0, 30)); hero.key(SONG0 + 4 * BAR, head=(-4, 0, -32))
SGA, SGL = hfcam((3.0, 1.0, 1.35), 264, 4.5, 24, dz=1.5)
shot("sing", SGA, SGL, *push(SGA, SGL, 0.03), lens0=24)
shot_lights("sing", V((3.0, 0.9, 1.5)), SGA, side=1, kmul=0.8, rmul=1.0, dist=2.8)
face_fill("sing", SGA, 80)
f = S("sing2")
S2A, S2L = hfcam((2.4, 1.1, 1.45), 262, 4.0, 28, dz=2.6)          # v5c: higher; cat now on the east end (was low foreground); Herobrine at ~73 %, not cut
shot("sing2", S2A, S2L, *push(S2A, S2L, 0.03), lens0=28)
shot_lights("sing2", V((2.0, 1.2, 1.4)), S2A, side=1, kmul=0.9, rmul=1.0)
face_fill("sing2", S2A, 55)
f = S("singcu")
face(f, "soft"); face(f + 24, "smile"); eyes(f, 2.4); eyes(f + 30, 2.0); eyeglow(f + 30, 0.7)
hero.key(f, head=(-4, 0, -28)); hero.key(f + 16, head=(-2, -6, 4)); hero.key(f + 40, head=(2, 6, 0)); hero.key(E("singcu"), head=(4, 6, 0))
SCA, SCL = hfcam((3.0, 0.75, 1.77), 270, 1.6, 55, dz=0.75)      # v5c: frontal (cat now on the east end), 5 cm higher: no cake strip
shot("singcu", SCA, SCL, *push(SCA, SCL, 0.06), lens0=62)
shot_lights("singcu", HEAD_C, SCA, side=1, kmul=1.0, rmul=1.0)
face_fill("singcu", SCA, 26)

# ---------------- 33 FINAL (5.2 s, rock steady): the last note: he leans in and BLOWS the candle out (a wish), smoke curls up; everyone
# cheers; 4 s hold on the whole party under the moon (loops into the hook: he lights it again)
f = S("final")
face(f, "smile"); eyes(f, 2.2); eyeglow(f, 0.8)
hero.key(f, head=(4, 0, 0), body=B_REST)
hero.key(LAST_NOTE + 8, head=(14, 0, 0), body=(9, 0, 0))            # leans in over the cake
BLOW = LAST_NOTE + 20
for q in range(6):
    o = sprite("Breath", SMOKE_MATS[q % 4], 0.07)
    p0 = V((3.0, 0.40, 1.47)) + V((random.uniform(-0.03, 0.03), 0, random.uniform(-0.02, 0.02)))
    sprite_path(o, [(BLOW - 6 + q - 1, p0, 0.0), (BLOW - 6 + q, p0, 0.6), (BLOW - 6 + q + 6, V((3.0, 0.06, WICK_Z + 0.04)), 0.9), (BLOW - 6 + q + 9, V((3.0, -0.08, WICK_Z + 0.08)), 0.0)])
EVENTS.append((BLOW - 6, "blow", None))
candle(3, BLOW, False, snd="extinguish"); smoke(BLOW, WICK + V((0, 0, 0.06)), n=7, size=0.18)
lkey(TABLE_POOL, BLOW - 1, 32.0); lkey(TABLE_POOL, BLOW + 1, 12.0)
hero.key(BLOW + 10, head=(-2, 0, 0), body=B_REST)
for r_, base, yw, hd in SINGERS:
    if r_ is vB:
        root(r_, BLOW + 4, loc=base, yaw=yw)
        root(r_, BLOW + 9, loc=base + V((0, 0, 0.07)), yaw=yw); root(r_, BLOW + 15, loc=base, yaw=yw)   # cheer hop
        root(r_, BLOW + 21, loc=base + V((0, 0, 0.05)), yaw=yw); root(r_, BLOW + 27, loc=base, yaw=yw)
    else:
        pass
    r_.key(BLOW + 9, head=(hd[0] - 12, 0, hd[2])); r_.key(BLOW + 40, head=hd)
baby.key(BLOW + 6, head=(-10, 0, -30)); baby.key(BLOW + 12, head=(-24, 8, -34)); baby.key(BLOW + 30, head=(-20, -8, -30))
golem.key(BLOW + 10, arm_r=(-20, 0, 4), arm_l=(0, 0, 0), head=(12, 0, 0)); golem.key(BLOW + 16, head=(-6, 0, 0)); golem.key(BLOW + 24, head=(16, 0, 0)); golem.key(BLOW + 32, head=(-4, 0, 0)); golem.key(BLOW + 42, head=(12, 0, 0))   # v5c: the golem cheers with two big nods (its raised arm swept through the empty chair, villager C and the cat's tail)
EVENTS.append((BLOW + 8, "cheer", None))
shot("final", SGA, SGL, *push(SGA, SGL, 0.02), lens0=24)
shot_lights("final", V((3.0, 0.9, 1.5)), SGA, side=1, kmul=0.8, rmul=1.0, dist=2.8)
face_fill("final", SGA, 80)
lkey(TABLE_POOL, f, 32)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))
