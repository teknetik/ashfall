using UnityEngine;
namespace AthenHill
{
 /// The proof post at the Warden range (22 Nov 2026, armour phase 3; art/armour_crafting_20261122/phase3/DESIGN.md section 3).
 /// While the current order is a ProveItem order at its Prove stage, the post shows the made item and every hit from the
 /// firing line counts: FieldOrders judges the hits against the quality the item was made at. The post never falls.
 /// The item stays with the player; the post shows a copy (`shown`).
 [RequireComponent(typeof(Health))]
 public class ProofPost:MonoBehaviour
 {
  public FieldOrders orders;
  public CraftingSession crafting;
  [Tooltip("Where hits count from: the order's firing line around this colonist.")]public PlayerCombat player;
  [Tooltip("The made item on the post (a static copy of the worn model), shown while the proof is due.")]public GameObject shown;
  public string itemId="field_vest",slot="armour_chest";
  Health health;
  public int Hits {get;private set;}
  public ProofVerdict Last {get;private set;}
  void Awake(){health=GetComponent<Health>();health.max=Mathf.Max(health.max,100000);}
  void OnEnable(){if(!health)health=GetComponent<Health>();health.Damaged+=OnHit;}
  void OnDisable(){if(health)health.Damaged-=OnHit;}
  public bool Live=>orders&&orders.Ready&&orders.Stage==OrderStage.Prove&&orders.Progress.Current!=null&&orders.Progress.Current.targetItemId==itemId;
  void Update(){bool on=Live;if(shown&&shown.activeSelf!=on)shown.SetActive(on);}
  void OnHit(float amount,Vector3 point)
  {
   health.Heal(amount);
   if(!Live)return;
   if(player&&!FieldOrderProgress.AtFiringLine(orders.Progress.Current,player.transform.position))return;
   Hits++;Last=orders.NoteProofHit(QualityOf(crafting?crafting.Model:null,crafting&&crafting.Session?crafting.Session.Character:null,itemId,slot));
  }
  /// The quality of the item: the worn piece's when it is worn, else the best carried unit's.
  public static CraftQuality QualityOf(CraftingModel model,CharacterModel character,string itemId,string slot)
  {
   if(character!=null&&!string.IsNullOrEmpty(slot)&&character.Equipped(slot)==itemId)return character.EquippedQuality(slot);
   return model!=null?model.BestCarried(itemId):CraftQuality.Standard;
  }
 }
}
