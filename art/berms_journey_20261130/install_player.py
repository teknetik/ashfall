"""Verify qualification, preserve source/player recovery, and exchange whole players."""
from pathlib import Path
import ctypes
import datetime
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
EVIDENCE=ROOT/'unity/evidence/berms_journey/20261130'
STATE=Path.home()/'.local/state/ward-programme/berms-journey-20261130'
NORMAL=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
CANDIDATE=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
RECOVERY=STATE/'recovery/combined-player-before'
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def no_apps():
    for p in Path('/proc').glob('[0-9]*'):
        try:exe=(p/'exe').resolve(strict=True)
        except (OSError,RuntimeError):continue
        assert exe.name not in ('Unity','AthenHill.x86_64','blender'),(p.name,str(exe))

def record(path,value):
    raw=json.dumps(value,indent=2)+'\n'
    if path.exists():assert path.read_text()==raw,'An existing record differs: '+str(path)
    else:path.write_text(raw)

def qualification():
    q=json.loads((EVIDENCE/'qualification.json').read_text())
    assert q['passed'] and q['sourceManifestSha256']==sha(ART/'candidate-source.json')
    source=json.loads((ART/'candidate-source.json').read_text())
    assert source['head']==subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    scopes=['unity/AthenHill/Assets','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages']
    dirty=subprocess.check_output(['git','ls-files','-m','-o','--exclude-standard','-z','--',*scopes],cwd=ROOT)
    actual={p.decode() for p in dirty.split(b'\0') if p}
    expected={row['path'] for row in source['modifiedAndAddedInputs']}|set(source.get('deletedInputs',[]))
    assert actual==expected,dict(unrecorded=sorted(actual-expected),missing=sorted(expected-actual))
    for row in source['modifiedAndAddedInputs']:
        p=ROOT/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],str(p)
    for relative in source.get('deletedInputs',[]):assert not (ROOT/relative).exists(),relative
    test=ET.parse(ROOT/q['tests']['xml']).getroot()
    assert test.attrib['result']=='Passed' and int(test.attrib['failed'])==0 and int(test.attrib['skipped'])==0
    assert int(test.attrib['passed'])==int(test.attrib['total'])>=1143
    assert int(test.attrib['total'])==q['tests']['expectedCount']
    assert (ROOT/q['tests']['exit']).read_text().strip()=='0'
    focused=ET.parse(ROOT/q['focusedTests']['xml']).getroot()
    assert focused.attrib['result']=='Passed' and int(focused.attrib['failed'])==0 and int(focused.attrib['skipped'])==0
    assert int(focused.attrib['passed'])==int(focused.attrib['total'])>=35
    assert (ROOT/q['focusedTests']['exit']).read_text().strip()=='0'
    assert (ROOT/q['build']['exit']).read_text().strip()=='0'
    build=json.loads((ROOT/q['build']['result']).read_text())
    assert build['result']=='Succeeded' and build['errors']==0
    identity=json.loads((ROOT/q['build']['identity']).read_text())
    assert identity['sourceManifestSha256']==q['sourceManifestSha256']
    for row in identity['files']:
        path=CANDIDATE/row['path']
        assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],str(path)
    assert len(q['native'])>=9
    required={'cargo','workshop','range','rescue','rifle','equipment','smoke','visual','pip_return'}
    assert required=={row['case'] for row in q['native']}
    for row in q['native']:
        p=ROOT/row['report'];result=json.loads(p.read_text())
        assert result['passed'] and all(c['passed'] for c in result['checks']),str(p)
        assert (p.parent/'wrapper-exit').read_text().strip()=='0',str(p)
        if row['case']=='rifle':assert any(c['check']=='the entire rifle barrel was manufactured with real bench input' and c['passed'] for c in result['checks'])
        if row['case']=='pip_return':
            assert not result.get('cityDiagnostic')
            assert any(c['check']=='the isolated loaded return reached Second Shift' and c['passed'] for c in result['checks'])
            assert any(c['check']=='real Continue preserved returned Pip, repair and companion link' and c['passed'] for c in result['checks'])
            assert any(c['check']=='the isolated loaded return finished without a down or respawn' and c['passed'] for c in result['checks'])
            axis_check=next(c for c in result['checks'] if c['check']=='keyboard steering keeps full Mule throttle and steering')
            assert axis_check['passed'] and axis_check['detail']['throttle']>.99 and abs(axis_check['detail']['steering'])>.99
            assert result['initialClearedEncounters']['changes'] and result['linkedReturnFixture']
            samples=json.loads((p.parent/'drive-samples.json').read_text())
            assert len(samples)>1000 and all(s['wheels']>=2 and s['clearance'] is not None and s['clearance']>=.12 and not s['overlaps'] for s in samples)
            import math
            assert sum(math.hypot(b['position'][0]-a['position'][0],b['position'][2]-a['position'][2]) for a,b in zip(samples,samples[1:]))>500
        for log in result['closedLogs']:
            p=Path(log['file']);assert sha(p)==log['sha256'] and not log['errors']
            text=p.read_text(errors='replace')
            assert not re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',text,re.I),str(p)
            assert (p.parent/'observed-exit').read_text().strip()=='0',str(p)
    assert json.loads((EVIDENCE/'verify.json').read_text())['passed']
    # The project accepts explicitly bounded linked native scopes. Preserve the
    # failed whole attempt and independently reproduce its accepted outward slice;
    # never relabel that raw attempt or claim one uninterrupted expedition.
    outward_path=ROOT/q['outwardRecovery']['report'];outward=json.loads(outward_path.read_text())
    assert sha(outward_path)==q['outwardRecovery']['reportSha256']
    assert outward['outwardScopePassed'] and not outward['wholeAttemptPassed'] and not outward['continuityCertified']
    raw_path=ROOT/outward['sourceReport'];assert sha(raw_path)==outward['sourceReportSha256']
    raw=json.loads(raw_path.read_text());assert not raw['passed']
    failures=[c for c in raw['checks'] if not c['passed']]
    assert len(failures)==1 and "'phase': 'pip-full-loaded-return'" in failures[0]['detail'] and 'COL_Container' in failures[0]['detail']
    snapshot_path=ROOT/outward['sourceSnapshot'];assert sha(snapshot_path)==outward['snapshotSha256']
    snapshot=json.loads(snapshot_path.read_text());assert snapshot['combat']['downs']==0
    trace_path=ROOT/outward['driveSamples'];assert sha(trace_path)==outward['driveSamplesSha256']
    trace=json.loads(trace_path.read_text());end=next(i for i,s in enumerate(trace) if s['phase'].startswith('pip-full-loaded-return'))
    assert end==outward['acceptedDriveSlice']['endExclusive'] and end>1000
    assert all(s['wheels']>=2 and s['clearance'] is not None and s['clearance']>=.12 and not s['overlaps'] for s in trace[:end])
    contacts=[c for c in raw['checks'] if c['check'].startswith('both real hands reached the robot tray: field-')]
    assert len(contacts)==2 and all(c['passed'] and c['detail']['verified'] and max(c['detail']['leftHandError'],c['detail']['rightHandError'])<=.08 for c in contacts)
    assert any(c['check']=='the rescued robot is a real bed load' and c['passed'] for c in raw['checks'])
    for row in raw['closedLogs']:
        path=Path(row['file']);assert sha(path)==row['sha256'] and not row['errors']
        assert (path.parent/'observed-exit').read_text().strip()=='0'
        assert not re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',path.read_text(errors='replace'),re.I),str(path)
    ground_path=ROOT/q['groundBindings']['report'];ground=json.loads(ground_path.read_text())
    assert sha(ground_path)==q['groundBindings']['reportSha256'] and ground['passed']
    assert len(ground['reopened'])>=10 and all(r['mesh'] and r['visualMeshMatches'] for r in ground['reopened'])
    assert (ROOT/q['groundBindings']['exit']).read_text().strip()=='0'
    for name in q['sourceDeltas']:
        delta=json.loads((EVIDENCE/name).read_text());assert delta['passed']
    companion=json.loads((ROOT/q['companion']['report']).read_text())
    assert companion['passed'] and len(companion['checks'])>=39 and all(c['passed'] for c in companion['checks'])
    assert q['companion']['testedRevision']==identity['revision']
    assert sha(ROOT/q['companion']['report'])==q['companion']['reportSha256']
    assert (ROOT/q['companion']['exit']).read_text().strip()=='0'
    assert companion['closedLogs']
    assert any(c['check']=='native player closed cleanly' and c['passed'] and c['detail']==0 for c in companion['checks'])
    for row in companion['closedLogs']:
        path=Path(row['path']);assert sha(path)==row['sha256'] and not row['errors'],str(path)
        assert not re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',path.read_text(errors='replace'),re.I),str(path)
        assert (path.parent/'observed-exit').read_text().strip()=='0'
        assert json.loads((path.parent/'launch.json').read_text())['runtimeSha256']==next(r['sha256'] for r in identity['files'] if r['path'].endswith('/AthenHill.Runtime.dll'))
    combat_folder=(ROOT/q['companion']['report']).parent/'compact-large-text'
    for name in ('guard-away-before-snapshot.json','guard-away-final-snapshot.json'):
        assert json.loads((combat_folder/name).read_text())['combat']['downs']==0
    guard_walk=json.loads((combat_folder/'guard-away-walk-samples.json').read_text())
    assert guard_walk and all(s['downs']==0 for s in guard_walk)
    hud=q['hudLayout'];hud_path=ROOT/hud['report'];hud_report=json.loads(hud_path.read_text())
    assert sha(hud_path)==hud['reportSha256'] and hud_report['passed'] and hud_report['checks']
    assert sha(hud_path.parent/'qa-source/native_layout_checks.py')==hud['controllerSha256']
    assert all(c['passed'] for c in hud_report['checks'])
    assert (hud_path.parent/'wrapper-exit').read_text().strip()=='0'
    fixtures=hud_report['fixtures']
    assert fixtures['gapPanelUnits']==14 and fixtures['noPostStartPoseHealthInventoryGeometryCommands']
    assert set(fixtures['allowedPostStartBridge'])=={'uiSnapshot','capture','quit','interfaceMode','settingsSnapshot'}
    assert sha(fixtures['source'])==fixtures['sourceSha256']
    expected_cases={'genuine-save-1080','genuine-save-720-large','relay-720-large'}
    assert {c['name'] for c in fixtures['cases']}==expected_cases
    for case in fixtures['cases']:
        folder=hud_path.parent/case['name']
        start=hud_path.parent/'fixtures'/case['name']/'starting-save.json'
        assert sha(start)==case['initialSaveSha256']
        if not case['sensor']:
            assert not case['overrides'] and case['initialSaveSha256']==fixtures['sourceSha256']
        else:
            assert set(case['overrides'])=={'expedition.outside','expedition.position','expedition.yaw','lattice.unlockedModules','lattice.activeModules'}
        assert (folder/'observed-exit').read_text().strip()=='0'
        launch=json.loads((folder/'launch.json').read_text())
        assert launch['runtimeSha256']==next(r['sha256'] for r in identity['files'] if r['path'].endswith('/AthenHill.Runtime.dll'))
        names=['combat-receiver'] if case['sensor'] else ['long-receiver','wheel-open','wheel-closed','mission-expanded-again']
        for name in names:
            layout=json.loads((folder/(name+'-layout.json')).read_text())
            measurements=json.loads((folder/(name+'-measurements.json')).read_text())
            assert layout['state']=='Play' and measurements['gaps']
            assert all(g['gap']>=14 for g in measurements['gaps'])
            assert (folder/(name+'.png')).stat().st_size>0
            if case['sensor']:assert {'burn-risk','minimap'}<=set(measurements['visibleGuards'])
            else:
                header=next(e for e in layout['elements'] if e.get('name')=='oc-mission-head' and e.get('panel')!='anchor')
                assert header['visible'] and header.get('opacity',1)>0
        if case['sensor']:
            snapshot=json.loads((folder/'combat-receiver-snapshot.json').read_text())
            assert snapshot['combat']['downs']==0 and snapshot['hud']['ocular']['state']=='combat'
            assert snapshot['hud']['ocular']['groups']['missionDetail']==0
        if not case['sensor']:
            collapsed=json.loads((folder/'mission-collapsed-layout.json').read_text())
            assert collapsed['state']=='Play' and (folder/'mission-collapsed.png').stat().st_size>0
    assert len(hud_report['closedLogs'])==3
    for row in hud_report['closedLogs']:
        path=Path(row['path']);assert sha(path)==row['sha256'] and not row['errors'],str(path)
        assert not re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',path.read_text(errors='replace'),re.I),str(path)
    helper=q['helper'];assert sha(CANDIDATE/helper['packagedPath'])==helper['sha256']
    helper_tests=json.loads((ROOT/helper['tests']).read_text());live=json.loads((ROOT/helper['liveSmoke']).read_text())
    assert helper_tests['passed']==helper_tests['total']>=13 and helper_tests['observedExit']==0 and helper_tests['packagedSourceMatches']
    assert helper_tests['sourceSha256']==live['helperSourceSha256']==helper['sha256']
    assert live['text'] and live['audio_seconds']>0 and live['first_audio_ms']>=0
    runtime_sha=next(r['sha256'] for r in identity['files'] if r['path'].endswith('/AthenHill.Runtime.dll'))
    if runtime_sha!=helper['runtimeBaselineSha256']:
        accepted_runtime=runtime_sha
        if q.get('runtimeLayoutCompatibility'):
            layout=q['runtimeLayoutCompatibility'];path=ROOT/layout['report'];ui_delta=json.loads(path.read_text())
            assert sha(path)==layout['reportSha256'] and ui_delta['passed']
            assert ui_delta['afterAssemblySha256']==runtime_sha
            expected_ui={'System.Void AthenHill.OcularHud::.cctor()', 'System.Void AthenHill.OcularHud::KeepClear()', 'System.Void AthenHill.PipRadialMenu::Bind()'}
            assert set(ui_delta['changed'])==set(ui_delta['permittedMethods'])==expected_ui
            assert not ui_delta['added'] and not ui_delta['removed'] and not ui_delta['removedFields'] and not ui_delta['changedFields']
            assert ui_delta['addedFields']==['UnityEngine.UIElements.VisualElement AthenHill.OcularHud::pipStatus']
            assert ui_delta['unchangedMethods']==ui_delta['beforeMethodCount']-3==ui_delta['afterMethodCount']-3
            controls=json.loads((EVIDENCE/'runtime-comparator-controls.json').read_text())
            assert controls['passed'] and controls['positiveExit']==0 and controls['negativeExit']==1
            assert controls['negativeExpectedExtraMethod']=='System.Void AthenHill.YardMuleVehicle::FixedUpdate()'
            assert layout['variant']=='runtime_geometry_full_build'
            ui_source=json.loads((EVIDENCE/layout['sourceDelta']).read_text())
            assert ui_source['passed'] and ui_source['unchangedPriorInputs']==181
            assert ui_source['allNonCodeInputsIdenticalToR14']
            assert {r['path'] for r in ui_source['changed']}=={
                'unity/AthenHill/Assets/AthenHill/Scripts/Berms/PipRadialMenu.cs',
                'unity/AthenHill/Assets/AthenHill/Editor/BermsJourneyPass20261130.cs',
                'unity/AthenHill/Assets/AthenHill/Scripts/Interface/Lattice/OcularHud.cs'}
            assert ui_source['newlyModifiedInputs']==['unity/AthenHill/Assets/AthenHill/Scripts/Interface/Lattice/OcularHud.cs']
            accepted_runtime=ui_delta['beforeAssemblySha256']
        # R14 repairs only Mule keyboard-axis dispatch. Prove the rest of the
        # accepted runtime method bodies remain identical to the R13 player.
        compatibility=q['runtimeCompatibility'];path=ROOT/compatibility['report'];delta=json.loads(path.read_text())
        assert sha(path)==compatibility['reportSha256'] and delta['passed']
        assert delta['beforeAssemblySha256']==helper['runtimeBaselineSha256'] and delta['afterAssemblySha256']==accepted_runtime
        assert not delta['added'] and not delta['removed'] and len(delta['changed'])==1
        assert delta['changed'][0]['method'].startswith('AthenHill.YardMuleVehicle::FixedUpdate:')
        assert delta['unchangedMethods']==delta['beforeMethodCount']-1==delta['afterMethodCount']-1
        source_delta=json.loads((EVIDENCE/'r13-r14-source-delta.json').read_text())
        assert source_delta['unchangedInputs']==182 and [r['path'] for r in source_delta['changed']]==['unity/AthenHill/Assets/AthenHill/Scripts/KaraveenVehicles/YardMuleVehicle.cs']
    return q,source

