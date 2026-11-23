"""Compile both stages of every burn-zone shader against the project's URP/Core includes, as GLCore, with glslang.

  python3 work/shader_check.py      (needs glslangValidator; no Unity). It is a syntax and type check only.
"""
import re, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4] / 'unity/AthenHill'
SHADERS = ROOT / 'Assets/AthenHill/Shaders/BurnZones'
ok = True
with tempfile.TemporaryDirectory(prefix='burn-shaders-') as tmp:
    tmp = Path(tmp)
    (tmp / 'Packages').mkdir()
    for pkg in (ROOT / 'Library/PackageCache').iterdir():
        (tmp / 'Packages' / pkg.name.split('@')[0]).symlink_to(pkg)
    (tmp / 'BurnCommon.hlsl').symlink_to(SHADERS / 'BurnCommon.hlsl')
    for shader in sorted(SHADERS.glob('*.shader')):
        body = re.search(r'HLSLPROGRAM(.*?)ENDHLSL', shader.read_text(), re.S).group(1)
        body = re.sub(r'#include_with_pragmas "[^"]*/Fog.hlsl"', '', body)
        body = re.sub(r'^\s*#pragma.*$', '', body, flags=re.M)
        vert = 'BurnVertex' if 'BurnVaryings i) : SV_Target' in body else 'Vert'
        for fog in (0, 1):
            for stage, entry in (('vert', vert), ('frag', 'Frag')):
                defines = ['SHADER_API_D3D11 1', 'SHADER_TARGET 50', 'UNITY_COMPILER_DXC 0', 'UNITY_VERSION 60000600',
                           'SHADER_STAGE_%s 1' % ('VERTEX' if stage == 'vert' else 'FRAGMENT'), ]
                if fog:
                    defines += ['FOG_LINEAR 1', 'FOG_LINEAR_KEYWORD_DECLARED 1']
                src = tmp / 'shader.hlsl'
                defines.append('INTRINSIC_WAVEREADFIRSTLANE 1')
                (tmp / 'pre.c').write_text(''.join('#define %s\n' % d for d in defines) + body)
                pre = subprocess.run(['gcc', '-E', '-P', '-x', 'c', '-undef', '-nostdinc', '-w', '-I' + str(tmp), str(tmp / 'pre.c')],
                                     capture_output=True, text=True)
                text = re.sub(r'^\s*#pragma.*$', '', pre.stdout, flags=re.M)
                # glslang folds min16float into float: drop Core's duplicate min16float overloads
                text = re.sub(r'\b\w+\s+\w+\([^(){};]*\bmin16float[^(){};]*\)\s*\{[^{}]*\}', '', text)
                text = re.sub(r'\bsampler(1D|2D|3D|CUBE)\b', r'legacySampler\1', text)   # legacy names glslang reserves
                text = re.sub(r'\bhalf(\d(x\d)?)?\b', r'double\1', text)   # glslang folds half into float too; keep the overloads apart
                src.write_text(text)
                if pre.stderr:
                    print('   cpp: ' + pre.stderr[:700])
                r = subprocess.run(['glslangValidator', '-D', '-V', '--auto-map-bindings', '--auto-map-locations', '-S', stage,
                                    '-e', entry, '-I' + str(tmp), '-o', str(tmp / 'o.spv'), str(src)], capture_output=True, text=True, cwd=tmp)
                print('%-12s %s fog=%d %s' % (shader.stem, stage, fog, 'OK' if r.returncode == 0 else 'FAILED'))
                if r.returncode:
                    ok = False
                    m = re.search(r'shader.hlsl:(\d+):', r.stdout + r.stderr)
                    if m:
                        print('   > ' + text.splitlines()[int(m.group(1)) - 1][:300])
                    print('   ' + '\n   '.join((r.stdout + r.stderr).splitlines()[:9]))
raise SystemExit(0 if ok else 1)
