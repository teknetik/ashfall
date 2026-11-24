using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// One row of an item's facts table (playtest notes 23 Nov 2026, second round: "Description box needs to be clearer, more
 /// of a table, for all items. Stats should be a table. Anything like a stat required I don't have should be indicated
 /// red. It should be clear what slot it goes into.")
 public struct ItemFact
 {
  public string section,label,value;
  public string have,need;
  public bool bad;
  public ItemFact(string section,string label,string value,bool bad=false)
  {
   this.section=section;this.label=label;this.value=value;this.bad=bad;
   have=need=null;
  }
 }
 /// The facts of an item as table rows, shared by the field pack, the home locker, the loot pop-up and the counters.
 /// Sections, in order: SLOT, STATS, CARRIES (packs and pouches, 23 Nov: "show how much they carry and in what
 /// configuration"), REQUIRES (unmet rows bad), ITEM (weight, stack, value).
 public static class ItemFacts
 {
  public const string Slot="SLOT",Stats="STATS",Carries="CARRIES",Requires="REQUIRES",Item="ITEM";
  /// The live game, set by each panel that shows items (they share one game); read lazily, the character is made later.
  static GameSession session;static CraftingSession crafting;
  public static void Use(GameSession s,CraftingSession c){if(s)session=s;if(c)crafting=c;}
  public static CharacterModel Character=>session?session.Character:null;
  public static CraftingModel Craft=>crafting?crafting.Model:null;
  public static ItemSpec Spec(string id)=>session&&session.Shop!=null?session.Shop.Spec(id):null;
  static readonly Dictionary<string,string> mountNames=new Dictionary<string,string>
  {
   {"holster","Pistol holster"},{"long_gun","Long gun (sling or scabbard)"},{"med_small","Small med pouch"},{"med_large","Large med pouch"},
   {"nano_small","Small cell pouch"},{"nano_large","Large cell pouch"},
  };
  static readonly Dictionary<string,string> socketNames=new Dictionary<string,string>
  {
   {"molle","MOLLE"},{"pouch","Pouch"},{"frame","Frame"},{"belt","Belt loop"},{"scabbard","Scabbard"},
  };
  public static string MountName(string type)=>type!=null&&mountNames.TryGetValue(type,out var n)?n:Pretty(type);
  public static string SocketName(string type)=>type!=null&&socketNames.TryGetValue(type,out var n)?n:Pretty(type);
  static string Pretty(string id)=>string.IsNullOrEmpty(id)?"":char.ToUpperInvariant(id[0])+id.Substring(1).Replace('_',' ');
  static string Num(float v)=>v.ToString("0.##");
  static string Signed(float v)=>v.ToString("+0.##;-0.##;0");
  static string SlotLabel(CharacterModel ch,string id)=>ch?.Data?.slots?.FirstOrDefault(s=>s.id==id)?.label??Pretty(id);
  static string Label(CharacterModel ch,string stat)=>ch?.Data!=null?ch.Data.Label(stat):Pretty(stat);
  static string Name(string id)=>Spec(id)?.name??id;

  public static List<ItemFact> For(string id)=>For(id,Spec(id),Character,Craft);
  public static List<ItemFact> For(string id,ItemSpec item,CharacterModel ch,CraftingModel craft)
  {
   var rows=new List<ItemFact>();if(string.IsNullOrEmpty(id))return rows;
   var eq=ch?.Equipment(id);var mod=eq==null?ch?.Modification(id):null;var weaponMod=eq==null&&mod==null?craft?.Loadout?.Modifier(id):null;
   var weapon=craft?.FindWeapon(id);
   // ---- SLOT
   if(eq!=null)rows.Add(new ItemFact(Slot,"Goes in",string.Join(", ",(eq.slots??Array.Empty<string>()).Select(s=>SlotLabel(ch,s)))));
   else if(mod!=null)
   {
    var where=(mod.socketTypes??Array.Empty<string>()).Select(SocketName).ToList();
    rows.Add(new ItemFact(Slot,"Fits",where.Count>0?string.Join(" or ",where)+" socket":"Any matching socket"));
    if(mod.slots!=null&&mod.slots.Length>0)rows.Add(new ItemFact(Slot,"On",string.Join(", ",mod.slots.Select(s=>SlotLabel(ch,s)))));
   }
   else if(weaponMod!=null)
   {
    rows.Add(new ItemFact(Slot,"Weapon socket",craft.Data!=null?craft.Data.SlotName(weaponMod.slot):Pretty(weaponMod.slot)));
    if(weaponMod.weaponIds!=null&&weaponMod.weaponIds.Length>0)rows.Add(new ItemFact(Slot,"Fits weapon",string.Join(", ",weaponMod.weaponIds.Select(w=>craft.FindWeapon(w)?.name??w))));
   }
   else if(weapon!=null)rows.Add(new ItemFact(Slot,"Goes in","Hotbar 1 or 2 (needs a holster or sling)"));
   // ---- STATS
   if(eq!=null)
   {
    if(eq.slots!=null&&eq.slots.Any(s=>s.StartsWith("implant_")))rows.Add(new ItemFact(Stats,"Tier",$"{eq.tier} · upgrade {eq.upgradeLevel}"));
    foreach(var m in eq.modifiers??Array.Empty<CharacterModifier>())if(!IsCarry(m.stat))rows.Add(new ItemFact(Stats,Label(ch,m.stat),Modifier(m)));
   }
   if(mod!=null)foreach(var m in mod.modifiers??Array.Empty<CharacterModifier>())rows.Add(new ItemFact(Stats,Label(ch,m.stat),Modifier(m)));
   if(weaponMod!=null)foreach(var e in weaponMod.effects??Array.Empty<CraftEffect>())rows.Add(new ItemFact(Stats,Pretty(e.stat),e.op=="mul"||e.op=="multiply"?$"×{Num(e.value)}":Signed(e.value)));
   if(weapon!=null)
   {
    var s=weapon.stats;
    rows.Add(new ItemFact(Stats,"Damage",Num(s.damage)));rows.Add(new ItemFact(Stats,"Range",$"{Num(s.range)} m"));
    rows.Add(new ItemFact(Stats,"Rate",$"{(s.fireInterval>0?60/s.fireInterval:0):0} rounds/min"));rows.Add(new ItemFact(Stats,"Recoil",Num(s.recoil)));
   }
   // ---- CARRIES
   if(eq!=null)
   {
    string slot=eq.slots?.FirstOrDefault();string worn=slot!=null?ch.Equipped(slot):null;var wornEq=worn!=null&&worn!=id?ch.Equipment(worn):null;
    foreach(var m in eq.modifiers??Array.Empty<CharacterModifier>())
    {
     if(!IsCarry(m.stat))continue;
     float old=wornEq?.modifiers?.FirstOrDefault(x=>x.stat==m.stat)?.flat??0;
     string unit=m.stat=="packSlots"?" slots":" kg";string label=m.stat=="storageCapacity"?"Storage":m.stat=="packSlots"?"Pack slots":m.stat=="carryCapacity"?"Carry bonus":Label(ch,m.stat);
     string value=(m.stat=="packSlots"||m.stat=="storageCapacity"?Num(m.flat):Signed(m.flat))+unit+(wornEq!=null?$"  ({Signed(m.flat-old)} vs worn)":"");
     rows.Add(new ItemFact(Carries,label,value,wornEq!=null&&m.flat<old));
    }
    var sockets=eq.modificationSockets??Array.Empty<CharacterModificationSocket>();
    if(sockets.Length>0&&!(eq.slots?.Any(s=>s.StartsWith("implant_"))??false))
     rows.Add(new ItemFact(Carries,"Configuration",string.Join(", ",sockets.GroupBy(s=>s.type).Select(g=>g.Count()>1?$"{SocketName(g.Key)} ×{g.Count()}":SocketName(g.Key)))));
    if(eq.carryMounts!=null&&eq.carryMounts.Length>0)rows.Add(new ItemFact(Carries,"Built in",Mounts(eq.carryMounts)));
    if(eq.comfortableStrength>0)rows.Add(new ItemFact(Carries,"Comfortable at",$"Strength {Num(eq.comfortableStrength)}",ch.Stat("strength")<eq.comfortableStrength));
   }
   if(mod!=null&&mod.carryMounts!=null&&mod.carryMounts.Length>0)rows.Add(new ItemFact(Carries,"Holds",Mounts(mod.carryMounts)));
   // ---- REQUIRES
   void Req(CharacterRequirement[] reqs,string prefix)
   {
    foreach(var r in reqs??Array.Empty<CharacterRequirement>())
    {
     if(r==null)continue;float have=ch!=null?ch.Stat(r.stat):0;
     string known=ch!=null?Num(have):"—",minimum=Num(r.minimum);
     rows.Add(new ItemFact(Requires,prefix+Label(ch,r.stat),$"{minimum}  ·  you {known}",ch!=null&&have<r.minimum)
      {have=known,need=minimum});
    }
   }
   if(eq!=null){Req(eq.requirements,"");Req(eq.operatingRequirements,"To use: ");if(!string.IsNullOrEmpty(eq.installationFacility))rows.Add(new ItemFact(Requires,"Install at",Pretty(eq.installationFacility)));}
   if(mod!=null){Req(mod.requirements,"");Req(mod.operatingRequirements,"To use: ");}
   if(weaponMod!=null){Req(weaponMod.requirements,"");if(weaponMod.requiredTools?.Length>0)rows.Add(new ItemFact(Requires,"Tools",string.Join(", ",weaponMod.requiredTools.Select(Name))));}
   // ---- ITEM
   if(item!=null)
   {
    rows.Add(new ItemFact(Item,"Weight",$"{item.weightKg:0.00} kg each"));
    rows.Add(new ItemFact(Item,"Stack",item.maxStack>0?$"up to {item.maxStack}":"no limit"));
    if(item.sellPrice>0)rows.Add(new ItemFact(Item,"Sells for",$"{item.sellPrice:N0} cr"));
   }
   if(eq!=null&&!string.IsNullOrEmpty(eq.upgradeToItemId))
    rows.Add(new ItemFact(Item,"Upgrade to",Name(eq.upgradeToItemId)+$" ({eq.upgradeCredits} cr"+string.Concat((eq.upgradeIngredients??Array.Empty<CountEntry>()).Select(i=>$", {i.count} {Name(i.id)}"))+")"));
   return rows;
  }
  static bool IsCarry(string stat)=>stat=="storageCapacity"||stat=="packSlots"||stat=="carryCapacity";
  static string Modifier(CharacterModifier m)=>(m.flat!=0?Signed(m.flat):"")+(m.percent!=0?(m.flat!=0?" ":"")+$"{m.percent*100:+0.#;-0.#;0}%":"");
  static string Mounts(CharacterCarryMount[] mounts)=>string.Join(", ",mounts.Select(m=>m.count>1?$"{MountName(m.type)} ×{m.count}":MountName(m.type)));
  /// Any row the player does not meet (shown red; the details header says so).
  public static bool AnyUnmet(List<ItemFact> rows)=>rows.Any(r=>r.bad&&r.section==Requires);

  /// Draws item facts and the aligned Have/Need requirement columns. Unmet rows have an explicit warning mark.
  public static void Render(VisualElement into,List<ItemFact> rows)
  {
   if(into==null)return;into.Clear();
   into.style.display=rows==null||rows.Count==0?DisplayStyle.None:DisplayStyle.Flex;if(rows==null)return;
   string section=null;
   foreach(var r in rows)
   {
    if(r.section!=section)
    {
     section=r.section;
     var heading=new VisualElement{pickingMode=PickingMode.Ignore};heading.AddToClassList("item-facts-head");
     Cell(heading,"item-facts-heading",section);
     if(section==Requires&&rows.Any(f=>f.section==Requires&&f.need!=null))
     {
      Cell(heading,"item-fact-number","HAVE");
      Cell(heading,"item-fact-number","NEED");
     }
     into.Add(heading);
    }
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("item-fact");if(r.bad)row.AddToClassList("item-fact--bad");
    Cell(row,"item-fact-label",r.bad&&r.need!=null?r.label+" · unmet":r.label);
    if(r.need!=null)
    {
     Cell(row,"item-fact-number",r.have);
     Cell(row,"item-fact-number",r.need);
    }
    else Cell(row,"item-fact-value",r.value);
    into.Add(row);
   }
  }
  static void Cell(VisualElement row,string style,string value)
  {
   var label=new Label(value){pickingMode=PickingMode.Ignore};
   label.AddToClassList(style);
   if(style=="item-fact-number")label.AddToClassList("terminal-table-value");
   row.Add(label);
  }
 }
}
