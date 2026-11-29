using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
namespace AthenHill.Editor
{
 /// Scoped saved-scene authoring. Never rebuilds the city or runs at player time.
 public static class KaraveenVehicleDelivery20261128
 {
  public const string RootName="Karaveen vehicle freight and workers (20261128)";
  public const string Art="Assets/AthenHill/Art/KaraveenVehicles20261128";
  const string ScenePath="Assets/AthenHill/Scenes/AthenHill.unity";
  const string Evidence="../evidence/vehicle_delivery/20261128/";
  const string Programme="../../art/karaveen_vehicle_delivery_20261128/";
  const int VehicleLayer=11;
  static T Load<T>(string path)where T:Object=>AssetDatabase.LoadAssetAtPath<T>(path)??throw new Exception("Missing "+path);
  static Transform Group(string name,Transform parent=null,Vector3? local=null)
  {var t=new GameObject(name).transform;t.SetParent(parent,false);if(local.HasValue)t.localPosition=local.Value;return t;}
  static Transform Node(Transform root,string key)=>root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==key||t.name=="EXPORT_"+key||t.name.StartsWith(key+".",StringComparison.Ordinal))??throw new Exception("Missing node "+key+" under "+root.name);
  static string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
  static void Record(Object o){EditorUtility.SetDirty(o);if(PrefabUtility.IsPartOfPrefabInstance(o))PrefabUtility.RecordPrefabInstancePropertyModifications(o);}
  static void Write(string name,object report){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(report,Formatting.Indented));}
  static void Save(){AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();}
  static Transform Anchor(string name,Transform parent,Vector3 local)=>Group(name,parent,local);
  static void Layer(Transform t,int layer){foreach(var child in t.GetComponentsInChildren<Transform>(true))child.gameObject.layer=layer;}
  static void EnsureFolders()
  {
   foreach(var f in new[]{"Models","Meshes","Materials","Prefabs","Clips","Audio","Workers/loader/Clips","Workers/runner/Clips","Animations"})Directory.CreateDirectory(Art+"/"+f);
   AssetDatabase.Refresh();
   var tags=new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);var layers=tags.FindProperty("layers");var layer=layers.GetArrayElementAtIndex(VehicleLayer);
   if(!string.IsNullOrEmpty(layer.stringValue)&&layer.stringValue!="WardVehicle")throw new Exception("Vehicle layer11 already used: "+layer.stringValue);
   layer.stringValue="WardVehicle";tags.ApplyModifiedPropertiesWithoutUndo();
  }
  public static object ImportAssets()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before asset authoring");EnsureFolders();
   var paths=new List<string>{Art+"/Models/YardMule.glb"};
   foreach(var key in new[]{"loader","runner"}){paths.Add(Art+"/Workers/"+key+"/worker.glb");paths.AddRange(new[]{"idle","idle_alt","walk","carry_run"}.Select(c=>Art+"/Workers/"+key+"/animations/"+c+".glb"));}
   foreach(var path in paths)
   {
    AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
    var importer=AssetImporter.GetAtPath(path)??throw new Exception("No importer "+path);var so=new SerializedObject(importer);
    var method=so.FindProperty("importSettings.animationMethod")??throw new Exception("No glTFast settings "+path);
    int value=Array.IndexOf(method.enumNames,"Legacy");if(value<0)throw new Exception("No legacy glTF import option");
    if(method.enumValueIndex!=value){method.enumValueIndex=value;so.ApplyModifiedPropertiesWithoutUndo();importer.SaveAndReimport();}
   }
   var rows=paths.Select(p=>new{path=p,objects=AssetDatabase.LoadAllAssetsAtPath(p).Length,
    clips=AssetDatabase.LoadAllAssetsAtPath(p).OfType<AnimationClip>().Select(c=>new{c.name,c.legacy,c.length}).ToArray(),
    textures=AssetDatabase.LoadAllAssetsAtPath(p).OfType<Texture2D>().Select(t=>new{t.name,t.width,t.height,format=t.format.ToString()}).ToArray()}).ToArray();
   Write("import.json",rows);return rows;
  }
  static Material Surface(string name,Color color)
  {
   var path=Art+"/Materials/"+name+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);
   if(!m){m=new Material(Shader.Find("Universal Render Pipeline/Lit"));m.name=name;m.SetColor("_BaseColor",color);m.SetFloat("_Smoothness",.18f);AssetDatabase.CreateAsset(m,path);}return m;
  }
  static GameObject Box(string name,Transform parent,Vector3 local,Vector3 size,Material mat,bool collider=true)
  {
   var g=GameObject.CreatePrimitive(PrimitiveType.Cube);g.name=name;g.transform.SetParent(parent,false);g.transform.localPosition=local;g.transform.localScale=size;
   g.GetComponent<Renderer>().sharedMaterial=mat;if(!collider)Object.DestroyImmediate(g.GetComponent<Collider>());return g;
  }
  static void CollisionBox(Transform parent,string name,Vector3 center,Vector3 size)
  {var g=Group(name,parent);var c=g.gameObject.AddComponent<BoxCollider>();c.center=center;c.size=size;g.gameObject.layer=VehicleLayer;}
  static Transform InstantiateMule(Transform parent,string name,bool originalCargo)
  {
   var model=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>(Art+"/Models/YardMule.glb"));model.name=name;model.transform.SetParent(parent,false);
   foreach(var a in model.GetComponentsInChildren<Animation>(true)){a.playAutomatically=false;a.enabled=false;}
   foreach(var a in model.GetComponentsInChildren<Animator>(true))a.enabled=false;
   var front=(Node(model.transform,"EXPORT_YM_wheel_FL").position+Node(model.transform,"EXPORT_YM_wheel_FR").position)*.5f;
   var rear=(Node(model.transform,"EXPORT_YM_wheel_RL").position+Node(model.transform,"EXPORT_YM_wheel_RR").position)*.5f;
   var delta=Vector3.ProjectOnPlane(front-rear,Vector3.up);model.transform.localRotation=Quaternion.FromToRotation(delta.normalized,parent.forward);
   front=(Node(model.transform,"EXPORT_YM_wheel_FL").position+Node(model.transform,"EXPORT_YM_wheel_FR").position)*.5f;
   rear=(Node(model.transform,"EXPORT_YM_wheel_RL").position+Node(model.transform,"EXPORT_YM_wheel_RR").position)*.5f;
   var center=parent.InverseTransformPoint((front+rear)*.5f);model.transform.localPosition-=new Vector3(center.x,0,center.z);
   if(!originalCargo)Node(model.transform,"EXPORT_YM_cargo").gameObject.SetActive(false);
   foreach(var c in model.GetComponentsInChildren<Collider>(true))c.enabled=false;
   Layer(model.transform,VehicleLayer);Record(model);return model.transform;
  }
  static WorldInteractable Post(string name,Transform parent,Vector3 position,string text,Material paint,int priority=10)
  {
   var p=Group(name,parent);p.position=position;Box("Salvaged post",p,new Vector3(0,.46f,0),new Vector3(.11f,.92f,.11f),paint,false);
   Box("Dispatch plate",p,new Vector3(0,.98f,0),new Vector3(.70f,.32f,.035f),paint,false);
   var label=Group("Readable sign",p,new Vector3(0,.99f,-.024f));label.localRotation=Quaternion.identity;
   var tm=label.gameObject.AddComponent<TextMesh>();tm.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");tm.GetComponent<MeshRenderer>().sharedMaterial=tm.font.material;tm.text=text;tm.fontSize=48;tm.characterSize=.025f;tm.anchor=TextAnchor.MiddleCenter;tm.alignment=TextAlignment.Center;tm.color=new Color(.90f,.84f,.67f);label.localScale=Vector3.one*.5f;
   var w=p.gameObject.AddComponent<WorldInteractable>();w.range=2.4f;w.priority=priority;return w;
  }
  static CargoCrateInteractable Crate(string name,Transform parent,int index,Material casing,Material iron)
  {
   var t=Group(name,parent);var main=Box("Provision case",t,new Vector3(0,.24f,0),new Vector3(.50f,.48f,.45f),casing);
   for(int side=-1;side<=1;side+=2){Box("Reinforced case edge",t,new Vector3(side*.225f,.24f,0),new Vector3(.035f,.48f,.46f),iron,false);Box("Strap",t,new Vector3(0,.24f,side*.14f),new Vector3(.515f,.495f,.025f),iron,false);}
   var label=Group("Crate number",t,new Vector3(0,.27f,-.231f));label.localRotation=Quaternion.identity;var tm=label.gameObject.AddComponent<TextMesh>();tm.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");tm.GetComponent<MeshRenderer>().sharedMaterial=tm.font.material;tm.text="PROVISIONS "+(index+1);tm.fontSize=44;tm.characterSize=.012f;tm.anchor=TextAnchor.MiddleCenter;tm.color=new Color(.9f,.86f,.7f);
   var crate=t.gameObject.AddComponent<CargoCrateInteractable>();crate.index=index;return crate;
  }
  static void ReviewCamera(Transform parent,string name,Vector3 at,Vector3 look)
  {var t=Group(name,parent);t.position=at;t.rotation=Quaternion.LookRotation(look-at);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=55;c.nearClipPlane=.05f;c.farClipPlane=1600;}
  static YardMuleVehicle Vehicle(Transform root,GameSession session,KaraveenCargoMission mission,Transform depot)
  {
   var t=Group("Driveable Yard Mule",root);t.position=depot.position;t.rotation=depot.rotation;
   var visual=InstantiateMule(t,"Mule source visuals",false);Layer(t,VehicleLayer);
   CollisionBox(t,"Chassis collision",new Vector3(0,.71f,0),new Vector3(1.22f,.50f,3.05f));
   CollisionBox(t,"Cargo deck collision",new Vector3(0,1.09f,-.97f),new Vector3(1.39f,.08f,1.32f));
   // Low operator floor, bed and frame collide; open cab/rollover space is retained.
   var body=t.gameObject.AddComponent<Rigidbody>();body.mass=700;body.interpolation=RigidbodyInterpolation.Interpolate;body.collisionDetectionMode=CollisionDetectionMode.ContinuousDynamic;
   var vehicle=t.gameObject.AddComponent<YardMuleVehicle>();vehicle.body=body;vehicle.session=session;vehicle.player=session.player;vehicle.input=session.input;vehicle.follow=session.follow;vehicle.mission=mission;vehicle.depot=depot;
   var seat=Node(visual,"YM_SOCKET_driver_hips");vehicle.seatHip=Anchor("Driver hip seat",t,t.InverseTransformPoint(seat.position));
   var wheel=Node(visual,"EXPORT_YM_steering_input");var wc=t.InverseTransformPoint(wheel.position);
   vehicle.leftHandTarget=Anchor("Left steering grip",t,wc+Vector3.left*.15f);vehicle.rightHandTarget=Anchor("Right steering grip",t,wc+Vector3.right*.15f);
   vehicle.leftHandTarget.SetParent(wheel,true);vehicle.rightHandTarget.SetParent(wheel,true);
   vehicle.leftPedal=Anchor("Left pedal target",t,new Vector3(-.18f,.81f,.60f));vehicle.rightPedal=Anchor("Right pedal target",t,new Vector3(.10f,.81f,.60f));
   vehicle.leftExit=Anchor("Left safe exit",t,new Vector3(-1.38f,0,.15f));vehicle.rightExit=Anchor("Right safe exit",t,new Vector3(1.38f,0,.15f));
   vehicle.entryStep=Anchor("Driver step",t,new Vector3(-.98f,.47f,.13f));vehicle.cameraTarget=Anchor("Driver camera focus",t,new Vector3(0,.70f,.10f));
   var entry=Anchor("Driver entry",t,new Vector3(-1.13f,.55f,.25f));vehicle.entry=entry.gameObject.AddComponent<WorldInteractable>();vehicle.entry.prompt="E · Drive Yard Mule";vehicle.entry.range=.80f;vehicle.entry.priority=50;
   vehicle.wheels=new YardMuleVehicle.WheelBinding[4];var keys=new[]{"FL","FR","RL","RR"};
   for(int i=0;i<4;i++)
   {
    var tire=Node(visual,"EXPORT_YM_wheel_"+keys[i]);var upright=Node(visual,"EXPORT_YM_upright_"+keys[i]);
    var hub=t.InverseTransformPoint(tire.position);var wheelRoot=Anchor("Wheel collider "+keys[i],t,hub);
    var collider=wheelRoot.gameObject.AddComponent<WheelCollider>();collider.radius=.42f;collider.mass=20;collider.suspensionDistance=.20f;collider.forceAppPointDistance=.24f;
    collider.suspensionSpring=new JointSpring{spring=22000,damper=3500,targetPosition=.5f};
    var friction=collider.forwardFriction;friction.extremumSlip=.35f;friction.extremumValue=1.2f;friction.asymptoteSlip=.8f;friction.asymptoteValue=.8f;friction.stiffness=1.25f;collider.forwardFriction=friction;
    friction=collider.sidewaysFriction;friction.extremumSlip=.20f;friction.extremumValue=1.0f;friction.asymptoteSlip=.5f;friction.asymptoteValue=.75f;friction.stiffness=1.5f;collider.sidewaysFriction=friction;
    vehicle.wheels[i]=new YardMuleVehicle.WheelBinding{collider=collider,visual=tire,upright=upright};
   }
   var pose=t.gameObject.AddComponent<YardMuleDriverPose>();pose.player=session.player;pose.rigRoot=session.player.visual;pose.animationRoot=session.player.actor.animationSource.transform;vehicle.driverPose=pose;
   Record(vehicle);Record(body);Record(pose);return vehicle;
  }
  static KaraveenCargoMission Mission(Transform root,GameSession session,Material paint,Material iron)
  {
   var group=Group("First provision run",root);var mission=group.gameObject.AddComponent<KaraveenCargoMission>();mission.session=session;mission.rewardCredits=30;
   var depot=Group("Mule dispatch parking datum",root);depot.position=new Vector3(83.5f,.10f,12);
   var vehicle=Vehicle(root,session,mission,depot);mission.vehicle=vehicle;mission.vehicleRoot=vehicle.transform;mission.vehicleBody=vehicle.body;
   mission.dispatch=Post("Dispatch",group,new Vector3(76.9f,0,11.8f),"KARAVEEN\nFREIGHT RUN",paint,10);mission.dispatch.prompt="E · Take a freight run";
   mission.cancelPost=Post("Dispatch release",group,new Vector3(76.9f,0,8.5f),"STAND DOWN\nFREIGHT",paint,8);mission.cancelPost.prompt="E · Release unpaid freight run";
   var rail=Anchor("Loading rail",vehicle.transform,new Vector3(0,1.0f,-.90f));mission.loadingPoint=rail.gameObject.AddComponent<WorldInteractable>();mission.loadingPoint.range=2.8f;mission.loadingPoint.priority=40;mission.loadingPoint.prompt="E · Seat crate on Mule";
   mission.receiverBay=Group("Freight receiving parking bay",group);mission.receiverBay.position=new Vector3(80,0,48);mission.receiverBayRadius=5;
   mission.receiver=Post("Freight receiving",group,new Vector3(77.0f,0,48),"FREIGHT\nRECEIVING",paint,20);mission.receiver.prompt="E · Check freight receiving";
   var bay=Group("Painted receiving bay",group);bay.position=mission.receiverBay.position;
   foreach(float x in new[]{-1.45f,1.45f})Box("Bay side marking",bay,new Vector3(x,.015f,0),new Vector3(.055f,.008f,4.8f),paint,false);
   foreach(float z in new[]{-2.4f,2.4f})Box("Bay end marking",bay,new Vector3(0,.015f,z),new Vector3(2.95f,.008f,.055f),paint,false);
   mission.sourceSlots=new Transform[3];mission.cargoSockets=new Transform[3];mission.receiverSlots=new Transform[3];mission.crates=new CargoCrateInteractable[3];
   var cargoPositions=new[]{new Vector3(-.32f,1.14f,-.70f),new Vector3(.32f,1.14f,-.70f),new Vector3(0,1.14f,-1.30f)};
   var casing=Surface("Cargo case faded green",new Color(.29f,.32f,.23f));
   for(int i=0;i<3;i++)
   {
    var source=Group("Provision source "+(i+1),group);source.position=new Vector3(77.6f,.15f,12.7f+i*.85f);mission.sourceSlots[i]=source;
    Box("Source pallet",group,new Vector3(77.6f,.07f,12.7f+i*.85f)-group.position,new Vector3(.68f,.14f,.63f),iron);
    mission.cargoSockets[i]=Anchor("Cargo seat "+(i+1),vehicle.transform,cargoPositions[i]);
    var receiver=Group("Received provision "+(i+1),group);receiver.position=new Vector3(76.1f,.15f,47.0f+i*.85f);mission.receiverSlots[i]=receiver;
    Box("Receiving pallet",group,new Vector3(76.1f,.07f,47.0f+i*.85f)-group.position,new Vector3(.68f,.14f,.63f),iron);
    var crate=Crate("Provision crate "+(i+1),source,i,casing,iron);crate.mission=mission;crate.interaction=crate.gameObject.AddComponent<WorldInteractable>();crate.interaction.range=2.1f;crate.interaction.priority=30;crate.interaction.prompt="E · Pick up provision crate";mission.crates[i]=crate;
   }
   var carry=Group("Player freight carry point",root);var follow=carry.gameObject.AddComponent<CargoCarrySocket>();follow.owner=session.player.transform;follow.heading=session.player.visual;follow.offset=new Vector3(0,.88f,.46f);mission.playerCarrySocket=carry;
   var carryPose=session.player.GetComponent<CargoCarryPose>();if(!carryPose)carryPose=session.player.gameObject.AddComponent<CargoCarryPose>();carryPose.rigRoot=session.player.visual;mission.playerCarryPose=carryPose;
   var service=Group("Mule field service",root).gameObject.AddComponent<YardMuleService>();service.session=session;service.vehicle=vehicle;service.mission=mission;
   service.repairPost=Post("Repair service",service.transform,new Vector3(74.5f,0,6.5f),"MULE\nREPAIR",paint);service.repairPost.prompt="E · Check Mule repairs";
   service.motorPost=Post("Torque motor fitting",service.transform,new Vector3(74.5f,0,9.5f),"TORQUE\nMOTOR",paint);service.motorPost.prompt="E · Upgrade torque motor · 5 scrap + 20 credits";
   service.recoveryPost=Post("Mule recovery",service.transform,new Vector3(74.5f,0,12.5f),"MULE\nRECOVERY",paint);service.recoveryPost.prompt="E · Recover parked Mule to dispatch";
   foreach(var component in new Object[]{mission,service,carryPose,follow,vehicle})Record(component);
   return mission;
  }
  static AnimationClip Clip(string worker,string name)
  {
   var path=Art+"/Workers/"+worker+"/Clips/"+name+".anim";var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
   var source=AssetDatabase.LoadAllAssetsAtPath(Art+"/Workers/"+worker+"/animations/"+name+".glb").OfType<AnimationClip>().FirstOrDefault(c=>c.legacy)??throw new Exception("No worker clip "+worker+"/"+name);
   bool created=!clip;if(created)clip=Object.Instantiate(source);clip.name="DockWorker_"+worker+"_"+name;clip.legacy=true;clip.wrapMode=WrapMode.Loop;
   // glTFast collapses a single armature scene root in the mesh import, while animation-only
   // imports retain it because they also contain Rodin's unanimated model placeholder.
   string prefix="DockWorker_"+worker+"_Armature/";
   foreach(var binding in AnimationUtility.GetCurveBindings(clip))if(binding.path.StartsWith(prefix,StringComparison.Ordinal))
   {var curve=AnimationUtility.GetEditorCurve(clip,binding);AnimationUtility.SetEditorCurve(clip,binding,null);var mapped=binding;mapped.path=binding.path.Substring(prefix.Length);AnimationUtility.SetEditorCurve(clip,mapped,curve);}
   clip.EnsureQuaternionContinuity();if(created)AssetDatabase.CreateAsset(clip,path);else EditorUtility.SetDirty(clip);return clip;
  }
  static Transform ClipHost(Transform model,AnimationClip clip)
  {
   var paths=AnimationUtility.GetCurveBindings(clip).Select(b=>b.path).Distinct().ToArray();
   return model.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>paths.All(p=>string.IsNullOrEmpty(p)||t.Find(p)))??throw new Exception("Worker clip paths do not bind "+clip.name);
  }
  static CargoWorkerLoop Worker(Transform root,string key,GameSession session,Transform source,Transform destination,Vector3[] feet,Material casing,Material iron)
  {
   var contract=JObject.Parse(File.ReadAllText("../../art/karaveen_dock_workers_20261128/worker-contract.json"))["workers"][key];
   float scale=(float)contract["uniform_visual_scale"],offset=(float)contract["visual_offset_after_scale"][1];
   var worker=Group(key=="loader"?"Karaveen dock loader":"Karaveen cargo runner",root);worker.position=feet[0];
   var gfx=Group("Rodin worker visual",worker);gfx.localScale=Vector3.one*scale;gfx.localPosition=Vector3.up*offset;
   var model=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>(Art+"/Workers/"+key+"/worker.glb"));model.transform.SetParent(gfx,false);
   foreach(var a in model.GetComponentsInChildren<Animation>(true))a.enabled=false;
   var idle=Clip(key,"idle");var walk=Clip(key,"walk");var host=ClipHost(model.transform,idle);
   if(ClipHost(model.transform,walk)!=host)throw new Exception("Worker clips bind different roots "+key);
   var animation=host.GetComponent<Animation>();if(!animation)animation=host.gameObject.AddComponent<Animation>();animation.enabled=true;animation.playAutomatically=false;animation.clip=idle;animation.cullingType=AnimationCullingType.BasedOnRenderers;
   AnimationUtility.SetAnimationClips(animation,new[]{idle,walk,Clip(key,"idle_alt"),Clip(key,"carry_run")});
   var actor=worker.gameObject.AddComponent<ActorAnimation>();actor.animationSource=animation;actor.idle=idle;actor.walk=walk;actor.talk=Clip(key,"idle_alt");actor.run=Clip(key,"carry_run");actor.walkStrideSpeed=(float)contract["walk_native_speed_mps"]*scale;actor.randomIdlePhase=true;
   var renderers=model.GetComponentsInChildren<SkinnedMeshRenderer>(true).OrderByDescending(r=>r.sharedMesh.triangles.Length).ToArray();if(renderers.Length!=2)throw new Exception("Expected2 worker LODs "+key);
   foreach(var r in renderers){r.quality=SkinQuality.Bone4;r.updateWhenOffscreen=false;r.localBounds=new Bounds(r.localBounds.center,new Vector3(2.8f,2.5f,2.8f));}
   var lod=worker.gameObject.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.14f,new Renderer[]{renderers[0]}),new LOD(.012f,new Renderer[]{renderers[1]})});lod.RecalculateBounds();
   var capsule=worker.gameObject.AddComponent<CapsuleCollider>();capsule.height=(float)contract["target_height_m"];capsule.radius=.26f;capsule.center=Vector3.up*capsule.height*.5f;
   var rb=worker.gameObject.AddComponent<Rigidbody>();rb.isKinematic=true;rb.useGravity=false;
   Layer(worker,8);
   var pose=worker.gameObject.AddComponent<CargoCarryPose>();pose.rigRoot=model.transform;pose.bodyFrame=worker;pose.gripsFollowActorFacing=true;pose.leftOffset=new Vector3(-.27f,.26f,-.14f);pose.rightOffset=new Vector3(.27f,.26f,-.14f);pose.blendSeconds=.18f;
   var socket=Group(key+" carry point",root);var socketFollow=socket.gameObject.AddComponent<CargoCarrySocket>();socketFollow.owner=worker;socketFollow.heading=worker;socketFollow.offset=new Vector3(0,.90f,.48f);
   var prop=Crate(key+" handled freight",root,0,casing,iron);prop.enabled=false;foreach(var c in prop.GetComponentsInChildren<Collider>(true))c.enabled=false;
   var loop=worker.gameObject.AddComponent<CargoWorkerLoop>();loop.session=session;loop.actor=actor;loop.carryPose=pose;loop.crate=prop.transform;loop.carrySocket=socket;loop.sourceSeat=source;loop.destinationSeat=destination;loop.startDelay=key=="loader"?1:5;loop.speed=.75f;loop.workBendDegrees=22;loop.groundMask=~(1<<8);
   var route=Group(key+" authored foot route",root);loop.route=feet.Select((p,i)=>{var t=Group(key+" route "+i,route);t.position=p;return t;}).ToArray();
   idle.SampleAnimation(host.gameObject,0);foreach(var o in new Object[]{actor,animation,pose,loop,socketFollow,lod,capsule,rb})Record(o);
   return loop;
  }
  static void StaticBatch(Transform model)
  {
   var sources=model.GetComponentsInChildren<MeshFilter>(false).Where(f=>f.sharedMesh&&f.GetComponent<MeshRenderer>()&&f.GetComponent<MeshRenderer>().enabled).ToArray();
   var materials=sources.SelectMany(f=>f.GetComponent<MeshRenderer>().sharedMaterials).Distinct().ToArray();var group=Group("Editable static display batches",model);
   foreach(var material in materials)
   {
    var combines=new List<CombineInstance>();foreach(var f in sources){var mats=f.GetComponent<MeshRenderer>().sharedMaterials;for(int i=0;i<Mathf.Min(mats.Length,f.sharedMesh.subMeshCount);i++)if(mats[i]==material)combines.Add(new CombineInstance{mesh=f.sharedMesh,subMeshIndex=i,transform=model.worldToLocalMatrix*f.transform.localToWorldMatrix});}
    var mesh=new Mesh{name="DisplayMule_"+material.name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};mesh.CombineMeshes(combines.ToArray(),true,true);mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();var path=Art+"/Meshes/"+mesh.name.Replace('/','_')+".asset";AssetDatabase.CreateAsset(mesh,path);
    var t=Group(material.name,group);t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=material;
   }
   foreach(var f in sources)f.GetComponent<Renderer>().enabled=false;
  }
  static void Workers(Transform root,GameSession session,Material casing,Material iron)
  {
   var group=Group("Karaveen working freight crew",root);var parked=Group("Parked dock Mule",group);parked.position=new Vector3(73,0,17);
   var source=InstantiateMule(parked,"Dock Mule source visuals",false);StaticBatch(source);
   CollisionBox(parked,"Parked chassis",new Vector3(0,.71f,0),new Vector3(1.22f,.50f,3.05f));CollisionBox(parked,"Parked cargo deck",new Vector3(0,1.09f,-.97f),new Vector3(1.39f,.08f,1.32f));
   var a=Group("Loader supply seat",group);a.position=new Vector3(72.0f,.65f,14.0f);var b=Group("Loader bed seat",group);b.position=new Vector3(72.63f,1.14f,16.35f);
   Box("Loader stock support",group,new Vector3(72,.32f,14),new Vector3(.70f,.64f,.65f),iron);
   Worker(group,"loader",session,a,b,new[]{new Vector3(71.45f,0,14),new Vector3(71.45f,0,16.75f),new Vector3(71.95f,0,16.75f)},casing,iron);
   a=Group("Runner supply seat",group);a.position=new Vector3(75.1f,.65f,14.8f);b=Group("Runner bed seat",group);b.position=new Vector3(73.37f,1.14f,16.35f);
   Box("Runner stock support",group,new Vector3(75.1f,.32f,14.8f),new Vector3(.70f,.64f,.65f),iron);
   Worker(group,"runner",session,a,b,new[]{new Vector3(74.55f,0,14.8f),new Vector3(74.55f,0,16.75f),new Vector3(74.05f,0,16.75f)},casing,iron);
  }
  public static object InstallLive()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before authoring");
   if(GameObject.Find(RootName))throw new Exception("Vehicle layer already exists; use scoped reference/animation repair, not reinstallation");
   if(!GameObject.Find("Ward Karaveen arrival yard (20261128)")||!GameObject.Find("Ward Freight receiving and stores (20261128)"))throw new Exception("Requires delivered districts source");
   EnsureFolders();var root=Group(RootName);var session=Object.FindAnyObjectByType<GameSession>();if(!session||!session.player)throw new Exception("No current GameSession/player");
   var paint=Surface("Faded dispatch ochre",new Color(.36f,.22f,.075f));var iron=Surface("Weathered freight metal",new Color(.15f,.16f,.14f));
   var mission=Mission(root,session,paint,iron);Workers(root,session,Surface("Dock cargo green",new Color(.26f,.30f,.22f)),iron);
   var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var row in new[]{("km_dispatch",new Vector3(76.8f,0,11.0f)),("km_mule_entry",new Vector3(82.0f,0,12.3f)),("km_receiving",new Vector3(77,0,47.0f)),("km_workers",new Vector3(70.3f,0,15.5f))}){if(bridge.landmarks.Find(row.Item1))throw new Exception("Landmark already exists "+row.Item1);Group(row.Item1,bridge.landmarks).position=row.Item2;}
   var cameras=Group("Vehicle delivery review cameras",root);ReviewCamera(cameras,"cam_mule_dispatch",new Vector3(88.5f,2.2f,17),new Vector3(83.5f,1.15f,12));ReviewCamera(cameras,"cam_mule_workers",new Vector3(69,1.8f,18),new Vector3(73,1.1f,16));ReviewCamera(cameras,"cam_mule_receiving",new Vector3(85,2.1f,53),new Vector3(79,1.1f,48));
   AuthorAnimationsLive();Save();var report=new{ok=true,root=RootName,mission=mission.name,workers=Object.FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None).Select(w=>w.name).ToArray(),removedGroundClusters=0,route="X80,Z12–48"};Write("install.json",report);return report;
  }
  public static object AuthorAnimationsLive()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before animation authoring");
   var mission=GameObject.Find(RootName)?.GetComponentInChildren<KaraveenCargoMission>()??throw new Exception("Missing vehicle mission");
   var player=mission.session.player;var driver=mission.vehicle.driverPose;
   var cargo=KaraveenCargoAnimationAuthor.BuildAll(player,mission,Art+"/Animations/PlayerCargo");
   YardMuleDriverAnchorCalibration.Calibrate(mission.vehicle,player);
   driver.SetVehicleForPreview(mission.vehicle,player);
   var transforms=player.GetComponentsInChildren<Transform>(true);var positions=transforms.Select(t=>t.localPosition).ToArray();var rotations=transforms.Select(t=>t.localRotation).ToArray();
   try
   {
    player.transform.SetPositionAndRotation(driver.SeatedRootPosition,mission.vehicle.seatHip.rotation);
    if(player.visual)player.visual.rotation=mission.vehicle.seatHip.rotation;
    var clips=KaraveenCargoAnimationAuthor.BuildDriverClips(player,driver.animationRoot,Art+"/Animations/PlayerDriving",driver.PreviewPose);
    driver.enterClip=clips[0];driver.seatedClip=clips[1];driver.exitClip=clips[2];Record(driver);
   }
   finally{for(int i=0;i<transforms.Length;i++){transforms[i].localPosition=positions[i];transforms[i].localRotation=rotations[i];}}
   Save();var report=new{ok=true,cargoClips=new[]{cargo.pickupLow,cargo.carryBox,cargo.placeLow,cargo.loadBed,cargo.unloadBed}.Select(c=>new{c.name,c.length,bindings=AnimationUtility.GetCurveBindings(c).Length}),driverClips=new[]{driver.enterClip,driver.seatedClip,driver.exitClip}.Select(c=>new{c.name,c.length,bindings=AnimationUtility.GetCurveBindings(c).Length})};Write("animation-authoring.json",report);return report;
  }
  public static object Verify()
  {
   var root=GameObject.Find(RootName)??throw new Exception("Missing installed vehicle layer");var errors=new List<string>();var vehicles=root.GetComponentsInChildren<YardMuleVehicle>(true);if(vehicles.Length!=1)errors.Add("Expected one driveable Mule");
   foreach(var v in vehicles){if(v.wheels.Length!=4||v.wheels.Any(w=>w==null||!w.collider||!w.visual))errors.Add("Wheel bindings incomplete");if(!v.seatHip||!v.driverPose||!v.entry||!v.depot||!v.driverPose.enterClip||!v.driverPose.seatedClip||!v.driverPose.exitClip)errors.Add("Driver references incomplete");if(v.GetComponentsInChildren<MeshRenderer>(true).Any(r=>r.sharedMaterials.Any(m=>!m)))errors.Add("Missing Mule material");}
   var mission=root.GetComponentInChildren<KaraveenCargoMission>();if(!mission||mission.crates.Length!=3||mission.crates.Any(c=>!c)||!mission.playerAnimation||!mission.playerAnimation.HasAuthoredClips)errors.Add("Cargo mission incomplete");
   var workers=root.GetComponentsInChildren<CargoWorkerLoop>();if(workers.Length!=2)errors.Add("Expected two dock workers");foreach(var w in workers){if(!w.Ready||!w.actor.idle||!w.actor.walk)errors.Add("Worker references incomplete "+w.name);var smrs=w.GetComponentsInChildren<SkinnedMeshRenderer>(true);if(smrs.Length!=2||smrs[0].bones.Any(b=>!b))errors.Add("Worker skin invalid "+w.name);}
   var report=new{ok=errors.Count==0,errors,scene=EditorSceneManager.GetActiveScene().path,vehicles=vehicles.Length,workers=workers.Length};Write("verify.json",report);return report;
  }
  public static object FinishLive()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before saved-scene finishing");
   var root=GameObject.Find(RootName).transform;var v=root.GetComponentInChildren<YardMuleVehicle>();
   v.entry.range=.80f;v.entry.priority=50;v.entryPriority=50;Record(v.entry);Record(v);
   FinishLettering(false);
   v.depot.position=new Vector3(83.5f,.10f,12);v.transform.position=v.depot.position;if(v.body)v.body.position=v.depot.position;Record(v.depot);Record(v.transform);
   var entry=Object.FindAnyObjectByType<AthenDebugBridge>().landmarks.Find("km_mule_entry");entry.position=new Vector3(82,0,12.3f);Record(entry);
   foreach(var w in root.GetComponentsInChildren<CargoWorkerLoop>())
   {w.carryPose.bodyFrame=w.transform;w.carryPose.gripsFollowActorFacing=true;w.carryPose.leftOffset=new Vector3(-.27f,.26f,-.14f);w.carryPose.rightOffset=new Vector3(.27f,.26f,-.14f);w.carrySocket.GetComponent<CargoCarrySocket>().offset=new Vector3(0,.90f,.48f);Record(w.carryPose);Record(w.carrySocket.GetComponent<CargoCarrySocket>());}
   if(!v.motorAudio){v.motorAudio=v.gameObject.AddComponent<AudioSource>();v.motorAudio.clip=Load<AudioClip>(Art+"/Audio/mule-electric-drive.wav");v.motorAudio.loop=true;v.motorAudio.playOnAwake=false;v.motorAudio.spatialBlend=1;v.motorAudio.volume=0;v.motorAudio.minDistance=3;v.motorAudio.maxDistance=25;Record(v.motorAudio);Record(v);}
   Save();var survey=YardMuleRouteReadOnlySurvey.Survey(v.transform);Write("route-live-survey.json",survey);return Verify();
  }
  static object FinishLettering(bool save)
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before lettering authoring");
   var root=GameObject.Find(RootName).transform;
   var material=Load<Material>("Assets/AthenHill/Art/Checkpoint/Lettering.mat");
   if(material.shader.name!="Athen Hill/Checkpoint Lettering")throw new Exception("Expected depth-tested, back-culled world lettering");
   var labels=root.GetComponentsInChildren<TextMesh>(true).Where(t=>t.name=="Crate number"||t.name=="Readable sign").ToArray();
   foreach(var text in labels)
   {
    text.transform.localRotation=Quaternion.identity;
    var renderer=text.GetComponent<MeshRenderer>();renderer.sharedMaterial=material;renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
    Record(text.transform);Record(renderer);
    var back=text.transform.parent.Find(text.name+" reverse");
    if(!back){var copy=Object.Instantiate(text.gameObject,text.transform.parent,false);copy.name=text.name+" reverse";back=copy.transform;}
    var position=text.transform.localPosition;position.z=-position.z;back.localPosition=position;back.localRotation=Quaternion.Euler(0,180,0);back.localScale=text.transform.localScale;
    var backText=back.GetComponent<TextMesh>();backText.text=text.text;var backRenderer=back.GetComponent<MeshRenderer>();backRenderer.sharedMaterial=material;backRenderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
    Record(back);Record(backText);Record(backRenderer);
   }
   if(save)Save();var report=new{ok=true,frontLabels=labels.Length,reverseLabels=labels.Length,material=AssetDatabase.GetAssetPath(material),depthTest="LEqual",culling="Back"};Write("lettering-authoring.json",report);return report;
  }
  public static object FinishLetteringLive()=>FinishLettering(true);
  public static object InstallVoicesLive()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before voice authoring");EnsureFolders();
   var root=GameObject.Find(RootName).transform;var mission=root.GetComponentInChildren<KaraveenCargoMission>();
   var node=root.Find("Karaveen dispatch radio");if(!node)node=Group("Karaveen dispatch radio",root);
   var voice=node.GetComponent<KaraveenMissionVoice>();if(!voice)voice=node.gameObject.AddComponent<KaraveenMissionVoice>();
   var source=node.GetComponent<AudioSource>();if(!source)source=node.gameObject.AddComponent<AudioSource>();
   source.playOnAwake=false;source.loop=false;source.spatialBlend=0;source.volume=1;source.priority=70;
   var city=Object.FindAnyObjectByType<CityAudio>();voice.effectsBus=city?city.confirmation:null;
   if(voice.effectsBus)source.outputAudioMixerGroup=voice.effectsBus.outputAudioMixerGroup;
   var manifest=JObject.Parse(File.ReadAllText("../../art/karaveen_freight_voice_20261128/manifest.json"));
   voice.lines=manifest["lines"].Select(j=>new KaraveenMissionVoice.Line{key=(string)j["key"],text=(string)j["text"],clip=Load<AudioClip>(Art+"/Audio/MissionVoices/"+(string)j["key"]+".wav")}).ToArray();
   voice.session=mission.session;voice.mission=mission;voice.source=source;mission.voice=voice;
   foreach(var o in new Object[]{voice,source,mission})Record(o);Save();
   var report=new{ok=voice.lines.Length==7&&voice.lines.All(l=>l.clip&&!string.IsNullOrEmpty(l.text)),provider="ElevenLabs",speaker=voice.speaker,lines=voice.lines.Select(l=>new{l.key,l.text,seconds=l.clip.length,l.clip.channels,l.clip.frequency,asset=AssetDatabase.GetAssetPath(l.clip)})};Write("voice-authoring.json",report);return report;
  }
  public static void CloseLive(){Save();EditorApplication.delayCall+=()=>EditorApplication.Exit(0);}
  public static void BuildSerialDevelopment()
  {
   int desired=AssetDatabase.DesiredWorkerCount;int standby=EditorUserSettings.standbyImportWorkerCount;int idle=EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds;
   try{EditorUserSettings.standbyImportWorkerCount=0;EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds=1000;AssetDatabase.DesiredWorkerCount=1;AssetDatabase.ForceToDesiredWorkerCount();EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();if(Environment.GetEnvironmentVariable("MULE_SCRIPTS_ONLY")=="1")BuildScriptsOnlyDevelopment();else LinuxBuild.Development();}
   finally{AssetDatabase.DesiredWorkerCount=desired;EditorUserSettings.standbyImportWorkerCount=standby;EditorUserSettings.idleImportWorkerShutdownDelayMilliseconds=idle;}
  }
  public static void BuildScriptsOnlyDevelopment()
  {
   if(EditorApplication.isPlaying)throw new Exception("Exit Play before building");
   // Unity requires a full player first. Refuse to ignore any pending serialized data change.
   var freeze=JObject.Parse(File.ReadAllText(Evidence+"source-r10-freeze.json"));
   using(var hash=System.Security.Cryptography.SHA256.Create())foreach(var row in freeze["files"])
   {
    string path=(string)row["path"];if(path.EndsWith(".cs",StringComparison.Ordinal))continue;
    string actual=BitConverter.ToString(hash.ComputeHash(File.ReadAllBytes("../../"+path))).Replace("-","").ToLowerInvariant();
    if(actual!=(string)row["sha256"])throw new Exception("Serialized input changed since full R10 build: "+path);
   }
   if(!File.Exists("Builds/LinuxDevelopment/AthenHill.x86_64"))throw new Exception("Full R10 player missing");
   var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{ScenePath},locationPathName="Builds/LinuxDevelopment/AthenHill.x86_64",target=BuildTarget.StandaloneLinux64,options=BuildOptions.Development|BuildOptions.BuildScriptsOnly});
   Write("build/scripts-only-build.json",new{result=result.summary.result.ToString(),errors=result.summary.totalErrors,warnings=result.summary.totalWarnings,seconds=result.summary.totalTime.TotalSeconds,bytes=result.summary.totalSize,fullPlayer="mule-r10-clear-apron",serializedInputsUnchanged=true});
   if(result.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)throw new Exception("Scripts-only build failed");
  }
  public static void RunBatch()
  {
   int code=0;try{var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");foreach(var step in (i<0?"verify":args[i+1]).Split(',')){if(step!="import"&&EditorSceneManager.GetActiveScene().path!=ScenePath)EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Single);object report=step switch{"import"=>ImportAssets(),"install"=>InstallLive(),"verify"=>Verify(),_=>throw new Exception("Unknown step "+step)};Debug.Log("Karaveen vehicle "+step+" "+JsonConvert.SerializeObject(report));if(step=="verify"&&!((bool)JObject.FromObject(report)["ok"]))code=2;}}catch(Exception e){Debug.LogException(e);code=1;}EditorApplication.Exit(code);
  }
 }
}
