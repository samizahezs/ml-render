"""SFX cue sheet for blamed.py («They Blamed Herobrine», 56.0 s): Minecraft game sounds only, every cue placed from the scene's
EVENTS_JSON so sound always matches the keyed frames. No music. Beds: low night air (soft wind on the hill), fire crackle
(fire/fire.ogg) while the wall burns (level by shot, muffled indoors), flowing water while the sheet runs, a beacon hum
while the fist is charged, morning air at dawn.
Usage: python blamed_audio.py events.json sounds_dir out.wav"""
import json, sys, subprocess, random, os, tempfile
import numpy as np
random.seed(30)
SR = 48000
C = []
META = {}
def s(f, name, vol=1.0, pitch=1.0, dur=None, fade_in=0.0, fade_out=0.3):
    if 0 <= f < META["total"] and vol > 0:
        C.append((f / 30.0, name, vol, pitch, dur, fade_in, fade_out))
def shot_of(f):
    cuts, names = META["cuts"], META["names"]
    for i in range(len(names)):
        if cuts[i] <= f < cuts[i + 1]:
            return names[i]
    return names[-1]
def S(n):
    return META["cuts"][META["names"].index(n)]
def E(n):
    i = META["names"].index(n); return META["cuts"][i + 1] - 1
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
HILL = {"hill", "h_alarm", "h_run"}
INSIDE_B = {"chest", "st_flinch", "caught", "punch", "return"}
FAR = {"geo", "wake", "flee", "h_run", "dawn"}

def build(events):
    n = {}
    def nxt(k, m):
        n[k] = n.get(k, 0) % m + 1
        return n[k]
    ev_f = {}
    for f, kind, info in events:
        ev_f.setdefault(kind, []).append(f)
    for f, kind, info in events:
        sh = shot_of(f)
        far = sh in FAR
        info = info or {}
        if kind == "step":
            rig = info.get("rig", "")
            if rig == "Herobrine":
                grass = sh in HILL
                s(f, f"step/{'grass' if grass else 'gravel'}{nxt('hg', 4)}", 0.1 if far else 0.26, 0.95)
            elif rig == "Golem":
                s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.2 if far else 0.5)
            elif rig == "Steve":
                s(f, f"step/gravel{nxt('sg', 4)}", 0.08 if far else (0.12 if sh in INSIDE_B else 0.2), 1.0)
            else:
                s(f, f"step/gravel{nxt('vg', 4)}", 0.06 if far else 0.12, 1.1)
        elif kind == "baby_step":
            s(f, f"step/gravel{nxt('bg', 4)}", 0.05 if far else 0.1, 1.5)
        elif kind == "flint_use":
            s(f, "fire/ignite", 0.95)
        elif kind == "fire_start":
            s(f, "fire/fire", 0.35, 1.0, dur=0.8, fade_in=0.05)
        elif kind == "chest_open":
            s(f, "block/chest/open", 0.7)
        elif kind == "chest_close":
            s(f, f"block/chest/close{nxt('cc', 3)}", 0.7)
        elif kind == "pickup":
            s(f, "random/pop", 0.4, random.uniform(1.0, 1.25))
        elif kind == "bucket_fill":
            s(f, f"item/bucket/fill{nxt('bf', 3)}", 0.85)
        elif kind == "bucket_empty":
            s(f, f"item/bucket/empty{nxt('be', 2)}", 0.9)
        elif kind == "water_flow":
            s(f, "liquid/splash", 0.25, 1.2)
        elif kind == "fizz":
            s(f, "random/fizz", 0.65 if sh == "hiss" else 0.45, random.uniform(0.9, 1.1))
        elif kind == "item_land":
            s(f, f"dig/gravel{nxt('dg', 4)}", 0.16, 1.5)
        elif kind in ("golem_step_far",):
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.16, 0.95)
        elif kind == "golem_step":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 0.6)
        elif kind == "golem_step_heavy":
            s(f, f"mob/irongolem/walk{nxt('gw', 4)}", 1.0, 0.85); s(f, "damage/fallsmall", 0.3, 0.6)
        elif kind == "golem_attack":
            s(f, "mob/irongolem/throw", 1.0); s(f, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.6, 0.85)
        elif kind == "player_hurt":
            s(f, f"damage/hit{nxt('ph', 3)}", 0.85)
        elif kind == "player_hurt_s":
            s(f, f"damage/hit{nxt('ph', 3)}", 0.85, 1.08)
        elif kind == "big_fall":
            s(f, "damage/fallbig", 0.95); s(f, f"step/gravel{nxt('lg', 4)}", 0.5, 0.75)
        elif kind == "muffled_fall":
            s(f, "damage/fallbig", 0.22, 0.8)
        elif kind == "land":
            if info.get("rig") == "Baby":
                continue
            if info.get("rig") in ("Herobrine", "Steve"):
                continue                        # the landing shots carry their own big_fall cue
            s(f, "damage/fallsmall", 0.4)
        elif kind == "land_small":
            s(f, "damage/fallsmall", 0.45, 1.35)
        elif kind == "land_hard":
            s(f, "damage/fallbig", 0.6, 0.95); s(f, f"step/gravel{nxt('lg', 4)}", 0.35, 0.8)
        elif kind == "villager_no":
            rig = info.get("rig", "")
            s(f, f"mob/villager/no{nxt('vn', 3)}", 0.75 if rig == "Baby" else 0.35, 1.5 if rig == "Baby" else 1.0)
        elif kind == "villager_yes":
            s(f, f"mob/villager/yes{nxt('vy', 3)}", 0.7, 1.5)
        elif kind == "villager_sleep":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.12, 0.8)
        elif kind == "villager_ambient":
            s(f, f"mob/villager/idle{nxt('vi', 3)}", 0.3)
        elif kind == "punch":
            s(f, f"entity/player/attack/strong{nxt('st', 6)}", 0.85); s(f, f"entity/player/attack/knockback{nxt('kb', 4)}", 0.5)
        elif kind == "baby_hurt":
            s(f, f"mob/villager/hit{nxt('vh', 4)}", 0.8, 1.5)
        elif kind == "eye_flare":
            s(f, "block/beacon/power1", 0.35, 1.2)
        elif kind == "beacon_build":
            s(f, "block/beacon/activate", 0.8, 0.9)
        elif kind == "beacon_off":
            s(f, "block/beacon/deactivate", 0.75, 1.0)
        elif kind == "door_open":
            nm = info.get("name", "")
            s(f, f"block/wooden_door/open{nxt('do', 2)}", 0.25 if nm in ("D", "C") and sh == "wake" else 0.45)
        elif kind == "door_close":
            s(f, f"block/wooden_door/close{nxt('dc', 3)}", 0.4)
        elif kind == "wood_place":
            s(f, f"dig/wood{nxt('dw', 4)}", 0.9)
    return n

