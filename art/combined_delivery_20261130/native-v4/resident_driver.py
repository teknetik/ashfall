"""Run existing Mule freight, service or installed checks with real frame-aware X11 input."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path("/home/teknetik/code/ao2")
script = Path(os.environ["ATHEN_TEST_SCRIPT"]).resolve()
sys.argv[0] = str(script)
sys.path[:0] = [str(HERE), str(script.parent), str(ROOT/"unity/tools")]
import check_karaveen_vehicle as mule
import interface_qa as interface
from actual_window_capture import capture_window
from inputs import install_inputs

qa, suite = interface.qa, interface.S
interface.PARK_PIXEL = (635,180)
sources = json.loads((HERE/"baseline-sources.json").read_text())
for name, expected in sources.items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=expected:
        raise RuntimeError("Underlying native test has changed: "+name)

original_launch = qa.launch
def launch(*args, **kwargs):
    video = dict(kwargs.pop("video",None) or {})
    video.update(width=640,height=360,windowMode=0,renderPercent=50,shadows=0,
                 antiAliasing=1,textureLimit=2,postProcessing=False,vSync=False)
    return original_launch(*args,video=video,**kwargs)

def wait_menu(timeout=210):
    def ready():
        if not qa.alive():
            raise RuntimeError("Player exited before menu")
        return qa.state()=="MainMenu"
    qa.wait(ready, timeout, what="software-rendered main menu")
    qa.focus()
    qa.cmd("setActive",prefix="Texture streaming probe",active=False)
    qa.cmd("settingsSnapshot")
    env=qa.read("environment.json")
    settings=qa.read("settings.json")
    video=settings["video"]
    if "llvmpipe" not in env["gpu"].lower() or env["api"]!="OpenGLCore":
        raise AssertionError(env)
    if (env["width"],env["height"],video["antiAliasing"],video["renderPercent"],video["textureLimit"],
        settings["shadowDistance"],settings["msaa"]) != (640,360,1,50,2,0,1):
        raise AssertionError(settings)
    suite.report["environment"]=env
    suite.report["softwareSettings"]=settings
    suite.save_report()

def capture(name, layout=True):
    if layout:
        (qa.RUN/(name+"-layout.json")).write_text(json.dumps(qa.ui(),indent=2)+"\n")
    qa.settle_frames(2,timeout=90)
    return capture_window(qa,qa.RUN/(name+".png"))

qa.launch=launch
qa.wait_menu=wait_menu
qa.capture=capture
install_inputs(qa, lambda: None)
suite.report["nativeAdapter"]=str(HERE)
suite.report["underlyingSources"]=sources
runpy.run_path(str(script),run_name="__main__")
