#!/usr/bin/env python3
"""Put the phase 3 bench art on Torr's two benches (23 Nov 2026). Offline and idempotent; run after ../install.sh.

  python3 art/armour_crafting_20261122/phase3/art/fix/apply.py [--root REPO_OR_COPY] [--check]

1. The forge heat (art open problem 1). AssemblyParam's glow drives a Bench Surface material's own emission
   (_BenchEmission). On that shader, _EmissionColor is the bench's hover rim, so heat used to show as a rim. Other
   materials (the greybox stand-ins' URP Lit) keep _EmissionColor. The property is chosen once per renderer.
   VestBenchPass `surfaces` draws the coals' ember material cold (_BenchEmission black, _EMISSION and the ember map on), so
   the coals are dark until the heat param lights them, and dark again when it falls.
2. The crack (art open problem 2). The vest art's front plate `vest_cracked_plate` is sound. Its crack and the proof
   dent are a child mesh `vest_cracked_plate_crack`, which is not a part. VestBenchPass `prefabs` switches it off on the
   vest job's bench and leaves it on on the repair's. No node, pivot, parts.json or layout.json change.
3. VestBenchPass20261122 (both copies):
   - vest and armourfix come from Art/Bench/<Family>/<family>.glb, not greybox; fixtures and tools stay the Steady Hands
     stand-ins;
   - a new `surfaces` step makes the Bench Surface materials;
   - `prefabs` puts every vest and armourfix renderer on its surface. Torr's benches have no BenchLook to do it at runtime,
     as Brann's has.
   The coordinator's `audio = ...` line (Torr's tables) is not touched.
4. Tests/Editor/ArmourBenchArtTests.cs: the glow drives _BenchEmission on Bench Surface and _EmissionColor elsewhere; the
   built prefabs (after the chain's `prefabs` step) have the art on Bench Surface, cold coals with an ember map, and the
   crack on the repair's bench only.
Stops before writing anything if an anchor is not found exactly once.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
PASSES = [A + 'Editor/VestBenchPass20261122.cs', 'art/armour_crafting_20261122/phase3/unity/VestBenchPass20261122.cs.txt']

PARAM = [
    ('        static readonly int Emission = Shader.PropertyToID("_EmissionColor");\n',
     '        static readonly int Emission = Shader.PropertyToID("_EmissionColor"), BenchEmission = Shader.PropertyToID("_BenchEmission");\n'
     '        int glowId = -1;\n'
     '        /// The colour a glow drives: on a Bench Surface material its own emission (_BenchEmission; there _EmissionColor is the\n'
     '        /// bench\'s hover rim), on anything else _EmissionColor (the greybox stand-ins). Armour phase 3: the forge\'s coals.\n'
     '        public static int GlowProperty(Renderer r)\n'
     '        {\n'
     '            if (r) foreach (var m in r.sharedMaterials) if (m && m.HasProperty(BenchEmission)) return BenchEmission;\n'
     '            return Emission;\n'
     '        }\n',
     'GlowProperty(Renderer r)'),
    ('glow.GetPropertyBlock(block); block.SetColor(Emission, glowColor * v); glow.SetPropertyBlock(block);',
     'if (glowId < 0) glowId = GlowProperty(glow);\n'
     '                glow.GetPropertyBlock(block); block.SetColor(glowId, glowColor * v); glow.SetPropertyBlock(block);',
     'block.SetColor(glowId, glowColor * v)'),
]

ART_BLOCK = r'''        // ------------------------------------------------------------------ real art (phase3/art, 23 Nov 2026)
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

        /// The model's materials on the renderers of the parts a param glows (grey.glow: armourfix.coals), and whether some
        /// other part uses one of them too (a driven material is drawn dark, so it may only be on what the param lights).
        static HashSet<string> Driven(GameObject model, JObject parts, List<string> problems, string family)
        {
            var glowing = new HashSet<string>(((JArray)(parts["params"] ?? new JArray())).Select(p => (string)p["grey"]?["glow"]).Where(x => !string.IsNullOrEmpty(x)));
            var nodeToPart = ((JArray)parts["parts"]).ToDictionary(e => (string)e["node"], e => (string)e["id"]);
            var on = new Dictionary<string, HashSet<string>>();
            foreach (var r in model.GetComponentsInChildren<Renderer>(true))
            {
                string id = null; for (var t = r.transform; t && id == null; t = t.parent) nodeToPart.TryGetValue(t.name, out id);
                if (id == null) continue;
                foreach (var m in r.sharedMaterials) if (m) { if (!on.TryGetValue(m.name, out var s)) on[m.name] = s = new HashSet<string>(); s.Add(id); }
            }
            var driven = new HashSet<string>(on.Where(kv => kv.Value.Overlaps(glowing)).Select(kv => kv.Key));
            return driven;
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
                var driven = Driven(model, parts, problems, family);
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
                    bool emissive = emission.maxColorComponent > 0 && emit, heat = emissive && driven.Contains(name), twoSided = jm["doubleSided"] != null && (bool)jm["doubleSided"];
                    if (driven.Contains(name) && !emissive) problems.Add($"{family}/{name}: on a glowing part but has no emission map: the heat would not show");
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
                report[family] = rows;
            }
            AssetDatabase.SaveAssets();
            report["problems"] = new JArray(problems);
            if (problems.Count > 0) { WriteEvidence("surfaces-failed.json", report); throw new Exception("surfaces: " + string.Join("; ", problems)); }
            return report;
        }

        /// After the kit builder: every renderer of a real family on its Bench Surface material (Torr's benches have no
        /// BenchLook to do it at runtime, as Brann's has), and the plate's crack shown on the repair's bench only.
        static JObject DressArt(GameObject bench, string recipeId)
        {
            int swapped = 0, drawn = 0; var missing = new SortedSet<string>();
            foreach (var r in bench.GetComponentsInChildren<Renderer>(true))
            {
                var part = r.GetComponentInParent<AssemblyPart>(true); if (!part) continue;
                string family = part.id.Contains(".") ? part.id.Substring(0, part.id.IndexOf('.')) : "";
                if (Array.IndexOf(ArtFamilies, family) < 0) continue;
                var mats = r.sharedMaterials; bool changed = false; drawn++;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (!mats[i]) continue;
                    var to = AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name));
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
            return new JObject { ["renderers"] = drawn, ["swapped"] = swapped, ["crackShown"] = show };
        }

'''

# 04:01 run: the coals' node carries two materials (the ash bed on M_armourfix, the lumps on M_armourfix_emissive), and the
# first version took every material on a glowing part as driven, so the ash bed failed "no emission map". Now a material is
# driven only if it is emissive and on a glowing part; a glowing part needs at least one such material, and a driven
# material may not be on a part its param does not light. ART_BLOCK_V1 is what the 04:00 run applied (upgraded in place).
ART_BLOCK_V1 = ART_BLOCK
_OLD_DRIVEN = ART_BLOCK_V1[ART_BLOCK_V1.index('        /// The model\'s materials on the renderers of the parts a param glows'):ART_BLOCK_V1.index('        /// Bench Surface materials for the real families')]
_NEW_DRIVEN = """        /// The part ids of a family that a param glows (grey.glow: armourfix.coals).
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

