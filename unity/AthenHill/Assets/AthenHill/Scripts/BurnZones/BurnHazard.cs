using UnityEngine;
namespace AthenHill
{
 /// One hazard of a burn zone. It is read by eye (fx and state models) or with Inspect, then it costs what BurnRules say.
 /// The zone ticks it only while the player is near.
 public class BurnHazard:MonoBehaviour
 {
  public string id,title;
  public BurnHazardKind kind;
  [TextArea]public string read;
  [Min(.1f)]public float radius=2,inner=1,height=2;
  [Range(0,1)]public float intensity=1;
  [Tooltip("Heat only: steel or masonry between the player and the source blocks it.")]
  public bool occluded;
  [Tooltip("Footprint on world X and Z (jets and unstable pieces).")]
  public Vector2 size=new Vector2(2,2);
  [Header("Cycle")]
  public float off,warn,on,phase;
  [Header("Nanite")]
  public DoseRing[] rings=new DoseRing[0];
  [Header("Unstable")]
  public float weakKg=22,dwell=2.5f;
  [Tooltip("Height of the ground below an overhead or span (world Y).")]
  public float floorY;
  public GameObject soundModel,weakModel,failingModel,fallenModel;
  public Collider[] standingColliders=new Collider[0],fallenColliders=new Collider[0];
  [Header("Presentation")]
  public ParticleSystem[] tellFx=new ParticleSystem[0],liveFx=new ParticleSystem[0],failingFx=new ParticleSystem[0];
  public ParticleSystem burstFx;
  [Tooltip("Jets: the small pilot that burns between bursts, the read before committing.")]
  public ParticleSystem[] pilotFx=new ParticleSystem[0];
  public Renderer haze;
  public AudioSource loop,oneShot;
  public AudioClip tellClip,burstClip;
  [Range(0,1)]public float loopVolume=.6f;

  public BurnCondition Condition {get;private set;}
  public BurnCycle Phase {get;private set;}
  public bool HasFallen {get;private set;}
  public bool Giving=>fallAt>=0;
  public int Blasts {get;private set;}
  public bool Cycles=>kind==BurnHazardKind.Jet||kind==BurnHazardKind.Gas;
  public bool Unstable=>kind==BurnHazardKind.Span||kind==BurnHazardKind.Overhead;
  BurnZone zone;
  float under,fallAt=-1,igniteAt=-1,rearmAt,lastTick=-99,lastOn=-99;
  bool shown;
  readonly RaycastHit[] hits=new RaycastHit[8];

  public Vector3 Centre=>transform.position;
  /// The point Inspect looks at.
  public Vector3 Focus=>Unstable?Centre:Centre+Vector3.up*(kind==BurnHazardKind.Nanite?.2f:Mathf.Min(1.1f,height*.5f));
  public float FocusRadius=>Unstable?Mathf.Max(size.x,size.y)*.5f:kind==BurnHazardKind.Jet?1.4f:kind==BurnHazardKind.Nanite?Mathf.Min(6,radius):Mathf.Min(radius,3);

  public void Begin(BurnZone owner){zone=owner;shown=false;Roll();}
  /// New sortie or loaded save.
  public void Roll()
  {
   if(!zone)return;
   var e=zone.Expedition;
   if(Unstable)
   {
    Condition=e?BurnMath.Condition(e.Seed,id,zone.Rules):BurnCondition.Weak;
    HasFallen=e&&e.Fallen(id);
   }
   under=0;fallAt=-1;igniteAt=-1;rearmAt=0;shown=false;
   Present();
  }
  /// The pocket's effects were switched back on: put the right ones in again.
  public void Refresh(){shown=false;Present();}
  void Present()
  {
   if(Unstable)
   {
    Show(soundModel,!HasFallen&&Condition==BurnCondition.Sound);
    Show(weakModel,!HasFallen&&Condition==BurnCondition.Weak);
    Show(failingModel,!HasFallen&&Condition==BurnCondition.Failing);
    Show(fallenModel,HasFallen);
    foreach(var c in standingColliders)if(c)c.enabled=!HasFallen;
    foreach(var c in fallenColliders)if(c)c.enabled=HasFallen;
    Set(failingFx,!HasFallen&&Condition==BurnCondition.Failing);
   }
   else if(!Cycles)Set(liveFx,true);
  }
  static void Show(GameObject go,bool show){if(go&&go.activeSelf!=show)go.SetActive(show);}
  static void Set(ParticleSystem[] list,bool play)
  {
   foreach(var p in list)
   {
    if(!p)continue;
    if(play&&!p.isEmitting)p.Play();
    else if(!play&&p.isEmitting)p.Stop(true,ParticleSystemStopBehavior.StopEmitting);
   }
  }

