using System.Linq;
using NUnit.Framework;
using UnityEngine;

namespace AthenHill.Tests
{
 public class LatticeWristVisualTests
 {
  [Test] public void WristProcessorImportsWithSeparateHousingAndAdjustableStrap()
  {
   var asset=Resources.Load<GameObject>("Lattice/WristProcessor");
   Assert.That(asset,Is.Not.Null);
   var meshes=asset.GetComponentsInChildren<MeshFilter>(true);
   Assert.That(meshes.Count(m=>m.sharedMesh!=null),Is.GreaterThanOrEqualTo(2));
   var model=asset.GetComponentsInChildren<Transform>(true);
   Assert.That(model.Any(t=>t.name=="Wrist strap"),Is.True);
   Assert.That(model.Any(t=>t.name=="Controller housing"),Is.True);
   Assert.That(asset.GetComponentsInChildren<Collider>(true),Is.Empty);
  }

  // 24 Nov 2026 (Anchor rig): the 0.65 s glance became a held pose driven by AnchorController.Raise01.
  static float Run(ref AnchorTimeline line,AnchorTuning t,bool open,bool armFree,float seconds,bool reduced=false)
  {
   const float dt=1f/120;
   for(float s=0;s<seconds-1e-5f;s+=dt)line.Step(open,armFree,reduced,dt,t);
   return line.Raise01;
  }

  [Test] public void ArmRisesAndStaysUpWhileAnApplicationIsOpen()
  {
   var t=new AnchorTuning();var line=new AnchorTimeline();
   Assert.That(Run(ref line,t,true,true,.11f),Is.InRange(.35f,.65f),"half way through the 0.22 s raise");
   Assert.That(Run(ref line,t,true,true,.12f),Is.EqualTo(1).Within(1e-4f),"raised at 0.22 s");
   Assert.That(Run(ref line,t,true,true,5),Is.EqualTo(1),"held for as long as the application is open");
   Assert.That(line.Phase,Is.EqualTo(AnchorPhase.Open));
  }

  [Test] public void ArmLowersWhenTheStateLeavesThePersonalApplications()
  {
   var t=new AnchorTuning();var line=new AnchorTimeline();
   Run(ref line,t,true,true,1);
   Assert.That(Run(ref line,t,false,true,.09f),Is.InRange(.2f,.8f),"lowering");
   Assert.That(line.Phase,Is.EqualTo(AnchorPhase.Retracting));
   Assert.That(Run(ref line,t,false,true,.1f),Is.Zero,"down within 0.18 s");
   Assert.That(line.Phase,Is.EqualTo(AnchorPhase.Stowed));
  }

  [Test] public void ArmWaitsForTheWeaponAndTheWorkspaceWaitsForTheArm()
  {
   // 24 Nov 2026 (anchor-composition): the projection grows out of the device, so the controller holds it
   // (AnchorTimeline.ProjectionFree) until the arm is projectAfterRaise up (0.01 since 25 Nov: started up); with a drawn
   // weapon that is after the weapon has lowered.
   var t=new AnchorTuning();var line=new AnchorTimeline();
   const float dt=1f/120;
   for(float s=0;s<.3f;s+=dt)line.Step(true,false,AnchorTimeline.ProjectionFree(true,line.Raise01,false,t.projectAfterRaise),false,dt,t);
   Assert.That(line.Raise01,Is.Zero,"the drawn weapon lowers first");
   Assert.That(line.Unfold01,Is.Zero,"the workspace waits for the arm");
   for(float s=0;s<.6f;s+=dt)line.Step(true,true,AnchorTimeline.ProjectionFree(true,line.Raise01,false,t.projectAfterRaise),false,dt,t);
   Assert.That(line.Raise01,Is.EqualTo(1).Within(1e-4f));
   Assert.That(line.Unfold01,Is.EqualTo(1).Within(1e-4f),"open 0.6 s after the weapon has lowered");
  }

  // ---------------------------------------------------------------- anchor-composition (SHOT.md 3)
  static readonly Vector3 Forearm=new Vector3(.951f,0,.309f);

