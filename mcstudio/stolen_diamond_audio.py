"""SFX cue sheet for stolen_diamond.py (game sounds only, no music). Frames are video frames (30 fps, 0-based).
Built from the scene script's EVENTS_JSON line (events.json), including a "meta" event (total, cuts, names, sets),
so the sound always follows the keyed frames.
Usage: python stolen_diamond_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random
random.seed(5)
C = []
META = {}
def s(f, name, vol=1.0, pitch=1.0, dur=None, fade_in=0.0):
    if 0 <= f < META["total"]:
        C.append((f / 30.0, name, vol, pitch, dur, fade_in))
def shot_of(f):
    cuts, names = META["cuts"], META["names"]
    for i in range(len(names)):
        if cuts[i] <= f < cuts[i + 1]:
            return names[i]
    return names[-1]

def build(events):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    names = META["names"]; cuts = META["cuts"]; sets = META["sets"]
    S = {nm: cuts[i] for i, nm in enumerate(names)}
    E = {nm: cuts[i + 1] - 1 for i, nm in enumerate(names)}
    for f, kind, info in events:
        sh = shot_of(f); st = sets[sh]
        if kind == "pick":
            s(f, f"dig/stone{nxt('dig', 4)}", 0.8, 1.05)
        elif kind == "ore_break":
            s(f, f"dig/stone{nxt('dig', 4)}", 1.0, 0.95)
            s(f + 1, "random/break", 0.25, 1.4)
        elif kind == "item_land":
            pass
        elif kind == "pickup":
            s(f, "random/pop", 0.75, 1.65)
        elif kind == "punch":
            s(f, "entity/player/attack/knockback1", 0.9)
            s(f, "damage/hit1", 0.55, 1.05)
        elif kind == "fall":
            s(f, "step/stone2", 0.9, 0.75)
        elif kind == "step":
            if info["rig"] == "Warden":
                continue
            if st == "A":
                nm = f"step/gravel{nxt('gv', 4)}" if random.random() < 0.3 else f"step/stone{nxt('st', 6)}"
            elif st == "D":
                nm = f"block/sculk/step{nxt('sk', 6)}" if info["x"] < 1 else f"step/stone{nxt('st', 6)}"
            else:
                nm = f"step/grass{nxt('gr', 6)}"
            s(f, nm, 0.55 if info.get("run") else 0.4)
        elif kind == "sneak_down":
            pass
        elif kind == "sensor":
            s(f, f"block/sculk_sensor/sculk_clicking{nxt('sc', 6)}", 1.0)
            s(f + 28, f"block/sculk_sensor/sculk_clicking_stop{nxt('scs', 5)}", 0.6)
        elif kind == "sensor_far":
            s(f, f"block/sculk_sensor/sculk_clicking{nxt('sc', 6)}", 0.45)
        elif kind == "vibration":
            pass
        elif kind == "shriek":
            s(f, f"block/sculk_shrieker/shriek{nxt('sh', 5)}", 1.0 if sh not in ("wide",) else 0.75, 0.95 if info.get("long") else 1.0,
              dur=2.8 if info.get("long") else None)
        elif kind == "darkness":
            pass
        elif kind == "land":
            s(f, f"block/sculk/step{nxt('sk', 6)}", 0.7)
        elif kind == "laugh":
            pass
        elif kind == "rumble":
            s(f, "mob/warden/dig", 0.9, 1.0, dur=1.6, fade_in=0.4)
            s(f + 6, "ambient/underwater/additions/earth_crack", 0.6)
        elif kind == "emerge":
            s(f, "mob/warden/emerge", 1.0)
        elif kind == "dig":
            s(f, f"block/sculk/break{nxt('skb', 5)}", 0.5, 0.8)
        elif kind == "heartbeat":
            s(f, f"mob/warden/heartbeat_{nxt('hb', 4)}", 0.85)
        elif kind == "heartbeat_faint":
            s(f, f"mob/warden/heartbeat_{nxt('hb', 4)}", 0.22)
        elif kind == "heart_close":
            s(f, f"mob/warden/nearby_closest_{nxt('nc', 4)}", 0.5)
        elif kind == "warden_step":
            s(f, f"mob/warden/step_{nxt('ws', 4)}", 0.85)
        elif kind == "sniff":
            s(f, f"mob/warden/sniff_{nxt('sn', 4)}", 1.0)
        elif kind == "switch":
            s(f, "item/armor/equip_generic1", 0.35, 1.2)
        elif kind == "draw":
            s(f, "item/crossbow/loading_start", 0.35, 1.1)
        elif kind == "shoot":
            s(f, "random/bow", 0.9)
        elif kind == "arrow_hit":
            s(f, f"random/bowhit{nxt('bh', 4)}", 1.0)
        elif kind == "tendril":
            s(f, f"mob/warden/tendril_clicks_{nxt('tc', 6)}", 0.9)
        elif kind == "listen":
            s(f, f"mob/warden/listening_{nxt('li', 5)}", 0.9)
        elif kind == "sneak_steps":
            pass
        elif kind == "sneak_steps_grass":
            pass
        elif kind == "stand":
            pass
        elif kind == "throw":
            s(f, "random/bow", 0.25, 1.6)
    # ambience beds
    for nm in names:
        f0 = S[nm]; f1 = E[nm]
        d = (f1 - f0 + 1) / 30.0
        if sets[nm] == "A":
            s(f0, f"ambient/cave/cave{random.randint(1, 23)}", 0.22, dur=d) if nm == "hook" else None
        elif sets[nm] == "D":
            pass
    s(S["hook"] + 18, "block/pointed_dripstone/drip_water1", 0.4)
    s(S["rise"] + 10, "block/pointed_dripstone/drip_water3", 0.35)
    s(S["wide"], "ambient/cave/cave13", 0.45, dur=(S["mouth"] - S["wide"]) / 30.0)
    s(S["emerge"] + 20, "ambient/cave/cave7", 0.4, dur=6.0)
    s(S["mouth"] + 2, "ambient/underwater/exit1", 0.0)

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    build(ev)
    C[:] = [c for c in C if c[2] > 0]
    dur = META["total"] / 30.0
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    filt = []
    for i, (t, name, vol, pitch, d, fi) in enumerate(C, start=1):
        args += ["-i", f"{sdir}/{name}.ogg"]
        ms = int(round(t * 1000))
        pf = f"asetrate={int(48000 * pitch)},aresample=48000," if pitch != 1.0 else ""
        tr = f"atrim=0:{d},afade=t=out:st={max(0, d - 0.4)}:d=0.4," if d else ""
        fin = f"afade=t=in:st=0:d={fi}," if fi else ""
        filt.append(f"[{i}:a]aresample=48000,{pf}{tr}{fin}aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(C) + 1))
    filt.append(f"{mix}amix=inputs={len(C) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), "-ar", "48000", out]
    subprocess.run(args, check=True)
    print("mixed", len(C), "cues ->", out)
