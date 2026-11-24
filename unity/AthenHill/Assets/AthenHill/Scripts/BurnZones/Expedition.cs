using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Additive save field (still version 4). Null in older saves: the player loads safe in Ward.
 /// Plain fields only, for JsonUtility, which writes an empty object rather than null: `sortie` 0 means "none saved".
 [Serializable]
 public class ExpeditionState
 {
  public int sortie,seed;
  public bool outside;
  public Vector3 position;
  public float yaw,health,heat,dose,sinceSortie,burning;
  public int treatments;
  public string[] taken,fallen,cleared;
  public Vector3[] footing;
 }

 public sealed class ExpeditionDeath
 {
  public readonly List<ItemStack> lost=new List<ItemStack>();
  public readonly List<string> returning=new List<string>();
 }

 /// A trip outside Ward (burn zones, 22 Nov 2026): load, treatments, heat and contamination, the sortie seed, and what
 /// a death outside the walls costs. Lives on the GameSession object. Without it the game plays as before.
 [RequireComponent(typeof(GameSession))]
 public class Expedition:MonoBehaviour
 {
  public BurnRules rules=new BurnRules();
  public PlayerCombat combat;
  [Tooltip("One recent safe footing is kept every this many metres; R outside Ward steps back along them.")]
  [Min(1)]public float breadcrumbSpacing=4;
  [Min(2)]public float saveEverySeconds=8;
  [Tooltip("Within this many metres of the wall a crossing is on foot, and refills treatments. A Lattice jump does not.")]
  [Min(1)]public float gateBand=14;
  [Tooltip("East of this X is the primer's own ground, where a colonist without medkits still recovers fully.")]
  public float primerGroundX=-104;
  [Tooltip("Seconds between two steps back, so R cannot be used to leap out of a fight.")]
  [Min(0)]public float stepBackCooldown=8;
  public const string RiskFlag="berms_risk_explained";

  public GameSession Session {get;private set;}
  public bool Outside {get;private set;}
  public int Sortie {get;private set;}=1;
  public int Seed {get;private set;}
  public float Heat {get;private set;}
  public float Dose {get;private set;}
  public int TreatmentsUsed {get;private set;}
  public bool WillRenewOnDeparture=>sinceSortie>=rules.sortieCooldown;
  public int TreatmentsLeft=>Mathf.Max(0,rules.treatments-TreatmentsUsed);
  public float HealCeiling=>Outside?BurnMath.HealCeiling(Dose,rules):1;
  public float CarriedKg {get;private set;}
  public float PackKg {get;private set;}
  public float CapacityKg {get;private set;}
  public float LoadScale {get;private set;}=1;
  public ExpeditionDeath LastDeath {get;private set;}
  public float LastDeathAt {get;private set;}=-999;
  public bool Burning=>burnLeft>0;
  /// A new sortie: pockets restock, unstable pieces re-roll, cleared pockets refill.
  public event Action Renewed;
  /// A save was loaded: pockets apply their taken, fallen and cleared state.
  public event Action Restored;
  public event Action Died;
  /// Something the save must keep.
  public event Action Changed;

  readonly HashSet<string> taken=new HashSet<string>(),fallen=new HashSet<string>(),cleared=new HashSet<string>();
  readonly List<Vector3> crumbs=new List<Vector3>();
  float sinceSortie=float.MaxValue,saveClock,hurtClock,hurtPending,heatExposure,doseRate,burnLeft,weighClock,crustRate,rescueUntil;
  Vector3 savedAt;float savedDose;bool unfinishedPrimer;
  Vector3 hurtFrom;
  float stepBackAt;
  PackDrop drop;

  public void Bind()
  {
   if(!Session)Session=GetComponent<GameSession>();
   if(!combat&&Session&&Session.player)combat=Session.player.GetComponent<PlayerCombat>();
  }
  void Awake(){Bind();Seed=unchecked((int)DateTime.UtcNow.Ticks);}

  public bool Taken(string id)=>taken.Contains(id);
  public bool Fallen(string id)=>fallen.Contains(id);
  public bool Cleared(string id)=>cleared.Contains(id);
  public void MarkTaken(string id){if(taken.Add(id))Changed?.Invoke();}
  public void MarkFallen(string id){if(fallen.Add(id))Changed?.Invoke();}
  public void MarkCleared(string id){if(cleared.Add(id))Changed?.Invoke();}

  /// This frame's strongest heat exposure (0..1) and the summed dose rate; hazards report them from their zone.
  public void Expose(float heat01,float dosePerSecond){heatExposure=Mathf.Max(heatExposure,heat01);doseRate+=dosePerSecond;}
  public void Ignite(){burnLeft=rules.burnSeconds;}
  float chokedAt=float.NegativeInfinity;
  /// Breathing vent gas now (or within the last half second, so the warning does not flicker).
  public bool Choking=>Time.time-chokedAt<.5f;
  public void Choke(){chokedAt=Time.time;}
  /// Continuous hazard damage, delivered twice a second so each tick reads as a hit.
  public void Hurt(float amount,Vector3 from){if(amount<=0)return;hurtPending+=amount;hurtFrom=from;}
  public float Resistance(string stat)
  {
   var c=Session?Session.Character:null;
   if(c==null||c.Data.derivedStats==null)return 0;
   foreach(var d in c.Data.derivedStats)if(d!=null&&d.id==stat)return Mathf.Clamp(c.Stat(stat),0,.75f);
   return 0;
  }

  void Update()
  {
   Bind();
   if(!Session||!combat)return;
   bool play=Session.State==CityState.Play;
   combat.Health.RegenPaused=Outside&&!play;
   if(!play)return;
   float dt=Time.deltaTime;
   weighClock-=dt;
   if(weighClock<=0){weighClock=.25f;Weigh();}
   if(burnLeft>0)burnLeft-=dt;
   if(sinceSortie<float.MaxValue)sinceSortie+=dt;
   bool outside=combat.InBerms;
   if(outside!=Outside){if(outside)Depart();else Arrive();}
   LoadScale=outside?BurnMath.LoadSpeed(PackKg,CapacityKg-(CarriedKg-PackKg),rules):1;
   if(combat.motor)combat.motor.LoadScale=LoadScale*(outside&&drop&&drop.Down?drop.speedBonus:1);
   combat.Health.RegenCeiling=BurnMath.RecoveryCeiling(outside,!unfinishedPrimer,combat.transform.position.x>primerGroundX,HealCeiling,rules);
   if(!outside||!combat.Health.Alive)return;
   Crumb();
   saveClock+=dt;
   if(saveClock>=saveEverySeconds)
   {
    saveClock=0;var here=combat.transform.position;
    // an idle player does not rewrite the save every few seconds
    if((here-savedAt).sqrMagnitude>4||Mathf.Abs(Dose-savedDose)>2||Burning){savedAt=here;savedDose=Dose;Changed?.Invoke();}
   }
  }
  void Weigh()
  {
   var c=Session.Character;
   CarriedKg=c!=null?c.CarryWeight:0;PackKg=c!=null?c.PackWeight:0;CapacityKg=c!=null?c.CarryCapacity:0;
   // 23 Nov 2026 (opening pacing): a pack set down on the ground is not carried
   if(!drop)drop=GetComponent<PackDrop>();
   if(drop&&drop.Down){CarriedKg=Mathf.Max(0,CarriedKg-PackKg);PackKg=0;}
   crustRate=ContaminatedCarried()*rules.carriedCrustDose;
   unfinishedPrimer=!((IQuestState)Session).PrimerComplete;
  }
  bool AtGate=>combat&&Mathf.Abs(combat.transform.position.x-combat.cityEdgeX)<=gateBand;
  /// Null when the Lattice will carry the player home; otherwise why not. It is an exit for a clean, light run.
  public string LatticeRefusal()
  {
   if(!Outside||!Session||Session.Shop==null)return null;
   if(Dose>=1||Burning)return "The Lattice will not disassemble contamination. Walk it to the West Gate.";
   foreach(var pair in Session.Shop.Carried){var spec=Session.Shop.Spec(pair.Key);if(spec!=null&&spec.HasTag("burn_zone"))return "The Lattice will not take raw burn-zone salvage. Carry it in through the West Gate.";}
   return null;
  }

  // Hazards report in Update; the gauges move and the damage lands after all of them have.
  void LateUpdate()
  {
   if(!Session||!combat||Session.State!=CityState.Play){heatExposure=doseRate=0;return;}
   if(Outside&&combat.Health.Alive)
   {
    float dt=Time.deltaTime;
    float thermal=1-Resistance("thermalResistance"),nano=1-Resistance("nanoResistance");
    Heat=BurnMath.StepHeat(Heat,heatExposure,dt,rules);
    Dose=Mathf.Clamp(Dose+(doseRate+crustRate)*nano*dt,0,100);
    var here=combat.transform.position+Vector3.up;
    Hurt(BurnMath.HeatDamage(Heat,rules)*thermal*dt,here);
    if(Burning)Hurt(rules.burnDamage*thermal*dt,here);
    if(Dose>=100)Hurt(rules.doseLethalHurt*dt,here);
    hurtClock+=dt;
    if(hurtClock>=.5f&&hurtPending>.01f){float amount=hurtPending;hurtPending=hurtClock=0;combat.TakeEnvironmentalHit(amount,hurtFrom);}
   }
   heatExposure=doseRate=0;
  }

  int ContaminatedCarried()
  {
   if(Session.Shop==null)return 0;
   int n=0;
   foreach(var pair in Session.Shop.Carried){var spec=Session.Shop.Spec(pair.Key);if(spec!=null&&spec.HasTag("contaminated"))n+=pair.Value;}
   return n;
  }

  void Depart()
  {
   Outside=true;crumbs.Clear();rescueUntil=0;
   if(AtGate)TreatmentsUsed=0;
   if(WillRenewOnDeparture)
   {
    sinceSortie=0;Sortie++;Seed=unchecked(Seed*31+Sortie*7919);
    taken.Clear();fallen.Clear();cleared.Clear();
    Renewed?.Invoke();
   }
   if(!Session.HasFlag(RiskFlag))
   {
    Session.SetFlag(RiskFlag);
    Session.Radio($"Past this wall, what you carry is what you can lose. Go down out there and the pack, the plate and the rifle stay out there. {rules.treatments} treatments a trip. Bank your salvage at home.","Warden Ossa");
   }
   Changed?.Invoke();
  }
  void Arrive()
  {
   Outside=false;
   // the restock clock runs from coming home, so stepping through the gate and out is not a new sortie
   sinceSortie=0;
   int used=TreatmentsUsed;bool walked=AtGate,dirty=Dose>=1||walked&&used>0;
   ClearBody();crumbs.Clear();
   if(!walked)TreatmentsUsed=used;
   if(dirty)Session.Notify("Back inside the walls. Contamination purged"+(walked?" and field treatments restocked.":"."),"Ward");
   Changed?.Invoke();
  }
  void ClearBody(){Heat=Dose=0;TreatmentsUsed=0;burnLeft=0;hurtPending=0;crustRate=0;}

  // ---- treatment
  /// Null when a treatment may be used now; otherwise why not.
  public string TreatmentRefusal(float health,float max)
  {
   if(!Outside)return null;
   if(TreatmentsLeft<=0)return $"All {rules.treatments} field treatments are used. Ward restocks you at the gate.";
   if(health>=max*HealCeiling-.5f&&HealCeiling<1)return $"Contamination holds you at {Mathf.RoundToInt(HealCeiling*100)} % vitality. Only Ward can purge it.";
   return null;
  }
  public void CountTreatment(){if(!Outside)return;TreatmentsUsed++;Changed?.Invoke();}

  // ---- R outside Ward
  void Crumb()
  {
   var motor=combat.motor;
   if(!motor||!motor.Grounded)return;
   var p=motor.transform.position;
   if(crumbs.Count>0&&BurnMath.Flat(crumbs[crumbs.Count-1],p)<breadcrumbSpacing)return;
   crumbs.Add(p);if(crumbs.Count>12)crumbs.RemoveAt(0);
  }
  /// R outside Ward: back to a recent footing, never to the gate. False inside the walls.
  public bool StepBack()
  {
   Bind();
   if(!combat||!combat.InBerms)return false;
   if(Time.time<stepBackAt){Session.Notify($"Find your feet first ({Mathf.CeilToInt(stepBackAt-Time.time)} s). Outside Ward the only way home is on foot.","Outer Berms");return true;}
   var here=combat.transform.position;
   for(int i=crumbs.Count-1;i>=0;i--)
   {
    if(BurnMath.Flat(crumbs[i],here)<1.5f&&Mathf.Abs(crumbs[i].y-here.y)<1)continue;
    var to=crumbs[i];crumbs.RemoveRange(i,crumbs.Count-i);
    combat.motor.Teleport(to);stepBackAt=Time.time+stepBackCooldown;
    Session.Notify("You work your way back to your last footing. Outside Ward the only way home is on foot.","Outer Berms");
    return true;
   }
   // nothing to step back to: the Wardens can come, at the price of going down. It takes a second press.
   if(Time.time<rescueUntil)
   {
    rescueUntil=0;
    combat.TakeEnvironmentalHit(combat.Health.max*100,here+Vector3.up);
    return true;
   }
   rescueUntil=Time.time+6;
   Session.Notify("No footing to step back to. Press R again to call a Warden patrol. They bring you in, and what you carry stays out here.","Outer Berms");
   return true;
  }

  // ---- death
  /// PlayerCombat calls this before it moves the player to the Wardens. Null inside the walls.
  public ExpeditionDeath OnDowned(Vector3 where)
  {
   Bind();
   if(!Session||Session.Shop==null||!combat||where.x>=combat.cityEdgeX)return null;
   var death=new ExpeditionDeath();var shop=Session.Shop;var character=Session.Character;
   var crafting=Session.GetComponent<CraftingSession>();var model=crafting?crafting.Model:null;
   var keep=new Dictionary<string,int>();
   foreach(var pair in shop.Carried.ToList())
   {
    int kept=Mathf.Min(pair.Value,ExpeditionLoss.KeepFromPack(shop.Spec(pair.Key),pair.Value,Session.soldScrap,((IQuestState)Session).PrimerComplete));
    if(kept>0)keep[pair.Key]=kept;
    if(pair.Value>kept)death.lost.Add(new ItemStack(pair.Key,pair.Value-kept));
   }
   bool OnBench(string itemId){var w=model?.FindWeapon(itemId);return w!=null&&model.OnBench(w.id);}
   if(character!=null)
   {
    // a weapon's fitted mods go with it, whether it was worn or packed
    var gone=death.lost.Select(x=>x.itemId).ToList();
    var worn=character.LoseEquipment((slot,id)=>ExpeditionLoss.KeepEquipped(slot,id,OnBench(id)),ExpeditionLoss.KeepModule);
    death.lost.AddRange(worn);gone.AddRange(worn.Select(x=>x.itemId));
    if(model!=null)foreach(var id in gone.Distinct().ToList())
    {
     var weapon=model.FindWeapon(id);
     if(weapon==null||keep.ContainsKey(id)||character.IsEquipped(id)||model.OnBench(weapon.id))continue;
     death.lost.AddRange(model.LoseWeapon(weapon.id));
    }
   }
   shop.Restore(shop.Credits,shop.Purchases,shop.Sales,keep);
   if(character!=null)
   {
    if(character.Equipped("storage")==null&&shop.Spec(ExpeditionLoss.IssuePack)!=null)
    {
     if(shop.Quantity(ExpeditionLoss.IssuePack)>0)shop.TryApply(new[]{new KeyValuePair<string,int>(ExpeditionLoss.IssuePack,-1)},0,out _);
     if(!character.TryGrantEquipped(ExpeditionLoss.IssuePack,"storage",out var reason))Debug.LogWarning("Issue pack not restored: "+reason);
    }
    character.NotifyInventoryReplaced();
   }
   if(crafting&&crafting.Loot!=null)
    foreach(var id in ExpeditionLoss.Rearm(crafting.data,death.lost.Select(x=>x.itemId))){crafting.Loot.Forget(id);death.returning.Add(id);}
   ClearBody();crumbs.Clear();
   LastDeath=death;LastDeathAt=Time.unscaledTime;
   Session.Record(death.lost.Count==0?"Lost in the Berms: nothing at risk.":"Lost in the Berms: "+string.Join(", ",death.lost.Select(x=>$"{shop.Spec(x.itemId)?.name??x.itemId} x{x.quantity}"))+".","Outer Berms");
   Died?.Invoke();Changed?.Invoke();
   return death;
  }

  // ---- save
  public ExpeditionState Capture()
  {
   Bind();
   var t=combat?combat.transform:null;
   var visual=combat&&combat.motor?combat.motor.visual:null;
   return new ExpeditionState
   {
    sortie=Sortie,seed=Seed,outside=t&&combat.InBerms,
    position=t?t.position:Vector3.zero,yaw=visual?visual.eulerAngles.y:0,
    health=combat&&combat.Health?combat.Health.Current:0,
    heat=Heat,dose=Dose,treatments=TreatmentsUsed,burning=Mathf.Max(0,burnLeft),footing=crumbs.Skip(Mathf.Max(0,crumbs.Count-6)).ToArray(),
    sinceSortie=sinceSortie<float.MaxValue?sinceSortie:rules.sortieCooldown,
    taken=taken.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),
    fallen=fallen.OrderBy(x=>x,StringComparer.Ordinal).ToArray(),
    cleared=cleared.OrderBy(x=>x,StringComparer.Ordinal).ToArray()
   };
  }
  ExpeditionState resume;
  public void Restore(ExpeditionState s)
  {
   Bind();ClearBody();taken.Clear();fallen.Clear();cleared.Clear();crumbs.Clear();
   resume=null;Outside=false;sinceSortie=float.MaxValue;LoadScale=1;
   if(s!=null&&s.sortie>0)
   {
    Sortie=s.sortie;Seed=s.seed;sinceSortie=Finite(s.sinceSortie)?Mathf.Max(0,s.sinceSortie):float.MaxValue;
    if(s.taken!=null)taken.UnionWith(s.taken);
    if(s.fallen!=null)fallen.UnionWith(s.fallen);
    if(s.cleared!=null)cleared.UnionWith(s.cleared);
    if(s.outside&&combat&&Finite(s.position.x)&&Finite(s.position.y)&&Finite(s.position.z)&&s.position.x<combat.cityEdgeX&&s.position.x>-700&&Mathf.Abs(s.position.z)<400&&Mathf.Abs(s.position.y)<80)
    {
     resume=s;Outside=true;
     Heat=Finite(s.heat)?Mathf.Clamp(s.heat,0,100):0;Dose=Finite(s.dose)?Mathf.Clamp(s.dose,0,100):0;
     TreatmentsUsed=Mathf.Clamp(s.treatments,0,rules.treatments);
     burnLeft=Finite(s.burning)?Mathf.Clamp(s.burning,0,rules.burnSeconds):0;
     if(s.footing!=null)foreach(var f in s.footing)if(Finite(f.x)&&Finite(f.y)&&Finite(f.z)&&f.x<combat.cityEdgeX&&BurnMath.Flat(f,s.position)<80)crumbs.Add(f);
    }
   }
   weighClock=0;
   Restored?.Invoke();
  }
  static bool Finite(float v)=>!float.IsNaN(v)&&!float.IsInfinity(v);
  /// Continue: a run that was quit outside Ward carries on where it stood. False = wake as usual.
  public bool Resume()
  {
   if(resume==null||!combat||!combat.motor)return false;
   var s=resume;resume=null;
   var at=s.position;
   // ground first (a saved jump), then the saved point
   if(Physics.Raycast(at+Vector3.up*.6f,Vector3.down,out var hit,30,combat.motor.worldMask,QueryTriggerInteraction.Ignore))at.y=hit.point.y;
   else
   {
    // nothing below: the ground has risen over the saved point since, so stand on the lowest surface above it
    float lowest=float.MaxValue;
    foreach(var above in Physics.RaycastAll(at+Vector3.up*80,Vector3.down,80,combat.motor.worldMask,QueryTriggerInteraction.Ignore))lowest=Mathf.Min(lowest,above.point.y);
    if(lowest<float.MaxValue)at.y=lowest;
   }
   combat.motor.Teleport(at);
   if(combat.motor.visual)combat.motor.visual.rotation=Quaternion.Euler(0,s.yaw,0);
   if(Session.follow){Session.follow.yaw=s.yaw;Session.follow.pitch=12;}
   if(s.health>0)combat.Health.SetCurrent(s.health);
   return true;
  }
 }
}
