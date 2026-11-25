using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace AthenHill
{
 /// The wrist device (the Anchor) on the body, on both weapon rigs and on the held first-person arm.
 /// 24 Nov 2026 (ashfall_interface_20261124, ARCHITECTURE 3.3): the 0.65 s glance became a held pose. While a personal
 /// application is open AnchorController.Raise01 lifts the colonist's left forearm into the lower left of the view, back
 /// of the wrist toward the eye, and holds it there; it lowers when the state leaves the personal applications. The
 /// first-person arm is a clone of the pistol view model's arms rig drawn by the overlay camera; it is reset to its
 /// rest pose before every solve, its fingers get a relaxed curl after the solve, its glove and arm-guard copies follow
 /// the worn armour, and the device on it exposes its Emitter for the projection beam.
 /// The device model is Resources/Anchor/AnchorDevice when that exists, otherwise Resources/Lattice/WristProcessor.
 [DefaultExecutionOrder(620)]
 [DisallowMultipleComponent]
 public sealed class LatticeWristVisuals:MonoBehaviour
 {
  const string ResourcePath="Lattice/WristProcessor";
  const string AnchorDevicePath="Anchor/AnchorDevice";
  /// Optional mount data for the Anchor device (a JSON TextAsset; see AttachData).
  const string AttachPath="Anchor/AnchorDeviceAttach";
  const string EmitterName="Emitter";
  /// Where the projection's light edge leaves the device (anchor-composition/SHOT.md 2.1): a child of this name on the
  /// model wins; otherwise one is made on the upper rim (the cyan light bar, or AnchorTuning.beamEdge).
  const string BeamEdgeName="BeamEdge";
  const string InstanceName="Lattice wrist processor";
  // Measured dorsal direction in the hero rig's left forearm bind frame.
  static readonly Vector3 Dorsal=new Vector3(.864f,0,.503f).normalized;
  static readonly string[] FingerNames={"index","middle","ring","pinky","thumb"};
  GameSession session;
  Action<float> shellReveal;
  PlayerCombat combat;
  PlayerWeaponPose weaponPose;
  FirstPersonViewModel pistol,rifle;
  Camera overlay;
  ArmChain body,viewArm,rightArm;
  GameObject processor,bodyProcessor,pistolProcessor,rifleProcessor,checkProcessor,checkRoot;
  Transform pistolArms,rifleArms,emitter,beamEdge;
  bool attemptedAsset,anchorDevice,bodyHidden,emitterMade,beamEdgeMade;
  // Measured on the held device in its own frame: the cyan light bar (AnchorGlowCyan) and the screen glass (AnchorGlass).
  Bounds barBounds,glassBounds;
  bool barFound,glassFound;
  string deviceAsset;
  Transform head;
  bool bodyPoseApplied;
  int lastFit=-1;
  float held;
  Quaternion savedBodyUpper,savedBodyFore,savedBodyHand;
  RestPose rest;
  readonly List<Transform> fingers=new List<Transform>();
  readonly List<Quaternion> fingerRest=new List<Quaternion>();
  readonly List<Vector2> fingerCurl=new List<Vector2>();   // (degrees factor, thumb ? 1 : 0)
  readonly List<int> fingerDigit=new List<int>(),fingerJoint=new List<int>();   // 0 index .. 3 little, 4 thumb; joint 0-2
  readonly List<Quaternion> fingerStraight=new List<Quaternion>();   // straightened rest (StraightenFingerRest)
  readonly List<float> fingerStraightened=new List<float>();         // degrees the straightening removed, per finger (QA)
  readonly List<GameObject> armourSources=new List<GameObject>(),armourCopies=new List<GameObject>();
  // Each digit's first and second joints (0 index .. 3 little, 4 thumb), cached when the fingers are collected (review-2
  // finding 18: they were looked up by name every frame while the arm was held).
  readonly Transform[] digitBase=new Transform[5],digitNext=new Transform[5];
  // The digits DrawFingersTogether turns toward the middle finger (a static array: no allocation per frame).
  static readonly int[] TogetherDigits={0,2,3};
  const string FlatShaderPath="Interface/Shaders/AnchorFlat";
  // The held arm's proportions (ARCHITECTURE 3.3, task a3-shot): the clone's own scale before armScale, and the scale and
  // strap fit applied this frame.
  Vector3 rigBaseScale=Vector3.one;
  float armScaleApplied=1,strapApplied=1,strapBlendApplied=-1;
  readonly List<MeshFilter> strapFilters=new List<MeshFilter>();
  readonly List<Mesh> strapSources=new List<Mesh>(),strapCopies=new List<Mesh>();
  readonly List<Vector3> strapV=new List<Vector3>(),strapN=new List<Vector3>();
  readonly List<Vector4> strapT=new List<Vector4>();

  /// The held pose is up (any part of it): kept under the old key name for the native checks.
  public bool CheckActive=>held>0;
  /// The first-person arm is shown (old key name kept).
  public bool FirstPersonCheckVisible=>checkRoot&&checkRoot.activeSelf;
  public bool ArmShown=>FirstPersonCheckVisible;
  /// The device's projector lens on the held arm (its lamp and glow; null until the arm exists).
  public Transform Emitter=>emitter;
  /// The beam's light edge on the device's upper rim (null until the arm exists): its +Z runs along the device.
  public Transform BeamEdge=>beamEdge;
  /// World length of the light edge when it is the measured cyan bar (0 = use AnchorTuning.emitterWidth).
  public float BeamEdgeLength=>beamEdgeMade&&barFound&&Tuning.beamEdgeFromBar&&checkProcessor?barBounds.size.z*Mathf.Abs(checkProcessor.transform.lossyScale.z):0;
  public float Held=>held;
  /// The middle of the device's screen on the held arm (world), for QA.
  Vector3 FacePoint=>checkProcessor?checkProcessor.transform.TransformPoint(glassFound?new Vector3(glassBounds.center.x,glassBounds.max.y,glassBounds.center.z):new Vector3(0,.01f,0)):Vector3.zero;

  public object NativeSnapshot()
  {
   bool Visible(GameObject item)=>item&&item.activeInHierarchy;
   bool Mounted(GameObject item)=>item&&item.transform.parent&&item.transform.parent.name=="LeftForeArm";
   var camera=pistol?pistol.viewCamera:rifle?rifle.viewCamera:null;
   var screen=camera&&checkProcessor?camera.WorldToViewportPoint(checkProcessor.transform.position):Vector3.zero;
   var emitterScreen=camera&&emitter?camera.WorldToViewportPoint(emitter.position):Vector3.zero;
   int copiesShown=0;foreach(var c in armourCopies)if(c&&c.activeSelf)copiesShown++;
   // The held arm's joints in lens space (metres: x right, y up, z forward), for tuning the pose against concept 1.
   float[] LensAt(Vector3 world)
   {
    if(!camera)return null;
    var p=camera.transform.InverseTransformPoint(world);
    return new[]{p.x,p.y,p.z};
   }
   float[] Lens(Transform t)=>t?LensAt(t.position):null;
   float[] ViewportAt(Vector3 world)
   {
    if(!camera)return null;
    var p=camera.WorldToViewportPoint(world);
    return new[]{p.x,p.y,p.z};
   }
   bool shownArm=viewArm.Valid&&FirstPersonCheckVisible;
   object arm=shownArm?new
   {
    shoulder=Lens(viewArm.Upper),elbow=Lens(viewArm.Fore),wrist=Lens(viewArm.Hand),
    knuckles=Lens(HandEnd()),device=Lens(checkProcessor?checkProcessor.transform:null),emitter=Lens(emitter),
    beamEdge=Lens(beamEdge),face=checkProcessor?LensAt(FacePoint):null,
    elbowViewport=ViewportAt(viewArm.Fore.position),wristViewport=ViewportAt(viewArm.Hand.position),
    knucklesViewport=HandEnd()?ViewportAt(HandEnd().position):null,
    // match-reference shot: the roll the first pass asked of the forearm, the share the upper arm took, the forearm's
    // own roll in the last pass (degrees), and the back of the wrist's angle from the line to the eye.
    rollFirst=float.IsNaN(rollFirst)?(float?)null:rollFirst,upperRoll=upperRollApplied,forearmRoll=rollLast,
    faceToEye=checkProcessor&&camera?(float?)Vector3.Angle(checkProcessor.transform.up,camera.transform.position-checkProcessor.transform.position):null,
    upperLength=Vector3.Distance(viewArm.Upper.position,viewArm.Fore.position),
    foreLength=Vector3.Distance(viewArm.Fore.position,viewArm.Hand.position)
   }:null;
   return new
   {
    active=CheckActive,firstPerson=FirstPersonCheckVisible,overlay=overlay&&overlay.enabled,
    body=Visible(bodyProcessor),pistol=Visible(pistolProcessor),rifle=Visible(rifleProcessor),
    bodyMounted=Mounted(bodyProcessor),pistolMounted=Mounted(pistolProcessor),rifleMounted=Mounted(rifleProcessor),
    checkMounted=Mounted(checkProcessor),armourFit=lastFit,blend=held,
    viewport=new[]{screen.x,screen.y,screen.z},
    // 24 Nov 2026 (Anchor rig): additive keys.
    held,bodyPosed=bodyPoseApplied,bodyShadowOnly=bodyHidden,device=deviceAsset,anchorDevice,
    emitter=emitter!=null,emitterViewport=new[]{emitterScreen.x,emitterScreen.y,emitterScreen.z},
    fingers=fingers.Count,fingerStraightened=fingerStraightened.ToArray(),armourCopies=armourCopies.Count,armourCopiesShown=copiesShown,restBones=rest!=null?rest.Count:0,
    arm,cover=SurfaceCover(),deviceLights=lights.Count,deviceTriangles=Triangles(checkProcessor?checkProcessor:bodyProcessor),
    // anchor-composition (24 Nov 2026): the beam's light edge on the device's upper rim, and the device's screen.
    beamEdge=beamEdge!=null,beamEdgeMade,beamEdgeLocal=beamEdge?new[]{beamEdge.localPosition.x,beamEdge.localPosition.y,beamEdge.localPosition.z}:null,
    beamEdgeLength=BeamEdgeLength,beamEdgeViewport=shownArm&&beamEdge?ViewportAt(beamEdge.position):null,
    faceViewport=shownArm&&checkProcessor?ViewportAt(FacePoint):null,
    // review-2 (25 Nov 2026): the arm's tint (armGrade 1 and 2), the QA flat colour, and the thumb's and the index's
    // first joints on screen (the thumb lies along the index).
    armTint=new[]{appliedTint.r,appliedTint.g,appliedTint.b},armFlat=flatApplied,tintSlots=tintSlots.Count,
    thumbViewport=shownArm&&digitNext[4]?ViewportAt(digitNext[4].position):null,
    indexViewport=shownArm&&digitNext[0]?ViewportAt(digitNext[0].position):null,
    // task a3-shot (25 Nov 2026): the arm's scale about the wrist and the strap's cross-section scale this frame, the
    // forearm skin's cross-sections (does the forearm widen toward the wrist, and is that the roll's twist?) and the
    // hand's thumb tip and fingertips on screen.
    armScale=armScaleApplied,strapScale=strapApplied,sections=shownArm&&Tuning.qaSections?ForearmSections():null,
    thumbTipViewport=shownArm&&DigitTip(4)?ViewportAt(DigitTip(4).position):null,
    fingertipsViewport=shownArm?FingertipsViewport(ViewportAt):null,
    bar=barFound?new{min=new[]{barBounds.min.x,barBounds.min.y,barBounds.min.z},max=new[]{barBounds.max.x,barBounds.max.y,barBounds.max.z}}:null,
    glass=glassFound?new{min=new[]{glassBounds.min.x,glassBounds.min.y,glassBounds.min.z},max=new[]{glassBounds.max.x,glassBounds.max.y,glassBounds.max.z}}:null
   };
  }

  // QA (24 Nov 2026, owner: "the arm is in front of the projection"): how much of the held arm, its armour copies and
  // the device lies over the projected surface on screen. Every renderer under the held rig is sampled (skinned meshes
  // baked in their current pose), projected through the overlay camera and tested against the surface's projected
  // outline (the quad less the beam cut, from AnchorController.ViewportOutline; anchor-composition). inside > 0 means
  // some part of the arm or device covers the workspace. Cached for a quarter second (QA players only).
  Mesh coverBake;
  float coverAt=-1;
  object coverCache;
  readonly List<Vector3> coverVertices=new List<Vector3>();
  readonly Vector3[] coverQuad=new Vector3[5];
  object SurfaceCover()
  {
   if(Time.unscaledTime-coverAt<.25f)return coverCache;
   coverAt=Time.unscaledTime;
   coverCache=null;
   var anchor=AnchorController.Current;
   var camera=anchor?anchor.OverlayCamera:null;
   if(!camera||!checkRoot||!checkRoot.activeInHierarchy||!anchor.SurfaceShown||!anchor.ViewportOutline(coverQuad))return null;
   int inside=0,sampled=0;float minGap=float.MaxValue;
   var parts=new List<object>();
   float near=camera.nearClipPlane+.005f;
   if(!coverBake)coverBake=new Mesh{name="Anchor cover bake",hideFlags=HideFlags.DontSave};
   foreach(var renderer in checkRoot.GetComponentsInChildren<Renderer>(false))
   {
    if(!renderer.enabled)continue;
    int partInside=0,partSampled=0;float partGap=float.MaxValue;
    Matrix4x4 toWorld;
    // BakeMesh with useScale true leaves the vertices in the renderer's local space (scale not baked in), so they go
    // to the world through its full localToWorldMatrix. Until 25 Nov 2026 they went through TRS(position, rotation, 1),
    // which dropped the clone's scale: the arm's vertices landed off the drawn arm and the read-out listed hundreds
    // 'inside' the outline that the pixel test never saw (verify-0 item 12, task a3-shot).
    if(renderer is SkinnedMeshRenderer skin){skin.BakeMesh(coverBake,true);coverBake.GetVertices(coverVertices);toWorld=skin.transform.localToWorldMatrix;}
    else{var filter=renderer.GetComponent<MeshFilter>();if(!filter||!filter.sharedMesh||!filter.sharedMesh.isReadable)continue;filter.sharedMesh.GetVertices(coverVertices);toWorld=renderer.transform.localToWorldMatrix;}
    int step=Mathf.Max(1,coverVertices.Count/4000);
    for(int i=0;i<coverVertices.Count;i+=step)
    {
     var v=camera.WorldToViewportPoint(toWorld.MultiplyPoint3x4(coverVertices[i]));
     // Only what is drawn: in front of the near plane and inside the frame.
     if(v.z<near||v.x<0||v.x>1||v.y<0||v.y>1)continue;
     partSampled++;
     float gap=QuadGap(v);
     if(gap<0)partInside++;
     partGap=Mathf.Min(partGap,gap);
    }
    sampled+=partSampled;inside+=partInside;minGap=Mathf.Min(minGap,partGap);
    if(partSampled>0)parts.Add(new{name=renderer.name,inside=partInside,sampled=partSampled,minGapPixels=partGap*Screen.height,lossyScale=renderer.transform.lossyScale.x});
   }
   coverCache=new{inside,sampled,minGapPixels=minGap==float.MaxValue?(float?)null:minGap*Screen.height,parts};
   return coverCache;
  }

  /// Signed distance in viewport height units from a viewport point to the surface's outline (a convex polygon;
  /// negative inside).
  float QuadGap(Vector3 v)
  {
   float aspect=Screen.height>0?(float)Screen.width/Screen.height:1;
   var p=new Vector2(v.x*aspect,v.y);
   float sign=0,best=float.MaxValue;bool outside=false;
   int n=coverQuad.Length;
   for(int i=0;i<n;i++)
   {
    var a=new Vector2(coverQuad[i].x*aspect,coverQuad[i].y);var b=new Vector2(coverQuad[(i+1)%n].x*aspect,coverQuad[(i+1)%n].y);
    var e=b-a;float cross=e.x*(p.y-a.y)-e.y*(p.x-a.x);
    if(sign==0)sign=Mathf.Sign(cross);else if(Mathf.Sign(cross)!=sign&&cross!=0)outside=true;
    float t=Mathf.Clamp01(Vector2.Dot(p-a,e)/Mathf.Max(1e-8f,e.sqrMagnitude));
    best=Mathf.Min(best,Vector2.Distance(p,a+e*t));
   }
   return outside?best:-best;
  }

  /// Triangles in a device instance's meshes, and its textures' sizes (QA: what the import produced).
  static object Triangles(GameObject device)
  {
   if(!device)return null;
   int triangles=0;var textures=new List<string>();
   foreach(var filter in device.GetComponentsInChildren<MeshFilter>(true))
   {
    var mesh=filter.sharedMesh;if(!mesh)continue;
    for(int i=0;i<mesh.subMeshCount;i++)triangles+=(int)(mesh.GetIndexCount(i)/3);
   }
   foreach(var renderer in device.GetComponentsInChildren<Renderer>(true))
    foreach(var m in renderer.sharedMaterials)
    {
     if(!m)continue;
     foreach(var id in m.GetTexturePropertyNameIDs())
     {
      var tex=m.GetTexture(id);
      if(tex){var entry=tex.name+" "+tex.width+"x"+tex.height+" "+(tex is Texture2D t2?t2.format.ToString():tex.GetType().Name);if(!textures.Contains(entry))textures.Add(entry);}
     }
    }
   return new{triangles,textures};
  }

  /// The middle finger's first joint of the held arm (the knuckles), or the hand when the rig has no finger bones.
  Transform HandEnd()
  {
   if(!viewArm.Valid)return null;
   return digitBase[1]?digitBase[1]:viewArm.Hand;
  }

  public void Bind(GameSession owner,Action<float> setShellOpacity=null)
  {
   session=owner;
   shellReveal=setShellOpacity;
   combat=owner&&owner.player?owner.player.GetComponent<PlayerCombat>():null;
   weaponPose=combat?combat.GetComponentInChildren<PlayerWeaponPose>(true):null;
   // The workspace reveal is the projection's own (the shader's unfold); the modal itself stays opaque.
   shellReveal?.Invoke(1);
  }

  AnchorTuning Tuning=>AnchorController.Current?AnchorController.Current.Tuning:defaults??=AnchorTuning.Load();
  AnchorTuning defaults;

  void Update()=>RestoreBody();

  void LateUpdate()
  {
   if(!session||!session.player)return;
   BindHardware();
   if(!bodyProcessor)return;
   var follow=session.follow;
   bool worn=session.Character?.Equipped("implant_wrist")!=null;
   SetWorn(bodyProcessor,worn);
   // The body's device is added after FollowCamera collected the renderers it hides, so it hides itself the same way.
   SetBodyHidden(follow&&follow.PlayerHidden);
   SetWorn(pistolProcessor,worn);
   SetWorn(rifleProcessor,worn);
   ApplyFit();
   var anchor=AnchorController.Current;
   // Cyan while projecting, amber while idle (the Anchor device only; the old prop has no such slots).
   lights.Apply(anchor&&anchor.Visible?anchor.Unfold01:0,Tuning);
   held=worn&&anchor&&!PhotoMode.Active?anchor.Raise01:0;
   if(held<=0||!combat||!combat.Health||!combat.Health.Alive)
   {
    held=0;
    ShowCheck(false);
    return;
   }
   // The body's own left arm follows in its shadow (third person and first person), unless it holds a weapon.
   bool bodyBusy=combat.Armed&&weaponPose&&weaponPose.Weight>.12f;
   if(!bodyBusy)PoseBody(held);
   if(!PoseFirstPerson(held))ShowCheck(false);
  }

  void BindHardware()
  {
   if(bodyProcessor||!combat||session.Device==null)return;
   if(!attemptedAsset)
   {
    attemptedAsset=true;
    processor=Resources.Load<GameObject>(AnchorDevicePath);
    anchorDevice=processor;
    if(!processor)processor=Resources.Load<GameObject>(ResourcePath);
    deviceAsset=anchorDevice?AnchorDevicePath:processor?ResourcePath:null;
    if(anchorDevice)ReadAttachData();
   }
   if(!processor)return;
   var actor=session.player.actor;
   var root=actor&&actor.animationSource?actor.animationSource.transform:session.player.visual;
   body=ArmChain.Left(root);
   if(!body.Valid)return;
   head=Find(root,"Head");
   bodyProcessor=Attach(body,processor,Tuning,anchorDevice);

   pistol=combat.viewModel;
   rifle=combat.rifleViewModel;
   var pistolRig=pistol?pistol.GetComponent<ViewModelArmsRig>():null;
   var rifleRig=rifle?rifle.GetComponent<ViewModelArmsRig>():null;
   pistolArms=pistolRig?pistolRig.arms:null;
   rifleArms=rifleRig?rifleRig.arms:null;
   overlay=pistol?pistol.overlayCamera:rifle?rifle.overlayCamera:null;
   pistolProcessor=Attach(ArmChain.Left(pistolArms),processor,Tuning,anchorDevice);
   rifleProcessor=Attach(ArmChain.Left(rifleArms),processor,Tuning,anchorDevice);
   lights.Clear();
   lights.Register(bodyProcessor);
   lights.Register(pistolProcessor);
   lights.Register(rifleProcessor);
  }

  /// The Anchor device's lights (24 Nov 2026): the cyan bars, the mark and the projector lens are lit while the Anchor
  /// projects, the amber lamps while it is idle. The emissive slots keep their authored colour; their brightness is set
  /// per renderer and sub-mesh through property blocks (glTFast's emissiveFactor), normalised so the brightest channel
  /// equals the tuned level: the overlay camera draws the first-person device without tonemapping, where the file's
  /// review strengths (3-6) would clip to white.
  sealed class DeviceLights
  {
   static readonly int EmissiveFactor=Shader.PropertyToID("emissiveFactor");
   struct Slot{public Renderer renderer;public int index;public Color unit;public bool lamp;}
   readonly List<Slot> slots=new List<Slot>();
   // Made on first use: this object is a field of a MonoBehaviour, and Unity refuses to create a property block from a
   // MonoBehaviour's constructor (seen in the player: the whole component failed to load).
   MaterialPropertyBlock blockStore;
   MaterialPropertyBlock block=>blockStore??=new MaterialPropertyBlock();
   float applied=-1;int revision=-1;
   public int Count=>slots.Count;
   public void Clear(){slots.Clear();applied=-1;}
   public void Register(GameObject device)
   {
    if(!device)return;
    foreach(var renderer in device.GetComponentsInChildren<Renderer>(true))
    {
     var materials=renderer.sharedMaterials;
     for(int i=0;i<materials.Length;i++)
     {
      var m=materials[i];if(!m)continue;
      bool glow=m.name.StartsWith("AnchorGlowCyan",StringComparison.Ordinal)||m.name.StartsWith("AnchorScreenMark",StringComparison.Ordinal)||m.name.StartsWith("AnchorEmitter",StringComparison.Ordinal);
      bool lamp=m.name.StartsWith("AnchorLampAmber",StringComparison.Ordinal);
      if(!glow&&!lamp||!m.HasProperty(EmissiveFactor))continue;
      var c=m.GetColor(EmissiveFactor);
      float peak=Mathf.Max(c.r,Mathf.Max(c.g,c.b));
      if(peak<=1e-4f)continue;
      slots.Add(new Slot{renderer=renderer,index=i,unit=new Color(c.r/peak,c.g/peak,c.b/peak,1),lamp=lamp});
     }
    }
    applied=-1;
   }
   /// projecting: 0 idle .. 1 projecting.
   public void Apply(float projecting,AnchorTuning t)
   {
    if(slots.Count==0||t==null)return;
    if(Mathf.Abs(projecting-applied)<.002f&&revision==t.Revision)return;
    applied=projecting;revision=t.Revision;
    float glow=Mathf.Lerp(t.deviceGlowIdle,t.deviceGlowOn,projecting),lampLevel=Mathf.Lerp(t.deviceLampIdle,t.deviceLampProjecting,projecting);
    foreach(var s in slots)
    {
     if(!s.renderer)continue;
     s.renderer.GetPropertyBlock(block,s.index);
     block.SetColor(EmissiveFactor,s.unit*(s.lamp?lampLevel:glow));
     s.renderer.SetPropertyBlock(block,s.index);
    }
   }
  }
  readonly DeviceLights lights=new DeviceLights();

  /// Mount data for the Anchor device, measured by the device work (art/ashfall_interface_20261124/device/attach.json),
  /// shipped as Resources/Anchor/AnchorDeviceAttach.json. Missing keys keep the tuning values.
  [Serializable] class AttachData { public float wristFraction=-1,scale=-1; public float[] offset,euler; }
  void ReadAttachData()
  {
   var text=Resources.Load<TextAsset>(AttachPath);
   if(!text)return;
   AttachData data=null;
   try{data=JsonUtility.FromJson<AttachData>(text.text);}
   catch(ArgumentException e){Debug.LogWarning("Anchor device attach data unreadable: "+e.Message);}
   if(data==null)return;
   var t=Tuning;
   if(data.wristFraction>0)t.deviceWristFraction=data.wristFraction;
   if(data.scale>0)t.deviceScale=data.scale;
   if(data.offset!=null&&data.offset.Length==3)t.deviceOffset=new Vector3(data.offset[0],data.offset[1],data.offset[2]);
   if(data.euler!=null&&data.euler.Length==3)t.deviceEuler=new Vector3(data.euler[0],data.euler[1],data.euler[2]);
  }

  static void SetWorn(GameObject wearable,bool visible)
  {
   if(wearable&&wearable.activeSelf!=visible)wearable.SetActive(visible);
  }

  void SetBodyHidden(bool hidden)
  {
   if(bodyHidden==hidden||!bodyProcessor)return;
   bodyHidden=hidden;
   foreach(var renderer in bodyProcessor.GetComponentsInChildren<Renderer>(true))
    renderer.shadowCastingMode=hidden?ShadowCastingMode.ShadowsOnly:ShadowCastingMode.On;
  }

  /// The mount. The Anchor device (Resources/Anchor/AnchorDevice) goes where the device work measured it on this rig
  /// (AnchorTuning.deviceMountPosition / deviceMountEuler under LeftForeArm, from attach.json; the bone's scale carries
  /// the body's 0.9585). The old prop keeps the rule it was built for: a share of the way from elbow to wrist, model +Z
  /// along the forearm toward the fingers, model +Y to the measured back of the forearm. Then the device's own offset,
  /// rotation and scale, and (Fit) the armour fit.
  static GameObject Attach(ArmChain arm,GameObject prefab,AnchorTuning t,bool anchorModel)
  {
   if(!arm.Valid||!prefab)return null;
   var instance=Instantiate(prefab,arm.Fore);
   instance.name=InstanceName;
   if(anchorModel)MountAnchor(instance.transform,t,0);
   else
   {
    Vector3 axis=arm.Fore.InverseTransformPoint(arm.Hand.position).normalized;
    var mount=Quaternion.LookRotation(axis,Dorsal);
    instance.transform.localPosition=axis*(arm.Hand.localPosition.magnitude*t.deviceWristFraction)+mount*t.deviceOffset;
    instance.transform.localRotation=mount*Quaternion.Euler(t.deviceEuler);
    instance.transform.localScale=Vector3.one*Mathf.Max(.01f,t.deviceScale);
   }
   foreach(var child in instance.GetComponentsInChildren<Transform>(true))child.gameObject.layer=arm.Fore.gameObject.layer;
   if(arm.Fore.gameObject.layer==LayerMask.NameToLayer("ViewModel"))
    foreach(var renderer in instance.GetComponentsInChildren<Renderer>(true))
     renderer.shadowCastingMode=ShadowCastingMode.Off;
   return instance;
  }

  /// The Anchor device's transform under LeftForeArm for an armour fit (0 bare, 1 gloves, 2 arm guards): the measured
  /// mount, then the device's cross-section (X across, Y up; not its length) scaled about the forearm's axis, which lies
  /// deviceAxisDepth under the module's underside, so strap, cuff and module ride over what is worn.
  /// armScale (task a3-shot): the scale of the arm the device sits on (the held arm's armScale; 1 elsewhere). The mount's
  /// position scales with the arm, so the device stays seated on the scaled forearm; its own size is counter-scaled, so it
  /// keeps its measured size.
  public static void MountAnchor(Transform device,AnchorTuning t,int fit,float armScale=1)
  {
   var mount=Quaternion.Euler(t.deviceMountEuler)*Quaternion.Euler(t.deviceEuler);
   float s=FitScale(t,fit);
   float scale=Mathf.Max(.01f,t.deviceScale);
   float arm=Mathf.Max(.1f,armScale);
   device.localRotation=mount;
   device.localPosition=t.deviceMountPosition+mount*(t.deviceOffset+new Vector3(0,t.deviceAxisDepth*(s-1),0));
   device.localScale=new Vector3(s*scale,s*scale,scale)/arm;
  }

  static float FitScale(AnchorTuning t,int fit)=>fit==2?Mathf.Max(.5f,t.deviceFitArms):fit==1?Mathf.Max(.5f,t.deviceFitHands):1;

  /// The held arm's scale about the wrist (AnchorTuning.armScale, kept to a sane range).
  public static float HeldArmScale(AnchorTuning t)=>t==null?1:Mathf.Clamp(t.armScale,.4f,1.25f);

  /// A point of the Anchor device (device frame) in the forearm bone's frame, mounted for an armour fit, at the arm's own
  /// size: what MountAnchor's transform does to it with armScale 1.
  public static Vector3 DevicePointInBone(AnchorTuning t,int fit,Vector3 point)
  {
   var mount=Quaternion.Euler(t.deviceMountEuler)*Quaternion.Euler(t.deviceEuler);
   float s=FitScale(t,fit),scale=Mathf.Max(.01f,t.deviceScale);
   return t.deviceMountPosition+mount*(t.deviceOffset+new Vector3(0,t.deviceAxisDepth*(s-1),0))+mount*Vector3.Scale(new Vector3(s*scale,s*scale,scale),point);
  }

  /// The strap's cross-section scale at a height y in the device frame (metres; the module's underside at 0, the strap
  /// below it): 1 on and above the underside, k from blend below it, eased between, so strap and module stay joined.
  public static float StrapScale(float y,float k,float blend)
  {
   if(y>=0)return 1;
   float x=Mathf.Clamp01(-y/Mathf.Max(1e-5f,blend));
   x=x*x*(3-2*x);
   return Mathf.Lerp(1,k,x);
  }

  /// A device point with the strap fitted: across (x) and up (y) scaled by StrapScale about the module's underside, along
  /// the forearm (z) kept.
  public static Vector3 StrapPoint(Vector3 p,float k,float blend)
  {
   float s=StrapScale(p.y,k,blend);
   return new Vector3(p.x*s,p.y*s,p.z);
  }

  /// Scales the held clone uniformly about a world point (the wrist): every bone, the skin and the armour copies.
  void ScaleAbout(Transform rig,Vector3 pivot,float s)
  {
   rig.localScale=rigBaseScale*s;
   rig.position=pivot+(rig.position-pivot)*s;
  }

  /// After the solve at the clone's own size: armScale about the wrist, then the arm moved so the device's light edge
  /// is where the unscaled pose puts it (bare when fitHoldsLight, so a glove or arm-guard fit does not move it either).
  void HoldDevicePlace(AnchorTuning t,Transform rig)
  {
   float s=HeldArmScale(t);
   armScaleApplied=s;
   bool scaled=Mathf.Abs(s-1)>1e-4f;
   if(!anchorDevice||!checkProcessor||!checkProcessor.transform.parent)
   {
    if(scaled)ScaleAbout(rig,viewArm.Hand.position,s);
    return;
   }
   var bone=checkProcessor.transform.parent;
   var edge=beamEdge?beamEdge.localPosition:Vector3.zero;
   var reference=bone.TransformPoint(DevicePointInBone(t,t.fitHoldsLight?0:lastFit,edge));
   if(scaled)ScaleAbout(rig,viewArm.Hand.position,s);
   if(!scaled&&!(t.fitHoldsLight&&lastFit>0))return;
   var actual=beamEdge?beamEdge.position:checkProcessor.transform.position;
   rig.position+=reference-actual;
  }

  /// The strap of the held device fitted to the scaled wrist (armScale x strapFit; task a3-shot): its meshes are
  /// replaced by copies whose vertices below the module's underside are scaled across the forearm (StrapPoint); the
  /// module keeps its shape. Re-made only when the factor changes; the shared meshes of the other devices are untouched.
  void FitStrap(AnchorTuning t)
  {
   if(!anchorDevice||!checkProcessor)return;
   float k=Mathf.Clamp(HeldArmScale(t)*Mathf.Clamp(t.strapFit,.5f,1.3f),.3f,1.5f);
   float blend=Mathf.Max(.0005f,t.strapBlend);
   if(Mathf.Abs(k-strapApplied)<1e-4f&&Mathf.Abs(blend-strapBlendApplied)<1e-6f)return;
   if(strapFilters.Count==0)
    foreach(var f in checkProcessor.GetComponentsInChildren<MeshFilter>(true))
     if(f.sharedMesh&&f.sharedMesh.isReadable){strapFilters.Add(f);strapSources.Add(f.sharedMesh);strapCopies.Add(null);}
   var root=checkProcessor.transform;
   for(int i=0;i<strapFilters.Count;i++)
   {
    var f=strapFilters[i];if(!f)continue;
    if(Mathf.Abs(k-1)<1e-4f){f.sharedMesh=strapSources[i];continue;}
    var copy=strapCopies[i];
    if(!copy){copy=Instantiate(strapSources[i]);copy.name=strapSources[i].name+" (strap fit)";copy.hideFlags=HideFlags.DontSave;strapCopies[i]=copy;}
    // the mesh's own frame to the device's frame (the module's underside at the origin, +Y out of the back of the forearm)
    var toDevice=root.worldToLocalMatrix*f.transform.localToWorldMatrix;
    var fromDevice=toDevice.inverse;
    var source=strapSources[i];
    source.GetVertices(strapV);source.GetNormals(strapN);source.GetTangents(strapT);
    for(int v=0;v<strapV.Count;v++)
    {
     var p=toDevice.MultiplyPoint3x4(strapV[v]);
     float s=StrapScale(p.y,k,blend);
     strapV[v]=fromDevice.MultiplyPoint3x4(new Vector3(p.x*s,p.y*s,p.z));
     if(v<strapN.Count)
     {
      var n=toDevice.MultiplyVector(strapN[v]);
      strapN[v]=fromDevice.MultiplyVector(new Vector3(n.x/s,n.y/s,n.z)).normalized;
     }
     if(v<strapT.Count)
     {
      var tg=strapT[v];var d=toDevice.MultiplyVector(new Vector3(tg.x,tg.y,tg.z));
      d=fromDevice.MultiplyVector(new Vector3(d.x*s,d.y*s,d.z)).normalized;
      strapT[v]=new Vector4(d.x,d.y,d.z,tg.w);
     }
    }
    copy.SetVertices(strapV);
    if(strapN.Count==strapV.Count)copy.SetNormals(strapN);
    if(strapT.Count==strapV.Count)copy.SetTangents(strapT);
    copy.RecalculateBounds();
    f.sharedMesh=copy;
   }
   strapApplied=k;strapBlendApplied=blend;
  }

  /// How far a point of the device (device frame) moves in the forearm bone's frame when the device is fitted over
  /// gloves (fit 1) or arm guards (fit 2) instead of the bare arm: the cross-section scale about the forearm axis lifts the
  /// light edge on the upper rim by about a centimetre with arm guards (anchor-composition, 24 Nov 2026).
  public static Vector3 FitLift(AnchorTuning t,int fit,Vector3 point)
  {
   var mount=Quaternion.Euler(t.deviceMountEuler)*Quaternion.Euler(t.deviceEuler);
   float s=FitScale(t,fit),scale=Mathf.Max(.01f,t.deviceScale);
   var fitted=mount*(t.deviceOffset+new Vector3(0,t.deviceAxisDepth*(s-1),0))+mount*Vector3.Scale(new Vector3(s*scale,s*scale,scale),point);
   var bare=mount*t.deviceOffset+mount*(point*scale);
   return fitted-bare;
  }

  int fitRevision=-1;
  void ApplyFit()
  {
   int fit=session.Character?.Equipped("armour_arms")!=null?2:session.Character?.Equipped("armour_hands")!=null?1:0;
   // The Anchor device's mount and fit are tuning values, so a dev.anchor.set re-applies them.
   int revision=anchorDevice&&AnchorController.Current?AnchorController.Current.Tuning.Revision:0;
   if(lastFit==fit&&fitRevision==revision)return;
   lastFit=fit;
   fitRevision=revision;
   Fit(bodyProcessor,fit);
   Fit(pistolProcessor,fit);
   Fit(rifleProcessor,fit);
   Fit(checkProcessor,fit);
  }

  void Fit(GameObject wearable,int fit)
  {
   if(!wearable)return;
   if(anchorDevice){MountAnchor(wearable.transform,Tuning,fit,wearable==checkProcessor?HeldArmScale(Tuning):1);return;}
   float strapScale=fit==2?1.31f:fit==1?1.08f:1;
   var strap=Find(wearable.transform,"Wrist strap");
   if(strap)strap.localScale=new Vector3(strapScale,strapScale,1);
   var housing=Find(wearable.transform,"Controller housing");
   if(housing)housing.localPosition=Vector3.up*(fit==2?.018f:fit==1?.003f:0);
  }

  void BuildCheckRig()
  {
   if(checkRoot||!overlay)return;
   // The pistol arms rig is separate from the gun. Clone it under an inactive root; this component owns its motion.
   Transform source=pistolArms?pistolArms:rifleArms;
   if(!source)return;
   checkRoot=new GameObject("First-person Lattice check");
   checkRoot.transform.SetParent(transform,false);
   checkRoot.SetActive(false);
   var rig=Instantiate(source,checkRoot.transform);
   rig.localScale=source.lossyScale;
   rigBaseScale=rig.localScale;
   rig.localPosition=Vector3.zero;
   rig.localRotation=Quaternion.identity;
   // Nothing on the clone runs on its own: no clip, no grip, no IK, no mirror (the copies are driven below).
   foreach(var component in rig.GetComponentsInChildren<Behaviour>(true))component.enabled=false;
   rest=new RestPose(rig);

   viewArm=ArmChain.Left(rig);
   rightArm=ArmChain.Right(rig);
   var existing=viewArm.Valid?Find(viewArm.Fore,InstanceName):null;
   checkProcessor=existing?existing.gameObject:Attach(viewArm,processor,Tuning,anchorDevice);
   Fit(checkProcessor,lastFit);
   lights.Register(checkProcessor);
   emitter=checkProcessor?Find(checkProcessor.transform,EmitterName):null;
   if(!emitter&&checkProcessor)
   {
    emitterMade=true;
    emitter=new GameObject(EmitterName).transform;
    emitter.SetParent(checkProcessor.transform,false);
    emitter.localPosition=Tuning.emitterOffset;
    emitter.gameObject.layer=checkProcessor.layer;
   }
   if(checkProcessor)
   {
    // The light edge (anchor-composition/SHOT.md 2.1): the model's own BeamEdge when it has one; otherwise one made on
    // the upper rim and placed on every pose (PlaceBeamEdge). The device's Emitter, its lights and the mark are left as
    // they are.
    barFound=SubMeshBounds(checkProcessor,"AnchorGlowCyan",out barBounds);
    glassFound=SubMeshBounds(checkProcessor,"AnchorGlass",out glassBounds);
    beamEdge=Find(checkProcessor.transform,BeamEdgeName);
    if(!beamEdge)
    {
     beamEdgeMade=true;
     beamEdge=new GameObject(BeamEdgeName).transform;
     beamEdge.SetParent(checkProcessor.transform,false);
     beamEdge.gameObject.layer=checkProcessor.layer;
    }
   }
   CollectFingers(viewArm.Hand);
   MapArmourCopies(source,rig);
   CollectTintSlots(rig);
   // The emitter light reaches only renderers carrying its rendering layer: the held arm, its armour and the device.
   int bit=Mathf.Clamp(Tuning.lightRenderingLayer,0,31);
   foreach(var renderer in rig.GetComponentsInChildren<Renderer>(true))renderer.renderingLayerMask|=1u<<bit;
  }

  /// Straight fingers as the base for the curl (match-reference shot, 24 Nov 2026): the clone's finger rest is whatever
  /// the source rig held when it was cloned unless the bind poses validate (the pistol rig's support hand is a grip), so
  /// a relaxed curl on top of it still read as a fist. Each finger's joints are turned, in order from the knuckle, by
  /// the shortest arc that lines the joint up with the bone before it (the first joint with its metacarpal, from the
  /// hand to the knuckle); the shortest arc between two directions of a finger curled about +X is a turn about +X, so the
  /// curl axis is kept. The thumb is left as it is. Recorded as local rotations, so any later hand pose carries them.
  void StraightenFingerRest(Transform hand)
  {
   fingerStraight.Clear();fingerStraightened.Clear();
   if(!hand)return;
   rest?.Apply();
   for(int i=0;i<fingers.Count;i++){fingerStraight.Add(fingers[i]?fingers[i].localRotation:Quaternion.identity);}
   for(int digit=0;digit<5;digit++)
   {
    float removed=0;
    // The thumb keeps its base (it sets where the thumb lies); its two outer joints are straightened like the fingers'.
    for(int joint=digit==4?1:0;joint<3;joint++)
    {
     int i=FingerIndex(digit,joint),next=FingerIndex(digit,joint+1);
     if(i<0||!fingers[i])continue;
     var b=fingers[i];
     var before=joint==0?b.position-hand.position:b.position-fingers[FingerIndex(digit,joint-1)].position;
     Vector3 along;
     if(next>=0&&fingers[next])along=fingers[next].position-b.position;
     else{var kid=b.childCount>0?b.GetChild(0):null;if(!kid)continue;along=kid.position-b.position;}
     if(before.sqrMagnitude<1e-10f||along.sqrMagnitude<1e-10f)continue;
     removed+=Vector3.Angle(along,before);
     b.rotation=Quaternion.FromToRotation(along,before)*b.rotation;
     fingerStraight[i]=b.localRotation;
    }
    fingerStraightened.Add(removed);
   }
   rest?.Apply();
  }

  int FingerIndex(int digit,int joint)
  {
   for(int i=0;i<fingers.Count;i++)if(fingerDigit[i]==digit&&fingerJoint[i]==joint)return i;
   return -1;
  }

  void CollectFingers(Transform hand)
  {
   fingers.Clear();fingerRest.Clear();fingerCurl.Clear();fingerDigit.Clear();fingerJoint.Clear();
   if(!hand)return;
   foreach(var t in hand.GetComponentsInChildren<Transform>(true))
   {
    string name=t.name;
    if(!name.EndsWith("_l",StringComparison.Ordinal))continue;
    int finger=Array.FindIndex(FingerNames,f=>name.StartsWith(f+"_0",StringComparison.Ordinal));
    if(finger<0)continue;
    int joint=name.Contains("_01_")?0:name.Contains("_02_")?1:name.Contains("_03_")?2:-1;
    if(joint<0)continue;
    bool thumb=finger==4;
    // Joint shares: the middle joint bends most (each finger's own curl is AnchorTuning.fingerCurls).
    float factor=thumb?new[]{1f,.8f,.6f}[joint]:new[]{1f,1.25f,.8f}[joint];
    fingers.Add(t);fingerRest.Add(rest!=null?rest.LocalRotation(t):t.localRotation);fingerCurl.Add(new Vector2(factor,thumb?1:0));
    fingerDigit.Add(finger);fingerJoint.Add(joint);
   }
   for(int digit=0;digit<5;digit++)
   {
    int b=FingerIndex(digit,0),n=FingerIndex(digit,1);
    digitBase[digit]=b>=0?fingers[b]:null;
    digitNext[digit]=n>=0?fingers[n]:null;
   }
   StraightenFingerRest(hand);
  }

  /// The pistol rig's ViewModelArmourMirror sits on its weapon mount, outside the cloned arms rig, so the clone's glove
  /// and arm-guard copies would never switch on. Every mirror entry whose copy lives under the cloned source is mapped to
  /// the clone's copy by path and driven from the same third-person piece.
  void MapArmourCopies(Transform source,Transform clone)
  {
   armourSources.Clear();armourCopies.Clear();
   var mirrors=new List<ViewModelArmourMirror>();
   if(pistol)mirrors.AddRange(pistol.GetComponentsInChildren<ViewModelArmourMirror>(true));
   if(rifle)mirrors.AddRange(rifle.GetComponentsInChildren<ViewModelArmourMirror>(true));
   foreach(var mirror in mirrors)
    for(int i=0;i<mirror.mirrors.Length&&i<mirror.sources.Length;i++)
    {
     var copy=mirror.mirrors[i];
     if(!copy||!copy.transform.IsChildOf(source))continue;
     var path=PathFrom(source,copy.transform);
     var twin=path!=null?clone.Find(path):null;
     if(twin&&!armourCopies.Contains(twin.gameObject)){armourSources.Add(mirror.sources[i]);armourCopies.Add(twin.gameObject);}
    }
  }

  // The held arm's base colours (review-2 finding 2): every material slot of the clone's renderers (skin, armour copies,
  // device) that has a base colour, with its authored value; the tint multiplies it through property blocks. glTFast's
  // shader graphs name it baseColorFactor, URP Lit _BaseColor.
  struct TintSlot{public Renderer renderer;public int index,id;public Color color;}
  static readonly int BaseColorFactorId=Shader.PropertyToID("baseColorFactor"),BaseColorId=Shader.PropertyToID("_BaseColor");
  readonly List<TintSlot> tintSlots=new List<TintSlot>();
  Color appliedTint=Color.white;
  MaterialPropertyBlock tintBlockStore;
  MaterialPropertyBlock TintBlock=>tintBlockStore??=new MaterialPropertyBlock();

  void CollectTintSlots(Transform rig)
  {
   tintSlots.Clear();appliedTint=Color.white;
   foreach(var renderer in rig.GetComponentsInChildren<Renderer>(true))
   {
    var materials=renderer.sharedMaterials;
    for(int i=0;i<materials.Length;i++)
    {
     var m=materials[i];if(!m)continue;
     int id=m.HasProperty(BaseColorFactorId)?BaseColorFactorId:m.HasProperty(BaseColorId)?BaseColorId:0;
     if(id==0)continue;
     tintSlots.Add(new TintSlot{renderer=renderer,index=i,id=id,color=m.GetColor(id)});
    }
   }
  }

  /// The tint standing in for the scene's grade (armGrade 1) or added to it (armGrade 2): lerp(armTintNight, armTintDay,
  /// ambient), written only when it changes.
  void ApplyTint(AnchorTuning t)
  {
   var anchor=AnchorController.Current;
   var tint=t.armGrade==1||t.armGrade==2?Color.Lerp(t.armTintNight,t.armTintDay,anchor?anchor.Ambient01:1):Color.white;
   tint.a=1;
   if(Mathf.Abs(tint.r-appliedTint.r)<.002f&&Mathf.Abs(tint.g-appliedTint.g)<.002f&&Mathf.Abs(tint.b-appliedTint.b)<.002f)return;
   appliedTint=tint;
   var block=TintBlock;
   foreach(var s in tintSlots)
   {
    if(!s.renderer)continue;
    s.renderer.GetPropertyBlock(block,s.index);
    block.SetColor(s.id,new Color(s.color.r*tint.r,s.color.g*tint.g,s.color.b*tint.b,s.color.a));
    s.renderer.SetPropertyBlock(block,s.index);
   }
  }

  /// The arm's tint this frame (QA).
  public Color ArmTint=>appliedTint;

  // QA (review-2 finding 9): the held arm drawn in one flat, unlit colour while qaArmFlat has alpha > 0.
  Material flatMaterial;
  bool flatApplied;
  readonly List<Renderer> flatRenderers=new List<Renderer>();
  readonly List<Material[]> flatSaved=new List<Material[]>();
  static readonly int FlatColorId=Shader.PropertyToID("_Color");

  void ApplyQaFlat(AnchorTuning t)
  {
   bool want=t.qaArmFlat.a>0&&checkRoot;
   if(want)
   {
    if(!flatMaterial)
    {
     var shader=Resources.Load<Shader>(FlatShaderPath);
     if(!shader)return;
     flatMaterial=new Material(shader){name="Anchor QA flat arm",hideFlags=HideFlags.DontSave};
    }
    flatMaterial.SetColor(FlatColorId,new Color(t.qaArmFlat.r,t.qaArmFlat.g,t.qaArmFlat.b,1));
   }
   if(want==flatApplied)return;
   if(want)
   {
    flatRenderers.Clear();flatSaved.Clear();
    foreach(var renderer in checkRoot.GetComponentsInChildren<Renderer>(true))
    {
     var materials=renderer.sharedMaterials;
     flatRenderers.Add(renderer);flatSaved.Add(materials);
     var flat=new Material[materials.Length];
     for(int i=0;i<flat.Length;i++)flat[i]=flatMaterial;
     renderer.sharedMaterials=flat;
    }
   }
   else
   {
    for(int i=0;i<flatRenderers.Count;i++)if(flatRenderers[i])flatRenderers[i].sharedMaterials=flatSaved[i];
    flatRenderers.Clear();flatSaved.Clear();
   }
   flatApplied=want;
  }

  /// The QA flat colour is on the held arm (QA).
  public bool ArmFlat=>flatApplied;

  static string PathFrom(Transform root,Transform t)
  {
   var parts=new List<string>();
   for(var e=t;e&&e!=root;e=e.parent)parts.Insert(0,e.name);
   return parts.Count>0?string.Join("/",parts):null;
  }

  bool PoseFirstPerson(float raise)
  {
   BuildCheckRig();
   var camera=pistol?pistol.viewCamera:rifle?rifle.viewCamera:null;
   if(!camera||!viewArm.Valid||!checkRoot)return false;
   var t=Tuning;
   var lens=camera.transform;
   Transform rig=viewArm.Root;
   var target=Vector3.Lerp(lens.TransformPoint(t.wristLow),lens.TransformPoint(t.wristTarget),raise);
   var pole=lens.TransformDirection(t.elbowPole);
   // The forearm turns at most forearmRollLimit degrees from the IK's own twist (pronation and supination); whatever
   // the back of the wrist still needs is taken by the upper arm about its own axis (humeral rotation, at the shoulder,
   // off screen), so the elbow does not twist like a wrapper. Solved in up to three passes, each from the rest pose.
   float limit=Mathf.Clamp(t.forearmRollLimit,0,90),upper=0,need=0;
   rollFirst=float.NaN;
   for(int pass=0;pass<3;pass++)
   {
    PlaceRig(t,lens,rig);
    viewArm.Pose(target,pole,lens.position-target,lens.up,1,t.handStraighten,t.dorsalUp,t.handBend,upper,out need);
    if(pass==0)rollFirst=need;
    float excess=need-Mathf.Clamp(need,-limit,limit);
    if(Mathf.Abs(excess)<.5f)break;
    upper+=excess;
   }
   upperRollApplied=upper;rollLast=need;
   PoseHand(t);
   CurlFingers(t);
   // A device without its own Emitter child gets one at the tuned offset (kept live, so dev.anchor.set can move it).
   if(emitterMade&&emitter)emitter.localPosition=t.emitterOffset;
   PlaceBeamEdge(t,lens);
   // The arm's proportions and the armour fit (ARCHITECTURE 3.3; task a3-shot): the clone is scaled about the wrist by
   // armScale, the device keeps its size (its mount is counter-scaled) and the arm is moved under it so its light edge,
   // and the workspace placed from it, stays where the unscaled bare arm puts it. Worn gloves or arm guards widen the
   // device and lift its light edge; the same move takes that lift out (fitHoldsLight).
   HoldDevicePlace(t,rig);
   FitStrap(t);
   for(int i=0;i<armourCopies.Count;i++)
   {
    var copy=armourCopies[i];bool on=armourSources[i]&&armourSources[i].activeSelf;
    if(copy&&copy.activeSelf!=on)copy.SetActive(on);
   }
   ApplyQaFlat(t);
   ApplyTint(t);
   ShowCheck(true);
   if(overlay)overlay.fieldOfView=camera.fieldOfView;
   return true;
  }

  // The roll the first pass asked of the forearm, the upper arm's share and the forearm's own roll in the last pass (QA).
  float rollFirst=float.NaN,rollLast,upperRollApplied;

  /// From the rest pose (the IK and the forearm roll are incremental): the cloned rig at the lens, its left shoulder at
  /// the tuned lens point, the unused right arm pointed down and out of the frustum (both arms share the skin).
  void PlaceRig(AnchorTuning t,Transform lens,Transform rig)
  {
   rest?.Apply();
   checkRoot.transform.SetPositionAndRotation(lens.position,lens.rotation);
   rig.localPosition=Vector3.zero;
   // the body turned about the left shoulder (rigEuler: keeps the right shoulder out of the frame when the arm is scaled)
   rig.localRotation=Quaternion.Euler(t.rigEuler);
   // the solve is made at the clone's own size; armScale is applied about the wrist afterwards (HoldDevicePlace)
   rig.localScale=rigBaseScale;
   rig.position+=lens.TransformPoint(t.shoulder)-viewArm.Upper.position;
   if(rightArm.Valid)rightArm.PointAway(lens.TransformDirection(t.rightArmAway));
  }

  /// The made light edge, on every pose: the cyan bar's outer edge, top and middle (beamEdgeFromBar) or the tuned
  /// beamEdge, on whichever side of the device is higher in the view (this survives glTFast's X mirror; the roll of at
  /// most dorsalUp degrees never flips it). Its +Z runs along the device.
  void PlaceBeamEdge(AnchorTuning t,Transform lens)
  {
   if(!beamEdgeMade||!beamEdge||!checkProcessor)return;
   var edge=barFound&&t.beamEdgeFromBar?new Vector3(Mathf.Max(Mathf.Abs(barBounds.min.x),Mathf.Abs(barBounds.max.x)),barBounds.max.y+t.beamEdgeLift,barBounds.center.z):t.beamEdge;
   beamEdge.localPosition=HigherRimPoint(checkProcessor.transform,edge,lens.up);
   beamEdge.localRotation=Quaternion.identity;
  }

  /// Of the two rim points (+x and -x across the device frame, the same up and along), the local one whose world point
  /// is higher along lensUp.
  public static Vector3 HigherRimPoint(Transform device,Vector3 edge,Vector3 lensUp)
  {
   var plus=new Vector3(Mathf.Abs(edge.x),edge.y,edge.z);
   var minus=new Vector3(-Mathf.Abs(edge.x),edge.y,edge.z);
   return Vector3.Dot(device.TransformPoint(plus),lensUp)>=Vector3.Dot(device.TransformPoint(minus),lensUp)?plus:minus;
  }

  /// Bounds, in the device's own frame, of the sub-meshes drawn with a material whose name starts with prefix.
  static bool SubMeshBounds(GameObject device,string prefix,out Bounds bounds)
  {
   bounds=default;bool any=false;
   var root=device.transform;
   var corner=new Vector3[8];
   foreach(var renderer in device.GetComponentsInChildren<MeshRenderer>(true))
   {
    var filter=renderer.GetComponent<MeshFilter>();var mesh=filter?filter.sharedMesh:null;
    if(!mesh)continue;
    var materials=renderer.sharedMaterials;
    for(int i=0;i<materials.Length&&i<mesh.subMeshCount;i++)
    {
     var m=materials[i];
     if(!m||!m.name.StartsWith(prefix,StringComparison.Ordinal))continue;
     var b=mesh.GetSubMesh(i).bounds;
     if(b.size.sqrMagnitude<1e-12f&&mesh.isReadable)
     {
      var vertices=mesh.vertices;var indices=mesh.GetIndices(i);
      if(indices.Length>0){b=new Bounds(vertices[indices[0]],Vector3.zero);foreach(var k in indices)b.Encapsulate(vertices[k]);}
     }
     if(b.size.sqrMagnitude<1e-12f)continue;
     for(int c=0;c<8;c++)corner[c]=new Vector3((c&1)==0?b.min.x:b.max.x,(c&2)==0?b.min.y:b.max.y,(c&4)==0?b.min.z:b.max.z);
     foreach(var c in corner)
     {
      var p=root.InverseTransformPoint(renderer.transform.TransformPoint(c));
      if(!any){bounds=new Bounds(p,Vector3.zero);any=true;}else bounds.Encapsulate(p);
     }
    }
   }
   return any;
  }

  /// The hand after the solve (match-reference shot, 24 Nov 2026): pitch, yaw and roll in the forearm's anatomical
  /// frame (forearm axis, back of the wrist, thumb side), each clamped to a natural range so the wrist never
  /// hyperextends. Applied as world rotations about fixed axes, before the fingers (which follow as children).
  void PoseHand(AnchorTuning t)
  {
   if(!viewArm.Valid)return;
   float pitch=Mathf.Clamp(t.handPitch,-25,70),yaw=Mathf.Clamp(t.handYaw,-35,20),roll=Mathf.Clamp(t.handRoll,-45,30);
   if(Mathf.Abs(pitch)<1e-3f&&Mathf.Abs(yaw)<1e-3f&&Mathf.Abs(roll)<1e-3f)return;
   var thumb=ThumbBase();
   if(!HandFrame(viewArm.Fore,viewArm.Hand,thumb?thumb.position:viewArm.Hand.position,out var along,out var dorsal,out var radial))return;
   viewArm.Hand.rotation=HandTurn(along,dorsal,radial,pitch,yaw,roll)*viewArm.Hand.rotation;
  }

  Transform ThumbBase()=>digitBase[4];

  /// The thumb after the curl (review-2 finding 1; the rig gap SHOT-v2 7 named): its first bone turned toward the index
  /// finger's direction by thumbAdduct (never past it), so the thumb lies forward along the index, then about the
  /// index's direction toward the palm side by thumbOppose, so it lies under the index in view. World rotations about
  /// axes taken from the posed bones, so no bone-axis convention enters.
  void PoseThumb(AnchorTuning t)
  {
   Transform tb=digitBase[4],tn=digitNext[4],ib=digitBase[0],inx=digitNext[0];
   if(!tb||!tn||!ib||!inx||!viewArm.Valid)return;
   float add=Mathf.Clamp(t.thumbAdduct,-30,70),opp=Mathf.Clamp(t.thumbOppose,-45,60);
   var indexDir=inx.position-ib.position;
   if(indexDir.sqrMagnitude<1e-10f)return;
   indexDir.Normalize();
   if(Mathf.Abs(add)>1e-3f)
   {
    var thumbDir=tn.position-tb.position;
    var axis=Vector3.Cross(thumbDir,indexDir);
    if(axis.sqrMagnitude>1e-12f)
    {
     float between=Vector3.Angle(thumbDir,indexDir);
     tb.rotation=Quaternion.AngleAxis(add>0?Mathf.Min(add,between):add,axis.normalized)*tb.rotation;
    }
   }
   if(Mathf.Abs(opp)>1e-3f)
   {
    var dorsal=viewArm.Fore.TransformDirection(Dorsal).normalized;
    var arm=tn.position-tb.position;
    // the sense of the turn about the index's direction that carries the thumb toward the palm (away from the back);
    // a negative thumbOppose turns it the other way
    float size=Mathf.Abs(opp);
    float plus=Vector3.Dot(Quaternion.AngleAxis(size,indexDir)*arm,dorsal),minus=Vector3.Dot(Quaternion.AngleAxis(-size,indexDir)*arm,dorsal);
    float palmward=plus<=minus?size:-size;
    tb.rotation=Quaternion.AngleAxis(opp>0?palmward:-palmward,indexDir)*tb.rotation;
   }
  }

  /// The forearm's anatomical frame at the wrist (world unit vectors): along the forearm toward the hand, the back of
  /// the wrist (the measured dorsal direction, made square to the forearm), and the thumb (radial) side, whose sign is
  /// taken from where the thumb's base actually is. False when the arm is degenerate.
  public static bool HandFrame(Transform fore,Transform hand,Vector3 thumbPoint,out Vector3 along,out Vector3 dorsal,out Vector3 radial)
  {
   along=hand.position-fore.position;dorsal=radial=Vector3.zero;
   if(along.sqrMagnitude<1e-8f)return false;
   along.Normalize();
   dorsal=Vector3.ProjectOnPlane(fore.TransformDirection(Dorsal),along);
   if(dorsal.sqrMagnitude<1e-8f)return false;
   dorsal.Normalize();
   radial=Vector3.Cross(dorsal,along).normalized;
   if(Vector3.Dot(thumbPoint-hand.position,radial)<0)radial=-radial;
   return true;
  }

  /// The hand's turn for pitch (flexion +: the hand's axis toward the palm, away from dorsal), yaw (radial +: toward
  /// the thumb) and roll (+: the back of the hand toward the thumb side, about the forearm), all in degrees, as one world
  /// rotation about the fixed forearm frame (roll, then pitch, then yaw). Built from shortest arcs between known vectors,
  /// so no handedness or bone-axis convention enters.
  public static Quaternion HandTurn(Vector3 along,Vector3 dorsal,Vector3 radial,float pitch,float yaw,float roll)
  {
   Quaternion Arc(Vector3 from,Vector3 toward,float degrees)
   {
    if(Mathf.Abs(degrees)<1e-4f)return Quaternion.identity;
    float a=degrees*Mathf.Deg2Rad;
    return Quaternion.FromToRotation(from,from*Mathf.Cos(a)+toward*Mathf.Sin(a));
   }
   var qRoll=Arc(dorsal,radial,roll);
   var qPitch=Arc(along,-dorsal,pitch);
   var qYaw=Arc(along,radial,yaw);
   return qYaw*qPitch*qRoll;
  }

  /// A relaxed hand: rest × a curl about each joint's +X (which closes these fingers), per finger, written after the
  /// solve; then the fingers' first joints drawn together toward the middle finger in the palm's plane
  /// (fingersTogether), so the hand reads open and relaxed with the fingers lying together.
  void CurlFingers(AnchorTuning t)
  {
   for(int i=0;i<fingers.Count;i++)
   {
    var f=fingers[i];if(!f)continue;
    bool thumb=fingerCurl[i].y>0;
    // each joint's share of the curl (task a3-shot: fingerJointShares / thumbJointShares; the earlier fixed split was
    // 1, 1.25, 0.8 and 1, 0.8, 0.6)
    float share=JointShare(thumb?t.thumbJointShares:t.fingerJointShares,fingerJoint[i]);
    float degrees=share*(thumb?t.thumbCurl:FingerCurlOf(t,fingerDigit[i]));
    var baseRotation=t.fingerRestStraight&&i<fingerStraight.Count?fingerStraight[i]:fingerRest[i];
    f.localRotation=baseRotation*Quaternion.Euler(degrees,0,0);
   }
   DrawFingersTogether(Mathf.Clamp01(t.fingersTogether));
   PoseThumb(t);
  }

  static float FingerCurlOf(AnchorTuning t,int digit)=>digit==0?t.fingerCurls.x:digit==1?t.fingerCurls.y:digit==2?t.fingerCurls.z:t.fingerCurls.w;

  /// A joint's share of its digit's curl (0 knuckle, 1 middle, 2 last), each kept between 0 and 3.
  public static float JointShare(Vector3 shares,int joint)=>Mathf.Clamp(joint<=0?shares.x:joint==1?shares.y:shares.z,0,3);

  /// The last joint of a digit (0 index .. 3 little, 4 thumb) and the tip beyond it when the rig has one (QA).
  Transform DigitTip(int digit)
  {
   int i=FingerIndex(digit,2);
   if(i<0||!fingers[i])return null;
   var last=fingers[i];
   return last.childCount>0?last.GetChild(0):last;
  }

  /// The four fingertips on screen (index .. little; QA).
  float[][] FingertipsViewport(Func<Vector3,float[]> viewport)
  {
   var tips=new float[4][];
   for(int d=0;d<4;d++){var tip=DigitTip(d);tips[d]=tip?viewport(tip.position):null;}
   return tips;
  }

  // QA (task a3-shot, the lead's first decision): cross-sections of the held forearm's skin (the arms mesh, without the
  // armour copies), baked in its current pose, at stations from the elbow (0) to the wrist (1): its extent across the
  // back of the forearm (radial), from the back to the palm side (dorsal), and on screen square to the forearm's line
  // (pixels). Metres are as drawn (after armScale); 'unscaled' divides by armScale. Cached for a quarter second.
  float sectionsAt=-1;
  object sectionsCache;
  object ForearmSections()
  {
   if(Time.unscaledTime-sectionsAt<.25f)return sectionsCache;
   sectionsAt=Time.unscaledTime;
   sectionsCache=null;
   var camera=pistol?pistol.viewCamera:rifle?rifle.viewCamera:null;
   if(!camera||!checkRoot||!checkRoot.activeInHierarchy||!viewArm.Valid)return null;
   var e=viewArm.Fore.position;var w=viewArm.Hand.position;
   var axis=w-e;float length=axis.magnitude;
   if(length<1e-4f)return null;
   axis/=length;
   var dorsal=Vector3.ProjectOnPlane(viewArm.Fore.TransformDirection(Dorsal),axis).normalized;
   var radial=Vector3.Cross(dorsal,axis).normalized;
   Vector2 se=camera.WorldToScreenPoint(e),sw=camera.WorldToScreenPoint(w);
   var sdir=(sw-se).normalized;var snorm=new Vector2(-sdir.y,sdir.x);
   const int n=10;
   var lo=new float[n*3];var hi=new float[n*3];var count=new int[n];
   for(int i=0;i<n*3;i++){lo[i]=float.MaxValue;hi[i]=float.MinValue;}
   const float half=.008f,reach=.1f;
   if(!coverBake)coverBake=new Mesh{name="Anchor cover bake",hideFlags=HideFlags.DontSave};
   foreach(var skin in checkRoot.GetComponentsInChildren<SkinnedMeshRenderer>(false))
   {
    if(!skin.enabled||IsArmourCopy(skin.transform))continue;
    skin.BakeMesh(coverBake,true);coverBake.GetVertices(coverVertices);
    var toWorld=skin.transform.localToWorldMatrix;
    foreach(var v in coverVertices)
    {
     var p=toWorld.MultiplyPoint3x4(v);
     var d=p-e;float along=Vector3.Dot(d,axis);
     var perp=d-axis*along;
     if(perp.sqrMagnitude>reach*reach)continue;
     for(int k=0;k<n;k++)
     {
      float at=(.05f+.1f*k)*length;
      if(Mathf.Abs(along-at)>half)continue;
      count[k]++;
      float a=Vector3.Dot(perp,radial),b=Vector3.Dot(perp,dorsal);
      Vector2 sp=camera.WorldToScreenPoint(p);float c=Vector2.Dot(sp-se,snorm);
      lo[k*3]=Mathf.Min(lo[k*3],a);hi[k*3]=Mathf.Max(hi[k*3],a);
      lo[k*3+1]=Mathf.Min(lo[k*3+1],b);hi[k*3+1]=Mathf.Max(hi[k*3+1],b);
      lo[k*3+2]=Mathf.Min(lo[k*3+2],c);hi[k*3+2]=Mathf.Max(hi[k*3+2],c);
     }
    }
   }
   var stations=new List<object>();
   float s=Mathf.Max(.01f,armScaleApplied);
   for(int k=0;k<n;k++)
   {
    if(count[k]<8){stations.Add(new{at=.05f+.1f*k,vertices=count[k]});continue;}
    float across=hi[k*3]-lo[k*3],depth=hi[k*3+1]-lo[k*3+1];
    stations.Add(new
    {
     at=.05f+.1f*k,vertices=count[k],
     radialMm=Mathf.Round(across*10000)/10,dorsalMm=Mathf.Round(depth*10000)/10,
     screenPx=Mathf.Round((hi[k*3+2]-lo[k*3+2])*10)/10,
     unscaledRadialMm=Mathf.Round(across/s*10000)/10,unscaledDorsalMm=Mathf.Round(depth/s*10000)/10
    });
   }
   sectionsCache=new
   {
    forearmLength=length,armScale=armScaleApplied,forearmRollLimit=Tuning.forearmRollLimit,
    rollFirst=float.IsNaN(rollFirst)?(float?)null:rollFirst,upperRoll=upperRollApplied,forearmRoll=rollLast,handRoll=Tuning.handRoll,
    screenWidth=Screen.width,screenHeight=Screen.height,stations
   };
   return sectionsCache;
  }

  bool IsArmourCopy(Transform t)
  {
   foreach(var copy in armourCopies)if(copy&&(t==copy.transform||t.IsChildOf(copy.transform)))return true;
   return false;
  }

  /// Rotates the index, ring and little fingers' first joints about the palm's normal toward the middle finger's
  /// direction by the given share of the angle between them (the thumb is left alone).
  void DrawFingersTogether(float share)
  {
   if(share<=0)return;
   var index=digitBase[0];var middle=digitBase[1];var little=digitBase[3];
   if(!index||!middle||!little)return;
   var middleNext=digitNext[1];if(!middleNext)return;
   var middleDir=(middleNext.position-middle.position).normalized;
   var normal=Vector3.Cross(index.position-little.position,middleDir);
   if(normal.sqrMagnitude<1e-10f)return;
   normal.Normalize();
   var m=Vector3.ProjectOnPlane(middleDir,normal);
   if(m.sqrMagnitude<1e-10f)return;
   foreach(int digit in TogetherDigits)
   {
    var b=digitBase[digit];var next=digitNext[digit];if(!b||!next)continue;
    var a=Vector3.ProjectOnPlane(next.position-b.position,normal);
    if(a.sqrMagnitude<1e-10f)continue;
    b.rotation=Quaternion.Slerp(Quaternion.identity,Quaternion.FromToRotation(a,m),share)*b.rotation;
   }
  }

  void PoseBody(float blend)
  {
   if(!body.Valid||blend<=0)return;
   savedBodyUpper=body.Upper.localRotation;
   savedBodyFore=body.Fore.localRotation;
   savedBodyHand=body.Hand.localRotation;
   bodyPoseApplied=true;
   var axes=session.player.visual?session.player.visual:session.player.transform;
   var reach=body.Upper.position+axes.right*.22f+axes.forward*.31f-axes.up*.11f;
   var eye=head?head.position:body.Upper.position+axes.up*.25f;
   body.Pose(reach,-axes.right*.65f-axes.up*.75f,eye-reach,axes.up,blend,.75f,0,0,0,out _);
  }

  void RestoreBody()
  {
   if(!bodyPoseApplied||!body.Valid)return;
   body.Upper.localRotation=savedBodyUpper;
   body.Fore.localRotation=savedBodyFore;
   body.Hand.localRotation=savedBodyHand;
   bodyPoseApplied=false;
  }

  void ShowCheck(bool show)
  {
   if(!checkRoot||checkRoot.activeSelf==show)return;
   checkRoot.SetActive(show);
  }

  void OnDisable(){held=0;RestoreBody();ShowCheck(false);}

  void OnDestroy()
  {
   if(bodyProcessor)Destroy(bodyProcessor);
   if(pistolProcessor)Destroy(pistolProcessor);
   if(rifleProcessor)Destroy(rifleProcessor);
   if(checkRoot)Destroy(checkRoot);
   if(coverBake)Destroy(coverBake);
   foreach(var copy in strapCopies)if(copy)Destroy(copy);
   if(flatMaterial)Destroy(flatMaterial);
  }

  static Transform Find(Transform root,string name)
  {
   if(!root)return null;
   foreach(var child in root.GetComponentsInChildren<Transform>(true))
    if(string.Equals(child.name,name,StringComparison.Ordinal))return child;
   return null;
  }

  /// The rest (bind) pose of a cloned rig's skeleton. Each bone's local transform is read from the skinned meshes' bind
  /// poses (bind[parent] × bind[bone]⁻¹), and kept only where its position agrees with the bone's actual local offset,
  /// which a pose never changes; otherwise the bone keeps the local values it had when cloned. Only skinned bones are
  /// reset (the device on the forearm, its armour fit and the emitter are not), and never the rig root.
  sealed class RestPose
  {
   readonly Transform[] bones;
   readonly Vector3[] positions;
   readonly Quaternion[] rotations;
   readonly Dictionary<Transform,int> index=new Dictionary<Transform,int>();
   public int Count=>bones.Length;

   public RestPose(Transform rig)
   {
    var list=new List<Transform>();
    foreach(var skin in rig.GetComponentsInChildren<SkinnedMeshRenderer>(true))
     foreach(var bone in skin.bones)
      if(bone&&bone!=rig&&bone.IsChildOf(rig)&&!list.Contains(bone))list.Add(bone);
    bones=list.ToArray();
    positions=new Vector3[bones.Length];
    rotations=new Quaternion[bones.Length];
    for(int i=0;i<bones.Length;i++){index[bones[i]]=i;positions[i]=bones[i].localPosition;rotations[i]=bones[i].localRotation;}
    foreach(var skin in rig.GetComponentsInChildren<SkinnedMeshRenderer>(true))
    {
     var skinBones=skin.bones;var binds=skin.sharedMesh?skin.sharedMesh.bindposes:null;
     if(skinBones==null||binds==null||binds.Length!=skinBones.Length)continue;
     var slot=new Dictionary<Transform,int>();
     for(int b=0;b<skinBones.Length;b++)if(skinBones[b]&&!slot.ContainsKey(skinBones[b]))slot[skinBones[b]]=b;
     for(int b=0;b<skinBones.Length;b++)
     {
      var bone=skinBones[b];
      if(!bone||!bone.parent||!index.TryGetValue(bone,out int i)||!slot.TryGetValue(bone.parent,out int p))continue;
      var local=binds[p]*binds[b].inverse;
      Vector3 position=local.GetColumn(3);
      if((position-positions[i]).sqrMagnitude>.002f*.002f)continue;   // not this rig's bind pose
      rotations[i]=local.rotation;
     }
    }
   }

   public void Apply()
   {
    for(int i=0;i<bones.Length;i++)
    {
     var t=bones[i];if(!t)continue;
     t.localPosition=positions[i];
     t.localRotation=rotations[i];
    }
   }

   public Quaternion LocalRotation(Transform t)=>t&&index.TryGetValue(t,out int i)?rotations[i]:t?t.localRotation:Quaternion.identity;
  }

  readonly struct ArmChain
  {
   public readonly Transform Root,Upper,Fore,Hand;
   public bool Valid=>Upper&&Fore&&Hand;
   ArmChain(Transform root,string side)
   {
    Root=root;
    Upper=Find(root,side+"Arm");Fore=Find(root,side+"ForeArm");Hand=Find(root,side+"Hand");
   }

   public static ArmChain Left(Transform root)=>new ArmChain(root,"Left");
   public static ArmChain Right(Transform root)=>new ArmChain(root,"Right");

   public void PointAway(Vector3 dir)
   {
    Upper.rotation=Quaternion.FromToRotation(Fore.position-Upper.position,dir)*Upper.rotation;
    Fore.rotation=Quaternion.FromToRotation(Hand.position-Fore.position,dir)*Fore.rotation;
   }

   /// Analytic two-bone IK with a world pole, then the forearm rolled (up to ±90°) so its back faces toEye turned toward
   /// lensUp by dorsalUp degrees, the hand pulled straight along the forearm by straighten × weight, and then turned by
   /// handBend × weight about the back-of-wrist axis, knuckles down along lensUp. upperRoll turns the upper arm about its
   /// own axis first (humeral rotation; the elbow stays put), so a turn larger than the forearm should make is shared
   /// with the shoulder instead of twisting the elbow. rollNeeded: the forearm roll the pose asked for (before the clamp).
   public void Pose(Vector3 target,Vector3 pole,Vector3 toEye,Vector3 lensUp,float weight,float straighten,float dorsalUp,float handBend,float upperRoll,out float rollNeeded)
   {
    rollNeeded=0;
    var a=Upper.position;
    float upperLength=Vector3.Distance(a,Fore.position),foreLength=Vector3.Distance(Fore.position,Hand.position);
    if(upperLength<.001f||foreLength<.001f)return;
    Vector3 wrist=Vector3.Lerp(Hand.position,target,weight);
    Vector3 direction=(wrist-a).normalized;
    if(direction.sqrMagnitude<.5f)return;
    float length=Mathf.Clamp(Vector3.Distance(wrist,a),Mathf.Abs(upperLength-foreLength)+.01f,upperLength+foreLength-.01f);
    Vector3 elbowDirection=Vector3.ProjectOnPlane(pole,direction).normalized;
    if(elbowDirection.sqrMagnitude<.5f)elbowDirection=Vector3.ProjectOnPlane(Fore.position-a,direction).normalized;
    float along=(upperLength*upperLength+length*length-foreLength*foreLength)/(2*length);
    Vector3 elbow=a+direction*along+elbowDirection*Mathf.Sqrt(Mathf.Max(0,upperLength*upperLength-along*along));
    var handRotation=Hand.localRotation;
    Upper.rotation=Quaternion.FromToRotation(Fore.position-a,elbow-a)*Upper.rotation;
    if(Mathf.Abs(upperRoll)>1e-3f)Upper.rotation=Quaternion.AngleAxis(upperRoll*weight,(elbow-a).normalized)*Upper.rotation;
    var lowerDirection=(a+direction*length-Fore.position).normalized;
    Fore.rotation=Quaternion.FromToRotation(Hand.position-Fore.position,lowerDirection)*Fore.rotation;
    var desiredUp=DorsalTarget(toEye,lensUp,lowerDirection,dorsalUp);
    var actualUp=Vector3.ProjectOnPlane(Fore.TransformDirection(Dorsal),lowerDirection);
    rollNeeded=Vector3.SignedAngle(actualUp,desiredUp,lowerDirection);
    float roll=Mathf.Clamp(rollNeeded,-90,90);
    Fore.rotation=Quaternion.AngleAxis(roll*weight,lowerDirection)*Fore.rotation;
    Hand.localRotation=Quaternion.Slerp(handRotation,Quaternion.identity,weight*Mathf.Clamp01(straighten));
    if(Mathf.Abs(handBend)>1e-3f)
    {
     var dorsal=Fore.TransformDirection(Dorsal).normalized;
     float degrees=handBend*weight;
     Hand.rotation=Quaternion.AngleAxis(HandBendSense(dorsal,lowerDirection,lensUp,degrees)*degrees,dorsal)*Hand.rotation;
    }
   }
  }

  /// The direction the back of the wrist is rolled to face (anchor-composition/SHOT.md 3): the eye direction projected
  /// onto the plane across the forearm, turned about the forearm toward the projected lens up by at most dorsalUp degrees
  /// (never past it).
  public static Vector3 DorsalTarget(Vector3 toEye,Vector3 lensUp,Vector3 forearm,float dorsalUp)
  {
   var facing=Vector3.ProjectOnPlane(toEye,forearm);
   if(dorsalUp<=0)return facing;
   var up=Vector3.ProjectOnPlane(lensUp,forearm);
   if(facing.sqrMagnitude<1e-10f||up.sqrMagnitude<1e-10f)return facing;
   var axis=Vector3.Cross(facing,up);
   if(axis.sqrMagnitude<1e-12f)return facing;
   return Quaternion.AngleAxis(Mathf.Min(dorsalUp,Vector3.Angle(facing,up)),axis.normalized)*facing;
  }

  /// +1 or -1: the sense of a turn of the given degrees about the back-of-wrist axis that lowers the knuckles (a point
  /// along knuckles from the wrist) along lensUp.
  public static float HandBendSense(Vector3 dorsal,Vector3 knuckles,Vector3 lensUp,float degrees)
  {
   float plus=Vector3.Dot(Quaternion.AngleAxis(degrees,dorsal)*knuckles,lensUp);
   float minus=Vector3.Dot(Quaternion.AngleAxis(-degrees,dorsal)*knuckles,lensUp);
   return plus<=minus?1:-1;
  }
 }
}
