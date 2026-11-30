"""Retained v6 preparation attempt; its earlier-exit receipt failed before launch.

The accepted immutable v7 snapshot binds the last (shop) exit instead. This
historical generator and its failed report remain as evidence, not a new grant.
"""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme'
OLD=STATE/'combined-20261130/native-v5'
DEST=STATE/'combined-20261130/native-v6'
OUT=ROOT/'unity/evidence/combined_delivery/20261130/native-pip-20261130T100236'
HISTORY=OUT/'earned-save-history/1796036177092084524-b743c0a604ae'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not DEST.exists()
report=json.loads((OUT/'report.json').read_text())
checks=report['checks']
assert sum(c['passed'] and c['check']=='vehicle stopped at route target' for c in checks)==16
exit_check=next(c for c in checks if c['check']=='safe exit stands on ground')
assert exit_check['passed'] and not report['passed']
raw=(HISTORY/'ward-save.json').read_bytes();saved=json.loads(raw)
state=json.loads((HISTORY/'vehicle-state.json').read_text())
receipt=json.loads((HISTORY/'receipt.json').read_text())
assert hashlib.sha256(raw).hexdigest()==receipt['saveSha256']
assert state['frame']==json.loads((HISTORY/'snapshot.json').read_text())['frame']==1869
assert not state['vehicle']['occupied'] and abs(state['vehicle']['speedMps'])<.2
assert saved['expedition']['position']==dict(zip('xyz',[-55.154937744140625,.029999829828739166,-.6663636565208435]))
assert state['robotRescue']['bedMass']==22 and state['robotRescue']['seatedInBed']
qualified=dict(sha256=receipt['saveSha256'],stoppedSpeed=state['vehicle']['speedMps'],
               returnedExit=dict(player=exit_check['detail']),parent=str(OUT),
               reportSha256=sha(OUT/'report.json'),observation=receipt,
               qualification='Sixteen stopped driving endpoints and safe animated exit passed; original whole case remains 92/93, failed subsequent foot approach.')
DEST.mkdir()
for rel,expected in json.loads((OLD/'scripts-sha256.json').read_text()).items():
    assert sha(OLD/rel)==expected,rel
    p=DEST/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(OLD/rel,p);p.chmod(p.stat().st_mode|0o200)
    if p.suffix in ('.py','.sh') or rel=='bin/systemd-run':
        p.write_text(p.read_text().replace(str(OLD),str(DEST)).replace('combined-20261130/native-v5','combined-20261130/native-v6'))
fixture=DEST/'pip/earned-parking.json';fixture.write_bytes(raw)
bound=DEST/'pip/earned-parking-receipt.json';bound.write_text(json.dumps(qualified,indent=2)+'\n')
reference=STATE/'first-robot/native-r4-shop-stand-v3/check_pip_rescue.py'
code=reference.read_text()
code=code.replace('parent = Path("/home/teknetik/code/ao2-first-companion/unity/evidence/pip_recovery/20261129/native-044648942214617")','parent = Path(__file__).resolve().parent')
code=code.replace('source = parent / "earned-saves/parked-with-pip.json"','source = parent / "earned-parking.json"')
code=code.replace('"parked-with-pip-receipt.json"','"earned-parking-receipt.json"')
code=code.replace('41608d4c4618f346f87857da2b242ef81cc210d37dcb041d97f67df9b978714b',sha(fixture))
code=code.replace('058d3cc542f823c40a9a142917ca6f6bf954b2aef06bea37dfc77f528d1773cc',sha(bound))
code=code.replace("mule.approach_slot('cargoSockets', 2)","mule.approach_slot('cargoSockets', 2, shop_return=True)")
code=code.replace('tolerance=.15)','tolerance=.15, shop_return=True)')
(DEST/'pip/check_pip_rescue.py').write_text(code)
# Ordinary camera pitch/zoom only. No actor, time, physics, geometry or speed changes.
p=DEST/'pip/software_inputs.py';code=p.read_text()
code=code.replace('    def walk_to(x, z, tol=.8, timeout=25, run=False):','    def walk_original(x, z, tol=.8, timeout=25, run=False):')
marker='    qa.wait = lambda predicate'
addition='''    def walk_to(x, z, tol=.8, timeout=25, run=False):
        if tol >= .4:
            return walk_original(x, z, tol, timeout, run)
        camera = qa.snap()['camera']
        saved_pitch, saved_boom = camera['pitch'], camera['boom']
        before = frame()
        began = time.monotonic()
        try:
            # Looking at nearby paving reduces the software renderer's visible work.
            # Original physical movement, landing and contact predicates remain in force.
            command('cameraBoom', boom=0.)
            command('cameraPitch', pitch=80.)
            first = frame()
            real_wait(lambda: frame() >= first+3, 110, what='three downward-view frames before precise walking')
            return walk_original(x, z, tol, timeout, run)
        finally:
            qa.release_all()
            with suppress(Exception):
                with (qa.RUN/'foot-camera-observations.jsonl').open('a') as stream:
                    stream.write(json.dumps(dict(target=[x,z],tolerance=tol,frameBefore=before,frameAfter=frame(),wallSeconds=time.monotonic()-began,position=qa.pos()))+'\\n')
            command('cameraPitch', pitch=saved_pitch)
            command('cameraBoom', boom=saved_boom)

'''
assert marker in code;p.write_text(code.replace(marker,addition+marker))
files={str(p.relative_to(DEST)):sha(p) for p in DEST.rglob('*') if p.is_file()}
for p in DEST.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
for p in list(DEST.rglob('*.sh'))+[DEST/'bin/systemd-run']:
    subprocess.run(['bash','-n',str(p)],check=True)
(DEST/'scripts-sha256.json').write_text(json.dumps(files,indent=2)+'\n')
review=ROOT/'art/combined_delivery_20261130/native-v6';shutil.copytree(DEST,review)
(review/'REVIEW.json').write_text(json.dumps(dict(frozenManifest=sha(DEST/'scripts-sha256.json'),sourceCase=str(reference),checkpoint=qualified,change='Distinct genuine-parking continuation; camera looks down during precise real-key walking. All original handoff, cargo, gait and real Continue assertions retained.'),indent=2)+'\n')
print(json.dumps(dict(directory=str(DEST),manifest=sha(DEST/'scripts-sha256.json'),files=len(files))))
