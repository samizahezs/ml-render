
# ================================================================== props: table, chairs, candle cakes, lanterns, fences, doors, shutters
M_OAK = tex_mat("block/oak_planks.png", alpha=False, rough=WET)
M_SPRUCE_TD = tex_mat("block/spruce_trapdoor.png", alpha=True, rough=WET)
M_OAKTD = tex_mat("block/oak_trapdoor.png", alpha=True, rough=0.6)
M_SPRUCETD_SH = tex_mat("block/spruce_trapdoor.png", alpha=True, rough=0.6, key="shutter")
STAIRS = [((0, 0, 0), (16, 8, 16), faces_all(M_OAK)), ((8, 8, 0), (16, 16, 16), faces_all(M_OAK, skip=("down",)))]   # back step on +X
def stair_rot(facing):
    """rotation (deg) of the default model so a sitter faces `facing` (backrest behind him)."""
    return {"+X": 180, "-X": 0, "+Y": -90, "-Y": 90}[facing]
FENCE_POST = [((6, 0, 6), (10, 16, 10), faces_all(M_OAK))]
def fence_rail(axis):
    if axis == "x":
        return [((0, 12, 7), (16, 15, 9), faces_all(M_OAK)), ((0, 6, 7), (16, 9, 9), faces_all(M_OAK))]
    return [((7, 12, 0), (9, 15, 16), faces_all(M_OAK)), ((7, 6, 0), (9, 9, 16), faces_all(M_OAK))]
TD_TOP = [((0, 13, 0), (16, 16, 16), {"up": (M_SPRUCE_TD, (0, 0, 16, 16)), "down": (M_SPRUCE_TD, (0, 0, 16, 16)),
                                      "north": (M_SPRUCE_TD, (0, 0, 16, 3)), "south": (M_SPRUCE_TD, (0, 0, 16, 3)),
                                      "east": (M_SPRUCE_TD, (0, 0, 16, 3)), "west": (M_SPRUCE_TD, (0, 0, 16, 3))})]
TABLE_X = range(2, 5)                  # v3: a 3-block table, ONE cake in the middle (cell 3)
CAKE_X = [3]
CAKE_S = 0.42                          # v5c (user rule): the cake must read SMALL (<= 25-30 % of the frame width): 0.42 scale, top at z 1.21
CANDLE_S = 0.5                         # the candle a touch bigger than the cake scale so it stays readable; base on the cake top
CANDLE_DZ = 0.5 * (CAKE_S - CANDLE_S)
WICK_Z = 1.0 + 15 / 16 * CANDLE_S + CANDLE_DZ
CHAIRS = {"N2": ((1.65, 1), "-Y"),     # v5: the baby's chair 0.35 m further west: his right arm can rise past the baby
           "N3": ((3, 1), "-Y"), "N4": ((4, 1), "-Y"),      # baby, Herobrine, cat
          "W": ((0.6, 0), "+X"), "E": ((5, 0), "-X")}   # v5: A's chair 0.4 m west (it stood in front of the baby from every south camera)       # villagers A, C (v5: no south chair: B STANDS behind the north row, so no guest ever turns his back to the lens)
GUEST_X = [2, 4]
mb = MB("Furniture")
for x in TABLE_X:
    mb.add((x, 0, 0), TD_TOP)
for x in (2, 4):
    mb.add((x, 0, 0), [((6, 0, 6), (10, 13, 10), faces_all(M_OAK))])
for (cx, cy), fc in CHAIRS.values():
    mb.add((cx, cy, 0), STAIRS, rot=stair_rot(fc))
# lantern posts at the corners of the party, bridge rails
LANTERN_POSTS = [(-1, -3), (7, -2), (0, 2), (7, 3)]       # v3b: (0,-2) stood in the bread shot, (6,-2) in the firework shot
for (x, y) in LANTERN_POSTS:
    mb.add((x, y, 0), FENCE_POST); mb.add((x, y, 1), FENCE_POST)
