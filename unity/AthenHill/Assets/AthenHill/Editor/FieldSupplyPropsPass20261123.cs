using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace AthenHill.Editor
{
    /// <summary>
    /// 23 November 2026, playtest fix: Field Supply's stock and fittings rebuilt as modelled hero props (Carl: "Her shop
    /// items could use an overhaul in Blender, they are basic geometry"). Source and record:
    /// art/field_supply_20261005/props_20261123 (fs_props.py, README.md). The shop model is re-authored with
    /// props_20261123/author_field_supply.py (same anchors, record, hooks and colliders) and gains two parts,
    /// FieldSupply_InteriorFittings_LOD* and FieldSupply_InteriorLabels_LOD*; the prefab's LOD roots are instances of the
    /// model, so they appear there on import and FieldSupplyShopPass.Models() maps their materials.
    /// Steps (all -nographics):
    ///  materials  FSP_* materials in Art/FieldSupply/Props/Materials: Athen Hill/Masonry Lit clones of the hall's
    ///             painted steel / steel (moulded case plastics, gunmetal, teal and ochre paint, canvas and webbing on the
    ///             linen set) so bevels wear and grime at the edges only; FSP_CellCore (URP Lit, faint cyan emission);
    ///             FSP_Labels (URP Lit, alpha-clipped label atlas).
    ///  install    materials, then FieldSupplyShopPass.Models() only (re-imports the two models and patches
    ///             Prefabs/WardShops/FieldSupply.prefab; never its tamsin, packs or install steps).
    ///  verify     prefab and scene checks (parts present in both LODs, interior flags, no missing or unmapped materials,
    ///             record hooks unchanged) and FieldSupplyShopPass.Verify() for the walk paths and talk ranges
    ///             -> unity/evidence/field-supply/20261123-props/verify.json.
    ///  rollback   copies props_20261123/previous/ (5 Oct models and record) back and runs Models(); the new parts
    ///             disappear with the re-import. The FSP_* materials stay (unused).
    /// Batch: -executeMethod AthenHill.Editor.FieldSupplyPropsPass20261123.RunBatch --steps install,verify -nographics
    /// </summary>
    public static class FieldSupplyPropsPass20261123
    {
        const string ModelDir = "Assets/AthenHill/Art/WardShops/Models/";
        const string PrefabPath = "Assets/AthenHill/Prefabs/WardShops/FieldSupply.prefab";
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Dir = "Assets/AthenHill/Art/FieldSupply/Props/";
        const string MatDir = Dir + "Materials/";
        const string Src = "../../art/field_supply_20261005/props_20261123/";
        const string LabelsPath = Dir + "FSP_Labels.png";
        const string Evidence = "../evidence/field-supply/20261123-props/";
        const string HallTex = "Assets/AthenHill/Art/VanguardHall/Textures/";
        const string PaintedSteel = "Assets/AthenHill/Art/VanguardHall/Materials/VH_PaintedSteel.mat";
        const string Steel = "Assets/AthenHill/Art/VanguardHall/Materials/VH_Steel.mat";
        static readonly string[] NewParts = { "InteriorFittings", "InteriorLabels" };

        static Material Mat(string name, Func<Material> make, Action<Material> setup)
        {
            Directory.CreateDirectory(MatDir);
            var path = MatDir + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            bool created = !m;
            if (created) { m = make(); m.name = name; }
            setup(m);
            if (created) AssetDatabase.CreateAsset(m, path); else EditorUtility.SetDirty(m);
            return m;
        }
        static Texture2D T(string set, string kind)
        {
            var path = Directory.GetFiles(HallTex, set + "_" + kind + ".*").FirstOrDefault(f => !f.EndsWith(".meta"));
            return path == null ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(path.Replace('\\', '/'));
        }
        /// a Masonry Lit clone of a hall material, re-coloured; set = texture set (VH_Paint, VH_SheetSteel, VH_Linen)
        static Material Masonry(string name, string template, string set, Color c, float tileMetres, float smooth, float metal,
                                float edgeGrime = .45f, float topDust = .15f)
        {
            var t = AssetDatabase.LoadAssetAtPath<Material>(template) ?? throw new Exception("No template " + template);
            return Mat(name, () => new Material(t), m =>
            {
                m.CopyPropertiesFromMaterial(t);
                var b = T(set, "BaseMap"); var n = T(set, "Normal"); var k = T(set, "Mask");
                if (!b || !n || !k) throw new Exception("texture set missing: " + set);
                m.SetTexture("_BaseMap", b); m.SetTexture("_MainTex", b);
                m.SetTextureScale("_BaseMap", Vector2.one / tileMetres); m.SetTextureScale("_MainTex", Vector2.one / tileMetres);
                m.SetTexture("_BumpMap", n); m.SetTexture("_MetallicGlossMap", k); m.SetTexture("_OcclusionMap", k);
                m.SetColor("_BaseColor", c); m.SetColor("_Color", c);
                m.SetFloat("_Smoothness", smooth); m.SetFloat("_Metallic", metal);
                // shop stock, not a battle-scarred wall: no pitting or shrapnel, light dust, edges worn and grimed
                m.SetFloat("_Pitting", .04f); m.SetFloat("_BattleDamage", 0f); m.SetFloat("_BaseWear", 0f);
                m.SetFloat("_WearStrength", .15f); m.SetFloat("_TopDust", topDust); m.SetFloat("_EdgeWear", 1f);
                m.SetFloat("_EdgeGrime", edgeGrime); m.SetFloat("_StreakStrength", 0f); m.SetFloat("_RustStrength", 0f);
                m.enableInstancing = true;
            });
        }
        static void TexImport(string path, bool alpha)
        {
            var ti = (TextureImporter)AssetImporter.GetAtPath(path) ?? throw new Exception("No texture " + path);
            ti.textureType = TextureImporterType.Default; ti.sRGBTexture = true; ti.alphaIsTransparency = alpha;
            ti.alphaSource = alpha ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            ti.mipmapEnabled = true; ti.streamingMipmaps = true; ti.maxTextureSize = 1024; ti.anisoLevel = 4;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            ti.SaveAndReimport();
        }

        public static Dictionary<string, Material> Materials()
        {
            Directory.CreateDirectory(Dir);
            var src = Src + "labels/labels.png";
            if (!File.Exists(src)) throw new Exception("label atlas missing: " + src + " (labels/make_labels.sh)");
            if (!File.Exists(LabelsPath) || !File.ReadAllBytes(LabelsPath).SequenceEqual(File.ReadAllBytes(src))) { File.Copy(src, LabelsPath, true); AssetDatabase.ImportAsset(LabelsPath); }
            TexImport(LabelsPath, true);
            var labels = AssetDatabase.LoadAssetAtPath<Texture2D>(LabelsPath);
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            var d = new Dictionary<string, Material>
            {
                ["FSP_MouldRed"] = Masonry("FSP_MouldRed", PaintedSteel, "VH_Paint", new Color(.55f, .09f, .06f), .8f, .62f, 0f),
                ["FSP_MouldOlive"] = Masonry("FSP_MouldOlive", PaintedSteel, "VH_Paint", new Color(.27f, .3f, .18f), .8f, .5f, 0f),
                ["FSP_MouldGrey"] = Masonry("FSP_MouldGrey", PaintedSteel, "VH_Paint", new Color(.13f, .135f, .14f), .8f, .55f, 0f, .3f),
                ["FSP_Gunmetal"] = Masonry("FSP_Gunmetal", Steel, "VH_SheetSteel", new Color(.36f, .37f, .39f), .5f, 1f, 0f, .35f, .08f),
                ["FSP_PaintTeal"] = Masonry("FSP_PaintTeal", PaintedSteel, "VH_Paint", new Color(.24f, .42f, .44f), 1.4f, 1f, 0f),
                ["FSP_PaintOchre"] = Masonry("FSP_PaintOchre", PaintedSteel, "VH_Paint", new Color(.5f, .34f, .13f), 1.4f, 1f, 0f),
                ["FSP_Canvas"] = Masonry("FSP_Canvas", PaintedSteel, "VH_Linen", new Color(.6f, .52f, .37f), .6f, .55f, 0f, .3f, .25f),
                ["FSP_Webbing"] = Masonry("FSP_Webbing", PaintedSteel, "VH_Linen", new Color(.33f, .33f, .22f), .3f, .6f, 0f, .3f, .2f),
                ["FSP_CellCore"] = Mat("FSP_CellCore", () => new Material(lit), m =>
                {
                    m.SetColor("_BaseColor", new Color(.03f, .09f, .1f)); m.SetFloat("_Smoothness", .9f); m.SetFloat("_Metallic", 0f);
                    m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", new Color(.1f, .45f, .55f) * .35f);
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; m.enableInstancing = true;
                }),
                ["FSP_Labels"] = Mat("FSP_Labels", () => new Material(lit), m =>
                {
                    m.SetTexture("_BaseMap", labels); m.SetColor("_BaseColor", new Color(.9f, .88f, .84f)); m.SetFloat("_Smoothness", .32f);
                    m.SetFloat("_AlphaClip", 1f); m.SetFloat("_Cutoff", .5f); m.EnableKeyword("_ALPHATEST_ON");
                    m.SetOverrideTag("RenderType", "TransparentCutout"); m.renderQueue = (int)RenderQueue.AlphaTest;
                    m.enableInstancing = true;
                }),
            };
            AssetDatabase.SaveAssets();
            return d;
        }

        public static string Install()
        {
            Materials();
            var rec = JObject.Parse(File.ReadAllText(ModelDir + "field_supply.json"));
            var objs = (JObject)rec["lods"]["LOD0"]["objects"];
            foreach (var p in NewParts) if (objs["FieldSupply_" + p + "_LOD0"] == null) throw new Exception("model has no " + p + ": run props_20261123/author_field_supply.py first");
            var models = FieldSupplyShopPass.Models();
            return models + "; " + InteriorSlots(false);
        }

        /// The interior renderers' materials straight from the model's slots (FieldSupplyShopPass.Models() keeps "later
        /// pass substitutions" by position, which on the re-authored interior swapped FSP_* back to the old FS_* stock
        /// materials). check = true only reports mismatches.
        static string InteriorSlots(bool check)
        {
            var mats = WardShopsPass.BuildMaterials(false);
            foreach (var kv in SalvageShopPass.Materials()) mats[kv.Key] = kv.Value;
            foreach (var kv in FieldSupplyShopPass.Materials()) mats[kv.Key] = kv.Value;
            foreach (var kv in Materials()) mats[kv.Key] = kv.Value;
            mats["FS_CaseGlass"] = mats["WS_ClearGlass"];
            Material Look(string n)
            {
                n = System.Text.RegularExpressions.Regex.Replace(n.Replace(" (Instance)", ""), @"\.\d+$", "");
                return mats.TryGetValue(n, out var m) ? m : null;
            }
            var bad = new List<string>();
            int fixedSlots = 0;
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                foreach (var lod in new[] { 0, 1 })
                {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelDir + $"FieldSupply_LOD{lod}.glb");
                    foreach (var r in root.transform.Find("LOD" + lod).GetComponentsInChildren<Renderer>(true).Where(x => x.name.Contains("_Interior")))
                    {
                        var src = model.GetComponentsInChildren<Renderer>(true).FirstOrDefault(x => x.name == r.name);
                        if (!src) { bad.Add("no source for " + r.name); continue; }
                        var want = src.sharedMaterials.Select(m => m ? Look(m.name) : null).ToArray();
                        if (want.Any(m => !m)) { bad.Add("unmapped slot on " + r.name); continue; }
                        if (want.SequenceEqual(r.sharedMaterials)) continue;
                        if (check) { bad.Add($"{r.name}: [{string.Join(",", r.sharedMaterials.Select(m => m ? m.name : "null"))}] != [{string.Join(",", want.Select(m => m.name))}]"); continue; }
                        r.sharedMaterials = want; fixedSlots++;
                    }
                }
                if (!check) PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            if (!check) AssetDatabase.SaveAssets();
            return check ? (bad.Count == 0 ? "interior slots ok" : "interior slots: " + string.Join(" | ", bad.Take(6)))
                         : $"interior renderers re-mapped from the model: {fixedSlots}" + (bad.Count > 0 ? "; " + string.Join(" | ", bad) : "");
        }

        public static string Rollback()
        {
            foreach (var f in new[] { "FieldSupply_LOD0.glb", "FieldSupply_LOD1.glb", "field_supply.json" })
            {
                var from = Src + "previous/" + f;
                if (!File.Exists(from)) throw new Exception("missing " + from);
                File.Copy(from, ModelDir + f, true);
            }
            AssetDatabase.ImportAsset(ModelDir + "field_supply.json", ImportAssetOptions.ForceUpdate);
            return "restored 5 Oct models; " + FieldSupplyShopPass.Models() + "; " + InteriorSlots(false);
        }

        static string PathOf(Transform t) => t.parent ? PathOf(t.parent) + "/" + t.name : t.name;

        /// The room's InteriorLighting.renderers in the saved scene, rebuilt from the shop as it is now (23 Nov 2026: the
        /// props re-import left it pointing at the old model's renderers, so the new fittings, supplies and labels were
        /// not in the room's light list). Same rule as FieldSupplyShopPass: every "_Interior" renderer of the shop, on the
        /// interior rendering layer.
        public static string Lighting(bool save = true)
        {
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var il = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<InteriorLighting>(true)).FirstOrDefault(x => x.name == FieldSupplyShopPass.RootName);
            if (!il) throw new Exception("no " + FieldSupplyShopPass.RootName);
            var shop = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Transform>(true))
                .FirstOrDefault(t => PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject) && PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(t.gameObject) == PrefabPath);
            if (!shop) throw new Exception("no FieldSupply prefab instance in the scene");
            int dead = il.renderers.Count(x => !x);
            var now = shop.GetComponentsInChildren<Renderer>(true).Where(x => x.name.Contains("_Interior")).ToList();
            if (!save) return dead == 0 && now.All(il.renderers.Contains) ? "lighting ok" : $"lighting stale: {dead} dead, {now.Count(x => !il.renderers.Contains(x))} missing";
            Undo.RecordObject(il, "interior renderers"); il.renderers = now;
            foreach (var r in now) { r.renderingLayerMask |= FieldSupplyShopPass.InteriorLayer; EditorUtility.SetDirty(r); }
            EditorUtility.SetDirty(il); EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene);
            return $"lighting: {now.Count} interior renderers (was {dead} dead references)";
        }

        public static string Verify()
        {
            var problems = new List<string>();
            var r = new Dictionary<string, object>();
            var rec = JObject.Parse(File.ReadAllText(ModelDir + "field_supply.json"));
            var prev = JObject.Parse(File.ReadAllText(Src + "previous/field_supply.json"));
            // record: the anchors, hooks and colliders the scene relies on are unchanged
            foreach (var k in new[] { "colliders" }) if (!JToken.DeepEquals(rec[k], prev[k])) problems.Add("record " + k + " changed");
            foreach (var k in new[] { "bounds", "bay", "counter", "keeper", "case", "cabinet", "shelf", "pack_hooks", "lamps", "doors_closed" })
                if (!JToken.DeepEquals(rec["interior"][k], prev["interior"][k])) problems.Add("record interior." + k + " changed");
            r["triangles"] = new { LOD0 = (int)rec["lods"]["LOD0"]["triangles"], LOD1 = (int)rec["lods"]["LOD1"]["triangles"],
                                    previousLOD0 = (int)prev["lods"]["LOD0"]["triangles"], previousLOD1 = (int)prev["lods"]["LOD1"]["triangles"] };
            // prefab: both new parts in both LODs, interior flags, materials mapped to project materials
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                var lods = root.GetComponent<LODGroup>().GetLODs();
                r["lodRenderers"] = lods.Select(l => l.renderers.Length).ToArray();
                for (int i = 0; i < 2; i++)
                    foreach (var p in NewParts.Concat(new[] { "InteriorSupplies", "InteriorScreens", "InteriorGlass", "InteriorDeck" }))
                    {
                        var want = $"FieldSupply_{p}_LOD{i}";
                        var rr = lods[i].renderers.FirstOrDefault(x => x && x.name == want);
                        if (!rr) { problems.Add("LOD" + i + " lacks " + want); continue; }
                        if (rr.shadowCastingMode != ShadowCastingMode.Off || (rr.renderingLayerMask & FieldSupplyShopPass.InteriorLayer) == 0) problems.Add(want + " not on the interior settings");
                        var mf = rr.GetComponent<MeshFilter>();
                        if (!mf || !mf.sharedMesh) problems.Add(want + " has no mesh");
                    }
                var model = new[] { ModelDir + "FieldSupply_LOD0.glb", ModelDir + "FieldSupply_LOD1.glb" };
                var mats = new SortedDictionary<string, string>();
                foreach (var rr in root.GetComponentsInChildren<Renderer>(true).Where(x => x.name.Contains("_Interior")))
                    foreach (var m in rr.sharedMaterials)
                    {
                        if (!m) { problems.Add("null material on " + rr.name); continue; }
                        var path = AssetDatabase.GetAssetPath(m);
                        if (model.Contains(path)) problems.Add($"unmapped (glTF) material {m.name} on {rr.name}");
                        mats[m.name] = path;
                    }
                r["interiorMaterials"] = mats;
                r["labelsTexture"] = mats.ContainsKey("FSP_Labels") ? AssetDatabase.LoadAssetAtPath<Material>(mats["FSP_Labels"]).GetTexture("_BaseMap")?.name : null;
                if (r["labelsTexture"] == null) problems.Add("labels material has no atlas");
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            var lit = Lighting(false); r["lighting"] = lit; if (lit != "lighting ok") problems.Add(lit);
            var slots = InteriorSlots(true);
            r["interiorSlots"] = slots;
            if (slots != "interior slots ok") problems.Add(slots);
            // the shop pass's own scene checks (walk paths, talk ranges, screens, packs on hooks, missing materials);
            // it writes its 5 Oct evidence file, so keep that file as it was
            const string shopEvidence = "../evidence/field-supply/20261005/verify.json";
            var keep = File.Exists(shopEvidence) ? File.ReadAllText(shopEvidence) : null;
            var shop = FieldSupplyShopPass.Verify();
            r["shopPassVerify"] = shop;
            r["shopPassDetail"] = JObject.Parse(File.ReadAllText(shopEvidence));
            if (keep != null) File.WriteAllText(shopEvidence, keep);
            if (shop != "verify ok") problems.Add("FieldSupplyShopPass: " + shop);
            r["problems"] = problems;
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Evidence + "verify.json", JsonConvert.SerializeObject(r, Formatting.Indented));
            return problems.Count == 0 ? "verify ok" : "verify problems: " + string.Join(" | ", problems.Take(14));
        }

        /// -executeMethod AthenHill.Editor.FieldSupplyPropsPass20261123.RunBatch --steps materials|install|verify|rollback
        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "--steps");
            var steps = (i >= 0 && i + 1 < args.Length ? args[i + 1] : "verify").Split(',');
            try
            {
                foreach (var st in steps)
                {
                    string result = st switch
                    {
                        "materials" => "materials " + Materials().Count,
                        "install" => Install(),
                        "lighting" => Lighting(),
                        "verify" => Verify(),
                        "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + st),
                    };
                    Debug.Log("FieldSupplyPropsPass20261123 " + st + ": " + result);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }
    }
}
