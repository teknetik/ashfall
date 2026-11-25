"""Procedural Cycles materials for the Anchor device. They are the source the maps are baked from (bake_textures.py)
and are also used directly for the pre-bake review renders.

Each procedural material exposes its channels through named nodes so the baker can wire any of them into an Emission
shader: "OUT_base" (colour), "OUT_rough", "OUT_metal" (values) and the Principled BSDF "BSDF" whose Normal input
carries the bump. The face attribute "kind" (written by build_device.py) selects the sub-material.
Revision 2: blackened steel and polymer at sRGB 38-53, bare steel only on worn outside edges, soft cavity dust (no
lighting in the albedo), ribbed webbing with bound ends and low-contrast stitches, painted labels.
"""
import math

import bpy

# kind ids, see build_device.py
STEEL, ANOD, POLY, BRIGHT = 0, 1, 2, 3
WEB, STRAP, STRIPE = 10, 11, 12

# linear base colour, metallic, roughness. A dark metal reflects only its base colour, so blackened steel modelled as
# metallic 0.85 at 0.021 reflected less than the polymer beside it and read as dead black plastic: the oxide coat is
# half dielectric here (satin sheen), the anodising is a dark blue-grey metal, the polymer is the darkest and mattest.
METAL_KINDS = {
    STEEL: ((0.036, 0.036, 0.039), 0.50, 0.42),   # blackened steel, about sRGB 53
    ANOD: ((0.060, 0.068, 0.084), 1.00, 0.36),    # dark anodised aluminium, about sRGB 70/74/82
    POLY: ((0.020, 0.018, 0.016), 0.00, 0.80),    # matte polymer, about sRGB 38
    BRIGHT: ((0.30, 0.30, 0.29), 1.00, 0.33),     # fasteners, pins, latch
}
WORN_STEEL = ((0.34, 0.33, 0.31), 1.0, 0.27)      # bare steel showing through on convex edges
RUBBED_STEEL = ((0.105, 0.105, 0.108), 0.9, 0.34)  # the thinned oxide beside a worn edge
WORN_POLY = ((0.050, 0.047, 0.043), 0.0, 0.58)    # scuffed polymer: lighter and a little smoother
WEB_KINDS = {
    WEB: (0.030, 0.027, 0.019),     # olive-brown nylon, about sRGB 48/46/39
    STRAP: (0.021, 0.020, 0.016),   # darker cross straps, about sRGB 40
    STRIPE: (0.24, 0.075, 0.018),   # muted orange
}
DUST = (0.13, 0.105, 0.075)
EMISSIVE = {  # review values (KHR_materials_emissive_strength); code drives them in the game
    "AnchorGlowCyan": ((0.20, 0.80, 1.0), 6.0),
    "AnchorLampAmber": ((1.0, 0.30, 0.0), 8.0),
    "AnchorScreenMark": ((0.30, 0.88, 1.0), 5.0),
    "AnchorEmitter": ((0.35, 0.90, 1.0), 10.0),
}
# stitch rows (mm from the wrist joint): sleeve edges and both edges of each cross strap
STITCH_LINES_MM = (3.6, 118.0, 102.9, 108.3, 113.7, 119.1)


