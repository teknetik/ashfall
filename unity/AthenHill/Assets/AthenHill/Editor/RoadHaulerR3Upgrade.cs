using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using AthenHill;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

// Staged for execution ONLY by the combined source owner with fresh scoped recovery.
// Does not reinstall vehicles, bake driver clips, move the world, tune physics or build/promote.
public static class RoadHaulerR3Upgrade
{
 const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
 const string R3Sha="7311e6bdd71ee0213fbb29baeeb1811c2f5179e66ea11472d678d90856a191d4";
 const string R2Sha="ae950ee4cfaafd028b57dbf1b60d463f9c6cb26ee164bc7103a0087bd3238ceb";
 static string Model=>RoadHaulerAuthor20261129.Art+"/Models/RoadHauler02.glb";
 static string Out=>Environment.GetEnvironmentVariable("RH_R3_REVIEW")??throw new InvalidOperationException("Set RH_R3_REVIEW to a fresh absolute evidence directory");
 static string Hash(string path){using(var s=File.OpenRead(path))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(s)).Replace("-","").ToLowerInvariant();}
 static void Check(bool ok,string message){if(!ok)throw new InvalidOperationException(message);}
 static void Write(string name,object value)=>File.WriteAllText(Path.Combine(Out,name),JsonConvert.SerializeObject(value,Formatting.Indented));
 static YardMuleVehicle Hauler()=>Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).Single(v=>v.vehicleId=="road_hauler_02");
 static string Id(Object o)=>o?GlobalObjectId.GetGlobalObjectIdSlow(o).ToString():"null";
 static JToken Serialized(Object o)
 {
  // Resolve serialized object-reference leaves by property path, avoiding transient IDs.
  var token=JToken.Parse(EditorJsonUtility.ToJson(o));var so=new SerializedObject(o);var it=so.GetIterator();
  while(it.Next(true))if(it.propertyType==SerializedPropertyType.ObjectReference)
  {
   string path=it.propertyPath.Replace(".Array.data[","[");var leaf=token.SelectToken(path);
   if(leaf!=null)leaf.Replace(new JValue(Id(it.objectReferenceValue)));
  }
  // Editor JSON also includes native prefab bookkeeping absent from SerializedObject's iterator.
  // Its legacy instanceID leaves require the matching legacy resolver. Unity6000.6 retains that
  // method but marks direct C# calls obsolete(error); reflection is isolated to this Editor check.
  // Nonzero IDs must resolve to persistent/scene GlobalObjectIds, or the snapshot fails closed.
  string normalized=Regex.Replace(token.ToString(),@"\{\s*""instanceID""\s*:\s*(-?\d+)\s*\}",m=>
  {
   int id=int.Parse(m.Groups[1].Value);if(id==0)return JsonConvert.SerializeObject("null");
   var resolver=typeof(EditorUtility).GetMethod("InstanceIDToObject",new[]{typeof(int)});
   Check(resolver!=null,"Unity legacy serialized-ID resolver unavailable");
   var resolved=resolver.Invoke(null,new object[]{id}) as Object;
   if(!resolved){Write("unresolved-native-reference.json",new{owner=o.name,id,raw=token});throw new InvalidOperationException("Nonzero native serialized ID unresolved:"+id+" in "+o.name);}
   var global=GlobalObjectId.GetGlobalObjectIdSlow(resolved);
   Check(global.identifierType!=0,"Native serialized reference has no durable ID:"+resolved.name);
   return JsonConvert.SerializeObject(global.ToString());
  });
  Check(!Regex.IsMatch(normalized,@"""instanceID""\s*:"),"Unresolved transient reference in "+o.name);
  return JToken.Parse(normalized);
 }
 static JObject Contract(YardMuleVehicle h)
 {
  var objects=new Dictionary<string,Object>();
  foreach(var t in GameObject.Find(RoadHaulerAuthor20261129.RootName).GetComponentsInChildren<Transform>(true))
  {
   objects.Add(Id(t.gameObject),t.gameObject);
   foreach(var c in t.GetComponents<Component>())
   {
    Check(c,"Missing component at "+t.name);
    if(c is MeshFilter||c is Renderer)continue; // R3 intentionally changes mesh/material data only.
    objects.Add(Id(c),c);
   }
  }
  Check(h.driverPose,"Missing calibrated driver pose");objects[Id(h.driverPose)]=h.driverPose;
  var state=new JObject();foreach(var pair in objects.OrderBy(p=>p.Key))state[pair.Key]=new JObject{{"name",pair.Value.name},{"type",pair.Value.GetType().FullName},{"serialized",Serialized(pair.Value)}};
  var clips=new JObject();foreach(var c in new[]{h.driverPose.enterClip,h.driverPose.seatedClip,h.driverPose.exitClip,h.driverPose.rightExitClip})
  {Check(c,"Missing calibrated clip");string path=AssetDatabase.GetAssetPath(c);clips[Id(c)]=new JObject{{"path",path},{"sha256",Hash(path)}};}
  return new JObject{{"objects",state},{"clips",clips},{"prefabGuid",AssetDatabase.AssetPathToGUID(RoadHaulerRuntimeAssets.PrefabPath)},{"modelGuid",AssetDatabase.AssetPathToGUID(Model)}};
 }
 static void Equal(JToken before,JToken after,string label)
 {if(!JToken.DeepEquals(before,after)){Write("contract-drift.json",new{label,before,after});throw new InvalidOperationException(label+" drift; no scene save permitted. Review contract-drift.json and scoped recovery.");}}
 static void ImportedFinish()
 {
  var source=AssetDatabase.LoadAllAssetsAtPath(Model);var mats=source.OfType<Material>().ToArray();
  Check(mats.Length==28,"R3 expected28 imported materials");Check(source.OfType<Texture2D>().Count()==48,"R3 expected48 embedded textures");
  Check(mats.Count(m=>m.name.StartsWith("RH_R3_",StringComparison.Ordinal))==12,"R3 expected12 paint variants");
  var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(RoadHaulerRuntimeAssets.PrefabPath);Check(prefab,"Missing native prefab");
  var used=prefab.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials).Distinct().ToArray();Check(used.All(m=>m&&m.shader),"Missing material/shader");
  foreach(var original in mats)
  {
   // glTFast may normalize subasset names; match prefix plus native suffix, with one unique result.
   var native=used.Where(m=>m.name==original.name||m.name.StartsWith(original.name+"_",StringComparison.Ordinal)).ToArray();
   Check(native.Length==1,"Expected one native material for "+original.name+", got"+native.Length);
   Check(native[0].shader==original.shader,"Shader changed for "+original.name);
   Check(native[0].renderQueue==original.renderQueue,"Render queue changed for "+original.name);
   foreach(string property in original.GetTexturePropertyNames())
   {
    var src=original.GetTexture(property);var dst=native[0].GetTexture(property);Check((bool)src==(bool)dst,"Missing native texture "+original.name+"/"+property);
    if(src){Check(src.width==dst.width&&src.height==dst.height,"Texture dimensions changed");Check(!AssetDatabase.GetAssetPath(dst).EndsWith(".glb",StringComparison.OrdinalIgnoreCase),"Native texture still references GLB");}
   }
  }
  var glass=used.Single(m=>m.name=="RH_glass"||m.name.StartsWith("RH_glass_",StringComparison.Ordinal));
  Check(glass.HasProperty("baseColorFactor")&&Mathf.Abs(glass.GetColor("baseColorFactor").a-.55f)<.0001f,"R3 glass alpha differs from.55");
  Check(glass.HasProperty("roughnessFactor")&&Mathf.Abs(glass.GetFloat("roughnessFactor")-.23f)<.0001f,"R3 glass roughness differs from.23");
  Check(glass.renderQueue>=3000&&glass.GetTag("RenderType",false)=="Transparent","Glass not transparent");
  Check(glass.IsKeywordEnabled("_SURFACE_TYPE_TRANSPARENT")&&glass.HasProperty("_ZWrite")&&glass.GetFloat("_ZWrite")==0,"Glass transparency/depth state invalid");
  Check(!AssetDatabase.GetDependencies(RoadHaulerRuntimeAssets.PrefabPath,true).Contains(Model),"Native prefab retains GLB dependency");
  Check(!prefab.GetComponentsInChildren<Animation>(true).Any()&&!prefab.GetComponentsInChildren<Animator>(true).Any(),"Portable demo animation leaked into native prefab");
  int triangles=prefab.GetComponentsInChildren<MeshFilter>(true).Sum(f=>f.sharedMesh.triangles.Length/3);Check(triangles==198128,"Unexpected R3 native triangle count:"+triangles);
  Write("materials.json",new{passed=true,triangles,textures=48,materials=used.Select(m=>new{m.name,shader=m.shader.name,m.renderQueue}).ToArray(),glassAlpha=glass.GetColor("baseColorFactor").a,glassRoughness=glass.GetFloat("roughnessFactor"),scope="Imported render state only; quarterlight visibility/driver fit/day-night lighting require native review"});
 }
 static void ActualMeshBounds(YardMuleVehicle h)
 {
  var lo=new Vector3(float.PositiveInfinity,float.PositiveInfinity,float.PositiveInfinity);var hi=-lo;int vertices=0;
  foreach(var f in h.GetComponentsInChildren<MeshFilter>(true))
  {
   Check(f.sharedMesh&&f.sharedMesh.isReadable,"Editor mesh must be readable for exact R3 bounds:"+f.name);
   foreach(var v in f.sharedMesh.vertices)
   {var p=h.transform.InverseTransformPoint(f.transform.TransformPoint(v));lo=Vector3.Min(lo,p);hi=Vector3.Max(hi,p);vertices++;}
  }
  var centre=h.bodyQueryCentre;var half=h.bodyQueryHalfSize;const float tolerance=.002f;
  bool passed=vertices>0&&hi.y<=centre.y+half.y+tolerance&&lo.x>=centre.x-half.x-tolerance&&hi.x<=centre.x+half.x+tolerance&&lo.z>=centre.z-half.z-tolerance&&hi.z<=centre.z+half.z+tolerance;
  Write("mesh-bounds.json",new{passed,vertices,minimum=new[]{lo.x,lo.y,lo.z},maximum=new[]{hi.x,hi.y,hi.z},queryCentre=new[]{centre.x,centre.y,centre.z},queryHalf=new[]{half.x,half.y,half.z},tolerance,scope="Exact imported mesh vertices in vehicle-local coordinates; upper/side/long envelope only. Tyres and underbody floor support require separate route/native queries."});
  Check(passed,"Actual R3 mesh upper/side/long bounds exceed the serialized physical query envelope");
 }
 static void Guard()
 {
  Check(!EditorApplication.isPlaying,"Exit Play");Check(Path.IsPathRooted(Out),"Evidence path must be absolute");Directory.CreateDirectory(Out);
  Check(Environment.GetEnvironmentVariable("RH_R3_APPLY")==R3Sha,"Explicit combined-owner R3 opt-in required");
 }
 public static void ApplyBatch()
 {
  int code=0;try
  {
   Guard();Check(!File.Exists(Path.Combine(Out,"before.json")),"Fresh evidence directory required; do not overwrite an attempt");
   EditorSceneManager.OpenScene(Scene,OpenSceneMode.Single);Check(!EditorSceneManager.GetActiveScene().isDirty,"Current saved scene must be clean");
   var h=Hauler();var before=Contract(h);Write("before.json",before);
   var roof=h.GetComponentsInChildren<BoxCollider>(true).Single(c=>c.name=="Cab roof");
   Check(h.bodyQueryCentre==new Vector3(0,1.94f,0)&&h.bodyQueryHalfSize==new Vector3(1.60f,1.55f,4.72f)&&h.snapshotBodyHalfSize==new Vector3(1.72f,1.55f,4.72f),"Unexpected pre-R3 query contract");
   Check(roof.center==Vector3.zero&&roof.transform.localPosition==new Vector3(0,3.40f,2.23f)&&roof.size==new Vector3(2.50f,.12f,2.18f),"Unexpected pre-R3 roof collider");
   string r3=Path.Combine(RoadHaulerAuthor20261129.Programme,"r3/export/road-hauler-r3.glb");Check(Hash(r3)==R3Sha&&Hash(Model)==R2Sha,"R2/R3 source hash mismatch");
   string meta=Hash(Model+".meta");EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   File.Copy(r3,Model,true);AssetDatabase.ImportAsset(Model,ImportAssetOptions.ForceSynchronousImport);
   var importer=AssetImporter.GetAtPath(Model);Check(importer,"Missing GLB importer");var so=new SerializedObject(importer);
   var method=so.FindProperty("importSettings.animationMethod");Check(method!=null,"Missing animation importer setting");int legacy=Array.IndexOf(method.enumNames,"Legacy");Check(legacy>=0,"Missing Legacy mode");method.enumValueIndex=legacy;
   so.FindProperty("importSettings.texturesReadable").boolValue=true;so.FindProperty("importSettings.generateMipMaps").boolValue=true;so.ApplyModifiedPropertiesWithoutUndo();importer.SaveAndReimport();
   RoadHaulerRuntimeAssets.Prepare(Model);Check(Hash(Model+".meta")==meta,"GLB meta changed");ImportedFinish();
   EditorSceneManager.OpenScene(Scene,OpenSceneMode.Single);h=Hauler();Equal(before,Contract(h),"Reopened mechanics/pose/clip/GUID contract");
   h.bodyQueryCentre=new Vector3(0,1.965f,0);h.bodyQueryHalfSize=new Vector3(1.60f,1.575f,4.72f);h.snapshotBodyHalfSize=new Vector3(1.72f,1.575f,4.72f);
   roof=h.GetComponentsInChildren<BoxCollider>(true).Single(c=>c.name=="Cab roof");roof.transform.localPosition=new Vector3(0,3.43f,2.23f);roof.size=new Vector3(2.50f,.18f,2.18f);
   foreach(var o in new Object[]{h,roof,roof.transform}){EditorUtility.SetDirty(o);if(PrefabUtility.IsPartOfPrefabInstance(o))PrefabUtility.RecordPrefabInstancePropertyModifications(o);}
   var expected=Contract(h);Write("expected-after.json",expected);var reference=JObject.FromObject(RoadHaulerAuthor20261129.Verify());Check((bool?)reference["ok"]==true,"Existing reference verifier failed");
   AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());Check(EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene()),"Scene save failed");
   EditorSceneManager.OpenScene(Scene,OpenSceneMode.Single);Equal(expected,Contract(Hauler()),"Saved/reopened R3 contract");Write("apply.json",new{passed=true,r3Sha=R3Sha,scope="Scoped import and bindings only; owner must run patched route survey, population graph/floor export and native/build qualification"});
  }
  catch(Exception e){code=1;Debug.LogException(e);if(Directory.Exists(Out))Write("failed.json",new{passed=false,error=e.ToString(),note="No automatic rollback: combined owner has fresh scoped source recovery. Preserve attempt."});}
  EditorApplication.Exit(code);
 }
 public static void VerifyBatch()
 {
  int code=0;try{Guard();EditorSceneManager.OpenScene(Scene,OpenSceneMode.Single);Equal(JObject.Parse(File.ReadAllText(Path.Combine(Out,"expected-after.json"))),Contract(Hauler()),"Fresh-process R3 contract");ImportedFinish();ActualMeshBounds(Hauler());var v=JObject.FromObject(RoadHaulerAuthor20261129.Verify());Check((bool?)v["ok"]==true,"Existing reference verifier failed");var r=JObject.FromObject(RoadHaulerRouteSurvey.Run(Hauler()));Check((bool?)r["passed"]==true,"Fresh R3 route survey failed");Write("verify.json",new{passed=true,scope="Fresh-process imported bindings/materials/static route only; native driving remains separate"});}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
 }
}
