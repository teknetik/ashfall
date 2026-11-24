#!/usr/bin/env python3
"""Record milestones while someone plays the native development build.

Fresh run:
  python3 unity/tools/record_opening_playtest.py <build>/AthenHill.x86_64 <new-run-folder>
Matched chapter starting point:
  python3 unity/tools/record_opening_playtest.py <build>/AthenHill.x86_64 <new-run-folder> --start-save <ward-save.json>

Play normally on the desktop and quit the game to finish. The runner reads
local QA state, never writes game commands, and keeps observer notes separate.
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

STEADY_HANDS = 'order_steady_hands'
CAMP = 'order_scavenger_camp'
CAMP_SITE = 'site:scavenger_s_camp'
FREIGHT_FLAGS = {
    'freight:page': 'freight_page_read',
    'freight:sketch': 'freight_sketch_compared',
    'freight:manifest': 'freight_manifest_read',
    'freight:worker_down': 'freight_worker_down',
    'freight:conflict': 'freight_loading_conflict_examined',
    'freight:seals': 'freight_first_seals_collected',
    'freight:oren': 'freight_oren_dialogue',
    'freight:caravan': 'freight_daro_dialogue',
    'freight:first_water': 'freight_first_delivery_water',
    'freight:first_caravan': 'freight_first_delivery_caravan',
    'freight:foreman_reviewed': 'freight_foreman_reviewed',
    'freight:maintenance': 'freight_maintenance_selected',
    'freight:listening': 'freight_listening_selected',
    'freight:second_delivery': 'freight_second_delivery',
}

OBSERVATIONS = """# Observer notes

Keep this sheet and the automatic results out of the participant's view.
Let them follow the game unaided. Ask for their account after the run.

- Participant code, familiarity with the game/build, build order
- First sight or arrival at the camp and any interruption, with elapsed time
- What did the participant think the worker was doing? What in the game told them?
- Who did they think would benefit? What did they expect their choice to change?
- After the first delivery, could they name and follow another lead independently?
  Record what they said or did, where they got stuck, and any help that was given.
"""


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def milestones(snapshot, save):
    """Return objective milestones visible in the current native telemetry."""
    session = snapshot.get('session') or {}
    inventory = session.get('quantities') or {}
    interaction = snapshot.get('interaction') or {}
    orders = save.get('orders') or {}
    flags = set(interaction.get('flags') or ())
    flags.update((save.get('city') or {}).get('flags') or ())
    completed = set(orders.get('completed') or ())
    tested = set(orders.get('testFired') or ())
    journal = {row['id']: row['status'] for row in
               (snapshot.get('journal') or {}).get('missions', [])}
    assembly = snapshot.get('assembly') or {}
    bench_recipe = assembly.get('recipe') == 'assembly_grip_stabilised_pistol'
    discoveries = set((snapshot.get('map') or {}).get('discovered') or ())
    discoveries.update((save.get('map') or {}).get('discovered') or ())
    notebook = inventory.get('scavenger_notes') or 0
    prompt = interaction.get('prompt') or ''
    primer_step = (snapshot.get('combat') or {}).get('step')
    return {
        'primer_complete': primer_step == 'Complete' or save.get('bermsStep') == 'Complete',
        'brann_bench_opened': bench_recipe and assembly.get('open'),
        'bench_waiting_for_parts': bench_recipe and assembly.get('pausedForParts'),
        'servo_in_pack': any(inventory.get(item, 0)
                            for item in ('droid_servo_damaged', 'raw_servo_cluster')),
        'grip_handed_over': (bench_recipe and assembly.get('lastResult')) or
                            STEADY_HANDS in (orders.get('benched') or ()),
        'range_proof_complete': STEADY_HANDS in tested or STEADY_HANDS in completed or
                                journal.get('order:' + STEADY_HANDS) == 'Complete',
        'camp_map_discovered': CAMP_SITE in discoveries,
        'camp_kit_in_reach': "Search the scavenger's kit" in prompt,
        'camp_search_in_progress': 'Searching the kit' in prompt,
        'camp_notebook_collected': notebook > 0 or CAMP in completed or 'freight:page' in flags,
        'chapter_one_active': journal.get('freight') == 'Active',
        'chapter_one_complete': journal.get('freight') == 'Complete',
        'chapter_two_active': journal.get('freight:second') == 'Active',
        'chapter_two_complete': journal.get('freight:second') == 'Complete',
        **{event: flag in flags for flag, event in FREIGHT_FLAGS.items()},
    }


def observe(folder, save_path, process, trace):
    began_play = None
    observed = set()
    while True:
        snapshot = read_json(folder / 'snapshot.json')
        state = snapshot.get('session', {}).get('state')
        first_sample = began_play is None and state == 'Play'
        now = time.monotonic()
        if first_sample:
            began_play = now
            write_event(trace, 'first_player_control', 0)
        if began_play is not None:
            elapsed = now - began_play
            current = milestones(snapshot, read_json(save_path))
            current['bench_reopened_after_wait'] = ('bench_waiting_for_parts' in observed and
                                                    current['brann_bench_opened'])
            for event, seen in current.items():
                if seen and event not in observed:
                    write_event(trace, event, elapsed, already_true_at_start=first_sample)
                    observed.add(event)
        if process.poll() is not None:
            if began_play is None:
                print('The run ended without a sampled Play state. Check Player.log and use a development build.')
                return process.returncode or 1
            write_event(trace, 'player_exited', now - began_play)
            return process.returncode
        time.sleep(.25)


def write_event(stream, event, elapsed, **detail):
    record = {'event': event, 'elapsed_seconds': round(elapsed, 2),
              'utc': datetime.now(timezone.utc).isoformat(), **detail}
    print(json.dumps(record), file=stream, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('build', type=Path, help='path to the native development executable')
    parser.add_argument('run_folder', type=Path, help='new or empty folder for this session')
    parser.add_argument('--start-save', type=Path, help='optional existing save to copy once before launch')
    args = parser.parse_args()
    build = args.build.resolve()
    folder = args.run_folder.resolve()
    if not build.is_file():
        parser.error(f'build executable was not found: {build}')
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        parser.error(f'run folder must be new or empty: {folder}')
    if args.start_save and not args.start_save.is_file():
        parser.error(f'start save was not found: {args.start_save}')
    saves = folder / 'save'
    saves.mkdir(parents=True)
    save_path = saves / 'ward-save.json'
    if args.start_save:
        shutil.copyfile(args.start_save, save_path)
    (folder / 'observations.md').write_text(OBSERVATIONS)
    (folder / 'run.json').write_text(json.dumps({
        'build': str(build), 'build_modified_ns': build.stat().st_mtime_ns,
        'fresh_save': args.start_save is None,
        'clock': 'monotonic seconds since first sampled Play; includes interruptions',
        'sampling_seconds': .25,
    }, indent=2) + '\n')
    print(f'Play on the desktop and quit normally. Results and observer notes are in {folder}.')
    with tempfile.TemporaryDirectory(prefix='qa-', dir=folder) as qa_folder, (folder / 'milestones.jsonl').open('w') as trace:
        player = subprocess.Popen(
            [str(build), '--athen-qa', qa_folder, '--athen-save-dir', str(saves),
             '-logFile', str(folder / 'Player.log')],
            cwd=build.parent,
            env={**os.environ, 'XDG_CONFIG_HOME': str(folder / 'config')},
        )
        try:
            return observe(Path(qa_folder), save_path, player, trace)
        except KeyboardInterrupt:
            player.terminate()
            player.wait()
            return 130


if __name__ == '__main__':
    raise SystemExit(main())
