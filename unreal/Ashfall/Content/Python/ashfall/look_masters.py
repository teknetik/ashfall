"""Look pass masters (1 Dec 2026): M_WardMasonry, M_WardWeathered, M_WardPaving, M_WardTerrain, M_WardFoliage,
M_WardWindow and the rebuilt M_WardDecal. Imported only inside the editor (build_materials.ensure_masters).

Each re-authors what the Unity shader does (see port/NOTES-look.md for the per-master list of what is and is not
reproduced). The surface logic lives in Custom expressions that work in Unity space: Unreal positions and normals
are converted with the contract basis (Unity = (-X, Z, Y) / 100), so the Unity parameter values carry over
unchanged. Textures sampled by world coordinates flip V (Unreal's V runs down the image) and normal maps negate
green again (the importer flips it for Unreal's UV orientation).
"""
import unreal

from . import look, ue

COMMON = r"""
#ifndef WARD_LOOK_COMMON
#define WARD_LOOK_COMMON 1
float WardHash(float3 p) { p = frac(p * .1031); p += dot(p, p.yzx + 33.33); return frac((p.x + p.y) * p.z); }
float WardHash11(float p) { p = frac(p * 0.1031); p *= p + 33.33; p *= p + p; return frac(p); }
float WardNoise(float3 p)
{
    float3 a = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(WardHash(a), WardHash(a + float3(1, 0, 0)), f.x), lerp(WardHash(a + float3(0, 1, 0)), WardHash(a + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(WardHash(a + float3(0, 0, 1)), WardHash(a + float3(1, 0, 1)), f.x), lerp(WardHash(a + float3(0, 1, 1)), WardHash(a + 1), f.x), f.y), f.z);
}
float3 WardU(float3 ue) { return float3(-ue.x, ue.z, ue.y) * 0.01; }      // Unreal cm -> Unity m
float3 WardUN(float3 ue) { return float3(-ue.x, ue.z, ue.y); }            // Unreal direction -> Unity direction
float3 WardUE(float3 u) { return float3(-u.x, u.z, u.y); }                // Unity direction -> Unreal direction
float4 WardSampleGrad(Texture2D T, SamplerState S, float2 uv, float2 dx, float2 dy)
{ return T.SampleGrad(S, float2(uv.x, 1 - uv.y), float2(dx.x, -dx.y), float2(dy.x, -dy.y)); }
float4 WardSample(Texture2D T, SamplerState S, float2 uv) { return T.Sample(S, float2(uv.x, 1 - uv.y)); }
float3 WardUnpackNormal(float4 s, float scale)   // BC5 normal map imported with green flipped -> Unity tangent space
{ float2 xy = (s.xy * 2 - 1) * float2(1, -1) * scale; return float3(xy, sqrt(saturate(1 - dot(xy, xy)))); }
#endif
"""

# ---------------------------------------------------------------------------------------------------------------
WEAR = r"""
float3 pu = WardU(WSDemote(P));
float3 n = normalize(WardUN(Nv));
float4 VC = Parameters.VertexColor + 0 * VCRGB.rgbr;
float3 a = Albedo; float sm = 1 - Rough; float ao = Occ;
float3 wardP = pu * WearA.y;
float broad = WardNoise(wardP + float3(8.2, 1.1, 3.7));
float broken = WardNoise(wardP * 3.17 + float3(1.2, 7.1, 2.3));
float stain = smoothstep(.24, .78, broad * .74 + broken * .26) * WearA.x;
float baseDirt = (1 - smoothstep(.08, WearA.w, pu.y)) * WearA.z * smoothstep(.2, .65, broken);
float wear = saturate(stain + baseDirt);
a *= lerp(float3(1, 1, 1), WearTint.rgb, wear); sm *= 1 - wear * .55;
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
RoughOut = 1 - saturate(sm); AOOut = ao;
return a;
"""

# ---------------------------------------------------------------------------------------------------------------
PAVING = r"""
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
smoothness *= 1 - dust * .7;
float3 wardP = pu * PavE.z;
float broad = WardNoise(wardP + float3(8.2, 1.1, 3.7));
float broken = WardNoise(wardP * 3.17 + float3(1.2, 7.1, 2.3));
float stain = smoothstep(.24, .78, broad * .74 + broken * .26) * PavE.w;
albedo *= lerp(float3(1, 1, 1), WearTint.rgb, stain);
smoothness *= 1 - stain * .55;
float grainW = PavF.y * saturate(1 - dist / PavF.z);
float3 g = WardUnpackNormal(WardSample(GrainMap, GrainMapSampler, pu.xz * PavF.x), 1.0);
nTS = normalize(float3(nTS.xy * (1 - dust * .5) + g.xy * grainW * (0.5 + 0.5 * flagW), nTS.z));
float top = smoothstep(.5, .8, vn.y);
float3 T = lerp(float3(1, 0, 0), float3(0, 0, 1), axis), B = lerp(float3(0, 0, 1), float3(-1, 0, 0), axis);
float3 nU = normalize(lerp(vn, T * nTS.x + B * nTS.y + float3(0, 1, 0) * nTS.z, top));
NormalOut = WardUE(nU);
RoughOut = 1 - saturate(smoothness);
AOOut = lerp(1, mask.g, PavF.w);
return albedo;
"""

