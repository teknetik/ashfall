using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
namespace AthenHill
{
 /// Field-pack colonist view. A camera renders only the player colonist into a texture the pack shows: for that
 /// camera's pass alone the colonist's renderers join the preview layer, the studio lights switch on, and the scene
 /// lights listed in Mute Lights plus any lamp whose range reaches the colonist switch off, so the colonist reads the
 /// same at any hour and anywhere in the city. Runs only while Active.
 [DisallowMultipleComponent]
 public class CharacterPreview:MonoBehaviour
 {
  public PlayerMotor player;
  [Tooltip("Renders the colonist into Texture. Kept disabled while the pack is closed.")]
  public Camera previewCamera;
  [Tooltip("Studio lights, children of the preview camera. Lit only during the preview pass.")]
  public Light[] studioLights=new Light[0];
  [Tooltip("Scene lights (the sun and sky fill) switched off during the preview pass.")]
  public Light[] muteLights=new Light[0];
  [Tooltip("Layer the colonist joins during the preview pass. The preview camera renders only this layer.")]
  [Range(0,31)]public int previewLayer=10;
  [Tooltip("Renderers on these layers stay out of the preview (first-person arms).")]
  public LayerMask excludeLayers=1<<9;
  [Tooltip("Also switch off, for the preview pass only, every other lamp whose range reaches the colonist.")]
  public bool muteNearbyLights=true;
  [Tooltip("Texture size; its aspect matches the pack's colonist panel.")]
  public Vector2Int resolution=new Vector2Int(640,1040);
  [Range(1,8)]public int msaa=4;
  [Header("Framing")]
  [Range(10,60)]public float fieldOfView=24;
  [Min(.5f)]public float distance=5f;
  [Tooltip("Height of the camera above the colonist's feet (m).")]
  public float cameraHeight=1.15f;
  [Tooltip("Height of the point the camera looks at (m).")]
  public float focusHeight=.92f;
  [Tooltip("Degrees per reference pixel when the player drags the view.")]
  [Min(0)]public float dragDegreesPerPixel=.45f;
  [Header("Figure (Anchor inventory, Items page)")]
  [Tooltip("The Items page's figure: a texture framed head to toe (concept 1's standing hologram), wide enough for the idle pose's hands.")]
  public Vector2Int figureResolution=new Vector2Int(560,1040);
  [Range(10,60)]public float figureFieldOfView=21.5f;
  [Tooltip("Height of the figure camera above the feet (m) for the live colonist (used only when the still copy cannot be made).")]
  public float figureCameraHeight=1.0f;
  public float figureFocusHeight=.93f;
  [Tooltip("Where the still figure's head and feet stand in its picture (v from the top): concept 1's hologram fills the stage, its feet above the floor grid.")]
  public Vector2 figureSpan=new Vector2(.015f,.875f);
  [Tooltip("The still figure: tint, edge colour and opacity of the hologram shader (Resources/Interface/Shaders/AnchorFigureHologram).")]
  public Color figureTint=new Color(.498f,.765f,.824f,1f);
  public Color figureEdge=new Color(.812f,.984f,1f,1f);
  [Range(0,1)]public float figureAlpha=.52f;
  [Tooltip("Fallback only (no still copy): every surface of the live colonist in this colour, lit by the studio lights.")]
  public Color hologramColour=new Color(.34f,.76f,.86f,1f);
  [Range(0,2)]public float hologramEmission=.16f;
  /// Orbit around the colonist in degrees; 0 faces them.
  public float Yaw {get;set;}
  /// The texture the colonist camera draws into: the figure's (Hologram) or the default one (fit pages, ARMOUR).
  public RenderTexture Texture=>Hologram?figureTexture:mainTexture;
  RenderTexture mainTexture,figureTexture;
  /// The Items page's figure mode: its own framing and texture, every surface in the hologram colour.
  public bool Hologram {get;private set;}
  public bool Active {get;private set;}
  readonly List<Renderer> renderers=new List<Renderer>();
  readonly List<int> savedLayers=new List<int>();
  readonly List<ShadowCastingMode> savedShadows=new List<ShadowCastingMode>();
  readonly List<bool> savedMuted=new List<bool>();
  readonly List<Light> sceneLights=new List<Light>(),nearbyMuted=new List<Light>();
  // Shadow modes as authored (read before first person can hide the colonist): shadow-only proxies stay out.
  readonly Dictionary<Renderer,ShadowCastingMode> authored=new Dictionary<Renderer,ShadowCastingMode>();
  bool swapped;
  GameObject weaponRoot;
  string weaponSignature;
  Bounds weaponBounds;
  readonly List<Mesh> previewMeshes=new List<Mesh>();
  readonly List<bool> savedEnabled=new List<bool>();
  public bool ShowingWeapon {get;private set;}
  sealed class StudioState{public Light light;public Vector3 position;public Quaternion rotation;public float intensity,range;}
  readonly List<StudioState> studioState=new List<StudioState>();
  void CaptureStudio()
  {
   if(studioState.Count>0)return;
   foreach(var light in studioLights)if(light)studioState.Add(new StudioState{light=light,position=light.transform.localPosition,rotation=light.transform.localRotation,intensity=light.intensity,range=light.range});
  }
  void RestoreStudio()
  {
   foreach(var state in studioState)if(state.light){state.light.transform.localPosition=state.position;state.light.transform.localRotation=state.rotation;state.light.intensity=state.intensity;state.light.range=state.range;}
   studioState.Clear();
  }
  void FrameWeaponStudio(float range,float radius)
  {
   float scale=Mathf.Max(.08f,radius/.95f);var subject=Vector3.forward*range;
   foreach(var state in studioState)if(state.light)
   {
    var p=(state.position-Vector3.forward*distance)*scale+subject;
    state.light.transform.localPosition=p;state.light.transform.localRotation=Quaternion.LookRotation(subject-p,Vector3.up);
    state.light.intensity=state.intensity*scale*scale;state.light.range=Mathf.Max(.5f,state.range*scale);
   }
  }

