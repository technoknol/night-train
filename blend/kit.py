# kit.py: a container port at night, piece by piece. metres; the train runs along +y, x to the right, z up. top of the rail at RT
import bpy, bmesh, os, sys, math, numpy as np
from mathutils import Matrix, Vector, noise as NZ

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(os.sep, "/") + "/"
sys.path.insert(0, R + "blend")
from mat import M

S = bpy.context.scene
C = S.collection
rg = np.random.default_rng(11)
RT = 0.30


def coll(n):
    return bpy.data.collections.new(n)


class Mesh:
    """many simple solids in one mesh, each with its material"""

    def __init__(s):
        s.v, s.f, s.m, s.sm = [], [], [], []

    def add(s, v, f, m=0, smooth=False):
        b = len(s.v)
        s.v += [tuple(map(float, p)) for p in v]
        s.f += [tuple(b + i for i in q) for q in f]
        s.m += [m] * len(f)
        s.sm += [smooth] * len(f)

    def box(s, c, h, m=0, rot=None):
        v = [Vector((x * h[0], y * h[1], z * h[2])) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        v = [(rot @ p if rot else p) + Vector(c) for p in v]
        s.add(v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)

    def cyl(s, a, b, r, n=16, m=0, r2=None, cap=True):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        r2 = r if r2 is None else r2
        T = np.linspace(0, 2 * math.pi, n, False)
        A = [a + (u * math.cos(t) + w * math.sin(t)) * r for t in T]
        B = [b + (u * math.cos(t) + w * math.sin(t)) * r2 for t in T]
        s.add(A + B, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], m, True)
        if cap:
            s.add(A + B, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], m)

    def lathe(s, c, ax, prof, n=48, m=0):
        """prof: (distance along the axis, radius)"""
        ax = Vector(ax).normalized()
        u = ax.orthogonal().normalized()
        w = ax.cross(u)
        c = Vector(c)
        v = [
            c + ax * p + (u * math.cos(t) + w * math.sin(t)) * r
            for p, r in prof
            for t in np.linspace(0, 2 * math.pi, n, False)
        ]
        s.add(
            v,
            [
                (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                for i in range(len(prof) - 1)
                for j in range(n)
            ],
            m,
            True,
        )

    def prism(s, poly, a, b, m=0):
        """a flat outline (3d points) pushed from offset a to offset b"""
        n = len(poly)
        A = [Vector(p) + Vector(a) for p in poly]
        B = [Vector(p) + Vector(b) for p in poly]
        s.add(
            A + B,
            [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
            + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)],
            m,
        )

    def tube(s, pts, r, n=10, m=0):
        P = [Vector(p) for p in pts]
        V = []
        u = None
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            u = (d.orthogonal() if u is None else (u - d * u.dot(d))).normalized()
            w = d.cross(u)
            V += [p + (u * math.cos(t) + w * math.sin(t)) * r for t in np.linspace(0, 2 * math.pi, n, False)]
        s.add(
            V,
            [
                (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                for i in range(len(P) - 1)
                for j in range(n)
            ],
            m,
            True,
        )

    def obj(s, name, mats, bevel=0, seg=1, link=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        me.polygons.foreach_set("material_index", s.m)
        me.polygons.foreach_set("use_smooth", s.sm)
        [me.materials.append(m) for m in mats]
        me.update()
        o = bpy.data.objects.new(name, me)
        (link or C).objects.link(o)
        if bevel:
            b = o.modifiers.new("b", "BEVEL")
            b.width = bevel
            b.segments = seg
            b.limit_method = "ANGLE"
            b.angle_limit = 0.6
            b.harden_normals = False
        return o


def bake(o):
    """modifiers into the mesh, so that copies share it"""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    return o


def copy(o, loc, rz=0.0, col=None, link=None):
    q = bpy.data.objects.new(o.name, o.data)
    q.location = loc
    q.rotation_euler = (0, 0, rz)
    q.color = (*(col or (1, 1, 1, 0.625)),)
    (link or C).objects.link(q)
    return q


# ---------------------------------------------------------------- materials
def drops(m, P, scale, amount):
    """rain drops sitting on a surface: height"""
    v = m.N("TexVoronoi", {"Scale": scale, "Vector": P, "Randomness": 1.0})
    w = m.N("TexWhiteNoise", {"Vector": (v, "Position")})
    r = m.math("MULTIPLY", (w, "Value"), 0.42)
    q = m.math("DIVIDE", (v, "Distance"), m.math("ADD", r, 0.02))
    return m.math(
        "MULTIPLY",
        m.math("SQRT", m.math("MAXIMUM", m.math("SUBTRACT", 1.0, m.math("MULTIPLY", q, q)), 0.0)),
        m.math("LESS_THAN", (w, "Value"), amount),
    )


def paint(name="paint", decal=True, LEN=12.192):
    """sea container: thick old paint, dents, rust out of the edges, rain running down"""
    m = M(name)
    O = m.obj()
    sx = m.N("SeparateXYZ", {"Vector": O})
    oi = m.N("ObjectInfo")
    rnd = (oi, "Random")
    sh = m.N(
        "VectorMath",
        {
            0: O,
            1: (
                m.N(
                    "CombineXYZ",
                    {
                        "X": m.math("MULTIPLY", rnd, 37.0),
                        "Y": m.math("MULTIPLY", rnd, 91.0),
                        "Z": m.math("MULTIPLY", rnd, 13.0),
                    },
                ),
                0,
            ),
        },
        operation="ADD",
    )
    Q = (sh, 0)
    big = m.noise(0.7, 6, 0.62, Q)
    mid = m.noise(4.5, 8, 0.68, Q)
    fine = m.noise(38, 6, 0.7, Q)
    st = m.noise(5.0, 7, 0.7, (m.N("Mapping", {"Vector": Q, "Scale": (3.2, 3.2, 0.16)}), 0))
    pt = (m.N("NewGeometry"), "Pointiness")
    base = (oi, "Color")
    c = m.mix(m.math("MULTIPLY", m.g(big, (0.35, 0.72)), 0.38), base, m.mix(0.55, base, (0.32, 0.31, 0.29, 1)))
    if decal:
        row = m.math("ROUND", m.math("MULTIPLY", (oi, "Alpha"), 16.0))
        side = m.math("SIGN", (sx, "X"))
        u = m.math("ADD", m.math("MULTIPLY", m.math("DIVIDE", (sx, "Y"), LEN), side), 0.5)
        v = m.math("DIVIDE", m.math("ADD", m.math("SUBTRACT", 15.0, row), m.math("DIVIDE", (sx, "Z"), 2.591)), 16.0)
        im = bpy.data.images.load(R + "work/decals.png", check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        tx = m.N("TexImage", {"Vector": (m.N("CombineXYZ", {"X": u, "Y": v}), 0)}, image=im)
        on = m.math("MULTIPLY", (tx, "Color"), m.math("GREATER_THAN", m.math("ABSOLUTE", (sx, "X")), 1.10))
        c = m.mix(m.math("MULTIPLY", on, 0.88), c, (0.62, 0.62, 0.59, 1))
    dirt = m.math("MULTIPLY", m.g(st, (0.46, 0.70)), 0.62)
    c = m.mix(dirt, c, (0.030, 0.026, 0.022, 1))
    low = m.g((sx, "Z"), (0.55, 0.0))
    c = m.mix(m.math("MULTIPLY", low, m.math("MULTIPLY", m.g(mid, (0.25, 0.7)), 0.75)), c, (0.050, 0.042, 0.034, 1))
    pa = m.N(
        "TexVoronoi",
        {"Scale": 0.55, "Vector": (m.N("Mapping", {"Vector": Q, "Scale": (1, 0.8, 1.4)}), 0), "Randomness": 1.0},
        distance="CHEBYCHEV",
    )
    pw = m.N("TexWhiteNoise", {"Vector": (pa, "Position")})
    c = m.mix(
        m.math(
            "MULTIPLY",
            m.math("LESS_THAN", (pw, "Value"), 0.16),
            m.math("MULTIPLY", m.g((pa, "Distance"), (0.36, 0.34)), 0.55),
        ),
        c,
        m.mix(0.5, base, (0.16, 0.15, 0.14, 1)),
    )
    sc = m.noise(9.0, 5, 0.75, (m.N("Mapping", {"Vector": Q, "Scale": (1, 0.10, 6.0)}), 0))
    scr = m.math("MULTIPLY", m.g(sc, (0.655, 0.70)), m.g(m.noise(0.8, 3, 0.5, Q), (0.48, 0.60)))
    c = m.mix(scr, c, m.mix(m.g(fine, (0.4, 0.6)), (0.24, 0.225, 0.20, 1), (0.12, 0.05, 0.025, 1)))
    ed = m.g(pt, (0.508, 0.535))
    rs = m.math(
        "ADD",
        m.math("MULTIPLY", ed, m.g(mid, (0.40, 0.62))),
        m.math(
            "MULTIPLY",
            m.g(m.math("ADD", m.math("MULTIPLY", mid, 0.6), m.math("MULTIPLY", fine, 0.4)), (0.605, 0.66)),
            m.g(big, (0.42, 0.62)),
        ),
    )
    run = m.math(
        "MULTIPLY",
        m.g(m.noise(7.5, 6, 0.7, (m.N("Mapping", {"Vector": Q, "Scale": (2.6, 2.6, 0.10)}), 0)), (0.60, 0.74)),
        m.math("MULTIPLY", m.g(big, (0.44, 0.66)), 0.7),
    )
    rust = m.math("MINIMUM", m.math("ADD", rs, run), 1.0)
    rc = m.ramp(fine, [(0.25, (0.028, 0.010, 0.005)), (0.5, (0.110, 0.036, 0.012)), (0.78, (0.235, 0.085, 0.026))])
    c = m.mix(rust, c, rc)
    dp = drops(m, Q, 55.0, 0.55)
    dent = m.noise(1.15, 3, 0.5, Q)
    film = m.g(m.noise(2.3, 5, 0.6, (m.N("Mapping", {"Vector": Q, "Scale": (2.4, 2.4, 0.22)}), 0)), (0.36, 0.60))
    ro = m.mix(rust, m.mix(film, (0.40, 0.40, 0.40, 1), (0.13, 0.13, 0.13, 1)), (0.62, 0.62, 0.62, 1))
    b = m.bump(dent, 0.055, 0.55)
    b = m.bump(m.math("ADD", m.math("MULTIPLY", rust, 1.0), m.math("MULTIPLY", fine, 0.5)), 0.0022, 0.9, b)
    b2 = m.bump(dp, 0.0016, 0.9, b)
    return m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=ro,
            Normal=b2,
            Specular_IOR_Level=0.5,
            Coat_Weight=m.math("MULTIPLY", film, 0.7),
            Coat_Roughness=0.07,
            Coat_Normal=b2,
        )
    )


def steel(
    name,
    dark=(0.016, 0.013, 0.011),
    light=(0.075, 0.060, 0.048),
    rust=(0.105, 0.042, 0.018),
    k=0.5,
    rough=(0.38, 0.75),
    wet=0.5,
):
    """dirty underframe steel: brake dust, grease, rust"""
    m = M(name)
    O = m.obj()
    a, f, b = m.noise(3.2, 8, 0.7, O), m.noise(45, 6, 0.72, O), m.noise(0.9, 4, 0.6, O)
    c = m.mix(m.g(a, (0.35, 0.68)), (*dark, 1), (*light, 1))
    c = m.mix(
        m.math("MULTIPLY", m.g(m.math("ADD", m.math("MULTIPLY", a, 0.5), m.math("MULTIPLY", f, 0.5)), (0.47, 0.62)), k),
        c,
        (*rust, 1),
    )
    ro = m.mix(m.g(b, (0.38, 0.62)), (rough[1],) * 3 + (1,), (rough[0],) * 3 + (1,))
    bp = m.bump(f, 0.0018, 0.8, m.bump(a, 0.006, 0.4))
    return m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=ro,
            Metallic=0.15,
            Normal=bp,
            Coat_Weight=wet,
            Coat_Roughness=0.12,
            Coat_Normal=m.bump(drops(m, O, 70.0, 0.5), 0.0012, 0.8, bp),
        )
    )


