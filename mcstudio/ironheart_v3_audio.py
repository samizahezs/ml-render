"""SFX cue sheet for ironheart_v3.py (story v3, 57.3 s): Minecraft game sounds only, every cue placed from the scene's EVENTS_JSON, so sound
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
NIGHT = {"window", "door_out", "night_wide", "baby_cu", "hill_snap", "golem_in", "g_attack", "slope_run", "more_z", "crack1", "crack2", "fence",
         "collapse", "impact", "skid", "build", "g_flinch", "cutoff", "sneak", "repair1", "misread", "arm_horror", "topdown", "repair3", "door_ots",
         "arm_wonder", "rise", "climax", "cost", "both_ends", "b2b", "g_burst", "h_burst"}
FAR = {"night_wide", "hill_walk", "misread", "arm_horror", "dawn", "both_ends", "more_z"}
GOLEM_HIT_SHOTS = {"crack1", "crack2", "collapse"}
HERO_HIT_SHOTS = {"repair1", "misread", "topdown", "repair3", "door_ots"}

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
            v = 0.08 if sh in ("night_wide", "hill_walk", "both_ends", "more_z") else 0.28
            if rig == "Herobrine":
                grass = sh in ("hill_walk", "hill_snap", "slope_run", "fence")
                s(f, f"step/{'grass' if grass else 'gravel'}{nxt('hg', 4)}", v * (1.3 if sh in ("slope_run", "skid") else 1.0), 0.95)
            elif rig == "Golem":
                s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.12 if far else (0.6 if sh == "golem_in" else 0.45))
            elif rig.startswith("Zombie") or rig == "BabyZombie":
                s(f, f"mob/zombie/step{nxt('zst', 5)}", 0.05 if far else 0.13, 1.25 if rig == "BabyZombie" else 0.95)
            else:
                s(f, f"step/gravel{nxt('vg', 4)}", 0.06 if far else 0.14, 1.1)
        elif kind == "baby_steps":
            for k in range(0, 10, 4):
                s(f + k, f"step/gravel{nxt('bg', 4)}", 0.07 if far else 0.12, 1.45)
        elif kind == "land":
            rig = info.get("rig", "")
            if rig.startswith("Zombie") or rig == "BabyZombie":
                s(f, "damage/fallsmall", 0.12 if far else 0.4, 0.85)
            else:
                s(f, f"step/gravel{nxt('lg', 4)}", 0.4, 0.8)
        elif kind == "land_thud":
            s(f, "damage/fallsmall", 0.6, 0.85); s(f, f"step/grass{nxt('hg2', 4)}", 0.5, 0.8)
        elif kind == "door_close":
            s(f, f"block/wooden_door/close{nxt('dc', 3)}", 0.95 if sh == "poppy_slam" else (0.6 if sh == "flee" else 0.35))
        elif kind in ("door_open", "door_open_slow"):
            s(f, f"block/wooden_door/open{nxt('do', 2)}", 0.3 if kind == "door_open_slow" else 0.5, 0.85 if kind == "door_open_slow" else 1.0)
        elif kind == "zombie_say":
            if sh in ("night_wide", "golem_in", "more_z", "both_ends", "b2b", "rise", "climax"):
                s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.22 if far else 0.32, random.uniform(0.85, 1.05))
        elif kind == "baby_zombie":
            s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.55, 1.55)
        elif kind == "baby_no":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.75, 1.55)
        elif kind == "zombie_hit":
            if sh in GOLEM_HIT_SHOTS or sh in ("g_attack", "g_burst"):
                s(f, f"mob/zombie/metal{nxt('zm', 3)}", 0.55)
            elif sh in HERO_HIT_SHOTS:
                s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.25, 0.9)
        elif kind == "player_hurt":
            s(f, f"damage/hit{nxt('ph', 3)}", 0.8 if sh != "misread" else 0.3)
        elif kind == "golem_attack":
            s(f, "mob/irongolem/throw", 0.95); s(f, f"entity/player/attack/strong{nxt('st', 6)}", 0.45, 0.8)
        elif kind == "zombie_hurt":
            s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.45, 1.3 if info.get("rig") == "BabyZombie" else 1.0)
        elif kind == "crack":
            if info["to"] > info["from"]:
                s(f, f"mob/irongolem/hit{nxt('gh', 4)}", 0.9); s(f, f"mob/irongolem/damage{nxt('gd', 2)}", 0.85)
        elif kind == "golem_slam":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.9, 0.8); s(f, "damage/fallsmall", 0.5, 0.6)
        elif kind == "golem_land":
            s(f, "random/anvil_land", 0.55, 0.55); s(f, "damage/fallbig", 0.75, 0.7)
        elif kind == "anvil_thud":
            s(f, "dig/gravel1", 0.6, 0.8); s(f + 1, "dig/stone2", 0.35, 0.7)
        elif kind == "golem_groan":
            s(f, f"mob/irongolem/hit{nxt('gh', 4)}", 0.35, 0.8)
        elif kind == "zombie_windup":
            s(f, f"mob/zombie/say{nxt('zs', 3)}", 0.55, 0.9)
        elif kind == "eye_snap":
            s(f, f"entity/player/attack/sweep{nxt('sw', 7)}", 0.5, 0.7)
        elif kind == "eye_flare":
            s(f, "block/beacon/power1", 0.6, 0.9)
        elif kind == "beacon_build":
            s(f, "block/beacon/activate", 0.8 if sh != "climax" else 0.9, 0.85)
        elif kind == "beacon_cut":
            s(f, "block/beacon/deactivate", 0.8, 1.1)
        elif kind == "beacon_off":
            s(f, "block/beacon/deactivate", 0.65, 0.8)
        elif kind == "golem_damage_quiet":
            s(f, f"mob/irongolem/damage{nxt('gd', 2)}", 0.45, 1.1); s(f, "random/anvil_break", 0.1, 1.6)
        elif kind == "blast":
            s(f, f"random/explode{nxt('ex', 4)}", 0.7, 0.75, dur=1.4)
            for k in range(6):
                s(f + 2 + k, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.55)
        elif kind == "repair_n":
            s(f, "mob/irongolem/repair", 1.0 if sh != "misread" else 0.35, [1.0, 0.95, 1.10][info["n"]])
        elif kind == "sneak":
            s(f, f"step/gravel{nxt('sn', 4)}", 0.12, 0.8)
        elif kind == "poof":
            s(f, "random/fizz", 0.45, 1.2)
        elif kind == "burn":
            s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.45, 1.05)
        elif kind == "zombie_death":
            s(f, "mob/zombie/death", 0.32, 1.35 if info.get("rig") == "BabyZombie" else random.uniform(0.95, 1.1))
        elif kind == "pickup":
            s(f, "random/pop", 0.5, 1.1)
        elif kind == "ingots_rustle":
            s(f, "random/pop", 0.16, 0.75)
        elif kind == "villager_trade":
            s(f, f"mob/villager/haggle{nxt('vh', 3)}", 0.75)
        elif kind == "villager_no_pre":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.7)
        elif kind == "villager_no":
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.6 if sh == "flee" else 0.8, random.uniform(0.95, 1.08))
        elif kind == "villager_yes":
            s(f, f"mob/villager/yes{nxt('vy', 3)}", 0.8)
        elif kind == "villager_ambient":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.3 if sh == "arm_wonder" else 0.45)
        elif kind == "villager_sleep":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.25, 1.4)
        elif kind == "knockback":
            s(f, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.9); s(f, f"mob/zombie/hurt{nxt('zh', 2)}", 0.5)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.6)
        elif kind == "golem_step_soft":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.3)
    s(S("night_wide") + 20, f"mob/zombie/say{nxt('zs', 3)}", 0.25, 0.9)
    s(S("more_z") + 6, f"mob/zombie/say{nxt('zs', 3)}", 0.3, 0.95); s(S("more_z") + 16, f"mob/zombie/say{nxt('zs', 3)}", 0.3, 1.05)
    s(S("both_ends") + 6, f"mob/zombie/say{nxt('zs', 3)}", 0.3, 0.9); s(S("both_ends") + 16, f"mob/zombie/say{nxt('zs', 3)}", 0.3, 1.0)
    s(S("b2b") + 10, f"mob/zombie/say{nxt('zs', 3)}", 0.35, 1.0)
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
        g_f = {"offer": 0.5, "poppy_slam": 0.3, "fear": 0.25, "eyes_pov": 0.25, "hook": 0.08, "sad": 0.15, "flee": 0.1, "two_alone": 0.12}.get(nm, 0.0)
        g_fire = {"burn": 0.45, "reunite": 0.1}.get(nm, 0.0)
        g_air = 0.55 if nm in NIGHT else 0.4
        if nm in ("impact", "cutoff", "arm_wonder"):
            g_air = 0.18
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
