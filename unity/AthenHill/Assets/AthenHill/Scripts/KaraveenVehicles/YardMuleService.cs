using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Three readable physical service points use the ordinary E interaction; all costs commit inside the vehicle.
 public sealed class YardMuleService:MonoBehaviour
 {
  public const string WorkOrder="karaveen_mule_winding", CoilRecipe="recipe_wound_coil", CoilItem="wound_coil";
  public const int FittingFee=20;
  const string FactoryRefit="karaveen_mule_factory_refit";
  public const string StatorItem="mule_stator_core", StatorTable="loot_wreck_carcass";
  public const string SalvageObjective="Strip a droid carcass at the machine depot beyond the West Gate. Bring back its Traction Stator Core.";
  const string BenchObjective="Wind a coil on Brann’s workbench in Salvage, solder both tails and test continuity.";
  CraftingSession crafting;
  float nextPromptUpdate;
  CraftingModel Model
  {
   get
   {
    if(!crafting&&session)crafting=session.GetComponent<CraftingSession>();
    return crafting?crafting.Model:null;
   }
  }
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
   if(!vehicle||!session||session.Shop==null||Time.unscaledTime<nextPromptUpdate)return;
   nextPromptUpdate=Time.unscaledTime+.15f;
   if(repairPost)repairPost.prompt=vehicle.Condition>=99.9f?"E · Check Mule · no repairs needed":"E · Repair Mule · 3 scrap coils";
   if(motorPost)motorPost.prompt=MotorPrompt();
   if(recoveryPost)recoveryPost.prompt="E · Recover parked Mule to dispatch";
  }
  public void Repair(){if(!CanUse(repairPost))return;vehicle.TryRepair(out string reason);session.Notify(reason,"Mule service");}
  bool HasOrder=>session&&session.HasFlag(WorkOrder);
  string MotorPrompt()
  {
   if(!HasOrder&&!vehicle.HasFittedWinding)return vehicle.MotorUpgraded
    ?"E · Take winding work order · improve +15% motor":"E · Take motor winding work order";
   var model=Model;
   if((vehicle.HasFittedWinding||session.Shop.Quantity(StatorItem)>0)&&vehicle.HasBetterWinding(model))
   {
    int bonus=YardMuleVehicle.WindingBonus(model.BestCarried(CoilItem));
    return vehicle.MotorUpgraded?$"E · Refit winding · +{bonus}% pull · free fitting":$"E · Fit torque winding · +{bonus}% pull · {FittingFee} credits";
   }
   if(vehicle.HasFittedWinding)return $"E · Check installed torque motor · +{vehicle.PullBonusPercent}% pull";
   return "E · Read winding instructions";
  }
  public void Upgrade()
  {
   if(!CanUse(motorPost)||Model==null)return;
   if(!HasOrder&&!vehicle.HasFittedWinding)
   {
    Model.Unlock(CoilRecipe);
    if(vehicle.MotorUpgraded)session.SetFlag(FactoryRefit);
    session.SetFlag(WorkOrder);
    session.Journal?.Track(WorkOrder);
    session.Notify(BuildWindingMission().objective,"Karaveen workshop");
   }
   else
   {
    bool fitted=vehicle.TryUpgradeMotor(out var reason);
    session.Notify(reason,"Karaveen workshop");
    if(fitted)session.Cue(CitySoundCue.Trade);
   }
   nextPromptUpdate=0;
  }

  public Mission BuildWindingMission()
  {
   if(!vehicle||!session||session.Shop==null)return null;
   bool accepted=HasOrder,done=vehicle.HasFittedWinding;
   bool factoryMotor=vehicle.MotorUpgraded&&!done;
   var model=Model;
   bool carryingCore=session.Shop.Quantity(StatorItem)>0;
   bool foundCore=carryingCore||(crafting&&crafting.Loot?.HasCollected(StatorItem)==true);
   var delivery=mission?mission.Progress:null;
   bool handledFreight=delivery!=null&&(delivery.Paid||delivery.LoadedEver(0)||delivery.LoadedEver(1)||delivery.LoadedEver(2));
   if(!accepted&&(done||!foundCore&&!handledFreight&&!factoryMotor))return null;
   bool recovered=done||carryingCore;
   bool wound=done||vehicle.HasBetterWinding(model);
   var recipe=model?.Recipe(CoilRecipe);
   bool stocked=wound||model!=null&&(model.OnBenchRecipe(CoilRecipe)||
    recipe!=null&&model.PartsFor(recipe).All(part=>part.Needed==0));
   bool prepaid=factoryMotor||session.HasFlag(FactoryRefit);
   string fittingTerms=prepaid?"The yard already has your fitting fee. Bring a Fine winding to improve the factory motor."
    :$"The first fitting costs {FittingFee} credits. A better winding fits for free.";
   var work=new Mission
   {
    id=WorkOrder,title="A Stronger Pull",giver="Karaveen workshop",area="Karaveen yard, machine depot and Salvage",
    summary="A loaded Mule is slow off the line. A worker or mining droid carries a slotted stator ring that fits its drive. The stranded machines at the depot still have their motor housings. Brann keeps a winding jig in his Salvage shop.",
    reward=$"Pulling torque increases with the winding grade. Rough +{YardMuleVehicle.WindingBonus(CraftQuality.Rough)}%, Standard +{YardMuleVehicle.WindingBonus(CraftQuality.Standard)}%, Fine +{YardMuleVehicle.WindingBonus(CraftQuality.Fine)}%. {fittingTerms}",
    status=done?MissionStatus.Complete:MissionStatus.Active
   };
   void Step(string text,bool finished)=>work.steps.Add(new MissionStep{text=text,done=finished});
   Step(!accepted&&foundCore?"Take the drive housing markings to the TORQUE MOTOR post in the Karaveen yard.":"Read the work order at the TORQUE MOTOR post in the Karaveen yard.",accepted);
   Step(SalvageObjective,recovered);
   Step("Gather two copper filaments and one more conductor, such as a scrap coil. Look in wrecks and scrap heaps.",stocked);
   Step(prepaid?"Make a Fine copper winding at Brann’s bench to improve the factory motor’s +15% pull.":BenchObjective,wound);
   Step(prepaid?"Bring the stator and Fine winding to the torque motor post for a free fitting.":$"Bring the stator, wound coil and {FittingFee} credits to the torque motor post.",done);
   if(done)
   {
    work.objective=$"Winding installed · +{vehicle.PullBonusPercent}% pulling torque.";
    return work;
   }
   var next=work.steps.First(step=>!step.done);
   next.current=true;
   work.objective=next.text;
   if(accepted&&(!recovered||!stocked))
   {
    var orders=session.GetComponent<FieldOrders>();
    work.target=orders?orders.GuidancePoint("depot",out _):null;
    work.targetLabel="MACHINE DEPOT";
   }
   else if(accepted&&!wound)
   {
    work.target=crafting?crafting.fabricator:null;
    work.targetLabel="SALVAGE · BRANN’S BENCH";
   }
   else
   {
    work.target=motorPost?motorPost.transform:null;
    work.targetLabel="TORQUE MOTOR";
   }
   return work;
  }
  public void Recover(){if(!CanUse(recoveryPost))return;if(mission)mission.RecoverRun();vehicle.ResetToDepot();session.Notify("Mule recovered to dispatch. Loaded freight and completed receipts are retained.","Mule service");if(mission)mission.AnnounceServiceRecovery();}
 }
}
