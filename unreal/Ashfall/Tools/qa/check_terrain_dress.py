"""Ashfall Unreal: Visual & Grounding QA for `terrain-dress` (Ward edges + Outer Berms biomes).

Captures 1920x1080 daytime (14:00) and golden-hour (17:30) views across:
  - Mechanic / East Gate Garage yard edges & Wash Gantry / apron transitions
  - Works outer perimeter yard & graded tracks
  - Growers / Garden terraced beds, irrigation runnels, flagstones & crevice herbs
  - Outer Berms West Gate approach, mid-bowl hills/ridges, Waystation & rocky outcrops

Also runs real-input walks in Mechanic yard, Growers, and Outer Berms and verifies zero
material/cook errors in game.log.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_native_check.sh terrain-visuals unreal/Ashfall/Tools/qa/check_terrain_dress.py ashfall
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, wait, capture, good_image, release_all, teleport, hold_sample  # noqa: E402

OUT = L.OUT
report = L.report
report["check"] = "terrain_dress"


def _snap_view(tag: str, x: float, y: float, z: float, yaw: float, pitch: float, hour: float):
    cmd("timeSet", hour=hour)
    cmd("timePause", paused=True)
    teleport(x, y, z, yaw)
    cmd("cameraYaw", yaw=yaw)
    cmd("cameraPitch", pitch=pitch)
    time.sleep(0.9)
    shot = capture(tag)
    report["captures"].append(shot)
    ok(good_image(shot), f"captured valid frame {tag}", shot)


def _walk_check(label: str, x: float, y: float, z: float, yaw: float, secs: float = 3.0):
    teleport(x, y, z, yaw)
    time.sleep(0.4)
    L.settle_ground(4)
    start_pos = L.pos()
    smp = hold_sample("w", secs)
    end_pos = L.pos()
    moved = L.horiz(start_pos, end_pos)
    min_y = min(p["player"]["position"][1] for _, p in smp)
    grounded_end = snap().get("player", {}).get("grounded", False)
    ok(
        moved > 1.2 and min_y > -8.0 and grounded_end,
        f"real-input walk in {label} stays grounded & unobstructed (moved={moved:.2f}m, minY={min_y:.2f}m)",
        {"from": start_pos, "to": end_pos, "moved_m": round(moved, 2), "minY": round(min_y, 2)},
    )


def main():
    for n in ["command.json", "ack.json", "snapshot.json", "environment.json", "ui-layout.json"]:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler()
    vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER="dummy", SDL_AUDIODRIVER="dummy")
    args = [L.EXE, f"-athen-qa={OUT}", "-athen-new-game", "-windowed", "-ResX=1920", "-ResY=1080", f"-abslog={OUT / 'game.log'}"]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / "stdout.log", "w"), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report["captures"] = []

    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit(f"game exited during start: rc={L.PROC.returncode}")
            s = snap()
            return s if s.get("player") and s["frame"] > 60 and s.get("qa", {}).get("shaderJobs", 0) == 0 else None

        s = wait(started, L.START_TIMEOUT, step=1, what="first snapshot")
        ok(s is not None, "game starts cleanly for terrain_dress visual QA")
        if s is None:
            return
        time.sleep(2.5)
        release_all()

        # 1. Mechanic / East Gate Garage yard & apron edges (day + golden hour)
        _snap_view("01-mechanic-yard-day", 66.2, 0.25, -12.5, 275.0, -10.0, 14.0)
        _snap_view("02-mechanic-yard-golden", 68.5, 0.25, -10.0, 285.0, -10.0, 16.5)

        # 2. Works / Freight outer yard edge (open Works yard looking down tracks & swells)
        _snap_view("03-works-edge", 94.0, 0.25, -33.0, 110.0, -12.0, 14.5)

        # 3. Growers / Garden terraced beds, runnels, flagstones & herbs (day + golden hour)
        _snap_view("04-growers-garden-day", 33.5, 0.25, 61.5, 62.0, -12.0, 14.0)
        _snap_view("05-growers-garden-golden", 43.0, 0.25, 61.5, 288.0, -11.0, 16.8)

        # 4. Outer Berms West Gate / Long Gate approach
        _snap_view("06-berms-long-gate", -82.0, 2.0, 3.0, 270.0, -8.0, 14.0)

        # 5. Outer Berms mid-bowl hills, ridges, arroyo wash & desert foliage
        _snap_view("07-berms-mid-bowl", -185.0, 3.0, 18.0, 255.0, -9.0, 14.5)
        _snap_view("08-berms-waystation", -246.0, 3.0, 48.0, 285.0, -9.0, 17.3)
        _snap_view("09-berms-ridge-foliage", -328.0, 3.5, -34.0, 240.0, -10.0, 16.8)

        # 6. Real-input grounding walks
        _walk_check("Mechanic Yard", 74.0, 0.2, -18.0, 270.0, secs=2.5)
        _walk_check("Growers Garden", 16.0, 0.2, 54.0, 270.0, secs=3.0)
        _walk_check("Outer Berms", -155.0, 2.0, 22.0, 265.0, secs=3.5)
        _walk_check("Berms Hill Clip Spot", -110.9, 6.0, 36.4, 240.0, secs=3.5)

        # 7. Check game.log for missing material / usage flag errors or player stuck events
        log_path = OUT / "game.log"
        log_txt = log_path.read_text(errors="ignore") if log_path.exists() else ""
        bad_lines = [ln for ln in log_txt.splitlines() if "Default Material" in ln or "missing usage flag" in ln or ("M_WardTerrainDress" in ln and "Error" in ln)]
        ok(len(bad_lines) == 0, "zero material/usage-flag errors in game.log", bad_lines[:5])
        stuck_lines = [ln for ln in log_txt.splitlines() if "AshfallCharacter" in ln and "is stuck and failed to move" in ln]
        ok(len(stuck_lines) == 0, "zero AshfallCharacter stuck events in game.log", stuck_lines[:5])

    finally:
        vram.stop = True
        try:
            L.PROC.terminate()
            L.PROC.wait(timeout=15)
        except Exception:
            L.PROC.kill()
        delta_mib = (vram.peak - vram.base) if vram.peak > 0 and vram.base > 0 else -1
        report["measure"]["vramPeakMiB"] = vram.peak
        report["measure"]["vramDeltaMiB"] = delta_mib
        (OUT / "report.json").write_text(__import__("json").dumps(report, indent=2))
        failed = sum(1 for c in report["checks"] if not c["passed"])
        print(f"TERRAIN DRESS QA SUMMARY: {len(report['checks']) - failed}/{len(report['checks'])} passed, VRAM totalPeak={vram.peak} MiB, vramDelta={delta_mib} MiB")
    if len(report["checks"]) == 0 or sum(1 for c in report["checks"] if not c["passed"]) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
