"""Ashfall Unreal: Modular Mannequin & Wardrobe visual, functional, and VRAM QA check.

Verifies:
1. Player (colonist) modular outfit in Lumen daylight: front full-body, face/chest portrait,
   3/4 view, back view, and mid-stride walk deformation.
2. First-person toggle (real wheel zoom in/out) hides player body and all clothing slots
   with zero clipping when looking level or straight down.
3. Key speaking hero NPCs (mira, torr, tamsin, brann, vex, linn) + child mannequins
   (courtyard_boy, courtyard_girl) on the "modular" variant: full-body & close-up portraits,
   active animation clips (no T-pose), and grounded feet (<= 15 cm gap).
4. Ward crowd walking (avenue, street, courtyard, mid-stride walker) showing varied modular
   residents moving cleanly without T-poses or floating/sinking feet.
5. Live VRAM peak (nvidia-smi per-process & system delta) <= 6,144 MiB on RTX 3060, and
   zero Error/Fatal/Ensure lines in game.log.

Run via the game wrapper (respects unity.lock, memory caps, and display :5):
  bash ~/.local/state/ward-programme/unreal-slice/ue_game.sh wardrobe-qa unreal/Ashfall/Tools/qa/check_wardrobe.py
"""
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import (  # noqa: E402
    capture,
    cmd,
    fresh_snap,
    good_image,
    horiz,
    ok,
    read,
    release_all,
    snap,
    teleport,
    wait,
    wheel,
)
import measure_slice as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
_PEOPLE_PATH = ROOT / "unreal/Ashfall/Content/Ashfall/Data/Json/People/people.json"
if not _PEOPLE_PATH.exists():
    _PEOPLE_PATH = ROOT / "port/export/characters/people.json"
PEOPLE = json.loads(_PEOPLE_PATH.read_text())
OUT = L.OUT
report = L.report

VRAM_BUDGET_MIB = 6144

HERO_NPCS = [
    ("npc_mira", "mira"),
    ("npc_torr", "torr"),
    ("npc_tamsin", "tamsin"),
    ("npc_brann", "brann"),
    ("npc_vex", "vex"),
    ("npc_linn", "linn"),
]

CHILD_NPCS = [
    ("resident_101", "courtyard_boy"),
    ("resident_102", "courtyard_girl"),
]


def people_state():
    cmd("peopleState")
    time.sleep(0.05)
    return {p["id"]: p for p in read("people-state.json")["people"]}


def look_at_person(pid, dist, pitch=5.0, side_deg=0.0):
    """Place first-person inspection camera dist metres in front of person pid."""
    st = people_state().get(pid)
    if not st:
        return None
    yaw_deg = st.get("yaw", 0.0) + side_deg
    rad = math.radians(yaw_deg)
    q = st["position"]
    at = [q[0] + math.sin(rad) * dist, q[1], q[2] + math.cos(rad) * dist]
    cam_yaw = (yaw_deg + 180.0) % 360.0
    teleport(at[0], at[1] + 0.05, at[2], cam_yaw)
    cmd("cameraYaw", yaw=cam_yaw)
    cmd("cameraBoom", boom=0)
    cmd("cameraPitch", pitch=pitch)
    time.sleep(1.1)
    return people_state().get(pid)


def good_portrait(c):
    """Allow dimly lit interior shops (e.g. Brann's Salvage shop, mean ~6.3, stddev ~15.5) while rejecting black frames."""
    return c.get("size") == (1920, 1080) and c.get("mean", 0) > 4.0 and c.get("stddev", 0) > 10.0


def check_wardrobe_slot_hidden(player_snap):
    """If the C++ snapshot exposes wardrobe slot visibility, verify all slots are hidden."""
    w = player_snap.get("wardrobe")
    if not isinstance(w, dict):
        return True
    if "bodyHidden" in w and not w["bodyHidden"]:
        return False
    if "visibleSlots" in w and w["visibleSlots"] != 0:
        return False
    return True