  [Test] public void DorsalUpTurnsTheBackOfTheWristTowardLensUpByTheAngleGiven()
  {
   var wrist=new Vector3(.068f,-.116f,.412f);
   var toEye=-wrist;
   var facing=Vector3.ProjectOnPlane(toEye,Forearm);
   var up=Vector3.ProjectOnPlane(Vector3.up,Forearm);
   Assert.That(Vector3.Angle(LatticeWristVisuals.DorsalTarget(toEye,Vector3.up,Forearm,0),facing),Is.LessThan(.01f),"0: facing the eye");
   var turned=LatticeWristVisuals.DorsalTarget(toEye,Vector3.up,Forearm,20);
   Assert.That(Vector3.Angle(turned,facing),Is.EqualTo(20).Within(.05f),"turned by the angle given");
   Assert.That(Vector3.Angle(turned,up),Is.EqualTo(Vector3.Angle(facing,up)-20).Within(.05f),"toward lens up");
   Assert.That(Mathf.Abs(Vector3.Dot(turned.normalized,Forearm.normalized)),Is.LessThan(1e-4f),"about the forearm");
   var far=LatticeWristVisuals.DorsalTarget(toEye,Vector3.up,Forearm,170);
   Assert.That(Vector3.Angle(far,up),Is.LessThan(.05f),"never past lens up");
  }

  [Test] public void HandBendLowersTheKnuckles()
  {
   var dorsal=new Vector3(.245f,.608f,-.755f).normalized;
   var knuckles=Vector3.ProjectOnPlane(Forearm,dorsal).normalized;
   foreach(float degrees in new[]{20f,8f,-15f})
   {
    float s=LatticeWristVisuals.HandBendSense(dorsal,knuckles,Vector3.up,degrees);
    var bent=Quaternion.AngleAxis(s*degrees,dorsal)*knuckles;
    Assert.That(bent.y,Is.LessThan(knuckles.y),"knuckles lower in lens y ("+degrees+")");
   }
  }

  // ---------------------------------------------------------------- match-reference shot (SHOT-v2 3.3): the hand
  [Test] public void HandTurnFlexesDeviatesAndRollsInTheForearmFrame()
  {
   var along=new Vector3(.946f,.109f,.306f).normalized;
   var dorsal=Vector3.ProjectOnPlane(new Vector3(.29f,.66f,-.69f),along).normalized;
   var radial=Vector3.Cross(dorsal,along).normalized;
   // Pitch +10: flexion, the hand's axis turned 10 degrees toward the palm (away from the back of the wrist).
   var flexed=LatticeWristVisuals.HandTurn(along,dorsal,radial,10,0,0)*along;
   Assert.That(Vector3.Angle(flexed,along),Is.EqualTo(10).Within(.05f));
   Assert.That(Vector3.Dot(flexed,dorsal),Is.LessThan(0),"toward the palm");
   Assert.That(Mathf.Abs(Vector3.Dot(flexed,radial)),Is.LessThan(1e-4f),"no deviation");
   // Yaw -3: ulnar, away from the thumb.
   var ulnar=LatticeWristVisuals.HandTurn(along,dorsal,radial,0,-3,0)*along;
   Assert.That(Vector3.Angle(ulnar,along),Is.EqualTo(3).Within(.05f));
   Assert.That(Vector3.Dot(ulnar,radial),Is.LessThan(0),"away from the thumb");
   // Roll keeps the hand's axis and turns its back toward the thumb side.
   var q=LatticeWristVisuals.HandTurn(along,dorsal,radial,0,0,12);
   Assert.That(Vector3.Angle(q*along,along),Is.LessThan(.05f));
   Assert.That(Vector3.Dot(q*dorsal,radial),Is.GreaterThan(0));
   Assert.That(LatticeWristVisuals.HandTurn(along,dorsal,radial,0,0,0),Is.EqualTo(Quaternion.identity));
  }

