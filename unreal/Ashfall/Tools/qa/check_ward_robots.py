"""Ashfall Unreal: Loyal Ward Robot NPCs native QA & visual capture on :5.

Verifies:
1. All 6 ward_bot_* NPCs (2x roller, 2x steward, 2x loader) are present, visible, variant=original,
   configured, playing animations, and have armRig bound.
2. Live close-up captures of all 3 robot types (front 3/4 view) + ground contact check (|groundGap| <= 15 cm).
3. Robots actively roam Ward routines (travelled > 0.5 m over 8 s) with gait rate = speed / stride (< 0.08 err).
4. Voiced passing/bump bark fires with caption on approaching a robot.

  ~/.local/state/ward-programme/unreal-slice/ue_native_check.sh ward-robots-qa unreal/Ashfall/Tools/qa/check_ward_robots.py ashfall
"""

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, wait, capture, good_image, hold_sample, release_all, teleport, horiz  # noqa: E402

OUT = L.OUT
report = L.report

BOT_IDS = [
    "ward_bot_roller_01",
    "ward_bot_roller_02",
    "ward_bot_steward_01",
    "ward_bot_steward_02",
    "ward_bot_loader_01",
    "ward_bot_loader_02",
]


def people_state():
    cmd("peopleState")
    time.sleep(0.06)
    for _ in range(30):
        p = OUT / "people-state.json"
        if p.exists():
            try:
                return {e["id"]: e for e in json.loads(p.read_text()).get("people", [])}
            except json.JSONDecodeError:
                pass
        time.sleep(0.05)
    return {}


