using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace AthenHill.Editor
{
    /// Opening-hour pacing (23 Nov 2026, plan docs/plans/opening-hour-pacing.md). Scene side of the pass; the data side is
    /// art/opening_pacing_20261123/apply_data.py.
    ///   residents  Nadje, Pell and Oren (the Ward residents' walker roots) get an NpcAgent with their new definitions, so the
    ///              side errands can be given and received in conversation; they are appended to GameSession.npcs. They do not
    ///              count for the city visit. The walker stands still while talking (AmbientWalker.HeldByConversation).
    ///   verify     the agents, definitions and npcs entries are there; every errand's giver and receiver is talkable.
    ///   rollback   removes the three agents and their npcs entries (definitions stay; they are data).
    ///   camp       the scavenger's camp (order_scavenger_camp): a searchable bedroll (SalvageHeapNode, loot_scavenger_camp),
    ///              street-dressing props, a map site (BermsCompassPoint), FieldOrders guidance key scavenger_camp and a review
    ///              camera cam_op_camp. The spot is chosen by a grid search (flat, empty, 70-170 m from the West Gate, 35 m+ from
    ///              every droid encounter). camp-rollback removes it.
    ///   fob        PackDrop on the GameSession object (ground prop: Field Supply's rucksack); fob-rollback removes it.
    /// Re-runnable. Re-run after WardResidentsInstall20261120 rebuilds the residents (it keeps components on the walker roots,
    /// so normally nothing is lost).
    /// -executeMethod AthenHill.Editor.OpeningPacingPass20261123.RunBatch -nographics --steps residents,verify
    public static class OpeningPacingPass20261123
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string OrdersPath = "Assets/AthenHill/Data/Crafting/WardFieldOrders.asset";
        static readonly (string root, string def)[] Residents =
        {
            ("npc_resident_nadje", "npc_nadje"), ("npc_resident_pell", "npc_pell"), ("npc_resident_oren", "npc_oren"),
        };
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string ArtDir => Path.Combine(Repo, "art/opening_pacing_20261123");

        static GameObject Root(string name) => EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == name);
        static Transform Resident(string key)
        {
            var top = Root("Ward residents");
            return top ? top.transform.Find(key) : null;
        }
        static GameSession Session() => UnityEngine.Object.FindObjectsByType<GameSession>(FindObjectsInactive.Include).FirstOrDefault();
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;

        static object Residents_()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var session = Session() ?? throw new Exception("no GameSession in the scene");
            var log = new List<string>();
            var npcs = (session.npcs ?? new NpcAgent[0]).Where(n => n).ToList();
            foreach (var (key, defId) in Residents)
            {
                var root = Resident(key) ?? throw new Exception("resident root not found: Ward residents/" + key + " (run WardResidentsInstall20261120 install)");
                var def = AssetDatabase.LoadAssetAtPath<NpcDefinition>("Assets/AthenHill/Data/" + defId + ".asset") ?? throw new Exception("missing definition " + defId + " (run apply_data.py)");
                var agent = root.GetComponent<NpcAgent>();
                if (!agent) { agent = root.gameObject.AddComponent<NpcAgent>(); log.Add("added NpcAgent on " + PathOf(root)); }
                agent.definition = def;
                agent.actor = root.GetComponentInChildren<ActorAnimation>(true);
                agent.countsForCityVisit = false;
                agent.faceSpeaker = true;
                if (!agent.actor) throw new Exception("no ActorAnimation under " + PathOf(root));
                EditorUtility.SetDirty(agent);
                if (!npcs.Contains(agent)) { npcs.Add(agent); log.Add("GameSession.npcs += " + defId); }
            }
            session.npcs = npcs.ToArray();
            EditorUtility.SetDirty(session);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return new { log, npcs = session.npcs.Length };
        }

        static object Verify()
        {
            EditorSceneManager.OpenScene(ScenePath);
            var problems = new List<string>();
            var session = Session();
            if (!session) problems.Add("no GameSession");
            var talkable = new HashSet<string>((session ? session.npcs : new NpcAgent[0]).Where(n => n && n.definition).Select(n => n.definition.id));
            foreach (var (key, defId) in Residents)
            {
                var root = Resident(key);
                var agent = root ? root.GetComponent<NpcAgent>() : null;
                if (!agent) { problems.Add(key + ": no NpcAgent"); continue; }
                if (!agent.definition || agent.definition.id != defId) problems.Add(key + ": definition is not " + defId);
                if (!agent.actor) problems.Add(key + ": no actor");
                if (!root.GetComponent<AmbientWalker>()) problems.Add(key + ": no AmbientWalker (the resident no longer walks?)");
                if (agent.countsForCityVisit) problems.Add(key + ": counts for the city visit");
            }
            var orders = AssetDatabase.LoadAssetAtPath<FieldOrderSet>(OrdersPath);
            if (!orders) problems.Add("missing " + OrdersPath);
            else
            {
                foreach (var e in orders.errands ?? new FieldOrder[0])
                {
                    if (!talkable.Contains(e.pickupFrom)) problems.Add(e.id + ": giver " + e.pickupFrom + " cannot be talked to");
                    if (!talkable.Contains(e.reportTo)) problems.Add(e.id + ": receiver " + e.reportTo + " cannot be talked to");
                }
                foreach (var o in orders.orders.Where(o => o.reportFirst || o.goal == FieldOrderGoal.Deliver))
                    if (!string.IsNullOrEmpty(o.reportTo) && !talkable.Contains(o.reportTo)) problems.Add(o.id + ": " + o.reportTo + " cannot be talked to");
            }
            // every dialogue condition in the definitions parses
            foreach (var guid in AssetDatabase.FindAssets("t:NpcDefinition", new[] { "Assets/AthenHill/Data" }))
            {
                var d = AssetDatabase.LoadAssetAtPath<NpcDefinition>(AssetDatabase.GUIDToAssetPath(guid));
                foreach (var e in d.entries ?? new DialogueEntry[0])
                {
                    foreach (var p in QuestConditions.Problems(e.requires)) problems.Add(d.id + " entry " + e.node + ": " + p);
                    if (d.nodes == null || !d.nodes.Any(n => n != null && n.id == e.node)) problems.Add(d.id + " entry names a missing node " + e.node);
                }
            }
            // the scavenger's camp (phase 3)
            var berms = Root("Outer Berms");
            var camp = berms ? berms.transform.Find(CampName) : null;
            if (!camp) problems.Add("no Outer Berms/" + CampName + " (run --steps camp)");
            else
            {
                var node = camp.GetComponentInChildren<SalvageNode>();
                if (!node || node.lootTableId != "loot_scavenger_camp" || !node.crafting) problems.Add("camp: the bedroll node is missing or unbound");
                if (!camp.GetComponent<BermsCompassPoint>()) problems.Add("camp: not a map site");
                var fo = UnityEngine.Object.FindObjectsByType<FieldOrders>(FindObjectsInactive.Include).FirstOrDefault();
                if (!fo || !fo.guidanceTargets.Any(t => t != null && t.key == CampKey && t.point == camp)) problems.Add("camp: no guidance target " + CampKey);
                var data = AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
                if (!data || !data.lootTables.Any(t => t.id == "loot_scavenger_camp")) problems.Add("no loot table loot_scavenger_camp");
            }
            if (orders && orders.orders.Any(o => o.guidance == CampKey) && !camp) problems.Add("an order guides to the camp but there is none");
            var primer = UnityEngine.Object.FindObjectsByType<BermsTutorial>(FindObjectsInactive.Include).FirstOrDefault();
            if (!primer || primer.lineComplete == null || !primer.lineComplete.Contains("scavenger's pistol") || !primer.lineComplete.Contains("waystation")) problems.Add("the primer's last line is not the broken-pistol line with the Berms directions (run --steps primer)");
            // the pack forward base (phase 4)
            var pd = session ? session.GetComponent<PackDrop>() : null;
            if (!pd || !pd.groundPrefab) problems.Add("no PackDrop with a ground prefab on the GameSession (run --steps fob)");
            var controls = AssetDatabase.LoadAssetAtPath<UnityEngine.InputSystem.InputActionAsset>("Assets/AthenHill/Data/Controls.inputactions");
            var packAction = controls ? controls.FindActionMap("Gameplay")?.FindAction("PackDrop") : null;
            if (packAction == null || !packAction.bindings.Any(b => b.path == "<Keyboard>/g")) problems.Add("no Gameplay/PackDrop action on G");
            var result = new { ok = problems.Count == 0, problems, talkable = talkable.OrderBy(x => x).ToArray() };
            if (problems.Count > 0) throw new Exception("OpeningPacingPass20261123 verify: " + string.Join(" | ", problems));
            return result;
        }

        static object Rollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var session = Session();
            var log = new List<string>();
            foreach (var (key, _) in Residents)
            {
                var root = Resident(key);
                var agent = root ? root.GetComponent<NpcAgent>() : null;
                if (!agent) continue;
                if (session) session.npcs = session.npcs.Where(n => n && n != agent).ToArray();
                UnityEngine.Object.DestroyImmediate(agent, true); log.Add("removed NpcAgent from " + key);
            }
            if (session) EditorUtility.SetDirty(session);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { log };
        }

        static void Report(string step, object body)
        {
            Directory.CreateDirectory(ArtDir);
            File.WriteAllText(Path.Combine(ArtDir, step + ".json"), JsonConvert.SerializeObject(new { step, utc = DateTime.UtcNow.ToString("u"), body }, Formatting.Indented));
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            var steps = (i >= 0 && i + 1 < args.Length ? args[i + 1] : "verify").Split(',');
            try
            {
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                foreach (var st in steps)
                {
                    object result = st switch
                    {
                        "residents" => Residents_(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ => Extra(st),
                    };
                    Report(st, result);
                    Debug.Log("OpeningPacingPass20261123 " + st + ": " + JsonConvert.SerializeObject(result));
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }

        /// Steps added by later parts of the pass (the scavenger's camp, the pack forward base).
        static object Extra(string step) => step switch
        {
            "camp" => Camp(),
            "camp-rollback" => CampRollback(),
            "fob" => Fob(),
            "primer" => Primer(),
            "fob-rollback" => FobRollback(),
            _ => throw new Exception("unknown step " + step),
        };

        // ------------------------------------------------------------------ the scavenger's camp (phase 3)
        const string CampName = "Scavenger's camp";
        const string CampKey = "scavenger_camp";
        static readonly Vector2 WestGate = new Vector2(-58, 1);
        /// Dressing around the searchable bedroll (local x, z, yaw); every piece is snapped to the ground.
        static readonly (string prefab, float x, float z, float yaw)[] CampKit =
        {
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_tarp_stack.prefab", 1.7f, .9f, 20),
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_sack_tied_a.prefab", -1.3f, .7f, 75),
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_sack_tied_b.prefab", -1.6f, -.3f, 140),
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_crate_wood.prefab", 1.1f, -1.3f, 35),
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_ammo_crate_a.prefab", 2.1f, -.6f, -15),
            ("Assets/AthenHill/Prefabs/StreetDressing/SD_pot_enamel.prefab", -.6f, -1.5f, 0),
        };
        const string NodePrefab = "Assets/AthenHill/Prefabs/OuterBerms/SalvageHeapNode.prefab";

        static GameObject OuterBerms() => Root("Outer Berms") ?? throw new Exception("no Outer Berms root");

        /// A flat, empty spot 70-170 m from the West Gate, west of the old Berms, at least 35 m from every droid
        /// encounter, site and salvage node. Deterministic (grid search, best score).
        static (Vector3 at, float score, string why) PickCampSpot(Transform ignore)
        {
            Physics.SyncTransforms();
            var encounters = UnityEngine.Object.FindObjectsByType<DroidEncounter>(FindObjectsInactive.Include).Select(e => e.transform.position).ToList();
            var sites = UnityEngine.Object.FindObjectsByType<BermsCompassPoint>(FindObjectsInactive.Include).Where(c => !ignore || !c.transform.IsChildOf(ignore)).Select(c => c.transform.position).ToList();
            var nodes = UnityEngine.Object.FindObjectsByType<SalvageNode>(FindObjectsInactive.Include).Where(n => !ignore || !n.transform.IsChildOf(ignore)).Select(n => n.transform.position).ToList();
            float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;
            (Vector3 at, float score, string why) best = (Vector3.zero, float.MinValue, "no candidate");
            var rejected = new Dictionary<string, int>();
            void No(string why) { rejected[why] = rejected.TryGetValue(why, out var n) ? n + 1 : 1; }
            for (float x = -240; x <= -100; x += 2.5f)
                for (float z = 5; z <= 100; z += 2.5f)   // north of the gate line: Ossa's (voiced) line says north-west along the trail
                {
                    float gate = new Vector2(x - WestGate.x, z - WestGate.y).magnitude;
                    if (gate < 70 || gate > 170) continue;
                    if (!Physics.Raycast(new Vector3(x, 200, z), Vector3.down, out var hit, 400, ~0, QueryTriggerInteraction.Ignore)) { No("no ground"); continue; }
                    if (hit.normal.y < Mathf.Cos(12 * Mathf.Deg2Rad)) { No("slope"); continue; }
                    var p = hit.point;
                    // the four corners of the camp must be on the same ground, within 0.4 m of the centre's height
                    bool even = true;
                    foreach (var c in new[] { new Vector3(2.5f, 0, 2), new Vector3(-2.5f, 0, 2), new Vector3(2.5f, 0, -2), new Vector3(-2.5f, 0, -2) })
                        if (!Physics.Raycast(p + c + Vector3.up * 50, Vector3.down, out var h2, 100, ~0, QueryTriggerInteraction.Ignore) || Mathf.Abs(h2.point.y - p.y) > .4f) { even = false; break; }
                    if (!even) { No("uneven"); continue; }
                    // nothing standing there (rocks, walls, props): a box from 0.45 m above the ground to head height
                    var overlap = Physics.OverlapBox(p + Vector3.up * 1.35f, new Vector3(3f, .9f, 3f), Quaternion.identity, ~0, QueryTriggerInteraction.Ignore).Where(cl => cl != hit.collider && (!ignore || !cl.transform.IsChildOf(ignore))).ToArray();
                    if (overlap.Length > 0) { No("blocked by " + overlap[0].name); continue; }
                    float enc = encounters.Count > 0 ? encounters.Min(e => Flat(e, p)) : 999;
                    float site = sites.Count > 0 ? sites.Min(e => Flat(e, p)) : 999;
                    float node = nodes.Count > 0 ? nodes.Min(e => Flat(e, p)) : 999;
                    if (enc < 35) { No("encounter"); continue; }
                    if (site < 40) { No("site"); continue; }
                    if (node < 20) { No("salvage node"); continue; }
                    float score = -Mathf.Abs(gate - 105) * .6f + Mathf.Min(enc, 90) * .4f + Mathf.Min(site, 90) * .1f;
                    if (score > best.score) best = (p, score, $"gate {gate:0} m, nearest encounter {enc:0} m, site {site:0} m, node {node:0} m");
                }
            if (best.score == float.MinValue) throw new Exception("no clear, flat spot for the camp in the search area: " + string.Join(", ", rejected.OrderByDescending(r => r.Value).Take(12).Select(r => r.Key + " " + r.Value)));
            return best;
        }

        static object Camp()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var parent = OuterBerms().transform;
            var old = parent.Find(CampName);
            var log = new List<string>();
            var pick = PickCampSpot(old);
            if (!old) { old = new GameObject(CampName).transform; old.SetParent(parent, false); log.Add("created Outer Berms/" + CampName); }
            var root = old;
            for (int i = root.childCount - 1; i >= 0; i--) UnityEngine.Object.DestroyImmediate(root.GetChild(i).gameObject);
            root.position = pick.at;
            // face the camp towards the gate
            var toGate = new Vector3(WestGate.x - pick.at.x, 0, WestGate.y - pick.at.z);
            root.rotation = Quaternion.LookRotation(toGate.normalized, Vector3.up);
            Physics.SyncTransforms();
            Vector3 Ground(Vector3 world) => Physics.Raycast(world + Vector3.up * 50, Vector3.down, out var h, 100, ~0, QueryTriggerInteraction.Ignore) ? h.point : world;
            // the searchable bedroll
            var nodePrefab = AssetDatabase.LoadAssetAtPath<GameObject>(NodePrefab) ?? throw new Exception("missing " + NodePrefab);
            var nodeGo = (GameObject)PrefabUtility.InstantiatePrefab(nodePrefab, scene);
            nodeGo.name = "Scavenger's bedroll · Salvage node";
            nodeGo.transform.SetParent(root, false); nodeGo.transform.position = Ground(root.position); nodeGo.transform.localRotation = Quaternion.identity;
            var node = nodeGo.GetComponent<SalvageNode>() ?? throw new Exception("the heap node prefab has no SalvageNode");
            node.crafting = UnityEngine.Object.FindObjectsByType<CraftingSession>(FindObjectsInactive.Include).FirstOrDefault() ?? throw new Exception("no CraftingSession");
            node.displayName = "Scavenger's bedroll"; node.lootTableId = "loot_scavenger_camp";
            node.readyPrompt = "E · Search the scavenger's kit"; node.searchingPrompt = "Searching the kit… hold still";
            node.progressLabel = "Searching the scavenger's kit…"; node.depletedPrompt = "Nothing more here · check again in {0}";
            node.searchSeconds = 2.5f; node.respawnSeconds = 900;
            EditorUtility.SetDirty(node);
            foreach (var (path, x, z, yaw) in CampKit)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (!prefab) { log.Add("missing prop " + path); continue; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                go.transform.SetParent(root, false);
                go.transform.position = Ground(root.TransformPoint(new Vector3(x, 0, z)));
                go.transform.rotation = root.rotation * Quaternion.Euler(0, yaw, 0);
            }
            // the map site and compass point
            var point = root.GetComponent<BermsCompassPoint>() ?? root.gameObject.AddComponent<BermsCompassPoint>();
            point.displayName = CampName; point.kind = BermsCompassPoint.Kind.Site; EditorUtility.SetDirty(point);
            // the order's guidance target
            var orders = UnityEngine.Object.FindObjectsByType<FieldOrders>(FindObjectsInactive.Include).FirstOrDefault() ?? throw new Exception("no FieldOrders");
            var targets = orders.guidanceTargets.Where(t => t != null && t.key != CampKey).ToList();
            targets.Add(new FieldOrders.Target { key = CampKey, label = "SCAVENGER'S CAMP", point = root });
            orders.guidanceTargets = targets.ToArray(); EditorUtility.SetDirty(orders);
            // a review camera at player height, looking at the camp from the gate side
            var cam = new GameObject("cam_op_camp").AddComponent<Camera>();
            cam.enabled = false; cam.transform.SetParent(root, false);
            cam.transform.position = Ground(root.TransformPoint(new Vector3(0, 0, 7))) + Vector3.up * 1.65f;
            cam.transform.LookAt(root.position + Vector3.up * .5f); cam.fieldOfView = 55;
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            log.Add("camp at " + pick.at.ToString("F1") + " (" + pick.why + ")");
            return new { log, at = new[] { pick.at.x, pick.at.y, pick.at.z }, pick.why };
        }

        // ------------------------------------------------------------------ the primer's last line (phase 1)
        // Only the first sentences change: the rest of the line (the expanded Berms, the relay knoll, the waystation) is kept.
        const string PrimerOld = "Clean work. Bring that salvage back to me at the post and we'll see what it's good for.";
        const string PrimerNew = "Clean work. One of those droids was dragging a dead scavenger's pistol: frame's cracked, but Brann at Salvage can strip it for what's still good. Take it to him, on the north avenue inside the walls.";
        const string PrimerRest = " When you're ready for more: the Berms run five hundred metres west now that the old slide's cleared. Gunner droids hold the relay knoll and lancers roost out by the Tube pylon. There's a Warden waystation past the north wash; check in there and we'll drag you back to it, not the gate.";
        /// The first version of this step replaced the whole line; this is what it wrote (repaired below).
        const string PrimerFirstVersion = "Clean work. The depot always fills up again. One of those droids was dragging a dead scavenger's pistol: frame's cracked, but Brann at Salvage can strip it for what's still good. Take it to him, on the north avenue inside the walls.";
        static object Primer()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var tut = UnityEngine.Object.FindObjectsByType<BermsTutorial>(FindObjectsInactive.Include).FirstOrDefault() ?? throw new Exception("no BermsTutorial");
            var before = tut.lineComplete ?? "";
            string after;
            if (before == PrimerFirstVersion) after = PrimerNew + PrimerRest;
            else if (before.Contains("scavenger's pistol")) after = before;
            else if (before.StartsWith(PrimerOld)) after = PrimerNew + before.Substring(PrimerOld.Length);
            else throw new Exception("the primer's last line is not the one this step knows: " + before);
            tut.lineComplete = after; EditorUtility.SetDirty(tut);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { before, after };
        }

        // ------------------------------------------------------------------ the pack forward base (phase 4)
        const string PackPrefab = "Assets/AthenHill/Prefabs/FieldSupply/FS_pack_rucksack.prefab";
        static object Fob()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var session = Session() ?? throw new Exception("no GameSession");
            var drop = session.GetComponent<PackDrop>() ?? session.gameObject.AddComponent<PackDrop>();
            drop.groundPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PackPrefab) ?? throw new Exception("missing " + PackPrefab);
            EditorUtility.SetDirty(drop);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { on = PathOf(session.transform), prefab = PackPrefab, drop.reach, drop.speedBonus, drop.steadyScale };
        }
        static object FobRollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var session = Session();
            var drop = session ? session.GetComponent<PackDrop>() : null;
            if (drop) UnityEngine.Object.DestroyImmediate(drop, true);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { removed = (bool)drop };
        }

        static object CampRollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath);
            var root = OuterBerms().transform.Find(CampName);
            var orders = UnityEngine.Object.FindObjectsByType<FieldOrders>(FindObjectsInactive.Include).FirstOrDefault();
            if (orders) { orders.guidanceTargets = orders.guidanceTargets.Where(t => t != null && t.key != CampKey).ToArray(); EditorUtility.SetDirty(orders); }
            if (root) UnityEngine.Object.DestroyImmediate(root.gameObject);
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { removed = (bool)root };
        }
    }
}
