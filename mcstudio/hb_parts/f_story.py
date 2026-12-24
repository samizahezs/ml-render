
# ================================================================== v3 STORY (one cake, mid-table; every action whole in a medium shot)
# Geometry (fk-checked in /workspace/work/hb3): Herobrine sits on the north chair (3,1) facing south; the cake is on (3,0) right in front of
# him. A seated player's chin is level with the cake top, so: no body lean over the cake, the right arm rises at his RIGHT side and swings
# in over the cake only above z 1.62 (MC-style "use" reach: the hand stops ~0.3 m behind the flame, sparks/smoke happen at the wick).
HEAD_C = V((3.0, 0.845, 1.69))
FACE_C = V((3.0, 0.605, 1.66))
FLAME_C = V((3.0, 0.0, 2.02))
WICK = V((3.0, 0.0, 1.95))
BREAD_POS = V((2.1, 0.05, 1.0 + 0.012))
ROCKET_POS = V((2.25, -0.3, 1.0))
GOLEM_STAND = V((4.49, 3.25, 0.0)); GOLEM_YAW = 0         # behind the cat's chair, far enough back that its arm can rise past the stair back
GOLEM_GIVE = V((4.49, 2.8, 0.0))                          # one step in: the raised right hand reaches over his left shoulder (fk-solved)
G_GIVE = (-81, 0, 0)                                      # golem right hand at (3.80, 1.10, 1.90) holding the poppy
TR_STOP = V((3.6, -3.0, 0))
BABY_HEAD = BABY_SEAT + V((0, 0, 0.98))
# Herobrine arm poses (right arm, seated); all paths checked against cake/table/candle boxes with a 9 cm margin (hb3/armpath.py)
B_REST = (0, 0, 0)
# v3b: a hanging arm is boxed in by the table edge, the stair back and the baby/cat, so every raise from it clipped. Both forearms now
# rest forward over the table edge (hands 5+ cm clear of the cake, table and baby, OBB-checked in hb3/poses.py) and every action starts there.
A_REST = (-82, 0, -36)                   # right forearm over the table edge, hand at (2.28, 0.42, 1.23)
A_TL = (-82, 0, 38)                      # left forearm, hand at (3.72, 0.42, 1.23)
A_TREST = A_REST                         # (holding the flint) same pose
A_STRIKE = (-148, 15, 6)                 # "use" reach: hand at (2.79, 0.54, 1.81), 9 cm over the cake, flame 0.55 m away (MC reach)
B_STRIKE = (0, 0, 0)
STRIKE_PATH = [(-100, 0, -38), (-138, 0, -38), (-165, 15, -5)]   # raises beside the cake, swings in above it (>= 5 cm everywhere)
A_CLOCK = (-139, 0, -32)                 # clock beside his face on the right, off the cake (body (0,0,0))
A_ROCKET = (-92, 0, -32)                 # small forward "use" push: the rocket appears on the table in front of the baby
L_UP = (-170, 40, 0); B_TAKE = (0, 0, 0)          # left hand up beside his head, under the golem's hand (12+ cm apart)
L_UP_PATH = [(-110, 10, 30), (-150, 30, 15)]
L_NEAR = (-141, -10, 18); B_NEAR = (0, 0, 0)    # poppy held up near his face (left hand)
def hero_arm(f, arm, body=None, head=None, arm_l=None):
    kw = {"arm_r": arm}
    if body is not None: kw["body"] = body
    if head is not None: kw["head"] = head
    if arm_l is not None: kw["arm_l"] = arm_l
    hero.key(f, **kw)
def raise_from_rest(f, dur=14, head=None):
    """v3b: the forearm already rests over the table (A_REST == A_TREST): a hold."""
    hero_arm(f, A_REST, B_REST)
    hero_arm(f + dur, A_TREST, B_REST, head=head)
def strike_from_trest(f, dur=12, head=None):
    """table-rest -> strike pose (raises beside the cake, then swings in above it)."""
    hero_arm(f, A_TREST, B_REST)
    for i_, w_ in enumerate(STRIKE_PATH):
        hero_arm(f + dur * (i_ + 1) // 4, w_, B_REST)
    hero_arm(f + dur, A_STRIKE, B_STRIKE, head=head)
def back_to_trest(f, dur=12, head=None):
    hero_arm(f, A_STRIKE, B_STRIKE)
    for i_, w_ in enumerate(reversed(STRIKE_PATH)):
        hero_arm(f + dur * (i_ + 1) // 4, w_, B_REST)
    hero_arm(f + dur, A_TREST, B_REST, head=head)
def trest_to_rest(f, dur=12):
    hero_arm(f, A_TREST, B_REST)
    hero_arm(f + dur, A_REST, B_REST)
def key_light(n, loc, tgt, energy, color, o=None):
    """extra hand-placed light for one shot (keyed constant on its first frame)."""
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
def hfcam(center, az, H, lens, dz=0.0):
    return fcam(V(center), az, H, lens, dz=dz)

# hook framing == the final's last frame (loop)
FIN_A, FIN_L = hfcam((2.95, 0.45, 1.6), 244, 4.2, 26, dz=1.25)  # v4: his right-front (striking hand), high + close so villager B's head stays below his face

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=0); sit_pose(hero, 0, body=B_REST, head=(6, 0, 0), arm_r=A_TREST, arm_l=A_TL)
face(0, None); eyes(0, 7.0); eyeglow(0, 2.0)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(0, -13.5, 0), yaw=180)
root(vA, 0, loc=(-6, -13.6, 0), yaw=180); root(vB, 0, loc=(6, -12.85, 0), yaw=180); root(vC, 0, loc=(12, -12.75, 0), yaw=180)
root(cat, 0, loc=(0.6, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(9.0, -3.25, 0), yaw=270); root(llama1, 0, loc=(10.8, -3.05, 0), yaw=270); root(llama2, 0, loc=(12.6, -3.35, 0), yaw=270)
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True); hide(moon_disc, S("clear") + 24, False)
hide(RAIN2, 0, True)
show_item(FLINT, 0, S("clock") + 13)
lkey(TABLE_POOL, 0, 0.0)
hide(BREAD_T, 0, True)
EVENTS.append((0, "rain_start", None))

