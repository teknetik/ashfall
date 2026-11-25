"""Frames of the Anchor wrist device in the game (24 Nov 2026, Ashfall interface programme): the Blender-made device
(Resources/Anchor/AnchorDevice, installed by art/ashfall_interface_20261124/tools/install_device.py) on the held
first-person arm by day and at night, bare and with gloves and arm guards, idle on the pistol arms, and on the body in
third person while walking. Records what the import produced (triangles, textures) from lattice.wrist.

Nothing here is a pass/fail judgement of the look: the frames and the enlarged device crops are for looking at.
The checks only confirm that the new device (not the old prop) is mounted and lit.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh anchor-device unity/tools/capture_anchor_device_native.py \
       [TUNE_BASE=path.json] [STREET=basic_general] [LOOK_YAW=0] [BERMS=rifle_stand]
"""
import json
import os
import time
from pathlib import Path

import interface_qa as I
from interface_qa import S, qa, ok, note

STREET = os.environ.get('STREET', 'basic_general')
BERMS = os.environ.get('BERMS', 'rifle_stand')
LOOK_YAW = float(os.environ.get('LOOK_YAW', '0'))
LOOK_PITCH = float(os.environ.get('LOOK_PITCH', '2'))
SHOTS = []


def wrist():
    return ((I.snap().get('lattice') or {}).get('wrist')) or {}


def anchor():
    return I.snap().get('anchor') or {}


def shot(name, **meta):
    if I.shot(name, **meta):
        SHOTS.append(name)
        return True
    return False


def device_crop(name, w, half=260, scale=2):
    """An enlarged crop round the device on the held arm (wrist.viewport is the device origin)."""
    v = w.get('viewport') or [0, 0, 0]
    if v[2] <= 0:
        return None
    x, y = v[0] * 1920, (1 - v[1]) * 1080
    return I.attempt('device crop ' + name, I.crop, name, (x - half, y - half * .8, x + half, y + half * .8), scale, 'device')


def open_inventory():
    I.open_app('inventory', settle=.6)
    S.wait_for(lambda: anchor().get('phase') == 'Open', 3, what='open')
    time.sleep(.5)


def first_person_frames(tag, hour):
    I.at(hour)
    I.close_app()
    I.follow(STREET, LOOK_YAW, LOOK_PITCH)
    I.first_person()
    qa.pitch(LOOK_PITCH)
    time.sleep(.8)
    open_inventory()
    w = wrist()
    name = 'device-%s-%s' % (I.hour_tag(hour), tag)
    shot(name, wrist=w)
    device_crop(name, w)
    I.close_app()
    return w


def tune_base():
    p = os.environ.get('TUNE_BASE')
    for k, v in (json.loads(Path(p).read_text()) if p else {}).items():
        I.attempt('tune ' + k, I.tune, k, v)


def bare_save():
    folder = I.fixture_save()
    path = Path(folder) / 'ward-save.json'
    s = json.loads(path.read_text())
    s['character']['equipped'] = [e for e in s['character']['equipped'] if e['slot'] not in ('armour_hands', 'armour_arms')]
    path.write_text(json.dumps(s, indent=1))
    return folder


def body():
    I.launch(save=bare_save())
    I.start()
    I.attempt('interface full', I.set_interface, 'full')
    tune_base()
    w = first_person_frames('bare', I.DAY)
    ok(w.get('anchorDevice') and w.get('device') == 'Anchor/AnchorDevice', 'the Anchor device is mounted (not the old prop)',
       {k: w.get(k) for k in ('device', 'anchorDevice', 'deviceLights', 'deviceTriangles')})
    ok((w.get('deviceLights') or 0) >= 4, 'the device has its light slots (cyan, amber, emitter, mark)', w.get('deviceLights'))
    ok(w.get('emitter'), 'the beam leaves from the device Emitter', w.get('emitterViewport'))
    S.report['deviceImport'] = w.get('deviceTriangles')
    note('device import', w.get('deviceTriangles'))
    first_person_frames('bare', I.NIGHT)
    for slot, item in (('armour_hands', 'field_gloves'), ('armour_arms', 'field_armguards')):
        I.attempt('grant ' + item, qa.cmd, 'dev.item.grant', itemId=item, quantity=1)
        I.attempt('equip ' + item, qa.cmd, 'dev.carry.equip', itemId=item, slot=slot)
    time.sleep(.5)
    first_person_frames('armoured', I.DAY)
    first_person_frames('armoured', I.NIGHT)
    I.at(I.DAY)

    # idle (amber) on the pistol arms, outside the walls
    def pistol():
        I.close_app()
        I.follow(BERMS)
        I.first_person()
        time.sleep(.6)
        if not I.armed('2', I.PISTOL):
            raise RuntimeError('pistol did not draw')
        time.sleep(.8)
        shot('device-1300-pistol-idle', wrist=wrist())
        I.holster()
    I.attempt('pistol idle', pistol)

    # third person: on the wrist while walking (left side towards the camera)
    def third():
        I.close_app()
        I.follow(STREET, LOOK_YAW, 8)
        I.third_person(1.8)
        qa.pitch(8)
        time.sleep(.8)
        shot('device-1300-third-still')
        qa.key('w', True)
        try:
            time.sleep(.9)
            I.snap_now('device-1300-third-walk-a')
            time.sleep(.35)
            I.snap_now('device-1300-third-walk-b')
            time.sleep(.2)
        finally:
            qa.key('w', False)
        for n in ('device-1300-third-walk-a', 'device-1300-third-walk-b'):
            if I.attempt('wait ' + n, I.wait_png, n):
                SHOTS.append(n)
        # from the colonist's left, standing
        I.follow(None, (LOOK_YAW + 270) % 360, 6)
        I.third_person(1.4)
        time.sleep(.8)
        shot('device-1300-third-left')
    I.attempt('third person', third)
    I.attempt('contact', I.contact, SHOTS, 'device-contact.png', 'Anchor device in the game')


if __name__ == '__main__':
    S.run(body)
