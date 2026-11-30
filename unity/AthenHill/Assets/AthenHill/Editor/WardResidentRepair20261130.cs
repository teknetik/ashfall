using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;
namespace AthenHill.Editor
{
 /// Repairs only added residents. Original named NPCs, their rigs and source clips stay intact.
 public static class WardResidentRepair20261130
 {
  const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
  const string Folder="Assets/AthenHill/Art/ResidentLocomotion20261130";
  const string Evidence="../evidence/resident_repair/20261130";
  static Transform Bone(Component actor,string name)=>actor.GetComponentsInChildren<Transform>(true).First(t=>t.name==name);
  static int Depth(Transform t){int n=0;while(t.parent){n++;t=t.parent;}return n;}
  sealed class Bind
  {
   public Transform bone;
   public Quaternion rotation;
   public Vector3 position;
  }
  static Dictionary<string,Bind> BindPose(Transform host)
  {
   var result=new Dictionary<string,Bind>();
   foreach(var skin in host.GetComponentsInChildren<SkinnedMeshRenderer>(true))
    for(int i=0;i<skin.bones.Length;i++)
    {
     var bone=skin.bones[i];if(!bone||result.ContainsKey(bone.name))continue;
     var matrix=skin.transform.localToWorldMatrix*skin.sharedMesh.bindposes[i].inverse;
     result.Add(bone.name,new Bind{bone=bone,rotation=Quaternion.Inverse(host.rotation)*matrix.rotation,
      position=host.InverseTransformPoint(matrix.GetColumn(3))});
    }
   if(!result.ContainsKey("Hips")||!result.ContainsKey("LeftFoot")||!result.ContainsKey("RightFoot"))throw new Exception("Incomplete resident bind pose: "+host.name);
   return result;
  }
  static AnimationClip Retarget(ActorAnimation donor,AnimationClip source,ActorAnimation target,Transform host,string path)
  {
   var sourceHost=donor.animationSource.transform;var src=BindPose(sourceHost);var dst=BindPose(host);
   var bones=dst.Values.Where(t=>src.ContainsKey(t.bone.name)).OrderBy(t=>Depth(t.bone)).ToArray();
   if(bones.Length<20)throw new Exception("Insufficient matching bones on "+target.name);
   var saved=host.GetComponentsInChildren<Transform>(true).ToDictionary(t=>t,t=>(t.localPosition,t.localRotation,t.localScale));
   var keys=bones.ToDictionary(t=>t.bone,t=>new List<Quaternion>());var hips=new List<Vector3>();
   int frames=Mathf.Max(2,Mathf.RoundToInt(source.length*30)+1);float ratio=dst["Hips"].position.y/src["Hips"].position.y;
   if(ratio<.5f||ratio>2)throw new Exception("Implausible hip ratio "+ratio);
   try
   {
    for(int f=0;f<frames;f++)
    {
     source.SampleAnimation(sourceHost.gameObject,source.length*f/(frames-1));
     foreach(var b in bones)
     {
      var sb=src[b.bone.name];var now=Quaternion.Inverse(sourceHost.rotation)*sb.bone.rotation;
      b.bone.rotation=host.rotation*(now*Quaternion.Inverse(sb.rotation)*b.rotation);
      var q=b.bone.localRotation;var list=keys[b.bone];
      if(list.Count>0&&Quaternion.Dot(list[list.Count-1],q)<0)q=new Quaternion(-q.x,-q.y,-q.z,-q.w);
      list.Add(q);
     }
     var motion=sourceHost.InverseTransformPoint(src["Hips"].bone.position)-src["Hips"].position;
     hips.Add(dst["Hips"].bone.parent.InverseTransformPoint(host.TransformPoint(dst["Hips"].position+motion*ratio)));
    }
   }
   finally{foreach(var kv in saved){kv.Key.localPosition=kv.Value.Item1;kv.Key.localRotation=kv.Value.Item2;kv.Key.localScale=kv.Value.Item3;}}
   var clip=new AnimationClip{name=Path.GetFileNameWithoutExtension(path),legacy=true,frameRate=30,wrapMode=WrapMode.Loop};
   foreach(var b in bones)
   {
    string binding=AnimationUtility.CalculateTransformPath(b.bone,host);
    for(int c=0;c<4;c++)
    {
     int component=c;clip.SetCurve(binding,typeof(Transform),"localRotation."+"xyzw"[c],
      new AnimationCurve(keys[b.bone].Select((q,f)=>new Keyframe(source.length*f/(frames-1),q[component])).ToArray()));
    }
    if(b.bone.name=="Hips")for(int c=0;c<3;c++)
    {
     int component=c;clip.SetCurve(binding,typeof(Transform),"localPosition."+"xyz"[c],
      new AnimationCurve(hips.Select((p,f)=>new Keyframe(source.length*f/(frames-1),p[component])).ToArray()));
    }
   }
   clip.EnsureQuaternionContinuity();
   var skin=host.GetComponentsInChildren<SkinnedMeshRenderer>(true).OrderByDescending(r=>r.sharedMesh.vertexCount).First();
   WardWalkerInstall.DeriveWalk(clip,path,host.gameObject,skin,target.transform,dst["Hips"].bone,out _);
   Object.DestroyImmediate(clip);return AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
  }
  static (float left,float right) FootSweep(ActorAnimation actor)
  {
   var host=actor.animationSource?actor.animationSource.transform:actor.humanoidAnimator?actor.humanoidAnimator.transform:null;
   if(!host||!actor.walk)throw new Exception("No animation host "+actor.name);
   var left=Bone(actor,"LeftFoot");var right=Bone(actor,"RightFoot");var l=new List<Vector3>();var r=new List<Vector3>();
   for(int i=0;i<24;i++)
   {
    actor.walk.SampleAnimation(host.gameObject,actor.walk.length*i/24);
    l.Add(actor.transform.InverseTransformPoint(left.position));r.Add(actor.transform.InverseTransformPoint(right.position));
   }
   float Span(List<Vector3> p)=>p.Max(a=>p.Max(b=>Vector3.Distance(a,b)));
   return(Span(l),Span(r));
  }
  static ActorAnimation CloneActor(ResidentRoutine routine,out GameObject clone)
  {
   clone=Object.Instantiate(routine.gameObject);clone.name="Resident locomotion probe";
   clone.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
   foreach(var behaviour in clone.GetComponentsInChildren<ResidentRoutine>())behaviour.enabled=false;
   return PopulationTrial.VisualActor(clone,routine.actor.name);
  }
  public static void ApplyBatch()
  {
   EditorSceneManager.OpenScene(Scene);Directory.CreateDirectory(Folder);Directory.CreateDirectory(Evidence);AssetDatabase.Refresh();
   var roster=Object.FindAnyObjectByType<WardPopulationRoster>();if(!roster||roster.residents.Length!=29)throw new Exception("Expected current 29 added residents");
   var donorSource=Object.FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Single(a=>a.name=="WardWalker Sel"&&!a.GetComponentInParent<ResidentRoutine>());
   var stray=GameObject.Find("WardWalker Sel(Clone)");
   if(stray)
   {
    // Exact temporary object from the first authoring attempt, absent from the
    // retained pre-repair scene. Never delete an arbitrary artist's clone.
    if(GlobalObjectId.GetGlobalObjectIdSlow(stray).targetObjectId!=221099672||stray.transform.parent||stray.transform.position!=Vector3.zero||
       !stray.GetComponent<ActorAnimation>()||stray.GetComponent<ActorAnimation>().walk!=donorSource.walk)
     throw new Exception("Unrecognized resident probe; refusing cleanup");
    Object.DestroyImmediate(stray);
   }
   var donorObject=Object.Instantiate(donorSource.gameObject);donorObject.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
   var donor=donorObject.GetComponent<ActorAnimation>();var report=new List<object>();
   try
   {
    foreach(var resident in roster.residents.OrderBy(r=>r.identity))
    {
     var probe=CloneActor(resident,out var clone);var before=FootSweep(probe);bool repaired=false;
     try
     {
      if(probe.walk==probe.idle||before.left<.12f||before.right<.12f)
      {
       var actor=resident.actor;var host=probe.animationSource?probe.animationSource.transform:probe.humanoidAnimator.transform;
       string key="resident_"+resident.identity;
       var walk=Retarget(donor,donor.walk,probe,host,Folder+"/"+key+"_walk.anim");
       probe.walk=walk;
       var after=FootSweep(probe);if(after.left<.18f||after.right<.18f)throw new Exception("Retarget has inadequate leg motion: "+resident.name);
       // Humanoid-only copies get matching legacy idle on this same rig; originals are untouched.
       if(actor.humanoidAnimator)
       {
        var idle=Retarget(donor,donor.idle,probe,host,Folder+"/"+key+"_idle.anim");
        actor.animationSource=actor.humanoidAnimator.gameObject.AddComponent<Animation>();actor.humanoidAnimator.enabled=false;actor.humanoidAnimator=null;
        actor.idle=actor.talk=idle;
       }
       actor.walk=actor.run=walk;
       var stride=WardWalkerInstall.StrideSpeed(walk,host.gameObject,probe.transform);
       if(stride.speed<.45f||stride.speed>2.3f)throw new Exception("Implausible stride "+resident.name+" "+stride.speed);
       actor.walkStrideSpeed=actor.runStrideSpeed=resident.speed=stride.speed;
       AnimationUtility.SetAnimationClips(actor.animationSource,new[]{actor.idle,actor.walk,actor.talk}.Where(c=>c).Distinct().ToArray());
       actor.animationSource.cullingType=AnimationCullingType.AlwaysAnimate;
       foreach(var skin in actor.GetComponentsInChildren<SkinnedMeshRenderer>(true))
       {skin.localBounds=WardNpcInstall.PoseBounds(skin,actor.animationSource.gameObject,new[]{actor.idle,actor.walk,actor.talk}.Where(c=>c).ToArray());EditorUtility.SetDirty(skin);}
       EditorUtility.SetDirty(actor);EditorUtility.SetDirty(actor.animationSource);EditorUtility.SetDirty(resident);repaired=true;
      }
      // Legacy culling must not leave a moving copied rig frozen because only its
      // sibling LOD renderer was counted as visible. Every saved added resident uses
      // the same explicit animation policy; rendering/LOD distances are unchanged.
      if(resident.actor.animationSource)
      {
       resident.actor.animationSource.cullingType=AnimationCullingType.AlwaysAnimate;EditorUtility.SetDirty(resident.actor.animationSource);
       resident.actor.idle.SampleAnimation(resident.actor.animationSource.gameObject,0);
      }
      report.Add(new{resident.name,resident.identity,repaired,beforeLeft=before.left,beforeRight=before.right,walk=resident.actor.walk.name});
     }
     finally{Object.DestroyImmediate(clone);}
    }
    Object.DestroyImmediate(donorObject);donorObject=null;
    AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();
    File.WriteAllText(Evidence+"/animation-repair.json",JsonConvert.SerializeObject(report,Formatting.Indented));
   }
   finally{if(donorObject)Object.DestroyImmediate(donorObject);}
   VerifyBatch();
  }
  public static void VerifyBatch()
  {
   EditorSceneManager.OpenScene(Scene);Directory.CreateDirectory(Evidence);var report=new List<object>();
   var roster=Object.FindAnyObjectByType<WardPopulationRoster>();if(!roster||roster.targetPopulation!=50||roster.residents.Length!=29)throw new Exception("Population changed");
   if(GameObject.Find("WardWalker Sel(Clone)")||GameObject.Find("Resident locomotion probe"))throw new Exception("Temporary probe persisted in saved scene");
   foreach(var resident in roster.residents.OrderBy(r=>r.identity))
   {
    var probe=CloneActor(resident,out var clone);
    try
    {
     var sweep=FootSweep(probe);if(sweep.left<.12f||sweep.right<.12f||probe.walk==probe.idle)throw new Exception("Resident lacks a real walk: "+resident.name+" "+sweep);
     var host=probe.animationSource?probe.animationSource.transform:probe.humanoidAnimator.transform;
     if(probe.walk.legacy&&AnimationUtility.GetCurveBindings(probe.walk).Any(b=>b.path.Length>0&&!host.Find(b.path)))throw new Exception("Unbound walk curve "+resident.name);
     report.Add(new{resident.name,resident.identity,walk=probe.walk.name,leftFootSweep=sweep.left,rightFootSweep=sweep.right,clipPath=AssetDatabase.GetAssetPath(probe.walk)});
    }
    finally{Object.DestroyImmediate(clone);}
   }
   File.WriteAllText(Evidence+"/reopened-animation-verification.json",JsonConvert.SerializeObject(new{passed=true,residents=report},Formatting.Indented));
   var mule=Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).Single(v=>v.IsPrimary);
   var oldPosition=mule.transform.position;var oldRotation=mule.transform.rotation;
   try
   {
    // The same prelaunch private-save parking fixture used by the native case.
    // This temporary Editor probe is restored and never saved to the city.
    mule.transform.SetPositionAndRotation(new Vector3(70,.1f,.65f),Quaternion.identity);Physics.SyncTransforms();
    var setup=WardPopulationRoster.PrepareTrafficReview(false);
    File.WriteAllText(Evidence+"/traffic-layout-verification.json",JsonConvert.SerializeObject(setup,Formatting.Indented));
    var assignments=Newtonsoft.Json.Linq.JObject.FromObject(setup)["assignments"];var connectors=new List<object>();
    foreach(var assignment in assignments)
    {
     int id=(int)assignment["identity"];var resident=roster.residents.Single(r=>r.identity==id);
     Vector3 Point(string name){var p=assignment[name];return new Vector3((float)p[0],(float)p[1],(float)p[2]);}
     var from=Point("start");var to=Point("destination");
     if(!ResidentNavigation.TryDetour(from,to,resident.transform,resident.radius,resident.height,id,out var path,Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None)))
      throw new Exception("No supported local vehicle connector for traffic fixture "+id);
     float length=0;var previous=from;foreach(var point in path){length+=Vector3.Distance(previous,point);previous=point;}
     if(length>25)throw new Exception("Excessive local connector "+id+" "+length);
     connectors.Add(new{id,length,points=path.Select(p=>new[]{p.x,p.y,p.z}).ToArray()});
    }
    File.WriteAllText(Evidence+"/traffic-local-connectors.json",JsonConvert.SerializeObject(new{passed=true,connectors},Formatting.Indented));
   }
   finally{mule.transform.SetPositionAndRotation(oldPosition,oldRotation);Physics.SyncTransforms();}
  }
 }
}