  [Test] public void HandFrameTakesTheThumbSideFromTheThumb()
  {
   var fore=new GameObject("fore test").transform;
   var hand=new GameObject("hand test").transform;
   try
   {
    hand.SetParent(fore,false);
    hand.localPosition=new Vector3(0,.27f,0);
    Assert.That(LatticeWristVisuals.HandFrame(fore,hand,hand.position+fore.right*.03f,out var along,out var dorsal,out var radial),Is.True);
    Assert.That(Mathf.Abs(Vector3.Dot(along,dorsal)),Is.LessThan(1e-4f));
    Assert.That(Vector3.Dot(radial,fore.right),Is.GreaterThan(0),"toward the thumb");
    LatticeWristVisuals.HandFrame(fore,hand,hand.position-fore.right*.03f,out _,out _,out var other);
    Assert.That(Vector3.Dot(other,fore.right),Is.LessThan(0),"the other side when the thumb is there");
   }
   finally{Object.DestroyImmediate(fore.gameObject);}
  }

  [Test] public void HandAndFingerDefaultsAreTheShotsRelaxedOpenHand()
  {
   var t=new AnchorTuning();
   Assert.That(t.fingerCurls.x,Is.LessThan(t.fingerCurls.y),"the index curls least");
   Assert.That(t.fingerCurls.z,Is.LessThan(t.fingerCurls.w),"the little finger most");
   // The whole curl of the most curled finger, over its three joints (task a3-shot: the split is fingerJointShares).
   var shares=t.fingerJointShares;
   Assert.That(t.fingerCurls.w*(shares.x+shares.y+shares.z),Is.LessThan(120),"no fingertip curled into the palm");
   Assert.That(shares.x,Is.GreaterThanOrEqualTo(shares.z),"bent more at the knuckles than at the last joint: hanging, not a fist");
   Assert.That(t.fingerRestStraight,Is.True,"curled from straight fingers, not the pistol grip");
   // review-2 finding 1 (25 Nov 2026): 1 laid the fingers parallel and drove their meshes into one mitten; some spread
   // keeps them reading as fingers. task a3-shot: concept 3's fingers lie side by side with a little spread, so the lower
   // bound went from 0.2 to 0 (default 0.1).
   Assert.That(t.fingersTogether,Is.InRange(0f,.8f),"fingers together but not fused");
   // task a3-shot (25 Nov 2026): concept 3's wrist is a little extended (the back of the hand rises from the wrist) and
   // its fingers hang from the knuckles; the range was 0 to +15 (SHOT-v2 3.3) and is now -25 (the rig's anatomical limit
   // of extension) to +15. That the hand stays below the device is the native check's T13, not a pitch range.
   Assert.That(t.handPitch,Is.InRange(-25f,15f),"within the wrist's natural range (no hyperextension)");
   Assert.That(t.handYaw+t.handBend,Is.InRange(-10f,5f),"deviation within the natural range");
   // The roll's range went from +-30 to -45..30 (25 Nov 2026): -36 shows the back of the hand up and the fingers hanging.
   Assert.That(t.handRoll,Is.InRange(-45f,30f),"roll within its range");
   // task a3-shot: concept 3's thumb lies out on the near side under the fingers, its nail toward the eye; adduction 40
   // with opposition toward the palm put it behind the hand. The range was 15 to 60 and is now 0 to 60, with the
   // opposition turned toward the back of the hand.
   Assert.That(t.thumbAdduct,Is.InRange(0f,60f),"the thumb forward of the hand, not folded across the palm");
   Assert.That(t.thumbOppose,Is.LessThanOrEqualTo(0f),"the thumb on the near side, not tucked under the palm");
   Assert.That(t.forearmRollLimit,Is.LessThanOrEqualTo(45),"most of the turn at the shoulder, not twisted into the elbow (finding 7)");
   Assert.That(t.TrySet("fingerCurls",new[]{1f,2f,3f,4f},out _),Is.True);
   Assert.That(t.fingerCurls,Is.EqualTo(new Vector4(1,2,3,4)));
   Assert.That(t.TrySet("fingerCurls",new[]{1f,2f,3f},out _),Is.False,"four numbers");
  }

