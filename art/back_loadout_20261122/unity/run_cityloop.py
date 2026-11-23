"""Back loadout copy of unity/evidence/hill/20260930/run_cityloop.py using this checkout's unity/tools: launch the dev player and run check_hall_district_city_loop.py."""
import asyncio, os, runpy, sys, json
from pathlib import Path
TOOLS = Path(__file__).resolve().parents[3] / 'unity/tools'; sys.path.insert(0, str(TOOLS))
from lookbook import launch, start_play, Run, ROOT
out = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ['ATHEN_OUT']).resolve(); out.mkdir(parents=True, exist_ok=False)
player = launch(out, Path(os.environ.get('ATHEN_EXE', ROOT / 'unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64')))
(out / 'pid').write_text(str(player.pid))
run = Run(out)
asyncio.run(start_play(run, player))
os.environ['ATHEN_NATIVE_DIR'] = str(out); os.environ['ATHEN_NATIVE_PID'] = str(player.pid)
try:
    os.chdir(TOOLS)
    runpy.run_path(str(TOOLS / 'check_hall_district_city_loop.py'), run_name='__main__')
finally:
    try: asyncio.run(run.command({'action': 'quit'}, timeout=5))
    except Exception: pass
    try: player.wait(timeout=15)
    except Exception: os.killpg(player.pid, 15)
