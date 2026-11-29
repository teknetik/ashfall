from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent
src=ROOT.parent.parent.parent/'unity/AthenHill/Assets/AthenHill/Scripts/KaraveenVehicles/YardMuleDriverPose.cs'
original=src.read_text();s=original
def replace(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b)
replace('  public AnimationClip enterClip,seatedClip,exitClip;', '  public AnimationClip enterClip,seatedClip,exitClip;\n  public AnimationClip rightExitClip;')
replace('   var clip=exiting?exitClip:blend<.999f?enterClip:seatedClip;', '   var clip=exiting?(vehicle.haulerMechanisms&&vehicle.haulerMechanisms.ExitingRight&&rightExitClip?rightExitClip:exitClip):blend<.999f?enterClip:seatedClip;')
replace('  public void BeginExit(Vector3 feet,Quaternion facing)', '''  public void SettleImmediately(YardMuleVehicle owner,PlayerMotor who)
  {
   vehicle=owner;player=who;Bind();active=true;exiting=false;clock=transitionSeconds;blend=1;
   if(player&&vehicle&&vehicle.seatHip)
   {
    player.transform.SetPositionAndRotation(SeatedRootPosition,vehicle.seatHip.rotation);
    if(player.visual)player.visual.rotation=vehicle.seatHip.rotation;
    RestoreBones();Pose(1);
   }
  }
  public void BeginExit(Vector3 feet,Quaternion facing)''')
replace('   clock+=Time.deltaTime;','   bool waitingForDoor=vehicle.haulerMechanisms&&!vehicle.haulerMechanisms.DoorReadyForPose(exiting);\n   if(!waitingForDoor||!IsTransitioning)clock+=Time.deltaTime;')
replace('   var p=Vector3.Lerp(startFeet,destination,eased);',
 '   bool boardingPath=vehicle.haulerMechanisms&&vehicle.haulerMechanisms.HasBoardingPath;\n   var p=boardingPath?vehicle.haulerMechanisms.BoardingPosition(t,startFeet,destination,exiting):Vector3.Lerp(startFeet,destination,eased);')
replace('   if(!vehicle.session||!vehicle.session.reducedMotion)p+=vehicle.transform.up*(Mathf.Sin(t*Mathf.PI)*.12f);',
 '   if(!boardingPath&&(!vehicle.session||!vehicle.session.reducedMotion))p+=vehicle.transform.up*(Mathf.Sin(t*Mathf.PI)*.12f);')
(ROOT/'YardMuleDriverPose.cs').write_text(s)
(ROOT/'driver-stage.json').write_text(json.dumps({'baseSha256':hashlib.sha256(original.encode()).hexdigest(),'candidateSha256':hashlib.sha256(s.encode()).hexdigest(),'status':'staged outside Assets; source/clip/contact/native checks pending; Mule empty-path behavior preserved'},indent=2))
print('Staged optional hauler boarding path outside Assets.')
