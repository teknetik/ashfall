"""Step `narrative-voices`: import mastered ElevenLabs WAVs from SourceArt/Audio/NarrativeVoices/.

Imports each <Subfolder>/<stem>.wav as a USoundWave under /Game/Ashfall/Ported/Audio/ElevenLabs/<Subfolder>/<sanitized_stem>,
assigns /Game/Ashfall/Ported/Audio/_Atmosphere/SC_Voice, sets looping=False and volume=1.0, and saves.
"""
from pathlib import Path

from . import editor_helpers as EH

AUDIO_ROOT = "/Game/Ashfall/Ported/Audio/ElevenLabs"
SC_VOICE_PATH = "/Game/Ashfall/Ported/Audio/_Atmosphere/SC_Voice"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
SRC_DIR = PROJECT_DIR / "SourceArt" / "Audio" / "NarrativeVoices"


def run(ctx, opts, scene=None):
    import unreal
    force = bool(getattr(opts, "force", False))

    if not SRC_DIR.exists():
        ctx.info("narrative-voices: %s not found; skipping" % SRC_DIR)
        return {"counts": {"imported": 0, "skipped": 0, "failed": 0}}

    sc_voice = unreal.EditorAssetLibrary.load_asset(SC_VOICE_PATH)
    if sc_voice is None:
        ctx.warn("narrative-voices: %s not found; SoundClass will remain default" % SC_VOICE_PATH)

    wavs = sorted(p for p in SRC_DIR.rglob("*.wav") if "_raw_mp3" not in p.parts)
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}

    for src in wavs:
        rel = src.relative_to(SRC_DIR)
        sub = "/".join(rel.parts[:-1])
        asset_name = EH.sanitize_name(src.stem)
        dest = "%s/%s/%s" % (AUDIO_ROOT, sub, asset_name) if sub else "%s/%s" % (AUDIO_ROOT, asset_name)
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_asset(src, dest)
            wave = next((o for o in objs if isinstance(o, unreal.SoundWave)), None)
            if wave is None:
                raise RuntimeError("no SoundWave produced")
            wave.set_editor_property("looping", False)
            wave.set_editor_property("volume", 1.0)
            if sc_voice is not None:
                wave.set_editor_property("sound_class_object", sc_voice)
            if not EH.save_asset(wave):
                raise RuntimeError("save_loaded_asset returned False")
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("narrative-voices: %s failed" % dest, exc)

    ctx.write_json("narrative-voices-report.json", {"counts": counts, "total_sources": len(wavs), "assets": report})
    ctx.info("narrative-voices: %s" % counts)
    return {"counts": counts}
