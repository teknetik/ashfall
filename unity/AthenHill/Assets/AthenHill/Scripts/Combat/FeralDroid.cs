using System;
using System.Collections.Generic;
using UnityEngine;
namespace AthenHill
{
 /// Wheeled (2 Oct 2026, the Post Sentinel): a rolling droid steered over the ground like a walker, with a wheel that spins
 /// with its speed, a lean into turns and a physics topple when it dies.
 public enum DroidKind { Walker, Hover, Wheeled }
 public enum DroidAttack { Melee, Ranged }
 /// LungeTell / Lunge (23 Nov 2026): the opt-in lunge's tell and dash (FeralDroid.lunge).
 public enum DroidState { Idle, Alert, Chase, Windup, Recover, Stagger, Returning, Dead, Firing, LungeTell, Lunge }
 /// Feral industrial droid of the Outer Berms: guards its home ground, telegraphs each strike
 /// (optic flares, then a lunge), gives up past its leash and repairs itself when left alone.
 /// Elite variants (the Depot Foreman) use the same behaviour with extra tuning: stagger resistance (damage needed
 /// between staggers) and a periodic heavy slam with a longer tell that hits all around it.
 /// Ranged droids (Attack Mode = Ranged, 2 Oct 2026) keep their distance instead: they manoeuvre in a band around
 /// Preferred Range, aim with a visible laser (the tell), then fire a burst of slow, dodgeable bolts (DroidBolt).
 /// Pack: a droid that turns on the player raises Alerted, and its encounter brings nearby droids into the fight.
 /// Melee droids close in from a flank instead of in a straight line, so a pack spreads around the player.
 /// Enemies stand still while any city modal is open, so dialogue and menus are always safe.
 /// Armour (2 Oct 2026, next-level enemies): a flat amount off every hit after the player's weapon armour penetration,
 /// never below Armour Min Fraction of the hit, so the starter pistol barely scratches the outer droids while a modded
 /// field rifle gets through (MitigatedDamage is static for the threat-tier rule).
 [RequireComponent(typeof(Health))]
 public class FeralDroid:MonoBehaviour
 {
  public DroidKind kind;
  public string displayName="Feral worker droid";
  [Header("Behaviour")]
  [Min(0)]public float wanderSpeed=1.1f,chaseSpeed=3.3f,turnSpeed=7;
  [Min(0)]public float aggroRadius=15,leashRadius=30,attackRange=1.8f,wanderRadius=3.5f;
  [Min(0)]public float alertSeconds=.7f,windupSeconds=.6f,recoverSeconds=.9f,staggerSeconds=.25f,staggerImmunity=1.3f;
  [Min(0)]public float strikeDamage=14,repairPerSecond=12;
  [Tooltip("Hover height above ground (Hover kind).")]
  [Min(0)]public float hoverHeight=1.6f;
  [Min(0)]public float corpseSeconds=14;
  [Tooltip("Flesh and blood (burn-zone wildlife and rival scavengers, 22 Nov 2026): the EMP disruptor and EMP rounds do nothing to it.")]
  public bool organic;
  [Header("Elite tuning (0 = off)")]
  [Tooltip("Stagger resistance: damage taken since the last stagger must reach this before it staggers again (0 = any hit can, subject to Stagger Immunity).")]
  [Min(0)]public float staggerThreshold;
  [Tooltip("Every Nth strike is a heavy slam: a longer, brighter tell, then a blow that hits everything within Slam Radius whatever its facing. 0 = never.")]
  [Min(0)]public int slamEvery;
  [Min(0)]public float slamWindupSeconds=1.6f,slamRecoverSeconds=1.8f,slamDamage=45,slamRadius=3.6f;
  [Tooltip("Optional impact sound for the slam (the strike sound otherwise).")]
  public AudioClip slamClip;
  [Header("Idle cost (behaviour is unchanged once engaged)")]
  [Tooltip("Idle droids farther than this from the player stand still and think only every Far Tick Seconds; they wander again as the player approaches (always well outside the aggro radius).")]
  [Min(0)]public float idleThrottleDistance=40;
  [Min(.05f)]public float farTickSeconds=.5f;
  [Tooltip("Hover wrecks: the death tumble may carry the wreck at most this far (metres, horizontal) before it is stopped; it then settles in place and its cache drops there.")]
  [Min(0)]public float wreckMaxTravel=2.5f;
  public LayerMask groundMask=~(1<<8);
  [Tooltip("Melee chase: how far (fraction of the distance, up to 4 m) the droid swings out to the side it approaches from. 0 = straight in.")]
  [Range(0,1)]public float flank=.35f;
  [Tooltip("Droids keep at least this far from each other in every state, standing or moving (2 Oct 2026 fix for gunners stacking on one spot while they aim). Ranged droids use about 2.4 m.")]
  [Min(0)]public float separation=1.6f;
  [Header("Armour (next-level enemies)")]
  [Tooltip("Flat damage taken off every hit after the player's armour penetration; the remainder never drops below Armour Min Fraction of the hit. 0 = none (the depot droids).")]
  [Min(0)]public float armour;
  [Range(0,1)]public float armourMinFraction=.25f;
  [Header("Weak point (DroidWeakPoint)")]
  [Tooltip("After a stagger, a weak-point hit may stagger again this soon (ordinary hits wait Stagger Immunity, whichever is shorter applies).")]
  [Min(0)]public float criticalStaggerImmunity=.8f;
  [Tooltip("A weak-point hit counts this many times its damage toward Stagger Threshold (elites).")]
  [Min(1)]public float criticalPoiseScale=1.5f;
  /// Staggers caused by weak-point hits (QA).
  public int CriticalStaggers {get;private set;}
  bool criticalPending;float lastStaggerAt=-99;
  /// PlayerCombat marks the next Damage call as a weak-point hit and clears the mark afterwards (armour can absorb a
  /// hit completely, in which case OnDamaged never runs).
  public void MarkCriticalHit()=>criticalPending=true;
  public void ClearCriticalMark()=>criticalPending=false;
  /// Whether a hit may stagger now: ordinary hits wait the full immunity, weak-point hits the shorter one.
  public static bool StaggerReady(float now,float lastStagger,float immunity,float criticalImmunity,bool critical)
   =>now>=lastStagger+(critical?Mathf.Min(immunity,criticalImmunity):immunity);
  [Header("Lunge (opt-in, 23 Nov 2026 playtest: Scrap Reapers were no threat)")]
  [Tooltip("Melee droids: from Lunge Min..Max Range with a clear line of sight, a readable tell (optic flare, crouch and lean, the wind-up sound) while it keeps closing, then a dash along the line it committed to partway through the tell. A sideways dodge after the commit beats it; running straight away does not.")]
  public bool lunge;
  [Min(0)]public float lungeMinRange=4,lungeMaxRange=7;
  [Tooltip("Length of the tell (seconds). It keeps chasing at Chase Speed through it.")]
  [Min(.05f)]public float lungeTellSeconds=.5f;
  [Tooltip("Fraction of the tell after which the dash line is fixed (aimed where the player will be, scaled by Lunge Lead). A dodge after this point beats the lunge.")]
  [Range(0,1)]public float lungeCommitFraction=.6f;
  [Range(0,1)]public float lungeLead=.8f;
  [Tooltip("Dash speed (m/s), the longest dash (m) and how far it carries past the aim point (m).")]
  [Min(0)]public float lungeDashSpeed=18,lungeDashMax=8,lungeOvershoot=1.2f;
  [Tooltip("Damage of a lunge that connects (before the player's armour), and its reach: the player within Hit Radius of the droid and within Hit Angle of the dash line at any moment of the dash.")]
  [Min(0)]public float lungeDamage=70,lungeHitRadius=1.5f;
  [Range(0,180)]public float lungeHitAngle=70;
  [Min(0)]public float lungeRecoverSeconds=.45f,lungeCooldown=4;
  [Tooltip("No lunge from any droid starts within this many seconds of another one, so a pack takes turns.")]
  [Min(0)]public float lungePackSpacing=1.5f;
  [Tooltip("Tell pose on the visual after animation (walkers): drops this far (m) and pitches forward (degrees).")]
  [Min(0)]public float lungeCrouch=.16f,lungeLean=12;
  /// QA: lunges started, and lunges that took vitality off the player.
  public int LungesStarted {get;private set;}
  public int LungeHits {get;private set;}
  static float packLungeAt=-99;
  float lungeReadyAt=-99,lungeTravel,lungeTravelled,lungePose;bool lungeCommitted,lungeHit,lungeRecovering,lungePoseCached;
  Vector3 lungeDir,lungeAim,lungeBasePos;Quaternion lungeBaseRot;
  /// Whether a lunge along dashDir from the droid reaches the player now (flat distance and angle off the line).
  public static bool LungeReaches(Vector3 droid,Vector3 dashDir,Vector3 player,float radius,float angle)
  {
   var to=player-droid;to.y=0;dashDir.y=0;
   if(to.magnitude>radius)return false;
   if(to.sqrMagnitude<.0025f||dashDir.sqrMagnitude<1e-6f)return true;
   return Vector3.Angle(dashDir,to)<=angle;
  }
  /// The tell may start: a melee droid in Chase, between the ranges, off cooldown and the pack's spacing.
  public static bool LungeReady(float now,float readyAt,float packAt,float spacing,float distance,float minRange,float maxRange)
   =>now>=readyAt&&now>=packAt+spacing&&distance>=minRange&&distance<=maxRange;
  [Header("Weather (19 Nov 2026)")]
  [Tooltip("In a dust front the aggro radius shrinks with WeatherConditions.Visibility, never below this fraction. A droid already fighting the player, or carrying damage, is unaffected.")]
  [Range(0,1)]public float weatherSightFloor=.5f;
  /// Sight multiplier for the weather: the visibility, never below the floor; 1 in clear air or without weather.
  public static float WeatherSightScale(float visibility,float floor)=>Mathf.Clamp(Mathf.Max(Mathf.Clamp01(floor),visibility),0,1);
  /// Aggro radius used for spotting the player now. A droid that has been shot (still damaged) keeps its full range.
  public float SightRadius=>Health&&Health.Current<Health.max?aggroRadius:aggroRadius*WeatherSightScale(WeatherConditions.Visibility,weatherSightFloor);
  [Header("Wheel (Wheeled kind)")]
  [Tooltip("Spins about its local X with the ground speed (forward = +Z of the droid).")]
  public Transform wheel;
  [Min(.01f)]public float wheelRadius=.21f;
  [Tooltip("Visual lean: degrees of roll per degree/s of heading change (scaled by speed) and degrees of pitch per m/s² of acceleration, both clamped to Max Lean.")]
  [Min(0)]public float leanPerTurnRate=.05f,pitchPerAccel=1.5f,maxLean=12;
  [Header("Ranged attack (Attack Mode = Ranged)")]
  public DroidAttack attackMode;
  public DroidBolt boltPrefab;
  [Tooltip("Where bolts leave the weapon (+Z out of the barrel). Falls back to the chest.")]
  public Transform muzzle;
  [Tooltip("It opens fire within this distance (with a clear line of sight) and closes in from beyond it.")]
  [Min(1)]public float fireRange=28;
  [Tooltip("The distance it tries to hold while manoeuvring between volleys.")]
  [Min(1)]public float preferredRange=17;
  [Tooltip("Closer than this it backs away (and still shoots).")]
  [Min(0)]public float retreatRange=7;
  [Min(1)]public int burstCount=3;
  [Min(0)]public float burstInterval=.2f,boltSpeed=34,boltDamage=8;
  [Tooltip("Random spread per bolt (degrees).")]
  [Range(0,10)]public float aimSpread=1.6f;
  [Tooltip("How far it leads a moving player (0 = aims where they stand, 1 = perfect lead). Strafing beats a partial lead.")]
  [Range(0,1)]public float leadFactor=.45f;
  [Min(0)]public float strafeSpeed=2.1f;
  [Tooltip("Seconds of manoeuvring between volleys (random in this range).")]
  public Vector2 volleyPause=new Vector2(1.4f,2.6f);
  [Tooltip("Aiming laser shown during the wind-up (the tell).")]
  public LineRenderer aimLaser;
  public AudioClip fireClip;
  [Range(0,1)]public float fireVolume=.9f;
  [Tooltip("Restart the fire clip for every bolt (a single-recoil clip) instead of once per burst.")]
  public bool fireClipPerShot;
  [Header("Presentation")]
  public Animation animationSource;
  public AnimationClip idle,walk,run,attack,hit,death;
  [Tooltip("Optional (ranged walkers): aim pose held during the wind-up, and side-steps used while strafing.")]
  public AnimationClip aim,strafeLeft,strafeRight;
  [Min(.01f)]public float walkStrideSpeed=1.2f,runStrideSpeed=3.2f;
  [Tooltip("Normalized time in the attack clip where the blow lands.")]
  [Range(0,1)]public float attackImpact=.45f;
  public Light eyeLight;
  [Min(0)]public float eyeCalm=.5f,eyeHostile=2.2f;
  public AudioSource voice;
  public AudioClip alertClip,strikeClip,hitClip,deathClip;
  public ParticleSystem sparks,smoke;
  [Header("Telegraph")]
  [Tooltip("Renderers whose emission map (the optic lenses) shows the droid's state: calm, hostile, a flare while winding up a strike, and a flash when hit.")]
  public Renderer[] glowRenderers=new Renderer[0];
  [ColorUsage(false,true)]public Color glowCalm=new Color(1.1f,.45f,.1f),glowHostile=new Color(3.4f,1f,.2f),glowWindup=new Color(9f,5.5f,2.6f);
  [Min(0)]public float hitFlash=5;
  public AudioClip windupClip;
  [Range(0,1)]public float windupVolume=.9f;
  [Header("Walker footsteps")]
  [Tooltip("Foot (toe) bones. A plant is detected when a foot drops back to its lowest height while the droid moves.")]
  public Transform[] feet=new Transform[0];
  public ParticleSystem footDust;
  public AudioClip[] footstepClips=new AudioClip[0];
  [Range(0,1)]public float footstepVolume=.5f;
  [Min(0)]public float footLift=.06f,footPlant=.025f;
  [Header("Hover rotors")]
  public Transform[] rotors=new Transform[0];
  [Tooltip("Degrees per second; alternate rotors counter-rotate.")]
  [Min(0)]public float rotorSpeed=1500,rotorWindupSpeed=2700;
  public ParticleSystem downwash;
  [Min(0)]public float downwashRate=26;
  public AudioSource motorLoop;
  [Header("Sound identity (19 Nov 2026; empty = the shared clip above)")]
  [Tooltip("Variants played instead of the single clip of the same role, never the same one twice running. Leave empty to keep the shared set.")]
  public AudioClip[] alertVariants=new AudioClip[0],windupVariants=new AudioClip[0],strikeVariants=new AudioClip[0],slamVariants=new AudioClip[0];
  public AudioClip[] fireVariants=new AudioClip[0],hitVariants=new AudioClip[0],deathVariants=new AudioClip[0],stepVariants=new AudioClip[0];
  [Tooltip("Share the global droid voice budget (VoiceLimiter.Droids): footsteps and hit clangs drop out first in a pack fight; alerts, tells, attacks and deaths always play.")]
  public bool limitVoices=true;
  [Tooltip("Rolling loop (wheeled droids): volume and pitch follow the ground speed; it idles quietly when standing and is silent beyond the source's Max Distance.")]
  public AudioSource rollLoop;
  [Min(.1f)]public float rollFullSpeed=5;
  [Range(0,1)]public float rollIdleVolume=.4f,rollVolume=.85f;
  public Vector2 rollPitch=new Vector2(.75f,1.2f);
  int lastAlertV=-1,lastWindupV=-1,lastStrikeV=-1,lastSlamV=-1,lastFireV=-1,lastHitV=-1,lastDeathV=-1,lastStepV=-1;
  float rollLevel;
  /// Rolling-loop volume now (QA).
  public float RollLevel=>rollLevel;
  /// QA (19 Nov 2026 native check): voice lines played and refused by the budget, and the last clip played.
  public int VoicesPlayed {get;private set;}
  public int VoicesDropped {get;private set;}
  public string LastVoiceClip {get;private set;}
  public bool RollPlaying=>rollLoop&&rollLoop.isPlaying;
  void Say(AudioClip clip,float volume,bool essential)
  {
   if(!voice||!clip)return;
   if(limitVoices&&!VoiceLimiter.Droids.TryAcquire(Time.time,clip.GetHashCode(),clip.length,essential)){VoicesDropped++;return;}
   voice.PlayOneShot(clip,volume);VoicesPlayed++;LastVoiceClip=clip.name;
  }
  void RollAudio(float dt)
  {
   if(!rollLoop||!rollLoop.clip)return;
   bool dead=State==DroidState.Dead;
   float range=rollLoop.maxDistance+5;
   bool inRange=Player&&(Player.transform.position-transform.position).sqrMagnitude<range*range;
   var mix=CombatAudio.RollMix(dead?0:Flat(velocity).magnitude,rollFullSpeed,rollIdleVolume,rollPitch);
   rollLevel=Mathf.MoveTowards(rollLevel,dead||!inRange?0:mix.x*rollVolume,dt*(dead?.8f:2.5f));
   rollLoop.volume=rollLevel;rollLoop.pitch=mix.y;
   if(rollLevel>.001f){if(!rollLoop.isPlaying){rollLoop.time=UnityEngine.Random.Range(0,rollLoop.clip.length*.9f);rollLoop.Play();}}
   else if(rollLoop.isPlaying)rollLoop.Stop();
  }
  public PlayerCombat Player {get;private set;}
  public GameSession Session {get;private set;}
  public Vector3 Home {get;private set;}
  public DroidState State {get;private set;}
  public Health Health {get;private set;}
  public static readonly List<FeralDroid> Active=new List<FeralDroid>();
  /// Height of the top of the model above the transform, measured when bound (health bars and guidance sit just
  /// above it at any scale).
  public float BarHeight {get;private set;}=2;
  /// World point for the health bar: just above the head bone as it animates (skinned droids), else above the
  /// measured top of the model.
  public Vector3 BarAnchor=>topBone?topBone.position+Vector3.up*.3f:transform.position+Vector3.up*(BarHeight+.25f);
  Transform topBone;
  /// The strike being wound up (or just delivered) is a heavy slam.
  public bool Slamming {get;private set;}
  public int Strikes {get;private set;}
  /// Turned on the player (alert, chasing, winding up, recovering or staggered).
  public bool Engaged=>Hostile;
  /// Idle beyond Idle Throttle Distance: standing still, thinking at Far Tick Seconds.
  public bool FarIdle {get;private set;}
  /// A hover wreck has stopped tumbling (walkers: immediately). Loot drops once it has.
  public bool WreckSettled {get;private set;}
  float poise,windupNow=.6f,staggerNow,empUntil=-99,empStripFraction,farClock,settleClock,baseLinearDamping,baseAngularDamping;
  /// Phase 2 combat verbs (21 Nov 2026): EMP armour-strip state.
  public bool EmpDisrupted=>Time.time<empUntil&&empStripFraction>0;
  public float ActiveArmourStrip=>EmpDisrupted?empStripFraction:0;
  public float EffectiveArmour=>CombatVerbs.StrippedArmour(armour,ActiveArmourStrip);
  bool wreckGrounded;
  Vector3 deathPoint;
  Renderer mainRenderer;
  public event Action<FeralDroid> Killed;
  /// Raised when the droid turns on the player (its encounter calls the rest of the pack).
  public event Action<FeralDroid> Alerted;
  public bool Ranged=>attackMode==DroidAttack.Ranged&&boltPrefab;
  public int BoltsFired {get;private set;}
  float pauseFor,nextShot,strafeSign=1,strafeClock,joinAt=-1,flankSide=1;int shotsThisBurst;
  Vector3 lastPlayerPos,playerVelocity;
  bool HasStrafe=>strafeLeft&&strafeRight;
  float timer,wanderWait,bob;
  Vector3 wanderTarget,velocity;
  bool struck;
  MaterialPropertyBlock glowBlock;
  Color glowShown=new Color(-1,-1,-1);
  float flash,rotorSpin,groundY,deadAt;
  bool grounded;
  float[] footBase;bool[] footUp;
  static readonly int EmissionId=Shader.PropertyToID("_EmissionColor");
  Rigidbody body;
  Quaternion homeRotation;
  readonly RaycastHit[] hits=new RaycastHit[12];

