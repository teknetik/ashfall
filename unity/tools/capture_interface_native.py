"""The standard picture set of the Ashfall interface (24 Nov 2026), for judging frames beside the concepts.

For each of 13:00 and 20:30, at a street landmark with the fixture kit (both weapons drawable):
  01a third person, Interface Full          01b third person, Interface Adaptive after it has gone quiet
  02  first person                          03  first person, pistol drawn
  04  Tab in first person: 04a 0.12 s and 04b 0.30 s after the key (raise and unfold), 04c settled
  05  Tab in third person: 05a 0.12 s, 05b 0.30 s, 05c settled
  06  F1 Diagnostics    07  J Journal    08  M Map    09  L Assistant
Then at 13:00 with Reduced Motion on: 10a/10b/10c Tab in first person (same timings), and Reduced Motion off again.
Optional (CAPTURE_720=1): 11 first-person Tab and quiet third person at 1280x720.

File names: <hhmm>-<nn>-<state>.png in <out>/run, each with its -layout.json; report.json lists every capture with
the state at that moment ('manifest') and every step that could not be done ('couldNot'). A missing element, a window
that does not open or a weapon that does not draw is recorded, never fatal. Contact sheets per hour in <out>.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh interface-captures \
       unity/tools/capture_interface_native.py [STREET=basic_general] [CAPTURE_720=1]
"""
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

STREET = os.environ.get('STREET', 'basic_general')
MODE = os.environ.get('INTERFACE_MODE', 'full')  # mode for everything after the 01 pair
QUIET_SECONDS = float(os.environ.get('QUIET_SECONDS', '7'))  # Adaptive hides quiet groups after about 6 s
TIMED = ((.12, 'a'), (.30, 'b'))


def place():
    I.close_app()
    I.holster()
    I.follow(STREET)
    I.third_person()
    time.sleep(1.0)


def timed_open(prefix, key='Tab', want='Inventory'):
    """Press the key, capture at 0.12 s and 0.30 s after key-down, then the settled frame. Records the real send times."""
    I.close_app()
    qa.focus()
    t0 = time.monotonic()
    qa.key(key, True)
    try:
        time.sleep(.04)
    finally:
        qa.key(key, False)
    sent = {}
    for delay, tag in TIMED:
        wait = t0 + delay - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        name = '%s%s-%s-%.2fs' % (prefix, tag, want.lower(), delay)
        try:
            sent[name] = round(I.snap_now(name) - t0, 3)
        except Exception as e:  # noqa: BLE001
            I.couldnt('timed capture ' + name, e)
    for name, at in sent.items():
        try:
            I.wait_png(name)
            S.report['captures'].append(str(qa.RUN / (name + '.png')))
            S.report['manifest'].append(dict(name=name, file=str(qa.RUN / (name + '.png')), captured=True,
                                             requestedAfterKey=at, note='sent %.3f s after key-down; written at the end of that frame' % at))
        except Exception as e:  # noqa: BLE001
            I.couldnt('timed capture ' + name, e)
    if not S.wait_for(lambda: I.state() == want, 4, what=want):
        I.couldnt('%s did not open on %s' % (want, key), I.state())
        return False
    time.sleep(1.0)
    I.shot('%sc-%s' % (prefix, want.lower()))
    return True


def app(prefix, name):
    st = I.open_app(name, settle=1.0)
    I.shot('%s-%s' % (prefix, st.lower()))
    I.close_app()


def hour_set(hour):
    h = I.hour_tag(hour)
    names_before = len(S.report['manifest'])
    I.at(hour)
    I.attempt(h + ' place', place)

    def quiet_pair():
        I.set_interface('full')
        time.sleep(1.2)
        I.shot(h + '-01a-third-full')
        I.set_interface('adaptive')
        time.sleep(QUIET_SECONDS)
        I.shot(h + '-01b-third-adaptive-quiet', note='after %.0f s without input' % QUIET_SECONDS)
        I.set_interface(MODE)
    I.attempt(h + ' 01 third person HUD', quiet_pair)

    def first():
        if not I.first_person():
            raise RuntimeError('first person not reached: %s' % S.snap()['camera'])
        time.sleep(.8)
        I.shot(h + '-02-first')
    I.attempt(h + ' 02 first person', first)

    def pistol():
        if not I.armed('2', I.PISTOL):
            raise RuntimeError('pistol did not draw: %s' % {k: S.snap()['combat'].get(k) for k in ('Armed', 'weaponId')})
        time.sleep(1.0)
        I.shot(h + '-03-first-pistol')
        I.holster()
        time.sleep(.6)
    I.attempt(h + ' 03 first person pistol', pistol)

    def tab_first():
        I.first_person()
        timed_open(h + '-04', 'Tab', 'Inventory')
        I.close_app()
    I.attempt(h + ' 04 Tab first person', tab_first)

    def tab_third():
        I.close_app()
        I.third_person()
        time.sleep(.8)
        timed_open(h + '-05', 'Tab', 'Inventory')
        I.close_app()
    I.attempt(h + ' 05 Tab third person', tab_third)

    for n, a in (('06', 'diagnostics'), ('07', 'journal'), ('08', 'map'), ('09', 'assistant')):
        I.attempt('%s %s %s' % (h, n, a), app, '%s-%s' % (h, n), a)
        I.attempt('%s close %s' % (h, a), I.close_app)

    names = [r['name'] for r in S.report['manifest'][names_before:]]
    I.attempt(h + ' contact sheet', lambda: note('contact sheet', str(I.contact(names, 'contact-%s.png' % h, title='Ashfall interface %s' % h))))


def reduced():
    I.at(I.DAY)
    I.attempt('place for reduced motion', place)
    if not I.attempt('Reduced Motion on', I.reduced_motion, True):
        I.couldnt('Reduced Motion is not on; 10 skipped')
        return
    I.attempt('10 first person', I.first_person)
    I.attempt('10 Tab with Reduced Motion', timed_open, '1300-10rm', 'Tab', 'Inventory')
    I.attempt('close after 10', I.close_app)
    I.attempt('Reduced Motion off', I.reduced_motion, False)


def small_window():
    I.attempt('resize 1280x720', qa.cmd, 'resize', width=1280, height=720)
    qa.PARK = (1255, 25)
    time.sleep(1.5)
    I.attempt('720 place', place)
    I.attempt('720 third', I.shot, '1300-11a-third-720')
    I.attempt('720 first', I.first_person)
    I.attempt('720 Tab', timed_open, '1300-11b', 'Tab', 'Inventory')
    I.attempt('720 close', I.close_app)
    I.attempt('resize 1920x1080', qa.cmd, 'resize', width=1920, height=1080)
    qa.PARK = I.PARK_PIXEL
    time.sleep(1.5)


def body():
    I.launch()
    I.start()
    S.full_condition()
    S.report['street'] = STREET
    for hour in (I.DAY, I.NIGHT):
        hour_set(hour)
    reduced()
    if os.environ.get('CAPTURE_720') == '1':
        small_window()
    tuned = I.attempt('Anchor tuning dump', I.tuning_dump)
    if tuned:
        S.report['anchorTuning'] = tuned
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


if __name__ == '__main__':
    S.run(body)
