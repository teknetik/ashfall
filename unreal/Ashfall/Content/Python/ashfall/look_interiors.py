"""Step `interiors` (look pass 2, 2 Dec 2026): interior light levels translated from Unity, plus the look gaps.

Why interiors were dark (port/NOTES-look2.md, "Cause"): Unity's city has no baked light probes, so every renderer takes
the sky's trilight ambient UNOCCLUDED - a booth under a roof is lit by the whole sky as if it stood in the street. The
four walk-in rooms override that with InteriorLighting (a custom SH probe: sky ambient x ambientScale x warm tint, plus
a horizon term through the opening, plus their own layer-7 lamps). Unreal's Lumen occludes the sky light correctly, so
the same booth only gets what bounces in. Exposure is manual in both (look.POST_PROCESS), so it is not the cause.

The translation is Lumen "skylight leaking" (PostProcessSettings.LumenSkylightLeaking; LumenTracingCommon.ush
GetSkylightLeaking: every GI ray that hits geometry also returns sky radiance x leak x tint, full beyond
LumenFullSkylightLeakingDistance). Leak 1 is Unity's unoccluded ambient; a room's leak is its InteriorLighting
ambientScale with its tint. Post-process settings are per view (blended by camera position), so:
  * one unbound volume (tag ashfall.look2) carries the city-wide leak (the booth, porches, shade);
  * one bounded volume per Unity InteriorLighting room (box = the room's Unity bounds, from its exported reflection
    probe, which Unity sized to the same box) carries that room's leak, with Unity's blend distance.
No light is added for the ambient term: leaking costs no extra rays.

Actors placed here are NOT tagged ashfall.imported, so a `place` run does not remove them; they are found by
ashfall.look2 and replaced on every run of this step (idempotent). `rollback` (opts.steps contains only this step and
ASHFALL_LOOK2_ROLLBACK=1) removes them.
"""
import os

import unreal

from . import convert, paths, ue

TAG = "ashfall.look2"
FOLDER = "Ashfall/Look2"

# City-wide leak (Unity: unoccluded trilight ambient on every renderer) and the distance at which a ray hit leaks fully.
GLOBAL = {"leak": 1.0, "tint": (1.5, 1.5, 1.5), "full_distance_cm": 1000.0, "priority": 1.5}

# Unity InteriorLighting rooms (Scenes/AthenHill.unity, read-only): ambientScale, ambientTint, openingLight, and the
# room box from the exported reflection probe of the same room ("<root>/Interior reflection", Unity world axes, metres).
# leak = ambientScale (+ openingLight share of the horizon term, folded in by tuning below); blend = blendMetres 1.4.
ROOMS = [
    {"id": "salvage", "probe": "Salvage shop interior/Interior reflection", "ambientScale": 0.30, "openingLight": 0.55},
    {"id": "field_supply", "probe": "Field Supply interior/Interior reflection", "ambientScale": 0.30, "openingLight": 0.55},
    {"id": "armoury", "probe": "Repairs armoury interior/Interior reflection", "ambientScale": 0.42, "openingLight": 0.75},
    {"id": "home", "probe": "Ward home/Interior reflection", "ambientScale": 0.30, "openingLight": 0.55},
    {"id": "repair_bay", "pos": (50.5, 2.5, -68.25), "size": (11.0, 5.0, 13.0), "ambientScale": 0.35, "openingLight": 0.55},
]
ROOM_TINT = (1.0, 0.88, 0.74)       # InteriorLighting.ambientTint (all four rooms)
# Calibration (measured, l2b): leak is capped at 1 = the outdoor sky radiance, and with leak 0.9 the rooms stayed at
# 0.5-0.75 of Unity by day; Unity's ambient is not the same quantity as Unreal's sky light (SkyLightPeakIntensity was
# tuned for outdoor shade), so the tint carries the remaining factor.
ROOM_TINT_GAIN = 3.0
ROOM_LEAK_SCALE = 3.0               # tuned (l2a at 1.0: rooms 0.3-0.7 of Unity by day); leak capped at 1
ROOM_BLEND_CM = 140.0               # InteriorLighting.blendMetres
ROOM_PRIORITY = 2.0

