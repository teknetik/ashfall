#!/usr/bin/env python3
"""Armour phase 3, vest chapter: Torr's bench lines (Chris) and Ossa's order lines (Victoria) from lines.json.

  python3 art/armour_crafting_20261122/phase3/voice/gen_armour_voice.py               # dry run: lines, characters, cache
  python3 art/armour_crafting_20261122/phase3/voice/gen_armour_voice.py --generate    # paid takes for missing lines, master
  python3 art/armour_crafting_20261122/phase3/voice/gen_armour_voice.py --stt         # transcribe installed takes, compare
  ... --retake ID[,ID]

Runs the Steady Hands generator (art/steady_hands_bench_20261120/audio/gen_voice.py: same model, settings, Linn master,
stable GUIDs) with this folder's lines, its own staging folder (unity/staging/elevenlabs-audio/armour-20261123/voice) and
its own ledger (ledger.json here), so the Steady Hands records are untouched. Refuses to start a paid run that would leave
fewer than RESERVE credits (retakes wait for the month-end reset, TODO.md "Voice retakes"). The key is never printed.
"""
import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GV = ROOT / 'art/steady_hands_bench_20261120/audio/gen_voice.py'
RESERVE = 300

sys.path.insert(0, str(GV.parent))
spec = importlib.util.spec_from_file_location('armour_gen_voice', GV)
gv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gv)
budget = gv.budget

gv.HERE = HERE
gv.DOC = json.loads((HERE / 'lines.json').read_text())
gv.VOICES = gv.DOC['voices']
gv.STAGE = ROOT / 'unity/staging/elevenlabs-audio/armour-20261123/voice'
budget.CAP = 10 ** 9   # the Steady Hands brief cap does not apply; the subscription check below does


def log_run(kind, before, after, spent, stopped):
    p = HERE / 'ledger.json'
    rows = json.loads(p.read_text()) if p.exists() else []
    rows.append({'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'kind': kind,
                 'left_before': before and before.get('left'), 'left_after': after and after.get('left'),
                 'spent_by_header': spent, 'stopped': stopped})
    p.write_text(json.dumps(rows, indent=1) + '\n')


budget.log_run = log_run

if __name__ == '__main__':
    paid = any(a in sys.argv for a in ('--generate', '--retake'))
    if paid:
        key = budget.credential()
        left = budget.subscription(key)['left']
        need = sum(len(gv.body(l)['text']) for l in gv.DOC['lines'] if gv.chosen(l) is None)
        print(f'subscription left {left}, missing takes {need} characters, reserve {RESERVE}')
        if '--generate' in sys.argv and left - need < RESERVE:
            sys.exit('refusing: the run would leave less than the reserve')
    gv.main()
