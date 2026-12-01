using System;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// First freight run: take one job, carry three crates to a parked Mule, drive to receiving and unload each.
 /// Scene positions, sockets, ranges and reward remain ordinary Inspector-authored data.
 [DisallowMultipleComponent]
 public sealed class KaraveenCargoMission:MonoBehaviour
 {
  public const string MissionId="karaveen:mule:first_run";
  public GameSession session;
  public FirstRobotEncounter robotRescue;
  public YardMuleVehicle vehicle;
  public Transform vehicleRoot;
  public Rigidbody vehicleBody;
  public WorldInteractable dispatch,loadingPoint,receiver,cancelPost;
  public Transform receiverBay;
  public CargoCrateInteractable[] crates=new CargoCrateInteractable[3];
  public Transform[] sourceSlots=new Transform[3],cargoSockets=new Transform[3],receiverSlots=new Transform[3];
  [Tooltip("Parent used for the player's carried crate; follows the character's visual heading, never the camera.")]
  public Transform playerCarrySocket;
  public CargoCarryPose playerCarryPose;
  public CargoPlayerAnimation playerAnimation;
  public KaraveenMissionVoice voice;
  public Transform[] sourceApproaches=new Transform[3],cargoApproaches=new Transform[3],receiverApproaches=new Transform[3];
  [Min(.5f)]public float handoffReach=1.05f;
  [Min(1)]public float receiverBayRadius=6;
  [Min(.25f)]public float cargoHandlingRange=3;
  [Min(0)]public float maxHandlingSpeed=.35f;
  [Min(0)]public int rewardCredits=30;
  public string destinationName="Freight receiving";
  [Min(0)]public float carryMassKg=18;
  public event Action CargoChanged;
  public KaraveenCargoProgress Progress {get;private set;}
  public bool HandlingCargo=>playerAnimation&&playerAnimation.Busy;
  public bool CarryingCrate=>carriedIndex>=0||HandlingCargo||(robotRescue&&robotRescue.InHands);
  public int CarriedIndex=>carriedIndex;
  public int LoadedCount=>Progress?.LoadedCount??0;
  public int DeliveredCount=>Progress?.DeliveredCount??0;
  public float LoadedMassKg=>Mathf.Max(0,LoadedCount-(carriedIndex>=0&&carriedFromVehicle&&(!Animate||playerAnimation.Attached)?1:0))*carryMassKg+(robotRescue?robotRescue.BedMass:0);
  public bool VehicleParked=>vehicle?!vehicle.IsOccupied&&vehicle.SpeedMps<=maxHandlingSpeed:vehicleBody?vehicleBody.linearVelocity.magnitude<=maxHandlingSpeed:true;
  public bool VehicleAtReceiver=>vehicleRoot&&receiverBay&&HorizontalDistance(vehicleRoot.position,receiverBay.position)<=receiverBayRadius;
  public string Objective
  {
   get
   {
    if(Progress==null||!Progress.Accepted)return "Take a freight run at Karaveen dispatch.";
    if(Progress.Paid)return "Freight received. First run complete.";
    if(Progress.ReadyToPay)return "Log the delivery at Freight receiving to collect your pay.";
    if(HandlingCargo)return "Handling freight · keep your footing while the crate is lifted or seated.";
    if(CarryingCrate)return carriedFromVehicle?"Carry this crate to the receiving pallet and press E.":"Carry this crate to the Mule's loading rail and press E.";
    if(!Progress.AllLoaded)return $"Load provision crates onto the Mule · {LoadedCount}/3.";
    if(!VehicleAtReceiver)return $"Drive the loaded Mule to {destinationName}. Park inside the marked bay.";
    if(!VehicleParked)return "Stop the Mule, apply the brake and step out to unload.";
    return $"Unload the Mule onto the receiving pallet · {DeliveredCount}/3.";
   }
  }
  int carriedIndex=-1;bool carriedFromVehicle,bound;
  string signature;
  CityState lastState;
  bool arrivalObserved,wasInReceiver;
  CargoPlayerAnimation watchedAnimation;
  void BindAnimation()
  {
   if(watchedAnimation==playerAnimation)return;
   if(watchedAnimation)watchedAnimation.ContactFailed-=OnContactFailed;
   watchedAnimation=playerAnimation;if(watchedAnimation)watchedAnimation.ContactFailed+=OnContactFailed;
  }
  void OnContactFailed(){if(carriedIndex<0)return;RecoverRun();Tell("Move closer on clear, level ground and face the crate before handling it again.");if(voice)voice.Say("contact_fail");}
  void Bind()
  {
   BindAnimation();if(!voice)voice=GetComponent<KaraveenMissionVoice>();if(bound||!session)return;bound=true;
   Progress=new KaraveenCargoProgress(session.Flags,session.SetFlag);
   session.Changed+=OnSessionChanged;
   if(dispatch){dispatch.Used+=UseDispatch;dispatch.priority=10;}
   if(loadingPoint){loadingPoint.Used+=LoadCarried;loadingPoint.priority=40;}
   if(receiver){receiver.Used+=UseReceiver;receiver.priority=40;}
   if(cancelPost){cancelPost.Used+=CancelRun;cancelPost.priority=8;}
   foreach(var crate in crates)if(crate)crate.mission=this;
   lastState=session.State;SyncVisuals();
  }
  void Start()=>Bind();
  void OnDestroy()
  {
   if(session&&bound)session.Changed-=OnSessionChanged;
   if(dispatch)dispatch.Used-=UseDispatch;if(loadingPoint)loadingPoint.Used-=LoadCarried;
   if(receiver)receiver.Used-=UseReceiver;if(cancelPost)cancelPost.Used-=CancelRun;
   if(playerCarryPose)playerCarryPose.SetCrate(null);
   if(watchedAnimation)watchedAnimation.ContactFailed-=OnContactFailed;
  }
  void OnDisable(){if(CarryingCrate)RecoverRun();}
  void OnSessionChanged(){signature=null;}
  void Update()
  {
   Bind();if(Progress==null||!session.HasStarted)return;
   // Continue/new game pass through a modal state. Return an unsaved hand-held crate to its durable seat.
   if(lastState!=session.State){if(session.State==CityState.MainMenu&&CarryingCrate)RecoverRun();lastState=session.State;}
   if(CarryingCrate&&session.player&&playerCarrySocket&&(playerCarrySocket.position-session.player.transform.position).sqrMagnitude>16)RecoverRun();
   if(signature!=Progress.Signature){SyncVisuals();CargoChanged?.Invoke();}
   if(session.State!=CityState.Play)arrivalObserved=false;
   else
   {
    bool at=VehicleAtReceiver;
    if(arrivalObserved&&!wasInReceiver&&at&&Progress.Active&&Progress.LoadedCount==3&&voice)voice.Say("arrival");
    wasInReceiver=at;arrivalObserved=true;
   }
   UpdatePrompts();
  }
  bool CanUse=>session&&session.HasStarted&&session.State==CityState.Play&&!PhotoMode.Active&&session.player;
  bool Animate=>Application.isPlaying&&playerAnimation&&playerAnimation.isActiveAndEnabled;
  static float HorizontalDistance(Vector3 a,Vector3 b)=>Vector2.Distance(new Vector2(a.x,a.z),new Vector2(b.x,b.z));
  bool PlayerNear(Transform target,float range)=>target&&session&&session.player&&Vector3.Distance(session.player.transform.position,target.position)<=range;
  bool CanHandle()
  {
   if(!VehicleParked){Tell("Park the Mule and step out before handling freight.");return false;}
   return true;
  }
  void Tell(string text){if(session)session.Notify(text,"Karaveen freight");}
  public void UseDispatch()
  {
   Bind();if(!CanUse||HandlingCargo||!PlayerNear(dispatch?dispatch.transform:transform,cargoHandlingRange))return;
   if(Progress.Paid){Tell("The first load is already paid. The Mule remains available to drive.");return;}
   if(Progress.TryAccept())
   {
    string cells=StarterCells();
    SyncVisuals();CargoChanged?.Invoke();
    if(voice)voice.BeginRun();
    Tell($"Load the three provision crates, drive to {destinationName}, and put them in the receiving area. {rewardCredits} credits on receipt. Stop and press H to recharge the Mule from a nano cell."+cells);
    session.Journal?.Track(MissionId);
   }
   else {string cells=StarterCells();RecoverRun();Tell(Objective+" The dispatch release post can stand the job down."+cells);}
  }
  string StarterCells()
  {
   const string receipt="karaveen:mule:starter_cells";
   if(session.HasFlag(receipt))return "";
   if(session.Shop.Grant("nano_cell",2,0,out var why)){session.SetFlag(receipt);return " Two dispatch nano cells added.";}
   return " "+why+" Make room for two dispatch nano cells and check dispatch again.";
  }
  public bool UseCrate(int index)
  {
   Bind();if(!CanUse||Progress==null||!Progress.Active||!KaraveenCargoProgress.Valid(index)||index>=crates.Length||!crates[index])return false;
   var crate=crates[index];
   if(!PlayerNear(crate.transform,cargoHandlingRange))return false;
   if(CarryingCrate){Tell("Finish placing the crate in your hands first.");return false;}
   if(Progress.Delivered(index))return false;
   bool fromVehicle=Progress.OnVehicle(index);
   if(fromVehicle&&(!VehicleAtReceiver||!CanHandle())){if(!VehicleAtReceiver)Tell("Take this load to Freight receiving before unloading.");return false;}
   if(!fromVehicle&&!CanHandle())return false;
   if(!playerCarrySocket){Tell("The freight carry point is unavailable. Use dispatch to recover the job.");return false;}
   if(Animate&&!session.player.Grounded){Tell("Put both feet on the ground before lifting the crate.");return false;}
   carriedIndex=index;carriedFromVehicle=fromVehicle;
   var combat=session.player.GetComponent<PlayerCombat>();if(combat)combat.HolsterForBench();
   if(Animate)
   {
    if(!playerAnimation.BeginPickup(crate,fromVehicle,()=>CargoChanged?.Invoke(),()=>{CargoChanged?.Invoke();Tell(Objective);}))
    {FinishCarry();SyncVisuals();Tell("The approach is blocked. Stand on the clear side of the crate and press E.");return false;}
    CargoChanged?.Invoke();Tell(Objective);return true;
   }
   Place(crate.transform,playerCarrySocket);
   crate.SetHandling(false,false);
   if(playerCarryPose)playerCarryPose.SetCrate(crate);
   CargoChanged?.Invoke();Tell(Objective);return true;
  }
  public void LoadCarried()
  {
   if(robotRescue&&robotRescue.InHands){robotRescue.LoadTray();return;}
   if(!CanUse||HandlingCargo||carriedIndex<0||carriedFromVehicle||!PlayerNear(loadingPoint?loadingPoint.transform:vehicleRoot,cargoHandlingRange)||!CanHandle())return;
   int index=carriedIndex;
   if(index>=cargoSockets.Length||!cargoSockets[index]){Tell("This cargo seat is unavailable. Dispatch can recover the crate.");return;}
   if(Animate)
   {
    if(!playerAnimation.BeginPlacement(crates[index],cargoSockets[index],true,()=>CommitLoad(index),()=>Tell(Objective)))
     Tell("Stand beside the open bed on clear ground and press E to load.");
    return;
   }
   CommitLoad(index);
  }
  void CommitLoad(int index)
  {
   if(!Progress.TryLoad(index))return;
   FinishCarry();SyncVisuals();CargoChanged?.Invoke();Tell(Objective);if(LoadedCount==3&&voice)voice.Say("loaded");
  }
  public void UseReceiver()
  {
   Bind();if(!CanUse||HandlingCargo||!PlayerNear(receiver?receiver.transform:receiverBay,receiver?receiver.range:cargoHandlingRange)||Progress==null)return;
   if(!Progress.Accepted){Tell("Take a provision load from Karaveen dispatch first.");return;}
   if(Progress.Paid){Tell("Three crates received and paid. Nothing else is owed on this run.");return;}
   if(CarryingCrate)
   {
    if(!carriedFromVehicle){Tell("Seat that crate on the Mule before making the freight run.");return;}
    if(!VehicleAtReceiver||!CanHandle()){if(!VehicleAtReceiver)Tell("Keep the Mule parked in the receiving bay until the load is signed off.");return;}
    int index=carriedIndex;
    if(index>=receiverSlots.Length||!receiverSlots[index]){Tell("The receiving slot is unavailable. Keep the crate or recover it at dispatch.");return;}
    if(Animate)
    {
     // Every valid point in the broad receiving area must allow the final walk
     // to its assigned pallet, including slots offset behind the area marker.
     float approachRange=receiver?receiver.range+HorizontalDistance(receiver.transform.position,receiverSlots[index].position):playerAnimation.assistanceRange;
     if(!playerAnimation.BeginPlacement(crates[index],receiverSlots[index],false,()=>CommitUnload(index),()=>Tell(Objective),approachRange))
      Tell("Stand in the clear receiving area and press E to put the crate down.");
     return;
    }
    CommitUnload(index);return;
   }
   if(Progress.ReadyToPay)TryPay();
   else Tell(Objective);
  }
  bool WithinHandoff(Transform target)=>target&&session&&session.player&&session.player.Grounded&&HorizontalDistance(session.player.transform.position,target.position)<=handoffReach;
  void CommitUnload(int index)
  {
   if(!Progress.TryUnload(index))return;
   FinishCarry();SyncVisuals();CargoChanged?.Invoke();if(Progress.ReadyToPay)TryPay();else Tell(Objective);
  }
  bool TryPay()
  {
   string failure=null;
   bool paid=Progress.TryPay(()=>session.Shop!=null&&session.Shop.Grant(null,0,rewardCredits,out failure));
   if(paid){SyncVisuals();session.Cue(CitySoundCue.Trade);Tell($"Three provision crates received. {rewardCredits} credits paid. The Mule is yours to keep working.");CargoChanged?.Invoke();if(voice)voice.Say("paid");}
   else if(Progress.ReadyToPay)Tell(failure??"The payment could not be recorded. Use receiving again to claim it.");
   return paid;
  }
  public void CancelRun()
  {
   Bind();if(!CanUse||HandlingCargo||!PlayerNear(cancelPost?cancelPost.transform:dispatch?dispatch.transform:transform,cargoHandlingRange)||Progress==null||!Progress.TryCancel())return;
   FinishCarry();SyncVisuals();CargoChanged?.Invoke();Tell("Freight stood down. Unpaid crates are back at dispatch; take the job again when ready.");if(voice)voice.Say("cancel");
  }
  /// Called before a vehicle reset or scene transition. Never erases loaded/delivered receipts or a payment.
  public void RecoverRun()
  {
   arrivalObserved=false;if(playerAnimation)playerAnimation.Cancel();if(robotRescue)robotRescue.Recover();FinishCarry();if(Progress!=null)SyncVisuals();CargoChanged?.Invoke();
  }
  public void AnnounceServiceRecovery(){if(voice)voice.Say("recover");}
  void FinishCarry(){carriedIndex=-1;carriedFromVehicle=false;if(playerAnimation)playerAnimation.SetHolding(null);if(playerCarryPose)playerCarryPose.SetCrate(null);}
  void SyncVisuals()
  {
   if(Progress==null)return;
   if(!Progress.Active&&carriedIndex>=0)FinishCarry();
   for(int i=0;i<crates.Length;i++)
   {
    var crate=crates[i];if(!crate||i>=3)continue;
    if(i==carriedIndex){crate.SetHandling(false,false);continue;}
    Transform seat=Progress.Delivered(i)?At(receiverSlots,i):Progress.OnVehicle(i)?At(cargoSockets,i):At(sourceSlots,i);
    if(seat)Place(crate.transform,seat);
    // Mission crates remain collidable scenery at rest; cargo colliders are deliberately off on the moving vehicle.
    crate.SetHandling(Progress.Active&&!Progress.Delivered(i),!Progress.OnVehicle(i));
   }
   signature=Progress.Signature;UpdatePrompts();
  }
  static Transform At(Transform[] seats,int i)=>seats!=null&&i>=0&&i<seats.Length?seats[i]:null;
  static void Place(Transform item,Transform seat)
  {
   var scale=item.lossyScale;item.SetParent(seat,false);item.localPosition=Vector3.zero;item.localRotation=Quaternion.identity;
   var parent=seat.lossyScale;item.localScale=new Vector3(scale.x/Mathf.Max(.0001f,Mathf.Abs(parent.x)),scale.y/Mathf.Max(.0001f,Mathf.Abs(parent.y)),scale.z/Mathf.Max(.0001f,Mathf.Abs(parent.z)));
  }
  void UpdatePrompts()
  {
   if(dispatch)dispatch.prompt=Progress!=null&&Progress.Paid?"E · Check freight receipt":Progress!=null&&Progress.Active?"E · Check or recover freight run":$"E · Take a freight run · {rewardCredits} credits";
   if(loadingPoint){bool rescue=robotRescue&&robotRescue.InHands&&!robotRescue.OnBed;loadingPoint.enabled=!HandlingCargo&&(rescue||Progress!=null&&Progress.Active&&carriedIndex>=0&&!carriedFromVehicle);loadingPoint.prompt=rescue?"E · Secure Pip in the truck bed":"E · Seat crate on the Mule";}
   if(receiver){receiver.enabled=Progress!=null&&Progress.Accepted;receiver.priority=CarryingCrate&&carriedFromVehicle||Progress!=null&&Progress.ReadyToPay?40:5;receiver.prompt=Progress!=null&&Progress.ReadyToPay?$"E · Log delivery · {rewardCredits} credits":CarryingCrate&&carriedFromVehicle?"E · Place crate on receiving pallet":"E · Check freight receiving";}
   if(cancelPost){cancelPost.enabled=Progress!=null&&Progress.Active;cancelPost.prompt="E · Stand down freight run";}
   foreach(var crate in crates)if(crate&&crate.interaction)
   {
    bool loaded=Progress!=null&&Progress.OnVehicle(crate.index);
    crate.interaction.prompt=loaded?"E · Lift crate for receiving":"E · Pick up provision crate";
    crate.interaction.enabled=Progress!=null&&Progress.Active&&!Progress.Delivered(crate.index)&&!CarryingCrate&&(!loaded||VehicleAtReceiver&&VehicleParked);
   }
  }
  public Mission BuildJournalMission()
  {
   Bind();if(Progress==null||!Progress.Accepted)return null;
   var m=new Mission{id=MissionId,title="A Load for Freight",giver="Karaveen dispatch",area="Karaveen arrival yard → "+destinationName,summary=$"Three provision crates are waiting at dispatch. Load the Mule, follow the north service lane and deliver to {destinationName}. Place cargo from anywhere in reach of the open bed or receiving area; the handler takes the final steps. Dispatch supplies two nano cells. Stop and press H to recharge.",objective=Objective,reward=$"{rewardCredits} credits",status=Progress.Paid?MissionStatus.Complete:MissionStatus.Active};
   m.steps.Add(new MissionStep{text="Take the freight run",done=Progress.Accepted});
   m.steps.Add(new MissionStep{text="Load three provision crates onto the Mule",done=Progress.AllLoaded});
   m.steps.Add(new MissionStep{text="Drive the Mule to Freight receiving",done=DeliveredCount>0||Progress.Paid});
   m.steps.Add(new MissionStep{text=$"Unload the receiving pallet · {DeliveredCount}/3",done=DeliveredCount==3});
   m.steps.Add(new MissionStep{text="Log the receipt and collect payment",done=Progress.Paid});
   var current=m.steps.FirstOrDefault(x=>!x.done);if(current!=null&&m.Active)current.current=true;
   if(m.Active)
   {
    if(CarryingCrate){m.target=carriedFromVehicle?(receiver?receiver.transform:receiverBay):(loadingPoint?loadingPoint.transform:vehicleRoot);m.targetLabel=carriedFromVehicle?"RECEIVING PALLET":"MULE LOADING RAIL";}
    else if(!Progress.AllLoaded){int i=Enumerable.Range(0,3).FirstOrDefault(x=>!Progress.LoadedEver(x));m.target=At(sourceSlots,i);m.targetLabel="PROVISION CRATE";}
    else{m.target=VehicleAtReceiver&&VehicleParked&&!Progress.ReadyToPay?vehicleRoot:receiver?receiver.transform:receiverBay;m.targetLabel=VehicleAtReceiver?"UNLOAD FREIGHT":"FREIGHT RECEIVING";}
   }
   return m;
  }
  object Point(WorldInteractable point)=>point?new{position=new[]{point.transform.position.x,point.transform.position.y,point.transform.position.z},point.prompt,interactive=point.enabled}:null;
  Vector3 Approach(Transform slot,Transform authored,int index,bool onVehicle)
  {
   if(authored)return authored.position;if(!slot)return Vector3.zero;
   Vector3 point=slot.position-slot.right*.70f;
   if(onVehicle&&vehicleRoot)
   {
    var local=vehicleRoot.InverseTransformPoint(slot.position);
    // Side handlers stand between the axles rather than planting a boot in the rear tyre.
    point=vehicleRoot.TransformPoint(Mathf.Abs(local.x)>.1f?new Vector3(Mathf.Sign(local.x)*1.10f,0,Mathf.Max(local.z,-.45f)):new Vector3(0,0,local.z-.80f));
   }
   var hits=Physics.RaycastAll(point+Vector3.up*3,Vector3.down,6,~(1<<8),QueryTriggerInteraction.Ignore);
   var floor=hits.Where(h=>h.collider&&h.normal.y>.7f&&(!vehicleRoot||!h.collider.transform.IsChildOf(vehicleRoot))&&!crates.Any(c=>c&&h.collider.transform.IsChildOf(c.transform))).OrderBy(h=>h.distance).FirstOrDefault();
   if(floor.collider)point.y=floor.point.y;else point.y=session&&session.player?session.player.transform.position.y:0;
   return point;
  }
  object Slots(Transform[] slots,Transform[] approaches,bool onVehicle)=>Enumerable.Range(0,3).Where(i=>At(slots,i)).Select(i=>new{index=i,position=new[]{slots[i].position.x,slots[i].position.y,slots[i].position.z},approachPosition=Vector(Approach(slots[i],At(approaches,i),i,onVehicle))}).ToArray();
  static float[] Vector(Vector3 point)=>new[]{point.x,point.y,point.z};
  public object NativeSnapshot()=>new{accepted=Progress?.Accepted??false,paid=Progress?.Paid??false,loadedCount=LoadedCount,deliveredCount=DeliveredCount,carriedIndex,objective=Objective,stage=Progress==null||!Progress.Accepted?"offer":Progress.Paid?"complete":Progress.ReadyToPay?"receipt":!Progress.AllLoaded?"loading":VehicleAtReceiver?"unloading":"driving",vehicleParked=VehicleParked,vehicleAtReceiver=VehicleAtReceiver,loadedMassKg=LoadedMassKg,
   handlingCargo=HandlingCargo,animation=playerAnimation?playerAnimation.NativeSnapshot():null,voice=voice?voice.NativeSnapshot():null,
   dispatch=Point(dispatch),loadingPoint=Point(loadingPoint),receiver=Point(receiver),cancelPost=Point(cancelPost),sourceSlots=Slots(sourceSlots,sourceApproaches,false),cargoSockets=Slots(cargoSockets,cargoApproaches,true),receiverSlots=Slots(receiverSlots,receiverApproaches,false),
   crates=crates.Where(c=>c).Select(c=>new{c.index,position=new[]{c.transform.position.x,c.transform.position.y,c.transform.position.z},onVehicle=Progress!=null&&Progress.OnVehicle(c.index)&&carriedIndex!=c.index,attachedToVehicle=c.transform.IsChildOf(vehicleRoot),delivered=Progress!=null&&Progress.Delivered(c.index),interactive=c.interaction&&c.interaction.enabled}).ToArray()};
 }
}
