# port.py: the colours of the shipping lines, lamps, masts, stacks and sky of the port. run inside the namespace of kit.py
LINES = [
    (0.026, 0.060, 0.165),
    (0.028, 0.135, 0.085),
    (0.045, 0.20, 0.33),
    (0.27, 0.035, 0.022),
    (0.30, 0.115, 0.018),
    None,
    (0.115, 0.020, 0.028),
    (0.34, 0.33, 0.30),
    (0.018, 0.085, 0.12),
    (0.36, 0.35, 0.33),
    (0.045, 0.050, 0.060),
    None,
    (0.21, 0.022, 0.026),
    (0.020, 0.045, 0.10),
    None,
    (0.33, 0.19, 0.02),
]
BLANK = [
    (0.24, 0.23, 0.20),
    (0.13, 0.055, 0.035),
    (0.055, 0.060, 0.068),
    (0.20, 0.055, 0.025),
    (0.10, 0.12, 0.12),
    (0.36, 0.35, 0.32),
    (0.018, 0.085, 0.13),
    (0.21, 0.17, 0.06),
]


def col():
    i = int(rg.choice(8, p=[0.13, 0.12, 0.10, 0.13, 0.09, 0.24, 0.11, 0.08]))
    c = np.array(LINES[i] or BLANK[rg.integers(0, 8)]) * rg.uniform(0.72, 1.15)
    return (*[float(min(1, v)) for v in c], i / 8)


def mast(x, y, h=24, aim=(0, 0, 0), e=9000, c=COLD, n=3):
    """a lamp post: heads that dazzle, and the light they give"""
    b = Mesh()
    b.cyl((x, y, 0), (x, y, h), 0.20, 16, 0, 0.10)
    hd = (Vector(aim) - Vector((x, y, h))).normalized()
    q = hd.to_track_quat("-Z", "Y").to_matrix()
    u = hd.cross(Vector((0, 0, 1))).normalized()
    for i in range(n):
        p = Vector((x, y, h)) + u * (i - (n - 1) / 2) * 0.85
        b.box(p, (0.32, 0.26, 0.07), 0, q)
        b.box(p + hd * 0.085, (0.27, 0.21, 0.012), 1, q)
    b.obj(
        "mast", [steel("post", (0.10, 0.10, 0.10), (0.24, 0.24, 0.23), k=0.1), glow("head", c, 90 if c is COLD else 70)]
    )
    lamp("SPOT", Vector((x, y, h)) + hd * 0.3, e, c, 0.5, aim, 125, 0.9)


