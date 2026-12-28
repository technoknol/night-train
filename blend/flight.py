# flight.py -- <first> <last> <step> <samples> <percent> <folder>: the whole flight, picture by picture, as linear light (work/film/<folder>/f0000.npy)
# pictures that exist are skipped, so it can be stopped and started again
import bpy, sys, os, math, time, json, tempfile, numpy as np

A = sys.argv[sys.argv.index("--") + 1 :]
F0, F1, STEP, SPP, PCT, OUT = int(A[0]), int(A[1]), int(A[2]), int(A[3]), int(A[4]), A[5]
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit.py"), encoding="utf-8").read())
from mathutils import Quaternion

PJ = json.load(open(R + "work/path.json"))
PP, PQ, V, FPS, HIT, REST = PJ["p"], PJ["q"], PJ["v"], PJ["fps"], PJ["hit"], PJ["rest"]
RP = Vector(PJ["restp"])
YC = PJ["through"]
YR = RP.y
exec(open(R + "blend/port.py", encoding="utf-8").read())
LAST = []


def col():  # more plain boxes than names, as in any port
    global LAST
    i = int(
        rg.choice(
            16, p=[0.05, 0.05, 0.05, 0.05, 0.04, 0.16, 0.04, 0.04, 0.05, 0.05, 0.05, 0.13, 0.05, 0.04, 0.11, 0.04]
        )
    )
    i = int(rg.choice([5, 11, 14])) if i in LAST else i
    LAST = (LAST + [i] * (LINES[i] is not None))[-7:]
    c = np.array(LINES[i] or BLANK[rg.integers(0, 8)]) * rg.uniform(0.66, 1.18)
    return (*[float(min(1, v)) for v in c], i / 16)


PT, P2 = paint(), paint("paint20", True, 6.058 * 1.35)
BXS = [container(f"box{i}", PT, seed=i) for i in range(7)]
B2S = [container(f"box20{i}", P2, 6.058, seed=20 + i) for i in range(4)]
OPEN = container("open", PT, open_=True, seed=50)
BOG, WAG, SLP = bogie(), wagon(), sleeper()
BOX, B20 = BXS[0], B2S[0]
for o in (*BXS, *B2S, OPEN, BOG, WAG, SLP):
    C.objects.unlink(o)
bx = lambda: BXS[int(rg.integers(0, 7))]
b2 = lambda: B2S[int(rg.integers(0, 4))]
Y0, Y1 = -60, 760
NW = 24
ROOT = bpy.data.objects.new("train", None)
C.objects.link(ROOT)
TR = lambda o: (setattr(o, "parent", ROOT), o)[1]
# ---------------------------------------------------------------- the train: its last buffer is at y = 0 of ROOT
for i in range(NW):
    y = (i + 0.5) * WL
    r = float(rg.normal(0, 0.004))
    TR(copy(WAG, (r, y, RT)))
    [TR(copy(BOG, (0, y + s * (WL / 2 - 2.35), RT))) for s in (-1, 1)]
    H_ = RT + 1.170
    if i in (6, 14):
        [TR(copy(b2(), (r, y + q * 3.075, H_), math.pi if q < 0 else 0, col())) for q in (-1, 1)]
    else:
        TR(
            copy(
                bx(),
                (r + float(rg.normal(0, 0.008)), y, H_),
                math.pi if rg.random() < 0.5 else 0,
                {
                    0: (0.27, 0.035, 0.022, 0.1875),
                    1: (0.026, 0.060, 0.165, 0),
                    3: (0.30, 0.115, 0.018, 0.25),
                    4: (0.045, 0.20, 0.33, 0.125),
                }.get(i)
                or col(),
            )
        )
