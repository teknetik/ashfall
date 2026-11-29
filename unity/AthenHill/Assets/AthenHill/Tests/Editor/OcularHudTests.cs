using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 /// The Lattice ocular HUD (24 Nov 2026, art/ashfall_interface_20261124/hud/README.md): the presentation states and
 /// the group rules, the compass arithmetic, the look-at selector and its knowledge gates, the generated falloff
 /// textures, the prompt split, and the #hud subtree of CityHUD.uxml (kept names, construction on a detached tree).
 public class OcularHudTests
 {
  readonly List<GameObject> objects=new List<GameObject>();
  [TearDown]public void TearDown(){foreach(var o in objects)Object.DestroyImmediate(o);objects.Clear();}

  // ---- context states
  static OcularInputs In(bool play=true,bool device=false,bool armed=false,bool hurt=false,bool engaged=false,float vitality=1,bool needEmpty=false,bool scan=false,bool inspect=false,bool ahead=false,bool moving=false)
   =>new OcularInputs{play=play,device=device,armed=armed,hurtRecently=hurt,droidEngaged=engaged,vitality=vitality,lowVitality=.35f,needEmpty=needEmpty,scanTarget=scan,inspectHeld=inspect,targetAhead=ahead,moving=moving};

  [Test]public void ExplorationIsTheDefault()
  {
   Assert.That(OcularContext.Decide(In()),Is.EqualTo(OcularState.Exploration));
   Assert.That(OcularContext.Decide(In(play:false)),Is.EqualTo(OcularState.Exploration),"a window that is not the Anchor is not a state of its own");
  }
  [Test]public void TheAnchorBeatsEverything()
   =>Assert.That(OcularContext.Decide(In(play:false,device:true,armed:true,vitality:.1f,scan:true)),Is.EqualTo(OcularState.Device));
  [Test]public void MedicalOnLowVitalityOrAnEmptyNeedAndAboveCombat()
  {
   Assert.That(OcularContext.Decide(In(vitality:.35f)),Is.EqualTo(OcularState.Medical));
   Assert.That(OcularContext.Decide(In(vitality:.36f)),Is.EqualTo(OcularState.Exploration));
   Assert.That(OcularContext.Decide(In(needEmpty:true)),Is.EqualTo(OcularState.Medical));
   Assert.That(OcularContext.Decide(In(armed:true,vitality:.2f)),Is.EqualTo(OcularState.Medical));
  }
  [Test]public void CombatOnADrawnWeaponARecentHitOrAnEngagedDroid()
  {
   foreach(var i in new[]{In(armed:true),In(hurt:true),In(engaged:true)})Assert.That(OcularContext.Decide(i),Is.EqualTo(OcularState.Combat));
   Assert.That(OcularContext.Decide(In(armed:true,scan:true)),Is.EqualTo(OcularState.Combat),"combat outranks a scan");
  }
  [Test]public void ScanOnASettledTargetOrTheInspectKey()
  {
   Assert.That(OcularContext.Decide(In(scan:true)),Is.EqualTo(OcularState.Scan));
   Assert.That(OcularContext.Decide(In(inspect:true)),Is.EqualTo(OcularState.Scan));
   Assert.That(OcularContext.Decide(In(scan:true,ahead:true,moving:true)),Is.EqualTo(OcularState.Scan),"a scan outranks navigation");
  }
  [Test]public void NavigationNeedsATargetAheadWhileMoving()
  {
   Assert.That(OcularContext.Decide(In(ahead:true,moving:true)),Is.EqualTo(OcularState.Navigation));
   Assert.That(OcularContext.Decide(In(ahead:true)),Is.EqualTo(OcularState.Exploration),"standing still");
   Assert.That(OcularContext.Decide(In(moving:true)),Is.EqualTo(OcularState.Exploration),"nothing tracked ahead");
   Assert.That(OcularContext.Ahead(59),Is.True);Assert.That(OcularContext.Ahead(-61),Is.False);Assert.That(OcularContext.Ahead(359),Is.True,"wraps");
  }
  [Test]public void StateIdsForQa()=>Assert.That(System.Enum.GetValues(typeof(OcularState)).Cast<OcularState>().Select(OcularContext.Id),Is.EqualTo(new[]{"exploration","navigation","scan","combat","medical","device"}));

  // ---- group rules
  static OcularFrame F(OcularState s=OcularState.Exploration,InterfaceMode mode=InterfaceMode.Adaptive,bool lowerThird=false,bool window=false,bool bench=false,bool station=false,bool alt=false,bool armed=false,bool mission=true,bool scan=false,bool returns=false,bool character=true,bool badge=false)
   =>new OcularFrame{mode=mode,state=s,lowerThird=lowerThird,window=window,bench=bench,station=station,altHeld=alt,armed=armed,hasMission=mission,hasScan=scan,hasReturns=returns,hasCharacter=character,levelBadge=badge,survival=true};
  static float T(OcularGroup g,in OcularFrame f,bool awake=false)=>OcularRules.Target(g,f,awake);

  [Test]public void TheLowerThirdHidesEveryGroup()
  {
   foreach(var g in OcularPresentation.Groups)Assert.That(T(g,F(lowerThird:true,mode:InterfaceMode.Full),true),Is.EqualTo(0),g.ToString());
  }
  [Test]public void TheBenchKeepsOnlyTheMissionsOneLine()
  {
   // the steps and the checklist would run past the rectangle the bench's sight contract leaves (AssemblyHud.Covered)
   foreach(var g in OcularPresentation.Groups)
    Assert.That(T(g,F(bench:true,window:true),true),Is.EqualTo(g==OcularGroup.Mission?1:0),g.ToString());
   Assert.That(T(OcularGroup.Mission,F(bench:true,window:true,mission:false),true),Is.EqualTo(0));
  }
  [Test]public void QuietExplorationShowsFrameCompassHotbarAndTheOneLineMission()
  {
   var f=F();
   foreach(var g in new[]{OcularGroup.Frame,OcularGroup.Compass,OcularGroup.Hotbar,OcularGroup.Mission,OcularGroup.World})Assert.That(T(g,f),Is.EqualTo(1),g.ToString());
   foreach(var g in new[]{OcularGroup.Mark,OcularGroup.Status,OcularGroup.Level,OcularGroup.Needs,OcularGroup.Weapon,OcularGroup.Scan,OcularGroup.Returns,OcularGroup.Actions,OcularGroup.CompassDetail})Assert.That(T(g,f),Is.EqualTo(0),g.ToString());
   foreach(var g in new[]{OcularGroup.Status,OcularGroup.Level,OcularGroup.Needs,OcularGroup.CompassDetail})Assert.That(T(g,f,awake:true),Is.EqualTo(1),"woken: "+g);
   Assert.That(T(OcularGroup.Mark,f,awake:true),Is.EqualTo(0),"Ashfall logo retired from HUD");
   Assert.That(T(OcularGroup.Returns,F(returns:true),awake:true),Is.EqualTo(1));
   Assert.That(T(OcularGroup.Mission,F(mission:false)),Is.EqualTo(0),"no tracked mission, no line");
  }
  [Test]public void TheHeadingAndPlaceWakeOnAPlaceChangeAndStayUpInNavigation()
  {
   Assert.That(OcularRules.Wakes(OcularGroup.CompassDetail),Is.True);
   Assert.That(T(OcularGroup.CompassDetail,F(OcularState.Navigation)),Is.EqualTo(1),"bearing and place are emphasised in Navigation");
   Assert.That(T(OcularGroup.CompassDetail,F(OcularState.Combat),true),Is.EqualTo(0));
   Assert.That(T(OcularGroup.CompassDetail,F(mode:InterfaceMode.Full)),Is.EqualTo(1));
  }
  [Test]public void FullModeShowsEverythingThatHasSomethingToShow()
  {
   var f=F(mode:InterfaceMode.Full);
   foreach(var g in new[]{OcularGroup.Status,OcularGroup.Level,OcularGroup.Needs,OcularGroup.MissionDetail,OcularGroup.Mission,OcularGroup.CompassDetail})Assert.That(T(g,f),Is.EqualTo(1),g.ToString());
   Assert.That(T(OcularGroup.Mark,f),Is.EqualTo(0),"Ashfall logo retired from HUD");
   Assert.That(T(OcularGroup.Mission,F(mode:InterfaceMode.Full,mission:false)),Is.EqualTo(1),"Full keeps the line that says how to track a mission");
   Assert.That(T(OcularGroup.MissionDetail,F(mode:InterfaceMode.Full,mission:false)),Is.EqualTo(0),"but no frame or steps round it");
   Assert.That(T(OcularGroup.Weapon,f),Is.EqualTo(0),"no weapon drawn");Assert.That(T(OcularGroup.Weapon,F(mode:InterfaceMode.Full,armed:true)),Is.EqualTo(1));
   Assert.That(T(OcularGroup.Scan,f),Is.EqualTo(0),"nothing under the gaze");Assert.That(T(OcularGroup.Scan,F(mode:InterfaceMode.Full,scan:true)),Is.EqualTo(1));
   Assert.That(T(OcularGroup.Returns,f),Is.EqualTo(0),"no sensor returns");
   Assert.That(T(OcularGroup.Actions,f),Is.EqualTo(0),"the Left Alt buttons are not drawn in quiet play");
   Assert.That(T(OcularGroup.Level,F(mode:InterfaceMode.Full,character:false)),Is.EqualTo(0));
  }
  [Test]public void CombatRecedesTheQuietGroupsAndShowsTheWeapon()
  {
   var f=F(OcularState.Combat,armed:true,returns:true);
   Assert.That(T(OcularGroup.Mission,f,true),Is.EqualTo(OcularRules.Recede));
   foreach(var g in new[]{OcularGroup.MissionDetail,OcularGroup.Mark,OcularGroup.Status,OcularGroup.Level})Assert.That(T(g,f,true),Is.EqualTo(0),g.ToString());
   foreach(var g in new[]{OcularGroup.Weapon,OcularGroup.Needs,OcularGroup.Returns,OcularGroup.Vitals})Assert.That(T(g,f),Is.EqualTo(1),g.ToString());
   // review-2 hud-15: Full mode never shows a faded block in Combat: the one line, whole
   var full=F(OcularState.Combat,mode:InterfaceMode.Full,armed:true);
   Assert.That(T(OcularGroup.Mission,full),Is.EqualTo(1));Assert.That(T(OcularGroup.MissionDetail,full),Is.EqualTo(0));
  }
  [Test]public void TheFeedHoldsBackWhatIsOnScreenAndCountsRepeats()
  {
   Assert.That(CommsRules.Repeats("Warden Ossa: Past this wall, what you carry is what you can lose.","Past this wall, what you carry is what you can lose."));
   Assert.That(CommsRules.Repeats("Map: Relay knoll marked on your map · M","Relay knoll marked on your map · M"));
   Assert.That(CommsRules.Repeats("Lattice: REMOTE NODE DETECTED",null),Is.False);Assert.That(CommsRules.Repeats("Dev: Ok","Ok"),Is.False,"too short to match");
   Assert.That(CommsRules.Counted("Dev: Weapon condition restored.",4),Is.EqualTo("Dev: Weapon condition restored.  ×4"));
   Assert.That(CommsRules.Counted("Once",1),Is.EqualTo("Once"));
  }
  [Test]public void TheFrameLensAndPlatesFollowTheirBlocks()
  {
   // one continuous lens down each side: nearest the edge at mid-height, clear of the mission block's left edge (64)
   Assert.That(OcularFrameLines.LensOuter(540),Is.EqualTo(OcularFrameLines.LensEdge).Within(1e-4f));
   Assert.That(OcularFrameLines.LensInner(150),Is.LessThan(64));
   Assert.That(OcularFrameLines.LensOuter(OcularFrameLines.LeftLensTop),Is.GreaterThan(OcularFrameLines.LensOuter(400)));
   // the needs plate runs outside its block's left edge and over its top, wherever the block is (Larger Text widens it)
   var panel=new Rect(0,0,1920,1080);var pts=new Vector2[8];
   var wide=Rect.MinMaxRect(1462,860,1862,1056);
   int n=OcularFrameLines.NeedsPlate(wide,panel,pts);
   for(int i=1;i<n;i++)Assert.That(pts[i].x<wide.xMin||pts[i].y<wide.yMin||pts[i].y>wide.yMax,"plate point "+i+" "+pts[i]+" stays off the rows");
   n=OcularFrameLines.LevelPlate(Rect.MinMaxRect(76,990,496,1054),panel,pts);
   Assert.That(pts[3].y,Is.LessThan(990),"the level plate's end rises over its block");
   Assert.That(pts[1].x,Is.GreaterThan(496));
  }
  [Test]public void EnemyBarsNeverOverlapAndKeepOffTheBlocks()
  {
   // review-2 hud-1: two gunners side by side printed "MODERATEMODERATE THREAT"; a bar lay on the compass and the hotbar
   var size=new Vector2(128,43);var placed=new List<Rect>();var blocks=new List<Rect>{Rect.MinMaxRect(64,150,404,400),Rect.MinMaxRect(600,108,1320,170)};
   foreach(var head in new[]{new Vector2(560,40),new Vector2(524,42),new Vector2(540,60),new Vector2(1000,1000),new Vector2(300,300)})
   {
    var r=CombatHud.PlaceBar(head,size,placed,blocks,1920);
    foreach(var o in placed)Assert.That(r.Overlaps(o),Is.False,r+" overlaps "+o);
    Assert.That(r.yMin,Is.GreaterThanOrEqualTo(CombatHud.MarkTop-.01f));Assert.That(r.yMax,Is.LessThanOrEqualTo(CombatHud.MarkBottom+.01f));
    placed.Add(r);
   }
   Assert.That(placed[4].xMin,Is.GreaterThanOrEqualTo(404),"a bar over the mission block slides off it toward the middle");
   Assert.That(placed[0].yMin,Is.GreaterThanOrEqualTo(170),"a bar under the radio caption's box, not on it");
  }
  [Test]public void TheSoftBackingAndTheEdgeBandHaveNoHardEdge()
  {
   Assert.That(OcularTextures.SoftAlpha(OcularTextures.SoftFeather,OcularTextures.SoftFeather),Is.EqualTo(1).Within(1e-4f));
   Assert.That(OcularTextures.SoftAlpha(0,30),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularTextures.SoftAlpha(4,30),Is.LessThan(OcularTextures.SoftAlpha(12,30)));
   Assert.That(OcularTextures.EdgeBandAlpha(0),Is.EqualTo(1).Within(1e-4f));
   Assert.That(OcularTextures.EdgeBandAlpha(OcularTextures.EdgeBand),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularTextures.EdgeBandAlpha(100),Is.LessThan(.1f),"the red keeps to the edge (review-2 hud-24)");
   Assert.That(OcularTextures.LozengeAlpha(1),Is.GreaterThan(OcularTextures.LozengeAlpha(0)));
  }
  [Test]public void MedicalKeepsTheNeedsUp()
  {
   Assert.That(T(OcularGroup.Needs,F(OcularState.Medical)),Is.EqualTo(1));
   Assert.That(T(OcularGroup.MissionDetail,F(OcularState.Medical)),Is.EqualTo(0));
  }
  [Test]public void TheDeviceKeepsTheHudToTheEdges()
  {
   var f=F(OcularState.Device,armed:true,scan:true,returns:true);
   foreach(var g in new[]{OcularGroup.Status,OcularGroup.Level,OcularGroup.Needs,OcularGroup.MissionDetail,OcularGroup.Compass,OcularGroup.Hotbar})Assert.That(T(g,f),Is.EqualTo(1),g.ToString());
   Assert.That(T(OcularGroup.Mark,f),Is.EqualTo(0));
   // the heading and place under the tape go: they reach the workspace's top edge (CONTENT-v2 HD7)
   foreach(var g in new[]{OcularGroup.World,OcularGroup.Weapon,OcularGroup.Scan,OcularGroup.Returns,OcularGroup.KeyHints,OcularGroup.Actions,OcularGroup.CompassDetail})Assert.That(T(g,f),Is.EqualTo(0),g.ToString());
  }
  [Test]public void LeftAltDrawsTheButtonsInPlayOnly()
  {
   Assert.That(T(OcularGroup.Actions,F(alt:true)),Is.EqualTo(1));
   Assert.That(T(OcularGroup.Actions,F(alt:true,window:true)),Is.EqualTo(0));
  }
  [Test]public void TheSixLegacyPanelsTimeTheirGroups()
  {
   var map=new Dictionary<OcularGroup,HudPanel>{{OcularGroup.Vitals,HudPanel.Identity},{OcularGroup.MissionDetail,HudPanel.FieldNotes},{OcularGroup.Comms,HudPanel.Log},{OcularGroup.KeyHints,HudPanel.KeyHints},{OcularGroup.Hotbar,HudPanel.Hotbar},{OcularGroup.Compass,HudPanel.Compass}};
   foreach(var g in OcularPresentation.Groups)
   {
    bool has=OcularRules.Panel(g,out var panel);
    Assert.That(has,Is.EqualTo(map.ContainsKey(g)),g.ToString());
    if(has)Assert.That(panel,Is.EqualTo(map[g]),g.ToString());
    Assert.That(has&&OcularRules.Wakes(g),Is.False,"a group is timed once: "+g);
   }
  }

  // ---- presentation timing
  static float Run(OcularPresentation p,OcularFrame f,float t0,float t1){float t=t0;while(t<t1-1e-5f){t=Mathf.Min(t1,t+.05f);p.Step(f,t,.05f);}return t;}
  [Test]public void GroupsFadeInWakeForTheQuietTimeAndFadeOut()
  {
   var p=new OcularPresentation{quietSeconds=5,fadeInSeconds=.2f,fadeOutSeconds=.5f};
   var f=F();
   float t=Run(p,f,0,1);
   Assert.That(p.Alpha(OcularGroup.Compass),Is.EqualTo(1));Assert.That(p.Alpha(OcularGroup.Status),Is.EqualTo(0));
   p.Wake(OcularGroup.Status,t);t=Run(p,f,t,t+.1f);
   Assert.That(p.Alpha(OcularGroup.Status),Is.GreaterThan(0).And.LessThan(1),"part way in");
   t=Run(p,f,t,t+4.5f);Assert.That(p.Alpha(OcularGroup.Status),Is.EqualTo(1));
   t=Run(p,f,t,t+1);Assert.That(p.Alpha(OcularGroup.Status),Is.EqualTo(0),"quiet again");
  }
  [Test]public void AWindowOrLeftAltHoldsTheWakingGroups()
  {
   var p=new OcularPresentation{quietSeconds=5};
   float t=Run(p,F(),0,8);
   t=Run(p,F(alt:true),t,t+10);
   Assert.That(p.Alpha(OcularGroup.Status),Is.EqualTo(1));Assert.That(p.Alpha(OcularGroup.Actions),Is.EqualTo(1));
   t=Run(p,F(),t,t+4);Assert.That(p.Alpha(OcularGroup.Status),Is.EqualTo(1),"the quiet time counts from the release");
   Assert.That(p.Alpha(OcularGroup.Actions),Is.EqualTo(0),"the buttons go with the key");
  }
  [Test]public void ReducedMotionCuts()
  {
   var p=new OcularPresentation();
   var f=F();f.reducedMotion=true;
   p.Wake(OcularGroup.Needs,0);p.Step(f,0,.016f);
   Assert.That(p.Alpha(OcularGroup.Needs),Is.EqualTo(1),"in at once");
   p.Step(f,10,.016f);
   Assert.That(p.Alpha(OcularGroup.Needs),Is.EqualTo(0),"out at once");
  }

  // ---- compass
  [Test]public void BearingsRunClockwiseFromNorth()
  {
   Assert.That(OcularCompass.Bearing(0,1),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularCompass.Bearing(1,0),Is.EqualTo(90).Within(1e-4f));
   Assert.That(OcularCompass.Bearing(0,-1),Is.EqualTo(180).Within(1e-4f));
   Assert.That(OcularCompass.Bearing(-1,0),Is.EqualTo(270).Within(1e-4f));
   Assert.That(OcularCompass.Delta(350,10),Is.EqualTo(20).Within(1e-4f),"wraps through north");
   Assert.That(OcularCompass.Delta(10,350),Is.EqualTo(-20).Within(1e-4f));
  }
  [Test]public void TheTapeIsTwoAndAHalfPixelsPerDegree()
  {
   Assert.That(OcularCompass.PixelsPerDegree,Is.EqualTo(2.5f));
   Assert.That(OcularCompass.HalfSpan(640),Is.EqualTo(128));
   Assert.That(OcularCompass.X(0,640),Is.EqualTo(320));Assert.That(OcularCompass.X(-10,640),Is.EqualTo(295));
   Assert.That(OcularCompass.RulerPosition(315),Is.EqualTo(21),"NW is tick 21");
  }
  [Test]public void MarkersWaitInsideTheEndsOfTheTape()
  {
   float x=OcularCompass.MarkerX(40,640,out bool off);Assert.That(off,Is.False);Assert.That(x,Is.EqualTo(420));
   x=OcularCompass.MarkerX(170,640,out off);Assert.That(off,Is.True);Assert.That(x,Is.EqualTo(640-OcularCompass.EdgeInset).Within(1e-3f));
   x=OcularCompass.MarkerX(-170,640,out off);Assert.That(off,Is.True);Assert.That(x,Is.EqualTo(OcularCompass.EdgeInset).Within(1e-3f));
  }
  [Test]public void HeadingLabelsAndDistances()
  {
   Assert.That(OcularCompass.HeadingText(314.2f),Is.EqualTo("314°"));
   Assert.That(OcularCompass.HeadingText(359.7f),Is.EqualTo("000°"));
   Assert.That(OcularCompass.HeadingText(-5),Is.EqualTo("355°"));
   Assert.That(OcularCompass.TickLabel(0),Is.EqualTo("N"));Assert.That(OcularCompass.TickLabel(21),Is.EqualTo("NW"));
   Assert.That(OcularCompass.TickLabel(-3),Is.EqualTo("NW"));Assert.That(OcularCompass.TickLabel(1),Is.Null);
   Assert.That(OcularCompass.Cardinal(100),Is.EqualTo("E"));
   Assert.That(OcularCompass.Distance(42.4f),Is.EqualTo("42 m"));Assert.That(OcularCompass.Distance(1500),Is.EqualTo("1.5 km"));
  }
  [Test]public void EqualDistanceKeysWriteTheSameText()
  {
   // callers format a distance only when its key moves, so a key must change exactly when the text does
   for(float m=0;m<3000;m+=7.3f)
   {
    float n=m+.37f;
    Assert.That(OcularCompass.DistanceKey(m)==OcularCompass.DistanceKey(n),Is.EqualTo(OcularCompass.Distance(m)==OcularCompass.Distance(n)),m.ToString());
   }
   Assert.That(OcularCompass.DistanceKey(-1),Is.EqualTo(-1));Assert.That(OcularCompass.Distance(1549),Is.EqualTo("1.5 km"));
  }

  // ---- look-at selector
  static FocusCandidate C(object t,float x,float y,float radius=.01f,float depth=10,float distance=10)
   =>new FocusCandidate{target=t,viewport=new Vector2(x,y),depth=depth,distance=distance,radius=radius};
  [Test]public void TheWindowIsRoundTheMiddleOfTheView()
  {
   Assert.That(OcularFocusMath.InWindow(C("a",.5f,.5f),16/9f),Is.True);
   Assert.That(OcularFocusMath.InWindow(C("a",.5f,.64f),16/9f),Is.False,"0.14 above the centre");
   Assert.That(OcularFocusMath.InWindow(C("a",.56f,.5f),16/9f),Is.True,"0.06 across is 0.107 of the height at 16:9");
   Assert.That(OcularFocusMath.InWindow(C("a",.57f,.5f),16/9f),Is.False);
   Assert.That(OcularFocusMath.InWindow(C("a",.5f,.5f,depth:-1),16/9f),Is.False,"behind the camera");
   Assert.That(OcularFocusMath.InWindow(C("a",.5f,.64f,radius:.06f),16/9f),Is.True,"a large body widens the window");
  }
  [Test]public void TheNearestToTheCentreWinsAndBigBodiesBreakNearTies()
  {
   var list=new List<FocusCandidate>{C("far",.55f,.5f),C("near",.51f,.5f),C("out",.9f,.9f)};
   Assert.That(OcularFocusMath.Pick(list,16/9f),Is.EqualTo(1));
   list=new List<FocusCandidate>{C("small",.505f,.5f,.005f),C("large",.515f,.5f,.08f)};
   Assert.That(list[OcularFocusMath.Pick(list,16/9f)].target,Is.EqualTo("large"));
   Assert.That(OcularFocusMath.Pick(new List<FocusCandidate>{C("out",.9f,.9f)},16/9f),Is.EqualTo(-1));
   Assert.That(OcularFocusMath.ApparentRadius(.5f,10,60),Is.EqualTo(.5f/(20*Mathf.Tan(30*Mathf.Deg2Rad))).Within(1e-5f));
  }
  [Test]public void TheGazeSettlesAfterTheDwellAndLetsGoAfterTheHold()
  {
   var s=new OcularFocusSelector{dwell=.2f,hold=.6f};
   Assert.That(s.Step("a",0),Is.False);Assert.That(s.Current,Is.Null,"not yet");
   Assert.That(s.Step("a",.25f),Is.True);Assert.That(s.Current,Is.EqualTo("a"));
   s.Step(null,.4f);Assert.That(s.Current,Is.EqualTo("a"),"a flicker keeps the card");
   s.Step(null,.9f);Assert.That(s.Current,Is.Null,"let go after the hold");
   s.Step("a",1);s.Step("a",1.3f);s.Step("b",1.4f);Assert.That(s.Current,Is.EqualTo("a"),"b has to dwell first");
   s.Step("b",1.65f);Assert.That(s.Current,Is.EqualTo("b"));
  }

  // ---- knowledge gates
  static DroidFacts Gunner=>new DroidFacts{name="Feral gunner droid",kind=DroidKind.Walker,ranged=true,engaged=true,level=2,tier=ThreatTier.Danger,state=DroidState.Firing,hasWeakPoint=true,weakLabel="optic",weakMultiplier=1.5f};
  static string Rows(ScanCard c)=>string.Join("|",c.rows.Select(r=>r.label+"="+r.value));
  [Test]public void WithoutThreatAnalysisADroidIsAnUnresolvedContact()
  {
   var c=new ScanCard();OcularKnowledge.Droid(c,Gunner,false,true);
   Assert.That(c.title,Is.EqualTo("Unresolved contact"));
   Assert.That(c.title+c.subtitle+Rows(c),Does.Not.Contain("gunner").IgnoreCase.And.Not.Contain("LEVEL").And.Not.Contain("optic"));
   Assert.That(Rows(c),Is.EqualTo("STATUS=Hostile"));
  }
  [Test]public void ThreatAnalysisNamesTheDroidAndTheWeakPointNeedsAFieldScan()
  {
   var c=new ScanCard();OcularKnowledge.Droid(c,Gunner,true,false);
   Assert.That(c.title,Is.EqualTo("Feral gunner droid"));Assert.That(c.subtitle,Is.EqualTo("Walker machine · ranged"));
   Assert.That(Rows(c),Is.EqualTo("LEVEL=2|THREAT=High|STATUS=Firing"));
   OcularKnowledge.Droid(c,Gunner,true,true);
   Assert.That(Rows(c),Does.EndWith("WEAK POINT=optic ×1.5"));
   var hound=Gunner;hound.organic=true;hound.ranged=false;hound.name="Cinder hound";
   OcularKnowledge.Droid(c,hound,true,true);
   Assert.That(c.subtitle,Is.EqualTo("Organic · melee"),"hounds are not walker machines");
   Assert.That(Rows(c),Does.Not.Contain("WEAK POINT"),"organics are never field-scanned");
   Assert.That(OcularKnowledge.ScanKey(DroidKind.Hover),Is.EqualTo("scan:hover"));
  }
  [Test]public void AColonistsNameIsPublicMeetingRevealsTheRoleAndServicesComeFromTheDialogue()
  {
   // review-2 hud-10: the prompt already says "Talk to Mira"; meeting her reveals the role and the services
   var c=new ScanCard();
   OcularKnowledge.Colonist(c,"Mira","Basic General",false,true,new[]{"Supplies"});
   Assert.That(c.title,Is.EqualTo("Mira"));Assert.That(c.subtitle,Is.EqualTo("City visit · not yet met"));Assert.That(c.rows,Is.Empty,"no role or services before meeting");
   OcularKnowledge.Colonist(c,"Pell","Tally clerk",false,false,null);
   Assert.That(c.subtitle,Is.EqualTo("Not yet met"));Assert.That(c.subtitle,Does.Not.Contain("Tally"));
   var shop=new ShopProfile{supplies=true,parts=true,salvage=false,magazines=false};
   var services=OcularKnowledge.Services(shop,true,false,false);
   Assert.That(services,Is.EqualTo(new[]{"Supplies","Parts"}));
   Assert.That(OcularKnowledge.Services(shop,false,true,true),Is.EqualTo(new[]{"Workbench","Housing"}),"no counter offered now: no counter services");
   OcularKnowledge.Colonist(c,"Mira","Basic General",true,false,services);
   Assert.That(c.title,Is.EqualTo("Mira"));Assert.That(c.subtitle,Is.EqualTo("Basic General"));Assert.That(Rows(c),Is.EqualTo("SERVICES=Supplies · Parts"));
  }
  [Test]public void ACacheReturnNeverNamesItsContents()
  {
   // contents only after the cache has been opened (ARCHITECTURE 4.4): not even how many stacks lie there
   var c=new ScanCard();OcularKnowledge.Cache(c,ItemRarity.Rare);
   Assert.That(Rows(c),Is.EqualTo("SIGNATURE=Rare"));Assert.That(c.subtitle,Is.EqualTo("Contents unread"));
   OcularKnowledge.Salvage(c,"Roadside scrap",false,130);
   Assert.That(Rows(c),Is.EqualTo("STATE=Picked clean · 3 min"));
  }
  [Test]public void ThreatWordsAreNotColourAlone()
  {
   Assert.That(OcularKnowledge.ThreatWord(ThreatTier.Easy),Is.EqualTo("Low"));Assert.That(OcularKnowledge.ThreatWord(ThreatTier.Normal),Is.EqualTo("Moderate"));Assert.That(OcularKnowledge.ThreatWord(ThreatTier.Danger),Is.EqualTo("High"));
  }

  // ---- falloff and prompt
  [Test]public void TheCornerFalloffHasNoEdgeAndIsStrongerByDay()
  {
   Assert.That(OcularTextures.CornerAlpha(0,0),Is.EqualTo(1).Within(1e-4f));
   Assert.That(OcularTextures.CornerAlpha(1,0),Is.EqualTo(0).Within(1e-4f));Assert.That(OcularTextures.CornerAlpha(.8f,.8f),Is.EqualTo(0).Within(1e-4f));
   float last=2;for(float d=0;d<=1;d+=.05f){float a=OcularTextures.CornerAlpha(d*.7071f,d*.7071f);Assert.That(a,Is.LessThanOrEqualTo(last+1e-5f));last=a;}
   Assert.That(OcularTextures.EdgeAlpha(.5f,.5f),Is.EqualTo(0));Assert.That(OcularTextures.EdgeAlpha(0,.5f),Is.EqualTo(1).Within(1e-4f));
   Assert.That(OcularTextures.CornerOpacity(1),Is.EqualTo(AshfallTokens.Alpha.VignetteDay).Within(1e-5f));Assert.That(OcularTextures.CornerOpacity(0),Is.EqualTo(AshfallTokens.Alpha.VignetteNight).Within(1e-5f));
   Assert.That(OcularTextures.CornerOpacity(1),Is.GreaterThan(OcularTextures.CornerOpacity(0)),"stronger by day than at night");
  }
  [Test]public void ThePromptSplitsIntoAKeyCapAndItsWords()
  {
   OcularHud.SplitPrompt("E · Talk to Mira",out var key,out var words);Assert.That((key,words),Is.EqualTo(("E","Talk to Mira")));
   OcularHud.SplitPrompt("Hold E · Cut the boiler (2.4 kg)",out key,out words);Assert.That((key,words),Is.EqualTo(("E","Hold · Cut the boiler (2.4 kg)")),"a held key");
   // no key named, no key cap: nothing acts on these prompts
   OcularHud.SplitPrompt("Picked clean · more scrap in 2 min",out key,out words);Assert.That((key,words),Is.EqualTo(((string)null,"Picked clean · more scrap in 2 min")));
   OcularHud.SplitPrompt("Searching the heap… hold still",out key,out words);Assert.That(key,Is.Null);
   OcularHud.SplitPrompt("Boiler · stripped",out key,out words);Assert.That(key,Is.Null,"a short one-word title is not a key");
   OcularHud.SplitPrompt("Esc · Leave",out key,out words);Assert.That(key,Is.EqualTo("Esc"));
   OcularHud.SplitPrompt("",out key,out words);Assert.That(words,Is.EqualTo(""));Assert.That(key,Is.Null);
   Assert.That(OcularHud.IsKeyToken("G"),Is.True);Assert.That(OcularHud.IsKeyToken("e"),Is.False);Assert.That(OcularHud.IsKeyToken("Pump"),Is.False);
  }

  // ---- the mission's instruction and checklist
  [Test]public void AFieldOrderChecklistBecomesRowsWithTheirCounts()
  {
   // the shape FieldOrderTests pins for order 1's gather stage, rich-text tags included
   string objective="Collect for the Stabilised Pistol Grip:\n<color=#8C877A>• Scavenger's Broken Pistol 1/1</color>\n• Any servo 0/1\n• Scrap Alloy 0/2";
   var lines=new List<MissionLine>();
   string first=OcularMissionText.Split(objective,lines,out int more);
   Assert.That(first,Is.EqualTo("Collect for the Stabilised Pistol Grip:"));
   Assert.That(more,Is.EqualTo(0));
   Assert.That(lines.Select(l=>l.text),Is.EqualTo(new[]{"Scavenger's Broken Pistol 1/1","Any servo 0/1","Scrap Alloy 0/2"}));
   Assert.That(lines.Select(l=>l.done),Is.EqualTo(new[]{true,false,false}));
   Assert.That(lines.All(l=>l.counted));
  }
  [Test]public void ALongChecklistKeepsItsLastRowForTheRest()
  {
   var lines=new List<MissionLine>();
   OcularMissionText.Split("Gather:\n• A 0/1\n• B 0/1\n• C 0/1\n• D 0/1\n• E 0/1\n• F 0/1",lines,out int more);
   Assert.That(lines.Count,Is.EqualTo(OcularMissionText.MaxLines-1));Assert.That(more,Is.EqualTo(3),"D, E and F");
   OcularMissionText.Split("Gather:\n• A 0/1\n• B 0/1\n• C 0/1\n• D 0/1",lines,out more);
   Assert.That(lines.Count,Is.EqualTo(4));Assert.That(more,Is.EqualTo(0),"exactly four fit");
   Assert.That(OcularMissionText.Split("Talk to Brann at Salvage.",lines,out more),Is.EqualTo("Talk to Brann at Salvage."));Assert.That(lines,Is.Empty);
   Assert.That(OcularMissionText.Split(null,lines,out more),Is.EqualTo(""));
  }
  [Test]public void CountsAndTagsAreReadAsTheGameWritesThem()
  {
   Assert.That(OcularMissionText.Done("Scrap Alloy 2/2",out bool counted),Is.True);Assert.That(counted);
   Assert.That(OcularMissionText.Done("Scrap Alloy 3 / 2",out counted),Is.True,"over-collected");
   Assert.That(OcularMissionText.Done("Scrap Alloy 1/2",out counted),Is.False);Assert.That(counted);
   Assert.That(OcularMissionText.Done("Meet Ossa at the gate",out counted),Is.False);Assert.That(counted,Is.False);
   Assert.That(OcularMissionText.Done("Either/or",out counted),Is.False);Assert.That(counted,Is.False);
   Assert.That(OcularMissionText.StripTags("<color=#8C877A>Done 1/1</color>"),Is.EqualTo("Done 1/1"));
   Assert.That(OcularMissionText.StripTags("<b>Space</b> fires"),Is.EqualTo("Space fires"));
   Assert.That(OcularMissionText.StripTags("range < 30 m"),Is.EqualTo("range < 30 m"),"a bare angle bracket stays");
  }

  // ---- the frame lines on narrow panels
  [Test]public void TheHotbarBaseStopsShortOfTheCornerPlatesOnANarrowPanel()
  {
   Assert.That(OcularFrameLines.BottomSqueeze(new Rect(0,0,1920,1080)),Is.EqualTo(1),"16:9 is drawn as authored");
   Assert.That(OcularFrameLines.BottomSqueeze(new Rect(0,0,2230,929)),Is.EqualTo(1),"wider panels too");
   var narrow=new Rect(0,0,1663,1080);   // 1440 x 1080
   float k=OcularFrameLines.BottomSqueeze(narrow);
   Assert.That(k,Is.LessThan(1));
   float rightEnd=narrow.center.x+OcularFrameLines.HotbarBaseHalf*k;
   float plate=OcularFrameLines.Place(new Vector2(OcularFrameLines.RightPlateStart,1063),EdgeAnchor.BottomRight,narrow).x;
   Assert.That(rightEnd,Is.LessThanOrEqualTo(plate-OcularFrameLines.PlateGap+.01f),"the base run ends before the needs plate outline");
  }

  // ---- the #hud subtree
  static VisualElement Clone()=>AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
  [Test]public void TheHudSubtreeKeepsTheNamesCodeTestsAndToolsLookUp()
  {
   var root=Clone();var hud=root.Q("hud");
   Assert.That(hud,Is.Not.Null);Assert.That(hud.ClassListContains("ocular"));
   foreach(var n in new[]{"identity","compass","compass-track","objective-box","top-actions","chat","notice","radio","nametags","bark-caption","quickbar","hotbar","key-hints","xp-row","xp-level","xp-value","level-up-badge","survival-row","food-label","water-label"})
    Assert.That(hud.Q(n),Is.Not.Null,n);
   for(int i=1;i<=10;i++)Assert.That(hud.Q<Button>("slot"+i),Is.Not.Null,"slot"+i);
   foreach(var n in new[]{"interaction","inventory-button","notes-button","pause-button","hint-pause"})Assert.That(hud.Q<Button>(n),Is.Not.Null,n);
   foreach(var n in new[]{"objective-title","objective","progress","credits","radio-text","radio-speaker","bark-speaker","bark-text","notice-text"})Assert.That(hud.Q<Label>(n),Is.Not.Null,n);
   Assert.That(hud.Q<Button>("notes-button").tooltip,Is.EqualTo("Open journal · J"));
  }
  [Test]public void TheHudDrawsNoPlates()
  {
   var hud=Clone().Q("hud");
   var plated=hud.Query<VisualElement>(className:"panel").ToList().Select(e=>e.name).ToArray();
   Assert.That(plated,Is.Empty,"the old .panel chrome (a filled box with a border) is not used under #hud");
   foreach(var n in new[]{"oc-frame-lines","oc-gauge-left","oc-gauge-right","oc-mark","oc-status","oc-needs","oc-weapon","oc-scan","oc-returns","oc-scan-brackets","oc-vitality-meter","oc-nano-meter","oc-heat-row","oc-dose-row","oc-world","oc-corner-tl","oc-edge-warning"})
    Assert.That(hud.Q(n),Is.Not.Null,n);
   Assert.That(hud.Q("oc-wordmark"),Is.Null,"Ashfall logo lives on the start menu, not the HUD");
   Assert.That(hud.Q(className:"oc-vitals-figure"),Is.Null,"vitals use icons only, no person figure");
   // A UXML inline style reaches the element's style only once it is in a panel, so the markup is read instead.
   var uxml=System.IO.File.ReadAllText("Assets/AthenHill/UI/CityHUD.uxml");
   Assert.That(System.Text.RegularExpressions.Regex.IsMatch(uxml,"name=\"oc-heat-row\"[^>]*style=\"display: none;\""),"heat shows only in the Berms");
  }
  [Test]public void TheRightColumnStacksTheScanCardReturnsAndNotice()
  {
   var hud=Clone().Q("hud");
   var column=hud.Q("oc-right");
   Assert.That(column,Is.Not.Null);
   Assert.That(column.Children().Select(e=>e.name),Is.EqualTo(new[]{"oc-scan","oc-returns","notice"}),"in this order, so none covers another");
   Assert.That(hud.Q("oc-mission-lines"),Is.Not.Null,"the checklist rows under the instruction");
   foreach(var frame in hud.Query<CutFrame>().ToList())
    Assert.That(frame.Fill==null||!frame.Fill.StartsWith("#"),Is.True,"fills are kit backings, never hex: "+frame.Fill);
  }
  [Test]public void TheOcularHudConstructsAndFillsTheMissionOnADetachedTree()
  {
   var root=Clone();
   var go=new GameObject("ocular hud test");go.SetActive(false);objects.Add(go);
   var session=go.AddComponent<GameSession>();
   var hud=new OcularHud(root,session,()=>null,()=>null,null,null);
   hud.RefreshMission(null);
   Assert.That(root.Q<Label>("objective").text,Is.EqualTo("No mission tracked. Press J to open your journal."));
   Assert.That(root.Q<Label>("objective-title").text,Is.Empty);
   Assert.That(hud.ObjectiveText,Is.EqualTo("No mission tracked. Press J to open your journal."),"the whole instruction CityHud compares to wake the detail");
   Assert.That(root.Q("oc-mission-lines").childCount,Is.Zero);
   hud.Tick(new OcularTick{mode=InterfaceMode.Adaptive,bootStage=-1});   // no panel: returns before touching anything
   foreach(var g in OcularPresentation.Groups)Assert.That(hud.presentation.Alpha(g),Is.Zero,"nothing stepped without a panel: "+g);
   // an inline value never written reads back as Null (or Undefined): either way, no opacity was applied
   var k=root.Q("compass").style.opacity.keyword;
   Assert.That(k==StyleKeyword.Null||k==StyleKeyword.Undefined,"nothing applied without a panel: "+k);
   Assert.That(root.Q("compass-labels").childCount,Is.EqualTo(8),"eight cardinal letters on the tape");
  }
  [Test]public void TheConceptMatchHelpersBehave()
  {
   // a target at arm's length is not "0 m"; the side band is dark at the edge and clear across it; a hotbar cell is named
   // only when another cell shows the same picture (CONTENT-v2 H4)
   Assert.That(OcularCompass.Distance(.3f),Is.EqualTo("< 1 m"));Assert.That(OcularCompass.Distance(.6f),Is.EqualTo("1 m"));
   Assert.That(OcularTextures.SideAlpha(0,.5f),Is.EqualTo(1).Within(1e-4f));Assert.That(OcularTextures.SideAlpha(1,.5f),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularTextures.SideAlpha(0,0),Is.LessThan(OcularTextures.SideAlpha(0,.5f)),"softer at the top and bottom");
   var icons=new string[HotbarModel.Slots+1];icons[3]="medkit-icon";icons[4]="medkit-icon";icons[5]="cell-icon";
   Assert.That(HotbarView.SharesPicture(icons,3));Assert.That(HotbarView.SharesPicture(icons,5),Is.False);Assert.That(HotbarView.SharesPicture(icons,6),Is.False);
  }
  [Test]public void AHotbarCellShowsItsKeyItsPictureAndForWeaponsItsKind()
  {
   var b=new Button();
   HotbarView.FillOcular(b,10,"medkit-icon","Medkit",false);
   Assert.That(b.Q<Label>(className:"oc-slot-key").text,Is.EqualTo("0"));
   Assert.That(b.Q(className:"oc-slot-art").ClassListContains("medkit-icon"));
   // a Bandage shares the medkit's picture and every program shares one: the name tells them apart in play
   Assert.That(b.Q<Label>(className:"oc-slot-name").text,Is.EqualTo("MEDKIT"));Assert.That(b.ClassListContains("oc-slot--named"));
   HotbarView.FillOcular(b,4,"medkit-icon","Bandage",false);Assert.That(b.Q<Label>(className:"oc-slot-name").text,Is.EqualTo("BANDAGE"));
   HotbarView.FillOcular(b,6,"sentinel-optic-icon","Decoy",false);Assert.That(b.Q<Label>(className:"oc-slot-name").text,Is.EqualTo("DECOY"));
   Assert.That(b.Q<CutFrame>(className:"oc-slot-frame").Fill,Is.EqualTo(HotbarView.CellFill),"a kit backing, not a hand-written hex");
   Assert.That(b.Q<CutFrame>(className:"oc-slot-frame"),Is.Not.Null);
   HotbarView.FillOcular(b,1,"rifle-slot-icon","Rifle",false);
   Assert.That(b.ClassListContains("oc-slot--weapon"));Assert.That(b.Q<Label>(className:"oc-slot-name").text,Is.EqualTo("RIFLE"));
   HotbarView.FillOcular(b,5,null,null,true);
   Assert.That(b.ClassListContains("empty-slot"));Assert.That(b.Q(className:"oc-slot-art"),Is.Null);
  }

  // ---- a3-hud (25 Nov 2026)
  [Test]public void ANametagSlidesOffASideBlockOrIsLeftOut()
  {
   var mission=new Rect(64,150,340,200);var radio=new Rect(600,108,720,60);
   var blocks=new List<Rect>{mission,radio};
   // over the mission block's right part: slides right, clear of it, by less than the most a tag may slide
   var tag=new Rect(300,250,140,40);
   Assert.That(OcularHud.PlaceTag(ref tag,blocks,null,960,OcularHud.MaxTagSlide),Is.True);
   Assert.That(tag.x,Is.EqualTo(mission.xMax+OcularHud.TagGap).Within(1e-3f));Assert.That(tag.Overlaps(mission),Is.False);
   // deep inside it (a colonist behind the block on screen): too far to slide, so it is not drawn
   var deep=new Rect(70,250,140,40);
   Assert.That(OcularHud.PlaceTag(ref deep,blocks,null,960,100),Is.False);
   // on a block across the middle (the radio caption): not drawn
   var mid=new Rect(900,120,140,40);
   Assert.That(OcularHud.PlaceTag(ref mid,blocks,null,960,OcularHud.MaxTagSlide),Is.False);
   // clear of everything: stays; on a tag placed before it: not drawn
   var free=new Rect(1000,500,140,40);
   Assert.That(OcularHud.PlaceTag(ref free,blocks,null,960,OcularHud.MaxTagSlide),Is.True);Assert.That(free.x,Is.EqualTo(1000));
   var second=new Rect(1020,510,140,40);
   Assert.That(OcularHud.PlaceTag(ref second,blocks,new List<Rect>{free},960,OcularHud.MaxTagSlide),Is.False);
  }
  [Test]public void DeveloperLinesNeverReachTheFeedAndTheRifleSpeaksTheGamesWords()
  {
   Assert.That(CommsRules.Developer("Dev: survival food 85 water 85"));Assert.That(CommsRules.Developer("Ward: Welcome back to Ward."),Is.False);
   Assert.That(CommsRules.Repeats("Lattice: REMOTE NODE DETECTED · LEGACY NETWORK RESPONSE · IDENTITY CONFLICT","LEGACY NETWORK RESPONSE"));
   Assert.That(CombatHud.AmmoTag(RifleAmmoKind.AP,18),Is.EqualTo("AP 18"));
   Assert.That(CombatHud.AmmoTag(RifleAmmoKind.Standard,0),Is.EqualTo("STANDARD"));
   foreach(var s in new[]{CombatHud.AmmoTag(RifleAmmoKind.Standard,0),CombatHud.AmmoHint(RifleAmmoKind.Standard,0),CombatHud.AmmoHint(RifleAmmoKind.EMP,4)})
    Assert.That(s,Does.Not.Contain("fallback").And.Not.Contain("none").And.Not.Contain("(0"),s);
   Assert.That(CombatHud.AmmoHint(RifleAmmoKind.EMP,4),Is.EqualTo("Ammo · EMP Rounds 4"));
  }
  [Test]public void RedIsForWhatIsCriticalNowAndTheScanCardCarriesAStillKey()
  {
   Assert.That(OcularKnowledge.ThreatTone(ThreatTier.Danger,true),Is.EqualTo(ScanTone.Danger));
   Assert.That(OcularKnowledge.ThreatTone(ThreatTier.Danger,false),Is.EqualTo(ScanTone.Warn),"a high threat that has not noticed the colonist is amber");
   var card=new ScanCard();
   OcularKnowledge.Droid(card,Gunner,true,false);
   foreach(var r in card.rows)if(r.label=="STATUS")Assert.That(r.tone,Is.EqualTo(ScanTone.Warn),"engaged reads amber, the word says it");
   Assert.That(card.still,Is.EqualTo("droid_feral_gunner_droid"));
   OcularKnowledge.Droid(card,Gunner,false,false);
   Assert.That(card.still,Is.Null,"an unresolved contact keeps the icon");
   OcularKnowledge.Colonist(card,"Mira","Shopkeeper",true,false,null,"mira");
   Assert.That(card.still,Is.EqualTo("npc_mira"));
   Assert.That(OcularStills.ColonistKey("npc_mira"),Is.EqualTo("npc_mira"),"the definition ids already start with npc_");
   Assert.That(OcularStills.Slug("  Feral  gunner—droid 2 "),Is.EqualTo("feral_gunner_droid_2"));
   Assert.That(OcularStills.Load(null),Is.Null);Assert.That(OcularStills.Load("npc_nobody_at_all"),Is.Null);
  }
  [Test]public void TheLensBandSwellsTowardTheMiddleAndKeepsOutOfTheMissionBlock()
  {
   float mid=OcularFrameLines.LensInner(540)-OcularFrameLines.LensOuter(540),end=OcularFrameLines.LensInner(OcularFrameLines.LeftLensTop)-OcularFrameLines.LensOuter(OcularFrameLines.LeftLensTop);
   Assert.That(mid,Is.InRange(8,14),"delicate secondary optical echo inside the visor curve");
   Assert.That(end,Is.LessThan(mid));
   Assert.That(OcularFrameLines.LensInner(150),Is.LessThan(56),"clear of the mission and vitals column (left 56)");
  }

  // ---- a4 hud-talk (25 Nov 2026)
  [Test]public void StationScreensKeepOnlyTheLensFrame()
  {
   foreach(var g in OcularPresentation.Groups)
    Assert.That(T(g,F(station:true,window:true,mode:InterfaceMode.Full),true),Is.EqualTo(g==OcularGroup.Frame?1:0),g.ToString());
  }
  [Test]public void DeveloperNoticesNeverReachTheNoticePlate()
  {
   var log=new List<string>{"Ward: Welcome back.","Dev: survival food 20 water 18"};
   Assert.That(CommsRules.DeveloperNotice("survival food 20 water 18",log),Is.True);
   Assert.That(CommsRules.DeveloperNotice("survival food 20 water 18",null),Is.True);
   Assert.That(CommsRules.DeveloperNotice("Dev: Weapon condition restored.",null),Is.True);
   Assert.That(CommsRules.DeveloperNotice("Ration pack eaten.",log),Is.False);
   Assert.That(CommsRules.DeveloperNotice("Not enough credits.",log),Is.False);
  }
  [Test]public void NametagsStayClearOfTheSideLensBands()
  {
   var blocks=new List<Rect>();
   OcularHud.AddLensBlocks(blocks,1920,1080);
   Assert.That(blocks.Count,Is.EqualTo(2));
   var rightTag=new Rect(1800,520,120,38);
   Assert.That(OcularHud.PlaceTag(ref rightTag,blocks,null,960,OcularHud.MaxTagSlide),Is.True);
   Assert.That(rightTag.xMax,Is.LessThanOrEqualTo(1920-OcularHud.LensExclusion-OcularHud.TagGap+.01f),"slid left of right lens band");
   var leftTag=new Rect(20,520,120,38);
   Assert.That(OcularHud.PlaceTag(ref leftTag,blocks,null,960,OcularHud.MaxTagSlide),Is.True);
   Assert.That(leftTag.xMin,Is.GreaterThanOrEqualTo(OcularHud.LensExclusion+OcularHud.TagGap-.01f),"slid right of left lens band");
  }
  [Test]public void ConversationAndBarkFalloffCurvesHaveNoHardEdge()
  {
   Assert.That(OcularTextures.ConversationFalloffAlpha(0,.52f),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularTextures.ConversationFalloffAlpha(.5f,.52f),Is.EqualTo(.72f).Within(1e-4f));
   Assert.That(OcularTextures.ConversationFalloffAlpha(.25f,.52f),Is.GreaterThan(0).And.LessThan(.72f));
   Assert.That(OcularTextures.BarkFalloffAlpha(0,.5f),Is.EqualTo(0).Within(1e-4f));
   Assert.That(OcularTextures.BarkFalloffAlpha(.5f,.5f),Is.EqualTo(.72f).Within(1e-4f));
   Assert.That(OcularTextures.ConversationBandAlpha(0),Is.GreaterThan(OcularTextures.ConversationBandAlpha(.7f)));
   Assert.That(OcularTextures.ConversationBandAlpha(1),Is.EqualTo(0).Within(1e-4f));
   float ua=OcularTextures.UnityAlpha(new Color32(10,13,18,255),.72f);
   Assert.That(ua,Is.GreaterThan(.72f).And.LessThan(1f),"linear-light dark fill needs higher alpha than sRGB");
  }
  [Test]public void UnifiedBarkPauseAndConversationElementsExistInUxml()
  {
   var root=Clone();
   foreach(var n in new[]{"bark-caption","bark-falloff","bark-plate","bark-head","bark-chevron-left","bark-speaker","bark-chevron-right","bark-text","pause-shade","cv-falloff","cv-sep","cv-voice","cv-hints","sys-hints","pause-commands","pause-keys"})
    Assert.That(root.Q(n),Is.Not.Null,n);
   Assert.That(root.Q("pause-panel").Q(className:"controls-copy"),Is.Not.Null,"kept for GateNamesTests");
  }
  [Test]public void JournalFooterOmitsTrackWhenPinnedCompletedOrOnNotes()
  {
   Assert.That(CityHud.JournalFooter((QuestJournal)null,null,true),Is.EqualTo("Wheel · Scroll     J / Esc · Close"));
   Assert.That(CityHud.JournalFooter((QuestJournal)null,null,false),Is.EqualTo("↑↓ · Mission     J / Esc · Close"));
   var active1=new Mission{id="q1",title="One",status=MissionStatus.Active};
   var active2=new Mission{id="q2",title="Two",status=MissionStatus.Active};
   var done=new Mission{id="q3",title="Three",status=MissionStatus.Complete};
   Assert.That(CityHud.JournalFooter(active1,"q1",true,false),Does.Not.Contain("T · Track"),"already pinned");
   Assert.That(CityHud.JournalFooter(active1,"q1",false,false),Does.Contain("T · Track"),"auto-tracked can still be pinned");
   Assert.That(CityHud.JournalFooter(active2,"q1",true,false),Does.Contain("T · Track"),"unpinned active mission");
   Assert.That(CityHud.JournalFooter(done,"q1",true,false),Does.Not.Contain("T · Track"),"completed mission");
  }
 }
}
