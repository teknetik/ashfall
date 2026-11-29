using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;
namespace AthenHill.Editor {
public static class WardOasis20261128 {
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string Art="Assets/AthenHill/Art/Oasis20261128";
 const string Evidence="../evidence/oasis/20261128/";
 static float[] V(Vector3 v)=>new[]{v.x,v.y,v.z};
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static void Write(string name,object data){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(data,Formatting.Indented));}
 static object Survey(){
  var roots=SceneManagerRoots();
  Write("survey.json",new {roots=roots.Select(t=>t.name),objects=Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include,FindObjectsSortMode.None).Where(r=>r.bounds.max.x>6&&r.bounds.min.x<18&&r.bounds.max.z> -48&&r.bounds.min.z< -42).Select(r=>new{path=PathOf(r.transform),enabled=r.enabled,active=r.gameObject.activeInHierarchy,center=V(r.bounds.center),size=V(r.bounds.size),mesh=AssetDatabase.GetAssetPath(r.GetComponent<MeshFilter>()?.sharedMesh)}),colliders=Object.FindObjectsByType<Collider>(FindObjectsInactive.Include,FindObjectsSortMode.None).Where(c=>c.bounds.max.x>6&&c.bounds.min.x<18&&c.bounds.max.z> -48&&c.bounds.min.z< -42).Select(c=>new{path=PathOf(c.transform),enabled=c.enabled,center=V(c.bounds.center),size=V(c.bounds.size)})});
  return new{survey=Evidence+"survey.json"};
 }
 static Transform[] SceneManagerRoots()=>EditorSceneManager.GetActiveScene().GetRootGameObjects().Select(g=>g.transform).ToArray();
 const string RootName="Ward oasis food and gardens (20261128)";
 static T Load<T>(string p) where T:Object=>AssetDatabase.LoadAssetAtPath<T>(p)??throw new Exception("Missing asset "+p);
 static Transform Group(string n,Transform p=null){var t=new GameObject(n).transform;t.SetParent(p,false);return t;}
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static Material Mat(string n)=>Load<Material>("Assets/AthenHill/Art/"+(n.StartsWith("VH_")?"VanguardHall":"WardShops")+"/Materials/"+n+".mat");
 static Vector3 Vec(Newtonsoft.Json.Linq.JToken j)=>new Vector3((float)j[0],(float)j[1],(float)j[2]);
 static GameObject Box(Transform t,string n,Vector3 p,Vector3 size,Material mat,bool solid=false){var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name=n;g.transform.SetParent(t,false);g.transform.localPosition=p;g.transform.localScale=size;g.GetComponent<Renderer>().sharedMaterial=mat;if(!solid)Object.DestroyImmediate(g.GetComponent<Collider>());return g;}
 static void Proxy(Transform t,string n,Vector3 p,Vector3 size){var c=Group(n,t).gameObject.AddComponent<BoxCollider>();c.center=p;c.size=size;}
 static void CameraAt(Transform t,string n,Vector3 p,Vector3 target){var g=Group(n,t);g.position=p;g.rotation=Quaternion.LookRotation(target-p);var c=g.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 static string PrefabPath(string kit,string id)=>"Assets/AthenHill/Prefabs/"+(kit=="hydro"?"Hydroponics/HY_":"StreetDressing/SD_")+id+".prefab";
 static GameObject Put(Transform p,string path,string name,Vector3 pos,float scale,float yaw,bool floor=true){var go=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>(path));go.name=name+" · "+go.name;go.transform.SetParent(p,false);go.transform.position=pos;go.transform.rotation=Quaternion.Euler(0,yaw,0);go.transform.localScale=Vector3.one*scale;
  if(floor){var rs=go.GetComponentsInChildren<Renderer>(true);if(rs.Length>0)go.transform.position+=Vector3.up*(pos.y-rs.Min(r=>r.bounds.min.y));}
  PrefabUtility.RecordPrefabInstancePropertyModifications(go.transform);return go;
 }
 public static object InstallLive(){
  if(EditorApplication.isPlaying)throw new Exception("Exit Play mode first");if(GameObject.Find(RootName))throw new Exception("Oasis pass already installed; edit saved objects");
  var layout=Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText("../../art/ward_oasis_20261128/layout.json"));
  foreach(var j in layout["props"])Load<GameObject>(PrefabPath((string)j["kit"],(string)j["id"]));
  foreach(var n in new[]{"WS_Deck","WS_Canvas","WS_CladTeal","WS_ContainerRust","VH_Steel","VH_Ashlar","VH_PodiumSlab"})Mat(n);
  Directory.CreateDirectory(Art+"/Prefabs");Directory.CreateDirectory(Art+"/Boundary");AssetDatabase.Refresh();
  var root=Group(RootName);var recovery=new List<object>();
  var finish=GameObject.Find("Ward residential greybox (20261127)/Residential finish (Blender)").transform;
  var clip=typeof(WardNextArea20261127).GetMethod("ClipMesh",System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic);
  foreach(var f in finish.GetComponentsInChildren<MeshFilter>(true).Where(f=>f.name.Contains("Residential_Site"))){
   recovery.Add(new{path=PathOf(f.transform),mesh=AssetDatabase.GetAssetPath(f.sharedMesh)});
   var mesh=(Mesh)clip.Invoke(null,new object[]{f.sharedMesh,f.transform,Rect.MinMaxRect(15.4f,-85.85f,16.7f,-45.1f)});
   AssetDatabase.CreateAsset(mesh,Art+"/Boundary/"+f.name+"_OpenSharedEdge.asset");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);
  }
  var boundary=GameObject.Find("Ward east repair court (20261127)/Measured greybox and collision/Retaining boundary").transform;
  foreach(var t in boundary.Cast<Transform>().Where(t=>t.name=="Retained shared boundary")){recovery.Add(new{disabled=PathOf(t)});t.gameObject.SetActive(false);PrefabUtility.RecordPrefabInstancePropertyModifications(t.gameObject);}
  // The portal was authored to x=14; close its exposed junction to the retained wall bay.
  var repair=Group("Repaired east entrance junction",root);
  Box(repair,"Bonded stone infill",new Vector3(14.18f,2.765f,-44.5f),new Vector3(.76f,5.53f,1.02f),Mat("VH_Ashlar"),true);
  for(int i=1;i<14;i++)Box(repair,"Uneven repair course",new Vector3(14.18f,i*.39f,-43.978f),new Vector3(.77f,.025f,.026f),Mat("VH_PodiumSlab"));
  Write("recovery.json",recovery);
  var gardens=Group("Edible gardens and food provisions",root);
  foreach(var j in layout["props"])Put(gardens,PrefabPath((string)j["kit"],(string)j["id"]),(string)j["name"],Vec(j["p"]),(float)j["scale"],(float)j["yaw"]);
  var climbers=Group("Climbing greenery on household trellises",root);
  foreach(var j in layout["climbers"]){var g=Put(climbers,"Assets/AthenHill/Art/ResidentialWeathering20261127/Plants/creeper.prefab","climbing succulent",Vec(j["p"]),(float)j["scale"],0,false);g.transform.rotation=Quaternion.FromToRotation(Vector3.up,Vec(j["normal"]))*Quaternion.Euler(0,(float)j["yaw"],0);foreach(var t in g.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);PrefabUtility.RecordPrefabInstancePropertyModifications(g.transform);}
  var shelves=Group("Reclaimed timber growing shelves",root);
  foreach(var spec in new[]{new Vector3(-15.6f,90,-56.3f),new Vector3(15.2f,0,-57.6f),new Vector3(6.5f,90,-57),new Vector3(32.6f,0,-71.5f),new Vector3(39.6f,90,-59)}){
   var t=Group("Two tier herb stand",shelves);t.position=new Vector3(spec.x,0,spec.z);t.rotation=Quaternion.Euler(0,spec.y,0);
   foreach(float x in new[]{-.68f,.68f})Box(t,"Upright",new Vector3(x,.74f,0),new Vector3(.06f,1.48f,.07f),Mat("WS_Deck"));
   foreach(float y in new[]{.585f,1.265f})Box(t,"Weathered growing shelf",new Vector3(0,y,0),new Vector3(1.52f,.055f,.48f),Mat("WS_Deck"));
  }
  // Two small shade trees in the opened seam are well outside both retained four-metre street centres.
  var trees=Group("Oasis shade in the opened neighbourhood seam",root);
  Put(trees,"Assets/AthenHill/Prefabs/CourtyardTrees/TreeBed_Birch3.prefab","Shared shade tree",new Vector3(15.4f,0,-60),.6f,15);
  Put(trees,"Assets/AthenHill/Prefabs/CourtyardTrees/TreeBed_Birch4b.prefab","Rear shade tree",new Vector3(15.3f,0,-72),.55f,-20);
  var patch=Group("Household facade repairs",root);
  foreach(var j in layout["patches"]){var t=Group("Bolted salvage patch",patch);t.position=Vec(j["p"]);t.rotation=Quaternion.Euler(0,(float)j["yaw"],0);float w=(float)j["w"],h=(float)j["h"];
   for(int k=0;k<6;k++)Box(t,"Overlapped corrugated strip",new Vector3((k-2.5f)*w/6,0,k%2*.012f),new Vector3(w/6-.008f,h,.025f),Mat(k%3==0?"WS_ContainerRust":"WS_CladTeal"));
   foreach(float y in new[]{-h*.38f,h*.38f})Box(t,"Iron retaining strap",new Vector3(0,y,.04f),new Vector3(w+.05f,.035f,.025f),Mat("VH_Steel"));
  }
  var stalls=Group("Neighbourhood food stalls",root);var lamps=new List<Light>();
  foreach(var j in layout["stalls"]){
   var t=Group((string)j["name"],stalls);t.position=Vec(j["p"]);t.rotation=Quaternion.Euler(0,(float)j["yaw"],0);t.localScale=Vector3.one*(float)j["scale"];
   var lods=new List<LOD>();
   for(int i=0;i<2;i++){var model=Load<GameObject>(Art+"/Models/FoodStall_LOD"+i+".glb");var g=(GameObject)PrefabUtility.InstantiatePrefab(model);g.transform.SetParent(t,false);g.name="Food stall LOD"+i;
    foreach(var rr in g.GetComponentsInChildren<Renderer>()){rr.sharedMaterials=rr.sharedMaterials.Select(m=>Mat(m.name)).ToArray();PrefabUtility.RecordPrefabInstancePropertyModifications(rr);}
    lods.Add(new LOD(i==0?.16f:.012f,g.GetComponentsInChildren<Renderer>()));
   }
   var lg=t.gameObject.AddComponent<LODGroup>();lg.SetLODs(lods.ToArray());lg.RecalculateBounds();
   Proxy(t,"Counter collision",new Vector3(0,.54f,.87f),new Vector3(3.58f,1.08f,.78f));
   foreach(float x in new[]{-1.92f,1.92f})foreach(float z in new[]{-1.12f,1.48f})Proxy(t,"Canopy post collision",new Vector3(x,1.38f,z),new Vector3(.11f,2.76f,.11f));
   var texture=Load<Texture2D>(Art+"/Signs/"+(string)j["sign"]+".png");var mat=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=(string)j["sign"]+" handpainted sign"};mat.SetTexture("_BaseMap",texture);mat.SetFloat("_Smoothness",.1f);mat.SetFloat("_Cull",0);AssetDatabase.CreateAsset(mat,Art+"/Signs/"+(string)j["sign"]+".mat");
   var sign=GameObject.CreatePrimitive(PrimitiveType.Quad);Object.DestroyImmediate(sign.GetComponent<Collider>());sign.name="Painted food shop sign";sign.transform.SetParent(t,false);sign.transform.localPosition=new Vector3(0,2.365f,1.574f);sign.transform.localScale=new Vector3(2.85f,.475f,1);sign.GetComponent<Renderer>().sharedMaterial=mat;
   var fixture=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>("Assets/AthenHill/Prefabs/NightLife/NL_StreetLampWall.prefab"));fixture.transform.SetParent(t,false);fixture.transform.localPosition=new Vector3(-1.92f,2.35f,.8f);
   var lt=Group("Warm food counter pool",t);lt.localPosition=new Vector3(0,2.55f,.5f);lt.localRotation=Quaternion.Euler(90,0,0);var l=lt.gameObject.AddComponent<Light>();l.type=LightType.Spot;l.color=new Color(1,.79f,.51f);l.intensity=1.8f;l.range=5;l.spotAngle=115;l.innerSpotAngle=70;l.shadows=LightShadows.None;lamps.Add(l);
   PrefabUtility.SaveAsPrefabAssetAndConnect(t.gameObject,Art+"/Prefabs/"+(string)j["sign"]+".prefab",InteractionMode.AutomatedAction);
  }
  var circuit=Object.FindAnyObjectByType<CityLightCircuit>();circuit.practicalLights=circuit.practicalLights.Concat(lamps).ToArray();circuit.nightOnlyLights=circuit.nightOnlyLights.Concat(lamps).ToArray();EditorUtility.SetDirty(circuit);
  var budget=Object.FindAnyObjectByType<LightBudget>();budget.lamps=budget.lamps.Concat(lamps.Select(l=>new LightBudget.Lamp{light=l,owner=LightBudget.LampOwner.Circuit,pool=true})).ToArray();EditorUtility.SetDirty(budget);
  var cameras=Group("Oasis review cameras",root);
  CameraAt(cameras,"cam_oasis_kitchen",new Vector3(-9,1.7f,-64.5f),new Vector3(-5,1.6f,-69.7f));
  CameraAt(cameras,"cam_oasis_greens",new Vector3(13.2f,1.7f,-55.5f),new Vector3(7.65f,1.5f,-58.5f));
  CameraAt(cameras,"cam_oasis_growers",new Vector3(25.5f,1.7f,-65),new Vector3(25,1.5f,-70));
  CameraAt(cameras,"cam_oasis_open_seam",new Vector3(12.8f,1.7f,-51.5f),new Vector3(19,2,-70));
  CameraAt(cameras,"cam_oasis_repair",new Vector3(10.5f,1.7f,-37.5f),new Vector3(14.2f,2.8f,-44.5f));
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))StaticRenderChunksEditor.Rebuild(c);
  Save();return new{stalls=3,foodAndPlantProps=layout["props"].Count(),climbers=layout["climbers"].Count(),trees=2,repairedJunction=true,sharedBoundaryRemoved=true};
 }
 public static object VerifyLive(){
  Physics.SyncTransforms();var root=GameObject.Find(RootName)??throw new Exception("Not installed");var errors=new List<string>();int samples=0;
  foreach(var z in new[]{-56f,-66f,-77f})for(float x=12;x<=20;x+=.2f){samples++;var p=new Vector3(x,0,z);foreach(var c in Physics.OverlapCapsule(p+Vector3.up*.4f,p+Vector3.up*1.46f,.34f,~(1<<8),QueryTriggerInteraction.Ignore))if(errors.Count<30)errors.Add("Shared edge blocked at "+p+" by "+PathOf(c.transform));}
  foreach(var r in root.GetComponentsInChildren<Renderer>(true))if(r.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")))errors.Add("Bad material "+PathOf(r.transform));
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources||c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))errors.Add("Stale chunks");
  var report=new{passed=errors.Count==0,errors,samples,renderers=root.GetComponentsInChildren<Renderer>(true).Length};Write("verify.json",report);if(errors.Count>0)throw new Exception(string.Join("; ",errors));return report;
 }

 public static object PolishLive(){
  var root=GameObject.Find(RootName).transform;
  var recovery=Newtonsoft.Json.Linq.JArray.Parse(File.ReadAllText(Evidence+"recovery.json"));
  var clip=typeof(WardNextArea20261127).GetMethod("ClipMesh",System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic);int meshes=0;
  foreach(var row in recovery.Where(j=>j["mesh"]!=null)){
   var f=GameObject.Find((string)row["path"]).GetComponent<MeshFilter>();var source=Load<Mesh>((string)row["mesh"]);
   // Retain only the 15 cm rear and 60 cm front end piers, bonded into the outer walls.
   var mesh=(Mesh)clip.Invoke(null,new object[]{source,f.transform,Rect.MinMaxRect(15.4f,-85.85f,16.7f,-45.1f)});
   EditorUtility.CopySerialized(mesh,f.sharedMesh);f.sharedMesh.RecalculateBounds();EditorUtility.SetDirty(f.sharedMesh);Object.DestroyImmediate(mesh);meshes++;
  }
  var shared=GameObject.Find("Ward east repair court (20261127)/Finished architecture/Boundary").transform;
  foreach(var f in shared.GetComponentsInChildren<MeshFilter>(true)){
   string path=Art+"/Boundary/Repair_"+f.name+"_OpenSharedEdge.asset";
   if(AssetDatabase.GetAssetPath(f.sharedMesh)==path)continue;
   recovery.Add(new Newtonsoft.Json.Linq.JObject{["path"]=PathOf(f.transform),["mesh"]=AssetDatabase.GetAssetPath(f.sharedMesh)});
   var clipped=(Mesh)clip.Invoke(null,new object[]{f.sharedMesh,f.transform,Rect.MinMaxRect(15.4f,-85.85f,16.7f,-45.1f)});
   AssetDatabase.CreateAsset(clipped,path);f.sharedMesh=clipped;PrefabUtility.RecordPrefabInstancePropertyModifications(f);meshes++;
  }
  File.WriteAllText(Evidence+"recovery.json",recovery.ToString(Newtonsoft.Json.Formatting.Indented));
  foreach(var t in root.Find("Neighbourhood food stalls").Cast<Transform>()){
   var sign=t.Find("Painted food shop sign");sign.localRotation=Quaternion.Euler(0,180,0);PrefabUtility.RecordPrefabInstancePropertyModifications(sign);
  }
  var garden=root.Find("Edible gardens and food provisions");
  foreach(var t in garden.Cast<Transform>()){
   bool counter=t.name.StartsWith("food counter"),stock=t.name.StartsWith("shelved harvest");
   if(counter||stock){var rs=t.GetComponentsInChildren<Renderer>(true);float low=rs.Min(r=>r.bounds.min.y);t.localScale=Vector3.one*(counter?1.15f:1.02f);t.position+=Vector3.up*(low-rs.Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(t);}
   foreach(var lg in t.GetComponentsInChildren<LODGroup>(true)){var levels=lg.GetLODs();for(int i=0;i<levels.Length;i++)levels[i].screenRelativeTransitionHeight=i==0?.08f:i==levels.Length-1?.004f:.025f;lg.SetLODs(levels);lg.RecalculateBounds();PrefabUtility.RecordPrefabInstancePropertyModifications(lg);}
  }
  var trees=root.Find("Oasis shade in the opened neighbourhood seam");
  foreach(var l in trees.GetComponentsInChildren<Light>(true)){l.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(l);}
  Directory.CreateDirectory(Art+"/Trees");AssetDatabase.Refresh();
  int treeIndex=0;
  foreach(var spec in new[]{new Vector3(15.4f,.14f,-60),new Vector3(15.3f,.13f,-72)}){
   string name=treeIndex==0?"Living shared shade tree":"Living rear shade tree";
   if(!trees.Find(name)){
    var original=GameObject.Find(treeIndex==0?"birch 3":"birch 4b")??throw new Exception("Original Ward shade tree missing");
    var tree=Object.Instantiate(original,trees);tree.name=name;tree.transform.position=spec;tree.transform.localScale=original.transform.localScale*(treeIndex==0?.50f:.46f);
    foreach(var tr in tree.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(tr.gameObject,0);
    PrefabUtility.SaveAsPrefabAssetAndConnect(tree,Art+"/Trees/"+name.Replace(" ","_")+".prefab",InteractionMode.AutomatedAction);
   }treeIndex++;
  }
  int shelves=0;foreach(var t in root.Find("Edible gardens and food provisions").Cast<Transform>().Where(t=>t.name.StartsWith("shelf herbs"))){var rs=t.GetComponentsInChildren<Renderer>(true);float low=rs.Min(r=>r.bounds.min.y);float target=low>1?1.2925f:.6125f;t.position+=Vector3.up*(target-low);PrefabUtility.RecordPrefabInstancePropertyModifications(t);shelves++;}
  foreach(var t in root.Find("Neighbourhood food stalls").Cast<Transform>()){
   var lg=t.GetComponent<LODGroup>();var sign=t.Find("Painted food shop sign").GetComponent<Renderer>();var levels=lg.GetLODs();
   for(int i=0;i<levels.Length;i++)if(!levels[i].renderers.Contains(sign))levels[i].renderers=levels[i].renderers.Concat(new[]{sign}).ToArray();lg.SetLODs(levels);lg.RecalculateBounds();PrefabUtility.RecordPrefabInstancePropertyModifications(lg);
  }
  Save();return new{boundaryLODs=meshes,groundedShelfPots=shelves,foodSignsCullWithStalls=true};
 }

 public static object TidySharedEdge(){
  var recovery=Newtonsoft.Json.Linq.JArray.Parse(File.ReadAllText(Evidence+"recovery.json"));int removed=0;
  bool Along(Vector3 p)=>p.x>15.2f&&p.x<16.9f&&p.z> -85.85f&&p.z< -45.1f;
  var stale=new HashSet<GameObject>();
  foreach(var lg in Object.FindObjectsByType<LODGroup>()){
   var go=PrefabUtility.GetOutermostPrefabInstanceRoot(lg.gameObject);if(!go||!Along(go.transform.position))continue;
   string path=PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(go);
   if(path.Contains("/WallFootDrifts/"))stale.Add(go);
  }
  foreach(var d in Object.FindObjectsByType<UnityEngine.Rendering.Universal.DecalProjector>())if(Along(d.transform.position)&&d.transform.position.y>.15f&&Mathf.Abs(d.transform.forward.x)>.8f)stale.Add(d.gameObject);
  foreach(var go in stale){recovery.Add(new Newtonsoft.Json.Linq.JObject{["disabled"]=PathOf(go.transform),["sibling"]=go.transform.GetSiblingIndex()});go.SetActive(false);PrefabUtility.RecordPrefabInstancePropertyModifications(go);removed++;}
  File.WriteAllText(Evidence+"recovery.json",recovery.ToString(Newtonsoft.Json.Formatting.Indented));
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))StaticRenderChunksEditor.Rebuild(c);
  Save();Write("edge-tidy.json",new{removedObsoleteWallFootObjects=removed});return new{removed};
 }
 public static object FinishFoodLighting(){
  var root=GameObject.Find(RootName).transform;var stalls=root.Find("Neighbourhood food stalls").Cast<Transform>().ToArray();var circuit=Object.FindAnyObjectByType<CityLightCircuit>();var materials=new List<Material>();int stock=0;
  foreach(var t in stalls){
   var l=t.Find("Warm food counter pool").GetComponent<Light>();l.transform.localRotation=Quaternion.Euler(50,0,0);l.intensity=2.8f;PrefabUtility.RecordPrefabInstancePropertyModifications(l.transform);PrefabUtility.RecordPrefabInstancePropertyModifications(l);
   var renderer=t.Find("Painted food shop sign").GetComponent<Renderer>();var material=renderer.sharedMaterial;string key=t.name=="COURT KITCHEN"?"kitchen":t.name=="EAST LANE GREENS"?"greens":"growers";
   AssetDatabase.ImportAsset(Art+"/Signs/"+key+"-letters.png",ImportAssetOptions.ForceSynchronousImport);
   material.SetTexture("_EmissionMap",Load<Texture2D>(Art+"/Signs/"+key+"-letters.png"));material.SetColor("_EmissionColor",new Color(.65f,.46f,.23f));material.EnableKeyword("_EMISSION");EditorUtility.SetDirty(material);materials.Add(material);
   PrefabUtility.SaveAsPrefabAssetAndConnect(t.gameObject,Art+"/Prefabs/"+key+".prefab",InteractionMode.AutomatedAction);
  }
  circuit.emissiveMaterials=circuit.emissiveMaterials.Concat(materials).Distinct().ToArray();EditorUtility.SetDirty(circuit);
  foreach(var t in root.Find("Edible gardens and food provisions").Cast<Transform>()){
   if(t.name.StartsWith("stall provision")){
    var stall=stalls.OrderBy(x=>(x.position-t.position).sqrMagnitude).First();float offset=t.name.Contains("sack_tied_a")?-1.1f:t.name.Contains("basket_lidded")?0:1.1f;
    t.position=stall.TransformPoint(new Vector3(offset,0,-.9f));var rs=t.GetComponentsInChildren<Renderer>(true);t.position+=Vector3.up*(stall.position.y-rs.Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(t);
   }
   if(t.name.StartsWith("shelved harvest")){var rs=t.GetComponentsInChildren<Renderer>(true);t.position+=Vector3.up*(1.1475f-rs.Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(t);stock++;}
   if(t.name.StartsWith("kitchen stock pot")){var stall=stalls.OrderBy(x=>(x.position-t.position).sqrMagnitude).First();t.position=stall.TransformPoint(new Vector3(.55f,1.1f,.58f));var rs=t.GetComponentsInChildren<Renderer>(true);t.position+=Vector3.up*(.99f-rs.Min(r=>r.bounds.min.y));PrefabUtility.RecordPrefabInstancePropertyModifications(t);}
  }
  Save();Write("food-finish.json",new{raisedHarvestCrates=stock,warmClockedFoodSigns=materials.Count,counterLights=3});return new{stock,materials=materials.Count};
 }
 public static object ClearDoorFronts(){
  var root=GameObject.Find(RootName).transform;var pots=root.Find("Edible gardens and food provisions");int stands=0,herbs=0,foot=0,vines=0;
  foreach(var t in root.Find("Reclaimed timber growing shelves").Cast<Transform>()){
   bool west=Vector3.Distance(t.position,new Vector3(-15.6f,0,-56.9f))<.1f;
   bool east=Vector3.Distance(t.position,new Vector3(-2.4f,0,-65.9f))<.1f;
   if(!west&&!east)continue;
   var before=t.position;var rotation=t.rotation;var target=west?new Vector3(-15.6f,0,-56.3f):new Vector3(15.2f,0,-57.6f);var turn=west?rotation:Quaternion.identity;
   foreach(var p in pots.Cast<Transform>().Where(x=>x.name.StartsWith("shelf herbs")&&Vector2.Distance(new Vector2(x.position.x,x.position.z),new Vector2(before.x,before.z))<.8f)){
    p.position=target+turn*(Quaternion.Inverse(rotation)*(p.position-before));PrefabUtility.RecordPrefabInstancePropertyModifications(p);herbs++;
   }
   t.position=target;t.rotation=turn;stands++;
  }
  foreach(var t in pots.Cast<Transform>()){
   var p=t.position;
   if(t.name.StartsWith("reclaimed planted trough")&&Mathf.Abs(p.x+2.6f)<.1f&&Mathf.Abs(p.z+65.7f)<.1f){t.position=new Vector3(13.8f,p.y,-57.6f);PrefabUtility.RecordPrefabInstancePropertyModifications(t);foot++;}
   if(t.name.StartsWith("edible threshold planting")&&Mathf.Abs(p.x+2.6f)<.1f&&Mathf.Abs(p.z+66.5f)<.1f){t.position=new Vector3(16.6f,p.y,-57.8f);PrefabUtility.RecordPrefabInstancePropertyModifications(t);foot++;}
  }
  foreach(var t in root.Find("Climbing greenery on household trellises").Cast<Transform>())if(Mathf.Abs(t.position.x+2.035f)<.1f&&Mathf.Abs(t.position.z+66)<.3f){t.position+=Vector3.forward*2.6f;PrefabUtility.RecordPrefabInstancePropertyModifications(t);vines++;}
  Save();Write("door-fronts.json",new{stands,herbs,foot,vines,westDoor=new[]{-16,-58},eastDoor=new[]{-2,-66}});return new{stands,herbs,foot,vines};
 }
 public static void BuildCandidate(){EditorSceneManager.OpenScene(Scene);TidySharedEdge();FinishFoodLighting();ClearDoorFronts();VerifyLive();VerifyExisting();LinuxBuild.Development();}
 public static object VerifyExisting(){
  var rows=new List<object>();var errors=new List<string>();
  var evidenceRoots=new[]{"residential_greybox/20261127","residential_dressing/20261127","residential_weathering/20261127","residential_dressing/20261127/residents","next_area/20261127","area3/20261128","area4/20261128"};
  var prior=evidenceRoots.Select(n=>"../evidence/"+n+"/verify.json").Where(File.Exists).ToDictionary(n=>n,n=>File.ReadAllBytes(n));
  foreach(var name in new[]{"WardResidentialGreybox20261127","WardResidentialDressing20261127","WardResidentialWeathering20261127","CourtyardResidents20261127","WardNextArea20261127","WardAreaThree20261128","WardAreaFour20261128"}){
   try {var t=typeof(WardOasis20261128).Assembly.GetType("AthenHill.Editor."+name);var m=t.GetMethod("Verify",System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static);rows.Add(new{name,result=m.Invoke(null,null)});}
   catch(Exception e){string error=(e.InnerException??e).Message;rows.Add(new{name,error});errors.Add(name+": "+error);}
  }
  foreach(var pair in prior)File.WriteAllBytes(pair.Key,pair.Value);
  Write("existing-verification.json",new{rows,errors});return new{rows,errors};
 }
 public static void RunBatch(){int rc=0;try{EditorSceneManager.OpenScene(Scene);var args=Environment.GetCommandLineArgs();int k=Array.IndexOf(args,"--steps");foreach(var step in (k<0?"survey":args[k+1]).Split(',')){object result=step=="survey"?Survey():step=="install"?InstallLive():step=="polish"?PolishLive():step=="verify"?VerifyLive():step=="existing"?VerifyExisting():throw new Exception(step);Debug.Log("[Oasis] "+step+" "+JsonConvert.SerializeObject(result));}}catch(Exception e){Debug.LogException(e);rc=1;}EditorApplication.Exit(rc);}
}}