tl = Mesh()
[
    (
        tl.box((x * 1.02, 0.56, RT + 1.44), (0.085, 0.045, 0.125), 0),
        tl.box((x * 1.02, 0.585, RT + 1.24), (0.012, 0.012, 0.12), 0),
        tl.cyl((x * 1.02, 0.514, RT + 1.46), (x * 1.02, 0.504, RT + 1.46), 0.068, 24, 1),
        tl.lathe(
            (x * 1.02, 0.515, RT + 1.46), (0, -1, 0), [(0, 0.080), (0.030, 0.080), (0.030, 0.072), (0, 0.072)], 24, 0
        ),
    )
    for x in (-1, 1)
]
TR(
    tl.obj(
        "taillamps",
        [steel("lampbox", (0.02, 0.02, 0.02), (0.06, 0.06, 0.06), k=0.1), glow("tailred", (1, 0.030, 0.010), 420)],
        0.006,
        1,
    )
)
TAIL = [TR(lamp("POINT", (x * 1.02, 0.36, RT + 1.46), 75, (1, 0.04, 0.015), 0.05)) for x in (-1, 1)]
# ---------------------------------------------------------------- the track
rail(Y0, Y1)
sleepers(SLP, Y0, Y1)
bedding(Y0, Y1)
YH0, YH1 = YR - 3.0, YR + 34


