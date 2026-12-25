"""SFX + note-block cue sheet for herobrine_birthday.py v5 (game sounds only; Happy Birthday melody = public domain, played on MC note blocks).
Frames are video frames (30 fps, 0-based), taken from the scene's EVENTS_JSON (events.json) incl. the "meta" event.
v5: the weather is a CONTINUOUS bed (rain1-8 crossfaded into one loop -> never a silent frame while rain falls), the rain fades over the
same frames as the picture, a soft night bed (candle crackle + far, low-passed wind made from the rain loop) carries the clear night,
and the note-block song runs to the last frame.
Usage: python herobrine_birthday_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random, os, tempfile
import numpy as np
random.seed(8)
SR = 48000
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
CAM_NEAR = {"hook", "sad", "lift", "babytilt", "clock", "snuff", "bread", "relight", "final", "poppy", "eat", "joy", "singcu"}
# note-block pitch: harp at pitch 1.0 = F#4; the melody is transposed down 2 semitones so it fits the F#3-F#5 range
SEMI = {"G4": -1, "A4": 1, "B4": 3, "C5": 4, "D5": 6, "E5": 8, "F5": 9, "G5": 11}
BASS = {0: 4, 1: -1, 2: -1, 3: 4, 4: 4, 5: -3, 6: 4, 7: -1, 8: 4}       # bar -> bass root (Bb, F, Eb rel. F#)

def decode(path):
    out = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, 2).copy()
def loop_bed(files, seconds, xf=0.3, seed=0):
    """crossfaded concatenation of the given clips (equal-power), long enough for `seconds`."""
    rnd = random.Random(seed); clips = [decode(f) for f in files]
    n = int(seconds * SR) + SR; out = np.zeros((0, 2), np.float32); X = int(xf * SR)
    w = np.linspace(0, 1, X, dtype=np.float32)[:, None]
    while len(out) < n:
        c = clips[rnd.randrange(len(clips))]
        if len(out) == 0:
            out = c.copy(); continue
        head = out[:-X]; tail = out[-X:] * np.cos(w * np.pi / 2) + c[:X] * np.sin(w * np.pi / 2)
        out = np.concatenate([head, tail, c[X:]])
    return out[:n]
def env(points, total_frames):
    """piecewise-linear gain per sample from (frame, gain) points."""
    fr = np.arange(int(total_frames / 30 * SR)) / SR * 30
    xs, ys = zip(*sorted(points))
    return np.interp(fr, xs, ys).astype(np.float32)[:, None]

def build(events, sdir):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    names = META["names"]; cuts = META["cuts"]
    S = {nm: cuts[i] for i, nm in enumerate(names)}
    E = {nm: cuts[i + 1] - 1 for i, nm in enumerate(names)}
    rain_fade = (None, None); heavy_on = None; blow = None; notes = []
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
            s(f, f"block/wooden_door/open{nxt('do', 2)}", 0.9 if sh in ("door", "doors", "doorsB") else 0.5, 0.92)
        elif kind == "trapdoor_close":
            s(f, f"block/wooden_trapdoor/close{nxt('tc', 3)}", 0.9)
        elif kind == "trapdoor_open":
            s(f, f"block/wooden_trapdoor/open{nxt('to', 3)}", 0.8)
        elif kind == "ignite":
            s(f, "fire/ignite", 0.85 if sh != "hook" else 1.0, random.uniform(0.95, 1.08))
        elif kind == "extinguish":
            s(f, f"block/candle/extinguish{nxt('ex', 3)}", 0.9)
        elif kind == "eat":
            s(f, f"random/eat{nxt('eat', 3)}", 0.6, 0.95)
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
            s(f + 12, f"ambient/weather/thunder{nxt('th', 3)}", 0.45, 0.9)
        elif kind == "hmm":
            s(f, f"mob/villager/idle{nxt('vi', 3)}" if sh in ("doors", "doorsB", "watch") else f"mob/villager/yes{nxt('vy', 3)}", 0.5)
        elif kind == "meow":
            s(f, f"mob/cat/meow{nxt('meow', 4)}", 0.6)
        elif kind == "fw_launch":
            s(f, "fireworks/launch1", 1.0)
        elif kind == "fw_blast":
            s(f, "fireworks/largeblast1", 0.9)
            s(f + 14, "fireworks/twinkle1", 0.7)
        elif kind == "rain_heavy":
            heavy_on = f
        elif kind == "rain_fade":
            rain_fade = (f, info["end"])
        elif kind == "note":
            notes.append((f, info))
        elif kind == "hum":
            k = info["k"]; semi = SEMI[info["n"]]
            base = 1.0 if info["rig"] != "Baby" else 1.5
            nm = "mob/villager/" + ("yes" if k % 2 == 0 else "idle") + str(nxt("hum%d" % k, 3))
            s(f, nm, 0.2 if info["rig"] != "Baby" else 0.16, base * 2 ** (semi / 24.0))
        elif kind == "blow":
            blow = f
        elif kind == "cheer":
            s(f, "mob/villager/yes1", 0.55, 1.05); s(f + 4, "mob/villager/yes3", 0.5, 0.95); s(f + 9, "mob/villager/yes2", 0.45, 1.6)
            s(f + 6, f"mob/cat/meow{nxt('meow', 4)}", 0.4); s(f + 2, "random/levelup", 0.22, 1.2)
    # note blocks: harp melody + bass on the downbeats
    for f, info in notes:
        s(f, "note/harp", 0.85, 2 ** (SEMI[info["n"]] / 12.0), dur=max(0.35, info["d"] + 0.25), fade_out=0.2)
        if info.get("down"):
            bar = sum(1 for g, _ in notes if g <= f and _.get("down")) - 1
            s(f, "note/bass", 0.7, 2 ** (BASS.get(min(bar, 8), 4) / 12.0), dur=0.8, fade_out=0.3)
    if notes:                                                  # a soft closing chord under the cheer (Bb major on bells)
        fl = notes[-1][0] + int(notes[-1][1]["d"] * 30)
        for k, semi in enumerate((4, 8, 11)):
            s(fl + 30 + k * 3, "note/bell", 0.35, 2 ** ((semi - 12) / 12.0), dur=2.0, fade_out=1.0)
    for f0 in (S["wide"] + 10, S["sad"] + 2, S["relight"] + 40, S["moonlit"] + 10, S["poppy"] + 20):
        s(f0, f"block/candle/ambient{nxt('ca', 9)}", 0.4)
    s(S["babytilt"] + 8, "mob/villager/yes2", 0.32, 1.5)
    return heavy_on, rain_fade

def beds(sdir, heavy_on, rain_fade, total):
    T = total / 30.0
    rain = loop_bed([f"{sdir}/ambient/weather/rain{i}.ogg" for i in range(1, 9)], T, seed=1)
    rain2 = loop_bed([f"{sdir}/ambient/weather/rain{i}.ogg" for i in range(1, 9)], T, seed=7)
    f0, f1 = rain_fade
    g1 = env([(0, 0.42), (f0, 0.42), ((f0 + f1) / 2, 0.16), (f1, 0.0), (total, 0.0)], total)
    h0 = heavy_on or 0
    g2 = env([(0, 0.0), (h0, 0.0), (h0 + 20, 0.3), (f0 - 30, 0.3), (f0, 0.0), (total, 0.0)], total)
    L = len(g1)
    bed = rain[SR // 2:SR // 2 + L] * g1 + rain2[:L] * g2
    # night bed: far wind (heavily low-passed rain loop) + candle crackle loop, fading in under the rain fade
    wind = loop_bed([f"{sdir}/ambient/weather/rain{i}.ogg" for i in (2, 4, 6)], T, seed=3)
    a = np.exp(-2 * np.pi * 400 / SR)
    try:
        from scipy.signal import lfilter
        lp = lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], wind, axis=0), axis=0).astype(np.float32)
    except Exception:
        k = 200; ker = np.ones(k, np.float32) / k
        lp = np.stack([np.convolve(np.convolve(wind[:, c], ker, "same"), ker, "same") for c in range(2)], 1)
    crack = loop_bed([f"{sdir}/block/candle/ambient{i}.ogg" for i in range(1, 10)], T, xf=0.2, seed=5)
    gw = env([(0, 0.0), (f0, 0.0), (f1, 6.0), (total, 6.0)], total)
    gc = env([(0, 0.0), (f0, 0.0), (f1, 0.5), (total, 0.5)], total)
    bed = bed + lp[:L] * gw + crack[:L] * gc
    return bed

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    heavy_on, rain_fade = build(ev, sdir)
    tot = META["total"]
    bed = beds(sdir, heavy_on, rain_fade, tot)
    tmp = tempfile.mkdtemp(); bp = os.path.join(tmp, "bed.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", bp], input=bed.astype(np.float32).tobytes(), check=True)
    C[:] = [c for c in C if c[2] > 0]
    dur = tot / 30.0
    args = ["ffmpeg", "-y", "-loglevel", "error", "-i", bp]
    filt = []
    for i, (t, name, vol, pitch, d, fi, fo) in enumerate(C, start=1):
        args += ["-i", f"{sdir}/{name}.ogg"]
        ms = int(round(t * 1000))
        pf = f"asetrate={int(SR * pitch)},aresample={SR}," if pitch != 1.0 else ""
        tr = f"atrim=0:{d},afade=t=out:st={max(0, d - fo)}:d={fo}," if d else ""
        fin = f"afade=t=in:st=0:d={fi}," if fi else ""
        filt.append(f"[{i}:a]aresample={SR},{pf}{tr}{fin}aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(C) + 1))
    filt.append(f"{mix}amix=inputs={len(C) + 1}:normalize=0:duration=first[out]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), "-ar", str(SR), out]
    subprocess.run(args, check=True)
    print("mixed", len(C), "cues + continuous bed ->", out)
