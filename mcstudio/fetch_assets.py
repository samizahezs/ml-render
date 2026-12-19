"""Download official Minecraft textures + sounds from Mojang servers at build time.
Assets are NOT committed to the repo (Mojang EULA); fetched fresh in CI.
Usage: python fetch_assets.py [out_dir] [version]"""
import json, sys, os, zipfile, io, urllib.request, concurrent.futures as cf
OUT = sys.argv[1] if len(sys.argv) > 1 else "mc_assets"
def get(u): return urllib.request.urlopen(u, timeout=60).read()
man = json.loads(get("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))
ver = sys.argv[2] if len(sys.argv) > 2 else man["latest"]["release"]
vurl = next(v["url"] for v in man["versions"] if v["id"] == ver)
vj = json.loads(get(vurl))
os.makedirs(OUT, exist_ok=True)
# textures from client jar
jar = zipfile.ZipFile(io.BytesIO(get(vj["downloads"]["client"]["url"])))
n = 0
for name in jar.namelist():
    if name.startswith("assets/minecraft/textures/") and name.endswith(".png") and \
       any(s in name for s in ("/block/", "/entity/", "/item/", "/particle/", "/environment/", "/mob_effect/", "/gui/sprites/hud/")):
        p = os.path.join(OUT, "textures", name.split("textures/", 1)[1])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(jar.read(name)); n += 1
print("textures", n)
# sounds via asset index
idx = json.loads(get(vj["assetIndex"]["url"]))["objects"]
snd = {k: v["hash"] for k, v in idx.items() if k.startswith("minecraft/sounds/") and k.endswith(".ogg")}
WANT = os.environ.get("SOUND_FILTER", "").split(",") if os.environ.get("SOUND_FILTER") else None
if WANT: snd = {k: h for k, h in snd.items() if any(w in k for w in WANT)}
def dl(item):
    k, h = item
    p = os.path.join(OUT, "sounds", k.split("sounds/", 1)[1])
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(get(f"https://resources.download.minecraft.net/{h[:2]}/{h}"))
with cf.ThreadPoolExecutor(16) as ex: list(ex.map(dl, snd.items()))
print("sounds", len(snd), "version", ver)
