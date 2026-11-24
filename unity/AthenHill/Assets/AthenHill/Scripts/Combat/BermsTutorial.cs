using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 public enum BermsStep { Approach, TakePistol, Draw, Targets, FirstContact, Depot, Complete }
 /// Outer Berms combat primer, run by a Warden at the post beyond the market gate:
 /// take the pistol, draw it, drop three range plates, put down a loose drone, then clear the depot nest.
 /// Radio lines and objective text are serialized so they can be rewritten without code changes.
 public class BermsTutorial:MonoBehaviour
 {
  public GameSession session;
  public PlayerCombat combat;
  public WorldInteractable locker;
  [Tooltip("Warden who gives the checkpoint briefing.")]
  public Transform briefingWarden;
  public RangeTarget[] targets=new RangeTarget[0];
  public DroidEncounter firstContact,depot;
  [Tooltip("The tutorial starts when the player comes this close to the gate marker.")]
  public Transform gateMarker;
  [Min(1)]public float startRadius=12;
  [Tooltip("Field Notes shows Berms objectives while the player is west of this X, or once the tutorial has started.")]
  public float showObjectiveWestOf=-30;
  public string radioSpeaker="Warden Ossa";
  [Min(0)]public int rewardCredits=15,rewardScrap=2;
  [Tooltip("Once the primer is complete the depot nest re-forms this many seconds after each clear, once the player has been at least After Primer Clearance away for After Primer Away Seconds.")]
  [Min(1)]public float depotRespawnSeconds=120;
  [Tooltip("24 Nov 2026 (Carl: clearing the West Gate nests again every time is annoying; after the tutorial they should never respawn): once the primer is complete the first-contact pair and the depot nest are gone for good. Overrides Repeat After Primer and Depot Respawn Seconds. The depot's servo is also sold by Mira and Brann.")]
  public bool retireAfterPrimer=true;
  [Tooltip("After the primer (23 Nov 2026 playtest: the gate nest never came back): the depot nest and the first-contact spot on the service road both re-form on this rule. The first-contact pair (easy drones) is spawned again once the primer is done.")]
  public bool repeatAfterPrimer=true;
  [Tooltip("First-contact spot after the primer: seconds after a clear before it re-forms.")]
  [Min(1)]public float firstContactRespawnSeconds=120;
  [Tooltip("\"Away\" after the primer: farther than this from the encounter (metres)...")]
  [Min(0)]public float afterPrimerClearance=35;
  [Tooltip("...for this many seconds in a row.")]
  [Min(0)]public float afterPrimerAwaySeconds=20;
  public string rewardItem="scrap_coil";
  [Tooltip("Optional item:slot pairs equipped on the colonist when the primer completes (into the pack if that slot is already worn). Empty since 3 Oct 2026: the Field armour pieces are built through Ossa's Warden Kit orders at Brann's bench.")]
  public string[] kitItems=new string[0];
  [TextArea]public string kitNotice="";
  [Header("Radio")]
  [TextArea]public string lineStart="New scavenger? Nobody walks the Berms unarmed. I'm Ossa, on West Gate watch. Take the scrap pistol from the ARMS LOCKER under the canopy at my post; the cyan light marks it. Then use the range across the lane.";
  [TextArea]public string lineDraw="It runs on nano charge, not rounds. Press 2 to draw it.";
  [TextArea]public string lineTargets="Left mouse fires, and so does F; hold right mouse to steady your aim. Knock down those three plates.";
  [TextArea]public string lineFirstContact="Movement on the service road. A scrap drone's slipped its cluster. They back off before they dart in, so shoot on the tell.";
  [TextArea]public string lineDepot="The rest of its cluster is nested at the old machine depot, south along the road. Clear it out. Break contact if you're hurt; vitality comes back, and nano refills when you stop firing.";
  [TextArea]public string lineComplete="Clean work. Bring that salvage back to me at the post and we'll see what it's good for. The depot always fills up again.";
  public BermsStep Step {get;private set;}=BermsStep.Approach;
  public int TargetsDown=>targets.Count(t=>t&&t.Down);
  public bool ShowObjective=>Step!=BermsStep.Approach||(combat&&combat.transform.position.x<showObjectiveWestOf);
  public string Objective=>Step switch
  {
   BermsStep.Approach=>"Go through the market gate to the Warden post.",
   BermsStep.TakePistol=>"Take the pistol · cyan-lit ARMS LOCKER under the canopy at Ossa’s post.",
   BermsStep.Draw=>"Press 2 to draw the scrap pistol.",
   BermsStep.Targets=>$"Fire with left mouse (hold right mouse to aim) · plates {TargetsDown}/{targets.Length}",
   BermsStep.FirstContact=>"Put down the scrap drone on the service road.",
   BermsStep.Depot=>$"Clear the machine depot · {(depot?depot.Remaining:0)} droids left",
   _=>"Outer Berms primer complete. Take the salvage back to Warden Ossa at the West Gate post."
  };
  public Transform GuidanceTarget=>Step switch
  {
   BermsStep.Approach=>briefingWarden,
   BermsStep.TakePistol=>locker?locker.transform:null,
   BermsStep.FirstContact=>NearestLive(firstContact),
   BermsStep.Depot=>NearestLive(depot),
   _=>null
  };
  /// HUD marker text for the current step's guidance target.
  public string GuidanceLabel=>Step switch{BermsStep.TakePistol=>"ARMS LOCKER",BermsStep.FirstContact=>"SCRAP DRONE",BermsStep.Depot=>"MACHINE DEPOT",_=>"WARDEN OSSA"};
  /// The closest living droid of an encounter (the marker leads the player to the fight), or the encounter itself before it spawns.
  Transform NearestLive(DroidEncounter enc)
  {
   if(!enc)return null;
   Transform best=null;float bestD=float.MaxValue;var from=combat?combat.transform.position:Vector3.zero;
   foreach(var d in enc.Droids)
   {
    if(!d||!d.Health.Alive||!d.gameObject.activeInHierarchy)continue;
    float dist=(d.transform.position-from).sqrMagnitude;if(dist<bestD){bestD=dist;best=d.transform;}
   }
   return best?best:enc.Spawned?null:enc.transform;
  }
  public event Action Changed;
  void Start()
  {
   if(locker){locker.Used+=TakePistol;locker.enabled=false;}
   foreach(var t in targets)if(t)t.KnockedDown+=_=>OnTargetDown();
   if(firstContact)firstContact.WasCleared+=_=>{if(Step==BermsStep.FirstContact)Advance(BermsStep.Depot,lineDepot);};
   if(depot){depot.WasCleared+=_=>{if(Step==BermsStep.Depot)Finish();};}
  }
  void Update()
  {
   if(!session||session.State!=CityState.Play)return;
   if(Step==BermsStep.Approach&&gateMarker&&Vector3.Distance(combat.transform.position,gateMarker.position)<startRadius)
   {Advance(BermsStep.TakePistol,lineStart);if(locker)locker.enabled=true;}
   if(Step==BermsStep.Draw&&combat.Armed)Advance(BermsStep.Targets,lineTargets);
   if(Step==BermsStep.Depot&&depot&&depot.Remaining!=lastRemaining){lastRemaining=depot.Remaining;Changed?.Invoke();}
  }
  int lastRemaining=-1;
  void TakePistol()
  {
   if(Step!=BermsStep.TakePistol)return;
   combat.GivePistol();locker.enabled=false;
   Advance(BermsStep.Draw,lineDraw);
  }
  void OnTargetDown()
  {
   Changed?.Invoke();
   if(Step==BermsStep.Targets&&TargetsDown==targets.Length)
   {
    Advance(BermsStep.FirstContact,lineFirstContact);
    if(firstContact)firstContact.Activate();
   }
  }
  void Advance(BermsStep step,string line)
  {
   Step=step;
   if(step==BermsStep.Depot&&depot)depot.Activate();
   if(!string.IsNullOrEmpty(line))session.Radio(line,radioSpeaker);
   Changed?.Invoke();
  }
  /// Save restore: puts the primer at a saved step with that step's world state (locker, active encounters,
  /// raised plates) but without replaying lines or rewards. A completed primer re-forms the depot nest.
  public void Restore(BermsStep step)
  {
   Step=step;lastRemaining=-1;
   if(locker)locker.enabled=step==BermsStep.TakePistol;
   foreach(var t in targets)if(t)t.Raise();
   if(step==BermsStep.FirstContact&&firstContact)firstContact.Activate();
   if(step==BermsStep.Depot&&depot)depot.Activate();
   if(step==BermsStep.Complete){ApplyRepeatRule();if(!retireAfterPrimer){if(depot)depot.Activate();if(repeatAfterPrimer&&firstContact)firstContact.Activate();}}
   Changed?.Invoke();
  }
  /// Equips the tutorial kit on the colonist (TryGrantEquipped never replaces worn gear); a piece whose slot is taken
  /// goes into the pack instead. Returns how many pieces were issued.
  public int GrantKit()
  {
   var character=combat?combat.Character:null;if(character==null||kitItems==null)return 0;
   int issued=0;
   foreach(var pair in kitItems)
   {
    var parts=(pair??"").Split(':');if(parts.Length!=2)continue;
    if(character.Equipped(parts[1])==parts[0])continue;
    if(character.TryGrantEquipped(parts[0],parts[1],out _)||(session&&session.Shop!=null&&session.Shop.Grant(parts[0],1,0,out _)))issued++;
   }
   if(issued>0&&session&&!string.IsNullOrEmpty(kitNotice))session.Notify(kitNotice);
   return issued;
  }
  void Finish()
  {
   Step=BermsStep.Complete;
   session.Reward(rewardCredits,rewardItem,rewardScrap,radioSpeaker,lineComplete);
   GrantKit();
   // Plates go back up for practice. The primer's nests stay cleared (retireAfterPrimer).
   foreach(var t in targets)if(t)t.Raise();
   ApplyRepeatRule();
   Changed?.Invoke();
  }
  /// The after-primer re-form rule (also applied when a save with a finished primer loads, so older saves get it).
  public void ApplyRepeatRule()
  {
   if(retireAfterPrimer)
   {
    foreach(var e in new[]{depot,firstContact})if(e)e.respawnSeconds=0;
    return;
   }
   if(depot)
   {
    if(repeatAfterPrimer||depot.respawnSeconds<=0)depot.respawnSeconds=depotRespawnSeconds;
    if(repeatAfterPrimer){depot.respawnClearance=afterPrimerClearance;depot.awaySeconds=afterPrimerAwaySeconds;}
   }
   if(repeatAfterPrimer&&firstContact)
   {
    firstContact.respawnSeconds=firstContactRespawnSeconds;firstContact.respawnClearance=afterPrimerClearance;firstContact.awaySeconds=afterPrimerAwaySeconds;
   }
  }
 }
}