def bare(name, c=(0.52, 0.50, 0.47), ro=0.22):
    """where steel runs on steel"""
    m = M(name)
    O = m.obj()
    n = m.noise(60, 4, 0.6, (m.N("Mapping", {"Vector": O, "Scale": (1, 0.04, 1)}), 0))
    return m.surf(
        m.bsdf(
            Base_Color=(*c, 1),
            Metallic=1.0,
            Roughness=m.ramp(n, [(0.3, (ro * 0.6,) * 3), (0.7, (ro * 1.6,) * 3)]),
            Normal=m.bump(n, 0.0004, 0.5),
        )
    )


def rubber(name="rubber"):
    m = M(name)
    return m.surf(m.bsdf(Base_Color=(0.012, 0.012, 0.013, 1), Roughness=0.45, Coat_Weight=0.4, Coat_Roughness=0.15))


def stone(name="stone"):
    m = M(name)
    O = m.obj()
    at = m.attr("tone")
    n = m.noise(1.5, 7, 0.72, O)
    f = m.noise(6.5, 6, 0.75, O)
    g = m.noise(24, 4, 0.7, O)
    c0 = m.ramp(
        at,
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
    c = m.mix(m.g(n, (0.35, 0.68)), c0, m.mix(0.7, c0, (0.030, 0.019, 0.012, 1)))
    c = m.mix(m.math("MULTIPLY", m.g(g, (0.56, 0.70)), 0.40), c, (0.20, 0.185, 0.17, 1))
    c = m.mix(m.math("MULTIPLY", m.g(f, (0.52, 0.40)), 0.35), c, (0.012, 0.010, 0.009, 1))
    px = m.math("ABSOLUTE", (m.N("SeparateXYZ", {"Vector": (m.N("NewGeometry"), "Position")}), "X"))
    rd = m.math(
        "MULTIPLY",
        m.g(m.math("ABSOLUTE", m.math("SUBTRACT", px, 0.78)), (0.62, 0.06)),
        m.g(m.noise(5, 5, 0.7, (m.N("NewGeometry"), "Position")), (0.30, 0.62)),
    )
    c = m.mix(m.math("MULTIPLY", rd, 0.62), c, (0.085, 0.040, 0.020, 1))
    b0 = m.bump(g, 0.035, 0.75, m.bump(f, 0.10, 0.8, m.bump(n, 0.18, 0.5)))
    wet = m.g(m.noise(1.1, 4, 0.6, O), (0.28, 0.48))
    return m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=m.mix(wet, (0.62, 0.62, 0.62, 1), (0.30, 0.30, 0.30, 1)),
            Normal=b0,
            Coat_Weight=wet,
            Coat_Roughness=0.07,
            Coat_Normal=m.bump(f, 0.06, 0.55),
            Specular_IOR_Level=0.4,
        )
    )