  /// A display-only mesh copy has no colliders, scripts, audio, animator or gameplay state.
  /// Its renderers are enabled only for the preview camera pass, so it cannot leak into the world camera.
  public bool SetWeapon(GameObject source,WeaponLoadout loadout)
  {
   string next=Signature(source,loadout);
   if(ShowingWeapon&&weaponSignature==next)return weaponRoot!=null&&renderers.Count>0;
   Restore();CaptureStudio();DestroyWeapon();ShowingWeapon=true;weaponSignature=next;Yaw=0;
   if(!source){renderers.Clear();return false;}
   weaponRoot=BuildCopy(source,loadout,"Inventory weapon display",-10000,previewMeshes,null,null);
   renderers.Clear();renderers.AddRange(weaponRoot.GetComponentsInChildren<Renderer>(false));
   if(renderers.Count==0){DestroyWeapon();return false;}
   weaponBounds=Normalise(weaponRoot,renderers,loadout);
   if(Active)Frame();return true;
  }
  static string Signature(GameObject source,WeaponLoadout loadout)=>source?source.GetEntityId()+":"+(loadout==null?"":string.Join(";",loadout.Slots.Select(x=>loadout.Fitted(x)))):"missing";
  /// Scales a copy so its longest side is a pistol's 0.34 m or a long gun's 0.9 m; returns its bounds afterwards.
  static Bounds Normalise(GameObject copy,List<Renderer> list,WeaponLoadout loadout)
  {
   var bounds=list[0].bounds;foreach(var r in list)bounds.Encapsulate(r.bounds);
   float length=Mathf.Max(bounds.size.x,bounds.size.y,bounds.size.z);
   float metres=loadout!=null&&loadout.WeaponId.Contains("pistol")?.34f:.9f;
   if(length>.0001f)copy.transform.localScale=Vector3.one*(metres/length);
   bounds=list[0].bounds;foreach(var r in list)bounds.Encapsulate(r.bounds);
   return bounds;
  }
  /// The display-only copy of source under a DontSave root at height depth (far below the world): shared meshes, skinned
  /// meshes baked once, no colliders, scripts, audio or animators; muzzle-flash cards and shadow-only renderers left out;
  /// a child named after a modifier item id shown only while that mod is fitted; renderers disabled. parts, when given,
  /// collects the copy's transforms by source name, and the copy of muzzle under MuzzlePart.
  GameObject BuildCopy(GameObject source,WeaponLoadout loadout,string name,float depth,List<Mesh> meshes,Dictionary<string,Transform> parts,Transform muzzle)
  {
   var excluded=new HashSet<Renderer>(source.GetComponentsInChildren<MuzzleFlash>(true).Where(x=>x.card).Select(x=>x.card));
   var copyRoot=new GameObject(name){hideFlags=HideFlags.DontSave};copyRoot.transform.position=new Vector3(0,depth,0);
   void Copy(Transform from,Transform parent,bool first)
   {
    var node=new GameObject(from.name){hideFlags=HideFlags.DontSave};node.transform.SetParent(parent,false);
    node.transform.localPosition=first?Vector3.zero:from.localPosition;node.transform.localRotation=first?Quaternion.identity:from.localRotation;
    node.transform.localScale=first?from.lossyScale:from.localScale;
    bool on=first||from.gameObject.activeSelf;
    if(loadout?.Modifier(from.name)!=null)on=loadout.Slots.Any(x=>loadout.Fitted(x)==from.name);
    node.SetActive(on);node.layer=previewLayer;
    var filter=from.GetComponent<MeshFilter>();var meshRenderer=from.GetComponent<MeshRenderer>();
    if(filter&&filter.sharedMesh&&meshRenderer&&!excluded.Contains(meshRenderer)&&AuthoredShadows(meshRenderer)!=ShadowCastingMode.ShadowsOnly)
    {
     node.AddComponent<MeshFilter>().sharedMesh=filter.sharedMesh;
     var output=node.AddComponent<MeshRenderer>();output.sharedMaterials=meshRenderer.sharedMaterials;output.shadowCastingMode=ShadowCastingMode.Off;output.receiveShadows=false;output.enabled=false;
    }
    var skin=from.GetComponent<SkinnedMeshRenderer>();
    if(skin&&skin.sharedMesh&&!excluded.Contains(skin)&&AuthoredShadows(skin)!=ShadowCastingMode.ShadowsOnly)
    {
     var mesh=new Mesh{name="Inventory weapon mesh"};skin.BakeMesh(mesh);meshes.Add(mesh);node.AddComponent<MeshFilter>().sharedMesh=mesh;
     var output=node.AddComponent<MeshRenderer>();output.sharedMaterials=skin.sharedMaterials;output.shadowCastingMode=ShadowCastingMode.Off;output.receiveShadows=false;output.enabled=false;
    }
    if(parts!=null)
    {
     if(!parts.ContainsKey(from.name))parts[from.name]=node.transform;
     if(muzzle&&from==muzzle)parts[MuzzlePart]=node.transform;
    }
    foreach(Transform child in from)Copy(child,node.transform,false);
   }
   Copy(source.transform,copyRoot.transform,true);
   return copyRoot;
  }

  // ---- item view (Anchor inventory, 24 Nov 2026): a second camera for the selected weapon, so the colonist figure
  // and a weapon show at once (codex post-mortem 3.4). Made on first use from the preview camera (same URP settings,
  // its own texture, copies of the studio lights without shadows); renders only while ItemActive. The copy sits at
  // −12000 m on the preview layer with its renderers off except during the item camera's own pass.
  [Header("Item view (Anchor inventory)")]
  [Tooltip("Size of the selected weapon's 3D view; its aspect is the view's on the panel (concept 1: a long, low strip).")]
  public Vector2Int itemResolution=new Vector2Int(960,300);
  [Range(1,8)]public int itemMsaa=4;
  [Range(10,60)]public float itemFieldOfView=20;
  [Tooltip("Degrees the item view turns for each arrow key press.")]
  [Min(1)]public float itemTurnStep=15;
  public const string MuzzlePart="muzzle";
  /// Turn about the vertical (0: side on) and tilt (degrees above the default 8° look-down).
  public float ItemYaw {get;set;}
  public float ItemPitch {get;set;}
  public RenderTexture ItemTexture {get;private set;}
  public bool ItemActive {get;private set;}
  public bool ShowingItem=>itemRoot!=null;
  public float ItemAspect=>itemResolution.x/(float)Mathf.Max(1,itemResolution.y);
  Camera itemCamera;
  readonly List<Light> itemLights=new List<Light>();
  readonly List<StudioState> itemLightBase=new List<StudioState>();
  GameObject itemRoot;
  string itemSignature;
  Bounds itemBounds;
  Vector3 itemSide=Vector3.forward;
  readonly List<Renderer> itemRenderers=new List<Renderer>();
  readonly List<Mesh> itemMeshes=new List<Mesh>();
  readonly List<bool> itemSavedMuted=new List<bool>();
  readonly Dictionary<string,Transform> itemParts=new Dictionary<string,Transform>();
  bool itemSwapped;

