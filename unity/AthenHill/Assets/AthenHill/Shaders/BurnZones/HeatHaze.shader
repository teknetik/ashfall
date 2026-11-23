// Heat shimmer over a burn-zone heat source (22 Nov 2026).
//
// Drawn as the back faces of a box round an ellipsoid (radius 1 in x and z, 0.5 in y, scaled by the transform). Each
// pixel clips the view ray to the ellipsoid and to the scene depth, so it works from inside, has soft edges and never
// bends a surface that stands in front of the hot air.
//
// The refraction source is _CameraOpaqueTexture, which the runtime requests only near a pocket. Without it URP leaves
// a tiny placeholder (or its 1x1 black texture) bound: the size and black tests below then make the pass draw
// nothing. _HazeStrength 0 also draws nothing (Reduced Motion).
Shader "Athen Hill/Burn Zones/Heat Haze"
{
    Properties
    {
        [NoScaleOffset] _NoiseMap("RG normal, B noise", 2D) = "bump" {}
        _HazeStrength("Haze strength", Range(0, 2)) = 1
        _Refraction("Offset, fraction of screen height", Range(0, 0.02)) = 0.009
        _Shimmer("Brightness ripple", Range(0, 0.2)) = 0.075
        _NoiseScale("Noise tiles per metre", Float) = 0.42
        _Rise("Rise, metres per second", Float) = 0.75
        _FarFade("Far fade from / to, metres", Vector) = (55, 85, 0, 0)
    }
    SubShader
    {
        Tags { "Queue"="Transparent-100" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "DisableBatching"="True" }
        Pass
        {
            Name "HeatHaze"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            ZTest Always
            Cull Front

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _FarFade;
            float _HazeStrength;
            float _Refraction;
            float _Shimmer;
            float _NoiseScale;
            float _Rise;
            CBUFFER_END
            TEXTURE2D(_NoiseMap); SAMPLER(sampler_NoiseMap);

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
            };

            Varyings Vert(Attributes i)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(i.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                return o;
            }

            float3 Noise(float2 metres, float lod)
            {
                float rise = _Time.y * _Rise;
                float3 a = SAMPLE_TEXTURE2D_LOD(_NoiseMap, sampler_NoiseMap, (metres - float2(0, rise)) * _NoiseScale, lod).rgb * 2 - 1;
                float3 b = SAMPLE_TEXTURE2D_LOD(_NoiseMap, sampler_NoiseMap, (metres * 1.9 - float2(rise * 0.23, rise * 2.3)) * _NoiseScale + 0.37, lod).rgb * 2 - 1;
                return a * 0.7 + b * 0.45;
            }

            float SceneDistance(float2 uv, float alongForward)
            {
                return LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams) / alongForward;
            }

            float4 Frag(Varyings i) : SV_Target
            {
                if (_HazeStrength <= 0) discard;
                uint width, height;
                _CameraOpaqueTexture.GetDimensions(width, height);
                if (width < 64 || height < 64) discard;   // no opaque texture this frame

                float3 eye = _WorldSpaceCameraPos;
                float3 dir = normalize(i.positionWS - eye);
                float3 originOS = TransformWorldToObject(eye) * float3(1, 2, 1);
                float3 dirOS = TransformWorldToObjectDir(dir, false) * float3(1, 2, 1);
                float qa = dot(dirOS, dirOS), qb = dot(originOS, dirOS), qc = dot(originOS, originOS) - 1;
                float disc = qb * qb - qa * qc;
                if (disc <= 0) discard;
                float root = sqrt(disc);

                float2 uv = GetNormalizedScreenSpaceUV(i.positionCS);
                float alongForward = max(dot(dir, -UNITY_MATRIX_V[2].xyz), 1e-3);
                float sceneT = SceneDistance(uv, alongForward);
                float enter = max((-qb - root) / qa, 0);
                float leave = min((-qb + root) / qa, sceneT);
                if (leave <= enter) discard;

                // normalised path through the hot air, then fade by distance and fog
                float mask = smoothstep(0, 0.9, (leave - enter) * sqrt(qa));
                mask *= saturate((sceneT - enter) / 0.7);
                mask *= 1 - saturate((enter - _FarFade.x) / max(_FarFade.y - _FarFade.x, 1e-3));
                float fog = ComputeFogFactor(TransformWorldToHClip(eye + dir * max(enter, 0.5)).z);
                mask *= MixFogColor(float3(1, 1, 1), float3(0, 0, 0), fog).r;

                float at = enter + min((leave - enter) * 0.5, 3.0);
                float3 p = eye + dir * at;
                float lod = log2(max(at, 1) / 8 + 1);
                float2 axis = abs(dir.xz);
                float3 ripple = (Noise(float2(p.x, p.y), lod) * axis.y + Noise(float2(p.z, p.y), lod) * axis.x) / max(axis.x + axis.y, 1e-3);

                float amount = mask * _HazeStrength;
                float2 offset = float2(ripple.x * _ScreenSize.y * _ScreenSize.z, ripple.y) * _Refraction * amount;
                float2 refracted = clamp(uv + offset, _ScreenSize.zw, 1 - _ScreenSize.zw * 2);

                // Do not pull in a nearer surface. The opaque copy is half size, so look a little round the target too.
                float2 pad = _ScreenSize.zw * 2.5;
                float closestT = min(SceneDistance(refracted, alongForward),
                                    min(SceneDistance(clamp(refracted + pad, 0, 1), alongForward), SceneDistance(clamp(refracted - pad, 0, 1), alongForward)));
                float unblocked = saturate((closestT - enter) / 0.5);
                refracted = lerp(uv, refracted, unblocked);

                float3 source = SampleSceneColor(refracted);
                if (max(source.r, max(source.g, source.b)) < 1e-5) discard;   // placeholder black
                source *= 1 + ripple.z * _Shimmer * amount;

                float moved = length((refracted - uv) * _ScreenSize.xy);
                return float4(source, saturate(amount * 1.5) * saturate(moved * 0.8) * unblocked);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
