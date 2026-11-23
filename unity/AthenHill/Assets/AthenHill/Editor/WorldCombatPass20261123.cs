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
    /// <summary>
    /// 23 November 2026 playtest fixes, world/combat notes 4 and 9 (plan docs/plans/playtest-fixes-20261123-plan.md; record
    /// art/playtest_fixes_20261123/world_combat/). Note 2 (the bed mark on the map) is code only (WorldMap.HomeAnchor,
    /// WorldMapPanel.Bed); verify reports where the scene's bunk is.
    ///
    /// install : Scrap Reaper prefab (Prefabs/OuterBerms/FeralScrapReaper.prefab): the opt-in lunge on (70 damage, 0.5 s tell,
    ///           4-7 m, dash up to 8 m at 18 m/s, 4 s cooldown, packs take turns 1.5 s apart), chase 4.6 -> 5.6 m/s (the
    ///           player runs at 6), strike 18 -> 30. No other droid changes. Scene: the Warden primer's after-primer rule
    ///           (BermsTutorial: depot nest every 120 s, the first-contact pair every 120 s, once the player has been 35 m
    ///           away for 20 s). Originals recorded once in record.json. Idempotent.
    /// verify  : reads the saved prefab and scene back; checks the other droid prefabs have no lunge; reports the home's
    ///           bunk, locker and wake point. Writes verify.json.
    /// rollback: puts the recorded originals back (lunge off).
    /// Do not re-run NextLevelEnemiesInstall's droids step after this (it rebuilds the Reaper prefab from its own table).
    /// -executeMethod AthenHill.Editor.WorldCombatPass20261123.RunBatch --steps install,verify | verify | rollback
    /// </summary>
    public static class WorldCombatPass20261123
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string ReaperPath = "Assets/AthenHill/Prefabs/OuterBerms/FeralScrapReaper.prefab";
        const string DroidDir = "Assets/AthenHill/Prefabs/OuterBerms";
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string ArtDir => Path.Combine(Repo, "art/playtest_fixes_20261123/world_combat");
        static string RecordPath => Path.Combine(ArtDir, "record.json");

        // Reaper tuning (Carl's approved defaults, 23 Nov 2026: lunge about 70).
        static readonly Dictionary<string, object> Reaper = new Dictionary<string, object>
        {
            ["lunge"] = true, ["lungeMinRange"] = 4f, ["lungeMaxRange"] = 7f, ["lungeTellSeconds"] = .5f, ["lungeCommitFraction"] = .6f, ["lungeLead"] = .8f,
            ["lungeDashSpeed"] = 18f, ["lungeDashMax"] = 8f, ["lungeOvershoot"] = 1.2f, ["lungeDamage"] = 70f, ["lungeHitRadius"] = 1.5f, ["lungeHitAngle"] = 70f,
            ["lungeRecoverSeconds"] = .45f, ["lungeCooldown"] = 4f, ["lungePackSpacing"] = 1.5f, ["lungeCrouch"] = .16f, ["lungeLean"] = 12f,
            ["chaseSpeed"] = 5.6f, ["strikeDamage"] = 30f,
        };
        static readonly Dictionary<string, object> Primer = new Dictionary<string, object>
        {
            ["depotRespawnSeconds"] = 120f, ["repeatAfterPrimer"] = true, ["firstContactRespawnSeconds"] = 120f, ["afterPrimerClearance"] = 35f, ["afterPrimerAwaySeconds"] = 20f,
        };

        class Record { public Dictionary<string, object> reaper, primer; public string utc; }

        static object Get(object o, string f) => o.GetType().GetField(f).GetValue(o);
        static void Set(object o, string f, object v) { var fi = o.GetType().GetField(f); fi.SetValue(o, Convert.ChangeType(v, fi.FieldType)); }
        static Dictionary<string, object> Read(object o, IEnumerable<string> fields) => fields.ToDictionary(f => f, f => Get(o, f));

        static BermsTutorial Tutorial() => UnityEngine.Object.FindObjectsByType<BermsTutorial>(FindObjectsInactive.Include, FindObjectsSortMode.None).Single();

        static object Install()
        {
            Directory.CreateDirectory(ArtDir);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var tutorial = Tutorial();
            var root = PrefabUtility.LoadPrefabContents(ReaperPath);
            try
            {
                var droid = root.GetComponent<FeralDroid>();
                if (!File.Exists(RecordPath))
                {
                    // the original values of the fields this pass sets (lunge fields are new: their originals are the code defaults with lunge off)
                    var rec = new Record { reaper = Read(droid, Reaper.Keys), primer = Read(tutorial, Primer.Keys), utc = DateTime.UtcNow.ToString("O") };
                    rec.reaper["lunge"] = false;
                    rec.primer["depotRespawnSeconds"] = 240f; rec.primer["repeatAfterPrimer"] = false;
                    File.WriteAllText(RecordPath, JsonConvert.SerializeObject(rec, Formatting.Indented));
                }
                foreach (var kv in Reaper) Set(droid, kv.Key, kv.Value);
                PrefabUtility.SaveAsPrefabAsset(root, ReaperPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            Undo.RecordObject(tutorial, "after-primer rule");
            foreach (var kv in Primer) Set(tutorial, kv.Key, kv.Value);
            EditorUtility.SetDirty(tutorial);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            return new { reaper = Reaper, primer = Primer, record = RecordPath };
        }

        static object Verify()
        {
            var problems = new List<string>();
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var reaper = AssetDatabase.LoadAssetAtPath<GameObject>(ReaperPath).GetComponent<FeralDroid>();
            foreach (var kv in Reaper)
            {
                var v = Get(reaper, kv.Key);
                if (!Equals(Convert.ChangeType(kv.Value, v.GetType()), v)) problems.Add($"Reaper {kv.Key} = {v}, want {kv.Value}");
            }
            if (!reaper.animationSource || reaper.animationSource.transform == reaper.transform) problems.Add("Reaper animation source is not a child visual (the lunge pose would move the droid)");
            if (!reaper.attack) problems.Add("Reaper has no attack clip (the dash plays it)");
            var others = new List<string>();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { DroidDir }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (path == ReaperPath || path.Contains("/Retired/")) continue;
                var d = AssetDatabase.LoadAssetAtPath<GameObject>(path)?.GetComponent<FeralDroid>();
                if (!d) continue;
                others.Add(Path.GetFileNameWithoutExtension(path));
                if (d.lunge) problems.Add(path + " has the lunge on (only the Reaper should)");
            }
            var tutorial = Tutorial();
            foreach (var kv in Primer)
            {
                var v = Get(tutorial, kv.Key);
                if (!Equals(Convert.ChangeType(kv.Value, v.GetType()), v)) problems.Add($"BermsTutorial {kv.Key} = {v}, want {kv.Value}");
            }
            if (!tutorial.depot) problems.Add("primer has no depot nest");
            if (!tutorial.firstContact) problems.Add("primer has no first-contact encounter");
            object Enc(DroidEncounter e) => e ? new { name = e.gameObject.name, at = V(e.transform.position), spawns = e.Total, e.respawnSeconds, e.respawnClearance, e.awaySeconds, prefabs = e.spawns.Select(s => s.prefab ? s.prefab.name : null).ToArray() } : null;
            var homes = UnityEngine.Object.FindObjectsByType<WardHome>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            if (homes.Length != 1) problems.Add($"{homes.Length} WardHome components in the scene");
            var home = homes.FirstOrDefault();
            if (home && !home.bunk) problems.Add("the home has no bunk: the map mark falls back to the wake point");
            var anchor = WorldMap.HomeAnchor(home);
            var result = new
            {
                ok = problems.Count == 0, problems,
                reaper = Reaper.Keys.ToDictionary(k => k, k => Get(reaper, k)), otherDroids = others,
                primer = Primer.Keys.ToDictionary(k => k, k => Get(tutorial, k)), depot = Enc(tutorial.depot), firstContact = Enc(tutorial.firstContact),
                home = home ? new { anchor = anchor ? anchor.name : null, anchorAt = anchor ? V(anchor.position) : null, bunk = home.bunk ? V(home.bunk.transform.position) : null,
                    locker = home.lockerPoint ? V(home.lockerPoint.position) : null, wake = home.wakePoint ? V(home.wakePoint.position) : null } : null,
            };
            Directory.CreateDirectory(ArtDir);
            File.WriteAllText(Path.Combine(ArtDir, "verify.json"), JsonConvert.SerializeObject(result, Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify failed: " + string.Join("; ", problems));
            return result;
        }
        static float[] V(Vector3 v) => new[] { (float)Math.Round(v.x, 2), (float)Math.Round(v.y, 2), (float)Math.Round(v.z, 2) };

        static object Rollback()
        {
            if (!File.Exists(RecordPath)) return new { rolledBack = false, reason = "no record" };
            var rec = JsonConvert.DeserializeObject<Record>(File.ReadAllText(RecordPath));
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var root = PrefabUtility.LoadPrefabContents(ReaperPath);
            try
            {
                var droid = root.GetComponent<FeralDroid>();
                foreach (var kv in rec.reaper) Set(droid, kv.Key, kv.Value);
                PrefabUtility.SaveAsPrefabAsset(root, ReaperPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            var tutorial = Tutorial();
            foreach (var kv in rec.primer) Set(tutorial, kv.Key, kv.Value);
            EditorUtility.SetDirty(tutorial);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            return new { rolledBack = true, rec.reaper, rec.primer };
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            string steps = i >= 0 && i + 1 < args.Length ? args[i + 1] : "verify";
            try
            {
                foreach (var st in steps.Split(','))
                {
                    object result = st switch
                    {
                        "install" => Install(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + st),
                    };
                    Debug.Log("[WorldCombatPass20261123] " + st + ": " + JsonConvert.SerializeObject(result));
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }

        [MenuItem("Athen Hill/Playtest fixes (23 Nov 2026)/World and combat: install")] public static void MenuInstall() => Debug.Log(JsonConvert.SerializeObject(Install()));
        [MenuItem("Athen Hill/Playtest fixes (23 Nov 2026)/World and combat: verify")] public static void MenuVerify() => Debug.Log(JsonConvert.SerializeObject(Verify()));
        [MenuItem("Athen Hill/Playtest fixes (23 Nov 2026)/World and combat: rollback")] public static void MenuRollback() => Debug.Log(JsonConvert.SerializeObject(Rollback()));
    }
}