def ripples(m, P, scale, k):
    """rings of falling rain on standing water: height"""
    v = m.N("TexVoronoi", {"Scale": scale, "Vector": P})
    w = m.N("TexWhiteNoise", {"Vector": (v, "Position")})
    r0 = m.math("MULTIPLY", (w, "Value"), 0.46)
    q = m.math("SUBTRACT", (v, "Distance"), r0)
    return m.math(
        "MULTIPLY",
        m.math(
            "MULTIPLY",
            m.math("SINE", m.math("MULTIPLY", q, k)),
            m.math("EXPONENT", m.math("MULTIPLY", m.math("MULTIPLY", q, q), -260.0)),
        ),
        m.math("SUBTRACT", 1.0, m.math("MULTIPLY", r0, 1.9)),
    )


def asphalt(name="asphalt", wetter=0.0):
    m = M(name)
    P = (m.N("NewGeometry"), "Position")
    big = m.noise(0.16, 5, 0.6, P)
    mid = m.noise(0.9, 7, 0.62, P)
    grain = m.noise(75, 5, 0.75, P)
    st = m.N("TexVoronoi", {"Scale": 95.0, "Vector": P})
    cr = m.N(
        "TexVoronoi",
        {"Scale": 0.55, "Vector": m.mix(0.10, P, (m.N("TexNoise", {"Scale": 1.6, "Detail": 6, "Vector": P}), "Color"))},
        feature="DISTANCE_TO_EDGE",
    )
    crack = m.math("MULTIPLY", m.g((cr, "Distance"), (0.012, 0.0)), m.g(big, (0.42, 0.60)))
    pud = m.g(
        m.math("ADD", m.math("MULTIPLY", big, 0.62), m.math("MULTIPLY", mid, 0.38)), (0.500 - wetter, 0.535 - wetter)
    )
    c = m.mix(m.g(mid, (0.3, 0.7)), (0.020, 0.020, 0.021, 1), (0.046, 0.044, 0.042, 1))
    c = m.mix(m.math("MULTIPLY", m.g((st, "Distance"), (0.42, 0.12)), 0.35), c, (0.085, 0.080, 0.074, 1))
    c = m.mix(m.math("MULTIPLY", crack, 0.9), c, (0.006, 0.006, 0.006, 1))
    c = m.mix(m.math("MULTIPLY", pud, 0.55), c, (0.012, 0.011, 0.010, 1))
    rp = m.math(
        "ADD",
        ripples(m, P, 5.0, 95.0),
        m.math("MULTIPLY", ripples(m, (m.N("Mapping", {"Vector": P, "Location": (3.3, 7.7, 0)}), 0), 8.0, 80.0), 0.7),
    )
    dry = m.math("SUBTRACT", 1.0, pud)
    hh = m.math(
        "ADD",
        m.math(
            "MULTIPLY", dry, m.math("ADD", m.math("MULTIPLY", (st, "Distance"), -0.9), m.math("MULTIPLY", grain, 0.8))
        ),
        m.math("MULTIPLY", crack, -2.5),
    )
    b = m.bump(hh, 0.0035, 0.9, m.bump(mid, 0.03, 0.25))
    b = m.bump(m.math("MULTIPLY", rp, m.math("ADD", m.math("MULTIPLY", pud, 0.9), 0.10)), 0.0045, 0.9, b)
    ro = m.mix(
        pud, m.mix(m.g(mid, (0.35, 0.65)), (0.20, 0.20, 0.20, 1), (0.40, 0.40, 0.40, 1)), (0.025, 0.025, 0.025, 1)
    )
    return m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=ro,
            Normal=b,
            Specular_IOR_Level=0.5,
            Coat_Weight=0.6,
            Coat_Roughness=m.mix(pud, (0.16, 0.16, 0.16, 1), (0.02, 0.02, 0.02, 1)),
            Coat_Normal=b,
        )
    )


def glow(name, c, k, cam=None):
    m = M(name)
    if cam is None:
        return m.surf(m.N("Emission", {"Color": (*c, 1), "Strength": k}))
    lp = m.N("LightPath")
    return m.surf(
        m.N(
            "Emission",
            {"Color": (*c, 1), "Strength": m.math("ADD", m.math("MULTIPLY", (lp, "Is Camera Ray"), cam - k), k)},
        )
    )


# ---------------------------------------------------------------- the container
CL, CW, CH = 12.192, 2.438, 2.591


