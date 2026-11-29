using UnityEngine;
namespace AthenHill
{
 /// Ordinary physical E interactions; reuses the tested vehicle transactions and their existing costs.
 public sealed class RoadHaulerService:MonoBehaviour
 {
  public YardMuleVehicle vehicle;
  public WorldInteractable repair,motor,recovery;
  public int priority=10;
  GameSession Session=>vehicle?vehicle.session:null;
  void OnEnable()
  {
   if(repair){repair.priority=priority;repair.Used+=Repair;}
   if(motor){motor.priority=priority;motor.Used+=Upgrade;}
   if(recovery){recovery.priority=priority;recovery.Used+=Recover;}
  }
  void OnDisable(){if(repair)repair.Used-=Repair;if(motor)motor.Used-=Upgrade;if(recovery)recovery.Used-=Recover;}
  bool CanUse(WorldInteractable post)
  {
   if(!vehicle||!post||!Session||!Session.HasStarted||Session.State!=CityState.Play||PhotoMode.Active||!vehicle.player)return false;
   if(Vector3.Distance(vehicle.player.transform.position,post.transform.position)>post.range+.1f)return false;
   if(vehicle.IsOccupied||!vehicle.Parked){Session.Notify("Park the Road Hauler and step out before service.","Road Hauler");return false;}
   if(vehicle.CargoHandlingBlocked)
   {Session.Notify("Place the crate before servicing the Road Hauler.","Road Hauler");return false;}
   return true;
  }
  void Update()
  {
   if(!vehicle)return;
   if(repair)repair.prompt=vehicle.Condition>=99.9f?"E · Check Road Hauler · no repairs needed":"E · Repair Road Hauler · 3 scrap coils";
   if(motor)motor.prompt=vehicle.MotorUpgraded?"E · Check installed hauler torque motor":"E · Upgrade hauler torque motor · 5 scrap + 20 credits";
   if(recovery)recovery.prompt="E · Recover Road Hauler to its bay";
  }
  public void Repair(){if(CanUse(repair)){vehicle.TryRepair(out var why);Session.Notify(why,"Road Hauler");}}
  public void Upgrade(){if(CanUse(motor)){vehicle.TryUpgradeMotor(out var why);Session.Notify(why,"Road Hauler");}}
  public void Recover(){if(CanUse(recovery)){vehicle.TryRecover(out var why);Session.Notify(why,"Road Hauler");}}
 }
}
