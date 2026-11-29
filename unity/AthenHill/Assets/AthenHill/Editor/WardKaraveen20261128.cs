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
public static class WardKaraveen20261128 {
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string Evidence="../evidence/karaveen/20261128/";
 const string Root="Ward Karaveen arrival yard (20261128)";
 const string Art="Assets/AthenHill/Art/Karaveen20261128";
 const string Here="../../art/ward_area5_karaveen_20261128/";
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static void Write(string name,object o){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(o,Formatting.Indented));}
 static object Survey(){
  Physics.SyncTransforms(); var regions=new[]{new Rect(43,-30,57,64),new Rect(58,32,38,38),new Rect(76,-52,68,26),new Rect(-46,38,74,36)};
  var names=new[]{"karaveen","freight","works_links","growers"};var result=new List<object>();
  var terrain=GameObject.Find("Basin expanse").GetComponentsInChildren<MeshFilter>();
  for(int k=0;k<4;k++){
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
  Write("survey.json",result);return new{candidates=4,output=Evidence+"survey.json"};
 }
 static Transform Group(string n,Transform p=null){var t=new GameObject(n).transform;t.SetParent(p,false);return t;}
 static GameObject Need(string n)=>GameObject.Find(n)??throw new Exception("Missing "+n);
 static T Load<T>(string n) where T:Object=>AssetDatabase.LoadAssetAtPath<T>(n)??throw new Exception("Missing asset "+n);
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static Vector3 V(JToken a)=>new Vector3((float)a[0],(float)a[1],(float)a[2]);
 static Material Mat(string name){
  string folder=name.StartsWith("VH_")?"VanguardHall":name.StartsWith("WG_")?"WestGate":name.StartsWith("TR_")?"TrainingRange":"WardShops";
  return Load<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat");
 }
 static GameObject Box(Transform p,string n,float x0,float z0,float x1,float z1,float y0,float y1,bool visible=true){
  var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name=n;g.transform.SetParent(p,false);g.transform.position=new Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);g.transform.localScale=new Vector3(x1-x0,y1-y0,z1-z0);g.GetComponent<Renderer>().sharedMaterial=Mat("VH_Ashlar");g.GetComponent<Renderer>().enabled=visible;return g;
 }
 static void CameraAt(Transform p,string n,Vector3 pos,Vector3 look){var t=Group(n,p);t.position=pos;t.rotation=Quaternion.LookRotation(look-pos);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 static readonly (string,Vector3)[] Marks={
  ("karaveen_spine",new Vector3(80,0,0)),("karaveen_north",new Vector3(80,0,31)),("karaveen_south",new Vector3(80,0,-27)),
  ("karaveen_packing",new Vector3(68.5f,0,-18.5f)),("karaveen_repair",new Vector3(90,0,-16)),("karaveen_trade",new Vector3(68.5f,0,24)),("karaveen_rest",new Vector3(90.5f,0,19.7f))};
 static readonly Vector3[][] Routes={
  new[]{new Vector3(43,0,0),new Vector3(80,0,0),new Vector3(80,0,12),new Vector3(43,0,12)},
  new[]{new Vector3(80,0,-27),new Vector3(80,0,31)},
  new[]{new Vector3(80,0,-12.6f),new Vector3(68.5f,0,-12.6f),new Vector3(68.5f,0,-18.5f)},
  new[]{new Vector3(80,0,-16),new Vector3(90,0,-16)},
  new[]{new Vector3(80,0,20),new Vector3(68.5f,0,20),new Vector3(68.5f,0,24)},
  new[]{new Vector3(80,0,16),new Vector3(90.5f,0,16),new Vector3(90.5f,0,19.7f)},
  new[]{new Vector3(80,0,5.9f),new Vector3(75.3f,0,5.9f)}};
 static Mesh Clip(Mesh mesh,Transform t,Rect rect)=>(Mesh)typeof(WardNextArea20261127).GetMethod("ClipMesh",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static).Invoke(null,new object[]{mesh,t,rect});
 static JObject Recovery;
 static void RecordMesh(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((JArray)Recovery["meshes"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id,["asset"]=AssetDatabase.GetAssetPath(f.sharedMesh),["materials"]=new JArray(f.GetComponent<Renderer>().sharedMaterials.Select(m=>AssetDatabase.GetAssetPath(m)))});}
 static void Disable(Collider c){((JArray)Recovery["colliders"]).Add(new JObject{["path"]=PathOf(c.transform),["enabled"]=c.enabled});c.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(c);}
 static void Retire(GameObject g){((JArray)Recovery["objects"]).Add(new JObject{["path"]=PathOf(g.transform),["active"]=g.activeSelf});g.SetActive(false);PrefabUtility.RecordPrefabInstancePropertyModifications(g);}
 static void Derivative(MeshFilter f,Rect rect,string key){RecordMesh(f);var mesh=Clip(f.sharedMesh,f.transform,rect);mesh.name=key;mesh.RecalculateUVDistributionMetrics();AssetDatabase.CreateAsset(mesh,Art+"/Terrain/"+key+".asset");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);}
 static void ShedCollision(Transform p,string name,float x0,float z0,float x1,float z1,float h,string front){
  var t=Group(name,p);
  if(front!="south")Box(t,"South skin",x0,z0,x1,z0+.24f,0,h);else {Box(t,"South left jamb",x0,z0,x0+.8f,z0+.24f,0,h);Box(t,"South right jamb",x1-.8f,z0,x1,z0+.24f,0,h);}
  if(front!="north")Box(t,"North skin",x0,z1-.24f,x1,z1,0,h);else {Box(t,"North left jamb",x0,z1-.24f,x0+.8f,z1,0,h);Box(t,"North right jamb",x1-.8f,z1-.24f,x1,z1,0,h);}
  if(front!="west")Box(t,"West skin",x0,z0,x0+.24f,z1,0,h);else {Box(t,"West lower jamb",x0,z0,x0+.24f,z0+.8f,0,h);Box(t,"West upper jamb",x0,z1-.8f,x0+.24f,z1,0,h);}
  if(front!="east")Box(t,"East skin",x1-.24f,z0,x1,z1,0,h);
  Box(t,"Roof and clear truss head",x0-.2f,z0-.2f,x1+.2f,z1+.2f,h-.85f,h+.05f);
 }
 static void OpenGates(Transform root){
  int total=0;
  foreach(var key in new[]{"A","B"}){
   var gate=Need("Ward west gate arches").transform.Cast<Transform>().Single(t=>t.name.Contains("arch "+key));
   foreach(var f in gate.GetComponentsInChildren<MeshFilter>(true).Where(f=>f.name.Contains("_Leaves_LOD")||f.name.Contains("_Iron_LOD"))){
    int level=int.Parse(f.name.Substring(f.name.LastIndexOf("LOD",StringComparison.Ordinal)+3,1));
    var model=Load<GameObject>(Art+"/Models/OpenGate"+key+"_LOD"+level+".glb");var original=f;var src=model.GetComponentsInChildren<MeshFilter>(true).Single(x=>x.name==original.name);
    RecordMesh(f);f.sharedMesh=src.sharedMesh;f.GetComponent<Renderer>().sharedMaterials=src.GetComponent<Renderer>().sharedMaterials.Select(m=>Mat(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(f);PrefabUtility.RecordPrefabInstancePropertyModifications(f.GetComponent<Renderer>());total++;
   }
   Disable(gate.GetComponentsInChildren<Collider>(true).Single(c=>c.name=="COL_WGA_Gate"+key+"_Leaves"));
   foreach(var d in gate.GetComponentsInChildren<DecalProjector>(true).Where(d=>d.name.Contains("grime")||d.name.Contains("stencil")&&d.transform.position.y<4.3f))Retire(d.gameObject);
   float z=key=="A"?0:12;
   foreach(float sign in new[]{-1f,1f})Box(root,"Retained open leaf "+key+" "+sign,48.4f,z+sign*2.51f-.12f,51.2f,z+sign*2.51f+.12f,.03f,4.55f,false);
  }
  if(total!=12)throw new Exception("Expected 12 retained leaf/iron meshes, got "+total);
 }
 public static object InstallLive(){
  if(EditorApplication.isPlaying||GameObject.Find(Root))throw new Exception("Exit Play / installed layer already exists");
  foreach(var n in new[]{"Ward residential greybox (20261127)","Ward east repair court (20261127)","Ward cistern lane (20261128)","Ward seed court (20261128)","Ward oasis food and gardens (20261128)"})Need(n);
  foreach(var folder in new[]{"Terrain","Meshes","Prefabs"})Directory.CreateDirectory(Art+"/"+folder);AssetDatabase.Refresh();
  Recovery=new JObject{["meshes"]=new JArray(),["colliders"]=new JArray(),["objects"]=new JArray()};
  var root=Group(Root);var source=Group("Measured greybox and collision",root);
  Box(source,"Supported arrival yard",58,-28,98,32,-2.4f,0);
  foreach(float z in new[]{0f,12f})Box(source,"Gate lane support",49,z-2.08f,60,z+2.08f,-2.4f,0);
  ShedCollision(source,"Packing shelter",62,-25,75,-15,4.15f,"north");ShedCollision(source,"Trade row",62,22,76,29,3.55f,"south");ShedCollision(source,"Cart repair",87,-23,96,-9,4.5f,"west");
  foreach(float x in new[]{85.5f,95.5f})foreach(float z in new[]{17f,28f})Box(source,"Rest canopy support",x-.075f,z-.075f,x+.075f,z+.075f,0,3.2f);
  Box(source,"Rest canopy head",85.25f,16.75f,95.75f,28.25f,2.7f,3.25f);
  foreach(var span in new[]{new Vector3(65,66.4f,.85f),new Vector3(66.4f,67.5f,1.3f),new Vector3(67.5f,68.4f,.45f),new Vector3(71.6f,72.5f,.55f),new Vector3(72.5f,74,1.6f)})Box(source,"Broken masonry remnant",span.x,-7.35f,span.y,-7,0,span.z);
  var survey=JObject.Parse(File.ReadAllText(Here+"saved-terrain-survey.json"));
  for(int z=-28;z<32;z+=2){float height=Mathf.Max(.7f,survey["samples"].Where(j=>(float)j["x"]==98&&(float)j["z"]>=z&&(float)j["z"]<=z+2&&j["y"].Type!=JTokenType.Null).Select(j=>(float)j["y"]+.45f).DefaultIfEmpty(.7f).Max());Box(source,"External shoulder support "+z,97.98f,z,98.35f,z+2,-2.4f,height);}
  int clipped=0;foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>()){
   var b=f.GetComponent<Renderer>().bounds;if(b.max.x<=58||b.min.x>=98.35f||b.max.z<=-28||b.min.z>=32)continue;Derivative(f,Rect.MinMaxRect(58,-28,98.35f,32),"Basin_Karaveen_"+clipped++);
  }
  int strip=0;foreach(var f in Need("Ward perimeter walls/Strip wall").GetComponentsInChildren<MeshFilter>(true)){
   var b=f.GetComponent<Renderer>().bounds;if(b.max.z<=-28||b.min.z>=32)continue;Derivative(f,Rect.MinMaxRect(54,-28,63,32),"OpenStrip_"+strip++);
  }
  Disable(Need("AuthoredWorld/COL_BLD_boundary_side").GetComponent<Collider>());
  Box(source,"Retained outer strip south",58,-45,60,-28,0,3);Box(source,"Retained outer strip north",58,32,60,45,0,3);
  OpenGates(source);
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var row in Marks){if(bridge.landmarks.Find(row.Item1))throw new Exception("Landmark conflict");Group(row.Item1,bridge.landmarks).position=row.Item2;}
  var cams=Group("Karaveen review cameras",root);
  CameraAt(cams,"cam_kav_gate",new Vector3(54,1.7f,0),new Vector3(48,2,0));CameraAt(cams,"cam_kav_arrival",new Vector3(61,1.7f,0),new Vector3(83,2,8));
  CameraAt(cams,"cam_kav_packing",new Vector3(68.5f,1.7f,-11),new Vector3(68.5f,1.4f,-21));CameraAt(cams,"cam_kav_trade",new Vector3(79,1.7f,19),new Vector3(69,1.8f,25));
  CameraAt(cams,"cam_kav_repair",new Vector3(83,1.7f,-16),new Vector3(94,2,-16));CameraAt(cams,"cam_kav_rest",new Vector3(82,1.7f,15),new Vector3(91,1.6f,24));
  CameraAt(cams,"cam_kav_overview",new Vector3(112,35,-40),new Vector3(78,1,3));CameraAt(cams,"cam_kav_shoulder",new Vector3(94,1.7f,2),new Vector3(98,2,-16));
  Write("recovery.json",Recovery);Save();return new{terrainDerivatives=clipped,stripMeshes=strip,openGateMeshes=12,root=Root};
 }
 static readonly string[] Assemblies={"PackingShelter","TradeRow","CartRepair","RestShade","BrokenRemnants","ArrivalApron","EastShoulder"};
 static Transform Assembly(Transform parent,string name,string asset,int levels=2){
  var assembly=Group(name,parent);var lods=new List<LOD>();Directory.CreateDirectory(Art+"/Meshes/"+name);AssetDatabase.Refresh();
  for(int level=0;level<levels;level++){
   var model=Load<GameObject>(Art+"/Models/"+asset+"_LOD"+level+".glb");var g=(GameObject)PrefabUtility.InstantiatePrefab(model);g.transform.SetParent(assembly,false);
   foreach(var f in g.GetComponentsInChildren<MeshFilter>()){
    var mesh=Object.Instantiate(f.sharedMesh);mesh.name=f.sharedMesh.name+"_StreamingMetrics";mesh.RecalculateUVDistributionMetrics();AssetDatabase.CreateAsset(mesh,Art+"/Meshes/"+name+"/LOD"+level+"_"+f.name+".asset");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);
   }
   foreach(var r in g.GetComponentsInChildren<Renderer>()){r.sharedMaterials=r.sharedMaterials.Select(m=>Mat(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
   lods.Add(new LOD(level==0?.35f:.012f,g.GetComponentsInChildren<Renderer>()));
  }
  var lod=assembly.gameObject.AddComponent<LODGroup>();lod.SetLODs(lods.ToArray());lod.RecalculateBounds();PrefabUtility.SaveAsPrefabAssetAndConnect(assembly.gameObject,Art+"/Prefabs/"+name+".prefab",InteractionMode.AutomatedAction);return assembly;
 }
 public static object FinishLive(){
  var root=Need(Root).transform;if(root.Find("Finished architecture"))throw new Exception("Already finished; edit owned content");
  if(!(bool)JObject.Parse(File.ReadAllText(Here+"review/geometry-audit.json"))["passed"])throw new Exception("Geometry audit failed");
  var finish=Group("Finished architecture",root);foreach(var name in Assemblies)Assembly(finish,name,name);
  var cart=Assembly(finish,"CargoCartMaster","CargoCart");var cartPrefab=Load<GameObject>(Art+"/Prefabs/CargoCartMaster.prefab");cart.position=new Vector3(91,0,-1);cart.rotation=Quaternion.Euler(0,20,0);PrefabUtility.RecordPrefabInstancePropertyModifications(cart);
  foreach(var p in new[]{new Vector4(65,0,17,90),new Vector4(84,0,-24,-15)}){var g=(GameObject)PrefabUtility.InstantiatePrefab(cartPrefab);g.transform.SetParent(finish,false);g.name="Loaded static caravan trailer";g.transform.position=new Vector3(p.x,p.y,p.z);g.transform.rotation=Quaternion.Euler(0,p.w,0);PrefabUtility.RecordPrefabInstancePropertyModifications(g.transform);}
  foreach(var t in finish.Cast<Transform>().Where(t=>t.name=="CargoCartMaster"||t.name=="Loaded static caravan trailer")){
   var c=t.gameObject.AddComponent<BoxCollider>();c.center=new Vector3(0,.94f,0);c.size=new Vector3(2.35f,1.8f,4.0f);PrefabUtility.RecordPrefabInstancePropertyModifications(c);
  }
  foreach(var r in root.Find("Measured greybox and collision").GetComponentsInChildren<Renderer>())r.enabled=false;
  var lamps=Group("Clocked practical lamps",root);var added=new List<Light>();
  foreach(var spec in WardDistrictExpansion20261128.TaskLightSpecs("Karaveen")){
   var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(lamps,false);fixture.transform.position=new Vector3(spec.x,spec.y,spec.z);fixture.transform.rotation=Quaternion.Euler(0,spec.w,0);
   var t=Group("Warm task pool",fixture.transform);t.localPosition=new Vector3(0,-.02f,.40f);t.localRotation=Quaternion.Euler(65,0,0);var l=t.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.8f,.56f);l.intensity=3;l.range=10;l.spotAngle=125;l.innerSpotAngle=75;l.shadows=LightShadows.None;WardDistrictExpansion20261128.ConfigureTaskLight(l,"Karaveen",added.Count);added.Add(l);
  }
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Concat(added).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Concat(added).ToArray();var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Concat(added.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true})).ToArray();
  Save();return new{architecture=Assemblies.Length,staticTrailers=3,clockedLights=added.Count};
 }
 static Material DecalMaterial(string key){
  if(key.StartsWith("generated:"))return Load<Material>("Assets/AthenHill/Art/ResidentialWeathering20261127/Materials/Poster_"+key.Substring(10)+".mat");
  if(key.StartsWith("notice:"))return Load<Material>("Assets/AthenHill/Art/Weathering/"+key.Substring(7)+".mat");
  if(key=="wall_skirt")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalWallSkirt.mat");
  if(key=="sand_sheet")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalSheet.mat");
  return Load<Material>("Assets/AthenHill/Art/Weathering/Sand grime scuffs and runoff.mat");
 }
 public static object DressingLive(){
  var root=Need(Root).transform;if(root.Find("Lived-in Karaveen yard"))throw new Exception("Dressing already installed");
  var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));var group=Group("Lived-in Karaveen yard",root);var props=Group("Trade cargo and shared rest",group);var indoor=Group("Sheltered work items",group);var supports=new Dictionary<string,GameObject>();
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
 public static object SignsLive(){
  var root=Need(Root).transform;if(root.Find("Painted yard signs"))throw new Exception("Signs already installed");var parent=Group("Painted yard signs",root);
  foreach(var row in new[]{("arrival",new Vector3(76.3f,3.15f,4.2f),0f),("packing",new Vector3(68.5f,3.15f,-14.95f),180f),("trade",new Vector3(69,2.63f,21.95f),0f),("repair",new Vector3(86.95f,3.15f,-16),90f)}){
   string path=Art+"/Signs/"+row.Item1+".png";var importer=(TextureImporter)AssetImporter.GetAtPath(path);importer.mipmapEnabled=true;importer.sRGBTexture=true;importer.maxTextureSize=2048;importer.textureCompression=TextureImporterCompression.CompressedHQ;importer.SaveAndReimport();
   var material=new Material(Shader.Find("Universal Render Pipeline/Lit")){name="Karaveen painted "+row.Item1};material.SetTexture("_BaseMap",Load<Texture2D>(path));material.SetFloat("_Smoothness",.12f);AssetDatabase.CreateAsset(material,Art+"/Signs/"+row.Item1+".mat");
   var t=Group(row.Item1,parent);t.position=row.Item2;t.rotation=Quaternion.Euler(0,row.Item3,0);
   var board=GameObject.CreatePrimitive(PrimitiveType.Cube);board.name="Salvaged sign backing";board.transform.SetParent(t,false);board.transform.localScale=new Vector3(3.5f,.875f,.05f);board.GetComponent<Renderer>().sharedMaterial=Mat("WS_Deck");Object.DestroyImmediate(board.GetComponent<Collider>());
   var sign=GameObject.CreatePrimitive(PrimitiveType.Quad);sign.name="Original painted lettering";sign.transform.SetParent(t,false);sign.transform.localPosition=new Vector3(0,0,-.028f);sign.transform.localScale=new Vector3(3.45f,.8625f,1);sign.GetComponent<Renderer>().sharedMaterial=material;Object.DestroyImmediate(sign.GetComponent<Collider>());
  }
  Box(parent,"Arrival sign mast",76.24f,4.14f,76.36f,4.26f,0,3.7f).GetComponent<Renderer>().sharedMaterial=Mat("VH_Steel");
  Save();return new{signs=4,originalTypography=true};
 }
 public static object RefreshOwnedMeshesLive(){
  var root=Need(Root).transform;int refreshed=0,gates=0;
  foreach(var name in Assemblies){var assembly=root.Find("Finished architecture/"+name);for(int level=0;level<2;level++){
   var model=Load<GameObject>(Art+"/Models/"+name+"_LOD"+level+".glb");
   foreach(var src in model.GetComponentsInChildren<MeshFilter>(true)){
    string path=Art+"/Meshes/"+name+"/LOD"+level+"_"+src.name+".asset";var target=Load<Mesh>(path);EditorUtility.CopySerialized(src.sharedMesh,target);target.name=src.sharedMesh.name+"_StreamingMetrics";target.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(target);refreshed++;
   }
  }}
  foreach(var key in new[]{"A","B"}){var gate=Need("Ward west gate arches").transform.Cast<Transform>().Single(t=>t.name.Contains("arch "+key));
   foreach(var f in gate.GetComponentsInChildren<MeshFilter>(true).Where(f=>f.name.Contains("_Leaves_LOD")||f.name.Contains("_Iron_LOD"))){int level=int.Parse(f.name.Substring(f.name.LastIndexOf("LOD",StringComparison.Ordinal)+3,1));var src=Load<GameObject>(Art+"/Models/OpenGate"+key+"_LOD"+level+".glb").GetComponentsInChildren<MeshFilter>(true).Single(x=>x.name==f.name);f.sharedMesh=src.sharedMesh;f.GetComponent<Renderer>().sharedMaterials=src.GetComponent<Renderer>().sharedMaterials.Select(m=>Mat(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(f);PrefabUtility.RecordPrefabInstancePropertyModifications(f.GetComponent<Renderer>());gates++;}}
  if(gates!=12)throw new Exception("Gate refresh count "+gates);Save();Write("owned-mesh-refresh.json",new{refreshed,gates,reason="Rigid connected-component gate swing and non-overlapping road junction"});return new{refreshed,gates};
 }
 public static object GreenFinishLive(){
  var root=Need(Root).transform;if(root.Find("Arrival shade and edible planting"))throw new Exception("Arrival planting already installed");var parent=Group("Arrival shade and edible planting",root);
  int trees=0;
  foreach(var row in new[]{(new Vector3(86,0,13.6f),"TreeBed_Birch3","Living_shared_shade_tree",.6f),(new Vector3(76,0,-8.5f),"TreeBed_Birch4b","Living_rear_shade_tree",.55f)}){
   var bed=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/CourtyardTrees/"+row.Item2+".prefab"));bed.name="Reclaimed arrival tree bed";bed.transform.SetParent(parent,false);bed.transform.position=row.Item1;bed.transform.localScale=Vector3.one*row.Item4;
   foreach(var l in bed.GetComponentsInChildren<Light>(true)){l.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(l);}PrefabUtility.RecordPrefabInstancePropertyModifications(bed.transform);
   var tree=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Art/Oasis20261128/Trees/"+row.Item3+".prefab"));tree.name="Living arrival shade tree";tree.transform.SetParent(parent,false);tree.transform.position=row.Item1;
   foreach(var t in tree.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);PrefabUtility.RecordPrefabInstancePropertyModifications(tree.transform);trees++;
  }
  int pots=0;foreach(var pos in new[]{new Vector3(83.4f,.025f,14.2f),new Vector3(94.5f,.025f,26.5f),new Vector3(94.5f,.025f,18.5f),new Vector3(63.1f,.025f,-16.2f),new Vector3(72.6f,.025f,-23.7f),new Vector3(63,.025f,23.3f),new Vector3(92,.025f,-9.9f),new Vector3(84,.025f,-10)}){
   var go=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/StreetDressing/SD_planter_short_planted.prefab"));go.name="Reclaimed green work trough";go.transform.SetParent(parent,false);go.transform.position=pos;go.transform.localScale=Vector3.one*1.1f;
   go.transform.position+=Vector3.up*(pos.y-go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);pots++;
  }
  Save();Write("green-finish.json",new{livingShadeTrees=trees,plantedTroughs=pots,source="Existing accepted Ward/oasis tree and planting prefabs; no new generation"});return new{livingShadeTrees=trees,plantedTroughs=pots};
 }
 public static object VerifyLive(){
  var root=Need(Root);Physics.SyncTransforms();var errors=new List<string>();int samples=0;float groundError=0;
  foreach(var route in Routes)for(int i=1;i<route.Length;i++)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(route[i-1],route[i])/.2f);k<=n;k++){
   var p=Vector3.Lerp(route[i-1],route[i],k/(float)n);samples++;
   foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.42f,p+Vector3.up*1.44f,.36f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<40)errors.Add("Blocked "+p+" "+PathOf(c.transform));
   if(!Physics.Raycast(p+Vector3.up*2,Vector3.down,out var hit,4,~(1<<8),QueryTriggerInteraction.Ignore))errors.Add("No floor "+p);else groundError=Mathf.Max(groundError,Mathf.Abs(hit.point.y));
  }
  if(groundError>.065f)errors.Add("Floor discontinuity "+groundError);
  foreach(var r in root.GetComponentsInChildren<Renderer>(true))if(r.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")))errors.Add("Bad material "+PathOf(r.transform));
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources||c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))errors.Add("Stale original city chunks");
  foreach(var n in new[]{"Ward residential greybox (20261127)","Ward east repair court (20261127)","Ward cistern lane (20261128)","Ward seed court (20261128)","Ward oasis food and gardens (20261128)"})if(!GameObject.Find(n))errors.Add("Missing inherited root "+n);
  foreach(var key in new[]{"A","B"})if(Need("Ward west gate arches").GetComponentsInChildren<Collider>(true).Single(c=>c.name=="COL_WGA_Gate"+key+"_Leaves").enabled)errors.Add("Gate still sealed "+key);
  var finish=root.transform.Find("Finished architecture");if(finish){
   foreach(var name in Assemblies){var t=finish.Find(name);if(!t||!PrefabUtility.IsPartOfPrefabInstance(t.gameObject)||!t.GetComponent<LODGroup>()||t.GetComponent<LODGroup>().GetLODs().Length!=2)errors.Add("Missing editable prefab/LOD "+name);}
   foreach(var f in finish.GetComponentsInChildren<MeshFilter>(true))if(!f.sharedMesh||f.sharedMesh.subMeshCount!=f.GetComponent<Renderer>().sharedMaterials.Length||f.sharedMesh.uv.Length!=f.sharedMesh.vertexCount)errors.Add("Invalid mesh/material/UV "+f.name);
   if(root.transform.Find("Measured greybox and collision").GetComponentsInChildren<Renderer>().Any(r=>r.enabled))errors.Add("Visible greybox collision");
  }
  var dressing=root.transform.Find("Lived-in Karaveen yard");if(dressing){var layout=JObject.Parse(File.ReadAllText(Here+"layout.json"));foreach(var pair in new[]{("props","Trade cargo and shared rest"),("drifts","Uneven windblown sand"),("plants","Joint weeds and wall growth"),("decals","Posters and accumulated traces")})if(dressing.Find(pair.Item2).childCount!=layout[pair.Item1].Count())errors.Add("Placement count mismatch "+pair.Item1);}
  var report=new{passed=errors.Count==0,errors,samples,groundError,renderers=root.GetComponentsInChildren<Renderer>(true).Length};Write("verify.json",report);if(errors.Count>0)throw new Exception(string.Join("; ",errors));return report;
 }
 static Transform FindIncludingInactive(string path)=>Resources.FindObjectsOfTypeAll<Transform>().FirstOrDefault(t=>t.gameObject.scene.IsValid()&&PathOf(t)==path);
 public static object RollbackLive(){
  var rec=JObject.Parse(File.ReadAllText(Evidence+"recovery.json"));
  foreach(var j in rec["meshes"]){var t=FindIncludingInactive((string)j["path"]);if(!t)throw new Exception("Missing rollback object "+j["path"]);var mesh=AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath((string)j["guid"])).OfType<Mesh>().Single(m=>{AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string guid,out long id);return id==(long)j["localId"];});t.GetComponent<MeshFilter>().sharedMesh=mesh;t.GetComponent<Renderer>().sharedMaterials=j["materials"].Select(p=>Load<Material>((string)p)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(t.GetComponent<MeshFilter>());PrefabUtility.RecordPrefabInstancePropertyModifications(t.GetComponent<Renderer>());}
  foreach(var j in rec["colliders"]){var c=FindIncludingInactive((string)j["path"]).GetComponent<Collider>();c.enabled=(bool)j["enabled"];PrefabUtility.RecordPrefabInstancePropertyModifications(c);}
  foreach(var j in rec["objects"]){var g=FindIncludingInactive((string)j["path"]).gameObject;g.SetActive((bool)j["active"]);PrefabUtility.RecordPrefabInstancePropertyModifications(g);}
  foreach(var row in Marks){var t=Object.FindAnyObjectByType<AthenDebugBridge>().landmarks.Find(row.Item1);if(t)Object.DestroyImmediate(t.gameObject);}Object.DestroyImmediate(Need(Root));
  var b=Object.FindAnyObjectByType<LightBudget>();b.lamps=b.lamps.Where(l=>l.light).ToArray();var c1=Object.FindAnyObjectByType<CityLightCircuit>();c1.practicalLights=c1.practicalLights.Where(l=>l).ToArray();c1.nightOnlyLights=c1.nightOnlyLights.Where(l=>l).ToArray();Save();return "Scoped Karaveen rollback only; inherited oasis/Courts preserved";
 }

 public static object SurveyLive(){return Survey();}
 public static void OpenLive(){EditorSceneManager.OpenScene(Scene);ConnectLocalMcp.Connect();Debug.Log("[Karaveen] nographics MCP ready");}
 public static void RunBatch(){int rc=0;try{EditorSceneManager.OpenScene(Scene);var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");foreach(var step in (i>=0?args[i+1]:"survey").Split(',')){object result=step=="survey"?Survey():step=="install"?InstallLive():step=="finish"?FinishLive():step=="dressing"?DressingLive():step=="signs"?SignsLive():step=="verify"?VerifyLive():step=="rollback"?RollbackLive():throw new Exception(step);Debug.Log("[Karaveen] "+step+" "+JsonConvert.SerializeObject(result));}}catch(Exception e){Debug.LogException(e);rc=1;}EditorApplication.Exit(rc);}
}}
