"""Steps `polish-look`: Wave 4A master material & character cornea polish.

Upgrades existing POLISH-owned master materials without adding textures or extra VRAM:
  - /Game/Ashfall/Materials/M_WardMasonry
  - /Game/Ashfall/Materials/M_WardWeathered
  - /Game/Ashfall/Materials/M_WardPaving
  - /Game/Ashfall/Materials/M_WardWindow
  - /Game/Ashfall/Materials/M_WardCharacter (preserves SSP_AshfallSkin & all instance parameters)

Preserves all existing PhysicalMaterial bindings (e.g. PM_Stone), parameter names/types,
and MATUSAGE_* flags so every downstream MaterialInstance inherits the upgrade cleanly.

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import build_materials as BM, hero_look, import_textures, look_masters as LM, ue  # noqa: E402
except ImportError:  # plain python3 syntax check
    unreal = None
    BM = None
    hero_look = None
    import_textures = None
    LM = None
    ue = None


WEAR_MICRO_WS = r"""
float3 pu = WardU(WSDemote(P));
float3 cu = WardU(WSDemote(Cam));
float dist = distance(pu, cu);
float fade = 1.0 - smoothstep(16.0, 42.0, dist);
float h0 = WardNoise(pu * 14.0) * 0.65 + WardNoise(pu * 34.0 + 3.7) * 0.35;
float e = 0.025;
float hx = WardNoise((pu + float3(e, 0, 0)) * 14.0) * 0.65 + WardNoise((pu + float3(e, 0, 0)) * 34.0 + 3.7) * 0.35;
float hy = WardNoise((pu + float3(0, e, 0)) * 14.0) * 0.65 + WardNoise((pu + float3(0, e, 0)) * 34.0 + 3.7) * 0.35;
float hz = WardNoise((pu + float3(0, 0, e)) * 14.0) * 0.65 + WardNoise((pu + float3(0, 0, e)) * 34.0 + 3.7) * 0.35;
float3 gradU = float3(h0 - hx, h0 - hy, h0 - hz) * (1.35 * fade);
float lenG = length(gradU);
if (lenG > 0.16) { gradU *= (0.16 / max(lenG, 1e-4)); }
return WardUE(gradU);
"""

WEAR_POLISH = r"""
float3 pu = WardU(WSDemote(P));
float3 n = normalize(WardUN(Nv));
float4 VC = Parameters.VertexColor + 0 * VCRGB.rgbr;
float3 a = Albedo; float sm = 1 - Rough; float ao = Occ;
float3 wardP = pu * WearA.y;
float broad = WardNoise(wardP + float3(8.2, 1.1, 3.7));
float broken = WardNoise(wardP * 3.17 + float3(1.2, 7.1, 2.3));
float wearMacro = WardNoise(pu * 0.37 + float3(4.1, 2.3, 9.7));
float wearMicro = WardNoise(pu * 14.0) * 0.65 + WardNoise(pu * 34.0 + 3.7) * 0.35;
float stain = smoothstep(.24, .78, broad * .74 + broken * .26) * WearA.x;
float baseDirt = (1 - smoothstep(.08, WearA.w, pu.y)) * WearA.z * smoothstep(.2, .65, broken);
float groundContact = (1.0 - smoothstep(0.05, 1.35, pu.y)) * saturate(0.42 + 0.58 * WardNoise(pu * 1.9 + float3(2.4, 0.7, 5.1)));
float wear = saturate(stain + baseDirt);
a *= lerp(float3(1, 1, 1), WearTint.rgb, wear);
a = lerp(a, DustTint.rgb * 0.85, groundContact * 0.18);
sm *= (1 - wear * .55) * (1.0 + (wearMacro - 0.5) * 0.14 + (wearMicro - 0.5) * 0.10);
sm *= (1.0 - groundContact * 0.24);
if (EdgeA.w > 0.5)
{
    a *= lerp(float3(1, 1, 1), saturate(VC.rgb * 2.0), BlockA.x);
    float bao = lerp(1.0, VC.a, BlockA.y); ao *= bao; a *= lerp(1.0, bao, BlockA.z);
    float4 wd = float4(UV1.x, 1 - UV1.y, UV2.x, 1 - UV2.y);      // glTF flipped V on every channel
    float vertical = saturate(1.0 - abs(n.y) * 1.6);
    float along = pu.x * n.z - pu.z * n.x;
    float3 st = WardSample(Streak, StreakSampler, float2(along * StreakA.x, -pu.y * StreakA.y)).rgb;
    float runoff = saturate(wd.x * StreakA.z) * vertical;
    float grime = saturate(runoff * (0.28 + 1.25 * st.r));
    float deposit = saturate(runoff * st.g * 1.4) * (1 - grime);
    a *= lerp(float3(1, 1, 1), StreakTint.rgb, grime); a *= lerp(float3(1, 1, 1), DepositTint.rgb, deposit);
    sm *= 1 - grime * .3;
    float rust = saturate(wd.z * StreakA.w) * vertical;
    float rustMask = saturate(rust * (0.2 + 1.6 * saturate(st.b + st.r * .35)));
    a *= lerp(float3(1, 1, 1), RustTint.rgb, rustMask);
    float3 eP = pu * EdgeA.y;
    float eN = WardNoise(eP) * .62 + WardNoise(eP * 2.7 + 5.3) * .38;
    float worn = saturate((wd.y * EdgeA.x * 1.35 - eN - .25) * 3.2);
    float grit = saturate((wd.y * EdgeA.x - .35) * 2.5) * saturate((eN - .62) * 5);
    a *= lerp(float3(1, 1, 1), EdgeTint.rgb, worn * (1 - grime * .7)); a *= 1 - grit * .38; sm *= 1 - worn * .5;
    float arris = saturate(wd.y * 1.2);
    a *= 1 - arris * EdgeA.z * saturate(1.2 - eN * 1.3) * .6;
    float up = smoothstep(.45, .92, n.y);
    float dustN = WardNoise(pu * 3.1 + 2.2);
    float dust = up * BlockA.w * saturate(.45 + dustN * .9);
    a = lerp(a, DustTint.rgb * (0.85 + 0.3 * dustN), dust); sm *= 1 - dust * .6;
}
RoughOut = clamp(1 - saturate(sm), 0.08, 0.96); AOOut = ao;
return a;
"""

PAVING_POLISH = r"""
float3 pu = WardU(WSDemote(P));
float3 cu = WardU(WSDemote(Cam));
float3 vn = normalize(WardUN(Nv));
float axis = step(.5, PavB.x);
float2 xz = lerp(pu.xz, float2(pu.z, -pu.x), axis);
float2 w = xz / PavA.x;
float courseF = w.y * PavA.y;
float course = floor(courseF);
float shift = WardHash(float3(course * .7131, 3.17 + PavB.y, 9.71)) * PavA.z;
float srcCourse = lerp(fmod(fmod(course, PavA.y) + PavA.y, PavA.y), floor(WardHash(float3(course * 1.913, 7.31 + PavB.y, 2.27)) * PavA.y), PavA.w);
float2 uv = float2(w.x + shift, (srcCourse + frac(courseF)) / PavA.y);
float2 dx = ddx(w), dy = ddy(w);
float4 base = WardSampleGrad(BaseMap, BaseMapSampler, uv, dx, dy);
float4 mask = WardSampleGrad(MaskMap, MaskMapSampler, uv, dx, dy);
float3 nTS = WardUnpackNormal(WardSampleGrad(BumpMap, BumpMapSampler, uv, dx, dy), PavG.x);
float dist = distance(pu, cu);
float flagW = smoothstep(.45, .8, mask.b);
float jointW = 1 - smoothstep(.12, .5, mask.b);
float lod = log2(max(length(dx), length(dy)) * PavG.y);
float instW = flagW * (1 - smoothstep(4.5, 6.5, lod));
float tileX = floor(uv.x);
float idq = floor(mask.r * 32.0);
float h1 = WardHash(float3(idq * 1.731 + .11, course * .913 + .37, tileX * 1.377 + .59));
float h2 = WardHash(float3(idq * 2.113 + 3.1, course * 1.71 + .4, tileX * .711 + 9.2));
float3 flagMul = (1 + (h1 - .5) * 2 * PavB.z) * lerp(float3(1, 1, 1), lerp(FlagCool.rgb, FlagWarm.rgb, h2), PavB.w);
float3 albedo = base.rgb * BaseColor.rgb;
albedo *= lerp(float3(1, 1, 1), flagMul, instW);
albedo *= lerp(float3(1, 1, 1), JointTint.rgb, jointW);
float farW = smoothstep(PavC.y * .4, PavC.y, dist);
albedo *= lerp(1, PavC.z, saturate(1 - mask.b) * farW);
float smoothness = mask.a * PavC.w * lerp(1, 1 + (h2 - .5) * 2 * PavC.x, instW);
float2 p = pu.xz;
float mA = WardNoise(float3(p / PavD.x, .5));
float mB = WardNoise(float3(p / PavD.y + 17.1, 7.3));
float mC = WardNoise(float3(p / 3.7, 2.2));
float3 macro = lerp(MacroCool.rgb, MacroWarm.rgb, mA) * (1 + (mB - .5) * 2 * PavD.z);
albedo *= lerp(float3(1, 1, 1), macro, PavD.w);
float dustField = smoothstep(PavE.x, PavE.x + .3, mB * .5 + mA * .25 + mC * .25);
float dust = saturate(dustField * PavE.y * (0.55 + 0.9 * (1 - mask.b) + 0.25 * mC));
albedo = lerp(albedo, DustColor.rgb * (.92 + .16 * mC), dust * .75);
smoothness *= (1 - dust * .7) * (1.0 + (mC - 0.5) * 0.16);
float3 wardP = pu * PavE.z;
float broad = WardNoise(wardP + float3(8.2, 1.1, 3.7));
float broken = WardNoise(wardP * 3.17 + float3(1.2, 7.1, 2.3));
float stain = smoothstep(.24, .78, broad * .74 + broken * .26) * PavE.w;
albedo *= lerp(float3(1, 1, 1), WearTint.rgb, stain);
smoothness *= 1 - stain * .55;
float grainW = PavF.y * saturate(1 - dist / PavF.z);
float3 g = WardUnpackNormal(WardSample(GrainMap, GrainMapSampler, pu.xz * PavF.x), 1.0);
// Procedural 2-octave micro-pitting normal perturbation blended at close range
float pitFade = saturate(1.0 - dist / 28.0) * 0.14;
float ph0 = WardNoise(float3(pu.xz * 26.0, 1.7)) * 0.65 + WardNoise(float3(pu.xz * 62.0 + 4.3, 5.1)) * 0.35;
float pe = 0.02;
float phx = WardNoise(float3((pu.xz + float2(pe, 0.0)) * 26.0, 1.7)) * 0.65 + WardNoise(float3((pu.xz + float2(pe, 0.0)) * 62.0 + 4.3, 5.1)) * 0.35;
float phy = WardNoise(float3((pu.xz + float2(0.0, pe)) * 26.0, 1.7)) * 0.65 + WardNoise(float3((pu.xz + float2(0.0, pe)) * 62.0 + 4.3, 5.1)) * 0.35;
float2 pitXY = float2(ph0 - phx, ph0 - phy) * pitFade;
nTS = normalize(float3(nTS.xy * (1 - dust * .5) + g.xy * grainW * (0.5 + 0.5 * flagW) + pitXY, nTS.z));
float top = smoothstep(.5, .8, vn.y);
float3 T = lerp(float3(1, 0, 0), float3(0, 0, 1), axis), B = lerp(float3(0, 0, 1), float3(-1, 0, 0), axis);
float3 nU = normalize(lerp(vn, T * nTS.x + B * nTS.y + float3(0, 1, 0) * nTS.z, top));
NormalOut = WardUE(nU);
RoughOut = clamp(1 - saturate(smoothness), 0.12, 0.96);
AOOut = lerp(1, mask.g, PavF.w);
return albedo;
"""

WINDOW_POLISH = r"""
float3 pu = WardU(WSDemote(P));
float3 cu = WardU(WSDemote(Cam));
float3 vn = normalize(WardUN(Nv));
float3 vvec = cu - pu;
float vlen = length(vvec);
float3 V = vlen > 1e-4 ? (vvec / vlen) : float3(0, 1, 0);
float ndotv = saturate(abs(dot(vn, V)));
float fresnel = pow(1.0 - ndotv, 4.0);
float3 roomSpan = max(RoomSize.xyz, 0.1);
// Subtle interior parallax depth offset so shopfront rooms shift behind the pane
float3 parallaxP = pu - RoomOffset.xyz - V * (0.42 / max(ndotv + 0.35, 0.35));
float3 cell = floor(parallaxP / roomSpan);
float3 f = frac(parallaxP / roomSpan);
float h1 = WardHash(cell * 1.37 + RoomSize.w * 0.113 + 0.7);
float h2 = WardHash(cell * 2.11 + RoomSize.w * 0.37 + 4.1);
float h3 = WardHash(cell * 0.73 + RoomSize.w * 0.51 + 9.2);
float lit = step(h1, WinA.x);
float3 col = h2 < WinA.z ? CoolLight.rgb : (h2 < WinA.z + WinA.w ? NeutralLight.rgb : WarmLight.rgb);
float blind = step(h3, WinA.y);
float blindCover = blind * smoothstep(0.55, 0.6, f.y + h3 * 0.3);
// Interior recessed room depth cues: back wall warmth, ceiling falloff, and vertical mullion bars
float vign = 0.55 + 0.45 * saturate(1 - abs(f.y - 0.45) * 1.6);
float backWall = 0.78 + 0.22 * smoothstep(0.05, 0.95, abs(f.x - 0.5));
float mullion = smoothstep(0.91, 0.97, abs(f.x - 0.5) * 2.0) * 0.42;
float roomNoise = WardNoise(pu * 6.5 + cell);
float dirtMask = saturate(WinB.y * (0.35 + 0.65 * roomNoise));
float3 day = col * 0.042 * WinB.x * (0.5 + 0.5 * h2) * vign * backWall;
float3 night = col * lit * 0.74 * vign * backWall;
float3 e = lerp(day, night, saturate(Lamp)) * (1 - blindCover * 0.65) * (1.0 - mullion);
EmissiveOut = e * (1.0 - dirtMask * 0.40);
RoughOut = clamp(lerp(1.0 - saturate(WinB.z), 0.72, dirtMask * 0.68), 0.06, 0.85);
SpecOut = clamp(lerp(0.84, 0.35, dirtMask * 0.75) + fresnel * 0.16, 0.25, 0.98);
float3 glass = GlassTint.rgb * (0.045 + 0.03 * fresnel);
float3 dirt = DirtColor.rgb * 0.6;
return lerp(glass, dirt, dirtMask);
"""

CHAR_HERO_CODE_POLISH = r"""
float luma = dot(Base, float3(0.2126, 0.7152, 0.0722));
float r = max(Base.r, 1e-4);
float gr = Base.g / r;
float br = Base.b / r;
float mx = max(Base.r, max(Base.g, Base.b));

