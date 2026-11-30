"""Run existing Mule freight, service or installed checks with real frame-aware X11 input."""
import hashlib
import inspect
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
from population import observe
from driving import WalkingPaceDriver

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

def extend_observation(function, changes):
    name=function.__name__
    source=inspect.getsource(function)
    for original, replacement in changes:
        if source.count(original)!=1:
            raise AssertionError(f"Underlying {name} observation code changed")
        source=source.replace(original,replacement)
    exec(compile(source,str(HERE/name),"exec"),mule.__dict__)

# Only the wall-clock observation periods and inclusion of a real sample already
# returned by wait_for differ here. Actual accepted contacts, movement and
# time-tagged samples are evaluated by the original assertions.
extend_observation(mule.wait_for,[('end = time.monotonic()+timeout','end = time.monotonic()+timeout*4')])
extend_observation(mule.cargo_interact,[('deadline=time.monotonic()+8','deadline=time.monotonic()+40')])
extend_observation(mule.walk_to,[('end=time.monotonic()+8','end=time.monotonic()+40')])
extend_observation(mule.enter_vehicle,[
    ('history=[]','history=[entered["vehicle"]["driver"]]'),
    ('time.monotonic()-start<5','time.monotonic()-start<35')])
extend_observation(mule.exit_vehicle,[('deadline=time.monotonic()+5','deadline=time.monotonic()+35')])
# Only replace which physical keys the feedback controller chooses between
# observations. Keep the helper's original sampled wheel/contact/body checks,
# 65-degree heading envelope, near-target brake, arrival distance, and stop.
original_drive = inspect.getsource(mule.drive_to)
key_block = original_drive[original_drive.index("            speed=abs(v['speedMps'])"):original_drive.index("            controls(keys);")]
mule.WalkingPaceDriver = WalkingPaceDriver
def save_key_trace(samples):
    if samples:
        with (suite.OUT/"mule-physical-key-trace.jsonl").open("a") as stream:
            stream.write(json.dumps(samples)+"\n")
mule.save_key_trace = save_key_trace
extend_observation(mule.drive_to,[
    ("    qa.release_all();qa.focus()", "    pilot=WalkingPaceDriver()\n    qa.release_all();qa.focus()"),
    ('time.monotonic()-started < timeout','time.monotonic()-started < timeout*4'),
    ('time.monotonic()-last_progress > 8','time.monotonic()-last_progress > 32'),
    ('progress for eight seconds','progress for 32 wall seconds on the software renderer'),
    (key_block,"            keys=pilot.update(state,target,reverse)\n"),
    ("    finally:qa.release_all()", "    finally:\n        qa.release_all()\n        save_key_trace(pilot.samples)")])


qa.launch=launch
qa.wait_menu=wait_menu
qa.capture=capture
install_inputs(qa, lambda: None)
suite.report["nativeAdapter"]=str(HERE)
suite.report["underlyingSources"]=sources
runpy.run_path(str(script),run_name="__main__")
