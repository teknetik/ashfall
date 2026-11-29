"""Stage save changes outside Assets; no current source writes."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent.parent
base=REPO/'unity/AthenHill/Assets/AthenHill/Scripts/Save'
records={}
for name in ['WardSaveData.cs','WardSaveGame.cs']:
 original=(base/name).read_text();s=original
 def replace(a,b):
  global s
  if s.count(a)!=1:raise RuntimeError((name,a,s.count(a)))
  s=s.replace(a,b)
 if name=='WardSaveData.cs':
  replace('  public YardMuleState yardMule;','  public YardMuleState yardMule;\n  /// Additional stable-identity Karaveen vehicles (29 Nov2026), additive v4; old saves recover them at their depots.\n  public KaraveenVehicleRecord[] vehicles;')
 else:
  replace('  YardMuleVehicle freightVehicle;','  YardMuleVehicle[] freightVehicles=Array.Empty<YardMuleVehicle>();')
  replace('   freightVehicle=YardMuleVehicle.Current?YardMuleVehicle.Current:FindAnyObjectByType<YardMuleVehicle>();\n   if(freightVehicle)freightVehicle.Changed+=MarkDirty;',
   '   freightVehicles=YardMuleVehicle.Instances;\n   foreach(var vehicle in freightVehicles)vehicle.Changed+=MarkDirty;')
  replace('   if(freightVehicle)freightVehicle.Changed-=MarkDirty;',
   '   foreach(var vehicle in freightVehicles)if(vehicle)vehicle.Changed-=MarkDirty;')
  replace('    yardMule=YardMuleVehicle.Current?YardMuleVehicle.Current.Capture():null',
   '    yardMule=YardMuleVehicle.Current?YardMuleVehicle.Current.Capture():null,\n    vehicles=KaraveenVehicleSaves.Capture()')
  replace('    if(YardMuleVehicle.Current)YardMuleVehicle.Current.Restore(data.yardMule);',
   '    if(YardMuleVehicle.Current)YardMuleVehicle.Current.Restore(data.yardMule);\n    KaraveenVehicleSaves.Restore(data.vehicles);')
 (ROOT/name).write_text(s)
 records[name]={'baseSha256':hashlib.sha256(original.encode()).hexdigest(),'candidateSha256':hashlib.sha256(s.encode()).hexdigest()}
(ROOT/'save-stage.json').write_text(json.dumps({'status':'outside Assets; compile and tests pending; reread current source after handoff','files':records},indent=2))
print('Save candidates prepared outside Assets; unchanged v4 and original yardMule field.')