def tile(seed, L=6.0, n=9500):
    """six metres of gravel as one mesh, laid again and again"""
    q = np.random.default_rng(seed)
    pro = []
    for k in range(6):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
        cut = [(Vector(q.normal(size=3)).normalized(), q.uniform(0.5, 0.85)) for _ in range(6)]
        sq = q.uniform(0.55, 1.2, 3)
        for v in bm.verts:
            p = v.co.copy()
            for nn_, d in cut:
                p = p - nn_ * max(0, p.dot(nn_) - d) * 0.96
            v.co = Vector((p.x * sq[0], p.y * sq[1], p.z * sq[2]))
        bm.verts.index_update()
        pro.append((np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f_.verts] for f_ in bm.faces])))
        bm.free()
    x, y = q.uniform(-2.15, 2.15, n), q.uniform(0, L, n)
    sh = np.clip((np.abs(x) - 1.45) / 0.75, 0, 1)
    z = (RT - 0.1725 - 0.035) * (1 - sh**1.3) + q.normal(0, 0.010, n) + 0.010
    on = (np.abs((y % 0.6) - 0.3) > 0.165) & (np.abs(x) < 1.3)
    z = np.where(on, np.where(q.random(n) < 0.10, z + 0.018, z - 0.06), z)
    z = np.where(np.abs(np.abs(x) - 0.7535) < 0.085, z - 0.045, z)
    s_ = np.where(
        q.random(n) < 0.4, q.uniform(0.008, 0.018, n), q.lognormal(math.log(0.026), 0.28, n).clip(0.014, 0.046)
    )
    Vv, Ff, To, b0 = [], [], [], 0
    for i in range(n):
        a, b, c = q.uniform(0, 6.283, 3)
        m3 = np.array((Matrix.Rotation(a, 3, "X") @ Matrix.Rotation(b, 3, "Y") @ Matrix.Rotation(c, 3, "Z")))
        pv, pf = pro[int(q.integers(0, 6))]
        Vv.append(pv @ m3.T * s_[i] + [x[i], y[i], z[i]])
        Ff.append(pf + b0)
        To.append(np.full(len(pv), q.random()))
        b0 += len(pv)
    Vv, Ff, To = np.concatenate(Vv), np.concatenate(Ff), np.concatenate(To)
    me = bpy.data.meshes.new(f"tile{seed}")
    me.vertices.add(len(Vv))
    me.vertices.foreach_set("co", Vv.astype(np.float32).ravel())
    me.loops.add(Ff.size)
    me.loops.foreach_set("vertex_index", Ff.astype(np.int32).ravel())
    me.polygons.add(len(Ff))
    me.polygons.foreach_set("loop_start", np.arange(0, Ff.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    at = me.attributes.new("tone", "FLOAT", "POINT")
    at.data.foreach_set("value", To.astype(np.float32))
    me.materials.append(FAR)
    return bpy.data.objects.new(f"tile{seed}", me)


def far_stone():
    m = M("stonefar")
    P = (m.N("NewGeometry"), "Position")
    f = m.noise(110, 5, 0.75, P)
    c0 = m.ramp(
        m.attr("tone"),
        [
            (0, (0.020, 0.019, 0.018)),
            (0.18, (0.052, 0.047, 0.043)),
            (0.36, (0.026, 0.025, 0.027)),
            (0.52, (0.082, 0.068, 0.052)),
            (0.68, (0.038, 0.035, 0.034)),
            (0.84, (0.056, 0.029, 0.017)),
            (1, (0.100, 0.093, 0.086)),
        ],
    )
    return m.surf(
        m.bsdf(
            Base_Color=m.mix(m.g(f, (0.4, 0.65)), c0, m.mix(0.6, c0, (0.02, 0.015, 0.011, 1))),
            Roughness=0.5,
            Coat_Weight=0.9,
            Coat_Roughness=0.10,
            Normal=m.bump(f, 0.004, 0.8),
        )
    )


FAR = far_stone()
TL = [tile(1), tile(2)]
for j, y in enumerate(np.arange(Y0, Y1, 6.0)):
    if y + 6 <= YH0 + 0.1 or y >= YH1 - 0.1:
        copy(TL[j % 2], (0, y + (6 if j % 4 > 1 else 0), 0), math.pi if j % 4 > 1 else 0)
STN = stones(9, 4, stone())
YH0 = math.floor(YH0 / 6) * 6
YH1 = math.ceil(YH1 / 6) * 6
_rs = rg.bit_generator.state  # the near gravel must not change the dice for everything after it: every part of the film has to build the same harbour
# every machine builds the whole port, also the stones it does not show: the dice must fall alike everywhere
ballast(YR - 1.4, YR + 3.2, 6500, STN, name="near")
ballast(YR + 3.2, YR + 14, 1700, STN, name="near2")
ballast(YH0, YR - 1.4, 1100, STN, name="near4")
ballast(YR + 14, YH1, 420, STN, name="near3")
k_ = 420
scatter(
    np.column_stack(
        [
            RP.x + rg.uniform(-0.75, 0.55, k_),
            YR + rg.uniform(-0.1, 1.5, k_),
            RT - 0.1725 + rg.uniform(-0.004, 0.022, k_),
        ]
    ),
    rg.uniform(0, 6.28, (k_, 3)),
    rg.uniform(0.012, 0.034, k_),
    rg.random(k_),
    STN,
    "near5",
)
rg.bit_generator.state = _rs
# ---------------------------------------------------------------- quay, stacks, lamps
AS = asphalt()
ground(2.15, 80, Y0 - 40, Y1 + 60, 0, AS)
ground(-80, -2.15, Y0 - 40, Y1 + 60, 0, AS)
ground(-2.2, 2.2, Y0 - 40, Y1 + 60, -0.02, asphalt("bed", 0.3))
CR = [150.0, YC, YC + 235]
free_ = lambda y, h: any(abs(y - c) < h for c in CR)


def stacks(x, both, seed, lo, hi):
    q = np.random.default_rng(seed)
    y = Y0
    while y < Y1:
        if q.random() < 0.10 or (free_(y + 6, 9) and x < 0):
            y += 14
            continue
        hs = [int(q.integers(lo, hi + 1)) for _ in range(both)]
        tw = q.random() < 0.28
        for k in range(both):
            for z in range(hs[k]):
                for e in (-1, 1) if tw else (0,):
                    copy(
                        b2() if tw else bx(),
                        (
                            x + k * (CW + 0.32) * (1 if x > 0 else -1) + float(q.normal(0, 0.022)),
                            y + 6.3 + e * 3.07 + float(q.normal(0, 0.04)),
                            0.02 + z * (CH + 0.008),
                        ),
                        math.pi * int(q.integers(0, 2)) + float(q.normal(0, 0.002)),
                        col(),
                    )
        y += CL + float(q.uniform(0.35, 0.6)) + (4.0 if q.random() < 0.07 else 0)


stacks(9.6, 2, 5, 3, 5)
stacks(-9.6, 2, 6, 2, 5)
# the place where it falls looks as it did in the photo
LG = []


def reg(o, y):
    o["y0"] = float(y)
    LG.append(o)
    return o


n0 = set(bpy.data.objects)
# work lights low beside the track, where the drone goes under: they cut through between the wheels
wl_ = Mesh()
for j, (x, y, c) in enumerate(
    ((5.6, YR - 47, COLD), (-5.4, YR - 38, WARM), (5.6, YR - 28, COLD), (-5.4, YR - 19, COLD), (5.7, YR - 10, WARM))
):
    sx_ = 1 if x > 0 else -1
    wl_.cyl((x, y, 0), (x, y, 1.25), 0.03, 10, 0)
    wl_.box((x - sx_ * 0.04, y, 1.32), (0.05, 0.16, 0.10), 0)
    wl_.box((x - sx_ * 0.095, y, 1.32), (0.006, 0.14, 0.08), 1)
    reg(lamp("SPOT", (x - sx_ * 0.16, y, 1.32), 1500, c, 0.10, (0, y + 2.5, 0.45), 105, 0.7), y)
wl_.obj("worklights", [steel("wlp", (0.30, 0.20, 0.02), (0.5, 0.35, 0.04), k=0.3), glow("wlg", (1, 0.95, 0.88), 90)])
for j, y in enumerate(np.arange(-40, 740, 41.0)):
    if not free_(y, 7) and not (YR - 27 < y < YR + 31):
        mast(6.55, y, 21, (0.6, y + 9, 0.5), 15000, COLD if j % 5 != 3 else WARM)
    if not free_(y + 22, 7):
        mast(-6.3, y + 22, 20, (-0.4, y + 13, 0.4), 12500, WARM if j % 3 != 1 else COLD)
mast(6.6, YR + 17, 21, (1, YR + 9, 0), 15000)
reg(lamp("SPOT", (6.2, YR - 2.2, 5.2), 3300, COLD, 0.25, (0.3, YR + 2.6, 0.7), 62, 0.8), YR)
reg(lamp("SPOT", (-7, YR + 6.4, 2.2), 1400, WARM, 0.3, (0, YR + 3.9, 0.8), 80, 0.8), YR)


def ropes(X, y, zs, H):
    b = Mesh()
    [
        b.cyl(
            (X + a * 0.6 + e * 0.05, y + q * 1.35, zs + 0.55),
            (X + a * 1.25 + e * 0.05, y + q * 2.3, H + 1.4),
            0.019,
            8,
            0,
        )
        for a in (-1, 1)
        for q in (-1, 1)
        for e in (-1, 1)
    ]
    [b.box((X + a * 0.6, y + q * 1.35, zs + 0.55), (0.14, 0.05, 0.16), 1) for a in (-1, 1) for q in (-1, 1)]
    [b.box((X + a * 0.5, y + q * 5.2, zs + 0.22), (0.05, 0.05, 0.07), 2) for a in (-1, 1) for q in (-1, 1)]
    b.obj(
        "ropes",
        [
            bare("rope", (0.42, 0.41, 0.39), 0.35),
            steel("sheave", (0.30, 0.16, 0.02), (0.45, 0.26, 0.04), k=0.3),
            glow("sprl", (1, 0.92, 0.8), 55),
        ],
    )
    [
        reg(lamp("SPOT", (X, y + q * 5.2, zs + 0.15), 520, (1, 0.92, 0.80), 0.1, (X, y + q * 6.5, 0), 130, 0.9), y)
        for q in (-1, 1)
    ]


TRAIN = []
ZB = 5.50  # underside of the box on the hook
crane(CR[0], trolley=5.6, drop=6.0)
ropes(5.6, CR[0], 6.0 + CH + 0.55, 15.5)
crane(CR[1], trolley=0.0, drop=ZB, with_box=False)
ropes(0, CR[1], ZB + CH + 0.55, 15.5)
crane(CR[2], trolley=-3, drop=8.5)
ropes(-3, CR[2], 8.5 + CH + 0.55, 15.5)
HB = copy(OPEN, (0, YC, ZB), 0, (0.30, 0.10, 0.018, 0.3125))
b = Mesh()
[b.box((0, YC + y, ZB + 0.148), (1.10, 0.10, 0.004), 0) for y in np.arange(-5.6, 5.7, 0.3)]
fl = M("ply")
O = fl.obj()
g_ = fl.noise(3, 7, 0.7, (fl.N("Mapping", {"Vector": O, "Scale": (6, 0.5, 1)}), 0))
b.obj(
    "floor",
    [
        fl.surf(
            fl.bsdf(
                Base_Color=fl.mix(fl.g(g_, (0.35, 0.65)), (0.05, 0.032, 0.02, 1), (0.16, 0.105, 0.062, 1)),
                Roughness=0.35,
                Coat_Weight=0.6,
                Coat_Roughness=0.12,
            )
        )
    ],
)
for o in bpy.data.objects:
    if o not in n0 and o.type == "LIGHT" and "y0" not in o:
        reg(o, o.location.y)
sg = Mesh()
[
    (sg.box((8.15, y, 0.55), (0.07, 0.07, 0.55), 0), sg.box((8.15, y, 0.80), (0.074, 0.074, 0.10), 1))
    for y in np.arange(Y0, Y1, 13.2)
]
for y in (70, 260, 520, 690):
    sg.cyl((-4.7, y, 0), (-4.7, y, 4.6), 0.06, 10, 2)
    sg.box((-4.7, y - 0.1, 4.3), (0.20, 0.10, 0.42), 2)
    sg.cyl((-4.7, y - 0.22, 4.48), (-4.7, y - 0.20, 4.48), 0.10, 18, 3)
sg.obj(
    "things",
    [
        steel("bol", (0.35, 0.22, 0.02), (0.55, 0.36, 0.03), k=0.3),
        glow("refl", (0.9, 0.1, 0.05), 0.5),
        steel("sigp", (0.05, 0.05, 0.05), (0.1, 0.1, 0.1)),
        glow("red", (1, 0.05, 0.02), 60),
    ],
)
b = Mesh()
[b.box((x, y, 0.0016), (0.06, 3.0, 0.0012)) for x in (3.05, 7.55, -3.3) for y in np.arange(Y0, Y1, 6.0)]
m = M("line")
P_ = (m.N("NewGeometry"), "Position")
lx = (m.N("SeparateXYZ", {"Vector": P_}), "X")
big_, mid_, fin_ = m.noise(0.7, 4, 0.6, P_), m.noise(7, 8, 0.75, P_), m.noise(70, 5, 0.75, P_)
ed = m.math(
    "MULTIPLY",
    m.math(
        "ABSOLUTE",
        m.math(
            "SUBTRACT", m.math("FRACT", m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", lx, 3.05), 2.0), 0.5)), 0.5
        ),
    ),
    0.5,
)
skid = m.noise(3.0, 5, 0.7, (m.N("Mapping", {"Vector": P_, "Scale": (9, 0.22, 1)}), 0))
sc_ = m.math(
    "ADD",
    m.math("ADD", m.math("MULTIPLY", mid_, 0.50), m.math("MULTIPLY", fin_, 0.28)),
    m.math("ADD", m.math("MULTIPLY", big_, 0.30), m.math("MULTIPLY", ed, 2.6)),
)
gone = m.math("MAXIMUM", m.g(sc_, (0.545, 0.625)), m.math("MULTIPLY", m.g(skid, (0.54, 0.70)), 0.80))
yel = m.mix(m.g(mid_, (0.35, 0.65)), (0.36, 0.235, 0.035, 1), (0.22, 0.150, 0.040, 1))
b.obj(
    "lines",
    [
        m.surf(
            m.bsdf(
                Base_Color=m.mix(gone, yel, (0.030, 0.029, 0.027, 1)),
                Roughness=m.mix(gone, (0.22, 0.22, 0.22, 1), (0.34, 0.34, 0.34, 1)),
                Normal=m.bump(m.math("ADD", fin_, m.math("MULTIPLY", gone, -1.2)), 0.0022, 0.8),
                Coat_Weight=0.55,
                Coat_Roughness=0.08,
            )
        )
    ],
)
sky()
# ---------------------------------------------------------------- rain that knows how the lens moves
cam = bpy.data.cameras.new("c")
cam.sensor_fit = "VERTICAL"
cam.angle_y = math.radians(84)
cam.clip_start = 0.01
cam.clip_end = 900
co = bpy.data.objects.new("c", cam)
C.objects.link(co)
S.camera = co
co.rotation_mode = "QUATERNION"
HZ = haze(0.0034, ((-60, 60), (-40, 150), (0, 40)))
q_ = np.random.default_rng(77)
LAY = [(3.2, 3.2, 1500), (11.0, 11.0, 7000), (44.0, 26.0, 24000)]
DR = [
    (
        q_.random((n, 3)) * [L, L, Hh],
        np.array([0.7, -1.2, -7.6]) + q_.normal(0, [0.7, 0.7, 0.9], (n, 3)),
        q_.lognormal(0, 0.35, n),
    )
    for L, Hh, n in LAY
]
rm = bpy.data.materials.new("rain")
_m = M("rainx")
at_ = _m.attr("al")
sx_ = _m.N("SeparateXYZ", {"Vector": (_m.N("UVMap", uv_map="u"), 0)})
hump = lambda c: _m.math("MULTIPLY", _m.math("MULTIPLY", c, _m.math("SUBTRACT", 1.0, c)), 4.0)
al_ = _m.math("MULTIPLY", _m.math("MULTIPLY", hump((sx_, "X")), _m.math("POWER", hump((sx_, "Y")), 0.30)), at_)
RM_ = _m.surf(
    _m.N(
        "MixShader",
        {
            0: al_,
            1: _m.N("BsdfTransparent"),
            2: _m.N(
                "MixShader",
                {
                    0: 0.55,
                    1: _m.N("BsdfTranslucent", {"Color": (1, 1, 1, 1)}),
                    2: _m.N("BsdfDiffuse", {"Color": (1, 1, 1, 1)}),
                },
            ),
        },
    )
)
RO = bpy.data.objects.new("rain", bpy.data.meshes.new("rain0"))
C.objects.link(RO)
RO.parent = co
RO.visible_shadow = RO.visible_glossy = RO.visible_diffuse = False


def pose(f):
    i = int(max(0, min(len(PP) - 2, math.floor(f))))
    k = max(0.0, min(1.0, f - i))
    return (
        Matrix.Translation(Vector(PP[i]).lerp(Vector(PP[i + 1]), k))
        @ Quaternion(PQ[i]).slerp(Quaternion(PQ[i + 1]), k).to_matrix().to_4x4()
    )


def rainat(f, sh):
    a, b = np.array(pose(f - sh / 2).inverted()), np.array(pose(f + sh / 2).inverted())
    cp = np.array(PP[int(f)])
    Vx, Uv, Al = [], [], []
    ta, tb, tm = (f - sh / 2) / FPS, (f + sh / 2) / FPS, f / FPS
    tail = V * tm
    for (L, Hh, n), (p0, vv, sz) in zip(LAY, DR):
        bx_ = np.array([L, L, Hh])
        pm = p0 + vv * tm
        rel = np.mod(pm - cp + bx_ / 2, bx_) - bx_ / 2
        w = cp + rel
        ok = w[:, 2] > 0.03
        under_ = (np.abs(w[:, 0]) < 1.24) & (w[:, 2] < RT + 1.17 + CH) & (w[:, 1] > tail) & (w[:, 1] < tail + NW * WL)
        inbox = (np.abs(w[:, 0]) < 1.22) & (np.abs(w[:, 1] - YC) < CL / 2) & (w[:, 2] < ZB + CH)
        ok &= ~under_ & ~inbox
        wa, wb = w + vv * (ta - tm), w + vv * (tb - tm)
        A3 = lambda M_, q: q @ M_[:3, :3].T + M_[:3, 3]
        qa, qb = A3(a, wa), A3(b, wb)
        zm = -(qa[:, 2] + qb[:, 2]) / 2
        near = 0.30 if L < 5 else L * 0.24
        ok &= (qa[:, 2] < -0.18) & (qb[:, 2] < -0.18) & (zm > near) & (zm < L * 0.5)
        xa, xb = qa[:, :2] / -qa[:, 2:3], qb[:, :2] / -qb[:, 2:3]
        ok &= (np.minimum(np.abs(xa), np.abs(xb))[:, 0] < 0.80) & (np.minimum(np.abs(xa), np.abs(xb))[:, 1] < 1.0)
        qa, qb, zm, sz_ = qa[ok], qb[ok], zm[ok], sz[ok]
        d = qb - qa
        ln = np.linalg.norm(d, axis=1) + 1e-6
        side = np.cross(d, (qa + qb) / 2)
        side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
        true = 0.00095 * sz_
        w_ = np.sqrt(true**2 + (zm * 0.00042) ** 2 + (0.0022 * (L < 5)) ** 2)
        d_ = d / ln[:, None] * true[:, None]
        al = np.clip(3.4 * (true / w_) * np.minimum(1.0, 0.016 / ln) * np.where(L < 5, 0.55, 1.0), 0.0015, 0.45)
        quad = np.stack(
            [
                qa - side * w_[:, None] - d_,
                qa + side * w_[:, None] - d_,
                qb + side * w_[:, None] + d_,
                qb - side * w_[:, None] + d_,
            ],
            1,
        )
        Vx.append(quad.reshape(-1, 3))
        Al.append(np.repeat(al, 4))
    v = np.concatenate(Vx)
    k = len(v) // 4
    me = bpy.data.meshes.new("rain")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(4 * k)
    me.loops.foreach_set("vertex_index", np.arange(4 * k, dtype=np.int32))
    me.polygons.add(k)
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * k, 4, dtype=np.int32))
    me.update(calc_edges=True)
    u = me.uv_layers.new(name="u")
    u.data.foreach_set("uv", np.tile(np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32), k))
    at = me.attributes.new("al", "FLOAT", "POINT")
    at.data.foreach_set("value", np.concatenate(Al).astype(np.float32))
    me.materials.append(RM_)
    old = RO.data
    RO.data = me
    bpy.data.meshes.remove(old)
    return k