// Protect dark eyes, lashes, and brows from SSS washout while selecting warm skin tones.
float eyeProtect = smoothstep(0.025, 0.075, luma);
float cornea = (1.0 - eyeProtect) * (1.0 - Metal) * smoothstep(0.002, 0.022, mx);
float skin = smoothstep(0.30, 0.42, gr) * (1.0 - smoothstep(0.80, 0.92, gr))
           * smoothstep(0.10, 0.22, br) * (1.0 - smoothstep(0.66, 0.80, br))
           * step(Base.b, Base.g) * smoothstep(0.014, 0.038, mx) * (1.0 - Metal) * eyeProtect;

// Procedural multi-scale micro-breakup (skin pores vs cloth weave), zero extra VRAM.
float pore = AshHeroNoise(UV0 * 210.0) * 0.65 + AshHeroNoise(UV0 * 460.0 + 7.3) * 0.35;
float weave = AshHeroNoise(UV0 * 140.0 + float2(3.1, 8.7)) * 0.6 + AshHeroNoise(UV0 * 320.0) * 0.4;

// Skin roughness remapped out of flat plastic glTF values; cloth gets crisp weave breakup; cornea gets crisp wet gloss.
float skinRough = clamp(lerp(SkinRoughMin, SkinRoughMax, saturate(Rough * 0.85 + 0.15)), SkinRoughMin, SkinRoughMax)
                + (pore - 0.5) * MicroBreakup;
