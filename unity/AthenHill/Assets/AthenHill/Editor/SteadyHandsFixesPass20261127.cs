using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace AthenHill.Editor
{
    /// <summary>
    /// 27 November 2026, Steady Hands bench playtest fixes:
    ///   - removes s1.tape, s2.dust, s3.brush, s3.spin.r and retires pistol.wrap (homePlace = "gone");
    ///   - aligns place.plate.template and place.sheet.template on SteadyHandsBench.prefab to 0.00 mm on the real art;
    ///   - adds straight-on cam_bench_punch shot on both bench prefabs;
    ///   - updates AssemblySettings.ringedParts, AssemblyRecipe, and BenchTutorLines.
    ///
    ///   -executeMethod AthenHill.Editor.SteadyHandsFixesPass20261127.RunBatch --steps install,verify | rollback
    /// </summary>
    public static class SteadyHandsFixesPass20261127
    {
        const string RealPrefabPath = "Assets/AthenHill/Data/Assembly/SteadyHandsBench.prefab";
        const string StandInPrefabPath = "Assets/AthenHill/Data/Assembly/SteadyHandsBenchStandIns.prefab";
        const string SettingsPath = "Assets/AthenHill/Data/Assembly/AssemblySettings.asset";
        const string RecipePath = "Assets/AthenHill/Data/Assembly/assembly_grip_stabilised_pistol.asset";
        const string TutorAssetPath = "Assets/AthenHill/Audio/ElevenLabs/Bench/Tutor/BenchTutorLines.asset";
        const string PunchCam = "cam_bench_punch";

        static readonly string[] RingedWanted =
        {
            "pistol.cell_latch", "pistol.lead_plug", "pistol.lead", "pistol.housing_spring", "pistol.housing_pin"
        };
        static readonly string[] RemovedSteps = { "s1.tape", "s2.dust", "s3.brush", "s3.spin.r" };

        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string BenchArtDir => Path.Combine(Repo, "art/steady_hands_bench_20261120");
        static string StepsPath => Path.Combine(BenchArtDir, "data/steps.json");
        static string LayoutPath => Path.Combine(BenchArtDir, "data/layout.json");
        static string LinesPath => Path.Combine(BenchArtDir, "audio/tutor/lines.json");
        static string InstructionsPath => Path.Combine(BenchArtDir, "audio/tutor/instructions.json");
        static string OriginalsPath => Path.Combine(Repo, "art/steady_hands_fixes_20261127/originals.json");
        static string EvidenceDir => Path.Combine(Repo, "unity/evidence/steady_hands/20261120/fixes_20261127");

        static Vector3 V(JToken a) => new Vector3((float)a[0], (float)a[1], (float)a[2]);
        static JArray ToArr(Vector3 v) => new JArray(v.x, v.y, v.z);
        static JObject ById(JObject doc, string list, string id) => ((JArray)doc[list]).Cast<JObject>().First(p => (string)p["id"] == id);
        static string Sha1Hex(string text)
        {
            using var sha = SHA1.Create();
            return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(text)).Select(b => b.ToString("x2")));
        }

        static object InvokePrivate(Type t, string method) =>
            t.GetMethod(method, BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public)?.Invoke(null, null)
            ?? throw new Exception($"Missing {t.Name}.{method}");

        static void SavePrefab(GameObject root, string path)
        {
            PrefabUtility.SaveAsPrefabAsset(root, path, out bool ok);
            if (!ok) throw new Exception("Could not save " + path);
        }

        static void ApplyShot(AssemblyBench bench, JObject shot)
        {
            var t = bench.cameraRoot.Find(PunchCam);
            if (!t) { t = new GameObject(PunchCam).transform; t.SetParent(bench.cameraRoot, false); }
            t.localPosition = V(shot["pos"]);
            t.localRotation = Quaternion.LookRotation(V(shot["look"]) - V(shot["pos"]), Vector3.up);
            var cam = t.GetComponent<Camera>();
            if (!cam) cam = t.gameObject.AddComponent<Camera>();
            cam.enabled = false;
            cam.fieldOfView = (float)shot["fov"];
            cam.nearClipPlane = .03f;
        }

        static object Install()
        {
            var layout = JObject.Parse(File.ReadAllText(LayoutPath));
            var punchShot = ById(layout, "shots", "punch");
            var plateReal = (JObject)ById(layout, "places", "place.plate.template")["real"];
            var sheetReal = (JObject)ById(layout, "places", "place.sheet.template")["real"];

            var settings = AssetDatabase.LoadAssetAtPath<AssemblySettings>(SettingsPath) ?? throw new Exception("Missing " + SettingsPath);
            if (!File.Exists(OriginalsPath))
            {
                var orig = new JObject
                {
                    ["ringedParts"] = new JArray(settings.ringedParts ?? Array.Empty<string>())
                };
                var realRoot0 = PrefabUtility.LoadPrefabContents(RealPrefabPath);
                try
                {
                    var b = realRoot0.GetComponent<AssemblyBench>(); b.Index(true);
                    var pt = b.Marker("place.plate.template");
                    var st = b.Marker("place.sheet.template");
                    orig["place.plate.template"] = new JObject
                    {
                        ["pos"] = ToArr(pt.transform.localPosition),
                        ["rot"] = ToArr(pt.transform.localEulerAngles),
                        ["symmetry"] = pt.symmetry
                    };
                    orig["place.sheet.template"] = new JObject
                    {
                        ["pos"] = ToArr(st.transform.localPosition),
                        ["rot"] = ToArr(st.transform.localEulerAngles),
                        ["symmetry"] = st.symmetry
                    };
                    orig["realWrapHome"] = b.Part("pistol.wrap").homePlace ?? "";
                }
                finally { PrefabUtility.UnloadPrefabContents(realRoot0); }

                var standRoot0 = PrefabUtility.LoadPrefabContents(StandInPrefabPath);
                try
                {
                    var b = standRoot0.GetComponent<AssemblyBench>(); b.Index(true);
                    orig["standInWrapHome"] = b.Part("pistol.wrap").homePlace ?? "";
                }
                finally { PrefabUtility.UnloadPrefabContents(standRoot0); }

                Directory.CreateDirectory(Path.GetDirectoryName(OriginalsPath));
                File.WriteAllText(OriginalsPath, orig.ToString(Formatting.Indented));
            }

            var recipeRes = InvokePrivate(typeof(AssemblyBenchInstall20261120), "Recipe");
            var linesRes = InvokePrivate(typeof(BenchTutorInstall20261121), "Lines");

            settings.ringedParts = RingedWanted.ToArray();
            EditorUtility.SetDirty(settings);

            var realRoot = PrefabUtility.LoadPrefabContents(RealPrefabPath);
            try
            {
                var b = realRoot.GetComponent<AssemblyBench>(); b.Index(true);
                var pt = b.Marker("place.plate.template");
                pt.transform.localPosition = V(plateReal["pos"]);
                pt.transform.localRotation = Quaternion.Euler(V(plateReal["rot"]));
                pt.symmetry = 1;

                var st = b.Marker("place.sheet.template");
                st.transform.localPosition = V(sheetReal["pos"]);
                st.transform.localRotation = Quaternion.Euler(V(sheetReal["rot"]));
                st.symmetry = 1;

                var wrap = b.Part("pistol.wrap");
                wrap.homePlace = "gone";
                b.Put(wrap, "gone");

                ApplyShot(b, punchShot);
                SavePrefab(realRoot, RealPrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(realRoot); }

            var standRoot = PrefabUtility.LoadPrefabContents(StandInPrefabPath);
            try
            {
                var b = standRoot.GetComponent<AssemblyBench>(); b.Index(true);
                var wrap = b.Part("pistol.wrap");
                wrap.homePlace = "gone";
                b.Put(wrap, "gone");
                ApplyShot(b, punchShot);
                SavePrefab(standRoot, StandInPrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(standRoot); }

            AssetDatabase.SaveAssets();
            return new { recipe = recipeRes, tutorLines = linesRes, ringedParts = settings.ringedParts, shot = PunchCam };
        }

        static object Verify()
        {
            var problems = new List<string>();
            var report = new JObject();

            var recipe = AssetDatabase.LoadAssetAtPath<AssemblyRecipe>(RecipePath);
            if (!recipe) problems.Add("missing " + RecipePath);
            else
            {
                string stepsText = File.ReadAllText(StepsPath);
                if (recipe.sourceHash != Sha1Hex(stepsText)) problems.Add("recipe sourceHash does not match steps.json");
                foreach (var p in recipe.data.Validate()) problems.Add("recipe validate: " + p);
                foreach (var rem in RemovedSteps)
                    if (recipe.data.Steps.Any(s => s.id == rem)) problems.Add("removed step still present: " + rem);
                if (recipe.data.firstBuild.Any(h => h.step == "s3.brush")) problems.Add("s3.brush still in firstBuild");
                var punchMarks = recipe.data.Steps.FirstOrDefault(s => s.id == "s3.punch")?.actions.FirstOrDefault(a => a.key == "marks");
                if (punchMarks == null || punchMarks.shot != "punch") problems.Add("s3.punch:marks does not use punch shot");
            }

            var tutor = AssetDatabase.LoadAssetAtPath<BenchTutorLines>(TutorAssetPath);
            if (!tutor) problems.Add("missing " + TutorAssetPath);
            else
            {
                string hashWanted = Sha1Hex(File.ReadAllText(LinesPath) + "\n" + File.ReadAllText(InstructionsPath));
                if (tutor.sourceHash != hashWanted) problems.Add("tutor lines sourceHash does not match lines.json + instructions.json");
                if (string.IsNullOrEmpty(tutor.Text("shots", "punch"))) problems.Add("tutor instructions missing punch shot name");
            }

            var settings = AssetDatabase.LoadAssetAtPath<AssemblySettings>(SettingsPath);
            if (!settings) problems.Add("missing " + SettingsPath);
            else
            {
                foreach (var want in RingedWanted)
                    if (Array.IndexOf(settings.ringedParts ?? Array.Empty<string>(), want) < 0)
                        problems.Add("AssemblySettings.ringedParts lacks " + want);
            }

            var layout = JObject.Parse(File.ReadAllText(LayoutPath));
            var plateReal = (JObject)ById(layout, "places", "place.plate.template")["real"];

            var realRoot = PrefabUtility.LoadPrefabContents(RealPrefabPath);
            try
            {
                var b = realRoot.GetComponent<AssemblyBench>(); b.Index(true);
                var pt = b.Marker("place.plate.template");
                if (Vector3.Distance(pt.transform.localPosition, V(plateReal["pos"])) > 1e-4f)
                    problems.Add("place.plate.template position mismatch");
                if (Quaternion.Angle(pt.transform.localRotation, Quaternion.Euler(V(plateReal["rot"]))) > .05f)
                    problems.Add("place.plate.template rotation mismatch");
                if (pt.symmetry != 1) problems.Add("place.plate.template symmetry != 1");
                if (b.Part("pistol.wrap").homePlace != "gone") problems.Add("real pistol.wrap homePlace != gone");
                var camTf = b.cameraRoot.Find(PunchCam);
                var cam = camTf ? camTf.GetComponent<Camera>() : null;
                if (!cam) problems.Add("real prefab missing " + PunchCam);
                else if (cam.enabled) problems.Add("real prefab " + PunchCam + " is enabled");

                // Geometric verification: seat plate in vise and scale_l on template; verify grip screw holes align with punch_1 & punch_2!
                var scale = b.Part("pistol.scale_l");
                var screwA = b.Part("pistol.screw_grip_a");
                var screwB = b.Part("pistol.screw_grip_b");
                var plate = b.Part("materials.sheet_a_plate");
                Vector3 holeAInScale = Quaternion.Inverse(scale.restRotation) * (screwA.restPosition - scale.restPosition);
                Vector3 holeBInScale = Quaternion.Inverse(scale.restRotation) * (screwB.restPosition - scale.restPosition);
                b.Put(plate, "fixtures.vise/seat_work#plate");
                b.Put(scale, "place.plate.template");
                Vector3 worldHoleA = scale.transform.TransformPoint(holeAInScale);
                Vector3 worldHoleB = scale.transform.TransformPoint(holeBInScale);
                Vector3 punch1 = b.Marker("materials.sheet_a_plate/punch_1").transform.position;
                Vector3 punch2 = b.Marker("materials.sheet_a_plate/punch_2").transform.position;
                Vector3 plateNormal = plate.transform.up;
                float errA = Vector3.ProjectOnPlane(worldHoleA - punch1, plateNormal).magnitude * 1000f;
                float errB = Vector3.ProjectOnPlane(worldHoleB - punch2, plateNormal).magnitude * 1000f;
                report["templateHoleAErrorMm"] = Math.Round(errA, 4);
                report["templateHoleBErrorMm"] = Math.Round(errB, 4);
                if (errA > .5f || errB > .5f)
                    problems.Add($"template holes misaligned on plate: errA={errA:0.00} mm, errB={errB:0.00} mm");
            }
            finally { PrefabUtility.UnloadPrefabContents(realRoot); }

            var standRoot = PrefabUtility.LoadPrefabContents(StandInPrefabPath);
            try
            {
                var b = standRoot.GetComponent<AssemblyBench>(); b.Index(true);
                if (b.Part("pistol.wrap").homePlace != "gone") problems.Add("stand-in pistol.wrap homePlace != gone");
                var camTf = b.cameraRoot.Find(PunchCam);
                var cam = camTf ? camTf.GetComponent<Camera>() : null;
                if (!cam) problems.Add("stand-in prefab missing " + PunchCam);
                else if (cam.enabled) problems.Add("stand-in prefab " + PunchCam + " is enabled");
            }
            finally { PrefabUtility.UnloadPrefabContents(standRoot); }

            report["pass"] = problems.Count == 0;
            report["problems"] = new JArray(problems);
            report["utc"] = DateTime.UtcNow.ToString("o");
            Directory.CreateDirectory(EvidenceDir);
            File.WriteAllText(Path.Combine(EvidenceDir, "verify.json"), report.ToString(Formatting.Indented));
            if (problems.Count > 0) throw new Exception("verify failed: " + string.Join("; ", problems));
            return new { pass = true, holeAErrMm = report["templateHoleAErrorMm"], holeBErrMm = report["templateHoleBErrorMm"] };
        }

        static object Rollback()
        {
            var orig = JObject.Parse(File.ReadAllText(OriginalsPath));
            var settings = AssetDatabase.LoadAssetAtPath<AssemblySettings>(SettingsPath);
            if (settings)
            {
                settings.ringedParts = ((JArray)orig["ringedParts"]).Select(x => (string)x).ToArray();
                EditorUtility.SetDirty(settings);
            }

            var realRoot = PrefabUtility.LoadPrefabContents(RealPrefabPath);
            try
            {
                var b = realRoot.GetComponent<AssemblyBench>(); b.Index(true);
                foreach (var id in new[] { "place.plate.template", "place.sheet.template" })
                {
                    var o = (JObject)orig[id];
                    var m = b.Marker(id);
                    m.transform.localPosition = V(o["pos"]);
                    m.transform.localRotation = Quaternion.Euler(V(o["rot"]));
                    m.symmetry = (int)o["symmetry"];
                }
                var wrap = b.Part("pistol.wrap");
                wrap.homePlace = (string)orig["realWrapHome"];
                b.ResetAsFound();
                var cam = b.cameraRoot.Find(PunchCam);
                if (cam) UnityEngine.Object.DestroyImmediate(cam.gameObject);
                SavePrefab(realRoot, RealPrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(realRoot); }

            var standRoot = PrefabUtility.LoadPrefabContents(StandInPrefabPath);
            try
            {
                var b = standRoot.GetComponent<AssemblyBench>(); b.Index(true);
                var wrap = b.Part("pistol.wrap");
                wrap.homePlace = (string)orig["standInWrapHome"];
                b.ResetAsFound();
                var cam = b.cameraRoot.Find(PunchCam);
                if (cam) UnityEngine.Object.DestroyImmediate(cam.gameObject);
                SavePrefab(standRoot, StandInPrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(standRoot); }

            InvokePrivate(typeof(AssemblyBenchInstall20261120), "Recipe");
            InvokePrivate(typeof(BenchTutorInstall20261121), "Lines");
            AssetDatabase.SaveAssets();
            return new { restored = true };
        }

        static object VerifyAll() => new
        {
            bench = InvokePrivate(typeof(AssemblyBenchInstall20261120), "Verify"),
            tutor = InvokePrivate(typeof(BenchTutorInstall20261121), "Verify"),
            visibility = InvokePrivate(typeof(BenchVisibilityPass20261122), "Verify"),
        };

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            string steps = i >= 0 && i + 1 < args.Length ? args[i + 1] : "verify";
            try
            {
                foreach (var name in steps.Split(','))
                {
                    object result = name switch
                    {
                        "install" => Install(),
                        "verify" => Verify(),
                        "verifyall" => VerifyAll(),
                        "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + name),
                    };
                    Debug.Log("SteadyHandsFixesPass20261127 " + name + ": " + JsonConvert.SerializeObject(result));
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
