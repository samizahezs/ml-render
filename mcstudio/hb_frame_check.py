"""Quick projection + occlusion check for Herobrine Birthday cameras (9:16, sensor height 36 mm).
proj(cam, look, lens, pts) -> screen (x,y) in [-1,1] (x across width, y up) and whether a cake/candle/table box hides it."""
import numpy as np, math
def boxes(lit=(1, 2, 3, 4, 5, 6), bitten=False):
    B = []
    for x in range(1, 7):
        x0 = x - 0.4375 + (0.125 if (x == 1 and bitten) else 0)
        B.append(("cake%d" % x, (x0, -0.4375, 1.0), (x + 0.4375, 0.4375, 1.5)))
        if x in lit:
            B.append(("candle%d" % x, (x - 0.0625, -0.0625, 1.5), (x + 0.0625, 0.0625, 1.94)))
    B.append(("table", (0.5, -0.5, 0.8125), (7.5, 0.5, 1.0)))
    B.append(("lanternT", (6.7, -0.2, 1.0), (7.3, 0.2, 1.56)))
    for x in (2, 3, 4, 5, 6):
        B.append(("back%d" % x, (x - 0.5, -1.5, 0.5), (x + 0.5, -1.0, 1.0)))
    for (x, y) in [(-1, -2), (8, -2), (-1, 2), (8, 2)]:
        B.append(("post", (x - 0.15, y - 0.15, 0), (x + 0.15, y + 0.15, 2.6)))
    return B
def hit(o, d, b, tmax):
    lo, hi = np.array(b[1]), np.array(b[2])
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (lo - o) / d; t2 = (hi - o) / d
    tn = np.nanmax(np.minimum(t1, t2)); tf = np.nanmin(np.maximum(t1, t2))
    return tn < tf and tf > 0.02 and tn < tmax - 0.05
def proj(cam, look, lens, pts, **kw):
    c = np.array(cam, float); f = np.array(look, float) - c; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    tv = 18 / lens; th = tv * 9 / 16
    B = boxes(**kw)
    out = {}
    for name, p in pts.items():
        d = np.array(p, float) - c; L = np.linalg.norm(d)
        z = d @ f
        x = (d @ r) / z / th; y = (d @ u) / z / tv
        occ = [b[0] for b in B if hit(c, d / L, b, L)]
        out[name] = (round(x, 2), round(y, 2), round(L, 2), occ)
    return out
def show(label, cam, look, lens, pts, **kw):
    print("==", label, "cam", cam, "look", look, "lens", lens, "H@look=%.2f" % (36 * np.linalg.norm(np.array(look) - np.array(cam)) / lens))
    for k, v in proj(cam, look, lens, pts, **kw).items():
        ok = abs(v[0]) <= 0.92 and abs(v[1]) <= 0.92
        print(f"   {k:10s} x={v[0]:+.2f} y={v[1]:+.2f} d={v[2]:.2f} {'IN ' if ok else 'OUT'} {'HIDDEN by ' + ','.join(v[3]) if v[3] else ''}")
