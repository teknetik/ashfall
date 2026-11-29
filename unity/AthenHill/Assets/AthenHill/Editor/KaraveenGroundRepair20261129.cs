using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
namespace AthenHill.Editor {
public static class KaraveenGroundRepair20261129 {
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string Evidence="../evidence/karaveen_ground_repair/20261129/";
 static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 static float[] V(Vector3 v)=>new[]{v.x,v.y,v.z};
 static void Write(string name,object o){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(o,Formatting.Indented));}
 static bool In(Bounds b)=>b.max.x>40&&b.min.x<180&&b.max.z> -110&&b.min.z<110;
 static object Survey(string tag){
  Physics.SyncTransforms();
  var cols=Object.FindObjectsByType<Collider>().Where(c=>c.enabled&&!c.isTrigger&&In(c.bounds)).ToArray();
  Write(tag+"-colliders.json",cols.Select(c=>new{path=PathOf(c.transform),type=c.GetType().Name,center=V(c.bounds.center),size=V(c.bounds.size),mesh=c is MeshCollider mc?AssetDatabase.GetAssetPath(mc.sharedMesh):null}));
  var fs=Object.FindObjectsByType<MeshFilter>().Where(f=>f.sharedMesh&&f.GetComponent<Renderer>()&&In(f.GetComponent<Renderer>().bounds)).ToArray();
  Write(tag+"-renderers.json",fs.Select(f=>new{path=PathOf(f.transform),enabled=f.GetComponent<Renderer>().enabled,center=V(f.GetComponent<Renderer>().bounds.center),size=V(f.GetComponent<Renderer>().bounds.size),mesh=AssetDatabase.GetAssetPath(f.sharedMesh)}));
  // Sample current visible basin, district aprons and Berms terrain independently of physics.
  var grounds=fs.Where(f=>{var p=PathOf(f.transform);return p.StartsWith("Basin expanse/")||p.Contains("/Ground/")||p.Contains("ArrivalApron_LOD0")||p.Contains("FreightApron_LOD0")||p.Contains("WorksRoads_LOD0");}).ToArray();
  var temp=new List<GameObject>();
  foreach(var f in grounds){var g=new GameObject("survey only");g.layer=31;g.transform.SetPositionAndRotation(f.transform.position,f.transform.rotation);g.transform.localScale=f.transform.lossyScale;g.AddComponent<MeshCollider>().sharedMesh=f.sharedMesh;temp.Add(g);}
  Physics.SyncTransforms();var samples=new List<object>();
  for(float z=-100;z<=100;z+=1)for(float x=42;x<=174;x+=1){
   var ray=new Ray(new Vector3(x,80,z),Vector3.down);
   var visual=Physics.RaycastAll(ray,160,1<<31,QueryTriggerInteraction.Ignore).OrderByDescending(h=>h.point.y).FirstOrDefault();
   var hits=Physics.RaycastAll(ray,160,~((1<<31)|(1<<8)),QueryTriggerInteraction.Ignore).OrderByDescending(h=>h.point.y).ToArray();
   samples.Add(new{x,z,visualY=visual.collider?(float?)visual.point.y:null,hits=hits.Take(3).Select(h=>new{y=h.point.y,path=PathOf(h.transform)}).ToArray()});
  }
  foreach(var g in temp)Object.DestroyImmediate(g);
  Write(tag+"-ground.json",samples);return new{colliders=cols.Length,renderers=fs.Length,grounds=grounds.Length,samples=samples.Count};
 }
 const string Art="Assets/AthenHill/Art/KaraveenGroundRepair20261129";
 const string Root="Karaveen ground and broken wall repairs (20261129)";
 sealed class Surface {
  public Vector3[] vertices;public int[] triangles;public Bounds bounds;
  public Surface(MeshFilter f,Mesh mesh=null){mesh=mesh??f.sharedMesh;vertices=mesh.vertices.Select(f.transform.TransformPoint).ToArray();triangles=mesh.triangles;bounds=f.GetComponent<Renderer>().bounds;}
  public float? Height(float x,float z){
   if(x<bounds.min.x-.001f||x>bounds.max.x+.001f||z<bounds.min.z-.001f||z>bounds.max.z+.001f)return null;
   float? best=null;
   for(int i=0;i<triangles.Length;i+=3){var a=vertices[triangles[i]];var b=vertices[triangles[i+1]];var c=vertices[triangles[i+2]];
    float det=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z);if(Mathf.Abs(det)<1e-8f)continue;
    float u=((b.z-c.z)*(x-c.x)+(c.x-b.x)*(z-c.z))/det;float v=((c.z-a.z)*(x-c.x)+(a.x-c.x)*(z-c.z))/det;float w=1-u-v;
    if(u>=-.0001f&&v>=-.0001f&&w>=-.0001f){float y=u*a.y+v*b.y+w*c.y;if(!best.HasValue||y>best.Value)best=y;}
   }return best;
  }
 }
 static float? Height(Surface[] surfaces,float x,float z){float? y=null;foreach(var s in surfaces){var h=s.Height(x,z);if(h.HasValue&&(!y.HasValue||h.Value>y.Value))y=h;}return y;}
 static GameObject Need(string p)=>GameObject.Find(p)??throw new Exception("Missing "+p);
 static void Record(Object o)=>PrefabUtility.RecordPrefabInstancePropertyModifications(o);
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static Material Mat(string name)=>AssetDatabase.LoadAssetAtPath<Material>("Assets/AthenHill/Art/VanguardHall/Materials/"+name+".mat")??throw new Exception(name);
 static Transform Group(string n,Transform p){var t=new GameObject(n).transform;t.SetParent(p,false);return t;}
 static Mesh StoreMesh(Mesh m,string name){m.name=name;m.RecalculateBounds();m.RecalculateUVDistributionMetrics();AssetDatabase.CreateAsset(m,Art+"/"+name+".asset");return m;}
 static GameObject Geometry(Transform root,string name,Mesh mesh,Material material,bool collision=true){var g=new GameObject(name);g.transform.SetParent(root,false);g.AddComponent<MeshFilter>().sharedMesh=mesh;g.AddComponent<MeshRenderer>().sharedMaterial=material;g.isStatic=true;if(collision)g.AddComponent<MeshCollider>().sharedMesh=mesh;return g;}
 static object Repair(){
  if(GameObject.Find(Root))throw new Exception("Repair already installed; refuses overwrite");
  Directory.CreateDirectory(Art);AssetDatabase.Refresh();
  var recovery=new Newtonsoft.Json.Linq.JObject{["meshes"]=new Newtonsoft.Json.Linq.JArray(),["objects"]=new Newtonsoft.Json.Linq.JArray(),["colliders"]=new Newtonsoft.Json.Linq.JArray()};
  void Disable(Collider c){((Newtonsoft.Json.Linq.JArray)recovery["colliders"]).Add(new Newtonsoft.Json.Linq.JObject{["path"]=PathOf(c.transform),["enabled"]=c.enabled});c.enabled=false;Record(c);}
  void Retire(GameObject g){((Newtonsoft.Json.Linq.JArray)recovery["objects"]).Add(new Newtonsoft.Json.Linq.JObject{["path"]=PathOf(g.transform),["active"]=g.activeSelf});g.SetActive(false);Record(g);}
  void Remember(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((Newtonsoft.Json.Linq.JArray)recovery["meshes"]).Add(new Newtonsoft.Json.Linq.JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id,["asset"]=AssetDatabase.GetAssetPath(f.sharedMesh)});}
  var root=Group(Root,null);
  var basin=Need("Basin expanse").GetComponentsInChildren<MeshFilter>();var terrain=basin.Select(f=>new Surface(f)).ToArray();
  var floors=Object.FindObjectsByType<MeshFilter>().Where(f=>f.sharedMesh&&f.GetComponent<Renderer>()&&PathOf(f.transform).Contains("/Finished architecture/")&&(PathOf(f.transform).Contains("FreightApron_LOD0/")||PathOf(f.transform).Contains("WorksRoads_LOD0/"))).Select(f=>new Surface(f)).ToArray();
  // Replace only the immediate apron perimeter. Existing Freight/Works floor meshes win;
  // their road surfaces, supports, props and route heights remain untouched.
  var outer=Rect.MinMaxRect(58,-34,104,38);const float step=.5f;
  var vs=new List<Vector3>();var uv=new List<Vector2>();var ids=new List<int>();int missingSamples=0,omittedFloors=0;
  float Grade(float x,float z){
   var floor=Height(floors,x,z);if(floor.HasValue)return floor.Value;
   float d=Mathf.Max(0,x-98,-28-z,z-32);var y=Height(terrain,x,z);
   if(!y.HasValue&&d>1.0f)missingSamples++;
   float blend=Mathf.SmoothStep(0,1,Mathf.Clamp01(d/6));return Mathf.Lerp(.016f,y??.016f,blend);
  }
  for(float z=outer.yMin;z<outer.yMax-.01f;z+=step)for(float x=outer.xMin;x<outer.xMax-.01f;x+=step){
   if(x<98&&z>=-28&&z<32)continue;
   if(Height(floors,x+step*.5f,z+step*.5f).HasValue){omittedFloors++;continue;}
   int n=vs.Count;
   foreach(var p in new[]{new Vector2(x,z),new Vector2(x,z+step),new Vector2(x+step,z+step),new Vector2(x+step,z)}){vs.Add(new Vector3(p.x,Grade(p.x,p.y),p.y));uv.Add(p*.25f);}
   ids.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
  }
  var grade=new Mesh();grade.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;grade.SetVertices(vs);grade.SetUVs(0,uv);grade.SetTriangles(ids,0);grade.RecalculateNormals();grade.RecalculateTangents();
  // Cut surviving basin triangles beneath the replacement, then update only their
  // existing district shoulder derivatives. All original meshes/GUIDs survive.
  var polygon=new[]{new Vector2(outer.xMin,outer.yMin),new Vector2(outer.xMax,outer.yMin),new Vector2(outer.xMax,outer.yMax),new Vector2(outer.xMin,outer.yMax)};
  int cut=0,shoulders=0;
  foreach(var f in basin){var b=f.GetComponent<Renderer>().bounds;if(b.max.x<outer.xMin||b.min.x>outer.xMax||b.max.z<outer.yMin||b.min.z>outer.yMax)continue;
   Remember(f);var m=WardDistrictTerrain20261128.Outside(f.sharedMesh,f.transform,polygon);f.sharedMesh=StoreMesh(m,"Basin_join_"+cut++);Record(f);
   foreach(var c in Need("Ward district natural shoulders (20261128)").GetComponentsInChildren<MeshCollider>().Where(c=>c.name.StartsWith(f.name+" shoulder ",StringComparison.Ordinal))){
    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(c.sharedMesh,out string guid,out long id);((Newtonsoft.Json.Linq.JArray)recovery["colliders"]).Add(new Newtonsoft.Json.Linq.JObject{["path"]=PathOf(c.transform),["enabled"]=c.enabled,["meshGuid"]=guid,["meshId"]=id});
    var sm=WardDistrictTerrain20261128.InsideRect(f.sharedMesh,f.transform,Rect.MinMaxRect(58,-96,174,108));c.sharedMesh=StoreMesh(sm,"Shoulder_join_"+shoulders++);Record(c);
   }
  }
  var terrainMaterial=basin.First().GetComponent<Renderer>().sharedMaterial;
  var graded=Geometry(root,"Continuous terrain to arrival apron",StoreMesh(grade,"Graded_apron_perimeter"),terrainMaterial);graded.GetComponent<Renderer>().shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
  var kav=Need("Ward Karaveen arrival yard (20261128)").transform;
  Retire(kav.Find("Finished architecture/EastShoulder").gameObject);
  foreach(var c in kav.Find("Measured greybox and collision").GetComponentsInChildren<Collider>().Where(c=>c.name.StartsWith("External shoulder support ")))Disable(c);
  // The old strip wall ended in an arbitrary vertical slice. Clip its end down
  // toward ground, retain all LODs/shadow meshes, and fill the exposed core.
  var wallRoot=Need("Ward perimeter walls/Strip wall");int tapered=0;
  foreach(var f in wallRoot.GetComponentsInChildren<MeshFilter>(true)){
   if(!f.sharedMesh||f.sharedMesh.vertexCount==0)continue;var b=f.GetComponent<Renderer>().bounds;
   bool south=b.max.z>=-33&&b.min.z<=-28;bool north=b.min.z<=37&&b.max.z>=32;
   if(!south&&!north)continue;Remember(f);
   var m=Taper(f.sharedMesh,f.transform,south);f.sharedMesh=StoreMesh(m,"Fractured_strip_"+tapered++);Record(f);
  }
  foreach(var name in new[]{"Retained outer strip south","Retained outer strip north"})Disable(kav.Find("Measured greybox and collision/"+name).GetComponent<Collider>());
  var walls=Group("Fractured ends and fallen masonry",root);
  for(int side=0;side<2;side++){
   bool south=side==0;float end=south?-28:32;float sign=south?-1:1;
   var core=WallCore(58.06f,59.94f,south?-45:32,south?-28:45,south);
   Geometry(walls,south?"South strip solid fractured core":"North strip solid fractured core",StoreMesh(core,"Wall_core_"+side),Mat("VH_Mortar"));
   // Exposed uneven courses and grounded, individual chipped blocks explain
   // the lost section without putting rubble across the driving spine.
   var rubble=new System.Random(2911+side);
   for(int i=0;i<24;i++){
    float z=end+sign*(float)rubble.NextDouble()*3.6f;float x=57.8f+(float)rubble.NextDouble()*3.0f;
    float y=Grade(x,z);if(x<60)y=.016f;
    var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name="Fallen ashlar "+side+" "+i;g.transform.SetParent(walls,false);
    float h=.14f+(float)rubble.NextDouble()*.22f;
    g.transform.position=new Vector3(x,y+h*.5f,z);g.transform.rotation=Quaternion.Euler(0,(float)rubble.NextDouble()*180,0);g.transform.localScale=new Vector3(.25f+(float)rubble.NextDouble()*.55f,h,.22f+(float)rubble.NextDouble()*.35f);g.GetComponent<Renderer>().sharedMaterial=Mat(i%3==0?"VH_AshlarRough":"VH_Ashlar");g.isStatic=true;
   }
  }
  var cams=Group("Repair review cameras",root);
  CameraAt(cams,"cam_kgr_east_exit",new Vector3(94,1.7f,5),new Vector3(106,.5f,5));
  CameraAt(cams,"cam_kgr_join_south",new Vector3(102,4,-35),new Vector3(94,0,-27));
  CameraAt(cams,"cam_kgr_wall_south",new Vector3(65,1.7f,-27),new Vector3(59,1,-30));
  CameraAt(cams,"cam_kgr_wall_north",new Vector3(66,1.7f,31),new Vector3(59,1,34));
  var marks=Object.FindAnyObjectByType<AthenDebugBridge>().landmarks;
  foreach(var pair in new[]{("kgr_east_inside",new Vector3(94,0,5)),("kgr_east_outside",new Vector3(104,Grade(104,5),5)),("kgr_south_join",new Vector3(94,Grade(94,-33),-33))})Group(pair.Item1,marks).position=pair.Item2;
  Write("recovery.json",recovery);Save();var report=new{basinDerivatives=cut,shoulderDerivatives=shoulders,gradeTriangles=ids.Count/3,omittedExistingFloorCells=omittedFloors,missingTerrainSamples=missingSamples,taperedMeshes=tapered,rubble=48,retiredWall="EastShoulder and 30 box supports; terrain ramp replaces them",bounds=new[]{58,-34,104,38}};Write("repair.json",report);return report;
 }
 static void CameraAt(Transform p,string name,Vector3 pos,Vector3 target){var t=Group(name,p);t.position=pos;t.rotation=Quaternion.LookRotation(target-pos);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 // Attribute-preserving clipping against the broken end plane. Each submesh
 // remains assigned to its existing material; source assets are never modified.
 struct Vertex {public Vector3 p,n;public Vector4 t;public Vector2 uv;public Color c;}
 static Mesh Taper(Mesh source,Transform tr,bool south){
  var p=source.vertices;var normals=source.normals;var tangents=source.tangents;var tex=source.uv;var colors=source.colors;
  var vs=new List<Vector3>();var ns=new List<Vector3>();var ts=new List<Vector4>();var us=new List<Vector2>();var cs=new List<Color>();var parts=new List<int[]>();
  Vertex Get(int i)=>new Vertex{p=p[i],n=normals.Length==p.Length?normals[i]:Vector3.up,t=tangents.Length==p.Length?tangents[i]:new Vector4(1,0,0,1),uv=tex.Length==p.Length?tex[i]:Vector2.zero,c=colors.Length==p.Length?colors[i]:Color.white};
  float Distance(Vertex v){var w=tr.TransformPoint(v.p);return .22f+.95f*(south?-28-w.z:w.z-32)-w.y;}
  Vertex Mix(Vertex a,Vertex b,float t)=>new Vertex{p=Vector3.Lerp(a.p,b.p,t),n=Vector3.Lerp(a.n,b.n,t).normalized,t=Vector4.Lerp(a.t,b.t,t),uv=Vector2.Lerp(a.uv,b.uv,t),c=Color.Lerp(a.c,b.c,t)};
  for(int sub=0;sub<source.subMeshCount;sub++){
   var outIds=new List<int>();var ids=source.GetTriangles(sub);
   for(int i=0;i<ids.Length;i+=3){var input=new List<Vertex>{Get(ids[i]),Get(ids[i+1]),Get(ids[i+2])};var output=new List<Vertex>();var a=input[input.Count-1];float da=Distance(a);
    foreach(var b in input){float db=Distance(b);if((da>=0)!=(db>=0))output.Add(Mix(a,b,da/(da-db)));if(db>=0)output.Add(b);a=b;da=db;}
    for(int j=1;j+1<output.Count;j++)foreach(var v in new[]{output[0],output[j],output[j+1]}){outIds.Add(vs.Count);vs.Add(v.p);ns.Add(v.n);ts.Add(v.t);us.Add(v.uv);cs.Add(v.c);}
   }parts.Add(outIds.ToArray());
  }
  var m=new Mesh();m.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;m.SetVertices(vs);m.SetNormals(ns);m.SetTangents(ts);m.SetUVs(0,us);m.SetColors(cs);m.subMeshCount=parts.Count;for(int i=0;i<parts.Count;i++)m.SetTriangles(parts[i],i);return m;
 }
 static Mesh WallCore(float x0,float x1,float z0,float z1,bool south){
  var vertices=new List<Vector3>();var uv=new List<Vector2>();var ids=new List<int>();
  void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d){int i=vertices.Count;vertices.AddRange(new[]{a,b,c,d});uv.AddRange(new[]{new Vector2(0,0),new Vector2(0,1),new Vector2(1,1),new Vector2(1,0)});ids.AddRange(new[]{i,i+1,i+2,i,i+2,i+3});}
  for(float z=z0;z<z1-.001f;z+=.5f){float next=Mathf.Min(z+.5f,z1);float h0=Mathf.Clamp(.18f+.95f*(south?-28-z:z-32),.18f,2.96f);float h1=Mathf.Clamp(.18f+.95f*(south?-28-next:next-32),.18f,2.96f);
   Quad(new Vector3(x0,-.2f,z),new Vector3(x0,h0,z),new Vector3(x0,h1,next),new Vector3(x0,-.2f,next));
   Quad(new Vector3(x1,-.2f,next),new Vector3(x1,h1,next),new Vector3(x1,h0,z),new Vector3(x1,-.2f,z));
   Quad(new Vector3(x0,h0,z),new Vector3(x1,h0,z),new Vector3(x1,h1,next),new Vector3(x0,h1,next));
   if(z==z0)Quad(new Vector3(x1,-.2f,z),new Vector3(x1,h0,z),new Vector3(x0,h0,z),new Vector3(x0,-.2f,z));
   if(next==z1)Quad(new Vector3(x0,-.2f,next),new Vector3(x0,h1,next),new Vector3(x1,h1,next),new Vector3(x1,-.2f,next));
  }
  var m=new Mesh();m.SetVertices(vertices);m.SetUVs(0,uv);m.SetTriangles(ids,0);m.RecalculateNormals();m.RecalculateTangents();return m;
 }

 static Mesh Original(Newtonsoft.Json.Linq.JToken j,string guidKey="guid",string idKey="localId")=>AssetDatabase.LoadAllAssetsAtPath(AssetDatabase.GUIDToAssetPath((string)j[guidKey])).OfType<Mesh>().Single(m=>{AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m,out string g,out long id);return id==(long)j[idKey];});
 static object Refine(){
  var rec=Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Evidence+"recovery.json"));
  var terrain=new List<Surface>();foreach(var row in rec["meshes"].Where(j=>((string)j["path"]).StartsWith("Basin expanse/"))){var f=Need((string)row["path"]).GetComponent<MeshFilter>();terrain.Add(new Surface(f,Original(row)));}
  var floors=Object.FindObjectsByType<MeshFilter>().Where(f=>f.sharedMesh&&f.GetComponent<Renderer>()&&PathOf(f.transform).Contains("/Finished architecture/")&&(PathOf(f.transform).Contains("FreightApron_LOD0/")||PathOf(f.transform).Contains("WorksRoads_LOD0/"))).Select(f=>new Surface(f)).ToArray();
  var vs=new List<Vector3>();var uv=new List<Vector2>();var ids=new List<int>();
  float Grade(float x,float z){var floor=Height(floors,x,z);if(floor.HasValue)return floor.Value-.025f;float d=Mathf.Max(0,x-98,-28-z,z-32);var y=Height(terrain.ToArray(),x,z);return Mathf.Lerp(.016f,y??.016f,Mathf.SmoothStep(0,1,Mathf.Clamp01(d/6)));}
  // Continuous underlay at partly covered road cells prevents half-cell gaps.
  for(float z=-34;z<38;z+=.5f)for(float x=58;x<104;x+=.5f){if(x<98&&z>=-28&&z<32)continue;int n=vs.Count;
   foreach(var p in new[]{new Vector2(x,z),new Vector2(x,z+.5f),new Vector2(x+.5f,z+.5f),new Vector2(x+.5f,z)}){vs.Add(new Vector3(p.x,Grade(p.x,p.y),p.y));uv.Add(p*.25f);}ids.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});}
  var mesh=new Mesh();mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;mesh.SetVertices(vs);mesh.SetUVs(0,uv);mesh.SetTriangles(ids,0);mesh.SetColors(Enumerable.Repeat(Color.white,vs.Count).ToList());mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();mesh.name="Graded_apron_perimeter";
  var g=Need(Root+"/Continuous terrain to arrival apron");var mf=g.GetComponent<MeshFilter>();EditorUtility.CopySerialized(mesh,mf.sharedMesh);EditorUtility.SetDirty(mf.sharedMesh);var collider=g.GetComponent<MeshCollider>();collider.sharedMesh=null;collider.sharedMesh=mf.sharedMesh;
  // The northern shoulder is outside the repair rectangle: retain its original
  // collision asset, rather than expanding an eastern derivative into it.
  int restored=0;foreach(var j in rec["colliders"].Where(j=>j["meshGuid"]!=null)){
   var old=Original(j,"meshGuid","meshId");if(old.bounds.max.x>58.01f)continue;
   var c=Need((string)j["path"]).GetComponent<MeshCollider>();c.sharedMesh=old;Record(c);restored++;
  }
  foreach(var f in Need(Root+"/Fractured ends and fallen masonry").GetComponentsInChildren<MeshFilter>().Where(f=>f.name.Contains("solid fractured core"))){var meshCore=f.sharedMesh;var ix=meshCore.triangles;for(int i=0;i<ix.Length;i+=3){int t=ix[i+1];ix[i+1]=ix[i+2];ix[i+2]=t;}meshCore.triangles=ix;meshCore.RecalculateNormals();meshCore.RecalculateTangents();EditorUtility.SetDirty(meshCore);var mc=f.GetComponent<MeshCollider>();mc.sharedMesh=null;mc.sharedMesh=meshCore;}
  // Chamfered, chipped fragments use metre-scaled stone textures and mesh
  // collision. They remain individual editable pieces, not pristine cubes.
  var pieces=new List<Mesh>();for(int i=0;i<4;i++)pieces.Add(StoreMesh(ChippedStone(i),"Chipped_ashlar_"+i));
  var rubble=Need(Root+"/Fractured ends and fallen masonry").GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Fallen ashlar ")).ToArray();
  for(int i=0;i<rubble.Length;i++){var f=rubble[i];f.sharedMesh=pieces[i%4];Object.DestroyImmediate(f.GetComponent<BoxCollider>());var c=f.gameObject.AddComponent<MeshCollider>();c.sharedMesh=f.sharedMesh;c.convex=true;}
  Save();var result=new{gradeTriangles=ids.Count/3,continuousUnderExistingRoadEdges=true,restoredUnrelatedNorthernShoulders=restored,chippedFragments=rubble.Length,vertexBake="White sky access and unoccluded light on new grade; shipping terrain material unchanged"};Write("refine.json",result);return result;
 }
 static Mesh ChippedStone(int seed){
  var r=new System.Random(291129+seed);var ps=new List<Vector3>();
  // A bevelled cuboid with irregular corner offsets; every face has its own
  // normals/UVs so exposed fractures read as actual broken masonry.
  Vector3[] a={new Vector3(-.5f,-.5f,-.5f),new Vector3(.5f,-.5f,-.5f),new Vector3(.5f,.5f,-.5f),new Vector3(-.5f,.5f,-.5f),new Vector3(-.5f,-.5f,.5f),new Vector3(.5f,-.5f,.5f),new Vector3(.5f,.5f,.5f),new Vector3(-.5f,.5f,.5f)};
  for(int i=0;i<a.Length;i++)a[i]+=new Vector3((float)r.NextDouble()*.13f-.065f,(float)r.NextDouble()*.07f-.035f,(float)r.NextDouble()*.13f-.065f);
  int[][] faces={new[]{0,3,2,1},new[]{5,6,7,4},new[]{4,7,3,0},new[]{1,2,6,5},new[]{3,7,6,2},new[]{4,0,1,5}};var uv=new List<Vector2>();var ids=new List<int>();
  foreach(var f in faces){var center=(a[f[0]]+a[f[1]]+a[f[2]]+a[f[3]])/4;int n=ps.Count;
   for(int i=0;i<4;i++){ps.Add(a[f[i]]);uv.Add(new Vector2(i==1||i==2?1:0,i>=2?1:0));}ps.Add(center+Vector3.up*((float)r.NextDouble()*.05f));uv.Add(new Vector2(.5f,.5f));
   for(int i=0;i<4;i++)ids.AddRange(new[]{n+i,n+(i+1)%4,n+4});
  }
  var m=new Mesh();m.SetVertices(ps);m.SetUVs(0,uv);m.SetTriangles(ids,0);m.RecalculateNormals();m.RecalculateTangents();return m;
 }
 static object Verify(){
  Physics.SyncTransforms();var errors=new List<string>();int floorRays=0,poses=0;
  var grade=Need(Root+"/Continuous terrain to arrival apron").GetComponent<MeshCollider>();
  // Whole replacement coverage, including partially covered Works/Freight
  // cells, must have a real supporting triangle on the same rendered mesh.
  for(float z=-41.875f;z<38;z+=.25f)for(float x=58.125f;x<104;x+=.25f){if(x<98&&z>=-28&&z<32)continue;floorRays++;if(!grade.Raycast(new Ray(new Vector3(x,60,z),Vector3.down),out var hit,100))errors.Add("Grade hole "+x+","+z);}
  for(float z=-1.5f;z<=1.5f;z+=.5f)for(float x=95;x<=102.25f;x+=.25f){
   if(!Physics.Raycast(new Vector3(x,10,z),Vector3.down,out var h,20,~(1<<8),QueryTriggerInteraction.Ignore)){errors.Add("Exit unsupported "+x+","+z);continue;}
   if(h.normal.y<.9f)errors.Add("Exit slope too steep "+x+","+z);poses++;
   var overlaps=Physics.OverlapBox(h.point+Vector3.up*1.05f,new Vector3(1.7f,.45f,.83f),Quaternion.identity,~(1<<8),QueryTriggerInteraction.Ignore).Where(c=>!c.isTrigger&&!PathOf(c.transform).Contains("Karaveen vehicle")&&c!=grade).ToArray();
   if(overlaps.Length>0)errors.Add("Exit obstacle "+x+","+z+": "+string.Join(";",overlaps.Select(c=>PathOf(c.transform))));
  }
  var retired=Need("Ward Karaveen arrival yard (20261128)").GetComponentsInChildren<Collider>(true).Where(c=>c.name.StartsWith("External shoulder support "));if(retired.Any(c=>c.enabled))errors.Add("Old invisible shoulder boxes remain");
  var north=Need("Ward district natural shoulders (20261128)/BasinExpanse_N0_0 shoulder 1").GetComponent<MeshCollider>();if(north.bounds.max.x>58.01f)errors.Add("Unrelated northern shoulder not preserved");
  foreach(var c in Object.FindObjectsByType<StaticRenderChunks>())if(c.editingSources||c.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(c))errors.Add("Stale original render chunks");
  var report=new{passed=errors.Count==0,floorRays,vehicleEnvelopePoses=poses,errors};Write("verify.json",report);if(errors.Count>0)throw new Exception(string.Join(";",errors.Take(20)));return report;
 }

 static object Finish(){
  var root=Need(Root+"/Fractured ends and fallen masonry");int moved=0;
  foreach(var f in root.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Fallen ashlar "))){var a=f.name.Split(' ');int side=int.Parse(a[2]);int i=int.Parse(a[3]);if(i%3!=0)continue;float end=side==0?-28:32;var p=f.transform.position;p.z=end+(side==0?1:-1)*(.25f+(i%7)*.18f);p.y=.016f+f.transform.localScale.y*.5f;f.transform.position=p;moved++;}
  Save();return new{rubbleAcrossBrokenEnd=moved};
 }
 static object Inherited(){WardKaraveen20261128.VerifyLive();foreach(var z in new[]{"Freight","Works","Growers"})WardDistrictExpansion20261128.VerifyLive(z);return "Karaveen and three districts verify";}
 static float BrokenHeight(float z,bool south){float d=south?-28-z:z-32;int course=Mathf.FloorToInt(d/.65f);float chip=(course%3==0?-.12f:course%3==1?.16f:0);return Mathf.Clamp(.2f+d*.88f+chip,.15f,3.1f);}
 static Mesh BrokenCourses(Mesh source,Transform tr,bool south,out int islands){
  var positions=source.vertices;var parent=Enumerable.Range(0,positions.Length).ToArray();
  int Find(int i){while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}return i;}
  void Union(int a,int b){a=Find(a);b=Find(b);if(a!=b)parent[b]=a;}
  var spatial=new Dictionary<Vector3Int,int>();for(int i=0;i<positions.Length;i++){var p=positions[i];var key=new Vector3Int(Mathf.RoundToInt(p.x*10000),Mathf.RoundToInt(p.y*10000),Mathf.RoundToInt(p.z*10000));if(spatial.TryGetValue(key,out int j))Union(i,j);else spatial[key]=i;}
  for(int sub=0;sub<source.subMeshCount;sub++){var t=source.GetTriangles(sub);for(int i=0;i<t.Length;i+=3){Union(t[i],t[i+1]);Union(t[i],t[i+2]);}}
  var bounds=new Dictionary<int,Bounds>();for(int i=0;i<positions.Length;i++){int key=Find(i);var w=tr.TransformPoint(positions[i]);if(bounds.TryGetValue(key,out var b)){b.Encapsulate(w);bounds[key]=b;}else bounds[key]=new Bounds(w,Vector3.zero);}
  islands=bounds.Count;var copy=Object.Instantiate(source);copy.name=source.name+" broken courses";
  for(int sub=0;sub<copy.subMeshCount;sub++){var ids=source.GetTriangles(sub);var output=new List<int>();for(int i=0;i<ids.Length;i+=3){var b=bounds[Find(ids[i])];
    // Small disconnected islands are individual stones: retain the whole
    // fractured course instead of slicing every brick along one perfect plane.
    var c=b.center;bool retain=b.size.z>1.6f||b.size.y>1.4f?b.max.y<=Mathf.Min(BrokenHeight(b.min.z,south),BrokenHeight(b.max.z,south)):c.y<=BrokenHeight(c.z,south);
    if(retain){output.Add(ids[i]);output.Add(ids[i+1]);output.Add(ids[i+2]);}
   }copy.SetTriangles(output,sub);}
  copy.RecalculateBounds();return copy;
 }
 static Mesh SteppedCore(bool south){
  var root=new GameObject("temporary core source");var mesh=root.AddComponent<MeshFilter>();var primitive=GameObject.CreatePrimitive(PrimitiveType.Cube);var cube=primitive.GetComponent<MeshFilter>().sharedMesh;
  var pieces=new List<CombineInstance>();float z0=south?-45:32,z1=south?-28:45;
  for(float z=z0;z<z1-.001f;z+=.4f){float end=Mathf.Min(z+.4f,z1);float height=Mathf.Clamp(Mathf.Floor((BrokenHeight((z+end)*.5f,south)+.2f)/.4f)*.4f-.08f,.08f,2.96f);
   pieces.Add(new CombineInstance{mesh=cube,transform=Matrix4x4.TRS(new Vector3(59,(height-.2f)*.5f,(z+end)*.5f),Quaternion.identity,new Vector3(1.88f,height+.2f,end-z+.001f))});}
  var result=new Mesh();result.CombineMeshes(pieces.ToArray(),true,true);Object.DestroyImmediate(primitive);Object.DestroyImmediate(root);return result;
 }
 static object ArtFinish(){
  var rec=Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Evidence+"recovery.json"));int changed=0,totalIslands=0;
  foreach(var row in rec["meshes"].Where(j=>((string)j["path"]).StartsWith("Ward perimeter walls/Strip wall/"))){
   var f=Need((string)row["path"]).GetComponent<MeshFilter>();var source=Original(row);var oldSurface=new Surface(f,source);bool south=oldSurface.vertices.Average(v=>v.z)<0;
   var mesh=BrokenCourses(source,f.transform,south,out int count);totalIslands+=count;f.sharedMesh=StoreMesh(mesh,"Broken_course_"+changed++);Record(f);
  }
  var wall=Need(Root+"/Fractured ends and fallen masonry");int cores=0;
  foreach(var f in wall.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.Contains("solid fractured core"))){var mesh=StoreMesh(SteppedCore(f.name.StartsWith("South")),"Stepped_core_"+cores++);f.sharedMesh=mesh;var c=f.GetComponent<MeshCollider>();c.sharedMesh=null;c.sharedMesh=mesh;}
  var terrain=new List<Surface>();foreach(var row in rec["meshes"].Where(j=>((string)j["path"]).StartsWith("Basin expanse/"))){var f=Need((string)row["path"]).GetComponent<MeshFilter>();terrain.Add(new Surface(f,Original(row)));}
  var floorFilters=Object.FindObjectsByType<MeshFilter>().Where(f=>f.sharedMesh&&f.GetComponent<Renderer>()&&(f.name=="Paving"||PathOf(f.transform).Contains("/Finished architecture/")&&(PathOf(f.transform).Contains("FreightApron_LOD0/")||PathOf(f.transform).Contains("WorksRoads_LOD0/")))).ToArray();
  var floors=floorFilters.Select(f=>new Surface(f)).ToArray();var ts=terrain.ToArray();var vs=new List<Vector3>();var uv=new List<Vector2>();var ids=new List<int>();
  float Grade(float x,float z){
   var on=Height(floors,x,z);if(on.HasValue)return on.Value-.02f;
   float d=Mathf.Max(0,x-98,-28-z,z-32);float original=Height(ts,x,z)??.016f;float baseY=Mathf.Lerp(.016f,original,Mathf.SmoothStep(0,1,Mathf.Clamp01(d/6)));
   float nearest=4.01f,fy=baseY;
   foreach(var floor in floors){if(x<floor.bounds.min.x-4||x>floor.bounds.max.x+4||z<floor.bounds.min.z-4||z>floor.bounds.max.z+4)continue;
    for(int i=0;i<floor.triangles.Length;i+=3){var a=floor.vertices[floor.triangles[i]];var b=floor.vertices[floor.triangles[i+1]];var c=floor.vertices[floor.triangles[i+2]];if(Vector3.Cross(b-a,c-a).y<.000001f)continue;
     foreach(var edge in new[]{(a,b),(b,c),(c,a)}){var p=new Vector2(x,z);var a2=new Vector2(edge.Item1.x,edge.Item1.z);var delta=new Vector2(edge.Item2.x-edge.Item1.x,edge.Item2.z-edge.Item1.z);float t=delta.sqrMagnitude<1e-10f?0:Mathf.Clamp01(Vector2.Dot(p-a2,delta)/delta.sqrMagnitude);float distance=Vector2.Distance(p,a2+delta*t);
      if(distance<nearest){nearest=distance;fy=Mathf.Lerp(edge.Item1.y,edge.Item2.y,t)-.02f;}
     }
    }
   }
   float boundary=Mathf.Min(x-58,104-x,z+42,38-z);float influence=(1-Mathf.SmoothStep(0,1,Mathf.Clamp01(nearest/4)))*Mathf.SmoothStep(0,1,Mathf.Clamp01(boundary/1.5f));
   return Mathf.Lerp(baseY,fy,influence);
  }
  for(float z=-42;z<38;z+=.5f)for(float x=58;x<104;x+=.5f){if(x<98&&z>=-28&&z<32)continue;int n=vs.Count;
   foreach(var p in new[]{new Vector2(x,z),new Vector2(x,z+.5f),new Vector2(x+.5f,z+.5f),new Vector2(x+.5f,z)}){vs.Add(new Vector3(p.x,Grade(p.x,p.y),p.y));uv.Add(p*.25f);}ids.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});}
  var grade=new Mesh();grade.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;grade.SetVertices(vs);grade.SetUVs(0,uv);grade.SetTriangles(ids,0);grade.SetColors(Enumerable.Repeat(Color.white,vs.Count).ToList());grade.RecalculateNormals();grade.RecalculateTangents();
  var g=Need(Root+"/Continuous terrain to arrival apron");var gm=StoreMesh(grade,"Road_and_city_blended_perimeter");g.GetComponent<MeshFilter>().sharedMesh=gm;g.GetComponent<MeshCollider>().sharedMesh=gm;
  var outer=new[]{new Vector2(58,-42),new Vector2(104,-42),new Vector2(104,38),new Vector2(58,38)};int cuts=0,shoulders=0;
  foreach(var row in rec["meshes"].Where(j=>((string)j["path"]).StartsWith("Basin expanse/"))){var f=Need((string)row["path"]).GetComponent<MeshFilter>();var m=WardDistrictTerrain20261128.Outside(Original(row),f.transform,outer);f.sharedMesh=StoreMesh(m,"Basin_roadblend_"+cuts++);Record(f);
   foreach(var c in Need("Ward district natural shoulders (20261128)").GetComponentsInChildren<MeshCollider>().Where(c=>c.name.StartsWith(f.name+" shoulder ")&&c.bounds.max.x>58.01f)){
    var sm=WardDistrictTerrain20261128.InsideRect(m,f.transform,Rect.MinMaxRect(58,-96,174,108));c.sharedMesh=StoreMesh(sm,"Shoulder_roadblend_"+shoulders++);Record(c);
   }
  }
  Save();var report=new{brokenCourseMeshes=changed,sourceIslands=totalIslands,steppedCores=cores,gradeTriangles=ids.Count/3,gradeBounds=new[]{58,-42,104,38},nearestFloorBlendMetres=4,basinDerivatives=cuts,shoulderDerivatives=shoulders,reason="Native art review rejected the smooth wedge and abrupt adjacent road/city edges"};Write("art-finish.json",report);return report;
 }

 public static void FinalBuild(){
  EditorSceneManager.OpenScene(Scene);var rec=Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Evidence+"recovery.json"));int fragments=0;
  foreach(var row in rec["meshes"].Where(j=>((string)j["path"]).StartsWith("Ward perimeter walls/Strip wall/"))){var f=Need((string)row["path"]).GetComponent<MeshFilter>();var original=Original(row);bool south=original.vertices.Select(f.transform.TransformPoint).Average(v=>v.z)<0;var m=BrokenCourses(original,f.transform,south,out int islands);m.name=f.sharedMesh.name;EditorUtility.CopySerialized(m,f.sharedMesh);EditorUtility.SetDirty(f.sharedMesh);fragments++;}
  Save();Write("whole-fragments.json",new{meshes=fragments,scope="Whole damaged courses and coping pieces; no long triangular leftover caps"});Build();
 }
 public static void Build(){EditorSceneManager.OpenScene(Scene);Debug.Log("[KaraveenRepair] reopened "+JsonConvert.SerializeObject(Verify()));Debug.Log("[KaraveenRepair] inherited "+JsonConvert.SerializeObject(Inherited()));LinuxBuild.Development();}
 public static void RunBatch(){int rc=0;try{EditorSceneManager.OpenScene(Scene);var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,"--steps");foreach(var step in (i<0?"survey":a[i+1]).Split(',')){object result=step=="survey"?Survey("before"):step=="repair"?Repair():step=="refine"?Refine():step=="verify"?Verify():step=="finish"?Finish():step=="artfinish"?ArtFinish():step=="after"?Survey("after"):step=="inherited"?Inherited():throw new Exception(step);Debug.Log("[KaraveenRepair] "+step+" "+JsonConvert.SerializeObject(result));}}catch(Exception e){Debug.LogException(e);rc=1;}EditorApplication.Exit(rc);}
}}
