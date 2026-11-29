using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Explicit authored bindings for the Road Hauler. No vehicle or city geometry is created at runtime.
 [DefaultExecutionOrder(800)]
 public sealed class RoadHaulerMechanisms:MonoBehaviour
 {
  [Serializable]public sealed class Hinge
  {
   public Transform pivot;
   public Vector3 localAxis=Vector3.up;
   public float openDegrees;
   [NonSerialized]public Quaternion rest;
   [NonSerialized]public float weight;
   public void Bind(){if(pivot)rest=pivot.localRotation;}
   public void Tick(bool open,float delta,float speed)
   {weight=Mathf.MoveTowards(weight,open?1:0,delta*speed);if(pivot)pivot.localRotation=rest*Quaternion.AngleAxis(weight*openDegrees,localAxis.normalized);}
  }
  [Serializable]public sealed class Link
  {
   public Transform part;
   public Vector3 fixedLocal,endOffsetFromHub;
   [NonSerialized]public Quaternion restVehicleRotation;
   [NonSerialized]public Vector3 restDirectionLocal;
  }
  [Serializable]public sealed class Corner
  {
   public WheelCollider collider;
   public Transform wheel,upright,suspension,shockBody,shockRod,coil;
   public Link[] rigidLinks=Array.Empty<Link>();
   public Transform shaft;
   public Vector3 shaftFixedLocal,shaftHubOffset;
   [NonSerialized]public Vector3 neutralHub,neutralSuspension,topLocal,footLocal,coilFootLocal,coilScale,shaftScale;
   [NonSerialized]public Quaternion bodyRotation,rodRotation,coilRotation,shaftRotation;
   [NonSerialized]public Vector3 shaftDirection;
   [NonSerialized]public float springLength,shaftLength;
   [NonSerialized]public int coilAxis,shaftAxis;
  }
  public YardMuleVehicle vehicle;
  public Hinge leftDoor=new Hinge{openDegrees=67.6f},rightDoor=new Hinge{openDegrees=-67.6f};
  public Hinge leftService=new Hinge{openDegrees=63},rightService=new Hinge{openDegrees=-63};
  public Hinge brakePedal=new Hinge{openDegrees=-14.3f},throttlePedal=new Hinge{openDegrees=-14.3f};
  public Corner[] corners=Array.Empty<Corner>();
  public Transform[] leftBoardingPath=Array.Empty<Transform>(),rightBoardingPath=Array.Empty<Transform>();
  public WorldInteractable servicePost;
  public Vector3 leftDoorSweepCentre=new Vector3(-2,2.45f,2.45f),rightDoorSweepCentre=new Vector3(2,2.45f,2.45f);
  public Vector3 doorSweepHalfSize=new Vector3(.90f,.96f,.95f);
  [Min(.1f)]public float hingeSpeed=2.2f;
  [Min(.01f)]public float armReach=.38f,maximumVisualTravel=.09f;
  [NonSerialized]public float maximumWheelProxyOffset,maximumRigidLinkError;
  bool bound,exitRight,serviceOpen;
  public bool ExitingRight=>exitRight;
  public bool ReadyToDrive=>leftDoor.weight<.01f&&rightDoor.weight<.01f&&leftService.weight<.01f&&rightService.weight<.01f;
  public bool DoorReadyForPose(bool exiting)=>(exiting&&exitRight?rightDoor:leftDoor).weight>.90f&&leftService.weight<.01f&&rightService.weight<.01f;
  public bool HasBoardingPath=>(exitRight?rightBoardingPath:leftBoardingPath).Length>0;
  Transform Owner=>vehicle?vehicle.transform:transform;
  Vector3 Local(Vector3 world)=>Owner.InverseTransformPoint(world);
  static int MainAxis(Vector3 axis)=>Mathf.Abs(axis.x)>Mathf.Abs(axis.y)?(Mathf.Abs(axis.x)>Mathf.Abs(axis.z)?0:2):(Mathf.Abs(axis.y)>Mathf.Abs(axis.z)?1:2);
  void Awake(){Bind();}
  void OnEnable(){if(servicePost){servicePost.priority=25;servicePost.Used+=ToggleService;}}
  void OnDisable(){if(servicePost)servicePost.Used-=ToggleService;}
  public void Bind()
  {
   if(bound)return;if(!vehicle)vehicle=GetComponent<YardMuleVehicle>();
   leftDoor.Bind();rightDoor.Bind();leftService.Bind();rightService.Bind();brakePedal.Bind();throttlePedal.Bind();
   foreach(var c in corners)
   {
    if(c==null||!c.wheel)continue;
    c.neutralHub=Local(c.wheel.position);if(c.suspension)c.neutralSuspension=Local(c.suspension.position);
    foreach(var link in c.rigidLinks)
    {
     if(link==null||!link.part)continue;
     link.restVehicleRotation=Quaternion.Inverse(Owner.rotation)*link.part.rotation;
     link.restDirectionLocal=c.neutralHub+link.endOffsetFromHub-link.fixedLocal;
    }
    if(c.shockBody&&c.shockRod)
    {
     c.topLocal=Local(c.shockBody.position);c.footLocal=Local(c.shockRod.position);
     c.bodyRotation=Quaternion.Inverse(Owner.rotation)*c.shockBody.rotation;c.rodRotation=Quaternion.Inverse(Owner.rotation)*c.shockRod.rotation;
     if(c.coil)
     {
      c.coilFootLocal=Local(c.coil.position);c.coilScale=c.coil.localScale;c.coilRotation=Quaternion.Inverse(Owner.rotation)*c.coil.rotation;
      c.springLength=Vector3.Distance(c.topLocal,c.coilFootLocal);c.coilAxis=MainAxis(c.coil.InverseTransformDirection(c.shockBody.position-c.coil.position));
     }
    }
    if(c.shaft)
    {
     c.shaftDirection=c.neutralHub+c.shaftHubOffset-c.shaftFixedLocal;c.shaftLength=c.shaftDirection.magnitude;
     c.shaftScale=c.shaft.localScale;
     c.shaftRotation=Quaternion.Inverse(Owner.rotation)*c.shaft.rotation;c.shaftAxis=MainAxis(c.shaft.InverseTransformDirection(Owner.TransformVector(c.shaftDirection)));
    }
   }
   bound=true;
  }
  bool External(Collider c)=>c&&!c.transform.IsChildOf(Owner)&&(!vehicle||!vehicle.player||!c.transform.IsChildOf(vehicle.player.transform));
  public bool CanOpenDoor(bool right,out string reason)
  {
   Bind();if(!vehicle||!vehicle.Parked){reason="Stop the Road Hauler before using the cab.";return false;}
   var centre=Owner.TransformPoint(right?rightDoorSweepCentre:leftDoorSweepCentre);
   var obstacles=Physics.OverlapBox(centre,doorSweepHalfSize,Owner.rotation,~0,QueryTriggerInteraction.Ignore).Where(External).ToArray();
   if(obstacles.Length>0){reason="The cab door needs clear space. Wait or move the hauler.";return false;}
   reason=null;return true;
  }
  public void PrepareBoarding(){serviceOpen=false;exitRight=false;}
  public bool PrepareExit(Vector3 feet,out string reason)
  {exitRight=Local(feet).x>0;serviceOpen=false;return CanOpenDoor(exitRight,out reason);}
  public Vector3 BoardingPosition(float t,Vector3 start,Vector3 end,bool exiting)
  =>BoardingPosition(t,start,end,exiting,exiting&&exitRight);
  public Vector3 BoardingPosition(float t,Vector3 start,Vector3 end,bool exiting,bool right)
  {
   var path=right?rightBoardingPath:leftBoardingPath;
   if(path.Length==0)return Vector3.Lerp(start,end,t);
   int count=path.Length;float scaled=Mathf.Clamp01(t)*(count+1);int segment=Mathf.Min(count,Mathf.FloorToInt(scaled));float u=Mathf.Clamp01(scaled-segment);u=u*u*(3-2*u);
   Vector3 At(int i)
   {
    if(i<0)return start;if(i>=count)return end;
    var node=path[exiting?count-1-i:i];return node?node.position:Vector3.Lerp(start,end,(i+1f)/(count+1));
   }
   return Vector3.Lerp(At(segment-1),At(segment),u);
  }
  void ToggleService()
  {
   if(!vehicle||vehicle.IsOccupied||!vehicle.Parked||!vehicle.session||vehicle.session.State!=CityState.Play||PhotoMode.Active)return;
   if(vehicle.CargoHandlingBlocked)return;
   if(!servicePost||!vehicle.player||Vector3.Distance(servicePost.transform.position,vehicle.player.transform.position)>servicePost.range+.1f)return;
   if(!serviceOpen)
   {
    var centre=Owner.TransformPoint(new Vector3(-1.65f,3.0f,.4f));
    if(Physics.OverlapBox(centre,new Vector3(.55f,.68f,.85f),Owner.rotation,~0,QueryTriggerInteraction.Ignore).Any(External))
    {vehicle.session.Notify("The power bay needs clear space before opening.","Road Hauler");return;}
   }
   serviceOpen=!serviceOpen;
  }
  void Update()
  {
   Bind();if(!vehicle)return;
   bool transitioning=vehicle.IsOccupied&&vehicle.driverPose&&vehicle.driverPose.IsTransitioning;
   leftDoor.Tick(transitioning&&!exitRight,Time.deltaTime,hingeSpeed);rightDoor.Tick(transitioning&&exitRight,Time.deltaTime,hingeSpeed);
   bool service=serviceOpen&&!vehicle.IsOccupied&&vehicle.Parked;
   leftService.Tick(service,Time.deltaTime,hingeSpeed);rightService.Tick(false,Time.deltaTime,hingeSpeed);
   bool drivingInput=vehicle.IsOccupied&&vehicle.input&&vehicle.input.GameplayEnabled&&vehicle.session&&vehicle.session.State==CityState.Play&&!PhotoMode.Active;
   bool braking=vehicle.IsOccupied&&(!drivingInput||transitioning||!ReadyToDrive||vehicle.input.Held("Jump"));
   brakePedal.Tick(braking,Time.deltaTime,10);throttlePedal.Tick(drivingInput&&!braking&&Mathf.Abs(vehicle.input.Move.y)>.02f,Time.deltaTime,10);
   if(servicePost){servicePost.enabled=!vehicle.IsOccupied&&!vehicle.CargoHandlingBlocked;servicePost.prompt=serviceOpen?"E · Close Road Hauler power bay":"E · Inspect Road Hauler power bay";}
  }
  void LateUpdate()
  {
   Bind();maximumWheelProxyOffset=0;maximumRigidLinkError=0;
   foreach(var c in corners)
   {
    if(c==null||!c.collider||!c.wheel)continue;
    c.collider.GetWorldPose(out var physical,out _);
    float rise=Mathf.Clamp(Vector3.Dot(physical-Owner.TransformPoint(c.neutralHub),Owner.up),-maximumVisualTravel,maximumVisualTravel);
    float sag=armReach-Mathf.Sqrt(Mathf.Max(.0001f,armReach*armReach-rise*rise));
    var localDelta=new Vector3(-Mathf.Sign(c.neutralHub.x)*sag,rise,0);
    var delta=Owner.TransformVector(localDelta);var visual=Owner.TransformPoint(c.neutralHub)+delta;
    // WheelCollider is a vertical-travel approximation; show the authored rigid-link arc.
    // The offset is reported (at9cm travel, approximately11mm), never hidden as exact physics.
    maximumWheelProxyOffset=Mathf.Max(maximumWheelProxyOffset,Vector3.Distance(visual,physical));
    var shift=visual-c.wheel.position;if(c.upright)c.upright.position+=shift;c.wheel.position=visual;
    if(c.suspension)c.suspension.position=Owner.TransformPoint(c.neutralSuspension)+delta;
    foreach(var link in c.rigidLinks)
    {
     if(link==null||!link.part)continue;
     var a=Owner.TransformPoint(link.fixedLocal);var b=visual+Owner.TransformVector(link.endOffsetFromHub);
     link.part.position=a;link.part.rotation=Quaternion.FromToRotation(Owner.TransformVector(link.restDirectionLocal),b-a)*Owner.rotation*link.restVehicleRotation;
     maximumRigidLinkError=Mathf.Max(maximumRigidLinkError,Mathf.Abs(Vector3.Distance(a,b)-link.restDirectionLocal.magnitude));
    }
    if(c.shockBody&&c.shockRod)
    {
     var top=Owner.TransformPoint(c.topLocal);var foot=Owner.TransformPoint(c.footLocal)+delta;
     c.shockBody.position=top;c.shockRod.position=foot;
     var turn=Quaternion.FromToRotation(Owner.TransformVector(c.topLocal-c.footLocal),top-foot);
     c.shockBody.rotation=turn*Owner.rotation*c.bodyRotation;c.shockRod.rotation=turn*Owner.rotation*c.rodRotation;
     if(c.coil)
     {
      var coilFoot=Owner.TransformPoint(c.coilFootLocal)+delta;c.coil.position=coilFoot;
      c.coil.rotation=Quaternion.FromToRotation(Owner.TransformVector(c.topLocal-c.coilFootLocal),top-coilFoot)*Owner.rotation*c.coilRotation;
      var scale=c.coilScale;if(c.springLength>.01f)scale[c.coilAxis]*=Vector3.Distance(top,coilFoot)/c.springLength;c.coil.localScale=scale;
     }
    }
    if(c.shaft&&c.shaftLength>.01f)
    {
     var start=Owner.TransformPoint(c.shaftFixedLocal);var end=visual+Owner.TransformVector(c.shaftHubOffset);c.shaft.position=start;
     c.shaft.rotation=Quaternion.FromToRotation(Owner.TransformVector(c.shaftDirection),end-start)*Owner.rotation*c.shaftRotation;
     var scale=c.shaftScale;scale[c.shaftAxis]*=Vector3.Distance(start,end)/c.shaftLength;c.shaft.localScale=scale;
    }
   }
  }
  public object NativeSnapshot()=>new{readyToDrive=ReadyToDrive,doorLeft=leftDoor.weight,doorRight=rightDoor.weight,serviceLeft=leftService.weight,serviceRight=rightService.weight,brake=brakePedal.weight,throttle=throttlePedal.weight,maximumWheelProxyOffset,maximumRigidLinkError,cornerBindings=corners.Length};
 }
}
