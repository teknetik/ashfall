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
    /// 22 November 2026, Carl: "Yes ground all four". The depot hall's cable runs (DP_Cables) hung in the air, each under
    /// an invisible box, at Southern cache, Fallen Tube pylon, Relay knoll and Post relay. art/berms_cables_20261122
    /// lays them on the ground. The old instances stay in place, inactive with their boxes, for rollback.
    ///
    /// RunBatch --steps install,verify | rollback. Re-run install after the Berms expansion or next-level installs.
    /// </summary>
    public static class BermsCablesPass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Source = "../../art/berms_cables_20261122/";
        const string Evidence = "../evidence/berms_cables/20261122/";
        const string NewName = "Grounded cables";

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                int i = Array.IndexOf(args, "--steps");
                if (i < 0 || i + 1 >= args.Length) throw new Exception("--steps install,verify | rollback");
                EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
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

        static JToken Sites() => JObject.Parse(File.ReadAllText(Source + "cables.json"))["sites"];
        static Vector3 V(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);
        /// The old instance: found by where it stands, so a renamed or moved site cannot be mistaken for it.
        static Transform Old(JToken site)
        {
            var at = V(site["at"]); var name = (string)site["name"];
            var found = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                .Where(t => t.name.StartsWith("DP_Cables", StringComparison.Ordinal) && !t.name.Contains("model") && !t.name.Contains("LOD")
                            && t.parent && t.parent.parent && t.parent.parent.name == name && Vector3.Distance(t.position, at) < .05f).ToList();
            if (found.Count != 1) throw new Exception($"{name}: expected one DP_Cables at {at}, found {found.Count}");
            return found[0];
        }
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
            foreach (var site in Sites())
            {
                var old = Old(site);
                var rubber = old.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r => r.sharedMaterials).First(m => m);
                var path = (string)site["model"];
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (!asset) throw new Exception("model not imported: " + path);
                var previous = old.parent.Find(NewName);
                if (previous) Object.DestroyImmediate(previous.gameObject);
                var root = new GameObject(NewName).transform;
                root.SetParent(old.parent, false);
                root.SetPositionAndRotation(V(site["at"]), Quaternion.identity);
                var model = (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
                model.transform.localPosition = Vector3.zero; model.transform.localRotation = Quaternion.identity;
                var levels = new List<Renderer[]>();
                for (int i = 0; i < 2; i++)
                {
                    var node = model.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "LOD" + i);
                    if (!node) throw new Exception($"{path}: LOD{i} missing");
                    var renderers = node.GetComponentsInChildren<MeshRenderer>(true);
                    foreach (var r in renderers)
                    {
                        r.sharedMaterials = r.sharedMaterials.Select(_ => rubber).ToArray();
                        r.shadowCastingMode = i == 0 ? ShadowCastingMode.On : ShadowCastingMode.Off;
                        PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                    }
                    levels.Add(renderers.Cast<Renderer>().ToArray());
                }
                var group = root.gameObject.AddComponent<LODGroup>();
                group.SetLODs(new[] { new LOD(.2f, levels[0]), new LOD(.025f, levels[1]) });
                group.RecalculateBounds();
                SetActive(old, false);
            }
            Save();
            Debug.Log("[BermsCables] installed");
        }

        static void Rollback()
        {
            foreach (var site in Sites())
            {
                var old = Old(site);
                var made = old.parent.Find(NewName);
                if (made) Object.DestroyImmediate(made.gameObject);
                SetActive(old, true);
            }
            Save();
            Debug.Log("[BermsCables] rolled back");
        }

        static bool Verify()
        {
            Physics.SyncTransforms();
            var problems = new List<string>();
            var rows = new List<object>();
            foreach (var site in Sites())
            {
                var name = (string)site["name"]; var old = Old(site); var made = old.parent.Find(NewName);
                if (old.gameObject.activeSelf) problems.Add(name + ": old cable still active");
                if (old.GetComponentsInChildren<Collider>(false).Any(c => c.enabled && c.gameObject.activeInHierarchy)) problems.Add(name + ": invisible box still live");
                if (!made || !made.gameObject.activeInHierarchy) { problems.Add(name + ": grounded cable missing"); continue; }
                if (made.GetComponentsInChildren<Collider>(true).Length > 0) problems.Add(name + ": cable has a collider");
                var renderers = made.GetComponentsInChildren<MeshRenderer>(true);
                foreach (var r in renderers)
                    foreach (var m in r.sharedMaterials)
                        if (!m || AssetDatabase.GetAssetPath(m).EndsWith(".glb", StringComparison.OrdinalIgnoreCase)) problems.Add(name + ": unmapped material");
                // highest point over the collider ground, not just over the height field it was laid on
                float highest = 0;
                foreach (var f in made.GetComponentsInChildren<MeshFilter>(true))
                {
                    var v = f.sharedMesh.vertices;
                    for (int i = 0; i < v.Length; i += 23)
                    {
                        var p = f.transform.TransformPoint(v[i]);
                        var hit = Physics.RaycastAll(p + Vector3.up * 8, Vector3.down, 16, ~0, QueryTriggerInteraction.Ignore)
                            .Where(h => h.collider is MeshCollider && h.collider.GetComponentsInParent<Transform>().Any(t => t.name == "Ground"))
                            .OrderBy(h => h.distance).FirstOrDefault();
                        if (hit.collider) highest = Mathf.Max(highest, p.y - hit.point.y);
                    }
                }
                if (highest > .2f) problems.Add($"{name}: cable {highest:F2} m off the ground");
                rows.Add(new { name, highestAboveGround = highest, renderers = renderers.Length });
            }
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(new { utc = DateTime.UtcNow.ToString("O"), passed = problems.Count == 0, problems, sites = rows }, Formatting.Indented));
            Debug.Log($"[BermsCables] verify {(problems.Count == 0 ? "PASS" : "FAIL")}" + string.Concat(problems.Select(p => "\n[BermsCables]   " + p)));
            return problems.Count == 0;
        }
    }
}