# Indoor lamps (Unity renderingLayerMask 128, "Light Layer 7": the four rooms, the home, the repair bay, the bench
# lamps). The importer places every lamp at units.SCENE_LIGHT_SCALE (0.7), a compensation for Unity's light budget and
# distance fade of CITY lamps; InteriorLighting's lamps had neither (full strength whenever the viewer is within 34 m),
# so they get this scale instead (1.0 = Unity's authored intensity).
INDOOR_LAMP_SCALE = 0.85
INDOOR_LAYER = 128


def apply_indoor_lamps(ctx, scene, rollback=False):
    from . import units
    want = {}
    for l in scene.get("lights", []):
        is_bg_spot = "Basic General/Practical lights/Counter lamp" in l["path"] or "Basic General/Practical lights/Pier lamp" in l["path"]
        if (int(l.get("renderingLayerMask") or 0) == INDOOR_LAYER or is_bg_spot) and l["type"] in ("point", "spot"):
            want["LIGHT " + l["path"]] = l
    scale = units.SCENE_LIGHT_SCALE if rollback else INDOOR_LAMP_SCALE
    done = []
    for a in ue.all_actors():
        label = str(a.get_actor_label())
        l = want.get(label)
        if l is None:
            continue
        comp = a.get_component_by_class(unreal.LocalLightComponent)
        if comp is None:
            continue
        if "Basic General/Practical lights/Counter lamp" in l["path"]:
            item_scale = units.SCENE_LIGHT_SCALE * (1.0 if rollback else 0.68)
        elif "Basic General/Practical lights/Pier lamp" in l["path"]:
            item_scale = units.SCENE_LIGHT_SCALE * (1.0 if rollback else 0.78)
        else:
            item_scale = scale
        comp.set_intensity(float(l["intensity"]) * units.POINT_CANDELA_PER_UNITY / units.SCENE_LIGHT_SCALE * item_scale)
        a.modify()
        done.append((l["path"], round(float(l["intensity"]) * item_scale, 3)))
    ctx.info("look2: %d indoor lamps at x%.2f of Unity intensity" % (len(done), scale))
    return done


def _settings(pp_settings, leak, tint, full_distance_cm):
    s = pp_settings
    s.set_editor_property("override_lumen_skylight_leaking", True)
    s.set_editor_property("lumen_skylight_leaking", float(leak))
    s.set_editor_property("override_lumen_skylight_leaking_tint", True)
    s.set_editor_property("lumen_skylight_leaking_tint", unreal.LinearColor(*(list(tint) + [1.0])))
    s.set_editor_property("override_lumen_full_skylight_leaking_distance", True)
    s.set_editor_property("lumen_full_skylight_leaking_distance", float(full_distance_cm))
    return s


def _untag_imported(a, extra):
    a.set_editor_property("tags", [unreal.Name(TAG)] + [unreal.Name(t) for t in extra])


def remove_existing():
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    return len(victims)


def place_global(ctx):
    vol = ue.spawn(unreal.PostProcessVolume, "Look2 interiors: city skylight leak", folder=FOLDER)
    _untag_imported(vol, ("look2.global",))
    vol.set_editor_property("unbound", True)
    vol.set_editor_property("priority", GLOBAL["priority"])
    vol.set_editor_property("settings", _settings(vol.get_editor_property("settings"), GLOBAL["leak"], GLOBAL["tint"],
                                                  GLOBAL["full_distance_cm"]))
    return vol


