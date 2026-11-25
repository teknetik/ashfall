#!/usr/bin/env python3
"""Measure the player's left forearm from colonist.glb in its rest pose (no Blender needed).

Everything is in the body file's own glTF space: metres, +Y up, the character facing +Z, its left at +X.
Writes work/arm_measure.json (cross-sections every 5 mm over the last 150 mm of the forearm, bone frames, skin
weights) and, when matplotlib is available, work/arm_sections.png.

Run: uv run --with numpy --with matplotlib python measure_arm.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb_nodes  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BODY = os.path.join(REPO, "unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb")
OUT = os.path.join(HERE, "work")
N_ANG = 96


def skinned_rest(d, mesh_node):
    """Rest-pose vertex positions in world space, with joints/weights."""
    js, binc = d["json"], d["bin"]
    node = js["nodes"][mesh_node]
    mesh = js["meshes"][node["mesh"]]
    skin = js["skins"][node["skin"]]
    joints = skin["joints"]
    ibm = glb_nodes.accessor(js, binc, skin["inverseBindMatrices"]).astype(np.float64).reshape(-1, 4, 4)
    ibm = np.transpose(ibm, (0, 2, 1))  # column-major on disk
    jw = np.stack([d["world"][j] for j in joints])
    skinmat = jw @ ibm  # per joint
    # how far the node pose is from the bind pose
    dev = float(np.abs(skinmat - np.eye(4)[None]).max())
    allp, allj, allw, alli = [], [], [], []
    base = 0
    for prim in mesh["primitives"]:
        p = glb_nodes.accessor(js, binc, prim["attributes"]["POSITION"]).astype(np.float64)
        j = glb_nodes.accessor(js, binc, prim["attributes"]["JOINTS_0"]).astype(np.int64)
        w = glb_nodes.accessor(js, binc, prim["attributes"]["WEIGHTS_0"]).astype(np.float64)
        if w.dtype != np.float64:
            w = w.astype(np.float64)
        w = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
        idx = glb_nodes.accessor(js, binc, prim["indices"]).astype(np.int64).reshape(-1, 3)
        ph = np.concatenate([p, np.ones((len(p), 1))], axis=1)
        out = np.zeros((len(p), 3))
        for k in range(4):
            m = skinmat[j[:, k]]  # (n,4,4)
            out += w[:, k:k + 1] * np.einsum("nij,nj->ni", m, ph)[:, :3]
        allp.append(out)
        allj.append(j)
        allw.append(w)
        alli.append(idx + base)
        base += len(p)
    return (np.concatenate(allp), np.concatenate(allj), np.concatenate(allw), np.concatenate(alli),
            joints, dev)


def section(P, tris, origin, a, wax, hax, max_r=0.075):
    """Intersect triangles with the plane through origin, normal a. Returns points in (w, h) coordinates."""
    dist = (P - origin) @ a
    t = dist[tris]  # (m,3)
    cross = (t.min(axis=1) < 0) & (t.max(axis=1) > 0)
    tt = tris[cross]
    pts = []
    for e0, e1 in ((0, 1), (1, 2), (2, 0)):
        d0 = dist[tt[:, e0]]
        d1 = dist[tt[:, e1]]
        m = (d0 * d1) < 0
        f = d0[m] / (d0[m] - d1[m])
        q = P[tt[m, e0]] + f[:, None] * (P[tt[m, e1]] - P[tt[m, e0]])
        pts.append(q)
    q = np.concatenate(pts)
    rel = q - origin
    wh = np.stack([rel @ wax, rel @ hax], axis=1)
    keep = np.hypot(wh[:, 0], wh[:, 1]) < max_r
    return wh[keep]


def polar_contour(wh, n=N_ANG):
    """Centroid and outer radius per angle (0 = +w, 90 deg = +h)."""
    c = wh.mean(axis=0)
    for _ in range(3):  # centroid of the angular hull, not of the unevenly spaced points
        rel = wh - c
        ang = np.arctan2(rel[:, 1], rel[:, 0])
        rad = np.hypot(rel[:, 0], rel[:, 1])
        bins = ((ang + np.pi) / (2 * np.pi) * n).astype(int) % n
        r = np.full(n, np.nan)
        for b in range(n):
            m = bins == b
            if m.any():
                r[b] = rad[m].max()
        # fill holes by circular interpolation
        idx = np.arange(n)
        good = ~np.isnan(r)
        r = np.interp(idx, np.concatenate([idx[good] - n, idx[good], idx[good] + n]),
                      np.concatenate([r[good], r[good], r[good]]))
        th = -np.pi + (idx + 0.5) * 2 * np.pi / n
        px = c[0] + r * np.cos(th)
        py = c[1] + r * np.sin(th)
        # polygon centroid
        x1, y1 = np.roll(px, -1), np.roll(py, -1)
        cr = px * y1 - x1 * py
        area = cr.sum() / 2
        c = np.array([((px + x1) * cr).sum() / (6 * area), ((py + y1) * cr).sum() / (6 * area)])
    perim = np.hypot(px - x1, py - y1).sum()
    return c, th, r, abs(area), perim


def main():
    os.makedirs(OUT, exist_ok=True)
    d = glb_nodes.load(BODY)
    names = d["names"]
    ix = {n: i for i, n in enumerate(names)}
    mesh_node = next(i for i, n in enumerate(d["json"]["nodes"]) if "mesh" in n and "skin" in n)
    P, J, Wt, tris, joints, dev = skinned_rest(d, mesh_node)
    print("vertices", len(P), "triangles", len(tris), "node pose vs bind pose max deviation", dev)

    fore, hand, upper = ix["LeftForeArm"], ix["LeftHand"], ix["LeftArm"]
    E = d["world"][fore][:3, 3]
    Wp = d["world"][hand][:3, 3]
    a = (Wp - E) / np.linalg.norm(Wp - E)
    idx1 = d["world"][ix["index_01_l"]][:3, 3]
    pnk1 = d["world"][ix["pinky_01_l"]][:3, 3]
    mid1 = d["world"][ix["middle_01_l"]][:3, 3]
    d0 = np.cross(idx1 - Wp, pnk1 - Wp)  # left hand: points out of the back of the hand
    d0 /= np.linalg.norm(d0)
    hax = d0 - (d0 @ a) * a
    hax /= np.linalg.norm(hax)  # dorsal, perpendicular to the forearm
    wax = np.cross(hax, a)  # toward the little-finger (ulnar) side
    print("forearm length", np.linalg.norm(Wp - E))
    print("axis a", a, "dorsal", hax, "ulnar", wax)
    print("hand direction vs forearm axis (deg)", np.degrees(np.arccos(((mid1 - Wp) / np.linalg.norm(mid1 - Wp)) @ a)))

    # triangles near the forearm only
    rel = P - Wp
    s_along = -(rel @ a)  # distance from the wrist toward the elbow
    radial = np.linalg.norm(rel + s_along[:, None] * a[None, :], axis=1)
    near = (s_along > -0.06) & (s_along < 0.20) & (radial < 0.09)
    tmask = near[tris].all(axis=1)
    T = tris[tmask]
    print("forearm triangles", len(T))

    stations = []
    for s_mm in range(-20, 155, 5):
        s = s_mm / 1000.0
        o = Wp - a * s
        wh = section(P, T, o, a, wax, hax)
        if len(wh) < 12:
            continue
        c, th, r, area, perim = polar_contour(wh)
        px = c[0] + r * np.cos(th)
        py = c[1] + r * np.sin(th)
        stations.append({
            "s_mm": s_mm,
            "centre_wh_mm": [float(c[0] * 1000), float(c[1] * 1000)],
            "radius_mm": [float(x * 1000) for x in r],
            "width_mm": float((px.max() - px.min()) * 1000),
            "thickness_mm": float((py.max() - py.min()) * 1000),
            "top_h_mm": float(py.max() * 1000),
            "bottom_h_mm": float(py.min() * 1000),
            "ulnar_w_mm": float(px.max() * 1000),
            "radial_w_mm": float(px.min() * 1000),
            "circumference_mm": float(perim * 1000),
            "points": int(len(wh)),
        })
        print("s=%4d mm  width %.1f  thickness %.1f  circ %.1f  centre (%.1f, %.1f)  top %.1f  n=%d" % (
            s_mm, stations[-1]["width_mm"], stations[-1]["thickness_mm"], stations[-1]["circumference_mm"],
            c[0] * 1000, c[1] * 1000, stations[-1]["top_h_mm"], len(wh)))

    # skin weights of the vertices under the device (25..83 mm from the wrist) and under the whole cuff
    jl = {j: k for k, j in enumerate(joints)}
    kf, kh = jl[fore], jl[hand]

    def weights_between(s0, s1):
        m = near & (s_along >= s0) & (s_along <= s1)
        wf = (Wt[m] * (J[m] == kf)).sum(axis=1)
        wh_ = (Wt[m] * (J[m] == kh)).sum(axis=1)
        return {"vertices": int(m.sum()), "forearm_mean": float(wf.mean()), "forearm_min": float(wf.min()),
                "hand_mean": float(wh_.mean()), "hand_max": float(wh_.max())}

    weights = {
        "module_25_83mm": weights_between(0.025, 0.083),
        "cuff_20_115mm": weights_between(0.020, 0.115),
        "first_20mm": weights_between(0.0, 0.020),
        "per_10mm": {str(k): weights_between(k / 1000.0, (k + 10) / 1000.0) for k in range(0, 130, 10)},
    }
    print("weights", json.dumps(weights["module_25_83mm"]), json.dumps(weights["cuff_20_115mm"]))

    out = {
        "units": "metres unless a key ends in _mm; body file space is glTF: +Y up, character faces +Z, left is +X",
        "body_file": os.path.relpath(BODY, REPO),
        "body_height_in_file_m": float(P[:, 1].max() - P[:, 1].min()),
        "bones": {"forearm": names[fore], "hand": names[hand], "upper_arm": names[upper]},
        "elbow_joint": E.tolist(), "wrist_joint": Wp.tolist(), "forearm_length_m": float(np.linalg.norm(Wp - E)),
        "axis_toward_hand": a.tolist(), "dorsal": hax.tolist(), "ulnar": wax.tolist(),
        "forearm_world": d["world"][fore].tolist(), "hand_world": d["world"][hand].tolist(),
        "head_world": d["world"][ix["Head"]].tolist(),
        "n_angles": N_ANG,
        "angle_convention": "radius_mm[i] is at angle -180 + (i + 0.5) * 360 / n degrees about centre_wh_mm; "
                            "0 deg = +w (ulnar, little-finger side), 90 deg = +h (dorsal, back of the hand)",
        "stations": stations,
        "skin_weights": weights,
    }
    with open(os.path.join(OUT, "arm_measure.json"), "w") as f:
        json.dump(out, f, indent=1)
    # the forearm surface points themselves, for fitting the device plane and for debug
    m = near & (s_along > -0.03) & (s_along < 0.16)
    np.savez_compressed(os.path.join(OUT, "arm_points.npz"), s=s_along[m], w=(rel[m] @ wax), h=(rel[m] @ hax))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(13, 6.5))
        cm = plt.get_cmap("viridis")
        for st in stations:
            if st["s_mm"] % 10:
                continue
            th = -np.pi + (np.arange(N_ANG) + 0.5) * 2 * np.pi / N_ANG
            r = np.array(st["radius_mm"])
            x = st["centre_wh_mm"][0] + r * np.cos(th)
            y = st["centre_wh_mm"][1] + r * np.sin(th)
            col = cm((st["s_mm"] + 20) / 175.0)
            ax[0].plot(np.append(x, x[0]), np.append(y, y[0]), color=col, label="%d mm" % st["s_mm"])
        ax[0].set_aspect("equal")
        ax[0].axhline(0, color="k", lw=0.3)
        ax[0].axvline(0, color="k", lw=0.3)
        ax[0].set_xlabel("w: + toward the little finger (ulnar), mm")
        ax[0].set_ylabel("h: + out of the back of the hand (dorsal), mm")
        ax[0].set_title("Left forearm sections, distance from the wrist joint toward the elbow")
        ax[0].legend(fontsize=6, ncol=2)
        ss = [st["s_mm"] for st in stations]
        ax[1].plot(ss, [st["width_mm"] for st in stations], label="width (w)")
        ax[1].plot(ss, [st["thickness_mm"] for st in stations], label="thickness (h)")
        ax[1].plot(ss, [st["top_h_mm"] for st in stations], label="dorsal surface h")
        ax[1].plot(ss, [st["bottom_h_mm"] for st in stations], label="palmar surface h")
        ax[1].plot(ss, [st["circumference_mm"] / 3.14159 for st in stations], label="circumference / pi")
        ax[1].set_xlabel("distance from the wrist joint, mm")
        ax[1].grid(True, lw=0.3)
        ax[1].legend()
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "arm_sections.png"), dpi=100)
        print("plot written")
    except ImportError:
        print("matplotlib not available: no plot")
    print("RESULT ok")


if __name__ == "__main__":
    main()
