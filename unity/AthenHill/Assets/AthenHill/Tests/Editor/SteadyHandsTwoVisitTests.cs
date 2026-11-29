using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Opening pacing phase 2 (23 Nov 2026): the Steady Hands bench job in two visits. The job opens with the broken pistol
 /// alone; the servo, the alloy and the nanites are needed from stage s2 ("Open the servo", CraftIngredient.stage). At s2
 /// the bench reserves them from the pack (then the locker) or, when they are not there, says what it is waiting for and
 /// the player steps back with the job kept open, also across a save.
 public class SteadyHandsTwoVisitTests
 {
  const string Station="station_field_fabricator";
  const string Grip="recipe_grip_stabilised_pistol";
  const string Pistol="weapon_scrap_pistol";
  const string Broken="scavenger_pistol_broken";
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static void Give(ShopModel pack,params (string id,int n)[] items)=>Assert.That(pack.TryApply(items.Select(x=>new KeyValuePair<string,int>(x.id,x.n)),0,out var r),Is.True,r);
  static void GiveLateParts(ShopModel pack)=>Give(pack,("droid_servo_damaged",1),("scrap_alloy",2),("nanite_residue",2));
  static AssemblyResult Result(CraftQuality q)=>new AssemblyResult{recipeId=Grip,quality=q,score=.7f,faults=0,seconds=600};
  static Dictionary<string,int> Inputs(AssemblyTicket t)=>t.inputs.ToDictionary(s=>s.itemId,s=>s.quantity);
  static CraftingModel Model(ShopModel pack){var m=new CraftingModel(Data(),City().items,pack,()=>true);m.Unlock(Grip);return m;}

  [Test] public void TheGripsLaterInputsAreNeededFromTheServoStage()
  {
   var recipe=Data().recipes.Single(r=>r.id==Grip);
   Assert.That(recipe.inputs.Where(i=>string.IsNullOrEmpty(i.stage)).Select(i=>i.id),Is.EqualTo(new[]{Broken}),"only the broken pistol from the start");
   Assert.That(recipe.inputs.Where(i=>!string.IsNullOrEmpty(i.stage)).Select(i=>i.stage).Distinct(),Is.EqualTo(new[]{"s2"}));
   var job=AssetDatabase.LoadAssetAtPath<AssemblyRecipe>("Assets/AthenHill/Data/Assembly/assembly_grip_stabilised_pistol.asset").data;
   Assert.That(job.Validate(),Is.Empty);
   Assert.That(job.stages.Select(s=>s.id),Does.Contain("s2"));
   Assert.That(job.waits.Select(w=>w.stage),Is.EqualTo(new[]{"s2"}));
   Assert.That(job.waits[0].parts,Does.Contain("servo.").And.Contain("materials.sheet_a").And.Contain("materials.sheet_b").And.Contain("materials.vial"));
   // nothing before s2 handles a part that waits; the tray is laid out at the start of s2
   foreach(var stage in job.stages.Take(2))foreach(var step in stage.steps)foreach(var a in step.actions)
    Assert.That(a.part.StartsWith("servo.")||a.part=="materials.sheet_a"||a.part=="materials.sheet_b"||a.part=="materials.vial",Is.False,step.id+":"+a.key+" handles "+a.part);
   Assert.That(job.stages[2].steps[0].id,Is.EqualTo("s0.salvage"));Assert.That(job.stages[2].steps.Single(s=>s.id=="s2.swap").requires,Does.Contain("s0.salvage"));
   // timer crafting and the order stages still need every input
   var pack=new ShopModel(City().items);var model=Model(pack);Give(pack,(Broken,1));
   Assert.That(model.CanCraft(Grip,Station,out var why),Is.False);Assert.That(why,Is.EqualTo("missing_ingredients"));
  }

  [Test] public void TheJobOpensWithTheBrokenPistolAndWaitsForTheRest()
  {
   var pack=new ShopModel(City().items);var model=Model(pack);
   Assert.That(model.CanBeginAssembly(Grip,Station,out var why),Is.False,"nothing at all");Assert.That(why,Is.EqualTo("missing_ingredients"));
   Assert.That(CraftingText.Reason(why,model,model.Recipe(Grip)),Does.Contain("Broken").And.Not.Contain("servo"),"only what the start needs is asked for");
   Give(pack,(Broken,1),("scrap_alloy",2));
   Assert.That(model.CanBeginAssembly(Grip,Station,out why),why);
   var ticket=model.BeginAssembly(Grip,Station,out why);Assert.That(ticket,Is.Not.Null,why);
   Assert.That(Inputs(ticket),Is.EquivalentTo(new Dictionary<string,int>{{Broken,1}}),"the alloy alone does not come: a stage's inputs come together");
   Assert.That(ticket.waiting,Is.EqualTo(new[]{"s2"}));
   Assert.That(model.AssemblyWaitingFor.Select(i=>i.id),Is.EqualTo(new[]{"component:servo","scrap_alloy","nanite:tier1"}));
   Assert.That(pack.Quantity(Broken),Is.Zero);Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(2));
   Assert.That(model.OnBench(Pistol));
   // the part cannot be handed over while inputs wait
   Assert.That(model.CompleteAssembly(Result(CraftQuality.Standard),out why),Is.False);Assert.That(why,Is.EqualTo("waiting_inputs"));
   Assert.That(CraftingText.Reason(why,model,model.Recipe(Grip)),Does.Contain("waiting for"));
   // a top-up that cannot be met moves nothing
   Assert.That(model.TopUpAssembly(out why),Is.False);Assert.That(why,Is.EqualTo("missing_ingredients"));
   Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(2));Assert.That(model.AssemblyWaitingFor.Count,Is.EqualTo(3));
   var text=CraftingText.WaitingText(model,model.AssemblyWaitingFor);
   Assert.That(text,Does.Contain("0/1").And.Contain("2/2").And.Contain("0/2"));
   Assert.That(model.TopUpAssembly(out why,s=>s=="s9"),"a stage not reached yet is not due");
   // the rest is brought
   Give(pack,("droid_servo_damaged",1),("nanite_residue",3));
   Assert.That(model.TopUpAssembly(out why),why);
   Assert.That(model.AssemblyWaitingFor,Is.Empty);Assert.That(ticket.waiting,Is.Empty);
   Assert.That(Inputs(ticket),Is.EquivalentTo(new Dictionary<string,int>{{Broken,1},{"droid_servo_damaged",1},{"scrap_alloy",2},{"nanite_residue",2}}));
   Assert.That(pack.Quantity("droid_servo_damaged"),Is.Zero);Assert.That(pack.Quantity("nanite_residue"),Is.EqualTo(1));Assert.That(pack.Quantity("scrap_alloy"),Is.Zero);
   Assert.That(pack.Quantity("field_toolkit"),Is.EqualTo(1),"the toolkit is never reserved");
   Assert.That(model.TopUpAssembly(out why),"nothing left to wait for");
   Assert.That(model.CompleteAssembly(Result(CraftQuality.Fine),out why),why);
   Assert.That(model.Loadout.Fitted("grip"),Is.EqualTo("grip_stabilised_pistol"));
   Assert.That(pack.Quantity(Broken)+pack.Quantity("droid_servo_damaged")+pack.Quantity("scrap_alloy"),Is.Zero,"what was reserved is used");
   Assert.That(pack.Quantity("nanite_residue"),Is.EqualTo(1),"the spare nanites stay in the pack");
  }

  [Test] public void BeginTakesEverythingAtOnceWhenItIsAllThere()
  {
   var pack=new ShopModel(City().items);var model=Model(pack);
   Give(pack,(Broken,1));GiveLateParts(pack);
   var ticket=model.BeginAssembly(Grip,Station,out var why);Assert.That(ticket,Is.Not.Null,why);
   Assert.That(ticket.waiting,Is.Empty);Assert.That(model.AssemblyWaitingFor,Is.Empty);
   Assert.That(ticket.inputs.Sum(s=>s.quantity),Is.EqualTo(6));
  }

  [Test] public void TopUpTakesTheLockerAfterThePack()
  {
   var pack=new ShopModel(City().items);var model=Model(pack);var stash=new StashModel();model.Reserve=stash;bool open=false;model.ReserveOpen=()=>open;
   Give(pack,(Broken,1));Assert.That(model.BeginAssembly(Grip,Station,out var why),Is.Not.Null,why);
   Give(pack,("droid_servo_damaged",1),("scrap_alloy",1),("nanite_residue",2),("scrap_alloy",1));
   Assert.That(stash.Store(pack,"scrap_alloy",1,out why),why);
   Assert.That(model.TopUpAssembly(out why),Is.False,"the locker counts only while it is in reach");Assert.That(pack.Quantity("droid_servo_damaged"),Is.EqualTo(1));
   open=true;
   Assert.That(model.TopUpAssembly(out why),why);
   Assert.That(pack.Quantity("scrap_alloy"),Is.Zero);Assert.That(stash.Quantity("scrap_alloy"),Is.Zero);
   Assert.That(Inputs(model.OpenTicket)["scrap_alloy"],Is.EqualTo(2));
  }

  [Test] public void AbandonReturnsWhatWasReservedOnly()
  {
   var pack=new ShopModel(City().items);var model=Model(pack);
   Give(pack,(Broken,1));Assert.That(model.BeginAssembly(Grip,Station,out var why),Is.Not.Null,why);
   // spent entries for inputs never reserved count for nothing
   Assert.That(model.AbandonAssembly(new[]{"scrap_alloy","nanite_residue"},out why),why);
   Assert.That(model.OpenTicket,Is.Null);Assert.That(model.OnBench(Pistol),Is.False);Assert.That(model.AssemblyWaitingFor,Is.Empty);
   Assert.That(pack.Quantity(Broken),Is.EqualTo(1));Assert.That(pack.Quantity("scrap_alloy"),Is.Zero);Assert.That(pack.Quantity("nanite_residue"),Is.Zero);
   // topped up, then abandoned: everything reserved comes back
   Assert.That(model.BeginAssembly(Grip,Station,out why),Is.Not.Null,why);GiveLateParts(pack);Assert.That(model.TopUpAssembly(out why),why);
   Assert.That(model.AbandonAssembly(null,out why),why);
   Assert.That(pack.Quantity(Broken),Is.EqualTo(1));Assert.That(pack.Quantity("droid_servo_damaged"),Is.EqualTo(1));Assert.That(pack.Quantity("scrap_alloy"),Is.EqualTo(2));Assert.That(pack.Quantity("nanite_residue"),Is.EqualTo(2));
  }

  [Test] public void AWaitingJobSurvivesTheSave()
  {
   var pack=new ShopModel(City().items);var model=Model(pack);
   Give(pack,(Broken,1));Assert.That(model.BeginAssembly(Grip,Station,out var why),Is.Not.Null,why);
   model.AssemblyBlob="{\"v\":2}";model.AssemblyStageId="s2";model.AssemblyStageLabel="Open the servo";
   var json=JsonUtility.ToJson(model.Capture());Assert.That(json,Does.Contain("\"waiting\":[\"s2\"]"));
   var data=new WardSaveData{version=WardSaveData.CurrentVersion,crafting=model.Capture(),benchJob=model.AssemblyBlob};
   Assert.That(WardSaveFile.TryParse(WardSaveFile.Serialize(data),out var parsed,out var error),error);
   var copyPack=new ShopModel(City().items);var copy=Model(copyPack);copy.Restore(parsed.crafting);
   Assert.That(copy.OpenTicket,Is.Not.Null);Assert.That(copy.OpenTicket.waiting,Is.EqualTo(new[]{"s2"}));
   Assert.That(copy.AssemblyWaitingFor.Count,Is.EqualTo(3));Assert.That(Inputs(copy.OpenTicket),Is.EquivalentTo(new Dictionary<string,int>{{Broken,1}}));
   Assert.That(copy.AssemblyStageLabel,Is.EqualTo("Open the servo"));
   GiveLateParts(copyPack);Assert.That(copy.TopUpAssembly(out why),why);Assert.That(copy.CompleteAssembly(Result(CraftQuality.Standard),out why),why);
   // a ticket saved before 23 Nov (every input reserved, no waiting field) waits for nothing
   var older=Model(new ShopModel(City().items));
   older.Restore(JsonUtility.FromJson<CraftingState>("{\"known\":[\"recipe_grip_stabilised_pistol\"],\"bench\":{\"recipeId\":\"recipe_grip_stabilised_pistol\",\"stationId\":\"station_field_fabricator\",\"weaponId\":\"weapon_scrap_pistol\",\"inputs\":[{\"itemId\":\"droid_servo_damaged\",\"quantity\":1}]}}"));
   Assert.That(older.OpenTicket,Is.Not.Null);Assert.That(older.AssemblyWaitingFor,Is.Empty);
   // a waiting stage the recipe no longer has is dropped
   var odd=Model(new ShopModel(City().items));
   odd.Restore(new CraftingState{known=new[]{Grip},bench=new BenchTicketState{recipeId=Grip,stationId=Station,weaponId=Pistol,inputs=new ItemStack[0],waiting=new[]{"s2","s9"}}});
   Assert.That(odd.OpenTicket.waiting,Is.EqualTo(new[]{"s2"}));
  }

  // ---- the bench: visit 1 strips the pistol and stops at s2; visit 2 brings the parts and carries on --------------------
  sealed class Bench:System.IDisposable
  {
   public GameObject rig,go;public CraftingSession crafting;public ShopModel pack;public CraftingModel model;public AssemblySession session;public AssemblyBench bench;
   public Bench()
   {
    rig=new GameObject("two visit rig");rig.SetActive(false);
    crafting=rig.AddComponent<CraftingSession>();crafting.data=Data();
    pack=new ShopModel(City().items);model=Model(pack);
    crafting.GetType().GetProperty("Model",Any).SetValue(crafting,model);
    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Data/Assembly/SteadyHandsBench.prefab");
    Assert.That(prefab,Is.Not.Null);
    go=Object.Instantiate(prefab);session=go.GetComponent<AssemblySession>();bench=go.GetComponent<AssemblyBench>();
    session.session=null;session.craftOverride=crafting;
    AssemblyCraftLink.ForgetDetached();
   }
   public bool Shown(string part)=>bench.Part(part).gameObject.activeSelf;
   public void Dispose(){if(session)session.Close(false);Object.DestroyImmediate(go);Object.DestroyImmediate(rig);AssemblyCraftLink.ForgetDetached();}
  }

  [TearDown] public void ResetFirstBuild()=>AssemblySession.FirstBuildOverride=null;

  [Test] public void TheBenchPausesAtTheServoAndCarriesOnWhenThePartsCome()
  {
   AssemblySession.FirstBuildOverride=false;   // the full job: Brann's first-build help is SteadyHandsFirstBuildTests'
   using var b=new Bench();
   Give(b.pack,(Broken,1));
   // visit 1: the job opens with the pistol; the servo, the sheets and the vial are not on the bench
   Assert.That(b.session.Open(false),Is.True,b.session.LastNotice);
   Assert.That(b.session.Detached,Is.False,"the crafting system reserved the job");
   Assert.That(b.model.OpenTicket.waiting,Is.EqualTo(new[]{"s2"}));
   foreach(var id in new[]{"servo.case_body","materials.sheet_a","materials.sheet_b","materials.vial"})Assert.That(b.Shown(id),Is.False,id+" is waited for");
   if(b.bench.Part("servo.case_lid"))Assert.That(b.Shown("servo.case_lid"),Is.False);
   Assert.That(b.Shown("pistol.frame"),Is.True);
   Assert.That(b.session.Next.Value.step.id,Does.StartWith("s0."));
   // s0 at once, then s1 by its actions: the last one reaches s2 and the bench stops there
   b.session.DevGrant(new[]{"s0"},.9f);Assert.That(b.session.Job.StageIndex,Is.EqualTo(1));
   for(int i=0;i<200&&b.session.State==AssemblySession.Phase.Working;i++)
   {
    var next=b.session.Next;Assert.That(next.HasValue,"something to do in s1");
    Assert.That(b.session.DevComplete(next.Value.step.id,next.Value.action.key,.9f),next.Value.Id);
   }
   Assert.That(b.session.State,Is.EqualTo(AssemblySession.Phase.Closed));
   Assert.That(b.session.PausedForParts);Assert.That(b.session.LastResult,Is.Null);
   Assert.That(b.session.WaitingNotice,Does.StartWith("Waiting for:").And.Contain("0/1").And.Contain("stays on the bench"));
   Assert.That(b.session.WaitingNotice,Does.Contain("machine depot"),"the pause says where servos come from (23 Nov 2026)");
   Assert.That(b.model.OpenTicket,Is.Not.Null,"the job is kept");Assert.That(b.model.AssemblyStageId,Is.EqualTo("s2"));
   Assert.That(b.model.AssemblyBlob,Is.Not.Empty);
   Assert.That(b.session.VoiceAsked,Does.Contain("session.leave.unfinished").And.Contain("stage.wait:2"));
   b.session.RefreshWaitingParts();Assert.That(b.Shown("servo.case_body"),Is.False,"between visits too");
   // back without the parts: the bench says what it waits for and does not open
   Assert.That(b.session.Open(false),Is.False);Assert.That(b.session.LastNotice,Does.StartWith("Waiting for:"));
   Assert.That(b.session.State,Is.EqualTo(AssemblySession.Phase.Closed));
   // visit 2: the parts are in the pack; they go onto the bench and the job carries on at s2 with the tray
   GiveLateParts(b.pack);
   Assert.That(b.session.Open(false),Is.True,b.session.LastNotice);
   Assert.That(b.session.LastNotice,Does.StartWith("Onto the bench from your pack"));
   Assert.That(b.session.PausedForParts,Is.False);
   Assert.That(b.session.Job.StageIndex,Is.EqualTo(2));Assert.That(b.model.AssemblyWaitingFor,Is.Empty);
   Assert.That(b.pack.Quantity("droid_servo_damaged"),Is.Zero);
   foreach(var id in new[]{"servo.case_body","materials.sheet_a","materials.sheet_b","materials.vial"})Assert.That(b.Shown(id),Is.True,id+" is on the bench now");
   Assert.That(b.session.Next.Value.Id,Is.EqualTo("s0.salvage:servo"),"the tray comes first");
   Assert.That(b.session.DevFinish(.9f));
   Assert.That(b.session.LastResult,Is.Not.Null);Assert.That(b.model.OpenTicket,Is.Null);
   Assert.That(b.model.Loadout.Fitted("grip"),Is.EqualTo("grip_stabilised_pistol"));
  }
 }
}
