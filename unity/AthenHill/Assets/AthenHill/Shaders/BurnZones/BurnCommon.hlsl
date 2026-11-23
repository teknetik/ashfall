// Shared by the burn-zone particle shaders (22 Nov 2026, art/burn_zones_20261122/atmosphere/README.md).
//
// Vertex streams (BurnFxBuilder20261122 sets them on every renderer):
//   Position, Color, UV, UV2 (TEXCOORD0.xy / .zw), AnimBlend (TEXCOORD1.x).
// Output is premultiplied (Blend One OneMinusSrcAlpha), so one draw can glow and occlude at the same time.
// Each shader declares the same UnityPerMaterial block for all of its passes, with the fade properties used here.
#ifndef BURN_COMMON_INCLUDED
#define BURN_COMMON_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

struct BurnAttributes
{
    float4 positionOS : POSITION;
    float4 color      : COLOR;
    float4 uv         : TEXCOORD0;
    float  blend      : TEXCOORD1;
};

struct BurnVaryings
{
    float4 positionCS : SV_POSITION;
    float4 color      : COLOR;
    float4 uv         : TEXCOORD0;
    float3 positionWS : TEXCOORD1;
    float3 blendEyeFog : TEXCOORD2;
};

BurnVaryings BurnVertex(BurnAttributes i)
{
    BurnVaryings o;
    o.positionWS = TransformObjectToWorld(i.positionOS.xyz);
    o.positionCS = TransformWorldToHClip(o.positionWS);
    o.color = i.color;
    o.uv = i.uv;
    o.blendEyeFog = float3(i.blend, -TransformWorldToView(o.positionWS).z, ComputeFogFactor(o.positionCS.z));
    return o;
}

float4 BurnSheet(TEXTURE2D_PARAM(map, samplerMap), BurnVaryings i, float flipbookBlend)
{
    float4 a = SAMPLE_TEXTURE2D(map, samplerMap, i.uv.xy);
    float4 b = SAMPLE_TEXTURE2D(map, samplerMap, i.uv.zw);
    return lerp(a, b, saturate(i.blendEyeFog.x) * flipbookBlend);
}

// Soft against opaque surfaces, gone before it fills the lens, gone in the far distance.
float BurnFade(BurnVaryings i, float softDistance, float2 cameraFade, float2 farFade)
{
    float eye = i.blendEyeFog.y;
    float sceneEye = LinearEyeDepth(SampleSceneDepth(GetNormalizedScreenSpaceUV(i.positionCS)), _ZBufferParams);
    float soft = saturate((sceneEye - eye) / max(softDistance, 1e-3));
    soft = soft * soft * (3 - 2 * soft);
    float nearFade = saturate((eye - cameraFade.x) / max(cameraFade.y - cameraFade.x, 1e-3));
    float farOut = 1 - saturate((eye - farFade.x) / max(farFade.y - farFade.x, 1e-3));
    return soft * nearFade * farOut;
}

// `resist` (0-1) holds back some fog for emission that has to read far off (the flare tip).
float4 BurnOutput(float3 premultiplied, float alpha, BurnVaryings i, float resist)
{
    float3 fogged = MixFogColor(premultiplied, unity_FogColor.rgb * alpha, i.blendEyeFog.z);
    return float4(max(lerp(fogged, premultiplied, resist), 0), saturate(alpha));
}

#endif
