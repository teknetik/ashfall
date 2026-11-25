// Anchor Map (25 Nov 2026, apps boards SPEC 1.7; owner: the applications task): the Warden survey picture through the
// boards' luminance ramp, drawn once into a texture by WorldMapRenderer (Graphics.Blit) when the map first opens. The
// picture's luminance, a sigmoidal contrast of 4 at 55 %, then #030b0c -> #0a2427 -> #2f6c72 -> #8fc9cd (the stops of
// boards/apps/tools/make_assets.sh, in sRGB). Loaded with Resources.Load from Resources/Interface/Shaders, so it ships.
Shader "Hidden/Ashfall/Anchor Map Survey"
{
    Properties
    {
        _MainTex("Survey", 2D) = "white" {}
        _Contrast("Sigmoidal contrast", Float) = 4
        _Midpoint("Sigmoidal midpoint", Float) = 0.55
    }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment Frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float _Contrast, _Midpoint;

            float Sigmoid(float u) { return 1.0 / (1.0 + exp(_Contrast * (_Midpoint - u))); }

            float3 Ramp(float t)
            {
                const float3 a = float3(0x03, 0x0b, 0x0c) / 255.0;
                const float3 b = float3(0x0a, 0x24, 0x27) / 255.0;
                const float3 c = float3(0x2f, 0x6c, 0x72) / 255.0;
                const float3 d = float3(0x8f, 0xc9, 0xcd) / 255.0;
                t = saturate(t) * 3.0;
                if (t < 1.0) return lerp(a, b, t);
                if (t < 2.0) return lerp(b, c, t - 1.0);
                return lerp(c, d, t - 2.0);
            }

            fixed4 Frag(v2f_img i) : SV_Target
            {
                float3 s = tex2D(_MainTex, i.uv).rgb;
                #if !defined(UNITY_COLORSPACE_GAMMA)
                    // the texture is read in linear light: take the luminance there and encode it as sRGB
                    float y = LinearToGammaSpaceExact(dot(s, float3(0.2126, 0.7152, 0.0722)));
                #else
                    float y = dot(GammaToLinearSpace(s), float3(0.2126, 0.7152, 0.0722));
                    y = LinearToGammaSpaceExact(y);
                #endif
                float lo = Sigmoid(0.0), hi = Sigmoid(1.0);
                float k = (Sigmoid(saturate(y)) - lo) / max(1e-4, hi - lo);
                float3 rgb = Ramp(k);
                #if !defined(UNITY_COLORSPACE_GAMMA)
                    rgb = GammaToLinearSpace(rgb);
                #endif
                return fixed4(rgb, 1.0);
            }
            ENDCG
        }
    }
    Fallback Off
}