SPL = None


def splashat(f):
    """drops that landed during the last four pictures: the crown grows and falls apart"""
    global SPL
    if SPL is not None:
        me = SPL.data
        bpy.data.objects.remove(SPL)
        bpy.data.meshes.remove(me)
    pts, kk = [], []
    for age in range(4):
        g = np.random.default_rng(100000 + int(f) - age)
        cp = PP[int(max(0, f - age))]
        n = 170
        r = 1.1 * 16 ** g.random(n)
        th = g.uniform(-1.15, 1.15, n)
        fw = pose(f).to_3x3() @ Vector((0, 0, -1))
        h_ = math.atan2(-fw.x, fw.y)
        x, y = cp[0] - np.sin(h_ + th) * r, cp[1] + np.cos(h_ + th) * r
        ok = np.abs(x) > 2.3
        z = np.where(ok, 0.004, 0.115)
        dry = np.abs(x) < 1.35
        keep = ~dry & (np.abs(x) < 9.0)
        pts += [(float(a), float(b_), float(c)) for a, b_, c in zip(x[keep], y[keep], z[keep])]
        kk += [age] * int(keep.sum())
    me = Mesh()
    g = np.random.default_rng(int(f))
    for p, age in zip(pts, kk):
        s_ = np.random.default_rng(int(abs(p[0] * 7919 + p[1] * 104729)))
        n = int(s_.integers(4, 9))
        H0 = float(s_.uniform(0.008, 0.034))
        ex = 0.45 + 0.5 * age
        up_ = [0.6, 1.0, 0.85, 0.3][age]
        for _ in range(n):
            a = s_.uniform(0, 6.283)
            rr = H0 * s_.uniform(0.35, 1.0) * ex
            q = Vector((p[0] + rr * math.cos(a), p[1] + rr * math.sin(a), p[2] + H0 * s_.uniform(0.2, 1.3) * up_))
            w = s_.uniform(0.0005, 0.0013)
            l = s_.uniform(0.0015, 0.0065)
            e = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 1 - 0.7 * age)).normalized() * l
            me.add(
                [
                    q - e,
                    q + Vector((w, 0, 0)),
                    q + Vector((0, w, 0)),
                    q - Vector((w, 0, 0)),
                    q - Vector((0, w, 0)),
                    q + e,
                ],
                [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)],
                0,
                True,
            )
    SPL = me.obj("splash", [WATER])
    SPL.visible_shadow = False


