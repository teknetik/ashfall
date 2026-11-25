// Anchor rig (24 Nov 2026, art/ashfall_interface_20261124/anchor/README.md): the backdrop a few millimetres behind the
// projected surface. A quiet perspective grid (the quad is in the world, so the grid foreshortens with it) with brighter
// dots at the crossings, fading toward the edges; it shows faintly through the translucent surface and just past its
// rim. Additive, no depth write, single variant. Follows the surface's unfold (or its fade under Reduced Motion).
Shader "Ashfall/Anchor Backdrop"
{
    Properties
    {
        _Size("Backdrop size in metres (xy)", Vector) = (0.426, 0.323, 0, 0)
        _GridStep("Grid step (m)", Float) = 0.02
        _Color("Grid colour", Color) = (0.29, 0.514, 0.573, 1)
        _Intensity("Intensity", Float) = 0.35
        _Unfold("Unfold 0..1", Float) = 1
        _Fade("1 = fade instead of the corner reveal", Float) = 0
        _UnfoldOrigin("Unfold origin, surface UV (xy)", Vector) = (0.05, 0.05, 0, 0)
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Pass
        {
            Name "AnchorBackdrop"
            Blend One One
            ZWrite Off
            ZTest LEqual
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _Size;
            float4 _Color;
            float4 _UnfoldOrigin;
            float _GridStep;
            float _Intensity;
            float _Unfold;
            float _Fade;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 size = _Size.xy;
                float2 p = input.uv * size;
                float gridStep = max(_GridStep, 0.002);
                float2 cell = abs(frac(p / gridStep - 0.5) - 0.5) * gridStep;
                float2 aa = max(fwidth(p), 1e-6);
                float2 lines = saturate(1 - cell / aa);
                float grid = max(lines.x, lines.y);
                float dots = lines.x * lines.y;

                float2 edge = min(p, size - p) / size;
                float edgeFade = smoothstep(0, 0.1, min(edge.x, edge.y));
                float vignette = saturate(1 - 0.6 * length((input.uv - 0.5) * 1.4));

                float reveal;
                if (_Fade > 0.5) reveal = saturate(_Unfold);
                else
                {
                    float2 o = _UnfoldOrigin.xy * size;
                    float far = max(max(length(o), length(o - float2(size.x, 0))), max(length(o - float2(0, size.y)), length(o - size)));
                    float dist = length(p - o);
                    reveal = saturate((saturate(_Unfold) * far * 1.02 - dist) / max(fwidth(dist), 1e-5) + 0.5);
                }

                float light = (grid * 0.35 + dots * 0.9) * edgeFade * vignette * reveal * _Intensity;
                return half4(_Color.rgb * light, 0);
            }
            ENDHLSL
        }
    }
}