  [Test] public void FitLiftIsWhatTheArmourFitDoesToTheLightEdge()
  {
   var t=new AnchorTuning();
   var edge=new Vector3(.0292f,.0173f,0);
   Assert.That(LatticeWristVisuals.FitLift(t,0,edge).magnitude,Is.LessThan(1e-6f),"bare: no lift");
   var fore=new GameObject("forearm test").transform;
   var device=new GameObject("device test").transform;
   try
   {
    device.SetParent(fore,false);
    foreach(int fit in new[]{1,2})
    {
     LatticeWristVisuals.MountAnchor(device,t,0);
     var bare=fore.InverseTransformPoint(device.TransformPoint(edge));
     LatticeWristVisuals.MountAnchor(device,t,fit);
     var fitted=fore.InverseTransformPoint(device.TransformPoint(edge));
     Assert.That(Vector3.Distance(fitted-bare,LatticeWristVisuals.FitLift(t,fit,edge)),Is.LessThan(1e-5f),"fit "+fit);
    }
    // Arm guards lift the light edge on the rim by about a centimetre: the held arm drops by that much.
    Assert.That(LatticeWristVisuals.FitLift(t,2,edge).magnitude,Is.InRange(.008f,.016f));
   }
   finally{Object.DestroyImmediate(fore.gameObject);}
  }

  [Test] public void BeamEdgeIsTheHigherOfTheTwoRimPoints()
  {
   var device=new GameObject("device test").transform;
   try
   {
    var edge=new Vector3(.0197f,.0123f,0);
    device.rotation=Quaternion.Euler(0,0,90);   // device +X is world up
    Assert.That(LatticeWristVisuals.HigherRimPoint(device,edge,Vector3.up).x,Is.GreaterThan(0));
    device.rotation=Quaternion.Euler(0,0,-90);  // device -X is world up
    Assert.That(LatticeWristVisuals.HigherRimPoint(device,edge,Vector3.up).x,Is.LessThan(0));
    device.rotation=Quaternion.Euler(0,0,-90);
    device.localScale=new Vector3(-1,1,1);      // mirrored X (glTFast): still the higher one
    Assert.That(device.TransformPoint(LatticeWristVisuals.HigherRimPoint(device,edge,Vector3.up)).y,Is.GreaterThan(0));
    Assert.That(LatticeWristVisuals.HigherRimPoint(device,edge,Vector3.up).y,Is.EqualTo(edge.y));
   }
   finally{Object.DestroyImmediate(device.gameObject);}
  }

  [Test] public void ReducedMotionCutsTheRaiseAndTheLowering()
  {
   var t=new AnchorTuning();var line=new AnchorTimeline();
   Assert.That(Run(ref line,t,true,true,1f/120,true),Is.EqualTo(1));
   Assert.That(Run(ref line,t,false,true,1f/120,true),Is.Zero);
  }

  [Test] public void DeviceMountDefaultsKeepTheMeasuredForearmRule()
  {
   var t=new AnchorTuning();
   Assert.That(t.deviceWristFraction,Is.EqualTo(.79f));
   Assert.That(t.deviceOffset,Is.EqualTo(Vector3.zero));
   Assert.That(t.deviceEuler,Is.EqualTo(Vector3.zero));
   Assert.That(t.deviceScale,Is.EqualTo(1));
  }

