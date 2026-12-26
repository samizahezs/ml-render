"""SFX cue sheet for aura_v4.py (True Aura v4, 56 s): Minecraft game sounds only, every cue placed from the scene's EVENTS_JSON (events.json),
so the sound always matches the keyed frames. No music (the user adds a phonk track in YouTube). Continuous bed: soft air + lava loop
whose level follows the shots near the pool (never a silent frame).
Usage: python aura_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random, os, tempfile
import numpy as np
random.seed(5)
SR = 48000
C = []
META = {}
def s(f, name, vol=1.0, pitch=1.0, dur=None, fade_in=0.0, fade_out=0.3):
    if 0 <= f < META["total"]:
        C.append((f / 30.0, name, vol, pitch, dur, fade_in, fade_out))
def shot_of(f):
    cuts, names = META["cuts"], META["names"]
    for i in range(len(names)):
        if cuts[i] <= f < cuts[i + 1]:
            return names[i]
    return names[-1]
def decode(path):
    out = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, 2).copy()
def loop_bed(files, seconds, xf=0.4, seed=0):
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
    fr = np.arange(int(total_frames / 30 * SR)) / SR * 30
    xs, ys = zip(*sorted(points))
    return np.interp(fr, xs, ys).astype(np.float32)[:, None]
NEAR_POOL = {"ring2_fall", "island", "ring1_fall", "pillar_reveal", "crack1", "tremble", "e_passes", "crack2", "crack3_look", "bridge", "pillar_gives", "catch", "pull_up", "breath", "back_to_rim", "gift_a", "gift_b", "baby_relief", "final"}
SILENCE = (960, 979)
PIT_OPEN = 474
CLOSE = {"alone", "danger", "h_sees", "e_sees", "h_drops", "e_back", "h_smile", "e_fade", "rescue", "gift"}

def build(events):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    for f, kind, info in events:
        sh = shot_of(f)
        if kind == "step":
            rig = info["rig"]
            if rig == "Herobrine":
                s(f, f"step/gravel{nxt('hg', 4)}", 0.42 if sh in ("run_pickup", "bridge", "h_stand") else 0.3, 1.0)
            elif rig == "Entity303":
                s(f, f"step/gravel{nxt('eg', 4)}", 0.34 if sh in ("e_arrive", "e_passes") else 0.2, 0.85)
            elif rig == "Baby":
                s(f, f"step/gravel{nxt('bg', 4)}", 0.18, 1.45)
            elif rig == "Golem":
                s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.55 if sh in ("gather_golem",) else 0.25)
            else:
                s(f, f"step/gravel{nxt('vg', 4)}", 0.13, 1.1)
        elif kind == "land":
            s(f, f"step/gravel{nxt('lg', 4)}", 0.25, 1.4)
        elif kind == "thunder":
            s(f, f"ambient/weather/thunder{nxt('th', 3)}", 0.95, 1.0)
            s(f, f"random/explode{nxt('ex', 4)}", 0.45, 0.6)
        elif kind == "power_up":
            if info["who"] == "hero":
                s(f, "block/beacon/activate", 0.9, 1.0); s(f + 8, "block/beacon/power1", 0.55, 0.9)
            else:
                s(f, "block/beacon/activate", 0.85, 0.78); s(f + 6, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.75, 0.9)
        elif kind == "crackle":
            for k in range(info.get("n", 4)):
                s(f + int(k * 4.5), f"dig/gravel{nxt('dg', 4)}", 0.38 + 0.05 * k, 0.8 + 0.05 * k)
        elif kind == "crack_hiss":
            s(f, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.55, 1.35, dur=0.6); s(f, "random/fizz", 0.25, 1.4)
        elif kind == "clash":
            s(f, f"random/explode{nxt('ex', 4)}", 0.95, 0.85); s(f + 1, "block/beacon/deactivate", 0.4, 1.6)
        elif kind == "block_break":
            s(f, f"dig/{'stone' if info['bt'] == 'cobble' else 'gravel'}{nxt('bb', 4)}", 1.0, 0.85)
        elif kind == "lava_fizz":
            s(f, "random/fizz", 0.55, 1.0)
        elif kind == "lava_pop":
            s(f, "liquid/lavapop", 0.75, random.uniform(0.9, 1.1))
        elif kind == "baby_hurt_free_gasp":
            s(f, f"mob/villager/no{nxt('bn', 3)}", 0.62, 1.6)
        elif kind == "baby_no":
            s(f, f"mob/villager/no{nxt('bn', 3)}", 0.6, 1.55)
        elif kind == "baby_hmm":
            s(f, f"mob/villager/idle{nxt('bi', 3)}", 0.45, 1.55)
        elif kind == "baby_yes":
            s(f, f"mob/villager/yes{nxt('by', 3)}", 0.6, 1.55)
        elif kind == "hmm":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.42)
        elif kind == "hmm_scared":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.45, 1.05)
        elif kind == "kneel":
            s(f, f"step/gravel{nxt('kg', 4)}", 0.6, 0.75)
        elif kind == "grab":
            s(f, "random/pop", 0.3, 0.6)
        elif kind == "power_off":
            s(f, "block/beacon/deactivate", 1.0, 1.0)
        elif kind == "crackle_stutter":
            s(f, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.35, 1.5, dur=0.25); s(f + 6, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.3, 1.6, dur=0.2)
        elif kind == "take":
            s(f, "random/pop", 0.5, 1.25)
        elif kind == "door_open":
            s(f, f"block/wooden_door/open{nxt('do', 2)}", 0.9 if sh in ("flee", "doors", "doors_open") else 0.45)
        elif kind == "door_close":
            s(f, f"block/wooden_door/close{nxt('dc', 2)}", 1.0 if sh in ("flee", "doors") else 0.5)
        elif kind == "golem_plant":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 1.0, 0.85)
        elif kind == "anchor_charge":
            s(f, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.8, 0.85)
        elif kind == "smoke_hiss":
            s(f, "random/fizz", 0.35, 0.5)
        elif kind == "power_up2":
            s(f, f"block/respawn_anchor/charge{nxt('ra', 3)}", 0.9, 0.7); s(f + 2, "block/beacon/power2", 0.6, 0.8)
        elif kind == "boom_low":
            s(f, f"random/explode{nxt('ex', 4)}", 0.4, 0.55)
        elif kind == "ring_close":
            s(f, "block/beacon/deactivate", 0.45, 1.5); s(f, f"dig/gravel{nxt('dg', 4)}", 0.6, 0.7)
        elif kind == "item_pop":
            s(f, "random/pop", 0.35, 1.3)
        elif kind == "baby_whimper":
            s(f, f"mob/villager/idle{nxt('bi', 3)}", 0.4, 1.65)
        elif kind == "stone_hit":
            s(f, f"dig/gravel{nxt('dg', 4)}", 0.55, 0.9)
        elif kind == "stone_break":
            s(f, f"dig/gravel{nxt('dg', 4)}", 0.8, 0.75)
        elif kind == "stone_break_hot":
            s(f, f"dig/gravel{nxt('dg', 4)}", 0.9, 0.7); s(f + 1, "random/fizz", 0.4, 1.2)
        elif kind == "pulse":
            s(f, "block/beacon/power3", 0.55, 1.4); s(f, f"block/amethyst/resonate{nxt('am', 4)}", 0.5, 1.2)
        elif kind == "power_off_soft":
            s(f, "block/beacon/deactivate", 0.6, 0.85)
        elif kind == "ent_ambient":
            s(f, f"block/respawn_anchor/ambient{nxt('rab', 3)}", 0.55, 0.9)
        elif kind == "pickup":
            s(f, "random/pop", 0.5, 1.6)
        elif kind == "place":
            s(f, f"dig/gravel{nxt('pl', 4)}", 0.8, 1.0)
        elif kind == "pillar_break":
            s(f, f"dig/gravel{nxt('dg', 4)}", 1.0, 0.65); s(f + 1, f"dig/stone{nxt('ds', 4)}", 0.6, 0.7)
        elif kind == "dive":
            s(f, f"step/gravel{nxt('kg', 4)}", 0.7, 0.8)
        elif kind == "catch":
            s(f, f"mob/villager/hit{nxt('vh', 4)}", 0.35, 1.6); s(f, f"step/stone{nxt('st', 6)}", 0.7, 0.7)
        elif kind == "strain":
            s(f, f"step/gravel{nxt('kg', 4)}", 0.4, 0.7)
        elif kind == "land_soft":
            s(f, f"step/gravel{nxt('lg', 4)}", 0.35, 1.4)
        elif kind == "baby_yes_quiet":
            s(f, f"mob/villager/yes{nxt('by', 3)}", 0.35, 1.6)
        elif kind == "silence_begin":
            pass
        elif kind == "sprint":
            pass
        elif kind == "fade":
            s(f, f"block/respawn_anchor/deplete{nxt('rd', 2)}", 0.8, 0.8); s(f + 4, "random/fizz", 0.6, 0.8)
    return n

def beds(sdir, total):
    T = total / 30.0
    names, cuts = META["names"], META["cuts"]
    lava = loop_bed([f"{sdir}/liquid/lava.ogg"], T, xf=0.6, seed=2)
    pts = []
    for i, nm in enumerate(names):
        g = (0.55 if nm in NEAR_POOL else 0.16) if cuts[i] >= PIT_OPEN else 0.0
        pts += [(cuts[i], g), (cuts[i + 1] - 1, g)]
    gl = env(pts, total)
    L = len(gl)
    rng = np.random.default_rng(3)
    air = rng.standard_normal((L + SR, 2)).astype(np.float32)
    a = np.exp(-2 * np.pi * 300 / SR)
    try:
        from scipy.signal import lfilter
        air = lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], air, axis=0), axis=0).astype(np.float32)
    except Exception:
        k = 160; ker = np.ones(k, np.float32) / k
        air = np.stack([np.convolve(np.convolve(air[:, c], ker, "same"), ker, "same") for c in range(2)], 1)
    air = air / (np.abs(air).max() + 1e-9) * 0.05
    fr = np.arange(L) / SR * 30
    mute = np.ones(L, np.float32)
    a0, a1 = SILENCE
    mute[(fr >= a0) & (fr < a1)] = 0.0
    ramp = (fr >= a1) & (fr < a1 + 12)
    mute[ramp] = ((fr[ramp] - a1) / 12).astype(np.float32)
    return (lava[:L] * gl + air[:L]) * mute[:, None]

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    build(ev)
    tot = META["total"]
    bed = beds(sdir, tot)
    tmp = tempfile.mkdtemp(); bp = os.path.join(tmp, "bed.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", bp], input=bed.astype(np.float32).tobytes(), check=True)
    C[:] = [c for c in C if c[2] > 0 and not (SILENCE[0] / 30.0 - 0.6 <= c[0] < SILENCE[1] / 30.0)]
    missing = [c[1] for c in C if not os.path.exists(f"{sdir}/{c[1]}.ogg")]
    if missing:
        print("MISSING", sorted(set(missing))); C[:] = [c for c in C if c[1] not in missing]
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
