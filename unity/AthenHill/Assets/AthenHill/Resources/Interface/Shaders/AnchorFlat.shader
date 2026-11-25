// Anchor rig, QA only (25 Nov 2026, review-2 finding 9): the held arm, its armour copies and the device drawn in one
// flat, unlit, opaque colour while AnchorTuning.qaArmFlat has alpha > 0, so a capture's arm mask is exact at any hour
// and with a dark glove. Opaque, depth written and tested like the real arm, so the surface and the beam are hidden
// exactly where the arm hides them. Single variant, no keywords; skinned meshes are drawn through the usual vertex
// path (Unity skins on the CPU or GPU before the shader).
Shader "Ashfall/Anchor Flat"
{
    Properties
    {
        _Color("Flat colour", Color) = (1, 0, 1, 1)
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Pass
        {
            Name "AnchorFlat"
            Tags { "LightMode"="UniversalForward" }
            ZWrite On
            ZTest LEqual
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _Color;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                return half4(_Color.rgb, 1);
            }
            ENDHLSL
        }
    }
}