def container(name="box", PAINT=None, L=CL, open_=False, seed=0):
    P = PAINT or paint()
    G = rubber()
    Z = steel("zinc", (0.16, 0.16, 0.16), (0.34, 0.34, 0.33), (0.16, 0.07, 0.03), 0.35, (0.3, 0.55))
    b = Mesh()
    hw, hl = CW / 2, L / 2
    dr = np.random.default_rng(100 + seed)
    SIDE = []

    def corr(p0, along, up, outw, length, height, pitch=0.278, dep=0.036, rows=1):
        """trapezoid sheet from p0"""
        p0, along, up, outw = map(Vector, (p0, along, up, outw))
        n = int(round(length / pitch))
        pt = length / n
        v = []
        sl = min(0.068, pt * 0.24)
        k = (pt - 2 * sl) / 2
        for i in range(n):
            for d, o in ((0, 0), (k, 0), (k + sl, -dep), (2 * k + sl, -dep)):
                v.append(p0 + along * (i * pt + d) + outw * o)
        v.append(p0 + along * length)
        q = len(v)
        i0 = len(b.v)
        b.add(
            [p + up * height * k_ / rows for k_ in range(rows + 1) for p in v],
            [
                (i + k_ * q, i + 1 + k_ * q, i + 1 + q + k_ * q, i + q + k_ * q)
                for k_ in range(rows)
                for i in range(q - 1)
            ],
            0,
        )
        SIDE.append((i0, len(b.v), outw))

    corr((hw - 0.012, -hl + 0.15, 0.15), (0, 1, 0), (0, 0, 1), (1, 0, 0), L - 0.30, CH - 0.24, rows=14)
    corr((-hw + 0.012, hl - 0.15, 0.15), (0, -1, 0), (0, 0, 1), (-1, 0, 0), L - 0.30, CH - 0.24, rows=14)
    corr((-hw + 0.08, -hl + 0.06, CH - 0.035), (0, 1, 0), (1, 0, 0), (0, 0, 1), L - 0.12, CW - 0.16, 0.209, 0.020)
    if not open_:
        corr((-hw + 0.15, -hl + 0.012, 0.15), (1, 0, 0), (0, 0, 1), (0, -1, 0), CW - 0.30, CH - 0.26, 0.250, 0.045)
    for i0, i1, o_ in SIDE[:2]:  # forklifts, other boxes, twenty years at sea
        P_ = np.array(b.v[i0:i1])
        dx = 0.010 * np.sin(P_[:, 2] / CH * math.pi) * np.sin(P_[:, 1] * dr.uniform(0.3, 0.9) + dr.uniform(0, 6))
        for _ in range(int(dr.integers(5, 12))):
            cy, cz, w_, h_, d_ = (
                dr.uniform(-hl, hl),
                dr.uniform(0.2, 2.4),
                dr.uniform(0.10, 0.55),
                dr.uniform(0.10, 0.45),
                dr.uniform(0.012, 0.055),
            )
            dx -= d_ * np.exp(-(((P_[:, 1] - cy) / w_) ** 2) - ((P_[:, 2] - cz) / h_) ** 2)
        for _ in range(int(dr.integers(1, 4))):
            cy, cz, l_ = dr.uniform(-hl, hl), dr.uniform(0.3, 1.9), dr.uniform(0.5, 1.8)
            dx -= 0.022 * np.exp(-(((P_[:, 2] - cz) / 0.07) ** 2)) * np.clip((l_ - np.abs(P_[:, 1] - cy)) / 0.15, 0, 1)
        P_[:, 0] += dx * o_[0]
        b.v[i0:i1] = [tuple(map(float, q_)) for q_ in P_]
    b.box((0, 0, 0.13), (hw - 0.05, hl - 0.05, 0.014), 1 if open_ else 0)
    for x in (-1, 1):
        b.box((x * (hw - 0.030), 0, CH - 0.062), (0.030, hl - 0.1, 0.032))
        b.box((x * (hw - 0.026), 0, 0.085), (0.026, hl - 0.1, 0.072))
        b.box((x * (hw - 0.045), 0, 0.018), (0.045, hl - 0.1, 0.006))
        for y in (-1.03, 1.03):
            b.box((x * (hw - 0.018), y, 0.078), (0.022, 0.18, 0.060), 1)
        for y in (-1, 1):
            b.box((x * (hw - 0.080), y * (hl - 0.080), CH / 2), (0.080, 0.080, CH / 2 - 0.1))
    for y in (-1, 1):
        b.box((0, y * (hl - 0.045), CH - 0.075), (hw - 0.1, 0.045, 0.055))
        b.box((0, y * (hl - 0.045), 0.075), (hw - 0.1, 0.045, 0.065))
    for i in range(int(L / 0.305)):
        b.box((0, -hl + 0.3 + i * 0.305, 0.065), (hw - 0.06, 0.022, 0.055))
    for x in (-1, 1):  # corner castings with their oval holes
        for y in (-1, 1):
            for z in (0, 1):
                c = Vector((x * (hw - 0.081), y * (hl - 0.089), 0.059 if z == 0 else CH - 0.059))
                b.box(c, (0.083, 0.091, 0.061))
                b.box(c + Vector((x * 0.0805, 0, 0)), (0.004, 0.040, 0.026), 1)
                b.box(c + Vector((0, y * 0.0885, 0)), (0.034, 0.004, 0.026), 1)
                b.box(c + Vector((0, 0, 0.058 if z else -0.058)), (0.032, 0.058, 0.005), 1)
    yd = hl - 0.035  # the doors
    if not open_:
        for x in (-1, 1):
            cx = x * (hw / 2 - 0.035)
            w = hw / 2 - 0.055
            b.box((cx, yd, CH / 2), (w, 0.020, CH / 2 - 0.14))
            b.box((cx, yd + 0.019, CH / 2), (w - 0.012, 0.004, CH / 2 - 0.150), 1)
            for zc in (0.42, 0.92, 1.42, 1.92, 2.32):
                b.box((cx, yd + 0.024, zc), (w - 0.05, 0.010, 0.19 if zc < 2.2 else 0.10))
            for xr in (0.20, 0.76):
                X = x * (0.03 + xr * (hw - 0.20))
                b.cyl((X, yd + 0.062, 0.10), (X, yd + 0.062, CH - 0.10), 0.0172, 12, 2)
                for zc in (0.135, 0.70, 1.25, 1.85, CH - 0.135):
                    b.box((X, yd + 0.050, zc), (0.045, 0.024, 0.030), 2)
                b.box((X - x * 0.15, yd + 0.080, 1.05), (0.17, 0.007, 0.017), 2)
                b.box((X - x * 0.30, yd + 0.066, 1.05), (0.035, 0.022, 0.035), 2)
            for zc in (0.30, 0.90, 1.50, 2.10, 2.36):
                b.box((x * (hw - 0.125), yd + 0.022, zc), (0.050, 0.020, 0.045))
    return bake(b.obj(name, [P, G, Z], 0.0045, 1))


# ---------------------------------------------------------------- wagon, bogie, track
def bogie():
    b = Mesh()
    zc = 0.46
    ST, BR, SP = 0, 1, 2
    for y in (-0.90, 0.90):
        for x in (-1, 1):
            c = (x * 0.7175, y, zc)
            ax = (x, 0, 0)
            b.lathe(
                c,
                ax,
                [
                    (-0.002, 0.10),
                    (-0.002, 0.19),
                    (0.014, 0.225),
                    (0.030, 0.36),
                    (0.004, 0.395),
                    (-0.032, 0.405),
                    (-0.032, 0.488),
                    (-0.022, 0.492),
                    (-0.004, 0.472),
                ],
                72,
                ST,
            )
            b.lathe(c, ax, [(-0.004, 0.472), (0.012, 0.462), (0.070, 0.4585), (0.100, 0.456)], 72, BR)
            b.lathe(
                c,
                ax,
                [
                    (0.100, 0.456),
                    (0.103, 0.448),
                    (0.103, 0.398),
                    (0.080, 0.372),
                    (0.062, 0.22),
                    (0.075, 0.11),
                    (0.075, 0.02),
                ],
                72,
                ST,
            )
        b.cyl((-0.72, y, zc), (0.72, y, zc), 0.082, 24, ST)
        for x in (-1, 1):
            b.cyl((x * 0.84, y, zc), (x * 1.10, y, zc), 0.135, 24, ST)
            b.cyl((x * 1.10, y, zc), (x * 1.128, y, zc), 0.115, 24, ST)
            [
                b.cyl(
                    (x * 1.128, y + 0.082 * math.cos(a), zc + 0.082 * math.sin(a)),
                    (x * 1.142, y + 0.082 * math.cos(a), zc + 0.082 * math.sin(a)),
                    0.013,
                    6,
                    ST,
                )
                for a in np.arange(3) * 2.094 + 0.5
            ]
            b.box((x * 0.985, y, zc + 0.10), (0.075, 0.17, 0.07), ST)
            b.box((x * 0.985, y, zc - 0.165), (0.05, 0.20, 0.022), ST)
            for dy in (-0.255, 0.255):
                P = [
                    (
                        x * 0.985 + 0.062 * math.cos(t),
                        y + dy + 0.062 * math.sin(t),
                        zc - 0.13 + 0.20 * t / (2 * math.pi * 5.5),
                    )
                    for t in np.linspace(0, 2 * math.pi * 5.5, 110)
                ]
                b.tube(P, 0.0135, 8, SP)
                b.cyl((x * 0.985, y + dy, zc - 0.155), (x * 0.985, y + dy, zc - 0.13), 0.085, 20, ST)
                b.cyl((x * 0.985, y + dy, zc + 0.07), (x * 0.985, y + dy, zc + 0.10), 0.085, 20, ST)
    prof = [
        (-1.36, 0.60),
        (-1.36, 0.72),
        (-1.18, 0.79),
        (-0.62, 0.79),
        (-0.42, 0.66),
        (-0.30, 0.60),
        (0.30, 0.60),
        (0.42, 0.66),
        (0.62, 0.79),
        (1.18, 0.79),
        (1.36, 0.72),
        (1.36, 0.60),
        (1.20, 0.565),
        (0.66, 0.565),
        (0.44, 0.40),
        (0.30, 0.34),
        (-0.30, 0.34),
        (-0.44, 0.40),
        (-0.66, 0.565),
        (-1.20, 0.565),
    ]
    for x in (-1, 1):
        b.prism([(x * 0.985, y, z) for y, z in prof], (-0.065, 0, 0), (0.065, 0, 0), ST)
        b.box((x * 0.985, 0, 0.60), (0.10, 0.30, 0.012), ST)
        b.box((x * 0.985, 0, 0.345), (0.10, 0.30, 0.012), ST)
    b.box((0, 0, 0.60), (0.95, 0.17, 0.11), ST)
    b.cyl((0, 0, 0.70), (0, 0, 0.80), 0.21, 28, ST)
    for y in (-1.33, 1.33):
        b.box((0, y, 0.66), (0.95, 0.045, 0.055), ST)
    for y, s in ((-0.90, -1), (-0.90, 1), (0.90, -1), (0.90, 1)):
        for x in (-1, 1):
            b.prism(
                [
                    (x * 0.755, y + s * (0.470 + d) * math.cos(t), zc + (0.470 + d) * math.sin(t))
                    for d, ts in ((0, np.linspace(-0.35, 0.30, 7)), (0.055, np.linspace(0.30, -0.35, 7)))
                    for t in ts
                ],
                (-0.040, 0, 0),
                (0.040, 0, 0),
                3,
            )
            b.box((x * 0.755, y + s * 0.56, zc + 0.10), (0.022, 0.022, 0.22), ST)
        b.box((0, y + s * 0.555, zc - 0.04), (0.80, 0.025, 0.040), ST)
    return bake(
        b.obj(
            "bogie",
            [
                steel("bogie"),
                bare("tread", (0.46, 0.43, 0.40), 0.20),
                steel("spring", (0.03, 0.028, 0.027), (0.10, 0.085, 0.07), k=0.3),
                steel("shoe", (0.03, 0.018, 0.012), (0.10, 0.05, 0.025), k=0.8),
            ],
            0.006,
            2,
        )
    )


