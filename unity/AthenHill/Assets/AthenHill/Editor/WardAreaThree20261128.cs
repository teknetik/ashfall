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
public static class WardAreaThree20261128 {
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string Evidence="../evidence/area3/20261128/";
 const string Root="Ward cistern lane (20261128)";
 const string Art="Assets/AthenHill/Art/CisternLane20261128";
 const string Here="../../art/ward_area3_20261128/";
 static Rect Cut;static Matrix4x4 ClipTransform;
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static void Write(string name,object o){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(o,Formatting.Indented));}
 static object Survey(){
  Physics.SyncTransforms(); var regions=new[]{new Rect(60,-86,40,41),new Rect(16,-124,44,38),new Rect(60,-45,40,35)};
  var names=new[]{"east","south","northeast"};var result=new List<object>();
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
            var mesh=new Mesh {name=source.name+"_CisternLaneCut",indexFormat=IndexFormat.UInt32};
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

 static readonly (string,Vector3)[] Marks={
  ("cistern_north",new Vector3(62.3f,0,-51)),("cistern_south",new Vector3(62.3f,0,-83)),
  ("cistern_square",new Vector3(72,0,-65)),("cistern_wash",new Vector3(78.5f,0,-73.5f))};
 static object Install(){
  if(GameObject.Find(Root))throw new Exception("Already installed; edit saved content or explicitly roll back this layer");
  Directory.CreateDirectory(Art+"/Terrain");Directory.CreateDirectory(Evidence);AssetDatabase.Refresh();
  if(!File.Exists(Evidence+"scene-before-install.unity"))File.Copy(Scene,Evidence+"scene-before-install.unity");
  var root=Group(Root,null);var source=Group("Measured greybox and collision",root);
  var stone=Load<Material>("Assets/AthenHill/Art/VanguardHall/Materials/VH_Ashlar.mat");
  var pave=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags.mat");
  var lane=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags_Band.mat");
  Box(root,"Terrace - continuous ground",60,-86,86,-45,-2.4f,0,pave);
  Box(source,"North homes",64,-61,81,-54,0,6.4f,stone);
  Box(source,"South homes",64,-80,73,-71,0,9.6f,stone);
  var site=Group("Retaining boundary",source);
  Box(site,"East retaining",86,-86.3f,86.3f,-44.7f,-2.4f,3,stone);
  Box(site,"South retaining",60.3f,-86.3f,86,-86,-2.4f,3,stone);
  Box(site,"North retaining",60.3f,-45,86,-44.7f,-2.4f,3,stone);
  // Shelter proxies preserve open sides and actual usable spaces around the troughs.
  foreach(float x in new[]{77f,81f})foreach(float z in new[]{-77f,-70f})Box(source,"Wash shelter post",x-.07f,z-.07f,x+.07f,z+.07f,0,3.1f,stone);
  Box(source,"Shelter roof",76.7f,-77.25f,81.3f,-69.68f,3.1f,3.19f,stone);
  foreach(float z in new[]{-75.6f,-72.1f})Box(source,"Stone wash trough",79.7f,z-.85f,80.7f,z+.85f,0,.85f,stone);
  Box(source,"Cistern pedestal",66.9f,-68.9f,69.1f,-66.7f,0,.45f,stone);
  var tank=GameObject.CreatePrimitive(PrimitiveType.Cylinder);tank.name="Communal cistern";tank.transform.SetParent(source,false);tank.transform.position=new Vector3(68,1.45f,-67.8f);tank.transform.localScale=new Vector3(1.72f,1,1.72f);tank.GetComponent<Renderer>().sharedMaterial=stone;
  var paving=Group("Street surfaces",root);
  Box(paving,"North connection street",58,-53,85,-49,0,.012f,lane,false);
  Box(paving,"South connection street",58,-85,85,-81,0,.012f,lane,false);
  Box(paving,"West linking lane",60.6f,-83,64,-51,0,.012f,lane,false);
  Box(paving,"East domestic lane",81.7f,-83,85.3f,-51,0,.012f,lane,false);
  Box(paving,"Shared water crossing",62.3f,-66.5f,83.5f,-63.5f,0,.012f,lane,false);
  var originals=new JObject{["meshes"]=new JArray(),["disabledColliders"]=new JArray()};int changed=0;
  void Record(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((JArray)originals["meshes"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id});}
  foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>()){
   var b=f.GetComponent<Renderer>().bounds;if(b.max.x<=60.3f||b.min.x>=86.35f||b.max.z<=-86.35f||b.min.z>=-44.7f)continue;
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(60.3f,-86.35f,86.35f,-44.7f));
   var path=Art+"/Terrain/Basin_"+changed+".asset";if(AssetDatabase.LoadAssetAtPath<Mesh>(path))throw new Exception("Terrain derivative exists");AssetDatabase.CreateAsset(mesh,path);f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);changed++;
  }
  var edge=Need("Ward east repair court (20261127)/Measured greybox and collision/Retaining boundary/East retaining").GetComponent<Collider>();
  if(!edge.enabled)throw new Exception("Area 2 edge already changed");((JArray)originals["disabledColliders"]).Add(PathOf(edge.transform));edge.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(edge);
  foreach(var span in new[]{new Vector2(-86,-85.1f),new Vector2(-80.9f,-53.1f),new Vector2(-48.9f,-45)})Box(site,"Retained shared boundary",60,span.x,60.3f,span.y,-2.4f,3,stone);
  int openings=0;
  foreach(var f in Need("Ward east repair court (20261127)/Finished architecture/Boundary").GetComponentsInChildren<MeshFilter>(true)){
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(59.5f,-53.1f,60.6f,-48.9f));var second=ClipMesh(mesh,f.transform,Rect.MinMaxRect(59.5f,-85.1f,60.6f,-80.9f));Object.DestroyImmediate(mesh);
   AssetDatabase.CreateAsset(second,Art+"/Terrain/PreviousBoundary_"+openings+".asset");f.sharedMesh=second;PrefabUtility.RecordPrefabInstancePropertyModifications(f);openings++;
  }
  if(openings!=4)throw new Exception("Expected both old boundary LODs / material objects; got "+openings);
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var row in Marks){if(bridge.landmarks.Find(row.Item1))throw new Exception("Landmark conflict");Group(row.Item1,bridge.landmarks).position=row.Item2;}
  var cams=Group("Cistern lane review cameras",root);
  CameraAt(cams,"cam_cl_entry",new Vector3(58.5f,1.7f,-51),new Vector3(77,3,-56));
  CameraAt(cams,"cam_cl_square",new Vector3(62.3f,1.7f,-65),new Vector3(78,2,-68));
  CameraAt(cams,"cam_cl_homes",new Vector3(79,1.7f,-66.5f),new Vector3(72,4,-60));
  CameraAt(cams,"cam_cl_wash",new Vector3(75.3f,1.7f,-73.5f),new Vector3(80.2f,1.3f,-73.5f));
  CameraAt(cams,"cam_cl_rear",new Vector3(83.5f,1.7f,-83),new Vector3(68,4,-77));
  CameraAt(cams,"cam_cl_overview",new Vector3(95,26,-96),new Vector3(73,0,-65));
  CameraAt(cams,"cam_cl_cistern",new Vector3(71,1.65f,-65.3f),new Vector3(68,1.25f,-67.8f));
  CameraAt(cams,"cam_cl_shared_boundary",new Vector3(64,1.65f,-65),new Vector3(60.3f,1.5f,-67));
  File.WriteAllText(Evidence+"originals.json",originals.ToString(Formatting.Indented));Save();return new{installed=Root,terrainCuts=changed,boundaryObjectsOpened=openings};
 }
 static readonly Vector3[][] Routes={
  new[]{new Vector3(58.5f,0,-51),new Vector3(83.5f,0,-51),new Vector3(83.5f,0,-83),new Vector3(58.5f,0,-83)},
  new[]{new Vector3(62.3f,0,-51),new Vector3(62.3f,0,-83)},
  new[]{new Vector3(62.3f,0,-65),new Vector3(83.5f,0,-65)},
  new[]{new Vector3(75.3f,0,-65),new Vector3(75.3f,0,-83)},
  new[]{new Vector3(75.3f,0,-73.5f),new Vector3(78.5f,0,-73.5f)},
  new[]{new Vector3(77.9f,0,-65),new Vector3(77.9f,0,-61.4f)},
  new[]{new Vector3(75.3f,0,-69.8f),new Vector3(69.9f,0,-69.8f),new Vector3(69.9f,0,-70.6f)} };
 static Material ExistingMaterial(string name){
  string folder=name.StartsWith("VH_")?"VanguardHall":"WardShops";
  return Load<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat");
 }
 static object Finish(){
  var root=Need(Root).transform;if(root.Find("Finished architecture"))throw new Exception("Architecture already installed");
  var audit=JObject.Parse(File.ReadAllText(Here+"review/geometry-audit.json"));if(!(bool)audit["passed"])throw new Exception("Unresolved Blender geometry audit");
  Directory.CreateDirectory(Art+"/Meshes");Directory.CreateDirectory(Art+"/Prefabs");AssetDatabase.Refresh();
  var finish=Group("Finished architecture",root);int meshes=0;
  foreach(var building in new[]{"NorthHomes","SouthHomes","Utility","Boundary"}){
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
  var proxy=Box(root.Find("Measured greybox and collision"),"Balcony deck collision",73.375f,-61.925f,75.875f,-60.875f,3.04f,3.2f,ExistingMaterial("VH_Steel"));proxy.GetComponent<Renderer>().enabled=false;
  var lamps=Group("New area practical lamps",root);var added=new List<Light>();
  foreach(var spec in new[]{new Vector4(72.5f,2.8f,-61.02f,180),new Vector4(68.5f,2.8f,-70.98f,0),new Vector4(80.98f,2.8f,-58,90),new Vector4(77.02f,2.8f,-70,90),new Vector4(80.98f,2.8f,-77,-90)}){
   var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(lamps,false);fixture.transform.position=new Vector3(spec.x,spec.y,spec.z);fixture.transform.rotation=Quaternion.Euler(0,spec.w,0);
   var t=Group("Warm downward pool",fixture.transform);t.localPosition=new Vector3(0,-.02f,.414f);t.localRotation=Quaternion.Euler(65,0,0);var l=t.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.76f,.48f);l.intensity=(spec.x==77.02f||spec.x==80.98f&&spec.z==-77)?2.5f:2.1f;l.range=10;l.spotAngle=130;l.innerSpotAngle=75;l.shadows=LightShadows.None;added.Add(l);
  }
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Concat(added).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Concat(added).ToArray();
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Concat(added.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true})).ToArray();
  Save();return new{meshes,buildings=2,boundaryAssemblies=1,externalLights=added.Count,source="Ward masonry, independent building LODs, existing PBR materials"};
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
  var root=Need(Root).transform;if(root.Find("Lived-in cistern lane"))throw new Exception("Dressing already installed");
  var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));var group=Group("Lived-in cistern lane",root);var props=Group("Shared work and households",group);var indoor=Group("Laundry work items",group);var supports=new Dictionary<string,GameObject>();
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
  Save();return new{props=supports.Count,sand=layout["drifts"].Count(),plants=layout["plants"].Count(),decals=layout["decals"].Count()};
 }
 static object LightingFix(){
  var lamps=Need(Root).transform.Find("New area practical lamps");
  var front=lamps.Cast<Transform>().Single(t=>Vector3.Distance(t.position,new Vector3(76.98f,2.8f,-70))<.05f);
  front.position=new Vector3(77.02f,2.8f,-70);front.rotation=Quaternion.Euler(0,90,0);PrefabUtility.RecordPrefabInstancePropertyModifications(front);
  front.GetComponentInChildren<Light>().intensity=2.5f;
  if(lamps.Cast<Transform>().Any(t=>Vector3.Distance(t.position,new Vector3(80.98f,2.8f,-77))<.1f))throw new Exception("Back shelter light already installed");
  var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(lamps,false);fixture.transform.position=new Vector3(80.98f,2.8f,-77);fixture.transform.rotation=Quaternion.Euler(0,-90,0);
  var lampNode=Group("Warm downward pool",fixture.transform);lampNode.localPosition=new Vector3(0,-.02f,.414f);lampNode.localRotation=Quaternion.Euler(65,0,0);var l=lampNode.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.76f,.48f);l.intensity=2.5f;l.range=10;l.spotAngle=130;l.innerSpotAngle=75;l.shadows=LightShadows.None;
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Append(l).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Append(l).ToArray();
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Append(new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true}).ToArray();Save();return "Two inward-facing, post-mounted wash shelter lamps; no exposure or ambient change";
 }
 static object ClearanceFix(){
  var j=JObject.Parse(File.ReadAllText(Here+"layout.json"))["props"].Single(j=>(string)j["name"]=="south watering can");
  var go=Need(Root+"/Lived-in cistern lane/Shared work and households/south watering can · SD_watering_can");
  go.transform.position=V(j["p"]);float floor=go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y);go.transform.position+=Vector3.up*((float)j["p"][1]-floor);PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);
  var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));
  foreach(var paper in layout["decals"].Where(j=>((string)j["mat"]).StartsWith("generated:"))){
   var t=Need(Root+"/Lived-in cistern lane/Posters and accumulated traces/"+(string)paper["name"]).transform;t.position=V(paper["p"]);
  }
  Save();return "Watering can clear of door approach; original-aspect papers positioned on solid masonry";
 }
 static object Refresh(){
  var finish=Need(Root).transform.Find("Finished architecture");int changed=0;
  foreach(var building in new[]{"NorthHomes","SouthHomes","Utility","Boundary"}){
   var sources=new Dictionary<string,MeshFilter>();for(int lod=0;lod<2;lod++)foreach(var f in Load<GameObject>(Art+"/Models/"+building+"_LOD"+lod+".glb").GetComponentsInChildren<MeshFilter>())sources.Add(f.name,f);
   void Apply(Transform t){foreach(var f in t.GetComponentsInChildren<MeshFilter>(true)){
    var source=sources[f.name];if(!AssetDatabase.GetAssetPath(f.sharedMesh).StartsWith(Art+"/Meshes/"))throw new Exception("Refusing imported mesh overwrite");
    EditorUtility.CopySerialized(source.sharedMesh,f.sharedMesh);f.sharedMesh.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(f.sharedMesh);
    var r=f.GetComponent<Renderer>();r.sharedMaterials=source.GetComponent<Renderer>().sharedMaterials.Select(m=>ExistingMaterial(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);changed++;
   }}
   Apply(finish.Find(building));var path=Art+"/Prefabs/"+building+".prefab";var prefab=PrefabUtility.LoadPrefabContents(path);try{Apply(prefab.transform);PrefabUtility.SaveAsPrefabAsset(prefab,path);}finally{PrefabUtility.UnloadPrefabContents(prefab);}
   var group=finish.Find(building).GetComponent<LODGroup>();group.RecalculateBounds();PrefabUtility.RecordPrefabInstancePropertyModifications(group);
  }
  Save();return new{refreshed=changed,scope="New cistern-lane derived meshes only; GUIDs retained"};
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
   foreach(var name in new[]{"NorthHomes","SouthHomes","Utility","Boundary"}){var t=finish.Find(name);if(!t||!PrefabUtility.IsPartOfPrefabInstance(t.gameObject)||!t.GetComponent<LODGroup>()||t.GetComponent<LODGroup>().GetLODs().Length!=2)errors.Add("Missing editable prefab/LODs "+name);}
   foreach(var f in finish.GetComponentsInChildren<MeshFilter>(true)){var r=f.GetComponent<Renderer>();if(!f.sharedMesh||f.sharedMesh.subMeshCount!=r.sharedMaterials.Length)errors.Add("Submesh material mismatch "+f.name);if(f.sharedMesh.uv.Length!=f.sharedMesh.vertexCount)errors.Add("Missing UV0 "+f.name);}
   if(root.transform.Find("Measured greybox and collision").GetComponentsInChildren<Renderer>().Any(r=>r.enabled))errors.Add("Greybox still visible");
  }
  if(finish){
   var passage=new Bounds(new Vector3(76.9f,1.1f,-73.5f),new Vector3(3.92f,1.8f,.72f));
   foreach(var r in finish.GetComponentsInChildren<Renderer>(true).Where(r=>r.name.Contains("Utility_drying")))if(r.bounds.Intersects(passage))errors.Add("Textile crosses shelter entrance "+r.name);
  }
  var dressing=root.transform.Find("Lived-in cistern lane");
  if(dressing){
   var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));
   foreach(var pair in new[]{("props","Shared work and households"),("drifts","Uneven windblown sand"),("plants","Joint weeds and wall growth"),("decals","Posters and accumulated traces")}){
    int actual=dressing.Find(pair.Item2).childCount;if(actual!=layout[pair.Item1].Count())errors.Add("Placement count mismatch "+pair.Item1+": "+actual);
   }
   foreach(var j in layout["decals"].Where(j=>((string)j["mat"]).StartsWith("generated:"))){
    var paper=dressing.Find("Posters and accumulated traces/"+(string)j["name"]).GetComponent<DecalProjector>();
    if(Mathf.Abs(paper.size.x-(float)j["size"][0])>.0001f||Mathf.Abs(paper.size.y-(float)j["size"][1])>.0001f)errors.Add("Paper aspect changed "+j["name"]);
   }
  }
  var report=new{passed=errors.Count==0,errors,samples,maxError,renderers=root.GetComponentsInChildren<Renderer>(true).Length};Write("verify.json",report);if(errors.Count>0)throw new Exception(string.Join("; ",errors));return report;
 }
 static object Rollback(){
  var record=JObject.Parse(File.ReadAllText(Evidence+"originals.json"));
  foreach(var j in record["meshes"]){var f=Need((string)j["path"]).GetComponent<MeshFilter>();var mesh=AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath((string)j["guid"])).OfType<Mesh>().FirstOrDefault(m=>{AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string g,out long id);return id==(long)j["localId"];});if(!mesh)throw new Exception("Rollback mesh unavailable");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);}
  foreach(var j in record["disabledColliders"]){var c=Need((string)j).GetComponent<Collider>();c.enabled=true;PrefabUtility.RecordPrefabInstancePropertyModifications(c);}
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var n in new[]{"cistern_north","cistern_south","cistern_square","cistern_wash"}){var t=bridge.landmarks.Find(n);if(t)Object.DestroyImmediate(t.gameObject);}
  var root=GameObject.Find(Root);if(root)Object.DestroyImmediate(root);
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Where(l=>l.light).ToArray();
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Where(l=>l).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Where(l=>l).ToArray();Save();return "Removed only cistern lane and restored Area 2 terrain/shared edge references";
 }
 public static void RunBatch(){int code=0;try{EditorSceneManager.OpenScene(Scene);var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");foreach(var step in (i>=0?args[i+1]:"survey").Split(',')){object o=step=="survey"?Survey():step=="install"?Install():step=="finish"?Finish():step=="dressing"?Dressing():step=="lighting-fix"?LightingFix():step=="clearance-fix"?ClearanceFix():step=="refresh"?Refresh():step=="verify"?Verify():step=="rollback"?Rollback():throw new Exception("Unknown step "+step);Debug.Log("[AreaThree] "+step+" "+JsonConvert.SerializeObject(o));}}catch(Exception e){Debug.LogException(e);code=1;}EditorApplication.Exit(code);}
}}