# ---------------------------------------------------------------------------------------------------------------
TERRAIN = r"""
float3 Pu = WardU(WSDemote(P));
float3 Cu = WardU(WSDemote(Cam));
float3 Ng = normalize(WardUN(Nv));
float dist = distance(Cu, Pu);
float detailFade = 1.0 - smoothstep(TerD.z, max(TerD.w, TerD.z + 1.0), dist);
float slope = 1.0 - saturate(Ng.y);
float3 dPdx = ddx(Pu), dPdy = ddy(Pu);
float4 macro = WardSample(Geo, GeoSampler, Pu.xz * TerA.y);
float2 rotXZ = float2(Pu.x * 0.8 - Pu.z * 0.6, Pu.x * 0.6 + Pu.z * 0.8);
float4 macro2 = WardSample(Geo, GeoSampler, rotXZ * (TerA.y * 0.27) + 0.31);
float4 mid = WardSample(Geo, GeoSampler, Pu.xz * 0.093 + 0.17);
float skyAccess = saturate(VCRGB.g);
float rockNoise = (macro.r - 0.5) * 0.25 + (mid.r - 0.5) * 0.1 + (macro2.g - 0.5) * 0.1;
float wRock = smoothstep(TerA.w - TerB.x, TerA.w + TerB.x, slope + rockNoise);
float hollow = (1.0 - skyAccess) * 1.5 + (1.0 - smoothstep(0.0, 4.0, Pu.y)) * 0.25;
float sandNoise = 0.5 + (macro.g - 0.505) * 2.0 + (mid.a - 0.49) * 1.0;
float sandMask = (1.0 - smoothstep(0.015, 0.06, slope)) * smoothstep(0.35, 0.65, sandNoise + (TerB.y - 0.5) * 0.6 + hollow * 0.4);
float wSand = (1.0 - wRock) * saturate(sandMask);
float wGravel = saturate(1.0 - wRock - wSand);
// cliff rock: triplanar two-scale sandstone, close-up cracks detail
float midBlend = smoothstep(0.32, 0.67, mid.g * 0.5 + macro.r * 0.5);
float2 warp = (macro.rg - 0.5) * 2.0;
float3 axisSign = 1.0 - 2.0 * step(Ng, -1e-6);
float3 an = abs(Ng);
float3 tw = pow(saturate(an - 0.3), 3.0); tw /= max(dot(tw, 1.0), 1e-5);
float s = TerA.x, s2 = TerA.x * 0.731, d = 1.0 / TerD.x;
float2 uvs[3] = { float2(Pu.z * axisSign.x, Pu.y) + float2(warp.y, 0), float2(Pu.x * axisSign.y, Pu.z) + warp, float2(-Pu.x * axisSign.z, Pu.y) + float2(warp.x, 0) };
float3 rockMid = 0, rockDetail = 0; float3 ts[3];
float streak = 0;
[unroll] for (int i = 0; i < 3; i++)
{
    float2 uv = uvs[i];
    float3 m1 = WardSample(Rock, RockSampler, uv * s).rgb;
    float3 m2 = WardSample(Rock, RockSampler, uv * s2 + float2(0.37, 0.71)).rgb;
    float3 dd = RockDetailMean.rgb; ts[i] = float3(0, 0, 1);
    if (detailFade > 0.001)
    {
        dd = WardSample(Detail, DetailSampler, uv * d).rgb;
        ts[i] = WardUnpackNormal(DetailN.Sample(DetailNSampler, float2(uv.x * d, 1 - uv.y * d)), detailFade * TerE.x / 0.14);
    }
    rockMid += lerp(m1, m2, midBlend) * tw[i];
    rockDetail += dd * tw[i];
}
streak = tw.x * WardSample(Geo, GeoSampler, float2(Pu.z * 0.35, Pu.y * 0.018)).r + tw.z * WardSample(Geo, GeoSampler, float2(Pu.x * 0.35 + 3.1, Pu.y * 0.018)).r;
streak /= max(tw.x + tw.z, 1e-4);
float3 tsX = ts[0], tsY = ts[1], tsZ = ts[2];
tsX.x *= axisSign.x; tsY.x *= axisSign.y; tsZ.x *= -axisSign.z;
tsX = float3(tsX.xy + Ng.zy, tsX.z * an.x);
tsY = float3(tsY.xy + Ng.xz, tsY.z * an.y);
tsZ = float3(tsZ.xy + Ng.xy, tsZ.z * an.z);
float3 rockN = normalize(tsX.zyx * tw.x + tsY.xzy * tw.y + tsZ.xyz * tw.z);
// strata
float warpY = Pu.y + (macro.r - 0.5) * 6.0 + sin(Pu.x * 0.024 + Pu.z * 0.018) * 2.0;
float strataCoord = warpY / TerB.z;
float bandId = floor(strataCoord), bandF = frac(strataCoord);
float bandAA = max(fwidth(strataCoord), 1e-4);
float bandRnd = lerp(WardHash11(bandId - 1.0 + 17.0), WardHash11(bandId + 17.0), saturate(bandF / (bandAA * 1.5)));
float fineCoord = strataCoord * 4.3;
float fineRnd = WardHash11(floor(fineCoord) + 3.1);
float fineFade = saturate(1.0 - fwidth(fineCoord) * 1.5);
float strataAmt = TerB.w * smoothstep(0.1, 0.45, slope);
float bedSeam = (1.0 - smoothstep(0.0, 0.16, bandF)) * saturate(1.0 - bandAA * 2.5);
float fineSeam = (1.0 - smoothstep(0.0, 0.18, frac(fineCoord))) * fineFade;
float strataMix = smoothstep(0.12, 0.88, bandRnd * 0.72 + macro.r * 0.28);
float3 strataTint = lerp(StrataDark.rgb, StrataLight.rgb, strataMix);
strataTint = lerp(float3(1, 1, 1), strataTint * lerp(1.0, lerp(0.86, 1.12, fineRnd), fineFade), strataAmt);
float varnish = smoothstep(0.40, 0.78, streak) * smoothstep(0.15, 1.0, bandF) * smoothstep(0.14, 0.38, slope) * TerC.y;
float rockMidLuma = dot(rockMid, float3(0.2126, 0.7152, 0.0722));
float rockContrastGain = lerp(1.0, clamp(rockMidLuma / 0.32, 0.55, 1.45), saturate(TerC.z - 1.0));
float3 rockAlbedo = rockMid * rockContrastGain * RockTint.rgb * strataTint
                  * lerp(1.0, rockDetail / max(RockDetailMean.rgb, 1e-3), TerD.y * detailFade)
                  * (1.0 - (bedSeam * 0.28 + fineSeam * 0.10) * strataAmt * TerC.w)
                  * (1.0 - varnish * float3(0.58, 0.64, 0.70));
float rockDetailLuma = dot(rockDetail / max(RockDetailMean.rgb, 1e-3), float3(0.2126, 0.7152, 0.0722));
// scree and sand: the Unity layer arrays are not ported; their tuned mean colours carry the far basin
float3 gravelAlbedo = GravelColor.rgb * lerp(1.0, lerp(0.85, 1.15, mid.r), 0.75);
float3 sandAlbedo = Sand.rgb * (0.70 + macro.r * 0.28);
float3 bw = float3(wRock, wGravel, wSand); bw /= max(dot(bw, 1.0), 1e-4);
float3 albedo = rockAlbedo * bw.x + gravelAlbedo * bw.y + sandAlbedo * bw.z;
albedo *= lerp(1.0, lerp(0.82, 1.14, macro2.r), TerA.z);
albedo *= lerp(0.88, 1.1, mid.a);
float3 N = normalize(rockN * bw.x + Ng * (bw.y + bw.z));
float rockSmooth = saturate(TerE.y + (rockDetailLuma - 0.85) * 0.12 * detailFade + varnish * 0.16);
float smoothness = rockSmooth * bw.x + 0.12 * (bw.y + bw.z);
float strataCreviceAO = 1.0 - saturate(bedSeam * 0.50 + fineSeam * 0.18) * strataAmt * TerC.w;
float midRockCreviceAO = lerp(1.0 - 0.36 * TerC.w, 1.0, smoothstep(0.18, 0.62, rockMidLuma));
float rockAO = lerp(1.0, lerp(0.56, 1.0, saturate(rockDetailLuma)), detailFade) * strataCreviceAO * midRockCreviceAO;
float ao = rockAO * bw.x + 0.9 * (bw.y + bw.z);
ao *= lerp(0.76, 1.0, macro.r);
ao = saturate(ao) * lerp(1.0, skyAccess, TerE.z);
float ledgeProfile = bandF * bandF + smoothstep(0.72, 0.96, bandF) * 0.55;
float ledge = TerC.x * 0.34 * ledgeProfile * strataAmt * saturate(1.0 - bandAA * 3.0);
float h = (dot(rockMid, float3(0.21, 0.72, 0.07)) * TerE.x + ledge) * bw.x * saturate(1.0 - dist / 520.0);
float3 r1 = cross(dPdy, N), r2 = cross(N, dPdx);
float det = dot(dPdx, r1);
float3 grad = (ddx(h) * r1 + ddy(h) * r2) * sign(det) / max(abs(det), 1e-5);
N = normalize(N - clamp(grad, -0.55, 0.55));
NormalOut = WardUE(N);
RoughOut = 1 - smoothness;
AOOut = ao;
return albedo;
"""

# ---------------------------------------------------------------------------------------------------------------
WINDOW = r"""
float3 pu = WardU(WSDemote(P));
float3 cell = floor((pu - RoomOffset.xyz) / max(RoomSize.xyz, 0.1));
float h1 = WardHash(cell * 1.37 + RoomSize.w * 0.113 + 0.7);
float h2 = WardHash(cell * 2.11 + RoomSize.w * 0.37 + 4.1);
float h3 = WardHash(cell * 0.73 + RoomSize.w * 0.51 + 9.2);
float3 f = frac((pu - RoomOffset.xyz) / max(RoomSize.xyz, 0.1));
float lit = step(h1, WinA.x);
float3 col = h2 < WinA.z ? CoolLight.rgb : (h2 < WinA.z + WinA.w ? NeutralLight.rgb : WarmLight.rgb);
float blind = step(h3, WinA.y);
float blindCover = blind * smoothstep(0.55, 0.6, f.y + h3 * 0.3);         // a lowered blind covers the top of the pane
float vign = 0.55 + 0.45 * saturate(1 - abs(f.y - 0.45) * 1.6);          // brighter mid-room, darker floor and ceiling
float3 day = col * 0.035 * WinB.x * (0.5 + 0.5 * h2) * vign;
float3 night = col * lit * 0.7 * vign;
float3 e = lerp(day, night, saturate(Lamp)) * (1 - blindCover * 0.65);
return e;
"""

# ---------------------------------------------------------------------------------------------------------------
DECAL_UV = r"""
float2 u = float2(TC.y, TC.x);                     // Unreal decal UV (local Z, local Y) -> Unity (u along +X, v along +Y)
u.x = lerp(u.x, 1 - u.x, Flip);
u = u * DecalUV.xy + DecalUV.zw;
float3 n = normalize(cross(ddx(WP), ddy(WP)));     // receiving surface normal from the depth-reconstructed position
float3 ax = DCol.xyz; ax = dot(ax, ax) > 1e-6 ? normalize(ax) : float3(0, 0, 1);
float ang = degrees(acos(saturate(abs(dot(n, ax)))));
float fade = DecalAngle.x >= 179.0 ? 1.0 : 1.0 - saturate((ang - DecalAngle.x) / max(DecalAngle.y - DecalAngle.x, 1e-3));
FadeOut = fade * saturate(DCol.a);
return float2(u.x, 1 - u.y);
"""