"""
ART_BLOCK = ART_BLOCK_V1.replace(_OLD_DRIVEN, _NEW_DRIVEN)
_swaps = [
    ('                var driven = Driven(model, parts, problems, family);\n',
     '                var glowing = Glowing(parts); var used = MaterialParts(model, parts); var emissiveNames = new HashSet<string>();\n'),
    ('bool emissive = emission.maxColorComponent > 0 && emit, heat = emissive && driven.Contains(name), twoSided = jm["doubleSided"] != null && (bool)jm["doubleSided"];\n'
     '                    if (driven.Contains(name) && !emissive) problems.Add($"{family}/{name}: on a glowing part but has no emission map: the heat would not show");\n',
     'used.TryGetValue(name, out var usedBy); usedBy = usedBy ?? new HashSet<string>();\n'
     '                    bool emissive = emission.maxColorComponent > 0 && emit, heat = emissive && usedBy.Overlaps(glowing), twoSided = jm["doubleSided"] != null && (bool)jm["doubleSided"];\n'
     '                    if (emissive) emissiveNames.Add(name);\n'
     '                    // a material drawn dark for its param must not be on a part that param does not light: that part would never glow\n'
     '                    if (heat && !usedBy.IsSubsetOf(glowing)) problems.Add($"{family}/{name}: its emission is the heat\'s, but {string.Join(", ", usedBy.Except(glowing))} use it too and would stay dark");\n'),
    ('                report[family] = rows;\n',
     '                foreach (var g in glowing)\n'
     '                    if (!used.Any(kv => kv.Value.Contains(g) && emissiveNames.Contains(kv.Key))) problems.Add($"{family}: {g} glows with a param but none of its materials has an emission map: the heat would not show");\n'
     '                report[family] = rows;\n'),
]
for old, new in _swaps:
    assert ART_BLOCK.count(old) == 1, old[:60]
    ART_BLOCK = ART_BLOCK.replace(old, new)
assert 'Driven(' not in ART_BLOCK

PASS = [
    ('//  selftest  AssemblyBot plays each job in Edit Mode',
     '//  surfaces  (phase3/art, 23 Nov) Bench Surface materials for the real vest and armourfix families in Art/Bench/<Family>/\n'
     '//            Materials; the forge coals\' ember material is drawn cold and the heat param lights it. After phase3/art/install.sh.\n'
     '//            prefabs then builds vest and armourfix from their GLBs, puts their renderers on those materials, and shows the\n'
     '//            front plate\'s crack on the repair\'s bench only.\n'
     '//  selftest  AssemblyBot plays each job in Edit Mode',
     '//  surfaces  (phase3/art'),
    ('            foreach (var f in Families) spec.sources[f] = "greybox";\n',
     '            foreach (var f in Families) spec.sources[f] = "greybox";\n'
     '            foreach (var f in ArtFamilies) spec.sources[f] = File.Exists(ArtGlb(f)) ? ArtGlb(f) : throw new Exception("no " + ArtGlb(f) + ": run phase3/art/install.sh");   // the Blender families (phase3/art)\n',
     'foreach (var f in ArtFamilies) spec.sources[f]'),
    ('        // ------------------------------------------------------------------ prefabs\n',
     ART_BLOCK + '        // ------------------------------------------------------------------ prefabs\n',
     'static JObject DressArt(GameObject bench'),
    (ART_BLOCK_V1, ART_BLOCK, 'static HashSet<string> Glowing(JObject parts)'),   # the 04:00 run's version, upgraded
    ('                go.name = id == "assembly_field_vest" ? "Vest bench" : "Vest service bench";\n',
     '                go.name = id == "assembly_field_vest" ? "Vest bench" : "Vest service bench";\n'
     '                var art = DressArt(go, id);\n',
     'var art = DressArt(go, id);'),
    ('["placesFromLayout"] = bind.fallbackPlaces.Count });',
     '["placesFromLayout"] = bind.fallbackPlaces.Count, ["art"] = art });',
     '["art"] = art });'),
    ('                        "prefabs" => Prefabs(),\n',
     '                        "surfaces" => Surfaces(),\n                        "prefabs" => Prefabs(),\n',
     '"surfaces" => Surfaces(),'),
    (': "greybox,recipes,prefabs,selftest";', ': "greybox,recipes,surfaces,prefabs,selftest";', '"greybox,recipes,surfaces,prefabs,selftest"'),
    ('new Func<object>[] { Greybox, RecipesStep, Prefabs }', 'new Func<object>[] { Greybox, RecipesStep, Surfaces, Prefabs }',
     '{ Greybox, RecipesStep, Surfaces, Prefabs }'),
]

TEST = '''using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Armour phase 3 bench art (art/armour_crafting_20261122/phase3/art/fix): the forge heat lights the coals' own emission on the
 /// Bench Surface (not the hover rim), stand-ins keep _EmissionColor; Torr's built benches draw the art on Bench Surface with
 /// cold coals, and the front plate's crack is on the repair's bench only.
 public class ArmourBenchArtTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  const string Surface="Athen Hill/Bench Surface";
  static readonly int BenchEmission=Shader.PropertyToID("_BenchEmission"),EmissionColor=Shader.PropertyToID("_EmissionColor");
  GameObject go; Material mat;
  [TearDown] public void TearDown(){if(go)Object.DestroyImmediate(go);if(mat)Object.DestroyImmediate(mat);}

  AssemblyParam Glowing(Shader shader,out MeshRenderer r)
  {
   Assert.That(shader,Is.Not.Null);
   go=new GameObject("coals");r=go.AddComponent<MeshRenderer>();mat=new Material(shader);r.sharedMaterial=mat;
   var p=go.AddComponent<AssemblyParam>();p.id="armourfix.heat";p.glow=r;p.glowColor=new Color(1.9f,.6f,.15f);
   return p;
  }
  static bool Has(Renderer r,int id){var b=new MaterialPropertyBlock();r.GetPropertyBlock(b);return b.HasColor(id);}
  static float Level(Renderer r,int id){var b=new MaterialPropertyBlock();r.GetPropertyBlock(b);var c=b.GetColor(id);return Mathf.Max(c.r,c.g,c.b);}

  [Test] public void HeatLightsTheBenchSurfacesOwnEmissionNotTheHoverRim()
  {
   var p=Glowing(AssetDatabase.LoadAssetAtPath<Shader>("Assets/AthenHill/Shaders/BenchSurface.shader"),out var r);
   p.Set(1);
   Assert.That(Level(r,BenchEmission),Is.GreaterThan(1f),"hot coals glow");
   Assert.That(Has(r,EmissionColor),Is.False,"_EmissionColor is the bench's hover rim on the Bench Surface: the heat must not use it");
   p.Set(.5f);
   float half=Level(r,BenchEmission);Assert.That(half,Is.GreaterThan(.2f).And.LessThan(1.5f),"half heat, half glow");
   p.Set(0);
   Assert.That(Level(r,BenchEmission),Is.EqualTo(0f).Within(1e-5f),"cold coals are dark");
  }

  [Test] public void AStandInStillGlowsThroughEmissionColor()
  {
   var p=Glowing(Shader.Find("Universal Render Pipeline/Lit"),out var r);
   p.Set(1);
   Assert.That(Level(r,EmissionColor),Is.GreaterThan(1f));
   Assert.That(Has(r,BenchEmission),Is.False);
  }

  static GameObject Prefab(string name){var g=AssetDatabase.LoadAssetAtPath<GameObject>(Dir+name+".prefab");Assert.That(g,Is.Not.Null,name);return g;}

  [Test] public void TheCrackIsOnTheRepairsBenchOnly()
  {
   foreach(var (name,shown) in new[]{("VestBenchStandIns",false),("VestServiceBenchStandIns",true)})
   {
    var crack=Prefab(name).GetComponentsInChildren<Transform>(true).Where(t=>t.name=="vest_cracked_plate_crack").ToArray();
    Assert.That(crack.Length,Is.EqualTo(1),name);
    Assert.That(crack[0].parent.name,Is.EqualTo("vest_cracked_plate"),name);
    Assert.That(crack[0].gameObject.activeSelf,Is.EqualTo(shown),name+(shown?": the repair strips a cracked plate":": the vest job's new vest has a sound plate"));
   }
  }

  [Test] public void TorrsBenchesDrawTheArtOnBenchSurfaceWithColdCoals()
  {
   foreach(var name in new[]{"VestBenchStandIns","VestServiceBenchStandIns"})
   {
    var root=Prefab(name);
    var parts=root.GetComponentsInChildren<AssemblyPart>(true).Where(p=>p.id.StartsWith("vest.")||p.id.StartsWith("armourfix.")).ToArray();
    Assert.That(parts.Length,Is.EqualTo(50),name+": 41 vest parts and 9 fixtures");
    foreach(var p in parts)foreach(var r in p.renderers)foreach(var m in r.sharedMaterials)
     Assert.That(m&&m.shader.name==Surface,Is.True,$"{name}: {p.id} renderer {r.name} is on {(m?m.shader.name:"no material")}");
    var heat=root.GetComponentsInChildren<AssemblyParam>(true).Single(p=>p.id=="armourfix.heat");
    Assert.That(heat.glow,Is.Not.Null,name+": the heat lights the coals");
    var ember=heat.glow.sharedMaterials.Where(m=>m&&m.IsKeywordEnabled("_EMISSION")).ToArray();
    Assert.That(ember.Length,Is.EqualTo(1),name+": one ember material on the coals");
    Assert.That(ember[0].GetTexture("_EmissionMap"),Is.Not.Null,name+": the embers have their map");
    var c=ember[0].GetColor("_BenchEmission");Assert.That(Mathf.Max(c.r,c.g,c.b),Is.EqualTo(0f),name+": the coals are drawn cold until the heat param lights them");
    Assert.That(AssemblyParam.GlowProperty(heat.glow),Is.EqualTo(BenchEmission),name);
   }
  }
 }
}
'''


def patch(text, edits, rel):
    for old, new, done in edits:
        if text.count(done) == 1:
            continue
        if text.count(old) != 1:
            sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
        text = text.replace(old, new)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[4])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out = {}
    jobs = [(A + 'Scripts/Assembly/AssemblyParam.cs', PARAM)] + [(p, PASS) for p in PASSES]
    for rel, edits in jobs:
        first = (args.root / rel).read_text()
        text = patch(first, edits, rel)
        if 'audio = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(recipeId == "assembly_field_vest"' in first and \
           first.count('audio = ') != text.count('audio = '):
            sys.exit('%s: the audio line would change' % rel)
        if text != first:
            out[rel] = text
    rel = A + 'Tests/Editor/ArmourBenchArtTests.cs'
    p = args.root / rel
    if not p.exists() or p.read_text() != TEST:
        out[rel] = TEST
    for rel in out:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if out else 0)
    for rel, text in out.items():
        (args.root / rel).write_text(text)
    print('%d file(s) changed' % len(out))


if __name__ == '__main__':
    main()
