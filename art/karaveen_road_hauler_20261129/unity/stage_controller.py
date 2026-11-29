"""Prepare a reviewable controller candidate OUTSIDE Assets. Never applies it.
Reread and reconcile the actual source after the population handoff before install.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent.parent
src=REPO/'unity/AthenHill/Assets/AthenHill/Scripts/KaraveenVehicles/YardMuleVehicle.cs'
original=src.read_text();s=original
def replace(a,b,count=1):
 global s
 actual=s.count(a)
 if actual!=count:raise RuntimeError(f'Expected {count} matches, found {actual}: {a[:90]}')
 s=s.replace(a,b)
replace('/// A bounded four-wheel freight tug. Scene anchors and colliders are authored by the installer, never rebuilt here.',
 '/// Authored Karaveen vehicle controller. Original Mule defaults remain compatible; hauler binds six wheels explicitly.')
replace('  public static YardMuleVehicle Current {get;private set;}', '''  // Current is deliberately the original mission Mule. Occupied driving is independent.
  static readonly List<YardMuleVehicle> registered=new List<YardMuleVehicle>();
  public static YardMuleVehicle[] Instances=>registered.Where(v=>v&&v.isActiveAndEnabled).ToArray();
  public static YardMuleVehicle ById(string id)=>Instances.FirstOrDefault(v=>v.vehicleId==id);
  public static YardMuleVehicle Current {get;private set;}
  public string vehicleId="yard_mule",displayName="Yard Mule";
  public bool IsPrimary=>vehicleId=="yard_mule";
  [Min(.1f)]public float axleReference=2.04f,halfTrack=.69f;
  public float drivingCameraBoom=5.5f,drivingCameraMaximum=8,drivingCameraFocusHeight=1.2f,drivingCameraMinimum=2.8f;
  public Transform steeringVisualOverride;
  public Vector3 steeringVehicleAxis=new Vector3(0,.940376f,-.340136f);
  public Vector3 savedEnvelopeCentre=new Vector3(80,1,32.5f),savedEnvelopeSize=new Vector3(40,4,65);
  public Vector3 bodyQueryCentre=new Vector3(0,1.05f,0),bodyQueryHalfSize=new Vector3(.66f,.62f,1.59f);
  public Vector3 fallbackLeftExit=new Vector3(-1.65f,0,0),fallbackRightExit=new Vector3(1.65f,0,0),fallbackRearExit=new Vector3(0,0,-2.6f);
  public bool RequireAllWheelSupport=>!IsPrimary;''')
replace('void OnEnable(){Bind();if(entry)entry.Used+=EnterAction;RefreshEntryAvailability();Current=this;}',
 'void OnEnable(){Bind();if(entry)entry.Used+=EnterAction;RefreshEntryAvailability();registered.RemoveAll(v=>!v);if(!registered.Contains(this))registered.Add(this);if(IsPrimary)Current=this;}')
replace('if(Current==this)Current=null;}', 'if(Current==this)Current=null;registered.Remove(this);}')
replace('string[] keys={"FL","FR","RL","RR"};','string[] keys=wheels.Length==6?new[]{"FL","FR","ML","MR","RL","RR"}:new[]{"FL","FR","RL","RR"};')
replace('Mathf.Min(4,wheels.Length)','wheels.Length',3)
replace('steeringVisual=Named("EXPORT_YM_steering_input");','steeringVisual=steeringVisualOverride?steeringVisualOverride:Named("EXPORT_YM_steering_input");')
replace('new Vector3(0,.940376f,-.340136f)','steeringVehicleAxis',count=1) if False else None
replace('transform.TransformDirection(new Vector3(0,.940376f,-.340136f))','transform.TransformDirection(steeringVehicleAxis)')
replace('Mathf.Max(2.8f,follow.boom)','Mathf.Max(drivingCameraMinimum,follow.boom)')
replace('i<2?AckermannDegrees(centre,i==0?-1:1):0','i<2?SteeringDegrees(centre,i==0?-1:1):0')
replace('w.collider.motorTorque=torque*.25f;','w.collider.motorTorque=torque/Mathf.Max(1,wheels.Count(binding=>binding!=null&&binding.collider));')
replace('AntiRoll(0,1);AntiRoll(2,3);','for(int axle=0;axle+1<wheels.Length;axle+=2)AntiRoll(axle,axle+1);')
replace('  void AntiRoll(int a,int b)', '''  public float SteeringDegrees(float centreRadians,int side)
  {return Mathf.Atan(Mathf.Tan(centreRadians)/(1-side*halfTrack/Mathf.Max(.1f,axleReference)*Mathf.Tan(centreRadians)))*Mathf.Rad2Deg;}
  void AntiRoll(int a,int b)''')
replace('follow.targetHeight=1.2f;follow.firstPersonHeight=1.2f;follow.boom=5.5f;follow.maxBoom=8;',
 'follow.targetHeight=drivingCameraFocusHeight;follow.firstPersonHeight=drivingCameraFocusHeight;follow.boom=drivingCameraBoom;follow.maxBoom=drivingCameraMaximum;')
replace('transform.TransformPoint(new Vector3(-1.65f,0,0))','transform.TransformPoint(fallbackLeftExit)')
replace('transform.TransformPoint(new Vector3(1.65f,0,0))','transform.TransformPoint(fallbackRightExit)')
replace('transform.TransformPoint(new Vector3(0,0,-2.6f))','transform.TransformPoint(fallbackRearExit)')
replace('if(ValidSavedPose(state))','if(ValidPoseForThisVehicle(state))')
replace('candidate+facing*new Vector3(0,1.05f,0),new Vector3(.66f,.62f,1.59f)','candidate+facing*bodyQueryCentre,bodyQueryHalfSize')
replace('if(!blocked){p=candidate;r=facing;}','if(!blocked&&(!RequireAllWheelSupport||SupportedWheelsAt(candidate,facing))){p=candidate;r=facing;}')
replace('  public YardMuleState Capture()=>', '''  public bool ValidPoseForThisVehicle(YardMuleState state)=>IsPrimary?ValidSavedPose(state):state!=null&&state.version==1&&Finite(state.position)&&ClockMath.Finite(state.yaw)&&new Bounds(savedEnvelopeCentre,savedEnvelopeSize).Contains(state.position);
  bool SupportedWheelsAt(Vector3 position,Quaternion rotation)
  {
   if(wheels.Length<6)return false;
   foreach(var binding in wheels)
   {
    if(binding==null||!binding.collider)return false;
    var local=transform.InverseTransformPoint(binding.collider.transform.TransformPoint(binding.collider.center));
    var sample=position+rotation*new Vector3(local.x,0,local.z);
    var hits=Physics.RaycastAll(sample+Vector3.up*2,Vector3.down,4,groundMask,QueryTriggerInteraction.Ignore).Where(h=>!Self(h.collider)&&(!player||!h.transform.IsChildOf(player.transform))).OrderBy(h=>h.distance).ToArray();
    if(hits.Length==0||hits[0].normal.y<.85f||Mathf.Abs(hits[0].point.y-position.y)>.30f)return false;
   }
   return true;
  }
  public YardMuleState Capture()=>''')
# Presentation changes are intentionally parameterized while economics/mission rules stay unchanged.
replace('if(entry)entry.prompt=Condition<25?"E · Drive Yard Mule · worn power train":"E · Drive Yard Mule";',
 'if(entry)entry.prompt=Condition<25?$"E · Drive {displayName} · worn power train":$"E · Drive {displayName}";')
(ROOT/'YardMuleVehicle.cs').write_text(s)
(ROOT/'controller-stage.json').write_text(json.dumps({'source':str(src),'baseSha256':hashlib.sha256(original.encode()).hexdigest(),'candidateSha256':hashlib.sha256(s.encode()).hexdigest(),'status':'staged outside Assets; compile/logic/native tests pending; requires source handoff and reconciliation','remaining':['Hauler-specific mechanism visual driver','Per-vehicle save field/subscriptions/restore','Cab door/service/camera/driver animation adaptation','Per-vehicle diagnostics envelope','Replace remaining Mule-only messages for hauler','Exact new scene placement/route/graph verification']},indent=2))
print('Prepared candidate outside Assets; not applied or compiled.')
