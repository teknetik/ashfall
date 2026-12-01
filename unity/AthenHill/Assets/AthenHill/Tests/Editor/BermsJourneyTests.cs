using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

namespace AthenHill.Tests
{
    public class BermsJourneyTests
    {
        const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
        static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
        static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
        static void Invoke(object obj,string method)=>obj.GetType().GetMethod(method,Any).Invoke(obj,null);
        sealed class Rig:IDisposable
        {
            public readonly GameObject root,physics;
            public readonly GameSession session;
            public readonly ShopModel shop;
            public readonly CraftingModel model;
            public readonly YardMuleVehicle mule;
            public Rig(int credits=100)
            {
                root=new GameObject("journey isolated session");root.SetActive(false);physics=new GameObject("journey physics");
                session=root.AddComponent<GameSession>();session.npcs=Array.Empty<NpcAgent>();
                shop=new ShopModel(City().items,credits);
                typeof(GameSession).GetProperty(nameof(GameSession.Shop)).SetValue(session,shop);
                typeof(GameSession).GetProperty(nameof(GameSession.HasStarted)).SetValue(session,true);
                typeof(GameSession).GetProperty(nameof(GameSession.State)).SetValue(session,CityState.Play);
                var player=new GameObject("player");player.transform.SetParent(root.transform);session.player=player.AddComponent<PlayerMotor>();
                var craft=root.AddComponent<CraftingSession>();model=new CraftingModel(Data(),City().items,shop,()=>true);
                typeof(CraftingSession).GetProperty(nameof(CraftingSession.Model)).SetValue(craft,model);
                var vehicle=new GameObject("mule");vehicle.transform.SetParent(root.transform);mule=vehicle.AddComponent<YardMuleVehicle>();
                mule.session=session;mule.player=session.player;mule.body=vehicle.AddComponent<Rigidbody>();mule.body.useGravity=false;mule.enabled=false;
                vehicle.transform.SetParent(physics.transform);mule.Bind();session.Flags.Add(KaraveenCargoProgress.PaidFlag);
            }
            public void Give(string item,int count=1)=>Assert.That(shop.Grant(item,count,0,out var why),Is.True,why);
            public void Build(string recipe)
            {
                model.Unlock(recipe);
                foreach(var item in new[]{("scrap_alloy",20),("nanite_residue",20),("copper_filament",20),("micro_capacitor",5),("scrap_coil",10),("wound_coil",5)})
                    if(shop.Quantity(item.Item1)<item.Item2)Give(item.Item1,item.Item2-shop.Quantity(item.Item1));
                Assert.That(model.BeginAssembly(recipe,model.Recipe(recipe).stationId,out var why),Is.Not.Null,why);
                Assert.That(model.CompleteAssembly(new AssemblyResult{recipeId=recipe,quality=CraftQuality.Fine},out why),Is.True,why);
            }
            public WorldInteractable Point(string name)
            {var go=new GameObject(name);go.transform.SetParent(physics.transform);return go.AddComponent<WorldInteractable>();}
            public void Dispose(){Object.DestroyImmediate(physics);Object.DestroyImmediate(root);}
        }
        [TestCase(false,0,140)] [TestCase(true,0,0)] [TestCase(true,500,140)] [TestCase(true,-10,0)]
        public void ChargeMigrationKeepsEmptySavesEmptyAndClampsHostileValues(bool record,float saved,float expected)
            =>Assert.That(MuleEnergy.Restore(saved,140,record),Is.EqualTo(expected));
        [Test]public void InvalidChargeAndStationaryDistanceCannotCreateFuel()
        {
            Assert.That(MuleEnergy.Restore(float.NaN,220,true),Is.Zero);
            Assert.That(MuleEnergy.Spend(40,0),Is.EqualTo(40));Assert.That(MuleEnergy.Spend(40,float.PositiveInfinity),Is.EqualTo(40));
            Assert.That(MuleEnergy.Spend(40,10,1.2f),Is.EqualTo(28).Within(.001));Assert.That(MuleEnergy.Spend(2,10),Is.Zero);
        }
        [Test]public void RifleBarrelJobUsesItsMaterialsAndContainsNoPistolFittingActions()
        {
            var job=AssetDatabase.LoadAssetAtPath<AssemblyRecipe>("Assets/AthenHill/Art/BermsJourney20261130/assembly_rifle_precision_barrel.asset").data;
            Assert.That(job.weaponId,Is.EqualTo("weapon_field_rifle"));Assert.That(job.modItemId,Is.EqualTo("rifle_precision_barrel"));
            Assert.That(job.stages.Length,Is.EqualTo(3));
            Assert.That(job.Steps.SelectMany(s=>s.actions).All(a=>!(a.part??"").StartsWith("pistol.")&&!(a.target??"").StartsWith("pistol.")),Is.True);
            Assert.That(job.Steps.Single(s=>s.id=="f0.fuse").spends,Is.EquivalentTo(new[]{"scrap_alloy","copper_filament"}));
        }
        [Test]public void RechargeConsumesExactlyOneCellAndSurvivesContinueWithoutFreeRefills()
        {
            using(var r=new Rig())
            {
                r.mule.Restore(new YardMuleState{energyVersion=1,fuelMetres=0});r.Give("nano_cell",2);
                Assert.That(r.mule.TryRecharge(out var why),Is.True,why);Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(1));
                Assert.That(r.mule.FuelMetres,Is.EqualTo(240));Assert.That(r.mule.TryRecharge(out _),Is.False);Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(1));
                var saved=JsonUtility.FromJson<YardMuleState>(JsonUtility.ToJson(r.mule.Capture()));saved.fuelMetres=13.25f;
                r.mule.Restore(saved);Assert.That(r.mule.FuelMetres,Is.EqualTo(13.25f));
                r.mule.Restore(new YardMuleState{energyVersion=1,fuelMetres=0});Assert.That(r.mule.FuelMetres,Is.Zero);
                r.mule.vehicleId="road_hauler";Assert.That(r.mule.TryRecharge(out _),Is.False);Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(1));
            }
        }
        [Test]public void NoCellOrMovingVehiclePreservesInventoryAndCharge()
        {
            using(var r=new Rig())
            {
                r.mule.Restore(new YardMuleState{energyVersion=1,fuelMetres=20});Assert.That(r.mule.TryRecharge(out _),Is.False);Assert.That(r.mule.FuelMetres,Is.EqualTo(20));
                r.Give("nano_cell");r.mule.body.linearVelocity=Vector3.forward;
                Assert.That(r.mule.TryRecharge(out _),Is.False);Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(1));Assert.That(r.mule.FuelMetres,Is.EqualTo(20));
            }
        }
        static MuleUpgradeWorkOrder Work(MuleUpgradeKind kind)=>kind switch {
            MuleUpgradeKind.Handling=>new MuleUpgradeWorkOrder{kind=kind,recipe="recipe_alloy_plate",part="alloy_plate",donor="droid_servo_damaged",fittingCredits=10},
            MuleUpgradeKind.Range=>new MuleUpgradeWorkOrder{kind=kind,recipe="recipe_charge_cell_core",part="charge_cell_core",donor="micro_capacitor",fittingCredits=10},
            _=>new MuleUpgradeWorkOrder{kind=kind,recipe="recipe_wound_coil",part="wound_coil",donor="optic_lens_cracked",fittingCredits=10}
        };
        [Test]public void WorkshopNeedsHandWorkAndPartsCommitsOnceAndRestoresThreeDistinctEffects()
        {
            using(var r=new Rig())
            {
                foreach(var kind in new[]{MuleUpgradeKind.Handling,MuleUpgradeKind.Range,MuleUpgradeKind.Speed})
                {
                    var order=Work(kind);r.Give(order.part);r.Give(order.donor);
                    Assert.That(r.mule.TryFitExpeditionUpgrade(order,out _),Is.False,"a found spare cannot replace learning the bench job");
                    r.Build(order.recipe);int credits=r.shop.Credits,donors=r.shop.Quantity(order.donor),parts=r.shop.Quantity(order.part);
                    Assert.That(r.mule.TryFitExpeditionUpgrade(order,out var why),Is.True,why);
                    Assert.That(r.shop.Credits,Is.EqualTo(credits-10));Assert.That(r.shop.Quantity(order.donor),Is.EqualTo(donors-1));Assert.That(r.shop.Quantity(order.part),Is.EqualTo(parts-1));
                    Assert.That(r.mule.TryFitExpeditionUpgrade(order,out _),Is.False);Assert.That(r.shop.Credits,Is.EqualTo(credits-10));
                }
                Assert.That(r.mule.ExpeditionReady,Is.True);Assert.That(r.mule.FuelCapacity,Is.EqualTo(400));Assert.That(r.mule.ForwardSpeedLimit,Is.EqualTo(9));
                var saved=JsonUtility.FromJson<YardMuleState>(JsonUtility.ToJson(r.mule.Capture()));r.mule.Restore(saved);
                Assert.That(r.mule.HandlingUpgraded&&r.mule.RangeUpgraded&&r.mule.SpeedUpgraded,Is.True);
                r.mule.vehicleId="road_hauler";Assert.That(r.mule.ExpeditionReady,Is.False);Assert.That(r.mule.ForwardSpeedLimit,Is.EqualTo(r.mule.maxForwardSpeed));
            }
        }
        [Test]public void FailedFittingCannotSpendOrUnlockLaterUpgrade()
        {
            using(var r=new Rig(9))
            {
                var order=Work(MuleUpgradeKind.Handling);r.Build(order.recipe);r.Give(order.donor);
                int parts=r.shop.Quantity(order.part);Assert.That(r.mule.TryFitExpeditionUpgrade(order,out _),Is.False);
                Assert.That(r.shop.Credits,Is.EqualTo(9));Assert.That(r.shop.Quantity(order.part),Is.EqualTo(parts));Assert.That(r.mule.HandlingUpgraded,Is.False);
                Assert.That(r.mule.TryFitExpeditionUpgrade(Work(MuleUpgradeKind.Speed),out _),Is.False);Assert.That(r.mule.SpeedUpgraded,Is.False);
            }
        }
        [Test]public void RifleNeedsAllThreeSurvivorsAndFullPackRetryPaysExactlyOnce()
        {
            using(var r=new Rig())
            {
                var rescue=r.root.AddComponent<WardenRescue>();rescue.session=r.session;rescue.fallenRifle=r.Point("rifle");
                rescue.wardens=new[]{r.Point("survivor1"),r.Point("survivor2"),r.Point("survivor3")};
                r.session.Flags.Add(WardenRescue.Accepted);r.session.Flags.Add(WardenRescue.Cleared);
                rescue.Aid(0);rescue.Aid(1);rescue.ClaimRifle();Assert.That(r.shop.Quantity("field_rifle"),Is.Zero);
                rescue.Aid(2);r.shop.CapacityFailure=_=>"full";rescue.ClaimRifle();Assert.That(rescue.Complete,Is.False);Assert.That(r.shop.Credits,Is.EqualTo(100));
                r.shop.CapacityFailure=null;rescue.ClaimRifle();Assert.That(rescue.Complete,Is.True);Assert.That(r.shop.Quantity("field_rifle"),Is.EqualTo(1));Assert.That(r.shop.Credits,Is.EqualTo(140));
                Assert.That(r.shop.Quantity("ammo_rifle_standard"),Is.EqualTo(24));rescue.ClaimRifle();Assert.That(r.shop.Credits,Is.EqualTo(140));Assert.That(r.shop.Quantity("field_rifle"),Is.EqualTo(1));
            }
        }
        [Test]public void LegacyPipCanContinueButANewGameCannotMeetPipBeforeDispatch()
        {
            using(var r=new Rig())
            {
                var journey=r.root.AddComponent<BermsJourney>();journey.session=r.session;journey.mule=r.mule;
                Assert.That(journey.PipAvailable,Is.False);r.session.Flags.Add(PipRecoveryProgress.Heard);Assert.That(journey.PipAvailable,Is.True);
                r.session.Flags.Remove(PipRecoveryProgress.Heard);Assert.That(journey.PipAvailable,Is.False);
                r.session.Flags.Add(BermsJourney.PipDispatched);Assert.That(journey.PipAvailable,Is.True);
            }
        }
        [Test]public void BoughtPouchesAlreadyFittedToAFramePackCompleteTheirWorkOrderWithoutADuplicate()
        {
            using(var r=new Rig())
            {
                var data=AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
                var character=new CharacterModel(data,r.shop);var saved=character.Capture();
                saved.skills=saved.skills.Select(s=>new CountEntry{id=s.id,count=50}).ToArray();
                saved.equipped=saved.equipped.Where(s=>s.slot!="storage").Append(new SlotEntry{slot="storage",itemId="frame_pack"}).ToArray();
                character.Restore(saved);r.Give("pack_side_pouches");
                Assert.That(character.TryInstallModification("storage",0,"pack_side_pouches",out var why),Is.True,why);
                Assert.That(r.shop.Quantity("pack_side_pouches"),Is.Zero);
                typeof(GameSession).GetProperty(nameof(GameSession.Character)).SetValue(r.session,character);
                var craft=r.root.GetComponent<CraftingSession>();var model=new CraftingModel(Data(),City().items,r.shop,()=>true,character:character);
                typeof(CraftingSession).GetProperty(nameof(CraftingSession.Model)).SetValue(craft,model);
                Assert.That(model.CraftCount("recipe_pack_side_pouches"),Is.Zero,"these were bought, not fabricated");
                var journey=r.root.AddComponent<BermsJourney>();journey.session=r.session;journey.mule=r.mule;
                typeof(BermsJourney).GetField("crafting",Any).SetValue(journey,craft);
                journey.equipmentOrders=new[]{new JourneyEquipmentOrder{id="pouch-job",recipe="recipe_pack_side_pouches",item="pack_side_pouches",rewardCredits=10}};
                r.session.Flags.Add("pouch-job");Invoke(journey,"Update");
                Assert.That(r.session.HasFlag("pouch-job:complete"),Is.True);Assert.That(r.shop.Credits,Is.EqualTo(110));
                typeof(BermsJourney).GetField("nextRefresh",Any).SetValue(journey,-1f);Invoke(journey,"Update");
                Assert.That(r.shop.Credits,Is.EqualTo(110));Assert.That(r.shop.Quantity("pack_side_pouches"),Is.Zero);
            }
        }
        [Test]public void FinalBriefingRequiresTheWholePreparationAndGrantsCellsOnce()
        {
            using(var r=new Rig())
            {
                var data=ScriptableObject.CreateInstance<FieldOrderSet>();
                try
                {
                    data.orders=new[]{new FieldOrder{id="done",goal=FieldOrderGoal.CollectItem,targetItemId="field_rifle"}};
                    var orders=r.root.AddComponent<FieldOrders>();orders.data=data;
                    var progress=new FieldOrderProgress(data);progress.Restore(new FieldOrderState{index=1,id="#freeplay",completed=new[]{"done"}});
                    typeof(FieldOrders).GetProperty(nameof(FieldOrders.Progress)).SetValue(orders,progress);
                    var rescue=r.root.AddComponent<WardenRescue>();rescue.session=r.session;
                    var journey=r.root.AddComponent<BermsJourney>();journey.session=r.session;journey.mule=r.mule;journey.rescue=rescue;
                    journey.preparationOrders=new[]{"done"};journey.equipmentOrders=new[]{new JourneyEquipmentOrder{id="gear"}};
                    journey.departureBoard=r.Point("departure board");typeof(BermsJourney).GetField("orders",Any).SetValue(journey,orders);
                    r.session.Flags.Add("gear:complete");r.session.Flags.Add(WardenRescue.Rifle);
                    Assert.That(journey.CanDispatchPip,Is.False);journey.DispatchPip();Assert.That(r.shop.Quantity("nano_cell"),Is.Zero);
                    r.mule.Restore(new YardMuleState{handlingUpgraded=true,rangeUpgraded=true,speedUpgraded=true});
                    Assert.That(journey.CanDispatchPip,Is.True);Assert.That(journey.PipAvailable,Is.False);
                    journey.DispatchPip();Assert.That(journey.PipAvailable,Is.True);Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(10));
                    journey.DispatchPip();Assert.That(r.shop.Quantity("nano_cell"),Is.EqualTo(10));
                    r.session.Flags.Remove(WardenRescue.Rifle);Assert.That(journey.CanDispatchPip,Is.False);
                    r.session.Flags.Add(WardenRescue.Rifle);r.session.Flags.Remove("gear:complete");Assert.That(journey.CanDispatchPip,Is.False);
                }
                finally{Object.DestroyImmediate(data);}
            }
        }
        [Test]public void SteadyHandsRaisesSpentPlatesOnArrivalAndForAnotherStringWithoutManualReset()
        {
            using(var r=new Rig())
            {
                var data=Object.Instantiate(AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset"));
                try
                {
                    var o=data.orders[0];o.testFireAt=Vector3.zero;o.testFireLine="";
                    var progress=new FieldOrderProgress(data);progress.Begin();
                    r.Give("scavenger_pistol_broken");r.Give("droid_servo_damaged");
                    r.model.Unlock("recipe_grip_stabilised_pistol");r.Give("scrap_alloy",2);r.Give("nanite_residue",2);
                    Assert.That(r.model.BeginAssembly("recipe_grip_stabilised_pistol","station_field_fabricator",out var why),Is.Not.Null,why);
                    Assert.That(r.model.TopUpAssembly(out why),Is.True,why);
                    Assert.That(r.model.CompleteAssembly(new AssemblyResult{recipeId="recipe_grip_stabilised_pistol",quality=CraftQuality.Standard},out why),Is.True,why);
                    progress.NoteBenchBuilt("recipe_grip_stabilised_pistol",r.model);
                    var field=r.root.AddComponent<FieldOrders>();field.data=data;field.crafting=r.root.GetComponent<CraftingSession>();
                    field.combat=r.session.player.gameObject.AddComponent<PlayerCombat>();field.tutorial=r.root.AddComponent<BermsTutorial>();
                    typeof(FieldOrders).GetField("session",Any).SetValue(field,r.session);typeof(FieldOrders).GetProperty(nameof(FieldOrders.Progress)).SetValue(field,progress);
                    field.tutorial.targets=Enumerable.Range(0,3).Select(i=>{var go=new GameObject("spent plate "+i);go.transform.SetParent(r.physics.transform);var target=go.AddComponent<RangeTarget>();Invoke(target,"Awake");return target;}).ToArray();
                    foreach(var t in field.tutorial.targets)t.Health.SetDead();Invoke(field,"RangeArrival");
                    Assert.That(field.tutorial.targets.All(t=>!t.Down),Is.True);
                    foreach(var t in field.tutorial.targets)t.Health.SetDead();typeof(FieldOrders).GetField("nextRangeRaise",Any).SetValue(field,-1f);Invoke(field,"RangeArrival");
                    Assert.That(field.tutorial.targets.All(t=>!t.Down),Is.True,"practice reset never gates a test string");
                    for(int i=0;i<3;i++)progress.NoteShot(r.model,Vector3.forward,Vector3.zero,out _);
                    Assert.That(progress.Advance(r.model,_=>false).First().id,Is.EqualTo("order_steady_hands"));
                }
                finally{Object.DestroyImmediate(data);}
            }
        }
        [Test]public void AssistedHandlingWalksAroundTheMuleToReachItsFarBedSlot()
        {
            var root=new GameObject("far bed approach test");root.SetActive(false);var world=new GameObject("private vehicle approach floor");
            try
            {
                var player=root.AddComponent<PlayerMotor>();player.transform.position=new Vector3(-1.7f,.015f,-.7f);
                var crate=new GameObject("held crate").AddComponent<CargoCrateInteractable>();crate.transform.SetParent(root.transform);
                var floor=GameObject.CreatePrimitive(PrimitiveType.Cube);floor.transform.SetParent(world.transform);floor.transform.position=new Vector3(0,-.5f,0);floor.transform.localScale=new Vector3(20,1,20);
                var vehicle=new GameObject("parked Mule");vehicle.transform.SetParent(world.transform);var mule=vehicle.AddComponent<YardMuleVehicle>();mule.enabled=false;
                var body=vehicle.AddComponent<BoxCollider>();body.center=mule.bodyQueryCentre;body.size=mule.bodyQueryHalfSize*2;
                Physics.SyncTransforms();var target=new Vector3(.32f,1.14f,-.7f);
                Assert.That(CargoHandlingApproach.TrySelectPath(player,crate,target,5.5f,out var path),Is.True);
                Assert.That(path.Length,Is.GreaterThan(1),"the far slot needs a real walk around the body");
                Assert.That(path[path.Length-1].x,Is.GreaterThan(.8f));
                Assert.That(path.Take(path.Length-1).Any(p=>Mathf.Abs(p.z)>1.9f),Is.True,"use a clear end of the bed");
            }
            finally{Object.DestroyImmediate(world);Object.DestroyImmediate(root);}
        }
        [Test]public void FinalApproachCannotCommitCargoWhileStillShortOfTheReachPlan()
        {
            using(var r=new Rig())
            {
                var crate=new GameObject("final approach tray").AddComponent<CargoCrateInteractable>();crate.transform.SetParent(r.physics.transform);
                var motion=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();motion.session=r.session;motion.motor=r.session.player;motion.carrySocket=r.Point("carry socket").transform;
                try
                {
                    Assert.That(motion.BeginPickup(crate,false),Is.True);
                    typeof(CargoPlayerAnimation).GetField("approaching",Any).SetValue(motion,true);
                    typeof(CargoPlayerAnimation).GetField("handlingStance",Any).SetValue(motion,Vector3.zero);
                    typeof(CargoPlayerAnimation).GetField("handlingPath",Any).SetValue(motion,new[]{Vector3.zero});
                    typeof(CargoPlayerAnimation).GetProperty(nameof(CargoPlayerAnimation.Phase)).SetValue(motion,CargoPlayerAnimation.MotionPhase.Approaching);
                    typeof(PlayerMotor).GetProperty(nameof(PlayerMotor.Grounded)).SetValue(r.session.player,true);
                    r.session.player.transform.position=new Vector3(-.06f,0,0);
                    var advance=typeof(CargoPlayerAnimation).GetMethod("Advance",Any);
                    advance.Invoke(motion,new object[]{.5f});
                    Assert.That(motion.Phase,Is.EqualTo(CargoPlayerAnimation.MotionPhase.Approaching));
                    Assert.That(motion.Contacts,Is.Zero,"walk the remaining six centimetres before starting a physical pickup");
                    r.session.player.transform.position=new Vector3(-.01f,0,0);advance.Invoke(motion,new object[]{.01f});
                    Assert.That(motion.Phase,Is.EqualTo(CargoPlayerAnimation.MotionPhase.Reaching));
                    Assert.That(motion.Contacts,Is.Zero);
                }
                finally{motion.Cancel();}
            }
        }
        [TestCase(0f)][TestCase(.15f)]
        public void SupportedPickupStanceKeepsLowAndRaisedHandlesWithinCrouchedArmReach(float seatHeight)
        {
            var root=new GameObject("low and raised grip reach");root.SetActive(false);var world=new GameObject("private low pickup floor");
            try
            {
                var player=root.AddComponent<PlayerMotor>();player.worldMask=1<<31;player.transform.position=new Vector3(-1.6f,.015f,0);
                var crate=new GameObject("tray or provision case").AddComponent<CargoCrateInteractable>();crate.transform.SetParent(root.transform);crate.transform.position=new Vector3(0,seatHeight,0);
                var floor=new GameObject("floor");floor.transform.SetParent(world.transform);floor.layer=31;floor.transform.position=new Vector3(0,-.1f,0);floor.AddComponent<BoxCollider>().size=new Vector3(10,.2f,10);
                Physics.SyncTransforms();Assert.That(CargoHandlingApproach.TrySelect(player,crate,crate.transform.position,5.5f,out var stance),Is.True);
                var forward=Vector3.ProjectOnPlane(crate.transform.position-stance,Vector3.up).normalized;var right=Vector3.Cross(Vector3.up,forward);
                // Representative crouched shoulders and 30 cm arm segments. This
                // checks the resulting physical reach, rather than a chosen radius;
                // the live hero's exact clip and both contacts are tested natively.
                foreach(float side in new[]{-1f,1f})
                {
                    var upper=new GameObject("shoulder").transform;upper.SetParent(root.transform);upper.position=stance+Vector3.up*.75f+forward*.12f+right*(side*.18f);
                    var lower=new GameObject("elbow").transform;lower.SetParent(upper);lower.position=upper.position+forward*.30f;
                    var hand=new GameObject("hand").transform;hand.SetParent(lower);hand.position=lower.position+forward*.30f;
                    var grip=crate.transform.position+Vector3.up*crate.gripHeight+right*(side*crate.halfWidth)+forward*crate.gripForwardOffset;
                    float error=CargoCarryPose.SolveTwoBone(upper,lower,hand,grip,upper.position+right*side);
                    Assert.That(error,Is.LessThanOrEqualTo(.08f),"a supported stance must permit a real hand contact at this height");
                }
            }
            finally{Object.DestroyImmediate(root);Object.DestroyImmediate(world);}
        }
        [Test]public void LowPickupBendsTheFullTorsoWithoutMovingTheFeetOrStretchingArms()
        {
            var root=new GameObject("inverted hero spine names");root.SetActive(false);
            try
            {
                Transform Bone(string name,Transform parent,Vector3 local){var t=new GameObject(name).transform;t.SetParent(parent,false);t.localPosition=local;return t;}
                var hips=Bone("Hips",root.transform,new Vector3(0,.55f,0));
                var lumbar=Bone("Spine02",hips,Vector3.up*.141f);var middle=Bone("Spine01",lumbar,Vector3.up*.137f);var chest=Bone("Spine",middle,Vector3.up*.149f);
                var leftFoot=Bone("LeftFoot",hips,new Vector3(-.1f,-.55f,.12f));var rightFoot=Bone("RightFoot",hips,new Vector3(.1f,-.55f,.12f));
                var pose=root.AddComponent<CargoCarryPose>();pose.spine=chest;pose.bodyFrame=root.transform;
                foreach(var pair in new[]{(pose.left,-1f),(pose.right,1f)})
                {
                    pair.Item1.upper=Bone(pair.Item2<0?"LeftArm":"RightArm",chest,new Vector3(pair.Item2*.18f,.17f,0));
                    pair.Item1.lower=Bone("elbow",pair.Item1.upper,Vector3.down*.3f);pair.Item1.hand=Bone("hand",pair.Item1.lower,Vector3.down*.3f);
                }
                var tray=Bone("tray",root.transform,new Vector3(0,0,.55f));pose.SetTarget(tray);pose.UseTorsoBase();pose.bendDegrees=8;
                var shoulder=pose.left.upper.position;var feet=new[]{leftFoot.position,rightFoot.position};var hip=hips.position;
                root.SetActive(true);
                typeof(CargoCarryPose).GetMethod("ApplyPose",Any).Invoke(pose,new object[]{1f});
                Assert.That(pose.left.upper.position.z-shoulder.z,Is.GreaterThan(.05f),"the full torso supplies reach; a chest-only bend moves the shoulder less than 3 cm");
                Assert.That(leftFoot.position,Is.EqualTo(feet[0]));Assert.That(rightFoot.position,Is.EqualTo(feet[1]));Assert.That(hips.position,Is.EqualTo(hip));
                foreach(var arm in new[]{pose.left,pose.right})
                {Assert.That(Vector3.Distance(arm.upper.position,arm.lower.position),Is.EqualTo(.3f).Within(.0001f));Assert.That(Vector3.Distance(arm.lower.position,arm.hand.position),Is.EqualTo(.3f).Within(.0001f));}
            }
            finally{Object.DestroyImmediate(root);}
        }
        [Test]public void ReceivingAreaCanReachItsFarPalletWithoutBypassingMissingFloor()
        {
            var root=new GameObject("broad receiving area");root.SetActive(false);var world=new GameObject("receiving floor");
            try
            {
                var player=root.AddComponent<PlayerMotor>();player.worldMask=1<<31;player.transform.position=new Vector3(3.2f,.015f,-1.2f);
                var crate=new GameObject("held provision case").AddComponent<CargoCrateInteractable>();crate.transform.SetParent(root.transform);
                var slot=new Vector3(-1.3f,.15f,2.6f);var area=Vector3.zero;const float radius=4;
                var floor=new GameObject("supported receiving apron");floor.transform.SetParent(world.transform);floor.layer=31;floor.transform.position=Vector3.down*.1f;floor.AddComponent<BoxCollider>().size=new Vector3(20,.2f,20);
                Physics.SyncTransforms();
                Assert.That(Vector3.ProjectOnPlane(player.transform.position-area,Vector3.up).magnitude,Is.LessThan(radius),"the receiving prompt is already valid here");
                Assert.That(CargoHandlingApproach.TrySelectPath(player,crate,slot,5.5f,out _),Is.False,"the original generic budget misses this off-centre pallet");
                float areaBudget=radius+Vector3.ProjectOnPlane(slot-area,Vector3.up).magnitude;
                Assert.That(CargoHandlingApproach.TrySelectPath(player,crate,slot,areaBudget,out var path),Is.True);
                Assert.That(Vector3.ProjectOnPlane(path.Last()-slot,Vector3.up).magnitude,Is.LessThan(1),"finish at a real handling stance");
                Object.DestroyImmediate(floor);Physics.SyncTransforms();
                Assert.That(CargoHandlingApproach.TrySelectPath(player,crate,slot,areaBudget,out _),Is.False,"a broader valid interaction never supplies missing ground");
            }
            finally{Object.DestroyImmediate(world);Object.DestroyImmediate(root);}
        }
        [Test]public void AssistedHandlingFindsAStanceButCannotCrossAWallOrFloorGap()
        {
            var root=new GameObject("cargo approach test");root.SetActive(false);var world=new GameObject("private approach floor");
            try
            {
                var player=root.AddComponent<PlayerMotor>();player.worldMask=1<<31;
                var crate=new GameObject("crate").AddComponent<CargoCrateInteractable>();crate.transform.SetParent(world.transform);crate.transform.position=new Vector3(2,0,0);
                var floor=new GameObject("floor");floor.transform.SetParent(world.transform);floor.layer=31;floor.transform.position=new Vector3(0,-.1f,0);floor.AddComponent<BoxCollider>().size=new Vector3(10,.2f,10);
                Physics.SyncTransforms();Assert.That(CargoHandlingApproach.TrySelect(player,crate,crate.transform.position,3,out var stance),Is.True);
                Assert.That(Vector3.Distance(stance,crate.transform.position),Is.LessThan(.9f));
                var wall=new GameObject("wall");wall.transform.SetParent(world.transform);wall.layer=31;wall.transform.position=new Vector3(.7f,1,0);wall.AddComponent<BoxCollider>().size=new Vector3(.2f,2,10);
                Physics.SyncTransforms();Assert.That(CargoHandlingApproach.TrySelect(player,crate,crate.transform.position,3,out _),Is.False);
                Object.DestroyImmediate(wall);floor.transform.position=new Vector3(-2.3f,-.1f,0);floor.GetComponent<BoxCollider>().size=new Vector3(5,.2f,10);
                Physics.SyncTransforms();Assert.That(CargoHandlingApproach.TrySelect(player,crate,crate.transform.position,3,out _),Is.False);
            }
            finally{Object.DestroyImmediate(root);Object.DestroyImmediate(world);}
        }
    }
}
