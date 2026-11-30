"""Follow the depot road rescue with keyboard input and a private completed-freight save."""
import hashlib
import json
import math
from pathlib import Path
import time

import check_karaveen_vehicle as mule
import interface_qa as interface

qa = interface.qa
# The paved approach continues past the checkpoint boulder and west of the concrete road barrier.
road = [(-54.6, .6), (-61, .6), (-67, .6), (-71.2, -.85), (-76, -1.5),
        (-79.6, -2.55), (-82.4, -4.75), (-83.95, -8.4), (-83.5, -12.5)]
foot_road = road[:3] + [(-71.2, -.4), (-76, -1.2), (-79.6, -2.4),
                       (-82.7, -5.25), (-82.7, -8.65), road[-1]]
# The public aisle runs around the nose of the Mule and north of both market stalls.
market_aisle = [(-56.95, -1.8), (-57.1, 2), (-53, 3.35), (-48, 3.35), (-39, 3.35), (-20, 1)]
samples = []
steps = []


def check_bed(state, aboard):
    mission, pip = state['mission'], state['robotRescue']
    expected_mass = 22 if aboard else 0
    crates = mission['crates']
    if not (mission['paid'] and len(crates) == mission['deliveredCount'] == 3
            and all(c['delivered'] and not c['attachedToVehicle'] and not c['onVehicle'] for c in crates)
            and mission['loadedCount'] == 0 and mission['carriedIndex'] == -1
            and mission['loadedMassKg'] == pip['bedMass'] == expected_mass
            and pip['seatedInBed'] == pip['robotInBed'] == aboard):
        raise AssertionError(f"Unexpected Mule load: {crates}, mass={mission['loadedMassKg']}, Pip={pip}")


def observe(direction, state):
    vehicle = state['vehicle']
    x, y, z = vehicle['position']
    clearance = vehicle['clearance']
    pip = state['robotRescue']
    samples.append(dict(direction=direction, position=[x, y, z], wheels=vehicle['groundedWheelCount'],
                        frame=state['frame'], hostSeconds=time.monotonic(), yaw=vehicle['yaw'],
                        speedMps=vehicle['speedMps'], steering=vehicle['steering'],
                        wheelSteerDegrees=[w['steerAngle'] for w in vehicle['wheels']],
                        clearance=clearance['minUnderbodyClearance'], overlaps=clearance['bodyOverlapPaths'],
                        robot=pip['robot'], hasPip=pip['robotInBed'], mass=state['mission']['loadedMassKg']))
    if not (-89 < x < -49 and -18 < z < 4 and -3 < y < 2):
        raise AssertionError(f'Mule left the West Gate rescue route at {x}, {y}, {z}')
    if vehicle['groundedWheelCount'] < 2 or clearance['bodyOverlapPaths'] or (clearance['minUnderbodyClearance'] or 0) < .12:
        raise AssertionError(f'Unsafe or unobserved vehicle clearance at {samples[-1]}')
    check_bed(state, direction == 'reverse')


def walk_with_pip():
    def sample():
        pip = mule.read_state()['robotRescue']
        if not (pip['linked'] and pip['walkingBesidePlayer'] and not pip['folded']):
            raise AssertionError(f'Pip left the walking state: {pip}')
        steps.append({key: pip[key] for key in ('player', 'robot', 'leftKneeDegrees', 'rightKneeDegrees')})
        return steps[-1]

    start = sample()
    qa.face(start['player'][0] + 12, start['player'][2])
    qa.focus()
    try:
        qa.key('w', True)
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            point = sample()
            if point['player'][0] - start['player'][0] >= 8:
                break
        else:
            raise AssertionError('Player could not walk east from the repair stand')
    finally:
        qa.key('w', False)
    mule.wait_for(lambda s: math.dist(s['robotRescue']['robot'], s['robotRescue']['player']) < 2.3,
                  'Pip catches up beside the player')
    end = sample()
    mule.require(end['robot'][0] - start['robot'][0] >= 6,
                 'Pip walks at least six metres east after leaving the stand', end)
    knee_differences = [s['leftKneeDegrees'] - s['rightKneeDegrees'] for s in steps[1:-1]]
    mule.require(any(d > 8 for d in knee_differences) and any(d < -8 for d in knee_differences),
                 'Both knees take a turn bending while Pip follows', knee_differences)