  void Awake()
  {
   Health=GetComponent<Health>();body=GetComponent<Rigidbody>();
   Health.Damaged+=OnDamaged;Health.Died+=OnDied;
   if(armour>0)Health.AdjustIncomingDamage=Mitigate;
   if(animationSource)foreach(var clip in new[]{idle,walk,run,attack,hit,death,aim,strafeLeft,strafeRight})
   {
    if(!clip||animationSource[clip.name]!=null)continue;
    animationSource.AddClip(clip,clip.name);
   }
   Loop(idle);Loop(walk);Loop(run);Loop(aim);Loop(strafeLeft);Loop(strafeRight);
   if(aimLaser)aimLaser.enabled=false;
   strafeSign=UnityEngine.Random.value<.5f?-1:1;flankSide=UnityEngine.Random.value<.5f?-1:1;
   bob=UnityEngine.Random.value*10;
   footBase=new float[feet.Length];footUp=new bool[feet.Length];
   for(int i=0;i<footBase.Length;i++)footBase[i]=float.MaxValue;
   rotorSpin=rotorSpeed;
   if(body){baseLinearDamping=body.linearDamping;baseAngularDamping=body.angularDamping;}
   foreach(var r in GetComponentsInChildren<Renderer>())if(r.enabled&&(r is SkinnedMeshRenderer||r is MeshRenderer)){mainRenderer=r;break;}
   UpdateAnimationCulling();
  }
  /// Off-screen idle droids are not animated (their skinned renderers carry real bounds, so they cull); once engaged
  /// or dying they always animate, so fights look and sound exactly as before.
  void UpdateAnimationCulling()
  {
   if(!animationSource)return;
   var want=Hostile||State==DroidState.Dead?AnimationCullingType.AlwaysAnimate:AnimationCullingType.BasedOnRenderers;
   if(animationSource.cullingType!=want)animationSource.cullingType=want;
  }
  bool Visible=>!mainRenderer||mainRenderer.isVisible;
  /// Flat armour after the attacker's penetration (and any active EMP strip), never below the minimum fraction of the hit.
  public static float MitigatedDamage(float incoming,float armour,float penetration,float minFraction)=>Mathf.Max(incoming*Mathf.Clamp01(minFraction),incoming-Mathf.Max(0,armour-Mathf.Max(0,penetration)));
  float Mitigate(float incoming)=>MitigatedDamage(incoming,EffectiveArmour,Player?Player.EffectiveArmourPenetration:0,armourMinFraction);
  void Loop(AnimationClip c){if(animationSource&&c&&animationSource[c.name]!=null)animationSource[c.name].wrapMode=WrapMode.Loop;}
  void OnEnable(){Active.Add(this);}
  void OnDisable(){Active.Remove(this);}
  public void Bind(PlayerCombat player,GameSession session,Vector3 home)
  {
   Player=player;Session=session;Home=home;homeRotation=transform.rotation;
   wanderTarget=home;SetState(DroidState.Idle);Play(idle,1);
   BarHeight=MeasureTop();
  }
  /// Top of the model above the transform: the highest bone of a skinned body (its head end; the droids' skinned
  /// renderers carry deliberately huge culling bounds and centimetre mesh space) or the top of plain mesh renderers
  /// (hover drones). Particles, lines and lights are ignored. Falls back to the aim point.
  float MeasureTop()
  {
   float top=float.MinValue;
   foreach(var r in GetComponentsInChildren<Renderer>())
   {
    if(!r.enabled)continue;
    if(r is SkinnedMeshRenderer skinned){if(skinned.bones!=null)foreach(var b in skinned.bones)if(b&&b.position.y>top){top=b.position.y;topBone=b;}}
    else if(r is MeshRenderer)top=Mathf.Max(top,r.bounds.max.y);
   }
   float fallback=(Health?Health.AimPoint.y:transform.position.y+1)+.9f-transform.position.y;
   return top>float.MinValue?Mathf.Clamp(top-transform.position.y,.2f,8):fallback;
  }
  /// Return home at full health (player knocked down, or the encounter re-arming).
  public void ResetToHome(bool revive)
  {
   if(!Health.Alive&&!revive)return;
   bool wasDead=!Health.Alive;
   CancelInvoke(nameof(Sink));gameObject.SetActive(true);
   if(body){body.isKinematic=true;body.useGravity=false;}
   transform.SetPositionAndRotation(Home,homeRotation);
   foreach(var c in GetComponentsInChildren<Collider>())c.enabled=true;
   if(smoke)smoke.Stop();
   Health.Restore();SetState(DroidState.Idle);Play(idle,1);SnapToGround(1);
   poise=0;Strikes=0;Slamming=false;lungeRecovering=false;lungeCommitted=false;WreckSettled=false;wreckGrounded=false;joinAt=-1;shotsThisBurst=0;staggerNow=staggerSeconds;empUntil=-99;empStripFraction=0;
   if(aimLaser)aimLaser.enabled=false;
   if(body){body.linearDamping=baseLinearDamping;body.angularDamping=baseAngularDamping;}
   if(revive&&wasDead){var loot=GetComponent<LootSource>();if(loot)loot.Revived();}
   flash=0;rotorSpin=rotorSpeed;
   if(motorLoop&&motorLoop.clip){motorLoop.volume=1;if(!motorLoop.isPlaying)motorLoop.Play();}
  }

