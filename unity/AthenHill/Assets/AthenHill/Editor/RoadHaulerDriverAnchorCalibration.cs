using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using AthenHill;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// Authored end-joint targets use the actual hero's anatomical axes, not identity bone rotations.
/// Root calls this in its owned Editor window, then re-bakes the three driver clips.
public static class RoadHaulerDriverAnchorCalibration
{
 public static string ReportPath=>Path.GetFullPath(Path.Combine(Application.dataPath,"../../../art/karaveen_road_hauler_20261129/review/driver-anchor-calibration.json"));
 struct Rest {public Transform bone;public Vector3 position,scale;public Quaternion rotation;}
 static float[] V(Vector3 p)=>new[]{p.x,p.y,p.z};
 static float[] Q(Quaternion q)=>new[]{q.x,q.y,q.z,q.w};
 static Vector3[] BootVertices(PlayerMotor player,Transform foot,Transform toe)
 {
  var skin=player.visual.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(s=>s.sharedMesh&&s.bones.Contains(foot)&&s.bones.Contains(toe)).OrderByDescending(s=>s.sharedMesh.vertexCount).First();
  var mesh=skin.sharedMesh;var vertices=mesh.vertices;var weights=mesh.boneWeights;var bind=mesh.bindposes;
  var matrices=skin.bones.Select((b,i)=>b.localToWorldMatrix*bind[i]).ToArray();
  int fi=Array.IndexOf(skin.bones,foot),ti=Array.IndexOf(skin.bones,toe);var points=new List<Vector3>();
  bool Boot(int i)=>i==fi||i==ti;
  for(int i=0;i<vertices.Length;i++)
  {
   var w=weights[i];float own=(Boot(w.boneIndex0)?w.weight0:0)+(Boot(w.boneIndex1)?w.weight1:0)+(Boot(w.boneIndex2)?w.weight2:0)+(Boot(w.boneIndex3)?w.weight3:0);
   if(own<.9f)continue;
   var p=vertices[i];points.Add(matrices[w.boneIndex0].MultiplyPoint3x4(p)*w.weight0+matrices[w.boneIndex1].MultiplyPoint3x4(p)*w.weight1+matrices[w.boneIndex2].MultiplyPoint3x4(p)*w.weight2+matrices[w.boneIndex3].MultiplyPoint3x4(p)*w.weight3);
  }
  return points.ToArray();
 }
 static Vector3 PlaneNormal(Vector3[] points,Vector3 centre)
 {
  var a=new float[3,3];var v=Matrix4x4.identity;
  foreach(var p in points){var d=p-centre;for(int i=0;i<3;i++)for(int j=0;j<3;j++)a[i,j]+=d[i]*d[j];}
  for(int iteration=0;iteration<24;iteration++)
  {
   int p=0,q=1;for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(Mathf.Abs(a[i,j])>Mathf.Abs(a[p,q])){p=i;q=j;}
   if(Mathf.Abs(a[p,q])<1e-10f)break;
   float tau=(a[q,q]-a[p,p])/(2*a[p,q]),t=(tau>=0?1:-1)/(Mathf.Abs(tau)+Mathf.Sqrt(1+tau*tau));
   float c=1/Mathf.Sqrt(1+t*t),s=t*c,apq=a[p,q];a[p,p]-=t*apq;a[q,q]+=t*apq;a[p,q]=a[q,p]=0;
   for(int k=0;k<3;k++)
   {
    if(k!=p&&k!=q){float kp=a[k,p],kq=a[k,q];a[k,p]=a[p,k]=c*kp-s*kq;a[k,q]=a[q,k]=s*kp+c*kq;}
    float vp=v[k,p],vq=v[k,q];v[k,p]=c*vp-s*vq;v[k,q]=s*vp+c*vq;
   }
  }
  int axis=a[0,0]<a[1,1]?0:1;if(a[2,2]<a[axis,axis])axis=2;return ((Vector3)v.GetColumn(axis)).normalized;
 }
 public static object Calibrate(YardMuleVehicle vehicle,PlayerMotor player)
 {
  if(EditorApplication.isPlaying)throw new InvalidOperationException("Calibrate the saved driver anchors outside Play mode.");
  if(!vehicle||!player||!player.visual||!player.actor||!player.actor.idle||!player.actor.animationSource)
   throw new ArgumentException("Calibration requires the authored Road Hauler and actual hero idle/animation root.");
  var bones=player.visual.GetComponentsInChildren<Transform>(true);
  Transform Bone(string name)=>bones.FirstOrDefault(t=>t.name==name||t.name.EndsWith(":"+name,StringComparison.Ordinal))??throw new InvalidOperationException("Missing hero bone "+name);
  var rest=bones.Select(t=>new Rest{bone=t,position=t.localPosition,rotation=t.localRotation,scale=t.localScale}).ToArray();
  var targets=new[]{vehicle.leftHandTarget,vehicle.rightHandTarget,vehicle.leftPedal,vehicle.rightPedal};
  if(targets.Any(t=>!t))throw new InvalidOperationException("All four authored end-joint targets are required.");
  var targetRest=targets.Select(t=>new Rest{bone=t,position=t.localPosition,rotation=t.localRotation,scale=t.localScale}).ToArray();
  var wheel=vehicle.steeringVisualOverride;
  if(!wheel)throw new InvalidOperationException("Source steering-input pivot is missing.");
  var previous=targets.Select(t=>new{target=t.name,position=V(t.position),rotation=Q(t.rotation)}).ToArray();
  object leftHand=null,rightHand=null,leftFoot=null,rightFoot=null;bool complete=false;
  try
  {
   player.actor.idle.SampleAnimation(player.actor.animationSource.gameObject,0);
   var idleUp=player.transform.up.normalized;var up=vehicle.transform.up.normalized;
   var forward=Vector3.ProjectOnPlane(vehicle.transform.forward,up).normalized;
   var wheelAxis=vehicle.transform.TransformDirection(vehicle.steeringVehicleAxis).normalized;
   Undo.RecordObjects(targets.Cast<UnityEngine.Object>().ToArray(),"Calibrate Road Hauler driver end targets");
   object Hand(string side,string suffix,bool left,Transform target)
   {
    var hand=Bone(side+"Hand");var index=Bone("index_01_"+suffix);var middle=Bone("middle_01_"+suffix);var pinky=Bone("pinky_01_"+suffix);var distal=Bone("middle_03_"+suffix);
    var fingers=(middle.position-hand.position).normalized;
    // Same anatomical normal as CargoCarryPose; the curl probe validates its actual sign.
    var palm=Vector3.ProjectOnPlane(Vector3.Cross(index.position-hand.position,pinky.position-hand.position)*(left?1:-1),fingers).normalized;
    var inv=Quaternion.Inverse(hand.rotation);var localFingers=inv*fingers;var localPalm=inv*palm;
    var old=middle.localRotation;var tipBefore=distal.position;Vector3 curl;
    try{middle.localRotation=old*Quaternion.AngleAxis(30,Vector3.right);curl=Vector3.ProjectOnPlane(distal.position-tipBefore,fingers).normalized;}
    finally{middle.localRotation=old;}
    float curlDot=Vector3.Dot(palm,curl);
    if(localFingers.sqrMagnitude<.9f||localPalm.sqrMagnitude<.9f||curlDot<.9f)throw new InvalidOperationException(side+" hand anatomical/curl basis is inconsistent: "+curlDot);
    float neutralGripDegrees=left?RoadHaulerSteeringReachRepair20261129.LeftGripDegrees:RoadHaulerSteeringReachRepair20261129.RightGripDegrees;
    var radialOut=Quaternion.AngleAxis(neutralGripDegrees,wheelAxis)*((left?-1:1)*vehicle.transform.right);
    var desiredFingers=-radialOut;var desiredPalm=-wheelAxis;
    var rotation=Quaternion.LookRotation(desiredFingers,desiredPalm)*Quaternion.Inverse(Quaternion.LookRotation(localFingers,localPalm));
    // This is the established RifleHands anatomical palm-centre estimate in world-scaled metres.
    var palmOffset=inv*(middle.position-hand.position)*.55f;
    var rimContact=wheel.position+radialOut*.226f+wheelAxis*.018f;
    target.SetPositionAndRotation(rimContact-rotation*palmOffset,rotation);
    var actualPalm=target.position+target.rotation*palmOffset;
    return new{target=target.name,neutralGripDegrees,localFingers=V(localFingers),localPalm=V(localPalm),palmOffsetMetres=V(palmOffset),
     positiveXCurlPalmDot=curlDot,fingersInwardDot=Vector3.Dot(target.rotation*localFingers,desiredFingers),
     palmDownDot=Vector3.Dot(target.rotation*localPalm,desiredPalm),palmContactErrorMetres=Vector3.Distance(actualPalm,rimContact),
     wristVehicleLocal=V(vehicle.transform.InverseTransformPoint(target.position)),worldRotation=Q(target.rotation),
     rimContactVehicleLocal=V(vehicle.transform.InverseTransformPoint(rimContact)),followsSteering=target.IsChildOf(wheel),
     note="Palm-centre estimate meets the source rim top; skin thickness/finger wrap still require native visual review."};
   }
   object Foot(string side,Transform target)
   {
    var foot=Bone(side+"Foot");var toe=Bone(side+"ToeBase");
    var cloud=BootVertices(player,foot,toe);if(cloud.Length<30)throw new InvalidOperationException(side+" boot has insufficient weighted anatomy.");
    float lowest=cloud.Min(p=>Vector3.Dot(p,idleUp));var sole=cloud.Where(p=>Vector3.Dot(p,idleUp)<=lowest+.008f).ToArray();
    if(sole.Length<12)throw new InvalidOperationException(side+" sole band has insufficient vertices.");
    var centre=sole.Aggregate(Vector3.zero,(sum,p)=>sum+p)/sole.Length;
    var soleUp=PlaneNormal(sole,centre);if(Vector3.Dot(soleUp,idleUp)<0)soleUp=-soleUp;
    if(Vector3.Dot(soleUp,idleUp)<.9f)throw new InvalidOperationException(side+" sole plane is inconsistent with upright idle.");
    var referenceForward=Vector3.ProjectOnPlane(player.visual.forward,soleUp).normalized;var referenceRight=Vector3.Cross(soleUp,referenceForward).normalized;
    // The lowest band can contain only a heel patch. Use the entire weighted boot silhouette
    // projected onto that measured sole plane for its fore/aft axis, centred independently.
    var bootCentre=cloud.Aggregate(Vector3.zero,(sum,p)=>sum+p)/cloud.Length;
    float xx=0,xz=0,zz=0;foreach(var p in cloud){var d=p-bootCentre;float x=Vector3.Dot(d,referenceRight),z=Vector3.Dot(d,referenceForward);xx+=x*x;xz+=x*z;zz+=z*z;}
    float angle=.5f*Mathf.Atan2(2*xz,xx-zz);var toeForward=referenceRight*Mathf.Cos(angle)+referenceForward*Mathf.Sin(angle);
    if(Vector3.Dot(toeForward,referenceForward)<0)toeForward=-toeForward;
    var across=Vector3.Cross(soleUp,toeForward).normalized;
    var along=cloud.Select(p=>Vector3.Dot(p-centre,toeForward)).ToArray();var lateral=cloud.Select(p=>Vector3.Dot(p-centre,across)).ToArray();
    var soleContactCentre=centre+toeForward*((along.Min()+along.Max())*.5f)+across*((lateral.Min()+lateral.Max())*.5f);
    var inv=Quaternion.Inverse(foot.rotation);var localToe=inv*toeForward;var localUp=inv*soleUp;var localSoleCentre=inv*(soleContactCentre-foot.position);
    target.rotation=Quaternion.LookRotation(forward,up)*Quaternion.Inverse(Quaternion.LookRotation(localToe,localUp));
    var physical=vehicle.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="RH_EXPORT_RH_SOCKET_"+(side=="Left"?"left_boot":"right_boot"));
    var pedal=physical.position;
    target.position=pedal-target.rotation*localSoleCentre;
    float planeRms=Mathf.Sqrt(sole.Average(p=>Mathf.Pow(Vector3.Dot(p-centre,soleUp),2)));
    return new{target=target.name,localToe=V(localToe),localSoleUp=V(localUp),
     toeForwardDot=Vector3.Dot(target.rotation*localToe,forward),soleUpDot=Vector3.Dot(target.rotation*localUp,up),
     ankleVehicleLocal=V(vehicle.transform.InverseTransformPoint(target.position)),worldRotation=Q(target.rotation),
     bootVertexCount=cloud.Length,soleVertexCount=sole.Length,solePlaneRmsMetres=planeRms,idleSoleNormalDotUp=Vector3.Dot(soleUp,idleUp),
     soleContactDefinition="centre of full weighted boot silhouette bounds, projected onto the measured sole plane",
     localSoleCentreMetres=V(localSoleCentre),physicalPedalVehicleLocal=V(vehicle.transform.InverseTransformPoint(pedal)),
     predictedSoleVehicleLocal=V(vehicle.transform.InverseTransformPoint(target.position+target.rotation*localSoleCentre)),
     soleContactErrorMetres=Vector3.Distance(target.position+target.rotation*localSoleCentre,pedal),
     rawToeBaseAfterCalibration=V(target.rotation*inv*(toe.position-foot.position)),
     note="Actual CPU-skinned idle boot sole plane/long axis; ankle offset places sole centre on the physical source pedal. Native mesh acceptance required."};
   }
   leftHand=Hand("Left","l",true,vehicle.leftHandTarget);rightHand=Hand("Right","r",false,vehicle.rightHandTarget);
   leftFoot=Foot("Left",vehicle.leftPedal);rightFoot=Foot("Right",vehicle.rightPedal);
   foreach(var target in targets){EditorUtility.SetDirty(target);PrefabUtility.RecordPrefabInstancePropertyModifications(target);}
   if(vehicle.gameObject.scene.IsValid())EditorSceneManager.MarkSceneDirty(vehicle.gameObject.scene);
   complete=true;
  }
  finally
  {
   foreach(var pose in rest)if(pose.bone){pose.bone.localPosition=pose.position;pose.bone.localRotation=pose.rotation;pose.bone.localScale=pose.scale;}
   if(!complete)foreach(var pose in targetRest)if(pose.bone){pose.bone.localPosition=pose.position;pose.bone.localRotation=pose.rotation;pose.bone.localScale=pose.scale;}
  }
  var report=new{source="actual current hero idle; raw finger anatomical basis validated by positive-X curl",previous,
   wheelAxisVehicleLocal=V(vehicle.steeringVehicleAxis),rimRadiusMetres=.226f,tubeRadiusMetres=.018f,
   leftHand,rightHand,leftFoot,rightFoot,reBakeDriverClipsRequired=true,nativeVisualAcceptanceRequired=true};
  Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));File.WriteAllText(ReportPath,JsonConvert.SerializeObject(report,Formatting.Indented));return report;
 }
}
