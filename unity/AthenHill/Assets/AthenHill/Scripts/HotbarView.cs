using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// userData on a field pack HOTBAR strip cell: the drop target for a dragged pack item.
 public sealed class HotbarDrop {public int slot;}
 /// The HUD hotbar (5 Oct 2026): ten slots on keys 1–9 and 0. Slot 1 shows the primary weapon and 2 the sidearm
 /// (highlighted while drawn); 3–0 show the item assigned from the field pack with its carried count (dimmed at 0).
 /// The same cells are drawn in the field pack's HOTBAR strip, where items are dropped onto them.
 public sealed class HotbarView
 {
  readonly GameSession session;
  readonly Func<PlayerCombat> combat;
  readonly List<Button> slots=new List<Button>();
  readonly string[] signatures=new string[HotbarModel.Slots+1];
  public HotbarView(VisualElement root,GameSession session,Func<PlayerCombat> combat)
  {
   this.session=session;this.combat=combat;
   for(int i=1;i<=HotbarModel.Slots;i++)
   {
    var b=root.Q<Button>("slot"+i);slots.Add(b);
    if(b==null)continue;
    int slot=i;b.clicked+=()=>session.UseHotbar(slot);
    b.SetEnabled(true);
   }
  }
  bool lastArmed;string lastSlot;
  /// Per frame: drawing or holstering a weapon does not always raise session.Changed, so the selected cell follows the
  /// drawn weapon here (a full Refresh only when the drawn slot changes).
  public void Tick()
  {
   var c=combat();bool armed=c&&c.Armed;string slot=c?c.ActiveSlot:null;
   if(armed==lastArmed&&slot==lastSlot)return;
   lastArmed=armed;lastSlot=slot;Refresh();
  }
  public void Refresh()
  {
   var c=combat();var carry=session.Carry;
   // A cell names its item only when another cell shows the same picture (a Bandage and a Medkit, two programs): the
   // picture fills the cell as in concept 1 E12, and the name tells apart only what the picture cannot (CONTENT-v2 H4).
   for(int i=1;i<=HotbarModel.Slots;i++){Describe(session,c,i,out var ic,out _,out _,out _,out _);icons[i]=ic;}
   for(int i=1;i<=HotbarModel.Slots;i++)
   {
    var b=slots[i-1];if(b==null)continue;
    Describe(session,c,i,out var icon,out var label,out var tooltip,out var count,out var empty);
    MarkCarry(session,carry,b,i,ref tooltip);
    if(!SharesPicture(icons,i))label=null;
    string sig=icon+"|"+label+"|"+empty;
    if(signatures[i]!=sig){signatures[i]=sig;FillOcular(b,i,icon,label,empty);}
    if(b.tooltip!=tooltip)b.tooltip=tooltip;
    var badge=b.Q<Label>(className:"oc-slot-count");
    if(count>=0)
    {
     if(badge==null){badge=new Label{pickingMode=PickingMode.Ignore};badge.AddToClassList("af-count");badge.AddToClassList("oc-slot-count");b.Add(badge);}
     string text=count.ToString();if(badge.text!=text)badge.text=text;
     b.EnableInClassList("slot-depleted",count<=0);
    }
    else{badge?.RemoveFromHierarchy();b.EnableInClassList("slot-depleted",ProgramUnavailable(session,c,i));}
    bool selected=c&&c.Armed&&HotbarModel.WeaponSlot(i)==c.ActiveSlot;
    b.EnableInClassList("selected",selected);
    var frame=b.Q<CutFrame>(className:"oc-slot-frame");
    if(frame!=null)
    {
     // the selected cell: bright outline with corner marks and a faint cyan fill (concept 1 E12b); a slot whose weapon
     // or item cannot be carried is outlined amber, never by colour alone (its art is dimmed and its tooltip says why)
     bool unmounted=b.ClassListContains("slot-unmounted");
     string tone=selected?"cyan-bright":unmounted?"amber-dim":empty&&icon==null?"cyan-faint":"cyan-dim";
     if(frame.Tone!=tone)frame.Tone=tone;
     frame.Marks=selected;frame.LineWeight=selected?AshfallTokens.Line.Emphasis:AshfallTokens.Line.Regular;
     string fill=selected?SelectedFill:CellFill;
     if(frame.Fill!=fill)frame.Fill=fill;
    }
   }
  }
  readonly string[] icons=new string[HotbarModel.Slots+1];
  /// Whether another slot (1-based icons array) shows the same picture as slot.
  public static bool SharesPicture(string[] icons,int slot)
  {
   var icon=icons[slot];if(string.IsNullOrEmpty(icon))return false;
   for(int i=1;i<icons.Length;i++)if(i!=slot&&icons[i]==icon)return true;
   return false;
  }
  /// Cell backings as kit tone specs (KIT "Linear blending": the bg-* backings carry the game's corrected alphas). The
  /// cell is dark enough to read as a cell over 13:00 sand (concept 1 E12: #202323 at about 85 %).
  public const string CellFill="bg-panel",SelectedFill="bg-raised";
  /// The ocular HUD's cell (24 Nov 2026): a cut frame, the key number top left, the item's own picture, and its name in
  /// small capitals under it (weapons by their kind, items by their hotbar label, programs by theirs), so two items that
  /// share a picture (Bandage and Medkit, every Lattice program) are told apart without the tooltip, which a locked
  /// cursor cannot reach; the carried count sits top right. The field pack's strip keeps Fill.
  public static void FillOcular(VisualElement b,int slot,string icon,string label,bool empty)
  {
   b.Clear();
   b.EnableInClassList("empty-slot",empty&&icon==null);
   b.EnableInClassList("weapon-slot",HotbarModel.IsWeaponSlot(slot));
   b.EnableInClassList("oc-slot--weapon",HotbarModel.IsWeaponSlot(slot));
   bool named=icon!=null&&!string.IsNullOrEmpty(label);
   b.EnableInClassList("oc-slot--named",named);
   var frame=new CutFrame{Cut=AshfallTokens.Chamfer.S,Halo=true,Tone="cyan-dim",Fill=CellFill};frame.AddToClassList("oc-slot-frame");b.Add(frame);
   var key=new Label(HotbarModel.Key(slot)){pickingMode=PickingMode.Ignore};key.AddToClassList("af-caption");key.AddToClassList("oc-slot-key");b.Add(key);
   if(icon!=null){var art=new VisualElement{pickingMode=PickingMode.Ignore};art.AddToClassList("oc-slot-art");art.AddToClassList(icon);b.Add(art);}
   if(named){var l=new Label(label.ToUpperInvariant()){pickingMode=PickingMode.Ignore};l.AddToClassList("af-caption");l.AddToClassList("oc-slot-name");b.Add(l);}
  }
  /// What a slot shows: the weapon equipped in its loadout slot (1, 2) or the assigned item (3–0). count is −1 for weapons.
  public static void Describe(GameSession session,PlayerCombat combat,int slot,out string icon,out string label,out string tooltip,out int count,out bool empty)
  {
   string key=HotbarModel.Key(slot);icon=null;label=null;count=-1;empty=true;
   var weapon=HotbarModel.WeaponSlot(slot);
   if(weapon!=null)
   {
    var id=session.Character?.Equipped(weapon);var spec=session.Shop?.Spec(id);
    string role=weapon=="primary"?"primary weapon":"sidearm";
    if(spec==null){tooltip=$"No {role} equipped · {key}";label=weapon=="primary"?"Primary":"Sidearm";return;}
    empty=false;icon=spec.icon=="rifle-icon"?"rifle-slot-icon":string.IsNullOrEmpty(spec.icon)?"pack-icon":spec.icon;
    // weapons read by their kind: "Field Rifle" → Rifle, "Scrap Pistol" → Pistol
    var words=(spec.name??spec.id).Split(' ');label=words[words.Length-1];
    tooltip=combat&&!combat.hasPistol?$"{spec.name} · {key} · complete the field primer to draw it":$"Draw or holster the {spec.name.ToLowerInvariant()} · {key}";
    return;
   }
   var program=session.Quickbar?.Program(slot);
   if(program!=null)
   {
    empty=false;
    icon="sentinel-optic-icon";
    label=session.Device?.Definition(program)?.label??"Program";
    tooltip=$"{label} · {key} · {ProgramStatus(session,combat,program)}";
    return;
   }
   var item=session.Quickbar?.Item(slot);var s=session.Shop?.Spec(item);
   if(s==null){tooltip=$"Empty · {key} · drag a medkit or nano recharge here in the field pack (Tab)";return;}
   empty=false;icon=string.IsNullOrEmpty(s.icon)?"pack-icon":s.icon;label=ShortName(session,s);count=session.Shop.Quantity(item);
   tooltip=$"Use {s.name} · {key} · {count} carried";
  }
  public static bool ProgramUnavailable(GameSession session,PlayerCombat combat,int slot)
  {
   string program=session.Quickbar.Program(slot);
   return program!=null&&ProgramStatus(session,combat,program)!="Ready.";
  }

  static string ProgramStatus(GameSession session,PlayerCombat combat,string id)
   =>combat?combat.LatticeProgramStatus(id):session.Device?.Status(id)??"Program unavailable.";

  /// Back loadout (22 Nov 2026): a slot whose weapon or item has no holster, sling or pouch to ride in is dimmed
  /// ("slot-unmounted") and its tooltip says what it needs.
  public static bool MarkCarry(GameSession session,CarryReport carry,VisualElement cell,int slot,ref string tooltip)
  {
   var weapon=HotbarModel.WeaponSlot(slot);
   string id=weapon!=null?session.Character?.Equipped(weapon):session.Quickbar?.Item(slot);
   bool unmounted=id!=null&&carry!=null&&(weapon!=null?!carry.WeaponReady(weapon):!carry.HotbarReady(slot));
   cell.EnableInClassList("slot-unmounted",unmounted);
   if(unmounted)tooltip+=$" · packed away: needs {CarryMounts.Needs(session.Character?.Data,id)}";
   return unmounted;
  }
  /// The hotbar label: the consumable's hotbarLabel, else the item name's first word.
  public static string ShortName(GameSession session,ItemSpec spec)
  {
   var c=session.catalog?.Consumable(spec.id);
   if(c!=null&&!string.IsNullOrEmpty(c.hotbarLabel))return c.hotbarLabel;
   var name=spec.name??spec.id;int space=name.IndexOf(' ');
   return space>0?name.Substring(0,space):name;
  }
  /// Rebuilds a slot's contents: keycap, illustration (or the empty marker), label.
  public static void Fill(VisualElement b,int slot,string icon,string label,bool empty)
  {
   b.Clear();
   var key=new Label(HotbarModel.Key(slot)){pickingMode=PickingMode.Ignore};key.AddToClassList("keycap");b.Add(key);
   b.EnableInClassList("empty-slot",empty&&icon==null);
   b.EnableInClassList("weapon-slot",HotbarModel.IsWeaponSlot(slot));
   if(icon!=null){var art=new VisualElement{pickingMode=PickingMode.Ignore};art.AddToClassList("item-art");art.AddToClassList(icon);b.Add(art);}
   else{var marker=new Label("–"){pickingMode=PickingMode.Ignore};marker.AddToClassList("empty-slot-marker");b.Add(marker);}
   if(!string.IsNullOrEmpty(label)){var l=new Label(label){pickingMode=PickingMode.Ignore};l.AddToClassList("slot-label");b.Add(l);}
  }
 }
}
