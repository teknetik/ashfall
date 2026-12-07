"""Step `combat-music`: import mastered ElevenLabs combat WAVs into /Game/Ashfall/Ported/Audio/Music/.

Reads SourceArt/Audio/CombatMusic/Final/Combat_*.wav, imports each as a USoundWave,
assigns /Game/Ashfall/Ported/Audio/_Atmosphere/SC_Music, sets looping=False, and saves.
"""
from pathlib import Path

from . import editor_helpers as EH

MUSIC_ROOT = "/Game/Ashfall/Ported/Audio/Music"
SC_MUSIC_PATH = "/Game/Ashfall/Ported/Audio/_Atmosphere/SC_Music"
_HERE = Path(__file__).resolve()
PROJECT_DIR = _HERE.parents[3]
FINAL_DIR = PROJECT_DIR / "SourceArt" / "Audio" / "CombatMusic" / "Final"


def run(ctx, opts, scene=None):
    import unreal
    force = bool(getattr(opts, "force", False))

    if not FINAL_DIR.exists():
        ctx.error("combat-music: missing %s" % FINAL_DIR)
        return {"counts": {"imported": 0, "skipped": 0, "failed": 1}}

    sc_music = unreal.EditorAssetLibrary.load_asset(SC_MUSIC_PATH)
    if sc_music is None:
        ctx.warn("combat-music: %s not found; SoundClass will remain default" % SC_MUSIC_PATH)

    wavs = sorted(FINAL_DIR.glob("Combat_*.wav"))
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}

    for src in wavs:
        dest = "%s/%s" % (MUSIC_ROOT, src.stem)
        if not EH.asset_is_stale(dest, src, force, PROJECT_DIR):
            counts["skipped"] += 1
            report[dest] = "skipped"
            continue
        try:
            objs = EH.import_asset(src, dest)
            wave = next((o for o in objs if isinstance(o, unreal.SoundWave)), None)
            if wave is None:
                raise RuntimeError("no SoundWave produced (got %s)" % [type(o).__name__ for o in objs])
            wave.set_editor_property("looping", False)
            if sc_music is not None:
                wave.set_editor_property("sound_class_object", sc_music)
            if not EH.save_asset(wave):
                raise RuntimeError("save_loaded_asset returned False")
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(exc)
            ctx.error("combat-music: %s failed" % dest, exc)

    ctx.write_json("combat-music-report.json", {"counts": counts, "total_sources": len(wavs), "assets": report})
    ctx.info("combat-music: %s" % counts)
    return {"counts": counts}
