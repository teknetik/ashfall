using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace AthenHill.Editor
{
    /// <summary>
    /// 22 November 2026, Carl: the sandbags "look aweful" (concrete barriers instead, or remove them), and "cherry pick
    /// good ones and weather and place them in game" for the SimReady assets.
    /// Records: art/sandbag_rework_20261122 and art/simready_props_20261122.
    ///
    /// assets  : LOD prefabs from Art/WardClutter/Models/*.glb (made by the two weathering scripts).
    /// install : sandbag modules off, weathered barriers in their place with their own boxes; bags baked into other
    ///           meshes emptied on mesh copies (scene overrides, imported models untouched), with plinths, ballast and
    ///           fill where they held something up; SimReady props at anchors, moved to the nearest spot that is clear of
    ///           colliders, small props, routes, doors, NPC points and landmarks. Originals go to record.json.
    /// verify  : no live sandbag, placements clear, materials present, chunk fingerprint unchanged.
    /// rollback: restores record.json and deletes the two scene roots.
    /// -executeMethod AthenHill.Editor.WardClutterPass20261122.RunBatch --steps assets,install,verify | rollback
    /// </summary>
    public static class WardClutterPass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string ArtRoot = "Assets/AthenHill/Art/WardClutter";
        const string PrefabRoot = "Assets/AthenHill/Prefabs/WardClutter";
        const string RootName = "Ward clutter";
        const string CamRootName = "Ward clutter review cameras";
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string Here => Path.Combine(Repo, "art/simready_props_20261122");
        static string RecordPath => Path.Combine(Here, "record.json");

        static readonly string[] BagMaterials = { "WG_Hessian", "WL_HessianOld", "WL_HessianPale", "SD_Sack" };
        // prefabs whose only use of a bag material is sandbags (audited submesh by submesh, see probe_bags.py)
        static readonly HashSet<string> Baked = new HashSet<string>
        {
            "WL_GateBastionN", "WL_GateBastionS", "PW_BW_breach_5p00", "PW_BW_collapse_5p00", "Watchtower2", "Watchtower4",
            "TR_BayDivider", "TR_BlastWall", "TR_CoverBarricade", "TR_DroidFrame", "TR_LaneGate", "TR_Revetment", "TR_ShootingBench",
            "RT_CableMast", "RT_DewNet", "RT_Dish", "RT_ShadeFrame", "RT_SolarFrame", "SS_Apron", "SS_Courtyard",
        };

        // ------------------------------------------------------------------ SimReady placements
        // x, z = wanted spot; y = height to look for the ground from (NaN: open Berms, lowest hit); on = stack on that key.
        class Put
        {
            public string key, prop, on; public float x, z, y, yaw, search = 1.6f; public bool solid;
            public Put(string key, string prop, float x, float z, float y, float yaw, bool solid = false, string on = null)
            { this.key = key; this.prop = prop; this.x = x; this.z = z; this.y = y; this.yaw = yaw; this.solid = solid; this.on = on; }
        }
        const float Open = float.NaN;
        static readonly Put[] Puts =
        {
            // Salvage: yard, breach side, frontage
            new Put("salvage_scaffold", "h_frame_scaffolding", -25.62f, 14.9f, 0, 90, true) { search = 2.4f },
            new Put("salvage_barrow", "wheelbarrow", -26.2f, 18.6f, 0, 200, true),
            new Put("salvage_bar", "crowbar", -26.5f, 21.6f, 0, 35),
            new Put("salvage_bins", "stackable_parts_bin", -17.5f, 15.5f, .5f, 92),
            new Put("salvage_ext", "fire_extinguisher", -17.7f, 21.2f, .5f, 90),
            // Repairs: forge yard and porch
            new Put("repairs_anvil", "anvil", 25.4f, 10.6f, 0, 12),
            new Put("repairs_cyl_a", "gas_cylinder", 25.24f, 6.9f, 0, 0, true),
            new Put("repairs_cyl_b", "gas_cylinder", 25.26f, 7.2f, 0, 70, true),
            new Put("repairs_ext", "fire_extinguisher", 25.7f, 13.4f, 0, -90),
            new Put("repairs_trolley", "workbench_trolley", 26.1f, 6.2f, 0, 90, true),
            new Put("repairs_box", "red_metal_toolbox", 26.1f, 6.2f, 0, 75, false, "repairs_trolley"),
            new Put("repairs_lunch", "metal_lunch_box", 17.0f, 11.7f, .5f, 25),
            // Air + Water and the ration point
            new Put("water_valve", "industrial_pipe_valve", -26.3f, -9.4f, 0, 80),
            new Put("water_bins", "stackable_parts_bin", -26.2f, -8.3f, 0, 100),
            new Put("ration_valve", "industrial_pipe_valve", -.9f, -39.4f, 0, 15),
            new Put("ration_tote", "attached_lid_tote", 8.9f, -29.6f, 0, 12),
            // Relay Works and Tool Exchange yards
            new Put("relay_bins", "stackable_parts_bin", -26.4f, -17.2f, 0, 88),
            new Put("tools_dolly", "platform_dolly", -26.2f, 8.2f, 0, 85, true),
            new Put("tools_case", "hard_equipment_case", -26.2f, 8.2f, 0, 95, false, "tools_dolly"),
            // Node 07 dock
            new Put("dock_dolly", "platform_dolly", 5.2f, 33.2f, 0, 14, true),
            new Put("dock_tote_a", "attached_lid_tote", 5.2f, 33.2f, 0, 18, false, "dock_dolly"),
            new Put("dock_tote_b", "attached_lid_tote", 13.5f, 36.9f, 0, 92),
            new Put("dock_signal", "signal_tower", 14.0f, 35.0f, 0, 0),
            new Put("dock_bins", "stackable_parts_bin", 14.1f, 37.9f, 0, 95),
            // Basic General, market, hydroponics, east yard, West Gate approach
            new Put("hide_shelves", "wooden_shelving_worn", 25.32f, 20.2f, 0, 90, true) { search = 2.4f },
            new Put("general_tote", "attached_lid_tote", 11.2f, 18.4f, 0, -84),
            new Put("market_lunch", "metal_lunch_box", -30.9f, -8.4f, 0, 40),
            new Put("hydro_barrow", "wheelbarrow", -36.6f, 39.6f, 0, 115, true),
            new Put("hydro_shovel", "shovel", -35.6f, 39.9f, 0, 70),
            new Put("yard_box", "red_metal_toolbox", 28.8f, -15.9f, 0, 20),
            new Put("yard_ext", "fire_extinguisher", 29.2f, -11.5f, 0, 0),
            new Put("bastion_shovel", "shovel", 42.4f, 20.0f, 0, 100),
            // West Gate post and range
            new Put("range_locker", "storage_locker_double_bench_b01", -62.0f, 14.8f, -.5f, 200, true),
            new Put("range_shield", "handheld_welding_shield", -66.6f, 24.9f, -1.3f, 30),
            new Put("range_ext", "fire_extinguisher", -67.3f, 26.6f, -1.3f, 200),
            new Put("range_case", "hard_equipment_case", -66.9f, 15.2f, Open, 80) { search = 2.6f },
            new Put("range_barrier", "concrete_barrier", -73.2f, 17.8f, -1.4f, 20, true),
            new Put("road_barrier_a", "concrete_barrier", -80.0f, -7.0f, Open, 84, true),
            new Put("road_barrier_b", "concrete_barrier", -86.5f, 4.6f, Open, 100, true),
            // Berms sites
            new Put("waystation_case", "hard_equipment_case", -263.6f, 54.0f, Open, 30),
            new Put("waystation_tote", "attached_lid_tote", -263.4f, 52.8f, Open, 70),
            new Put("waystation_ext", "fire_extinguisher", -263.9f, 50.6f, Open, 10),
            new Put("scrapper_barrow", "wheelbarrow", -217.0f, -43.5f, Open, 140, true),
            new Put("scrapper_bar", "crowbar", -218.0f, -41.4f, Open, 60),
            new Put("knoll_case", "hard_equipment_case", -332.2f, -2.2f, Open, 15) { search = 4f },
        };

        // camera name, position, target. NaN height: 1.65 m above the ground there.
        static readonly (string name, Vector3 pos, Vector3 at)[] Cameras =
        {
            ("cam_clutter_salvage", new Vector3(-31.0f, 1.65f, 15.0f), new Vector3(-26.4f, .8f, 19.4f)),
            ("cam_clutter_repairs", new Vector3(29.6f, 1.65f, 5.6f), new Vector3(25.9f, .6f, 9.8f)),
            ("cam_clutter_dock", new Vector3(8.6f, 1.65f, 29.4f), new Vector3(10.4f, .4f, 35.6f)),
            ("cam_clutter_water", new Vector3(-30.2f, 1.65f, -6.2f), new Vector3(-26.2f, .4f, -9.8f)),
            ("cam_clutter_general", new Vector3(14.6f, 1.65f, 22.4f), new Vector3(11.2f, .7f, 18.2f)),
            ("cam_clutter_hide", new Vector3(30.2f, 1.65f, 16.4f), new Vector3(25.4f, .9f, 20.2f)),
            ("cam_clutter_bastion_n", new Vector3(39.2f, 1.65f, 19.0f), new Vector3(44.2f, 1.0f, 22.5f)),
            ("cam_clutter_bastion_s", new Vector3(39.2f, 1.65f, -7.6f), new Vector3(44.2f, 1.0f, -10.8f)),
            ("cam_clutter_tower", new Vector3(-48.0f, 1.65f, 32.6f), new Vector3(-54.5f, 1.2f, 38.6f)),
            ("cam_clutter_aquifer", new Vector3(-21.0f, 1.65f, -27.0f), new Vector3(-25.5f, .5f, -33.5f)),
            ("cam_clutter_outpost", new Vector3(-57.2f, 1.4f, .2f), new Vector3(-68.0f, -.4f, -4.6f)),
            ("cam_clutter_range", new Vector3(-62.8f, .4f, 20.2f), new Vector3(-69.5f, -.8f, 22.0f)),
            ("cam_clutter_waystation", new Vector3(-256.5f, Open, 47.0f), new Vector3(-266.0f, .3f, 52.5f)),
            ("cam_clutter_knoll", new Vector3(-323.0f, Open, -9.0f), new Vector3(-330.5f, 2.0f, -2.5f)),
            ("cam_clutter_westfans", new Vector3(-483.5f, Open, -34.0f), new Vector3(-492.0f, 5.4f, -28.0f)),
        };

        // ------------------------------------------------------------------ record
        class Change
        {
            public string id, path, kind, mesh;       // active | renderer | collider | box | mesh
            public float[] center, size;
        }
        class Rec
        {
            public List<Change> changes = new List<Change>();
            public List<string> placed = new List<string>(), skipped = new List<string>(), notes = new List<string>();
        }
        static Rec rec;

        static string Id(UnityEngine.Object o) => GlobalObjectId.GetGlobalObjectIdSlow(o).ToString();
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
        static IEnumerable<Transform> All(Scene s) => s.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<Transform>(true));

        static void Dirty(UnityEngine.Object o)
        {
            if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o);
            EditorUtility.SetDirty(o);
        }

        static void Off(GameObject g)
        {
            rec.changes.Add(new Change { id = Id(g), path = PathOf(g.transform), kind = "active" });
            g.SetActive(false); Dirty(g);
        }

        static void Off(Renderer r)
        {
            rec.changes.Add(new Change { id = Id(r), path = PathOf(r.transform), kind = "renderer" });
            r.enabled = false; Dirty(r);
        }

        static void Off(Collider c)
        {
            rec.changes.Add(new Change { id = Id(c), path = PathOf(c.transform), kind = "collider" });
            c.enabled = false; Dirty(c);
        }

        static void Top(BoxCollider c, float top)
        {
            Vector3 p = c.center, s = c.size;
            float bottom = p.y - s.y / 2;
            rec.changes.Add(new Change { id = Id(c), path = PathOf(c.transform), kind = "box", center = new[] { p.x, p.y, p.z }, size = new[] { s.x, s.y, s.z } });
            c.center = new Vector3(p.x, (bottom + top) / 2, p.z); c.size = new Vector3(s.x, top - bottom, s.z); Dirty(c);
        }

        // ------------------------------------------------------------------ assets
        static void Folder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            var parent = Path.GetDirectoryName(path).Replace('\\', '/');
            Folder(parent); AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        static void Assets()
        {
            AssetDatabase.Refresh(); Folder(PrefabRoot);
            var files = Directory.GetFiles(ArtRoot + "/Models", "*.glb");
            if (files.Length == 0) throw new Exception("No models in " + ArtRoot + "/Models");
            foreach (var file in files)
            {
                var path = file.Replace('\\', '/');
                AssetDatabase.ImportAsset(path);
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (!model) throw new Exception("Did not import: " + path);
                var name = Path.GetFileNameWithoutExtension(path);
                var root = new GameObject(name);
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(model);
                inst.transform.SetParent(root.transform, false);
                var rs = inst.GetComponentsInChildren<MeshRenderer>(true);
                var lods = new List<LOD>();
                var screen = new[] { .16f, .06f, .009f };
                for (int i = 0; i < 3; i++)
                {
                    var set = rs.Where(r => r.name.Contains("_LOD" + i)).Cast<Renderer>().ToArray();
                    if (set.Length == 0) throw new Exception($"{name}: no LOD{i} in {string.Join(",", rs.Select(r => r.name))}");
                    if (i == 2) foreach (var r in set) r.shadowCastingMode = ShadowCastingMode.Off;
                    lods.Add(new LOD(screen[i], set));
                }
                var group = root.AddComponent<LODGroup>(); group.SetLODs(lods.ToArray()); group.RecalculateBounds();
                PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabRoot}/{name}.prefab");
                UnityEngine.Object.DestroyImmediate(root);
            }
            AssetDatabase.SaveAssets();
            Debug.Log($"WardClutterPass20261122 assets: {files.Length} prefabs");
        }

        static GameObject Spawn(string name, Transform parent, Vector3 pos, Quaternion rot, string label)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabRoot}/{name}.prefab");
            if (!prefab) throw new Exception("Missing prefab " + name);
            var g = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            g.name = label; g.transform.SetPositionAndRotation(pos, rot);
            return g;
        }

        static Bounds LocalBounds(GameObject g)
        {
            bool any = false; var result = new Bounds();
            var group = g.GetComponent<LODGroup>();
            var rs = group && group.GetLODs().Length > 0 ? group.GetLODs()[0].renderers.Where(r => r) : g.GetComponentsInChildren<Renderer>(true);
            foreach (var r in rs)
            {
                var f = r.GetComponent<MeshFilter>(); if (!f || !f.sharedMesh) continue;
                var m = g.transform.worldToLocalMatrix * f.transform.localToWorldMatrix; var b = f.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var p = m.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                    if (!any) { result = new Bounds(p, Vector3.zero); any = true; } else result.Encapsulate(p);
                }
            }
            return result;
        }

        static void AddBox(GameObject g, float inset = .96f)
        {
            var b = LocalBounds(g);
            var c = g.AddComponent<BoxCollider>();
            c.center = b.center; c.size = new Vector3(b.size.x * inset, b.size.y, b.size.z * inset);
        }

        // ------------------------------------------------------------------ sandbag modules
        static string InstanceName(Transform t) =>
            PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject)
                ? Path.GetFileNameWithoutExtension(PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(t.gameObject)) : null;

        static void Modules(Scene scene, Transform root)
        {
            var found = new List<(Transform t, string kind)>();
            foreach (var t in All(scene))
            {
                if (!t.gameObject.activeInHierarchy) continue;
                var n = InstanceName(t);
                if (n == null || !n.StartsWith("WG_Sandbag")) continue;
                // the glb inside a module has the same name: take only the outer one
                if (t.parent && found.Any(f => t.IsChildOf(f.t))) continue;
                found.Add((t, n.Substring("WG_Sandbag".Length)));
            }
            var buildingBoxes = All(scene).Where(t => t.gameObject.activeInHierarchy && (t.name == "COL_Sandbags" || t.name.StartsWith("COL_GuardSandbags")))
                .SelectMany(t => t.GetComponents<BoxCollider>()).Where(c => c.enabled).ToList();
            int i = 0;
            foreach (var (t, kind) in found)
            {
                var path = PathOf(t);
                var b = LocalBounds(t.gameObject);
                var flat = Quaternion.Euler(0, t.eulerAngles.y, 0);
                var centre = t.position + flat * new Vector3(b.center.x, 0, b.center.z);
                centre.y = t.position.y + b.min.y;
                bool remains = path.Contains("Line remains");
                bool building = path.Contains("Ward building");
                string label = $"{kind} {i++:00}";
                Off(t.gameObject);
                switch (kind)
                {
                    case "Wall2mHigh":
                        AddBox(Spawn("SR_BarrierB", root, centre, flat, label)); break;
                    case "CurveHigh":
                        for (int k = 0; k < 2; k++)
                        {
                            float a = (22.5f + 45 * k) * Mathf.Deg2Rad;
                            var local = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * 1.55f;
                            var p = t.position + flat * local; p.y = centre.y;
                            var yaw = Mathf.Atan2(-Mathf.Cos(a), -Mathf.Sin(a)) * Mathf.Rad2Deg;
                            AddBox(Spawn("SR_BarrierB", root, p, flat * Quaternion.Euler(0, yaw, 0), label + (k == 0 ? " a" : " b")));
                        }
                        break;
                    case "Wall2mLow":
                        if (remains) Spawn("SR_BarrierA", root, centre + Vector3.down * .55f, flat * Quaternion.Euler(0, 4, 5), label);
                        else if (building) AddBox(Spawn("SR_BarrierA", root, centre, flat, label));
                        else AddBox(Spawn("SR_BarrierA", root, centre + Vector3.down * .33f, flat * Quaternion.Euler(0, 3, 0), label));
                        break;
                    case "Pile":
                        if (remains) Spawn("SR_BarrierA", root, centre + Vector3.down * .56f, flat * Quaternion.Euler(0, -14, 12), label);
                        break;
                }
                rec.notes.Add($"{kind}: {path}");
            }
            foreach (var c in buildingBoxes) Off(c);
            // the range's loose weights are tied sacks by asset but sandbags by name and use
            foreach (var t in All(scene).Where(IsRangeSandSack).ToList()) Off(t.gameObject);
        }

        static bool IsRangeSandSack(Transform t) => t.name == "Sand sack" && t.gameObject.activeInHierarchy && PathOf(t).Contains("Warden training range");

        // ------------------------------------------------------------------ bags baked into other meshes
        static Transform BakedOwner(Transform t)
        {
            for (; t; t = t.parent)
            {
                var n = InstanceName(t);
                if (n != null && Baked.Contains(n)) return t;
            }
            return null;
        }

        static List<int> BagSlots(MeshRenderer r, Mesh m)
        {
            var mats = r.sharedMaterials; var slots = new List<int>();
            for (int i = 0; i < Mathf.Min(mats.Length, m.subMeshCount); i++)
                if (mats[i] && BagMaterials.Contains(mats[i].name) && m.GetIndexCount(i) > 0) slots.Add(i);
            return slots;
        }

        static void BakedBags(Scene scene, Transform root)
        {
            var copies = new Dictionary<string, Mesh>();
            var bags = new Dictionary<Transform, List<Vector3>>();
            var most = new Dictionary<Transform, long>();
            var work = new List<(MeshRenderer r, MeshFilter f, List<int> slots)>();
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)))
            {
                if (!r.gameObject.activeInHierarchy || !r.enabled) continue;
                var f = r.GetComponent<MeshFilter>(); if (!f || !f.sharedMesh) continue;
                var slots = BagSlots(r, f.sharedMesh); if (slots.Count == 0) continue;
                var owner = BakedOwner(r.transform); if (!owner) continue;
                work.Add((r, f, slots));
                long n = slots.Sum(s => (long)f.sharedMesh.GetIndexCount(s));
                if (most.TryGetValue(owner, out var had) && had >= n) continue;
                // the most detailed LOD is the one measured for what replaces the bags
                var v = f.sharedMesh.vertices; var pts = new List<Vector3>();
                var toOwner = owner.worldToLocalMatrix * f.transform.localToWorldMatrix;
                foreach (var s in slots) foreach (var ix in f.sharedMesh.GetIndices(s).Distinct()) pts.Add(toOwner.MultiplyPoint3x4(v[ix]));
                most[owner] = n; bags[owner] = pts;
            }
            Folder(ArtRoot + "/NoBags");
            foreach (var (r, f, slots) in work)
            {
                var src = f.sharedMesh;
                if (slots.Count >= src.subMeshCount) { Off(r); continue; }
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(src, out string guid, out long fid);
                var key = $"{guid.Substring(0, 8)}_{(ulong)fid:x}";
                if (!copies.TryGetValue(key, out var copy))
                {
                    var path = $"{ArtRoot}/NoBags/{key}.asset";
                    var fresh = UnityEngine.Object.Instantiate(src);
                    var so = new SerializedObject(fresh); so.FindProperty("m_IsReadable").boolValue = true; so.ApplyModifiedPropertiesWithoutUndo();
                    foreach (var s in slots) fresh.SetTriangles(Array.Empty<int>(), s, false);
                    fresh.name = key;
                    copy = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                    if (copy) { EditorUtility.CopySerialized(fresh, copy); EditorUtility.SetDirty(copy); UnityEngine.Object.DestroyImmediate(fresh); }
                    else { AssetDatabase.CreateAsset(fresh, path); copy = fresh; }
                    copies[key] = copy;
                }
                rec.changes.Add(new Change { id = Id(f), path = PathOf(f.transform), kind = "mesh", mesh = Id(src) });
                f.sharedMesh = copy; Dirty(f);
            }
            var concrete = AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/WestGate/Materials/WG_Concrete.mat");
            var sand = AssetDatabase.FindAssets("TR_SandFill t:Material").Select(g => AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(g))).FirstOrDefault();
            if (!concrete || !sand) throw new Exception("Fill materials not found");
            foreach (var kv in bags) Replace(kv.Key, kv.Value, root, concrete, sand);
        }

        static Bounds BoundsOf(IList<Vector3> pts)
        {
            var b = new Bounds(pts[0], Vector3.zero);
            foreach (var p in pts) b.Encapsulate(p);
            return b;
        }

        /// Groups of points whose 0.15 m ground cells touch.
        static List<List<Vector3>> Clusters(List<Vector3> pts)
        {
            var cells = pts.GroupBy(p => new Vector2Int(Mathf.FloorToInt(p.x / .15f), Mathf.FloorToInt(p.z / .15f))).ToDictionary(g => g.Key, g => g.ToList());
            var left = new HashSet<Vector2Int>(cells.Keys); var result = new List<List<Vector3>>();
            while (left.Count > 0)
            {
                var first = left.First(); left.Remove(first);
                var todo = new Queue<Vector2Int>(); todo.Enqueue(first); var got = new List<Vector3>();
                while (todo.Count > 0)
                {
                    var c = todo.Dequeue(); got.AddRange(cells[c]);
                    for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++)
                        if (left.Remove(c + new Vector2Int(x, z))) todo.Enqueue(c + new Vector2Int(x, z));
                }
                result.Add(got);
            }
            return result;
        }

        static void Replace(Transform owner, List<Vector3> pts, Transform root, Material concrete, Material sand)
        {
            var name = InstanceName(owner);
            if (name.StartsWith("RT_") || name.StartsWith("SS_"))
            {
                foreach (var c in Clusters(pts))
                {
                    var b = BoundsOf(c);
                    var size = new Vector3(Mathf.Max(.2f, b.size.x * .78f), Mathf.Max(.1f, b.size.y * .9f), Mathf.Max(.2f, b.size.z * .78f));
                    Block(owner, root, new Vector3(b.center.x, b.min.y + size.y / 2, b.center.z), size, concrete, name + " ballast");
                }
            }
            else if (name == "TR_CoverBarricade")
            {
                var b = BoundsOf(pts);
                Block(owner, root, new Vector3(b.center.x, .09f, b.center.z), new Vector3(b.size.x * .94f, .2f, b.size.z * .7f), concrete, name + " kerb");
            }
            else if (name == "TR_BlastWall")
            {
                var b = BoundsOf(pts);
                Block(owner, root, new Vector3(0, b.min.y - .1f, 0), new Vector3(b.size.x * .97f, .2f, .5f), sand, name + " sand fill");
                foreach (var c in owner.GetComponentsInChildren<BoxCollider>()) Top(c, 1.13f);
            }
            else if (name.StartsWith("WL_GateBastion"))
            {
                var boxes = owner.GetComponentsInChildren<BoxCollider>();
                var deck = boxes.First(c => c.name == "COL_GunPlatform");
                var at = owner.InverseTransformPoint(deck.transform.TransformPoint(deck.center));
                var under = pts.Where(p => p.y < .62f && Mathf.Abs(p.x - at.x) < .85f && Mathf.Abs(p.z - at.z) < 1.0f).ToList();
                if (under.Count > 0)
                {
                    var b = BoundsOf(under);
                    Block(owner, root, b.center, new Vector3(b.size.x * .9f, b.size.y, b.size.z * .9f), concrete, name + " gun plinth");
                }
                else rec.notes.Add(name + ": no bags found under the gun deck");
                foreach (var c in boxes) if (c.name == "COL_BackRow" || c.name == "COL_Return") Top(c, 1.52f);
                if (name.EndsWith("N"))
                    AddBox(Spawn("SR_BarrierA", root, owner.TransformPoint(new Vector3(.965f, 1.0f, -1.45f)), owner.rotation, name + " gap barrier"));
            }
        }

        static void Block(Transform owner, Transform root, Vector3 centre, Vector3 size, Material mat, string label)
        {
            size = new Vector3(Mathf.Round(size.x * 100) / 100, Mathf.Round(size.y * 100) / 100, Mathf.Round(size.z * 100) / 100);
            Folder(ArtRoot + "/Blocks");
            var path = $"{ArtRoot}/Blocks/block_{size.x * 100:0}x{size.y * 100:0}x{size.z * 100:0}.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (!mesh) { mesh = Chamfered(size, Mathf.Min(.03f, size.y * .2f)); AssetDatabase.CreateAsset(mesh, path); }
            var g = new GameObject(label); g.transform.SetParent(root, false);
            g.transform.SetPositionAndRotation(owner.TransformPoint(centre), owner.rotation);
            g.AddComponent<MeshFilter>().sharedMesh = mesh;
            g.AddComponent<MeshRenderer>().sharedMaterial = mat;
        }

        static Mesh Chamfered(Vector3 size, float c)
        {
            var h = size / 2; var v = new List<Vector3>(); var uv = new List<Vector2>(); var tri = new List<int>();
            void Face(params Vector3[] p)
            {
                var n = Vector3.Cross(p[1] - p[0], p[2] - p[0]);
                if (Vector3.Dot(n, p.Aggregate(Vector3.zero, (a, b) => a + b)) < 0) { Array.Reverse(p); n = -n; }
                int s = v.Count;
                foreach (var q in p)
                {
                    v.Add(q);
                    uv.Add(Mathf.Abs(n.y) >= Mathf.Max(Mathf.Abs(n.x), Mathf.Abs(n.z)) ? new Vector2(q.x, q.z)
                        : Mathf.Abs(n.x) > Mathf.Abs(n.z) ? new Vector2(q.z, q.y) : new Vector2(q.x, q.y));
                }
                for (int i = 1; i + 1 < p.Length; i++) tri.AddRange(new[] { s, s + i, s + i + 1 });
            }
            // the point of corner (x, y, z) that lies on the face across `axis`
            Vector3 P(int x, int y, int z, int axis) => new Vector3(x * (h.x - (axis == 0 ? 0 : c)), y * (h.y - (axis == 1 ? 0 : c)), z * (h.z - (axis == 2 ? 0 : c)));
            var signs = new[] { -1, 1 };
            foreach (var a in signs)
            {
                Face(P(a, -1, -1, 0), P(a, 1, -1, 0), P(a, 1, 1, 0), P(a, -1, 1, 0));
                Face(P(-1, a, -1, 1), P(1, a, -1, 1), P(1, a, 1, 1), P(-1, a, 1, 1));
                Face(P(-1, -1, a, 2), P(1, -1, a, 2), P(1, 1, a, 2), P(-1, 1, a, 2));
                foreach (var b in signs)
                {
                    Face(P(a, b, -1, 0), P(a, b, 1, 0), P(a, b, 1, 1), P(a, b, -1, 1));
                    Face(P(a, -1, b, 0), P(a, 1, b, 0), P(a, 1, b, 2), P(a, -1, b, 2));
                    Face(P(-1, a, b, 1), P(1, a, b, 1), P(1, a, b, 2), P(-1, a, b, 2));
                    foreach (var d in signs) Face(P(a, b, d, 0), P(a, b, d, 1), P(a, b, d, 2));
                }
            }
            var m = new Mesh { name = "Clutter block" };
            m.SetVertices(v); m.SetUVs(0, uv); m.SetTriangles(tri, 0);
            m.RecalculateNormals(); m.RecalculateTangents(); m.RecalculateBounds(); m.RecalculateUVDistributionMetrics();
            return m;
        }

        // ------------------------------------------------------------------ keep-clear and placement
        class Space3
        {
            public List<(string name, Vector3 a, Vector3 b)> routes = new List<(string, Vector3, Vector3)>();
            public List<(string name, Vector3 p, float r)> points = new List<(string, Vector3, float)>();
            public List<(string name, float x0, float x1, float z0, float z1)> doors = new List<(string, float, float, float, float)>();
            public List<Bounds> small = new List<Bounds>();
        }
        class Door { public string name; public float x0, x1, z0, z1; }

        static Space3 Survey(Scene scene, Transform own)
        {
            var s = new Space3();
            foreach (var t in All(scene))
            {
                if (own && t.IsChildOf(own)) continue;
                if (t.name.EndsWith(" route") && t.childCount > 0)
                    for (int i = 0; i < t.childCount; i++) s.routes.Add((t.name, t.GetChild(i).position, t.GetChild((i + 1) % t.childCount).position));
                if (!t.gameObject.activeInHierarchy) continue;
                if (t.name.StartsWith("npc_") && !t.name.EndsWith(" route")) s.points.Add((t.name, t.position, 1.2f));
                else if (t.parent && t.parent.name == "Landmarks") s.points.Add((t.name, t.position, 1.0f));
                else if (t.name == "Lattice interaction" || t.name == "Ring interaction") s.points.Add((t.name, t.position, 3f));
            }
            foreach (var d in JsonConvert.DeserializeObject<List<Door>>(File.ReadAllText(Path.Combine(Here, "clear.json"))))
                s.doors.Add((d.name, d.x0, d.x1, d.z0, d.z1));
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(false)))
            {
                if (!r.enabled || (own && r.transform.IsChildOf(own))) continue;
                var b = r.bounds;
                if (b.size.y > .07f && b.size.x < 2.6f && b.size.z < 2.6f) s.small.Add(b);
            }
            return s;
        }

        static float Segment(Vector3 p, Vector3 a, Vector3 b)
        {
            p.y = a.y = b.y = 0;
            var d = b - a;
            float t = d.sqrMagnitude < 1e-6f ? 0 : Mathf.Clamp01(Vector3.Dot(p - a, d) / d.sqrMagnitude);
            return Vector3.Distance(p, a + d * t);
        }

        /// Why (x, z) will not take the prop, or null; pos = where it would stand.
        static string Blocked(Space3 s, Put put, Bounds b, float x, float z, out Vector3 pos)
        {
            pos = default;
            bool open = float.IsNaN(put.y);
            var rot = Quaternion.Euler(0, put.yaw, 0);
            var hits = Physics.RaycastAll(new Vector3(x, open ? 40 : put.y + 1.1f, z), Vector3.down, open ? 60 : 3f, ~0, QueryTriggerInteraction.Ignore);
            if (hits.Length == 0) return "no ground";
            var hit = open ? hits.OrderBy(h => h.point.y).First() : hits.OrderBy(h => h.distance).First();
            if (!open && Mathf.Abs(hit.point.y - put.y) > .45f) return "standing on " + hit.collider.name;
            float low = hit.point.y, high = hit.point.y;
            for (int i = 0; i < 4; i++)
            {
                var o = rot * new Vector3(((i & 1) == 0 ? -1 : 1) * b.extents.x * .9f, 0, ((i & 2) == 0 ? -1 : 1) * b.extents.z * .9f);
                if (!hit.collider.Raycast(new Ray(new Vector3(x, hit.point.y + 1, z) + o, Vector3.down), out var h, 2.2f)) return "over an edge";
                low = Mathf.Min(low, h.point.y); high = Mathf.Max(high, h.point.y);
            }
            if (high - low > (put.prop == "concrete_barrier" ? .3f : .14f)) return "uneven ground";
            var p = new Vector3(x, low, z);
            var centre = new Vector3(x, low + b.center.y, z) + rot * new Vector3(b.center.x, 0, b.center.z);
            float lift = high - low + .04f;
            var half = new Vector3(b.extents.x + .03f, Mathf.Max(.01f, b.extents.y - lift / 2), b.extents.z + .03f);
            foreach (var c in Physics.OverlapBox(centre + Vector3.up * lift / 2, half, rot, ~0, QueryTriggerInteraction.Ignore))
                if (c != hit.collider) return "collider " + c.name;
            float reach = Mathf.Max(b.extents.x, b.extents.z);
            var ex = rot * new Vector3(b.extents.x, 0, 0); var ez = rot * new Vector3(0, 0, b.extents.z);
            var world = new Bounds(centre, new Vector3(2 * (Mathf.Abs(ex.x) + Mathf.Abs(ez.x)), b.size.y, 2 * (Mathf.Abs(ex.z) + Mathf.Abs(ez.z))) * .9f);
            foreach (var o in s.small) if (o.Intersects(world)) return "prop in the way";
            foreach (var (n, a, e) in s.routes) if (Segment(p, a, e) < reach + .7f) return "route " + n;
            foreach (var (n, q, r) in s.points)
                if (Mathf.Abs(q.y - low) < 3 && Vector2.Distance(new Vector2(q.x, q.z), new Vector2(x, z)) < r + reach * .5f) return "point " + n;
            foreach (var d in s.doors) if (x + reach > d.x0 && x - reach < d.x1 && z + reach > d.z0 && z - reach < d.z1) return "opening " + d.name;
            pos = p;
            return null;
        }

        static void Props(Scene scene, Transform root)
        {
            Physics.SyncTransforms();
            var space = Survey(scene, root);
            var made = new Dictionary<string, GameObject>();
            foreach (var put in Puts)
            {
                var g = Spawn(put.prop, root, new Vector3(0, -500, 0), Quaternion.identity, put.key);
                var b = LocalBounds(g);
                if (put.on != null)
                {
                    if (!made.TryGetValue(put.on, out var under)) { rec.skipped.Add(put.key + ": nothing to stand on"); UnityEngine.Object.DestroyImmediate(g); continue; }
                    var top = LocalBounds(under).max.y;
                    g.transform.SetPositionAndRotation(under.transform.position + Vector3.up * (top - b.min.y - .003f), Quaternion.Euler(0, put.yaw, 0));
                    made[put.key] = g; rec.placed.Add($"{put.key} {put.prop} on {put.on}");
                    continue;
                }
                string why = null; Vector3 pos = default; float moved = 0; bool ok = false;
                for (float r = 0; r <= put.search + .01f && !ok; r += .2f)
                {
                    int n = r < .1f ? 1 : Mathf.CeilToInt(r * 14);
                    for (int i = 0; i < n && !ok; i++)
                    {
                        float a = i * Mathf.PI * 2 / n;
                        var w = Blocked(space, put, b, put.x + Mathf.Cos(a) * r, put.z + Mathf.Sin(a) * r, out pos);
                        if (w == null) { ok = true; moved = r; } else if (why == null) why = w;
                    }
                }
                if (!ok) { rec.skipped.Add($"{put.key} {put.prop}: {why}"); UnityEngine.Object.DestroyImmediate(g); continue; }
                g.transform.SetPositionAndRotation(pos + Vector3.down * (b.min.y + .006f), Quaternion.Euler(0, put.yaw, 0));
                if (put.solid) AddBox(g);
                Physics.SyncTransforms();
                var taken = LocalBounds(g);
                space.small.Add(new Bounds(g.transform.TransformPoint(taken.center), taken.size));
                made[put.key] = g;
                rec.placed.Add($"{put.key} {put.prop} ({pos.x:0.00}, {pos.y:0.00}, {pos.z:0.00}) moved {moved:0.0}" + (why != null ? " from: " + why : ""));
            }
        }

        static void AddCameras(Scene scene)
        {
            var root = new GameObject(CamRootName);
            SceneManager.MoveGameObjectToScene(root, scene);
            foreach (var (name, p, at) in Cameras)
            {
                var pos = p;
                if (float.IsNaN(pos.y))
                {
                    var hits = Physics.RaycastAll(new Vector3(p.x, 40, p.z), Vector3.down, 60, ~0, QueryTriggerInteraction.Ignore);
                    pos.y = (hits.Length > 0 ? hits.Min(h => h.point.y) : 0) + 1.65f;
                }
                var g = new GameObject(name); g.transform.SetParent(root.transform, false);
                g.transform.SetPositionAndRotation(pos, Quaternion.LookRotation(at - pos));
                var c = g.AddComponent<Camera>(); c.enabled = false; c.fieldOfView = 55; c.nearClipPlane = .1f; c.farClipPlane = 1600;
            }
        }

        // ------------------------------------------------------------------ steps
        static string Fingerprint()
        {
            var c = UnityEngine.Object.FindAnyObjectByType<StaticRenderChunks>();
            return c ? StaticRenderChunksEditor.Fingerprint(c) : "";
        }

        static void Install()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (File.Exists(RecordPath)) { Restore(scene); EditorSceneManager.SaveScene(scene); }
            rec = new Rec();
            var before = Fingerprint();
            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, scene);
            Transform Group(string n) { var g = new GameObject(n); g.transform.SetParent(root.transform, false); return g.transform; }
            Modules(scene, Group("Sandbag replacements"));
            BakedBags(scene, Group("Ballast and fills"));
            Props(scene, Group("SimReady props"));
            AddCameras(scene);
            if (Fingerprint() != before) throw new Exception("A render-chunk source changed: not saved");
            AssetDatabase.SaveAssets();
            // the record first: a saved scene without its record could not be rolled back
            File.WriteAllText(RecordPath, JsonConvert.SerializeObject(rec, Formatting.Indented));
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("Scene not saved");
            Debug.Log($"WardClutterPass20261122 install: {rec.changes.Count} changes, placed {rec.placed.Count}, skipped {rec.skipped.Count}");
        }

        static void Restore(Scene scene)
        {
            var old = JsonConvert.DeserializeObject<Rec>(File.ReadAllText(RecordPath));
            var missing = new List<string>();
            for (int i = old.changes.Count - 1; i >= 0; i--)
            {
                var c = old.changes[i];
                var o = GlobalObjectId.TryParse(c.id, out var gid) ? GlobalObjectId.GlobalObjectIdentifierToObjectSlow(gid) : null;
                if (!o) { missing.Add(c.path); continue; }
                switch (c.kind)
                {
                    case "active": ((GameObject)o).SetActive(true); break;
                    case "renderer": ((Renderer)o).enabled = true; break;
                    case "collider": ((Collider)o).enabled = true; break;
                    case "box":
                        var b = (BoxCollider)o;
                        b.center = new Vector3(c.center[0], c.center[1], c.center[2]); b.size = new Vector3(c.size[0], c.size[1], c.size[2]);
                        break;
                    case "mesh":
                        var m = GlobalObjectId.TryParse(c.mesh, out var mid) ? GlobalObjectId.GlobalObjectIdentifierToObjectSlow(mid) as Mesh : null;
                        if (!m) { missing.Add(c.path + " (mesh)"); continue; }
                        ((MeshFilter)o).sharedMesh = m;
                        break;
                }
                Dirty(o);
                DropRedundantOverride(o, c.kind);
            }
            if (missing.Count > 0) throw new Exception("Rollback could not resolve: " + string.Join("; ", missing.Take(8)));
            foreach (var g in scene.GetRootGameObjects())
                if (g.name == RootName || g.name == CamRootName) UnityEngine.Object.DestroyImmediate(g);
        }

        /// A restored value that equals the prefab's own needs no override: without this a rollback leaves the scene dirty.
        static void DropRedundantOverride(UnityEngine.Object o, string kind)
        {
            if (!PrefabUtility.IsPartOfPrefabInstance(o)) return;
            var source = PrefabUtility.GetCorrespondingObjectFromSource(o);
            if (!source) return;
            var names = kind == "active" ? new[] { "m_IsActive" } : kind == "mesh" ? new[] { "m_Mesh" }
                : kind == "box" ? new[] { "m_Center", "m_Size" } : new[] { "m_Enabled" };
            foreach (var name in names)
            {
                var mine = new SerializedObject(o).FindProperty(name);
                var theirs = new SerializedObject(source).FindProperty(name);
                if (mine != null && theirs != null && mine.prefabOverride && SerializedProperty.DataEquals(mine, theirs))
                    PrefabUtility.RevertPropertyOverride(mine, InteractionMode.AutomatedAction);
            }
        }

        static void Rollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Restore(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("Scene not saved");
            File.Move(RecordPath, RecordPath.Replace(".json", "-rolledback-" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + ".json"));
        }

        static void Verify()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var problems = new List<string>(); var warnings = new List<string>();
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            var cams = scene.GetRootGameObjects().FirstOrDefault(g => g.name == CamRootName);
            if (!root) problems.Add("root missing");
            if (!cams || cams.GetComponentsInChildren<Camera>(true).Length != Cameras.Length) problems.Add("cameras missing");
            foreach (var t in All(scene))
            {
                if (!t.gameObject.activeInHierarchy) continue;
                var n = InstanceName(t);
                if (IsRangeSandSack(t)) problems.Add("live sand sack " + PathOf(t));
                if (n != null && n.StartsWith("WG_Sandbag")) problems.Add("live sandbag " + PathOf(t));
                var r = t.GetComponent<MeshRenderer>(); var f = t.GetComponent<MeshFilter>();
                if (!r || !r.enabled || !f || !f.sharedMesh || BagSlots(r, f.sharedMesh).Count == 0) continue;
                if (BakedOwner(t)) problems.Add("live baked bags " + PathOf(t));
                // anything else using a bag material is reported, so a sandbag the audit missed shows up
                else warnings.Add("bag material elsewhere: " + PathOf(t));
            }
            int colliders = 0;
            if (root)
            {
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (r.sharedMaterials.Any(m => !m || !m.shader || m.shader.name.Contains("InternalError"))) problems.Add("material " + PathOf(r.transform));
                    var f = r.GetComponent<MeshFilter>();
                    if (!f || !f.sharedMesh) problems.Add("mesh " + PathOf(r.transform));
                }
                var space = Survey(scene, root.transform);
                foreach (var c in root.GetComponentsInChildren<BoxCollider>())
                {
                    colliders++;
                    var p = c.transform.TransformPoint(c.center);
                    float reach = Mathf.Min(c.size.x, c.size.z) / 2;
                    foreach (var (n, a, b) in space.routes)
                        if (Mathf.Abs(a.y - p.y) < 2.5f && Segment(p, a, b) < reach + .4f) { problems.Add($"{c.name} on route {n}"); break; }
                    foreach (var (n, q, r) in space.points)
                        if (Mathf.Abs(q.y - p.y) < 2.5f && (c.ClosestPoint(q + Vector3.up * .4f) - (q + Vector3.up * .4f)).magnitude < .45f) problems.Add($"{c.name} on {n}");
                }
            }
            var chunks = UnityEngine.Object.FindAnyObjectByType<StaticRenderChunks>();
            if (chunks && chunks.sourceFingerprint != StaticRenderChunksEditor.Fingerprint(chunks)) problems.Add("chunk fingerprint changed");
            File.WriteAllText(Path.Combine(Here, "verify.json"),
                JsonConvert.SerializeObject(new { pass = problems.Count == 0, colliders, problems, warnings }, Formatting.Indented));
            Debug.Log($"WardClutterPass20261122 verify: {(problems.Count == 0 ? "PASS" : "FAIL")} {problems.Count} problems");
            if (problems.Count > 0) throw new Exception(string.Join("; ", problems.Take(10)));
        }

        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                int i = Array.IndexOf(args, "--steps");
                if (i < 0 || i + 1 >= args.Length) throw new Exception("--steps assets,install,verify | rollback");
                foreach (var step in args[i + 1].Split(','))
                {
                    if (step == "assets") Assets();
                    else if (step == "install") Install();
                    else if (step == "verify") Verify();
                    else if (step == "rollback") Rollback();
                    else throw new Exception("Unknown step " + step);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
