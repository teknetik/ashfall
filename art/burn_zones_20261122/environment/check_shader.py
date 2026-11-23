"""Syntax and type check of BermsGroundV3.shader without Unity: every pass through glslang (HLSL front end) with
URP stubs (SPIR-V target). Also counts the distinct sampler states (FXC's limit is 16 a stage).

  python3 -I check_shader.py            (needs glslangValidator; writes work/shader/*)
"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / 'unity/AthenHill/Assets/AthenHill/Shaders/BermsGroundV3.shader'
OUT = HERE / 'work/shader'
OUT.mkdir(parents=True, exist_ok=True)
CORE = '''#define TEXTURE2D(n) Texture2D n
#define TEXTURE2D_ARRAY(n) Texture2DArray n
#define SAMPLER(n) SamplerState n
#define CBUFFER_START(n) cbuffer n {
#define CBUFFER_END };
#define UNITY_BRANCH [branch]
#define UNITY_UNROLL [unroll]
#define SAMPLE_TEXTURE2D(t,s,u) t.Sample(s,u)
#define SAMPLE_TEXTURE2D_GRAD(t,s,u,a,b) t.SampleGrad(s,u,a,b)
#define SAMPLE_TEXTURE2D_ARRAY_GRAD(t,s,u,l,a,b) t.SampleGrad(s,float3(u,l),a,b)
#define half float
#define half3 float3
#define half4 float4
float3 _WorldSpaceCameraPos;
float4 _MainLightPosition, _MainLightColor;
float4x4 _M, _VP;
float3 GetCameraPositionWS() { return _WorldSpaceCameraPos; }
float3 GetWorldSpaceNormalizeViewDir(float3 p) { return normalize(_WorldSpaceCameraPos - p); }
float3 TransformObjectToWorld(float3 p) { return mul(_M, float4(p, 1)).xyz; }
float4 TransformWorldToHClip(float3 p) { return mul(_VP, float4(p, 1)); }
float4 TransformObjectToHClip(float3 p) { return TransformWorldToHClip(TransformObjectToWorld(p)); }
float3 TransformObjectToWorldNormal(float3 n) { return mul((float3x3)_M, n); }
float ComputeFogFactor(float z) { return z; }
float3 UnpackNormalScale(float4 p, float s) { float3 n = p.xyz * 2 - 1; n.xy *= s; return n; }
float2 PackNormalOctQuadEncode(float3 n) { return n.xz; }
float3 PackFloat2To888(float2 p) { return float3(p, 0); }
float3 NormalizeNormalPerPixel(float3 n) { return normalize(n); }
struct InputData { float3 positionWS, normalWS, viewDirectionWS; float4 shadowCoord; float fogCoord; float3 bakedGI; float2 normalizedScreenSpaceUV; float4 shadowMask; };
struct SurfaceData { float3 albedo; float metallic; float3 specular; float smoothness; float3 normalTS; float occlusion; float alpha; float3 emission; };
float4 TransformWorldToShadowCoord(float3 p) { return float4(p, 1); }
float3 SampleSH(float3 n) { return n; }
float2 GetNormalizedScreenSpaceUV(float4 p) { return p.xy; }
float4 UniversalFragmentPBR(InputData d, SurfaceData s) { return float4(s.albedo * d.bakedGI * s.smoothness * s.occlusion, 1); }
float3 MixFog(float3 c, float f) { return c * f; }
'''
src = SRC.read_text()
common = re.search(r'HLSLINCLUDE(.*?)ENDHLSL', src, re.S).group(1)
passes = re.findall(r'HLSLPROGRAM(.*?)ENDHLSL', src, re.S)
clean = lambda t: '\n'.join(l for l in t.split('\n') if not l.lstrip().startswith(('#include', '#pragma')))
bad = 0
for i, body in enumerate(passes):
    v = re.search(r'#pragma vertex (\w+)', body).group(1)
    f = re.search(r'#pragma fragment (\w+)', body).group(1)
    path = OUT / f'pass{i}.hlsl'
    path.write_text(CORE + clean(common) + clean(body))
    for stage, entry in (('vert', v), ('frag', f)):
        spv = OUT / f'pass{i}.{stage}.spv'
        r = subprocess.run(['glslangValidator', '-D', '-V', '--auto-map-bindings', '--auto-map-locations', '-S', stage, '-e', entry,
                            '-o', str(spv), str(path)], capture_output=True, text=True)
        print(f'pass {i} {stage}:', 'ok' if r.returncode == 0 else 'FAIL')
        if r.returncode:
            bad += 1
            print(r.stdout[-3500:], r.stderr[-1500:])
samplers = re.findall(r'SAMPLER\((\w+)\)', common)
print(len(samplers), 'sampler states declared by the shader:', ', '.join(samplers))
sys.exit(1 if bad else 0)
