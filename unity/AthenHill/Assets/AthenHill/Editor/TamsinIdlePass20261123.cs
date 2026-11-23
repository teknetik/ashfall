using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// <summary>
    /// Playtest fixes, 23 Nov 2026 (Carl: "Tamsin her relaxed animation is not relaxed"). Tamsin stood on Meshy Idle 8 (248),
    /// a knee-bent, arms-out ready stance, with the default "meshy" arm corrector. Four calm idles were fetched on her 22 Nov rig
    /// (244, 252, 249, 247; 12 Meshy credits, art/npc_rebuild_20261122/rig/tamsin/v1/record.json) and rendered side by side with
    /// 248 (art/playtest_fixes_20261123/tamsin_idle/tamsin_idles_sheet.jpg); Idle 4 (244), upright with a slow weight shift and the
    /// arms hanging, is installed (the clip Torr got in TorrIdlePass20261123). Talk 309 is kept. Cloned from TorrIdlePass20261123.
    ///
    /// Steps (RunBatch --steps a,b,c):
    ///   install   clip: anim_only/idle_244.glb -> Tamsin/Source, legacy import, derived into Tamsin/Clips/tamsin_idle_244.anim (in
    ///             place, feet on the ground, as WardNpcInstall); prefab: WardNpc_Tamsin idle/walk/run and Animation clips, pose
    ///             bounds, uniform scale refitted to 1.76 m; arms: the npc_tamsin ArmPoseCorrector re-filled from
    ///             art/character_arms_20261120/characters.json (only hers); saves the scene. tamsin_idle_248.anim is left in place.
    ///   verify    -nographics: prefab and scene instance on the new idle, paths resolve, feet on the ground, height, corrector
    ///             profile equals the json; throws on a problem.
    ///   rollback  idle 248 back on the prefab, bounds, scale and the corrector profiles from record.json; saves the scene.
    /// </summary>
    public static class TamsinIdlePass20261123
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Folder = "Assets/AthenHill/Art/Imported/Meshy/WardNpcs/Tamsin";
        const string PrefabPath = "Assets/AthenHill/Prefabs/WardNpcs/WardNpc_Tamsin.prefab";
        public const string NewIdle = "idle_244", OldIdle = "idle_248";
        const float Height = 1.76f;
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string ArtDir => Path.Combine(Repo, "art/playtest_fixes_20261123/tamsin_idle");
        static string RecordPath => Path.Combine(ArtDir, "record.json");
        static string Evidence => Path.Combine(Repo, "unity/evidence/playtest_fixes/20261123/tamsin_idle");
        static string SourceGlb => Path.Combine(Repo, "art/npc_rebuild_20261122/build/out/tamsin/anim_only/" + NewIdle + ".glb");
        static string ClipPath(string idle) => Folder + "/Clips/tamsin_" + idle + ".anim";
        static string SourcePath => Folder + "/Source/" + NewIdle + ".glb";

        class Record { public string idleBefore; public float[][] boundsBefore; public float[] visualScaleBefore; public JObject correctorBefore; public List<string> log = new List<string>(); }
        static Record Load() => File.Exists(RecordPath) ? JsonConvert.DeserializeObject<Record>(File.ReadAllText(RecordPath)) : new Record();
        static void Save(Record r) { Directory.CreateDirectory(ArtDir); File.WriteAllText(RecordPath, JsonConvert.SerializeObject(r, Formatting.Indented)); }
        static object Npc(string name, params object[] args) => (typeof(WardNpcInstall).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static) ?? throw new Exception("WardNpcInstall." + name + " not found")).Invoke(null, args);
        static Transform Bone(Transform root, string name) => root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name) ?? throw new Exception("No bone " + name);
        static float[] B(Bounds b) => new[] { b.center.x, b.center.y, b.center.z, b.size.x, b.size.y, b.size.z };
        static Bounds B(float[] a) => new Bounds(new Vector3(a[0], a[1], a[2]), new Vector3(a[3], a[4], a[5]));

        // ------------------------------------------------------------------ install
        static object Install()
        {
            var rec = Load(); var log = new List<string>();
            if (!File.Exists(SourceGlb)) throw new FileNotFoundException("Run art/npc_rebuild_20261122/build/clips.py for idle_244 first: " + SourceGlb);
            if (!File.Exists(SourcePath) || !File.ReadAllBytes(SourcePath).SequenceEqual(File.ReadAllBytes(SourceGlb))) { File.Copy(SourceGlb, SourcePath, true); log.Add("copied " + SourcePath); }
            AssetDatabase.Refresh();
            AssetDatabase.ImportAsset(SourcePath, ImportAssetOptions.ForceSynchronousImport);
            var importer = AssetImporter.GetAtPath(SourcePath) ?? throw new Exception("No importer for " + SourcePath);
            var so = new SerializedObject(importer);
            var method = so.FindProperty("importSettings.animationMethod") ?? throw new Exception("Expected glTFast import settings on " + SourcePath);
            int legacy = Array.IndexOf(method.enumNames, "Legacy");
            if (method.enumValueIndex != legacy) { method.enumValueIndex = legacy; so.ApplyModifiedPropertiesWithoutUndo(); importer.SaveAndReimport(); }
            var source = AssetDatabase.LoadAllAssetsAtPath(SourcePath).OfType<AnimationClip>().FirstOrDefault(c => c && c.legacy) ?? throw new Exception("No legacy clip in " + SourcePath);

            object derived; float lift;
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                var actor = root.GetComponent<ActorAnimation>() ?? throw new Exception("No ActorAnimation on " + PrefabPath);
                var anim = actor.animationSource; var host = anim.gameObject;
                var smrs = root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                var smr = smrs.First(r => r.name == "char1");
                if (rec.idleBefore == null) { rec.idleBefore = actor.idle.name; rec.boundsBefore = smrs.Select(r => B(r.localBounds)).ToArray(); }
                if (AnimationUtility.GetCurveBindings(source).Any(b => b.path.Length > 0 && !host.transform.Find(b.path))) throw new Exception("idle_244 paths do not resolve on Tamsin's rig");
                // feet on the ground, as WardNpcInstall.BuildPrefabs: lowest skinned point over the clip lifted to y = 0
                float low = (float)Npc("LowestSole", source, host, smr, root.transform, 24);
                var hipsT = Bone(host.transform, "Hips");
                var offset = hipsT.parent.InverseTransformVector(new Vector3(0, -low, 0)); lift = -low;
                derived = Npc("DeriveClip", source, ClipPath(NewIdle), offset);
                AssetDatabase.SaveAssets();
                var idle = AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(NewIdle));
                // Tamsin's scale was fitted to the knee-bent Idle 8 (1.76 m at its first frame); upright on Idle 4 she stands taller.
                // Refit the uniform scale to the new idle's first frame, as WardNpcInstall.BuildPrefabs does.
                var visual = root.transform.Find("Visual") ?? throw new Exception("No Visual under " + PrefabPath);
                if (rec.visualScaleBefore == null) rec.visualScaleBefore = new[] { visual.localScale.x, visual.localScale.y, visual.localScale.z };
                idle.SampleAnimation(host, 0);
                var pts = WardNpcInstall.Skin(smr, root.transform); float standing = pts.Max(p => p.y) - pts.Min(p => p.y);
                visual.localScale *= Height / standing;
                log.Add($"first-frame height {standing:F3} m -> uniform scale x{Height / standing:F4} ({visual.localScale.x:F4})");
                actor.idle = actor.walk = actor.run = idle;   // talking NPCs stand
                anim.clip = idle; AnimationUtility.SetAnimationClips(anim, new[] { idle, actor.talk });
                foreach (var r in smrs) r.localBounds = (Bounds)Npc("PoseBounds", r, host, new[] { idle, actor.talk });
                idle.SampleAnimation(host, 0);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath, out bool ok);
                if (!ok) throw new Exception("Prefab save failed");
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }

            // arms: Tamsin's corrector from characters.json (CharacterArmsPass20261120's own merge), nobody else's
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Corrector();
            if (rec.correctorBefore == null) rec.correctorBefore = Profiles(c);
            Apply(c);
            var scene = EditorSceneManager.GetActiveScene(); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            rec.log.Add(DateTime.UtcNow.ToString("u") + " install"); Save(rec);
            return new { log, derived, liftMetres = Math.Round(lift, 4), corrector = Profiles(c) };
        }

        static ArmPoseCorrector Corrector()
        {
            var npc = Object.FindObjectsByType<NpcAgent>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).FirstOrDefault(n => n.definition && n.definition.id == "npc_tamsin") ?? throw new Exception("No active npc_tamsin");
            var c = npc.actor ? npc.actor.GetComponent<ArmPoseCorrector>() : null;
            return c ?? throw new Exception("npc_tamsin has no ArmPoseCorrector (CharacterArmsPass20261120 install)");
        }
        static JObject Profiles(ArmPoseCorrector c) => new JObject { ["idle"] = JObject.FromObject(c.idle), ["walk"] = JObject.FromObject(c.walk), ["run"] = JObject.FromObject(c.run), ["talk"] = JObject.FromObject(c.talk), ["air"] = JObject.FromObject(c.air), ["weight"] = c.weight };
        static void Apply(ArmPoseCorrector c)
        {
            var arms = typeof(CharacterArmsPass20261120);
            var cfg = JObject.Parse(File.ReadAllText(Path.Combine(Repo, "art/character_arms_20261120/characters.json")));
            var npc = c.GetComponentInParent<NpcAgent>();
            var actor = new CharacterArmsPass20261120.Actor { key = npc ? npc.name : "npc_tamsin", label = "tamsin", profile = "meshy", anim = c.actor, go = c.gameObject };
            var entry = (cfg["characters"] as JArray)?.FirstOrDefault(x => System.Text.RegularExpressions.Regex.IsMatch(actor.key, (string)x["match"]));
            if (entry == null) throw new Exception("characters.json has no entry matching " + actor.key);
            actor.profile = (string)entry["profile"] ?? (string)cfg["defaultProfile"];
            (arms.GetMethod("ApplyConfig", BindingFlags.NonPublic | BindingFlags.Static) ?? throw new Exception("CharacterArmsPass20261120.ApplyConfig not found")).Invoke(null, new object[] { c, actor, cfg });
            EditorUtility.SetDirty(c);
            if (PrefabUtility.IsPartOfPrefabInstance(c)) PrefabUtility.RecordPrefabInstancePropertyModifications(c);
        }

        // ------------------------------------------------------------------ verify
        static object Verify()
        {
            var problems = new List<string>();
            var idle = AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(NewIdle));
            if (!idle) problems.Add("no " + ClipPath(NewIdle));
            if (!AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(OldIdle))) problems.Add("previous idle asset missing (rollback needs it): " + ClipPath(OldIdle));
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); var pa = prefab.GetComponent<ActorAnimation>();
            if (pa.idle != idle || pa.walk != idle || pa.run != idle) problems.Add("prefab idle/walk/run not " + NewIdle);
            if (pa.animationSource.clip != idle || AnimationUtility.GetAnimationClips(pa.animationSource.gameObject).Length != 2) problems.Add("Animation component clips");
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Corrector(); var actor = c.actor; float height = 0, sole = 0;
            if (actor.idle != idle) problems.Add("scene Tamsin plays " + (actor.idle ? actor.idle.name : "nothing"));
            var anim = actor.animationSource;
            if (AnimationUtility.GetCurveBindings(idle).Any(b => b.path.Length > 0 && !anim.transform.Find(b.path))) problems.Add("unresolved paths in " + idle.name);
            var smr = actor.GetComponentsInChildren<SkinnedMeshRenderer>(false).OrderByDescending(r => r.sharedMesh.triangles.Length).First();
            float lo = float.MaxValue, hi = float.MinValue;
            for (int k = 0; k < 12; k++)
            {
                idle.SampleAnimation(anim.gameObject, idle.length * k / 12f);
                var p = WardNpcInstall.Skin(smr, actor.transform); float l = p.Min(v => v.y); lo = Mathf.Min(lo, l); hi = Mathf.Max(hi, l);
                if (k == 0) height = (p.Max(v => v.y) - l) * actor.transform.lossyScale.y;   // as NpcRebuildPass20261122 verify
            }
            sole = lo;
            if (Mathf.Abs(lo) > .04f) problems.Add($"idle lowest point {lo:F3}");
            if (Mathf.Abs(height - Height) > .05f) problems.Add($"idle first-frame height {height:F3}");
            idle.SampleAnimation(anim.gameObject, 0);
            var before = Profiles(c); Apply(c); var want = Profiles(c);
            if (!JToken.DeepEquals(before, want)) problems.Add("Tamsin's corrector differs from characters.json (run install)");
            if (!c.Bind()) problems.Add("corrector does not bind");
            var res = new { pass = problems.Count == 0, problems, idle = idle ? idle.name : null, talk = actor.talk ? actor.talk.name : null, soleRange = new[] { Math.Round(lo, 3), Math.Round(hi, 3) }, height = Math.Round(height, 3), corrector = before };
            Directory.CreateDirectory(Evidence); File.WriteAllText(Path.Combine(Evidence, "verify.json"), JsonConvert.SerializeObject(res, Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify FAILED: " + string.Join("; ", problems));
            return res;
        }

        // ------------------------------------------------------------------ rollback
        static object Rollback()
        {
            var rec = Load(); if (rec.idleBefore == null) return "nothing recorded";
            var old = AssetDatabase.LoadAssetAtPath<AnimationClip>(ClipPath(OldIdle)) ?? throw new Exception("Missing " + ClipPath(OldIdle));
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                var actor = root.GetComponent<ActorAnimation>(); var anim = actor.animationSource;
                actor.idle = actor.walk = actor.run = old; anim.clip = old; AnimationUtility.SetAnimationClips(anim, new[] { old, actor.talk });
                var smrs = root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                for (int i = 0; i < smrs.Length && i < rec.boundsBefore.Length; i++) smrs[i].localBounds = B(rec.boundsBefore[i]);
                if (rec.visualScaleBefore != null) root.transform.Find("Visual").localScale = new Vector3(rec.visualScaleBefore[0], rec.visualScaleBefore[1], rec.visualScaleBefore[2]);
                old.SampleAnimation(anim.gameObject, 0);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Corrector(); var p = rec.correctorBefore;
            JsonConvert.PopulateObject(p["idle"].ToString(), c.idle); JsonConvert.PopulateObject(p["walk"].ToString(), c.walk); JsonConvert.PopulateObject(p["run"].ToString(), c.run);
            JsonConvert.PopulateObject(p["talk"].ToString(), c.talk); JsonConvert.PopulateObject(p["air"].ToString(), c.air); c.weight = (float)p["weight"];
            EditorUtility.SetDirty(c); if (PrefabUtility.IsPartOfPrefabInstance(c)) PrefabUtility.RecordPrefabInstancePropertyModifications(c);
            var scene = EditorSceneManager.GetActiveScene(); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            rec.log.Add(DateTime.UtcNow.ToString("u") + " rollback"); var was = rec.idleBefore; rec.idleBefore = null; rec.correctorBefore = null; rec.visualScaleBefore = null; Save(rec);
            return "idle " + was + " and the corrector restored; put Tamsin's entry in art/character_arms_20261120/characters.json back by hand (git)";
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs(); int i = Array.IndexOf(args, "--steps");
            var steps = i >= 0 ? args[i + 1].Split(',') : new[] { "verify" };
            try
            {
                var results = new Dictionary<string, object>();
                foreach (var st in steps)
                {
                    object result = st switch { "install" => Install(), "verify" => Verify(), "rollback" => Rollback(), _ => throw new Exception("unknown step " + st) };
                    results[st] = result;
                    Debug.Log("[TamsinIdlePass20261123] " + st + ": " + JsonConvert.SerializeObject(result));
                }
                Directory.CreateDirectory(Evidence);
                File.WriteAllText(Path.Combine(Evidence, string.Join("_", steps) + "-result.json"), JsonConvert.SerializeObject(results, Formatting.Indented));
                Debug.Log("[TamsinIdlePass20261123] OK");
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); Debug.Log("[TamsinIdlePass20261123] FAILED " + (e.InnerException ?? e).Message); EditorApplication.Exit(1); }
        }
    }
}