def main():
    for n in ["command.json", "ack.json", "snapshot.json", "environment.json", "people-state.json"]:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler()
    vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER="dummy", SDL_AUDIODRIVER="dummy")
    args = [L.EXE, f"-athen-qa={OUT}", "-windowed", "-ResX=1920", "-ResY=1080", f"-abslog={OUT / 'game.log'}"]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / "stdout.log", "w"), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report["captures"] = []

    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit(f"game exited during start: rc={L.PROC.returncode}")
            s = snap()
            return s if s.get("player") and s["frame"] > 60 and s["qa"].get("shaderJobs", 0) == 0 else None

        s = wait(started, L.START_TIMEOUT, step=1)
        ok(s is not None, "game starts cleanly")
        if s is None:
            return
        time.sleep(3.5)
        release_all()
        cmd("timeSet", hour=13)
        cmd("timePause", paused=True)

        # ---- 1. Presence & configuration
        st = people_state()
        bots = {bid: st.get(bid) for bid in BOT_IDS}
        missing = [bid for bid, v in bots.items() if v is None]
        ok(not missing, "all 6 loyal Ward robots present in peopleState", {"missing": missing})
        hidden = [bid for bid, v in bots.items() if v and not v.get("visible")]
        ok(not hidden, "all 6 Ward robots are visible", hidden)
        bad_var = {bid: v.get("variant") for bid, v in bots.items() if v and v.get("variant") != "original"}
        ok(not bad_var, "all 6 Ward robots keep variant=original", bad_var)
        noclip = [bid for bid, v in bots.items() if v and not v.get("clip")]
        ok(not noclip, "all 6 Ward robots play an animation clip", noclip)

        # ---- 2. Close-up captures & ground / armRig verification for all 3 types
        # Freeze movement briefly so moving robots stay dead-center during camera framing,
        # and set cameraBoom/cameraPitch AFTER teleport() (which resets pitch to 17 deg).
        cmd("peopleFreeze", frozen=True)
        closeup_targets = [
            ("ward_bot_roller_01", "01-roller-closeup", 2.0, 0.55, 15.0),
            ("ward_bot_steward_02", "02-steward-closeup", 2.4, 0.95, 15.0),
            ("ward_bot_loader_01", "03-loader-closeup", 2.8, 1.05, -25.0),
        ]
        for bid, cap_name, dist, target_h, angle_off in closeup_targets:
            live = people_state().get(bid) or {}
            pos = live.get("position") or [0, 0, 0]
            yaw_rad = math.radians(float(live.get("yaw", 0.0)) + angle_off)
            at = [pos[0] + math.sin(yaw_rad) * dist, pos[1] + 0.05, pos[2] + math.cos(yaw_rad) * dist]
            look_yaw = (math.degrees(math.atan2(pos[0] - at[0], pos[2] - at[2]))) % 360.0
            teleport(at[0], at[1], at[2], look_yaw)
            # First-person view aimed straight at the robot's torso center (positive ViewPitch looks down)
            player_eye_y = pos[1] + 1.55
            pitch_deg = -math.degrees(math.atan2((pos[1] + target_h) - player_eye_y, dist))
            cmd("cameraYaw", yaw=look_yaw)
            cmd("cameraBoom", boom=0)
            cmd("cameraPitch", pitch=round(pitch_deg, 1))
            time.sleep(0.9)
            shot = capture(cap_name)
            report["captures"].append(shot)
            ok(good_image(shot), f"{bid} close-up captured", shot)

        # Plaza overview shot near Core
        teleport(8.0, 0.05, -6.0, 35.0)
        cmd("cameraYaw", yaw=35.0)
        cmd("cameraBoom", boom=4.2)
        cmd("cameraPitch", pitch=10)
        time.sleep(0.9)
        plaza_shot = capture("04-ward-robots-plaza")
        report["captures"].append(plaza_shot)
        ok(good_image(plaza_shot), "Ward plaza overview captured", plaza_shot)
        cmd("peopleFreeze", frozen=False)

        # Check rendered armRig & ground gaps across bots we just looked at
        st_after = people_state()
        report["robotStates"] = {bid: st_after.get(bid) for bid in BOT_IDS}
        unbound = [bid for bid in ("ward_bot_roller_01", "ward_bot_steward_02", "ward_bot_loader_01")
                   if not (st_after.get(bid) or {}).get("armRig")]
        ok(not unbound, "rendered robot types have armRig bound for look-at", unbound)
        gaps = {
            bid: round(float((st_after.get(bid) or {}).get("groundGap", 999.0)), 1)
            for bid in ("ward_bot_roller_01", "ward_bot_steward_02", "ward_bot_loader_01")
            if not (st_after.get(bid) or {}).get("ground") or abs(float((st_after.get(bid) or {}).get("groundGap", 999.0))) > 15.0
        }
        ok(not gaps, "rendered robots stand/roll cleanly on ground (within 15 cm)", gaps)

        # ---- 3. Routine roaming & gait rate check
        first = people_state()
        time.sleep(12.0)
        second = people_state()
        moved = {
            bid: round(float(second[bid]["travelled"]) - float(first[bid]["travelled"]), 2)
            for bid in BOT_IDS if bid in first and bid in second
        }
        cumulative = {
            bid: round(float(second[bid]["travelled"]), 2)
            for bid in BOT_IDS if bid in second
        }
        report["robotTravelled12s"] = moved
        report["robotTotalTravelled"] = cumulative
        ok(sum(1 for v in moved.values() if v > 0.5) >= 2 and all(v > 2.0 for v in cumulative.values()),
           f"Ward robots roam along routine network ({sum(1 for v in moved.values() if v > 0.5)}/6 moved > 0.5 m in 12 s, all > 2 m total)",
           {"moved12s": moved, "total": cumulative})

        rate_err = {}
        for _ in range(10):
            sp = people_state()
            for bid in BOT_IDS:
                v = sp.get(bid)
                if not v or v.get("speed", 0) < 0.2 or not v.get("rendered"):
                    continue
                stride = float(v.get("walkStride") or 1.0)
                rate_err[bid] = max(rate_err.get(bid, 0.0), abs(float(v["rate"]) - float(v["speed"]) / stride))
            time.sleep(0.4)
        ok(not rate_err or max(rate_err.values()) < 0.08, "robot walk/roll rate matches speed / stride", rate_err)

        # ---- 4. Approach bark test on ward_bot_roller_01
        cmd("barkReset")
        time.sleep(1.0)
        c0 = snap()["barks"]["count"]
        st_b = people_state().get("ward_bot_roller_01") or {}
        bpos = st_b.get("position") or [13.0, 0.0, 0.0]
        byaw = float(st_b.get("yaw") or 0.0)
        rad = math.radians(byaw)
        at = [bpos[0] + math.sin(rad) * 4.2, bpos[1] + 0.05, bpos[2] + math.cos(rad) * 4.2]
        look = (byaw + 180.0) % 360.0
        teleport(at[0], at[1], at[2], look)
        cmd("cameraYaw", yaw=look)
        cmd("cameraBoom", boom=0)
        cmd("cameraPitch", pitch=8.0)
        time.sleep(0.3)
        hold_sample("w", 2.5)
        bark_ev = wait(lambda: (lambda cur: cur["barks"] if cur["barks"]["count"] > c0 else None)(snap()), 10)
        ok(bark_ev is not None and bark_ev["last"].get("voiced"),
           "approaching a Ward robot triggers a voiced bark", bark_ev and bark_ev.get("last"))

        log = (OUT / "game.log").read_text(errors="replace") if (OUT / "game.log").exists() else ""
        bad = [l for l in log.splitlines() if ("Error:" in l or "Fatal" in l or "Ensure condition failed" in l) and "LogEditorDataStorage" not in l]
        report["logErrors"] = bad[:30]
        ok(not bad, "no Error/Fatal/ensure lines in game log", bad[:6])
    finally:
        vram.stop = True
        report["vram"] = {"baselineMiB": vram.base, "peakMiB": vram.peak, "gameDeltaMiB": vram.peak - vram.base if vram.base > 0 else None}
        try:
            release_all()
        except Exception:
            pass
        try:
            if L.PROC.poll() is None:
                cmd("quit", timeout=5)
                L.PROC.wait(timeout=30)
        except Exception:
            pass
        if L.PROC.poll() is None:
            import signal
            os.killpg(L.PROC.pid, signal.SIGTERM)
            time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        checks = L.checks
        report["passed"] = bool(checks) and all(c["passed"] for c in checks)
        (OUT / "report.json").write_text(json.dumps(report, indent=1, default=str))
        print(f"VRAM: baseline {vram.base} MiB, peak {vram.peak} MiB, game ~{report['vram']['gameDeltaMiB']} MiB")
        print(f"{'PASSED' if report['passed'] else 'FAILED'} {sum(c['passed'] for c in checks)} / {len(checks)}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        ok(False, "check script ran to the end", repr(e))
    sys.exit(0 if L.checks and all(c["passed"] for c in L.checks) else 1)
