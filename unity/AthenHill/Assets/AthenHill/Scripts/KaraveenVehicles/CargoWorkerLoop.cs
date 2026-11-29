using UnityEngine;
namespace AthenHill
{
 /// A rigged worker physically shuttles one separate crate between two authored work surfaces.
 /// Pick/place blends follow the crate with hand IK; no crate teleport/reset is hidden in the loop.
 public sealed class CargoWorkerLoop:MonoBehaviour
 {
  public enum WorkStage { PauseA,ReachA,LiftA,CarryToB,LowerB,PauseB,ReachB,LiftB,CarryToA,LowerA,ReturnEmpty,AwaitingCargo,ReturnForCargo }
  public GameSession session;
  public ActorAnimation actor;
  public CargoCarryPose carryPose;
  public Transform carrySocket,crate,leftGrip,rightGrip,sourceSeat,destinationSeat;
  [Tooltip("Grounded foot positions from source to destination. The route is walked in reverse on the return.")]
  public Transform[] route=new Transform[0];
  [Min(.1f)]public float speed=.75f;
  [Min(0)]public float sourcePause=3,destinationPause=8,startDelay;
  [Min(.1f)]public float reachSeconds=.6f,liftSeconds=.8f,placeSeconds=.8f;
  [Range(0,35)]public float workBendDegrees=18;
  [Min(0)]public float turnDegreesPerSecond=180;
  public LayerMask groundMask=~(1<<8);
  [Min(.05f)]public float groundProbeRise=.7f,groundProbeDistance=2;
  [Min(0)]public float playerYieldDistance=.65f;
  [Tooltip("Historical shuttle is retained only for recovery. Ordinary work delivers once and returns empty; another job requires cargo physically supplied to sourceSeat.")]
  [System.NonSerialized]public bool repeatLegacyShuttle;
  [System.NonSerialized]public ResidentRoutine offDutyRoutine;
  [System.NonSerialized]public float deliveryInspectionSeconds=22;
  public WorkStage Stage {get;private set;}
  public bool Carrying=>Stage==WorkStage.LiftA||Stage==WorkStage.CarryToB||Stage==WorkStage.LowerB||Stage==WorkStage.LiftB||Stage==WorkStage.CarryToA||Stage==WorkStage.LowerA;
  public int CompletedPlacements {get;private set;}
  public bool Ready=>crate&&sourceSeat&&destinationSeat&&carrySocket&&carryPose&&route!=null&&route.Length>=2;
  float seconds;int pointIndex;
  Vector3 crateFrom;Quaternion crateRotation;
  Vector3 crateScale;
  readonly RaycastHit[] groundHits=new RaycastHit[16];
  Renderer[] workerRenderers;
  void Start()
  {
   if(!actor)actor=GetComponentInChildren<ActorAnimation>();
   if(!carryPose)carryPose=GetComponentInChildren<CargoCarryPose>();
   if(!offDutyRoutine)offDutyRoutine=GetComponent<ResidentRoutine>();
   if(!Ready){enabled=false;Debug.LogWarning("Cargo worker lacks its authored crate/route/rig references: "+name,this);return;}
   for(int i=0;i<route.Length;i++)if(!route[i]){enabled=false;Debug.LogWarning("Cargo worker route has a missing point: "+name,this);return;}
   // The procedural reach adds a spine bend after animation. Its base pose must
   // refresh even when the worker is off camera, or those bends accumulate.
   if(actor&&actor.animationSource)actor.animationSource.cullingType=AnimationCullingType.AlwaysAnimate;
   workerRenderers=GetComponentsInChildren<Renderer>(true);
   transform.SetPositionAndRotation(route[0].position,route[0].rotation);
   crateScale=crate.lossyScale;Seat(sourceSeat);Stage=WorkStage.PauseA;seconds=-Mathf.Max(0,startDelay);
   carryPose.SetTarget(crate,leftGrip,rightGrip);carryPose.desiredWeight=0;carryPose.bendDegrees=0;
  }
  void Update()
  {
   if(!Ready)return;
   if(PhotoMode.Active||session&&(!session.HasStarted||session.State!=CityState.Play)){if(actor)actor.SetMotion(0,false,false);return;}
   Tick(Mathf.Min(.05f,Time.deltaTime));
  }
  void Tick(float dt)
  {
   seconds+=dt;
   switch(Stage)
   {
    case WorkStage.PauseA:IdleAt(sourceSeat);if(seconds>=sourcePause)Begin(WorkStage.ReachA);break;
    case WorkStage.ReachA:Reach(sourceSeat);if(seconds>=reachSeconds)BeginLift(WorkStage.LiftA);break;
    case WorkStage.LiftA:Lift();if(seconds>=liftSeconds){AttachCarry();pointIndex=1;Begin(WorkStage.CarryToB);}break;
    case WorkStage.CarryToB:if(Walk(dt,true))BeginPlace(WorkStage.LowerB);break;
    case WorkStage.LowerB:Place(destinationSeat);if(seconds>=placeSeconds){Seat(destinationSeat);CompletedPlacements++;Begin(WorkStage.PauseB);}break;
    case WorkStage.PauseB:
     IdleAt(destinationSeat);
     if(seconds>=(repeatLegacyShuttle?destinationPause:deliveryInspectionSeconds))
     {if(repeatLegacyShuttle)Begin(WorkStage.ReachB);else{pointIndex=route.Length-2;Begin(WorkStage.ReturnEmpty);}}
     break;
    case WorkStage.ReturnEmpty:
     if(Walk(dt,false)){Begin(WorkStage.AwaitingCargo);if(offDutyRoutine){offDutyRoutine.ResumeRoutine();offDutyRoutine.enabled=true;}}
     break;
    case WorkStage.ReturnForCargo:if(Walk(dt,false))Begin(WorkStage.PauseA);break;
    case WorkStage.AwaitingCargo:
     // Between real deliveries the worker can visit the tally/rest/trade area.
     // The cargo driver yields animation and movement ownership to that routine.
     if(!offDutyRoutine||!offDutyRoutine.enabled)IdleAt(sourceSeat);
     if(crate.parent==sourceSeat)
     {
      if(offDutyRoutine&&offDutyRoutine.enabled)
      {
       if(!offDutyRoutine.HasRequestedDestination)offDutyRoutine.RequestDestination(route[0].position);
       if(offDutyRoutine.AtRequestedDestination&&Vector3.Distance(transform.position,route[0].position)<2.2f)
       {offDutyRoutine.enabled=false;pointIndex=0;Begin(WorkStage.ReturnForCargo);}
      }
      else Begin(WorkStage.PauseA);
     }
     break;
    case WorkStage.ReachB:Reach(destinationSeat);if(seconds>=reachSeconds)BeginLift(WorkStage.LiftB);break;
    case WorkStage.LiftB:Lift();if(seconds>=liftSeconds){AttachCarry();pointIndex=route.Length-2;Begin(WorkStage.CarryToA);}break;
    case WorkStage.CarryToA:if(Walk(dt,false))BeginPlace(WorkStage.LowerA);break;
    case WorkStage.LowerA:Place(sourceSeat);if(seconds>=placeSeconds){Seat(sourceSeat);CompletedPlacements++;Begin(WorkStage.PauseA);}break;
   }
  }
  void Begin(WorkStage next){Stage=next;seconds=0;}
  void IdleAt(Transform seat){if(actor)actor.SetMotion(0,false,false);Face(seat.position,Time.deltaTime);carryPose.desiredWeight=0;carryPose.bendDegrees=0;}
  void Reach(Transform seat)
  {
   if(actor)actor.SetMotion(0,false,false);Face(seat.position,Time.deltaTime);
   carryPose.SetTarget(crate,leftGrip,rightGrip);carryPose.desiredWeight=Mathf.SmoothStep(0,1,seconds/reachSeconds);carryPose.bendDegrees=workBendDegrees;
  }
  void BeginLift(WorkStage next){crateFrom=crate.position;crateRotation=crate.rotation;crate.SetParent(transform.parent,true);Begin(next);}
  void Lift()
  {
   float t=Mathf.SmoothStep(0,1,Mathf.Clamp01(seconds/liftSeconds));
   crate.SetPositionAndRotation(Vector3.Lerp(crateFrom,carrySocket.position,t),Quaternion.Slerp(crateRotation,carrySocket.rotation,t));
   carryPose.desiredWeight=1;carryPose.bendDegrees=workBendDegrees*(1-t);
   if(actor)actor.SetMotion(0,false,false);
  }
  void AttachCarry(){Seat(carrySocket);carryPose.desiredWeight=1;carryPose.bendDegrees=0;}
  bool Walk(float dt,bool outward)
  {
   if(pointIndex<0||pointIndex>=route.Length)return true;
   Vector3 destination=route[pointIndex].position;Vector3 direction=Vector3.ProjectOnPlane(destination-transform.position,Vector3.up);
   if(session&&session.player&&Vector3.ProjectOnPlane(session.player.transform.position-transform.position,Vector3.up).sqrMagnitude<playerYieldDistance*playerYieldDistance)
   {if(actor)actor.SetMotion(0,false,false);return false;}
   float step=Mathf.Min(direction.magnitude,speed*dt);
   if(step>0)
   {
    var next=transform.position+direction.normalized*step;
    next.y=GroundHeight(next,transform.position.y);transform.position=next;Face(destination,dt);
   }
   if(actor)actor.SetMotion(dt>0?step/dt:0,false,false);
   carryPose.desiredWeight=Stage==WorkStage.ReturnEmpty||Stage==WorkStage.ReturnForCargo?0:1;carryPose.bendDegrees=0;
   if(direction.magnitude<=Mathf.Max(.025f,speed*dt)){pointIndex+=outward?1:-1;return pointIndex<0||pointIndex>=route.Length;}
   return false;
  }
  float GroundHeight(Vector3 point,float fallback)
  {
   int count=Physics.RaycastNonAlloc(point+Vector3.up*groundProbeRise,Vector3.down,groundHits,groundProbeDistance,groundMask,QueryTriggerInteraction.Ignore);
   float closest=float.MaxValue,height=fallback;
   for(int i=0;i<count;i++)
   {
    var hit=groundHits[i];if(!hit.collider||hit.normal.y<.65f||hit.collider.transform.IsChildOf(transform)||hit.collider.transform.IsChildOf(crate))continue;
    if(hit.distance<closest){closest=hit.distance;height=hit.point.y;}
   }
   return height;
  }
  void Face(Vector3 point,float dt)
  {
   var direction=Vector3.ProjectOnPlane(point-transform.position,Vector3.up);
   if(direction.sqrMagnitude>.00001f)transform.rotation=Quaternion.RotateTowards(transform.rotation,Quaternion.LookRotation(direction,Vector3.up),turnDegreesPerSecond*dt);
  }
  void BeginPlace(WorkStage next){crateFrom=crate.position;crateRotation=crate.rotation;crate.SetParent(transform.parent,true);Begin(next);}
  void Place(Transform seat)
  {
   if(actor)actor.SetMotion(0,false,false);Face(seat.position,Time.deltaTime);
   float t=Mathf.SmoothStep(0,1,Mathf.Clamp01(seconds/placeSeconds));
   crate.SetPositionAndRotation(Vector3.Lerp(crateFrom,seat.position,t),Quaternion.Slerp(crateRotation,seat.rotation,t));
   carryPose.desiredWeight=1;carryPose.bendDegrees=workBendDegrees*t;
  }
  void Seat(Transform seat)
  {
   crate.SetParent(seat,false);crate.localPosition=Vector3.zero;crate.localRotation=Quaternion.identity;
   var scale=seat.lossyScale;crate.localScale=new Vector3(crateScale.x/Mathf.Max(.0001f,Mathf.Abs(scale.x)),crateScale.y/Mathf.Max(.0001f,Mathf.Abs(scale.y)),crateScale.z/Mathf.Max(.0001f,Mathf.Abs(scale.z)));
  }
  bool AnyRendererVisible()
  {
   if(workerRenderers!=null)foreach(var renderer in workerRenderers)if(renderer&&renderer.isVisible)return true;
   return false;
  }
  public object NativeSnapshot()=>new{worker=name,stage=Stage.ToString(),carrying=Carrying,placements=CompletedPlacements,repeatLegacyShuttle,job=Stage==WorkStage.AwaitingCargo?"Waiting for supplied cargo":Stage==WorkStage.ReturnEmpty?"Returning empty":Stage==WorkStage.PauseB?"Inspecting delivered cargo":"Delivery",pointIndex,crate=crate?new[]{crate.position.x,crate.position.y,crate.position.z}:null,workerPosition=new[]{transform.position.x,transform.position.y,transform.position.z},poseReady=carryPose&&carryPose.Ready,leftHandError=carryPose?carryPose.LeftError:-1,rightHandError=carryPose?carryPose.RightError:-1,
   snapshotFrame=Time.frameCount,poseSampleFrame=carryPose?carryPose.SampleFrame:-1,poseSampleVersion=carryPose?carryPose.SampleVersion:0,poseWeight=carryPose?carryPose.Weight:0,poseBendDegrees=carryPose?carryPose.bendDegrees:0,
   animationCulling=actor&&actor.animationSource?actor.animationSource.cullingType.ToString():null,currentClip=actor?actor.CurrentClip:null,animationPlaying=actor&&actor.animationSource&&actor.animationSource.isPlaying,rendererVisible=AnyRendererVisible()};
 }
}
