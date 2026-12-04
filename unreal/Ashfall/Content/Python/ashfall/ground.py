"""World port (1 Dec 2026): engine-free side of the Outer Berms ground master M_WardBermsGround.

Unity's `Athen Hill/Berms Ground V2` and `V3` shaders (Assets/AthenHill/Shaders/BermsGround{V2,V3}.shader) were read
for behaviour and the surface model is re-authored in look_masters.BERMS (no Unity code is ported). V2 is V3 with the
region masks and burn pockets off, so both use one master: a V2 material simply has no _VarSplat/_BurnMask textures
(VarStrength 0, BurnStrength 0).

The ground layers are Unity Texture2DArrays imported from vertical PNG strips (flipbook rows = layers, layer 0 at the
top; checked by the per-layer mean colours against _GravelMean/_SandMean/_RoadMean/_CrustMean/_LooseMean). Unreal
would need power-of-two sizes for mips, so each strip is cut into one 2D texture per layer
(`port/export/textures/derived/<key>_L<i>.png`, by libvips, no re-encoding of pixel values) and imported as
`T_<key>_L<i>`.
"""
import os
import subprocess

from . import paths

BERMS_SHADERS = ("Berms Ground V2", "Berms Ground V3")
LAYER_COUNT = 5                          # scree, sand, road, crust, loose (Unity _AlbedoHeight / _NormalRoughAO)
ARRAY_SLOTS = {"_AlbedoHeight": ("AH", "color"), "_NormalRoughAO": ("NR", "data")}
# raw Unity slot -> master texture parameter, role
PLAIN_SLOTS = {
    "_Splat": ("SplatTex", "data"), "_Splat2": ("Splat2Tex", "data"),
    "_VarSplatA": ("VarSplatATex", "data"), "_VarSplatB": ("VarSplatBTex", "data"),
    "_BurnMaskA": ("BurnMaskATex", "data"), "_BurnMaskB": ("BurnMaskBTex", "data"),
    "_Geology": ("GeologyTex", "data"), "_RockTex": ("RockTex", "color"),
    "_RockDetailAlbedo": ("RockDetailTex", "color"), "_RockDetailNormal": ("RockDetailNormalTex", "normal"),
}
PARAM_DEFAULTS = {
    "SplatTex": "T_Default_Black_Linear", "Splat2Tex": "T_Default_Black_Linear",
    "VarSplatATex": "T_Default_Black_Linear", "VarSplatBTex": "T_Default_Black_Linear",
    "BurnMaskATex": "T_Default_Black_Linear", "BurnMaskBTex": "T_Default_Black_Linear",
}
for _i in range(LAYER_COUNT):
    PARAM_DEFAULTS["AH%dTex" % _i] = "T_Default_White"
    PARAM_DEFAULTS["NR%dTex" % _i] = "T_Default_Grey_Linear"


def is_berms_ground(material):
    shader = material.get("shader") or ""
    return material.get("master") == "ground" and any(s in shader for s in BERMS_SHADERS)


def layer_key(array_key, i):
    return "%s_L%d" % (array_key, i)


def layer_file(array_key, i):
    return paths.REPO / "port" / "export" / "textures" / "derived" / ("%s.png" % layer_key(array_key, i))


def _tex(raw, slot):
    return ((raw.get("textures") or {}).get(slot) or {}).get("tex")


def texture_params(material):
    """-> {param: texture key} for an instance of the Berms ground master (array layers as derived keys)."""
    raw = material.get("raw") or {}
    out = {}
    for slot, (param, _role) in PLAIN_SLOTS.items():
        k = _tex(raw, slot)
        if k:
            out[param] = k
    for slot, (prefix, _role) in ARRAY_SLOTS.items():
        k = _tex(raw, slot)
        if k:
            for i in range(LAYER_COUNT):
                out["%s%dTex" % (prefix, i)] = layer_key(k, i)
    return out


