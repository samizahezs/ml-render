
# ================================================================== positions
HEAD_C = V((0.32, 0.0, 1.62))                  # Herobrine's face (seated)
WALK_Y = 0.72 
LANE_Y = 0.95                                  # north walkway (in front of the table's north edge)
BREAD_POS = V((0.63, -0.24, 1.0 + 0.012))       # in the bite gap of his cake, the bite faces him (west side)
FIN_A, FIN_L = V((2.3, 1.55, 2.15)), V((0.6, 0.3, 1.35))      # shot 1 start == final frame (loop)
def guest_head(x):
    return V((x, -0.76, 1.62))

# ================================================================== initial state
for r_ in (hero, baby, vA, vB, vC, trader, golem):
    rest(r_, 0)
for r_ in (llama1, llama2):
    rest(r_, 0)
cat_pose(0, False)
root(hero, 0, loc=HERO_SEAT, yaw=90); sit_pose(hero, 0, body=(8, 0, 0), head=(6, 0, 0))
face(0, None); eyes(0, 7.0); eyeglow(0, 2.0)
for r_ in (baby, vA, vB, vC, trader, golem, llama1, llama2, cat):
    hide(r_, 0, True)
root(baby, 0, loc=(0, -13.5, 0), yaw=180)
root(vA, 0, loc=(-6, -13.6, 0), yaw=180); root(vB, 0, loc=(6, -12.85, 0), yaw=180); root(vC, 0, loc=(12, -12.75, 0), yaw=180)
root(cat, 0, loc=(0.6, -13.6, 0), yaw=180)
root(golem, 0, loc=(3.5, -21.0, 0), yaw=180)
root(trader, 0, loc=(9.0, -3.2, 0), yaw=270); root(llama1, 0, loc=(10.8, -3.0, 0), yaw=270); root(llama2, 0, loc=(12.6, -3.3, 0), yaw=270)
for x in GUEST_X:
    pass
sky_key(0, clear=0.0, strength=1.0); moon_key(0, 0.35); rain_alpha(0, 0.42)
hide(moon_disc, 0, True); hide(moon_disc, S("clear") + 20, False)
hide(RAIN2, 0, True)
show_item(FLINT, 0, S("clock") + 11)
lkey(TABLE_POOL, 0, 40)
EVENTS.append((0, "rain_start", None))

