using System;
using System.Collections.Generic;
using System.Linq;
namespace AthenHill
{
 /// One mount the colonist is wearing: a holster, a belt pouch, a MOLLE pouch, a sling or a scabbard.
 public sealed class CarryMount
 {
  public string type,sourceSlot,sourceItem;
  /// Socket index of the component that provides it; -1 when the equipment itself does (a sling, a pack scabbard).
  public int socketIndex=-1;
  public override string ToString()=>$"{type} ({sourceItem} on {sourceSlot}{(socketIndex>=0?":"+socketIndex:"")})";
 }
 /// Which ready-carry demands are met: the equipped weapons and each hotbar item slot.
 public sealed class CarryReport
 {
  public IReadOnlyList<CarryMount> Mounts=Array.Empty<CarryMount>();
  /// The mount holding each weapon slot ("primary", "secondary") and hotbar slot (3–10), or null when none does.
  /// Items that need no mount have no entry and are always ready.
  public readonly Dictionary<string,CarryMount> Held=new Dictionary<string,CarryMount>();
  public readonly HashSet<string> Unmet=new HashSet<string>();
  public static string HotbarKey(int slot)=>"hotbar:"+slot;
  public bool WeaponReady(string weaponSlot)=>!Unmet.Contains(weaponSlot);
  public bool HotbarReady(int slot)=>!Unmet.Contains(HotbarKey(slot));
  /// Mounts that hold nothing ready at the moment.
  public IEnumerable<CarryMount> Free=>Mounts.Where(m=>!Held.Values.Contains(m));
 }
 /// Back loadout rules (22 Nov 2026, Carl: "You can only hot bar an item you have the equipment for. Holster for the
 /// pistol for example. Small med kits on a belt. Larger better ones on backpack slots."). Equipment and installed
 /// components provide carry mounts (CharacterCatalog carryMounts); an item with a CharacterCarryItem row needs one of
 /// its mount types to be drawn (weapons) or used from the hotbar (slots 3–0). Each mount holds one thing. Demands are
 /// met in priority order, sidearm, primary, then hotbar 3 to 0, by maximum matching, so a later demand never takes a
 /// mount an earlier one needs and a mount is moved between demands whenever that lets more of them fit.
 public static class CarryMounts
 {
  static readonly Dictionary<string,string> labels=new Dictionary<string,string>
  {
   {"holster","holster"},{"long_gun","rifle sling or pack scabbard"},{"med_small","med pouch"},{"med_large","IFAK pouch"},
   {"nano_small","cell pouch"},{"nano_large","mag pouch"},{"water","canteen pouch"},{"food","ration pouch"},
  };
  /// Player-facing name of a mount type ("holster").
  public static string Name(string type)=>type!=null&&labels.TryGetValue(type,out var l)?l:(type??"mount").Replace('_',' ');
  /// With its article ("an IFAK pouch").
  public static string Label(string type){var n=Name(type);return ("AEIOU".IndexOf(char.ToUpperInvariant(n[0]))>=0&&!n.StartsWith("U",StringComparison.Ordinal)?"an ":"a ")+n;}
  static string Join(IReadOnlyList<string> parts)=>parts.Count==0?"nothing":parts.Count==1?parts[0]:string.Join(", ",parts.Take(parts.Count-1))+" or "+parts[parts.Count-1];
  static string[] Types(CharacterCatalog data,string itemId)=>data?.CarryItem(itemId)?.mounts?.Where(t=>!string.IsNullOrEmpty(t)).Distinct().ToArray()??Array.Empty<string>();
  /// "a med pouch or an IFAK pouch".
  public static string Needs(CharacterCatalog data,string itemId)=>Join(Types(data,itemId).Select(Label).ToArray());
  public static bool NeedsMount(CharacterCatalog data,string itemId)=>data?.CarryItem(itemId)?.mounts?.Any(t=>!string.IsNullOrEmpty(t))==true;
  /// Every mount the character wears: equipment's own mounts, then those of installed components.
  /// A slot whose gear is not on the colonist right now (PackDrop, 23 Nov 2026: the pack set down on the ground). Its
  /// mounts, and those of the modules fitted to it, carry nothing until it is back on. Null = every worn slot counts.
  public static Func<string,bool> SlotSetDown;
  public static List<CarryMount> Collect(CharacterModel character, Func<string,bool> excludedSlot=null)
  {
   var list=new List<CarryMount>();
   if(character==null)return list;
   var down=excludedSlot??SlotSetDown;
   foreach(var slot in character.Data.slots??Array.Empty<CharacterSlot>())
   {
    if(slot==null||down!=null&&down(slot.id))continue;var id=character.Equipped(slot.id);if(id==null)continue;
    foreach(var m in character.Equipment(id)?.carryMounts??Array.Empty<CharacterCarryMount>())
     if(m!=null&&!string.IsNullOrEmpty(m.type))for(int i=0;i<Math.Max(1,m.count);i++)list.Add(new CarryMount{type=m.type,sourceSlot=slot.id,sourceItem=id});
   }
   foreach(var e in character.InstalledModifications.Where(x=>down==null||!down(x.slot)).OrderBy(x=>x.slot,StringComparer.Ordinal).ThenBy(x=>x.socketIndex))
    foreach(var m in character.Modification(e.itemId)?.carryMounts??Array.Empty<CharacterCarryMount>())
     if(m!=null&&!string.IsNullOrEmpty(m.type))for(int i=0;i<Math.Max(1,m.count);i++)list.Add(new CarryMount{type=m.type,sourceSlot=e.slot,sourceItem=e.itemId,socketIndex=e.socketIndex});
   return list;
  }
  /// Evaluates the equipped weapons and the hotbar (hotbarItem(slot) for slots 3–10; null = empty).
  public static CarryReport Evaluate(CharacterModel character,Func<int,string> hotbarItem,Func<string,bool> excludedSlot=null)
  {
   var demands=new List<(string key,string itemId)>();
   if(character!=null)
   {
    foreach(var w in new[]{"secondary","primary"}){var id=character.Equipped(w);if(id!=null)demands.Add((w,id));}
   }
   if(hotbarItem!=null)for(int s=HotbarModel.FirstItemSlot;s<=HotbarModel.Slots;s++){var id=hotbarItem(s);if(id!=null)demands.Add((CarryReport.HotbarKey(s),id));}
   return Match(character,demands,excludedSlot);
  }
  /// Whether itemId could go on hotbar slot (moving it there if it is on another slot) and still be ready to use.
  public static bool CanAssign(CharacterModel character,Func<int,string> hotbarItem,int slot,string itemId,out string reason)
  {
   reason="ok";
   if(character==null||!NeedsMount(character.Data,itemId))return true;
   string Next(int s)=>s==slot?itemId:hotbarItem?.Invoke(s)==itemId?null:hotbarItem?.Invoke(s);
   var report=Evaluate(character,Next);
   if(report.HotbarReady(slot))return true;
   reason=report.Mounts.Any(m=>Accepts(character.Data,itemId,m.type))?$"Every {Join(Types(character.Data,itemId).Select(Name).ToArray())} you wear already holds something on the hotbar.":$"You need {Needs(character.Data,itemId)} to carry that ready to use.";
   return false;
  }
  static bool Accepts(CharacterCatalog data,string itemId,string type)=>data?.CarryItem(itemId)?.mounts?.Contains(type)==true;
  static CarryReport Match(CharacterModel character,List<(string key,string itemId)> demands,Func<string,bool> excludedSlot)
  {
   var mounts=Collect(character,excludedSlot);var report=new CarryReport{Mounts=mounts};
   var owner=new int[mounts.Count];for(int i=0;i<owner.Length;i++)owner[i]=-1;
   var needing=new List<int>();
   for(int d=0;d<demands.Count;d++)
   {
    if(!NeedsMount(character?.Data,demands[d].itemId))continue;
    needing.Add(d);
    if(!Augment(character.Data,demands,mounts,owner,d,new bool[mounts.Count]))report.Unmet.Add(demands[d].key);
   }
   for(int m=0;m<owner.Length;m++)if(owner[m]>=0)report.Held[demands[owner[m]].key]=mounts[m];
   return report;
  }
  /// Kuhn's augmenting path: give demand d a mount, re-seating earlier demands where that frees one. Earlier demands
  /// stay matched whatever happens, which is what keeps the priority order.
  static bool Augment(CharacterCatalog data,List<(string key,string itemId)> demands,List<CarryMount> mounts,int[] owner,int d,bool[] seen)
  {
   for(int m=0;m<mounts.Count;m++)
   {
    if(seen[m]||!Accepts(data,demands[d].itemId,mounts[m].type))continue;
    seen[m]=true;
    if(owner[m]<0||Augment(data,demands,mounts,owner,owner[m],seen)){owner[m]=d;return true;}
   }
   return false;
  }
 }
}
namespace AthenHill
{
 /// The carry kit that comes with things (22 Nov 2026): the starter webbing belt with a med pouch and a cell pouch, the
 /// holster that comes with the scrap pistol and the sling that comes with the first rifle. Each grant happens once
 /// (a session flag) so a player who later takes the holster off or sells the sling is not handed another. Saves from
 /// before the back loadout are not migrated (Carl, 22 Nov 2026: don't worry about old saves).
 public static class CarryKit
 {
  public const string BeltSlot="belt",SlingSlot="sling";
  public const string StarterBelt="webbing_belt",Holster="belt_holster",MedPouch="belt_med_pouch",CellPouch="belt_cell_pouch",Sling="rifle_sling";
  public const string HolsterFlag="carry:holster",SlingFlag="carry:sling";
  /// First socket of the equipped belt whose type is socketType and is empty, or -1.
  public static int FreeSocket(CharacterModel c,string slot,string socketType)
  {
   var sockets=c?.ModificationSockets(slot);if(sockets==null)return -1;
   for(int i=0;i<sockets.Count;i++)if(sockets[i]!=null&&sockets[i].type==socketType&&c.InstalledModification(slot,i)==null)return i;
   return -1;
  }
  /// Puts a component in a free socket of the belt, else in the pack. True when the player now has it somewhere.
  static bool GiveComponent(CharacterModel c,ShopModel pack,string itemId,string socketType)
  {
   int i=FreeSocket(c,BeltSlot,socketType);
   if(i>=0&&c.TryGrantModification(BeltSlot,i,itemId,out _))return true;
   return pack!=null&&pack.Spec(itemId)!=null&&pack.TryApply(new[]{new System.Collections.Generic.KeyValuePair<string,int>(itemId,1)},0,out _);
  }
  /// The holster that comes with the pistol. Returns a notice, or null when nothing was given.
  public static string GrantHolster(GameSession session)
  {
   var c=session?.Character;if(c==null||session.HasFlag(HolsterFlag)||c.Data.Modification(Holster)==null)return null;
   if(session.Carry.WeaponReady("secondary")&&c.Equipped("secondary")!=null){session.SetFlag(HolsterFlag);return null;}
   bool fitted=FreeSocket(c,BeltSlot,"belt_holster")>=0;
   if(!GiveComponent(c,session.Shop,Holster,"belt_holster"))return null;
   session.SetFlag(HolsterFlag);
   return fitted?"A belt holster came with the pistol and is on your belt.":"A belt holster came with the pistol. It is in your pack: fit it to a belt to draw the pistol.";
  }
  /// The sling that comes with the first rifle equipped. Returns a notice, or null.
  public static string GrantSling(GameSession session)
  {
   var c=session?.Character;if(c==null||session.HasFlag(SlingFlag)||c.Equipped("primary")==null||c.Data.Equipment(Sling)==null)return null;
   if(session.Carry.WeaponReady("primary")){session.SetFlag(SlingFlag);return null;}
   bool ok=c.Equipped(SlingSlot)==null?c.TryGrantEquipped(Sling,SlingSlot,out _):session.Shop.TryApply(new[]{new System.Collections.Generic.KeyValuePair<string,int>(Sling,1)},0,out _);
   if(!ok)return null;
   session.SetFlag(SlingFlag);
   return c.Equipped(SlingSlot)==Sling?"Brann threw in a rifle sling. It is on you: press 1 in the Berms to draw the rifle.":"Brann threw in a rifle sling. It is in your pack.";
  }
 }
}
