using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// <summary>
    /// 22 November 2026, Carl: the Wash scrapyard crane "suspended in the air with little to no support" is collapsed.
    /// art/wash_crane_20261122/collapse.py settles the same meshes on the ground and the scrap heap. The two old
    /// instances (PHD_Crane, DP_Cables) stay in place, inactive, with their box colliders, for rollback.
    ///
    /// RunBatch --steps install,verify | rollback. Re-run install after BermsExpansePass install: it rebuilds the site.
    /// </summary>
    public static class WashCranePass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Source = "../../art/wash_crane_20261122/";
        const string Evidence = "../evidence/wash_crane/20261122/";
        const string PropsPath = "Outer Berms/Berms expanse/Sites/Wash scrapyard/Props";
        const string NewName = "Collapsed crane";

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                int i = Array.IndexOf(args, "--steps");
                if (i < 0 || i + 1 >= args.Length) throw new Exception("--steps install,verify | rollback");
                bool ok = true;
                foreach (var step in args[i + 1].Split(','))
                {
                    if (step == "install") Install();
                    else if (step == "verify") ok &= Verify();
                    else if (step == "rollback") Rollback();
                    else throw new Exception("Unknown step " + step);
                }
                EditorApplication.Exit(ok ? 0 : 3);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }

        static Transform Props()
        {
            var parts = PropsPath.Split('/');
            var t = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == parts[0])?.transform;
            for (int i = 1; i < parts.Length && t; i++) t = t.Find(parts[i]);
            if (!t) throw new Exception(PropsPath + " not found");
            return t;
        }
        static List<Transform> Old(Transform props) =>
            props.Cast<Transform>().Where(t => t.name.StartsWith("PHD_Crane", StringComparison.Ordinal) || t.name.StartsWith("DP_Cables", StringComparison.Ordinal)).ToList();
        static Vector3 V(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);
        static void SetActive(Transform t, bool on)
        {
            t.gameObject.SetActive(on);
            PrefabUtility.RecordPrefabInstancePropertyModifications(t.gameObject);
        }
        static void Save()
        {
            var scene = EditorSceneManager.GetActiveScene();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
        }

        static void Install()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var props = Props();
            var data = JObject.Parse(File.ReadAllText(Source + "collapse.json"));
            if (data["unsupported"].Any()) throw new Exception("collapse.json lists unsupported parts");
            var path = (string)data["model"];
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (!asset) throw new Exception("model not imported: " + path);

            var previous = props.Find(NewName);
            if (previous) Object.DestroyImmediate(previous.gameObject);
            var old = Old(props);
            if (old.Count != 2) throw new Exception($"expected the crane and the cables, found {old.Count}");
            var materials = new Dictionary<string, Material>();
            foreach (var t in old)
                foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
                    foreach (var m in r.sharedMaterials) if (m) materials[m.name] = m;
            int layer = old[0].gameObject.layer;

            var root = new GameObject(NewName).transform;
            root.SetParent(props, false);
            root.SetPositionAndRotation(V(data["pivot"]), Quaternion.identity);
            root.gameObject.layer = layer;
            var model = (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
            model.transform.localPosition = Vector3.zero; model.transform.localRotation = Quaternion.identity;
            var levels = new List<Renderer[]>();
            for (int i = 0; i < 3; i++)
            {
                var node = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "LOD" + i);
                if (!node) throw new Exception("LOD" + i + " missing");
                var renderers = node.GetComponentsInChildren<MeshRenderer>(true);
                foreach (var r in renderers)
                {
                    var mats = r.sharedMaterials;
                    for (int k = 0; k < mats.Length; k++)
                    {
                        var name = mats[k] ? mats[k].name.Replace(" (Instance)", "") : "";
                        if (!materials.TryGetValue(name, out var mine)) throw new Exception("no scene material for " + name);
                        mats[k] = mine;
                    }
                    r.sharedMaterials = mats;
                    r.shadowCastingMode = i < 2 ? ShadowCastingMode.On : ShadowCastingMode.Off;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                }
                levels.Add(renderers.Cast<Renderer>().ToArray());
            }
            var group = root.gameObject.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(.3f, levels[0]), new LOD(.1f, levels[1]), new LOD(.015f, levels[2]) });
            group.RecalculateBounds();

            foreach (var c in data["colliders"])
            {
                var go = new GameObject("COL_" + (string)c["name"]) { layer = layer };
                go.transform.SetParent(root, false);
                go.transform.localPosition = V(c["centre"]);
                go.transform.localRotation = Quaternion.LookRotation(V(c["forward"]), V(c["up"]));
                go.AddComponent<BoxCollider>().size = V(c["size"]) * .94f;
            }
            foreach (var t in old) SetActive(t, false);
            Save();
            Debug.Log("[WashCrane] installed");
        }

        static void Rollback()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var props = Props();
            var made = props.Find(NewName);
            if (made) Object.DestroyImmediate(made.gameObject);
            foreach (var t in Old(props)) SetActive(t, true);
            Save();
            Debug.Log("[WashCrane] rolled back");
        }

        static bool Verify()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Physics.SyncTransforms();
            var problems = new List<string>();
            var props = Props();
            var data = JObject.Parse(File.ReadAllText(Source + "collapse.json"));
            if (data["unsupported"].Any()) problems.Add("unsupported parts in collapse.json");
            foreach (var t in Old(props)) if (t.gameObject.activeSelf) problems.Add(t.name + " still active");
            var made = props.Find(NewName);
            if (!made || !made.gameObject.activeInHierarchy) problems.Add("collapsed crane missing");
            int boxes = 0, open = 0, probes = 0;
            if (made)
            {
                boxes = made.GetComponentsInChildren<BoxCollider>().Length;
                if (boxes != data["colliders"].Count()) problems.Add("collider count");
                var group = made.GetComponent<LODGroup>();
                if (!group || group.GetLODs().Length != 3) problems.Add("LOD group");
                foreach (var r in made.GetComponentsInChildren<MeshRenderer>(true))
                    foreach (var m in r.sharedMaterials)
                        if (!m || AssetDatabase.GetAssetPath(m).EndsWith(".glb", StringComparison.OrdinalIgnoreCase)) problems.Add("unmapped material on " + r.name);
                // the old boxes were an invisible wall over the whole yard: most of it is walkable now
                var centre = V(data["pivot"]);
                for (float x = -6; x <= 6; x += 1.5f)
                    for (float z = -5; z <= 5; z += 1.25f)
                    {
                        var at = centre + new Vector3(x, 0, z);
                        var ground = Physics.RaycastAll(at + Vector3.up * 20, Vector3.down, 40, ~0, QueryTriggerInteraction.Ignore)
                            .Where(h => h.collider is MeshCollider && h.collider.GetComponentsInParent<Transform>().Any(t => t.name == "Ground"))
                            .OrderBy(h => h.distance).FirstOrDefault();
                        if (!ground.collider) continue;
                        probes++;
                        if (!Physics.CheckCapsule(ground.point + Vector3.up * .75f, ground.point + Vector3.up * 1.45f, .3f, ~(1 << 8), QueryTriggerInteraction.Ignore)) open++;
                    }
                if (probes < 20 || open < probes * .5f) problems.Add($"yard still blocked: {open} of {probes} standing spots open");
            }
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(new { utc = DateTime.UtcNow.ToString("O"), passed = problems.Count == 0, problems, boxes, openSpots = open, probes }, Formatting.Indented));
            Debug.Log($"[WashCrane] verify {(problems.Count == 0 ? "PASS" : "FAIL")}: open {open}/{probes}" + string.Concat(problems.Select(p => "\n[WashCrane]   " + p)));
            return problems.Count == 0;
        }
    }
}
