"""WheelCollider and brake observations for a loaded Yard Mule with a Fine winding."""
import json
import math
import time


def load_sample(state, index, mass):
    vehicle = state['vehicle']
    mission = state['mission']
    wheels = vehicle['wheels']
    clearance = vehicle['clearance']
    crate = next(item for item in mission['crates'] if item['index'] == index)
    socket = next(item for item in mission['cargoSockets'] if item['index'] == index)
    error = math.dist(crate['position'], socket['position'])
    assert vehicle['motorUpgraded'] and vehicle['pullBonusPercent'] == 20
    assert abs(vehicle['condition'] - 100) < .01
    assert mission['loadedCount'] == 1 and abs(mass - 18) < .001
    assert abs(mission['loadedMassKg'] - mass) < .001 and crate['onVehicle'] and error < .02
    assert len(wheels) == vehicle['groundedWheelCount'] == 4
    assert all(w['grounded'] and w['contactNormal'][1] >= .65 for w in wheels)
    assert clearance['bodyOverlapPaths'] == [] and clearance['minUnderbodyClearance'] >= .12
    return {
        'frame': state['frame'], 'torqueNm': [w['driveTorque'] for w in wheels],
        'throttle': vehicle['throttle'], 'condition': vehicle['condition'],
        'loadedMassKg': mission['loadedMassKg'], 'socketIndex': index, 'socketErrorMetres': error,
        'cratePosition': crate['position'], 'socketPosition': socket['position'],
        'groundedWheels': vehicle['groundedWheelCount'], 'wheelContacts': [w['contactNormal'] for w in wheels],
        'clearanceMetres': clearance['minUnderbodyClearance'], 'bodyOverlaps': clearance['bodyOverlapPaths'],
        'speedMps': vehicle['speedMps']
    }


def measure(qa, suite, read_state, require):
    qa.goto('km_mule_entry')
    state = read_state()
    vehicle = state['vehicle']
    cargo = next(c for c in state['mission']['crates'] if c['onVehicle'])
    index = cargo['index']
    mass = state['mission']['loadedMassKg']
    require(vehicle['pullBonusPercent'] == 20 and suite.snap()['session']['credits'] == 180,
            'Loaded Mule has the earned Fine winding and paid balance')
    require(True, '18 kg crate secured to its own socket on four supported tyres', load_sample(state, index, mass))
    qa.face(vehicle['position'][0], vehicle['position'][2])
    qa.wait(lambda: 'Drive Yard Mule' in (suite.snap()['interaction']['prompt'] or ''),
            10, what='cab interaction')
    qa.tap('e')
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        state = read_state()
        vehicle = state['vehicle']
        driver = vehicle.get('driver') or {}
        if vehicle['occupied'] and driver.get('ready') and not driver.get('transitioning') and driver.get('weight', 0) > .99:
            break
    else:
        raise AssertionError('Driver did not settle after cab entry')
    require(abs(vehicle['speedMps']) < .15, 'Standing start with the driver seated', load_sample(state, index, mass))
    start = vehicle['position']
    frames = set()
    full_frames = 0
    distance = 0.0
    deadline = time.monotonic() + 40
    qa.focus()
    qa.key('w', True)
    try:
        with (suite.OUT / 'loaded-wheel-torque.jsonl').open('x', buffering=1) as trace:
            while time.monotonic() < deadline and (distance < 2 or full_frames < 2):
                state = read_state()
                vehicle = state['vehicle']
                position = vehicle['position']
                distance = math.hypot(position[0] - start[0], position[2] - start[2])
                assert distance < 8 and vehicle['occupied']
                if vehicle['throttle'] <= .1 or state['frame'] in frames:
                    continue
                sample = load_sample(state, index, mass)
                # WheelCollider.motorTorque uses the 500 Nm motor at the observed fixed-step demand.
                demand = 500 * vehicle['throttle'] * (1 + vehicle['pullBonusPercent'] / 100)
                per_wheel = demand * (.55 + .45 * vehicle['condition'] / 100) / 4
                assert all(abs(torque - per_wheel) < .025 for torque in sample['torqueNm'])
                sample['distanceMetres'] = distance
                trace.write(json.dumps(sample) + '\n')
                frames.add(sample['frame'])
                if vehicle['throttle'] >= .99:
                    full_frames += 1
    finally:
        qa.key('w', False)
    require(full_frames >= 2 and distance >= 2,
            'Real throttle moved the loaded Mule at the measured winding torque',
            {'poweredFrames': len(frames), 'fullThrottleFrames': full_frames, 'distanceMetres': distance})
    qa.key('space', True)
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            state = read_state()
            if abs(state['vehicle']['speedMps']) < .15 and abs(state['vehicle']['throttle']) < .01:
                break
        else:
            raise AssertionError('Brake did not stop the vehicle')
    finally:
        qa.key('space', False)
    stopped = load_sample(state, index, mass)
    require(stopped['frame'] > max(frames) and all(abs(t) < .025 for t in stopped['torqueNm']),
            'Brake stopped the loaded Mule with zero drive torque', stopped)
