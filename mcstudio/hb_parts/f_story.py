
# ================================================================== positions
HEAD_C = V((0.32, 0.0, 1.62))                  # Herobrine's face (seated)
WALK_Y = 0.72 
LANE_Y = 0.95                                  # north walkway (in front of the table's north edge)
BREAD_POS = V((0.6, -0.24, 1.0 + 0.012))       # in the bite gap of his cake, the bite faces him (west side)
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

# ---------------- 3a SHUT1: over his shoulder, across the river: villager B in the H3 window sees him and shuts the trapdoor
f = S("shut1")
hide(vB, f, False)
root(vB, f - 1, loc=(6.55, -12.75, 0), yaw=200)
vB.key(f, head=(-4, 0, 12)); vB.key(f + 12, head=(-2, 0, 14))
vB.key(f + 20, head=(6, 0, -10))                          # turns away
hero.key(f, head=(-2, 0, -62), body=(6, 0, -6))
OTS_A, OTS_L = V((-0.45, 1.55, 2.35)), V((5.0, -11.0, 0.6))
shot("shut1", OTS_A, OTS_L, OTS_A + V((0.04, -0.04, 0)), OTS_L, lens0=55)
shot_lights("shut1", V((6.55, -12.6, 1.7)), OTS_A, side=-1, kmul=1.6, dist=1.4, subj2=HEAD_C, r2mul=1.0)
shutter("H3_6", f + 22)
vB.key(f + 30, head=(10, 0, -20))
hero.key(f + 40, head=(0, 0, -60))

# ---------------- 3b SHUT2: telephoto on H4: villager C looks out and shuts its trapdoor too
f = S("shut2")
hide(vC, f, False)
vC.key(f, head=(-6, 0, 22)); vC.key(f + 14, head=(-4, 0, 24)); vC.key(f + 20, head=(8, 0, 0))
S2A, S2L = V((12.3, -4.8, 1.9)), V((12.0, -11.6, 1.55))
shot("shut2", S2A, S2L, S2A + V((0.0, -0.25, 0)), S2L, lens0=60)
shot_lights("shut2", V((12.0, -12.6, 1.7)), S2A, kmul=1.6, dist=1.4)
shutter("H4_12", f + 18)
hide(vB, f, True)                                         # back inside (out of sight behind the closed shutter)

# ---------------- 4a CLOCK: he swaps the flint and steel for a clock and looks at it
f = S("clock")
hide(vC, f, True)
hero.key(f, head=(-2, 0, -50), body=(6, 0, 0), arm_r=(-22, 0, 2), arm_l=(-22, 0, 0))
hero.key(f + 6, head=(10, 0, -6))
hero.key(f + 8, arm_r=(-14, 0, 2))                        # hotbar dip
hero.key(f + 14, arm_r=(-22, 0, 4))
for q, o in enumerate(CLOCKS):
    hide(o, f + 12 if q == 0 else 0, q != 0 or False)
hide(CLOCKS[0], 0, True); hide(CLOCKS[0], f + 12, False)
EVENTS.append((f + 12, "swap", None))
hero.key(f + 26, arm_r=(-132, 0, 34), head=(8, 0, -14), body=(10, 0, 0))
hero.key(f + 44, arm_r=(-134, 0, 34), head=(9, 0, -14))
CA_, CL_ = V((1.35, -1.05, 2.0)), V((0.55, -0.05, 1.55))
shot("clock", CA_, CL_, CA_ + V((-0.05, -0.03, 0)), CL_, lens0=24)
shot_lights("clock", HEAD_C, CA_, side=-1, kmul=0.9)
shot("clockcu", V((1.25, -0.78, 1.95)), V((0.68, -0.04, 1.66)), V((1.2, -0.72, 1.93)), V((0.68, -0.04, 1.66)), lens0=28)
shot_lights("clockcu", V((0.75, -0.06, 1.68)), V((1.05, -0.55, 1.85)), side=-1, kmul=0.6, rmul=0.8)

