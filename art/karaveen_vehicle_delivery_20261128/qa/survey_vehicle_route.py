"""CPU-only source survey. Does not import a game harness or start an engine.

This is an anchor/layout audit, not a collider or rendered-mesh clearance proof.
The current Unity scene and runtime volume probes remain authoritative.
"""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ROUTE = [(80, 0, 12), (80, 0, 28), (80, 0, 32), (80, 0, 36), (80, 0, 48)]
INPUTS = {
    'karaveen': ROOT/'art/ward_area5_karaveen_20261128/layout.json',
    'freight': ROOT/'art/ward_freight_20261128/layout.json',
    'berms_variety': ROOT/'art/berms_variety_20261120/placements.json',
    'berms_density': ROOT/'art/berms_density_20261121/placements.json',
    'scene': ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity',
    'district_source': ROOT/'unity/AthenHill/Assets/AthenHill/Editor/WardDistrictExpansion20261128.cs',
    'karaveen_source': ROOT/'unity/AthenHill/Assets/AthenHill/Editor/WardKaraveen20261128.cs',
}


def anchor_distance(x, z):
    return math.hypot(x-80, max(12-z, z-48, 0))


def survey():
    near, broad = [], []
    for name in ['karaveen', 'freight']:
        data = json.loads(INPUTS[name].read_text())
        for category, rows in data.items():
            for row in rows:
                if 'p' not in row:
                    continue
                x, y, z = row['p']
                d = anchor_distance(x, z)
                info = dict(source=name, category=category, name=row['name'], position=[x,y,z],
                            anchorDistanceMetres=d, scale=row.get('scale'))
                if d <= 2:
                    near.append(info)
                if d <= 4:
                    broad.append(info)
    legacy = []
    for name in ['berms_variety', 'berms_density']:
        data = json.loads(INPUTS[name].read_text())
        for row in data.get('prefabs', []):
            if 70 < row['x'] < 90 and 0 < row['z'] < 60:
                legacy.append(dict(source=name, **row))
        for row in data.get('chunks', []):
            centre = row.get('centre')
            if centre and 60 < centre[0] < 100 and -10 < centre[2] < 70:
                legacy.append(dict(source=name, **row))
    return dict(
        status='source-only; native vehicle clearance not yet measured',
        route=ROUTE,
        rationale='Straight north along the existing flat X80 spine; park on spine and unload on foot. No shed interior or narrow-link U-turn.',
        floor='Authored collision support Y0 throughout; visible paving may be slightly above the support. Probe the current saved scene.',
        vehicle=dict(length=3.588, width=1.836, height=2.116, wheelbase=2.04, centralSteeringDegrees=24,
                     nominalCentreTurningRadius=2.04/math.tan(math.radians(24))),
        connector=dict(x=[77.9,82.1], z=[32,36], width=4.2,
                       nominalStraightSideMargin=(4.2-1.836)/2,
                       source='WardDistrictExpansion20261128.TerrainCuts Freight'),
        routeAnchorsWithin2m=near,
        routeAnchorsWithin4m=sorted(broad,key=lambda row:row['anchorDistanceMetres']),
        legacyPlacementsInBroadRegion=legacy,
        proposedGroundClusterRemovals=[],
        removalPolicy='No source anchor finding justifies removing a cluster now. Only remove/trim a collider/rendered cluster named by current vehicle-volume or underbody probes, saving path, GUID/localID, original enabled/active state and replacement geometry first.',
        preserve=[
            'Ward Karaveen arrival yard (20261128)/Measured greybox and collision/Supported arrival yard',
            'Ward Freight receiving and stores (20261128)/Finished architecture/FreightApron',
            'Basin expanse current scoped mesh derivatives',
            'Ward district natural shoulders (20261128)',
        ],
        limits=[
            'Placement anchors do not describe prop/collider extents, scaled bounds or prefab overrides.',
            'Existing pedestrian capsule/width checks do not qualify this vehicle.',
            'Legacy manifests are dated authoring records and may not fully describe the saved scene.',
            'No engine, raycast, live vehicle, native performance or gameplay test was run by this survey.',
        ],
        sources={name:dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for name,path in INPUTS.items()},
    )


if __name__ == '__main__':
    report = survey()
    (OUT/'route-source-survey.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({key:report[key] for key in ['status','route','vehicle','connector','routeAnchorsWithin2m','legacyPlacementsInBroadRegion','proposedGroundClusterRemovals']},indent=2))
