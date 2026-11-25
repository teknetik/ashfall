#!/usr/bin/env python3
"""Write attach.json (where the device sits on the player's left forearm) and check the exported .glb files.

Run (after export_device.py): python3 attach_data.py
Reads the bone frames straight from colonist.glb and TS_FPArms.glb (glTF space: metres, +Y up, character faces +Z).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb_nodes  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BODY = os.path.join(REPO, "unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb")
FPARMS = os.path.join(REPO, "unity/AthenHill/Assets/AthenHill/Art/Armour/TutorialSet/TS_FPArms.glb")


def quat(R):
    """Rotation matrix -> (x, y, z, w)."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w, x, y, z = 0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        w, x, y, z = (R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        w, x, y, z = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        w, x, y, z = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q) * (1 if q[3] >= 0 else -1)


def euler_zxy_deg(R):
    """Unity-style Euler (applied Z, then X, then Y), degrees, for a left-handed rotation matrix."""
    x = math.asin(max(-1.0, min(1.0, -R[1, 2])))
    y = math.atan2(R[0, 2], R[2, 2])
    z = math.atan2(R[1, 0], R[1, 1])
    return [math.degrees(v) % 360 for v in (x, y, z)]


def pose_entry(M):
    R = M[:3, :3]
    t = M[:3, 3]
    S = np.diag([-1.0, 1.0, 1.0])
    Ru = S @ R @ S
    q = quat(R)
    return {
        "gltf": {"position_m": [round(float(v), 6) for v in t], "rotation_xyzw": [round(float(v), 6) for v in q]},
        "unity": {"localPosition_m": [round(float(-t[0]), 6), round(float(t[1]), 6), round(float(t[2]), 6)],
                  "localRotation_xyzw": [round(float(q[0]), 6), round(float(-q[1]), 6), round(float(-q[2]), 6),
                                         round(float(q[3]), 6)],
                  "localEulerAngles_deg": [round(v, 3) for v in euler_zxy_deg(Ru)]},
    }


