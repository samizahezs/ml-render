"""Mix a sound-cue list into a WAV with ffmpeg and normalize to -14 LUFS.
Usage: python mix_audio.py cues.json sounds_dir duration_sec out.wav
cues.json: [[time_sec, "mob/warden/roar_1", volume], ...]"""
import json, sys, subprocess
cues, sdir, dur, out = json.load(open(sys.argv[1])), sys.argv[2], float(sys.argv[3]), sys.argv[4]
args, filt = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"], []
for i, (t, name, vol) in enumerate(cues, start=1):
    args += ["-i", f"{sdir}/{name}.ogg"]
    ms = int(t * 1000)
    filt.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
mix = "[0:a]" + "".join(f"[a{i}]" for i in range(1, len(cues) + 1))
filt.append(f"{mix}amix=inputs={len(cues) + 1}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-t", str(dur), out]
subprocess.run(args, check=True)
print("mixed", len(cues), "cues ->", out)
