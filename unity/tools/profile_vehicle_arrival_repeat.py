"""Focused arrival repeat A/B, using the unchanged matched-profile implementation.

Root runs one capped native process per baseline/candidate and hour13/20.5.
Each process keeps the same arrival view, records warm5/sample8 twice with an
unprofiled5-second pause before the second5-second warm. No captures, encoding,
runtime mutations or altered quality/streaming budgets. Full samples are kept;
repeats never supersede or erase the original candidate-night hitch cluster.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import interface_qa as I
import profile_vehicle_increment as P


CAMERA = 'cam_kav_arrival'
WARM_SECONDS = 5
SAMPLE_SECONDS = 8
PAUSE_SECONDS = 5
REPEATS = 2
P.I, P.S, P.qa = I, I.S, I.qa
S, qa = I.S, I.qa


def require(value, label, detail=None):
    if not S.ok(bool(value), label, detail):
        raise AssertionError(label)


def host_state(label):
    """Small observations outside sampling; these do not identify engine stalls."""
    result = dict(label=label, utc=datetime.now(timezone.utc).isoformat(), monotonic=time.monotonic())
    for name, path in (('meminfo', '/proc/meminfo'), ('cpuPressure', '/proc/pressure/cpu'),
                       ('memoryPressure', '/proc/pressure/memory'), ('ioPressure', '/proc/pressure/io')):
        try:
            result[name] = Path(path).read_text()
        except OSError as error:
            result[name] = dict(unavailable=str(error))
    return result


def body():
    hour = float(os.environ.get('MULE_PROFILE_HOUR', '13'))
    role = os.environ.get('MULE_PROFILE_LABEL')
    require(hour in (13.0, 20.5), 'one supported hour per repeat process', hour)
    require(role in ('baseline', 'candidate'), 'explicit baseline/candidate role', role)
    require(os.environ.get('ATHEN_TEXSTREAM_PROBE') == '1' and os.environ.get('ATHEN_TEXSTREAM_BUDGET') == '3072',
            'same explicit private3072MB streaming environment')
    require(os.environ.get('ATHEN_TEXSTREAM_OFF') != '1', 'streaming-off override is absent')
    require(os.environ.get('MULE_CAPTURE', '0') == '0' and os.environ.get('MULE_VIDEO', '0') == '0',
            'repeat profiling is explicitly capture/encoding free')
    P.ROWS.clear()
    I.launch()
    qa.wait_menu(); qa.release_all(); qa.activate('continue-game')
    qa.wait(lambda: qa.state() == 'Play', 60, what='Play after Continue')
    qa.release_all(); time.sleep(1)
    S.full_condition(); I.at(hour); qa.cmd('resize', width=1920, height=1080)
    qa.wait(lambda: S.snap().get('width') == 1920 and S.snap().get('height') == 1080, 5, what='1920x1080 native render')
    P.applied_streaming()
    qa.cmd('settingsSnapshot'); settings = qa.read('settings.json')
    require(settings['textureLimit'] == 0, 'source mipmapLimit0 retained', settings['textureLimit'])
    P.save_json('settings-start.json', settings)
    P.save_json('environment.json', qa.read('environment.json'))
    exe = Path(qa.EXE)
    runtime = exe.parent / (exe.stem + '_Data') / 'Managed/AthenHill.Runtime.dll'
    require(runtime.is_file(), 'recorded candidate/baseline runtime assembly exists', str(runtime))
    contract = dict(probe='bounded repeated arrival; full samples retained', hour=hour, label=role,
                    executable=str(exe), runtimeSha256=hashlib.sha256(runtime.read_bytes()).hexdigest(),
                    helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    sharedMeasurementHelperSha256=hashlib.sha256(Path(P.__file__).read_bytes()).hexdigest(),
                    cameras=[CAMERA], repeats=REPEATS, warmSeconds=WARM_SECONDS, sampleSeconds=SAMPLE_SECONDS,
                    pauseSeconds=PAUSE_SECONDS, secondWarmAfterPause=True, cameraReenteredBetweenSamples=False,
                    initialStaging='existing karaveen_spine landmark then existing cam_kav_arrival only',
                    resolution=[1920, 1080], mipmapLimit=0, privateStreamingBudgetMB=3072,
                    periodicTextureScans=False, captures=False, encoding=False, gpuTimingClaims=False,
                    fullResolutionResidencyEveryFrameCertified=False,
                    preservesOriginalEvidence='original four-process profiles remain required and unchanged',
                    environment={key: os.environ.get(key) for key in ('ATHEN_TEXSTREAM_PROBE', 'ATHEN_TEXSTREAM_BUDGET',
                                                                     'ATHEN_TEXSTREAM_REDUCTION', 'ATHEN_TEXSTREAM_OFF',
                                                                     'ATHEN_MATERIAL_TUNE')})
    S.report['arrivalRepeatContract'] = contract
    P.save_json('profile-contract.json', contract)
    stages = [host_state('before-arrival-view')]
    qa.goto('karaveen_spine'); qa.view(CAMERA)
    for repeat in range(1, REPEATS + 1):
        if repeat > 1:
            time.sleep(PAUSE_SECONDS)
        stages.append(host_state('repeat%d-before-warm' % repeat))
        P.save_json('arrival-repeat-stage-observations.json', stages)
        time.sleep(WARM_SECONDS)
        # P.measure supplies the same snapshot/profileStart/sample/profileStop,
        # raw frame distribution, complete hitch retention and validity checks.
        P.measure(CAMERA + '-repeat%d' % repeat, lambda: time.sleep(SAMPLE_SECONDS))
        stages.append(host_state('repeat%d-after-sample' % repeat))
        P.save_json('arrival-repeat-stage-observations.json', stages)
    qa.cmd('settingsSnapshot'); end = qa.read('settings.json')
    P.save_json('settings-end.json', end)
    require(end['video'] == settings['video'] and end['textureLimit'] == 0,
            'same graphics settings throughout repeated samples')
    require(len(P.ROWS) == REPEATS, 'two full repeated arrival samples retained', [row['label'] for row in P.ROWS])


def main():
    try:
        body()
    except Exception as error:
        S.report['error'] = traceback.format_exc()
        S.ok(False, 'focused arrival repeat completed', str(error))
    finally:
        try:
            qa.release_all()
        except Exception:
            pass
    # Deliberately avoid S.run's generic error screenshot, matching the original
    # profile helper's capture-free error/cleanup path.
    return S.finish()


if __name__ == '__main__':
    sys.exit(main())