  // 24 Nov 2026: the Blender-made Anchor device (art/ashfall_interface_20261124/device, installed by
  // art/ashfall_interface_20261124/tools/install_device.py) replaces the old prop wherever it is mounted.
  [Test] public void AnchorDeviceImportsWithEmitterMarkAndLightSlots()
  {
   var asset=Resources.Load<GameObject>("Anchor/AnchorDevice");
   Assert.That(asset,Is.Not.Null,"Resources/Anchor/AnchorDevice.glb (run install_device.py)");
   var nodes=asset.GetComponentsInChildren<Transform>(true);
   var emitter=nodes.FirstOrDefault(n=>n.name=="Emitter");
   Assert.That(emitter,Is.Not.Null,"the beam and the light leave from the Emitter empty");
   Assert.That(nodes.Any(n=>n.name=="AnchorMark"),Is.True,"the mark is its own mesh");
   // The emitter in the device frame (device README, revision of 24 Nov 2026 19:17: 0, 0.0113, 0.0314 m; glTFast
   // mirrors X, which is 0 here).
   var local=asset.transform.InverseTransformPoint(emitter.position);
   Assert.That(Vector3.Distance(local,new Vector3(0,.011271f,.031403f)),Is.LessThan(.001f),local.ToString("F4"));
   var materials=asset.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Select(m=>m.name).ToList();
   foreach(var slot in new[]{"AnchorMetal","AnchorWebbing","AnchorGlass","AnchorGlowCyan","AnchorLampAmber","AnchorEmitter","AnchorScreenMark"})
    Assert.That(materials.Any(n=>n.StartsWith(slot)),Is.True,"material slot "+slot);
   int triangles=asset.GetComponentsInChildren<MeshFilter>(true).Where(f=>f.sharedMesh).Sum(f=>Enumerable.Range(0,f.sharedMesh.subMeshCount).Sum(i=>(int)f.sharedMesh.GetIndexCount(i)/3));
   Assert.That(triangles,Is.InRange(20000,40000),"LOD0 is about 30k triangles");
   Assert.That(asset.GetComponentsInChildren<Collider>(true),Is.Empty);
  }

  [Test] public void AnchorDeviceMountIsTheMeasuredAttachTransform()
  {
   var t=new AnchorTuning();
   // attach.json, attach.LeftForeArm.unity (after glTFast's X mirror).
   Assert.That(Vector3.Distance(t.deviceMountPosition,new Vector3(.036166f,.227614f,.020645f)),Is.LessThan(1e-5f));
   var measured=new Quaternion(-.332972f,-.64871f,-.567383f,.382598f);
   Assert.That(Quaternion.Angle(Quaternion.Euler(t.deviceMountEuler),measured),Is.LessThan(.05f),"the Euler angles are the measured rotation");
   // The device's +Z runs along the forearm bone toward the hand (+Y of the bone), its +Y out of the back of the forearm.
   var rotation=Quaternion.Euler(t.deviceMountEuler);
   Assert.That(Vector3.Dot(rotation*Vector3.forward,Vector3.up),Is.GreaterThan(.98f));
   Assert.That(Vector3.Angle(rotation*Vector3.up,new Vector3(.864f,0,.503f)),Is.LessThan(10),"dorsal, as the old mount rule measured it");
  }

  // task a3-shot (25 Nov 2026, ARCHITECTURE 3.3): the held arm is scaled about the wrist; the device keeps its size and
  // stays seated on the scaled forearm.
  [Test] public void OnAScaledArmTheDeviceKeepsItsSizeAndSitsOnTheArm()
  {
   var t=new AnchorTuning();
   var fore=new GameObject("forearm test").transform;
   var device=new GameObject("device test").transform;
   try
   {
    device.SetParent(fore,false);
    foreach(int fit in new[]{0,1,2})
    {
     fore.localScale=Vector3.one;
     LatticeWristVisuals.MountAnchor(device,t,fit);
     var size=device.lossyScale;
     var seat=device.position;
     foreach(float s in new[]{.7f,.85f})
     {
      fore.localScale=Vector3.one*s;
      LatticeWristVisuals.MountAnchor(device,t,fit,s);
      Assert.That(Vector3.Distance(device.lossyScale,size),Is.LessThan(1e-5f),"fit "+fit+" scale "+s+": the device's own size");
      Assert.That(Vector3.Distance(device.position,seat*s),Is.LessThan(1e-5f),"the mount follows the scaled forearm");
     }
    }
   }
   finally{Object.DestroyImmediate(fore.gameObject);}
  }

