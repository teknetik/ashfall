// Crafting depth phases 2 and 3 (art/crafting_depth_20261123/PLAN.md sections 2 and 3, 24 Nov 2026): many short bench jobs
// at Brann's workbench (station_field_fabricator), the first five on greybox stand-ins. Modelled on VestBenchPass20261122
// (Torr's two jobs) and ArmourBenchInstall20261123 (two bench objects at one station).
//
//   Unity -batchmode -nographics -projectPath unity/AthenHill -executeMethod AthenHill.Editor.BrannJobsPass20261124.RunBatch \
//         -- --steps greybox,recipes,audio,prefabs,selftest,install,verify
//
//  greybox   copies jobs/<family>.parts.json into Data/Assembly/Greybox/ (the stand-in families the kit builder reads)
//  recipes   Data/Assembly/assembly_<recipe>.asset from jobs/steps.json (Validate must be empty); checks that each recipe's
//            CraftRecipe.assembly names its job (jobs/apply_assembly.py writes it)
//  audio     Data/Assembly/Jobs/<assembly>_audio.asset: Brann's bench sound events and contacts copied from the Steady Hands
//            table, plus the job's lines from jobs/lines.json as captions only (no voice take: ElevenLabs is on hold)
//  prefabs   Data/Assembly/Jobs/<Prefab>.prefab per job: the Steady Hands fixtures and tools (real art, sources.json), the real
//            pistol for the two pistol jobs, and the job's own stand-ins, laid out by jobs/layout.json; real families on their
//            Bench Surface materials. The muzzle nut and the cell's stand-ins are checked against the real pistol's own marks.
//  selftest  AssemblyBot plays each job in Edit Mode: Fine with the mouse, Fine with the keyboard, Standard and Rough (the
//            first stage by hand, DevFinish settles the rest at 0.70 / 0.30), one recovery per job, and the cover check: with a
//            job open over Brann's bench (AssemblySession.covers) his bench's own parts are hidden, and shown again after.
//  install   scene root "Brann bench jobs": one instance per job at the Steady Hands bench's own pose, station_field_fabricator,
//            secondary, parts shown only while open, covering the Steady Hands bench; the root joins the salvage shop's
//            InteriorLighting. Re-runnable (replaces what it made); state in art/crafting_depth_20261123/jobs/state.json.
//  verify    saved-scene checks -> unity/evidence/crafting_depth/20261124/jobs/verify.json
//  rollback  takes the root out and the InteriorLighting entry with it.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Audio;

namespace AthenHill.Editor
{
    public static class BrannJobsPass20261124
    {
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string Src => Path.Combine(Repo, "art/crafting_depth_20261123/jobs");
        static string Evidence => Path.Combine(Repo, "unity/evidence/crafting_depth/20261124/jobs");
        static string StatePath => Path.Combine(Src, "state.json");
        public const string JobsDir = AssemblyKitBuilder.DataDir + "Jobs/";
        public const string RootName = "Brann bench jobs";
        public const string Station = "station_field_fabricator";
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string MixerPath = "Assets/AthenHill/Audio/City.mixer";
        const string StylePath = AssemblyKitBuilder.DataDir + "AssemblyHud.uss";
        const string CatalogPath = "Assets/AthenHill/Data/Crafting/WardCrafting.asset";
        const string ArtDir = "Assets/AthenHill/Art/Bench/";

        public sealed class JobRow { public string recipe, assembly, family, prefab; public bool pistol; public string[] families; public int actions, stages; }
        public static List<JobRow> Jobs() => JsonConvert.DeserializeObject<List<JobRow>>(File.ReadAllText(Path.Combine(Src, "jobs.json")));
        public static string RecipePath(string assembly) => AssemblyKitBuilder.DataDir + assembly + ".asset";
        public static string PrefabPath(JobRow j) => JobsDir + j.prefab + ".prefab";
        public static string AudioPath(string assembly) => JobsDir + assembly + "_audio.asset";

        static void WriteEvidence(string name, object value) { Directory.CreateDirectory(Evidence); File.WriteAllText(Path.Combine(Evidence, name), JsonConvert.SerializeObject(value, Formatting.Indented)); }
        static T LoadOrCreate<T>(string path) where T : ScriptableObject
        {
            var a = AssetDatabase.LoadAssetAtPath<T>(path);
            if (!a) { Directory.CreateDirectory(Path.GetDirectoryName(path)); a = ScriptableObject.CreateInstance<T>(); AssetDatabase.CreateAsset(a, path); }
            return a;
        }
        static string Sha1(string text) { using (var sha = System.Security.Cryptography.SHA1.Create()) return string.Concat(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(text)).Select(b => b.ToString("x2"))); }
        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;

