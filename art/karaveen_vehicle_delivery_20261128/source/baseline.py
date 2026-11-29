from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path('/home/teknetik/code/ao2');S=Path('/home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
S.mkdir(parents=True,exist_ok=True)
scene=R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
assert sha(scene)=='bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95','Recheck scene: district handoff identity changed'
shutil.copy2(scene,S/'scene-before-vehicle-delivery.unity')
files=subprocess.check_output(['git','ls-files','unity/AthenHill/Assets','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages'],cwd=R,text=True).splitlines()
manifest={p:sha(R/p) for p in files if (R/p).is_file()}
(S/'protected-source-baseline.json').write_text(json.dumps(manifest,indent=2))
(S/'starting-status.txt').write_text(subprocess.check_output(['git','status','--short'],cwd=R,text=True))
subprocess.run(['cp','-a','--reflink=auto',str(R/'unity/AthenHill/Builds/batch-final-20261127'),str(S/'baseline-districts-r3b')],check=True)
(S/'baseline-identity.json').write_text(json.dumps({'sceneSha256':sha(scene),'runtimeSha256':sha(R/'unity/AthenHill/Builds/batch-final-20261127/AthenHill_Data/Managed/Assembly-CSharp.dll'),'trackedSourcePaths':len(manifest)},indent=2))
print('BASELINE_CAPTURED',len(manifest),'tracked source paths; scene and installed package preserved')
