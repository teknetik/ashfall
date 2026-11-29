using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;
namespace AthenHill.Editor {
public static class WardNextArea20261127 {
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string Evidence="../evidence/next_area/20261127/";
 const string Root="Ward east repair court (20261127)";
 const string Art="Assets/AthenHill/Art/RepairCourt20261127";
 const string Here="../../art/ward_next_area_20261127/";
 static Rect Cut;static Matrix4x4 ClipTransform;
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static void Write(string name,object o){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(o,Formatting.Indented));}
 static object Survey(){
  Physics.SyncTransforms(); var regions=new[]{new Rect(-75,-86,45,41),new Rect(16,-86,45,41),new Rect(-30,-129,46,43)};
  var names=new[]{"west","east","south"};var result=new List<object>();
  var terrain=GameObject.Find("Basin expanse").GetComponentsInChildren<MeshFilter>();
  for(int k=0;k<3;k++){
   var region=regions[k];var samples=new List<object>();
   for(float z=region.yMin;z<=region.yMax;z+=3)for(float x=region.xMin;x<=region.xMax;x+=3){
    float top=float.NegativeInfinity;
    foreach(var f in terrain){var b=f.GetComponent<Renderer>().bounds;if(x<b.min.x||x>b.max.x||z<b.min.z||z>b.max.z)continue;
     var v=f.sharedMesh.vertices;var tri=f.sharedMesh.triangles;
     for(int i=0;i<tri.Length;i+=3){var a=f.transform.TransformPoint(v[tri[i]]);var b1=f.transform.TransformPoint(v[tri[i+1]]);var c=f.transform.TransformPoint(v[tri[i+2]]);
      float det=(b1.z-c.z)*(a.x-c.x)+(c.x-b1.x)*(a.z-c.z);if(Mathf.Abs(det)<1e-7f)continue;
      float u=((b1.z-c.z)*(x-c.x)+(c.x-b1.x)*(z-c.z))/det;float w=((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/det;float t=1-u-w;
      if(u>=0&&w>=0&&t>=0)top=Mathf.Max(top,u*a.y+w*b1.y+t*c.y);
     }
    }
    samples.Add(new{x,z,terrainY=float.IsNegativeInfinity(top)?(float?)null:top,physics=Physics.RaycastAll(new Vector3(x,15,z),Vector3.down,40,~(1<<8),QueryTriggerInteraction.Ignore).Select(h=>new{y=h.point.y,path=PathOf(h.transform)}).ToArray()});
   }
   bool In(Bounds b)=>b.max.x>region.xMin&&b.min.x<region.xMax&&b.max.z>region.yMin&&b.min.z<region.yMax;
   result.Add(new{name=names[k],rect=new[]{region.xMin,region.yMin,region.xMax,region.yMax},samples,
    colliders=Object.FindObjectsByType<Collider>().Where(c=>c.enabled&&!c.isTrigger&&In(c.bounds)).Select(c=>new{path=PathOf(c.transform),center=new[]{c.bounds.center.x,c.bounds.center.y,c.bounds.center.z},size=new[]{c.bounds.size.x,c.bounds.size.y,c.bounds.size.z}}).ToArray(),
    renderers=Object.FindObjectsByType<Renderer>().Where(r=>r.enabled&&In(r.bounds)&&!r.transform.IsChildOf(GameObject.Find("Basin expanse").transform)).Select(r=>new{path=PathOf(r.transform),center=new[]{r.bounds.center.x,r.bounds.center.y,r.bounds.center.z},size=new[]{r.bounds.size.x,r.bounds.size.y,r.bounds.size.z}}).ToArray()});
  }
  Write("survey.json",result);return new{candidates=3,output=Evidence+"survey.json"};
 }
        struct Vertex
        {
            public Vector3 p,n; public Vector4 tangent; public Color color; public Vector2 uv0,uv1,uv2,uv3;
            public static Vertex Mix(Vertex a,Vertex b,float t) => new Vertex { p=Vector3.LerpUnclamped(a.p,b.p,t), n=Vector3.LerpUnclamped(a.n,b.n,t).normalized,
                tangent=Vector4.LerpUnclamped(a.tangent,b.tangent,t),color=Color.LerpUnclamped(a.color,b.color,t),uv0=Vector2.LerpUnclamped(a.uv0,b.uv0,t),
                uv1=Vector2.LerpUnclamped(a.uv1,b.uv1,t),uv2=Vector2.LerpUnclamped(a.uv2,b.uv2,t),uv3=Vector2.LerpUnclamped(a.uv3,b.uv3,t) };
        }
        static float Distance(Vertex v,int edge) {var p=ClipTransform.MultiplyPoint3x4(v.p);return edge==0?p.x-Cut.xMin:edge==1?Cut.xMax-p.x:edge==2?p.z-Cut.yMin:Cut.yMax-p.z;}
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
        static Mesh ClipMesh(Mesh source,Transform transform,Rect cut)
        {
            Cut=cut;ClipTransform=transform.localToWorldMatrix;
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
            var mesh=new Mesh {name=source.name+"_RepairCourtCut",indexFormat=IndexFormat.UInt32};
            mesh.SetVertices(vertices.Select(v=>v.p).ToList());mesh.SetNormals(vertices.Select(v=>v.n).ToList());mesh.SetColors(vertices.Select(v=>v.color).ToList());
            mesh.SetTangents(vertices.Select(v=>v.tangent).ToList());mesh.SetUVs(0,vertices.Select(v=>v.uv0).ToList());
            if(u1.Length>0)mesh.SetUVs(1,vertices.Select(v=>v.uv1).ToList());if(u2.Length>0)mesh.SetUVs(2,vertices.Select(v=>v.uv2).ToList());if(u3.Length>0)mesh.SetUVs(3,vertices.Select(v=>v.uv3).ToList());
            mesh.subMeshCount=indices.Count;for(int i=0;i<indices.Count;i++)mesh.SetTriangles(indices[i],i,false);
            mesh.RecalculateBounds();return mesh;
        }


 static Transform Group(string n,Transform p){var t=new GameObject(n).transform;t.SetParent(p,false);return t;}
 static GameObject Need(string n)=>GameObject.Find(n)??throw new Exception("Missing "+n);
 static T Load<T>(string n) where T:Object=>AssetDatabase.LoadAssetAtPath<T>(n)??throw new Exception("Missing asset "+n);
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static GameObject Box(Transform p,string n,float x0,float z0,float x1,float z1,float y0,float y1,Material m,bool solid=true){
  var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name=n;g.transform.SetParent(p,false);g.transform.position=new Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);g.transform.localScale=new Vector3(x1-x0,y1-y0,z1-z0);g.GetComponent<Renderer>().sharedMaterial=m;if(!solid)Object.DestroyImmediate(g.GetComponent<Collider>());return g;
 }
 static void CameraAt(Transform p,string n,Vector3 pos,Vector3 look){var t=Group(n,p);t.position=pos;t.rotation=Quaternion.LookRotation(look-pos);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 static object Install(){
  if(GameObject.Find(Root))throw new Exception("Already installed; edit saved content or use explicit rollback");
  Directory.CreateDirectory(Art+"/Terrain");Directory.CreateDirectory(Evidence);AssetDatabase.Refresh();
  if(!File.Exists(Evidence+"scene-before-install.unity"))File.Copy(Scene,Evidence+"scene-before-install.unity");
  var root=Group(Root,null);var source=Group("Measured greybox and collision",root);
  var stone=Load<Material>("Assets/AthenHill/Art/VanguardHall/Materials/VH_Ashlar.mat");
  var pave=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags.mat");
  var lane=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags_Band.mat");
  Box(root,"Terrace - continuous ground",16,-86,60,-45,-2.4f,0,pave);
  Box(source,"North homes",22,-61,40,-54,0,6.4f,stone);
  Box(source,"South homes",22,-80,39,-72,0,9.6f,stone);
  var bay=Group("Walk-in repair bay",source);
  Box(bay,"South wall",46,-77,56,-76.7f,0,4.8f,stone);
  Box(bay,"North wall",46,-60.3f,56,-60,0,4.8f,stone);
  Box(bay,"East wall",55.7f,-77,56,-60,0,4.8f,stone);
  Box(bay,"West wall south",46,-77,46.3f,-67.6f,0,4.8f,stone);
  Box(bay,"West wall north",46,-64.4f,46.3f,-60,0,4.8f,stone);
  Box(bay,"West door lintel",46,-67.6f,46.3f,-64.4f,3.2f,4.8f,stone);
  Box(bay,"Ceiling",46,-77,56,-60,4.5f,4.8f,stone);
  Box(bay,"Low flush floor",46,-77,56,-60,0,.025f,pave);
  var site=Group("Retaining boundary",source);
  Box(site,"East retaining",60,-86.3f,60.3f,-44.7f,-2.4f,3,stone);
  Box(site,"South retaining",16,-86.3f,60,-86,-2.4f,3,stone);
  Box(site,"North retaining",16,-45,60,-44.7f,-2.4f,3,stone);
  var paving=Group("Street surfaces",root);
  Box(paving,"North connection street",12.5f,-53,58,-49,0,.012f,lane,false);
  Box(paving,"South connection street",12.5f,-85,58,-81,0,.012f,lane,false);
  Box(paving,"West linking lane",17,-83,21,-51,0,.012f,lane,false);
  Box(paving,"Main working lane",40.5f,-83,44.5f,-51,0,.012f,lane,false);
  var originals=new JObject{["meshes"]=new JArray(),["disabledColliders"]=new JArray()};int changed=0;
  void Record(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((JArray)originals["meshes"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id});}
  foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>()){
   var b=f.GetComponent<Renderer>().bounds;if(b.max.x<=16.3f||b.min.x>=60.35f||b.max.z<=-86.35f||b.min.z>=-44.7f)continue;
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(16.3f,-86.35f,60.35f,-44.7f));
   var path=Art+"/Terrain/Basin_"+changed+".asset";if(AssetDatabase.LoadAssetAtPath<Mesh>(path))throw new Exception("Terrain derivative exists; refusing overwrite");AssetDatabase.CreateAsset(mesh,path);f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);changed++;
  }
  // Extend precisely two street ends through the first terrace's temporary east edge.
  var edge=Need("Ward residential greybox (20261127)/Terrace retaining and temporary perimeter/East terrace edge").GetComponent<Collider>();
  if(!edge.enabled)throw new Exception("Existing edge has already changed");((JArray)originals["disabledColliders"]).Add(PathOf(edge.transform));edge.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(edge);
  foreach(var span in new[]{new Vector2(-86,-85.1f),new Vector2(-80.9f,-53.1f),new Vector2(-48.9f,-44.5f)})Box(site,"Retained shared boundary",16,span.x,16.3f,span.y,-2.4f,3,stone).GetComponent<Renderer>().enabled=false;
  int openings=0;
  foreach(var f in Need("Ward residential greybox (20261127)/Residential finish (Blender)").GetComponentsInChildren<MeshFilter>().Where(f=>f.name.Contains("Residential_Site"))){
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(15.5f,-53.1f,16.6f,-48.9f));var second=ClipMesh(mesh,f.transform,Rect.MinMaxRect(15.5f,-85.1f,16.6f,-80.9f));Object.DestroyImmediate(mesh);
   AssetDatabase.CreateAsset(second,Art+"/Terrain/OriginalBoundary_LOD"+openings+".asset");f.sharedMesh=second;PrefabUtility.RecordPrefabInstancePropertyModifications(f);openings++;
  }
  if(openings!=2)throw new Exception("Expected both original boundary LODs; got "+openings);
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();
  foreach(var row in new[]{("repaircourt_north",new Vector3(19,0,-51)),("repaircourt_south",new Vector3(19,0,-83)),("repaircourt_square",new Vector3(25,0,-65)),("repaircourt_bay",new Vector3(50,.025f,-66))}){if(bridge.landmarks.Find(row.Item1))throw new Exception("Landmark conflict");Group(row.Item1,bridge.landmarks).position=row.Item2;}
  var cams=Group("Repair court review cameras",root);
  CameraAt(cams,"cam_rc_entry",new Vector3(11.8f,1.7f,-51),new Vector3(34,3,-55));
  CameraAt(cams,"cam_rc_square",new Vector3(20,1.7f,-63),new Vector3(42,2,-67));
  CameraAt(cams,"cam_rc_homes",new Vector3(36,1.7f,-69),new Vector3(29,4,-61));
  CameraAt(cams,"cam_rc_workshop",new Vector3(41,1.7f,-66),new Vector3(51,1.5f,-66));
  CameraAt(cams,"cam_rc_rear",new Vector3(20,1.7f,-83),new Vector3(44,3,-77));
  CameraAt(cams,"cam_rc_overview",new Vector3(66,25,-95),new Vector3(34,0,-64));
  File.WriteAllText(Evidence+"originals.json",originals.ToString(Formatting.Indented));Save();return new{installed=Root,terrainCuts=changed,boundaryLODOpenings=openings};
 }
 static readonly Vector3[][] Routes={
  new[]{new Vector3(10.5f,0,-51),new Vector3(42.5f,0,-51),new Vector3(42.5f,0,-83),new Vector3(10.5f,0,-83)},
  new[]{new Vector3(19,0,-51),new Vector3(19,0,-83)},
  new[]{new Vector3(19,0,-65),new Vector3(25,0,-65),new Vector3(25,0,-63),new Vector3(42.5f,0,-63)},
  new[]{new Vector3(42.5f,0,-66),new Vector3(50,0,-66)},
  new[]{new Vector3(42.5f,0,-51),new Vector3(58.5f,0,-51),new Vector3(58.5f,0,-83),new Vector3(42.5f,0,-83)},
  new[]{new Vector3(42.5f,0,-63),new Vector3(36.9f,0,-63),new Vector3(36.9f,0,-61.4f)},
  new[]{new Vector3(42.5f,0,-69.8f),new Vector3(35.9f,0,-69.8f),new Vector3(35.9f,0,-71.4f)} };
 static Material ExistingMaterial(string name){
  string folder=name.StartsWith("VH_")?"VanguardHall":"WardShops";
  return Load<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat");
 }
 static object Finish(){
  var root=Need(Root).transform;if(root.Find("Finished architecture"))throw new Exception("Architecture already installed");
  var audit=JObject.Parse(File.ReadAllText(Here+"review/geometry-audit.json"));if(!(bool)audit["passed"])throw new Exception("Unresolved Blender geometry audit");
  Directory.CreateDirectory(Art+"/Meshes");Directory.CreateDirectory(Art+"/Prefabs");AssetDatabase.Refresh();
  var finish=Group("Finished architecture",root);int meshes=0;
  foreach(var building in new[]{"NorthHomes","SouthHomes","Workshop","Boundary"}){
   var assembly=Group(building,finish);var lods=new List<LOD>();Directory.CreateDirectory(Art+"/Meshes/"+building);AssetDatabase.Refresh();
   for(int level=0;level<2;level++){
    var prefab=Load<GameObject>(Art+"/Models/"+building+"_LOD"+level+".glb");var g=(GameObject)PrefabUtility.InstantiatePrefab(prefab);g.transform.SetParent(assembly,false);
    foreach(var f in g.GetComponentsInChildren<MeshFilter>()){
     var mesh=Object.Instantiate(f.sharedMesh);mesh.name=f.sharedMesh.name+"_StreamingMetrics";mesh.RecalculateUVDistributionMetrics();
     var path=Art+"/Meshes/"+building+"/LOD"+level+"_"+f.name+".asset";if(AssetDatabase.LoadAssetAtPath<Mesh>(path))throw new Exception("Derivative exists "+path);AssetDatabase.CreateAsset(mesh,path);f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);meshes++;
    }
    foreach(var r in g.GetComponentsInChildren<Renderer>()){r.sharedMaterials=r.sharedMaterials.Select(m=>ExistingMaterial(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
    lods.Add(new LOD(level==0?.42f:.012f,g.GetComponentsInChildren<Renderer>()));
   }
   var lod=assembly.gameObject.AddComponent<LODGroup>();lod.SetLODs(lods.ToArray());lod.RecalculateBounds();
   PrefabUtility.SaveAsPrefabAssetAndConnect(assembly.gameObject,Art+"/Prefabs/"+building+".prefab",InteractionMode.AutomatedAction);
  }
  foreach(var r in root.Find("Measured greybox and collision").GetComponentsInChildren<Renderer>())r.enabled=false;
  var proxy=Box(root.Find("Measured greybox and collision"),"Balcony deck collision",32,-61.925f,34.5f,-60.875f,3.04f,3.2f,ExistingMaterial("VH_Steel"));proxy.GetComponent<Renderer>().enabled=false;
  var lamps=Group("New area practical lamps",root);var added=new List<Light>();
  foreach(var spec in new[]{new Vector4(31,2.8f,-61.02f,180),new Vector4(30,2.8f,-71.98f,0),new Vector4(45.98f,2.8f,-69.0f,-90),new Vector4(39.98f,2.8f,-56.2f,90)}){
   var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(lamps,false);fixture.transform.position=new Vector3(spec.x,spec.y,spec.z);fixture.transform.rotation=Quaternion.Euler(0,spec.w,0);
   var t=Group("Warm downward pool",fixture.transform);t.localPosition=new Vector3(0,-.02f,.414f);t.localRotation=Quaternion.Euler(65,0,0);var l=t.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.76f,.48f);l.intensity=2.1f;l.range=10;l.spotAngle=130;l.innerSpotAngle=75;l.shadows=LightShadows.None;added.Add(l);
  }
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Concat(added).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Concat(added).ToArray();
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Concat(added.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true})).ToArray();
  Save();return new{meshes,buildings=3,boundaryAssemblies=1,externalLights=added.Count,source="Ward masonry, independent building LODs, existing PBR materials"};
 }
 static Vector3 V(JToken a)=>new Vector3((float)a[0],(float)a[1],(float)a[2]);
 static Material DecalMaterial(string key){
  if(key.StartsWith("generated:"))return Load<Material>("Assets/AthenHill/Art/ResidentialWeathering20261127/Materials/Poster_"+key.Substring(10)+".mat");
  if(key.StartsWith("notice:"))return Load<Material>("Assets/AthenHill/Art/Weathering/"+key.Substring(7)+".mat");
  if(key=="wall_skirt")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalWallSkirt.mat");
  if(key=="sand_sheet")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalSheet.mat");
  return Load<Material>("Assets/AthenHill/Art/Weathering/Sand grime scuffs and runoff.mat");
 }
 static object Dressing(){
  var root=Need(Root).transform;if(root.Find("Lived-in repair court"))throw new Exception("Dressing already installed");
  var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));var group=Group("Lived-in repair court",root);var props=Group("Shared work and households",group);var indoor=Group("Repair bay contents",group);var supports=new Dictionary<string,GameObject>();
  GameObject Put(GameObject prefab,Transform parent,JToken j,bool plant=false){
   var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.name=(string)j["name"]+" · "+prefab.name;go.transform.SetParent(parent,false);go.transform.position=V(j["p"]);go.transform.localScale=Vector3.one*(float)j["scale"];
   go.transform.rotation=plant?Quaternion.FromToRotation(Vector3.up,V(j["normal"]))*Quaternion.Euler(0,(float)j["yaw"],0):Quaternion.Euler(0,(float)j["yaw"],0);
   if(plant)foreach(var t in go.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);
   PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);return go;
  }
  foreach(var j in layout["props"]){
   string name=(string)j["name"],id=(string)j["id"];var prefab=Load<GameObject>((string)j["kit"]=="simready"?"Assets/AthenHill/Prefabs/WardClutter/"+id+".prefab":"Assets/AthenHill/Prefabs/StreetDressing/SD_"+id+".prefab");
   var go=Put(prefab,name.StartsWith("bay ")?indoor:props,j);float target=(float)j["p"][1];
   if(j["support"]!=null)target+=supports[(string)j["support"]].GetComponentsInChildren<Renderer>(true).Max(r=>r.bounds.max.y);
   float floor=go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y);go.transform.position+=Vector3.up*(target-floor);PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);supports.Add(name,go);
  }
  var sand=Group("Uneven windblown sand",group);foreach(var j in layout["drifts"])Put(Load<GameObject>("Assets/AthenHill/Prefabs/WallFootDrifts/WFD_"+(string)j["piece"]+".prefab"),sand,j);
  var plants=Group("Joint weeds and wall growth",group);foreach(var j in layout["plants"])Put(Load<GameObject>("Assets/AthenHill/Art/ResidentialWeathering20261127/Plants/"+(string)j["kind"]+".prefab"),plants,j,true);
  var papers=Group("Posters and accumulated traces",group);foreach(var j in layout["decals"]){
   var t=Group((string)j["name"],papers);var n=V(j["normal"]);t.position=V(j["p"]);t.rotation=Quaternion.LookRotation(n,Mathf.Abs(n.y)>.9f?Vector3.forward:Vector3.up);
   var d=t.gameObject.AddComponent<DecalProjector>();d.material=DecalMaterial((string)j["mat"]);d.size=new Vector3((float)j["size"][0],(float)j["size"][1],Mathf.Abs(n.y)>.9f?.07f:.16f);d.pivot=Vector3.zero;d.fadeFactor=(float)j["fade"];d.drawDistance=40;d.fadeScale=.7f;d.startAngleFade=60;d.endAngleFade=80;
   int tile=(int)j["tile"];if(tile>=0){d.uvScale=new Vector2(.49f,.49f);d.uvBias=new Vector2(tile%2*.5f+.005f,tile<2?.505f:.005f);}
  }
  // Authored, layer-restricted bay lamps. Avoid adding a second actor-probe owner;
  // the existing InteriorLighting actor restoration assumes one active owner.
  var room=Group("Repair bay practical lighting",root);
  foreach(var r in indoor.GetComponentsInChildren<Renderer>(true).Concat(root.Find("Finished architecture/Workshop").GetComponentsInChildren<Renderer>(true).Where(r=>r.name.Contains("_Interior")))){r.renderingLayerMask|=1u<<7;PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
  var il=new List<Light>();foreach(float z in new[]{-64f,-72.5f}){
   var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(room,false);fixture.transform.position=new Vector3(55.68f,3,z);fixture.transform.rotation=Quaternion.Euler(0,-90,0);
   var t=Group("Indoor practical",fixture.transform);t.localPosition=new Vector3(0,0,.45f);var l=t.gameObject.AddComponent<Light>();l.type=LightType.Point;l.color=new Color(1,.81f,.59f);l.intensity=1.8f;l.range=11;l.renderingLayerMask=1<<7;l.shadows=LightShadows.None;il.Add(l);
  }
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Concat(il.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Static,pool=false})).ToArray();Save();return new{props=supports.Count,sand=layout["drifts"].Count(),plants=layout["plants"].Count(),decals=layout["decals"].Count(),indoorLamps=il.Count};
 }

 static object Refresh(){
  var finish=Need(Root).transform.Find("Finished architecture");int changed=0;
  foreach(var building in new[]{"NorthHomes","SouthHomes","Workshop","Boundary"}){
   var sources=new Dictionary<string,MeshFilter>();for(int lod=0;lod<2;lod++)foreach(var f in Load<GameObject>(Art+"/Models/"+building+"_LOD"+lod+".glb").GetComponentsInChildren<MeshFilter>())sources.Add(f.name,f);
   void Apply(Transform t){foreach(var f in t.GetComponentsInChildren<MeshFilter>(true)){
    var source=sources[f.name];if(!AssetDatabase.GetAssetPath(f.sharedMesh).StartsWith(Art+"/Meshes/"))throw new Exception("Refusing imported mesh overwrite");
    EditorUtility.CopySerialized(source.sharedMesh,f.sharedMesh);f.sharedMesh.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(f.sharedMesh);
    var r=f.GetComponent<Renderer>();r.sharedMaterials=source.GetComponent<Renderer>().sharedMaterials.Select(m=>ExistingMaterial(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);changed++;
   }}
   Apply(finish.Find(building));var path=Art+"/Prefabs/"+building+".prefab";var prefab=PrefabUtility.LoadPrefabContents(path);try{Apply(prefab.transform);PrefabUtility.SaveAsPrefabAsset(prefab,path);}finally{PrefabUtility.UnloadPrefabContents(prefab);}
   var group=finish.Find(building).GetComponent<LODGroup>();group.RecalculateBounds();PrefabUtility.RecordPrefabInstancePropertyModifications(group);
  }
  Save();return new{refreshed=changed,scope="New repair-court derived meshes only; GUIDs retained"};
 }
 static object Restock(){
  var root=Need(Root).transform;var group=root.Find("Lived-in repair court");var indoor=group.Find("Repair bay contents");var props=group.Find("Shared work and households");
  var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));var existing=props.Cast<Transform>().Concat(indoor.Cast<Transform>()).ToDictionary(t=>t.name.Split(new[]{" · "},StringSplitOptions.None)[0],t=>t.gameObject);int added=0;
  foreach(var j in layout["props"]){
   string name=(string)j["name"];if(existing.TryGetValue(name,out var go)&&name!="bay anvil")continue;
   if(!go){var id=(string)j["id"];var prefab=Load<GameObject>((string)j["kit"]=="simready"?"Assets/AthenHill/Prefabs/WardClutter/"+id+".prefab":"Assets/AthenHill/Prefabs/StreetDressing/SD_"+id+".prefab");go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.name=name+" · "+prefab.name;go.transform.SetParent(name.StartsWith("bay ")?indoor:props,false);existing[name]=go;added++;}
   go.transform.position=V(j["p"]);go.transform.rotation=Quaternion.Euler(0,(float)j["yaw"],0);go.transform.localScale=Vector3.one*(float)j["scale"];
   foreach(var r in go.GetComponentsInChildren<Renderer>(true)){r.renderingLayerMask|=1u<<7;PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
   float target=(float)j["p"][1];if(j["support"]!=null)target+=existing[(string)j["support"]].GetComponentsInChildren<Renderer>(true).Max(r=>r.bounds.max.y);
   go.transform.position+=Vector3.up*(target-go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);
  }
  var wanted=new HashSet<string>(layout["props"].Select(j=>(string)j["name"]));int removed=0;
  foreach(var key in existing.Keys.Where(n=>n.StartsWith("caught everyday rubbish ")&&!wanted.Contains(n)).ToArray()){Object.DestroyImmediate(existing[key]);existing.Remove(key);removed++;}
  var papers=group.Find("Posters and accumulated traces");foreach(var j in layout["decals"].Where(j=>((string)j["name"]).StartsWith("working-floor")||((string)j["name"]).StartsWith("bay entry"))){
   if(papers.Find((string)j["name"]))continue;var t=Group((string)j["name"],papers);t.position=V(j["p"]);t.rotation=Quaternion.LookRotation(V(j["normal"]),Vector3.forward);var d=t.gameObject.AddComponent<DecalProjector>();d.material=DecalMaterial((string)j["mat"]);d.size=new Vector3((float)j["size"][0],(float)j["size"][1],.07f);d.pivot=Vector3.zero;d.fadeFactor=(float)j["fade"];d.drawDistance=40;d.fadeScale=.7f;
   int tile=(int)j["tile"];if(tile>=0){d.uvScale=new Vector2(.49f,.49f);d.uvBias=new Vector2(tile%2*.5f+.005f,tile<2?.505f:.005f);}
  }
  var collision=root.Find("Measured greybox and collision");if(!collision.Find("Anvil pedestal collision")){var proxy=Box(collision,"Anvil pedestal collision",51.625f,-71.675f,52.175f,-71.125f,0,.80f,ExistingMaterial("VH_Steel"));proxy.GetComponent<Renderer>().enabled=false;}
  Save();return new{addedProps=added,removedObsoleteOwnedLitter=removed,totalProps=existing.Count,anvil="37 cm bench anvil on an 80 cm braced pedestal"};
 }

 static object Polish(){
  var root=Need(Root).transform;var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));int papers=0;
  foreach(var j in layout["decals"].Where(j=>((string)j["mat"]).StartsWith("generated:"))){
   var d=root.GetComponentsInChildren<DecalProjector>(true).Single(d=>d.name==(string)j["name"]);d.size=new Vector3((float)j["size"][0],(float)j["size"][1],d.size.z);d.transform.position=V(j["p"]);papers++;
  }
  var cams=root.Find("Repair court review cameras");if(!cams.Find("cam_rc_work_island"))CameraAt(cams,"cam_rc_work_island",new Vector3(34,1.65f,-63),new Vector3(36.3f,1,-65.7f));
  if(!cams.Find("cam_rc_bay_inside"))CameraAt(cams,"cam_rc_bay_inside",new Vector3(50,1.65f,-66),new Vector3(54,1.4f,-72));
  if(!cams.Find("cam_rc_shared_boundary"))CameraAt(cams,"cam_rc_shared_boundary",new Vector3(21,1.65f,-64),new Vector3(16.3f,1.5f,-64.8f));
  Save();return new{correctAspectPapers=papers,closeCameras=3};
 }

 static object ReviseGreybox(){
  var t=Need(Root+"/Measured greybox and collision/North homes").transform;t.position=new Vector3(31,3.2f,-57.5f);t.localScale=new Vector3(18,6.4f,7);
  var cam=Need("cam_rc_homes").transform;cam.rotation=Quaternion.LookRotation(new Vector3(29,4,-61)-cam.position);Save();return "North row moved clear of front street";
 }
 static object Verify(){
  var root=Need(Root);Physics.SyncTransforms();var errors=new List<string>();int samples=0;float maxError=0;
  foreach(var route in Routes)for(int i=1;i<route.Length;i++)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(route[i-1],route[i])/.2f);k<=n;k++){
   var p=Vector3.Lerp(route[i-1],route[i],k/(float)n);samples++;
   var hits=Physics.OverlapCapsule(p+Vector3.up*.4f,p+Vector3.up*1.45f,.36f,~(1<<8),QueryTriggerInteraction.Ignore);
   foreach(var c in hits)if(errors.Count<30)errors.Add("Blocked "+p.ToString()+" "+PathOf(c.transform));
   if(!Physics.Raycast(p+Vector3.up*2,Vector3.down,out var ground,4,~(1<<8),QueryTriggerInteraction.Ignore))errors.Add("No floor "+p);else maxError=Mathf.Max(maxError,Mathf.Abs(ground.point.y));
  }
  if(maxError>.06f)errors.Add("Ground discontinuity "+maxError);
  foreach(var r in root.GetComponentsInChildren<Renderer>(true))if(r.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")))errors.Add("Bad material "+r.name);
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources||c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))errors.Add("Stale city chunks");
  var finish=root.transform.Find("Finished architecture");if(finish){
   foreach(var name in new[]{"NorthHomes","SouthHomes","Workshop","Boundary"}){var t=finish.Find(name);if(!t||!PrefabUtility.IsPartOfPrefabInstance(t.gameObject)||!t.GetComponent<LODGroup>()||t.GetComponent<LODGroup>().GetLODs().Length!=2)errors.Add("Missing editable prefab/LODs "+name);}
   foreach(var f in finish.GetComponentsInChildren<MeshFilter>(true)){var r=f.GetComponent<Renderer>();if(!f.sharedMesh||f.sharedMesh.subMeshCount!=r.sharedMaterials.Length)errors.Add("Submesh material mismatch "+f.name);if(f.sharedMesh.uv.Length!=f.sharedMesh.vertexCount)errors.Add("Missing UV0 "+f.name);}
   if(root.transform.Find("Measured greybox and collision").GetComponentsInChildren<Renderer>().Any(r=>r.enabled))errors.Add("Greybox still visible");
  }
  var report=new{passed=errors.Count==0,errors,samples,maxError,renderers=root.GetComponentsInChildren<Renderer>(true).Length};Write("verify.json",report);if(errors.Count>0)throw new Exception(string.Join("; ",errors));return report;
 }
 static object Rollback(){
  var record=JObject.Parse(File.ReadAllText(Evidence+"originals.json"));
  foreach(var j in record["meshes"]){var f=Need((string)j["path"]).GetComponent<MeshFilter>();var mesh=AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath((string)j["guid"])).OfType<Mesh>().FirstOrDefault(m=>{AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string g,out long id);return id==(long)j["localId"];});if(!mesh)throw new Exception("Rollback mesh unavailable");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);}
  foreach(var j in record["disabledColliders"]){var c=Need((string)j).GetComponent<Collider>();c.enabled=true;PrefabUtility.RecordPrefabInstancePropertyModifications(c);}
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var n in new[]{"repaircourt_north","repaircourt_south","repaircourt_square","repaircourt_bay"}){var t=bridge.landmarks.Find(n);if(t)Object.DestroyImmediate(t.gameObject);}
  var root=GameObject.Find(Root);if(root)Object.DestroyImmediate(root);
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Where(l=>l.light).ToArray();
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Where(l=>l).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Where(l=>l).ToArray();Save();return "Removed only east repair court and restored prior terrain/shared edge references";
 }
 public static void RunBatch(){int code=0;try{EditorSceneManager.OpenScene(Scene);var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");foreach(var step in (i>=0?args[i+1]:"survey").Split(',')){object o=step=="survey"?Survey():step=="install"?Install():step=="revise-greybox"?ReviseGreybox():step=="refresh"?Refresh():step=="polish"?Polish():step=="restock"?Restock():step=="finish"?Finish():step=="dressing"?Dressing():step=="verify"?Verify():step=="rollback"?Rollback():throw new Exception("Unknown step "+step);Debug.Log("[NextArea] "+step+" "+JsonConvert.SerializeObject(o));}}catch(Exception e){Debug.LogException(e);code=1;}EditorApplication.Exit(code);}
}}
