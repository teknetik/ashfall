"""Bake the player's loaded run on its production skeleton, from the existing in-place run."""
import json
from pathlib import Path
import struct
import sys
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "art/hero_base_20261120/build"))
from slim_clip import get, read

ASSETS = ROOT / "unity/AthenHill/Assets/AthenHill"
doc, binary = read(ASSETS / "Art/Imported/Meshy/colonist.glb")
nodes = doc["nodes"]
indices = {node["name"]: i for i, node in enumerate(nodes)}
parents = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}
source = next(a for a in doc["animations"] if a["name"] == "run")
tracks = {}
for channel in source["channels"]:
    sam = source["samplers"][channel["sampler"]]
    tracks[channel["target"]["node"], channel["target"]["path"]] = get(doc, binary, sam["output"])
times = max((get(doc, binary, sam["input"]) for sam in source["samplers"]), key=len)

def norm(v):
    return v / np.linalg.norm(v)

class Pose:
    def __init__(self, frame):
        self.local = {}
        self.positions = {}
        for index, node in enumerate(nodes):
            for path, default in [("rotation", [0, 0, 0, 1]), ("translation", [0, 0, 0])]:
                values = tracks.get((index, path))
                v = node.get(path, default) if values is None else values[frame if len(values) == len(times) else 0]
                if path == "rotation":
                    self.local[index] = Rotation.from_quat(v)
                else:
                    self.positions[index] = np.array(v)

    def world(self, index):
        if isinstance(index, str):
            index = indices[index]
        if index not in parents:
            return self.local[index], self.positions[index]
        rot, pos = self.world(parents[index])
        return rot * self.local[index], pos + rot.apply(self.positions[index])

    def point(self, name):
        return self.world(name)[1]

    def point_bone(self, joint, child, direction):
        index = indices[joint]
        current, pos = self.world(index)
        before = norm(self.point(child) - pos)
        after = norm(direction)
        axis = np.cross(before, after)
        if np.linalg.norm(axis) < 1e-8:
            return
        turn = np.arctan2(np.linalg.norm(axis), np.dot(before, after))
        desired = Rotation.from_rotvec(norm(axis) * turn) * current
        self.local[index] = self.world(parents[index])[0].inv() * desired

if __name__ == "__main__" and "--survey" in sys.argv:
    for f in range(0, len(times), 2):
        p = Pose(f)
        def diff(a,b):
            return np.round(p.point(a)-p.point(b),2)
        print(f, "head/hips",diff("Head","Hips"),"toe L-R",diff("LeftToeBase","RightToeBase"),
              "upper L",diff("LeftForeArm","LeftArm"),"fore L",diff("LeftHand","LeftForeArm"),
              "headfront",diff("headfront","Head"))
    sys.exit()

def shape(frame):
    pose = Pose(frame)
    # The boot separation drives opposite arm swings in the same phase as the source contacts.
    separation = (pose.point("LeftFoot")[2] - pose.point("RightFoot")[2]) / .88
    for side, sign in [("Left", 1), ("Right", -1)]:
        thigh, calf, foot, toe = [side + name for name in ("UpLeg", "Leg", "Foot", "ToeBase")]
        hip, knee, ankle, toes = [pose.point(name) for name in (thigh, calf, foot, toe)]
        weight = np.clip((ankle[1] - .30) / .48, 0, 1)
        if weight > 0:
            weight = weight**2 * (3 - 2*weight)
            # Bring the recovering heel underneath the pack. Preserve the low contact frames.
            goal = ankle + weight * np.array([0, -.245, .075])
            axis = norm(goal - hip)
            pole = knee - hip
            pole = norm(pole - np.dot(pole, axis) * axis)
            a, b = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
            length = np.clip(np.linalg.norm(goal - hip), abs(a-b) + .001, a+b - .001)
            along = (a*a - b*b + length*length) / (2*length)
            new_knee = hip + along*axis + np.sqrt(max(0, a*a-along*along))*pole
            original_foot = pose.world(foot)[0]
            pose.point_bone(thigh, calf, new_knee - hip)
            pose.point_bone(calf, foot, goal - new_knee)
            pose.local[indices[foot]] = pose.world(calf)[0].inv() * original_foot
            pose.point_bone(foot, toe, (1 - weight*.8)*norm(toes-ankle) + weight*.8*np.array([0, -1, .05]))

    # Keep the trunk inclined into travel. The collarbones retain their fitted attachment.
    trunk = pose.point("neck") - pose.point("Spine02")
    pose.point_bone("Spine02", "neck", [.35*trunk[0], trunk[1], .226*trunk[1]])
    gaze = pose.point("headfront") - pose.point("Head")
    pose.point_bone("Head", "headfront", [.4*gaze[0], .025*gaze[2], gaze[2]])
    for side, sign in [("Left", 1), ("Right", -1)]:
        arm, elbow, hand = [side + name for name in ("Arm", "ForeArm", "Hand")]
        drive = -sign*np.clip(separation, -1, 1)
        upper = np.radians(-10 + 34*drive)
        fore = upper + np.radians(81 + drive*8)
        pose.point_bone(arm, elbow, [sign*.20, -np.cos(upper), np.sin(upper)])
        pose.point_bone(elbow, hand, [-sign*.09, -np.cos(fore), np.sin(fore)])
    return pose

