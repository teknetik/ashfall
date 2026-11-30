using System;
using System.Reflection;
using System.Linq;
using UnityEditor;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
namespace AthenHill.Tests
{
 public sealed class YardMuleVehicleTests
 {
  sealed class Rig:IDisposable
  {
   public readonly GameObject root;
   readonly GameObject physicsRoot;
   public readonly GameSession session;
   public readonly YardMuleVehicle mule;
   public readonly ShopModel shop;
   public Rig(int coils=10,int credits=50)
   {
    root=new GameObject("mule isolated test");root.SetActive(false);physicsRoot=new GameObject("mule test physics only");
    session=root.AddComponent<GameSession>();session.npcs=Array.Empty<NpcAgent>();
    var catalog=AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
    shop=new ShopModel(catalog.items,credits);
    shop.Restore(credits,0,0,new[]{new System.Collections.Generic.KeyValuePair<string,int>("scrap_coil",coils)});
    typeof(GameSession).GetProperty(nameof(GameSession.Shop)).SetValue(session,shop);
    typeof(GameSession).GetProperty(nameof(GameSession.HasStarted)).SetValue(session,true);State(CityState.Play);
    var o=new GameObject("mule");o.transform.SetParent(root.transform);o.transform.position=new Vector3(80,.1f,12);
    var rb=o.AddComponent<Rigidbody>();rb.useGravity=false;
    mule=o.AddComponent<YardMuleVehicle>();mule.session=session;mule.body=rb;mule.groundMask=1<<31;
    var d=new GameObject("depot");d.transform.SetParent(root.transform);d.transform.position=o.transform.position;mule.depot=d.transform;mule.Bind();
    // Inactive hierarchy Rigidbody objects do not own a live PhysX body, so assigning velocity
    // there does not establish movement. Keep only the physics object active; no controller
    // callbacks or inactive GameSession/GameInput lifecycle can run during this fixture.
    mule.enabled=false;o.transform.SetParent(physicsRoot.transform,true);Physics.SyncTransforms();
   }
   public CraftingModel WindingBench()
   {
    var data=AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
    var model=new CraftingModel(data,shop.Definitions.ToArray(),shop,()=>false);
    var craft=root.AddComponent<CraftingSession>();
    typeof(CraftingSession).GetProperty(nameof(CraftingSession.Model)).SetValue(craft,model);
    model.Unlock(YardMuleService.CoilRecipe);
    return model;
   }
   public void Wind(CraftingModel model,CraftQuality quality)
   {
    Assert.That(shop.Grant("copper_filament",2,0,out _),Is.True);
    Assert.That(model.BeginAssembly(YardMuleService.CoilRecipe,"station_field_fabricator",out var why),Is.Not.Null,why);
    Assert.That(model.CompleteAssembly(new AssemblyResult{recipeId=YardMuleService.CoilRecipe,quality=quality},out why),Is.True,why);
   }
   public void State(CityState s)=>typeof(GameSession).GetProperty(nameof(GameSession.State)).SetValue(session,s);
   public void Damage(float value)=>typeof(YardMuleVehicle).GetField("condition",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(mule,value);
   public BoxCollider Box(string name,Vector3 centre,Vector3 size)
   {
    // Query a private test layer so an already-open district scene cannot supply support or blockers.
    var o=new GameObject(name);o.layer=31;o.transform.SetParent(physicsRoot.transform);o.transform.position=centre;
    var c=o.AddComponent<BoxCollider>();c.size=size;Physics.SyncTransforms();return c;
   }
   public void Dispose(){UnityEngine.Object.DestroyImmediate(physicsRoot);UnityEngine.Object.DestroyImmediate(root);}
  }
  [Test]public void RepairIsAtomicOnInsufficientPartsAndHealthyRetryDoesNotCharge()
  {
   using(var r=new Rig(2,50))
   {
    r.Damage(30);Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(r.mule.Condition,Is.EqualTo(30));
    Assert.That(r.shop.Quantity("scrap_coil"),Is.EqualTo(2));Assert.That(r.shop.Credits,Is.EqualTo(50));
   }
   using(var r=new Rig(3,50))
   {
    r.Damage(0);Assert.That(r.mule.TryRepair(out _),Is.True);Assert.That(r.mule.Condition,Is.EqualTo(100));
    Assert.That(r.shop.Quantity("scrap_coil"),Is.Zero);Assert.That(r.shop.Credits,Is.EqualTo(50));
    Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(r.shop.Quantity("scrap_coil"),Is.Zero);
   }
  }
  [Test]public void RecoveredCoreAndHandWorkAreRequiredAndPaymentIsAtomic()
  {
   using(var r=new Rig(5,19))
   {
    var model=r.WindingBench();
    Assert.That(r.shop.Grant(YardMuleService.CoilItem,1,0,out _),Is.True); // a found spare
    Assert.That(r.shop.Grant(YardMuleService.StatorItem,1,0,out _),Is.True);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False,"a spare does not teach the player to wind and test a coil");
    r.Wind(model,CraftQuality.Fine);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);
    Assert.That(r.shop.Quantity(YardMuleService.StatorItem),Is.EqualTo(1));
    Assert.That(model.CarriedQuality(YardMuleService.CoilItem,CraftQuality.Fine),Is.EqualTo(1));
    Assert.That(r.shop.Credits,Is.EqualTo(19));Assert.That(r.mule.MotorUpgraded,Is.False);
    r.shop.Grant(null,0,1,out _);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True);
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(20));Assert.That(r.shop.Credits,Is.Zero);
    Assert.That(r.shop.Quantity(YardMuleService.StatorItem),Is.Zero);
    Assert.That(model.CarriedQuality(YardMuleService.CoilItem,CraftQuality.Standard),Is.EqualTo(1));
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False,"no charge or downgrade on repeat");
    Assert.That(r.shop.Quantity(YardMuleService.CoilItem),Is.EqualTo(1));
   }
  }
  [Test]public void BetterHandWorkCanRefitTheSalvagedCoreAndLegacyMotorsKeepTheirPull()
  {
   using(var r=new Rig(5,20))
   {
    var model=r.WindingBench();r.Wind(model,CraftQuality.Rough);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False,"no core recovered yet");
    r.shop.Grant(YardMuleService.StatorItem,1,0,out _);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True);Assert.That(r.mule.PullBonusPercent,Is.EqualTo(10));
    r.Wind(model,CraftQuality.Fine);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True,"free refit on the original iron core");
    r.mule.Restore(JsonUtility.FromJson<YardMuleState>(JsonUtility.ToJson(r.mule.Capture())));
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(20));Assert.That(r.shop.Credits,Is.Zero);
    r.mule.Restore(JsonUtility.FromJson<YardMuleState>("{\"motorUpgraded\":true}"));
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(15));
   }
  }
  [Test]public void AFactoryMotorKeepsItsPaidFittingAndCanEarnTheScavengingUpgrade()
  {
   using(var r=new Rig(4,0))
   {
    var model=r.WindingBench();
    var service=r.root.AddComponent<YardMuleService>();
    service.session=r.session;service.vehicle=r.mule;
    r.mule.Restore(JsonUtility.FromJson<YardMuleState>("{\"motorUpgraded\":true}"));
    r.mule.Restore(JsonUtility.FromJson<YardMuleState>(JsonUtility.ToJson(r.mule.Capture())));
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(15));
    Assert.That(r.mule.HasFittedWinding,Is.False,"re-saving a factory motor keeps its refit available");
    Assert.That(service.BuildWindingMission().reward,Does.Contain("already has your fitting fee"));
    r.session.SetFlag(YardMuleService.WorkOrder);
    Assert.That(service.BuildWindingMission().objective,Does.Contain("machine depot"));
    r.shop.Grant(YardMuleService.StatorItem,1,0,out _);
    r.Wind(model,CraftQuality.Standard);
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);
    Assert.That(r.shop.Quantity(YardMuleService.StatorItem),Is.EqualTo(1));
    Assert.That(service.BuildWindingMission().steps[3].text,Does.Contain("Fine"));
    r.Wind(model,CraftQuality.Fine);
    Assert.That(r.mule.TryUpgradeMotor(out var reason),Is.True,reason);
    Assert.That(r.mule.HasFittedWinding,Is.True);
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(20));
    Assert.That(r.shop.Credits,Is.Zero);
    Assert.That(r.shop.Quantity(YardMuleService.StatorItem),Is.Zero);
    Assert.That(r.shop.Quantity(YardMuleService.CoilItem),Is.EqualTo(1),"only the better winding was fitted");
   }
  }
  [TestCase(CraftQuality.Rough,137.5f)]
  [TestCase(CraftQuality.Standard,143.75f)]
  [TestCase(CraftQuality.Fine,150f)]
  public void ThrottleAppliesTheFittedGradeToAllFourWheelColliders(CraftQuality grade,float expectedWheelTorque)
  {
   using(var r=new Rig(1,20))
   {
    var model=r.WindingBench();r.Wind(model,grade);r.shop.Grant(YardMuleService.StatorItem,1,0,out _);
    Assert.That(r.mule.TryUpgradeMotor(out var reason),Is.True,reason);
    for(int i=0;i<4;i++)
    {
     var wheel=new GameObject("test wheel "+i);wheel.transform.SetParent(r.mule.transform,false);
     wheel.transform.localPosition=new Vector3(i%2==0?-.7f:.7f,.4f,i<2?1:-1);
     r.mule.wheels[i]=new YardMuleVehicle.WheelBinding{collider=wheel.AddComponent<WheelCollider>()};
    }
    var applyDrive=typeof(YardMuleVehicle).GetMethod("ApplyDrive",BindingFlags.NonPublic|BindingFlags.Instance);
    applyDrive.Invoke(r.mule,new object[]{Vector2.up,false});
    foreach(var wheel in r.mule.wheels)
     Assert.That(wheel.collider.motorTorque,Is.EqualTo(expectedWheelTorque).Within(.01f));
   }
  }
  [Test]public void FirstStatorComesFromIndustrialCarcassesEvenWhenTheFirstCacheIsLeftBehind()
  {
   var data=AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
   var source=data.lootTables.Single(t=>t.entries.Any(e=>e.itemId==YardMuleService.StatorItem));
   Assert.That(source.id,Is.EqualTo("loot_wreck_carcass"));
   var loot=new LootBook(91);
   for(int i=0;i<2;i++)Assert.That(loot.Roll(source).Any(s=>s.itemId==YardMuleService.StatorItem));
   using(var r=new Rig())
   {
    Assert.That(ShopModel.SellsAsPart(r.shop.Spec(YardMuleService.StatorItem)),Is.False);
    var model=new CraftingModel(data,r.shop.Definitions.ToArray(),r.shop,()=>false);
    Assert.That(model.Acquire(YardMuleService.StatorItem).Any(recipe=>recipe.id==YardMuleService.CoilRecipe));
   }
  }
  [Test]public void FindingTheStatorOpensAWorkshopLeadAndCarriesProgressIntoTheOrder()
  {
   using(var r=new Rig(1,20))
   {
    var model=r.WindingBench();
    var craft=r.root.GetComponent<CraftingSession>();
    var loot=new LootBook(42);
    typeof(CraftingSession).GetProperty(nameof(CraftingSession.Loot)).SetValue(craft,loot);
    var service=r.root.AddComponent<YardMuleService>();
    service.session=r.session;service.vehicle=r.mule;
    Assert.That(service.BuildWindingMission(),Is.Null,"unrelated players have no workshop lead");
    loot.MarkCollected(YardMuleService.StatorItem);
    r.shop.Grant(YardMuleService.StatorItem,1,0,out _);
    var lead=service.BuildWindingMission();
    Assert.That(lead.objective,Does.Contain("TORQUE MOTOR"));
    Assert.That(lead.steps[1].done,Is.True);
    r.session.SetFlag(YardMuleService.WorkOrder);
    Assert.That(service.BuildWindingMission().objective,Does.Contain("two copper filaments"));
    r.Wind(model,CraftQuality.Standard);
    Assert.That(service.BuildWindingMission().objective,Does.Contain("20 credits"));
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True);
    Assert.That(service.BuildWindingMission().status,Is.EqualTo(MissionStatus.Complete));
   }
  }
  [Test]public void RecoveredPartsGoFromTheAuthoredCoilJigIntoTheMule()
  {
   using(var r=new Rig(1,20))
   {
    var model=r.WindingBench();
    var craft=r.root.GetComponent<CraftingSession>();
    var data=AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
    var wreck=data.lootTables.Single(t=>t.id==YardMuleService.StatorTable);
    var salvage=new SalvageContents(new LootBook(42).Roll(wreck));
    Assert.That(salvage.Take(r.shop,YardMuleService.StatorItem,1,out _),Is.EqualTo(1));
    r.shop.Grant("copper_filament",2,0,out _);
    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Data/Assembly/Jobs/WoundCoilBench.prefab");
    var work=UnityEngine.Object.Instantiate(prefab).GetComponent<AssemblySession>();
    try
    {
     work.session=null;work.craftOverride=craft;
     Assert.That(work.Open(false),Is.True);
     Assert.That(work.Detached,Is.False);
     var bot=new AssemblyBot(work,false);
     Assert.That(bot.PlayJob(),Is.True,bot.Error);
     Assert.That(model.FinishedAtBench(YardMuleService.CoilRecipe),Is.True);
     Assert.That(r.mule.TryUpgradeMotor(out var reason),Is.True,reason);
     Assert.That(r.mule.PullBonusPercent,Is.EqualTo(20));
     Assert.That(r.shop.Quantity(YardMuleService.CoilItem),Is.Zero);
    }
    finally{work.Close(false);UnityEngine.Object.DestroyImmediate(work.gameObject);}
   }
  }
  [Test]public void RoadHaulerKeepsItsExistingMotorTransaction()
  {
   using(var r=new Rig(10,50))
   {
    r.mule.vehicleId="road_hauler_02";
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True);Assert.That(r.shop.Quantity("scrap_coil"),Is.EqualTo(5));
    Assert.That(r.mule.PullBonusPercent,Is.EqualTo(15));Assert.That(r.shop.Credits,Is.EqualTo(30));
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);
   }
  }
  [Test]public void MovingAndModalServiceCannotSpendInventory()
  {
   using(var r=new Rig())
   {
    r.Damage(20);r.State(CityState.Inventory);Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);
    r.State(CityState.Play);r.mule.body.linearVelocity=Vector3.forward;
    Assert.That(r.mule.SpeedMps,Is.EqualTo(1).Within(.001f),"fixture must establish actual Rigidbody motion before testing the parked guard");
    Assert.That(r.mule.Parked,Is.False);
    Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);
    Assert.That(r.shop.Quantity("scrap_coil"),Is.EqualTo(10));Assert.That(r.shop.Credits,Is.EqualTo(50));Assert.That(r.mule.Condition,Is.EqualTo(20));
   }
  }
  [Test]public void CabEntryLeavesTheInteractorRegistryDuringCargoHandlingAndKeepsItsUseSubscription()
  {
   using(var r=new Rig())
   {
    var cab=new GameObject("test cab");cab.transform.SetParent(r.mule.transform);cab.transform.position=new Vector3(5000,.55f,5000);
    var entry=cab.AddComponent<WorldInteractable>();entry.priority=0;entry.range=.8f;r.mule.entry=entry;
    var cargo=new GameObject("test loaded crate");cargo.transform.SetParent(r.mule.transform);cargo.transform.position=new Vector3(5000,1.1f,4999.3f);
    var crate=cargo.AddComponent<WorldInteractable>();crate.priority=30;crate.range=2.1f;
    var mission=r.root.AddComponent<KaraveenCargoMission>();r.mule.mission=mission;
    var update=typeof(YardMuleVehicle).GetMethod("RefreshEntryAvailability",BindingFlags.Instance|BindingFlags.NonPublic);
    var enable=typeof(YardMuleVehicle).GetMethod("OnEnable",BindingFlags.Instance|BindingFlags.NonPublic);
    var disable=typeof(YardMuleVehicle).GetMethod("OnDisable",BindingFlags.Instance|BindingFlags.NonPublic);
    var carried=typeof(KaraveenCargoMission).GetField("carriedIndex",BindingFlags.Instance|BindingFlags.NonPublic);
    var attempts=typeof(YardMuleVehicle).GetField("entryAttempts",BindingFlags.Instance|BindingFlags.NonPublic);
    var register=typeof(WorldInteractable).GetMethod("OnEnable",BindingFlags.Instance|BindingFlags.NonPublic);
    var unregister=typeof(WorldInteractable).GetMethod("OnDisable",BindingFlags.Instance|BindingFlags.NonPublic);
    // Ordinary MonoBehaviours do not receive Play lifecycle callbacks in Edit Mode.
    // Dispatch the real registry callbacks explicitly, as the existing Loot tests do.
    // Remove-before-add also keeps this fixture safe if the runner dispatches one itself.
    void Register(WorldInteractable action){unregister.Invoke(action,null);register.Invoke(action,null);}
    var feet=new Vector3(5000,0,5000);
    try
    {
     Assert.That(cab.activeInHierarchy,Is.True);Assert.That(Vector3.Distance(feet,cab.transform.position),Is.LessThan(entry.range),"fixture cab really is in the stricter .80m range");
     Register(entry);Register(crate);enable.Invoke(r.mule,null);Assert.That(entry.priority,Is.EqualTo(50),"nonserialized interactable priority must be restored by the vehicle");Assert.That(WorldInteractable.Nearest(feet),Is.EqualTo(entry));
     Assert.That(WorldInteractable.Nearest(new Vector3(5000,0,4998.9f)),Is.EqualTo(crate),"cab range must not steal the between-axle cargo approach");
     carried.SetValue(mission,0);update.Invoke(r.mule,null);Assert.That(entry.enabled,Is.False);unregister.Invoke(entry,null);Assert.That(WorldInteractable.Nearest(feet),Is.EqualTo(crate));
     carried.SetValue(mission,-1);update.Invoke(r.mule,null);Assert.That(entry.enabled,Is.True);Register(entry);Assert.That(WorldInteractable.Nearest(feet),Is.EqualTo(entry));
     entry.Use();Assert.That((int)attempts.GetValue(r.mule),Is.EqualTo(1),"entry controller subscription survives registry disable/enable");
     Assert.That(typeof(YardMuleVehicle).GetField("lastEntryResult",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(r.mule),Is.EqualTo("gameplay_input_disabled"));
     typeof(YardMuleVehicle).GetProperty(nameof(YardMuleVehicle.IsOccupied)).SetValue(r.mule,true);update.Invoke(r.mule,null);
     Assert.That(entry.enabled,Is.False);unregister.Invoke(entry,null);Assert.That(WorldInteractable.Nearest(feet),Is.EqualTo(crate));
    }
    finally{typeof(YardMuleVehicle).GetProperty(nameof(YardMuleVehicle.IsOccupied)).SetValue(r.mule,false);disable.Invoke(r.mule,null);unregister.Invoke(entry,null);unregister.Invoke(crate,null);}
   }
  }
  [Test]public void DurableChangesNotifyAfterAtomicCommitButQueriesRestoreAndFailedActionsStaySilent()
  {
   using(var r=new Rig(10,50))
   {
    var model=r.WindingBench();r.Wind(model,CraftQuality.Standard);
    r.shop.Grant(YardMuleService.StatorItem,1,0,out _);
    int notices=0;YardMuleState observed=null;int observedCoils=-1,observedCredits=-1;
    r.mule.Changed+=()=>{notices++;observed=r.mule.Capture();observedCoils=r.shop.Quantity("scrap_coil");observedCredits=r.shop.Credits;};
    r.mule.Capture();r.mule.NativeSnapshot();r.mule.Restore(new YardMuleState{position=new Vector3(float.NaN,0,0),condition=20});
    Assert.That(notices,Is.Zero,"reading and applying a save cannot request another save");
    r.State(CityState.Inventory);Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(notices,Is.Zero);r.State(CityState.Play);
    Assert.That(r.mule.TryRepair(out _),Is.True);Assert.That(notices,Is.EqualTo(1));Assert.That(observed.condition,Is.EqualTo(100));Assert.That(observedCoils,Is.EqualTo(6));
    Assert.That(r.mule.TryRepair(out _),Is.False);Assert.That(notices,Is.EqualTo(1));
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.True);Assert.That(notices,Is.EqualTo(2));Assert.That(observed.motorUpgraded,Is.True);
    Assert.That(observedCoils,Is.EqualTo(6));Assert.That(r.shop.Quantity(YardMuleService.StatorItem),Is.Zero);Assert.That(observedCredits,Is.EqualTo(30));
    Assert.That(r.mule.TryUpgradeMotor(out _),Is.False);Assert.That(notices,Is.EqualTo(2));
    r.mule.transform.position=new Vector3(80,.1f,48);r.mule.ResetToDepot();Assert.That(notices,Is.EqualTo(3));
    Assert.That(Vector3.Distance(observed.position,r.mule.depot.position),Is.LessThan(.001f),"recovery notification observes the final supported depot pose");
   }
  }
  [TestCase(false,ShadowCastingMode.Off)]
  [TestCase(false,ShadowCastingMode.On)]
  [TestCase(true,ShadowCastingMode.Off)]
  [TestCase(true,ShadowCastingMode.On)]
  public void EntryShowsTheRealDriverWithoutRevealingTheShadowProxyAndExitRestoresPriorModes(bool firstPerson,ShadowCastingMode authoredBodyMode)
  {
   using(var r=new Rig())
   using(var gameplay=new InputActionMap("Gameplay"))
   {
    Transform Node(string name,Transform parent,Vector3 local)
    {var o=new GameObject(name);o.transform.SetParent(parent,false);o.transform.localPosition=local;return o.transform;}
    var p=Node("visibility test driver",r.root.transform,r.mule.transform.position).gameObject.AddComponent<PlayerMotor>();
    p.visual=Node("visual",p.transform,Vector3.zero);var hip=Node("Hips",p.visual,Vector3.up);var chest=Node("Spine",hip,new Vector3(0,.4f,0));
    foreach(int side in new[]{-1,1})
    {
     string prefix=side<0?"Left":"Right";
     var arm=Node(prefix+"Arm",chest,new Vector3(side*.2f,.05f,0));var fore=Node(prefix+"ForeArm",arm,new Vector3(side*.25f,-.15f,0));Node(prefix+"Hand",fore,new Vector3(side*.2f,-.15f,0));
     var thigh=Node(prefix+"UpLeg",hip,new Vector3(side*.12f,-.05f,0));var shin=Node(prefix+"Leg",thigh,new Vector3(0,-.45f,0));Node(prefix+"Foot",shin,new Vector3(0,-.45f,0));
    }
    var body=Node("real driver body",p.visual,Vector3.zero).gameObject.AddComponent<MeshRenderer>();body.shadowCastingMode=authoredBodyMode;
    var proxy=Node("Player shadow proxy",p.visual,Vector3.up*.9f).gameObject.AddComponent<MeshRenderer>();proxy.shadowCastingMode=ShadowCastingMode.ShadowsOnly;
    var camera=Node("test driving camera",r.root.transform,Vector3.zero).gameObject;camera.AddComponent<Camera>();var follow=camera.AddComponent<FollowCamera>();follow.target=p.transform;
    // Exercise the real camera cache/hiding implementation without enabling a live input,
    // camera or session hierarchy in Edit Mode.
    typeof(FollowCamera).GetMethod("Awake",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(follow,null);
    if(firstPerson)typeof(FollowCamera).GetMethod("HidePlayer",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(follow,new object[]{true});
    Assert.That(follow.PlayerHidden,Is.EqualTo(firstPerson));
    var previousBodyMode=body.shadowCastingMode;var previousProxyMode=proxy.shadowCastingMode;
    if(firstPerson)Assert.That(previousBodyMode,Is.EqualTo(ShadowCastingMode.ShadowsOnly),"fixture must begin with the actual first-person body hiding applied");
    var input=p.gameObject.AddComponent<GameInput>();gameplay.AddAction("Jump",InputActionType.Button);gameplay.Enable();typeof(GameInput).GetField("gameplay",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(input,gameplay);
    r.mule.player=p;r.mule.input=input;r.mule.follow=follow;r.session.player=p;
    r.mule.seatHip=Node("test seat",r.mule.transform,Vector3.up);r.mule.driverPose=p.gameObject.AddComponent<YardMuleDriverPose>();
    r.Box("exit support",new Vector3(80,-.25f,12),new Vector3(20,.5f,20));
    var finish=typeof(YardMuleVehicle).GetMethod("FinishExit",BindingFlags.Instance|BindingFlags.NonPublic);
    try
    {
     Assert.That(r.mule.TryEnter(),Is.True,"fixture must use the actual cab entry path");Assert.That(r.mule.IsOccupied,Is.True);
     Assert.That(follow.PlayerHidden,Is.False,"first-person hiding is released for the seated third-person driver");
     Assert.That(body.shadowCastingMode,Is.EqualTo(authoredBodyMode),"body visibility must preserve its authored shadow behavior, including visible non-shadow-casting bodies");
     Assert.That(proxy.shadowCastingMode,Is.EqualTo(ShadowCastingMode.ShadowsOnly),"the grey capsule is never a visible driver surface");
     follow.ShowPlayerForPhoto();
     Assert.That(body.shadowCastingMode,Is.EqualTo(authoredBodyMode));Assert.That(proxy.shadowCastingMode,Is.EqualTo(ShadowCastingMode.ShadowsOnly),"repeated occupied-camera visibility requests preserve the proxy");
     Assert.That(r.mule.TryExit(),Is.True,"normal supported dismount starts successfully");
     // Complete the actual driver-animation callback without advancing a live Editor frame.
     finish.Invoke(r.mule,null);Assert.That(r.mule.IsOccupied,Is.False);
     Assert.That(body.shadowCastingMode,Is.EqualTo(previousBodyMode),"exit restores the exact pre-entry visibility mode");Assert.That(proxy.shadowCastingMode,Is.EqualTo(previousProxyMode));
    }
    finally{if(r.mule.IsOccupied)finish.Invoke(r.mule,null);gameplay.Disable();}
   }
  }
  [Test]public void OnlyDamagingImpactsNotifyAndRepeatedContactsAreDebounced()
  {
   using(var r=new Rig())
   {
    int notices=0;r.mule.Changed+=()=>notices++;
    var hit=typeof(YardMuleVehicle).GetMethod("ApplyImpact",BindingFlags.NonPublic|BindingFlags.Instance);
    hit.Invoke(r.mule,new object[]{3f});hit.Invoke(r.mule,new object[]{float.NaN});Assert.That(notices,Is.Zero);Assert.That(r.mule.Condition,Is.EqualTo(100));
    hit.Invoke(r.mule,new object[]{6f});Assert.That(notices,Is.EqualTo(1));Assert.That(r.mule.Condition,Is.EqualTo(94));
    hit.Invoke(r.mule,new object[]{6f});Assert.That(notices,Is.EqualTo(1));Assert.That(r.mule.Condition,Is.EqualTo(94));
    typeof(YardMuleVehicle).GetField("lastCollision",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(r.mule,-100f);
    r.Damage(0);hit.Invoke(r.mule,new object[]{6f});Assert.That(notices,Is.EqualTo(1),"no durable change when already at minimum condition");
   }
  }
  [Test]public void HostileSavedPositionsAndUnknownVersionsAreRejected()
  {
   Assert.That(YardMuleVehicle.ValidSavedPose(null),Is.False);
   foreach(var p in new[]{new Vector3(float.NaN,0,12),new Vector3(80,float.PositiveInfinity,12),new Vector3(59,0,12),new Vector3(80,0,66),new Vector3(80,4,12)})
    Assert.That(YardMuleVehicle.ValidSavedPose(new YardMuleState{position=p}),Is.False);
   Assert.That(YardMuleVehicle.ValidSavedPose(new YardMuleState{version=2,position=new Vector3(80,0,12)}),Is.False);
   Assert.That(YardMuleVehicle.ValidSavedPose(new YardMuleState{position=new Vector3(80,0,48),yaw=float.NaN}),Is.False);
  }
  [Test]public void RestoreProjectsSupportedPoseAndRecoversObstructedOrUnsupportedPoseToDepot()
  {
   using(var r=new Rig())
   {
    r.Box("supported yard",new Vector3(80,-.25f,30),new Vector3(20,.5f,60));
    r.mule.Restore(new YardMuleState{position=new Vector3(80,1.2f,48),yaw=45,condition=43,motorUpgraded=true});
    Assert.That(Vector3.Distance(r.mule.transform.position,new Vector3(80,.1f,48)),Is.LessThan(.001f));
    Assert.That(r.mule.Condition,Is.EqualTo(43));Assert.That(r.mule.MotorUpgraded,Is.True);Assert.That(r.mule.IsOccupied,Is.False);
    r.Box("obstruction",new Vector3(80,1,48),new Vector3(1,2,1));
    r.mule.Restore(new YardMuleState{position=new Vector3(80,.1f,48)});
    Assert.That(Vector3.Distance(r.mule.transform.position,r.mule.depot.position),Is.LessThan(.001f));
    r.mule.Restore(new YardMuleState{position=new Vector3(99,.1f,48),condition=float.NaN});
    Assert.That(Vector3.Distance(r.mule.transform.position,r.mule.depot.position),Is.LessThan(.001f));Assert.That(r.mule.Condition,Is.EqualTo(100));
    var saved=JsonUtility.FromJson<YardMuleState>(JsonUtility.ToJson(r.mule.Capture()));
    Assert.That(saved.version,Is.EqualTo(1));Assert.That(saved.position,Is.EqualTo(r.mule.transform.position));
    Assert.That(JsonUtility.ToJson(saved).Contains("occupied"),Is.False,"a saved Mule never resumes with an invisible driver");
   }
  }
  [Test]public void ExitRequiresSupportedStandingSpaceAndTriesBothSides()
  {
   using(var r=new Rig())
   {
    Assert.That(r.mule.TryGetSafeExit(out _),Is.False,"no supported floor");
    r.Box("yard",new Vector3(80,-.25f,12),new Vector3(20,.5f,20));
    r.Box("left obstacle",new Vector3(78.35f,1,12),new Vector3(1,2,1));
    Assert.That(r.mule.TryGetSafeExit(out var p),Is.True);Assert.That(p.x,Is.GreaterThan(80));Assert.That(p.y,Is.EqualTo(.025f).Within(.001f));
    r.Box("right obstacle",new Vector3(81.65f,1,12),new Vector3(1,2,1));
    r.Box("rear obstacle",new Vector3(80,1,9.4f),new Vector3(1,2,1));
    Assert.That(r.mule.TryGetSafeExit(out _),Is.False);
   }
  }
  [Test]public void SeatedPoseReachesWheelAndPedalsWithoutStretchAndRestoresEveryBone()
  {
   using(var r=new Rig())
   {
    Transform Node(string name,Transform parent,Vector3 world)
    {var o=new GameObject(name);o.transform.SetParent(parent);o.transform.position=world;return o.transform;}
    var p=Node("player",r.root.transform,Vector3.zero).gameObject.AddComponent<PlayerMotor>();
    p.visual=Node("visual",p.transform,Vector3.zero);var hip=Node("Hips",p.visual,Vector3.up);
    var chest=Node("Spine",hip,new Vector3(0,1.4f,0));
    foreach(int side in new[]{-1,1})
    {
     string name=side<0?"Left":"Right";
     var arm=Node(name+"Arm",chest,new Vector3(side*.2f,1.45f,0));
     var fore=Node(name+"ForeArm",arm,new Vector3(side*.45f,1.3f,0));
     var hand=Node(name+"Hand",fore,new Vector3(side*.65f,1.15f,0));
     Node("index_01_"+name,hand,hand.position+Vector3.forward*.05f);
     var thigh=Node(name+"UpLeg",hip,new Vector3(side*.12f,.95f,0));
     var shin=Node(name+"Leg",thigh,new Vector3(side*.12f,.5f,0));
     Node(name+"Foot",shin,new Vector3(side*.12f,.05f,0));
    }
    r.mule.seatHip=Node("seat",r.root.transform,Vector3.up);
    r.mule.leftHandTarget=Node("left grip",r.root.transform,new Vector3(-.18f,1.3f,.42f));
    r.mule.rightHandTarget=Node("right grip",r.root.transform,new Vector3(.18f,1.3f,.42f));
    r.mule.leftPedal=Node("left pedal",r.root.transform,new Vector3(-.15f,.25f,.45f));
    r.mule.rightPedal=Node("right pedal",r.root.transform,new Vector3(.15f,.25f,.45f));
    var pose=p.gameObject.AddComponent<YardMuleDriverPose>();pose.player=p;pose.rigRoot=p.visual;pose.SetVehicleForPreview(r.mule,p);
    var bones=p.visual.GetComponentsInChildren<Transform>();var positions=Array.ConvertAll(bones,t=>t.localPosition);var rotations=Array.ConvertAll(bones,t=>t.localRotation);
    Assert.That(pose.Ready,Is.True);pose.PreviewPose(1);
    Assert.That(pose.LeftHandError,Is.LessThan(.002f));Assert.That(pose.RightHandError,Is.LessThan(.002f));
    Assert.That(pose.LeftFootError,Is.LessThan(.002f));Assert.That(pose.RightFootError,Is.LessThan(.002f));
    for(int i=0;i<bones.Length;i++)if(bones[i]!=hip)Assert.That(bones[i].localPosition.magnitude,Is.EqualTo(positions[i].magnitude).Within(.00001f),bones[i].name+" length");
    Assert.That(pose.Active,Is.False,"authoring preview cannot occupy the Mule");Assert.That(r.mule.IsOccupied,Is.False);Assert.That(p.enabled,Is.True);
    pose.Cancel();
    for(int i=0;i<bones.Length;i++){Assert.That(Vector3.Distance(bones[i].localPosition,positions[i]),Is.LessThan(.00001f));Assert.That(Quaternion.Angle(bones[i].localRotation,rotations[i]),Is.LessThan(.001f));}
   }
  }
 }
}
