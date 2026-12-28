# materials as short scripts: N(kind, {input: value or (node, output)}, **props)
import bpy


class M:
    def __init__(s, name, disp=None):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
        if disp:
            s.m.displacement_method = disp

    def N(s, kind, inp=None, **props):
        n = s.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inp or {}).items():
            s.put(n, k, v)
        return n

    def put(s, n, k, v):
        i = n.inputs[k]
        if isinstance(v, tuple) and len(v) == 2 and hasattr(v[0], "outputs"):
            s.t.links.new(v[0].outputs[v[1]], i)
        elif hasattr(v, "outputs"):
            s.t.links.new(v.outputs[0], i)
        else:
            i.default_value = (v, v, v, 1) if i.type == "RGBA" and isinstance(v, (int, float)) else v

    def ramp(s, fac, stops, mode="LINEAR"):
        n = s.N("ValToRGB", {"Fac": fac})
        r = n.color_ramp
        r.interpolation = mode
        while len(r.elements) < len(stops):
            r.elements.new(0.5)
        for e, (p, c) in zip(r.elements, stops):
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        return n

    def g(s, p, v):
        """0 to 1 between the two values; falling when the first is the larger"""
        n = s.t.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        s.put(n, 0, p)
        s.put(n, 1, v[0])
        s.put(n, 2, v[1])
        if v[0] > v[1]:
            s.put(n, 1, v[1])
            s.put(n, 2, v[0])
            s.put(n, 3, 1.0)
            s.put(n, 4, 0.0)
        return (n, 0)

    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = mode
        s.put(n, 0, f)
        s.put(n, 6, a)
        s.put(n, 7, b)
        return (n, 2)

    def math(s, op, a, b=0.0, c=0.0):
        n = s.t.nodes.new("ShaderNodeMath")
        n.operation = op
        s.put(n, 0, a)
        s.put(n, 1, b)
        s.put(n, 2, c)
        return (n, 0)

    def noise(s, scale, detail=6.0, rough=0.6, vec=None, dist=0.0, out=0):
        n = s.N("TexNoise", {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        if vec is not None:
            s.put(n, "Vector", vec)
        return (n, out)

    def attr(s, name, out="Fac"):
        return (s.N("Attribute", attribute_name=name), out)

    def obj(s):
        return (s.N("TexCoord"), "Object")

    def bump(s, h, dist, strength=1.0, nrm=None):
        n = s.N("Bump", {"Height": h, "Distance": dist, "Strength": strength})
        if nrm is not None:
            s.put(n, "Normal", nrm)
        return (n, 0)

    def surf(s, x):
        s.put(s.out, "Surface", x)
        return s.m

    def vol(s, x):
        s.put(s.out, "Volume", x)
        return s.m

    def bsdf(s, **k):
        return s.N("BsdfPrincipled", {a.replace("_", " "): b for a, b in k.items()})