# ---------------- 1 HOOK (2.5 s): darkness + rain, two glowing eyes; he lifts the flint and steel and strikes: the candle lights
f = S("hook")
A1, L1 = push(FIN_A, FIN_L, 0.10)
shot("hook", FIN_A, FIN_L, A1, L1, lens0=26)
shot_lights("hook", HEAD_C, FIN_A, side=1, kmul=0.0, rmul=0.55, fmul=0.25)
hero.key(f, head=(6, 0, 0))
strike_from_trest(f + 8, dur=14, head=(-4, 0, -4))             # raises the flint at his side, swings it in over the cake
hero.key(f + 23, arm_r=(-152, 15, 8), body=B_STRIKE)             # strike (small follow-through)
sparks(f + 24, WICK + V((-0.04, 0.1, 0.04)), n=14)
EVENTS.append((f + 24, "ignite", {"x": 3}))
candle(3, f + 26, True)
lkey(TABLE_POOL, f + 25, 0.0); lkey(TABLE_POOL, f + 34, 22.0)
hero.key(f + 30, arm_r=A_STRIKE, head=(-8, 0, -2))
back_to_trest(f + 40, dur=16, head=(-6, 0, 0))                 # draws the hand back, keeps staring at the flame
hero.key(E("hook"), head=(-5, 0, 0))
key_light("hook", HEAD_C + V((-1.6, -0.6, 0.9)), HEAD_C, 14, (0.55, 0.65, 1.0), o=FILL)   # faint moon fill: a silhouette, not black

# ---------------- 2 WIDE (2.2 s): one table in the rain, one cake, five empty chairs; he waits, facing the village
f = S("wide")
WA, WL = V((0.6, 4.6, 3.8)), V((3.2, -0.8, 0.9))
shot("wide", WA, WL, WA + V((0.1, -0.2, -0.05)), WL, lens0=26)
shot_lights("wide", HEAD_C, WA, side=1, kmul=0.9, rmul=1.0, fmul=0.7, dist=2.4)
lkey(TABLE_POOL, f, 26)
hero.key(f, head=(-5, 0, 0), arm_r=A_TREST, body=B_REST)
hero.key(f + 30, head=(-4, 0, -4))                                # lifts his eyes to the village across the river (hoping)
hero.key(E("wide"), head=(-5, 0, -4))

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks straight at him, turns away, shuts the trapdoor
def window_villager(r_, n, wx, look_yaw, t_look, t_away):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -12.76, 0), yaw=180)          # v3b: inside the house, just behind the wall (was standing inside the wall block)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 22, 5, 20)
SH1_L = V((6.0, -12.45, 1.62)); SH1_A = SH1_L + V((-0.227, 0.974, 0)) * 5.2 + V((0, 0, 0.1))   # his true POV line (13 deg off the wall normal)
shot("shut1", SH1_A, SH1_L, SH1_A + V((0.06, -0.12, 0)), SH1_L, lens0=75)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((5.7, -9.9, 1.85)), SH1_L + V((0, -0.3, 0)), 130, (0.85, 0.9, 1.0))   # low enough to shine through the opening
shutter("H3_6", f + 26)
hero.key(f, head=(-5, 0, -4))

# ---------------- 3b SHUT2: same POV idea on H4: villager C looks, turns away, shuts its trapdoor too
f = S("shut2")
window_villager(vC, "shut2", 12.0, 25, 6, 20)
SH2_L = V((12.0, -12.45, 1.6)); SH2_A = SH2_L + V((-0.2, 0.98, 0)) * 5.4 + V((0, 0, 0.12))   # POV cheated to 12 deg so the 1 m reveal doesn't hide the head
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.1, -0.1, 0)), SH2_L, lens0=72)
shot_lights("shut2", SH2_L, SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((11.7, -9.9, 1.85)), SH2_L + V((0, -0.3, 0)), 130, (0.85, 0.9, 1.0))
shutter("H4_12", f + 26)

# ---------------- 4 CLOCK (3.2 s, medium): hotbar swap flint -> clock, he holds it up beside his face and watches the hands spin
f = S("clock")
eyes(f - 1, 7.0); eyes(f, 3.0); eyeglow(f - 1, 2.0); eyeglow(f, 1.0)
hide(vC, f, True)
hero.key(f, head=(-5, 0, -4), arm_r=A_TREST, body=B_REST)
hero.key(f + 6, head=(8, 0, -10))                                 # glances down at his hand (anticipation)
hero.key(f + 10, arm_r=(-90, 0, -34))                             # hotbar flick
hero.key(f + 16, arm_r=A_TREST)
hide(CLOCKS[0], 0, True); hide(CLOCKS[0], f + 14, False)
for q, o in enumerate(CLOCKS[1:]):
    hide(o, 0, True)
EVENTS.append((f + 14, "swap", None))
hero_arm(f + 24, (-108, 0, -40), (0, 0, 0), head=(0, 0, -18))
hero_arm(f + 30, (-128, 0, -38), (-2, 0, 0))
hero_arm(f + 36, A_CLOCK, (-2, 0, 0), head=(-2, 0, -32))              # clock beside his face, he turns to it
hero.key(f + 70, arm_r=(-137, 0, -32), head=(-2, 0, -33))
hero.key(E("clock"), arm_r=(-134, 0, -32), head=(2, 0, -30), body=(0, 0, 0))   # sinks a little as time passes
step_ = 3
cur = 0
for k, ff in enumerate(range(f + 40, E("clock") + 1, step_)):
    q = (k + 1) % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
    cur = q
