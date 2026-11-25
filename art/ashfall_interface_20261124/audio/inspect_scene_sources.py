#!/usr/bin/env python3
"""Read-only: finds the AudioSources CityAudio and CombatHud play interface cues through in the saved scene,
and prints their volume, spatial blend and mixer group, so the new set's authored levels can be related to
what the game plays today. Writes existing_sources.json beside this script.

    python3 inspect_scene_sources.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNITY = HERE.parents[2] / "unity/AthenHill"
SCENE = UNITY / "Assets/AthenHill/Scenes/AthenHill.unity"
SCRIPTS = UNITY / "Assets/AthenHill/Scripts"


def guid_of(path):
    for line in Path(str(path) + ".meta").read_text().splitlines():
        if line.startswith("guid:"):
            return line.split(":", 1)[1].strip()
    raise ValueError(path)


def blocks(text):
    """Yields (fileID, classID, body) for every object document in the scene."""
    for m in re.finditer(r"^--- !u!(\d+) &(\d+).*?\n(.*?)(?=^--- !u!|\Z)", text, re.S | re.M):
        yield m.group(2), int(m.group(1)), m.group(3)


def main():
    text = SCENE.read_text(errors="replace")
    by_id = {fid: (cls, body) for fid, cls, body in blocks(text)}
    wanted = {
        "CityAudio": (guid_of(SCRIPTS / "CityAudio.cs"), ["confirmation", "travel", "steps", "ambience"]),
        "CombatHud": (guid_of(SCRIPTS / "Combat/CombatHud.cs"), ["feedbackAudio"]),
    }
    out = {}
    for name, (guid, fields) in wanted.items():
        for fid, (cls, body) in by_id.items():
            if cls != 114 or guid not in body:
                continue
            for field in fields:
                m = re.search(rf"^\s*{field}: \{{fileID: (\d+)", body, re.M)
                if not m or m.group(1) == "0":
                    out[f"{name}.{field}"] = None
                    continue
                src = by_id.get(m.group(1))
                if not src:
                    out[f"{name}.{field}"] = {"fileID": m.group(1), "note": "not a scene object (prefab instance?)"}
                    continue
                sb = src[1]

                def val(key, sb=sb):
                    mm = re.search(rf"^\s*{key}: (.*)$", sb, re.M)
                    return mm.group(1).strip() if mm else None

                # spatial blend lives in panLevelCustomCurve's first key
                pan = re.search(r"panLevelCustomCurve:.*?value: ([-\d.e]+)", sb, re.S)
                clip = re.search(r"m_audioClip: \{fileID: \d+, guid: ([0-9a-f]+)", sb)
                group = re.search(r"OutputAudioMixerGroup: \{fileID: (-?\d+)", sb)
                out[f"{name}.{field}"] = {
                    "volume": val("m_Volume"),
                    "pitch": val("m_Pitch"),
                    "spatial_blend": pan.group(1) if pan else None,
                    "stereo_pan": val("Pan2D"),
                    "priority": val("Priority"),
                    "mixer_group_fileID": group.group(1) if group else None,
                    "clip_guid": clip.group(1) if clip else None,
                }
            for key in ("hitTickVolume", "criticalTickVolume", "killTickVolume"):
                m = re.search(rf"^\s*{key}: (.*)$", body, re.M)
                if m:
                    out[f"{name}.{key}"] = m.group(1).strip()
    print(json.dumps(out, indent=1))
    (HERE / "existing_sources.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
