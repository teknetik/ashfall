"""Serial Blender production, following projection completion; a failed stage stops the batch."""
import json,subprocess,sys,time
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
S=Path('/home/teknetik/.local/state/ward-programme/residential-dressing-20261127')
PEOPLE={'grower':('CourtyardGrower','rest'),'mender':('CourtyardMender','rest'),'child_a':('CourtyardBoy','play'),'child_b':('CourtyardGirl','play')}
for _ in range(240):
    if all((H/'production/textures'/n/'stats.json').exists() for n in PEOPLE) and (H/'runtime/mender/anim_only/walk.glb').exists():break
    time.sleep(5)
else:raise SystemExit('Texture or preceding model stages not ready; no partial batch imported')
with (S/'build-resident-runtime.log').open('w') as log:
    def run(args):subprocess.run([str(a) for a in args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    for name,(title,extra) in PEOPLE.items():
        d=H/'runtime'/name
        run(['uv','run','--offline','--with','pillow','python',H/'prepare_runtime.py',name])
        run([S/'blender_review.sh',H/'production/build_npc.py','--',d/'input/rigged.glb',d/'tex',d/'rigged_fixed.glb',title,'65000' if name=='child_a' else '36000','7000'])
        run(['python3',ROOT/'art/npc_rebuild_20261122/build/clips.py',d/'rigged_fixed.glb',d/'anim_only',*(str(d/'input'/f'{c}.glb')+'='+c for c in ['idle',extra,'walk'])])
        log.flush();print('RUNTIME_MODEL_READY',name,flush=True)
(H/'runtime/batch-ready.json').write_text(json.dumps({'people':list(PEOPLE),'review_required':True},indent=1))
