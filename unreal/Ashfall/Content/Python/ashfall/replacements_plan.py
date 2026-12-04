"""Replacement assets (contract 5, 2 Dec 2026): engine-free planning for the `replacements` step.

art/rodin_upgrades_20261201/ready/manifest.json maps a Unity `source_asset` to a Rodin GLB (bottom-centre pivot, metres,
identity, own 4K textures). For every static renderer whose mesh came from that source asset this works out, in Unity
space, where the replacement goes: the original's world bottom-centre, the original's yaw (its horizontal mesh axes, the
replacement's X matched to the closer-fitting one, plus a per-asset quarter-turn override after looking at the frames),
and ONE uniform scale from the original's world height. It also reports how the scaled footprint fits the original's
(the owner's rule: uniform scale only; a replacement that does not fit is not applied).

Unity-local replacement vertex = (-gltf.x, gltf.y, gltf.z) (glTFast convention, contract section 2), so placing it with a
Unity-space matrix converted by convert.unity_matrix_to_ue lands it where the plan says, as for every other mesh.
"""
import json
import math
import struct
from pathlib import Path

from . import paths

MANIFEST = paths.REPO / "art" / "rodin_upgrades_20261201" / "ready" / "manifest.json"
CONFIG = Path(__file__).with_name("replacements.json")   # per-asset {"on": bool, "yawOffset": deg, "note": str}
FIT_TOLERANCE = 0.15            # scaled footprint may differ from the original's by this fraction before "does not fit"


def load_manifest():
    m = json.loads(MANIFEST.read_text())
    return [a for a in m["assets"] if a.get("category") != "character"]


def load_config():
    try:
        return json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def glb_bounds(path):
    """(min, max) of POSITION over all primitives, glTF space (+Y up)."""
    b = Path(path).read_bytes()
    jl = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + jl])
    lo, hi = [1e30] * 3, [-1e30] * 3
    for mesh in js["meshes"]:
        for p in mesh["primitives"]:
            a = js["accessors"][p["attributes"]["POSITION"]]
            for i in range(3):
                lo[i] = min(lo[i], a["min"][i]); hi[i] = max(hi[i], a["max"][i])
    return lo, hi


def glb_images(path):
    """-> [(name, mime, bytes)] for the embedded images (copied out of the GLB container, not re-encoded)."""
    b = Path(path).read_bytes()
    jl = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + jl])
    bin_ = b[20 + jl + 8:]
    out = []
    for img in js.get("images", []):
        v = js["bufferViews"][img["bufferView"]]
        o = v.get("byteOffset", 0)
        out.append((img.get("name") or "image", img.get("mimeType", "image/png"), bin_[o:o + v["byteLength"]]))
    return out


def _mul(m, p):
    return (m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7],
            m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11])


def _col(m, j):
    return (m[j], m[4 + j], m[8 + j])


