"""Repository paths, Unreal content paths and the write guard. Engine-free."""
import os
import re
from pathlib import Path

_HERE = Path(__file__).resolve()
# .../ao2/unreal/Ashfall/Content/Python/ashfall/paths.py
PROJECT_DIR = Path(os.environ.get("ASHFALL_PROJECT_DIR", _HERE.parents[3]))
REPO = Path(os.environ.get("ASHFALL_REPO", _HERE.parents[5]))
CONTENT_DIR = PROJECT_DIR / "Content"
STATE = Path(os.environ.get("ASHFALL_STATE", Path.home() / ".local/state/ward-programme/unreal-slice"))
IMPORT_STATE = STATE / "import-state"   # stable files shared between runs (calibration report, place manifest)

PORT = REPO / "port"
EXPORT = PORT / "export"
SCENE_JSON = EXPORT / "scene.json"
CALIBRATION_JSON = EXPORT / "calibration" / "scene.json"
CHARACTERS_JSON = EXPORT / "characters" / "characters.json"
DATA_DIR = PORT / "data"
DATA_JSON_DEST = CONTENT_DIR / "Ashfall" / "Data" / "Json"
UNITY_AUDIO_ROOT = REPO / "unity" / "AthenHill" / "Assets" / "AthenHill" / "Audio"
UNITY_ASSETS_PREFIX = "unity/AthenHill/"   # repo-relative prefix in front of a Unity "Assets/..." path

# --- Unreal content paths (contract section 5) ---------------------------------------------------------
PORTED = "/Game/Ashfall/Ported"
MESHES = PORTED + "/Meshes"
TEXTURES = PORTED + "/Textures"
DEFAULT_TEXTURES = TEXTURES + "/Defaults"
MATERIALS = PORTED + "/Materials"
AUDIO = PORTED + "/Audio"
CHARACTERS = PORTED + "/Characters"
MASTERS = "/Game/Ashfall/Materials"
MPC = MASTERS + "/MPC_Ward"
MAP_WARD = "/Game/Ashfall/Maps/L_Ward"
CALIBRATION = "/Game/Ashfall/Calibration"
MAP_CALIBRATION = CALIBRATION + "/L_Calibration"
CALIBRATION_MESHES = CALIBRATION + "/Meshes"

# Everything the importer may create, overwrite or delete. Anything else is refused.
_WRITABLE_PREFIXES = (PORTED + "/", CALIBRATION + "/")
_WRITABLE_EXACT_PATTERNS = (re.compile(r"^/Game/Ashfall/Materials/M_Ward[A-Za-z0-9_]*$"),
                            re.compile(r"^/Game/Ashfall/Materials/MPC_Ward$"),
                            re.compile(r"^/Game/Ashfall/Maps/L_Ward$"))


class WriteRefused(RuntimeError):
    pass


def object_path_to_package(path):
    """'/Game/A/B.B' or '/Game/A/B' -> '/Game/A/B'."""
    return path.split(".", 1)[0]


def is_writable(path):
    p = object_path_to_package(path)
    return p.startswith(_WRITABLE_PREFIXES) or any(r.match(p) for r in _WRITABLE_EXACT_PATTERNS)


def assert_writable(path):
    if not is_writable(path):
        raise WriteRefused("importer refuses to write outside its folders: %s" % path)
    return path


_NAME_BAD = re.compile(r"[^A-Za-z0-9_]")


def asset_name(prefix, key):
    """'SM', '<guid>_-123' -> 'SM_<guid>_n123'. Deterministic; '-' (negative local ids) becomes 'n'."""
    return "%s_%s" % (prefix, _NAME_BAD.sub("_", str(key).replace("-", "n")))


def mesh_path(key, root=MESHES):
    n = asset_name("SM", key)
    return "%s/%s" % (root, n)


def texture_path(key):
    return "%s/%s" % (TEXTURES, asset_name("T", key))


def material_instance_path(key):
    return "%s/%s" % (MATERIALS, asset_name("MI", key))


def master_path(name):
    return "%s/%s" % (MASTERS, name)


def character_folder(char_id):
    return "%s/%s" % (CHARACTERS, _NAME_BAD.sub("_", char_id))


def character_mesh_path(char_id):
    return "%s/SK_%s" % (character_folder(char_id), _NAME_BAD.sub("_", char_id))


def character_anim_path(char_id, role):
    cid = _NAME_BAD.sub("_", char_id)
    return "%s/A_%s_%s" % (character_folder(char_id), cid, _NAME_BAD.sub("_", role))


_AUDIO_PREFIX = "Assets/AthenHill/Audio/"
_AUDIO_BAD = re.compile(r"[^A-Za-z0-9_/]")


def audio_asset_path(unity_path):
    """Contract section 5 audio rule. Accepts 'Assets/...' or a repo-relative 'unity/AthenHill/Assets/...' path."""
    p = unity_path.replace("\\", "/")
    i = p.find(_AUDIO_PREFIX)
    if i < 0:
        # contract 5 (2 Dec 2026): audio outside Assets/AthenHill/Audio goes to Audio/_Other/<path below AthenHill>
        j = p.find("Assets/AthenHill/")
        if j < 0:
            raise ValueError("not under Assets/AthenHill: %s" % unity_path)
        rel = p[j + len("Assets/AthenHill/"):]
        rel = rel.rsplit(".", 1)[0] if "." in rel.rsplit("/", 1)[-1] else rel
        return AUDIO + "/_Other/" + _AUDIO_BAD.sub("_", rel)
    rel = p[i + len(_AUDIO_PREFIX):]
    rel = rel.rsplit(".", 1)[0] if "." in rel.rsplit("/", 1)[-1] else rel
    return AUDIO + "/" + _AUDIO_BAD.sub("_", rel)


def unity_asset_to_repo_file(unity_path):
    """'Assets/AthenHill/...' -> absolute file; repo-relative paths pass through."""
    p = unity_path.replace("\\", "/")
    if p.startswith("Assets/"):
        return REPO / UNITY_ASSETS_PREFIX / p
    return REPO / p


def repo_file(rel):
    return REPO / rel


def content_file(package_path):
    """'/Game/X/Y' -> <Project>/Content/X/Y.uasset (or .umap for maps)."""
    pkg = object_path_to_package(package_path)
    if not pkg.startswith("/Game/"):
        raise ValueError("not a /Game path: %s" % package_path)
    base = CONTENT_DIR / pkg[len("/Game/"):]
    umap = base.with_suffix(".umap")
    return umap if umap.exists() else base.with_suffix(".uasset")


def is_newer_than(package_path, source_file):
    """True when the saved asset exists on disk and is newer than its source file (resumable imports)."""
    f = content_file(package_path)
    try:
        return f.stat().st_mtime >= Path(source_file).stat().st_mtime
    except OSError:
        return False
