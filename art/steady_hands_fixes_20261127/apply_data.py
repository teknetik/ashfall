#!/usr/bin/env python3
"""27 Nov 2026, Steady Hands playtest fixes: idempotent data patch (no Unity needed).

  * steps.json:
      - removes s1.tape (tape peel), wiring s1.screw_a / s1.screw_b after s1.bind, and drops pistol.wrap from s6.cell:clear;
      - removes servo scrubbing steps s2.dust, s3.brush, s3.spin.r (and s3.brush from firstBuild), clearing the dust
        and corrosion wipe masks when the servo is set in the tray (s0.salvage:servo) and swirled in solvent (s3.bath:swirl);
      - switches s3.punch:marks to the straight-on 'punch' shot.
  * layout.json:
      - sets exact real-art poses and symmetry=1 on place.plate.template and place.sheet.template so pistol.scale_l's
        four holes align 0.00 mm over materials.sheet_a_plate/punch_1..4 and materials.sheet_a/scribe;
      - adds the straight-on 'punch' shot looking straight through all four template holes.
  * audio/tutor/lines.json & instructions.json:
      - removes tutor_s1_tape, tutor_s2_dust, tutor_s3_brush and silent s3.spin.r so tutor verify matches the recipe;
      - names the 'punch' shot in instructions.json.

    python3 art/steady_hands_fixes_20261127/apply_data.py [--check | --rollback]
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BENCH_DIR = REPO / 'art/steady_hands_bench_20261120'
ROLLBACK_DIR = HERE / 'rollback'

CHECK = '--check' in sys.argv
ROLLBACK = '--rollback' in sys.argv

FILES = [
    BENCH_DIR / 'data/steps.json',
    BENCH_DIR / 'data/layout.json',
    BENCH_DIR / 'audio/tutor/lines.json',
    BENCH_DIR / 'audio/tutor/instructions.json',
]

PUNCH_SHOT = {'id': 'punch', 'fov': 30, 'pos': [0.24, 1.055, 0.85], 'look': [0.245, 1.069, 0.336]}
PLATE_TPL_REAL = {'when': 'materials', 'pos': [0.0, 0.002, -0.005], 'rot': [-90, 24.8586, 0]}
SHEET_TPL_REAL = {'when': 'materials', 'pos': [-0.001, 0.002, -0.0095], 'rot': [-90, 114.8586, 0]}

SERVO_DUST_EFFECTS = [
    '~servo.case_lid/dust',
    '~servo.case_body/dust_l',
    '~servo.clip_1/dust',
    '~servo.clip_2/dust',
    '~servo.clip_3/dust',
]
GIMBAL_BATH_EFFECTS = [
    '~servo.gimbal_ring/corrosion',
    '~servo.gimbal_race/race',
    '~servo.gimbal_cradle/trunnion_a',
    '~servo.gimbal_cradle/trunnion_b',
]


def backup_originals():
    ROLLBACK_DIR.mkdir(parents=True, exist_ok=True)
    for src in FILES:
        dst = ROLLBACK_DIR / src.name
        if not dst.exists():
            shutil.copy2(src, dst)


def do_rollback():
    restored = []
    for src in FILES:
        bak = ROLLBACK_DIR / src.name
        if bak.exists():
            shutil.copy2(bak, src)
            restored.append(src.name)
    print('restored:', ', '.join(restored) or 'nothing')
    return 0


def patch_steps(doc):
    doc['firstBuild'] = [h for h in doc.get('firstBuild', []) if h.get('step') != 's3.brush']
    removed_steps = {'s1.tape', 's2.dust', 's3.brush', 's3.spin.r'}
    req_remap = {'s1.tape': 's1.bind', 's2.dust': 's2.swap', 's3.brush': 's3.bath'}

    for stage in doc['stages']:
        stage['steps'] = [st for st in stage['steps'] if st['id'] not in removed_steps]
        for st in stage['steps']:
            if 'requires' in st:
                new_reqs = []
                for r in st['requires']:
                    mapped = req_remap.get(r, r)
                    if mapped not in removed_steps and mapped not in new_reqs:
                        new_reqs.append(mapped)
                st['requires'] = new_reqs

            sid = st['id']
            for act in st.get('actions', []):
                if sid == 's0.salvage' and act['key'] == 'servo':
                    eff = list(act.get('effects', []))
                    for e in SERVO_DUST_EFFECTS:
                        if e not in eff:
                            eff.append(e)
                    act['effects'] = eff
                elif sid == 's3.bath' and act['key'] == 'swirl':
                    eff = list(act.get('effects', []))
                    for e in GIMBAL_BATH_EFFECTS:
                        if e not in eff:
                            eff.append(e)
                    act['effects'] = eff
                elif sid == 's3.spin' and act['key'] == 'flick':
                    if 'faults' in act:
                        kept = [f for f in act['faults'] if f.get('when') != 'poor:s3.brush']
                        if kept:
                            act['faults'] = kept
                        else:
                            del act['faults']
                elif sid == 's3.punch' and act['key'] == 'marks':
                    act['shot'] = 'punch'
                elif sid == 's6.cell' and act['key'] == 'clear':
                    if 'effects' in act:
                        act['effects'] = [e for e in act['effects'] if e != 'pistol.wrap>fixtures.bin/seat_scrap']
    return doc


def patch_layout(doc):
    for pl in doc['places']:
        if pl['id'] == 'place.plate.template':
            pl['symmetry'] = 1
            pl['real'] = PLATE_TPL_REAL
        elif pl['id'] == 'place.sheet.template':
            pl['symmetry'] = 1
            pl['real'] = SHEET_TPL_REAL
    shots = doc['shots']
    existing = next((s for s in shots if s['id'] == 'punch'), None)
    if existing is None:
        shots.append(dict(PUNCH_SHOT))
    else:
        existing.update(PUNCH_SHOT)
    return doc


def patch_lines(doc):
    drop_steps = {'s1.tape', 's2.dust', 's3.brush', 's3.spin.r'}
    doc['lines'] = [l for l in doc['lines'] if l.get('step') not in drop_steps]
    if 'silent' in doc and isinstance(doc['silent'], dict):
        for s in drop_steps:
            doc['silent'].pop(s, None)
    return doc


def patch_instructions(doc):
    doc.setdefault('shots', {})['punch'] = 'the grip plates, close'
    return doc


def main():
    if ROLLBACK:
        return do_rollback()
    if not CHECK:
        backup_originals()

    changed = []
    patches = [
        (BENCH_DIR / 'data/steps.json', patch_steps),
        (BENCH_DIR / 'data/layout.json', patch_layout),
        (BENCH_DIR / 'audio/tutor/lines.json', patch_lines),
        (BENCH_DIR / 'audio/tutor/instructions.json', patch_instructions),
    ]
    for path, fn in patches:
        old_text = path.read_text(encoding='utf-8')
        old_obj = json.loads(old_text)
        new_obj = fn(json.loads(old_text))
        if new_obj != old_obj:
            changed.append(path.name)
            if not CHECK:
                path.write_text(json.dumps(new_obj, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

    print(('would change: ' if CHECK else 'changed: ') + (', '.join(changed) or 'nothing'))
    return 1 if (CHECK and changed) else 0


if __name__ == '__main__':
    raise SystemExit(main())