def room_box(scene, probe_path):
    for p in scene.get("reflectionProbes", []):
        if p["path"] == probe_path:
            c = convert.unity_point_to_ue(p["position"])
            sx, sy, sz = p["size"]                      # Unity world axes; Unreal (X, Y, Z) = (-x, z, y)
            half = (sx * 50.0, sz * 50.0, sy * 50.0)
            return c, half
    return None, None


def place_room(ctx, scene, room):
    if "pos" in room:
        centre = convert.unity_point_to_ue(room["pos"])
        sx, sy, sz = room["size"]
        half = (sx * 50.0, sz * 50.0, sy * 50.0)
    else:
        centre, half = room_box(scene, room["probe"])
        if centre is None:
            ctx.warn("look2: no reflection probe %s; room %s not placed" % (room["probe"], room["id"]))
            return None
    a = ue.spawn(unreal.Actor, "Look2 interior: %s" % room["id"], folder=FOLDER)
    _untag_imported(a, ("look2.room", "look2.room." + room["id"]))
    adder = ue.ComponentAdder(a)
    box_handle, box = adder._add(adder.parent, unreal.BoxComponent, "Bounds")
    box.set_box_extent(unreal.Vector(*half))
    box.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
    box.set_editor_property("hidden_in_game", True)
    _, pp = adder._add(box_handle, unreal.PostProcessComponent, "Interior")
    pp.set_editor_property("unbound", False)
    pp.set_editor_property("priority", ROOM_PRIORITY)
    pp.set_editor_property("blend_radius", ROOM_BLEND_CM)
    leak = min(1.0, room["ambientScale"] * ROOM_LEAK_SCALE)
    pp.set_editor_property("settings", _settings(pp.get_editor_property("settings"), leak, tuple(c * ROOM_TINT_GAIN for c in ROOM_TINT),
                                                 GLOBAL["full_distance_cm"]))
    a.set_actor_location(unreal.Vector(*centre), False, False)
    return {"id": room["id"], "centre": centre, "half": half, "leak": leak}


def apply_lamp_emissive(ctx, scene):
    """Circuit emissive materials (signs, lamp lenses) whose exported pbr emissive is black: set the MI's EmissiveColor
    from Unity's raw _EmissionColor (scene.material_parameters now does the same for future `materials` runs). The
    master multiplies it by MPC_Ward.LampStrength (UseLampStrength), as CityLightCircuit scaled its clones."""
    from . import scene as S
    mats = S.index(scene, "materials")
    lamp = set((scene.get("lightCircuit") or {}).get("emissiveMaterials") or [])
    changed = []
    for key in sorted(lamp):
        m = mats.get(key)
        if not m or m.get("master") != "standard" or any((m.get("pbr") or {}).get("emissiveColor") or [0, 0, 0]):
            continue
        rgb = S.material_parameters(m, lamp)["vectors"]["EmissiveColor"]
        mi = ue.load(paths.material_instance_path(key))
        if mi is None:
            ctx.warn("look2: lamp MI %s (%s) missing" % (key, m.get("name")))
            continue
        lib = ue.mel()
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("EmissiveColor"), unreal.LinearColor(*rgb))
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("UseLampStrength"), 1.0)
        lib.update_material_instance(mi)
        ue.save(mi)
        changed.append((m.get("name"), [round(x, 3) for x in rgb[:3]]))
    ctx.info("look2: lamp emissive set on %d MIs %s" % (len(changed), changed))
    return changed


# Bench lighting in use (Unity BenchLook on "Steady Hands bench light"; C++ Look/AshfallBenchLook). Only Brann's
# Steady Hands bench has one in Unity; Torr's vest/plate/helmet benches and the fabrication bench are lit by their
# rooms' lamps (Repairs armoury "Pendant over the armour bench", Salvage "Pendant over the workbench" + "Fabricator glow").
BENCH_LOOKS = [
    {"id": "steady_hands", "work": "Steady Hands bench light/Bench work lamp",
     "glow": ["Salvage shop interior/Lamps/Fabricator glow"], "room_prefix": "Salvage shop interior/Lamps/",
     "roomDim": 0.85, "glowDim": 0.04, "fadeSeconds": 0.6},
]


