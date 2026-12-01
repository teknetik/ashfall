"""Proper scripts-only build on verified R14 data, then a fresh full suite."""
from pathlib import Path

driver=Path(__file__).with_name('final_hud_driver.py')
code=driver.read_text()
prefix=code[:code.index("while not (EVIDENCE/'final-native-r14.json').exists():")]
body="""
assert json.loads((EVIDENCE/'r14-checkpoint.json').read_text())['passed']
source=json.loads((ART/'candidate-source.json').read_text())
assert source['revision']=='r16-shared-hud-code'
paths=[row['path'] for row in source['modifiedAndAddedInputs']]
verify_inputs(source)
old=json.loads((ART/'candidate-source-r14-shared.json').read_text())
new_by_path={r['path']:r for r in source['modifiedAndAddedInputs']}
for row in old['modifiedAndAddedInputs']:
    if not row['path'].endswith('.cs'):assert new_by_path[row['path']]==row,row['path']
assert json.loads((EVIDENCE/'r16-scripts-only-preconditions.json').read_text())['passed']
os.environ['ATHEN_JOURNEY_SCRIPTS_ONLY']='1'
build=unity('build');os.environ.pop('ATHEN_JOURNEY_SCRIPTS_ONLY');verify_inputs(source)
shutil.copy2(ROOT/'unity/AthenHill/Captures/linux-build.json',EVIDENCE/'linux-build-r16-result.json')
result=json.loads((EVIDENCE/'linux-build-r16-result.json').read_text())
assert result['scriptsOnly'] and result['result']=='Succeeded' and result['errors']==0
identity=dict(revision=source['revision'],sourceManifestSha256=sha(ART/'candidate-source.json'),buildJob=build.name,
    files=[dict(path=p,bytes=(CANDIDATE/p).stat().st_size,sha256=sha(CANDIDATE/p)) for p in
        ['AthenHill.x86_64','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/globalgamemanagers']],
    sourceInputsReverified=len(paths),helperSha256=sha(CANDIDATE/'AthenHill_Data/StreamingAssets/PipCompanion/pip_companion_bridge.py'),
    buildMode='Unity BuildOptions.Development | BuildOptions.BuildScriptsOnly on complete verified R14')
(ART/'candidate-r16-identity.json').write_text(json.dumps(identity,indent=2)+'\\n')
permitted=['System.Void AthenHill.OcularHud::.cctor()','System.Void AthenHill.OcularHud::KeepClear()',
           'System.Void AthenHill.PipRadialMenu::Bind()']
delta=subprocess.run(['/usr/bin/dotnet',str(STATE/'runtime-method-delta/NormalizedRuntimeDelta.dll'),
    str(CHECKPOINT/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),str(CANDIDATE/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),*permitted],capture_output=True,text=True)
(EVIDENCE/'runtime-method-delta-r14-r16.json').write_text(delta.stdout)
print(delta.stdout,flush=True);delta.check_returncode()
comparison=json.loads(delta.stdout)
assert comparison['addedFields']==['UnityEngine.UIElements.VisualElement AthenHill.OcularHud::pipStatus']
record('hud-r16-progress.json',dict(phase='proper_build_and_method_review_passed',build=build.name,identity=identity))
tests=unity('tests');test=ET.parse(tests/'tests.xml').getroot()
assert test.attrib['result']=='Passed' and test.attrib['passed']==test.attrib['total'] and int(test.attrib['total'])>=1174
assert test.attrib['failed']==test.attrib['skipped']=='0'
verify_inputs(source)
record('final-r16-driver.json',dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tests=tests.name,
    testCount=int(test.attrib['total']),build=build.name,identity='art/berms_journey_20261130/candidate-r16-identity.json'))
"""
exec(compile(prefix+body,str(driver),'exec'),{'__file__':str(driver)})