CANOPY = r"""
float3 a = Albedo; float ao = Occ;
if (CanopyB.z > 0.5)          // Ward Canopy only: vertex RGBA = season, jitter, dryness, crown occlusion
{
    float4 cv = Parameters.VertexColor + 0 * VCRGB.rgbr;
    float season = saturate(cv.r * CanopyA.x + CanopyA.y);
    a = lerp(a, Season * BaseColor.rgb, season);
    a *= 1.0 + (cv.g * 2.0 - 1.0) * CanopyA.z;
    a = lerp(a, a * DryColor.rgb, saturate(cv.b * CanopyA.w));
    ao = min(ao, lerp(1.0, cv.a, CanopyB.x));
    a *= lerp(1.0, cv.a, CanopyB.y);
}
float luma = dot(a, float3(0.2126, 0.7152, 0.0722));
a = max(0, lerp(luma.xxx, a, Saturation));
AOOut = ao;
return a;
"""

FOLIAGE_WIND = r"""
float3 p = WSDemote(P);
float3 o = WSDemote(O);
float hgt = saturate((p.z - o.z) / max(Bend * 100.0, 1.0));
float phase = dot(o.xy, float2(0.0037, 0.0051)) + dot(p, float3(0.011, 0.013, 0.007));
float sway = sin(T * 1.3 + phase) * 0.6 + sin(T * 2.7 + phase * 1.7) * 0.4;
float flutter = sin(T * 9.0 + dot(p, float3(0.21, 0.17, 0.13))) * Flutter * 100.0;
float3 dir = W.xyz; dir = dot(dir, dir) > 1e-6 ? normalize(dir) : float3(1, 0, 0);
return dir * (Strength * 100.0 * W.w * hgt * hgt * (0.55 + 0.45 * sway)) + float3(0, 0, 1) * flutter * hgt;
"""


# ---------------------------------------------------------------------------------------------------------------

def custom(g, code, inputs, output_type="CMOT_FLOAT3", outputs=(), desc="", preamble=None):
    """MaterialExpressionCustom with named inputs [(name, node, out_pin)] and additional outputs [(name, type)]."""
    e = g.expr("MaterialExpressionCustom")
    e.set_editor_property("description", desc)
    e.set_editor_property("code", code)
    e.set_editor_property("preamble", COMMON if preamble is None else preamble)
    e.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", output_type))
    ins = []
    for name, _node, _pin in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", unreal.Name(name))
        ins.append(ci)
    e.set_editor_property("inputs", ins)
    outs = []
    for name, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", unreal.Name(name))
        co.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", t))
        outs.append(co)
    if outs:
        e.set_editor_property("additional_outputs", outs)
    for name, node, pin in inputs:
        g.link(node, e, outs=(pin,), ins=(name,))
    return e


def tex_object(g, name, role, default_tex):
    from .build_materials import SAMPLER
    return g.expr("MaterialExpressionTextureObjectParameter", parameter_name=unreal.Name(name), texture=default_tex,
                  sampler_type=ue.enum_value("MaterialSamplerType", *SAMPLER[role]))


def world_pos(g, camera_relative=False):
    e = g.expr("MaterialExpressionWorldPosition")
    if camera_relative:
        e.set_editor_property("world_position_shader_offset",
                              ue.enum_value("WorldPositionIncludedOffsets", "WPT_CAMERA_RELATIVE"))
    return e


def vparams(g, names_defaults):
    return {n: g.vector(n, d) for n, d in names_defaults}


def setup(material, blend="opaque", two_sided=False, tangent_normal=True, shading=None):
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    material.set_editor_property("blend_mode", ue.enum_value(
        "BlendMode", {"opaque": "BLEND_OPAQUE", "mask": "BLEND_MASKED"}[blend]))
    material.set_editor_property("two_sided", bool(two_sided))
    material.set_editor_property("tangent_space_normal", bool(tangent_normal))
    if shading:
        material.set_editor_property("shading_model", ue.enum_value("MaterialShadingModel", shading))


# --- masters --------------------------------------------------------------------------------------------------

