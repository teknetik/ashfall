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
  [TearDown] public void Clean(){foreach(var g in made)if(g)UnityEngine.Object.DestroyImmediate(g);made.Clear();ResidentRoutine.Active.RemoveAll(r=>!r);}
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
  [Test] public void BlockedDeliveryDoesNotPretendToHaveArrivedOrForgetItsDestination()
  {
   var floor=Make("floor").AddComponent<BoxCollider>();floor.transform.position=new Vector3(0,999.95f,0);floor.size=new Vector3(20,.1f,120);
   var wall=Make("wall").AddComponent<BoxCollider>();wall.transform.position=new Vector3(2,1001,0);wall.size=new Vector3(.2f,2,100);Physics.SyncTransforms();
   var r=Corridor(1.8f);r.RequestDestination(new Vector3(4,1000,0));
   for(int i=0;i<260;i++)r.Step(.05f);
   Assert.That(r.HasRequestedDestination,Is.True);Assert.That(r.AtRequestedDestination,Is.False);
   Assert.That(r.YieldSeconds,Is.GreaterThan(5.9f));Assert.That(r.CompletedJourneys,Is.Zero);
  }
  [Test] public void AuthoredGraphFindsTheOtherSideOfAParkedObstacle()
  {
   var n=Network();var traffic=new List<ResidentNavigation.Obstacle>{new ResidentNavigation.Obstacle(Matrix4x4.identity,new Bounds(new Vector3(2,0,0),new Vector3(2,4,2)))};
   var path=n.Path(0,1,(a,b)=>ResidentNavigation.Clear(n.points[a].position,n.points[b].position,traffic));
   Assert.That(path,Is.EqualTo(new[]{3,2,1}),"The shortest blocked edge must not be selected again.");
   Assert.That(n.Path(0,1),Is.EqualTo(new[]{1}),"The saved graph itself is unchanged.");
  }
  [Test] public void RotatedVehicleFootprintIncludesPedestrianClearance()
  {
   var matrix=Matrix4x4.TRS(new Vector3(10,0,10),Quaternion.Euler(0,90,0),Vector3.one).inverse;
   var obstacle=new ResidentNavigation.Obstacle(matrix,new Bounds(new Vector3(0,0,0),new Vector3(2,4,5)));
   Assert.That(obstacle.Intersects(new Vector3(10,0,7),new Vector3(10,0,13)),Is.True);
   Assert.That(obstacle.Intersects(new Vector3(7,0,7),new Vector3(7,0,13)),Is.False);
  }
  [Test] public void ResidentCanLeavePersonalSpaceAfterAVehicleParksBesideThem()
  {
   var traffic=new List<ResidentNavigation.Obstacle>{new ResidentNavigation.Obstacle(Matrix4x4.identity,new Bounds(Vector3.zero,new Vector3(3,4,5)))};
   var from=new Vector3(1.4f,0,0);var away=new Vector3(2.5f,0,0);
   Assert.That(ResidentNavigation.Clear(from,away,traffic,true),Is.True);
   Assert.That(ResidentNavigation.Clear(away,from,traffic),Is.False,"The same clearance cannot be used to enter the footprint.");
   Assert.That(ResidentNavigation.Clear(from,Vector3.zero,traffic,true),Is.False);
  }
  [TestCase(.05f)]
  [TestCase(.3333333f)]
  public void PedestriansCompleteTheirJourneysAroundAParkedMuleWithoutEnteringItsBody(float dt)
  {
   var points=new List<ResidentNetwork.Point>();int width=9,depth=11;
   for(int z=0;z<depth;z++)for(int x=0;x<width;x++)
   {
    int index=z*width+x;var links=new List<int>();if(x>0)links.Add(index-1);if(x+1<width)links.Add(index+1);if(z>0)links.Add(index-width);if(z+1<depth)links.Add(index+width);
    points.Add(new ResidentNetwork.Point{position=new Vector3(x-4,1000,z-5),zone="yard",destination=true,links=links.ToArray()});
   }
   var network=new ResidentNetwork{points=points.ToArray()};
   var floor=Make("yard floor").AddComponent<BoxCollider>();floor.transform.position=new Vector3(0,999.95f,0);floor.size=new Vector3(20,.1f,20);
   var parked=Make("parked Mule");parked.transform.position=new Vector3(15,1000,0);var box=parked.AddComponent<BoxCollider>();box.center=Vector3.up*.8f;box.size=new Vector3(1.4f,1.6f,3.2f);
   var mule=parked.AddComponent<YardMuleVehicle>();mule.bodyQueryCentre=new Vector3(0,.8f,0);mule.bodyQueryHalfSize=new Vector3(.7f,.8f,1.6f);Invoke(mule,"OnEnable");
   var residents=new List<ResidentRoutine>();
   for(int i=0;i<8;i++)
   {
    var r=Make("passing resident "+i).AddComponent<ResidentRoutine>();r.network=network;r.homeZone="yard";r.identity=1000+i;r.transform.position=new Vector3(i%2==0?-3:3,1000,-4+i);r.speed=1.2f;
    var capsule=r.gameObject.AddComponent<CapsuleCollider>();capsule.isTrigger=true;capsule.radius=r.radius;capsule.height=r.height;capsule.center=Vector3.up*r.height*.5f;
    Invoke(r,"OnEnable");Invoke(r,"Start");r.RequestDestination(new Vector3(i%2==0?3:-3,1000,-4+i));residents.Add(r);
   }
   for(int step=0;step<Mathf.CeilToInt(90/dt);step++)
   {
    if(step==Mathf.CeilToInt(.25f/dt))parked.transform.position=new Vector3(0,1000,0); // Vehicle parks after the routes were chosen.
    Physics.SyncTransforms();
    foreach(var r in residents)
    {
     r.Step(dt);var p=r.transform.position;
     Assert.That(Mathf.Abs(p.x)<.7f+r.radius&&Mathf.Abs(p.z)<1.6f+r.radius,Is.False,"Pedestrian entered the parked body.");
    }
    for(int i=0;i<residents.Count;i++)for(int j=i+1;j<residents.Count;j++)Assert.That(Vector3.Distance(residents[i].transform.position,residents[j].transform.position),Is.GreaterThanOrEqualTo(.5f),"Crowd interpenetration");
   }
   Assert.That(residents.TrueForAll(r=>r.AtRequestedDestination),Is.True,"All eight must pass the vehicle instead of forming a permanent queue. "+Newtonsoft.Json.JsonConvert.SerializeObject(residents.ConvertAll(r=>r.Snapshot())));
   Invoke(mule,"OnDisable");
  }
  [TestCase(20,true)]
  [TestCase(2.5f,false)]
  public void LocalDetourRequiresRealSupportedSpaceBesideTheAuthoredRoute(float floorWidth,bool canPass)
  {
   var floor=Make("road").AddComponent<BoxCollider>();floor.transform.position=new Vector3(0,999.95f,0);floor.size=new Vector3(floorWidth,.1f,20);
   var parked=Make("Mule across the route");parked.transform.position=new Vector3(0,1000,0);
   var box=parked.AddComponent<BoxCollider>();box.center=Vector3.up*.8f;box.size=new Vector3(1.4f,1.6f,3.2f);
   var mule=parked.AddComponent<YardMuleVehicle>();mule.bodyQueryCentre=Vector3.up*.8f;mule.bodyQueryHalfSize=new Vector3(.7f,.8f,1.6f);Invoke(mule,"OnEnable");
   var r=Make("pedestrian").AddComponent<ResidentRoutine>();r.transform.position=new Vector3(0,1000,-5);r.homeZone="road";
   r.network=new ResidentNetwork{points=new[]{
    new ResidentNetwork.Point{position=new Vector3(0,1000,-5),zone="road",links=new[]{1}},
    new ResidentNetwork.Point{position=new Vector3(0,1000,0),zone="road",links=new[]{0,2}},
    new ResidentNetwork.Point{position=new Vector3(0,1000,5),zone="road",links=new[]{1}}}};
   Invoke(r,"Start");Physics.SyncTransforms();r.RequestDestination(new Vector3(0,1000,5));
   for(int i=0;i<900;i++)
   {
    r.Step(.05f);var p=r.transform.position;
    Assert.That(Mathf.Abs(p.x)<.98f&&Mathf.Abs(p.z)<1.88f,Is.False,"Detour must stay outside the body.");
    Assert.That(Mathf.Abs(p.x),Is.LessThan(floorWidth*.5f),"No walking over unsupported space.");
   }
   Assert.That(r.AtRequestedDestination,Is.EqualTo(canPass));Invoke(mule,"OnDisable");
  }
  [Test] public void SupportedLocalDetourBeatsAnAvailableCitySizedGraphLoop()
  {
   var floor=Make("yard paving").AddComponent<BoxCollider>();floor.transform.position=new Vector3(0,999.95f,0);floor.size=new Vector3(80,.1f,80);
   var parked=Make("parked Mule");parked.transform.position=new Vector3(0,1000,0);
   var box=parked.AddComponent<BoxCollider>();box.center=Vector3.up*.8f;box.size=new Vector3(1.4f,1.6f,3.2f);
   var mule=parked.AddComponent<YardMuleVehicle>();mule.bodyQueryCentre=Vector3.up*.8f;mule.bodyQueryHalfSize=new Vector3(.7f,.8f,1.6f);Invoke(mule,"OnEnable");
   var r=Make("local passer").AddComponent<ResidentRoutine>();r.transform.position=new Vector3(-3,1000,0);r.homeZone="yard";
   r.network=new ResidentNetwork{points=new[]{
    new ResidentNetwork.Point{position=new Vector3(-3,1000,0),zone="yard",links=new[]{1,2}},
    new ResidentNetwork.Point{position=new Vector3(3,1000,0),zone="yard",links=new[]{0,3}},
    new ResidentNetwork.Point{position=new Vector3(-3,1000,30),zone="yard",links=new[]{0,3}},
    new ResidentNetwork.Point{position=new Vector3(3,1000,30),zone="yard",links=new[]{1,2}}}};
   Invoke(r,"Start");Physics.SyncTransforms();r.RequestDestination(new Vector3(3,1000,0));
   for(int i=0;i<600;i++)
   {r.Step(.05f);Assert.That(Mathf.Abs(r.transform.position.z),Is.LessThan(5),"A parked car must not send this passer around the 66m graph loop.");}
   Assert.That(r.AtRequestedDestination,Is.True);Assert.That(r.Travelled,Is.LessThan(14));Invoke(mule,"OnDisable");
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
