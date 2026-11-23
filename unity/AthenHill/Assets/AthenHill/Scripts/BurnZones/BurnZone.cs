using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Random=UnityEngine.Random;
namespace AthenHill
{
 /// One burn-zone pocket. It ticks its hazards and salvage while the player is near, keeps score of noise, says when
 /// the pocket is quiet, and keeps it from ever being safe: responders keep walking in.
 public class BurnZone:MonoBehaviour
 {
  public string id,title;
  public int tier;
  [Min(5)]public float radius=23;
  public GameSession session;
  public PlayerCombat player;
  public BurnHazard[] hazards=new BurnHazard[0];
  public BurnSalvage[] salvage=new BurnSalvage[0];
  public DroidEncounter[] encounters=new DroidEncounter[0];
  public BurnClaim[] claims=new BurnClaim[0];
  [Header("Warden post")]
  public WorldInteractable post;
  [TextArea]public string warning;
  [Header("Never safe")]
  public FeralDroid[] responderPrefabs=new FeralDroid[0];
  public Transform[] responderPoints=new Transform[0];
  public Vector2 respondEvery=new Vector2(110,170);
  [Min(0)]public int maxResponders=2;
  public AudioClip responderClip;
  [Header("Cost")]
  [Min(1)]public float tickBeyond=30;
  [Tooltip("Effects, lights and sounds of the pocket switch off farther than this from its edge.")]
  [Min(10)]public float detailBeyond=75;
  public GameObject detailRoot;
  [Tooltip("Effects that only dress the pocket. Reduced Motion thins these and leaves every hazard's tell alone.")]
  public ParticleSystem[] decorativeFx=new ParticleSystem[0];
  [Header("Air")]
  public ParticleSystem ashField;
  public AudioSource wind;
  [Range(0,1)]public float windVolume=.4f;
  public Volume grade;
  [Range(0,1)]public float gradeWeight=.75f;
  [Tooltip("Metres over which the grade and the wind fade at the edge.")]
  [Min(1)]public float airFade=14;
  [Tooltip("The camera keeps an opaque texture (heat haze) only this close to the edge.")]
  [Min(1)]public float hazeWithin=30;
  public AudioSource interfaceAudio;
  public AudioClip inspectClip,liftClip,burnClip,doseClip;

  public static readonly List<BurnZone> All=new List<BurnZone>();
  /// The pocket round the player, or null.
  public static BurnZone Current {get;private set;}
  public static event Action<BurnZone,BurnSalvage> SalvageInspected;

  public GameSession Session=>session;
  public Expedition Expedition {get;private set;}
  public CraftingSession Crafting {get;private set;}
  public BurnRules Rules=>Expedition?Expedition.rules:fallback??=new BurnRules();
  public GameInput Input=>session?session.input:null;
  public Transform PieceRoot {get;private set;}
  public Collider PlayerCollider {get;private set;}
  public LayerMask WorldMask=>player&&player.motor?player.motor.worldMask:~(1<<8);
  public bool PlayerAlive=>player&&player.Health&&player.Health.Alive;
  public Vector3 PlayerPosition=>player?player.transform.position:transform.position;
  public bool Reduced=>session&&session.reducedMotion;
  public float Noise {get;private set;}
  /// Runs only in play: menus do not burn down a fuse, a cycle or a fall.
  public float Clock {get;private set;}
  public bool Quiet {get;private set;}
  public bool Inside {get;private set;}
  public float Distance {get;private set;}=float.MaxValue;
  public int Responded {get;private set;}
  public IReadOnlyList<FeralDroid> Responders=>responders;

  BurnRules fallback;
  readonly List<FeralDroid> responders=new List<FeralDroid>();
  Transform responderRoot;
  float respondAt=float.MaxValue,lastResponse=-999,scanAt;
  bool started,ticking,cameraOwner;
  ParticleSystem[] soft=new ParticleSystem[0];float[] softRate=new float[0];bool? wasReduced;
  UniversalAdditionalCameraData cameraData;
  static BurnZone hazeOwner;
  bool wasBurning;float doseCueAt;

