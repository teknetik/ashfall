using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
 public static class CombinedPeople20261130
 {
  const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
  const string Art="Assets/AthenHill/Art/WardPeople20261130";
  const string Prefabs="Assets/AthenHill/Prefabs/WardPeople20261130";
  const string Evidence="../evidence/combined_delivery/20261130";
  static string Root=>Path.GetFullPath(Path.Combine(Application.dataPath,"../../.."));
  sealed class Person {public string id,group;public float height;}
  sealed class Contract {public Person[] characters;}
  static Person[] People()=>JsonConvert.DeserializeObject<Contract>(File.ReadAllText(Path.Combine(Root,"art/ward_people_20261130/character-contract.json"))).characters;
  static WardNpcInstall.Spec[] Specs()=>People().Select(p=>new WardNpcInstall.Spec{key=p.id,title=p.id,height=p.height,idle="idle",talk="rest",record=Path.Combine(Root,"art/ward_people_20261130/runtime/")+Path.DirectorySeparatorChar,artRoot=Art,prefabPath=Prefabs+"/"+p.id+".prefab"}).ToArray();
  static void Write(string name,object value){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+"/"+name,JsonConvert.SerializeObject(value,Formatting.Indented));}
  static Transform Bone(Component actor,string name)=>actor.GetComponentsInChildren<Transform>(true).Single(t=>t.name==name);
  static void Legacy(string path)
  {
   AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
   var so=new SerializedObject(AssetImporter.GetAtPath(path));var p=so.FindProperty("importSettings.animationMethod");
   if(p==null)throw new Exception("Missing glTF animation settings "+path);
   int legacy=Array.IndexOf(p.enumNames,"Legacy");if(legacy<0)throw new Exception("No Legacy option");
   if(p.enumValueIndex!=legacy){p.enumValueIndex=legacy;so.ApplyModifiedPropertiesWithoutUndo();AssetImporter.GetAtPath(path).SaveAndReimport();}
  }
  static void Import()
  {
   Directory.CreateDirectory(Prefabs);AssetDatabase.Refresh();var specs=Specs();var report=WardNpcInstall.Import(specs);
   foreach(var s in specs)
   {
    var target=s.Folder+"/Source/walk.glb";File.Copy(s.record+s.key+"/anim_only/walk.glb",target,true);AssetDatabase.Refresh();Legacy(target);
   }
   Write("people-import.json",report);
  }
  static void Build()
  {
   var specs=Specs();var baseReport=WardNpcInstall.BuildPrefabs(specs);var report=new List<object>();
   foreach(var s in specs)
   {
    var root=PrefabUtility.LoadPrefabContents(s.Prefab);
    try
    {
     var actor=root.GetComponent<ActorAnimation>();var host=actor.animationSource.gameObject;
     var source=AssetDatabase.LoadAllAssetsAtPath(s.Folder+"/Source/walk.glb").OfType<AnimationClip>().Single(c=>c.legacy);
     if(AnimationUtility.GetCurveBindings(source).Any(b=>b.path.Length>0&&!host.transform.Find(b.path)))throw new Exception("Walk binding drift "+s.key);
     var skin=root.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single(r=>r.name=="char1");var path=s.Folder+"/Clips/"+s.key+"_walk.anim";
     var derived=WardWalkerInstall.DeriveWalk(source,path,host,skin,root.transform,Bone(actor,"Hips"),out float rootSpeed);
     var walk=AssetDatabase.LoadAssetAtPath<AnimationClip>(path);var stride=WardWalkerInstall.StrideSpeed(walk,host,root.transform);
     if(stride.speed<.4f||stride.speed>2.3f)throw new Exception("Invalid stride "+s.key+" "+stride.speed);
     actor.walk=actor.run=walk;actor.walkStrideSpeed=actor.runStrideSpeed=stride.speed;
     actor.animationSource.cullingType=AnimationCullingType.AlwaysAnimate;
     AnimationUtility.SetAnimationClips(actor.animationSource,new[]{actor.idle,actor.talk,walk});
     foreach(var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))r.localBounds=WardNpcInstall.PoseBounds(r,host,new[]{actor.idle,actor.talk,walk});
     actor.idle.SampleAnimation(host,0);PrefabUtility.SaveAsPrefabAsset(root,s.Prefab);
     report.Add(new{s.key,derived,stride=stride.info,rootSpeed});
    }
    finally{PrefabUtility.UnloadPrefabContents(root);}
   }
   AssetDatabase.SaveAssets();Write("people-prefabs.json",new{baseReport,walks=report});
  }
  static readonly int[] Slots={1000,1003,1006,1009,1012,1015,1018,1021,1024,1026};
  static void Install()
  {
   EditorSceneManager.OpenScene(Scene);var roster=Object.FindAnyObjectByType<WardPopulationRoster>();
   if(!roster||roster.targetPopulation!=50||roster.residents.Length!=29)throw new Exception("Population contract changed");
   var specs=Specs();var report=new List<object>();
   for(int i=0;i<specs.Length;i++)
   {
    var s=specs[i];var r=roster.residents.Single(a=>a.identity==Slots[i]);if(r.child)throw new Exception("Refusing child replacement");
    if(r.actor&&PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(r.actor.gameObject)==s.Prefab)continue;
    var beforePosition=r.transform.position;var beforeRotation=r.transform.rotation;var beforeNetwork=r.networkAsset;var beforeZone=r.homeZone;
    var unknown=r.GetComponents<MonoBehaviour>().Where(b=>!(b is ResidentRoutine)&&!(b is ActorAnimation)&&!(b is ActorLookAt)&&!(b is ArmPoseCorrector)&&!(b is ArmPoseFingerPass)).ToArray();
    if(unknown.Length>0)throw new Exception("Unrecognized resident-root component "+r.name+": "+string.Join(",",unknown.Select(b=>b.GetType().Name)));
    if(PrefabUtility.IsAnyPrefabInstanceRoot(r.gameObject))PrefabUtility.UnpackPrefabInstance(r.gameObject,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
    foreach(var b in r.GetComponents<ActorLookAt>())Object.DestroyImmediate(b);
    // These components reference the removed template's bones. The replacement
    // brings its own authored rig and clips; no resident navigation is removed.
    var retiredRigComponents=r.GetComponents<ArmPoseCorrector>().Select(b=>b.GetType().Name).Concat(r.GetComponents<ArmPoseFingerPass>().Select(b=>b.GetType().Name)).ToArray();
    foreach(var b in r.GetComponents<ArmPoseFingerPass>())Object.DestroyImmediate(b);
    foreach(var b in r.GetComponents<ArmPoseCorrector>())Object.DestroyImmediate(b);
    foreach(var b in r.GetComponents<ActorAnimation>())Object.DestroyImmediate(b);
    foreach(var child in r.transform.Cast<Transform>().ToArray())Object.DestroyImmediate(child.gameObject);
    var appearance=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(s.Prefab),r.transform);
    appearance.transform.localPosition=Vector3.zero;appearance.transform.localRotation=Quaternion.identity;appearance.transform.localScale=Vector3.one;
    r.actor=appearance.GetComponent<ActorAnimation>();r.height=s.height;r.speed=r.actor.walkStrideSpeed;
    var capsule=r.GetComponent<CapsuleCollider>();if(!capsule||!capsule.isTrigger)throw new Exception("Resident trigger changed");
    capsule.height=r.height;capsule.center=Vector3.up*r.height*.5f;
    var review=new GameObject("cam_crowd_"+s.key);review.transform.SetParent(r.transform,false);
    review.transform.localPosition=new Vector3(1.8f,s.height*.75f,2.6f);review.transform.localRotation=Quaternion.LookRotation(new Vector3(0,s.height*.6f,0)-review.transform.localPosition);
    var camera=review.AddComponent<Camera>();camera.enabled=false;camera.fieldOfView=40;camera.nearClipPlane=.05f;camera.farClipPlane=300;
    if(r.transform.position!=beforePosition||r.transform.rotation!=beforeRotation||r.networkAsset!=beforeNetwork||r.homeZone!=beforeZone)throw new Exception("Resident identity/route/pose drift");
    EditorUtility.SetDirty(r);EditorUtility.SetDirty(capsule);report.Add(new{r.identity,r.homeZone,appearance=s.key,height=s.height,r.speed,retiredRigComponents});
   }
   EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();AssetDatabase.SaveAssets();Write("people-assignment.json",report);
  }
  static object Gait(ResidentRoutine r)
  {
   var clone=Object.Instantiate(r.gameObject);
   try
   {
    clone.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);var actor=clone.GetComponent<ResidentRoutine>().actor;
    if(!actor||!actor.animationSource||actor.walk==actor.idle||actor.animationSource.cullingType!=AnimationCullingType.AlwaysAnimate)throw new Exception("Missing active walk "+r.name);
    var left=Bone(actor,"LeftFoot");var right=Bone(actor,"RightFoot");var a=new List<Vector3>();var b=new List<Vector3>();
    for(int i=0;i<24;i++){actor.walk.SampleAnimation(actor.animationSource.gameObject,actor.walk.length*i/24f);a.Add(actor.transform.InverseTransformPoint(left.position));b.Add(actor.transform.InverseTransformPoint(right.position));}
    float Span(List<Vector3> points)=>points.Max(p=>points.Max(q=>Vector3.Distance(p,q)));
    float l=Span(a),rr=Span(b);if(l<.12f||rr<.12f)throw new Exception("Inadequate foot motion "+r.name+" "+l+"/"+rr);
    return new{r.identity,leftFootSweep=l,rightFootSweep=rr};
   }
   finally{Object.DestroyImmediate(clone);}
  }
  static void Verify()
  {
   EditorSceneManager.OpenScene(Scene);var roster=Object.FindAnyObjectByType<WardPopulationRoster>();
   if(!roster||roster.targetPopulation!=50||roster.residents.Length!=29||PopulationTrial.WardPeople().Length!=50)throw new Exception("Saved population changed");
   var specs=Specs();var report=new List<object>();
   foreach(var r in roster.residents)
   {
    foreach(var skin in r.GetComponentsInChildren<SkinnedMeshRenderer>(true))if(!skin.sharedMesh||skin.bones.Any(b=>!b)||skin.sharedMaterials.Any(m=>!m||!m.shader||m.shader.name.Contains("Error")))throw new Exception("Invalid saved visual "+r.name);
    int i=Array.IndexOf(Slots,r.identity);
    if(i>=0)
    {
     if(PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(r.actor.gameObject)!=specs[i].Prefab)throw new Exception("Wrong replacement prefab "+r.identity);
     var skins=r.actor.GetComponentsInChildren<SkinnedMeshRenderer>(true);if(skins.Length!=2||skins.Single(s=>s.name=="char1").sharedMesh.triangles.Length/3!=50000||skins.Single(s=>s.name=="char1_lod1").sharedMesh.triangles.Length/3!=7000)throw new Exception("Wrong LOD counts");
    }
    report.Add(Gait(r));
   }
   Write("people-reopened-verification.json",new{passed=true,population=50,appearances=10,residents=report});
  }
  public static void RunBatch()
  {
   var args=Environment.GetCommandLineArgs();int index=Array.IndexOf(args,"--steps");var steps=index<0?"import,prefabs,install,verify":args[index+1];
   foreach(var step in steps.Split(','))switch(step){case "import":Import();break;case "prefabs":Build();break;case "install":Install();break;case "verify":Verify();break;default:throw new ArgumentException(step);}
  }
 }
}