  /// Shows a weapon (with its fitted mods) in the item view. muzzle, when it is inside source, can be pointed at as
  /// MuzzlePart. Keeps the turn when only the fitted mods changed. False when there is nothing to draw.
  public bool SetItem(GameObject source,WeaponLoadout loadout,Transform muzzle=null)
  {
   string next=Signature(source,loadout);
   if(itemRoot&&itemSignature==next)return itemRenderers.Count>0;
   string sameSource=source?source.GetEntityId()+":":null;
   bool keepTurn=itemSignature!=null&&sameSource!=null&&itemSignature.StartsWith(sameSource,System.StringComparison.Ordinal);
   RestoreItem();DestroyItem();itemSignature=next;
   if(!keepTurn){ItemYaw=0;ItemPitch=0;}
   if(!source)return false;
   itemRoot=BuildCopy(source,loadout,"Inventory item display",-12000,itemMeshes,itemParts,muzzle);
   itemRenderers.AddRange(itemRoot.GetComponentsInChildren<Renderer>(false));
   if(itemRenderers.Count==0){DestroyItem();return false;}
   itemBounds=Normalise(itemRoot,itemRenderers,loadout);
   SampleItem();
   // Side on: look across the longest horizontal side.
   itemSide=itemBounds.size.x>=itemBounds.size.z?Vector3.forward:Vector3.right;
   if(ItemActive)FrameItem();
   return true;
  }
  /// Removes the item view's model and stops its camera.
  public void ClearItem(){SetItemActive(false);RestoreItem();DestroyItem();itemSignature=null;}
  void DestroyItem()
  {
   if(itemRoot){itemRoot.SetActive(false);ReleasePreviewObject(itemRoot);itemRoot=null;}
   foreach(var mesh in itemMeshes)if(mesh)ReleasePreviewObject(mesh);itemMeshes.Clear();
   itemRenderers.Clear();itemParts.Clear();itemPoints.Clear();itemProjected.Clear();itemProjectedValid=false;
  }
  // ---- points on the shown weapon (task workspace, verify-2 item 12): a mod box's leader ends on the model's surface,
  // at the projected vertex nearest its part (it ended in the air below the muzzle). A few thousand vertices of the
  // readable meshes, in the copy's space; projected again only when the item camera moved.
  const int ItemSamples=4000;
  readonly List<Vector3> itemPoints=new List<Vector3>();
  readonly List<Vector2> itemProjected=new List<Vector2>();
  Matrix4x4 itemProjectedFor;bool itemProjectedValid;
  void SampleItem()
  {
   itemPoints.Clear();itemProjected.Clear();itemProjectedValid=false;
   if(!itemRoot)return;
   var filters=itemRoot.GetComponentsInChildren<MeshFilter>(false);
   int total=0;foreach(var f in filters)if(f.sharedMesh&&f.sharedMesh.isReadable)total+=f.sharedMesh.vertexCount;
   if(total==0)return;
   int stride=Mathf.Max(1,total/ItemSamples);var verts=new List<Vector3>();var toRoot=itemRoot.transform.worldToLocalMatrix;
   foreach(var f in filters)
   {
    if(!f.sharedMesh||!f.sharedMesh.isReadable)continue;
    verts.Clear();f.sharedMesh.GetVertices(verts);var m=toRoot*f.transform.localToWorldMatrix;
    for(int i=0;i<verts.Count;i+=stride)itemPoints.Add(m.MultiplyPoint3x4(verts[i]));
   }
  }
  /// The point of the shown model nearest uv in the item view (u right, v down): a projected vertex. False when no
  /// readable mesh was sampled or nothing is shown.
  public bool TrySnapToItem(Vector2 uv,out Vector2 snapped)
  {
   snapped=uv;
   if(!ItemActive||!itemCamera||!itemRoot||itemPoints.Count==0)return false;
   var vp=itemCamera.projectionMatrix*itemCamera.worldToCameraMatrix*itemRoot.transform.localToWorldMatrix;
   if(!itemProjectedValid||vp!=itemProjectedFor)
   {
    itemProjectedFor=vp;itemProjectedValid=true;itemProjected.Clear();
    foreach(var p in itemPoints)
    {
     var c=vp*new Vector4(p.x,p.y,p.z,1);if(c.w<=1e-5f)continue;
     itemProjected.Add(new Vector2((c.x/c.w+1)*.5f,1-(c.y/c.w+1)*.5f));
    }
   }
   float best=float.PositiveInfinity;float aspect=ItemTexture?ItemTexture.width/(float)Mathf.Max(1,ItemTexture.height):ItemAspect;
   foreach(var q in itemProjected)
   {
    float dx=(q.x-uv.x)*aspect,dy=q.y-uv.y,d=dx*dx+dy*dy;
    if(d<best){best=d;snapped=q;}
   }
   return best<float.PositiveInfinity;
  }
  /// Starts or stops the item camera (it needs a model from SetItem and the preview camera to copy).
  public void SetItemActive(bool on)
  {
   if(!on)RestoreItem();
   if(on&&(!previewCamera||!itemRoot))on=false;
   if(on==ItemActive&&(!itemCamera||itemCamera.enabled==on))return;
   if(on&&!EnsureItemCamera())on=false;
   ItemActive=on;
   if(itemCamera)itemCamera.enabled=on;
   if(on)FrameItem();
  }
  bool EnsureItemCamera()
  {
   if(itemCamera)return true;
   if(!previewCamera)return false;
   // A root object, destroyed by OnDestroy (not a child, so it is never destroyed twice with this component's object).
   var go=new GameObject("Item preview camera"){hideFlags=HideFlags.DontSave};
   itemCamera=go.AddComponent<Camera>();itemCamera.CopyFrom(previewCamera);itemCamera.enabled=false;
   if(!ItemTexture)
   {
    ItemTexture=new RenderTexture(Mathf.Max(64,itemResolution.x),Mathf.Max(64,itemResolution.y),24,RenderTextureFormat.ARGB32){name="Item preview",antiAliasing=Mathf.ClosestPowerOfTwo(Mathf.Clamp(itemMsaa,1,8))};
    ItemTexture.Create();
   }
   itemCamera.targetTexture=ItemTexture;itemCamera.cullingMask=1<<previewLayer;
   itemCamera.clearFlags=CameraClearFlags.SolidColor;itemCamera.backgroundColor=new Color(0,0,0,0);
   itemCamera.allowHDR=false;itemCamera.fieldOfView=itemFieldOfView;itemCamera.aspect=ItemTexture.width/(float)ItemTexture.height;
   itemCamera.depth=previewCamera.depth-1;
   var data=itemCamera.GetUniversalAdditionalCameraData();
   if(data){data.renderPostProcessing=false;data.antialiasing=AntialiasingMode.None;data.requiresColorTexture=false;data.requiresDepthTexture=false;data.volumeLayerMask=0;data.renderShadows=false;}
   foreach(var light in studioLights)
   {
    if(!light)continue;
    var copy=new GameObject(light.name+" (item view)"){hideFlags=HideFlags.DontSave};copy.transform.SetParent(go.transform,false);
    var l=copy.AddComponent<Light>();l.type=light.type;l.color=itemLightColour;l.intensity=light.intensity;l.range=light.range;
    l.spotAngle=light.spotAngle;l.innerSpotAngle=light.innerSpotAngle;l.shadows=LightShadows.None;l.cullingMask=light.cullingMask;l.renderingLayerMask=light.renderingLayerMask;l.enabled=false;
    // Placed as the studio light sits on the preview camera.
    itemLights.Add(l);itemLightBase.Add(new StudioState{light=l,position=previewCamera.transform.InverseTransformPoint(light.transform.position),rotation=Quaternion.Inverse(previewCamera.transform.rotation)*light.transform.rotation,intensity=light.intensity,range=light.range});
   }
   return true;
  }
  /// Side on, a little from above, the whole model in the view; the studio lights follow at the weapon's scale.
  void FrameItem()
  {
   if(!itemCamera||!itemRoot)return;
   var centre=itemBounds.center;var size=itemBounds.size;
   float length=Mathf.Max(size.x,size.z),height=Mathf.Max(.02f,size.y),depth=Mathf.Min(size.x,size.z);
   float aspect=ItemTexture?ItemTexture.width/(float)ItemTexture.height:ItemAspect;
   float vHalf=itemFieldOfView*.5f*Mathf.Deg2Rad,hHalf=Mathf.Atan(Mathf.Tan(vHalf)*aspect);
   // The model fills about 90 % of the view's width (review-2 workspace finding 9: it filled 0.65 of a short box),
   // unless its height binds first.
   float range=Mathf.Max(length*.5f*itemWidthMargin/Mathf.Tan(hHalf),height*.5f*itemHeightMargin/Mathf.Tan(vHalf))+depth*.5f;
   float e=(8+ItemPitch)*Mathf.Deg2Rad;
   var d=Quaternion.AngleAxis(ItemYaw,Vector3.up)*(itemSide*Mathf.Cos(e)+Vector3.up*Mathf.Sin(e));
   itemCamera.transform.SetPositionAndRotation(centre+d*range,Quaternion.LookRotation(-d,Vector3.up));
   float radius=Mathf.Max(.05f,itemBounds.extents.magnitude);
   itemCamera.nearClipPlane=Mathf.Max(.005f,range-radius*2);itemCamera.farClipPlane=range+radius*3;
   itemCamera.fieldOfView=itemFieldOfView;itemCamera.aspect=aspect;
   float scale=Mathf.Max(.08f,radius/.95f);var subject=Vector3.forward*range;
   foreach(var state in itemLightBase)if(state.light)
   {
    var p=(state.position-Vector3.forward*distance)*scale+subject;
    state.light.transform.localPosition=p;state.light.transform.localRotation=Quaternion.LookRotation(subject-p,Vector3.up);
    state.light.intensity=state.intensity*scale*scale*itemLightGain;state.light.range=Mathf.Max(.5f,state.range*scale);
   }
  }
  [Tooltip("The item view's framing: the model's length times this fills the view's width (1.11: about 90 %); its height times the other fills the height.")]
  public float itemWidthMargin=1.11f,itemHeightMargin=1.12f;
  [Tooltip("The item view's light: the studio lights' copies at this gain, in a neutral cool colour (concepts: bright grey metal).")]
  public float itemLightGain=1.5f;
  public Color itemLightColour=new Color(.86f,.93f,1f,1f);
  /// The item view's texture follows the view's shape on the panel (width / height), so a scale-to-fit picture fills its
  /// box; remade when the shape changes by more than 3 %.
  public void SetItemAspect(float aspect)
  {
   if(float.IsNaN(aspect)||aspect<=0)return;
   aspect=Mathf.Clamp(aspect,1.2f,6f);
   int height=Mathf.Max(64,itemResolution.y),width=Mathf.Clamp(Mathf.RoundToInt(height*aspect),64,2048);
   if(Mathf.Abs(width-itemResolution.x)<=itemResolution.x*.03f)return;
   itemResolution=new Vector2Int(width,height);
   if(ItemTexture)
   {
    if(itemCamera&&itemCamera.targetTexture==ItemTexture)itemCamera.targetTexture=null;
    ItemTexture.Release();ReleasePreviewObject(ItemTexture);ItemTexture=null;
    if(itemCamera)
    {
     ItemTexture=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32){name="Item preview",antiAliasing=Mathf.ClosestPowerOfTwo(Mathf.Clamp(itemMsaa,1,8))};ItemTexture.Create();
     itemCamera.targetTexture=ItemTexture;itemCamera.aspect=width/(float)height;
    }
   }
   ItemTextureChanged?.Invoke();
   if(ItemActive)FrameItem();
  }
  /// The item view's texture was made again (a new shape): the panel binds it again.
  public event System.Action ItemTextureChanged;
  /// Where the shown model lies in the item view (u right, v down, 0…1): its bounds' projected corners.
  public bool TryItemBounds(out Rect uv)
  {
   uv=default;
   if(!ItemActive||!itemCamera||!itemRoot)return false;
   float x0=1,y0=1,x1=0,y1=0;
   for(int c=0;c<8;c++)
   {
    var corner=itemBounds.center+Vector3.Scale(itemBounds.extents,new Vector3((c&1)==0?-1:1,(c&2)==0?-1:1,(c&4)==0?-1:1));
    var v=itemCamera.WorldToViewportPoint(corner);if(v.z<=0)return false;
    x0=Mathf.Min(x0,v.x);x1=Mathf.Max(x1,v.x);y0=Mathf.Min(y0,1-v.y);y1=Mathf.Max(y1,1-v.y);
   }
   uv=Rect.MinMaxRect(Mathf.Clamp01(x0),Mathf.Clamp01(y0),Mathf.Clamp01(x1),Mathf.Clamp01(y1));return uv.width>0&&uv.height>0;
  }
  /// Turns the item view by a drag (reference pixels) or by degrees; Tilt pitches it within −30…45°.
  public void ItemDrag(float referencePixels){ItemTurn(referencePixels*dragDegreesPerPixel);}
  public void ItemTurn(float degrees){ItemYaw=Mathf.Repeat(ItemYaw+degrees+180,360)-180;}
  public void ItemTilt(float degrees){ItemPitch=Mathf.Clamp(ItemPitch+degrees,-30,45);}
  /// Where a part of the shown weapon is in the item view (u right, v down, 0…1): a transform named part (a fitted mod's
  /// item id) or MuzzlePart. False while nothing is shown, the part is hidden or not found, or it is out of view.
  public bool TryItemPoint(string part,out Vector2 uv)
  {
   uv=default;
   if(!ItemActive||!itemCamera||string.IsNullOrEmpty(part)||!itemParts.TryGetValue(part,out var t)||!t||!t.gameObject.activeInHierarchy)return false;
   var v=itemCamera.WorldToViewportPoint(PartCentre(t));
   if(v.z<=0||v.x<0||v.x>1||v.y<0||v.y>1)return false;
   uv=new Vector2(v.x,1-v.y);return true;
  }
  /// The middle of a part's first mesh (its pivot can sit anywhere), else its position.
  static Vector3 PartCentre(Transform t)
  {
   var filter=t.GetComponentInChildren<MeshFilter>(false);
   return filter&&filter.sharedMesh?filter.transform.TransformPoint(filter.sharedMesh.bounds.center):t.position;
  }
  void BeginItem()
  {
   if(!ItemActive||itemSwapped)return;
   foreach(var r in itemRenderers)if(r)r.enabled=true;
   itemSavedMuted.Clear();
   foreach(var l in muteLights){itemSavedMuted.Add(l&&l.enabled);if(l)l.enabled=false;}
   foreach(var l in itemLights)if(l)l.enabled=true;
   itemSwapped=true;
  }
  void RestoreItem()
  {
   if(!itemSwapped)return;
   foreach(var r in itemRenderers)if(r)r.enabled=false;
   for(int i=0;i<muteLights.Length&&i<itemSavedMuted.Count;i++)if(muteLights[i])muteLights[i].enabled=itemSavedMuted[i];
   foreach(var l in itemLights)if(l)l.enabled=false;
   itemSwapped=false;
  }
  public void ShowCharacter()
  {
   if(!ShowingWeapon)return;Restore();DestroyWeapon();RestoreStudio();ShowingWeapon=false;weaponSignature=null;Yaw=0;
   if(Active){CollectRenderers();Frame();}
  }
  void DestroyWeapon()
  {
   if(weaponRoot){weaponRoot.SetActive(false);ReleasePreviewObject(weaponRoot);weaponRoot=null;}
   foreach(var mesh in previewMeshes)if(mesh)ReleasePreviewObject(mesh);previewMeshes.Clear();
  }

