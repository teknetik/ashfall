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

        public sealed class JobRow { public string recipe, assembly, family, prefab, bench = "brann", station = Station; public bool pistol; public bool Fab => bench == "fab"; public bool Torr => bench == "torr"; public bool Brann => bench == "brann"; public string[] families; public int actions, stages; }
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
            // a family Brann's bench does not list (Torr's armourfix) is its art when the art is installed, as Torr's benches have it
            if (said == null) return File.Exists(ArtGlb(family)) ? ArtGlb(family) : "greybox";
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
            if (j.family == "barrel" || j.family == "fab")
            {
                var nut = bench.Part(j.family + ".nut"); var mouth = bench.Marker("pistol.barrel/bore_mouth"); var frame = bench.Part("pistol.frame");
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
                if (j.Fab) FabRoles(go.GetComponent<AssemblyBench>()); else go.GetComponent<AssemblyBench>().stationId = j.station;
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
            ["assembly_barrel_bored_alloy"] = (new[] { "f0" }, "f1.bore:bore", "f1.bore", "bind", "f1.clear"),
            ["assembly_field_helmet"] = (new string[0], "h0.heat:heat", "h0.heat", "cold", "h0.reheat"),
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
                // the vest's 0.30 for a Rough (the helmet's dome is half of it: 0.05)
                Run(j, "Rough: first stage by hand, the rest at 0.05", (s, o) => Settled(s, o, .05f, CraftQuality.Rough));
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
            foreach (var j in Jobs().Where(x => x.Brann))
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
            var fab = InstallFab(scene, c, state); var torr = InstallTorr(scene, state);
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new JObject { ["root"] = RootName, ["benches"] = made, ["interiorLighting"] = PathOf(c.light.transform), ["fabrication"] = fab, ["torr"] = torr };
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
                foreach (var j in Jobs().Where(x => x.Brann))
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
            rows.Add(VerifyFab(scene, c, problems, catalog));
            rows.Add(VerifyTorr(scene, problems, catalog));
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
            var fabRoot = scene.GetRootGameObjects().FirstOrDefault(g => g.name == FabRoot);
            foreach (var il in UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include))
                if (fabRoot && il.interiorRoots.Contains(fabRoot.transform)) { il.interiorRoots = il.interiorRoots.Where(t => t && t != fabRoot.transform).ToArray(); EditorUtility.SetDirty(il); lit++; }
            if (fabRoot) UnityEngine.Object.DestroyImmediate(fabRoot);
            var torrRoot = scene.GetRootGameObjects().FirstOrDefault(g => g.name == TorrRoot);
            foreach (var il in UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include))
                if (torrRoot && il.interiorRoots.Contains(torrRoot.transform)) { il.interiorRoots = il.interiorRoots.Where(t => t && t != torrRoot.transform).ToArray(); EditorUtility.SetDirty(il); lit++; }
            if (torrRoot) UnityEngine.Object.DestroyImmediate(torrRoot);
            RemoveLandmark();
            var state = LoadState(); state["installed"] = false; state["rolledBack"] = DateTime.Now.ToString("yyyy-MM-dd HH:mm");
            File.WriteAllText(StatePath, state.ToString(Formatting.Indented));
            EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return new { removed = root != null, interiorLightingEntries = lit };
        }

        // ------------------------------------------------------------------ the fabrication bench (Carl, 24 Nov 2026 playtest)
        public const string FabRoot = "Fabrication bench";
        public const string FabStation = "station_fabrication_bench";
        const string FabLandmark = "bench_fabrication";
        const float Top = .8717f;
        /// The table's half size (bench frame: x along it, z towards the player) and where the player stands at it.
        static readonly Vector3 TableHalf = new Vector3(.72f, .45f, .37f);
        /// Candidate spots in the Salvage room, shop-local metres (the InteriorLighting's frame: +Z out to the avenue, floor at
        /// y 0.5): (x, z, yaw of the bench's front). The survey step (fab-survey.json, 24 Nov) found the west wall full of racks
        /// from the bay to the tool cart; the one clear run of wall is the rear wall between the compressor (x 0.42) and the
        /// wheel and tyre (x 2.45), in front of the closed rear door, facing into the room, beside Brann's bench (x -2.40..-0.20).
        static readonly Vector3[] FabSpots = { new Vector3(1.2f, -6.09f, 0), new Vector3(1.15f, -6.09f, 0), new Vector3(1.25f, -6.09f, 0), new Vector3(1.2f, -6.0f, 0) };
        const float FloorY = .5f;

        static void FabRoles(AssemblyBench b)
        {
            b.roles = new AssemblyBench.StationRoles
            {
                toolStore = "fab.toolrack", toolPrefix = "fab.", holder = "fab.none", holderSwivel = "fab.none", holderBase = "fab.none",
                testBoard = "fab.none/", schematic = "fab.schematic", workSurface = "fab.none", axisTool = "fab.pliers",
            };
            b.stationId = FabStation; EditorUtility.SetDirty(b);
        }

        /// Why the table can not stand at this pose (empty: clear): colliders and drawn things in its footprint, anything in the
        /// standing space in front of it, actors' points and walker routes near it, and the space in front of Brann's bench.
        static List<string> FabClear(UnityEngine.SceneManagement.Scene scene, Found c, Vector3 pos, Quaternion rot)
        {
            var bad = new List<string>();
            Physics.SyncTransforms();
            var tableC = pos + rot * new Vector3(0, TableHalf.y + .05f, 0); var tableH = TableHalf - new Vector3(.02f, .02f, .02f);
            var standC = pos + rot * new Vector3(0, .9f, .37f + .45f); var standH = new Vector3(.5f, .8f, .42f);
            var mine = scene.GetRootGameObjects().Where(g => g && (g.name == RootName || g.name == FabRoot)).Select(g => g.transform).ToArray();
            bool Mine(Transform t) => mine.Any(m => t.IsChildOf(m));
            foreach (var (centre, half, what) in new[] { (tableC, tableH, "the table"), (standC, standH, "the standing space") })
            {
                foreach (var col in Physics.OverlapBox(centre, half, rot, ~0, QueryTriggerInteraction.Ignore))
                    if (!Mine(col.transform)) bad.Add($"{what} meets collider {PathOf(col.transform)}");
                var box = new Bounds(centre, Vector3.zero);
                for (int i = 0; i < 8; i++) box.Encapsulate(centre + rot * Vector3.Scale(half, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
                {
                    if (!r.enabled || Mine(r.transform) || !r.bounds.Intersects(box)) continue;
                    var s = r.bounds.size; if (Mathf.Max(s.x, Mathf.Max(s.y, s.z)) > 3f) continue;   // the room's own shell (walls, floor, ceiling)
                    // only what really reaches into the box (the AABB test is loose for a turned box)
                    var local = Quaternion.Inverse(rot) * (r.bounds.ClosestPoint(centre) - centre);
                    if (Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z) bad.Add($"{what} meets {PathOf(r.transform)}");
                }
            }
            foreach (var a in UnityEngine.Object.FindObjectsByType<NpcAgent>(FindObjectsInactive.Include))
                if (Vector3.Distance(Flat(a.transform.position), Flat(pos)) < 1.6f) bad.Add("an NPC stands within 1.6 m: " + PathOf(a.transform));
            foreach (var w in UnityEngine.Object.FindObjectsByType<AmbientWalker>(FindObjectsInactive.Include))
                if (w.waypoints != null) foreach (var wp in w.waypoints) if (wp && Vector3.Distance(Flat(wp.position), Flat(pos)) < 2.5f) bad.Add("a walker's route passes within 2.5 m: " + PathOf(w.transform));
            var steadyFront = c.steady.bench.surface.position + c.steady.bench.surface.forward * .9f;
            var fl = Quaternion.Inverse(rot) * (steadyFront - tableC);
            if (Mathf.Abs(fl.x) < TableHalf.x + .45f && Mathf.Abs(fl.z) < TableHalf.z + .45f) bad.Add("too close to where the player stands at Brann's bench");
            return bad.Distinct().ToList();
        }
        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);

        static Transform Cube(Transform parent, string name, Vector3 centre, Vector3 size, Material m)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube); go.name = name; UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false); go.transform.localPosition = centre; go.transform.localScale = size;
            var r = go.GetComponent<Renderer>(); r.sharedMaterial = m; r.renderingLayerMask |= 1u << 7;
            return go.transform;
        }

        static JObject InstallFab(UnityEngine.SceneManagement.Scene scene, Found c, JObject state)
        {
            var old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == FabRoot);
            if (old)
            {
                if (state["fab"] == null) throw new Exception("refused: " + FabRoot + " is in the scene but state.json does not say this pass put it there");
                c.light.interiorRoots = c.light.interiorRoots.Where(t => t && t != old.transform).ToArray(); UnityEngine.Object.DestroyImmediate(old);
            }
            var j = Jobs().Single(x => x.Fab);
            var shop = c.light.transform; var tried = new JArray(); Vector3? at = null; Quaternion rot = Quaternion.identity;
            foreach (var s in FabSpots)
            {
                var p = shop.TransformPoint(new Vector3(s.x, FloorY, s.y)); var r = shop.rotation * Quaternion.Euler(0, s.z, 0);
                var why = FabClear(scene, c, p, r);
                tried.Add(new JObject { ["spot"] = new JArray(s.x, s.y, s.z), ["problems"] = new JArray(why) });
                if (why.Count == 0) { at = p; rot = r; break; }
            }
            if (at == null) { WriteEvidence("fab-spots.json", tried); throw new Exception("refused: no clear spot for the fabrication bench in the Salvage room (see fab-spots.json)"); }
            var root = new GameObject(FabRoot).transform; root.SetPositionAndRotation(at.Value, rot);
            // the table: a plain steel-framed bench with a timber top, its own collider
            var wood = AssemblyKitBuilder.GreyMaterial("wood", new Color(.42f, .3f, .19f), false); var steel = AssemblyKitBuilder.GreyMaterial("steel", new Color(.3f, .31f, .32f), false);
            var table = new GameObject("Table").transform; table.SetParent(root, false);
            Cube(table, "top", new Vector3(0, Top - .025f, 0), new Vector3(1.44f, .05f, .74f), wood);
            foreach (int sx in new[] { -1, 1 }) foreach (int sz in new[] { -1, 1 }) Cube(table, $"leg_{sx}{sz}", new Vector3(sx * .67f, (Top - .05f) / 2, sz * .32f), new Vector3(.05f, Top - .05f, .05f), steel);
            Cube(table, "shelf", new Vector3(0, .18f, 0), new Vector3(1.36f, .03f, .66f), steel);
            Cube(table, "backboard", new Vector3(0, Top + .25f, -.36f), new Vector3(1.44f, .5f, .02f), wood);
            var col = table.gameObject.AddComponent<BoxCollider>(); col.center = new Vector3(0, (Top + .5f) / 2, -.0f); col.size = new Vector3(1.44f, Top + .5f, .74f);
            // the barrel job's bench on it (its machines are on the table for good: parts always shown)
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(j)) ?? throw new Exception("no " + PrefabPath(j));
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene); go.name = j.prefab;
            go.transform.SetParent(root, false); go.transform.localPosition = Vector3.zero; go.transform.localRotation = Quaternion.identity;
            var ab = go.GetComponent<AssemblyBench>(); var sess = go.GetComponent<AssemblySession>();
            FabRoles(ab); Moved(ab);
            sess.secondary = true; sess.partsOnlyWhenOpen = false; sess.covers = null; sess.sharesTable = null; sess.session = c.steady.session; Moved(sess); Moved(go.transform);
            // the station: E at the bench (the Fabricator window, or the job when it is due)
            var station = new GameObject("Fabrication bench station").transform; station.SetParent(root, false); station.localPosition = new Vector3(0, 1.0f, .45f);
            var prompt = station.gameObject.AddComponent<WorldInteractable>(); prompt.prompt = "E · Fabrication bench"; prompt.range = 1.8f;
            var marker = station.gameObject.AddComponent<CraftingStationMarker>(); marker.stationId = FabStation; marker.session = c.steady.session ? c.steady.session : UnityEngine.Object.FindAnyObjectByType<GameSession>(FindObjectsInactive.Include);
            marker.title = "Fabrication bench"; marker.subtitle = "Fuse, bore, turn and fit metal parts";
            c.light.interiorRoots = c.light.interiorRoots.Where(t => t).Append(root).Distinct().ToArray(); EditorUtility.SetDirty(c.light);
            var bridge = UnityEngine.Object.FindAnyObjectByType<AthenDebugBridge>(FindObjectsInactive.Include);
            if (bridge && bridge.landmarks)
            {
                var lm = bridge.landmarks.Find(FabLandmark); if (!lm) { lm = new GameObject(FabLandmark).transform; lm.SetParent(bridge.landmarks, false); }
                lm.position = root.TransformPoint(new Vector3(0, 0, .95f)); EditorUtility.SetDirty(bridge.landmarks);
            }
            var spot = shop.InverseTransformPoint(at.Value);
            state["fab"] = new JObject { ["spot"] = new JArray(Math.Round(spot.x, 3), Math.Round(spot.z, 3)), ["tried"] = tried };
            return new JObject { ["root"] = FabRoot, ["shopLocal"] = new JArray(Math.Round(spot.x, 3), Math.Round(spot.y, 3), Math.Round(spot.z, 3)), ["tried"] = tried };
        }

        static void RemoveLandmark()
        {
            var bridge = UnityEngine.Object.FindAnyObjectByType<AthenDebugBridge>(FindObjectsInactive.Include);
            var lm = bridge && bridge.landmarks ? bridge.landmarks.Find(FabLandmark) : null;
            if (lm) { UnityEngine.Object.DestroyImmediate(lm.gameObject); EditorUtility.SetDirty(bridge.landmarks); }
        }

        static JObject VerifyFab(UnityEngine.SceneManagement.Scene scene, Found c, List<string> problems, CraftingCatalog catalog)
        {
            var j = Jobs().Single(x => x.Fab); var row = new JObject { ["job"] = j.assembly, ["bench"] = FabRoot };
            var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == FabRoot);
            if (!root) { problems.Add("no scene root " + FabRoot); return row; }
            var t = root.transform.Find(j.prefab);
            var ab = t ? t.GetComponent<AssemblyBench>() : null; var s = t ? t.GetComponent<AssemblySession>() : null;
            if (!ab || !ab.recipe || ab.recipe.Id != j.assembly) problems.Add(FabRoot + " has no bench for " + j.assembly);
            else
            {
                if (ab.stationId != FabStation || ab.roles.toolStore != "fab.toolrack") problems.Add(FabRoot + ": station or roles not set");
                if (!s || !s.secondary || s.partsOnlyWhenOpen || s.covers || s.sharesTable || (c.steady && s.session != c.steady.session)) problems.Add(FabRoot + ": session fields not as installed");
                var v = ab.recipe.data.Validate(); if (v.Count > 0) problems.Add(j.assembly + ": " + string.Join("; ", v));
                row["actions"] = ab.recipe.data.Steps.Where(x => !x.recovery).Sum(x => x.actions.Length); row["stages"] = ab.recipe.data.stages.Length;
            }
            var markers = UnityEngine.Object.FindObjectsByType<CraftingStationMarker>(FindObjectsInactive.Include).Where(m => m.stationId == FabStation).ToArray();
            if (markers.Length != 1 || !markers[0].enabled || !markers[0].gameObject.activeInHierarchy || !markers[0].GetComponent<WorldInteractable>() || !markers[0].session)
                problems.Add("not exactly one live " + FabStation + " marker with its prompt and session");
            var r = catalog ? catalog.recipes.FirstOrDefault(x => x.id == j.recipe) : null;
            if (r == null || r.stationId != FabStation || r.assembly != j.assembly) problems.Add(j.recipe + " is not made at the fabrication bench (jobs/apply_assembly.py)");
            if (c.light && !c.light.interiorRoots.Contains(root.transform)) problems.Add(FabRoot + " is not lit as the Salvage room's interior");
            var table = root.transform.Find("Table");
            if (!table || !table.GetComponent<BoxCollider>()) problems.Add(FabRoot + " has no table collider");
            else
            {
                // still clear of everything else in the room (another pass may have put something there since)
                var clear = FabClear(scene, c, root.transform.position, root.transform.rotation);
                if (clear.Count > 0) problems.Add("fabrication bench: " + string.Join("; ", clear));
            }
            row["shopLocal"] = c.light ? new JArray(c.light.transform.InverseTransformPoint(root.transform.position).x, c.light.transform.InverseTransformPoint(root.transform.position).z) : null;
            return row;
        }

        // ------------------------------------------------------------------ Torr's bench: the Field Helmet (24 Nov 2026)
        public const string TorrRoot = "Torr bench jobs";
        const string VestBenchPath = "Repairs armoury interior/Armour bench (vest)";
        const string TorrStation = "station_armour_bench";
        static AssemblySession VestBench(UnityEngine.SceneManagement.Scene scene)
        {
            var parts = VestBenchPath.Split('/'); var r = scene.GetRootGameObjects().FirstOrDefault(g => g.name == parts[0]);
            var t = r ? r.transform.Find(parts[1]) : null; return t ? t.GetComponent<AssemblySession>() : null;
        }
        static JObject InstallTorr(UnityEngine.SceneManagement.Scene scene, JObject state)
        {
            var vest = VestBench(scene) ?? throw new Exception("refused: no " + VestBenchPath + " (ArmourBenchInstall20261123 install)");
            if (vest.bench.stationId != TorrStation) throw new Exception("refused: the vest bench is not at " + TorrStation);
            var light = UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include).FirstOrDefault(i => i.interiorRoots.Contains(vest.transform))
                ?? throw new Exception("refused: no InteriorLighting holds Torr's vest bench");
            var old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == TorrRoot);
            if (old)
            {
                if (state["torr"] == null) throw new Exception("refused: " + TorrRoot + " is in the scene but state.json does not say this pass put it there");
                light.interiorRoots = light.interiorRoots.Where(t => t && t != old.transform).ToArray(); UnityEngine.Object.DestroyImmediate(old);
            }
            var root = new GameObject(TorrRoot).transform; root.SetPositionAndRotation(vest.transform.position, vest.transform.rotation);
            var made = new JArray();
            foreach (var j in Jobs().Where(x => x.Torr))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(j)) ?? throw new Exception("no " + PrefabPath(j));
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene); go.name = j.prefab;
                go.transform.SetParent(root, false); go.transform.SetPositionAndRotation(vest.transform.position, vest.transform.rotation);
                go.transform.localScale = vest.transform.lossyScale;
                var ab = go.GetComponent<AssemblyBench>(); var s = go.GetComponent<AssemblySession>();
                ab.stationId = TorrStation; ab.roles = vest.bench.roles; Moved(ab);
                s.secondary = true; s.partsOnlyWhenOpen = true; s.covers = vest; s.session = vest.session; Moved(s); Moved(go.transform);
                made.Add(new JObject { ["job"] = j.assembly, ["path"] = PathOf(go.transform) });
            }
            light.interiorRoots = light.interiorRoots.Where(t => t).Append(root).Distinct().ToArray(); EditorUtility.SetDirty(light);
            state["torr"] = new JObject { ["covers"] = VestBenchPath, ["interiorLighting"] = PathOf(light.transform) };
            return new JObject { ["root"] = TorrRoot, ["benches"] = made };
        }
        static JObject VerifyTorr(UnityEngine.SceneManagement.Scene scene, List<string> problems, CraftingCatalog catalog)
        {
            var row = new JObject { ["bench"] = TorrRoot };
            var vest = VestBench(scene); var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == TorrRoot);
            if (!vest || !root) { problems.Add("no " + (vest ? TorrRoot : VestBenchPath)); return row; }
            foreach (var j in Jobs().Where(x => x.Torr))
            {
                var t = root.transform.Find(j.prefab); var ab = t ? t.GetComponent<AssemblyBench>() : null; var s = t ? t.GetComponent<AssemblySession>() : null;
                if (!ab || !ab.recipe || ab.recipe.Id != j.assembly) { problems.Add(TorrRoot + " has no bench for " + j.assembly); continue; }
                if (ab.stationId != TorrStation || !s.secondary || !s.partsOnlyWhenOpen || s.covers != vest || s.sharesTable) problems.Add(j.prefab + ": station or session fields not as installed");
                if (Vector3.Distance(t.position, vest.transform.position) > .001f || Quaternion.Angle(t.rotation, vest.transform.rotation) > .1f) problems.Add(j.prefab + " is not at the vest bench's pose");
                var r = catalog ? catalog.recipes.FirstOrDefault(x => x.id == j.recipe) : null;
                if (r == null || r.stationId != TorrStation || r.assembly != j.assembly) problems.Add(j.recipe + " is not made at Torr's bench (jobs/apply_assembly.py)");
                var v = ab.recipe.data.Validate(); if (v.Count > 0) problems.Add(j.assembly + ": " + string.Join("; ", v));
                row[j.assembly] = ab.recipe.data.Steps.Where(x => !x.recovery).Sum(x => x.actions.Length);
            }
            if (!UnityEngine.Object.FindObjectsByType<InteriorLighting>(FindObjectsInactive.Include).Any(i => i.interiorRoots.Contains(root.transform))) problems.Add(TorrRoot + " is not lit as the armoury's interior");
            return row;
        }

        /// What stands in the Salvage room, shop-local (for choosing the fabrication bench's spot): every collider and every
        /// renderer smaller than 3 m inside the room's bounds, with its box; the steady bench's surface; the NPCs nearby.
        static object Survey()
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var c = Read(scene); var shop = c.light.transform; var room = c.light.localBounds; var rows = new JArray();
            Bounds Local(Bounds w) { var b = new Bounds(shop.InverseTransformPoint(w.center), Vector3.zero); for (int i = 0; i < 8; i++) b.Encapsulate(shop.InverseTransformPoint(w.center + Vector3.Scale(w.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)))); return b; }
            JArray B(Bounds b) => new JArray(Math.Round(b.min.x, 2), Math.Round(b.min.y, 2), Math.Round(b.min.z, 2), Math.Round(b.max.x, 2), Math.Round(b.max.y, 2), Math.Round(b.max.z, 2));
            var big = new Bounds(room.center, room.size + Vector3.one * .2f);
            foreach (var col in UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsInactive.Exclude))
            { if (col.isTrigger) continue; var b = Local(col.bounds); if (big.Intersects(b) && Mathf.Max(b.size.x, b.size.z) < 3.5f) rows.Add(new JObject { ["kind"] = "collider", ["path"] = PathOf(col.transform), ["box"] = B(b) }); }
            foreach (var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            { if (!r.enabled) continue; var b = Local(r.bounds); if (big.Intersects(b) && Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)) < 3f && !PathOf(r.transform).StartsWith(RootName) && !PathOf(r.transform).StartsWith(AssemblyBenchInstall20261120.RootName)) rows.Add(new JObject { ["kind"] = "renderer", ["path"] = PathOf(r.transform), ["box"] = B(b) }); }
            var o = new JObject { ["room"] = B(room), ["steadySurface"] = new JArray(shop.InverseTransformPoint(c.steady.bench.surface.position).x, shop.InverseTransformPoint(c.steady.bench.surface.position).z),
                ["steadyForward"] = new JArray(shop.InverseTransformDirection(c.steady.bench.surface.forward).x, shop.InverseTransformDirection(c.steady.bench.surface.forward).z), ["things"] = rows };
            foreach (var a in UnityEngine.Object.FindObjectsByType<NpcAgent>(FindObjectsInactive.Include)) { var l = shop.InverseTransformPoint(a.transform.position); if (big.Contains(l)) o["npc_" + a.name] = new JArray(l.x, l.z); }
            WriteEvidence("fab-survey.json", o);
            return new { things = rows.Count };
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
                        "survey" => Survey(),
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
