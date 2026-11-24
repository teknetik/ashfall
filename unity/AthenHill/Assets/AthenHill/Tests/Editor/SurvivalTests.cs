using System.IO;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
namespace AthenHill.Tests
{
 /// 23 Nov 2026: food and water. The meters drain with play, faster sprinting and outside, and by sleep; low meters slow
 /// regeneration, empty ones wear health down to a floor and (water) stop sprinting; provisions are consumables sold
 /// at Nadje's caravan market counter, the flask also at Basic General; the meters are saved.
 public class SurvivalTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static NpcDefinition Npc(string id)=>AssetDatabase.LoadAssetAtPath<NpcDefinition>($"Assets/AthenHill/Data/{id}.asset");
  static readonly string[] Provisions={"water_flask","clay_water_jug","date_well_dates","karaveen_flatbread","trail_ration"};
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  static SurvivalRules Rules()=>new SurvivalRules{startFood=80,startWater=80,foodMinutesToEmpty=100,waterMinutesToEmpty=50,runFoodScale=1.5f,runWaterScale=2,outsideWaterScale=1.5f,foodPerSleptHour=1,waterPerSleptHour=2};

  [Test] public void MetersDrainWithPlaySprintOutsideAndSleep()
  {
   var m=new SurvivalModel(Rules());
   Assert.That(m.Food,Is.EqualTo(80));Assert.That(m.Water,Is.EqualTo(80));
   m.Tick(60,false,false);
   Assert.That(m.Food,Is.EqualTo(79).Within(1e-3));Assert.That(m.Water,Is.EqualTo(78).Within(1e-3));
   m.Tick(60,true,true);
   Assert.That(m.Food,Is.EqualTo(77.5f).Within(1e-3));Assert.That(m.Water,Is.EqualTo(72).Within(1e-3),"sprint x2 and outside x1.5");
   m.Sleep(8);
   Assert.That(m.Food,Is.EqualTo(69.5f).Within(1e-3));Assert.That(m.Water,Is.EqualTo(56).Within(1e-3));
   m.Tick(-5,false,false);m.Tick(float.NaN,false,false);
   Assert.That(m.Water,Is.EqualTo(56).Within(1e-3),"no drain from bad time steps");
   m.Tick(3600*10,true,true);
   Assert.That(m.Food,Is.Zero);Assert.That(m.Water,Is.Zero,"clamped at empty");
   var off=new SurvivalModel(new SurvivalRules{enabled=false,startFood=50,startWater=50});
   off.Tick(600,true,true);off.Sleep(10);
   Assert.That(off.Food,Is.EqualTo(50));Assert.That(off.Water,Is.EqualTo(50));Assert.That(off.RegenScale,Is.EqualTo(1));Assert.That(off.HealthLossPerSecond,Is.Zero);
  }

  [Test] public void LowAndEmptyMetersSlowRegenWearHealthAndStopSprinting()
  {
   var r=Rules();var m=new SurvivalModel(r);
   Assert.That(m.RegenScale,Is.EqualTo(1));Assert.That(m.HealthLossPerSecond,Is.Zero);Assert.That(m.SprintBlocked,Is.False);
   m.Restore(new SurvivalState{food=20,water=80,saved=true});
   Assert.That(m.FoodLevel,Is.EqualTo(SurvivalLevel.Low));Assert.That(m.RegenScale,Is.EqualTo(r.lowRegenScale));Assert.That(m.HealthLossPerSecond,Is.Zero);
   m.Restore(new SurvivalState{food=0,water=80,saved=true});
   Assert.That(m.RegenScale,Is.Zero);Assert.That(m.HealthLossPerSecond,Is.EqualTo(r.starvingHealthPerSecond));Assert.That(m.SprintBlocked,Is.False,"hunger does not stop sprinting");
   m.Restore(new SurvivalState{food=0,water=0,saved=true});
   Assert.That(m.HealthLossPerSecond,Is.EqualTo(r.starvingHealthPerSecond+r.dehydratedHealthPerSecond));Assert.That(m.SprintBlocked);
   Assert.That(SurvivalModel.Word(m.WaterLevel,true),Is.EqualTo("Parched"));Assert.That(SurvivalModel.Word(SurvivalLevel.Low,false),Is.EqualTo("Hungry"));
   m.Revive();
   Assert.That(m.Food,Is.EqualTo(r.downedMinimum));Assert.That(m.Water,Is.EqualTo(r.downedMinimum));
   Assert.That(m.Drink(200),Is.EqualTo(100-r.downedMinimum).Within(1e-3));Assert.That(m.WaterFull);Assert.That(m.Drink(10),Is.Zero);
  }