def texture_roles(material):
    """-> {texture key: role} this material needs imported (array parents excluded; their layers included)."""
    raw = material.get("raw") or {}
    out = {}
    for slot, (_param, role) in PLAIN_SLOTS.items():
        k = _tex(raw, slot)
        if k:
            out[k] = role
    for slot, (_prefix, role) in ARRAY_SLOTS.items():
        k = _tex(raw, slot)
        if k:
            for i in range(LAYER_COUNT):
                out[layer_key(k, i)] = role
    return out


PARAM_ROLE = dict({p: r for p, r in PLAIN_SLOTS.values()},
                  **{"%s%dTex" % (pre, i): role for pre, role in ARRAY_SLOTS.values() for i in range(LAYER_COUNT)})


def derived_textures(scene):
    """-> [(layer key, array texture record, layer index, role)] for every Berms ground array in use."""
    tex = {t["key"]: t for t in scene.get("textures", [])}
    out, seen = [], set()
    for m in scene.get("materials", []):
        if not is_berms_ground(m):
            continue
        raw = m.get("raw") or {}
        for slot, (_prefix, role) in ARRAY_SLOTS.items():
            k = _tex(raw, slot)
            if not k or k in seen or k not in tex:
                continue
            seen.add(k)
            for i in range(LAYER_COUNT):
                out.append((layer_key(k, i), tex[k], i, role))
    return out


