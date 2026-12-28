# video.py <folder> <out.mp4> <first> <last> <step> [seconds of black glitch at the end: 0|1]: the clean light of every picture through the drone's camera, all processors at once
import sys, os, json, math, tempfile, numpy as np, subprocess
from multiprocessing import Pool
from scipy import ndimage as nd
from PIL import Image

W, H = 1080, 1350
R_ = "work/film/"
G = lambda x, s: nd.gaussian_filter(x, (s, s, 0) if x.ndim == 3 else s, mode="nearest", truncate=3.0)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = (xx - W / 2) / (H / 2), (yy - H / 2) / (H / 2)
R2 = U * U + V * V
PJ = json.load(open("work/path.json"))
FPS = PJ["fps"]
REST, HIT = PJ["rest"], PJ["hit"]


def drops(f):
    """water on the glass: it lands, creeps outwards in the wind, and is blown off. in the gravel it only gathers. (x, y, radius, strength, angle, seed)"""
    o = []
    g = np.random.default_rng(31)
    for i in range(190):
        a, life, x, y, r, sd = (
            (g.uniform(-60, 1350) if i < 130 else REST + 260 * g.random() ** 1.5),
            g.uniform(26, 120),
            g.uniform(-0.1, 1.1) * W,
            g.uniform(-0.1, 1.1) * H,
            float(g.choice([g.uniform(12, 26), g.uniform(26, 52), g.uniform(52, 104)], p=[0.5, 0.36, 0.14])),
            int(g.integers(0, 1e6)),
        )
        if a + life > HIT:
            a, life = (a, life) if a > REST else (a, 0)
        if a > REST:
            life = 9999
        u = (f - a) / life if life > 0 else -1
        if not 0 <= u < 1:
            continue
        dx, dy = x - W / 2, y - H / 2
        n = math.hypot(dx, dy) + 1
        s = ((f - a) / 30) ** 1.6 * 46 * (0.02 if a > REST else 1)
        fy = ((f - a) / 30) * 5 if a > REST else 0
        k = min(1, (f - a) / 2) * (1 if a > REST else min(1, (1 - u) / 0.15))
        o.append(
            (
                x + dx / n * s,
                y + dy / n * s + fy,
                r * (0.8 + 0.2 * k),
                k * (0.45 + 0.4 * ((sd % 97) / 97)),
                math.atan2(dy, dx),
                sd,
            )
        )
    return o


def samp(a, x, y):
    return np.stack([nd.map_coordinates(a[..., c], [y, x], order=1, mode="nearest") for c in range(3)], -1)


def clean(x, r, e):
    l = np.log1p(np.maximum(x, 0) * 24) @ np.array([0.3, 0.59, 0.11], np.float32)
    B = lambda q: nd.uniform_filter(q, r)
    ml = B(l)
    vl = B(l * l) - ml * ml
    o = []
    for c in range(3):
        p = np.log1p(np.maximum(x[..., c], 0) * 24)
        mp = B(p)
        A = (B(l * p) - ml * mp) / (vl + e)
        o.append(np.expm1(B(A) * l + B(mp - A * ml)) / 24)
    return np.stack(o, -1)


