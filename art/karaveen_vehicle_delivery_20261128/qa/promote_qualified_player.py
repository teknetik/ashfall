"""Local reversible promotion. Run after qualification/integrity audit, with both locks held.

Never deploys, builds, repairs source, deletes recovery, or changes a player save.
Root must run the installed-path native smoke after this byte-verified rename.
"""
import datetime
import hashlib
import json
from pathlib import Path

from verify_delivery_inputs import ROOT, STATE, tree_manifest


EVIDENCE = ROOT / 'unity/evidence/vehicle_delivery/20261128'
CANDIDATE = ROOT / 'unity/AthenHill/Builds/LinuxDevelopment'
NORMAL = ROOT / 'unity/AthenHill/Builds/batch-final-20261127'
RECOVERY = STATE / 'installed-before-yard-mule-r12'
STAGES = (
    'mule-service-r2', 'mule-native-media-day-r2',
    'mule-inherited-karaveen-r1', 'mule-inherited-city-range-r1',
    'mule-profile-baseline-day-r1', 'mule-profile-candidate-day-r1',
    'mule-profile-baseline-night-r1', 'mule-profile-candidate-night-r1',
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def no_engine():
    found = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            exe = (proc / 'exe').resolve(strict=True).name
            if exe in ('Unity', 'blender', 'AthenHill.x86_64'):
                found.append(dict(pid=int(proc.name), executable=exe))
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
    assert not found, 'Live engine prevents promotion: ' + str(found)


def main():
    no_engine()
    assert not RECOVERY.exists(), 'Recovery path already exists; never overwrite it'
    assert NORMAL.is_dir() and CANDIDATE.is_dir()
    assert NORMAL.stat().st_dev == RECOVERY.parent.stat().st_dev == CANDIDATE.stat().st_dev
    integrity = json.loads((EVIDENCE / 'integrity-before-promotion.json').read_text())
    assert integrity['passed'] is True, 'Pre-promotion integrity audit failed'
    arrival_review = json.loads((EVIDENCE / 'night-arrival-review.json').read_text())
    assert arrival_review['acceptedForBoundedDelivery'] is True, 'Night arrival pacing review remains unresolved'
    for stage in STAGES:
        report = json.loads((STATE / 'native' / stage / 'report.json').read_text())
        assert report.get('passed') is True, 'Unqualified stage: ' + stage
    freeze = json.loads((EVIDENCE / 'source-r12-freeze.json').read_text())
    for item in freeze['files']:
        assert digest(ROOT / item['path']) == item['sha256'], 'Frozen input changed: ' + item['path']
    runtime = CANDIDATE / 'AthenHill_Data/Managed/AthenHill.Runtime.dll'
    runtime_hash = digest(runtime)
    for period in ('day', 'night'):
        contract = json.loads((STATE / f'native/mule-profile-candidate-{period}-r1/profile-contract.json').read_text())
        assert contract['runtimeSha256'] == runtime_hash, 'Profiled candidate runtime changed'
    identity = dict(
        label='yard-mule-r12', createdUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        runtimeSHA256=runtime_hash, sceneSHA256=freeze['files'][0]['sha256'],
        sourceFreezeSHA256=digest(EVIDENCE / 'source-r12-freeze.json'),
        qualificationStages=list(STAGES), installedNativeSmoke='required after promotion',
        previous='districts-r3b', recovery=str(RECOVERY), localOnly=True,
    )
    (CANDIDATE / 'BUILD-IDENTITY.json').write_text(json.dumps(identity, indent=2) + '\n')
    before = tree_manifest(CANDIDATE)
    assert not before['errors'], before['errors']
    (EVIDENCE / 'candidate-package-manifest.json').write_text(json.dumps(before, indent=2) + '\n')
    no_engine()
    NORMAL.rename(RECOVERY)
    try:
        CANDIDATE.rename(NORMAL)
    except BaseException:
        RECOVERY.rename(NORMAL)
        raise
    after = tree_manifest(NORMAL)
    matched = not after['errors'] and before['entries'] == after['entries']
    record = dict(passed=matched, promotedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  installed=str(NORMAL), recovery=str(RECOVERY), files=after['files'], bytes=after['bytes'],
                  runtimeSHA256=runtime_hash, byteComparison='all files, modes and symlink targets before/after rename',
                  installedNativeSmoke='pending', errors=after['errors'], identity=identity)
    (EVIDENCE / 'promotion.json').write_text(json.dumps(record, indent=2) + '\n')
    (EVIDENCE / 'installed-package-manifest.json').write_text(json.dumps(after, indent=2) + '\n')
    assert matched, 'Promoted package failed comparison; recovery retained'
    print(json.dumps(record))


if __name__ == '__main__':
    main()
