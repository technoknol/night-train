# sound.py: everything the little microphone hears, along the path that was really flown (path.json)
import numpy as np, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d

SR = 48000
J = json.load(open("path.json"))
FPS = J["fps"]
P = np.array(J["p"])
Q = np.array(J["q"])
V = J["v"]
HIT, REST = J["hit"] / FPS, J["rest"] / FPS
LEN = 45.0
N = int(LEN * SR)
T = np.arange(N) / SR
tf = np.arange(len(P)) / FPS
rg = np.random.default_rng(5)
db = lambda x: 10 ** (x / 20)
L = lambda v: np.interp(T, tf, v)
bp = lambda x, a, b, n=2: sosfilt(butter(n, [a, b], "bandpass", fs=SR, output="sos"), x, axis=0)
lp = lambda x, a, n=2: sosfilt(butter(n, a, fs=SR, output="sos"), x, axis=0)
hp = lambda x, a, n=2: sosfilt(butter(n, a, "highpass", fs=SR, output="sos"), x, axis=0)


def load(n, norm=True):
    x = wavfile.read(f"sfx/{n}.wav")[1].astype(float) / 32768
    return x / (np.sqrt((x**2).mean()) + 1e-9) * 0.1 if norm else x


def loud(x, sec):
    """the loudest stretch of a recording, made to loop"""
    n = int(sec * SR)
    e = np.convolve((x**2).mean(1)[::480], np.ones(int(sec * 100)), "valid")
    i = int(np.argmax(e)) * 480
    y = x[i : i + n].copy()
    k = int(0.6 * SR)
    f = np.sqrt(np.linspace(0, 1, k))[:, None]
    y[:k] = y[:k] * f + (x[i + n - k : i + n] if False else y[-k:]) * f[::-1]
    y = y[:-k]
    return y / np.sqrt((y**2).mean()) * 0.1


def loop(x, rate=None, off=0.0):
    """played round and round, at a speed that may change"""
    ph = (np.cumsum(rate) if rate is not None else np.arange(N, dtype=float)) + off * SR
    ph = np.mod(ph, len(x) - 1)
    i = ph.astype(int)
    f = (ph - i)[:, None]
    return x[i] * (1 - f) + x[i + 1] * f


def pan(x, p):
    p = np.clip(p, -1, 1)
    m = x.mean(1)
    return np.stack([m * np.cos((p + 1) * np.pi / 4), m * np.sin((p + 1) * np.pi / 4)], 1) * 1.15 + x * 0.30


# ---------- what the flight tells us
vel = np.gradient(P, 1 / FPS, axis=0)
acc = gf(np.gradient(vel, 1 / FPS, axis=0), 2, axis=0)
thrust = np.linalg.norm(acc * [1.1, 0.7, 1.2] + [0, 0, 9.81] + vel * [0.42, 0.345, 0.30], axis=1)
ih = J["hit"]
thrust[ih:] = thrust[ih - 3]
speed = np.linalg.norm(vel, axis=1)
speed[ih:] = 0
w, x_, y_, z_ = Q.T
right = np.stack([1 - 2 * (y_**2 + z_**2), 2 * (x_ * y_ + w * z_), 2 * (x_ * z_ - w * y_)], 1)
r = P[:, 1] - V * tf  # place along the train
near = np.stack([np.clip(P[:, 0], -1.22, 1.22), np.maximum(P[:, 1], V * tf), np.clip(P[:, 2], 0.3, 4.06)], 1)
d = near - P
dist = np.linalg.norm(d, axis=1)
side = (d * right).sum(1) / np.maximum(dist, 0.35)
dist, side = gf(dist, 2), gf(np.where(dist < 0.35, side * dist / 0.35, side), 3)
box = np.exp(-(((tf - 22.42) / 0.36) ** 4))
under = np.clip((tf - 27.35) / 0.5, 0, 1) * (tf < HIT + 0.05)
gap = np.exp(-(((tf - 12.15) / 0.42) ** 2))
rest = np.clip((tf - REST) / 0.4, 0, 1)
O = np.zeros((N, 2))
STEM = {}


def add(n, x):
    STEM[n] = x
    return x