hide(RAIN2, f + 46, False)
EVENTS.append((f + 46, "rain_heavy", None))
bolt(f + 74, (38, 40, 0), height=60, life=2, seed=3, flash=7000)
sky_key(f + 73, strength=1.0); sky_key(f + 74, strength=2.6); sky_key(f + 77, strength=1.0)
CKA, CKL = hfcam((2.75, 0.65, 1.7), 240, 2.8, 50, dz=0.45)       # his right-front: the clock on the camera side
shot("clock", CKA, CKL, *push(CKA, CKL, 0.05), lens0=50)
shot_lights("clock", HEAD_C, CKA, side=-1, kmul=0.9, rmul=1.1)

# ---------------- 5 TRADER (2.6 s): from behind him: a wandering trader + 2 llamas pass on the path; the trader stops and looks up at
# him; Herobrine's head lifts (a guest?)
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
hero.key(f, arm_r=(-120, 0, -40), head=(2, 0, -10), body=(0, 0, 0))   # (the clock is put away at the cut: empty hand)
hero.key(f + 7, arm_r=(-100, 0, -38)); hero.key(f + 13, arm_r=A_REST, body=B_REST)
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
walk(trader, f, f + 34, (8.0, -3.0, 0), TR_STOP, yaw=270, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 36, (9.8, -2.85, 0), (5.5, -2.85, 0), yaw=270)
quad_walk(llama2, f, f + 38, (12.4, -3.25, 0), (8.1, -3.25, 0), yaw=270)
root(trader, f + 36, loc=TR_STOP, yaw=270); root(trader, f + 44, loc=TR_STOP, yaw=near(270, yaw_to(TR_STOP, HEAD_C)))
trader.key(f + 36, head=(0, 0, 0)); trader.key(f + 46, head=(-14, 0, 0))   # turns and looks up at the table
hero.key(f + 30, head=(2, 0, -10))
hero.key(f + 50, head=(-7, 0, 13), body=(0, 0, 0))                       # lifts his head toward the trader: maybe a guest?
hero.key(E("trader"), head=(-7, 0, 13))
TA_, TL_ = V((3.9, 3.8, 2.8)), V((3.4, -2.6, 1.0))
shot("trader", TA_, TL_, TA_ + V((-0.1, -0.15, -0.05)), TL_, lens0=32)
shot_lights("trader", V((3.6, -3.2, 1.5)), TA_, side=-1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.6, dist=2.6)

# ---------------- 6 VANISH (2.2 s, medium on the trader): he drinks an invisibility potion and vanishes; the llamas look at the empty air
f = S("vanish")
show_item(POTION, f + 8, f + 32); show_item(POTION_L, f + 8, f + 26)
trader.key(f, head=(-14, 0, 0), arms=(0, 0, 0))
trader.key(f + 6, head=(-4, 0, 0))                                       # glances down at the bottle (anticipation)
trader.key(f + 10, arms=(-40, 0, 0), head=(6, 0, 0))
trader.key(f + 15, arms=(-84, 0, 0), head=(-8, 0, 0))
trader.key(f + 20, arms=(-108, 0, 0), head=(-24, 0, 0))                  # tips it back (head leads, arms follow)
trader.key(f + 25, arms=(-116, 0, 0), head=(-34, 0, 0))
trader.key(f + 31, arms=(-112, 0, 0), head=(-31, 0, 0))
EVENTS.append((f + 18, "drink", None))
swirl(f + 22, TR_STOP + V((0, 0, 0.1)), n=18, dur=26)
hide(trader, f + 33, True)
EVENTS.append((f + 33, "vanish", None))
llama1.key(f + 33, head=(0, 0, 0)); llama1.key(f + 40, head=(10, 0, -25))
llama2.key(f + 35, head=(0, 0, 0)); llama2.key(f + 42, head=(6, 0, 20))
quad_walk(llama2, f, f + 20, (8.1, -3.25, 0), (7.3, -3.25, 0), yaw=270)
VA_, VL_ = V((2.45, -1.55, 1.9)), V((3.85, -3.0, 1.35))
shot("vanish", VA_, VL_, VA_ + V((0.04, -0.04, 0)), VL_, lens0=27)
shot_lights("vanish", TR_STOP + V((0, 0, 1.6)), VA_, side=1, kmul=1.0, rmul=1.0)

# ---------------- 7 SAD (1.8 s, close-up for the emotion): his head sinks, the brows fall; the glow in his eyes dims
f = S("sad")
hide(llama1, f, True); hide(llama2, f, True)
face(f, None); face(f + 10, "sad")
eyes(f, 3.0); eyes(f + 24, 2.2); eyeglow(f, 1.0); eyeglow(f + 24, 0.7)
hero.key(f, head=(-7, 0, 13), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 8, head=(-2, 0, 8))
hero.key(f + 30, head=(16, 0, 0), body=(0, 0, 0))                        # slow drop
hero.key(E("sad"), head=(18, 0, 0), body=(0, 0, 0))
SDA, SDL = hfcam((3.0, 0.72, 1.76), 312, 1.4, 85, dz=0.3)
shot("sad", SDA, SDL, *push(SDA, SDL, 0.05), lens0=85)
shot_lights("sad", HEAD_C, SDA, side=-1, kmul=0.8, rmul=1.0)