  void OnEnable(){All.Add(this);}
  void OnDisable(){All.Remove(this);if(Current==this)Current=null;SetHaze(false);}
  void Start()
  {
   if(!session)session=FindAnyObjectByType<GameSession>();
   if(!player&&session&&session.player)player=session.player.GetComponent<PlayerCombat>();
   if(session){Expedition=session.Expedition;Crafting=session.GetComponent<CraftingSession>();}
   if(player)PlayerCollider=player.GetComponent<CharacterController>();
   PieceRoot=new GameObject("Loose pieces").transform;PieceRoot.SetParent(transform,false);
   responderRoot=new GameObject("Responders").transform;responderRoot.SetParent(transform,false);
   if(Expedition){Expedition.Renewed+=Renew;Expedition.Restored+=Reload;}
   if(player){player.ShotLine+=OnShot;player.Hurt+=OnHurt;player.Downed+=OnDowned;}
   if(post)post.Used+=ReadPost;
   BuildKeys();
   foreach(var h in hazards)if(h)h.Begin(this);
   foreach(var s in salvage)if(s)s.Begin(this);
   foreach(var c in claims)if(c)c.Begin(this);
   foreach(var e in encounters)if(e)e.Created+=OnCreated;
   soft=System.Array.FindAll(decorativeFx,p=>p);softRate=new float[soft.Length];
   for(int i=0;i<soft.Length;i++)softRate[i]=soft[i].emission.rateOverTimeMultiplier;
   if(grade)grade.weight=0;
   if(wind)wind.volume=0;
   started=true;
   ApplyQuiet();
  }
  void OnDestroy()
  {
   if(Expedition){Expedition.Renewed-=Renew;Expedition.Restored-=Reload;}
   if(player){player.ShotLine-=OnShot;player.Hurt-=OnHurt;player.Downed-=OnDowned;}
   if(post)post.Used-=ReadPost;
   foreach(var e in encounters)if(e)e.Created-=OnCreated;
  }

  void Renew()
  {
   if(!started)return;
   foreach(var e in encounters)if(e){e.enabled=true;e.Reform();}
   ClearResponders();Noise=0;
   Reload();
  }
  void Reload()
  {
   if(!started)return;
   foreach(var h in hazards)if(h)h.Roll();
   foreach(var s in salvage)if(s)s.ResetState();
   foreach(var c in claims)if(c)c.ResetClaim();
   ApplyQuiet();
  }
  string[][] downKeys;
  void OnCreated(DroidEncounter e)
  {
   int i=System.Array.IndexOf(encounters,e);
   if(i<0||!Expedition)return;
   for(int k=0;k<e.Droids.Count;k++)if(e.Droids[k]&&Expedition.Taken(downKeys[i][k]))e.Droids[k].RetireSilently();
  }
  void BuildKeys()
  {
   downKeys=new string[encounters.Length][];
   for(int i=0;i<encounters.Length;i++)
   {
    downKeys[i]=new string[encounters[i]?encounters[i].Total:0];
    for(int k=0;k<downKeys[i].Length;k++)downKeys[i][k]=$"down:{id}/{i}/{k}";
   }
  }
  void StopWork(){var w=BurnSalvage.Current;if(w&&w.Zone==this)w.Stop();}
  public void CancelDodge(){if(player&&player.motor)player.motor.CancelDodge();}
  void ApplyQuiet()
  {
   Quiet=Expedition&&Expedition.Cleared(id);
   // a pocket quieted this sortie stays quiet through a save: its groups do not stand up again
   foreach(var e in encounters)if(e&&!e.Spawned)e.enabled=!Quiet;
   respondAt=Quiet?Clock+Random.Range(respondEvery.x,respondEvery.y):float.MaxValue;
   foreach(var s in salvage)if(s)s.Refresh();
  }

  void Update()
  {
   if(!started||!session||!player)return;
   var feet=player.transform.position;
   Distance=BurnMath.Flat(feet,transform.position);
   float beyond=Distance-radius;
   Inside=beyond<=2&&player.InBerms;
   if(Inside)Current=this;else if(Current==this)Current=null;
   bool detail=beyond<detailBeyond;
   if(detailRoot&&detailRoot.activeSelf!=detail)
   {
    detailRoot.SetActive(detail);
    if(detail)foreach(var h in hazards)if(h)h.Refresh();
   }
   Air(beyond,feet);
   if(session.State!=CityState.Play)return;
   float dt=Time.deltaTime;Clock+=dt;float now=Clock;
   Noise=Mathf.Max(0,Noise-Rules.noiseDecay*dt);
   bool near=beyond<tickBeyond;
   if(near)
   {
    if(!ticking){ticking=true;wasReduced=null;}
    foreach(var h in hazards)if(h&&h.isActiveAndEnabled)h.Tick(now,dt,feet);
    foreach(var s in salvage)if(s&&s.isActiveAndEnabled)s.Tick(now,dt,feet);
    foreach(var c in claims)if(c)c.Tick(now,dt,feet);
    ApplyReduced();
    Cues(now,feet);
   }
   else if(ticking){ticking=false;StopWork();}
   if(now>=scanAt){scanAt=now+.5f;Scan(now,beyond);}
  }

