using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// 23 Nov 2026 playtest fixes, world and combat (notes 2, 4, 9): the Reaper lunge through the player's armour and its
 /// reach, the primer encounters' after-primer re-form rule, and the map's home mark on the bunk.
 public class PlaytestWorldCombatTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CharacterCatalog Characters()=>AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
  static FeralDroid Prefab(string name)=>AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Prefabs/OuterBerms/"+name+".prefab").GetComponent<FeralDroid>();
  static float Expected(CharacterModel c,float hit)
   =>Mathf.Max(hit*c.Data.armourMinFraction,hit*(1-Mathf.Clamp01(c.Stat("physicalResistance")))-Mathf.Max(0,c.Stat("armour"))*c.Data.armourAbsorptionPerPoint);

  [Test] public void ReaperLungeThroughArmour()
  {
   var reaper=Prefab("FeralScrapReaper");
   Assert.That(reaper.lunge,Is.True,"WorldCombatPass20261123 install turns the Reaper's lunge on");
   Assert.That(reaper.lungeDamage,Is.EqualTo(70).Within(.01f));
   Assert.That(reaper.strikeDamage,Is.EqualTo(30).Within(.01f));
   foreach(var n in new[]{"FeralWorkerDroid","FeralScrapDrone","FeralGunnerDroid","FeralLancerDrone","FeralPostSentinel","FeralDepotForeman"})
    Assert.That(Prefab(n).lunge,Is.False,n+" keeps no lunge");
   var character=new CharacterModel(Characters(),new ShopModel(City().items));
   foreach(var slot in new[]{"armour_chest","armour_head","armour_arms","armour_hands","armour_legs","armour_feet"})
    if(character.Equipped(slot)!=null)Assert.That(character.TryUnequip(slot,out var r),r);
   float health=character.Stat("health");
   float bare=PlayerCombat.ComputePhysicalDamage(character,reaper.lungeDamage);
   Assert.That(bare,Is.EqualTo(Expected(character,reaper.lungeDamage)).Within(1e-3f));
   Assert.That(bare*2,Is.GreaterThanOrEqualTo(health),"two lunges put an unarmoured colonist down");
   Assert.That(bare,Is.LessThan(health),"one lunge does not");
   ArmourTraining.Train(character);
   Assert.That(character.TryGrantEquipped("field_vest","armour_chest",out var reason),reason);
   float vest=PlayerCombat.ComputePhysicalDamage(character,reaper.lungeDamage);
   Assert.That(vest,Is.EqualTo(Expected(character,reaper.lungeDamage)).Within(1e-3f));
   Assert.That(vest,Is.LessThan(bare));
   // the full basic kit of the next-level fixture: carrier, helmet, arm guards, gloves, leggings, boots
   Assert.That(character.TryUnequip("armour_chest",out reason),reason);
   Assert.That(character.GrantExperience(200,out reason),reason);   // level 3, as CombatBalanceTests equips the carrier
   Assert.That(character.TryGrantEquipped("warden_plate_carrier","armour_chest",out reason),reason);
   var worn=new System.Collections.Generic.List<string>{"warden_plate_carrier"};
   foreach(var (item,slot) in new[]{("field_helmet","armour_head"),("field_armguards","armour_arms"),("field_gloves","armour_hands"),("field_leggings","armour_legs"),("field_boots","armour_feet")})
    if(character.TryGrantEquipped(item,slot,out reason))worn.Add(item);else TestContext.WriteLine(item+" not worn: "+reason);
   float kit=PlayerCombat.ComputePhysicalDamage(character,reaper.lungeDamage);
   Assert.That(kit,Is.EqualTo(Expected(character,reaper.lungeDamage)).Within(1e-3f));
   Assert.That(kit,Is.LessThan(vest));
   Assert.That(kit,Is.GreaterThan(reaper.lungeDamage*character.Data.armourMinFraction),"the kit takes off the flat share, not more");
   float strike=PlayerCombat.ComputePhysicalDamage(character,reaper.strikeDamage);
   Assert.That(kit,Is.GreaterThan(strike*2),"a lunge is the big hit");
   Debug.Log($"Reaper lunge {reaper.lungeDamage}: bare {bare:0.0}, field vest {vest:0.0}, kit ({string.Join(", ",worn)}) {kit:0.0}; strike {reaper.strikeDamage} on the kit {strike:0.0}; vitality {health}");
  }

  [Test] public void LungeReachAndReadiness()
  {
   var fwd=Vector3.forward;
   Assert.That(FeralDroid.LungeReaches(Vector3.zero,fwd,new Vector3(0,0,1.2f),1.5f,70),Is.True,"straight ahead in reach");
   Assert.That(FeralDroid.LungeReaches(Vector3.zero,fwd,new Vector3(0,0,1.8f),1.5f,70),Is.False,"beyond the radius");
   Assert.That(FeralDroid.LungeReaches(Vector3.zero,fwd,new Vector3(1.3f,0,-.3f),1.5f,70),Is.False,"beside and behind the line");
   // a sideways dodge (about 3 m) off the committed line leaves the dash passing by: closest approach is 3 m
   var player=new Vector3(3,0,5);bool hit=false;
   for(float t=0;t<=6;t+=.25f)hit|=FeralDroid.LungeReaches(fwd*t,fwd,player,1.5f,70);
   Assert.That(hit,Is.False,"a 3 m sidestep beats the dash");
   player=new Vector3(0,0,5);hit=false;
   for(float t=0;t<=6;t+=.25f)hit|=FeralDroid.LungeReaches(fwd*t,fwd,player,1.5f,70);
   Assert.That(hit,Is.True,"standing on the line is hit");
   Assert.That(FeralDroid.LungeReady(10,0,0,1.5f,6,4,7),Is.True);
   Assert.That(FeralDroid.LungeReady(10,11,0,1.5f,6,4,7),Is.False,"cooldown");
   Assert.That(FeralDroid.LungeReady(10,0,9,1.5f,6,4,7),Is.False,"another droid lunged just now");
   Assert.That(FeralDroid.LungeReady(10,0,0,1.5f,3,4,7),Is.False,"too close: it strikes instead");
   Assert.That(FeralDroid.LungeReady(10,0,0,1.5f,8,4,7),Is.False,"too far");
  }

  [Test] public void PrimerEncountersReformAfterThePrimer()
  {
   var go=new GameObject("primer");
   try
   {
    var tutorial=go.AddComponent<BermsTutorial>();
    var fc=new GameObject("first contact");fc.transform.SetParent(go.transform);
    var depot=new GameObject("depot");depot.transform.SetParent(go.transform);
    tutorial.firstContact=fc.AddComponent<DroidEncounter>();tutorial.depot=depot.AddComponent<DroidEncounter>();
    tutorial.depot.respawnClearance=55;tutorial.depot.awaySeconds=45;
    // before the primer ends nothing re-forms and the first-contact pair is not spawned
    tutorial.Restore(BermsStep.Depot);
    Assert.That(tutorial.firstContact.respawnSeconds,Is.Zero);
    Assert.That(tutorial.depot.respawnSeconds,Is.Zero);
    Assert.That(tutorial.firstContact.Spawned,Is.False);
    // 24 Nov 2026: by default the primer's nests never come back once it is done
    tutorial.Restore(BermsStep.Complete);
    Assert.That(tutorial.firstContact.Spawned,Is.False,"the first-contact pair is not spawned again");
    foreach(var e in new[]{tutorial.depot,tutorial.firstContact})Assert.That(e.respawnSeconds,Is.Zero,e.name+" never re-forms");
    // with retirement switched off: the 23 Nov repeat rule, and the first-contact spot comes back
    tutorial.retireAfterPrimer=false;
    tutorial.Restore(BermsStep.Complete);
    foreach(var e in new[]{tutorial.depot,tutorial.firstContact})
    {
     Assert.That(e.Spawned,Is.True,e.name+" spawned");
     Assert.That(e.respawnSeconds,Is.EqualTo(120).Within(.01f),e.name);
     Assert.That(e.respawnClearance,Is.EqualTo(35).Within(.01f),e.name);
     Assert.That(e.awaySeconds,Is.EqualTo(20).Within(.01f),e.name);
    }
    Assert.That(DroidEncounter.ShouldReform(120,121,true,20,20),Is.True,"two minutes after the clear, 35 m away for 20 s");
    Assert.That(DroidEncounter.ShouldReform(120,121,true,19,20),Is.False,"not yet away long enough");
    Assert.That(DroidEncounter.ShouldReform(120,100,true,30,20),Is.False,"not yet two minutes");
    Assert.That(DroidEncounter.ShouldReform(120,200,false,0,20),Is.False,"the player is close");
    // switched off: the old rule (depot only, its own clearance)
    tutorial.repeatAfterPrimer=false;tutorial.firstContact.respawnSeconds=0;tutorial.depot.respawnSeconds=0;tutorial.depot.respawnClearance=55;
    tutorial.ApplyRepeatRule();
    Assert.That(tutorial.firstContact.respawnSeconds,Is.Zero);
    Assert.That(tutorial.depot.respawnSeconds,Is.EqualTo(tutorial.depotRespawnSeconds));
    Assert.That(tutorial.depot.respawnClearance,Is.EqualTo(55));
   }
   finally{Object.DestroyImmediate(go);}
  }

  [Test] public void MapHomeMarkSitsOnTheBunk()
  {
   var go=new GameObject("home");
   try
   {
    var home=go.AddComponent<WardHome>();
    var locker=new GameObject("locker");locker.transform.SetParent(go.transform);locker.transform.position=new Vector3(1,0,0);
    var wake=new GameObject("wake");wake.transform.SetParent(go.transform);wake.transform.position=new Vector3(2,0,0);
    var bunk=new GameObject("bunk");bunk.transform.SetParent(go.transform);bunk.transform.position=new Vector3(3,0,0);
    home.lockerPoint=locker.transform;home.wakePoint=wake.transform;
    Assert.That(WorldMap.HomeAnchor(home),Is.EqualTo(wake.transform),"no bunk: the wake point");
    home.bunk=bunk.AddComponent<WorldInteractable>();
    Assert.That(WorldMap.HomeAnchor(home),Is.EqualTo(bunk.transform),"the bunk");
    var place=new MapPlace(WorldMap.HomeId,"Home",MapPlaceKind.Home,0,0){anchor=WorldMap.HomeAnchor(home)};
    Assert.That(place.Position,Is.EqualTo(new Vector2(3,0)));
    Assert.That(WorldMap.HomeId,Is.EqualTo("city:home"),"place id kept");
    Assert.That(WorldMap.HomeAnchor(null),Is.Null);
   }
   finally{Object.DestroyImmediate(go);}
  }
 }
}