WL = 13.6


def wagon():
    """a flat wagon for one long container, buffers and coupling included; length over buffers WL. its origin is on top of the rail"""
    b = Mesh()
    z0 = 1.155
    hl = WL / 2 - 0.62
    for x in (-1, 1):
        b.box((x * 0.62, 0, z0 - 0.16), (0.012, hl, 0.15))
        b.box((x * 0.62, 0, z0 - 0.012), (0.11, hl, 0.011))
        b.box((x * 0.62, 0, z0 - 0.315), (0.11, hl, 0.011))
        b.box((x * 1.16, 0, z0 - 0.10), (0.010, hl, 0.10))
        b.box((x * 1.13, 0, z0 - 0.008), (0.055, hl, 0.008))
        b.box((x * 1.13, 0, z0 - 0.20), (0.045, hl, 0.008))
    for y in np.arange(-hl + 0.3, hl, 1.12):
        b.box((0, y, z0 - 0.10), (1.14, 0.010, 0.085))
        b.box((0, y, z0 - 0.008), (1.14, 0.06, 0.008))
    for y in (-1, 1):
        b.box((0, y * hl, z0 - 0.13), (1.22, 0.035, 0.17))
        for x in (-1, 1):
            b.cyl((x * 0.875, y * hl, z0 - 0.09), (x * 0.875, y * (hl + 0.40), z0 - 0.09), 0.095, 24)
            b.cyl((x * 0.875, y * (hl + 0.36), z0 - 0.09), (x * 0.875, y * (hl + 0.56), z0 - 0.09), 0.072, 24, 1)
            b.lathe(
                (x * 0.875, y * (hl + 0.56), z0 - 0.09),
                (0, y, 0),
                [(0, 0.0), (0, 0.205), (0.020, 0.225), (0.036, 0.215), (0.052, 0.13), (0.056, 0)],
                40,
                1,
            )
        b.cyl((0, y * hl, z0 - 0.12), (0, y * (hl + 0.30), z0 - 0.12), 0.045, 16)
        b.tube(
            [
                (0, y * (hl + 0.28), z0 - 0.12),
                (0.05, y * (hl + 0.36), z0 - 0.22),
                (0, y * (hl + 0.50), z0 - 0.28),
                (-0.05, y * (hl + 0.60), z0 - 0.20),
            ],
            0.022,
            10,
        )
        for x in (-0.28, 0.30):
            b.tube(
                [
                    (x, y * hl, z0 - 0.20),
                    (x, y * (hl + 0.16), z0 - 0.24),
                    (x * 0.9, y * (hl + 0.30), z0 - 0.46),
                    (x * 0.7, y * (hl + 0.52), z0 - 0.50),
                ],
                0.020,
                10,
                2,
            )
        for x in (-1, 1):
            b.tube(
                [
                    (x * 1.12, y * (hl - 0.02), z0 - 0.28),
                    (x * 1.12, y * (hl - 0.02), z0 - 0.62),
                    (x * 0.86, y * (hl - 0.02), z0 - 0.62),
                ],
                0.016,
                8,
                3,
            )
            b.box((x * 1.05, y * (hl - 0.75), z0 - 0.02), (0.09, 0.09, 0.03))
            b.box((x * 1.03, y * 6.0, z0 + 0.012), (0.055, 0.055, 0.028))
    dome = lambda c_, y_, l_, r_: b.lathe(
        (c_, y_, z0 - 0.42),
        (0, 1, 0),
        [
            (-0.055, 0.0),
            (-0.05, r_ * 0.45),
            (-0.03, r_ * 0.80),
            (0, r_),
            (l_, r_),
            (l_ + 0.03, r_ * 0.80),
            (l_ + 0.05, r_ * 0.45),
            (l_ + 0.055, 0),
        ],
        30,
        0,
    )
    dome(-0.2, -1.0, 1.15, 0.165)
    dome(0.35, 0.8, 0.50, 0.125)
    [
        b.lathe((-0.2, y_, z0 - 0.42), (0, 1, 0), [(0, 0.166), (0, 0.174), (0.035, 0.174), (0.035, 0.166)], 28, 0)
        for y_ in (-0.80, -0.10)
    ]
    [b.box((-0.2 + e * 0.175, y_, z0 - 0.30), (0.006, 0.020, 0.14)) for e in (-1, 1) for y_ in (-0.78, -0.08)]
    for x_, z_, r_ in (
        (-0.48, 0.36, 0.014),
        (-0.52, 0.33, 0.010),
        (0.50, 0.30, 0.012),
        (0.12, 0.37, 0.009),
        (0.08, 0.345, 0.009),
    ):
        b.tube(
            [
                (x_ + 0.012 * math.sin(y_ * 1.7 + x_ * 9), y_, z0 - z_ - 0.008 * abs(math.sin(y_ * 1.4)))
                for y_ in np.arange(-hl + 0.2, hl, 0.55)
            ],
            r_,
            8,
        )
    for s_ in (-1, 1):
        b.tube([(0.0, s_ * 0.3, z0 - 0.47), (0.02, s_ * 1.6, z0 - 0.50), (0, s_ * 3.0, z0 - 0.56)], 0.017, 10)
        b.box((0, s_ * 1.0, z0 - 0.47), (0.30, 0.022, 0.012), 0, Matrix.Rotation(s_ * 0.3, 3, "Z"))
        b.box((0, s_ * 2.3, z0 - 0.50), (0.022, 0.10, 0.030))
        b.tube(
            [
                (-0.2, s_ * 0.2 - 0.4, z0 - 0.60),
                (-0.05, s_ * 0.7 - 0.3, z0 - 0.64),
                (0.1, s_ * 1.3, z0 - 0.55),
                (0.12, s_ * 1.9, z0 - 0.37),
            ],
            0.013,
            8,
            2,
        )
        b.tube(
            [
                (0.45, s_ * 2.6, z0 - 0.33),
                (0.52, s_ * 2.9, z0 - 0.52),
                (0.66, s_ * 3.15, z0 - 0.50),
                (0.70, s_ * 3.3, z0 - 0.34),
            ],
            0.012,
            8,
            2,
        )
        for q_ in range(9):
            b.box((s_ * 0.62, -2.2 + q_ * 0.55, z0 - 0.17), (0.030, 0.008, 0.135))
            b.cyl((s_ * 0.632, -2.35 + q_ * 0.55, z0 - 0.06), (s_ * 0.642, -2.35 + q_ * 0.55, z0 - 0.06), 0.014, 6)
    b.box((0, 2.2, z0 - 0.33), (0.35, 0.28, 0.10))
    b.tube([(0.45, -hl, z0 - 0.34), (0.45, hl, z0 - 0.34)], 0.017, 8)
    b.box((1.185, 1.4, z0 - 0.10), (0.012, 0.42, 0.085), 4)
    b.box((-1.185, -1.4, z0 - 0.10), (0.012, 0.42, 0.085), 4)
    return bake(
        b.obj(
            "wagon",
            [
                steel("frame", (0.030, 0.022, 0.018), (0.085, 0.050, 0.036), k=0.55),
                steel("buffer", (0.025, 0.024, 0.023), (0.14, 0.13, 0.12), k=0.35, rough=(0.22, 0.5)),
                rubber("hose"),
                steel("yellow", (0.30, 0.20, 0.02), (0.55, 0.38, 0.04), k=0.35),
                steel("plate", (0.30, 0.30, 0.29), (0.48, 0.48, 0.46), k=0.2),
            ],
            0.005,
            1,
        )
    )