def place_bench_looks(ctx):
    cls = ue.load_project_class("/Script/Ashfall.AshfallBenchLook")
    if cls is None:
        ctx.warn("look2: AAshfallBenchLook not built yet; bench lamps not wired")
        return []
    by_label = {}
    for a in ue.all_actors():
        lab = str(a.get_actor_label())
        if lab.startswith("LIGHT "):
            by_label[lab[6:]] = a
    out = []
    for b in BENCH_LOOKS:
        work = by_label.get(b["work"])
        if work is None:
            ctx.warn("look2: bench %s: no work lamp %s" % (b["id"], b["work"]))
            continue
        glow = [by_label[g] for g in b["glow"] if g in by_label]
        room = [a for lab, a in by_label.items() if lab.startswith(b["room_prefix"]) and lab not in b["glow"]]
        look = ue.spawn(cls, "Look2 bench look: %s" % b["id"], folder=FOLDER)
        _untag_imported(look, ("look2.bench",))
        look.set_actor_location(work.get_actor_location(), False, False)
        look.set_editor_property("work_lamp", work)
        look.set_editor_property("glow_lamps", glow)
        look.set_editor_property("room_lamps", room)
        look.set_editor_property("room_dim", b["roomDim"])
        look.set_editor_property("glow_dim", b["glowDim"])
        look.set_editor_property("fade_seconds", b["fadeSeconds"])
        out.append({"id": b["id"], "glow": len(glow), "room": len(room)})
    ctx.info("look2: bench looks %s" % out)
    return out


FILL_COLOR = (1.0, 0.90, 0.78)
# Shadowless room ambient fill lights (id, Unity pos metres, attenuation radius cm, intensity cd) to supplement Lumen
# skylight leaking in occluded walk-in rooms and open bays where l2c stayed below 0.8x Unity.
FILL_LIGHTS = [
    ("home_w", (26.2, 1.9, -41.4), 450.0, 4.5),
    ("home_e", (28.6, 1.9, -41.4), 450.0, 4.5),
    ("repair_bay_n", (50.5, 2.9, -64.5), 1050.0, 17.0),
    ("repair_bay_s", (50.5, 2.9, -71.5), 1050.0, 17.0),
    ("field_supply", (21.55, 2.7, -9.0), 650.0, 6.0),
    ("field_supply_counter", (20.8, 2.25, -7.2), 260.0, 1.6),
    ("armoury", (21.2, 2.8, 8.2), 650.0, 4.9),
    ("salvage", (-21.8, 2.7, 18.2), 650.0, 5.0),
    ("sc_potting", (93.5, 2.5, -75.5), 700.0, 4.5),
]


def place_fill_lights(ctx):
    """Spawn shadowless Movable PointLight actors for occluded rooms (tagged ashfall.look2 for clean rollback)."""
    out = []
    for fid, pos_m, range_cm, intensity_cd in FILL_LIGHTS:
        a = ue.spawn(unreal.PointLight, "Look2 fill: %s" % fid, folder=FOLDER)
        _untag_imported(a, ("look2.fill", "look2.fill." + fid))
        a.set_actor_location(unreal.Vector(*convert.unity_point_to_ue(pos_m)), False, False)
        comp = ue.component(a, unreal.PointLightComponent)
        comp.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
        comp.set_light_color(unreal.LinearColor(*(FILL_COLOR + (1.0,))), True)
        comp.set_intensity_units(ue.enum_value("LightUnits", "CANDELAS"))
        comp.set_intensity(float(intensity_cd))
        comp.set_attenuation_radius(float(range_cm))
        comp.set_cast_shadows(False)
        comp.set_use_inverse_squared_falloff(True)
        comp.set_source_radius(120.0)
        out.append((fid, intensity_cd, range_cm))
    ctx.info("look2: %d fill lights placed" % len(out))
    return out


