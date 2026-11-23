// Lit particles (smoke, gas, dust, ash, grit): normal and self-occlusion sheets under the sun or moon and the trilight ambient.
Shader "Athen Hill/Burn Zones/BurnSmoke"
{
    Properties
    {
        [NoScaleOffset] _BaseMap("RG normal, B occlusion, A density", 2D) = "black" {}
        _BaseColor("Albedo", Color) = (1,1,1,1)
        [HDR] _Emission("Self glow", Color) = (0, 0, 0, 1)
        _Wrap("Light wrap", Range(0, 1)) = 0.5
        _NormalStrength("Normal strength", Range(0, 2)) = 1
        _AO("Self occlusion", Range(0, 1)) = 0.7
        _Scatter("Sun through thin parts", Range(0, 1)) = 0.2
        _Ambient("Ambient gain", Range(0, 3)) = 1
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
            float4 _Emission;
            float _Wrap;
            float _NormalStrength;
            float _AO;
            float _Scatter;
            float _Ambient;
            CBUFFER_END
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);

            float4 Frag(BurnVaryings i) : SV_Target
            {
                float4 t = BurnSheet(TEXTURE2D_ARGS(_BaseMap, sampler_BaseMap), i, _FlipbookBlend);

                // The card's axes come from the UV derivatives, so rotated, flipped and stretched cards light correctly.
                float3 dp1 = ddx(i.positionWS), dp2 = ddy(i.positionWS);
                float2 du1 = ddx(i.uv.xy), du2 = ddy(i.uv.xy);
                float side = du1.x * du2.y - du1.y * du2.x >= 0 ? 1 : -1;
                float3 tangent = SafeNormalize((dp1 * du2.y - dp2 * du1.y) * side);
                float3 bitangent = SafeNormalize((dp2 * du1.x - dp1 * du2.x) * side);
                float3 toCamera = SafeNormalize(_WorldSpaceCameraPos - i.positionWS);
                float2 xy = (t.rg * 2 - 1) * _NormalStrength;
                float3 normal = SafeNormalize(tangent * xy.x + bitangent * xy.y + toCamera * sqrt(max(1 - dot(xy, xy), 0.04)));

                float3 toLight = _MainLightPosition.xyz;
                float direct = saturate((dot(normal, toLight) + _Wrap) / (1 + _Wrap));
                float through = pow(saturate(dot(-toCamera, toLight)), 4) * (1 - t.a) * _Scatter;
                float3 ambient = lerp(unity_AmbientEquator.rgb, normal.y > 0 ? unity_AmbientSky.rgb : unity_AmbientGround.rgb, abs(normal.y));
                float occlusion = lerp(1, t.b, _AO);
                float3 lit = _BaseColor.rgb * i.color.rgb * (_MainLightColor.rgb * (direct + through) + ambient * _Ambient) * occlusion + _Emission.rgb;

                float a = t.a * i.color.a * _BaseColor.a;
                a *= BurnFade(i, _SoftDistance, _CameraFade.xy, _FarFade.xy);
                return BurnOutput(lit * a, a, i, 0);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