# ---------------- 4b CLOCKCU: insert on the clock in his hand, the hands turning: time passes; the rain gets heavier
f = S("clockcu")
hero.key(f, arm_r=(-134, 0, 34), head=(9, 0, -14), body=(10, 0, 0))
hero.key(E("clockcu"), arm_r=(-136, 0, 34), head=(10, 0, -14))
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
trader.key(f, head=(-8, 0, 20)); trader.key(f + 4, arms=(-43, 0, 0))
trader.key(f + 10, arms=(-112, 0, 0), head=(-30, 0, 8))
trader.key(f + 20, arms=(-118, 0, 0), head=(-34, 0, 8))
EVENTS.append((f + 9, "drink", None))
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
eyes(f, 7.0); eyes(f + 20, 4.0); eyeglow(f + 20, 1.2)
hero.key(f, head=(-2, 0, -44), body=(4, 0, -4), arm_r=(-22, 0, 2))
hero.key(f + 6, head=(4, 0, -30))
hero.key(f + 18, head=(28, 0, 0), body=(7, 0, 0))                  # slow drop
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
hero.key(f + 30, arm_r=(-118, 0, 30), head=(16, 0, 0))              # to his mouth
for k in (30, 36, 42):
    burst(f + k, HEAD_C + V((0.3, -0.02, -0.12)), 4, CRUMB_MAT, spread=0.25, up=0.5, size=0.025, life=10, floor=1.0)
    EVENTS.append((f + k, "eat", None))
hero.key(f + 38, arm_r=(-112, 0, 28), head=(20, 0, 0))
hero.key(f + 44, arm_r=(-60, 0, 10), head=(26, 0, 0))
EA_, EL_ = V((1.4, -1.05, 2.1)), V((0.5, -0.05, 1.45))
shot("eat", EA_, EL_, *push(EA_, EL_, 0.06), lens0=24)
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
snap(hero, f, loc=(5.25, WALK_Y, 0), yaw=0); stand_pose(hero, f, body=(10, 0, 0), head=(26, 0, 0), arm_r=(-90, 0, 6))
hero.key(f + 4, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(5, f + 5, False, snd="extinguish"); smoke(f + 5, CAKES[5]["tip"] + V((0, 0, 0.08)))
hero.key(f + 8, arm_r=(-30, 0, 0))
side_step(f + 7, 5.25, WALK_Y, LANE_Y, 0, 90)
walk(hero, f + 12, f + 19, (5.25, LANE_Y, 0), (6.25, LANE_Y, 0), yaw=90, period=20, amp=16, bob=0.02, lean=8, head=(28, 0, 0))
side_step(f + 20, 6.25, LANE_Y, WALK_Y, 90, 0)
hero.key(f + 21, arm_r=(-60, 0, 0)); hero.key(f + 25, arm_r=(-150, 0, 6), body=(10, 0, 0))
candle(6, f + 26, False, snd="extinguish"); smoke(f + 26, CAKES[6]["tip"] + V((0, 0, 0.08)))
hero.key(f + 31, arm_r=(-6, 0, 0), body=(12, 0, 0), head=(34, 0, 0))
hero.key(E("dark"), arm_r=(-4, 0, 0), head=(36, 0, 0))
bolt(f + 30, (6.5, 12.5, 0), height=50, life=3, seed=7, flash=22000)
sky_key(f + 29, strength=1.0); sky_key(f + 30, strength=2.2); sky_key(f + 34, strength=1.0)
shake(f + 30, n=5, amt=0.06)
lkey(TABLE_POOL, f, 26); lkey(TABLE_POOL, f + 26, 4.0)
DKA, DKL = V((10.2, -5.6, 5.6)), V((4.4, 0.4, 0.9))
shot("dark", DKA, DKL, DKA + V((0.1, -0.1, 0.12)), DKL, lens0=22)
shot_lights("dark", V((5.4, WALK_Y, 1.5)), DKA, side=1, kmul=0.6, rmul=1.2, dist=2.6)

# ---------------- 7a DOOR: across the river, a door creaks open; a tiny figure
f = S("door")
hide(baby, f, False); show_item(BREAD_B, f, S("bread") + 21)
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
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(7, 0, 0), head=(30, 0, 0))