# ---------- the drone: four motors, never quite in tune; faster when it needs lift
rt = L(gf(0.80 + 0.34 * (thrust / 13.5 - 1), 1.2))
jit = gf(rg.standard_normal(N // 480 + 2), 6)
jit = np.interp(T, np.arange(len(jit)) * 0.01, jit / jit.std()) * 0.006
d1 = loop(load("drone1"), rt * 1.02 * (1 + jit))
d2 = loop(load("drone2"), rt * 0.93 * (1 - jit), 3.0)
lev = L(gf((thrust / 14) ** 1.1, 1.5))
dr = (d1 * 0.75 + d2 * 0.55) * lev[:, None]
dr = hp(dr, 130)
on = np.interp(T, [0, HIT, HIT + 0.06], [1, 1, 0])
dr *= on[:, None]
cho = np.interp(T, [HIT + 0.05, HIT + 0.12, HIT + 0.75, HIT + 1.0], [0, 0.5, 0.22, 0])
ph = np.interp(T, [HIT, HIT + 0.2, HIT + 0.9], [1.5, 0.75, 0.25])
dr += (
    loop(load("drone2"), ph) * (cho * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * T))))[:, None]
)  # motors that still try


def metal(x, sec, seed):
    q = np.arange(int(sec * SR)) / SR
    g = np.random.default_rng(seed)
    ir = np.stack([bp(g.standard_normal(len(q)), 180, 7000) * np.exp(-q * 6.9 / sec) for _ in range(2)], 1)
    for f in (92, 143, 211, 287, 433, 655):
        ir += (np.sin(2 * np.pi * f * q + g.uniform(0, 6)) * np.exp(-q * 5.2 / sec) * 0.5)[:, None]
    ir /= np.sqrt((ir**2).sum(0))
    return np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], 1)


b_ = L(box)[:, None]
u_ = L(under)[:, None]
dr = dr * (1 + 0.55 * b_ + 0.25 * u_) + metal(dr, 0.75, 1) * b_ * 0.85 + metal(dr, 0.28, 2) * u_ * 0.45
wall = L(np.exp(-dist / 1.1))[:, None] * (1 - b_)
dl = int(0.0042 * SR)
dr = dr + np.roll(dr, dl, 0) * wall * 0.35
add("drone", dr * db(-1.5))
# ---------- air on the microphone
wd = lp(loop(load("wind1")), 520)
add("wind", wd * (L(gf((speed / 22) ** 2.2, 4)) * (1 - 0.55 * L(under)))[:, None] * db(-3))
hs = bp(rg.standard_normal((N, 2)), 700, 5200) * 0.1
add("hiss", hs * (L(gf((speed / 22) ** 3, 4)))[:, None] * db(-15))
# ---------- the train
A = loud(load("train1"), 9)
B = loud(load("train2"), 9)
U = load("under1")
tg = L(1 / (1 + np.maximum(dist, 0) / 1.5) ** 1.35)
tail = np.clip((r + 30) / 34, 0.0, 1)
tr = pan(loop(A) * 0.8 + loop(B, off=2.2) * 0.7, L(side) * 0.85)
far = lp(tr, 900)
k = np.clip(L(dist) / 14, 0, 1)[:, None]
tr = tr * (1 - k) + far * k
fly = np.interp(T, [0, HIT, HIT + 0.2], [1, 1, 0])
add("train", tr * (tg * fly)[:, None] * db(2.5))
add("undertrain", pan(loop(U), L(side) * 0.6) * (L(under) * fly)[:, None] * db(3.0))
# ---------- lying there: every axle that the picture shows is heard when it is shown
ax = np.array(J["axles"])
env = np.zeros(N)
for a in ax:
    env += np.exp(-(((T - a) / np.where(T < a, 0.12, 0.20)) ** 2))
gr = np.interp(T, [REST - 0.5, REST, ax.max() + 0.15, ax.max() + 0.9], [0, 1, 1, 0])
add("over", loop(U, off=5.0) * (gr * (0.42 + 0.62 * np.minimum(env, 1.5)))[:, None] * db(5.5))
c1, c2 = [load(f"clack{i}", False) for i in (1, 2)]
ck = np.zeros((N, 2))
for i, a in enumerate(ax):
    x = c1 if i % 2 else c2
    s_ = resample_poly(x, 100, int(rg.integers(92, 112)), axis=0)
    s_ = s_ / np.abs(s_).max()
    p0 = int(np.argmax(np.abs(s_).max(1) > 0.35))
    j = int(a * SR) - p0
    j0 = max(0, -j)
    j = max(0, j)
    n = min(len(s_) - j0, N - j)
    if n > 0:
        ck[j : j + n] += s_[j0 : j0 + n] * rg.uniform(0.75, 1.0) * db(-7)
