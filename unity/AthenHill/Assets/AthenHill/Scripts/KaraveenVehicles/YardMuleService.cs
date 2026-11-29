using UnityEngine;
namespace AthenHill
{
 /// Three readable physical service points use the ordinary E interaction; all costs commit inside the vehicle.
 public sealed class YardMuleService:MonoBehaviour
 {
  public GameSession session;
  public YardMuleVehicle vehicle;
  public KaraveenCargoMission mission;
  public WorldInteractable repairPost,motorPost,recoveryPost;
  void OnEnable(){if(repairPost)repairPost.Used+=Repair;if(motorPost)motorPost.Used+=Upgrade;if(recoveryPost)recoveryPost.Used+=Recover;}
  void OnDisable(){if(repairPost)repairPost.Used-=Repair;if(motorPost)motorPost.Used-=Upgrade;if(recoveryPost)recoveryPost.Used-=Recover;}
  bool CanUse(WorldInteractable post)
  {
   if(!session||!session.player||!session.HasStarted||session.State!=CityState.Play||PhotoMode.Active||!vehicle||!post||Vector3.Distance(session.player.transform.position,post.transform.position)>post.range+.1f)return false;
   if(vehicle.IsOccupied||!vehicle.Parked){session.Notify("Park the Mule and step out before using the service points.","Mule service");return false;}
   if(mission&&mission.CarryingCrate){session.Notify("Place the crate before using the service points.","Mule service");return false;}
   return true;
  }
  void Update()
  {
   if(!vehicle)return;
   if(repairPost)repairPost.prompt=vehicle.Condition>=99.9f?"E · Check Mule · no repairs needed":"E · Repair Mule · 3 scrap coils";
   if(motorPost)motorPost.prompt=vehicle.MotorUpgraded?"E · Check installed torque motor":"E · Upgrade torque motor · 5 scrap + 20 credits";
   if(recoveryPost)recoveryPost.prompt="E · Recover parked Mule to dispatch";
  }
  public void Repair(){if(!CanUse(repairPost))return;vehicle.TryRepair(out string reason);session.Notify(reason,"Mule service");}
  public void Upgrade(){if(!CanUse(motorPost))return;vehicle.TryUpgradeMotor(out string reason);session.Notify(reason,"Mule service");}
  public void Recover(){if(!CanUse(recoveryPost))return;if(mission)mission.RecoverRun();vehicle.ResetToDepot();session.Notify("Mule recovered to dispatch. Loaded freight and completed receipts are retained.","Mule service");if(mission)mission.AnnounceServiceRecovery();}
 }
}
