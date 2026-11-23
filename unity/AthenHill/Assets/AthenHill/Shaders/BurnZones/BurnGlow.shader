// Small emitters (embers, sparks, nanite glints): an HDR core that occludes a little, so it survives a bright background.
Shader "Athen Hill/Burn Zones/BurnGlow"
{
    Properties
    {
        [NoScaleOffset] _BaseMap("R core, G halo, B variant, A coverage", 2D) = "black" {}
        _BaseColor("Tint", Color) = (1,1,1,1)
        [HDR] _CoreColor("Core", Color) = (6, 2.4, 0.5, 1)
        [HDR] _AltColor("Core, other variant", Color) = (6, 2.4, 0.5, 1)
        [HDR] _HaloColor("Halo", Color) = (1.2, 0.25, 0.03, 1)
        _Occlusion("Core hides what is behind it", Range(0, 1)) = 0.5
        _SoftDistance("Soft against surfaces, metres", Float) = 0.5
        _CameraFade("Camera fade from / to, metres", Vector) = (0.3, 1.0, 0, 0)
        _FarFade("Far fade from / to, metres", Vector) = (70, 100, 0, 0)
        _FlipbookBlend("Blend sheet frames (off for static atlases)", Range(0, 1)) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex BurnVertex
            #pragma fragment Frag
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "BurnCommon.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float4 _CameraFade;
            float4 _FarFade;
            float _SoftDistance;
            float _FlipbookBlend;
            float4 _CoreColor;
            float4 _AltColor;
            float4 _HaloColor;
            float _Occlusion;
            CBUFFER_END
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);

            float4 Frag(BurnVaryings i) : SV_Target
            {
                float4 t = BurnSheet(TEXTURE2D_ARGS(_BaseMap, sampler_BaseMap), i, _FlipbookBlend);
                float a = i.color.a * _BaseColor.a * BurnFade(i, _SoftDistance, _CameraFade.xy, _FarFade.xy);
                float3 core = lerp(_CoreColor.rgb, _AltColor.rgb, t.b) * t.r;
                float3 rgb = (core + _HaloColor.rgb * t.g) * _BaseColor.rgb * i.color.rgb * a;
                return BurnOutput(rgb, t.r * _Occlusion * a, i, 0);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
