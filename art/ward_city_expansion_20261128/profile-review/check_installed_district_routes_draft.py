"""SOURCE ONLY: installed-path authored-endpoint smoke after qualified promotion.

Three day routes, every exact C.ROUTES endpoint once per zone; no densification,
profile, video, route teleport or replacement of candidate's full qualification.
Main imports the existing harness only when explicitly run by the build owner.
"""
import hashlib
import math
import os
from pathlib import Path
import sys

I = R = S = qa = C = D = None
CASE_ID = 'districts-r3b-installed-district-routes'
ZONES = ('freight', 'works', 'growers')
EXPECTED_COUNTS = {'freight': 44, 'works': 61, 'growers': 62}
EXPECTED_SOURCES = {
    'art/ward_city_expansion_20261128/native-draft/check_ward_districts.py': '03bb2da4e064c138491b202bd06ec8c8b607b1e5b6bedf9a6022f76a9aaa6631',
    'art/ward_city_expansion_20261128/native-draft/route_contract.py': 'b9d949d6b8838a2516a7fd129e3f6db5f578e3dc57370cb50b162fd273a85694',
    'unity/tools/check_residential_greybox.py': 'b2af5cdf5d2493b0b0fd67530f6ef14fb5db2f8a7c25e57c9a70e72b1663d673',
    'unity/tools/interface_qa.py': 'b047a226c66b82a642c79a28a3fd3d96742c811e6267cfe60af8105610b3a85e',
    'unity/tools/showcase_qa.py': '818e0221fd931f7a102a072bba25a027908768eaad0810ba67b8d7974e5d11c5',
    'unity/evidence/gameplay-v2/20260930-reqa2/qa.py': '28a2bd2312d13cf6b43dceac85b921b976cc0eebd18658a64b47a4d52eb10485',
}


def repository_root():
    root = next((p for p in Path(__file__).resolve().parents
                 if (p/'unity/tools/interface_qa.py').is_file()), None)
    if root is None:
        raise RuntimeError('cannot locate repository native harness')
    return root


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_sources(root):
    for name, expected in EXPECTED_SOURCES.items():
        if sha(root/name) != expected:
            raise ValueError('installed smoke helper changed; review before use: '+name)


def body():
    root = repository_root()
    expected_exe = root/'unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64'
    if os.environ.get('ATHEN_EXE') != str(expected_exe) or str(qa.EXE) != str(expected_exe):
        raise ValueError('explicit exact normal installed batch-final ATHEN_EXE required')
    if S.OUT.name != CASE_ID:
        raise ValueError('use distinct installed-route-smoke case ID')
    for key, value in {'DISPLAY': ':5', 'ATHEN_QA_MUTE': '1', 'ATHEN_TEXSTREAM_PROBE': '1',
                       'ATHEN_TEXSTREAM_BUDGET': '3072', 'ATHEN_CHECKPOINT_RECORD': '0'}.items():
        if os.environ.get(key) != value:
            raise ValueError('retain private native wrapper flag '+key+'='+value)
    image = os.environ.get('INSTALLED_ROUTES_FINAL_IMAGE', '0')
    if image not in ('0', '1'):
        raise ValueError('INSTALLED_ROUTES_FINAL_IMAGE must be0 or1')
    check_sources(root)
    routes = {zone: list(C.ROUTES[zone]) for zone in ZONES}
    for zone, route in routes.items():
        if (len(route) != EXPECTED_COUNTS[zone] or route[0] != (43, 0, 0)
                or route[-1] != (43, 0, 0)
                or any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in route)):
            raise ValueError('exact authored installed route contract changed: '+zone)
    progress = dict(completedZones=[], endpointCounts={}, zoneEndPositions={},
                    successfulEndpointCalls=0, lastRealPosition=None)
    S.report['installedRouteProgress'] = progress
    S.report['installedRouteContract'] = dict(
        definitionId='installed-authored-endpoints-day-v1', caseId=CASE_ID,
        expectedBuildId='districts-r3b',
        expectedSceneSha256='bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95',
        expectedExecutable=str(expected_exe), selectedExecutable=str(qa.EXE),
        identityLimit='Expected identity only: owner must prove promoted package byte identity/source before launch.',
        sourceHashes={**EXPECTED_SOURCES, str(Path(__file__).resolve()): sha(Path(__file__).resolve())},
        zones=list(ZONES), routes=routes, endpointCounts=EXPECTED_COUNTS,
        totalEndpointCalls=sum(EXPECTED_COUNTS.values()), densification=False,
        hour=13, clockPaused=True, run=False, positionTolerance=.25,
        finalPositionThreshold=.30, floorTolerance=.16,
        helper='unchanged D.walk_point: real keys, grade at measuredXZ, ground/camera, bounded fine corrections',
        stagingLandmark=C.START_LANDMARK, stagingCount=1,
        stagingLimit='one initial EastGate staging; all later routes start after real previous gate return, no teleport',
        profile=False, video=False, optionalFinalGateImage=image == '1',
        coverageLimit='Authored endpoints once per zone, not dense2m/interior-first-person/input/day-night matrices; candidate7999/source-byte proof remain separate.',
    )
    S.save_report()
    I.launch()
    try:
        R.start()
        launch = qa.read('launch.json')
        args = launch.get('args', [])
        if (not args or args[0] != str(expected_exe) or '--athen-qa-background' not in args
                or '--athen-qa' not in args or args.index('--athen-qa')+1 >= len(args)
                or args[args.index('--athen-qa')+1] != str(S.OUT/'run')):
            raise AssertionError('saved actual installed/private launch differs from smoke contract')
        qa.cmd('resize', width=1920, height=1080)
        D.require(I.third_person(), 'installed route smoke uses third-person follow camera')
        qa.cmd('cameraPitch', pitch=12)
        I.day()
        clock = S.dev().get('clock', {})
        D.require(clock.get('hour') == 13 and clock.get('paused') is True,
                  'installed route smoke clock is paused13', clock)
        I.follow(C.START_LANDMARK)  # The only staging teleport in this body.
        S.report['installedRouteConditions'] = dict(
            launch=launch, settings=qa.read('settings.json'), memory=qa.read('memory.json'),
            clock=clock, initialRealPosition=qa.pos())
        S.save_report()
        for zone in ZONES:
            route = routes[zone]
            for index, target in enumerate(route):
                previous = route[max(0, index-1)]
                snap = D.walk_point('installed_'+zone+'_%03d' % index,
                                    target, previous, target, run=False, tolerance=.25)
                progress['successfulEndpointCalls'] += 1
                progress['lastRealPosition'] = snap['player']['position']
            progress['completedZones'].append(zone)
            progress['endpointCounts'][zone] = len(route)
            progress['zoneEndPositions'][zone] = snap['player']['position']
            S.save_report()
        if image == '1':
            D.require(I.shot('installed-district-routes-gate-return'),
                      'installed authored route gate return captured after all zones')
    finally:
        qa.release_all()


def main():
    global I, R, S, qa, C, D
    root = repository_root()
    check_sources(root)
    sys.path.insert(0, str(root/'art/ward_city_expansion_20261128/native-draft'))
    import route_contract
    import check_ward_districts
    C, D = route_contract, check_ward_districts
    sys.path.insert(0, str(root/'unity/tools'))
    import interface_qa
    import check_residential_greybox
    I, R = interface_qa, check_residential_greybox
    S, qa = I.S, I.qa
    D.I, D.R, D.S, D.qa, D.ok = I, R, S, qa, I.ok
    S.run(body)


if __name__ == '__main__':
    main()