def write_clip():
    # Only animation data is packaged here. The character and equipment use their original skin.
    poses = [shape(i) for i in range(len(times))]
    poses[-1] = poses[0]
    data = bytearray()
    accessors, views, samplers, channels = [], [], [], []
    def append(values, kind):
        rows = np.array(values, dtype="<f4")
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=rows.nbytes))
        data.extend(rows.tobytes())
        accessors.append(dict(bufferView=len(views)-1, componentType=5126, count=len(rows), type=kind))
        if kind == "SCALAR":
            accessors[-1].update(min=[float(rows.min())], max=[float(rows.max())])
        return len(accessors)-1
    full_time = append(times, "SCALAR")
    endpoints = append(times[[0,-1]], "SCALAR")
    for (node, path), source_keys in tracks.items():
        if path == "rotation":
            keys = np.array([p.local[node].as_quat() for p in poses])
            for i in range(1, len(keys)):
                if np.dot(keys[i-1], keys[i]) < 0:
                    keys[i] *= -1
        else:
            keys = source_keys.copy()
        static = np.allclose(keys, keys[0], atol=1e-6, rtol=0)
        if static:
            keys = keys[[0,0]]
        time_track = endpoints if len(keys) == 2 else full_time
        output = append(keys, "VEC4" if path == "rotation" else "VEC3")
        channels.append(dict(target=dict(node=node, path=path), sampler=len(samplers)))
        samplers.append(dict(input=time_track, output=output, interpolation="STEP" if static else "LINEAR"))
    skeleton = [{k:v for k,v in n.items() if k in ("name", "children", "rotation", "scale", "translation")} for n in nodes]
    clip = dict(asset=dict(version="2.0"), scene=doc["scene"], scenes=doc["scenes"], nodes=skeleton,
                animations=[dict(name="run", channels=channels, samplers=samplers)], buffers=[dict(byteLength=len(data))],
                accessors=accessors, bufferViews=views)
    payload = json.dumps(clip, separators=(",", ":")).encode()
    payload += b" " * (-len(payload) % 4)
    target = ASSETS / "Art/CharacterMotion/Player/SoldierRun.glb"
    target.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28+len(payload)+len(data), len(payload), 0x4e4f534a)
                       + payload + struct.pack("<I4s", len(data), b"BIN\x00") + data)
    for label, sequence in [("source", [Pose(i) for i in range(len(times))]), ("revised", poses)]:
        heels = [p.point(side+"Foot")[1] for p in sequence for side in ("Left","Right")]
        arm = [p.point("LeftForeArm")-p.point("LeftArm") for p in sequence]
        print(label, "peak ankle height", round(max(heels),3), "max upper-arm backswing",
              round(max(np.degrees(np.arctan2(-v[2], -v[1])) for v in arm),1))

if __name__ == "__main__":
    write_clip()