  /// A saved run already put this one down (burn zones): out of sight, no loot or experience again. ResetToHome(true) revives it.
  public void RetireSilently(){if(!Health.Alive)return;Health.SetDead();SetState(DroidState.Dead);WreckSettled=true;gameObject.SetActive(false);}
  bool Hostile=>State==DroidState.Alert||State==DroidState.Chase||State==DroidState.Windup||State==DroidState.Recover||State==DroidState.Stagger||State==DroidState.Firing||State==DroidState.LungeTell||State==DroidState.Lunge;
  bool PlayerAvailable=>Player&&Player.Health.Alive&&Player.InBerms;
  float PlayerDistance=>Flat(Player.transform.position-transform.position).magnitude;

  void Update()
  {
   if(!Player||State==DroidState.Dead)return;
   if(Session&&Session.State!=CityState.Play)return;
   float dt=Time.deltaTime;
   // Far idle droids stand still and think at a low rate: the player is far outside the aggro radius.
   FarIdle=State==DroidState.Idle&&joinAt<0&&idleThrottleDistance>0&&PlayerDistance>idleThrottleDistance;
   if(FarIdle)
   {
    farClock+=dt;if(farClock<farTickSeconds)return;
    dt=farClock;farClock=0;timer+=dt;RepairStep(dt);
    if(velocity!=Vector3.zero){velocity=Vector3.zero;Play(idle,1);}
    return;
   }
   farClock=0;timer+=dt;
   if(Player){var pp=Player.transform.position;if(dt>0)playerVelocity=Vector3.Lerp(playerVelocity,Flat(pp-lastPlayerPos)/dt,1-Mathf.Exp(-5*dt));lastPlayerPos=pp;}
   if(State==DroidState.Idle||State==DroidState.Returning)RepairStep(dt);
   // called in by the pack: turn on the player even without a line of sight
   if(joinAt>=0&&Time.time>=joinAt){joinAt=-1;if((State==DroidState.Idle||State==DroidState.Returning)&&PlayerAvailable)Alert();}
   switch(State)
   {
    case DroidState.Idle:
     Wander(dt);
     if(PlayerAvailable&&PlayerDistance<SightRadius&&CanSee())Alert();
     break;
    case DroidState.Alert:
     Steer(transform.position,0,dt,Player.transform.position);   // only the separation push moves it
     if(timer>=alertSeconds)SetState(DroidState.Chase);
     break;
    case DroidState.Chase:
     if(!PlayerAvailable||Flat(transform.position-Home).magnitude>leashRadius){SetState(DroidState.Returning);break;}
     if(Ranged){RangedManoeuvre(dt,true);break;}
     if(PlayerDistance<=attackRange)
     {
      lungeRecovering=false;
      Strikes++;Slamming=IsSlam(Strikes,slamEvery);windupNow=Slamming?slamWindupSeconds:windupSeconds;
      SetState(DroidState.Windup);struck=false;Play(attack,AttackRate());
      Say(CombatAudio.Choose(windupVariants,windupClip,ref lastWindupV),windupVolume,true);
      break;
     }
     if(lunge&&LungeReady(Time.time,lungeReadyAt,packLungeAt,lungePackSpacing,PlayerDistance,lungeMinRange,lungeMaxRange)&&CanSee()){StartLungeTell();break;}
     Steer(FlankTarget(),chaseSpeed,dt);Play(run?run:walk,Mathf.Max(.6f,velocity.magnitude/runStrideSpeed));
     break;
    case DroidState.LungeTell:
     LungeTellStep(dt);
     break;
    case DroidState.Lunge:
     LungeStep(dt);
     break;
    case DroidState.Windup:
     if(Ranged){RangedWindup(dt);break;}
     if(!struck)Face(Player.transform.position,dt);
     if(kind==DroidKind.Hover)HoverLunge(dt);
     if(!struck&&timer>=windupNow){struck=true;Strike();}
     if(timer>=windupNow+.2f)SetState(DroidState.Recover);
     break;
    case DroidState.Firing:
     RangedFiring(dt);
     break;
    case DroidState.Recover:
     if(Ranged){if(!PlayerAvailable){SetState(DroidState.Returning);break;}RangedManoeuvre(dt,false);if(timer>=pauseFor){pauseFor=0;SetState(DroidState.Chase);}break;}
     if(kind==DroidKind.Hover)Steer(transform.position,0,dt);
     if(timer>=(lungeRecovering?lungeRecoverSeconds:Slamming?slamRecoverSeconds:recoverSeconds)){lungeRecovering=false;SetState(DroidState.Chase);}
     break;
    case DroidState.Stagger:
     if(timer>=Mathf.Max(staggerSeconds,staggerNow))SetState(DroidState.Chase);
     break;
    case DroidState.Returning:
     Steer(Home,wanderSpeed*1.6f,dt);Play(walk,Mathf.Max(.6f,velocity.magnitude/walkStrideSpeed));
     if(Flat(transform.position-Home).magnitude<1){SetState(DroidState.Idle);velocity=Vector3.zero;}
     if(PlayerAvailable&&PlayerDistance<SightRadius*.6f&&CanSee())Alert();
     break;
   }
   if(eyeLight)
   {
    float target=State==DroidState.Windup||State==DroidState.Firing||State==DroidState.LungeTell?eyeHostile*(1.3f+.4f*Mathf.Sin(Time.time*40)):Hostile?eyeHostile:eyeCalm;
    eyeLight.intensity=Mathf.MoveTowards(eyeLight.intensity,target,dt*12);
   }
   if(kind==DroidKind.Hover)HoverPose(dt);else if(kind==DroidKind.Wheeled)WheelPose(dt);
  }

