from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
src=ROOT.parent.parent.parent/'unity/AthenHill/Assets/AthenHill/Scripts/KaraveenVehicles/KaraveenVehicleQa.cs'
original=src.read_text()
needle='return new{vehicle=vehicle?vehicle.NativeSnapshot():null,mission=mission?mission.NativeSnapshot():null,'
assert original.count(needle)==1
s=original.replace(needle,'return new{vehicle=vehicle?vehicle.NativeSnapshot():null,mission=mission?mission.NativeSnapshot():null,\n    drivenId=YardMuleVehicle.Driven?YardMuleVehicle.Driven.vehicleId:null,\n    vehicles=YardMuleVehicle.Instances.Select(v=>v.NativeSnapshot()).ToArray(),')
(ROOT/'KaraveenVehicleQa.cs').write_text(s)
(ROOT/'qa-stage.json').write_text(json.dumps({'baseSha256':hashlib.sha256(original.encode()).hexdigest(),'candidateSha256':hashlib.sha256(s.encode()).hexdigest(),'status':'staged outside Assets; preserves original vehicle/mission/workers fields and adds explicit identity records'},indent=2))
print('Staged identity-aware QA view outside Assets; original Mule snapshot preserved.')