  /// A renderer's shadow mode as authored: first person hides the colonist and the weapon in his hand by leaving only
  /// their shadows (ShadowsOnly), which must not make the inventory's copy of that weapon empty (match pass, 24 Nov 2026:
  /// the held rifle copied in first person had no renderers, so the turning view never showed).
  ShadowCastingMode AuthoredShadows(Renderer r)=>r&&authored.TryGetValue(r,out var m)?m:r?r.shadowCastingMode:ShadowCastingMode.On;
  static void ReleasePreviewObject(Object value){if(Application.isPlaying)Destroy(value);else DestroyImmediate(value);}

  void Awake()
  {
   if(previewCamera)previewCamera.enabled=false;
   SetStudio(false);
   if(player)foreach(var r in player.GetComponentsInChildren<Renderer>(true))if(r)authored[r]=r.shadowCastingMode;
  }
  void OnEnable(){RenderPipelineManager.beginCameraRendering+=Begin;RenderPipelineManager.endCameraRendering+=End;}
  void OnDisable(){RenderPipelineManager.beginCameraRendering-=Begin;RenderPipelineManager.endCameraRendering-=End;Restore();SetActive(false);RestoreItem();SetItemActive(false);}
  void OnDestroy()=>ReleaseViews();
  /// Stops both cameras and frees everything the views made (the weapon and item copies, the item camera and its
  /// lights, both textures). OnDestroy calls it; Edit Mode tests call it themselves, since OnDestroy does not run there.
  public void ReleaseViews()
  {
   SetActive(false);SetItemActive(false);
   DestroyWeapon();RestoreStudio();
   if(previewCamera&&previewCamera.targetTexture!=null&&(previewCamera.targetTexture==mainTexture||previewCamera.targetTexture==figureTexture))previewCamera.targetTexture=null;
   if(mainTexture){mainTexture.Release();ReleasePreviewObject(mainTexture);mainTexture=null;}
   if(figureTexture){figureTexture.Release();ReleasePreviewObject(figureTexture);figureTexture=null;}
   holoSaved.Clear();holoHad.Clear();
   ReleaseFigure();
   RestoreItem();DestroyItem();itemSignature=null;
   if(itemCamera){itemCamera.targetTexture=null;ReleasePreviewObject(itemCamera.gameObject);itemCamera=null;}
   itemLights.Clear();itemLightBase.Clear();
   if(ItemTexture){ItemTexture.Release();ReleasePreviewObject(ItemTexture);ItemTexture=null;}
  }