  void RepairStep(float dt){if(repairPerSecond>0&&Health.Alive&&Health.Current<Health.max&&Time.time-Health.LastDamageTime>4)Health.Heal(repairPerSecond*dt);}
  void Alert()
  {
   SetState(DroidState.Alert);Play(idle,1.6f);
   Say(CombatAudio.Choose(alertVariants,alertClip,ref lastAlertV),1,true);
   Alerted?.Invoke(this);
  }
  /// The pack calls this droid in: it turns on the player after the delay (if it is still idle or heading home).
  public void JoinFight(float delay){if(State==DroidState.Idle||State==DroidState.Returning)joinAt=joinAt>=0?Mathf.Min(joinAt,Time.time+delay):Time.time+delay;}
  void SetState(DroidState s)
  {
   if(State==DroidState.Windup&&s!=DroidState.Windup&&aimLaser)aimLaser.enabled=false;
   if(s!=DroidState.Stagger)staggerNow=staggerSeconds;
   State=s;timer=0;UpdateAnimationCulling();
  }
  /// Close-quarters shove (Phase 2): pushes the droid back along the ground, interrupts non-slam windups and staggers it.
  public void ApplyShove(Vector3 awayDir,float knockback,float staggerFor,float damage)
  {
   if(!Health||!Health.Alive||State==DroidState.Dead)return;
   var dir=Flat(awayDir);if(dir.sqrMagnitude<1e-4f)dir=-Flat(transform.forward);
   dir=dir.sqrMagnitude>1e-4f?dir.normalized:Vector3.forward;
   float step=Mathf.Max(0,knockback);
   if(step>0&&!Blocked(dir))
   {
    transform.position+=dir*step;
    SnapToGround(1);
   }
   if(damage>0)Health.Damage(damage,transform.position+Vector3.up);
   if(!Health.Alive)return;
   if(!(State==DroidState.Windup&&Slamming)&&State!=DroidState.Lunge)
   {
    poise=0;lastStaggerAt=Time.time;staggerNow=Mathf.Max(staggerSeconds,staggerFor);
    SetState(DroidState.Stagger);Play(hit,1.3f);
   }
  }
  /// Nano EMP Disruptor (Phase 2): interrupts any active attack/laser, stuns the droid and strips flat armour for a duration.
  public void ApplyEmp(float stunFor,float stripFraction,float stripSeconds)
  {
   if(organic)return;
   if(!Health||!Health.Alive||State==DroidState.Dead)return;
   if(State==DroidState.Idle||State==DroidState.Returning||State==DroidState.Alert){bool wasCalm=State!=DroidState.Alert;SetState(DroidState.Chase);if(wasCalm)Alerted?.Invoke(this);}
   if(aimLaser)aimLaser.enabled=false;
   empStripFraction=Mathf.Max(empStripFraction,Mathf.Clamp01(stripFraction));
   empUntil=Mathf.Max(empUntil,Time.time+Mathf.Max(0,stripSeconds));
   poise=0;lastStaggerAt=Time.time;staggerNow=Mathf.Max(staggerSeconds,stunFor);
   SetState(DroidState.Stagger);Play(hit,1.1f);
   flash=1.8f;
   if(sparks){sparks.transform.position=transform.position+Vector3.up*1.1f;sparks.Emit(24);}
   Say(CombatAudio.Choose(hitVariants,hitClip,ref lastHitV),.95f,true);
  }