def build_wear(material, mpc, defaults, ctx, masonry):
    from . import build_materials as B
    ue.mel().delete_all_material_expressions(material)
    setup(material)
    g = B.Graph(material)
    core = B.standard_core(g, mpc, defaults, alpha="opaque")
    vp = vparams(g, (("WearA", (0.42, 0.22, 0.0, 1.35)), ("WearTint", (0.57, 0.52, 0.44, 1)),
                     ("BlockA", (1, 1, 0.5, 0.45)), ("StreakA", (0.45, 0.125, 1, 1)), ("EdgeA", (1, 24, 0.6, 0)),
                     ("DustTint", (0.8, 0.68, 0.52, 1)), ("StreakTint", (0.46, 0.42, 0.37, 1)),
                     ("DepositTint", (1.12, 1.1, 1.05, 1)), ("RustTint", (0.62, 0.38, 0.24, 1)),
                     ("EdgeTint", (1.2, 1.16, 1.08, 1))))
    streak = tex_object(g, "StreakTex", "data", defaults["T_Default_Black_Linear"])
    uv1 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=1)
    uv2 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=2)
    inputs = [("Albedo", core["base_rgb"], ""), ("Rough", core["rough"], ""), ("Occ", core["occ"], ""),
              ("P", world_pos(g), ""), ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""),
              ("VCRGB", g.expr("MaterialExpressionVertexColor"), ""), ("UV1", uv1, ""), ("UV2", uv2, ""),
              ("Streak", streak, "")] + [(n, node, "RGBA") for n, node in vp.items()]
    c = custom(g, WEAR, inputs, outputs=(("RoughOut", "CMOT_FLOAT1"), ("AOOut", "CMOT_FLOAT1")), desc="Ward wear")
    if not masonry:
        # Weathered Lit has no masonry channels: the EdgeA.w switch is 0 in every weathered instance (default above).
        pass
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    B.out_standard_rest(g, core, skip=("base", "rough", "occ"))
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_paving(material, mpc, defaults, ctx):
    from . import build_materials as B
    ue.mel().delete_all_material_expressions(material)
    setup(material, tangent_normal=False)
    g = B.Graph(material)
    vp = vparams(g, (("BaseColor", (1, 1, 1, 1)), ("PavA", (4, 8, 1, 1)), ("PavB", (0, 0, 0.1, 0.8)),
                     ("PavC", (0.3, 30, 1.3, 1)), ("PavD", (23, 61, 0.18, 1)), ("PavE", (0.38, 0.8, 0.24, 0.58)),
                     ("PavF", (1.25, 1.4, 18, 0.8)), ("PavG", (1, 2048, 0, 0)), ("JointTint", (0.86, 0.82, 0.76, 1)),
                     ("FlagCool", (0.91, 0.95, 1.05, 1)), ("FlagWarm", (1.09, 0.98, 0.85, 1)),
                     ("MacroCool", (0.85, 0.91, 1, 1)), ("MacroWarm", (1.14, 1, 0.83, 1)),
                     ("DustColor", (0.6, 0.45, 0.27, 1)), ("WearTint", (0.22, 0.2, 0.14, 1))))
    texs = [("BaseMap", tex_object(g, "BaseColorTex", "color", defaults["T_Default_White"]), ""),
            ("MaskMap", tex_object(g, "PavingMaskTex", "data", defaults["T_Default_White_Linear"]), ""),
            ("BumpMap", tex_object(g, "NormalTex", "normal", defaults["T_Default_Normal"]), ""),
            ("GrainMap", tex_object(g, "GrainNormalTex", "normal", defaults["T_Default_Normal"]), "")]
    inputs = [("P", world_pos(g), ""), ("Cam", g.expr("MaterialExpressionCameraPositionWS"), ""),
              ("Nv", g.expr("MaterialExpressionVertexNormalWS"), "")] + texs + [(n, node, "RGBA") for n, node in vp.items()]
    c = custom(g, PAVING, inputs, outputs=(("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"),
                                           ("AOOut", "CMOT_FLOAT1")), desc="Ward paving")
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_NORMAL", outs=("NormalOut",))
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    g.out(g.const(0.0), "MP_METALLIC")
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_terrain(material, mpc, defaults, ctx):
    from . import build_materials as B
    ue.mel().delete_all_material_expressions(material)
    setup(material, tangent_normal=False)
    g = B.Graph(material)
    vp = vparams(g, (("TerA", (0.073, 0.009, 0.35, 0.075)), ("TerB", (0.035, 0.5, 1.7, 1)),
                     ("TerC", (0.35, 0.3, 1.3, 0.65)), ("TerD", (3.2, 0.6, 40, 140)), ("TerE", (0.14, 0.12, 1, 0)),
                     ("StrataDark", (.73, .65, .56, 0)), ("StrataLight", (1.13, 1.03, .87, 0)),
                     ("RockDetailMean", (.641, .359, .177, 0)), ("RockTint", (1, 1, 1, 1)), ("Sand", (.59, .46, .30, 1)),
                     ("GravelColor", (.55, .44, .31, 1))))
    texs = [("Rock", tex_object(g, "RockTex", "color", defaults["T_Default_White"]), ""),
            ("Geo", tex_object(g, "GeologyTex", "data", defaults["T_Default_Grey_Linear"]), ""),
            ("Detail", tex_object(g, "RockDetailTex", "color", defaults["T_Default_White"]), ""),
            ("DetailN", tex_object(g, "RockDetailNormalTex", "normal", defaults["T_Default_Normal"]), "")]
    inputs = [("P", world_pos(g), ""), ("Cam", g.expr("MaterialExpressionCameraPositionWS"), ""),
              ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""), ("VCRGB", g.expr("MaterialExpressionVertexColor"), "")] \
        + texs + [(n, node, "RGBA") for n, node in vp.items()]
    c = custom(g, TERRAIN, inputs, outputs=(("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"),
                                            ("AOOut", "CMOT_FLOAT1")), desc="Ward desert terrain")
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_NORMAL", outs=("NormalOut",))
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    g.out(g.const(0.0), "MP_METALLIC")
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_foliage(material, mpc, defaults, ctx):
    from . import build_materials as B
    ue.mel().delete_all_material_expressions(material)
    setup(material, blend="mask", two_sided=True, shading="MSM_TWO_SIDED_FOLIAGE")
    material.set_editor_property("opacity_mask_clip_value", B.MASK_CLIP_VALUE)
    g = B.Graph(material)
    uv = B._uv(g)
    core = B.standard_core(g, mpc, defaults, alpha="mask", uv=uv)
    season = g.texture("SeasonTex", "color", defaults["T_Default_White"], uv)
    vp = vparams(g, (("BaseColor", (1, 1, 1, 1)), ("CanopyA", (1, 0, 0, 0)), ("CanopyB", (1, 0.3, 0, 0)),
                     ("DryColor", (0.62, 0.46, 0.32, 1))))
    c = custom(g, CANOPY, [("Albedo", core["base_rgb"], ""), ("Occ", core["occ"], ""), ("Season", season, "RGB"),
                           ("VCRGB", g.expr("MaterialExpressionVertexColor"), ""),
                           ("Saturation", g.scalar("Saturation", 1.0), "")] + [(n, node, "RGBA") for n, node in vp.items()],
               outputs=(("AOOut", "CMOT_FLOAT1"),), desc="Ward canopy season, jitter, dryness, crown AO")
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    sss = g.mul(c, g.scalar("Translucency", 0.25))
    g.out(g.mul(sss, g.const(2.0)), "MP_SUBSURFACE_COLOR")
    wind = custom(g, FOLIAGE_WIND, [("P", world_pos(g), ""), ("O", g.expr("MaterialExpressionObjectPositionWS"), ""),
                                    ("T", g.expr("MaterialExpressionTime"), ""), ("W", g.collection(mpc, "Wind"), ""),
                                    ("Strength", g.scalar("WindStrength", 0.05), ""),
                                    ("Flutter", g.scalar("LeafFlutter", 0.005), ""),
                                    ("Bend", g.scalar("BendHeight", 1.0), "")], desc="Ward foliage wind")
    g.out(wind, "MP_WORLD_POSITION_OFFSET")
    B.out_standard_rest(g, core, skip=("base", "occ"))
    # Nanite usage is required: planters, hill beds and crop frames mix an opaque slot with a plant slot, so the mesh is
    # Nanite. Without the flag a cooked build draws the default material (the editor patches it at run time, which hid
    # this in uncooked captures).
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_window(material, mpc, defaults, ctx):
    from . import build_materials as B
    ue.mel().delete_all_material_expressions(material)
    setup(material)
    g = B.Graph(material)
    vp = vparams(g, (("RoomSize", (3.6, 4.3, 3.4, 0)), ("RoomOffset", (0, 0.5, 0, 0)), ("WinA", (0.5, 0.6, 0.1, 0.2)),
                     ("WinB", (1.15, 0.4, 0.93, 0.7)), ("GlassTint", (.71, .87, .85, 1)), ("WarmLight", (1, .45, .18, 1)),
                     ("NeutralLight", (.91, .75, .51, 1)), ("CoolLight", (.42, .71, 1, 1)), ("DirtColor", (.15, .11, .06, 1))))
    lamp = g.collection(mpc, "LampStrength")
    e = custom(g, WINDOW, [("P", world_pos(g), ""), ("Lamp", lamp, "")] + [(n, node, "RGBA") for n, node in vp.items()],
               desc="Ward window interior")
    g.out(e, "MP_EMISSIVE_COLOR")
    glass = g.mul(g.mask(vp["GlassTint"], "RGB", ("RGBA",)), g.const(0.05))
    dirt = g.mul(g.mask(vp["DirtColor"], "RGB", ("RGBA",)), g.const(0.6))
    g.out(g.lerp(glass, dirt, g.mask(vp["WinB"], "G", ("RGBA",)), alpha_out=("",)), "MP_BASE_COLOR")
    g.out(g.one_minus(g.mask(vp["WinB"], "B", ("RGBA",))), "MP_ROUGHNESS")
    g.out(g.const(0.0), "MP_METALLIC")
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def build_decal(material, defaults, ctx):
    """Deferred decal: Base_Map colour and alpha, Unity UV orientation and atlas cell, Unity angle fade and fade
    factor (the decal actor's DecalColor carries the projection axis and the fade factor). Writes base colour only,
    as the Unity decals (Normal_Blend 0) do."""
    from . import build_materials as B
    lib = ue.mel()
    lib.delete_all_material_expressions(material)
    material.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_DEFERRED_DECAL"))
    material.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_TRANSLUCENT"))
    g = B.Graph(material)
    tc = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    uvc = custom(g, DECAL_UV, [("TC", tc, ""), ("DecalUV", g.vector("DecalUV", (1, 1, 0, 0)), "RGBA"),
                               ("DecalAngle", g.vector("DecalAngle", (180, 180, 0, 0)), "RGBA"),
                               ("Flip", g.scalar("DecalFlipU", 0.0), ""),
                               ("DCol", g.expr("MaterialExpressionDecalColor"), "RGBA"),
                               ("WP", world_pos(g, camera_relative=True), "")],
                 output_type="CMOT_FLOAT2", outputs=(("FadeOut", "CMOT_FLOAT1"),), desc="Ward decal UV and fade")
    base_tex = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uvc)
    base = g.mul(g.vector("BaseColor", (1.0, 1.0, 1.0, 1.0)), base_tex, B.RGBA, B.RGBA)
    g.out(g.mask(base, "RGB"), "MP_BASE_COLOR")
    g.out(g.mul(g.mask(base, "A"), uvc, b_out=("FadeOut",)), "MP_OPACITY")
    B.finish(material, (), ctx)


