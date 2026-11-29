"""CPU-read owner's exported ground; no author imports, engines or native input."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import route_contract as C
sys.path.insert(0, str(ROOT/'art/basin_mountains_20261001'))
import glb_io


def main():
    paths = [
        ROOT/'art/ward_freight_20261128/staged-models/FreightApron_LOD0.glb',
        ROOT/'art/ward_works_20261128/staged-models/WorksRoads_LOD0.glb',
        ROOT/'art/ward_works_20261128/staged-models/WorksYard_LOD0.glb',
        ROOT/'art/ward_growers_20261128/staged-models/GrowersGround_LOD0.glb',
        ROOT/'art/ward_growers_20261128/staged-models/NorthSharedApron_LOD0.glb',
    ]
    triangles = []
    for path in paths:
        doc, meshes = glb_io.meshes(path)
        for node in doc['nodes']:
            assert not node.get('matrix'), 'Unresolved node matrix'
            assert node.get('translation', [0, 0, 0]) == [0, 0, 0]
            assert node.get('scale', [1, 1, 1]) == [1, 1, 1]
            assert node.get('rotation', [0, 0, 0, 1]) == [0, 0, 0, 1]
        for mesh in meshes:
            positions = mesh['P'].copy()
            positions[:, 0] *= -1  # glTFast reflected X: glTF to Unity world.
            triangles.append(positions[mesh['I']])
    tri = np.concatenate(triangles)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    det = (b[:, 2]-c[:, 2])*(a[:, 0]-c[:, 0])+(c[:, 0]-b[:, 0])*(a[:, 2]-c[:, 2])
    valid = abs(det) > 1e-10
    a, b, c, det = a[valid], b[valid], c[valid], det[valid]

    def top_height(point):
        x, _, z = point
        u = ((b[:, 2]-c[:, 2])*(x-c[:, 0])+(c[:, 0]-b[:, 0])*(z-c[:, 2]))/det
        v = ((c[:, 2]-a[:, 2])*(x-c[:, 0])+(a[:, 0]-c[:, 0])*(z-c[:, 2]))/det
        w = 1-u-v
        hit = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
        return None if not hit.any() else float((u*a[:, 1]+v*b[:, 1]+w*c[:, 1])[hit].max())

    def owned(point):
        x, _, z = point
        return (60 <= x <= 92 and 32 <= z <= 68 or
                22 <= x <= 60 and 52 <= z <= 56 or
                -44 <= x <= 24 and 48 <= z <= 72 or
                -41.5 <= x <= 20 and 44.7 <= z <= 48 or
                20 <= x <= 24 and 44 <= z <= 48 or
                x >= 80 and z <= -28)

    rows = []
    for zone in C.ROUTES:
        # Densify each independent polyline separately; never invent a segment
        # from the gate return to the separate first-person interior's start.
        samples = [p for route in [C.ROUTES[zone], C.INTERIORS[zone]] for p, _, _ in C.checkpoints(route, .25) if owned(p)]
        failures, maximum = [], 0
        for p in samples:
            actual = top_height(p)
            if actual is None or abs(actual-p[1]) > .16:
                failures.append(dict(target=p, exportedTopY=actual))
            elif actual is not None:
                maximum = max(maximum, abs(actual-p[1]))
        rows.append(dict(zone=zone, samples=len(samples), maxAbsoluteHeightDifferenceM=maximum, failures=failures))
    report = dict(
        passed=all(not r['failures'] for r in rows),
        scope='CPU barycentric read of five exported floor GLBs including R2 NorthSharedApron, identity nodes, centreline samples every<=0.25m against draft expected Y. Does not test Unity imports/colliders/player/routes through inherited core/Karaveen or props.',
        routes=rows,
        sources={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        routeSha256=hashlib.sha256((HERE/'route_contract.py').read_bytes()).hexdigest(),
    )
    (HERE/'ground-contract-audit.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2)[:4500])
    assert report['passed'], 'Draft floor heights disagree with exported ground'


if __name__ == '__main__':
    main()
