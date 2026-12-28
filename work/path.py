# path.py: where the drone is and how it hangs in the air, picture by picture. writes work/path.json (blender space: x right, y along the track, z up)
# r = place along the train, counted from its last buffer. the lean comes from physics: thrust carries the weight, beats the drag and makes the turn
import numpy as np, json
from scipy.interpolate import PchipInterpolator as PC, CubicSpline
from scipy.ndimage import gaussian_filter1d as gf
from scipy.spatial.transform import Rotation as Ro, Slerp

FPS, LEN, V, WL, RT = 30, 45.0, 15.0, 13.6, 0.30
N0 = int(LEN * FPS) + 2
PRE = FPS
N = N0 + PRE
t = (np.arange(N) - PRE) / FPS
tail = V * t
rg = np.random.default_rng(3)
TC, TR = 30.25, 31.45  # hit, at rest
gap = 4 * WL
under = 10.5 * WL  # between wagon 3 and 4; below the middle of wagon 9
#       t      x      r            z     yaw (degrees, + = to the left)
K = [
    (-2.0, 4.6, -38.6, 1.4, 6),
    (-1.0, 4.30, -30.4, 1.30, 7),
    (0.0, 4.05, -22.0, 1.15, 8),
    (1.6, 3.55, -11.5, 0.95, 9),
    (3.0, 3.05, -1.0, 1.10, 6),
    (4.4, 2.45, 9.0, 1.75, 2),
    (6.2, 2.02, 23.0, 2.55, 1),
    (8.0, 2.20, 38.0, 2.75, 3),
    (9.6, 2.75, 50.0, 2.70, 14),
    (10.6, 2.75, gap - 0.9, 2.72, 40),
    (11.4, 1.95, gap - 0.25, 2.74, 58),
    (12.1, 0.30, gap + 0.02, 2.76, 56),
    (12.8, -1.70, gap + 0.75, 2.70, 38),
    (13.7, -2.75, gap + 4.2, 2.45, 10),
    (15.2, -2.70, gap + 14.0, 2.70, -4),
    (16.6, -2.15, gap + 24.5, 4.60, -10),
    (17.8, -0.90, gap + 33.0, 5.35, -8),
    (19.4, -0.10, gap + 43.0, 5.10, 0),
    (21.0, 0.0, gap + 51.5, 5.75, 0),
    (22.1, 0.02, gap + 57.0, 6.62, 0),
    (22.9, 0.02, gap + 61.0, 6.66, 0),
    (23.7, 0.75, gap + 66.6, 6.10, -5),
    (24.8, 2.85, gap + 74.6, 3.50, -5),
    (25.9, 3.55, under - 6.2, 1.40, 5),
    (26.8, 3.05, under - 1.9, 0.86, 20),
    (27.5, 1.75, under - 0.75, 0.63, 30),
    (28.2, 0.42, under - 0.40, 0.575, 14),
    (29.0, 0.05, under - 0.05, 0.565, 1),
    (29.7, 0.32, under + 0.75, 0.575, -12),
    (TC, 1.12, under + 2.95, 0.66, -20),
    (TC + 0.9, 2.6, under + 7.0, 0.75, -20),
]
K = np.array(K, float)
tk = K[:, 0]
X = gf(CubicSpline(tk, K[:, 1])(t) * 0.35 + PC(tk, K[:, 1])(t) * 0.65, 4)
Rr = gf(PC(tk, K[:, 2])(t), 5)
Z = gf(CubicSpline(tk, K[:, 3])(t) * 0.25 + PC(tk, K[:, 3])(t) * 0.75, 4)
yaw = np.radians(gf(PC(tk, K[:, 4])(t), 6))
Y = tail + Rr
wob = lambda s, a, sd: (
    a
    * gf(np.random.default_rng(sd).standard_normal(N), s)
    / (gf(np.random.default_rng(sd).standard_normal(N), s).std())
)
free = np.interp(
    t, [0, 9.8, 10.8, 13, 14, 21, 21.8, 23.3, 24, 26.5, 27.2, 30], [1, 1, 0.25, 0.25, 1, 1, 0.3, 0.3, 1, 1, 0.25, 0.2]
)
X = X + wob(9, 0.055, 1) * free
Z = Z + wob(8, 0.040, 2) * free
P = np.stack([X, Y, Z], 1)
vel = np.gradient(P, 1 / FPS, axis=0)
acc = gf(np.gradient(vel, 1 / FPS, axis=0), 2.2, axis=0)
T = acc + np.array([0, 0, 9.81]) + vel * np.array([0.42, 0.345, 0.30])
T[:, 0] *= 1.15
T[:, 1] -= acc[:, 1] * 0.55
up = T / np.linalg.norm(T, axis=1)[:, None]
h = np.stack([-np.sin(yaw), np.cos(yaw), 0 * yaw], 1)
f = h - (h * up).sum(1)[:, None] * up
f /= np.linalg.norm(f, axis=1)[:, None]
tilt = np.radians(33.0)
cf = f * np.cos(tilt) + up * np.sin(tilt)
cu = up * np.cos(tilt) - f * np.sin(tilt)
cr = np.cross(cf, cu)
M = np.stack([cr, cu, -cf], 2)
shake = np.stack(
    [
        wob(3.0, 0.30, 11) + wob(0.7, 0.10, 14),
        wob(3.4, 0.30, 12) + wob(0.7, 0.10, 15),
        wob(4.0, 0.55, 13) + wob(0.7, 0.12, 16),
    ],
    1,
)
Q = Ro.from_matrix(M) * Ro.from_euler("xyz", shake, degrees=True)
# the hit: it is torn round, bounces twice, slides through the stones and lies still
P, vel, Q, t, cf, cr, cu, sp0 = P[PRE:], vel[PRE:], Q[PRE:], t[PRE:], cf[PRE:], cr[PRE:], cu[PRE:], 0
X, Y, Z, Rr, yaw, N = X[PRE:], Y[PRE:], Z[PRE:], Rr[PRE:], yaw[PRE:], N0
P = P.copy()
ic, ir = int(round(TC * FPS)), int(round(TR * FPS))
p0, v0 = P[ic].copy(), vel[ic].copy()
rest = np.array([1.42, p0[1] + 7.6, 0.245])
d = rest - (rest + np.array([-0.52, 2.92, 0.415]))
fw = -d / np.linalg.norm(d)
rt = np.cross(fw, [0, 0, 1])
rt /= np.linalg.norm(rt)
u0 = np.cross(rt, fw)
RM = np.stack([rt, u0, -fw], 1)
QR = Ro.from_matrix(RM) * Ro.from_euler("z", -15, degrees=True)
n = ir - ic
s = np.arange(n + 1) / n
ease = 1 - (1 - s) ** 2.3
y = p0[1] + (rest[1] - p0[1]) * ease
x = p0[0] + (rest[0] - p0[0]) * s + 0.38 * np.sin(np.pi * s) * (1 - s)
b = np.where(
    s < 0.42,
    0.66 + 0.62 * np.sin(np.pi * s / 0.42) * 1.0,
    np.where(
        s < 0.74,
        0.20 + 0.26 * np.sin(np.pi * (s - 0.42) / 0.32),
        0.20 + 0.07 * np.sin(np.pi * np.clip((s - 0.74) / 0.26, 0, 1)),
    ),
)
z0 = np.interp(s, [0, 0.42, 0.74, 1], [p0[2] - 0.66, 0, 0, 0.045])
z = b + z0
left = 1 - ease
spin = Ro.from_rotvec(
    np.outer(left**1.25 * 2 * np.pi * 2.35, np.array([0.52, -0.38, 0.76]) / np.linalg.norm([0.52, -0.38, 0.76]))
)
start = Q[ic]
qs = []
for i in range(n + 1):
    k = min(1, s[i] / 0.16)
    q = spin[i] * QR
    qs.append((Slerp([0, 1], Ro.concatenate([start, q]))(k)).as_quat())