add("clacks", ck)
rc = loop(B, off=1.0)
q = np.interp(T, [ax.max(), ax.max() + 0.5, 45], [0, 1, 1]) * 1 / (1 + np.maximum(0, T - ax.max()) * V / 9)
add("leaving", lp(rc, 1100) * q[:, None] * db(4))
scr = bp(loop(load("train2"), off=6), 2100, 5200) * (np.minimum(env, 1.2) * gr)[:, None]
add("flange", scr * db(-3))
# ---------- rain, near and far; the roof of the hanging box; the port
ra = loop(load("rain1"))
rl = 1 - 0.75 * L(under) - 0.9 * L(box)
add(
    "rain",
    ra * (rl * np.interp(T, [0, HIT, REST + 0.6, 40.6, 42, 45], [0.62, 0.62, 0.55, 0.62, 1.0, 1.0]))[:, None] * db(-7),
)
add("tin", load("box1")[np.mod(np.arange(N), 6 * SR - 1)] * L(box)[:, None] * db(-4))
add("drops", loop(load("drops1")) * (L(rest) * np.interp(T, [40.4, 41.6], [0.5, 1]))[:, None] * db(-6))
add("port", loop(load("port1")) * db(-17))
# ---------- things that go by: lamp posts, the edge of a box, the gap, the way out of the container
ws = np.zeros((N, 2))
W = bp(rg.standard_normal(SR * 3), 240, 3200)
W /= W.std()


def whoosh(t, w, g, p0, p1):
    n = int(w * 4 * SR)
    j = int((t - 2 * w) * SR)
    q = np.linspace(-2, 2, n)
    e = np.exp(-(q**2) * 2.2)
    p = np.interp(q, [-1, 1], [p0, p1])
    s_ = W[:n] * e * g * 0.1
    j0 = max(0, -j)
    j = max(0, j)
    m = min(n - j0, N - j)
    ws[j : j + m] += np.stack([s_ * np.cos((p + 1) * np.pi / 4), s_ * np.sin((p + 1) * np.pi / 4)], 1)[j0 : j0 + m]


for y in np.arange(-40, 600, 41.0):
    i = int(np.argmin(np.abs(P[:ih, 1] - y)))
    if abs(P[i, 1] - y) < 1 and tf[i] < 26:
        whoosh(tf[i], 0.07, 0.5 if P[i, 0] > 0 else 0.2, 0.4, 0.7)
for i in range(1, 11):
    q = np.nonzero(np.diff(np.sign(r[:ih] - i * 13.6)) > 0)[0]
    if len(q) and dist[q[0]] < 2.6 and not 9.5 < tf[q[0]] < 13.5:
        whoosh(
            tf[q[0]], 0.055, 1.5 / (1 + dist[q[0]]), -0.4 if P[q[0], 0] > 0 else 0.4, -0.7 if P[q[0], 0] > 0 else 0.7
        )
whoosh(12.0, 0.16, 1.5, -0.5, 0.5)
whoosh(22.12, 0.06, 1.7, 0, 0)
whoosh(22.72, 0.10, 1.8, 0, 0)
whoosh(27.6, 0.14, 1.2, -0.5, 0)
add("whoosh", ws)
# ---------- the hit, the tumble, the stones
cr = np.zeros((N, 2))


def put(x, t, g, sp=1.0):
    x = resample_poly(x, 100, int(100 * sp), axis=0) if sp != 1 else x
    j = int(t * SR)
    n = min(len(x), N - j)
    cr[j : j + n] += x[:n] * g