  [Test] public void HungerWearsHealthDownToAFloorAndNeverKills()
  {
   var go=new GameObject("survival health");
   try
   {
    var h=go.AddComponent<Health>();h.max=100;typeof(Health).GetMethod("Awake",Any).Invoke(h,null);
    h.Drain(30,15);Assert.That(h.Current,Is.EqualTo(70));Assert.That(h.LastDamageTime,Is.EqualTo(-99),"not a hit");
    h.Drain(500,15);Assert.That(h.Current,Is.EqualTo(15));Assert.That(h.Alive);
    h.Drain(5,15);Assert.That(h.Current,Is.EqualTo(15));
    h.Drain(5,0);Assert.That(h.Current,Is.EqualTo(10));h.Drain(50,0);Assert.That(h.Current,Is.EqualTo(1),"a floor of zero still leaves one point");
   }
   finally{Object.DestroyImmediate(go);}
  }

  [Test] public void SavedMetersRoundTripAndOlderSavesStartFresh()
  {
   var m=new SurvivalModel(Rules());m.Restore(new SurvivalState{food=12.5f,water=40,saved=true});
   var data=new WardSaveData{version=WardSaveData.CurrentVersion,survival=m.Capture()};
   Assert.That(WardSaveFile.TryParse(WardSaveFile.Serialize(data),out var read,out var error),error);
   var back=new SurvivalModel(Rules());back.Restore(read.survival);
   Assert.That(back.Food,Is.EqualTo(12.5f));Assert.That(back.Water,Is.EqualTo(40));
   Assert.That(WardSaveFile.TryParse("{\"version\":4}",out var old,out _));
   Assert.That(old.survival==null||!old.survival.saved,"an older save carries no survival record");
   back.Restore(old.survival);
   Assert.That(back.Food,Is.EqualTo(80));Assert.That(back.Water,Is.EqualTo(80),"no survival field: the start values");
   back.Restore(new SurvivalState{food=float.NaN,water=float.PositiveInfinity,saved=true});
   Assert.That(back.Food,Is.EqualTo(80));Assert.That(back.Water,Is.EqualTo(80));
  }

  [Test] public void NadjeSellsTheProvisionsAndMiraKeepsOnlyTheFlask()
  {
   var city=City();var pack=new ShopModel(city.items,0);
   Assert.That(city.survival,Is.Not.Null);Assert.That(city.survival.enabled);
   foreach(var id in Provisions)
   {
    var item=city.items.Single(i=>i.id==id);var use=city.Consumable(id);
    Assert.That(item.HasTag("provisions")&&item.buyPrice>0&&item.sellPrice>0&&item.weightKg>0,id);
    Assert.That(use,Is.Not.Null,id);Assert.That(use.restoreFood+use.restoreWater,Is.GreaterThan(0),id);
    Assert.That(use.restoreHealth+use.restoreNano+use.overclockSeconds,Is.Zero,id);
    Assert.That(File.Exists($"Assets/AthenHill/UI/Art/{item.icon.Replace("-icon","")}.png"),item.icon);
   }
   Assert.That(city.Consumable("water_flask").restoreWater,Is.GreaterThan(0),"the city loop's flask can be drunk");
   var characters=AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
   foreach(var id in Provisions)Assert.That(CarryMounts.NeedsMount(characters,id),Is.False,id+" can be eaten or drunk from the hotbar without a pouch");
   var nadje=Npc("npc_nadje");
   Assert.That(nadje.shop.supplies&&!nadje.shop.parts&&!nadje.shop.salvage&&!nadje.shop.magazines);
   Assert.That(MerchantStock.Items(city,pack,nadje.shop,false).Select(i=>i.id),Is.EquivalentTo(Provisions));
   var mira=MerchantStock.Items(city,pack,Npc("npc_mira").shop,false).Select(i=>i.id).ToList();
   Assert.That(mira,Does.Contain("water_flask"));Assert.That(mira.Intersect(Provisions.Skip(1)),Is.Empty,"caravan food and jugs are Nadje's");
   Assert.That(MerchantStock.Items(city,pack,Npc("npc_tamsin").shop,false).Select(i=>i.id).Intersect(Provisions),Is.Empty);
   foreach(var node in new[]{"greeting","routes","letter_wait"})
   {
    var n=nadje.nodes.Single(x=>x.id==node);
    Assert.That(n.choices.Count(c=>c.action=="shop"),Is.EqualTo(1),node);Assert.That(n.choices.Length,Is.LessThanOrEqualTo(GameSession.MaxChoices),node);
   }
  }