def crane(y, x0=-8.5, x1=17.0, H=15.5, trolley=0.0, drop=6.2, with_box=True):
    """a gantry over track and lane, a container on its ropes"""
    b = Mesh()
    Yl = steel("crane", (0.30, 0.15, 0.012), (0.50, 0.27, 0.030), (0.16, 0.06, 0.02), 0.30, (0.28, 0.55))
    D = steel("craned", (0.05, 0.05, 0.05), (0.14, 0.14, 0.13), k=0.3)
    for x in (x0, x1):
        for dy in (-4.6, 4.6):
            b.box((x, y + dy, H / 2 + 0.7), (0.42, 0.55, H / 2 - 0.7))
            [b.cyl((x - 0.28, y + dy + q, 0.42), (x + 0.28, y + dy + q, 0.42), 0.42, 28, 1) for q in (-1.0, 1.0)]
            b.box((x, y + dy, 1.05), (0.36, 1.55, 0.28))
        b.box((x, y, 1.55), (0.34, 4.6, 0.34))
        b.box((x, y, H - 1.4), (0.34, 4.6, 0.42))
        b.tube([(x + 0.55, y - 4.0, 1.5), (x + 0.55, y - 4.0, H)], 0.02, 6, 1)
        b.tube([(x + 0.55, y - 3.6, 1.5), (x + 0.55, y - 3.6, H)], 0.02, 6, 1)
        [b.box((x + 0.55, y - 3.8, z), (0.012, 0.20, 0.012), 1) for z in np.arange(1.6, H, 0.3)]
    for dy in (-3.4, 3.4):
        b.box(((x0 + x1) / 2, y + dy, H + 0.55), ((x1 - x0) / 2 + 1.0, 0.42, 0.80))
        b.box(((x0 + x1) / 2, y + dy * 1.22, H + 1.4), ((x1 - x0) / 2, 0.02, 0.02), 1)
        [b.box((x, y + dy * 1.22, H + 1.9), (0.018, 0.018, 0.55), 1) for x in np.arange(x0, x1, 1.5)]
        b.box(((x0 + x1) / 2, y + dy * 1.22, H + 2.45), ((x1 - x0) / 2, 0.02, 0.02), 1)
    X = trolley
    b.box((X, y, H + 1.75), (2.0, 3.9, 0.45), 1)
    b.box((X + 2.6, y + 2.0, H - 0.9), (0.85, 1.1, 1.05), 1)
    b.box((X + 2.6, y + 0.86, H - 0.9), (0.75, 0.02, 0.70), 2)
    zs = drop + CH + 0.55
    b.box((X, y, zs), (0.20, 5.9, 0.16))
    b.box((X, y, zs + 0.35), (0.75, 1.6, 0.22))
    [b.box((X, y + q * 5.95, zs - 0.10), (1.20, 0.12, 0.12)) for q in (-1, 1)]
    [
        b.cyl((X + a * 1.13, y + q * 5.95, zs - 0.5), (X + a * 1.13, y + q * 5.95, zs), 0.05, 10, 1)
        for a in (-1, 1)
        for q in (-1, 1)
    ]
    for a in (-1, 1):
        for q in (-1, 1):
            b.cyl((X + a * 0.6, y + q * 1.35, zs + 0.5), (X + a * 1.3, y + q * 2.4, H + 1.4), 0.016, 6, 1)
    b.obj("crane", [Yl, D, glow("cabin", (0.75, 0.9, 1), 1.6)], 0.012, 2)
    if with_box:
        TRAIN.append(copy(BOX, (X, y, drop), 0.03, (0.30, 0.10, 0.018, 0.6875)))
    g = Mesh()
    for dy in (-3.9, 3.9):
        for x in np.linspace(x0 + 2.5, x1 - 2.5, 5):
            g.box((x, y + dy, H - 0.35), (0.24, 0.16, 0.03))
            lamp("SPOT", (x, y + dy, H - 0.45), 2600, (1, 0.95, 0.86), 0.25, (x, y + dy * 1.6, 0), 118, 0.85)
    g.obj("cranelamps", [glow("clamp", (1, 0.95, 0.86), 120)])


def sky(low=(0.052, 0.036, 0.024), high=(0.010, 0.011, 0.015), k=1.0):
    wd = bpy.data.worlds.new("w")
    S.world = wd
    wd.use_nodes = True
    t = wd.node_tree
    bg = t.nodes["Background"]
    tc = t.nodes.new("ShaderNodeTexCoord")
    sx = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(tc.outputs["Generated"], sx.inputs[0])
    r = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(sx.outputs["Z"], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position = 0
    e[0].color = (*low, 1)
    e[1].position = 0.55
    e[1].color = (*high, 1)
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 2.2
    n.inputs["Detail"].default_value = 6
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1, 1, 3)
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], n.inputs["Vector"])
    mr = t.nodes.new("ShaderNodeMapRange")
    mr.inputs[1].default_value = 0.3
    mr.inputs[2].default_value = 0.75
    mr.inputs[3].default_value = 0.55
    mr.inputs[4].default_value = 1.6
    t.links.new(n.outputs[0], mr.inputs[0])
    ml = t.nodes.new("ShaderNodeMix")
    ml.data_type = "RGBA"
    ml.blend_type = "MULTIPLY"
    ml.inputs[0].default_value = 1
    t.links.new(r.outputs[0], ml.inputs[6])
    t.links.new(mr.outputs[0], ml.inputs[7])
    t.links.new(ml.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = k


def haze(d=0.004, box=((-60, 60), (-40, 190), (0, 40))):
    b = Mesh()
    (a, e), (f, g), (h, i) = box
    b.box(((a + e) / 2, (f + g) / 2, (h + i) / 2), ((e - a) / 2, (g - f) / 2, (i - h) / 2))
    m = M("haze")
    m.vol(m.N("VolumeScatter", {"Color": (0.92, 0.95, 1, 1), "Density": d, "Anisotropy": 0.62}))
    o = b.obj("haze", [m.m])
    return o
