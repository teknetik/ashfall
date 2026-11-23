using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Armour phase 3 (art/armour_crafting_20261122/phase3/art/fix/sh_real.py): Torr's benches use the real Steady Hands
 /// fixtures and tools, as Brann's does; the fixtures the vest jobs never use go home "gone" (the stand-in schematic rows
 /// with them) and so does Brann's soldering third hand, which stood under the vest on the mat; nothing on Torr's benches is a
 /// stand-in.
 public class ArmourBenchSteadyHandsTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  const string Surface="Athen Hill/Bench Surface";
  static readonly string[] Kept={"fixtures.bin","fixtures.workmat","fixtures.partsmat","fixtures.worksurface","fixtures.vise_base"};
  static bool Keep(string id)=>Kept.Contains(id)||id=="fixtures.vise"||id.StartsWith("fixtures.vise_")||id.StartsWith("tools.")&&id!="tools.thirdhand";   // the third hand stood under the vest on the mat (06:02)
  static HashSet<string> RealIds(string family)
  {
   string path="Assets/AthenHill/Art/Bench/"+char.ToUpperInvariant(family[0])+family.Substring(1)+"/"+family+".parts.json";
   Assert.That(File.Exists(path),Is.True,path);
   return new HashSet<string>(((JArray)JObject.Parse(File.ReadAllText(path))["parts"]).Select(e=>(string)e["id"]));
  }

  [Test] public void TorrsBenchesKeepTheRealFixturesTheJobsUseAndSendTheRestHome()
  {
   var real=new HashSet<string>(RealIds("fixtures").Concat(RealIds("tools")));
   foreach(var name in new[]{"VestBenchStandIns","VestServiceBenchStandIns"})
   {
    var root=AssetDatabase.LoadAssetAtPath<GameObject>(Dir+name+".prefab");Assert.That(root,Is.Not.Null,name);
    var parts=root.GetComponentsInChildren<AssemblyPart>(true).Where(p=>p.id.StartsWith("fixtures.")||p.id.StartsWith("tools.")).ToArray();
    Assert.That(parts.Select(p=>p.id),Is.SupersetOf(real),name+": every real Steady Hands part is built");
    Assert.That(parts.Select(p=>p.id),Does.Contain("fixtures.vise").And.Contain("fixtures.bin").And.Contain("fixtures.workmat").And.Contain("fixtures.partsmat"),name);
    foreach(var p in parts)
    {
     if(!Keep(p.id)){Assert.That(p.homePlace,Is.EqualTo("gone"),$"{name}: {p.id} is not used by the vest jobs and should go home \"gone\"");continue;}
     Assert.That(real.Contains(p.id),Is.True,$"{name}: {p.id} stays on the bench but is a stand-in");
     Assert.That(p.homePlace,Is.Not.EqualTo("gone"),$"{name}: {p.id} is used by the vest jobs");
     foreach(var r in p.renderers)foreach(var m in r.sharedMaterials)
      Assert.That(m&&m.shader.name==Surface,Is.True,$"{name}: {p.id} renderer {r.name} is on {(m?m.shader.name:"no material")}, not the real model's surface");
    }
   }
  }
 }
}
