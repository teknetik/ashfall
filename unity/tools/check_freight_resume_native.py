#!/usr/bin/env python3
"""Check the native Continue card and use the worker's cached report by real input."""
import json

import check_freight_native as F
import showcase_qa as S
from showcase_qa import cap, ok, qa

SEALS_READY = ('freight:page', 'freight:sketch', 'freight:conflict', 'freight:seals',
              'freight:oren', 'freight:caravan')
WORKER_DOWN = ('freight:page', 'freight:sketch', 'freight:worker_down')


def menu_case(name, flags, latest, lead, stashed=False):
    folder = F.fixture(name, story_flags=flags)
    path = folder / 'ward-save.json'
    state = json.loads(path.read_text())
    state['city']['lastDiscovery'] = latest
    if stashed:
        state['stash'].append({'itemId': F.SEALS, 'quantity': 1})
    path.write_text(json.dumps(state, indent=2))
    S.launch(run=name, save=folder)
    qa.wait_menu()
    card = qa.el(qa.ui(), 'continue-summary') or {}
    summary = card.get('text') or ''
    ok(card.get('visible') and lead in summary, name + ' shows the saved lead on Continue', summary)
    cap(name + '-continue')
    return path


def body():
    menu_case('seals-in-locker', SEALS_READY, 'freight:seals',
              'Freight box · Retrieve the seals from your locker.', stashed=True)
    S.stop()
    menu_case('seals-missing', SEALS_READY, 'freight:seals',
              'Freight box · Recover the seals at the loading rail.')
    S.stop()
    path = menu_case('worker-wreck', WORKER_DOWN, 'freight:sketch',
                     'Survey cairn · Read the worker’s cached report at the rail.')
    S.start()
    ok('freight:worker_down' in F.flags() and 'freight:conflict' not in F.flags(),
       'Continue loads the wreck with the cached report still unread')
    F.use('freight_conflict', 'Read cached worker report')
    ok(S.wait_for(lambda: 'freight:conflict' in F.flags(), 6) is not None,
       'E at the loading rail reads the cached report')
    snapshot = S.snap()
    notice = (snapshot.get('session') or {}).get('notice') or ''
    ok('IDENTITY CONFLICT' in notice and 'sidearm' in notice.lower(),
       'the cached report records the identity conflict and sidearm connection', notice)
    cap('worker-wreck-report')
    F.use('freight_seals', 'pump seals')
    ok(S.wait_for(lambda: qa.qty(F.SEALS) == 1, 6) is not None,
       'the cached report opens the seal box and a real E takes one set')
    persisted = S.wait_for(
        lambda: 'freight:conflict' in json.loads(path.read_text())['city']['flags'], 6,
    )
    ok(persisted is not None, 'the cached report discovery is saved')
    cap('worker-wreck-seals')


if __name__ == '__main__':
    S.run(body)
