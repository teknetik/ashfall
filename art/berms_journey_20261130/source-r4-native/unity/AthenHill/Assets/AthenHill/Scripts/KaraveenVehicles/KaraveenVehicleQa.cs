using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Read-only observations. NativeQa remains development-only and explicitly opt-in.
 public static class KaraveenVehicleQa
 {
  public static object State()
  {
   var vehicle=YardMuleVehicle.Current?YardMuleVehicle.Current:Object.FindAnyObjectByType<YardMuleVehicle>();
   var mission=Object.FindAnyObjectByType<KaraveenCargoMission>();
   return new{vehicle=vehicle?vehicle.NativeSnapshot():null,mission=mission?mission.NativeSnapshot():null,
    robotRescue=mission&&mission.robotRescue?mission.robotRescue.NativeSnapshot():null,
    journey=vehicle&&vehicle.session&&vehicle.session.GetComponent<BermsJourney>()?vehicle.session.GetComponent<BermsJourney>().NativeSnapshot():null,
    drivenId=YardMuleVehicle.Driven?YardMuleVehicle.Driven.vehicleId:null,
    vehicles=YardMuleVehicle.Instances.Select(v=>v.NativeSnapshot()).ToArray(),
    workers=Object.FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None).Select(w=>w.NativeSnapshot()).ToArray(),
    frame=Time.frameCount,seconds=Time.time};
  }
 }
}
