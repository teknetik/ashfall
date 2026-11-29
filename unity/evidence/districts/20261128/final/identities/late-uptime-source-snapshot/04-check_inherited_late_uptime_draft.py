"""SOURCE ONLY: alternative to unlaunched short-c, not an extra repeat.

Delegate unchanged R.profile after a single 440 s real idle inserted by a
temporary R.start wrapper. Buffer profile command host envelopes in memory;
never write those records during a timed window. Native launch requires the
scene/build owner's separate decision, source/driver freeze and package checks.
Importing this module imports no native harness and starts nothing.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time

I = R = S = qa = None
IDLE_SECONDS = 440.0
EXPECTED_SOURCES = {
    'unity/tools/check_residential_greybox.py': 'b2af5cdf5d2493b0b0fd67530f6ef14fb5db2f8a7c25e57c9a70e72b1663d673',
    'unity/tools/interface_qa.py': 'b047a226c66b82a642c79a28a3fd3d96742c811e6267cfe60af8105610b3a85e',
    'unity/tools/showcase_qa.py': '818e0221fd931f7a102a072bba25a027908768eaad0810ba67b8d7974e5d11c5',
    'unity/evidence/gameplay-v2/20260930-reqa2/qa.py': '28a2bd2312d13cf6b43dceac85b921b976cc0eebd18658a64b47a4d52eb10485',
}
CASE_IDS = {
    'baseline': 'oasis-r5-inherited-uptime-a',
    'candidate': 'districts-r3b-inherited-uptime-a',
}
EXPECTED_EXE = {
    'baseline': '/home/teknetik/.local/state/ward-programme/karaveen-20261128/baseline-oasis-r5/AthenHill.x86_64',
    'candidate': '/home/teknetik/code/ao2/unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64',
}
TIMING = {'delay': None, 'profileCommands': [], 'profileMayBeActive': False,
          'cleanupCommands': [], 'cleanupErrors': [], 'hooksRestored': False,
          'keysReleaseAttempted': False, 'profileCompleted': False, 'flushed': False}


def repository_root():
    root = next((p for p in Path(__file__).resolve().parents
                 if (p/'unity/tools/interface_qa.py').is_file()), None)
    if root is None:
        raise RuntimeError('cannot locate native harness repository')
    return root


def source_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_sources(root):
    for name, expected in EXPECTED_SOURCES.items():
        if source_sha(root/name) != expected:
            raise ValueError('original inherited source changed: '+name)


def host_stamp():
    # These adjacent host observations are envelopes, not an engine clock sync.
    return dict(utc=datetime.now(timezone.utc).isoformat(),
                monotonicNs=time.monotonic_ns())


def flush_timing():
    if TIMING['flushed']:
        return
    record = dict(
        definitionId='inherited-late-uptime-440s-v1', delay=TIMING['delay'],
        profileCommands=TIMING['profileCommands'],
        profileCompleted=TIMING['profileCompleted'],
        profileMayBeActiveBeforeShutdown=TIMING['profileMayBeActive'],
        cleanupCommands=TIMING['cleanupCommands'], cleanupErrors=TIMING['cleanupErrors'],
        hooksRestored=TIMING['hooksRestored'], keysReleaseAttempted=TIMING['keysReleaseAttempted'],
        envelopeLimit='Host before/after original qa.cmd includes command processing, polling and its post-ack settle; not exact engine profile boundaries or cause evidence.',
    )
    # Called only after R.profile has stopped all windows, or after the shared
    # harness confirms the native process has ended on a failure path.
    (S.OUT/'late-uptime-host-envelopes.json').write_text(json.dumps(record, indent=2))
    S.report['lateUptimeHostEnvelopes'] = record
    S.save_report()
    TIMING['flushed'] = True


def body():
    role = os.environ.get('INHERITED_LATE_ROLE')
    if role not in CASE_IDS:
        raise ValueError('explicit INHERITED_LATE_ROLE=baseline or candidate required')
    if S.OUT.name != CASE_IDS[role]:
        raise ValueError('use the distinct declared late-uptime case directory')
    if Path(qa.EXE).resolve() != Path(EXPECTED_EXE[role]).resolve():
        raise ValueError('actual selected executable does not match declared role')
    if (os.environ.get('RESIDENTIAL_PHASE') != 'profile'
            or os.environ.get('RESIDENTIAL_PROFILE_WALK') != '1'
            or os.environ.get('RESIDENTIAL_PROFILE_EXTENDED') not in (None, '', '0')
            or os.environ.get('ATHEN_TEXSTREAM_PROBE') != '1'
            or os.environ.get('ATHEN_TEXSTREAM_BUDGET') != '3072'):
        raise ValueError('retain original six-camera-plus-city-walk/private3072 probe conditions')
    root = repository_root()
    check_sources(root)
    S.report['lateUptimeContract'] = dict(
        definitionId='inherited-late-uptime-440s-v1', role=role,
        caseId=CASE_IDS[role], expectedExecutable=EXPECTED_EXE[role],
        idleRequestedSeconds=IDLE_SECONDS,
        placement='after unchanged R.start and I.day(paused13), before unchanged R.profile camera/warm/sample sequence',
        originalSourceHashes=EXPECTED_SOURCES,
        wrapperSourceSha256=source_sha(Path(__file__).resolve()),
        delegate='unchanged check_residential_greybox.profile',
        expectedProfileCommandSequence=['profileStart', 'profileStop']*7,
        expectedSampleCount=7, profileCommandEnvelopes='memory only until all recording windows stop',
        captures='Original R.profile camera PNGs remain after each stopped camera window; none added inside samples.',
        limit='New idle/envelope workload; no alias to original70 or short-c, no exact600s event/cause certificate. External launch/package/caps/health/source eligibility remains required.',
    )
    S.save_report()
    original_start, original_cmd = R.start, qa.cmd

    def delayed_start(*args, **kwargs):
        result = original_start(*args, **kwargs)
        # Exactly the requested pre-idle paused daylight setting. R.profile's
        # original I.day remains unchanged when it resumes after this returns.
        I.day()
        qa.release_all()
        clock_before = S.dev().get('clock', {})
        if clock_before.get('hour') != 13 or clock_before.get('paused') is not True:
            raise AssertionError('late idle must begin at paused daylight13')
        delay = dict(requestedSeconds=IDLE_SECONDS, before=host_stamp(), clockBefore=clock_before,
                     clockObservation='fresh S.dev before/after idle, outside all timed windows')
        TIMING['delay'] = delay
        deadline = delay['before']['monotonicNs'] + int(IDLE_SECONDS*1_000_000_000)
        try:
            while True:
                remaining = (deadline-time.monotonic_ns())/1_000_000_000
                if remaining <= 0:
                    break
                time.sleep(min(1.0, remaining))
        finally:
            delay['after'] = host_stamp()
            delay['actualHostSeconds'] = (delay['after']['monotonicNs']
                                         - delay['before']['monotonicNs'])/1_000_000_000
            delay['completed'] = delay['after']['monotonicNs'] >= deadline
        delay['clockAfter'] = S.dev().get('clock', {})
        if delay['clockAfter'].get('hour') != 13 or delay['clockAfter'].get('paused') is not True:
            raise AssertionError('late idle must end at paused daylight13')
        return result

    def observed_cmd(action, *args, **kwargs):
        if action not in ('profileStart', 'profileStop'):
            return original_cmd(action, *args, **kwargs)
        event = dict(index=len(TIMING['profileCommands']), action=action,
                     before=host_stamp(), success=False)
        # Append before dispatch so interrupted commands remain represented.
        TIMING['profileCommands'].append(event)
        if action == 'profileStart':
            TIMING['profileMayBeActive'] = True
        try:
            value = original_cmd(action, *args, **kwargs)
            event['success'] = True
            if action == 'profileStop':
                TIMING['profileMayBeActive'] = False
            return value
        except BaseException as error:
            event['errorType'] = type(error).__name__
            raise
        finally:
            event['after'] = host_stamp()

    R.start, qa.cmd = delayed_start, observed_cmd
    primary_error = None
    try:
        R.profile()
        expected = ['profileStart', 'profileStop']*7
        actual = [e['action'] for e in TIMING['profileCommands']]
        if actual != expected or not all(e['success'] for e in TIMING['profileCommands']):
            raise AssertionError('late-uptime command inventory differs from seven original windows')
        if not TIMING['delay'] or not TIMING['delay'].get('completed'):
            raise AssertionError('late-uptime idle did not complete')
        TIMING['profileCompleted'] = True
    except BaseException as error:
        primary_error = error
        raise
    finally:
        try:
            TIMING['keysReleaseAttempted'] = True
            try:
                qa.release_all()
            except Exception as error:
                TIMING['cleanupErrors'].append(dict(action='release_all', errorType=type(error).__name__))
            if TIMING['profileMayBeActive']:
                event = dict(action='profileStop', reason='error cleanup',
                             before=host_stamp(), success=False)
                TIMING['cleanupCommands'].append(event)
                try:
                    original_cmd('profileStop')
                    event['success'] = True
                    TIMING['profileMayBeActive'] = False
                except Exception as error:
                    event['errorType'] = type(error).__name__
                    TIMING['cleanupErrors'].append(dict(action='profileStop', errorType=type(error).__name__))
                finally:
                    event['after'] = host_stamp()
        finally:
            R.start, qa.cmd = original_start, original_cmd
            TIMING['hooksRestored'] = True
        if not TIMING['profileMayBeActive']:
            flush_timing()
        if TIMING['cleanupErrors'] and primary_error is None:
            raise RuntimeError('late-uptime cleanup failed; retain timing record and reject case')


def main():
    global I, R, S, qa
    root = repository_root()
    check_sources(root)  # Check original files before importing the harness.
    sys.path.insert(0, str(root/'unity/tools'))
    import interface_qa
    import check_residential_greybox
    I, R = interface_qa, check_residential_greybox
    S, qa = I.S, I.qa
    try:
        S.run(body)
    finally:
        # Unchanged legacy R.profile lacks profileStop in an exceptional walk
        # path. Its shared harness stops the player; never flush buffered host
        # timings while a potentially active native window still exists.
        if not TIMING['flushed'] and not qa.alive():
            flush_timing()


if __name__ == '__main__':
    main()
