using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 public sealed class ResidentVectorConverter:Newtonsoft.Json.JsonConverter<Vector3>
 {
  public override void WriteJson(Newtonsoft.Json.JsonWriter writer,Vector3 value,Newtonsoft.Json.JsonSerializer serializer)
  {writer.WriteStartObject();writer.WritePropertyName("x");writer.WriteValue(value.x);writer.WritePropertyName("y");writer.WriteValue(value.y);writer.WritePropertyName("z");writer.WriteValue(value.z);writer.WriteEndObject();}
  public override Vector3 ReadJson(Newtonsoft.Json.JsonReader reader,Type type,Vector3 existing,bool hasExisting,Newtonsoft.Json.JsonSerializer serializer)
  {var j=Newtonsoft.Json.Linq.JObject.Load(reader);return new Vector3((float)j["x"],(float)j["y"],(float)j["z"]);}
 }
 [Serializable] public sealed class ResidentNetwork
 {
  [Serializable] public sealed class Point
  {
   public string zone,label; [Newtonsoft.Json.JsonConverter(typeof(ResidentVectorConverter))] public Vector3 position; public int[] links;
   public bool destination; public float facing;
  }
  static readonly Dictionary<TextAsset,ResidentNetwork> loadedAssets=new Dictionary<TextAsset,ResidentNetwork>();
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
  static void ResetLoadedAssets()=>loadedAssets.Clear();
  public static ResidentNetwork FromAsset(TextAsset asset)
  {
   if(!asset)throw new ArgumentNullException(nameof(asset));
   if(!loadedAssets.TryGetValue(asset,out var value))
   {value=Newtonsoft.Json.JsonConvert.DeserializeObject<ResidentNetwork>(asset.text);loadedAssets.Add(asset,value);}
   return value;
  }
  public Point[] points;
  int[] components;
  public int Component(int node)
  {
   if(node<0)return -1;
   if(components==null)
   {
    components=new int[points.Length];for(int i=0;i<components.Length;i++)components[i]=-1;
    var queue=new Queue<int>();int group=0;
    for(int i=0;i<points.Length;i++)if(components[i]<0)
    {components[i]=group;queue.Enqueue(i);while(queue.Count>0){int p=queue.Dequeue();foreach(int next in points[p].links)if(components[next]<0){components[next]=group;queue.Enqueue(next);}}group++;}
   }
   return components[node];
  }
  public int Nearest(Vector3 p,string zone=null)
  {
   int best=-1;float distance=float.MaxValue;
   for(int i=0;i<points.Length;i++)if(zone==null||points[i].zone==zone)
   {float d=(p-points[i].position).sqrMagnitude;if(d<distance){distance=d;best=i;}}
   return best;
  }
  public List<int> Path(int from,int to,Func<int,int,bool> edgeAllowed=null)
  {
   var result=new List<int>();if(from<0||to<0)return result;
   if(Component(from)!=Component(to))return result;
   var previous=new int[points.Length];for(int i=0;i<points.Length;i++)previous[i]=-1;
   var queue=new Queue<int>();queue.Enqueue(from);previous[from]=from;
   while(queue.Count>0)
   {
    int current=queue.Dequeue();if(current==to){for(int i=to;i!=from;i=previous[i])result.Add(i);result.Reverse();return result;}
    foreach(int next in points[current].links)
     if(previous[next]<0&&(edgeAllowed==null||edgeAllowed(current,next))){previous[next]=current;queue.Enqueue(next);}
   }
   return result;
  }
 }
 /// Destination-based routines using authored, capsule-verified paths. Motion is evaluated
 /// every frame, including off-screen, so the population experiment does not hide AI cost.
 public sealed class ResidentRoutine:MonoBehaviour
 {
  public ActorAnimation actor;
  public string homeZone;
  public int identity;
  public bool child;
  public bool stayInHomeZone;
  public float speed=1.35f,radius=.28f,height=1.8f;
  public Vector2 pauseSeconds=new Vector2(12,38);
  public TextAsset networkAsset;
  [NonSerialized] public ResidentNetwork network;
  public string Activity{get;private set;}="Settling";
  public int CompletedActivities{get;private set;}
  public int CompletedJourneys{get;private set;}
  public int PlayActions{get;private set;}
  public float Travelled{get;private set;}
  public float YieldSeconds{get;private set;}
  public int Goal=>goal;
  public int LastGoal=>lastGoal;
  public float ActivitySeconds=>remaining;
  public bool PerformingPlay=>playing;
  public static readonly List<ResidentRoutine> Active=new List<ResidentRoutine>();
  System.Random random;GameSession session;NpcAgent agent;ActorLookAt gaze;Transform usualGazeTarget;
  readonly List<int> path=new List<int>();int next,current=-1,goal=-1,lastGoal=-1,previousGoal=-1;
  readonly List<Vector3> detour=new List<Vector3>();int detourNext,detours;
  bool Detouring=>detourNext<detour.Count;
  float remaining,activityElapsed,playSeconds,stuckSeconds,replanAfter,routeCheckAfter;
  float motionSpeed;
  int replans;
  Collider lastObstacle;
  Transform leftFoot,rightFoot;
  ResidentRoutine yieldTo;
  Vector3 yieldTarget,yieldForward;
  float giveWaySeconds;
  string lastActivity="";
  bool ready,playing;
  bool requestedDestination;
  public bool AtRequestedDestination=>requestedDestination&&!Detouring&&next>=path.Count&&goal>=0&&Vector3.Distance(transform.position,network.points[goal].position)<.1f;
  public bool HasRequestedDestination=>requestedDestination;
  ResidentRoutine partner;
  readonly RaycastHit[] obstacles=new RaycastHit[24];
  readonly Collider[] neighbours=new Collider[32];
  void OnEnable(){if(!Active.Contains(this))Active.Add(this);}
  void OnDisable(){Active.Remove(this);if(partner&&partner.partner==this){partner.partner=null;partner.Activity="Watching the street";}}
  void Start()
  {
   if(!actor)actor=GetComponentInChildren<ActorAnimation>();
   session=FindAnyObjectByType<GameSession>();agent=GetComponent<NpcAgent>();
   gaze=actor?actor.GetComponent<ActorLookAt>():null;if(gaze)usualGazeTarget=gaze.target;
   if(actor)foreach(var bone in actor.GetComponentsInChildren<Transform>(true))
   {if(bone.name=="LeftFoot")leftFoot=bone;else if(bone.name=="RightFoot")rightFoot=bone;}
   random=new System.Random(291129+identity*7919);
   if(network==null&&networkAsset)network=ResidentNetwork.FromAsset(networkAsset);
   if(network==null||network.points==null||network.points.Length<2){enabled=false;return;}
   current=network.Nearest(transform.position,homeZone);if(current<0){enabled=false;return;}
   remaining=Range(2,9);ready=true;
  }
  float Range(float a,float b)=>Mathf.Lerp(a,b,(float)random.NextDouble());
  void Update()
  {
   if(!ready||PhotoMode.Active||session&&(!session.HasStarted||session.State!=CityState.Play)||agent&&agent.talking)return;
   Step(Time.deltaTime);
  }
  public void Step(float dt)
  {
   if(dt<=0||!ready)return;
   replanAfter-=dt;routeCheckAfter-=dt;
   if(yieldTo&&GiveWay(dt))return;
   if(Detouring||next<path.Count){Walk(dt);return;}
   motionSpeed=0;
   if(requestedDestination)
   {
    SetMotion(0);
    if(!AtRequestedDestination&&replanAfter<=0)PlanTo(goal);
    return;
   }
   activityElapsed+=dt;remaining-=dt;
   if(playing&&activityElapsed>=playSeconds){playing=false;if(actor)actor.SetMotion(0,false,false);}
   if(partner&&(!partner.enabled||Vector3.Distance(transform.position,partner.transform.position)>2.8f)){partner=null;Activity="Watching the street";}
   if(gaze){if(!usualGazeTarget&&gaze.target&&(!partner||gaze.target!=partner.transform))usualGazeTarget=gaze.target;gaze.target=partner?partner.transform:usualGazeTarget?usualGazeTarget:session&&session.player?session.player.transform:null;}
   if(partner){Face(partner.transform.position,dt);if(actor)actor.SetMotion(0,false,!child&&actor.talk!=null);}
   else if(actor)actor.SetMotion(0,false,playing);
   if(remaining<=0){CompletedActivities++;ChooseDestination();}
  }
  public bool RequestDestination(Vector3 destination)
  {
   if(!ready)return false;int start=network.Nearest(transform.position),end=network.Nearest(destination);
   if(network.Component(start)!=network.Component(end))return false;
   goal=end;requestedDestination=true;path.Clear();detour.Clear();yieldTo=null;detourNext=0;next=0;lastObstacle=null;PlanTo(end);Activity="Returning to a delivery";return true;
  }
  public void ResumeRoutine()
  {requestedDestination=false;path.Clear();detour.Clear();yieldTo=null;detourNext=0;next=0;Activity="Between deliveries";remaining=random==null?3:Range(2,6);}
  void ChooseDestination()
  {
   if(partner&&partner.partner==this){partner.partner=null;partner.Activity="Watching the street";}partner=null;
   current=network.Nearest(transform.position);
   // Prefer a different destination, then a different district every fourth errand.
   var candidates=new List<int>();bool visit=!child&&!stayInHomeZone&&CompletedActivities%4==0;
   for(int i=0;i<network.points.Length;i++)
   {
    var p=network.points[i];if(!p.destination||i==current||i==lastGoal||i==previousGoal||network.Component(current)!=network.Component(i))continue;
    if(Vector3.Distance(transform.position,p.position)<2.5f)continue;
    if((child||stayInHomeZone)&&p.zone!=homeZone)continue;
    if(!visit&&p.zone!=homeZone)continue;
    bool occupied=false;foreach(var other in Active)if(other!=this&&other.goal==i&&other.network==network){occupied=true;break;}
    if(!occupied)candidates.Add(i);
   }
   for(int attempts=0;attempts<24&&candidates.Count>0;attempts++)
   {
    int index=random.Next(candidates.Count),candidate=candidates[index];candidates.RemoveAt(index);
    if(!PlanTo(candidate))continue;
    previousGoal=lastGoal;lastGoal=goal;goal=candidate;
    Activity="Walking to "+network.points[goal].label;stuckSeconds=0;return;
   }
   Activity="Watching the street";remaining=Range(8,18);activityElapsed=0;
  }
  void Arrive()
  {
   CompletedJourneys++;current=goal;path.Clear();detour.Clear();detourNext=0;next=0;activityElapsed=0;playing=false;
   remaining=Range(pauseSeconds.x,pauseSeconds.y);
   SetMotion(0);
   if(child&&lastActivity!="Playing"&&actor&&actor.talk&&random.Next(3)==0)
   {
    Activity="Playing";playing=true;playSeconds=actor.talk.length/Mathf.Max(.01f,actor.IdleRate);PlayActions++;
    remaining=Mathf.Max(remaining,playSeconds+Range(4,10));
   }
   else
   {
    Activity=lastActivity=="Resting"?"Watching the street":random.Next(2)==0?"Resting":"Watching the street";
    // A social gesture requires another person who is actually here and paused.
    foreach(var other in Active)
     if(other!=this&&other.child==child&&other.next>=other.path.Count&&!other.partner&&!other.playing&&
        Vector3.Distance(transform.position,other.transform.position)<2.8f&&other.remaining>3)
     {partner=other;other.partner=this;Activity="Conversation";other.Activity="Conversation";remaining=Mathf.Min(remaining,other.remaining);break;}
   }
   lastActivity=Activity;
   // Keep the arrival heading. Existing head behaviour supplies small glances;
   // an activity never snaps the entire body to an arbitrary waypoint yaw.
  }
  void Walk(float dt)
  {
   // Re-evaluate the next authored edge before reaching a newly parked vehicle.
   // Replanning uses the same saved graph and never pushes or teleports an actor.
   if(routeCheckAfter<=0)
   {
    routeCheckAfter=.65f+(identity%7)*.03f;
    var traffic=ResidentNavigation.Capture(radius,height);
    var toward=Detouring?detour[detourNext]:network.points[path[next]].position;
    if(!ResidentNavigation.Clear(transform.position,toward,traffic)&&replanAfter<=0)
    {if(!PlanTo(goal)){SetMotion(0);return;}}
    if(!Detouring&&next>=path.Count){Arrive();return;}
   }
   Vector3 target=Detouring?detour[detourNext]:network.points[path[next]].position,delta=target-transform.position;
   Vector3 direction=Vector3.ProjectOnPlane(delta,Vector3.up);float distance=direction.magnitude;
   if(distance<.07f)
   {if(Detouring)detourNext++;else next++;if(!Detouring&&next>=path.Count)Arrive();return;}
   var forward=direction/distance;float step=Mathf.Min(speed*dt,distance);bool blocked=false;Collider obstacle=null;ResidentRoutine peer=null;
   // Braking gives the player, vehicles and residents space; no rigidbody pushing.
   int hits=Physics.CapsuleCastNonAlloc(transform.position+Vector3.up*(radius+.08f),transform.position+Vector3.up*(height-radius),radius,
    forward,obstacles,Mathf.Min(distance,Mathf.Max(.35f,step+.1f)),~0,QueryTriggerInteraction.Ignore);
   for(int i=0;i<hits;i++)
   {
    var hit=obstacles[i];if(!hit.collider||hit.transform.IsChildOf(transform))continue;
    var other=hit.collider.GetComponentInParent<ResidentRoutine>();
    if(hit.normal.y>.65f)continue;blocked=true;obstacle=hit.collider;break;
   }
   // Other routines have already moved their transforms this frame, while PhysX
   // may still hold last fixed-step trigger positions. Use current positions for
   // swept personal space rather than letting a low frame rate merge the crowd.
   foreach(var other in Active)
   {
    if(!other||other==this||Mathf.Abs(other.transform.position.y-transform.position.y)>Mathf.Min(height,other.height))continue;
    var separation=Vector3.ProjectOnPlane(other.transform.position-transform.position,Vector3.up);float along=Vector3.Dot(forward,separation);
    if(along<0)continue;
    float space=radius+other.radius+.08f;
    if((separation-forward*Mathf.Clamp(along,0,step+.15f)).sqrMagnitude<space*space)
    {blocked=true;obstacle=other.GetComponent<Collider>();peer=other;break;}
   }
   if(blocked)
   {
    YieldSeconds+=dt;stuckSeconds+=dt;SetMotion(0);lastObstacle=obstacle;
    if(peer&&(peer.Detouring||peer.next<peer.path.Count))
    {
     if(identity>peer.identity&&BeginGiveWay(peer,forward)){GiveWay(dt);return;}
     // The lower identity keeps its course while its partner steps clear. Two
     // simultaneous replans otherwise make the same pair circle forever.
     if(stuckSeconds<2.5f)return;
    }
    if(stuckSeconds>.3f&&replanAfter<=0&&PlanTo(goal))return;
    if(stuckSeconds>3&&!requestedDestination){path.Clear();detour.Clear();detourNext=0;next=0;remaining=Range(.5f,1.5f);Activity="Taking another route";stuckSeconds=0;return;}
    if(stuckSeconds>.4f&&TryStepAside(forward,dt))return;
    return;
   }
   stuckSeconds=0;Vector3 previous=transform.position;
   var destination=previous+forward*step;destination.y=Mathf.Lerp(previous.y,target.y,Mathf.Clamp01(step/distance));
   transform.position=destination;Travelled+=Vector3.Distance(previous,destination);Face(target,dt);
   SetMotion(step/dt);
  }
  bool PlanTo(int destination)
  {
   replanAfter=1f+(identity%11)*.08f;
   var traffic=ResidentNavigation.Capture(radius,height,lastObstacle);
   int start=ResidentNavigation.ReachableStart(network,transform.position,traffic,transform,radius,height);
   if(start<0)return false;
   var route=network.Path(start,destination,(a,b)=>ResidentNavigation.Clear(network.points[a].position,network.points[b].position,traffic));
   List<Vector3> local=null;int rejoin=-1;
   // A sparse authored network can offer a city-sized loop around a small parked
   // vehicle. Compare that route with a supported local connector, rather than
   // reserving local avoidance only for completely disconnected graph routes.
   var direct=network.Path(start,destination);
   float RouteLength(List<int> nodes)
   {
    float length=0;var from=transform.position;
    foreach(int node in nodes){var to=network.points[node].position;length+=Vector3.Distance(from,to);from=to;}
    return length;
   }
   float best=route.Count>0||start==destination?RouteLength(route):float.PositiveInfinity;
   bool blocked=false;var previous=network.points[start].position;
   foreach(int node in direct)
   {var to=network.points[node].position;if(!ResidentNavigation.Clear(previous,to,traffic)){blocked=true;break;}previous=to;}
   if(blocked)
   {
    for(int i=0;i<direct.Count&&i<16;i++)
    {
     var to=network.points[direct[i]].position;
     if(Vector3.Distance(transform.position,to)>18)break;
     if(!ResidentNavigation.TryDetour(transform.position,to,transform,radius,height,identity,out var candidate))continue;
     float length=0;var from=transform.position;
     foreach(var point in candidate){length+=Vector3.Distance(from,point);from=point;}
     for(int j=i+1;j<direct.Count;j++){var point=network.points[direct[j]].position;length+=Vector3.Distance(from,point);from=point;}
     if(length>=best)continue;
     best=length;local=candidate;rejoin=i;route=new List<int>(direct);
    }
   }
   if(start!=destination&&route.Count==0)return false;
   if(Vector3.Distance(transform.position,network.points[start].position)>.07f)route.Insert(0,start);
   path.Clear();path.AddRange(route);next=0;detour.Clear();detourNext=0;
   if(local!=null){if(route[0]==start)rejoin++;detour.AddRange(local);next=rejoin+1;detours++;}
   replans++;lastObstacle=null;stuckSeconds=0;
   return true;
  }
  void SetMotion(float value){motionSpeed=value;if(actor)actor.SetMotion(value,false,false);}
  bool BeginGiveWay(ResidentRoutine peer,Vector3 forward)
  {
   var side=Vector3.Cross(Vector3.up,forward)*(identity%2==0?1:-1);
   for(int i=0;i<2;i++)
   {
    var target=transform.position+side*(i==0?.85f:-.85f);
    if(!ResidentNavigation.WalkableSegment(transform.position,target,transform,radius,height)||ResidentOccupies(target))continue;
    yieldTo=peer;yieldTarget=target;yieldForward=forward;giveWaySeconds=0;return true;
   }
   return false;
  }
  bool ResidentOccupies(Vector3 point)
   =>Active.Any(other=>other&&other!=this&&Mathf.Abs(other.transform.position.y-point.y)<Mathf.Min(height,other.height)&&
      Vector3.ProjectOnPlane(other.transform.position-point,Vector3.up).sqrMagnitude<Mathf.Pow(radius+other.radius+.08f,2));
  bool GiveWay(float dt)
  {
   giveWaySeconds+=dt;
   if(!yieldTo||!yieldTo.enabled||Vector3.Distance(transform.position,yieldTo.transform.position)>3||
      Vector3.Dot(yieldTo.transform.position-transform.position,yieldForward)<-.8f||giveWaySeconds>3.5f)
   {yieldTo=null;return false;}
   if(Vector3.ProjectOnPlane(yieldTarget-transform.position,Vector3.up).magnitude>.05f)
   {
    if(!MoveAside(yieldTarget,dt))SetMotion(0);
   }
   else SetMotion(0);
   return true;
  }
  bool MoveAside(Vector3 target,float dt)
  {
   var proposed=Vector3.MoveTowards(transform.position,target,speed*dt);
   if(ResidentOccupies(proposed))return false;
   if(!Physics.Raycast(proposed+Vector3.up*.6f,Vector3.down,out var floor,1.2f,~(1<<8),QueryTriggerInteraction.Ignore)||floor.normal.y<.7f||Mathf.Abs(floor.point.y-proposed.y)>.2f)return false;
   var travel=proposed-transform.position;
   int swept=Physics.CapsuleCastNonAlloc(transform.position+Vector3.up*(radius+.08f),transform.position+Vector3.up*(height-radius),radius,travel.normalized,obstacles,travel.magnitude,~0,QueryTriggerInteraction.Ignore);
   for(int i=0;i<swept;i++)if(obstacles[i].collider&&!obstacles[i].transform.IsChildOf(transform)&&obstacles[i].normal.y<.65f&&!obstacles[i].collider.GetComponentInParent<ResidentRoutine>())return false;
   int count=Physics.OverlapCapsuleNonAlloc(proposed+Vector3.up*(radius+.08f),proposed+Vector3.up*(height-radius),radius,neighbours,~0,QueryTriggerInteraction.Collide);
   for(int i=0;i<count;i++)if(neighbours[i]&&!neighbours[i].transform.IsChildOf(transform)&&!neighbours[i].isTrigger&&!neighbours[i].GetComponentInParent<ResidentRoutine>())return false;
   proposed.y=floor.point.y;float distance=Vector3.Distance(transform.position,proposed);Face(proposed,dt);Travelled+=distance;transform.position=proposed;SetMotion(distance/dt);return true;
  }
  bool TryStepAside(Vector3 forward,float dt)
  {
   var side=Vector3.Cross(Vector3.up,forward)*(identity%2==0?1:-1);
   for(int sideIndex=0;sideIndex<2;sideIndex++)
   {
    float sign=sideIndex==0?1:-1;
    var proposed=transform.position+side*(sign*Mathf.Min(.55f,speed*dt));
    if(MoveAside(proposed,dt))return true;
   }
   return false;
  }
  void Face(Vector3 p,float dt)
  {var d=Vector3.ProjectOnPlane(p-transform.position,Vector3.up);if(d.sqrMagnitude>.001f)transform.rotation=Quaternion.RotateTowards(transform.rotation,Quaternion.LookRotation(d),150*dt);}
  public object Snapshot()=>new{name,identity,child,homeZone,Activity,goal,lastGoal,CompletedActivities,CompletedJourneys,PlayActions,Travelled,YieldSeconds,
   remaining,PerformingPlay,AtRequestedDestination,position=new[]{transform.position.x,transform.position.y,transform.position.z},clip=actor?actor.CurrentClip:null,
   partner=partner?partner.identity:(int?)null,walking=Detouring||next<path.Count,motionSpeed,replans,detours,
   locomotionClip=actor&&actor.walk?actor.walk.name:null,idleUsedForWalking=actor&&actor.walk==actor.idle,
   animationPlaying=actor&&actor.animationSource&&actor.walk&&actor.animationSource.IsPlaying(actor.walk.name),
   animationTime=actor&&actor.animationSource&&actor.walk&&actor.animationSource[actor.walk.name]!=null?actor.animationSource[actor.walk.name].time:0,
   leftFoot=FootPosition(leftFoot),rightFoot=FootPosition(rightFoot),vehiclePenetration=VehiclePenetration()};
  float VehiclePenetration()
  {
   var capsule=GetComponent<CapsuleCollider>();if(!capsule)return 0;
   int count=Physics.OverlapCapsuleNonAlloc(transform.position+Vector3.up*(radius+.08f),transform.position+Vector3.up*(height-radius),radius,neighbours,~0,QueryTriggerInteraction.Ignore);
   float depth=count==neighbours.Length?1:0;
   for(int i=0;i<count;i++)
   {
    var other=neighbours[i];if(!other||other is WheelCollider||!other.GetComponentInParent<YardMuleVehicle>())continue;
    if(Physics.ComputePenetration(capsule,capsule.transform.position,capsule.transform.rotation,other,other.transform.position,other.transform.rotation,out _,out float overlap))depth=Mathf.Max(depth,overlap);
   }
   return depth;
  }
  float[] FootPosition(Transform foot)
  {if(!foot||!actor)return null;var p=actor.transform.InverseTransformPoint(foot.position);return new[]{p.x,p.y,p.z};}
 }
}
