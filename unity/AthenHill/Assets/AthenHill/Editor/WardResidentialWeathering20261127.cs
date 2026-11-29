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
using UnityEngine.Rendering.Universal;
using Object=UnityEngine.Object;

namespace AthenHill.Editor
{
    // Accumulated sand, volunteer growth and everyday debris. Existing finished kits only.
    public static class WardResidentialWeathering20261127
    {
        const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
        const string Base="Ward residential greybox (20261127)";
        public const string RootName="Residential weathering (20261127)";
        const string Art="Assets/AthenHill/Art/ResidentialWeathering20261127";
        const string Here="../../art/ward_residential_weathering_20261127/";
        const string Evidence="../evidence/residential_weathering/20261127/";
        static Transform Group(string n,Transform parent){var t=new GameObject(n).transform;t.SetParent(parent,false);return t;}
        static Vector3 V(JToken t)=>new Vector3((float)t[0],(float)t[1],(float)t[2]);
        static void Write(string n,object v){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+n,JsonConvert.SerializeObject(v,Formatting.Indented));}
        static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
        static T Load<T>(string p) where T:Object=>AssetDatabase.LoadAssetAtPath<T>(p) ?? throw new Exception("Missing asset: "+p);
        static string Street(string id)=>"Assets/AthenHill/Prefabs/StreetDressing/SD_"+id+".prefab";
        static string Species(Material m)=>m.name.Replace("SD_Potted_","");
        static bool Matches(Material m,string kind)=>m && m.name.StartsWith("SD_Potted_") &&
            (kind=="grass"?Species(m).StartsWith("grass_"):kind=="creeper"?Species(m)=="crystalline_iceplant":Species(m)=="weed_plant_02"||Species(m)=="celandine_01");

