"""Step `data`: port/data/*.json -> Content/Ashfall/Data/Json/, and every WAV the data or the scene refers to
(plus the footstep and ambience folders) -> SoundWaves at the contract audio path.

The JSON copy and the WAV discovery are engine-free (collect_wavs); only the SoundWave import needs the editor.
"""
import json
import re
import shutil
from pathlib import Path

from . import paths, units

_WAV = re.compile(r"\.wav$", re.IGNORECASE)
_EXTRA_AUDIO_DIR = re.compile(r"(footstep|ambien)", re.IGNORECASE)


def copy_json(ctx=None):
    src_dir, dest = paths.DATA_DIR, paths.DATA_JSON_DEST
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    # top level plus sub-folders (assembly/, assembly/text/; 2 Dec 2026), same relative layout
    for f in sorted(src_dir.rglob("*.json")):
        rel = f.relative_to(src_dir)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_bytes() != f.read_bytes():
            shutil.copy2(f, target)
        copied.append(rel.as_posix())
    stale = [f.name for f in dest.glob("*.json") if not (src_dir / f.name).exists()]
    if stale and ctx is not None:  # reported, never deleted: other areas may keep files there
        ctx.warn("JSON in %s without a port/data source: %s" % (dest, stale))
    return copied


def _walk_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _walk_strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_strings(v)


def collect_wavs(scene=None):
    """-> OrderedDict asset path -> source file (absolute). Includes data references, scene audioSources and every
    WAV under an Audio sub-folder whose name mentions footsteps or ambience."""
    found = {}

    def add(unity_path):
        try:
            dest = paths.audio_asset_path(unity_path)
        except ValueError:
            return
        found.setdefault(dest, paths.unity_asset_to_repo_file(unity_path))

    for f in sorted(paths.DATA_DIR.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        for s in _walk_strings(data):
            if _WAV.search(s):
                add(s)
    for a in (scene or {}).get("audioSources", []):
        if a.get("clip"):
            add(a["clip"])
    root = paths.UNITY_AUDIO_ROOT
    if root.exists():
        for d in sorted(p for p in root.rglob("*") if p.is_dir() and _EXTRA_AUDIO_DIR.search(p.name)):
            for w in sorted(d.rglob("*")):
                if w.is_file() and _WAV.search(w.name):
                    add("Assets/AthenHill/Audio/" + w.relative_to(root).as_posix())
    # Voice folders re-recorded with eleven_v3 (2 Dec 2026), imported whole so the systems that use them find them.
    for rel in VOICE_FOLDERS:
        d = paths.REPO / paths.UNITY_ASSETS_PREFIX / rel
        if d.exists():
            for w in sorted(d.rglob("*")):
                if w.is_file() and _WAV.search(w.name):
                    add(w.relative_to(paths.REPO / paths.UNITY_ASSETS_PREFIX).as_posix())
    return dict(sorted(found.items()))


VOICE_FOLDERS = ("Assets/AthenHill/Audio/ElevenLabs/NpcVoices", "Assets/AthenHill/Audio/ElevenLabs/NpcBarks",
                 "Assets/AthenHill/Audio/ElevenLabs/WardenRescue", "Assets/AthenHill/Audio/ElevenLabs/OrderVoices",
                 "Assets/AthenHill/Audio/ElevenLabs/Bench/Voice", "Assets/AthenHill/Audio/ElevenLabs/Bench/Tutor",
                 "Assets/AthenHill/Art/KaraveenVehicles20261128/Audio/MissionVoices",
                 "Assets/AthenHill/Resources/PipVoice")


def run(ctx, opts, scene=None):
    from . import scene as S, ue  # editor-only imports
    import unreal

    copied = copy_json(ctx)
    ctx.info("copied %d data files to %s" % (len(copied), paths.DATA_JSON_DEST))
    if scene is None and paths.SCENE_JSON.exists():
        scene = S.load_valid(opts.scene)[0]
    wavs = collect_wavs(scene)
    items = list(wavs.items())[:opts.limit] if opts.limit else list(wavs.items())
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}
    for i, (dest, src) in enumerate(items):
        if not Path(src).exists():
            counts["failed"] += 1
            report[dest] = "missing source %s" % src
            ctx.error("audio source missing: %s" % src)
            continue
        if not opts.force and ue.exists(dest) and paths.is_newer_than(dest, src):
            counts["skipped"] += 1
            continue
        try:
            objs = ue.import_file(src, dest)
            wave = next((o for o in objs if isinstance(o, unreal.SoundWave)), None)
            if wave is None:
                raise RuntimeError("no SoundWave produced")
            ue.save(wave)
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as e:
            counts["failed"] += 1
            report[dest] = str(e)
            ctx.error("audio %s failed" % dest, e)
        if (i + 1) % units.MESH_BATCH_SIZE == 0:
            ue.gc()
    ue.gc()
    ctx.write_json("data-report.json", {"json": copied, "audio": report, "counts": counts})
    ctx.info("audio: %s" % counts)
    return {"counts": counts, "json": len(copied)}
