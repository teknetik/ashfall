"""Capture Conversation (day, dusk, 720p, Larger Text, first-person centred) and Pause states for board review."""
import time
import interface_qa as I
from interface_qa import qa, S


def capture_state(name):
    time.sleep(.5)
    I.shot(name)


def body():
    I.launch(save=I.fixture_save())
    I.start()

    for label, hour in (('1300', I.DAY), ('2030', I.NIGHT)):
        I.at(hour)
        I.third_person()
        qa.cmd('goto', landmark='basic_general')
        time.sleep(.9)
        qa.focus()
        qa.tap('e', settle=.7)
        if S.wait_for(lambda: I.state() == 'Dialogue', 4, what='Dialogue'):
            capture_state('%s-conv-lower-third' % label)
            qa.tap('Down', settle=.25)
            capture_state('%s-conv-reply-focus' % label)
            qa.tap('Escape', settle=.5)
        S.wait_for(lambda: I.state() == 'Play', 3, what='Play')
        qa.tap('Escape', settle=.5)
        if S.wait_for(lambda: I.state() == 'Paused', 3, what='Paused'):
            capture_state('%s-pause' % label)
            qa.tap('Escape', settle=.5)
        S.wait_for(lambda: I.state() == 'Play', 3, what='Play')

    # First-person centred conversation
    I.at(I.DAY)
    I.first_person()
    qa.cmd('goto', landmark='basic_general')
    time.sleep(.8)
    qa.tap('e', settle=.7)
    if S.wait_for(lambda: I.state() == 'Dialogue', 4, what='Dialogue FP'):
        capture_state('1300-conv-centred')
        qa.tap('Escape', settle=.5)
    S.wait_for(lambda: I.state() == 'Play', 3, what='Play')

    # Larger Text
    I.third_person()
    qa.cmd('setSetting', group='interface', key='largeText', value=True)
    time.sleep(.4)
    qa.tap('e', settle=.7)
    if S.wait_for(lambda: I.state() == 'Dialogue', 4, what='Dialogue LT'):
        capture_state('1300-large-conv')
        qa.tap('Escape', settle=.5)
    S.wait_for(lambda: I.state() == 'Play', 3, what='Play')
    qa.tap('Escape', settle=.5)
    if S.wait_for(lambda: I.state() == 'Paused', 3, what='Paused LT'):
        capture_state('1300-large-pause')
        qa.tap('Escape', settle=.5)
    qa.cmd('setSetting', group='interface', key='largeText', value=False)
    time.sleep(.4)

    # 1280x720
    qa.cmd('resize', width=1280, height=720)
    time.sleep(1.0)
    try:
        qa.tap('e', settle=.7)
        if S.wait_for(lambda: I.state() == 'Dialogue', 4, what='Dialogue 720'):
            capture_state('1300-720-conv')
            qa.tap('Escape', settle=.5)
        S.wait_for(lambda: I.state() == 'Play', 3, what='Play')
        qa.tap('Escape', settle=.5)
        if S.wait_for(lambda: I.state() == 'Paused', 3, what='Paused 720'):
            capture_state('1300-720-pause')
            qa.tap('Escape', settle=.5)
    finally:
        qa.cmd('resize', width=1920, height=1080)


if __name__ == '__main__':
    S.run(body)
