"""Source-only route contract; Unity world metres, (X, expected floor Y, Z).

No engine, input, harness or file-writing imports. Reconcile with the owner's
final ground and clearance evidence before using this draft on a candidate.
"""
import math


def flat(*points):
    return [(x, 0.0, z) for x, z in points]


GATE_TO_SPINE = flat((43, 0), (54, 0), (64, 0), (80, 0))
WORKS_ROAD = [
    (80, 0, -28), (80, .4, -34), (86, 1, -38), (92, 2, -41),
    (98, 2.65, -41), (106, 1.65, -41), (114, 1.35, -42),
    (122, 1.35, -42), (126, 1.8, -42), (132, 1.8, -42),
]
COURTS_ROAD = [
    (108, 0, -51), (110, 0, -51), (113, .6, -51),
    (116, 1.15, -46), (122, 1.35, -46), (126, 1.8, -42),
]
LANDING_TO_YARD = [(132, 1.8, -42), (134.5, 1.8, -42), (134.5, 1.2, -46.3)]


def yard(*points):
    return [(x, 1.2, z) for x, z in points]


ROUTES = {
    'freight': (
        GATE_TO_SPINE + flat(
            (80, 28), (80, 32), (80, 36), (80, 54), (80, 62.5),
            (75, 62.5), (73, 62.5), (69, 62.5),  # east-facing stores
            (73, 62.5), (75, 62.5), (80, 62.5), (80, 50),
            (83, 50), (84, 50), (87, 50),  # west-facing dispatch
            (84, 50), (80, 50), (80, 45), (75, 45), (68.5, 45),
            (65.8, 45), (68.5, 45), (75, 45), (80, 45),  # repaired gantry corridor
            (80, 54),
            (60, 54), (58, 54), (24, 54), (22, 54),  # Growers link
            (24, 54), (58, 54), (60, 54), (80, 54),
            (80, 36), (80, 32), (80, 28), (80, 0), (64, 0), (54, 0), (43, 0),
        )
    ),
    'works': (
        GATE_TO_SPINE + WORKS_ROAD + LANDING_TO_YARD[1:]
        + yard((136.7, -49), (136.7, -52.8), (131.3, -52.8),
               (131.3, -55), (131.3, -58.6),  # real shop threshold/interior
               (131.3, -55), (131.3, -52.8), (136.7, -52.8),
               (136.7, -49.5), (138.4, -49.5), (140.7, -49.5),
               (138.4, -49.5), (136.7, -49.5), (136.7, -59),
               (139.5, -59.6), (136.7, -59), (136.7, -49), (134.5, -46.3))
        + list(reversed(LANDING_TO_YARD))[1:]
        + [(126, 1.8, -42)] + list(reversed(COURTS_ROAD))[1:]
        + COURTS_ROAD[1:] + [(132, 1.8, -42)]
        + list(reversed(WORKS_ROAD))[1:]
        + flat((80, 0), (64, 0), (54, 0), (43, 0))
    ),
    'growers': flat(
        (43, 0), (13, 0), (13, 26), (22, 26),
        (22, 40), (22, 42.2), (22, 44.5), (22, 46),
        (22, 47.4), (-31.5, 47.4), (-31.5, 54), (22, 54),
        (22, 48), (22, 54),
        (-37, 54), (-37, 51.1), (-37, 54),  # west nursery
        (-26, 54), (-26, 51.1), (-26, 54),  # east nursery
        (-8.8, 54), (-8.8, 50.95), (-8.8, 54),  # water storage
        (-37, 54), (-37, 56), (-37, 64), (-37, 70.5),
        (-37, 64), (-22.5, 64), (-22.5, 70.5),
        (-22.5, 64), (-22.5, 56), (-22.5, 54),
        (-12, 54), (-12, 56), (-12, 64), (-12, 71),
        (-12, 64), (22, 64), (22, 70), (22, 64), (22, 60),
        (19.2, 60), (22, 60), (22, 54), (10, 54),
        (10, 58), (10, 59.4), (10, 60.6),  # packing interior, before counter
        (10, 59.4), (10, 58), (10, 54), (22, 54),
        (22, 48), (22, 46), (22, 44.5), (22, 42.2), (22, 40), (22, 26),
        (13, 26), (13, 0), (43, 0),
    ),
}

