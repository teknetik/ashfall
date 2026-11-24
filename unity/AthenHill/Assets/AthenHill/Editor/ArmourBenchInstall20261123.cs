using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace AthenHill.Editor
{
    /// <summary>
    /// 23 November 2026: Torr's armour bench goes live in the Repairs room, and the proof post goes up at the Warden range
    /// (armour crafting phase 3 step 3, art/armour_crafting_20261122/phase3/DESIGN.md section 6; run order, risks and what
    /// is unverified in phase3/step3/README.md). Modelled on WardArmouryPass20261122 and AssemblyBenchInstall20261120.
    ///
    /// Needs phase3/step3/runtime.py applied first (AssemblySession.secondary, sharesTable, partsOnlyWhenOpen; the opener
    /// chain; BenchTutor and BenchLook bound to Brann's station). install.sh refuses to run without it.
    ///
    ///  install   under "Repairs armoury interior": the vest job (VestBenchStandIns) and the plate repair
    ///            (VestServiceBenchStandIns) on Torr's bench top, both at station_armour_bench, the repair's parts shown
    ///            only while it is open; the bench roots join the room's InteriorLighting. The inert "Armour bench station"
    ///            from the armoury pass goes live and becomes Torr's NpcAgent.workbench (his "Let's build it." and "Show me
    ///            the plate." open it); its E prompt stays off, so only Torr opens the bench. FieldOrders guidance target
    ///            armoury_bench on the station. Two review cameras at the bench. The proof post (Health + ProofPost) as its
    ///            own scene root beside Ossa's plates, clear of the range primer's lanes and of the shots at the post,
    ///            with cam_proof_post at the firing line and a landmark proof_post. Re-runnable: replaces what it made.
    ///  verify    saved-scene checks -> unity/evidence/armour_crafting/20261123/bench/verify.json; also that Torr still
    ///            needs sight to be talked to and that Brann's bench is the only live Steady Hands station.
    ///  rollback  takes out what install made and puts the station back to inert, from state.json.
    ///
    /// Refuses a scene it does not know: no armoury, a live station or a Torr workbench it did not set, objects of its own
    /// without a state.json, the range plates moved, or something already standing where the post goes.
    /// Batch: -executeMethod AthenHill.Editor.ArmourBenchInstall20261123.RunBatch --steps install,verify -nographics.
    /// </summary>
    public static class ArmourBenchInstall20261123
    {
        const string Name = "ArmourBenchInstall20261123";
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Work = "../../art/armour_crafting_20261122/phase3/step3/";
        const string StatePath = Work + "state.json";
        const string Evidence = "../evidence/armour_crafting/20261123/bench/";
        const string RecordPath = "Assets/AthenHill/Art/WardShops/Models/repairs.json";
        const string DataDir = "Assets/AthenHill/Data/Assembly/";
        const string CatalogPath = "Assets/AthenHill/Data/Crafting/WardCrafting.asset";
        const string OrdersPath = "Assets/AthenHill/Data/Crafting/WardFieldOrders.asset";
        const string VestModel = "Assets/AthenHill/Art/Armour/TutorialSet/TS_FieldVest.glb";
        const string PostMaterial = "Assets/AthenHill/Art/BuildingMaterials/WardConcrete/WardConcrete.mat";

        const string ArmouryRoot = "Repairs armoury interior";      // WardArmouryPass20261122.RootName
        const string StationName = "Armour bench station";
        const string ShopPath = "Ward shops (north avenue)/Repairs";
        const string TorrPath = "Colonists/npc_torr";
        const string SteadyRoot = "Steady Hands bench";             // AssemblyBenchInstall20261120.RootName
        public const string StationId = "station_armour_bench";
        const string BrannStation = "station_field_fabricator";
        const string OrderId = "order_nothing_off_the_shelf";
        const string GuidanceKey = "armoury_bench";
        const string GuidanceLabel = "TORR · ARMOUR BENCH";
        const string CamRoot = "Armour bench review cameras";
        public const string PostRoot = "Warden range proof post";
        const string PostLandmark = "proof_post";
        const string FiringLandmark = "checkpoint_firingline";
        const int NotPlayer = ~(1 << 8);

        static readonly (string name, string prefab, string recipe, bool onlyWhenOpen)[] Benches =
        {
            ("Armour bench (vest)", DataDir + "VestBenchStandIns.prefab", "recipe_field_vest", false),
            ("Armour bench (plate repair)", DataDir + "VestServiceBenchStandIns.prefab", "recipe_field_vest_service", true),
        };

        // shop-local metres (x along the facade, +z out to the avenue; y absolute, the shop stands at y 0)
        static readonly (string name, Vector3 pos, Vector3 target, float fov)[] Cameras =
        {
            ("cam_armour_bench_job", new Vector3(-.6f, 2.25f, -3.85f), new Vector3(-.6f, 1.42f, -5.4f), 55),
            ("cam_armour_bench_torr", new Vector3(.75f, 2.0f, -4.1f), new Vector3(-.6f, 1.55f, -6.0f), 50),
        };

        // the Warden range (OuterBermsInstaller): the primer's three plates, Ossa; the post goes south of plate 1,
        // outside the fan of lanes from the firing line to the plates
        static readonly Vector2[] Plates = { new Vector2(-78f, 11f), new Vector2(-80.5f, 15.5f), new Vector2(-77.5f, 20f) };
        static readonly Vector2 Ossa = new Vector2(-63.4f, 2.6f);
        static readonly Vector2 PostAt = new Vector2(-77f, 5.5f);
        const float EyeHeight = 1.75f;                                    // cam_checkpoint_plate*: 1.75 m over the firing line
        static readonly Vector3 PostAim = new Vector3(0, 1.25f, -.2f);    // the backboard's centre: what the shots hit

        // ------------------------------------------------------------------ helpers
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;
        static JArray J(Vector3 v) => new JArray(Math.Round(v.x, 3), Math.Round(v.y, 3), Math.Round(v.z, 3));
        static Vector3 V3(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);
        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);
        static Vector3 Flat(Vector2 v) => new Vector3(v.x, 0, v.y);
        static JObject LoadState() => File.Exists(StatePath) ? JObject.Parse(File.ReadAllText(StatePath)) : new JObject();
        static void SaveState(JObject state)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(StatePath));
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
        }
        static Transform Find(Scene scene, string path)
        {
            var parts = path.Split('/');
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            if (!root) return null;
            var t = root.transform;
            for (int i = 1; i < parts.Length && t; i++) t = t.Find(parts[i]);
            return t;
        }
        static IEnumerable<Transform> All(Scene scene) => scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Transform>(true));
        static void Moved(UnityEngine.Object o)
        {
            EditorUtility.SetDirty(o);
            if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o);
        }
        static float SegmentDistance(Vector3 p, Vector3 a, Vector3 b)
        {
            p = Flat(p); a = Flat(a); b = Flat(b);
            var ab = b - a; float len = ab.sqrMagnitude;
            float t = len < 1e-6f ? 0 : Mathf.Clamp01(Vector3.Dot(p - a, ab) / len);
            return Vector3.Distance(p, a + ab * t);
        }
        static float? Ground(Vector3 at, Transform ignore = null)
        {
            var hits = Physics.RaycastAll(new Vector3(at.x, at.y + 60, at.z), Vector3.down, 200, NotPlayer, QueryTriggerInteraction.Ignore);
            var h = hits.Where(x => !ignore || !x.collider.transform.IsChildOf(ignore)).OrderBy(x => x.distance).Cast<RaycastHit?>().FirstOrDefault();
            return h?.point.y;
        }

        /// What install and verify need from the scene, or the reasons it is not a scene this pass knows.
        sealed class Ctx
        {
            public Scene scene; public Transform armoury, shop, torr, station, landmarks, steady;
            public NpcAgent agent; public CraftingStationMarker marker; public WorldInteractable prompt;
            public GameSession session; public FieldOrders orders; public CraftingSession crafting; public PlayerCombat player;
            public InteriorLighting light; public FieldOrder order; public JToken interior;
            public Health[] plates; public Vector3 firingEye; public bool installedHere;
            public readonly List<string> bad = new List<string>();
        }

        static Ctx Read(Scene scene, JObject state)
        {
            var c = new Ctx { scene = scene };
            var bad = c.bad;
            c.armoury = Find(scene, ArmouryRoot);
            if (!c.armoury) { bad.Add("no " + ArmouryRoot + " (run the armoury pass first)"); return c; }
            c.shop = Find(scene, ShopPath); if (!c.shop) bad.Add("no " + ShopPath);
            c.torr = Find(scene, TorrPath); if (!c.torr) bad.Add("no " + TorrPath);
            c.agent = c.torr ? c.torr.GetComponent<NpcAgent>() : null; if (c.torr && !c.agent) bad.Add("Torr has no NpcAgent");
            c.station = c.armoury.Find(StationName);
            c.marker = c.station ? c.station.GetComponent<CraftingStationMarker>() : null;
            c.prompt = c.station ? c.station.GetComponent<WorldInteractable>() : null;
            if (!c.marker || !c.prompt || c.marker.stationId != StationId) bad.Add("no " + StationName + " with " + StationId + " and its prompt under the armoury");
            c.light = c.armoury.GetComponent<InteriorLighting>(); if (!c.light) bad.Add("the armoury has no InteriorLighting");
            c.session = UnityEngine.Object.FindAnyObjectByType<GameSession>(FindObjectsInactive.Include);
            if (!c.session) { bad.Add("no GameSession"); return c; }
            c.orders = c.session.GetComponent<FieldOrders>(); if (!c.orders) bad.Add("no FieldOrders on the GameSession");
            c.crafting = c.session.GetComponent<CraftingSession>(); if (!c.crafting) bad.Add("no CraftingSession on the GameSession");
            c.player = UnityEngine.Object.FindAnyObjectByType<PlayerCombat>(FindObjectsInactive.Include); if (!c.player) bad.Add("no PlayerCombat");
            var bridge = UnityEngine.Object.FindAnyObjectByType<AthenDebugBridge>(FindObjectsInactive.Include);
            c.landmarks = bridge && bridge.landmarks ? bridge.landmarks : scene.GetRootGameObjects().FirstOrDefault(g => g.name == "Landmarks")?.transform;
            if (!c.landmarks) bad.Add("no Landmarks");
            c.steady = Find(scene, SteadyRoot); if (!c.steady) bad.Add("no " + SteadyRoot + " (Steady Hands)");
            try { c.interior = JObject.Parse(File.ReadAllText(RecordPath))["interior"]; } catch (Exception e) { bad.Add("repairs.json: " + e.Message); }
            if (c.interior == null || c.interior["bench"] == null || c.interior["bounds"] == null) bad.Add("repairs.json has no interior bench or bounds");

            // data: the recipes at Torr's station, the order and its guidance, the two bench prefabs
            var catalog = AssetDatabase.LoadAssetAtPath<CraftingCatalog>(CatalogPath);
            foreach (var b in Benches)
            {
                if (!catalog || !catalog.recipes.Any(r => r != null && r.id == b.recipe && r.stationId == StationId)) bad.Add(b.recipe + " is not made at " + StationId);
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(b.prefab);
                var pb = prefab ? prefab.GetComponent<AssemblyBench>() : null;
                if (!pb || !prefab.GetComponent<AssemblySession>()) { bad.Add(b.prefab + " has no AssemblyBench and AssemblySession at its root"); continue; }
                if (!pb.recipe || pb.recipe.data == null || pb.recipe.data.craftRecipeId != b.recipe) bad.Add(b.prefab + " is not the " + b.recipe + " job");
                if (!pb.surface || !pb.cameraRoot) bad.Add(b.prefab + " has no surface or camera root");
            }
            var set = AssetDatabase.LoadAssetAtPath<FieldOrderSet>(OrdersPath);
            c.order = set ? set.orders.FirstOrDefault(o => o != null && o.id == OrderId) : null;
            if (c.order == null) bad.Add("no " + OrderId);
            else if (c.order.testFireRadius <= 0) bad.Add(OrderId + " has no firing line");
            if (!set || set.GuidanceFor(StationId) != GuidanceKey) bad.Add("stationGuidance does not send " + StationId + " to " + GuidanceKey);
            if (!AssetDatabase.LoadAssetAtPath<GameObject>(VestModel)) bad.Add("no " + VestModel);

            // Steady Hands as it was: one live station_field_fabricator, its bench the only non-secondary session
            var live = All(scene).Select(t => t.GetComponent<CraftingStationMarker>()).Where(m => m && m.enabled && m.gameObject.activeInHierarchy).ToArray();
            if (live.Count(m => m.stationId == BrannStation) != 1) bad.Add("not exactly one live " + BrannStation);
            var steadySession = c.steady ? c.steady.GetComponent<AssemblySession>() : null;
            if (!steadySession || !steadySession.bench || steadySession.bench.stationId != BrannStation || steadySession.secondary || steadySession.sharesTable || steadySession.partsOnlyWhenOpen)
                bad.Add("the Steady Hands bench is not as installed (station, or a phase 3 field set on it)");

            // the range: the primer's plates where OuterBermsInstaller put them, the firing line's landmark
            var plateTargets = All(scene).Where(t => t.name.StartsWith("Range plate ") && t.GetComponent<RangeTarget>()).ToArray();
            c.plates = Plates.Select(p => plateTargets.Where(t => Vector3.Distance(Flat(t.position), Flat(p)) < .6f).Select(t => t.GetComponentInChildren<Health>(true) ?? t.GetComponentInParent<Health>()).FirstOrDefault()).ToArray();
            if (plateTargets.Length != 3 || c.plates.Any(h => !h)) bad.Add("the three range plates are not where OuterBermsInstaller put them");
            var line = c.landmarks ? c.landmarks.Find(FiringLandmark) : null;
            if (!line) bad.Add("no landmark " + FiringLandmark);
            else c.firingEye = line.position + Vector3.up * EyeHeight;
            if (c.order != null && line && !FieldOrderProgress.AtFiringLine(c.order, line.position)) bad.Add(FiringLandmark + " is outside the vest order's firing line");

            // what is ours, and whether this pass put it there
            bool ours = Benches.Any(b => c.armoury.Find(b.name)) || c.armoury.Find(CamRoot) || scene.GetRootGameObjects().Any(g => g.name == PostRoot)
                || (c.orders && c.orders.guidanceTargets.Any(t => t != null && t.key == GuidanceKey));
            bool liveStation = c.station && (c.station.gameObject.activeSelf || (c.marker && c.marker.enabled));
            c.installedHere = state["installed"]?.Type == JTokenType.Boolean && (bool)state["installed"];
            if (!c.installedHere)
            {
                if (ours) bad.Add("objects of this pass are in the scene but state.json does not say it installed them");
                if (liveStation) bad.Add(StationName + " is already live");
                if (c.agent && c.agent.workbench) bad.Add("Torr already has a workbench (" + PathOf(c.agent.workbench.transform) + ")");
                if (c.prompt && c.prompt.enabled) bad.Add("the armour bench prompt is on");
            }
            else if (c.agent && c.agent.workbench && c.agent.workbench != c.marker) bad.Add("Torr's workbench is not the armour station (" + PathOf(c.agent.workbench.transform) + ")");
            if (c.agent && !c.agent.talkNeedsSight) bad.Add("Torr does not need sight to be talked to (armoury not installed as phase 1 left it)");
            return c;
        }

        // ------------------------------------------------------------------ the range
        /// Why the post at `post` would get in the primer's way or the primer in its way (empty: clear). Flat distances.
        static List<string> RangeClearance(Vector3 post, Vector3 fire, float radius, Vector3 eye, IEnumerable<Health> plates)
        {
            var bad = new List<string>();
            var plateAt = plates.Select(h => Flat(h.AimPoint)).ToArray();
            float out_ = Vector3.Distance(Flat(post), Flat(fire)) - radius;
            if (out_ < 6) bad.Add($"the post is {out_:0.0} m outside the firing line (want 6)");
            for (int i = 0; i < plateAt.Length; i++)
                if (Vector3.Distance(Flat(post), plateAt[i]) < 3) bad.Add($"the post is within 3 m of plate {i + 1}");
            var from = new List<Vector3> { Flat(fire), Flat(eye) };
            for (int k = 0; k < 8; k++) { float a = k * Mathf.PI / 4; from.Add(Flat(fire) + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * radius * .9f); }
            foreach (var s in from)
            {
                var d = Flat(post) - s; var beyond = s + d.normalized * (d.magnitude + 15);
                for (int i = 0; i < plateAt.Length; i++)
                {
                    if (SegmentDistance(post, s, plateAt[i]) < 1.2f) bad.Add($"the post stands in the lane to plate {i + 1} from {s}");
                    if (SegmentDistance(plateAt[i], s, beyond) < 1.2f) bad.Add($"a shot at the post from {s} passes plate {i + 1}");
                }
                if (SegmentDistance(Flat(Ossa), s, beyond) < 1.5f) bad.Add($"Ossa stands in the line of a shot at the post from {s}");
            }
            return bad.Distinct().ToList();
        }

        /// The plates of the primer are each the first thing a shot from the line meets (the primer still works).
        static List<string> PlatesSeen(Vector3 eye, Health[] plates)
        {
            var bad = new List<string>();
            for (int i = 0; i < plates.Length; i++)
            {
                if (!Physics.Linecast(eye, plates[i].AimPoint, out var hit, NotPlayer, QueryTriggerInteraction.Ignore)) bad.Add($"plate {i + 1}: nothing to hit on the line");
                else if (hit.collider.GetComponentInParent<Health>() != plates[i]) bad.Add($"plate {i + 1} is hidden from the firing line by {PathOf(hit.collider.transform)}");
            }
            return bad;
        }

        static Transform Box(Transform parent, string name, Vector3 local, Vector3 size, Material mat)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name; go.transform.SetParent(parent, false);
            go.transform.localPosition = local; go.transform.localScale = size;
            if (mat) go.GetComponent<Renderer>().sharedMaterial = mat;
            return go.transform;
        }

        // ------------------------------------------------------------------ install
        public static string Install()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var state = LoadState();
            Physics.SyncTransforms();
            var c = Read(scene, state);
            if (c.bad.Count > 0) throw new Exception("refused: " + string.Join("; ", c.bad));

            // what was there before, recorded once (a re-run never takes its own output for the original)
            if (state["before"] == null)
                state["before"] = new JObject
                {
                    ["torrWorkbench"] = c.agent.workbench ? PathOf(c.agent.workbench.transform) : null,
                    ["stationActive"] = c.station.gameObject.activeSelf, ["markerEnabled"] = c.marker.enabled, ["promptEnabled"] = c.prompt.enabled,
                    ["interiorRoots"] = new JArray(c.light.interiorRoots.Where(t => t).Select(t => PathOf(t))),
                    ["landmark"] = c.landmarks.Find(PostLandmark) != null,
                };

            // a re-run replaces what it made
            foreach (var b in Benches) { var old = c.armoury.Find(b.name); if (old) UnityEngine.Object.DestroyImmediate(old.gameObject); }
            var oldCams = c.armoury.Find(CamRoot); if (oldCams) UnityEngine.Object.DestroyImmediate(oldCams.gameObject);
            var oldPost = scene.GetRootGameObjects().FirstOrDefault(g => g.name == PostRoot); if (oldPost) UnityEngine.Object.DestroyImmediate(oldPost);
            c.light.interiorRoots = c.light.interiorRoots.Where(t => t).ToArray();
            Physics.SyncTransforms();

            // the post's ground and that nothing already stands there (checked before anything is built)
            var postGround = Ground(new Vector3(PostAt.x, 0, PostAt.y));
            if (postGround == null) throw new Exception("refused: no ground under the proof post at " + PostAt);
            var postBase = new Vector3(PostAt.x, postGround.Value, PostAt.y);
            var standing = Physics.OverlapBox(postBase + Vector3.up * 1.2f, new Vector3(.6f, 1.05f, .6f), Quaternion.identity, NotPlayer, QueryTriggerInteraction.Ignore)
                .Where(x => !(x is TerrainCollider)).Select(x => PathOf(x.transform)).ToArray();
            if (standing.Length > 0) throw new Exception("refused: something stands where the post goes: " + string.Join(", ", standing.Take(4)));
            var clear = RangeClearance(postBase, c.order.testFireAt, c.order.testFireRadius, c.firingEye, c.plates);
            clear.AddRange(PlatesSeen(c.firingEye, c.plates));
            if (clear.Count > 0) throw new Exception("refused: " + string.Join("; ", clear));

            // ---- the benches: on Torr's bench top, facing the bench front (the prefab's +z is the player's side)
            var bench = c.interior["bench"];
            var centre = new Vector3(((float)bench["x0"] + (float)bench["x1"]) / 2, (float)bench["top"], ((float)bench["z0"] + (float)bench["z1"]) / 2);
            var top = c.shop.TransformPoint(centre);
            var made = new List<AssemblySession>();
            foreach (var b in Benches)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(b.prefab);
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, c.armoury);
                go.name = b.name;
                var ab = go.GetComponent<AssemblyBench>(); var s = go.GetComponent<AssemblySession>();
                go.transform.rotation = c.shop.rotation;
                go.transform.position = top;
                go.transform.position += top - ab.surface.position;      // the work surface on the bench top, centred
                ab.stationId = StationId; Moved(ab);
                s.secondary = true; s.partsOnlyWhenOpen = b.onlyWhenOpen; s.session = c.session; Moved(s);
                Moved(go.transform);
                made.Add(s);
            }
            made[0].sharesTable = made[1]; made[1].sharesTable = made[0];
            foreach (var s in made) Moved(s);
            c.light.interiorRoots = c.light.interiorRoots.Concat(made.Select(s => s.transform)).Distinct().ToArray();
            Moved(c.light);

            // ---- the station: live, Torr's workbench, no E prompt (only Torr opens the bench)
            c.station.gameObject.SetActive(true);
            c.marker.enabled = true; c.marker.session = c.session; Moved(c.marker);
            c.prompt.enabled = false; Moved(c.prompt);
            c.agent.workbench = c.marker; Moved(c.agent);

            // ---- order guidance
            c.orders.guidanceTargets = c.orders.guidanceTargets.Where(t => t != null && t.key != GuidanceKey)
                .Append(new FieldOrders.Target { key = GuidanceKey, label = GuidanceLabel, point = c.station }).ToArray();
            Moved(c.orders);

            // ---- review cameras at the bench
            var camRoot = new GameObject(CamRoot).transform; camRoot.SetParent(c.armoury, false);
            camRoot.SetPositionAndRotation(c.shop.position, c.shop.rotation);
            foreach (var (name, pos, target, fov) in Cameras)
            {
                var go = new GameObject(name); go.transform.SetParent(camRoot, false);
                go.transform.localPosition = pos; go.transform.localRotation = Quaternion.LookRotation(target - pos, Vector3.up);
                var cam = go.AddComponent<Camera>(); cam.enabled = false; cam.fieldOfView = fov; cam.nearClipPlane = .05f; cam.farClipPlane = 650;
            }

            // ---- the proof post: faces the firing line; the backboard takes the shots, the vest hangs in front of it
            var postGo = new GameObject(PostRoot);
            var face = Flat(c.order.testFireAt) - Flat(postBase);
            postGo.transform.SetPositionAndRotation(postBase, Quaternion.LookRotation(face.normalized, Vector3.up));
            var mat = AssetDatabase.LoadAssetAtPath<Material>(PostMaterial);
            Box(postGo.transform, "Foot", new Vector3(0, .06f, -.22f), new Vector3(.62f, .12f, .62f), mat);
            Box(postGo.transform, "Upright", new Vector3(0, 1.1f, -.27f), new Vector3(.14f, 2.2f, .14f), mat);
            Box(postGo.transform, "Crossbar", new Vector3(0, 1.82f, -.24f), new Vector3(.9f, .1f, .1f), mat);
            Box(postGo.transform, "Backboard", new Vector3(0, PostAim.y, PostAim.z), new Vector3(.62f, .8f, .05f), mat);
            var health = postGo.AddComponent<Health>();
            health.max = 100000; health.aimOffset = PostAim; health.aimTarget = true;
            var post = postGo.AddComponent<ProofPost>();
            post.orders = c.orders; post.crafting = c.crafting; post.player = c.player; post.itemId = "field_vest"; post.slot = "armour_chest";
            var shown = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(VestModel), postGo.transform);
            shown.name = "Shown vest";
            shown.transform.localPosition = Vector3.zero; shown.transform.localRotation = Quaternion.identity;
            foreach (var col in shown.GetComponentsInChildren<Collider>(true)) UnityEngine.Object.DestroyImmediate(col);   // the backboard counts the hits
            shown.SetActive(false);                                     // ProofPost shows it while the proof is due
            post.shown = shown;
            var camGo = new GameObject("cam_proof_post"); camGo.transform.SetParent(postGo.transform, true);
            camGo.transform.SetPositionAndRotation(c.firingEye, Quaternion.LookRotation(postGo.transform.TransformPoint(PostAim) - c.firingEye, Vector3.up));
            var pc = camGo.AddComponent<Camera>(); pc.enabled = false; pc.fieldOfView = 50; pc.nearClipPlane = .05f; pc.farClipPlane = 650;
            var mark = c.landmarks.Find(PostLandmark);
            if (!mark) { mark = new GameObject(PostLandmark).transform; mark.SetParent(c.landmarks, false); }
            var stand = postBase + face.normalized * 2.5f;
            mark.SetPositionAndRotation(new Vector3(stand.x, Ground(stand, postGo.transform) ?? postBase.y, stand.z), Quaternion.LookRotation(-face.normalized, Vector3.up));
            EditorUtility.SetDirty(c.landmarks);

            state["installed"] = true;
            state["installedUtc"] = DateTime.UtcNow.ToString("o");
            SaveState(state);                                       // before the scene, so a saved scene can always be rolled back
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("scene did not save");
            return $"benches {string.Join(", ", made.Select(s => s.name + " at " + s.transform.position))}; station live, Torr's workbench; " +
                   $"guidance {GuidanceKey}; post at {postBase}, facing {face.normalized}";
        }

        // ------------------------------------------------------------------ verify
        public static string Verify()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Physics.SyncTransforms();
            var state = LoadState();
            var c = Read(scene, state);
            var problems = new List<string>(c.bad);
            var open = new List<string>();
            var r = new Dictionary<string, object>();
            void Check(bool ok, string what) { if (!ok) problems.Add(what); }
            if (!c.installedHere) throw new Exception("verify: state.json does not say it is installed");
            if (!c.armoury || !c.shop || !c.session || c.interior == null) throw new Exception("verify: " + string.Join("; ", c.bad));

            // ---- benches
            var bench = c.interior["bench"];
            var bmin = V3(c.interior["bounds"][0]); var bmax = V3(c.interior["bounds"][1]);
            var sessions = new List<AssemblySession>();
            foreach (var b in Benches)
            {
                var t = c.armoury.Find(b.name);
                var ab = t ? t.GetComponent<AssemblyBench>() : null; var s = t ? t.GetComponent<AssemblySession>() : null;
                if (!ab || !s) { problems.Add("no bench " + b.name); continue; }
                sessions.Add(s);
                Check(t.gameObject.activeInHierarchy && ab.enabled && s.enabled, b.name + " is not active");
                Check(ab.stationId == StationId, b.name + " is not at " + StationId);
                Check(ab.recipe && ab.recipe.data != null && ab.recipe.data.craftRecipeId == b.recipe, b.name + " is not the " + b.recipe + " job");
                Check(s.secondary && s.partsOnlyWhenOpen == b.onlyWhenOpen, b.name + ": secondary / partsOnlyWhenOpen");
                Check(c.light.interiorRoots.Contains(t), b.name + " is not in the armoury's interior roots");
                Check(Quaternion.Angle(t.rotation, c.shop.rotation) < .5f, b.name + " does not face the bench front");
                var su = c.shop.InverseTransformPoint(ab.surface.position);
                r[b.name + " surface (shop local)"] = J(su);
                Check(Mathf.Abs(su.y - (float)bench["top"]) < .01f, b.name + $": the surface is at {su.y:0.000}, the bench top at {(float)bench["top"]}");
                Check(su.x > (float)bench["x0"] && su.x < (float)bench["x1"] && su.z > (float)bench["z0"] && su.z < (float)bench["z1"], b.name + ": the surface point is off the bench top");
                float halfDepth = ((float)bench["z1"] - (float)bench["z0"]) / 2, halfWidth = ((float)bench["x1"] - (float)bench["x0"]) / 2;
                if (ab.reach.y > halfDepth + .01f || ab.reach.x > halfWidth + .01f)
                    open.Add($"{b.name}: reach {ab.reach} is wider than the bench top's half size ({halfWidth:0.00}, {halfDepth:0.00}); a part put down at the edge may hang over");
                var cams = ab.cameraRoot ? ab.cameraRoot.GetComponentsInChildren<Camera>(true).Where(x => x.name.StartsWith("cam_bench_")).ToArray() : new Camera[0];
                r[b.name + " shots"] = cams.Select(x => x.name).ToArray();
                Check(cams.Length >= 6, b.name + " has fewer than six bench shots");
                foreach (var cam in cams)
                {
                    var local = c.shop.InverseTransformPoint(cam.transform.position);
                    if (local.x < bmin.x + .05f || local.x > bmax.x - .05f || local.y > bmax.y - .05f || local.z < bmin.z + .05f || local.z > bmax.z)
                        problems.Add($"{b.name}: {cam.name} is outside the room at {local}");
                    var aim = ab.surface.position + ab.surface.up * .05f;
                    if (Physics.Linecast(cam.transform.position, aim, out var hit, ~0, QueryTriggerInteraction.Ignore)
                        && !sessions.Concat(Benches.Select(x => c.armoury.Find(x.name)).Where(x => x).Select(x => x.GetComponent<AssemblySession>())).Any(x => x && hit.collider.transform.IsChildOf(x.transform)))
                        problems.Add($"{b.name}: {PathOf(hit.collider.transform)} is between {cam.name} and the work");
                }
            }
            if (sessions.Count == 2)
                Check(sessions[0].sharesTable == sessions[1] && sessions[1].sharesTable == sessions[0], "the two armour jobs do not share the table");
            var camRoot = c.armoury.Find(CamRoot);
            Check(camRoot && Cameras.All(x => camRoot.Find(x.name) && camRoot.Find(x.name).GetComponent<Camera>()), "armour bench review cameras");

            // ---- station and Torr
            var markers = All(scene).Select(t => t.GetComponent<CraftingStationMarker>()).Where(m => m).ToArray();
            Check(markers.Count(m => m.stationId == StationId) == 1, "not exactly one " + StationId + " marker");
            Check(c.station.gameObject.activeInHierarchy && c.marker.enabled && c.marker.session == c.session, "the armour station is not live");
            Check(!c.prompt.enabled, "the armour bench has an E prompt (only Torr opens it)");
            Check(c.agent.workbench == c.marker, "Torr's workbench is not the armour station");
            Check(c.agent.talkNeedsSight, "Torr does not need sight to be talked to");
            Check(c.session.npcs.Where(n => n && n != c.agent).All(n => !n.talkNeedsSight), "another colonist needs sight to be talked to");
            var torrNodes = c.agent.definition ? c.agent.definition.nodes : null;
            foreach (var node in new[] { "torr_ready", "proof_repair" })
                Check(torrNodes != null && torrNodes.Any(n => n != null && n.id == node && n.choices != null && n.choices.Any(x => x != null && x.action == "fabricator")), "Torr's " + node + " has no fabricator choice");

            // ---- Steady Hands unchanged: Brann's bench the only live station_field_fabricator and the only primary session
            var liveBrann = markers.Where(m => m.stationId == BrannStation && m.enabled && m.gameObject.activeInHierarchy).ToArray();
            Check(liveBrann.Length == 1, $"{liveBrann.Length} live {BrannStation} stations (want Brann's alone)");
            // (24 Nov 2026, crafting depth: the job benches of BrannJobsPass20261124 are other passes' own sessions and are left out)
            var allSessions = All(scene).Select(t => t.GetComponent<AssemblySession>()).Where(s => s && !new[] { "Brann bench jobs", "Fabrication bench", "Torr bench jobs" }.Contains(s.transform.root.name)).ToArray();
            r["sessions"] = allSessions.Select(s => PathOf(s.transform) + (s.secondary ? " (secondary)" : "")).ToArray();
            Check(allSessions.Length == 3, allSessions.Length + " bench sessions in the scene (want Brann's and Torr's two)");
            Check(allSessions.Count(s => !s.secondary) == 1 && allSessions.Single(s => !s.secondary).transform == c.steady, "Brann's bench is not the only primary session");
            var brann = c.session.npcs.FirstOrDefault(n => n && n.definition && n.definition.id == "npc_brann");
            Check(!brann || (brann.workbench && brann.workbench.stationId == BrannStation), "Brann's workbench changed");
            foreach (var tutor in UnityEngine.Object.FindObjectsByType<BenchTutor>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                Check(tutor.stationId == BrannStation, "a bench tutor is not bound to Brann's station");
            foreach (var look in UnityEngine.Object.FindObjectsByType<BenchLook>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                Check(look.stationId == BrannStation, "a bench look is not bound to Brann's station");

            // ---- guidance
            var targets = c.orders.guidanceTargets.Where(t => t != null && t.key == GuidanceKey).ToArray();
            Check(targets.Length == 1 && targets[0].point == c.station, "guidance " + GuidanceKey + " does not point at the armour station");

            // ---- the proof post
            var postGo = scene.GetRootGameObjects().FirstOrDefault(g => g.name == PostRoot);
            if (!postGo) problems.Add("no proof post");
            else
            {
                var post = postGo.GetComponent<ProofPost>(); var health = postGo.GetComponent<Health>();
                Check(post && health && health.max >= 100000, "the post has no ProofPost or a Health that can fall");
                if (post)
                {
                    Check(post.orders == c.orders && post.crafting == c.crafting && post.player == c.player, "the post is not wired to orders, crafting and the player");
                    Check(post.shown && !post.shown.activeSelf && post.shown.transform.IsChildOf(postGo.transform), "the shown vest is missing or shows before the proof");
                    Check(post.itemId == "field_vest" && post.slot == "armour_chest", "the post proves another item");
                }
                r["post"] = J(postGo.transform.position);
                foreach (var p in RangeClearance(postGo.transform.position, c.order.testFireAt, c.order.testFireRadius, c.firingEye, c.plates)) problems.Add(p);
                if (health)
                {
                    if (!Physics.Linecast(c.firingEye, health.AimPoint, out var hit, NotPlayer, QueryTriggerInteraction.Ignore)) problems.Add("the post's backboard is not hit from the firing line");
                    else if (hit.collider.GetComponentInParent<Health>() != health) problems.Add("the post is hidden from the firing line by " + PathOf(hit.collider.transform));
                }
                var cam = postGo.transform.Find("cam_proof_post");
                Check(cam && cam.GetComponent<Camera>(), "no cam_proof_post");
                Check(c.landmarks.Find(PostLandmark), "no landmark " + PostLandmark);
                // the vest model is a static copy of the worn mesh; where its pivot puts it is only seen in a frame
                open.Add("the shown vest's height on the post (worn mesh pivot assumed at the feet) needs a look in a frame");
            }
            foreach (var p in PlatesSeen(c.firingEye, c.plates)) problems.Add("primer: " + p);

            r["problems"] = problems; r["open"] = open;
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(r, Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify problems: " + string.Join(" | ", problems.Take(14)));
            return "verify ok" + (open.Count > 0 ? "; OPEN: " + string.Join(" | ", open) : "");
        }

        // ------------------------------------------------------------------ rollback
        public static string Rollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var state = LoadState();
            var armoury = Find(scene, ArmouryRoot);
            bool ours = (armoury && (Benches.Any(b => armoury.Find(b.name)) || armoury.Find(CamRoot))) || scene.GetRootGameObjects().Any(g => g.name == PostRoot);
            if (!(state["before"] is JObject before))
            {
                if (ours) throw new Exception("refused: the bench is installed but state.json has no record; restore the scene backup");
                return "nothing to do: never installed";
            }
            var log = new List<string>();
            if (armoury)
            {
                var light = armoury.GetComponent<InteriorLighting>();
                foreach (var b in Benches)
                {
                    var t = armoury.Find(b.name); if (!t) continue;
                    if (light) { light.interiorRoots = light.interiorRoots.Where(x => x && x != t).ToArray(); Moved(light); }
                    UnityEngine.Object.DestroyImmediate(t.gameObject); log.Add(b.name);
                }
                var cams = armoury.Find(CamRoot); if (cams) { UnityEngine.Object.DestroyImmediate(cams.gameObject); log.Add(CamRoot); }
                var station = armoury.Find(StationName);
                if (station)
                {
                    var marker = station.GetComponent<CraftingStationMarker>(); var prompt = station.GetComponent<WorldInteractable>();
                    if (marker) { marker.enabled = (bool)before["markerEnabled"]; Moved(marker); }
                    if (prompt) { prompt.enabled = (bool)before["promptEnabled"]; Moved(prompt); }
                    station.gameObject.SetActive((bool)before["stationActive"]);
                    log.Add("station back to " + ((bool)before["stationActive"] ? "active" : "inert"));
                }
            }
            var torr = Find(scene, TorrPath); var agent = torr ? torr.GetComponent<NpcAgent>() : null;
            if (agent)
            {
                var was = (string)before["torrWorkbench"];
                agent.workbench = string.IsNullOrEmpty(was) ? null : Find(scene, was)?.GetComponent<CraftingStationMarker>();
                Moved(agent); log.Add("Torr's workbench " + (was ?? "none"));
            }
            var session = UnityEngine.Object.FindAnyObjectByType<GameSession>(FindObjectsInactive.Include);
            var orders = session ? session.GetComponent<FieldOrders>() : null;
            if (orders) { orders.guidanceTargets = orders.guidanceTargets.Where(t => t != null && t.key != GuidanceKey).ToArray(); Moved(orders); log.Add("guidance " + GuidanceKey); }
            var post = scene.GetRootGameObjects().FirstOrDefault(g => g.name == PostRoot);
            if (post) { UnityEngine.Object.DestroyImmediate(post); log.Add(PostRoot); }
            if (!(bool)before["landmark"])
            {
                var bridge = UnityEngine.Object.FindAnyObjectByType<AthenDebugBridge>(FindObjectsInactive.Include);
                var marks = bridge && bridge.landmarks ? bridge.landmarks : scene.GetRootGameObjects().FirstOrDefault(g => g.name == "Landmarks")?.transform;
                var lm = marks ? marks.Find(PostLandmark) : null;
                if (lm) { UnityEngine.Object.DestroyImmediate(lm.gameObject); EditorUtility.SetDirty(marks); log.Add("landmark " + PostLandmark); }
            }
            state["installed"] = false;
            SaveState(state);
            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new Exception("scene did not save");
            return "removed: " + string.Join(", ", log) + "; state.json kept";
        }

        /// -executeMethod AthenHill.Editor.ArmourBenchInstall20261123.RunBatch --steps install,verify | verify | rollback
        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "--steps");
            var steps = (at >= 0 && at + 1 < args.Length ? args[at + 1] : "verify").Split(',');
            try
            {
                foreach (var step in steps)
                {
                    string result = step switch
                    {
                        "install" => Install(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + step),
                    };
                    Debug.Log(Name + " " + step + ": " + result);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e)
            {
                Debug.Log(Name + " FAILED: " + e.Message);
                Debug.LogException(e);
                EditorApplication.Exit(1);
            }
        }
    }
}