  [Test] public void DevicePointInBoneIsWhatTheMountDoesToAPoint()
  {
   var t=new AnchorTuning();
   var fore=new GameObject("forearm test").transform;
   var device=new GameObject("device test").transform;
   try
   {
    device.SetParent(fore,false);
    var point=new Vector3(.0292f,.0173f,.01f);
    foreach(int fit in new[]{0,1,2})
    {
     LatticeWristVisuals.MountAnchor(device,t,fit);
     var mounted=fore.InverseTransformPoint(device.TransformPoint(point));
     Assert.That(Vector3.Distance(mounted,LatticeWristVisuals.DevicePointInBone(t,fit,point)),Is.LessThan(1e-5f),"fit "+fit);
     Assert.That(Vector3.Distance(LatticeWristVisuals.DevicePointInBone(t,fit,point)-LatticeWristVisuals.DevicePointInBone(t,0,point),
      LatticeWristVisuals.FitLift(t,fit,point)),Is.LessThan(1e-5f),"the fit's lift");
    }
   }
   finally{Object.DestroyImmediate(fore.gameObject);}
  }

  [Test] public void TheStrapFitScalesOnlyWhatLiesBelowTheModule()
  {
   const float k=.7f,blend=.006f;
   var top=new Vector3(.03f,.01f,.02f);
   Assert.That(LatticeWristVisuals.StrapPoint(top,k,blend),Is.EqualTo(top),"the module keeps its shape");
   Assert.That(LatticeWristVisuals.StrapPoint(new Vector3(.03f,0,.02f),k,blend),Is.EqualTo(new Vector3(.03f,0,.02f)),"joined at the underside");
   var low=LatticeWristVisuals.StrapPoint(new Vector3(.05f,-.08f,.03f),k,blend);
   Assert.That(Vector3.Distance(low,new Vector3(.05f*k,-.08f*k,.03f)),Is.LessThan(1e-6f),"across and up scaled, along the forearm kept");
   // eased in over the blend: monotonic between the underside and blend below it
   float last=1;
   for(int i=1;i<=12;i++)
   {
    float s=LatticeWristVisuals.StrapScale(-blend*i/12f,k,blend);
    Assert.That(s,Is.LessThanOrEqualTo(last+1e-6f));
    last=s;
   }
   Assert.That(last,Is.EqualTo(k).Within(1e-6f));
   Assert.That(LatticeWristVisuals.StrapScale(-.05f,1,blend),Is.EqualTo(1),"factor 1 changes nothing");
  }

  [Test] public void ArmScaleAndJointSharesAreTunable()
  {
   var t=new AnchorTuning();
   Assert.That(LatticeWristVisuals.HeldArmScale(t),Is.InRange(.55f,1f),"the held arm at most the body's own size");
   Assert.That(t.TrySet("armScale",new[]{.8f},out _),Is.True);
   Assert.That(LatticeWristVisuals.HeldArmScale(t),Is.EqualTo(.8f).Within(1e-6f));
   Assert.That(t.TrySet("armScale",new[]{.1f},out _),Is.True);
   Assert.That(LatticeWristVisuals.HeldArmScale(t),Is.EqualTo(.4f),"kept to a sane range");
   Assert.That(t.TrySet("fingerJointShares",new[]{1.5f,.7f,.4f},out _),Is.True);
   Assert.That(LatticeWristVisuals.JointShare(t.fingerJointShares,0),Is.EqualTo(1.5f).Within(1e-6f));
   Assert.That(LatticeWristVisuals.JointShare(t.fingerJointShares,1),Is.EqualTo(.7f).Within(1e-6f));
   Assert.That(LatticeWristVisuals.JointShare(t.fingerJointShares,2),Is.EqualTo(.4f).Within(1e-6f));
   Assert.That(LatticeWristVisuals.JointShare(new Vector3(-1,9,1),0),Is.Zero,"never negative");
   Assert.That(LatticeWristVisuals.JointShare(new Vector3(-1,9,1),1),Is.EqualTo(3),"never more than three times the curl");
  }
 }
}
