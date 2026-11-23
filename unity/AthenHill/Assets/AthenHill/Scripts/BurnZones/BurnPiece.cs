using System.Collections;
using UnityEngine;
namespace AthenHill
{
 /// A loose piece of burn-zone salvage: it tumbles, settles, and is lifted with E at its real weight. What does not fit
 /// the pack stays where it lies.
 [RequireComponent(typeof(WorldInteractable))]
 public class BurnPiece:MonoBehaviour
 {
  public Rigidbody body;
  public Collider shape;
  [Min(.2f)]public float settleSeconds=1.6f;
  public string ItemId {get;private set;}
  BurnZone zone;BurnSalvage owner;string id;
  WorldInteractable interaction;
  void OnEnable(){interaction=GetComponent<WorldInteractable>();interaction.Used+=Lift;}
  void OnDisable(){if(interaction)interaction.Used-=Lift;}
  public void Release(BurnZone inZone,BurnSalvage from,string pieceId,string item,Vector3 velocity)
  {
   zone=inZone;owner=from;id=pieceId;ItemId=item;
   var spec=zone.Session&&zone.Session.Shop!=null?zone.Session.Shop.Spec(item):null;
   interaction.prompt=spec!=null?$"E · Lift {spec.name} ({spec.weightKg:0.##} kg)":"E · Lift";
   if(body)
   {
    if(spec!=null)body.mass=Mathf.Max(1,spec.weightKg);
    body.linearVelocity=velocity;body.angularVelocity=Random.insideUnitSphere*3;
   }
   if(shape&&zone.PlayerCollider)Physics.IgnoreCollision(shape,zone.PlayerCollider);
   StartCoroutine(Settle(transform.position));
  }
  IEnumerator Settle(Vector3 from)
  {
   yield return new WaitForSeconds(settleSeconds);
   for(float t=0;body&&body.linearVelocity.sqrMagnitude>.04f&&t<2;t+=Time.deltaTime)yield return null;
   if(body){body.linearVelocity=Vector3.zero;body.angularVelocity=Vector3.zero;body.isKinematic=true;}
   if(shape)shape.enabled=false; // it never blocks a path, a shot or the camera
   if(transform.position.y<from.y-6)transform.position=from;
  }
  void Lift()
  {
   if(!zone||!zone.Session||zone.Session.Shop==null||!zone.Crafting)return;
   var stack=new[]{new System.Collections.Generic.KeyValuePair<string,int>(ItemId,1)};
   if(!zone.Session.Shop.CanApply(stack,0,out var reason))
   {
    var spec=zone.Session.Shop.Spec(ItemId);string name=spec!=null?spec.name:ItemId;
    zone.Session.Notify(reason=="stack_full"?$"You cannot strap on another {name} (limit {spec?.maxStack})."
     :$"The {name} ({spec?.weightKg:0.##} kg) will not fit. Drop the idea, or bank what you carry first. {(reason.Contains(" ")?reason:"")}","Field Pack");
    zone.Session.Cue(CitySoundCue.Unavailable);
    return;
   }
   var picked=zone.Crafting.Collect(new SalvageContents(new[]{new ItemStack(ItemId,1)}),owner?owner.title:null,transform.position);
   if(picked.taken.Count==0)return;
   if(zone.Expedition)zone.Expedition.MarkTaken(id);
   zone.Lifted();
   gameObject.SetActive(false);Destroy(gameObject);
  }
 }
}
