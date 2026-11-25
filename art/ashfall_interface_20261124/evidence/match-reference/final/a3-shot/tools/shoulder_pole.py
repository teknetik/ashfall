"""Shoulder and elbow pole that keep the elbow (so the forearm, the wrist and the device) where they are while the upper
arm points another way (task a3-shot). Lens space, metres, at the arm's own size (armScale is applied about the wrist
afterwards). Usage: shoulder_pole.py dx,dy,dz [dx,dy,dz ...]   (directions of the upper arm from the elbow)
"""
import math
import sys

E = (-0.1930623, -0.152433366, 0.450662732)   # elbow (run refine-rig-chk3 / rig-t1, unscaled)
W = (0.0680666, -0.122786716, 0.533976)       # wrist
UPPER = 0.228090361


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def unit(a): return mul(a, 1 / norm(a))


for arg in sys.argv[1:]:
    d = unit(tuple(float(v) for v in arg.split(',')))
    S = add(E, mul(d, UPPER))
    sw = sub(W, S)
    n = unit(sw)
    es = sub(E, S)
    perp = sub(es, mul(n, dot(es, n)))
    pole = unit(perp)
    bend = math.degrees(math.acos(dot(unit(sub(S, E)), unit(sub(W, E)))))
    print('dir', [round(v, 3) for v in d], 'shoulder', [round(v, 4) for v in S], 'pole', [round(v, 3) for v in pole],
          'reach', round(norm(sw), 4), 'elbow angle', round(bend, 1))
