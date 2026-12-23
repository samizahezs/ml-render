"""SFX cue sheet for silent_circle.py v2 (game sounds only, no music). Frames are video frames (30 fps, 0-based).
Everything comes from the scene script's EVENTS_JSON log line (events.json), including a "meta" event with the total
length, the cuts and the section ranges, so the sound always follows the keyed frames.
Usage: python silent_circle_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random
random.seed(5)
C = []
META = {}
def s(f, name, vol=1.0, pitch=1.0, dur=None):
    if 0 <= f < META["total"]:
        C.append((f / 30.0, name, vol, pitch, dur))
def in_ranges(f, rr):
    return any(a <= f <= b for a, b in rr)
def shot_of(f):
    cuts, names = META["cuts"], META["names"]
    for i in range(len(names)):
        if cuts[i] <= f < cuts[i + 1]:
            return names[i]
    return names[-1]

def build(events):
    n = {"st": 0, "gw": 0, "tc": 0, "roar": 0, "boom": 0, "cl": 0, "hb": 0}
    def nxt(k, m):
        n[k] = n[k] % m + 1
        return n[k]
    sec = [tuple(r) for r in META["section"]]
    names = META["names"]; cuts = META["cuts"]
    S = {nm: cuts[i] for i, nm in enumerate(names)}
    loud_shots = {"h2", "h3", "wsec", "gsec", "a3", "boomA", "stomp", "roar", "boomG", "boom2", "leave", "drop"}
    for f, kind, info in events:
        sh = shot_of(f)
        if kind == "step_stone":
            s(f, f"step/stone{nxt('st', 6)}", 0.95)
        elif kind == "step_wool":
            s(f, f"step/cloth{nxt('cl', 4)}", 0.55)
        elif kind == "tendril":
            s(f, f"mob/warden/tendril_clicks_{nxt('tc', 6)}", 0.9 if info == "loud" else 0.5)
        elif kind == "listening_angry":
            s(f, "mob/warden/listening_angry_2", 0.9)
        elif kind == "sniff":
            s(f, "mob/warden/sniff_2", 0.8)
        elif kind == "lever":
            s(f, "random/click", 0.9 if info == "close" else 0.5)
        elif kind == "flip":
            for g in range(6):
                s(f + g * 3, "tile/piston/out", 0.5, 0.95 + 0.03 * g)
        elif kind == "bridge":
            for k in range(0, 16, 3):
                s(f + k, "tile/piston/out", 0.5, 0.9 + 0.02 * k)
        elif kind == "roar":
            s(f, f"mob/warden/roar_{nxt('roar', 5)}", 1.0, dur=1.6 if sh == "roar" else 1.5)
        elif kind == "boom":
            s(f - 22, "mob/warden/sonic_charge1", 0.85, dur=0.75)
            s(f, f"mob/warden/sonic_boom{nxt('boom', 4)}", 1.0)
        elif kind == "charge_start":
            s(f, "mob/warden/sonic_charge2", 0.8, dur=1.5)
        elif kind == "hurt":
            if info == "Steve":
                s(f + 1, "damage/hit2", 0.85)
            else:
                s(f + 1, f"mob/villager/hit{random.randint(1, 4)}", 0.8)
        elif kind == "splash":
            big = sh == "drop"
            s(f, "liquid/heavy_splash" if big else "liquid/splash", 1.0 if big else 0.85)
        elif kind == "underwater":
            s(f, "ambient/underwater/enter1", 0.55)
            s(f + 2, "ambient/underwater/underwater_ambience", 0.3, dur=1.2)
        elif kind == "baby_happy":
            s(f, "mob/villager/idle1", 0.7, 1.6)
            for k in (0, 3, 6, 9, 12):
                s(f + k, f"step/cloth{1 + k // 3 % 4}", 0.35, 1.3)
        elif kind == "baby_hurt":
            s(f, "mob/villager/hit2", 0.85, 1.55)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.9)
            if sh in ("leave", "gwalk"):
                s(f, "step/stone4", 0.6, 0.8)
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
        elif kind == "golem_soft":
            pass
        elif kind == "baby_run":
            for k in range(0, int(info or 15), 3):
                s(f + k, f"step/cloth{1 + (k // 3) % 4}", 0.3, 1.35)
        elif kind == "prize":
            s(f, "random/pop", 0.5, 0.8); s(f + 6, "random/pop", 0.4, 1.0)
        elif kind == "emerge":
            s(f, "liquid/splash2", 0.6); s(f + 4, "ambient/underwater/exit1", 0.5)
        elif kind == "golem_step_water":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.8); s(f + 2, f"liquid/swim{random.randint(1, 18)}", 0.4)
        elif kind == "poppy":
            pass
        elif kind == "take":
            s(f + 2, "mob/villager/yes1", 0.75, 1.55)
        elif kind == "celebrate":
            for k, (nm, p) in enumerate((("yes2", 1.0), ("yes3", 0.95), ("yes1", 1.05))):
                s(f + 4 + k * 5, f"mob/villager/{nm}", 0.28, p)
        elif kind == "heartbeat":
            if f >= S["alone"] or f < S["h2"]:
                continue
            loud = sh in loud_shots
            s(f, f"mob/warden/heartbeat_{random.randint(1, 4)}", 0.75 if loud else 0.2)
    # ambience: water lap on wide / water shots
    for nm in ("est", "splA", "cC", "splS", "bridge", "run", "edge", "emerge", "poppy", "final"):
        f0 = S[nm]
        s(f0 + 2, "liquid/water", 0.32 if nm != "final" else 0.22, dur=2.5)
    s(S["final"] + 66, "liquid/water", 0.2, dur=2.0)

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    build(ev)
    dur = META["total"] / 30.0
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    filt = []
    for i, (t, name, vol, pitch, d) in enumerate(C, start=1):
        args += ["-i", f"{sdir}/{name}.ogg"]
        ms = int(round(t * 1000))
        pf = f"asetrate={int(48000 * pitch)},aresample=48000," if pitch != 1.0 else ""
        tr = f"atrim=0:{d},afade=t=out:st={max(0, d - 0.25)}:d=0.25," if d else ""
        filt.append(f"[{i}:a]aresample=48000,{pf}{tr}aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(C) + 1))
    filt.append(f"{mix}amix=inputs={len(C) + 1}:normalize=0:duration=first,loudnorm=I=-14.5:TP=-1.5:LRA=11[out]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), "-ar", "48000", out]
    subprocess.run(args, check=True)
    print("mixed", len(C), "cues ->", out)
