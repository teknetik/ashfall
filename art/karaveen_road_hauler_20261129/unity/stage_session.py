"""Stage only the hauler-specific recovery branch; original Mule/world behaviour remains verbatim."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
p=ROOT.parent.parent.parent/'unity/AthenHill/Assets/AthenHill/Scripts/GameSession.cs'
original=p.read_text()
before='public void ResetPlayer(){if(!HasStarted)return;Close();if(FreightHandling)FreightHandling.RecoverRun();'
after='public void ResetPlayer(){if(!HasStarted)return;Close();if(YardMuleVehicle.Driven&&!YardMuleVehicle.Driven.IsPrimary){YardMuleVehicle.Driven.ResetToDepot();return;}if(FreightHandling)FreightHandling.RecoverRun();'
if original.count(before)!=1:raise RuntimeError('Current GameSession recovery hook differs; reread and merge explicitly')
candidate=original.replace(before,after)
(ROOT/'GameSession.cs').write_text(candidate)
(ROOT/'session-stage.json').write_text(json.dumps({'baseSha256':hashlib.sha256(original.encode()).hexdigest(),'candidateSha256':hashlib.sha256(candidate.encode()).hexdigest(),'scope':'Hauler-only pause recovery does not reset/voice the separate Mule cargo mission; staged outside Assets, native recovery regression pending'},indent=2))
print('Staged optional hauler pause-recovery branch outside Assets.')
