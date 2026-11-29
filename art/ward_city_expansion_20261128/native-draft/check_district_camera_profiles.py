"""Owner-run fixed-camera frame samples, separate from capture and moving checks.

Keep beside check_ward_districts.py and route_contract.py. Use the owner's
private native wrapper with DISTRICTS_ZONE=freight|works|growers|all.
Every selected camera is sampled at 13:00 and 20:30 after a real route approach.
No images, video or diagnostic requests occur inside the seven-second window.
Importing this module does not import the harness or launch anything.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import route_contract as C
import check_ward_districts as D

I = R = S = qa = None


def body():
    selection = os.environ.get('DISTRICTS_ZONE', 'all')
    if selection != 'all' and selection not in C.ROUTES:
        raise ValueError('unknown DISTRICTS_ZONE: '+selection)
    zones = list(C.ROUTES) if selection == 'all' else [selection]
    here = Path(__file__).resolve().parent
    S.report['fixedCameraContract'] = dict(
        zones=zones, hours=[13.0, 20.5], settleSeconds=3, sampleSeconds=7,
        sources={name: hashlib.sha256((here/name).read_bytes()).hexdigest()
                 for name in ('check_district_camera_profiles.py', 'check_ward_districts.py', 'route_contract.py')},
        textureProbeEnvironment={key: os.environ.get(key) for key in (
            'ATHEN_TEXSTREAM_PROBE', 'ATHEN_TEXSTREAM_BUDGET',
            'ATHEN_TEXSTREAM_REDUCTION', 'ATHEN_TEXSTREAM_OFF')},
        note='Fixed new-district views; compare only equivalent candidate/settings. Legacy-camera A/B and moving profiles remain separate.',
    )
    S.save_report()
    I.launch()
    try:
        # Captures settings/memory conditions and stops probe scans when enabled.
        # Do not change the shipping defaults or introduce a new private budget.
        R.start()
        qa.cmd('resize', width=1920, height=1080)
        I.third_person()
        qa.cmd('cameraPitch', pitch=12)
        S.report['fixedCameraConditions'] = dict(settings=qa.read('settings.json'), memory=qa.read('memory.json'))
        S.save_report()
        rows = []
        for hour in (13.0, 20.5):
            I.at(hour)
            for zone in zones:
                I.follow(C.START_LANDMARK)
                route = C.ROUTES[zone]
                approach = route[:route.index(C.CHECK_SPOTS[zone])+1]
                D.walk_route(zone+'_fixed_approach_'+I.hour_tag(hour), approach)
                try:
                    for camera in C.CAMERAS[zone]:
                        qa.view(camera)
                        time.sleep(3)
                        qa.cmd('profileStart')
                        try:
                            time.sleep(7)
                        finally:
                            qa.cmd('profileStop')
                        # Read and write diagnostics only after recording stops.
                        frames = qa.read('profile.json')
                        summary = qa.summarize_profile(frames)
                        tag = camera+'-'+I.hour_tag(hour)
                        (S.OUT/(tag+'-frames.json')).write_text(json.dumps(frames))
                        (S.OUT/(tag+'-profile.json')).write_text(json.dumps(summary, indent=2))
                        rows.append(dict(zone=zone, camera=camera, hour=hour, summary=summary,
                                         frameFile=tag+'-frames.json', summaryFile=tag+'-profile.json'))
                        S.report['fixedCameraProfiles'] = rows
                        D.require(bool(frames), tag+' fixed-camera frames recorded', summary)
                        (S.OUT/'fixed-camera-profiles.json').write_text(json.dumps(rows, indent=2))
                finally:
                    I.follow()  # Do not leave the last fixed review view selected.
        D.require(len(rows) == 2*sum(len(C.CAMERAS[z]) for z in zones), 'all selected day/night camera samples recorded')
    finally:
        qa.release_all()


def main():
    global I, R, S, qa
    sys.path.insert(0, str(D.repository_root()/'unity/tools'))
    import interface_qa
    import check_residential_greybox
    I, R = interface_qa, check_residential_greybox
    S, qa = I.S, I.qa
    D.I, D.R, D.S, D.qa, D.ok = I, R, S, qa, I.ok
    S.run(body)


if __name__ == '__main__':
    main()
