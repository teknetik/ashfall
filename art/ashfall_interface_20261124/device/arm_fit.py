#!/usr/bin/env python3
"""Turn work/arm_measure.json into a smooth, conservative forearm envelope the device scripts can sample.

For every 5 mm station from the wrist toward the elbow it keeps the section centre and 96 outer radii, smoothed
around the section and grown by a 0.3 mm safety margin. Writes work/arm_fit.json. Coordinates: w toward the little finger (ulnar), h out of the
back of the hand (dorsal), s from the wrist joint toward the elbow, all in mm.

Run: python3 arm_fit.py
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# Stations are 5 mm apart; widening each by its neighbours carried the body's wrist band (5-30 mm) 5 mm up the arm,
# so only the smoothing and a flat safety margin are kept.
WINDOW_MM = 0
SAFETY_MM = 0.3
HARMONICS = 6  # angular harmonics kept in the smooth envelope (radius_smooth_mm)


def main():
    m = json.load(open(os.path.join(HERE, "work", "arm_measure.json")))
    n = m["n_angles"]
    th = -np.pi + (np.arange(n) + 0.5) * 2 * np.pi / n
    st = [s for s in m["stations"] if -10 <= s["s_mm"] <= 150]
    polys = []
    for s in st:
        r = np.array(s["radius_mm"])
        # circular smoothing over 5 bins
        k = np.array([1, 2, 3, 2, 1], float)
        k /= k.sum()
        rp = np.concatenate([r[-2:], r, r[:2]])
        r = np.convolve(rp, k, mode="valid")
        c = np.array(s["centre_wh_mm"])
        polys.append((s["s_mm"], c, r, c[None, :] + r[:, None] * np.stack([np.cos(th), np.sin(th)], 1)))
    # smooth upper envelope for the swept webbing and the cradle: the raw sections are lumpy (skin folds, the body's
    # own wrist band), which showed as wobbly cuff and wrap outlines. Low-pass each section to its first harmonics
    # while never dropping below the raw radius, then do the same along the arm.
    R = np.array([p[2] for p in polys])          # stations x angles
    S = np.array([p[0] for p in polys], float)
    env_s = R.copy()
    for _ in range(40):
        F = np.fft.rfft(np.maximum(env_s, R), axis=1)
        F[:, HARMONICS + 1:] = 0
        env_s = np.fft.irfft(F, n=n, axis=1)
    env_s = np.maximum(env_s, R)
    for _ in range(3):                           # along s: 1-2-1 kernel on the upper envelope
        e = np.maximum(env_s, R)
        ep = np.vstack([e[:1], e, e[-1:]])
        env_s = 0.25 * ep[:-2] + 0.5 * ep[1:-1] + 0.25 * ep[2:]
    env_s = np.maximum(env_s, R)
    for _ in range(20):                          # final angular pass to remove the last kinks
        F = np.fft.rfft(np.maximum(env_s, R), axis=1)
        F[:, HARMONICS + 1:] = 0
        env_s = np.fft.irfft(F, n=n, axis=1)
    env_s = np.maximum(env_s, R) + SAFETY_MM
    out = []
    for i, (s, c, r, p) in enumerate(polys):
        env = r.copy()
        for j, (s2, c2, r2, p2) in enumerate(polys):
            if j == i or abs(s2 - s) > WINDOW_MM:
                continue
            rel = p2 - c[None, :]
            a = np.arctan2(rel[:, 1], rel[:, 0])
            rad = np.hypot(rel[:, 0], rel[:, 1])
            # resample the neighbour's polygon radius at this station's bin angles
            order = np.argsort(a)
            a_s, r_s = a[order], rad[order]
            a_s = np.concatenate([a_s - 2 * np.pi, a_s, a_s + 2 * np.pi])
            r_s = np.concatenate([r_s, r_s, r_s])
            env = np.maximum(env, np.interp(th, a_s, r_s))
        env = env + SAFETY_MM
        out.append({"s_mm": s, "centre_wh_mm": [float(c[0]), float(c[1])], "radius_mm": [float(x) for x in env],
                    "radius_smooth_mm": [float(x) for x in env_s[i]],
                    "smooth_excess_max_mm": float((env_s[i] - env).max())})
        top = max(c[1] + env * np.sin(th))
        print("s=%4d  centre (%.1f, %.1f)  top %.1f  max r %.1f" % (s, c[0], c[1], top, env.max()))
    json.dump({"angle_convention": m["angle_convention"], "n_angles": n, "stations": out,
               "note": "envelope = smoothed outer radius + 0.3 mm"},
              open(os.path.join(HERE, "work", "arm_fit.json"), "w"), indent=0)
    print("RESULT ok", len(out), "stations")


if __name__ == "__main__":
    main()
