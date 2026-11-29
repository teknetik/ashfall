using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using AthenHill;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

/// Saved, editable authoring only. Apply after the current scene owner hands off; never rebuilds a district.
public static class RoadHaulerAuthor20261129
{
 public const string RootName="Karaveen Road Hauler 02 (20261129)";
 public const string Art="Assets/AthenHill/Art/RoadHauler20261129";
 public static string Programme=>Path.GetFullPath(Path.Combine(Application.dataPath,"../../../art/karaveen_road_hauler_20261129"));
 const int VehicleLayer=11;
 static Transform Group(string name,Transform parent,Vector3 at)
 {var t=new GameObject(name).transform;t.SetParent(parent,false);t.localPosition=at;if(parent)t.gameObject.layer=parent.gameObject.layer;return t;}
 static Transform Node(Transform root,string source)
 {var matches=root.GetComponentsInChildren<Transform>(true).Where(t=>t.name=="RH_EXPORT_"+source).ToArray();if(matches.Length!=1)throw new InvalidOperationException("Expected one source node "+source+", found "+matches.Length);return matches[0];}
 static Vector3 Source(JToken value)=>new Vector3((float)value[1],(float)value[2],-(float)value[0]);
 static Vector3 S(float x,float y,float z)=>new Vector3(y,z,-x);
 static T Load<T>(string path)where T:Object=>AssetDatabase.LoadAssetAtPath<T>(path)??throw new InvalidOperationException("Missing "+path);
 static void Record(Object value){EditorUtility.SetDirty(value);if(PrefabUtility.IsPartOfPrefabInstance(value))PrefabUtility.RecordPrefabInstancePropertyModifications(value);}
 static void Write(string name,object value)=>File.WriteAllText(Path.Combine(Programme,"review",name),JsonConvert.SerializeObject(value,Formatting.Indented));
 static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
 static WorldInteractable Interaction(string name,Transform parent,Vector3 at,string prompt,float range,int priority)
 {var t=Group(name,parent,at);var w=t.gameObject.AddComponent<WorldInteractable>();w.prompt=prompt;w.range=range;w.priority=priority;return w;}
 static void VisualBox(string name,Transform parent,Vector3 at,Vector3 size,Material material)
 {var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name=name;g.transform.SetParent(parent,false);g.transform.localPosition=at;g.transform.localScale=size;g.GetComponent<Renderer>().sharedMaterial=material;g.layer=parent.gameObject.layer;}
 static void ReviewCamera(string name,Transform parent,Vector3 at,Vector3 look,float fov)
 {var t=Group(name,parent,at);t.rotation=Quaternion.LookRotation(look-t.position);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=fov;c.nearClipPlane=.05f;c.farClipPlane=1600;}
 static void Box(string name,Transform parent,Transform vehicle,Vector3 at,Vector3 size)
 {var t=Group(name,vehicle,at);t.gameObject.layer=VehicleLayer;var c=t.gameObject.AddComponent<BoxCollider>();c.size=size;t.SetParent(parent,true);}
 static RoadHaulerMechanisms.Hinge Hinge(Transform pivot,Transform owner,Vector3 axis,float degrees)
 =>new RoadHaulerMechanisms.Hinge{pivot=pivot,localAxis=pivot.InverseTransformDirection(owner.TransformDirection(axis)),openDegrees=degrees};
 static void RequireAuthoring()
 {
  if(EditorApplication.isPlaying)throw new InvalidOperationException("Exit Play before saved source authoring.");
  if(Environment.GetEnvironmentVariable("RH_SOURCE_OWNER")!="01a226de-33fd-7c02-acf9-882cff213173")throw new InvalidOperationException("Source ownership must be handed off before running this authoring pass.");
  var result=JObject.Parse(File.ReadAllText(Path.Combine(Programme,"review/export-check.json")));
  if((bool?)result["passed"]!=true||!((string)result["export_options"]["filepath"]).EndsWith("road-hauler-r2.glb",StringComparison.Ordinal))throw new InvalidOperationException("Requires the checked R2 portable export.");
  if(LayerMask.LayerToName(VehicleLayer)!="WardVehicle")throw new InvalidOperationException("Expected the existing WardVehicle layer11; no shared layer edits are authorized here.");
 }
 public static object Import()
 {
  RequireAuthoring();foreach(var sub in new[]{"Models","Animations/Driving"})Directory.CreateDirectory(Art+"/"+sub);
  AssetDatabase.Refresh();var path=Art+"/Models/RoadHauler02.glb";
  AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
  var importer=AssetImporter.GetAtPath(path)??throw new InvalidOperationException("No glTF importer");
  var so=new SerializedObject(importer);var method=so.FindProperty("importSettings.animationMethod")??throw new InvalidOperationException("No glTF animation import settings");
  int legacy=Array.IndexOf(method.enumNames,"Legacy");if(legacy<0)throw new InvalidOperationException("Expected Legacy import setting");
  method.enumValueIndex=legacy;
  (so.FindProperty("importSettings.texturesReadable")??throw new InvalidOperationException("No readable texture setting")).boolValue=true;
  (so.FindProperty("importSettings.generateMipMaps")??throw new InvalidOperationException("No mipmap setting")).boolValue=true;
  so.ApplyModifiedPropertiesWithoutUndo();importer.SaveAndReimport();
  RoadHaulerRuntimeAssets.Prepare(path);
  var report=new{path,subAssets=AssetDatabase.LoadAllAssetsAtPath(path).Select(a=>new{a.name,type=a.GetType().Name}).ToArray()};Write("unity-import.json",report);return report;
 }
 public static object Install()
 {
  RequireAuthoring();if(GameObject.Find(RootName))throw new InvalidOperationException("Hauler layer already exists; use a scoped repair.");
  var session=Object.FindAnyObjectByType<GameSession>();if(!session||!session.player||!session.player.actor)throw new InvalidOperationException("Missing current session/actual hero");
  var contract=JObject.Parse(File.ReadAllText(Path.Combine(Programme,"review/native-bindings.json")));
  var parts=JObject.Parse(File.ReadAllText(Path.Combine(Programme,"export/parts.json")));
  var layer=Group(RootName,null,Vector3.zero);var depot=Group("Road Hauler parking datum",layer,new Vector3(83,.05f,-4));
  var owner=Group("Drivable Road Hauler 02",layer,depot.position);owner.gameObject.SetActive(false);
  var model=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>(RoadHaulerRuntimeAssets.PrefabPath));model.transform.SetParent(owner,false);model.name="Road Hauler source visuals";
  foreach(var a in model.GetComponentsInChildren<Animation>(true)){a.playAutomatically=false;a.enabled=false;}
  foreach(var a in model.GetComponentsInChildren<Animator>(true))a.enabled=false;
  foreach(var c in model.GetComponentsInChildren<Collider>(true))c.enabled=false;
  var front=(Node(model.transform,"RH_wheel_FL").position+Node(model.transform,"RH_wheel_FR").position)*.5f;
  var rear=(Node(model.transform,"RH_wheel_RL").position+Node(model.transform,"RH_wheel_RR").position)*.5f;
  model.transform.localRotation=Quaternion.FromToRotation(Vector3.ProjectOnPlane(front-rear,Vector3.up).normalized,owner.forward);
  var hubErrors=new List<object>();
  var axles=new[]{(-2.65f,"F"),(1.90f,"M"),(3.35f,"R")};
  foreach(var axle in axles)foreach(var side in new[]{(-1f,"L"),(1f,"R")})
  {
   string key=axle.Item2+side.Item2;var actual=owner.InverseTransformPoint(Node(model.transform,"RH_wheel_"+key).position);var expected=S(axle.Item1,side.Item1*1.08f,.68f);
   float error=Vector3.Distance(actual,expected);hubErrors.Add(new{key,actual=new[]{actual.x,actual.y,actual.z},error});if(error>.002f)throw new InvalidOperationException("Imported source origin/axes mismatch "+key+": "+error);
  }
  foreach(var child in owner.GetComponentsInChildren<Transform>(true))child.gameObject.layer=VehicleLayer;
  var body=owner.gameObject.AddComponent<Rigidbody>();var vehicle=owner.gameObject.AddComponent<YardMuleVehicle>();var mechanisms=owner.gameObject.AddComponent<RoadHaulerMechanisms>();
  vehicle.vehicleId="road_hauler_02";vehicle.displayName="Road Hauler";vehicle.body=body;vehicle.session=session;vehicle.player=session.player;vehicle.input=session.input;vehicle.follow=session.follow;vehicle.depot=depot;
  vehicle.baseMass=6000;vehicle.motorTorque=12000;vehicle.brakeTorque=15000;vehicle.maxForwardSpeed=7;vehicle.maxReverseSpeed=3;vehicle.maxSteerAngle=30;vehicle.steerRate=45;vehicle.antiRoll=24000;
  vehicle.axleReference=5.275f;vehicle.halfTrack=1.08f;vehicle.centreOfMass=new Vector3(0,1.05f,-.4f);
  body.mass=vehicle.baseMass;body.centerOfMass=vehicle.centreOfMass;body.interpolation=RigidbodyInterpolation.Interpolate;body.collisionDetectionMode=CollisionDetectionMode.ContinuousDynamic;
  vehicle.drivingCameraBoom=10.5f;vehicle.drivingCameraMaximum=14;vehicle.drivingCameraMinimum=6;vehicle.drivingCameraFocusHeight=2;
  vehicle.savedEnvelopeCentre=new Vector3(80,1,21);vehicle.savedEnvelopeSize=new Vector3(16,4,64);
  vehicle.bodyQueryCentre=new Vector3(0,1.94f,0);vehicle.bodyQueryHalfSize=new Vector3(1.60f,1.55f,4.72f);vehicle.snapshotBodyHalfSize=new Vector3(1.72f,1.55f,4.72f);
  vehicle.underbodyXs=new[]{-1.30f,-.60f,0,.60f,1.30f};vehicle.underbodyZs=new[]{-4.25f,-3.35f,-1.9f,0,1.9f,2.65f,4.2f};vehicle.underbodyProbeY=.39f;
  vehicle.allowRearDismount=false;vehicle.entryRange=.85f;vehicle.steeringWheelDegrees=RoadHaulerSteeringReachRepair20261129.VisualWheelDegrees;vehicle.steeringVisualOverride=Node(model.transform,"RH_steering_wheel");vehicle.steeringVehicleAxis=new Vector3(0,.62f,-.78f);
  vehicle.seatHip=Group("Driver hip anchor",owner,owner.InverseTransformPoint(Node(model.transform,"RH_SOCKET_driver_hips").position));
  vehicle.leftHandTarget=Group("Left palm calibrated wrist",vehicle.steeringVisualOverride,Vector3.zero);vehicle.rightHandTarget=Group("Right palm calibrated wrist",vehicle.steeringVisualOverride,Vector3.zero);
  vehicle.leftPedal=Group("Left sole calibrated ankle",Node(model.transform,"RH_brake"),Vector3.zero);vehicle.rightPedal=Group("Right sole calibrated ankle",Node(model.transform,"RH_throttle"),Vector3.zero);
  vehicle.leftExit=Group("Left supported exit",owner,new Vector3(-2.15f,0,1));vehicle.rightExit=Group("Right supported exit",owner,new Vector3(2.15f,0,1));
  vehicle.entryStep=Group("Driver step",owner,new Vector3(-1.45f,.75f,1.30f));vehicle.cameraTarget=Group("Hauler camera focus",owner,new Vector3(0,0,.3f));
  vehicle.entry=Interaction("Cab boarding interaction",owner,new Vector3(-1.90f,.55f,1.30f),"E · Drive Road Hauler",.85f,50);
  vehicle.haulerMechanisms=mechanisms;mechanisms.vehicle=vehicle;
  mechanisms.leftDoor=Hinge(Node(model.transform,"RH_door_L"),owner,Vector3.up,67.6f);mechanisms.rightDoor=Hinge(Node(model.transform,"RH_door_R"),owner,Vector3.up,-67.6f);
  mechanisms.leftService=Hinge(Node(model.transform,"RH_service_panel_L"),owner,Vector3.forward,63);mechanisms.rightService=Hinge(Node(model.transform,"RH_service_panel_R"),owner,Vector3.forward,-63);
  mechanisms.brakePedal=Hinge(Node(model.transform,"RH_brake"),owner,Vector3.right,-14.3f);mechanisms.throttlePedal=Hinge(Node(model.transform,"RH_throttle"),owner,Vector3.right,-14.3f);
  mechanisms.servicePost=Interaction("Power bay inspection",owner,new Vector3(1.65f,.55f,.40f),"E · Inspect Road Hauler power bay",1.1f,25);
  Transform[] BoardingPath(bool right)=>new[]{new Vector3(right?1.55f:-1.55f,.28f,1.24f),new Vector3(right?1.43f:-1.43f,.67f,1.30f),new Vector3(right?1.38f:-1.38f,1.10f,1.58f),new Vector3(right?1.16f:-1.16f,1.36f,1.72f)}.Select((p,i)=>Group((right?"Right":"Left")+" boarding root "+i,owner,p)).ToArray();
  mechanisms.leftBoardingPath=BoardingPath(false);mechanisms.rightBoardingPath=BoardingPath(true);
  vehicle.wheels=new YardMuleVehicle.WheelBinding[6];var corners=new List<RoadHaulerMechanisms.Corner>();int index=0;
  foreach(var row in contract["corners"])
  {
   string key=(string)row["key"];var wheel=Node(model.transform,(string)row["wheel"]);var upright=Node(model.transform,(string)row["upright"]);var hub=owner.InverseTransformPoint(wheel.position);
   var wheelRoot=Group("Physical wheel "+key,owner,hub+Vector3.up*.03f);var collider=wheelRoot.gameObject.AddComponent<WheelCollider>();collider.radius=(float)parts["tyres"].Single(t=>(string)t["key"]==key)["radius"];collider.mass=85;collider.suspensionDistance=.18f;collider.forceAppPointDistance=.55f;
   // Mid-travel rest retains bump/droop reserve. The mount gives approximately6cm
   // settled body height, inside the authored visual arc and surveyed underside clearance.
   collider.suspensionSpring=new JointSpring{spring=180000,damper=18000,targetPosition=.5f};
   var f=collider.forwardFriction;f.extremumSlip=.35f;f.extremumValue=1.2f;f.asymptoteSlip=.8f;f.asymptoteValue=.8f;f.stiffness=1.25f;collider.forwardFriction=f;
   f=collider.sidewaysFriction;f.extremumSlip=.20f;f.extremumValue=1;f.asymptoteSlip=.5f;f.asymptoteValue=.75f;f.stiffness=1.5f;collider.sidewaysFriction=f;
   vehicle.wheels[index++]=new YardMuleVehicle.WheelBinding{collider=collider,visual=wheel,upright=upright};
   var shaft=row["shaft"];corners.Add(new RoadHaulerMechanisms.Corner{collider=collider,wheel=wheel,upright=upright,suspension=Node(model.transform,(string)row["suspension"]),shockBody=Node(model.transform,(string)row["shockBody"]),shockRod=Node(model.transform,(string)row["shockRod"]),coil=Node(model.transform,(string)row["coil"]),
    shaft=Node(model.transform,(string)shaft["node"]),shaftFixedLocal=Source(shaft["start"]),shaftHubOffset=Source(shaft["end"])-hub,
    rigidLinks=row["links"].Select(link=>new RoadHaulerMechanisms.Link{part=Node(model.transform,(string)link["node"]),fixedLocal=Source(link["start"]),endOffsetFromHub=Source(link["end"])-hub}).ToArray()});
  }
  mechanisms.corners=corners.ToArray();
  Box("Chassis solid envelope",owner,owner,new Vector3(0,1.06f,0),new Vector3(2.48f,.80f,8.85f));
  foreach(float x in new[]{-1.24f,1.24f})Box("Lowest boarding tread",owner,owner,new Vector3(x,.45f,1.24f),new Vector3(.34f,.12f,.62f));
  Box("Cab rear wall",owner,owner,new Vector3(0,2.45f,1.2f),new Vector3(2.40f,1.70f,.14f));
  Box("Cab nose",owner,owner,new Vector3(0,1.85f,3.94f),new Vector3(2.50f,.65f,.60f));
  Box("Cab roof",owner,owner,new Vector3(0,3.40f,2.23f),new Vector3(2.50f,.12f,2.18f));
  Box("Secured load",owner,owner,new Vector3(0,2.28f,-2.35f),new Vector3(2.35f,1.20f,3.75f));
  foreach(var pair in new[]{(-1f,mechanisms.leftDoor),(1f,mechanisms.rightDoor)})Box("Moving cab door collider",pair.Item2.pivot,owner,new Vector3(pair.Item1*1.22f,2.45f,2.46f),new Vector3(.08f,1.62f,1.50f));
  var pose=owner.gameObject.AddComponent<YardMuleDriverPose>();pose.player=session.player;pose.rigRoot=session.player.visual;pose.animationRoot=session.player.actor.animationSource.transform;pose.transitionSeconds=2.4f;vehicle.driverPose=pose;
  var service=layer.gameObject.AddComponent<RoadHaulerService>();service.vehicle=vehicle;
  service.repair=Interaction("Hauler repair fittings",owner,new Vector3(-1.65f,.55f,.3f),"E · Repair Road Hauler",1.1f,10);
  service.motor=Interaction("Hauler torque coupling",owner,new Vector3(-1.65f,.55f,-1.2f),"E · Upgrade hauler torque motor",1.1f,10);
  var post=Group("Road Hauler recovery post",layer,new Vector3(86,0,-6));post.localRotation=Quaternion.Euler(0,90,0);
  VisualBox("Recovery post base",post,new Vector3(0,.45f,0),new Vector3(.11f,.90f,.11f),Load<Material>("Assets/AthenHill/Art/KaraveenVehicles20261128/Materials/Weathered freight metal.mat"));
  VisualBox("02 bay plate",post,new Vector3(0,1.08f,0),new Vector3(.70f,.35f,.045f),Load<Material>("Assets/AthenHill/Art/KaraveenVehicles20261128/Materials/Faded dispatch ochre.mat"));
  foreach(bool reverse in new[]{false,true})
  {
   var label=Group("02 recovery label"+(reverse?" reverse":""),post,new Vector3(0,1.08f,reverse?.024f:-.024f));if(reverse)label.localRotation=Quaternion.Euler(0,180,0);label.localScale=Vector3.one*.5f;
   var text=label.gameObject.AddComponent<TextMesh>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");text.text="02 ROAD HAULER\nBAY RECOVERY";text.fontSize=64;text.characterSize=.018f;text.anchor=TextAnchor.MiddleCenter;text.alignment=TextAlignment.Center;text.color=new Color(.9f,.85f,.7f);
   text.GetComponent<MeshRenderer>().sharedMaterial=Load<Material>("Assets/AthenHill/Art/Checkpoint/Lettering.mat");text.GetComponent<MeshRenderer>().shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
  }
  service.recovery=Interaction("Hauler bay recovery",post,new Vector3(0,.55f,0),"E · Recover Road Hauler",1.5f,10);
  vehicle.motorAudio=owner.gameObject.AddComponent<AudioSource>();vehicle.motorAudio.clip=Load<AudioClip>("Assets/AthenHill/Art/KaraveenVehicles20261128/Audio/mule-electric-drive.wav");vehicle.motorAudio.loop=true;vehicle.motorAudio.playOnAwake=false;vehicle.motorAudio.spatialBlend=1;vehicle.motorAudio.minDistance=4;vehicle.motorAudio.maxDistance=35;vehicle.motorAudio.volume=0;
  var lights=owner.gameObject.AddComponent<RoadHaulerLights>();lights.vehicle=vehicle;lights.mechanisms=mechanisms;lights.clock=Object.FindAnyObjectByType<CityTimeOfDay>();
  lights.headlights=new[]{-.87f,.87f}.Select(x=>{var t=Group("Hauler low beam",owner,new Vector3(x,1.58f,4.39f));t.localRotation=Quaternion.Euler(8,0,0);var lamp=t.gameObject.AddComponent<Light>();lamp.type=LightType.Spot;lamp.range=20;lamp.spotAngle=55;lamp.innerSpotAngle=28;lamp.color=new Color(1,.83f,.52f);lamp.shadows=LightShadows.Hard;lamp.shadowResolution=UnityEngine.Rendering.LightShadowResolution.Low;lamp.enabled=false;return lamp;}).ToArray();
  var work=Group("Hauler power bay lamp",owner,new Vector3(-1.1f,2.6f,.6f));lights.serviceLamp=work.gameObject.AddComponent<Light>();lights.serviceLamp.type=LightType.Point;lights.serviceLamp.range=3;lights.serviceLamp.shadows=LightShadows.None;lights.serviceLamp.color=new Color(1,.75f,.42f);lights.serviceLamp.enabled=false;
  var views=Group("Road Hauler review cameras",layer,Vector3.zero);
  ReviewCamera("cam_hauler_front",views,owner.TransformPoint(new Vector3(-8,3.2f,8)),owner.TransformPoint(new Vector3(0,1.8f,0)),40);
  ReviewCamera("cam_hauler_side",views,owner.TransformPoint(new Vector3(-9,2.4f,0)),owner.TransformPoint(new Vector3(0,1.8f,0)),42);
  ReviewCamera("cam_hauler_driver",views,owner.TransformPoint(new Vector3(-2.6f,2.8f,5.1f)),owner.TransformPoint(new Vector3(-.58f,2.6f,2.25f)),40);
  owner.gameObject.SetActive(true);foreach(var c in layer.GetComponentsInChildren<Component>(true))Record(c);
  var report=new{status="authored candidate only; exact survey, hero fit, clips, physics, graph and native validation pending",hubErrors,wheels=index,baseMass=vehicle.baseMass,parking=new[]{owner.position.x,owner.position.y,owner.position.z},inheritedWorkersAdded=0,newVoices=0};
  Write("unity-install-candidate.json",report);Save();return report;
 }
 public static object Verify()
 {
  var layer=GameObject.Find(RootName)??throw new InvalidOperationException("No authored Hauler layer");
  var errors=new List<string>();var vehicles=Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None);
  var haulers=vehicles.Where(v=>v.vehicleId=="road_hauler_02").ToArray();var mules=vehicles.Where(v=>v.IsPrimary).ToArray();
  if(haulers.Length!=1||mules.Length!=1)errors.Add("Expected one Hauler and one original mission Mule");
  var h=haulers.FirstOrDefault();var mission=Object.FindAnyObjectByType<KaraveenCargoMission>();
  if(!mission||mules.Length!=1||mission.vehicle!=mules[0])errors.Add("Original freight mission must retain its original Mule");
  if(h)
  {
   if(h.mission)errors.Add("Hauler must not take the original freight mission's load/recovery ownership");
   if(h.GetComponentsInChildren<ActorAnimation>(true).Length!=0)errors.Add("Driver must stay outside the vehicle hierarchy so population's parked-body filter cannot exclude the truck");
   if(h.wheels.Length!=6||h.wheels.Any(w=>w==null||!w.collider||!w.visual||!w.upright))errors.Add("Incomplete six-wheel bindings");
   if(!h.haulerMechanisms||h.haulerMechanisms.corners.Length!=6||h.haulerMechanisms.corners.Any(c=>c==null||c.rigidLinks.Length!=4||!c.shaft||!c.shockBody||!c.shockRod||!c.coil))errors.Add("Incomplete rigid-link/damper/shaft bindings");
   if(!h.body||h.body.isKinematic||h.body.transform!=h.transform)errors.Add("Hauler must use its own dynamic Rigidbody");
   if(!h.seatHip||!h.leftHandTarget||!h.rightHandTarget||!h.leftPedal||!h.rightPedal||!h.leftExit||!h.rightExit||!h.entry||!h.depot)errors.Add("Missing driver/service/parking references");
   if(!h.driverPose||!h.driverPose.enterClip||!h.driverPose.seatedClip||!h.driverPose.exitClip||!h.driverPose.rightExitClip)errors.Add("Calibrated driver clips are not yet bound");
   if(h.allowRearDismount)errors.Add("Hauler dismount must use authored side paths");
   if(h.GetComponentsInChildren<Animation>(true).Any(a=>a.enabled||a.playAutomatically)||h.GetComponentsInChildren<Animator>(true).Any(a=>a.enabled))errors.Add("Imported mechanism animation must not autoplay over physics");
   if(h.GetComponentsInChildren<MeshRenderer>(true).Any(r=>r.sharedMaterials.Any(m=>!m)))errors.Add("Missing imported Hauler material");
   foreach(var wheel in h.wheels.Where(w=>w!=null&&w.collider))
   {if(wheel.collider.radius<.6f||wheel.collider.radius>.75f)errors.Add("Invalid measured tyre radius");if(wheel.collider.gameObject.layer!=VehicleLayer)errors.Add("Wheel collider layer differs from vehicle");}
  }
  if(mules.Length==1&&mules[0].wheels.Length!=4)errors.Add("Inherited Mule wheel contract changed");
  var report=new{ok=errors.Count==0,errors,scene=EditorSceneManager.GetActiveScene().path,vehicles=vehicles.Select(v=>new{v.vehicleId,v.displayName,wheels=v.wheels.Length}).ToArray(),
   workers=Object.FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None).Select(w=>w.name).ToArray(),scope="Saved source references only; native gameplay, mesh contact, graph/route and performance remain separate gates"};
  Write("unity-reference-verify.json",report);return report;
 }
 public static void BuildSerialDevelopment()
 {
  RequireAuthoring();int desired=AssetDatabase.DesiredWorkerCount,standby=EditorUserSettings.standbyImportWorkerCount,idle=EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds;
  try
  {
   EditorUserSettings.standbyImportWorkerCount=0;EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds=1000;AssetDatabase.DesiredWorkerCount=1;AssetDatabase.ForceToDesiredWorkerCount();
   EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();
   // New geometry, scene references and serialized fields require a full build. No cached runtime overlay.
   AthenHill.Editor.LinuxBuild.Development();
  }
  finally{AssetDatabase.DesiredWorkerCount=desired;EditorUserSettings.standbyImportWorkerCount=standby;EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds=idle;}
 }
 public static object FitBoardingPath(YardMuleVehicle h)
 {
  if(!h||!h.haulerMechanisms)throw new InvalidOperationException("Missing current candidate");
  foreach(var pair in new[]{(h.haulerMechanisms.leftBoardingPath,-1f),(h.haulerMechanisms.rightBoardingPath,1f)})
  {if(pair.Item1.Length!=4)throw new InvalidOperationException("Expected four authored path nodes");pair.Item1[3].localPosition=new Vector3(pair.Item2*1.16f,1.36f,1.72f);EditorUtility.SetDirty(pair.Item1[3]);}
  Save();return new{ok=true,scope="Only this Hauler's final boarding-root node moved; physical treads unchanged"};
 }
 public static object RebuildMule(){YardMuleR2ParkedDisplay.RebuildBatch();return new{ok=true,scope="Targeted parked Mule R2 display rebake"};}
 public static object VerifyMule(){EditorSceneManager.OpenScene("Assets/AthenHill/Scenes/AthenHill.unity",OpenSceneMode.Single);YardMuleR2ImportReview.RunBatch();return new{ok=true,scope="Reopened Mule R2 source/display bindings"};}
 public static void RunBatch()
 {
  int code=0;
  try
  {
   RequireAuthoring();var args=Environment.GetCommandLineArgs();int at=Array.IndexOf(args,"--steps");
   foreach(string step in (at<0?"verify":args[at+1]).Split(','))
   {
    if(step!="import"&&EditorSceneManager.GetActiveScene().path!="Assets/AthenHill/Scenes/AthenHill.unity")EditorSceneManager.OpenScene("Assets/AthenHill/Scenes/AthenHill.unity",OpenSceneMode.Single);
    var h=Object.FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).SingleOrDefault(v=>v.vehicleId=="road_hauler_02");
    object result=step switch{"import"=>Import(),"install"=>Install(),"verify"=>Verify(),"survey"=>RoadHaulerRouteSurvey.Run(h),"mule_rebuild"=>RebuildMule(),"mule_verify"=>VerifyMule(),"fitpath"=>FitBoardingPath(h),"driver"=>RoadHaulerDriverAnimationAuthor.Author(h),_=>throw new InvalidOperationException("Unknown Hauler step "+step)};
    Debug.Log("Road Hauler "+step+" "+JsonConvert.SerializeObject(result));
    var json=JObject.FromObject(result);if((bool?)json["ok"]==false||(bool?)json["passed"]==false)code=2;
    if(step=="driver")Save();if(code!=0)break;
   }
  }
  catch(Exception e){Debug.LogException(e);code=1;}
  EditorApplication.Exit(code);
 }
}
