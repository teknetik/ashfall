"""SOURCE DRAFT: owner-run sparse Freight day/night diagnostic follow-up.

No harness import or launch at module import. FREIGHT_SPARSE_HOUR must explicitly
select 13 or 20.5; run each hour as a separate, newly named native case. This is
a different workload from the frozen dense profile, whose evidence is retained.
Native ownership and any launch decision remain with the scene/build owner.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

I = R = S = qa = C = D = None
EXPECTED_HELPERS = {
    'check_ward_districts.py': '03bb2da4e064c138491b202bd06ec8c8b607b1e5b6bedf9a6022f76a9aaa6631',
    'route_contract.py': 'b9d949d6b8838a2516a7fd129e3f6db5f578e3dc57370cb50b162fd273a85694',
}


def repository_root():
    root = next((p for p in Path(__file__).resolve().parents
                 if (p/'unity/tools/interface_qa.py').is_file()), None)
    if root is None:
        raise RuntimeError('cannot locate repository native harness')
    return root


def source_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sparse_route(name, route):
    # Retain every authored endpoint and bend, including the initial gate point.
    # Do not call C.checkpoints or D.walk_route: those would densify the route.
    for index, target in enumerate(route):
        previous = route[max(0, index-1)]
        D.walk_point(name+'_%03d' % index, target, previous, target,
                     run=False, tolerance=.25)


def body():
    raw_hour = os.environ.get('FREIGHT_SPARSE_HOUR')
    if raw_hour not in ('13', '20.5'):
        raise ValueError('explicit FREIGHT_SPARSE_HOUR=13 or20.5 required')
    if (os.environ.get('ATHEN_TEXSTREAM_PROBE') != '1'
            or os.environ.get('ATHEN_TEXSTREAM_BUDGET') != '3072'):
        raise ValueError('use the unchanged private probe=1/budget=3072 wrapper conditions')
    hour = float(raw_hour)
    root = repository_root()
    draft = root/'art/ward_city_expansion_20261128/native-draft'
    if any(source_sha(draft/name) != expected for name, expected in EXPECTED_HELPERS.items()):
        raise ValueError('frozen movement helper/route changed; review this new workload before launch')
    route = list(C.ROUTES['freight'])
    if route[0] != route[-1] or any(p[1] != 0 for p in route):
        raise ValueError('expected the complete flat Freight gate-return route')
    tag = '13' if hour == 13 else '20p5'
    stem = 'freight-sparse-'+tag
    sources = [Path(__file__).resolve(), draft/'check_ward_districts.py',
               draft/'route_contract.py', root/'unity/tools/check_residential_greybox.py',
               root/'unity/tools/interface_qa.py', root/'unity/tools/showcase_qa.py',
               root/'unity/evidence/gameplay-v2/20260930-reqa2/qa.py']
    contract = dict(
        definitionId='freight-authored-endpoints-walk-v1', zone='freight', hour=hour,
        expectedBuildId='districts-r3b',
        expectedSceneSha256='bc06c6a2f88b5d0ace9270f58b2aa7fb10094d15fe815b2f7e42464d0e84dd95',
        identityLimit='Build/scene here are expected declarations; verify actual launch/package externally.',
        sourceHashes={str(p): source_sha(p) for p in sources}, route=route,
        checkpointCountPerPass=len(route), densification=False, run=False,
        tolerance=.25, finalPositionThreshold=.30, floorTolerance=.16,
        warmPasses=1, samplePasses=1, camera='follow', cameraPitch=12,
        startup='unchanged R.start/full source textures/private probe budget; scans stopped before warmup',
        stagingLandmark=C.START_LANDMARK, stagingCount=1,
        sampling='D.walk_point at each authored endpoint: same .22s settle, bounded fine corrections, snapshots and three assertion/report writes',
        capturesDuringSample=False, videoDuringSample=False,
        periodicTextureScansDuringSample=False,
        frameFile=stem+'-frames.json', summaryFile=stem+'-profile.json',
        textureProbeEnvironment={k: os.environ.get(k) for k in (
            'ATHEN_TEXSTREAM_PROBE', 'ATHEN_TEXSTREAM_BUDGET',
            'ATHEN_TEXSTREAM_REDUCTION', 'ATHEN_TEXSTREAM_OFF')},
        limit='Sparse diagnostic follow-up, with remaining endpoint control overhead; not instrumentation-free continuous pacing, matched A/B, or replacement of dense results.',
    )
    S.report['sparseFreightContract'] = contract
    S.save_report()
    I.launch()
    try:
        R.start()
        D.require(qa.read('set-active.json').get('changed') == 1,
                  'startup texture diagnostic scans stopped before sparse warmup')
        qa.cmd('resize', width=1920, height=1080)
        I.third_person()
        qa.cmd('cameraPitch', pitch=12)
        I.at(hour)
        I.follow(C.START_LANDMARK)  # Sole staging teleport, before either route.
        S.report['sparseFreightConditions'] = dict(
            settings=qa.read('settings.json'), memory=qa.read('memory.json'))
        S.save_report()
        sparse_route(stem+'_warm', route)
        completed = False
        qa.cmd('profileStart')
        try:
            sparse_route(stem+'_sample', route)
            completed = True
        finally:
            # Stop before reading/writing summaries or any failure capture.
            # Retain partial raw frames if a sampled route assertion fails.
            qa.cmd('profileStop')
            frames = qa.read('profile.json')
            (S.OUT/contract['frameFile']).write_text(json.dumps(frames))
            summary = (qa.summarize_profile(frames) if frames else
                       dict(frames=0, summaryUnavailable='no frame samples'))
            (S.OUT/contract['summaryFile']).write_text(json.dumps(summary, indent=2))
            S.report['sparseFreightProfile'] = dict(
                sampleCompleted=completed, summary=summary,
                frameFile=contract['frameFile'], summaryFile=contract['summaryFile'])
            S.save_report()
        D.require(bool(frames), 'sparse Freight frame samples recorded', summary)
        final = S.dev()  # Clock/config observation after profiling has stopped.
        S.report['sparseFreightFinalClock'] = final.get('clock', {})
        D.require(final.get('clock', {}).get('hour') == hour
                  and final.get('clock', {}).get('paused') is True,
                  'sparse Freight sample hour remains paused', final.get('clock'))
    finally:
        qa.release_all()


def main():
    global I, R, S, qa, C, D
    root = repository_root()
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
