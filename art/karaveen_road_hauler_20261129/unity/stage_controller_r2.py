"""Add explicit hauler mechanisms/queries to the staged controller only."""
from pathlib import Path
import runpy,json,hashlib
ROOT=Path(__file__).resolve().parent
runpy.run_path(str(ROOT/'stage_controller.py'),run_name='__main__')
p=ROOT/'YardMuleVehicle.cs';s=p.read_text()
def replace(a,b,count=1):
 global s
 if s.count(a)!=count:raise RuntimeError((a[:100],s.count(a),count))
 s=s.replace(a,b)
replace('  public bool RequireAllWheelSupport=>!IsPrimary;', '''  public bool RequireAllWheelSupport=>!IsPrimary;
  public RoadHaulerMechanisms haulerMechanisms;
  public bool allowRearDismount=true;
  public float[] underbodyXs={-.38f,.38f},underbodyZs={-.85f,0,.85f};
  public float underbodyProbeY=.39f;
  public Vector3 snapshotBodyHalfSize=new Vector3(.64f,.62f,1.57f);
  string ShortName=>IsPrimary?"Mule":displayName;
  KaraveenCargoMission handlingMission;
  KaraveenCargoMission HandlingMission=>mission?mission:handlingMission?handlingMission:(handlingMission=FindAnyObjectByType<KaraveenCargoMission>());
  public bool CargoHandlingBlocked=>HandlingMission&&(HandlingMission.CarryingCrate||HandlingMission.HandlingCargo);''')
replace('  bool PlayInput=>', '  int BodyObstacleMask=>IsPrimary?(int)groundMask:~0;\n  bool PlayInput=>')
replace('  public static YardMuleVehicle ById(string id)=>Instances.FirstOrDefault(v=>v.vehicleId==id);', '''  public static YardMuleVehicle ById(string id)
  {
   if(string.IsNullOrWhiteSpace(id))return null;
   var matches=Instances.Where(v=>v.vehicleId==id).Take(2).ToArray();return matches.Length==1?matches[0]:null;
  }''')
replace('[Range(10,120)]public float steeringWheelDegrees=65;', '[Range(10,240)]public float steeringWheelDegrees=65;')
replace('bool CargoBlocksEntry=>mission&&(mission.CarryingCrate||mission.HandlingCargo);','bool CargoBlocksEntry=>HandlingMission&&(HandlingMission.CarryingCrate||HandlingMission.HandlingCargo);')
replace('   if(!mission)mission=GetComponent<KaraveenCargoMission>();','   if(!mission)mission=GetComponent<KaraveenCargoMission>();\n   if(!haulerMechanisms)haulerMechanisms=GetComponent<RoadHaulerMechanisms>();')
replace('bool mayDrive=IsOccupied&&!exitPending&&(!driverPose||!driverPose.IsTransitioning)&&PlayInput;',
 'bool mayDrive=IsOccupied&&!exitPending&&(!driverPose||!driverPose.IsTransitioning)&&(!haulerMechanisms||haulerMechanisms.ReadyToDrive)&&PlayInput;')
replace('float torque=throttle*motorTorque*(motorUpgraded?1.15f:1)*(.55f+.45f*condition/100);',
 'float torque=throttle*motorTorque*(motorUpgraded?1.15f:1)*(.55f+.45f*condition/100);\n   int drivenWheelCount=0;foreach(var binding in wheels)if(binding!=null&&binding.collider)drivenWheelCount++;')
replace('torque/Mathf.Max(1,wheels.Count(binding=>binding!=null&&binding.collider))','torque/Mathf.Max(1,drivenWheelCount)')
replace('    AnimateMechanism(w,p);','    if(!haulerMechanisms)AnimateMechanism(w,p);')
replace('   var combat=player.GetComponent<PlayerCombat>();if(combat)combat.HolsterForBench();',
 '''   if(haulerMechanisms&&!haulerMechanisms.CanOpenDoor(false,out var doorReason)){session.Notify(doorReason,displayName);return Reject("cab_door_obstructed");}
   if(haulerMechanisms)haulerMechanisms.PrepareBoarding();
   var combat=player.GetComponent<PlayerCombat>();if(combat)combat.HolsterForBench();''')
replace('   exitPending=true;',
 '   if(haulerMechanisms&&!haulerMechanisms.PrepareExit(feet,out var doorReason)){session?.Notify(doorReason,displayName);return false;}\n   exitPending=true;')
a='var choices=new[]{leftExit?leftExit.position:transform.TransformPoint(fallbackLeftExit),rightExit?rightExit.position:transform.TransformPoint(fallbackRightExit),transform.TransformPoint(fallbackRearExit)};'
b='var choices=allowRearDismount?new[]{leftExit?leftExit.position:transform.TransformPoint(fallbackLeftExit),rightExit?rightExit.position:transform.TransformPoint(fallbackRightExit),transform.TransformPoint(fallbackRearExit)}:new[]{leftExit?leftExit.position:transform.TransformPoint(fallbackLeftExit),rightExit?rightExit.position:transform.TransformPoint(fallbackRightExit)};'
replace(a,b)
replace('   foreach(var p in choices)\n   {','   foreach(var p in choices)\n   {\n    if(haulerMechanisms&&!haulerMechanisms.CanOpenDoor(transform.InverseTransformPoint(p).x>0,out _))continue;')
replace('   Bind();if(mission)mission.RecoverRun();', '''   Bind();
   if(!IsPrimary)
   {
    if(!DepotClear()){session?.Notify("The Road Hauler bay is obstructed or unsupported. Clear it before recovery.",displayName);return;}
    bool occupied=IsOccupied;SetPose(DepotPosition,DepotRotation);condition=Mathf.Clamp(condition,0,100);
    if(occupied)
    {
     if(TryGetSafeExit(out var feet)){if(player)player.transform.position=feet;CompleteExit(false);}
     else{if(driverPose&&player)driverPose.SettleImmediately(this,player);session?.Notify("Hauler recovered. Wait for a clear side before stepping out.",displayName);}
    }
    Changed?.Invoke();return;
   }
   if(mission)mission.RecoverRun();''')
