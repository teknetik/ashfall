using System;
using System.Collections.Generic;
using System.Linq;
namespace AthenHill
{
 /// Item locks (playtest fixes, 23 Nov 2026): the player marks an item kind as kept. "Store all", "Store all salvage" and
 /// selling at a counter skip a locked kind; moving it by hand still works. The pack holds one quantity per item id, so a
 /// lock is per id, not per cell. A lock stays when the item runs out (simplest, and a restocked medkit is still kept);
 /// unknown ids from an older catalog are dropped on load. Saved as WardSaveData.lockedItems (additive, still version 4).
 public sealed class ItemLocks
 {
  readonly HashSet<string> locked=new HashSet<string>(StringComparer.Ordinal);
  public event Action Changed;
  public int Count=>locked.Count;
  public IEnumerable<string> Ids=>locked.OrderBy(x=>x,StringComparer.Ordinal);
  public bool IsLocked(string id)=>!string.IsNullOrEmpty(id)&&locked.Contains(id);
  /// Locks or unlocks an item kind. True when anything changed.
  public bool Set(string id,bool on)
  {
   if(string.IsNullOrEmpty(id))return false;
   bool changed=on?locked.Add(id):locked.Remove(id);
   if(changed)Changed?.Invoke();
   return changed;
  }
  /// Flips the lock; returns the new state.
  public bool Toggle(string id){if(string.IsNullOrEmpty(id))return false;bool on=!IsLocked(id);Set(id,on);return on;}
  public string[] Capture()=>Ids.ToArray();
  /// Save restore. Ids the catalog no longer knows (known returns false) are skipped and returned.
  public List<string> Restore(IEnumerable<string> ids,Func<string,bool> known)
  {
   locked.Clear();var skipped=new List<string>();
   if(ids!=null)foreach(var id in ids)
   {
    if(string.IsNullOrEmpty(id))continue;
    if(known!=null&&!known(id)){skipped.Add(id);continue;}
    locked.Add(id);
   }
   Changed?.Invoke();return skipped;
  }
 }
}
