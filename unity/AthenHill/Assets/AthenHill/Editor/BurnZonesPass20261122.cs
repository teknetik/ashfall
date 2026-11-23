using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Audio;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// <summary>
    /// 22 November 2026: the Outer Berms burn zones (art/burn_zones_20261122: DESIGN.md, layout.py -> layout.json).
    /// Two additive pockets under "Outer Berms/Burn zones", the Expedition stakes on the session and the burn HUD.
    /// No existing site, spawn, route or collider is moved.
    ///
    /// RunBatch --steps: assets (materials, pieces, actor and FX prefabs), install (re-runnable, replaces its own root),
    /// verify (-> unity/evidence/burn_zones/20261122/verify.json), toggle:on | toggle:off (A/B, rollback).
    /// </summary>
    public static class BurnZonesPass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Source = "../../art/burn_zones_20261122/";
        const string Evidence = "../evidence/burn_zones/20261122/";
        const string A = "Assets/AthenHill/";
        const string ArtDir = A + "Art/BurnZones/";
        const string MatDir = ArtDir + "Materials/";
        const string AudioDir = A + "Audio/BurnZones/";
        const string FxDir = A + "Prefabs/BurnZones/FX/";
        const string PieceDir = A + "Prefabs/BurnZones/Pieces/";
        const string ActorDir = A + "Prefabs/BurnZones/";
        const string DroidDir = A + "Prefabs/OuterBerms/";
        const string RootName = "Burn zones";
        const string CamRootName = "Burn zones review cameras";
        const string LandmarkPrefix = "bz_";
        const string GroundMat = A + "Art/BermsVariety/Ground/BermsVarietyGround.mat";
        const float GroundMargin = 9;

        static readonly Dictionary<string, string> ThreatPrefabs = new Dictionary<string, string>
        {
            ["worker"] = DroidDir + "FeralWorkerDroid.prefab",
            ["drone"] = DroidDir + "FeralScrapDrone.prefab",
            ["gunner"] = DroidDir + "FeralGunnerDroid.prefab",
            ["lancer"] = DroidDir + "FeralLancerDrone.prefab",
            ["hound"] = ActorDir + "CinderHound.prefab",
            ["scavenger_gun"] = ActorDir + "ScavengerGun.prefab",
            ["scavenger_blade"] = ActorDir + "ScavengerBlade.prefab",
        };
        static readonly Dictionary<string, string> WorkSound = new Dictionary<string, string>
        {
            ["Pry"] = "work_pry", ["Force"] = "work_pry", ["Pull"] = "work_pry", ["Strip"] = "work_pry", ["Cut"] = "work_cut",
            ["Break"] = "work_break", ["Scrape"] = "work_scrape", ["Unbolt"] = "work_unbolt", ["Extract"] = "work_unbolt",
        };
        static readonly Dictionary<string, string> Titles = new Dictionary<string, string>
        {
            ["c_rupture"] = "Fuel line rupture", ["c_rupture_fire"] = "Burning fuel pool", ["c_jet_w"] = "West flange jet",
            ["c_jet_e"] = "East flange jet", ["c_embers_n"] = "Buried embers", ["c_embers_w"] = "Live coals",
            ["c_sump"] = "Fuel sump", ["c_seep"] = "Nanite seep", ["c_span"] = "Gantry span", ["c_roof"] = "Hall roof",
            ["b_bloom"] = "Nanite bloom", ["b_tanks"] = "Burning tanks", ["b_tank_fire"] = "Split tank seam",
            ["b_jet"] = "Drain jet", ["b_pit"] = "Feedstock pit", ["b_span"] = "Catwalk span", ["b_rib"] = "Hall rib",
            ["b_lip"] = "Tower lip",
        };

        static readonly List<string> Missing = new List<string>();
        static AudioMixerGroup sfx;

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                int i = Array.IndexOf(args, "--steps");
                if (i < 0 || i + 1 >= args.Length) throw new Exception("--steps assets,install,verify | toggle:on | toggle:off");
                bool ok = true;
                foreach (var step in args[i + 1].Split(','))
                {
                    if (step == "assets") Assets();
                    else if (step == "survey") Survey();
                    else if (step == "install") Install();
                    else if (step == "verify") ok &= Verify();
                    else if (step == "toggle:on") Toggle(true);
                    else if (step == "toggle:off") Toggle(false);
                    else throw new Exception("Unknown step " + step);
                }
                EditorApplication.Exit(ok ? 0 : 3);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
        static void Log(string text) => Debug.Log("[BurnZones] " + text);

        // ------------------------------------------------------------------ data helpers
        static JObject Layout() => JObject.Parse(File.ReadAllText(Source + "layout.json"));
        static float F(JToken t, float fallback = 0) => t == null || t.Type == JTokenType.Null ? fallback : (float)t;
        static string S(JToken t) => t == null || t.Type == JTokenType.Null ? "" : (string)t;
        static Vector2 V2(JToken t) => new Vector2((float)t[0], (float)t[1]);
        static Vector2 Centre(JToken zone) => V2(zone["centre"]);
        static Vector3 World(JToken zone, JToken at, float y)
        {
            var c = Centre(zone); var p = V2(at);
            return new Vector3(c.x + p.x, y, c.y + p.y);
        }
        static Scene Open() => EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        static Transform Root(Scene scene, string path)
        {
            var parts = path.Split('/');
            var go = scene.GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            var t = go ? go.transform : null;
            for (int i = 1; i < parts.Length && t; i++) t = t.Find(parts[i]);
            return t;
        }
        static T One<T>() where T : Object => Object.FindObjectsByType<T>(FindObjectsInactive.Include, FindObjectsSortMode.None).FirstOrDefault();
        static T Load<T>(string path) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (!asset && !Missing.Contains(path)) Missing.Add(path);
            return asset;
        }
        static AudioClip Clip(string name) => Load<AudioClip>(AudioDir + name + ".wav");
        static Transform Child(Transform parent, string name, Vector3? at = null)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent, false);
            if (at.HasValue) t.position = at.Value;
            return t;
        }
        static IEnumerable<Transform> Tree(Transform root) => root.GetComponentsInChildren<Transform>(true);
        static Transform Named(Transform root, string name) => Tree(root).FirstOrDefault(t => t.name == name);

        /// The expansion ground under a point (only the tiles, never a roof or a prop).
        static float Ground(Vector2 xz, float fallback)
        {
            foreach (var hit in Physics.RaycastAll(new Vector3(xz.x, 70, xz.y), Vector3.down, 120, ~0, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                if (IsGround(hit.collider)) return hit.point.y;
            return fallback;
        }
        static bool IsGround(Collider c)
        {
            for (var t = c.transform; t; t = t.parent) if (t.name == "Berms expanse") return AncestorNamed(c.transform, "Ground");
            return false;
        }
        static bool AncestorNamed(Transform t, string name)
        {
            for (; t; t = t.parent) if (t.name == name) return true;
            return false;
        }

        // ------------------------------------------------------------------ assets
        public static void Assets()
        {
            Missing.Clear();
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Directory.CreateDirectory(MatDir); Directory.CreateDirectory(PieceDir);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            GroundMasks();
            AudioImports();
            Materials();
            Build("BurnFxBuilder20261122");
            Build("BurnActorsBuilder20261122");
            Pieces();
            AssetDatabase.SaveAssets();
            foreach (var m in Missing) Log("missing: " + m);
            Log($"assets done, {Missing.Count} missing");
        }
        static void Build(string type)
        {
            var t = typeof(BurnZonesPass20261122).Assembly.GetType("AthenHill.Editor." + type);
            var build = t?.GetMethod("Build", BindingFlags.Public | BindingFlags.Static);
            if (build == null) { Missing.Add(type + ".Build"); return; }
            build.Invoke(null, null);
        }
        static void GroundMasks()
        {
            foreach (var zone in Layout()["zones"])
            {
                var path = ArtDir + $"Ground/BurnMask_{S(zone["id"])}.png";
                if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) { Missing.Add(path); continue; }
                ti.sRGBTexture = false; ti.wrapMode = TextureWrapMode.Clamp; ti.mipmapEnabled = true;
                ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = false;
                ti.maxTextureSize = 1024; ti.anisoLevel = 4;
                ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, maxTextureSize = 1024, format = TextureImporterFormat.BC7 });
                ti.SaveAndReimport();
            }
        }
        static void AudioImports()
        {
            if (!AssetDatabase.IsValidFolder(AudioDir.TrimEnd('/'))) return;
            foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { AudioDir.TrimEnd('/') }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is AudioImporter ai)) continue;
                var s = ai.defaultSampleSettings;
                s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = .6f;
                s.loadType = path.Contains("_loop") ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                ai.defaultSampleSettings = s; ai.SaveAndReimport();
            }
        }
        static void Texture(Material m, string property, JToken path, bool normal, bool linear)
        {
            if (string.IsNullOrEmpty(S(path))) return;
            var full = ArtDir + S(path);
            if (AssetImporter.GetAtPath(full) is TextureImporter ti)
            {
                var type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                bool srgb = !normal && !linear;
                // alpha-clipped decals keep their coverage down the mips, so they do not thin out with distance
                bool coverage = full.Contains("BZ_Decals_BaseMap");
                if (ti.textureType != type || ti.sRGBTexture != srgb || !ti.streamingMipmaps || ti.anisoLevel != 6 || ti.mipMapsPreserveCoverage != coverage)
                {
                    ti.textureType = type; ti.sRGBTexture = srgb; ti.streamingMipmaps = true; ti.anisoLevel = 6; ti.mipmapEnabled = true;
                    ti.mipMapsPreserveCoverage = coverage; if (coverage) ti.alphaTestReferenceValue = .5f;
                    ti.textureCompression = TextureImporterCompression.CompressedHQ; ti.maxTextureSize = 2048;
                    ti.SaveAndReimport();
                }
            }
            m.SetTexture(property, Load<Texture2D>(full));
        }
        static Color Colour(JToken t, Color fallback)
        {
            if (t == null || t.Type == JTokenType.Null) return fallback;
            if (t.Type == JTokenType.String) return ColorUtility.TryParseHtmlString((string)t, out var c) ? c : fallback;
            return new Color((float)t[0], (float)t[1], (float)t[2], t.Count() > 3 ? (float)t[3] : 1);
        }
        static void Materials()
        {
            if (!File.Exists(ArtDir + "materials.json")) { Missing.Add(ArtDir + "materials.json"); return; }
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            foreach (var entry in JObject.Parse(File.ReadAllText(ArtDir + "materials.json")))
            {
                if (!(entry.Value is JObject d)) continue;
                var path = MatDir + entry.Key + ".mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
                m.shader = lit;
                m.SetTexture("_BumpMap", null); m.SetTexture("_MetallicGlossMap", null); m.SetTexture("_OcclusionMap", null); m.SetTexture("_EmissionMap", null);
                Texture(m, "_BaseMap", d["base"], false, false);
                Texture(m, "_BumpMap", d["normal"], true, false);
                Texture(m, "_MetallicGlossMap", d["mask"], false, true);
                Texture(m, "_OcclusionMap", d["mask"], false, true);
                Texture(m, "_EmissionMap", d["emission"], false, false);
                m.SetColor("_BaseColor", Colour(d["color"], Color.white));
                bool masked = m.GetTexture("_MetallicGlossMap");
                m.SetFloat("_Metallic", F(d["metallic"], masked ? 1 : 0));
                m.SetFloat("_Smoothness", F(d["smoothness"], masked ? 1 : .25f));
                SetKeyword(m, "_NORMALMAP", m.GetTexture("_BumpMap"));
                SetKeyword(m, "_METALLICSPECGLOSSMAP", masked);
                SetKeyword(m, "_OCCLUSIONMAP", masked);
                var tiling = d["tiling"];
                if (tiling != null && tiling.Type != JTokenType.Null)
                    m.SetTextureScale("_BaseMap", tiling.Type == JTokenType.Array ? V2(tiling) : Vector2.one * (float)tiling);
                bool glow = d["emission"] != null && d["emission"].Type != JTokenType.Null || d["emissionColor"] != null && d["emissionColor"].Type != JTokenType.Null;
                if (glow)
                {
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; // None loses the keyword on save
                    m.SetColor("_EmissionColor", Colour(d["emissionColor"], Color.white));
                }
                SetKeyword(m, "_EMISSION", glow);
                bool twoSided = d["doubleSided"]?.Type == JTokenType.Boolean && (bool)d["doubleSided"];
                m.SetFloat("_Cull", twoSided ? 0 : 2); m.doubleSidedGI = twoSided;
                var clip = d["clip"];
                bool clips = clip != null && (clip.Type == JTokenType.Float || clip.Type == JTokenType.Integer ? (float)clip > 0 : clip.Type == JTokenType.Boolean && (bool)clip);
                m.SetFloat("_AlphaClip", clips ? 1 : 0); SetKeyword(m, "_ALPHATEST_ON", clips);
                if (clips) { m.SetFloat("_Cutoff", clip.Type == JTokenType.Boolean ? .5f : (float)clip); m.renderQueue = (int)RenderQueue.AlphaTest; }
                else m.renderQueue = -1;
                EditorUtility.SetDirty(m);
            }
        }
        static void SetKeyword(Material m, string keyword, bool on) { if (on) m.EnableKeyword(keyword); else m.DisableKeyword(keyword); }

        static Bounds? RenderBounds(Transform root)
        {
            Bounds? result = null;
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!r.enabled) continue;
                var f = r.GetComponent<MeshFilter>(); if (!f || !f.sharedMesh) continue;
                var b = f.sharedMesh.bounds; var m = r.transform.localToWorldMatrix;
                for (int i = 0; i < 8; i++)
                {
                    var p = m.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                    if (result.HasValue) { var g = result.Value; g.Encapsulate(p); result = g; } else result = new Bounds(p, Vector3.zero);
                }
            }
            return result;
        }
        static void Pieces()
        {
            var ids = Layout()["zones"].SelectMany(z => z["salvage"]).Select(s => S(s["piece"])).Where(p => !p.StartsWith("loot_", StringComparison.Ordinal)).Distinct();
            foreach (var id in ids)
            {
                var root = new GameObject("BurnPiece_" + id);
                try
                {
                    var body = root.AddComponent<Rigidbody>();
                    body.mass = 3; body.angularDamping = 1.2f; body.collisionDetectionMode = CollisionDetectionMode.Continuous;
                    body.interpolation = RigidbodyInterpolation.Interpolate;
                    var box = root.AddComponent<BoxCollider>();
                    var bounds = new Bounds(Vector3.zero, Vector3.one * .25f);
                    var model = Model(ArtDir + $"Pieces/{id}.glb", root.transform, Vector3.zero);
                    if (model) { var b = RenderBounds(model); if (b.HasValue) bounds = b.Value; }
                    box.center = bounds.center; box.size = Vector3.Max(bounds.size, Vector3.one * .1f);
                    var use = root.AddComponent<WorldInteractable>(); use.range = 1.7f; use.prompt = "E · Lift";
                    var piece = root.AddComponent<BurnPiece>(); piece.body = body; piece.shape = box;
                    PrefabUtility.SaveAsPrefabAsset(root, PieceDir + id + ".prefab");
                }
                finally { Object.DestroyImmediate(root); }
            }
        }

        // ------------------------------------------------------------------ models
        static Transform Model(string path, Transform parent, Vector3 at)
        {
            var asset = Load<GameObject>(path);
            if (!asset) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, parent);
            go.transform.position = at;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (!mats[i]) continue;
                    var name = mats[i].name.Replace(" (Instance)", "");
                    var mine = AssetDatabase.LoadAssetAtPath<Material>(MatDir + name + ".mat");
                    if (mine) { if (mine != mats[i]) { mats[i] = mine; changed = true; } }
                    else { var key = "material: " + name + " in " + Path.GetFileName(path); if (!Missing.Contains(key)) Missing.Add(key); }
                }
                if (changed) { r.sharedMaterials = mats; PrefabUtility.RecordPrefabInstancePropertyModifications(r); }
            }
            return go.transform;
        }
        static List<Collider> Colliders(Transform model, string prefix, bool enabled)
        {
            var result = new List<Collider>();
            foreach (var node in Tree(model).Where(t => t.name.StartsWith(prefix, StringComparison.Ordinal)).ToList())
                foreach (var f in node.GetComponentsInChildren<MeshFilter>(true))
                {
                    var r = f.GetComponent<Renderer>();
                    if (r) { r.enabled = false; PrefabUtility.RecordPrefabInstancePropertyModifications(r); }
                    if (!f.sharedMesh || f.GetComponent<MeshCollider>()) continue;
                    var c = f.gameObject.AddComponent<MeshCollider>();
                    c.sharedMesh = f.sharedMesh; c.enabled = enabled;
                    result.Add(c);
                }
            return result;
        }
        static void Lods(Transform model, float cull, bool shadows, float[] thresholds = null)
        {
            var levels = new List<Renderer[]>();
            for (int i = 0; i < 3; i++)
            {
                var nodes = Tree(model).Where(t => t.name == "LOD" + i).ToList();
                if (nodes.Count == 0) break;
                levels.Add(nodes.SelectMany(n => n.GetComponentsInChildren<MeshRenderer>(true)).Distinct().Cast<Renderer>().ToArray());
            }
            if (levels.Count == 0) { Missing.Add("LOD0 in " + model.name); return; }
            for (int i = 0; i < levels.Count; i++)
                foreach (var r in levels[i])
                {
                    r.shadowCastingMode = shadows && i < 2 ? ShadowCastingMode.On : ShadowCastingMode.Off;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                }
            var group = model.gameObject.GetComponent<LODGroup>();
            if (!group) group = model.gameObject.AddComponent<LODGroup>();
            float[] at = thresholds != null && thresholds.Length == levels.Count ? thresholds : levels.Count == 1 ? new[] { cull } : levels.Count == 2 ? new[] { .16f, cull } : new[] { .2f, Mathf.Max(.06f, cull * 2), cull };
            group.SetLODs(levels.Select((r, i) => new LOD(at[i], r)).ToArray());
            group.RecalculateBounds();
        }

        // ------------------------------------------------------------------ effects and sound
        static ParticleSystem Fx(string name, Transform parent, Vector3 at, bool? playOnAwake = null, float scale = 1, Quaternion? turn = null)
        {
            var prefab = Load<GameObject>(FxDir + name + ".prefab");
            if (!prefab) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.transform.position = at;
            if (turn.HasValue) go.transform.rotation = turn.Value;
            go.transform.localScale = prefab.transform.localScale * scale;
            var all = go.GetComponentsInChildren<ParticleSystem>(true);
            foreach (var p in all)
            {
                var main = p.main;
                if (playOnAwake.HasValue) main.playOnAwake = playOnAwake.Value;
                if (scale != 1) main.scalingMode = ParticleSystemScalingMode.Hierarchy;
                PrefabUtility.RecordPrefabInstancePropertyModifications(p);
            }
            return all.Length > 0 ? all[0] : null;
        }
        static AudioSource Source3D(Transform parent, string name, Vector3 at, AudioClip clip, bool loop, float near, float far, float volume)
        {
            var s = Child(parent, name, at).gameObject.AddComponent<AudioSource>();
            s.clip = clip; s.loop = loop; s.playOnAwake = false; s.spatialBlend = 1; s.rolloffMode = AudioRolloffMode.Linear;
            s.minDistance = near; s.maxDistance = far; s.volume = volume; s.dopplerLevel = 0; s.outputAudioMixerGroup = sfx;
            return s;
        }
        static AudioSource Source2D(Transform parent, string name, AudioClip clip, bool loop, float volume)
        {
            var s = Child(parent, name).gameObject.AddComponent<AudioSource>();
            s.clip = clip; s.loop = loop; s.playOnAwake = false; s.spatialBlend = 0; s.volume = volume; s.outputAudioMixerGroup = sfx;
            return s;
        }

        // ------------------------------------------------------------------ install
        public static void Install()
        {
            Missing.Clear();
            var scene = Open();
            Physics.SyncTransforms();
            var berms = Root(scene, "Outer Berms");
            var session = One<GameSession>(); var combat = One<PlayerCombat>(); var combatHud = One<CombatHud>(); var bridge = One<AthenDebugBridge>();
            if (!berms || !session || !combat || !combatHud || !bridge || !bridge.landmarks) throw new Exception("Outer Berms, session, combat, HUD or bridge not found");
            var cityAudio = One<CityAudio>();
            sfx = cityAudio && cityAudio.steps ? cityAudio.steps.outputAudioMixerGroup : null;

            var old = berms.Find(RootName); if (old) Object.DestroyImmediate(old.gameObject);
            var oldCams = berms.Find(CamRootName); if (oldCams) Object.DestroyImmediate(oldCams.gameObject);
            foreach (var t in bridge.landmarks.Cast<Transform>().Where(t => t.name.StartsWith(LandmarkPrefix, StringComparison.Ordinal)).ToList())
                Object.DestroyImmediate(t.gameObject);
            Physics.SyncTransforms();

            var layout = Layout();
            var expedition = session.GetComponent<Expedition>();
            if (!expedition) expedition = session.gameObject.AddComponent<Expedition>();
            expedition.enabled = true; expedition.combat = combat; expedition.rules = Rules(layout["rules"]);
            EditorUtility.SetDirty(expedition);

            var inspect = combatHud.GetComponent<BurnInspect>();
            if (!inspect) inspect = combatHud.gameObject.AddComponent<BurnInspect>();
            inspect.enabled = true; inspect.session = session; inspect.player = combat; inspect.view = combatHud.worldCamera;
            var hud = combatHud.GetComponent<BurnHud>();
            if (!hud) hud = combatHud.gameObject.AddComponent<BurnHud>();
            hud.enabled = true; hud.session = session; hud.player = combat; hud.inspect = inspect; hud.worldCamera = combatHud.worldCamera;
            EditorUtility.SetDirty(inspect); EditorUtility.SetDirty(hud);

            var root = Child(berms, RootName);
            var cams = Child(berms, CamRootName);
            foreach (var zone in layout["zones"])
            {
                BuildZone(root, zone, session, combat, bridge.landmarks);
                Cameras(cams, zone);
            }
            GroundMaterial(layout, true);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            foreach (var m in Missing) Log("missing: " + m);
            Log($"installed, {Missing.Count} missing");
        }

        static BurnRules Rules(JToken d)
        {
            var r = new BurnRules();
            JToken h = d["heat"], n = d["dose"], g = d["gas"], u = d["unstable"], e = d["expedition"], s = d["noise"], i = d["inspect"];
            r.heatRise = F(h["rise"]); r.heatCool = F(h["cool"]); r.heatHurtAt = F(h["hurtAt"]); r.heatHurt = F(h["hurt"]); r.heatMaxHurt = F(h["maxHurt"]);
            r.healPenaltyPer25 = F(n["healPenaltyPer25"]); r.doseLethalHurt = F(n["lethalHurt"]); r.carriedCrustDose = F(n["carriedCrust"]);
            r.fireDamage = F(d["fire"]["damage"]); r.burnSeconds = F(d["fire"]["burnSeconds"]); r.burnDamage = F(d["fire"]["burn"]); r.jetDamage = F(d["jet"]["damage"]);
            r.gasChoke = F(g["choke"]); r.gasBlast = F(g["blast"]); r.gasBlastRadius = F(g["blastRadius"]); r.gasRearm = F(g["rearm"]); r.gasFuse = F(g["fuse"]);
            r.soundChance = F(u["sound"]); r.weakChance = F(u["weak"]); r.collapseWarn = F(u["warn"]); r.spanDamage = F(u["spanDamage"]); r.overheadDamage = F(u["overheadDamage"]);
            r.treatments = (int)F(e["treatments"]); r.fieldRecovery = F(e["fieldRecovery"]); r.loadSlowFrom = F(e["loadSlowFrom"]); r.loadSlowTo = F(e["loadSlowTo"]); r.sortieCooldown = F(e["sortieCooldown"]);
            r.noiseDecay = F(s["decay"]); r.noiseWork = F(s["work"]); r.paidResponders = (int)F(s["paidResponders"]); r.noiseShot = F(s["shot"]); r.noiseBlast = F(s["blast"]); r.respondAt = F(s["respondAt"]); r.responderSpacing = F(s["spacing"]);
            r.inspectRange = F(i["range"]); r.inspectSeconds = F(i["seconds"]);
            return r;
        }

        class Ctx
        {
            public JToken data;
            public string id;
            public Vector3 centre;
            public Transform structures, hazards, salvage, threats, detail, atmosphere, landmarks;
            public BurnZone zone;
            public GameSession session;
            public PlayerCombat combat;
            public List<ParticleSystem> decorative = new List<ParticleSystem>();
        }

        static void BuildZone(Transform root, JToken data, GameSession session, PlayerCombat combat, Transform landmarks)
        {
            var xz = Centre(data);
            var c = new Ctx { data = data, id = S(data["id"]), session = session, combat = combat, landmarks = landmarks };
            c.centre = new Vector3(xz.x, Ground(xz, F(data["ground"])), xz.y);
            var zoneRoot = Child(root, S(data["name"]), c.centre);
            c.structures = Child(zoneRoot, "Structures");
            c.hazards = Child(zoneRoot, "Hazards");
            c.salvage = Child(zoneRoot, "Salvage");
            c.threats = Child(zoneRoot, "Threats");
            c.atmosphere = Child(zoneRoot, "Atmosphere");
            c.detail = Child(c.atmosphere, "Near detail");
            var z = c.zone = zoneRoot.gameObject.AddComponent<BurnZone>();
            z.id = c.id; z.title = S(data["name"]); z.tier = (int)F(data["tier"]); z.radius = F(data["radius"]);
            z.session = session; z.player = combat; z.warning = S(data["warning"]); z.detailRoot = c.detail.gameObject;

            var point = zoneRoot.gameObject.AddComponent<BermsCompassPoint>();
            point.displayName = S(data["name"]); point.kind = BermsCompassPoint.Kind.Site;

            Structures(c);
            Physics.SyncTransforms();
            z.hazards = data["hazards"].Select(h => Hazard(c, h)).ToArray();
            z.salvage = data["salvage"].Select(s => Salvage(c, s)).ToArray();
            Threats(c);
            Atmosphere(c);
            z.decorativeFx = c.decorative.Where(p => p).ToArray();

            foreach (JProperty entry in data["entries"])
            {
                var at = World(data, entry.Value, 0); at.y = Ground(new Vector2(at.x, at.z), c.centre.y) + .05f;
                Child(landmarks, $"{LandmarkPrefix}{c.id}_{entry.Name}", at);
            }
            EditorUtility.SetDirty(z);
        }

        static void Structures(Ctx c)
        {
            foreach (JProperty s in c.data["structures"])
            {
                var at = World(c.data, s.Value["at"], F(s.Value["ground"]));
                var model = Model(ArtDir + $"Structures/{c.id}_{s.Name}.glb", c.structures, at);
                if (model)
                {
                    model.name = s.Name;
                    Colliders(model, "COL_", true);
                    float height = F(s.Value["height"]);
                    Lods(model, height >= 12 ? .003f : height >= 6 ? .007f : .012f, true);
                }
                if (s.Name != "warning_post") continue;
                var use = Child(c.structures, "Warden post", new Vector3(at.x, at.y + .2f, at.z)).gameObject.AddComponent<WorldInteractable>();
                use.range = 2.3f; use.prompt = "E · Read the Warden post";
                c.zone.post = use;
                Child(c.landmarks, $"{LandmarkPrefix}{c.id}_post", at + new Vector3(0, .05f, -1.3f));
            }
            var scatter = Model(ArtDir + $"Structures/{c.id}_scatter.glb", c.structures, new Vector3(c.centre.x, F(c.data["ground"]), c.centre.z));
            if (scatter) { scatter.name = "scatter"; Colliders(scatter, "COL_", true); Lods(scatter, .02f, false, new[] { .6f, .3f, .08f }); /* about 70 m across: the usual thresholds would hold LOD0 to 300 m */ }
        }

        static BurnHazard Hazard(Ctx c, JToken d)
        {
            var id = S(d["id"]);
            float ground = F(d["ground"]), lift = F(d["y"]);
            var at = World(c.data, d["at"], ground + lift);
            var root = Child(c.hazards, id, at);
            var fxRoot = Child(c.detail, id, at);
            var h = root.gameObject.AddComponent<BurnHazard>();
            h.id = id; h.title = Titles.TryGetValue(id, out var title) ? title : id; h.read = S(d["read"]);
            h.kind = (BurnHazardKind)Enum.Parse(typeof(BurnHazardKind), S(d["kind"]), true);
            h.radius = F(d["radius"], 2); h.inner = F(d["inner"], 1); h.height = F(d["height"], 2); h.intensity = F(d["intensity"], 1);
            h.occluded = d["occluded"]?.Type == JTokenType.Boolean && (bool)d["occluded"];
            if (d["size"] != null) h.size = V2(d["size"]);
            h.off = F(d["off"]); h.warn = F(d["warn"]); h.on = F(d["on"]); h.phase = F(d["phase"]);
            if (d["rings"] != null) h.rings = d["rings"].Select(r => new DoseRing { radius = (float)r[0], rate = (float)r[1] }).ToArray();
            h.weakKg = F(d["weakKg"], 22); h.dwell = F(d["dwell"], 2.5f); h.floorY = ground;
            h.oneShot = Source3D(fxRoot, "One shots", at + Vector3.up * .5f, null, false, 3, 45, 1);
            string loop = null; float reach = 18;
            switch (h.kind)
            {
                case BurnHazardKind.Heat:
                {
                    var prefab = Load<GameObject>(FxDir + "HeatHaze.prefab");
                    if (prefab)
                    {
                        var haze = (GameObject)PrefabUtility.InstantiatePrefab(prefab, fxRoot);
                        haze.transform.position = at + Vector3.up * .2f;
                        haze.transform.localScale = Vector3.Scale(prefab.transform.localScale, new Vector3(h.radius * .55f, 3.2f, h.radius * .55f));
                        h.haze = haze.GetComponentInChildren<Renderer>();
                    }
                    var embers = Fx("EmberColumn", fxRoot, at + Vector3.up * 1.2f);
                    Decor(c, embers);
                    loop = "heat_loop"; reach = 22;
                    Glow(c, fxRoot, at + Vector3.up * 1.7f, new Color(1, .43f, .16f), 5.5f, 11, true);
                    break;
                }
                case BurnHazardKind.Fire:
                    h.liveFx = Some(Fx("Fire", fxRoot, at, true, Mathf.Max(.7f, h.radius / 1.3f)));
                    loop = "fire_loop"; reach = 16;
                    break;
                case BurnHazardKind.Jet:
                {
                    bool alongX = h.size.x > h.size.y; float length = Mathf.Max(h.size.x, h.size.y);
                    var axis = alongX ? Vector3.right : Vector3.forward;
                    var from = at - axis * length * .5f + Vector3.up * .85f;
                    var turn = Quaternion.FromToRotation(Vector3.up, axis);
                    h.pilotFx = Some(Fx("JetPilot", fxRoot, from, false, 1, turn));
                    h.tellFx = Some(Fx("JetPilot", fxRoot, from, false, 2.4f, turn));
                    h.liveFx = Some(Fx("FuelJet", fxRoot, from, false, length / 2.6f, turn));
                    h.tellClip = Clip("jet_tell"); loop = "jet_loop"; reach = 20;
                    break;
                }
                case BurnHazardKind.Gas:
                    h.tellFx = Some(Fx("Gas", fxRoot, at + Vector3.up * .1f, false, h.radius / 3.6f * .35f));
                    h.liveFx = Some(Fx("Gas", fxRoot, at + Vector3.up * .1f, false, h.radius / 3.6f));
                    h.burstFx = Fx("GasBlast", fxRoot, at + Vector3.up * .5f, false);
                    h.burstClip = Clip("gas_blast");   // gas tells by its swelling hiss, so it never sounds like a jet
                    loop = "gas_loop"; reach = 18;
                    break;
                case BurnHazardKind.Nanite:
                    Decor(c, Fx("NaniteMotes", fxRoot, at + Vector3.up * .4f));
                    if (h.radius > 6)   // the prefab covers about 8 m: more of them, never scaled glints
                        for (int i = 0; i < 4; i++)
                        {
                            float a = (i + .5f) * Mathf.PI / 2;
                            Decor(c, Fx("NaniteMotes", fxRoot, at + new Vector3(Mathf.Cos(a) * h.radius * .5f, .4f, Mathf.Sin(a) * h.radius * .5f)));
                        }
                    if (h.rings.Length >= 3) Glow(c, fxRoot, at + Vector3.up * 3.6f, new Color(.32f, .8f, .75f), 2.4f, 9, false);
                    break;
                default:
                    Unstable(c, d, h, root, fxRoot, at, lift);
                    break;
            }
            if (loop != null) h.loop = Source3D(fxRoot, "Loop", at + Vector3.up, Clip(loop), true, 2.5f, reach, 0);
            var approach = at; approach.y = ground + .05f;
            var toward = new Vector3(c.centre.x - at.x, 0, c.centre.z - at.z);
            toward = toward.sqrMagnitude > 1 ? toward.normalized : Vector3.left;
            float readFrom = Mathf.Max(h.radius, Mathf.Max(h.size.x, h.size.y) * .5f) + 2;
            var spot = approach + toward * readFrom;
            // the place a hazard is read from is not inside another one
            for (int i = 0; i < 12; i++)
            {
                var p = approach + Quaternion.Euler(0, (i % 2 == 0 ? 1 : -1) * ((i + 1) / 2) * 30, 0) * toward * readFrom;
                bool clear = c.data["hazards"].All(o =>
                {
                    if (S(o["id"]) == id) return true;
                    var away = World(c.data, o["at"], 0) - p; away.y = 0;
                    return away.magnitude > (o["size"] != null ? V2(o["size"]).magnitude * .5f : F(o["radius"], 2)) + .5f;
                });
                p.y = Ground(new Vector2(p.x, p.z), ground);
                if (clear && Footing(p, out var stand)) { spot = new Vector3(p.x, stand, p.z); break; }
            }
            // on the real surface: the ground rises and falls across a pocket, so the hazard's own height will not do
            spot.y = Mathf.Max(spot.y, Ground(new Vector2(spot.x, spot.z), ground)) + .05f;
            Child(c.landmarks, LandmarkPrefix + id, spot);
            EditorUtility.SetDirty(h);
            return h;
        }
        static void Decor(Ctx c, ParticleSystem p) { if (p) c.decorative.AddRange(p.GetComponentsInChildren<ParticleSystem>(true)); }
        static ParticleSystem[] Some(ParticleSystem p) => p ? new[] { p } : new ParticleSystem[0];

        static void Unstable(Ctx c, JToken d, BurnHazard h, Transform root, Transform fxRoot, Vector3 at, float lift)
        {
            var model = Model(ArtDir + $"Moving/{h.id}.glb", root, at);
            if (model)
            {
                GameObject State(string name) { var t = Named(model, name); if (!t) Missing.Add($"{name} in Moving/{h.id}"); return t ? t.gameObject : null; }
                h.soundModel = State("Sound"); h.weakModel = State("Weak"); h.failingModel = State("Failing"); h.fallenModel = State("Fallen");
                h.fallenColliders = Colliders(model, "COL_Fallen", false).ToArray();
                h.standingColliders = Colliders(model, "COL_", true).ToArray();
                // the saved scene shows the middle state; play rolls the real one
                foreach (var (go, on) in new[] { (h.soundModel, false), (h.weakModel, true), (h.failingModel, false), (h.fallenModel, false) })
                    if (go) { go.SetActive(on); PrefabUtility.RecordPrefabInstancePropertyModifications(go); }
            }
            h.failingFx = Some(Fx("DustFall", fxRoot, at, false));
            h.burstFx = Fx("Collapse", fxRoot, at - Vector3.up * lift * .75f, false);
            h.tellClip = Clip("creak"); h.burstClip = Clip("collapse");
        }

        static void Glow(Ctx c, Transform parent, Vector3 at, Color colour, float intensity, float range, bool flicker)
        {
            var light = Child(parent, "Glow", at).gameObject.AddComponent<Light>();
            light.type = LightType.Point; light.color = colour; light.intensity = intensity; light.range = range; light.shadows = LightShadows.None;
            if (!flicker) return;
            var f = light.gameObject.AddComponent<FireFlicker>(); f.session = c.session; f.baseIntensity = intensity; f.flicker = .25f;
        }

        static BurnSalvage Salvage(Ctx c, JToken d)
        {
            var id = S(d["id"]); float lift = F(d["y"]);
            var at = World(c.data, d["at"], F(d["ground"]) + lift);
            var root = Child(c.salvage, id, at);
            var use = root.gameObject.AddComponent<WorldInteractable>();
            use.range = 2.2f; use.prompt = $"E · Inspect the {S(d["name"]).ToLowerInvariant()}";
            var s = root.gameObject.AddComponent<BurnSalvage>();
            s.id = id; s.title = S(d["name"]); s.verb = S(d["verb"]); s.read = S(d["read"]);
            s.count = (int)F(d["count"], 1); s.seconds = F(d["seconds"], 2); s.noise = F(d["noise"], 15);
            s.requiresClear = d["requiresClear"]?.Type == JTokenType.Boolean && (bool)d["requiresClear"];
            var piece = S(d["piece"]);
            if (piece.StartsWith("loot_", StringComparison.Ordinal)) { s.lootTable = piece; s.pieceItem = ""; }
            else
            {
                s.pieceItem = piece;
                var prefab = Load<GameObject>(PieceDir + piece + ".prefab");
                s.piecePrefab = prefab ? prefab.GetComponent<BurnPiece>() : null;
            }
            var model = Model(ArtDir + $"Salvage/{id}.glb", root, at);
            if (model)
            {
                var body = Named(model, "Body"); var work = Named(model, "Work"); var spent = Named(model, "Spent");
                if (!body || !work || !spent) Missing.Add("Body/Work/Spent in Salvage/" + id);
                s.body = body ? body.gameObject : null; s.work = work; s.spent = spent ? spent.gameObject : null;
                Colliders(model, "COL_", true);
                if (spent) { spent.gameObject.SetActive(false); PrefabUtility.RecordPrefabInstancePropertyModifications(spent.gameObject); }
            }
            bool scrape = s.verb == "Scrape";
            s.workSwing = scrape ? new Vector3(2, 0, 0) : s.verb == "Unbolt" || s.verb == "Extract" ? new Vector3(0, 9, 0) : new Vector3(14, 0, 0);
            s.workFx = Fx(s.verb == "Cut" || s.verb == "Unbolt" || s.verb == "Extract" ? "WorkSparks" : "WorkDust", root, at + Vector3.up * .45f, false);
            s.source = Source3D(root, "Work sound", at + Vector3.up * .5f, null, false, 2, 24, 1);
            var clip = Clip(WorkSound.TryGetValue(s.verb, out var sound) ? sound : "work_pry");
            s.workClips = clip ? new[] { clip } : new AudioClip[0];
            s.dropClip = Clip("piece_drop");
            Child(c.landmarks, LandmarkPrefix + id, Stand(at, c.centre) + Vector3.up * .05f);
            EditorUtility.SetDirty(s);
            return s;
        }
        /// A clear place to stand within arm's reach, on the side nearest the pocket's middle.
        static Vector3 Stand(Vector3 at, Vector3 centre)
        {
            float first = Mathf.Atan2(centre.z - at.z, centre.x - at.x);
            foreach (float r in new[] { 1.2f, 1.6f, .8f, 1.9f })
                for (int i = 0; i < 12; i++)
                {
                    float a = first + (i % 2 == 0 ? 1 : -1) * ((i + 1) / 2) * Mathf.PI / 6;
                    var p = at + new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
                    if (Footing(p, out var y)) return new Vector3(p.x, y, p.z);
                }
            return at;
        }
        static bool Footing(Vector3 p, out float y)
        {
            y = p.y;
            if (!Physics.Raycast(p + Vector3.up * 1.2f, Vector3.down, out var hit, 2.4f, ~(1 << 8), QueryTriggerInteraction.Ignore)) return false;
            if (hit.normal.y < .72f) return false;
            y = hit.point.y;
            return !Physics.CheckCapsule(hit.point + Vector3.up * .62f, hit.point + Vector3.up * 1.45f, .32f, ~(1 << 8), QueryTriggerInteraction.Ignore);
        }

        static void Threats(Ctx c)
        {
            var encounters = new List<DroidEncounter>(); var claims = new List<BurnClaim>();
            foreach (var d in c.data["threats"])
            {
                var claim = d["claim"];
                var spawns = d["spawns"].ToList();
                Vector2 middle;
                if (claim != null) middle = V2(claim["at"]);
                else middle = new Vector2(spawns.Average(s => (float)s[1][0]), spawns.Average(s => (float)s[1][1]));
                var at = new Vector3(c.centre.x + middle.x, 0, c.centre.z + middle.y); at.y = Ground(new Vector2(at.x, at.z), c.centre.y);
                var root = Child(c.threats, "Encounter · " + S(d["name"]), at);
                var e = root.gameObject.AddComponent<DroidEncounter>();
                e.displayName = S(d["name"]); e.player = c.combat; e.session = c.session;
                e.activateWithin = F(d["activate"]); e.packRadius = F(d["pack"]); e.parkBeyond = 120;
                e.respawnSeconds = 0; // a new sortie re-forms them (BurnZone.Renew)
                var list = new List<DroidEncounter.Spawn>();
                foreach (var s in spawns)
                {
                    var kind = (string)s[0];
                    var p = World(c.data, s[1], 0); p.y = Ground(new Vector2(p.x, p.z), c.centre.y) + .02f;
                    var point = Child(root, $"Spawn {list.Count + 1} {kind}", p);
                    point.rotation = Quaternion.Euler(0, (float)s[2], 0);
                    var prefab = Load<GameObject>(ThreatPrefabs[kind]);
                    list.Add(new DroidEncounter.Spawn { prefab = prefab ? prefab.GetComponent<FeralDroid>() : null, point = point });
                }
                e.spawns = list.ToArray();
                if (claim != null)
                {
                    var b = root.gameObject.AddComponent<BurnClaim>();
                    b.radius = F(claim["radius"]); b.graceSeconds = F(claim["grace"]);
                    claims.Add(b);
                }
                encounters.Add(e);
            }
            var r = c.data["responders"];
            var points = new List<Transform>();
            foreach (var p in r["points"])
            {
                var at = World(c.data, p, 0); at.y = Ground(new Vector2(at.x, at.z), c.centre.y) + .02f;
                points.Add(Child(c.threats, "Responder entry " + (points.Count + 1), at));
            }
            var z = c.zone;
            z.encounters = encounters.ToArray(); z.claims = claims.ToArray(); z.responderPoints = points.ToArray();
            z.responderPrefabs = r["pool"].Select(k => { var go = Load<GameObject>(ThreatPrefabs[(string)k]); return go ? go.GetComponent<FeralDroid>() : null; }).Where(x => x).ToArray();
            z.respondEvery = V2(r["everySeconds"]); z.maxResponders = (int)F(r["maxAlive"]);
        }

        static void Atmosphere(Ctx c)
        {
            var z = c.zone;
            z.ashField = Fx("AshField", c.atmosphere, c.centre, false);
            Decor(c, z.ashField);
            z.wind = Source2D(c.atmosphere, "Ash wind", Clip("ash_wind_loop"), true, 0);
            z.interfaceAudio = Source2D(c.atmosphere, "Pocket cues", null, false, 1);
            z.inspectClip = Clip("inspect"); z.liftClip = Clip("piece_lift"); z.responderClip = Clip("responder_call");
            z.burnClip = Clip("burn_hit"); z.doseClip = Clip("dose_tick");
            var profile = Load<VolumeProfile>(ArtDir + "Atmosphere/BurnGrade.asset");
            if (profile)
            {
                var v = Child(c.atmosphere, "Burn grade").gameObject.AddComponent<Volume>();
                v.isGlobal = true; v.priority = 20; v.weight = 0; v.sharedProfile = profile;
                z.grade = v;
            }
            var s = c.data["structures"];
            if (s["flare_stack"] != null)
            {
                // the landmark: it must be seen from the gate, so it does not park with the near detail
                var top = World(c.data, s["flare_stack"]["at"], F(s["flare_stack"]["ground"]) + F(s["flare_stack"]["height"]));
                var model = c.structures.Find("flare_stack"); var b = model ? RenderBounds(model) : null;
                if (b.HasValue) top.y = b.Value.max.y - .2f;
                var tip = model ? Named(model, "FlareTip") : null;
                Fx("FlareTip", c.atmosphere, tip ? tip.position : top);
            }
        }

        // ------------------------------------------------------------------ review cameras
        static void Cameras(Transform root, JToken zone)
        {
            var id = S(zone["id"]); var xz = Centre(zone); float g = Ground(xz, F(zone["ground"]));
            Vector3 P(float dx, float dz, float up) => new Vector3(xz.x + dx, Ground(new Vector2(xz.x + dx, xz.y + dz), g) + up, xz.y + dz);
            void Cam(string name, Vector3 pos, Vector3 look, float fov = 55)
            {
                var cam = Child(root, "cam_bz_" + name, pos).gameObject.AddComponent<Camera>();
                cam.enabled = false; cam.fieldOfView = fov; cam.nearClipPlane = .05f; cam.farClipPlane = 1600;
                cam.transform.LookAt(look);
            }
            if (id == "cinderline")
            {
                Cam("cinder_from_gate", P(34, 16, 2.4f), P(-8, 2, 5), 62);   // the approach past the berm, where the yard first shows
                Cam("cinder_entry", P(30, 8, 1.75f), P(-4, 1, 3.5f), 60);
                Cam("cinder_line", P(17.5f, -11.5f, 1.7f), P(-8, -14.5f, 1.8f));
                Cam("cinder_hall", P(-3.5f, 1.8f, 1.7f), P(-9.5f, -7, 2.6f), 62);
                Cam("cinder_gantry", P(-5, 14.5f, 1.8f), P(3, 7.5f, 2.6f));
                Cam("cinder_seep", P(-14, 6.5f, 1.8f), P(-17.5f, -4.5f, .4f));
                Cam("cinder_stack", P(-3, 19.5f, 1.7f), P(-12, 13, 8.5f), 62);
                Cam("cinder_west", P(-29, -12, 2.2f), P(2, -3, 3), 60);
            }
            else
            {
                Cam("bloom_from_trail", P(48, 38, 3), P(0, 0, 5));
                Cam("bloom_entry", P(30, 16, 1.8f), P(0, 2, 3.5f), 60);
                Cam("bloom_vat", P(-10, .5f, 1.7f), P(0, 2.8f, 2.4f), 62);
                Cam("bloom_core", P(-4, -5.5f, 1.8f), P(-2.2f, 3.4f, 1.4f));
                Cam("bloom_catwalk", P(-11, -18, 1.8f), P(-1, -12, 2.8f));
                Cam("bloom_tanks", P(27.5f, -22, 1.8f), P(14, -14, 1.8f));
                Cam("bloom_cut", P(21, 14, 1.8f), P(5, 11, 3.6f));
                Cam("bloom_camp", P(-25, 6, 1.8f), P(-18, 14.5f, 1.4f));
            }
        }

        // ------------------------------------------------------------------ ground
        static void GroundMaterial(JObject layout, bool on)
        {
            var mat = Load<Material>(GroundMat);
            if (!mat) return;
            if (!mat.HasProperty("_BurnStrength")) { Missing.Add("_BurnStrength on Berms Ground V3"); return; }
            int i = 0;
            foreach (var zone in layout["zones"])
            {
                string suffix = i++ == 0 ? "A" : "B";
                var xz = Centre(zone); float half = F(zone["radius"]) + GroundMargin;
                mat.SetTexture("_BurnMask" + suffix, Load<Texture2D>(ArtDir + $"Ground/BurnMask_{S(zone["id"])}.png"));
                mat.SetVector("_BurnRect" + suffix, new Vector4(xz.x - half, xz.y - half, 1 / (2 * half), 1 / (2 * half)));
            }
            bool have = mat.GetTexture("_BurnMaskA") && mat.GetTexture("_BurnMaskB");
            mat.SetFloat("_BurnStrength", on && have ? 1 : 0);
            EditorUtility.SetDirty(mat);
        }

        static void Toggle(bool on)
        {
            var scene = Open();
            foreach (var name in new[] { RootName, CamRootName })
            {
                var t = Root(scene, "Outer Berms/" + name);
                if (t) t.gameObject.SetActive(on);
            }
            // GameSession.Expedition ignores a disabled component
            var e = One<Expedition>(); if (e) { e.enabled = on; EditorUtility.SetDirty(e); }
            var h = One<BurnHud>(); if (h) { h.enabled = on; EditorUtility.SetDirty(h); }
            var i = One<BurnInspect>(); if (i) { i.enabled = on; EditorUtility.SetDirty(i); }
            GroundMaterial(Layout(), on);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene); AssetDatabase.SaveAssets();
            Log("toggle " + (on ? "on" : "off"));
        }

        // ------------------------------------------------------------------ survey
        /// Everything that stands in the bowl of the saved scene now (not this pass): site_search.py places the pockets
        /// on it. Earlier passes' own surveys predate what those passes installed.
        static void Survey()
        {
            var scene = Open();
            Physics.SyncTransforms();
            bool Skip(Transform t)
            {
                for (var p = t; p; p = p.parent)
                    if (p.name == RootName || p.name == CamRootName || p.name.StartsWith("Basin", StringComparison.Ordinal) || p.name.EndsWith("boundary", StringComparison.OrdinalIgnoreCase) || p.name == "Boundary") return true;
                return AncestorNamed(t, "Ground") && AncestorNamed(t, "Berms expanse");
            }
            string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
            float[] Arr(Vector3 v) => new[] { v.x, v.y, v.z };
            var solids = new List<object>(); var markers = new List<object>();
            foreach (var c in Object.FindObjectsByType<Component>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                var p = c.transform.position;
                if (c is WorldInteractable || c is DroidEncounter || c is BermsCompassPoint || c is LatticeTerminal || c is DistressSignalBeacon || c is SurveyCairn)
                {
                    if (p.x < -100 && !Skip(c.transform)) markers.Add(new { kind = c.GetType().Name, path = PathOf(c.transform), at = Arr(p) });
                    if (c is DroidEncounter e && e.spawns != null)
                        foreach (var s in e.spawns)
                            if (s != null && s.point && s.point.position.x < -100 && !Skip(c.transform)) markers.Add(new { kind = "Spawn", path = PathOf(s.point), at = Arr(s.point.position) });
                    continue;
                }
                Bounds b; string kind;
                if (c is Collider col && col.enabled && !col.isTrigger) { b = col.bounds; kind = "collider"; }
                else if (c is MeshRenderer r && r.enabled) { b = r.bounds; kind = "renderer"; }
                else continue;
                if (b.center.x > -100 || b.size.x > 90 || b.size.z > 90 || Skip(c.transform)) continue;
                solids.Add(new { kind, path = PathOf(c.transform), min = Arr(b.min), max = Arr(b.max) });
            }
            File.WriteAllText(Source + "survey.json", JsonConvert.SerializeObject(new { utc = DateTime.UtcNow.ToString("O"), markers, solids }));
            Log($"survey: {markers.Count} markers, {solids.Count} solids");
        }

        // ------------------------------------------------------------------ verify
        static bool Verify()
        {
            var scene = Open();
            Physics.SyncTransforms();
            var problems = new List<string>();
            var stats = new Dictionary<string, object>();
            var root = Root(scene, "Outer Berms/" + RootName);
            var layout = Layout();
            void Need(bool ok, string what) { if (!ok) problems.Add(what); }
            Need(root && root.gameObject.activeSelf, "root missing or off");
            var e = One<Expedition>();
            Need(e && e.enabled && e.combat && e.GetComponent<GameSession>(), "Expedition not wired");
            var hud = One<BurnHud>();
            Need(hud && hud.enabled && hud.session && hud.inspect && hud.GetComponent<UIDocument>(), "BurnHud not wired");
            var city = AssetDatabase.LoadAssetAtPath<CityCatalog>(A + "Data/CityCatalog.asset");
            var craft = AssetDatabase.LoadAssetAtPath<CraftingCatalog>(A + "Data/Crafting/WardCrafting.asset");
            if (root)
            {
                foreach (var t in Tree(root))
                {
                    if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject) > 0) problems.Add("missing script on " + t.name);
                    if (PrefabUtility.IsPrefabAssetMissing(t.gameObject)) problems.Add("missing prefab " + t.name);
                    var r = t.GetComponent<MeshRenderer>();
                    if (!r || !r.enabled) continue;
                    foreach (var m in r.sharedMaterials)
                    {
                        var path = m ? AssetDatabase.GetAssetPath(m) : "";
                        if (!m || path.EndsWith(".glb", StringComparison.OrdinalIgnoreCase)) { problems.Add("unmapped material on " + t.parent?.name + "/" + t.name); break; }
                    }
                }
                foreach (var data in layout["zones"])
                {
                    var id = S(data["id"]);
                    var z = root.GetComponentsInChildren<BurnZone>(true).FirstOrDefault(x => x.id == id);
                    if (!z) { problems.Add("zone missing: " + id); continue; }
                    Need(z.hazards.Length == data["hazards"].Count(), id + ": hazard count");
                    Need(z.salvage.Length == data["salvage"].Count(), id + ": salvage count");
                    Need(z.post, id + ": post missing");
                    Need(z.grade && z.ashField && z.wind && z.wind.clip, id + ": atmosphere incomplete");
                    Need(z.responderPrefabs.Length == data["responders"]["pool"].Count(), id + ": responder prefabs");
                    foreach (var x in z.encounters) foreach (var s in x.spawns) Need(s.prefab && s.point, $"{id}: {x.displayName} spawn unbound");
                    foreach (var h in z.hazards)
                    {
                        if (h.Unstable) Need(h.soundModel && h.weakModel && h.failingModel && h.fallenModel && h.standingColliders.Length > 0 && h.failingFx.Length > 0, h.id + ": unstable incomplete");
                        if (h.Cycles) Need(h.liveFx.Length > 0 && h.tellFx.Length > 0, h.id + ": cycle effects missing");
                        if (h.kind == BurnHazardKind.Fire) Need(h.liveFx.Length > 0, h.id + ": fire effect missing");
                    }
                    foreach (var s in z.salvage)
                    {
                        Need(s.work && s.spent, s.id + ": model incomplete");
                        if (!string.IsNullOrEmpty(s.pieceItem)) Need(s.piecePrefab && city.items.Any(i => i.id == s.pieceItem), s.id + ": piece unbound");
                        else Need(craft.lootTables.Any(t => t.id == s.lootTable), s.id + ": loot table missing");
                        var p = s.transform.position; bool reach = false;
                        for (float r = .6f; r <= 2.05f && !reach; r += .35f)
                            for (int i = 0; i < 16 && !reach; i++)
                            {
                                float a = i * Mathf.PI / 8; var q = p + new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
                                reach = Footing(q, out var y) && Vector3.Distance(new Vector3(q.x, y, q.z), p) <= 2.2f;
                            }
                        Need(reach, s.id + ": nowhere to stand within reach");
                    }
                    // every route takes a 1.8 m body
                    foreach (JProperty route in data["routes"])
                    {
                        var pts = route.Value["points"].ToList();
                        string blocked = null;
                        for (int i = 0; i + 1 < pts.Count && blocked == null; i++)
                        {
                            Vector3 a = World(data, pts[i], 0), b = World(data, pts[i + 1], 0);
                            int n = Mathf.CeilToInt(Vector3.Distance(a, b) / .4f);
                            for (int k = 0; k <= n && blocked == null; k++)
                            {
                                var p = Vector3.Lerp(a, b, k / (float)n); p.y = Ground(new Vector2(p.x, p.z), F(data["ground"]));
                                foreach (var col in Physics.OverlapCapsule(p + Vector3.up * .85f, p + Vector3.up * 1.45f, .34f, ~(1 << 8), QueryTriggerInteraction.Ignore))
                                    if (!IsGround(col)) { blocked = $"{id}: route {route.Name} blocked at ({p.x:F1}, {p.z:F1}) by {col.name}"; break; }
                            }
                        }
                        if (blocked != null) problems.Add(blocked);
                    }
                    Catwalk(data, z, problems);
                    long tris0 = 0;
                    foreach (var lg in z.GetComponentsInChildren<LODGroup>(true))
                        foreach (var r in lg.GetLODs()[0].renderers)
                        {
                            var f = r ? r.GetComponent<MeshFilter>() : null;
                            if (!f || !f.sharedMesh) continue;
                            for (int s = 0; s < f.sharedMesh.subMeshCount; s++) tris0 += f.sharedMesh.GetIndexCount(s) / 3;
                        }
                    stats[id] = new
                    {
                        structureLod0Triangles = tris0,
                        renderers = z.GetComponentsInChildren<MeshRenderer>(true).Count(r => r.enabled),
                        colliders = z.GetComponentsInChildren<Collider>(true).Length,
                        particleSystems = z.GetComponentsInChildren<ParticleSystem>(true).Length,
                        lights = z.GetComponentsInChildren<Light>(true).Length,
                    };
                    Need(z.GetComponentsInChildren<Light>(true).Length <= 2, id + ": more than two lights");
                }
            }
            foreach (var type in new[] { "BurnFxBuilder20261122", "BurnActorsBuilder20261122" })
            {
                var check = typeof(BurnZonesPass20261122).Assembly.GetType("AthenHill.Editor." + type)?.GetMethod("Verify", BindingFlags.Public | BindingFlags.Static);
                if (check == null) { problems.Add(type + ".Verify missing"); continue; }
                var text = check.Invoke(null, null) as string;
                if (!string.IsNullOrWhiteSpace(text) && !text.TrimStart().StartsWith("OK", StringComparison.OrdinalIgnoreCase) && !text.TrimStart().StartsWith("PASS", StringComparison.OrdinalIgnoreCase)) problems.Add(type + ": " + text.Trim());
            }
            var marks = One<AthenDebugBridge>();
            if (marks && marks.landmarks)
                foreach (Transform t in marks.landmarks)
                {
                    if (!t.name.StartsWith(LandmarkPrefix, StringComparison.Ordinal)) continue;
                    var at = t.position;
                    float under = Ground(new Vector2(at.x, at.z), float.MinValue);
                    Need(under > float.MinValue && at.y >= under - .02f, $"{t.name}: under the ground ({at.y:0.00} < {under:0.00})");
                    Need(Physics.Raycast(at + Vector3.up * .6f, Vector3.down, 2.2f, ~(1 << 8), QueryTriggerInteraction.Ignore), t.name + ": nothing to stand on");
                }
            var ground = AssetDatabase.LoadAssetAtPath<Material>(GroundMat);
            Need(ground && ground.HasProperty("_BurnStrength") && ground.GetFloat("_BurnStrength") > .5f, "ground burn masks off");
            foreach (var m in Missing) problems.Add("missing at install: " + m);

            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(new { utc = DateTime.UtcNow.ToString("O"), passed = problems.Count == 0, problems, stats }, Formatting.Indented));
            Log($"verify {(problems.Count == 0 ? "PASS" : "FAIL")}: {problems.Count} problems");
            foreach (var p in problems.Take(60)) Log("  " + p);
            return problems.Count == 0;
        }

        /// A player-sized controller walks the ramp, the sound span and the island, then must not cross once it has fallen.
        static void Catwalk(JToken data, BurnZone zone, List<string> problems)
        {
            var g = data["gantry"];
            var span = zone.hazards.FirstOrDefault(h => h.kind == BurnHazardKind.Span);
            var source = zone.player ? zone.player.GetComponent<CharacterController>() : null;
            if (g == null || !span || !source) { problems.Add(zone.id + ": catwalk not bound"); return; }
            bool playerWasOn = source.enabled;
            source.enabled = false;
            var go = new GameObject("__catwalk probe") { hideFlags = HideFlags.DontSave };
            try
            {
                var xz = Centre(data); float z = xz.y + F(g["z"]);
                float start = xz.x + F(g["ramp"][0]) - 1.2f, end = xz.x + (F(g["island"][0]) + F(g["island"][1])) * .5f;
                var cc = go.AddComponent<CharacterController>();
                cc.height = source.height; cc.radius = source.radius; cc.center = source.center;
                cc.slopeLimit = source.slopeLimit; cc.stepOffset = source.stepOffset; cc.skinWidth = source.skinWidth;
                Vector3 Walk()
                {
                    cc.enabled = false;
                    go.transform.position = new Vector3(start, Ground(new Vector2(start, z), zone.transform.position.y) + .06f, z);
                    Physics.SyncTransforms(); cc.enabled = true;
                    for (int i = 0; i < 1400 && go.transform.position.x < end; i++)
                    {
                        var p = go.transform.position;
                        cc.Move(new Vector3(.035f, -.06f, Mathf.Clamp(z - p.z, -.02f, .02f)));
                    }
                    return go.transform.position;
                }
                var over = Walk();
                if (over.x < end - .2f || Mathf.Abs(over.y - span.transform.position.y) > .7f)
                    problems.Add($"{zone.id}: catwalk does not carry a player to the island (reached {over})");
                foreach (var c in span.standingColliders) c.enabled = false;
                Physics.SyncTransforms();
                var fell = Walk();
                foreach (var c in span.standingColliders) c.enabled = true;
                Physics.SyncTransforms();
                if (fell.x >= end - .2f && Mathf.Abs(fell.y - span.transform.position.y) < .7f)
                    problems.Add(zone.id + ": island reachable with the span down");
            }
            finally { Object.DestroyImmediate(go); source.enabled = playerWasOn; }
        }
    }
}