  /// Starts or stops the preview camera. The texture is created on first use and kept for the session.
  public void SetActive(bool active)
  {
   if(!active)Restore();
   if(active&&(!previewCamera||!player))active=false;
   if(active==Active&&(!previewCamera||previewCamera.enabled==active))return;
   Active=active;
   if(!previewCamera)return;
   if(active)
   {
    BindTexture();previewCamera.cullingMask=1<<previewLayer;
    previewCamera.clearFlags=CameraClearFlags.SolidColor;previewCamera.backgroundColor=new Color(0,0,0,0);
    previewCamera.allowHDR=false;
    var data=previewCamera.GetUniversalAdditionalCameraData();
    if(data){data.renderPostProcessing=false;data.antialiasing=AntialiasingMode.None;data.requiresColorTexture=false;data.requiresDepthTexture=false;data.volumeLayerMask=0;data.renderShadows=true;}
    CollectRenderers();Frame();
   }
   previewCamera.enabled=active;
  }
  /// The texture for the current mode (made on first use, kept for the session), on the camera with its aspect and lens.
  void BindTexture()
  {
   if(!previewCamera)return;
   if(Hologram&&!figureTexture)figureTexture=MakeTexture(figureResolution,"Colonist figure");
   if(!Hologram&&!mainTexture)mainTexture=MakeTexture(resolution,"Colonist preview");
   var t=Texture;
   previewCamera.targetTexture=t;
   previewCamera.aspect=t.width/(float)t.height;
   previewCamera.fieldOfView=Hologram&&!ShowingWeapon?figureFieldOfView:fieldOfView;
  }
  RenderTexture MakeTexture(Vector2Int size,string name)
  {
   var t=new RenderTexture(Mathf.Max(64,size.x),Mathf.Max(64,size.y),24,RenderTextureFormat.ARGB32){name=name,antiAliasing=Mathf.ClosestPowerOfTwo(Mathf.Clamp(msaa,1,8))};
   t.Create();return t;
  }
  /// The Items page's figure (on) or the default view (off: the fit pages, ARMOUR's body map and the weapon pages). The
  /// figure has its own texture, framing and the hologram colour; switching changes Texture and Aspect, so a page that
  /// shows the picture reads them again (the pack and the ARMOUR page both do on every tick).
  public void SetHologram(bool on)
  {
   // The figure is a still copy of the body (EnsureFigure): made on first use and again when the worn kit changes.
   bool rebuilt=on&&EnsureFigure();
   if(Hologram==on&&!rebuilt)return;
   Restore();Hologram=on;
   if(Active){BindTexture();CollectRenderers();Frame();}
  }
  /// Where the colonist stands (the point between the feet on the ground) in the picture, u right, v down.
  public bool TryGroundPoint(out Vector2 uv)
  {
   uv=default;
   if(!Active||ShowingWeapon||!previewCamera||!player)return false;
   var at=ShowingFigure?figureRoot.transform.TransformPoint(new Vector3(figureBounds.center.x,figureBounds.min.y,figureBounds.center.z)):player.transform.position;
   var v=previewCamera.WorldToViewportPoint(at);
   if(v.z<=0)return false;
   uv=new Vector2(v.x,1-v.y);return true;
  }

  // ---- the still figure (Items page, review-2 workspace finding 1, 25 Nov 2026): a copy of the body in the idle clip's
  // first frame, facing the camera, drawn with the hologram shader. The live colonist copies the first-person pose (the
  // left forearm raised to read the Anchor), so it stood checking its wrist. Built once and again when the worn kit
  // changes; nothing of it runs per frame. Its renderers are on the preview layer and enabled only for the figure pass.
  const float FigureDepth=-3000;
  const string FigureShaderPath="Interface/Shaders/AnchorFigureHologram";
  GameObject figureRoot;
  string figureSignature;
  Bounds figureBounds;
  Shader figureShader;
  bool figureShaderMissing;
  readonly List<Renderer> figureRenderers=new List<Renderer>();
  readonly List<Mesh> figureMeshes=new List<Mesh>();
  readonly List<Renderer> figureSources=new List<Renderer>();
  readonly Dictionary<Material,Material> figureMaterials=new Dictionary<Material,Material>();
  readonly Dictionary<string,Vector3> figureParts=new Dictionary<string,Vector3>();
  readonly System.Text.StringBuilder figureKey=new System.Text.StringBuilder();
  /// The Items page shows the still hologram copy (not the live colonist).
  public bool ShowingFigure=>Hologram&&!ShowingWeapon&&figureRoot!=null;
  /// The copy's parts and bounds (QA): the body-map part points it was posed with.
  public int FigurePartCount=>figureParts.Count;

  /// Makes the still copy when there is none or the colonist's visible meshes changed. True when it was (re)made.
  bool EnsureFigure()
  {
   if(!player)return false;
   if(!figureShader&&!figureShaderMissing){figureShader=Resources.Load<Shader>(FigureShaderPath);figureShaderMissing=!figureShader;if(figureShaderMissing)Debug.LogWarning("Anchor figure shader missing: Resources/"+FigureShaderPath);}
   if(!figureShader)return false;
   var body=player.visual?player.visual:player.transform;
   figureSources.Clear();figureKey.Clear();
   foreach(var r in body.GetComponentsInChildren<Renderer>(false))
   {
    if(!r||!r.enabled||(excludeLayers.value&(1<<r.gameObject.layer))!=0||r is ParticleSystemRenderer||r is LineRenderer||r is TrailRenderer)continue;
    if(!authored.TryGetValue(r,out var mode))authored[r]=mode=r.shadowCastingMode;
    if(mode==ShadowCastingMode.ShadowsOnly)continue;
    Mesh shared=r is SkinnedMeshRenderer s?s.sharedMesh:r.GetComponent<MeshFilter>()?.sharedMesh;
    if(!shared)continue;
    figureSources.Add(r);figureKey.Append(r.GetEntityId().ToString()).Append(':').Append(shared.GetEntityId().ToString()).Append(';');
   }
   string key=figureKey.ToString();
   if(figureRoot&&key==figureSignature)return false;
   figureSignature=key;
   BuildFigure(body);
   return true;
  }