def beds(sdir, total):
    T = total / 30.0
    names, cuts = META["names"], META["cuts"]
    L = int(total / 30 * SR)
    fire = loop_bed([f"{sdir}/fire/fire.ogg"], T, xf=0.4, seed=4)
    water = loop_bed([f"{sdir}/liquid/water.ogg"], T, xf=0.5, seed=5)
    hum = loop_bed([f"{sdir}/block/beacon/ambient.ogg"], T, xf=0.4, seed=6)
    ign = META["fire_on"]; out_ = META["fire_out"]; wat = META["water"]; chg = META["charge"]
    FG = {"hook": 0.55, "smirk": 0.7, "geo": 0.4, "baby_win": 0.3, "chest": 0.12, "hill": 0.0, "h_alarm": 0.07, "h_run": 0.12,
          "idea": 0.4, "water": 0.75, "hiss": 0.6}
    fp, wp, hp, ap = [], [], [], []
    for i, nm in enumerate(names):
        a, b = cuts[i], cuts[i + 1] - 1
        g = FG.get(nm, 0.0)
        fp += [(a, g), (b, g)]
        gw = {"water": 0.25, "hiss": 0.4, "toss": 0.22, "insert": 0.3, "patrol": 0.1, "scoop": 0.3}.get(nm, 0.0)
        wp += [(a, gw), (b, gw)]
        ga = 0.5 if nm in HILL else (0.3 if nm in INSIDE_B else (0.45 if a < S("dawn") else 0.35))
        if nm in ("restraint", "climax"):
            ga = 0.22
        ap += [(a, ga), (b, ga)]
    # fire: silent before the strike, fades as each row goes out (last out at fire_out)
    fp = [(f, v) for f, v in fp if f < ign or f > ign] + [(ign - 1, 0.0), (ign, 0.25), (ign + 8, 0.55)]
    fp = [(f, v) for f, v in fp if f <= out_] + [(out_, 0.15), (out_ + 6, 0.0), (total, 0.0)]
    wp = [(f, v if wat[0] <= f <= wat[1] else 0.0) for f, v in wp] + [(wat[0] - 1, 0.0), (wat[1] + 1, 0.0)]
    hp = [(0, 0.0), (chg[0] - 1, 0.0), (chg[0] + 6, 0.32), (chg[1] - 8, 0.32), (chg[1], 0.0), (total, 0.0)]
    rng = np.random.default_rng(3)
    air = rng.standard_normal((L + SR, 2)).astype(np.float32)
    a = np.exp(-2 * np.pi * 220 / SR)
    try:
        from scipy.signal import lfilter
        air = lfilter([1 - a], [1, -a], lfilter([1 - a], [1, -a], air, axis=0), axis=0).astype(np.float32)
    except Exception:
        k = 200; ker = np.ones(k, np.float32) / k
        air = np.stack([np.convolve(np.convolve(air[:, c], ker, "same"), ker, "same") for c in range(2)], 1)
    air = air / (np.abs(air).max() + 1e-9) * 0.06
    return fire[:L] * env(fp, total)[:L] + water[:L] * env(wp, total)[:L] * 0.8 + hum[:L] * env(hp, total)[:L] + air[:L] * env(ap, total)[:L]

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
