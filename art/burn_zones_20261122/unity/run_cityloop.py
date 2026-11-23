"""The city loop from this checkout's own tools (the 30 Sep runner loads the main checkout's route by absolute path).

  ATHEN_EXE=<player> ATHEN_OUT=<new dir> python art/burn_zones_20261122/unity/run_cityloop.py
"""
import asyncio, os, runpy, sys
from pathlib import Path
TOOLS = Path(__file__).resolve().parents[3] / 'unity/tools'
sys.path.insert(0, str(TOOLS))
from lookbook import launch, start_play, Run
out = Path(os.environ['ATHEN_OUT']).resolve()
out.mkdir(parents=True, exist_ok=False)
player = launch(out, Path(os.environ['ATHEN_EXE']))
(out / 'pid').write_text(str(player.pid))
try:
    run = Run(out)
    asyncio.run(start_play(run, player))
    os.environ.update(ATHEN_NATIVE_DIR=str(out), ATHEN_NATIVE_PID=str(player.pid))
    os.chdir(TOOLS)
    runpy.run_path(str(TOOLS / 'check_hall_district_city_loop.py'), run_name='__main__')
finally:
    try: asyncio.run(run.command({'action': 'quit'}, timeout=5))
    except Exception: pass
    try: player.wait(timeout=15)
    except Exception: os.killpg(player.pid, 15)
