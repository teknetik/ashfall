using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

public static class YardMuleR2ParkedDisplay
{
    internal const string ModelPath = "Assets/AthenHill/Art/KaraveenVehicles20261128/Models/YardMule.glb";
    const string MeshFolder = "Assets/AthenHill/Art/KaraveenVehicles20261128/Meshes/";
    const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
    const string BatchGroup = "Editable static display batches";
    const string Optics = "YM_smoked_optics";

    static string SlotName(Material material)
    {
        switch (material.name)
        {
            case "YM_workshop_enamel_and_trim": return "YM_seat.001";
            case "YM_cab_LCD": return "YM_display.001";
            default: return material.name;
        }
    }

    internal static MeshFilter[] SourceMeshes(Transform root)
    {
        return root.GetComponentsInChildren<MeshFilter>(true)
            .Where(f => f.sharedMesh && AssetDatabase.GetAssetPath(f.sharedMesh) == ModelPath).ToArray();
    }

    static Dictionary<Material,List<CombineInstance>> RenderGroups(Transform root)
    {
        var groups=new Dictionary<Material,List<CombineInstance>>();
        foreach(var f in SourceMeshes(root).Where(f => f.gameObject.activeInHierarchy))
        {
            var mesh=f.sharedMesh;
            var mats=f.GetComponent<MeshRenderer>().sharedMaterials;
            if(mats.Length!=mesh.subMeshCount) throw new Exception("Unexpected submesh/material count on "+f.name);
            for(int i=0;i<mats.Length;i++)
            {
                if(!mats[i])throw new Exception("Missing material on "+f.name);
                if(!groups.TryGetValue(mats[i],out var instances)) groups.Add(mats[i],instances=new List<CombineInstance>());
                instances.Add(new CombineInstance{mesh=mesh, subMeshIndex=i, transform=root.worldToLocalMatrix*f.transform.localToWorldMatrix});
            }
        }
        if(groups.Count!=11 || !groups.Keys.Any(m=>m.name=="YM_cab_LCD"))
            throw new Exception("Expected eleven R2 empty-bed batch materials");
        return groups;
    }

    static Mesh Combine(List<CombineInstance> instances,string name)
    {
        var mesh=new Mesh{name=name,indexFormat=IndexFormat.UInt32};
        mesh.CombineMeshes(instances.ToArray(),true,true);
        mesh.RecalculateBounds();
        mesh.RecalculateUVDistributionMetrics();
        return mesh;
    }

