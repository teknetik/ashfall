"""Check (no Blender): every vertex of the new prop parts in FieldSupply_LOD0/1.glb lies inside a furniture or wall
collider of the record (expanded by TOL), so the props reach no further into the room than the walk-in colliders the
routes were checked against. Usage: python3 check_props.py [MODELS_DIR]"""
import json, struct, sys
from pathlib import Path
import numpy as np
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / "unity/AthenHill/Assets/AthenHill/Art/WardShops/Models"
TOL = 0.04
CT = {5126: 'f', 5123: 'H', 5125: 'I'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(p):
    b = p.read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); o = 20 + n
    return j, b[o + 8:o + 8 + struct.unpack_from('<I', b, o)[0]]
def acc(j, bn, i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    return np.frombuffer(bn, dtype='<' + CT[a['componentType']], count=a['count'] * NC[a['type']],
                         offset=bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, NC[a['type']])
rec = json.loads((D / "field_supply.json").read_text())
boxes = [(np.array(c["center"]) - np.array(c["size"]) / 2 - TOL, np.array(c["center"]) + np.array(c["size"]) / 2 + TOL, c["name"]) for c in rec["colliders"]]
# wall-mounted fittings with no collider, on the 5 Oct boxes' footprints (distribution board, junction box), with the
# cable glands on their tops; rear wall inner face z = -6.48, north wall x = 3.38
ZR, XI = -6.48, 3.38
boxes += [(np.array([2.4, 1.35, ZR]) - TOL, np.array([3.1, 2.334, ZR + 0.2]) + TOL, "5 Oct board footprint"),
          (np.array([XI - 0.12, 1.35, -1.48]) - TOL, np.array([XI, 1.576, -1.22]) + TOL, "5 Oct junction box footprint")]
out, bad_all = {}, 0
for lod in (0, 1):
    j, bn = load(D / f"FieldSupply_LOD{lod}.glb")
    for m in j['meshes']:
        if not any(k in m['name'] for k in ("InteriorFittings", "InteriorSupplies", "InteriorLabels", "InteriorGlass", "InteriorScreens")):
            continue
        P = np.concatenate([acc(j, bn, p['attributes']['POSITION']) for p in m['primitives']]) * np.array([-1, 1, 1])   # glTF -> Unity
        inside = np.zeros(len(P), bool)
        for lo, hi, _ in boxes:
            inside |= np.all((P >= lo) & (P <= hi), axis=1)
        bad = P[~inside]
        out[m['name']] = {"vertices": int(len(P)), "outside": int(len(bad)), "examples": np.round(bad[:5], 3).tolist()}
        bad_all += len(bad)
print(json.dumps(out, indent=1))
print("OK" if bad_all == 0 else f"{bad_all} vertices outside the colliders (+{TOL} m)")
sys.exit(0 if bad_all == 0 else 1)