        // ------------------------------------------------------------------ greybox
        static object Greybox()
        {
            var done = new List<string>();
            foreach (var j in Jobs())
            {
                string from = Path.Combine(Src, j.family + ".parts.json"), to = AssemblyKitBuilder.GreyDir + j.family + ".parts.json";
                string text = File.ReadAllText(from); JObject.Parse(text);
                if (!File.Exists(to) || File.ReadAllText(to) != text) { File.WriteAllText(to, text); AssetDatabase.ImportAsset(to); done.Add(to); }
            }
            return new { copied = done };
        }

        // ------------------------------------------------------------------ recipes
        static object Recipes()
        {
            var list = JArray.Parse(File.ReadAllText(Path.Combine(Src, "steps.json")));
            var jobs = Jobs(); var outp = new JArray();
            var catalog = AssetDatabase.LoadAssetAtPath<CraftingCatalog>(CatalogPath);
            foreach (JObject job in list)
            {
                string text = job.ToString(Formatting.None);
                var data = AssemblyRecipeData.FromJson(text);
                var problems = data.Validate();
                if (problems.Count > 0) throw new Exception(data.id + ": " + string.Join("; ", problems));
                var row = jobs.FirstOrDefault(x => x.assembly == data.id) ?? throw new Exception("jobs.json has no " + data.id);
                if (row.recipe != data.craftRecipeId) throw new Exception(data.id + " is for " + data.craftRecipeId + ", jobs.json says " + row.recipe);
                var asset = LoadOrCreate<AssemblyRecipe>(RecipePath(data.id));
                asset.data = data; asset.sourceHash = Sha1(text); EditorUtility.SetDirty(asset);
                var r = catalog ? catalog.recipes.FirstOrDefault(x => x.id == row.recipe) : null;
                if (r == null) throw new Exception("no recipe " + row.recipe + " in WardCrafting");
                if (r.assembly != data.id) throw new Exception($"{row.recipe}.assembly is '{r.assembly}', should be {data.id} (run jobs/apply_assembly.py)");
                if (!string.IsNullOrEmpty(data.weaponId) && r.requiresWeaponId != data.weaponId) throw new Exception($"{data.id} works on {data.weaponId}, the recipe on {r.requiresWeaponId}");
                if (data.modItemId != r.outputItemId) throw new Exception($"{data.id} makes {data.modItemId}, the recipe {r.outputItemId}");
                int main = data.Steps.Where(s => !s.recovery).Sum(s => s.actions.Length);
                outp.Add(new JObject { ["asset"] = RecipePath(data.id), ["stages"] = data.stages.Length, ["steps"] = data.Steps.Count(), ["actions"] = main,
                    ["recoveries"] = new JArray(data.Steps.Where(s => s.recovery).Select(s => s.id)), ["hash"] = asset.sourceHash });
            }
            AssetDatabase.SaveAssets();
            return outp;
        }

        // ------------------------------------------------------------------ audio (captions only)
        static object Audio()
        {
            var steady = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(AssemblyBenchInstall20261120.AudioPath) ?? throw new Exception("no " + AssemblyBenchInstall20261120.AudioPath);
            var lines = JObject.Parse(File.ReadAllText(Path.Combine(Src, "lines.json")));
            var outp = new JArray();
            foreach (var j in Jobs())
            {
                var t = LoadOrCreate<AssemblyAudioTable>(AudioPath(j.assembly));
                t.events = steady.events.Select(e => new AssemblyAudioTable.Event { id = e.id, clips = e.clips.ToArray(), loop = e.loop, volume = e.volume, pitchRange = e.pitchRange }).ToArray();
                t.contacts = steady.contacts.Select(c => new AssemblyAudioTable.Contact { part = c.part, surface = c.surface, eventId = c.eventId }).ToArray();
                var mine = (JArray)lines[j.assembly] ?? new JArray();
                t.lines = mine.Select((l, i) => new AssemblyAudioTable.Line { id = j.assembly + "_" + i, speaker = (string)l["speaker"] ?? "npc_brann", trigger = (string)l["trigger"], text = (string)l["text"], clip = null }).ToArray();
                t.sourceHash = Sha1(steady.sourceHash + mine.ToString(Formatting.None)); EditorUtility.SetDirty(t);
                outp.Add(new JObject { ["asset"] = AudioPath(j.assembly), ["events"] = t.events.Length, ["captions"] = t.lines.Length });
            }
            AssetDatabase.SaveAssets();
            return outp;
        }