def exchange():
    fn=ctypes.CDLL(None,use_errno=True).renameat2
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(CANDIDATE),-100,os.fsencode(NORMAL),2):raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
    fd=os.open(NORMAL.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

mode=sys.argv[1];assert mode in ('prepare','install')
locks=[]
try:
    for name in ('blender-1.lock','unity.lock'):
        stream=(STATE.parent/name).open('a');fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(stream)
    no_apps();subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
    q,source=qualification()
    previous=manifest(NORMAL);candidate=manifest(CANDIDATE)
    prior_record=json.loads((ROOT/'unity/evidence/combined_delivery/20261130/normal-installed-package.json').read_text())
    assert previous['entries']==prior_record['entries'],'The existing normal player changed from the combined delivery.'
    if mode=='prepare':
        record(EVIDENCE/'normal-before-package.json',previous)
        record(EVIDENCE/'candidate-package.json',candidate)
        recovery=STATE/'recovery';recovery.mkdir(exist_ok=True)
        archive=recovery/('journey-source-'+source['revision']+'.tar.gz')
        assert not archive.exists(),'Source archive already exists; verify it before replacing anything.'
        with tarfile.open(archive,'w:gz') as tar:
            for row in source['modifiedAndAddedInputs']:tar.add(ROOT/row['path'],arcname=row['path'],recursive=False)
            tar.add(ART/'candidate-source.json',arcname='candidate-source.json')
        with tarfile.open(archive,'r:gz') as tar:
            for row in source['modifiedAndAddedInputs']:
                assert hashlib.sha256(tar.extractfile(row['path']).read()).hexdigest()==row['sha256']
        record(EVIDENCE/'source-recovery.json',dict(path=str(archive),sha256=sha(archive),head=source['head'],inputs=len(source['modifiedAndAddedInputs'])))
        print(json.dumps(dict(prepared=True,candidateFiles=candidate['files'],candidateBytes=candidate['bytes'],sourceRecovery=str(archive))))
    else:
        assert candidate['entries']==json.loads((EVIDENCE/'candidate-package.json').read_text())['entries']
        assert previous['entries']==json.loads((EVIDENCE/'normal-before-package.json').read_text())['entries']
        assert not RECOVERY.exists()
        no_apps();exchange()
        try:
            installed=manifest(NORMAL);assert installed['entries']==candidate['entries']
            assert manifest(CANDIDATE)['entries']==previous['entries']
            CANDIDATE.rename(RECOVERY)
            assert manifest(RECOVERY)['entries']==previous['entries']
        except BaseException:
            if RECOVERY.exists() and not CANDIDATE.exists():RECOVERY.rename(CANDIDATE)
            no_apps();exchange();raise
        record(EVIDENCE/'normal-installed-package.json',installed)
        record(EVIDENCE/'normal-promotion.json',dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            operation='Atomic whole-directory renameat2 exchange; complete byte/mode/link checks before and after',
            installed=str(NORMAL),files=installed['files'],bytes=installed['bytes'],previousPlayer=str(RECOVERY),
            sourceManifestSha256=sha(ART/'candidate-source.json'),installedSmoke='Pending'))
        print(json.dumps(dict(installed=str(NORMAL),files=installed['files'],bytes=installed['bytes'],recovery=str(RECOVERY))))
finally:
    for stream in reversed(locks):stream.close()