def split_layer(rec, i, layers=LAYER_COUNT):
    """Cut layer i out of the vertical strip `rec["file"]` with libvips (lossless PNG). Returns the output path."""
    src = paths.repo_file(rec["file"])
    dst = layer_file(rec["key"], i)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    w, h = int(rec["width"]), int(rec["height"])
    side = h // layers
    if side * layers != h or side != w:
        raise ValueError("%s is %dx%d, not %d square layers stacked vertically" % (src, w, h, layers))
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_suffix(".part.png")
    subprocess.run(["vips", "crop", str(src), str(part), "0", str(i * side), str(w), str(side)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.replace(part, dst)
    return dst


def _f(raw, name, default):
    v = (raw.get("floats") or {}).get(name)
    return float(v) if v is not None else float(default)


def _v(raw, name, default, group):
    v = (raw.get(group) or {}).get(name)
    if v is None:
        return tuple(float(x) for x in default)
    v = list(v) + [1.0] * 4
    return tuple(float(x) for x in v[:4])


COLOR_PARAMS = (  # Unity property, default (the shader's own Properties defaults), group
    ("_GravelColor", (.55, .44, .31, 1), "colors"), ("_GravelMean", (.324, .19, .086, 0), "vectors"),
    ("_Sand", (.59, .46, .30, 1), "colors"), ("_SandMean", (.299, .222, .127, 0), "vectors"),
    ("_RoadColor", (.5, .42, .31, 1), "colors"), ("_RoadMean", (.307, .245, .157, 0), "vectors"),
    ("_CrustColor", (.5, .42, .32, 1), "colors"), ("_CrustMean", (.247, .206, .151, 0), "vectors"),
    ("_LooseColor", (.52, .43, .32, 1), "colors"), ("_LagColor", (.36, .27, .19, 1), "colors"),
    ("_LooseMean", (.321, .26, .166, 0), "vectors"), ("_DriftColor", (.62, .53, .40, 1), "colors"),
    ("_RockTint", (1, 1, 1, 1), "colors"), ("_RockDetailMean", (.641, .359, .177, 0), "vectors"),
    ("_StrataDark", (.73, .65, .56, 0), "vectors"), ("_StrataLight", (1.13, 1.03, .87, 0), "vectors"),
    ("_ClayColor", (.66, .58, .48, 1), "colors"), ("_HardpanColor", (.50, .40, .30, 1), "colors"),
    ("_WindSandColor", (.68, .55, .38, 1), "colors"), ("_FanColor", (.56, .46, .34, 1), "colors"),
    ("_VarnishColor", (.25, .18, .13, 1), "colors"), ("_TrackColor", (.53, .45, .35, 1), "colors"),
    ("_ScorchColor", (.30, .26, .23, 1), "colors"), ("_GlassColor", (.12, .11, .10, 1), "colors"),
    ("_SplatRect", (-104, -54, .0227, .0098), "vectors"), ("_VarRect", (-572, -256, .001953125, .001953125), "vectors"),
    ("_BurnRectA", (0, 0, 0, 0), "vectors"), ("_BurnRectB", (0, 0, 0, 0), "vectors"),
    ("_WindDirection", (-1, 0, .35, 0), "vectors"), ("_LayerSize", (4, 1.8, 3, 4), "vectors"),
)
VECTOR_DEFAULTS = {name[1:]: d for name, d, _g in COLOR_PARAMS}


def packed_vectors(raw, textures_index=None, tex_params=None):
    """Unity floats packed into the master's vector parameters (BgA..BgK)."""
    f = lambda n, d: _f(raw, n, d)
    v = {
        "BgA": (f("_EdgeBlend", 7), f("_Compaction", .22), f("_ReliefDepth", .2), f("_ReliefStrength", 1)),
        "BgB": (f("_LooseSize", 3), f("_GroundNormalStrength", 1.2), f("_HeightBlend", .18), f("_Saturation", 1)),
        "BgC": (f("_RoadContrast", .9), f("_LooseContrast", .75), f("_InnerSand", .35), f("_RockSlopeInner", .18)),
        "BgD": (f("_RockSlope", .06), f("_SlopeBlend", .035), f("_SandAmount", .5), f("_DetailScale", .073)),
        "BgE": (f("_Relief", .14), f("_RockDetailSize", 3.2), f("_RockDetailStrength", .6), f("_RockSmoothness", .12)),
        "BgF": (f("_StrataThickness", 1.7), f("_StrataStrength", 1), f("_MacroScale", .009), f("_MacroStrength", .35)),
        "BgG": (f("_RippleWavelength", .2), f("_RippleStrength", 1), f("_DetailFadeStart", 40), f("_DetailFadeEnd", 140)),
        "BgH": (f("_SkyOcclusion", .5), f("_VarStrength", 1), f("_GlassSmoothness", .72), f("_VarnishRock", .55)),
        "BgI": (f("_TrackCompaction", .8), f("_VarReliefDepth", .8), f("_VarReliefStrength", 1), f("_WindSandRipples", 1.6)),
        "BgJ": (f("_MicroGritStrength", .55), f("_CavityStrength", .65), f("_ScorchContrast", 1.25), f("_GrazingDustSheen", .22)),
        "BgK": (f("_BurnStrength", 0), 0.0, 0.0, 0.0),
    }
    # texel sizes of the relief channels (Splat2 G, VarSplatB G), as Unity's _TexelSize.xy
    ts = [1.0 / 1024, 1.0 / 2048, 1.0 / 2048, 1.0 / 2048]
    if textures_index and tex_params:
        for j, param in ((0, "Splat2Tex"), (2, "VarSplatBTex")):
            rec = textures_index.get(tex_params.get(param) or "")
            if rec and rec.get("width") and rec.get("height"):
                ts[j], ts[j + 1] = 1.0 / float(rec["width"]), 1.0 / float(rec["height"])
    v["TexelSizes"] = tuple(ts)
    for name, d, group in COLOR_PARAMS:
        v[name[1:]] = _v(raw, name, d, group)
    # A V2 material has no region masks: the shader's VarInside would still be 1 inside _VarRect with "black"
    # defaults, which only multiplies zeros, so this only saves work.
    if not (tex_params or {}).get("VarSplatATex"):
        v["BgH"] = (v["BgH"][0], 0.0, v["BgH"][2], v["BgH"][3])
    if not (tex_params or {}).get("BurnMaskATex"):
        v["BgK"] = (0.0, 0.0, 0.0, 0.0)
    return v


def look_parameters(material, textures_index=None):
    raw = material.get("raw") or {}
    t = texture_params(material)
    return {"scalars": {}, "vectors": packed_vectors(raw, textures_index, t), "textures": t}
