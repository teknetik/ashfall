"""Collect positive installed functional certificates without erasing failed attempts."""
from pathlib import Path
import datetime
import hashlib
import json
import sys

ROOT=Path('/home/teknetik/code/ao2');review=ROOT/'unity/evidence/combined_delivery/20261130'
cases=json.loads(Path(sys.argv[1]).read_text())
assert set(cases)=={'residents','installed','hauler','pipShop','pipTransport','workshopCraft','workshopManual'}
records={};identity=json.loads((review/'candidate-identity.json').read_text())
for name,relative in cases.items():
    out=review/relative;report=json.loads((out/'report.json').read_text())
    q=json.loads((out/'qualification-exit.json').read_text())
    assert q['logs']>0 and q['runtimeIssues']==0,name
    if name=='pipTransport':
        # Retain the failed whole attempt as failed. Its completed field/transport
        # stages link to the distinct genuine-parking shop continuation below.
        assert report.get('passed') is False and q['exitCode']==1
        assert len(report['checks'])==93 and sum(c['passed'] for c in report['checks'])==92
        assert 'Real-input approach stalled' in report['error'] and 'approach_slot' in report['error']
        assert sum(c['passed'] and c['check']=='vehicle stopped at route target' for c in report['checks'])==16
        assert [c for c in report['checks'] if c['check']=='safe exit stands on ground'][-1]['passed']
        road=json.loads((out/'pip-road.json').read_text())
        assert road and {r['direction'] for r in road}=={'forward','reverse'}
        assert all(r['wheels']==4 and not r['overlaps'] and r['clearance']>=.12 for r in road)
        assert all(r['mass']==(22 if r['direction']=='reverse' else 0) for r in road)
    else:
        assert report.get('passed') is True and not report.get('error') and not report.get('couldNot'),name
        assert report['checks'] and all(row['passed'] for row in report['checks']),name
        assert q['exitCode']==0,name
    release=json.loads((out/'release-observation.json').read_text());assert release['noHeavyApps'] and release['bothLocksAcquiredTogether'] and release['watchdogActive'],name
    observed=json.loads((out/'observed-candidate.json').read_text())
    assert observed['binaryFiles']==identity['fingerprints'],name
    if name!='residents':
        grant=json.loads((out/'resource-grant.json').read_text())
        assert grant['exe']==str(ROOT/'unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64'),name
    records[name]=dict(output=relative,checks=len(report['checks']),passedChecks=sum(c['passed'] for c in report['checks']),wholeCasePassed=report['passed'],qualification=q,reportSha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest())
shop=json.loads((review/cases['pipShop']/'report.json').read_text())
save_sha=shop['continuation']['saveSha256']
history=review/cases['pipTransport']/'earned-save-history'
assert any(hashlib.sha256(p.read_bytes()).hexdigest()==save_sha for p in history.glob('*/ward-save.json'))
tests=json.loads((review/'editmode-result.json').read_text());assert tests['passed'] and tests['editorExit']==0
promotion=json.loads((review/'normal-promotion.json').read_text());assert promotion['passed']
visual=json.loads((review/'appearance-visual-review.json').read_text());assert visual['passed'] and visual['appearances']==10
record=dict(complete=True,scope='Functional qualification of the combined normal Linux player, with reviewed cleanup to follow',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sourceBuildCommit=identity['sourceCommit'],sceneSha256=identity['sceneSha256'],normalExecutable=str(ROOT/'unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64'),editmode=tests['results'],build=identity['buildReport'],cases=records,appearanceReview='appearance-visual-review.json',npcPreservation='npc-preservation.json',package='normal-installed-package.json',limitations=['Native cases use private Mesa640x360/internal50/mip2/AA1; default-quality GPU performance was not requalified.','Pip stages are covered across linked real-Continue runs through an unmodified earned parking save. The original 92/93 foot-approach failure remains failed; no uninterrupted whole rescue pass is claimed.','Hauler regression covers the surveyed8m departure and return; the historical independent52m directions do not certify a continuous roundtrip.','The historical finite-loader empty-return observation remains separate and incomplete.','All earlier source, harness and private gameplay failures remain retained.'],cleanup='REVIEWED_PENDING')
cleanup_path=review/'cleanup-result.json'
if cleanup_path.exists():
    cleanup=json.loads(cleanup_path.read_text());assert cleanup['passed']
    record['scope']='Functional qualification of the combined normal Linux player and verified redundant-file cleanup'
    record['cleanup']=dict(record='cleanup-result.json',physicalBytesRecovered=cleanup['freeAfter']-cleanup['freeBefore'],apparentBytesRetired=cleanup['apparentBytesRetired'])
(review/'FINAL-ACCEPTANCE.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(records,indent=2))
