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
    // Narrow, one-time scene authoring pass. No runtime generation or changes to player controls.
    public static class WardResidentialGreybox20261127
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string RootName = "Ward residential greybox (20261127)";
        const string Assets = "Assets/AthenHill/Art/ResidentialGreybox20261127";
        const string Evidence = "../evidence/residential_greybox/20261127/";
        const string Originals = Evidence + "originals.json";
        static readonly Rect Cut = Rect.MinMaxRect(-30.35f, -86.35f, 16.35f, -44f);
        static readonly string[] Retire = {
            "Ward perimeter walls/South wall/05 PW_NS_repair_7p00",
            "Ward perimeter walls/South wall/06 PW_NS_intact_a_7p00",
            "Ward perimeter walls/South wall/10 PW_NS_collapse_7p00"
        };
        static readonly string[] LandmarkNames = { "residential_west", "residential_east", "residential_court", "residential_room" };
        static readonly Vector3[] LandmarkPositions = { new Vector3(-22,0,-31), new Vector3(10.5f,0,-35), new Vector3(-9,0,-62), new Vector3(2,.025f,-58) };
        static Material ground, street, house, band, window, court, wall;

        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
        static GameObject Need(string path) => GameObject.Find(path) ?? throw new Exception("Missing scene object: " + path);
        static Transform Group(string name, Transform parent) { var t = new GameObject(name).transform; t.SetParent(parent, false); return t; }
        static void Write(string name, object value) { Directory.CreateDirectory(Evidence); File.WriteAllText(Evidence + name, JsonConvert.SerializeObject(value, Formatting.Indented)); }

        static Material Mat(string name, Color color, float roughness = .85f)
        {
            string path = Assets + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m) return m;
            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? throw new Exception("URP Lit shader unavailable");
            m = new Material(shader) { name = name, color = color };
            m.SetFloat("_Smoothness", 1 - roughness);
            AssetDatabase.CreateAsset(m, path); return m;
        }

        static GameObject Box(string name, Transform parent, Vector3 center, Vector3 size, Material material, bool solid = true)
        {
            var g = GameObject.CreatePrimitive(PrimitiveType.Cube); g.name = name;
            g.transform.SetParent(parent, false); g.transform.localPosition = center; g.transform.localScale = size;
            g.GetComponent<Renderer>().sharedMaterial = material;
            if (!solid) Object.DestroyImmediate(g.GetComponent<Collider>());
            return g;
        }
        static GameObject Volume(string name, Transform parent, float x0, float z0, float x1, float z1, float y0, float y1, Material material, bool solid = true)
            => Box(name, parent, new Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2), new Vector3(x1-x0,y1-y0,z1-z0), material, solid);

        static void Passage(Transform parent, string name, float left, float right, float openingLeft, float openingRight)
        {
            var t = Group(name, parent);
            Volume("West retained mass",t,left,-45,openingLeft,-44,0,5.53f,wall);
            Volume("East retained mass",t,openingRight,-45,right,-44,0,5.53f,wall);
            Volume("Lintel (3.6 m clear)",t,openingLeft,-45,openingRight,-44,3.6f,5.53f,wall);
            Volume("West jamb",t,openingLeft-.18f,-45.10f,openingLeft,-43.90f,0,3.6f,band);
            Volume("East jamb",t,openingRight,-45.10f,openingRight+.18f,-43.90f,0,3.6f,band);
        }

        static void Housing(Transform parent)
        {
            var t = Group("Residential block source", null);
            Volume("West wing - three storeys",t,-24,-80,-16,-54,0,9.6f,house);
            Volume("East wing rear - three storeys",t,-2,-80,6,-62,0,9.6f,house);
            Volume("East wing front upper floors",t,-2,-62,6,-54,3.2f,9.6f,house);
            Volume("South wing - two storeys",t,-16,-80,-2,-72,0,6.4f,house);
            var room = Group("Walk-in scale room - east wing",t);
            Volume("Floor",room,-2,-62,6,-54,0,.025f,court);
            Volume("North wall",room,-2,-54.25f,6,-54,0,3.2f,house);
            Volume("East wall",room,5.75f,-62,6,-54,0,3.2f,house);
            Volume("South wall",room,-2,-62,6,-61.75f,0,3.2f,house);
            Volume("Court wall south of doorway",room,-2,-62,-1.75f,-58.6f,0,3.2f,house);
            Volume("Court wall north of doorway",room,-2,-57.4f,-1.75f,-54,0,3.2f,house);
            Volume("Door lintel - 2.2 m clear",room,-2,-58.6f,-1.75f,-57.4f,2.2f,3.2f,house);
            Volume("Ceiling - 2.875 m room clearance",room,-2,-62,6,-54,2.9f,3.2f,house);
            Volume("Door threshold",room,-2.15f,-58.6f,-1.75f,-57.4f,0,.025f,band);
            // Closed doors and window panels are scale references on the solid massing.
            foreach (float z in new[]{-58f,-65f,-69.5f})
                Box("Closed door scale marker",t,new Vector3(-15.97f,1.1f,z),new Vector3(.035f,2.2f,1.05f),band,false);
            foreach (float y in new[]{3.2f,6.4f})
            {
                Volume("West storey band",t,-16,-80,-15.94f,-54,y-.04f,y+.04f,band,false);
                Volume("East storey band",t,-2.06f,-80,-2,-54,y-.04f,y+.04f,band,false);
            }
            foreach (float y in new[]{1.65f,4.85f,8.05f}) foreach (float z in new[]{-56f,-61f,-66f,-70f,-75f,-78f})
            {
                Box("West window scale marker",t,new Vector3(-15.96f,y,z),new Vector3(.04f,1.25f,1.35f),window,false);
                if (y>3.2f || z<-62f) Box("East window scale marker",t,new Vector3(-2.04f,y,z),new Vector3(.04f,1.25f,1.35f),window,false);
            }
            foreach(float x in new[]{-13f,-8.5f,-4f}) foreach(float y in new[]{1.65f,4.85f})
                Box("South window scale marker",t,new Vector3(x,y,-71.96f),new Vector3(1.35f,1.25f,.04f),window,false);
            string path=Assets+"/ResidentialBlockGreybox.prefab";
            PrefabUtility.SaveAsPrefabAsset(t.gameObject,path,out bool ok);
            Object.DestroyImmediate(t.gameObject);
            if(!ok)throw new Exception("Failed to save residential massing prefab");
            var instance=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            instance.name="Residential block - editable prefab";instance.transform.SetParent(parent,false);
        }

        struct Vertex
        {
            public Vector3 p,n; public Vector4 tangent; public Color color; public Vector2 uv0,uv1,uv2,uv3;
            public static Vertex Mix(Vertex a,Vertex b,float t) => new Vertex { p=Vector3.LerpUnclamped(a.p,b.p,t), n=Vector3.LerpUnclamped(a.n,b.n,t).normalized,
                tangent=Vector4.LerpUnclamped(a.tangent,b.tangent,t),color=Color.LerpUnclamped(a.color,b.color,t),uv0=Vector2.LerpUnclamped(a.uv0,b.uv0,t),
                uv1=Vector2.LerpUnclamped(a.uv1,b.uv1,t),uv2=Vector2.LerpUnclamped(a.uv2,b.uv2,t),uv3=Vector2.LerpUnclamped(a.uv3,b.uv3,t) };
        }
        static float Distance(Vertex v,int edge) => edge==0?v.p.x-Cut.xMin:edge==1?Cut.xMax-v.p.x:edge==2?v.p.z-Cut.yMin:Cut.yMax-v.p.z;
        static List<Vertex> Half(List<Vertex> poly,int edge,bool inside)
        {
            var output=new List<Vertex>();if(poly.Count==0)return output;
            var a=poly[poly.Count-1];float da=Distance(a,edge)*(inside?1:-1);
            foreach(var b in poly)
            {
                float db=Distance(b,edge)*(inside?1:-1);
                if((da>=0)!=(db>=0))output.Add(Vertex.Mix(a,b,da/(da-db)));
                if(db>=0)output.Add(b);
                a=b;da=db;
            }
            return output;
        }
        static Mesh CutTerrain(Mesh source,Transform transform)
        {
            // The current Basin expanse has identity transforms and world-space vertices. Refuse silent assumptions.
            if(transform.localToWorldMatrix!=Matrix4x4.identity)throw new Exception("Basin transform is no longer identity: "+PathOf(transform));
            var positions=source.vertices;var normals=source.normals;var colors=source.colors;var tangents=source.tangents;
            var u0=source.uv;var u1=source.uv2;var u2=source.uv3;var u3=source.uv4;
            var vertices=new List<Vertex>();var indices=new List<int[]>();
            Vertex At(int i)=>new Vertex {p=positions[i],n=normals.Length>i?normals[i]:Vector3.up,color=colors.Length>i?colors[i]:Color.white,
                tangent=tangents.Length>i?tangents[i]:new Vector4(1,0,0,1),uv0=u0.Length>i?u0[i]:Vector2.zero,uv1=u1.Length>i?u1[i]:Vector2.zero,uv2=u2.Length>i?u2[i]:Vector2.zero,uv3=u3.Length>i?u3[i]:Vector2.zero};
            void Add(List<Vertex> poly,List<int> tris)
            {
                if(poly.Count<3)return;
                for(int k=1;k<poly.Count-1;k++)
                {
                    if(Vector3.Cross(poly[k].p-poly[0].p,poly[k+1].p-poly[0].p).sqrMagnitude<1e-12f)continue;
                    tris.Add(vertices.Count);vertices.Add(poly[0]);tris.Add(vertices.Count);vertices.Add(poly[k]);tris.Add(vertices.Count);vertices.Add(poly[k+1]);
                }
            }
            for(int sub=0;sub<source.subMeshCount;sub++)
            {
                var tris=new List<int>();var old=source.GetTriangles(sub);
                for(int i=0;i<old.Length;i+=3)
                {
                    var remaining=new List<Vertex>{At(old[i]),At(old[i+1]),At(old[i+2])};
                    for(int edge=0;edge<4 && remaining.Count>0;edge++)
                    {
                        Add(Half(remaining,edge,false),tris);
                        remaining=Half(remaining,edge,true);
                    }
                }
                indices.Add(tris.ToArray());
            }
            var mesh=new Mesh {name=source.name+"_ResidentialCut",indexFormat=IndexFormat.UInt32};
            mesh.SetVertices(vertices.Select(v=>v.p).ToList());mesh.SetNormals(vertices.Select(v=>v.n).ToList());mesh.SetColors(vertices.Select(v=>v.color).ToList());
            mesh.SetTangents(vertices.Select(v=>v.tangent).ToList());mesh.SetUVs(0,vertices.Select(v=>v.uv0).ToList());
            if(u1.Length>0)mesh.SetUVs(1,vertices.Select(v=>v.uv1).ToList());if(u2.Length>0)mesh.SetUVs(2,vertices.Select(v=>v.uv2).ToList());if(u3.Length>0)mesh.SetUVs(3,vertices.Select(v=>v.uv3).ToList());
            mesh.subMeshCount=indices.Count;for(int i=0;i<indices.Count;i++)mesh.SetTriangles(indices[i],i,false);
            mesh.RecalculateBounds();return mesh;
        }

        static object Install()
        {
            if(GameObject.Find(RootName))throw new Exception("Greybox already installed; use verify or explicit rollback.");
            var retired=Retire.Select(Need).ToArray();
            var boundary=Need("AuthoredWorld/COL_BLD_boundary_wall").GetComponent<BoxCollider>();
            if(!boundary || !boundary.enabled || Mathf.Abs(boundary.bounds.center.z+44.5f)>.05f || Mathf.Abs(boundary.bounds.size.x-120)>.05f)throw new Exception("South wall collider no longer matches survey");
            var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();
            foreach(var n in LandmarkNames)if(bridge.landmarks.Find(n))throw new Exception("Landmark already exists: "+n);
            Directory.CreateDirectory(Assets);Directory.CreateDirectory(Evidence+"rollback");AssetDatabase.Refresh();
            File.Copy(ScenePath,Evidence+"rollback/AthenHill-before.unity",true);
            var chunks=Object.FindObjectsByType<StaticRenderChunks>();
            foreach(var c in chunks)c.ShowSources(true);
            var original=new JObject { ["retired"]=new JArray(retired.Select(g=>new JObject{["path"]=PathOf(g.transform),["active"]=g.activeSelf})),["boundaryEnabled"]=boundary.enabled,["terrain"]=new JArray() };
            ground=Mat("GB_Terrace",new Color(.47f,.44f,.38f));street=Mat("GB_Street",new Color(.32f,.35f,.35f));
            house=Mat("GB_Housing",new Color(.52f,.48f,.41f));band=Mat("GB_ScaleBands",new Color(.22f,.25f,.25f));
            window=Mat("GB_WindowMarkers",new Color(.14f,.20f,.22f));court=Mat("GB_Courtyard",new Color(.56f,.52f,.43f));wall=Mat("GB_Wall",new Color(.42f,.40f,.35f));
            var root=Group(RootName,null);
            Volume("Terrace foundation - continuous walkable floor",root,-30,-86,16,-45,-2.4f,0,ground);
            var streets=Group("Four metre street loop",root);
            Volume("Front street",streets,-29,-53,12.5f,-49,0,.012f,street,false);
            Volume("Rear street",streets,-29,-85,12.5f,-81,0,.012f,street,false);
            Volume("West side lane",streets,-29,-83,-25,-51,0,.012f,street,false);
            Volume("East side lane",streets,8.5f,-83,12.5f,-45,0,.012f,street,false);
            Volume("West entry lane",streets,-24,-51,-20,-45,0,.012f,street,false);
            Volume("Shared courtyard",root,-16,-72,-2,-54,0,.014f,court,false);
            Housing(root);
            var portals=Group("South wall connections",root);
            foreach(var g in retired){g.SetActive(false);PrefabUtility.RecordPrefabInstancePropertyModifications(g);}
            boundary.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(boundary);
            Passage(portals,"West passage",-28,-14,-24,-20);
            Passage(portals,"East passage - repaired collapse",7,14,8.5f,12.5f);
            foreach(var range in new[]{new Vector2(-60,-24),new Vector2(-20,8.5f),new Vector2(12.5f,60)})
            {
                var g=new GameObject("COL retained south wall segment");g.transform.SetParent(portals,false);
                var c=g.AddComponent<BoxCollider>();c.center=new Vector3((range.x+range.y)/2,2.5f,-44.5f);c.size=new Vector3(range.y-range.x,5,1);
            }
            var edges=Group("Terrace retaining and temporary perimeter",root);
            Volume("West terrace edge",edges,-30.3f,-86.3f,-30,-44.5f,-2.4f,3,wall);
            Volume("East terrace edge",edges,16,-86.3f,16.3f,-44.5f,-2.4f,3,wall);
            Volume("South terrace edge - future district connection",edges,-30.3f,-86.3f,16.3f,-86,-2.4f,3,wall);
            var terrain=Need("Basin expanse");int cuts=0;
            foreach(var f in terrain.GetComponentsInChildren<MeshFilter>())
            {
                var b=f.GetComponent<Renderer>().bounds;
                if(b.max.x<=Cut.xMin || b.min.x>=Cut.xMax || b.max.z<=Cut.yMin || b.min.z>=Cut.yMax)continue;
                var source=f.sharedMesh;
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(source,out string guid,out long local);
                ((JArray)original["terrain"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=local,["name"]=source.name});
                var mesh=CutTerrain(source,f.transform);string path=Assets+"/"+source.name+"_ResidentialCut.asset";
                if(AssetDatabase.LoadAssetAtPath<Mesh>(path))AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(mesh,path);f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);cuts++;
            }
            if(cuts!=2)throw new Exception("Expected two local terrain chunks, got "+cuts);
            for(int i=0;i<LandmarkNames.Length;i++){var t=Group(LandmarkNames[i],bridge.landmarks);t.position=LandmarkPositions[i];}
            var cameras=Group("Residential greybox review cameras",root);
            CameraAt(cameras,"cam_residential_west",new Vector3(-22,1.7f,-38),new Vector3(-16,4,-61),60);
            CameraAt(cameras,"cam_residential_east",new Vector3(10.5f,1.7f,-38),new Vector3(0,4,-63),60);
            CameraAt(cameras,"cam_residential_court",new Vector3(-9,1.7f,-55),new Vector3(-9,3.4f,-73),60);
            CameraAt(cameras,"cam_residential_room",new Vector3(-7,1.7f,-58),new Vector3(2,1.5f,-58),60);
            CameraAt(cameras,"cam_residential_rear",new Vector3(-24,1.7f,-83),new Vector3(-4,5,-77),60);
            CameraAt(cameras,"cam_residential_overview",new Vector3(22,25,-91),new Vector3(-8,0,-61),55);
            File.WriteAllText(Originals,original.ToString(Formatting.Indented));
            foreach(var c in chunks)
            {
                c.ShowSources(false);
                if(c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))StaticRenderChunksEditor.Rebuild(c);
            }
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(root.gameObject.scene);EditorSceneManager.SaveOpenScenes();
            return new { installed=RootName,terrainCuts=cuts,retired=Retire,block=new[]{30,26},court=new[]{14,18},room="1.2 m doorway, 2.2 m opening height, 2.875 m internal clearance" };
        }

        static void CameraAt(Transform parent,string name,Vector3 position,Vector3 look,float fov)
        {
            var t=Group(name,parent);t.position=position;t.rotation=Quaternion.LookRotation(look-position);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=fov;c.nearClipPlane=.05f;c.farClipPlane=1600;
        }

        static object Finish()
        {
            foreach(var file in new[]{"delivery-audit.json","delivery-audit-lod1.json"})
            {
                var audit=JObject.Parse(File.ReadAllText("../../art/ward_residential_greybox_20261127/review/"+file));
                if(!(bool)audit["pass"])throw new Exception("Blender export audit has unresolved errors: "+file);
            }
            var root=Need(RootName).transform;
            if(root.Find("Residential finish (Blender)"))throw new Exception("Finish already installed; edit the saved prefab/materials directly.");
            File.Copy(ScenePath,Evidence+"rollback/AthenHill-before-finish.unity",true);
            Material Existing(string name)
            {
                string folder=name.StartsWith("VH_")?"VanguardHall":"WardShops";
                return AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat") ?? throw new Exception("Missing Ward material "+name);
            }
            foreach(var name in new[]{"Residential block - editable prefab","South wall connections","Terrace retaining and temporary perimeter"})
                foreach(var r in root.Find(name).GetComponentsInChildren<Renderer>())
                {r.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
            var paving=AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags.mat");
            var lane=AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags_Band.mat");
            if(!paving || !lane)throw new Exception("Missing paving materials");
            root.Find("Terrace foundation - continuous walkable floor").GetComponent<Renderer>().sharedMaterial=paving;
            root.Find("Shared courtyard").GetComponent<Renderer>().sharedMaterial=paving;
            foreach(var r in root.Find("Four metre street loop").GetComponentsInChildren<Renderer>())r.sharedMaterial=lane;
            var finish=Group("Residential finish (Blender)",root);var levels=new List<LOD>();int meshes=0;
            Directory.CreateDirectory(Assets+"/Meshes");AssetDatabase.Refresh();
            for(int level=0;level<2;level++)
            {
                var source=AssetDatabase.LoadAssetAtPath<GameObject>(Assets+"/Models/Residential_LOD"+level+".glb");
                if(!source)throw new Exception("Missing residential GLB "+level);
                var g=(GameObject)PrefabUtility.InstantiatePrefab(source);g.transform.SetParent(finish,false);
                foreach(var f in g.GetComponentsInChildren<MeshFilter>())
                {
                    var mesh=Object.Instantiate(f.sharedMesh);mesh.name=f.sharedMesh.name+"_StreamingMetrics";mesh.RecalculateUVDistributionMetrics();
                    AssetDatabase.CreateAsset(mesh,Assets+"/Meshes/LOD"+level+"_"+f.name+".asset");f.sharedMesh=mesh;
                    PrefabUtility.RecordPrefabInstancePropertyModifications(f);meshes++;
                }
                foreach(var r in g.GetComponentsInChildren<Renderer>())
                {r.sharedMaterials=r.sharedMaterials.Select(m=>Existing(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
                levels.Add(new LOD(level==0?.48f:.018f,g.GetComponentsInChildren<Renderer>()));
            }
            var lighting=Group("Residential street lamps",root);var added=new List<Light>();
            var lampPrefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab");
            if(!lampPrefab)throw new Exception("Ward wall lamp prefab missing");
            foreach(var spec in new[]{new Vector4(-16.03f,2.8f,-62,90),new Vector4(-1.97f,2.8f,-67,-90),new Vector4(-23.97f,2.8f,-67,-90),new Vector4(5.97f,2.8f,-61,90)})
            {
                var fixture=(GameObject)PrefabUtility.InstantiatePrefab(lampPrefab);fixture.transform.SetParent(lighting,false);
                fixture.transform.position=new Vector3(spec.x,spec.y,spec.z);fixture.transform.rotation=Quaternion.Euler(0,spec.w,0);
                var lt=Group("Warm street pool",fixture.transform);lt.localPosition=new Vector3(0,-.02f,.414f);lt.localRotation=Quaternion.Euler(65,0,0);
                var l=lt.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.76f,.48f);l.intensity=2.1f;l.range=9;l.spotAngle=130;l.innerSpotAngle=75;l.shadows=LightShadows.None;added.Add(l);
            }
            var circuit=Object.FindAnyObjectByType<CityLightCircuit>();
            circuit.practicalLights=circuit.practicalLights.Concat(added).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Concat(added).ToArray();
            var lod=finish.gameObject.AddComponent<LODGroup>();lod.SetLODs(levels.ToArray());lod.RecalculateBounds();
            // Keep this study editable as a normal prefab; collision remains in the measured source prefab.
            string path=Assets+"/ResidentialFinish.prefab";PrefabUtility.SaveAsPrefabAssetAndConnect(finish.gameObject,path,InteractionMode.AutomatedAction);
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(root.gameObject.scene);EditorSceneManager.SaveOpenScenes();
            var report=new{meshes,source="Blender Ward masonry kit",materials="Existing VH_, WS_ and PV_ assets",collision="Retained measured greybox proxies",lodSize=lod.size};
            Write("finish.json",report);return report;
        }

        static object RefreshMeshes()
        {
            if(GameObject.Find(WardResidentialDressing20261127.RootName))throw new Exception("Household balcony architecture is installed; refresh with WardResidentialDressing20261127 instead.");
            foreach(var file in new[]{"delivery-audit.json","delivery-audit-lod1.json"})
            {
                var audit=JObject.Parse(File.ReadAllText("../../art/ward_residential_greybox_20261127/review/"+file));
                if(!(bool)audit["pass"])throw new Exception("Blender export audit has unresolved errors: "+file);
            }
            var finish=Need(RootName).transform.Find("Residential finish (Blender)");
            if(!finish)throw new Exception("Finish missing");
            var sources=new Dictionary<string,Mesh>();
            for(int level=0;level<2;level++)foreach(var f in AssetDatabase.LoadAssetAtPath<GameObject>(Assets+"/Models/Residential_LOD"+level+".glb").GetComponentsInChildren<MeshFilter>())sources.Add(f.name,f.sharedMesh);
            int count=0;
            foreach(var f in finish.GetComponentsInChildren<MeshFilter>())
            {
                if(!AssetDatabase.GetAssetPath(f.sharedMesh).StartsWith(Assets+"/Meshes/"))throw new Exception("Refusing to overwrite imported geometry");
                if(!sources.TryGetValue(f.name,out var source))throw new Exception("Source mesh name changed: "+f.name);
                EditorUtility.CopySerialized(source,f.sharedMesh);f.sharedMesh.name=source.name+"_StreamingMetrics";
                f.sharedMesh.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(f.sharedMesh);count++;
            }
            AssetDatabase.SaveAssets();return new{refreshed=count,scope="Authored residential mesh variants only; transforms, materials and colliders retained"};
        }

        static object MountLamps()
        {
            var group=Need(RootName).transform.Find("Residential street lamps");
            var positions=new[]{new Vector3(-16.03f,2.8f,-62),new Vector3(-1.97f,2.8f,-67),new Vector3(-23.97f,2.8f,-67),new Vector3(5.97f,2.8f,-61)};
            if(!group || group.childCount!=positions.Length)throw new Exception("Residential lamp roster changed");
            // The lamp's steel backing begins 12 mm forward of its pivot. The coursed
            // facade is 13 mm inside the survey envelope; a 30 mm inset embeds the mount by 5 mm.
            for(int j=0;j<positions.Length;j++)
            {var t=group.GetChild(j);t.position=positions[j];PrefabUtility.RecordPrefabInstancePropertyModifications(t);}
            EditorSceneManager.MarkSceneDirty(group.gameObject.scene);EditorSceneManager.SaveOpenScenes();
            return new{mounted=positions.Length,insetMetres=.03f};
        }

        public static object Verify()
        {
            var root=Need(RootName);var problems=new List<string>();Physics.SyncTransforms();
            foreach(var path in Retire){var bay=GameObject.Find(path);if(bay && bay.activeInHierarchy)problems.Add("retired bay remains active: "+path);}
            var boundary=Need("AuthoredWorld/COL_BLD_boundary_wall").GetComponent<BoxCollider>();if(boundary.enabled)problems.Add("original full-width wall collider still enabled");
            foreach(var r in root.GetComponentsInChildren<Renderer>())if(r.sharedMaterials.Any(m=>!m || m.shader.name=="Hidden/InternalErrorShader"))problems.Add("missing material: "+PathOf(r.transform));
            foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources || c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))problems.Add("stale render chunks");
            var finish=root.transform.Find("Residential finish (Blender)");
            if(finish)
            {
                if(!PrefabUtility.IsPartOfPrefabInstance(finish.gameObject))problems.Add("finish prefab connection lost");
                var lod=finish.GetComponent<LODGroup>();if(!lod || lod.GetLODs().Length!=2)problems.Add("missing residential LODs");
                var bounds=new Bounds();bool first=true;
                foreach(var r in finish.GetComponentsInChildren<Renderer>())
                {if(first){bounds=r.bounds;first=false;}else bounds.Encapsulate(r.bounds);}
                if(Mathf.Abs(bounds.max.y-9.6f)>.08f || Mathf.Abs(bounds.min.y+2.4f)>.08f || bounds.min.z>-86 || bounds.max.z<-44 || bounds.min.x>-30 || bounds.max.x<16)
                    problems.Add("finished geometry differs from terrace survey: "+bounds);
                foreach(var name in new[]{"Residential block - editable prefab","South wall connections","Terrace retaining and temporary perimeter"})
                    if(root.transform.Find(name).GetComponentsInChildren<Renderer>().Any(r=>r.enabled))problems.Add("duplicate greybox surface: "+name);
            }
            var routes=new[]{new[]{new Vector2(-22,-25),new Vector2(-22,-51),new Vector2(-27,-51),new Vector2(-27,-83),new Vector2(10.5f,-83),new Vector2(10.5f,-34)},
                new[]{new Vector2(-27,-51),new Vector2(10.5f,-51)},new[]{new Vector2(-9,-51),new Vector2(-9,-68)},new[]{new Vector2(-9,-58),new Vector2(2,-58)}};
            int samples=0;float maxGroundError=0;
            foreach(var route in routes)for(int i=1;i<route.Length;i++)
            {
                float distance=Vector2.Distance(route[i-1],route[i]);int n=Mathf.CeilToInt(distance/.25f);
                for(int k=0;k<=n;k++)
                {
                    var p=Vector2.Lerp(route[i-1],route[i],k/(float)n);samples++;
                    var hits=Physics.OverlapCapsule(new Vector3(p.x,.39f,p.y),new Vector3(p.x,1.46f,p.y),.34f,~(1<<8),QueryTriggerInteraction.Ignore);
                    if(hits.Length>0 && problems.Count<30)problems.Add("blocked route at "+p+": "+PathOf(hits[0].transform));
                    if(!Physics.Raycast(new Vector3(p.x,2,p.y),Vector3.down,out var hit,8,~(1<<8),QueryTriggerInteraction.Ignore))problems.Add("no ground at "+p);
                    else maxGroundError=Mathf.Max(maxGroundError,Mathf.Abs(hit.point.y));
                }
            }
            if(maxGroundError>.05f)problems.Add("ground discontinuity: "+maxGroundError);
            foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>().Where(f=>f.sharedMesh.name.EndsWith("_ResidentialCut")))
            {
                var mesh=f.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;
                for(int i=0;i<t.Length;i+=3)
                {
                    var center=(v[t[i]]+v[t[i+1]]+v[t[i+2]])/3;
                    if(center.x>Cut.xMin+.001f && center.x<Cut.xMax-.001f && center.z>Cut.yMin+.001f && center.z<Cut.yMax-.001f){problems.Add("terrain triangle remains inside terrace: "+f.name);break;}
                }
            }
            var report=new {passed=problems.Count==0,problems,samples,maxGroundError,renderers=root.GetComponentsInChildren<Renderer>().Length,colliders=root.GetComponentsInChildren<Collider>().Length};
            Write("verify.json",report);if(problems.Count>0)throw new Exception("Residential verify: "+string.Join("; ",problems.Take(12)));
            return report;
        }

        static object Rollback()
        {
            if(GameObject.Find(WardResidentialDressing20261127.RootName))throw new Exception("Roll back household dressing before removing its residential base.");
            var record=JObject.Parse(File.ReadAllText(Originals));var roots=EditorSceneManager.GetActiveScene().GetRootGameObjects();
            Transform FindIncludingInactive(string path)
            {
                var split=path.Split('/');var first=roots.FirstOrDefault(g=>g.name==split[0]);return !first?null:split.Length==1?first.transform:first.transform.Find(string.Join("/",split.Skip(1)));
            }
            foreach(var j in record["terrain"])
            {
                var t=FindIncludingInactive((string)j["path"]);if(!t)throw new Exception("Terrain root moved; refusing rollback: "+j["path"]);
                var source=AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath((string)j["guid"])).OfType<Mesh>().FirstOrDefault(m=>{AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string g,out long id);return id==(long)j["localId"];});
                if(!source)throw new Exception("Original terrain unavailable");t.GetComponent<MeshFilter>().sharedMesh=source;PrefabUtility.RecordPrefabInstancePropertyModifications(t.GetComponent<MeshFilter>());
            }
            foreach(var j in record["retired"]){var t=FindIncludingInactive((string)j["path"]);if(!t)throw new Exception("Original bay moved");t.gameObject.SetActive((bool)j["active"]);PrefabUtility.RecordPrefabInstancePropertyModifications(t.gameObject);}
            var boundary=Need("AuthoredWorld/COL_BLD_boundary_wall").GetComponent<BoxCollider>();boundary.enabled=(bool)record["boundaryEnabled"];PrefabUtility.RecordPrefabInstancePropertyModifications(boundary);
            var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var n in LandmarkNames){var t=bridge.landmarks.Find(n);if(t)Object.DestroyImmediate(t.gameObject);}
            var root=GameObject.Find(RootName);if(root)Object.DestroyImmediate(root);
            var circuit=Object.FindAnyObjectByType<CityLightCircuit>();if(circuit){circuit.practicalLights=circuit.practicalLights.Where(l=>l).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Where(l=>l).ToArray();}
            foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))StaticRenderChunksEditor.Rebuild(c);
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());AssetDatabase.SaveAssets();EditorSceneManager.SaveOpenScenes();return "Rolled back residential greybox only";
        }

        public static void RunBatch()
        {
            int code=0;
            try
            {
                EditorSceneManager.OpenScene(ScenePath);
                var args=Environment.GetCommandLineArgs();int index=Array.IndexOf(args,"--steps");var steps=index>=0?args[index+1]:"verify";
                foreach(var step in steps.Split(','))
                {
                    object result=step=="install"?Install():step=="finish"?Finish():step=="refresh"?RefreshMeshes():step=="mount-lamps"?MountLamps():step=="verify"?Verify():step=="rollback"?Rollback():throw new ArgumentException("Unknown step: "+step);
                    Debug.Log("[ResidentialGreybox] "+step+" "+JsonConvert.SerializeObject(result));
                }
            }
            catch(Exception e){Debug.LogException(e);code=1;}
            EditorApplication.Exit(code);
        }
    }
}
