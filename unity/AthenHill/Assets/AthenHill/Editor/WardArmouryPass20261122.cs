using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace AthenHill.Editor
{
    /// <summary>
    /// 22 November 2026: Repairs opens as Torr's walk-in armoury (armour crafting phase 1, art/armour_crafting_20261122/
    /// PLAN.md section 3; run order and risks in repairs/INSTALL.md). Modelled on SalvageShopPass.
    ///
    /// Geometry: art/armour_crafting_20261122/repairs/author_staged.py writes repairs/staged/. Steps:
    ///  models    copies the staged models and record over Art/WardShops/Models (same paths, so same GUIDs) and patches
    ///            Prefabs/WardShops/Repairs.prefab in place: slots re-mapped by material name with the night facade's
    ///            substitutions kept, LOD renderer lists rebuilt, interior renderers unshadowed on light layer 7,
    ///            walk-in colliders from the record.
    ///  install   scene root "Repairs armoury interior" (re-runnable: replaces itself): InteriorLighting with the bay
    ///            portal, three pendants and the forge light, reflection probe, an inert station_armour_bench marker,
    ///            review cameras and landmarks. Moves npc_torr and the seven review cameras framed on that colonist,
    ///            moves the cart under repair out of the bay approach, retires sand runs lying in the opening.
    ///  verify    saved-scene checks, walk paths and a triangle test of the opening -> evidence .../repairs/verify.json.
    ///  rollback  scene only, from state.json. install.sh puts the files back first.
    ///
    /// state.json holds what the first run found, so a re-run never takes its own output for the original.
    /// Batch: -executeMethod AthenHill.Editor.WardArmouryPass20261122.RunBatch --steps models,install,verify -nographics.
    /// </summary>
    public static class WardArmouryPass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Work = "../../art/armour_crafting_20261122/repairs/";
        const string Staged = Work + "staged/";
        const string StatePath = Work + "unity/state.json";
        const string Evidence = "../evidence/armour_crafting/20261122/repairs/";
        const string ModelDir = "Assets/AthenHill/Art/WardShops/Models/";
        const string PrefabPath = "Assets/AthenHill/Prefabs/WardShops/Repairs.prefab";
        const string EmberPath = "Assets/AthenHill/Art/WardShops/Materials/WS_Ember.mat";
        // the stone room next door in all but name: same size, stone, deck and pendants (no graphics bake in this pass)
        const string ReflectionPath = "Assets/AthenHill/Art/SalvageShop/SalvageInteriorReflection.exr";
        const string ShopPath = "Ward shops (north avenue)/Repairs";
        const string TorrPath = "Colonists/npc_torr";
        const string CartPath = "Ward street dressing/Repairs frontage: cart under repair";
        const string DriftPath = "Ward wall-foot drifts/Repairs";
        public const string RootName = "Repairs armoury interior";
        public const string StationId = "station_armour_bench";
        public const uint InteriorLayer = 1u << 7;
        const float Floor = .5f;
        const int NotPlayer = ~(1 << 8);

        static readonly string[] Files = { "Repairs_LOD0.glb", "Repairs_LOD1.glb", "repairs.json" };
        // the closed shop of 30 September
        static readonly Dictionary<string, string> Baseline = new Dictionary<string, string>
        {
            ["Repairs_LOD0.glb"] = "cf7eb56efed59ba23692628499e88667dd64735bbb61d6cd10fda8766af8bf2b",
            ["Repairs_LOD1.glb"] = "a4634e6a3875e3510c8d4443d1fc8dfbe052fc01b80e4906415cec9ca66fac08",
            ["repairs.json"] = "e6309cc69e8c177fcc301aabafba0d3a29991e63977362ca670c3518bf244d53",
        };

        static readonly Vector3 ShopPosition = new Vector3(18.1f, 0, 9f);
        static readonly Vector3 TorrBefore = new Vector3(9f, .25f, -12f);

        // review cameras that frame Torr: they move with the colonist
        static readonly string[] TorrCameras =
        {
            "cam_arms_torr", "cam_arms_talk_torr", "cam_npcs_torr_face", "cam_npcs_torr_body",
            "cam_night_torr_talk", "cam_motion_npc_torr_close", "cam_motion_npc_torr_full",
        };

        // the same numbers as unity/patch_street_layout.py and the decal layout.py derives from them
        static readonly (string name, Vector3 from, Vector3 to, float yaw)[] CartMoves =
        {
            ("handcart", new Vector3(15.5f, .5f, 7.2f), new Vector3(15.58f, .5f, 5.53f), 0),
            ("toolbox", new Vector3(15.25f, .5f, 5.75f), new Vector3(16.76f, .5f, 5.4f), 4),
            ("rim_b", new Vector3(16.3f, .5f, 6.4f), new Vector3(17.2f, .5f, 5.38f), -86),
        };
        static readonly Vector3 GrimeTo = new Vector3(16.001f, .75f, 5.53f);
        static readonly Vector3 GrimeSize = new Vector3(3.24f, 1.45f, .5f);

        // shop-local metres: x along the facade, +z out to the avenue; y is absolute
        static readonly (string name, Vector3 pos, Vector3 target, float fov)[] Cameras =
        {
            ("cam_armoury_bay", new Vector3(-1.1f, 2.12f, 3.2f), new Vector3(-1.1f, 1.6f, -5f), 60),
            ("cam_armoury_forge", new Vector3(1f, 2.12f, -3.6f), new Vector3(-3.1f, 1.4f, -1.9f), 60),
            ("cam_armoury_bench", new Vector3(-1.6f, 2.12f, -2.5f), new Vector3(.3f, 1.3f, -6.2f), 60),
            ("cam_armoury_plates", new Vector3(-2.1f, 2.12f, -3.2f), new Vector3(3.3f, 1.6f, -3.9f), 60),
            ("cam_armoury_torr", new Vector3(-.2f, 2.12f, -4f), new Vector3(-.6f, 1.85f, -6.15f), 45),
            ("cam_armoury_inside_out", new Vector3(1f, 2.12f, -5.1f), new Vector3(-1.3f, 1.7f, 0), 60),
        };

        // porch -> bay -> bench front, then across to the fitting stand
        static readonly Vector3[] WalkPath =
        {
            new Vector3(-1.35f, 0, 3f), new Vector3(-1.35f, 0, 1.4f), new Vector3(-1.35f, 0, .6f), new Vector3(-1.35f, 0, -.6f),
            new Vector3(-1f, 0, -2.4f), new Vector3(-.6f, 0, -4.35f), new Vector3(.9f, 0, -4f), new Vector3(1.5f, 0, -5.1f),
        };

        // ------------------------------------------------------------------ helpers
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
        static Vector3 V3(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);
        static Quaternion Q(JToken t) => new Quaternion((float)t[0], (float)t[1], (float)t[2], (float)t[3]);
        static JArray J(Vector3 v) => new JArray(v.x, v.y, v.z);
        static JObject Pose(Transform t) => new JObject { ["pos"] = J(t.position), ["rot"] = new JArray(t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w) };
        static void SetPose(Transform t, JToken pose) => t.SetPositionAndRotation(V3(pose["pos"]), Q(pose["rot"]));
        static bool Near(Vector3 a, Vector3 b) => (a - b).sqrMagnitude < .02f * .02f;
        static JObject Record(string dir) => JObject.Parse(File.ReadAllText(dir + "repairs.json"));
        static JObject LoadState() => File.Exists(StatePath) ? JObject.Parse(File.ReadAllText(StatePath)) : new JObject();
        static void SaveState(JObject state)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(StatePath));
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
        }
        static string Sha(string path)
        {
            using (var sha = SHA256.Create())
            using (var f = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        }
        static Transform Find(Scene scene, string path)
        {
            var parts = path.Split('/');
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            if (!root) return null;
            var t = root.transform;
            for (int i = 1; i < parts.Length && t; i++) t = t.Find(parts[i]);
            return t;
        }
        static Transform Need(Scene scene, string path) => Find(scene, path) ?? throw new Exception("refused: scene has no " + path);
        static IEnumerable<Transform> All(Scene scene) => scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Transform>(true));
        static void Moved(UnityEngine.Object o)
        {
            EditorUtility.SetDirty(o);
            if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o);
        }
        static Vector3 TorrTarget(Transform shop, JToken interior) => shop.TransformPoint(V3(interior["torr"]));

        /// A world box round the bay's opening: what must hold nothing but the shop's own parts.
        static Bounds Opening(Transform shop, JToken interior)
        {
            var x = interior["bay"]["x"];
            var a = shop.TransformPoint(new Vector3((float)x[0] + .15f, Floor + .07f, -.3f));
            var b = shop.TransformPoint(new Vector3((float)x[1] - .15f, 3f, .6f));
            var box = new Bounds(a, Vector3.zero); box.Encapsulate(b);
            return box;
        }

        // ------------------------------------------------------------------ refusals
        /// Everything that is checked before anything is written. Throws on a state this pass does not know.
        static void Preflight(Scene scene, JObject state)
        {
            var bad = new List<string>();
            var installed = state["installed"] as JObject;
            foreach (var f in Files)
            {
                if (!File.Exists(Staged + f)) { bad.Add("staged " + f + " missing: run author_staged.py"); continue; }
                string live = Sha(ModelDir + f);
                if (live != Baseline[f] && live != Sha(Staged + f) && (installed == null || live != (string)installed[f]))
                    bad.Add(f + " was changed by someone else (" + live.Substring(0, 8) + ")");
                if (live != Baseline[f] && state["swaps"] == null) bad.Add(f + " is already replaced but state.json is missing");
            }
            if (bad.Count > 0) throw new Exception("refused: " + string.Join("; ", bad));

            var interior = Record(Staged)["interior"] ?? throw new Exception("refused: staged record has no interior");
            var shop = Need(scene, ShopPath);
            if (!Near(shop.position, ShopPosition) || Quaternion.Angle(shop.rotation, Quaternion.Euler(0, -90, 0)) > .1f) bad.Add("the Repairs instance has moved");
            if (PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(shop.gameObject) != PrefabPath) bad.Add("Repairs is not an instance of " + PrefabPath);

            var torr = Need(scene, TorrPath);
            var agent = torr.GetComponent<NpcAgent>();
            if (!agent || !agent.definition || agent.definition.id != "npc_torr" || !agent.actor) bad.Add("npc_torr has no agent, definition or actor");
            var known = state["scene"];
            bool original = Near(torr.position, TorrBefore);
            bool moved = known != null && (Near(torr.position, TorrTarget(shop, interior)) || (known["torrTo"] != null && Near(torr.position, V3(known["torrTo"]))));
            if (!original && !moved) bad.Add("npc_torr is at neither end of the move: " + torr.position);

            var cart = Need(scene, CartPath);
            foreach (var m in CartMoves)
            {
                var t = cart.Find(m.name);
                if (!t) bad.Add("cart group has no " + m.name);
                else if (!Near(t.position, m.from) && !(known != null && Near(t.position, m.to))) bad.Add(m.name + " was moved by someone else: " + t.position);
            }
            var grime = cart.Find("Ground grime");
            if (!grime || !grime.GetComponent<DecalProjector>()) bad.Add("cart group has no Ground grime decal");

            var all = All(scene).ToArray();
            foreach (var name in TorrCameras)
            {
                int n = all.Count(t => t.name == name && t.GetComponent<Camera>());
                if (n != 1) bad.Add($"{name}: {n} cameras");
            }
            if (known == null && scene.GetRootGameObjects().Any(g => g.name == RootName)) bad.Add("the interior root exists but state.json does not record it");
            if (!scene.GetRootGameObjects().Any(g => g.name == "Landmarks")) bad.Add("no Landmarks root");
            if (bad.Count > 0) throw new Exception("refused: " + string.Join("; ", bad));
        }

        // ------------------------------------------------------------------ materials
        static Material Ember()
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(EmberPath);
            if (m) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit")) { name = "WS_Ember" };
            m.SetColor("_BaseColor", new Color(.22f, .05f, .02f));
            m.SetFloat("_Smoothness", .15f);
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", new Color(1f, .17f, .025f) * 3.2f);
            // URP drops _EMISSION on save without a GI flag (ward render notes)
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            AssetDatabase.CreateAsset(m, EmberPath);
            return m;
        }

        static string SlotName(Material m) => System.Text.RegularExpressions.Regex.Replace(m.name.Replace(" (Instance)", ""), @"\.\d+$", "");

        /// The night facade's substitutions, read slot by slot against the closed model before it is replaced.
        /// Salvage's set difference cannot be used: the open shop's metal drops a material (VH_Brass, the padlock),
        /// which that method would carry onto another slot.
        static JObject CaptureSwaps()
        {
            var all = new JObject();
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                foreach (int lod in new[] { 0, 1 })
                {
                    string path = ModelDir + $"Repairs_LOD{lod}.glb";
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(path) ?? throw new Exception("refused: cannot load " + path);
                    var lodRoot = root.transform.Find("LOD" + lod) ?? throw new Exception("refused: prefab has no LOD" + lod);
                    var sources = model.GetComponentsInChildren<Renderer>(true);
                    foreach (var r in lodRoot.GetComponentsInChildren<Renderer>(true))
                    {
                        var src = sources.FirstOrDefault(x => x.name == r.name);
                        if (!src) continue;
                        Material[] was = src.sharedMaterials, now = r.sharedMaterials;
                        if (was.Length != now.Length) throw new Exception("refused: slot count differs on " + r.name);
                        var swaps = new JObject();
                        for (int i = 0; i < was.Length; i++)
                        {
                            if (!was[i] || !now[i] || SlotName(now[i]) == SlotName(was[i])) continue;
                            string asset = AssetDatabase.GetAssetPath(now[i]);
                            if (asset != path) swaps[SlotName(was[i])] = asset;
                        }
                        if (swaps.Count > 0) all[r.name] = swaps;
                    }
                }
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            return all;
        }

        // ------------------------------------------------------------------ models + prefab patch
        public static string Models()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var state = LoadState();
            Preflight(scene, state);
            if (state["swaps"] == null) state["swaps"] = CaptureSwaps();
            var installed = new JObject();
            foreach (var f in Files) installed[f] = Sha(Staged + f);
            state["installed"] = installed;
            SaveState(state);

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);     // no instance open during the patch
            var mats = WardShopsPass.BuildMaterials(false);
            foreach (var kv in SalvageShopPass.Materials()) mats[kv.Key] = kv.Value;
            mats["WS_Ember"] = Ember();

            foreach (var f in Files)
            {
                File.Copy(Staged + f, ModelDir + f, true);
                AssetDatabase.ImportAsset(ModelDir + f, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
            }
            var rec = Record(ModelDir);
            int interior = 0, kept = 0;
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                var group = root.GetComponent<LODGroup>() ?? throw new Exception("prefab has no LODGroup");
                var levels = group.GetLODs();
                if (levels.Length != 2) throw new Exception("prefab has " + levels.Length + " LODs, expected 2");
                var unmapped = new List<string>();
                for (int lod = 0; lod < 2; lod++)
                {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelDir + $"Repairs_LOD{lod}.glb") ?? throw new Exception("LOD" + lod + " did not import");
                    var lodRoot = root.transform.Find("LOD" + lod);
                    var sources = model.GetComponentsInChildren<Renderer>(true);
                    var rs = new List<Renderer>();
                    foreach (var r in lodRoot.GetComponentsInChildren<Renderer>(true))
                    {
                        var src = sources.FirstOrDefault(x => x.name == r.name) ?? throw new Exception("no source for " + r.name);
                        var swaps = state["swaps"][r.name] as JObject;
                        var slots = src.sharedMaterials.Select(m =>
                        {
                            if (!m) { unmapped.Add(r.name + ": empty slot"); return null; }
                            string name = SlotName(m);
                            if (swaps != null && swaps[name] != null)
                            {
                                var later = AssetDatabase.LoadAssetAtPath<Material>((string)swaps[name]);
                                if (later) { kept++; return later; }
                            }
                            if (mats.TryGetValue(name, out var mapped)) return mapped;
                            unmapped.Add(r.name + ": " + name);
                            return null;
                        }).ToArray();
                        r.sharedMaterials = slots;
                        if (r.name.Contains("_Interior"))
                        {
                            interior++;
                            r.shadowCastingMode = ShadowCastingMode.Off;
                            r.renderingLayerMask |= InteriorLayer;
                            r.receiveShadows = true;
                            if (r is MeshRenderer mr) { mr.motionVectorGenerationMode = MotionVectorGenerationMode.Camera; mr.receiveGI = ReceiveGI.LightProbes; }
                            GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.OccludeeStatic | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic);
                        }
                        rs.Add(r);
                    }
                    if (rs.Count != sources.Length) throw new Exception($"LOD{lod}: prefab has {rs.Count} renderers, model {sources.Length}");
                    levels[lod].renderers = rs.ToArray();       // switch heights stay as the 30 September pass set them
                }
                if (unmapped.Count > 0) throw new Exception("unmapped materials: " + string.Join("; ", unmapped.Distinct()));
                group.SetLODs(levels);
                group.RecalculateBounds();

                var cols = root.transform.Find("Colliders") ?? throw new Exception("prefab has no Colliders");
                foreach (var c in cols.Cast<Transform>().ToArray()) UnityEngine.Object.DestroyImmediate(c.gameObject);
                foreach (var c in rec["colliders"])
                {
                    var go = new GameObject((string)c["name"]); go.transform.SetParent(cols, false);
                    var b = go.AddComponent<BoxCollider>(); b.center = V3(c["center"]); b.size = V3(c["size"]);
                    GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.BatchingStatic);
                }
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            AssetDatabase.SaveAssets();
            return $"prefab patched: interior renderers {interior}, substitutions kept {kept}, colliders {rec["colliders"].Count()}";
        }

        // ------------------------------------------------------------------ install
        static Light Lamp(Transform parent, string name, Vector3 local, Color colour, float intensity, float range, float spotAngle = 0)
        {
            var go = new GameObject(name); go.transform.SetParent(parent, false); go.transform.localPosition = local;
            var l = go.AddComponent<Light>();
            l.type = spotAngle > 0 ? LightType.Spot : LightType.Point;
            l.color = colour; l.intensity = intensity; l.range = range; l.shadows = LightShadows.None;
            if (spotAngle > 0)
            {
                go.transform.localRotation = Quaternion.LookRotation(Vector3.down, Vector3.forward);
                l.spotAngle = spotAngle; l.innerSpotAngle = spotAngle * .55f;
            }
            l.renderingLayerMask = (int)InteriorLayer;
            return l;
        }

        static JObject Snapshot(Scene scene, Transform torr, Transform cart)
        {
            var all = All(scene).ToArray();
            var s = new JObject { ["torr"] = Pose(torr), ["retired"] = new JArray() };
            var cams = new JObject();
            foreach (var name in TorrCameras) cams[name] = Pose(all.Single(t => t.name == name && t.GetComponent<Camera>()));
            s["cameras"] = cams;
            s["cart"] = Pose(cart);
            var items = new JObject();
            foreach (var m in CartMoves) items[m.name] = Pose(cart.Find(m.name));
            items["Ground grime"] = Pose(cart.Find("Ground grime"));
            s["cartItems"] = items;
            s["grimeSize"] = J(cart.Find("Ground grime").GetComponent<DecalProjector>().size);
            return s;
        }

        static void MoveTorr(Scene scene, Transform shop, Transform torr, JToken interior, JObject was)
        {
            var agent = torr.GetComponent<NpcAgent>();
            // the visual may carry its own yaw under the root: turn the root so the body faces out of the bay
            var f = Quaternion.Inverse(torr.rotation) * agent.actor.transform.forward;
            var bodyYaw = Quaternion.Euler(0, Mathf.Atan2(f.x, f.z) * Mathf.Rad2Deg, 0);
            var to = TorrTarget(shop, interior);
            var rot = shop.rotation * Quaternion.Inverse(bodyYaw);
            torr.SetPositionAndRotation(to, rot);
            Moved(torr);
            was["torrTo"] = J(to);
            agent.talkNeedsSight = true;                // the yard is 1.25 m behind this colonist, through the back wall
            Moved(agent);

            // from the recorded poses, so a re-run lands in the same place
            var from = V3(was["torr"]["pos"]);
            var turn = rot * Quaternion.Inverse(Q(was["torr"]["rot"]));
            foreach (var cam in All(scene).Where(t => TorrCameras.Contains(t.name) && t.GetComponent<Camera>()))
            {
                var old = was["cameras"][cam.name];
                cam.SetPositionAndRotation(to + turn * (V3(old["pos"]) - from), turn * Q(old["rot"]));
                Moved(cam);
            }
        }

        static void MoveCart(Transform cart, JObject was)
        {
            var centre = Vector3.zero;
            foreach (var m in CartMoves) centre += m.to / CartMoves.Length;
            cart.position = new Vector3(centre.x, 0, centre.z);     // the group's origin stays at its centre
            Moved(cart);
            foreach (var m in CartMoves)
            {
                var t = cart.Find(m.name);
                t.SetPositionAndRotation(m.to, Quaternion.Euler(0, m.yaw, 0));
                Moved(t);
            }
            var grime = cart.Find("Ground grime");
            grime.SetPositionAndRotation(GrimeTo, Q(was["cartItems"]["Ground grime"]["rot"]));
            var d = grime.GetComponent<DecalProjector>();
            d.size = GrimeSize;
            Moved(grime); Moved(d);
        }

        static int RetireSand(Scene scene, Transform shop, JToken interior, JObject was)
        {
            var drifts = Find(scene, DriftPath);
            if (!drifts) return 0;
            var box = Opening(shop, interior);
            box.Expand(new Vector3(0, .3f, 0));                     // the banks are a few centimetres high
            var list = (JArray)was["retired"];
            int n = 0;
            foreach (var t in drifts.Cast<Transform>().ToArray())
            {
                if (t.name == "Decals" || !t.gameObject.activeSelf) continue;
                if (!t.GetComponentsInChildren<MeshRenderer>(true).Any(r => r.bounds.Intersects(box))) continue;
                list.Add(GlobalObjectId.GetGlobalObjectIdSlow(t.gameObject).ToString());
                t.gameObject.SetActive(false);                      // never deleted
                Moved(t.gameObject);
                n++;
            }
            return n;
        }

        public static string Install()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var state = LoadState();
            Preflight(scene, state);
            foreach (var f in Files)
                if (Sha(ModelDir + f) != Sha(Staged + f)) throw new Exception("refused: run the models step first (" + f + " is not the staged one)");

            var interior = (JObject)Record(ModelDir)["interior"];
            var shop = Need(scene, ShopPath);
            var torr = Need(scene, TorrPath);
            var cart = Need(scene, CartPath);
            var session = UnityEngine.Object.FindAnyObjectByType<GameSession>(FindObjectsInactive.Include) ?? throw new Exception("refused: no GameSession");
            var shell = shop.GetComponentsInChildren<Renderer>(true).Where(r => r.name.Contains("_Interior")).ToList();
            if (shell.Count == 0) throw new Exception("refused: the shop instance has no interior renderers");
            if (state["scene"] == null) state["scene"] = Snapshot(scene, torr, cart);
            var was = (JObject)state["scene"];

            var old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            if (old) UnityEngine.Object.DestroyImmediate(old);
            var root = new GameObject(RootName).transform;
            root.SetPositionAndRotation(shop.position, shop.rotation);

            MoveTorr(scene, shop, torr, interior, was);
            MoveCart(cart, was);
            int retired = RetireSand(scene, shop, interior, was);

            // indoor lights: on day and night, off the Ward lighting clock, switched with the room by InteriorLighting
            var lamps = new GameObject("Lamps").transform; lamps.SetParent(root, false);
            var warm = new Color(1f, .76f, .5f);
            var lights = new List<Light>();
            foreach (var l in interior["lamps"])
            {
                bool bench = ((string)l["name"]).Contains("bench");
                lights.Add(Lamp(lamps, (string)l["name"] + " light", V3(l["pos"]) + Vector3.down * .07f, warm,
                    bench ? 4.6f : 4.2f, bench ? 6.5f : 7.5f, bench ? 135 : 150));
            }
            lights.Add(Lamp(lamps, "Forge light", V3(interior["forge_light"]), new Color(1f, .55f, .27f), .6f, 2.8f));

            var bmin = V3(interior["bounds"][0]);
            var bmax = V3(interior["bounds"][1]);
            var cube = AssetDatabase.LoadAssetAtPath<Cubemap>(ReflectionPath);
            if (cube)
            {
                var probeGo = new GameObject("Interior reflection"); probeGo.transform.SetParent(root, false);
                probeGo.transform.localPosition = (bmin + bmax) / 2;
                var probe = probeGo.AddComponent<ReflectionProbe>();
                probe.mode = ReflectionProbeMode.Custom; probe.customBakedTexture = cube; probe.boxProjection = true;
                // the box is in world axes and the room is turned a quarter, so x and z change places
                probe.size = new Vector3(bmax.z - bmin.z, bmax.y - bmin.y, bmax.x - bmin.x);
                probe.blendDistance = .4f; probe.importance = 2; probe.intensity = .45f;
            }

            var il = root.gameObject.AddComponent<InteriorLighting>();
            il.localBounds = new Bounds((bmin + bmax) / 2, bmax - bmin);
            il.openingDirection = Vector3.forward;
            float x0 = (float)interior["bay"]["x"][0], x1 = (float)interior["bay"]["x"][1], top = (float)interior["bay"]["top"];
            il.openingCorners = new[] { new Vector3(x0, Floor, .05f), new Vector3(x1, Floor, .05f), new Vector3(x1, top, .05f), new Vector3(x0, top, .05f) };
            il.interiorRoots = new[] { torr };                      // room probe, light layer and portal test for Torr
            il.renderers = shell;
            il.lamps = lights.ToArray();
            il.ambientScale = .42f; il.openingLight = .75f;      // the plate wall and the board must read at noon

            // inert until phase 2: inactive object and disabled components, so no prompt and no empty fabricator.
            // Not wired to CraftingSession.fabricator, FieldOrders guidance or Torr's workbench.
            var stationGo = new GameObject("Armour bench station");
            stationGo.SetActive(false);
            stationGo.transform.SetParent(root, false);
            stationGo.transform.localPosition = V3(interior["use"]) + Vector3.up * .9f;
            var prompt = stationGo.AddComponent<WorldInteractable>();
            prompt.prompt = "E · Use the armour bench"; prompt.range = 1.7f; prompt.enabled = false;
            var station = stationGo.AddComponent<CraftingStationMarker>();
            station.stationId = StationId; station.session = session; station.title = "Armour bench";
            station.subtitle = "Torr's armoury at Repairs"; station.enabled = false;

            var landmarks = scene.GetRootGameObjects().First(g => g.name == "Landmarks").transform;
            foreach (var (name, local) in new[] { ("armoury", new Vector3(-1.35f, Floor, 2.2f)), ("armoury_bench", V3(interior["use"])) })
            {
                var t = landmarks.Find(name);
                if (!t) t = new GameObject(name).transform;
                t.SetParent(landmarks, true);
                t.SetPositionAndRotation(shop.TransformPoint(local), shop.rotation * Quaternion.Euler(0, 180, 0));
            }

            var camRoot = new GameObject("Armoury review cameras").transform; camRoot.SetParent(root, false);
            foreach (var (name, pos, target, fov) in Cameras)
            {
                var go = new GameObject(name); go.transform.SetParent(camRoot, false);
                go.transform.localPosition = pos; go.transform.localRotation = Quaternion.LookRotation(target - pos, Vector3.up);
                var cam = go.AddComponent<Camera>(); cam.enabled = false; cam.fieldOfView = fov; cam.nearClipPlane = .05f; cam.farClipPlane = 650;
            }

            SaveState(state);                                       // before the scene, so a saved scene can always be rolled back
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("scene did not save");
            return $"lamps {lights.Count}, interior renderers {shell.Count}, sand runs retired {retired}, torr {torr.position}, probe {(cube ? "Salvage cubemap" : "none")}";
        }

        // ------------------------------------------------------------------ verify
        static bool TouchesBox(MeshFilter mf, Bounds box, List<string> unreadable)
        {
            try
            {
                var v = mf.sharedMesh.vertices;
                var tri = mf.sharedMesh.triangles;
                if (v.Length == 0) { unreadable.Add(PathOf(mf.transform)); return false; }
                var m = mf.transform.localToWorldMatrix;
                var w = new Vector3[v.Length];
                for (int i = 0; i < v.Length; i++) w[i] = m.MultiplyPoint3x4(v[i]);
                for (int i = 0; i + 2 < tri.Length; i += 3)
                {
                    var b = new Bounds(w[tri[i]], Vector3.zero);
                    b.Encapsulate(w[tri[i + 1]]); b.Encapsulate(w[tri[i + 2]]);
                    if (b.Intersects(box)) return true;
                }
            }
            catch (Exception e) { unreadable.Add(PathOf(mf.transform) + ": " + e.Message); }
            return false;
        }

        static List<string> WalkBlocks(Transform shop)
        {
            var blocked = new List<string>();
            for (int i = 0; i < WalkPath.Length; i++)
            {
                var w = shop.TransformPoint(WalkPath[i] + Vector3.up * Floor);
                foreach (var h in Physics.OverlapCapsule(w + Vector3.up * .36f, w + Vector3.up * 1.5f, .3f, NotPlayer, QueryTriggerInteraction.Ignore))
                    blocked.Add($"point {i}: {PathOf(h.transform)}");
                if (i > 0)
                {
                    var a = shop.TransformPoint(WalkPath[i - 1] + Vector3.up * Floor);
                    if (Physics.CapsuleCast(a + Vector3.up * .36f, a + Vector3.up * 1.5f, .28f, (w - a).normalized, out var hit, (w - a).magnitude, NotPlayer, QueryTriggerInteraction.Ignore))
                        blocked.Add($"leg {i - 1}->{i}: {PathOf(hit.transform)}");
                }
                if (!Physics.Raycast(w + Vector3.up * .5f, Vector3.down, out var g, 1f, NotPlayer, QueryTriggerInteraction.Ignore) || Mathf.Abs(g.point.y - w.y) > .06f)
                    blocked.Add($"point {i}: no floor at {w}");
            }
            return blocked;
        }

        /// Standing places outside the walls from which Torr would still answer E.
        static List<string> TalkThroughWalls(Transform shop, Transform torr, float range, int mask)
        {
            var found = new List<string>();
            for (int i = 0; i < 48; i++)
            {
                var dir = Quaternion.Euler(0, i * 7.5f, 0) * Vector3.forward;
                for (float d = .8f; d < range; d += .1f)
                {
                    var flat = torr.position + dir * d;
                    var local = shop.InverseTransformPoint(flat);
                    if (Mathf.Abs(local.x) < 4.15f && local.z > -7.25f) continue;        // inside, or within a body's width of the wall
                    if (!Physics.Raycast(new Vector3(flat.x, 1.2f, flat.z), Vector3.down, out var ground, 2f, NotPlayer, QueryTriggerInteraction.Ignore)) continue;
                    var feet = ground.point;
                    if ((feet - torr.position).magnitude > range) continue;
                    if (Physics.CheckCapsule(feet + Vector3.up * .4f, feet + Vector3.up * 1.5f, .3f, NotPlayer, QueryTriggerInteraction.Ignore)) continue;
                    if (!torr.GetComponent<NpcAgent>().CanBeTalkedTo(feet, null, mask)) continue;
                    found.Add($"({feet.x:0.00}, {feet.y:0.00}, {feet.z:0.00})");
                    break;
                }
            }
            return found;
        }

        public static string Verify()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var problems = new List<string>();
            var open = new List<string>();
            var r = new Dictionary<string, object>();
            void Check(bool ok, string what) { if (!ok) problems.Add(what); }

            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            if (!root) throw new Exception("verify: not installed");
            var interior = Record(ModelDir)["interior"] ?? throw new Exception("verify: live record has no interior");
            var shop = Need(scene, ShopPath);
            var torr = Need(scene, TorrPath);
            var agent = torr.GetComponent<NpcAgent>();
            var session = UnityEngine.Object.FindAnyObjectByType<GameSession>(FindObjectsInactive.Include);
            Physics.SyncTransforms();

            // models
            foreach (var f in Files) Check(File.Exists(Staged + f) && Sha(ModelDir + f) == Sha(Staged + f), f + " is not the staged one");
            var lods = shop.GetComponent<LODGroup>().GetLODs();
            r["lodRenderers"] = lods.Select(l => l.renderers.Length).ToArray();
            for (int i = 0; i < lods.Length; i++)
                Check(lods[i].renderers.Any(x => x && x.name.Contains("_Interior")), "no interior renderers in LOD" + i);
            var renderers = shop.GetComponentsInChildren<Renderer>(true);
            var noMat = renderers.Where(x => x.sharedMaterials.Any(m => !m || AssetDatabase.GetAssetPath(m).EndsWith(".glb"))).Select(x => PathOf(x.transform)).ToArray();
            r["unmappedRenderers"] = noMat;
            Check(noMat.Length == 0, "empty or importer materials on the shop");
            var ember = AssetDatabase.LoadAssetAtPath<Material>(EmberPath);
            Check(ember && ember.IsKeywordEnabled("_EMISSION"), "WS_Ember is not emissive");
            var want = Record(ModelDir)["colliders"].Select(c => (string)c["name"]).OrderBy(x => x).ToArray();
            var have = shop.Find("Colliders").Cast<Transform>().Select(t => t.name).OrderBy(x => x).ToArray();
            Check(want.SequenceEqual(have), "colliders differ from the record");

            // lighting
            var il = root.GetComponent<InteriorLighting>();
            Check(il && il.lamps.Length == 4 && il.lamps.All(l => l && l.shadows == LightShadows.None), "four unshadowed interior lamps");
            Check(il && il.openingCorners.Length == 4 && il.renderers.Count > 0 && il.interiorRoots.Contains(torr), "portal, shell list or Torr's interior lighting");
            var circuit = UnityEngine.Object.FindAnyObjectByType<CityLightCircuit>(FindObjectsInactive.Include);
            Check(!circuit || !circuit.practicalLights.Any(l => l && l.transform.IsChildOf(root.transform)), "interior lamp on the lighting clock");

            // Torr
            Check(Near(torr.position, TorrTarget(shop, interior)), "Torr is not at the record's point");
            Check(agent && session.npcs.Contains(agent) && agent.countsForCityVisit && !agent.workbench, "Torr's session wiring changed");
            Check(session.npcs.Count(n => n && n.countsForCityVisit) == 4, "the city visit no longer has four colonists");
            if (agent && agent.actor)
                Check(Vector3.Angle(Vector3.ProjectOnPlane(agent.actor.transform.forward, Vector3.up), shop.forward) < 2, "Torr does not face the bay");
            var use = shop.TransformPoint(V3(interior["use"]));
            Check(Vector3.Distance(use, torr.position) <= session.interactionRange, "Torr cannot be reached across the bench");
            foreach (var n in session.npcs.Where(n => n && n != agent))
                Check(Vector3.Distance(n.transform.position, use) > session.interactionRange, n.name + " answers at the armour bench");
            Check(agent.talkNeedsSight, "Torr does not need sight to be talked to");
            Check(session.npcs.Where(n => n && n != agent).All(n => !n.talkNeedsSight), "another colonist's talk rule changed");
            var through = TalkThroughWalls(shop, torr, session.interactionRange, session.TalkSightMask);
            r["talkThroughWalls"] = through;
            if (through.Count > 0) problems.Add($"Torr answers E from {through.Count} places outside the walls: {through[0]}");
            foreach (var off in new[] { Vector3.zero, shop.right * .7f, -shop.right * .7f })
                Check(agent.CanBeTalkedTo(use + off, session.player ? session.player.transform : null, session.TalkSightMask), "Torr is out of sight from the bench front at " + (use + off));

            // station
            var stations = All(scene).Select(t => t.GetComponent<CraftingStationMarker>()).Where(m => m).ToArray();
            var mine = stations.Where(m => m.stationId == StationId).ToArray();
            // phase 1 left the station inert; phase 3 step 3 (ArmourBenchInstall20261123) makes it live as Torr's workbench.
            // Either way it never offers its own E prompt (Torr's talk range covers the bench front).
            bool live = mine.Length == 1 && mine[0].enabled && mine[0].gameObject.activeInHierarchy && agent && agent.workbench == mine[0];
            Check(mine.Length == 1 && (live || !mine[0].enabled && !mine[0].gameObject.activeSelf) && !mine[0].GetComponent<WorldInteractable>().enabled, "armour station is neither inert nor Torr's live workbench, or has its own prompt");
            Check(stations.Count(m => m.enabled && m.gameObject.activeInHierarchy && m.stationId != StationId) == 1, "Brann's bench is no longer the only other live station");
            var crafting = AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
            Check(live || !crafting.recipes.Any(x => x.stationId == StationId), "a recipe names the armour station while it is still inert");

            // ways in
            var blocked = WalkBlocks(shop);
            r["pathBlocked"] = blocked; problems.AddRange(blocked);
            var box = Opening(shop, interior);
            var unreadable = new List<string>();
            var inBay = All(scene)
                .Where(t => !t.IsChildOf(shop) && !t.IsChildOf(torr) && !t.IsChildOf(root.transform))
                .Select(t => t.GetComponent<MeshFilter>())
                .Where(mf => mf && mf.sharedMesh)
                .Where(mf =>
                {
                    var mr = mf.GetComponent<MeshRenderer>();
                    return mr && mr.enabled && mr.gameObject.activeInHierarchy && mr.shadowCastingMode != ShadowCastingMode.ShadowsOnly
                        && mr.bounds.Intersects(box) && TouchesBox(mf, box, unreadable);
                })
                .Select(mf => PathOf(mf.transform)).ToArray();
            r["geometryInOpening"] = inBay; r["unreadableMeshes"] = unreadable;
            foreach (var p in inBay) problems.Add("in the opening: " + p);
            if (unreadable.Count > 0) open.Add($"{unreadable.Count} meshes over the bay could not be read");

            // cart
            var cart = Need(scene, CartPath);
            foreach (var m in CartMoves)
            {
                var t = cart.Find(m.name);
                Check(t && Near(t.position, m.to), m.name + " has not moved");
                if (!t) continue;
                foreach (var w in All(scene).Select(x => x.GetComponent<AmbientWalker>()).Where(w => w && w.waypoints != null))
                {
                    var pts = w.waypoints.Where(p => p).Select(p => p.position).ToArray();
                    for (int i = 0; i < pts.Length; i++)
                        if (HandleUtility.DistancePointLine(new Vector3(m.to.x, 0, m.to.z), Flat(pts[i]), Flat(pts[(i + 1) % pts.Length])) < 1.2f)
                            problems.Add($"{m.name} is on {w.name}'s route");
                }
            }
            r["cameras"] = root.GetComponentsInChildren<Camera>(true).Select(c => c.name).ToArray();
            Check(((string[])r["cameras"]).Length == Cameras.Length, "review cameras");

            r["problems"] = problems; r["open"] = open;
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(r, Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify problems: " + string.Join(" | ", problems.Take(14)));
            return "verify ok" + (open.Count > 0 ? "; OPEN: " + string.Join(" | ", open) : "");
        }
        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);

        // ------------------------------------------------------------------ rollback
        public static string Rollback()
        {
            var state = LoadState();
            foreach (var f in Files)
            {
                if (Sha(ModelDir + f) != Baseline[f]) throw new Exception("refused: put the closed shop's files back first (install.sh rollback): " + f);
                AssetDatabase.ImportAsset(ModelDir + f, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
            }
            AssetDatabase.ImportAsset(PrefabPath, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            if (!(state["scene"] is JObject was))
            {
                if (root) throw new Exception("refused: the interior is installed but state.json has no scene record; restore the scene backup");
                return "files only: the scene was never installed";
            }
            if (root) UnityEngine.Object.DestroyImmediate(root);

            var torr = Need(scene, TorrPath);
            SetPose(torr, was["torr"]); Moved(torr);
            var agent = torr.GetComponent<NpcAgent>();
            agent.talkNeedsSight = false; Moved(agent);
            foreach (var cam in All(scene).Where(t => TorrCameras.Contains(t.name) && t.GetComponent<Camera>()))
            {
                SetPose(cam, was["cameras"][cam.name]); Moved(cam);
            }
            var cart = Need(scene, CartPath);
            SetPose(cart, was["cart"]); Moved(cart);
            foreach (var kv in (JObject)was["cartItems"])
            {
                var t = cart.Find(kv.Key);
                if (t) { SetPose(t, kv.Value); Moved(t); }
            }
            var grime = cart.Find("Ground grime").GetComponent<DecalProjector>();
            grime.size = V3(was["grimeSize"]); Moved(grime);
            int back = 0;
            foreach (var id in was["retired"])
            {
                if (!GlobalObjectId.TryParse((string)id, out var gid)) continue;
                if (GlobalObjectId.GlobalObjectIdentifierToObjectSlow(gid) is GameObject go) { go.SetActive(true); Moved(go); back++; }
            }
            var landmarks = scene.GetRootGameObjects().First(g => g.name == "Landmarks").transform;
            foreach (var name in new[] { "armoury", "armoury_bench" })
            {
                var t = landmarks.Find(name);
                if (t) UnityEngine.Object.DestroyImmediate(t.gameObject);
            }
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("scene did not save");
            return $"scene restored, sand runs back {back}; state.json kept";
        }

        /// -executeMethod AthenHill.Editor.WardArmouryPass20261122.RunBatch --steps models,install,verify | rollback
        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "--steps");
            var steps = (at >= 0 && at + 1 < args.Length ? args[at + 1] : "verify").Split(',');
            try
            {
                foreach (var step in steps)
                {
                    string result = step switch
                    {
                        "models" => Models(),
                        "install" => Install(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + step),
                    };
                    Debug.Log("WardArmouryPass20261122 " + step + ": " + result);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e)
            {
                Debug.Log("WardArmouryPass20261122 FAILED: " + e.Message);
                Debug.LogException(e);
                EditorApplication.Exit(1);
            }
        }
    }
}