def run(ctx, opts, scene=None):
    from . import scene as S
    scene = scene or S.load_valid(opts.scene)[0]
    out_emissive = apply_lamp_emissive(ctx, scene) if os.environ.get("ASHFALL_LOOK2_ROLLBACK") != "1" else []
    ue.open_or_create_level(paths.MAP_WARD)
    removed = remove_existing()
    out = {"removed": removed, "rooms": [], "lampEmissive": out_emissive}
    people = os.environ.get("ASHFALL_LOOK2_PEOPLE", "1") == "1"
    if os.environ.get("ASHFALL_LOOK2_ROLLBACK") == "1":
        ctx.info("look2: rollback, removed %d actors" % removed)
        apply_indoor_lamps(ctx, scene, rollback=True)
        ue.save_level()
        if people:
            out["characters"] = len(apply_characters(ctx, None, rollback=True))
        return out
    if people:
        out["characters"] = len(apply_characters(ctx, build_character_master(ctx)))
    out["indoorLamps"] = apply_indoor_lamps(ctx, scene)
    out["fillLights"] = place_fill_lights(ctx)
    place_global(ctx)
    out["global"] = dict(GLOBAL)
    out["benchLooks"] = place_bench_looks(ctx)
    for room in ROOMS:
        r = place_room(ctx, scene, room)
        if r:
            out["rooms"].append(r)
    ue.save_level()
    ctx.info("look2: global leak %.2f, %d rooms %s (removed %d old)" % (
        GLOBAL["leak"], len(out["rooms"]), [(r["id"], round(r["leak"], 2)) for r in out["rooms"]], removed))
    ctx.write_json("look2-interiors.json", out)
    return out


# --- people: skin shading and the night actor terms (look pass 2) ------------------------------------------------
#
# Characters arrive as Interchange glTF instances of /InterchangeAssets/gltf/.../MI_Default_Opaque(_DS) (one material per
# character: base colour, normal, ORM). M_WardCharacter keeps that glTF lighting model and adds:
#  * Subsurface Profile shading (engine default skin profile) with the scatter amount (Opacity) from a soft skin-tone
#    mask on the base colour (G/R and B/R ratios of skin), since the Rodin textures carry skin and clothes in one map;
#  * Unity NightActorLighting translated as a material term (no light, no shadow map): at night actors get extra
#    ambient (sky ambient x actorAmbientGain) and a camera-side fill (viewerFillColor x viewerFillIntensity from
#    viewerFillElevation above the actor-to-camera line), both x NightAmount (MPC_Ward, 1 - sun visibility). Emissive
#    = base x AO x those terms is what Unity's per-renderer SH probe added to the diffuse.
CHARACTER_MASTER = "/Game/Ashfall/Materials/M_WardCharacter"
CHARACTER_MI_FOLDER = "/Game/Ashfall/Ported/Materials/Look2/Characters"
# NightActorLighting (scene values): actorAmbientGain 2, viewerFillColor (.72,.78,.95), viewerFillIntensity .25, elevation 25.
NIGHT_ACTOR = {"AmbientGain": 1.15, "NightAmbient": (0.021, 0.031, 0.060), "FillColor": (0.72, 0.78, 0.95),
               "FillIntensity": 0.145, "FillElevationTan": 0.466, "SkinScatter": 1.0}

_CHAR_CODE = r"""
float r = max(Base.r, 1e-4);
float gr = Base.g / r;
float br = Base.b / r;
float mx = max(Base.r, max(Base.g, Base.b));
float skin = smoothstep(0.30, 0.42, gr) * (1.0 - smoothstep(0.80, 0.92, gr))
           * smoothstep(0.10, 0.22, br) * (1.0 - smoothstep(0.66, 0.80, br))
           * step(Base.b, Base.g) * smoothstep(0.012, 0.035, mx) * (1.0 - Metal);
Mask = saturate(skin * SkinScatter);
float3 L = normalize(V + float3(0, 0, 1) * FillTan);
float fill = saturate(dot(normalize(N), L));
return Base * Occ * Night * (NightAmb * AmbGain + FillColor * FillIntensity * fill);
"""


