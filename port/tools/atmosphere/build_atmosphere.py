"""Exports the atmosphere and audio data of the Unity scene to port/data (read-only on the Unity side).

    python3 port/tools/atmosphere/build_atmosphere.py [--check]

Writes (all Unity space and units, contract section 4 naming: C# field names):
  port/data/atmosphere_audio.json      CityAudio mix + playlist, every scene AudioSource with its rolloff and the
                                       scripts that drive it, WeatherAudio
  port/data/atmosphere_footsteps.json  FootstepAudio sets, collider rules, Berms and Berms-variety surface maps
  port/data/atmosphere_weather.json    WeatherDirector schedule, wind, look, blowing sand, radio lines
  port/data/atmosphere_effects.json    AmbientLife groups, drifting plaza dust, windborne dust, blowing sand emitters

Source of truth: unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity (parsed as YAML, never written).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unity_yaml as U  # noqa: E402

DATA = U.REPO / "port" / "data"
SURFACES = ["Stone", "Sand", "Gravel", "Concrete", "Metal", "Wood"]
WEATHER_KINDS = ["Calm", "Breezy", "Gusting", "FrontBuildUp", "FrontPeak", "FrontClearing"]
MIXER_GROUPS = {}  # fileID -> group name, filled from City.mixer
ROLLOFF = {0: "Logarithmic", 1: "Linear", 2: "Custom"}


def _mixer_groups():
    mixer = U.UNITY_ASSETS / "Assets" / "AthenHill" / "Audio" / "City.mixer"
    text = mixer.read_text()
    for m in re.finditer(r"--- !u!243 &(-?\d+)\n(.*?)(?=^--- |\Z)", text, re.S | re.M):
        nm = re.search(r"m_Name: (.*)", m.group(2))
        if nm:
            MIXER_GROUPS[m.group(1)] = nm.group(1).strip()


class Exporter:
    def __init__(self):
        self.idx = U.SceneIndex()
        self.guids = U.guid_map()
        _mixer_groups()
        self.notes = []

    # -------------------------------------------------------------- helpers
    def asset(self, ref):
        if not isinstance(ref, dict):
            return None
        g = ref.get("guid")
        return self.guids.get(g) if g else None

    def go_of(self, comp):
        return str((comp.get("m_GameObject") or {}).get("fileID", 0))

    def placement(self, go):
        m = self.idx.world_matrix(go)
        return {
            "path": self.idx.path_of_gameobject(go),
            "position": [round(v, 5) for v in U.position(m)],
            "forward": [round(v, 5) for v in U.axis(m, 2)],
            "up": [round(v, 5) for v in U.axis(m, 1)],
            "lossyScale": [round(v, 5) for v in U.lossy_scale(m)],
            "activeInHierarchy": self.idx.active_in_hierarchy(go),
            "approximate": self._under_prefab_instance(go),
        }

    def _under_prefab_instance(self, go):
        tr = self.idx.transform_of(go)
        while tr:
            if self.idx.raw.get(tr, (0, False, ""))[1]:
                return True
            tr = self.idx.parent_transform(tr)
        return False

    @staticmethod
    def curve_keys(c):
        return [[round(k["time"], 5), round(k["value"], 5)] for k in ((c or {}).get("m_Curve") or [])]

    def minmax(self, c):
        """Unity MinMaxCurve -> {mode, min, max, curve?} (mode: constant, curve, curves, random)."""
        if not isinstance(c, dict):
            return None
        state = c.get("minMaxState", 0)
        mode = {0: "constant", 1: "curve", 2: "curves", 3: "random"}.get(state, "constant")
        out = {"mode": mode, "max": c.get("scalar", 0), "min": c.get("minScalar", c.get("scalar", 0))}
        if mode == "constant":
            out["min"] = out["max"]
        if state in (1, 2):
            out["curve"] = self.curve_keys(c.get("maxCurve"))
            if state == 2:
                out["minCurve"] = self.curve_keys(c.get("minCurve"))
        return out

    @staticmethod
    def gradient(g):
        if not isinstance(g, dict):
            return None
        nc, na = g.get("m_NumColorKeys", 2), g.get("m_NumAlphaKeys", 2)
        colors = [[round(g.get("ctime%d" % i, 0) / 65535.0, 4)] + [round(g["key%d" % i][ch], 4) for ch in "rgb"]
                  for i in range(nc)]
        alphas = [[round(g.get("atime%d" % i, 0) / 65535.0, 4), round(g["key%d" % i]["a"], 4)] for i in range(na)]
        return {"colorKeys": colors, "alphaKeys": alphas, "mode": g.get("m_Mode", 0)}

    def material(self, ref):
        path = self.asset(ref)
        if not path:
            return None
        f = U.UNITY_ASSETS / path
        out = {"path": path}
        try:
            text = f.read_text()
            parts = U._HEADER.split(text)
            body = next(parts[i + 3] for i in range(1, len(parts) - 3, 4) if parts[i] == "21")
            d = U.yaml.load(body, Loader=U._Loader)["Material"]
        except Exception as e:  # pragma: no cover
            out["error"] = str(e)
            return out
        shader = self.asset(d.get("m_Shader"))
        out["shader"] = shader or ("builtin:%s" % (d.get("m_Shader") or {}).get("fileID"))
        props = d.get("m_SavedProperties", {})
        tex = {}
        for e in props.get("m_TexEnvs", []):
            for k, v in e.items():
                p = self.asset(v.get("m_Texture"))
                if p:
                    tex[k] = p
        cols = {}
        for e in props.get("m_Colors", []):
            for k, v in e.items():
                cols[k] = [v["r"], v["g"], v["b"], v["a"]]
        floats = {}
        for e in props.get("m_Floats", []):
            for k, v in e.items():
                floats[k] = v
        out["texture"] = tex.get("_BaseMap") or tex.get("_MainTex")
        out["baseColor"] = cols.get("_BaseColor") or cols.get("_Color") or [1, 1, 1, 1]
        out["emissionColor"] = cols.get("_EmissionColor")
        # URP particles: _Surface 1 = transparent; _Blend 0 alpha, 1 premultiply, 2 additive, 3 multiply
        out["surface"] = floats.get("_Surface")
        out["blend"] = {0: "alpha", 1: "premultiply", 2: "additive", 3: "multiply"}.get(int(floats.get("_Blend", 0)), "alpha")
        out["softParticles"] = floats.get("_SoftParticlesEnabled")
        out["keywords"] = d.get("m_ValidKeywords") or d.get("m_ShaderKeywords")
        return out

    # -------------------------------------------------------------- particle systems
    def particle_system(self, ps_id):
        d = self.idx.doc(ps_id)
        if not isinstance(d, dict):
            return {"error": "missing particle system %s" % ps_id}
        go = self.go_of(d)
        init, sh, em = d["InitialModule"], d["ShapeModule"], d["EmissionModule"]
        rend_id = self.idx.component_of(go, 199)
        rend = self.idx.doc(rend_id) if rend_id else {}
        out = {"name": self.idx.name_of(go), **self.placement(go)}
        out.update({
            "duration": d.get("lengthInSec"), "looping": bool(d.get("looping")), "prewarm": bool(d.get("prewarm")),
            "playOnAwake": bool(d.get("playOnAwake")), "simulationSpeed": d.get("simulationSpeed", 1),
            "worldSpace": d.get("moveWithTransform") == 1,  # ParticleSystemSimulationSpace: 0 local, 1 world
            "startLifetime": self.minmax(init.get("startLifetime")), "startSpeed": self.minmax(init.get("startSpeed")),
            "startSize": self.minmax(init.get("startSize")), "startRotation": self.minmax(init.get("startRotation")),
            "gravityModifier": self.minmax(init.get("gravityModifier")), "maxParticles": init.get("maxNumParticles"),
            "startColor": {"mode": (init.get("startColor") or {}).get("minMaxState", 0),
                           "max": [init["startColor"]["maxColor"][c] for c in "rgba"],
                           "min": [init["startColor"]["minColor"][c] for c in "rgba"]},
            "emission": {"rateOverTime": self.minmax(em.get("rateOverTime")),
                         "rateOverDistance": self.minmax(em.get("rateOverDistance")),
                         "bursts": em.get("m_BurstCount", 0), "enabled": bool(em.get("enabled", 1))},
            "shape": {"enabled": bool(sh.get("enabled")), "type": sh.get("type"), "angle": sh.get("angle"),
                      "radius": (sh.get("radius") or {}).get("value"), "radiusThickness": sh.get("radiusThickness"),
                      "position": [sh["m_Position"][c] for c in "xyz"], "rotation": [sh["m_Rotation"][c] for c in "xyz"],
                      "scale": [sh["m_Scale"][c] for c in "xyz"]},
        })
        v = d.get("VelocityModule", {})
        if v.get("enabled"):
            out["velocity"] = {"x": self.minmax(v.get("x")), "y": self.minmax(v.get("y")), "z": self.minmax(v.get("z")),
                               "worldSpace": bool(v.get("inWorldSpace")),
                               "speedModifier": self.minmax(v.get("speedModifier")),
                               "orbitalY": self.minmax(v.get("orbitalY")), "radial": self.minmax(v.get("radial"))}
        c = d.get("ColorModule", {})
        if c.get("enabled"):
            out["colorOverLifetime"] = self.gradient((c.get("gradient") or {}).get("maxGradient"))
        s = d.get("SizeModule", {})
        if s.get("enabled"):
            out["sizeOverLifetime"] = self.minmax(s.get("curve"))
        r = d.get("RotationModule", {})
        if r.get("enabled"):
            out["rotationOverLifetime"] = self.minmax(r.get("curve"))
        n = d.get("NoiseModule", {})
        if n.get("enabled"):
            out["noise"] = {"strength": self.minmax(n.get("strength")), "frequency": n.get("frequency"),
                            "scrollSpeed": self.minmax(n.get("scrollSpeed")), "damping": bool(n.get("damping"))}
        f = d.get("ForceModule", {})
        if f.get("enabled"):
            out["force"] = {"x": self.minmax(f.get("x")), "y": self.minmax(f.get("y")), "z": self.minmax(f.get("z")),
                            "worldSpace": bool(f.get("inWorldSpace"))}
        uv = d.get("UVModule", {})
        if uv.get("enabled"):
            out["textureSheet"] = {"tilesX": uv.get("tilesX"), "tilesY": uv.get("tilesY"),
                                   "frameOverTime": self.minmax(uv.get("frameOverTime"))}
        mats = rend.get("m_Materials") or []
        out["renderer"] = {
            "enabled": bool(rend.get("m_Enabled", 1)),
            "renderMode": {0: "billboard", 1: "stretched", 2: "horizontal", 3: "vertical", 4: "mesh"}.get(rend.get("m_RenderMode", 0), "billboard"),
            "lengthScale": rend.get("m_LengthScale"), "velocityScale": rend.get("m_VelocityScale"),
            "maxParticleSize": rend.get("m_MaxParticleSize"), "minParticleSize": rend.get("m_MinParticleSize"),
            "material": self.material(mats[0]) if mats else None,
        }
        return out

    # -------------------------------------------------------------- sections
    def component(self, script):
        comps = self.idx.components_with_script(U.script_guid(script))
        return comps

    def city_audio(self):
        (fid, c), = self.component("CityAudio")
        src_ids = {k: str(c[k]["fileID"]) for k in ("ambience", "steps", "confirmation", "latticeHum", "ringHum", "music", "market", "travel")}
        music_src = self.idx.doc(src_ids["music"])
        return {
            "playlist": [self.asset(r) for r in c.get("musicPlaylist", [])],
            "musicSourceVolume": music_src.get("m_Volume"),
            "musicSource": self.idx.path_of_gameobject(self.go_of(music_src)),
            "sources": {k: self.idx.path_of_gameobject(self.go_of(self.idx.doc(v))) for k, v in src_ids.items()},
            "footstepClips": [self.asset(r) for r in c.get("footstepClips", [])],
            "tradeConfirm": self.asset(c.get("tradeConfirm")), "unavailable": self.asset(c.get("unavailable")),
            "latticeOpen": self.asset(c.get("latticeOpen")), "latticeLink": self.asset(c.get("latticeLink")),
            **{k: c.get(k) for k in ("walkStepDistance", "runStepDistance", "musicFadeSeconds", "duckAttackSeconds",
                                       "duckReleaseSeconds", "dialogueMusicLevel", "travelMusicLevel")},
            "ambienceSettingSources": ["ambience", "market", "latticeHum", "ringHum"],
            "effectsSettingSources": ["steps", "confirmation", "travel", "interface"],
        }

    def audio_sources(self):
        """Every AudioSource in the scene with its rolloff, plus which components reference it (the script that
        plays its one-shots when it has no clip)."""
        refs = {}
        for fid, (ty, _, body) in self.idx.raw.items():
            if ty != 114:
                continue
            for m in re.finditer(r"\{fileID: (\d+)\}", body):
                refs.setdefault(m.group(1), set()).add(fid)
        out = []
        for aid in self.idx.ids_of_type(82):
            a = self.idx.doc(aid)
            if not isinstance(a, dict) or "m_GameObject" not in a:
                continue
            go = self.go_of(a)
            clip = self.asset(a.get("m_Resource")) or self.asset(a.get("m_audioClip"))
            group = MIXER_GROUPS.get(str((a.get("OutputAudioMixerGroup") or {}).get("fileID", "")))
            users = []
            for cid in sorted(refs.get(aid, ())):
                cd = self.idx.doc(cid)
                if not isinstance(cd, dict):
                    continue
                script = self.asset(cd.get("m_Script"))
                fields = [k for k, v in cd.items() if isinstance(v, dict) and str(v.get("fileID")) == aid]
                clips = sorted({self.guids.get(g) for g in re.findall(r"guid: ([0-9a-f]{32}), type: 3", self.idx.raw[cid][2])
                                if (self.guids.get(g) or "").lower().endswith((".wav", ".mp3", ".ogg"))})
                users.append({"script": Path(script).stem if script else None, "on": self.idx.path_of_gameobject(self.go_of(cd)),
                              "fields": fields, "clips": [c for c in clips if c][:40], "clipCount": len(clips)})
            rec = {
                **self.placement(go),
                "clip": clip, "volume": a.get("m_Volume"), "pitch": a.get("m_Pitch"), "loop": bool(a.get("Loop")),
                "playOnAwake": bool(a.get("m_PlayOnAwake")), "enabled": bool(a.get("m_Enabled", 1)),
                "mixerGroup": group, "priority": a.get("Priority"), "dopplerLevel": a.get("DopplerLevel"),
                "minDistance": a.get("MinDistance"), "maxDistance": a.get("MaxDistance"),
                "rolloffMode": ROLLOFF.get(a.get("rolloffMode", 0), "Logarithmic"),
                "rolloffCurve": self.curve_keys(a.get("rolloffCustomCurve")),
                "spatialBlendCurve": self.curve_keys(a.get("panLevelCustomCurve")),
                "spreadCurve": self.curve_keys(a.get("spreadCustomCurve")),
                "usedBy": users,
            }
            rec["spatialBlend"] = rec["spatialBlendCurve"][0][1] if len(rec["spatialBlendCurve"]) == 1 else None
            out.append(rec)
        out.sort(key=lambda r: r["path"])
        return out

    def weather_audio(self):
        (fid, c), = self.component("Weather/WeatherAudio")
        bed = self.idx.doc(str(c["windBed"]["fileID"]))
        front = self.idx.doc(str(c["frontLayer"]["fileID"]))
        return {
            "windBedClip": self.asset(bed.get("m_Resource")) or self.asset(bed.get("m_audioClip")),
            "frontClip": self.asset(front.get("m_Resource")) or self.asset(front.get("m_audioClip")),
            "mixerGroup": MIXER_GROUPS.get(str((bed.get("OutputAudioMixerGroup") or {}).get("fileID", ""))),
            **{k: c.get(k) for k in ("windBedVolume", "frontVolume", "silentStrength", "fullStrength", "smoothing", "menuDuckLevel")},
            "bedPitch": [c["bedPitch"]["x"], c["bedPitch"]["y"]],
        }

    def footsteps(self):
        (fid, c), = self.component("FootstepAudio")
        src = self.idx.doc(str(c["source"]["fileID"]))
        sets = []
        for s in c.get("sets", []):
            sets.append({"surface": SURFACES[s["surface"]], "volume": s.get("volume", 1),
                         "walk": [self.asset(r) for r in s.get("walk") or []],
                         "run": [self.asset(r) for r in s.get("run") or []],
                         "land": [self.asset(r) for r in s.get("land") or []]})
        rect = lambda r: [r["x"], r["y"], r["z"], r["w"]]
        out = {
            "sets": sets,
            "colliderRules": [{"nameContains": r["nameContains"], "surface": SURFACES[r["surface"]]} for r in c.get("colliderRules", [])],
            "defaultSurface": SURFACES[c.get("defaultSurface", 0)],
            "bermsGroundName": c.get("bermsGroundName"), "bermsRect": rect(c["bermsRect"]),
            "bermsWidth": c.get("bermsWidth"), "bermsHeight": c.get("bermsHeight"), "bermsSurfaces": c.get("bermsSurfaces", ""),
            "varietyColliders": c.get("varietyColliders", []), "varietyRect": rect(c["varietyRect"]),
            "varietyWidth": c.get("varietyWidth"), "varietyHeight": c.get("varietyHeight"), "varietySurfaces": c.get("varietySurfaces", ""),
            "source": {"volume": src.get("m_Volume"), "spatialBlend": 0, "mixerGroup": MIXER_GROUPS.get(str((src.get("OutputAudioMixerGroup") or {}).get("fileID", "")))},
            **{k: c.get(k) for k in ("contactHeight", "liftHeight", "minInterval", "moveThreshold", "walkStepDistance",
                                       "runStepDistance", "volume", "runVolume", "landVolume", "pitchJitter", "volumeJitterDb",
                                       "firstPersonScale", "aimingScale", "landingAirTime")},
            "leftFootBone": "LeftFoot", "rightFootBone": "RightFoot",
        }
        out["primitiveSurfaces"] = self.primitive_surfaces(out)
        # The maps are hex strings of one byte per cell (FootSurface index), row-major from (x0, z0).
        for k, w, h in (("bermsSurfaces", "bermsWidth", "bermsHeight"), ("varietySurfaces", "varietyWidth", "varietyHeight")):
            n = len(out[k]) // 2
            if n != out[w] * out[h]:
                self.notes.append("%s: %d cells, expected %d" % (k, n, out[w] * out[h]))
        return out

    @staticmethod
    def surface_for_path(path, f):
        """FootstepAudio.SurfaceAt over a scene path (leaf to root): 'berms', 'variety', a surface name or None."""
        names = [n.split("#")[0] for n in path.split("/")]
        for i in range(len(names) - 1, -1, -1):
            n = names[i].lower()
            if f["bermsGroundName"] and f["bermsGroundName"] in n:
                return "berms"
            if i > 0 and (names[i - 1].lower() + "/" + n) in f["varietyColliders"]:
                return "variety"
            for r in f["colliderRules"]:
                if r["nameContains"] and r["nameContains"] in n:
                    return r["surface"]
        return None

    def primitive_surfaces(self, f):
        """Oriented boxes of the primitive colliders whose path gives a surface (Unreal merges every primitive collider
        into one AAshfallColliderSet, so their names are gone at run time). Unity space: local = Inv * world."""
        scene_json = U.REPO / "port" / "export" / "scene.json"
        if not scene_json.exists():
            self.notes.append("scene.json missing: no primitive collider surfaces")
            return []
        out = []
        for c in json.loads(scene_json.read_text()).get("colliders", []):
            if c.get("isTrigger") or c.get("type") not in ("box", "capsule", "sphere"):
                continue
            s = self.surface_for_path(c["path"], f)
            if not s:
                continue
            m = [c["matrix"][i * 4:(i + 1) * 4] for i in range(4)]
            if c["type"] == "box":
                size = c.get("size") or [1, 1, 1]
            elif c["type"] == "sphere":
                size = [2 * c.get("radius", .5)] * 3
            else:
                r, h, d = c.get("radius", .5), c.get("height", 2), c.get("direction", 1)
                size = [2 * r] * 3
                size[d] = max(h, 2 * r)
            inv = _affine_inverse(m)
            scale = [max(1e-6, sum(m[i][j] ** 2 for i in range(3)) ** .5) for j in range(3)]
            out.append({"surface": s, "path": c["path"], "inv": [round(v, 6) for row in inv for v in row],
                        "center": c.get("center") or [0, 0, 0], "half": [v / 2 for v in size],
                        "axisScale": [round(v, 6) for v in scale]})
        return out

    def weather(self):
        (fid, c), = self.component("Weather/WeatherDirector")
        sched = c["schedule"]
        states = [{"kind": WEATHER_KINDS[s["kind"]], **{k: s[k] for k in ("minSeconds", "maxSeconds", "weight", "easeSeconds")},
                   "mix": s["mix"]} for s in sched["states"]]
        col = lambda v: [v["r"], v["g"], v["b"], v["a"]]
        look = c["look"]
        sand = self.particle_system(str(c["blowingSand"]["fileID"])) if c.get("blowingSand", {}).get("fileID") else None
        return {
            "schedule": {"seed": sched["seed"], "startGraceSeconds": sched["startGraceSeconds"],
                         "firstFrontEarliestSeconds": sched["firstFrontEarliestSeconds"],
                         "minSecondsBetweenFronts": sched["minSecondsBetweenFronts"], "states": states},
            "holdFrontsBeforePrimer": bool(c.get("holdFrontsBeforePrimer")),
            "windDirection": [c["windDirection"][k] for k in "xyz"],
            **{k: c.get(k) for k in ("baseWindSpeed", "gustFrequency", "shaderGustShare", "reducedMotionEaseScale",
                                       "sandRate", "sandUpwind", "radioSpeaker", "frontLine", "clearLine", "radioGap")},
            "look": {"fogTint": col(look["fogTint"]), "sunTint": col(look["sunTint"]),
                     **{k: look[k] for k in ("skyVeil", "fillLift", "sunDiscDim", "ambientVeil")}},
            "sandTint": col(c["sandTint"]),
            "blowingSand": sand,
            "saved": False,
        }

    def effects(self):
        groups = []
        for fid, c in self.component("AmbientLife"):
            go = self.go_of(c)
            light = None
            lid = str((c.get("fireLight") or {}).get("fileID", 0))
            if lid != "0":
                ld = self.idx.doc(lid)
                lgo = self.go_of(ld)
                light = {**self.placement(lgo), "name": self.idx.name_of(lgo),
                         "unityIntensity": ld.get("m_Intensity"), "range": ld.get("m_Range"),
                         "color": [ld["m_Color"][k] for k in "rgba"], "enabled": bool(ld.get("m_Enabled", 1))}
            groups.append({
                "kind": "ambientLife", "name": self.idx.name_of(go), **self.placement(go),
                "dayTint": [c["dayTint"][k] for k in "rgba"], "nightTint": [c["nightTint"][k] for k in "rgba"],
                "puffSeconds": c.get("puffSeconds", 0), "minGap": c.get("minGap", 3), "maxGap": c.get("maxGap", 7),
                "fireLight": light, "fireIntensity": c.get("fireIntensity"), "flicker": c.get("flicker"),
                "flickerSpeed": c.get("flickerSpeed"), "fireDayStrength": c.get("fireDayStrength"),
                "systems": [self.particle_system(str(s["fileID"])) for s in c.get("systems", [])],
            })
        (fid, atm), = self.component("CityAtmosphere")
        dust = self.particle_system(str(atm["driftingDust"]["fileID"]))
        groups.append({"kind": "cityAtmosphere", "name": "City Atmosphere", **self.placement(self.go_of(atm)),
                       "windSpeed": atm.get("windSpeed"), "bermsCityEdgeX": atm.get("bermsCityEdgeX"),
                       "bermsBlendMetres": atm.get("bermsBlendMetres"), "systems": [dust]})
        for fid, c in self.component("WindborneDust"):
            go = self.go_of(c)
            groups.append({"kind": "windborneDust", "name": self.idx.name_of(go) or "(prefab child)", **self.placement(go),
                           "followsViewer": bool((c.get("viewer") or {}).get("fileID")), "height": c.get("height"),
                           "followWeather": bool(c.get("followWeather")),
                           "systems": [self.particle_system(str(s["fileID"])) for s in c.get("systems", [])]})
        flick = []
        for fid, c in self.component("FireFlicker"):
            go = self.go_of(c)
            flick.append({**self.placement(go), "name": self.idx.name_of(go), "baseIntensity": c.get("baseIntensity"),
                          "flicker": c.get("flicker"), "speed": c.get("speed")})
        # Objects inside a prefab instance (the Karaveen caravan market's cookfire) have stripped parents in the scene
        # file, so the parsed chain lacks the instance root. The exporter's scene.json carries the true world position
        # of the cookfire light: shift every approximate placement by the same root offset.
        scene_json = U.REPO / "port" / "export" / "scene.json"
        if scene_json.exists():
            lights = {l["path"].split("/")[-1]: l for l in json.loads(scene_json.read_text()).get("lights", [])}
            for f in flick:
                true = lights.get(f["name"])
                if f["approximate"] and true:
                    delta = [true["position"][i] - f["position"][i] for i in range(3)]
                    root = "/".join(true["path"].split("/")[:-2])
                    for item in [f] + [g for g in groups if g.get("approximate")]:
                        self._shift(item, delta, root)
                    for g in groups:
                        for s in g["systems"]:
                            if s.get("approximate"):
                                self._shift(s, delta, root)
                    break
        cookies = []
        if scene_json.exists():
            tex = {t["key"]: t for t in json.loads(scene_json.read_text()).get("textures", [])}
            for l in json.loads(scene_json.read_text()).get("lights", []):
                if l.get("cookie"):
                    t = tex.get(l["cookie"], {})
                    cookies.append({"path": l["path"], "type": l["type"], "spotAngle": l.get("spotAngle"),
                                    "cookie": t.get("sourceAssetPath") or t.get("file"), "circuit": l.get("circuit")})
        return {"groups": groups, "fireFlickers": flick, "cookieLights": cookies}

    @staticmethod
    def _shift(item, delta, root):
        item["position"] = [round(item["position"][i] + delta[i], 5) for i in range(3)]
        item["path"] = item["path"].replace("?", root, 1)
        item["approximate"] = "shifted by the scene.json cookfire light"


def _affine_inverse(m):
    """Inverse of a row-major 4x4 affine matrix, returned as 3 rows of 4."""
    a = [row[:3] for row in m[:3]]
    t = [m[0][3], m[1][3], m[2][3]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    det = det if abs(det) > 1e-12 else 1e-12
    inv = [[(a[(j + 1) % 3][(i + 1) % 3] * a[(j + 2) % 3][(i + 2) % 3] - a[(j + 1) % 3][(i + 2) % 3] * a[(j + 2) % 3][(i + 1) % 3]) / det
            for j in range(3)] for i in range(3)]
    it = [-sum(inv[i][k] * t[k] for k in range(3)) for i in range(3)]
    return [inv[i] + [it[i]] for i in range(3)]


def write(name, obj, check):
    obj = {"schema": "ashfall-port/data/%s/1" % name.replace("atmosphere_", "atmosphere-"),
           "source": "Assets/AthenHill/Scenes/AthenHill.unity", **obj}
    text = json.dumps(obj, indent=1, sort_keys=False) + "\n"
    path = DATA / ("%s.json" % name)
    if check:
        same = path.exists() and path.read_text() == text
        print("%s %s" % ("same" if same else "DIFFERS", path))
        return same
    path.write_text(text)
    print("wrote %s (%d KB, sha %s)" % (path, len(text) // 1024, hashlib.sha256(text.encode()).hexdigest()[:12]))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="compare with the files on disk, write nothing")
    a = ap.parse_args()
    x = Exporter()
    ok = True
    ok &= write("atmosphere_audio", {"cityAudio": x.city_audio(), "weatherAudio": x.weather_audio(),
                                     "mixerGroups": sorted(set(MIXER_GROUPS.values())),
                                     "sources": x.audio_sources()}, a.check)
    ok &= write("atmosphere_footsteps", x.footsteps(), a.check)
    ok &= write("atmosphere_weather", x.weather(), a.check)
    ok &= write("atmosphere_effects", x.effects(), a.check)
    for n in x.notes:
        print("NOTE", n)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