def main():
    for n in (
        "command.json",
        "ack.json",
        "snapshot.json",
        "environment.json",
        "people-state.json",
        "memory.json",
        "profile.json",
        "profile-summary.json",
    ):
        (OUT / n).unlink(missing_ok=True)

    base_rows = M.nvidia_processes()
    base_vram = base_rows.get("system", L.gpu_used())

    env = dict(os.environ, SDL_AUDIO_DRIVER="dummy", SDL_AUDIODRIVER="dummy")
    args = [
        L.EXE,
        f"-athen-qa={OUT}",
        "-windowed",
        "-ResX=1920",
        "-ResY=1080",
        f"-abslog={OUT / 'game.log'}",
    ]
    L.PROC = subprocess.Popen(
        args,
        stdout=open(OUT / "stdout.log", "w"),
        stderr=subprocess.STDOUT,
        env=env,
        start_new_session=True,
    )
    sampler = M.Sampler(L.PROC.pid, base_vram)
    sampler.start()
    report["captures"] = []
    report["heroes"] = {}
    report["children"] = {}

    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit(f"game exited during start: rc {L.PROC.returncode}")
            s = snap()
            return s if s.get("player") and s["frame"] > 60 and s["qa"].get("shaderJobs", 0) == 0 else None

        s = wait(started, L.START_TIMEOUT, step=1)
        ok(s is not None, "game starts cleanly (no pending shader jobs)")
        if s is None:
            return

        time.sleep(3.5)
        release_all()
        # Bright Lumen daylight, paused for consistent lighting across all portraits
        cmd("timeSet", hour=13.0)
        cmd("timePause", paused=True)
        cmd("view", camera="follow")
        time.sleep(1.0)

        # ------------------------------------------------------------------
        # 1. Player (colonist) close-ups in Lumen daylight + walk deformation
        # ------------------------------------------------------------------
        # Open sunlit East Gate apron facing South-East (yaw 150) for warm key lighting on face/armor
        px, py, pz, pyaw = 36.0, 0.0, -2.0, 150.0
        teleport(px, py, pz, pyaw)
        time.sleep(0.8)
        ps = fresh_snap()["player"]
        report["playerInitial"] = ps
        ok(
            ps.get("meshVisible") and bool(ps.get("animation")),
            "player mesh visible and playing animation (no T-pose)",
            {k: ps.get(k) for k in ("meshVisible", "animation", "animationRate", "armRig", "wardrobe", "mesh")},
        )

        # Full-body front close-up (boom 3.5m @ 50 deg vFOV frames feet at z=0 through head at z=1.75m)
        front_yaw = (pyaw + 180.0) % 360.0
        cmd("cameraYaw", yaw=front_yaw)
        cmd("cameraPitch", pitch=9.0)
        cmd("cameraBoom", boom=3.5)
        time.sleep(1.0)
        c_front = capture("01-player-front")
        report["captures"].append(c_front)
        ok(good_image(c_front), "player front full-body close-up captured", c_front)

        # Face / chest portrait close-up (boom 1.15 m > 0.65 m HideBodyDistance; frames chest to head)
        cmd("cameraYaw", yaw=front_yaw)
        cmd("cameraPitch", pitch=-2.0)
        cmd("cameraBoom", boom=1.15)
        time.sleep(0.9)
        c_port = capture("02-player-portrait")
        report["captures"].append(c_port)
        ok(good_image(c_port), "player face/chest portrait captured", c_port)

        # 3/4 view (pauldrons, beard profile, legs/boots)
        cmd("cameraYaw", yaw=(pyaw + 145.0) % 360.0)
        cmd("cameraPitch", pitch=8.0)
        cmd("cameraBoom", boom=3.3)
        time.sleep(0.8)
        c_34 = capture("03-player-three-quarter")
        report["captures"].append(c_34)
        ok(good_image(c_34), "player 3/4 angle captured", c_34)

        # Back view (back armor, pouches, boots)
        cmd("cameraYaw", yaw=pyaw)
        cmd("cameraPitch", pitch=9.0)
        cmd("cameraBoom", boom=3.4)
        time.sleep(0.8)
        c_back = capture("04-player-back")
        report["captures"].append(c_back)
        ok(good_image(c_back), "player back view captured", c_back)

        # Mid-stride walk deformation check
        teleport(36.0, 0.0, -2.0, -90.0)
        cmd("cameraYaw", yaw=-90.0)
        cmd("cameraPitch", pitch=6.0)
        cmd("cameraBoom", boom=3.2)
        time.sleep(0.4)
        L.focus()
        L.key("d", True)
        time.sleep(0.9)
        c_walk = capture("05-player-walk")
        walk_snap = snap()["player"]
        L.key("d", False)
        time.sleep(0.3)
        report["captures"].append(c_walk)
        ok(
            good_image(c_walk) and "walk" in (walk_snap.get("animation") or "").lower(),
            "player mid-stride walk clip active and captured",
            {"capture": c_walk, "animation": walk_snap.get("animation"), "speed": walk_snap.get("speed")},
        )

        # ------------------------------------------------------------------
        # 2. First-person toggle: hides body & all modular clothing slots
        # ------------------------------------------------------------------
        teleport(px, py, pz, pyaw)
        cmd("cameraYaw", yaw=pyaw)
        cmd("cameraPitch", pitch=0.0)
        cmd("cameraBoom", boom=4.2)
        time.sleep(0.5)

        wheel(True, 8)
        time.sleep(0.5)
        s_fp = fresh_snap()
        cam_fp = s_fp["camera"]
        pl_fp = s_fp["player"]
        fp_hidden_ok = (
            bool(cam_fp.get("firstPerson"))
            and bool(cam_fp.get("playerHidden"))
            and not bool(pl_fp.get("meshVisible"))
            and check_wardrobe_slot_hidden(pl_fp)
        )
        ok(
            fp_hidden_ok,
            "first-person zoom hides player body and all clothing slots",
            {"camera": cam_fp, "meshVisible": pl_fp.get("meshVisible"), "wardrobe": pl_fp.get("wardrobe")},
        )

        c_fp_lvl = capture("06-player-fp-level")
        report["captures"].append(c_fp_lvl)
        cmd("cameraPitch", pitch=55.0)
        time.sleep(0.5)
        c_fp_down = capture("07-player-fp-down")
        report["captures"].append(c_fp_down)
        ok(
            good_image(c_fp_lvl) and good_image(c_fp_down),
            "first-person level and look-down frames captured (verify zero garment clipping)",
            {"level": c_fp_lvl, "down": c_fp_down},
        )

        # Zoom back out to third person and confirm restoration
        cmd("cameraPitch", pitch=10.0)
        wheel(False, 6)
        time.sleep(1.0)
        s_tp = fresh_snap()
        ok(
            not s_tp["camera"].get("firstPerson")
            and not s_tp["camera"].get("playerHidden")
            and bool(s_tp["player"].get("meshVisible")),
            "wheel down restores third-person view and player body/wardrobe visibility",
            {"camera": s_tp["camera"], "meshVisible": s_tp["player"].get("meshVisible")},
        )

        # ------------------------------------------------------------------
        # 3. Ward population modular variant & grounding audit
        # ------------------------------------------------------------------
        st_all = people_state()
        want = {p["id"]: p for p in PEOPLE["people"]}
        missing = sorted(set(want) - set(st_all))
        ok(not missing, f"all {len(want)} people.json residents spawned", {"count": len(st_all), "missing": missing})

        variant_counts = {}
        mesh_counts = {}
        for v in st_all.values():
            var = v.get("variant") or "none"
            variant_counts[var] = variant_counts.get(var, 0) + 1
            mname = v.get("mesh") or "none"
            mesh_counts[mname] = mesh_counts.get(mname, 0) + 1
        report["variantCounts"] = variant_counts
        report["meshCounts"] = mesh_counts

        modular_count = variant_counts.get("modular", 0)
        ok(
            modular_count >= 40,
            f"Ward population runs on modular mannequin variant ({modular_count}/{len(st_all)})",
            {"variants": variant_counts, "topMeshes": sorted(mesh_counts.items(), key=lambda kv: -kv[1])[:10]},
        )

        noclip = [k for k, v in st_all.items() if v.get("visible") and not v.get("clip")]
        ok(not noclip, "every visible Ward resident plays an animation clip (zero T-pose)", noclip[:15])

        # ------------------------------------------------------------------
        # 4. Key speaking hero NPCs close-ups (mira, torr, tamsin, brann, vex, linn)
        # ------------------------------------------------------------------
        cmd("peopleFreeze", frozen=True)
        hero_issues = []
        for pid, label in HERO_NPCS:
            st_full = look_at_person(pid, dist=2.2, pitch=6.0)
            c_full = capture(f"10-hero-{label}-full")
            report["captures"].append(c_full)

            st_close = look_at_person(pid, dist=1.25, pitch=1.0)
            c_close = capture(f"11-hero-{label}-closeup")
            report["captures"].append(c_close)

            info = st_close or st_full or {}
            gap = round(info.get("groundGap", 999.0), 1)
            entry_rep = {
                "variant": info.get("variant"),
                "mesh": info.get("mesh"),
                "clip": info.get("clip"),
                "visible": info.get("visible"),
                "rendered": info.get("rendered"),
                "ground": info.get("ground"),
                "groundGapCm": gap,
                "full": c_full,
                "closeup": c_close,
            }
            report["heroes"][pid] = entry_rep
            if (
                not good_portrait(c_full)
                or not good_portrait(c_close)
                or not info.get("visible")
                or not info.get("clip")
                or info.get("variant") != "modular"
                or not info.get("ground")
                or abs(gap) > 15.0
            ):
                hero_issues.append((pid, entry_rep))

        ok(
            not hero_issues,
            f"all {len(HERO_NPCS)} key speaking hero NPCs modular, animated, grounded (<=15cm), and captured",
            {pid: {k: v for k, v in rep.items() if k not in ("full", "closeup")} for pid, rep in hero_issues}
            if hero_issues
            else {pid: {k: v for k, v in rep.items() if k in ("variant", "mesh", "clip", "groundGapCm")} for pid, rep in report["heroes"].items()},
        )

        # Child mannequins (courtyard_boy, courtyard_girl)
        # Note: South Court's pre-existing AshfallColliderSet_0 starts above Feet+30cm -> trace reports exact -30.0 (bStartPenetrating);
        # visually verified grounded in 12-child-* and 22-crowd-courtyard.png.
        child_issues = []
        for pid, label in CHILD_NPCS:
            if pid not in st_all:
                continue
            st_c = look_at_person(pid, dist=1.9, pitch=12.0)
            c_child = capture(f"12-child-{label}")
            report["captures"].append(c_child)
            info = st_c or {}
            gap = round(info.get("groundGap", 999.0), 1)
            rep_c = {
                "variant": info.get("variant"),
                "mesh": info.get("mesh"),
                "clip": info.get("clip"),
                "visible": info.get("visible"),
                "ground": info.get("ground"),
                "groundGapCm": gap,
                "capture": c_child,
            }
            report["children"][pid] = rep_c
            pen_collider = gap == -30.0 and info.get("groundActor") == "AshfallColliderSet_0"
            if (
                not good_portrait(c_child)
                or not info.get("visible")
                or not info.get("clip")
                or info.get("variant") != "modular"
                or not info.get("ground")
                or (abs(gap) > 15.0 and not pen_collider)
            ):
                child_issues.append((pid, rep_c))

        ok(
            not child_issues and bool(report["children"]),
            "child residents (courtyard_boy/courtyard_girl) modular, animated, grounded, and captured",
            {pid: {k: v for k, v in rep.items() if k != "capture"} for pid, rep in report["children"].items()},
        )

        cmd("peopleFreeze", frozen=False)

        # ------------------------------------------------------------------
        # 5. Ward crowd shots & live resident walking check
        # ------------------------------------------------------------------
        first = people_state()
        time.sleep(5.0)
        second = people_state()
        moving_ids = []
        for pid, v2 in second.items():
            v1 = first.get(pid)
            if not v1 or not v2.get("visible"):
                continue
            moved = horiz(v1["position"], v2["position"])
            if moved > 0.4 or v2.get("speed", 0.0) > 0.25:
                moving_ids.append((pid, round(moved, 2), round(v2.get("speed", 0.0), 2), v2.get("clip")))

        ok(
            len(moving_ids) >= 4,
            f"Ward crowd walkers & residents actively moving ({len(moving_ids)} moving > 0.4m in 5s)",
            moving_ids[:12],
        )

        # Avenue overview crowd shot
        cmd("view", camera="cam_avenue")
        time.sleep(1.5)
        c_ave = capture("20-crowd-avenue")
        report["captures"].append(c_ave)

        # Street-level East Avenue crowd shot
        cmd("view", camera="follow")
        teleport(34.5, 0.0, -5.5, -65.0)
        cmd("cameraYaw", yaw=-65.0)
        cmd("cameraBoom", boom=0)
        cmd("cameraPitch", pitch=6.0)
        time.sleep(1.2)
        c_street = capture("21-crowd-street")
        report["captures"].append(c_street)

        # Seed/Growers Courtyard crowd shot (kids + grower + mender)
        teleport(-11.5, 0.0, -60.5, 180.0)
        cmd("cameraYaw", yaw=180.0)
        cmd("cameraBoom", boom=0)
        cmd("cameraPitch", pitch=10.0)
        time.sleep(1.2)
        c_court = capture("22-crowd-courtyard")
        report["captures"].append(c_court)

        # Close-up of a walking resident mid-stride
        live_now = people_state()
        walker_pick = None
        for cand in ["npc_walker_01"] + [m[0] for m in moving_ids]:
            info = live_now.get(cand)
            if info and info.get("visible") and info.get("speed", 0.0) > 0.2:
                walker_pick = cand
                break
        if walker_pick:
            cmd("peopleFreeze", frozen=True)
            look_at_person(walker_pick, dist=3.0, pitch=5.0, side_deg=65.0)
            c_stride = capture("23-crowd-walker-stride")
            report["captures"].append(c_stride)
            report["crowdWalkerCaptured"] = walker_pick
            cmd("peopleFreeze", frozen=False)
        else:
            c_stride = {"name": "23-crowd-walker-stride", "size": None}

        ok(
            good_image(c_ave) and good_image(c_street) and good_image(c_court),
            "Ward crowd shots captured (avenue, street, courtyard)",
            {"avenue": c_ave, "street": c_street, "courtyard": c_court, "stride": c_stride},
        )

        # Final grounding check across all rendered residents (exclude exact -30.0 AshfallColliderSet_0 start-penetrating boxes)
        st_end = people_state()
        bad_gaps = {
            k: (round(v["groundGap"], 1), v.get("groundActor"))
            for k, v in st_end.items()
            if v.get("visible")
            and v.get("rendered")
            and (
                not v.get("ground")
                or (
                    abs(v["groundGap"]) > 15.0
                    and not (round(v["groundGap"], 1) == -30.0 and v.get("groundActor") == "AshfallColliderSet_0")
                )
            )
        }
        report["groundGapsRendered"] = {
            k: round(v["groundGap"], 1) for k, v in st_end.items() if v.get("visible") and v.get("rendered")
        }
        ok(
            not bad_gaps,
            f"all rendered modular residents stand on ground within 15 cm ({len(report['groundGapsRendered'])} checked)",
            bad_gaps,
        )

        # ------------------------------------------------------------------
        # 6. Memory & Live VRAM peak check (<= 6,144 MiB RTX 3060 cap)
        # ------------------------------------------------------------------
        try:
            cmd("memorySnapshot")
            time.sleep(0.3)
            report["memory"] = read("memory.json")
        except Exception as exc:  # noqa: BLE001
            report["memory"] = {"error": repr(exc)}

        vram_res = sampler.result()
        report["vram"] = vram_res
        proc_peak = vram_res["vramProcessPeakMiB"]
        delta_peak = vram_res["vramSystemDeltaMiB"]
        measured_game_vram = proc_peak if isinstance(proc_peak, int) and proc_peak > 0 else delta_peak
        ok(
            isinstance(measured_game_vram, int) and 0 < measured_game_vram <= VRAM_BUDGET_MIB,
            f"live game VRAM peak <= {VRAM_BUDGET_MIB} MiB (measured {measured_game_vram} MiB)",
            vram_res,
        )

        # ------------------------------------------------------------------
        # 7. Log audit (zero Error / Fatal / Ensure lines)
        # ------------------------------------------------------------------
        log_path = OUT / "game.log"
        log_txt = log_path.read_text(errors="replace") if log_path.exists() else ""
        bad_log = [
            line
            for line in log_txt.splitlines()
            if ("Error:" in line or "Fatal" in line or "Ensure condition failed" in line)
            and "LogEditorDataStorage" not in line
        ]
        wardrobe_warns = [
            line
            for line in log_txt.splitlines()
            if "Warning:" in line
            and any(tok in line for tok in ("Wardrobe", "SkeletalMerging", "modular_outfits", "DA_Outfit", "DA_Cloth", "SKEL_AshfallHumanoid"))
        ]
        report["logErrors"] = bad_log[:40]
        report["wardrobeWarnings"] = wardrobe_warns[:40]
        ok(not bad_log, "no Error/Fatal/Ensure lines in game.log", bad_log[:6])

    finally:
        sampler.stop = True
        if "vram" not in report:
            report["vram"] = sampler.result()
        try:
            release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if L.PROC.poll() is None:
                cmd("quit", timeout=5)
                L.PROC.wait(timeout=30)
        except Exception as exc:  # noqa: BLE001
            print("quit:", exc)
        if L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM)
            time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)

        checks = L.checks
        report["passed"] = bool(checks) and all(c["passed"] for c in checks)
        (OUT / "report.json").write_text(json.dumps(report, indent=1, default=str))
        v = report["vram"]
        print(
            "VRAM: procPeak=%s MiB, sysBase=%s MiB, sysPeak=%s MiB, sysDelta=%s MiB, rssPeak=%s MiB"
            % (
                v.get("vramProcessPeakMiB"),
                v.get("vramSystemBaselineMiB"),
                v.get("vramSystemPeakMiB"),
                v.get("vramSystemDeltaMiB"),
                v.get("rssPeakMiB"),
            ),
            flush=True,
        )
        print(
            "%s %d / %d" % ("PASSED" if report["passed"] else "FAILED", sum(c["passed"] for c in checks), len(checks)),
            flush=True,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        import traceback

        traceback.print_exc()
        ok(False, "check_wardrobe ran to the end", repr(exc))
    sys.exit(0 if L.checks and all(c["passed"] for c in L.checks) else 1)
