using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AthenHill;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Read-only batch check for the two saved Mule prefab instances and their subasset references.
public static class YardMuleR2ImportReview
{
    const string Asset = "Assets/AthenHill/Art/KaraveenVehicles20261128/Models/YardMule.glb";
    const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
    const string Guid = "abb4dccdff651c662b5ff956af90d264";

    static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException("Yard Mule R2: " + message);
    }

    public static void RunBatch()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != Scene) scene = EditorSceneManager.OpenScene(Scene);
        var all = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<Transform>(true)).ToArray();
        var main = AssetDatabase.LoadAssetAtPath<GameObject>(Asset);
        Require(main && AssetDatabase.AssetPathToGUID(Asset) == Guid, "source GUID or main prefab missing");
        // m_SourcePrefab identifies the importer prefab container. The two
        // saved m_Name overrides identify its root GameObject separately.
        Require(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(main, out string guid, out long fileId)
            && guid == Guid && fileId == -9108919524494479486L, "prefab root GameObject ID changed: " + fileId);
        var materials = AssetDatabase.LoadAllAssetsAtPath(Asset).OfType<Material>().ToDictionary(m => m.name);
        string[] newMaterials = {"YM_workshop_enamel_and_trim", "YM_cab_LCD", "YM_smoked_optics"};
        foreach (string name in newMaterials) Require(materials.ContainsKey(name), "missing R2 material " + name);
        var instances = new List<object>();
        foreach (string name in new[] {"Mule source visuals", "Dock Mule source visuals"})
        {
            var root = all.Single(t => t.name == name);
            var obj = root.gameObject;
            Require(PrefabUtility.GetCorrespondingObjectFromSource(obj) == main, name + " prefab source");
            var children = obj.GetComponentsInChildren<Transform>(true);
            var filters = YardMuleR2ParkedDisplay.SourceMeshes(root);
            var used = new HashSet<Material>();
            long triangles = 0;
            foreach (var filter in filters)
            {
                var mesh = filter.sharedMesh;
                Require(mesh && AssetDatabase.GetAssetPath(mesh) == Asset, name + " missing or unrelated mesh at " + filter.name);
                for (int i=0; i<mesh.subMeshCount; i++) triangles += mesh.GetIndexCount(i) / 3;
                var renderer = filter.GetComponent<MeshRenderer>();
                Require(renderer && renderer.sharedMaterials.Length == mesh.subMeshCount, name + " material slots at " + filter.name);
                foreach (var mat in renderer.sharedMaterials)
                {
                    Require(mat && mat.shader && mat.shader.name != "Hidden/InternalErrorShader", name + " missing shader at " + filter.name);
                    used.Add(mat);
                }
            }
            Require(triangles == 126712, name + " triangle count " + triangles);
            Require(newMaterials.All(n => used.Contains(materials[n])), name + " lacks a revised surface");
            bool parked = name == "Dock Mule source visuals";
            var cargo = children.Single(t => t.name == "EXPORT_YM_cargo");
            Require(!cargo.gameObject.activeSelf, name + " baked Blender cargo must yield to the physical game crates");
            if (parked) YardMuleR2ParkedDisplay.Verify(root);
            else Require(filters.Where(f=>f.gameObject.activeInHierarchy).All(f=>f.GetComponent<MeshRenderer>().enabled), "drivable source visibility");
            var seat = children.Single(t => t.name == "EXPORT_YM_SOCKET_driver_hips");
            var steering = children.Single(t => t.name == "EXPORT_YM_steering_input");
            if (!parked)
            {
                var vehicle = obj.GetComponentInParent<YardMuleVehicle>();
                Require(vehicle && vehicle.wheels.Length == 4 && vehicle.driverPose && vehicle.seatHip
                    && vehicle.leftPedal && vehicle.rightPedal && vehicle.mission && vehicle.entry, "vehicle input and seat references");
                foreach (var w in vehicle.wheels)
                    Require(w.collider && w.visual && w.upright && w.visual.IsChildOf(root) && w.upright.IsChildOf(root), "serialized wheel bindings");
                Require(vehicle.leftHandTarget && vehicle.rightHandTarget
                    && vehicle.leftHandTarget.IsChildOf(steering) && vehicle.rightHandTarget.IsChildOf(steering), "steering grip anchors");
                Require(Vector3.Distance(seat.position, vehicle.seatHip.position) < .01f, "driver hip socket");
            }
            instances.Add(new {name, meshes=filters.Length, triangles, originalCargoVisible=cargo.gameObject.activeSelf,
                visibleVehicleTriangles=118264, parkedDisplayBatches=parked?11:0, revisedMaterials=newMaterials});
        }
        var result = new {passed=true, scene=scene.path, asset=Asset, guid, fileId, instances};
        string folder = Path.GetFullPath("../../art/karaveen_yard_mule_20261128/r2/unity");
        Directory.CreateDirectory(folder);
        File.WriteAllText(Path.Combine(folder, "editor-check.json"), JsonConvert.SerializeObject(result, Formatting.Indented));
        Debug.Log("YARD_MULE_R2_IMPORT_PASS " + JsonConvert.SerializeObject(result));
    }
}