        // ------------------------------------------------------------------ prefabs
        static string Cap(string f) => char.ToUpperInvariant(f[0]) + f.Substring(1);
        static string ArtGlb(string family) => ArtDir + Cap(family) + "/" + family + ".glb";
        static string SurfacePath(string family, string material) => ArtDir + Cap(family) + "/Materials/" + material + ".mat";
        static string SteadySource(string family)
        {
            var path = Path.Combine(Repo, "art/steady_hands_bench_20261120/data/sources.json");
            var said = File.Exists(path) ? (string)JObject.Parse(File.ReadAllText(path))[family] : null;
            return said == "real" && File.Exists(ArtGlb(family)) ? ArtGlb(family) : "greybox";
        }
        static AssemblyKitBuilder.BenchSpec Spec(JobRow j)
        {
            var layouts = JObject.Parse(File.ReadAllText(Path.Combine(Src, "layout.json")));
            var spec = new AssemblyKitBuilder.BenchSpec
            {
                layout = (JObject)layouts[j.assembly] ?? throw new Exception("layout.json has no " + j.assembly), families = j.families,
                recipe = AssetDatabase.LoadAssetAtPath<AssemblyRecipe>(RecipePath(j.assembly)),
                settings = AssetDatabase.LoadAssetAtPath<AssemblySettings>(AssemblyBenchInstall20261120.SettingsPath),
                audio = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(AudioPath(j.assembly)),
                hudStyle = AssetDatabase.LoadAssetAtPath<UnityEngine.UIElements.StyleSheet>(StylePath),
                mixer = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath)?.FindMatchingGroups("SFX").FirstOrDefault(),
            };
            if (!spec.recipe) throw new Exception("Run the recipes step first.");
            if (!spec.audio) throw new Exception("Run the audio step first.");
            if (!spec.settings) throw new Exception("The Steady Hands settings are missing.");
            foreach (var f in j.families) spec.sources[f] = f == j.family ? "greybox" : SteadySource(f);
            return spec;
        }

        /// Every renderer of a real family on its Bench Surface material (Brann's own bench does this at runtime through
        /// BenchLook; a job bench is dressed once, here, as Torr's are). Lamps on the integration's lamp variant.
        static JObject Dress(GameObject bench, JobRow j)
        {
            int swapped = 0, drawn = 0; var missing = new SortedSet<string>();
            var real = j.families.Where(f => f != j.family && SteadySource(f) != "greybox").ToArray();
            var lampParts = new HashSet<string>((bench.GetComponent<AssemblyBench>()?.lamps ?? new AssemblyBench.Lamp[0]).Where(l => l != null).Select(l => l.part));
            foreach (var r in bench.GetComponentsInChildren<Renderer>(true))
            {
                var part = r.GetComponentInParent<AssemblyPart>(true); if (!part) continue;
                string family = part.id.Contains(".") ? part.id.Substring(0, part.id.IndexOf('.')) : "";
                if (Array.IndexOf(real, family) < 0) continue;
                var mats = r.sharedMaterials; bool changed = false; drawn++;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (!mats[i]) continue;
                    var to = (lampParts.Contains(part.id) ? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name + "__lamp")) : null)
                        ?? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name));
                    if (!to) { if (mats[i].shader && mats[i].shader.name.Contains("glTF")) missing.Add(family + "/" + mats[i].name); continue; }
                    if (to != mats[i]) { mats[i] = to; changed = true; }
                }
                if (changed) { r.sharedMaterials = mats; swapped++; }
            }
            if (missing.Count > 0) throw new Exception("no Bench Surface material for " + string.Join(", ", missing));
            return new JObject { ["realFamilies"] = new JArray(real), ["renderers"] = drawn, ["swapped"] = swapped };
        }

        /// Where the stand-ins on the real pistol ended up, against the pistol's own marks: the muzzle nut on the bore mouth,
        /// the cell's end cap at the end of the cell away from its stud. Problems are thrown: the stand-ins would float.
        static JObject PistolFit(GameObject go, JobRow j)
        {
            var bench = go.GetComponent<AssemblyBench>(); bench.Index(true); var o = new JObject(); var bad = new List<string>();
            if (j.family == "barrel")
            {
                var nut = bench.Part("barrel.nut"); var mouth = bench.Marker("pistol.barrel/bore_mouth"); var frame = bench.Part("pistol.frame");
                if (!nut || !frame) bad.Add("no nut or frame");
                else
                {
                    if (nut.restParent != frame.transform) bad.Add("the nut is not in the frame's frame (" + (nut.restParent ? nut.restParent.name : "none") + ")");
                    var at = frame.tip ? frame.tip.position : mouth ? mouth.transform.position : frame.transform.position;
                    float d = Vector3.Distance(nut.transform.TransformPoint(Vector3.left * .0035f), at);
                    o["nutFromMuzzleMm"] = Math.Round(d * 1000, 1);
                    if (d > .008f) bad.Add($"the muzzle nut's back face is {d * 1000:0.0} mm from the bore mouth (want under 8)");
                    var clearAxis = nut.RemovalAxis; var bore = frame.tip ? (frame.tip.position - frame.transform.position).normalized : Vector3.zero;
                    o["nutComesOffAlongBore"] = Math.Round(Vector3.Dot(clearAxis, frame.transform.TransformDirection(Vector3.right)), 3);
                }
            }
            if (j.family == "capcell")
            {
                var cap = bench.Part("capcell.end_cap"); var cell = bench.Part("pistol.cell"); var stud = bench.Marker("pistol.cell/stud");
                if (!cap || !cell) bad.Add("no end cap or cell");
                else
                {
                    if (cap.restParent != cell.transform) bad.Add("the end cap is not in the cell's frame");
                    var b = cell.localBounds; var local = cell.transform.InverseTransformPoint(cap.transform.position);
                    o["capLocal"] = new JArray(Math.Round(local.x, 4), Math.Round(local.y, 4), Math.Round(local.z, 4));
                    o["cellBoundsMin"] = new JArray(Math.Round(b.min.x, 4), Math.Round(b.min.y, 4), Math.Round(b.min.z, 4));
                    o["cellBoundsMax"] = new JArray(Math.Round(b.max.x, 4), Math.Round(b.max.y, 4), Math.Round(b.max.z, 4));
                    if (local.x < b.max.x - .006f || local.x > b.max.x + .008f) bad.Add($"the end cap sits at x {local.x * 1000:0.0} mm in the cell, its end is at {b.max.x * 1000:0.0} mm");
                    if (stud) { var s = cell.transform.InverseTransformPoint(stud.transform.position); o["studLocalX"] = Math.Round(s.x, 4); if (s.x > 0) bad.Add("the stud is on the end cap's end"); }
                }
            }
            if (bad.Count > 0) throw new Exception(j.assembly + " pistol fit: " + string.Join("; ", bad));
            return o;
        }

        static object Prefabs()
        {
            var outp = new JArray();
            Directory.CreateDirectory(JobsDir);
            foreach (var j in Jobs())
            {
                var spec = Spec(j); var go = AssemblyKitBuilder.BuildBench(spec);
                go.name = j.prefab;
                JObject dress, fit;
                try
                {
                    dress = Dress(go, j); fit = PistolFit(go, j);
                    PrefabUtility.SaveAsPrefabAsset(go, PrefabPath(j), out bool ok);
                    if (!ok) throw new Exception("Could not save " + PrefabPath(j));
                }
                finally { UnityEngine.Object.DestroyImmediate(go); }
                var bind = AssemblyKitBuilder.LastReport;
                var problems = spec.log.Where(l => l.Contains("not found") || l.Contains("missing") || l.Contains("no ") || l.Contains("unknown")).Concat(bind.problems).ToList();
                outp.Add(new JObject { ["job"] = j.assembly, ["prefab"] = PrefabPath(j), ["problems"] = new JArray(problems), ["shots"] = JObject.FromObject(bind.shots),
                    ["placesFromLayout"] = new JArray(bind.fallbackPlaces), ["standIns"] = JObject.FromObject(bind.standIns), ["dress"] = dress, ["pistolFit"] = fit, ["log"] = new JArray(spec.log) });
                if (problems.Count > 0) { WriteEvidence("prefabs-failed.json", outp); throw new Exception(j.assembly + " bench build: " + string.Join("; ", problems)); }
            }
            AssetDatabase.SaveAssets();
            return outp;
        }

        // ------------------------------------------------------------------ self-test
        /// A recovery each job can be sent into (the fault its likeliest mistake raises), then played to the end.
        static readonly Dictionary<string, (string[] grant, string until, string step, string fault, string recovery)> Recoveries = new Dictionary<string, (string[], string, string, string, string)>
        {
            ["assembly_alloy_plate"] = (new[] { "p0", "p1" }, "p2.press:knit", "p2.press", "void", "p2.repress"),
            ["assembly_wound_coil"] = (new[] { "c0" }, "c1.wind:wind", "c1.wind", "snap", "c1.splice"),
            ["assembly_charge_cell_core"] = (new[] { "k0", "k1", "k2", "k3" }, "k4.probe:probe", "k4.probe", "cold_joint", "k4.reflow"),
            ["assembly_barrel_bored_alloy"] = (new string[0], "b0.drill:drill", "b0.drill", "bind", "b0.clear"),
            ["assembly_cell_salvaged_capacitor"] = (new[] { "e0", "e1", "e2", "e3", "e4", "e5" }, "e6.probe:probe", "e6.probe", "cold_joint", "e6.reflow"),
        };

        public static JObject SelfTest(string only = null)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var results = new JArray(); int failed = 0;
            void Run(JobRow j, string name, Func<AssemblySession, JObject, string> body)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(j)) ?? throw new Exception("Build the prefabs first.");
                var go = UnityEngine.Object.Instantiate(prefab); var session = go.GetComponent<AssemblySession>();
                var o = new JObject { ["job"] = j.assembly, ["name"] = name }; string error; AssemblyBot.Reaims.Clear();
                try { AssemblyCraftLink.ForgetDetached(); error = session.Open(true) ? body(session, o) : "the bench did not open"; }
                catch (Exception e) { error = e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault(); }
                o["ok"] = error == null; if (error != null) { o["error"] = error; failed++; }
                if (AssemblyBot.Reaims.Count > 0) o["reaims"] = new JArray(AssemblyBot.Reaims.Take(20));
                if (session.LastResult != null) o["result"] = new JObject { ["quality"] = session.LastResult.quality.ToString(), ["score"] = session.LastResult.score, ["faults"] = session.LastResult.faults, ["seconds"] = session.LastResult.seconds };
                results.Add(o);
                session.Close(false); UnityEngine.Object.DestroyImmediate(go);
            }
            string Expect(AssemblySession s, CraftQuality want) =>
                s.LastResult == null ? "no result" : s.LastResult.quality != want ? $"finished {s.LastResult.quality} at {s.LastResult.score:0.000}, wanted {want}" : null;
            string Whole(AssemblySession s, JObject o, bool keys)
            {
                var bot = new AssemblyBot(s, keys); bool ok = bot.PlayJob();
                o["frames"] = bot.Frames; o["actions"] = bot.Log.Count; o["gameSeconds"] = Math.Round(bot.Frames * bot.dt, 1);
                o["log"] = new JArray(bot.Log.Skip(Math.Max(0, bot.Log.Count - (ok ? 3 : 14))));
                o["lines"] = s.Voice != null ? new JArray(s.Voice.Spoken) : null;
                return ok ? Expect(s, CraftQuality.Fine) : bot.Error;
            }
            string Settled(AssemblySession s, JObject o, float score, CraftQuality want)
            {
                var bot = new AssemblyBot(s, false);
                if (!bot.PlayThrough(0)) return bot.Error;
                o["byHand"] = bot.Log.Count;
                if (!s.DevFinish(score)) return "DevFinish did not finish the job";
                return Expect(s, want);
            }
            foreach (var j in Jobs())
            {
                if (only != null && j.assembly != only) continue;
                Run(j, "Fine: whole job, mouse", (s, o) => Whole(s, o, false));
                Run(j, "Fine: whole job, keyboard", (s, o) => Whole(s, o, true));
                Run(j, "Standard: first stage by hand, the rest at 0.70", (s, o) => Settled(s, o, .70f, CraftQuality.Standard));
                // a short job's first stage is a large share of it (the plate's three strikes are 3 of 8.25), so the rest is settled lower than
                // the vest's 0.30 for a Rough
                Run(j, "Rough: first stage by hand, the rest at 0.15", (s, o) => Settled(s, o, .15f, CraftQuality.Rough));
                if (Recoveries.TryGetValue(j.assembly, out var rec))
                    Run(j, $"a {rec.fault} opens {rec.recovery}, then the job finishes", (s, o) =>
                    {
                        if (rec.grant.Length > 0) s.DevGrant(rec.grant, .95f);
                        var bot = new AssemblyBot(s, false);
                        if (!bot.PlayUntil(rec.until)) return bot.Error;
                        // a fault the job forgives once (the drill's bind, after: 2) is raised until its recovery opens
                        for (int n = 0; n < 3 && s.Job.State(rec.recovery) != AssemblyStepState.Available; n++)
                            if (!s.DevFault(rec.step, rec.fault)) return "the fault was refused";
                        if (s.Job.State(rec.recovery) != AssemblyStepState.Available) return rec.recovery + " did not open (" + s.Job.State(rec.recovery) + ")";
                        bot = new AssemblyBot(s, false);
                        return bot.PlayJob() ? (s.LastResult.faults < 1 ? "the fault was not counted" : null) : bot.Error;
                    });
            }
            if (only == null) results.Add(CoverCheck(ref failed));
            var report = new JObject { ["failed"] = failed, ["scenarios"] = results.Count, ["results"] = results };
            WriteEvidence(only == null ? "selftest.json" : "selftest-" + only + ".json", report);
            if (failed > 0) throw new Exception(failed + " self-test scenario(s) failed: see " + Path.Combine(Evidence, "selftest.json"));
            return new JObject { ["failed"] = failed, ["scenarios"] = results.Count };
        }

        /// A job opened over Brann's bench hides his bench's parts and shows its own; closed, the reverse.
        static JObject CoverCheck(ref int failed)
        {
            var o = new JObject { ["name"] = "cover: a job open over Brann's bench hides his parts, closed shows them again" };
            var brannPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(AssemblyBenchInstall20261120.PrefabPath);
            var j = Jobs()[0]; var jobPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(j));
            GameObject b = null, k = null; string error = null;
            try
            {
                if (!brannPrefab || !jobPrefab) throw new Exception("prefabs missing");
                b = UnityEngine.Object.Instantiate(brannPrefab); k = UnityEngine.Object.Instantiate(jobPrefab);
                var brann = b.GetComponent<AssemblySession>(); var job = k.GetComponent<AssemblySession>();
                job.secondary = true; job.partsOnlyWhenOpen = true; job.covers = brann;
                brann.UpdateTable(false); job.UpdateTable(false);
                if (brann.PartsHidden) error = "Brann's bench hidden with nothing open";
                else if (!job.PartsHidden) error = "the closed job's parts are shown";
                else
                {
                    AssemblyCraftLink.ForgetDetached();
                    if (!job.Open(true)) error = "the job did not open";
                    else
                    {
                        brann.UpdateTable(false); job.UpdateTable(true);
                        if (!brann.PartsHidden) error = "Brann's bench still shown under the open job";
                        else if (job.PartsHidden) error = "the open job's parts are hidden";
                        else
                        {
                            job.Close(false); brann.UpdateTable(false); job.UpdateTable(false);
                            if (brann.PartsHidden) error = "Brann's bench still hidden after the job closed";
                            else if (!job.PartsHidden) error = "the closed job's parts still shown";
                        }
                    }
                }
            }
            catch (Exception e) { error = e.GetType().Name + ": " + e.Message; }
            finally { if (k) UnityEngine.Object.DestroyImmediate(k); if (b) UnityEngine.Object.DestroyImmediate(b); }
            o["ok"] = error == null; if (error != null) { o["error"] = error; failed++; }
            return o;
        }

        // ------------------------------------------------------------------ the scene
        sealed class Found { public UnityEngine.SceneManagement.Scene scene; public GameObject steadyRoot, root; public AssemblySession steady; public InteriorLighting light; public List<string> bad = new List<string>(); }
        static Found Read(UnityEngine.SceneManagement.Scene scene)
        {
            var c = new Found { scene = scene };
            c.steadyRoot = scene.GetRootGameObjects().FirstOrDefault(g => g.name == AssemblyBenchInstall20261120.RootName);
            c.root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            c.steady = c.steadyRoot ? c.steadyRoot.GetComponent<AssemblySession>() : null;
            if (!c.steady || !c.steady.bench) c.bad.Add("no Steady Hands bench session at the scene root " + AssemblyBenchInstall20261120.RootName);
            else if (c.steady.bench.stationId != Station || c.steady.secondary || c.steady.partsOnlyWhenOpen || c.steady.sharesTable || c.steady.covers)
                c.bad.Add("the Steady Hands bench is not as installed (station, or a shared-table field set on it)");
            c.light = c.steadyRoot ? UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include).FirstOrDefault(i => i.interiorRoots.Contains(c.steadyRoot.transform)) : null;
            if (!c.light) c.bad.Add("no InteriorLighting holds the Steady Hands bench");
            return c;
        }
        static JObject LoadState() => File.Exists(StatePath) ? JObject.Parse(File.ReadAllText(StatePath)) : new JObject();

        static object Install()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Read(scene); var state = LoadState();
            if (c.bad.Count > 0) throw new Exception("refused: " + string.Join("; ", c.bad));
            bool installedHere = state["installed"]?.Type == JTokenType.Boolean && (bool)state["installed"];
            if (c.root && !installedHere) throw new Exception("refused: " + RootName + " is in the scene but state.json does not say this pass put it there");
            if (c.root) { c.light.interiorRoots = c.light.interiorRoots.Where(t => t && t != c.root.transform).ToArray(); UnityEngine.Object.DestroyImmediate(c.root); }
            var root = new GameObject(RootName).transform;
            root.SetPositionAndRotation(c.steadyRoot.transform.position, c.steadyRoot.transform.rotation);
            var made = new JArray();
            foreach (var j in Jobs())
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(j)) ?? throw new Exception("no " + PrefabPath(j));
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                go.transform.SetParent(root, false); go.name = j.prefab;
                go.transform.SetPositionAndRotation(c.steadyRoot.transform.position, c.steadyRoot.transform.rotation);
                go.transform.localScale = c.steadyRoot.transform.lossyScale;
                var ab = go.GetComponent<AssemblyBench>(); var s = go.GetComponent<AssemblySession>();
                ab.stationId = Station; Moved(ab);
                s.secondary = true; s.partsOnlyWhenOpen = true; s.covers = c.steady; s.session = c.steady.session; Moved(s); Moved(go.transform);
                made.Add(new JObject { ["job"] = j.assembly, ["path"] = PathOf(go.transform) });
            }
            c.light.interiorRoots = c.light.interiorRoots.Where(t => t).Append(root).Distinct().ToArray(); EditorUtility.SetDirty(c.light);
            state["installed"] = true; state["when"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm"); state["interiorLighting"] = PathOf(c.light.transform);
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new JObject { ["root"] = RootName, ["benches"] = made, ["interiorLighting"] = PathOf(c.light.transform) };
        }
        static void Moved(UnityEngine.Object o) { EditorUtility.SetDirty(o); if (PrefabUtility.IsPartOfPrefabInstance(o)) PrefabUtility.RecordPrefabInstancePropertyModifications(o); }

        static object Verify()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Read(scene); var problems = new List<string>(c.bad); var rows = new JArray();
            var catalog = AssetDatabase.LoadAssetAtPath<CraftingCatalog>(CatalogPath);
            if (!c.root) problems.Add("no scene root " + RootName);
            else
            {
                if (c.light && !c.light.interiorRoots.Contains(c.root.transform)) problems.Add(RootName + " is not lit as the salvage shop's interior");
                foreach (var j in Jobs())
                {
                    var t = c.root.transform.Find(j.prefab); var row = new JObject { ["job"] = j.assembly };
                    if (!t) { problems.Add("no bench " + j.prefab); continue; }
                    var s = t.GetComponent<AssemblySession>(); var ab = t.GetComponent<AssemblyBench>();
                    var src = PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject);
                    if (!src || AssetDatabase.GetAssetPath(src) != PrefabPath(j)) problems.Add(j.prefab + " is not an instance of " + PrefabPath(j));
                    if (!ab || !ab.recipe || ab.recipe.Id != j.assembly) problems.Add(j.prefab + " does not hold " + j.assembly);
                    if (ab && ab.stationId != Station) problems.Add(j.prefab + " is at " + ab?.stationId);
                    if (!s || !s.secondary || !s.partsOnlyWhenOpen || s.covers != c.steady || s.sharesTable) problems.Add(j.prefab + ": secondary / partsOnlyWhenOpen / covers not as installed");
                    if (s && c.steady && s.session != c.steady.session) problems.Add(j.prefab + " has another GameSession than Brann's bench");
                    if (!t.gameObject.activeInHierarchy) problems.Add(j.prefab + " is inactive (the crafting system would not find the bench)");
                    if (Vector3.Distance(t.position, c.steadyRoot.transform.position) > .001f || Quaternion.Angle(t.rotation, c.steadyRoot.transform.rotation) > .1f) problems.Add(j.prefab + " is not at the Steady Hands bench's pose");
                    var r = catalog ? catalog.recipes.FirstOrDefault(x => x.id == j.recipe) : null;
                    if (r == null || r.assembly != j.assembly || r.stationId != Station) problems.Add(j.recipe + ": assembly or station not set for this bench");
                    var data = ab && ab.recipe ? ab.recipe.data : null; var v = data != null ? data.Validate() : new List<string> { "no data" };
                    if (v.Count > 0) problems.Add(j.assembly + ": " + string.Join("; ", v));
                    row["path"] = PathOf(t); row["actions"] = data?.Steps.Where(x => !x.recovery).Sum(x => x.actions.Length); row["stages"] = data?.stages.Length;
                    rows.Add(row);
                }
                // nothing else opens these jobs: one bench per assembly in the scene
                var all = UnityEngine.Object.FindObjectsByType<AssemblyBench>(FindObjectsInactive.Include).Where(x => x.recipe).GroupBy(x => x.recipe.Id).Where(g => g.Count() > 1).Select(g => g.Key).ToList();
                if (all.Count > 0) problems.Add("more than one bench for " + string.Join(", ", all));
            }
            var sessions = UnityEngine.Object.FindObjectsByType<AssemblySession>(FindObjectsInactive.Include);
            if (sessions.Count(x => !x.secondary) != 1) problems.Add("Brann's Steady Hands bench is not the only primary bench session");
            var report = new JObject { ["problems"] = new JArray(problems), ["benches"] = rows };
            WriteEvidence("verify.json", report);
            if (problems.Count > 0) throw new Exception("verify: " + string.Join("; ", problems));
            return report;
        }

        static object Rollback()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == RootName);
            int lit = 0;
            foreach (var il in UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include))
                if (root && il.interiorRoots.Contains(root.transform)) { il.interiorRoots = il.interiorRoots.Where(t => t && t != root.transform).ToArray(); EditorUtility.SetDirty(il); lit++; }
            if (root) UnityEngine.Object.DestroyImmediate(root);
            var state = LoadState(); state["installed"] = false; state["rolledBack"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm");
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { removed = root != null, interiorLightingEntries = lit };
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            string steps = i >= 0 && i + 1 < args.Length ? args[i + 1] : "greybox,recipes,audio,prefabs,selftest";
            try
            {
                foreach (var name in steps.Split(','))
                {
                    object result = name switch
                    {
                        "greybox" => Greybox(),
                        "recipes" => Recipes(),
                        "audio" => Audio(),
                        "prefabs" => Prefabs(),
                        "selftest" => SelfTest(),
                        "install" => Install(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ when name.StartsWith("selftest:") => SelfTest(name.Substring(9)),
                        _ => throw new Exception("unknown step " + name),
                    };
                    Debug.Log("BrannJobsPass20261124 " + name + ": " + JsonConvert.SerializeObject(result));
                    if (!name.StartsWith("selftest") && name != "verify") WriteEvidence(name + ".json", result);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
        [MenuItem("Athen Hill/Brann bench jobs (24 Nov 2026)/Build")] public static void MenuBuild() { foreach (Func<object> step in new Func<object>[] { Greybox, Recipes, Audio, Prefabs }) Debug.Log(JsonConvert.SerializeObject(step())); }
        [MenuItem("Athen Hill/Brann bench jobs (24 Nov 2026)/Self-test")] public static void MenuSelfTest() => Debug.Log(JsonConvert.SerializeObject(SelfTest()));
    }
}
#endif
