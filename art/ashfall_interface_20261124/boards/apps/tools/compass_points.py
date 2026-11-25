"""List BermsCompassPoint, WardenWaystation and LatticeTerminal components in the saved scene with an approximate world
position (sums parent local positions with their rotations; scale assumed 1). Read-only helper for the apps boards."""
import re, sys, math

SCENE = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity"
text = open(SCENE, encoding="utf-8", errors="replace").read()
docs = re.split(r"\n--- !u!(\d+) &(\d+)[^\n]*\n", text)
objs = {}
for i in range(1, len(docs) - 2, 3):
    cls, fid, body = docs[i], docs[i + 1], docs[i + 2]
    objs[fid] = (cls, body)

transform_of_go = {}
for fid, (cls, body) in objs.items():
    if cls in ("4", "224"):
        m = re.search(r"m_GameObject: \{fileID: (\d+)\}", body)
        if m:
            transform_of_go[m.group(1)] = fid

def vec(body, key):
    m = re.search(key + r": \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)(?:, w: ([-\d.eE]+))?\}", body)
    if not m:
        return None
    return [float(v) if v is not None else None for v in m.groups()]

def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    # q * v * q^-1
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return [vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx)]

def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]

def world(tid):
    chain = []
    while tid and tid != "0" and tid in objs:
        body = objs[tid][1]
        chain.append(body)
        m = re.search(r"m_Father: \{fileID: (\d+)\}", body)
        tid = m.group(1) if m else None
    pos = [0.0, 0.0, 0.0]; rot = [0.0, 0.0, 0.0, 1.0]
    for body in reversed(chain):
        lp = vec(body, "m_LocalPosition") or [0, 0, 0]
        lr = vec(body, "m_LocalRotation") or [0, 0, 0, 1]
        r = qrot(rot, lp[:3])
        pos = [pos[0] + r[0], pos[1] + r[1], pos[2] + r[2]]
        rot = qmul(rot, lr)
    return pos

for fid, (cls, body) in objs.items():
    if cls != "114":
        continue
    m = re.search(r"m_EditorClassIdentifier: [^\n]*::AthenHill\.(BermsCompassPoint|WardenWaystation|LatticeTerminal|FreightPoint)\b", body)
    if not m:
        continue
    kind = m.group(1)
    name = re.search(r"(?:displayName|targetLabel): ([^\n]*)", body)
    k = re.search(r"\n  kind: (\d+)", body)
    go = re.search(r"m_GameObject: \{fileID: (\d+)\}", body).group(1)
    active = re.search(r"m_IsActive: (\d)", objs.get(go, ("", ""))[1])
    p = world(transform_of_go.get(go))
    print(f"{kind:18s} kind={k.group(1) if k else '-'} active={active.group(1) if active else '?'} ({p[0]:8.1f},{p[2]:8.1f}) {name.group(1) if name else ''}")
