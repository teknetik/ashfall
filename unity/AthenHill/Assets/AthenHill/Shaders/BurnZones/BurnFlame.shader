// Flames: a heat sheet through a three-stop HDR ramp, with soot and occlusion so fire still reads on sunlit sand.
Shader "Athen Hill/Burn Zones/BurnFlame"
{
    Properties
    {
        [NoScaleOffset] _BaseMap("R heat, G soot, B root, A coverage", 2D) = "black" {}
        _BaseColor("Tint", Color) = (1,1,1,1)
        [HDR] _CoolColor("Flame edge", Color) = (0.9, 0.07, 0.005, 1)
        [HDR] _BodyColor("Flame body", Color) = (3.2, 0.75, 0.07, 1)
        [HDR] _CoreColor("Hot core", Color) = (7, 4.2, 1.4, 1)
        [HDR] _RootColor("Root", Color) = (0.2, 0.7, 2.5, 1)
        _Root("Root amount", Range(0, 1)) = 0
        _SootColor("Soot", Color) = (0.08, 0.07, 0.065, 1)
        _Occlusion("Flame hides what is behind it", Range(0, 1)) = 0.8
        _Erosion("Break up as the particle fades", Range(0, 0.95)) = 0.7
        _FogResist("Glow through fog", Range(0, 1)) = 0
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
            float4 _CoolColor;
            float4 _BodyColor;
            float4 _CoreColor;
            float4 _RootColor;
            float4 _SootColor;
            float _Root;
            float _Occlusion;
            float _Erosion;
            float _FogResist;
            CBUFFER_END
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);

            float4 Frag(BurnVaryings i) : SV_Target
            {
                float4 t = BurnSheet(TEXTURE2D_ARGS(_BaseMap, sampler_BaseMap), i, _FlipbookBlend);
                float life = i.color.a;
                float cut = (1 - life) * _Erosion;
                float a = saturate((t.a - cut) / (1 - cut)) * saturate(life * 2) * _BaseColor.a;
                a *= BurnFade(i, _SoftDistance, _CameraFade.xy, _FarFade.xy);

                float heat = saturate(t.r - cut * 0.5);
                float3 glow = lerp(_CoolColor.rgb, _BodyColor.rgb, smoothstep(0.04, 0.5, heat));
                glow = lerp(glow, _CoreColor.rgb, smoothstep(0.55, 0.98, heat));
                glow = lerp(glow, _RootColor.rgb, t.b * _Root);
                glow *= _BaseColor.rgb * i.color.rgb;
                float3 rgb = lerp(glow, _SootColor.rgb, t.g) * a;
                return BurnOutput(rgb, a * lerp(_Occlusion, 1, t.g), i, _FogResist * (1 - t.g));
            }
            ENDHLSL
        }
    }
    Fallback Off
}
