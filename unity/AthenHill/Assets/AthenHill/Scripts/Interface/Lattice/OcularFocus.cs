using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
 /// What the look-at selector can settle on (ARCHITECTURE 4.4).
 public enum ScanKind{None,Colonist,Machine,Organic,Cache,Salvage,Station,Terminal}

 /// One thing in view for the look-at selector: where it is in the viewport, how far, how big it looks.
 public struct FocusCandidate
 {
  public object target;
  public ScanKind kind;
  /// Viewport position of its focus point (0..1, y up) and depth in front of the camera (metres; > 0 in front).
  public Vector2 viewport;
  public float depth;
  /// Metres from the colonist.
  public float distance;
  /// Its apparent radius as a share of the viewport height (larger things are easier to rest the gaze on).
  public float radius;
 }

 /// The look-at maths (pure; tested). Candidates must sit in a window round the middle of the view; the one nearest
 /// the centre wins, less its apparent radius (so a big body near the centre beats a small one a little nearer).
 public static class OcularFocusMath
 {
  /// Half-height of the focus window as a share of the viewport height (about 0.11 of the screen each way).
  public const float Window=.11f;
  /// The most a target's own size may widen the window.
  public const float MaxRadius=.12f;

  /// Offset from the centre in viewport-height units (x scaled by the aspect so the window is round).
  public static Vector2 Offset(Vector2 viewport,float aspect)=>new Vector2((viewport.x-.5f)*Mathf.Max(.1f,aspect),viewport.y-.5f);

  public static bool InWindow(in FocusCandidate c,float aspect)
  {
   if(!(c.depth>0))return false;
   float r=Mathf.Clamp(c.radius,0,MaxRadius);
   return Offset(c.viewport,aspect).magnitude<=Window+r;
  }

  /// Lower is better.
  public static float Score(in FocusCandidate c,float aspect)=>Offset(c.viewport,aspect).magnitude-Mathf.Clamp(c.radius,0,MaxRadius)*.5f+c.distance*.0015f;

  /// The best candidate in the window, or -1.
  public static int Pick(IReadOnlyList<FocusCandidate> list,float aspect)
  {
   int best=-1;float bestScore=float.MaxValue;
   for(int i=0;i<list.Count;i++)
   {
    var c=list[i];
    if(!InWindow(c,aspect))continue;
    float s=Score(c,aspect);
    if(s<bestScore){bestScore=s;best=i;}
   }
   return best;
  }

  /// Apparent radius (share of the viewport height) of a body this wide at this depth through this vertical field of view.
  public static float ApparentRadius(float worldRadius,float depth,float verticalFov)
  {
   if(!(depth>0)||!(verticalFov>0))return 0;
   return worldRadius/(2*depth*Mathf.Tan(verticalFov*.5f*Mathf.Deg2Rad));
  }
 }

 /// Settles the gaze (pure; tested): a new candidate has to stay under the gaze for Dwell seconds before it becomes the
 /// focus, and the focus lets go Hold seconds after nothing is under the gaze (so a flicker of the view does not
 /// close the card). A different candidate replaces the focus after its own dwell.
 public sealed class OcularFocusSelector
 {
  public float dwell=.22f,hold=.7f;
  object pending,current;
  float pendingSince,lastSeen=float.NegativeInfinity;

  public object Current=>current;
  public object Pending=>pending;

  /// Feed this sample's candidate (null for none). Returns true when Current changed.
  public bool Step(object candidate,float now)
  {
   var before=current;
   if(candidate!=null&&Equals(candidate,current)){lastSeen=now;pending=null;}
   else if(candidate!=null)
   {
    if(!Equals(candidate,pending)){pending=candidate;pendingSince=now;}
    if(now-pendingSince>=dwell){current=pending;pending=null;lastSeen=now;}
   }
   else pending=null;
   if(current!=null&&!Equals(candidate,current)&&now-lastSeen>hold)current=null;
   return !Equals(before,current);
  }
  public void Clear(){pending=null;current=null;lastSeen=float.NegativeInfinity;}
 }

 /// How a scan card line reads.
 public enum ScanTone{Normal,Good,Warn,Danger,Dim}

 /// What the scan card shows: only what the knowledge gates allow (OcularKnowledge fills it).
 public sealed class ScanCard
 {
  public ScanKind kind;
  public string heading="",title="",subtitle="",icon="scan";
  /// The still of what is scanned (a file under Resources/Interface/ScanStills, OcularStills), or null for the icon: a
  /// colonist's face once met, a droid kind once Threat Analysis resolves it (a3-hud, concept 2's portrait).
  public string still;
  public float distance=-1;
  public bool hostile;
  public readonly List<(string label,string value,ScanTone tone)> rows=new List<(string,string,ScanTone)>();
  public void Clear(){kind=ScanKind.None;heading=title=subtitle="";icon="scan";still=null;distance=-1;hostile=false;rows.Clear();}
  public void Row(string label,string value,ScanTone tone=ScanTone.Normal){if(!string.IsNullOrEmpty(value))rows.Add((label,value,tone));}
 }

 /// A droid, hound or scavenger as the game holds it (FeralDroid, DroidThreat, DroidWeakPoint).
 public struct DroidFacts
 {
  public string name;
  public DroidKind kind;
  public bool organic,ranged,engaged,empDisrupted,hasWeakPoint;
  public int level;
  public ThreatTier tier;
  public DroidState state;
  public string weakLabel;
  public float weakMultiplier;
 }

 /// The knowledge gates (ARCHITECTURE 4.4; pure, tested): what a scan card may say about each kind of target, given what
 /// the colonist has met, scanned or opened and which Lattice modules are online. Nothing the game does not hold.
 public static class OcularKnowledge
 {
  public static string ThreatWord(ThreatTier tier)=>tier==ThreatTier.Easy?"Low":tier==ThreatTier.Danger?"High":"Moderate";
  /// Red is for what is critical now (a3-hud, verify-1 #3 and #9): a high-threat machine that is engaged with the colonist.
  /// A high threat that has not noticed them, a moderate one and a hunting or firing status are amber (the word carries it).
  public static ScanTone ThreatTone(ThreatTier tier,bool engaged=true)=>tier==ThreatTier.Easy?ScanTone.Dim:tier==ThreatTier.Danger&&engaged?ScanTone.Danger:ScanTone.Warn;
  /// A behaviour state in the words the colonist would use for what they see.
  public static string StateWord(DroidState s,bool engaged)
  {
   switch(s)
   {
    case DroidState.Idle:return "Unaware";
    case DroidState.Returning:return "Withdrawing";
    case DroidState.Alert:return "Alerted";
    case DroidState.Chase:return "Hunting";
    case DroidState.Windup:case DroidState.LungeTell:return "Attacking";
    case DroidState.Lunge:return "Lunging";
    case DroidState.Firing:return "Firing";
    case DroidState.Recover:return "Recovering";
    case DroidState.Stagger:return "Staggered";
    case DroidState.Dead:return "Down";
    default:return engaged?"Hostile":"Unaware";
   }
  }
  /// What it is, never the locomotion alone for organics (hounds and scavengers are "Walker" in the data).
  public static string KindWord(DroidKind kind,bool organic,bool ranged)
  {
   string attack=ranged?"ranged":"melee";
   if(organic)return "Organic · "+attack;
   string body=kind==DroidKind.Hover?"Hover machine":kind==DroidKind.Wheeled?"Wheeled machine":"Walker machine";
   return body+" · "+attack;
  }
  /// The Field Scan record for a kind ("scan:walker"), as PlayerCombat writes it.
  public static string ScanKey(DroidKind kind)=>"scan:"+kind.ToString().ToLowerInvariant();

  /// A droid card. Without Threat Analysis it is an unresolved contact: only what the eye sees (it is closing on you
  /// or not). With it: name, kind, level, relative threat and behaviour; the weak point only once that kind has been
  /// recorded by Field Scan (organics are never scanned).
  public static void Droid(ScanCard card,in DroidFacts f,bool threatAnalysis,bool kindScanned)
  {
   card.Clear();
   card.kind=f.organic?ScanKind.Organic:ScanKind.Machine;
   card.hostile=f.engaged;
   card.icon=f.engaged?"hostile":"threat";
   if(!threatAnalysis)
   {
    card.heading="SCAN // CONTACT";
    card.title="Unresolved contact";
    card.subtitle="Threat Analysis offline";
    card.Row("STATUS",f.engaged?"Hostile":"Unaware",f.engaged?ScanTone.Warn:ScanTone.Dim);
    return;
   }
   card.heading=f.organic?"SCAN // ORGANIC":"SCAN // MACHINE";
   card.title=string.IsNullOrEmpty(f.name)?"Contact":f.name;
   card.subtitle=KindWord(f.kind,f.organic,f.ranged);
   card.still=OcularStills.DroidKey(f.name);
   card.Row("LEVEL",f.level>0?f.level.ToString():null);
   card.Row("THREAT",ThreatWord(f.tier),ThreatTone(f.tier,f.engaged));
   card.Row("STATUS",StateWord(f.state,f.engaged)+(f.empDisrupted?" · EMP":""),f.engaged?ScanTone.Warn:ScanTone.Normal);
   if(!f.organic&&kindScanned&&f.hasWeakPoint&&!string.IsNullOrEmpty(f.weakLabel))
    card.Row("WEAK POINT",f.weakLabel+" ×"+f.weakMultiplier.ToString("0.##",System.Globalization.CultureInfo.InvariantCulture),ScanTone.Good);
  }

  /// What a colonist's tag and card say before meeting them.
  public static string NotMet(bool toMeet)=>toMeet?"City visit · not yet met":"Not yet met";
  /// A colonist card. A colonist's name is public (Ward is small: the prompt "Talk to Vex", the bark captions and the
  /// journal all use it); meeting them (the npc: discovery) reveals the role, and services show only when the dialogue
  /// offers them now (review-2 hud-10, 24 Nov 2026).
  public static void Colonist(ScanCard card,string name,string role,bool met,bool toMeet,IReadOnlyList<string> services,string id=null)
  {
   card.Clear();
   card.kind=ScanKind.Colonist;card.icon="civilian";
   card.heading="SCAN // COLONIST";
   // the face is what the eye sees: shown from the first look (a still made in the game, OcularStills)
   card.still=OcularStills.ColonistKey(id);
   if(!met)
   {
    card.title=string.IsNullOrEmpty(name)?"Colonist":name;
    card.subtitle=NotMet(toMeet);
    return;
   }
   card.title=name??"";card.subtitle=role??"";
   if(services!=null&&services.Count>0)card.Row("SERVICES",string.Join(" · ",services),ScanTone.Good);
  }

  /// Services a colonist's dialogue offers now (shop, fabricator, lease_home choices), in the counter's words.
  public static List<string> Services(ShopProfile shop,bool counter,bool workbench,bool housing,List<string> into=null)
  {
   var list=into??new List<string>();list.Clear();
   if(counter&&shop!=null)
   {
    if(shop.supplies)list.Add("Supplies");
    if(shop.parts)list.Add("Parts");
    if(shop.salvage)list.Add("Buys salvage");
    if(shop.magazines)list.Add("Schematics");
    if(shop.buysMade!=null&&shop.buysMade.Length>0)list.Add("Buys made goods");
   }
   if(workbench)list.Add("Workbench");
   if(housing)list.Add("Housing");
   return list;
  }

  /// A salvage cache return (Tactical Sensor): its glow is the only cue the world gives before it is opened, so the card
  /// says the signature and nothing about the contents, not even how many stacks (ARCHITECTURE 4.4: contents only after
  /// the cache has been opened, and an opened cache shows its contents in the loot window).
  public static void Cache(ScanCard card,ItemRarity rarity)
  {
   card.Clear();
   card.kind=ScanKind.Cache;card.icon="loot";
   card.heading="RETURN // SALVAGE";
   card.title="Salvage cache";
   card.subtitle="Contents unread";
   card.Row("SIGNATURE",rarity==ItemRarity.Rare?"Rare":rarity==ItemRarity.Uncommon?"Uncommon":"Common",rarity==ItemRarity.Rare?ScanTone.Warn:ScanTone.Normal);
  }

  /// A scrap heap, carcass or strongbox (Tactical Sensor): its name and whether it can be searched now.
  public static void Salvage(ScanCard card,string name,bool ready,float respawnSeconds)
  {
   card.Clear();
   card.kind=ScanKind.Salvage;card.icon="materials";
   card.heading="RETURN // SALVAGE";
   card.title=string.IsNullOrEmpty(name)?"Salvage":name;
   card.subtitle="Search with E";
   if(ready)card.Row("STATE","Ready",ScanTone.Good);
   else card.Row("STATE",respawnSeconds>0?"Picked clean · "+Mathf.CeilToInt(respawnSeconds/60f)+" min":"Picked clean",ScanTone.Dim);
  }

  /// A crafting station: its own sign.
  public static void Station(ScanCard card,string title,string subtitle)
  {
   card.Clear();
   card.kind=ScanKind.Station;card.icon="bench";
   card.heading="SCAN // STATION";
   card.title=title??"";card.subtitle=subtitle??"";
  }

  /// A Field Lattice Terminal (transit relay).
  public static void Terminal(ScanCard card,string name,bool unlocked)
  {
   card.Clear();
   card.kind=ScanKind.Terminal;card.icon="terminal";
   card.heading="SCAN // RELAY";
   card.title=name??"";
   card.subtitle="Field Lattice Terminal";
   card.Row("LINK",unlocked?"Linked":"Locked",unlocked?ScanTone.Good:ScanTone.Dim);
  }
 }
}