_w = M("water")
WATER = _w.surf(
    _w.bsdf(Base_Color=(0.95, 0.97, 1, 1), Roughness=0.04, Transmission_Weight=0.95, IOR=1.33, Specular_IOR_Level=0.5)
)
DRP = [TR(drips(0, NW * WL, 1500, sx * 1.215, RT + 1.16, f"dr{sx}")) for sx in (-1, 1)]
W4 = Matrix.Translation(RP) @ Quaternion(PJ["restq"]).to_matrix().to_4x4()
n1 = set(bpy.data.objects)
wreck(
    W4
    @ Matrix.Translation((-0.128, -0.150, -0.205))
    @ Matrix.Rotation(math.radians(31), 4, "Z")
    @ Matrix.Rotation(math.radians(-55), 4, "X")
    @ Matrix.Rotation(math.radians(-16), 4, "Y")
)
WR = [o for o in bpy.data.objects if o not in n1]
# rings on the puddles move
CLOCK = []
for mt in bpy.data.materials:
    if mt.name.startswith(("asphalt", "bed")) and mt.use_nodes:
        for nd in [
            n
            for n in mt.node_tree.nodes
            if n.bl_idname == "ShaderNodeMath"
            and n.operation == "MULTIPLY"
            and abs(n.inputs[1].default_value - 0.46) < 1e-4
            and n.inputs[0].is_linked
        ]:
            tr_ = mt.node_tree
            src_ = nd.inputs[0].links[0].from_socket
            val = tr_.nodes.new("ShaderNodeValue")
            ad = tr_.nodes.new("ShaderNodeMath")
            ad.operation = "ADD"
            fr = tr_.nodes.new("ShaderNodeMath")
            fr.operation = "FRACT"
            tr_.links.new(src_, ad.inputs[0])
            tr_.links.new(val.outputs[0], ad.inputs[1])
            tr_.links.new(ad.outputs[0], fr.inputs[0])
            tr_.links.new(fr.outputs[0], nd.inputs[0])
            CLOCK.append(val.outputs[0])