# ---------------- 8 SNUFF (2.8 s, medium): party over: with an empty hand he puts the candle out (smoke), lightning, darkness
f = S("snuff")
hero.key(f, head=(18, 0, 0), body=(0, 0, 0), arm_r=A_REST)
hero.key(f + 6, head=(4, 0, 0))                                         # looks at the flame
raise_from_rest(f + 8, dur=14, head=(-2, 0, -4))
strike_from_trest(f + 22, dur=10, head=(-6, 0, -2))
hero.key(f + 34, arm_r=(-152, 15, 8), body=B_STRIKE)                      # "use" on the flame (MC reach)
candle(3, f + 35, False, snd="extinguish"); smoke(f + 35, WICK + V((0, 0, 0.08)), n=6, size=0.2)
lkey(TABLE_POOL, f + 34, 22.0); lkey(TABLE_POOL, f + 36, 3.0)
hero.key(f + 40, arm_r=A_STRIKE, body=B_STRIKE, head=(-7, 0, 0))
back_to_trest(f + 44, dur=10)
trest_to_rest(f + 54, dur=12)
hero.key(f + 66, head=(18, 0, 0), body=(0, 0, 0))
bolt(f + 62, (-6.0, 13.0, 0), height=50, life=2, seed=7, flash=2500, sun=3.6, sun_rot=(40, 0, 205))
sky_key(f + 61, strength=1.0); sky_key(f + 62, strength=2.0); sky_key(f + 63, strength=1.15); sky_key(f + 64, strength=1.7)
sky_key(f + 65, strength=1.0)
shake(f + 62, n=5, amt=0.03)
SNA, SNL = hfcam((2.95, 0.45, 1.6), 244, 4.0, 26, dz=1.2)
shot("snuff", SNA, SNL, *push(SNA, SNL, 0.04), lens0=26)
shot_lights("snuff", HEAD_C, SNA, side=1, kmul=0.6, rmul=1.0, fmul=0.7)

# ---------------- 9 DOOR (1.4 s): across the river the door of H2 opens; warm light; a baby villager steps out holding bread
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("bread") + 51)
root(baby, f, loc=(0, -13.2, 0), yaw=180); rest(baby, f)
door("H2", f + 3, True, dur=8)
walk(baby, f + 12, E("door"), (0.15, -13.2, 0), (0.15, -11.7, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-55, 0, 0))
lkey(INTERIOR["H2"], f, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((1.2, -5.2, 1.2)), V((0.05, -11.9, 0.85))
shot("door", DRA, DRL, DRA + V((-0.04, -0.12, 0)), DRL, lens0=55)
shot_lights("door", V((0.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)

# ---------------- 10 RUN (1.5 s): the baby runs through the rain over the bridge, the bread held up in both hands
f = S("run")
snap(baby, f, loc=(3.5, -10.5, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.5, 0), (3.5, -5.4, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-55, 0, 0)); baby.key(E("run"), arms=(-55, 0, 0))
RNA, RNL = V((3.2, -4.0, 0.55)), V((3.5, -8.5, 0.8))
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -7.0, 0.7)), lens0=24)
shot_lights("run", V((3.5, -8.0, 0.6)), RNA, side=1, kmul=0.8, rmul=1.2)
hero.key(f, head=(18, 0, 0), body=(0, 0, 0), arm_r=A_REST)

# ---------------- 11 BREAD (3.2 s, medium-wide from the south-west): the baby comes round the end of the table, stops beside his chair,
# looks at him (he doesn't look up), tosses the bread onto the table next to the cake (villagers share bread), climbs onto the chair beside
# him and sits
f = S("bread")
BB0, BB1, BB2 = V((0.08, -1.55, 0)), V((0.08, 0.8, 0)), V((1.1, 0.8, 0))
snap(baby, f, loc=BB0, yaw=180)
walk(baby, f, f + 18, BB0, BB1, period=8, amp=34, arms=False, bob=0.04)
root(baby, f + 21, loc=BB1, yaw=near(180, 90))
walk(baby, f + 21, f + 30, BB1, BB2, yaw=near(180, 90), period=8, amp=30, arms=False, bob=0.03)
_yh = near(90, yaw_to(BB2, HEAD_C)); _yb = near(_yh, yaw_to(BB2, BREAD_POS))
root(baby, f + 34, loc=BB2, yaw=_yh)                                      # turns up to him
baby.key(f, arms=(-55, 0, 0)); baby.key(f + 30, arms=(-55, 0, 0), head=(0, 0, 0))
baby.key(f + 36, head=(-24, 0, 0)); baby.key(f + 46, head=(-22, 0, 4))      # looks at him, held (he doesn't look up)
root(baby, f + 46, loc=BB2, yaw=_yh); root(baby, f + 51, loc=BB2, yaw=_yb)
baby.key(f + 50, arms=(-70, 0, 0), head=(-12, 0, 0))
baby.key(f + 55, arms=(-130, 0, 0), head=(-18, 0, 0))                       # lifts the bread ...
baby.key(f + 58, arms=(-150, 0, 0))                                         # ... and tosses it onto the table
B_REL = f + 57
hide(BREAD_B, B_REL + 1, True)
hide(BREAD_T, B_REL + 1, False)
_b0 = BB2 + (BREAD_POS - BB2).normalized() * 0.0 + V((0.22, -0.23, 1.02))
_ap = (_b0 + BREAD_POS) / 2 + V((0, 0, 0.5))
for k in range(0, 11):
    t = k / 10
    p = _b0 * (1 - t) ** 2 + _ap * 2 * t * (1 - t) + BREAD_POS * t * t
    okey(BREAD_T, B_REL + 1 + k, loc=p, rot=(90 * t + 40 * (1 - t), 0, 90 + 200 * (1 - t)))
okey(BREAD_T, B_REL + 13, loc=BREAD_POS + V((0, 0, 0.02)), rot=(90, 0, 90))
okey(BREAD_T, B_REL + 15, loc=BREAD_POS, rot=(90, 0, 90))
EVENTS.append((B_REL + 1, "throw", None)); EVENTS.append((B_REL + 11, "place", None))
burst(B_REL + 11, BREAD_POS + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 64, arms=(-43, 0, 0), head=(-10, 0, 0))
_y0 = near(_yb, 90); _y1 = near(_y0, 0)
BABY_HOP = BABY_SEAT + V((0, 0, 0.06))
root(baby, f + 66, loc=BB2, yaw=_yb); root(baby, f + 70, loc=BB2, yaw=_y0)
stand_pose(baby, f + 70)
for k in range(0, 11, 2):                     # hops east onto the chair's step (legs along +X, away from the table), then turns to the table
    t = k / 10
    p = BB2.lerp(BABY_HOP, t); p.z = BB2.z * (1 - t) + BABY_HOP.z * t + 4 * 0.6 * t * (1 - t)
    root(baby, f + 72 + k, loc=p, yaw=_y0)