  void Scan(float now,float beyond)
  {
   if(!Quiet&&encounters.Length>0)
   {
    bool all=true;
    for(int i=0;i<encounters.Length;i++)
    {
     var e=encounters[i];if(!e)continue;
     // a group that could not be created is not a group put down
     if(!e.Spawned||e.Total==0||e.Droids.Count<e.Total){all=false;continue;}
     int down=0;
     for(int k=0;k<e.Droids.Count;k++)
     {
      var d=e.Droids[k];
      if(!d||d.Health.Alive)continue;
      down++;
      if(Expedition){var key=downKeys[i][k];if(!Expedition.Taken(key))Expedition.MarkTaken(key);}
     }
     if(down<e.Droids.Count)all=false;
    }
    if(all)
    {
     Quiet=true;
     if(Expedition)Expedition.MarkCleared(id);
     respondAt=now+Random.Range(respondEvery.x,respondEvery.y);
     session.Notify($"{title}: quiet for now. The hazards have not gone anywhere, and something will come to the noise.","Warden Telemetry");
     foreach(var s in salvage)if(s)s.Refresh();
    }
   }
   for(int i=responders.Count-1;i>=0;i--)if(!responders[i])responders.RemoveAt(i);
   if(beyond>tickBeyond)
   {
    if(beyond>detailBeyond&&responders.Count>0)ClearResponders();
    return;
   }
   bool loud=Noise>=Rules.respondAt,due=Quiet&&now>=respondAt&&beyond<=4;
   if((loud||due)&&now-lastResponse>=Rules.responderSpacing)
   {
    if(Respond())
    {
     lastResponse=now;Noise=0;
     if(Quiet)respondAt=now+Random.Range(respondEvery.x,respondEvery.y);
    }
   }
  }
  /// One responder walks in from the entry farthest out of the player's sight.
  public bool Respond()
  {
   if(responderPrefabs.Length==0||responderPoints.Length==0||!PlayerAlive||!player.hasPistol)return false;
   int alive=0;foreach(var d in responders)if(d&&d.Health&&d.Health.Alive)alive++;
   if(alive>=maxResponders)return false;
   var feet=player.transform.position;var view=player.view?player.view.transform:null;
   Transform best=null;float score=float.MinValue;
   foreach(var p in responderPoints)
   {
    if(!p)continue;
    var to=p.position-feet;to.y=0;float d=to.magnitude;
    if(d<18)continue;
    float s=-Mathf.Abs(d-34)*.4f;
    if(view){var f=view.forward;f.y=0;s-=Vector3.Dot(f.normalized,to/d)*30;}
    if(s>score){score=s;best=p;}
   }
   if(!best)return false;
   var prefab=responderPrefabs[Random.Range(0,responderPrefabs.Length)];
   if(!prefab)return false;
   var from=best.position;
   if(Physics.Raycast(from+Vector3.up*8,Vector3.down,out var hit,25,WorldMask,QueryTriggerInteraction.Ignore))from=hit.point;
   var droid=Instantiate(prefab,from,Quaternion.LookRotation(Vector3.ProjectOnPlane(feet-from,Vector3.up)+Vector3.forward*.001f),responderRoot);
   droid.name=prefab.name+" responder";
   droid.Bind(player,session,from);
   droid.leashRadius=Mathf.Max(droid.leashRadius,radius*2+25);
   var loot=droid.GetComponent<LootSource>();if(loot&&Crafting)loot.Bind(Crafting);
   droid.JoinFight(.6f);
   responders.Add(droid);Responded++;
   if(Expedition)
   {
    // noise is not a farm: after a few, they bring nothing
    int paid=0;while(paid<Rules.paidResponders&&Expedition.Taken($"responder:{id}#{paid}"))paid++;
    if(paid<Rules.paidResponders)Expedition.MarkTaken($"responder:{id}#{paid}");
    else
    {
     if(loot)Destroy(loot);
     var threat=droid.GetComponent<DroidThreat>();if(threat)threat.experience=0;
    }
   }
   session.Notify($"Something heard you. {droid.displayName} coming in from the {DistressSignalMath.CardinalDirection(DistressSignalMath.BearingDegrees(feet,from))}.","Warden Telemetry");
   if(interfaceAudio&&responderClip)interfaceAudio.PlayOneShot(responderClip,.8f);
   return true;
  }
  void ClearResponders()
  {
   foreach(var d in responders)if(d){d.gameObject.SetActive(false);Destroy(d.gameObject);}
   responders.Clear();
  }