  void BuildFigure(Transform body)
  {
   DestroyFigure();
   if(figureSources.Count==0)return;
   // Pose the body in the idle clip's first frame for the bake, then put every transform back as it was.
   var actor=player.GetComponentInChildren<ActorAnimation>(true);
   var clip=actor?actor.idle:null;
   var animated=actor?(actor.animationSource?actor.animationSource.gameObject:actor.gameObject):null;
   if(!clip){var legacy=body.GetComponentInChildren<Animation>(true);if(legacy){clip=legacy.GetClip("idle")??legacy.clip;animated=legacy.gameObject;}}
   var all=body.GetComponentsInChildren<Transform>(true);
   var savedPosition=new Vector3[all.Length];var savedRotation=new Quaternion[all.Length];var savedScale=new Vector3[all.Length];
   for(int i=0;i<all.Length;i++){savedPosition[i]=all[i].localPosition;savedRotation[i]=all[i].localRotation;savedScale[i]=all[i].localScale;}
   figureRoot=new GameObject("Inventory figure display"){hideFlags=HideFlags.DontSave};
   figureRoot.transform.position=new Vector3(0,FigureDepth,0);
   try
   {
    if(clip&&animated)clip.SampleAnimation(animated,0);
    var toBody=body.worldToLocalMatrix;
    foreach(var r in figureSources)
    {
     Mesh mesh;
     if(r is SkinnedMeshRenderer skin){mesh=new Mesh{name="Inventory figure mesh",hideFlags=HideFlags.DontSave};skin.BakeMesh(mesh,true);figureMeshes.Add(mesh);}
     else mesh=r.GetComponent<MeshFilter>().sharedMesh;
     var m=toBody*r.transform.localToWorldMatrix;
     var node=new GameObject(r.name){hideFlags=HideFlags.DontSave,layer=previewLayer};
     node.transform.SetParent(figureRoot.transform,false);
     node.transform.localPosition=m.GetPosition();node.transform.localRotation=m.rotation;node.transform.localScale=m.lossyScale;
     node.AddComponent<MeshFilter>().sharedMesh=mesh;
     var output=node.AddComponent<MeshRenderer>();
     var source=r.sharedMaterials;var mats=new Material[source.Length];for(int i=0;i<source.Length;i++)mats[i]=FigureMaterial(source[i]);
     output.sharedMaterials=mats;output.shadowCastingMode=ShadowCastingMode.Off;output.receiveShadows=false;output.lightProbeUsage=LightProbeUsage.Off;output.reflectionProbeUsage=ReflectionProbeUsage.Off;output.enabled=false;
     figureRenderers.Add(output);
    }
    // the body-map parts at this pose, in the copy's space (the leaders end on them)
    figureParts.Clear();
    foreach(var pair in PartBones)
    {
     Vector3 sum=Vector3.zero;int n=0;
     foreach(var name in pair.Value.bones){var b=Bone(name);if(b){sum+=b.position;n++;}}
     if(n>0)figureParts[pair.Key]=toBody.MultiplyPoint3x4(sum/n+pair.Value.offset);
    }
   }
   finally
   {
    for(int i=0;i<all.Length;i++)if(all[i]){all[i].localPosition=savedPosition[i];all[i].localRotation=savedRotation[i];all[i].localScale=savedScale[i];}
   }
   bool first=true;var bounds=new Bounds();
   foreach(var r in figureRenderers)
   {
    var f=r.GetComponent<MeshFilter>();if(!f||!f.sharedMesh)continue;
    var b=f.sharedMesh.bounds;var t=r.transform;
    for(int c=0;c<8;c++)
    {
     var corner=b.center+Vector3.Scale(b.extents,new Vector3((c&1)==0?-1:1,(c&2)==0?-1:1,(c&4)==0?-1:1));
     var local=figureRoot.transform.InverseTransformPoint(t.TransformPoint(corner));
     if(first){bounds=new Bounds(local,Vector3.zero);first=false;}else bounds.Encapsulate(local);
    }
   }
   figureBounds=bounds;
   SampleOutline();
  }