# ---------------------------------------------------------------------------------------------------------------
# World port (1 Dec 2026): Outer Berms walkable ground (Unity Berms Ground V2/V3 re-authored; see ground.py).
BERMS_PRE = r"""
#ifndef WARD_BERMS_PRE
#define WARD_BERMS_PRE 1
float BgHash11(float p) { p = frac(p * 0.1031); p *= p + 33.33; p *= p + p; return frac(p); }
float2 BgHash12(float n) { float3 p3 = frac(float3(n, n, n) * float3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return frac((p3.xx + p3.yz) * p3.zy); }
float BgHash21(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float3 BgHash32(float2 p) { float3 p3 = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yxz + 33.33); return frac((p3.xxy + p3.yzz) * p3.zyx); }
float3 BgNoiseGrad(float2 p)
{
    float2 i = floor(p), f = frac(p), u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);
    float a = BgHash21(i), b = BgHash21(i + float2(1, 0)), c = BgHash21(i + float2(0, 1)), d = BgHash21(i + float2(1, 1));
    float k1 = b - a, k2 = c - a, k3 = a - b - c + d;
    return float3(a + k1 * u.x + k2 * u.y + k3 * u.x * u.y, du * float2(k1 + k3 * u.y, k2 + k3 * u.x));
}
float4 BgCells(float2 p)   // edge distance, cell random, tilt
{
    float2 i = floor(p), f = p - i; float f1 = 8.0, f2 = 8.0; float3 cell = 0;
    [unroll] for (int y = -1; y <= 1; y++) [unroll] for (int x = -1; x <= 1; x++)
    {
        float2 o = float2(x, y); float3 h = BgHash32(i + o); float2 d = o + h.xy - f; float q = dot(d, d);
        if (q < f1) { f2 = f1; f1 = q; cell = h; } else if (q < f2) f2 = q;
    }
    return float4(sqrt(f2) - sqrt(f1), cell.z, cell.xy * 2.0 - 1.0);
}
float BgLine(float e, float width, float footprint) { float w = max(width, footprint); return (1.0 - smoothstep(w * 0.35, w, e)) * width / w; }
float3 BgUp(float3 n, float3 ts) { float3 t = normalize(float3(1, 0, 0) - n * n.x); float3 bt = cross(t, n); return normalize(t * ts.x + bt * ts.y + n * ts.z); }
// Index-bombed layer tap (two offsets cross-faded along the texture's own height), Unity-space uv/derivatives.
void BgLayer(Texture2D AH, SamplerState SA, Texture2D NR, SamplerState SN, float2 uv, float2 dx, float2 dy, float layer, float k, out float4 ah, out float4 nra)
{
    float i = floor(k), f = frac(k);
    float2 oA = BgHash12(i + layer * 17.0) * 11.3, oB = BgHash12(i + 1.0 + layer * 17.0) * 11.3;
    float blend = smoothstep(0.35, 0.65, f);
    float4 aA = 0, nA = 0, aB = 0, nB = 0;
    [branch] if (blend < 0.999) { aA = WardSampleGrad(AH, SA, uv + oA, dx, dy); nA = WardSampleGrad(NR, SN, uv + oA, dx, dy); }
    [branch] if (blend > 0.001) { aB = WardSampleGrad(AH, SA, uv + oB, dx, dy); nB = WardSampleGrad(NR, SN, uv + oB, dx, dy); }
    blend = saturate(blend + (aB.a - aA.a) * 0.35 * step(0.001, blend) * step(blend, 0.999));
    ah = lerp(aA, aB, blend); nra = lerp(nA, nB, blend);
}
void BgLayerOrMean(Texture2D AH, SamplerState SA, Texture2D NR, SamplerState SN, float w, float fade, float size, float layer, float k,
                   float3 P, float3 dPdx, float3 dPdy, float3 meanLin, float rough, out float4 ah, out float4 nra)
{
    ah = float4(meanLin, 0.5); nra = float4(0.5, 0.5, rough, 1.0);
    [branch] if (w > 0.001 && fade > 0.001) { float s = 1.0 / size; BgLayer(AH, SA, NR, SN, P.xz * s, dPdx.xz * s, dPdy.xz * s, layer, k, ah, nra); }
}
float3 BgRelief(Texture2D T, SamplerState S, float3 N, float2 uv, float2 texel, float4 rect, float depth, float strength)
{
    [branch] if (strength <= 0.0) return N;
    float2 dx = ddx(uv), dy = ddy(uv);
    float2 stp = max(texel, max(abs(dx), abs(dy)));
    float h0 = WardSampleGrad(T, S, uv, dx, dy).g, hx = WardSampleGrad(T, S, uv + float2(stp.x, 0), dx, dy).g, hz = WardSampleGrad(T, S, uv + float2(0, stp.y), dx, dy).g;
    float2 grad = float2(hx - h0, hz - h0) * depth / (stp / rect.zw) * strength;
    return normalize(N - float3(grad.x, 0, grad.y));
}
#endif
"""

