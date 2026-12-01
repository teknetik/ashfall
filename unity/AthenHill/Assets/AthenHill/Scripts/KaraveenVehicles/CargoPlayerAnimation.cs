using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Authored full-body clips drive pickup/place; a new upper-body carry loop overlays ordinary locomotion.
 /// Crate parent changes occur at hand contact/release, not when E is first pressed.
 [DefaultExecutionOrder(600)]
 [DisallowMultipleComponent]
 public sealed class CargoPlayerAnimation:MonoBehaviour
 {
  public enum MotionPhase { None,Reaching,Contact,Lifting,Placing,Releasing,Recovering,Carrying,Approaching }
  public GameSession session;
  public PlayerMotor motor;
  public Transform animationRoot;
  public CargoCarryPose contactPose;
  public Transform carrySocket;
  public AnimationClip pickupLow,carryBox,placeLow,loadBed,unloadBed;
  [Range(.15f,.6f)]public float pickupContact=.36f;
  [Range(.6f,.9f)]public float placementRelease=.74f;
  [Min(.5f)]public float fallbackPickupSeconds=1.35f,fallbackPlaceSeconds=1.25f;
  [Min(.1f)]public float maximumContactWait=.75f;
  [Min(1)]public float assistanceRange=5.5f,approachTimeout=8;
  public bool ContactWaiting {get;private set;}
  public bool Busy=>activeCrate;
  public bool HasAuthoredClips=>pickupLow&&carryBox&&placeLow&&loadBed&&unloadBed;
  public MotionPhase Phase {get;private set;}
  public float Normalized=>Busy?Mathf.Clamp01(elapsed/Mathf.Max(.01f,duration)):0;
  public string ClipName=>activeClip?activeClip.name:heldCrate&&carryBox?carryBox.name:null;
  public bool Attached {get;private set;}
  public int Contacts {get;private set;}
  public float LastContactPoseWeight {get;private set;}
  public float LastContactLeftError {get;private set;}=-1;
  public float LastContactRightError {get;private set;}=-1;
  public int LastContactSampleVersion {get;private set;}
  bool lastContactVerified;string lastContactKind;int lastContactIndex=-1;Vector3 lastContactPosition;
  public event Action Changed;
  public event Action ContactFailed;
  CargoCrateInteractable activeCrate,heldCrate;
  AnimationClip activeClip;
  Transform destination,originalParent;
  Vector3 originalLocalPosition,originalLocalScale,sourcePosition;
  Quaternion originalLocalRotation,sourceRotation;
  float elapsed,duration,workYaw;
  bool picking,released,previousBlocked;float? previousTalkYaw;bool previousTalkSnap;
  bool approaching;
  Vector3 handlingStance;
  Vector3[] handlingPath=Array.Empty<Vector3>();int approachPoint;
  float approachSeconds;
  Action contactAction,completeAction;
  float contactWaitSeconds;int contactPoseVersion;bool contactFramePrepared;
  Transform[] transitionBones=Array.Empty<Transform>();
  Vector3[] transitionPositions=Array.Empty<Vector3>();
  Quaternion[] transitionRotations=Array.Empty<Quaternion>();
  public bool BeginPickup(CargoCrateInteractable crate,bool fromBed,Action contacted=null,Action completed=null)
  {
   if(Busy||!crate||!carrySocket||!motor)return false;
   if(!SelectStance(crate,crate.transform.position))return false;
   picking=true;destination=carrySocket;activeClip=fromBed?unloadBed:pickupLow;
   duration=activeClip?Mathf.Max(.6f,activeClip.length):fallbackPickupSeconds;
   Begin(crate,contacted,completed);return true;
  }
  public bool BeginPlacement(CargoCrateInteractable crate,Transform seat,bool ontoBed,Action atRelease,Action completed=null,float approachRange=0)
  {
   if(Busy||!crate||!seat||!motor)return false;
   if(!SelectStance(crate,seat.position,approachRange))return false;
   picking=false;destination=seat;activeClip=ontoBed?loadBed:placeLow;
   duration=activeClip?Mathf.Max(.6f,activeClip.length):fallbackPlaceSeconds;
   Begin(crate,atRelease,completed);return true;
  }
  bool SelectStance(CargoCrateInteractable crate,Vector3 target,float approachRange=0)
  {
   handlingStance=motor.transform.position;approaching=false;approachSeconds=0;
   if(!Application.isPlaying)return true;
   if(!motor.Grounded||!CargoHandlingApproach.TrySelectPath(motor,crate,target,Mathf.Max(assistanceRange,approachRange),out handlingPath))return false;
   approachPoint=0;handlingStance=handlingPath[0];
   approaching=handlingPath.Length>1||Vector3.ProjectOnPlane(handlingStance-motor.transform.position,Vector3.up).magnitude>.08f;
   return true;
  }
  void Begin(CargoCrateInteractable crate,Action atContact,Action completed)
  {
   activeCrate=crate;contactAction=atContact;completeAction=completed;elapsed=0;released=false;Attached=!picking;ContactWaiting=false;contactWaitSeconds=0;contactFramePrepared=false;
   var t=crate.transform;originalParent=t.parent;originalLocalPosition=t.localPosition;originalLocalRotation=t.localRotation;originalLocalScale=t.localScale;sourcePosition=t.position;sourceRotation=t.rotation;
   previousBlocked=motor.Blocked;previousTalkYaw=motor.TalkYaw;previousTalkSnap=motor.TalkYawSnap;
   var face=Vector3.ProjectOnPlane((picking?t.position:destination.position)-motor.transform.position,Vector3.up);
   workYaw=face.sqrMagnitude>.00001f?Mathf.Atan2(face.x,face.z)*Mathf.Rad2Deg:(motor.visual?motor.visual.eulerAngles.y:motor.transform.eulerAngles.y);
   motor.Blocked=true;motor.TalkYaw=approaching?null:workYaw;motor.TalkYawSnap=false;
   motor.HandlingApproach=approaching?handlingStance:(Vector3?)null;
   // Start from the visible locomotion/idle frame rather than snapping to the baked idle's first frame.
   transitionBones=animationRoot?animationRoot.GetComponentsInChildren<SkinnedMeshRenderer>(true).SelectMany(s=>s.bones).Where(b=>b).Distinct().ToArray():Array.Empty<Transform>();
   transitionPositions=transitionBones.Select(b=>b.localPosition).ToArray();transitionRotations=transitionBones.Select(b=>b.localRotation).ToArray();
   crate.SetHandling(false,false);
   if(contactPose){contactPose.UseTorsoBase();contactPose.SetCrate(crate);contactPose.desiredWeight=0;contactPose.bendDegrees=0;}
   Phase=approaching?MotionPhase.Approaching:MotionPhase.Reaching;Changed?.Invoke();
  }
  public void SetHolding(CargoCrateInteractable crate)
  {heldCrate=crate;if(contactPose)contactPose.SetCrate(crate);if(!Busy)Phase=crate?MotionPhase.Carrying:MotionPhase.None;}
  bool Playing=>!session||session.HasStarted&&session.State==CityState.Play&&!PhotoMode.Active;
  void Update()=>Advance(Time.deltaTime);
  void Advance(float deltaTime)
  {
   if(!Busy)return;
   if(motor)motor.Blocked=true;
   if(!Playing){if(motor)motor.HandlingApproach=null;return;}
   if(approaching)
   {
    approachSeconds+=Mathf.Max(0,deltaTime);
    if(approachSeconds>=approachTimeout){AbortContact();return;}
    motor.HandlingApproach=handlingStance;motor.TalkYaw=null;
    // A route corner can be rounded, but the final stance is the reach plan:
    // stopping several centimetres short can leave a low tray beyond the hands.
    float arrival=approachPoint==handlingPath.Length-1?.015f:.08f;
    if(Vector3.ProjectOnPlane(motor.transform.position-handlingStance,Vector3.up).magnitude>arrival||!motor.Grounded)return;
    if(++approachPoint<handlingPath.Length){handlingStance=handlingPath[approachPoint];motor.HandlingApproach=handlingStance;return;}
    approaching=false;motor.HandlingApproach=null;
    sourcePosition=activeCrate.transform.position;sourceRotation=activeCrate.transform.rotation;
    var facing=Vector3.ProjectOnPlane((picking?activeCrate.transform.position:destination.position)-motor.transform.position,Vector3.up);
    if(facing.sqrMagnitude>.00001f)workYaw=Mathf.Atan2(facing.x,facing.z)*Mathf.Rad2Deg;
    motor.TalkYaw=workYaw;
    // Blend from the walking frame that the player actually reached.
    transitionPositions=transitionBones.Select(b=>b?b.localPosition:Vector3.zero).ToArray();
    transitionRotations=transitionBones.Select(b=>b?b.localRotation:Quaternion.identity).ToArray();
    Phase=MotionPhase.Reaching;
   }
   if(motor){motor.TalkYaw=workYaw;motor.TalkYawSnap=false;}
   bool pending=picking?!Attached:!released;
   float contact=picking?pickupContact:placementRelease;
   bool needsContact=activeClip&&contactPose&&contactPose.Ready;
   if(ContactWaiting)
   {
    elapsed=contact*duration;
    if(contactFramePrepared&&contactPose&&contactPose.Ready&&contactPose.SampleVersion>contactPoseVersion&&contactPose.Weight>=.98f&&ClockMath.Finite(contactPose.LeftError)&&ClockMath.Finite(contactPose.RightError)&&contactPose.LeftError<=.08f&&contactPose.RightError<=.08f)
    {ContactWaiting=false;CommitContact();return;}
    contactWaitSeconds+=Mathf.Max(0,deltaTime);
    if(contactWaitSeconds>=maximumContactWait)AbortContact();
    return;
   }
   elapsed=Mathf.Min(duration,elapsed+Mathf.Max(0,deltaTime));
   float t=Normalized;
   if(pending&&t>=contact&&needsContact)
   {
    elapsed=contact*duration;ContactWaiting=true;contactWaitSeconds=0;contactFramePrepared=false;contactPoseVersion=contactPose.SampleVersion;Phase=MotionPhase.Contact;Changed?.Invoke();return;
   }
   if(picking)
   {
    if(!Attached&&t>=pickupContact)
    {
     CommitContact();
    }
    Phase=t<pickupContact?MotionPhase.Reaching:t<.84f?MotionPhase.Lifting:MotionPhase.Recovering;
   }
   else
   {
    if(!released&&t>=placementRelease)
    {
     CommitContact();
    }
    Phase=t<placementRelease?MotionPhase.Placing:t<.84f?MotionPhase.Releasing:MotionPhase.Recovering;
   }
   if(t>=1)Finish();
  }
  void CommitContact()
  {
   if(!activeCrate)return;
   lastContactVerified=activeClip&&contactPose&&contactPose.Ready;
   LastContactPoseWeight=contactPose?contactPose.Weight:0;LastContactLeftError=contactPose?contactPose.LeftError:-1;LastContactRightError=contactPose?contactPose.RightError:-1;LastContactSampleVersion=contactPose?contactPose.SampleVersion:0;
   lastContactKind=picking?"pickup":"placement";lastContactIndex=activeCrate.index;lastContactPosition=activeCrate.transform.position;
   if(picking){AttachPreservingWorld(activeCrate.transform,carrySocket);Attached=true;Phase=MotionPhase.Lifting;}
   else{Seat(activeCrate.transform,destination);released=true;Attached=false;heldCrate=null;Phase=MotionPhase.Releasing;}
   Contacts++;var callback=contactAction;contactAction=null;callback?.Invoke();Changed?.Invoke();
  }
  void AbortContact(){Cancel();ContactFailed?.Invoke();}
  void LateUpdate()
  {
   if(Busy)
   {
    if(approaching){PoseHeldCrate();return;}
    // FollowCamera clears conversation facing in its earlier LateUpdate. Keep the
    // handling target for the next motor tick until this cargo action finishes.
    if(motor){motor.TalkYaw=workYaw;motor.TalkYawSnap=false;}
    float t=Normalized;
    if(activeClip&&animationRoot)
    {
     activeClip.SampleAnimation(animationRoot.gameObject,Mathf.Min(activeClip.length,elapsed));
     float blend=Smooth(elapsed/.15f);
     if(blend<1)for(int i=0;i<transitionBones.Length;i++)if(transitionBones[i])
     {var bone=transitionBones[i];bone.localPosition=Vector3.Lerp(transitionPositions[i],bone.localPosition,blend);bone.localRotation=Quaternion.Slerp(transitionRotations[i],bone.localRotation,blend);}
    }
    if(picking&&Attached)
    {
     float lift=Smooth(Mathf.InverseLerp(pickupContact,.84f,t));
     activeCrate.transform.SetPositionAndRotation(Vector3.Lerp(sourcePosition,carrySocket.position,lift),Quaternion.Slerp(sourceRotation,carrySocket.rotation,lift));
    }
    else if(!picking&&!released)
    {
     float place=Smooth(Mathf.InverseLerp(.14f,placementRelease,t));
     activeCrate.transform.SetPositionAndRotation(Vector3.Lerp(sourcePosition,destination.position,place),Quaternion.Slerp(sourceRotation,destination.rotation,place));
    }
    if(contactPose)
    {
     contactPose.SetCrate(activeCrate);
     float liftRecovery=1-Smooth(Mathf.InverseLerp(pickupContact,.84f,t));
     // The stock low-pickup clip was authored for a raised provision case.
     // A floor-level tray needs a small additional torso reach; ease it out
     // as the existing clip lifts the load, keeping the feet planted.
     bool lowPickup=picking&&motor&&sourcePosition.y+activeCrate.gripHeight-motor.transform.position.y<.34f;
     contactPose.bendDegrees=activeClip?(lowPickup?8*liftRecovery:0):(picking?22*liftRecovery:16*Smooth(Mathf.InverseLerp(.15f,placementRelease,t)));
     contactPose.desiredWeight=picking?Smooth(Mathf.InverseLerp(.06f,pickupContact,t)):1-Smooth(Mathf.InverseLerp(placementRelease,1,t));
     if(ContactWaiting)contactPose.desiredWeight=1;
    }
    if(ContactWaiting)contactFramePrepared=true;
    return;
   }
   PoseHeldCrate();
  }
  void PoseHeldCrate()
  {
   if(!heldCrate)return;
   if(carryBox&&animationRoot)carryBox.SampleAnimation(animationRoot.gameObject,Mathf.Repeat(Time.time,Mathf.Max(.01f,carryBox.length)));
   if(contactPose){contactPose.SetCrate(heldCrate);contactPose.desiredWeight=1;contactPose.bendDegrees=0;}
  }
  static float Smooth(float t){t=Mathf.Clamp01(t);return t*t*(3-2*t);}
  void Finish()
  {
   var crate=activeCrate;
   if(picking&&!Attached||!picking&&!released){AbortContact();return;}
   if(picking){Seat(crate.transform,carrySocket);heldCrate=crate;Attached=true;}
   activeCrate=null;activeClip=null;Phase=heldCrate?MotionPhase.Carrying:MotionPhase.None;
   RestoreMotor();if(contactPose)contactPose.SetCrate(heldCrate);
   var callback=completeAction;contactAction=completeAction=null;callback?.Invoke();Changed?.Invoke();
  }
  public void Cancel()
  {
   if(activeCrate)
   {var t=activeCrate.transform;t.SetParent(originalParent,false);t.localPosition=originalLocalPosition;t.localRotation=originalLocalRotation;t.localScale=originalLocalScale;}
   bool hadAction=Busy;activeCrate=heldCrate=null;activeClip=null;contactAction=completeAction=null;Attached=false;released=false;Phase=MotionPhase.None;ContactWaiting=false;contactWaitSeconds=0;contactFramePrepared=false;approaching=false;
   if(hadAction)RestoreMotor();if(contactPose)contactPose.SetCrate(null);Changed?.Invoke();
  }
  void RestoreMotor()
  {
   if(!motor)return;motor.HandlingApproach=null;motor.Blocked=session?session.State!=CityState.Play||previousBlocked:previousBlocked;motor.TalkYaw=previousTalkYaw;motor.TalkYawSnap=previousTalkSnap;
  }
  void OnDisable()=>Cancel();
  static void AttachPreservingWorld(Transform item,Transform parent)
  {var scale=item.lossyScale;item.SetParent(parent,true);SetWorldScale(item,scale);}
  static void Seat(Transform item,Transform seat)
  {var scale=item.lossyScale;item.SetParent(seat,false);item.localPosition=Vector3.zero;item.localRotation=Quaternion.identity;SetWorldScale(item,scale);}
  static void SetWorldScale(Transform item,Vector3 scale)
  {var parent=item.parent?item.parent.lossyScale:Vector3.one;item.localScale=new Vector3(scale.x/Mathf.Max(.0001f,Mathf.Abs(parent.x)),scale.y/Mathf.Max(.0001f,Mathf.Abs(parent.y)),scale.z/Mathf.Max(.0001f,Mathf.Abs(parent.z)));}
  public object NativeSnapshot()=>new{busy=Busy,phase=Phase.ToString(),progress=Normalized,clip=ClipName,authoredClips=HasAuthoredClips,attached=Attached,contacts=Contacts,contactWaiting=ContactWaiting,contactWaitSeconds,poseWeight=contactPose?contactPose.Weight:0,leftHandError=contactPose?contactPose.LeftError:-1,rightHandError=contactPose?contactPose.RightError:-1,
   pose=contactPose?contactPose.NativeSnapshot():null,
   lastContact=new{count=Contacts,verified=lastContactVerified,kind=lastContactKind,index=lastContactIndex,poseWeight=LastContactPoseWeight,leftHandError=LastContactLeftError,rightHandError=LastContactRightError,sampleVersion=LastContactSampleVersion,position=new[]{lastContactPosition.x,lastContactPosition.y,lastContactPosition.z}}};
 }
}
