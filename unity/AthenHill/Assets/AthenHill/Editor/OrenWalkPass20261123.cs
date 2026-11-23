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
    /// Playtest fixes, 23 Nov 2026 (docs/plans/playtest-fixes-20261123-plan.md note 5; Carl: Oren "walks really weirdly").
    /// Causes found: (1) Oren's walk (Pell's Walking 2) and his home-door idle (Nadje's Inspect) came from other Meshy rigs and
    /// Unity's legacy clips set local rotations outright, so the other rigs' rest rotations (up to 75 degrees apart per spine,
    /// neck and collar bone) bent his body; (2) he slowed to 0.45x over 0.9 m into every stop, playing the walk in slow motion;
    /// (3) corners turned late and sharp (0.14 m look-ahead, sharpness 12); (4) a zero-length segment at the ration tap.
    /// Fix: both clips retargeted onto his rig by world-space rest delta (art/playtest_fixes_20261123/oren_walk/retarget.py,
    /// outputs in meshy/ward-residents-20261120/carrier/anim_only/*rt.glb; WardResidentsInstall20261120.Specs now names them),
    /// re-derived in place into the same .anim assets (GUIDs kept, previous clips copied to Clips/Previous), stride re-measured;
    /// this walker alone gets a shorter, gentler ease (0.5 m, 0.75x) and an earlier, softer turn (0.9 s look-ahead, sharpness 5);
    /// waypoint 6 removed and its 10 s idle folded into the tap stop (20 s, drink). Other walkers are not touched.
    ///
    /// Steps (RunBatch --steps a,b,c): install (= clips,route), clips (assets + prefab, scene not saved), route (scene: waypoints, stops, pacing,
    /// the orphaned stop camera; saves), verify (-nographics, throws on a problem), rollback (previous clips, stride, route,
    /// pacing and camera from art/playtest_fixes_20261123/oren_walk/record.json; saves). Run through the playtest pass.sh only.
    /// </summary>
    public static class OrenWalkPass20261123
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Folder = "Assets/AthenHill/Art/Imported/Meshy/WardResidents/Oren";
        const string PrefabPath = "Assets/AthenHill/Prefabs/WardResidents/WardResident_Oren.prefab";
        const string WalkerPath = "Ward residents/npc_resident_oren";
        const string OrphanCamera = "cam_res_oren_ration_tap_waiting";
        public const string CamRoot = "Oren walk review cameras", SideCamera = "cam_oren_side";
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string ArtDir => Path.Combine(Repo, "art/playtest_fixes_20261123/oren_walk");
        static string RecordPath => Path.Combine(ArtDir, "record.json");
        static string Evidence => Path.Combine(Repo, "unity/evidence/playtest_fixes/20261123/oren_walk");
        static readonly string[] Roles = { "walk", "idle" };

        // the per-walker pacing this pass sets (AmbientWalker fields; defaults .9 / .45 / .18 / 12)
        public const float EaseDistance = .5f, SlowFactor = .75f, TurnLookAhead = .9f, TurnSharpness = 5f;
        public const float TapSeconds = 20f;

        static WardResidentsInstall20261120.Spec Oren => WardResidentsInstall20261120.Specs.First(s => s.key == "carrier");
        static string Clip(string role) => Oren.ClipPath(role);
        static string Previous(string role) => Folder + "/Clips/Previous/" + Path.GetFileNameWithoutExtension(Clip(role)) + "_20261120.anim";

        class Record
        {
            public float strideBefore; public Dictionary<string, float[]> boundsBefore = new Dictionary<string, float[]>();
            public List<float[]> waypointsBefore; public List<JObject> stopsBefore;
            public float easeBefore, slowBefore, lookBefore, sharpBefore;
            public float[] orphanCamPos, orphanCamRot; public float orphanCamFov; public bool clipsDone, routeDone;
            public List<string> log = new List<string>();
        }
        static Record Load() => File.Exists(RecordPath) ? JsonConvert.DeserializeObject<Record>(File.ReadAllText(RecordPath)) : new Record();
        static void Save(Record r) { Directory.CreateDirectory(ArtDir); File.WriteAllText(RecordPath, JsonConvert.SerializeObject(r, Formatting.Indented)); }
        static float[] V(Vector3 v) => new[] { v.x, v.y, v.z };
        static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);
        static object Call(string name, params object[] args)
        {
            var m = typeof(WardResidentsInstall20261120).GetMethod(name, BindingFlags.NonPublic | BindingFlags.Static) ?? throw new Exception("WardResidentsInstall20261120." + name + " not found");
            return m.Invoke(null, args);
        }
        static Transform Bone(Transform root, string name) => root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name) ?? throw new Exception("No bone " + name);

        // ------------------------------------------------------------------ clips
        static object Clips()
        {
            var rec = Load(); var log = new List<string>();
            Directory.CreateDirectory(Folder + "/Clips/Previous");
            foreach (var role in Roles)
                if (!File.Exists(Previous(role)))
                {
                    if (!AssetDatabase.CopyAsset(Clip(role), Previous(role))) throw new Exception("Could not keep " + Clip(role));
                    log.Add("kept " + Clip(role) + " as " + Previous(role));
                }
            // source GLBs into the project, legacy animation import (as WardResidentsInstall import)
            foreach (var role in Roles)
            {
                string from = Path.Combine(Repo, "meshy", role == "walk" ? Oren.walk : Oren.idle), to = Oren.Source(role);
                if (!File.Exists(from)) throw new FileNotFoundException("Run retarget.py first: " + from);
                if (!File.Exists(to) || !File.ReadAllBytes(to).SequenceEqual(File.ReadAllBytes(from))) { File.Copy(from, to, true); log.Add("copied " + to); }
            }
            AssetDatabase.Refresh();
            foreach (var role in Roles)
            {
                string path = Oren.Source(role);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                var importer = AssetImporter.GetAtPath(path) ?? throw new Exception("No importer for " + path);
                var so = new SerializedObject(importer);
                var method = so.FindProperty("importSettings.animationMethod") ?? throw new Exception("Expected glTFast import settings on " + path);
                int legacy = Array.IndexOf(method.enumNames, "Legacy");
                if (method.enumValueIndex != legacy) { method.enumValueIndex = legacy; so.ApplyModifiedPropertiesWithoutUndo(); importer.SaveAndReimport(); }
            }
            AnimationClip Src(string role) => AssetDatabase.LoadAllAssetsAtPath(Oren.Source(role)).OfType<AnimationClip>().FirstOrDefault(c => c && c.legacy) ?? throw new Exception("No legacy clip in " + Oren.Source(role));

            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                var actor = root.GetComponent<ActorAnimation>() ?? throw new Exception("No ActorAnimation on " + PrefabPath);
                var host = actor.animationSource.gameObject;
                var smrs = root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                var smr = smrs.First(r => r.name != "char1_lod1"); var hips = Bone(host.transform, "Hips");
                if (!rec.clipsDone)
                {
                    rec.strideBefore = actor.walkStrideSpeed;
                    foreach (var r in smrs) rec.boundsBefore[r.name] = V(r.localBounds.center).Concat(V(r.localBounds.size)).ToArray();
                }
                // bind pose: the lower foot bone's height above the soles, measured on a fresh model instance at the prefab's scale
                var visual = root.transform.Find("Visual");
                float restFoot;
                {
                    var tmpRoot = new GameObject("oren_rest_probe"); var tmpVisual = new GameObject("Visual").transform; tmpVisual.SetParent(tmpRoot.transform, false);
                    if (visual) { tmpVisual.localScale = visual.localScale; tmpVisual.localRotation = visual.localRotation; }
                    try
                    {
                        var model = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Oren.Model)); model.transform.SetParent(tmpVisual, false);
                        var probe = model.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r => r.name != "char1_lod1");
                        var pts = WardNpcInstall.Skin(probe, tmpRoot.transform); float low = pts.Min(p => p.y);
                        restFoot = new[] { "LeftFoot", "RightFoot" }.Min(f => tmpRoot.transform.InverseTransformPoint(Bone(model.transform, f).position).y) - low;
                    }
                    finally { Object.DestroyImmediate(tmpRoot); }
                }
                log.Add($"rest foot above sole {restFoot:F4} m (20 Nov prefab: 0.134)");
                var args = new object[] { Src("walk"), Clip("walk"), host, smr, root.transform, hips, 0f };
                var walkInfo = Call("DeriveWalk", args); float rootSpeed = (float)args[6];
                var idleInfo = Call("DeriveWork", Src("idle"), Clip("idle"), host, root.transform, hips, restFoot);
                AssetDatabase.SaveAssets();
                var walk = AssetDatabase.LoadAssetAtPath<AnimationClip>(Clip("walk")); var idle = AssetDatabase.LoadAssetAtPath<AnimationClip>(Clip("idle"));
                if (actor.walk != walk || actor.idle != idle) throw new Exception("Prefab clips are not the derived assets (walk " + actor.walk + ", idle " + actor.idle + ")");
                var (stride, strideInfo) = WardWalkerInstall.StrideSpeed(walk, host, root.transform);
                if (stride < .3f || stride > 2.2f) throw new Exception("implausible stride speed " + stride);
                actor.walkStrideSpeed = actor.runStrideSpeed = stride;
                var bounds = new List<object>();
                foreach (var r in smrs)
                {
                    r.localBounds = (Bounds)Call("PoseBounds", r, host, new[] { actor.walk, actor.idle, actor.talk });
                    bounds.Add(new { r.name, centre = V(r.localBounds.center), size = V(r.localBounds.size) });
                }
                actor.walk.SampleAnimation(host, 0);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath, out bool ok);
                if (!ok) throw new Exception("Prefab save failed");
                rec.clipsDone = true; rec.log.Add(DateTime.UtcNow.ToString("u") + " clips"); Save(rec);
                float route = 0.8f;
                return new { log, walk = walkInfo, idle = idleInfo, rootMotionSpeed = Math.Round(rootSpeed, 3), strideBefore = rec.strideBefore, stride = Math.Round(stride, 3), strideInfo, playbackAtRoute = Math.Round(route / stride, 3), bounds };
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }

        // ------------------------------------------------------------------ route and pacing (scene)
        static AmbientWalker Walker()
        {
            var top = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == "Ward residents") ?? throw new Exception("No 'Ward residents' root");
            var t = top.transform.Find("npc_resident_oren"); var w = t ? t.GetComponent<AmbientWalker>() : null;
            return w ? w : throw new Exception("No AmbientWalker at " + WalkerPath);
        }
        static Camera FindCam(string name) => Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None).FirstOrDefault(c => c.name == name);

        static object Route()
        {
            var rec = Load(); var w = Walker(); var log = new List<string>();
            if (!rec.routeDone)
            {
                rec.waypointsBefore = w.waypoints.Select(t => V(t.position)).ToList();
                rec.stopsBefore = w.stops.Select(s => JObject.FromObject(new { s.waypoint, s.seconds, s.facingYaw, s.talkClip, s.label })).ToList();
                rec.easeBefore = w.easeDistance; rec.slowBefore = w.slowFactor; rec.lookBefore = w.turnLookAhead; rec.sharpBefore = w.turnSharpness;
                var cam = FindCam(OrphanCamera);
                if (cam) { rec.orphanCamPos = V(cam.transform.position); rec.orphanCamRot = V(cam.transform.eulerAngles); rec.orphanCamFov = cam.fieldOfView; }
            }
            // the zero-length segment: a waypoint at the same place as the one before it
            var keep = new List<Transform>(); var gone = new List<int>();
            for (int i = 0; i < w.waypoints.Length; i++)
            {
                if (i > 0 && Vector3.Distance(w.waypoints[i].position, w.waypoints[i - 1].position) < .01f) { gone.Add(i); continue; }
                keep.Add(w.waypoints[i]);
            }
            if (gone.Count > 0)
            {
                Undo.RecordObject(w, "Oren route");
                var stops = new List<AmbientWalker.WorkStop>();
                foreach (var s in w.stops)
                {
                    int shift = gone.Count(g => g <= s.waypoint);
                    if (gone.Contains(s.waypoint)) { log.Add($"stop '{s.label}' at the duplicate waypoint {s.waypoint} folded into the stop before it"); continue; }
                    stops.Add(new AmbientWalker.WorkStop { waypoint = s.waypoint - shift, seconds = s.seconds, facingYaw = s.facingYaw, talkClip = s.talkClip, label = s.label });
                }
                foreach (var g in gone) { log.Add("removed " + w.waypoints[g].name); Object.DestroyImmediate(w.waypoints[g].gameObject); }
                w.waypoints = keep.ToArray(); w.stops = stops.ToArray();
            }
            var tap = w.stops.FirstOrDefault(s => s.label == "ration tap") ?? throw new Exception("No 'ration tap' stop");
            tap.seconds = TapSeconds; tap.talkClip = true;
            w.easeDistance = EaseDistance; w.slowFactor = SlowFactor; w.turnLookAhead = TurnLookAhead; w.turnSharpness = TurnSharpness;
            EditorUtility.SetDirty(w);
            var orphan = FindCam(OrphanCamera); if (orphan) { Object.DestroyImmediate(orphan.gameObject); log.Add("removed " + OrphanCamera); }
            // a gait camera that rides beside him (ResidentReviewCamera.Side; not cam_res_*, which the residents verify counts)
            var scn = EditorSceneManager.GetActiveScene();
            var croot = scn.GetRootGameObjects().FirstOrDefault(g => g.name == CamRoot); if (!croot) croot = new GameObject(CamRoot);
            var sideT = croot.transform.Find(SideCamera); var side = sideT ? sideT.gameObject : new GameObject(SideCamera);
            side.transform.SetParent(croot.transform, false);
            var sc = side.GetComponent<Camera>(); if (!sc) sc = side.AddComponent<Camera>();   // Unity null: no ?? on components
            var template = FindCam("cam_res_oren_body"); if (template) sc.CopyFrom(template);
            sc.enabled = false; sc.fieldOfView = 40; sc.nearClipPlane = .05f;
            var rrc = side.GetComponent<ResidentReviewCamera>(); if (!rrc) rrc = side.AddComponent<ResidentReviewCamera>();
            rrc.target = w.transform; rrc.framing = ResidentReviewCamera.Framing.Side; rrc.height = 1.66f;
            side.transform.SetPositionAndRotation(w.transform.position + w.transform.right * 3.4f + Vector3.up * .9f, Quaternion.LookRotation(-w.transform.right));
            log.Add("gait camera " + SideCamera);
            rec.routeDone = true; rec.log.Add(DateTime.UtcNow.ToString("u") + " route"); Save(rec);
            var scene = EditorSceneManager.GetActiveScene(); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { log, waypoints = w.waypoints.Length, stops = w.stops.Select(s => new { s.label, s.waypoint, s.seconds, s.talkClip }), w.easeDistance, w.slowFactor, w.turnLookAhead, w.turnSharpness };
        }

        // ------------------------------------------------------------------ verify
        static object Verify()
        {
            var problems = new List<string>();
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath); var pa = prefab.GetComponent<ActorAnimation>();
            foreach (var role in Roles)
            {
                if (!File.Exists(Previous(role))) problems.Add("previous clip not kept: " + Previous(role));
                var src = AssetDatabase.LoadAllAssetsAtPath(Oren.Source(role)).OfType<AnimationClip>().FirstOrDefault(c => c && c.legacy);
                if (!src) problems.Add("no legacy source clip " + Oren.Source(role));
            }
            if (pa.walk != AssetDatabase.LoadAssetAtPath<AnimationClip>(Clip("walk"))) problems.Add("prefab walk is not " + Clip("walk"));
            if (pa.idle != AssetDatabase.LoadAssetAtPath<AnimationClip>(Clip("idle"))) problems.Add("prefab idle is not " + Clip("idle"));
            // the clips must be the retargeted ones: spine/neck rotations near Oren's own rest at the start of the walk
            var tmp = (GameObject)Object.Instantiate(prefab);
            float spineDev = 0, stride = 0, rate = 0, low = 0;
            try
            {
                var a = tmp.GetComponent<ActorAnimation>(); var host = a.animationSource.gameObject;
                var model = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Oren.Model));
                try
                {
                    a.walk.SampleAnimation(host, 0);
                    foreach (var b in new[] { "Spine01", "Spine02", "neck" })
                    {
                        var rest = Bone(model.transform, b).localRotation; var now = Bone(host.transform, b).localRotation;
                        spineDev = Mathf.Max(spineDev, Quaternion.Angle(rest, now));
                    }
                }
                finally { Object.DestroyImmediate(model); }
                if (spineDev > 35) problems.Add($"walk spine/neck {spineDev:F0} deg from Oren's rest: not the retargeted clip");
                (stride, _) = WardWalkerInstall.StrideSpeed(a.walk, host, tmp.transform);
                if (Mathf.Abs(stride - a.walkStrideSpeed) > a.walkStrideSpeed * .12f) problems.Add($"planted-foot speed {stride:F3} differs from walkStrideSpeed {a.walkStrideSpeed:F3}");
                rate = .8f / a.walkStrideSpeed;
                if (rate < .8f || rate > 1.2f) problems.Add($"playback at the 0.8 m/s route {rate:F2} outside 0.8-1.2");
                var smr = tmp.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r => r.name != "char1_lod1");
                low = float.MaxValue;
                for (int k = 0; k < 12; k++) { a.idle.SampleAnimation(host, a.idle.length * k / 12f); low = Mathf.Min(low, WardNpcInstall.Skin(smr, tmp.transform).Min(p => p.y)); }
                if (low < -.05f || low > .06f) problems.Add($"idle lowest point {low:F3}");
            }
            finally { Object.DestroyImmediate(tmp); }

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var w = Walker();
            for (int i = 1; i < w.waypoints.Length; i++) if (Vector3.Distance(w.waypoints[i].position, w.waypoints[i - 1].position) < .01f) problems.Add("zero-length segment at waypoint " + i);
            if (!Mathf.Approximately(w.easeDistance, EaseDistance) || !Mathf.Approximately(w.slowFactor, SlowFactor) || !Mathf.Approximately(w.turnLookAhead, TurnLookAhead) || !Mathf.Approximately(w.turnSharpness, TurnSharpness))
                problems.Add("Oren's pacing fields not set");
            if (w.stops.Length != 2 || w.stops.All(s => s.label != "ration tap")) problems.Add("stops: " + string.Join(", ", w.stops.Select(s => s.label)));
            if (FindCam(OrphanCamera)) problems.Add(OrphanCamera + " still in the scene");
            var sideCam = FindCam(SideCamera); var sideRrc = sideCam ? sideCam.GetComponent<ResidentReviewCamera>() : null;
            if (!sideRrc || sideRrc.target != w.transform || sideRrc.framing != ResidentReviewCamera.Framing.Side || sideCam.enabled) problems.Add(SideCamera + " missing or not riding beside Oren");
            var inst = w.GetComponentInChildren<ActorAnimation>();
            if (!inst || inst.walk != pa.walk || inst.idle != pa.idle || !Mathf.Approximately(inst.walkStrideSpeed, pa.walkStrideSpeed)) problems.Add("scene instance overrides the prefab's clips or stride");
            // the other walkers keep the defaults this pass does not touch
            var others = Object.FindObjectsByType<AmbientWalker>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(x => x != w).ToArray();
            var res = new { pass = problems.Count == 0, problems, stride = Math.Round(stride, 3), playbackAtRoute = Math.Round(rate, 3), spineDevDeg = Math.Round(spineDev, 1), idleLowest = Math.Round(low, 3),
                waypoints = w.waypoints.Length, stops = w.stops.Select(s => new { s.label, s.waypoint, s.seconds, s.talkClip }), otherWalkers = others.Select(o => new { o.name, o.easeDistance, o.slowFactor, o.turnLookAhead, o.turnSharpness }) };
            Directory.CreateDirectory(Evidence); File.WriteAllText(Path.Combine(Evidence, "verify.json"), JsonConvert.SerializeObject(res, Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify FAILED: " + string.Join("; ", problems));
            return res;
        }

        // ------------------------------------------------------------------ rollback
        static object Rollback()
        {
            var rec = Load(); var log = new List<string>();
            if (rec.clipsDone)
            {
                foreach (var role in Roles)
                {
                    var prev = AssetDatabase.LoadAssetAtPath<AnimationClip>(Previous(role)) ?? throw new Exception("Missing " + Previous(role));
                    var cur = AssetDatabase.LoadAssetAtPath<AnimationClip>(Clip(role));
                    string name = cur.name; EditorUtility.CopySerialized(prev, cur); cur.name = name; EditorUtility.SetDirty(cur); log.Add("restored " + Clip(role));
                }
                AssetDatabase.SaveAssets();
                var root = PrefabUtility.LoadPrefabContents(PrefabPath);
                try
                {
                    var a = root.GetComponent<ActorAnimation>(); a.walkStrideSpeed = a.runStrideSpeed = rec.strideBefore;
                    foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                        if (rec.boundsBefore.TryGetValue(r.name, out var b)) r.localBounds = new Bounds(new Vector3(b[0], b[1], b[2]), new Vector3(b[3], b[4], b[5]));
                    PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                }
                finally { PrefabUtility.UnloadPrefabContents(root); }
                rec.clipsDone = false;
            }
            if (rec.routeDone)
            {
                var w = Walker(); var parent = w.waypoints[0].parent;
                var wps = new List<Transform>();
                for (int i = 0; i < rec.waypointsBefore.Count; i++)
                {
                    var p = V(rec.waypointsBefore[i]);
                    var t = w.waypoints.FirstOrDefault(x => Vector3.Distance(x.position, p) < .01f && !wps.Contains(x));
                    if (!t) { t = new GameObject("wp_" + i.ToString("00")).transform; t.SetParent(parent, false); t.position = p; t.SetSiblingIndex(i); log.Add("recreated " + t.name); }
                    wps.Add(t);
                }
                w.waypoints = wps.ToArray();
                w.stops = rec.stopsBefore.Select(o => new AmbientWalker.WorkStop { waypoint = (int)o["waypoint"], seconds = (float)o["seconds"], facingYaw = (float)o["facingYaw"], talkClip = (bool)o["talkClip"], label = (string)o["label"] }).ToArray();
                w.easeDistance = rec.easeBefore; w.slowFactor = rec.slowBefore; w.turnLookAhead = rec.lookBefore; w.turnSharpness = rec.sharpBefore;
                EditorUtility.SetDirty(w);
                if (rec.orphanCamPos != null && !FindCam(OrphanCamera))
                {
                    var camRoot = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == "Ward residents review cameras");
                    var template = FindCam("cam_res_oren_ration_tap");
                    var go = new GameObject(OrphanCamera); if (camRoot) go.transform.SetParent(camRoot.transform, false);
                    var cam = go.AddComponent<Camera>(); if (template) cam.CopyFrom(template); cam.enabled = false; cam.fieldOfView = rec.orphanCamFov;
                    go.transform.position = V(rec.orphanCamPos); go.transform.eulerAngles = V(rec.orphanCamRot); log.Add("recreated " + OrphanCamera);
                }
                var croot = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == CamRoot); if (croot) Object.DestroyImmediate(croot);
                rec.routeDone = false;
                var scene = EditorSceneManager.GetActiveScene(); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
                log.Add("route, stops and pacing restored; restore art/ward_residents_20261120/routes.json 'water' from water_route_before.json and the Specs walk/idle paths by hand");
            }
            rec.log.Add(DateTime.UtcNow.ToString("u") + " rollback"); Save(rec);
            return log;
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs(); int i = Array.IndexOf(args, "--steps");
            var steps = (i >= 0 ? args[i + 1].Split(',') : new[] { "verify" }).SelectMany(x => x == "install" ? new[] { "clips", "route" } : new[] { x }).ToArray();
            try
            {
                var results = new Dictionary<string, object>();
                foreach (var st in steps)
                {
                    if (st != "clips" && st != "verify" && EditorSceneManager.GetActiveScene().path != ScenePath) EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
                    object result = st switch { "clips" => Clips(), "route" => Route(), "verify" => Verify(), "rollback" => Rollback(), _ => throw new Exception("unknown step " + st) };
                    results[st] = result;
                    Debug.Log("[OrenWalkPass20261123] " + st + ": " + JsonConvert.SerializeObject(result));
                }
                Directory.CreateDirectory(Evidence);
                File.WriteAllText(Path.Combine(Evidence, string.Join("_", steps) + "-result.json"), JsonConvert.SerializeObject(results, Formatting.Indented));
                Debug.Log("[OrenWalkPass20261123] OK");
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); Debug.Log("[OrenWalkPass20261123] FAILED " + e.Message); EditorApplication.Exit(1); }
        }
    }
}