for j in range(RIVER_Y[0], RIVER_Y[1] + 1):
    for x in (BRIDGE_X[0], BRIDGE_X[1]):
        mb.add((x, j, 0), FENCE_POST + fence_rail("y"))
# village fences / lantern posts on the bank
VLANT = [(-5, -11), (12, -11), (7, -18), (20, -11), (-13, -11)]   # v5: between the 7-wide houses, never in front of a door or window
for (x, y) in VLANT:
    mb.add((x, y, 0), FENCE_POST); mb.add((x, y, 1), FENCE_POST)
furniture = mb.build()

# lanterns (emissive body, warm point light)
M_LANT = tex_mat("block/lantern.png", alpha=True, emission=2.5, vfrac=1 / 3, rough=0.4)
LANTERN = [((5, 0, 5), (11, 7, 11), faces_all(M_LANT, {"north": (0, 2, 6, 9), "south": (0, 2, 6, 9), "east": (0, 2, 6, 9), "west": (0, 2, 6, 9),
                                                         "up": (0, 9, 6, 15), "down": (0, 9, 6, 15)})),
           ((6, 7, 6), (10, 9, 10), faces_all(M_LANT, {"north": (1, 10, 5, 12), "south": (1, 10, 5, 12), "east": (1, 10, 5, 12),
                                                         "west": (1, 10, 5, 12), "up": (1, 10, 5, 14), "down": (1, 10, 5, 14)}))]
ml = MB("Lanterns")
LANT_LIGHTS = []
for (x, y) in LANTERN_POSTS + VLANT:
    ml.add((x, y, 2), LANTERN)
    LANT_LIGHTS.append(mc.point_light((x, y, 2.3), energy=60 if y > -5 else 130, color=mc.srgb((1.0, 0.72, 0.38)), name="LanternL", size=0.15))
lanterns = ml.build()

# ---- candle cakes: full / bitten cake + candle (unlit / lit) + flame sprite + light, per cake
M_CTOP = tex_mat("block/cake_top.png", alpha=False, rough=0.55); M_CSIDE = tex_mat("block/cake_side.png", alpha=True, rough=0.55)
M_CBOT = tex_mat("block/cake_bottom.png", alpha=False); M_CIN = tex_mat("block/cake_inner.png", alpha=False, rough=0.55)
def cake_elems(bites=0):
    x0 = 1 + 2 * bites
    return [((x0, 0, 1), (15, 8, 15), {"up": (M_CTOP, (x0, 1, 15, 15)), "down": (M_CBOT, (x0, 1, 15, 15)),
                                        "north": (M_CSIDE, (1, 8, 15 - 2 * bites, 16)), "south": (M_CSIDE, (x0, 8, 15, 16)),
                                        "east": (M_CSIDE, (1, 8, 15, 16)), "west": (M_CIN if bites else M_CSIDE, (1, 8, 15, 16))})]
M_CANDLE = tex_mat("block/white_candle.png", alpha=True, rough=0.5)
M_CANDLE_LIT = tex_mat("block/white_candle_lit.png", alpha=True, emission=0.6, rough=0.5)
def candle_elems(mat):
    return [((7, 8, 7), (9, 14, 9), faces_all(mat, {"north": (0, 8, 2, 14), "south": (0, 8, 2, 14), "east": (0, 8, 2, 14), "west": (0, 8, 2, 14),
                                                     "up": (0, 6, 2, 8), "down": (0, 14, 2, 16)})),
            ((7.5, 14, 8), (8.5, 15, 8), {"south": (mat, (0, 5, 1, 6)), "north": (mat, (0, 5, 1, 6))})]
FLAME_MAT = tex_mat("particle/flame.png", alpha=True, emission=7.0, key="flame")
SPRITES = []
def sprite(name, mat, size, vfrac=1.0, track=True):
    me = bpy.data.meshes.new(name)
    s = size / 2
    me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 1 - vfrac), (1, 1 - vfrac), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me))
    if track:
        SPRITES.append(o)
    return o