float clothRough = saturate(Rough + (weave - 0.5) * MicroBreakup * 0.85);
float baseRough = saturate(lerp(clothRough, skinRough, skin));
RoughOut = saturate(lerp(baseRough, 0.08, cornea * 0.85));

// Natural dielectric specular: matte skin (0.36) vs leather/cloth (0.45) vs crisp cornea highlight (0.88).
float baseSpec = lerp(0.45, 0.36, skin);
SpecOut = lerp(baseSpec, 0.88, cornea * 0.85);

float ndotv = saturate(dot(normalize(N), normalize(V)));
float fresnel = pow(1.0 - ndotv, 3.5);

// Subtle cloth contrast & grazing Fresnel sheen; skin keeps natural warm albedo + crease AO.
float3 clothCol = saturate(lerp(float3(luma, luma, luma), Base, 1.03));
clothCol = pow(max(clothCol, 1e-4), ClothContrast);
clothCol += Base * (fresnel * ClothSheen);

float3 skinCol = Base * lerp(0.92, 1.02, Occ);
float3 finalBase = lerp(clothCol, skinCol, skin);
finalBase += float3(0.04, 0.045, 0.05) * pow(1.0 - ndotv, 4.0) * cornea;

OccOut = saturate(lerp(Occ, Occ * 0.95 + 0.05, skin));
MaskOut = saturate(skin * SkinScatter);
return finalBase;
"""


def _restore_phys_mat(mat, old_pm, ctx):
    if old_pm is not None:
        try:
            mat.set_editor_property("phys_material", old_pm)
        except Exception as e:
            ctx.warn("polish_look: could not restore phys_material on %s: %s" % (mat.get_name(), e))


def _upgrade_wear(mat, mpc, defaults, ctx, masonry):
    old_pm = mat.get_editor_property("phys_material")
    ue.mel().delete_all_material_expressions(mat)
    LM.setup(mat)
    g = BM.Graph(mat)
    core = BM.standard_core(g, mpc, defaults, alpha="opaque")
    vp = LM.vparams(g, (
        ("WearA", (0.42, 0.22, 0.0, 1.35)), ("WearTint", (0.57, 0.52, 0.44, 1)),
        ("BlockA", (1, 1, 0.5, 0.45)), ("StreakA", (0.45, 0.125, 1, 1)), ("EdgeA", (1, 24, 0.6, 0)),
        ("DustTint", (0.8, 0.68, 0.52, 1)), ("StreakTint", (0.46, 0.42, 0.37, 1)),
        ("DepositTint", (1.12, 1.1, 1.05, 1)), ("RustTint", (0.62, 0.38, 0.24, 1)),
        ("EdgeTint", (1.2, 1.16, 1.08, 1)),
    ))
    streak = LM.tex_object(g, "StreakTex", "data", defaults["T_Default_Black_Linear"])
    uv1 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=1)
    uv2 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=2)
    wp = LM.world_pos(g)
    cam = g.expr("MaterialExpressionCameraPositionWS")
    inputs = [
        ("Albedo", core["base_rgb"], ""), ("Rough", core["rough"], ""), ("Occ", core["occ"], ""),
        ("P", wp, ""), ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""),
        ("VCRGB", g.expr("MaterialExpressionVertexColor"), ""), ("UV1", uv1, ""), ("UV2", uv2, ""),
        ("Streak", streak, ""),
    ] + [(n, node, "RGBA") for n, node in vp.items()]
    c = LM.custom(g, WEAR_POLISH, inputs, outputs=(("RoughOut", "CMOT_FLOAT1"), ("AOOut", "CMOT_FLOAT1")),
                  desc="Ward wear + macro roughness + ground contact")
    micro_ws = LM.custom(g, WEAR_MICRO_WS, [("P", wp, ""), ("Cam", cam, "")], desc="Ward world micro-grain")
    xform = g.expr("MaterialExpressionTransform")
    xform.set_editor_property("transform_source_type", ue.enum_value("MaterialVectorCoordTransformSource", "TRANSFORMSOURCE_WORLD"))
    xform.set_editor_property("transform_type", ue.enum_value("MaterialVectorCoordTransform", "TRANSFORM_TANGENT"))
    g.link(micro_ws, xform)
    micro_ts_xy = g.mul(xform, g.const3((1.0, 1.0, 0.0)))
    n_out = g.add(core["normal"], micro_ts_xy)

    g.out(c, "MP_BASE_COLOR")
    g.out(n_out, "MP_NORMAL")
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    BM.out_standard_rest(g, core, skip=("base", "normal", "rough", "occ"))
    _restore_phys_mat(mat, old_pm, ctx)
    BM.finish(mat, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def _upgrade_paving(mat, mpc, defaults, ctx):
    old_pm = mat.get_editor_property("phys_material")
    ue.mel().delete_all_material_expressions(mat)
    LM.setup(mat, tangent_normal=False)
    g = BM.Graph(mat)
    vp = LM.vparams(g, (
        ("BaseColor", (1, 1, 1, 1)), ("PavA", (4, 8, 1, 1)), ("PavB", (0, 0, 0.1, 0.8)),
        ("PavC", (0.3, 30, 1.3, 1)), ("PavD", (23, 61, 0.18, 1)), ("PavE", (0.38, 0.8, 0.24, 0.58)),
        ("PavF", (1.25, 1.4, 18, 0.8)), ("PavG", (1, 2048, 0, 0)), ("JointTint", (0.86, 0.82, 0.76, 1)),
        ("FlagCool", (0.91, 0.95, 1.05, 1)), ("FlagWarm", (1.09, 0.98, 0.85, 1)),
        ("MacroCool", (0.85, 0.91, 1, 1)), ("MacroWarm", (1.14, 1, 0.83, 1)),
        ("DustColor", (0.6, 0.45, 0.27, 1)), ("WearTint", (0.22, 0.2, 0.14, 1)),
    ))
    texs = [
        ("BaseMap", LM.tex_object(g, "BaseColorTex", "color", defaults["T_Default_White"]), ""),
        ("MaskMap", LM.tex_object(g, "PavingMaskTex", "data", defaults["T_Default_White_Linear"]), ""),
        ("BumpMap", LM.tex_object(g, "NormalTex", "normal", defaults["T_Default_Normal"]), ""),
        ("GrainMap", LM.tex_object(g, "GrainNormalTex", "normal", defaults["T_Default_Normal"]), ""),
    ]
    inputs = [
        ("P", LM.world_pos(g), ""), ("Cam", g.expr("MaterialExpressionCameraPositionWS"), ""),
        ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""),
    ] + texs + [(n, node, "RGBA") for n, node in vp.items()]
    c = LM.custom(g, PAVING_POLISH, inputs,
                  outputs=(("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"), ("AOOut", "CMOT_FLOAT1")),
                  desc="Ward paving + micro-pitting + macro roughness")
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_NORMAL", outs=("NormalOut",))
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    g.out(g.const(0.0), "MP_METALLIC")
    _restore_phys_mat(mat, old_pm, ctx)
    BM.finish(mat, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def _upgrade_window(mat, mpc, defaults, ctx):
    old_pm = mat.get_editor_property("phys_material")
    ue.mel().delete_all_material_expressions(mat)
    LM.setup(mat)
    g = BM.Graph(mat)
    vp = LM.vparams(g, (
        ("RoomSize", (3.6, 4.3, 3.4, 0)), ("RoomOffset", (0, 0.5, 0, 0)), ("WinA", (0.5, 0.6, 0.1, 0.2)),
        ("WinB", (1.15, 0.4, 0.93, 0.7)), ("GlassTint", (.71, .87, .85, 1)), ("WarmLight", (1, .45, .18, 1)),
        ("NeutralLight", (.91, .75, .51, 1)), ("CoolLight", (.42, .71, 1, 1)), ("DirtColor", (.15, .11, .06, 1)),
    ))
    lamp = g.collection(mpc, "LampStrength")
    inputs = [
        ("P", LM.world_pos(g), ""),
        ("Cam", g.expr("MaterialExpressionCameraPositionWS"), ""),
        ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""),
        ("Lamp", lamp, ""),
    ] + [(n, node, "RGBA") for n, node in vp.items()]
    c = LM.custom(
        g, WINDOW_POLISH, inputs,
        outputs=(("EmissiveOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"), ("SpecOut", "CMOT_FLOAT1")),
        desc="Ward window interior parallax + glass Fresnel + edge grime",
    )
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_EMISSIVE_COLOR", outs=("EmissiveOut",))
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_SPECULAR", outs=("SpecOut",))
    g.out(g.const(0.0), "MP_METALLIC")
    _restore_phys_mat(mat, old_pm, ctx)
    BM.finish(mat, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def _upgrade_character(ctx, ssp):
    mpc = BM.ensure_mpc(ctx)
    dp = import_textures.ensure_defaults(ctx)
    defaults = {k: ue.load(v) for k, v in dp.items()}
    m = ue.create_asset(hero_look.CHAR_MASTER_PATH, unreal.Material, unreal.MaterialFactoryNew())
    old_pm = m.get_editor_property("phys_material")
    ue.mel().delete_all_material_expressions(m)
    LM.setup(m, blend="opaque", two_sided=True, shading="MSM_SUBSURFACE_PROFILE")
    ue.try_set(m, "subsurface_profile", ssp, ctx)

    g = BM.Graph(m)
    uv = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    base_t = g.texture("BaseColorTexture", "color", defaults["T_Default_White"], uv)
    nrm_t = g.texture("NormalTexture", "normal", defaults["T_Default_Normal"], uv)
    mr_t = g.texture("MetallicRoughnessTexture", "data", defaults["T_Default_White_Linear"], uv)
    occ_t = g.texture("OcclusionTexture", "data", defaults["T_Default_White_Linear"], uv)

    base = g.mul(g.vector("BaseColorFactor", (1.0, 1.0, 1.0, 1.0)), base_t, ("RGB",), ("RGB",))
    rough = g.mul(g.scalar("RoughnessFactor", 1.0), g.mask(mr_t, "G", ("RGBA",)))
    metal = g.mul(g.scalar("MetallicFactor", 1.0), g.mask(mr_t, "B", ("RGBA",)))
    occ = g.lerp(g.const(1.0), g.mask(occ_t, "R", ("RGBA",)), g.scalar("OcclusionStrength", 0.5))
    normal = g.lerp(g.const3((0.0, 0.0, 1.0)), nrm_t, g.scalar("NormalScale", 1.05), b_out=("RGB",))

    ins = [
        ("Base", base, ""),
        ("Rough", rough, ""),
        ("Metal", metal, ""),
        ("Occ", occ, ""),
        ("UV0", uv, ""),
        ("N", g.expr("MaterialExpressionPixelNormalWS"), ""),
        ("V", g.expr("MaterialExpressionCameraVectorWS"), ""),
        ("SkinScatter", g.scalar("SkinScatter", 0.95), ""),
        ("SkinRoughMin", g.scalar("SkinRoughnessMin", 0.46), ""),
        ("SkinRoughMax", g.scalar("SkinRoughnessMax", 0.74), ""),
        ("MicroBreakup", g.scalar("MicroBreakup", 0.16), ""),
        ("ClothContrast", g.scalar("ClothContrast", 1.08), ""),
        ("ClothSheen", g.scalar("ClothSheen", 0.05), ""),
        ("UnusedNight", g.collection(mpc, "NightAmount"), ""),
    ]
    hero = LM.custom(
        g, CHAR_HERO_CODE_POLISH, ins,
        outputs=(("RoughOut", "CMOT_FLOAT1"), ("SpecOut", "CMOT_FLOAT1"),
                 ("MaskOut", "CMOT_FLOAT1"), ("OccOut", "CMOT_FLOAT1")),
        desc="Ashfall hero SSS skin + eye cornea gloss + cloth breakup",
        preamble=hero_look.CHAR_HERO_PRE,
    )
    g.out(hero, "MP_BASE_COLOR")
    g.out(normal, "MP_NORMAL")
    g.out(hero, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(hero, "MP_SPECULAR", outs=("SpecOut",))
    g.out(metal, "MP_METALLIC")
    g.out(hero, "MP_AMBIENT_OCCLUSION", outs=("OccOut",))
    g.out(hero, "MP_OPACITY", outs=("MaskOut",))
    g.out(g.const3((0.0, 0.0, 0.0)), "MP_EMISSIVE_COLOR")

    _restore_phys_mat(m, old_pm, ctx)
    BM.finish(m, ("MATUSAGE_SKELETAL_MESH", "MATUSAGE_NANITE", "MATUSAGE_MORPH_TARGETS"), ctx)
    ue.try_set(m, "subsurface_profile", ssp, ctx)
    ue.save(m)
    return m


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("polish_look.run requires Unreal Editor Python environment")

    mpc = BM.ensure_mpc(ctx)
    dp = import_textures.ensure_defaults(ctx)
    defaults = {k: ue.load(v) for k, v in dp.items()}

    upgraded = []
    for name in ("M_WardMasonry", "M_WardWeathered", "M_WardPaving", "M_WardWindow"):
        path = paths.master_path(name)
        mat = ue.load(path)
        if mat is None:
            ctx.error("polish_look: missing master %s" % path)
            continue
        if name == "M_WardMasonry":
            _upgrade_wear(mat, mpc, defaults, ctx, True)
        elif name == "M_WardWeathered":
            _upgrade_wear(mat, mpc, defaults, ctx, False)
        elif name == "M_WardPaving":
            _upgrade_paving(mat, mpc, defaults, ctx)
        elif name == "M_WardWindow":
            _upgrade_window(mat, mpc, defaults, ctx)
        pm = mat.get_editor_property("phys_material")
        upgraded.append({"name": name, "phys_material": pm.get_path_name() if pm else None})
        ctx.info("polish_look: upgraded %s (phys=%s)" % (name, pm.get_name() if pm else "None"))

    ssp = hero_look.ensure_skin_profile(ctx)
    _upgrade_character(ctx, ssp)
    upgraded.append({"name": "M_WardCharacter", "subsurface_profile": hero_look.SKIN_PROFILE_PATH})
    ue.gc()

    report = {"upgraded_masters": upgraded}
    ctx.write_json("polish-look-report.json", report)
    return report