  // ---- the still figure's outline (task workspace item 2, 25 Nov 2026): leaders end at the body's edge, as concept 1's
  // do, instead of on a bone inside it. A few thousand of the baked vertices (world space; the copy never moves) are
  // projected through the figure camera into bands of the picture's height, each keeping the body's leftmost and
  // rightmost point there. Made again only when the camera moved (a turn) or the copy was rebuilt.
  const int OutlineBands=200,OutlineSamples=9000;
  readonly List<Vector3> outlinePoints=new List<Vector3>();
  readonly float[] outlineLeft=new float[OutlineBands],outlineRight=new float[OutlineBands];
  Matrix4x4 outlineFor;bool outlineValid;
  void SampleOutline()
  {
   outlinePoints.Clear();outlineValid=false;
   int total=0;
   foreach(var r in figureRenderers){var f=r?r.GetComponent<MeshFilter>():null;if(f&&f.sharedMesh&&f.sharedMesh.isReadable)total+=f.sharedMesh.vertexCount;}
   if(total==0)return;
   int stride=Mathf.Max(1,total/OutlineSamples);
   var verts=new List<Vector3>();
   foreach(var r in figureRenderers)
   {
    var f=r?r.GetComponent<MeshFilter>():null;if(!f||!f.sharedMesh||!f.sharedMesh.isReadable)continue;
    verts.Clear();f.sharedMesh.GetVertices(verts);var m=r.transform.localToWorldMatrix;
    for(int i=0;i<verts.Count;i+=stride)outlinePoints.Add(m.MultiplyPoint3x4(verts[i]));
   }
  }
  bool EnsureOutline()
  {
   if(!ShowingFigure||!previewCamera||outlinePoints.Count==0)return false;
   var vp=previewCamera.projectionMatrix*previewCamera.worldToCameraMatrix;
   if(outlineValid&&vp==outlineFor)return true;
   outlineFor=vp;outlineValid=true;
   for(int i=0;i<OutlineBands;i++){outlineLeft[i]=float.PositiveInfinity;outlineRight[i]=float.NegativeInfinity;}
   foreach(var w in outlinePoints)
   {
    var c=vp*new Vector4(w.x,w.y,w.z,1);if(c.w<=1e-5f)continue;
    float u=(c.x/c.w+1)*.5f,v=1-(c.y/c.w+1)*.5f;
    if(v<0||v>=1)continue;
    int b=Mathf.Clamp((int)(v*OutlineBands),0,OutlineBands-1);
    if(u<outlineLeft[b])outlineLeft[b]=u;if(u>outlineRight[b])outlineRight[b]=u;
   }
   return true;
  }
  /// The still figure's outline at a height of its picture (v down, 0…1): the body's leftmost and rightmost u there
  /// (the band and its two neighbours, so a thin limb is not missed). False when the figure is not shown or nothing of
  /// the body is at that height.
  public bool TryFigureSpan(float v,out float left,out float right)
  {
   left=right=0;
   if(!EnsureOutline()||float.IsNaN(v)||v<0||v>=1)return false;
   int b=(int)(v*OutlineBands);float l=float.PositiveInfinity,r=float.NegativeInfinity;
   for(int k=Mathf.Max(0,b-1);k<=Mathf.Min(OutlineBands-1,b+1);k++){l=Mathf.Min(l,outlineLeft[k]);r=Mathf.Max(r,outlineRight[k]);}
   if(!(r>l))return false;
   left=l;right=r;return true;
  }
  /// Points the outline was taken from (QA).
  public int FigureOutlinePoints=>outlinePoints.Count;
  /// A hologram material per source material: its albedo (luminance only) and its alpha clip, the shared colours.
  Material figurePlain;
  Material FigureMaterial(Material source)
  {
   if(source&&figureMaterials.TryGetValue(source,out var made))return made;
   if(!source&&figurePlain)return figurePlain;
   var m=new Material(figureShader){name="Figure hologram"+(source?" ("+source.name+")":""),hideFlags=HideFlags.DontSave};
   m.SetColor("_Tint",figureTint);m.SetColor("_Edge",figureEdge);m.SetFloat("_Alpha",figureAlpha);m.SetFloat("_Origin",FigureDepth);
   if(source)
   {
    foreach(var name in new[]{"_BaseMap","_MainTex","baseColorTexture"})
    {
     if(!source.HasProperty(name))continue;var t=source.GetTexture(name);if(!t)continue;
     m.SetTexture("_BaseMap",t);
     if(name!="baseColorTexture"){m.SetTextureScale("_BaseMap",source.GetTextureScale(name));m.SetTextureOffset("_BaseMap",source.GetTextureOffset(name));}
     break;
    }
    bool clips=source.IsKeywordEnabled("_ALPHATEST_ON")||source.HasProperty("_AlphaClip")&&source.GetFloat("_AlphaClip")>.5f;
    float cutoff=0;
    if(clips)cutoff=source.HasProperty("_Cutoff")?source.GetFloat("_Cutoff"):source.HasProperty("alphaCutoff")?source.GetFloat("alphaCutoff"):.5f;
    // blended layers (lashes, hair cards) are cut at half rather than drawn as solid shells
    else if(source.renderQueue>=2900)cutoff=.5f;
    m.SetFloat("_Cutoff",Mathf.Clamp(cutoff,0,.99f));
    figureMaterials[source]=m;
   }
   else figurePlain=m;
   return m;
  }
  void DestroyFigure()
  {
   foreach(var r in figureRenderers)if(r)r.enabled=false;
   figureRenderers.Clear();
   if(figureRoot){figureRoot.SetActive(false);ReleasePreviewObject(figureRoot);figureRoot=null;}
   foreach(var mesh in figureMeshes)if(mesh)ReleasePreviewObject(mesh);figureMeshes.Clear();
   figureParts.Clear();outlinePoints.Clear();outlineValid=false;
  }
  void ReleaseFigure()
  {
   DestroyFigure();figureSignature=null;
   foreach(var m in figureMaterials.Values)if(m)ReleasePreviewObject(m);figureMaterials.Clear();
   if(figurePlain){ReleasePreviewObject(figurePlain);figurePlain=null;}
  }
  /// The still figure's camera: level, in front of the copy (plus the player's orbit), the body from figureSpan.x to
  /// figureSpan.y of the picture's height.
  void FrameFigure()
  {
   var b=figureBounds;float h=Mathf.Max(.2f,b.size.y);
   float span=Mathf.Clamp(figureSpan.y-figureSpan.x,.3f,.98f);
   float tan=Mathf.Tan(figureFieldOfView*.5f*Mathf.Deg2Rad);
   float d=h/(2*span*tan);
   float eyeHeight=b.min.y+(figureSpan.y-.5f)*2*d*tan;
   var centre=new Vector3(b.center.x,eyeHeight,b.center.z);
   var dir=Quaternion.Euler(0,Yaw,0)*Vector3.forward;
   var root=figureRoot.transform;
   previewCamera.transform.SetPositionAndRotation(root.TransformPoint(centre+dir*d),Quaternion.LookRotation(root.TransformDirection(-dir),Vector3.up));
   previewCamera.nearClipPlane=Mathf.Max(.05f,d-b.extents.magnitude*2);previewCamera.farClipPlane=d+b.extents.magnitude*3;
   previewCamera.fieldOfView=figureFieldOfView;
  }
  // ---- hologram pass (Items page figure): every renderer of the colonist takes the hologram colour through its
  // property block for the figure camera's pass only; the block it had is put back afterwards (night actor lighting and
  // interiors keep spherical-harmonics values there).
  static readonly int[] HoloMaps={Shader.PropertyToID("_BaseMap"),Shader.PropertyToID("_MainTex"),Shader.PropertyToID("baseColorTexture")};
  static readonly int[] HoloColours={Shader.PropertyToID("_BaseColor"),Shader.PropertyToID("_Color"),Shader.PropertyToID("baseColorFactor")};
  static readonly int[] HoloGlow={Shader.PropertyToID("_EmissionColor"),Shader.PropertyToID("emissiveFactor")};
  static readonly int HoloMetal=Shader.PropertyToID("_Metallic"),HoloMetalGltf=Shader.PropertyToID("metallicFactor");
  readonly List<MaterialPropertyBlock> holoSaved=new List<MaterialPropertyBlock>();
  readonly List<bool> holoHad=new List<bool>();
  MaterialPropertyBlock holoWork;
  bool holoOn;
  void BeginHologram()
  {
   if(!Hologram||ShowingWeapon||ShowingFigure||holoOn)return;
   holoWork??=new MaterialPropertyBlock();
   var white=Texture2D.whiteTexture;var glow=hologramColour*hologramEmission;glow.a=1;
   for(int i=0;i<renderers.Count;i++)
   {
    while(holoSaved.Count<=i){holoSaved.Add(new MaterialPropertyBlock());holoHad.Add(false);}
    var r=renderers[i];if(!r){holoHad[i]=false;continue;}
    bool had=r.HasPropertyBlock();holoHad[i]=had;
    holoSaved[i].Clear();if(had)r.GetPropertyBlock(holoSaved[i]);
    holoWork.Clear();if(had)r.GetPropertyBlock(holoWork);
    foreach(var id in HoloMaps)holoWork.SetTexture(id,white);
    foreach(var id in HoloColours)holoWork.SetColor(id,hologramColour);
    foreach(var id in HoloGlow)holoWork.SetColor(id,glow);
    holoWork.SetFloat(HoloMetal,0);holoWork.SetFloat(HoloMetalGltf,0);
    r.SetPropertyBlock(holoWork);
   }
   holoOn=true;
  }
  void EndHologram()
  {
   if(!holoOn)return;
   for(int i=0;i<renderers.Count&&i<holoHad.Count;i++){var r=renderers[i];if(!r)continue;r.SetPropertyBlock(holoHad[i]?holoSaved[i]:null);}
   holoOn=false;
  }
  // ---- body-map anchors (ARMOUR page, 24 Nov 2026: the x-ray figure is replaced by this live colonist)
  // Each part is the mean of these bones (Meshy rig names), plus a world offset in metres.
  static readonly Dictionary<string,(string[] bones,Vector3 offset)> PartBones=new Dictionary<string,(string[],Vector3)>
  {
   {"head",(new[]{"Head"},new Vector3(0,.09f,0))},
   {"chest",(new[]{"Spine02","Spine01"},Vector3.zero)},
   {"arms",(new[]{"LeftArm","LeftForeArm"},Vector3.zero)},
   {"hands",(new[]{"LeftHand"},Vector3.zero)},
   {"storage",(new[]{"LeftShoulder","LeftArm"},new Vector3(0,.04f,0))},
   {"sling",(new[]{"RightShoulder","RightArm"},new Vector3(0,.04f,0))},
   {"belt",(new[]{"Hips","LeftUpLeg"},Vector3.zero)},
   {"legs",(new[]{"RightUpLeg","RightLeg"},Vector3.zero)},
   {"feet",(new[]{"LeftFoot"},Vector3.zero)},
  };
  readonly Dictionary<string,Transform> boneCache=new Dictionary<string,Transform>();
  Transform bonesRoot;
  Transform Bone(string name)
  {
   var root=player?(player.visual?player.visual:player.transform):null;if(!root)return null;
   if(root!=bonesRoot){boneCache.Clear();bonesRoot=root;}
   if(boneCache.TryGetValue(name,out var t)&&t)return t;
   t=null;foreach(var c in root.GetComponentsInChildren<Transform>(true))if(c.name==name){t=c;break;}
   boneCache[name]=t;return t;
  }
  /// Width / height of the colonist picture.
  public float Aspect{get{var t=Texture;var r=Hologram?figureResolution:resolution;return t?t.width/(float)t.height:r.x/(float)Mathf.Max(1,r.y);}}
  /// Where a body part (AnatomyLayout part name) is in the colonist picture: u right, v down, 0…1. False while the
  /// colonist is not shown or the rig lacks the bones.
  public bool TryPartPoint(string part,out Vector2 uv)
  {
   uv=default;
   if(!Active||ShowingWeapon||!previewCamera||!PartBones.TryGetValue(part??"",out var spec))return false;
   if(ShowingFigure)
   {
    if(!figureParts.TryGetValue(part,out var local))return false;
    var f=previewCamera.WorldToViewportPoint(figureRoot.transform.TransformPoint(local));
    if(f.z<=0)return false;
    uv=new Vector2(Mathf.Clamp01(f.x),Mathf.Clamp01(1-f.y));return true;
   }
   Vector3 sum=Vector3.zero;int n=0;
   foreach(var name in spec.bones){var b=Bone(name);if(b){sum+=b.position;n++;}}
   if(n==0)return false;
   var v=previewCamera.WorldToViewportPoint(sum/n+spec.offset);
   if(v.z<=0)return false;
   uv=new Vector2(Mathf.Clamp01(v.x),Mathf.Clamp01(1-v.y));return true;
  }
  public void Drag(float referencePixels){Yaw=Mathf.Repeat(Yaw+referencePixels*dragDegreesPerPixel+180,360)-180;}