# ---------------- 8b BREAD: the baby lays its bread in the gap the missing slice left, then climbs onto the chair beside him
f = S("bread")
BB0, BB1 = V((2.7, -3.1, 0)), V((0.62, -0.87, 0))
snap(baby, f, loc=BB0, yaw=near(180, yaw_to(BB0, BB1)))
walk(baby, f, f + 14, BB0, BB1, period=8, amp=36, arms=False, bob=0.04)
root(baby, f + 16, yaw=180)
baby.key(f, arms=(-55, 0, 0)); baby.key(f + 14, arms=(-55, 0, 0), head=(-10, 0, 0))
baby.key(f + 19, arms=(-150, 0, 0), head=(-30, 0, 0))           # lifts the bread over its head
hop(baby, f + 18, BB1, BB1, h=0.18, dur=6)
hide(BREAD_T, 0, True); hide(BREAD_T, f + 22, False)
okey(BREAD_T, f + 22, loc=BREAD_POS, rot=(90, 0, 90))
EVENTS.append((f + 22, "place", None))
baby.key(f + 26, arms=(-60, 0, 0), head=(-6, 0, 0))
BB2 = V((1.3, -1.02, 0))
walk(baby, f + 30, f + 37, BB1, BB2, period=8, amp=30, arms=False)
root(baby, f + 38, yaw=near(yaw_of(baby), 90))
hop(baby, f + 40, BB2, BABY_SPOT, h=0.42, dur=6)
clear_after(baby, f + 46, f + 60)
root(baby, f + 47, loc=BABY_SPOT, yaw=90); root(baby, f + 49, loc=BABY_SPOT, yaw=180)
baby.key(f + 49, head=(-6, 0, 30))
hero.key(f, body=(7, 0, 0), head=(30, 0, 0))
hero.key(E("bread"), body=(8, 0, 0), head=(31, 0, 0))
BRA, BRL = V((-1.1, -1.7, 1.5)), V((0.75, -0.45, 1.05))
shot("bread", BRA, BRL, BRA + V((0.06, 0.04, 0)), BRL, lens0=26)
shot_lights("bread", V((0.8, -0.7, 1.0)), BRA, side=-1, kmul=0.9, rmul=1.0, subj2=HEAD_C, r2mul=0.8)
lkey(TABLE_POOL, f, 8.0)

# ---------------- 9a LIFT: he slowly lifts his head, sees the bread, then the baby (slow push-in)
f = S("lift")
hide(RAIN2, f, True)
hero.key(f, body=(8, 0, 0), head=(31, 0, 0))
hero.key(f + 8, head=(31, 0, 0))
hero.key(f + 24, head=(34, 0, -22), body=(8, 0, 0))               # notices the bread
eyes(f + 22, 5.5)
hero.key(f + 34, head=(33, 0, -22))
hero.key(f + 52, head=(2, 0, -26), body=(6, 0, -4))               # lifts his head to the baby
face(f + 30, "soft"); eyes(f + 36, 11.0); eyeglow(f + 36, 3.0)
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

# ---------------- 10a DOORS: doors open one by one; the villagers step out into the rain; the cat trots out
f = S("doors")
for r_, hn, p0, p1, d0 in ((vA, "H1", (-6, -12.9, 0), (-6.0, -10.6, 0), 24), (vB, "H3", (7, -12.9, 0), (7.0, -10.4, 0), 3),
                           (vC, "H4", (13, -12.9, 0), (13.0, -10.6, 0), 13)):
    hide(r_, f, False); rest(r_, f)
    snap(r_, f, loc=p0, yaw=180)
    door(hn, f + d0, True, dur=7)
    lkey(INTERIOR[hn], f + d0, 180); lkey(INTERIOR[hn], f + d0 + 6, 320)
    walk(r_, f + d0 + 6, E("doors"), p0, p1, period=16, amp=26, arms=False)
    EVENTS.append((f + d0 + 10, "hmm", {"rig": r_.name}))