  public void Tick(float now,float dt,Vector3 feet)
  {
   if(!zone)return;
   var r=zone.Rules;var e=zone.Expedition;
   bool playerLive=e&&zone.PlayerAlive;
   float flat=BurnMath.Flat(feet,Centre);
   float rise=feet.y-Centre.y;
   float thermal=e?1-e.Resistance("thermalResistance"):1;
   if(Cycles)
   {
    if(now-lastTick>.5f){Phase=BurnCycle.Off;shown=false;} // coming back into range starts from quiet
    lastTick=now;
    var next=now<rearmAt?BurnCycle.Off:BurnMath.Cycle(now,off,warn,on,phase);
    if(next==BurnCycle.On&&Phase==BurnCycle.Off)next=BurnCycle.Off; // never live without its tell
    if(next!=Phase||!shown)
    {
     shown=true;
     if(next==BurnCycle.Warn&&oneShot&&tellClip)oneShot.PlayOneShot(tellClip);
     Phase=next;Set(tellFx,next==BurnCycle.Warn);Set(liveFx,next==BurnCycle.On);Set(pilotFx,next!=BurnCycle.On);
    }
   }
   if(loop)
   {
    float want=loopVolume*(Cycles?(Phase==BurnCycle.On?1:Phase==BurnCycle.Warn?.45f:.08f):1);
    loop.volume=Mathf.MoveTowards(loop.volume,want,dt*2);
    if(!loop.isPlaying&&loop.isActiveAndEnabled)loop.Play();
   }
   switch(kind)
   {
    case BurnHazardKind.Heat:
    {
     if(!playerLive||Mathf.Abs(rise)>6)break;
     float heat=BurnMath.Falloff(flat,inner,radius)*intensity;
     if(heat>.02f&&(!occluded||flat<=inner||!Shielded(feet)))e.Expose(heat*thermal,0);
     break;
    }
    case BurnHazardKind.Fire:
     if(playerLive&&flat<radius&&rise<1.4f&&rise>-1){e.Hurt(r.fireDamage*thermal*dt,Centre);e.Ignite();e.Expose(thermal,0);}
     break;
    case BurnHazardKind.Jet:
     if(Phase==BurnCycle.On&&playerLive&&rise>-1.5f&&rise<height&&BurnMath.InBox(feet,Centre,size)){e.Hurt(r.jetDamage*thermal*dt,Centre);e.Ignite();}
     break;
    case BurnHazardKind.Gas:
    {
     if(igniteAt>=0){if(now>=igniteAt)Blast(now);break;}
     if(Phase!=BurnCycle.On||!playerLive)break;
     if(flat<radius&&rise<height&&rise>-1.5f)
     {
      e.Choke();
      e.Hurt(r.gasChoke*(1-e.Resistance("toxinResistance"))*dt,Centre);
      if(e.Burning)Light(now);
     }
     break;
    }
    case BurnHazardKind.Nanite:
     if(playerLive&&Mathf.Abs(rise)<5)e.Expose(0,BurnMath.DoseRate(rings,flat));
     break;
    case BurnHazardKind.Span:Span(now,feet,playerLive);break;
    case BurnHazardKind.Overhead:Overhead(now,dt,feet,playerLive);break;
   }
  }

  bool Shielded(Vector3 feet)
  {
   var to=feet+Vector3.up*1.1f;var from=Centre+Vector3.up;var dir=to-from;float length=dir.magnitude;
   if(length<=inner+.1f)return false;
   var unit=dir/length;
   int n=Physics.RaycastNonAlloc(from+unit*inner,unit,hits,length-inner-.4f,zone.WorldMask,QueryTriggerInteraction.Ignore);
   for(int i=0;i<n;i++)
   {
    var c=hits[i].collider;
    if(!c.attachedRigidbody&&!c.GetComponentInParent<FeralDroid>()&&!c.GetComponentInParent<PlayerMotor>())return true;
   }
   return false;
  }

