"""Source review renders of the staged walk-in Repairs (Cycles on the CPU; not the game's render).

  blender.sh art/armour_crafting_20261122/repairs/review.py [-- views=a,b]
"""
import bpy, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NA = HERE.parents[1] / "north_avenue_20260930"
src = (NA / "review_north.py").read_text().replace("\nmain()\n", "\n")
ns = {"__file__": str(NA / "review_north.py"), "__name__": "review_north"}
exec(compile(src, str(NA / "review_north.py"), "exec"), ns)
ns["TINTS"].update({"SS_Timber": (0.36, 0.25, 0.16), "SS_Boards": (0.42, 0.3, 0.19), "SS_Enamel": (0.85, 0.84, 0.8),
                    "SS_BulbWarm": (1.0, 0.75, 0.45), "WS_Ember": (1.0, 0.16, 0.02), "WS_CladTeal": (0.3, 0.45, 0.46)})
ns["EMIT"].update({"SS_BulbWarm", "WS_Ember"})
ns["MODELS"] = HERE / "staged"
ns["OUT"] = HERE / "review"
ns["OUT"].mkdir(exist_ok=True)
U = ns["U"]
VIEWS = {
    "street": ((-1.0, 1.9, 7.5), (-1.0, 1.9, -2.0), 28),
    "bay_in": ((-0.9, 2.1, 1.9), (-1.0, 1.3, -5.6), 22),
    "forge": ((1.0, 2.1, -3.6), (-3.1, 1.4, -1.9), 22),
    "bench": ((-1.6, 2.2, -2.5), (0.3, 1.3, -6.2), 22),
    "plates": ((-2.1, 2.1, -3.2), (3.3, 1.6, -3.9), 22),
    "sign": ((-1.3, 2.2, 6.0), (-1.3, 3.5, 1.4), 40),
    "out": ((1.0, 2.2, -5.1), (-1.3, 1.6, 0.0), 20),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pick = [a[6:] for a in args if a.startswith("views=")]
    sc = ns["setup"]("Repairs")
    sc.cycles.samples = 40
    room = json.loads((HERE / "staged/repairs.json").read_text())["interior"]
    lamps = [(l["pos"], 150, (1.0, 0.8, 0.58)) for l in room["lamps"]] + [(room["forge_light"], 14, (1.0, 0.3, 0.08))]
    for k, ((x, y, z), watts, colour) in enumerate(lamps):
        L = bpy.data.objects.new("lamp%d" % k, bpy.data.lights.new("lamp%d" % k, "POINT"))
        L.data.energy, L.data.color, L.data.shadow_soft_size = watts, colour, 0.06
        L.location = U((x, y - 0.06, z))
        sc.collection.objects.link(L)
    x, y, z = room["torr"]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.8, location=U((x, y + 0.9, z)))
    for v in (pick[0].split(",") if pick else VIEWS):
        eye, target, lens = VIEWS[v]
        ns["shoot"](sc, "repairs_" + v, eye, target, lens)


main()