hide(cat, f, False)
snap(cat, f, loc=(0, -12.6, 0), yaw=180)
quad_walk(cat, f + 6, f + 24, (0, -12.6, 0), (0, -10.9, 0), period=10, amp=34)
quad_walk(cat, f + 25, E("doors"), (0, -10.9, 0), (1.6, -10.8, 0), period=10, amp=34)
EVENTS.append((f + 14, "meow", None))
DSA, DSL = V((10.0, -4.6, 2.2)), V((9.5, -12.0, 1.0))
shot("doors", DSA, DSL, DSA + V((0.0, -0.2, 0)), DSL, lens0=16)
shot_lights("doors", V((9.5, -11.0, 1.5)), DSA, kmul=1.6, rmul=0.0, fmul=1.0, dist=2.5)

# ---------------- 10b GOLEM: the iron golem walks in from the village square holding a poppy
f = S("golem")
hide(golem, f, False); show_item(POPPY_G, f, S("poppy") + 21)
GOA, GOB = V((3.5, -19.0, 0)), V((3.5, -13.2, 0))
snap(golem, f, loc=GOA, yaw=180)
walk(golem, f, E("golem"), GOA, GOB, period=30, amp=22, bob=0.03, lean=3, arm_hold=(-34, 0, 4), arm_amp=0.6)
for fs in range(f + 7, E("golem"), 15):
    EVENTS.append((fs, "golem_step", None))
GLA, GLL = V((4.2, -8.6, 0.4)), V((3.5, -14.0, 2.2))
shot("golem", GLA, GLL, GLA + V((0, 0.12, 0)), GLL, lens0=22)
shot_lights("golem", V((3.5, -16.0, 2.0)), GLA, side=1, kmul=0.0, rmul=1.6, dist=3.0)
cam_fill("golem", V((3.7, -10.6, 2.4)), 1100)
cam_fill("doors", V((9.0, -9.4, 3.2)), 600)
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
snap(hero, f, loc=HERO_SEAT, yaw=90); sit_pose(hero, f, body=(4, 0, 0), head=(16, 0, 48), arm_l=(-100, 0, 25), arm_r=(-24, 0, 0))
face(f, "smile"); eyes(f, 8.0); eyeglow(f, 2.5)
hero.key(f + 40, head=(14, 0, 50)); hero.key(f + 80, head=(16, 0, 46)); hero.key(E("final"), head=(16, 0, 47))
FB = V((0.68, 0.9, 0))
snap(baby, f, loc=FB, yaw=100); rest(baby, f, head=(-22, 0, -12), arms=(-43, 0, 0))
baby.key(f + 50, head=(-26, 10, -16)); baby.key(f + 90, head=(-26, 10, -16))
snap(golem, f, loc=(2.3, 2.9, 0), yaw=200); rest(golem, f, head=(18, 0, -10))
for r_ in (vA, vB, vC):
    r_.key(f, head=(4, 0, -20))
cat.key(f, head=(0, 0, -20))
shot("final", FIN_A, FIN_L, FIN_A, FIN_L, lens0=28)
shot_lights("final", HEAD_C, FIN_A, side=1, kmul=0.8, rmul=0.8, subj2=V((0.68, 0.9, 1.0)), r2mul=0.5)
lkey(TABLE_POOL, f, 26)

EVENTS.append((0, "meta", {"total": TOTAL, "cuts": CUTS, "names": [n for n, _ in SHOT_LIST], "sets": SET_OF}))
