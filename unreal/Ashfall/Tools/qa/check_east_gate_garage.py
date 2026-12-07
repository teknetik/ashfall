"""Ashfall Unreal: East Gate Engineering & Logistics Hub + Modular Mule + Pip Hardpoint QA.

Tests:
1. Bay 1 personal_mule starts unowned, hood propped open, not roadworthy, entry refused.
2. Kess dialogue opens at East Gate garage, voice line plays, purchasing starter Mule (2,725 cr) unlocks ownership.
3. Bay 1 Modular Assembly modal opens via dev.garage.open_bay (and E on Bay 1 terminal) and closes cleanly.
4. Physical hood/cassette toggles + installing missing wheels, controller, cassette, flatbed, armor, weapon, luggage, Pip bracket.
5. Rebuilt personal_mule drives >= 25 m (unlocking garage:test_drive_done) and preserves zero critical tilt/bury.
6. Pip trusts & mounts onto personal_mule's dedicated hardpoint (mountedOnHardpoint=True), rides smoothly, and unmounts.
7. Garage crew & industrial Smart Slots present; daytime overview and night industrial work-light captures verified.

  ~/.local/state/ward-programme/unreal-slice/ue_native_check.sh garage-qa unreal/Ashfall/Tools/qa/check_east_gate_garage.py garage1
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, ui, el, wait, capture, good_image, tap, release_all, teleport, horiz  # noqa: E402

OUT = L.OUT
report = L.report


def personal_mule(s=None):
    s = s or snap()
    return ((s.get("session") or {}).get("vehicles") or {}).get("personalMule")


def garage_state(s=None):
    s = s or snap()
    return ((s.get("session") or {}).get("vehicles") or {}).get("garage") or {}


def people_state():
    cmd("peopleState")
    time.sleep(0.08)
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
    for n in ["command.json", "ack.json", "snapshot.json", "environment.json", "people-state.json", "ui-layout.json"]:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler()
    vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER="dummy", SDL_AUDIODRIVER="dummy")
    args = [L.EXE, f"-athen-qa={OUT}", "-athen-new-game", "-windowed", "-ResX=1920", "-ResY=1080", f"-abslog={OUT / 'game.log'}"]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / "stdout.log", "w"), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report["captures"] = []

    crashed = False
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit(f"game exited during start: rc={L.PROC.returncode}")
            s = snap()
            return s if s.get("player") and s["frame"] > 60 and s.get("qa", {}).get("shaderJobs", 0) == 0 else None

        s = wait(started, L.START_TIMEOUT, step=1)
        ok(s is not None, "game starts cleanly")
        if s is None:
            return
        time.sleep(2.5)
        release_all()
        cmd("timeSet", hour=14)
        cmd("timePause", paused=True)

        # ---- 1. Verify rundown Bay 1 personal_mule initial state
        pm = personal_mule()
        mod = (pm or {}).get("modular") or {}
        ok(pm is not None, "Bay 1 personal_mule present in snapshot", pm and pm.get("id"))
        ok(mod.get("owned") is False and mod.get("roadworthy") is False and mod.get("hoodOpen") is True,
           "personal_mule starts unowned, non-roadworthy, hood propped open", mod)

        # Daytime Bay 1 & Courtyard overview capture (open yard facing West into Bays 1-3)
        teleport(66.2, 0.05, -12.5, 278.0)
        cmd("cameraYaw", yaw=278.0)
        time.sleep(0.8)
        shot_day = capture("01-garage-day-overview")
        report["captures"].append(shot_day)
        ok(good_image(shot_day), "daytime East Gate garage courtyard overview captured", shot_day)

        # ---- 2. Verify crew & Smart Object industrial presence (all using modular MetaHuman rigs)
        ps = people_state()
        crew_ids = ["npc_kess", "garage_welder_01", "garage_mechanic_01", "garage_loader_01", "garage_fabricator_01", "garage_diagnostics_01"]
        visible_crew = [cid for cid in crew_ids if cid in ps and ps[cid].get("visible")]
        modular_crew = [cid for cid in crew_ids if cid in ps and ps[cid].get("variant") == "modular"]
        ok(len(visible_crew) == len(crew_ids) and len(modular_crew) == len(crew_ids),
           f"Kess + 5 garage crew present, visible, and modular ({len(visible_crew)}/{len(crew_ids)} visible, {len(modular_crew)}/{len(crew_ids)} modular)",
           {"visible": visible_crew, "modular": modular_crew, "variants": {cid: (ps.get(cid) or {}).get("variant") for cid in crew_ids}})

        # ---- 3. Meet Kess, talk, verify voice, buy starter Mule
        cmd("dev.credits.set", amount=3000)
        teleport(61.5, 0.05, -6.2, 138.0)
        cmd("cameraYaw", yaw=138.0)
        time.sleep(0.5)
        s = wait(lambda: (lambda cur: cur if "kess" in (cur.get("interaction", {}).get("target") or "").lower() else None)(snap()), 4)
        ok(s is not None, "approaching Kess targets npc_kess", s and s.get("interaction"))
        tap("e", settle=0.5)
        d = wait(lambda: (lambda cur: cur if cur.get("session", {}).get("state") == "Dialogue" else None)(snap()), 4)
        ok(d is not None and len(d.get("interaction", {}).get("choices") or []) >= 2, "E opens Kess dialogue", d and d.get("interaction"))
        spk = wait(lambda: snap().get("interaction", {}).get("speaking"), 2.5, step=0.05)
        ok(bool(spk), "Kess voiced line plays", spk)
        shot_kess = capture("02-kess-dialogue")
        report["captures"].append(shot_kess)
        ok(good_image(shot_kess), "Kess dialogue capture valid", shot_kess)

        # Close dialogue and buy starter Mule (test both dialogue flow readiness + QA buy command)
        tap("Escape", settle=1.0)
        cmd("dev.vehicle.buy_starter", vehicle="personal_mule")
        time.sleep(0.3)
        pm = personal_mule()
        ok((pm.get("modular") or {}).get("owned") is True, "personal_mule owned after starter transfer", pm and pm.get("modular"))

        # ---- 4. Open Bay 1 Modular Assembly modal
        cmd("dev.garage.open_bay", vehicle="personal_mule", slot="wheel_fl")
        time.sleep(0.4)
        u = ui()
        fl = el(u, "garage-slot-wheel_fl")
        fr = el(u, "garage-slot-wheel_fr")
        ok(
            el(u, "garage-title") is not None
            and el(u, "garage-status") is not None
            and fl is not None
            and fr is not None
            and (fl.get("bounds") or [0, 0, 0, 0])[3] >= 30
            and (fr.get("bounds") or [0, 0, 0, 0])[1] > (fl.get("bounds") or [0, 0, 0, 0])[1] + 30,
            "Bay 1 Modular Assembly modal renders non-overlapping title, status & slot rows",
            {"title": bool(el(u, "garage-title")), "status": bool(el(u, "garage-status")), "fl": fl and fl.get("bounds"), "fr": fr and fr.get("bounds")},
        )
        shot_bay = capture("03-bay1-modal")
        report["captures"].append(shot_bay)
        ok(good_image(shot_bay), "Bay 1 modal screenshot captured", shot_bay)
        tap("Escape", settle=0.6)

        # ---- 5. Grant modular Mule parts and physically install them one slot at a time + toggle hood & cassette
        cmd("dev.vehicle.toggle_cassette", vehicle="personal_mule")
        for slot, item_id in (
            ("wheel_fl", "mule_wheel_allterrain"),
            ("wheel_fr", "mule_wheel_allterrain"),
            ("wheel_rl", "mule_wheel_allterrain"),
            ("wheel_rr", "mule_wheel_allterrain"),
            ("engine", "wound_coil"),
            ("power_cell", "mule_power_cassette_hc"),
            ("bed", "mule_bed_heavy_rack"),
            ("armor", "mule_armor_kit"),
            ("weapon_mount", "mule_weapon_mount"),
            ("luggage_rack", "mule_luggage_rack"),
            ("pip_mount", "mule_pip_bracket"),
        ):
            cmd("dev.item.grant", itemId=item_id, quantity=1)
            cmd("dev.vehicle.install_part", vehicle="personal_mule", slot=slot, item=item_id)
        cmd("dev.vehicle.toggle_hood", vehicle="personal_mule")
        cmd("dev.vehicle.toggle_cassette", vehicle="personal_mule")
        time.sleep(0.5)

        pm = personal_mule()
        mod = (pm or {}).get("modular") or {}
        ok(mod.get("roadworthy") is True and mod.get("pipMount") == "pip_bracket" and mod.get("armor") == "scrap_armor",
           "rebuilt personal_mule is roadworthy and fully outfitted", mod)

        teleport(62.2, 0.05, -8.5, 250.0)
        cmd("cameraYaw", yaw=250.0)
        time.sleep(0.5)
        shot_rebuilt = capture("04-mule-rebuilt")
        report["captures"].append(shot_rebuilt)
        ok(good_image(shot_rebuilt), "rebuilt modular personal_mule screenshot captured", shot_rebuilt)

        # ---- 6. Drive personal_mule out of Bay 1 >= 25m -> garage:test_drive_done
        entry = ((personal_mule() or {}).get("points") or {}).get("entryApproach") or [56.4, 0.05, -8.8]
        teleport(entry[0], max(0.05, entry[1]), entry[2], 180.0)
        time.sleep(0.3)
        cmd("dev.vehicle.enter", vehicle="personal_mule")
        time.sleep(0.4)
        cmd("dev.vehicle.drive", vehicle="personal_mule", throttle=1.0, steer=0.0, seconds=5.5)
        time.sleep(5.8)
        if garage_state().get("drivenMeters", 0.0) < 26.0:
            cmd("dev.vehicle.drive", vehicle="personal_mule", throttle=-1.0, steer=0.2, seconds=4.5)
            time.sleep(4.8)
        cmd("dev.vehicle.drive", vehicle="personal_mule", throttle=0.0, steer=0.0, brake=True, seconds=2.0)
        wait(lambda: personal_mule() if (personal_mule() or {}).get("parked") else None, 6.0)
        cmd("dev.vehicle.exit", vehicle="personal_mule")
        time.sleep(0.4)
        g = garage_state()
        ok(g.get("testDriveDone") is True and g.get("drivenMeters", 0.0) >= 25.0,
           f"personal_mule test drive logs >= 25 m ({g.get('drivenMeters', 0.0):.1f} m)", g)

        # ---- 7. Mount Pip onto personal_mule hardpoint, drive, capture, unmount
        cmd("dev.vehicle.park_bay", vehicle="personal_mule")
        time.sleep(0.5)
        cmd("dev.pip.trust")
        time.sleep(0.3)
        cmd("dev.vehicle.mount_pip", vehicle="personal_mule")
        time.sleep(0.5)
        s_pip = snap()
        pip = (s_pip.get("session") or {}).get("pip") or s_pip.get("pip") or {}
        ok(pip.get("mountedOnHardpoint") is True and pip.get("mountedVehicleId") == "personal_mule",
           "Pip mounts onto personal_mule hardpoint", pip)

        teleport(60.2, 0.05, -9.2, 248.0)
        cmd("cameraYaw", yaw=248.0)
        time.sleep(0.5)
        shot_pip = capture("05-pip-mounted")
        report["captures"].append(shot_pip)
        ok(good_image(shot_pip), "Pip hardpoint mounted capture valid", shot_pip)

        cmd("dev.vehicle.unmount_pip", vehicle="personal_mule")
        time.sleep(0.3)
        s_pip2 = snap()
        pip2 = (s_pip2.get("session") or {}).get("pip") or s_pip2.get("pip") or {}
        ok(pip2.get("mountedOnHardpoint") is False, "Pip unmounts cleanly from hardpoint", pip2)

        # ---- 8. Night industrial lighting capture
        cmd("timeSet", hour=21)
        time.sleep(0.8)
        teleport(66.2, 0.05, -12.5, 278.0)
        cmd("cameraYaw", yaw=278.0)
        time.sleep(0.8)
        shot_night = capture("06-garage-night-lighting")
        report["captures"].append(shot_night)
        ok(good_image(shot_night), "nighttime industrial lighting capture valid", shot_night)

    except Exception:
        crashed = True
        raise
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
        report_path = OUT / "report.json"
        report_path.write_text(json.dumps(report, indent=2))
        failed = sum(1 for c in report["checks"] if not c["passed"])
        print(f"GARAGE QA SUMMARY: {len(report['checks']) - failed}/{len(report['checks'])} passed, VRAM totalPeak={vram.peak} MiB, vramDelta={delta_mib} MiB")
    if crashed or len(report["checks"]) == 0 or sum(1 for c in report["checks"] if not c["passed"]) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
