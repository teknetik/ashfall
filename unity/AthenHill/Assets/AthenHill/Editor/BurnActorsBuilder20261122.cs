using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    /// <summary>
    /// 22 November 2026, burn zones: the two threats that are not droids, as FeralDroid enemies (organic = true).
    ///  * CinderHound     level 1, melee: a feral dog; pale eyeshine is the tell (FeralDroid's glow on an emission mask);
    ///  * ScavengerGun    level 2, ranged: a scrap long gun held in both hands, slug bolts, a thin glint as the aim tell;
    ///  * ScavengerBlade  level 2, melee: a pry-bar cleaver, an overhead chop.
    /// Art and provenance: art/burn_zones_20261122/actors (README; tools/ship.py copies the files into Art/BurnZones/Actors).
    /// The GLBs carry no images and no animation; Source/ holds one animation-only GLB per clip, rebased here onto the
    /// parent of Hips (glTFast may fold `Armature` into the instance root). Nothing is measured in the open scene:
    /// everything is assembled in a preview scene, and no scene is saved.
    /// Build() is idempotent and works with -nographics. Verify() returns "OK ..." or the list of problems.
    /// </summary>
    public static class BurnActorsBuilder20261122
    {
        const string Art = "Assets/AthenHill/Art/BurnZones/Actors/";
        const string ModelDir = Art + "Models/", SourceDir = Art + "Source/", TexDir = Art + "Textures/", MatDir = Art + "Materials/", ClipDir = Art + "Clips/";
        const string DataPath = Art + "actors.json";
        const string PrefabDir = "Assets/AthenHill/Prefabs/BurnZones/";
        const string BoltPath = PrefabDir + "DroidBolt_Scavenger.prefab";
        const string Worker = "Assets/AthenHill/Prefabs/OuterBerms/FeralWorkerDroid.prefab";
        const string GunnerBolt = "Assets/AthenHill/Prefabs/BermsExpanse/DroidBolt_Gunner.prefab";
        const string LaserSource = "Assets/AthenHill/Art/BermsExpanse/Materials/DroidAimLaser.mat";
        const string ZoneAudio = "Assets/AthenHill/Audio/BurnZones/";
        const string RifleAudio = "Assets/AthenHill/Audio/ElevenLabs/Combat/Rifle/";
        const string StepAudio = "Assets/AthenHill/Audio/ElevenLabs/Footsteps/";
        /// Bounds are padded by this much over the sampled envelope of every clip.
        const float BoundsPadding = 1.12f;

        class Spec
        {
            public string name, display, loot, weapon, voice, steps;
            public string[] clips, feet;
            public float health, height, lod0, weakRadius, stepVolume;
            public Vector3 aim, capCentre, weakAt;
            public float capRadius, capLength;
            public int capAxis, level, experience;
            public Action<FeralDroid> tune;
            public bool Hound => weapon == null;
            public string Prefab => PrefabDir + name + ".prefab";
        }

        static readonly string[] Loops = { "idle", "aim", "walk", "run", "strafe_left", "strafe_right" };
        static readonly string[] MeleeClips = { "idle", "walk", "run", "attack", "hit", "death" };
        static readonly string[] GunClips = { "idle", "aim", "attack", "walk", "run", "strafe_left", "strafe_right", "hit", "death" };

        static Spec[] Specs() => new[]
        {
            new Spec
            {
                name = "CinderHound", display = "Cinder hound", loot = "loot_cinder_hound", voice = "hound", steps = "sand-walk", stepVolume = .22f,
                clips = MeleeClips, feet = new[] { "LeftFrontToeBase", "RightFrontToeBase", "LeftHindToeBase", "RightHindToeBase" },
                health = 55, height = 1.4f, lod0 = .13f, level = 1, experience = 10,
                aim = new Vector3(0, .52f, .12f), capCentre = new Vector3(0, .48f, .06f), capRadius = .29f, capLength = 1.28f, capAxis = 2,
                weakAt = new Vector3(0, .775f, .52f), weakRadius = .13f,
                tune = d =>
                {
                    d.wanderSpeed = .95f; d.wanderRadius = 6; d.chaseSpeed = 5.6f; d.turnSpeed = 10; d.aggroRadius = 17; d.leashRadius = 32;
                    d.attackRange = 1.55f; d.strikeDamage = 10; d.windupSeconds = .5f; d.recoverSeconds = .75f; d.flank = .9f;
                    d.alertSeconds = .45f; d.staggerSeconds = .3f; d.staggerImmunity = 1.2f; d.separation = 1.2f; d.repairPerSecond = 3;
                    d.footLift = .035f; d.footPlant = .018f;
                    d.glowCalm = new Color(.22f, .2f, .12f); d.glowHostile = new Color(.95f, .86f, .5f); d.glowWindup = new Color(2.1f, 1.8f, .95f); d.hitFlash = .35f;
                },
            },
            new Spec
            {
                name = "ScavengerGun", display = "Berms scavenger", loot = "loot_berms_scavenger", voice = "scav", steps = "gravel-walk", stepVolume = .38f,
                weapon = "ScrapLongGun", clips = GunClips, feet = new[] { "LeftToeBase", "RightToeBase" },
                health = 95, height = 1.8f, lod0 = .14f, level = 2, experience = 25,
                aim = new Vector3(0, 1.3f, 0), capCentre = new Vector3(0, .9f, 0), capRadius = .33f, capLength = 1.8f, capAxis = 1,
                weakAt = new Vector3(0, 1.65f, .05f), weakRadius = .15f,
                tune = d =>
                {
                    d.attackMode = DroidAttack.Ranged; d.wanderSpeed = 1.2f; d.wanderRadius = 3.5f; d.chaseSpeed = 3.7f; d.strafeSpeed = 1.5f; d.turnSpeed = 7;
                    d.aggroRadius = 22; d.leashRadius = 40; d.fireRange = 26; d.preferredRange = 15; d.retreatRange = 6;
                    d.burstCount = 2; d.burstInterval = .34f; d.boltDamage = 8; d.boltSpeed = 38; d.aimSpread = 1.7f; d.leadFactor = .4f;
                    d.windupSeconds = .95f; d.volleyPause = new Vector2(1.6f, 2.7f); d.recoverSeconds = .9f; d.fireClipPerShot = true;
                    d.alertSeconds = .8f; d.staggerSeconds = .38f; d.staggerImmunity = 1.4f; d.separation = 2.2f; d.repairPerSecond = 2;
                },
            },
            new Spec
            {
                name = "ScavengerBlade", display = "Berms scavenger", loot = "loot_berms_scavenger", voice = "scav", steps = "gravel-walk", stepVolume = .45f,
                weapon = "PryBarBlade", clips = MeleeClips, feet = new[] { "LeftToeBase", "RightToeBase" },
                health = 110, height = 1.8f, lod0 = .14f, level = 2, experience = 22,
                aim = new Vector3(0, 1.22f, .05f), capCentre = new Vector3(0, .88f, .03f), capRadius = .4f, capLength = 1.76f, capAxis = 1,
                weakAt = new Vector3(0, 1.58f, .05f), weakRadius = .15f,
                tune = d =>
                {
                    d.wanderSpeed = 1.15f; d.wanderRadius = 3; d.chaseSpeed = 4.2f; d.turnSpeed = 7.5f; d.aggroRadius = 20; d.leashRadius = 36;
                    d.attackRange = 1.65f; d.strikeDamage = 15; d.windupSeconds = .65f; d.recoverSeconds = .85f; d.flank = .4f;
                    d.alertSeconds = .7f; d.staggerSeconds = .4f; d.staggerImmunity = 1.5f; d.separation = 1.4f; d.repairPerSecond = 2;
                },
            },
        };

        // ------------------------------------------------------------------ entry points
        public static void Build()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new Exception("BurnActorsBuilder20261122: exit Play first.");
            foreach (var dir in new[] { MatDir, PrefabDir }.Concat(Specs().Select(s => ClipDir + s.name + "/"))) Directory.CreateDirectory(dir);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            if (!File.Exists(DataPath)) throw new FileNotFoundException("Burn-zone actor art is missing: run art/burn_zones_20261122/actors/tools/ship.py", DataPath);
            var data = JObject.Parse(File.ReadAllText(DataPath));
            ImportModels();
            ImportTextures();
            var bolt = BuildBolt();
            foreach (var spec in Specs())
            {
                var stats = BuildActor(spec, (JObject)data[spec.name], bolt);
                Debug.Log("BurnActorsBuilder20261122: " + stats);
            }
            AssetDatabase.SaveAssets();
        }

        /// -executeMethod AthenHill.Editor.BurnActorsBuilder20261122.BuildBatch -batchmode -nographics -quit
        public static void BuildBatch()
        {
            try
            {
                Build();
                var result = Verify();
                Debug.Log("BurnActorsBuilder20261122 verify: " + result);
                if (!result.StartsWith("OK")) EditorApplication.Exit(1);
            }
            catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
        }

        // ------------------------------------------------------------------ import
        static void ImportModels()
        {
            var paths = new List<string>();
            foreach (var s in Specs())
            {
                paths.Add(ModelDir + s.name + ".glb");
                paths.AddRange(s.clips.Select(c => SourceDir + s.name + "_" + c + ".glb"));
            }
            foreach (var path in paths)
            {
                if (!File.Exists(path)) throw new FileNotFoundException("Missing actor file", path);
                var importer = AssetImporter.GetAtPath(path);
                if (!importer) { AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport); importer = AssetImporter.GetAtPath(path); }
                if (!importer) throw new Exception("No importer for " + path);
                var so = new SerializedObject(importer);
                var method = so.FindProperty("importSettings.animationMethod") ?? throw new Exception("Expected glTFast import settings on " + path);
                int legacy = Array.IndexOf(method.enumNames, "Legacy");
                if (method.enumValueIndex == legacy) continue;
                method.enumValueIndex = legacy; so.ApplyModifiedPropertiesWithoutUndo(); importer.SaveAndReimport();
            }
        }

        static void ImportTextures()
        {
            foreach (var path in Directory.GetFiles(TexDir, "*.png").Select(p => p.Replace('\\', '/')).OrderBy(p => p))
            {
                if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) throw new Exception("No texture importer for " + path);
                var file = Path.GetFileNameWithoutExtension(path);
                bool normal = file.EndsWith("_Normal"), mask = file.EndsWith("_Mask");
                var type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                var alpha = mask ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
                bool same = ti.textureType == type && ti.sRGBTexture == (!normal && !mask) && ti.alphaSource == alpha && ti.maxTextureSize == 2048 && ti.anisoLevel == 8
                            && ti.mipmapEnabled && ti.streamingMipmaps && !ti.alphaIsTransparency && ti.textureCompression == TextureImporterCompression.CompressedHQ;
                if (same) continue;
                ti.textureType = type; ti.sRGBTexture = !normal && !mask; ti.alphaSource = alpha; ti.alphaIsTransparency = false;
                ti.maxTextureSize = 2048; ti.anisoLevel = 8; ti.mipmapEnabled = true; ti.streamingMipmaps = true; ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.SaveAndReimport();
            }
        }

        static T Need<T>(string path) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            return asset ? asset : throw new Exception("Missing " + path);
        }

        static Material LitMaterial(string stem)
        {
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (!shader) throw new Exception("URP Lit not found");
            var path = MatDir + stem + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(shader) { name = stem }; AssetDatabase.CreateAsset(m, path); }
            m.shader = shader;
            m.SetTexture("_BaseMap", Need<Texture2D>(TexDir + stem + "_BaseMap.png")); m.SetColor("_BaseColor", Color.white);
            m.SetTexture("_BumpMap", Need<Texture2D>(TexDir + stem + "_Normal.png")); m.SetFloat("_BumpScale", 1); m.EnableKeyword("_NORMALMAP");
            m.SetTexture("_MetallicGlossMap", Need<Texture2D>(TexDir + stem + "_Mask.png")); m.EnableKeyword("_METALLICSPECGLOSSMAP"); m.SetFloat("_Smoothness", 1);
            var emission = AssetDatabase.LoadAssetAtPath<Texture2D>(TexDir + stem + "_Emission.png");
            m.SetTexture("_EmissionMap", emission);
            if (emission)
            {
                m.SetColor("_EmissionColor", new Color(.22f, .2f, .12f)); m.EnableKeyword("_EMISSION");
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            else
            {
                m.SetColor("_EmissionColor", Color.black); m.DisableKeyword("_EMISSION");
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            }
            m.SetFloat("_Cull", 2); m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// A copy of an existing effect material in another colour.
        static Material Tinted(string name, Material source, Color colour)
        {
            if (!source) return null;
            var path = MatDir + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(source) { name = name }; AssetDatabase.CreateAsset(m, path); }
            else { m.shader = source.shader; m.CopyPropertiesFromMaterial(source); }
            foreach (var p in new[] { "_BaseColor", "_Color", "_TintColor" }) if (m.HasProperty(p)) m.SetColor(p, colour);
            EditorUtility.SetDirty(m);
            return m;
        }

        // ------------------------------------------------------------------ the slug
        static DroidBolt BuildBolt()
        {
            Need<GameObject>(GunnerBolt);
            var root = PrefabUtility.LoadPrefabContents(GunnerBolt);
            try
            {
                root.name = "DroidBolt_Scavenger";
                var bolt = root.GetComponent<DroidBolt>();
                if (!bolt) throw new Exception("The gunner bolt has no DroidBolt");
                bolt.splashDamage = 0; bolt.splashRadius = 0; bolt.hitRadius = .26f; bolt.maxDistance = 70;
                var slug = new Color(.86f, .68f, .22f);
                if (bolt.core)
                {
                    bolt.core.localScale = new Vector3(.045f, .045f, .3f);
                    var r = bolt.core.GetComponent<Renderer>();
                    if (r) r.sharedMaterial = Tinted("ScavengerSlugCore", r.sharedMaterial, slug * 1.5f);
                }
                if (bolt.trail)
                {
                    bolt.trail.time = .075f;
                    bolt.trail.widthCurve = new AnimationCurve(new Keyframe(0, .035f), new Keyframe(1, 0));
                    var dirty = new Color(.62f, .52f, .3f);
                    bolt.trail.sharedMaterial = Tinted("ScavengerSlugTrail", bolt.trail.sharedMaterial, dirty);
                    bolt.trail.colorGradient = new Gradient { colorKeys = new[] { new GradientColorKey(dirty, 0), new GradientColorKey(new Color(.4f, .36f, .3f), 1) }, alphaKeys = new[] { new GradientAlphaKey(.8f, 0), new GradientAlphaKey(0, 1) } };
                }
                foreach (var ps in (bolt.glow ?? new ParticleSystem[0]).Concat(new[] { bolt.impactFlash }).Where(p => p))
                {
                    var main = ps.main;
                    main.startColor = new Color(slug.r, slug.g, slug.b, .5f);
                    main.startSizeMultiplier *= .5f;
                }
                if (bolt.impact)
                {
                    var main = bolt.impact.main;
                    main.startColor = new ParticleSystem.MinMaxGradient(new Color(.9f, .72f, .35f), new Color(.5f, .44f, .36f));
                    main.startSizeMultiplier *= .7f;
                }
                var saved = PrefabUtility.SaveAsPrefabAsset(root, BoltPath, out bool ok);
                if (!ok || !saved) throw new Exception("Bolt prefab save failed");
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            return Need<GameObject>(BoltPath).GetComponent<DroidBolt>();
        }

        // ------------------------------------------------------------------ geometry
        static Vector3[] Skin(SkinnedMeshRenderer r, Transform space)
        {
            var mesh = r.sharedMesh; var bones = r.bones; var bind = mesh.bindposes;
            var m = new Matrix4x4[bones.Length];
            for (int i = 0; i < m.Length; i++) m[i] = space.worldToLocalMatrix * bones[i].localToWorldMatrix * bind[i];
            var v = mesh.vertices; var w = mesh.boneWeights; var p = new Vector3[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var b = w[i];
                p[i] = m[b.boneIndex0].MultiplyPoint3x4(v[i]) * b.weight0 + m[b.boneIndex1].MultiplyPoint3x4(v[i]) * b.weight1
                     + m[b.boneIndex2].MultiplyPoint3x4(v[i]) * b.weight2 + m[b.boneIndex3].MultiplyPoint3x4(v[i]) * b.weight3;
            }
            return p;
        }

        static Transform Find(Transform[] all, string name) => all.FirstOrDefault(t => t.name == name) ?? throw new Exception("Missing node " + name);

        static void FitBounds(SkinnedMeshRenderer r, GameObject host, AnimationClip[] clips)
        {
            var space = r.rootBone ? r.rootBone : r.transform;
            var lo = Vector3.one * float.MaxValue; var hi = -lo;
            foreach (var clip in clips)
            {
                int n = Mathf.Max(3, Mathf.CeilToInt(clip.length * 20));
                for (int k = 0; k <= n; k++)
                {
                    clip.SampleAnimation(host, clip.length * k / n);
                    foreach (var p in Skin(r, space)) { lo = Vector3.Min(lo, p); hi = Vector3.Max(hi, p); }
                }
            }
            var b = new Bounds(); b.SetMinMax(lo, hi);
            r.localBounds = new Bounds(b.center, b.size * BoundsPadding);
        }

        // ------------------------------------------------------------------ clips
        static AnimationClip DeriveClip(Spec s, string name)
        {
            var from = SourceDir + s.name + "_" + name + ".glb";
            var source = AssetDatabase.LoadAllAssetsAtPath(from).OfType<AnimationClip>().FirstOrDefault(c => c && c.legacy) ?? throw new Exception("No legacy clip in " + from);
            var wrap = Loops.Contains(name) ? WrapMode.Loop : name == "death" ? WrapMode.ClampForever : WrapMode.Once;
            var clip = new AnimationClip { name = name, legacy = true, frameRate = source.frameRate, wrapMode = wrap };
            int kept = 0, root = 0;
            foreach (var binding in AnimationUtility.GetCurveBindings(source))
            {
                var parts = binding.path.Split('/');
                int at = Array.IndexOf(parts, "Hips");
                if (at < 0) continue;       // the Armature node itself
                string prop = binding.propertyName, bone = parts[parts.Length - 1];
                bool rotation = prop.StartsWith("m_LocalRotation") || prop.StartsWith("localRotation");
                bool position = (prop.StartsWith("m_LocalPosition") || prop.StartsWith("localPosition")) && (bone == "Hips" || bone == "Weapon");
                if (!rotation && !position) continue;
                if (position && bone == "Hips") root++;
                clip.SetCurve(string.Join("/", parts.Skip(at)), typeof(Transform),
                    prop.Replace("m_LocalRotation", "localRotation").Replace("m_LocalPosition", "localPosition"), AnimationUtility.GetEditorCurve(source, binding));
                kept++;
            }
            if (root != 3 || kept < 20) throw new Exception($"{from}: {kept} curves, {root} Hips translation curves");
            clip.EnsureQuaternionContinuity();
            var target = ClipDir + s.name + "/" + name + ".anim";
            var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(target);
            if (existing)
            {
                EditorUtility.CopySerialized(clip, existing); existing.name = name; existing.wrapMode = wrap;
                Object.DestroyImmediate(clip); EditorUtility.SetDirty(existing);
                return existing;
            }
            AssetDatabase.CreateAsset(clip, target);
            return Need<AnimationClip>(target);
        }

        // ------------------------------------------------------------------ effects and sound
        /// The worker's foot dust as a child: never its sparks, smoke or lights.
        static ParticleSystem Dust(ParticleSystem source, GameObject templateRoot, Transform parent, string name, float size, Color colour)
        {
            if (!source || source.gameObject == templateRoot) return null;
            var go = Object.Instantiate(source.gameObject, parent);
            go.name = name; go.transform.localPosition = Vector3.zero;
            foreach (Transform child in go.transform.Cast<Transform>().ToArray()) Object.DestroyImmediate(child.gameObject);
            var ps = go.GetComponent<ParticleSystem>();
            var main = ps.main;
            main.playOnAwake = false; main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startColor = colour; main.startSizeMultiplier *= size;
            return ps;
        }

        static AudioClip Zone(string name) => AssetDatabase.LoadAssetAtPath<AudioClip>(ZoneAudio + name + ".wav");

        static AudioClip[] Numbered(string prefix, int count) => Enumerable.Range(1, count)
            .Select(i => AssetDatabase.LoadAssetAtPath<AudioClip>($"{prefix}-{i:00}.wav")).Where(c => c).ToArray();

        static void Sounds(Spec s, FeralDroid d, FeralDroid template)
        {
            var voice = new GameObject("Voice", typeof(AudioSource)).GetComponent<AudioSource>();
            voice.transform.SetParent(d.transform, false); voice.transform.localPosition = s.aim;
            voice.playOnAwake = false; voice.loop = false; voice.spatialBlend = 1; voice.dopplerLevel = 0;
            voice.rolloffMode = AudioRolloffMode.Linear; voice.minDistance = 3; voice.maxDistance = s.Hound ? 45 : 40;
            if (template.voice) voice.outputAudioMixerGroup = template.voice.outputAudioMixerGroup;
            d.voice = voice;
            d.hitClip = Zone(s.voice + "_hurt"); d.deathClip = Zone(s.voice + "_death");
            if (s.Hound)
            {
                // the snarl is the tell, so it plays at the start of the wind-up
                d.alertClip = Zone("hound_alert"); d.windupClip = Zone("hound_attack");
            }
            else if (d.attackMode == DroidAttack.Ranged)
            {
                d.windupClip = AssetDatabase.LoadAssetAtPath<AudioClip>(RifleAudio + "rifle-mech-01.wav"); d.windupVolume = .6f;
                d.fireVariants = Numbered(RifleAudio + "rifle-body", 4); d.fireClip = d.fireVariants.FirstOrDefault(); d.fireVolume = .8f;
            }
            else d.strikeClip = Zone("work_pry");
            d.footstepClips = Numbered(StepAudio + s.steps, 6); d.footstepVolume = s.stepVolume;
        }

        // ------------------------------------------------------------------ prefabs
        static string BuildActor(Spec s, JObject data, DroidBolt bolt)
        {
            if (data == null) throw new Exception(DataPath + " has no " + s.name);
            var templateRoot = Need<GameObject>(Worker);
            var template = templateRoot.GetComponent<FeralDroid>();
            var body = LitMaterial(s.name);
            var metal = s.weapon != null ? LitMaterial("ScavengerWeapons") : null;
            var clips = s.clips.ToDictionary(c => c, c => DeriveClip(s, c));
            var stage = EditorSceneManager.NewPreviewScene();
            try
            {
                var root = new GameObject(s.name) { layer = templateRoot.layer };
                SceneManager.MoveGameObjectToScene(root, stage);
                var visual = new GameObject("Visual").transform; visual.SetParent(root.transform, false);
                var rig = (GameObject)PrefabUtility.InstantiatePrefab(Need<GameObject>(ModelDir + s.name + ".glb"), stage);
                rig.transform.SetParent(visual, false);
                var all = rig.GetComponentsInChildren<Transform>(true);
                foreach (var t in all.Append(visual)) t.gameObject.layer = templateRoot.layer;
                var hips = Find(all, "Hips"); var head = Find(all, "Head");
                var host = hips.parent;
                if (root.transform.InverseTransformPoint(head.position).z < root.transform.InverseTransformPoint(hips.position).z - .15f) throw new Exception(s.name + " does not face +Z");
                var smrs = rig.GetComponentsInChildren<SkinnedMeshRenderer>(true).OrderByDescending(r => r.sharedMesh.vertexCount).ToArray();
                if (smrs.Length != 2) throw new Exception(s.name + ": expected LOD0 and LOD1, found " + smrs.Length);

                // rest pose: the head zone as an offset in the head bone's frame
                var weak = root.AddComponent<DroidWeakPoint>();
                weak.anchor = head; weak.radius = s.weakRadius; weak.label = "head"; weak.damageMultiplier = DroidWeakPoint.MultiplierFor(s.level);
                weak.offset = Quaternion.Inverse(head.rotation) * (root.transform.TransformPoint(s.weakAt) - head.position);

                foreach (var other in rig.GetComponentsInChildren<Animation>(true)) if (other.transform != host) Object.DestroyImmediate(other);
                var anim = host.GetComponent<Animation>();
                if (!anim) anim = host.gameObject.AddComponent<Animation>();
                var list = s.clips.Select(c => clips[c]).ToArray();
                foreach (var c in list)
                    foreach (var path in AnimationUtility.GetCurveBindings(c).Select(b => b.path).Distinct())
                        if (!host.Find(path)) throw new Exception($"{s.name}/{c.name}: '{path}' does not resolve from '{host.name}'");
                anim.playAutomatically = false; anim.clip = clips["idle"]; anim.cullingType = AnimationCullingType.BasedOnRenderers;
                AnimationUtility.SetAnimationClips(anim, list);

                foreach (var r in smrs)
                {
                    r.sharedMaterial = body; r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
                    r.skinnedMotionVectors = true; r.updateWhenOffscreen = false; r.quality = SkinQuality.Bone4;
                    FitBounds(r, host.gameObject, list);
                }
                var near = new List<Renderer> { smrs[0] }; var far = new List<Renderer> { smrs[1] };
                if (s.weapon != null)
                {
                    var r = Find(all, s.weapon).GetComponent<MeshRenderer>();
                    if (!r) throw new Exception(s.name + ": the weapon has no renderer");
                    r.sharedMaterial = metal; r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
                    near.Add(r); far.Add(r);
                }
                var lods = visual.gameObject.AddComponent<LODGroup>();
                lods.SetLODs(new[] { new LOD(s.lod0, near.ToArray()), new LOD(.012f, far.ToArray()) });
                // not RecalculateBounds: the skinned bounds are the envelope of every clip, deaths included
                lods.localReferencePoint = new Vector3(0, s.Hound ? .45f : .9f, 0); lods.size = s.height;

                var health = root.AddComponent<Health>(); health.max = s.health; health.aimOffset = s.aim; health.aimTarget = true;
                var d = root.AddComponent<FeralDroid>();
                d.kind = DroidKind.Walker; d.attackMode = DroidAttack.Melee; d.displayName = s.display; d.organic = true; d.armour = 0;
                d.slamEvery = 0; d.staggerThreshold = 0; d.groundMask = template.groundMask;
                s.tune(d);
                d.animationSource = anim;
                AnimationClip C(string n) => clips.TryGetValue(n, out var c) ? c : null;
                d.idle = C("idle"); d.walk = C("walk"); d.run = C("run"); d.attack = C("attack"); d.hit = C("hit"); d.death = C("death");
                d.aim = C("aim"); d.strafeLeft = C("strafe_left"); d.strafeRight = C("strafe_right");
                d.walkStrideSpeed = (float)data["walkStride"]; d.runStrideSpeed = (float)data["runStride"]; d.attackImpact = (float)data["attackImpact"];
                d.feet = s.feet.Select(n => Find(all, n)).ToArray();
                d.glowRenderers = s.Hound ? smrs.Cast<Renderer>().ToArray() : new Renderer[0];
                d.eyeLight = null; d.smoke = null; d.motorLoop = null; d.rollLoop = null;
                var grey = new Color(.5f, .46f, .41f, .5f);
                d.sparks = Dust(template.footDust, templateRoot, root.transform, "Hit dust", .55f, grey);
                d.footDust = Dust(template.footDust, templateRoot, root.transform, "Foot dust", s.Hound ? .6f : .85f, new Color(.6f, .54f, .46f, .45f));
                Sounds(s, d, template);

                if (d.attackMode == DroidAttack.Ranged)
                {
                    d.muzzle = Find(all, "Muzzle"); d.boltPrefab = bolt;
                    var glint = new GameObject("Aim glint", typeof(LineRenderer)).GetComponent<LineRenderer>();
                    glint.transform.SetParent(root.transform, false);
                    glint.useWorldSpace = true; glint.positionCount = 2; glint.numCapVertices = 2;
                    var straw = new Color(1f, .9f, .62f);
                    glint.sharedMaterial = Tinted("ScavengerAimGlint", Need<Material>(LaserSource), new Color(straw.r, straw.g, straw.b, .6f));
                    // FeralDroid drives widthMultiplier from 0.012 to 0.035: the curve keeps it a thread
                    glint.widthCurve = AnimationCurve.Constant(0, 1, .38f); glint.widthMultiplier = .012f;
                    glint.colorGradient = new Gradient { colorKeys = new[] { new GradientColorKey(straw, 0), new GradientColorKey(straw, 1) }, alphaKeys = new[] { new GradientAlphaKey(.85f, 0), new GradientAlphaKey(.18f, 1) } };
                    glint.shadowCastingMode = ShadowCastingMode.Off; glint.receiveShadows = false; glint.enabled = false;
                    d.aimLaser = glint;
                }

                var capsule = root.AddComponent<CapsuleCollider>();
                capsule.center = s.capCentre; capsule.radius = s.capRadius; capsule.height = s.capLength; capsule.direction = s.capAxis;
                var rb = root.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false; rb.mass = s.Hound ? 35 : 85;
                root.AddComponent<LootSource>().lootTableId = s.loot;
                var threat = root.AddComponent<DroidThreat>(); threat.level = s.level; threat.experience = s.experience; threat.armour = 0;

                clips["idle"].SampleAnimation(host.gameObject, 0);
                var saved = PrefabUtility.SaveAsPrefabAsset(root, s.Prefab, out bool ok);
                if (!ok || !saved) throw new Exception(s.name + " prefab save failed");
                return $"{s.name}: {Triangles(smrs[0])}/{Triangles(smrs[1])} tris, {smrs[0].bones.Length} bones, {list.Length} clips, host '{host.name}', strides {d.walkStrideSpeed:0.00}/{d.runStrideSpeed:0.00}";
            }
            finally { EditorSceneManager.ClosePreviewScene(stage); }
        }

        static long Triangles(SkinnedMeshRenderer r)
        {
            long n = 0;
            for (int i = 0; i < r.sharedMesh.subMeshCount; i++) n += r.sharedMesh.GetIndexCount(i) / 3;
            return n;
        }

        // ------------------------------------------------------------------ verify
        /// "OK ..." when all three prefabs are complete, otherwise one line per problem.
        public static string Verify()
        {
            var problems = new List<string>();
            foreach (var s in Specs())
            {
                if (!AssetDatabase.LoadAssetAtPath<GameObject>(s.Prefab)) { problems.Add(s.name + ": prefab missing (run Build)"); continue; }
                var root = PrefabUtility.LoadPrefabContents(s.Prefab);
                try { VerifyActor(s, root, problems); }
                catch (Exception e) { problems.Add(s.name + ": " + e.Message); }
                finally { PrefabUtility.UnloadPrefabContents(root); }
            }
            return problems.Count == 0 ? "OK burn-zone actors: CinderHound, ScavengerGun, ScavengerBlade" : string.Join("\n", problems);
        }

        static void VerifyActor(Spec s, GameObject root, List<string> problems)
        {
            void Check(bool ok, string what) { if (!ok) problems.Add(s.name + ": " + what); }
            var d = root.GetComponent<FeralDroid>();
            if (!d) { Check(false, "no FeralDroid"); return; }
            var health = root.GetComponent<Health>(); var loot = root.GetComponent<LootSource>();
            var threat = root.GetComponent<DroidThreat>(); var weak = root.GetComponent<DroidWeakPoint>();
            var capsule = root.GetComponent<CapsuleCollider>(); var rb = root.GetComponent<Rigidbody>();
            Check(root.GetComponentsInChildren<FeralDroid>(true).Length == 1, "a second FeralDroid is nested");
            Check(d.organic && d.kind == DroidKind.Walker && d.armour == 0, "organic walker without armour expected");
            Check(d.displayName == s.display, "display name " + d.displayName);
            Check(health && Mathf.Approximately(health.max, s.health), "health is not " + s.health);
            Check(loot && loot.lootTableId == s.loot, "loot table is not " + s.loot);
            Check(threat && threat.level == s.level, "threat level is not " + s.level);
            Check(weak && weak.anchor, "head weak point unbound");
            Check(capsule && capsule.direction == s.capAxis && rb && rb.isKinematic, "collider or body");
            Check(!d.eyeLight && !d.smoke && root.GetComponentsInChildren<Light>(true).Length == 0, "lights or smoke present");
            Check(d.sparks && d.footDust, "dust missing");
            Check(d.voice && d.voice.transform != root.transform, "voice source missing");
            if (File.Exists(ZoneAudio + s.voice + "_hurt.wav")) Check(d.hitClip && d.deathClip, "burn-zone voice clips unbound");
            foreach (var a in new[] { d.alertClip, d.windupClip, d.strikeClip, d.hitClip, d.deathClip, d.fireClip }.Concat(d.footstepClips))
                if (a) Check(!a.name.StartsWith("droid") && !a.name.StartsWith("gunner"), "robot sound inherited: " + a.name);
            Check(d.feet.Length == s.feet.Length && d.feet.All(f => f), "feet unbound");
            Check(d.walkStrideSpeed > .6f && d.walkStrideSpeed < 2f && d.runStrideSpeed > 3 && d.runStrideSpeed < 7, $"stride speeds {d.walkStrideSpeed}/{d.runStrideSpeed}");

            var smrs = root.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(r => r.sharedMesh).OrderByDescending(r => r.sharedMesh.vertexCount).ToArray();
            if (smrs.Length != 2 || !d.animationSource) { Check(false, "two skinned LODs and an Animation expected"); return; }
            long t0 = Triangles(smrs[0]), t1 = Triangles(smrs[1]);
            Check(t0 > 14000 && t0 < 24000 && t1 > 3500 && t1 < 8000, $"triangles {t0}/{t1}");
            Check(root.GetComponentInChildren<LODGroup>(true), "no LODGroup");
            foreach (var r in root.GetComponentsInChildren<Renderer>(true).Where(r => r is SkinnedMeshRenderer || r is MeshRenderer))
            {
                var m = r.sharedMaterial;
                Check(m && m.shader && m.shader.name == "Universal Render Pipeline/Lit", r.name + ": material is not URP Lit");
                if (!m) continue;
                Check(m.GetTexture("_BaseMap") && m.GetTexture("_BumpMap") && m.GetTexture("_MetallicGlossMap"), r.name + ": maps missing");
            }
            if (s.Hound) Check(d.glowRenderers.Length == 2 && smrs[0].sharedMaterial.GetTexture("_EmissionMap"), "eyeshine unbound");
            else Check(d.glowRenderers.Length == 0, "a scavenger must not glow");

            var host = d.animationSource.gameObject;
            var bound = AnimationUtility.GetAnimationClips(host);
            var slots = new List<AnimationClip> { d.idle, d.walk, d.run, d.attack, d.hit, d.death };
            if (d.attackMode == DroidAttack.Ranged) slots.AddRange(new[] { d.aim, d.strafeLeft, d.strafeRight });
            if (slots.Any(c => !c)) { Check(false, "clip slots empty"); return; }
            var t = root.transform;
            foreach (var name in s.clips)
            {
                var clip = bound.FirstOrDefault(c => c && c.name == name);
                if (!clip) { Check(false, name + " not on the Animation"); continue; }
                Check(clip.legacy, name + " is not legacy");
                var wrap = Loops.Contains(name) ? WrapMode.Loop : name == "death" ? WrapMode.ClampForever : WrapMode.Once;
                Check(clip.wrapMode == wrap, name + " wrap mode " + clip.wrapMode);
                int lost = AnimationUtility.GetCurveBindings(clip).Count(b => b.path.Length > 0 && !host.transform.Find(b.path));
                Check(lost == 0, $"{name}: {lost} paths do not bind");
                if (lost > 0) continue;
                clip.SampleAnimation(host, 0);
                var first = smrs[1].bones.Select(b => t.InverseTransformPoint(b.position)).ToArray();
                var moved = new float[first.Length];
                float low = float.MaxValue; bool inside = true;
                var space = smrs[1].rootBone ? smrs[1].rootBone : smrs[1].transform;
                var bounds = smrs[1].localBounds;
                int n = Mathf.Max(8, Mathf.CeilToInt(clip.length * 20));
                for (int k = 0; k <= n; k++)
                {
                    clip.SampleAnimation(host, clip.length * k / n);
                    for (int i = 0; i < first.Length; i++) moved[i] = Mathf.Max(moved[i], (t.InverseTransformPoint(smrs[1].bones[i].position) - first[i]).magnitude);
                    low = Mathf.Min(low, Skin(smrs[1], t).Min(p => p.y));
                    foreach (var p in Skin(smrs[1], space)) inside &= bounds.Contains(p);
                }
                Check(moved.Max() > .002f, name + " does not move");
                Check(low > -.08f && low < .05f, $"{name}: lowest point {low:0.000} m");
                Check(inside, name + " leaves the skinned bounds");
                if (Loops.Contains(name))
                {
                    clip.SampleAnimation(host, clip.length * .9999f);
                    float seam = 0;
                    for (int i = 0; i < first.Length; i++) seam = Mathf.Max(seam, (t.InverseTransformPoint(smrs[1].bones[i].position) - first[i]).magnitude);
                    Check(seam < .06f, $"{name}: loop seam {seam:0.000} m");
                }
            }
            var size = smrs[0].localBounds.size;
            Check(Mathf.Max(size.x, size.y, size.z) < 5 && Mathf.Min(size.x, size.y, size.z) > .2f, "bounds " + size);

            d.idle.SampleAnimation(host, 0);
            var pts = Skin(smrs[0], t);
            float tall = pts.Max(p => p.y) - pts.Min(p => p.y);
            if (s.Hound)
            {
                float length = pts.Max(p => p.z) - pts.Min(p => p.z);
                Check(tall > .68f && tall < .95f && length > 1.1f && length < 1.75f, $"hound size {tall:0.00} x {length:0.00} m");
                return;
            }
            Check(tall > 1.4f && tall < 1.9f, $"standing height {tall:0.00} m");
            var all = root.GetComponentsInChildren<Transform>(true);
            var weapon = Find(all, "Weapon");
            Check((weapon.position - Find(all, "RightHand").position).magnitude < .14f, "the weapon is out of the right hand");
            float reach = weapon.InverseTransformPoint(Find(all, "LeftHand").position).z;
            Check(reach > 0 && reach < .45f, $"left hand off the weapon (z {reach:0.00})");
            if (d.attackMode != DroidAttack.Ranged) return;
            Check(d.boltPrefab && d.aimLaser && d.muzzle, "bolt, glint or muzzle unbound");
            if (!d.muzzle) return;
            d.aim.SampleAnimation(host, 0);
            var forward = t.InverseTransformDirection(d.muzzle.forward);
            Check(forward.z > .97f, "aim: the muzzle does not point +Z " + forward);
            Check(t.InverseTransformPoint(d.muzzle.position).z > .5f, "aim: the muzzle is not in front of the body");
        }
    }
}
