using System;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using static AthenHill.FreightInvestigation;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
 public static class FreightInvestigationPass20261123
 {
  const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
  const string Prefix = "Assets/AthenHill/";
  const string RootName = "Freight investigation";
  const string DaroPath = Prefix + "Data/npc_freight_daro.asset";
  static Scene scene;

  public static void RunBatch()
  {
   try
   {
    string[] args = Environment.GetCommandLineArgs();
    int i = Array.IndexOf(args, "--steps");
    scene = EditorSceneManager.OpenScene(ScenePath);
    foreach (var step in (i < 0 ? "install,verify" : args[i + 1]).Split(','))
    {
     if (step == "install") Install();
     else if (step == "verify") Verify();
     else throw new ArgumentException("Unknown freight pass step " + step);
    }
    EditorApplication.Exit(0);
   }
   catch (Exception e)
   {
    Debug.LogException(e);
    EditorApplication.Exit(1);
   }
  }

  static GameObject Named(string name) => Object.FindObjectsByType<Transform>(FindObjectsInactive.Include)
   .FirstOrDefault(t => t.name == name)?.gameObject;

  static T Need<T>(T value, string label) where T : Object => value ? value : throw new InvalidOperationException("Missing " + label);

  static GameObject Child(Transform parent, string name, Vector3 at)
  {
   var go = new GameObject(name);
   go.transform.SetParent(parent);
   go.transform.position = at;
   return go;
  }

  static GameObject Prop(Transform parent, string key, Vector3 at, float yaw = 0)
  {
   var prefab = Need(AssetDatabase.LoadAssetAtPath<GameObject>(Prefix + "Prefabs/" + key + ".prefab"), key);
   var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
   go.transform.SetParent(parent);
   go.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
   return go;
  }

  static Vector3 Ground(Vector3 at)
  {
   if (Physics.Raycast(at + Vector3.up * 8f, Vector3.down, out var hit, 16f, ~0, QueryTriggerInteraction.Ignore))
    at.y = hit.point.y;
   return at;
  }

  static FreightPoint Point(Transform root, GameSession session, FreightAction action, string name, Vector3 at, float range = 2.3f)
  {
   var node = Child(root, name, at);
   var point = node.AddComponent<FreightPoint>();
   point.session = session;
   point.action = action;
   point.targetLabel = name.ToUpperInvariant();
   node.GetComponent<WorldInteractable>().range = range;
   return point;
  }

  static Material Material(string folder, string name) =>
   Need(AssetDatabase.LoadAssetAtPath<Material>(Prefix + "Art/" + folder + "/Materials/" + name + ".mat"), name);

  static GameObject Piece(Transform parent, string name, Vector3 at, Vector3 scale, Material material, Quaternion rotation)
  {
   var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
   go.name = name;
   go.transform.SetParent(parent);
   go.transform.SetPositionAndRotation(at, rotation);
   go.transform.localScale = scale;
   go.GetComponent<MeshRenderer>().sharedMaterial = material;
   Object.DestroyImmediate(go.GetComponent<Collider>());
   return go;
  }

  static void Install()
  {
   var old = Named(RootName);
   if (old) Object.DestroyImmediate(old);
   var session = Need(Object.FindAnyObjectByType<GameSession>(), "game session");
   var camp = Need(Named("Scavenger's camp"), "scavenger camp").transform;
   var waystation = Need(Object.FindObjectsByType<WardenWaystation>(FindObjectsInactive.Include).FirstOrDefault(w => w.id == "berms_mid"), "mid-Berms waystation");
   var root = new GameObject(RootName).transform;
   var state = root.gameObject.AddComponent<FreightPresentation>();
   state.session = session;

   var steel = Material("WardBuildings", "WB_BlackSteel");
   var chalk = Material("WardBuildings", "WB_PaintBone");
   var red = Material("WardShops", "WS_PaintRed");
   Physics.SyncTransforms();

   Vector3 pageAt = Ground(camp.position + camp.right * 4.1f + camp.forward * 2f);
   Point(root, session, FreightAction.Page, "Scavenger's last page", pageAt, 1.65f);
   var cairnCrate = Prop(root, "StreetDressing/SD_crate_wood", pageAt, camp.eulerAngles.y);
   cairnCrate.name = "Scavenger's notebook crate";
   foreach (var collider in cairnCrate.GetComponentsInChildren<Collider>())
    collider.enabled = false;
   Piece(root, "Scavenger's notebook cover", pageAt + Vector3.up * .446f, new Vector3(.29f, .034f, .21f), steel, camp.rotation);
   Piece(root, "Scavenger's loose last page", pageAt + Vector3.up * .466f, new Vector3(.23f, .004f, .19f), chalk, camp.rotation);

   Vector3 cairnAt = Ground(camp.position + new Vector3(-12f, 0, 7f));
   Vector3 railAt = Ground(camp.position + new Vector3(-34f, 0, 11f));
   var cairn = Point(root, session, FreightAction.Sketch, "Freight survey cairn", cairnAt);
   Prop(root, "WestGate/PH_RockA", cairnAt, 24).transform.localScale = Vector3.one * .35f;
   Prop(root, "WestGate/PH_RockB", cairnAt + Vector3.up * .33f, 71).transform.localScale = Vector3.one * .3f;
   Piece(root, "Cairn marked face", cairnAt + new Vector3(0, .5f, .25f), new Vector3(.32f, .24f, .04f), chalk, Quaternion.Euler(-15, 0, -11));

   Vector3 lane = Vector3.ProjectOnPlane(railAt - cairnAt, Vector3.up).normalized;
   Quaternion alongLane = Quaternion.LookRotation(lane);
   Vector3 side = Vector3.Cross(Vector3.up, lane);
   Vector3 sparFoot = Ground(cairnAt + lane * 4f);
   Piece(root, "Leaning freight spar", sparFoot + Vector3.up * 1.2f, new Vector3(.15f, 2.55f, .15f), steel, Quaternion.LookRotation(lane) * Quaternion.Euler(22, 0, 0));
   Piece(root, "Spar's painted loading vane", sparFoot + Vector3.up * 2.19f + lane * .4f, new Vector3(.32f, .17f, .41f), red, alongLane);
   Point(root, session, FreightAction.Lane, "Freight lane conditions", sparFoot + side * 1.25f, 1.55f);

   state.clearTrail = Child(root, "Spar shadow and exposed lane marks", sparFoot);
   for (int i = 0; i < 5; i++)
   {
    Vector3 mark = Ground(sparFoot + lane * (.7f + i * .8f));
    Piece(state.clearTrail.transform, "Shadow line on the freight ledge", mark + Vector3.up * .018f,
     new Vector3(.14f + i * .045f, .012f, .77f), steel, alongLane);
   }
   for (int i = 0; i < 6; i++)
   {
    Vector3 p = Ground(railAt + lane * ((i - 2) * .85f));
    Piece(root, "Recovered rail sleeper", p + Vector3.up * .06f, new Vector3(1.51f, .12f, .18f), steel, alongLane);
    foreach (float edge in new[] { -.52f, .52f })
     Piece(root, "Loading rail", p + side * edge + Vector3.up * .15f, new Vector3(.09f, .13f, .86f), steel, alongLane);
   }

   var console = Point(root, session, FreightAction.Conflict, "Loading rail report", railAt + side * 1.65f);
   Prop(root, "StreetDressing/SD_crate_wood", console.transform.position, 11);
   Piece(root, "Cached report receiver", console.transform.position + Vector3.up * .48f, new Vector3(.33f, .10f, .23f), steel, alongLane);
   Piece(root, "Cached report status strip", console.transform.position + Vector3.up * .535f, new Vector3(.24f, .014f, .058f), red, alongLane);

   var box = Point(root, session, FreightAction.Seals, "Freight seal box", railAt - side * 1.8f + lane * 1.8f, 1.95f);
   Prop(root, "StreetDressing/SD_ammo_crate_a", box.transform.position, 14);
   state.wreck = Prop(root, "OuterBermsDepot/DP_DeadWorker", Ground(railAt + lane * 2.5f), 61);
   state.wreck.SetActive(false);
   var beacon = Child(root, "Freight bearing beacon", console.transform.position + Vector3.up * 1.3f);
   state.bearingLight = beacon.AddComponent<Light>();
   state.bearingLight.color = new Color(1, .56f, .18f);
   state.bearingLight.range = 5;
   state.bearingLight.intensity = 3;
   state.bearingLight.enabled = false;
   state.bearingAudio = beacon.AddComponent<AudioSource>();
   state.bearingAudio.playOnAwake = false;
   state.bearingAudio.spatialBlend = 1;
   state.bearingAudio.minDistance = 5;
   state.bearingAudio.maxDistance = 42;
   state.bearingAudio.rolloffMode = AudioRolloffMode.Linear;
   state.repairLamp = Child(root, "Repaired rail status", railAt + side * 2.1f + Vector3.up * .65f);
   var repaired = state.repairLamp.AddComponent<Light>();
   repaired.color = new Color(.22f, 1, .56f);
   repaired.range = 3;
   repaired.intensity = 2;
   state.repairLamp.SetActive(false);

   state.routeStart = Child(root, "Worker patrol near end", Ground(railAt - lane * 3.5f)).transform;
   state.routeEnd = Child(root, "Worker patrol loading end", Ground(railAt + lane * 4.5f)).transform;
   state.worker = Prop(root, "OuterBerms/FeralWorkerDroid", state.routeStart.position);
   state.worker.name = "Freight loading worker";
   PrefabUtility.UnpackPrefabInstance(state.worker, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction);
   var original = Need(state.worker.GetComponent<FeralDroid>(), "worker controller");
   state.workerAnimation = original.animationSource;
   state.idle = original.idle;
   state.walk = original.walk;
   if (state.workerAnimation)
   {
    state.workerAnimation.wrapMode = WrapMode.Loop;
    foreach (var clip in new[] { state.idle, state.walk })
     if (clip && state.workerAnimation[clip.name] == null) state.workerAnimation.AddClip(clip, clip.name);
   }
   Object.DestroyImmediate(state.worker.GetComponent<LootSource>());
   foreach (var component in state.worker.GetComponents<MonoBehaviour>())
    if (component && !(component is Health)) Object.DestroyImmediate(component);
   state.workerHealth = Need(state.worker.GetComponent<Health>(), "worker vitality");
   state.workerHealth.max = 90;
   state.workerHealth.regenPerSecond = 0;
   state.workerReader = Point(state.worker.transform, session, FreightAction.Worker, "Freight worker", state.routeStart.position, 2.8f);
   state.worker.SetActive(false);

   Vector3 wp = waystation.transform.position;
   PutRelay(FreightAction.Maintain, "Local maintenance panel", new Vector3(-2.8f, 0, -1.7f), red);
   PutRelay(FreightAction.Listen, "Acknowledgement receiver", new Vector3(1.6f, 0, -3f), chalk);
   void PutRelay(FreightAction action, string name, Vector3 offset, Material accent)
   {
    Vector3 at = Ground(wp + offset);
    var point = Point(root, session, action, name, at, 1.65f);
    Piece(point.transform, name + " stand", at + Vector3.up * .4f, new Vector3(.18f, .8f, .18f), steel, Quaternion.identity);
    Piece(point.transform, name + " housing", at + Vector3.up * .83f, new Vector3(.44f, .18f, .32f), steel, Quaternion.identity);
    Piece(point.transform, name + " trim", at + Vector3.up * .93f, new Vector3(.4f, .035f, .24f), accent, Quaternion.identity);
   }

   Point(root, session, FreightAction.Water, "Ration court seal handoff", Ground(new Vector3(2, .05f, -27.7f)), 2.25f);
   Point(root, session, FreightAction.Caravan, "Node 07 seal handoff", Ground(new Vector3(8.7f, .05f, 30.35f)), 2.15f);
   state.water = Child(root, "Ration water running", Vector3.zero);
   var droplets = Need(AssetDatabase.LoadAssetAtPath<Material>(Prefix + "Art/NightLife/FX/NL_Steam.mat"), "transparent water droplets");
   var waterSurface = Material("Hydroponics", "HY_Water");
   var basin = Piece(state.water.transform, "Shallow water in ration trough", new Vector3(1.9f, .293f, -28.9f),
    new Vector3(2.8f, .009f, .43f), waterSurface, Quaternion.identity);
   basin.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
   foreach (float x in new[] { .85f, 1.55f, 2.25f, 2.95f })
    WaterStream(state.water.transform, new Vector3(x, .795f, -29.02f), droplets);
   state.water.SetActive(false);
   var dockCart = Need(Named("Porters' handcart waiting"), "Node 07 cart");
   bool baked = Object.FindObjectsByType<StaticRenderChunks>(FindObjectsInactive.Include)
    .SelectMany(c => c.sources ?? Array.Empty<Renderer>()).Any(r => r && r.transform.IsChildOf(dockCart.transform));
   state.cargoCart = !baked ? dockCart : Prop(root, "StreetDressing/SD_handcart", Ground(new Vector3(7.5f, .05f, 32.2f)), 160);
   if (baked) state.cargoCart.name = "Karaveen freight cart";
   foreach (var part in state.cargoCart.GetComponentsInChildren<Transform>(true))
    GameObjectUtility.SetStaticEditorFlags(part.gameObject, 0);
   if (!state.cargoCart.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled))
    throw new InvalidOperationException("The moving dock cart has no enabled renderer.");
   Debug.Log(baked ? "Freight uses a separate moving cart because the dock cart is in saved chunks." : "Freight dock cart is outside the saved chunks and can move.");
   state.loadedCargo = Child(root, "Karaveen cargo transferred", Ground(new Vector3(10.8f, .05f, 32.5f)));
   Prop(state.loadedCargo.transform, "StreetDressing/SD_crate_wood", state.loadedCargo.transform.position, 23);
   state.loadedCargo.SetActive(false);
   state.cartDestination = Child(root, "Cart departure", Ground(new Vector3(6.5f, .05f, 28.5f))).transform;

   LoadingJob(root, session, railAt, lane, side, steel, red);
   Dialogue(session);
   Landmarks(root);
   EditorSceneManager.MarkSceneDirty(scene);
   EditorSceneManager.SaveScene(scene);
   AssetDatabase.SaveAssets();
   Debug.Log($"Freight scene installed. Camp {pageAt:F2}, cairn {cairnAt:F2}, rail {railAt:F2}, waystation {wp:F2}.");
  }

  static void LoadingJob(Transform root, GameSession session, Vector3 rail, Vector3 lane, Vector3 side, Material steel, Material red)
  {
   var job = root.gameObject.AddComponent<FreightLoadingJob>();
   job.session = session;
   var winchAt = Ground(rail + lane * 2.7f + side * 1.6f);
   var winch = Child(root, "Freight loading winch", winchAt);
   job.loader = winch.AddComponent<WorldInteractable>();
   job.loader.range = 2;
   job.loader.prompt = "E · Offer to run the loading winch";
   job.loader.enabled = false;
   Prop(root, "StreetDressing/SD_tool_cart", winchAt, 77);

   var releaseAt = Ground(rail - lane * 2f + side * 2.3f);
   var release = Child(root, "Freight loading release", releaseAt);
   job.retreat = release.AddComponent<WorldInteractable>();
   job.retreat.range = 2;
   job.retreat.prompt = "E · Drop the load and withdraw";
   job.retreat.enabled = false;
   Piece(root, "Release post", releaseAt + Vector3.up * .55f, new Vector3(.09f, 1.14f, .09f), steel, Quaternion.identity);
   Piece(root, "Red release handle", releaseAt + Vector3.up * 1.07f, new Vector3(.23f, .10f, .10f), red, Quaternion.identity);

   job.patrolPost = Child(root, "Feral freight patrol post", Ground(rail + lane * 13)).transform;
   job.patrolPost.rotation = Quaternion.LookRotation(-lane);
   var prefab = Need(AssetDatabase.LoadAssetAtPath<GameObject>(Prefix + "Prefabs/OuterBerms/FeralWorkerDroid.prefab"), "patrol prefab");
   job.patrolPrefab = Need(prefab.GetComponent<FeralDroid>(), "patrol controller");

   job.loaded = Child(root, "Loaded freight pallet", rail + lane * 2.7f - side * 1.8f);
   Prop(job.loaded.transform, "WardLife/WL_Pallet", job.loaded.transform.position, 18);
   Prop(job.loaded.transform, "StreetDressing/SD_crate_wood", job.loaded.transform.position + Vector3.up * .12f, 18);
   job.loaded.SetActive(false);
  }

  static void Landmarks(Transform root)
  {
   var container = Need(Named("Landmarks"), "QA landmarks").transform;
   foreach (var point in root.GetComponentsInChildren<FreightPoint>(true))
   {
    string id = "freight_" + point.action.ToString().ToLowerInvariant();
    Landmark(container, id, point.transform.position + Vector3.up * .16f);
   }

   var daro = Need(Named("npc_walker_01"), "Daro walker");
   var walker = Need(daro.GetComponent<AmbientWalker>(), "Daro route");
   Landmark(container, "freight_daro", Ground(walker.waypoints[0].position + Vector3.right * .7f) + Vector3.up * .12f);
   Landmark(container, "freight_pell", new Vector3(11.15f, .5f, 30.3f));
   Landmark(container, "freight_oren", new Vector3(3.3f, .5f, -26.9f));
   var job = root.GetComponent<FreightLoadingJob>();
   Landmark(container, "freight_load", job.loader.transform.position + Vector3.up * .16f);
   Landmark(container, "freight_withdraw", job.retreat.transform.position + Vector3.up * .16f);
  }

  static void Landmark(Transform root, string id, Vector3 at)
  {
   var mark = root.Find(id);
   if (!mark) mark = Child(root, id, at).transform;
   mark.position = at;
  }

  static void WaterStream(Transform root, Vector3 nozzle, Material material)
  {
   // The Ward Life spouts end at y=.8, z=-29.02. The fall ends at the shallow running water level.
   WaterParticles("Flow from ration tap", nozzle, Vector3.down, .345f, .2f, .025f, .86f, .75f, 72, 1.7f);
   WaterParticles("Trough splash", new Vector3(nozzle.x, .302f, nozzle.z), Vector3.up, .22f, .6f, .041f, .46f, .63f, 14, 0);

   void WaterParticles(string name, Vector3 at, Vector3 direction, float lifetime, float speed, float size,
    float alpha, float gravity, float rate, float length)
   {
    var go = Child(root, name, at);
    go.transform.rotation = Quaternion.LookRotation(direction, Vector3.forward);
    var particles = go.AddComponent<ParticleSystem>();
    var main = particles.main;
    main.startLifetime = lifetime;
    main.startSpeed = new ParticleSystem.MinMaxCurve(speed * .8f, speed * 1.2f);
    main.startSize = new ParticleSystem.MinMaxCurve(size * .55f, size);
    main.startColor = new Color(.82f, .93f, 1, alpha);
    main.gravityModifier = gravity;
    main.maxParticles = Mathf.CeilToInt(rate * lifetime) + 3;
    var shape = particles.shape;
    shape.shapeType = ParticleSystemShapeType.Cone;
    shape.angle = direction == Vector3.down ? 1.5f : 38;
    shape.radius = .007f;
    var emission = particles.emission;
    emission.rateOverTime = rate;
    if (direction == Vector3.up)
    {
     var fade = particles.colorOverLifetime;
     fade.enabled = true;
     var gradient = new Gradient();
     gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
      new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(0, 1) });
     fade.color = new ParticleSystem.MinMaxGradient(gradient);
    }
    var renderer = go.GetComponent<ParticleSystemRenderer>();
    renderer.sharedMaterial = material;
    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
    renderer.renderMode = length > 0 ? ParticleSystemRenderMode.Stretch : ParticleSystemRenderMode.Billboard;
    renderer.lengthScale = length;
    renderer.velocityScale = .015f;
   }
  }

  static void Dialogue(GameSession session)
  {
   var pell = Need(AssetDatabase.LoadAssetAtPath<NpcDefinition>(Prefix + "Data/npc_pell.asset"), "Pell definition");
   AddTopic(pell, "manifest", "Can you check this freight mark?", $"flag:{Sketch}, !flag:{Conflict}", Manifest,
    "That's freight lot seven. Had a receiver down once, name's rubbed right through. The copy says manual release at the loading rail. Take this and read what the rail has cached.");
   AddTopic(pell, "water_result", "What of the shipment?", $"flag:{FirstDeliveryWater}, !flag:{SecondDelivery}", null,
    "Put it in the tally. Ration taps are running. I'll keep the Karaveen line open for the next shipment.");

   AddTopic(pell, "road_word", "Any word from the south road?", $"flag:{FirstDeliveryCaravan}", null,
    "Daro sent word from the first cistern. The pump held and they unloaded the jugs and grain. The consignment was worth the trip.");

   var oren = Need(AssetDatabase.LoadAssetAtPath<NpcDefinition>(Prefix + "Data/npc_oren.asset"), "Oren definition");
   AddTopic(oren, "water", "What would pump seals do here?", $"flag:{Seals}, !flag:{OrenHeard}", OrenHeard,
    "Header tank's full, but the manifold won't hold pressure. One set of seals would put four taps back in service. I can keep carrying cans until you choose.");
   AddTopic(oren, "remaining", "Can the ration court hold out?", $"flag:{FirstDeliveryCaravan}, !flag:{SecondDelivery}", null,
    "I'll keep the cans moving for now. Save the next seals for us. One set and these taps run.");

   var daroDef = AssetDatabase.LoadAssetAtPath<NpcDefinition>(DaroPath);
   if (!daroDef)
   {
    daroDef = ScriptableObject.CreateInstance<NpcDefinition>();
    daroDef.id = "npc_freight_daro";
    daroDef.displayName = "Daro";
    daroDef.role = "Karaveen caravan porter";
    daroDef.nodes = new[] { new DialogueNode { id = "greeting", title = "Karaveen porter",
     text = "I'm with the Karaveen. I haul the loads that have to go where the Tube doesn't.", choices = new[] { Close() } } };
    AssetDatabase.CreateAsset(daroDef, DaroPath);
   }
   AddTopic(daroDef, "karaveen", "What would pump seals do for the caravan?", $"flag:{Seals}, !flag:{CaravanHeard}", CaravanHeard,
    "The south road doesn't have a Tube. Our cart carries a pump to draw from the way cisterns, but it's leaking at the shaft. A set of seals gets us and the load moving.");
   AddTopic(daroDef, "remaining", "What about the caravan?", $"flag:{FirstDeliveryWater}, !flag:{SecondDelivery}", null,
    "We've held the cart at Node 07. Let Pell know if the next lot comes through. The cisterns on the road won't fill the pump by themselves.");
   var daro = Need(Named("npc_walker_01"), "Daro walker");
   var agent = daro.GetComponent<NpcAgent>() ?? daro.AddComponent<NpcAgent>();
   agent.definition = daroDef;
   agent.actor = Need(daro.GetComponentInChildren<ActorAnimation>(true), "Daro animation");
   agent.countsForCityVisit = false;
   if (!session.npcs.Contains(agent)) session.npcs = session.npcs.Append(agent).ToArray();
   EditorUtility.SetDirty(session);
   EditorUtility.SetDirty(agent);
  }

  static DialogueChoice Close() => new DialogueChoice { id = "close", label = "Take care.", action = "close" };

  static void AddTopic(NpcDefinition npc, string key, string label, string requires, string flag, string text)
  {
   string id = "freight_" + key;
   var roots = npc.nodes.Where(n => n.id != id).ToArray();
   foreach (var node in roots.Where(n => !n.id.StartsWith("freight_", StringComparison.Ordinal)))
   {
    var choice = new DialogueChoice { id = id, label = label, requires = requires, setFlag = flag, next = id };
    node.choices = new[] { choice }.Concat(node.choices?.Where(c => c.id != id) ?? Enumerable.Empty<DialogueChoice>()).ToArray();
   }
   npc.nodes = roots.Append(new DialogueNode { id = id, title = npc.role, text = text, choices = new[] { Close() } }).ToArray();
   EditorUtility.SetDirty(npc);
  }

  static void Verify()
  {
   var root = Need(Named(RootName), RootName);
   var state = Need(root.GetComponent<FreightPresentation>(), "freight presentation");
   var points = root.GetComponentsInChildren<FreightPoint>(true);
   foreach (FreightAction action in Enum.GetValues(typeof(FreightAction)))
    if (points.Count(p => p.action == action && p.session == state.session) != 1)
     throw new InvalidOperationException("Freight action missing or duplicated: " + action);
   var nodes = Object.FindObjectsByType<SalvageNode>(FindObjectsInactive.Include);
   foreach (var node in nodes)
    foreach (var use in root.GetComponentsInChildren<WorldInteractable>(true))
     if (Vector3.Distance(node.transform.position, use.transform.position) <= 4f)
      throw new InvalidOperationException($"{node.name} overlaps the interaction at {use.name}");
   Need(state.workerHealth, "worker vitality");
   Need(state.cartDestination, "cart destination");
   Need(state.water, "water effect");
   Need(state.wreck, "loading report wreck");
   Need(root.GetComponent<FreightLoadingJob>(), "repeat freight loading job");
   Debug.Log("Freight scene verification passed.");
  }
 }
}
