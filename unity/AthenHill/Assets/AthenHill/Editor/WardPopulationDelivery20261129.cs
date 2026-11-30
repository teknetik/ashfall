using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
namespace AthenHill.Editor
{
 /// One bounded authoring operation. All added residents remain ordinary editable scene objects.
 public static class WardPopulationDelivery20261129
 {
  const string Scene="Assets/AthenHill/Scenes/AthenHill.unity";
  const string Network="Assets/AthenHill/Resources/PopulationTrialNetwork.json";
  const string Evidence="../evidence/integration/20261129/";
  static int Target()
  {
   var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--population");
   int n=i>=0?int.Parse(args[i+1]):50;
   if(n<21||n>100)throw new Exception("Population must be21..100");return n;
  }
  static void Install(int total)
  {
   if(GameObject.Find(WardPopulationRoster.RootName))throw new Exception("Authored population already exists; refusing to overwrite edited residents");
   var original=PopulationTrial.WardPeople();
   var templates=original.Where(a=>a.walk&&a.idle&&a.walk!=a.idle&&!a.GetComponentInParent<ResidentRoutine>()&&!a.GetComponentInParent<CargoWorkerLoop>())
    .OrderBy(a=>a.name,StringComparer.Ordinal).ToArray();
   if(original.Length>total||templates.Length<2)throw new Exception("Unexpected original population/template count: "+original.Length+"/"+templates.Length);
   var asset=AssetDatabase.LoadAssetAtPath<TextAsset>(Network);if(!asset)throw new Exception("Verified route asset missing");
   var network=JsonConvert.DeserializeObject<ResidentNetwork>(asset.text);
   var priority=new[]{"Works","Growers","Freight","Seed court","Repair court","Cistern court","South court","Karaveen","Core"};
   var zones=network.points.Where(p=>p.destination).Select(p=>p.zone).Distinct().OrderBy(z=>Array.IndexOf(priority,z)).ToArray();
   var viable=new HashSet<int>(Enumerable.Range(0,network.points.Length).Where(k=>network.points[k].destination).GroupBy(k=>network.Component(k)).Where(g=>g.Count()>=4).Select(g=>g.Key));
   var root=new GameObject(WardPopulationRoster.RootName);root.SetActive(false);
   var roster=root.AddComponent<WardPopulationRoster>();roster.targetPopulation=total;
   var residents=new List<ResidentRoutine>();var reserved=new HashSet<int>();
   try
   {
    for(int i=0;i<total-original.Length;i++)
    {
     string zone=zones[i%zones.Length];
     var choices=Enumerable.Range(0,network.points.Length).Where(k=>network.points[k].zone==zone&&network.points[k].links.Length>0&&viable.Contains(network.Component(k))&&!reserved.Contains(k)).ToArray();
     if(choices.Length==0)throw new Exception("No free supported spawn in "+zone);
     int node=choices[(i*17+11)%choices.Length];reserved.Add(node);
     var source=templates[i%templates.Length];var sourceRoot=PopulationTrial.PersonRoot(source);
     var copy=Object.Instantiate(sourceRoot.gameObject,root.transform);var actor=PopulationTrial.VisualActor(copy,source.name);
     foreach(var t in copy.GetComponentsInChildren<Transform>(true))GameObjectUtility.SetStaticEditorFlags(t.gameObject,(StaticEditorFlags)0);
     copy.name="Ward resident "+i.ToString("D3")+" · "+zone;
     copy.transform.SetPositionAndRotation(network.points[node].position,Quaternion.Euler(0,(i*137)%360,0));
     foreach(var b in copy.GetComponentsInChildren<MonoBehaviour>(true))
      if(b is NpcAgent||b is NpcBarker||b is AmbientWalker||b is ResidentRoutine){b.enabled=false;Object.DestroyImmediate(b);}
     foreach(var c in copy.GetComponentsInChildren<Collider>(true))Object.DestroyImmediate(c);
     foreach(var a in copy.GetComponentsInChildren<AudioSource>(true)){a.Stop();a.enabled=false;}
     var capsule=copy.AddComponent<CapsuleCollider>();capsule.radius=.27f;capsule.height=1.75f;capsule.center=Vector3.up*.875f;capsule.isTrigger=true;
     var routine=copy.AddComponent<ResidentRoutine>();routine.actor=actor;routine.networkAsset=asset;routine.homeZone=zone;routine.identity=1000+i;
     routine.speed=actor.walkStrideSpeed;routine.pauseSeconds=new Vector2(10+(i%5)*2,30+(i%7)*3);residents.Add(routine);
    }
    roster.residents=residents.ToArray();root.SetActive(true);
    var camera=Object.FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None).SingleOrDefault(c=>c.name=="cam_routine_children");
    if(camera){camera.transform.position=new Vector3(-8.5f,1.7f,-61);camera.transform.rotation=Quaternion.LookRotation(new Vector3(-12,1.1f,-67)-camera.transform.position);EditorUtility.SetDirty(camera.transform);}

    EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();AssetDatabase.SaveAssets();
   }
   catch{Object.DestroyImmediate(root);throw;}
  }
  static void Verify(int expected)
  {
   var roster=Object.FindAnyObjectByType<WardPopulationRoster>();if(!roster)throw new Exception("Saved roster missing");
   var people=PopulationTrial.WardPeople();var failures=new List<string>();
   if(people.Length!=expected||roster.targetPopulation!=expected)failures.Add("Population count "+people.Length+" expected "+expected);
   if(roster.residents.Any(r=>!r||!r.enabled||!r.actor||!r.actor.walk||!r.actor.idle||!r.networkAsset||r.GetComponent<NpcAgent>()||r.GetComponent<AmbientWalker>()))failures.Add("Saved routine bindings/legacy controller");
   if(roster.residents.Select(r=>r.identity).Distinct().Count()!=roster.residents.Length)failures.Add("Duplicate resident identities");
   foreach(var r in roster.residents)
   {
    foreach(var skin in r.GetComponentsInChildren<SkinnedMeshRenderer>(true))
     if(!skin.sharedMesh||skin.sharedMaterials.Any(m=>!m)||skin.bones.Any(b=>!b))failures.Add("Mesh/material/bone missing: "+r.name);
   }
   Directory.CreateDirectory(Evidence);
   File.WriteAllText(Evidence+"authored-population.json",JsonConvert.SerializeObject(new{expected,actual=people.Length,authored=roster.residents.Length,
    zones=roster.residents.GroupBy(r=>r.homeZone).Select(g=>new{zone=g.Key,count=g.Count()}),failures},Formatting.Indented));
   if(failures.Count>0)throw new Exception(string.Join("; ",failures));
  }
  public static void RunBatch()
  {
   EditorSceneManager.OpenScene(Scene);int target=Target();var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");string steps=i>=0?args[i+1]:"install,verify";
   foreach(string step in steps.Split(','))
    switch(step){case "install":Install(target);break;case "verify":EditorSceneManager.OpenScene(Scene);Verify(target);break;default:throw new Exception(step);}
  }
 }
}
