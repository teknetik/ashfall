using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// <summary>
    /// 23 November 2026: the visible back loadout on the player (art/back_loadout_20261122/README.md). Installs the
    /// Blender-fitted packs and belt (art/back_loadout_20261122/out, blender/README.md) as skinned pieces on the player's
    /// own bones, the strap-on modules (belt holster and pouches, MOLLE pouches, rifle scabbard) as prefabs, and wires
    /// PlayerGearVisuals on the player beside PlayerArmourVisuals.
    ///
    /// Skinned pieces follow TutorialSetInstall: the SkinnedMeshRenderer is copied next to the body renderer and its bones
    /// are rebound by name to the player's bones (the files carry the colonist's 54 joints with identical inverse binds).
    /// Each pack has two fits: `BL_pack.glb` clears the chest armour (PlayerGearVisuals.armouredModel, shown while
    /// armour_chest holds anything) and `BL_pack_bare.glb` sits on the bare body (model). The attach points are empties
    /// under the file's joints; they are recreated under the player's bone of the same name (a skinned piece's own
    /// transform does not move) and listed in Piece.points / armouredPoints.
    ///
    /// Batch: -executeMethod AthenHill.Editor.BackLoadoutPass20261122.RunBatch --steps import,install,cameras,verify
    ///   import    copies out/*.glb to Art/BackLoadout (same paths, so GUIDs survive re-copies), imports them, makes one
    ///             shared material per item (Art/BackLoadout/Materials, a copy of the LOD0 file's glTF material used by
    ///             every fit and LOD of that item) and the module prefabs (Prefabs/BackLoadout).
    ///   install   keeps a copy of the scene (rollback/scene-before-install.unity, first run only), then (re)builds the
    ///             "Gear *" pieces under the colonist, the attach points under the bones and PlayerGearVisuals.
    ///   cameras   fixed review cameras cam_bl_* round the saved spawn (root "Back loadout review cameras").
    ///   verify    -nographics audit: unity/evidence/back_loadout/20261123/verify.json
    ///   rollback  removes everything install and cameras added (the imported assets stay; delete Art/BackLoadout and
    ///             Prefabs/BackLoadout by hand if wanted). The kept scene copy is the byte-level fallback.
    /// </summary>
    public static class BackLoadoutPass20261122
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string ArtAssets = "Assets/AthenHill/Art/BackLoadout";
        const string PrefabDir = "Assets/AthenHill/Prefabs/BackLoadout";
        const string CamRoot = "Back loadout review cameras";
        public const string PiecePrefix = "Gear ";
        const string SocketPrefix = "Gear sockets ";
        static string ArtDir => Path.GetFullPath("../../art/back_loadout_20261122");
        static string OutDir => Path.Combine(ArtDir, "out");
        static string Evidence => Path.GetFullPath("../evidence/back_loadout/20261123");
        static string Rollback => Path.Combine(ArtDir, "unity", "rollback");

        public static readonly string[] Packs = { "field_backpack", "frame_pack", "warden_patrol_pack", "warden_assault_ruck" };
        public const string Belt = "webbing_belt";
        public static readonly string[] Modules = { "belt_holster", "belt_med_pouch", "belt_cell_pouch", "molle_ifak_pouch", "molle_mag_pouch", "molle_utility_pouch", "pack_rifle_scabbard" };
        static readonly HashSet<string> SocketNames = new HashSet<string> { "pouch", "pouch_2", "frame", "scabbard", "holster", "molle_1", "molle_2", "molle_3", "molle_4", "molle_5", "molle_6" };

        static string Sha(string path) { using var s = File.OpenRead(path); using var h = SHA256.Create(); return BitConverter.ToString(h.ComputeHash(s)).Replace("-", "").ToLowerInvariant(); }
        static string F(Vector3 v) => string.Format(CultureInfo.InvariantCulture, "{0:0.###},{1:0.###},{2:0.###}", v.x, v.y, v.z);
        static void OpenScene() { if (EditorSceneManager.GetActiveScene().path != ScenePath) EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single); }
        static void SaveScene() { var s = EditorSceneManager.GetActiveScene(); EditorSceneManager.MarkSceneDirty(s); EditorSceneManager.SaveScene(s); }
        static PlayerCombat Combat() { var c = Object.FindAnyObjectByType<PlayerCombat>(FindObjectsInactive.Include); if (!c) throw new InvalidOperationException("No PlayerCombat"); return c; }

        /// Skinned files: (file stem, item, fit). fit "armoured" = the main file, "bare" = the _bare file.
        static IEnumerable<(string stem, string item, bool armoured)> SkinnedFiles()
        {
            foreach (var p in Packs) { yield return ("BL_" + p, p, true); yield return ("BL_" + p + "_bare", p, false); }
            yield return ("BL_" + Belt, Belt, false);
        }
        static string PackAsset(string stem, bool lod1) => ArtAssets + "/Packs/" + stem + (lod1 ? "_LOD1" : "") + ".glb";
        static string ModuleAsset(string item, bool lod1) => ArtAssets + "/Modules/BLM_" + item + (lod1 ? "_LOD1" : "") + ".glb";
        static string MaterialAsset(string item) => ArtAssets + "/Materials/BL_" + item + ".mat";
        static string ModulePrefab(string item) => PrefabDir + "/BLM_" + item + ".prefab";
        static IEnumerable<(string src, string asset)> Files()
        {
            foreach (var (stem, _, _) in SkinnedFiles()) foreach (var lod in new[] { false, true }) yield return (Path.Combine(OutDir, stem + (lod ? "_LOD1" : "") + ".glb"), PackAsset(stem, lod));
            foreach (var m in Modules) foreach (var lod in new[] { false, true }) yield return (Path.Combine(OutDir, "BLM_" + m + (lod ? "_LOD1" : "") + ".glb"), ModuleAsset(m, lod));
        }

        // ------------------------------------------------------------------ import
        static string Import()
        {
            var missing = Files().Where(f => !File.Exists(f.src)).Select(f => Path.GetFileName(f.src)).ToArray();
            if (missing.Length > 0) throw new FileNotFoundException("missing Blender outputs: " + string.Join(", ", missing));
            var copied = new List<string>();
            foreach (var (src, asset) in Files())
            {
                var full = Path.GetFullPath(asset); Directory.CreateDirectory(Path.GetDirectoryName(full));
                if (!File.Exists(full) || Sha(src) != Sha(full)) { File.Copy(src, full, true); copied.Add(Path.GetFileName(asset)); }
            }
            AssetDatabase.Refresh();
            foreach (var (_, asset) in Files()) if (copied.Contains(Path.GetFileName(asset))) AssetDatabase.ImportAsset(asset, ImportAssetOptions.ForceUpdate);
            Directory.CreateDirectory(Path.GetFullPath(ArtAssets + "/Materials")); Directory.CreateDirectory(Path.GetFullPath(PrefabDir));
            AssetDatabase.Refresh();
            var mats = new List<string>();
            // one material per item, a copy of the LOD0 (armoured fit for packs) file's material: every fit and LOD uses
            // it, so only one texture set per item reaches the build
            foreach (var item in Packs.Concat(new[] { Belt }).Concat(Modules))
            {
                var srcPath = Modules.Contains(item) ? ModuleAsset(item, false) : PackAsset("BL_" + item, false);
                var src = AssetDatabase.LoadAllAssetsAtPath(srcPath).OfType<Material>().FirstOrDefault() ?? throw new InvalidOperationException("no material in " + srcPath);
                var path = MaterialAsset(item); var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (!mat) { mat = new Material(src); AssetDatabase.CreateAsset(mat, path); }
                else EditorUtility.CopySerialized(src, mat);
                mat.name = "BL_" + item; EditorUtility.SetDirty(mat);
                mats.Add($"{mat.name}: {mat.shader.name}, metallic factor {(mat.HasProperty("metallicFactor") ? mat.GetFloat("metallicFactor").ToString("0.##", CultureInfo.InvariantCulture) : "-")}, roughness factor {(mat.HasProperty("roughnessFactor") ? mat.GetFloat("roughnessFactor").ToString("0.##", CultureInfo.InvariantCulture) : "-")}");
            }
            AssetDatabase.SaveAssets();
            var prefabs = Modules.Select(BuildModulePrefab).ToList();
            AssetDatabase.SaveAssets();
            return $"copied {copied.Count} files ({string.Join(", ", copied)}); materials: {string.Join("; ", mats)}; prefabs: {string.Join("; ", prefabs)}";
        }

        static (Mesh mesh, Matrix4x4 local) MeshOf(string assetPath)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(assetPath) ?? throw new InvalidOperationException("not imported: " + assetPath);
            var mf = asset.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.sharedMesh) ?? throw new InvalidOperationException("no mesh in " + assetPath);
            return (mf.sharedMesh, asset.transform.worldToLocalMatrix * mf.transform.localToWorldMatrix);
        }

        static string BuildModulePrefab(string item)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialAsset(item));
            var root = new GameObject(item);
            try
            {
                var lods = new List<LOD>(); int tris0 = 0, tris1 = 0;
                foreach (var lod in new[] { false, true })
                {
                    var (mesh, m) = MeshOf(ModuleAsset(item, lod));
                    var go = new GameObject(lod ? "LOD1" : "LOD0"); go.transform.SetParent(root.transform, false);
                    go.transform.localPosition = m.GetColumn(3); go.transform.localRotation = m.rotation; go.transform.localScale = m.lossyScale;
                    go.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
                    lods.Add(new LOD(lod ? 0f : .045f, new Renderer[] { r }));
                    if (lod) tris1 = mesh.triangles.Length / 3; else tris0 = mesh.triangles.Length / 3;
                }
                var group = root.AddComponent<LODGroup>(); group.SetLODs(lods.ToArray()); group.RecalculateBounds();
                PrefabUtility.SaveAsPrefabAsset(root, ModulePrefab(item));
                return $"{item} {tris0}/{tris1}";
            }
            finally { Object.DestroyImmediate(root); }
        }

        // ------------------------------------------------------------------ install
        static SkinnedMeshRenderer Body(PlayerMotor motor) => motor.visual.GetComponentsInChildren<SkinnedMeshRenderer>(true)
            .Where(r => !r.name.StartsWith("Armour ") && !r.name.StartsWith(PiecePrefix) && r.sharedMesh && AssetDatabase.GetAssetPath(r.sharedMesh).EndsWith("colonist.glb"))
            .OrderByDescending(r => r.sharedMesh.vertexCount).FirstOrDefault() ?? throw new InvalidOperationException("No body SkinnedMeshRenderer from colonist.glb.");

        static Dictionary<string, Transform> Bones(SkinnedMeshRenderer body)
        {
            var bones = new Dictionary<string, Transform>();
            foreach (var t in body.bones) if (t && !bones.ContainsKey(t.name)) bones[t.name] = t;
            return bones;
        }

        static string Install()
        {
            OpenScene();
            Directory.CreateDirectory(Rollback);
            var keep = Path.Combine(Rollback, "scene-before-install.unity");
            if (!File.Exists(keep) && !InstalledAnything()) File.Copy(Path.GetFullPath(ScenePath), keep);
            Remove();
            var combat = Combat(); var motor = combat.GetComponent<PlayerMotor>() ?? throw new InvalidOperationException("No PlayerMotor beside PlayerCombat.");
            var body = Body(motor); var bones = Bones(body);
            var bodyBind = new Dictionary<string, Matrix4x4>();
            for (int i = 0; i < body.bones.Length; i++) if (body.bones[i]) bodyBind[body.bones[i].name] = body.sharedMesh.bindposes[i];
            var log = new List<string>();
            var pieces = new Dictionary<string, PlayerGearVisuals.Piece>();
            foreach (var (stem, item, armoured) in SkinnedFiles())
            {
                var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialAsset(item)) ?? throw new InvalidOperationException("run import first: " + MaterialAsset(item));
                var root = new GameObject(PiecePrefix + item + (item == Belt ? "" : armoured ? " (over armour)" : " (bare)"));
                root.transform.SetParent(body.transform.parent, false);
                root.transform.localPosition = body.transform.localPosition; root.transform.localRotation = body.transform.localRotation; root.transform.localScale = body.transform.localScale;
                root.layer = body.gameObject.layer;
                var lods = new List<LOD>(); var points = new List<Transform>(); string lodLog = "";
                foreach (var lod in new[] { false, true })
                {
                    var asset = AssetDatabase.LoadAssetAtPath<GameObject>(PackAsset(stem, lod)) ?? throw new InvalidOperationException("not imported: " + PackAsset(stem, lod));
                    var inst = Object.Instantiate(asset);
                    try
                    {
                        var src = inst.GetComponentInChildren<SkinnedMeshRenderer>(true) ?? throw new InvalidOperationException(stem + " has no SkinnedMeshRenderer");
                        var go = new GameObject(root.name + (lod ? " LOD1" : " LOD0")); go.transform.SetParent(root.transform, false); go.layer = body.gameObject.layer;
                        var smr = go.AddComponent<SkinnedMeshRenderer>();
                        smr.sharedMesh = src.sharedMesh; smr.sharedMaterials = Enumerable.Repeat(mat, Math.Max(1, src.sharedMaterials.Length)).ToArray();
                        var missing = new List<string>();
                        smr.bones = src.bones.Select(b => { if (b && bones.TryGetValue(b.name, out var t)) return t; missing.Add(b ? b.name : "null"); return body.rootBone; }).ToArray();
                        if (missing.Count > 0) throw new InvalidOperationException(stem + ": bones missing on the player: " + string.Join(",", missing));
                        smr.rootBone = src.rootBone && bones.TryGetValue(src.rootBone.name, out var rb) ? rb : body.rootBone;
                        smr.quality = body.quality; smr.shadowCastingMode = ShadowCastingMode.On; smr.receiveShadows = true;
                        smr.renderingLayerMask = body.renderingLayerMask;
                        // skinned only while drawn: a generous fixed box round the body instead of per-frame bounds
                        smr.updateWhenOffscreen = false; var lb = body.localBounds; lb.Expand(.8f); smr.localBounds = lb;
                        float worst = 0;
                        for (int i = 0; i < src.bones.Length; i++)
                        {
                            if (!bodyBind.TryGetValue(src.bones[i].name, out var bb)) continue;
                            var a = src.sharedMesh.bindposes[i]; for (int k = 0; k < 16; k++) worst = Mathf.Max(worst, Mathf.Abs(a[k] - bb[k]));
                        }
                        if (worst > .001f) throw new InvalidOperationException($"{stem}: bind poses differ from the body by {worst:F4}");
                        lods.Add(new LOD(lod ? 0f : .1f, new Renderer[] { smr }));
                        lodLog += $"{(lod ? "LOD1" : "LOD0")} {src.sharedMesh.triangles.Length / 3} tris bind {worst:F5}; ";
                        if (!lod)
                        {
                            // attach points: empties under the file's joints, recreated under the player's bone of that name
                            foreach (var s in inst.GetComponentsInChildren<Transform>(true).Where(t => SocketNames.Contains(t.name)))
                            {
                                var parent = s.parent; if (!parent || !bones.TryGetValue(parent.name, out var bone)) throw new InvalidOperationException($"{stem}: socket {s.name} is not under a player bone ({(parent ? parent.name : "none")})");
                                var holderName = SocketPrefix + item + (item == Belt || armoured ? "" : " (bare)");
                                var holder = bone.Find(holderName);
                                if (!holder) { holder = new GameObject(holderName).transform; holder.SetParent(bone, false); holder.gameObject.layer = body.gameObject.layer; }
                                // unique names: code elsewhere indexes the colonist's transforms by name (PlayerLocomotionTests)
                                var p = new GameObject(PointName(s.name, item, item != Belt && !armoured)).transform; p.SetParent(holder, false);
                                p.localPosition = s.localPosition; p.localRotation = s.localRotation; p.localScale = s.localScale; p.gameObject.layer = body.gameObject.layer;
                                points.Add(p);
                            }
                        }
                    }
                    finally { Object.DestroyImmediate(inst); }
                }
                var group = root.AddComponent<LODGroup>(); group.SetLODs(lods.ToArray()); group.RecalculateBounds();
                root.SetActive(false);
                if (!pieces.TryGetValue(item, out var piece)) pieces[item] = piece = new PlayerGearVisuals.Piece { itemId = item, slot = item == Belt ? "belt" : "storage" };
                if (armoured && item != Belt) { piece.armouredModel = root; piece.armouredPoints = points.ToArray(); piece.armourSlot = "armour_chest"; }
                else { piece.model = root; piece.points = points.ToArray(); }
                log.Add($"{root.name}: {lodLog}points {string.Join(",", points.Select(p => p.name))}");
            }
            // the belt has one fit: armouredModel stays empty, so it is the same over armour
            var vis = combat.GetComponent<PlayerGearVisuals>(); if (!vis) vis = Undo.AddComponent<PlayerGearVisuals>(combat.gameObject);
            vis.combat = combat;
            vis.pieces = Packs.Concat(new[] { Belt }).Select(i => pieces[i]).ToArray();
            vis.modules = Modules.Select(m => new PlayerGearVisuals.Module { itemId = m, prefab = AssetDatabase.LoadAssetAtPath<GameObject>(ModulePrefab(m)) ?? throw new InvalidOperationException("run import first: " + ModulePrefab(m)) }).ToArray();
            PrefabUtility.RecordPrefabInstancePropertyModifications(vis); EditorUtility.SetDirty(vis);
            SaveScene();
            return string.Join("\n", log);
        }

        /// Attach point name: the socket id, then the piece in brackets ("molle_1 (warden_assault_ruck, bare)").
        public static string PointName(string socket, string item, bool bare) => socket + " (" + item + (bare ? ", bare" : "") + ")";

        static bool InstalledAnything()
        {
            var combat = Object.FindAnyObjectByType<PlayerCombat>(FindObjectsInactive.Include);
            return combat && (combat.GetComponent<PlayerGearVisuals>() || combat.GetComponentsInChildren<Transform>(true).Any(t => t.name.StartsWith(PiecePrefix)));
        }

        /// Removes the pieces, attach points and component (not the cameras).
        static int Remove()
        {
            var combat = Combat(); var motor = combat.GetComponent<PlayerMotor>(); int n = 0;
            foreach (var t in motor.visual.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith(PiecePrefix)).ToArray()) { if (t) { Object.DestroyImmediate(t.gameObject); n++; } }
            var vis = combat.GetComponent<PlayerGearVisuals>(); if (vis) { Object.DestroyImmediate(vis, true); n++; }
            return n;
        }

        static string DoRollback()
        {
            OpenScene(); int n = Remove();
            foreach (var g in EditorSceneManager.GetActiveScene().GetRootGameObjects().Where(g => g.name == CamRoot).ToArray()) { Object.DestroyImmediate(g); n++; }
            SaveScene();
            return "removed " + n + " objects/components; Art/BackLoadout and Prefabs/BackLoadout kept";
        }

        // ------------------------------------------------------------------ cameras
        static string Cameras()
        {
            OpenScene();
            var scene = EditorSceneManager.GetActiveScene();
            foreach (var old in scene.GetRootGameObjects().Where(g => g.name == CamRoot).ToArray()) Object.DestroyImmediate(old);
            var motor = Combat().GetComponent<PlayerMotor>(); var root = new GameObject(CamRoot);
            var feet = motor.transform.position;
            var fwd = Vector3.ProjectOnPlane(motor.visual ? motor.visual.forward : motor.transform.forward, Vector3.up).normalized;
            if (fwd.sqrMagnitude < .5f) fwd = Vector3.forward;
            var right = Vector3.Cross(Vector3.up, fwd);
            var shots = new (string name, Vector3 pos, Vector3 look, float fov)[]
            {
                ("cam_bl_back", feet - fwd * 2.9f + Vector3.up * 1.25f, feet + Vector3.up * .95f, 40f),                         // whole body from behind
                ("cam_bl_quarter", feet - fwd * 2.2f + right * 1.9f + Vector3.up * 1.25f, feet + Vector3.up * .95f, 40f),       // three-quarter back, right
                ("cam_bl_side", feet + right * 2.9f + Vector3.up * 1.2f, feet + Vector3.up * .95f, 40f),                        // right profile
                ("cam_bl_left", feet - right * 2.9f + Vector3.up * 1.2f, feet + Vector3.up * .95f, 40f),                        // left profile
                ("cam_bl_pack", feet - fwd * 1.3f + right * .45f + Vector3.up * 1.45f, feet + Vector3.up * 1.25f, 40f),         // pack close-up
                ("cam_bl_belt", feet + fwd * .9f + right * .75f + Vector3.up * 1.05f, feet + Vector3.up * .98f, 40f),           // belt, holster side
            };
            var made = new List<string>();
            foreach (var (name, pos, look, fov) in shots)
            {
                var go = new GameObject(name); go.transform.SetParent(root.transform, false);
                var cam = go.AddComponent<Camera>(); cam.enabled = false; cam.fieldOfView = fov; cam.nearClipPlane = .05f;
                go.transform.position = pos; go.transform.LookAt(look); made.Add(name + " @ " + F(pos));
            }
            SaveScene();
            return string.Join("; ", made);
        }

        // ------------------------------------------------------------------ verify (-nographics)
        static string Verify()
        {
            OpenScene();
            var fails = new List<string>(); var info = new Dictionary<string, object>();
            void Must(bool ok, string what) { if (!ok) fails.Add(what); }
            var files = new Dictionary<string, object>();
            foreach (var (src, asset) in Files())
            {
                bool same = File.Exists(src) && File.Exists(Path.GetFullPath(asset)) && Sha(src) == Sha(Path.GetFullPath(asset));
                files[asset] = new { same, guid = AssetDatabase.AssetPathToGUID(asset) }; Must(same, "asset differs from out/: " + asset);
            }
            info["files"] = files;
            var combat = Combat(); var motor = combat.GetComponent<PlayerMotor>(); var body = Body(motor); var bones = Bones(body);
            var bodyBind = new Dictionary<string, Matrix4x4>();
            for (int i = 0; i < body.bones.Length; i++) if (body.bones[i]) bodyBind[body.bones[i].name] = body.sharedMesh.bindposes[i];
            var vis = combat.GetComponent<PlayerGearVisuals>();
            Must(vis, "no PlayerGearVisuals on " + combat.name);
            Must(combat.GetComponent<PlayerArmourVisuals>(), "PlayerArmourVisuals missing (unexpected)");
            var catalog = AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
            Must(catalog, "CharacterCatalog not found");
            var pieceInfo = new List<object>();
            // idle pose for the attach-point check
            var actor = motor.actor; if (actor && actor.idle && actor.animationSource) actor.idle.SampleAnimation(actor.animationSource.gameObject, 0);
            if (vis)
            {
                Must(vis.combat == combat, "PlayerGearVisuals.combat is not the player's PlayerCombat");
                Must(vis.pieces.Length == 5, "pieces " + vis.pieces.Length);
                foreach (var p in vis.pieces)
                {
                    var eq = catalog ? catalog.Equipment(p.itemId) : null; Must(eq != null, p.itemId + ": not in the catalog");
                    var sockets = eq != null ? eq.modificationSockets.Select(s => s.id).ToArray() : new string[0];
                    foreach (var (label, model, points) in new[] { ("model", p.model, p.points), ("armouredModel", p.armouredModel, p.armouredPoints) })
                    {
                        if (label == "armouredModel" && p.itemId == Belt) { Must(!model, "belt has an armoured fit"); continue; }
                        Must(model, p.itemId + ": " + label + " missing"); if (!model) continue;
                        Must(!model.activeSelf, p.itemId + ": " + label + " is active in the saved scene");
                        Must(model.transform.IsChildOf(motor.visual), p.itemId + ": " + label + " is not under the colonist");
                        var smrs = model.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                        var group = model.GetComponent<LODGroup>();
                        Must(group && group.lodCount == 2, p.itemId + ": " + label + " LODGroup");
                        Must(smrs.Length == 2, p.itemId + ": " + label + " has " + smrs.Length + " skinned renderers");
                        var rows = new List<object>();
                        foreach (var r in smrs)
                        {
                            float worst = 0; var miss = new List<string>();
                            for (int i = 0; i < r.bones.Length; i++)
                            {
                                var b = r.bones[i]; if (!b) { miss.Add("null " + i); continue; }
                                if (!bodyBind.TryGetValue(b.name, out var bb) || bones[b.name] != b) { miss.Add(b.name); continue; }
                                var a = r.sharedMesh.bindposes[i]; for (int k = 0; k < 16; k++) worst = Mathf.Max(worst, Mathf.Abs(a[k] - bb[k]));
                            }
                            var mats = r.sharedMaterials.Select(m => m ? m.name + " (" + m.shader.name + ")" : "MISSING").ToArray();
                            Must(r.bones.Length == 54 && miss.Count == 0, $"{p.itemId}/{r.name}: bones {r.bones.Length}, not the body's: {string.Join(",", miss)}");
                            Must(worst < 1e-3f, $"{p.itemId}/{r.name}: bind poses differ by {worst}");
                            Must(r.sharedMaterials.All(m => m && m.shader && m.shader.name != "Hidden/InternalErrorShader"), $"{p.itemId}/{r.name}: missing material or shader");
                            Must(AssetDatabase.GetAssetPath(r.sharedMaterial) == MaterialAsset(p.itemId), $"{p.itemId}/{r.name}: not the shared item material");
                            rows.Add(new { r.name, mesh = AssetDatabase.GetAssetPath(r.sharedMesh), triangles = r.sharedMesh.triangles.Length / 3, bones = r.bones.Length, bindDiff = worst, materials = mats, root = r.rootBone ? r.rootBone.name : null });
                        }
                        // attach points: one per catalog socket of this item that the file provides, under a player bone,
                        // and on the skinned surface in the idle pose
                        var lod0 = smrs.FirstOrDefault(r => r.name.EndsWith(" LOD0"));
                        var baked = new Mesh(); Vector3[] verts = new Vector3[0];
                        if (lod0) { lod0.BakeMesh(baked); var m = Matrix4x4.TRS(lod0.transform.position, lod0.transform.rotation, Vector3.one); verts = baked.vertices.Select(v => m.MultiplyPoint3x4(v)).ToArray(); }
                        Object.DestroyImmediate(baked);
                        var pts = new List<object>();
                        foreach (var id in sockets)
                        {
                            var pt = points.FirstOrDefault(t => t && PlayerGearVisuals.IsPoint(t, id));
                            Must(pt, $"{p.itemId}/{label}: no attach point for socket {id}"); if (!pt) continue;
                            Must(pt.IsChildOf(motor.visual) && bones.ContainsKey(pt.parent.parent.name), $"{p.itemId}/{label}: {id} is not under a player bone");
                            float d = verts.Length > 0 ? verts.Min(v => (v - pt.position).sqrMagnitude) : float.MaxValue; d = Mathf.Sqrt(d);
                            Must(d < .04f, $"{p.itemId}/{label}: {id} is {d:0.000} m from the piece's surface in idle");
                            pts.Add(new { id, bone = pt.parent.parent.name, surfaceDistance = d });
                        }
                        pieceInfo.Add(new { p.itemId, p.slot, fit = label, model.name, renderers = rows, points = pts });
                    }
                }
                Must(vis.modules.Length == Modules.Length, "modules " + vis.modules.Length);
                var modInfo = new List<object>();
                foreach (var m in vis.modules)
                {
                    Must(m.prefab, m.itemId + ": prefab missing"); if (!m.prefab) continue;
                    var rs = m.prefab.GetComponentsInChildren<MeshRenderer>(true);
                    var g = m.prefab.GetComponent<LODGroup>();
                    Must(g && g.lodCount == 2 && rs.Length == 2, m.itemId + ": prefab LODs");
                    Must(rs.All(r => r.sharedMaterial && AssetDatabase.GetAssetPath(r.sharedMaterial) == MaterialAsset(m.itemId)), m.itemId + ": material");
                    Must(rs.All(r => r.GetComponent<MeshFilter>() && r.GetComponent<MeshFilter>().sharedMesh), m.itemId + ": mesh missing");
                    var size = rs.Length > 0 ? rs[0].GetComponent<MeshFilter>().sharedMesh.bounds.size : Vector3.zero;
                    modInfo.Add(new { m.itemId, prefab = AssetDatabase.GetAssetPath(m.prefab), size = F(size), triangles = rs.Select(r => r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3).ToArray() });
                }
                info["modules"] = modInfo;
            }
            info["pieces"] = pieceInfo;
            var mats2 = Packs.Concat(new[] { Belt }).Concat(Modules).Select(i => AssetDatabase.LoadAssetAtPath<Material>(MaterialAsset(i))).Where(m => m).Select(m => new
            {
                m.name, shader = m.shader.name,
                metallicFactor = m.HasProperty("metallicFactor") ? m.GetFloat("metallicFactor") : -1,
                roughnessFactor = m.HasProperty("roughnessFactor") ? m.GetFloat("roughnessFactor") : -1,
                textures = m.GetTexturePropertyNames().Select(t => (t, m.GetTexture(t))).Where(x => x.Item2).Select(x => x.t + "=" + x.Item2.name + " " + x.Item2.width).ToArray(),
            }).ToArray();
            info["materials"] = mats2; Must(mats2.Length == 12, "materials " + mats2.Length);
            var camRoot = EditorSceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == CamRoot);
            info["cameras"] = camRoot ? camRoot.GetComponentsInChildren<Camera>(true).Select(c => c.name).ToArray() : new string[0];
            Must(camRoot, "review cameras missing");
            info["fails"] = fails; info["result"] = fails.Count == 0 ? "PASS" : "FAIL";
            Directory.CreateDirectory(Evidence);
            File.WriteAllText(Path.Combine(Evidence, "verify.json"), JsonConvert.SerializeObject(info, Formatting.Indented));
            if (fails.Count > 0) throw new InvalidOperationException("verify FAILED: " + string.Join("; ", fails));
            return "PASS (" + pieceInfo.Count + " fits, " + (vis ? vis.modules.Length : 0) + " modules)";
        }

        // ------------------------------------------------------------------ batch
        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            string Arg(string k, string d) { int i = Array.IndexOf(args, k); return i >= 0 && i + 1 < args.Length ? args[i + 1] : d; }
            int code = 0; var log = new List<string>(); var steps = Arg("--steps", "verify").Split(',');
            try
            {
                foreach (var st in steps)
                {
                    string result = st switch
                    {
                        "import" => Import(),
                        "install" => Install(),
                        "cameras" => Cameras(),
                        "verify" => Verify(),
                        "rollback" => DoRollback(),
                        _ => throw new ArgumentException("unknown step " + st),
                    };
                    log.Add("[" + st + "] " + result); Debug.Log("BackLoadoutPass20261122 " + st + ": " + result);
                }
            }
            catch (Exception e) { Debug.LogException(e); log.Add("FAILED " + e); code = 1; }
            try { Directory.CreateDirectory(Evidence); File.WriteAllText(Path.Combine(Evidence, string.Join("_", steps) + "-result.txt"), string.Join("\n", log) + "\n"); } catch (Exception e) { Debug.LogException(e); }
            EditorApplication.Exit(code);
        }
    }
}
