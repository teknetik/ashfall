using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace AthenHill
{
 /// One rigid processor across the body, the two weapon rigs and the brief wrist check.
 /// The check reuses the player's skinned arms and mirrored armour on the existing overlay camera.
 [DefaultExecutionOrder(620)]
 [DisallowMultipleComponent]
 public sealed class LatticeWristVisuals:MonoBehaviour
 {
  const string ResourcePath="Lattice/WristProcessor";
  const float PeakTime=.17f,HoldUntil=.42f,EndTime=.65f,MaxWeaponWait=.45f;
  // Measured dorsal direction and wrist distance in the hero rig's left forearm bind frame.
  static readonly Vector3 Dorsal=new Vector3(.864f,0,.503f).normalized;
  const float WristFraction=.79f;
  GameSession session;
  Action<float> shellReveal;
  bool revealComplete=true;
  float shellOpacity=1;
  PlayerCombat combat;
  PlayerWeaponPose weaponPose;
  FirstPersonViewModel pistol,rifle;
  Camera overlay;
  ArmChain body,viewArm,rightArm;
  GameObject processor,bodyProcessor,pistolProcessor,rifleProcessor,checkProcessor,checkRoot;
  Transform pistolArms,rifleArms;
  bool attemptedAsset;
  Transform head;
  float startedAt,poseStartedAt=-1;
  bool pending,bodyPoseApplied;
  int lastFit=-1;
  Quaternion savedBodyUpper,savedBodyFore,savedBodyHand;
  public bool CheckActive=>pending;
  public bool FirstPersonCheckVisible=>checkRoot&&checkRoot.activeSelf;

  public object NativeSnapshot()
  {
   bool Visible(GameObject item)=>item&&item.activeInHierarchy;
   bool Mounted(GameObject item)=>item&&item.transform.parent&&item.transform.parent.name=="LeftForeArm";
   var camera=pistol?pistol.viewCamera:rifle?rifle.viewCamera:null;
   var screen=camera&&checkProcessor?camera.WorldToViewportPoint(checkProcessor.transform.position):Vector3.zero;
   return new
   {
    active=CheckActive,firstPerson=FirstPersonCheckVisible,overlay=overlay&&overlay.enabled,
    body=Visible(bodyProcessor),pistol=Visible(pistolProcessor),rifle=Visible(rifleProcessor),
    bodyMounted=Mounted(bodyProcessor),pistolMounted=Mounted(pistolProcessor),rifleMounted=Mounted(rifleProcessor),
    checkMounted=Mounted(checkProcessor),armourFit=lastFit,blend=pending&&poseStartedAt>=0?CheckWeight(Time.unscaledTime-poseStartedAt):0,
    viewport=new[]{screen.x,screen.y,screen.z}
   };
  }

  public void Bind(GameSession owner,Action<float> setShellOpacity=null)
  {
   session=owner;
   shellReveal=setShellOpacity;
   combat=owner&&owner.player?owner.player.GetComponent<PlayerCombat>():null;
   weaponPose=combat?combat.GetComponentInChildren<PlayerWeaponPose>(true):null;
  }

  public void BeginCheck()
  {
   if(!session||session.reducedMotion||PhotoMode.Active)return;
   startedAt=Time.unscaledTime;
   poseStartedAt=-1;
   pending=true;
   revealComplete=session.follow&&session.follow.FirstPerson;
  }

  public void CancelCheck()
  {
   pending=false;
   poseStartedAt=-1;
   FinishShellReveal();
   RestoreBody();
   ShowCheck(false);
  }

  public void FinishShellReveal()
  {
   revealComplete=true;
   SetShellOpacity(1);
  }

  void SetShellOpacity(float opacity)
  {
   if(Mathf.Approximately(shellOpacity,opacity))return;
   shellOpacity=opacity;
   shellReveal?.Invoke(opacity);
  }

  void Update()=>RestoreBody();

  void LateUpdate()
  {
   if(!session||!session.player)return;
   BindHardware();
   if(!bodyProcessor)return;
   bool first=session.follow&&session.follow.FirstPerson;
   bool worn=session.Character?.Equipped("implant_wrist")!=null;
   SetWorn(bodyProcessor,worn&&!first);
   SetWorn(pistolProcessor,worn);
   SetWorn(rifleProcessor,worn);
   ApplyFit();
   if(!pending)return;
   if(!worn||session.reducedMotion||PhotoMode.Active||!combat||!combat.Health||!combat.Health.Alive)
   {
    CancelCheck();
    return;
   }

   bool weaponVisible=pistol&&pistol.Visible||rifle&&rifle.Visible;
   bool handsBusy=first?weaponVisible:combat.Armed&&weaponPose&&weaponPose.Weight>.12f;
   if(handsBusy)
   {
    FinishShellReveal();
    if(poseStartedAt>=0||Time.unscaledTime-startedAt>MaxWeaponWait)CancelCheck();
    return;
   }
   if(poseStartedAt<0)poseStartedAt=Time.unscaledTime;
   float elapsed=Time.unscaledTime-poseStartedAt;
   if(elapsed>=EndTime){CancelCheck();return;}
   float blend=CheckWeight(elapsed);
   if(first)
   {
    FinishShellReveal();
    if(!PoseFirstPerson(blend))CancelCheck();
   }
   else
   {
    ShowCheck(false);
    PoseBody(blend);
    if(!revealComplete)
    {
     SetShellOpacity(ThirdPersonRevealOpacity(elapsed));
     if(elapsed>=HoldUntil)FinishShellReveal();
    }
   }
  }

  void BindHardware()
  {
   if(bodyProcessor||!combat||session.Device==null)return;
   if(!attemptedAsset)
   {
    attemptedAsset=true;
    processor=Resources.Load<GameObject>(ResourcePath);
   }
   if(!processor)return;
   var actor=session.player.actor;
   var root=actor&&actor.animationSource?actor.animationSource.transform:session.player.visual;
   body=ArmChain.Left(root);
   if(!body.Valid)return;
   head=Find(root,"Head");
   bodyProcessor=Attach(body,processor);

   pistol=combat.viewModel;
   rifle=combat.rifleViewModel;
   var pistolRig=pistol?pistol.GetComponent<ViewModelArmsRig>():null;
   var rifleRig=rifle?rifle.GetComponent<ViewModelArmsRig>():null;
   pistolArms=pistolRig?pistolRig.arms:null;
   rifleArms=rifleRig?rifleRig.arms:null;
   overlay=pistol?pistol.overlayCamera:rifle?rifle.overlayCamera:null;
   if(pistol)pistol.wristCheck=this;
   if(rifle)rifle.wristCheck=this;
   pistolProcessor=Attach(ArmChain.Left(pistolArms),processor);
   rifleProcessor=Attach(ArmChain.Left(rifleArms),processor);
  }

  static void SetWorn(GameObject wearable,bool visible)
  {
   if(wearable&&wearable.activeSelf!=visible)wearable.SetActive(visible);
  }

  static GameObject Attach(ArmChain arm,GameObject prefab)
  {
   if(!arm.Valid||!prefab)return null;
   var instance=Instantiate(prefab,arm.Fore);
   instance.name="Lattice wrist processor";
   Vector3 axis=arm.Fore.InverseTransformPoint(arm.Hand.position).normalized;
   instance.transform.localPosition=axis*(arm.Hand.localPosition.magnitude*WristFraction);
   instance.transform.localRotation=Quaternion.LookRotation(axis,Dorsal);
   foreach(var t in instance.GetComponentsInChildren<Transform>(true))t.gameObject.layer=arm.Fore.gameObject.layer;
   if(arm.Fore.gameObject.layer==LayerMask.NameToLayer("ViewModel"))
    foreach(var renderer in instance.GetComponentsInChildren<Renderer>(true))
     renderer.shadowCastingMode=ShadowCastingMode.Off;
   return instance;
  }

  void ApplyFit()
  {
   int fit=session.Character?.Equipped("armour_arms")!=null?2:session.Character?.Equipped("armour_hands")!=null?1:0;
   if(lastFit==fit)return;
   lastFit=fit;
   Fit(bodyProcessor,fit);
   Fit(pistolProcessor,fit);
   Fit(rifleProcessor,fit);
   Fit(checkProcessor,fit);
  }

  static void Fit(GameObject wearable,int fit)
  {
   if(!wearable)return;
   float strapScale=fit==2?1.31f:fit==1?1.08f:1;
   var strap=Find(wearable.transform,"Wrist strap");
   if(strap)strap.localScale=new Vector3(strapScale,strapScale,1);
   var housing=Find(wearable.transform,"Controller housing");
   if(housing)housing.localPosition=Vector3.up*(fit==2?.018f:fit==1?.003f:0);
  }

  void BuildCheckRig()
  {
   if(checkRoot||!overlay)return;
   // The authored pistol arms rig is separate from the gun. Clone that rig under an inactive
   // root with its already-authored armour mirrors, then give motion ownership to this component.
   Transform source=pistolArms?pistolArms:rifleArms;
   if(!source)return;
   checkRoot=new GameObject("First-person Lattice check");
   checkRoot.transform.SetParent(transform,false);
   checkRoot.SetActive(false);
   var rig=Instantiate(source,checkRoot.transform);
   rig.localScale=source.lossyScale;
   rig.localPosition=Vector3.zero;
   rig.localRotation=Quaternion.identity;
   foreach(var component in rig.GetComponentsInChildren<Behaviour>(true))
    if(!(component is ViewModelArmourMirror))component.enabled=false;

   viewArm=ArmChain.Left(rig);
   rightArm=ArmChain.Right(rig);
   var existing=viewArm.Valid?Find(viewArm.Fore,"Lattice wrist processor"):null;
   checkProcessor=existing?existing.gameObject:Attach(viewArm,processor);
   Fit(checkProcessor,lastFit);
  }

  bool PoseFirstPerson(float blend)
  {
   BuildCheckRig();
   var camera=pistol?pistol.viewCamera:rifle?rifle.viewCamera:null;
   if(!camera||!viewArm.Valid||!checkRoot)return false;
   var lens=camera.transform;
   checkRoot.transform.SetPositionAndRotation(lens.position,lens.rotation);
   // Place the cloned rig's real shoulder just below the bottom-left of the lens.
   Transform rig=viewArm.Root;
   rig.localPosition=Vector3.zero;
   var shoulder=lens.TransformPoint(new Vector3(-.255f,-.32f,.06f));
   rig.position+=shoulder-viewArm.Upper.position;
   if(rightArm.Valid)
   {
    // Both arms share the skin and the bracer/glove mirrors. Relax the unused right arm
    // down and outside the frustum instead of deforming or showing its hand in the check.
    rightArm.PointAway(-lens.up-lens.forward*.28f);
   }
   var low=lens.TransformPoint(new Vector3(-.25f,-.42f,.41f));
   // Reach to a point in the lens rather than a fixed vertical metre offset. The
   // runtime first-person field of view varies with video and weapon state.
   var high=camera.ViewportToWorldPoint(new Vector3(.26f,.39f,.44f));
   var target=Vector3.Lerp(low,high,blend);
   var elbow=-lens.right*.88f-lens.up*.47f;
   viewArm.Pose(target,elbow,lens.position-target,1);
   ShowCheck(true);
   if(overlay)overlay.fieldOfView=camera.fieldOfView;
   return true;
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
   body.Pose(reach,-axes.right*.65f-axes.up*.75f,eye-reach,blend);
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
   if(overlay)overlay.enabled=show||FirstPersonViewModel.WeaponOverlayWanted(overlay);
  }

  void OnDisable()=>CancelCheck();

  void OnDestroy()
  {
   if(bodyProcessor)Destroy(bodyProcessor);
   if(pistolProcessor)Destroy(pistolProcessor);
   if(rifleProcessor)Destroy(rifleProcessor);
   if(checkRoot)Destroy(checkRoot);
  }

  public static float ThirdPersonRevealOpacity(float elapsed)
  {
   float progress=Mathf.InverseLerp(.22f,HoldUntil,elapsed);
   return Mathf.Lerp(.08f,1,progress*progress*(3-2*progress));
  }

  public static float CheckWeight(float elapsed)
  {
   if(elapsed<=0||elapsed>=EndTime)return 0;
   float phase=elapsed<PeakTime?elapsed/PeakTime:elapsed>HoldUntil?(EndTime-elapsed)/(EndTime-HoldUntil):1;
   return phase*phase*(3-2*phase);
  }

  static Transform Find(Transform root,string name)
  {
   if(!root)return null;
   foreach(var child in root.GetComponentsInChildren<Transform>(true))
    if(string.Equals(child.name,name,StringComparison.Ordinal))return child;
   return null;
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

   public void Pose(Vector3 target,Vector3 pole,Vector3 screenUp,float weight)
   {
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
    var lowerDirection=(a+direction*length-Fore.position).normalized;
    Fore.rotation=Quaternion.FromToRotation(Hand.position-Fore.position,lowerDirection)*Fore.rotation;
    var desiredUp=Vector3.ProjectOnPlane(screenUp,lowerDirection);
    var actualUp=Vector3.ProjectOnPlane(Fore.TransformDirection(Dorsal),lowerDirection);
    float roll=Mathf.Clamp(Vector3.SignedAngle(actualUp,desiredUp,lowerDirection),-90,90);
    Fore.rotation=Quaternion.AngleAxis(roll*weight,lowerDirection)*Fore.rotation;
    Hand.localRotation=Quaternion.Slerp(handRotation,Quaternion.identity,weight*.75f);
   }
  }
 }
}
