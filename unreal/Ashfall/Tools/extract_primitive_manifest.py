#!/usr/bin/env python3
"""Extract exact world placements and source primitive pieces for all standalone
placeholder primitive objects in archive/unity-r17-final:unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity.

Outputs:
  unreal/Ashfall/SourceArt/RodinPrimitives/placement_manifest.json

Pure Python 3 (stdlib only, no Unreal Editor required).
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_PATH = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "RodinPrimitives" / "placement_manifest.json"
UNITY_SCENE_REV = "archive/unity-r17-final:unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity"

PRIM_IDS = {
    "10202": ("Cube", "/Game/Ashfall/Ported/Meshes/SM_builtin_cube"),
    "10206": ("Cylinder", "/Game/Ashfall/Ported/Meshes/SM_builtin_cylinder"),
    "10207": ("Sphere", "/Game/Ashfall/Ported/Meshes/SM_builtin_sphere"),
    "10208": ("Capsule", "/Game/Ashfall/Ported/Meshes/SM_builtin_capsule"),
    "10209": ("Plane", "/Game/Ashfall/Ported/Meshes/SM_builtin_plane"),
    "10210": ("Quad", "/Game/Ashfall/Ported/Meshes/SM_builtin_quad"),
}


# ---------------------------------------------------------------------------
# Minimal Unity basis / quaternion helpers matching content/python/ashfall/convert.py
# ---------------------------------------------------------------------------

def q_norm(q):
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return tuple(c / n for c in q)


def q_to_mat3(q):
    x, y, z, w = q_norm(q)
    return (
        (1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)),
        (2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)),
        (2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)),
    )


def mat3_to_quat(r):
    tr = r[0][0] + r[1][1] + r[2][2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        q = ((r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s, 0.25 * s)
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2]) * 2.0
        q = (0.25 * s, (r[0][1] + r[1][0]) / s, (r[0][2] + r[2][0]) / s, (r[2][1] - r[1][2]) / s)
    elif r[1][1] > r[2][2]:
        s = math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2]) * 2.0
        q = ((r[0][1] + r[1][0]) / s, 0.25 * s, (r[1][2] + r[2][1]) / s, (r[0][2] - r[2][0]) / s)
    else:
        s = math.sqrt(1.0 + r[2][2] - r[0][0] - r[1][1]) * 2.0
        q = ((r[0][2] + r[2][0]) / s, (r[1][2] + r[2][1]) / s, 0.25 * s, (r[1][0] - r[0][1]) / s)
    q = q_norm(q)
    return q if q[3] >= 0.0 else tuple(-c for c in q)


def trs_mat4(p, q, s):
    r = q_to_mat3(q)
    return (
        (r[0][0] * s[0], r[0][1] * s[1], r[0][2] * s[2], p[0]),
        (r[1][0] * s[0], r[1][1] * s[1], r[1][2] * s[2], p[1]),
        (r[2][0] * s[0], r[2][1] * s[1], r[2][2] * s[2], p[2]),
        (0.0, 0.0, 0.0, 1.0),
    )


def mm4(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)) for i in range(4))


def mp4(m, v):
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2] + m[0][3],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2] + m[1][3],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2] + m[2][3],
    )


def unity_to_ue_pt(p):
    return [-round(p[0] * 100.0, 3), round(p[2] * 100.0, 3), round(p[1] * 100.0, 3)]


def unity_quat_to_ue(q):
    return [round(-q[0], 6), round(q[2], 6), round(q[1], 6), round(q[3], 6)]


def world_quat_from_mat4(m):
    cols = []
    for c in range(3):
        v = (m[0][c], m[1][c], m[2][c])
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        cols.append((v[0] / n, v[1] / n, v[2] / n))
    # Orthonormalize
    e0 = cols[0]
    d01 = sum(e0[i] * cols[1][i] for i in range(3))
    e1 = tuple(cols[1][i] - d01 * e0[i] for i in range(3))
    n1 = math.sqrt(sum(x * x for x in e1)) or 1.0
    e1 = tuple(x / n1 for x in e1)
    e2 = (
        e0[1] * e1[2] - e0[2] * e1[1],
        e0[2] * e1[0] - e0[0] * e1[2],
        e0[0] * e1[1] - e0[1] * e1[0],
    )
    rot = ((e0[0], e1[0], e2[0]), (e0[1], e1[1], e2[1]), (e0[2], e1[2], e2[2]))
    return mat3_to_quat(rot)


def parse_unity_primitives():
    raw = subprocess.check_output(["git", "show", UNITY_SCENE_REV]).decode("utf-8", errors="replace")
    docs = re.split(r"(?m)^--- !u!", raw)
    go_name, go_active = {}, {}
    tf_go, tf_parent, tf_pos, tf_rot, tf_scale = {}, {}, {}, {}, {}
    mf_go, mr_go = {}, {}

    for d in docs[1:]:
        m = re.match(r"(\d+) &(-?\d+)", d)
        if not m:
            continue
        cls, fid = m.group(1), m.group(2)
        if cls == "1":
            nm = re.search(r"(?m)^  m_Name: (.*)$", d)
            ac = re.search(r"(?m)^  m_IsActive: (\d)", d)
            go_name[fid] = nm.group(1).strip() if nm else ""
            go_active[fid] = (ac.group(1) == "1") if ac else True
        elif cls == "4":
            gm = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", d)
            fm = re.search(r"m_Father: \{fileID: (-?\d+)\}", d)
            pm = re.search(r"m_LocalPosition: \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}", d)
            rm = re.search(r"m_LocalRotation: \{x: ([^,]+), y: ([^,]+), z: ([^,]+), w: ([^}]+)\}", d)
            sm = re.search(r"m_LocalScale: \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}", d)
            if gm:
                tf_go[fid] = gm.group(1)
            if fm and fm.group(1) != "0":
                tf_parent[fid] = fm.group(1)
            tf_pos[fid] = (float(pm.group(1)), float(pm.group(2)), float(pm.group(3))) if pm else (0.0, 0.0, 0.0)
            tf_rot[fid] = (float(rm.group(1)), float(rm.group(2)), float(rm.group(3)), float(rm.group(4))) if rm else (0.0, 0.0, 0.0, 1.0)
            tf_scale[fid] = (float(sm.group(1)), float(sm.group(2)), float(sm.group(3))) if sm else (1.0, 1.0, 1.0)
        elif cls == "33":
            if "0000000000000000e000000000000000" in d:
                mm = re.search(r"m_Mesh: \{fileID: (\d+), guid: 0000000000000000e000000000000000", d)
                gm = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", d)
                if mm and gm and mm.group(1) in PRIM_IDS:
                    mf_go[gm.group(1)] = PRIM_IDS[mm.group(1)]
        elif cls == "23":
            gm = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", d)
            em = re.search(r"(?m)^  m_Enabled: (\d)", d)
            if gm:
                mr_go[gm.group(1)] = (em.group(1) == "1") if em else True

    go_tf = {g: t for t, g in tf_go.items()}

    def world_mat(tid):
        chain, seen = [], set()
        while tid and tid not in seen:
            seen.add(tid)
            chain.append(tid)
            tid = tf_parent.get(tid)
        m = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        for t in reversed(chain):
            m = mm4(m, trs_mat4(tf_pos[t], tf_rot[t], tf_scale[t]))
        return m

    def full_path(gid):
        parts, active, t, seen = [], True, go_tf.get(gid), set()
        while t and t not in seen:
            seen.add(t)
            g = tf_go.get(t)
            if g:
                parts.append(go_name.get(g, "?"))
                if not go_active.get(g, True):
                    active = False
            t = tf_parent.get(t)
        return "/".join(reversed(parts)), active

    pieces = []
    for gid, (prim_name, mesh_pkg) in mf_go.items():
        if not mr_go.get(gid, False):
            continue
        path, active = full_path(gid)
        if not active:
            continue
        tid = go_tf[gid]
        m = world_mat(tid)
        hy = 1.0 if prim_name in ("Cylinder", "Capsule") else 0.5
        hz = 0.01 if prim_name == "Quad" else 0.5
        corners = [mp4(m, (sx * 0.5, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        lo = [min(c[i] for c in corners) for i in range(3)]
        hi = [max(c[i] for c in corners) for i in range(3)]
        pos = (m[0][3], m[1][3], m[2][3])
        wq = world_quat_from_mat4(m)
        fwd = (m[0][2], m[2][2])
        yaw = math.degrees(math.atan2(fwd[0], fwd[1]))
        pieces.append({
            "path": path,
            "name": path.split("/")[-1],
            "parent": "/".join(path.split("/")[:-1]) if "/" in path else "<root>",
            "prim": prim_name,
            "mesh_pkg": mesh_pkg,
            "unity_pos": pos,
            "ue_world_location": unity_to_ue_pt(pos),
            "unity_lo": lo,
            "unity_hi": hi,
            "unity_quat": wq,
            "unity_yaw": yaw,
            "unity_scale": tf_scale[tid],
        })
    return pieces


def aggregate_assembly(asset_id, instance_id, parent_path, items, fit_mode, has_existing_collider,
                       rot_override_quat=None, yaw_override_deg=None, pos_override_unity=None,
                       target_size_override_m=None):
    lo = [min(x["unity_lo"][i] for x in items) for i in range(3)]
    hi = [max(x["unity_hi"][i] for x in items) for i in range(3)]
    sz = [round(hi[i] - lo[i], 4) for i in range(3)]
    if target_size_override_m is not None:
        sz = list(target_size_override_m)
    bc = ((lo[0] + hi[0]) * 0.5, lo[1], (lo[2] + hi[2]) * 0.5)
    if pos_override_unity is not None:
        bc = pos_override_unity
    quat = rot_override_quat if rot_override_quat is not None else items[0]["unity_quat"]
    yaw = yaw_override_deg if yaw_override_deg is not None else items[0]["unity_yaw"]
    return {
        "asset_id": asset_id,
        "instance_id": instance_id,
        "unity_parent_path": parent_path,
        "fit_mode": fit_mode,
        "has_existing_collider": has_existing_collider,
        "unity_bottom_center": [round(x, 4) for x in bc],
        "ue_bottom_center": unity_to_ue_pt(bc),
        "unity_size_m": sz,
        "unity_yaw_deg": round(yaw, 3),
        "unity_rotation_quat": [round(x, 6) for x in quat],
        "ue_rotation_quat": unity_quat_to_ue(quat),
        "source_pieces": [
            {
                "path": x["path"],
                "prim": x["prim"],
                "mesh_pkg": x["mesh_pkg"],
                "ue_world_location": x["ue_world_location"],
            }
            for x in items
        ],
    }


def build_manifest():
    pieces = parse_unity_primitives()
    by_parent = defaultdict(list)
    by_path = {}
    for p in pieces:
        by_parent[p["parent"]].append(p)
        by_path[p["path"]] = p

    placements = []
    dynamic_assets = []

    # 1-3: Locked Salvage Caches
    cache_map = {
        "Outer Berms/Berms progression/Locked Salvage Caches/LockedCache_cache_inner_padlock": ("padlocked_warden_crate", True),
        "Outer Berms/Berms progression/Locked Salvage Caches/LockedCache_cache_mid_junction": ("powered_salvage_locker", True),
        "Outer Berms/Berms progression/Locked Salvage Caches/LockedCache_cache_northgate_cipher": ("warden_cipher_crate", True),
    }
    for parent, (aid, has_col) in cache_map.items():
        items = by_parent[parent]
        assert len(items) == 2, f"Expected 2 pieces for {parent}, got {len(items)}"
        crate_body = next(x for x in items if x["name"] == "CrateBody")
        # Fit height to CrateBody (0.80 m), remove both CrateBody and LockVisual ISMs
        placements.append(aggregate_assembly(
            aid, aid, parent, items, "height", has_col,
            rot_override_quat=crate_body["unity_quat"],
            yaw_override_deg=crate_body["unity_yaw"],
            pos_override_unity=((crate_body["unity_lo"][0] + crate_body["unity_hi"][0]) * 0.5,
                                crate_body["unity_lo"][1],
                                (crate_body["unity_lo"][2] + crate_body["unity_hi"][2]) * 0.5),
            target_size_override_m=[1.10, 0.80, 0.75],
        ))

    # Dynamic rusted_padlock (mounted in C++ on AAshfallLockedSalvageCache when LockType == 0)
    dynamic_assets.append({
        "asset_id": "rusted_padlock",
        "fit_mode": "dynamic_padlock",
        "target_size_m": [0.18, 0.22, 0.08],
        "cpp_actor": "AAshfallLockedSalvageCache",
    })

    # 4: Field Data Slates (6x)
    for parent in sorted(k for k in by_parent if k.startswith("Outer Berms/Berms progression/Field Data Slates/")):
        items = by_parent[parent]
        assert len(items) == 1
        sid = parent.rsplit("/", 1)[-1]
        placements.append(aggregate_assembly("field_data_slate", sid, parent, items, "max_xy", False))

    # 5: Survey Cairns (3x)
    for parent in sorted(k for k in by_parent if k.startswith("Outer Berms/Berms progression/Survey Cairns/")):
        items = by_parent[parent]
        assert len(items) == 1
        cid = parent.rsplit("/", 1)[-1]
        placements.append(aggregate_assembly("survey_cairn_beacon", cid, parent, items, "height", True))

    # 6: Waystation Lattice Relay (1x)
    relay_parent = "Outer Berms/Berms progression/Waystation Lattice Relay"
    relay_items = by_parent[relay_parent]
    assert len(relay_items) == 2
    kiosk = next(x for x in relay_items if x["name"] == "KioskBody")
    placements.append(aggregate_assembly(
        "waystation_lattice_relay", "waystation_lattice_relay", relay_parent, relay_items, "height", True,
        rot_override_quat=kiosk["unity_quat"], yaw_override_deg=kiosk["unity_yaw"],
        pos_override_unity=((kiosk["unity_lo"][0] + kiosk["unity_hi"][0]) * 0.5,
                            kiosk["unity_lo"][1],
                            (kiosk["unity_lo"][2] + kiosk["unity_hi"][2]) * 0.5),
        target_size_override_m=[0.65, 1.70, 0.45],
    ))

    # Group 2 — Freight Investigation props (under "Freight investigation" root + 2 sub-parents)
    fi_items = by_parent["Freight investigation"]
    assert len(fi_items) == 27, f"Expected 27 direct Freight investigation items, got {len(fi_items)}"

    # 7: scavenger_field_notebook
    nb_items = [x for x in fi_items if x["name"] in ("Scavenger's notebook cover", "Scavenger's loose last page")]
    assert len(nb_items) == 2
    placements.append(aggregate_assembly("scavenger_field_notebook", "scavenger_field_notebook", "Freight investigation", nb_items, "max_xy", False))

    # 8: cairn_marked_stone_plaque
    cm_items = [x for x in fi_items if x["name"] == "Cairn marked face"]
    assert len(cm_items) == 1
    placements.append(aggregate_assembly("cairn_marked_stone_plaque", "cairn_marked_stone_plaque", "Freight investigation", cm_items, "max_xy", False))

    # 9: leaning_freight_spar (Leaning freight spar + Spar's painted loading vane)
    spar_items = [x for x in fi_items if x["name"] in ("Leaning freight spar", "Spar's painted loading vane")]
    assert len(spar_items) == 2
    spar_beam = next(x for x in spar_items if x["name"] == "Leaning freight spar")
    placements.append(aggregate_assembly(
        "leaning_freight_spar", "leaning_freight_spar", "Freight investigation", spar_items, "height", False,
        rot_override_quat=spar_beam["unity_quat"], yaw_override_deg=spar_beam["unity_yaw"],
        target_size_override_m=[0.45, 2.55, 0.55],
    ))

    # 10: loading_rail_section (6 sleepers paired with their 2 rails each)
    sleepers = [x for x in fi_items if x["name"] == "Recovered rail sleeper"]
    rails = [x for x in fi_items if x["name"] == "Loading rail"]
    assert len(sleepers) == 6 and len(rails) == 12
    # Pair each sleeper with its 2 closest rails in XZ
    used_rails = set()
    for idx, sl in enumerate(sorted(sleepers, key=lambda s: s["unity_pos"][0])):
        sx, _, sz = sl["unity_pos"]
        scored = []
        for ri, r in enumerate(rails):
            if ri in used_rails:
                continue
            dx, dz = r["unity_pos"][0] - sx, r["unity_pos"][2] - sz
            scored.append((dx * dx + dz * dz, ri, r))
        scored.sort(key=lambda t: t[0])
        assert len(scored) >= 2 and scored[1][0] < 1.0, f"Rail pairing failed for sleeper {idx}"
        pair = [sl, scored[0][2], scored[1][2]]
        used_rails.add(scored[0][1])
        used_rails.add(scored[1][1])
        placements.append(aggregate_assembly(
            "loading_rail_section", f"loading_rail_section_{idx}", "Freight investigation", pair, "max_xy", False,
            rot_override_quat=sl["unity_quat"], yaw_override_deg=sl["unity_yaw"],
        ))

    # 11: telemetry_report_receiver (Cached report receiver + status strip)
    tel_items = [x for x in fi_items if x["name"] in ("Cached report receiver", "Cached report status strip")]
    assert len(tel_items) == 2
    placements.append(aggregate_assembly("telemetry_report_receiver", "telemetry_report_receiver", "Freight investigation", tel_items, "max_xy", False))

    # 12: cargo_release_lever_post (Release post + Red release handle)
    rel_items = [x for x in fi_items if x["name"] in ("Release post", "Red release handle")]
    assert len(rel_items) == 2
    placements.append(aggregate_assembly("cargo_release_lever_post", "cargo_release_lever_post", "Freight investigation", rel_items, "height", False))

    # 13: maintenance_relay_pedestal
    maint_parent = "Freight investigation/Local maintenance panel"
    placements.append(aggregate_assembly("maintenance_relay_pedestal", "maintenance_relay_pedestal", maint_parent, by_parent[maint_parent], "height", False))

    # 14: acknowledgement_receiver_pedestal
    ack_parent = "Freight investigation/Acknowledgement receiver"
    placements.append(aggregate_assembly("acknowledgement_receiver_pedestal", "acknowledgement_receiver_pedestal", ack_parent, by_parent[ack_parent], "height", False))

    # Group 3 — Differentiated Interactive Posts, Boards & Service Stanchions
    post_map = {
        "Berms journey preparation (20261130)/Warden distress post": ("warden_distress_post", "warden_distress_post"),
        "Berms journey preparation (20261130)/Field Supply equipment board": ("expedition_notice_board", "field_supply_equipment_board"),
        "Berms journey preparation (20261130)/Second Shift expedition board": ("expedition_notice_board", "second_shift_expedition_board"),
        "Berms journey preparation (20261130)/Growers western service opening/Western service trail": ("trailhead_waymarker_post", "western_service_trail"),
        "Karaveen vehicle freight and workers (20261128)/First provision run/Dispatch": ("freight_dispatch_lectern", "karaveen_dispatch"),
        "Karaveen vehicle freight and workers (20261128)/First provision run/Dispatch release": ("freight_dispatch_lectern", "karaveen_dispatch_release"),
        "Berms journey preparation (20261130)/Growers provision receiving/Freight receiving": ("freight_dispatch_lectern", "growers_freight_receiving"),
        "Karaveen vehicle freight and workers (20261128)/Mule field service/Mule recovery": ("mule_service_stanchion", "mule_recovery"),
        "Karaveen vehicle freight and workers (20261128)/Mule field service/Repair service": ("mule_service_stanchion", "mule_repair_service"),
        "Karaveen vehicle freight and workers (20261128)/Mule field service/Torque motor fitting": ("mule_service_stanchion", "mule_torque_motor"),
        "Berms journey preparation (20261130)/Mule handling": ("mule_upgrade_bay_post", "mule_handling"),
        "Berms journey preparation (20261130)/Mule range": ("mule_upgrade_bay_post", "mule_range"),
        "Berms journey preparation (20261130)/Mule speed": ("mule_upgrade_bay_post", "mule_speed"),
        "Karaveen Road Hauler 02 (20261129)/Road Hauler recovery post": ("hauler_recovery_callbox", "hauler_recovery_callbox"),
    }
    for parent, (aid, iid) in post_map.items():
        items = by_parent[parent]
        assert len(items) == 2, f"Expected 2 pieces for {parent}, got {len(items)}"
        placements.append(aggregate_assembly(aid, iid, parent, items, "height", True))

    # Group 4 — Cargo, Pallets, Range & Ward Props
    # Dynamic karaveen_provision_crate (replaces AAshfallCargoCrate parts in L_Ward.umap;
    # note: loader/runner handled freight in Unity had localPosition 0,0,0 and are inactive/moved at runtime via AAshfallCargoCrate)
    dynamic_assets.append({
        "asset_id": "karaveen_provision_crate",
        "fit_mode": "dynamic_crate",
        "target_size_m": [0.51, 0.49, 0.46],
        "cpp_actor": "AAshfallCargoCrate",
        "note": "Replaces parts on Crate 0, Crate 1, Crate 2 in L_Ward.umap (and removes any residual static Provision crate ISM pieces if present).",
    })

    # Also record static/residual Provision crate 1/2/3 & loader/runner handled freight source_pieces for cleanup if any leaked into ISMs
    # Note: import_vehicles.py removes Provision crate 1/2/3 static copies, so we keep their paths out of static spawning
    # and instead replace AAshfallCargoCrate parts directly.

    # 24: freight_cargo_pallet (6x: 3 Source pallet + 3 Receiving pallet)
    pallet_parent = "Karaveen vehicle freight and workers (20261128)/First provision run"
    pallets = by_parent[pallet_parent]
    assert len(pallets) == 6
    for idx, p in enumerate(sorted(pallets, key=lambda x: (x["name"], x["unity_pos"][2]))):
        placements.append(aggregate_assembly("freight_cargo_pallet", f"pallet_{idx}_{p['name'].lower().replace(' ', '_')}", pallet_parent, [p], "max_xy", False))

    # 25: freight_stock_cradle (2x: Loader stock support + Runner stock support)
    crew_parent = "Karaveen vehicle freight and workers (20261128)/Karaveen working freight crew"
    supports = by_parent[crew_parent]
    assert len(supports) == 2
    for p in sorted(supports, key=lambda x: x["name"]):
        placements.append(aggregate_assembly("freight_stock_cradle", p["name"].lower().replace(" ", "_"), crew_parent, [p], "height", True))

    # 26: warden_range_proof_post (1x)
    proof_parent = "Warden range proof post"
    proof_items = by_parent[proof_parent]
    assert len(proof_items) == 4
    upright = next(x for x in proof_items if x["name"] == "Upright")
    placements.append(aggregate_assembly(
        "warden_range_proof_post", "warden_range_proof_post", proof_parent, proof_items, "height", True,
        rot_override_quat=upright["unity_quat"], yaw_override_deg=upright["unity_yaw"],
        target_size_override_m=[0.90, 2.20, 0.62],
    ))

    # 27: oasis_herb_growing_rack (5 stands clustered from 10 Uprights + 10 Weathered growing shelf)
    herb_parent = "Ward oasis food and gardens (20261128)/Reclaimed timber growing shelves/Two tier herb stand"
    herb_items = by_parent[herb_parent]
    assert len(herb_items) == 20
    shelves = [x for x in herb_items if x["name"] == "Weathered growing shelf"]
    uprights = [x for x in herb_items if x["name"] == "Upright"]
    assert len(shelves) == 10 and len(uprights) == 10
    # Cluster shelves by XZ proximity (2 shelves per stand, ~same X/Z)
    stand_clusters = []
    used_s = set()
    for i, s in enumerate(shelves):
        if i in used_s:
            continue
        sx, _, sz = s["unity_pos"]
        mates = [j for j, o in enumerate(shelves) if j not in used_s and math.hypot(o["unity_pos"][0] - sx, o["unity_pos"][2] - sz) < 0.25]
        for m_idx in mates:
            used_s.add(m_idx)
        cx = sum(shelves[m_idx]["unity_pos"][0] for m_idx in mates) / len(mates)
        cz = sum(shelves[m_idx]["unity_pos"][2] for m_idx in mates) / len(mates)
        stand_u = [u for u in uprights if math.hypot(u["unity_pos"][0] - cx, u["unity_pos"][2] - cz) < 1.2]
        assert len(mates) == 2 and len(stand_u) == 2, f"Herb stand cluster error: shelves={len(mates)}, uprights={len(stand_u)}"
        cluster_items = [shelves[m_idx] for m_idx in mates] + stand_u
        stand_clusters.append(cluster_items)
    assert len(stand_clusters) == 5
    for idx, cl in enumerate(sorted(stand_clusters, key=lambda c: (c[0]["unity_pos"][0], c[0]["unity_pos"][2]))):
        sh0 = cl[0]
        placements.append(aggregate_assembly(
            "oasis_herb_growing_rack", f"oasis_herb_growing_rack_{idx}", herb_parent, cl, "height", True,
            rot_override_quat=sh0["unity_quat"], yaw_override_deg=sh0["unity_yaw"],
            target_size_override_m=[1.52, 1.48, 0.48],
        ))

    # 28: aquifer_standpipe_valve (1x: Ward surface wear)
    pipe_parent = "Ward surface wear"
    pipe_items = by_parent[pipe_parent]
    assert len(pipe_items) == 3
    placements.append(aggregate_assembly("aquifer_standpipe_valve", "aquifer_standpipe_valve", pipe_parent, pipe_items, "height", False))

    asset_ids = sorted({p["asset_id"] for p in placements} | {d["asset_id"] for d in dynamic_assets})
    assert len(asset_ids) == 28, f"Expected 28 unique asset IDs, got {len(asset_ids)}: {asset_ids}"

    manifest = {
        "schema": "ashfall.rodin_primitives.manifest.v1",
        "source_scene": UNITY_SCENE_REV,
        "asset_count": len(asset_ids),
        "static_placement_count": len(placements),
        "dynamic_asset_count": len(dynamic_assets),
        "asset_ids": asset_ids,
        "dynamic_assets": dynamic_assets,
        "placements": placements,
    }
    return manifest


def main():
    manifest = build_manifest()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    by_aid = defaultdict(int)
    total_src = 0
    for p in manifest["placements"]:
        by_aid[p["asset_id"]] += 1
        total_src += len(p["source_pieces"])
    print(f"Wrote {OUT_PATH}")
    print(f"Unique asset IDs: {manifest['asset_count']}")
    print(f"Static placements: {manifest['static_placement_count']} (covering {total_src} source primitive pieces)")
    print(f"Dynamic assets: {[d['asset_id'] for d in manifest['dynamic_assets']]}")
    for aid in manifest["asset_ids"]:
        cnt = by_aid.get(aid, 0)
        kind = "dynamic" if cnt == 0 else f"{cnt}x static"
        print(f"  - {aid:34s} ({kind})")


if __name__ == "__main__":
    main()
