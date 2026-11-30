using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Explicit development-only population fixture. It clones existing character assets,
 /// never geometry, and is absent from ordinary launches, saves and release behaviour.
 public sealed class PopulationTrial:MonoBehaviour
 {
  string folder;ResidentNetwork network;GameSession session;
  readonly List<GameObject> copies=new List<GameObject>();
  ActorAnimation[] original;ActorAnimation[] templates;int target;
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
  static void Bootstrap()
  {
   if(!Debug.isDebugBuild||Environment.GetEnvironmentVariable("ATHEN_POPULATION_TRIAL")!="1")return;
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--athen-qa");if(i<0||i+1>=args.Length)return;
   var t=new GameObject("Opt-in population trial").AddComponent<PopulationTrial>();t.folder=Path.GetFullPath(args[i+1]);
  }
  void Start()
  {
   var authored=GameObject.Find(WardPopulationRoster.RootName);if(authored)authored.SetActive(false);
   session=FindAnyObjectByType<GameSession>();
   network=LoadNetwork("PopulationTrialNetwork");
   BindAuthoredRoutines();
  }
  ResidentNetwork LoadNetwork(string name)
  {
   var text=Resources.Load<TextAsset>(name);
   if(text)return JsonConvert.DeserializeObject<ResidentNetwork>(text.text);
   var directory=Environment.GetEnvironmentVariable("ATHEN_POPULATION_DATA");
   if(string.IsNullOrEmpty(directory))throw new Exception("Opt-in trial network unavailable: "+name);
   return JsonConvert.DeserializeObject<ResidentNetwork>(File.ReadAllText(Path.Combine(directory,name+".json")));
  }
  void BindAuthoredRoutines()
  {
   // A scripts-only trial can use the verified ground-r5 art package. Apply the
   // same saved routine bindings explicitly; never alter geometry or materials.
   var childNetwork=LoadNetwork("ChildrenRoutineNetwork");int index=0;
   foreach(var actor in FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Where(a=>a.name=="CourtyardBoy"||a.name=="CourtyardGirl").OrderBy(a=>a.name,StringComparer.Ordinal))
   {
    var walker=actor.GetComponentInParent<AmbientWalker>();walker.enabled=false;
    var r=walker.GetComponent<ResidentRoutine>();if(!r)r=walker.gameObject.AddComponent<ResidentRoutine>();
    r.actor=actor;r.network=childNetwork;r.homeZone="Courtyard children";r.identity=101+index;r.child=true;r.radius=.18f;r.height=1.4f;
    r.speed=actor.walkStrideSpeed;r.pauseSeconds=new Vector2(10,35);
    var start=index++==0?new Vector3(-13,0,-65):new Vector3(-10.8f,0,-66.6f);r.transform.position=childNetwork.points[childNetwork.Nearest(start)].position;
   }
   index=0;
   foreach(var worker in FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None))
   {
    var r=worker.GetComponent<ResidentRoutine>();if(!r)r=worker.gameObject.AddComponent<ResidentRoutine>();r.enabled=false;
    r.actor=worker.actor;r.network=network;r.homeZone="Karaveen";r.identity=201+index++;r.radius=.26f;r.speed=worker.actor.walkStrideSpeed;
    r.stayInHomeZone=true;r.pauseSeconds=new Vector2(18,55);worker.offDutyRoutine=r;
   }
   foreach(var spec in new[]{("cam_routine_children",new Vector3(-8.5f,1.7f,-61),new Vector3(-12,1.1f,-67)),("cam_routine_yard",new Vector3(78,1.7f,14),new Vector3(88,1.2f,20))})
   {
    if(FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None).Any(c=>c.name==spec.Item1))continue;
    var c=new GameObject(spec.Item1).AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=650;
    c.transform.SetPositionAndRotation(spec.Item2,Quaternion.LookRotation(spec.Item3-spec.Item2));
   }
  }
  void Update()
  {
   if(string.IsNullOrEmpty(folder))return;string path=Path.Combine(folder,"population-command.json");if(!File.Exists(path))return;
   string id=null;
   try
   {
    var j=JObject.Parse(File.ReadAllText(path));File.Delete(path);id=(string)j["id"];
    switch((string)j["action"])
    {
     case "set":SetPopulation((int)j["total"]);break;
     case "snapshot":break;
     default:throw new Exception("Unknown population trial operation");
    }
    Write(new{id,success=true,state=Snapshot()});
   }
   catch(Exception e){Write(new{id,success=false,error=e.ToString()});}
  }
  void Write(object value)
  {
   var path=Path.Combine(folder,"population-state.json");File.WriteAllText(path+".tmp",JsonConvert.SerializeObject(value,Formatting.Indented));
   if(File.Exists(path))File.Replace(path+".tmp",path,null);else File.Move(path+".tmp",path);
  }
  public static bool IsWardPerson(ActorAnimation actor)
  {
   if(actor.GetComponentInParent<PlayerMotor>())return false;
   return actor.GetComponentInParent<NpcAgent>()||actor.GetComponentInParent<AmbientWalker>()||actor.GetComponentInParent<CargoWorkerLoop>()||
    actor.GetComponentInParent<ResidentRoutine>()||actor.name=="CourtyardMender";
  }
  public static Transform PersonRoot(ActorAnimation actor)
  {
   var routine=actor.GetComponentInParent<ResidentRoutine>();if(routine)return routine.transform;
   var walker=actor.GetComponentInParent<AmbientWalker>();if(walker)return walker.transform;
   var npc=actor.GetComponentInParent<NpcAgent>();if(npc)return npc.transform;
   var worker=actor.GetComponentInParent<CargoWorkerLoop>();return worker?worker.transform:actor.transform;
  }
  void SetPopulation(int total)
  {
   if(!session||!session.HasStarted||session.State!=CityState.Play)throw new Exception("Start ordinary Play before setting population");
   if(original==null)
   {
    original=UniquePeople(FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Where(IsWardPerson));
    templates=original.Where(a=>a.walk&&a.idle&&a.walk!=a.idle&&!a.name.Contains("Boy")&&!a.name.Contains("Girl")&&
     !a.GetComponentInParent<CargoWorkerLoop>()).OrderBy(a=>a.name,StringComparer.Ordinal).ToArray();
   }
   int desired=total==0?original.Length:total;if(desired<original.Length||desired>100)throw new Exception("Population out of range: "+desired+" baseline "+original.Length);
   foreach(var copy in copies)if(copy){copy.SetActive(false);Destroy(copy);}copies.Clear();
   target=desired;var priority=new[]{"Works","Growers","Freight","Seed court","Repair court","Cistern court","South court","Karaveen","Core"};
   var zones=network.points.Where(p=>p.destination).Select(p=>p.zone).Distinct().OrderBy(x=>Array.IndexOf(priority,x)).ToArray();
   var viable=new HashSet<int>(Enumerable.Range(0,network.points.Length).Where(k=>network.points[k].destination)
    .GroupBy(k=>network.Component(k)).Where(g=>g.Count()>=4).Select(g=>g.Key));
   var reserved=new HashSet<int>();
   for(int i=0;i<desired-original.Length;i++)
   {
    string zone=zones[i%zones.Length];
    var choices=Enumerable.Range(0,network.points.Length).Where(k=>network.points[k].zone==zone&&network.points[k].links.Length>0&&viable.Contains(network.Component(k))&&!reserved.Contains(k)).ToArray();
    if(choices.Length==0)throw new Exception("No unoccupied spawn node in "+zone);
    int node=choices[(i*17+11)%choices.Length];reserved.Add(node);
    var source=templates[i%templates.Length];var root=PersonRoot(source);
    // Inactive staging prevents legacy route Start() from moving the new resident
    // before its replacement routine and identity have been assigned.
    var staging=new GameObject("Population resident "+i.ToString("D3")+" · "+zone);staging.SetActive(false);
    var copy=Instantiate(root.gameObject,staging.transform);var actor=VisualActor(copy,source.name);copy.name=source.name+" variant "+i;
    copy.transform.SetPositionAndRotation(network.points[node].position,Quaternion.Euler(0,(i*137)%360,0));
    var existing=copy.GetComponentsInChildren<MonoBehaviour>(true);
    foreach(var behaviour in existing)
     if(behaviour is AmbientWalker||behaviour is NpcAgent||behaviour is NpcBarker||behaviour is ResidentRoutine)
     {behaviour.enabled=false;Destroy(behaviour);}
    foreach(var collider in copy.GetComponentsInChildren<Collider>(true))Destroy(collider);
    foreach(var audio in copy.GetComponentsInChildren<AudioSource>(true)){audio.Stop();audio.enabled=false;}
    var capsule=copy.AddComponent<CapsuleCollider>();capsule.radius=.27f;capsule.height=1.75f;capsule.center=Vector3.up*.875f;capsule.isTrigger=true;
    var routine=copy.AddComponent<ResidentRoutine>();routine.actor=actor;routine.network=network;routine.homeZone=zone;routine.identity=1000+i;
    routine.speed=actor.walkStrideSpeed;routine.pauseSeconds=new Vector2(10+(i%5)*2,30+(i%7)*3);
    copies.Add(staging);staging.SetActive(true);
   }
  }
  public static ActorAnimation[] WardPeople()=>UniquePeople(FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Where(IsWardPerson));
  public static ActorAnimation[] UniquePeople(IEnumerable<ActorAnimation> actors)=>actors.GroupBy(a=>PersonRoot(a)).Select(g=>g.FirstOrDefault(a=>a.transform!=g.Key)??g.First()).ToArray();
  public static ActorAnimation VisualActor(GameObject root,string sourceName)=>root.GetComponentsInChildren<ActorAnimation>().FirstOrDefault(a=>a.name==sourceName)??root.GetComponentInChildren<ActorAnimation>();
  object Snapshot()
  {
   var routines=copies.Where(c=>c).SelectMany(c=>c.GetComponentsInChildren<ResidentRoutine>()).Where(r=>r.enabled).ToArray();
   var skins=copies.Where(c=>c).SelectMany(c=>c.GetComponentsInChildren<SkinnedMeshRenderer>()).ToArray();
   return new{frame=Time.frameCount,target,baseline=original?.Length??0,added=copies.Count,actual=(original?.Length??0)+copies.Count,
    existing=original?.Select(a=>new{name=a.name,root=PersonRoot(a).name,position=new[]{a.transform.position.x,a.transform.position.y,a.transform.position.z}}).ToArray(),
    templates=templates?.Select(a=>a.name).ToArray(),zones=routines.GroupBy(r=>r.homeZone).Select(g=>new{zone=g.Key,count=g.Count()}).ToArray(),
    allActors=FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Length,activeRoutines=routines.Length,renderers=skins.Length,
    visibleRenderers=skins.Count(s=>s.isVisible),routineUpdates="every frame, including off screen; no distance simplification",
    residents=routines.Select(r=>r.Snapshot()).ToArray(),children=FindObjectsByType<ResidentRoutine>(FindObjectsSortMode.None).Where(r=>r.child).Select(r=>r.Snapshot()).ToArray(),
    workers=FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None).Select(w=>w.NativeSnapshot()).ToArray()};
  }
 }
}