baby.key(f + 70, arms=(-178, 0, 0))                                        # happy hop, arms up (they clear the table and stair back)
baby.key(f + 72, leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
sit_pose(baby, f + 74, splay=10, arms=(-178, 0, 0), head=(-8, 0, 0), leg_r=(-60, 0, -10), leg_l=(-60, 0, 10))
root(baby, f + 83, loc=BABY_HOP, yaw=_y0)          # lands 6 cm high (crossed arms clear the table and the stair back), turns, settles
root(baby, f + 89, loc=BABY_HOP, yaw=_y1)
root(baby, f + 92, loc=BABY_SEAT, yaw=_y1)
baby.key(f + 89, arms=(-178, 0, 0), head=(-8, 0, 20), leg_r=(-60, 0, -10), leg_l=(-60, 0, 10))
baby.key(f + 92, leg_r=(-84, 0, -10), leg_l=(-84, 0, 10))
baby.key(E("bread"), arms=(-178, 0, 0))                                    # keeps cheering to the cut
root(baby, E("bread"), loc=BABY_SEAT, yaw=_y1)
EVENTS.append((f + 82, "land", {"rig": "Baby"}))
baby.key(E("bread"), head=(-12, 0, 26))
hero.key(f, head=(18, 0, 0), body=(0, 0, 0)); hero.key(E("bread"), head=(19, 0, 0), body=(0, 0, 0))
BRA, BRL = hfcam((1.11, -0.43, 1.45), 238, 4.2, 30, dz=1.9)          # high from the south-west, follows the baby round the table end
BRA2, BRL2 = hfcam((2.21, 0.42, 1.6), 238, 4.2, 30, dz=1.9)
shot("bread", BRA, BRL, BRA2, BRL2, lens0=30)
shot_lights("bread", V((1.1, 0.95, 0.9)), BRA, side=1, kmul=2.1, rmul=1.0, subj2=HEAD_C, r2mul=0.7, dist=2.3)
key_light("bread", V((0.0, -0.8, 2.1)), V((1.2, 0.9, 0.8)), 80, (1.0, 0.8, 0.6), o=FILL)
lkey(TABLE_POOL, f, 8.0)

# ---------------- 12 LIFT (2.2 s, close-up): he slowly lifts his head, sees the bread beside the cake, turns to the baby; the brows soften
f = S("lift")
hide(RAIN2, f, True)
baby.key(f, arms=(-30, 0, 0))
hero.key(f, head=(19, 0, 0), body=(0, 0, 0))
hero.key(f + 8, head=(19, 0, 0))
hero.key(f + 26, head=(20, 0, -56), body=(0, 0, 0))                # notices the bread (down to his right)
eyes(f + 22, 2.4)
hero.key(f + 36, head=(20, 0, -57))
hero.key(f + 54, head=(18, 0, -66), body=(0, 0, 0))                # turns to the baby beside him
face(f + 38, "soft"); eyes(f + 42, 3.4); eyeglow(f + 42, 1.1)
hero.key(E("lift"), head=(17, 0, -67), body=(0, 0, 0))
LFA, LFL = hfcam((2.88, 0.7, 1.76), 225, 1.5, 85, dz=0.3)        # right-front: he turns toward the lens (bread, baby)
shot("lift", LFA, LFL, *push(LFA, LFL, 0.08), lens0=85)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)

# ---------------- 13 BABYTILT (1.5 s, two-shot): the baby on the chair looks up at him and tilts its big head; he looks down at it
f = S("babytilt")
hero.key(f, head=(17, 0, -67), body=(0, 0, 0))
baby.key(f, head=(-12, 0, 26)); baby.key(f + 10, head=(-20, -16, 30)); baby.key(E("babytilt"), head=(-20, -18, 30))
BTA, BTL = hfcam((2.45, 0.7, 1.5), 255, 2.6, 50, dz=0.5)
shot("babytilt", BTA, BTL, BTA + V((0.02, 0.06, 0)), BTL, lens0=50)
shot_lights("babytilt", V((2.5, 0.8, 1.4)), BTA, side=1, kmul=0.9, rmul=1.0, subj2=HEAD_C, r2mul=0.5)

