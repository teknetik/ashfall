using UnityEngine;
namespace AthenHill
{
 /// A thing to salvage in a burn zone. First E inspects it. Then E is held: the part strains and shifts, and pieces come
 /// loose one after another, drop, and are lifted one at a time (BurnPiece). A locker rolls a loot table instead and
 /// opens only while its pocket is quiet.
 [RequireComponent(typeof(WorldInteractable))]
 public class BurnSalvage:MonoBehaviour
 {
  public string id,title,verb="Pry";
  [Tooltip("The item each loose piece becomes. Empty for a locker (Loot Table).")]
  public string pieceItem;
  public string lootTable;
  [Min(1)]public int count=1;
  [Min(.2f)]public float seconds=2,noise=15;
  [Min(1)]public float cancelDistance=3;
  [TextArea]public string read;
  public bool requiresClear;
  [Header("Presentation")]
  public Transform work;
  public GameObject body,spent;
  public BurnPiece piecePrefab;
  public Vector3 workSwing=new Vector3(14,0,0);
  public ParticleSystem workFx;
  public AudioSource source;
  public AudioClip[] workClips=new AudioClip[0];
  public AudioClip dropClip;

  public bool Inspected {get;private set;}
  public float Progress {get;private set;}
  public bool Holding {get;private set;}
  /// The salvage being worked (the HUD's bar), or null.
  public static BurnSalvage Current {get;private set;}
  public static bool Working=>Current&&Current.Holding;

  BurnZone zone;
  WorldInteractable interaction;
  Quaternion rest;Vector3 restPosition;bool posed;
  int released;float nextSound,nextNoise,hitUntil;
  BurnPiece[] pieces=new BurnPiece[0];

  string PieceId(int i)=>id+"#"+i;
  int TakenCount
  {
   get
   {
    var e=zone?zone.Expedition:null;if(!e)return 0;
    if(string.IsNullOrEmpty(pieceItem))return e.Taken(PieceId(0))?1:0;
    int n=0;for(int i=0;i<count;i++)if(e.Taken(PieceId(i)))n++;
    return n;
   }
  }
  int Steps=>string.IsNullOrEmpty(pieceItem)?1:count;
  public int Loose{get{int n=0;foreach(var p in pieces)if(p)n++;return n;}}
  public bool Finished=>released>=Steps;

  void OnEnable(){interaction=GetComponent<WorldInteractable>();interaction.Used+=Use;}
  void OnDisable(){if(interaction)interaction.Used-=Use;Let();}

