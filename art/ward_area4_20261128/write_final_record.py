"""Write final production records only after qualified installation and smoke."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];H=Path(__file__).resolve().parent;S=Path.home()/'.local/state/ward-programme/area4-20261128';E=R/'unity/evidence/area4/20261128'
assert (S/'qualification.status').read_text().strip()=='stage=complete\nrc=0'
assert json.loads((S/'native/installed/report.json').read_text())['passed']
p=json.loads((E/'performance-summary.json').read_text());m=json.loads((E/'build/installed-build.json').read_text());audit=json.loads((E/'preservation-audit.json').read_text());assert audit['passed']
results=json.loads((E/'native-results.json').read_text());cases={r['case']:r for r in results}
f=lambda x:format(x,'.2f')
lines=['# Area 4 — Seed court: final native evidence','',
'Installed **seedcourt-r2** at `unity/AthenHill/Builds/batch-final-20261127`, retaining all three earlier areas. Carl’s ordinary in-game verdict is pending.','',
'## Identity and conditions','',
'HEAD `29539c3edde2531f903a53822dea12da501db4ff`, existing dirty `codex/ward-residential-greybox` checkout. Scene SHA-256 `'+m['sceneSha256']+'`. All '+str(len(m['files']))+' qualified package files retain their recorded inodes, sizes and mtimes through installation. Runtime DLL is unchanged from cistern-r4. No commit, push, Day/VPS work or deployment.','',
'RTX 3060 12 GB / i9-10850K, NVIDIA 615.78.08, 1920×1080 High, render scale 1.0, OpenGL Core, uncapped, private **3,072 MB** mip budget. Periodic diagnostics stop before timing. Profiled paths use real keyboard traversal with running; the separate video uses walking. Video is separate from frame sampling. Shipping defaults are unchanged; GPU timing is unavailable.','',
'## Verification','',
'Source compilation: **269 runtime / 233 Editor / 102 test sources**. No fresh full Edit Mode execution. Finished saved/reopened clearance: **871** samples, zero ground discontinuity. Both-LOD geometry audit passes; source near/far geometry is **407,526 / 82,268 triangles**, excluding reused props/actors and shadow/depth/colour submissions.','',
'| Final native case | Passed checks |','| --- | --- |']
for case,label in [('connections','Area 4 traversal and verbs'),('area3-connections','Area 3 traversal'),('area2-connections','Area 2 traversal'),('households','Original households/residents'),('original-connections','Original connections'),('city-range','City/range'),('moving','Area 4 day warmed walk'),('moving-night','Area 4 initial night warmed walk'),('moving-night-repeat','Area 4 night repeat'),('night-turns','Focused night street turns'),('walkthrough','Separate walkthrough'),('installed','Installed-path smoke')]:
 r=cases[case];assert r['passed'];lines.append('| '+label+' | '+str(r['checks'])+'/'+str(r['checks'])+' |')
lines+=['','Twenty native day/night images and a separate real-input walkthrough support [art review](../../../../art/ward_area4_20261128/REVIEW.md). The table/post intersection and dark central bench in r1 were rejected and corrected in r2. Earlier failed/aborted cases remain retained with their reports/logs; see [QA infrastructure](qa-infrastructure.md).','',
'## New-area walking','',
'| Route | Seconds | FPS | p50 / p95 / p99 / max ms | >50 / >100 / >200 ms |','| --- | --- | --- | --- | --- |']
for key,label in [('newAreaWalk','Day'),('newAreaNightWalk','Night initial'),('newAreaNightRepeat','Night repeat'),('focusedNightTurns','Focused night turns')]:
 d=p[key];lines.append('| '+label+' | '+f(d['seconds'])+' | '+f(d['averageFps'])+' | '+' / '.join(f(d[k]) for k in ['p50Ms','p95Ms','p99Ms','maxMs'])+' | '+' / '.join(str(d[k]) for k in ['framesOver50','framesOver100','framesOver200'])+' |')
lines+=['','## Matched added cost','',
'Two alternating common-camera pairs compare cistern-r4 and seedcourt-r2. Raw frames, per-pair distributions and hardware readings remain under `native/`; averages below use both rounds, without discarding hitches.','',
'| Camera / hour | Mean added p50 ms | Baseline / candidate max ms | Baseline / candidate >100 ms |','| --- | --- | --- | --- |']
for r in p['cameraComparisons']:
 a=[v['baseline'] for v in r['runs']];b=[v['candidate'] for v in r['runs']]
 lines.append('| '+r['camera']+' / '+str(r['hour'])+' | '+f(r['meanP50DeltaMs'])+' | '+f(max(v['maxMs'] for v in a))+' / '+f(max(v['maxMs'] for v in b))+' | '+str(sum(v['framesOver100'] for v in a))+' / '+str(sum(v['framesOver100'] for v in b))+' |')
lines+=['','| Isolated route | Baseline → candidate FPS | Added p50 ms | Baseline / candidate max ms | Baseline / candidate >100 ms |','| --- | --- | --- | --- | --- |']
for key,label in [('city','Existing city'),('originalResidential','Original residential')]:
 d=p['isolatedMatchedWalks'][key];a,b=d['baseline'],d['candidate'];lines.append('| '+label+' | '+f(a['averageFps'])+' → '+f(b['averageFps'])+' | '+f(d['p50DeltaMs'])+' | '+f(a['maxMs'])+' / '+f(b['maxMs'])+' | '+str(a['framesOver100'])+' / '+str(b['framesOver100'])+' |')
t=p['instrumentedQualifiedPlayers'];lines+=['','## Resources, preservation and limits','',
'Instrumented qualified-case actual player scopes peak at **'+str(t['peakBytes'])+' bytes** ('+f(t['peakBytes']/1024**3)+' GiB), swap peak '+str(t['swapPeakBytes'])+' bytes; observed high/max/OOM/kill counts '+str(t['highEvents'])+'/'+str(t['maxEvents'])+'/'+str(t['oomEvents'])+'/'+str(t['oomKills'])+'. These scopes retain 10 GiB high / 12 GiB maximum / 1 GiB swap and OOMPolicy=kill. The outer harness sampler is not player RSS. Instrumentation starts after the first baseline camera run; its wrapper telemetry is retained separately. The retained rejected r1 connections case separately reached its 1 GiB swap allowance. candidate-city-2 recorded 3,468 high-water events, with zero max/OOM/kill events; these are retained rather than reported as zero pressure. The initial night cluster case itself had zero high/max/swap/OOM events. Recorded driver-wide VRAM peak: **'+str(p['driverWidePeakVramMiB'])+' MiB**, including the shared desktop.','',
'Preservation audit passes '+str(audit['protectedFiles'])+' starting dirty/existing asset files with no removed old scene documents. Existing scene changes are limited to the planned basin/boundary mesh references, one collider, four landmarks and lamp registrations. Original references and scoped rollback remain in `originals.json`; [source/recovery](../../../../art/ward_area4_20261128/README.md).','',
'The initial Area 4 night traversal contains **22 frames over 100 ms**, peaking at **228.40 ms** in its early north-street segment. The fresh repeated route and focused turn check are recorded separately above; they do not erase the original cluster or establish its cause. See [night hitch review](HITCH-REVIEW.md). This is a retained qualification limit, not an unqualified steady-30/night certificate.','',
'Area 3’s initial combined-sequence candidate hitch clusters remain unexplained: city/residential max **276.19 / 200.92 ms**, **22 / 24** frames over 100 ms. Clean isolated repeats did not erase them or prove capture caused them. Area 4 uses isolated walks and does not recertify that combined sequence. See [retained Area 3 hitch review](../../../../unity/evidence/area3/20261128/HITCH-REVIEW.md). The older daylight hill regression **40.1 → 30.3 FPS** also remains unresolved. Whole-city/default-budget High is not certified.','',
'Upper homes are closed, textiles static, fixtures are dressing, and map artwork is unchanged. Outer lanes/shared wall/beds are dimmer at night; fine masonry edges can shimmer. No new residents, dialogue or cloud generation; recorded cloud spend **$0**. Agent review accepts the bounded addition with recorded limits. Carl’s in-game verdict remains pending.','']
(E/'README.md').write_text('\n'.join(lines))
print(E/'README.md')