  // ------------------------------------------------------------------ melee approach
  /// Melee chase target: the player, offset to this droid's flank side while still far, so a pack spreads around them.
  Vector3 FlankTarget()
  {
   var p=Player.transform.position;
   if(flank<=0)return p;
   var to=Flat(p-transform.position);float d=to.magnitude;
   if(d<4)return p;
   var side=Vector3.Cross(Vector3.up,to/d)*flankSide;
   return p+side*Mathf.Min(4,d*flank);
  }

  // ------------------------------------------------------------------ ranged
  Vector3 MuzzlePoint=>muzzle?muzzle.position:transform.position+Vector3.up*(kind==DroidKind.Hover?0:1.4f)+transform.forward*.6f;
  Vector3 PlayerAim=>Player.Health?Player.Health.AimPoint:Player.transform.position+Vector3.up*1.2f;
  /// Clear line of fire from the muzzle to the player's chest (droids and the player don't block it).
  bool LineOfFire()
  {
   var from=MuzzlePoint;var to=PlayerAim;var dir=to-from;float len=dir.magnitude;if(len<.01f)return true;
   int n=Physics.RaycastNonAlloc(from,dir/len,hits,len,groundMask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++){var c=hits[i].collider;if(!c.transform.IsChildOf(transform)&&!c.GetComponentInParent<PlayerMotor>()&&!c.GetComponentInParent<FeralDroid>())return false;}
   return true;
  }
  /// Between volleys: close in when out of range or blind, back off when crowded, otherwise strafe around the player
  /// drifting toward Preferred Range. In Chase it opens fire once it has a clear shot and its pause is over.
  void RangedManoeuvre(float dt,bool mayFire)
  {
   float d=PlayerDistance;var to=Flat(Player.transform.position-transform.position);var dir=d>.01f?to/d:transform.forward;
   bool clear=d<=fireRange&&LineOfFire();
   strafeClock-=dt;
   if(strafeClock<=0||(velocity.sqrMagnitude<.05f&&timer>.6f)){strafeSign=-strafeSign;strafeClock=UnityEngine.Random.Range(1.6f,3.4f);}
   var side=Vector3.Cross(Vector3.up,dir)*strafeSign;
   Vector3 goal;float speed;bool facePlayer=kind==DroidKind.Hover||HasStrafe;
   if(!clear&&d>retreatRange){goal=Player.transform.position+side*Mathf.Min(6,d*.3f);speed=chaseSpeed;facePlayer=kind==DroidKind.Hover;}
   else if(d<retreatRange){goal=transform.position-dir*4+side*2;speed=chaseSpeed;}
   else{goal=transform.position+side*3+dir*Mathf.Clamp((d-preferredRange+flankSide*1.5f)*.35f,-3,3)+Vector3.Cross(Vector3.up,dir)*flankSide*2f;speed=strafeSpeed;}   // each droid holds its own band and side
   Steer(goal,speed,dt,facePlayer?Player.transform.position:(Vector3?)null);
   if(kind==DroidKind.Walker)
   {
    var local=Quaternion.Inverse(transform.rotation)*velocity;
    if(HasStrafe&&Mathf.Abs(local.x)>Mathf.Abs(local.z)&&Mathf.Abs(local.x)>.3f)Play(local.x>0?strafeRight:strafeLeft,Mathf.Max(.6f,Mathf.Abs(local.x)/walkStrideSpeed));
    else if(velocity.magnitude>walkStrideSpeed*1.4f&&run)Play(run,Mathf.Max(.6f,velocity.magnitude/runStrideSpeed));
    else if(velocity.sqrMagnitude>.04f)Play(walk,Mathf.Max(.5f,velocity.magnitude/walkStrideSpeed));
    else Play(aim?aim:idle,1);
   }
   if(mayFire&&clear&&timer>=pauseFor)
   {
    windupNow=windupSeconds;SetState(DroidState.Windup);
    if(aim)Play(aim,1);
    Say(CombatAudio.Choose(windupVariants,windupClip,ref lastWindupV),windupVolume,true);
   }
  }
  void RangedWindup(float dt)
  {
   if(!PlayerAvailable){SetState(DroidState.Returning);return;}
   Steer(transform.position,0,dt,Player.transform.position);
   Face(Player.transform.position,dt*1.6f);
   if(kind==DroidKind.Walker)Play(aim?aim:idle,1);
   var from=MuzzlePoint;var at=PredictedAim(from);
   if(aimLaser)
   {
    float p=Mathf.Clamp01(timer/Mathf.Max(.05f,windupNow));
    aimLaser.enabled=true;aimLaser.SetPosition(0,from);aimLaser.SetPosition(1,Vector3.Lerp(from,at,Mathf.Min(1,.15f+p*1.2f)));
    aimLaser.widthMultiplier=Mathf.Lerp(.012f,.035f,p*p);
   }
   // the tell is broken if the player gets behind cover: back to manoeuvring, short pause
   if(timer>.25f&&!LineOfFire()){pauseFor=.5f;SetState(DroidState.Chase);return;}
   if(timer>=windupNow){shotsThisBurst=0;nextShot=0;SetState(DroidState.Firing);if(!fireClipPerShot&&attack)Play(attack,1);}
  }
  void RangedFiring(float dt)
  {
   if(!PlayerAvailable){SetState(DroidState.Returning);return;}
   Steer(transform.position,0,dt,Player.transform.position);
   Face(Player.transform.position,dt*1.6f);
   if(timer>=nextShot&&shotsThisBurst<burstCount)
   {
    FireBolt();shotsThisBurst++;nextShot+=burstInterval;
    if(fireClipPerShot&&attack&&animationSource&&animationSource[attack.name]!=null){animationSource[attack.name].time=0;animationSource.CrossFade(attack.name,.05f);}
   }
   if(shotsThisBurst>=burstCount&&timer>=nextShot)
   {
    pauseFor=UnityEngine.Random.Range(volleyPause.x,Mathf.Max(volleyPause.x,volleyPause.y));
    SetState(DroidState.Recover);strafeSign=-strafeSign;
   }
  }
  Vector3 PredictedAim(Vector3 from)
  {
   var at=PlayerAim;float t=Vector3.Distance(from,at)/Mathf.Max(1,boltSpeed);
   return at+playerVelocity*t*leadFactor;
  }
  void FireBolt()
  {
   var from=MuzzlePoint;var at=PredictedAim(from);
   var dir=(at-from).normalized;
   var spread=UnityEngine.Random.insideUnitCircle*aimSpread;
   dir=Quaternion.AngleAxis(spread.x,Vector3.up)*Quaternion.AngleAxis(spread.y,Vector3.Cross(dir,Vector3.up).normalized)*dir;
   DroidBolt.Fire(boltPrefab,this,from,dir,boltSpeed,boltDamage);BoltsFired++;
   flash=Mathf.Max(flash,.45f);
   Say(CombatAudio.Choose(fireVariants,fireClip,ref lastFireV),fireVolume*UnityEngine.Random.Range(.85f,1f),true);
   if(sparks&&(!Session||!Session.reducedMotion)){sparks.transform.position=from;sparks.Emit(4);}
  }
  // A slam may play the attack slower (a heavier swing that still lands on the blow); ordinary strikes keep the old floor.
  float AttackRate(){return attack?Mathf.Max(Slamming?.3f:.5f,attack.length*attackImpact/Mathf.Max(.05f,windupNow)):1;}
  /// Strike number n (1-based) is a slam when every is set and n is a multiple of it.
  public static bool IsSlam(int strike,int every)=>every>0&&strike>0&&strike%every==0;
  /// Stagger resistance: a hit staggers once enough damage has built up since the last stagger.
  public static bool Staggers(float poiseAfterHit,float threshold)=>poiseAfterHit>=threshold;

