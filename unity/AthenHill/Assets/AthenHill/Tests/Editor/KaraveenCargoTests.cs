using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
namespace AthenHill.Tests
{
 public sealed class KaraveenCargoTests
 {
  [Test]public void ReceiptRequiresEveryLoadedCrateAndCannotPayTwiceAfterReload()
  {
   var flags=new HashSet<string>();var run=new KaraveenCargoProgress(flags);int credits=25,payCalls=0;
   Func<bool> pay=()=>{payCalls++;credits+=30;return true;};
   Assert.That(run.TryLoad(0),Is.False);Assert.That(run.TryAccept(),Is.True);
   Assert.That(run.TryUnload(0),Is.False);Assert.That(run.TryPay(pay),Is.False);
   for(int i=0;i<3;i++){Assert.That(run.TryLoad(i),Is.True);Assert.That(run.TryLoad(i),Is.False);}
   Assert.That(run.LoadedCount,Is.EqualTo(3));
   for(int i=0;i<3;i++){Assert.That(run.TryUnload(i),Is.True);Assert.That(run.TryUnload(i),Is.False);}
   Assert.That(run.TryPay(pay),Is.True);Assert.That(credits,Is.EqualTo(55));
   var saved=JsonUtility.FromJson<CityVisitState>(JsonUtility.ToJson(new CityVisitState{flags=flags.ToArray()}));
   var restored=new KaraveenCargoProgress(new HashSet<string>(saved.flags));
   Assert.That(restored.Paid,Is.True);Assert.That(restored.TryPay(pay),Is.False);
   Assert.That(restored.TryAccept(),Is.False);Assert.That(restored.TryCancel(),Is.False);Assert.That(payCalls,Is.EqualTo(1));
  }
  [Test]public void FailedPaymentRetainsAClaimableReceiptAndPartialReloadRetainsCargoLocations()
  {
   var flags=new HashSet<string>();var run=new KaraveenCargoProgress(flags);run.TryAccept();
   run.TryLoad(0);run.TryLoad(1);run.TryUnload(0);
   var restored=new KaraveenCargoProgress(new HashSet<string>(flags));
   Assert.That(restored.DeliveredCount,Is.EqualTo(1));Assert.That(restored.LoadedCount,Is.EqualTo(1));Assert.That(restored.LoadedEver(2),Is.False);
   restored.TryLoad(2);restored.TryUnload(1);restored.TryUnload(2);
   Assert.That(restored.TryPay(()=>false),Is.False);Assert.That(restored.ReadyToPay,Is.True);Assert.That(restored.Paid,Is.False);
   Assert.That(restored.TryPay(()=>true),Is.True);Assert.That(restored.ReadyToPay,Is.False);
  }
  [Test]public void CancellationIsRecoverableAndNeverTouchesOtherStoryFlags()
  {
   var flags=new HashSet<string>{"freight:existing:story"};var run=new KaraveenCargoProgress(flags);run.TryAccept();run.TryLoad(0);run.TryLoad(1);run.TryUnload(0);
   Assert.That(run.TryCancel(),Is.True);Assert.That(run.Accepted,Is.False);Assert.That(run.LoadedCount,Is.Zero);Assert.That(run.DeliveredCount,Is.Zero);
   Assert.That(flags.Contains("freight:existing:story"),Is.True);Assert.That(run.TryAccept(),Is.True);Assert.That(run.TryLoad(0),Is.True);
  }
  [Test]public void InvalidCargoIdsAndOldIncompleteFlagsCannotMintMoreCargoOrMoney()
  {
   var flags=new HashSet<string>{KaraveenCargoProgress.AcceptedFlag,KaraveenCargoProgress.DeliveredFlag(0),KaraveenCargoProgress.LoadedFlag(99)};
   var run=new KaraveenCargoProgress(flags);Assert.That(run.LoadedEver(0),Is.True);Assert.That(run.DeliveredCount,Is.EqualTo(1));
   Assert.That(run.TryLoad(-1),Is.False);Assert.That(run.TryLoad(3),Is.False);Assert.That(run.TryUnload(99),Is.False);Assert.That(run.TryPay(()=>true),Is.False);
   var paidOnly=new KaraveenCargoProgress(new HashSet<string>{KaraveenCargoProgress.PaidFlag});
   Assert.That(paidOnly.Accepted,Is.True);Assert.That(paidOnly.DeliveredCount,Is.EqualTo(3));Assert.That(paidOnly.TryPay(()=>throw new Exception("must not call payment")),Is.False);
  }
  sealed class Rig:IDisposable
  {
   public GameObject root;public GameSession session;public KaraveenCargoMission mission;public ShopModel shop;
   public Rig()
   {
    root=new GameObject("cargo mission test");root.SetActive(false);session=root.AddComponent<GameSession>();session.npcs=Array.Empty<NpcAgent>();
    shop=new ShopModel(Array.Empty<ItemSpec>(),25);typeof(GameSession).GetProperty(nameof(GameSession.Shop)).SetValue(session,shop);
    typeof(GameSession).GetProperty(nameof(GameSession.HasStarted)).SetValue(session,true);State(CityState.Play);
    var p=Child("player",Vector3.zero);session.player=p.gameObject.AddComponent<PlayerMotor>();
    var m=Child("mission",Vector3.zero);mission=m.gameObject.AddComponent<KaraveenCargoMission>();mission.session=session;
    mission.vehicleRoot=Child("mule",Vector3.zero);mission.vehicleBody=mission.vehicleRoot.gameObject.AddComponent<Rigidbody>();mission.vehicleBody.isKinematic=true;
    mission.dispatch=Point("dispatch",Vector3.zero);mission.loadingPoint=Point("loading",Vector3.forward);mission.receiver=Point("receiver",Vector3.forward*10);
    mission.cancelPost=Point("release",Vector3.right);mission.receiverBay=Child("bay",Vector3.forward*10);mission.playerCarrySocket=Child("handheld",new Vector3(0,.8f,.58f));
    mission.playerCarrySocket.SetParent(session.player.transform,true);
    for(int i=0;i<3;i++)
    {
     mission.sourceSlots[i]=Child("source"+i,new Vector3((i-1)*.55f,.6f,.6f));
     mission.cargoSockets[i]=Child("cargo"+i,new Vector3((i-1)*.25f,1.14f,-.7f));mission.cargoSockets[i].SetParent(mission.vehicleRoot,true);
     mission.receiverSlots[i]=Child("receiving"+i,new Vector3((i-1)*.55f,.6f,10.7f));
     var c=Child("crate"+i,mission.sourceSlots[i].position);c.gameObject.AddComponent<BoxCollider>();var action=c.gameObject.AddComponent<WorldInteractable>();
     var crate=c.gameObject.AddComponent<CargoCrateInteractable>();crate.index=i;crate.interaction=action;crate.mission=mission;mission.crates[i]=crate;
    }
   }
   Transform Child(string name,Vector3 at){var o=new GameObject(name);o.transform.SetParent(root.transform);o.transform.position=at;return o.transform;}
   WorldInteractable Point(string name,Vector3 at)=>Child(name,at).gameObject.AddComponent<WorldInteractable>();
   public void State(CityState state)=>typeof(GameSession).GetProperty(nameof(GameSession.State)).SetValue(session,state);
   public void Dispose()=>UnityEngine.Object.DestroyImmediate(root);
  }
  [Test]public void PhysicalCargoCanBeRecoveredAndCannotUnloadAwayFromReceiverOrThroughAModal()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();Assert.That(r.mission.UseCrate(0),Is.True);Assert.That(r.mission.CarryingCrate,Is.True);
    Assert.That(r.mission.crates[0].transform.parent,Is.EqualTo(r.mission.playerCarrySocket));
    r.mission.RecoverRun();Assert.That(r.mission.CarryingCrate,Is.False);Assert.That(r.mission.crates[0].transform.parent,Is.EqualTo(r.mission.sourceSlots[0]));
    for(int i=0;i<3;i++){Assert.That(r.mission.UseCrate(i),Is.True);r.mission.LoadCarried();}
    Assert.That(r.mission.LoadedCount,Is.EqualTo(3));Assert.That(r.mission.UseCrate(0),Is.False,"loaded cargo stays secured outside the destination bay");
    Assert.That(r.mission.crates.All(c=>!c.interaction.enabled),Is.True,"secured cargo must not steal the vehicle entry interaction");
    r.mission.vehicleRoot.position=Vector3.forward*10;r.session.player.transform.position=Vector3.forward*10;
    Assert.That(r.mission.UseCrate(0),Is.True);r.State(CityState.Inventory);r.mission.UseReceiver();Assert.That(r.mission.DeliveredCount,Is.Zero);
    r.State(CityState.Play);r.mission.UseReceiver();Assert.That(r.mission.DeliveredCount,Is.EqualTo(1));
    for(int i=1;i<3;i++){Assert.That(r.mission.UseCrate(i),Is.True);r.mission.UseReceiver();}
    Assert.That(r.shop.Credits,Is.EqualTo(55));Assert.That(r.mission.Progress.Paid,Is.True);
    r.mission.UseReceiver();Assert.That(r.shop.Credits,Is.EqualTo(55));
   }
  }
  [Test]public void LoadedCratesFollowTheVehicleButRecoveryDoesNotReissueDeliveredCrates()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();r.mission.UseCrate(0);r.mission.LoadCarried();
    var crate=r.mission.crates[0].transform;var before=crate.position;r.mission.vehicleRoot.position=Vector3.forward*10;
    Assert.That(Vector3.Distance(crate.position,before+Vector3.forward*10),Is.LessThan(.0001f));
    r.session.player.transform.position=Vector3.forward*10;r.mission.UseCrate(0);r.mission.UseReceiver();
    r.mission.RecoverRun();Assert.That(crate.parent,Is.EqualTo(r.mission.receiverSlots[0]));Assert.That(r.mission.DeliveredCount,Is.EqualTo(1));
   }
  }
  [Test]public void CarrySolverReachesAHandleWithoutChangingBoneLengthsAndClampsUnreachableTargets()
  {
   var a=new GameObject("upper").transform;var b=new GameObject("lower").transform;var c=new GameObject("hand").transform;
   try
   {
    a.position=new Vector3(0,1.4f,0);b.position=new Vector3(.25f,1.2f,.1f);b.SetParent(a,true);c.position=new Vector3(.45f,1.0f,.2f);c.SetParent(b,true);
    float ab=Vector3.Distance(a.position,b.position),bc=Vector3.Distance(b.position,c.position);
    var target=new Vector3(.15f,1.15f,.5f);float error=CargoCarryPose.SolveTwoBone(a,b,c,target,new Vector3(-.5f,1,.05f));
    Assert.That(error,Is.LessThan(.0005f));Assert.That(Vector3.Distance(a.position,b.position),Is.EqualTo(ab).Within(.00001f));Assert.That(Vector3.Distance(b.position,c.position),Is.EqualTo(bc).Within(.00001f));
    CargoCarryPose.SolveTwoBone(a,b,c,new Vector3(0,1,10),Vector3.left);
    Assert.That(Vector3.Distance(a.position,c.position),Is.LessThanOrEqualTo(ab+bc+.0001f));Assert.That(float.IsNaN(c.position.x),Is.False);
   }
   finally{UnityEngine.Object.DestroyImmediate(a.gameObject);}
  }
  static void SampleMotion(CargoPlayerAnimation animation,float progress)
  {
   var flags=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
   float duration=(float)typeof(CargoPlayerAnimation).GetField("duration",flags).GetValue(animation);
   typeof(CargoPlayerAnimation).GetField("elapsed",flags).SetValue(animation,duration*progress);
   typeof(CargoPlayerAnimation).GetMethod("Advance",flags).Invoke(animation,new object[]{0f});
   typeof(CargoPlayerAnimation).GetMethod("LateUpdate",flags).Invoke(animation,null);
  }
  [Test]public void AnimatedPickupAttachesAtContactAndCancellationRestoresPhysicalSource()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();var crate=r.mission.crates[0];var source=crate.transform.parent;var at=crate.transform.position;
    var animation=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();animation.motor=r.session.player;animation.session=r.session;animation.carrySocket=r.mission.playerCarrySocket;
    int contacts=0;Assert.That(animation.BeginPickup(crate,false,()=>contacts++),Is.True);
    Assert.That(r.session.player.Blocked,Is.True);Assert.That(animation.BeginPickup(r.mission.crates[1],false),Is.False);
    SampleMotion(animation,.20f);Assert.That(crate.transform.parent,Is.EqualTo(source));Assert.That(contacts,Is.Zero);
    SampleMotion(animation,.50f);Assert.That(crate.transform.parent,Is.EqualTo(animation.carrySocket));Assert.That(contacts,Is.EqualTo(1));
    Assert.That(Vector3.Distance(crate.transform.position,at),Is.GreaterThan(.001f));Assert.That(Vector3.Distance(crate.transform.position,animation.carrySocket.position),Is.GreaterThan(.001f));
    animation.Cancel();Assert.That(crate.transform.parent,Is.EqualTo(source));Assert.That(Vector3.Distance(crate.transform.position,at),Is.LessThan(.0001f));
    Assert.That(animation.Busy,Is.False);Assert.That(r.session.player.Blocked,Is.False);Assert.That(r.mission.Progress.LoadedCount,Is.Zero);
   }
  }
  [Test]public void AnimatedPlacementCommitsOnceAtPhysicalReleaseAndPausesForModalState()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();var crate=r.mission.crates[0];crate.transform.SetParent(r.mission.playerCarrySocket,false);crate.transform.localPosition=Vector3.zero;
    var animation=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();animation.motor=r.session.player;animation.session=r.session;animation.carrySocket=r.mission.playerCarrySocket;animation.SetHolding(crate);
    int commits=0;Assert.That(animation.BeginPlacement(crate,r.mission.cargoSockets[0],true,()=>commits++),Is.True);
    r.State(CityState.Inventory);SampleMotion(animation,.8f);Assert.That(commits,Is.Zero,"a modal must not commit an unobserved handoff");
    r.State(CityState.Play);SampleMotion(animation,.50f);Assert.That(commits,Is.Zero);Assert.That(crate.transform.parent,Is.EqualTo(animation.carrySocket));
    SampleMotion(animation,.80f);Assert.That(commits,Is.EqualTo(1));Assert.That(crate.transform.parent,Is.EqualTo(r.mission.cargoSockets[0]));
    SampleMotion(animation,.93f);Assert.That(commits,Is.EqualTo(1));SampleMotion(animation,1);Assert.That(animation.Busy,Is.False);Assert.That(r.session.player.Blocked,Is.False);
   }
  }
  [Test]public void CancellingAnInterruptedLiftKeepsModalMovementBlockedAndRestoresEarlierBlockState()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();var animation=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();animation.motor=r.session.player;animation.session=r.session;animation.carrySocket=r.mission.playerCarrySocket;
    animation.BeginPickup(r.mission.crates[0],false);SampleMotion(animation,.5f);
    r.State(CityState.Inventory);r.session.player.Blocked=true;animation.Cancel();
    Assert.That(r.session.player.Blocked,Is.True,"cargo cancellation cannot unblock an open modal");
    Assert.That(r.mission.crates[0].transform.parent,Is.EqualTo(r.mission.sourceSlots[0]));
    r.State(CityState.Play);r.session.player.Blocked=true;animation.BeginPickup(r.mission.crates[1],false);animation.Cancel();
    Assert.That(r.session.player.Blocked,Is.True,"another system's preexisting block survives a cargo action");
   }
  }
  [Test]public void RestoredCityFlagsAndRecoveryReconcileEveryPhysicalCrateAgainstTheLoadedReceipt()
  {
   using(var r=new Rig())
   {
    r.mission.UseDispatch();r.mission.UseCrate(0);r.mission.LoadCarried();r.mission.UseCrate(1);
    Assert.That(r.mission.CarryingCrate,Is.True);
    r.session.RestoreCityVisit(new CityVisitState{flags=new[]{KaraveenCargoProgress.AcceptedFlag,KaraveenCargoProgress.DeliveredFlag(0),KaraveenCargoProgress.LoadedFlag(1),"existing:story"}});
    r.mission.RecoverRun();
    Assert.That(r.mission.CarryingCrate,Is.False);Assert.That(r.mission.DeliveredCount,Is.EqualTo(1));Assert.That(r.mission.LoadedCount,Is.EqualTo(1));
    Assert.That(r.mission.crates[0].transform.parent,Is.EqualTo(r.mission.receiverSlots[0]));
    Assert.That(r.mission.crates[1].transform.parent,Is.EqualTo(r.mission.cargoSockets[1]));
    Assert.That(r.mission.crates[2].transform.parent,Is.EqualTo(r.mission.sourceSlots[2]));
    Assert.That(r.session.HasFlag("existing:story"),Is.True);Assert.That(r.shop.Credits,Is.EqualTo(25));
   }
  }
  static CargoCarryPose ContactRig(Rig r,float forward)
  {
   var pose=r.session.player.gameObject.AddComponent<CargoCarryPose>();pose.alignPalms=false;
   CargoCarryPose.Arm Arm(string name,float x)
   {
    var upper=new GameObject(name+" upper").transform;upper.SetParent(r.root.transform);upper.position=new Vector3(x,1.45f,forward);
    var lower=new GameObject(name+" lower").transform;lower.SetParent(upper);lower.localPosition=Vector3.back*.4f;
    var hand=new GameObject(name+" hand").transform;hand.SetParent(lower);hand.localPosition=Vector3.back*.4f;
    return new CargoCarryPose.Arm{upper=upper,lower=lower,hand=hand,elbowPole=new Vector3(x,1,forward-.3f)};
   }
   pose.left=Arm("left",-.52f);pose.right=Arm("right",.02f);pose.Bind();return pose;
  }
  static void SampleContactPose(CargoCarryPose pose)
  {
   var flags=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
   typeof(CargoCarryPose).GetField("weight",flags).SetValue(pose,1f);
   typeof(CargoCarryPose).GetMethod("ApplyPose",flags).Invoke(pose,new object[]{0f});
  }
  static void AdvanceMotion(CargoPlayerAnimation animation,float seconds)
  {typeof(CargoPlayerAnimation).GetMethod("Advance",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(animation,new object[]{seconds});}
  [Test]public void UnreachableAuthoredContactTimesOutWithoutTakingTheCrateOrChangingItsReceipt()
  {
   using(var r=new Rig())
   {
    var clip=new AnimationClip{legacy=true};
    try
    {
     var pose=ContactRig(r,-10);var motion=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();motion.session=r.session;motion.motor=r.session.player;motion.carrySocket=r.mission.playerCarrySocket;motion.contactPose=pose;motion.pickupLow=clip;
     r.mission.playerAnimation=motion;r.mission.UseDispatch();var crate=r.mission.crates[0];int contacts=0;
     Assert.That(motion.BeginPickup(crate,false,()=>contacts++),Is.True);SampleMotion(motion,.8f);
     Assert.That(motion.ContactWaiting,Is.True);Assert.That(motion.Normalized,Is.EqualTo(motion.pickupContact).Within(.0001f));Assert.That(crate.transform.parent,Is.SameAs(r.mission.sourceSlots[0]));
     SampleContactPose(pose);Assert.That(pose.LeftError,Is.GreaterThan(.08f));AdvanceMotion(motion,1);
     Assert.That(motion.Busy,Is.False);Assert.That(contacts,Is.Zero);Assert.That(crate.transform.parent,Is.SameAs(r.mission.sourceSlots[0]));
     Assert.That(r.mission.Progress.LoadedCount,Is.Zero);Assert.That(r.shop.Credits,Is.EqualTo(25));Assert.That(r.session.player.Blocked,Is.False);
    }
    finally{UnityEngine.Object.DestroyImmediate(clip);}
   }
  }
  [Test]public void AuthoredPlacementWaitsForASolvedDestinationPoseThenCommitsExactlyOnce()
  {
   using(var r=new Rig())
   {
    var clip=new AnimationClip{legacy=true};
    try
    {
     r.mission.UseDispatch();var crate=r.mission.crates[0];crate.transform.SetParent(r.mission.playerCarrySocket,false);crate.transform.localPosition=Vector3.zero;
     var pose=ContactRig(r,-.1f);var motion=r.session.player.gameObject.AddComponent<CargoPlayerAnimation>();motion.session=r.session;motion.motor=r.session.player;motion.carrySocket=r.mission.playerCarrySocket;motion.contactPose=pose;motion.loadBed=clip;int contacts=0;
     motion.SetHolding(crate);Assert.That(motion.BeginPlacement(crate,r.mission.cargoSockets[0],true,()=>contacts++),Is.True);SampleMotion(motion,.9f);
     Assert.That(motion.ContactWaiting,Is.True);Assert.That(contacts,Is.Zero);Assert.That(crate.transform.parent,Is.SameAs(r.mission.playerCarrySocket));
     Assert.That(Vector3.Distance(crate.transform.position,r.mission.cargoSockets[0].position),Is.LessThan(.0001f),"crate physically reaches its destination before release is considered");
     AdvanceMotion(motion,0);Assert.That(contacts,Is.Zero,"stale/default hand error values must not satisfy the gate");
     SampleContactPose(pose);Assert.That(pose.LeftError,Is.LessThan(.08f));Assert.That(pose.RightError,Is.LessThan(.08f));AdvanceMotion(motion,0);
     Assert.That(contacts,Is.EqualTo(1));Assert.That(motion.ContactWaiting,Is.False);Assert.That(crate.transform.parent,Is.SameAs(r.mission.cargoSockets[0]));
     Assert.That(motion.LastContactPoseWeight,Is.GreaterThanOrEqualTo(.98f));Assert.That(motion.LastContactLeftError,Is.LessThanOrEqualTo(.08f));Assert.That(motion.LastContactRightError,Is.LessThanOrEqualTo(.08f));Assert.That(motion.LastContactSampleVersion,Is.GreaterThan(0));
     AdvanceMotion(motion,1);AdvanceMotion(motion,1);Assert.That(contacts,Is.EqualTo(1));Assert.That(motion.Busy,Is.False);
    }
    finally{UnityEngine.Object.DestroyImmediate(clip);}
   }
  }
  static KaraveenMissionVoice DispatchVoice(Rig r,AudioClip clip)
  {
   var voice=r.root.AddComponent<KaraveenMissionVoice>();voice.session=r.session;voice.mission=r.mission;r.mission.voice=voice;
   voice.lines=new[]{"accepted","loaded","arrival","paid","cancel","recover","contact_fail"}.Select(k=>new KaraveenMissionVoice.Line{key=k,text="Dispatch line "+k+" for this freight run.",clip=clip}).ToArray();return voice;
  }
  [Test]public void DispatchVoiceWaitsForItsOwnVisibleCaptionAndCannotPlayThroughAModal()
  {
   using(var r=new Rig())
   {
    var clip=AudioClip.Create("voice gate test",44100,1,44100,false);
    try
    {
     var voice=DispatchVoice(r,clip);r.session.Radio("Unrelated field order instructions.","Ossa",0,"order:existing");
     Assert.That(voice.BeginRun(),Is.True);Assert.That(r.session.RadioLine.Tag,Is.EqualTo("order:existing"));Assert.That(voice.CaptionAllowsPlayback,Is.False);
     r.session.RadioLine.Tick(100,true);Assert.That(voice.CaptionAllowsPlayback,Is.False,"audio cannot start during its caption's lead-in gap");
     r.session.RadioLine.Tick(1,true);Assert.That(voice.CaptionAllowsPlayback,Is.True);
     string tag=r.session.RadioLine.Tag;r.State(CityState.Inventory);Assert.That(voice.CaptionAllowsPlayback,Is.False);Assert.That(r.session.RadioLine.Tag,Is.EqualTo(tag));
     r.State(CityState.Play);Assert.That(voice.CaptionAllowsPlayback,Is.True);
    }
    finally{UnityEngine.Object.DestroyImmediate(clip);}
   }
  }
  [Test]public void DispatchCancellationDropsOnlyOwnPendingInstructionsAndRecoveryIsExplicitAndRateLimited()
  {
   using(var r=new Rig())
   {
    var voice=DispatchVoice(r,null);r.session.Radio("Existing field order.","Ossa",0,"order:existing");r.session.Radio("Other queued instructions.","Ossa",0,"order:next");
    voice.BeginRun();voice.Say("loaded");voice.Say("arrival");Assert.That(voice.Say("cancel"),Is.True);Assert.That(voice.Say("cancel"),Is.False);
    Assert.That(r.session.RadioLine.Tag,Is.EqualTo("order:existing"));var pending=r.session.RadioLine.PendingTags.ToArray();
    Assert.That(pending.Contains("order:next"),Is.True);Assert.That(pending.Count(t=>t.StartsWith(KaraveenMissionVoice.TagPrefix)),Is.EqualTo(1));Assert.That(pending.Single(t=>t.StartsWith(KaraveenMissionVoice.TagPrefix)),Does.Contain(":cancel:"));
    r.mission.RecoverRun();Assert.That(r.session.RadioLine.PendingTags.ToArray(),Is.EqualTo(pending),"ordinary durable-seat recovery and save Apply remain silent");
    r.mission.AnnounceServiceRecovery();Assert.That(r.session.RadioLine.PendingTags.Count(t=>t.Contains(":recover:")),Is.EqualTo(1));Assert.That(voice.Say("recover"),Is.False);
    Assert.That(voice.Say("contact_fail"),Is.True);Assert.That(voice.Say("contact_fail"),Is.False);
   }
  }
  [Test]public void DispatchMissionHooksDoNotReplayAcceptanceOrPaymentWhenAReceiptIsRestored()
  {
   using(var r=new Rig())
   {
    DispatchVoice(r,null);r.mission.UseDispatch();string accepted=r.session.RadioLine.Tag;r.mission.UseDispatch();Assert.That(r.session.RadioLine.Tag,Is.EqualTo(accepted));
    for(int i=0;i<3;i++){r.mission.UseCrate(i);r.mission.LoadCarried();}
    Assert.That(r.session.RadioLine.PendingTags.Count(t=>t.Contains(":loaded:")),Is.EqualTo(1));
    r.mission.vehicleRoot.position=Vector3.forward*10;r.session.player.transform.position=Vector3.forward*10;
    for(int i=0;i<3;i++){r.mission.UseCrate(i);r.mission.UseReceiver();}
    Assert.That(r.mission.Progress.Paid,Is.True);string paid=r.session.RadioLine.Tag;Assert.That(paid,Does.Contain(":paid:"));
    var saved=r.session.CaptureCityVisit();r.session.RestoreCityVisit(saved);r.mission.RecoverRun();r.mission.UseReceiver();r.mission.UseDispatch();
    Assert.That(r.session.RadioLine.Tag,Is.EqualTo(paid));Assert.That(r.session.RadioLine.Pending,Is.Zero);Assert.That(r.shop.Credits,Is.EqualTo(55));
   }
  }
  [Test]public void CargoLateFacingSurvivesConversationCameraComposeAndCancelRestoresPreviousFacing()
  {
   using(var r=new Rig())
   {
    // Rig creates crates under its generic root; accepting establishes their durable source parents.
    r.mission.UseDispatch();Assert.That(r.mission.Progress.Accepted,Is.True);
    var motor=r.session.player;
    var motion=motor.gameObject.AddComponent<CargoPlayerAnimation>();motion.motor=motor;motion.session=r.session;motion.carrySocket=r.mission.playerCarrySocket;
    var camera=r.root.AddComponent<ConversationCamera>();camera.session=r.session;
    var late=typeof(CargoPlayerAnimation).GetMethod("LateUpdate",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
    foreach(bool hadPriorYaw in new[]{true,false})
    {
     float? originalYaw=hadPriorYaw?(float?)137.25f:null;
     motor.TalkYaw=originalYaw;motor.TalkYawSnap=hadPriorYaw;motor.Blocked=false;
     var crate=r.mission.crates[0];var direction=crate.transform.position-motor.transform.position;
     float expectedYaw=Mathf.Atan2(direction.x,direction.z)*Mathf.Rad2Deg;
     Assert.That(motion.BeginPickup(crate,false),Is.True);AdvanceMotion(motion,.1f);
     Assert.That(motor.TalkYaw.HasValue,Is.True);Assert.That(motor.TalkYaw.Value,Is.EqualTo(expectedYaw).Within(.001f));
     // Reproduce real FollowCamera LateUpdate ordering, using its actual conversation composer.
     var position=new Vector3(0,2,-4);var rotation=Quaternion.identity;float fov=60;
     camera.Compose(motor.transform.position,false,ref position,ref rotation,ref fov);
     Assert.That(motor.TalkYaw,Is.Null,"outside dialogue the earlier camera pass clears facing");
     late.Invoke(motion,null);
     Assert.That(motor.TalkYaw.HasValue,Is.True,"cargo LateUpdate must restore work facing for the next motor tick");
     Assert.That(motor.TalkYaw.Value,Is.EqualTo(expectedYaw).Within(.001f));Assert.That(motor.TalkYawSnap,Is.False);
     Assert.That(motor.Blocked,Is.True);Assert.That(motion.Busy,Is.True);
     motion.Cancel();Assert.That(motor.TalkYaw,Is.EqualTo(originalYaw));Assert.That(motor.TalkYawSnap,Is.EqualTo(hadPriorYaw));Assert.That(motor.Blocked,Is.False);
     Assert.That(crate.transform.parent,Is.SameAs(r.mission.sourceSlots[0]));
     camera.Compose(motor.transform.position,false,ref position,ref rotation,ref fov);late.Invoke(motion,null);
     Assert.That(motor.TalkYaw,Is.Null,"cancelled cargo cannot reclaim facing from the ordinary camera");
    }
   }
  }
 }
}