        static Mesh PlantMesh(GameObject source,int level,string kind,out Material[] materials,out Vector3 offset)
        {
            var vs=new List<Vector3>();var ns=new List<Vector3>();var uv=new List<Vector2>();var col=new List<Color32>();
            var ts=new List<Vector4>();var triangles=new Dictionary<Material,List<int>>();
            foreach(var r in source.GetComponent<LODGroup>().GetLODs()[level].renderers)
            {
                var f=r.GetComponent<MeshFilter>();var mesh=f.sharedMesh;var mat=r.sharedMaterials;
                var tr=source.transform.worldToLocalMatrix*f.transform.localToWorldMatrix;
                var vv=mesh.vertices;var nn=mesh.normals;var uu=mesh.uv;var cc=mesh.colors32;var tt=mesh.tangents;var remap=new Dictionary<int,int>();
                for(int sub=0;sub<mesh.subMeshCount;sub++)
                {
                    if(!Matches(mat[sub],kind))continue;
                    var hill=Load<Material>("Assets/AthenHill/Art/WardHill/Materials/"+Species(mat[sub])+".mat");
                    if(!triangles.TryGetValue(hill,out var indices))triangles[hill]=indices=new List<int>();
                    foreach(int i in mesh.GetTriangles(sub))
                    {
                        if(!remap.TryGetValue(i,out int k))
                        {
                            remap[i]=k=vs.Count;vs.Add(tr.MultiplyPoint3x4(vv[i]));ns.Add(nn.Length==vv.Length?tr.inverse.transpose.MultiplyVector(nn[i]).normalized:Vector3.up);
                            uv.Add(uu[i]);col.Add(cc.Length==vv.Length?cc[i]:new Color32(255,255,255,255));
                            var t=tt.Length==vv.Length?tt[i]:new Vector4(1,0,0,1);var xyz=tr.MultiplyVector(new Vector3(t.x,t.y,t.z)).normalized;ts.Add(new Vector4(xyz.x,xyz.y,xyz.z,t.w*(tr.determinant<0?-1:1)));
                        }
                        indices.Add(k);
                        if(tr.determinant<0 && indices.Count%3==0){int last=indices.Count-1;int swap=indices[last];indices[last]=indices[last-1];indices[last-1]=swap;}
                    }
                }
            }
            if(vs.Count==0)throw new Exception("No finished foliage for "+kind+" / LOD"+level);
            offset=new Vector3((vs.Min(v=>v.x)+vs.Max(v=>v.x))*.5f,vs.Min(v=>v.y),(vs.Min(v=>v.z)+vs.Max(v=>v.z))*.5f);
            for(int i=0;i<vs.Count;i++)vs[i]-=offset;
            var result=new Mesh{name=kind+"_LOD"+level,indexFormat=IndexFormat.UInt32};result.SetVertices(vs);result.SetNormals(ns);result.SetUVs(0,uv);result.SetColors(col);result.SetTangents(ts);
            materials=triangles.Keys.ToArray();result.subMeshCount=materials.Length;
            for(int i=0;i<materials.Length;i++)result.SetTriangles(triangles[materials[i]],i,false);
            result.RecalculateBounds();result.RecalculateUVDistributionMetrics();return result;
        }
        static object Assets()
        {
            Directory.CreateDirectory(Art+"/Plants");AssetDatabase.Refresh();var report=new List<object>();
            foreach(string kind in new[]{"grass","weed","creeper"})
            {
                var src=new[]{"planter_long_planted","planter_short_planted","pot_clay_planted","pot_clay_planted_grass"}.Select(id=>Load<GameObject>(Street(id))).First(p=>p.GetComponent<LODGroup>().GetLODs().Take(2).All(l=>l.renderers.Any(r=>r.sharedMaterials.Any(m=>Matches(m,kind)))));
                var root=new GameObject("Volunteer "+kind);var lods=new List<LOD>();var counts=new List<int>();Vector3 nearOffset=Vector3.zero;
                try
                {
                    for(int level=0;level<2;level++)
                    {
                        var fresh=PlantMesh(src,level,kind,out var mats,out var offset);if(level==0)nearOffset=offset;
                        else {fresh.vertices=fresh.vertices.Select(v=>v+offset-nearOffset).ToArray();fresh.RecalculateBounds();}
                        string path=Art+"/Plants/"+kind+"_LOD"+level+".asset";var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
                        if(!mesh){mesh=fresh;AssetDatabase.CreateAsset(mesh,path);}else {EditorUtility.CopySerialized(fresh,mesh);Object.DestroyImmediate(fresh);EditorUtility.SetDirty(mesh);}
                        var t=Group("LOD"+level,root.transform);t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;var r=t.gameObject.AddComponent<MeshRenderer>();r.sharedMaterials=mats;r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=true;
                        r.motionVectorGenerationMode=MotionVectorGenerationMode.Camera;lods.Add(new LOD(level==0?.22f:.035f,new Renderer[]{r}));counts.Add(mesh.triangles.Length/3);
                    }
                    var group=root.AddComponent<LODGroup>();group.SetLODs(lods.ToArray());group.RecalculateBounds();
                    PrefabUtility.SaveAsPrefabAsset(root,Art+"/Plants/"+kind+".prefab");report.Add(new{kind,source=AssetDatabase.GetAssetPath(src),triangles=counts,nearOffset=new[]{nearOffset.x,nearOffset.y,nearOffset.z}});
                }
                finally{Object.DestroyImmediate(root);}
            }
            AssetDatabase.SaveAssets();Write("plant-derivatives.json",report);return report;
        }
        static void Put(GameObject prefab,Transform parent,JToken j,bool plant=false)
        {
            var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.name=(string)j["name"]+" · "+prefab.name;go.transform.SetParent(parent,false);
            go.transform.position=V(j["p"]);go.transform.localScale=Vector3.one*(float)j["scale"];
            go.transform.rotation=plant?Quaternion.FromToRotation(Vector3.up,V(j["normal"])) * Quaternion.Euler(0,(float)j["yaw"],0):Quaternion.Euler(0,(float)j["yaw"],0);
            if(!plant && parent.name=="Everyday objects and caught litter")
            {float y=go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y);go.transform.position+=Vector3.up*((float)j["p"][1]-y);}
            if(plant)foreach(var t in go.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);
            PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);
        }
        static object Posters()
        {
            Directory.CreateDirectory(Art+"/Materials");AssetDatabase.Refresh();var result=new List<object>();
            foreach(string id in new[]{"water","repair","swap","karaveen"})
            {
                string path=Art+"/Textures/"+id+".png";var imp=(TextureImporter)AssetImporter.GetAtPath(path);
                if(!imp)throw new Exception("Missing generated poster "+path);
                imp.textureType=TextureImporterType.Default;imp.sRGBTexture=true;imp.alphaSource=TextureImporterAlphaSource.FromInput;imp.alphaIsTransparency=true;imp.mipmapEnabled=true;imp.wrapMode=TextureWrapMode.Clamp;imp.maxTextureSize=1024;
                var platform=imp.GetPlatformTextureSettings("Standalone");platform.overridden=true;platform.maxTextureSize=1024;platform.format=TextureImporterFormat.BC7;platform.compressionQuality=100;imp.SetPlatformTextureSettings(platform);imp.SaveAndReimport();
                var tex=Load<Texture2D>(path);var fresh=new Material(Load<Material>("Assets/AthenHill/Art/Weathering/Aquifer maintenance notice.mat")){name="RW_Poster_"+id};fresh.SetTexture("Base_Map",tex);fresh.SetFloat("_DrawOrder",23);
                string mp=Art+"/Materials/Poster_"+id+".mat";var existing=AssetDatabase.LoadAssetAtPath<Material>(mp);
                if(existing){EditorUtility.CopySerialized(fresh,existing);Object.DestroyImmediate(fresh);EditorUtility.SetDirty(existing);}else AssetDatabase.CreateAsset(fresh,mp);
                result.Add(new{id,path,tex.width,tex.height,alpha=tex.graphicsFormat.ToString()});
            }
            AssetDatabase.SaveAssets();Write("generated-posters.json",result);return result;
        }
        static Material DecalMaterial(string key)
        {
            if(key.StartsWith("generated:"))return Load<Material>(Art+"/Materials/Poster_"+key.Substring(10)+".mat");
            if(key.StartsWith("notice:"))return Load<Material>("Assets/AthenHill/Art/Weathering/"+key.Substring(7)+".mat");
            if(key=="wall_skirt")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalWallSkirt.mat");
            return key=="sand_sheet"?Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalSheet.mat"):Load<Material>("Assets/AthenHill/Art/Weathering/Sand grime scuffs and runoff.mat");
        }
        static object Install()
        {
            var parent=GameObject.Find(Base)?.transform ?? throw new Exception("Base block missing");if(parent.Find(RootName))throw new Exception("Weathering already installed; use explicit rollback before replacing");
            Directory.CreateDirectory(Evidence);if(!File.Exists(Evidence+"scene-before-weathering.unity"))File.Copy(Scene,Evidence+"scene-before-weathering.unity",false);
            var root=Group(RootName,parent);var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));
            var sand=Group("Wind-laid sand",root);
            foreach(var j in layout["drifts"])Put(Load<GameObject>("Assets/AthenHill/Prefabs/WallFootDrifts/WFD_"+(string)j["piece"]+".prefab"),sand,j);
            var props=Group("Everyday objects and caught litter",root);
            foreach(var j in layout["props"])Put(Load<GameObject>((string)j["kit"]=="simready"?"Assets/AthenHill/Prefabs/WardClutter/"+(string)j["id"]+".prefab":Street((string)j["id"])),props,j);
            var plants=Group("Volunteer growth in joints and walls",root);
            foreach(var j in layout["plants"])Put(Load<GameObject>(Art+"/Plants/"+(string)j["kind"]+".prefab"),plants,j,true);
            var decals=Group("Deposits stains and old papers",root);
            foreach(var j in layout["decals"])
            {
                var t=Group((string)j["name"],decals);var n=V(j["normal"]);t.position=V(j["p"]);t.rotation=Quaternion.LookRotation(n,Mathf.Abs(n.y)>.9f?Vector3.forward:Vector3.up);
                var d=t.gameObject.AddComponent<DecalProjector>();d.material=DecalMaterial((string)j["mat"]);d.size=new Vector3((float)j["size"][0],(float)j["size"][1],Mathf.Abs(n.y)>.9f?.07f:.16f);d.pivot=Vector3.zero;d.fadeFactor=(float)j["fade"];d.drawDistance=40;d.fadeScale=.7f;d.startAngleFade=60;d.endAngleFade=80;
                int tile=(int)j["tile"];if(tile>=0){d.uvScale=new Vector2(.49f,.49f);d.uvBias=new Vector2(tile%2*.5f+.005f,tile<2?.505f:.005f);}
            }
            var cams=Group("Weathering review cameras",root);
            foreach(var row in new[]{("cam_rw_court_west",new Vector3(-12,1.65f,-68),new Vector3(-15.7f,1.0f,-71.1f)),("cam_rw_east_lane",new Vector3(9,1.65f,-60),new Vector3(6.8f,1,-66)),("cam_rw_west_lane",new Vector3(-27.3f,1.65f,-65),new Vector3(-24.5f,.8f,-70)),("cam_rw_rear",new Vector3(-20,1.65f,-83.8f),new Vector3(-17.9f,.6f,-80.5f)),("cam_rw_notices",new Vector3(-7.6f,1.65f,-68.2f),new Vector3(-11.5f,1.5f,-72)),("cam_rw_shared_table",new Vector3(-9.5f,1.65f,-60.5f),new Vector3(-5.7f,.9f,-64.8f)),("cam_rw_poster_front",new Vector3(-19.5f,1.7f,-51.5f),new Vector3(-20,1.6f,-54))})
            {var t=Group(row.Item1,cams);t.position=row.Item2;t.rotation=Quaternion.LookRotation(row.Item3-row.Item2);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
            var check=Verify();PrefabUtility.SaveAsPrefabAssetAndConnect(root.gameObject,Art+"/ResidentialAccumulation.prefab",InteractionMode.AutomatedAction);Save();return check;
        }
        public static object Verify()
        {
            var root=GameObject.Find(RootName)?.transform ?? throw new Exception("Weathering missing");var problems=new List<string>();int samples=0;
            foreach(var r in root.GetComponentsInChildren<Renderer>(true))if(r.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")))problems.Add("bad material "+r.name);
            foreach(var f in root.Find("Volunteer growth in joints and walls").GetComponentsInChildren<MeshFilter>(true))
            {if(f.sharedMesh.uv.Length!=f.sharedMesh.vertexCount)problems.Add("plant UVs missing");if(GameObjectUtility.GetStaticEditorFlags(f.gameObject).HasFlag(StaticEditorFlags.BatchingStatic))problems.Add("wind plant static batching enabled");}
            if(root.GetComponentsInChildren<Light>().Length>0)problems.Add("unexpected added light");
            Physics.SyncTransforms();
            var segments=new[]{(new Vector3(-22,0,-31),new Vector3(-22,0,-51)),(new Vector3(10.5f,0,-35),new Vector3(10.5f,0,-83)),(new Vector3(-27,0,-51),new Vector3(-27,0,-83)),(new Vector3(-27,0,-83),new Vector3(10.5f,0,-83)),(new Vector3(-27,0,-51),new Vector3(10.5f,0,-51)),(new Vector3(-9,0,-51),new Vector3(-9,0,-70)),(new Vector3(-9,0,-58),new Vector3(2,0,-58))};
            foreach(var seg in segments)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(seg.Item1,seg.Item2)/.2f);k<=n;k++)
            {var p=Vector3.Lerp(seg.Item1,seg.Item2,k/(float)n);samples++;foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.4f,p+Vector3.up*1.45f,.36f,~(1<<8),QueryTriggerInteraction.Ignore))if(c.transform.IsChildOf(root))problems.Add("blocks walk "+c.name+" at "+p);}
            foreach(var w in root.parent.GetComponentsInChildren<AmbientWalker>())for(int i=0;i<w.waypoints.Length;i++)
            {var a=w.waypoints[i].position;var b=w.waypoints[(i+1)%w.waypoints.Length].position;for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(a,b)/.2f);k<=n;k++){samples++;var p=Vector3.Lerp(a,b,k/(float)n);foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.3f,p+Vector3.up*1.25f,.3f,~(1<<8),QueryTriggerInteraction.Ignore))if(c.transform.IsChildOf(root))problems.Add("blocks resident route "+c.name);}}
            var report=new{passed=problems.Count==0,problems,samples,drifts=root.Find("Wind-laid sand").childCount,plants=root.Find("Volunteer growth in joints and walls").childCount,props=root.Find("Everyday objects and caught litter").childCount,decals=root.GetComponentsInChildren<DecalProjector>().Length};Write("verify.json",report);if(problems.Count>0)throw new Exception(string.Join("; ",problems));return report;
        }
        public static void RunBatch()
        {
            int rc=0;try{var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,"--steps");foreach(var step in (i<0?"verify":a[i+1]).Split(',')){if(step!="assets" && step!="posters")EditorSceneManager.OpenScene(Scene);object report=step=="assets"?Assets():step=="posters"?Posters():step=="install"?Install():step=="verify"?Verify():step=="rollback"?Rollback():throw new Exception(step);Debug.Log("[ResidentialWeathering] "+step+" "+JsonConvert.SerializeObject(report));}}catch(Exception e){Debug.LogException(e);rc=1;}EditorApplication.Exit(rc);
        }
        static object Rollback(){var t=GameObject.Find(RootName);if(t)Object.DestroyImmediate(t);Save();return "Removed only the accumulation layer; all base, household and resident content retained";}
    }
}