  // ------------------------------------------------------------------ lunge
  void StartLungeTell()
  {
   SetState(DroidState.LungeTell);lungeCommitted=false;lungeHit=false;lungeRecovering=false;
   packLungeAt=Time.time;LungesStarted++;
   Say(CombatAudio.Choose(windupVariants,windupClip,ref lastWindupV),windupVolume,true);
  }
  void LungeTellStep(float dt)
  {
   if(!PlayerAvailable){SetState(DroidState.Returning);return;}
   if(!lungeCommitted)
   {
    // keeps closing at full chase speed: running straight away gains almost nothing during the tell
    Steer(Player.transform.position,chaseSpeed,dt);
    if(timer>=lungeTellSeconds*lungeCommitFraction)CommitLunge();
   }
   else Steer(transform.position+lungeDir*4,chaseSpeed,dt);
   Play(run?run:walk,Mathf.Max(.6f,velocity.magnitude/runStrideSpeed));
   if(timer>=lungeTellSeconds)StartDash();
  }
  void CommitLunge()
  {
   lungeCommitted=true;
   var p=Player.transform.position;
   float remaining=Mathf.Max(0,lungeTellSeconds-timer);
   float dash=Flat(p-transform.position).magnitude/Mathf.Max(1,lungeDashSpeed);
   lungeAim=p+Flat(playerVelocity)*lungeLead*(remaining+dash);
   var to=Flat(lungeAim-transform.position);
   lungeDir=to.sqrMagnitude>.01f?to.normalized:Flat(transform.forward).normalized;
  }
  void StartDash()
  {
   if(!lungeCommitted)CommitLunge();
   lungeTravel=Mathf.Min(lungeDashMax,Flat(lungeAim-transform.position).magnitude+lungeOvershoot);
   lungeTravelled=0;
   SetState(DroidState.Lunge);
   transform.rotation=Quaternion.LookRotation(lungeDir);
   // the attack swing lands as the dash ends
   if(attack)Play(attack,Mathf.Max(.5f,attack.length*attackImpact/Mathf.Max(.05f,lungeTravel/Mathf.Max(1,lungeDashSpeed))));
  }
  void LungeStep(float dt)
  {
   float step=Mathf.Min(lungeDashSpeed*dt,Mathf.Max(0,lungeTravel-lungeTravelled));
   if(step>0&&Blocked(lungeDir))step=lungeTravel-lungeTravelled;   // ran into cover: the dash ends here
   else{transform.position+=lungeDir*step;SnapToGround(1);}
   lungeTravelled+=step;velocity=lungeDir*lungeDashSpeed;
   if(!lungeHit&&PlayerAvailable&&LungeReaches(transform.position,lungeDir,Player.transform.position,lungeHitRadius,lungeHitAngle))
   {
    lungeHit=true;float before=Player.Health.Current;
    Player.Health.Damage(lungeDamage,transform.position);
    if(Player.Health.Current<before)LungeHits++;
    Say(CombatAudio.Choose(strikeVariants,strikeClip,ref lastStrikeV),1,true);
   }
   if(lungeTravelled<lungeTravel-1e-4f)return;
   if(!lungeHit)Say(CombatAudio.Choose(strikeVariants,strikeClip,ref lastStrikeV),.7f,true);
   velocity=Vector3.zero;lungeReadyAt=Time.time+lungeCooldown;lungeRecovering=true;
   SetState(DroidState.Recover);
  }
  /// Crouch and lean on the visual through the tell and the dash (after animation), eased back afterwards.
  void LungePose(float dt)
  {
   if(!lunge||!animationSource||animationSource.transform==transform)return;
   var v=animationSource.transform;
   if(!lungePoseCached){lungePoseCached=true;lungeBasePos=v.localPosition;lungeBaseRot=v.localRotation;}
   bool on=State==DroidState.LungeTell||State==DroidState.Lunge;
   bool reduced=Session&&Session.reducedMotion;
   float before=lungePose;
   lungePose=Mathf.MoveTowards(lungePose,on?1:0,dt*(on?5:3));
   if(lungePose<=0&&before<=0)return;
   float k=Mathf.SmoothStep(0,1,lungePose)*(reduced?.5f:1);
   v.localPosition=lungeBasePos+Vector3.down*lungeCrouch*k;
   v.localRotation=lungeBaseRot*Quaternion.Euler(lungeLean*k,0,0);
  }

  void Strike()
  {
   if(Slamming){Slam();return;}
   Say(CombatAudio.Choose(strikeVariants,strikeClip,ref lastStrikeV),1,true);
   if(!PlayerAvailable)return;
   var to=Flat(Player.transform.position-transform.position);
   if(to.magnitude<=attackRange+.6f&&Vector3.Angle(Flat(transform.forward),to)<75)Player.Health.Damage(strikeDamage,transform.position);
  }

  /// Heavy slam: ground burst, then damage to the player anywhere within the radius.
  void Slam()
  {
   Say(CombatAudio.Choose(slamVariants,slamClip?slamClip:CombatAudio.Choose(strikeVariants,strikeClip,ref lastStrikeV),ref lastSlamV),1,true);
   bool reduced=Session&&Session.reducedMotion;
   if(sparks){sparks.transform.position=transform.position+Vector3.up*.3f;sparks.Emit(reduced?12:36);}
   if(footDust)
   {
    for(int i=0;i<8;i++)
    {
     var a=i*Mathf.PI/4;var at=transform.position+new Vector3(Mathf.Cos(a),0,Mathf.Sin(a))*slamRadius*.45f;
     footDust.Emit(new ParticleSystem.EmitParams{position=new Vector3(at.x,transform.position.y+.05f,at.z),applyShapeToPosition=true},reduced?1:4);
    }
   }
   if(PlayerAvailable&&PlayerDistance<=slamRadius)Player.Health.Damage(slamDamage,transform.position);
  }

  void Wander(float dt)
  {
   if(Flat(wanderTarget-transform.position).magnitude<.4f)
   {
    wanderWait-=dt;velocity=Vector3.zero;Play(idle,1);
    if(wanderWait<=0){var r=UnityEngine.Random.insideUnitCircle*wanderRadius;wanderTarget=Home+new Vector3(r.x,0,r.y);wanderWait=UnityEngine.Random.Range(2.5f,6f);}
    return;
   }
   Steer(wanderTarget,wanderSpeed,dt);Play(walk,Mathf.Max(.5f,velocity.magnitude/walkStrideSpeed));
  }