def glb_report(path):
    d = glb_nodes.load(path)
    js, binc = d["json"], d["bin"]
    out = {"file": os.path.basename(path), "bytes": os.path.getsize(path), "nodes": {}, "meshes": {}}
    for i, n in enumerate(js["nodes"]):
        w = d["world"][i]
        out["nodes"][d["names"][i]] = {"world_pos_m": [round(float(v), 6) for v in w[:3, 3]],
                                       "world_z_axis": [round(float(v), 5) for v in (w[:3, 2] / np.linalg.norm(w[:3, 2]))],
                                       "mesh": js["meshes"][n["mesh"]]["name"] if "mesh" in n else None}
    total = 0
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for m in js["meshes"]:
        prims = []
        for p in m["primitives"]:
            nt = js["accessors"][p["indices"]]["count"] // 3
            total += nt
            mat = js["materials"][p["material"]]["name"] if "material" in p else None
            acc = js["accessors"][p["attributes"]["POSITION"]]
            lo = np.minimum(lo, acc["min"])
            hi = np.maximum(hi, acc["max"])
            prims.append({"material": mat, "triangles": nt, "attributes": sorted(p["attributes"].keys())})
        out["meshes"][m["name"]] = prims
    out["triangles"] = total
    out["bbox_m"] = {"min": [round(float(v), 5) for v in lo], "max": [round(float(v), 5) for v in hi]}
    out["materials"] = []
    for m in js["materials"]:
        e = {"name": m["name"]}
        pbr = m.get("pbrMetallicRoughness", {})
        e["baseColorTexture"] = "baseColorTexture" in pbr
        e["metallicRoughnessTexture"] = "metallicRoughnessTexture" in pbr
        e["normalTexture"] = "normalTexture" in m
        e["occlusionTexture"] = "occlusionTexture" in m
        if "emissiveFactor" in m:
            e["emissiveTexture"] = "emissiveTexture" in m
            e["emissiveFactor"] = m["emissiveFactor"]
            e["emissiveStrength"] = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get(
                "emissiveStrength", 1.0)
        out["materials"].append(e)
    out["images"] = []
    for im in js.get("images", []):
        entry = {"name": im.get("name"), "mimeType": im.get("mimeType")}
        if "bufferView" in im and binc is not None:
            bv = js["bufferViews"][im["bufferView"]]
            head = binc[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + 24]
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                entry["size_px"] = [int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")]
            entry["bytes"] = bv["byteLength"]
        out["images"].append(entry)
    return out


def mark_measure(path):
    """Read the mark's vertices back from an exported file (device frame, glTF axes) and say which way it points."""
    d = glb_nodes.load(path)
    js = d["json"]
    i = d["names"].index("AnchorMark")
    mesh = js["meshes"][js["nodes"][i]["mesh"]]
    P = np.vstack([glb_nodes.accessor(js, d["bin"], p["attributes"]["POSITION"]) for p in mesh["primitives"]])
    Wm = d["world"][i]
    P = P.astype(np.float64) @ Wm[:3, :3].T + Wm[:3, 3]
    x = P[:, 0]
    n_lo, n_hi = int((x < x.min() + 1e-5).sum()), int((x > x.max() - 1e-5).sum())
    tip = P[int(x.argmin())]
    # the V has one vertex at its point and four along its open top (two leg ends)
    assert n_lo == 1 and n_hi == 4 and abs(tip[2]) < 1e-5, "the exported mark is not a V pointing to device -X"
    return {"vertices": int(len(P)), "point_vertex_m": [round(float(v), 5) for v in tip],
            "vertices_at_min_x": n_lo, "vertices_at_max_x": n_hi,
            "x_range_m": [round(float(x.min()), 5), round(float(x.max()), 5)],
            "z_range_m": [round(float(P[:, 2].min()), 5), round(float(P[:, 2].max()), 5)],
            "height_above_origin_m": round(float(P[:, 1].mean()), 5),
            "reads": "one vertex at the least X (the V's point) and four at the greatest X (its open top)"}


def main():
    m = json.load(open(os.path.join(HERE, "work", "arm_measure.json")))
    info = json.load(open(os.path.join(HERE, "work", "build_info.json")))
    lay = info["layout_mm"]
    per10 = m["skin_weights"]["per_10mm"]
    w10 = per10["0"]
    w_rest = min(v["forearm_min"] for k, v in per10.items() if 10 <= int(k) < lay["sleeve"][1])
    fit_st = json.load(open(os.path.join(HERE, "work", "arm_fit.json")))["stations"]
    excess = max(x["smooth_excess_max_mm"] for x in fit_st if lay["sleeve"][0] - 5 <= x["s_mm"] <= lay["sleeve"][1])
    body = glb_nodes.load(BODY)
    ix = {n: i for i, n in enumerate(body["names"])}
    W = np.array(m["wrist_joint"])
    a = np.array(m["axis_toward_hand"])
    dv = np.array(m["dorsal"])
    u = np.array(m["ulnar"])
    k = info["slope_k"]
    N = math.sqrt(1 + k * k)
    s0, h0 = info["s0_mm"] / 1000.0, info["h0_mm"] / 1000.0
    O = W - a * s0 + dv * h0
    X, Y, Z = u, (a * k + dv) / N, (a - dv * k) / N  # device glTF axes in body space
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = X, Y, Z, O
    assert abs(np.linalg.det(M[:3, :3]) - 1) < 1e-6
    res = {}
    for bone in ("LeftForeArm", "LeftHand"):
        B = body["world"][ix[bone]]
        sc = [float(np.linalg.norm(B[:3, c])) for c in range(3)]
        L = np.linalg.inv(B) @ M
        res[bone] = pose_entry(L)
        res[bone]["bone_world_scale"] = [round(v, 6) for v in sc]
    # first-person arms: same rig?
    fp = glb_nodes.load(FPARMS)
    fpix = {n: i for i, n in enumerate(fp["names"])}
    fp_cmp = {}
    for bone in ("LeftForeArm", "LeftHand"):
        if bone in fpix:
            diff = np.abs(fp["world"][fpix[bone]] - body["world"][ix[bone]]).max()
            fp_cmp[bone] = {"present": True, "max_abs_difference_of_world_matrix": float(diff)}
        else:
            fp_cmp[bone] = {"present": False}

    st = {s["s_mm"]: s for s in m["stations"]}
    wrist_dims = [{"s_mm": s, "width_mm": round(st[s]["width_mm"], 1), "thickness_mm": round(st[s]["thickness_mm"], 1),
                   "circumference_mm": round(st[s]["circumference_mm"], 1)} for s in range(0, 125, 10) if s in st]

    lod = {p: glb_report(os.path.join(HERE, p)) for p in ("AnchorDevice_LOD0.glb", "AnchorDevice_LOD1.glb")}
    pose_path = os.path.join(HERE, "work", "review_pose.json")
    pose = json.load(open(pose_path)) if os.path.exists(pose_path) else None  # written by render_review.py
    em = lod["AnchorDevice_LOD0.glb"]["nodes"].get("Emitter", {})
    throw = em.get("world_z_axis")
    elev_dev = math.degrees(math.atan2(throw[1], throw[2])) if throw else None
    # throw elevation relative to the forearm axis, in body space
    if throw:
        t_body = M[:3, :3] @ np.array(throw)
        elev_fore = math.degrees(math.asin(float(t_body @ dv) / np.linalg.norm(t_body)))
    else:
        elev_fore = None

    # the game mounts the device from the first export's values: show that this build still matches them
    first_path = os.path.join(HERE, "work", "first_export", "attach.json")
    vs_first = None
    if os.path.exists(first_path):
        first = json.load(open(first_path))["attach"]
        vs_first = {}
        for bone in res:
            p0, p1 = np.array(first[bone]["gltf"]["position_m"]), np.array(res[bone]["gltf"]["position_m"])
            q0, q1 = np.array(first[bone]["gltf"]["rotation_xyzw"]), np.array(res[bone]["gltf"]["rotation_xyzw"])
            q0, q1 = q0 / np.linalg.norm(q0), q1 / np.linalg.norm(q1)  # both are stored rounded to six places
            ang = 2 * math.degrees(math.acos(min(1.0, abs(float(np.dot(q0, q1))))))
            vs_first[bone] = {"position_difference_mm": round(float(np.linalg.norm(p1 - p0)) * 1000, 4),
                              "rotation_difference_deg": round(ang, 4)}

    out = {
        "units": "metres, degrees; quaternions (x, y, z, w)",
        "spaces": {
            "device": "AnchorDevice root of the .glb: origin = centre of the module's underside; +X toward the "
                      "little finger (ulnar), +Y out of the back of the forearm (dorsal, 'up' on the device), +Z along "
                      "the forearm toward the hand. glTF is right-handed; Unity (glTFast) mirrors X on import.",
            "gltf": "values in the 'gltf' blocks are in the right-handed glTF frame of the bone",
            "unity": "values in the 'unity' blocks are the same transform after glTFast's X mirror, ready for "
                     "Transform.localPosition / localRotation under the imported bone. Not verified in Unity.",
        },
        "body_file": os.path.relpath(BODY, REPO),
        "bones": {"forearm": "LeftForeArm", "hand": "LeftHand"},
        "recommended_parent": "LeftForeArm",
        "why": "The module spans %.0f-%.0f mm and the sleeve %.1f-%.0f mm from the wrist joint. From 10 mm up the "
               "skin is bound %.0f-100 %% to LeftForeArm; in the first 10 mm %.0f-100 %% (mean %.0f %%), the rest to "
               "LeftHand. Parented to LeftHand the device would swing with every wrist bend and slide over the forearm "
               "skin. The rig has no twist bones, so the forearm skin near the wrist does not rotate with the hand "
               "either: the rigid device stays seated. The sleeve's distal edge (%.1f mm from the joint) is where a "
               "bent wrist meets it: see renders/anchor_wrist_extension.png and anchor_wrist_flexion.png."
               % (lay["module"][0], lay["module"][1], lay["sleeve"][0], lay["sleeve"][1], 100 * w_rest, 100 * w10["forearm_min"],
                  100 * w10["forearm_mean"], lay["sleeve"][0]),
        "mark": {
            "node": "AnchorMark",
            "material": "AnchorScreenMark",
            "shape": "inverted A (the owner's choice, 24 Nov 2026): a V with the small solid triangle in its open top",
            "anatomy": "the V's point faces the thumb side of the forearm (radial); its open top faces the "
                       "little-finger side (ulnar)",
            "gltf_device_axes": {"open_top": [1.0, 0.0, 0.0], "point": [-1.0, 0.0, 0.0],
                                 "screen_normal": [0.0, 1.0, 0.0]},
            "unity_device_axes": {"open_top": [-1.0, 0.0, 0.0], "point": [1.0, 0.0, 0.0],
                                  "screen_normal": [0.0, 1.0, 0.0],
                                  "note": "after glTFast's X mirror; not verified in Unity"},
            "as_seen_in_first_person": "left forearm across the lower view from left to right, hand on the right, back "
                                       "of the wrist toward the eye: the little-finger side is the far side, so it is up "
                                       "in the view and the V's point is toward the bottom of the view",
            "lettering": "the printed word ANCHOR on the screen layer (AnchorGlass emission map) is upright in that "
                         "same view: its up is device +X in glTF, like the mark's open top",
            "measured_from_glb": {p: mark_measure(os.path.join(HERE, p))
                                  for p in ("AnchorDevice_LOD0.glb", "AnchorDevice_LOD1.glb")},
            "review_pose": pose,
        },
        "emissive": {
            "note": "flat emissive colours with KHR_materials_emissive_strength; the strengths are values for the "
                    "review renders (tonemapped, with bloom). Code should drive them: on a camera without tonemapping "
                    "a strength above 1 clips these colours toward white. AnchorGlass carries the printed screen layer "
                    "as an emission map.",
            "materials": {m["name"]: {"emissiveFactor": m["emissiveFactor"], "emissiveStrength": m["emissiveStrength"],
                                      "emissiveTexture": m["emissiveTexture"]}
                          for m in lod["AnchorDevice_LOD0.glb"]["materials"] if "emissiveFactor" in m},
        },
        "attach": res,
        "mount_vs_first_export": {"note": "the device frame is locked to the export of 24 Nov 2026 16:50 "
                                          "(build_device.FRAME_LOCK), which the game mounts; differences are rounding",
                                  "differences": vs_first},
        "device_in_body_gltf_rest": pose_entry(M)["gltf"],
        "fit": {
            "module_from_wrist_mm": list(lay["module"]),
            "module_distal_edge_from_wrist_mm": lay["module"][0],
            "sleeve_from_wrist_mm": list(lay["sleeve"]),
            "note_distal_edge": "brief asked for about 25 mm; the module's metal starts at %.0f mm and the webbing "
                                "sleeve covers the body's own wrist band from %.1f mm" % (lay["module"][0],
                                                                                         lay["sleeve"][0]),
            "device_tilt_from_forearm_axis_deg": round(info["tilt_deg"], 3),
            "tilt_note": "the forearm thickens toward the elbow, so the device's local +Z points %.1f deg down from "
                         "the forearm axis toward the hand. Origin and tilt are locked to the first export (a "
                         "least-squares fit of the top surface over 31-89 mm), so the mount did not move when the "
                         "module grew to %.0f-%.0f mm" % (info["tilt_deg"], lay["module"][0], lay["module"][1]),
            "clearance_mm": {"sleeve_to_skin": lay["sleeve_offsets"][0], "links_to_skin": lay["link_offsets"][0],
                             "module_underside_to_skin": 4.0, "safety_in_envelope": 0.3,
                             "envelope_note": "clearances are from a smoothed upper envelope of the measured "
                                              "sections (arm_fit.py), never inside the skin and up to %.1f mm outside "
                                              "it where the skin is lumpy (the body's own wrist band)" % excess},
            "sleeve_thickness_mm": round(lay["sleeve_offsets"][1] - lay["sleeve_offsets"][0], 2),
            "wrist_dimensions_rest_pose": wrist_dims,
            "wrist_note": "s_mm is the distance from the LeftHand joint toward the elbow along the forearm bone axis; "
                          "width is across (radial-ulnar), thickness is dorsal-palmar; the body's wrist band adds "
                          "about 6 mm of thickness between 5 and 30 mm",
        },
        "emitter": {
            "node": "Emitter",
            "position_in_device_m": em.get("world_pos_m"),
            "throw_axis_in_device": throw,
            "throw_elevation_from_device_axis_deg": round(elev_dev, 3) if elev_dev is not None else None,
            "throw_elevation_from_forearm_axis_deg": round(elev_fore, 3) if elev_fore is not None else None,
        },
        "first_person_arms": {"file": os.path.relpath(FPARMS, REPO), "bone_frames_vs_body": fp_cmp},
        "files": lod,
    }
    json.dump(out, open(os.path.join(HERE, "attach.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("attach", "mount_vs_first_export", "mark", "emitter", "first_person_arms")},
                     indent=1))
    print("LOD0 tris", lod["AnchorDevice_LOD0.glb"]["triangles"], "LOD1 tris", lod["AnchorDevice_LOD1.glb"]["triangles"])
    print("RESULT ok")


if __name__ == "__main__":
    main()
