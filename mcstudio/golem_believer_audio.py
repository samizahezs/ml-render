"""SFX cue sheet for golem_believer.py (game sounds only, no music). Frames are video frames (30 fps).
Usage: python golem_believer_audio.py sounds_dir out.wav   -> mixes every cue (with pitch) and normalises to -14 LUFS."""
import json, sys, subprocess
C = []
def s(f, name, vol=1.0, pitch=1.0):
    C.append((f / 30.0, name, vol, pitch))
# S1 hook: steps, the raid horn on beat 2
for f in (0, 8, 16, 24): s(f, f"step/grass{1 + f // 8 % 6}", 0.45)
s(29, "event/raid/raidhorn_01", 1.0)
s(52, "mob/pillager/idle1", 0.6); s(58, "mob/pillager/idle3", 0.5, 0.95)
# S4 bell (+ resonate: raiders are near)
s(101, "block/bell/bell_use01", 1.0); s(115, "block/bell/bell_use02", 1.0); s(122, "block/bell/resonate", 0.55)
# S5 panic, doors on the beat, golem steps
s(131, "mob/villager/haggle1", 0.55, 1.1); s(136, "mob/villager/no2", 0.5); s(150, "mob/villager/idle2", 0.4, 1.4)
s(144, "block/wooden_door/close1", 0.9); s(158, "block/wooden_door/close2", 0.9); s(159, "block/wooden_door/close3", 0.4)
for f in (140, 152, 164): s(f, f"mob/irongolem/walk{1 + f // 12 % 4}", 0.7)
# S6 wave 1 charges and fires
for f in (174, 178, 182, 186): s(f, f"step/grass{1 + f % 6}", 0.35)
s(176, "item/crossbow/loading_end", 0.6); s(181, "item/crossbow/shoot1", 0.9)
# S7 arrows hit the golem, cracks low -> medium
s(190, "random/bowhit1", 0.9); s(190, "mob/irongolem/hit1", 0.9); s(191, "mob/irongolem/damage1", 0.7)
s(196, "random/bowhit2", 0.9); s(196, "mob/irongolem/hit2", 0.9); s(197, "mob/irongolem/damage2", 0.8)
# S8 fling
s(206, "mob/irongolem/throw", 1.0); s(207, "mob/pillager/hurt1", 0.9)
# S9 stray arrow, baby squeal, door shut on the beat
s(218, "item/crossbow/shoot2", 0.5); s(223, "random/bowhit3", 0.9); s(224, "mob/villager/hit1", 0.7, 1.5)
for f in (216, 220): s(f, "step/grass3", 0.4)
s(223, "block/wooden_door/open1", 0.7); s(230, "block/wooden_door/close1", 1.0)
# S10 volley, cracks high, double fling
s(244, "item/crossbow/shoot3", 0.6); s(245, "item/crossbow/shoot1", 0.6, 1.05)
s(247, "random/bowhit4", 0.8); s(248, "random/bowhit1", 0.8); s(248, "mob/irongolem/hit3", 1.0); s(249, "mob/irongolem/damage1", 0.9)
s(254, "mob/irongolem/throw", 1.0); s(255, "mob/pillager/hurt2", 0.8); s(256, "mob/pillager/hurt3", 0.8, 1.05)
# S11 deaths
s(259, "mob/pillager/death1", 0.8); s(261, "mob/pillager/death2", 0.8); s(263, "mob/pillager/death1", 0.7, 0.92)
s(266, "mob/irongolem/walk2", 0.5, 0.9)
# S12 second horn, ravager roar
s(274, "event/raid/raidhorn_02", 1.0); s(283, "mob/pillager/celebrate1", 0.45); s(288, "mob/ravager/roar1", 0.95)
# S13 distant ravager steps under the quiet moment
for f in range(306, 346, 12): s(f, f"mob/ravager/step{1 + f % 5}", 0.22)
# S14 chest: banner in, ingots out
s(348, "block/chest/open", 0.9); s(357, "random/pop", 0.35, 0.8); s(362, "random/pop", 0.45); s(366, "block/chest/close1", 0.9)
# S15 four repairs on the beats
for f in (374, 389, 403, 418): s(f, "mob/irongolem/repair", 1.0)
# S16
for f in (448, 458): s(f, f"mob/irongolem/walk{3 if f == 448 else 4}", 0.8)
# S18 ender chest
s(490, "dig/stone1", 0.8); s(496, "block/enderchest/open", 0.9); s(502, "random/pop", 0.4); s(509, "random/pop", 0.4, 1.1); s(513, "block/enderchest/close", 0.8)
# S19 / S21 iron blocks (block.metal.place = stone dig at pitch 1.5)
for i, f in enumerate((518, 533, 547, 562, 605, 612, 619, 626)): s(f, f"dig/stone{1 + i % 4}", 1.0, 1.5)
# S20 / S22 pumpkin, shears, golem stands up
s(576, "dig/wood1", 0.9); s(590, "block/pumpkin/carve1", 1.0); s(593, "dig/stone2", 0.7, 1.2); s(598, "mob/irongolem/walk1", 0.9)
s(634, "dig/wood2", 0.9); s(648, "block/pumpkin/carve2", 1.0); s(651, "dig/stone3", 0.7, 1.2); s(656, "mob/irongolem/walk3", 0.9)
# S23 sword draw
s(677, "item/armor/equip_iron1", 1.0)
# S25 the drop: three golems stomp as one
for f in (720, 734):
    s(f, "mob/irongolem/walk1", 1.0); s(f, "mob/irongolem/walk2", 0.9, 0.95); s(f, "mob/irongolem/walk4", 0.9, 1.05)
