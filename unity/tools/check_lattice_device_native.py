#!/usr/bin/env python3
"""Exercise the Lattice on the private native development player.

Use the programme native_check.sh runner. The bridge only observes state, sets
review camera/location, profiles and inflicts the repeatable test wound.
"""
import json
import os
import statistics
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "unity/evidence/gameplay-v2/20260930-reqa2"))
import qa  # noqa: E402

OUT = Path(os.environ["ATHEN_OUT"]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
REPORT = {"checks": [], "captures": [], "passed": False}


def check(name, condition, details=None, *, fatal=True):
    REPORT["checks"].append({"name": name, "passed": bool(condition), "details": details})
    print(("PASS " if condition else "FAIL ") + name, flush=True)
    if not condition and fatal:
        raise AssertionError((name, details))


def state():
    return qa.snap()["session"]["state"]


def device():
    return qa.snap().get("lattice") or {}


def wrist():
    return device().get("wrist") or {}


def visible(name):
    return (qa.el(qa.ui(), name) or {}).get("visible", False)


def click(name, scroll=None):
    for _ in range(12):
        layout = qa.ui()
        element = qa.el(layout, name)
        assert element and element["visible"] and element["enabled"], (name, element)
        x, y, width, height = element["bounds"]
        centre_x, centre_y = x + width * .5, y + height * .5
        sx, sy = layout["width"] / 1920, layout["height"] / 1080
        ancestors = (scroll, "character-scroll", "modal-scroll") if scroll else ()
        scrolled = False
        for ancestor in ancestors:
            viewport = qa.el(layout, ancestor)
            if viewport is None:
                continue
            vx, vy, vw, vh = viewport["bounds"]
            if not vy + 4 <= centre_y <= vy + vh - 4:
                mouse_x = vx + 9 if ancestor != scroll else vx + vw * .5
                qa.click_at(mouse_x * sx, (vy + vh * .5) * sy, 4 if centre_y < vy else 5)
                scrolled = True
                break
        if scrolled:
            continue
        qa.click_at(centre_x * sx, centre_y * sy)
        return
    raise AssertionError(f"Could not scroll {name} into view")


def capture(name):
    REPORT["captures"].append(qa.capture(name, layout=False))


def fast_capture(name):
    qa.cmd("capture", name=name, settle=0)
    REPORT["captures"].append({"name": name})


def wait_state(name):
    qa.wait(lambda: state() == name, 8, step=.05, what=name)


def start(run, save, boot=True):
    save.mkdir(parents=True, exist_ok=True)
    qa.launch(OUT / run, save_dir=save, extra=("--athen-lattice-boot",) if boot else ())
    qa.wait_menu()


def module_action(module):
    click("lattice-action-" + module)


def open_device():
    qa.tap("F1", settle=.15)
    wait_state("Lattice")


def close_device():
    qa.tap("Escape", settle=.2)
    wait_state("Play")


def save_data(folder):
    qa.cmd("dev.ui.save")
    return json.loads((folder / "ward-save.json").read_text())


def initial_boot():
    folder = OUT / "fresh-save"
    start("fresh", folder)
    qa.tap("Return", settle=.12)
    wait_state("LatticeBoot")
    check("fresh game enters optical boot", visible("lattice-boot-overlay"))
    time.sleep(2.2)
    fast_capture("01-optical-boot")
    before = qa.pos()
    qa.tap("F1", settle=.12)
    wait_state("Play")
    check("skip key does not open the device or move the player", qa.dist_xz(qa.pos(), before) < .025, qa.pos())
    fresh = save_data(folder)
    check("new game persists first boot", fresh["lattice"]["bootSeen"])
    check("fresh core occupies all three slots", {
        row["slot"] for row in fresh["character"]["equipped"]
    } >= {"implant_head", "implant_eye", "implant_wrist"})
    check("starter keeps baseline HUD and leaves minimap offline", device().get("max") == 6 and not device().get("minimap"), device())
    capture("02-baseline-hud")
    qa.cmd("cameraBoom", boom=0)
    qa.wait(lambda: qa.snap()["camera"]["firstPerson"], 4, what="fresh first person")
    if wrist():
        check("starter wrists use the bare-arm fit", wrist()["armourFit"] == 0, wrist())
    wrist_check("02-first-person-bare-wrist", True)
    qa.stop()

    start("fresh-continue", folder)
    qa.tap("Return", settle=.2)
    wait_state("Play")
    check("Continue bypasses first boot", not visible("lattice-boot-overlay"))
    qa.stop()


def fixture(folder):
    folder.mkdir(parents=True, exist_ok=True)
    slots = {
        "storage": "field_backpack", "belt": "webbing_belt", "sling": "rifle_sling",
        "secondary": "scrap_pistol", "primary": "field_rifle",
        "implant_head": "targeting_implant_mk1", "implant_eye": "optic_suite_mk1",
        "armour_arms": "field_armguards", "armour_hands": "field_gloves",
    }
    data = {
        "version": 4, "savedUtc": "2026-11-24T10:00:00Z", "build": "qa-lattice",
        "credits": 160, "items": [{"itemId": "field_toolkit", "quantity": 1}],
        "bermsStep": "Complete", "hasPistol": True,
        "orders": {"id":"order_long_arm", "completed":["order_long_arm"]},
        "city": {"visitedHill": True, "spoken": [], "flags": []},
        "character": {
            "version": 2, "level": 2,
            "skills": [{"id": "rifle", "count": 40}, {"id": "pistol", "count": 30}],
            "equipped": [{"slot": slot, "itemId": item} for slot, item in slots.items()],
            "modifications": [
                {"slot": "belt", "socketIndex": 0, "itemId": "belt_holster"},
                {"slot": "belt", "socketIndex": 1, "itemId": "belt_med_pouch"},
                {"slot": "belt", "socketIndex": 2, "itemId": "belt_cell_pouch"},
                {"slot": "implant_head", "socketIndex": 0, "itemId": "aug_cognition"},
            ],
        },
    }
    (folder / "ward-save.json").write_text(json.dumps(data, indent=2))


def get_to_tamsin():
    def coordinate(x, z):
        return 18.1-z, -9+x
    qa.goto("field_supply")
    qa.view("follow")
    inside = coordinate(-.6, -.9)
    counter = coordinate(.45, -2.7)
    qa.face(*inside)
    qa.walk_to(*inside, tol=.5)
    qa.walk_to(*counter, tol=.45)
    check("Tamsin offers the talk prompt", "Tamsin" in qa.snap()["interaction"]["prompt"])
    qa.tap("e")
    wait_state("Dialogue")
    click("choice0")
    wait_state("Shop")
    check("Field Supply trader is open", qa.snap()["interaction"]["shop"] == "Field Supply")


def shop_item(item, query, cost):
    # The displayed item name and its catalog ID differ, e.g. Cartography Mk I Chip.
    click("merchant-search")
    qa.key("Control_L", True)
    try:
        qa.tap("a", settle=.04)
    finally:
        qa.key("Control_L", False)
    for character in query:
        qa.tap("space" if character == " " else character, secs=.025, settle=.025)
    before = qa.snap()["session"]["credits"]
    click("merchant-item-" + item)
    click("merchant-trade")
    check("purchase " + item, qa.qty(item) == 1 and qa.snap()["session"]["credits"] == before-cost)


def wrist_check(name, first_person):
    assert wrist(), "The native wrist diagnostics are missing"
    qa.cmd("profileStart", settle=0)
    qa.key("F1", True)
    time.sleep(.06)
    qa.key("F1", False)
    wait_state("Lattice")
    qa.wait(lambda: wrist().get("blend", 0) >= .97, 2, step=.015, what=name + " reaches peak")
    data = wrist()
    check(name + " enters right camera ownership", data["active"] and data["firstPerson"] == first_person, data)
    fast_capture(name)
    if first_person:
        phosphor = lower_left_phosphor(qa.RUN / (name + ".png"))
        check(name + " displays the processor face at lower left",
              data["overlay"] and data["checkMounted"] and phosphor >= 100,
              {"phosphorPixels": phosphor, "wrist": data}, fatal=False)
    close_device()
    qa.wait(lambda: not wrist().get("active"), 2, step=.05, what="wrist check hands back")
    qa.cmd("profileStop", settle=0)
    frames = json.loads((qa.RUN / "profile.json").read_text())
    (OUT / (name + "-frames.json")).write_text(json.dumps(frames, indent=1))
    REPORT.setdefault("wristProfiles", {})[name] = summarize_frames(
        [frame for frame in frames if frame["state"] == "Lattice"])


def lower_left_phosphor(path):
    from PIL import Image
    for _ in range(30):
        try:
            with Image.open(path) as raw:
                width, height = raw.size
                strip = raw.convert("RGB").crop(
                    (int(width * .1), int(height * .59), int(width * .245), int(height * .9)))
                return sum(g >= 65 and g-r >= 24 and g-b >= 8
                           for r, g, b in strip.get_flattened_data())
        except (FileNotFoundError, OSError):
            time.sleep(.03)
    raise TimeoutError(f"No completed wrist capture at {path}")


def profile(label):
    qa.cmd("profileStart")
    time.sleep(2.2)
    qa.cmd("profileStop")
    rows = json.loads((qa.RUN / "profile.json").read_text())
    (OUT / (label + ".json")).write_text(json.dumps(rows, indent=1))
    return summarize_frames(rows)


def summarize_frames(rows):
    if not rows:
        return {"frames": 0}
    frame_times = sorted(row["dt"] * 1000 for row in rows)
    return {
        "frames": len(rows),
        "medianFrameMs": round(statistics.median(frame_times), 2),
        "p95FrameMs": round(frame_times[int(.95 * (len(rows)-1))], 2),
        "medianDraws": statistics.median(row["draws"] for row in rows),
        "peakDraws": max(row["draws"] for row in rows),
    }


def fit_buffer(install):
    open_device()
    if visible("lattice-tab-hardware"):
        click("lattice-tab-hardware")
    click("lattice-port-implant_wrist")
    wait_state("Inventory")
    click("modification-socket-0", "equipment-inspector-scroll")
    click("install-augmentation-lattice_buffer" if install else "remove-augmentation", "equipment-inspector-scroll")
    close_device()
    return device()


def hardware_capacity():
    live = fit_buffer(True)
    check("fitting the buffer adds two NCU and consumes the hardware", live["max"] == 8 and qa.qty("lattice_buffer") in (None, 0), live)
    open_device()
    if visible("lattice-tab-software"):
        click("lattice-tab-software")
    module_action("nano_overcharge")
    module_action("field_scan_ping")
    click("lattice-bind-field_scan_ping")
    click("lattice-hotbar-7")
    check("scan and repair can both load at the expanded budget", device()["used"] == 8)
    close_device()
    live = fit_buffer(False)
    check("removing the buffer suspends lowest-priority Repair while leaving Cartography",
          live["max"] == 6 and live["used"] == 6 and live["minimap"] and qa.qty("lattice_buffer") == 1, live)
    qa.tap("5")
    check("the saved hotbar binding reports suspension", "more capacity" in qa.snap()["session"]["notice"])
    live = fit_buffer(True)
    check("refitting the buffer automatically resumes requested Repair", live["max"] == 8 and live["used"] == 8, live)


def progression():
    folder = OUT / "legacy-save"
    fixture(folder)
    start("legacy", folder)
    qa.tap("Return")
    wait_state("Play")
    migrated = save_data(folder)
    equipped = {row["slot"]: row["itemId"] for row in migrated["character"]["equipped"]}
    check("legacy Continue keeps head and eye implants and fills the wrist",
          equipped["implant_head"] == "targeting_implant_mk1"
          and equipped["implant_eye"] == "optic_suite_mk1"
          and equipped["implant_wrist"] == "lattice_wrist_processor")
    check("legacy Continue preserves the fitted optic-link augmentation",
          {"slot": "implant_head", "socketIndex": 0, "itemId": "aug_cognition"} in migrated["character"]["modifications"])
    qa.cmd("timeSet", hour=13)
    qa.cmd("timePause", paused=True)
    get_to_tamsin()
    shop_item("cartography_chip_mk1", "cartography", 16)
    shop_item("nano_repair_chip", "nano repair", 32)
    shop_item("field_scan_chip", "field scan ping", 25)
    shop_item("lattice_buffer", "neural buffer", 34)
    capture("03-field-supply-chips")
    qa.tap("Escape")
    wait_state("Play")
    qa.goto("hill_tree")
    qa.view("follow")
    qa.cmd("cameraBoom", boom=1.6)
    if wrist():
        check("processor model is mounted on all three left forearms",
              all(wrist()[key] for key in ("bodyMounted", "pistolMounted", "rifleMounted")), wrist())
    REPORT["idleThirdPerson"] = profile("idle-third-person")
    wrist_check("04-third-person-wrist", False)

    open_device()
    starter_budget = device()["used"]
    check("legacy Continue starts with EMP and Overcharge loaded", starter_budget == 2, device(), fatal=False)
    if starter_budget == 0:
        # Preserve the rest of the native evidence on a candidate with this migration defect.
        module_action("emp_pulse")
        module_action("nano_overcharge")
    module_action("cartography_mk1")
    check("physical chip consumed on installation", qa.qty("cartography_chip_mk1") in (None, 0))
    if device():
        check("installed Cartography waits for enable", device()["minimap"] is False)
    module_action("cartography_mk1")
    if device():
        check("Cartography goes online and reserves two NCU", device()["minimap"] and device()["used"] == 4, device())
    module_action("nano_repair")
    module_action("nano_repair")
    click("lattice-bind-nano_repair")
    click("lattice-hotbar-5")
    module_action("field_scan_ping")
    module_action("field_scan_ping")
    if device():
        check("insufficient scan capacity leaves earlier allocation intact", device()["used"] == 6, device())
    capture("05-capacity-and-program")
    close_device()
    qa.cmd("damage", amount=38)
    vitality = qa.snap()["combat"]["health"]
    charge = qa.snap()["combat"]["Nano"]
    qa.tap("5")
    combat = qa.snap()["combat"]
    check("Nano Repair spends nano and heals through its assigned hotkey",
          combat["health"] > vitality + 20 and combat["Nano"] < charge, combat)
    qa.tap("5")
    check("the immediate retry is refused on cooldown", "Cooling down" in qa.snap()["session"]["notice"])
    scan_loaded = False
    if device():
        try:
            hardware_capacity()
            scan_loaded = True
            charge = qa.snap()["combat"]["Nano"]
            qa.tap("7")
            after = qa.snap()
            scanned = save_data(folder)["lattice"]["scannedIds"]
            check("Scan without a machine consumes no charge and adds no machine record",
                  after["combat"]["Nano"] >= charge-.1 and not any(record.startswith("scan:") for record in scanned),
                  {"before": charge, "after": after["combat"]["Nano"], "notice": after["session"]["notice"], "records": scanned})
        except (AssertionError, TimeoutError):
            check("hardware and program capacity journey", False, traceback.format_exc(), fatal=False)
            for _ in range(3):
                if state() == "Play":
                    break
                qa.tap("Escape")
            wait_state("Play")

    qa.cmd("cameraBoom", boom=0)
    qa.wait(lambda: qa.snap()["camera"]["firstPerson"], 4, what="first person")
    if wrist():
        check("unarmed idle does not run the URP overlay camera", not wrist()["overlay"], wrist())
    REPORT["idle"] = profile("idle-first-person")
    if wrist():
        check("bracers use the adjusted processor fit", wrist()["armourFit"] == 2, wrist())
    wrist_check("06-first-person-guards", True)

    qa.goto("checkpoint_range_reset")
    qa.view("follow")
    qa.cmd("cameraBoom", boom=0)
    qa.tap("g", settle=.25)
    qa.wait(lambda: "Pick up your pack" in qa.snap()["interaction"]["prompt"], 3, what="set-down pack prompt")
    check("Pack sets down without affecting the installed wrist processor", wrist()["bodyMounted"], wrist())
    qa.tap("g", settle=.25)
    for label, slot, visible_key in (("pistol", "2", "viewModelVisible"), ("rifle", "1", "rifleViewModelVisible")):
        qa.tap(slot, settle=.5)
        qa.wait(lambda: qa.snap()["combat"][visible_key], 4, what=label + " view model")
        if wrist():
            check(label + " view model carries the wearable", wrist()[label], wrist())
        wrist_check("07-" + label + "-handoff", True)
        qa.wait(lambda: qa.snap()["combat"][visible_key], 4, what=label + " resumes")
        check(label + " resumes its weapon overlay after the wrist check",
              qa.snap()["combat"][visible_key] and wrist()[label] and not wrist()["firstPerson"])
        capture("07-" + label + "-resumed")
        qa.tap(slot, settle=.5)

    if scan_loaded:
        qa.goto("nextlevel_ironclad_camp")
        qa.view("follow")
        qa.wait(lambda: any(enemy.get("alive") and qa.dist_xz(qa.pos(), enemy["position"]) < 28
                            for enemy in qa.snap()["combat"].get("enemies", [])),
                6, what="live machine in field scan range")
        charge = qa.snap()["combat"]["Nano"]
        qa.tap("7")
        check("Field Scan debits charge when a machine is in range", qa.snap()["combat"]["Nano"] <= charge - 10)

    persisted = save_data(folder)
    if scan_loaded:
        check("Field Scan records a persistent machine profile",
              any(record.startswith("scan:") for record in persisted["lattice"]["scannedIds"]))
    check("save retains typed program binding and active Cartography",
          any(row.get("slot") == 5 and row.get("programId") == "nano_repair" for row in persisted["hotbar"])
          and "cartography_mk1" in persisted["lattice"]["activeModules"], persisted["lattice"])
    qa.stop()

    start("progression-continue", folder)
    qa.tap("Return")
    wait_state("Play")
    check("Continue keeps Cartography active and skips boot", not visible("lattice-boot-overlay") and (not device() or device()["minimap"]))
    capture("08-continue")
    qa.stop()


def reduced_motion():
    folder = OUT / "reduced-save"
    start("reduced", folder)
    click("startup-settings")
    wait_state("Settings")
    click("settings-reduced-motion")
    qa.tap("Escape")
    wait_state("MainMenu")
    qa.tap("Return", secs=.07, settle=.1)
    wait_state("LatticeBoot")
    layout = qa.ui()
    full_log = next((e["text"] for e in layout["elements"] if (e.get("text") or "").startswith("OPTICAL INTERFACE")), "")
    check("Reduced Motion immediately displays the complete boot log", "LATTICE ONLINE" in full_log)
    fast_capture("09-reduced-motion-boot")
    wait_state("Play")
    qa.cmd("cameraBoom", boom=0)
    open_device()
    if wrist():
        check("Reduced Motion skips wrist pose and overlay", not wrist()["active"] and not wrist()["overlay"], wrist())
    close_device()
    qa.stop()


PHASES = {"boot": initial_boot, "progression": progression, "reduced": reduced_motion}
selected = os.environ.get("ATHEN_LATTICE_QA_PHASES", ",".join(PHASES)).split(",")
REPORT["phases"] = {}
for phase in selected:
    try:
        PHASES[phase]()
        REPORT["phases"][phase] = "passed"
    except Exception:
        REPORT["phases"][phase] = traceback.format_exc()
        print("FAIL " + phase + "\n" + REPORT["phases"][phase], flush=True)
    finally:
        qa.stop()
        (OUT / "report.json").write_text(json.dumps(REPORT, indent=2))

REPORT["passed"] = (all(value == "passed" for value in REPORT["phases"].values())
                    and all(row["passed"] for row in REPORT["checks"]))
(OUT / "report.json").write_text(json.dumps(REPORT, indent=2))
if REPORT["passed"]:
    print(f'PASS Lattice acceptance {len(REPORT["checks"])} checks passed', flush=True)
else:
    sys.exit(1)
