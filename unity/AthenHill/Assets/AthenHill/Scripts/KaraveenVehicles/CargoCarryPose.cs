using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Arms meet actual crate grips after stock animation. Bone lengths and skinning stay those of the Rodin/hero rig.
 [DefaultExecutionOrder(700)]
 [DisallowMultipleComponent]
 public sealed class CargoCarryPose:MonoBehaviour
 {
  [Serializable]public sealed class Arm
  {
   public Transform upper,lower,hand;
   [Tooltip("Elbow pole, in worker/player root local coordinates.")]public Vector3 elbowPole;
   [NonSerialized]public Vector3 localPalm,localFingers;
  }
  public Transform rigRoot,spine,bodyFrame;
  [Tooltip("Use the actor's left/right sides for a four-sided box, so a side load does not put one wrist on the far face.")]
  public bool gripsFollowActorFacing;
  public Arm left=new Arm{elbowPole=new Vector3(-.65f,1.0f,.05f)},right=new Arm{elbowPole=new Vector3(.65f,1.0f,.05f)};
  [Range(0,1)]public float desiredWeight;
  [Min(.01f)]public float blendSeconds=.16f;
  [Tooltip("A small forward bend used for picking/placing. Zero during ordinary carrying.")]
  [Range(0,40)]public float bendDegrees;
  public bool alignPalms=true;
  public Transform target,leftTarget,rightTarget;
  public Vector3 leftOffset=new Vector3(-.27f,.26f,-.14f),rightOffset=new Vector3(.27f,.26f,-.14f);
  public bool Ready=>left.upper&&left.lower&&left.hand&&right.upper&&right.lower&&right.hand;
  public float LeftError {get;private set;}
  public float RightError {get;private set;}
  public float Weight=>weight;
  public int SampleVersion {get;private set;}
  public int SampleFrame {get;private set;}=-1;
  float weight;bool bound;
  public void Bind()
  {
   if(bound&&Ready)return;
   var root=rigRoot?rigRoot:transform;var bones=root.GetComponentsInChildren<Transform>(true);
   Transform Bone(string name)=>bones.FirstOrDefault(b=>b.name==name||b.name.EndsWith(":"+name,StringComparison.Ordinal));
   if(!left.upper)left.upper=Bone("LeftArm");if(!left.lower)left.lower=Bone("LeftForeArm");if(!left.hand)left.hand=Bone("LeftHand");
   if(!right.upper)right.upper=Bone("RightArm");if(!right.lower)right.lower=Bone("RightForeArm");if(!right.hand)right.hand=Bone("RightHand");
   if(!spine)spine=Bone("Spine");CaptureHand(left,true);CaptureHand(right,false);bound=true;
  }
  public void UseTorsoBase()
  {
   Bind();
   // This hero names the chain Hips/Spine02/Spine01/Spine. A lifting bend
   // belongs at its base, rather than rotating only the upper chest.
   while(spine&&spine.parent&&spine.parent.name.IndexOf("spine",StringComparison.OrdinalIgnoreCase)>=0
    &&left.upper&&right.upper&&left.upper.IsChildOf(spine.parent)&&right.upper.IsChildOf(spine.parent))spine=spine.parent;
  }
  static void CaptureHand(Arm arm,bool isLeft)
  {
   if(!arm.hand)return;
   var bones=arm.hand.GetComponentsInChildren<Transform>(true);
   Transform Finger(string name)=>bones.FirstOrDefault(t=>t.name.IndexOf(name,StringComparison.OrdinalIgnoreCase)>=0&&(t.name.EndsWith("1",StringComparison.Ordinal)||t.name.Contains("_01_")));
   var i=Finger("index");var m=Finger("middle");var p=Finger("pinky");
   if(i&&m&&p)
   {
    var fingers=m.position-arm.hand.position;var palm=Vector3.Cross(i.position-arm.hand.position,p.position-arm.hand.position)*(isLeft?1:-1);
    arm.localFingers=arm.hand.InverseTransformDirection(fingers.normalized);arm.localPalm=arm.hand.InverseTransformDirection(palm.normalized);
   }
  }
  public void SetCrate(CargoCrateInteractable crate)
  {
   if(!crate){desiredWeight=0;return;}
   SetTarget(crate.transform,crate.leftGrip,crate.rightGrip);
   leftOffset=new Vector3(-crate.halfWidth,crate.gripHeight,crate.gripForwardOffset);rightOffset=new Vector3(crate.halfWidth,crate.gripHeight,crate.gripForwardOffset);
  }
  public void SetTarget(Transform crate,Transform leftGrip=null,Transform rightGrip=null)
  {target=crate;leftTarget=leftGrip;rightTarget=rightGrip;desiredWeight=crate?1:0;Bind();}
  void LateUpdate()=>ApplyPose(Time.deltaTime);
  void ApplyPose(float deltaTime)
  {
   Bind();float wanted=target&&target.gameObject.activeInHierarchy?desiredWeight:0;
   weight=Mathf.MoveTowards(weight,wanted,Mathf.Max(0,deltaTime)/Mathf.Max(.01f,blendSeconds));
   if(weight<=.0001f||!target||!Ready)return;
   if(spine&&bendDegrees!=0)spine.rotation=Quaternion.AngleAxis(bendDegrees*weight,bodyFrame?bodyFrame.right:transform.right)*spine.rotation;
   LeftError=SolveArm(left,leftTarget,leftOffset,true);
   RightError=SolveArm(right,rightTarget,rightOffset,false);
   SampleVersion++;
   SampleFrame=Time.frameCount;
  }
  float SolveArm(Arm arm,Transform grip,Vector3 fallback,bool isLeft)
  {
   var frame=GripFrame;
   Vector3 point=GripPoint(grip,fallback);
   Quaternion? rotation=null;
   if(alignPalms)
   {
    if(grip)rotation=grip.rotation;
    else if(arm.localPalm.sqrMagnitude>.5f&&arm.localFingers.sqrMagnitude>.5f)
    {
     var inward=frame.right*(isLeft?1:-1);
     rotation=Quaternion.LookRotation(inward,-target.up)*Quaternion.Inverse(Quaternion.LookRotation(arm.localPalm,arm.localFingers));
    }
   }
   return SolveTwoBone(arm.upper,arm.lower,arm.hand,point,(bodyFrame?bodyFrame:transform).TransformPoint(arm.elbowPole),weight,rotation);
  }
  Transform GripFrame=>gripsFollowActorFacing?(bodyFrame?bodyFrame:transform):target;
  Vector3 GripPoint(Transform grip,Vector3 fallback)=>grip?grip.position:target.position+GripFrame.right*fallback.x+target.up*fallback.y+GripFrame.forward*fallback.z;
  static float[] Position(Vector3 p)=>new[]{p.x,p.y,p.z};
  object ArmSnapshot(Arm arm,Transform grip,Vector3 fallback)
  {
   if(!target||!arm.upper||!arm.lower||!arm.hand)return null;
   var point=GripPoint(grip,fallback);
   return new{shoulder=Position(arm.upper.position),elbow=Position(arm.lower.position),hand=Position(arm.hand.position),target=Position(point),
    armLength=Vector3.Distance(arm.upper.position,arm.lower.position)+Vector3.Distance(arm.lower.position,arm.hand.position),
    requiredReach=Vector3.Distance(arm.upper.position,point),actualError=Vector3.Distance(arm.hand.position,point)};
  }
  public object NativeSnapshot()=>new{bendDegrees,weight,gripsFollowActorFacing,spineName=spine?spine.name:null,spine=spine?Position(spine.position):null,
   bodyForward=GripFrame?Position(GripFrame.forward):null,left=ArmSnapshot(left,leftTarget,leftOffset),right=ArmSnapshot(right,rightTarget,rightOffset)};
  /// Reusable world-space two-bone solve. pole is a world POINT; the optional end rotation is a world orientation.
  /// Returns distance from the actual end joint to the requested point, including any unavoidable reach clamp.
  public static float SolveTwoBone(Transform upper,Transform lower,Transform end,Vector3 target,Vector3 pole,float weight=1,Quaternion? endRotation=null)
  {
   if(!upper||!lower||!end)return float.PositiveInfinity;
   weight=Mathf.Clamp01(weight);if(weight<=.0001f)return Vector3.Distance(end.position,target);
   var a=upper.position;var b=lower.position;var c=end.position;
   float ab=Vector3.Distance(a,b),bc=Vector3.Distance(b,c);if(ab<.0001f||bc<.0001f)return Vector3.Distance(c,target);
   var t=Vector3.Lerp(c,target,weight);var delta=t-a;float raw=delta.magnitude;
   var dir=raw>.00001f?delta/raw:(c-a).normalized;
   float d=Mathf.Clamp(raw,Mathf.Abs(ab-bc)+.0001f,ab+bc-.0001f);
   var bend=Vector3.ProjectOnPlane(pole-a,dir);
   if(bend.sqrMagnitude<.000001f)bend=Vector3.ProjectOnPlane(b-a,dir);
   if(bend.sqrMagnitude<.000001f)bend=Vector3.Cross(dir,Mathf.Abs(dir.y)<.9f?Vector3.up:Vector3.right);
   bend.Normalize();
   float along=(ab*ab-bc*bc+d*d)/(2*d),height=Mathf.Sqrt(Mathf.Max(0,ab*ab-along*along));
   var elbow=a+dir*along+bend*height;
   upper.rotation=Quaternion.FromToRotation(b-a,elbow-a)*upper.rotation;
   b=lower.position;c=end.position;
   lower.rotation=Quaternion.FromToRotation(c-b,a+dir*d-b)*lower.rotation;
   if(endRotation.HasValue)end.rotation=Quaternion.Slerp(end.rotation,endRotation.Value,weight);
   return Vector3.Distance(end.position,target);
  }
 }
}
