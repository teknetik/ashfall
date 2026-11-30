"""Run the normal vehicle test on a private Mesa display. Inputs stay keyboard-driven."""
import os
from pathlib import Path
import runpy
import sys

script = Path(os.environ["ATHEN_TEST_SCRIPT"]).resolve()
sys.argv[0] = str(script)
sys.path[:0] = [str(script.parent), "/home/teknetik/code/ao2/unity/tools"]
import interface_qa as interface

interface.PARK_PIXEL=(635,180)
os.environ.update(RH_WIDTH='640',RH_HEIGHT='360',RH_RENDER_PERCENT='50',RH_TEXTURE_LIMIT='2')
qa = interface.qa
start = qa.launch

def launch(*args, **kwargs):
    video = dict(kwargs.pop("video", None) or {})
    video.update(width=640, height=360, windowMode=0, renderPercent=50, shadows=0,
                 antiAliasing=1, textureLimit=2, postProcessing=False, vSync=False)
    return start(*args, video=video, **kwargs)

def wait_menu(timeout=210):
    def ready():
        if not qa.alive():
            raise RuntimeError("Player exited before menu")
        return qa.state() == "MainMenu"
    qa.wait(ready, timeout, what="software-rendered main menu")
    qa.focus()
    qa.cmd("setActive", prefix="Texture streaming probe", active=False)

import cpu_pacing
cpu_pacing.install(interface)
import check_road_hauler as road
cpu_pacing.attach(road)
qa.launch = launch
qa.wait_menu = wait_menu
if script.name=="check_road_hauler.py":
    road.main()
else:
    runpy.run_path(str(script), run_name="__main__")
