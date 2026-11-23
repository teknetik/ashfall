// Armour phase 3, step 2 (art/armour_crafting_20261122/phase3/DESIGN.md section 6): the greybox vest benches.
// Kept out of Assets as .cs.txt; the main thread copies it to Assets/AthenHill/Editor/VestBenchPass20261122.cs.
//
//   Unity -batchmode -projectPath unity/AthenHill -executeMethod AthenHill.Editor.VestBenchPass20261122.RunBatch \
//         -- --steps greybox,recipes,prefabs,selftest
//
//  greybox   copies phase3/data/vest.parts.json and armourfix.parts.json into Data/Assembly/Greybox/
//  recipes   assembly_field_vest.asset and assembly_field_vest_service.asset from phase3/data/steps.json (Validate must be empty)
//  prefabs   VestBenchStandIns.prefab and VestServiceBenchStandIns.prefab: fixtures + tools (the Steady Hands stand-ins as they
//            are) + vest + armourfix, laid out by phase3/data/layout.json[recipe id]. One bench object per recipe: AssemblyBench
//            holds one recipe and its layout's homes differ (the service job starts from a finished vest).
//  surfaces  (phase3/art, 23 Nov) Bench Surface materials for the real vest and armourfix families in Art/Bench/<Family>/
//            Materials; the forge coals' ember material is drawn cold and the heat param lights it. After phase3/art/install.sh.
//            prefabs then builds vest and armourfix from their GLBs, puts their renderers on those materials, and shows the
//            front plate's crack on the repair's bench only.
//            (phase3/art/fix/sh_real.py) fixtures and tools are the real Steady Hands models where its sources.json says so,
//            on its own Bench Surface materials; only the ids they lack (the schematic rows) stay stand-ins.
//  selftest  AssemblyBot plays each job in Edit Mode: Fine (the bot's own hands), Standard and Rough (the bot lays out the
//            first stage, DevFinish settles the rest at a score), and the leave-and-return of the vest job.
// Writes unity/evidence/armour_crafting/20261122/phase3/<step>.json. Touches nothing of Steady Hands' own assets except that
// the kit builder re-saves the fixtures and tools greybox meshes (same shapes, same sub-asset names: check the diff is empty).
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
    public static class VestBenchPass20261122
    {
        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, "../../.."));
        static string DataSrc => Path.Combine(Repo, "art/armour_crafting_20261122/phase3/data");
        static string Evidence => Path.Combine(Repo, "unity/evidence/armour_crafting/20261122/phase3");
        public static readonly string[] Families = { "fixtures", "tools", "vest", "armourfix" };
        public static readonly string[] Recipes = { "assembly_field_vest", "assembly_field_vest_service" };
        public static string RecipePath(string id) => AssemblyKitBuilder.DataDir + id + ".asset";
        public static string PrefabPath(string id) => AssemblyKitBuilder.DataDir + (id == "assembly_field_vest" ? "VestBenchStandIns.prefab" : "VestServiceBenchStandIns.prefab");
        const string MixerPath = "Assets/AthenHill/Audio/City.mixer";
        const string StylePath = AssemblyKitBuilder.DataDir + "AssemblyHud.uss";

        static void WriteEvidence(string name, object value) { Directory.CreateDirectory(Evidence); File.WriteAllText(Path.Combine(Evidence, name), JsonConvert.SerializeObject(value, Formatting.Indented)); }
        static T LoadOrCreate<T>(string path) where T : ScriptableObject
        {
            var a = AssetDatabase.LoadAssetAtPath<T>(path);
            if (!a) { Directory.CreateDirectory(Path.GetDirectoryName(path)); a = ScriptableObject.CreateInstance<T>(); AssetDatabase.CreateAsset(a, path); }
            return a;
        }
        static string Sha1(string text) { using (var sha = System.Security.Cryptography.SHA1.Create()) return string.Concat(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(text)).Select(b => b.ToString("x2"))); }

        // ------------------------------------------------------------------ greybox families
        static object Greybox()
        {
            var done = new List<string>();
            foreach (var family in new[] { "vest", "armourfix" })
            {
                string from = Path.Combine(DataSrc, family + ".parts.json"), to = AssemblyKitBuilder.GreyDir + family + ".parts.json";
                string text = File.ReadAllText(from); JObject.Parse(text);
                if (!File.Exists(to) || File.ReadAllText(to) != text) { File.WriteAllText(to, text); AssetDatabase.ImportAsset(to); done.Add(to); }
            }
            return new { copied = done };
        }

        // ------------------------------------------------------------------ recipes
        static object RecipesStep()
        {
            var list = JArray.Parse(File.ReadAllText(Path.Combine(DataSrc, "steps.json")));
            var outp = new JArray();
            foreach (JObject job in list)
            {
                string text = job.ToString(Formatting.None);
                var data = AssemblyRecipeData.FromJson(text);
                var problems = data.Validate();
                if (problems.Count > 0) throw new Exception(data.id + ": " + string.Join("; ", problems));
                if (Array.IndexOf(Recipes, data.id) < 0) throw new Exception("unexpected job " + data.id);
                var asset = LoadOrCreate<AssemblyRecipe>(RecipePath(data.id));
                asset.data = data; asset.sourceHash = Sha1(text);
                EditorUtility.SetDirty(asset);
                outp.Add(new JObject { ["asset"] = RecipePath(data.id), ["stages"] = data.stages.Length, ["steps"] = data.Steps.Count(), ["actions"] = data.Steps.Sum(s => s.actions.Length), ["hash"] = asset.sourceHash });
            }
            AssetDatabase.SaveAssets();
            // the recipe rows name these jobs (phase3/apply.py wrote the `assembly` field): check they agree
            var catalog = AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
            foreach (var (row, job) in new[] { ("recipe_field_vest", "assembly_field_vest"), ("recipe_field_vest_service", "assembly_field_vest_service") })
            {
                var r = catalog ? catalog.recipes.FirstOrDefault(x => x.id == row) : null;
                if (r == null || r.assembly != job) throw new Exception($"{row}.assembly should be {job} (run phase3/apply.py first)");
            }
            return outp;
        }

        // ------------------------------------------------------------------ real art (phase3/art, 23 Nov 2026)
        /// The vest and Torr's fixtures as Blender families (art/armour_crafting_20261122/phase3/art/README.md): a GLB and its
        /// parts.json under Art/Bench/<Family>/ (phase3/art/install.sh), nodes and helpers identical to the greybox they
        /// replace. fixtures and tools stay the Steady Hands stand-ins.
        public static readonly string[] ArtFamilies = { "vest", "armourfix" };
        const string ArtDir = "Assets/AthenHill/Art/Bench/";
        const string SurfaceShaderPath = "Assets/AthenHill/Shaders/BenchSurface.shader";
        /// The crack and proof dent of the vest's front plate: a child mesh of vest_cracked_plate, not a part. Shown on the
        /// repair's bench only (the vest job's finished vest has a sound plate).
        public const string CrackNode = "vest_cracked_plate_crack";
        static string Cap(string f) => char.ToUpperInvariant(f[0]) + f.Substring(1);
        public static string ArtGlb(string family) => ArtDir + Cap(family) + "/" + family + ".glb";
        public static string SurfacePath(string family, string material) => ArtDir + Cap(family) + "/Materials/" + material + ".mat";
        static float F(JToken t, float d) => t != null && t.Type != JTokenType.Null ? (float)t : d;
        static void Key(Material m, string keyword, bool on) { if (on) m.EnableKeyword(keyword); else m.DisableKeyword(keyword); }
        static JObject GlbJson(string assetPath)
        {
            using (var f = File.OpenRead(assetPath))
            using (var r = new BinaryReader(f))
            {
                if (r.ReadUInt32() != 0x46546C67) throw new Exception(assetPath + " is not a GLB");
                r.ReadUInt32(); r.ReadUInt32();
                int length = (int)r.ReadUInt32(); r.ReadUInt32();
                return JObject.Parse(System.Text.Encoding.UTF8.GetString(r.ReadBytes(length)));
            }
        }

        /// The part ids of a family that a param glows (grey.glow: armourfix.coals).
        static HashSet<string> Glowing(JObject parts) =>
            new HashSet<string>(((JArray)(parts["params"] ?? new JArray())).Select(p => (string)p["grey"]?["glow"]).Where(x => !string.IsNullOrEmpty(x)));
        /// Material name -> the parts whose renderers use it, by the model's own hierarchy (a renderer belongs to the nearest
        /// node above it that is a part; the coals' node carries the ash bed on M_armourfix and the lumps on the ember material).
        static Dictionary<string, HashSet<string>> MaterialParts(GameObject model, JObject parts)
        {
            var nodeToPart = ((JArray)parts["parts"]).ToDictionary(e => (string)e["node"], e => (string)e["id"]);
            var on = new Dictionary<string, HashSet<string>>();
            foreach (var r in model.GetComponentsInChildren<Renderer>(true))
            {
                string id = null; for (var t = r.transform; t && id == null; t = t.parent) nodeToPart.TryGetValue(t.name, out id);
                if (id == null) continue;
                foreach (var m in r.sharedMaterials) if (m) { if (!on.TryGetValue(m.name, out var s)) on[m.name] = s = new HashSet<string>(); s.Add(id); }
            }
            return on;
        }

        /// Bench Surface materials for the real families (the Steady Hands integration's surface, settings from its
        /// integration/look.json), one per GLB material, in Art/Bench/<Family>/Materials. An emissive material on a glowing
        /// part is drawn cold: its param lights it (AssemblyParam -> _BenchEmission). Re-run after a family is re-exported.
        static object Surfaces()
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(SurfaceShaderPath) ?? throw new Exception("missing " + SurfaceShaderPath);
            var cfg = (JObject)JObject.Parse(File.ReadAllText(Path.Combine(Repo, "art/steady_hands_bench_20261120/integration/look.json")))["surface"];
            var report = new JObject(); var problems = new List<string>();
            foreach (var family in ArtFamilies)
            {
                string glb = ArtGlb(family), partsPath = ArtDir + Cap(family) + "/" + family + ".parts.json";
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(glb) ?? throw new Exception("no model at " + glb + " (run phase3/art/install.sh)");
                var parts = JObject.Parse(File.ReadAllText(partsPath));
                var json = GlbJson(glb);
                var sources = AssetDatabase.LoadAllAssetsAtPath(glb).OfType<Material>().GroupBy(m => m.name).ToDictionary(g => g.Key, g => g.First());
                var glowing = Glowing(parts); var used = MaterialParts(model, parts); var emissiveNames = new HashSet<string>();
                var rows = new JArray();
                foreach (JObject jm in (JArray)(json["materials"] ?? new JArray()))
                {
                    string name = (string)jm["name"] ?? "";
                    if (!sources.TryGetValue(name, out var src)) { problems.Add($"{family}: the model's material '{name}' was not imported under that name"); continue; }
                    if ((string)jm["alphaMode"] == "BLEND" || (string)jm["alphaMode"] == "MASK") { problems.Add($"{family}/{name}: transparent or cut-out, not made here"); continue; }
                    Texture Tex(string prop) => src.HasProperty(prop) ? src.GetTexture(prop) : null;
                    var pbr = jm["pbrMetallicRoughness"] as JObject ?? new JObject();
                    Texture baseTex = Tex("baseColorTexture"), normal = Tex("normalTexture"), orm = Tex("metallicRoughnessTexture"), occ = Tex("occlusionTexture"), emit = Tex("emissiveTexture");
                    if (pbr["baseColorTexture"] != null && !baseTex) problems.Add($"{family}/{name}: base colour texture not found on the imported material");
                    if (jm["normalTexture"] != null && !normal) problems.Add($"{family}/{name}: normal texture not found on the imported material");
                    if (pbr["metallicRoughnessTexture"] != null && !orm) problems.Add($"{family}/{name}: metallic-roughness texture not found on the imported material");
                    if (occ && orm && occ != orm) problems.Add($"{family}/{name}: occlusion is not packed with roughness and metallic");
                    var bc = pbr["baseColorFactor"] as JArray; var baseColour = bc != null ? new Color((float)bc[0], (float)bc[1], (float)bc[2], (float)bc[3]).gamma : Color.white;
                    if (bc != null) baseColour.a = (float)bc[3];
                    float metallic = F(pbr["metallicFactor"], 1), roughness = F(pbr["roughnessFactor"], 1);
                    var ef = jm["emissiveFactor"] as JArray; float strength = F(jm["extensions"]?["KHR_materials_emissive_strength"]?["emissiveStrength"], 1);
                    var emission = ef != null ? new Color((float)ef[0], (float)ef[1], (float)ef[2]) * strength * F(cfg["emission"], 1) : Color.black; emission.a = 1;
                    used.TryGetValue(name, out var usedBy); usedBy = usedBy ?? new HashSet<string>();
                    bool emissive = emission.maxColorComponent > 0 && emit, heat = emissive && usedBy.Overlaps(glowing), twoSided = jm["doubleSided"] != null && (bool)jm["doubleSided"];
                    if (emissive) emissiveNames.Add(name);
                    // a material drawn dark for its param must not be on a part that param does not light: that part would never glow
                    if (heat && !usedBy.IsSubsetOf(glowing)) problems.Add($"{family}/{name}: its emission is the heat's, but {string.Join(", ", usedBy.Except(glowing))} use it too and would stay dark");
                    var st = baseTex && src.HasProperty("baseColorTexture_ST") ? src.GetVector("baseColorTexture_ST") : new Vector4(1, 1, 0, 0);

                    string path = SurfacePath(family, name);
                    var m = AssetDatabase.LoadAssetAtPath<Material>(path); bool made = !m;
                    if (!m) { Directory.CreateDirectory(Path.GetDirectoryName(path)); m = new Material(shader) { name = name }; AssetDatabase.CreateAsset(m, path); }
                    if (m.shader != shader) m.shader = shader;
                    m.SetTexture("_BaseMap", baseTex); m.SetColor("_BaseColor", baseColour);
                    m.SetTextureScale("_BaseMap", new Vector2(st.x, st.y)); m.SetTextureOffset("_BaseMap", new Vector2(st.z, st.w));
                    m.SetTexture("_BumpMap", normal); m.SetFloat("_BumpScale", F(jm["normalTexture"]?["scale"], 1) * F(cfg["normalScale"], 1)); Key(m, "_NORMALMAP", normal);
                    m.SetTexture("_BenchOrmMap", orm); m.SetFloat("_Metallic", metallic); m.SetFloat("_BenchRoughness", roughness);
                    m.SetFloat("_OcclusionStrength", occ ? F(jm["occlusionTexture"]?["strength"], 1) * F(cfg["occlusion"], 1) : 0);
                    // a driven emission keeps its map and keyword but no colour of its own: dark until the param lights it
                    m.SetTexture("_EmissionMap", emissive ? emit : null); m.SetColor("_BenchEmission", emissive && !heat ? emission : Color.black); Key(m, "_EMISSION", emissive);
                    m.SetColor("_EmissionColor", Color.black); m.SetColor("emissiveFactor", Color.black);
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                    m.SetFloat("_BenchRim", F(cfg["rim"], 1)); m.SetFloat("_BenchRimPower", F(cfg["rimPower"], 2)); m.SetFloat("_BenchRimFloor", F(cfg["rimFloor"], .2f));
                    m.SetFloat("_BenchWipeGrain", F(cfg["wipeGrain"], .35f)); m.SetFloat("_BenchWipeEdge", F(cfg["wipeEdge"], .14f)); Key(m, "_BENCH_WIPE", false);
                    m.SetTexture("_BenchDirtyBaseMap", null); m.SetTexture("_BenchDirtyNormalMap", null); m.SetTexture("_BenchDirtyOrmMap", null);
                    m.SetFloat("_Surface", 0); m.SetFloat("_Blend", 0); m.SetFloat("_Cull", twoSided ? (float)UnityEngine.Rendering.CullMode.Off : (float)UnityEngine.Rendering.CullMode.Back);
                    m.SetFloat("_AlphaClip", 0); m.SetFloat("_Cutoff", .5f); Key(m, "_ALPHATEST_ON", false);
                    m.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.One); m.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.Zero);
                    m.SetFloat("_SrcBlendAlpha", (float)UnityEngine.Rendering.BlendMode.One); m.SetFloat("_DstBlendAlpha", (float)UnityEngine.Rendering.BlendMode.Zero);
                    m.SetFloat("_ZWrite", 1); m.SetFloat("_BlendModePreserveSpecular", 1); m.SetFloat("_ReceiveShadows", 1);
                    Key(m, "_SURFACE_TYPE_TRANSPARENT", false); Key(m, "_ALPHAPREMULTIPLY_ON", false);
                    m.SetOverrideTag("RenderType", "Opaque"); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Geometry;
                    foreach (var pass in new[] { "ShadowCaster", "DepthOnly", "DepthNormals", "MotionVectors" }) m.SetShaderPassEnabled(pass, true);
                    m.enableInstancing = false;
                    EditorUtility.SetDirty(m);
                    rows.Add(new JObject { ["source"] = name, ["material"] = path, ["created"] = made, ["emission"] = emissive ? new JArray(emission.r, emission.g, emission.b) : null,
                        ["drivenByParam"] = heat, ["textures"] = new JObject { ["base"] = baseTex ? baseTex.name : null, ["normal"] = normal ? normal.name : null, ["orm"] = orm ? orm.name : null, ["emission"] = emit ? emit.name : null } });
                }
                foreach (var g in glowing)
                    if (!used.Any(kv => kv.Value.Contains(g) && emissiveNames.Contains(kv.Key))) problems.Add($"{family}: {g} glows with a param but none of its materials has an emission map: the heat would not show");
                report[family] = rows;
            }
            AssetDatabase.SaveAssets();
            report["problems"] = new JArray(problems);
            if (problems.Count > 0) { WriteEvidence("surfaces-failed.json", report); throw new Exception("surfaces: " + string.Join("; ", problems)); }
            return report;
        }

        /// The Steady Hands families Torr's benches share with Brann's, and the stand-ins their models lack (the stage-row
        /// strips of the schematic board, stand-ins on Brann's bench too). Anything else left greybox is refused.
        public static readonly string[] SteadyHandsFamilies = { "fixtures", "tools" };
        public static readonly string[] AllowedStandIns = { "fixtures.schematic_r0", "fixtures.schematic_r1", "fixtures.schematic_r2", "fixtures.schematic_r3",
            "fixtures.schematic_r4", "fixtures.schematic_r5", "fixtures.schematic_r6", "fixtures.schematic_r7" };
        static readonly string[] DressFamilies = { "vest", "armourfix", "fixtures", "tools" };
        /// Brann's bench's choice for a family (art/steady_hands_bench_20261120/data/sources.json): its GLB when "real" and
        /// present, else the stand-ins.
        static string SteadyHandsSource(string family)
        {
            var path = Path.Combine(Repo, "art/steady_hands_bench_20261120/data/sources.json");
            var said = File.Exists(path) ? (string)JObject.Parse(File.ReadAllText(path))[family] : null;
            return said == "real" && File.Exists(ArtGlb(family)) ? ArtGlb(family) : "greybox";
        }

        /// After the kit builder: every renderer of a real family on its Bench Surface material (Torr's benches have no
        /// BenchLook to do it at runtime, as Brann's has), and the plate's crack shown on the repair's bench only.
        static JObject DressArt(GameObject bench, string recipeId)
        {
            int swapped = 0, drawn = 0; var missing = new SortedSet<string>();
            var lampParts = new HashSet<string>((bench.GetComponent<AssemblyBench>()?.lamps ?? new AssemblyBench.Lamp[0]).Where(l => l != null).Select(l => l.part));
            var standIns = AssemblyKitBuilder.LastReport.standIns.SelectMany(kv => kv.Value).Where(x => !x.StartsWith("param ")).ToList();
            var unexpected = standIns.Where(x => Array.IndexOf(AllowedStandIns, x) < 0 && Array.IndexOf(ArtFamilies, x.Substring(0, Math.Max(0, x.IndexOf('.')))) < 0).ToList();
            if (unexpected.Count > 0) throw new Exception("stand-ins where a real model was expected: " + string.Join(", ", unexpected));
            foreach (var r in bench.GetComponentsInChildren<Renderer>(true))
            {
                var part = r.GetComponentInParent<AssemblyPart>(true); if (!part) continue;
                string family = part.id.Contains(".") ? part.id.Substring(0, part.id.IndexOf('.')) : "";
                if (Array.IndexOf(DressFamilies, family) < 0) continue;
                var mats = r.sharedMaterials; bool changed = false; drawn++;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (!mats[i]) continue;
                    // a bench lamp on the integration's lamp variant (no emission of its own; the bench's tint lights it), as BenchLook does on Brann's
                    var to = (lampParts.Contains(part.id) ? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name + "__lamp")) : null)
                        ?? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name));
                    if (!to) { if (mats[i].shader && mats[i].shader.name.Contains("glTF")) missing.Add(family + "/" + mats[i].name); continue; }   // the bench's own (ghost, line) are not the art's
                    if (to != mats[i]) { mats[i] = to; changed = true; }
                }
                if (changed) { r.sharedMaterials = mats; swapped++; }
            }
            if (missing.Count > 0) throw new Exception("no Bench Surface material for " + string.Join(", ", missing) + " (run the surfaces step)");
            if (drawn == 0) throw new Exception("no renderer of the real families on the bench (are the sources switched?)");
            var crack = bench.GetComponentsInChildren<Transform>(true).Where(t => t.name == CrackNode).ToArray();
            if (crack.Length != 1) throw new Exception($"{crack.Length} {CrackNode} on the bench: the vest art carries one, under vest_cracked_plate");
            bool show = recipeId == "assembly_field_vest_service";
            crack[0].gameObject.SetActive(show);
            return new JObject { ["renderers"] = drawn, ["swapped"] = swapped, ["crackShown"] = show, ["standIns"] = new JArray(standIns) };
        }

        // ------------------------------------------------------------------ prefabs
        static AssemblyKitBuilder.BenchSpec Spec(string recipeId)
        {
            var layouts = JObject.Parse(File.ReadAllText(Path.Combine(DataSrc, "layout.json")));
            var spec = new AssemblyKitBuilder.BenchSpec
            {
                layout = (JObject)layouts[recipeId] ?? throw new Exception("layout.json has no " + recipeId), families = Families,
                recipe = AssetDatabase.LoadAssetAtPath<AssemblyRecipe>(RecipePath(recipeId)),
                settings = AssetDatabase.LoadAssetAtPath<AssemblySettings>(AssemblyBenchInstall20261120.SettingsPath),
                audio = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(recipeId == "assembly_field_vest" ? "Assets/AthenHill/Data/Assembly/ArmourBenchAudioTable.asset" : "Assets/AthenHill/Data/Assembly/ArmourServiceAudioTable.asset"), // Torr's lines (phase3/voice/apply.py)
                hudStyle = AssetDatabase.LoadAssetAtPath<UnityEngine.UIElements.StyleSheet>(StylePath),
                mixer = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath)?.FindMatchingGroups("SFX").FirstOrDefault(),
            };
            if (!spec.recipe) throw new Exception("Run the recipes step first.");
            if (!spec.settings || !spec.audio) throw new Exception("The Steady Hands settings and audio table are missing (AssemblyBenchInstall20261120 install).");
            foreach (var f in Families) spec.sources[f] = "greybox";
            foreach (var f in ArtFamilies) spec.sources[f] = File.Exists(ArtGlb(f)) ? ArtGlb(f) : throw new Exception("no " + ArtGlb(f) + ": run phase3/art/install.sh");   // the Blender families (phase3/art)
            foreach (var f in SteadyHandsFamilies) spec.sources[f] = SteadyHandsSource(f);   // Brann's models (phase3/art/fix/sh_real.py)
            return spec;
        }
        static object Prefabs()
        {
            var outp = new JArray();
            foreach (var id in Recipes)
            {
                var spec = Spec(id); var go = AssemblyKitBuilder.BuildBench(spec);
                go.name = id == "assembly_field_vest" ? "Vest bench" : "Vest service bench";
                var art = DressArt(go, id);
                try
                {
                    PrefabUtility.SaveAsPrefabAsset(go, PrefabPath(id), out bool ok);
                    if (!ok) throw new Exception("Could not save " + PrefabPath(id));
                }
                finally { UnityEngine.Object.DestroyImmediate(go); }
                var bind = AssemblyKitBuilder.LastReport;
                var problems = spec.log.Where(l => l.Contains("not found") || l.Contains("missing") || l.Contains("no ") || l.Contains("unknown")).Concat(bind.problems).ToList();
                outp.Add(new JObject { ["recipe"] = id, ["prefab"] = PrefabPath(id), ["log"] = new JArray(spec.log), ["problems"] = new JArray(problems), ["shots"] = JObject.FromObject(bind.shots), ["placesFromLayout"] = bind.fallbackPlaces.Count, ["art"] = art });
                if (problems.Count > 0) throw new Exception(id + " bench build: " + string.Join("; ", problems));
            }
            AssetDatabase.SaveAssets();
            return outp;
        }

        // ------------------------------------------------------------------ self-test
        static object SelfTest()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var results = new JArray(); int failed = 0;
            void Run(string recipeId, string name, Func<AssemblySession, JObject, string> body)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(recipeId)) ?? throw new Exception("Build the prefabs first.");
                var go = UnityEngine.Object.Instantiate(prefab); var session = go.GetComponent<AssemblySession>();
                var o = new JObject { ["job"] = recipeId, ["name"] = name }; string error; AssemblyBot.Reaims.Clear();
                try { AssemblyCraftLink.ForgetDetached(); error = session.Open(true) ? body(session, o) : "the bench did not open"; }
                catch (Exception e) { error = e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault(); }
                o["ok"] = error == null; if (error != null) { o["error"] = error; failed++; }
                if (AssemblyBot.Reaims.Count > 0) o["reaims"] = new JArray(AssemblyBot.Reaims);
                if (session.LastResult != null) o["result"] = new JObject { ["quality"] = session.LastResult.quality.ToString(), ["score"] = session.LastResult.score, ["faults"] = session.LastResult.faults, ["seconds"] = session.LastResult.seconds };
                results.Add(o);
                session.Close(false); UnityEngine.Object.DestroyImmediate(go);
            }
            string Expect(AssemblySession s, CraftQuality want) =>
                s.LastResult == null ? "no result" : s.LastResult.quality != want ? $"finished {s.LastResult.quality} at {s.LastResult.score:0.000}, wanted {want}" : null;
            string Whole(AssemblySession s, JObject o, bool keys)
            {
                var bot = new AssemblyBot(s, keys); bool ok = bot.PlayJob();
                o["frames"] = bot.Frames; o["actions"] = bot.Log.Count; o["log"] = new JArray(bot.Log.Skip(Math.Max(0, bot.Log.Count - (ok ? 4 : 14))));
                o["lines"] = s.Voice != null ? new JArray(s.Voice.Spoken) : null;
                if (s.Job != null) o["stepsDoneBelow085"] = new JArray(s.Job.Recipe.Steps.Where(st => s.Job.ActionsDone(st.id) > 0 && s.Job.StepPrecision(st.id) < .85f).Select(st => $"{st.id} {s.Job.StepPrecision(st.id):0.00}"));
                return ok ? Expect(s, CraftQuality.Fine) : bot.Error;
            }
            string Settled(AssemblySession s, JObject o, float score, CraftQuality want)
            {
                var bot = new AssemblyBot(s, false);
                // the first stage by hand, so the bench is really played; a job of two stages or fewer (the plate repair)
                // settles from the start, because its first stage alone outweighs any score the rest can be given (22 Nov:
                // 53 % of the repair) and its by-hand play is the whole-job runs above
                int handStages = s.Job.Recipe.stages.Length <= 2 ? -1 : 0;
                if (!bot.PlayThrough(handStages)) return bot.Error;
                o["byHand"] = bot.Log.Count;
                if (!s.DevFinish(score)) return "DevFinish did not finish the job";
                return Expect(s, want);
            }
            foreach (var id in Recipes)
            {
                Run(id, "Fine: whole job, mouse", (s, o) => Whole(s, o, false));
                Run(id, "Fine: whole job, keyboard", (s, o) => Whole(s, o, true));
                Run(id, "Standard: first stage by hand (none on a short job), the rest at 0.70", (s, o) => Settled(s, o, .70f, CraftQuality.Standard));
                Run(id, "Rough: first stage by hand (none on a short job), the rest at 0.30", (s, o) => Settled(s, o, .30f, CraftQuality.Rough));
            }
            Run("assembly_field_vest", "leave and return", (s, o) =>
            {
                var bot = new AssemblyBot(s, false);
                if (!bot.PlayThrough(1)) return bot.Error;
                int done = s.Job.Recipe.Steps.Count(st => s.Job.IsDone(st.id));
                s.Close(true);
                if (!s.Open(true)) return "the bench did not reopen";
                if (s.Job.Recipe.Steps.Count(st => s.Job.IsDone(st.id)) != done) return "finished steps were lost on returning";
                if (s.bench.Part("vest.stock_c").place != "fixtures.bin/seat_scrap") return "the dead plate is not where it was left";
                o["doneSteps"] = done;
                bot = new AssemblyBot(s, false); return bot.PlayJob() ? null : bot.Error;
            });
            Run("assembly_field_vest", "a cold heat calls the reheat", (s, o) =>
            {
                s.DevGrant(new[] { "v0", "v1", "v2" }, .95f); var bot = new AssemblyBot(s, false);
                if (!bot.PlayUntil("v3.heat_front:heat")) return bot.Error;
                if (!s.DevFault("v3.heat_front", "cold")) return "the fault was refused";
                if (s.Job.State("v3.reheat_front") != AssemblyStepState.Available) return "the reheat did not open (" + s.Job.State("v3.reheat_front") + ")";
                return bot.PlayJob() ? null : bot.Error;
            });
            Run("assembly_field_vest", "riveting round the plate puckers it", (s, o) =>
            {
                s.DevGrant(new[] { "v0", "v1", "v2", "v3", "v4", "v5" }, .95f); var bot = new AssemblyBot(s, false);
                if (!bot.PlayUntil("v6.rivet_front:strike_1")) return bot.Error;
                if (s.Job.CanDo("v6.rivet_front", "strike_2")) return "rivet 2 can be struck before its cross partner";
                return bot.PlayJob() ? null : bot.Error;
            });
            var report = new JObject { ["failed"] = failed, ["results"] = results };
            WriteEvidence("selftest.json", report);
            if (failed > 0) throw new Exception(failed + " self-test scenario(s) failed: see " + Path.Combine(Evidence, "selftest.json"));
            return new { failed, scenarios = results.Count };
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            string steps = i >= 0 && i + 1 < args.Length ? args[i + 1] : "greybox,recipes,surfaces,prefabs,selftest";
            try
            {
                foreach (var name in steps.Split(','))
                {
                    object result = name switch
                    {
                        "greybox" => Greybox(),
                        "recipes" => RecipesStep(),
                        "surfaces" => Surfaces(),
                        "prefabs" => Prefabs(),
                        "selftest" => SelfTest(),
                        _ => throw new Exception("unknown step " + name),
                    };
                    Debug.Log("VestBenchPass20261122 " + name + ": " + JsonConvert.SerializeObject(result));
                    if (name != "selftest") WriteEvidence(name + ".json", result);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
        [MenuItem("Athen Hill/Vest bench (22 Nov 2026)/Build stand-ins")] public static void MenuBuild() { foreach (Func<object> step in new Func<object>[] { Greybox, RecipesStep, Surfaces, Prefabs }) Debug.Log(JsonConvert.SerializeObject(step())); }
        [MenuItem("Athen Hill/Vest bench (22 Nov 2026)/Self-test")] public static void MenuSelfTest() => Debug.Log(JsonConvert.SerializeObject(SelfTest()));
    }
}
#endif