def original_frame(matrix, center, size):
    """World bottom-centre, height, and the two horizontal mesh axes (world unit XZ direction, world extent)."""
    corners = [_mul(matrix, (center[0] + sx * size[0] / 2, center[1] + sy * size[1] / 2, center[2] + sz * size[2] / 2))
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    ys = [c[1] for c in corners]
    cw = _mul(matrix, center)
    cols = [_col(matrix, j) for j in range(3)]
    lens = [math.sqrt(sum(x * x for x in c)) or 1e-9 for c in cols]
    vert = max(range(3), key=lambda j: abs(cols[j][1]) / lens[j])
    horiz = []
    for j in range(3):
        if j == vert:
            continue
        d = (cols[j][0], cols[j][2]); n = math.hypot(*d) or 1e-9
        horiz.append(((d[0] / n, d[1] / n), abs(size[j]) * lens[j]))
    return {"bottomCentre": (cw[0], min(ys), cw[2]), "height": max(ys) - min(ys), "horizontal": horiz}


def plan_instance(matrix, center, size, rep_lo, rep_hi, yaw_offset=0.0):
    """Unity-space placement of one replacement instance. Returns dict(matrix16, scale, yaw, fit)."""
    f = original_frame(matrix, center, size)
    rw, rh, rd = rep_hi[0] - rep_lo[0], rep_hi[1] - rep_lo[1], rep_hi[2] - rep_lo[2]
    s = f["height"] / rh if rh > 0 else 1.0
    (dA, wA), (dB, wB) = f["horizontal"]
    # replacement local X (width rw) along axis A or B, whichever makes both footprint ratios closer to 1
    def err(w1, w2):
        return abs(math.log(max(rw * s, 1e-6) / max(w1, 1e-6))) + abs(math.log(max(rd * s, 1e-6) / max(w2, 1e-6)))
    if err(wA, wB) <= err(wB, wA):
        d, ow, od = dA, wA, wB
    else:
        d, ow, od = dB, wB, wA
    # Unity yaw (about +Y, left-handed): local +X maps to (cos yaw, -sin yaw) in world XZ
    yaw = math.degrees(math.atan2(-d[1], d[0])) + float(yaw_offset)
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # local X negated in the GLB convention: Unity local (-gx, gy, gz); bottom-centre of the GLB box -> origin
    gcx, gcz = (rep_lo[0] + rep_hi[0]) / 2, (rep_lo[2] + rep_hi[2]) / 2
    off = (gcx, -rep_lo[1], -gcz)     # translate so the GLB bottom-centre sits at local 0 (in Unity local, x flips)
    bc = f["bottomCentre"]
    # M = T(bc) * R_y(yaw) * S(s) * T(off): rows of a Unity localToWorld matrix
    r = ((c, 0, sn), (0, 1, 0), (-sn, 0, c))
    lin = [[r[i][j] * s for j in range(3)] for i in range(3)]
    t = [bc[i] + sum(lin[i][j] * off[j] for j in range(3)) for i in range(3)]
    m16 = [lin[0][0], lin[0][1], lin[0][2], t[0], lin[1][0], lin[1][1], lin[1][2], t[1],
           lin[2][0], lin[2][1], lin[2][2], t[2], 0.0, 0.0, 0.0, 1.0]
    fit = {"width": round(rw * s / max(ow, 1e-6), 3), "depth": round(rd * s / max(od, 1e-6), 3),
           "originalM": [round(ow, 2), round(f["height"], 2), round(od, 2)],
           "replacementM": [round(rw * s, 2), round(rh * s, 2), round(rd * s, 2)]}
    fit["fits"] = all(abs(v - 1) <= FIT_TOLERANCE for v in (fit["width"], fit["depth"]))
    return {"matrix": m16, "scale": s, "yaw": yaw, "fit": fit}


def plan(scene):
    """-> [{id, sourceMeshKeys, glb, instances: [{renderer path, mesh key, plan}], fitsAll, config}]"""
    meshes = {m["key"]: m for m in scene["meshes"]}
    cfg = load_config()
    out = []
    for a in load_manifest():
        keys = [k for k, m in meshes.items() if m.get("sourceAssetPath") == a["source_asset"]]
        glb = paths.REPO / "art" / "rodin_upgrades_20261201" / a["ready_glb"]
        lo, hi = glb_bounds(glb)
        c = cfg.get(a["id"], {})
        inst = []
        for r in scene["renderers"]:
            if r["mesh"] in keys and not r.get("dynamicParent"):
                m = meshes[r["mesh"]]
                inst.append({"path": r["path"], "mesh": r["mesh"],
                             "plan": plan_instance(r["matrix"], m["boundsCenter"], m["boundsSize"], lo, hi,
                                                   c.get("yawOffset", 0.0))})
        out.append({"id": a["id"], "title": a.get("title"), "sourceMeshKeys": keys, "glb": str(glb), "glbBounds": [lo, hi],
                    "instances": inst, "fitsAll": bool(inst) and all(i["plan"]["fit"]["fits"] for i in inst),
                    "config": c})
    return out