  /// Catching fire, and a dry glassy crackle that quickens with the band underfoot: both reads work without the HUD.
  void Cues(float now,Vector3 feet)
  {
   if(!Expedition||!interfaceAudio)return;
   bool burning=Expedition.Burning;
   if(burning&&!wasBurning&&burnClip)interfaceAudio.PlayOneShot(burnClip,.8f);
   wasBurning=burning;
   if(!doseClip||now<doseCueAt)return;
   int band=0;
   foreach(var h in hazards)if(h&&h.kind==BurnHazardKind.Nanite)band=Mathf.Max(band,BurnMath.Band(h.rings,BurnMath.Flat(feet,h.Centre)));
   if(band==0)return;
   doseCueAt=now+(band==1?2.4f:band==2?1.2f:.6f);
   interfaceAudio.PlayOneShot(doseClip,.25f+.15f*band);
  }
  void Air(float beyond,Vector3 feet)
  {
   float t=player.InBerms?1-Mathf.Clamp01((beyond+airFade*.5f)/airFade):0;
   if(grade)grade.weight=gradeWeight*t;
   if(wind)
   {
    wind.volume=windVolume*t;
    if(t>0&&!wind.isPlaying&&wind.isActiveAndEnabled)wind.Play();
    else if(t<=0&&wind.isPlaying)wind.Stop();
   }
   if(ashField)
   {
    if(t>.05f)
    {
     ashField.transform.position=feet;
     if(!ashField.isEmitting)ashField.Play();
    }
    else if(ashField.isEmitting)ashField.Stop(true,ParticleSystemStopBehavior.StopEmitting);
   }
   SetHaze(beyond<hazeWithin&&!Reduced);
  }
  void SetHaze(bool want)
  {
   if(want)
   {
    if(cameraOwner||hazeOwner&&hazeOwner!=this)return;
    if(!cameraData&&player&&player.view)cameraData=player.view.GetUniversalAdditionalCameraData();
    if(!cameraData)return;
    cameraOwner=true;hazeOwner=this;cameraData.requiresColorOption=CameraOverrideOption.On;
   }
   else if(cameraOwner)
   {
    cameraOwner=false;if(hazeOwner==this)hazeOwner=null;
    if(cameraData)cameraData.requiresColorOption=CameraOverrideOption.UsePipelineSettings;
   }
  }
  /// Reduced Motion keeps every tell and thins the rest.
  void ApplyReduced()
  {
   bool reduced=Reduced;
   if(wasReduced==reduced)return;
   wasReduced=reduced;
   for(int i=0;i<soft.Length;i++){if(!soft[i])continue;var emission=soft[i].emission;emission.rateOverTimeMultiplier=softRate[i]*(reduced?.35f:1);}
   foreach(var h in hazards)if(h&&h.haze)h.haze.enabled=!reduced;
  }

  // ---- called by the pocket's parts
  public void AddNoise(float amount){Noise=Mathf.Min(150,Noise+Mathf.Max(0,amount));}
  public void Disturb(Vector3 at){foreach(var c in claims)if(c)c.Disturbed(at,false);}
  public void HitPlayer(float damage,Vector3 from){if(PlayerAlive)player.TakeEnvironmentalHit(damage,from);}
  public void Shake(float degrees){if(!Reduced&&player&&player.follow)player.follow.ApplyShotKick(degrees,degrees*.4f,.3f);}
  public void Lifted(){if(interfaceAudio&&liftClip)interfaceAudio.PlayOneShot(liftClip,.7f);}
  public void Inspect(BurnSalvage node)
  {
   if(interfaceAudio&&inspectClip)interfaceAudio.PlayOneShot(inspectClip,.6f);
   SalvageInspected?.Invoke(this,node);
  }
  readonly List<Health> struck=new List<Health>();
  public void Blast(Vector3 at,float blastRadius,float damage)
  {
   struck.Clear();
   foreach(var h in Health.Targets)if(h&&h.Alive&&(!player||h!=player.Health)&&(h.AimPoint-at).sqrMagnitude<blastRadius*blastRadius*1.4f)struck.Add(h);
   foreach(var h in struck)h.Damage(damage*2.2f,at); // gas is worth luring machines into
   if(PlayerAlive&&BurnMath.Flat(player.transform.position,at)<blastRadius)
   {
    int downs=player.Downs;
    player.TakeEnvironmentalHit(damage*(Expedition?1-Expedition.Resistance("thermalResistance"):1),at);
    if(Expedition&&player.Downs==downs)Expedition.Ignite(); // not the colonist the patrol just set down
   }
   AddNoise(Rules.noiseBlast);Shake(2.6f);
  }
  void OnShot(Vector3 from,Vector3 to)
  {
   if(!ticking)return;
   if(Distance-radius<12)AddNoise(Rules.noiseShot);
   float now=Clock;
   foreach(var h in hazards)if(h)h.Shot(from,to,now);
   foreach(var c in claims)if(c){c.Disturbed(from,true);c.Disturbed(to,true);}
  }
  void OnHurt(float amount){if(amount>=3&&BurnSalvage.Current)BurnSalvage.Current.Interrupted();}
  void OnDowned()
  {
   StopWork();
   ClearResponders();Noise=0;
   foreach(var c in claims)if(c)c.ResetClaim();
  }
  void ReadPost()
  {
   session.Radio($"{warning} Tier {tier}. Hold Z to read a hazard before you commit to it.","Warden post");
  }
 }
}