def hero_breathe(f0, f1, base_body=8, amp=1.5, period=60):
    for f in range(f0, f1, period // 2):
        k = ((f - f0) // (period // 2)) % 2
        hero.key(f, body=(base_body + (amp if k else 0), 0, 0))

# ---------------- 1 HOOK: darkness + rain, two glowing eyes; flint and steel lights his candle; the flame reveals his face
f = S("hook")
A1, L1 = push(FIN_A, FIN_L, 0.30)
shot("hook", FIN_A, FIN_L, A1, L1, lens0=28)
shot_lights("hook", HEAD_C, FIN_A, side=1, kmul=0.0, rmul=0.7, fmul=0.3)
hero.key(f, body=(12, 0, 0), head=(-6, 0, 6), arm_r=(-128, 0, 24), arm_l=(-24, 0, 0))
hero.key(f + 7, arm_r=(-136, 0, 22))                      # wind up
hero.key(f + 10, arm_r=(-146, 0, 26))                     # strike
sparks(f + 10, CAKES[1]["tip"] + V((-0.12, -0.08, 0.06)), n=10)
EVENTS.append((f + 10, "ignite", {"x": 1}))
candle(1, f + 12, True)
hero.key(f + 16, arm_r=(-128, 0, 22))
hero.key(f + 30, body=(10, 0, 0), arm_r=(-50, 0, 8), head=(-8, 0, 4))     # draws the hand back, keeps staring at the flame
hero.key(f + 54, body=(9, 0, 0), arm_r=(-34, 0, 6), head=(-8, 0, 3))
lkey(TABLE_POOL, f, 0.0); lkey(TABLE_POOL, f + 11, 0.0); lkey(TABLE_POOL, f + 20, 14.0)
for x in GUEST_X:                                         # the guest candles are lit before the film starts (seen in the wide)
    candle(x, S("wide"), True)
    hide(CAKES[x]["on"], 0, True); hide(CAKES[x]["off"], 0, False)

# ---------------- 2 WIDE: long table in the rain, 5 empty chairs, lit candle cakes, Herobrine alone at the head
f = S("wide")
WA, WL = V((7.4, 3.2, 3.4)), V((1.6, -0.2, 1.0))
shot("wide", WA, WL, WA + V((-0.2, -0.1, -0.06)), WL, lens0=26)
shot_lights("wide", HEAD_C, WA, side=1, kmul=0.9, rmul=0.9, fmul=0.6, dist=2.4)
lkey(TABLE_POOL, f, 40)
hero.key(f, body=(6, 0, 0), head=(4, 0, -8), arm_r=(-22, 0, 2), arm_l=(-22, 0, 0))
hero.key(f + 30, head=(2, 0, -24))                       # looks down the path toward the village (hoping)
hero.key(f + 58, head=(2, 0, -26))

# ---------------- 3 LOOK: rim-lit over his shoulder: he turns his head toward the village across the river
f = S("look")
hero.key(f, head=(2, 0, -26), body=(6, 0, 0))
hero.key(f + 9, head=(-2, 0, -60), body=(6, 0, -6))                 # turns to the lit windows (eased, body follows)
hero.key(E("look"), head=(-3, 0, -63), body=(6, 0, -7))
LKA, LKL = V((1.62, -0.85, 1.85)), V((0.4, -0.08, 1.6))
shot("look", LKA, LKL, *push(LKA, LKL, 0.06), lens0=30)
shot_lights("look", HEAD_C, LKA, side=-1, kmul=1.0, rmul=1.4, fmul=1.0, dist=1.6)
def key_light(n, loc, tgt, energy, color, size=45, o=None):
    """extra hand-placed key for one shot (keyed constant on its first frame)."""
    o = o or KEY
    _aim(o, loc, tgt); f0 = S(n)
    o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
    o.data.color = mc.srgb(color); o.data.energy = energy
    o.data.keyframe_insert("color", frame=f0); o.data.keyframe_insert("energy", frame=f0)
key_light("look", HEAD_C + V((-0.9, 0.8, 0.6)), HEAD_C, 90, (0.62, 0.74, 1.0), o=RIM2)    # cold rim on the hair edge   # cold kicker on cheek + hair edge

# ---------------- 3a SHUT1: his POV, telephoto on the H3 window: villager B looks straight at him, frowns, shuts the trapdoor
def window_villager(r_, n, wx, look_yaw, t_look, t_away):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=(wx, -11.86, 0), yaw=180)
    r_.key(f0, head=(-2, 0, look_yaw * 0.4)); r_.key(f0 + t_look, head=(-4, 0, look_yaw))
    r_.key(f0 + t_look + 6, head=(-5, 0, look_yaw))
    r_.key(f0 + t_away, head=(6, 0, -12)); r_.key(f0 + t_away + 6, head=(8, 0, -24))
    hide(r_, E(n) + 1, True)
f = S("shut1")
window_villager(vB, "shut1", 6.0, 26, 5, 15)
SH1_L = V((6.0, -11.8, 1.66)); SH1_A = SH1_L + V((-0.447, 0.894, 0)) * 4.6 + V((0, 0, 0.12))
shot("shut1", SH1_A, SH1_L, SH1_A + V((0.06, -0.12, 0)), SH1_L, lens0=75)
shot_lights("shut1", SH1_L, SH1_A, side=-1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut1", V((5.2, -10.3, 2.45)), SH1_L, 95, (0.85, 0.9, 1.0))
shutter("H3_6", f + 17)
hero.key(f, head=(-3, 0, -63))

# ---------------- 3b SHUT2: same POV idea on H4: villager C looks, turns away, shuts its trapdoor too
f = S("shut2")
window_villager(vC, "shut2", 12.0, 25, 8, 22)
SH2_L = V((12.0, -11.8, 1.62)); SH2_A = SH2_L + V((-0.42, 0.907, 0)) * 4.9 + V((0, 0, 0.16))
shot("shut2", SH2_A, SH2_L, SH2_A + V((0.1, -0.1, 0)), SH2_L, lens0=72)
shot_lights("shut2", SH2_L, SH2_A, side=1, kmul=0.0, rmul=0.4, fmul=0.6, dist=1.4)
key_light("shut2", V((11.3, -10.3, 2.45)), SH2_L, 95, (0.85, 0.9, 1.0))
shutter("H4_12", f + 25)

# ---------------- 4a CLOCK: he swaps the flint and steel for a clock and looks at it
f = S("clock")
eyes(f - 1, 7.0); eyes(f, 3.2); eyeglow(f - 1, 2.0); eyeglow(f, 1.0)          # close-ups: less bloom so the face acts
hide(vC, f, True)
hero.key(f, head=(-2, 0, -50), body=(6, 0, 0), arm_r=(-22, 0, 2), arm_l=(-22, 0, 0))
hero.key(f + 6, head=(10, 0, -6))
hero.key(f + 8, arm_r=(-14, 0, 2))                        # hotbar dip
hero.key(f + 14, arm_r=(-22, 0, 4))
for q, o in enumerate(CLOCKS):
    hide(o, f + 12 if q == 0 else 0, q != 0 or False)
hide(CLOCKS[0], 0, True); hide(CLOCKS[0], f + 12, False)
EVENTS.append((f + 12, "swap", None))
hero.key(f + 20, arm_r=(-70, 0, -22), head=(6, 0, -30), body=(6, 0, 0))   # brings it up beside the cake (eased, overlaps the head)
hero.key(f + 28, arm_r=(-110, 0, -40), head=(7, 0, -44), body=(5, 0, 0))
hero.key(f + 44, arm_r=(-111, 0, -40), head=(8, 0, -48))
CLOCK_P = V((0.8, -0.7, 1.5)); FACE_P = V((0.52, -0.15, 1.53))
CA_, CL_ = V((2.25, -1.05, 2.0)), V((0.62, -0.36, 1.5))
shot("clock", CA_, CL_, CA_ + V((-0.06, -0.02, 0)), CL_, lens0=26)
shot_lights("clock", HEAD_C, CA_, side=-1, kmul=1.0, rmul=1.2)
CC_A, CC_L = V((1.62, -1.12, 2.08)), V((0.55, -0.45, 1.56))
shot("clockcu", CC_A, CC_L, *push(CC_A, CC_L, 0.08), lens0=30)
shot_lights("clockcu", V((0.62, -0.4, 1.55)), CC_A, side=-1, kmul=0.9, rmul=1.2)

# ---------------- 4b CLOCKCU: insert on the clock in his hand, the hands turning: time passes; the rain gets heavier
f = S("clockcu")
hero.key(f, arm_r=(-111, 0, -40), head=(8, 0, -48), body=(5, 0, 0))
hero.key(f + 20, arm_r=(-112, 0, -40), head=(9, 0, -48))
hero.key(E("clockcu"), arm_r=(-110, 0, -39), head=(11, 0, -46), body=(6, 0, 0))     # sinks a little as time passes
step_ = 3
for k, ff in enumerate(range(f, E("clockcu") + 1, step_)):
    q = (k + 1) % 16
    for qq, o in enumerate(CLOCKS):
        hide(o, ff, qq != q)
hide(RAIN2, f, False)
EVENTS.append((f, "rain_heavy", None))
bolt(f + 28, (38, 40, 0), height=60, life=2, seed=3, flash=7000)
sky_key(f + 27, strength=1.0); sky_key(f + 28, strength=2.6); sky_key(f + 31, strength=1.0)
lkey(TABLE_POOL, f, 26)

# ---------------- 5a TRADER: a wandering trader and his llamas pass below; he stops and stares; Herobrine looks up, hopeful
f = S("trader")
for o in CLOCKS:
    hide(o, f, True)
EVENTS.append((f, "swap", None))
hide(trader, f, False); hide(llama1, f, False); hide(llama2, f, False)
hide(POTION, f, True); hide(POTION_L, f, True)
TR_STOP = V((3.1, -3.25, 0))
walk(trader, f, f + 30, (7.4, -3.25, 0), TR_STOP, yaw=270, period=18, amp=26, arms=False)
quad_walk(llama1, f, f + 32, (9.2, -3.05, 0), (5.0, -3.1, 0), yaw=270)
quad_walk(llama2, f, f + 34, (11.0, -3.35, 0), (6.8, -3.35, 0), yaw=270)
root(trader, f + 36, yaw=near(270, yaw_to(TR_STOP, HEAD_C)))
trader.key(f + 30, head=(0, 0, 0)); trader.key(f + 38, head=(-8, 0, 20))
hero.key(f, arm_r=(-22, 0, 2), head=(20, 0, -4), body=(10, 0, 0))
hero.key(f + 26, head=(16, 0, -30))
hero.key(f + 38, head=(-4, 0, -50), body=(4, 0, -4))                # lifts his head toward the trader: maybe a guest?
TA_, TL_ = V((3.2, 6.4, 5.4)), V((2.6, -2.2, 0.7))
shot("trader", TA_, TL_, TA_ + V((-0.2, -0.1, -0.05)), TL_, lens0=24)
shot_lights("trader", V((3.6, -3.2, 1.5)), TA_, side=-1, kmul=0.8, rmul=1.0, subj2=HEAD_C, r2mul=0.6, dist=2.6)

# ---------------- 5b VANISH: he drinks an invisibility potion and vanishes; the llamas look at the empty air
f = S("vanish")
show_item(POTION, f + 4, f + 22); show_item(POTION_L, f + 4, f + 16)
trader.key(f, head=(-8, 0, 20), arms=(0, 0, 0))
trader.key(f + 3, head=(-2, 0, 12))                                      # glances down at the bottle (anticipation)
trader.key(f + 5, arms=(-40, 0, 0), head=(4, 0, 6))
trader.key(f + 9, arms=(-84, 0, 0), head=(-10, 0, 4))
trader.key(f + 13, arms=(-108, 0, 0), head=(-26, 0, 2))                  # tips it back (head leads, arms follow)
trader.key(f + 17, arms=(-116, 0, 0), head=(-36, 0, 0))
trader.key(f + 21, arms=(-112, 0, 0), head=(-33, 0, 0))
EVENTS.append((f + 12, "drink", None))
swirl(f + 14, TR_STOP + V((0, 0, 0.1)), n=16, dur=24)
hide(trader, f + 22, True)
EVENTS.append((f + 22, "vanish", None))
llama1.key(f + 22, head=(0, 0, 0)); llama1.key(f + 28, head=(10, 0, -25))
llama2.key(f + 24, head=(0, 0, 0)); llama2.key(f + 30, head=(6, 0, 20))
quad_walk(llama1, f + 32, E("vanish"), (5.0, -3.1, 0), (4.2, -3.1, 0), yaw=270, head=(10, 0, -10))
TRH = TR_STOP + V((0, 0, 1.6))
VA_, VL_ = fcam(TRH, 128, 2.5, 24, dz=0.0, look_dz=-0.15)
shot("vanish", VA_, VL_, VA_ + V((0.04, -0.04, 0)), VL_, lens0=24)
shot_lights("vanish", TRH, VA_, side=1, kmul=1.0, rmul=1.0)

# ---------------- 6a EAT: his head drops; he eats one slice of his own cake; his candle pops off and is picked up
f = S("eat")
hide(llama1, f, True); hide(llama2, f, True)
face(f, None); face(f + 8, "sad")
eyes(f, 3.2); eyes(f + 20, 2.2); eyeglow(f, 1.0); eyeglow(f + 20, 0.7)
hero.key(f, head=(-2, 0, -44), body=(4, 0, -4), arm_r=(-22, 0, 2))
hero.key(f + 6, head=(4, 0, -30))
hero.key(f + 18, head=(12, 0, -4), body=(6, 0, 0))                  # slow drop
hero.key(f + 16, arm_r=(-22, 0, 2))
hero.key(f + 23, arm_r=(-74, 0, 14), body=(10, 0, 0))              # reaches into the cake
hide(CAKES[1]["full"], f + 24, True); hide(CAKES[1]["bit"], f + 24, False)
candle_gone(1, f + 24)
burst(f + 24, V((0.62, 0.0, 1.45)), 7, CRUMB_MAT, spread=0.3, up=0.6, size=0.03, life=12, floor=1.0)
show_item(CANDLE_ITEM, f + 24, f + 29)
_cp = CAKES[1]["tip"] - V((0, 0, 0.2))
okey(CANDLE_ITEM, f + 24, loc=_cp, rot=(0, 0, 0)); okey(CANDLE_ITEM, f + 26, loc=_cp + V((0, 0, 0.18)), rot=(0, 0, 60))
okey(CANDLE_ITEM, f + 28, loc=V((0.4, 0.0, 1.2)), rot=(0, 0, 120), scale=1.0); okey(CANDLE_ITEM, f + 29, scale=0.3)
EVENTS.append((f + 27, "pop", None))
hero.key(f + 30, arm_r=(-118, 0, 30), head=(8, 0, 0))              # to his mouth
for k in (30, 36, 42):
    burst(f + k, HEAD_C + V((0.3, -0.02, -0.12)), 4, CRUMB_MAT, spread=0.25, up=0.5, size=0.025, life=10, floor=1.0)
    EVENTS.append((f + k, "eat", None))
hero.key(f + 38, arm_r=(-112, 0, 28), head=(10, 0, 0))
hero.key(f + 44, arm_r=(-60, 0, 10), head=(14, 0, 0))
EA_, EL_ = V((1.62, -0.42, 1.88)), V((0.5, -0.08, 1.52))
shot("eat", EA_, EL_, *push(EA_, EL_, 0.06), lens0=26)
shot_lights("eat", HEAD_C, EA_, side=-1, kmul=0.8)

def side_step(f0, x, y0, y1, ya, yb):
    """a small step (with a turn) between the walking lane and the reach stance at the table edge."""
    root(hero, f0, loc=(x, y0, 0), yaw=ya); root(hero, f0 + 4, loc=(x, y1, 0), yaw=yb)
    hero.key(f0 + 2, leg_r=(-14, 0, 0), leg_l=(10, 0, 0)); hero.key(f0 + 4, leg_r=(0, 0, 0), leg_l=(0, 0, 0))

# ---------------- 6b SNUFF: he walks the north side and pinches out the guests' candles with an empty hand
f = S("snuff")
snap(hero, f, loc=(2.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(10, 0, 0), head=(24, 0, 0))
hero.key(f, arm_r=(-90, 0, 6))
hero.key(f + 5, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(2, f + 6, False, snd="extinguish"); smoke(f + 6, CAKES[2]["tip"] + V((0, 0, 0.08)))
hero.key(f + 10, arm_r=(-20, 0, 0), body=(8, 0, 0))
side_step(f + 10, 2.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 15, f + 25, (2.25, LANE_Y, 0), (3.25, LANE_Y, 0), yaw=90, period=22, amp=18, bob=0.02, lean=8, head=(26, 0, 0))
side_step(f + 26, 3.25, LANE_Y, WALK_Y, 90, 0)
hero.key(f + 28, arm_r=(-40, 0, 0), body=(10, 0, 0), head=(26, 0, 0))
hero.key(f + 32, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(3, f + 33, False, snd="extinguish"); smoke(f + 33, CAKES[3]["tip"] + V((0, 0, 0.08)))
hero.key(E("snuff"), arm_r=(-140, 0, 6))
SNA, SNL = V((-0.25, 0.25, 1.95)), V((2.7, 0.4, 1.6))
shot("snuff", SNA, SNL, SNA + V((0.12, 0, 0)), SNL + V((0.4, 0, 0)), lens0=30)
shot_lights("snuff", V((2.3, WALK_Y, 1.55)), SNA, side=-1, kmul=0.9, rmul=1.0)

# ---------------- 6c DARK: the last candles go out; lightning; the darkest frame
f = S("dark")
candle(4, f, False)
snap(hero, f, loc=(5.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(7, 0, 0), head=(16, 0, 0), arm_r=(-90, 0, 6))
hero.key(f + 4, arm_r=(-150, 0, 6), body=(7, 0, 0))
candle(5, f + 5, False, snd="extinguish"); smoke(f + 5, CAKES[5]["tip"] + V((0, 0, 0.08)))
hero.key(f + 8, arm_r=(-30, 0, 0))
side_step(f + 7, 5.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 12, f + 19, (5.25, LANE_Y, 0), (6.25, LANE_Y, 0), yaw=90, period=20, amp=16, bob=0.02, lean=6, head=(22, 0, 0))
side_step(f + 20, 6.25, LANE_Y, WALK_Y, 90, 0)
hero.key(f + 21, arm_r=(-60, 0, 0)); hero.key(f + 25, arm_r=(-150, 0, 6), body=(7, 0, 0), head=(16, 0, 0))
candle(6, f + 26, False, snd="extinguish"); smoke(f + 26, CAKES[6]["tip"] + V((0, 0, 0.08)))
hero.key(f + 31, arm_r=(-6, 0, 0), body=(6, 0, 0), head=(26, 0, 0))
hero.key(E("dark"), arm_r=(-4, 0, 0), head=(28, 0, 0))
bolt(f + 30, (-6.0, 13.0, 0), height=50, life=2, seed=7, flash=2500, sun=3.6, sun_rot=(40, 0, 225))
sky_key(f + 29, strength=1.0); sky_key(f + 30, strength=2.0); sky_key(f + 31, strength=1.15); sky_key(f + 32, strength=1.7)
sky_key(f + 33, strength=1.0)
shake(f + 30, n=5, amt=0.06)
lkey(TABLE_POOL, f, 26); lkey(TABLE_POOL, f + 26, 4.0)
DKA, DKL = V((10.2, -5.6, 5.6)), V((4.4, 0.4, 0.9))
shot("dark", DKA, DKL, DKA + V((0.1, -0.1, 0.12)), DKL, lens0=22)
shot_lights("dark", V((5.4, WALK_Y, 1.5)), DKA, side=1, kmul=0.6, rmul=1.2, dist=2.6)

# ---------------- 7a DOOR: across the river, a door creaks open; a tiny figure
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("breadin") - 1)
root(baby, f, loc=(0, -13.2, 0), yaw=180); rest(baby, f)
door("H2", f + 3, True, dur=8)
walk(baby, f + 10, E("door"), (0, -13.2, 0), (0, -12.0, 0), yaw=180, period=10, amp=26, arms=False)
baby.key(f, arms=(-55, 0, 0))
lkey(INTERIOR["H2"], f, 180); lkey(INTERIOR["H2"], f + 8, 320)
DRA, DRL = V((1.6, -4.3, 1.25)), V((0.0, -11.8, 0.95))
shot("door", DRA, DRL, DRA + V((-0.05, -0.12, 0)), DRL, lens0=50)
shot_lights("door", V((0.0, -11.6, 1.0)), DRA, kmul=0.8, rmul=0.0)

# ---------------- 7b BACK: he walks back to his seat, head down; he does not look up
f = S("back")
snap(hero, f, loc=(4.2, LANE_Y, 0), yaw=270)
walk(hero, f, E("back"), (4.2, LANE_Y, 0), (3.1, LANE_Y, 0), yaw=270, period=26, amp=16, bob=0.02, lean=10, head=(34, 0, 0))
BKA, BKL = V((0.2, 2.0, 1.75)), V((3.6, WALK_Y, 1.35))
shot("back", BKA, BKL, BKA + V((0.15, -0.02, 0)), BKL, lens0=32)
shot_lights("back", V((3.5, WALK_Y, 1.5)), BKA, side=-1, kmul=0.6, rmul=1.2)

# ---------------- 8a RUN: the baby runs through the rain across the bridge, bread in its arms
f = S("run")
snap(baby, f, loc=(3.5, -10.5, 0), yaw=180)
walk(baby, f, E("run"), (3.5, -10.5, 0), (3.5, -5.8, 0), yaw=180, period=8, amp=40, arms=False, bob=0.05, lean=6)
baby.key(f, arms=(-55, 0, 0)); baby.key(E("run"), arms=(-55, 0, 0))
RNA, RNL = V((3.2, -4.4, 0.55)), V((3.5, -8.5, 0.8))
shot("run", RNA, RNL, RNA + V((0, 0.1, 0)), V((3.5, -7.0, 0.7)), lens0=24)
shot_lights("run", V((3.5, -8.0, 0.6)), RNA, side=1, kmul=0.8, rmul=1.2)
# Herobrine got back to his seat during the run
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(6, 0, 0), head=(22, 0, 0), arm_r=(-14, 0, 0), arm_l=(-14, 0, 0))

# ---------------- 8b BREAD: seen from across the table (high, his side): the baby walks up to him and lifts the bread (face to camera)
f = S("bread")
BB0, BB1 = V((2.55, -2.95, 0)), V((0.62, -0.9, 0))
snap(baby, f, loc=BB0, yaw=near(180, yaw_to(BB0, BB1)))
walk(baby, f, f + 13, BB0, BB1, period=8, amp=36, arms=False, bob=0.04)
_yh = near(yaw_of(baby), yaw_to(BB1, HEAD_C)); _yc = near(_yh, yaw_to(BB1, BREAD_POS))
root(baby, f + 13, loc=BB1, yaw=near(yaw_of(baby), yaw_to(BB0, BB1)))
root(baby, f + 16, loc=BB1, yaw=_yh)                                      # stops at his knee, turns up to him
baby.key(f, arms=(-55, 0, 0)); baby.key(f + 13, arms=(-55, 0, 0), head=(-10, 0, 0))
baby.key(f + 18, head=(-30, 0, 6))                                        # looks up at his face (held)
baby.key(f + 21, head=(-30, 0, 4))
root(baby, f + 21, loc=BB1, yaw=_yh); root(baby, f + 25, loc=BB1, yaw=_yc)
baby.key(f + 24, arms=(-110, 0, 0), head=(-18, 0, 0))                     # turns to the cake and lifts the bread
baby.key(f + 27, arms=(-150, 0, 0), head=(-24, 0, 0))
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
hero.key(E("bread"), body=(6, 0, 0), head=(22, 0, 0))
BRA, BRL = V((-0.78, -0.5, 1.2)), V((1.45, -1.95, 0.62))
shot("bread", BRA, BRL, BRA + V((0.0, 0.0, 0.05)), V((0.8, -1.2, 0.68)), lens0=27, lens1=23)
shot_lights("bread", V((0.9, -1.2, 0.8)), BRA, side=1, kmul=1.2, rmul=1.0, subj2=HEAD_C, r2mul=0.8)
key_light("bread", V((-0.3, -1.4, 1.9)), V((1.0, -1.3, 0.7)), 70, (1.0, 0.8, 0.6), o=FILL)   # warm table-side fill on the baby's face
lkey(TABLE_POOL, f, 14.0)

# ---------------- 8c BREADIN: insert: the little hands push the bread up into the gap the missing slice left
f = S("breadin")
hop(baby, f - 1, BB1, BB1, h=0.16, dur=6)
baby.key(f + 2, arms=(-158, 0, 0), head=(-26, 0, 0))
hide(BREAD_T, 0, True); hide(BREAD_T, f, False)
okey(BREAD_T, f, loc=V((0.64, -0.7, 1.34)), rot=(60, 0, 90))
okey(BREAD_T, f + 4, loc=BREAD_POS + V((0.02, -0.2, 0.24)), rot=(75, 0, 90))
okey(BREAD_T, f + 7, loc=BREAD_POS + V((0, 0, 0.03)), rot=(90, 0, 90))
okey(BREAD_T, f + 9, loc=BREAD_POS, rot=(90, 0, 90))
EVENTS.append((f + 7, "place", None))
burst(f + 7, BREAD_POS + V((0, 0, 0.04)), 4, CRUMB_MAT, spread=0.18, up=0.35, size=0.02, life=8, floor=1.0)
baby.key(f + 10, arms=(-60, 0, 0), head=(-14, 0, 0))
BB2 = V((1.3, -1.02, 0))
walk(baby, f + 12, f + 18, BB1, BB2, period=8, amp=30, arms=False)
root(baby, f + 19, yaw=near(yaw_of(baby), 90))
hop(baby, f + 20, BB2, BABY_SPOT, h=0.42, dur=6)
clear_after(baby, f + 26, f + 40)
root(baby, f + 27, loc=BABY_SPOT, yaw=90); root(baby, f + 29, loc=BABY_SPOT, yaw=180)
baby.key(f + 29, head=(-6, 0, 30))
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
BIL = BREAD_POS + V((0.02, -0.06, 0.04)); BIA = V((0.22, -1.28, 2.08))
shot("breadin", BIA, BIL, *push(BIA, BIL, 0.07), lens0=40)
shot_lights("breadin", BREAD_POS, BIA, side=1, kmul=0.9, rmul=0.9)
key_light("breadin", BREAD_POS + V((0.3, -0.9, 0.8)), BREAD_POS, 55, (1.0, 0.8, 0.6), o=FILL)

# ---------------- 9a LIFT: he slowly lifts his head, sees the bread, then the baby (slow push-in)
f = S("lift")
hide(RAIN2, f, True)
hero.key(f, body=(6, 0, 0), head=(22, 0, 0))
hero.key(f + 8, head=(22, 0, 0))
hero.key(f + 24, head=(24, 0, -22), body=(6, 0, 0))               # notices the bread
eyes(f + 22, 2.4)
hero.key(f + 34, head=(23, 0, -22))
hero.key(f + 52, head=(2, 0, -26), body=(6, 0, -4))               # lifts his head to the baby
face(f + 30, "soft"); eyes(f + 36, 3.6); eyeglow(f + 36, 1.1)
hero.key(E("lift"), head=(0, 0, -26))
baby.key(f, head=(-6, 0, 30)); baby.key(f + 40, head=(-6, 0, 34))
LFA, LFL = V((1.35, -1.0, 2.05)), V((0.42, -0.08, 1.5))
shot("lift", LFA, LFL, *push(LFA, LFL, 0.2), lens0=24)
shot_lights("lift", HEAD_C, LFA, side=-1, kmul=1.0, rmul=1.0)

# ---------------- 9b BABY: the baby tilts its big head at him
f = S("baby")
baby.key(f, head=(-6, 0, 34)); baby.key(f + 8, head=(-10, 18, 36)); baby.key(f + 20, head=(-10, 20, 36))
BYA, BYL = V((1.35, 0.45, 2.25)), V((2.0, -0.65, 1.35))
shot("baby", BYA, BYL, BYA + V((-0.03, -0.03, 0)), BYL, lens0=24)
shot_lights("baby", V((2.0, -0.74, 1.4)), BYA, side=1, kmul=0.9, rmul=1.0)
hero.key(f, head=(0, 0, -26))

# ---------------- 10a DOORS: frontal medium on H3: the door opens and villager B steps out into the rain, looking up at the hill
def door_step(r_, n, hn, p0, p1, d0, look_yaw):
    f0 = S(n)
    hide(r_, f0, False); rest(r_, f0)
    snap(r_, f0, loc=p0, yaw=180)
    door(hn, f0 + d0, True, dur=6)
    lkey(INTERIOR[hn], f0 + d0, 180); lkey(INTERIOR[hn], f0 + d0 + 5, 320)
    walk(r_, f0 + d0 + 4, E(n) - 2, p0, p1, period=14, amp=26, arms=False)
    r_.key(E(n) - 6, head=(-4, 0, look_yaw * 0.5)); r_.key(E(n), head=(-8, 0, look_yaw))   # looks over toward the table
    EVENTS.append((f0 + d0 + 7, "hmm", {"rig": r_.name}))
f = S("doors")
door_step(vB, "doors", "H3", (7.15, -12.9, 0), (7.15, -10.85, 0), 1, 24)
hide(vA, f, False); rest(vA, f); snap(vA, f, loc=(-6, -12.9, 0), yaw=180)
door("H1", S("doorsB") + 4, True, dur=7); lkey(INTERIOR["H1"], S("doorsB") + 4, 180); lkey(INTERIOR["H1"], S("doorsB") + 10, 320)
EVENTS.append((S("doorsB") + 9, "hmm", {"rig": "VillagerA"}))
DSA, DSL = V((7.75, -7.55, 1.55)), V((7.0, -11.3, 1.12))
shot("doors", DSA, DSL, DSA + V((-0.05, -0.12, 0)), DSL, lens0=24)
shot_lights("doors", V((7.0, -11.0, 1.5)), DSA, side=1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 10a2 DOORSB: frontal medium on H4: villager C comes out too; the cat's meow from H2 off screen
f = S("doorsB")
door_step(vC, "doorsB", "H4", (13.15, -12.9, 0), (13.15, -10.9, 0), 0, 40)
hide(vB, f, True)
hide(cat, f, False)
snap(cat, f, loc=(0, -12.6, 0), yaw=180)
quad_walk(cat, f + 2, E("doorsB"), (0, -12.6, 0), (0, -10.9, 0), period=10, amp=34)
EVENTS.append((f + 8, "meow", None))
DBA, DBL = V((12.3, -7.7, 1.55)), V((13.0, -11.3, 1.12))
shot("doorsB", DBA, DBL, DBA + V((0.05, -0.12, 0)), DBL, lens0=24)
shot_lights("doorsB", V((13.0, -11.0, 1.5)), DBA, side=-1, kmul=1.8, rmul=0.0, fmul=1.0, dist=2.4)

# ---------------- 10b GOLEM: low and frontal on the open bank: the iron golem steps out of the lane between the houses, poppy held out
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 21)
GOA, GOB = V((3.5, -15.2, 0)), V((3.5, -10.6, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem"), GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-52, 0, 6), arm_amp=0.6)
golem.key(f, head=(6, 0, 0)); golem.key(E("golem"), head=(10, 0, -8))
for fs in range(f + 7, E("golem"), 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((3.95, -5.4, 0.55)), V((3.5, -11.5, 1.75))
shot("golem", GLA, GLL, GLA + V((0, -0.25, 0.02)), GLL, lens0=26)
shot_lights("golem", V((3.5, -12.0, 1.8)), GLA, side=1, kmul=0.0, rmul=2.2, dist=3.0)
key_light("golem", V((5.6, -6.2, 4.6)), V((3.5, -12.6, 1.4)), 3800, (0.78, 0.85, 1.0))           # moonlit key from the river side
key_light("golem", V((1.9, -6.6, 1.6)), V((3.5, -12.6, 1.5)), 1300, (1.0, 0.72, 0.45), o=FILL)    # warm lantern fill on the shadow side

cam_fill("doors", V((7.6, -8.6, 2.6)), 260); cam_fill("doorsB", V((12.4, -8.7, 2.6)), 260)
for r_ in (vA, vB, vC):
    hide(r_, f, True)
hide(cat, f, True)

# ---------------- 10c SIT: at the table: the guests sit down, the cat hops onto a backrest
f = S("sit")
for r_, x in ((vA, 3), (vB, 5)):
    hide(r_, f, False); snap(r_, f, loc=guest_seat(x), yaw=180); sit_pose(r_, f, splay=8, head=(4, 0, 0))
hide(vC, f, False)
snap(vC, f, loc=(7.6, -1.05, 0), yaw=270)
walk(vC, f, f + 10, (7.6, -1.05, 0), (7.05, -1.05, 0), period=16, amp=20, arms=False, sound=False)
hop(vC, f + 12, (7.05, -1.05, 0), (6.2, -0.75, 0.5), h=0.35, dur=8)
clear_after(vC, f + 20, f + 40)
root(vC, f + 21, loc=(6.2, -0.75, 0.5), yaw=270); root(vC, f + 24, loc=(6.0, -0.75, 0.5), yaw=180); stand_pose(vC, f + 24)
root(vC, f + 32, loc=guest_seat(6)); sit_pose(vC, f + 32, splay=8)
EVENTS.append((f + 30, "sit", None))
hide(cat, f, False)
snap(cat, f, loc=(4.0, -2.4, 0), yaw=180); cat_pose(f, False)
cat_pose(f + 12, False)
hop(cat, f + 14, (4.0, -2.4, 0), CAT_SPOT, h=0.5, dur=8)
cat_pose(f + 24, True)
EVENTS.append((f + 22, "meow", None))
vA.key(f + 6, head=(4, 0, -16)); vA.key(f + 28, head=(2, 0, -26))
vB.key(f + 10, head=(2, 0, -30))
EVENTS.append((f + 8, "hmm", {"rig": "VillagerA"}))
baby.key(f, head=(-6, 0, 20))
hero.key(f, head=(-6, 0, 30), body=(4, 0, 0))
hero.key(f + 30, head=(-4, 0, 40))
STA, STL = V((7.4, 2.3, 2.9)), V((4.3, -0.85, 1.25))
shot("sit", STA, STL, STA + V((-0.12, -0.06, 0)), STL, lens0=24)
shot_lights("sit", V((4.5, -0.8, 1.5)), STA, side=1, kmul=1.0, rmul=1.0, subj2=HEAD_C, r2mul=0.5, dist=2.8)

# ---------------- 11a RELIGHT: he walks the table with his flint and steel; candles light one by one
f = S("relight")
show_item(FLINT, f, E("relight2"))
snap(hero, f, loc=(2.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(6, 0, 0), head=(16, 0, 0), arm_r=(-70, 0, 8))
face(f, "soft")
snap(golem, f, loc=(9.4, 3.0, 0), yaw=225); rest(golem, f, arm_r=(-20, 0, 4))
def strike(x, ff):
    hero.key(ff - 5, arm_r=(-86, 0, 10), body=(10, 0, 0))
    hero.key(ff, arm_r=(-104, 0, 14), body=(12, 0, 0))
    sparks(ff, CAKES[x]["tip"] + V((0, 0.1, 0.06)), n=8)
    EVENTS.append((ff, "ignite", {"x": x}))
    candle(x, ff + 2, True)
    hero.key(ff + 6, arm_r=(-70, 0, 8), body=(6, 0, 0))
strike(2, f + 6)
side_step(f + 12, 2.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 17, f + 25, (2.25, LANE_Y, 0), (3.25, LANE_Y, 0), yaw=90, period=16, amp=22, bob=0.03, lean=4, head=(12, 0, 0),
     arm_hold=(-60, 0, 6))
side_step(f + 26, 3.25, LANE_Y, WALK_Y, 90, 0)
strike(3, f + 34)
vA.key(f + 36, head=(-8, 0, 0)); vA.key(f + 42, head=(6, 0, 0))
EVENTS.append((f + 38, "hmm", {"rig": "VillagerA"}))
baby.key(f + 10, head=(-12, 0, 0))
RLA, RLL = V((8.6, 1.1, 2.4)), V((2.6, -0.1, 1.45))
shot("relight", RLA, RLL, RLA + V((-0.35, 0.0, 0)), RLL, lens0=28)
shot_lights("relight", V((2.6, 0.0, 1.6)), RLA, side=1, kmul=0.7, rmul=0.9)

# ---------------- 11b RELIGHT2: closer on the guests as candles 4-6 light; nods
f = S("relight2")
snap(hero, f, loc=(4.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(6, 0, 0), head=(14, 0, 0), arm_r=(-70, 0, 8))
strike(4, f + 4)
side_step(f + 10, 4.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 15, f + 21, (4.25, LANE_Y, 0), (5.25, LANE_Y, 0), yaw=90, period=16, amp=22, bob=0.03, lean=4, head=(12, 0, 0),
     arm_hold=(-60, 0, 6))
side_step(f + 22, 5.25, LANE_Y, WALK_Y, 90, 0)
strike(5, f + 27)
hero.key(f + 33, arm_r=(-96, 0, 30), body=(14, 0, 8))            # leans on to reach the last one
strike(6, f + 38)
vB.key(f + 30, head=(-8, 0, 0)); vB.key(f + 36, head=(6, 0, 0))
vC.key(f + 40, head=(-8, 0, 0)); vC.key(E("relight2"), head=(4, 0, 0))
cat.key(f + 8, head=(-14, 0, 10))
EVENTS.append((f + 33, "hmm", {"rig": "VillagerB"})); EVENTS.append((f + 30, "purr", None))
R2A, R2L = V((6.7, 2.6, 2.4)), V((4.6, -0.85, 1.45))
shot("relight2", R2A, R2L, R2A + V((0.15, -0.05, 0)), R2L + V((0.25, 0, 0)), lens0=24)
shot_lights("relight2", V((4.7, -0.8, 1.55)), R2A, side=-1, kmul=0.6, rmul=0.9)

# ---------------- 12a CLEAR: the rain stops, the clouds part, the moon: the sky follows his heart. He walks back to his seat
f = S("clear")
rain_alpha(f, 0.42); rain_alpha(f + 30, 0.0)
for o in RAIN_OBJS:
    hide(o, f + 31, True)
for o in SPLASHES:
    hide(o, f + 22, True)
EVENTS.append((f, "rain_stop", None))
cover_key(f, 1.0); cover_key(f + 36, 0.0)
okey(CLOUD_W, f, loc=(0, 0, 0)); okey(CLOUD_W, E("stars"), loc=(-70, 0, 0))
okey(CLOUD_E, f, loc=(0, 0, 0)); okey(CLOUD_E, E("stars"), loc=(70, 0, 0))
sky_key(f, clear=0.0); sky_key(f + 40, clear=1.0); moon_key(f, 0.35); moon_key(f + 40, 1.5)
snap(hero, f, loc=(6.0, LANE_Y, 0), yaw=270); stand_pose(hero, f, head=(-10, 0, 0))
walk(hero, f + 4, E("clear"), (6.0, LANE_Y, 0), (3.6, LANE_Y, 0), yaw=270, period=16, amp=24, head=(-18, 0, 0))
snap(golem, f, loc=(9.4, 3.0, 0), yaw=270)
walk(golem, f + 6, E("clear"), (9.4, 3.0, 0), (5.6, 2.7, 0), period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2)
for fs in range(f + 13, E("clear"), 15):
    EVENTS.append((fs, "golem_step", None))
for r_ in (vA, vB, vC):
    r_.key(f + 20, head=(-30, 0, 0))
baby.key(f + 16, head=(-34, 0, 0))
CLA, CLL = V((8.0, 4.2, 5.8)), V((3.0, -1.2, 1.4))
shot("clear", CLA, CLL, CLA + V((0, 0, 0.6)), CLL + V((0, 0, 1.4)), lens0=21)
shot_lights("clear", V((4.0, 0.0, 1.5)), CLA, side=1, kmul=0.6, rmul=0.9, dist=2.6)
lkey(TABLE_POOL, f, 26)

# ---------------- 12b STARS: low angle up past the guests: stars come out; everyone looks up
f = S("stars")
for r_ in (vA, vB, vC):
    r_.key(f, head=(-34, 0, 0)); r_.key(E("stars"), head=(-38, 0, 4))
baby.key(f, head=(-40, 0, 0)); baby.key(E("stars"), head=(-44, 0, 6))
cat.key(f, head=(-30, 0, 0))
snap(hero, f, loc=(2.7, LANE_Y, 0), yaw=270)
walk(hero, f, E("stars"), (2.7, LANE_Y, 0), (0.9, LANE_Y, 0), yaw=270, period=16, amp=22, head=(-20, 0, 0))
walk(golem, f, E("stars"), (5.6, 2.7, 0), (2.0, 2.75, 0), period=30, amp=20, arm_hold=(-30, 0, 4), arm_amp=0.6, lean=2, sound=False)
SRA, SRL = V((3.8, -3.7, 0.6)), V((3.4, 0.5, 3.4))
shot("stars", SRA, SRL, SRA + V((0, 0, 0.08)), SRL + V((0, 0, 0.5)), lens0=18)
shot_lights("stars", V((4.0, -0.8, 1.6)), SRA, side=1, kmul=0.8, rmul=0.8)

# ---------------- 13a POPPY: the golem offers its poppy; Herobrine takes it in his left hand
f = S("poppy")
HP = V((0.35, 1.05, 0)); GP = V((0.35, 2.78, 0))
snap(hero, f, loc=HP, yaw=180); stand_pose(hero, f, head=(-30, 0, 0), arm_r=(-8, 0, 0))
hide(FLINT, f, True)
face(f, "soft")
snap(golem, f, loc=GP, yaw=0); rest(golem, f, arm_r=(-20, 0, 4), head=(14, 0, 0))
golem.key(f + 4, arm_r=(-20, 0, 4))
golem.key(f + 16, arm_r=(-66, 0, 10), body=(8, 0, 0), head=(22, 0, 0))      # holds the poppy out
okey(G_SOCK, f, rot=(0, 0, 0)); okey(G_SOCK, f + 16, rot=(62, 0, 0))
hero.key(f + 12, arm_l=(-10, 0, 0))
hero.key(f + 21, arm_l=(-62, 0, 6), head=(-34, 0, 0))
hide(POPPY_H, 0, True); hide(POPPY_H, f + 22, False)
EVENTS.append((f + 22, "pop_soft", None))
hero.key(f + 30, arm_l=(-58, 0, 4), head=(-30, 0, 0))
golem.key(f + 28, arm_r=(-40, 0, 0), body=(4, 0, 0))
golem.key(f + 40, arm_r=(-14, 0, 4), body=(0, 0, 0), head=(16, 0, 0))
face(f + 30, "smile")
PPA, PPL = V((-1.7, 0.2, 1.0)), V((0.35, 1.85, 1.75))
shot("poppy", PPA, PPL, PPA + V((0.06, 0.02, 0.02)), PPL, lens0=20)
shot_lights("poppy", V((0.35, 1.9, 1.9)), PPA, side=-1, kmul=1.0, rmul=1.0, subj2=V((0.35, 1.05, 1.6)), r2mul=0.6)

# ---------------- 13b FIREWORK: he sets off a firework rocket; it bursts over the table
f = S("firework")
show_item(ROCKET_H, f, f + 9)
hero.key(f, arm_r=(-20, 0, 0), arm_l=(-50, 0, -8), head=(16, 0, 0), body=(6, 0, 0))
hero.key(f + 6, arm_r=(-58, 0, 6), body=(18, 0, 0), head=(26, 0, 0))     # sets it on the grass
hero.key(f + 14, arm_r=(-10, 0, 0), body=(-4, 0, 0), head=(-36, 0, 0))
firework(f + 10, (0.35, 1.78, 0.05), (1.8, 0.2, 13.5), f + 30)
for r_ in (vA, vB, vC):
    r_.key(f + 14, head=(-10, 0, 0)); r_.key(f + 26, head=(-40, 0, 8))
baby.key(f + 16, head=(-44, 0, 0)); cat.key(f + 18, head=(-34, 0, 0))
golem.key(f + 18, head=(-30, 0, 0))
FWA, FWL = V((6.6, 4.4, 0.9)), V((2.2, -0.6, 5.0))
shot("firework", FWA, FWL, FWA + V((-0.1, -0.05, 0.05)), FWL, lens0=20)
shot_lights("firework", V((2.6, -0.8, 1.6)), FWA, side=1, kmul=0.6, rmul=0.8, dist=2.8)

# ---------------- 14 FINAL: rock steady, the camera of shot 1: candle light, his smile, the poppy, the baby beside him
f = S("final")
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(2, 0, 0), head=(6, 0, 48), arm_l=(-80, 0, 18), arm_r=(-14, 0, 0))
face(f, "smile"); eyes(f, 2.6); eyeglow(f, 0.9)
hero.key(f + 40, head=(5, 0, 50)); hero.key(f + 80, head=(7, 0, 46)); hero.key(E("final"), head=(7, 0, 47))
FB = V((0.68, 0.9, 0))
snap(baby, f, loc=FB, yaw=100); rest(baby, f, head=(-22, 0, -12), arms=(-43, 0, 0))
baby.key(f + 50, head=(-26, 10, -16)); baby.key(f + 90, head=(-26, 10, -16))
snap(golem, f, loc=(2.3, 2.9, 0), yaw=200); rest(golem, f, head=(18, 0, -10))
for r_, x in ((vA, 3), (vB, 5), (vC, 6)):
    snap(r_, f, loc=guest_seat(x) - V((0, 0.09, 0)), yaw=180); r_.key(f, head=(-2, 0, -20))        # noses clear of the cakes
cat.key(f, head=(0, 0, -20))
FA0, FL0 = push(FIN_A, FIN_L, 0.22); FA0 = FA0 + V((0, 0, 0.18)); FL0 = FL0 + V((0, 0, 0.08))
shot("final", FA0, FL0, FIN_A, FIN_L, lens0=28)
shot_lights("final", HEAD_C, FIN_A, side=1, kmul=0.8, rmul=0.8, subj2=V((0.68, 0.9, 1.0)), r2mul=0.5)
lkey(TABLE_POOL, f, 26)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))
