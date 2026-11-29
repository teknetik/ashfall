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
  public List<int> Path(int from,int to)
  {
   var result=new List<int>();if(from<0||to<0)return result;
   if(Component(from)!=Component(to))return result;
   var previous=new int[points.Length];for(int i=0;i<points.Length;i++)previous[i]=-1;
   var queue=new Queue<int>();queue.Enqueue(from);previous[from]=from;
   while(queue.Count>0)
   {
    int current=queue.Dequeue();if(current==to){for(int i=to;i!=from;i=previous[i])result.Add(i);result.Reverse();return result;}
    foreach(int next in points[current].links)
     if(previous[next]<0){previous[next]=current;queue.Enqueue(next);}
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
  float remaining,activityElapsed,playSeconds,stuckSeconds;
  string lastActivity="";
  bool ready,playing;
  bool requestedDestination;
  public bool AtRequestedDestination=>requestedDestination&&next>=path.Count;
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
   if(next<path.Count){Walk(dt);return;}
   if(requestedDestination){if(actor)actor.SetMotion(0,false,false);return;}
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
   var route=network.Path(start,end);path.Clear();path.AddRange(route);next=0;goal=end;
   requestedDestination=true;Activity="Returning to a delivery";return true;
  }
  public void ResumeRoutine()
  {requestedDestination=false;path.Clear();next=0;Activity="Between deliveries";remaining=random==null?3:Range(2,6);}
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
    var route=network.Path(current,candidate);if(route.Count==0)continue;
    previousGoal=lastGoal;lastGoal=goal;goal=candidate;path.Clear();path.AddRange(route);next=0;
    Activity="Walking to "+network.points[goal].label;stuckSeconds=0;return;
   }
   Activity="Watching the street";remaining=Range(8,18);activityElapsed=0;
  }
  void Arrive()
  {
   CompletedJourneys++;current=goal;path.Clear();next=0;activityElapsed=0;playing=false;
   remaining=Range(pauseSeconds.x,pauseSeconds.y);
   if(actor)actor.SetMotion(0,false,false);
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
   Vector3 target=network.points[path[next]].position,delta=target-transform.position;
   Vector3 direction=Vector3.ProjectOnPlane(delta,Vector3.up);float distance=direction.magnitude;
   if(distance<.07f){next++;if(next>=path.Count)Arrive();return;}
   var forward=direction/distance;float step=Mathf.Min(speed*dt,distance);bool blocked=false;
   // Braking gives the player, vehicles and residents space; no rigidbody pushing.
   int hits=Physics.CapsuleCastNonAlloc(transform.position+Vector3.up*(radius+.08f),transform.position+Vector3.up*(height-radius),radius,
    forward,obstacles,Mathf.Min(distance,Mathf.Max(.35f,step+.1f)),~0,QueryTriggerInteraction.Ignore);
   for(int i=0;i<hits;i++)
   {
    var hit=obstacles[i];if(!hit.collider||hit.transform.IsChildOf(transform))continue;
    var other=hit.collider.GetComponentInParent<ResidentRoutine>();
    if(other&&other.identity>identity&&Vector3.Dot(other.transform.forward,forward)<-.5f)continue;
    if(hit.normal.y>.65f)continue;blocked=true;break;
   }
   // Trial actors' capsule colliders remain triggers so inherited interaction rays do
   // not select duplicate residents. Include those triggers explicitly for avoidance.
   int n=Physics.OverlapSphereNonAlloc(transform.position+forward*.55f+Vector3.up*.8f,.43f,neighbours,~0,QueryTriggerInteraction.Collide);
   for(int i=0;i<n;i++)
   {
    var c=neighbours[i];if(!c||c.transform.IsChildOf(transform))continue;
    var other=c.GetComponentInParent<ResidentRoutine>();if(!other)continue;
    Vector3 separation=Vector3.ProjectOnPlane(other.transform.position-transform.position,Vector3.up);
    if(separation.magnitude<radius+other.radius+.15f&&Vector3.Dot(forward,separation)>0&&
      (other.next>=other.path.Count||other.identity<identity)){blocked=true;break;}
   }
   if(blocked)
   {
    YieldSeconds+=dt;stuckSeconds+=dt;if(actor)actor.SetMotion(0,false,false);
    if(stuckSeconds>6){path.Clear();next=0;remaining=Range(3,7);Activity="Yielding";stuckSeconds=0;requestedDestination=false;return;}
    if(stuckSeconds>.4f&&TryStepAside(forward,dt))return;
    return;
   }
   stuckSeconds=0;Vector3 previous=transform.position;
   var destination=previous+forward*step;destination.y=Mathf.Lerp(previous.y,target.y,Mathf.Clamp01(step/distance));
   transform.position=destination;Travelled+=Vector3.Distance(previous,destination);Face(target,dt);
   if(actor)actor.SetMotion(speed,false,false);
  }
  bool TryStepAside(Vector3 forward,float dt)
  {
   var side=Vector3.Cross(Vector3.up,forward)*(identity%2==0?1:-1);
   for(int sideIndex=0;sideIndex<2;sideIndex++)
   {
    float sign=sideIndex==0?1:-1;
    var proposed=transform.position+side*(sign*Mathf.Min(.55f,speed*dt));
    if(!Physics.Raycast(proposed+Vector3.up*.6f,Vector3.down,out var floor,1.2f,~(1<<8),QueryTriggerInteraction.Ignore)||floor.normal.y<.7f||Mathf.Abs(floor.point.y-proposed.y)>.2f)continue;
    int count=Physics.OverlapCapsuleNonAlloc(proposed+Vector3.up*(radius+.08f),proposed+Vector3.up*(height-radius),radius,neighbours,~0,QueryTriggerInteraction.Collide);
    bool clear=true;
    for(int i=0;i<count;i++)if(neighbours[i]&&!neighbours[i].transform.IsChildOf(transform)&&
      (!neighbours[i].isTrigger||neighbours[i].GetComponentInParent<ResidentRoutine>())){clear=false;break;}
    if(!clear)continue;proposed.y=floor.point.y;Face(proposed,dt);Travelled+=Vector3.Distance(transform.position,proposed);transform.position=proposed;
    if(actor)actor.SetMotion(speed,false,false);return true;
   }
   return false;
  }
  void Face(Vector3 p,float dt)
  {var d=Vector3.ProjectOnPlane(p-transform.position,Vector3.up);if(d.sqrMagnitude>.001f)transform.rotation=Quaternion.RotateTowards(transform.rotation,Quaternion.LookRotation(d),150*dt);}
  public object Snapshot()=>new{name,identity,child,homeZone,Activity,goal,lastGoal,CompletedActivities,CompletedJourneys,PlayActions,Travelled,YieldSeconds,
   remaining,PerformingPlay,position=new[]{transform.position.x,transform.position.y,transform.position.z},clip=actor?actor.CurrentClip:null,
   partner=partner?partner.identity:(int?)null,walking=next<path.Count};
 }
}