  /// Ground steering: go around blocking colliders, keep apart from other droids, stay on the terrain.
  void Steer(Vector3 target,float speed,float dt)=>Steer(target,speed,dt,null);
  /// faceAt: keep facing this point (ranged strafing) instead of the direction of travel.
  void Steer(Vector3 target,float speed,float dt,Vector3? faceAt)
  {
   var to=Flat(target-transform.position);
   Vector3 dir=to.sqrMagnitude>.01f?to.normalized:Vector3.zero;
   if(dir!=Vector3.zero&&Blocked(dir))
   {
    var left=Quaternion.Euler(0,-55,0)*dir;var right=Quaternion.Euler(0,55,0)*dir;
    dir=!Blocked(right)?right:!Blocked(left)?left:Quaternion.Euler(0,100,0)*dir;
   }
   // separation from other droids: a push of its own, so it also works while standing, aiming or firing
   var push=Vector3.zero;
   foreach(var other in Active)
   {
    if(other==this||other.State==DroidState.Dead||!other.gameObject.activeInHierarchy)continue;
    float minSep=Mathf.Max(separation,other.separation);
    var away=Flat(transform.position-other.transform.position);float d=away.magnitude;
    if(d<minSep&&d>.001f)push+=away/d*(minSep-d);
    else if(d<=.001f)push+=new Vector3(flankSide,0,0)*minSep;
   }
   dir=Flat(dir);if(dir.sqrMagnitude>1)dir.Normalize();
   velocity=Vector3.Lerp(velocity,dir*speed+push*1.5f,1-Mathf.Exp(-6*dt));
   if(faceAt.HasValue)Face(faceAt.Value,dt);
   else if(velocity.sqrMagnitude>.01f)Face(transform.position+velocity,dt);
   transform.position+=velocity*dt;
   SnapToGround(dt);
  }
  bool Blocked(Vector3 dir)
  {
   var origin=transform.position+Vector3.up*(kind==DroidKind.Hover?0:.9f);
   int n=Physics.SphereCastNonAlloc(origin,.4f,dir,hits,1.3f,groundMask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++)
   {
    var c=hits[i].collider;
    if(c.transform.IsChildOf(transform)||c.GetComponentInParent<FeralDroid>()||c.GetComponentInParent<PlayerMotor>())continue;
    if(hits[i].normal.y>.6f)continue; // walkable slope
    return true;
   }
   return false;
  }
  bool CanSee()
  {
   var eye=transform.position+Vector3.up*1.3f;var target=Player.transform.position+Vector3.up*1.2f;
   int n=Physics.RaycastNonAlloc(eye,(target-eye).normalized,hits,Vector3.Distance(eye,target),groundMask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++){var c=hits[i].collider;if(!c.transform.IsChildOf(transform)&&!c.GetComponentInParent<PlayerMotor>()&&!c.GetComponentInParent<FeralDroid>())return false;}
   return true;
  }
  void Face(Vector3 point,float dt)
  {
   var to=Flat(point-transform.position);if(to.sqrMagnitude<.001f)return;
   transform.rotation=Quaternion.Slerp(transform.rotation,Quaternion.LookRotation(to),1-Mathf.Exp(-turnSpeed*dt));
  }
  void SnapToGround(float dt)
  {
   if(!GroundHeight(transform.position,out float y)){grounded=false;return;}
   grounded=true;groundY=y;
   var p=transform.position;
   if(kind==DroidKind.Hover)p.y=Mathf.Lerp(p.y,y+hoverHeight,1-Mathf.Exp(-4*dt));else p.y=y;
   transform.position=p;
  }
  bool GroundHeight(Vector3 at,out float y)
  {
   y=0;float best=float.MinValue;
   int n=Physics.RaycastNonAlloc(at+Vector3.up*(kind==DroidKind.Hover?1:2.2f),Vector3.down,hits,8,groundMask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++)
   {
    var c=hits[i].collider;
    if(c.transform.IsChildOf(transform)||c.GetComponentInParent<FeralDroid>()||c.GetComponentInParent<PlayerMotor>())continue;
    if(hits[i].point.y>best)best=hits[i].point.y;
   }
   if(best==float.MinValue)return false;y=best;return true;
  }

  // Hover drones: bob and bank on their own, pull back, then dart at the player.
  void HoverPose(float dt)
  {
   bob+=dt*2.3f;
   var visual=animationSource?animationSource.transform:transform.childCount>0?transform.GetChild(0):null;
   if(!visual)return;
   var local=Quaternion.Inverse(transform.rotation)*velocity;
   visual.localPosition=new Vector3(0,Mathf.Sin(bob)*.08f,0);
   visual.localRotation=Quaternion.Euler(Mathf.Clamp(local.z*6,-20,20),0,Mathf.Clamp(-local.x*8,-20,20));
  }
  // Wheeled droids: the body leans into turns and pitches with acceleration; the wheel rolls with the ground speed.
  float wheelHeading,wheelSpeed,wheelRoll,wheelPitch;
  void WheelPose(float dt)
  {
   var visual=transform.childCount>0?transform.GetChild(0):null;if(!visual||dt<=0)return;
   float heading=transform.eulerAngles.y;float rate=Mathf.DeltaAngle(wheelHeading,heading)/dt;wheelHeading=heading;
   float speed=Flat(velocity).magnitude;float accel=(speed-wheelSpeed)/dt;wheelSpeed=speed;
   float roll=Mathf.Clamp(-rate*leanPerTurnRate*Mathf.Clamp01(speed/2f),-maxLean,maxLean);
   float pitch=Mathf.Clamp(accel*pitchPerAccel,-maxLean,maxLean);
   wheelRoll=Mathf.Lerp(wheelRoll,roll,1-Mathf.Exp(-6*dt));wheelPitch=Mathf.Lerp(wheelPitch,pitch,1-Mathf.Exp(-5*dt));
   bob+=dt*(1.5f+speed*.6f);
   visual.localRotation=Quaternion.Euler(wheelPitch+Mathf.Sin(bob)*.8f,0,wheelRoll+Mathf.Sin(bob*.7f)*.6f);
   visual.localPosition=new Vector3(0,Mathf.Abs(Mathf.Sin(bob*1.3f))*.01f*Mathf.Min(speed,4),0);
  }
  void WheelSpin(float dt)
  {
   if(!wheel||State==DroidState.Dead)return;
   float v=Vector3.Dot(velocity,transform.forward);
   wheel.Rotate(v/Mathf.Max(.01f,wheelRadius)*Mathf.Rad2Deg*dt,0,0,Space.Self);
  }
  void HoverLunge(float dt)
  {
   var to=Flat(Player.transform.position-transform.position);
   float phase=timer/Mathf.Max(.05f,windupSeconds);
   // back off during the tell, then dash through the strike point
   velocity=phase<1?-to.normalized*1.2f:to.normalized*9f;
   if(phase>=1&&to.magnitude<.9f)velocity=Vector3.zero;
   transform.position+=velocity*dt;SnapToGround(dt);
  }

  void Play(AnimationClip clip,float speed)
  {
   if(!animationSource||!clip||animationSource[clip.name]==null)return;
   var state=animationSource[clip.name];state.speed=speed;
   if(!animationSource.IsPlaying(clip.name)||(clip==attack||clip==hit)&&timer==0)
   {
    if(clip==attack||clip==hit){state.wrapMode=WrapMode.ClampForever;state.time=0;}
    animationSource.CrossFade(clip.name,.12f);
   }
  }

