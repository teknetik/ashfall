using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    public static class BermsOutpostsPass
    {
        const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Art = "Assets/AthenHill/Art/BermsOutposts/";
        const string Root = "Outpost extensions";
        // World X/Z. The first three extend existing sites. The standards stand beside the two Warden trails.
        static readonly (string kit, string name, float x, float z, float yaw)[] Layout = {
            ("GateIntake", "West Gate dust intake", -72f, -12.2f, 8f),
            ("WaystationWater", "Waystation water fly", -277f, 60.7f, 141f),
            ("FansService", "West Fans service arch", -502f, -31f, 77f),
            ("TrailStandard", "Depot trail standard", -134f, 38f, 21f),
            ("TrailStandard", "Eastern trail standard", -192f, 52f, 8f),
            ("TrailStandard", "Waystation trail standard", -253f, 56f, 17f),
            ("TrailStandard", "Relay trail standard", -305f, 21f, -24f),
            ("TrailStandard", "Western trail standard", -406f, -7f, -8f),
            ("TrailStandard", "Fans trail standard", -470f, -14f, -22f),
            ("WindstoneShelves", "Depot trail shelves", -144f, 46f, 18f),
            ("WindstoneShelves", "Waystation approach shelves", -228f, 29f, -155f),
            ("WindstoneFins", "Relay trail fins", -308f, 40f, -8f),
            ("WindstoneShelves", "Wash trail shelves", -393f, -21f, 28f),
            ("WindstoneFins", "West Fans approach fins", -455f, -36f, 164f),
            ("InspectionAwning", "West Gate inspection bay", -65.6f, -13.0f, -20f),
            ("CartridgeRack", "West Gate filter spares", -76.6f, -12.2f, 47f),
            ("FieldBerths", "Waystation field berths", -271.1f, 67.4f, 153f),
            ("RefillBasket", "Waystation return stand", -273.4f, 53.9f, 124f),
            ("FansReceiver", "West Fans damaged receiver", -497.2f, -41f, 143f),
            ("FeederReel", "West Fans feeder reel", -502.5f, -23.4f, 38f),
            ("KaraveenCarriage", "Karaveen goods carriage", -211f, 87f, 117f),
            ("GoodsScale", "Caravan weighing frame", -206f, 85f, 138f),
            ("StatorHoist", "Scrapper stator hoist", -217f, -51f, 22f),
            ("ScrapSort", "Scrapper sorting bins", -212f, -51f, 14f),
            ("DeadLetterOffice", "Post dispatch shelves", -438f, 35f, 141f),
            ("PostSemaphore", "Post route semaphore", -431f, 35f, 125f),
            ("PumpBypass", "South wash bypass", -258f, -141f, 102f),
            ("FlumeGauge", "South wash flume", -264f, -145f, 122f),
        };

        static IEnumerable<string> Kits => Layout.Select(row => row.kit).Distinct();

        static Material Surface(Material source)
        {
            var name = source.name;
            var paths = AssetDatabase.FindAssets(name + " t:Material", new[] { "Assets/AthenHill/Art" })
                .Select(AssetDatabase.GUIDToAssetPath).Where(p => Path.GetFileName(p) == name + ".mat").ToArray();
            if (paths.Length != 1) throw new InvalidOperationException("Expected one Ward material for " + name);
            return AssetDatabase.LoadAssetAtPath<Material>(paths[0]);
        }

        static void MakePrefab(string kit)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(Art + kit + ".glb");
            if (!model) throw new InvalidOperationException("Missing Blender export " + kit);
            var prefab = new GameObject(kit);
            try
            {
                var levels = new List<LOD>();
                var nodes = model.GetComponentsInChildren<Transform>(true);
                foreach (var group in new[] { "Near", "Far", "Solid" })
                {
                    var node = nodes.Single(t => t.name == group);
                    var renderers = new List<Renderer>();
                    foreach (var filter in node.GetComponentsInChildren<MeshFilter>(true))
                    {
                        var go = new GameObject(group);
                        go.transform.SetParent(prefab.transform, false);
                        go.transform.localPosition = model.transform.InverseTransformPoint(filter.transform.position);
                        go.transform.localRotation = Quaternion.Inverse(model.transform.rotation) * filter.transform.rotation;
                        go.transform.localScale = filter.transform.lossyScale;
                        if (group == "Solid")
                        {
                            go.AddComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
                            continue;
                        }
                        go.AddComponent<MeshFilter>().sharedMesh = filter.sharedMesh;
                        var renderer = go.AddComponent<MeshRenderer>();
                        renderer.sharedMaterials = filter.GetComponent<MeshRenderer>().sharedMaterials.Select(Surface).ToArray();
                        renderers.Add(renderer);
                    }
                    if (group != "Solid")
                        levels.Add(new LOD(group == "Near" ? .14f : .008f, renderers.ToArray()));
                }
                var lod = prefab.AddComponent<LODGroup>();
                lod.SetLODs(levels.ToArray());
                lod.RecalculateBounds();
                if (!PrefabUtility.SaveAsPrefabAsset(prefab, Art + kit + ".prefab"))
                    throw new InvalidOperationException("Could not save prefab " + kit);
            }
            finally { Object.DestroyImmediate(prefab); }
        }

        static float Ground(IEnumerable<MeshCollider> ground, float x, float z)
        {
            var ray = new Ray(new Vector3(x, 150, z), Vector3.down);
            float best = float.NegativeInfinity;
            foreach (var c in ground)
                if (c.Raycast(ray, out var hit, 300)) best = Mathf.Max(best, hit.point.y);
            if (float.IsNegativeInfinity(best)) throw new InvalidOperationException($"Ground missing at {x}, {z}");
            return best;
        }

        static void Install()
        {
            var scene = EditorSceneManager.OpenScene(Scene);
            var berms = GameObject.Find("Outer Berms").transform;
            if (berms.Find(Root)) throw new InvalidOperationException("Outposts are already placed. Edit the saved instances.");
            foreach (var kit in Kits)
                if (!AssetDatabase.LoadAssetAtPath<GameObject>(Art + kit + ".prefab")) MakePrefab(kit);
            var ground = berms.Find("Berms expanse/Ground").GetComponentsInChildren<MeshCollider>()
                .Append(berms.Find("Berms ground").GetComponent<MeshCollider>()).ToArray();
            Physics.SyncTransforms();
            var root = new GameObject(Root).transform;
            root.SetParent(berms, false);
            foreach (var row in Layout)
            {
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Art + row.kit + ".prefab");
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
                inst.name = row.name;
                inst.transform.SetPositionAndRotation(new Vector3(row.x, Ground(ground, row.x, row.z), row.z),
                    Quaternion.Euler(0, row.yaw, 0));
                PrefabUtility.RecordPrefabInstancePropertyModifications(inst);
                PrefabUtility.RecordPrefabInstancePropertyModifications(inst.transform);
            }
            void CameraAt(string name, float x, float z, string target, float height)
            {
                var go = new GameObject("cam_bo_" + name);
                go.transform.SetParent(root, false);
                go.transform.position = new Vector3(x, Ground(ground, x, z) + 1.72f, z);
                go.transform.LookAt(root.Find(target).position + Vector3.up * height);
                var cam = go.AddComponent<Camera>();
                cam.enabled = false;
                cam.fieldOfView = 60;
                cam.nearClipPlane = .05f;
                cam.farClipPlane = 1600;
            }
            CameraAt("gate_intake", -64.8f, -6.9f, "West Gate dust intake", 2.35f);
            CameraAt("water_stop", -263f, 61.4f, "Waystation water fly", 1.8f);
            CameraAt("fans_service", -486.4f, -26.3f, "West Fans service arch", 1.95f);
            CameraAt("berths", -264.0f, 61.8f, "Waystation field berths", 1.35f);
            CameraAt("receiver", -487.7f, -46.8f, "West Fans damaged receiver", 3.0f);
            CameraAt("carriage", -202.5f, 82f, "Karaveen goods carriage", 1.55f);
            CameraAt("scrappers", -211f, -44.5f, "Scrapper stator hoist", 1.6f);
            CameraAt("dispatch", -429.4f, 29.5f, "Post dispatch shelves", 1.7f);
            CameraAt("flume", -253.5f, -136.5f, "South wash bypass", 1.15f);
            Check(root);
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Could not save the outposts");
        }

        static void Check(Transform root)
        {
            if (!root || root.GetComponentsInChildren<Camera>(true).Length != 9)
                throw new InvalidOperationException("Review cameras missing");
            var berms = root.parent;
            var protectedPoints = berms.GetComponentsInChildren<WorldInteractable>(true).Select(w => w.transform)
                .Concat(berms.GetComponentsInChildren<DroidEncounter>(true).SelectMany(e => e.spawns).Select(s => s.point))
                .Concat(berms.GetComponentsInChildren<WardenWaystation>(true).Select(w => w.respawnPoint))
                .Concat(GameObject.Find("Landmarks").GetComponentsInChildren<Transform>(true))
                .Where(t => t).ToArray();
            Physics.SyncTransforms();
            foreach (var row in Layout)
            {
                var item = root.Find(row.name);
                if (!item || PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(item.gameObject) != Art + row.kit + ".prefab")
                    throw new InvalidOperationException("Broken prefab link at " + row.name);
                var lod = item.GetComponent<LODGroup>().GetLODs();
                if (lod.Length != 2 || lod.Any(l => l.renderers.Length == 0 || l.renderers.Any(r =>
                    !r || !r.GetComponent<MeshFilter>().sharedMesh || r.sharedMaterials.Any(m =>
                        !m || !AssetDatabase.GetAssetPath(m).EndsWith(".mat", StringComparison.Ordinal)))))
                    throw new InvalidOperationException("Invalid LOD or surface at " + row.name);
                var colliders = item.GetComponentsInChildren<MeshCollider>();
                if (colliders.Length == 0 || colliders.Any(c => !c.sharedMesh))
                    throw new InvalidOperationException("Missing collision at " + row.name);
                foreach (var point in protectedPoints)
                    foreach (var col in colliders)
                    {
                        var bounds = col.bounds;
                        var pos = point.position;
                        var closest = bounds.ClosestPoint(new Vector3(pos.x, bounds.center.y, pos.z));
                        if (Vector2.Distance(new Vector2(pos.x,pos.z), new Vector2(closest.x,closest.z)) < 1.6f)
                            throw new InvalidOperationException(row.name + " too near " + point.name);
                    }
            }
            Debug.Log("[Outposts] Verified 17 site modules, 6 trail standards, 5 windstone groups, prefab links, LODs, surfaces, collision and gameplay clearance.");
        }

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                var i = Array.IndexOf(args, "--steps");
                foreach (var step in (i < 0 ? "verify" : args[i+1]).Split(','))
                {
                    switch (step)
                    {
                        case "prefabs": foreach (var kit in Kits) MakePrefab(kit); break;
                        case "install": Install(); break;
                        case "verify":
                            EditorSceneManager.OpenScene(Scene);
                            Check(GameObject.Find("Outer Berms/" + Root)?.transform);
                            break;
                        default: throw new ArgumentException(step);
                    }
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
