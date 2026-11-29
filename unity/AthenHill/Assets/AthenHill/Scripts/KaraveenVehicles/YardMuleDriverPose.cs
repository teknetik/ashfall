using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// A visible seated driver with real wrist/pedal contact. Optional authored clips supply entry/idle/exit motion.
 [DefaultExecutionOrder(850)]
 [DisallowMultipleComponent]
 public sealed class YardMuleDriverPose:MonoBehaviour
 {
  public PlayerMotor player;
  public Transform rigRoot,animationRoot;
  public AnimationClip enterClip,seatedClip,exitClip;
  public AnimationClip rightExitClip;
  [Min(.1f)]public float transitionSeconds=.7f;
  public bool IsTransitioning=>active&&(exiting||blend<.999f);
  public bool Active=>active;
  public float Weight=>blend;
  public bool Ready=>hips&&leftArm&&leftForearm&&leftHand&&rightArm&&rightForearm&&rightHand&&leftThigh&&leftShin&&leftFoot&&rightThigh&&rightShin&&rightFoot;
  public float LeftHandError {get;private set;}
  public float RightHandError {get;private set;}
  public float LeftFootError {get;private set;}
  public float RightFootError {get;private set;}
  public event Action ExitFinished;
  struct Rest {public Transform bone;public Vector3 position;public Quaternion rotation;}
  Rest[] rest=Array.Empty<Rest>();
  Transform hips,spine,leftArm,leftForearm,leftHand,rightArm,rightForearm,rightHand,leftThigh,leftShin,leftFoot,rightThigh,rightShin,rightFoot;
  YardMuleVehicle vehicle;
  Vector3 hipOffset,startFeet,exitFeet;
  Quaternion startFacing,exitFacing;
  float blend,clock;bool active,exiting,bound;

  public void Bind()
  {
   if(bound&&hips)return;
   if(!player)player=GetComponent<PlayerMotor>();
   if(!rigRoot&&player)rigRoot=player.visual;
   if(!rigRoot)rigRoot=transform;
   var bones=rigRoot.GetComponentsInChildren<Transform>(true);
   Transform Bone(params string[] names)=>bones.FirstOrDefault(t=>names.Any(n=>t.name==n||t.name.EndsWith(":"+n,StringComparison.Ordinal)));
   hips=Bone("Hips","Pelvis");spine=Bone("Spine","Spine1");
   leftArm=Bone("LeftArm");leftForearm=Bone("LeftForeArm");leftHand=Bone("LeftHand");
   rightArm=Bone("RightArm");rightForearm=Bone("RightForeArm");rightHand=Bone("RightHand");
   leftThigh=Bone("LeftUpLeg");leftShin=Bone("LeftLeg");leftFoot=Bone("LeftFoot");
   rightThigh=Bone("RightUpLeg");rightShin=Bone("RightLeg");rightFoot=Bone("RightFoot");
   rest=bones.Select(t=>new Rest{bone=t,position=t.localPosition,rotation=t.localRotation}).ToArray();
   if(player&&hips)hipOffset=Quaternion.Inverse(player.visual?player.visual.rotation:player.transform.rotation)*(hips.position-player.transform.position);
   if(!animationRoot&&player&&player.actor&&player.actor.animationSource)animationRoot=player.actor.animationSource.transform;
   if(!animationRoot)animationRoot=rigRoot;
   bound=true;
  }
  public void Begin(YardMuleVehicle owner,PlayerMotor who)
  {
   player=who;vehicle=owner;Bind();clock=0;blend=0;exiting=false;active=true;
   startFeet=player?player.transform.position:transform.position;
   startFacing=player&&player.visual?player.visual.rotation:transform.rotation;
  }
  public void SettleImmediately(YardMuleVehicle owner,PlayerMotor who)
  {
   vehicle=owner;player=who;Bind();active=true;exiting=false;clock=transitionSeconds;blend=1;
   if(player&&vehicle&&vehicle.seatHip)
   {
    player.transform.SetPositionAndRotation(SeatedRootPosition,vehicle.seatHip.rotation);
    if(player.visual)player.visual.rotation=vehicle.seatHip.rotation;
    RestoreBones();Pose(1);
   }
  }
  public void BeginExit(Vector3 feet,Quaternion facing)
  {
   if(!active)return;
   clock=0;exiting=true;exitFeet=feet;exitFacing=facing;
   startFeet=player.transform.position;startFacing=player.visual?player.visual.rotation:player.transform.rotation;
  }
  public void Cancel()
  {
   RestoreBones();active=false;exiting=false;blend=0;
  }
  void RestoreBones(){foreach(var r in rest)if(r.bone){r.bone.localPosition=r.position;r.bone.localRotation=r.rotation;}}
  public Vector3 SeatedRootPosition
  {
   get
   {
    var seat=vehicle?vehicle.seatHip:null;
    return seat?seat.position-seat.rotation*hipOffset:player?player.transform.position:transform.position;
   }
  }
  public void SetVehicleForPreview(YardMuleVehicle owner,PlayerMotor who){vehicle=owner;player=who;Bind();}
  /// Editor authoring callback: pose actual bones at current world anchors without moving the player's root.
  public void PreviewPose(float weight){Bind();RestoreBones();Pose(Mathf.Clamp01(weight));}
  void LateUpdate()
  {
   if(!active||!player||!vehicle||!vehicle.seatHip)return;
   bool waitingForDoor=vehicle.haulerMechanisms&&!vehicle.haulerMechanisms.DoorReadyForPose(exiting);
   if(!waitingForDoor||!IsTransitioning)clock+=Time.deltaTime;
   float t=Mathf.Clamp01(clock/Mathf.Max(.1f,transitionSeconds));float eased=t*t*(3-2*t);
   blend=exiting?1-eased:eased;
   RestoreBones();
   Vector3 destination=exiting?exitFeet:SeatedRootPosition;
   Quaternion facing=exiting?exitFacing:vehicle.seatHip.rotation;
   bool boardingPath=vehicle.haulerMechanisms&&vehicle.haulerMechanisms.HasBoardingPath;
   var p=boardingPath?vehicle.haulerMechanisms.BoardingPosition(t,startFeet,destination,exiting):Vector3.Lerp(startFeet,destination,eased);
   // A small actual climb arc avoids a linear foot slide through the running board.
   if(!boardingPath&&(!vehicle.session||!vehicle.session.reducedMotion))p+=vehicle.transform.up*(Mathf.Sin(t*Mathf.PI)*.12f);
   player.transform.SetPositionAndRotation(p,Quaternion.Slerp(startFacing,facing,eased));
   if(player.visual)player.visual.rotation=Quaternion.Slerp(startFacing,facing,eased);
   var clip=exiting?(vehicle.haulerMechanisms&&vehicle.haulerMechanisms.ExitingRight&&rightExitClip?rightExitClip:exitClip):blend<.999f?enterClip:seatedClip;
   if(clip&&animationRoot)
   {
    float sample=blend>.999f&&!exiting?Mathf.Repeat(clock,Mathf.Max(.01f,clip.length)):t*clip.length;
    clip.SampleAnimation(animationRoot.gameObject,sample);
   }
   // Authored clips already contain the eased hip/spine/limb pose. Applying its blend a second
   // time bends the spine twice and changes transition weight to 2w-w². Only settled contact
   // needs a live correction as the wheel moves; transitional clips own their skeletal motion.
   if(!clip)Pose(blend);
   else if(blend>=.999f)Pose(1,true);
   if(exiting&&t>=1)
   {
    RestoreBones();active=false;exiting=false;blend=0;player.transform.SetPositionAndRotation(exitFeet,exitFacing);
    if(player.visual)player.visual.rotation=exitFacing;
    ExitFinished?.Invoke();
   }
  }
  void Pose(float weight,bool contactOnly=false)
  {
   if(!Ready||!vehicle||weight<=.0001f)return;
   var root=player?player.transform:transform;
   if(!contactOnly&&vehicle.seatHip)hips.position=Vector3.Lerp(hips.position,vehicle.seatHip.position,weight);
   if(!contactOnly&&spine)spine.rotation=Quaternion.AngleAxis(5*weight,root.right)*spine.rotation;
   if(vehicle.leftHandTarget)LeftHandError=CargoCarryPose.SolveTwoBone(leftArm,leftForearm,leftHand,vehicle.leftHandTarget.position,root.TransformPoint(new Vector3(-.7f,.8f,.1f)),weight,vehicle.leftHandTarget.rotation);
   if(vehicle.rightHandTarget)RightHandError=CargoCarryPose.SolveTwoBone(rightArm,rightForearm,rightHand,vehicle.rightHandTarget.position,root.TransformPoint(new Vector3(.7f,.8f,.1f)),weight,vehicle.rightHandTarget.rotation);
   if(vehicle.leftPedal)LeftFootError=CargoCarryPose.SolveTwoBone(leftThigh,leftShin,leftFoot,vehicle.leftPedal.position,root.TransformPoint(new Vector3(-.28f,.8f,.8f)),weight,vehicle.leftPedal.rotation);
   if(vehicle.rightPedal)RightFootError=CargoCarryPose.SolveTwoBone(rightThigh,rightShin,rightFoot,vehicle.rightPedal.position,root.TransformPoint(new Vector3(.28f,.8f,.8f)),weight,vehicle.rightPedal.rotation);
   foreach(var r in rest)
   {
    if(!r.bone)continue;
    var n=r.bone.name.ToLowerInvariant();
    if((n.Contains("index")||n.Contains("middle")||n.Contains("ring")||n.Contains("pinky")||n.Contains("thumb"))&&
      (n.Contains("_01_")||n.Contains("_02_")||n.Contains("_03_")))
     r.bone.localRotation=r.rotation*Quaternion.AngleAxis((n.Contains("thumb")?22:43)*weight,Vector3.right);
   }
  }
  public object NativeSnapshot()=>new{active,exiting,weight=blend,transitioning=IsTransitioning,ready=Ready,
   leftHandError=LeftHandError,rightHandError=RightHandError,leftFootError=LeftFootError,rightFootError=RightFootError,
   clip=exiting?(exitClip?exitClip.name:"procedural_exit"):blend<.999f?(enterClip?enterClip.name:"procedural_enter"):(seatedClip?seatedClip.name:"procedural_seated")};
  void OnDisable(){if(active)Cancel();}
 }
}
