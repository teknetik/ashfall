"""Print the approximate world position of scene Transforms by fileID (read-only helper)."""
import re, sys
SCENE = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity"
text = open(SCENE, encoding="utf-8", errors="replace").read()
docs = re.split(r"\n--- !u!(\d+) &(\d+)[^\n]*\n", text)
objs = {docs[i + 1]: docs[i + 2] for i in range(1, len(docs) - 2, 3)}
def vec(body, key):
    m = re.search(key + r": \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)(?:, w: ([-\d.eE]+))?\}", body)
    return [float(v) if v is not None else 0.0 for v in m.groups()] if m else None
def qrot(q, v):
    x, y, z, w = q; vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return [vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx)]
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]
for tid in sys.argv[1:]:
    chain = []; t = tid
    while t and t != "0" and t in objs:
        chain.append(objs[t]); m = re.search(r"m_Father: \{fileID: (\d+)\}", objs[t]); t = m.group(1) if m else None
    pos = [0, 0, 0]; rot = [0, 0, 0, 1]
    for b in reversed(chain):
        lp = vec(b, "m_LocalPosition") or [0, 0, 0]; lr = vec(b, "m_LocalRotation") or [0, 0, 0, 1]
        r = qrot(rot, lp[:3]); pos = [pos[i] + r[i] for i in range(3)]; rot = qmul(rot, lr)
    print(tid, [round(v, 1) for v in pos])