    public static void RebuildBatch()
    {
        if(EditorApplication.isPlaying) throw new InvalidOperationException("Use Edit Mode");
        Scene scene=SceneManager.GetActiveScene();
        if(scene.path!=ScenePath) scene=EditorSceneManager.OpenScene(ScenePath);
        var parked=scene.GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<Transform>(true)).Single(t=>t.name=="Dock Mule source visuals");
        var parent=parked.Find(BatchGroup);
        var cargo=parked.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="EXPORT_YM_cargo");
        if(!parent || cargo.gameObject.activeSelf)throw new Exception("Unexpected parked model");
        var groups=RenderGroups(parked);
        var slots=groups.Keys.Select(SlotName).ToHashSet();
        if(slots.Count!=groups.Count || parent.Cast<Transform>().Any(t=>!slots.Contains(t.name)))throw new Exception("Unexpected existing parked display slots");

        foreach(var pair in groups)
        {
            var slot=SlotName(pair.Key);
            var t=parent.Find(slot);
            var assetPath=MeshFolder+"DisplayMule_"+slot+".asset";
            var asset=AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
            if(!t && slot!=Optics)throw new Exception("Missing existing display slot "+slot);
            if(t && (!asset || !t.TryGetComponent(out MeshFilter check) || check.sharedMesh!=asset))
                throw new Exception("Unexpected existing mesh binding "+slot);
        }

        var backup=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),".local/state/ward-programme/mule-finish-20261129/integration/parked-before");
        Directory.CreateDirectory(backup);
        foreach(var file in Directory.GetFiles(MeshFolder,"DisplayMule*").Concat(new[]{ScenePath}))
        {
            var copy=Path.Combine(backup,Path.GetFileName(file));
            if(!File.Exists(copy)) File.Copy(file,copy);
        }
        foreach(var pair in groups)
        {
            var slot=SlotName(pair.Key);
            var t=parent.Find(slot);
            if(!t)
            {
                t=new GameObject(slot).transform;
                t.SetParent(parent,false);
                t.gameObject.layer=parent.GetChild(0).gameObject.layer;
                t.gameObject.AddComponent<MeshFilter>();
                t.gameObject.AddComponent<MeshRenderer>();
            }
            var mesh=Combine(pair.Value,"DisplayMule_"+slot);
            var path=MeshFolder+mesh.name+".asset";
            var asset=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(asset)
            {
                EditorUtility.CopySerialized(mesh,asset);
                Object.DestroyImmediate(mesh);
                EditorUtility.SetDirty(asset);
            }
            else
            {
                AssetDatabase.CreateAsset(mesh,path);
                asset=mesh;
            }
            var mf=t.GetComponent<MeshFilter>();var mr=t.GetComponent<MeshRenderer>();
            mf.sharedMesh=asset;mr.sharedMaterial=pair.Key;
            EditorUtility.SetDirty(mf);EditorUtility.SetDirty(mr);
        }
        foreach(var f in SourceMeshes(parked).Where(f=>f.gameObject.activeInHierarchy))
        {
            var renderer=f.GetComponent<MeshRenderer>();
            if(renderer.enabled)
            {
                renderer.enabled=false;
                PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
            }
        }
        Verify(parked);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(scene);
        if(!EditorSceneManager.SaveScene(scene))throw new Exception("Could not save parked batch bindings");
        Debug.Log("YARD_MULE_R2_PARKED_REBAKED");
    }

    internal static void Verify(Transform root)
    {
        var parent=root.Find(BatchGroup);
        var groups=RenderGroups(root);
        if(!parent || parent.childCount!=groups.Count)throw new Exception("Missing parked display batch slots");
        if(SourceMeshes(root).Any(f=>f.gameObject.activeInHierarchy && f.GetComponent<MeshRenderer>().enabled))
            throw new Exception("Duplicate parked source geometry enabled");
        long total=0;
        foreach(var pair in groups)
        {
            var t=parent.Find(SlotName(pair.Key));
            if(!t || !t.gameObject.activeInHierarchy || !t.GetComponent<MeshRenderer>().enabled ||
               t.GetComponent<MeshRenderer>().sharedMaterial!=pair.Key)throw new Exception("Parked batch material/visibility "+pair.Key.name);
            var stored=t.GetComponent<MeshFilter>().sharedMesh;
            var expected=Combine(pair.Value,"Review");
            try
            {
                if(!stored||stored.vertexCount!=expected.vertexCount || !expected.GetIndices(0).SequenceEqual(stored.GetIndices(0)))
                    throw new Exception("Parked batch topology "+pair.Key.name);
                var a=stored.vertices;var b=expected.vertices;
                var uvA=stored.uv;var uvB=expected.uv;
                if(uvA.Length!=a.Length || uvB.Length!=a.Length)throw new Exception("Parked batch UVs "+pair.Key.name);
                for(int i=0;i<a.Length;i++)
                    if((a[i]-b[i]).sqrMagnitude>0.00000001f || (uvA[i]-uvB[i]).sqrMagnitude>0.00000001f)
                        throw new Exception("Parked batch vertices/UVs "+pair.Key.name);
                total+=stored.GetIndexCount(0)/3;
            }
            finally{Object.DestroyImmediate(expected);}
        }
        if(total!=118264)throw new Exception("Unexpected visible parked triangle count "+total);
    }
}
