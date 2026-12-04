"""Step `place`: build /Game/Ashfall/Maps/L_Ward from scene.json.

Idempotent: every actor created here carries the tag `ashfall.imported`; a re-run destroys only those actors and
places them again, so anything other areas put in L_Ward survives. A manifest of what was placed (and skipped)
goes to import-state/place-manifest.json for `verify`.
"""
import math

import unreal

from . import convert, paths, scene as S, ue, units

CLS_COLLIDER_SET = "/Script/Ashfall.AshfallColliderSet"
CLS_LANDMARK = "/Script/Ashfall.AshfallLandmark"
CLS_NPC = "/Script/Ashfall.AshfallNpc"
CLS_DAY_CYCLE = "/Script/Ashfall.AshfallDayCycle"

TAG_COLLIDER_MESH = "collider.mesh"
TAG_CIRCUIT = {"practical": "circuit.practical", "nightOnly": "circuit.nightOnly"}
TAG_DIRECTIONAL = "light.directional"

FOLDERS = {"meshes": "Ashfall/Meshes", "lights": "Ashfall/Lights", "decals": "Ashfall/Decals",
           "colliders": "Ashfall/Colliders", "cameras": "Ashfall/Cameras", "landmarks": "Ashfall/Landmarks",
           "npcs": "Ashfall/NPCs", "audio": "Ashfall/Audio", "probes": "Ashfall/Reflection", "game": "Ashfall/Game"}


def character_records(ctx):
    """characters.json id -> entry (empty when the manifest is missing)."""
    if not paths.CHARACTERS_JSON.exists():
        ctx.warn("characters.json missing; NPCs get no mesh")
        return {}
    from . import import_characters
    return {ch["id"]: ch for ch in import_characters.load_characters()}


