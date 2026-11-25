// Anchor rig (24 Nov 2026, art/ashfall_interface_20261124/anchor/README.md): the projection beam and the emitter glow.
// _Mode 0, the beam: a soft fan of light from the wrist device's light edge (its upper rim) onto the BACK of a strip
// along the surface's lower edge (AnchorProjection.BuildBeam; match-reference shot: "a soft fan rising from the top of
// the device to the workspace's lower edge, behind the content, with soft volume instead of thin hard rays"). The light
// lies behind the surface's plane ("it projects from the back"), so the fan is drawn before the surface and the
// surface's content covers it; it is seen directly only between the device and the lower edge, and as a soft glow
// through the backing. No fading where it crosses content: the surface's own alpha does that.
// uv.x runs across the fan (0..1), uv.y from the light (0) to the surface (1); uv1.x weights the sheet (the fan is two
// sheets, to the edge and to the strip's far line, whose additive overlap reads as a volume). The sides fade out over
// _Softness, so there is no hard wedge; _Rays broad soft streaks (_Streaks strong) run along the fan; the light is
// hottest at the device, so the fan reads as coming from it; sparse soft motes drift out along it.
// _Mode 1, the glow: a soft white-cyan bloom on a small camera-facing quad at the light edge.
// _AnchorTime is 0 under Reduced Motion, which stills the motes. Single variant, no keywords.
Shader "Ashfall/Anchor Beam"
{
    Properties
    {
        _Mode("0 beam, 1 emitter glow", Float) = 0
        _Color("Light colour", Color) = (0.447, 0.925, 0.949, 1)
        _Fill("Fill colour", Color) = (0.204, 0.796, 0.89, 1)
        _Intensity("Intensity", Float) = 1
        _Rays("Broad streaks across the fan", Float) = 7
        _Softness("Share of the width over which each side fades", Float) = 0.32
        _Streaks("Streak strength", Float) = 0.35
        _AnchorTime("Unscaled time (0 under Reduced Motion)", Float) = 0
        _Falloff("Falloff from the light edge (e-folds over the fan)", Float) = 1.6
        _Source("Hot spot at the light edge", Float) = 0.7
        _Grid("Faint grid strength", Float) = 0.35
        _Veil("Share of its strength by which the fan veils what is behind it (by day)", Float) = 0
    }
    SubShader
    {
        // Drawn before the backdrop and the surface (the controller sets beam 2998 and glow 2999, under backdrop 3000 and
        // surface 3001): the fan lies behind the surface, which stands nearer the eye, so the surface is drawn over it.
        Tags { "Queue"="Transparent-2" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Pass
        {
            Name "AnchorBeam"
            // Premultiplied: the light is added; its alpha (0 for the glow and at night, _Veil x the fan's strength by
            // day) veils a little of what lies behind it, so over sunlit sand the fan reads as cyan light and not as the
            // sand's own warmth pushed toward white (task a3-shot, 25 Nov 2026). With alpha 0 this is Blend One One.
            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _Color;
            float4 _Fill;
            float _Mode;
            float _Intensity;
            float _Rays;
            float _Softness;
            float _Streaks;
            float _AnchorTime;
            float _Falloff;
            float _Source;
            float _Grid;
            float _Veil;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; float2 weight : TEXCOORD1; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float weight : TEXCOORD1; };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                // Meshes without the second channel (the glow quad) read 0: treat that as full weight.
                output.weight = input.weight.x > 0 ? input.weight.x : 1;
                return output;
            }

            float Hash(float n) { return frac(sin(n * 12.9898) * 43758.5453); }

            // A thin anti-aliased line at every integer of x.
            float GridLine(float x)
            {
                float f = abs(frac(x + 0.5) - 0.5);
                return saturate(1 - f / max(fwidth(x) * 1.2, 1e-5));
            }

            half4 Frag(Varyings input) : SV_Target
            {
                if (_Mode > 0.5)
                {
                    // The glow at the light edge: cyan with a small pale core (a full white core clipped to a white
                    // block over the sand by day; review-2 finding 5).
                    float2 q = input.uv * 2 - 1;
                    float r2 = dot(q, q);
                    float core = exp(-r2 * 45);
                    float bloom = exp(-r2 * 5) * 0.6 + core * 1.1;
                    float3 glowColor = lerp(_Fill.rgb, float3(0.75, 1, 1), saturate(core) * 0.6);
                    return half4(glowColor * bloom * saturate(1 - r2) * _Intensity, 0);
                }

                float u = saturate(input.uv.x), v = saturate(input.uv.y);
                // Soft sides: each side fades over _Softness of the width, eased twice so there is no straight hard
                // edge; near the light the fan is the light edge itself, which stays whole.
                float soft = max(_Softness, 0.01);
                float sides = smoothstep(0, soft, u) * smoothstep(0, soft, 1 - u);
                sides = sides * sides * (3 - 2 * sides);
                sides = lerp(1, sides, smoothstep(0.02, 0.3, v));
                // A gentle swell toward the middle of the fan, which keeps its strength over the left two thirds and
                // fades toward its right end (concept 3's fan; SHOT-v2 3.5).
                float centre = (0.65 + 0.35 * exp(-pow((u - 0.42) / 0.34, 2))) * lerp(1, 0.6, smoothstep(0.6, 1, u));

                // Broad soft streaks (raised cosine bumps), merged near the source.
                float s = u * max(_Rays, 1);
                float bump = 0.5 + 0.5 * cos(6.2831853 * (frac(s) - 0.5));
                bump = bump * bump * lerp(0.55, 1, Hash(floor(s) + 3));
                float streak = lerp(1, 0.6 + 0.8 * bump, saturate(_Streaks) * smoothstep(0.04, 0.35, v));

                // Hottest at the device; a soft body that fades with distance from the light edge (review-2 finding 5:
                // by day it added a flat veil that did not fade); a faint brightening where it lands.
                float source = exp(-v * 9) * _Source;
                float body = 0.85 * exp(-v * max(_Falloff, 0)) + 0.05;
                float landing = 1 + 0.1 * smoothstep(0.85, 1, v);
                // A faint grid continuing the backdrop's (ARCHITECTURE 3.1): lines along the fan and across it.
                float grid = max(GridLine(u * 8), GridLine(v * 6)) * smoothstep(0.08, 0.35, v) * _Grid;

                float mote = 0;
                float lane = floor(u * 11);
                if (Hash(lane + 11) > 0.5)
                {
                    float h = Hash(lane);
                    float at = frac(h + _AnchorTime * (0.18 + 0.25 * h));
                    float z = (v - at) / 0.04;
                    float across = (frac(u * 11) - 0.5) / 0.22;
                    mote = exp(-z * z - across * across) * smoothstep(0.1, 0.3, v);
                }

                float3 color = _Color.rgb * (body * streak * centre + source + mote * 0.5) + _Fill.rgb * (0.06 + grid * body);
                float strength = sides * landing * input.weight * _Intensity;
                // The veil follows the fan's body (not its hot spot or motes), so it is even along the fan.
                float veil = saturate(_Veil * (body * streak * centre + 0.06) * strength);
                return half4(color * strength, veil);
            }
            ENDHLSL
        }
    }
}
