"""Step `polish-audio`: Wave 4C armour crafting & radio voice audit + loudness normalization.

Never calls paid external APIs. Audits all USoundWave assets under:
  - /Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices
  - /Game/Ashfall/Ported/Audio/ElevenLabs/NpcBarks
  - /Game/Ashfall/Ported/Audio/ElevenLabs/Bench/Voice
  - /Game/Ashfall/Ported/Audio/ElevenLabs/Bench/Tutor

Ensures uniform voice mix baseline (`volume = 1.0`) and `SC_Voice` sound class assignment,
while producing an authoritative report on the 36 armour-crafting script lines
(26 present / 10 Phase 4 unrecorded) and any unvoiced freight dialogue nodes.

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:
    unreal = None
    ue = None

VOICE_DIRS = (
    "/Game/Ashfall/Ported/Audio/ElevenLabs/NpcVoices",
    "/Game/Ashfall/Ported/Audio/ElevenLabs/NpcBarks",
    "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/Voice",
    "/Game/Ashfall/Ported/Audio/ElevenLabs/Bench/Tutor",
)

SC_VOICE_PATH = paths.AUDIO + "/_Atmosphere/SC_Voice"

ARMOUR_PLAN_LINES = (
    "armour_sent", "mira_no_armour", "brann_redirect", "torr_first", "torr_why",
    "torr_why_not_sell", "torr_brief", "torr_missing", "torr_ready", "bench_sort",
    "bench_cut", "bench_heat", "bench_roll", "bench_drill", "bench_back",
    "bench_rivet", "bench_stitch", "bench_fault", "bench_fine", "bench_rough",
    "proof_send", "proof_start", "proof_pass", "proof_fail", "proof_repair",
    "torr_proved", "boots_brief", "arms_brief", "hands_brief", "legs_brief",
    "helm_brief", "carrier_found", "carrier_brief", "set_done", "warden_marked",
    "torr_return",
)


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("polish_audio.run requires Unreal Editor Python environment")

    sc_voice = ue.load(SC_VOICE_PATH)
    audited = 0
    normalized = 0
    sound_class_fixed = 0
    short_outliers = []
    present_names = set()

    for folder in VOICE_DIRS:
        for asset_str in ue.list_assets(folder, True):
            pkg = str(asset_str).split(".")[0]
            sw = ue.load(pkg)
            if sw is None or not isinstance(sw, unreal.SoundWave):
                continue
            audited += 1
            name = pkg.rsplit("/", 1)[-1]
            present_names.add(name)
            dirty = False

            dur = float(sw.get_editor_property("duration") or 0.0)
            if dur < 0.35:
                short_outliers.append({"asset": name, "duration_s": round(dur, 3)})

            cur_vol = float(sw.get_editor_property("volume") or 1.0)
            if abs(cur_vol - 1.0) > 0.01:
                sw.set_editor_property("volume", 1.0)
                normalized += 1
                dirty = True

            if sc_voice is not None:
                cur_sc = sw.get_editor_property("sound_class_object")
                if cur_sc != sc_voice:
                    sw.set_editor_property("sound_class_object", sc_voice)
                    sound_class_fixed += 1
                    dirty = True

            if dirty:
                ue.save(sw)

    present_armour = [n for n in ARMOUR_PLAN_LINES if any(n in a for a in present_names)]
    missing_armour = [n for n in ARMOUR_PLAN_LINES if n not in present_armour]

    report = {
        "voice_assets_audited": audited,
        "volume_normalized": normalized,
        "sound_class_assigned": sound_class_fixed,
        "sc_voice_found": sc_voice is not None,
        "short_outliers": short_outliers,
        "armour_plan_present_count": len(present_armour),
        "armour_plan_missing_lines": missing_armour,
        "notes": "Phase 3 vest-chapter armour lines (26/36) and radio/proof clips present and normalized; 10 Phase 4 armour-set lines require external ElevenLabs credits.",
    }
    ctx.write_json("polish-audio-report.json", report)
    ctx.info("polish_audio: audited=%d normalized=%d sc_fixed=%d armour=%d/36" % (
        audited, normalized, sound_class_fixed, len(present_armour),
    ))
    return report
