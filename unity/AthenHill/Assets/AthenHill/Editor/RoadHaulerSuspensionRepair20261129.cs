using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using AthenHill;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

// Narrow saved-scene repair. Never replaces a model, vehicle, driver or world object.
public static class RoadHaulerSuspensionRepair20261129
{
 const string ScenePath="Assets/AthenHill/Scenes/AthenHill.unity";
 static string Out=>Environment.GetEnvironmentVariable("RH_R3_REVIEW")??throw new InvalidOperationException("Fresh evidence directory required");
 static void Check(bool value,string message){if(!value)throw new InvalidOperationException(message);}
 static void Write(string name,object value)=>File.WriteAllText(Path.Combine(Out,name),JsonConvert.SerializeObject(value,Formatting.Indented));
 static float[] V(Vector3 p)=>new[]{p.x,p.y,p.z};
 static YardMuleVehicle Hauler()=>Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).Single(v=>v.vehicleId=="road_hauler_02");
 static object Configuration(YardMuleVehicle h)=>h.wheels.Select(w=>new{w.collider.name,localPosition=V(w.collider.transform.localPosition),w.collider.radius,w.collider.mass,w.collider.sprungMass,w.collider.suspensionDistance,spring=w.collider.suspensionSpring}).ToArray();
 static void MidTravel(WheelCollider c,float extraMountDrop=0)
 {
  // At equal wheel height: bodyY + mountY - travel*(1-target) is constant.
  // extraMountDrop=-.03 lowers the body3cm; total mount drop=.06 with target.5.
  var spring=c.suspensionSpring;
  c.transform.localPosition-=Vector3.up*(c.suspensionDistance*(.5f-spring.targetPosition)+extraMountDrop);
  spring.targetPosition=.5f;c.suspensionSpring=spring;
 }
 static object Probe(bool candidate,float extraMountDrop=0)
 {
  var sourceScene=EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);var source=Hauler();
  var simulationMode=Physics.simulationMode;var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);
  var physics=scene.GetPhysicsScene();var rows=new List<object>();int missing=0,minimumContacts=6;float minY=float.PositiveInfinity,maxY=float.NegativeInfinity,maxTilt=0,maxProxy=0;
  try
  {
   var floor=new GameObject("Isolated flat floor");SceneManager.MoveGameObjectToScene(floor,scene);floor.transform.position=new Vector3(0,-.5f,0);var ground=floor.AddComponent<BoxCollider>();ground.size=new Vector3(80,1,80);
   var root=new GameObject("Exact Hauler physical configuration");SceneManager.MoveGameObjectToScene(root,scene);root.SetActive(false);root.layer=source.gameObject.layer;root.transform.position=new Vector3(0,.05f,0);
   var body=root.AddComponent<Rigidbody>();body.mass=source.baseMass;body.centerOfMass=source.centreOfMass;body.linearDamping=.12f;body.angularDamping=2.5f;body.collisionDetectionMode=source.body.collisionDetectionMode;body.interpolation=source.body.interpolation;body.solverIterations=source.body.solverIterations;body.solverVelocityIterations=source.body.solverVelocityIterations;body.sleepThreshold=source.body.sleepThreshold;body.constraints=source.body.constraints;body.useGravity=source.body.useGravity;
   foreach(var original in source.GetComponentsInChildren<Collider>(true).Where(c=>c.enabled&&!c.isTrigger&&!(c is WheelCollider)))
   {
    Check(original is BoxCollider,"Unsupported physical collider type "+original.GetType().Name);
    var box=(BoxCollider)original;var child=new GameObject(box.name);child.layer=box.gameObject.layer;child.transform.SetParent(root.transform,false);child.transform.localPosition=source.transform.InverseTransformPoint(box.transform.position);child.transform.localRotation=Quaternion.Inverse(source.transform.rotation)*box.transform.rotation;child.transform.localScale=box.transform.lossyScale;
    var copy=child.AddComponent<BoxCollider>();copy.center=box.center;copy.size=box.size;copy.sharedMaterial=box.sharedMaterial;
   }
   var wheels=new List<WheelCollider>();
   foreach(var binding in source.wheels)
   {
    var original=binding.collider;var child=new GameObject(original.name);child.layer=original.gameObject.layer;child.transform.SetParent(root.transform,false);child.transform.localPosition=source.transform.InverseTransformPoint(original.transform.position);child.transform.localRotation=Quaternion.Inverse(source.transform.rotation)*original.transform.rotation;
    var c=child.AddComponent<WheelCollider>();c.center=original.center;c.radius=original.radius;c.mass=original.mass;c.suspensionDistance=original.suspensionDistance;c.suspensionSpring=original.suspensionSpring;c.forceAppPointDistance=original.forceAppPointDistance;c.wheelDampingRate=original.wheelDampingRate;c.forwardFriction=original.forwardFriction;c.sidewaysFriction=original.sidewaysFriction;c.brakeTorque=source.brakeTorque;
    if(candidate)MidTravel(c,extraMountDrop);wheels.Add(c);
   }
   root.SetActive(true);body.WakeUp();
   string tag=!candidate?"original":Mathf.Abs(extraMountDrop)<.001f?"preserve":Mathf.Abs(extraMountDrop+.05f)<.001f?"lower":"balanced";
   Check(source.transform.lossyScale==Vector3.one&&root.transform.lossyScale==Vector3.one,"Unit vehicle scales required");
   Write("config-"+tag+".json",new{sourceMass=source.body.mass,cloneMass=body.mass,sourceCentre=V(source.body.centerOfMass),cloneCentre=V(body.centerOfMass),sourceInertia=V(source.body.inertiaTensor),cloneInertia=V(body.inertiaTensor),sourceInertiaRotation=new[]{source.body.inertiaTensorRotation.x,source.body.inertiaTensorRotation.y,source.body.inertiaTensorRotation.z,source.body.inertiaTensorRotation.w},cloneInertiaRotation=new[]{body.inertiaTensorRotation.x,body.inertiaTensorRotation.y,body.inertiaTensorRotation.z,body.inertiaTensorRotation.w},sourceSprungMasses=source.wheels.Select(w=>w.collider.sprungMass).ToArray(),cloneSprungMasses=wheels.Select(w=>w.sprungMass).ToArray(),source.body.solverIterations,source.body.solverVelocityIterations,source.body.sleepThreshold,resetSprungMassesCalled=false});
   Check(Vector3.Distance(body.inertiaTensor,source.body.inertiaTensor)<source.body.inertiaTensor.magnitude*.01f,"Cloned physical inertia differs from current source");
   Check(Mathf.Abs(Quaternion.Dot(body.inertiaTensorRotation,source.body.inertiaTensorRotation))>.9999f,"Cloned inertia orientation differs");
   float brakes=source.brakeTorque,antiRoll=source.antiRoll,totalMass=source.baseMass,probeY=source.underbodyProbeY,visualTravel=source.haulerMechanisms.maximumVisualTravel,armReach=source.haulerMechanisms.armReach;
   float leftSteer=source.SteeringDegrees(30*Mathf.Deg2Rad,-1),rightSteer=source.SteeringDegrees(30*Mathf.Deg2Rad,1);
   var neutralHubs=source.wheels.Select(w=>source.transform.InverseTransformPoint(w.visual.position)).ToArray();
   // Never simulate the city. Retain only the two temporary physical roots before advancing physics.
   Check(EditorSceneManager.CloseScene(sourceScene,true),"Could not unload saved city before isolated simulation");
   Check(SceneManager.sceneCount==1&&scene.GetRootGameObjects().Length==2&&Object.FindObjectsByType<Rigidbody>(FindObjectsSortMode.None).Length==1,"Unexpected objects in isolated physical scene");
   Physics.simulationMode=SimulationMode.Script;Physics.SyncTransforms();
   for(int step=0;step<2000;step++)
   {
    // Same parked brakes and axle anti-roll force used by the actual vehicle.
    for(int i=0;i<6;i++){wheels[i].brakeTorque=brakes;wheels[i].steerAngle=i<2?(step<700?0:step<1200?(i==0?leftSteer:rightSteer):0):0;}
    for(int axle=0;axle<6;axle+=2)
    {
     var l=wheels[axle];var r=wheels[axle+1];bool lg=l.GetGroundHit(out var lh),rg=r.GetGroundHit(out var rh);
     float lt=lg?(-l.transform.InverseTransformPoint(lh.point).y-l.radius)/Mathf.Max(.01f,l.suspensionDistance):1;
     float rt=rg?(-r.transform.InverseTransformPoint(rh.point).y-r.radius)/Mathf.Max(.01f,r.suspensionDistance):1;float force=(lt-rt)*antiRoll;
     if(lg)body.AddForceAtPosition(l.transform.up*-force,l.transform.position);if(rg)body.AddForceAtPosition(r.transform.up*force,r.transform.position);
    }
    physics.Simulate(.02f);
    var hits=wheels.Select(c=>{bool hit=c.GetGroundHit(out var h);c.GetWorldPose(out var p,out var q);return new{c.name,grounded=hit,force=hit?h.force:0,sprungMass=c.sprungMass,worldY=p.y,mountY=c.transform.position.y,groundY=hit?(float?)h.point.y:null,bodySleeping=body.IsSleeping()};}).ToArray();
    int contacts=hits.Count(h=>h.grounded);float tilt=Vector3.Angle(root.transform.up,Vector3.up);
    float proxy=0;
    for(int i=0;i<6;i++){wheels[i].GetWorldPose(out var world,out _);var physical=root.transform.InverseTransformPoint(world);var neutral=neutralHubs[i];float rise=Mathf.Clamp(physical.y-neutral.y,-visualTravel,visualTravel);float reach=armReach;float sag=reach-Mathf.Sqrt(Mathf.Max(.0001f,reach*reach-rise*rise));var visual=neutral+new Vector3(-Mathf.Sign(neutral.x)*sag,rise,0);proxy=Mathf.Max(proxy,Vector3.Distance(visual,physical));}
    if(step>=250){maxProxy=Mathf.Max(maxProxy,proxy);minimumContacts=Math.Min(minimumContacts,contacts);if(contacts!=6)missing++;minY=Math.Min(minY,root.transform.position.y);maxY=Math.Max(maxY,root.transform.position.y);maxTilt=Math.Max(maxTilt,tilt);}
    if(step%10==0||(step>=250&&contacts!=6&&missing<=30))rows.Add(new{step,seconds=(step+1)*.02f,contacts,position=V(root.transform.position),tilt,wheels=hits});
   }
   float sprungMassSum=wheels.Sum(c=>c.sprungMass);
   var result=new{candidate,extraMountDrop,maxWheelProxyOffset=maxProxy,sprungMassSum,settledSteps=1750,minimumContacts,unsupportedSteps=missing,minBodyY=minY,maxBodyY=maxY,maxTiltDegrees=maxTilt,passed=minimumContacts==6&&missing==0&&maxTilt<1&&maxY-minY<.01f&&Mathf.Abs(sprungMassSum-totalMass)<1&&maxProxy<.015f&&minY>.045f&&maxY<.075f&&minY+probeY>.435f,scope="Isolated empty Editor scene after saved city is unloaded, manual fixed-step simulation, copied actual six WheelCollider settings and solid boxes, flat floor, parked brakes/antiroll/steering. Diagnostic only; actual native route remains required.",rows};
   Write("physics-"+tag+".json",result);return result;
  }
  finally{Physics.simulationMode=simulationMode;EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);}
 }
 public static void VerifyBatch()
 {
  int code=0;try
  {
   Directory.CreateDirectory(Out);EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);var h=Hauler();
   Check(h.wheels.Length==6&&h.wheels.All(w=>Mathf.Abs(w.collider.suspensionSpring.targetPosition-.5f)<.00001f&&Mathf.Abs(w.collider.transform.localPosition.y-.71f)<.0001f),"Reopened midpoint/mount contract drift");
   Check((bool)Newtonsoft.Json.Linq.JObject.FromObject(RoadHaulerAuthor20261129.Verify())["ok"],"Reopened references failed");
   var route=Newtonsoft.Json.Linq.JObject.FromObject(RoadHaulerRouteSurvey.Run(h));Write("reopened-route.json",route);Check((bool)route["passed"],"Current serialized-rest-height route survey failed");
   Write("reopened.json",new{passed=true,scope="Reopened six spring/mount contract and actual serialized-rest-height static route. Native physical drive pending."});
  }
  catch(Exception e){code=1;Debug.LogException(e);Write("failure.json",new{passed=false,error=e.ToString()});}
  EditorApplication.Exit(code);
 }
 public static void ApplyBatch()
 {
  int code=0;try
  {
   Check(!EditorApplication.isPlaying,"Exit Play");Check(Environment.GetEnvironmentVariable("RH_SOURCE_OWNER")=="01a226de-33fd-7c02-acf9-882cff213173","Explicit authoring handoff required");Check(Path.IsPathRooted(Out),"Absolute evidence path required");Directory.CreateDirectory(Out);Check(!File.Exists(Path.Combine(Out,"suspension-before.json")),"Fresh attempt directory required");
   var scene=EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);var h=Hauler();Check(h.wheels.Length==6,"Expected six wheels");
   Check(h.wheels.All(w=>Mathf.Abs(w.collider.suspensionSpring.targetPosition)<.00001f&&Mathf.Abs(w.collider.suspensionDistance-.18f)<.00001f),"Expected original full-droop configuration");
   Write("suspension-before.json",Configuration(h));var original=Newtonsoft.Json.Linq.JObject.FromObject(Probe(false));Probe(true);Probe(true,-.05f);var candidate=Newtonsoft.Json.Linq.JObject.FromObject(Probe(true,-.03f));Check((int)original["unsupportedSteps"]>0&&(float)original["minBodyY"]>.075f&&(float)original["maxBodyY"]<.105f,"Isolated original did not reproduce native unsupported contact/ride height; no automatic scene repair permitted");Check((bool)candidate["passed"],"Mid-travel isolated physical comparison failed; no scene change permitted");
   scene=EditorSceneManager.GetActiveScene();h=Hauler();
   File.Copy(ScenePath,Path.Combine(Out,"scene-before.unity"));
   foreach(var w in h.wheels){MidTravel(w.collider,-.03f);EditorUtility.SetDirty(w.collider);EditorUtility.SetDirty(w.collider.transform);}
   EditorSceneManager.MarkSceneDirty(scene);Check(EditorSceneManager.SaveScene(scene),"Scene save failed");
   EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);h=Hauler();Check(h.wheels.All(w=>Mathf.Abs(w.collider.suspensionSpring.targetPosition-.5f)<.00001f),"Reopened suspension target drift");Write("suspension-after.json",Configuration(h));
   Check((bool)Newtonsoft.Json.Linq.JObject.FromObject(RoadHaulerAuthor20261129.Verify())["ok"],"Reopened references failed");var route=Newtonsoft.Json.Linq.JObject.FromObject(RoadHaulerRouteSurvey.Run(h));Check((bool)route["passed"],"Repaired saved route verification failed");Write("repair.json",new{passed=true,scope="Only six spring targets and six collider-mountY positions; equilibrium collider travel now mid-range, rest body3cm lower than original and within authored static clearance. Proper rebuild and real native support/driving still required."});
  }
  catch(Exception e){code=1;Debug.LogException(e);if(Directory.Exists(Out))Write("failure.json",new{passed=false,error=e.ToString()});}
  EditorApplication.Exit(code);
 }
}
