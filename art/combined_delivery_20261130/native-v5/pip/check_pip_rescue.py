"""Follow the depot road rescue with keyboard input and a private completed-freight save."""
import json
import math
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
    save = interface.fixture_save(flags=['karaveen:mule:first:paid'])
    interface.launch(save=save)
    interface.start()
    interface.at(13)
    qa.view('follow')
    check_bed(mule.read_state(), False)
    starting_credits = mule.credits()
    qa.goto('checkpoint_approach')
    def walk_path(points):
        for x, z in points:
            qa.walk_to(x, z, tol=.4, timeout=40)

    walk_path(foot_road[1:])

    def rescue():
        return mule.read_state()['robotRescue']

    def approach(key, dx, dz, *, shop_return=False):
        target = rescue()[key]
        mule.walk_to([target[0] + dx, target[1], target[2] + dz], tolerance=.15, shop_return=shop_return)
        qa.face(target[0], target[2])

    def approach_stand(*, shop_return=False):
        # Keep the first dispatch approach. The low placement centres Pip 0.70 m from the actor.
        dx, dz = (-.69, .12) if shop_return else (-.87, .18)
        approach('stand', dx, dz, shop_return=shop_return)
        stand = rescue()['stand']
        player = qa.pos()
        mule.require(qa.snap()['player']['grounded'] and math.hypot(player[0] - stand[0], player[2] - stand[2]) <= 1.05,
                     'Standing within tray handoff reach at Second Shift', dict(player=player, stand=stand))

    def use(prompt, receipt):
        mule.interact(prompt, lambda s: s['robotRescue'][receipt], receipt)

    def handle(prompt, flag, clip):
        mule.cargo_interact(prompt, lambda s: s['robotRescue'][flag], prompt, clip)

    approach('field', .1, .65)
    mule.require(rescue()['heard'], 'Robot calls before it is touched')
    mule.require(rescue()['folded'] and rescue()['leftKneeDegrees'] > 115, 'Damaged walker has folded onto the tray')
    interface.shot('01-pip-at-the-bend')
    use('Answer the maintenance walker', 'met')
    approach('brushRack', -.65, .1)
    use('Unclip the spare contact brush', 'brushInPack')
    approach('field', .1, .65)
    use('Fit the contact brush', 'stable')
    mule.require(not rescue()['brushInPack'], 'Brush fitted and consumed')
    walk_path([foot_road[-1], *reversed(foot_road[1:-1]), foot_road[0], (-55.25, -1.7)])
    approach_stand()
    mule.interact('Call the empty Mule', lambda s: math.dist(s['vehicle']['position'], s['robotRescue']['shopBay']) < 1,
                  'The empty freight Mule arrives at the shop')
    mule.enter_vehicle()
    for x, z in road[1:]:
        mule.drive_to([x, 0, z], observe=observe)
    mule.exit_vehicle()
    approach('field', .2, .61)
    handle('Lift Pip', 'inHands', 'pickup_low')
    mule.approach_slot('cargoSockets', 2)
    handle('Secure Pip', 'seatedInBed', 'load_bed')
    received = mule.read_state()
    check_bed(received, True)
    mule.require(received['robotRescue']['folded'] and received['robotRescue']['leftKneeDegrees'] > 115,
                 'Pip stays folded within the truck bed')
    interface.shot('02-pip-in-the-mule')
    mule.enter_vehicle()
    # Follow the marked road up through West Gate to the paved shop bay.
    return_road = [(-83.65,-8.4), (-82.56,-4.75), (-80.0,-2.37), road[-5], (-73.7,-1.10),
                   (-72.2,-.87), (-56.9,.6), road[0]]
    for i,(x,z) in enumerate(return_road):
        mule.drive_to([x,0,z], reverse=True, observe=observe, climb_gate=(i == 6))
    mule.exit_vehicle()
    mule.approach_slot('cargoSockets', 2, shop_return=True)
    handle('Lift Pip from the Mule', 'inHands', 'unload_bed')
    approach_stand(shop_return=True)
    handle('Lower Pip', 'seatedAtShop', 'place_low')
    check_bed(mule.read_state(), False)
    interface.shot('03-second-shift')
    walk_path(market_aisle)
    approach('returns', .05, -.65, shop_return=True)
    use('Recover the twin-marked spindle', 'spindleInPack')
    walk_path(reversed(market_aisle))
    approach_stand(shop_return=True)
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