  /// The session with its player and Nadje at the counter (Edit Mode runs no Awake, so the rig calls the ones it needs).
  sealed class Rig:System.IDisposable
  {
   public GameObject go,npc;public GameSession session;public PlayerCombat combat;public Health health;public ShopModel pack;public PlayerSurvival survival;
   public Rig(int credits)
   {
    go=new GameObject("survival rig");go.SetActive(false);
    var input=go.AddComponent<GameInput>();input.definition=AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");
    var motor=go.AddComponent<PlayerMotor>();health=go.AddComponent<Health>();combat=go.AddComponent<PlayerCombat>();
    session=go.AddComponent<GameSession>();session.input=input;session.player=motor;session.catalog=City();session.npcs=new NpcAgent[0];combat.session=session;
    survival=go.AddComponent<PlayerSurvival>();
    npc=new GameObject("Nadje");var agent=npc.AddComponent<NpcAgent>();agent.definition=Npc("npc_nadje");
    go.SetActive(true);
    foreach(var c in new MonoBehaviour[]{health,combat,survival})c.GetType().GetMethod("Awake",Any)?.Invoke(c,null);
    Set(session,"Survival",survival);
    pack=new ShopModel(City().items,credits);Set(session,"Shop",pack);
    Set(session,"ActiveNpc",agent);Set(session,"State",CityState.Shop);
   }
   public void Play(){Set(session,"ActiveNpc",null);Set(session,"State",CityState.Play);typeof(GameSession).GetField("consumableReady",Any).SetValue(session,-1f);}
   public void Dispose(){Object.DestroyImmediate(go);Object.DestroyImmediate(npc);}
  }

  [Test] public void BoughtFoodGoesOnTheHotbarAndEatingFillsTheMeter()
  {
   using(var rig=new Rig(50))
   {
    Assert.That(rig.session.Trade("karaveen_flatbread",true));
    Assert.That(rig.session.Quickbar.SlotOf("karaveen_flatbread"),Is.EqualTo(5),"3 and 4 hold the default medkit and nano cell");Assert.That(rig.session.notice,Does.Contain("On hotbar 5"));
    Assert.That(rig.session.Trade("karaveen_flatbread",true));Assert.That(rig.session.notice,Does.Not.Contain("hotbar"),"already on the hotbar: nothing moves");
    Assert.That(rig.session.Trade("water_flask",true));Assert.That(rig.session.Quickbar.SlotOf("water_flask"),Is.EqualTo(6));
    Assert.That(rig.session.Trade("medkit",true),Is.False,"Nadje sells no medkits");
    var m=rig.survival.Model;m.Restore(new SurvivalState{food=50,water=90,saved=true});
    rig.Play();
    Assert.That(rig.session.UseItem("karaveen_flatbread"));
    Assert.That(m.Food,Is.EqualTo(80).Within(1e-3));Assert.That(rig.pack.Quantity("karaveen_flatbread"),Is.EqualTo(1));Assert.That(rig.session.notice,Does.Contain("+30 food"));
    rig.Play();
    Assert.That(rig.session.UseItem("water_flask"));Assert.That(m.Water,Is.EqualTo(100));Assert.That(rig.session.notice,Does.Contain("+10 water"));
    rig.Play();
    Assert.That(rig.session.UseItem("water_flask"),Is.False,"none left");Assert.That(rig.session.notice,Does.Contain("Nadje"));
    m.Restore(new SurvivalState{food=100,water=100,saved=true});rig.Play();
    Assert.That(rig.session.UseItem("karaveen_flatbread"),Is.False);Assert.That(rig.session.notice,Is.EqualTo("You are not hungry."));
    Assert.That(rig.pack.Quantity("karaveen_flatbread"),Is.EqualTo(1),"a refused use spends nothing");
   }
  }
 
  [Test] public void DeveloperBridgeSetsTheMeters()
  {
   using(var rig=new Rig(0))
   {
    rig.Play();
    var ok=DevBridgeCommands.Execute(JObject.Parse("{\"id\":\"s1\",\"action\":\"dev.survival.set\",\"water\":5}"),rig.session);
    Assert.That(ok.success,ok.message);Assert.That(rig.survival.Model.Water,Is.EqualTo(5));Assert.That(rig.survival.Model.Food,Is.EqualTo(City().survival.startFood),"an omitted meter is kept");
    var bad=DevBridgeCommands.Execute(JObject.Parse("{\"id\":\"s2\",\"action\":\"dev.survival.set\",\"food\":150}"),rig.session);
    Assert.That(bad.code,Is.EqualTo("invalid_range"));Assert.That(rig.survival.Model.Water,Is.EqualTo(5));
   }
  }
 }
}
