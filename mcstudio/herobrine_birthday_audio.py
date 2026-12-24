"""SFX cue sheet for herobrine_birthday.py (game sounds only, no music). Frames are video frames (30 fps, 0-based).
Built from the scene's EVENTS_JSON line (events.json) incl. the "meta" event, so sound follows the keyed frames.
Usage: python herobrine_birthday_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random
random.seed(8)
C = []
META = {}
def s(f, name, vol=1.0, pitch=1.0, dur=None, fade_in=0.0, fade_out=0.4):
    if 0 <= f < META["total"]:
        C.append((f / 30.0, name, vol, pitch, dur, fade_in, fade_out))
def shot_of(f):
    cuts, names = META["cuts"], META["names"]
    for i in range(len(names)):
        if cuts[i] <= f < cuts[i + 1]:
            return names[i]
    return names[-1]
CAM_NEAR = {"hook", "sad", "lift", "babytilt", "clock", "snuff", "bread", "relight", "final", "poppy"}

def build(events):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    names = META["names"]; cuts = META["cuts"]
    S = {nm: cuts[i] for i, nm in enumerate(names)}
    E = {nm: cuts[i + 1] - 1 for i, nm in enumerate(names)}
    rain_stop = None
    for f, kind, info in events:
        sh = shot_of(f)
        if kind == "step":
            rig = info["rig"]
            if rig == "Herobrine":
                s(f, f"step/grass{nxt('hg', 6)}", 0.32 if sh in CAM_NEAR else 0.22, 0.95)
            elif rig == "Baby":
                s(f, f"step/grass{nxt('bg', 6)}" if info["y"] > -10.6 or info["y"] < -11.6 else f"step/wood{nxt('bw', 6)}", 0.22, 1.35)
            elif rig == "Golem":
                pass
            elif rig == "Trader":
                s(f, f"step/gravel{nxt('tg', 4)}", 0.22)
            else:
                s(f, f"step/grass{nxt('vg', 6)}", 0.12)
        elif kind == "qstep":
            if info["rig"].startswith("Llama"):
                s(f, f"mob/llama/step{nxt('ls', 5)}", 0.16)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.75 if sh == "golem" else 0.4)
        elif kind == "land":
            s(f, f"step/wood{nxt('lw', 6)}", 0.3, 1.3 if info["rig"] in ("Baby", "Cat") else 1.0)
        elif kind == "door_open":
            s(f, f"block/wooden_door/open{nxt("do", 2)}", 0.9 if sh in ("door", "doors", "doorsB") else 0.5, 0.92)
        elif kind == "trapdoor_close":
            s(f, f"block/wooden_trapdoor/close{nxt('tc', 3)}", 0.85)
        elif kind == "ignite":
            s(f, "fire/ignite", 0.85 if sh != "hook" else 1.0, random.uniform(0.95, 1.08))
        elif kind == "extinguish":
            s(f, f"block/candle/extinguish{nxt('ex', 3)}", 0.9)
        elif kind == "eat":
            s(f, f"random/eat{nxt('eat', 3)}", 0.55, 0.95)
        elif kind == "pop":
            s(f, "random/pop", 0.45, 1.5)
        elif kind == "pop_soft":
            s(f, "random/pop", 0.35, 1.2)
        elif kind == "throw":
            s(f, "random/pop", 0.3, 0.9)
        elif kind == "place":
            s(f, "step/wood3", 0.55, 1.4)
        elif kind == "swap":
            s(f, "item/armor/equip_generic1", 0.25, 1.4)
        elif kind == "drink":
            s(f, "mob/wandering_trader/drink_potion", 0.9)
        elif kind == "vanish":
            s(f, f"mob/wandering_trader/disappeared{nxt('dis', 2)}", 0.85)
        elif kind == "thunder":
            if info.get("near"):
                s(f, f"ambient/weather/thunder{nxt('th', 3)}", 1.25)
            else:
                s(f + 12, f"ambient/weather/thunder{nxt('th', 3)}", 0.45, 0.9)
        elif kind == "hmm":
            s(f, f"mob/villager/idle{nxt('vi', 3)}" if sh in ("doors", "doorsB") else f"mob/villager/yes{nxt('vy', 3)}", 0.5)
        elif kind == "meow":
            s(f, f"mob/cat/meow{nxt('meow', 4)}", 0.6)
        elif kind == "purr":
            s(f, f"mob/cat/purr{nxt('purr', 3)}", 0.45)
        elif kind == "sit":
            s(f, f"step/wood{nxt('sw', 6)}", 0.25)
        elif kind == "fw_launch":
            s(f, "fireworks/launch1", 1.0)
        elif kind == "fw_blast":
            s(f, "fireworks/largeblast1", 1.0)
            s(f + 14, "fireworks/twinkle1", 0.8)
        elif kind == "rain_stop":
            rain_stop = f
    # weather beds: rain loops (overlapping, faded), heavier layer, then the clear-night candle crackle
    t_end = rain_stop if rain_stop is not None else META["total"]
    f = 0; k = 0
    while f < t_end + 30:
        seg = 6.0
        last = f + int(seg * 30) >= t_end + 30
        d = min(seg + 0.5, (t_end + 32 - f) / 30.0)
        heavy = S["clock"] + 46 <= f < S["lift"]
        s(f, f"ambient/weather/rain{(k % 8) + 1}", 0.55 if heavy else 0.42, dur=d, fade_in=0.4 if k else 0.0, fade_out=1.0 if last else 0.4)
        f += int(seg * 30); k += 1
    s(S["clock"] + 46, "ambient/weather/rain3", 0.35, 0.92, dur=(S["lift"] - S["clock"] - 46) / 30.0, fade_in=0.6, fade_out=0.8)
    for f0 in (S["wide"] + 10, S["sad"] + 2, S["final"] + 6, S["final"] + 70, S["relight"] + 40):
        s(f0, f"block/candle/ambient{nxt('ca', 9)}", 0.4)
    s(S["babytilt"] + 8, "mob/villager/yes2", 0.32, 1.5)       # the baby's little "hm" as it tilts its head

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    build(ev)
    C[:] = [c for c in C if c[2] > 0]
    dur = META["total"] / 30.0
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
    filt = []
    for i, (t, name, vol, pitch, d, fi, fo) in enumerate(C, start=1):
        args += ["-i", f"{sdir}/{name}.ogg"]
        ms = int(round(t * 1000))
        pf = f"asetrate={int(48000 * pitch)},aresample=48000," if pitch != 1.0 else ""
        tr = f"atrim=0:{d},afade=t=out:st={max(0, d - fo)}:d={fo}," if d else ""
        fin = f"afade=t=in:st=0:d={fi}," if fi else ""
        filt.append(f"[{i}:a]aresample=48000,{pf}{tr}{fin}aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(C) + 1))
    filt.append(f"{mix}amix=inputs={len(C) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), "-ar", "48000", out]
    subprocess.run(args, check=True)
    print("mixed", len(C), "cues ->", out)