def build_character_master(ctx):
    from . import build_materials as B, import_textures, look_masters as LM
    mpc = B.ensure_mpc(ctx)
    dp = import_textures.ensure_defaults(ctx)
    defaults = {k: ue.load(v) for k, v in dp.items()}
    m = ue.create_asset(CHARACTER_MASTER, unreal.Material, unreal.MaterialFactoryNew())
    ue.mel().delete_all_material_expressions(m)
    LM.setup(m, blend="opaque", two_sided=True, shading="MSM_SUBSURFACE_PROFILE")
    g = B.Graph(m)
    uv = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    base_t = g.texture("BaseColorTexture", "color", defaults["T_Default_White"], uv)
    nrm_t = g.texture("NormalTexture", "normal", defaults["T_Default_Normal"], uv)
    mr_t = g.texture("MetallicRoughnessTexture", "data", defaults["T_Default_White_Linear"], uv)
    occ_t = g.texture("OcclusionTexture", "data", defaults["T_Default_White_Linear"], uv)
    base = g.mul(g.vector("BaseColorFactor", (1.0, 1.0, 1.0, 1.0)), base_t, ("RGB",), ("RGB",))
    rough = g.mul(g.scalar("RoughnessFactor", 1.0), g.mask(mr_t, "G", ("RGBA",)))
    metal = g.mul(g.scalar("MetallicFactor", 1.0), g.mask(mr_t, "B", ("RGBA",)))
    occ = g.lerp(g.const(1.0), g.mask(occ_t, "R", ("RGBA",)), g.scalar("OcclusionStrength", 0.0))
    normal = g.lerp(g.const3((0.0, 0.0, 1.0)), nrm_t, g.scalar("NormalScale", 1.0), b_out=("RGB",))
    pn = g.expr("MaterialExpressionPixelNormalWS")
    cv = g.expr("MaterialExpressionCameraVectorWS")
    night = g.collection(mpc, "NightAmount")
    p = NIGHT_ACTOR
    ins = [("Base", base, ""), ("Occ", occ, ""), ("Metal", metal, ""), ("N", pn, ""), ("V", cv, ""), ("Night", night, ""),
           ("NightAmb", g.vector("NightAmbient", p["NightAmbient"] + (1.0,)), "RGB"),
           ("AmbGain", g.scalar("NightAmbientGain", p["AmbientGain"]), ""),
           ("FillColor", g.vector("NightFillColor", p["FillColor"] + (1.0,)), "RGB"),
           ("FillIntensity", g.scalar("NightFillIntensity", p["FillIntensity"]), ""),
           ("FillTan", g.scalar("NightFillElevationTan", p["FillElevationTan"]), ""),
           ("SkinScatter", g.scalar("SkinScatter", p["SkinScatter"]), "")]
    c = LM.custom(g, _CHAR_CODE, ins, outputs=(("Mask", "CMOT_FLOAT1"),), desc="look2 skin mask + night actor terms",
                  preamble="")
    g.out(base, "MP_BASE_COLOR")
    g.out(normal, "MP_NORMAL")
    g.out(rough, "MP_ROUGHNESS")
    g.out(metal, "MP_METALLIC")
    g.out(occ, "MP_AMBIENT_OCCLUSION")
    g.out(c, "MP_EMISSIVE_COLOR")
    g.out(c, "MP_OPACITY", outs=("Mask",))
    B.finish(m, ("MATUSAGE_SKELETAL_MESH", "MATUSAGE_NANITE", "MATUSAGE_MORPH_TARGETS"), ctx)
    return m