def hide(thing, frame, hidden):
    if isinstance(thing, mc.Rig):
        obs = [thing.root] + [p[0] for p in thing.parts.values()] + ATTACHED.get(thing.name, [])
    else:
        obs = [thing] + [c for c in thing.children if c.type != "LIGHT"]
    for o in obs:
        o.hide_render = hidden; o.keyframe_insert("hide_render", frame=frame)
ATTACHED = {}
def okey(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [R(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; o.keyframe_insert("scale", frame=f)
def lkey(lt, f, e):
    lt.data.energy = e; lt.data.keyframe_insert("energy", frame=f)

CAKES = {}
for x in CAKE_X:
    cell = (x, 0, 1)
    d = {}
    m1 = MB(f"Cake{x}"); m1.add(cell, cake_elems(0), scale=CAKE_S); d["full"] = m1.build()
    c1 = MB(f"Candle{x}"); c1.add(cell, candle_elems(M_CANDLE), scale=CANDLE_S, dz=CANDLE_DZ); d["off"] = c1.build()
    c2 = MB(f"CandleLit{x}"); c2.add(cell, candle_elems(M_CANDLE_LIT), scale=CANDLE_S, dz=CANDLE_DZ); d["on"] = c2.build()
    fl = sprite(f"Flame{x}", FLAME_MAT, 0.16 * CANDLE_S)
    fl.location = (x, 0, WICK_Z + (0.5 / 16 + 0.05) * CANDLE_S)
    d["flame"] = fl
    lt = mc.point_light((x, 0.0, WICK_Z + 0.08), energy=0, color=mc.srgb((1.0, 0.62, 0.28)), name=f"CandleL{x}", size=0.05)
    d["light"] = lt
    d["tip"] = V((x, 0, WICK_Z))
    CAKES[x] = d
CANDLE_E = 26.0
def candle(x, f, lit, snd=None):
    d = CAKES[x]
    hide(d["on"], f, not lit); hide(d["off"], f, lit); hide(d["flame"], f, not lit)
    lkey(d["light"], f - 1, CANDLE_E if not lit else 0.0)
    lkey(d["light"], f, CANDLE_E if lit else 0.0)
    if snd:
        EVENTS.append((f, snd, {"x": x}))
def candle_gone(x, f):
    """the candle pops off the cake (eaten slice): candle meshes + flame hidden."""
    d = CAKES[x]
    for o in (d["on"], d["off"], d["flame"]):
        hide(o, f, True)
    lkey(d["light"], f - 1, CANDLE_E); lkey(d["light"], f, 0.0)
for x in CAKE_X:
    d = CAKES[x]
    hide(d["full"], 0, False)
    lkey(d["light"], 0, 0.0)
    for o in (d["on"], d["flame"]):
        hide(o, 0, True)
    hide(d["off"], 0, False)

# ---- doors (two-block oak door, hinged on its west edge, at the outer face of the north wall)
M_DOOR_B = tex_mat("block/oak_door_bottom.png", alpha=True, rough=0.6); M_DOOR_T = tex_mat("block/oak_door_top.png", alpha=True, rough=0.6)
DOOR_OB = {}
for name, (dx, dy) in DOORS.items():
    hinge = link(bpy.data.objects.new("Door_" + name, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (dx - 0.5, dy + 0.5, 0.0)
    md = MB("DoorMesh_" + name)
    for k, mt in ((0, M_DOOR_B), (1, M_DOOR_T)):
        md.add((0.5, -0.5, k), [((0, 0, 0), (16, 16, 3), {"north": (mt, (0, 0, 16, 16)), "south": (mt, (16, 0, 0, 16)),
                                                            "east": (mt, (0, 0, 3, 16)), "west": (mt, (0, 0, 3, 16)),
                                                            "up": (mt, (0, 0, 16, 3)), "down": (mt, (0, 0, 16, 3))})])
    dm = md.build(); dm.parent = hinge
    DOOR_OB[name] = hinge
    okey(hinge, 0, rot=(0, 0, 0))
def door(name, f, open_, dur=6):
    o = DOOR_OB[name]
    okey(o, f, rot=(0, 0, 0 if open_ else 100))
    okey(o, f + dur, rot=(0, 0, 100 if open_ else 0))
    EVENTS.append((f, "door_open" if open_ else "door_close", {"name": name}))

# ---- window shutters: spruce trapdoors; open = folded flat on the wall AWAY from the door (v5: west windows hinge west, east windows
# hinge east, so an open shutter never hangs over the doorway)
SHUT = {}
SHUT_SIGN = {}
for wname, (wx, wy) in WINDOWS.items():
    hn_ = wname.split("_")[0]
    sg = 1 if wx < DOORS[hn_][0] else -1
    SHUT_SIGN[wname] = sg
    hinge = link(bpy.data.objects.new("Shutter_" + wname, None)); hinge.rotation_mode = "XYZ"
    hinge.location = (wx - 0.5 * sg, wy + 0.5 + 3 / 16, 1.0)
    msh = MB("ShutterMesh_" + wname)
    msh.add((0.5 * sg, -0.5, 0), [((0, 0, 0), (16, 16, 3), {"north": (M_SPRUCETD_SH, (0, 0, 16, 16)), "south": (M_SPRUCETD_SH, (0, 0, 16, 16)),
                                                        "east": (M_SPRUCETD_SH, (0, 0, 3, 16)), "west": (M_SPRUCETD_SH, (0, 0, 3, 16)),
                                                        "up": (M_SPRUCETD_SH, (0, 0, 16, 3)), "down": (M_SPRUCETD_SH, (0, 0, 16, 3))})])
    sm = msh.build(); sm.parent = hinge
    SHUT[wname] = hinge
    okey(hinge, 0, rot=(0, 0, 178 * sg))
def shutter(wname, f, dur=4):
    """v5: SLAPS shut in 4 frames (the v4 7-frame swing smeared across the lens)."""
    o = SHUT[wname]; sg = SHUT_SIGN[wname]
    okey(o, f, rot=(0, 0, 178 * sg)); okey(o, f + 2, rot=(0, 0, 120 * sg)); okey(o, f + dur, rot=(0, 0, 0))
    for q in range(f, f + dur + 1):
        SHUTTER_FR[q] = 0.05
    EVENTS.append((f + dur, "trapdoor_close", {"name": wname}))
def shutter_open(wname, f, dur=5):
    o = SHUT[wname]; sg = SHUT_SIGN[wname]
    okey(o, f, rot=(0, 0, 0)); okey(o, f + dur, rot=(0, 0, 178 * sg))
    for q in range(f, f + dur + 1):
        SHUTTER_FR[q] = 0.05
    EVENTS.append((f, "trapdoor_open", {"name": wname}))
SHUTTER_FR = {}

# ---- house interiors: warm light inside each house shining out of the windows and doors
INTERIOR = {}
for hn, (dx, dy) in DOORS.items():
    INTERIOR[hn] = mc.point_light((dx, dy - 2.2, 2.4), energy=180, color=mc.srgb((1.0, 0.66, 0.32)), name="Interior_" + hn, size=0.4)
def vquad(name, x0, x1, y, z0, z1, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], [], [[0, 1, 2, 3]])
    uvl = me.uv_layers.new(name="UV")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[i].uv = c
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))
WIN_GLOW = tex_mat("block/oak_planks.png", alpha=False, emission=0.35, tint=(1.0, 0.75, 0.5), key="winback")   # v5: a dim warm wall, not a lamp square
for wname, (wx, wy) in WINDOWS.items():
    vquad("WinBack", wx - 0.45, wx + 0.45, wy - 3.45, 1.05, 1.95, WIN_GLOW)    # far wall of the house, seen through the window
