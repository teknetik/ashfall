using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using System.Security.Cryptography;
using AthenHill;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

// Attached-rim grips in a relaxed neutral posture. Axle lock, hips, feet and geometry stay unchanged.
public static class RoadHaulerSteeringReachRepair20261129
{
 public const float LeftGripDegrees=-36,RightGripDegrees=41.4f,VisualWheelDegrees=36;
 const string ScenePath="Assets/AthenHill/Scenes/AthenHill.unity";
 static string Out=>Environment.GetEnvironmentVariable("RH_R3_REVIEW")??throw new InvalidOperationException("Fresh evidence directory required");
 static void Check(bool value,string message){if(!value)throw new InvalidOperationException(message);}
 static Vector3 V(JToken v)=>new Vector3((float)v[0],(float)v[1],(float)v[2]);
 static void Write(string name,object value)=>File.WriteAllText(Path.Combine(Out,name),JsonConvert.SerializeObject(value,Formatting.Indented));
 static string Hash(string path){using(var f=File.OpenRead(path))using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
 static YardMuleVehicle Hauler()=>Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).Single(v=>v.vehicleId=="road_hauler_02");
 static Transform Bone(PlayerMotor p,string name)=>p.visual.GetComponentsInChildren<Transform>(true).First(t=>t.name==name||t.name.EndsWith(":"+name,StringComparison.Ordinal));
 static Transform Copy(Transform original,Transform parent)
 {var t=Object.Instantiate(original.gameObject,parent,true).transform;t.SetPositionAndRotation(original.position,original.rotation);t.localScale=original.lossyScale;return t;}
 static Transform Anchor(Transform original,Transform parent)
 {var t=new GameObject(original.name).transform;t.SetParent(parent,false);t.SetPositionAndRotation(original.position,original.rotation);return t;}
 static void Shift(Transform target,Transform wheel,Vector3 axis,float degrees)
 {var q=Quaternion.AngleAxis(degrees,axis);target.SetPositionAndRotation(wheel.position+q*(target.position-wheel.position),q*target.rotation);}
 static bool Sweep(YardMuleVehicle source,bool proposed,float degrees,string name)
 {
  var anatomy=JObject.Parse(File.ReadAllText(RoadHaulerDriverAnchorCalibration.ReportPath));var preview=EditorSceneManager.NewPreviewScene();var rows=new List<object>();float worstHand=0,worstFoot=0,worstPalm=0;
  try
  {
   var container=new GameObject("Unsaved actual-rig grip sweep");container.SetActive(false);UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(container,preview);
   var root=new GameObject("Vehicle preview frame");root.transform.SetParent(container.transform,false);root.transform.SetPositionAndRotation(source.transform.position,source.transform.rotation);var proxy=root.AddComponent<YardMuleVehicle>();proxy.enabled=false;
   proxy.seatHip=Anchor(source.seatHip,root.transform);proxy.steeringVehicleAxis=source.steeringVehicleAxis;
   var wheel=Copy(source.steeringVisualOverride,root.transform);proxy.steeringVisualOverride=wheel;
   proxy.leftHandTarget=wheel.Find(AnimationUtility.CalculateTransformPath(source.leftHandTarget,source.steeringVisualOverride));proxy.rightHandTarget=wheel.Find(AnimationUtility.CalculateTransformPath(source.rightHandTarget,source.steeringVisualOverride));
   var lp=Copy(source.haulerMechanisms.brakePedal.pivot,root.transform);var rp=Copy(source.haulerMechanisms.throttlePedal.pivot,root.transform);
   proxy.leftPedal=lp.Find(AnimationUtility.CalculateTransformPath(source.leftPedal,source.haulerMechanisms.brakePedal.pivot));proxy.rightPedal=rp.Find(AnimationUtility.CalculateTransformPath(source.rightPedal,source.haulerMechanisms.throttlePedal.pivot));
   Check(proxy.leftHandTarget&&proxy.rightHandTarget&&proxy.leftPedal&&proxy.rightPedal,"All calibrated targets must be cloned");
   var axisWorld=source.transform.TransformDirection(source.steeringVehicleAxis).normalized;
   if(proposed){Shift(proxy.leftHandTarget,wheel,axisWorld,LeftGripDegrees);Shift(proxy.rightHandTarget,wheel,axisWorld,RightGripDegrees);}
   Check(proxy.leftHandTarget.IsChildOf(wheel)&&proxy.rightHandTarget.IsChildOf(wheel),"Both grips must remain on the actual rotating wheel");
   var playerRoot=Copy(source.player.transform,container.transform);var player=playerRoot.GetComponent<PlayerMotor>();Check(player&&player.visual.IsChildOf(playerRoot)&&player.actor.animationSource.transform.IsChildOf(playerRoot),"Preview must own the actual actor rig");
   var pose=root.AddComponent<YardMuleDriverPose>();pose.enabled=false;pose.player=player;pose.rigRoot=player.visual;pose.animationRoot=player.actor.animationSource.transform;pose.seatedClip=source.driverPose.seatedClip;pose.SetVehicleForPreview(proxy,player);Check(pose.Ready&&pose.seatedClip,"Actual rig and seated clip required");
   var restore=typeof(YardMuleDriverPose).GetMethod("RestoreBones",BindingFlags.Instance|BindingFlags.NonPublic);var contact=typeof(YardMuleDriverPose).GetMethod("Pose",BindingFlags.Instance|BindingFlags.NonPublic);Check(restore!=null&&contact!=null,"Runtime solver API changed");
   var lh=Bone(player,"LeftHand");var rh=Bone(player,"RightHand");var lf=Bone(player,"LeftFoot");var rf=Bone(player,"RightFoot");var lPalm=V(anatomy["leftHand"]["palmOffsetMetres"]);var rPalm=V(anatomy["rightHand"]["palmOffsetMetres"]);var localAxis=wheel.InverseTransformDirection(axisWorld).normalized;var rest=wheel.localRotation;
   for(int phase=0;phase<8;phase++)for(int step=0;step<=100;step++)
   {
    float input=-1+step*.02f;restore.Invoke(pose,null);player.transform.SetPositionAndRotation(pose.SeatedRootPosition,proxy.seatHip.rotation);player.visual.rotation=proxy.seatHip.rotation;pose.seatedClip.SampleAnimation(pose.animationRoot.gameObject,phase*pose.seatedClip.length/8);wheel.localRotation=rest*Quaternion.AngleAxis(input*degrees,localAxis);contact.Invoke(pose,new object[]{1f,true});
    float left=Vector3.Distance(lh.position,proxy.leftHandTarget.position),right=Vector3.Distance(rh.position,proxy.rightHandTarget.position),leftFoot=Vector3.Distance(lf.position,proxy.leftPedal.position),rightFoot=Vector3.Distance(rf.position,proxy.rightPedal.position);
    float Rim(Transform hand,Vector3 offset){var d=hand.position+hand.rotation*offset-wheel.position;float along=Vector3.Dot(d,axisWorld),radial=Vector3.ProjectOnPlane(d,axisWorld).magnitude;return Mathf.Abs(Mathf.Sqrt((radial-.226f)*(radial-.226f)+along*along)-.018f);}
    float palm=Mathf.Max(Rim(lh,lPalm),Rim(rh,rPalm));Check(!float.IsNaN(left+right+leftFoot+rightFoot+palm)&&!float.IsInfinity(left+right+leftFoot+rightFoot+palm),"Nonfinite contact");worstHand=Mathf.Max(worstHand,left,right);worstFoot=Mathf.Max(worstFoot,leftFoot,rightFoot);worstPalm=Mathf.Max(worstPalm,palm);rows.Add(new{input,phase,leftHand=left,rightHand=right,leftFoot,rightFoot,palmRimSurfaceError=palm});
   }
  }
  finally{EditorSceneManager.ClosePreviewScene(preview);}
  bool passed=worstHand<.005f&&worstFoot<.005f&&worstPalm<.005f;Write(name,new{passed,degrees,proposedGripOffsets=proposed,samples=rows.Count,worstHand,worstFoot,worstPalm,rows,scope="Actual cloned rig and sampled seated clip; runtime contactOnly IK; attached-wheel wrist and palm-torus contacts, no hip/torso/bone changes"});
  if(!proposed&&degrees==210)Check(worstHand>.15f,"Baseline must reproduce native reach failure");return passed;
 }
 static Dictionary<string,Keyframe[]> ProtectedCurves(AnimationClip clip)
 {
  string[] arms={"LeftArm","LeftForeArm","LeftHand","RightArm","RightForeArm","RightHand"};return AnimationUtility.GetCurveBindings(clip).Where(b=>!arms.Any(a=>b.path.EndsWith("/"+a,StringComparison.Ordinal)||b.path.EndsWith(":"+a,StringComparison.Ordinal))).ToDictionary(b=>b.path+"|"+b.propertyName,b=>AnimationUtility.GetEditorCurve(clip,b).keys);
 }
 public static void ApplyBatch()=>EditorApplication.Exit(Run(false)?0:1);
 public static void VerifyBatch()=>EditorApplication.Exit(Run(true)?0:1);
 static bool Run(bool verifyOnly)
 {
  try
  {
   Check(!EditorApplication.isPlaying,"Exit Play");Check(Environment.GetEnvironmentVariable("RH_SOURCE_OWNER")=="01a226de-33fd-7c02-acf9-882cff213173","Source handoff required");Check(Path.IsPathRooted(Out),"Absolute evidence path required");Directory.CreateDirectory(Out);Check(!File.Exists(Path.Combine(Out,"reopened.json")),"Fresh attempt required");
   var scene=EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);var h=Hauler();Check(Mathf.Abs(h.steeringWheelDegrees-(verifyOnly?VisualWheelDegrees:210))<.001f,"Unexpected source wheel mapping");
   if(verifyOnly){Check(Sweep(h,false,VisualWheelDegrees,"actual-reopened-sweep.json"),"Saved actual clip/grip sweep failed");Write("reopened.json",new{passed=true,actualSavedClips=true,actualSavedGrips=true,samples=808,strictContactMetres=.005f});return true;}
   Sweep(h,false,210,"baseline.json");Check(Sweep(h,true,VisualWheelDegrees,"proposed.json"),"Proposed real-rim grip sweep failed; no saved change permitted");
   var clips=new[]{h.driverPose.enterClip,h.driverPose.seatedClip,h.driverPose.exitClip,h.driverPose.rightExitClip};var protectedCurves=clips.ToDictionary(c=>c,ProtectedCurves);var meta=clips.ToDictionary(c=>c,c=>Hash(AssetDatabase.GetAssetPath(c)+".meta"));
   foreach(var c in clips){string path=AssetDatabase.GetAssetPath(c);Check(path.StartsWith(RoadHaulerAuthor20261129.Art+"/Animations/Driving/",StringComparison.Ordinal),"Only Hauler clips can change");File.Copy(path,Path.Combine(Out,"before-"+c.name+".anim"));}
   var axis=h.transform.TransformDirection(h.steeringVehicleAxis).normalized;Shift(h.leftHandTarget,h.steeringVisualOverride,axis,LeftGripDegrees);Shift(h.rightHandTarget,h.steeringVisualOverride,axis,RightGripDegrees);h.steeringWheelDegrees=VisualWheelDegrees;
   foreach(var t in new[]{h.leftHandTarget,h.rightHandTarget}){EditorUtility.SetDirty(t);if(PrefabUtility.IsPartOfPrefabInstance(t))PrefabUtility.RecordPrefabInstancePropertyModifications(t);}EditorUtility.SetDirty(h);
   Check((bool)JObject.FromObject(RoadHaulerDriverAnimationAuthor.Author(h,false))["passed"],"Rebaked contact clips failed");
   float maximumProtectedDelta=0;
   foreach(var c in clips)
   {
    Check(Hash(AssetDatabase.GetAssetPath(c)+".meta")==meta[c],"Clip GUID/meta changed");var after=ProtectedCurves(c);Check(after.Keys.OrderBy(k=>k).SequenceEqual(protectedCurves[c].Keys.OrderBy(k=>k)),"Protected clip bindings changed");
    foreach(var row in protectedCurves[c]){var values=after[row.Key];Check(values.Length==row.Value.Length,"Protected clip frame count changed");for(int i=0;i<values.Length;i++){Check(Mathf.Abs(values[i].time-row.Value[i].time)<.000001f,"Protected clip timing changed");maximumProtectedDelta=Mathf.Max(maximumProtectedDelta,Mathf.Abs(values[i].value-row.Value[i].value));}}
   }
   Check(maximumProtectedDelta<.00001f,"Non-arm/hip/leg/spine clip curve changed");EditorSceneManager.MarkSceneDirty(scene);Check(EditorSceneManager.SaveScene(scene),"Scene save failed");
   foreach(var c in clips)AssetDatabase.ImportAsset(AssetDatabase.GetAssetPath(c),ImportAssetOptions.ForceSynchronousImport);
   Write("repair.json",new{passed=true,visualWheelDegrees=VisualWheelDegrees,leftNeutralGripDegrees=LeftGripDegrees,rightNeutralGripDegrees=RightGripDegrees,physicalAxleDegrees=h.maxSteerAngle,maximumProtectedDelta,scope="Two actual rim grip transforms and visual wheel range; arm tracks rebaked in four Hauler clips; hips/legs/spine/head/bone lengths/source model/seat unchanged. Native driving and skin review pending."});
   string parent=Out;try{Environment.SetEnvironmentVariable("RH_R3_REVIEW",Path.Combine(parent,"reopened"));return Run(true);}finally{Environment.SetEnvironmentVariable("RH_R3_REVIEW",parent);}
  }
  catch(Exception e){Debug.LogException(e);if(Directory.Exists(Out))Write("failure.json",new{passed=false,error=e.ToString()});return false;}
 }
}
