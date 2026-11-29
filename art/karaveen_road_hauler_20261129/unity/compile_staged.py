"""Roslyn compile of staged candidates without importing/editing Unity project files."""
from pathlib import Path
import importlib.util,tempfile,json,datetime,io,contextlib,hashlib
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent.parent
spec=importlib.util.spec_from_file_location('hauler_compile_check',REPO/'unity/tools/compile_check.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
refresh=mod.refreshed_sources
mapping={name:ROOT/name for name in ['YardMuleVehicle.cs','YardMuleDriverPose.cs','WardSaveData.cs','WardSaveGame.cs','KaraveenVehicleQa.cs','GameSession.cs'] if (ROOT/name).exists()}
def staged(old):
 result=refresh(old);isruntime=any('Scripts/KaraveenVehicles/' in p for p in result);istests=any('Tests/Editor/' in p for p in result)
 if isruntime:
  result=[str(mapping[Path(p).name]) if Path(p).name in mapping else p for p in result]
  result.extend(str(ROOT/name) for name in ['KaraveenVehicleSaves.cs','RoadHaulerMechanisms.cs','RoadHaulerService.cs','RoadHaulerLights.cs'])
 if not isruntime and not istests:result.extend(str(ROOT/name) for name in ['RoadHaulerDriverAnchorCalibration.cs','RoadHaulerAuthor20261129.cs','RoadHaulerRouteSurvey.cs','RoadHaulerDriverAnimationAuthor.cs','RoadHaulerRuntimeAssets.cs'])
 if istests:result.append(str(ROOT/'RoadHaulerVehicleTests.cs'))
 return sorted(set(result))
mod.refreshed_sources=staged
scratch=Path('/home/teknetik/.cache/road-hauler-compile');scratch.mkdir(exist_ok=True)
results=[];output=io.StringIO()
with tempfile.TemporaryDirectory(prefix='candidate-',dir=scratch) as out:
 fresh={}
 for name,stem,deps in mod.ASSEMBLIES:
  with contextlib.redirect_stdout(output):ok=mod.build(name,stem,deps,out,fresh)
  results.append({'assembly':name,'passed':ok})
  if not ok:break
record={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'staged C# runtime/editor/test compilation only; no Unity import or test execution','candidateFiles':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.cs')},'results':results,'output':output.getvalue()}
print(output.getvalue())
(ROOT/'../review/staged-compile.json').write_text(json.dumps(record,indent=2))
with (ROOT/'../review/staged-compile-history.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
raise SystemExit(0 if len(results)==3 and all(r['passed'] for r in results) else 1)
