"""Standalone check of the Anchor composition arithmetic (SHOT.md section 3), numpy only.

Given the light edge's lens position L and the tuning (surfaceEuler, surfaceSize, lightInSurface, beamCut), prints the
surface corners in lens space, their screen positions for a 50 degree 16:9 camera (normalised, y from the top, and
1920 x 1080 pixels), the share of the frame, where the light sits relative to the plane, and the gaps. The same
arithmetic AnchorController must do every frame:

    R      = lensRotation * Quaternion.Euler(surfaceEuler)            (Unity: R = Ry Rx Rz; quad front faces local -z)
    C      = L - R * lightInSurface                                    (virtual bottom-left corner)
    centre = C + R * (w/2, h/2, 0)  =  L + R * (w/2 - e.x, h/2 - e.y, -e.z)

Usage: python3 check_projection.py [Lx Ly Lz]     (defaults: the SHOT.md design light edge)
"""
import math
import sys
import numpy as np

T = math.tan(math.radians(25.0))
A = 16 / 9
EULER = (-2.84, 8.35, -2.99)
SIZE = (0.2434, 0.1847)
E = np.array([0.0384, -0.0132, 0.0220])
CUT = (0.352, 0.112)
L = np.array([float(v) for v in sys.argv[1:4]]) if len(sys.argv) >= 4 else np.array([0.0211, -0.0618, 0.3720])


def euler(pitch, yaw, roll):
    x, y, z = map(math.radians, (pitch, yaw, roll))
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def scr(p):
    return np.array([0.5 + 0.5 * (p[0] / p[2]) / (T * A), 0.5 - 0.5 * (p[1] / p[2]) / T])


R = euler(*EULER)
w, h = SIZE
C = L - R @ E
corners = dict(TL=C + R[:, 1] * h, TR=C + R[:, 0] * w + R[:, 1] * h, BR=C + R[:, 0] * w, BL=C)
centre = C + R[:, 0] * w / 2 + R[:, 1] * h / 2
print('R columns (lens space): x', np.round(R[:, 0], 4), ' y', np.round(R[:, 1], 4), ' z(back)', np.round(R[:, 2], 4))
print('front normal', np.round(-R[:, 2], 4))
print('light edge L', np.round(L, 4), '-> screen', np.round(scr(L), 4), np.round(scr(L) * [1920, 1080], 1))
print('virtual bottom-left corner C = L - R e =', np.round(C, 4))
print('centre', np.round(centre, 4), ' distance', round(float(np.linalg.norm(centre)), 3))
q = []
for k in ('TL', 'TR', 'BR', 'BL'):
    s = scr(corners[k])
    q.append(s)
    print('%s lens %s  dist %.3f  screen %s  px %s' % (k, np.round(corners[k], 4), np.linalg.norm(corners[k]),
                                                    np.round(s, 4), np.round(s * [1920, 1080], 1)))
area = 0.5 * abs(sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4)))
print('share of frame %.4f' % area)
behind = float(np.dot(L - C, R[:, 2]))
print('light behind the plane %.4f m (must be > 0: the cone meets the BACK of the surface)' % behind)
a = C + R[:, 1] * h * CUT[1]
b = C + R[:, 0] * w * CUT[0]
sa, sb = scr(a), scr(b)
print('cut edge ends: upper %s  lower %s' % (np.round(sa, 4), np.round(sb, 4)))
P = lambda v: np.array([v[0] * 1920, v[1] * 1080])
ab = P(sb) - P(sa)
t = np.clip(np.dot(P(scr(L)) - P(sa), ab) / np.dot(ab, ab), 0, 1)
print('screen gap light -> cut edge %.1f px at 1080p' % np.linalg.norm(P(scr(L)) - (P(sa) + ab * t)))
ab3 = b - a
t3 = np.clip(np.dot(L - a, ab3) / np.dot(ab3, ab3), 0, 1)
print('3D gap light -> cut edge %.4f m, light -> virtual corner %.4f m' % (np.linalg.norm(L - (a + ab3 * t3)), np.linalg.norm(L - C)))
n = R[:, 2]
Q = L * (np.dot(C, n) / np.dot(L, n))
uv = R.T @ (Q - C)
print('unfold origin (eye ray through L meets the plane) in surface UV: u %.4f v %.4f' % (uv[0] / w, uv[1] / h))