def rail(y0, y1, x0=0.0):
    p = [
        (-0.075, 0),
        (0.075, 0),
        (0.075, 0.012),
        (0.022, 0.030),
        (0.0085, 0.045),
        (0.0085, 0.118),
        (0.018, 0.130),
        (0.036, 0.138),
        (0.036, 0.160),
        (0.028, 0.170),
        (0.012, 0.1725),
        (-0.012, 0.1725),
        (-0.028, 0.170),
        (-0.036, 0.160),
        (-0.036, 0.138),
        (-0.018, 0.130),
        (-0.0085, 0.118),
        (-0.0085, 0.045),
        (-0.022, 0.030),
        (-0.075, 0.012),
    ]
    b = Mesh()
    n = len(p)
    top = {8, 9, 10, 11, 12}
    for x in (-1, 1):
        X = x0 + x * 0.7535
        v = [(X + a, y0, RT - 0.1725 + z) for a, z in p] + [(X + a, y1, RT - 0.1725 + z) for a, z in p]
        for i in range(n):
            b.add([v[i], v[i + n], v[(i + 1) % n + n], v[(i + 1) % n]], [(0, 1, 2, 3)], 1 if i in top else 0)
    return b.obj(
        "rail",
        [
            steel("railside", (0.045, 0.022, 0.013), (0.12, 0.055, 0.028), (0.16, 0.065, 0.025), 0.8, (0.45, 0.8), 0.4),
            bare("railtop", (0.60, 0.58, 0.55), 0.13),
        ],
    )


def sleeper():
    b = Mesh()
    b.prism(
        [
            (-1.30, 0, 0),
            (-1.30, 0, 0.10),
            (-1.24, 0, 0.13),
            (-0.42, 0, 0.13),
            (-0.34, 0, 0.105),
            (0.34, 0, 0.105),
            (0.42, 0, 0.13),
            (1.24, 0, 0.13),
            (1.30, 0, 0.10),
            (1.30, 0, 0),
        ],
        (0, -0.13, 0),
        (0, 0.13, 0),
        0,
    )
    for x in (-1, 1):
        for s in (-1, 1):
            X = x * 0.7535 + s * 0.115
            b.box((X, 0, 0.142), (0.040, 0.062, 0.012), 1)
            b.cyl((X, 0, 0.15), (X, 0, 0.186), 0.017, 6, 1)
            b.tube(
                [
                    (X + s * 0.012, -0.05, 0.150),
                    (X + s * 0.018, -0.045, 0.172),
                    (X - s * 0.03, -0.030, 0.166),
                    (X - s * 0.03, 0.030, 0.166),
                    (X + s * 0.018, 0.045, 0.172),
                    (X + s * 0.012, 0.05, 0.150),
                ],
                0.0075,
                8,
                1,
            )
    m = M("concrete")
    O = m.obj()
    P_ = (m.N("NewGeometry"), "Position")
    a_, f_, g_ = m.noise(4, 7, 0.7, P_), m.noise(38, 6, 0.75, P_), m.noise(170, 4, 0.7, P_)
    c = m.mix(m.g(a_, (0.32, 0.66)), (0.040, 0.034, 0.029, 1), (0.125, 0.112, 0.096, 1))
    c = m.mix(m.math("MULTIPLY", m.g(f_, (0.50, 0.66)), 0.6), c, (0.030, 0.022, 0.017, 1))
    c = m.mix(m.math("MULTIPLY", m.g(g_, (0.58, 0.68)), 0.55), c, (0.20, 0.185, 0.165, 1))
    cm = m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=0.55,
            Coat_Weight=m.math("MULTIPLY", m.g(a_, (0.4, 0.6)), 0.7),
            Coat_Roughness=0.14,
            Normal=m.bump(g_, 0.0022, 0.9, m.bump(f_, 0.006, 0.8)),
        )
    )
    return bake(b.obj("sleeper", [cm, steel("clip", (0.05, 0.03, 0.02), (0.13, 0.07, 0.04), k=0.8)], 0.004, 1))


def sleepers(s, y0, y1, x0=0.0):
    return [copy(s, (x0, y, RT - 0.1725 - 0.13)) for y in np.arange(y0, y1, 0.6)]


