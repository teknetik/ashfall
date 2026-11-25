// Anchor rig (24 Nov 2026, art/ashfall_interface_20261124/anchor/README.md): the projected workspace surface.
// Drawn by the first-person overlay camera (ViewModel layer), after the main camera's grade, so the panel keeps its
// exact colours. One pass, transparent, premultiplied output, no depth write, single variant (no keywords).
//
// _Mode 0, the surface: the panel texture (premultiplied: UI Toolkit drawing onto a transparent clear) over a dark
// teal backing whose opacity the controller sets from the day and night clock; a cut-corner outline and an inner edge
// light from a signed distance in surface space; a soft glow from a low mip of the same texture; the unfold reveal
// (a disc growing from the corner nearest the emitter, with a bright leading edge; a plain fade under Reduced Motion);
// a very faint slow shimmer. No scan lines, no chromatic smear. The beam is drawn before this surface (the cone lies
// behind it), so the premultiplied output (content over backing) is what lets the beam show only softly through the
// backing and never over the content. _CutGlow: a narrow landing light on the front along the cut edge only, at most
// _CutGlowWidth wide, inside the band the layout keeps empty above the cut.
// _Mode 1, the frame layer a few millimetres in front: corner marks only.
//
// The outline must match AnchorGeometry.OutlineDistance (C#), which the tests pin.
// Texture orientation: UV (0,0) is the surface's bottom-left; the panel texture is sampled with v up unless _FlipV is
// set (the tunable flipTextureV, in case the platform renders the panel upside down).
Shader "Ashfall/Anchor Hologram"
{
    Properties
    {
        [NoScaleOffset] _MainTex("Panel texture", 2D) = "black" {}
        _Mode("0 surface, 1 frame layer", Float) = 0
        _Size("Surface size in metres (xy)", Vector) = (0.414, 0.314, 0, 0)
        _Outline("Unused (x), beam cut fraction of width (y) and height (z)", Vector) = (0.012, 0.16, 0.07, 0)
        _Corners("Chamfers m: top-left (x), top-right (y), bottom-right (z)", Vector) = (0.0035, 0.009, 0.0045, 0)
        _EdgeInner("Inner edge light gain", Float) = 0.2
        _MarkWidth("Corner mark thickness (m)", Float) = 0.0011
        _MarkInset("Corner mark inset from the outline (m)", Float) = 0.0026
        _BackingColor("Backing colour", Color) = (0.043, 0.129, 0.149, 1)
        _BackingOpacity("Backing opacity", Float) = 0.8
        _EdgeColor("Outline colour", Color) = (0.153, 0.776, 0.796, 1)
        _EdgeCore("Outline core", Color) = (0.89, 1, 1, 1)
        _EdgeWidth("Inner edge light width (m)", Float) = 0.006
        _EdgeIntensity("Edge intensity", Float) = 1.1
        _GlowStrength("Glow strength", Float) = 0.35
        _GlowMip("Glow mip level", Float) = 3.5
        _ContentBias("Content mip bias (minus log2 of the supersample)", Float) = -0.585
        _Shimmer("Shimmer", Float) = 0.025
        _ContentGain("Content gain", Float) = 1
        _Unfold("Unfold 0..1", Float) = 1
        _Fade("1 = fade instead of the corner reveal", Float) = 0
        _UnfoldOrigin("Unfold origin, surface UV (xy)", Vector) = (0.05, 0.05, 0, 0)
        _Switch("Application switch 0..1", Float) = 1
        _FlipV("Flip the panel texture vertically", Float) = 0
        _Premultiplied("Panel texture holds premultiplied colour", Float) = 1
        _CornerLength("Frame corner mark length (m)", Float) = 0.03
        _FrameIntensity("Frame intensity", Float) = 1
        _AnchorTime("Unscaled time (0 under Reduced Motion)", Float) = 0
        _CutGlow("Landing light along the cut edge (0 = off)", Float) = 0
        _CutGlowWidth("Landing light width (m)", Float) = 0.003
        _Foot("Span of the lower edge the fan meets, u from x to y (x >= y: the beam cut)", Vector) = (0.03, 0.27, 0, 0)
    }
    SubShader
    {
        // The controller sets each material's queue: beam 2998, glow 2999, backdrop 3000, surface 3001, frame 3003.
        Tags { "Queue"="Transparent+1" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Pass
        {
            Name "AnchorHologram"
            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
            float4 _Size;
            float4 _Outline;
            float4 _UnfoldOrigin;
            float4 _BackingColor;
            float4 _EdgeColor;
            float4 _EdgeCore;
            float4 _Foot;
            float4 _Corners;
            float _EdgeInner;
            float _MarkWidth;
            float _MarkInset;
            float _Mode;
            float _BackingOpacity;
            float _EdgeWidth;
            float _EdgeIntensity;
            float _GlowStrength;
            float _GlowMip;
            float _ContentBias;
            float _Shimmer;
            float _ContentGain;
            float _Unfold;
            float _Fade;
            float _Switch;
            float _FlipV;
            float _Premultiplied;
            float _CornerLength;
            float _FrameIntensity;
            float _AnchorTime;
            float _CutGlow;
            float _CutGlowWidth;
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

            // Signed distance in metres (negative inside); p in metres from the bottom-left corner.
            float OutlineDistance(float2 p)
            {
                float w = _Size.x, h = _Size.y;
                float d = max(max(-p.x, p.x - w), max(-p.y, p.y - h));
                const float r = 0.70710678;
                // One chamfer per corner (review-2 finding 17): top-left, top-right, bottom-right.
                if (_Corners.x > 0) d = max(d, (-p.x + (p.y - (h - _Corners.x))) * r);
                if (_Corners.y > 0) d = max(d, ((p.x - (w - _Corners.y)) + (p.y - h)) * r);
                if (_Corners.z > 0) d = max(d, ((p.x - w) - (p.y - _Corners.z)) * r);
                float cw = saturate(_Outline.y) * w, ch = saturate(_Outline.z) * h;
                if (cw > 1e-5 && ch > 1e-5)
                    d = max(d, (-ch * p.x - cw * (p.y - ch)) * rsqrt(cw * cw + ch * ch));
                return d;
            }

            // Signed distance (metres) to the beam cut's line alone: negative on the surface's side.
            float CutDistance(float2 p)
            {
                float cw = saturate(_Outline.y) * _Size.x, ch = saturate(_Outline.z) * _Size.y;
                if (cw <= 1e-5 || ch <= 1e-5) return 1;
                return (-ch * p.x - cw * (p.y - ch)) * rsqrt(cw * cw + ch * ch);
            }

            // The unfold: 1 where revealed. leading is the bright rim of the growing disc.
            float Reveal(float2 p, out float leading)
            {
                leading = 0;
                if (_Fade > 0.5) return saturate(_Unfold);
                float2 size = _Size.xy;
                float2 o = _UnfoldOrigin.xy * size;
                float far = max(max(length(o), length(o - float2(size.x, 0))), max(length(o - float2(0, size.y)), length(o - size)));
                float radius = saturate(_Unfold) * far * 1.02;
                float dist = length(p - o);
                float aa = max(fwidth(dist), 1e-5);
                float alive = step(0.001, _Unfold) * (1 - smoothstep(0.9, 1.0, _Unfold));
                leading = exp(-abs(dist - radius) / 0.005) * alive;
                return saturate((radius - dist) / aa + 0.5);
            }

            float Band(float distance, float halfWidth) { return saturate(1 - abs(distance) / max(halfWidth, 1e-6)); }
            float Span(float x, float from, float to, float px) { return saturate((x - from) / px + 0.5) * saturate((to - x) / px + 0.5); }

            // Corner brackets at the top-left, top-right and bottom-right (the bottom-left is the beam's): a stroke a little
            // inside the outline that follows it round the chamfer, for _CornerLength along each edge, as concept 1 draws
            // them. Taken from the same signed distance as the outline, so they stay registered with it (review-2 finding
            // 13: a frame layer 5.5 mm in front drifted 2-3 px off the edge and read as a doubled line).
            float FrameMarks(float2 p, float d)
            {
                float w = _Size.x, h = _Size.y, len = max(_CornerLength, 0);
                float px = max(max(fwidth(p.x), fwidth(p.y)), 1e-6);
                float hw = max(_MarkWidth * 0.5, px * 0.6);
                float stroke = saturate(1 - (abs(d + _MarkInset + hw) - hw) / px);
                float tl = Span(p.x, -1, _Corners.x + len, px) * Span(p.y, h - _Corners.x - len, h + 1, px);
                float tr = Span(p.x, w - _Corners.y - len, w + 1, px) * Span(p.y, h - _Corners.y - len, h + 1, px);
                float br = Span(p.x, w - _Corners.z - len, w + 1, px) * Span(p.y, -1, _Corners.z + len, px);
                return stroke * max(tl, max(tr, br));
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 p = input.uv * _Size.xy;
                float d = OutlineDistance(p);
                float aa = max(fwidth(d), 1e-6);
                float leading;
                float reveal = Reveal(p, leading);

                if (_Mode > 0.5)
                {
                    float marks = FrameMarks(p, d) * reveal * _FrameIntensity;
                    return half4(_EdgeCore.rgb * marks, saturate(marks * 0.9));
                }

                float cover = saturate(1 - d / aa);
                float rim = Band(d + aa * 0.5, aa * 1.2);
                float2 uv = float2(input.uv.x, _FlipV > 0.5 ? 1 - input.uv.y : input.uv.y);
                // The texture holds about `supersample` texels per screen pixel, so the hardware would pick a LOD near
                // log2(1.5) and blend in mip 1, which blurs small glyphs and throws the supersample away. The negative
                // bias brings the content back to mip 0; the mips stay for the glow read below.
                float4 content = SAMPLE_TEXTURE2D_BIAS(_MainTex, sampler_MainTex, uv, _ContentBias);
                float4 glow = SAMPLE_TEXTURE2D_LOD(_MainTex, sampler_MainTex, uv, _GlowMip);
                if (_Premultiplied < 0.5) { content.rgb *= content.a; glow.rgb *= glow.a; }

                float shimmer = 1 + _Shimmer * sin(_AnchorTime * 0.7 + input.uv.y * 9.42);
                float gain = lerp(0.3, 1, saturate(_Switch)) * _ContentGain * shimmer;

                // Premultiplied: backing, then the panel over it, then light added on top.
                float alpha = saturate(_BackingOpacity);
                float3 color = _BackingColor.rgb * alpha;
                color = content.rgb * gain + color * (1 - content.a);
                alpha = content.a + alpha * (1 - content.a);
                color += glow.rgb * _GlowStrength;
                float inner = exp(min(d, 0) / max(_EdgeWidth, 1e-4));
                color += _EdgeColor.rgb * inner * _EdgeInner * _EdgeIntensity;
                float3 edge = lerp(_EdgeColor.rgb, _EdgeCore.rgb, 0.55) * _EdgeIntensity;
                color = lerp(color, edge, rim);
                alpha = lerp(alpha, 1, rim);
                color += _EdgeCore.rgb * leading * 1.6 * step(d, 0);
                if (_CutGlow > 0)
                {
                    // Where the fan meets the surface: light along the lower edge's span (or the cut edge), gone within
                    // _CutGlowWidth, inside the margin the layout keeps empty along the edge.
                    float width = max(_CutGlowWidth, 1e-4);
                    float dc, along = 1;
                    if (_Foot.y > _Foot.x + 1e-3)
                    {
                        // The drawn lower outline: the cut, then the bottom edge (both half-planes; negative inside).
                        dc = min(max(-p.y, CutDistance(p)), 0);
                        float u = p.x / max(_Size.x, 1e-5), span = _Foot.y - _Foot.x;
                        along = smoothstep(_Foot.x, _Foot.x + span * 0.3, u) * (1 - smoothstep(_Foot.y - span * 0.3, _Foot.y, u));
                    }
                    else dc = min(CutDistance(p), 0);
                    float landing = exp(3 * dc / width) * saturate(1 + dc / width) * along;
                    color += lerp(_EdgeColor.rgb, _EdgeCore.rgb, 0.6) * landing * _CutGlow;
                }

                float mask = cover * reveal;
                return half4(color * mask, saturate(alpha * mask));
            }
            ENDHLSL
        }
    }
}
