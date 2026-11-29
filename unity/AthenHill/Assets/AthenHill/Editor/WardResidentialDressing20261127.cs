using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    // Saved scene/prefab authoring only. Shared Ward materials and dressing kit; no runtime generation.
    public static class WardResidentialDressing20261127
    {
        const string ScenePath="Assets/AthenHill/Scenes/AthenHill.unity";
        const string BaseRoot="Ward residential greybox (20261127)";
        public const string RootName="Residential household dressing (20261127)";
        const string Art="Assets/AthenHill/Art/ResidentialDressing20261127";
        const string Record="../../art/ward_residential_dressing_20261127/";
        const string Evidence="../evidence/residential_dressing/20261127/";
        const string Recovery=Evidence+"geometry-recovery.json";
        const string MaterialRecovery=Evidence+"material-recovery.json";
        static Transform Group(string name,Transform parent) {var t=new GameObject(name).transform;t.SetParent(parent,false);return t;}
        static Transform Root()=>GameObject.Find(BaseRoot)?.transform ?? throw new Exception("Residential block missing");
        static void Write(string name,object data){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(data,Formatting.Indented));}
        static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
        static void Gate()
        {
            foreach(var file in new[]{"delivery-audit.json","delivery-audit-lod1.json"})
                if(!(bool)JObject.Parse(File.ReadAllText(Record+"review/"+file))["pass"])throw new Exception("Unresolved Blender audit: "+file);
        }
        static Material Shared(string name)
        {
            string folder=name.StartsWith("VH_")?"VanguardHall":"WardShops";
            return AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat") ?? throw new Exception("Shared material missing: "+name);
        }
        static void SaveFinishMaterials(Dictionary<string,Material[]> materials)
        {
            const string path="Assets/AthenHill/Art/ResidentialGreybox20261127/ResidentialFinish.prefab";
            var contents=PrefabUtility.LoadPrefabContents(path);
            try
            {
                foreach(var f in contents.GetComponentsInChildren<MeshFilter>())
                {
                    if(!materials.TryGetValue(f.name,out var values))throw new Exception("Finish material map incomplete: "+f.name);
                    var r=f.GetComponent<Renderer>();r.sharedMaterials=values;PrefabUtility.RecordPrefabInstancePropertyModifications(r);
                }
                PrefabUtility.SaveAsPrefabAsset(contents,path);
            }
            finally{PrefabUtility.UnloadPrefabContents(contents);}
        }
        static object Architecture(bool recover)
        {
            Gate();Directory.CreateDirectory(Art+"/Recovery");AssetDatabase.Refresh();
            var map=new Dictionary<string,Mesh>();var materials=new Dictionary<string,Material[]>();
            for(int i=0;i<2;i++)
            {
                string path=Art+"/Architecture/Residential_LOD"+i+".glb";
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(path) ?? throw new Exception("Architecture did not import: "+path);
                foreach(var f in model.GetComponentsInChildren<MeshFilter>())
                {map.Add(f.name,f.sharedMesh);materials.Add(f.name,f.GetComponent<Renderer>().sharedMaterials.Select(m=>Shared(m.name)).ToArray());}
            }
            var finish=Root().Find("Residential finish (Blender)") ?? throw new Exception("Residential finish missing");
            var record=new JArray();var oldMaterials=new JArray();int count=0;
            foreach(var f in finish.GetComponentsInChildren<MeshFilter>())
            {
                string path=AssetDatabase.GetAssetPath(f.sharedMesh);
                if(!path.StartsWith("Assets/AthenHill/Art/ResidentialGreybox20261127/Meshes/"))throw new Exception("Refusing imported mesh overwrite: "+path);
                if(!map.TryGetValue(f.name,out var source))throw new Exception("Architecture mesh name changed: "+f.name);
                string backup=Art+"/Recovery/"+Path.GetFileName(path);
                if(recover && !AssetDatabase.LoadAssetAtPath<Mesh>(backup) && !AssetDatabase.CopyAsset(path,backup))throw new Exception("Recovery copy failed: "+path);
                record.Add(new JObject{["target"]=path,["backup"]=backup});
                var renderer=f.GetComponent<Renderer>();
                oldMaterials.Add(new JObject{["mesh"]=path,["materials"]=new JArray(renderer.sharedMaterials.Select(m=>AssetDatabase.GetAssetPath(m)))});
                renderer.sharedMaterials=materials[f.name];PrefabUtility.RecordPrefabInstancePropertyModifications(renderer);
                EditorUtility.CopySerialized(source,f.sharedMesh);f.sharedMesh.name=source.name+"_StreamingMetrics";
                f.sharedMesh.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(f.sharedMesh);count++;
            }
            if(recover && !File.Exists(Recovery))Write("geometry-recovery.json",record);
            if(!File.Exists(MaterialRecovery))Write("material-recovery.json",oldMaterials);
            SaveFinishMaterials(materials);Save();return new{refreshed=count,originalSourceGlbs="untouched",recovery=Recovery};
        }
        static void Collider(Transform parent,string name,Vector3 center,Vector3 size)
        {var t=Group(name,parent);var c=t.gameObject.AddComponent<BoxCollider>();c.center=center;c.size=size;}
        static void Balconies(Transform parent)
        {
            var g=Group("Balcony collision proxies",parent);
            foreach(var b in new[]{new Vector3(-15.6f,3.12f,-60.75f),new Vector3(-2.4f,3.12f,-69.75f)})
            {
                bool west=b.x<-9;float front=west?-15.135f:-2.865f;
                Collider(g,"Balcony deck",b,new Vector3(1.05f,.16f,2.5f));
                Collider(g,"Balcony front rail",new Vector3(front,3.735f,b.z),new Vector3(.06f,1.07f,2.5f));
                foreach(float z in new[]{b.z-1.2f,b.z+1.2f})Collider(g,"Balcony side rail",new Vector3(b.x,3.735f,z),new Vector3(.96f,1.07f,.05f));
            }
        }
        static void Domestic(Transform parent)
        {
            var g=Group("Balconies and window textiles",parent);var lods=new List<LOD>();
            Directory.CreateDirectory(Art+"/Meshes");AssetDatabase.Refresh();
            for(int level=0;level<2;level++)
            {
                string path=Art+"/Models/Domestic_LOD"+level+".glb";AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var source=AssetDatabase.LoadAssetAtPath<GameObject>(path) ?? throw new Exception("Domestic model missing: "+path);
                var model=(GameObject)PrefabUtility.InstantiatePrefab(source);model.transform.SetParent(g,false);
                foreach(var f in model.GetComponentsInChildren<MeshFilter>())
                {
                    string dest=Art+"/Meshes/LOD"+level+"_"+f.name+".asset";var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(dest);
                    if(!mesh){mesh=Object.Instantiate(f.sharedMesh);AssetDatabase.CreateAsset(mesh,dest);}else EditorUtility.CopySerialized(f.sharedMesh,mesh);
                    mesh.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(mesh);f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);
                }
                foreach(var r in model.GetComponentsInChildren<Renderer>())
                {r.sharedMaterials=r.sharedMaterials.Select(m=>Shared(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
                lods.Add(new LOD(level==0?.18f:.012f,model.GetComponentsInChildren<Renderer>()));
            }
            var lod=g.gameObject.AddComponent<LODGroup>();lod.SetLODs(lods.ToArray());lod.RecalculateBounds();Balconies(parent);
        }
        static int Props(Transform parent)
        {
            var g=Group("Household plants and clutter",parent);int index=0;
            foreach(var j in JObject.Parse(File.ReadAllText(Record+"layout.json"))["props"])
            {
                string id=(string)j["id"];var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Prefabs/StreetDressing/SD_"+id+".prefab") ?? throw new Exception("Dressing kit missing: "+id);
                var ob=(GameObject)PrefabUtility.InstantiatePrefab(prefab);ob.name=(++index).ToString("D2")+" "+id+" ("+(string)j["support"]+")";
                ob.transform.SetParent(g,false);var p=j["position"].Values<float>().ToArray();
                ob.transform.position=new Vector3(p[0],p[1],p[2]);ob.transform.rotation=Quaternion.Euler(0,(float)j["yaw"],0);ob.transform.localScale=Vector3.one*(float)j["scale"];
                var renderers=ob.GetComponentsInChildren<Renderer>();if(renderers.Length==0)throw new Exception("Empty prop "+id);
                float min=renderers.Min(r=>r.bounds.min.y);ob.transform.position+=Vector3.up*(p[1]-min);
                PrefabUtility.RecordPrefabInstancePropertyModifications(ob.transform);
            }
            return index;
        }
        static void Cameras(Transform parent)
        {
            var g=Group("Household dressing review cameras",parent);
            foreach(var s in new[]{("cam_residential_balcony_west",new Vector3(-11.2f,3.6f,-55.8f),new Vector3(-15.5f,3.75f,-60.75f)),("cam_residential_balcony_east",new Vector3(-8,3.1f,-65),new Vector3(-2.2f,3.7f,-69.75f))})
            {var t=Group(s.Item1,g);t.position=s.Item2;t.rotation=Quaternion.LookRotation(s.Item3-s.Item2);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
        }
        static object Install()
        {
            if(Root().Find(RootName))throw new Exception("Dressing already installed; use verify or explicit rollback first");
            Directory.CreateDirectory(Evidence);File.Copy(ScenePath,Evidence+"scene-before-dressing.unity",true);Architecture(true);
            var root=Group(RootName,Root());Domestic(root);int count=Props(root);Cameras(root);
            PrefabUtility.SaveAsPrefabAssetAndConnect(root.gameObject,Art+"/ResidentialHouseholdDressing.prefab",InteractionMode.AutomatedAction);
            Save();return new{props=count,balconies=2,textiles=9,materialPolicy="Shared Ward materials; no new lights"};
        }
        public static object Verify()
        {
            var root=Root().Find(RootName) ?? throw new Exception("Dressing missing");var problems=new List<string>();
            if(!PrefabUtility.IsPartOfPrefabInstance(root.gameObject))problems.Add("household prefab connection lost");
            var props=root.Find("Household plants and clutter");if(!props || props.childCount!=25)problems.Add("household prop roster changed");
            foreach(var r in root.GetComponentsInChildren<Renderer>())if(r.sharedMaterials.Any(m=>!m || !m.shader || m.shader.name.Contains("Error")))problems.Add("invalid material: "+r.name);
            if(root.GetComponentsInChildren<Light>().Length!=0)problems.Add("unexpected new lights");
            var finish=Root().Find("Residential finish (Blender)");
            var expectedMaterials=new Dictionary<string,string[]>();
            for(int i=0;i<2;i++)
            foreach(var f in AssetDatabase.LoadAssetAtPath<GameObject>(Art+"/Architecture/Residential_LOD"+i+".glb").GetComponentsInChildren<MeshFilter>())
                expectedMaterials.Add(f.name,f.GetComponent<Renderer>().sharedMaterials.Select(m=>m.name).ToArray());
            foreach(var f in finish.GetComponentsInChildren<MeshFilter>())
            {
                var r=f.GetComponent<Renderer>();
                if(!r.sharedMaterials.Select(m=>m.name).SequenceEqual(expectedMaterials[f.name]))problems.Add("source material order differs: "+f.name);
                if(r.sharedMaterials.Length!=f.sharedMesh.subMeshCount)problems.Add("submesh/material count differs: "+f.name);
                if(f.name.Contains("Windows") && !r.sharedMaterials.Any(m=>m.name=="WS_CladTeal"))problems.Add("balcony door material missing: "+f.name);
            }
            Physics.SyncTransforms();int samples=0;
            foreach(var segment in new[]{(new Vector3(-9,0,-51),new Vector3(-9,0,-69)),(new Vector3(-9,0,-58),new Vector3(2,0,-58))})
            {
                int n=Mathf.CeilToInt(Vector3.Distance(segment.Item1,segment.Item2)/.2f);
                for(int k=0;k<=n;k++)
                {var p=Vector3.Lerp(segment.Item1,segment.Item2,k/(float)n);samples++;foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.39f,p+Vector3.up*1.46f,.34f,~(1<<8),QueryTriggerInteraction.Ignore))if(c.transform.IsChildOf(root))problems.Add("dressing blocks route: "+c.name+" at "+p);}
            }
            var report=new{passed=problems.Count==0,problems,routeSamples=samples,props=props?props.childCount:0,colliders=root.GetComponentsInChildren<Collider>().Length};Write("verify.json",report);
            if(problems.Count>0)throw new Exception(string.Join("; ",problems));return report;
        }
        static object Rollback()
        {
            foreach(var j in JArray.Parse(File.ReadAllText(Recovery)))
            {var source=AssetDatabase.LoadAssetAtPath<Mesh>((string)j["backup"]) ?? throw new Exception("Recovery mesh missing");var target=AssetDatabase.LoadAssetAtPath<Mesh>((string)j["target"]) ?? throw new Exception("Derived target missing");EditorUtility.CopySerialized(source,target);EditorUtility.SetDirty(target);}
            if(File.Exists(MaterialRecovery))
            {
                var finish=Root().Find("Residential finish (Blender)");var restored=new Dictionary<string,Material[]>();
                foreach(var j in JArray.Parse(File.ReadAllText(MaterialRecovery)))
                foreach(var f in finish.GetComponentsInChildren<MeshFilter>())
                    if(AssetDatabase.GetAssetPath(f.sharedMesh)==(string)j["mesh"])
                    {var r=f.GetComponent<Renderer>();r.sharedMaterials=j["materials"].Values<string>().Select(p=>AssetDatabase.LoadAssetAtPath<Material>(p) ?? throw new Exception("Recovery material missing: "+p)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);restored.Add(f.name,r.sharedMaterials);}
                SaveFinishMaterials(restored);
            }
            var t=Root().Find(RootName);if(t)Object.DestroyImmediate(t.gameObject);Save();return "Restored pre-dressing derived meshes and removed household layer";
        }
        public static void RunBatch()
        {
            int code=0;try
            {EditorSceneManager.OpenScene(ScenePath);var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,"--steps");foreach(var step in (i>=0?a[i+1]:"verify").Split(',')){object report=step=="install"?Install():step=="verify"?Verify():step=="architecture"?Architecture(false):step=="rollback"?Rollback():throw new ArgumentException(step);Debug.Log("[ResidentialDressing] "+step+" "+JsonConvert.SerializeObject(report));}}
            catch(Exception e){Debug.LogException(e);code=1;}EditorApplication.Exit(code);
        }
    }
}
