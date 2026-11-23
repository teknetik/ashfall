using System;
using UnityEngine;
namespace AthenHill
{
 /// What completes a field order.
 ///  FitMod: the target mod is fitted (and, with Require Test Fire, a shot is fired with it fitted).
 ///  CollectItem: the target item has been collected into the pack at least once.
 ///  CraftFromGroup: any schematic of the target group has been fabricated.
 ///  CraftItem: the target item has been fabricated from its schematic (gather its inputs, optionally report, fabricate).
 ///  ProveItem (22 Nov 2026, armour phase 3): the target item is made (gather, report, build at the bench), then proved on
 ///  the post at the Warden range; a Rough one cracks and waits for its repair job (repairRecipeId) first.
 ///  Deliver (23 Nov 2026, opening pacing): pick up the target item from pickupFrom (or start with it), then hand it to
 ///  reportTo. A short errand between the bench orders (Tamsin's medkit crate for Ossa's post).
 public enum FieldOrderGoal { FitMod, CollectItem, CraftFromGroup, CraftItem, ProveItem, Deliver }
 [Serializable] public class FieldOrder
 {
  public string id,title;
  public FieldOrderGoal goal;
  [Tooltip("FitMod: the mod item. CollectItem: the item to recover. CraftItem: the item to fabricate.")]
  public string targetItemId;
  [Tooltip("CraftFromGroup: any schematic in this group counts.")]
  public RecipeGroup targetGroup;
  [Tooltip("FitMod only: also fire one shot with the mod fitted.")]
  public bool requireTestFire;
  [Tooltip("Key of a FieldOrders encounter binding activated when this order starts (it stays available afterwards).")]
  public string activateEncounter;
  [Tooltip("Guidance key while gathering (fabricator guidance is automatic once the part can be fabricated or fitted).")]
  public string guidance;
  [Header("Identify (optional)")]
  [Tooltip("CraftItem and FitMod: Field Notes text while the player carries salvage the schematic needs but nobody has identified it yet (ItemSpec.identifyBy, e.g. the Damaged Servo shown to Ossa). {item} = target item name.")]
  [TextArea(2,4)]public string identifyBrief;
  [Tooltip("Guidance key for the Identify stage (FieldOrders guidance target). Empty = no marker.")]
  public string identifyGuidance;
  [Header("Report (optional)")]
  [Tooltip("FitMod and CraftItem: NpcDefinition id of the colonist the player takes the parts to before fabricating (Brann at Salvage for the first order). Until the player has spoken to them, a gathered order waits at its Report stage.")]
  public string reportTo;
  [Tooltip("Field Notes text for the Report stage. {item} = target item name.")]
  [TextArea(2,4)]public string reportBrief;
  [Tooltip("Guidance key for the Report stage (FieldOrders guidance target).")]
  public string reportGuidance;
  [Tooltip("The order's instruction, shown in Field Notes. {item} = target item name.")]
  [TextArea(2,4)]public string brief;
  [Header("Test fire after a bench build (Steady Hands bench, 20 Nov 2026; FitMod with Require Test Fire)")]
  [Tooltip("When the part was built by hand at the bench during this order, the test fire is a string of this many shots (1 or less = one shot, as before) and its group is judged.")]
  [Min(0)]public int testFireShots;
  [Tooltip("A string whose widest pair of shots is within this many degrees is tight; a wider one gets the poor line and one more string.")]
  [Min(0)]public float testFireTightDegrees=3.5f;
  [Tooltip("Radio line when a bench-built part reaches its test fire (empty = silent).")]
  [TextArea(1,3)]public string testFireLine;
  [TextArea(1,3)]public string testFireTightLine;
  [TextArea(1,3)]public string testFirePoorLine;
  [Tooltip("Where the judged string is fired from (world position, the Warden range's firing line) and how far from it a shot still counts (metres, on the ground plane). Radius 0 = anywhere.")]
  public Vector3 testFireAt;
  [Min(0)]public float testFireRadius;
  [Tooltip("Field Notes text while a bench-built part waits for its test fire. {item} = target item name. Empty = Test Fire Format.")]
  [TextArea(1,3)]public string testFireBrief;
  [Tooltip("Journal step for that test fire, and the marker's label.")]
  public string testFireStep,testFireLabel;
  [Tooltip("Voiced takes of the three lines above and of the completion line (empty = caption only). Played on the radio voice source as the line is queued.")]
  public AudioClip testFireVoice,testFireTightVoice,testFirePoorVoice,completeVoice;
  [Tooltip("Voiced takes of the start line and of the ProveItem crack line (empty = caption only).")]
  public AudioClip startVoice,proofCrackVoice;
  [Tooltip("Radio line when the order becomes current. Empty = silent (e.g. the primer already briefed it).")]
  [TextArea(2,5)]public string startLine;
  [TextArea(2,5)]public string completeLine;
  [Tooltip("The start line is time-critical (a combat warning): it jumps the radio queue instead of waiting behind other lines.")]
  public bool urgentStart;
  [Tooltip("Urgent radio line spoken once, the first time this order's encounter leader turns on the player. Empty = none.")]
  [TextArea(1,3)]public string engageLine;
  public string speaker="Warden Ossa";
  [Header("Proof (ProveItem, armour phase 3)")]
  [Tooltip("ProveItem: hits on the proof post from the firing line that pass the item.")]
  [Min(1)]public int proofHits=3;
  [Tooltip("ProveItem: a Rough item cracks a plate at this hit; the order then waits for the repair job.")]
  [Min(1)]public int proofCrackAt=2;
  [Tooltip("ProveItem: the bench recipe that repairs a cracked item (a short Service job at the same bench).")]
  public string repairRecipeId;
  [Tooltip("ProveItem: story flag set when the item passes its proof.")]
  public string proofFlag;
  [Tooltip("ProveItem: radio line when the item cracks on the post.")]
  [TextArea(1,3)]public string proofCrackLine;
  [Header("Opening pacing (23 Nov 2026)")]
  [Tooltip("Items put in the pack when the order starts (never again on a save restore): the scavenger's broken pistol from the depot nest.")]
  public ItemStack[] startItems=new ItemStack[0];
  [Tooltip("Notice shown with the start items (empty = a plain list).")]
  [TextArea(1,3)]public string startItemsNotice;
  [Tooltip("FitMod and CraftItem: visit the report-to colonist before gathering (Brann strips the broken pistol, then sends you for the part).")]
  public bool reportFirst;
  [Tooltip("Deliver: NpcDefinition id of the colonist who hands over the target item. Empty = the order starts with it (Start Items).")]
  public string pickupFrom;
  [Tooltip("Deliver: Field Notes text while the item is still to be collected. {item} = target item name.")]
  [TextArea(2,4)]public string pickupBrief;
  [Tooltip("Deliver: guidance key while the item is still to be collected.")]
  public string pickupGuidance;
  [Tooltip("Deliver: how many of the target item are handed over (and taken from the pack at delivery).")]
  [Min(1)]public int deliverQuantity=1;
  [Tooltip("Errands only: the main order that must be complete before this errand opens (empty = once the primer is done).")]
  public string availableAfter;
  [Min(0)]public int rewardCredits;
  public ItemStack[] rewardItems=new ItemStack[0];
  [Tooltip("Schematics granted on completion (in addition to order-start unlocks in the crafting catalog).")]
  public string[] rewardRecipes=new string[0];
 }
 /// Ossa's field orders after the Outer Berms primer. Order text is data: the objective shown in Field Notes is built
 /// from these templates plus live recipe and inventory facts.
 [CreateAssetMenu(menuName="Athen Hill/Field orders")]
 public class FieldOrderSet:ScriptableObject
 {
  public FieldOrder[] orders=new FieldOrder[0];
  [Tooltip("Side errands (23 Nov 2026, opening pacing): Deliver orders that run alongside the main chain, each opening once its Available After order is done. Ids must not repeat an order's.")]
  public FieldOrder[] errands=new FieldOrder[0];
  [Header("Objective templates · {brief} {item} {weapon} {recipe} {inputs} {count}")]
  [TextArea]public string gatherFormat="{brief}\n{recipe}: {inputs}";
  [TextArea]public string fabricateFormat="Fabricate the {item} at the field fabricator by Ossa's post.";
  [Tooltip("Fabricate stage when the part is made by hand at the bench (its schematic has a bench job: fabricate and fit in one visit). {stage} = the bench's current stage. Empty = Fabricate Format.")]
  [TextArea]public string benchFormat="Build and fit the {item} at Brann's bench.\n{stage}";
  [Tooltip("Journal step for the bench route (replaces the Fabricate and Fit steps). {item} = target item name.")]
  public string benchStepFormat="Build and fit the {item} at Brann's bench";
  [TextArea]public string fitFormat="Fit the {item} to your {weapon} at the field fabricator.";
  [TextArea]public string testFireFormat="Fire your upgraded pistol in the Outer Berms.";
  [TextArea]public string collectFormat="{brief}";
  [TextArea]public string craftGroupFormat="{brief}\nKnown schematics: {count}";
  [Tooltip("One ingredient in {inputs}: {name} {have}/{need}.")]
  public string inputFormat="{name} {have}/{need}";
  public string inputSeparator=" · ";
  [Header("After the last order")]
  [TextArea]public string freePlayObjective="Free hunting in the Outer Berms.";
  public string freePlayGuidance;
  /// Guidance key for a station other than Brann's bench while an order's part is made there (armour phase 2). A station
  /// not listed keeps the key "fabricator", as before.
  [System.Serializable] public class StationGuidance
  {
   public string stationId,key;
   [Tooltip("Field Notes while the part is made at this station (as benchFormat). Empty: the shared text.")]
   [TextArea]public string benchFormat;
   [Tooltip("Journal step for that bench (as benchStepFormat). Empty: the shared text.")]
   public string benchStepFormat;
  }
  StationGuidance Station(string stationId){foreach(var g in stationGuidance??new StationGuidance[0])if(g!=null&&g.stationId==stationId)return g;return null;}
  /// The bench text for a part made at this station: its own when it has one, else the shared benchFormat.
  public string BenchFormatFor(string stationId){var g=Station(stationId);return g!=null&&!string.IsNullOrEmpty(g.benchFormat)?g.benchFormat:benchFormat;}
  public string BenchStepFormatFor(string stationId){var g=Station(stationId);return g!=null&&!string.IsNullOrEmpty(g.benchStepFormat)?g.benchStepFormat:benchStepFormat;}
  public StationGuidance[] stationGuidance=new StationGuidance[0];
  public string GuidanceFor(string stationId)
  {
   foreach(var g in stationGuidance??new StationGuidance[0])if(g!=null&&!string.IsNullOrEmpty(g.key)&&g.stationId==stationId)return g.key;
   return "fabricator";
  }
  [Tooltip("Orders added after saves already existed (armour phase 3). A save from before them that is already past their place\nplays them next; one whose item is already owned completes at once, with no reward.")]
  public string[] introduced=new string[0];
  [Tooltip("ProveItem, waiting for its proof. {item} = target item name, {count} = hits needed.")]
  [TextArea]public string proveFormat="Hang your {item} on the proof post at the Warden range and put {count} shots into it from the firing line.";
  [Tooltip("ProveItem, cracked at its proof. {item} = target item name.")]
  [TextArea]public string repairFormat="A plate cracked on the post. Take the {item} back to the bench and replace it: one Refined Alloy Plate.";
  public string proveStepFormat="Prove the {item} at the Warden range";
  [Tooltip("Seconds of radio silence between an order's completion line and the next order's briefing (the radio queue shows each line for its full reading time first).")]
  [Min(0)]public float nextLineDelay=4.5f;
 }
}
