"""SFX cue sheet for silent_circle.py (game sounds only, no music). Frames are video frames (30 fps, 0-based).
Event frames come from the scene script's EVENTS_JSON log line (events.json); the mapping below turns them into sounds.
Usage: python silent_circle_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random
random.seed(5)
TOTAL = 1479
SECTION_OR_PIT = [(36, 65), (107, 125), (231, 347), (690, 731), (762, 821), (966, 1001)]
C = []
def s(f, name, vol=1.0, pitch=1.0):
    if 0 <= f < TOTAL:
        C.append((f / 30.0, name, vol, pitch))
def in_ranges(f, rr):
    return any(a <= f <= b for a, b in rr)

def build(events):
    n = {"st": 0, "gw": 0, "tc": 0, "roar": 0, "boom": 0}
    def nxt(k, m):
        n[k] = n[k] % m + 1
        return n[k]
    hits_v = 0
    for f, kind, info in events:
        if kind == "step_stone":
            s(f, f"step/stone{nxt('st', 6)}", 0.9)
        elif kind == "vibration":
            arr = f + 16
            loud = in_ranges(arr, SECTION_OR_PIT) or f < 40 or 610 < f < 660
            s(arr, f"mob/warden/tendril_clicks_{nxt('tc', 6)}", 0.85 if loud else 0.45)
        elif kind == "lever":
            s(f, "random/click", 0.9 if 126 <= f < 156 else 0.55)
        elif kind == "flip":
            for g in range(6):
                s(f + g * 3, "tile/piston/out", 0.55, 0.95 + 0.03 * g)
        elif kind == "bridge":
            for k in range(0, 16, 3):
                s(f + k, "tile/piston/out", 0.5, 0.9 + 0.02 * k)
        elif kind == "roar":
            s(f, f"mob/warden/roar_{nxt('roar', 5)}", 1.0)
        elif kind == "charge":
            pass
        elif kind == "boom":
            s(f - 26, "mob/warden/sonic_charge1", 0.9)
            s(f, f"mob/warden/sonic_boom{nxt('boom', 4)}", 1.0)
        elif kind == "villager_hurt":
            pass
        elif kind == "splash":
            big = 1080 < f < 1095
            s(f, "liquid/heavy_splash" if big else "liquid/splash", 1.0 if big else 0.85)
        elif kind == "baby_happy":
            s(f, "mob/villager/idle1", 0.7, 1.6)
            for k in (0, 3, 6, 9, 12):
                s(f + k, f"step/cloth{1 + k // 3 % 4}", 0.35, 1.3)
        elif kind == "baby_hurt":
            s(f, "mob/villager/hit2", 0.85, 1.55)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.9)
        elif kind == "golem_stomp":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 1.0, 0.85)
            s(f, "step/stone3", 0.8, 0.7)
        elif kind == "golem_damage":
            s(f, "mob/irongolem/damage1", 1.0)
            s(f + 1, "mob/irongolem/hit2", 0.6)
        elif kind == "punch":
            s(f, "entity/player/attack/weak1", 0.8); s(f + 1, "mob/irongolem/hit1", 0.45)
        elif kind == "golem_attack":
            s(f, "mob/irongolem/throw", 1.0); s(f + 1, "damage/hit1", 0.9)
        elif kind == "baby_run":
            for k in range(0, 46, 3):
                s(f + k, f"step/cloth{1 + (k // 3) % 4}", 0.3, 1.35)
        elif kind == "emerge":
            s(f, "liquid/splash2", 0.6); s(f + 4, "ambient/underwater/exit1", 0.5)
        elif kind == "golem_step_water":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.8); s(f + 2, f"liquid/swim{random.randint(1, 18)}", 0.4)
        elif kind == "take":
            s(f + 2, "mob/villager/yes1", 0.75, 1.55)
        elif kind == "celebrate":
            for k, (nm, p) in enumerate((("yes2", 1.0), ("yes3", 0.95), ("yes1", 1.05))):
                s(f + 4 + k * 5, f"mob/villager/{nm}", 0.28, p)
        elif kind == "heartbeat":
            if f > 1097:
                continue
            loud = in_ranges(f, SECTION_OR_PIT)
            s(f, f"mob/warden/heartbeat_{random.randint(1, 4)}", 0.75 if loud else 0.22)
    # villagers hit by the booms
    for f, nm in ((330, "hit1"), (466, "hit3"), (491, "hit4")):
        s(f + 1, f"mob/villager/{nm}", 0.8)
    # ambience: water lap on the wide / water shots, underwater muffle after the golem sinks
    for f in (66, 160, 350, 480, 930, 1056, 1200, 1225, 1250, 1290, 1345, 1395, 1440):
        s(f, "liquid/water", 0.35 if f < 1340 else 0.25)
    s(1090, "ambient/underwater/enter1", 0.6)
    s(1091, "ambient/underwater/underwater_ambience", 0.35)

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    build(ev)
    dur = TOTAL / 30.0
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