# ---------------- 14 DOORS (1.3 s): frontal on H3: the door opens and villager B steps out into the rain, looking up at the hill
def door_step(r_, n, hn, p0, p1, d0, look_yaw):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    okey(r_["arms"], f0 - 1, scale=(1, 1, 1)); okey(r_["arms"], f0, scale=(0.85, 1, 1)); okey(r_["arms"], E(n), scale=(0.85, 1, 1)); okey(r_["arms"], E(n) + 1, scale=(1, 1, 1))
    # (crossed arms 0.91 m wide vs a 0.81 m gap between the jamb and the open leaf: narrowed 15% while passing the door)
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + 4, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (7.095, -12.9, 0), (7.095, -10.85, 0), 1, 24)
door("H1", S("doorsB") + 4, True, dur=7); lkey(INTERIOR["H1"], S("doorsB") + 4, 180); lkey(INTERIOR["H1"], S("doorsB") + 10, 320)
EVENTS.append((S("doorsB") + 9, "hmm", {"rig": "VillagerA"}))
DSA, DSL = V((7.75, -7.55, 1.55)), V((7.0, -11.3, 1.12))
shot("doors", DSA, DSL, DSA + V((-0.05, -0.12, 0)), DSL, lens0=24)
shot_lights("doors", V((7.0, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 15 DOORSB (1.2 s): frontal on H4: villager C comes out too; the cat trots out of the baby's house behind
f = S("doorsB")
door_step(vC, "doorsB", "H4", (13.095, -12.9, 0), (13.095, -10.9, 0), 0, 40)
hide(vB, f, True)
hide(cat, f, False)
snap(cat, f, loc=(0, -12.6, 0.035), yaw=180)
quad_walk(cat, f + 2, E("doorsB"), (0, -12.6, 0.035), (0, -10.9, 0.035), period=10, amp=30)
EVENTS.append((f + 8, "meow", None))
DBA, DBL = V((12.3, -7.7, 1.55)), V((13.0, -11.3, 1.12))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.12, 0)), DBL, lens0=24)
shot_lights("doorsB", V((13.0, -11.0, 1.5)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 16 GOLEM (1.4 s): low and frontal on the bank: the iron golem steps out between the houses, a poppy in its hand
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 40)
GOA, GOB = V((3.5, -15.2, 0)), V((3.5, -10.8, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem"), GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-52, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem"), head=(10, 0, -8))
for fs in range(f + 7, E("golem"), 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.4, 0.55)), V((3.5, -11.5, 1.75))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=2.2, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 3800, (0.78, 0.85, 1.0))
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 1300, (1.0, 0.72, 0.45), o=FILL)
cam_fill("doors", V((7.6, -8.6, 2.6)), 260); cam_fill("doorsB", V((12.4, -8.7, 2.6)), 260)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 17 SIT (3.2 s, high medium-wide from the south-west): A (west end) and B (south) already sit; C walks in and hops onto
# the east-end chair; the cat jumps onto the chair at his left; the golem walks up and stands behind him (too tall to sit)
f = S("sit")
for r_, k_ in ((vA, "W"), (vB, "S2")):
    hide(r_, f, False); snap(r_, f, loc=guest_seat(k_), yaw=SEATS[k_][1]); sit_pose(r_, f, splay=6, head=(-4, 0, 0))
vA.key(f + 20, head=(-8, 0, 10)); vB.key(f + 14, head=(-10, 0, 8))
hide(vC, f, False)
VC0, VC1 = V((6.9, -1.3, 0)), V((4.8, -1.15, 0))
snap(vC, f, loc=VC0, yaw=near(180, yaw_to(VC0, VC1)))
walk(vC, f, f + 24, VC0, VC1, period=16, amp=24, arms=False, sound=True)
root(vC, f + 28, loc=VC1, yaw=near(yaw_of(vC), 270))         # turns to the table first, then hops sideways onto the step
stand_pose(vC, f + 28)
_e0 = near(yaw_of(vC), 270); _e1 = _e0
VC2 = guest_seat("E") + V((0, -0.7, 0))                        # hops up onto the south edge of the step (legs south of the table edge) ...
for k in range(0, 9, 2):
    t = k / 8
    p = VC1.lerp(VC2, t); p.z = VC1.z * (1 - t) + VC2.z * t + 4 * 0.42 * t * (1 - t)
    root(vC, f + 30 + k, loc=p, yaw=_e0)
vC.key(f + 30, leg_r=(-14, 0, 0), leg_l=(12, 0, 0))
sit_pose(vC, f + 38, splay=6, head=(-6, 0, 0))
root(vC, f + 39, loc=VC2, yaw=_e0)
root(vC, f + 45, loc=guest_seat("E"), yaw=_e1)                    # ... and shuffles in to the table
EVENTS.append((f + 40, "sit", None)); EVENTS.append((f + 44, "hmm", {"rig": "VillagerC"}))
hide(cat, f, False)
CT0, CT1 = V((5.9, 2.35, 0.035)), V((4.3, 2.35, 0.035))       # the cat trots in behind the chairs, then leaps onto the cat chair's high step
snap(cat, f, loc=CT0, yaw=450); cat_pose(f, False)
quad_walk(cat, f, f + 18, CT0, CT1, yaw=450, period=10, amp=34)
root(cat, f + 20, loc=CT1, yaw=450); root(cat, f + 24, loc=CT1, yaw=360)   # turns to face the table
cat_pose(f + 24, False)
for k in range(0, 11, 2):
    t = k / 10
    p = CT1.lerp(CAT_SEAT, t); p.z = CT1.z * (1 - t) + CAT_SEAT.z * t + 4 * 0.75 * t * (1 - t)
    root(cat, f + 26 + k, loc=p, yaw=360)
