using System;
using System.Collections.Generic;
using System.Linq;
namespace AthenHill
{
 /// One assigned hotbar slot in a save (slot 3–10; 10 is the 0 key).
 public enum HotbarBindingKind { Item, Program }
 [Serializable] public class HotbarEntry
 {
  public int slot;
  public HotbarBindingKind kind;
  public string itemId,programId;
 }
 /// The ten-slot hotbar (5 Oct 2026, keys 1–9 and 0). Slot 1 draws the primary weapon and 2 the sidearm; slots 3–10
 /// hold usable items the player assigns from the field pack (CityCatalog consumables). An assignment stays when the
 /// last unit is used, so restocking refills the slot. One item sits in at most one slot: assigning it again moves it.
 public sealed class HotbarModel
 {
  public const int Slots=10,FirstItemSlot=3;
  /// A new game (and a save made before the configurable hotbar) starts with a medkit on 3 and a nano cell on 4.
  public static readonly KeyValuePair<int,string>[] Defaults={new KeyValuePair<int,string>(3,"medkit"),new KeyValuePair<int,string>(4,"nano_cell")};
  readonly HotbarEntry[] entries=new HotbarEntry[Slots+1];
  readonly Func<string,bool> usable,knownProgram;
  public event Action Changed;
  /// usable: whether an item id may sit on the hotbar (null accepts any non-empty id).
  public HotbarModel(Func<string,bool> usable=null,Func<string,bool> knownProgram=null){this.usable=usable;this.knownProgram=knownProgram;ResetToDefaults();}
  public static bool IsWeaponSlot(int slot)=>slot==1||slot==2;
  public static bool IsItemSlot(int slot)=>slot>=FirstItemSlot&&slot<=Slots;
  /// The key that uses a slot: "1"…"9", and "0" for slot 10.
  public static string Key(int slot)=>slot==Slots?"0":slot.ToString();
  /// The weapon slot a hotbar slot draws ("primary" for 1, "secondary" for 2), else null.
  public static string WeaponSlot(int slot)=>slot==1?"primary":slot==2?"secondary":null;
  public string Item(int slot)=>IsItemSlot(slot)?entries[slot]?.itemId:null;
  public string Program(int slot)=>IsItemSlot(slot)?entries[slot]?.programId:null;
  public string BindingId(int slot)=>Item(slot)??Program(slot);
  public bool Occupied(int slot)=>IsItemSlot(slot)&&entries[slot]!=null;
  public int SlotOf(string itemId)=>FindSlot(itemId,HotbarBindingKind.Item);
  public int SlotOfProgram(string programId)=>FindSlot(programId,HotbarBindingKind.Program);

  int FindSlot(string id,HotbarBindingKind kind)
  {
   if(string.IsNullOrEmpty(id))return 0;
   for(int i=FirstItemSlot;i<=Slots;i++)
    if((kind==HotbarBindingKind.Item?Item(i):Program(i))==id)return i;
   return 0;
  }
  public bool CanHold(string itemId)=>!string.IsNullOrEmpty(itemId)&&(usable==null||usable(itemId));
  /// Puts an item on a slot (moving it if it already sits on another). Reasons: "weapon_slot", "not_usable", "bad_slot".
  public bool Assign(int slot,string itemId,out string reason)
   =>Assign(slot,itemId,HotbarBindingKind.Item,out reason);

  public bool AssignProgram(int slot,string programId,out string reason)
   =>Assign(slot,programId,HotbarBindingKind.Program,out reason);

  bool Assign(int slot,string id,HotbarBindingKind kind,out string reason)
  {
   if(IsWeaponSlot(slot)){reason="weapon_slot";return false;}
   if(!IsItemSlot(slot)){reason="bad_slot";return false;}
   if(kind==HotbarBindingKind.Item?!CanHold(id):!CanHoldProgram(id)){reason="not_usable";return false;}
   int previous=FindSlot(id,kind);
   if(previous==slot){reason="ok";return true;}
   if(previous>0)entries[previous]=null;
   entries[slot]=CreateEntry(slot,id,kind);
   reason="ok";Changed?.Invoke();return true;
  }
  bool CanHoldProgram(string id)=>!string.IsNullOrEmpty(id)&&knownProgram?.Invoke(id)==true;
  static HotbarEntry CreateEntry(int slot,string id,HotbarBindingKind kind)
   =>new HotbarEntry{slot=slot,kind=kind,itemId=kind==HotbarBindingKind.Item?id:null,programId=kind==HotbarBindingKind.Program?id:null};

  /// Empties an item slot; false when it was already empty (or is a weapon slot).
  public bool Clear(int slot)
  {
   if(!Occupied(slot))return false;
   entries[slot]=null;Changed?.Invoke();return true;
  }
  /// Swaps two item slots (drag one strip cell onto another).
  public bool Swap(int a,int b)
  {
   if(!IsItemSlot(a)||!IsItemSlot(b)||a==b)return false;
   (entries[a],entries[b])=(entries[b],entries[a]);Changed?.Invoke();return true;
  }
  public void ResetToDefaults()
  {
   Array.Clear(entries,0,entries.Length);
   foreach(var d in Defaults)if(CanHold(d.Value))entries[d.Key]=CreateEntry(d.Key,d.Value,HotbarBindingKind.Item);
   Changed?.Invoke();
  }
  public HotbarEntry[] Capture()=>Enumerable.Range(FirstItemSlot,Slots-FirstItemSlot+1).Where(Occupied).Select(i=>CreateEntry(i,BindingId(i),entries[i].kind)).ToArray();
  /// Save restore. Null (a save from before the configurable hotbar) gives the defaults; an empty array is an empty bar.
  /// Entries for weapon or unknown slots, unusable items and repeats are skipped.
  public void Restore(HotbarEntry[] entries)
  {
   if(entries==null){ResetToDefaults();return;}
   Array.Clear(this.entries,0,this.entries.Length);
   foreach(var e in entries)
   {
    if(e==null||!IsItemSlot(e.slot)||Occupied(e.slot))continue;
    if(e.kind==HotbarBindingKind.Item&&CanHold(e.itemId)&&SlotOf(e.itemId)==0)
     this.entries[e.slot]=CreateEntry(e.slot,e.itemId,e.kind);
    else if(e.kind==HotbarBindingKind.Program&&!string.IsNullOrEmpty(e.programId)&&SlotOfProgram(e.programId)==0)
     this.entries[e.slot]=CreateEntry(e.slot,e.programId,e.kind);
   }
   Changed?.Invoke();
  }
 }
}
