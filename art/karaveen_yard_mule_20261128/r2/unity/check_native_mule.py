"""Exercise the revised Mule in a combined Linux player using the existing private-save QA harness."""
import hashlib
import json
import math
import mmap
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "unity/tools"))

import check_karaveen_vehicle as mule
import interface_qa as interface

qa = interface.qa
suite = interface.S


def capture(vehicle_view, name):
    qa.view(vehicle_view)
    try:
        result = interface.shot(name, layout=False, vehicleView=vehicle_view)
        mule.require(bool(result), "Native screenshot of " + name, result)
    finally:
        qa.view("follow")


def exercise():
    mule.I, mule.qa, mule.S, mule.ok = interface, qa, suite, interface.ok
    # Explicit review cameras below are sufficient. The timing-sensitive cargo
    # and cockpit input helpers run without their optional multi-view recordings.
    mule.require(not mule.CAPTURE and not mule.VIDEO, "Input checks run without optional mission recordings")
    data = qa.EXE.parent / "AthenHill_Data"
    with (data / "level0").open("rb") as scene:
        suite.report["sceneSha256"] = hashlib.file_digest(scene, "sha256").hexdigest()
        with mmap.mmap(scene.fileno(), 0, access=mmap.ACCESS_READ) as level:
            for label in ("Dock Mule source visuals", "Mule source visuals", "Editable static display batches", "YM_smoked_optics"):
                name = label.encode("ascii")
                offset = level.find(struct.pack("<I", len(name)) + name)
                mule.require(offset >= 0, "Compiled level contains " + label, offset)
    interface.launch(save=interface.fixture_save())
    qa.wait_menu()
    qa.focus()
    qa.activate("continue-game")
    qa.wait(lambda: qa.state() == "Play", 60, what="Continue enters the game")
    qa.release_all()
    interface.day()
    qa.goto("km_dispatch")
    state = mule.read_state()
    mule.validate_telemetry(state)
    mule.require(state["vehicle"].get("id") == "yard_mule", "Freight mission is bound to the Yard Mule")
    capture("cam_mule_dispatch", "yard-mule-at-dispatch")
    capture("cam_mule_workers", "parked-mule-at-the-dock")

    mule.approach_station("dispatch")
    mule.interact("Take a freight run", lambda s: s["mission"]["accepted"], "Dispatch accepts a freight run")
    mule.carry_and_load()
    state = mule.read_state()
    crate = next(c for c in mule.crates(state) if c["onVehicle"])
    socket = mule.slot("cargoSockets", crate["index"], state)
    mule.require(math.dist(crate["position"], socket["position"]) < .01, "Freight case fits its bed socket", crate)
    mule.enter_vehicle()
    capture("cam_mule_dispatch", "yard-mule-with-driver-and-freight")
    mule.drive_to([80, 0, 22])
    mule.drive_to([80, 0, 12], reverse=True)
    mule.exit_vehicle()
    mule.require(mule.mission()["loadedCount"] == 1, "Freight remains secured after forward drive, reverse and exit")
    mule.require(all(row["vehicle"]["groundedWheelCount"] == 4 for row in mule.TRACE) and bool(mule.TRACE),
                 "All four tyres stay supported throughout the measured drive", len(mule.TRACE))


def run():
    try:
        exercise()
    finally:
        if mule.TRACE:
            (suite.OUT / "yard-mule-drive.json").write_text(json.dumps(mule.TRACE) + "\n")
        if mule.ANIMATION_TRACE:
            (suite.OUT / "yard-mule-contacts.json").write_text(json.dumps(mule.ANIMATION_TRACE) + "\n")
        qa.release_all()


if __name__ == "__main__":
    suite.run(run)
