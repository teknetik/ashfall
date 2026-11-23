using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Pure rules of the set-down pack, so they can be tested without a scene.
 public static class PackDropRules
 {
  /// Whether a projected pack is heavier or fuller than the current one (a pickup or a purchase; a sale or a use is not).
  public static bool Adds(IReadOnlyDictionary<string,int> now,IReadOnlyDictionary<string,int> projected)
  {
   if(projected==null)return false;
   foreach(var p in projected){int had=now!=null&&now.TryGetValue(p.Key,out var q)?q:0;if(p.Value>had)return true;}
   return false;
  }
  /// The pack can be set down here: a pack is worn, the player is outside the walls and on foot in play.
  public static string Refusal(bool play,bool packWorn,bool outside,bool alive)
  {
   if(!play||!alive)return "busy";
   if(!packWorn)return "You have no pack on.";
   if(!outside)return "Inside the walls, keep your pack on.";
   return null;
  }
 }

 /// Pack set-down forward base (opening pacing, 23 Nov 2026; Carl: the new packs feel bulky, which is fine; set one down
 /// and it acts as a kind of FOB and makes the character faster and steadier; dropping it is optional).
 /// G sets the worn pack down outside the walls and picks it up again within reach. While it is down:
 ///  - the pack's load no longer slows the colonist (Expedition reads Down), plus a small speed bonus;
 ///  - shots are steadier (PlayerCombat.SteadyScale narrows the cone);
 ///  - nothing more can go into the pack until the player is back beside it (pickups and purchases are refused with
 ///    the distance); what is in it stays listed, and belt kit on the hotbar still works;
 ///  - the pack sits on the ground as a marked site (compass and map) with an E prompt to pick it up.
 /// Going back inside the walls without it: the Wardens bring it in (it is put back on, with a notice). A save or reload
 /// also puts it back on (its place on the ground is not saved).
 [RequireComponent(typeof(GameSession))]
 public class PackDrop:MonoBehaviour
 {
  [Tooltip("Model left on the ground (a static prop; Field Supply's rucksack by default).")]
  public GameObject groundPrefab;
  [Tooltip("Within this many metres the pack is in reach: E or G picks it up, and loot can go into it.")]
  [Min(1)]public float reach=3.5f;
  [Tooltip("Movement multiplier while the pack is down (on top of losing its load).")]
  [Range(1,1.5f)]public float speedBonus=1.08f;
  [Tooltip("Shot cone multiplier while the pack is down (lower is steadier).")]
  [Range(.4f,1)]public float steadyScale=.75f;
  public const string HelpFlag="pack_drop_explained";
  public bool Down {get;private set;}
  public Vector3 GroundPosition=>dropped?dropped.transform.position:transform.position;
  public float Distance=>Down&&combat?Vector3.Distance(Flat(combat.transform.position),Flat(GroundPosition)):0;
  public bool InReach=>!Down||Distance<=reach;
  public event Action Changed;
  GameSession session;PlayerCombat combat;PlayerGearVisuals gear;GameObject dropped;WorldInteractable use;
  Func<IReadOnlyDictionary<string,int>,string> innerCapacity;bool wrapped;
  static Vector3 Flat(Vector3 v)=>new Vector3(v.x,0,v.z);
  IEnumerator Start()
  {
   session=GetComponent<GameSession>();
   while(!session||session.Shop==null||session.Character==null||!session.player)yield return null;
   combat=session.player.GetComponent<PlayerCombat>();
   gear=session.player.GetComponent<PlayerGearVisuals>();
   if(gear)gear.SlotHidden=s=>Down&&s=="storage";
   // pouches on the pack (MOLLE, the frame) carry nothing while it is on the ground; belt kit still does
   CarryMounts.SlotSetDown=s=>Down&&s=="storage";
   // wrap the capacity rule: while the pack is down and out of reach nothing more goes into it
   innerCapacity=session.Shop.CapacityFailure;wrapped=true;
   session.Shop.CapacityFailure=projected=>
   {
    if(Down&&!InReach&&PackDropRules.Adds(session.Shop.Carried.ToDictionary(x=>x.Key,x=>x.Value),projected))return $"Your pack is on the ground {Distance:0} m back. Pick it up (G) to carry more.";
    return innerCapacity?.Invoke(projected);
   };
  }
  void OnDestroy(){if(wrapped&&session&&session.Shop!=null)session.Shop.CapacityFailure=innerCapacity;if(gear)gear.SlotHidden=null;CarryMounts.SlotSetDown=null;}
  bool Worn=>session&&session.Character!=null&&!string.IsNullOrEmpty(session.Character.Equipped("storage"));
  void Update()
  {
   if(!combat||!session)return;
   combat.SteadyScale=Down?steadyScale:1;
   if(Down&&!combat.InBerms){PickUp("A Warden carried your pack in from the Berms. It's back on your shoulders.");return;}
   if(Down&&!Worn){Clear();return;}
   if(session.State!=CityState.Play||!session.input||!session.input.Pressed("PackDrop"))return;
   if(Down){if(InReach)PickUp(null);else session.Notify($"Your pack is {Distance:0} m away. Go back to it to pick it up.","Pack");return;}
   var why=PackDropRules.Refusal(true,Worn,combat.InBerms,combat.Health.Alive);
   if(why!=null){if(why!="busy")session.Notify(why,"Pack");return;}
   SetDown();
  }
  public void SetDown()
  {
   if(Down||!combat)return;
   var at=combat.transform.position+combat.transform.forward*-.6f;
   if(Physics.Raycast(at+Vector3.up*2,Vector3.down,out var hit,6,~(1<<8),QueryTriggerInteraction.Ignore))at=hit.point;
   dropped=groundPrefab?Instantiate(groundPrefab,at,Quaternion.Euler(0,combat.transform.eulerAngles.y+160,0)):new GameObject();
   dropped.name="Your pack (set down)";
   foreach(var c in dropped.GetComponentsInChildren<Collider>())c.enabled=false;
   var point=dropped.AddComponent<BermsCompassPoint>();point.displayName="Your pack";point.kind=BermsCompassPoint.Kind.Site;
   use=dropped.AddComponent<WorldInteractable>();use.prompt="E · Pick up your pack";use.range=reach;use.Used+=()=>PickUp(null);
   Down=true;
   if(gear)gear.Apply();
   session.DirtyCarry();
   if(!session.HasFlag(HelpFlag)){session.SetFlag(HelpFlag);session.Notify("Pack set down: you move lighter and shoot steadier, but nothing more goes into it until you're back beside it. G or E picks it up.","Pack");}
   else session.Notify("Pack set down.","Pack");
   Changed?.Invoke();
  }
  public void PickUp(string notice)
  {
   if(!Down)return;
   Clear();
   session.Notify(string.IsNullOrEmpty(notice)?"Pack back on.":notice,"Pack");
  }
  void Clear()
  {
   Down=false;
   if(dropped)Destroy(dropped);dropped=null;use=null;
   if(combat)combat.SteadyScale=1;
   if(gear)gear.Apply();
   if(session)session.DirtyCarry();
   Changed?.Invoke();
  }
 }
}
