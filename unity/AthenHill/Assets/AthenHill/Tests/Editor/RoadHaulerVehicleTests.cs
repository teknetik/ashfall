using System;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
namespace AthenHill.Tests
{
 public sealed class RoadHaulerVehicleTests
 {
  static void Lifecycle(YardMuleVehicle vehicle,string name)=>typeof(YardMuleVehicle).GetMethod(name,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(vehicle,null);
  [Test]public void EnablingHaulerDoesNotReplaceTheMissionMuleAndDisablingItKeepsMuleAvailable()
  {
   var a=new GameObject("identity test Mule");var b=new GameObject("identity test Hauler");
   var mule=a.AddComponent<YardMuleVehicle>();var hauler=b.AddComponent<YardMuleVehicle>();hauler.vehicleId="road_hauler_02";
   try
   {
    Lifecycle(mule,"OnEnable");Lifecycle(hauler,"OnEnable");
    Assert.That(YardMuleVehicle.Current,Is.SameAs(mule));Assert.That(YardMuleVehicle.ById("road_hauler_02"),Is.SameAs(hauler));
    Assert.That(YardMuleVehicle.ById("missing"),Is.Null);
    Lifecycle(hauler,"OnDisable");Assert.That(YardMuleVehicle.Current,Is.SameAs(mule));Assert.That(YardMuleVehicle.ById("road_hauler_02"),Is.Null);
   }
   finally{Lifecycle(hauler,"OnDisable");Lifecycle(mule,"OnDisable");UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);}
  }
  [Test]public void OldV4JsonKeepsTheOriginalMuleAndAdditionalVehicleRecordsAreOptional()
  {
   var old="{\"version\":4,\"credits\":30,\"yardMule\":{\"version\":1,\"position\":{\"x\":80,\"y\":0.1,\"z\":12},\"condition\":42}}";
   Assert.That(WardSaveFile.TryParse(old,out var data,out _),Is.True);Assert.That(data.yardMule.condition,Is.EqualTo(42));Assert.That(data.vehicles,Is.Null);
   data.vehicles=new[]{new KaraveenVehicleRecord{id="road_hauler_02",state=new YardMuleState{condition=73,position=new Vector3(83,.1f,-4)}}};
   Assert.That(WardSaveFile.TryParse(WardSaveFile.Serialize(data),out var restored,out _),Is.True);
   Assert.That(restored.version,Is.EqualTo(4));Assert.That(restored.yardMule.condition,Is.EqualTo(42));Assert.That(restored.vehicles[0].state.condition,Is.EqualTo(73));
  }
  [Test]public void VehicleRecordsResolveOnlyOneExactIdentityAndRejectAmbiguousDuplicates()
  {
   var wanted=new YardMuleState{condition=61};var other=new YardMuleState{condition=22};
   var records=new[]{null,new KaraveenVehicleRecord{id="other",state=other},new KaraveenVehicleRecord{id="road_hauler_02",state=wanted}};
   Assert.That(KaraveenVehicleSaves.UniqueState(records,"road_hauler_02"),Is.SameAs(wanted));
   Assert.That(KaraveenVehicleSaves.UniqueState(records,"yard_mule"),Is.Null);Assert.That(KaraveenVehicleSaves.UniqueState(records,"ROAD_HAULER_02"),Is.Null);
   Assert.That(KaraveenVehicleSaves.UniqueState(new[]{records[2],records[2]},"road_hauler_02"),Is.Null);
   Assert.That(KaraveenVehicleSaves.UniqueState(null,"road_hauler_02"),Is.Null);
  }
  [Test]public void RuntimeLookupRejectsDuplicateOrEmptyAuthoredIds()
  {
   var a=new GameObject("duplicate Hauler A");var b=new GameObject("duplicate Hauler B");
   var one=a.AddComponent<YardMuleVehicle>();var two=b.AddComponent<YardMuleVehicle>();one.vehicleId=two.vehicleId="road_hauler_02";
   try
   {
    Lifecycle(one,"OnEnable");Lifecycle(two,"OnEnable");Assert.That(YardMuleVehicle.ById("road_hauler_02"),Is.Null);Assert.That(YardMuleVehicle.ById(""),Is.Null);
    Lifecycle(two,"OnDisable");Assert.That(YardMuleVehicle.ById("road_hauler_02"),Is.SameAs(one));
   }
   finally{Lifecycle(one,"OnDisable");Lifecycle(two,"OnDisable");UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);}
  }
  [Test]public void HaulerSavedEnvelopeIsIndependentOfMuleAndStillRejectsNonfiniteOrNewerState()
  {
   var go=new GameObject("hauler envelope");var h=go.AddComponent<YardMuleVehicle>();h.vehicleId="road_hauler_02";
   h.savedEnvelopeCentre=new Vector3(83,1,0);h.savedEnvelopeSize=new Vector3(8,4,60);
   try
   {
    var state=new YardMuleState{position=new Vector3(83,.1f,-4)};
    Assert.That(h.ValidPoseForThisVehicle(state),Is.True);Assert.That(YardMuleVehicle.ValidSavedPose(state),Is.False,"do not expand the inherited Mule envelope");
    state.position=new Vector3(100,.1f,-4);Assert.That(h.ValidPoseForThisVehicle(state),Is.False);
    state.position=new Vector3(83,.1f,-4);state.yaw=float.NaN;Assert.That(h.ValidPoseForThisVehicle(state),Is.False);
    state.yaw=0;state.version=2;Assert.That(h.ValidPoseForThisVehicle(state),Is.False);
   }
   finally{UnityEngine.Object.DestroyImmediate(go);}
  }
  [Test]public void FrontSteeringUsesTheTandemReferenceAndMirrorsLeftRightWithoutChangingMuleMath()
  {
   var go=new GameObject("hauler geometry");var h=go.AddComponent<YardMuleVehicle>();h.axleReference=5.275f;h.halfTrack=1.08f;
   try
   {
    float centre=30*Mathf.Deg2Rad;
    Assert.That(Mathf.Abs(h.SteeringDegrees(centre,1)),Is.GreaterThan(Mathf.Abs(h.SteeringDegrees(centre,-1))));
    Assert.That(h.SteeringDegrees(centre,1),Is.EqualTo(-h.SteeringDegrees(-centre,-1)).Within(.0001f));
    Assert.That(h.SteeringDegrees(0,1),Is.Zero);
    Assert.That(YardMuleVehicle.AckermannDegrees(centre,1),Is.EqualTo(Mathf.Atan(Mathf.Tan(centre)/(1-.69f/2.04f*Mathf.Tan(centre)))*Mathf.Rad2Deg).Within(.0001f));
   }
   finally{UnityEngine.Object.DestroyImmediate(go);}
  }
  [Test]public void AcceleratingDigitalDiagonalCanReachFullTruckSteeringAndPreservesMuleAndPartialInput()
  {
   var raw=new Vector2(1,1).normalized;
   foreach(float x in new[]{-1f,1f})foreach(float y in new[]{-1f,1f})
   {
    var diagonal=new Vector2(raw.x*x,raw.y*y);
    var truck=YardMuleVehicle.DriveAxes(diagonal,true);
    Assert.That(truck.x*30,Is.EqualTo(x*30).Within(.0001f),"W/S withA/D retains the full30degree truck steering input");
    Assert.That(truck.y,Is.EqualTo(y));
    Assert.That(YardMuleVehicle.DriveAxes(diagonal,false),Is.EqualTo(diagonal),"accepted Mule input remains unchanged");
   }
   foreach(var input in new[]{Vector2.zero,Vector2.up,Vector2.right,new Vector2(.2f,.3f)})
    Assert.That(YardMuleVehicle.DriveAxes(input,true),Is.EqualTo(input),"straight,zero and partial values are unchanged");
  }

 }
}