class NB:
    """Tiny node-building helper."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.x = 0

    def n(self, kind, name=None, **props):
        node = self.nt.nodes.new(kind)
        if name:
            node.name = name
            node.label = name
        for k, v in props.items():
            setattr(node, k, v)
        node.location = (self.x, 0)
        self.x += 40
        return node

    def link(self, a, b):
        self.nt.links.new(a, b)

    def val(self, v):
        node = self.n("ShaderNodeValue")
        node.outputs[0].default_value = v
        return node.outputs[0]

    def math(self, op, a, b=None, clamp=False):
        node = self.n("ShaderNodeMath", operation=op)
        node.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                node.inputs[i].default_value = x
            else:
                self.link(x, node.inputs[i])
        return node.outputs[0]

    def mixc(self, fac, a, b):
        node = self.n("ShaderNodeMix", data_type="RGBA")
        ins = [s for s in node.inputs if s.type == "RGBA"]
        for sock, x in ((node.inputs[0], fac), (ins[0], a), (ins[1], b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            elif isinstance(x, tuple):
                sock.default_value = (*x, 1.0)
            else:
                self.link(x, sock)
        return [s for s in node.outputs if s.type == "RGBA"][0]

    def mixf(self, fac, a, b):
        node = self.n("ShaderNodeMix", data_type="FLOAT")
        ins = [s for s in node.inputs if s.type == "VALUE"]  # factor, A, B
        for sock, x in zip(ins, (fac, a, b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            else:
                self.link(x, sock)
        return [s for s in node.outputs if s.type == "VALUE"][0]

    def maprange(self, x, a, b, c=0.0, d=1.0):
        node = self.n("ShaderNodeMapRange")
        self.link(x, node.inputs[0])
        node.inputs[1].default_value = a
        node.inputs[2].default_value = b
        node.inputs[3].default_value = c
        node.inputs[4].default_value = d
        node.clamp = True
        return node.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.5, dist=0.0, out="Fac"):
        node = self.n("ShaderNodeTexNoise")
        node.noise_dimensions = "3D"
        if vec is not None:
            self.link(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        node.inputs["Distortion"].default_value = dist
        return node.outputs[out]

    def mask_eq(self, x, k):
        d = self.math("SUBTRACT", x, float(k))
        d = self.math("ABSOLUTE", d)
        return self.math("LESS_THAN", d, 0.5)

    def output_value(self, name, sock):
        node = self.n("ShaderNodeMath", name=name, operation="ADD")
        self.link(sock, node.inputs[0])
        node.inputs[1].default_value = 0.0
        return node.outputs[0]

    def output_color(self, name, sock):
        node = self.n("ShaderNodeMix", name=name, data_type="RGBA")
        node.inputs[0].default_value = 0.0
        ins = [s for s in node.inputs if s.type == "RGBA"]
        self.link(sock, ins[0])
        return [s for s in node.outputs if s.type == "RGBA"][0]


def _fresh(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def _finish(b, base, rough, metal, normal):
    bsdf = b.n("ShaderNodeBsdfPrincipled", name="BSDF")
    out = b.n("ShaderNodeOutputMaterial", name="Output")
    b.link(b.output_color("OUT_base", base), bsdf.inputs["Base Color"])
    b.link(b.output_value("OUT_rough", rough), bsdf.inputs["Roughness"])
    b.link(b.output_value("OUT_metal", metal), bsdf.inputs["Metallic"])
    if normal is not None:
        b.link(normal, bsdf.inputs["Normal"])
    b.link(bsdf.outputs[0], out.inputs["Surface"])
    return bsdf


def _sep(b, v):
    s = b.n("ShaderNodeSeparateXYZ")
    b.link(v, s.inputs[0])
    return s.outputs["X"], s.outputs["Y"], s.outputs["Z"]


def edge_and_cavity(b, edge_radius=0.0012, ao_dist=0.0018):
    """Masks from the geometry: `edge` a soft band about 1 mm wide round every rounded edge (Bevel node), `tip` only
    the last 0.3 mm of it, `convex` 1 on outside edges and 0 in inside corners (short AO), `cav` a soft cavity value
    used only to place dust, so no lighting ends up in the albedo."""
    geo = b.n("ShaderNodeNewGeometry")
    bev = b.n("ShaderNodeBevel")
    bev.samples = 12
    bev.inputs["Radius"].default_value = edge_radius
    dot = b.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(bev.outputs["Normal"], dot.inputs[0])
    b.link(geo.outputs["Normal"], dot.inputs[1])
    raw = b.math("SUBTRACT", 1.0, dot.outputs["Value"])
    edge = b.maprange(raw, 0.012, 0.09)
    tip = b.maprange(raw, 0.085, 0.20)
    ao = b.n("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.only_local = False
    ao.inputs["Distance"].default_value = ao_dist
    cav = b.maprange(ao.outputs["AO"], 0.35, 0.95, 1.0, 0.0)
    cav = b.math("POWER", cav, 1.6)
    convex = b.maprange(ao.outputs["AO"], 0.72, 0.9)
    return geo, edge, cav, tip, convex


def _box(b, x, y, x0, x1, y0, y1):
    m1 = b.math("MULTIPLY", b.math("GREATER_THAN", x, x0), b.math("LESS_THAN", x, x1))
    m2 = b.math("MULTIPLY", b.math("GREATER_THAN", y, y0), b.math("LESS_THAN", y, y1))
    return b.math("MULTIPLY", m1, m2)


def stencils(b, pos, normal):
    """Small painted labels (device mm): a serial block on each skirt plate, tick marks beside the amber pipe."""
    mm = b.n("ShaderNodeVectorMath", operation="SCALE")
    b.link(pos, mm.inputs[0])
    mm.inputs["Scale"].default_value = 1000.0
    x, y, z = _sep(b, mm.outputs[0])
    nx, ny, nz = _sep(b, normal)
    side = b.math("GREATER_THAN", b.math("ABSOLUTE", nx), 0.9)
    onplate = b.math("GREATER_THAN", b.math("ABSOLUTE", x), 38.4)
    row = _box(b, y, z, 3.0, 17.0, -5.4, -4.3)
    cell = b.math("FRACT", b.math("DIVIDE", y, 1.15))
    rnd = b.math("FRACT", b.math("MULTIPLY", b.math("SINE", b.math("FLOOR", b.math("DIVIDE", y, 1.15))), 43758.5))
    dash = b.math("LESS_THAN", cell, b.math("ADD", 0.35, b.math("MULTIPLY", rnd, 0.45)))
    txt = b.math("MULTIPLY", row, dash)
    blk = _box(b, y, z, -1.6, 2.0, -5.6, -4.1)
    bar = _box(b, y, z, -1.6, 17.0, -3.6, -3.35)
    lab = b.math("MAXIMUM", b.math("MAXIMUM", txt, blk), bar)
    lab = b.math("MULTIPLY", lab, b.math("MULTIPLY", side, onplate))
    top = b.math("GREATER_THAN", nz, 0.95)
    tk = b.math("LESS_THAN", b.math("FRACT", b.math("DIVIDE", b.math("ADD", x, 30.0), 2.0)), 0.18)
    tk = b.math("MULTIPLY", tk, _box(b, x, y, -13.0, 13.0, 34.0, 35.6))
    tk = b.math("MULTIPLY", tk, b.math("MULTIPLY", top, b.math("GREATER_THAN", z, 17.6)))
    return b.math("MAXIMUM", lab, tk)


def metal_material(name="AnchorMetal"):
    mat = _fresh(name)
    b = NB(mat)
    kind = b.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="kind").outputs["Fac"]
    geo, edge, cav, tip, convex = edge_and_cavity(b)
    bev = b.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="bev").outputs["Fac"]
    pos = geo.outputs["Position"]
    m_anod, m_poly, m_bright = b.mask_eq(kind, ANOD), b.mask_eq(kind, POLY), b.mask_eq(kind, BRIGHT)

    def by_kind(idx):
        base = METAL_KINDS[STEEL][idx]
        for m, k in ((m_anod, ANOD), (m_poly, POLY), (m_bright, BRIGHT)):
            v = METAL_KINDS[k][idx]
            base = b.mixc(m, base, v) if idx == 0 else b.mixf(m, base, v)
        return base

    base, metal, rough = by_kind(0), by_kind(1), by_kind(2)
    tone = b.maprange(b.noise(pos, 140.0, 3.0, 0.5), 0.3, 0.7, 0.88, 1.12)
    tone_c = b.n("ShaderNodeVectorMath", operation="SCALE")
    b.link(base, tone_c.inputs[0])
    b.link(tone, tone_c.inputs["Scale"])
    base = tone_c.outputs[0]
    grain = b.noise(pos, 3200.0, 2.0, 0.6)
    rough = b.math("ADD", rough, b.maprange(grain, 0.3, 0.7, -0.04, 0.05))
    rough = b.math("ADD", rough, b.maprange(b.noise(pos, 70.0, 2.0), 0.35, 0.65, -0.06, 0.08))
    # Edge wear, outside edges only. Where it happens is decided by 10 mm patches (some edges are worn through, most
    # keep their oxide) and by how exposed the face is; its outline is torn by fine noise. Two layers: a thin line of
    # bare steel on the very edge and a wider, faint band where the coat is rubbed thin.
    up = _sep(b, geo.outputs["Normal"])[2]
    patch = b.maprange(b.noise(pos, 95.0, 2.0, 0.5), 0.32, 0.56)
    torn = b.maprange(b.noise(pos, 1100.0, 4.0, 0.65, 0.3), 0.32, 0.68)
    expo = b.maprange(up, -0.6, 0.6, 0.45, 1.0)
    amount = b.math("MULTIPLY", b.math("MULTIPLY", convex, expo),
                    b.math("ADD", 0.34, b.math("MULTIPLY", patch, 0.66)))
    # the modelled bevels are the edges ("bev", see device_geo.mark_edge_faces); the Bevel node only adds the first
    # millimetre of the flat faces beside them
    crest = b.math("MAXIMUM", bev, tip)
    bare = b.math("MULTIPLY", b.math("MULTIPLY", crest, amount), b.math("ADD", 0.25, b.math("MULTIPLY", torn, 0.75)))
    bare = b.maprange(bare, 0.33, 0.60)
    rub = b.math("MULTIPLY", b.math("MULTIPLY", b.math("MAXIMUM", edge, b.math("MULTIPLY", bev, 0.85)), amount),
                 0.75, clamp=True)
    # sparse directional scrapes across the forearm axis on upward faces
    mp = b.n("ShaderNodeMapping")
    b.link(pos, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0, 40.0, 1.0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(8.0))
    scr = b.maprange(b.noise(mp.outputs[0], 220.0, 1.0, 0.5), 0.76, 0.80)
    scr = b.math("MULTIPLY", scr, b.maprange(b.noise(pos, 45.0, 1.0), 0.58, 0.68), clamp=True)
    scr = b.math("MULTIPLY", scr, b.math("GREATER_THAN", up, 0.3))
    scr = b.math("MULTIPLY", scr, 0.6)
    bare = b.math("MAXIMUM", bare, scr)
    not_bright = b.math("SUBTRACT", 1.0, m_bright)
    rub = b.math("MULTIPLY", rub, b.math("MULTIPLY", not_bright, b.math("SUBTRACT", 1.0, m_poly)))
    bare = b.math("MULTIPLY", bare, not_bright)
    base = b.mixc(rub, base, RUBBED_STEEL[0])
    metal = b.mixf(rub, metal, RUBBED_STEEL[1])
    rough = b.mixf(rub, rough, RUBBED_STEEL[2])
    base = b.mixc(bare, base, b.mixc(m_poly, WORN_STEEL[0], WORN_POLY[0]))
    metal = b.mixf(bare, metal, b.mixf(m_poly, WORN_STEEL[1], WORN_POLY[1]))
    rough = b.mixf(bare, rough, b.mixf(m_poly, WORN_STEEL[2], WORN_POLY[2]))
    lab = stencils(b, pos, geo.outputs["Normal"])
    lab = b.math("MULTIPLY", lab, b.maprange(b.noise(pos, 600.0, 3.0), 0.3, 0.5, 0.35, 1.0), clamp=True)
    base = b.mixc(lab, base, (0.42, 0.40, 0.34))
    metal = b.mixf(lab, metal, 0.0)
    rough = b.mixf(lab, rough, 0.6)
    # dust: in the cavities, and a thin uneven film settled on faces that look up
    upd = b.math("MULTIPLY", b.maprange(up, 0.5, 1.0, 0.0, 0.17), b.maprange(b.noise(pos, 55.0, 3.0, 0.6), 0.36, 0.66))
    dn = b.noise(pos, 300.0, 3.0, 0.6)
    dust = b.math("ADD", b.math("MULTIPLY", cav, 0.6), upd)
    dust = b.math("MULTIPLY", dust, b.maprange(dn, 0.35, 0.7, 0.3, 1.0), clamp=True)
    base = b.mixc(dust, base, DUST)
    metal = b.mixf(dust, metal, 0.0)
    rough = b.mixf(dust, rough, 0.9)
    bump = b.n("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.00003
    bump.inputs["Strength"].default_value = 0.5
    h = b.math("SUBTRACT", b.math("MULTIPLY", grain, b.mixf(m_poly, 0.12, 0.7)), b.math("MULTIPLY", scr, 0.6))
    b.link(h, bump.inputs["Height"])
    _finish(b, base, rough, metal, bump.outputs["Normal"])
    return mat


def webbing_material(name="AnchorWebbing"):
    mat = _fresh(name)
    b = NB(mat)
    kind = b.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="kind").outputs["Fac"]
    geo, edge, cav, tip, convex = edge_and_cavity(b, edge_radius=0.0012, ao_dist=0.0025)
    pos = geo.outputs["Position"]
    uvn = b.n("ShaderNodeUVMap")
    uvn.uv_map = "Pattern"
    u, v, _ = _sep(b, uvn.outputs["UV"])  # mm: u round the arm, v from the wrist joint toward the elbow
    m_strap, m_stripe = b.mask_eq(kind, STRAP), b.mask_eq(kind, STRIPE)
    # Ribbed nylon: 1.1 mm ribs running round the arm (about 3 px at the first-person distance, so they read as a
    # fine grain, not as plate) with a 0.6 mm cross weave and slight waviness; carried mostly by the normal map.
    # The first 7 mm at each end of the sleeve is a bound edge: tape with the ribs running along the arm.
    wob = b.math("MULTIPLY", b.noise(pos, 60.0, 2.0), 0.9)
    rib_r = b.math("ABSOLUTE", b.math("SINE", b.math("MULTIPLY", b.math("ADD", v, wob), math.pi / 1.1)))
    rib_a = b.math("ABSOLUTE", b.math("SINE", b.math("MULTIPLY", b.math("ADD", u, wob), math.pi / 1.1)))
    bind = b.math("MAXIMUM", b.maprange(v, 7.2, 6.6), b.maprange(v, 114.4, 115.0))
    bind = b.math("MULTIPLY", bind, b.math("SUBTRACT", 1.0, b.math("MAXIMUM", m_strap, m_stripe)))
    rib = b.mixf(bind, rib_r, rib_a)
    cross = b.math("ABSOLUTE", b.math("SINE", b.math("MULTIPLY", b.mixf(bind, u, v), math.pi / 0.6)))
    weave = b.math("ADD", b.math("MULTIPLY", rib, 0.75), b.math("MULTIPLY", cross, 0.25))
    # stitches: 3 mm dashes every 4.2 mm, 0.3 mm wide, thread close to the webbing colour
    st = None
    for L in STITCH_LINES_MM:
        d = b.math("LESS_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", v, L)), 0.16)
        st = d if st is None else b.math("MAXIMUM", st, d)
    dash = b.math("LESS_THAN", b.math("FRACT", b.math("DIVIDE", u, 4.2)), 0.72)
    stitch = b.math("MULTIPLY", st, dash)
    base = b.mixc(m_strap, WEB_KINDS[WEB], WEB_KINDS[STRAP])
    base = b.mixc(m_stripe, base, WEB_KINDS[STRIPE])
    tone = b.maprange(b.noise(pos, 50.0, 3.0, 0.6), 0.3, 0.7, 0.88, 1.12)
    tone = b.math("MULTIPLY", tone, b.mixf(bind, 1.0, 0.78))
    tc = b.n("ShaderNodeVectorMath", operation="SCALE")
    b.link(base, tc.inputs[0])
    b.link(b.math("MULTIPLY", tone, b.maprange(weave, 0.0, 1.0, 0.9, 1.07)), tc.inputs["Scale"])
    base = tc.outputs[0]
    base = b.mixc(b.math("MULTIPLY", stitch, 0.55), base, (0.060, 0.053, 0.039))
    nz = _sep(b, geo.outputs["Normal"])[2]
    fade = b.maprange(nz, 0.2, 1.0, 0.0, 0.16)  # sun fade on the dorsal side
    base = b.mixc(fade, base, (0.062, 0.058, 0.046))
    bev = b.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="bev").outputs["Fac"]
    fray = b.math("MULTIPLY", b.math("MAXIMUM", edge, b.math("MULTIPLY", bev, b.math("MULTIPLY", convex, 0.8))),
                  b.maprange(b.noise(pos, 1400.0, 4.0, 0.7), 0.42, 0.6), clamp=True)
    base = b.mixc(b.math("MULTIPLY", fray, 0.6), base, (0.075, 0.071, 0.058))
    # dirt toward the sleeve ends and under the module, plus soft cavities
    ends = b.math("MAXIMUM", b.maprange(v, 14.0, 2.0), b.maprange(v, 106.0, 121.0))
    under = b.math("MULTIPLY", b.maprange(b.math("ABSOLUTE", b.math("SUBTRACT", v, 60.0)), 44.0, 38.0),
                   b.maprange(nz, 0.2, 0.8))
    dn = b.maprange(b.noise(pos, 120.0, 4.0, 0.62), 0.35, 0.7, 0.2, 1.0)
    dust = b.math("ADD", b.math("MULTIPLY", cav, 0.3), b.math("MULTIPLY", b.math("ADD", ends, under), 0.22))
    dust = b.math("MINIMUM", b.math("MULTIPLY", dust, dn), 0.32)
    base = b.mixc(dust, base, DUST)
    rough = b.mixf(dust, b.maprange(weave, 0.0, 1.0, 0.93, 0.78), 0.96)
    metal = b.val(0.0)
    bump = b.n("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.00016
    bump.inputs["Strength"].default_value = 0.9
    h = b.math("ADD", b.math("MULTIPLY", weave, 0.6), b.math("MULTIPLY", stitch, 0.9))
    b.link(h, bump.inputs["Height"])
    _finish(b, base, rough, metal, bump.outputs["Normal"])
    return mat


def glass_material(name="AnchorGlass"):
    """Pre-bake stand-in; bake_textures.py swaps in the image material (screen UI emission, smudged roughness)."""
    mat = _fresh(name)
    b = NB(mat)
    rgb = b.n("ShaderNodeRGB")
    rgb.outputs[0].default_value = (0.004, 0.006, 0.008, 1.0)
    _finish(b, rgb.outputs[0], b.val(0.12), b.val(0.0), None)
    return mat


def emissive_material(name):
    col, strength = EMISSIVE[name]
    mat = _fresh(name)
    b = NB(mat)
    bsdf = b.n("ShaderNodeBsdfPrincipled", name="BSDF")
    out = b.n("ShaderNodeOutputMaterial", name="Output")
    bsdf.inputs["Base Color"].default_value = (col[0] * 0.3, col[1] * 0.3, col[2] * 0.3, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    b.link(bsdf.outputs[0], out.inputs["Surface"])
    return mat


GROUP_MATERIAL = {
    "AnchorMetal": metal_material,
    "AnchorWebbing": webbing_material,
    "AnchorGlass": glass_material,
    "AnchorGlowCyan": lambda: emissive_material("AnchorGlowCyan"),
    "AnchorLampAmber": lambda: emissive_material("AnchorLampAmber"),
    "AnchorEmitterLens": lambda: emissive_material("AnchorEmitter"),
    "AnchorMark": lambda: emissive_material("AnchorScreenMark"),
}


def assign_procedural(objs):
    for ob in objs:
        key = ob.name[:-5] if ob.name.endswith("_LOD1") else ob.name
        if key in GROUP_MATERIAL:
            mat = bpy.data.materials.get(EMISSIVE_NAME.get(key, key)) or GROUP_MATERIAL[key]()
            ob.data.materials.clear()
            ob.data.materials.append(mat)


EMISSIVE_NAME = {"AnchorEmitterLens": "AnchorEmitter", "AnchorMark": "AnchorScreenMark"}