  // ------------------------------------------------------------------ presentation (after animation)
  /// Optic glow (the state telegraph), walker foot plants and hover rotors, downwash and motor pitch.
  /// Runs even while a city modal pauses behaviour so the droids never freeze visually.
  void LateUpdate()
  {
   float dt=Time.deltaTime;bool reduced=Session&&Session.reducedMotion;
   Glow(dt,reduced);
   LungePose(dt);
   bool visible=Visible;
   // The optic light only matters where it can be seen, or in a fight.
   if(eyeLight){bool lit=visible||Hostile;if(eyeLight.enabled!=lit)eyeLight.enabled=lit;}
   RollAudio(dt);   // before the far-idle exit: an idle Sentinel is heard (its motor) before it is seen
   if(FarIdle&&!visible)return;
   if(kind==DroidKind.Walker)Footsteps(reduced);else if(kind==DroidKind.Hover)Rotors(dt,reduced);else WheelSpin(dt);
  }
  // Hover wrecks: stop the tumble within Wreck Max Travel, damp it once it lands, then freeze it where it rests.
  void FixedUpdate()
  {
   if(State!=DroidState.Dead||WreckSettled||!body||body.isKinematic)return;
   var travel=body.position-deathPoint;travel.y=0;
   if(travel.magnitude>wreckMaxTravel){var v=body.linearVelocity;v.x=0;v.z=0;body.linearVelocity=v;}
   if(wreckGrounded){body.linearDamping=Mathf.Max(baseLinearDamping,4);body.angularDamping=Mathf.Max(baseAngularDamping,4);}
   bool still=body.linearVelocity.sqrMagnitude<.05f&&body.angularVelocity.sqrMagnitude<.3f;
   settleClock=wreckGrounded&&still?settleClock+Time.fixedDeltaTime:0;
   if(settleClock>.35f||Time.time-deadAt>4)SettleWreck();
  }
  void OnCollisionEnter(Collision c){if(State==DroidState.Dead)wreckGrounded=true;}
  void SettleWreck()
  {
   WreckSettled=true;
   if(!body)return;
   if(!body.isKinematic){body.linearVelocity=Vector3.zero;body.angularVelocity=Vector3.zero;}
   body.isKinematic=true;body.linearDamping=baseLinearDamping;body.angularDamping=baseAngularDamping;
  }
  Color glowNow;
  void Glow(float dt,bool reduced)
  {
   if(glowRenderers==null||glowRenderers.Length==0)return;
   Color target;float rate=10;
   if(State==DroidState.Dead)
   {
    // optics die with a short stutter, then stay dark
    float t=Time.time-deadAt;rate=40;
    target=t<.7f&&!reduced&&Mathf.PerlinNoise(Time.time*28,3.1f)>.45f?glowHostile*.5f:Color.black;
   }
   else if(State==DroidState.Windup||State==DroidState.Firing||State==DroidState.LungeTell||State==DroidState.Lunge)
   {
    // flare builds through the wind-up (or the lunge's tell) and peaks as the blow lands
    float p=State==DroidState.Firing||State==DroidState.Lunge?1:Mathf.Clamp01(timer/Mathf.Max(.05f,State==DroidState.LungeTell?lungeTellSeconds:windupNow));rate=30;
    target=Color.Lerp(glowHostile,glowWindup,p*p)*(Slamming?1.35f:1);
    if(!reduced)target*=1+.3f*Mathf.Sin(Time.time*38);
   }
   else if(EmpDisrupted)
   {
    target=new Color(.35f,2.6f,3.2f)*(reduced?1f:.8f+.35f*Mathf.Sin(Time.time*32));rate=24;
   }
   else target=Hostile?glowHostile:glowCalm;
   glowNow=Color.Lerp(glowNow,target,1-Mathf.Exp(-rate*dt));
   flash=Mathf.MoveTowards(flash,0,dt*4);
   var shown=glowNow+new Color(1,.85f,.7f)*(flash*hitFlash);
   if(Mathf.Abs(shown.r-glowShown.r)+Mathf.Abs(shown.g-glowShown.g)+Mathf.Abs(shown.b-glowShown.b)<.02f)return;
   glowShown=shown;
   if(glowBlock==null)glowBlock=new MaterialPropertyBlock();
   foreach(var r in glowRenderers){if(!r)continue;r.GetPropertyBlock(glowBlock);glowBlock.SetColor(EmissionId,shown);r.SetPropertyBlock(glowBlock);}
  }
  void Footsteps(bool reduced)
  {
   if(feet.Length==0||State==DroidState.Dead)return;
   if(footBase==null||footBase.Length!=feet.Length){footBase=new float[feet.Length];footUp=new bool[feet.Length];for(int i=0;i<feet.Length;i++)footBase[i]=float.MaxValue;}
   bool moving=velocity.sqrMagnitude>.09f;float y0=transform.position.y;
   for(int i=0;i<feet.Length;i++)
   {
    var f=feet[i];if(!f)continue;
    float h=f.position.y-y0;
    footBase[i]=Mathf.Min(footBase[i]+Time.deltaTime*.02f,h); // lowest recent height, slowly forgotten
    if(h>footBase[i]+footLift)footUp[i]=true;
    else if(footUp[i]&&h<footBase[i]+footPlant){footUp[i]=false;if(moving)Plant(f.position,reduced);}
   }
  }
  void Plant(Vector3 at,bool reduced)
  {
   if(footDust)
   {
    var e=new ParticleSystem.EmitParams{position=new Vector3(at.x,transform.position.y+.04f,at.z),applyShapeToPosition=true};
    footDust.Emit(e,reduced?2:6);
   }
   var shared=footstepClips.Length>0?footstepClips[UnityEngine.Random.Range(0,footstepClips.Length)]:null;
   Say(CombatAudio.Choose(stepVariants,shared,ref lastStepV),footstepVolume*UnityEngine.Random.Range(.75f,1f),false);
  }
  void Rotors(float dt,bool reduced)
  {
   bool dead=State==DroidState.Dead;
   float target=dead?0:State==DroidState.Windup?rotorWindupSpeed:rotorSpeed;
   rotorSpin=Mathf.MoveTowards(rotorSpin,target,dt*(dead?700:3500));
   for(int i=0;i<rotors.Length;i++)if(rotors[i])rotors[i].Rotate(0,rotorSpin*dt*(i%2==0?1:-1),0,Space.Self);
   if(motorLoop)
   {
    float idleRatio=Mathf.Clamp01(rotorSpin/Mathf.Max(1,rotorSpeed));
    float rev=Mathf.Clamp01((rotorSpin-rotorSpeed)/Mathf.Max(1,rotorWindupSpeed-rotorSpeed));
    motorLoop.pitch=.4f+.6f*idleRatio+.45f*rev+(Hostile&&!dead?.06f:0);
    motorLoop.volume=idleRatio;
    if(dead&&idleRatio<.02f&&motorLoop.isPlaying)motorLoop.Stop();
   }
   if(downwash)
   {
    var em=downwash.emission;
    float height=transform.position.y-groundY;
    bool on=grounded&&!dead&&height<3.2f;
    em.rateOverTimeMultiplier=on?downwashRate*Mathf.Clamp01(1.45f-height*.35f)*(reduced?.4f:1):0;
    if(on)downwash.transform.position=new Vector3(transform.position.x,groundY+.05f,transform.position.z);
   }
  }

  void OnDamaged(float amount,Vector3 point)
  {
   bool critical=criticalPending;criticalPending=false;
   if(amount<=0)return;
   flash=critical?1.6f:1;
   if(sparks){sparks.transform.position=point;sparks.Emit(critical?18:10);}
   Say(CombatAudio.Choose(hitVariants,hitClip,ref lastHitV),.8f,false);
   if(!Health.Alive)return;
   if(State==DroidState.Idle||State==DroidState.Returning||State==DroidState.Alert){bool wasCalm=State!=DroidState.Alert;SetState(DroidState.Chase);if(wasCalm)Alerted?.Invoke(this);}
   poise+=amount*(critical?criticalPoiseScale:1);
   // A slam in progress cannot be interrupted; elites need enough damage between staggers.
   if(StaggerReady(Time.time,lastStaggerAt,staggerImmunity,criticalStaggerImmunity,critical)&&(State!=DroidState.Windup||Ranged)&&State!=DroidState.Firing&&State!=DroidState.Lunge&&Staggers(poise,staggerThreshold))
   {
    if(critical)CriticalStaggers++;
    poise=0;lastStaggerAt=Time.time;SetState(DroidState.Stagger);Play(hit,1.4f);
    if(Player)transform.position+=Flat(transform.position-Player.transform.position).normalized*.25f;
   }
  }
  void OnDied()
  {
   SetState(DroidState.Dead);velocity=Vector3.zero;deadAt=Time.time;joinAt=-1;
   if(aimLaser)aimLaser.enabled=false;
   deathPoint=transform.position;wreckGrounded=false;settleClock=0;WreckSettled=kind==DroidKind.Walker||!body;
   Say(CombatAudio.Choose(deathVariants,deathClip,ref lastDeathV),1,true);
   if(eyeLight)eyeLight.intensity=0;
   if(sparks)sparks.Emit(30);
   if(smoke)smoke.Play();
   if(kind!=DroidKind.Walker&&body)
   {
    body.isKinematic=false;body.useGravity=true;
    body.AddForce(Vector3.up*1.5f+UnityEngine.Random.insideUnitSphere,ForceMode.VelocityChange);
    body.AddTorque(UnityEngine.Random.insideUnitSphere*4,ForceMode.VelocityChange);
   }
   else if(death&&animationSource){var s=animationSource[death.name];s.wrapMode=WrapMode.ClampForever;s.speed=1;animationSource.CrossFade(death.name,.1f);}
   // keep blocking the player until it sinks, but no longer as a target
   Killed?.Invoke(this);
   Invoke(nameof(Sink),corpseSeconds);
  }
  void Sink(){if(State==DroidState.Dead){if(smoke)smoke.Stop();gameObject.SetActive(false);}}
  static Vector3 Flat(Vector3 v){v.y=0;return v;}
  void OnDestroy(){if(Health){Health.Damaged-=OnDamaged;Health.Died-=OnDied;}}
 }
}
