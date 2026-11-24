"""Matched 1080p High walks, ration-tap and dock captures on a private native QA display."""
import asyncio
import json
import math
import os
from pathlib import Path

from desktop_input import focus, key
from lookbook import Run, launch, start_play, summarize


async def measure():
    out = Path(os.environ['ATHEN_OUT'])
    out.mkdir(parents=True, exist_ok=True)
    exe = Path(os.environ['ATHEN_EXE'])
    player = launch(out, exe)
    run = Run(out)
    report = {'executable': str(exe), 'samples': {}}
    try:
        await start_play(run, player)
        report['environment'] = run.read('environment.json')
        display = focus()
        for hour in (13, 20.5):
            await run.command({'action': 'timeSet', 'hour': hour})
            await run.command({'action': 'timePause', 'paused': True})
            await run.command({'action': 'reset'})
            await run.command({'action': 'view', 'camera': 'follow'})
            await run.command({'action': 'cameraYaw', 'yaw': -90})
            await asyncio.sleep(3)
            before = run.read('snapshot.json')['player']['position']
            await run.command({'action': 'profileStart'})
            key(display, 'w', True)
            try:
                await asyncio.sleep(5)
            finally:
                key(display, 'w', False)
            await run.command({'action': 'profileStop'})
            after = run.read('snapshot.json')['player']['position']
            distance = math.dist(before, after)
            if distance < 5:
                raise RuntimeError(f'Avenue traversal moved only {distance:.1f} m')
            walk = summarize(run.read('profile.json'))
            walk['distanceMetres'] = distance
            report['samples'][f'avenue-{hour}'] = walk
            for camera in ('cam_wl_court_taps', 'cam_wl_dock_bays'):
                await run.command({'action': 'view', 'camera': camera})
                await asyncio.sleep(2)
                await run.command({'action': 'profileStart'})
                await asyncio.sleep(5)
                await run.command({'action': 'profileStop'})
                label = f'{camera}-{hour}'
                report['samples'][label] = summarize(run.read('profile.json'))
                if hour == 20.5:
                    await run.capture(label)
        print('PASS', {label: round(s['averageFps'], 1) for label, s in report['samples'].items()})
    finally:
        (out / 'timings.json').write_text(json.dumps(report, indent=2))
        try:
            await run.command({'action': 'quit'}, timeout=5)
            player.wait(timeout=12)
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)


if __name__ == '__main__':
    asyncio.run(measure())