BERMS = r"""
float3 Pw = WardU(WSDemote(P));
float3 Cu = WardU(WSDemote(Cam));
float3 Ng = normalize(WardUN(Nv));
float skyAccess = saturate(VC.g);
float dist = distance(Cu, Pw);
float fade = 1.0 - smoothstep(BgG.z, max(BgG.w, BgG.z + 1.0), dist);
float3 dPdx = ddx(Pw), dPdy = ddy(Pw);
float px = length(fwidth(Pw.xz));
// splats (world XZ over SplatRect) and the border band
float2 uv = (Pw.xz - SplatRect.xy) * SplatRect.zw;
float inside = step(0.0, uv.x) * step(uv.x, 1.0) * step(0.0, uv.y) * step(uv.y, 1.0);
float4 s1 = WardSample(Splat, SplatSampler, saturate(uv)) * inside;
float4 s2 = WardSample(Splat2, Splat2Sampler, saturate(uv));
s2 = lerp(float4(0, 0.5, 0, 0), s2, inside);
float2 ed = min(uv, 1 - uv) / SplatRect.zw;
float edge = lerp(1.0, saturate(1 - min(ed.x, ed.y) / max(BgA.x, .001)), inside);
float inner = 1.0 - edge;
float packed = (1.0 - lerp(1.0, s1.a, inside)) * inner;
float slope = lerp(1.0 - saturate(Ng.y), s2.a * 0.5, inside);
// region masks (variety pass)
float2 vuv = (Pw.xz - VarRect.xy) * VarRect.zw;
float vIn = step(0.0, vuv.x) * step(vuv.x, 1.0) * step(0.0, vuv.y) * step(vuv.y, 1.0) * BgH.y;
float4 vA = 0, vB = float4(0, 0.5, 0, 0);
[branch] if (vIn > 0.0) { vA = WardSample(VarA, VarASampler, vuv) * vIn; vB = WardSample(VarB, VarBSampler, vuv); vB.rba *= vIn; }
float rClay = vA.r, rHard = vA.g, rWind = vA.b, rFan = vA.a, rTrack = vB.a, rVarnish = vB.r, rScorch = vB.b;
float rSum = rClay + rHard + rWind + rFan + rTrack; float rN = rSum > 1.0 ? 1.0 / rSum : 1.0;
rClay *= rN; rHard *= rN; rWind *= rN; rFan *= rN; rTrack *= rN;
float rKeep = 1.0 - min(rSum, 1.0);
packed = saturate(packed + rTrack * BgI.x + rHard * 0.45);
// macro variation
float4 macro = WardSample(Geo, GeoSampler, Pw.xz * BgF.z);
float2 rotXZ = float2(Pw.x * 0.8 - Pw.z * 0.6, Pw.x * 0.6 + Pw.z * 0.8);
float4 macro2 = WardSample(Geo, GeoSampler, rotXZ * (BgF.z * 0.27) + 0.31);
float4 mid = WardSample(Geo, GeoSampler, Pw.xz * 0.093 + 0.17);
// natural masks
float rockNoise = (macro.r - 0.5) * 0.25 + (mid.r - 0.5) * 0.1 + (macro2.g - 0.5) * 0.1;
float rockSlope = lerp(BgC.w, BgD.x, edge);
float wRockN = smoothstep(rockSlope - BgD.y, rockSlope + BgD.y, slope + rockNoise);
float hollow = (1.0 - skyAccess) * 1.5 + (1.0 - smoothstep(0.0, 4.0, Pw.y)) * 0.25;
float sandNoise = 0.5 + (macro.g - 0.505) * 2.0 + (mid.a - 0.49) * 1.0;
float sandMask = (1.0 - smoothstep(0.015, 0.06, slope)) * smoothstep(0.35, 0.65, sandNoise + (BgD.z - 0.5) * 0.6 + hollow * 0.4) * lerp(BgC.z, 1.0, edge);
float wSandN = (1.0 - wRockN) * saturate(sandMask);
float wScreeN = saturate(1.0 - wRockN - wSandN);
// painted features
float road = s1.r * inner, sandP = s1.g * inner, crust = s1.b * inner, loose = s2.r * inner;
float painted = road + sandP + crust; float pn = painted > 1.0 ? 1.0 / painted : 1.0;
road *= pn; sandP *= pn; crust *= pn;
float natural = saturate(1.0 - road - sandP - crust) * (1.0 - loose);
float wRock = wRockN * natural, wScree = wScreeN * natural, wSand = wSandN * natural + sandP * (1.0 - loose);
float wRoad = road * (1.0 - loose), wCrust = crust * (1.0 - loose), wLoose = loose;
float wHardR = rHard + rTrack;
wRock *= rKeep; wScree *= rKeep; wSand = wSand * rKeep + rWind;
wRoad = wRoad * rKeep + wHardR; wCrust = wCrust * rKeep + rClay; wLoose = wLoose * rKeep + rFan;
// rock: triplanar two-scale sandstone, close-range detail
float3 rockMid = 0, rockDetail = RockDetailMean.rgb, rockN = Ng;
float midBlend = smoothstep(0.32, 0.67, mid.g * 0.5 + macro.r * 0.5);
float2 warp = (macro.rg - 0.5) * 2.0;
float3 axisSign = 1.0 - 2.0 * step(Ng, -1e-6);
float3 an = abs(Ng);
float3 tw = pow(saturate(an - 0.3), 3.0); tw /= max(dot(tw, 1.0), 1e-5); tw *= step(0.02, tw); tw /= max(dot(tw, 1.0), 1e-5);
[branch] if (wRock > 0.001)
{
    float2 uvs[3] = { float2(Pw.z * axisSign.x, Pw.y) + float2(warp.y, 0), float2(Pw.x * axisSign.y, Pw.z) + warp, float2(-Pw.x * axisSign.z, Pw.y) + float2(warp.x, 0) };
    float3 ts[3]; float3 rd = 0;
    float sc1 = BgD.w, sc2 = BgD.w * 0.731, dsz = 1.0 / BgE.y;
    [unroll] for (int i = 0; i < 3; i++)
    {
        ts[i] = float3(0, 0, 1);
        float3 dd = RockDetailMean.rgb;
        [branch] if (tw[i] > 0.0)
        {
            float3 m1 = WardSample(Rock, RockSampler, uvs[i] * sc1).rgb;
            float3 m2 = WardSample(Rock, RockSampler, uvs[i] * sc2 + float2(0.37, 0.71)).rgb;
            rockMid += lerp(m1, m2, midBlend) * tw[i];
            [branch] if (fade > 0.001)
            {
                dd = WardSample(Detail, DetailSampler, uvs[i] * dsz).rgb;
                ts[i] = WardUnpackNormal(WardSample(DetailN, DetailNSampler, uvs[i] * dsz), fade * BgE.x / 0.14);
            }
        }
        rd += dd * tw[i];
    }
    rockDetail = rd;
    float3 tsX = ts[0], tsY = ts[1], tsZ = ts[2];
    tsX.x *= axisSign.x; tsY.x *= axisSign.y; tsZ.x *= -axisSign.z;
    tsX = float3(tsX.xy + Ng.zy, tsX.z * an.x); tsY = float3(tsY.xy + Ng.xz, tsY.z * an.y); tsZ = float3(tsZ.xy + Ng.xy, tsZ.z * an.z);
    rockN = normalize(tsX.zyx * tw.x + tsY.xzy * tw.y + tsZ.xyz * tw.z);
}
float warpY = Pw.y + (macro.r - 0.5) * 6.0 + sin(Pw.x * 0.024 + Pw.z * 0.018) * 2.0;
float strataCoord = warpY / BgF.x;
float bandId = floor(strataCoord), bandF = frac(strataCoord);
float bandAA = max(fwidth(strataCoord), 1e-4);
float bandRnd = lerp(BgHash11(bandId - 1.0 + 17.0), BgHash11(bandId + 17.0), saturate(bandF / (bandAA * 1.5)));
float strataAmt = BgF.y * smoothstep(0.1, 0.45, slope);
float bedSeam = (1.0 - smoothstep(0.0, 0.16, bandF)) * saturate(1.0 - bandAA * 2.5) * strataAmt;
float strataMix = smoothstep(0.14, 0.86, bandRnd * 0.7 + macro.r * 0.3);
float3 strataTint = lerp(float3(1, 1, 1), lerp(StrataDark.rgb, StrataLight.rgb, strataMix), strataAmt);
float3 rockAlbedo = rockMid * RockTint.rgb * strataTint * lerp(1.0, rockDetail / max(RockDetailMean.rgb, 1e-3), BgE.z * fade) * (1.0 - bedSeam * 0.22 * BgJ.y);
float rockDetailLuma = dot(rockDetail / max(RockDetailMean.rgb, 1e-3), float3(0.2126, 0.7152, 0.0722));
// ground layers (scree, sand, road, crust, loose)
float k = mid.r * 8.0;
float4 scA, scN, saA, saN, roA, roN, crA, crN, loA, loN;
BgLayerOrMean(AH0, AH0Sampler, NR0, NR0Sampler, wScree, fade, LayerSize.x, 0, k, Pw, dPdx, dPdy, GravelMean.rgb, .85, scA, scN);
BgLayerOrMean(AH1, AH0Sampler, NR1, NR0Sampler, wSand, fade, LayerSize.y, 1, k + 3.7, Pw, dPdx, dPdy, SandMean.rgb, .9, saA, saN);
BgLayerOrMean(AH2, AH0Sampler, NR2, NR0Sampler, wRoad, fade, LayerSize.z, 2, k + 1.9, Pw, dPdx, dPdy, RoadMean.rgb, .87, roA, roN);
BgLayerOrMean(AH3, AH0Sampler, NR3, NR0Sampler, wCrust, fade, LayerSize.w, 3, k + 5.3, Pw, dPdx, dPdy, CrustMean.rgb, .83, crA, crN);
BgLayerOrMean(AH4, AH0Sampler, NR4, NR0Sampler, wLoose, fade, BgB.x, 4, k + 2.6, Pw, dPdx, dPdy, LooseMean.rgb, .9, loA, loN);
float3 screeAlb = GravelColor.rgb * lerp(1.0, min(scA.rgb / max(GravelMean.rgb, 1e-3), 1.8), 0.75 * fade);
float3 sandTex = lerp(1.0, min(saA.rgb / max(SandMean.rgb, 1e-3), 1.8), fade);
float3 sandAlb = Sand.rgb * (0.70 + macro.r * 0.28) * sandTex;
float3 roadTex = lerp(1.0, min(roA.rgb / max(RoadMean.rgb, 1e-3), 1.8), BgC.x * fade);
float3 roadAlb = RoadColor.rgb * roadTex;
float3 crustTex = lerp(1.0, min(crA.rgb / max(CrustMean.rgb, 1e-3), 1.8), fade);
float3 crustAlb = CrustColor.rgb * crustTex;
float lagness = saturate(s2.b / max(s2.r, 1e-3));
float3 looseTex = lerp(1.0, min(loA.rgb / max(LooseMean.rgb, 1e-3), 1.8), BgC.y * fade);
float3 looseAlb = lerp(LooseColor.rgb, LagColor.rgb, lagness) * looseTex;
sandAlb = lerp(sandAlb, DriftColor.rgb * sandTex, saturate(sandP * (1.0 - loose) / max(wSand, 1e-4)));
sandAlb = lerp(sandAlb, WindSandColor.rgb * sandTex, saturate(rWind / max(wSand, 1e-4)));
roadAlb = lerp(roadAlb, lerp(HardpanColor.rgb, TrackColor.rgb, saturate(rTrack / max(wHardR, 1e-4))) * roadTex, saturate(wHardR / max(wRoad, 1e-4)));
crustAlb = lerp(crustAlb, ClayColor.rgb * crustTex, saturate(rClay / max(wCrust, 1e-4)));
looseAlb = lerp(looseAlb, lerp(FanColor.rgb, VarnishColor.rgb, saturate(rVarnish)) * looseTex, saturate(rFan / max(wLoose, 1e-4)));
float varnishNat = saturate(rVarnish) * BgH.w;
screeAlb *= lerp(float3(1, 1, 1), VarnishColor.rgb / max(GravelColor.rgb, 1e-3), varnishNat);
rockAlbedo *= lerp(float3(1, 1, 1), lerp(float3(1, 1, 1), VarnishColor.rgb * 2.2, 0.6), varnishNat);
// height blend: sand fills hollows, stony layers keep their relief
float3 wA = float3(wRock, wScree, wSand), wB = float3(wRoad, wCrust, wLoose);
float3 hA = float3(lerp(0.5, saturate(rockDetailLuma * 0.5), fade), scA.a, 1.0 - saA.a * 0.6) + wA * 1.5;
float3 hB = float3(roA.a, crA.a, loA.a * 1.1) + wB * 1.5;
float depthB = lerp(1.5, BgB.z, fade);
float hm = max(max(hA.x, max(hA.y, hA.z)), max(hB.x, max(hB.y, hB.z))) - depthB;
float3 bA = max(hA - hm, 0.0) * step(0.001, wA), bB = max(hB - hm, 0.0) * step(0.001, wB);
float bSum = max(dot(bA, 1.0) + dot(bB, 1.0), 1e-4); bA /= bSum; bB /= bSum;
// sand ripples (fine near-field and large wind-sand ripples)
float2 wind0 = normalize(WindDirection.xz + float2(1e-5, 0));
float ang = (macro.g - 0.5) * 1.3 + (mid.b - 0.5) * 0.6; float ca = cos(ang), sa = sin(ang);
float2 wind = float2(wind0.x * ca - wind0.y * sa, wind0.x * sa + wind0.y * ca);
float along = dot(Pw.xz, wind), across = dot(Pw.xz, float2(-wind.y, wind.x));
float sandOnly = 1.0 - packed, flatOnly = 1.0 - smoothstep(0.02, 0.1, slope);
float lambda = max(BgG.x, 0.02) * lerp(0.55, 1.05, macro2.g);
float crestWarp = 0.35 * sin(across * 0.9 + sin(along * 0.37) * 1.5) + (mid.g - 0.5) * 2.4 + (mid.r - 0.5) * 1.8;
float phase = (along + crestWarp * lambda * 3.0) / lambda * 6.2831853;
float fineFade = saturate(1.0 - smoothstep(4.0, 35.0, dist)) * saturate(1.5 - fwidth(along) / lambda * 3.0) * flatOnly * BgG.y * lerp(0.5, 1.0, mid.a) * sandOnly;
float rippleSlope = 0.011 * (6.2831853 / lambda) * (cos(phase) + 0.5 * cos(2.0 * phase)) * fineFade;
float windShare = saturate(rWind / max(wSand, 1e-4));
float patchN = smoothstep(0.45, 0.7, macro.b * 0.6 + mid.b * 0.4);
float lambda2 = lerp(1.2, 3.0, macro2.g);
float phase2 = (along * (1.0 + (mid.r - 0.5) * 0.15) + crestWarp * lambda2 * 0.9) / lambda2 * 6.2831853;
float bigFade = saturate(1.0 - smoothstep(BgG.z, BgG.w * 0.8, dist)) * saturate(1.5 - fwidth(along) / lambda2 * 3.0) * flatOnly * BgG.y * sandOnly * windShare * patchN * BgI.w * lerp(0.4, 1.0, mid.a);
rippleSlope += 0.035 * (6.2831853 / lambda2) * (cos(phase2) + 0.4 * cos(2.0 * phase2 + 0.7)) * bigFade;
sandAlb *= 1.0 + 0.05 * sin(phase) * fineFade + 0.035 * sin(phase2) * bigFade;
// close-range grit and fractured hardpan
float nearFade = 1.0 - smoothstep(4.0, 28.0, dist);
float3 gC = float3(0.5, 0, 0), gF = float3(0.5, 0, 0); float aaC = 0, aaF = 0;
[branch] if (nearFade > 0.001 && BgJ.x > 0.001)
{
    aaC = saturate(1.5 - px * 5.6) * nearFade; aaF = saturate(1.5 - px * 23.0) * nearFade;
    gC = BgNoiseGrad(Pw.xz * 2.8); gF = BgNoiseGrad(Pw.xz * 11.5 + float2(17.3, 9.1));
}
float gritMix = gC.x * 0.45 + gF.x * 0.55;
float crackMask = saturate(bB.y + rHard + rClay + packed * 0.65) * aaC * BgJ.x;
float hardpanCrack = (1.0 - smoothstep(0.0, 0.14, abs(gC.x * 2.0 - 1.0) + (gF.x - 0.5) * 0.22)) * crackMask;
// cavities
float groundShare = 1.0 - bA.x;
float roadDip = saturate((0.5 - s2.g) * 3.2) * inner;
float varDip = saturate((0.5 - vB.g) * 2.8) * step(0.001, vIn);
float reliefCavity = saturate(roadDip + varDip);
float layerHeight = scA.a * bA.y + saA.a * bA.z + roA.a * bB.x + crA.a * bB.y + loA.a * bB.z;
float microCavity = saturate(1.0 - layerHeight) * groundShare * fade;
float slopeCrevice = smoothstep(0.08, 0.42, slope) * saturate(1.0 - rockDetailLuma * 0.85) * bA.x;
// combine
float3 albedo = rockAlbedo * bA.x + screeAlb * bA.y + sandAlb * bA.z + roadAlb * bB.x + crustAlb * bB.y + looseAlb * bB.z;
albedo *= lerp(1.0, lerp(0.82, 1.14, macro2.r), BgF.w);
albedo *= lerp(0.88, 1.1, mid.a);
float luma = dot(albedo, float3(0.2126, 0.7152, 0.0722));
albedo = lerp(luma.xxx, albedo, BgB.w);
albedo *= 1.0 - packed * BgA.y;
float glass = smoothstep(0.60, 0.80, rScorch);
float gritWeight = (0.55 + 0.45 * (1.0 - bA.z)) * (1.0 - glass * 0.85);
albedo *= lerp(1.0, lerp(0.90, 1.09, gritMix), aaF * BgJ.x * gritWeight);
albedo *= 1.0 - hardpanCrack * 0.24;
albedo *= 1.0 - reliefCavity * 0.20 * BgJ.y;
float scorchJ = saturate(rScorch * (1.28 + (mid.r - 0.5) * 0.45 + (gC.x - 0.5) * 0.22 * aaC));
float scorchCore = smoothstep(0.36, 0.76, scorchJ);
float slagMask = saturate(scorchCore * smoothstep(0.32, 0.72, mid.g * 0.6 + gC.x * 0.4) + rTrack * smoothstep(0.50, 0.82, mid.b * 0.6 + gC.x * 0.4) * 0.42) * BgJ.z;
albedo *= lerp(float3(1, 1, 1), ScorchColor.rgb, saturate(scorchJ * 1.15 * BgJ.z));
albedo *= 1.0 - saturate(slagMask) * 0.34;
albedo = lerp(albedo, GlassColor.rgb * lerp(0.65, 1.30, mid.a) * lerp(0.86, 1.14, gF.x), glass);
// relief normals: splat 2 G (ruts, windrows, potholes) and region relief (craters, wash bars, ruts)
float3 Nr = BgRelief(Splat2, Splat2Sampler, Ng, uv, TexelSizes.xy, SplatRect, BgA.z, BgA.w * inner * inside);
Nr = BgRelief(VarB, VarBSampler, Nr, vuv, TexelSizes.zw, VarRect, BgI.y, BgI.z * step(0.001, vIn));
float gs = BgB.y * fade;
float2 nxy = ((scN.rg * 2 - 1) * bA.y + (saN.rg * 2 - 1) * bA.z + (roN.rg * 2 - 1) * bB.x + (crN.rg * 2 - 1) * bB.y + (loN.rg * 2 - 1) * bB.z) * gs;
nxy *= 1.0 - packed * 0.45;
nxy += (gC.yz * 0.26 * aaC + gF.yz * 0.16 * aaF) * BgJ.x * gritWeight * groundShare;
nxy *= 1.0 - glass * 0.8;
float3 groundN = BgUp(Nr, float3(nxy / max(groundShare, 1e-3), 1.0));
groundN = normalize(groundN - float3(wind.x, 0.0, wind.y) * rippleSlope * bA.z / max(groundShare, 1e-3));
float3 N = normalize(rockN * bA.x + groundN * groundShare);
float hRock = dot(rockMid, float3(0.21, 0.72, 0.07)) * BgE.x * bA.x * saturate(1.0 - dist / 210.0);
float3 r1 = cross(dPdy, N), r2 = cross(N, dPdx);
float det = dot(dPdx, r1);
float3 grad = (ddx(hRock) * r1 + ddy(hRock) * r2) * sign(det) / max(abs(det), 1e-5);
N = normalize(N - clamp(grad, -0.4, 0.4));
// grazing dust sheen and smoothness
float3 V = normalize(Cu - Pw);
float fresnel = pow(max(1.0 - saturate(dot(N, V)), 0.0), 4.0);
float dustSheen = fresnel * BgJ.w * groundShare * (1.0 - glass) * (0.45 + 0.55 * (1.0 - packed));
albedo = lerp(albedo, max(albedo, float3(0.56, 0.47, 0.35)), dustSheen * 0.55);
float rough = scN.b * bA.y + saN.b * bA.z + roN.b * bB.x + crN.b * bB.y + loN.b * bB.z;
float pebbleGlint = (gF.x - 0.5) * 0.18 * aaF * BgJ.x + (layerHeight - 0.5) * 0.12 * fade;
float rockSmooth = saturate(BgE.w + (rockDetailLuma - 0.85) * 0.12 * fade + (gF.x - 0.5) * 0.08 * aaF);
float smoothV = rockSmooth * bA.x + saturate(1.0 - rough * (1.0 - packed * 0.15) + pebbleGlint) * 0.82 * groundShare;
float varnishAmt = saturate(varnishNat * (bA.x + bA.y) + lagness * bB.z + saturate(rVarnish) * bB.z);
smoothV += varnishAmt * lerp(0.06, 0.22, saturate(mid.g * 0.55 + gF.x * 0.45)) * (0.7 + 0.6 * fresnel);
smoothV = lerp(smoothV, max(smoothV, 0.46 * lerp(0.75, 1.15, gF.x)), saturate(slagMask) * 0.65);
smoothV += fresnel * 0.06 * BgJ.w * (1.0 - glass);
smoothV = saturate(lerp(smoothV, BgH.z * lerp(0.55, 1.08, mid.g * 0.65 + gF.x * 0.35), glass));
float ao = lerp(1.0, lerp(0.62, 1.0, saturate(rockDetailLuma)), fade) * bA.x + scN.a * bA.y + saN.a * bA.z + roN.a * bB.x + crN.a * bB.y + loN.a * bB.z;
ao *= lerp(0.76, 1.0, macro.r);
ao *= 1.0 - saturate(reliefCavity * 0.42 + microCavity * 0.22 + slopeCrevice * 0.38 + bedSeam * bA.x * 0.35) * BgJ.y;
ao *= 1.0 - hardpanCrack * 0.30;
ao = saturate(ao) * lerp(1, saturate(skyAccess * 1.15), BgH.x);
// burn pockets (simplified from the Unity model: ash cover, char plates, ember cracks, bloom band colours)
float3 emit = 0;
[branch] if (BgK.x > 0.0)
{
    float2 uA = (Pw.xz - BurnRectA.xy) * BurnRectA.zw, uB = (Pw.xz - BurnRectB.xy) * BurnRectB.zw;
    float inA = step(1e-5, uA.x) * step(uA.x, 1.0) * step(1e-5, uA.y) * step(uA.y, 1.0);
    float inB = step(1e-5, uB.x) * step(uB.x, 1.0) * step(1e-5, uB.y) * step(uB.y, 1.0) * (1.0 - inA);
    [branch] if (inA + inB > 0.5)
    {
        float4 m; float2 L;
        if (inA > 0.5) { m = WardSample(BurnA, VarASampler, uA); L = Pw.xz - BurnRectA.xy; }
        else { m = WardSample(BurnB, VarASampler, uB); L = Pw.xz - BurnRectB.xy + 91.0; }
        m.a *= saturate(max(m.r, m.g) * 8.0);
        m *= BgK.x;
        float fp = max(length(dPdx.xz), length(dPdy.xz));
        float3 n0 = BgNoiseGrad(L * 0.55), n1 = BgNoiseGrad(L * 2.3 + 17.1), n2 = BgNoiseGrad(L * 9.0 + 5.3);
        float ragged = saturate((n0.x * 0.4 + n1.x * 0.4 + n2.x * 0.2 - 0.5) * 1.7 + 0.5);
        float cover = smoothstep(-0.30, 0.30, m.r - lerp(0.15, 0.70, ragged)) * saturate(m.r * 5.0);
        cover = max(cover, smoothstep(-0.12, 0.12, m.a - lerp(0.05, 0.22, ragged)) * saturate(m.a * 10.0));
        float stain = saturate(m.r * 2.5) * (1.0 - cover);
        albedo = lerp(albedo, albedo * float3(0.50, 0.53, 0.56), stain * 0.75);
        float slab = smoothstep(0.40, 0.62, n0.x * 0.7 + n1.x * 0.3);
        float3 col = lerp(float3(0.060, 0.046, 0.036), float3(0.090, 0.084, 0.078), slab);
        float film = smoothstep(0.34, 0.66, n0.x * 0.5 + n1.x * 0.5);
        col = lerp(col, float3(0.135, 0.131, 0.125), film * 0.9);
        col *= lerp(0.90, 1.08, n1.x) * lerp(0.94, 1.05, n2.x);
        float smoothB = 0.04, aoB = 0.9;
        float charN = saturate((n0.x * 0.35 + n1.x * 0.4 + n2.x * 0.25 - 0.5) * 1.7 + 0.5);
        float charW = smoothstep(-0.16, 0.16, m.g - lerp(0.42, 1.0, charN)) * saturate(m.g * 4.0);
        float liveW = saturate(m.b * 1.4) * smoothstep(0.62 - m.b * 0.3, 0.74 - m.b * 0.2, n0.x * 0.45 + n1.x * 0.55) * step(0.004, m.b);
        [branch] if (charW + liveW > 0.001)
        {
            float4 c = BgCells(L * 5.2);
            float crack = BgLine(c.x, 0.11, fp * 5.2);
            float3 charCol = float3(0.0145, 0.013, 0.012) * lerp(0.8, 1.3, c.y) * lerp(0.75, 1.3, n2.x);
            charCol = lerp(charCol, float3(0.045, 0.043, 0.041), crack * 0.4);
            col = lerp(col, charCol, max(charW, liveW));
            float core = BgLine(c.x, 0.045, fp * 5.2);
            float coal = smoothstep(0.35, 0.8, n2.x * 0.6 + c.y * 0.4);
            emit += (float3(0.85, 0.075, 0.008) * crack + float3(1.6, 0.62, 0.17) * core) * 2.4 * coal * liveW;
        }
        [branch] if (m.a > 0.02)
        {
            float bandV = m.a + (n1.x - 0.5) * 0.12 * saturate(m.a * 6.0);
            float glitter = smoothstep(0.08, 0.30, bandV), amber = smoothstep(0.45, 0.56, bandV), glassB = smoothstep(0.78, 0.87, bandV);
            col = lerp(col, lerp(col * float3(0.72, 0.84, 0.82), float3(0.030, 0.125, 0.112), 0.35), glitter * (1 - amber));
            col = lerp(col, lerp(float3(0.050, 0.043, 0.037), float3(0.130, 0.062, 0.022), smoothstep(0.45, 0.6, n1.x)), amber * (1 - glassB));
            col = lerp(col, float3(0.0030, 0.0052, 0.0058) * lerp(0.5, 2.2, n2.x), glassB);
            smoothB = lerp(smoothB, lerp(0.07, 0.93, glassB), amber);
            emit += float3(0.10, 0.62, 0.55) * 0.02 * glitter * (1 - amber);
        }
        float total = saturate(max(max(cover, charW), liveW));
        albedo = lerp(albedo, col, total);
        smoothV = lerp(smoothV, smoothB, total);
        ao = lerp(ao, aoB, total);
        emit *= total;
    }
}
EmissiveOut = emit;
NormalOut = WardUE(N);
RoughOut = 1.0 - smoothV;
AOOut = ao;
return albedo;
"""


