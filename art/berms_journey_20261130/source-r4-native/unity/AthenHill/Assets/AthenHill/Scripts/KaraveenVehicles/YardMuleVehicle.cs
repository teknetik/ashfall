using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 [Serializable]
 public sealed class YardMuleState
 {
  public int version=1;
  public Vector3 position;
  public float yaw,condition=100;
  public bool motorUpgraded;
  public int windingBonusPercent; // Older installed motors used 15%.
  public int energyVersion;
  public float fuelMetres;
  public bool handlingUpgraded,rangeUpgraded,speedUpgraded;
 }

 /// Authored Karaveen vehicle controller. Original Mule defaults remain compatible; hauler binds six wheels explicitly.
 [DisallowMultipleComponent]
 public sealed partial class YardMuleVehicle:MonoBehaviour
 {
  [Serializable]public sealed class WheelBinding
  {
   public WheelCollider collider;
   public Transform visual,upright;
   public Transform[] lowerArms=Array.Empty<Transform>(),upperArms=Array.Empty<Transform>();
   public Transform shockBody,shockRod,coil,shockFoot;
   [NonSerialized]public Quaternion visualOffset,uprightOffset;
   [NonSerialized]public Vector3 uprightCentreOffset,baseWheelLocal;
   [NonSerialized]public Quaternion[] lowerRest,upperRest;
   [NonSerialized]public Vector3[] lowerOuter,upperOuter;
   [NonSerialized]public Vector3 topLocal,bottomLocal;
   [NonSerialized]public Quaternion bodyRest,rodRest,coilRest,footRest;
   [NonSerialized]public Vector3 coilScale;
   [NonSerialized]public int coilAxis;
   [NonSerialized]public float springLength;
  }
  // Current is deliberately the original mission Mule. Occupied driving is independent.
  static readonly List<YardMuleVehicle> registered=new List<YardMuleVehicle>();
  public static YardMuleVehicle[] Instances=>registered.Where(v=>v&&v.isActiveAndEnabled).ToArray();
  public static YardMuleVehicle ById(string id)
  {
   if(string.IsNullOrWhiteSpace(id))return null;
   var matches=Instances.Where(v=>v.vehicleId==id).Take(2).ToArray();return matches.Length==1?matches[0]:null;
  }
  public static YardMuleVehicle Current {get;private set;}
  public string vehicleId="yard_mule",displayName="Yard Mule";
  public bool IsPrimary=>vehicleId=="yard_mule";
  [Min(.1f)]public float axleReference=2.04f,halfTrack=.69f;
  public float drivingCameraBoom=5.5f,drivingCameraMaximum=8,drivingCameraFocusHeight=1.2f,drivingCameraMinimum=2.8f;
  public Transform steeringVisualOverride;
  public Vector3 steeringVehicleAxis=new Vector3(0,.940376f,-.340136f);
  public Vector3 savedEnvelopeCentre=new Vector3(80,1,32.5f),savedEnvelopeSize=new Vector3(40,4,65);
  public Vector3 bodyQueryCentre=new Vector3(0,1.05f,0),bodyQueryHalfSize=new Vector3(.66f,.62f,1.59f);
  public Vector3 fallbackLeftExit=new Vector3(-1.65f,0,0),fallbackRightExit=new Vector3(1.65f,0,0),fallbackRearExit=new Vector3(0,0,-2.6f);
  public bool RequireAllWheelSupport=>!IsPrimary;
  public RoadHaulerMechanisms haulerMechanisms;
  public bool allowRearDismount=true;
  public float[] underbodyXs={-.38f,.38f},underbodyZs={-.85f,0,.85f};
  public float underbodyProbeY=.39f;
  public Vector3 snapshotBodyHalfSize=new Vector3(.64f,.62f,1.57f);
  string ShortName=>IsPrimary?"Mule":displayName;
  KaraveenCargoMission handlingMission;
  KaraveenCargoMission HandlingMission=>mission?mission:handlingMission?handlingMission:(handlingMission=FindAnyObjectByType<KaraveenCargoMission>());
  public bool CargoHandlingBlocked=>HandlingMission&&(HandlingMission.CarryingCrate||HandlingMission.HandlingCargo);
  public static YardMuleVehicle Driven {get;private set;}
  /// Durable vehicle changes; the save owner coalesces these with inventory/cargo notifications.
  public event Action Changed;
  public GameSession session;
  public PlayerMotor player;
  public GameInput input;
  public FollowCamera follow;
  public Rigidbody body;
  public KaraveenCargoMission mission;
  public WorldInteractable entry;
  public int entryPriority=50;
  public YardMuleDriverPose driverPose;
  public AudioSource motorAudio;
  public Transform seatHip,leftHandTarget,rightHandTarget,leftPedal,rightPedal,entryStep,leftExit,rightExit,cameraTarget,depot;
  public WheelBinding[] wheels=new WheelBinding[4];
  [Min(1)]public float baseMass=700,motorTorque=500,brakeTorque=3000;
  [Min(.1f)]public float maxForwardSpeed=6,maxReverseSpeed=3;
  [Range(5,45)]public float maxSteerAngle=24;
  [Range(10,240)]public float steeringWheelDegrees=65;
  [Min(0)]public float steerRate=90,antiRoll=4200;
  public Vector3 centreOfMass=new Vector3(0,.46f,0);
  public LayerMask groundMask=~(1<<8);
  [Min(.1f)]public float maxExitSpeed=.35f,entryRange=2.8f;
  [SerializeField,Range(0,100)]float condition=100;
  [SerializeField]bool motorUpgraded;
  public bool IsOccupied {get;private set;}
  public bool Parked=>SpeedMps<=maxExitSpeed;
  public float SpeedMps=>body?body.linearVelocity.magnitude:0;
  public float Condition=>condition;
  public bool MotorUpgraded=>motorUpgraded;
  float appliedThrottle;
  int windingBonusPercent; // Zero identifies an original factory motor, including after another save.
  public bool HasFittedWinding=>motorUpgraded&&windingBonusPercent>0;
  public int PullBonusPercent=>HasFittedWinding?windingBonusPercent:motorUpgraded?15:0;
  public bool HasBetterWinding(CraftingModel craft)=>session&&session.Shop!=null&&craft!=null&&craft.FinishedAtBench(YardMuleService.CoilRecipe)
   &&session.Shop.Quantity(YardMuleService.CoilItem)>0&&WindingBonus(craft.BestCarried(YardMuleService.CoilItem))>PullBonusPercent;
  public static int WindingBonus(CraftQuality grade)=>10+5*(int)grade;
  public float SteeringInput=>steer;
  public string DrivingPrompt=>!IsPrimary?DriveControls:FuelReadout+"\n"+DriveControls+(Parked?"   H · Recharge":"");
  string DriveControls=>!Parked?"W/S · Drive   A/D · Steer   Space · Brake   Stop to step out":"W/S · Drive   A/D · Steer   Space · Brake   E · Step out";
  public Vector3 PlayerResumePosition=>TryGetSafeExit(out var p)?p:DepotPosition+transform.right*2;
  Vector3 DepotPosition=>depot?depot.position:initialPosition;
  Quaternion DepotRotation=>depot?Quaternion.Euler(0,depot.eulerAngles.y,0):initialRotation;
  Vector3 initialPosition;Quaternion initialRotation;
  bool bound,exitPending;
  int entryAttempts;float lastEntryAttemptAt=-1;string lastEntryResult="not_attempted";
  bool CargoBlocksEntry=>HandlingMission&&(HandlingMission.CarryingCrate||HandlingMission.HandlingCargo);
  float EffectiveEntryRange=>entry?Mathf.Min(entryRange,entry.range):entryRange;
  float EntryDistance=>player?Vector3.Distance(player.transform.position,entry?entry.transform.position:transform.position):float.PositiveInfinity;
  float steer,lastCollision=-100;
  Transform steeringVisual;Quaternion steeringRest;Vector3 steeringAxis;
  readonly List<Behaviour> paused=new List<Behaviour>();readonly List<bool> pausedStates=new List<bool>();
  CharacterController character;bool characterWasEnabled,motorWasEnabled;
  Transform cameraPreviousTarget;float cameraYaw,cameraPitch,cameraBoom,cameraHeight,cameraFirstHeight,cameraMaxBoom;
  LayerMask cameraMask;bool cameraFixed,cameraConfined,cameraAim;
  Renderer[] playerRenderers=Array.Empty<Renderer>();
  UnityEngine.Rendering.ShadowCastingMode[] playerShadows=Array.Empty<UnityEngine.Rendering.ShadowCastingMode>();

  void Awake(){Bind();}
  void OnEnable(){Bind();if(entry)entry.Used+=EnterAction;RefreshEntryAvailability();registered.RemoveAll(v=>!v);if(!registered.Contains(this))registered.Add(this);if(IsPrimary)Current=this;}
  void OnDisable(){EmergencyRelease();if(entry){entry.Used-=EnterAction;entry.enabled=false;}if(motorAudio)motorAudio.Stop();if(Current==this)Current=null;registered.Remove(this);}
  void EnterAction()=>TryEnter();
  public void Bind()
  {
   if(bound)return;
   if(!body)body=GetComponent<Rigidbody>();
   if(!session)session=FindAnyObjectByType<GameSession>();
   if(!player&&session)player=session.player;
   if(!input&&session)input=session.input;
   if(!follow&&session)follow=session.follow;
   if(!mission)mission=GetComponent<KaraveenCargoMission>();
   if(!haulerMechanisms)haulerMechanisms=GetComponent<RoadHaulerMechanisms>();
   initialPosition=transform.position;initialRotation=Quaternion.Euler(0,transform.eulerAngles.y,0);
   if(body){body.mass=baseMass;body.centerOfMass=centreOfMass;body.interpolation=RigidbodyInterpolation.Interpolate;body.collisionDetectionMode=CollisionDetectionMode.ContinuousDynamic;body.linearDamping=.12f;body.angularDamping=2.5f;}
   var ts=GetComponentsInChildren<Transform>(true);
   Transform Named(string name)=>ts.FirstOrDefault(t=>t.name==name||t.name=="EXPORT_"+name||t.name.StartsWith(name+".",StringComparison.Ordinal));
   string[] keys=wheels.Length==6?new[]{"FL","FR","ML","MR","RL","RR"}:new[]{"FL","FR","RL","RR"};
   for(int i=0;i<wheels.Length;i++)
   {
    var w=wheels[i];if(w==null||!w.collider)continue;
    if(!w.visual)w.visual=Named("EXPORT_YM_wheel_"+keys[i]);
    if(!w.upright)w.upright=Named("EXPORT_YM_upright_"+keys[i]);
    w.visualOffset=w.visual?Quaternion.Inverse(w.collider.transform.rotation)*w.visual.rotation:Quaternion.identity;
    w.uprightOffset=w.upright?Quaternion.Inverse(w.collider.transform.rotation)*w.upright.rotation:Quaternion.identity;
    w.baseWheelLocal=transform.InverseTransformPoint(w.collider.transform.TransformPoint(w.collider.center));
    w.uprightCentreOffset=w.upright?transform.InverseTransformVector(w.upright.position-(w.visual?w.visual.position:w.collider.transform.position)):Vector3.zero;
    if(w.lowerArms.Length==0)w.lowerArms=ts.Where(t=>t.name.StartsWith("EXPORT_YM_"+keys[i]+"_lower_pivot_",StringComparison.Ordinal)).ToArray();
    if(w.upperArms.Length==0)w.upperArms=ts.Where(t=>t.name.StartsWith("EXPORT_YM_"+keys[i]+"_upper_pivot_",StringComparison.Ordinal)).ToArray();
    w.lowerRest=w.lowerArms.Select(t=>t.localRotation).ToArray();w.upperRest=w.upperArms.Select(t=>t.localRotation).ToArray();
    var hub=w.upright?w.upright.position:w.collider.transform.position;
    w.lowerOuter=w.lowerArms.Select(t=>t.InverseTransformPoint(hub-transform.up*.05f)).ToArray();
    w.upperOuter=w.upperArms.Select(t=>t.InverseTransformPoint(hub+transform.up*.23f)).ToArray();
    if(!w.shockBody)w.shockBody=Named(keys[i]+"_shock_body");if(!w.shockRod)w.shockRod=Named(keys[i]+"_shock_rod");
    if(!w.coil)w.coil=Named(keys[i]+"_coil");if(!w.shockFoot)w.shockFoot=Named(keys[i]+"_shock_foot_mount");
    if(w.shockBody&&w.shockRod)
    {
     w.topLocal=transform.InverseTransformPoint(w.shockBody.position);w.bottomLocal=transform.InverseTransformPoint(w.shockRod.position);
     w.bodyRest=w.shockBody.localRotation;w.rodRest=w.shockRod.localRotation;
     w.springLength=Vector3.Distance(w.topLocal,w.bottomLocal);
     if(w.coil){w.coilRest=w.coil.localRotation;w.coilScale=w.coil.localScale;var axis=w.coil.InverseTransformDirection(w.shockBody.position-w.shockRod.position);w.coilAxis=Mathf.Abs(axis.x)>Mathf.Abs(axis.y)?(Mathf.Abs(axis.x)>Mathf.Abs(axis.z)?0:2):(Mathf.Abs(axis.y)>Mathf.Abs(axis.z)?1:2);}
     if(w.shockFoot)w.footRest=w.shockFoot.localRotation;
    }
   }
   steeringVisual=steeringVisualOverride?steeringVisualOverride:Named("EXPORT_YM_steering_input");
   // Source forward is Blender -X; its +X steering-axis component points toward the native vehicle's rear.
   if(steeringVisual){steeringRest=steeringVisual.localRotation;steeringAxis=steeringVisual.InverseTransformDirection(transform.TransformDirection(steeringVehicleAxis)).normalized;}
   bound=true;
  }
  int BodyObstacleMask=>IsPrimary?(int)groundMask:~0;
  bool PlayInput=>session&&session.HasStarted&&session.State==CityState.Play&&!PhotoMode.Active&&input&&input.GameplayEnabled;
  void RefreshEntryAvailability(){if(entry){entry.priority=entryPriority;entry.enabled=!IsOccupied&&!CargoBlocksEntry;}}
  void Update()
  {
   if(!bound)Bind();
   RefreshEntryAvailability();
   if(entry)entry.prompt=Condition<25?$"E · Drive {displayName} · worn power train":$"E · Drive {displayName}";
   ExpeditionUpdate();
   if(IsOccupied&&driverPose&&!driverPose.IsTransitioning&&!exitPending&&follow){follow.boom=Mathf.Max(drivingCameraMinimum,follow.boom);follow.ShowPlayerForPhoto();}
   if(motorAudio)
   {
    bool running=IsOccupied&&PlayInput&&!exitPending;
    float effort=running?Mathf.Abs(input.Move.y):0;
    float effects=session&&session.Settings?Mathf.Clamp01(session.Settings.Sound.effects):1;
    float volume=running?(.08f+.13f*Mathf.Clamp01(SpeedMps/maxForwardSpeed)+.08f*effort)*effects:0;
    motorAudio.volume=Mathf.MoveTowards(motorAudio.volume,volume,Time.unscaledDeltaTime*.5f);
    motorAudio.pitch=.72f+.75f*Mathf.Clamp01(SpeedMps/maxForwardSpeed)+.12f*effort;
    if(running&&!motorAudio.isPlaying&&motorAudio.clip)motorAudio.Play();
    if(!running&&motorAudio.volume<=.001f&&motorAudio.isPlaying)motorAudio.Stop();
   }
  }
  // Gameplay's current keyboard2DVector composites normalize W+A/D. Restore the
  // digital diagonal only for additional vehicles; keep the accepted Mule response.
  public static Vector2 DriveAxes(Vector2 move,bool independentDigitalAxes)
  {
   const float diagonal=.70710678f;
   if(independentDigitalAxes&&Mathf.Abs(Mathf.Abs(move.x)-diagonal)<.0001f&&Mathf.Abs(Mathf.Abs(move.y)-diagonal)<.0001f)
    return new Vector2(Mathf.Sign(move.x),Mathf.Sign(move.y));
   return move;
  }
  void FixedUpdate()
  {
   if(!body)return;
   ConsumeJourneyFuel();
   if(mission)body.mass=baseMass+Mathf.Max(0,mission.LoadedMassKg);
   bool mayDrive=IsOccupied&&!exitPending&&(!driverPose||!driverPose.IsTransitioning)&&(!haulerMechanisms||haulerMechanisms.ReadyToDrive)&&PlayInput;
   var move=mayDrive?DriveAxes(input.Move,!IsPrimary&&input.KeyboardMovement):Vector2.zero;
   ApplyDrive(move,!mayDrive||input.Held("Jump"));
  }
  void ApplyDrive(Vector2 move,bool braking)
  {
   steer=Mathf.MoveTowards(steer,move.x,steerRate*(HandlingUpgraded?1.35f:1)/Mathf.Max(1,maxSteerAngle)*Time.fixedDeltaTime);
   float signed=Vector3.Dot(body.linearVelocity,transform.forward);
   float throttle=braking?0:move.y;
   if(IsPrimary&&fuelMetres<=0)throttle=0;
   if(throttle>0&&signed>=ForwardSpeedLimit||throttle<0&&signed<=-maxReverseSpeed)throttle=0;
   appliedThrottle=throttle;
   float torque=throttle*motorTorque*(1f+.01f*PullBonusPercent)*(.55f+.45f*condition/100);
   int drivenWheelCount=0;foreach(var binding in wheels)if(binding!=null&&binding.collider)drivenWheelCount++;
   for(int i=0;i<wheels.Length;i++)
   {
    var w=wheels[i];if(w==null||!w.collider)continue;
    float centre=steer*maxSteerAngle*(HandlingUpgraded?1.2f:1)*Mathf.Lerp(1,HandlingUpgraded ? .7f : 1,Mathf.Clamp01(SpeedMps/ForwardSpeedLimit))*Mathf.Deg2Rad;
    w.collider.steerAngle=i<2?SteeringDegrees(centre,i==0?-1:1):0;
    w.collider.motorTorque=torque/Mathf.Max(1,drivenWheelCount);
    w.collider.brakeTorque=braking?brakeTorque:Mathf.Abs(throttle)<.02f?80:0;
   }
   for(int axle=0;axle+1<wheels.Length;axle+=2)AntiRoll(axle,axle+1);
   // The fixed cap also handles externally gained downhill speed without teleporting the Rigidbody.
   var flat=Vector3.ProjectOnPlane(body.linearVelocity,transform.up);float cap=signed<-.1f?maxReverseSpeed:ForwardSpeedLimit;
   if(flat.magnitude>cap*1.15f)body.AddForce(-flat.normalized*(flat.magnitude-cap)*body.mass*3,ForceMode.Force);
   if(transform.position.y< -8||!Finite(transform.position))ResetToDepot();
  }
  public static float AckermannDegrees(float centreRadians,int side)
  {return Mathf.Atan(Mathf.Tan(centreRadians)/(1-side*.69f/2.04f*Mathf.Tan(centreRadians)))*Mathf.Rad2Deg;}
  public float SteeringDegrees(float centreRadians,int side)
  {return Mathf.Atan(Mathf.Tan(centreRadians)/(1-side*halfTrack/Mathf.Max(.1f,axleReference)*Mathf.Tan(centreRadians)))*Mathf.Rad2Deg;}
  void AntiRoll(int a,int b)
  {
   if(a>=wheels.Length||b>=wheels.Length||wheels[a]?.collider==null||wheels[b]?.collider==null)return;
   var l=wheels[a].collider;var r=wheels[b].collider;
   bool lg=l.GetGroundHit(out var lh),rg=r.GetGroundHit(out var rh);
   float lt=lg?(-l.transform.InverseTransformPoint(lh.point).y-l.radius)/Mathf.Max(.01f,l.suspensionDistance):1;
   float rt=rg?(-r.transform.InverseTransformPoint(rh.point).y-r.radius)/Mathf.Max(.01f,r.suspensionDistance):1;
   float force=(lt-rt)*antiRoll*(HandlingUpgraded?1.35f:1);
   if(lg)body.AddForceAtPosition(l.transform.up*-force,l.transform.position);
   if(rg)body.AddForceAtPosition(r.transform.up*force,r.transform.position);
  }
  void LateUpdate()
  {
   for(int i=0;i<wheels.Length;i++)
   {
    var w=wheels[i];if(w==null||!w.collider)continue;
    w.collider.GetWorldPose(out var p,out var q);
    if(w.upright){w.upright.position=p+transform.TransformVector(w.uprightCentreOffset);w.upright.rotation=w.collider.transform.rotation*Quaternion.Euler(0,w.collider.steerAngle,0)*w.uprightOffset;}
    if(!haulerMechanisms)AnimateMechanism(w,p);
    if(w.visual){w.visual.SetPositionAndRotation(p,q*w.visualOffset);}
   }
   if(steeringVisual)steeringVisual.localRotation=steeringRest*Quaternion.AngleAxis(steer*steeringWheelDegrees,steeringAxis);
  }
  void AnimateMechanism(WheelBinding w,Vector3 wheelWorld)
  {
   var neutral=transform.TransformPoint(w.baseWheelLocal);
   float rise=Vector3.Dot(wheelWorld-neutral,transform.up);
   var hub=w.upright?w.upright.position:wheelWorld;
   AimArms(w.lowerArms,w.lowerRest,w.lowerOuter,hub-transform.up*.05f);
   AimArms(w.upperArms,w.upperRest,w.upperOuter,hub+transform.up*.23f);
   if(!w.shockBody||!w.shockRod||w.springLength<.01f)return;
   var top=transform.TransformPoint(w.topLocal);var bottom=transform.TransformPoint(w.bottomLocal)+transform.up*(rise*.24f/.31f);
   var restDirection=transform.TransformVector(w.topLocal-w.bottomLocal);var delta=Quaternion.FromToRotation(restDirection,top-bottom);
   w.shockRod.position=bottom;w.shockBody.position=top;
   w.shockRod.rotation=delta*(w.shockRod.parent?w.shockRod.parent.rotation:Quaternion.identity)*w.rodRest;
   w.shockBody.rotation=delta*(w.shockBody.parent?w.shockBody.parent.rotation:Quaternion.identity)*w.bodyRest;
   if(w.coil){w.coil.position=bottom;w.coil.rotation=delta*(w.coil.parent?w.coil.parent.rotation:Quaternion.identity)*w.coilRest;var scale=w.coilScale;scale[w.coilAxis]*=Vector3.Distance(top,bottom)/w.springLength;w.coil.localScale=scale;}
   if(w.shockFoot)w.shockFoot.position=bottom;
  }
  static void AimArms(Transform[] arms,Quaternion[] rest,Vector3[] outer,Vector3 target)
  {
   for(int i=0;i<arms.Length&&i<rest.Length&&i<outer.Length;i++)
   {
    var t=arms[i];if(!t)continue;t.localRotation=rest[i];
    var original=t.TransformPoint(outer[i])-t.position;
    if(original.sqrMagnitude>.00001f&&(target-t.position).sqrMagnitude>.00001f)t.rotation=Quaternion.FromToRotation(original,target-t.position)*t.rotation;
   }
  }
  public bool TryEnter()
  {
   Bind();entryAttempts++;lastEntryAttemptAt=Time.unscaledTime;
   bool Reject(string reason){lastEntryResult=reason;return false;}
   if(IsOccupied)return Reject("already_occupied");
   if(Driven)return Reject("another_vehicle_driven");
   if(!session||!session.HasStarted)return Reject("session_not_started");
   if(session.State!=CityState.Play)return Reject("session_not_play");
   if(PhotoMode.Active)return Reject("photo_mode");
   if(!input||!input.GameplayEnabled)return Reject("gameplay_input_disabled");
   if(!player)return Reject("player_missing");
   if(!seatHip)return Reject("seat_missing");
   if(!Parked)return Reject("vehicle_moving");
   if(CargoBlocksEntry){session.Notify($"Place the crate before climbing into the {ShortName}.",displayName);return Reject("cargo_in_hands_or_handling");}
   if(EntryDistance>EffectiveEntryRange)return Reject("outside_cab_entry_range");
   if(!driverPose)driverPose=player.GetComponent<YardMuleDriverPose>();
   if(!driverPose)return Reject("driver_pose_missing");
   driverPose.Bind();if(!driverPose.Ready)return Reject("driver_skeleton_incomplete");
   if(haulerMechanisms&&!haulerMechanisms.CanOpenDoor(false,out var doorReason)){session.Notify(doorReason,displayName);return Reject("cab_door_obstructed");}
   if(haulerMechanisms)haulerMechanisms.PrepareBoarding();
   var combat=player.GetComponent<PlayerCombat>();if(combat)combat.HolsterForBench();
   character=player.GetComponent<CharacterController>();characterWasEnabled=character&&character.enabled;motorWasEnabled=player.enabled;
   paused.Clear();pausedStates.Clear();
   foreach(var b in player.GetComponentsInChildren<Behaviour>(true))
   {
    if(b==this||b==driverPose||b==player||b==input||b is Camera||b is FollowCamera)continue;
    string n=b.GetType().Name;
    if(b is ActorAnimation||b is Animation||b is Animator||b is PlayerCombat||b is FootstepAudio||n.Contains("ArmPose")||n=="PlayerWeaponPose"||n=="PlayerHandGrip"||n=="SupportHandIK"||n=="CargoCarryPose"||n=="CargoPlayerAnimation")
    {paused.Add(b);pausedStates.Add(b.enabled);b.enabled=false;}
   }
   player.CancelDodge();player.enabled=false;if(character)character.enabled=false;
   playerRenderers=player.GetComponentsInChildren<Renderer>(true);playerShadows=playerRenderers.Select(r=>r.shadowCastingMode).ToArray();
   // Restore first-person hiding through the camera's authored renderer modes. Some
   // renderers are intentional shadow-only proxies and must never become visible.
   if(follow)follow.ShowPlayerForPhoto();
   CacheCamera();IsOccupied=true;Driven=this;exitPending=false;lastEntryResult="entered";RefreshEntryAvailability();
   if(driverPose){driverPose.ExitFinished-=FinishExit;driverPose.ExitFinished+=FinishExit;driverPose.Begin(this,player);}
   else{player.transform.position=seatHip.position-transform.up; if(player.visual)player.visual.rotation=seatHip.rotation;}
   return true;
  }
  public bool TryExit()
  {
   if(!IsOccupied||exitPending)return false;
   if(!Parked){session?.Notify($"Stop the {ShortName} and apply the brake before stepping out.",displayName);return false;}
   if(!TryGetSafeExit(out var feet)){session?.Notify($"Both sides are obstructed. Move the {ShortName} to clear, supported ground.",displayName);return false;}
   if(haulerMechanisms&&!haulerMechanisms.PrepareExit(feet,out var doorReason)){session?.Notify(doorReason,displayName);return false;}
   exitPending=true;
   if(driverPose&&driverPose.Active)driverPose.BeginExit(feet,Quaternion.Euler(0,transform.eulerAngles.y,0));
   else{player.transform.position=feet;FinishExit();}
   return true;
  }
  void CacheCamera()
  {
   if(!follow)return;
   cameraPreviousTarget=follow.target;cameraYaw=follow.yaw;cameraPitch=follow.pitch;cameraBoom=follow.boom;cameraHeight=follow.targetHeight;cameraFirstHeight=follow.firstPersonHeight;cameraMask=follow.worldMask;cameraFixed=follow.FixedView;cameraConfined=follow.Confined;cameraMaxBoom=follow.maxBoom;cameraAim=follow.aimMode;
   follow.target=cameraTarget?cameraTarget:transform;follow.targetHeight=drivingCameraFocusHeight;follow.firstPersonHeight=drivingCameraFocusHeight;follow.boom=drivingCameraBoom;follow.maxBoom=drivingCameraMaximum;follow.yaw=transform.eulerAngles.y;follow.pitch=15;follow.FixedView=false;follow.Confined=false;follow.aimMode=false;
   follow.worldMask=groundMask.value&~(1<<gameObject.layer);follow.ShowPlayerForPhoto();
  }
  void FinishExit()=>CompleteExit(true);
  void CompleteExit(bool notify)
  {
   if(!IsOccupied)return;
   IsOccupied=false;exitPending=false;if(Driven==this)Driven=null;
   if(driverPose){driverPose.ExitFinished-=FinishExit;driverPose.Cancel();}
   for(int i=0;i<paused.Count;i++)if(paused[i])paused[i].enabled=pausedStates[i];paused.Clear();pausedStates.Clear();
   if(player){if(character)character.enabled=false;var feet=player.transform.position;player.enabled=motorWasEnabled;player.Teleport(feet);if(character&&!characterWasEnabled)character.enabled=false;}
   if(input)input.ConsumeJump();
   if(follow){follow.target=cameraPreviousTarget;follow.yaw=cameraYaw;follow.pitch=cameraPitch;follow.boom=cameraBoom;follow.targetHeight=cameraHeight;follow.firstPersonHeight=cameraFirstHeight;follow.worldMask=cameraMask;follow.FixedView=cameraFixed;follow.Confined=cameraConfined;follow.maxBoom=cameraMaxBoom;follow.aimMode=cameraAim;follow.ShowPlayerForPhoto();}
   for(int i=0;i<playerRenderers.Length&&i<playerShadows.Length;i++)if(playerRenderers[i])playerRenderers[i].shadowCastingMode=playerShadows[i];
   Physics.SyncTransforms();
   RefreshEntryAvailability();
   if(notify)Changed?.Invoke();
  }
  void EmergencyRelease()
  {
   if(!IsOccupied)return;
   if(player)player.transform.position=PlayerResumePosition;
   CompleteExit(false);
  }
  public bool TryGetSafeExit(out Vector3 feet)
  {
   Bind();float radius=character?character.radius:.34f,height=character?character.height:1.8f;
   var choices=allowRearDismount?new[]{leftExit?leftExit.position:transform.TransformPoint(fallbackLeftExit),rightExit?rightExit.position:transform.TransformPoint(fallbackRightExit),transform.TransformPoint(fallbackRearExit)}:new[]{leftExit?leftExit.position:transform.TransformPoint(fallbackLeftExit),rightExit?rightExit.position:transform.TransformPoint(fallbackRightExit)};
   foreach(var p in choices)
   {
    if(haulerMechanisms&&!haulerMechanisms.CanOpenDoor(transform.InverseTransformPoint(p).x>0,out _))continue;
    var hits=Physics.RaycastAll(p+Vector3.up*2,Vector3.down,4,groundMask,QueryTriggerInteraction.Ignore).Where(h=>!Self(h.collider)&&(!player||!h.transform.IsChildOf(player.transform))).OrderBy(h=>h.distance).ToArray();
    if(hits.Length==0||hits[0].normal.y<.85f)continue;
    // A crate roof is not a safe dismount. An exit must meet the nearby road within one small step.
    if(hits[0].point.y>transform.position.y+.45f||hits[0].point.y<transform.position.y-.65f)continue;
    var q=hits[0].point+Vector3.up*.025f;
    var overlaps=Physics.OverlapCapsule(q+Vector3.up*(radius+.02f),q+Vector3.up*(height-radius),radius,groundMask,QueryTriggerInteraction.Ignore).Where(c=>!Self(c)&&(!player||!c.transform.IsChildOf(player.transform))).ToArray();
    if(overlaps.Length>0)continue;
    feet=q;return true;
   }
   feet=default;return false;
  }
  bool Self(Collider c)=>c&&(c.transform.IsChildOf(transform)||c.attachedRigidbody==body);
  public void ResetToDepot()
  {
   Bind();
   if(!IsPrimary)
   {
    if(!DepotClear()){session?.Notify("The Road Hauler bay is obstructed or unsupported. Clear it before recovery.",displayName);return;}
    bool occupied=IsOccupied;SetPose(DepotPosition,DepotRotation);condition=Mathf.Clamp(condition,0,100);
    if(occupied)
    {
     if(TryGetSafeExit(out var feet)){if(player)player.transform.position=feet;CompleteExit(false);}
     else{if(driverPose&&player)driverPose.SettleImmediately(this,player);session?.Notify("Hauler recovered. Wait for a clear side before stepping out.",displayName);}
    }
    Changed?.Invoke();return;
   }
   if(mission)mission.RecoverRun();
   if(IsOccupied){if(player)player.transform.position=DepotPosition+DepotRotation*new Vector3(-1.8f,0,0);CompleteExit(false);}
   SetPose(DepotPosition,DepotRotation);condition=Mathf.Clamp(condition,0,100);
   Changed?.Invoke();
  }
  bool DepotClear()
  {
   bool blocked=Physics.OverlapBox(DepotPosition+DepotRotation*bodyQueryCentre,bodyQueryHalfSize,DepotRotation,BodyObstacleMask,QueryTriggerInteraction.Ignore).Any(c=>!Self(c)&&(!player||!c.transform.IsChildOf(player.transform)));
   return !blocked&&SupportedWheelsAt(DepotPosition,DepotRotation);
  }
  public bool TryRecover(out string message)
  {
   Bind();if(!IsPrimary&&!DepotClear()){message="The Road Hauler bay is obstructed or unsupported. Clear it before recovery.";return false;}
   ResetToDepot();message=IsPrimary?"Mule recovered to dispatch. Loaded freight and completed receipts are retained.":"Road Hauler recovered to its bay.";return true;
  }
  void SetPose(Vector3 p,Quaternion r)
  {
   if(body){body.linearVelocity=Vector3.zero;body.angularVelocity=Vector3.zero;body.position=p;body.rotation=r;body.Sleep();}
   transform.SetPositionAndRotation(p,r);Physics.SyncTransforms();
   fuelPosition=p;fuelPositionKnown=true;
  }
  public static bool Finite(Vector3 v)=>ClockMath.Finite(v.x)&&ClockMath.Finite(v.y)&&ClockMath.Finite(v.z);
  public static bool ValidSavedPose(YardMuleState state)=>state!=null&&state.version==1&&Finite(state.position)&&ClockMath.Finite(state.yaw)&&state.position.x>=60&&state.position.x<=100&&state.position.z>=0&&state.position.z<=65&&state.position.y>=-1&&state.position.y<=3;
  public bool ValidPoseForThisVehicle(YardMuleState state)=>IsPrimary?(ValidSavedPose(state)||JourneyPose(state)||RescueRoadPose(state)):state!=null&&state.version==1&&Finite(state.position)&&ClockMath.Finite(state.yaw)&&new Bounds(savedEnvelopeCentre,savedEnvelopeSize).Contains(state.position);
  bool RescueRoadPose(YardMuleState state) => mission && mission.robotRescue && session &&
   session.HasFlag(PipRecoveryProgress.Stable) && state!=null && state.version==1 &&
   Finite(state.position) && ClockMath.Finite(state.yaw) && mission.robotRescue.westRoad.Contains(state.position);

  public bool TryStageForRobotRescue(FirstRobotEncounter rescue)
  {
   if(!IsPrimary || !mission || mission.robotRescue!=rescue || !rescue || !rescue.shopBay ||
      !session || (session.HasFlag(PipRecoveryProgress.Loaded) && !rescue.NeedsFieldRecovery) ||
      !session.HasFlag(KaraveenCargoProgress.PaidFlag) || Driven || !Parked || CargoBlocksEntry) return false;
   var bay=rescue.NeedsFieldRecovery?rescue.fieldBay:rescue.shopBay;
   if(!bay) return false;
   bool blocked=Physics.OverlapBox(bay.position+bay.rotation*bodyQueryCentre,bodyQueryHalfSize,bay.rotation,
      BodyObstacleMask,QueryTriggerInteraction.Ignore).Any(c=>!Self(c));
   if(blocked || !SupportedWheelsAt(bay.position,bay.rotation) ||
      Vector3.Distance(player.transform.position,bay.position)<2.2f) return false;
   SetPose(bay.position,bay.rotation);
   Changed?.Invoke();
   return true;
  }
  bool SupportedWheelsAt(Vector3 position,Quaternion rotation)
  {
   if(wheels.Length<(IsPrimary?4:6))return false;
   foreach(var binding in wheels)
   {
    if(binding==null||!binding.collider)return false;
    var local=transform.InverseTransformPoint(binding.collider.transform.TransformPoint(binding.collider.center));
    var sample=position+rotation*new Vector3(local.x,0,local.z);
    var hits=Physics.RaycastAll(sample+Vector3.up*2,Vector3.down,4,groundMask,QueryTriggerInteraction.Ignore).Where(h=>!Self(h.collider)&&(!player||!h.transform.IsChildOf(player.transform))).OrderBy(h=>h.distance).ToArray();
    if(hits.Length==0||hits[0].normal.y<.85f||Mathf.Abs(hits[0].point.y-position.y)>.30f)return false;
   }
   return true;
  }
  public YardMuleState Capture()=>new YardMuleState{position=transform.position,yaw=transform.eulerAngles.y,condition=condition,motorUpgraded=motorUpgraded,windingBonusPercent=this.windingBonusPercent,energyVersion=1,fuelMetres=fuelMetres,handlingUpgraded=handlingUpgraded,rangeUpgraded=rangeUpgraded,speedUpgraded=speedUpgraded};
  public void Restore(YardMuleState state)
  {
   Bind();EmergencyRelease();condition=state!=null&&ClockMath.Finite(state.condition)?Mathf.Clamp(state.condition,0,100):100;motorUpgraded=state!=null&&state.motorUpgraded;
   int savedBonus=state?.windingBonusPercent??0;
   windingBonusPercent=motorUpgraded&&IsPrimary&&(savedBonus==10||savedBonus==15||savedBonus==20)?savedBonus:0;
   RestoreExpedition(state);
   var p=DepotPosition;var r=DepotRotation;
   if(ValidPoseForThisVehicle(state))
   {
    var hits=Physics.RaycastAll(state.position+Vector3.up*2,Vector3.down,5,groundMask,QueryTriggerInteraction.Ignore).Where(h=>!Self(h.collider)&&(!player||!h.transform.IsChildOf(player.transform))&&h.point.y<=state.position.y+.2f).OrderBy(h=>h.distance).ToArray();
    if(hits.Length>0&&hits[0].normal.y>.85f)
    {
     var candidate=new Vector3(state.position.x,hits[0].point.y+.1f,state.position.z);var facing=Quaternion.Euler(0,state.yaw,0);
     bool blocked=Physics.OverlapBox(candidate+facing*bodyQueryCentre,bodyQueryHalfSize,facing,BodyObstacleMask,QueryTriggerInteraction.Ignore).Any(c=>!Self(c)&&(!player||!c.transform.IsChildOf(player.transform)));
     if(!blocked&&(!(RequireAllWheelSupport||!ValidSavedPose(state))||SupportedWheelsAt(candidate,facing))){p=candidate;r=facing;}
    }
   }
   if(!IsPrimary&&(p-DepotPosition).sqrMagnitude<.0001f&&!DepotClear())
   {session?.Notify("The Road Hauler bay is occupied. Its current position is retained until space is clear.",displayName);return;}
   SetPose(p,r);
  }
  bool CanService(out string why)
  {
   if(IsOccupied||!Parked){why=$"Park the {ShortName} and step out first.";return false;}
   if(!session||session.Shop==null||!session.HasStarted||session.State!=CityState.Play||PhotoMode.Active){why=$"{ShortName} service is unavailable right now.";return false;}
   if(CargoBlocksEntry){why=$"Place the crate before servicing the {ShortName}.";return false;}
   why=null;return true;
  }
  public bool TryRepair(out string message)
  {
   if(!CanService(out message))return false;
   if(condition>=99.9f){message=$"The {ShortName} needs no repairs.";return false;}
   if(!session.Shop.TryApply(new[]{new KeyValuePair<string,int>("scrap_coil",-3)},0,out message))return false;
   condition=100;message=$"{ShortName} repaired. Three scrap coils used.";Changed?.Invoke();return true;
  }
  public bool TryUpgradeMotor(out string message)
  {
   if(!CanService(out message))return false;
   if(IsPrimary)return FitWinding(out message);
   if(motorUpgraded){message="The torque motor is already installed.";return false;}
   if(!session.Shop.TryApply(new[]{new KeyValuePair<string,int>("scrap_coil",-5)},-20,out message))return false;
   motorUpgraded=true;message="Torque motor installed. Pulling torque increased by 15%.";Changed?.Invoke();return true;
  }
  bool FitWinding(out string message)
  {
   if(!HasFittedWinding&&session.Shop.Quantity(YardMuleService.StatorItem)<1)
   {
    message=YardMuleService.SalvageObjective;
    return false;
   }
   var craft=session.GetComponent<CraftingSession>()?.Model;
   if(craft==null||!craft.FinishedAtBench(YardMuleService.CoilRecipe)||session.Shop.Quantity(YardMuleService.CoilItem)==0)
   {
    if(!motorUpgraded)message="Wind a copper coil at Brann’s bench in Salvage and bring it here.";
    else
    {
     message=$"The installed winding gives +{PullBonusPercent}% pulling torque.";
     if(PullBonusPercent<WindingBonus(CraftQuality.Fine))message+=" Bring a better winding from Brann’s bench for a free refit.";
    }
    return false;
   }
   var quality=craft.BestCarried(YardMuleService.CoilItem);
   int bonus=WindingBonus(quality);
   if(bonus<=PullBonusPercent){message=$"The installed winding gives +{PullBonusPercent}% pull. Your best spare would give +{bonus}%.";return false;}
   int cost=motorUpgraded?0:YardMuleService.FittingFee;
   if(!craft.TrySpendGradedPart(YardMuleService.CoilItem,HasFittedWinding?null:YardMuleService.StatorItem,cost,out var reason))
   {
    message=reason=="insufficient_credits"?$"Fitting costs {cost} credits. Your coil is still in your pack.":"The fitting could not be completed. "+reason;
    return false;
   }
   windingBonusPercent=bonus;
   motorUpgraded=true;
   message=$"{quality} winding fitted. The Mule now has +{bonus}% pulling torque. Try a standing start in the yard.";
   Changed?.Invoke();return true;
  }
  void OnCollisionEnter(Collision collision)
  {
   if(!Self(collision.collider))ApplyImpact(collision.relativeVelocity.magnitude);
  }
  void ApplyImpact(float speed)
  {
   if(!ClockMath.Finite(speed)||speed<=3||condition<=0||Time.time-lastCollision<.75f)return;
   lastCollision=Time.time;condition=Mathf.Max(0,condition-Mathf.Min(8,(speed-3)*2));Changed?.Invoke();
  }
  public object NativeSnapshot()
  {
   Bind();var wheelData=new List<object>();int grounded=0;
   foreach(var w in wheels)
   {
    if(w==null||!w.collider)continue;var c=w.collider;bool on=c.GetGroundHit(out var hit);if(on)grounded++;
    c.GetWorldPose(out var p,out var q);float distance=on?Vector3.Distance(p,hit.point):float.NaN;
    wheelData.Add(new{grounded=on,compression=on?1-Mathf.Clamp01((-c.transform.InverseTransformPoint(hit.point).y-c.radius)/Mathf.Max(.01f,c.suspensionDistance)):0,groundDistance=on?(float?)distance:null,contactNormal=on?new[]{hit.normal.x,hit.normal.y,hit.normal.z}:null,steerAngle=c.steerAngle,driveTorque=c.motorTorque,rpm=c.rpm,position=new[]{p.x,p.y,p.z}});
   }
   float minimum=float.PositiveInfinity;var floor=new List<float>();
   foreach(float x in underbodyXs)foreach(float z in underbodyZs)
   {
    var origin=transform.TransformPoint(new Vector3(x,underbodyProbeY,z));
    var hits=Physics.RaycastAll(origin,Vector3.down,2,groundMask,QueryTriggerInteraction.Ignore).Where(h=>!Self(h.collider)&&(!player||!h.transform.IsChildOf(player.transform))).OrderBy(h=>h.distance).ToArray();
    if(hits.Length>0){minimum=Mathf.Min(minimum,hits[0].distance);floor.Add(hits[0].point.y);}
   }
   // Conservative chassis box, excluding tyres and supported floor by its .43m bottom.
   var overlaps=Physics.OverlapBox(transform.TransformPoint(bodyQueryCentre),snapshotBodyHalfSize,transform.rotation,groundMask,QueryTriggerInteraction.Ignore).Where(c=>!Self(c)&&(!player||!c.transform.IsChildOf(player.transform))).Select(c=>PathOf(c.transform)).Distinct().ToArray();
   return new{id=vehicleId,displayName,mechanisms=haulerMechanisms?haulerMechanisms.NativeSnapshot():null,expedition=IsPrimary?ExpeditionSnapshot():null,position=new[]{transform.position.x,transform.position.y,transform.position.z},forward=new[]{transform.forward.x,transform.forward.y,transform.forward.z},yaw=transform.eulerAngles.y,speedMps=SpeedMps,occupied=IsOccupied,parked=Parked,steering=steer,throttle=appliedThrottle,condition,motorUpgraded,pullBonusPercent=PullBonusPercent,groundedWheelCount=grounded,wheels=wheelData,
    entryDiagnostics=new{entryAttempts,lastEntryAttemptAt,lastEntryResult,playInput=PlayInput,sessionPresent=(bool)session,hasStarted=session&&session.HasStarted,sessionState=session?session.State.ToString():null,
     gameplayEnabled=input&&input.GameplayEnabled,inputPresent=(bool)input,photoMode=PhotoMode.Active,playerPresent=(bool)player,seatPresent=(bool)seatHip,
     driverPresent=(bool)driverPose,driverReady=driverPose&&driverPose.Ready,entryPresent=(bool)entry,entryEnabled=entry&&entry.enabled,entryPriority,
     entryDistance=ClockMath.Finite(EntryDistance)?(float?)EntryDistance:null,effectiveEntryRange=EffectiveEntryRange,cargoBlocksEntry=CargoBlocksEntry,
     carryingCrate=HandlingMission&&HandlingMission.CarryingCrate,handlingCargo=HandlingMission&&HandlingMission.HandlingCargo,anotherVehicleDriven=Driven&&Driven!=this,exitPending},
    clearance=new{minUnderbodyClearance=float.IsInfinity(minimum)?(float?)null:minimum,bodyOverlapPaths=overlaps,floorSampleY=floor,maxFloorDelta=floor.Count>0?(float?)(floor.Max()-floor.Min()):null},
    driver=driverPose?driverPose.NativeSnapshot():null,points=new{entryApproach=leftExit?new[]{leftExit.position.x,leftExit.position.y,leftExit.position.z}:new[]{transform.position.x-1.75f,transform.position.y,transform.position.z}}};
  }
  static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
 }
}
