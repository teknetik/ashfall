using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// 22 Nov 2026 burn zones (art/burn_zones_20261122/atmosphere/README.md): the Atmosphere contract. Imports the
    /// generated textures and sounds, builds the materials on Shaders/BurnZones, the fourteen prefabs in
    /// Prefabs/BurnZones/FX and the local grade. The numbers live in Art/BurnZones/Atmosphere/effects.json, written by
    /// art/burn_zones_20261122/atmosphere/effects.py: tune there and run Build again (GUIDs are kept).
    /// Touches no scene. Roots carry the first particle system; children named "(detail)" are safe to drop first.
    /// Batch: -executeMethod AthenHill.Editor.BurnFxBuilder20261122.BuildBatch -nographics
    public static class BurnFxBuilder20261122
    {
        const string Assets = "Assets/AthenHill/";
        const string Root = Assets + "Art/BurnZones/Atmosphere/";
        const string TextureDir = Root + "Textures/", MaterialDir = Root + "Materials/";
        const string SpecPath = Root + "effects.json", MeshPath = Root + "BurnHazeVolume.asset", GradePath = Root + "BurnGrade.asset";
        const string ShaderDir = Assets + "Shaders/BurnZones/", PrefabDir = Assets + "Prefabs/BurnZones/FX/", AudioDir = Assets + "Audio/BurnZones/";

        static readonly string[] EffectNames =
        {
            "Fire", "FuelJet", "JetPilot", "FlareTip", "Gas", "GasBlast", "HeatHaze", "NaniteMotes", "DustFall",
            "Collapse", "AshField", "EmberColumn", "WorkSparks", "WorkDust"
        };
        static readonly string[] OneShots = { "GasBlast", "Collapse", "WorkSparks", "WorkDust" };
        static readonly string[] TextureNames = { "Flame", "Jet", "Blast", "Smoke", "Gas", "Flakes", "Grit", "Thread", "Streak", "Spark", "Glint", "HazeNoise" };
        static readonly string[] ShaderNames = { "BurnFlame", "BurnSmoke", "BurnGlow", "HeatHaze" };
        static readonly string[] SoundNames =
        {
            "fire_loop", "jet_tell", "jet_loop", "gas_loop", "gas_blast", "heat_loop", "dose_tick", "creak", "collapse",
            "ash_wind_loop", "work_pry", "work_cut", "work_break", "work_scrape", "work_unbolt", "piece_drop", "piece_lift",
            "inspect", "burn_hit", "responder_call", "hound_alert", "hound_attack", "hound_hurt", "hound_death", "scav_hurt", "scav_death"
        };
        static readonly List<ParticleSystemVertexStream> Streams = new List<ParticleSystemVertexStream>
        {
            ParticleSystemVertexStream.Position, ParticleSystemVertexStream.Color, ParticleSystemVertexStream.UV,
            ParticleSystemVertexStream.UV2, ParticleSystemVertexStream.AnimBlend
        };

#pragma warning disable 0649   // filled from effects.json
        sealed class Spec { public Dictionary<string, MatSpec> materials; public Dictionary<string, EffectSpec> effects; }
        sealed class MatSpec
        {
            public string shader, texture;
            [JsonProperty("base")] public string tint;
            public Dictionary<string, float[]> colors;
            public Dictionary<string, float> floats;
            public float[] near, far;
        }
        sealed class EffectSpec { public bool loop, prewarm, haze, follows; public float duration; public string scaling; public LayerSpec[] layers; }
        sealed class LayerSpec
        {
            public string name, mat;
            public bool detail, flip;
            public float rate, gravity;
            public float[][] bursts;
            public int max;
            public float[] life, speed, size, vel, noise, damp, rot, spin, grow, stretch, screen;
            public float order;
            public string[] start;
            public object[][] fade;
            public SheetSpec sheet;
            public ShapeSpec shape;
        }
        sealed class SheetSpec { public int tiles; public float span; public bool still; }
        sealed class ShapeSpec { public string type; public float radius, angle, thickness = 1; public float[] box, pos; }
#pragma warning restore 0649

        [MenuItem("Athen Hill/Burn zones/Build atmosphere FX (22 Nov 2026)")]
        static void BuildMenu() { Build(); Debug.Log(Verify()); }

        public static void BuildBatch()
        {
            try { Build(); Debug.Log("BURN_FX " + Verify()); EditorApplication.Exit(0); }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }

        /// Idempotent and safe with -nographics. Creates assets only.
        public static void Build()
        {
            Directory.CreateDirectory(MaterialDir); Directory.CreateDirectory(PrefabDir);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            var spec = ReadSpec();
            foreach (var name in TextureNames) ImportTexture(name);
            foreach (var name in SoundNames) ImportSound(name);

            var materials = spec.materials.ToDictionary(kv => kv.Key, kv => ParticleMaterial(kv.Key, kv.Value));
            var haze = HazeMaterial();
            var volume = HazeMesh();
            Grade();

            var stage = EditorSceneManager.NewPreviewScene();
            try
            {
                foreach (var name in EffectNames)
                {
                    if (!spec.effects.TryGetValue(name, out var effect)) throw new InvalidOperationException("effects.json has no " + name);
                    var root = new GameObject(name);
                    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root, stage);
                    if (effect.haze) HazeVolume(root, volume, haze);
                    else Particles(root, effect, materials);
                    PrefabUtility.SaveAsPrefabAsset(root, PrefabDir + name + ".prefab", out bool saved);
                    Object.DestroyImmediate(root);
                    if (!saved) throw new InvalidOperationException("Could not save " + name + ".prefab");
                }
            }
            finally { EditorSceneManager.ClosePreviewScene(stage); }
            AssetDatabase.SaveAssets();
            Debug.Log($"BURN_FX built {EffectNames.Length} prefabs, {materials.Count + 1} materials and the grade under {Root} and {PrefabDir}");
        }

        static Spec ReadSpec()
        {
            string path = Path.GetFullPath(SpecPath);
            if (!File.Exists(path)) throw new InvalidOperationException("Missing " + SpecPath + " (run art/burn_zones_20261122/atmosphere/effects.py)");
            var settings = new JsonSerializerSettings { MissingMemberHandling = MissingMemberHandling.Error };
            return JsonConvert.DeserializeObject<Spec>(File.ReadAllText(path), settings);
        }

        // ---- imports -------------------------------------------------------------------------------------------

        static void ImportTexture(string name)
        {
            string path = TextureDir + "Burn_" + name + ".png";
            var imp = AssetImporter.GetAtPath(path) as TextureImporter;
            if (!imp) throw new InvalidOperationException("Missing " + path + " (run art/burn_zones_20261122/atmosphere/make_textures.py)");
            bool tiling = name == "HazeNoise";
            var wrap = tiling ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            // Every sheet is linear data (normals, heat, density). The haze normal is decoded by hand, so Default type.
            if (imp.sRGBTexture || imp.alphaIsTransparency == tiling || imp.wrapMode != wrap || imp.streamingMipmaps || !imp.mipmapEnabled
                || imp.textureCompression != TextureImporterCompression.CompressedHQ || imp.maxTextureSize != 2048 || imp.textureType != TextureImporterType.Default)
            {
                imp.textureType = TextureImporterType.Default; imp.sRGBTexture = false;
                imp.alphaSource = TextureImporterAlphaSource.FromInput; imp.alphaIsTransparency = !tiling;
                imp.mipmapEnabled = true; imp.streamingMipmaps = false; imp.wrapMode = wrap; imp.filterMode = FilterMode.Bilinear;
                imp.maxTextureSize = 2048; imp.textureCompression = TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
            }
        }

        static void ImportSound(string name)
        {
            string path = AudioDir + name + ".wav";
            var imp = AssetImporter.GetAtPath(path) as AudioImporter;
            if (!imp) throw new InvalidOperationException("Missing " + path + " (run art/burn_zones_20261122/atmosphere/make_audio.py)");
            bool loop = name.EndsWith("_loop", StringComparison.Ordinal);
            var load = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            // Loops in Vorbis (Unity keeps the sample count); short one-shots in ADPCM, cheap to overlap.
            var format = loop ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            var s = imp.defaultSampleSettings;
            if (s.loadType == load && s.compressionFormat == format && s.sampleRateSetting == AudioSampleRateSetting.PreserveSampleRate && imp.loadInBackground == loop) return;
            s.loadType = load; s.compressionFormat = format; s.quality = .8f; s.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
            imp.defaultSampleSettings = s; imp.loadInBackground = loop;
            imp.SaveAndReimport();
        }

        static Texture2D LoadTexture(string name)
        {
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(TextureDir + "Burn_" + name + ".png");
            if (!tex) throw new InvalidOperationException("Texture not imported: " + name);
            return tex;
        }

        static Shader LoadShader(string file)
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(ShaderDir + file + ".shader");
            if (!shader) throw new InvalidOperationException("Shader not imported: " + file);
            return shader;
        }

        // ---- materials -----------------------------------------------------------------------------------------
        // The shaders use no keywords, so nothing can be stripped or lost when the material is saved.

        static Material LoadOrCreateMaterial(string name, Shader shader)
        {
            string path = MaterialDir + name + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat) { mat = new Material(shader) { name = name }; AssetDatabase.CreateAsset(mat, path); }
            if (mat.shader != shader) mat.shader = shader;
            // Re-building must not keep a value that the spec no longer sets.
            var defaults = new Material(shader);
            mat.CopyPropertiesFromMaterial(defaults);
            Object.DestroyImmediate(defaults);
            mat.name = name; mat.renderQueue = -1;
            return mat;
        }

        static Material ParticleMaterial(string name, MatSpec s)
        {
            var mat = LoadOrCreateMaterial(name, LoadShader(s.shader));
            mat.SetTexture("_BaseMap", LoadTexture(s.texture));
            mat.SetColor("_BaseColor", s.tint != null ? Hex(s.tint) : Color.white);
            if (s.colors != null)
                foreach (var kv in s.colors)
                {
                    Require(mat, kv.Key);
                    mat.SetColor(kv.Key, new Color(kv.Value[0], kv.Value[1], kv.Value[2], 1));   // [HDR] properties take linear values
                }
            if (s.floats != null)
                foreach (var kv in s.floats) { Require(mat, kv.Key); mat.SetFloat(kv.Key, kv.Value); }
            if (s.near != null) mat.SetVector("_CameraFade", new Vector4(s.near[0], s.near[1], 0, 0));
            if (s.far != null) mat.SetVector("_FarFade", new Vector4(s.far[0], s.far[1], 0, 0));
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static void Require(Material mat, string property)
        {
            if (!mat.HasProperty(property)) throw new InvalidOperationException(mat.name + " has no property " + property);
        }

        static Material HazeMaterial()
        {
            var mat = LoadOrCreateMaterial("BurnHeatHaze", LoadShader("HeatHaze"));
            mat.SetTexture("_NoiseMap", LoadTexture("HazeNoise"));
            mat.SetFloat("_HazeStrength", 1);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// Box round the ellipsoid that HeatHaze.shader traces (radius 1, half height 0.5); outward winding.
        static Mesh HazeMesh()
        {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(MeshPath);
            if (!mesh) { mesh = new Mesh { name = "BurnHazeVolume" }; AssetDatabase.CreateAsset(mesh, MeshPath); }
            var vertices = new Vector3[8];
            for (int i = 0; i < 8; i++) vertices[i] = new Vector3((i & 1) != 0 ? 1 : -1, (i & 2) != 0 ? .5f : -.5f, (i & 4) != 0 ? 1 : -1);
            mesh.Clear();
            mesh.vertices = vertices;
            mesh.triangles = new[]
            {
                0, 2, 1, 1, 2, 3,   // -Z
                4, 5, 6, 5, 7, 6,   // +Z
                0, 4, 2, 2, 4, 6,   // -X
                1, 3, 5, 3, 7, 5,   // +X
                0, 1, 4, 1, 5, 4,   // -Y
                2, 6, 3, 3, 6, 7    // +Y
            };
            mesh.RecalculateBounds();
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        static void HazeVolume(GameObject root, Mesh mesh, Material mat)
        {
            root.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = root.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            NoLighting(r);
        }

        static void NoLighting(Renderer r)
        {
            r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.Camera;
            r.allowOcclusionWhenDynamic = true;
        }

        // ---- particle systems ----------------------------------------------------------------------------------

        static void Particles(GameObject root, EffectSpec effect, Dictionary<string, Material> materials)
        {
            for (int i = 0; i < effect.layers.Length; i++)
            {
                var layer = effect.layers[i];
                var go = root;
                if (i > 0)
                {
                    go = new GameObject(layer.detail ? layer.name + " (detail)" : layer.name);
                    go.transform.SetParent(root.transform, false);
                }
                if (!materials.TryGetValue(layer.mat, out var mat)) throw new InvalidOperationException("effects.json: no material " + layer.mat);
                System(go, effect, layer, mat);
            }
        }

        static void System(GameObject go, EffectSpec effect, LayerSpec s, Material mat)
        {
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);   // duration cannot change while playing

            var main = ps.main;
            main.duration = effect.duration > 0 ? effect.duration : 5;
            main.loop = effect.loop;
            main.prewarm = effect.loop && effect.prewarm;
            main.playOnAwake = effect.loop;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.scalingMode = effect.scaling == "shape" ? ParticleSystemScalingMode.Shape : ParticleSystemScalingMode.Hierarchy;
            // A vent or a jet must look right when the player turns round to it, hence catch-up and not plain Pause.
            main.cullingMode = !effect.loop || effect.follows ? ParticleSystemCullingMode.AlwaysSimulate : ParticleSystemCullingMode.PauseAndCatchup;
            main.maxParticles = s.max;
            main.startDelay = 0;
            main.startLifetime = Range(s.life);
            main.startSpeed = Range(s.speed);
            main.startSize = Range(s.size);
            main.gravityModifier = s.gravity;
            main.startRotation = s.rot != null ? new ParticleSystem.MinMaxCurve(s.rot[0] * Mathf.Deg2Rad, s.rot[1] * Mathf.Deg2Rad) : new ParticleSystem.MinMaxCurve(0);
            main.startColor = s.start != null ? new ParticleSystem.MinMaxGradient(Hex(s.start[0]), Hex(s.start[1])) : new ParticleSystem.MinMaxGradient(Color.white);

            var emission = ps.emission;
            emission.enabled = true;
            emission.rateOverTime = s.rate;
            emission.rateOverDistance = 0;
            emission.SetBursts(s.bursts != null ? s.bursts.Select(b => new ParticleSystem.Burst(b[0], (short)b[1])).ToArray() : new ParticleSystem.Burst[0]);

            SetShape(ps, s.shape);

            if (s.vel != null)
            {
                // The three axes are set before the module is enabled: they must share one curve mode, and an enabled
                // module complains between the assignments.
                var v = ps.velocityOverLifetime;
                v.enabled = false;
                v.space = ParticleSystemSimulationSpace.World;
                v.x = new ParticleSystem.MinMaxCurve(s.vel[0], s.vel[1]);
                v.y = new ParticleSystem.MinMaxCurve(s.vel[2], s.vel[3]);
                v.z = new ParticleSystem.MinMaxCurve(s.vel[4], s.vel[5]);
                v.speedModifier = new ParticleSystem.MinMaxCurve(1);
                v.enabled = true;
            }
            if (s.noise != null)
            {
                var n = ps.noise;
                n.enabled = true; n.separateAxes = false;
                n.strength = new ParticleSystem.MinMaxCurve(s.noise[0]);
                n.frequency = s.noise[1];
                n.scrollSpeed = new ParticleSystem.MinMaxCurve(s.noise[2]);
                n.octaveCount = 1; n.quality = ParticleSystemNoiseQuality.Medium; n.damping = true;
            }
            if (s.damp != null)
            {
                var d = ps.limitVelocityOverLifetime;
                d.enabled = true; d.separateAxes = false;
                d.limit = new ParticleSystem.MinMaxCurve(s.damp[0]);
                d.dampen = s.damp[1];
            }
            if (s.grow != null)
            {
                float top = s.grow.Max();
                var keys = s.grow.Select((value, k) => new Keyframe(k / (float)(s.grow.Length - 1), value / top)).ToArray();
                var curve = new AnimationCurve(keys);
                for (int k = 0; k < keys.Length; k++) curve.SmoothTangents(k, 0);
                var size = ps.sizeOverLifetime;
                size.enabled = true; size.separateAxes = false;
                size.size = new ParticleSystem.MinMaxCurve(top, curve);
            }
            if (s.spin != null)
            {
                var rot = ps.rotationOverLifetime;
                rot.enabled = true; rot.separateAxes = false;
                rot.z = new ParticleSystem.MinMaxCurve(s.spin[0] * Mathf.Deg2Rad, s.spin[1] * Mathf.Deg2Rad);
            }
            if (s.fade != null)
            {
                if (s.fade.Length > 8) throw new InvalidOperationException(s.name + ": a gradient has at most eight keys");
                var gradient = new Gradient();
                gradient.SetKeys(
                    s.fade.Select(k => new GradientColorKey(Hex(Convert.ToString(k[1], CultureInfo.InvariantCulture)), Number(k[0]))).ToArray(),
                    s.fade.Select(k => new GradientAlphaKey(Number(k[2]), Number(k[0]))).ToArray());
                var colour = ps.colorOverLifetime;
                colour.enabled = true;
                colour.color = new ParticleSystem.MinMaxGradient(gradient);
            }
            if (s.sheet != null)
            {
                var sheet = ps.textureSheetAnimation;
                sheet.enabled = true;
                sheet.mode = ParticleSystemAnimationMode.Grid;
                sheet.numTilesX = s.sheet.tiles; sheet.numTilesY = s.sheet.tiles;
                sheet.animation = ParticleSystemAnimationType.WholeSheet;
                sheet.timeMode = ParticleSystemAnimationTimeMode.Lifetime;
                sheet.cycleCount = 1;
                // Frames are normalised over the sheet. The sheets loop, so any start frame is a good one.
                sheet.startFrame = new ParticleSystem.MinMaxCurve(0, .999f);
                sheet.frameOverTime = s.sheet.still
                    ? new ParticleSystem.MinMaxCurve(0)
                    : new ParticleSystem.MinMaxCurve(Mathf.Min(s.sheet.span, .999f), AnimationCurve.Linear(0, 0, 1, 1));
            }

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            NoLighting(r);
            r.SetActiveVertexStreams(Streams);
            if (s.stretch != null)
            {
                r.renderMode = ParticleSystemRenderMode.Stretch;
                r.cameraVelocityScale = 0; r.velocityScale = s.stretch[0]; r.lengthScale = s.stretch[1];
            }
            else
            {
                r.renderMode = ParticleSystemRenderMode.Billboard;
                r.alignment = ParticleSystemRenderSpace.View;
                r.allowRoll = false;   // flames and gas stay upright
            }
            if (s.flip) r.flip = new Vector3(.5f, 0, 0);
            r.sortMode = mat.shader.name.EndsWith("BurnSmoke", StringComparison.Ordinal) ? ParticleSystemSortMode.Distance : ParticleSystemSortMode.None;
            r.sortingFudge = s.order;
            r.minParticleSize = s.screen != null ? s.screen[0] : 0;
            r.maxParticleSize = s.screen != null ? s.screen[1] : .6f;
        }

        static void SetShape(ParticleSystem ps, ShapeSpec s)
        {
            var shape = ps.shape;
            shape.enabled = true;
            shape.rotation = Vector3.zero; shape.scale = Vector3.one;
            shape.position = s.pos != null ? new Vector3(s.pos[0], s.pos[1], s.pos[2]) : Vector3.zero;
            var toUp = new Vector3(-90, 0, 0);   // these shapes emit along +Z, or lie in XY
            switch (s.type)
            {
                case "cone": shape.shapeType = ParticleSystemShapeType.Cone; shape.angle = s.angle; shape.rotation = toUp; break;
                case "circle": shape.shapeType = ParticleSystemShapeType.Circle; shape.rotation = toUp; break;
                case "hemisphere": shape.shapeType = ParticleSystemShapeType.Hemisphere; shape.rotation = toUp; break;
                case "sphere": shape.shapeType = ParticleSystemShapeType.Sphere; break;
                case "box":
                    shape.shapeType = ParticleSystemShapeType.Box; shape.scale = new Vector3(s.box[0], s.box[1], s.box[2]);
                    return;
                default: throw new InvalidOperationException("Unknown shape " + s.type);
            }
            shape.radius = s.radius;
            shape.radiusThickness = s.thickness;
        }

        static ParticleSystem.MinMaxCurve Range(float[] v) => new ParticleSystem.MinMaxCurve(v[0], v[1]);
        static float Number(object o) => Convert.ToSingle(o, CultureInfo.InvariantCulture);
        static Color Hex(string html)
        {
            if (!ColorUtility.TryParseHtmlString(html, out var colour)) throw new InvalidOperationException("Bad colour " + html);
            return colour;
        }

        // ---- the local grade -----------------------------------------------------------------------------------
        // A local volume lerps each overridden value from the city grade, so only three overrides are set: exposure
        // stays with the day/night clock and warm highlights stay with the city profile's own highlight wheel.

        static void Grade()
        {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(GradePath);
            if (!profile)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                profile.name = "BurnGrade";
                AssetDatabase.CreateAsset(profile, GradePath);
            }
            var adjust = Component<ColorAdjustments>(profile);
            adjust.SetAllOverridesTo(false);
            adjust.active = true;
            adjust.saturation.Override(-13);   // city -6
            adjust.contrast.Override(27);      // city 24
            var tones = Component<ShadowsMidtonesHighlights>(profile);
            tones.SetAllOverridesTo(false);
            tones.active = true;
            tones.midtones.Override(new Vector4(.965f, .995f, 1.03f, -.01f));
            EditorUtility.SetDirty(adjust); EditorUtility.SetDirty(tones); EditorUtility.SetDirty(profile);
        }

        static T Component<T>(VolumeProfile profile) where T : VolumeComponent
        {
            profile.components.RemoveAll(c => !c);
            if (profile.TryGet<T>(out var existing)) return existing;
            var c2 = profile.Add<T>(false);
            AssetDatabase.AddObjectToAsset(c2, profile);
            return c2;
        }

        // ---- verify --------------------------------------------------------------------------------------------

        /// Reads the saved assets only. Returns PASS and the particle budget, or throws with every problem found.
        public static string Verify()
        {
            var problems = new List<string>();
            var budget = new List<string>();
            foreach (var name in TextureNames)
            {
                var imp = AssetImporter.GetAtPath(TextureDir + "Burn_" + name + ".png") as TextureImporter;
                if (!imp) problems.Add("texture missing: " + name);
                else if (imp.sRGBTexture) problems.Add("data texture imported as sRGB: " + name);
            }
            foreach (var name in SoundNames)
            {
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + name + ".wav");
                if (!clip) problems.Add("sound missing: " + name);
                else if (clip.channels != 1 || clip.frequency != 44100) problems.Add("sound is not mono 44.1 kHz: " + name);
            }
            foreach (var name in ShaderNames)
            {
                var shader = AssetDatabase.LoadAssetAtPath<Shader>(ShaderDir + name + ".shader");
                if (!shader) problems.Add("shader missing: " + name);
                else if (ShaderUtil.ShaderHasError(shader)) problems.Add("shader has errors: " + name);
            }
            foreach (var name in EffectNames) CheckPrefab(name, problems, budget);

            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(GradePath);
            if (!profile) problems.Add("BurnGrade missing");
            else
            {
                if (!profile.TryGet<ColorAdjustments>(out var a) || !a.saturation.overrideState || !a.contrast.overrideState) problems.Add("BurnGrade colour adjustments incomplete");
                else if (a.postExposure.overrideState) problems.Add("BurnGrade overrides the clock's exposure");
                if (!profile.TryGet<ShadowsMidtonesHighlights>(out var t) || !t.midtones.overrideState) problems.Add("BurnGrade midtones missing");
                if (profile.components.Any(c => c && !AssetDatabase.Contains(c))) problems.Add("BurnGrade component not saved in the asset");
            }
            if (problems.Count > 0) throw new InvalidOperationException("Burn FX verify failed: " + string.Join("; ", problems));
            return "PASS " + string.Join(", ", budget);
        }

        static void CheckPrefab(string name, List<string> problems, List<string> budget)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabDir + name + ".prefab");
            if (!prefab) { problems.Add("prefab missing: " + name); return; }
            if (prefab.GetComponentsInChildren<Light>(true).Length > 0) problems.Add(name + ": has a light");
            if (prefab.GetComponentsInChildren<Collider>(true).Length > 0) problems.Add(name + ": has a collider");
            if (prefab.GetComponentsInChildren<MonoBehaviour>(true).Length > 0) problems.Add(name + ": has a script");
            foreach (var r in prefab.GetComponentsInChildren<Renderer>(true))
            {
                var mat = r.sharedMaterial;
                string at = name + "/" + r.name;
                if (!mat || !mat.shader) { problems.Add(at + ": no material"); continue; }
                string map = r is ParticleSystemRenderer ? "_BaseMap" : "_NoiseMap";
                if (!mat.shader.name.StartsWith("Athen Hill/Burn Zones/", StringComparison.Ordinal)) problems.Add(at + ": wrong shader " + mat.shader.name);
                else if (!mat.GetTexture(map)) problems.Add(at + ": material lost its texture");
                if (r.shadowCastingMode != ShadowCastingMode.Off) problems.Add(at + ": casts shadows");
                if (r is ParticleSystemRenderer particles)
                {
                    var streams = new List<ParticleSystemVertexStream>();
                    particles.GetActiveVertexStreams(streams);
                    if (!streams.SequenceEqual(Streams)) problems.Add(at + ": vertex streams do not match the shaders");
                }
            }
            if (name == "HeatHaze")
            {
                var mr = prefab.GetComponent<MeshRenderer>();
                var mf = prefab.GetComponent<MeshFilter>();
                if (!mr || !mf || !mf.sharedMesh) problems.Add("HeatHaze: root has no volume renderer");
                else if (mr.sharedMaterial && !mr.sharedMaterial.HasProperty("_HazeStrength")) problems.Add("HeatHaze: no _HazeStrength");
                return;
            }
            if (!prefab.GetComponent<ParticleSystem>()) problems.Add(name + ": root has no ParticleSystem");
            bool loop = !OneShots.Contains(name);
            int total = 0;
            foreach (var ps in prefab.GetComponentsInChildren<ParticleSystem>(true))
            {
                var main = ps.main;
                total += main.maxParticles;
                if (main.loop != loop || main.playOnAwake != loop) problems.Add(name + "/" + ps.name + ": loop or playOnAwake wrong");
                if (main.simulationSpace != ParticleSystemSimulationSpace.World) problems.Add(name + "/" + ps.name + ": not simulated in world space");
                var v = ps.velocityOverLifetime;
                if (v.enabled && (v.x.mode != v.y.mode || v.x.mode != v.z.mode)) problems.Add(name + "/" + ps.name + ": velocity curve modes differ");
            }
            if (total > (name == "AshField" ? 900 : 360)) problems.Add(name + ": particle budget exceeded (" + total + ")");
            budget.Add(name + " " + total);
        }
    }
}