def scatter(pts, rot, scale, tone, protos, name="ballast"):
    """copies of a few stones on many points"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in pts], [], [])
    for n, t, a in (
        ("rot", "FLOAT_VECTOR", np.asarray(rot, np.float32)),
        ("scl", "FLOAT", np.asarray(scale, np.float32)),
        ("tone", "FLOAT", np.asarray(tone, np.float32)),
        ("ix", "INT", rg.integers(0, len(protos), len(pts)).astype(np.int32)),
    ):
        at = me.attributes.new(n, t, "POINT")
        at.data.foreach_set("vector" if t == "FLOAT_VECTOR" else "value", a.ravel())
    o = bpy.data.objects.new(name, me)
    C.objects.link(o)
    pc = bpy.data.collections.get("protos") or coll("protos")
    for p in protos:
        if p.name not in pc.objects:
            [c.objects.unlink(p) for c in list(p.users_collection)]
            pc.objects.link(p)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nn, lk = g.nodes.new, g.links.new
    gi, go, ip, ci = (
        nn("NodeGroupInput"),
        nn("NodeGroupOutput"),
        nn("GeometryNodeInstanceOnPoints"),
        nn("GeometryNodeCollectionInfo"),
    )
    ci.inputs["Collection"].default_value = pc
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True

    def at(n, t):
        q = nn("GeometryNodeInputNamedAttribute")
        q.data_type = t
        q.inputs["Name"].default_value = n
        return q.outputs["Attribute"]

    e = nn("FunctionNodeEulerToRotation")
    lk(at("rot", "FLOAT_VECTOR"), e.inputs[0])
    lk(gi.outputs[0], ip.inputs["Points"])
    lk(ci.outputs[0], ip.inputs["Instance"])
    ip.inputs["Pick Instance"].default_value = True
    lk(at("ix", "INT"), ip.inputs["Instance Index"])
    lk(e.outputs[0], ip.inputs["Rotation"])
    lk(at("scl", "FLOAT"), ip.inputs["Scale"])
    lk(ip.outputs[0], go.inputs[0])
    o.modifiers.new("g", "NODES").node_group = g
    return o


def stones(k=8, sub=4, mats=None):
    o = []
    for i in range(k):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        cut = [(Vector(rg.normal(size=3)).normalized(), rg.uniform(0.55, 0.85)) for _ in range(int(rg.integers(6, 13)))]
        sq = Vector(rg.uniform(0.50, 1.25, 3))
        for v in bm.verts:
            p = v.co.copy()
            for n, d in cut:
                e = p.dot(n) - d
                p = p - n * max(0, e) * 0.96
            p *= (
                1
                + 0.085 * NZ.noise(p * 2.0 + Vector((i * 9, 0, 0)))
                + 0.045 * NZ.noise(p * 5.5 + Vector((0, i * 5, 0)))
                + 0.022 * NZ.noise(p * 13 + Vector((0, 0, i * 7)))
            )
            v.co = Vector((p.x * sq.x, p.y * sq.y, p.z * sq.z))
        me = bpy.data.meshes.new(f"st{i}")
        bm.to_mesh(me)
        bm.free()
        at = me.attributes.new("tone", "FLOAT", "POINT")
        at.data.foreach_set("value", np.full(len(me.vertices), i / max(1, k - 1), np.float32))
        me.materials.append(mats)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(24))
        q = bpy.data.objects.new(f"st{i}", me)
        C.objects.link(q)
        o.append(q)
    return o


def ballast(y0, y1, dens, protos, x0=-2.1, x1=2.1, name="ballast", cx=0.0):
    n = int((y1 - y0) * (x1 - x0) * dens)
    x, y = rg.uniform(x0, x1, n), rg.uniform(y0, y1, n)
    sh = np.clip((np.abs(x) - 1.45) / 0.75, 0, 1)
    z = (RT - 0.1725 - 0.035) * (1 - sh**1.3) + rg.normal(0, 0.010, n) + 0.012
    on = (np.abs((y % 0.6) - 0.3) > 0.165) & (np.abs(x) < 1.3)
    z = np.where(on, np.where(rg.random(n) < 0.10, z + 0.018, z - 0.05), z)
    rl = np.abs(np.abs(x) - 0.7535) < 0.085
    z = np.where(rl, z - 0.045, z)
    s = np.where(
        rg.random(n) < 0.55,
        rg.lognormal(math.log(0.012), 0.45, n).clip(0.004, 0.024),
        rg.lognormal(math.log(0.025), 0.30, n).clip(0.014, 0.046),
    )
    z = z - np.where(s < 0.013, 0.012, 0)
    return scatter(np.column_stack([x + cx, y, z]), rg.uniform(0, 6.28, (n, 3)), s, rg.random(n), protos, name)


def ground(x0, x1, y0, y1, z=0.0, mat=None):
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new("ground", me)
    C.objects.link(o)
    return o


def lamp(kind, loc, e, col, size=0.2, aim=None, spot=None, blend=0.5, sy=None):
    l = bpy.data.lights.new("l", kind)
    l.energy = e
    l.color = col
    o = bpy.data.objects.new("l", l)
    o.location = loc
    C.objects.link(o)
    if aim is not None:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if kind == "SPOT":
        l.spot_size = math.radians(spot)
        l.spot_blend = blend
        l.shadow_soft_size = size
    elif kind == "POINT":
        l.shadow_soft_size = size
    elif kind == "AREA":
        l.shape = "RECTANGLE"
        l.size = size
        l.size_y = sy or size
    return o


COLD, WARM, AMBER = (0.80, 0.90, 1.0), (1.0, 0.56, 0.20), (1.0, 0.42, 0.06)


def wreck(M4):
    """one arm of the drone with its motor and a broken propeller, set by a matrix; x along the arm"""
    b = Mesh()
    W_ = lambda x, y, z: M4 @ Vector((x, y, z))
    n0 = len(b.v)
    b.box((0, 0, 0), (0.075, 0.0085, 0.0024), 0)
    b.cyl((0.066, 0, 0.002), (0.066, 0, 0.006), 0.0145, 28, 1)
    b.cyl((0.066, 0, 0.007), (0.066, 0, 0.021), 0.0148, 32, 2)
    b.cyl((0.066, 0, 0.021), (0.066, 0, 0.0225), 0.0120, 28, 1)
    [
        b.cyl(
            (0.066 + 0.0105 * math.cos(t), 0.0105 * math.sin(t), 0.0225),
            (0.066 + 0.0105 * math.cos(t), 0.0105 * math.sin(t), 0.0229),
            0.0022,
            10,
            1,
        )
        for t in np.arange(8) * 0.785
    ]
    b.cyl((0.066, 0, 0.0225), (0.066, 0, 0.034), 0.0025, 12, 3)
    b.cyl((0.066, 0, 0.0285), (0.066, 0, 0.0325), 0.0052, 6, 3)
    b.cyl((0.066, 0, 0.0228), (0.066, 0, 0.0288), 0.0068, 20, 4)
    for k, (t0, L_) in enumerate(((1.25, 0.062), (3.35, 0.027), (5.45, 0.062))):
        nS, nC = 16, 7
        V, Fc = [], []
        jag = rg.normal(0, 0.0016, nC)
        for i in range(nS + 1):
            u = i / nS
            rr = 0.006 + L_ * u
            ch = 0.0085 + 0.0055 * math.sin(min(1, u * L_ / 0.062) * math.pi * 0.85)
            tw = 0.62 - 0.45 * u * L_ / 0.062
            dz = 0.0035 * u * u * (1 if k != 1 else -1)
            for j in range(nC):
                e = (j / (nC - 1) - 0.5) * ch
                q = (
                    rr + (jag[j] if i == nS and k == 1 else 0),
                    e * math.cos(tw),
                    0.0258 + e * math.sin(tw) + dz + 0.0011 * (1 - (2 * j / (nC - 1) - 1) ** 2),
                )
                V.append(
                    (0.066 + q[0] * math.cos(t0) - q[1] * math.sin(t0), q[0] * math.sin(t0) + q[1] * math.cos(t0), q[2])
                )
        for i in range(nS):
            for j in range(nC - 1):
                Fc.append((i * nC + j, i * nC + j + 1, (i + 1) * nC + j + 1, (i + 1) * nC + j))
        b.add(V, Fc, 4, True)
    for q, c in ((0, 5), (1, 6), (2, 7)):  # three thin wires, not quite tidy, under a piece of tape
        y0 = (q - 1) * 0.0021
        P = [
            (
                x,
                y0 * (1 + 0.5 * math.sin(x * 90 + q * 2)) + 0.0009 * math.sin(x * 170 + q * 4),
                0.0034 + 0.0011 * abs(math.sin(x * 60 + q * 1.7)),
            )
            for x in np.linspace(-0.075, 0.046, 34)
        ] + [(0.050, y0 * 1.6, 0.0062), (0.0535, y0 * 1.9, 0.0088)]
        b.tube(P, 0.00068, 8, c)
    b.box((0.008, 0, 0.0041), (0.013, 0.0089, 0.0009), 8)
    b.box((-0.040, 0, 0.0041), (0.006, 0.0089, 0.0009), 8)
    b.box((0.008, 0, -0.0032), (0.013, 0.0089, 0.0006), 8)
    [b.cyl((x, 0.0052 * e, 0.0024), (x, 0.0052 * e, 0.0041), 0.0017, 10, 3) for x in (-0.066, -0.056) for e in (-1, 1)]
    b.v = [tuple(M4 @ Vector(p)) for p in b.v]
    m = M("carbon")
    O = (m.N("NewGeometry"), "Position")
    w = m.N("TexChecker", {"Scale": 420.0, "Vector": O})
    cf = m.surf(
        m.bsdf(
            Base_Color=m.mix((w, "Fac"), (0.014, 0.014, 0.015, 1), (0.050, 0.050, 0.053, 1)),
            Roughness=0.36,
            Coat_Weight=0.8,
            Coat_Roughness=0.06,
        )
    )

    def pl(n_, c, ro=0.35, me=0.0, tr=0.0, mud=0.55):
        q = M(n_)
        P = (q.N("NewGeometry"), "Position")
        a_ = q.noise(95, 6, 0.7, P)
        f_ = q.noise(520, 4, 0.75, P)
        sc = q.noise(260, 3, 0.6, (q.N("Mapping", {"Vector": P, "Scale": (1, 0.12, 0.4)}), 0))
        k_ = q.math(
            "MULTIPLY", q.g(q.math("ADD", q.math("MULTIPLY", a_, 0.7), q.math("MULTIPLY", f_, 0.3)), (0.50, 0.64)), mud
        )
        cc = q.mix(k_, (*c, 1), (0.030, 0.024, 0.019, 1))
        cc = q.mix(q.math("MULTIPLY", q.g(sc, (0.66, 0.74)), 0.5), cc, tuple(min(1, x * 0.6 + 0.28) for x in c) + (1,))
        dr = drops(q, P, 330.0, 0.42)
        bp = q.bump(dr, 0.0007, 0.9, q.bump(f_, 0.0002, 0.5))
        return q.surf(
            q.bsdf(
                Base_Color=cc,
                Roughness=q.mix(k_, (ro,) * 3 + (1,), (0.7, 0.7, 0.7, 1)),
                Metallic=me,
                Transmission_Weight=tr,
                Normal=bp,
                Coat_Weight=0.5,
                Coat_Roughness=0.07,
                Coat_Normal=bp,
            )
        )

    o = b.obj(
        "wreck",
        [
            cf,
            pl("alu", (0.045, 0.045, 0.05), 0.3, 0.9),
            pl("bell", (0.40, 0.035, 0.030), 0.26, 0.9),
            pl("nut", (0.55, 0.55, 0.56), 0.25, 1.0),
            pl("prop", (0.80, 0.15, 0.012), 0.24, 0, 0.35, 0.42),
            pl("wr", (0.26, 0.012, 0.012), 0.5),
            pl("wb", (0.012, 0.012, 0.013), 0.5),
            pl("wy", (0.30, 0.19, 0.015), 0.5),
            pl("tape", (0.014, 0.014, 0.015), 0.55),
        ],
    )
    s_ = o.modifiers.new("s", "SOLIDIFY")
    s_.thickness = 0.0008
    s_.offset = 0
    return o


def bedding(y0, y1, x0=-2.2, x1=2.2):
    """what lies between and under the stones: wet grit, soot, rust dust"""
    m = M("bedding")
    P = (m.N("NewGeometry"), "Position")
    a, f, g = m.noise(3, 7, 0.7, P), m.noise(60, 6, 0.75, P), m.noise(260, 4, 0.7, P)
    c = m.mix(m.g(a, (0.35, 0.65)), (0.018, 0.015, 0.013, 1), (0.055, 0.042, 0.032, 1))
    c = m.mix(m.math("MULTIPLY", m.g(g, (0.52, 0.66)), 0.5), c, (0.13, 0.115, 0.10, 1))
    mt = m.surf(
        m.bsdf(
            Base_Color=c,
            Roughness=0.55,
            Normal=m.bump(g, 0.004, 0.9, m.bump(f, 0.015, 0.9)),
            Coat_Weight=0.5,
            Coat_Roughness=0.2,
        )
    )
    zt = RT - 0.1725 - 0.062
    b = Mesh()
    P_ = [(-2.25, -0.03), (-1.45, zt), (1.45, zt), (2.25, -0.03)]
    [
        b.add(
            [
                (P_[i][0], y0, P_[i][1]),
                (P_[i + 1][0], y0, P_[i + 1][1]),
                (P_[i + 1][0], y1, P_[i + 1][1]),
                (P_[i][0], y1, P_[i][1]),
            ],
            [(0, 1, 2, 3)],
        )
        for i in range(3)
    ]
    return b.obj("bedding", [mt])


def splashes(pts, k=1.0, name="splash"):
    """where a drop has just landed: a little crown of water, thrown up and already falling apart"""
    b = Mesh()
    for p in pts:
        n = int(rg.integers(5, 11))
        h = float(rg.uniform(0.006, 0.030)) * k
        for i in range(n):
            t = rg.uniform(0, 6.283)
            r = h * rg.uniform(0.35, 1.0)
            z = h * rg.uniform(0.15, 1.25)
            q = Vector(p) + Vector((r * math.cos(t), r * math.sin(t), z))
            d = Vector((math.cos(t) * 0.6, math.sin(t) * 0.6, rg.uniform(0.1, 1.1))).normalized()
            l = rg.uniform(0.0015, 0.0075) * k
            w = rg.uniform(0.0004, 0.0011) * k
            u = d.orthogonal().normalized() * w
            v = d.cross(u).normalized() * w
            b.add(
                [q - d * l, q + u, q + v, q - u, q - v, q + d * l],
                [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)],
                0,
                True,
            )
    m = M("water")
    o = b.obj(
        name,
        [
            m.surf(
                m.bsdf(
                    Base_Color=(0.95, 0.97, 1, 1),
                    Roughness=0.04,
                    Transmission_Weight=0.95,
                    IOR=1.33,
                    Specular_IOR_Level=0.5,
                )
            )
        ],
    )
    o.visible_shadow = False
    return o


def drips(y0, y1, n, x, z, name="drips"):
    """water that runs off the train: strings of drops under an edge"""
    b = Mesh()
    for i in range(n):
        y = rg.uniform(y0, y1)
        zz = z
        for j in range(int(rg.integers(1, 6))):
            zz -= rg.uniform(0.05, 0.45)
            l = rg.uniform(0.012, 0.055) * (1 + (z - zz))
            w = rg.uniform(0.0009, 0.0019)
            q = Vector((x + rg.normal(0, 0.012), y + rg.normal(0, 0.01), zz))
            b.add(
                [
                    q + Vector((0, 0, l)),
                    q + Vector((w, 0, 0)),
                    q + Vector((0, w, 0)),
                    q - Vector((w, 0, 0)),
                    q - Vector((0, w, 0)),
                    q - Vector((0, 0, w * 1.6)),
                ],
                [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)],
                0,
                True,
            )
    o = b.obj(name, [bpy.data.materials.get("water") or M("water2").surf(M("w3").bsdf(Roughness=0.05))])
    o.visible_shadow = False
    return o
