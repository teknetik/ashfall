using UnityEngine;
namespace AthenHill
{
 /// An authored, unscaled carry socket follows the visual heading without inheriting animation bone scale or sway.
 [DefaultExecutionOrder(550)]
 public sealed class CargoCarrySocket:MonoBehaviour
 {
  public Transform owner,heading;
  public Vector3 offset=new Vector3(0,.80f,.58f);
  void LateUpdate()
  {
   if(!owner)return;
   var forward=Vector3.ProjectOnPlane(heading?heading.forward:owner.forward,Vector3.up);
   if(forward.sqrMagnitude<.0001f)forward=Vector3.forward;
   var rotation=Quaternion.LookRotation(forward,Vector3.up);
   transform.SetPositionAndRotation(owner.position+rotation*offset,rotation);
  }
 }
}