P[ic : ir + 1] = np.stack([x, y, z], 1)
P[ir:] = rest
qa = Q.as_quat()
qa[ic : ir + 1] = qs
qa[ir:] = QR.as_quat()
# on the ground: every axle that goes by shakes the stones
tr_ = t[ir:]
jol = np.zeros(len(tr_))
hit = []
for i in range(20):
    for bg in (-1, 1):
        for ax in (-1, 1):
            r_ = (i + 0.5) * WL + bg * (WL / 2 - 2.35) + ax * 0.9
            ta = (rest[1] + 0.9 - r_) / V
            if ta > TR - 0.3:
                hit.append(round(float(ta), 3))
                jol += np.exp(-(((tr_ - ta) / 0.045) ** 2))
sg = np.random.default_rng(9)
e = np.stack([gf(sg.standard_normal(len(tr_)), 0.6) for _ in range(3)], 1) * (
    jol[:, None] * 0.55 + 0.015 * (tr_ < hit[0] + 99)[:, None]
)
qa[ir:] = (QR * Ro.from_euler("xyz", e, degrees=True)).as_quat()
P[ir:, 2] += jol * 0.0011 * gf(sg.standard_normal(len(tr_)), 0.7)
rel = lambda q: [float(q[3]), float(q[0]), float(q[1]), float(q[2])]
for i in range(1, N):
    if np.dot(qa[i], qa[i - 1]) < 0:
        qa[i] = -qa[i]
json.dump(
    {
        "fps": FPS,
        "v": V,
        "p": P.round(5).tolist(),
        "q": [[round(v, 7) for v in rel(q)] for q in qa],
        "hit": ic,
        "rest": ir,
        "restp": rest.tolist(),
        "restq": rel(QR.as_quat()),
        "axles": sorted(hit),
        "through": 15 * 22.5 + float(np.interp(22.5, t, Rr)),
        "gap": gap,
    },
    open("work/path.json", "w"),
)
sp = np.linalg.norm(vel, axis=1)
el = np.degrees(np.arcsin(cf[:, 2]))
ro = np.degrees(np.arctan2(cr[:, 2], cu[:, 2]))
print(
    "crash at y",
    round(p0[1], 1),
    "rest y",
    round(rest[1], 1),
    "container at y",
    round(15 * 22.5 + float(np.interp(22.5, t, Rr)), 1),
    "last axle",
    round(max(hit), 2),
)
for a in np.arange(0, 31, 1.5):
    i = int(a * FPS)
    print(
        f"{a:5.1f}s x {P[i, 0]:6.2f} r {Rr[i]:6.1f} z {P[i, 2]:5.2f} speed {sp[i]:5.1f} look up {el[i]:6.1f} roll {ro[i]:6.1f} yaw {np.degrees(yaw[i]):5.1f}"
    )
