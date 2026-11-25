// Anchor inventory (25 Nov 2026, art/ashfall_interface_20261124/anchor/APPS.md section 11, review-2 workspace finding 1):
// the Items page's colonist as concept 1's hologram. Drawn only by CharacterPreview's figure camera onto a separate,
// still copy of the body (idle frame 0, facing the camera), into a texture cleared to transparent that the workspace
// shows over its own backing. Each surface keeps only its albedo's luminance as faint detail (desaturated), tinted
// toward #7FC3D2 at about half opacity; a fresnel edge rises toward #CFFBFF and full opacity, so the outline and the
// folds read; thin horizontal lines in the copy's own height run through the body. The nearest surface wins (depth
// write, straight alpha written as is: Blend One Zero), so overlapping parts never stack their translucency. Alpha-clipped
// shells (hair, beard) keep their cut-outs. Single pass, no keywords, no lighting, no shadows.
Shader "Ashfall/Anchor Figure Hologram"
{
    Properties
    {
        _BaseMap("Albedo (its luminance is the detail)", 2D) = "white" {}
        _Cutoff("Alpha clip (0 = none)", Range(0, 1)) = 0
        _Tint("Body tint", Color) = (0.498, 0.765, 0.824, 1)
        _Edge("Edge colour", Color) = (0.812, 0.984, 1, 1)
        _Alpha("Body opacity", Range(0, 1)) = 0.52
        _EdgePower("Edge falloff", Range(0.5, 8)) = 2.4
        _EdgeGain("Edge brightness", Range(0, 4)) = 1.35
        _Detail("Albedo detail", Range(0, 1)) = 0.6
        _Shade("Form shading", Range(0, 1)) = 0.35
        _Lines("Lines per metre", Float) = 26
        _LineStrength("Line brightness", Range(0, 1)) = 0.22
        _Origin("Copy origin height (m)", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "AnchorFigureHologram"
            Blend One Zero
            ZWrite On
            ZTest LEqual
            Cull Back
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            float4 _Tint;
            float4 _Edge;
            float _Cutoff;
            float _Alpha;
            float _EdgePower;
            float _EdgeGain;
            float _Detail;
            float _Shade;
            float _Lines;
            float _LineStrength;
            float _Origin;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float3 positionWS : TEXCOORD2;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                float3 world = TransformObjectToWorld(input.positionOS.xyz);
                output.positionWS = world;
                output.positionCS = TransformWorldToHClip(world);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv * _BaseMap_ST.xy + _BaseMap_ST.zw;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half4 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv);
                if (_Cutoff > 0) clip(albedo.a - _Cutoff);
                float3 n = normalize(input.normalWS);
                float3 v = normalize(_WorldSpaceCameraPos.xyz - input.positionWS);
                half facing = saturate(abs(dot(n, v)));
                half edge = saturate(pow(1 - facing, _EdgePower));
                half luminance = dot(albedo.rgb, half3(0.299, 0.587, 0.114));
                half detail = lerp(1, saturate(0.45 + luminance * 1.4), _Detail);
                half shade = lerp(1, saturate(0.6 + 0.4 * dot(n, normalize(float3(-0.35, 0.75, 0.55)))), _Shade);
                // thin bright lines along the body's height (about 4 cm apart), anti-aliased by their own derivative
                float bands = (input.positionWS.y - _Origin) * _Lines;
                float fromLine = 0.5 - abs(frac(bands) - 0.5);
                float spread = max(fwidth(bands), 1e-4) * 1.5 + 0.06;
                half lineMask = saturate(1 - fromLine / spread);
                half3 colour = _Tint.rgb * detail * shade * (1 + _LineStrength * lineMask);
                colour = lerp(colour, _Edge.rgb * _EdgeGain, edge);
                half alpha = saturate(lerp(_Alpha, 1, edge) + _LineStrength * 0.5 * lineMask);
                return half4(colour, alpha);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
