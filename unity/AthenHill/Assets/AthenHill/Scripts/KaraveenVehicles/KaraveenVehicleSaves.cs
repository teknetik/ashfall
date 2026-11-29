using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 [Serializable]public sealed class KaraveenVehicleRecord
 {
  public string id;
  public YardMuleState state;
 }
 /// Additive v4 records for vehicles other than the original mission Mule.
 public static class KaraveenVehicleSaves
 {
  public static YardMuleState UniqueState(KaraveenVehicleRecord[] records,string id)
  {
   if(records==null||string.IsNullOrWhiteSpace(id)||id=="yard_mule")return null;
   YardMuleState found=null;int count=0;
   foreach(var record in records)
    if(record!=null&&string.Equals(record.id,id,StringComparison.Ordinal)){count++;found=record.state;}
   // Ambiguous state never restores the wrong truck or falls through to another record.
   return count==1?found:null;
  }
  public static KaraveenVehicleRecord[] Capture()
  {
   return YardMuleVehicle.Instances.Where(v=>!v.IsPrimary&&!string.IsNullOrWhiteSpace(v.vehicleId))
    .GroupBy(v=>v.vehicleId,StringComparer.Ordinal).Where(group=>group.Count()==1)
    .OrderBy(group=>group.Key,StringComparer.Ordinal)
    .Select(group=>new KaraveenVehicleRecord{id=group.Key,state=group.Single().Capture()}).ToArray();
  }
  public static void Restore(KaraveenVehicleRecord[] records)
  {
   foreach(var group in YardMuleVehicle.Instances.Where(v=>!v.IsPrimary).GroupBy(v=>v.vehicleId,StringComparer.Ordinal))
   {
    // Duplicate authored identity is a source defect; recover each to its own depot safely.
    bool unique=group.Count()==1&&!string.IsNullOrWhiteSpace(group.Key);
    foreach(var vehicle in group)vehicle.Restore(unique?UniqueState(records,group.Key):null);
   }
  }
 }
}
