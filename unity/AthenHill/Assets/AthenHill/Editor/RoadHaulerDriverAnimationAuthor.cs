using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using AthenHill;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

/// Bakes the current hero on the actual step/seat/handrail contacts, preserving the inherited Mule clips.
public static class RoadHaulerDriverAnimationAuthor
{
 struct Rest{public Transform t;public Vector3 p,s;public Quaternion q;}
 static float Smooth(float t){t=Mathf.Clamp01(t);return t*t*(3-2*t);}
 static float[] A(Vector3 v)=>new[]{v.x,v.y,v.z};
 static Vector3 V(JToken t)=>new Vector3((float)t[0],(float)t[1],(float)t[2]);
 public static object Author(YardMuleVehicle v,bool recalibrate=true)
 {
  if(Application.isPlaying||!v||!v.haulerMechanisms||!v.driverPose||!v.player)throw new InvalidOperationException("Requires a saved hauler with the actual hero and explicit contacts");
  var player=v.player;var pose=v.driverPose;var root=pose.animationRoot;var mechanics=v.haulerMechanisms;
  if(!root||!player.actor||!player.actor.idle)throw new InvalidOperationException("Missing actual current hero idle/animation root");
  if(recalibrate)RoadHaulerDriverAnchorCalibration.Calibrate(v,player);pose.SetVehicleForPreview(v,player);
  var anatomy=JObject.Parse(File.ReadAllText(RoadHaulerDriverAnchorCalibration.ReportPath));
  var all=player.GetComponentsInChildren<Transform>(true);var rest=all.Select(t=>new Rest{t=t,p=t.localPosition,q=t.localRotation,s=t.localScale}).ToArray();
  var visualBones=player.visual.GetComponentsInChildren<Transform>(true);
  Transform Bone(string n)=>visualBones.FirstOrDefault(t=>t.name==n||t.name.EndsWith(":"+n,StringComparison.Ordinal))??throw new InvalidOperationException("Missing hero bone "+n);
  Transform Node(string n)=>v.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="RH_EXPORT_RH_"+n);
  var hips=Bone("Hips");var spine=Bone("Spine");var head=Bone("Head");
  var bones=player.visual.GetComponentsInChildren<SkinnedMeshRenderer>(true).SelectMany(s=>s.bones).Where(t=>t&&t.IsChildOf(root)).Distinct().ToArray();
  if(bones.Length<24)throw new InvalidOperationException("Current hero skin is missing bone bindings");
  var seated=pose.SeatedRootPosition;var frame=v.seatHip.rotation;var records=new List<object>();var contactFailures=new List<object>();var clips=new AnimationClip[4];
  void Restore(){foreach(var r in rest)if(r.t){r.t.localPosition=r.p;r.t.localRotation=r.q;r.t.localScale=r.s;}}
  string directory=RoadHaulerAuthor20261129.Art+"/Animations/Driving";Directory.CreateDirectory(directory);AssetDatabase.Refresh();
  try
  {
   for(int kind=0;kind<4;kind++)
   {
    bool idle=kind==1,exit=kind>=2,right=kind==3;string name=kind==0?"hauler_climb_left":idle?"hauler_drive":right?"hauler_exit_right":"hauler_exit_left";
    float duration=idle?1.6f:2.4f;int frames=Mathf.CeilToInt(duration*30);var curves=new Dictionary<string,AnimationCurve[]>();float worstFoot=0,worstHand=0;
    var outside=(right?v.rightExit:v.leftExit).position;
    var steps=Enumerable.Range(0,4).Select(i=>Node("SOCKET_step_"+(right?"R":"L")+"_"+i).position).ToArray();
    for(int i=0;i<=frames;i++)
    {
     float t=(float)i/frames,boarding=idle?1:exit?1-t:t;
     Restore();player.actor.idle.SampleAnimation(root.gameObject,0);
     var position=idle?seated:mechanics.BoardingPosition(t,exit?seated:outside,exit?outside:seated,exit,right);
     player.transform.SetPositionAndRotation(position,frame);if(player.visual)player.visual.rotation=frame;
     float seatWeight=idle?1:Smooth((boarding-.68f)/.32f);pose.PreviewPose(seatWeight);
     if(idle){worstFoot=Mathf.Max(worstFoot,pose.LeftFootError,pose.RightFootError);worstHand=Mathf.Max(worstHand,pose.LeftHandError,pose.RightHandError);}
     if(!idle)
     {
      float duck=Smooth((boarding-.42f)/.24f)*(1-Smooth((boarding-.82f)/.18f));
      spine.rotation=Quaternion.AngleAxis(18*duck,v.transform.right)*spine.rotation;head.rotation=Quaternion.AngleAxis(-9*duck,v.transform.right)*head.rotation;
      foreach(bool left in new[]{true,false})
      {
       string side=left?"Left":"Right";var ankle=left?v.leftPedal:v.rightPedal;
       var soleOffset=V(anatomy[left?"leftFoot":"rightFoot"]["localSoleCentreMetres"]);
       var footRotation=ankle.rotation;var pedal=Node("SOCKET_"+(left?"left_boot":"right_boot")).position;
       float lateral=left?-.075f:.075f;
       var floor=outside+v.transform.right*lateral+v.transform.up*.025f;
       var pads=new List<Vector3>{floor};pads.AddRange(steps.Select(p=>p+v.transform.right*lateral));pads.Add(pedal);
       // Alternating feet plant on real treads; free foot lifts between them.
       float offset=left?0:.025f;float progress=Mathf.Clamp01((boarding-offset)/(.90f-offset))*5;
       int k=Mathf.Min(4,Mathf.FloorToInt(progress));float u=progress-k;
       var sole=Vector3.Lerp(pads[k],pads[k+1],Smooth(u))+v.transform.up*(Mathf.Sin(Mathf.PI*u)*.11f);
       if(boarding>.97f)sole=pedal;
       var target=sole-footRotation*soleOffset;
       float error=CargoCarryPose.SolveTwoBone(Bone(side+"UpLeg"),Bone(side+"Leg"),Bone(side+"Foot"),target,player.transform.TransformPoint(new Vector3(left?-.30f:.30f,.75f,.65f)),1,footRotation);
       worstFoot=Mathf.Max(worstFoot,error);if(error>.04f)contactFailures.Add(new{clip=name,boarding,side,kind="foot",error,root=A(v.transform.InverseTransformPoint(player.transform.position)),target=A(v.transform.InverseTransformPoint(target)),hip=A(v.transform.InverseTransformPoint(Bone(side+"UpLeg").position))});
      }
      float gripWeight=Smooth((boarding-.24f)/.12f)*(1-Smooth((boarding-.68f)/.15f));
      if(gripWeight>.001f)
      {
       var grab=Node("SOCKET_boarding_grab_"+(right?"R":"L")).position;grab.y+=Mathf.Lerp(-.35f,.30f,Smooth(boarding));
       foreach(bool left in new[]{true,false})
       {
        string side=left?"Left":"Right";var hand=anatomy[left?"leftHand":"rightHand"];
        var localFingers=V(hand["localFingers"]);var localPalm=V(hand["localPalm"]);var palmOffset=V(hand["palmOffsetMetres"]);
        var rotation=Quaternion.LookRotation(v.transform.forward,v.transform.right*(right?-1:1))*Quaternion.Inverse(Quaternion.LookRotation(localFingers,localPalm));
        bool outsideHand=right?!left:left;
        var contact=grab+v.transform.up*(outsideHand?-.15f:.04f)+v.transform.right*(right?.032f:-.032f);
        float error=CargoCarryPose.SolveTwoBone(Bone(side+"Arm"),Bone(side+"ForeArm"),Bone(side+"Hand"),contact-rotation*palmOffset,player.transform.TransformPoint(new Vector3(left?-.65f:.65f,1.1f,0)),gripWeight,rotation);
        if(gripWeight>.99f){worstHand=Mathf.Max(worstHand,error);if(error>.04f)contactFailures.Add(new{clip=name,boarding,side,kind="hand",error,root=A(v.transform.InverseTransformPoint(player.transform.position)),target=A(v.transform.InverseTransformPoint(contact-rotation*palmOffset)),shoulder=A(v.transform.InverseTransformPoint(Bone(side+"Arm").position))});}
       }
      }
     }
     else spine.rotation=Quaternion.AngleAxis(.4f*Mathf.Sin(t*2*Mathf.PI),v.transform.right)*spine.rotation;
     foreach(var bone in bones)
     {
      string path=AnimationUtility.CalculateTransformPath(bone,root);bool translation=bone==hips;
      if(!curves.TryGetValue(path,out var c)){c=Enumerable.Range(0,translation?7:4).Select(_=>new AnimationCurve()).ToArray();curves[path]=c;}
      var q=bone.localRotation;if(c[0].length>0){int last=c[0].length-1;var previous=new Quaternion(c[0][last].value,c[1][last].value,c[2][last].value,c[3][last].value);if(Quaternion.Dot(previous,q)<0)q=new Quaternion(-q.x,-q.y,-q.z,-q.w);}
      float time=t*duration;c[0].AddKey(time,q.x);c[1].AddKey(time,q.y);c[2].AddKey(time,q.z);c[3].AddKey(time,q.w);
      if(translation){var p=bone.localPosition;c[4].AddKey(time,p.x);c[5].AddKey(time,p.y);c[6].AddKey(time,p.z);}
     }
    }
    var clip=new AnimationClip{name=name,legacy=true,frameRate=30,wrapMode=idle?WrapMode.Loop:WrapMode.ClampForever};
    var properties=new[]{"localRotation.x","localRotation.y","localRotation.z","localRotation.w","localPosition.x","localPosition.y","localPosition.z"};
    foreach(var item in curves)for(int i=0;i<item.Value.Length;i++)clip.SetCurve(item.Key,typeof(Transform),properties[i],item.Value[i]);clip.EnsureQuaternionContinuity();
    string pathOut=directory+"/"+name+".anim";var existing=AssetDatabase.LoadAssetAtPath<AnimationClip>(pathOut);
    if(existing){EditorUtility.CopySerialized(clip,existing);Object.DestroyImmediate(clip);EditorUtility.SetDirty(existing);clips[kind]=existing;}else{AssetDatabase.CreateAsset(clip,pathOut);clips[kind]=clip;}
    records.Add(new{name,duration,bindings=AnimationUtility.GetCurveBindings(clips[kind]).Length,worstFoot,worstHand,passed=worstFoot<.04f&&worstHand<.04f});
   }
  }
  finally{Restore();}
  bool passed=records.All(r=>(bool)JObject.FromObject(r)["passed"]);var report=new{passed,source="Actual current hero and calibrated physical sole/palm contacts",clips=records,contactFailures,nativeMeshAndMotionReviewRequired=true};
  File.WriteAllText(Path.Combine(RoadHaulerAuthor20261129.Programme,"review/driver-clip-authoring.json"),JsonConvert.SerializeObject(report,Formatting.Indented));
  AssetDatabase.SaveAssets();if(!passed)throw new InvalidOperationException("Hauler climb contact reach failed; retain the report and repair the authored steps/path before binding clips");
  pose.enterClip=clips[0];pose.seatedClip=clips[1];pose.exitClip=clips[2];pose.rightExitClip=clips[3];EditorUtility.SetDirty(pose);return report;
 }
}
