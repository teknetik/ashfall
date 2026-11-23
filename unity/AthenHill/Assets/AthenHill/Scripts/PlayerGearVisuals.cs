using System;
using System.Collections.Generic;
using UnityEngine;
namespace AthenHill
{
 /// Visible back loadout on the player (22 Nov 2026): the equipped pack, belt and sling, and every component fitted to
 /// them (MOLLE pouches, holster, scabbard) at the attach point named after its socket. Like PlayerArmourVisuals it is
 /// driven by the character model's Changed event. Pieces are authored under the colonist's bones (skinned packs and
 /// belts); a piece's attach points are child transforms named after the catalog socket ids ("molle_1", "holster",
 /// "scabbard"), so a pouch sits where that pack's webbing actually is. Module prefabs are instantiated once per attach
 /// point and kept (hidden) for reuse. A piece may have a second fit worn over chest armour (packs: the main fit clears
 /// the plate carrier and stands off a bare back, the bare fit sits on the body), chosen by what armourSlot holds.
 [DisallowMultipleComponent]
 public class PlayerGearVisuals:MonoBehaviour
 {
  [Serializable]public class Piece
  {
   [Tooltip("Catalog equipment id (warden_patrol_pack).")]public string itemId;
   [Tooltip("Equipment slot it is worn in: storage, belt or sling.")]public string slot="storage";
   [Tooltip("Model under the colonist's bones, shown only while the item is equipped. Children named after socket ids are attach points.")]public GameObject model;
   [Tooltip("Optional fit worn over torso armour (the plate carrier or field vest), shown instead of model while armourSlot holds anything. Its attach points are its own children.")]public GameObject armouredModel;
   [Tooltip("Equipment slot whose contents switch to armouredModel.")]public string armourSlot="armour_chest";
   [Tooltip("Attach points of model, named after socket ids. Skinned pieces keep them under the colonist's bones (the model's own transform does not move), so they are listed here; searched before the model's children.")]public Transform[] points=new Transform[0];
   [Tooltip("Attach points of armouredModel (as points).")]public Transform[] armouredPoints=new Transform[0];
  }
  [Serializable]public class Module
  {
   [Tooltip("Catalog component id (molle_ifak_pouch).")]public string itemId;
   [Tooltip("Prefab placed at the attach point; its pivot is the point where it straps on.")]public GameObject prefab;
  }
  public PlayerCombat combat;
  /// A slot whose piece is hidden although equipped (PackDrop: the pack set down on the ground, 23 Nov 2026).
  public Func<string,bool> SlotHidden {get;set;}
  public Piece[] pieces=new Piece[0];
  public Module[] modules=new Module[0];
  CharacterModel bound;
  readonly Dictionary<(Transform,string),GameObject> spawned=new Dictionary<(Transform,string),GameObject>();
  void Start(){Apply();}
  void OnDestroy(){Unbind();}
  void Unbind(){if(bound!=null)bound.Changed-=Apply;bound=null;}
  void Update()
  {
   var character=combat?combat.Character:null;
   if(character==bound)return;
   Unbind();bound=character;
   if(bound!=null)bound.Changed+=Apply;
   Apply();
  }
  public void Apply()
  {
   // every module starts hidden; the worn host re-shows its own (attach points of an unworn or swapped fit sit under
   // the bones, outside the model, so hiding the model alone would leave its pouches behind)
   foreach(var pair in spawned)if(pair.Value&&pair.Value.activeSelf)pair.Value.SetActive(false);
   foreach(var p in pieces)
   {
    if(p==null||!p.model)continue;
    bool worn=bound!=null&&!string.IsNullOrEmpty(p.itemId)&&bound.Equipped(p.slot)==p.itemId&&!(SlotHidden?.Invoke(p.slot)??false);
    bool armoured=worn&&p.armouredModel&&!string.IsNullOrEmpty(p.armourSlot)&&bound.Equipped(p.armourSlot)!=null;
    var active=armoured?p.armouredModel:p.model;
    if(p.model.activeSelf!=(worn&&!armoured))p.model.SetActive(worn&&!armoured);
    if(p.armouredModel&&p.armouredModel.activeSelf!=armoured)p.armouredModel.SetActive(armoured);
    if(worn)ApplyModules(p,active,armoured?p.armouredPoints:p.points);
   }
   shadowHost=null;
  }
  // First person: FollowCamera turns the colonist's renderers it found at start into shadow casters only. Modules are
  // made later, so they copy the host piece's mode (checked each frame; a handful of renderers).
  Renderer shadowHost;ShadowCastingModeCache shadowMode;
  struct ShadowCastingModeCache{public bool set;public UnityEngine.Rendering.ShadowCastingMode mode;}
  void LateUpdate()
  {
   if(spawned.Count==0)return;
   if(!shadowHost)
   {
    foreach(var p in pieces)
    {
     if(p==null)continue;
     var host=p.armouredModel&&p.armouredModel.activeSelf?p.armouredModel:p.model&&p.model.activeSelf?p.model:null;
     if(host){shadowHost=host.GetComponentInChildren<Renderer>(true);if(shadowHost)break;}
    }
    if(!shadowHost)return;
    shadowMode.set=false;
   }
   var mode=shadowHost.shadowCastingMode;
   if(shadowMode.set&&shadowMode.mode==mode)return;
   shadowMode.set=true;shadowMode.mode=mode;
   foreach(var pair in spawned)if(pair.Value)foreach(var r in pair.Value.GetComponentsInChildren<Renderer>(true))r.shadowCastingMode=mode;
  }
  void ApplyModules(Piece p,GameObject host,Transform[] points)
  {
   var sockets=bound.ModificationSockets(p.slot);
   for(int i=0;i<sockets.Count;i++)
   {
    var socket=sockets[i];if(socket==null||string.IsNullOrEmpty(socket.id))continue;
    Transform point=null;
    if(points!=null)foreach(var t in points)if(t&&IsPoint(t,socket.id)){point=t;break;}
    if(!point)point=Find(host.transform,socket.id);
    if(!point)continue;
    var installed=bound.InstalledModification(p.slot,i);
    if(installed==null)continue;
    if(spawned.TryGetValue((point,installed),out var have)&&have){have.SetActive(true);continue;}
    var prefab=Prefab(installed);if(!prefab)continue;
    var go=Instantiate(prefab,point,false);go.name=installed;spawned[(point,installed)]=go;shadowMode.set=false;
   }
  }
  /// An attach point for socket id: named exactly after it, or after it followed by " (" and the piece ("molle_1 (warden_assault_ruck)").
  public static bool IsPoint(Transform t,string id)=>t.name==id||t.name.Length>id.Length+1&&t.name.StartsWith(id+" (",StringComparison.Ordinal);
  GameObject Prefab(string itemId){foreach(var m in modules)if(m!=null&&m.itemId==itemId)return m.prefab;return null;}
  static Transform Find(Transform root,string name)
  {
   if(root.name==name)return root;
   for(int i=0;i<root.childCount;i++){var t=Find(root.GetChild(i),name);if(t)return t;}
   return null;
  }
  /// Worn pieces and fitted modules, for QA snapshots.
  public string[] Worn()
  {
   var list=new List<string>();
   foreach(var p in pieces)if(p!=null&&(p.model&&p.model.activeSelf||p.armouredModel&&p.armouredModel.activeSelf))list.Add(p.itemId+(p.armouredModel&&p.armouredModel.activeSelf?" (over armour)":""));
   foreach(var pair in spawned)if(pair.Value&&pair.Value.activeInHierarchy)list.Add(pair.Key.Item2+"@"+pair.Key.Item1.name.Split(' ')[0]);
   return list.ToArray();
  }
 }
}
