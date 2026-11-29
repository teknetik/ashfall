using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
namespace AthenHill.Editor
{
 public static class WardPopulation20261129
 {
  const string Evidence="../evidence/population/20261129/";
  const string ResourcesPath="Assets/AthenHill/Resources/";
  static readonly List<ResidentNetwork.Point> points=new List<ResidentNetwork.Point>();
  static readonly List<HashSet<int>> links=new List<HashSet<int>>();
  static readonly Dictionary<string,int> keys=new Dictionary<string,int>();
  static readonly List<object> rejected=new List<object>();
  static bool Dynamic(Collider c)=>c.GetComponentInParent<ActorAnimation>()||c.GetComponentInChildren<ActorAnimation>()||
   c.GetComponentInParent<PlayerMotor>()||c.GetComponentInParent<AmbientWalker>()||c.GetComponentInParent<CargoWorkerLoop>();
  static bool Ground(Vector3 p,out Vector3 floor,float radius,float height)
  {
   floor=p;var hit=Physics.RaycastAll(p+Vector3.up*1.1f,Vector3.down,2.5f,~0,QueryTriggerInteraction.Ignore)
    .Where(h=>h.normal.y>.7f&&!Dynamic(h.collider)).OrderBy(h=>Mathf.Abs(h.point.y-p.y)).FirstOrDefault();
   if(!hit.collider||Mathf.Abs(hit.point.y-p.y)>.65f)return false;floor=hit.point;
   foreach(var c in Physics.OverlapCapsule(floor+Vector3.up*(radius+.08f),floor+Vector3.up*(height-radius),radius,~0,QueryTriggerInteraction.Ignore))
    if(!Dynamic(c))return false;
   return true;
  }
  static int Add(Vector3 p,string zone,bool destination,float radius,float height)
  {
   if(!Ground(p,out var floor,radius,height))return -1;
   string key=Mathf.RoundToInt(floor.x*20)+":"+Mathf.RoundToInt(floor.z*20)+":"+Mathf.RoundToInt(floor.y*20);
   if(keys.TryGetValue(key,out int old)){points[old].destination|=destination;return old;}
   int index=points.Count;keys[key]=index;
   points.Add(new ResidentNetwork.Point{zone=zone,position=floor,destination=destination,label=zone+" stop "+index,facing=index*137%360});links.Add(new HashSet<int>());return index;
  }
  static bool Clear(int a,int b,float radius,float height)
  {
   Vector3 from=points[a].position,to=points[b].position;int samples=Mathf.CeilToInt(Vector3.Distance(from,to)/.25f);
   for(int s=1;s<samples;s++)if(!Ground(Vector3.Lerp(from,to,s/(float)samples),out _,radius,height))return false;
   return true;
  }
  static void Link(int a,int b,float radius,float height)
  {if(a>=0&&b>=0&&a!=b&&Clear(a,b,radius,height)){links[a].Add(b);links[b].Add(a);}}
  static ResidentNetwork Generate(JArray lanes,float radius,float height,string tag)
  {
   points.Clear();links.Clear();keys.Clear();rejected.Clear();Physics.SyncTransforms();
   foreach(var lane in lanes)
   {
    string zone=(string)lane["zone"];var raw=lane["points"].Select(j=>new Vector3((float)j[0],(float)j[1],(float)j[2])).ToArray();
    for(int k=1;k<raw.Length;k++)
    {
     Vector3 from=raw[k-1],to=raw[k];int samples=Mathf.CeilToInt(Vector3.Distance(from,to)/1.8f);int previous=-1;
     for(int s=0;s<=samples;s++)
     {
      var p=Vector3.Lerp(from,to,s/(float)samples);int node=Add(p,zone,s==0||s==samples,radius,height);
      if(node<0){rejected.Add(new{zone,position=p});previous=-1;continue;}
      Link(previous,node,radius,height);previous=node;
     }
    }
   }
   // Join intersecting authored lanes and provide passing alternatives only where
   // the actual saved colliders and floor admit a full capsule.
   int centerCount=points.Count;
   for(int i=0;i<centerCount;i++)
   {
    if(links[i].Count==0)continue;int next=links[i].First();var direction=(points[next].position-points[i].position).normalized;
    var side=Vector3.Cross(Vector3.up,direction);
    foreach(float offset in new[]{-.65f,.65f})
    {int lane=Add(points[i].position+side*offset,points[i].zone,points[i].destination,radius,height);Link(i,lane,radius,height);}
   }
   for(int i=0;i<points.Count;i++)for(int j=i+1;j<points.Count;j++)
    if(Vector3.Distance(points[i].position,points[j].position)<2.15f)Link(i,j,radius,height);
   var mapping=new Dictionary<int,int>();for(int i=0;i<points.Count;i++)if(links[i].Count>0)mapping[i]=mapping.Count;
   var result=mapping.Keys.Select(i=>new ResidentNetwork.Point{zone=points[i].zone,label=points[i].label,position=points[i].position,
    destination=points[i].destination,facing=points[i].facing,links=links[i].Where(mapping.ContainsKey).Select(j=>mapping[j]).ToArray()}).ToArray();
   var network=new ResidentNetwork{points=result};Directory.CreateDirectory(Evidence);Directory.CreateDirectory(ResourcesPath);
   File.WriteAllText(ResourcesPath+tag+".json",JsonConvert.SerializeObject(network,Formatting.Indented,new JsonSerializerSettings{ReferenceLoopHandling=ReferenceLoopHandling.Ignore}));
   File.WriteAllText(Evidence+tag+"-verification.json",JsonConvert.SerializeObject(new{nodes=result.Length,edges=result.Sum(p=>p.links.Length)/2,radius,height,
    zones=result.GroupBy(p=>p.zone).Select(g=>new{zone=g.Key,nodes=g.Count(),destinations=g.Count(p=>p.destination)}),rejected},Formatting.Indented));
   if(result.Length<6)throw new Exception("Insufficient verified routine nodes: "+tag);return network;
  }
  static void Export()
  {
   var lanes=JArray.Parse(File.ReadAllText("../../art/ward_population_20261129/lanes.json"));var trial=Generate(lanes,.28f,1.8f,"PopulationTrialNetwork");
   foreach(string zone in lanes.Select(j=>(string)j["zone"]).Distinct())
    if(trial.points.Count(p=>p.zone==zone&&p.destination)<4)throw new Exception("Too few supported destinations in "+zone);
   var children=JArray.Parse(File.ReadAllText("../../art/ward_population_20261129/children-lanes.json"));
   Generate(children,.19f,1.4f,"ChildrenRoutineNetwork");AssetDatabase.Refresh();
  }
  static void Install()
  {
   var recovery=new List<object>();int i=0;
   foreach(var actor in Object.FindObjectsByType<ActorAnimation>(FindObjectsSortMode.None).Where(a=>a.name=="CourtyardBoy"||a.name=="CourtyardGirl"))
   {
    var walker=actor.GetComponentInParent<AmbientWalker>();if(!walker)throw new Exception("Child route missing");var root=walker.gameObject;
    var oldPosition=root.transform.position;var oldRotation=root.transform.rotation;
    recovery.Add(new{name=actor.name,walkerEnabled=walker.enabled,position=new[]{oldPosition.x,oldPosition.y,oldPosition.z},rotation=new[]{oldRotation.x,oldRotation.y,oldRotation.z,oldRotation.w}});
    walker.enabled=false;var routine=root.GetComponent<ResidentRoutine>()??root.AddComponent<ResidentRoutine>();routine.actor=actor;
    routine.networkAsset=AssetDatabase.LoadAssetAtPath<TextAsset>(ResourcesPath+"ChildrenRoutineNetwork.json");routine.homeZone="Courtyard children";
    routine.identity=101+i;routine.child=true;routine.radius=.18f;routine.height=1.4f;routine.speed=actor.walkStrideSpeed;routine.pauseSeconds=new Vector2(10,35);
    var graph=JsonConvert.DeserializeObject<ResidentNetwork>(routine.networkAsset.text);
    var start=i==0?new Vector3(-13,0,-65):new Vector3(-10.8f,0,-66.6f);root.transform.position=graph.points[graph.Nearest(start)].position;
    EditorUtility.SetDirty(walker);EditorUtility.SetDirty(root);i++;
   }
   if(i!=2)throw new Exception("Expected two children, found "+i);
   int workerIndex=0;
   foreach(var worker in Object.FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None))
   {
    var routine=worker.GetComponent<ResidentRoutine>()??worker.gameObject.AddComponent<ResidentRoutine>();
    routine.enabled=false;routine.actor=worker.actor;routine.homeZone="Karaveen";routine.identity=201+workerIndex++;routine.radius=.26f;
    routine.speed=worker.actor.walkStrideSpeed;routine.networkAsset=AssetDatabase.LoadAssetAtPath<TextAsset>(ResourcesPath+"PopulationTrialNetwork.json");
    routine.stayInHomeZone=true;routine.pauseSeconds=new Vector2(18,55);worker.offDutyRoutine=routine;EditorUtility.SetDirty(worker);
   }
   var cameras=GameObject.Find("Ward routine review cameras (20261129)")??new GameObject("Ward routine review cameras (20261129)");
   foreach(var spec in new[]{("cam_routine_children",new Vector3(-8.5f,1.7f,-61),new Vector3(-12,1.1f,-67)),
                              ("cam_routine_yard",new Vector3(78,1.7f,14),new Vector3(88,1.2f,20))})
   {
    var t=cameras.transform.Find(spec.Item1);if(!t){t=new GameObject(spec.Item1).transform;t.SetParent(cameras.transform);}
    t.position=spec.Item2;t.rotation=Quaternion.LookRotation(spec.Item3-spec.Item2);
    var c=t.GetComponent<Camera>();if(!c)c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=60;c.nearClipPlane=.05f;c.farClipPlane=650;
   }
   if(!File.Exists(Evidence+"children-recovery.json"))File.WriteAllText(Evidence+"children-recovery.json",JsonConvert.SerializeObject(recovery,Formatting.Indented,new JsonSerializerSettings{ReferenceLoopHandling=ReferenceLoopHandling.Ignore}));
   EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();AssetDatabase.SaveAssets();
  }
  static void Verify()
  {
   var failures=new List<string>();Physics.SyncTransforms();int nodes=0;
   foreach(var spec in new[]{("PopulationTrialNetwork",.28f,1.8f),("ChildrenRoutineNetwork",.19f,1.4f)})
   {
    var network=JsonConvert.DeserializeObject<ResidentNetwork>(File.ReadAllText(ResourcesPath+spec.Item1+".json"));
    for(int i=0;i<network.points.Length;i++)
    {
     var p=network.points[i];nodes++;
     if(!Ground(p.position,out var floor,spec.Item2,spec.Item3)||Mathf.Abs(floor.y-p.position.y)>.03f)failures.Add(spec.Item1+" unsupported node "+i);
     foreach(int next in p.links)if(next<0||next>=network.points.Length||!network.points[next].links.Contains(i))failures.Add(spec.Item1+" invalid edge "+i+" to "+next);
    }
   }
   var children=Object.FindObjectsByType<ResidentRoutine>(FindObjectsSortMode.None).Where(r=>r.child).ToArray();
   if(children.Length!=2||children.Any(c=>!c.enabled||!c.networkAsset||!c.actor||!c.GetComponent<AmbientWalker>()||c.GetComponent<AmbientWalker>().enabled))failures.Add("Child routine bindings");
   var workers=Object.FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None);
   if(workers.Length!=2||workers.Any(w=>w.repeatLegacyShuttle||!w.GetComponent<ResidentRoutine>()||!w.GetComponent<ResidentRoutine>().networkAsset||w.GetComponent<ResidentRoutine>().enabled))failures.Add("Finite delivery / between-job bindings");
   File.WriteAllText(Evidence+"reopened-verification.json",JsonConvert.SerializeObject(new{nodes,children=children.Length,workers=workers.Length,failures},Formatting.Indented));
   if(failures.Count>0)throw new Exception(string.Join("; ",failures.Take(10)));
  }
  public static void BuildScripts()
  {
   var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{"Assets/AthenHill/Scenes/AthenHill.unity"},locationPathName="Builds/LinuxDevelopment/AthenHill.x86_64",target=BuildTarget.StandaloneLinux64,options=BuildOptions.Development|BuildOptions.BuildScriptsOnly});
   if(report.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)throw new Exception("Scripts-only trial build failed: "+report.summary.result);
  }
  static void CompileScripts()
  {
   const string output="/home/teknetik/.local/state/ward-programme/population-20261129/compiled-r2";Directory.CreateDirectory(output);
   var settings=new UnityEditor.Build.Player.ScriptCompilationSettings{group=BuildTargetGroup.Standalone,target=BuildTarget.StandaloneLinux64,options=UnityEditor.Build.Player.ScriptCompilationOptions.DevelopmentBuild};
   var result=UnityEditor.Build.Player.PlayerBuildInterface.CompilePlayerScripts(settings,output);
   if(result.assemblies==null||result.assemblies.Count==0||!File.Exists(output+"/AthenHill.Runtime.dll"))throw new Exception("Player script compilation produced no runtime assembly");
   File.WriteAllText(Evidence+"player-script-compilation-r2.json",JsonConvert.SerializeObject(new{output,assemblies=result.assemblies,kind="Player scripts only; no asset build or cache-layout certification"},Formatting.Indented));
  }
  public static void RunBatch()
  {
   try
   {
    EditorSceneManager.OpenScene("Assets/AthenHill/Scenes/AthenHill.unity");
    var args=Environment.GetCommandLineArgs();int index=Array.IndexOf(args,"--steps");string steps=index<0?"export":args[index+1];
    foreach(string step in steps.Split(','))switch(step){case "export":Export();break;case "install":Install();break;case "verify":EditorSceneManager.OpenScene("Assets/AthenHill/Scenes/AthenHill.unity");Verify();break;case "compile":CompileScripts();break;case "build":LinuxBuild.Development();break;default:throw new Exception(step);}
    Debug.Log("[Ward population] completed "+steps);EditorApplication.Exit(0);
   }
   catch(Exception e){Debug.LogException(e);EditorApplication.Exit(1);}
  }
 }
}
