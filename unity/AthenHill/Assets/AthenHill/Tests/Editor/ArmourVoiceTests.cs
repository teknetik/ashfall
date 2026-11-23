using System.Linq;
using NUnit.Framework;
using UnityEditor;

namespace AthenHill.Tests
{
 /// Torr speaks at his own benches and Ossa voices the vest order (armour phase 3 voice, phase3/voice/apply.py).
 public class ArmourVoiceTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  static AssemblyAudioTable T(string name)=>AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(Dir+name+".asset");
  static readonly string[] Faults={"burnt","burr","cold","loose","miss","off_centre","over_roll","overtight","proud","pucker","slack","steel_shows","walk","wander"};

  [Test] public void TorrsBenchesHaveTorrsTablesWithTheBenchSounds()
  {
   var steady=T("AssemblyAudioTable");
   foreach(var (prefab,table) in new[]{("VestBenchStandIns","ArmourBenchAudioTable"),("VestServiceBenchStandIns","ArmourServiceAudioTable")})
   {
    var bench=AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(Dir+prefab+".prefab").GetComponentInChildren<AssemblyBench>(true);
    Assert.That(bench.audioTable,Is.SameAs(T(table)),prefab);
    Assert.That(T(table).events.Select(e=>e.id),Is.EqualTo(steady.events.Select(e=>e.id)),table+" keeps the bench sounds");
    Assert.That(T(table).lines.All(l=>l.speaker=="npc_torr"&&l.clip),table+": every line is Torr's and voiced");
   }
  }
  [Test] public void TheVestJobStagesAndEveryFaultKindHaveALine()
  {
   var t=T("ArmourBenchAudioTable");
   string[] stages={"bench_sort","bench_cut","bench_heat","bench_drill","bench_back","bench_rivet","bench_stitch"};
   for(int i=0;i<stages.Length;i++)Assert.That(t.FindLine("stage.start:"+(i+1))?.id,Is.EqualTo(stages[i]));
   foreach(var k in Faults)Assert.That(t.FindLine("fault.first:"+k)?.id,Is.EqualTo("bench_fault"),k);
   Assert.That(t.FindLine("step.done:v8.shake:Fine")?.id,Is.EqualTo("bench_fine"));
   Assert.That(t.FindLine("step.done:v8.shake:Rough")?.id,Is.EqualTo("bench_rough"));
  }
  [Test] public void TheRepairBenchDoesNotSayTheVestStageLines()
  {
   var t=T("ArmourServiceAudioTable");
   Assert.That(t.FindLine("stage.start:1"),Is.Null);
   Assert.That(t.FindLine("fault.first:proud")?.id,Is.EqualTo("bench_fault"));
  }
  [Test] public void TheVestOrderIsVoiced()
  {
   var o=AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset").orders.First(x=>x.id=="order_nothing_off_the_shelf");
   Assert.That(o.startVoice&&o.testFireVoice&&o.completeVoice&&o.proofCrackVoice,Is.True);
  }
 }
}