CAMERAS = {
    'freight': ['cam_frt_' + n for n in ('arrival', 'stores', 'dispatch', 'gantry', 'overview')],
    'works': ['cam_wrk_' + n for n in ('road', 'shop', 'repair', 'courts', 'overview')],
    'growers': ['cam_grw_' + n for n in ('core', 'street', 'beds', 'channels', 'nursery', 'packing', 'overview')],
}
# Route begins and ends at the same known inherited East Gate QA landmark.
START_LANDMARK = 'west_gate'  # stable legacy identifier; player-facing East Gate
CHECK_SPOTS = {'freight': (80, 0, 54), 'works': (136.7, 1.2, -52.8), 'growers': (22, 0, 54)}
INTERIORS = {
    'freight': flat((80, 50), (84, 50), (87, 50), (84, 50), (80, 50),
                    (80, 62.5), (75, 62.5), (73, 62.5), (69, 62.5),
                    (73, 62.5), (75, 62.5), (80, 62.5), (80, 54)),
    'works': yard((136.7, -52.8), (131.3, -52.8), (131.3, -55),
                  (131.3, -58.6), (131.3, -55), (131.3, -52.8), (136.7, -52.8)),
    'growers': flat((22, 54), (10, 54), (10, 58), (10, 60.6),
                    (10, 58), (10, 54), (22, 54)),
}
INTERIOR_STOPS = {
    'freight': [('dispatch', (87, 0, 50), (89.5, 49)), ('stores', (69, 0, 62.5), (66, 64.5))],
    'works': [('shop', (131.3, 1.2, -58.6), (131.3, -60))],
    'growers': [('packing', (10, 0, 60.6), (10, 61.7))],
}

# Only the owner's initial staging landmark can teleport. The new edge phase
# walks these approaches from the same inherited gate and reverses them home.
EDGE_ROWS = {'freight': 'Freight north', 'growers': 'Growers west', 'works': 'Works east'}
EDGE_XZ = {
    'freight': ((80, 67.8), (80, 78)),
    'growers': ((-43.8, 54), (-54, 54)),
    'works': ((143.8, -42.5), (153.8, -42.5)),
}


def edge_approach(zone, start):
    """Use known district circulation, then a short internal approach."""
    route = ROUTES[zone]
    prefix = route[:route.index(CHECK_SPOTS[zone])+1]
    if zone == 'freight':
        return prefix + [start]
    if zone == 'growers':
        return prefix + [start]
    # Stay east of the raised landing/ramp and north of the open repair shade.
    return prefix + yard((136.7, -49), (136.7, -42.5)) + [start]


def edge_bounds(start, end):
    """Allow a natural hump above endpoints, but catch a fall below their floor."""
    return min(start[1], end[1]) - .35, max(start[1], end[1]) + 1.5


def natural_probe(start, end, distance=.6):
    """A short grounded step beyond the mesh end, inside bounded shoulders."""
    dx, dz = end[0]-start[0], end[2]-start[2]
    length = math.hypot(dx, dz)
    if length == 0 or distance <= 0:
        raise ValueError('invalid shoulder probe direction')
    return end[0]+dx/length*distance, end[1], end[2]+dz/length*distance


def checkpoints(points, spacing=2.0):
    """Densify straight grades, retaining every authored bend and endpoint.

    Returns (target, segment_start, segment_end) for height evaluation at the
    *actual* measured X/Z rather than falsely flattening an entire ramp to Y0.
    """
    if not math.isfinite(spacing) or spacing <= 0:
        raise ValueError('spacing must be positive and finite')
    if not points:
        raise ValueError('empty route')
    if any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError('route points must be finite XYZ triples')
    yield points[0], points[0], points[0]
    for a, b in zip(points, points[1:]):
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        if length == 0:
            if a[1] != b[1]:
                raise ValueError('vertical step is not a walking grade')
            continue
        count = max(1, math.ceil(length / spacing))
        for n in range(1, count + 1):
            t = n / count
            yield tuple(a[i] + (b[i] - a[i]) * t for i in range(3)), a, b


def expected_height(position, a, b):
    dx, dz = b[0] - a[0], b[2] - a[2]
    length2 = dx * dx + dz * dz
    t = 0 if length2 == 0 else max(0, min(1, ((position[0] - a[0]) * dx + (position[2] - a[2]) * dz) / length2))
    return a[1] + (b[1] - a[1]) * t