  void Span(float now,Vector3 feet,bool live)
  {
   if(!live)return;
   float above=feet.y-Centre.y;
   bool over=BurnMath.InBox(feet,Centre,size)&&above>-.5f&&above<2;
   var after=BurnMath.SpanFailsIn(Condition,zone.Expedition.PackKg,weakKg,zone.Rules);
   // a dash does not carry anyone across a span that is gone or going
   if(over&&(HasFallen||after.HasValue))zone.CancelDodge();
   if(HasFallen)return;
   bool onIt=over&&above<.7f;
   if(over)lastOn=now;
   if(fallAt<0)
   {
    if(!over)return;
    if(!after.HasValue)return;
    StartGiving(now+after.Value);
   }
   if(now<fallAt)return;
   Fall();
   if(onIt||now-lastOn<.3f)zone.HitPlayer(zone.Rules.spanDamage,Centre);
  }
  void Overhead(float now,float dt,Vector3 feet,bool live)
  {
   if(HasFallen||!live)return;
   bool below=feet.y<Centre.y-1&&feet.y>floorY-2&&BurnMath.InBox(feet,Centre,size);
   if(fallAt<0)
   {
    // working under it shakes it: the dwell runs twice as fast
    under=below?under+dt*(BurnSalvage.Working?2:1):Mathf.Max(0,under-dt);
    if(!below||!BurnMath.OverheadStarts(Condition,under,dwell))return;
    StartGiving(now+zone.Rules.collapseWarn);
   }
   if(now<fallAt)return;
   Fall();
   if(below)zone.HitPlayer(zone.Rules.overheadDamage,Centre);
  }
  void StartGiving(float at)
  {
   fallAt=at;
   if(oneShot&&tellClip)oneShot.PlayOneShot(tellClip);
   Set(failingFx,true);
   zone.Shake(.8f);
  }
  void Fall()
  {
   fallAt=-1;HasFallen=true;
   if(zone.Expedition)zone.Expedition.MarkFallen(id);
   Present();
   if(burstFx)burstFx.Play();
   if(oneShot&&burstClip)oneShot.PlayOneShot(burstClip);
   zone.Shake(2.2f);zone.AddNoise(zone.Rules.noiseBlast*.5f);
  }

  /// A shot's line: it lights venting gas it starts in, passes through or ends in.
  public void Shot(Vector3 from,Vector3 to,float now)
  {
   if(kind!=BurnHazardKind.Gas||Phase!=BurnCycle.On||igniteAt>=0)return;
   if(BurnMath.SegmentDistance(from,to,Centre+Vector3.up*height*.4f)<radius*.9f)Light(now);
  }
  void Light(float now){if(igniteAt<0)igniteAt=now+zone.Rules.gasFuse;}
  void Blast(float now)
  {
   igniteAt=-1;rearmAt=now+zone.Rules.gasRearm;Blasts++;
   Phase=BurnCycle.Off;Set(liveFx,false);Set(tellFx,false);
   foreach(var p in liveFx)if(p)p.Clear(true);
   if(burstFx)burstFx.Play();
   if(oneShot&&burstClip)oneShot.PlayOneShot(burstClip);
   zone.Blast(Centre+Vector3.up*.5f,zone.Rules.gasBlastRadius,zone.Rules.gasBlast);
  }

  /// The line under the read on the inspection card.
  public string State()
  {
   if(Cycles)
   {
    string timing=$"Quiet {off:0.#} s, tell {warn:0.#} s, live {on:0.#} s.";
    return (Phase==BurnCycle.On?"LIVE NOW. ":Phase==BurnCycle.Warn?"ABOUT TO GO. ":"QUIET. ")+timing;
   }
   if(!Unstable)return kind==BurnHazardKind.Heat?"CONSTANT. Break the line of sight to it."
    :kind==BurnHazardKind.Fire?"CONSTANT. Do not step in it."
    :rings.Length>=3?"GLITTER slow, AMBER fast, BLACK GLASS seconds.":"SEEPING. The dark centre doses fastest.";
   if(HasFallen)return "DOWN. Already fallen.";
   if(Condition==BurnCondition.Sound)return "SOUND. Level and tight. It will hold.";
   if(Condition==BurnCondition.Failing)return kind==BurnHazardKind.Span?"FAILING. Hanging on rebar. It will not take you.":"FAILING. It comes down as soon as you are under it.";
   if(kind==BurnHazardKind.Overhead)return $"WEAK. About {dwell:0.#} s under it, half that if you work there.";
   float kg=zone&&zone.Expedition?zone.Expedition.PackKg:0;
   return $"WEAK. Holds {weakKg:0} kg of pack. Yours is {kg:0.#} kg"+(kg>weakKg?": too heavy.":".");
  }
  public string Tag()=>Unstable?(HasFallen?"DOWN":Condition.ToString().ToUpperInvariant()):Cycles?Phase==BurnCycle.On?"LIVE":Phase==BurnCycle.Warn?"TELL":"QUIET":kind==BurnHazardKind.Heat?"HEAT":kind==BurnHazardKind.Fire?"FIRE":"BLOOM";
 }
}