def check():
    mule.I, mule.S, mule.qa, mule.ok = interface, interface.S, qa, interface.ok
    parent = Path(__file__).resolve().parent
    source = parent / "earned-parking.json"
    raw = source.read_bytes()
    receipt_raw = (source.parent / "earned-parking-receipt.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != "b743c0a604ae7d4d28192d258ad4be7be86dcb8b6a90f018471ab839388106c5" or hashlib.sha256(receipt_raw).hexdigest() != "addef1670f6f68fae5277c44eb4d93c164358006b6ea680784c093b3eb1b5476":
        raise ValueError("The earned Ward parking save or its contact receipt changed")
    saved, receipt = json.loads(raw), json.loads(receipt_raw)
    assert receipt['sha256'] == digest and receipt['stoppedSpeed'] < .2
    saved_exit = [saved['expedition']['position'][axis] for axis in 'xyz']
    expected_flags = {'robot:pip:' + k for k in ('heard','met','brush','stable','loaded')}
    assert {k for k in saved['city']['flags'] if k.startswith('robot:pip:')} == expected_flags
    assert not saved['expedition']['outside'] and not saved['lastTerminalId'] and not saved['unlockedTerminals']
    assert math.dist(saved_exit, receipt['returnedExit']['player']) < .02
    save = interface.S.OUT / "save"
    save.mkdir()
    copy = save / "ward-save.json"
    copy.write_bytes(raw)
    assert copy.read_bytes() == raw
    interface.S.report['continuation'] = dict(parent=parent.name, saveSha256=digest, savedUtc=saved['savedUtc'],
        previousResult="92/93. Field rescue, eight empty stops, both handoffs, eight loaded stops and safe shop exit passed.")
    interface.launch(save=save)
    interface.start()
    interface.at(13)
    qa.view('follow')
    restored = mule.read_state()
    check_bed(restored, True)
    robot, truck = restored['robotRescue'], restored['vehicle']
    starting_credits = saved['credits']
    mule.require(mule.credits() == starting_credits, 'Continue restores the earned credit balance')
    mule.require(all(robot[k] for k in ('heard','met','brush','stable','loaded','seatedInBed','robotInBed','folded'))
                 and not any(robot[k] for k in ('inHands','delivered','seatedAtShop','spindle','repaired','trusted','linked'))
                 and min(robot['leftKneeDegrees'],robot['rightKneeDegrees']) > 115,
                 'Only the previously earned rescue stages and the folded bed load are restored', robot)
    parked = saved['yardMule']['position']
    mule.require(math.dist(truck['position'], [parked[axis] for axis in 'xyz']) < .25
                 and abs(mule.wrapped(truck['yaw']-saved['yardMule']['yaw'])) < 2 and not truck['occupied']
                 and abs(truck['speedMps']) < .2 and not truck['motorUpgraded'] and truck['condition'] == saved['yardMule']['condition'],
                 'Stock Mule and Pip are parked at the verified shop stop on Continue', truck)
    # Ward city saves without a terminal or home wake start at the East Gate.
    # The exit recorded inside the city is provenance for the walk back to the truck.
    player = robot['player']
    mule.require(math.hypot(player[0]-43, player[2]) < .25, 'City Continue wakes the player at the East Gate', player)
    def walk_path(points):
        for x, z in points:
            qa.walk_to(x, z, tol=.4, timeout=40)


    def rescue():
        return mule.read_state()['robotRescue']

    def approach(key, dx, dz):
        target = rescue()[key]
        mule.walk_to([target[0] + dx, target[1], target[2] + dz], tolerance=.15, shop_return=True)
        qa.face(target[0], target[2])

    def approach_stand():
        # The authored low-placement contact pose centres the tray 0.70 m from the actor.
        approach('stand', -.69, .12)
        stand = rescue()['stand']
        player = qa.pos()
        mule.require(qa.snap()['player']['grounded'] and math.hypot(player[0] - stand[0], player[2] - stand[2]) <= 1.05,
                     'Standing within tray handoff reach at Second Shift', dict(player=player, stand=stand))

    def use(prompt, receipt):
        mule.interact(prompt, lambda s: s['robotRescue'][receipt], receipt)

    def handle(prompt, flag, clip):
        mule.cargo_interact(prompt, lambda s: s['robotRescue'][flag], prompt, clip)

    city_walk = [(28,0), (13.8,0), (13.8,-10), (13.8,-20), (-.5,-20), (-12.8,-20), (-12.8,-10), (-12.8,0)]
    walk_path(city_walk)
    walk_path(reversed(market_aisle))
    qa.walk_to(saved_exit[0], saved_exit[2], tol=.16, timeout=40)
    player = qa.pos()
    mule.require(qa.snap()['player']['grounded'] and math.hypot(player[0]-saved_exit[0], player[2]-saved_exit[2]) <= .25,
                 'Walked back to the original safe cab exit before the handoff', player)
    check_bed(mule.read_state(), True)
    mule.approach_slot('cargoSockets', 2, shop_return=True)
    handle('Lift Pip from the Mule', 'inHands', 'unload_bed')
    approach_stand()
    handle('Lower Pip', 'seatedAtShop', 'place_low')
    check_bed(mule.read_state(), False)
    interface.shot('03-second-shift')
    walk_path(market_aisle)
    approach('returns', .05, -.65)
    use('Recover the twin-marked spindle', 'spindleInPack')
    walk_path(reversed(market_aisle))
    approach_stand()
    use('Fit the knee spindle', 'repaired')
    mule.require(not rescue()['spindleInPack'] and not rescue()['trusted'], 'Bench repair waits for the handshake')
    mule.wait_for(lambda s: not s['robotRescue']['folded'] and abs(s['robotRescue']['leftKneeDegrees']) < 2,
                  'The repaired left knee straightens on the stand')
    use('Answer Pip', 'trusted')
    interface.shot('04-pip-repaired')
    mule.wait_for(lambda s: s['robotRescue']['linked'] and s['robotRescue']['walkingBesidePlayer'],
                  'Pip accepts the link and steps off the stand')
    walk_path(market_aisle[:3])
    walk_with_pip()
    interface.shot('05-pip-walking-in-ward')
    mule.require(mule.credits() == starting_credits, 'Rescue preserves the settled freight payment')
    qa.stop()
    interface.launch(save=save, run='continue')
    interface.start()
    after = rescue()
    check_bed(mule.read_state(), False)
    mule.require(after['trusted'] and after['repaired'] and after['linked'] and after['walkingBesidePlayer']
                 and after['seatedAtShop'] and not after['seatedInBed'],
                 'Continue restores one repaired companion and an empty freight bed', after)


def run():
    try:
        check()
    finally:
        (interface.S.OUT / 'pip-road.json').write_text(json.dumps(samples, indent=2))
        (interface.S.OUT / 'pip-walk.json').write_text(json.dumps(steps, indent=2))
        qa.release_all()


if __name__ == '__main__':
    interface.S.run(run)