  void LateUpdate(){if(Active)Frame();if(ItemActive)FrameItem();}
  /// Keeps the camera in front of the colonist (plus the player's orbit), framed head to toe.
  void Frame()
  {
   if(!previewCamera||!player)return;
   if(ShowingWeapon)
   {
    if(!weaponRoot)return;
    var weaponFocus=weaponBounds.center;float radius=Mathf.Max(.05f,weaponBounds.extents.magnitude);
    float aspect=Texture?Texture.width/(float)Texture.height:1;
    float half=Mathf.Atan(Mathf.Tan(fieldOfView*Mathf.Deg2Rad*.5f)*Mathf.Min(1,aspect));
    float range=radius/Mathf.Sin(half)*1.13f;
    FrameWeaponStudio(range,radius);
    var direction=Quaternion.Euler(0,Yaw,0)*new Vector3(.9f,.22f,1).normalized;
    previewCamera.transform.SetPositionAndRotation(weaponFocus+direction*range,Quaternion.LookRotation(-direction,Vector3.up));
    previewCamera.nearClipPlane=.01f;previewCamera.farClipPlane=Mathf.Max(10,range*3);previewCamera.fieldOfView=fieldOfView;return;
   }
   if(ShowingFigure){FrameFigure();return;}
   previewCamera.nearClipPlane=.1f;previewCamera.farClipPlane=100;
   var body=player.visual?player.visual:player.transform;
   var forward=Vector3.ProjectOnPlane(body.forward,Vector3.up);
   if(forward.sqrMagnitude<1e-4f)forward=Vector3.forward;
   forward=Quaternion.Euler(0,Yaw,0)*forward.normalized;
   var feet=player.transform.position;
   float lift=Hologram?figureCameraHeight:cameraHeight;
   var focus=feet+Vector3.up*(Hologram?figureFocusHeight:focusHeight);
   var eye=feet+forward*distance+Vector3.up*lift;
   previewCamera.transform.SetPositionAndRotation(eye,Quaternion.LookRotation(focus-eye,Vector3.up));
   previewCamera.fieldOfView=Hologram?figureFieldOfView:fieldOfView;
  }
  /// The colonist's own meshes (body, held pistol and mods): not effects, first-person arms or shadow-only proxies.
  void CollectRenderers()
  {
   renderers.Clear();sceneLights.Clear();
   if(!player)return;
   if(ShowingWeapon)
   {
    if(weaponRoot)renderers.AddRange(weaponRoot.GetComponentsInChildren<Renderer>(false));
    return;
   }
   if(ShowingFigure){renderers.AddRange(figureRenderers);return;}
   var body=player.visual?player.visual:player.transform;
   foreach(var r in body.GetComponentsInChildren<Renderer>(true))
   {
    if(!r||(excludeLayers.value&(1<<r.gameObject.layer))!=0||r is ParticleSystemRenderer||r is LineRenderer||r is TrailRenderer)continue;
    if(!authored.TryGetValue(r,out var mode))authored[r]=mode=r.shadowCastingMode;
    if(mode!=ShadowCastingMode.ShadowsOnly)renderers.Add(r);
   }
   if(muteNearbyLights)foreach(var l in FindObjectsByType<Light>(FindObjectsInactive.Exclude,FindObjectsSortMode.None))
    if(l&&l.type!=LightType.Directional&&System.Array.IndexOf(studioLights,l)<0&&System.Array.IndexOf(muteLights,l)<0)sceneLights.Add(l);
  }
  void Begin(ScriptableRenderContext context,Camera camera)
  {
   if(camera!=null&&itemCamera!=null&&camera==itemCamera){BeginItem();return;}
   if(camera!=previewCamera||!Active||swapped)return;
   savedLayers.Clear();savedShadows.Clear();savedEnabled.Clear();
   foreach(var r in renderers)
   {
    savedLayers.Add(r?r.gameObject.layer:0);savedShadows.Add(r?r.shadowCastingMode:ShadowCastingMode.On);savedEnabled.Add(r&&r.enabled);
    if(!r)continue;
    r.gameObject.layer=previewLayer;
    if(ShowingWeapon||ShowingFigure)r.enabled=true;
    // First person hides the colonist by leaving only its shadow; the preview shows it whole.
    if(r.shadowCastingMode==ShadowCastingMode.ShadowsOnly)r.shadowCastingMode=ShadowCastingMode.On;
   }
   savedMuted.Clear();
   foreach(var l in muteLights){savedMuted.Add(l&&l.enabled);if(l)l.enabled=false;}
   nearbyMuted.Clear();
   var at=ShowingWeapon?weaponBounds.center:player.transform.position+Vector3.up*.9f;
   foreach(var l in sceneLights)if(l&&l.enabled&&(l.transform.position-at).sqrMagnitude<(l.range+1.2f)*(l.range+1.2f)){l.enabled=false;nearbyMuted.Add(l);}
   SetStudio(true);
   swapped=true;
   BeginHologram();
  }
  void End(ScriptableRenderContext context,Camera camera)
  {
   if(camera!=null&&itemCamera!=null&&camera==itemCamera){RestoreItem();return;}
   if(camera==previewCamera)Restore();
  }
  void Restore()
  {
   EndHologram();
   if(!swapped)return;
   for(int i=0;i<renderers.Count&&i<savedLayers.Count;i++){var r=renderers[i];if(!r)continue;r.gameObject.layer=savedLayers[i];r.shadowCastingMode=savedShadows[i];if((ShowingWeapon||ShowingFigure)&&i<savedEnabled.Count)r.enabled=savedEnabled[i];}
   for(int i=0;i<muteLights.Length&&i<savedMuted.Count;i++)if(muteLights[i])muteLights[i].enabled=savedMuted[i];
   foreach(var l in nearbyMuted)if(l)l.enabled=true;
   nearbyMuted.Clear();
   SetStudio(false);
   swapped=false;
  }
  void SetStudio(bool on){foreach(var l in studioLights)if(l)l.enabled=on;}
 }
}
