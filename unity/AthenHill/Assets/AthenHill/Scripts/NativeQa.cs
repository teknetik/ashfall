using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 // Explicitly opt-in, development-player-only diagnostics. No command listener in releases.
 public class NativeQa:MonoBehaviour
 {
  string folder;GameSession session;AthenDebugBridge bridge;UIDocument document;CityAtmosphere atmosphere;
  ProfilerRecorder draws,tris,batches,setPass,mainThread,renderThread;
  ProfilerRecorder allocated;
  UnityEngine.Profiling.Recorder uiLayout;
  readonly List<object> samples=new List<object>();bool profiling;float nextSnapshot;
#if UNITY_EDITOR || DEBUG
  float nextDevState;
#endif
  readonly FrameTiming[] timings=new FrameTiming[1];
#if UNITY_EDITOR || DEBUG
  readonly NativeVisualReview visualReview=new NativeVisualReview();
  readonly NativeAssetReview assetReview=new NativeAssetReview();
#endif
  [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
  static void StartIfRequested()
  {
   if(!Debug.isDebugBuild)return;
   var args=Environment.GetCommandLineArgs();int index=Array.IndexOf(args,"--athen-qa");
   if(index<0||index+1>=args.Length)return;
   // Opt-in static capture jobs can render without desktop focus. Ordinary QA
   // and every release keep the normal focus policy; this does not inject input.
   if(Array.IndexOf(args,"--athen-qa-background")>=0)Application.runInBackground=true;
   var qa=new GameObject("Development QA").AddComponent<NativeQa>();qa.folder=Path.GetFullPath(args[index+1]);Directory.CreateDirectory(qa.folder);
  }
  void Start()
  {
   session=FindAnyObjectByType<GameSession>();bridge=FindAnyObjectByType<AthenDebugBridge>();atmosphere=FindAnyObjectByType<CityAtmosphere>();
   // The HUD document explicitly (24 Nov 2026): the Anchor workspace is a second UIDocument.
   var hud=FindAnyObjectByType<CityHud>();document=hud?hud.GetComponent<UIDocument>():FindAnyObjectByType<UIDocument>();
   AnchorQa.Folder=folder;
   draws=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Draw Calls Count");tris=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count");batches=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Batches Count");setPass=ProfilerRecorder.StartNew(ProfilerCategory.Render,"SetPass Calls Count");mainThread=ProfilerRecorder.StartNew(ProfilerCategory.Internal,"Main Thread");renderThread=ProfilerRecorder.StartNew(ProfilerCategory.Internal,"Render Thread");
   // Respect the player’s video settings during settings and performance QA.
   Write("environment.json",new{unity=Application.unityVersion,os=SystemInfo.operatingSystem,gpu=SystemInfo.graphicsDeviceName,api=SystemInfo.graphicsDeviceType.ToString(),driver=SystemInfo.graphicsDeviceVersion,cpu=SystemInfo.processorType,graphicsMemoryMB=SystemInfo.graphicsMemorySize>0?(int?)SystemInfo.graphicsMemorySize:null,systemMemoryMB=SystemInfo.systemMemorySize>0?(int?)SystemInfo.systemMemorySize:null,quality=QualitySettings.names[QualitySettings.GetQualityLevel()],width=Screen.width,height=Screen.height,vsync=QualitySettings.vSyncCount,targetFrameRate=Application.targetFrameRate,drawCounter=draws.Valid,triangleCounter=tris.Valid,mainThreadCounter=mainThread.Valid,renderThreadCounter=renderThread.Valid,actorCount=FindObjectsByType<ActorAnimation>().Length,runInBackground=Application.runInBackground,isBatchMode=Application.isBatchMode});
  }
  void Write(string name,object value){var path=Path.Combine(folder,name);File.WriteAllText(path+".tmp",JsonConvert.SerializeObject(value,Formatting.Indented));if(File.Exists(path))File.Replace(path+".tmp",path,null);else File.Move(path+".tmp",path);}
  void Update()
  {
#if UNITY_EDITOR || DEBUG
   if(visualReview.HudHidden&&session.State!=CityState.Dialogue)visualReview.SetHudHidden(document,session,false);
   assetReview.Tick();
#endif
   string path=Path.Combine(folder,"command.json");
   if(File.Exists(path))
   {
    string commandId=null;bool commandFailed=false;
    try
    {
     var j=JObject.Parse(File.ReadAllText(path));File.Delete(path);
     commandId=ReadCommandId(j);
     if(commandId==null){Write("ack.json",new{id=(string)null,success=false,error=new{code="bad_id",message="Command id must be 1–64 ASCII letters, digits, _ or -."}});return;}
     switch((string)j["action"])
     {
      case "memorySnapshot":Write("memory.json",MemorySnapshot());break;
      case "populationSnapshot":Write("population.json",WardPopulationRoster.NativeSnapshot());break;
#if UNITY_EDITOR || DEBUG
      case "residentTrafficReview":Write("resident-traffic-review.json",WardPopulationRoster.PrepareTrafficReview());bridge.View("Resident traffic review camera");break;
#endif
      case "vehicleState":Write("vehicle-state.json",KaraveenVehicleQa.State());break;
      case "goto":bridge.Goto((string)j["landmark"]);break;
      case "view":
#if UNITY_EDITOR || DEBUG
       assetReview.Cancel();
#endif
       bridge.View((string)j["camera"]);break;
      case "reset":
#if UNITY_EDITOR || DEBUG
       assetReview.Cancel();
#endif
       bridge.ResetPlayer();break;
      case "cameraYaw":bridge.follow.yaw=(float)j["yaw"];break;
      case "cameraPitch":bridge.follow.pitch=(float)j["pitch"];break;
      case "cameraBoom":bridge.follow.boom=(float)j["boom"];break;
      // Field Supply QA (5 Oct 2026): the city has no damage source, so medkits are checked against a measured wound
      case "damage":{var pc=session.player.GetComponent<PlayerCombat>();if(pc&&pc.Health)pc.Health.Damage((float)j["amount"],pc.transform.position);break;}
      case "setActive":   // cost bisection (3 Oct 2026): switch scene objects whose name starts with a prefix on/off
      {
       string prefix=(string)j["prefix"];bool on=(bool)j["active"];int n=0;
       foreach(var g in Resources.FindObjectsOfTypeAll<GameObject>())
        if(g.scene.IsValid()&&g.name.StartsWith(prefix)&&g.activeSelf!=on){g.SetActive(on);n++;}
       Write("set-active.json",new{prefix,active=on,changed=n});break;
      }
      case "heal":{var pc=session.player.GetComponent<PlayerCombat>();if(Debug.isDebugBuild&&pc&&pc.Health&&pc.Health.Alive)pc.Health.SetCurrent(pc.Health.max);break;}
      case "capture":ScreenCapture.CaptureScreenshot(Path.Combine(folder,Path.GetFileName((string)j["name"])+".png"));break;
      case "profileStart":
       samples.Clear();
       allocated.Dispose();
       allocated=ProfilerRecorder.StartNew(ProfilerCategory.Memory,"GC Allocated In Frame");
       uiLayout=UnityEngine.Profiling.Recorder.Get("LayoutUpdater.ComputeLayout");
       if(uiLayout.isValid)uiLayout.enabled=true;
       profiling=true;
       break;
      case "profileStop":
       profiling=false;
       if(allocated.Valid)allocated.Stop();
       if(uiLayout!=null&&uiLayout.isValid)uiLayout.enabled=false;
       Write("profile.json",samples);
       break;
      case "uiSnapshot":UiSnapshot();break;
      case "settingsSnapshot":Write("settings.json",new{sound=session.Settings.Sound,video=session.Settings.Video,draft=session.Settings.Draft,previewing=session.Settings.Previewing,remaining=session.Settings.SecondsRemaining,renderScale=session.Settings.Pipeline.renderScale,msaa=session.Settings.Pipeline.msaaSampleCount,shadowDistance=session.Settings.Pipeline.shadowDistance,shadowResolution=session.Settings.Pipeline.mainLightShadowmapResolution,shadowCascades=session.Settings.Pipeline.shadowCascadeCount,cascade4Split=new[]{session.Settings.Pipeline.cascade4Split.x,session.Settings.Pipeline.cascade4Split.y,session.Settings.Pipeline.cascade4Split.z},textureLimit=QualitySettings.globalTextureMipmapLimit,vSync=QualitySettings.vSyncCount,frameLimit=Application.targetFrameRate,postProcessing=FindAnyObjectByType<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>().renderPostProcessing,track=FindAnyObjectByType<CityAudio>().CurrentTrack,transitions=FindAnyObjectByType<CityAudio>().MusicTransitions,timeScale=Time.timeScale});break;
      case "actorSnapshot":Write("actors.json",ActorDiagnostics.Snapshot());break;
      case "motionStart":ActorMotionTrace.Begin(session.player);break;
      case "motionStop":Write("motion.json",ActorMotionTrace.End());break;
      // Showcase camera (19 Nov 2026): state is in snapshot.json under "showcase".
      case "photoMode":ShowcaseQa.SetPhotoMode((bool)j["open"]);break;
      case "photoCapture":ShowcaseQa.Capture();break;
      case "conversationCamera":ConversationCamera.Enabled=(bool)j["enabled"];break;
      case "mapOpen":WorldMapQa.SetOpen(session,(bool)j["open"]);break;   // world map (19 Nov 2026): state under "map"
#if UNITY_EDITOR || DEBUG
      case "reviewHud":visualReview.SetHudHidden(document,session,(bool)j["hidden"]);Write("visual-review-state.json",visualReview.Snapshot());break;
      case "reviewTree":visualReview.Tree(session,j);Write("visual-review-state.json",visualReview.Snapshot());break;
      case "reviewTreeShadow":visualReview.TreeShadow(j);Write("visual-review-state.json",visualReview.Snapshot());break;
      case "reviewReset":assetReview.Cancel();bridge.View("follow");visualReview.Restore();Write("visual-review-state.json",visualReview.Snapshot());break;
      case "reviewAssetPass":assetReview.Begin(bridge,j);Write("asset-review-state.json",assetReview.Snapshot());break;
      case "reviewAssetState":Write("asset-review-state.json",assetReview.Snapshot());break;
      case "timeSet":NativeTimeDiagnostics.Clock().SetHour((float)j["hour"]);break;
      case "timePause":NativeTimeDiagnostics.Clock().Paused=(bool)j["paused"];break;
      case "timeSpeed":NativeTimeDiagnostics.Clock().SetSpeed((float)j["speed"]);break;
      case "timeReset":NativeTimeDiagnostics.Clock().ResetToAuthoredDefault();break;
      case "timeState":Write("time-state.json",NativeTimeDiagnostics.Snapshot());break;
      case "barkSnapshot":Write("barks.json",BarkDirector.Qa(session));break;   // NPC life (19 Nov 2026)
      case "barkReset":{var bd=session.GetComponent<BarkDirector>();if(bd)bd.QaReset();break;}
      case "barkCaptions":BarkDirector.CaptionsEnabled=(bool)j["on"];break;
      case "mapDiscover":WorldMapQa.Discover(session,(string)j["site"]);break;
      // Interface (19 Nov 2026): state is in snapshot.json under "hud". Saved like the Settings choice (QA prefix).
      case "interfaceMode":{var mode=(string)j["mode"];session.Settings.Interface.mode=mode=="adaptive"?(int)InterfaceMode.Adaptive:mode=="full"?(int)InterfaceMode.Full:throw new ArgumentException("mode must be full or adaptive");session.Settings.SaveInterface();break;}
      // Settings > Interface text (Compact / Larger) for the HUD checks (capture_hud_native.py); CityHud follows it on its next refresh.
      case "largeText":{session.Settings.Interface.largeText=(bool)j["on"];session.Settings.SaveInterface();break;}
      // The scan card's stills (a3-hud task 3): frame a colonist's face or a droid with the main camera, the HUD hidden,
      // and capture in the same frame (capture_hud_native.py HUD_PHASE=stills; Resources/Interface/ScanStills/README.md).
      case "hudStill":HudStill(j);break;
#endif
      case "resize":Screen.SetResolution((int)j["width"],(int)j["height"],FullScreenMode.Windowed);break;
      case "quit":Application.Quit();break;
      default:
#if UNITY_EDITOR || DEBUG
       if(((string)j["action"])?.StartsWith("dev.",StringComparison.Ordinal)==true)
       {
        var result=DevBridgeCommands.Execute(j,session,FindAnyObjectByType<BermsTutorial>(),FindAnyObjectByType<CityTimeOfDay>());
        if(!result.success){Write("ack.json",new{id=commandId,success=false,error=new{code=result.code,message=result.message}});commandFailed=true;WriteDevState();break;}
        WriteDevState();break;
       }
#endif
       throw new ArgumentException("Unknown QA operation");
     }
     if(!commandFailed)Write("ack.json",new{id=commandId,success=true});
    }
    catch(Exception e){if(File.Exists(path))File.Delete(path);Write("ack.json",new{id=commandId,success=false,error=new{code="command_error",message=e.Message}});Write("qa-error.json",new{id=commandId,error=e.ToString()});Debug.LogException(e);}
   }
   if(Time.unscaledTime>=nextSnapshot){nextSnapshot=Time.unscaledTime+.1f;Snapshot();}
#if UNITY_EDITOR || DEBUG
   if(Time.unscaledTime>=nextDevState){nextDevState=Time.unscaledTime+.5f;WriteDevState();}
#endif
  }
  static string ReadCommandId(JObject j)
  {
#if UNITY_EDITOR || DEBUG
   return DevBridgeCommands.ReadId(j);
#else
   var t=j?["id"];var id=t?.Type==JTokenType.String?(string)t:null;
   return !string.IsNullOrEmpty(id)&&id.Length<=64&&id.All(c=>c>='a'&&c<='z'||c>='A'&&c<='Z'||c>='0'&&c<='9'||c=='_'||c=='-')?id:null;
#endif
  }
#if UNITY_EDITOR || DEBUG
  void WriteDevState(){Write("dev-state.json",DevBridgeCommands.State(session));}
  /// {"action":"hudStill","kind":"list"} writes hud-stills.json (the colonists and the live droids, with the still keys);
  /// "npc" with "npc" (its definition id), or "droid" with "droid" (its display name): the follow camera is held (FixedView) in front of that colonist's face or
  /// that droid, the HUD hidden, and "name" (when given) is captured this frame; "end" gives the HUD and the follow
  /// camera back. "fov" (degrees, default 22) and "yaw" (degrees round the subject, default 0) frame it.
  void HudStill(JObject j)
  {
   string kind=(string)j["kind"];
   var hudRoot=document.rootVisualElement.Q("hud");
   if(kind=="list")
   {
    float[] P(Vector3 v)=>new[]{v.x,v.y,v.z};
    Write("hud-stills.json",new
    {
     colonists=session.npcs.Where(n=>n&&n.definition!=null).Select(n=>new{id=n.definition.id,name=n.definition.displayName,key=OcularStills.ColonistKey(n.definition.id),position=P(n.transform.position)}).ToArray(),
     droids=FeralDroid.Active.Where(d=>d&&d.Health&&d.Health.Alive).Select(d=>new{name=d.displayName,key=OcularStills.DroidKey(d.displayName),position=P(d.transform.position)}).ToArray()
    });
    return;
   }
   if(kind=="end"){if(hudRoot!=null)hudRoot.style.visibility=StyleKeyword.Null;bridge.View("follow");return;}
   Vector3 focus,facing;float size;
   if(kind=="npc")
   {
    string id=(string)j["npc"];   // not "id": that is the command's own id
    var npc=session.npcs.FirstOrDefault(n=>n&&n.definition!=null&&n.definition.id==id);
    if(!npc)throw new ArgumentException("No colonist "+id);
    Transform head=null;
    foreach(var t in npc.GetComponentsInChildren<Transform>())
     if(string.Equals(t.name,"Head",StringComparison.OrdinalIgnoreCase)||t.name.EndsWith(":Head",StringComparison.OrdinalIgnoreCase)){head=t;break;}
    focus=head?head.position+Vector3.up*.07f:npc.transform.position+Vector3.up*1.62f;
    facing=npc.transform.forward;size=.62f;
   }
   else if(kind=="droid")
   {
    string name=(string)j["droid"];var from=bridge.follow.transform.position;
    var d=FeralDroid.Active.Where(x=>x&&x.Health&&x.Health.Alive&&x.displayName==name).OrderBy(x=>Vector3.Distance(x.transform.position,from)).FirstOrDefault();
    if(!d)throw new ArgumentException("No live droid "+name);
    var feet=d.transform.position;var top=d.BarAnchor;
    focus=Vector3.Lerp(feet,top,.48f);size=Mathf.Max(.7f,(top.y-feet.y)*1.05f);facing=d.transform.forward;
   }
   else throw new ArgumentException("hudStill kind must be list, npc, droid or end");
   float fov=j["fov"]!=null?(float)j["fov"]:22,yaw=j["yaw"]!=null?(float)j["yaw"]:0;
   facing.y=0;facing=facing.sqrMagnitude>1e-4f?facing.normalized:Vector3.forward;
   facing=Quaternion.Euler(0,yaw,0)*facing;
   float dist=size*.5f/Mathf.Tan(fov*.5f*Mathf.Deg2Rad);
   var pos=focus+facing*dist+Vector3.up*size*.04f;
   var follow=bridge.follow;follow.FixedView=true;
   follow.transform.SetPositionAndRotation(pos,Quaternion.LookRotation(focus-pos,Vector3.up));
   follow.GetComponent<Camera>().fieldOfView=fov;
   if(hudRoot!=null)hudRoot.style.visibility=Visibility.Hidden;
   var file=(string)j["name"];
   if(!string.IsNullOrEmpty(file))ScreenCapture.CaptureScreenshot(Path.Combine(folder,Path.GetFileName(file)+".png"));
  }
#endif
  static object MemorySnapshot()
  {
   // Unity counters are separate from OS process RSS and driver VRAM residency.
   // A zero in this nonempty scene is reported as unavailable, not zero cost.
   long allocated=UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong();
   long reserved=UnityEngine.Profiling.Profiler.GetTotalReservedMemoryLong();
   ulong current=Texture.currentTextureMemory,desired=Texture.desiredTextureMemory,total=Texture.totalTextureMemory;
   return new{utc=DateTime.UtcNow.ToString("O"),frame=Time.frameCount,
    unityAllocatedBytes=allocated>0?(long?)allocated:null,unityReservedBytes=reserved>0?(long?)reserved:null,
    textureCurrentBytes=current>0?(ulong?)current:null,textureDesiredBytes=desired>0?(ulong?)desired:null,textureFullResolutionBytes=total>0?(ulong?)total:null,
    streamingMipmapsActive=QualitySettings.streamingMipmapsActive,
    scope="Unity allocator and texture counters only. Full-resolution texture memory is theoretical Texture2D/cubemap cost, not total GPU residency. Compare OS RSS and driver VRAM separately; null means unavailable."};
  }
  void LateUpdate()
  {
   FrameTimingManager.CaptureFrameTimings();
   if(!profiling)return;
   uint count=FrameTimingManager.GetLatestTimings(1,timings);
   samples.Add(new{dt=Time.unscaledDeltaTime,allocatedBytes=allocated.Valid?allocated.LastValue:-1,layoutPasses=uiLayout!=null&&uiLayout.isValid?uiLayout.sampleBlockCount:-1,draws=draws.Valid?draws.LastValue:-1,tris=tris.Valid?tris.LastValue:-1,batches=batches.Valid?batches.LastValue:-1,setPass=setPass.Valid?setPass.LastValue:-1,mainMs=mainThread.Valid?mainThread.LastValue/1e6:-1,renderMs=renderThread.Valid?renderThread.LastValue/1e6:-1,cpuMs=count>0?timings[0].cpuFrameTime:-1,gpuMs=count>0?timings[0].gpuFrameTime:-1,state=session.State.ToString(),speed=session.player.Speed});
  }
  void Snapshot()
  {
   var p=session.player;var sound=FindAnyObjectByType<CityAudio>();var combat=FindAnyObjectByType<PlayerCombat>();var tutorial=FindAnyObjectByType<BermsTutorial>();
   var crafting=session.GetComponent<CraftingSession>();var model=crafting?crafting.Model:null;var orders=session.GetComponent<FieldOrders>();
   Write("crafting.json",new{knownRecipes=model?.KnownRecipes.ToArray(),gripSlot=model?.Loadout.Fitted("grip"),slots=model?.Loadout.FittedMods.ToDictionary(x=>x.Key,x=>x.Value),stats=combat?(object)combat.Stats:null,recoilBase=model?.BaseRecoil,recoilFinal=model?.RecoilStat,lastKickDegrees=combat?combat.LastKickDegrees:0,crafts=model?.Crafts,lootEvents=crafting?crafting.LootEvents:0,lastLoot=crafting?crafting.LastLoot:null,tutorialStep=orders?orders.LegacyGripStep:null,fieldOrder=orders&&orders.Ready?orders.Progress.Index:-1,orderStage=orders?orders.Stage.ToString():null,objective=orders?orders.Objective:null,fabricatorOpen=session.State==CityState.Fabricator,caches=SalvageCache.Active.Where(c=>c).Select(c=>new{position=new[]{c.transform.position.x,c.transform.position.y,c.transform.position.z},stacks=c.Contents!=null?c.Contents.Stacks.Count:0,source=c.Source}).ToArray(),craftJob=model?.Job!=null?new{recipeId=model.Job.recipeId,seconds=model.Job.seconds,progress=model.Job.Progress(Time.time),remaining=model.Job.Remaining(Time.time)}:null,bench=CraftQa.Snapshot(crafting,combat)});
   var mouse=UnityEngine.InputSystem.Mouse.current;
   if(mouse!=null&&document.rootVisualElement.panel!=null)
   {
    var screen=mouse.position.ReadValue();screen.y=Screen.height-screen.y;
    var panelPoint=RuntimePanelUtils.ScreenToPanel(document.rootVisualElement.panel,screen);
    var picked=document.rootVisualElement.panel.Pick(panelPoint);
    var slot=document.rootVisualElement.Q<Button>("slot1");
    // anchor: the Anchor workspace's own pick through the tilted surface (24 Nov 2026); where it is on the surface and the
    // pointer is accepted the workspace wins the click over the HUD element in "picked".
    Write("pointer.json",new{screenX=screen.x,screenY=screen.y,panelX=panelPoint.x,panelY=panelPoint.y,picked=picked?.name,pickedType=picked?.GetType().Name,overUi=session.input.PointerOverUi?.Invoke(),slotBounds=new[]{slot.worldBound.x,slot.worldBound.y,slot.worldBound.width,slot.worldBound.height},anchor=AnchorQa.Pointer(screen)});
   }
   var wrist=session.GetComponent<LatticeWristVisuals>();
   Write("snapshot.json",new{lattice=session.Device!=null?new{bootSeen=session.Device.BootSeen,
    used=session.Device.CapacityUsed,max=session.Device.CapacityMax,
    minimap=session.Device.Has(LatticeCapability.Minimap),wrist=wrist?wrist.NativeSnapshot():null}:null,atmosphere=atmosphere?new{windTime=Shader.GetGlobalFloat("_AthenAtmosphereTime"),dustParticles=atmosphere.driftingDust?atmosphere.driftingDust.particleCount:0,dustPlaying=atmosphere.driftingDust&&atmosphere.driftingDust.isPlaying}:null,weather=WeatherDirector.QaSnapshot(),frame=Time.frameCount,width=Screen.width,height=Screen.height,session=new{state=session.State.ToString(),session.visitedHill,spoken=session.Spoken.ToArray(),session.boughtFlask,session.soldScrap,session.linked,session.muted,session.reducedMotion,session.notice,radio=session.RadioLine.Text,radioSpeaker=session.RadioLine.Speaker,radioQueued=session.RadioLine.Pending,session.selectedDestination,gridProgress=session.GridProgress,credits=session.Shop?.Credits,quantities=session.catalog.items.ToDictionary(i=>i.id,i=>session.Shop?.Quantity(i.id)),focused=AnchorQa.Focused(document)?.name},player=new{position=new[]{p.transform.position.x,p.transform.position.y,p.transform.position.z},grounded=p.Grounded,speed=p.Speed},footsteps=p.GetComponent<FootstepAudio>()?new{p.GetComponent<FootstepAudio>().StepCount,p.GetComponent<FootstepAudio>().LandCount,surface=p.GetComponent<FootstepAudio>().LastSurface.ToString(),clip=p.GetComponent<FootstepAudio>().LastClip,under=p.GetComponent<FootstepAudio>().Surface().ToString()}:null,guards=FindObjectsByType<ActorLookAt>(FindObjectsSortMode.None).Select(l=>new{name=l.actor?l.actor.name:l.name,l.Focused,clip=l.actor?l.actor.CurrentClip:null}).ToArray(),audio=sound?new{sound.StepCount,sound.ClickCount,sound.TradeCount,sound.UnavailableCount,sound.TravelOpenCount,sound.TravelLinkCount,paused=AudioListener.pause,volume=AudioListener.volume,sources=FindObjectsByType<AudioSource>().OrderBy(a=>a.name).Select(a=>new{name=a.name,clip=a.clip?a.clip.name:null,playing=a.isPlaying,time=a.clip?a.time:0,a.volume,a.spatialBlend,a.loop,group=a.outputAudioMixerGroup?a.outputAudioMixerGroup.name:null}).ToArray()}:null,camera=new{yaw=bridge.follow.yaw,pitch=bridge.follow.pitch,boom=bridge.follow.boom,distance=bridge.follow.Distance,firstPerson=bridge.follow.FirstPerson,playerHidden=bridge.follow.PlayerHidden,position=new[]{bridge.follow.transform.position.x,bridge.follow.transform.position.y,bridge.follow.transform.position.z},overlaps=Physics.OverlapSphere(bridge.follow.transform.position,.20f,bridge.follow.worldMask,QueryTriggerInteraction.Ignore).Select(x=>x.name).ToArray()},interaction=new{prompt=session.Prompt,npc=session.ActiveNpc?session.ActiveNpc.definition.displayName:null,node=session.State==CityState.Dialogue?session.dialogueNode:null,choices=session.State==CityState.Dialogue?session.Choices.Select(c=>c.label).ToArray():null,station=session.ActiveStation?session.ActiveStation.title:null,shop=session.State==CityState.Shop?session.ActiveShop.title:null,flags=session.Flags.ToArray()},combat=combat?new{combat.hasPistol,combat.Armed,combat.Aiming,combat.Nano,nanoOverclocked=combat.Overclocked,combat.ShotsFired,feel=CombatFeelQa.State(combat),rifleHands=RifleHandsQa.State(combat),activeSlot=combat.ActiveSlot,weaponId=combat.Loadout?.WeaponId,hasRifle=combat.HasRifle,rifleShown=combat.heldRifle&&combat.heldRifle.activeInHierarchy,pistolShown=combat.heldPistol&&combat.heldPistol.activeInHierarchy,wornArmour=combat.GetComponent<PlayerArmourVisuals>()?combat.GetComponent<PlayerArmourVisuals>().Worn():new string[0],wornGear=combat.GetComponent<PlayerGearVisuals>()?combat.GetComponent<PlayerGearVisuals>().Worn():new string[0],gearEquipped=combat.Character!=null?new{storage=combat.Character.Equipped("storage"),belt=combat.Character.Equipped("belt"),chest=combat.Character.Equipped("armour_chest"),storageMods=GearMods(combat.Character,"storage"),beltMods=GearMods(combat.Character,"belt")}:null,downs=combat.Downs,viewModelVisible=combat.viewModel&&combat.viewModel.Visible,rifleViewModelVisible=combat.rifleViewModel&&combat.rifleViewModel.Visible,viewModelAim=combat.viewModel?combat.viewModel.AimBlend:0,viewModelFlashes=combat.viewModel&&combat.viewModel.flash?combat.viewModel.flash.Flashes:0,thirdPersonFlashes=combat.thirdPersonFlash?combat.thirdPersonFlash.Flashes:0,aimPoseWeight=combat.GetComponent<PlayerWeaponPose>()?combat.GetComponent<PlayerWeaponPose>().Weight:0,health=combat.Health.Current,step=tutorial?tutorial.Step.ToString():null,targets=tutorial?tutorial.TargetsDown:0,objective=tutorial?tutorial.Objective:null,lockerEnabled=tutorial&&tutorial.locker&&tutorial.locker.enabled,enemies=FeralDroid.Active.Where(d=>d).Select(d=>new{d.displayName,state=d.State.ToString(),alive=d.Health.Alive,health=d.Health.Current,bolts=d.BoltsFired,position=new[]{d.transform.position.x,d.transform.position.y,d.transform.position.z}}).ToArray()}:null,fps=bridge.fps,draws=draws.Valid?draws.LastValue:-1,triangles=tris.Valid?tris.LastValue:-1,cursor=new{lockState=UnityEngine.Cursor.lockState.ToString(),visible=UnityEngine.Cursor.visible,looking=session.input.Looking,freed=session.input.CursorFreed},pip=PipCompanion.Qa(),hotbar=HomeQa.Hotbar(session),journal=HomeQa.Journal(session),home=HomeQa.Home(session),barks=BarkDirector.Qa(session),showcase=ShowcaseQa.State(),hud=CityHud.Qa(),map=WorldMapQa.State(session),assembly=AssemblyQa.SafeSnapshot(),burn=BurnQa.State(session),anchor=AnchorQa.State()});
  }
  void UiSnapshot()
  {
   var elements=new List<object>();
   // HUD document (a3-hud, verify-1 #15): "bounds" and "fontSize" are panel units (panelWidth x panelHeight, the
   // 1920 x 1080 reference scaled to the window); "screen" and "screenFontSize" are the same in window pixels (width x
   // height), so a 1280 x 720 snapshot can be measured against its own frame without guessing the scale.
   var panelBox=document.rootVisualElement.panel.visualTree.worldBound;
   float sx=panelBox.width>1?Screen.width/panelBox.width:1,sy=panelBox.height>1?Screen.height/panelBox.height:1;
   void Visit(VisualElement e,bool ancestorsVisible)
   {
    bool visible=ancestorsVisible&&e.resolvedStyle.display!=DisplayStyle.None&&e.resolvedStyle.visibility==Visibility.Visible;
    var b=e.worldBound;
    if(!string.IsNullOrEmpty(e.name)||e is TextElement)elements.Add(new{name=e.name,type=e.GetType().Name,visible,enabled=e.enabledInHierarchy,e.focusable,e.tabIndex,e.delegatesFocus,text=(e as TextElement)?.text,value=(e as DropdownField)?.value,choices=(e as DropdownField)?.choices,bounds=new[]{b.x,b.y,b.width,b.height},fontSize=e.resolvedStyle.fontSize,classes=e.GetClasses().ToArray(),hasBackground=e.resolvedStyle.backgroundImage.texture!=null,screen=new[]{(b.x-panelBox.x)*sx,(b.y-panelBox.y)*sy,b.width*sx,b.height*sy},screenFontSize=e.resolvedStyle.fontSize*sy,opacity=e.resolvedStyle.opacity});
    foreach(var child in e.hierarchy.Children())Visit(child,visible);
   }
   Visit(document.rootVisualElement.panel.visualTree,true);
   // The Anchor workspace (24 Nov 2026): elements hosted in its panel carry "panel":"anchor", their bounds in that
   // panel's units, "screen" (the bounding box in window pixels, top-left origin, of the element's rectangle projected
   // through the tilted surface) and "screenCenter" (the exact projected centre; click there). "visible" also needs the
   // surface shown and the pointer accepted (before that, clicks fall through to the HUD).
   // review-2 finding 19 (25 Nov 2026): "visible" says nothing about a scroll viewport clipping the element, which is how a
   // click meant for a socket below the fold went to the footer. "inView" is whether the element's centre (where
   // screenCenter clicks) lies inside every ancestor that clips (a ScrollView's viewport, or overflow hidden), and
   // "viewBounds" the part of its rectangle left visible by them (panel units; null when nothing clips it).
   void VisitAnchor(VisualElement e,bool ancestorsVisible,Rect clip,bool clipped)
   {
    bool visible=ancestorsVisible&&e.resolvedStyle.display!=DisplayStyle.None&&e.resolvedStyle.visibility==Visibility.Visible;
    var b=e.worldBound;
    if(!string.IsNullOrEmpty(e.name)||e is TextElement)
    {
     AnchorQa.Project(b,out var screen,out var screenCenter);
     var seen=clipped?Rect.MinMaxRect(Mathf.Max(b.xMin,clip.xMin),Mathf.Max(b.yMin,clip.yMin),Mathf.Min(b.xMax,clip.xMax),Mathf.Min(b.yMax,clip.yMax)):b;
     bool inView=!clipped||clip.Contains(b.center);
     float[] viewBounds=clipped?new[]{seen.x,seen.y,Mathf.Max(0,seen.width),Mathf.Max(0,seen.height)}:null;
     elements.Add(new{name=e.name,type=e.GetType().Name,visible=visible&&AnchorQa.SurfaceVisible,enabled=e.enabledInHierarchy,e.focusable,e.tabIndex,e.delegatesFocus,text=(e as TextElement)?.text,value=(e as DropdownField)?.value,choices=(e as DropdownField)?.choices,bounds=new[]{b.x,b.y,b.width,b.height},fontSize=e.resolvedStyle.fontSize,classes=e.GetClasses().ToArray(),hasBackground=e.resolvedStyle.backgroundImage.texture!=null,panel="anchor",screen,screenCenter,inView,viewBounds});
    }
    bool clips=e.ClassListContains(ScrollView.viewportUssClassName)||e.style.overflow.keyword==StyleKeyword.Undefined&&e.style.overflow.value==Overflow.Hidden;
    var childClip=clip;bool childClipped=clipped;
    if(clips)
    {
     childClip=clipped?Rect.MinMaxRect(Mathf.Max(b.xMin,clip.xMin),Mathf.Max(b.yMin,clip.yMin),Mathf.Min(b.xMax,clip.xMax),Mathf.Min(b.yMax,clip.yMax)):b;
     childClipped=true;
    }
    foreach(var child in e.hierarchy.Children())VisitAnchor(child,visible,childClip,childClipped);
   }
   var anchorPanel=AnchorQa.HostedPanel();
   if(anchorPanel!=null)VisitAnchor(anchorPanel.visualTree,true,default,false);
   Write("ui-layout.json",new{width=Screen.width,height=Screen.height,panelWidth=panelBox.width,panelHeight=panelBox.height,units="width and height: window pixels. HUD elements: bounds and fontSize in panel units (panelWidth x panelHeight), screen and screenFontSize in window pixels. Anchor elements (panel \"anchor\"): bounds in the workspace panel's units, screen and screenCenter in window pixels.",state=session.State.ToString(),focused=AnchorQa.Focused(document)?.name,modalTabStops=UiNavigation.TabStops(AnchorQa.Modal(document)).Select(e=>e.name).ToArray(),elements});
  }
  void OnDestroy(){
#if UNITY_EDITOR || DEBUG
   visualReview.Restore();
#endif
   if(uiLayout!=null&&uiLayout.isValid)uiLayout.enabled=false;
   allocated.Dispose();draws.Dispose();tris.Dispose();batches.Dispose();setPass.Dispose();mainThread.Dispose();renderThread.Dispose();}
#if UNITY_EDITOR || DEBUG
    public static class NativeTimeDiagnostics
    {
        public static CityTimeOfDay Clock()
        {
            if (!Application.isEditor && !Debug.isDebugBuild) throw new InvalidOperationException("Time diagnostics require a development player.");
            var clock = UnityEngine.Object.FindAnyObjectByType<CityTimeOfDay>();
            if (!clock || !clock.isActiveAndEnabled) throw new InvalidOperationException("No active authored day/night controller.");
            return clock;
        }
        public static object Snapshot()
        {
            var clock = Clock(); var reflections = clock.reflections;
            var menu = UnityEngine.Object.FindAnyObjectByType<DeveloperTimeMenu>();
            var sunDirection = -clock.keyLight.transform.forward;
            return new
            {
                hour = clock.Hour, paused = clock.Paused, speed = clock.Speed, clock.PreviewWhilePaused, clock.ReducedMotionSpeedLimited,
                defaultHour = clock.profile.defaultHour, cycleMinutes = clock.profile.realMinutesPerCycle,
                lampStrength = clock.LampStrength, sunVisibility = clock.SunVisibility, menuOpen = menu && menu.IsOpen,
                sunIntensity = clock.keyLight.intensity, sunDirection = new[] { sunDirection.x, sunDirection.y, sunDirection.z },
                skyShader = RenderSettings.skybox ? RenderSettings.skybox.shader.name : "",
                skySunVisibility = RenderSettings.skybox && RenderSettings.skybox.HasProperty("_SunVisibility") ? RenderSettings.skybox.GetFloat("_SunVisibility") : -1,
                postExposure = clock.CurrentFrame.postExposure,
                ambient = new {
                    mode = RenderSettings.ambientMode.ToString(), intensity = RenderSettings.ambientIntensity,
                    sky = new[] { RenderSettings.ambientSkyColor.r, RenderSettings.ambientSkyColor.g, RenderSettings.ambientSkyColor.b },
                    equator = new[] { RenderSettings.ambientEquatorColor.r, RenderSettings.ambientEquatorColor.g, RenderSettings.ambientEquatorColor.b },
                    ground = new[] { RenderSettings.ambientGroundColor.r, RenderSettings.ambientGroundColor.g, RenderSettings.ambientGroundColor.b }
                },
                skyFill = clock.skyFill ? new {
                    clock.skyFill.enabled, clock.skyFill.intensity,
                    color = new[] { clock.skyFill.color.r, clock.skyFill.color.g, clock.skyFill.color.b },
                    shadows = clock.skyFill.shadows.ToString()
                } : null,
                realtimeReflectionsEnabled = QualitySettings.realtimeReflectionProbes,
                reflections = reflections ? new { pending = reflections.CapturePending, completed = reflections.CompletedCaptures, failed = reflections.FailedCaptures, status = reflections.Status,
                    lastCaptureLatencyMilliseconds = reflections.LastCaptureLatencyMilliseconds,
                    probes = reflections.probes.Where(p => p.probe).Select(p => new { p.probe.name, mode = p.probe.mode.ToString(), p.probe.intensity, p.probe.resolution,
                        texture = p.probe.texture ? p.probe.texture.name : "",
                        texturePresent = (bool)p.probe.texture,
                        textureWidth = p.probe.texture ? p.probe.texture.width : 0,
                        realtimeTextureCreated = p.probe.realtimeTexture && p.probe.realtimeTexture.IsCreated(),
                        slicing = p.probe.timeSlicingMode.ToString() }).ToArray() } : null,
                circuits = UnityEngine.Object.FindObjectsByType<CityLightCircuit>().Select(c => new { c.name, strength = c.CurrentStrength, activeLights = c.ActiveLights, shadowLights = c.ActiveShadowLights,
                    fixtures = c.practicalLights.Where(l => l).Select(l => new { l.name, l.enabled, l.intensity, l.range, shadows = l.shadows.ToString() }).ToArray() }).ToArray()
            };
        }
    }
#endif
  /// 23 Nov 2026 back loadout: fitted components by socket, for comparing with PlayerGearVisuals.Worn().
  static string[] GearMods(CharacterModel c,string slot){var list=new System.Collections.Generic.List<string>();var sockets=c.ModificationSockets(slot);for(int i=0;i<sockets.Count;i++){var m=c.InstalledModification(slot,i);if(m!=null)list.Add(m+"@"+sockets[i].id);}return list.ToArray();}
 }
}