a, b = load("crash1", False), load("crash2", False)
a, b = a / np.abs(a).max(), b / np.abs(b).max()
on_ = lambda x: int(np.argmax(np.abs(x).max(1) > 0.25))
a, b = a[max(0, on_(a) - 200) :], b[max(0, on_(b) - 200) :]
q = np.arange(int(0.35 * SR)) / SR
put(a, HIT, 0.95)
put(b, HIT + 0.01, 0.55, 0.9)
put(
    np.repeat((np.sin(2 * np.pi * np.cumsum(120 * np.exp(-q * 14) + 45) / SR) * np.exp(-q * 14))[:, None], 2, 1),
    HIT,
    0.7,
)
for dt, g_ in ((0.50, 0.55), (0.89, 0.38), (1.12, 0.18)):
    put(b[: int(0.5 * SR)] * np.exp(-np.arange(int(0.5 * SR)) / SR * 7)[:, None], HIT + dt, g_, 0.8 + dt * 0.3)
    put(np.repeat((lp(rg.standard_normal(len(q)), 900) * np.exp(-q * 22))[:, None], 2, 1), HIT + dt, g_ * 1.6)
add("crash", cr)
# ---------- afterwards the motors call for help, as such drones do: short beeps through the windings
bz = np.zeros(N)
for t, f in ((41.25, 2350), (41.40, 2350), (42.65, 2350), (42.80, 2350), (44.02, 2350), (44.17, 2350)):
    n = int(0.09 * SR)
    q = np.arange(n) / SR
    j = int(t * SR)
    m = min(n, N - j)
    bz[j : j + m] += (np.sign(np.sin(2 * np.pi * f * q)) * 0.5 + np.sin(2 * np.pi * f * q))[:m] * (
        np.minimum(1, q / 0.004) * np.minimum(1, (0.09 - q) / 0.01)
    )[:m]
add("beep", np.stack([hp(bz, 900)] * 2, 1) * 0.085 * [1.1, 0.8])
o = sum(STEM.values())
# the microphone: dull and dazed for a moment after the hit, clipped a little when it is too much
mf = np.interp(T, [HIT + 0.10, HIT + 0.22, REST + 0.1, REST + 1.0], [0, 0.85, 0.75, 0])[:, None]
o = o * (1 - mf) + lp(o, 620) * mf * 1.25
o = np.tanh(o * 1.55) / 1.55
# the link dies: the sound tears with the picture
gl = np.interp(T, [43.2, 44.6], [0, 1])
st = np.zeros(N)
j = int(43.2 * SR)
while j < N:
    n = int(rg.uniform(0.012, 0.11) * SR)
    k = min(n, N - j)
    g_ = gl[j]
    m = rg.random()
    o[j : j + k] *= 0 if m < 0.42 * g_ else 1
    st[j : j + k] += rg.standard_normal(k) * 0.05 if m > 1 - 0.45 * g_ else 0
    (o.__setitem__(slice(j, j + k), o[max(0, j - k) : max(0, j - k) + k]) if 0.45 * g_ < m < 0.7 * g_ else None)
    j += n
o += np.stack([hp(st, 1500)] * 2, 1)
o *= np.interp(T, [0, 0.03, 44.86, 44.9, 45], [0, 1, 1, 0, 0])[:, None]
pk = np.abs(o).max()
o *= 0.93 / pk
wavfile.write("sound.wav", SR, (np.clip(o, -1, 1) * 32767).astype(np.int16))
R = lambda x, a, b: round(float(20 * np.log10(np.sqrt((x[int(a * SR) : int(b * SR)] ** 2).mean()) + 1e-9)))
seg = [
    ("chase", 0, 3),
    ("along", 4, 9),
    ("gap", 11.6, 12.6),
    ("roof", 16, 21),
    ("box", 22.1, 22.75),
    ("under", 27.8, 30),
    ("hit", 30.25, 30.7),
    ("over", 32, 40),
    ("quiet", 41.3, 43.2),
]
print("        ", *[n.rjust(6) for n, _, _ in seg])
print("all".ljust(9), *[str(R(o, a, b)).rjust(6) for _, a, b in seg])
for k, x in STEM.items():
    print(k.ljust(9), *[str(R(x, a, b)).rjust(6) for _, a, b in seg])
print(
    "axles",
    len(ax),
    "from",
    ax.min(),
    "to",
    ax.max(),
    "motor speed",
    round(float(rt.min()), 2),
    "to",
    round(float(rt[: int(30 * SR)].max()), 2),
)