def one(q):
    path, f, exp, gl, out = q
    a = np.load(path).astype(np.float32)
    rg = np.random.default_rng(f)
    k = 1 + 0.10 * R2 - 0.166
    sy, sx = a.shape[0] / H, a.shape[1] / W
    ch = []
    for c, m in enumerate((1.0009, 1.0, 0.9991)):
        ch.append(
            nd.map_coordinates(
                a[..., c],
                [(H / 2 + V * k * m * H / 2 + 0.5) * sy - 0.5, (W / 2 + U * k * m * H / 2 + 0.5) * sx - 0.5],
                order=1 if a.shape[0] >= H else 3,
                mode="nearest",
                prefilter=a.shape[0] < H,
            )
        )
    a = np.maximum(np.stack(ch, -1), 0) * exp
    hi = np.minimum(np.maximum(a - 1.1, 0), 26)
    s2 = hi[::4, ::4]
    up = lambda z: np.stack([nd.zoom(z[..., c], (H / z.shape[0], W / z.shape[1]), order=1) for c in range(3)], -1)
    gw = 0.055 * G(hi, 4) + up(0.040 * G(s2, 4.5) + 0.034 * G(s2, 15) + 0.026 * G(s2, 42))
    a = np.minimum(a, 40) * 0.97 + gw * np.array([1, 0.97, 0.92], np.float32)
    D = drops(f)
    if D:
        c0 = np.minimum(a, 9)
        b1 = up(G(c0[::3, ::3], 3))
        b2 = up(G(c0[::4, ::4], 6.5))
        for cx, cy, R, st, an, sd in D:
            g = np.random.default_rng(sd)
            x0, x1, y0, y1 = (
                int(max(0, cx - R * 2.2)),
                int(min(W, cx + R * 2.2)),
                int(max(0, cy - R * 2.2)),
                int(min(H, cy + R * 2.2)),
            )
            if x1 - x0 < 4 or y1 - y0 < 4:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1) - cx, np.arange(y0, y1) - cy)
            Xa, Ya = X * math.cos(an) + Y * math.sin(an), -X * math.sin(an) + Y * math.cos(an)
            th = np.arctan2(Ya, Xa)
            rr = np.sqrt((Xa * g.uniform(0.72, 1.0)) ** 2 + Ya**2) / (
                R
                * (
                    1
                    + 0.09 * np.sin(2 * th + g.uniform(0, 6))
                    + 0.06 * np.sin(3 * th + g.uniform(0, 6))
                    + 0.03 * np.sin(5 * th + g.uniform(0, 6))
                )
            )
            m = np.clip((1.12 - rr) / 0.42, 0, 1)
            m = m * m * (3 - 2 * m)
            mg = 1.95 * np.clip(rr, 0, 1.2)
            d = 0.55 * samp(b1 if R < 48 else b2, cx - X * mg, cy - Y * mg) + 0.45 * b2[y0:y1, x0:x1]
            d *= (1.06 + 0.30 * np.clip((rr - 0.55) * (-Y / R), -0.4, 0.6))[..., None]
            m = (m * st)[..., None]
            a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + d * m
    a *= (1 - 0.30 * np.clip(R2 / 1.64, 0, 1) ** 1.4)[..., None]
    g_ = 0.0075
    s = np.sqrt(np.maximum(a, 0) * g_ * 0.30 + (g_ * 0.42) ** 2)
    a = a + s * (
        rg.standard_normal(a.shape).astype(np.float32) * 0.55 + rg.standard_normal((H, W, 1)).astype(np.float32) * 0.75
    )
    l0 = np.log1p(np.maximum(a, 0) @ np.array([0.3, 0.59, 0.11], np.float32) * 24)
    m1 = nd.uniform_filter(l0, 33)
    v1 = nd.uniform_filter(l0 * l0, 33) - m1 * m1
    fl = np.clip(1 - nd.uniform_filter(v1, 25) / 0.020, 0, 1)[..., None]
    a = 0.40 * a + 0.60 * clean(a, 7, 0.010)
    a = a * (1 - 0.72 * fl) + clean(a, 31, 0.012) * 0.72 * fl
    x = np.maximum(a, 0)
    t = np.clip(x * (2.65 * x + 0.025) / (x * (2.30 * x + 0.74) + 0.155), 0, 1) ** (1 / 2.2)
    lu = t @ np.array([0.3, 0.59, 0.11], np.float32)
    t = lu[..., None] + (t - lu[..., None]) * 1.13
    t = t * np.array([0.985, 1.0, 1.012], np.float32) + np.array([0.004, 0.008, 0.011], np.float32)
    t = t + 0.55 * (t - G(t, 1.6)) + 0.08 * (t - G(t, 8))
    if gl > 0:  # the link dies: blocks stay behind, lines tear, then nothing
        q = np.random.default_rng(9000 + f)
        B = 45
        for _ in range(int(90 * gl)):
            bx, by = int(q.integers(0, W // B)) * B, int(q.integers(0, H // B)) * B
            w = int(q.integers(1, 7)) * B
            sx_, sy_ = int(q.integers(-4, 5)) * B, int(q.integers(-1, 2)) * B
            src = np.roll(t, (sy_, sx_), (0, 1))[by : by + B, bx : bx + w]
            t[by : by + B, bx : bx + w] = src if q.random() < 0.7 else src.mean((0, 1)) * q.uniform(0.4, 1.1)
        for _ in range(int(14 * gl)):
            y = int(q.integers(0, H - 60))
            h = int(q.integers(4, 60))
            t[y : y + h] = np.roll(t[y : y + h], int(q.integers(-260, 260)), 1)
        if gl > 0.8 and q.random() < 0.55:
            t = t * 0.10 + q.random((H // 6, W // 6)).repeat(6, 0).repeat(6, 1)[:H, :W, None] * 0.16
    Image.fromarray((np.clip(t, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out + ".tmp", "PNG", compress_level=1)
    os.replace(out + ".tmp", out)
    return f


if __name__ == "__main__":
    fo, out, a, b, st = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    F = [f for f in range(a, b + 1, st) if os.path.exists(f"{R_}{fo}/f{f:04d}.npy")]
    KEEP = "TAG" in os.environ
    T = os.path.join(tempfile.gettempdir(), f"png_{fo}") + os.environ.get("TAG", "")
    os.makedirs(T, exist_ok=True)
    [os.remove(f"{T}/{x}") for x in os.listdir(T) if not KEEP]
    L = []  # the camera's own exposure: it follows the light, a little late
    for f in F:
        q = np.load(f"{R_}{fo}/f{f:04d}.npy").astype(np.float32)
        q = q[::4, ::4]
        h_, w_ = q.shape[:2]
        m = np.exp(np.log(np.minimum(q[h_ // 8 :], 3).mean(-1) + 0.012).mean())
        L.append(m)
    e = np.array(L)
    s = np.empty(len(e))
    v = e[: max(1, int(8 / st))].mean()
    for i, x in enumerate(e):
        k = 1 - math.exp(-st / FPS / (0.22 if x > v else 0.55))
        v += (x - v) * k
        s[i] = v
    ex = np.clip(0.108 / s, 0.85, 3.1) ** 0.72 * 1.12
    gl = [max(0, min(1, (f - 1296) / 40)) for f in F]
    with Pool(int(os.environ.get("NP", "6"))) as p:
        for i, _ in enumerate(
            p.imap_unordered(
                one,
                [
                    (f"{R_}{fo}/f{f:04d}.npy", f, float(x), g, f"{T}/{i:05d}.png")
                    for i, (f, x, g) in enumerate(zip(F, ex, gl))
                    if not (KEEP and os.path.exists(f"{T}/{i:05d}.png"))
                ],
            )
        ):
            if i % 100 == 0:
                print("graded", i, "of", len(F), flush=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(FPS / st),
            "-i",
            f"{T}/%05d.png",
            "-c:v",
            "libx264",
            "-crf",
            os.environ.get("CRF", "19"),
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            "-movflags",
            "+faststart",
            out,
        ]
    )
    print("video", out, len(F), "pictures, exposure", round(float(ex.min()), 2), "to", round(float(ex.max()), 2))
