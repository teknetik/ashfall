"""Measure Pip alongside a sprinting player on Ward's west road using real movement input."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "unity/tools"))
import interface_qa as interface

qa, out = interface.qa, interface.OUT
flags = ["robot:pip:" + stage for stage in
         ("heard", "met", "brush", "stable", "loaded", "delivered", "spindle", "repaired", "trusted")]
save = interface.fixture_save(flags=flags + ["karaveen:mule:first:paid", "journey:pip:dispatched"])
path = save / "ward-save.json"
data = json.loads(path.read_text())
# Heavy armour can suppress sprint; use the player's ordinary unencumbered pace.
data["version"] = 4
data["character"]["equipped"] = []
data["character"]["modifications"] = []
data["lattice"] = dict(bootSeen=True, unlockedModules=["pip_link"], activeModules=["pip_link"],
                       loadedPrograms=[], scannedIds=[])
data["pip"] = dict(version=1, order="Assist", chatter=0)
path.write_text(json.dumps(data))
(out / "fixture.json").write_bytes(path.read_bytes())

samples = []
def sample():
    qa.cmd("vehicleState", settle=0)
    state = qa.read("vehicle-state.json")["robotRescue"]
    if not state["linked"] or not state["walkingBesidePlayer"]:
        raise AssertionError("Pip must physically accompany the player")
    row = {k: state[k] for k in ("player", "robot", "leftKneeDegrees", "rightKneeDegrees")}
    row["playerSpeed"] = qa.snap()["player"]["speed"]
    row["gap"] = qa.dist_xz(row["player"], row["robot"])
    row["t"] = time.monotonic()
    samples.append(row)
    return row

def launch():
    run = out / "run"
    run.mkdir(parents=True)
    qa.use(run)
    video = dict(width=1920, height=1080, windowMode=0, preset=2, renderPercent=85, shadows=2,
                 antiAliasing=32, textureLimit=1, postProcessing=True, vSync=False, frameLimit=60)
    policies = {"Video": video, "Sound": dict(master=0, music=0, ambience=1, effects=1, muted=True)}
    for vendor, product in [("unknown", "unknown"), ("Free Column", "Athen Hill")]:
        folder = run / "config/unity3d" / vendor / product
        folder.mkdir(parents=True)
        prefs = "".join(f'<pref name="AthenHill.Settings.v1.QA.{key}" type="string">' +
                        base64.b64encode(json.dumps(value).encode()).decode() + "</pref>" for key,value in policies.items())
        (folder / "prefs").write_text('<unity_prefs version_major="1" version_minor="1">' + prefs + "</unity_prefs>")
    args = [str(qa.EXE), "-force-glcore", "-screen-width", "1920", "-screen-height", "1080", "-screen-fullscreen", "0",
            "-logFile", str(run / "Player.log"), "--athen-qa", str(run), "--athen-qa-background", "--athen-save-dir", str(save)]
    with (run / "stdio.log").open("w") as log:
        player = subprocess.Popen(args, env=dict(os.environ, XDG_CONFIG_HOME=str(run / "config")),
                                  stdout=log, stderr=subprocess.STDOUT)
    (run / "pid").write_text(str(player.pid))
    return player

recorder = None
player = launch()
try:
    qa.wait(lambda: qa.snap()["session"]["state"] == "MainMenu", 160, what="private main menu")
    qa.focus()
    interface.click("continue-game")
    qa.wait(lambda: qa.state() == "Play", 120)
    interface.at(13)
    qa.cmd("setActive", prefix="Texture streaming probe", active=False)
    qa.yaw(-90)
    qa.goto("journey_second_shift")
    qa.wait(lambda: qa.snap()["pip"]["available"] and qa.dist_xz(qa.snap()["pip"]["position"], qa.pos()) < 3,
            25, what="Pip alongside the player")
    qa.walk_to(-50, 2, tol=.25, timeout=20)
    qa.yaw(0)
    qa.pitch(8)
    qa.cmd("cameraBoom", boom=4.1)
    time.sleep(1)
    qa.capture("standing", layout=False)
    qa.focus()
    recorder = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "x11grab",
        "-framerate", "30", "-window_id", str(qa.window().id), "-draw_mouse", "0", "-i", ":5",
        "-an", "-vf", "scale=1280:720", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
        "-crf", "20", "-pix_fmt", "yuv420p", str(out / "pip-run.mp4")])
    qa.cmd("motionStart", settle=0)
    first = sample()
    qa.key("d", True)
    time.sleep(.65)
    qa.key("Shift_L", True)
    deadline = time.monotonic() + 18
    while time.monotonic() < deadline:
        row = sample()
        if row["player"][0] >= first["player"][0] + 21:
            break
    qa.release_all()
    qa.cmd("motionStop", settle=0)
    time.sleep(.8)
    recorder.send_signal(signal.SIGINT)
    recorder.wait(timeout=10)
    recorder = None
    speed = [s for s in samples if s["playerSpeed"] > 5.6]
    assert len(speed) >= 8, "insufficient sprint observations"
    travel = speed[-1]["player"][0] - speed[0]["player"][0]
    robot_travel = speed[-1]["robot"][0] - speed[0]["robot"][0]
    assert travel > 14 and robot_travel >= travel - 2, (travel, robot_travel)
    assert max(s["gap"] for s in speed) < 3, "formation fell behind"
    knees = [s["leftKneeDegrees"] - s["rightKneeDegrees"] for s in speed]
    assert min(knees) < -15 and max(knees) > 15, "both knees must drive in turn"
    trace = qa.read("motion.json")
    running = [s for s in trace if s["Grounded"] and s["Speed"] > 5.6 and s["clip"] == "run"]
    assert len(running) > 40, "player must actually play the grounded run clip"
    result = dict(playerRunFixedSteps=len(running), sprintSamples=len(speed), playerTravel=travel, pipTravel=robot_travel,
                  maxGap=max(s["gap"] for s in speed), kneeDifference=[min(knees), max(knees)],
                  runtimeSha256=hashlib.sha256((qa.EXE.parent / "AthenHill_Data/Managed/AthenHill.Runtime.dll").read_bytes()).hexdigest())
finally:
    (out / "samples.json").write_text(json.dumps(samples, indent=2))
    if recorder and recorder.poll() is None:
        recorder.send_signal(signal.SIGINT)
        recorder.wait(timeout=10)
    if player.poll() is None:
        qa.release_all()
        try:
            qa.cmd("quit", settle=0)
        finally:
            try:
                player.wait(timeout=30)
            except subprocess.TimeoutExpired:
                player.terminate()
                player.wait(timeout=10)
    assert player.returncode == 0, f"player exit {player.returncode}"
log = (qa.RUN / "Player.log").read_text(errors="replace")
errors = re.findall(r"^.*(?:\b[A-Za-z.]*Exception\b|Assertion failed|Shader error|Fatal error|SIGSEGV|SIGABRT|out of memory).*$", log, re.M | re.I)
assert not errors, errors
assert (out / "pip-run.mp4").stat().st_size > 10000
(out / "result.json").write_text(json.dumps(result, indent=2))
print("PASS", result)