# S26 the charge
s(763, "mob/ravager/roar2", 1.0); s(765, "mob/pillager/celebrate3", 0.5)
for f in (766, 770, 774): s(f, f"mob/ravager/step{1 + f % 5}", 0.8); s(f + 1, "step/grass2", 0.35)
# S27-28 flings
s(782, "mob/irongolem/throw", 1.0); s(783, "mob/pillager/hurt1", 0.8)
s(796, "mob/irongolem/throw", 1.0); s(796, "mob/irongolem/throw", 0.8, 0.92); s(797, "mob/pillager/hurt3", 0.8)
# S29 sweep
s(816, "entity/player/attack/sweep1", 1.0); s(817, "mob/pillager/hurt2", 0.8); s(823, "mob/pillager/death2", 0.8)
# S30-31 ravager charge and head-butt
for f in range(836, 850, 4): s(f, f"mob/ravager/step{1 + f % 5}", 1.0)
s(855, "mob/ravager/bite1", 1.0); s(857, "mob/irongolem/hit4", 1.0); s(858, "mob/irongolem/damage2", 0.8)
# S32 the throw
s(871, "mob/irongolem/throw", 1.0); s(872, "mob/ravager/hurt1", 1.0); s(889, "mob/ravager/hurt2", 0.8); s(889, "dig/stone4", 0.9, 0.7)
# S33 crit
s(895, "step/grass4", 0.4); s(900, "entity/player/attack/crit1", 1.0); s(900, "entity/player/attack/strong1", 0.7); s(903, "mob/pillager/death1", 0.8)
# S34 triple fling
s(914, "mob/irongolem/throw", 1.0); s(914, "mob/irongolem/throw", 0.8, 0.93); s(915, "mob/irongolem/throw", 0.8, 1.07)
s(915, "mob/pillager/hurt1", 0.7); s(916, "mob/pillager/hurt2", 0.7, 1.08); s(917, "mob/pillager/hurt3", 0.7, 0.94)
# S35 last charge, three-golem hit, ravager death
s(924, "mob/ravager/roar3", 1.0)
for f in (928, 931, 934): s(f, f"mob/ravager/step{1 + f % 5}", 0.9)
s(936, "mob/irongolem/throw", 1.0); s(936, "mob/irongolem/throw", 0.8, 0.92); s(937, "mob/irongolem/throw", 0.8, 1.06); s(937, "mob/ravager/hurt3", 1.0)
s(944, "dig/stone1", 1.0, 0.6); s(945, "mob/ravager/death1", 1.0)
# S36 (v2) the ravager's big poof on beat 66, then quiet dawn wind
s(951, "random/pop", 0.9, 0.55); s(952, "random/pop", 0.6, 0.75)
# S38 morning: doors open, villagers out
for f, n in ((1026, 1), (1028, 2), (1031, 1)): s(f, f"block/wooden_door/open{n}", 0.7)
s(1034, "mob/villager/yes1", 0.6); s(1040, "mob/villager/yes2", 0.5, 1.5); s(1048, "mob/villager/idle1", 0.5); s(1058, "mob/villager/idle3", 0.55, 1.5)
# S39 the gift
s(1108, "mob/villager/yes3", 0.6, 1.5); s(1123, "random/pop", 0.7); s(1160, "mob/villager/idle2", 0.35); s(1182, "mob/villager/yes1", 0.3, 1.45)

if __name__ == "__main__":
    sdir, out = sys.argv[1], sys.argv[2]
    dur = 40.0
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    filt = []
    for i, (t, name, vol, pitch) in enumerate(C, start=1):
        args += ["-i", f"{sdir}/{name}.ogg"]
        ms = int(round(t * 1000))
        pf = f"asetrate={int(48000 * pitch)},aresample=48000," if pitch != 1.0 else ""
        filt.append(f"[{i}:a]aresample=48000,{pf}aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(C) + 1))
    filt.append(f"{mix}amix=inputs={len(C) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), "-ar", "48000", out]
    subprocess.run(args, check=True)
    print("mixed", len(C), "cues ->", out)