  public void Begin(BurnZone owner)
  {
   zone=owner;
   if(baseRange<=0&&interaction)baseRange=interaction.range;
   if(work&&!posed){rest=work.localRotation;restPosition=work.localPosition;posed=true;}
   ResetState();
  }
  /// New sortie or loaded save. Taken pieces stay taken; anything loose on the ground goes back on the part.
  public void ResetState()
  {
   if(!zone)return;
   Let();
   foreach(var p in pieces)if(p){p.gameObject.SetActive(false);Destroy(p.gameObject);}
   pieces=new BurnPiece[Steps];
   released=TakenCount;
   Progress=released/(float)Steps;
   Inspected=false;
   Pose();Refresh();
  }
  void Use()
  {
   if(!zone||!zone.Session||Finished)return;
   if(!Inspected){Inspected=true;zone.Inspect(this);Refresh();return;}
   if(requiresClear&&!zone.Quiet){zone.Session.Notify($"{title}: too loud to force while {zone.title} is awake. Quiet it first.","Outer Berms");return;}
   if(Current&&Current!=this)Current.Let();
   Current=this;Holding=true;nextSound=nextNoise=0;
  }
  public void Tick(float now,float dt,Vector3 feet)
  {
   if(!Holding)return;
   if(!zone.Session||zone.Session.State!=CityState.Play||!zone.Input||!zone.Input.Held("Interact")||!zone.PlayerAlive
      ||(feet-transform.position).sqrMagnitude>cancelDistance*cancelDistance||now<hitUntil){Let();return;}
   Progress=Mathf.Min(1,Progress+dt/seconds);
   if(now>=nextSound)
   {
    nextSound=now+.55f;
    if(source&&workClips.Length>0)source.PlayOneShot(workClips[Random.Range(0,workClips.Length)],.8f);
    if(workFx&&!zone.Reduced)workFx.Play();
   }
   if(now>=nextNoise){nextNoise=now+.5f;zone.AddNoise(noise*zone.Rules.noiseWork*.5f/seconds);zone.Disturb(transform.position);}
   Pose(zone.Reduced?0:Mathf.Sin(now*47));
   while(released<Steps&&Progress>=(released+1f)/Steps-.0001f)Release();
   if(Finished){Let();Refresh();}
  }
  public void Interrupted(){if(Holding)hitUntil=zone.Clock+.4f;}
  /// Death, or the player has gone: the work stops.
  public void Stop(){Let();}
  public BurnZone Zone=>zone;
  void Let()
  {
   if(Current==this)Current=null;
   if(!Holding)return;
   Holding=false;Pose();Refresh();
  }
  void Release()
  {
   int slot=released++;
   var e=zone.Expedition;
   if(string.IsNullOrEmpty(pieceItem))
   {
    if(e)e.MarkTaken(PieceId(0));
    if(zone.Crafting&&!string.IsNullOrEmpty(lootTable))zone.Crafting.SearchHeap(lootTable,transform.position,zone.transform,title);
    return;
   }
   if(!piecePrefab)return;
   // the lowest piece that is neither taken nor lying loose
   int index=-1;
   for(int i=0;i<count;i++)if(!pieces[i]&&!(e&&e.Taken(PieceId(i)))){index=i;break;}
   if(index<0)return;
   var toward=zone.PlayerPosition-transform.position;toward.y=0;
   toward=toward.sqrMagnitude>.01f?toward.normalized:Vector3.forward;
   var side=Vector3.Cross(Vector3.up,toward)*((slot%3)-1)*.35f;
   var from=transform.position+Vector3.up*.75f+toward*.45f+side;
   var piece=Instantiate(piecePrefab,from,Random.rotation,zone.PieceRoot);
   pieces[index]=piece;
   piece.Release(zone,this,PieceId(index),pieceItem,toward*.9f+Vector3.up*1.1f);
   if(source&&dropClip)source.PlayOneShot(dropClip,.9f);
   zone.AddNoise(4);
  }
  void Pose(float shake=0)
  {
   if(work&&posed)
   {
    float give=Progress*Progress;
    work.localRotation=rest*Quaternion.Euler(workSwing*give)*Quaternion.Euler(shake*1.1f,0,shake*.7f);
    work.localPosition=restPosition+new Vector3(0,-.05f*give+shake*.004f,0);
    if(spent&&work.gameObject.activeSelf==Finished)work.gameObject.SetActive(!Finished);
   }
   if(spent&&spent.activeSelf!=Finished)spent.SetActive(Finished);
  }
  public void Refresh()
  {
   if(!interaction||!zone)return;
   // a finished node steps aside so E reaches the pieces
   interaction.range=Finished?.01f:baseRange;
   // a part-worked node keeps E, so the pieces it has already shed do not take the next hold
   interaction.priority=!Finished&&Progress>0?1:0;
   interaction.prompt=Finished?$"{title} · stripped"
    :!Inspected?$"E · Inspect the {title.ToLowerInvariant()}"
    :requiresClear&&!zone.Quiet?$"{title} · quiet the pocket first"
    :$"Hold E · {verb} the {title.ToLowerInvariant()} ({Mathf.Max(.1f,seconds*(1-Progress)):0.#} s · {Loudness})";
  }
  float baseRange;
  public string Loudness=>noise>=30?"loud":noise>=18?"noisy":"quiet";
  /// The lines under the read on the inspection card.
  public string State()
  {
   if(Finished)return "STRIPPED. Nothing left this trip.";
   string effort=$"{verb}: {seconds:0.#} s held, {Loudness}.";
   if(string.IsNullOrEmpty(pieceItem))return (requiresClear&&!zone.Quiet?"LOCKED until the pocket is quiet. ":"READY. ")+effort;
   var shop=zone.Session?zone.Session.Shop:null;var spec=shop?.Spec(pieceItem);
   if(spec==null)return effort;
   int left=Steps-released;float kg=left*spec.weightKg;
   var e=zone.Expedition;
   bool fits=shop.CanApply(new[]{new System.Collections.Generic.KeyValuePair<string,int>(pieceItem,left)},0,out _);
   string load=e?$" Load {e.CarriedKg:0.#}/{e.CapacityKg:0} kg.":"";
   return $"{left} x {spec.name}, {kg:0.#} kg. {effort}{load}"+(fits?"":" IT WILL NOT ALL FIT.");
  }
 }
}
