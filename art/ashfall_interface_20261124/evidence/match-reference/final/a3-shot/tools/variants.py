"""Prints the numbers of a tuning run's variants (task a3-shot): tune_anchor_shot_native.py's report.json.

Usage: variants.py REPORT.json [sections]
"""
import json
import sys

r = json.load(open(sys.argv[1]))
show_sections = len(sys.argv) > 2
for tag, v in (r.get('variants') or {}).items():
    q = v.get('quad') or {}
    cov = v.get('cover') or {}
    parts = {p['name']: (p.get('inside'), round(p.get('minGapPixels') or 0, 1), p.get('lossyScale')) for p in cov.get('parts') or []}
    print(f"{tag}: armScale {v.get('armScale')} strap {v.get('strapScale')} light {v.get('light')} face {v.get('face')} "
          f"area {q.get('areaShare')} beamFade {v.get('beamFade')} veil {v.get('beamVeil')}")
    print(f"   elbow {v.get('elbow')} wrist {v.get('wrist')} knuckles {v.get('knuckles')} thumbTip {v.get('thumbTip')}")
    print(f"   cover parts {parts}")
    acc = v.get('acceptance') or {}
    if acc:
        print('   acceptance ' + ' '.join(f"{k}:{'ok' if t.get('passed') else 'NO'}" for k, t in acc.items()))
    s = v.get('sections')
    if s and show_sections:
        print(f"   roll first {s.get('rollFirst')} upper {s.get('upperRoll')} forearm {s.get('forearmRoll')} limit {s.get('forearmRollLimit')} handRoll {s.get('handRoll')}")
        for st in s.get('stations') or []:
            print(f"     at {st.get('at'):.2f}: radial {st.get('radialMm')} dorsal {st.get('dorsalMm')} mm, screen {st.get('screenPx')} px "
                  f"(unscaled {st.get('unscaledRadialMm')} / {st.get('unscaledDorsalMm')}; n {st.get('vertices')})")
