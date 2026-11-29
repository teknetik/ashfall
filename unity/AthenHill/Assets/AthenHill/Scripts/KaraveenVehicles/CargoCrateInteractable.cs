using UnityEngine;
namespace AthenHill
{
 /// A mission crate is a physical world object, not a stack silently added to the player's inventory.
 [DisallowMultipleComponent]
 public sealed class CargoCrateInteractable:MonoBehaviour
 {
  public KaraveenCargoMission mission;
  [Range(0,2)]public int index;
  public WorldInteractable interaction;
  public Transform leftGrip,rightGrip;
  [Min(0)]public float kilograms=18;
  [Min(.2f)]public float halfWidth=.27f;
  [Min(0)]public float gripHeight=.26f;
  [Tooltip("Contact on the front portion of each side face, relative to the actor's facing frame.")]public float gripForwardOffset=-.14f;
  public bool Delivered=>mission&&mission.Progress!=null&&mission.Progress.Delivered(index);
  Collider[] colliders;Rigidbody body;
  void Awake(){colliders=GetComponentsInChildren<Collider>(true);body=GetComponent<Rigidbody>();if(!interaction)interaction=GetComponent<WorldInteractable>();}
  void OnEnable(){if(!interaction)interaction=GetComponent<WorldInteractable>();if(interaction)interaction.Used+=Use;}
  void OnDisable(){if(interaction)interaction.Used-=Use;}
  void Use(){if(mission)mission.UseCrate(index);}
  public void SetHandling(bool interactive,bool collision)
  {
   if(interaction){interaction.enabled=interactive;interaction.priority=30;}
   if(colliders==null)colliders=GetComponentsInChildren<Collider>(true);
   foreach(var c in colliders)if(c)c.enabled=collision;
   if(!body)body=GetComponent<Rigidbody>();
   if(body){body.isKinematic=true;body.useGravity=false;}
  }
 }
}