def _mi_params(mi):
    lib = ue.mel()
    out = {"tex": {}, "scalar": {}, "vector": {}}
    for n in lib.get_texture_parameter_names(mi) or []:
        out["tex"][str(n)] = lib.get_material_instance_texture_parameter_value(mi, n)
    for n in lib.get_scalar_parameter_names(mi) or []:
        out["scalar"][str(n)] = lib.get_material_instance_scalar_parameter_value(mi, n)
    for n in lib.get_vector_parameter_names(mi) or []:
        out["vector"][str(n)] = lib.get_material_instance_vector_parameter_value(mi, n)
    return out


def apply_characters(ctx, master, rollback=False):
    """Swap each character skeletal mesh's glTF material for an M_WardCharacter instance with the same textures and
    factors. The original material path is kept in look2-characters.json and restored by rollback."""
    lib = ue.mel()
    record_path = paths.STATE / "look2-characters.json"
    import json
    record = json.loads(record_path.read_text()) if record_path.exists() else {}
    done = []
    for sk_path in sorted(str(p) for p in unreal.EditorAssetLibrary.list_assets(paths.CHARACTERS, recursive=True)
                          if "/SK_" in str(p) and "/_import/" not in str(p)):
        sk_path = sk_path.split(".")[0]
        sk = ue.load(sk_path)
        if sk is None or not isinstance(sk, unreal.SkeletalMesh):
            continue
        mats = list(sk.get_editor_property("materials"))
        changed = False
        for i, sm in enumerate(mats):
            cur = sm.get_editor_property("material_interface")
            key = "%s#%d" % (sk_path, i)
            if rollback:
                orig = record.get(key)
                if orig and cur is not None and cur.get_path_name().startswith(CHARACTER_MI_FOLDER):
                    sm.set_editor_property("material_interface", ue.load(orig.split(".")[0]))
                    mats[i] = sm; changed = True
                continue
            if cur is None:
                continue
            if cur.get_path_name().startswith(CHARACTER_MI_FOLDER):
                orig = ue.load(record.get(key, "").split(".")[0]) if record.get(key) else None
                if orig is None:
                    continue
                src = orig
            else:
                src = cur
                record[key] = cur.get_path_name()
            if not isinstance(src, unreal.MaterialInstance):
                continue
            prm = _mi_params(src)
            name = "MI_%s_%d" % (sk_path.rsplit("/", 1)[-1][3:], i)
            mi = ue.create_asset("%s/%s" % (CHARACTER_MI_FOLDER, name), unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
            lib.set_material_instance_parent(mi, master)
            for n, t in prm["tex"].items():
                if t is not None and n in ("BaseColorTexture", "NormalTexture", "MetallicRoughnessTexture", "OcclusionTexture"):
                    lib.set_material_instance_texture_parameter_value(mi, unreal.Name(n), t)
            for n, v in prm["scalar"].items():
                if n in ("RoughnessFactor", "MetallicFactor", "NormalScale", "OcclusionStrength"):
                    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name(n), float(v))
            if "OcclusionTexture" in prm["tex"] and prm["tex"]["OcclusionTexture"] is not None and "OcclusionStrength" not in prm["scalar"]:
                lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0)
            for n, v in prm["vector"].items():
                if n == "BaseColorFactor":
                    lib.set_material_instance_vector_parameter_value(mi, unreal.Name(n), v)
            lib.update_material_instance(mi)
            ue.save(mi)
            sm.set_editor_property("material_interface", mi)
            mats[i] = sm; changed = True
            done.append((sk_path, i, sorted(k for k, t in prm["tex"].items() if t is not None), sorted(prm["scalar"])))
        if changed:
            sk.set_editor_property("materials", mats)
            ue.save(sk)
    record_path.write_text(json.dumps(record, indent=1))
    ctx.info("look2: characters %s: %d slots" % ("restored" if rollback else "on M_WardCharacter", len(done) if not rollback else len(record)))
    ctx.write_json("look2-characters.json", done)
    return done