def build_berms_ground(material, mpc, defaults, ctx):
    from . import build_materials as B, ground
    ue.mel().delete_all_material_expressions(material)
    setup(material, tangent_normal=False)
    g = B.Graph(material)
    names = ["BgA", "BgB", "BgC", "BgD", "BgE", "BgF", "BgG", "BgH", "BgI", "BgJ", "BgK", "TexelSizes"]
    vp = vparams(g, [(n, (0, 0, 0, 0)) for n in names] + sorted(ground.VECTOR_DEFAULTS.items()))
    tex_inputs = [("Splat", "SplatTex"), ("Splat2", "Splat2Tex"), ("VarA", "VarSplatATex"), ("VarB", "VarSplatBTex"),
                  ("BurnA", "BurnMaskATex"), ("BurnB", "BurnMaskBTex"), ("Geo", "GeologyTex"), ("Rock", "RockTex"),
                  ("Detail", "RockDetailTex"), ("DetailN", "RockDetailNormalTex")]
    tex_inputs += [("AH%d" % i, "AH%dTex" % i) for i in range(ground.LAYER_COUNT)]
    tex_inputs += [("NR%d" % i, "NR%dTex" % i) for i in range(ground.LAYER_COUNT)]
    default_for = dict(ground.PARAM_DEFAULTS, GeologyTex="T_Default_Grey_Linear", RockTex="T_Default_White",
                       RockDetailTex="T_Default_White", RockDetailNormalTex="T_Default_Normal")
    texs = [(name, tex_object(g, param, ground.PARAM_ROLE[param], defaults[default_for[param]]), "")
            for name, param in tex_inputs]
    inputs = [("P", world_pos(g), ""), ("Cam", g.expr("MaterialExpressionCameraPositionWS"), ""),
              ("Nv", g.expr("MaterialExpressionVertexNormalWS"), ""), ("VC", g.expr("MaterialExpressionVertexColor"), "")] \
        + texs + [(n, node, "RGBA") for n, node in vp.items()]
    c = custom(g, BERMS, inputs, outputs=(("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"),
                                          ("AOOut", "CMOT_FLOAT1"), ("EmissiveOut", "CMOT_FLOAT3")),
               desc="Ward Berms ground", preamble=COMMON + BERMS_PRE)
    g.out(c, "MP_BASE_COLOR")
    g.out(c, "MP_NORMAL", outs=("NormalOut",))
    g.out(c, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(c, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    g.out(c, "MP_EMISSIVE_COLOR", outs=("EmissiveOut",))
    g.out(g.const(0.0), "MP_METALLIC")
    B.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


BUILDERS = {
    "M_WardMasonry": lambda m, mpc, d, ctx: build_wear(m, mpc, d, ctx, True),
    "M_WardWeathered": lambda m, mpc, d, ctx: build_wear(m, mpc, d, ctx, False),
    "M_WardPaving": build_paving,
    "M_WardTerrain": build_terrain,
    "M_WardFoliage": build_foliage,
    "M_WardWindow": build_window,
    "M_WardBermsGround": build_berms_ground,
}
