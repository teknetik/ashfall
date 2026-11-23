using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 public enum BurnHazardKind { Heat,Fire,Jet,Gas,Nanite,Span,Overhead }
 public enum BurnCycle { Off,Warn,On }
 /// An unstable piece's state for this sortie.
 public enum BurnCondition { Sound,Weak,Failing }

 /// Every number of the burn-zone rules (art/burn_zones_20261122/layout.json "rules"; written by BurnZonesPass20261122).
 [Serializable]
 public class BurnRules
 {
  [Header("Heat")]
  public float heatRise=22,heatCool=14,heatHurtAt=70,heatHurt=3,heatMaxHurt=8;
  [Header("Nanite contamination")]
  [Range(0,.25f)]public float healPenaltyPer25=.12f;
  public float doseLethalHurt=4,carriedCrustDose=.08f;
  [Header("Fire, jets and gas")]
  public float fireDamage=14,burnSeconds=3,burnDamage=4,jetDamage=22;
  public float gasChoke=6,gasBlast=34,gasBlastRadius=5,gasRearm=12,gasFuse=.35f;
  [Header("Unstable structures")]
  [Range(0,1)]public float soundChance=.3f,weakChance=.4f;
  public float collapseWarn=1.3f,spanDamage=22,overheadDamage=38;
  [Tooltip("A failing span gives way this long after it is stepped on: long enough to hear, too short to sprint across.")]
  public float failingSpanWarn=.06f;
  [Tooltip("An overloaded weak span gives way this long after it is stepped on.")]
  public float weakSpanWarn=.1f;
  [Header("Expedition")]
  [Min(0)]public int treatments=3;
  [Tooltip("Outside Ward the body recovers by itself only this far. Beyond it takes a treatment. During Ossa's primer it still recovers fully, except inside a pocket.")]
  [Range(0,1)]public float fieldRecovery=.35f;
  [Range(0,1)]public float loadSlowFrom=.7f,loadSlowTo=.78f;
  public float sortieCooldown=180;
  [Header("Noise")]
  public float noiseDecay=2.5f,noiseWork=1.8f,noiseShot=12,noiseBlast=70,respondAt=80,responderSpacing=35;
  [Tooltip("Responders past this many in a pocket and sortie carry no loot and pay no experience.")]
  [Min(0)]public int paidResponders=3;
  [Header("Inspection")]
  public float inspectRange=16,inspectSeconds=.7f;
 }

 [Serializable] public struct DoseRing { public float radius,rate; }

 /// The burn-zone rules as pure functions, so Edit Mode tests cover every threshold without a scene.
 public static class BurnMath
 {
  /// 1 inside the inner radius, falling smoothly to 0 at the edge.
  public static float Falloff(float distance,float inner,float radius)
  {
   if(distance>=radius)return 0;
   if(distance<=inner)return 1;
   float t=1-(distance-inner)/Mathf.Max(.01f,radius-inner);
   return t*t*(3-2*t);
  }
  /// The heat gauge climbs toward 100 in proportion to the exposure and cools outside it.
  public static float StepHeat(float heat,float exposure,float dt,BurnRules r)
   =>Mathf.Clamp(heat+(exposure>.05f?r.heatRise*exposure:-r.heatCool)*dt,0,100);
  public static float HeatDamage(float heat,BurnRules r)
   =>heat<r.heatHurtAt?0:Mathf.Lerp(r.heatHurt,r.heatMaxHurt,(heat-r.heatHurtAt)/Mathf.Max(1,100-r.heatHurtAt));
  /// Dose per second: the innermost ring that contains the point.
  public static float DoseRate(DoseRing[] rings,float distance)
  {
   if(rings==null)return 0;
   float best=0,radius=float.MaxValue;
   foreach(var ring in rings)if(distance<=ring.radius&&ring.radius<radius){radius=ring.radius;best=ring.rate;}
   return best;
  }
  /// 0 clean, 1 glitter, 2 amber, 3 black glass: which ground the player stands on.
  public static int Band(DoseRing[] rings,float distance)
  {
   if(rings==null)return 0;
   int band=0;foreach(var ring in rings)if(distance<=ring.radius)band++;
   return band;
  }
  /// Fraction of maximum vitality that treatment can reach at this dose.
  public static float HealCeiling(float dose,BurnRules r)=>Mathf.Clamp01(1-Mathf.Floor(Mathf.Clamp(dose,0,100)/25)*r.healPenaltyPer25);
  public static BurnCycle Cycle(float time,float off,float warn,float on,float phase)
  {
   float period=off+warn+on;
   if(period<=0)return BurnCycle.On;
   float t=Mathf.Repeat(time+phase,period);
   return t<off?BurnCycle.Off:t<off+warn?BurnCycle.Warn:BurnCycle.On;
  }
  /// Stable on every platform and run (string.GetHashCode is not).
  public static float Roll(int seed,string id)
  {
   unchecked
   {
    ulong h=14695981039346656037UL^(uint)seed;
    if(id!=null)foreach(char c in id){h^=c;h*=1099511628211UL;}
    return (float)new LootRng(h).NextDouble();
   }
  }
  public static BurnCondition Condition(int seed,string id,BurnRules r)
  {
   float roll=Roll(seed,id);
   return roll<r.soundChance?BurnCondition.Sound:roll<r.soundChance+r.weakChance?BurnCondition.Weak:BurnCondition.Failing;
  }
  /// Seconds until a span gives way once stood on; null = it holds.
  public static float? SpanFailsIn(BurnCondition c,float packKg,float weakKg,BurnRules r)
  {
   if(c==BurnCondition.Failing)return r.failingSpanWarn;
   if(c==BurnCondition.Weak&&packKg>weakKg)return r.weakSpanWarn;
   return null;
  }
  /// Whether an overhead starts to come down now, given how long the player has been under it.
  public static bool OverheadStarts(BurnCondition c,float under,float dwell)
   =>c==BurnCondition.Failing?under>0:c==BurnCondition.Weak&&under>=dwell;
  /// How far passive recovery may climb.
  public static float RecoveryCeiling(bool outside,bool primerDone,bool inPrimerArea,float healCeiling,BurnRules r)
   =>!outside?1:!primerDone&&inPrimerArea?healCeiling:Mathf.Min(r.fieldRecovery,healCeiling);
  /// packKg against what the body has left for a pack: worn plate and weapons are not a load by themselves.
  public static float LoadSpeed(float packKg,float packRoomKg,BurnRules r)
  {
   if(packRoomKg<=0)return 1;
   return Mathf.Lerp(1,r.loadSlowTo,Mathf.InverseLerp(r.loadSlowFrom,1,packKg/packRoomKg));
  }
  public static float SegmentDistance(Vector3 a,Vector3 b,Vector3 p)
  {
   var d=b-a;float len=d.sqrMagnitude;
   float t=len<1e-6f?0:Mathf.Clamp01(Vector3.Dot(p-a,d)/len);
   return Vector3.Distance(a+d*t,p);
  }
  public static bool InBox(Vector3 point,Vector3 centre,Vector2 size)
   =>Mathf.Abs(point.x-centre.x)<=size.x*.5f&&Mathf.Abs(point.z-centre.z)<=size.y*.5f;
  public static float Flat(Vector3 a,Vector3 b){float x=a.x-b.x,z=a.z-b.z;return Mathf.Sqrt(x*x+z*z);}
 }

 /// What a death outside Ward takes and what it leaves (DESIGN.md section 7).
 public static class ExpeditionLoss
 {
  public const string IssueSidearm="scrap_pistol",IssuePack="field_backpack",IssueTool="field_toolkit",CityCoil="scrap_coil",IssueImplant="targeting_implant_mk1";
  /// Pack units kept on death: key items and tools of the issue kit, one sidearm, and one starting coil until the sale.
  public static int KeepFromPack(ItemSpec item,int carried,bool soldScrap,bool primerDone=true)
  {
   if(item==null||carried<=0)return 0;
   if(item.HasTag("key"))return carried;
   if(item.id==IssueTool||item.id==IssueSidearm||item.id==IssuePack)return 1;
   if(item.id==CityCoil&&!soldScrap)return 1;
   if(item.id==IssueImplant&&!primerDone)return 1; // a new colonist cannot replace it
   return 0;
  }
  public static bool KeepEquipped(string slot,string itemId,bool onBench)
   =>onBench||slot!=null&&slot.StartsWith("implant",StringComparison.Ordinal)||itemId==IssueSidearm||itemId==IssuePack||itemId==IssueTool||itemId==IssueBelt;
  /// 23 Nov 2026 (back loadout x burn zones): the starter webbing belt is issue kit, and so are the starter holster and
  /// pouches fitted to it, or a colonist knocked down in the primer could not draw the issue pistol again. Any other
  /// component fitted to kept issue kit is still lost.
  public const string IssueBelt="webbing_belt";
  static readonly HashSet<string> issueBeltKit=new HashSet<string>(StringComparer.Ordinal){"belt_holster","belt_med_pouch","belt_cell_pouch"};
  public static bool KeepModule(string slot,string itemId)=>slot=="belt"&&itemId!=null&&issueBeltKit.Contains(itemId);
  /// One-time parts that must drop again once lost: the lost item itself, or a one-time input of the recipe that made it
  /// (a lost rifle needs another receiver).
  public static HashSet<string> Rearm(CraftingCatalog data,IEnumerable<string> lost)
  {
   var result=new HashSet<string>(StringComparer.Ordinal);
   if(!data||lost==null)return result;
   var once=new HashSet<string>((data.lootTables??Array.Empty<LootTable>()).Where(t=>t?.entries!=null).SelectMany(t=>t.entries).Where(e=>e!=null&&e.guaranteeUntilCollected).Select(e=>e.itemId),StringComparer.Ordinal);
   foreach(var id in lost)
   {
    if(once.Contains(id))result.Add(id);
    foreach(var recipe in data.recipes??Array.Empty<CraftRecipe>())
    {
     if(recipe?.inputs==null||recipe.outputItemId!=id)continue;
     foreach(var input in recipe.inputs)if(input!=null&&input.kind=="item"&&once.Contains(input.id))result.Add(input.id);
    }
   }
   return result;
  }
 }
}
