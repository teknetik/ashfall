using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AthenHill;
using UnityEditor;
using UnityEngine;

/// Authors new skeletal motion on the current hero rather than copying a static rig pose into the runtime.
/// Root invokes this during its exclusive Editor pass; all sampled source transforms are restored in finally.
public static class KaraveenCargoAnimationAuthor
{
 const int Fps=30;
 // Supported side stance keeps the capsule outside the pallet. The settled motor root is
 // floor+.03m, making the source/receiving crate's floor+.15m base .12m above this root.
 const float LowContactDistance=.70f,LowContactBase=.12f,LowHipForward=.22f;
 enum Motion { PickupLow,Carry,PlaceLow,LoadBed,UnloadBed }
 public sealed class ClipSet
 {
  public AnimationClip pickupLow,carryBox,placeLow,loadBed,unloadBed;
  public AnimationClip[] All=>new[]{pickupLow,carryBox,placeLow,loadBed,unloadBed};
 }
 sealed class Pose
 {
  readonly Transform[] transforms;readonly Vector3[] positions,scales;readonly Quaternion[] rotations;
  public Pose(Transform root)
  {transforms=root.GetComponentsInChildren<Transform>(true);positions=transforms.Select(t=>t.localPosition).ToArray();rotations=transforms.Select(t=>t.localRotation).ToArray();scales=transforms.Select(t=>t.localScale).ToArray();}
  public void Restore(){for(int i=0;i<transforms.Length;i++)if(transforms[i]){transforms[i].localPosition=positions[i];transforms[i].localRotation=rotations[i];transforms[i].localScale=scales[i];}}
 }
 sealed class Rig
 {
  public Transform root,owner,hips,spine,head,leftUpper,leftLower,leftHand,rightUpper,rightLower,rightHand,leftThigh,leftShin,leftFoot,rightThigh,rightShin,rightFoot;
  public Transform[] bones;
  public Quaternion frame;
  public Vector3 origin;
  public Rig(Transform root,Transform owner)
  {
   this.root=root;this.owner=owner;var all=root.GetComponentsInChildren<Transform>(true);
   Transform Find(string n)=>all.FirstOrDefault(t=>t.name==n||t.name.EndsWith(":"+n,StringComparison.Ordinal));
   hips=Find("Hips");spine=Find("Spine");head=Find("Head");
   leftUpper=Find("LeftArm");leftLower=Find("LeftForeArm");leftHand=Find("LeftHand");rightUpper=Find("RightArm");rightLower=Find("RightForeArm");rightHand=Find("RightHand");
   leftThigh=Find("LeftUpLeg");leftShin=Find("LeftLeg");leftFoot=Find("LeftFoot");rightThigh=Find("RightUpLeg");rightShin=Find("RightLeg");rightFoot=Find("RightFoot");
   if(!hips||!spine||!leftHand||!rightHand||!leftFoot||!rightFoot)throw new InvalidOperationException("Current character does not have the required hero/Rodin body joints.");
   var skins=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
   bones=skins.SelectMany(s=>s.bones).Where(t=>t&&t.IsChildOf(root)).Distinct().ToArray();
   if(bones.Length<20)throw new InvalidOperationException("Character's skinned bone set was not found; refusing empty animation clips.");
   frame=Quaternion.Euler(0,owner.eulerAngles.y,0);origin=owner.position;
  }
  public Vector3 Point(Vector3 local)=>origin+frame*local;
 }
 sealed class Curves
 {
  readonly Dictionary<string,AnimationCurve[]> values=new Dictionary<string,AnimationCurve[]>();
  readonly Transform root;
  public Curves(Transform root){this.root=root;}
  public void Add(Transform bone,float time,bool position)
  {
   string path=AnimationUtility.CalculateTransformPath(bone,root);
   if(!values.TryGetValue(path,out var curves)){curves=Enumerable.Range(0,position?7:4).Select(_=>new AnimationCurve()).ToArray();values.Add(path,curves);}
   var q=bone.localRotation;
   if(curves[0].length>0)
   {var keys=curves.Select(c=>c.keys).ToArray();int last=keys[0].Length-1;var prev=new Quaternion(keys[0][last].value,keys[1][last].value,keys[2][last].value,keys[3][last].value);if(Quaternion.Dot(prev,q)<0)q=new Quaternion(-q.x,-q.y,-q.z,-q.w);}
   curves[0].AddKey(time,q.x);curves[1].AddKey(time,q.y);curves[2].AddKey(time,q.z);curves[3].AddKey(time,q.w);
   if(position){var p=bone.localPosition;curves[4].AddKey(time,p.x);curves[5].AddKey(time,p.y);curves[6].AddKey(time,p.z);}
  }
  public void Write(AnimationClip clip)
  {
   string[] names={"localRotation.x","localRotation.y","localRotation.z","localRotation.w","localPosition.x","localPosition.y","localPosition.z"};
   foreach(var entry in values)for(int i=0;i<entry.Value.Length;i++)clip.SetCurve(entry.Key,typeof(Transform),names[i],entry.Value[i]);
  }
 }
 public static CargoPlayerAnimation BuildAll(PlayerMotor player,KaraveenCargoMission mission,string outputDirectory)
 {
  if(!player||!mission||!player.actor)throw new ArgumentException("Cargo animation author requires the current player, actor and mission.");
  var actor=player.actor;Transform animationRoot=actor.animationSource?actor.animationSource.transform:actor.transform;
  var owner=player.visual?player.visual:player.transform;
  Vector3 carry=new Vector3(0,.88f,.46f);
  var follower=mission.playerCarrySocket?mission.playerCarrySocket.GetComponent<CargoCarrySocket>():null;
  if(follower)carry=follower.offset;
  else if(mission.playerCarrySocket)carry=Quaternion.Inverse(Quaternion.Euler(0,owner.eulerAngles.y,0))*(mission.playerCarrySocket.position-player.transform.position);
  var clips=BuildForActor(actor,player.transform,animationRoot,outputDirectory,carry,owner.eulerAngles.y);
  var animation=player.GetComponent<CargoPlayerAnimation>();if(!animation)animation=player.gameObject.AddComponent<CargoPlayerAnimation>();
  animation.session=mission.session;animation.motor=player;animation.animationRoot=animationRoot;animation.contactPose=mission.playerCarryPose;animation.carrySocket=mission.playerCarrySocket;
  animation.pickupLow=clips.pickupLow;animation.carryBox=clips.carryBox;animation.placeLow=clips.placeLow;animation.loadBed=clips.loadBed;animation.unloadBed=clips.unloadBed;
  mission.playerAnimation=animation;
  if(mission.playerCarryPose){mission.playerCarryPose.bodyFrame=owner;mission.playerCarryPose.gripsFollowActorFacing=true;EditorUtility.SetDirty(mission.playerCarryPose);}
  EditorUtility.SetDirty(animation);EditorUtility.SetDirty(mission);AssetDatabase.SaveAssets();return animation;
 }
 public static ClipSet BuildForActor(ActorAnimation actor,Transform owner,Transform animationRoot,string outputDirectory,Vector3 carryOffset,float facingYaw=0)
 {
  EnsureFolder(outputDirectory);
  if(!actor||!actor.idle||!animationRoot||!owner)throw new ArgumentException("A real current actor idle and animation root are required.");
  if(AnimationUtility.GetCurveBindings(actor.idle).Length==0)throw new InvalidOperationException("The source idle has no skeletal curves.");
  var before=new Pose(animationRoot);var rig=new Rig(animationRoot,owner);rig.frame=Quaternion.Euler(0,facingYaw,0);
  var set=new ClipSet();var records=new List<object>();
  try
  {
   set.pickupLow=Build(rig,actor.idle,before,Motion.PickupLow,"pickup_low",1.35f,outputDirectory,carryOffset,records);
   set.carryBox=Build(rig,actor.idle,before,Motion.Carry,"carry_box",1.6f,outputDirectory,carryOffset,records);
   set.placeLow=Build(rig,actor.idle,before,Motion.PlaceLow,"place_low",1.25f,outputDirectory,carryOffset,records);
   set.loadBed=Build(rig,actor.idle,before,Motion.LoadBed,"load_bed",1.25f,outputDirectory,carryOffset,records);
   set.unloadBed=Build(rig,actor.idle,before,Motion.UnloadBed,"unload_bed",1.25f,outputDirectory,carryOffset,records);
  }
  finally{before.Restore();}
  AssetDatabase.SaveAssets();
  File.WriteAllText(Path.Combine(outputDirectory,"motion-authoring.json"),"{\"source\":\"current actor idle and current skinned skeleton\",\"fps\":30,\"clips\":["+string.Join(",",records)+"]}");
  return set;
 }
 static AnimationClip Build(Rig rig,AnimationClip idle,Pose before,Motion motion,string name,float seconds,string directory,Vector3 carry,List<object> records)
 {
  int frames=Mathf.CeilToInt(seconds*Fps);var curves=new Curves(rig.root);float worstContact=0;
  for(int i=0;i<=frames;i++)
  {
   float t=(float)i/frames;before.Restore();idle.SampleAnimation(rig.root.gameObject,0);
   var feetL=rig.leftFoot.position;var feetR=rig.rightFoot.position;var footRotL=rig.leftFoot.rotation;var footRotR=rig.rightFoot.rotation;
   bool pickup=motion==Motion.PickupLow||motion==Motion.UnloadBed;bool high=motion==Motion.LoadBed||motion==Motion.UnloadBed;bool loop=motion==Motion.Carry;
   float envelope=pickup?Smooth(t/.36f)*(1-Smooth((t-.36f)/.5f)):Smooth((t-.06f)/.45f)*(1-Smooth((t-.74f)/.26f));
   if(loop)envelope=0;
   float squat=(high?.03f:.52f)*envelope;
   rig.hips.position+=Vector3.down*squat+rig.frame*Vector3.forward*(high?.20f:LowHipForward)*envelope;
   var axis=rig.frame*Vector3.right;
   rig.hips.rotation=Quaternion.AngleAxis(30*envelope,axis)*rig.hips.rotation;
   rig.spine.rotation=Quaternion.AngleAxis(loop?3+.55f*Mathf.Sin(2*Mathf.PI*t):12*envelope,axis)*rig.spine.rotation;
   if(rig.head)rig.head.rotation=Quaternion.AngleAxis((loop?-2:7*envelope),axis)*rig.head.rotation;
   if(!loop)
   {
    CargoCarryPose.SolveTwoBone(rig.leftThigh,rig.leftShin,rig.leftFoot,feetL,rig.Point(new Vector3(-.25f,.5f,.55f)),1,footRotL);
    CargoCarryPose.SolveTwoBone(rig.rightThigh,rig.rightShin,rig.rightFoot,feetR,rig.Point(new Vector3(.25f,.5f,.55f)),1,footRotR);
   }
   Vector3 box=carry;
   float gripWeight=1;
   if(loop)box+=new Vector3(.008f*Mathf.Sin(2*Mathf.PI*t),.006f*Mathf.Cos(2*Mathf.PI*t),0);
   else if(pickup)
   {
    var low=new Vector3(0,high?1.14f:LowContactBase,high?.93f:LowContactDistance);
    box=Vector3.Lerp(low,carry,Smooth(Mathf.InverseLerp(.36f,.84f,t)));gripWeight=Smooth(Mathf.InverseLerp(.03f,.34f,t));
   }
   else
   {
    var low=new Vector3(0,high?1.14f:LowContactBase,high?.93f:LowContactDistance);
    box=Vector3.Lerp(carry,low,Smooth(Mathf.InverseLerp(.14f,.74f,t)));gripWeight=1-Smooth(Mathf.InverseLerp(.76f,1,t));
   }
   float errL=CargoCarryPose.SolveTwoBone(rig.leftUpper,rig.leftLower,rig.leftHand,rig.Point(box+new Vector3(-.27f,.26f,-.14f)),rig.Point(new Vector3(-.7f,1.05f,.1f)),gripWeight);
   float errR=CargoCarryPose.SolveTwoBone(rig.rightUpper,rig.rightLower,rig.rightHand,rig.Point(box+new Vector3(.27f,.26f,-.14f)),rig.Point(new Vector3(.7f,1.05f,.1f)),gripWeight);
   CurlFingers(rig.leftHand,true,gripWeight);CurlFingers(rig.rightHand,false,gripWeight);
   if(gripWeight>.98f)worstContact=Mathf.Max(worstContact,Mathf.Max(errL,errR));
   foreach(var bone in rig.bones)
   {if(loop&&bone!=rig.spine&&!bone.IsChildOf(rig.spine))continue;curves.Add(bone,t*seconds,!loop&&bone==rig.hips);}
  }
  var clip=new AnimationClip{name=name,legacy=true,frameRate=Fps,wrapMode=motion==Motion.Carry?WrapMode.Loop:WrapMode.ClampForever};curves.Write(clip);clip.EnsureQuaternionContinuity();
  var settings=AnimationUtility.GetAnimationClipSettings(clip);settings.loopTime=motion==Motion.Carry;settings.loopBlend=motion==Motion.Carry;AnimationUtility.SetAnimationClipSettings(clip,settings);
  var result=SaveClip(clip,Path.Combine(directory,name+".anim"));
  int bindings=AnimationUtility.GetCurveBindings(result).Length;if(bindings<20)throw new InvalidOperationException("Refusing an empty cargo motion: "+name);
  string measured=ValidateMotion(rig,before,idle,result,motion);
  records.Add("{\"name\":\""+name+"\",\"seconds\":"+seconds.ToString(System.Globalization.CultureInfo.InvariantCulture)+",\"bindings\":"+bindings+",\"worstCanonicalHandError\":"+worstContact.ToString(System.Globalization.CultureInfo.InvariantCulture)+","+measured+"}");
  return result;
 }
 static string ValidateMotion(Rig rig,Pose before,AnimationClip idle,AnimationClip clip,Motion motion)
 {
  before.Restore();idle.SampleAnimation(rig.root.gameObject,0);
  var hip=rig.hips.localPosition;var kneeL=rig.leftShin.localRotation;var kneeR=rig.rightShin.localRotation;
  float hipDisplacement=0,kneeChange=0;
  foreach(float phase in new[]{0,.25f,.36f,.60f,.74f,.95f})
  {
   before.Restore();idle.SampleAnimation(rig.root.gameObject,0);clip.SampleAnimation(rig.root.gameObject,clip.length*phase);
   hipDisplacement=Mathf.Max(hipDisplacement,Vector3.Distance(hip,rig.hips.localPosition));
   kneeChange=Mathf.Max(kneeChange,Quaternion.Angle(kneeL,rig.leftShin.localRotation),Quaternion.Angle(kneeR,rig.rightShin.localRotation));
  }
  bool low=motion==Motion.PickupLow||motion==Motion.PlaceLow;
  if(low&&(hipDisplacement<.04f||kneeChange<3))throw new InvalidOperationException("Generated "+clip.name+" failed skeletal sampling: hips and knees must visibly bend.");
  if(motion==Motion.Carry)
  {
   var bindings=AnimationUtility.GetCurveBindings(clip);var legPaths=new[]{rig.hips,rig.leftThigh,rig.leftShin,rig.leftFoot,rig.rightThigh,rig.rightShin,rig.rightFoot}.Select(t=>AnimationUtility.CalculateTransformPath(t,rig.root)).ToArray();
   if(bindings.Any(b=>legPaths.Contains(b.path)))throw new InvalidOperationException("Carry overlay must leave the player's walking legs and hips untouched.");
  }
  before.Restore();
  return "\"sampledHipDisplacement\":"+hipDisplacement.ToString(System.Globalization.CultureInfo.InvariantCulture)+",\"sampledKneeDegrees\":"+kneeChange.ToString(System.Globalization.CultureInfo.InvariantCulture);
 }
 /// Read-only measurements for the supported side stance. Crate base is floor+.15m;
 /// PlayerMotor's settled root is floor+.03m, so its local base is .12m.
 public static object ProbeLowReach(PlayerMotor player,float hipForward=LowHipForward,float squat=.52f,float hipAngle=30,float spineAngle=12,float distance=LowContactDistance)
 {
  if(!player||!player.actor||!player.actor.idle)throw new ArgumentException("The current hero is required.");
  var actor=player.actor;var animationRoot=actor.animationSource?actor.animationSource.transform:actor.transform;
  var before=new Pose(player.transform);var rig=new Rig(animationRoot,player.transform);rig.frame=Quaternion.Euler(0,player.visual?player.visual.eulerAngles.y:player.transform.eulerAngles.y,0);
  try
  {
   actor.idle.SampleAnimation(animationRoot.gameObject,0);
   var feetL=rig.leftFoot.position;var feetR=rig.rightFoot.position;var footRotL=rig.leftFoot.rotation;var footRotR=rig.rightFoot.rotation;
   var kneeL=rig.leftShin.localRotation;var kneeR=rig.rightShin.localRotation;
   rig.hips.position+=Vector3.down*squat+rig.frame*Vector3.forward*hipForward;var axis=rig.frame*Vector3.right;
   rig.hips.rotation=Quaternion.AngleAxis(hipAngle,axis)*rig.hips.rotation;rig.spine.rotation=Quaternion.AngleAxis(spineAngle,axis)*rig.spine.rotation;
   var footErrorL=CargoCarryPose.SolveTwoBone(rig.leftThigh,rig.leftShin,rig.leftFoot,feetL,rig.Point(new Vector3(-.25f,.5f,.55f)),1,footRotL);
   var footErrorR=CargoCarryPose.SolveTwoBone(rig.rightThigh,rig.rightShin,rig.rightFoot,feetR,rig.Point(new Vector3(.25f,.5f,.55f)),1,footRotR);
   var box=new Vector3(0,.12f,distance);var leftTarget=rig.Point(box+new Vector3(-.27f,.26f,-.14f));var rightTarget=rig.Point(box+new Vector3(.27f,.26f,-.14f));
   var reachL=Vector3.Distance(rig.leftUpper.position,rig.leftLower.position)+Vector3.Distance(rig.leftLower.position,rig.leftHand.position);
   var reachR=Vector3.Distance(rig.rightUpper.position,rig.rightLower.position)+Vector3.Distance(rig.rightLower.position,rig.rightHand.position);
   var rawL=Vector3.Distance(rig.leftUpper.position,leftTarget);var rawR=Vector3.Distance(rig.rightUpper.position,rightTarget);
   var leftError=CargoCarryPose.SolveTwoBone(rig.leftUpper,rig.leftLower,rig.leftHand,leftTarget,rig.Point(new Vector3(-.7f,1.05f,.1f)));
   var rightError=CargoCarryPose.SolveTwoBone(rig.rightUpper,rig.rightLower,rig.rightHand,rightTarget,rig.Point(new Vector3(.7f,1.05f,.1f)));
   return new{hipForward,squat,hipAngle,spineAngle,distance,leftError,rightError,footErrorL,footErrorR,reachL,reachR,rawL,rawR,kneeL=Quaternion.Angle(kneeL,rig.leftShin.localRotation),kneeR=Quaternion.Angle(kneeR,rig.rightShin.localRotation)};
  }
  finally{before.Restore();}
 }
 public static object ProbeAuthoredContact(PlayerMotor player,AnimationClip clip,float phase=.36f,float distance=.70f,float baseHeight=.12f,float yaw=0)
 {
  var actor=player.actor;var animationRoot=actor.animationSource?actor.animationSource.transform:actor.transform;
  var before=new Pose(player.transform);
  try
  {
   if(player.visual)player.visual.rotation=Quaternion.Euler(0,yaw,0);
   var rig=new Rig(animationRoot,player.transform);rig.frame=Quaternion.Euler(0,yaw,0);
   actor.idle.SampleAnimation(animationRoot.gameObject,0);var hip=rig.hips.position;var feetL=rig.leftFoot.position;var feetR=rig.rightFoot.position;
   clip.SampleAnimation(animationRoot.gameObject,clip.length*phase);
   var box=new Vector3(0,baseHeight,distance);var leftTarget=rig.Point(box+new Vector3(-.27f,.26f,-.14f));var rightTarget=rig.Point(box+new Vector3(.27f,.26f,-.14f));
   var hipShift=Quaternion.Inverse(rig.frame)*(rig.hips.position-hip);var shoulderL=Quaternion.Inverse(rig.frame)*(rig.leftUpper.position-rig.origin);var shoulderR=Quaternion.Inverse(rig.frame)*(rig.rightUpper.position-rig.origin);
   var reachL=Vector3.Distance(rig.leftUpper.position,rig.leftLower.position)+Vector3.Distance(rig.leftLower.position,rig.leftHand.position);
   var reachR=Vector3.Distance(rig.rightUpper.position,rig.rightLower.position)+Vector3.Distance(rig.rightLower.position,rig.rightHand.position);
   var rawL=Vector3.Distance(rig.leftUpper.position,leftTarget);var rawR=Vector3.Distance(rig.rightUpper.position,rightTarget);
   var leftError=CargoCarryPose.SolveTwoBone(rig.leftUpper,rig.leftLower,rig.leftHand,leftTarget,rig.Point(new Vector3(-.7f,1.05f,.1f)));
   var rightError=CargoCarryPose.SolveTwoBone(rig.rightUpper,rig.rightLower,rig.rightHand,rightTarget,rig.Point(new Vector3(.7f,1.05f,.1f)));
   return new{clip=clip.name,phase,distance,baseHeight,yaw,hipShift=new[]{hipShift.x,hipShift.y,hipShift.z},shoulderL=new[]{shoulderL.x,shoulderL.y,shoulderL.z},shoulderR=new[]{shoulderR.x,shoulderR.y,shoulderR.z},leftError,rightError,footErrorL=Vector3.Distance(rig.leftFoot.position,feetL),footErrorR=Vector3.Distance(rig.rightFoot.position,feetR),reachL,reachR,rawL,rawR};
  }
  finally{before.Restore();}
 }
 static void CurlFingers(Transform hand,bool left,float weight)
 {
  if(!hand||weight<=0)return;var bones=hand.GetComponentsInChildren<Transform>(true);
  Transform Base(string n)=>bones.FirstOrDefault(t=>t.name.IndexOf(n,StringComparison.OrdinalIgnoreCase)>=0&&(t.name.EndsWith("1",StringComparison.Ordinal)||t.name.Contains("_01_")));
  var index=Base("index");var pinky=Base("pinky");if(!index||!pinky)return;
  var normal=Vector3.Cross(index.position-hand.position,pinky.position-hand.position).normalized*(left?1:-1);
  foreach(var bone in bones)
  {
   if(bone==hand)continue;
   bool finger=bone.name.IndexOf("thumb",StringComparison.OrdinalIgnoreCase)>=0||bone.name.IndexOf("index",StringComparison.OrdinalIgnoreCase)>=0||bone.name.IndexOf("middle",StringComparison.OrdinalIgnoreCase)>=0||bone.name.IndexOf("ring",StringComparison.OrdinalIgnoreCase)>=0||bone.name.IndexOf("pinky",StringComparison.OrdinalIgnoreCase)>=0;
   if(!finger)continue;
   bool heroFinger=bone.name.Contains("_01_")||bone.name.Contains("_02_")||bone.name.Contains("_03_");
   // The current hero's documented finger roll closes about +X, including the distal joints.
   // Rodin raw-name rigs derive the curl from their actual palm and child direction.
   var axis=Vector3.right;
   if(!heroFinger)
   {
    if(bone.childCount==0)continue;
    var tangent=bone.GetChild(0).localPosition.normalized;var palm=bone.InverseTransformDirection(normal);axis=Vector3.Cross(tangent,palm);
   }
   if(axis.sqrMagnitude>.00001f)bone.localRotation*=Quaternion.AngleAxis((bone.name.IndexOf("thumb",StringComparison.OrdinalIgnoreCase)>=0?12:24)*weight,axis.normalized);
  }
 }
 /// Driver caller places the owner near its seated datum and supplies an actual whole-body pose callback.
 public static AnimationClip[] BuildDriverClips(PlayerMotor player,Transform animationRoot,string outputDirectory,Action<float> sampleDriverPose)
 {
  if(!player||!player.actor||!player.actor.idle||!animationRoot||sampleDriverPose==null)throw new ArgumentException("Driver authoring requires the actual hero idle, animation root and seated pose solver.");
  EnsureFolder(outputDirectory);var before=new Pose(animationRoot);var rig=new Rig(animationRoot,player.transform);var result=new AnimationClip[3];
  try
  {
   for(int k=0;k<3;k++)
   {
    string name=k==0?"enter_vehicle":k==1?"sit_drive":"exit_vehicle";float duration=k==1?1.6f:.8f;int frames=Mathf.CeilToInt(duration*Fps);var curves=new Curves(animationRoot);
    for(int i=0;i<=frames;i++)
    {
     float t=(float)i/frames;before.Restore();player.actor.idle.SampleAnimation(animationRoot.gameObject,0);
     sampleDriverPose(k==0?Smooth(t):k==1?1:1-Smooth(t));
     if(k==1&&rig.spine)rig.spine.rotation=Quaternion.AngleAxis(.45f*Mathf.Sin(2*Mathf.PI*t),rig.frame*Vector3.right)*rig.spine.rotation;
     foreach(var bone in rig.bones)curves.Add(bone,t*duration,bone==rig.hips);
    }
    var clip=new AnimationClip{name=name,legacy=true,frameRate=Fps,wrapMode=k==1?WrapMode.Loop:WrapMode.ClampForever};curves.Write(clip);clip.EnsureQuaternionContinuity();result[k]=SaveClip(clip,Path.Combine(outputDirectory,name+".anim"));
   }
  }
  finally{before.Restore();}
  AssetDatabase.SaveAssets();return result;
 }
 static float Smooth(float t){t=Mathf.Clamp01(t);return t*t*(3-2*t);}
 static AnimationClip SaveClip(AnimationClip clip,string path)
 {
  path=path.Replace('\\','/');var existing=AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
  if(existing){EditorUtility.CopySerialized(clip,existing);UnityEngine.Object.DestroyImmediate(clip);EditorUtility.SetDirty(existing);return existing;}
  AssetDatabase.CreateAsset(clip,path);return clip;
 }
 static void EnsureFolder(string directory)
 {
  directory=directory.Replace('\\','/').TrimEnd('/');if(!directory.StartsWith("Assets/",StringComparison.Ordinal))throw new ArgumentException("Animation output must be an Assets subfolder.");
  var parts=directory.Split('/');string current=parts[0];for(int i=1;i<parts.Length;i++){string next=current+"/"+parts[i];if(!AssetDatabase.IsValidFolder(next))AssetDatabase.CreateFolder(current,parts[i]);current=next;}
 }
}