replace('  void SetPose(Vector3 p,Quaternion r)', '''  bool DepotClear()
  {
   bool blocked=Physics.OverlapBox(DepotPosition+DepotRotation*bodyQueryCentre,bodyQueryHalfSize,DepotRotation,BodyObstacleMask,QueryTriggerInteraction.Ignore).Any(c=>!Self(c)&&(!player||!c.transform.IsChildOf(player.transform)));
   return !blocked&&SupportedWheelsAt(DepotPosition,DepotRotation);
  }
  public bool TryRecover(out string message)
  {
   Bind();if(!IsPrimary&&!DepotClear()){message="The Road Hauler bay is obstructed or unsupported. Clear it before recovery.";return false;}
   ResetToDepot();message=IsPrimary?"Mule recovered to dispatch. Loaded freight and completed receipts are retained.":"Road Hauler recovered to its bay.";return true;
  }
  void SetPose(Vector3 p,Quaternion r)''')
replace('if(mission&&mission.CarryingCrate){why="Place the crate before servicing the Mule.";return false;}',
 'if(CargoBlocksEntry){why=$"Place the crate before servicing the {ShortName}.";return false;}')
replace('foreach(float x in new[]{-.38f,.38f})foreach(float z in new[]{-.85f,0,.85f})','foreach(float x in underbodyXs)foreach(float z in underbodyZs)')
replace('new Vector3(x,.39f,z)','new Vector3(x,underbodyProbeY,z)')
replace('transform.TransformPoint(new Vector3(0,1.05f,0)),new Vector3(.64f,.62f,1.57f)','transform.TransformPoint(bodyQueryCentre),snapshotBodyHalfSize')
replace('return new{position=new[]{transform.position.x,transform.position.y,transform.position.z},forward=',
 'return new{id=vehicleId,displayName,mechanisms=haulerMechanisms?haulerMechanisms.NativeSnapshot():null,position=new[]{transform.position.x,transform.position.y,transform.position.z},forward=')
replace('carryingCrate=mission&&mission.CarryingCrate,handlingCargo=mission&&mission.HandlingCargo','carryingCrate=HandlingMission&&HandlingMission.CarryingCrate,handlingCargo=HandlingMission&&HandlingMission.HandlingCargo')
replace('Physics.OverlapBox(candidate+facing*bodyQueryCentre,bodyQueryHalfSize,facing,groundMask,QueryTriggerInteraction.Ignore)', 'Physics.OverlapBox(candidate+facing*bodyQueryCentre,bodyQueryHalfSize,facing,BodyObstacleMask,QueryTriggerInteraction.Ignore)')
replace('   SetPose(p,r);\n  }\n  bool CanService', '''   if(!IsPrimary&&(p-DepotPosition).sqrMagnitude<.0001f&&!DepotClear())
   {session?.Notify("The Road Hauler bay is occupied. Its current position is retained until space is clear.",displayName);return;}
   SetPose(p,r);
  }
  bool CanService''')
# Keep the original Mule's words with ShortName=Mule, while naming the new truck correctly.
for a,b in [
 ('"Place the crate before climbing into the Mule.","Yard Mule"','$"Place the crate before climbing into the {ShortName}.",displayName'),
 ('"Stop the Mule and apply the brake before stepping out.","Yard Mule"','$"Stop the {ShortName} and apply the brake before stepping out.",displayName'),
 ('"Both sides are obstructed. Move the Mule to clear, supported ground.","Yard Mule"','$"Both sides are obstructed. Move the {ShortName} to clear, supported ground.",displayName'),
 ('"Park the Mule and step out first."','$"Park the {ShortName} and step out first."'),
 ('"Mule service is unavailable right now."','$"{ShortName} service is unavailable right now."'),
 ('"The Mule needs no repairs."','$"The {ShortName} needs no repairs."'),
 ('"Mule repaired. Three scrap coils used."','$"{ShortName} repaired. Three scrap coils used."')]:replace(a,b)
p.write_text(s)
record=json.loads((ROOT/'controller-stage.json').read_text());record.update(candidateSha256=hashlib.sha256(s.encode()).hexdigest(),status='R2 candidate staged outside Assets; compile/tests/native checks pending',remaining=['Actual source R2/GLB validation','Exact current scene placement, all6tyres/fullbody/door/actor graph survey','Real hero wrist/sole/contact and boarding animation authoring/review','Native6wheel driving/save/modal/service/recovery regression','Protected source/package audit and full asset build/promotion'])
(ROOT/'controller-stage.json').write_text(json.dumps(record,indent=2))
print('Staged R2 controller outside Assets; not applied or recompiled.')
