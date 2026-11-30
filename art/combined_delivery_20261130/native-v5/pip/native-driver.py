"""Run Pip's rescue with physical inputs on the booked private display."""
import json
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
script = here / "check_pip_rescue.py"
sys.argv[0] = str(script)
sys.path[:0] = [str(here), "/home/teknetik/code/ao2/unity/tools"]

# Import the case's driving adapter before interface_qa adds its own search paths.
import check_karaveen_vehicle as mule
import interface_qa as interface
from actual_window_capture import capture_window
from software_inputs import install_inputs

assert Path(mule.__file__).resolve() == here / "check_karaveen_vehicle.py"
interface.PARK_PIXEL = (635, 180)
qa = interface.qa
original_launch = qa.launch


def launch(*args, **kwargs):
    video = dict(kwargs.pop("video", None) or {})
    video.update(width=640, height=360, windowMode=0, renderPercent=50, shadows=0,
                 antiAliasing=1, textureLimit=2, postProcessing=False, vSync=False)
    return original_launch(*args, video=video, **kwargs)


def wait_menu(timeout=210):
    def ready():
        if not qa.alive():
            raise RuntimeError("Player exited before menu")
        return qa.state() == "MainMenu"
    qa.wait(ready, timeout, what="software-rendered main menu")
    qa.focus()
    qa.cmd("setActive", prefix="Texture streaming probe", active=False)
    qa.cmd("settingsSnapshot")
    env, settings = qa.read("environment.json"), qa.read("settings.json")
    video = settings["video"]
    record = dict(run=qa.RUN.name, playerPid=qa.pid(), environment=env, settings=settings,
                  scope=Path("/proc/self/cgroup").read_text().strip(),
                  coverage="Rescue interactions and movement at private software-renderer settings")
    interface.S.report.setdefault("nativeLaunches", []).append(record)
    interface.S.save_report()
    if "llvmpipe" not in env["gpu"].lower() or env["api"] != "OpenGLCore":
        raise AssertionError(f"Unexpected Unity renderer: {env}")
    observed = (env["width"], env["height"], video["renderPercent"], video["textureLimit"],
                video["antiAliasing"], video["shadows"], video["postProcessing"],
                settings["renderScale"], settings["textureLimit"], settings["shadowDistance"],
                settings["msaa"], settings["postProcessing"])
    if observed != (640, 360, 50, 2, 1, 0, False, .5, 2, 0, 1, False):
        raise AssertionError(f"Unexpected Unity video profile: {observed}")


def continue_game():
    qa.wait_menu()
    qa.focus()
    qa.activate("continue-game")
    qa.wait(lambda: qa.state() == "Play", 180, what="Play after Continue")
    qa.release_all()
    qa.PARK = interface.PARK_PIXEL


def capture(name, layout=True):
    if layout:
        (qa.RUN / (name + "-layout.json")).write_text(json.dumps(qa.ui(), indent=2) + "\n")
    qa.settle_frames(2, timeout=90)
    evidence = capture_window(qa, qa.RUN / (name + ".png"))
    interface.S.report.setdefault("windowCaptures", []).append(dict(evidence, playerPid=qa.pid()))
    interface.S.save_report()
    return evidence


install_inputs(qa, lambda: None)
interface.start = continue_game
qa.launch = launch
qa.wait_menu = wait_menu
qa.capture = capture
runpy.run_path(str(script), run_name="__main__")
