using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    // Narrow changes to the saved district. Survey never writes scene or asset content.
    public static class BermsJourneyPass20261130
    {
        const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Art = "Assets/AthenHill/Art/BermsJourney20261130";
        const string RootName = "Berms journey preparation (20261130)";
        // The native build serializes its own copy. Keep the batch Editor's saved
        // scene unloaded during that step so both copies need not live together.
        public static void BuildMemoryCapped()
        {
            if(!Application.isBatchMode)throw new Exception("This memory-saving entry is for the capped batch build only.");
            EditorSceneManager.SaveOpenScenes();
            var setup=EditorSceneManager.GetSceneManagerSetup();
            long before=UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong();
            try
            {
                var empty=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
                if(empty.isDirty)throw new Exception("The empty packaging scene must remain unsaved and clean.");
                EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();
                Write("build-memory",new{beforeBytes=before,afterUnloadBytes=UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong(),
                    packagedScene=Scene,originalSetup=setup.Select(s=>s.path).ToArray()});
                if(Environment.GetEnvironmentVariable("ATHEN_JOURNEY_SCRIPTS_ONLY")=="1")
                {
                    // The external serial wrapper verifies every non-code input
                    // against the complete, qualified R14 player before this path.
                    string output="Builds/LinuxDevelopment/AthenHill.x86_64";
                    if(!File.Exists(output))throw new Exception("Scripts-only needs the complete prior player.");
                    var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{Scene},locationPathName=output,
                        target=BuildTarget.StandaloneLinux64,options=BuildOptions.Development|BuildOptions.BuildScriptsOnly});
                    var summary=new{development=true,scriptsOnly=true,result=report.summary.result.ToString(),errors=report.summary.totalErrors,
                        warnings=report.summary.totalWarnings,seconds=report.summary.totalTime.TotalSeconds,bytes=report.summary.totalSize,path=report.summary.outputPath};
                    Directory.CreateDirectory("Captures");File.WriteAllText("Captures/linux-build.json",JsonConvert.SerializeObject(summary,Formatting.Indented));
                    Write("scripts-only-build",summary);
                    if(report.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)throw new Exception("Scripts-only Linux build failed.");
                }
                else LinuxBuild.SerialDevelopment();
            }
            finally
            {
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
                EditorUtility.UnloadUnusedAssetsImmediate();GC.Collect();
                if(setup.Length>0&&setup.All(s=>!string.IsNullOrEmpty(s.path)))EditorSceneManager.RestoreSceneManagerSetup(setup);
            }
        }
        static string Evidence => Path.GetFullPath("../evidence/berms_journey/20261130");
        static float[] V(Vector3 p) => new[] { p.x, p.y, p.z };
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
        static void Write(string name, object value)
        {
            Directory.CreateDirectory(Evidence);
            var current=Path.Combine(Evidence,name+".json");
            if(File.Exists(current))File.Copy(current,Path.Combine(Evidence,name+"-previous-"+DateTime.UtcNow.ToString("yyyyMMddTHHmmssfff")+".json"));
            File.WriteAllText(current, JsonConvert.SerializeObject(value, Formatting.Indented));
        }
        static RaycastHit[] Floor(float x, float z) => Physics.RaycastAll(new Vector3(x, 100, z), Vector3.down, 200,
            ~(1 << 8), QueryTriggerInteraction.Ignore).Where(h => h.normal.y > .1f).OrderByDescending(h => h.point.y).ToArray();
        static bool TerrainHit(RaycastHit h)
        {var path=PathOf(h.transform);return path=="Paving"||path=="COL_Ground"||path.Contains("/Supported arrival yard")||path.Contains("/Berms ground")||path.Contains("/Ground/")||path.StartsWith("Ward district natural shoulders")||path.Contains("/Continuous terrain to arrival apron")||path.Contains("/North wall and Growers ground continuity/")||path.Contains("/Graded western service crossing")||path.Contains("/Local ground seam repairs/")||path.Contains("GrowersGround")||path.Contains("NorthSharedApron")||path.StartsWith("Basin expanse/")||path.Contains("ArrivalApron")||path.Contains("FreightApron")||path.Contains("FreightGround");}
        static RaycastHit[] RoadFloor(float x,float z)=>Floor(x,z).Where(TerrainHit).ToArray();
        static T Load<T>(string path) where T : Object => AssetDatabase.LoadAssetAtPath<T>(path) ?? throw new Exception("Missing " + path);
        static Transform Group(string name, Transform parent, Vector3 position)
        { var t = new GameObject(name).transform; t.SetParent(parent, false); t.position = position; return t; }
        static void Record(Object o)
        { EditorUtility.SetDirty(o); if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o); }
        static float Ground(float x, float z) => Floor(x,z).First(h => h.point.y < 10).point.y;
        static Transform Place(string path, string name, Transform parent, Vector3 at, float yaw=0)
        {
            var go=(GameObject)PrefabUtility.InstantiatePrefab(Load<GameObject>(path),parent);
            go.name=name;go.transform.SetPositionAndRotation(at,Quaternion.Euler(0,yaw,0));Record(go.transform);return go.transform;
        }
        static WorldInteractable Post(WorldInteractable source,string name,string text,Transform parent,Vector3 at)
        {
            var go=Object.Instantiate(source.gameObject,parent);go.name=name;go.transform.position=at;
            foreach(var tm in go.GetComponentsInChildren<TextMesh>(true))tm.text=text;
            var p=go.GetComponent<WorldInteractable>();p.range=3;p.prompt="E · Read "+name;return p;
        }
        static Transform Marker(string name,Transform parent,Vector3 p)=>Group(name,parent,p);
        static void CameraAt(string name, Transform parent, Vector3 at, Vector3 look)
        { var t=Group(name,parent,at);t.rotation=Quaternion.LookRotation(look-at);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=55;c.farClipPlane=1200; }

        static void Data(FieldOrders orders, WardenRescue rescue)
        {
            var d=orders.data;
            var steady=d.orders.Single(o=>o.id=="order_steady_hands");
            steady.testFireBrief="At Ossa's firing line at the Warden range: fire three controlled shots with the upgraded pistol. Plates reset automatically.";
            steady.testFireStep="Test-fire from the Warden firing line · plates reset automatically";
            var rifle=d.orders.Single(o=>o.id=="order_long_arm");
            rifle.goal=FieldOrderGoal.CollectItem;rifle.reportTo="";rifle.reportFirst=false;rifle.activateEncounter="";
            rifle.guidance="warden_rescue";rifle.engageLine="";
            rifle.brief="Read Ossa's outpost distress post. Prepare field boots and a cargo pack at Field Supply, rescue all three surviving Wardens, then recover their fallen patrol mate's rifle.";
            rifle.startLine="Three Wardens are pinned at the relay outpost. A fourth is down. Finish Tamsin's expedition equipment work orders, take the distress call by my checkpoint, and help them. Their fallen mate's rifle should be kept in service.";
            rifle.completeLine="The recovered Warden rifle is back in service. Keep it clean; Brann has work for its barrel.";
            rifle.startVoice=rifle.completeVoice=null;Record(d);
            d.freePlayObjective="Finish the Mule handling, range and speed jobs, Tamsin's field equipment work and the Warden rescue. Second Shift's recovery board offers the final Outer Berms job once your rifle is upgraded.";
            var targets=orders.guidanceTargets.Where(t=>t.key!="warden_rescue").ToList();
            targets.Add(new FieldOrders.Target{key="warden_rescue",label="WARDEN DISTRESS POST",point=rescue.distressPost.transform});
            orders.guidanceTargets=targets.ToArray();Record(orders);
            var ossa=Load<NpcDefinition>("Assets/AthenHill/Data/npc_ossa.asset");
            var node=ossa.nodes.Single(n=>n.id=="long_arm");node.text=rifle.startLine+" Clear the machines, check each survivor and recover the rifle by the low wall. Train Rifle in your pack, equip the rifle, then draw it from your hotbar.";node.voice=null;Record(ossa);
            var city=Load<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
            city.items.Single(i=>i.id=="nano_cell").description="A sealed tier-one nanite cartridge. Recharges a parked Mule for up to 250 metres: press H beside it or from the stopped cab. Use it from your hotbar to recharge your weapon and overclock its regulator for 15 seconds.";Record(city);
            var input=Load<InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");var gameplay=input.FindActionMap("Gameplay",true);
            if(gameplay.FindAction("RechargeVehicle",false)==null)
            {gameplay.AddAction("RechargeVehicle",InputActionType.Button,"<Keyboard>/h");File.WriteAllText(AssetDatabase.GetAssetPath(input),input.ToJson());AssetDatabase.ImportAsset(AssetDatabase.GetAssetPath(input));}
            RifleBench();
            var freight=Object.FindAnyObjectByType<KaraveenCargoMission>();
            if(freight.voice)
            {
                foreach(var line in freight.voice.lines)
                {
                    string text=line.key switch {
                        "accepted"=>"Three provision crates for Growers. Load the Mule, take the north service lane across to the receiving bay and put the crates in its receiving area. Sixty credits when the load is received. Dispatch includes two nano cells; stop and press H to recharge.",
                        "loaded"=>"All three crates secured. Follow the north service lane to Growers' provision receiving and park in the marked bay.",
                        "arrival"=>"Brake on, then step out. Lift each crate and put it in the receiving area; the handler takes the final steps.",
                        "paid"=>"All three crates received. Sixty credits transferred. The Mule is available for expedition work.",
                        "contact_fail"=>"The approach is blocked. Stand on clear, level ground beside the load and press E again.",_=>null};
                    if(text!=null){line.text=text;line.clip=null;}
                }
                Record(freight.voice);
            }
        }
        static void RifleBench()
        {
            const string source="Assets/AthenHill/Data/Assembly/assembly_barrel_bored_alloy.asset";
            const string path=Art+"/assembly_rifle_precision_barrel.asset";
            var data=Load<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
            var recipe=data.recipes.Single(r=>r.id=="recipe_rifle_precision_barrel");
            var job=AssetDatabase.LoadAssetAtPath<AssemblyRecipe>(path);
            if(!job)
            {
                job=ScriptableObject.CreateInstance<AssemblyRecipe>();
                AssetDatabase.CreateAsset(job,path);
            }
            job.data=JsonConvert.DeserializeObject<AssemblyRecipeData>(JsonConvert.SerializeObject(Load<AssemblyRecipe>(source).data));
            job.data.id="assembly_rifle_precision_barrel";job.data.craftRecipeId=recipe.id;job.data.modItemId=recipe.outputItemId;job.data.weaponId="weapon_field_rifle";
            // Manufacture and gauge the rifle's barrel. The pistol-specific strip and
            // fitting stage of the donor job does not belong in this work order.
            job.data.stages=job.data.stages.Where(s=>s.id!="f3").ToArray();
            var charge=job.data.Steps.Single(s=>s.id=="f0.charge");charge.label="Lay the alloy scrap bundle and two copper coils in the mould";
            charge.actions[0].line="Seat the three-piece alloy scrap bundle";
            foreach(var action in charge.actions.Skip(1))action.line="Add a copper filament coil";
            job.data.Steps.Single(s=>s.id=="f0.fuse").spends=new[]{"scrap_alloy","copper_filament"};
            job.data.Normalise();Record(job);
            recipe.assembly=job.data.id;recipe.stationId="station_fabrication_bench";Record(data);
            var original=Object.FindObjectsByType<AssemblySession>(FindObjectsSortMode.None)
                .Single(s=>s.bench&&s.bench.recipe&&s.bench.recipe.data.id=="assembly_barrel_bored_alloy");
            var existing=Object.FindObjectsByType<AssemblySession>(FindObjectsSortMode.None).SingleOrDefault(s=>s.bench&&s.bench.recipe==job);
            var go=existing?existing.gameObject:Object.Instantiate(original.gameObject,original.transform.parent);go.name="Precision rifle barrel bench job";
            var bench=go.GetComponent<AssemblyBench>();bench.recipe=job;bench.stationId=recipe.stationId;
            const string audioPath=Art+"/assembly_rifle_precision_barrel_audio.asset";
            var audio=AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(audioPath);
            if(!audio){audio=ScriptableObject.CreateInstance<AssemblyAudioTable>();AssetDatabase.CreateAsset(audio,audioPath);}
            EditorUtility.CopySerialized(original.bench.audioTable,audio);
            audio.name="assembly_rifle_precision_barrel_audio";
            audio.lines=audio.lines.Where(l=>l.trigger!="stage.start:3"&&l.trigger!="fault.first:stripped"&&!l.trigger.Contains("f3.")).ToArray();
            foreach(var line in audio.lines)
            {
                line.id=line.id.Replace("assembly_barrel_bored_alloy","assembly_rifle_precision_barrel");
                if(line.trigger=="session.enter.first")
                {line.text="Fuse the three-piece alloy scrap bundle and two copper coils into a bar, bore it, then turn and finish the rifle barrel.";line.clip=null;}
            }
            using(var sha=System.Security.Cryptography.SHA1.Create())
                audio.sourceHash=string.Concat(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(new{
                    source=original.bench.audioTable.sourceHash,lines=audio.lines.Select(l=>new{l.id,l.speaker,l.trigger,l.text})}))).Select(b=>b.ToString("x2")));
            Record(audio);bench.audioTable=audio;
            var session=go.GetComponent<AssemblySession>();session.secondary=true;session.partsOnlyWhenOpen=true;session.covers=original;session.sharesTable=null;
            var copper=Object.FindObjectsByType<AssemblyPart>(FindObjectsInactive.Include,FindObjectsSortMode.None)
                .First(p=>p.id=="coil.spool"&&p.GetComponentInParent<AssemblySession>()!=session&&p.GetComponentInChildren<MeshFilter>(true));
            var copperMesh=copper.GetComponentInChildren<MeshFilter>(true);
            foreach(var part in go.GetComponentsInChildren<AssemblyPart>(true))
            {
                if(part.item=="barrel_bored_alloy")part.item="rifle_precision_barrel";
                if(part.id.StartsWith("pistol.")||part.id=="fab.nut")part.gameObject.SetActive(false);
                if(part.id=="fab.plate"){part.item="scrap_alloy";part.label="Alloy scrap bundle · 3 pieces";}
                if(part.id=="fab.scrap_1"||part.id=="fab.scrap_2")
                {
                    part.item="copper_filament";part.label="Copper filament coil";part.material="copper";
                    if(!part.transform.Find("Reused copper filament model"))
                    {
                        foreach(var r in part.GetComponentsInChildren<Renderer>(true))r.enabled=false;
                        var model=Group("Reused copper filament model",part.transform,part.transform.position);
                        float scale=.045f/Mathf.Max(.001f,copperMesh.sharedMesh.bounds.size.magnitude);
                        model.localRotation=Quaternion.identity;model.localScale=Vector3.one*scale;model.localPosition=-copperMesh.sharedMesh.bounds.center*scale;
                        model.gameObject.AddComponent<MeshFilter>().sharedMesh=copperMesh.sharedMesh;
                        var renderer=model.gameObject.AddComponent<MeshRenderer>();renderer.sharedMaterials=copperMesh.GetComponent<Renderer>().sharedMaterials;
                        part.renderers=new Renderer[]{renderer};part.localBounds=new Bounds(Vector3.zero,copperMesh.sharedMesh.bounds.size*scale);part.surface=Array.Empty<Vector3>();part.hasHandle=false;
                    }
                }
                Record(part);
            }
            var light=Object.FindAnyObjectByType<InteriorLighting>();
            if(light&&!light.interiorRoots.Contains(go.transform)){light.interiorRoots=light.interiorRoots.Append(go.transform).ToArray();Record(light);}
            Record(bench);Record(session);
        }
        static void Receiving(KaraveenCargoMission freight,Transform root)
        {
            var receiving=Group("Growers provision receiving",root,Vector3.zero);
            var shift=new Vector3(-110,0,6);
            var movers=new List<Transform>{freight.receiver.transform,freight.receiverBay};
            movers.AddRange(freight.receiverSlots.Where(t=>t));movers.AddRange(freight.receiverApproaches.Where(t=>t));
            var paint=freight.transform.Find("Painted receiving bay");if(paint)movers.Add(paint);
            foreach(var t in movers.Distinct()){t.SetParent(receiving,true);t.position+=shift;Record(t);}
            ReceivingShoulder(freight);
            freight.receiver.range=4;freight.cargoHandlingRange=3.2f;freight.receiverBayRadius=6;
            freight.loadingPoint.range=3.2f;
            freight.rewardCredits=60;freight.destinationName="Growers' provision receiving";
            freight.playerAnimation.assistanceRange=5.5f;
            foreach(var crate in freight.crates)if(crate&&crate.interaction){crate.interaction.range=3;Record(crate.interaction);}
            foreach(var text in freight.receiver.GetComponentsInChildren<TextMesh>(true))text.text="GROWERS\nPROVISIONS";
            Record(freight);Record(freight.receiver);Record(freight.loadingPoint);Record(freight.playerAnimation);
            CameraAt("cam_journey_receiving",root,new Vector3(-26,1.8f,52),new Vector3(-34,1,54));
        }
        static void ReceivingShoulder(KaraveenCargoMission freight)
        {
            // Keep completed deliveries out of the east-west service lane. The
            // original north-south pallet row became solid only after payment.
            for(int i=0;i<freight.receiverSlots.Length;i++)
            {
                var seat=freight.receiverSlots[i];
                seat.position=new Vector3(-35.3f+i*1.3f,.15f,56.6f);
                seat.rotation=Quaternion.Euler(0,270,0);Record(seat);
                var approach=freight.receiverApproaches[i];
                if(approach)
                {
                    approach.position=new Vector3(seat.position.x,.03f,55.7f);
                    approach.rotation=Quaternion.LookRotation(Vector3.forward);Record(approach);
                }
            }
        }
        static void RepairReceivingShoulder()
        {
            var scene=EditorSceneManager.OpenScene(Scene);
            var freight=Object.FindAnyObjectByType<KaraveenCargoMission>();
            ReceivingShoulder(freight);
            Write("receiving-shoulder-layout",freight.receiverSlots.Select((t,i)=>new{
                index=i,position=V(t.position),approach=V(freight.receiverApproaches[i]?freight.receiverApproaches[i].position:t.position-t.right*.7f)}).ToArray());
            EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        }
        static void MovePip(FirstRobotEncounter pip,BermsJourney journey,Transform root)
        {
            pip.legacyFieldSeat=Marker("Legacy Pip field seat",root,pip.fieldSeat.position);
            pip.legacyFieldBay=Marker("Legacy Pip field bay",root,pip.fieldBay.position);
            pip.feederReel=pip.brushRack.transform.parent;
            pip.legacyFeederReel=Marker("Legacy feeder reel",root,pip.feederReel.position);
            var at=new Vector3(-510,0,-43);at.y=Ground(at.x,at.z);
            pip.fieldSeat.position=at;pip.fieldSeat.name="Pip at the far feeder trail";
            pip.fieldBay.position=new Vector3(-512,Ground(-512,-41)+.1f,-41);pip.fieldBay.rotation=Quaternion.Euler(0,90,0);
            pip.feederReel.position=new Vector3(-501,Ground(-501,-44),-44);
            pip.journey=journey;pip.westRoad=journey.mule.journeyEnvelope;
            pip.hearingRange=18;pip.parkingRange=6;pip.tray.interaction.range=3;
            foreach(var o in new Object[]{pip,pip.fieldSeat,pip.fieldBay,pip.feederReel,pip.tray.interaction})Record(o);
            CameraAt("cam_journey_pip",root,at+new Vector3(3,1.7f,-3),at+Vector3.up*.5f);
        }
        static WardenRescue Holdout(GameSession session,WorldInteractable template,Transform root)
        {
            var center=new Vector3(-314,Ground(-314,60),60);
            var outpost=Group("Relay outpost distress",root,center);
            Place("Assets/AthenHill/Art/BermsOutposts/InspectionAwning.prefab","Relay field shelter",outpost,center+new Vector3(0,0,0),180);
            Place("Assets/AthenHill/Art/BermsOutposts/TrailStandard.prefab","Warden outpost standard",outpost,center+new Vector3(6,0,-2));
            for(int i=0;i<3;i++)Place("Assets/AthenHill/Prefabs/WardClutter/concrete_barrier.prefab","Defensive cover "+(i+1),outpost,center+new Vector3((i-1)*2.4f,0,-2),0);
            var rescue=outpost.gameObject.AddComponent<WardenRescue>();rescue.session=session;
            rescue.distressPost=Post(template,"Warden distress post","WARDEN\nDISTRESS",root,new Vector3(-76.5f,Ground(-76.5f,-5),-5));
            rescue.wardens=new WorldInteractable[3];rescue.survivorActors=new ActorAnimation[3];
            string[] appearances={"gate_veteran","cistern_watch","lane_patrol"};
            for(int i=0;i<3;i++)
            {
                var p=center+new Vector3((i-1)*2.4f,0,0);p.y=Ground(p.x,p.z);
                var actor=Place("Assets/AthenHill/Prefabs/WardPeople20261130/"+appearances[i]+".prefab","Surviving Warden "+(i+1),outpost,p,180);
                rescue.survivorActors[i]=actor.GetComponent<ActorAnimation>();
                rescue.wardens[i]=actor.gameObject.AddComponent<WorldInteractable>();rescue.wardens[i].range=3;
                var body=actor.gameObject.AddComponent<CapsuleCollider>();body.height=1.8f;body.radius=.28f;body.center=Vector3.up*.9f;
            }
            var fallen=Place("Assets/AthenHill/Prefabs/WardPeople20261130/market_watch.prefab","Fallen patrol Warden",outpost,center+new Vector3(4,0,1));
            var animation=fallen.GetComponent<ActorAnimation>();if(animation&&animation.idle)animation.idle.SampleAnimation(animation.animationSource.gameObject,0);
            if(animation)animation.enabled=false;foreach(var a in fallen.GetComponentsInChildren<Animation>())a.enabled=false;
            fallen.rotation=Quaternion.Euler(0,30,90);
            float bottom=fallen.GetComponentsInChildren<Renderer>().Min(r=>r.bounds.min.y);fallen.position+=Vector3.up*(Ground(fallen.position.x,fallen.position.z)+.04f-bottom);
            var riflePoint=Group("Fallen Warden rifle",outpost,center+new Vector3(3.6f,.35f,2.2f));
            rescue.fallenRifle=riflePoint.gameObject.AddComponent<WorldInteractable>();rescue.fallenRifle.range=3;
            var combat=session.player.GetComponent<PlayerCombat>();
            if(combat&&combat.heldRifle)
            {var prop=Object.Instantiate(combat.heldRifle,riflePoint);prop.SetActive(true);prop.transform.localPosition=Vector3.zero;prop.transform.localRotation=Quaternion.Euler(0,80,90);rescue.rifleProp=prop;foreach(var c in prop.GetComponentsInChildren<Collider>())c.enabled=false;}
            var encounter=Group("Outpost attacking machines",root,center+new Vector3(0,0,-12)).gameObject.AddComponent<DroidEncounter>();
            encounter.displayName="Relay outpost attackers";encounter.player=combat;encounter.session=session;encounter.respawnSeconds=0;encounter.activateWithin=0;encounter.packRadius=25;encounter.parkBeyond=100;
            var gunner=AssetDatabase.FindAssets("t:Prefab",new[]{"Assets/AthenHill/Prefabs/OuterBerms"}).Select(AssetDatabase.GUIDToAssetPath)
                .Select(p=>AssetDatabase.LoadAssetAtPath<GameObject>(p)).Where(g=>g&&g.GetComponent<FeralDroid>()).Select(g=>g.GetComponent<FeralDroid>()).First(d=>d.name.ToLowerInvariant().Contains("gunner"));
            var worker=AssetDatabase.FindAssets("t:Prefab",new[]{"Assets/AthenHill/Prefabs/OuterBerms"}).Select(AssetDatabase.GUIDToAssetPath)
                .Select(p=>AssetDatabase.LoadAssetAtPath<GameObject>(p)).Where(g=>g&&g.GetComponent<FeralDroid>()).Select(g=>g.GetComponent<FeralDroid>()).First(d=>d.name.ToLowerInvariant().Contains("worker"));
            var spawns=new List<DroidEncounter.Spawn>();
            foreach(var spec in new[]{(-7f,-12f),(7f,-14f),(-9f,-7f),(9f,-6f)})
            {var p=center+new Vector3(spec.Item1,0,spec.Item2);p.y=Ground(p.x,p.z);var t=Marker("Machine approach "+spawns.Count,encounter.transform,p);spawns.Add(new DroidEncounter.Spawn{point=t,prefab=spawns.Count<2?gunner:worker});}
            encounter.spawns=spawns.ToArray();rescue.attackers=encounter;
            var compass=outpost.gameObject.AddComponent<BermsCompassPoint>();compass.displayName="Warden relay outpost";compass.encounter=encounter;
            CameraAt("cam_journey_wardens",root,center+new Vector3(6,1.8f,6),center+new Vector3(0,1,0));
            Record(rescue);Record(encounter);return rescue;
        }
        static void NorthFloor(Transform root)
        {
            // Collision follows the current visible Basin derivatives, including the
            // western shoulder outside the earlier x=-60 clipping boundary.
            var parent=Group("North wall and Growers ground continuity",root,Vector3.zero);
            var basin=GameObject.Find("Basin expanse").GetComponentsInChildren<MeshFilter>();int count=0;
            foreach(var f in basin)
            {
                var mesh=WardDistrictTerrain20261128.InsideRect(f.sharedMesh,f.transform,Rect.MinMaxRect(-92,44.9f,62,100));
                if(mesh.vertexCount==0){Object.DestroyImmediate(mesh);continue;}
                mesh.name="Current north shoulder "+count;AssetDatabase.CreateAsset(mesh,Art+"/NorthShoulder_"+count+".asset");
                var g=Group(mesh.name,parent,f.transform.position);g.rotation=f.transform.rotation;g.localScale=f.transform.lossyScale;
                g.gameObject.AddComponent<MeshCollider>().sharedMesh=mesh;count++;
            }
            Physics.SyncTransforms();
            // A short paved-earth join seals the exposed strip directly behind the
            // masonry. Its surface is visible and collidable, with the same authored mesh.
            var vs=new List<Vector3>();var ts=new List<int>();var uv=new List<Vector2>();
            float JoinHeight(float x,float z)
            {
                if(z<=47.55f)return .012f;
                var end=Floor(x,55.5f).Where(h=>h.point.y<.2f).FirstOrDefault();
                float y=end.collider?end.point.y:-1.5f;
                float t=Mathf.Clamp01((z-47.55f)/8);
                return Mathf.Lerp(.012f,y,t*t*(3-2*t));
            }
            for(float x=-60;x<60;x+=.5f)for(float z=45.05f;z<55.5f;z+=.5f)
            {
                float cx=x+.25f,cz=z+.25f;
                float y=JoinHeight(cx,cz);
                if(Floor(cx,cz).Any(h=>h.point.y>=y-.025f&&h.point.y<.2f))continue;
                int n=vs.Count;
                vs.AddRange(new[]{new Vector3(x,JoinHeight(x,z),z),new Vector3(x,JoinHeight(x,z+.5f),z+.5f),new Vector3(x+.5f,JoinHeight(x+.5f,z+.5f),z+.5f),new Vector3(x+.5f,JoinHeight(x+.5f,z),z)});
                uv.AddRange(vs.Skip(n).Select(p=>new Vector2(p.x,p.z)));
                ts.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
            }
            var patch=new Mesh{name="North wall toe continuous earth"};patch.SetVertices(vs);patch.SetUVs(0,uv);patch.SetTriangles(ts,0);patch.RecalculateNormals();patch.RecalculateTangents();patch.RecalculateBounds();patch.RecalculateUVDistributionMetrics();
            AssetDatabase.CreateAsset(patch,Art+"/NorthWallToe.asset");var toe=Group(patch.name,parent,Vector3.zero);
            toe.gameObject.AddComponent<MeshFilter>().sharedMesh=patch;
            var material=AssetDatabase.FindAssets("VH_Sand t:Material").Select(AssetDatabase.GUIDToAssetPath).First(p=>Path.GetFileName(p)=="VH_Sand.mat");
            toe.gameObject.AddComponent<MeshRenderer>().sharedMaterial=Load<Material>(material);toe.gameObject.AddComponent<MeshCollider>().sharedMesh=patch;
            CameraAt("cam_journey_north_floor",root,new Vector3(42,1.7f,49),new Vector3(-35,0,47));
            Write("north-ground-install",new{matchingBasinColliders=count,visibleJoinTriangles=ts.Count/3,rect=new[]{-92,44.9f,62,100}});
        }
        static void Install()
        {
            var scene=EditorSceneManager.OpenScene(Scene);
            if(GameObject.Find(RootName))throw new Exception("Journey root already exists; verify it instead of overwriting authored work.");
            Directory.CreateDirectory(Art);AssetDatabase.Refresh();
            var root=Group(RootName,null,Vector3.zero);
            var session=Object.FindAnyObjectByType<GameSession>();var freight=Object.FindAnyObjectByType<KaraveenCargoMission>();
            var service=Object.FindAnyObjectByType<YardMuleService>();var pip=freight.robotRescue;var orders=session.GetComponent<FieldOrders>();
            var journey=session.gameObject.AddComponent<BermsJourney>();journey.session=session;journey.mule=freight.vehicle;journey.pip=pip;
            var rescue=Holdout(session,service.motorPost,root);journey.rescue=rescue;
            journey.departureBoard=Post(service.motorPost,"Second Shift expedition board","SECOND SHIFT\nFAR RECOVERY",root,new Vector3(-51,0,4));
            var tamsin=session.npcs.First(n=>n.definition&&n.definition.id=="npc_tamsin");var tp=tamsin.transform.position+Vector3.right*1.8f;tp.y=0;
            journey.equipmentBoard=Post(service.motorPost,"Field Supply equipment board","FIELD SUPPLY\nEXPEDITION KIT",root,tp);
            journey.equipmentOrders=new[]{
                new JourneyEquipmentOrder{id="journey:field_boots",title="Feet for the Far Trail",recipe="recipe_field_boots",item="field_boots",brief="Recover two tread struts and two reinforced soles from mid-Berms wrecks. Build Field Boots with one alloy plate and two webbing at Brann's bench, then equip them in Armour.",reward="Field boots prepared · 10 credits"},
                new JourneyEquipmentOrder{id="journey:field_pack",title="Carry the Return",recipe="recipe_frame_pack",item="frame_pack",brief="Build a Karaveen Frame Pack at Brann's bench: two alloy plates, four strap webbing, two padded liners and three rivets. Equip it in the storage slot for the expedition's nano cells and salvage.",reward="Expedition frame pack prepared · 10 credits"},
                new JourneyEquipmentOrder{id="journey:pack_pouches",title="Room for Reserve Cells",recipe="recipe_pack_side_pouches",item="pack_side_pouches",brief="Make Pack Side Pouches at Brann's bench. Fit them to your frame pack so reserve nano cells stay with your expedition kit.",reward="Reserve-cell pouches prepared · 10 credits"},
                new JourneyEquipmentOrder{id="journey:rifle_precision",title="Keep Their Rifle Working",recipe="recipe_rifle_precision_barrel",item="rifle_precision_barrel",requiresFitted=true,afterRescue=true,brief="Build a Precision Rifle Barrel at the fabrication bench, then fit it to the recovered field rifle. Train Engineering if the schematic lists a skill requirement.",reward="Recovered rifle upgraded · 10 credits"}
            };
            var depot=orders.guidanceTargets.First(t=>t.key=="depot").point;
            journey.upgrades=new[]{
                new MuleUpgradeWorkOrder{id="journey:mule_handling",title="Hold a Line",kind=MuleUpgradeKind.Handling,recipe="recipe_alloy_plate",part="alloy_plate",donor="droid_servo_damaged",brief="Recover a worker-droid servo from the machine depot. Build and test a Refined Alloy Plate by hand at Brann's bench, then bring both parts and 10 credits to the HANDLING post.",reward="Handling fitted · quicker low-speed steering and stronger roll control",salvage=depot,post=Post(service.motorPost,"Mule handling","MULE\nHANDLING",root,new Vector3(74.5f,0,.5f))},
                new MuleUpgradeWorkOrder{id="journey:mule_range",title="A Longer Way Home",kind=MuleUpgradeKind.Range,recipe="recipe_charge_cell_core",part="charge_cell_core",donor="micro_capacitor",brief="Recover an extra micro capacitor from a drone. Build and test a Charge Cell Core by hand at Brann's bench, then bring both parts and 10 credits to the RANGE post.",reward="Range buffer fitted · capacity 240 → 400 m; one nano cell restores up to 250 m",salvage=depot,post=Post(service.motorPost,"Mule range","MULE\nRANGE",root,new Vector3(74.5f,0,-2.5f))},
                new MuleUpgradeWorkOrder{id="journey:mule_speed",title="Open the Governor",kind=MuleUpgradeKind.Speed,recipe="recipe_wound_coil",part="wound_coil",donor="optic_lens_cracked",brief="Recover a cracked optic from the depot's machines. Wind and test a copper coil by hand at Brann's bench, then bring both parts and 10 credits to the SPEED post.",reward="Speed controller fitted · maximum road speed 6 → 9 m/s",salvage=depot,post=Post(service.motorPost,"Mule speed","MULE\nSPEED",root,new Vector3(74.5f,0,-5.5f))}
            };
            Receiving(freight,root);MovePip(pip,journey,root);NorthFloor(root);Data(orders,rescue);
            Record(journey);AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
            Write("install",new{root=RootName,utc=DateTime.UtcNow.ToString("o"),source="368317e5e + journey working tree",ordinaryResidents=Object.FindAnyObjectByType<WardPopulationRoster>().targetPopulation,
                survivors=rescue.wardens.Length,receiver=V(freight.receiverBay.position),pip=V(pip.fieldSeat.position)});
        }
        static void Finish()
        {
            var scene=EditorSceneManager.OpenScene(Scene);
            var session=Object.FindAnyObjectByType<GameSession>();var journey=session.GetComponent<BermsJourney>();
            if(!journey)throw new Exception("Install first");
            ServiceTrailOpening(journey);
            journey.expeditionCells=10;Record(journey);
            journey.mule.baseRangeMetres=240;journey.mule.upgradedRangeMetres=400;journey.mule.cellRangeMetres=250;Record(journey.mule);
            journey.upgrades.Single(o=>o.kind==MuleUpgradeKind.Range).reward="Range buffer fitted · capacity 240 → 400 m; one nano cell restores up to 250 m";
            journey.pip.westRoad=journey.mule.journeyEnvelope;Record(journey.pip);
            var freight=Object.FindAnyObjectByType<KaraveenCargoMission>();freight.playerAnimation.assistanceRange=5.5f;freight.playerAnimation.approachTimeout=8;Record(freight.playerAnimation);
            GrowersShoulder();
            Data(session.GetComponent<FieldOrders>(),journey.rescue);
            var landmarks=Object.FindAnyObjectByType<AthenDebugBridge>().landmarks;
            var points=new Dictionary<string,Vector3>{
                ["journey_dispatch"]=new Vector3(76.5f,0,11),["journey_workshop"]=new Vector3(75.5f,0,.5f),
                ["journey_receiving"]=new Vector3(-30,0,54),["journey_distress"]=journey.rescue.distressPost.transform.position+Vector3.back,
                ["journey_outpost"]=journey.rescue.transform.position+new Vector3(0,0,6),
                ["journey_far_pip"]=journey.pip.fieldSeat.position+new Vector3(2,0,-2),
                ["journey_second_shift"]=new Vector3(-51,0,4),["journey_north_seam"]=new Vector3(50,.05f,47)};
            foreach(var pair in points)
            {var t=landmarks.Find(pair.Key);if(!t)t=Group(pair.Key,landmarks,pair.Value);t.position=pair.Value;Record(t);}
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        }
        static void ServiceTrailOpening(BermsJourney journey)
        {
            var root=GameObject.Find(RootName).transform;
            var group=root.Find("Growers western service opening");
            if(!group)
            {
                group=Group("Growers western service opening",root,Vector3.zero);
                var wall=GameObject.Find("Outer Berms").transform.Find("Berms expanse/Boundary/Edge wall 8").GetComponent<BoxCollider>();
                float middle=wall.transform.InverseTransformPoint(new Vector3(-60,0,50)).z;
                float bottom=wall.center.z-wall.size.z*.5f,top=wall.center.z+wall.size.z*.5f;
                int n=0;
                foreach(var interval in new[]{new Vector2(bottom,Mathf.Max(bottom,middle-3)),new Vector2(Mathf.Min(top,middle+3),top)})
                {
                    if(interval.y-interval.x<.02f)continue;
                    var at=wall.transform.TransformPoint(new Vector3(wall.center.x,wall.center.y,(interval.x+interval.y)*.5f));
                    var t=Group("Retained boundary segment "+(++n),group,at);t.rotation=wall.transform.rotation;t.localScale=wall.transform.lossyScale;
                    t.gameObject.AddComponent<BoxCollider>().size=new Vector3(wall.size.x,wall.size.y,interval.y-interval.x);t.gameObject.isStatic=true;
                }
                Write("service-opening",new{source=PathOf(wall.transform),originalSize=V(wall.size),originalCentre=V(wall.bounds.center),openingCenter=new[]{-60,50},openingWidth=6});
                wall.enabled=false;Record(wall);
                var template=Object.FindAnyObjectByType<YardMuleService>().motorPost;
                var sign=Post(template,"Western service trail","BERMS SERVICE TRAIL\nFAR FEEDER  →",group,new Vector3(-55,Ground(-55,53),53));
                var point=sign.gameObject.AddComponent<BermsCompassPoint>();point.displayName="Growers western service opening";
                Marker("Western service entry",group,new Vector3(-63,Ground(-63,50),50));
            }
            var signTransform=group.Find("Western service trail");if(signTransform){signTransform.GetComponent<WorldInteractable>().enabled=false;Record(signTransform.GetComponent<WorldInteractable>());}
            WesternServiceRamp(group);
            journey.trailEntry=group.Find("Western service entry");journey.trailEntry.position=new Vector3(-63,Ground(-63,50),50);Record(journey.trailEntry);Record(journey);
        }
        static void GrowersShoulder()
        {
            var root=GameObject.Find(RootName).transform;var group=root.Find("Local ground seam repairs");
            var t=group.Find("Growers graded terrace shoulder");
            if(t&&t.Find("Feathered edges v2"))
            {
                var filter=t.GetComponent<MeshFilter>();var savedCollider=t.GetComponent<MeshCollider>();
                if(!filter||!filter.sharedMesh||!savedCollider)throw new Exception("The graded shoulder is missing its saved mesh components.");
                if(savedCollider.sharedMesh!=filter.sharedMesh){savedCollider.sharedMesh=filter.sharedMesh;savedCollider.enabled=true;Record(savedCollider);}
                return;
            }
            if(t)t.GetComponent<MeshCollider>().enabled=false;
            Physics.SyncTransforms();const int nx=73,nz=69;const float x0=18,z0=52,step=.5f;
            var vs=new Vector3[nx*nz];var uv=new Vector2[vs.Length];var ts=new List<int>();
            for(int z=0;z<nz;z++)for(int x=0;x<nx;x++)
            {
                float px=x0+x*step,pz=z0+z*step;var hs=RoadFloor(px,pz);float basis=hs.Length>0?hs[0].point.y:-1;
                float distance=Mathf.Min(Mathf.Max(0,Mathf.Max(px-24,pz-73)),Mathf.Max(0,pz-57));
                float blend=Mathf.SmoothStep(0,1,Mathf.Clamp01(distance/9));
                float edge=Mathf.Min(Mathf.Min(px-18,54-px),Mathf.Min(pz-52,86-pz));
                float feather=Mathf.SmoothStep(0,1,Mathf.Clamp01(edge/4));
                float y=Mathf.Max(basis+.008f,Mathf.Lerp(basis+.008f,Mathf.Lerp(.024f,basis+.008f,blend),feather));int i=z*nx+x;
                vs[i]=new Vector3(px,y,pz);uv[i]=new Vector2(px,pz);
                if(x<nx-1&&z<nz-1)ts.AddRange(new[]{i,i+nx,i+nx+1,i,i+nx+1,i+1});
            }
            var mesh=new Mesh{name="GrowersTerraceShoulder"};mesh.vertices=vs;mesh.uv=uv;mesh.SetTriangles(ts,0);mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();
            var existing=AssetDatabase.LoadAssetAtPath<Mesh>(Art+"/GrowersTerraceShoulder.asset");
            if(existing){EditorUtility.CopySerialized(mesh,existing);Object.DestroyImmediate(mesh);mesh=existing;Record(mesh);}else AssetDatabase.CreateAsset(mesh,Art+"/GrowersTerraceShoulder.asset");
            if(!t){t=Group("Growers graded terrace shoulder",group,Vector3.zero);t.gameObject.AddComponent<MeshFilter>();t.gameObject.AddComponent<MeshCollider>();t.gameObject.AddComponent<MeshRenderer>();}
            t.GetComponent<MeshFilter>().sharedMesh=mesh;var collider=t.GetComponent<MeshCollider>();collider.sharedMesh=null;collider.sharedMesh=mesh;collider.enabled=true;
            t.GetComponent<MeshRenderer>().sharedMaterial=root.Find("North wall and Growers ground continuity/NorthWallToe").GetComponent<MeshRenderer>().sharedMaterial;
            Marker("Feathered edges v2",t,Vector3.zero);Record(t.GetComponent<MeshFilter>());Record(collider);Record(t.GetComponent<MeshRenderer>());
            Physics.SyncTransforms();Write("growers-shoulder",new{vertices=vs.Length,triangles=ts.Count/3,rect=new[]{18,52,54,86},boundaryLiftMetres=.008f,notes="Backfills the exposed one-metre terrace edge, with four-metre feathering back to the existing ground at every outer edge. Existing source meshes stay intact."});
        }
        static object[] GroundBindings(bool repair)
        {
            var root=GameObject.Find(RootName).transform;var rows=new List<object>();
            foreach(string name in new[]{"North wall and Growers ground continuity","Local ground seam repairs","Growers western service opening"})
            {
                var group=root.Find(name);if(!group)throw new Exception("Missing owned ground group: "+name);
                foreach(var collider in group.GetComponentsInChildren<MeshCollider>(true))
                {
                    var filter=collider.GetComponent<MeshFilter>();string before=collider.sharedMesh?AssetDatabase.GetAssetPath(collider.sharedMesh):null;
                    if(repair&&filter&&filter.sharedMesh&&collider.sharedMesh!=filter.sharedMesh){collider.sharedMesh=filter.sharedMesh;Record(collider);}
                    if(!collider.enabled||collider.isTrigger||!collider.sharedMesh||!AssetDatabase.Contains(collider.sharedMesh)||filter&&collider.sharedMesh!=filter.sharedMesh)
                        throw new Exception("Owned ground collider lacks its persistent solid mesh: "+PathOf(collider.transform));
                    rows.Add(new{path=PathOf(collider.transform),beforeMesh=before,mesh=AssetDatabase.GetAssetPath(collider.sharedMesh),vertices=collider.sharedMesh.vertexCount,visualMeshMatches=!filter||filter.sharedMesh==collider.sharedMesh});
                }
            }
            return rows.ToArray();
        }
        static void RepairGroundBindings()
        {
            var scene=EditorSceneManager.OpenScene(Scene);var repaired=GroundBindings(true);
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);
            if(!EditorSceneManager.SaveScene(scene))throw new Exception("Could not save the repaired ground binding.");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            EditorSceneManager.OpenScene(Scene);Physics.SyncTransforms();var reopened=GroundBindings(false);
            var floor=new List<object>();
            for(float z=52;z<=60;z+=.25f)floor.Add(new{at=new[]{40f,z},hits=RoadFloor(40,z).Select(h=>new{height=h.point.y,path=PathOf(h.transform)})});
            Write("ground-bindings",new{passed=true,repaired,reopened,floor,notes="Persistent collider/visual mesh equality verified after saving and reopening; existing mesh geometry unchanged."});
        }
        static void WesternServiceRamp(Transform group)
        {
            if(group.Find("Graded western service crossing"))return;
            Physics.SyncTransforms();const float x0=-82,x1=-42,z0=46,z1=54,step=.5f;const int nx=81,nz=17;
            var centre=new float[nx];
            float Existing(float x,float z){var hs=RoadFloor(x,z);return hs.Length>0?hs[0].point.y:-1.5f;}
            for(int x=0;x<nx;x++){float px=x0+x*step;centre[x]=Enumerable.Range(0,9).Max(k=>Existing(px,48+k*.5f))+.02f;}
            // A raised earth crossing covers the old shoulder's abrupt edge. Its
            // four-metre driving surface has at most a 14% longitudinal grade.
            for(int x=1;x<nx;x++)centre[x]=Mathf.Max(centre[x],centre[x-1]-.14f*step);
            for(int x=nx-2;x>=0;x--)centre[x]=Mathf.Max(centre[x],centre[x+1]-.14f*step);
            var vs=new Vector3[nx*nz];var uv=new Vector2[vs.Length];var tris=new List<int>();
            for(int z=0;z<nz;z++)for(int x=0;x<nx;x++)
            {float px=x0+x*step,pz=z0+z*step,basis=Existing(px,pz)+.008f,blend=1-Mathf.SmoothStep(0,1,Mathf.Clamp01((Mathf.Abs(pz-50)-2)/2));
                int i=z*nx+x;vs[i]=new Vector3(px,Mathf.Max(basis,Mathf.Lerp(basis,centre[x],blend)),pz);uv[i]=new Vector2(px/16,pz/16);
                if(x<nx-1&&z<nz-1)tris.AddRange(new[]{i,i+nx,i+nx+1,i,i+nx+1,i+1});}
            var mesh=new Mesh{name="WesternServiceRamp"};mesh.vertices=vs;mesh.uv=uv;mesh.SetTriangles(tris,0);mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();
            var existing=AssetDatabase.LoadAssetAtPath<Mesh>(Art+"/WesternServiceRamp.asset");
            if(existing){EditorUtility.CopySerialized(mesh,existing);Object.DestroyImmediate(mesh);mesh=existing;Record(mesh);}else AssetDatabase.CreateAsset(mesh,Art+"/WesternServiceRamp.asset");
            var t=Group("Graded western service crossing",group,Vector3.zero);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;t.gameObject.AddComponent<MeshCollider>().sharedMesh=mesh;
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=GameObject.Find(RootName).transform.Find("North wall and Growers ground continuity/NorthWallToe").GetComponent<MeshRenderer>().sharedMaterial;
            Write("service-ramp",new{vertices=vs.Length,triangles=tris.Count/3,drivingWidth=4,grade=.14f,x0,x1,z0,z1});Physics.SyncTransforms();
        }
        static void RepairSeams()
        {
            var scene=EditorSceneManager.OpenScene(Scene);var root=GameObject.Find(RootName).transform;
            var group=root.Find("Local ground seam repairs");if(!group)group=Group("Local ground seam repairs",root,Vector3.zero);
            var doc=JObject.Parse(File.ReadAllText("../../art/berms_journey_20261130/ground_samples.json"));
            var original=GameObject.Find("Outer Berms").transform.Find("Berms expanse/Ground").GetComponentsInChildren<MeshRenderer>().First(r=>r.name=="LOD0");
            var report=new List<object>();Physics.SyncTransforms();
            foreach(var p in doc["patches"])
            {
                if(group.Find((string)p["name"]))continue;
                int nx=(int)p["nx"],nz=(int)p["nz"];float x0=(float)p["x0"],z0=(float)p["z0"],step=(float)p["step"];
                var heights=p["heights"].Values<float>().ToArray();var suns=p["sun"].Values<float>().ToArray();var skies=p["sky"].Values<float>().ToArray();
                var vs=new Vector3[nx*nz];var uv=new Vector2[vs.Length];var cols=new Color[vs.Length];var ts=new List<int>();
                for(int z=0;z<nz;z++)for(int x=0;x<nx;x++){int i=z*nx+x;vs[i]=new Vector3(x0+x*step,heights[i],z0+z*step);uv[i]=new Vector2(vs[i].x/16,vs[i].z/16);cols[i]=new Color(suns[i],skies[i],1,1);}
                for(int z=0;z<nz-1;z++)for(int x=0;x<nx-1;x++)
                {
                    int a=z*nx+x,b=a+nx;float expected=(vs[a].y+vs[a+1].y+vs[b].y+vs[b+1].y)*.25f;
                    bool gap=false;
                    foreach(var offset in new[]{new Vector2(.11f,.11f),new Vector2(.39f,.11f),new Vector2(.11f,.39f),new Vector2(.39f,.39f),new Vector2(.25f,.25f)})
                    {var hits=RoadFloor(vs[a].x+offset.x,vs[a].z+offset.y);if(!hits.Any(h=>h.point.y>=expected-.12f)){gap=true;break;}}
                    if(gap)ts.AddRange(new[]{a,b,b+1,a,b+1,a+1});
                }
                var mesh=new Mesh{name=(string)p["name"]};mesh.vertices=vs;mesh.uv=uv;mesh.colors=cols;mesh.SetTriangles(ts,0);mesh.RecalculateNormals();mesh.RecalculateTangents();mesh.RecalculateBounds();mesh.RecalculateUVDistributionMetrics();
                AssetDatabase.CreateAsset(mesh,Art+"/"+mesh.name+".asset");var t=Group(mesh.name,group,Vector3.zero);
                t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=original.sharedMaterial;t.gameObject.AddComponent<MeshCollider>().sharedMesh=mesh;
                report.Add(new{name=mesh.name,vertices=vs.Length,triangles=ts.Count/3});Physics.SyncTransforms();
            }
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);Write("ground-seam-repair",new{source=doc["source"],sourceSha256=doc["sha256"],patches=report});
        }
        static void NavigationSurvey()
        {
            EditorSceneManager.OpenScene(Scene);Physics.SyncTransforms();
            const int nx=311,nz=81;const float x0=-530,z0=-66,step=2;
            var heights=new float[nx*nz];var clear=new bool[nx*nz];var headings=new int[nx*nz];
            for(int z=0;z<nz;z++)for(int x=0;x<nx;x++)
            {
                int i=z*nx+x;float px=x0+x*step,pz=z0+z*step;
                var hits=RoadFloor(px,pz);heights[i]=hits.Length>0?hits[0].point.y:-999;
                if(hits.Length==0||hits[0].normal.y<.93f)continue;
                var centre=new Vector3(px,heights[i]+1.15f,pz);
                clear[i]=Physics.OverlapBox(centre,new Vector3(1.72f,.62f,1.72f),Quaternion.identity,~(1<<8),QueryTriggerInteraction.Ignore).Length==0;
                for(int facing=0;facing<4;facing++)
                    if(Physics.OverlapBox(centre,new Vector3(.76f,.62f,1.69f),Quaternion.Euler(0,facing*45,0),~(1<<8),QueryTriggerInteraction.Ignore).Length==0)headings[i]|=1<<facing;
            }
            Write("vehicle-navigation",new{x0,z0,step,nx,nz,heights,clear,headings,notes="Current saved collision; conservative square and four oriented vehicle envelopes, source route planning only."});
            var diagnostics=new List<object>();
            foreach(var p in new[]{new Vector2(-60,54),new Vector2(-76,68),new Vector2(-90,74),new Vector2(-112,80),new Vector2(-84,12),new Vector2(-88,16),new Vector2(-304,64),new Vector2(-54,0)})
            {
                var floor=RoadFloor(p.x,p.y);float y=floor.Length>0?floor[0].point.y:0;
                diagnostics.Add(new{at=new[]{p.x,y,p.y},floors=Floor(p.x,p.y).Select(f=>new{y=f.point.y,normal=V(f.normal),path=PathOf(f.transform)}),
                    obstacles=Physics.OverlapBox(new Vector3(p.x,y+1.15f,p.y),new Vector3(1.72f,.62f,1.72f),Quaternion.identity,~(1<<8),QueryTriggerInteraction.Ignore).Select(c=>new{path=PathOf(c.transform),center=V(c.bounds.center),size=V(c.bounds.size)})});
            }
            Write("navigation-diagnostics",diagnostics);
        }
        static readonly Vector2[] FreightRoute={new Vector2(80,12),new Vector2(80,35),new Vector2(80,54),new Vector2(-30,54)};
        static Vector2[] WesternRoute=>JObject.Parse(File.ReadAllText("../../art/berms_journey_20261130/west-drive-route.json"))["points"]
            .Select(p=>new Vector2((float)p[0],(float)p[1])).ToArray();
        static void Verify()
        {
            EditorSceneManager.OpenScene(Scene);Physics.SyncTransforms();var errors=new List<string>();
            GroundBindings(false);
            var journey=Object.FindAnyObjectByType<BermsJourney>();if(!journey)throw new Exception("No journey component");
            var freight=Object.FindAnyObjectByType<KaraveenCargoMission>();
            if(journey.upgrades.Length!=3||journey.upgrades.Select(o=>o.kind).Distinct().Count()!=3)errors.Add("Three distinct Mule upgrades are required");
            if(journey.rescue.wardens.Length!=3||journey.rescue.attackers.spawns.Length!=4)errors.Add("Outpost roster mismatch");
            if(journey.pip.fieldSeat.position.x>-450)errors.Add("Pip is not on the far western trail");
            if(!journey.pip.legacyFieldSeat||!journey.pip.legacyFieldBay||!journey.pip.legacyFeederReel)errors.Add("Legacy rescue recovery missing");
            if(!freight.playerAnimation.HasAuthoredClips)errors.Add("Handling clips missing");
            var craft=Load<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
            foreach(var o in journey.upgrades)
            {var recipe=craft.recipes.SingleOrDefault(r=>r.id==o.recipe);if(recipe==null||string.IsNullOrEmpty(recipe.assembly))errors.Add("Upgrade lacks hand-built component "+o.id);if(!o.post||!o.salvage)errors.Add("Upgrade references missing "+o.id);}
            var barrel=craft.recipes.Single(r=>r.id=="recipe_rifle_precision_barrel");
            var job=Object.FindObjectsByType<AssemblySession>(FindObjectsSortMode.None).Single(s=>s.bench&&s.bench.recipe&&s.bench.recipe.data.id==barrel.assembly);
            if(job.bench.stationId!=barrel.stationId||job.covers==null||!job.partsOnlyWhenOpen)errors.Add("Rifle bench binding mismatch");
            foreach(var chunk in Object.FindObjectsByType<StaticRenderChunks>(FindObjectsSortMode.None))
                if(chunk.sourceFingerprint!=StaticRenderChunksEditor.Fingerprint(chunk))errors.Add("An existing render batch became stale");
            int northSamples=0,missing=0;
            for(float z=45.07f;z<=95;z+=.5f)for(float x=-90.03f;x<=61.5f;x+=.5f)
            {northSamples++;if(!RoadFloor(x,z).Any()){missing++;if(errors.Count<50)errors.Add($"North floor absent {x:F2},{z:F2}");}}
            var routes=new List<object>();
            foreach(var route in new[]{FreightRoute,WesternRoute})
            {
                int samples=0;var missingTyres=new List<object>();var blocked=new List<object>();var obstacleCounts=new Dictionary<string,int>();float length=0,maxLongGrade=0,maxCrossGrade=0;
                for(int i=1;i<route.Length;i++)
                {
                    var a=route[i-1];var b=route[i];var delta=b-a;length+=delta.magnitude;
                    var forward=new Vector3(delta.x,0,delta.y).normalized;var right=Vector3.Cross(Vector3.up,forward);
                    int n=Mathf.CeilToInt(delta.magnitude/.5f);
                    for(int k=0;k<=n;k++)
                    {
                        samples++;var q=Vector2.Lerp(a,b,k/(float)n);var hits=RoadFloor(q.x,q.y);
                        if(hits.Length==0){if(missingTyres.Count<30)missingTyres.Add(new{at=new[]{q.x,0,q.y}});continue;}
                        float y=hits[0].point.y,sum=0,front=0,sideGrade=0;int supported=0;
                        foreach(float side in new[]{-.69f,.69f})foreach(float along in new[]{-1.02f,1.02f})
                        {var tyre=new Vector3(q.x,y,q.y)+right*side+forward*along;var hs=RoadFloor(tyre.x,tyre.z);
                            if(hs.Length==0){if(missingTyres.Count<30)missingTyres.Add(new{at=V(tyre)});continue;}
                            float ty=hs[0].point.y;sum+=ty;front+=ty*Mathf.Sign(along);sideGrade+=ty*Mathf.Sign(side);supported++;}
                        float alongSlope=front/4.08f,acrossSlope=sideGrade/2.76f;maxLongGrade=Mathf.Max(maxLongGrade,Mathf.Abs(alongSlope));maxCrossGrade=Mathf.Max(maxCrossGrade,Mathf.Abs(acrossSlope));
                        var tangent=new Vector3(forward.x,alongSlope,forward.z).normalized;var across=new Vector3(right.x,acrossSlope,right.z).normalized;
                        var pose=new Vector3(q.x,(supported==4?sum/4:y)+.1f,q.y);var facing=Quaternion.LookRotation(tangent,Vector3.Cross(tangent,across));
                        var overlaps=Physics.OverlapBox(pose+facing*freight.vehicle.bodyQueryCentre,freight.vehicle.bodyQueryHalfSize,facing,~(1<<8),QueryTriggerInteraction.Ignore)
                            .Where(c=>!c.transform.IsChildOf(freight.vehicle.transform)&&!c.GetComponentInParent<PlayerMotor>()).ToArray();
                        foreach(var c in overlaps){string path=PathOf(c.transform);if(!obstacleCounts.ContainsKey(path)){obstacleCounts[path]=0;blocked.Add(new{at=V(pose),path});}obstacleCounts[path]++;}
                    }
                }
                routes.Add(new{name=ReferenceEquals(route,FreightRoute)?"Freight":"West",length,samples,maxLongGrade,maxCrossGrade,missingTyres,blocked,obstacleCounts});
                if(missingTyres.Count>0)errors.Add("Missing tyre support on "+(ReferenceEquals(route,FreightRoute)?"Freight":"West"));
                if(blocked.Count>0)errors.Add("Blocked body envelope on "+(ReferenceEquals(route,FreightRoute)?"Freight":"West"));
            }
            var report=new{passed=errors.Count==0,errors,northSamples,missingNorth=missing,routes};Write("verify",report);
            if(errors.Count>0)throw new Exception(string.Join(" | ",errors));
        }
        static void Survey()
        {
            EditorSceneManager.OpenScene(Scene);
            Physics.SyncTransforms();
            var roots = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            var robot = Object.FindAnyObjectByType<FirstRobotEncounter>();
            Write("survey-places", new {
                roots = roots.Where(t => !t.parent).Select(t => new { t.name, position = V(t.position) }),
                places = roots.Where(t => t.GetComponent<BermsCompassPoint>() || t.GetComponent<DroidEncounter>() ||
                    t.GetComponent<WorldInteractable>() || t.name.Contains("Berms ground") || t.name.Contains("receiving parking"))
                    .Select(t => new { path = PathOf(t), position = V(t.position) }),
                pip = robot ? new { field = V(robot.fieldSeat.position), bay = V(robot.fieldBay.position),
                    seatPath = PathOf(robot.fieldSeat), bayPath = PathOf(robot.fieldBay), brushPath = PathOf(robot.brushRack.transform) } : null
            });
            var surfaces = Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None)
                .Where(f => f.sharedMesh && f.GetComponent<Renderer>() && f.GetComponent<Renderer>().bounds.Intersects(
                    new Bounds(new Vector3(-10, 0, 54), new Vector3(180, 18, 64)))).ToArray();
            Write("survey-surfaces", surfaces.Select(f => new { path = PathOf(f.transform), mesh = AssetDatabase.GetAssetPath(f.sharedMesh),
                center = V(f.GetComponent<Renderer>().bounds.center), size = V(f.GetComponent<Renderer>().bounds.size),
                collider = f.GetComponent<Collider>() ? f.GetComponent<Collider>().GetType().Name : null,
                enabled = f.GetComponent<Collider>() && f.GetComponent<Collider>().enabled,
                renderer = f.GetComponent<Renderer>().enabled }));
            var ground = new List<object>();
            for (float z = 36; z <= 84; z += 1) for (float x = -90; x <= 90; x += 1)
            {
                var hits = Floor(x, z);
                ground.Add(new { x, z, hits = hits.Take(3).Select(h => new { y = h.point.y, normal = V(h.normal), path = PathOf(h.transform) }) });
            }
            Write("survey-north-ground", ground);
            var trails = new List<object>();
            for (float x = -70; x >= -520; x -= 5) for (float z = -45; z <= 90; z += 5)
            {
                var hits = Floor(x, z);
                trails.Add(new { x, z, hits = hits.Take(2).Select(h => new { y = h.point.y, normal = V(h.normal), path = PathOf(h.transform) }) });
            }
            Write("survey-berms-ground", trails);
            Debug.Log("Berms journey read-only survey complete.");
        }
        public static void RunBatch()
        {
            try
            {
                var args = Environment.GetCommandLineArgs();
                int at = Array.IndexOf(args, "--steps");
                foreach (var step in (at >= 0 ? args[at + 1] : "survey").Split(','))
                {
                    if (step == "survey") Survey();
                    else if(step=="install")Install();
                    else if(step=="verify")Verify();
                    else if(step=="finish")Finish();
                    else if(step=="repair")RepairSeams();
                    else if(step=="navigation")NavigationSurvey();
                    else if(step=="receiving")RepairReceivingShoulder();
                    else if(step=="bindings")RepairGroundBindings();
                    else throw new ArgumentException(step);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