cat.key(f + 26, fl=(30, 0, 0), fr=(30, 0, 0), hl=(40, 0, 0), hr=(40, 0, 0))     # paws tucked back over the stair back
root(cat, f + 40, loc=CAT_SEAT, yaw=360)
cat_pose(f + 34, True)
EVENTS.append((f + 36, "land", {"rig": "Cat"})); EVENTS.append((f + 42, "meow", None))
hide(golem, f, False)
GW0 = V((6.9, 4.7, 0))                                           # from behind the party (north-east), well clear of the cat's chair
snap(golem, f, loc=GW0, yaw=near(270, yaw_to(GW0, GOLEM_STAND)))
walk(golem, f + 10, f + 64, GW0, GOLEM_STAND, period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
root(golem, f + 72, loc=GOLEM_STAND, yaw=near(yaw_of(golem), GOLEM_YAW))
rest(golem, f + 72, arm_r=(-22, 0, 4), head=(14, 0, 0))
for fs in range(f + 17, f + 64, 15):
    EVENTS.append((fs, "golem_step", None))
hide(baby, f, False); snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-30, 0, 0), head=(-12, 0, 20))
hide(BREAD_B, f, True)                                                     # (unhiding the rig re-shows its attached bread)
snap(hero, f, loc=HERO_SEAT, yaw=0)
hero.key(f, head=(4, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
hero.key(f + 16, head=(2, 0, -50), body=(0, 0, 0))                 # looks at the villager on his right ...
hero.key(f + 36, head=(-3, 0, 40))                                  # ... and at the one sitting down on his left
hero.key(E("sit"), head=(-2, 0, 30))
STA, STL = V((1.2, -5.0, 3.4)), V((3.4, 0.3, 1.2))
shot("sit", STA, STL, STA + V((0.1, 0.12, -0.04)), STL, lens0=22)
shot_lights("sit", V((3.0, 0.0, 1.5)), STA, side=1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=3.0)
key_light("sit", V((3.0, -3.2, 3.2)), V((3.0, 0.0, 1.6)), 180, (1.0, 0.8, 0.6), o=FILL)
lkey(TABLE_POOL, f, 8.0)

# ---------------- 18 RELIGHT (2.6 s, medium-wide): flint and steel again: the candle lights, everyone's faces turn warm
f = S("relight")
show_item(FLINT, f, E("relight"))
face(f, "soft"); eyes(f, 3.2); eyeglow(f, 1.0)
hero.key(f, head=(-2, 0, 0), body=B_REST, arm_r=A_TREST)
strike_from_trest(f + 10, dur=14, head=(-6, 0, -2))
hero.key(f + 25, arm_r=(-152, 15, 8), body=B_STRIKE)
sparks(f + 26, WICK + V((-0.04, 0.1, 0.04)), n=14)
EVENTS.append((f + 26, "ignite", {"x": 3}))
candle(3, f + 28, True)
lkey(TABLE_POOL, f + 27, 8.0); lkey(TABLE_POOL, f + 36, 28.0)
hero.key(f + 32, arm_r=A_STRIKE)
back_to_trest(f + 40, dur=14, head=(-4, 0, 0))
hero.key(E("relight"), head=(-3, 0, 6))
face(f + 44, "smile")
for r_ in (vA, vB, vC):
    r_.key(f + 30, head=(-4, 0, 0)); r_.key(f + 38, head=(6, 0, 0)); r_.key(f + 46, head=(-2, 0, 0))   # nods
EVENTS.append((f + 40, "hmm", {"rig": "VillagerA"}))
RLA, RLL = hfcam((2.95, 0.4, 1.6), 244, 4.4, 26, dz=1.3)
shot("relight", RLA, RLL, *push(RLA, RLL, 0.04), lens0=26)
shot_lights("relight", HEAD_C, RLA, side=1, kmul=0.8, rmul=1.0, subj2=V((2.0, -0.82, 1.7)), r2mul=0.5)

# ---------------- 19 CLEAR (2.2 s, low from the south looking up): the rain stops, the clouds part, stars: everyone looks up
f = S("clear")
hide(FLINT, f, True)
rain_alpha(f, 0.42); rain_alpha(f + 26, 0.0)
for o in RAIN_OBJS:
    hide(o, f + 27, True)
for o in SPLASHES:
    hide(o, f + 20, True)
EVENTS.append((f, "rain_stop", None))
cover_key(f, 1.0); cover_key(f + 34, 0.0)
okey(CLOUD_W, f, loc=(0, 0, 0)); okey(CLOUD_W, E("poppy"), loc=(-80, 0, 0))
okey(CLOUD_E, f, loc=(0, 0, 0)); okey(CLOUD_E, E("poppy"), loc=(80, 0, 0))
sky_key(f, clear=0.0); sky_key(f + 40, clear=1.0); moon_key(f, 0.35); moon_key(f + 40, 1.5)
hero.key(f, head=(-3, 0, 6), arm_r=A_TREST, arm_l=A_TL)
for r_, d in ((hero, 18), (vA, 12), (vB, 16), (vC, 14), (baby, 20), (golem, 22)):
    r_.key(f + d, head=(-6, 0, 0) if r_ is not golem else (6, 0, 0))
    r_.key(f + d + 14, head=(-30, 0, 0) if r_ is not golem else (-24, 0, 0))
    r_.key(E("clear"), head=(-34, 0, 2) if r_ is not golem else (-28, 0, 0))
cat.key(f + 20, head=(-30, 0, 0))
CLA, CLL = V((3.8, -4.3, 0.85)), V((3.0, 0.6, 4.0))
shot("clear", CLA, CLL, CLA + V((0, 0, 0.05)), CLL + V((0, 0, 0.6)), lens0=20)
shot_lights("clear", V((3.0, 0.3, 1.6)), CLA, side=1, kmul=0.8, rmul=0.9, dist=2.8)
lkey(TABLE_POOL, f, 28)

# ---------------- 20 POPPY (3.0 s, medium-wide from the south-east): the golem behind him holds its poppy out over his shoulder;
# he turns, takes it in his left hand, looks at it and smiles
f = S("poppy")
face(f, "soft")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-6, 0, 0))
vC.key(f + 24, head=(-6, 0, -30)); vB.key(f + 26, head=(-6, 0, 24))
baby.key(f, head=(-10, 0, 20)); baby.key(f + 30, head=(-16, 0, 34))
hero.key(f, head=(-6, 0, 0), body=B_REST, arm_r=A_REST, arm_l=A_TL)
snap(golem, f, loc=GOLEM_STAND, yaw=GOLEM_YAW)
golem.key(f, arm_r=(-22, 0, 4), head=(14, 0, 0), body=(0, 0, 0))
golem.key(f + 4, arm_r=(-26, 0, 4))
golem.key(f + 16, arm_r=G_GIVE, head=(20, 0, 0))                        # raises the poppy (standing back: the arm clears the stair back)
walk(golem, f + 12, f + 24, GOLEM_STAND, GOLEM_GIVE, yaw=GOLEM_YAW, period=24, amp=14, arms=False, sound=False, ramp=False, lean=0)
golem.key(f + 24, head=(26, 0, 0))                                      # one step in: the poppy over his left shoulder
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(72, 0, 0))
EVENTS.append((f + 18, "golem_step", None))
hero.key(f + 10, head=(-6, 0, 0))
hero.key(f + 18, head=(-22, 0, 30), body=(0, 0, 0))                    # notices, looks up at it over his shoulder
hero.key(f + 18, arm_l=A_TL)
hero.key(f + 23, arm_l=L_UP_PATH[0])
hero.key(f + 28, arm_l=L_UP_PATH[1])
hero.key(f + 33, arm_l=L_UP)                                           # reaches up under the golem's hand: takes it
hide(POPPY_H, 0, True); hide(POPPY_H, f + 35, False)
hide(POPPY_G, f + 35, True)
EVENTS.append((f + 35, "pop_soft", None))
hero.key(f + 38, arm_l=L_UP, head=(-20, 0, 26))
hero.key(f + 50, arm_l=L_NEAR, head=(-6, 0, 30), body=B_NEAR)           # brings it in beside his face, looks at it
hero.key(f + 70, arm_l=L_NEAR, head=(-4, 0, 22))
golem.key(f + 40, arm_r=G_GIVE)
walk(golem, f + 40, f + 52, GOLEM_GIVE, GOLEM_STAND, yaw=GOLEM_YAW, period=24, amp=14, arms=False, sound=False, ramp=False, lean=0)
golem.key(f + 54, arm_r=G_GIVE)
golem.key(f + 68, arm_r=(-18, 0, 4), body=(0, 0, 0), head=(18, 0, 0))   # steps back, lowers the arm
face(f + 48, "smile")
PPA, PPL = hfcam((3.5, 1.3, 1.85), 280, 3.6, 35, dz=1.6)          # high front: hero, golem behind, cat between; over villager C
shot("poppy", PPA, PPL, *push(PPA, PPL, 0.05), lens0=26)
shot_lights("poppy", V((3.6, 1.0, 1.9)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=GOLEM_STAND + V((0, 0, 2.2)), r2mul=0.7, dist=2.8)

# ---------------- 21 FIREWORK (2.6 s, low from the south-east): he sets a rocket on the table; it launches and bursts over the party
f = S("firework")
show_item(ROCKET_H, f, f + 21)
hero.key(f, arm_r=A_REST, arm_l=L_NEAR, head=(-4, 0, 10), body=B_NEAR)
hero.key(f + 2, arm_r=A_REST, head=(6, 0, -20))
hero.key(f + 12, arm_r=(-100, 0, -36), head=(8, 0, -22), body=B_NEAR)   # lifts the rocket a little ...
hero.key(f + 18, arm_r=A_ROCKET, head=(10, 0, -24))                     # ... and "uses" it: the rocket stands on the table
hero.key(f + 28, arm_r=A_REST, head=(-8, 0, -6)); hero.key(f + 38, arm_r=A_REST, head=(-34, 0, 0))
firework(f + 22, ROCKET_POS + V((0, 0, 0.18)), (2.8, 0.3, 13.5), f + 46)
for r_ in (vA, vB, vC):
    r_.key(f + 26, head=(-8, 0, 0)); r_.key(f + 38, head=(-40, 0, 4))
baby.key(f + 28, head=(-40, 0, 0)); cat.key(f + 30, head=(-34, 0, 0))
golem.key(f + 30, head=(-26, 0, 0))
FWA, FWL = V((3.9, -2.2, 1.25)), V((2.6, 0.3, 2.6))
shot("firework", FWA, FWL, FWA + V((-0.04, 0.05, 0.04)), FWL, lens0=20)
shot_lights("firework", V((3.0, 0.2, 1.6)), FWA, side=1, kmul=0.7, rmul=0.8, dist=2.8)

# ---------------- 22 FINAL (4 s, rock steady, eases onto the hook's framing): candle light, his smile, the poppy, the baby beside him
f = S("final")
snap(hero, f, loc=HERO_SEAT, yaw=0)
sit_pose(hero, f, body=B_NEAR, head=(10, 0, -55), arm_l=L_NEAR, arm_r=A_REST)
face(f, "smile"); eyes(f, 2.6); eyeglow(f, 0.9)
hero.key(f + 50, head=(12, 0, -58)); hero.key(f + 84, head=(2, 0, -24)); hero.key(E("final"), head=(-2, 0, -8))
snap(baby, f, loc=BABY_SEAT, yaw=0); sit_pose(baby, f, splay=10, arms=(-30, 0, 0), head=(-22, 0, 40))
baby.key(f + 46, head=(-24, -12, 42)); baby.key(f + 90, head=(-24, -12, 42))
snap(golem, f, loc=GOLEM_STAND, yaw=GOLEM_YAW); rest(golem, f, arm_r=(-18, 0, 4), head=(16, 0, 0))
for r_ in (vA, vB, vC):
    r_.key(f, head=(-4, 0, 0))
cat.key(f, head=(0, 0, 0))
FA0, FL0 = V((2.6, -1.3, 3.0)), V((2.5, 0.75, 1.85))               # v4: close on him + the baby (camera east of villager B) ...
shot("final", FA0, FL0, FIN_A, FIN_L, lens0=26, lens1=26)
ck(f + 44, FA0 + V((0.03, -0.06, 0.02)), FL0, 26)                       # ... hold the smile, then pull back up and over B
_fm = 0.5
ck(f + 80, FA0.lerp(FIN_A, _fm) + V((0, 0, 0.35)), FL0.lerp(FIN_L, _fm), 26)
ck(E("final") - 10, FIN_A, FIN_L, 26)                                    # settles on the hook framing (loop)
shot_lights("final", HEAD_C, FIN_A, side=1, kmul=0.7, rmul=0.8, subj2=BABY_HEAD, r2mul=0.5)
lkey(TABLE_POOL, f, 26)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))
