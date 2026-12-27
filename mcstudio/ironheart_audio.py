"""SFX cue sheet for ironheart.py (49.7 s): Minecraft game sounds only, every cue placed from the scene's EVENTS_JSON, so sound
always matches the keyed frames. No music. Continuous beds: soft air (day) / low night air, blast-furnace crackle in act 1,
fire crackle while the zombies burn. The held-breath beat (shot 'windows') keeps only a faint villager ambient.
Usage: python ironheart_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random, os, tempfile
import numpy as np
random.seed(7)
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
def S(n):
    return META["cuts"][META["names"].index(n)]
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
NIGHT = {"night_wide", "door_bang", "win_fear", "g_toss", "crack1", "crack2", "hill_decide", "crack3", "ring", "golem_cu", "bolt", "rise",
         "blast", "hold_up", "repair1", "win_wonder", "repair2", "repair3", "windows", "stand_up", "g_throw", "h_push"}
FAR = {"night_wide", "win_fear", "hill_decide", "win_wonder", "windows", "dawn", "hill_walk"}

def build(events):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    for f, kind, info in events:
        sh = shot_of(f)
        far = sh in FAR
        info = info or {}
        if kind == "step":
            rig = info.get("rig", "")
            if sh in ("night_wide", "hill_walk"):
                v = 0.08
            else:
                v = 0.3
            if rig == "Herobrine":
                s(f, f"step/{'grass' if sh in ('hill_walk',) else 'gravel'}{nxt('hg', 4)}", v, 0.95)
            elif rig == "Golem":
                s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.12 if far else 0.45)
            elif rig.startswith("Zombie"):
                s(f, f"step/gravel{nxt('zg', 4)}", 0.08 if far else 0.18, 0.85)
            else:
                s(f, f"step/gravel{nxt('vg', 4)}", 0.08 if far else 0.16, 1.1)
        elif kind == "land":
            rig = info.get("rig", "")
            s(f, f"step/gravel{nxt('lg', 4)}", 0.35, 0.8)
            if rig.startswith("Zombie") and sh == "blast":
                s(f, "damage/fallsmall", 0.3, 0.9)
        elif kind == "door_close":
            s(f, f"block/wooden_door/close{nxt('dc', 3)}", 0.95 if sh == "slam" else (0.6 if sh == "flee" else 0.4))
        elif kind == "door_open":
            s(f, f"block/wooden_door/open{nxt('do', 2)}", 0.55)
        elif kind == "door_bang":
            s(f, f"mob/zombie/wood{nxt('zw', 4)}", 0.8)
        elif kind == "door_bang_muffled":
            s(f, f"mob/zombie/wood{nxt('zw', 4)}", 0.3, 0.9)
        elif kind == "door_crack":
            pass
        elif kind == "zombie_say":
            if sh in ("night_wide",):
                s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.35, random.uniform(0.85, 1.05))
            elif sh in ("crack1", "crack2", "crack3", "ring", "stand_up"):
                s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.4, random.uniform(0.9, 1.05))
        elif kind == "zombie_hit":
            if sh in ("door_bang", "win_fear", "g_toss", "crack1", "crack2", "crack3", "ring"):
                pass
        elif kind == "golem_attack":
            s(f, "mob/irongolem/throw", 0.9); s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.6)
        elif kind == "crack":
            if info["to"] > info["from"]:
                s(f, f"mob/irongolem/hit{nxt('gh', 4)}", 0.9); s(f, f"mob/irongolem/damage{nxt('gd', 2)}", 0.85)
        elif kind == "golem_hurt":
            pass
        elif kind == "golem_hurt_far":
            s(f, f"mob/irongolem/hit{nxt('gh', 4)}", 0.18, 0.95)
        elif kind == "kneel_thud":
            s(f, "random/anvil_land", 0.45, 0.6); s(f, "damage/fallbig", 0.5, 0.8)
        elif kind == "zombie_windup":
            s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.55, 0.9)
        elif kind == "thunder":
            s(f, f"ambient/weather/thunder{nxt('th', 3)}", 1.0, 1.0); s(f, f"random/explode{nxt('ex', 4)}", 0.55, 0.7)
        elif kind == "thunder_far":
            s(f, f"ambient/weather/thunder{nxt('th', 3)}", 0.22, 0.85)
        elif kind == "eye_flare":
            s(f, "block/beacon/activate", 0.55 if sh == "hill_decide" else 0.8, 0.8)
        elif kind == "blast":
            s(f, f"random/explode{nxt('ex', 4)}", 0.55, 0.8, dur=1.2)
            for k in range(5):
                s(f + 2 + k, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.6)
        elif kind == "repair_n":
            s(f, "mob/irongolem/repair", 1.0, [1.0, 1.05, 1.10][info["n"]])
        elif kind == "repair":
            pass
        elif kind == "repair_tail":
            s(f, "mob/irongolem/repair", 0.22, 1.0, dur=0.6)
        elif kind == "poof":
            s(f, "random/fizz", 0.45, 1.2)
        elif kind == "burn":
            s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.45, 1.05)
        elif kind == "zombie_hurt":
            pass
        elif kind == "zombie_death":
            s(f, "mob/zombie/death", 0.35, random.uniform(0.95, 1.1))
        elif kind == "pickup":
            s(f, "random/pop", 0.5, 1.1)
        elif kind == "ingots_rustle":
            s(f, "random/pop", 0.18, 0.75)
        elif kind == "villager_trade":
            s(f, f"mob/villager/haggle{nxt('vh', 3)}", 0.75)
        elif kind == "villager_no_pre":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.7)
        elif kind == "villager_no":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.6 if sh == "flee" else 0.8, random.uniform(0.95, 1.08))
        elif kind == "villager_yes":
            s(f, f"mob/villager/yes{nxt('vy', 3)}", 0.8)
        elif kind == "villager_ambient":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.3 if sh == "windows" else 0.45)
        elif kind == "furnace":
            pass
        elif kind == "knockback":
            s(f, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.9); s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.5)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.6)
        elif kind == "dawn_swell":
            pass
        elif kind == "zombie_say_far":
            s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.2, 0.9)
    # extra cues that are not tied to a single keyed event
    s(S("night_wide") + 30, f"mob/zombie/say{nxt('zs', 3)}", 0.3, 0.9)
    s(S("ring") + 4, f"mob/zombie/say{nxt('zs', 3)}", 0.45, 0.95)
    s(S("ring") + 20, f"mob/zombie/say{nxt('zs', 3)}", 0.4, 1.05)
    s(S("hook") + 20, "random/pop", 0.12, 0.7)
    return n

def beds(sdir, total):
    T = total / 30.0
    names, cuts = META["names"], META["cuts"]
    L = int(total / 30 * SR)
    furn = loop_bed([f"{sdir}/block/blastfurnace/blastfurnace{i}.ogg" for i in range(1, 6)], T, xf=0.3, seed=3)
    fire = loop_bed([f"{sdir}/fire/fire.ogg"], T, xf=0.4, seed=4)
    fp, fi, ap = [], [], []
    for i, nm in enumerate(names):
        a, b = cuts[i], cuts[i + 1] - 1
        g_f = {"offer": 0.5, "slam": 0.35, "fear": 0.25, "eyes_pov": 0.25, "hook": 0.08, "alone": 0.18, "flee": 0.1}.get(nm, 0.0)
        g_fire = {"burn": 0.45, "side": 0.12}.get(nm, 0.0)
        g_air = 0.55 if nm in NIGHT else (0.0 if nm == "windows" else 0.4)
        if nm == "windows":
            g_air = 0.15
        fp += [(a, g_f), (b, g_f)]; fi += [(a, g_fire), (b, g_fire)]; ap += [(a, g_air), (b, g_air)]
    rng = np.random.default_rng(3)
    air = rng.standard_normal((L + SR, 2)).astype(np.float32)
    a = np.exp(-2 * np.pi * 260 / SR)
    try:
        from scipy.signal import lfilter
        air = lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], air, axis=0), axis=0).astype(np.float32)
    except Exception:
        k = 180; ker = np.ones(k, np.float32) / k
        air = np.stack([np.convolve(np.convolve(air[:, c], ker, "same"), ker, "same") for c in range(2)], 1)
    air = air / (np.abs(air).max() + 1e-9) * 0.06
    return furn[:L] * env(fp, total)[:L] + fire[:L] * env(fi, total)[:L] + air[:L] * env(ap, total)[:L]

if __name__ == "__main__":
    ev, sdir, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    META.update(next(e[2] for e in ev if e[1] == "meta"))
    build(ev)
    tot = META["total"]
    bed = beds(sdir, tot)
    tmp = tempfile.mkdtemp(); bp = os.path.join(tmp, "bed.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", bp], input=bed.astype(np.float32).tobytes(), check=True)
    C[:] = [c for c in C if c[2] > 0]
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
    print("mixed", len(C), "cues + beds ->", out)