class Placer:
    def __init__(self, ctx, scene, only_slice):
        self.ctx = ctx
        self.scene = scene
        self.only_slice = only_slice
        self.manifest = {"onlySlice": only_slice, "placed": {}, "skipped": {}, "expected": {}}
        self._mi_cache = {}
        self.meshes_idx = S.index(scene, "meshes")
        self._mesh_cache = {}

    # --- bookkeeping ---------------------------------------------------------------------------------------
    def placed(self, kind, n=1):
        self.manifest["placed"][kind] = self.manifest["placed"].get(kind, 0) + n

    def skip(self, kind, why, n=1):
        d = self.manifest["skipped"].setdefault(kind, {})
        d[why] = d.get(why, 0) + n

    def expect(self, kind, n):
        self.manifest["expected"][kind] = n

    def mesh(self, key):
        if key not in self._mesh_cache:
            self._mesh_cache[key] = ue.load(paths.mesh_path(key))
        return self._mesh_cache[key]

    def mi(self, key):
        if key not in self._mi_cache:
            self._mi_cache[key] = ue.load(paths.material_instance_path(key)) if key else None
        return self._mi_cache[key]

    # --- static meshes -------------------------------------------------------------------------------------
    def place_renderers(self):
        renderers = S.static_renderers(self.scene, self.only_slice)
        # World port: renderers whose every material is an effect shader (Burn Zones Heat Haze, a screen-refraction
        # "particle" master) drew opaque white boxes; effects are not ported, so they are skipped and counted.
        mats_idx = S.index(self.scene, "materials")
        effect = [r for r in renderers if r.get("materials") and
                  all((mats_idx.get(m) or {}).get("master") == "particle" for m in r["materials"])]
        if effect:
            self.skip("instances", "effect shader not ported (particle master)", len(effect))
            renderers = [r for r in renderers if r not in effect]
        self.expect("instances", len(renderers))
        carried = sum(1 for r in self.scene["renderers"] if r.get("dynamicParent"))
        if carried:
            self.skip("instances", "dynamicParent (carried by an actor)", carried)
        groups = S.group_renderers(renderers)
        receive_ignored = 0
        sheared = 0
        for root, root_groups in groups.items():
            container = ue.spawn(unreal.Actor, "Ported: %s" % root, tags=("ashfall.container", root),
                                 folder=FOLDERS["meshes"])
            adder = ue.ComponentAdder(container)
            for gi, (key, members) in enumerate(root_groups.items()):
                mesh_key, mat_keys, cast, receive, mirrored, cell = key
                sm = self.mesh(mesh_key)
                if sm is None:
                    self.skip("instances", "mesh not imported", len(members))
                    continue
                comp = adder.add(unreal.InstancedStaticMeshComponent, "ISM_%03d_%s" % (gi, S.group_label(key)))
                comp.set_static_mesh(sm)
                comp.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
                comp.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
                comp.set_collision_profile_name(unreal.Name("NoCollision"))
                ue.try_set(comp, "can_ever_affect_navigation", False, self.ctx)
                self._apply_shadows(comp, cast)
                if not receive:
                    receive_ignored += len(members)
                self._apply_materials(comp, sm, mesh_key, mat_keys, len(members))
                transforms = []
                for r in members:
                    t = convert.unity_matrix_to_ue(r["matrix"])
                    if t["sheared"]:
                        sheared += 1
                    if bool(t["mirrored"]) != bool(r.get("mirrored", t["mirrored"])):
                        self.ctx.warn("renderer %s: mirrored flag disagrees with determinant" % r["path"])
                    transforms.append(ue.make_transform(t["location"], t["rotation"], t["scale"]))
                comp.add_instances(transforms, False, True)
                self.placed("instances", len(members))
                self.placed("ismComponents")
            self.placed("containers")
        if receive_ignored:
            self.skip("receiveShadowsOff", "no Unreal equivalent (ignored)", receive_ignored)
        if sheared:
            self.skip("shear", "sheared matrices approximated by rotation+scale", sheared)

    def _apply_shadows(self, comp, cast):
        comp.set_cast_shadow(cast != "off")
        if cast == "twoSided":
            ue.try_set(comp, "cast_shadow_as_two_sided", True, self.ctx)
        if cast == "shadowsOnly":
            comp.set_hidden_in_game(True)
            comp.set_cast_hidden_shadow(True)

    def _apply_materials(self, comp, sm, mesh_key, mat_keys, n_instances):
        submeshes = int((self.meshes_idx.get(mesh_key) or {}).get("submeshCount") or len(mat_keys))
        if len(mat_keys) > submeshes:
            # Unity draws the last submesh again for each extra slot; Unreal has one slot per section.
            self.skip("materialSlots", "extra Unity slots beyond submeshCount (overdraw not reproduced)",
                      (len(mat_keys) - submeshes) * n_instances)
        for i, mk in enumerate(mat_keys[:submeshes]):
            mi = self.mi(mk)
            if mi is None:
                self.skip("materialSlots", "material instance missing")
                continue
            comp.set_material(ue.static_mesh_slot_index(sm, i, S.SUBMESH_SLOT_FMT), mi)

    # --- colliders -----------------------------------------------------------------------------------------
    def place_colliders(self):
        cols = [c for c in self.scene["colliders"] if not c.get("isTrigger")]
        self.skip("colliders", "trigger (not blocking)", len(self.scene["colliders"]) - len(cols))
        cls = ue.load_project_class(CLS_COLLIDER_SET)
        boxes, capsules, spheres = [], [], []
        mesh_cols = []
        for c in cols:
            t = c["type"]
            if t == "mesh":
                mesh_cols.append(c)
                continue
            if cls is None:
                continue
            if t == "box":
                b = convert.box_collider(c["matrix"], c.get("center") or (0, 0, 0), c.get("size") or (1, 1, 1))
                s = unreal.AshfallBoxCollider()
                s.set_editor_property("transform", ue.make_transform(b["location"], b["rotation"]))
                s.set_editor_property("extent", ue.vec(b["extent"]))
                boxes.append(s)
            elif t == "capsule":
                k = convert.capsule_collider(c["matrix"], c.get("center") or (0, 0, 0), c.get("radius", 0.5),
                                             c.get("height", 2.0), c.get("direction", 1))
                s = unreal.AshfallCapsuleCollider()
                s.set_editor_property("transform", ue.make_transform(k["location"], k["rotation"]))
                s.set_editor_property("radius", k["radius"])
                s.set_editor_property("half_height", k["half_height"])
                capsules.append(s)
            elif t == "sphere":
                k = convert.sphere_collider(c["matrix"], c.get("center") or (0, 0, 0), c.get("radius", 0.5))
                s = unreal.AshfallSphereCollider()
                s.set_editor_property("transform", ue.make_transform(k["location"], k["rotation"]))
                s.set_editor_property("radius", k["radius"])
                spheres.append(s)
        n_prims = len(cols) - len(mesh_cols)
        self.expect("primitiveColliders", n_prims)
        if cls is None:
            self.ctx.error("%s not found (C++ module not built?); %d primitive colliders not placed"
                           % (CLS_COLLIDER_SET, n_prims))
            self.skip("primitiveColliders", "AshfallColliderSet class missing", n_prims)
        else:
            # At the origin, no rotation or scale: the struct transforms are relative to the actor (contract 5).
            a = ue.spawn(cls, "Ported: colliders", tags=("colliders",), folder=FOLDERS["colliders"])
            a.set_editor_property("boxes", boxes)
            a.set_editor_property("capsules", capsules)
            a.set_editor_property("spheres", spheres)
            a.rebuild_colliders()   # AAshfallColliderSet::RebuildColliders (BlueprintCallable)
            self.placed("primitiveColliders", len(boxes) + len(capsules) + len(spheres))
        self.expect("meshColliders", len(mesh_cols))
        complexity_done = set()
        for c in mesh_cols:
            inside = c["inSliceBox"] if "inSliceBox" in c else S.in_slice_box(self.scene, S.collider_position(c))
            if self.only_slice and not inside:
                self.skip("meshColliders", "outside slice box")
                continue
            sm = self.mesh(c["mesh"])
            if sm is None:
                self.skip("meshColliders", "mesh not imported")
                continue
            if c["mesh"] not in complexity_done:
                ue.static_mesh_editor().set_collision_complexity(
                    sm, ue.enum_value("CollisionTraceFlag", "CTF_USE_COMPLEX_AS_SIMPLE"))
                self._full_fallback_for_collision(sm, c["mesh"])
                ue.save(sm)
                complexity_done.add(c["mesh"])
            t = convert.unity_matrix_to_ue(c["matrix"])
            a = ue.spawn(unreal.StaticMeshActor, "COL %s" % c["path"], tags=[TAG_COLLIDER_MESH] + S.actor_tags(c["path"]),
                         folder=FOLDERS["colliders"])
            ue.set_actor_transform(a, t["location"], t["rotation"], t["scale"])
            smc = a.get_editor_property("static_mesh_component")
            smc.set_static_mesh(sm)
            smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
            smc.set_collision_profile_name(unreal.Name("BlockAll"))
            smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
            # BlockAll already blocks ECC_Camera; set it explicitly so a profile edit cannot open camera holes.
            smc.set_collision_response_to_channel(ue.enum_value("CollisionChannel", "ECC_CAMERA"),
                                                  ue.enum_value("CollisionResponseType", "ECR_BLOCK"))
            smc.set_collision_response_to_channel(ue.enum_value("CollisionChannel", "ECC_PAWN"),
                                                  ue.enum_value("CollisionResponseType", "ECR_BLOCK"))
            smc.set_cast_shadow(False)
            a.set_actor_hidden_in_game(True)
            self.placed("meshColliders")

    def _full_fallback_for_collision(self, sm, key):
        """World port (2 Dec 2026): complex-as-simple collision of a Nanite mesh is built from its fallback mesh, which
        the Nanite builder reduces by default. The Berms ground tiles (Nanite as large opaque surfaces) then collided up
        to 1.3 m off their visible surface on slopes. A mesh used as a collider keeps a full fallback (100 % triangles),
        so collision equals the Unity collider mesh."""
        ns = sm.get_editor_property("nanite_settings")
        if not bool(ns.get_editor_property("enabled")):
            return
        target = ue.enum_value("NaniteFallbackTarget", "PERCENT_TRIANGLES")
        if ns.get_editor_property("fallback_target") == target and \
                float(ns.get_editor_property("fallback_percent_triangles")) >= 1.0:
            return
        ns.set_editor_property("fallback_target", target)
        ns.set_editor_property("fallback_percent_triangles", 1.0)
        sm.set_editor_property("nanite_settings", ns)
        self.placed("fullFallbackColliderMeshes")

    # --- lights --------------------------------------------------------------------------------------------
    def place_lights(self):
        classes = {"point": (unreal.PointLight, unreal.PointLightComponent),
                   "spot": (unreal.SpotLight, unreal.SpotLightComponent),
                   "directional": (unreal.DirectionalLight, unreal.DirectionalLightComponent)}
        self.expect("lights", len(self.scene["lights"]))
        for l in self.scene["lights"]:
            kind = l["type"]
            if kind == "directional" and not units.PLACE_DIRECTIONAL_LIGHTS:
                self.skip("lights", "directional disabled in units")
                continue
            actor_cls, comp_cls = classes[kind]
            tags = S.actor_tags(l["path"])
            if l.get("circuit") in TAG_CIRCUIT:
                tags.append(TAG_CIRCUIT[l["circuit"]])
            if kind == "directional":
                tags.append(TAG_DIRECTIONAL)
            a = ue.spawn(actor_cls, "LIGHT %s" % l["path"], tags=tags, folder=FOLDERS["lights"])
            q = convert.unity_rotation_to_ue_facing(l["rotation"], "light")
            ue.set_actor_transform(a, convert.unity_point_to_ue(l["position"]), q)
            comp = ue.component(a, comp_cls)
            comp.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
            comp.set_light_color(unreal.LinearColor(*(list(l["color"])[:3] + [1.0])), True)
            if kind == "directional":
                comp.set_intensity(l["intensity"] * units.DIRECTIONAL_LUX_PER_UNITY)
            else:
                units_name = units.POINT_INTENSITY_UNITS if kind == "point" else units.SPOT_INTENSITY_UNITS
                comp.set_intensity_units(ue.enum_value("LightUnits", units_name.upper()))
                factor = units.POINT_CANDELA_PER_UNITY if kind == "point" else units.SPOT_CANDELA_PER_UNITY
                comp.set_intensity(l["intensity"] * factor)
                comp.set_attenuation_radius(float(l.get("range") or 10.0) * units.LIGHT_RANGE_TO_ATTENUATION_CM)
            if kind == "spot":
                inner, outer = convert.spot_cone_half_angles(l.get("spotAngle", 30.0), l.get("innerSpotAngle", 0.0))
                comp.set_outer_cone_angle(outer)
                comp.set_inner_cone_angle(inner)
            comp.set_cast_shadows(l.get("shadows", "none") != "none" and
                                  (units.SHADOW_CASTING_LOCAL_LIGHTS or kind == "directional"))
            # Circuit lamps stay enabled: the C++ light circuit owns them and records this intensity at BeginPlay.
            if not l.get("enabled", True) and not l.get("circuit"):
                comp.set_visibility(False)
            if l.get("cookie"):
                self.skip("lightCookies", "cookie not ported (light function needed)")
            self.placed("lights")

    # --- decals --------------------------------------------------------------------------------------------
    def place_decals(self):
        self.expect("decals", len(self.scene["decals"]))
        for d in self.scene["decals"]:
            mi = self.mi(d["material"])
            if mi is None:
                self.skip("decals", "material instance missing")
                continue
            loc, q, half = convert.decal_placement(d["position"], d["rotation"], d["size"],
                                                   d.get("pivot") or (0, 0, 0))
            a = ue.spawn(unreal.DecalActor, "DECAL %s" % d["path"], tags=S.actor_tags(d["path"]), folder=FOLDERS["decals"])
            ue.set_actor_transform(a, loc, q)
            comp = ue.component(a, unreal.DecalComponent)
            comp.set_decal_material(mi)
            comp.set_editor_property("decal_size", ue.vec(half))
            comp.set_fade_screen_size(units.DECAL_FADE_SCREEN_SIZE)
            self.placed("decals")

    # --- cameras, landmarks, player start, npcs ------------------------------------------------------------
    def place_cameras(self):
        self.expect("cameras", len(self.scene["cameras"]))
        for c in self.scene["cameras"]:
            a = ue.spawn(unreal.CameraActor, c["name"], tags=(c["name"],), folder=FOLDERS["cameras"])
            a.set_actor_label(c["name"])
            q = convert.unity_rotation_to_ue_facing(c["rotation"], "camera")
            ue.set_actor_transform(a, convert.unity_point_to_ue(c["position"]), q)
            cam = ue.component(a, unreal.CameraComponent)
            cam.set_field_of_view(convert.vertical_to_horizontal_fov(c["fovVertical"]))
            ue.try_set(cam, "aspect_ratio", units.CAMERA_ASPECT, self.ctx)
            ue.try_set(cam, "constrain_aspect_ratio", False, self.ctx)
            self.placed("cameras")

    def place_landmarks(self):
        cls = ue.load_project_class(CLS_LANDMARK)
        self.expect("landmarks", len(self.scene["landmarks"]))
        if cls is None:
            self.ctx.error("%s not found; landmarks not placed" % CLS_LANDMARK)
            self.skip("landmarks", "AshfallLandmark class missing", len(self.scene["landmarks"]))
            return
        for lm in self.scene["landmarks"]:
            a = ue.spawn(cls, "LANDMARK %s" % lm["id"], tags=("landmark." + lm["id"], lm["id"]),
                         folder=FOLDERS["landmarks"])
            a.set_editor_property("landmark_id", unreal.Name(lm["id"]))
            ue.set_actor_transform(a, convert.unity_point_to_ue(lm["position"]),
                                   convert.unity_rotation_to_ue_facing(lm["rotation"], "camera"))
            self.placed("landmarks")

    def place_player_start(self):
        sp = self.scene.get("playerSpawn")
        self.expect("playerStart", 1 if sp else 0)
        if not sp:
            return
        # Capsule centre: playerSpawn raised by the capsule half height (contract 5); the game mode adds no lift.
        loc = convert.player_start_location(sp["position"])
        a = ue.spawn(unreal.PlayerStart, "PlayerStart (west_gate)", tags=S.actor_tags(sp.get("path") or "playerSpawn"),
                     folder=FOLDERS["game"])
        ue.set_actor_transform(a, loc, convert.unity_rotation_to_ue_facing(sp["rotation"], "camera"))
        self.placed("playerStart")

    def place_npcs(self):
        cls = ue.load_project_class(CLS_NPC)
        self.expect("npcs", len(self.scene["npcs"]))
        if cls is None:
            self.ctx.error("%s not found; NPCs not placed" % CLS_NPC)
            self.skip("npcs", "AshfallNpc class missing", len(self.scene["npcs"]))
            return
        chars = character_records(self.ctx)
        for n in self.scene["npcs"]:
            a = ue.spawn(cls, "NPC %s" % n["id"], tags=["npc." + n["id"]] + S.actor_tags(n.get("path") or n["id"]),
                         folder=FOLDERS["npcs"])
            a.set_editor_property("npc_id", unreal.Name(n["id"]))
            ue.set_actor_transform(a, convert.unity_point_to_ue(n["position"]),
                                   convert.unity_rotation_to_ue_facing(n["rotation"], "camera"))
            char_id = S.npc_character_id(n["id"], chars)
            if char_id is None:
                self.skip("npcMeshes", "no characters.json entry")
                self.placed("npcs")
                continue
            # AAshfallNpc derives A_<CharacterId>_idle / _talk from CharacterId (AshfallNpc.cpp DefaultAnimation).
            a.set_editor_property("character_id", unreal.Name(char_id))
            # The actor faces Unity forward on +X (facing offset), and the mesh yaw below turns the model's +Y front
            # onto +X, so the model front is the actor's +X: VisualForwardYaw 0 (its default 90 assumes no mesh yaw).
            a.set_editor_property("visual_forward_yaw", 0.0)
            sk = ue.load(paths.character_mesh_path(char_id))
            comp = a.get_editor_property("mesh")
            if sk is None:
                self.skip("npcMeshes", "SK_%s missing" % char_id)
            else:
                try:
                    ue.call(comp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), sk)
                except AttributeError:
                    comp.set_editor_property("skeletal_mesh_asset", sk)
                place = S.character_placement(chars[char_id])
                comp.set_relative_scale3d(unreal.Vector(place["scale"], place["scale"], place["scale"]))
                comp.set_relative_location(unreal.Vector(0.0, 0.0, place["lift_cm"]), False, False)
                comp.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=place["yaw"]), False, False)
            self.placed("npcs")

    # --- probes, audio, day cycle --------------------------------------------------------------------------
    def place_probes(self):
        self.expect("reflectionProbes", len(self.scene["reflectionProbes"]))
        for p in self.scene["reflectionProbes"]:
            a = ue.spawn(unreal.SphereReflectionCapture, "PROBE %s" % p["path"], tags=S.actor_tags(p["path"]),
                         folder=FOLDERS["probes"])
            ue.set_actor_transform(a, convert.unity_point_to_ue(p["position"]), convert.IDENTITY_QUAT)
            comp = ue.component(a, unreal.SphereReflectionCaptureComponent)
            half = 0.5 * max(abs(float(s)) for s in p["size"]) * units.METRES_TO_CM
            comp.set_editor_property("influence_radius", half * units.REFLECTION_RADIUS_FROM_HALF_SIZE)
            ue.try_set(comp, "brightness", float(p.get("intensity", 1.0)) * units.REFLECTION_BRIGHTNESS_PER_UNITY,
                       self.ctx)
            self.placed("reflectionProbes")

    def place_audio(self):
        self.expect("audioSources", len(self.scene["audioSources"]))
        for s in self.scene["audioSources"]:
            if not s.get("clip"):
                self.skip("audioSources", "no clip")
                continue
            try:
                wave_path = paths.audio_asset_path(s["clip"])
            except ValueError:
                self.skip("audioSources", "clip outside Assets/AthenHill/Audio")
                continue
            wave = ue.load(wave_path)
            if wave is None:
                self.skip("audioSources", "SoundWave not imported")
                continue
            if s.get("loop") and not wave.get_editor_property("looping"):
                wave.set_editor_property("looping", True)
                ue.save(wave)
            a = ue.spawn(unreal.AmbientSound, "AUDIO %s" % s["path"],
                         tags=["audio.%s" % (s.get("mixerGroup") or "none")] + S.actor_tags(s["path"]),
                         folder=FOLDERS["audio"])
            ue.set_actor_transform(a, convert.unity_point_to_ue(s["position"]), convert.IDENTITY_QUAT)
            comp = ue.component(a, unreal.AudioComponent)
            comp.set_sound(wave)
            comp.set_editor_property("volume_multiplier", float(s.get("volume", 1.0)) * units.AUDIO_VOLUME_PER_UNITY)
            comp.set_editor_property("auto_activate", bool(s.get("playOnAwake", True)))
            comp.set_editor_property("override_attenuation", True)
            att = comp.get_editor_property("attenuation_overrides")
            spatial = float(s.get("spatialBlend", 1.0)) >= 0.5
            mn = float(s.get("minDistance", 1.0)) * units.AUDIO_DISTANCE_TO_CM
            mx = float(s.get("maxDistance", 30.0)) * units.AUDIO_DISTANCE_TO_CM
            ue.try_set(att, "attenuate", spatial, self.ctx)
            ue.try_set(att, "spatialize", spatial, self.ctx)
            ue.try_set(att, "attenuation_shape_extents", unreal.Vector(mn, 0.0, 0.0), self.ctx)
            ue.try_set(att, "falloff_distance", max(mx - mn, 1.0), self.ctx)
            comp.set_editor_property("attenuation_overrides", att)
            self.placed("audioSources")

    def place_day_cycle(self):
        cls = ue.load_project_class(CLS_DAY_CYCLE)
        self.expect("dayCycle", 1)
        if cls is None:
            self.ctx.error("%s not found; day cycle not placed" % CLS_DAY_CYCLE)
            self.skip("dayCycle", "AshfallDayCycle class missing")
            return
        # At most one day cycle and no other sun, sky atmosphere, sky light or fog (contract 5). Imported actors were
        # removed already, so anything found here was placed by someone else: reported, never deleted.
        others = [a for a in ue.all_actors() if isinstance(a, cls)]
        rivals = [a.get_actor_label() for a in ue.all_actors()
                  if isinstance(a, (unreal.DirectionalLight, unreal.SkyAtmosphere, unreal.SkyLight,
                                    unreal.ExponentialHeightFog, unreal.VolumetricCloud))]
        if rivals:
            self.ctx.error("L_Ward holds lighting actors the day cycle duplicates: %s" % rivals)
        if others:
            self.ctx.warn("L_Ward already has a non-imported AAshfallDayCycle (%s); not adding another"
                          % others[0].get_actor_label())
            self.skip("dayCycle", "one already in the level")
            return
        ue.spawn(cls, "Ashfall day cycle", tags=("dayCycle",), folder=FOLDERS["game"])
        self.placed("dayCycle")


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    ue.open_or_create_level(paths.MAP_WARD)
    removed = ue.remove_imported_actors()
    ctx.info("L_Ward open; removed %d previously imported actors" % removed)
    p = Placer(ctx, scene, opts.only_slice)
    for step in (p.place_renderers, p.place_colliders, p.place_lights, p.place_decals, p.place_cameras,
                 p.place_landmarks, p.place_player_start, p.place_npcs, p.place_probes, p.place_audio,
                 p.place_day_cycle):
        try:
            step()
            ctx.info("%s done: %s" % (step.__name__, p.manifest["placed"]))
        except Exception as e:
            ctx.error("%s failed" % step.__name__, e)
    try:
        from . import look_apply
        look_apply.apply_all(ctx, scene)   # look pass: day-cycle tuning, post process, decal variants and colours
    except Exception as e:
        ctx.error("look tuning failed", e)
    ue.save_level()
    paths.IMPORT_STATE.mkdir(parents=True, exist_ok=True)
    ctx.write_json("place-manifest.json", p.manifest)
    import json
    (paths.IMPORT_STATE / "place-manifest.json").write_text(json.dumps(p.manifest, indent=2, sort_keys=True))
    return p.manifest
