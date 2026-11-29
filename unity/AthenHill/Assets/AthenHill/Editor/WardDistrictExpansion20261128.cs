using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering.Universal;
using Object=UnityEngine.Object;
namespace AthenHill.Editor {
// Editor-only, saved, editable world authoring. No player-time geometry generation.
public static class WardDistrictExpansion20261128 {
 const string Evidence="../evidence/districts/20261128/";
 const string Source="../../art/";
 static string Art(string zone)=>"Assets/AthenHill/Art/"+zone+"20261128";
 static string Root(string zone)=>zone=="Freight"?"Ward Freight receiving and stores (20261128)":zone=="Works"?"Ward Works repair terrace (20261128)":"Ward Growers food and water terrace (20261128)";
 static string Folder(string zone)=>"ward_"+zone.ToLowerInvariant()+"_20261128/";
 static JObject Layout(string zone)=>JObject.Parse(File.ReadAllText(Source+Folder(zone)+(zone=="Freight"?"layout.json":"layout-draft.json")));
 static GameObject Need(string path)=>GameObject.Find(path)??throw new Exception("Missing "+path);
 static T Load<T>(string path) where T:Object=>AssetDatabase.LoadAssetAtPath<T>(path)??throw new Exception("Missing asset "+path);
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static Vector3 V(JToken j)=>new Vector3((float)j[0],(float)j[1],(float)j[2]);
 static Transform Group(string name,Transform parent=null){var t=new GameObject(name).transform;t.SetParent(parent,false);return t;}
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static void Write(string name,object value){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(value,Formatting.Indented));}
 static void Record(Object o){EditorUtility.SetDirty(o);if(PrefabUtility.IsPartOfPrefabInstance(o))PrefabUtility.RecordPrefabInstancePropertyModifications(o);}
 static Material Mat(string name){
  if(name.StartsWith("GrowersPreview_"))name=name.Substring("GrowersPreview_".Length);
  string folder=name.StartsWith("HY_")?"Hydroponics":name.StartsWith("VH_")?"VanguardHall":name.StartsWith("WG_")?"WestGate":name.StartsWith("TR_")?"TrainingRange":"WardShops";
  return Load<Material>("Assets/AthenHill/Art/"+folder+"/Materials/"+name+".mat");
 }
 static GameObject Box(Transform parent,string name,float x0,float z0,float x1,float z1,float y0,float y1){
  var g=new GameObject(name);g.transform.SetParent(parent,false);g.transform.position=new Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);var c=g.AddComponent<BoxCollider>();c.size=new Vector3(x1-x0,y1-y0,z1-z0);return g;
 }
 static void MeshCollision(Transform assembly){foreach(var f in assembly.GetComponentsInChildren<MeshFilter>(true)){
  if(!f.transform.parent.name.EndsWith("LOD0")&&!f.name.Contains("LOD0"))continue;
  if(f.GetComponent<Renderer>().sharedMaterials.Any(m=>m.name=="HY_Crop"||m.name=="HY_ShadeCloth"))continue;
  var c=f.gameObject.AddComponent<MeshCollider>();c.sharedMesh=f.sharedMesh;Record(c);
 }}
 static Transform Assembly(string zone,Transform parent,string name){
  var t=Group(name,parent);var lods=new List<LOD>();int levels=name.StartsWith("Crops_")?3:2;
  for(int level=0;level<levels;level++){
   var model=Load<GameObject>(Art(zone)+"/Models/"+name+"_LOD"+level+".glb");var g=(GameObject)PrefabUtility.InstantiatePrefab(model);g.transform.SetParent(t,false);
   foreach(var f in g.GetComponentsInChildren<MeshFilter>(true)){
    var m=Object.Instantiate(f.sharedMesh);m.name=f.sharedMesh.name+"_StreamingMetrics";m.RecalculateUVDistributionMetrics();AssetDatabase.CreateAsset(m,Art(zone)+"/Meshes/"+name+"_LOD"+level+"_"+f.name+".asset");f.sharedMesh=m;Record(f);
   }
   foreach(var r in g.GetComponentsInChildren<Renderer>(true)){r.sharedMaterials=r.sharedMaterials.Select(m=>Mat(m.name)).ToArray();Record(r);}
   lods.Add(new LOD(level==0?(levels==3?.25f:.35f):level==1&&levels==3?.08f:.009f,g.GetComponentsInChildren<Renderer>(true)));
  }
  var lod=t.gameObject.AddComponent<LODGroup>();lod.SetLODs(lods.ToArray());lod.RecalculateBounds();
  if(!name.StartsWith("Crops_"))MeshCollision(t);
  PrefabUtility.SaveAsPrefabAssetAndConnect(t.gameObject,Art(zone)+"/Prefabs/"+name+".prefab",InteractionMode.AutomatedAction);return t;
 }
 static Material DecalMaterial(string key){
  if(key.StartsWith("generated:"))return Load<Material>("Assets/AthenHill/Art/ResidentialWeathering20261127/Materials/Poster_"+key.Substring(10)+".mat");
  if(key.StartsWith("notice:"))return Load<Material>("Assets/AthenHill/Art/Weathering/"+key.Substring(7)+".mat");
  if(key=="wall_skirt")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalWallSkirt.mat");
  if(key=="sand_sheet")return Load<Material>("Assets/AthenHill/Art/WallFootDrifts/Materials/WFD_DecalSheet.mat");
  return Load<Material>("Assets/AthenHill/Art/Weathering/Sand grime scuffs and runoff.mat");
 }
 static GameObject Prefab(JToken j){string id=(string)j["id"],kit=(string)j["kit"];
  return Load<GameObject>(kit=="hydro"?"Assets/AthenHill/Prefabs/Hydroponics/HY_"+id+".prefab":kit=="wardlife"?"Assets/AthenHill/Prefabs/WardLife/WL_"+id+".prefab":kit=="simready"?"Assets/AthenHill/Prefabs/WardClutter/"+id+".prefab":"Assets/AthenHill/Prefabs/StreetDressing/SD_"+id+".prefab");
 }
 static void Dress(string zone,Transform root){
  var d=Layout(zone);var p=Group("Lived-in work and rest",root);var props=Group("Reused work props",p);var supports=new Dictionary<string,GameObject>();
  GameObject Put(GameObject prefab,Transform parent,JToken j,bool plant=false){var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.name=(string)j["name"]+" · "+prefab.name;go.transform.SetParent(parent,false);go.transform.position=V(j["p"]);go.transform.localScale=Vector3.one*(float)j["scale"];go.transform.rotation=plant?Quaternion.FromToRotation(Vector3.up,V(j["normal"]))*Quaternion.Euler(0,(float)j["yaw"],0):Quaternion.Euler(0,(float)j["yaw"],0);if(plant)foreach(var t in go.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);Record(go.transform);return go;}
  foreach(var j in d["props"]){var go=Put(Prefab(j),props,j);float target=(float)j["p"][1];string support=(string)j["support"];
   // Works architecture supports use absolute authored bench heights; placed prop supports use their actual top.
   if(support!=null&&supports.ContainsKey(support))target+=supports[support].GetComponentsInChildren<Renderer>(true).Max(r=>r.bounds.max.y);
   go.transform.position+=Vector3.up*(target-go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y));Record(go.transform);supports.Add((string)j["name"],go);
  }
  var sand=Group("Uneven sand deposits",p);foreach(var j in d["drifts"])Put(Load<GameObject>("Assets/AthenHill/Prefabs/WallFootDrifts/WFD_"+(string)j["piece"]+".prefab"),sand,j);
  var plants=Group("Rooted joint growth",p);foreach(var j in d["plants"])Put(Load<GameObject>("Assets/AthenHill/Art/ResidentialWeathering20261127/Plants/"+(string)j["kind"]+".prefab"),plants,j,true);
  var papers=Group("Weather and old papers",p);foreach(var j in d["decals"]){var t=Group((string)j["name"],papers);var n=V(j["normal"]);t.position=V(j["p"]);t.rotation=Quaternion.LookRotation(n,Mathf.Abs(n.y)>.9f?Vector3.forward:Vector3.up);var decal=t.gameObject.AddComponent<DecalProjector>();decal.material=DecalMaterial((string)j["mat"]);decal.size=new Vector3((float)j["size"][0],(float)j["size"][1],Mathf.Abs(n.y)>.9f?.07f:.16f);decal.pivot=Vector3.zero;decal.fadeFactor=(float)j["fade"];decal.drawDistance=40;decal.fadeScale=.7f;decal.startAngleFade=60;decal.endAngleFade=80;int tile=j["tile"]==null?-1:(int)j["tile"];if(tile>=0){decal.uvScale=new Vector2(.49f,.49f);decal.uvBias=new Vector2(tile%2*.5f+.005f,tile<2?.505f:.005f);}}
 }
 static void Lamps(Transform root,Vector4[] specs){var p=Group("Clocked salvaged lamps",root);var added=new List<Light>();foreach(var s in specs){
  var g=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));g.transform.SetParent(p,false);g.transform.position=new Vector3(s.x,s.y,s.z);g.transform.rotation=Quaternion.Euler(0,s.w,0);Record(g.transform);var t=Group("Warm work pool",g.transform);t.localPosition=new Vector3(0,-.02f,.4f);t.localRotation=Quaternion.Euler(65,0,0);var l=t.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.8f,.56f);l.intensity=3;l.range=10;l.spotAngle=125;l.innerSpotAngle=75;l.shadows=LightShadows.None;ConfigureTaskLight(l,root.name.Contains("Freight")?"Freight":root.name.Contains("Works")?"Works":"Growers",added.Count);added.Add(l);
  }var c=Object.FindAnyObjectByType<CityLightCircuit>();c.practicalLights=c.practicalLights.Concat(added).ToArray();c.nightOnlyLights=c.nightOnlyLights.Concat(added).ToArray();var b=Object.FindAnyObjectByType<LightBudget>();b.lamps=b.lamps.Concat(added.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true})).ToArray();Record(c);Record(b);
 }
 static void CameraAt(Transform parent,string name,Vector3 pos,Vector3 look){var t=Group(name,parent);t.position=pos;t.rotation=Quaternion.LookRotation(look-pos);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 static void Cameras(string zone,Transform root){var p=Group(zone+" review cameras",root);
  if(zone=="Freight"){
   CameraAt(p,"cam_frt_arrival",new Vector3(80,1.7f,35),new Vector3(79,1.8f,59));CameraAt(p,"cam_frt_stores",new Vector3(78,1.7f,61),new Vector3(65,1.7f,63));CameraAt(p,"cam_frt_dispatch",new Vector3(80,1.7f,48),new Vector3(90,1.7f,50));CameraAt(p,"cam_frt_gantry",new Vector3(74,1.7f,41),new Vector3(65,2,48));CameraAt(p,"cam_frt_overview",new Vector3(112,30,79),new Vector3(76,0,53));
  }else if(zone=="Works"){
   CameraAt(p,"cam_wrk_road",new Vector3(95,4.7f,-41),new Vector3(128,2.5f,-43));CameraAt(p,"cam_wrk_shop",new Vector3(131.3f,2.9f,-51.5f),new Vector3(131.3f,2.7f,-59.8f));CameraAt(p,"cam_wrk_repair",new Vector3(136,2.9f,-49.5f),new Vector3(142,2.8f,-51));CameraAt(p,"cam_wrk_courts",new Vector3(116,3,-47),new Vector3(106,1.4f,-51));CameraAt(p,"cam_wrk_overview",new Vector3(154,25,-72),new Vector3(132,1.2f,-51));
  }else{
   CameraAt(p,"cam_grw_core",new Vector3(22,1.7f,40),new Vector3(22,1.6f,54));CameraAt(p,"cam_grw_street",new Vector3(20,1.7f,54),new Vector3(-25,1.7f,54));CameraAt(p,"cam_grw_beds",new Vector3(-37,1.7f,64),new Vector3(-41,1,68));CameraAt(p,"cam_grw_channels",new Vector3(-12,1.7f,64),new Vector3(-18,1,67));CameraAt(p,"cam_grw_nursery",new Vector3(-36,1.7f,54),new Vector3(-37,1.5f,49));CameraAt(p,"cam_grw_packing",new Vector3(10,1.7f,55),new Vector3(10,1.7f,61));CameraAt(p,"cam_grw_overview",new Vector3(34,32,84),new Vector3(-10,0,59));
  }
 }
 static Vector2[] RectPoly(float x0,float z0,float x1,float z1)=>new[]{new Vector2(x0,z0),new Vector2(x1,z0),new Vector2(x1,z1),new Vector2(x0,z1)};
 static Rect Bounds2(Vector2[] poly)=>Rect.MinMaxRect(poly.Min(v=>v.x),poly.Min(v=>v.y),poly.Max(v=>v.x),poly.Max(v=>v.y));
 static bool Intersects(MeshFilter f,Rect r){var b=f.GetComponent<Renderer>().bounds;return b.max.x>=r.xMin&&b.min.x<=r.xMax&&b.max.z>=r.yMin&&b.min.z<=r.yMax;}
 static JObject recovery;
 static void Remember(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((JArray)recovery["meshes"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id,["asset"]=AssetDatabase.GetAssetPath(f.sharedMesh)});}
 static void Disable(Collider c){((JArray)recovery["colliders"]).Add(new JObject{["path"]=PathOf(c.transform),["enabled"]=c.enabled});c.enabled=false;Record(c);}
 static void CutMeshes(string zone,IEnumerable<MeshFilter> filters,List<Vector2[]> polygons,string prefix){int i=0;foreach(var f in filters){var cuts=polygons.Where(p=>Intersects(f,Bounds2(p))).ToArray();if(cuts.Length==0)continue;Remember(f);Mesh mesh=null;
   foreach(var poly in cuts){var next=WardDistrictTerrain20261128.Outside(mesh??f.sharedMesh,f.transform,poly);if(mesh)Object.DestroyImmediate(mesh);mesh=next;}
   mesh.name=zone+"_"+prefix+"_"+i;AssetDatabase.CreateAsset(mesh,Art(zone)+"/Terrain/"+prefix+"_"+i+++".asset");f.sharedMesh=mesh;Record(f);
  }}
 static List<Vector2[]> TerrainCuts(string zone){
  if(zone=="Freight")return new List<Vector2[]>{RectPoly(60,36,92,68),RectPoly(77.9f,32,82.1f,36),RectPoly(58,51.9f,60,56.1f)};
  if(zone=="Growers")return new List<Vector2[]>{RectPoly(-44,49.2f,24,72),RectPoly(-41.5f,48,24,49.2f),RectPoly(20,44,24,48),RectPoly(24,52,58,56)};
  var j=JObject.Parse(File.ReadAllText(Source+Folder(zone)+"ground-footprints.json"));var list=j["roadPolygons"].Select(r=>r["polygon_xz"].Select(v=>new Vector2((float)v[0],(float)v[1])).ToArray()).ToList();list.Add(RectPoly(126,-62,144,-40));return list;
 }
 static void Connections(string zone,Transform root){
  if(zone=="Works"){
   var c=Need("Ward seed court (20261128)/Measured greybox and collision/Retaining boundary/East retaining end").GetComponent<Collider>();Disable(c);
   Box(root,"Retained Courts east wall south",110,-54,110.3f,-53.1f,-2.4f,3);Box(root,"Retained Courts east wall north",110,-48.9f,110.3f,-44.7f,-2.4f,3);
   CutMeshes(zone,Need("Ward seed court (20261128)/Finished architecture/Boundary").GetComponentsInChildren<MeshFilter>(true),new List<Vector2[]>{RectPoly(109.9f,-53.1f,110.4f,-48.9f)},"CourtsOpening");
  }else if(zone=="Growers"){
   Disable(Need("AuthoredWorld/COL_BLD_boundary_wall.001").GetComponent<Collider>());
   Box(root,"Retained north wall west",-60,44,19.6f,45,0,5);Box(root,"Retained north wall east",24.4f,44,60,45,0,5);
   // Restrict renderer operation to actual north-wall strip, never conduit/pylons/homes.
   var candidates=Need("Ward perimeter walls").GetComponentsInChildren<MeshFilter>(true).Where(f=>{var b=f.GetComponent<Renderer>().bounds;return b.min.z>43&&b.max.z<46&&b.size.x>1;}).ToArray();
   if(!candidates.Any(f=>Intersects(f,Rect.MinMaxRect(19.6f,43.8f,24.4f,45.2f))))throw new Exception("North render wall not identified");
   CutMeshes(zone,candidates,new List<Vector2[]>{RectPoly(19.6f,43,24.4f,46)},"NorthOpening");
  }
 }
 public static object InstallLive(string zone){
  if(EditorApplication.isPlaying||GameObject.Find(Root(zone)))throw new Exception("Exit Play / zone exists "+zone);
  Need("Ward Karaveen arrival yard (20261128)");foreach(var dir in new[]{"Meshes","Terrain","Prefabs"})Directory.CreateDirectory(Art(zone)+"/"+dir);AssetDatabase.Refresh();
  recovery=new JObject{["meshes"]=new JArray(),["colliders"]=new JArray()};var root=Group(Root(zone));
  CutMeshes(zone,Need("Basin expanse").GetComponentsInChildren<MeshFilter>(),TerrainCuts(zone),"Basin");Connections(zone,Group("Scoped old boundary connections",root));
  var finish=Group("Finished architecture",root);var names=Directory.GetFiles(Art(zone)+"/Models","*_LOD0.glb").Select(p=>Path.GetFileNameWithoutExtension(p).Replace("_LOD0","")).OrderBy(p=>p).ToArray();foreach(var name in names)Assembly(zone,finish,name);
  Dress(zone,root);Cameras(zone,root);
  Lamps(root,TaskLightSpecs(zone));
  Write(zone+"-recovery.json",recovery);Save();return new{zone,assemblies=names.Length,root=Root(zone)};
 }
 static IEnumerable<Vector3[]> Routes(string zone){
  if(zone=="Freight")return new[]{new[]{new Vector3(80,0,31),new Vector3(80,0,66)},new[]{new Vector3(58,0,54),new Vector3(80,0,54)},new[]{new Vector3(80,0,62),new Vector3(68,0,62)},new[]{new Vector3(80,0,48),new Vector3(86,0,48)},new[]{new Vector3(80,0,45),new Vector3(65,0,45)}};
  return Layout(zone)["routes"].Select(j=>j["points"].Select(V).ToArray());
 }
 public static object VerifyLive(string zone){
  var root=Need(Root(zone));Physics.SyncTransforms();var errors=new List<string>();int samples=0;float maximumFloorError=0;
  foreach(var route in Routes(zone))for(int i=1;i<route.Length;i++)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(route[i-1],route[i])/.2f);k<=n;k++){
   var p=Vector3.Lerp(route[i-1],route[i],k/(float)n);samples++;
   foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.45f,p+Vector3.up*1.44f,.34f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<60)errors.Add("Blocked "+p+" "+PathOf(c.transform));
   if(!Physics.Raycast(p+Vector3.up*.7f,Vector3.down,out var hit,1.4f,~(1<<8),QueryTriggerInteraction.Ignore))errors.Add("Missing floor "+p);else maximumFloorError=Mathf.Max(maximumFloorError,Mathf.Abs(hit.point.y-p.y));
  }
  if(maximumFloorError>.075f)errors.Add("Floor deviation "+maximumFloorError);
  foreach(var f in root.GetComponentsInChildren<MeshFilter>(true))if(!f.sharedMesh||f.sharedMesh.subMeshCount!=f.GetComponent<Renderer>().sharedMaterials.Length||f.sharedMesh.uv.Length!=f.sharedMesh.vertexCount)errors.Add("Bad mesh/material/UV "+PathOf(f.transform));
  foreach(var r in root.GetComponentsInChildren<Renderer>(true))if(r.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")||m.name.StartsWith("GrowersPreview_")))errors.Add("Bad/preview material "+PathOf(r.transform));
  foreach(var t in root.transform.Find("Finished architecture").Cast<Transform>())if(!PrefabUtility.IsPartOfPrefabInstance(t.gameObject)||!t.GetComponent<LODGroup>())errors.Add("Missing editable prefab/LOD "+t.name);
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources||c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))errors.Add("Stale original chunks");
  var report=new{passed=errors.Count==0,zone,samples,maximumFloorError,errors};Write(zone+"-verify.json",report);if(errors.Count>0)throw new Exception(string.Join("; ",errors));return report;
 }
 public static object SurveyWorksSouthLive(){
  Physics.SyncTransforms();var region=Rect.MinMaxRect(124,-66,148,-38);var terrain=Need("Basin expanse").GetComponentsInChildren<MeshFilter>();var samples=new List<object>();
  for(float z=region.yMin;z<=region.yMax;z+=2)for(float x=region.xMin;x<=region.xMax;x+=2){float top=float.NegativeInfinity;
   foreach(var f in terrain){if(!Intersects(f,new Rect(x,z,.001f,.001f)))continue;var vs=f.sharedMesh.vertices;var tri=f.sharedMesh.triangles;for(int i=0;i<tri.Length;i+=3){var a=f.transform.TransformPoint(vs[tri[i]]);var b=f.transform.TransformPoint(vs[tri[i+1]]);var c=f.transform.TransformPoint(vs[tri[i+2]]);float det=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z);if(Mathf.Abs(det)<1e-7)continue;float u=((b.z-c.z)*(x-c.x)+(c.x-b.x)*(z-c.z))/det;float v=((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/det;float w=1-u-v;if(u>=0&&v>=0&&w>=0)top=Mathf.Max(top,u*a.y+v*b.y+w*c.y);}}
   samples.Add(new{x,z,terrainY=float.IsNegativeInfinity(top)?(float?)null:top,physics=Physics.RaycastAll(new Vector3(x,15,z),Vector3.down,40,~(1<<8),QueryTriggerInteraction.Ignore).Select(h=>new{y=h.point.y,path=PathOf(h.transform)}).ToArray()});
  }Write("works-south-survey.json",samples);return new{samples=samples.Count};
 }
 public static object NaturalShouldersLive(){
  const string name="Ward district natural shoulders (20261128)";if(GameObject.Find(name))throw new Exception("Shoulders already installed");
  // Collision follows the CURRENT visible terrain after all district cuts. Scoped to
  // the new eastern/northern district shoulders; no global Basin physics replacement.
  var root=Group(name);var regions=new[]{Rect.MinMaxRect(58,-96,174,108),Rect.MinMaxRect(-60,44,58,108)};int count=0,triangles=0;
  Directory.CreateDirectory(Art("Works")+"/Shoulders");AssetDatabase.Refresh();
  foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>())foreach(var rect in regions){if(!Intersects(f,rect))continue;
   var mesh=WardDistrictTerrain20261128.InsideRect(f.sharedMesh,f.transform,rect);if(mesh.vertexCount==0){Object.DestroyImmediate(mesh);continue;}
   mesh.name="Current natural shoulder "+count;AssetDatabase.CreateAsset(mesh,Art("Works")+"/Shoulders/Terrain_"+count+".asset");var g=Group(f.name+" shoulder "+count,root);g.position=f.transform.position;g.rotation=f.transform.rotation;g.localScale=f.transform.lossyScale;var c=g.gameObject.AddComponent<MeshCollider>();c.sharedMesh=mesh;triangles+=mesh.triangles.Length/3;count++;
  }
  Save();var report=new{colliders=count,triangles,bounds=new[]{new[]{58,-96,174,108},new[]{-60,44,58,108}},source="Current visible Basin derivatives after all cuts; original Basin remains untouched",limit="Local district shoulder coverage only, not an entire-world exploration certificate"};Write("natural-shoulders.json",report);return report;
 }
 public static object VerifyWidthsLive(string zone){
  Physics.SyncTransforms();var errors=new List<string>();int samples=0;float maxLateralDeviation=0;var defs=zone=="Freight"?Routes(zone).Select(p=>new{points=p,width=3.2f}).ToArray():Layout(zone)["routes"].Select(j=>new{points=j["points"].Select(V).ToArray(),width=(float)(j["width"]??j["clear_width_m"])}).ToArray();
  foreach(var route in defs)for(int i=1;i<route.points.Length;i++){
   var a=route.points[i-1];var b=route.points[i];var direction=new Vector3(b.x-a.x,0,b.z-a.z).normalized;var side=Vector3.Cross(Vector3.up,direction);float width=Mathf.Max(0,route.width*.5f-.48f);
   for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(a,b)/.4f);k<=n;k++)foreach(float offset in new[]{-width,0,width}){
    var expected=Vector3.Lerp(a,b,k/(float)n)+side*offset;samples++;
    if(!Physics.Raycast(expected+Vector3.up*.65f,Vector3.down,out var hit,1.3f,~(1<<8),QueryTriggerInteraction.Ignore)){if(errors.Count<50)errors.Add("No corridor floor "+expected);continue;}
    maxLateralDeviation=Mathf.Max(maxLateralDeviation,Mathf.Abs(hit.point.y-expected.y));
    foreach(var c in Physics.OverlapCapsule(hit.point+Vector3.up*.45f,hit.point+Vector3.up*1.44f,.32f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<50)errors.Add("Corridor body blocked "+hit.point+" "+PathOf(c.transform));
   }
  }
  if(maxLateralDeviation>.4f)errors.Add("Lateral floor deviation "+maxLateralDeviation);var result=new{zone,passed=errors.Count==0,samples,maxLateralDeviation,errors};Write(zone+"-width-clearance.json",result);return result;
 }
 public static object VerifyInheritedLive(){
  var files=new[]{"../evidence/oasis/20261128/verify.json","../evidence/oasis/20261128/existing-verification.json"};var previous=files.Where(File.Exists).ToDictionary(p=>p,p=>File.ReadAllBytes(p));
  try {var oasis=WardOasis20261128.VerifyLive();var inherited=WardOasis20261128.VerifyExisting();Write("inherited-scene-verification.json",new{oasis,inherited});if(JObject.FromObject(inherited)["errors"].Any())throw new Exception("Inherited verification failed; see inherited-scene-verification.json");return new{oasis,inherited};}
  finally {foreach(var row in previous)File.WriteAllBytes(row.Key,row.Value);}
 }
 public static object RefreshJunctionsLive(){
  int refreshed=0;foreach(var name in new[]{"WorksRoads","WorksYard"})for(int level=0;level<2;level++){
   var model=Load<GameObject>(Art("Works")+"/Models/"+name+"_LOD"+level+".glb");
   foreach(var src in model.GetComponentsInChildren<MeshFilter>(true)){
    var target=Load<Mesh>(Art("Works")+"/Meshes/"+name+"_LOD"+level+"_"+src.name+".asset");EditorUtility.CopySerialized(src.sharedMesh,target);target.name=src.sharedMesh.name+"_StreamingMetrics";target.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(target);refreshed++;
   }
  }
  foreach(var c in Need(Root("Works")).GetComponentsInChildren<MeshCollider>(true)){var mesh=c.sharedMesh;c.sharedMesh=null;c.sharedMesh=mesh;Record(c);}
  var desk=Need(Root("Freight")+"/Lived-in work and rest/Reused work props/stores front tally · WL_TallyDesk").transform;var p=desk.position;p.z=65.6f;desk.position=p;Record(desk);
  Save();Write("junction-correction.json",new{refreshed,changes=new[]{"Court rail clear of X110.8", "Open road junction rail gaps", "Level east landing before descending", "Stores tally desk moved clear of entrance"}});return new{refreshed};
 }
 static float? TerrainY(float x,float z){float top=float.NegativeInfinity;foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>()){
  if(!Intersects(f,new Rect(x,z,.001f,.001f)))continue;var vs=f.sharedMesh.vertices;var ts=f.sharedMesh.triangles;
  for(int i=0;i<ts.Length;i+=3){var a=f.transform.TransformPoint(vs[ts[i]]);var b=f.transform.TransformPoint(vs[ts[i+1]]);var c=f.transform.TransformPoint(vs[ts[i+2]]);float det=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z);if(Mathf.Abs(det)<1e-7f)continue;float u=((b.z-c.z)*(x-c.x)+(c.x-b.x)*(z-c.z))/det;float v=((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/det;float w=1-u-v;if(u>=-1e-5f&&v>=-1e-5f&&w>=-1e-5f)top=Mathf.Max(top,u*a.y+v*b.y+w*c.y);}
 }return float.IsNegativeInfinity(top)?(float?)null:top;}
 public static object ShoulderExitsLive(){
  var root=Need("Ward district natural shoulders (20261128)").transform;if(root.Find("Graded returns to terrace"))throw new Exception("Shoulder exits exist");var parent=Group("Graded returns to terrace",root);var rows=new List<object>();
  foreach(var row in new[]{("Freight north",new Vector3(80,.012f,67.8f),new Vector3(80,0,78)),("Growers west",new Vector3(-43.8f,.012f,54),new Vector3(-54,0,54)),("Works east",new Vector3(143.8f,1.216f,-42.5f),new Vector3(153.8f,0,-42.5f))}){
   var start=row.Item2;var end=row.Item3;float target=TerrainY(end.x,end.z)??throw new Exception("No shoulder terrain "+row.Item1);end.y=target+.04f;int steps=Mathf.CeilToInt(Vector3.Distance(start,end)/.5f);var side=Vector3.Cross(Vector3.up,new Vector3(end.x-start.x,0,end.z-start.z).normalized);var vertices=new List<Vector3>();var uv=new List<Vector2>();var triangles=new List<int>();
   for(int k=0;k<=steps;k++)for(int lane=-1;lane<=1;lane++){var p=Vector3.Lerp(start,end,k/(float)steps)+side*(lane*1.6f);var ground=TerrainY(p.x,p.z);p.y=Mathf.Max(p.y,ground.HasValue?ground.Value+.04f:p.y);vertices.Add(p);uv.Add(new Vector2(p.x,p.z));}
   for(int k=0;k<steps;k++)for(int c=0;c<2;c++){int a=k*3+c,b=(k+1)*3+c;triangles.AddRange(new[]{a,b,b+1,a,b+1,a+1});}
   var mesh=new Mesh{name=row.Item1+" graded sand return"};mesh.SetVertices(vertices);mesh.SetUVs(0,uv);mesh.SetTriangles(triangles,0);mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();string safe=row.Item1.Replace(' ','_');AssetDatabase.CreateAsset(mesh,Art("Works")+"/Shoulders/Return_"+safe+".asset");var go=Group(row.Item1,parent).gameObject;go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=Mat("VH_Sand");go.AddComponent<MeshCollider>().sharedMesh=mesh;PrefabUtility.SaveAsPrefabAssetAndConnect(go,Art("Works")+"/Prefabs/Return_"+safe+".prefab",InteractionMode.AutomatedAction);
   rows.Add(new{name=row.Item1,start=new[]{start.x,start.y,start.z},end=new[]{end.x,end.y,end.z},width=3.2f,steps,vertices=mesh.vertexCount});
  }
  Save();Write("shoulder-returns.json",rows);return rows;
 }
 public static object ShoulderSupportsLive(){
  var parent=Need("Ward district natural shoulders (20261128)/Graded returns to terrace").transform;int count=0;
  foreach(Transform t in parent){if(t.Find("Weathered earth support"))throw new Exception("Shoulder supports exist");var top=t.GetComponent<MeshFilter>().sharedMesh.vertices;var vs=new List<Vector3>();var uvs=new List<Vector2>();var tris=new List<int>();
   for(int k=0;k<top.Length/3-1;k++)foreach(int lane in new[]{0,2}){var a=top[k*3+lane];var b=top[(k+1)*3+lane];var loA=new Vector3(a.x,Mathf.Min(a.y-.15f,(TerrainY(a.x,a.z)??a.y)-.2f),a.z);var loB=new Vector3(b.x,Mathf.Min(b.y-.15f,(TerrainY(b.x,b.z)??b.y)-.2f),b.z);int n=vs.Count;vs.AddRange(new[]{a,loA,loB,b});uvs.AddRange(new[]{new Vector2(k*.5f,a.y),new Vector2(k*.5f,loA.y),new Vector2((k+1)*.5f,loB.y),new Vector2((k+1)*.5f,b.y)});tris.AddRange(lane==0?new[]{n,n+1,n+2,n,n+2,n+3}:new[]{n,n+2,n+1,n,n+3,n+2});}
   var mesh=new Mesh{name=t.name+" weathered support"};mesh.SetVertices(vs);mesh.SetUVs(0,uvs);mesh.SetTriangles(tris,0);mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();AssetDatabase.CreateAsset(mesh,Art("Works")+"/Shoulders/Support_"+t.name.Replace(' ','_')+".asset");var go=Group("Weathered earth support",t).gameObject;go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=Mat("VH_Sand");go.AddComponent<MeshCollider>().sharedMesh=mesh;PrefabUtility.SaveAsPrefabAssetAndConnect(t.gameObject,Art("Works")+"/Prefabs/Return_"+t.name.Replace(' ','_')+".prefab",InteractionMode.AutomatedAction);count++;
  }Save();return new{supportedReturns=count};
 }
 public static Vector4[] TaskLightSpecs(string zone){
  if(zone=="Karaveen")return new[]{new Vector4(68.5f,3f,-24.88f,0),new Vector4(74.88f,2.7f,-15.15f,225),new Vector4(62.12f,2.7f,22.15f,45),new Vector4(75.88f,2.7f,22.15f,315),new Vector4(95.88f,3f,-16f,-90),new Vector4(87.12f,2.7f,-9.15f,135),new Vector4(85.5f,2.75f,22.5f,90)};
  if(zone=="Freight")return new[]{new Vector4(72.88f,3.1f,58.15f,315),new Vector4(62.12f,3.1f,62f,90),new Vector4(84.12f,2.9f,41.15f,45),new Vector4(84.12f,2.9f,56.85f,135),new Vector4(65,2.8f,46.9f,180)};
  if(zone=="Works")return new[]{new Vector4(129.1f,4,-54.98f,180),new Vector4(133.4f,4,-54.98f,180),new Vector4(138.1f,3.8f,-45.05f,90),new Vector4(138.1f,3.8f,-55.95f,90)};
  if(zone=="Growers")return new[]{new Vector4(5.95f,2.7f,58.02f,0),new Vector4(14.05f,2.7f,58.02f,0),new Vector4(-33.05f,2.6f,51.4f,-90),new Vector4(-22.05f,2.6f,51.4f,-90)};
  throw new Exception("Unknown task lamp zone "+zone);
 }
 public static object RefreshRoomMeshesLive(string zone,string[] names){
  string art=Art(zone);int count=0;foreach(string name in names){
   string prefabPath=art+"/Prefabs/"+name+".prefab";var contents=PrefabUtility.LoadPrefabContents(prefabPath);
   try {for(int level=0;level<(name.StartsWith("Crops_")?3:2);level++){
    var model=Load<GameObject>(art+"/Models/"+name+"_LOD"+level+".glb");
    foreach(var src in model.GetComponentsInChildren<MeshFilter>(true)){
     string path=zone=="Karaveen"?art+"/Meshes/"+name+"/LOD"+level+"_"+src.name+".asset":art+"/Meshes/"+name+"_LOD"+level+"_"+src.name+".asset";
     var target=Load<Mesh>(path);EditorUtility.CopySerialized(src.sharedMesh,target);target.name=src.sharedMesh.name+"_StreamingMetrics";target.RecalculateUVDistributionMetrics();EditorUtility.SetDirty(target);
     var f=contents.GetComponentsInChildren<MeshFilter>(true).Single(x=>x.name==src.name);f.sharedMesh=target;f.GetComponent<Renderer>().sharedMaterials=src.GetComponent<Renderer>().sharedMaterials.Select(m=>Mat(m.name)).ToArray();Record(f);Record(f.GetComponent<Renderer>());
     var col=f.GetComponent<MeshCollider>();if(col){col.sharedMesh=null;col.sharedMesh=target;Record(col);}count++;
    }
   }PrefabUtility.SaveAsPrefabAsset(contents,prefabPath);}
   finally {PrefabUtility.UnloadPrefabContents(contents);}
  }
  string rootName=zone=="Karaveen"?"Ward Karaveen arrival yard (20261128)":Root(zone);
  foreach(var c in Need(rootName).GetComponentsInChildren<MeshCollider>(true)){var mesh=c.sharedMesh;c.sharedMesh=null;c.sharedMesh=mesh;Record(c);}
  Save();Write(zone+"-room-core-refresh.json",new{zone,models=names,meshes=count,reason="Opaque backing cores and inward masonry facings; derivative GUIDs and prefab identities retained"});return new{zone,meshes=count};
 }
 public static object FixExistingTaskLightsLive(){
  var recovery=new JArray();int fixtures=0,groundParts=0;
  foreach(string zone in new[]{"Karaveen","Freight","Works","Growers"}){
   string rootName=zone=="Karaveen"?"Ward Karaveen arrival yard (20261128)":Root(zone);var root=Need(rootName).transform;
   var parent=root.Find(zone=="Karaveen"?"Clocked practical lamps":"Clocked salvaged lamps");var specs=TaskLightSpecs(zone);if(parent.childCount!=specs.Length)throw new Exception("Unexpected owned lamp count "+zone);
   for(int i=0;i<specs.Length;i++){var t=parent.GetChild(i);var p=t.position;var q=t.rotation;recovery.Add(new JObject{["path"]=PathOf(t),["position"]=new JArray(p.x,p.y,p.z),["rotation"]=new JArray(q.x,q.y,q.z,q.w)});var row=specs[i];t.position=new Vector3(row.x,row.y,row.z);t.rotation=Quaternion.Euler(0,row.w,0);Record(t);fixtures++;}
   var names=zone=="Karaveen"?new[]{"ArrivalApron"}:zone=="Freight"?new[]{"FreightApron"}:zone=="Works"?new[]{"WorksRoads","WorksYard"}:new[]{"GrowersGround","NorthSharedApron"};
   foreach(string name in names){string path=Art(zone)+"/Prefabs/"+name+".prefab";var contents=PrefabUtility.LoadPrefabContents(path);
    try {foreach(var r in contents.GetComponentsInChildren<Renderer>(true)){
      bool flat=zone=="Karaveen"||zone=="Freight"||zone=="Works"&&r.name.Contains("Surface")||zone=="Growers"&&r.name.Contains("Repairs");if(!flat)continue;
      r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;r.receiveShadows=true;Record(r);groundParts++;
     }PrefabUtility.SaveAsPrefabAsset(contents,path);}
    finally {PrefabUtility.UnloadPrefabContents(contents);}
   }
  }
  Write("r2-light-transform-recovery.json",recovery);Save();var result=new{fixtures,groundParts,lightCountChanged=false,scope="Owned fixtures now attach to structural posts/jambs and aim inward; low relief ground stops casting tiny self-shadows while retaining received shadows"};Write("r2-light-and-ground-finish.json",result);return result;
 }
 public static object OpenNorthSharedApronLive(){
  string zone="Growers";var root=Need(Root(zone)).transform;if(root.Find("Finished architecture/NorthSharedApron"))throw new Exception("Shared apron exists");
  recovery=new JObject{["meshes"]=new JArray(),["colliders"]=new JArray(),["objects"]=new JArray()};
  var walls=Need("Ward perimeter walls");var region=Rect.MinMaxRect(-41.5f,43,24.4f,46);
  var filters=walls.GetComponentsInChildren<MeshFilter>(true).Where(f=>{var b=f.GetComponent<Renderer>().bounds;return b.min.z>42.9f&&b.max.z<46.1f;}).ToArray();
  CutMeshes(zone,filters,new List<Vector2[]>{RectPoly(region.xMin,region.yMin,region.xMax,region.yMax)},"NorthSharedR2");
  foreach(var d in walls.GetComponentsInChildren<DecalProjector>(true)){var p=d.transform.position;if(p.x<region.xMin||p.x>region.xMax||p.z<region.yMin||p.z>region.yMax)continue;((JArray)recovery["objects"]).Add(new JObject{["path"]=PathOf(d.transform),["active"]=d.gameObject.activeSelf});d.gameObject.SetActive(false);Record(d.gameObject);}
  var west=Need(Root(zone)+"/Scoped old boundary connections/Retained north wall west");var box=west.GetComponent<BoxCollider>();var old=west.transform.position;var size=box.size;
  recovery["ownedWestColliderBefore"]=new JObject{["position"]=new JArray(old.x,old.y,old.z),["size"]=new JArray(size.x,size.y,size.z)};west.transform.position=new Vector3(-50.75f,2.5f,44.5f);box.size=new Vector3(18.5f,5,1);Record(west.transform);Record(box);
  Assembly(zone,root.Find("Finished architecture"),"NorthSharedApron");Write("north-shared-r2-recovery.json",recovery);Save();return new{renderMeshes=((JArray)recovery["meshes"]).Count,retiredWallDecals=((JArray)recovery["objects"]).Count,floor=new[]{-41.5f,44.7f,20,48},protectedCollapseMaxX=-42.3f};
 }
 public static object DifferentiateWorkFurnitureLive(){
  var rec=new JArray();int swaps=0;
  foreach(var zone in new[]{"Karaveen","Freight"}){
   string rootName=zone=="Karaveen"?"Ward Karaveen arrival yard (20261128)":Root(zone);var root=Need(rootName).transform;
   if(root.Find("Retired r1 worktables"))throw new Exception("Worktables already changed");var retired=Group("Retired r1 worktables",root);
   string sourceFolder=zone=="Karaveen"?"ward_area5_karaveen_20261128/":Folder(zone);var layout=JObject.Parse(File.ReadAllText(Source+sourceFolder+"layout.json"));
   string[] names=zone=="Karaveen"?new[]{"packing worktable","repair bench"}:new[]{"dispatch table","open sorting table"};var created=new Dictionary<string,GameObject>();
   foreach(string name in names){var j=layout["props"].Single(v=>(string)v["name"]==name);var old=root.GetComponentsInChildren<Transform>(true).Single(t=>t.name.StartsWith(name+" · "));var parent=old.parent;
    rec.Add(new JObject{["name"]=name,["zone"]=zone,["oldParent"]=PathOf(parent),["oldName"]=old.name,["oldActive"]=old.gameObject.activeSelf});old.SetParent(retired,true);old.gameObject.SetActive(false);Record(old);Record(old.gameObject);
    var go=(GameObject)PrefabUtility.InstantiatePrefab(Prefab(j));go.name=name+" · "+go.name;go.transform.SetParent(parent,false);go.transform.position=V(j["p"]);go.transform.rotation=Quaternion.Euler(0,(float)j["yaw"],0);go.transform.localScale=Vector3.one*(float)j["scale"];go.transform.position+=Vector3.up*((float)j["p"][1]-go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y));Record(go.transform);created.Add(name,go);swaps++;
   }
   foreach(var j in layout["props"].Where(j=>j["support"]!=null&&created.ContainsKey((string)j["support"]))){string name=(string)j["name"];var go=root.GetComponentsInChildren<Transform>(true).Single(t=>t.name.StartsWith(name+" · "));float top=created[(string)j["support"]].GetComponentsInChildren<Renderer>(true).Max(r=>r.bounds.max.y);float bottom=go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y);go.position+=Vector3.up*(top+(float)j["p"][1]-bottom);Record(go);}
  }
  Write("r2-worktable-recovery.json",rec);Save();return new{swaps,scope="Existing licensed rigid workbench trolleys for packing and repairs; picnic seating retained in social/rest spaces"};
 }
 public static object ProductiveShadeFinishLive(){
  int trees=0,troughs=0;
  foreach(string zone in new[]{"Freight","Growers"}){var root=Need(Root(zone)).transform;if(root.Find("Reclaimed shade and shared apron planting"))throw new Exception("Shade finish exists");var parent=Group("Reclaimed shade and shared apron planting",root);
   var positions=zone=="Freight"?new[]{new Vector3(87,0,64)}:new[]{new Vector3(0,0,69),new Vector3(18,0,50)};
   foreach(var p in positions){var bed=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/CourtyardTrees/TreeBed_Birch3.prefab"));bed.name="Reused shade tree bed";bed.transform.SetParent(parent,false);bed.transform.position=p;bed.transform.localScale=Vector3.one*.55f;foreach(var l in bed.GetComponentsInChildren<Light>(true)){l.enabled=false;Record(l);}Record(bed.transform);
    var tree=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Art/Oasis20261128/Trees/Living_shared_shade_tree.prefab"));tree.name="Living work-yard shade";tree.transform.SetParent(parent,false);tree.transform.position=p;foreach(var t in tree.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);Record(tree.transform);trees++;}
   if(zone=="Growers")foreach(float x in new[]{-28f,-10f,8.5f,17.8f}){var go=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/StreetDressing/SD_planter_short_planted.prefab"));go.name="Shared apron productive trough";go.transform.SetParent(parent,false);go.transform.position=new Vector3(x,.02f,45.3f);go.transform.position+=Vector3.up*(.02f-go.GetComponentsInChildren<Renderer>(true).Min(r=>r.bounds.min.y));Record(go.transform);troughs++;}
  }
  Save();Write("r2-shade-finish.json",new{trees,troughs,source="Existing accepted oasis living trees/beds and planted work troughs; zero new generation"});return new{trees,troughs};
 }
 public static object ProbeCoreApproachesLive(){
  Physics.SyncTransforms();var rows=new List<object>();
  var routes=new[]{new[]{new Vector3(13,0,20.5f),new Vector3(22,0,20.5f)},new[]{new Vector3(13,0,20.5f),new Vector3(13,0,26),new Vector3(22,0,26),new Vector3(22,0,40)},new[]{new Vector3(43,0,0),new Vector3(27.4f,0,0),new Vector3(27.4f,0,40),new Vector3(22,0,40)}};
  for(int ri=0;ri<routes.Length;ri++){var errors=new List<string>();int samples=0;float maxFloorDeviation=0;var route=routes[ri];for(int i=1;i<route.Length;i++)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(route[i-1],route[i])/.2f);k<=n;k++){
   var p=Vector3.Lerp(route[i-1],route[i],k/(float)n);samples++;
   foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.45f,p+Vector3.up*1.44f,.36f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<30)errors.Add("Blocked "+p+" "+PathOf(c.transform));
   if(!Physics.Raycast(p+Vector3.up*2,Vector3.down,out var hit,4,~(1<<8),QueryTriggerInteraction.Ignore))errors.Add("Missing floor "+p);else maxFloorDeviation=Mathf.Max(maxFloorDeviation,Mathf.Abs(hit.point.y));
  }rows.Add(new{candidate=ri,samples,maxFloorDeviation,errors,passed=errors.Count==0&&maxFloorDeviation<.10f});}
  Write("core-approach-physics.json",rows);return rows;
 }
 public static object VerifySharedApronLive(){
  var route=new[]{new Vector3(22,0,47.4f),new Vector3(-31.5f,0,47.4f),new Vector3(-31.5f,0,54),new Vector3(22,0,54)};var errors=new List<string>();int samples=0;Physics.SyncTransforms();
  for(int i=1;i<route.Length;i++)for(int k=0,n=Mathf.CeilToInt(Vector3.Distance(route[i-1],route[i])/.2f);k<=n;k++){
   var p=Vector3.Lerp(route[i-1],route[i],k/(float)n);samples++;
   foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.45f,p+Vector3.up*1.44f,.36f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<40)errors.Add("Shared apron blocked "+p+" "+PathOf(c.transform));
   if(!Physics.Raycast(p+Vector3.up*2,Vector3.down,out var hit,4,~(1<<8),QueryTriggerInteraction.Ignore)||Mathf.Abs(hit.point.y)>.065f)errors.Add("Shared apron ground "+p);
  }
  var report=new{passed=errors.Count==0,samples,errors};Write("shared-apron-verify.json",report);return report;
 }

 public static Vector3[] TaskLightTargets(string zone){
  if(zone=="Karaveen")return new[]{new Vector3(68.6f,1,-20.8f),new Vector3(70,1,-20),new Vector3(68,1,25),new Vector3(71.2f,1,25),new Vector3(93.3f,1.1f,-16.7f),new Vector3(92,1,-16),new Vector3(90.6f,.9f,22.8f)};
  if(zone=="Freight")return new[]{new Vector3(68,1,62),new Vector3(68,1,62),new Vector3(87.8f,1,46),new Vector3(87.8f,1,52.7f),new Vector3(65.4f,1,38.8f)};
  if(zone=="Works")return new[]{new Vector3(130,2.2f,-60),new Vector3(133,2.2f,-60),new Vector3(140.5f,2.2f,-50),new Vector3(141,2.2f,-54.3f)};
  if(zone=="Growers")return new[]{new Vector3(7,1,61.7f),new Vector3(13,1,61.7f),new Vector3(-37,1,49.45f),new Vector3(-26,1,49.45f)};
  throw new Exception("Unknown task lamp zone "+zone);
 }
 public static void ConfigureTaskLight(Light light,string zone,int index){
  var target=TaskLightTargets(zone)[index];light.transform.rotation=Quaternion.LookRotation(target-light.transform.position,Vector3.up);
  light.intensity=zone=="Karaveen"&&(index==0||index==4||index==6)||zone=="Freight"&&(index==1||index==4)?6:4;
  Record(light.transform);Record(light);
 }
 public static object AimTaskSurfacesLive(string revision="r3"){
  var rows=new JArray();var recovery=new JArray();int count=0;
  foreach(string zone in new[]{"Karaveen","Freight","Works","Growers"}){
   var root=Need(zone=="Karaveen"?"Ward Karaveen arrival yard (20261128)":Root(zone)).transform;
   var parent=root.Find(zone=="Karaveen"?"Clocked practical lamps":"Clocked salvaged lamps");var specs=TaskLightSpecs(zone);var targets=TaskLightTargets(zone);
   if(parent.childCount!=specs.Length||targets.Length!=specs.Length)throw new Exception("Task lamp count "+zone);
   for(int i=0;i<specs.Length;i++){
    var fixture=parent.GetChild(i);var light=fixture.GetComponentsInChildren<Light>(true).Single();var p=fixture.position;var q=fixture.rotation;var lq=light.transform.localRotation;
    recovery.Add(new JObject{["path"]=PathOf(fixture),["position"]=new JArray(p.x,p.y,p.z),["rotation"]=new JArray(q.x,q.y,q.z,q.w),["lightLocalRotation"]=new JArray(lq.x,lq.y,lq.z,lq.w),["intensity"]=light.intensity});
    var spec=specs[i];fixture.position=new Vector3(spec.x,spec.y,spec.z);fixture.rotation=Quaternion.Euler(0,spec.w,0);Record(fixture);ConfigureTaskLight(light,zone,i);
    var lp=light.transform.position;var target=targets[i];float distance=Vector3.Distance(lp,target);if(distance>=light.range)throw new Exception("Task outside range "+zone+" "+i);
    rows.Add(new JObject{["zone"]=zone,["index"]=i,["position"]=new JArray(lp.x,lp.y,lp.z),["target"]=new JArray(target.x,target.y,target.z),["distance"]=distance,["axisErrorDegrees"]=Vector3.Angle(light.transform.forward,target-lp),["intensity"]=light.intensity});count++;
   }
  }
  var k=Need("Ward Karaveen arrival yard (20261128)").transform;
  var oldStrap=k.Find("Rest lamp salvaged beam strap");var strap=oldStrap?oldStrap.gameObject:GameObject.CreatePrimitive(PrimitiveType.Cube);strap.name="Rest lamp salvaged beam strap";strap.transform.SetParent(k,false);strap.transform.position=new Vector3(85.5f,3f,22.5f);strap.transform.localScale=new Vector3(.09f,.55f,.16f);strap.GetComponent<Renderer>().sharedMaterial=Mat("VH_Steel");if(strap.GetComponent<Collider>())Object.DestroyImmediate(strap.GetComponent<Collider>());Record(strap.transform);
  Write(revision+"-task-light-recovery.json",recovery);Write(revision+"-task-light-targets.json",rows);Save();return new{count,axisTargets=rows,lightCountChanged=false,runtimeChanged=false};
 }

}
}
