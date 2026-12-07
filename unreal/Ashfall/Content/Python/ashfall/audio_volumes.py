"""Step `audio-volumes`: place interior AAudioVolume reverb boxes vs dry exterior desert air on L_Ward.umap.

Wave 3 deliverable (Section 3.3 of docs/TODO-04-12-26.md).
Invoked by run_pass.py via:
  run(ctx, opts, scene=None)

Modifies L_Ward.umap: caller must hold the L_Ward baton (wait for L_WARD_CLEAR from @sky-lumen).
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import convert, paths  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 syntax check
    unreal = None
    ue = None

TAG = "ashfall.audio_volume"
FOLDER = "Ashfall/Audio"
REVERB_PATH = "/Game/Ashfall/Audio/MetaSounds/RE_InteriorSubtle"

# Interior spaces: shops, armoury, and shelters. Bounds resolve from placed level volumes/tags first,
# with Unity-coordinate fallbacks (metres) when a marker is absent.
INTERIOR_SPECS = (
    {
        "id": "salvage",
        "label": "AudioVolume_Interior_SalvageShop",
        "tag_hints": ("SkyLumen PPV: Salvage Shop", "Salvage shop interior", "look2.room.salvage", "salvage"),
        "fallback_unity_pos": (-21.55, 2.475, 18.0),
        "fallback_unity_half": (3.38, 1.975, 3.03),
        "reverb_volume": 0.26,
        "exterior_volume": 0.55,
        "exterior_lpf": 2400.0,
    },
    {
        "id": "field_supply",
        "label": "AudioVolume_Interior_FieldSupply",
        "tag_hints": ("SkyLumen PPV: Field Supply", "Field Supply interior", "look2.room.field_supply", "field_supply"),
        "fallback_unity_pos": (21.55, 2.475, -9.0),
        "fallback_unity_half": (3.38, 1.975, 3.03),
        "reverb_volume": 0.25,
        "exterior_volume": 0.55,
        "exterior_lpf": 2400.0,
    },
    {
        "id": "armoury",
        "label": "AudioVolume_Interior_RepairsArmoury",
        "tag_hints": ("SkyLumen PPV: Repairs Armoury", "Repairs armoury interior", "look2.room.armoury", "armoury"),
        "fallback_unity_pos": (21.55, 2.475, 9.0),
        "fallback_unity_half": (3.03, 1.975, 3.38),
        "reverb_volume": 0.30,
        "exterior_volume": 0.52,
        "exterior_lpf": 2200.0,
    },
    {
        "id": "home",
        "label": "AudioVolume_Interior_WardHome",
        "tag_hints": ("SkyLumen PPV: Player Home", "Ward home", "Player home", "look2.room.home", "home"),
        "fallback_unity_pos": (27.52, 1.632, -41.40),
        "fallback_unity_half": (2.933, 1.131, 1.103),
        "reverb_volume": 0.22,
        "exterior_volume": 0.45,
        "exterior_lpf": 1800.0,
    },
    {
        "id": "basic_general",
        "label": "AudioVolume_Interior_BasicGeneral",
        "tag_hints": ("SkyLumen PPV: Basic General", "Basic General", "basic_general"),
        "fallback_unity_pos": (8.0, 1.8, 15.8),
        "fallback_unity_half": (3.8, 2.2, 3.8),
        "reverb_volume": 0.24,
        "exterior_volume": 0.58,
        "exterior_lpf": 2600.0,
    },
    {
        "id": "repair_bay",
        "label": "AudioVolume_Interior_RepairBay",
        "tag_hints": ("SkyLumen PPV: East Repair Bay", "look2.room.repair_bay", "repair_bay", "Second Shift Robot Repair"),
        "fallback_unity_pos": (50.5, 2.5, -68.25),
        "fallback_unity_half": (5.5, 2.5, 6.5),
        "reverb_volume": 0.32,
        "exterior_volume": 0.55,
        "exterior_lpf": 2300.0,
    },
    {
        "id": "sc_potting",
        "label": "AudioVolume_Interior_SeedCourtPotting",
        "tag_hints": ("SkyLumen PPV: Seed Court Potting", "sc_potting"),
        "fallback_unity_pos": (93.5, 2.5, -75.5),
        "fallback_unity_half": (4.5, 2.4, 4.5),
        "reverb_volume": 0.24,
        "exterior_volume": 0.55,
        "exterior_lpf": 2400.0,
    },
)


def _remove_existing():
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    return len(victims)


def _find_room_bounds(all_level_actors, spec):
    """Resolve (center_ue, half_extent_ue, source) from placed interior volumes or scene actors."""
    hints = [h.lower() for h in spec["tag_hints"]]

    # 1. Check existing Look2 interior or SkyLumen PPV bounds first.
    for a in all_level_actors:
        label = str(a.get_actor_label()).lower()
        tags = [str(t).lower() for t in a.get_editor_property("tags")]
        matched = any(h in label for h in hints) or any(any(h in t for h in hints) for t in tags)
        if not matched:
            continue

        box = a.get_component_by_class(unreal.BoxComponent)
        if box is not None and ("look2" in label or any("look2" in t for t in tags) or "skylumen" in label):
            loc = a.get_actor_location()
            ext = box.get_scaled_box_extent()
            if ext.x >= 50.0 and ext.y >= 50.0 and ext.z >= 50.0:
                return (loc.x, loc.y, loc.z), (ext.x, ext.y, ext.z), "box:" + str(a.get_actor_label())

        if isinstance(a, unreal.PostProcessVolume) and not a.get_editor_property("unbound"):
            origin, ext = a.get_actor_bounds(False)
            if ext.x >= 50.0 and ext.y >= 50.0 and ext.z >= 50.0:
                return (origin.x, origin.y, origin.z), (ext.x, ext.y, ext.z), "ppv:" + str(a.get_actor_label())

    # 2. Aggregate bounds of scene actors belonging to the interior root path.
    pts_min = [1e18, 1e18, 1e18]
    pts_max = [-1e18, -1e18, -1e18]
    hits = 0
    primary_hint = hints[0]
    for a in all_level_actors:
        tags = [str(t).lower() for t in a.get_editor_property("tags")]
        if not any(primary_hint in t for t in tags):
            continue
        origin, ext = a.get_actor_bounds(True)
        if ext.x <= 1.0 and ext.y <= 1.0 and ext.z <= 1.0:
            continue
        pts_min[0] = min(pts_min[0], origin.x - ext.x)
        pts_min[1] = min(pts_min[1], origin.y - ext.y)
        pts_min[2] = min(pts_min[2], origin.z - ext.z)
        pts_max[0] = max(pts_max[0], origin.x + ext.x)
        pts_max[1] = max(pts_max[1], origin.y + ext.y)
        pts_max[2] = max(pts_max[2], origin.z + ext.z)
        hits += 1

    if hits > 0:
        center = tuple((pts_min[i] + pts_max[i]) * 0.5 for i in range(3))
        half = tuple(max(200.0, min(1500.0, (pts_max[i] - pts_min[i]) * 0.45)) for i in range(3))
        return center, half, "scene_actors:%d" % hits

    # 3. Fallback to calibrated Unity coordinates (half extents in metres).
    center = convert.unity_point_to_ue(spec["fallback_unity_pos"])
    hx, hy, hz = spec["fallback_unity_half"]
    half = (hx * 100.0, hz * 100.0, hy * 100.0)
    return center, half, "fallback"


def _spawn_audio_volume(label, location, tags):
    vol = ue.actors().spawn_actor_from_class(
        unreal.AudioVolume,
        unreal.Vector(*location),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0),
        False,
    )
    if vol is None:
        raise RuntimeError("could not spawn AAudioVolume %s" % label)
    vol.set_actor_label(label)
    vol.set_editor_property("tags", [unreal.Name(t) for t in tags])
    vol.set_folder_path(unreal.Name(FOLDER))
    return vol


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("audio_volumes requires Unreal Editor Python environment")

    builder_cls = getattr(unreal, "AshfallMetaSoundBuilder", None)
    if builder_cls is None:
        raise RuntimeError("AshfallMetaSoundBuilder C++ class not found (run ue_integrate.sh audio_ms first)")

    reverb = ue.load(REVERB_PATH)
    if reverb is None:
        raise RuntimeError("RE_InteriorSubtle missing; run `audio` step first")

    ue.open_or_create_level(paths.MAP_WARD)
    removed = _remove_existing()
    all_actors = ue.all_actors()

    # Dry exterior desert baseline volume (large bounds, low priority, reverb off).
    ext_vol = _spawn_audio_volume("AudioVolume_ExteriorDesert", (0.0, 0.0, 0.0), (TAG, TAG + ".exterior"))
    ext_res = builder_cls.configure_audio_volume_box(
        ext_vol,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Vector(120000.0, 120000.0, 30000.0),
        None,
        0.0,
        0.5,
        1.0,
        20000.0,
        -1.0,
    )
    ext_ok = isinstance(ext_res, str) and ext_res.startswith("OK")
    if not ext_ok:
        ctx.warn("exterior AudioVolume box check failed: %s" % (ext_res,))

    placed = []
    for spec in INTERIOR_SPECS:
        center, half, source = _find_room_bounds(all_actors, spec)
        vol = _spawn_audio_volume(spec["label"], center, (TAG, TAG + ".interior", TAG + "." + spec["id"]))
        res = builder_cls.configure_audio_volume_box(
            vol,
            unreal.Vector(*center),
            unreal.Vector(*half),
            reverb,
            float(spec["reverb_volume"]),
            0.45,
            float(spec["exterior_volume"]),
            float(spec["exterior_lpf"]),
            10.0,
        )
        summary = str(res)
        ok_vol = summary.startswith("OK")
        if not ok_vol:
            ctx.error("interior AudioVolume %s failed: %s" % (spec["id"], summary))
        placed.append({
            "id": spec["id"],
            "label": spec["label"],
            "source": source,
            "center_cm": [round(v, 1) for v in center],
            "half_cm": [round(v, 1) for v in half],
            "reverb_volume": spec["reverb_volume"],
            "exterior_volume": spec["exterior_volume"],
            "exterior_lpf": spec["exterior_lpf"],
            "ok": ok_vol,
            "summary": summary,
        })
        ctx.info("audio-volumes: %s (%s) -> %s" % (spec["id"], source, summary))

    ue.save_level()
    report = {
        "removed": removed,
        "exterior_ok": ext_ok,
        "reverb_effect": REVERB_PATH,
        "interiors": placed,
    }
    ctx.write_json("audio-volumes-report.json", report)
    return report
