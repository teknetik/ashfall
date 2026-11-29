using System;
using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
namespace AthenHill.Tests
{
 public sealed class ResidentRoutineTests
 {
  readonly List<GameObject> made=new List<GameObject>();
  GameObject Make(string name){var g=new GameObject(name);made.Add(g);return g;}
  static void Invoke(object o,string method,params object[] args)=>o.GetType().GetMethod(method,BindingFlags.NonPublic|BindingFlags.Instance).Invoke(o,args);
  ResidentNetwork Network()=>new ResidentNetwork{points=new[]{
   new ResidentNetwork.Point{position=new Vector3(0,0,0),zone="court",label="home",destination=true,links=new[]{1,3}},
   new ResidentNetwork.Point{position=new Vector3(4,0,0),zone="court",label="tap",destination=true,links=new[]{0,2}},
   new ResidentNetwork.Point{position=new Vector3(4,0,4),zone="court",label="plants",destination=true,links=new[]{1,3}},
   new ResidentNetwork.Point{position=new Vector3(0,0,4),zone="court",label="shade",destination=true,links=new[]{0,2}},
   new ResidentNetwork.Point{position=new Vector3(100,0,0),zone="other",label="isolated",destination=true,links=new int[0]}}};
  [TearDown] public void Clean(){foreach(var g in made)if(g)UnityEngine.Object.DestroyImmediate(g);made.Clear();}
  [Test] public void PathsStayOnAuthoredEdgesAndRejectDisconnectedDestinations()
  {var n=Network();Assert.That(n.Path(0,2),Has.Count.EqualTo(2));Assert.That(n.Path(0,4),Is.Empty);Assert.That(n.Path(-1,0),Is.Empty);}
  [Test] public void RoutineChoosesDifferentDestinationsAndCompletesJourneys()
  {
   var r=Make("resident").AddComponent<ResidentRoutine>();r.network=Network();r.homeZone="court";r.identity=3;r.pauseSeconds=new Vector2(.2f,.5f);r.speed=2;
   Invoke(r,"Start");var goals=new List<int>();int previous=-1;
   for(int i=0;i<4000;i++){r.Step(.05f);if(r.Goal>=0&&r.Goal!=previous){goals.Add(r.Goal);previous=r.Goal;}}
   Assert.That(r.CompletedJourneys,Is.GreaterThan(8));Assert.That(r.Travelled,Is.GreaterThan(30));
   Assert.That(new HashSet<int>(goals).Count,Is.GreaterThanOrEqualTo(3));
   for(int i=2;i<goals.Count;i++)Assert.That(goals[i],Is.Not.EqualTo(goals[i-2]),"does not shuttle straight back to the previous task");
  }
  [Test] public void ConversationRequiresAnotherPersonAtTheDestination()
  {
   var r=Make("resident").AddComponent<ResidentRoutine>();r.network=Network();r.homeZone="court";r.identity=7;r.pauseSeconds=new Vector2(1,2);
   Invoke(r,"Start");for(int i=0;i<2000;i++){r.Step(.05f);Assert.That(r.Activity,Is.Not.EqualTo("Conversation"));}
  }
  [Test] public void ChildPlayEndsAfterOneActionInsteadOfLoopingForTheWholePause()
  {
   var go=Make("child");var actor=go.AddComponent<ActorAnimation>();var clip=new AnimationClip{legacy=true};
   clip.SetCurve("",typeof(Transform),"localPosition.x",AnimationCurve.Linear(0,0,1,0));actor.talk=clip;
   var r=go.AddComponent<ResidentRoutine>();r.actor=actor;r.network=Network();r.homeZone="court";r.identity=101;r.child=true;r.speed=2;
   r.pauseSeconds=new Vector2(2,3);Invoke(r,"Start");
   for(int i=0;i<20000&&!r.PerformingPlay;i++)r.Step(.05f);
   Assert.That(r.PerformingPlay,Is.True);int actions=r.PlayActions;
   for(int i=0;i<30;i++)r.Step(.05f);
   Assert.That(r.PerformingPlay,Is.False);Assert.That(r.PlayActions,Is.EqualTo(actions));
   UnityEngine.Object.DestroyImmediate(clip);
  }
  [Test] public void ExplicitReturnDestinationHoldsUntilTheWorkerTakesOver()
  {
   var r=Make("resident").AddComponent<ResidentRoutine>();r.network=Network();r.homeZone="court";Invoke(r,"Start");
   Assert.That(r.RequestDestination(new Vector3(4,0,4)),Is.True);
   for(int i=0;i<1000;i++)r.Step(.05f);
   Assert.That(r.AtRequestedDestination,Is.True);Assert.That(Vector3.Distance(r.transform.position,new Vector3(4,0,4)),Is.LessThan(.1f));
  }
  [Test] public void ChildrenDoNotUseTheirPlayClipAsAConversationGesture()
  {
   var go=Make("child");var actor=go.AddComponent<ActorAnimation>();actor.animationSource=go.AddComponent<Animation>();
   var idle=new AnimationClip{legacy=true,name="child_idle"};var play=new AnimationClip{legacy=true,name="child_play"};
   idle.SetCurve("",typeof(Transform),"localPosition.x",AnimationCurve.Linear(0,0,1,0));
   play.SetCurve("",typeof(Transform),"localPosition.x",AnimationCurve.Linear(0,0,1,0));
   actor.idle=idle;actor.talk=play;actor.animationSource.AddClip(idle,idle.name);actor.animationSource.AddClip(play,play.name);
   var r=go.AddComponent<ResidentRoutine>();r.actor=actor;r.network=Network();r.homeZone="court";r.child=true;Invoke(r,"Start");
   var other=Make("friend").AddComponent<ResidentRoutine>();other.network=r.network;other.homeZone="court";other.child=true;Invoke(other,"Start");
   typeof(ResidentRoutine).GetField("partner",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(r,other);
   r.Step(.05f);Assert.That(actor.CurrentClip,Is.EqualTo(idle.name));
   UnityEngine.Object.DestroyImmediate(idle);UnityEngine.Object.DestroyImmediate(play);
  }
  [Test] public void OnePersonWithTwoAnimationControllersCountsOnceAndUsesTheVisualController()
  {
   var root=Make("Warden");root.AddComponent<NpcAgent>();var wrapper=root.AddComponent<ActorAnimation>();
   var model=Make("Visible Warden");model.transform.SetParent(root.transform);var visual=model.AddComponent<ActorAnimation>();
   var people=PopulationTrial.UniquePeople(new[]{wrapper,visual});Assert.That(people.Length,Is.EqualTo(1));Assert.That(people[0],Is.SameAs(visual));
   Assert.That(PopulationTrial.VisualActor(root,model.name),Is.SameAs(visual));
  }
  [Test] public void SavedResidentWithLegacyWrapperUsesOneStableRoutineRoot()
  {
   var root=Make("Ward resident 001");root.AddComponent<ResidentRoutine>();var wrapper=root.AddComponent<ActorAnimation>();
   var model=Make("Visible Warden");model.transform.SetParent(root.transform);var visual=model.AddComponent<ActorAnimation>();
   var people=PopulationTrial.UniquePeople(new[]{wrapper,visual});
   Assert.That(people.Length,Is.EqualTo(1));Assert.That(people[0],Is.SameAs(visual));
   Assert.That(PopulationTrial.PersonRoot(visual),Is.SameAs(root.transform));
  }
  [Test] public void ResidentsUsingOneSavedNetworkReserveDifferentDestinations()
  {
   var asset=new TextAsset(Newtonsoft.Json.JsonConvert.SerializeObject(Network()));
   try
   {
    var first=Make("first saved resident").AddComponent<ResidentRoutine>();first.networkAsset=asset;first.homeZone="court";
    var second=Make("second saved resident").AddComponent<ResidentRoutine>();second.networkAsset=asset;second.homeZone="court";
    Invoke(first,"OnEnable");Invoke(second,"OnEnable");
    try
    {
     Invoke(first,"Start");Invoke(second,"Start");Invoke(first,"ChooseDestination");Invoke(second,"ChooseDestination");
     Assert.That(first.network,Is.SameAs(second.network));Assert.That(first.Goal,Is.GreaterThanOrEqualTo(0));
     Assert.That(second.Goal,Is.GreaterThanOrEqualTo(0));Assert.That(first.Goal,Is.Not.EqualTo(second.Goal));
    }
    finally{Invoke(first,"OnDisable");Invoke(second,"OnDisable");}
   }
   finally{UnityEngine.Object.DestroyImmediate(asset);}
  }
  ResidentRoutine Corridor(float height)
  {
   var r=Make("corridor resident").AddComponent<ResidentRoutine>();r.transform.position=new Vector3(-1,1000,0);r.height=height;
   r.network=new ResidentNetwork{points=new[]{new ResidentNetwork.Point{position=new Vector3(-1,1000,0),zone="court",destination=true,links=new[]{1}},new ResidentNetwork.Point{position=new Vector3(4,1000,0),zone="court",destination=true,links=new[]{0}}}};
   r.homeZone="court";Invoke(r,"Start");return r;
  }
  [Test] public void ChildUsesItsVerifiedHeightUnderAnOverhang()
  {
   var roof=Make("overhang").AddComponent<BoxCollider>();roof.transform.position=new Vector3(2,1001.65f,0);roof.size=new Vector3(4,.2f,2);Physics.SyncTransforms();
   var r=Corridor(1.4f);r.child=true;r.RequestDestination(new Vector3(4,1000,0));
   for(int i=0;i<180;i++)r.Step(.05f);
   Assert.That(Vector3.Distance(r.transform.position,new Vector3(4,1000,0)),Is.LessThan(.1f));Assert.That(r.YieldSeconds,Is.Zero);
  }
  [Test] public void SidesteppingCannotPostponeReplanningForever()
  {
   var floor=Make("floor").AddComponent<BoxCollider>();floor.transform.position=new Vector3(0,999.95f,0);floor.size=new Vector3(20,.1f,120);
   var wall=Make("wall").AddComponent<BoxCollider>();wall.transform.position=new Vector3(2,1001,0);wall.size=new Vector3(.2f,2,100);Physics.SyncTransforms();
   var r=Corridor(1.8f);r.RequestDestination(new Vector3(4,1000,0));
   for(int i=0;i<260&&r.HasRequestedDestination;i++)r.Step(.05f);
   Assert.That(r.HasRequestedDestination,Is.False);Assert.That(r.YieldSeconds,Is.GreaterThan(5.9f));Assert.That(r.CompletedJourneys,Is.Zero);
  }
  [Test] public void ConversationLooksAtItsPartnerAndRestoresTheUsualGazeAfterwards()
  {
   var go=Make("speaker");var actor=go.AddComponent<ActorAnimation>();var look=go.AddComponent<ActorLookAt>();var usual=Make("usual gaze").transform;look.target=usual;
   var r=go.AddComponent<ResidentRoutine>();r.actor=actor;r.network=Network();r.homeZone="court";Invoke(r,"Start");
   var other=Make("partner").AddComponent<ResidentRoutine>();other.network=r.network;other.homeZone="court";Invoke(other,"Start");
   var partner=typeof(ResidentRoutine).GetField("partner",BindingFlags.NonPublic|BindingFlags.Instance);partner.SetValue(r,other);r.Step(.05f);Assert.That(look.target,Is.SameAs(other.transform));
   partner.SetValue(r,null);r.Step(.05f);Assert.That(look.target,Is.SameAs(usual));
  }
  CargoWorkerLoop Worker()
  {
   var g=Make("worker");var w=g.AddComponent<CargoWorkerLoop>();w.carryPose=g.AddComponent<CargoCarryPose>();
   w.carrySocket=Make("socket").transform;w.carrySocket.SetParent(g.transform);w.carrySocket.localPosition=new Vector3(0,1,0);
   w.crate=Make("crate").transform;w.sourceSeat=Make("source").transform;w.destinationSeat=Make("destination").transform;w.destinationSeat.position=Vector3.right;
   w.route=new[]{Make("start").transform,Make("end").transform};w.route[1].position=Vector3.right;
   w.sourcePause=0;w.deliveryInspectionSeconds=.1f;w.reachSeconds=w.liftSeconds=w.placeSeconds=.1f;w.speed=2;
   Invoke(w,"Start");return w;
  }
  [Test] public void DeliveredCrateStaysDeliveredAndWorkerReturnsEmpty()
  {
   var w=Worker();for(int i=0;i<300;i++)Invoke(w,"Tick",.05f);
   Assert.That(w.CompletedPlacements,Is.EqualTo(1));Assert.That(w.Stage,Is.EqualTo(CargoWorkerLoop.WorkStage.AwaitingCargo));
   Assert.That(w.crate.parent,Is.EqualTo(w.destinationSeat));Assert.That(w.Carrying,Is.False);
   Assert.That(Vector3.Distance(w.transform.position,w.route[0].position),Is.LessThan(.06f));
  }
  [Test] public void NewWorkRequiresPhysicalCargoSuppliedToTheSource()
  {
   var w=Worker();for(int i=0;i<300;i++)Invoke(w,"Tick",.05f);
   w.crate.SetParent(w.sourceSeat,false);for(int i=0;i<300;i++)Invoke(w,"Tick",.05f);
   Assert.That(w.CompletedPlacements,Is.EqualTo(2));Assert.That(w.crate.parent,Is.EqualTo(w.destinationSeat));
  }
 }
}