# ---------------------------------------------------------------- movement
def keys(o, path, vals):
    for i, v in vals:
        setattr(o, path, v)
        o.keyframe_insert(path, frame=i)


f0, f1 = max(0, F0 - 2), min(len(PP) - 1, F1 + 2)
keys(co, "location", [(i, Vector(PP[i])) for i in range(f0, f1 + 1)])
keys(co, "rotation_quaternion", [(i, Quaternion(PQ[i])) for i in range(f0, f1 + 1)])
keys(ROOT, "location", [(i, Vector((0, V * i / FPS, 0))) for i in (-10, len(PP) + 10)])
for o in (co, ROOT):
    for l in o.animation_data.action.layers:
        for sp in l.strips:
            for cb in sp.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = "LINEAR"
S.render.engine = "CYCLES"
cy = S.cycles
cy.samples = SPP
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
cy.max_bounces = 5
cy.diffuse_bounces = 2
cy.glossy_bounces = 3
cy.transmission_bounces = 3
cy.volume_bounces = 0
cy.transparent_max_bounces = 12
cy.sample_clamp_indirect = 3
cy.caustics_reflective = cy.caustics_refractive = False
cy.volume_step_rate = 8
cy.use_light_tree = True
S.render.use_persistent_data = True
S.render.fps = FPS
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1080, 1350, PCT
S.view_settings.view_transform = "Raw"
st = S.render.image_settings
st.file_format = "OPEN_EXR"
st.color_depth = "16"
st.color_mode = "RGB"
S.render.use_motion_blur = True
D = f"{R}work/film/{OUT}"
os.makedirs(D, exist_ok=True)
TMP = os.path.join(tempfile.gettempdir(), f"tmp_{OUT}_{os.getpid()}.exr")
print(
    "note scene",
    round(time.time() - t0, 1),
    "s, objects",
    len(S.objects),
    "lights",
    len(LG),
    "clocks",
    len(CLOCK),
    flush=True,
)
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in os.environ.get("DEV", "OPTIX CUDA").split():  # a graphics card if there is one, else the processor
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
    except Exception as e:
        print("note", kind, "not there:", e, flush=True)
        continue
    if any(d.type == kind for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == kind
        cy.device = "GPU"
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_use_gpu = True
        print("note device", kind, flush=True)
        break
for f in range(F0, F1 + 1, STEP):
    out = f"{D}/f{f:04d}.npy"
    if os.path.exists(out):
        continue
    t = time.time()
    rest = f >= REST
    S.frame_set(f)
    sh = 0.40 if f < HIT else 0.30 if rest else 0.45
    S.render.motion_blur_shutter = sh
    cy.seed = f
    y = PP[f][1]
    HZ.location.y = y
    cam.dof.use_dof = rest
    cam.dof.focus_distance = 2.4
    cam.dof.aperture_fstop = 9
    for o in LG:
        o.hide_render = not (-55 < o["y0"] - y < 135)
    for o in WR:
        o.hide_render = f < REST - 2
    for i, c in enumerate(CLOCK):
        c.default_value = (f / FPS * (2.3 + 0.4 * i)) % 1000
    for o in DRP:
        o.location.z = -((f * 0.137) % 0.30)
    k = rainat(f, sh)
    splashat(f)
    S.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(TMP)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]
    np.save(out, np.minimum(a, 60000).astype(np.float16))
    bpy.data.images.remove(im)
    print("RENDER", f, round(time.time() - t, 1), "s rain", k, "mean", round(float(a.mean()), 4), flush=True)
