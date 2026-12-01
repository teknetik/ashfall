using System;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace AthenHill.Editor
{
    public static class PipCompanionPass20261130
    {
        const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string Profile = "Assets/AthenHill/Data/PipCompanion.asset";
        public static void Install()
        {
            EditorSceneManager.OpenScene(Scene);
            var walker = Object.FindObjectsByType<PipWalker>(FindObjectsInactive.Include, FindObjectsSortMode.None).Single();
            T Ensure<T>(GameObject go) where T : Component { var component = go.GetComponent<T>(); return component ? component : go.AddComponent<T>(); }
            var profile = AssetDatabase.LoadAssetAtPath<PipCompanionProfile>(Profile);
            if (!profile) { profile = ScriptableObject.CreateInstance<PipCompanionProfile>(); AssetDatabase.CreateAsset(profile, Profile); }
            profile.localLines = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/AthenHill/Resources/PipVoice/lines.json");
            if (!profile.localLines) throw new Exception("Bake the local voice library before installation.");
            Directory.CreateDirectory("Assets/StreamingAssets/PipCompanion");
            File.Copy("../tools/pip_companion_bridge.py", "Assets/StreamingAssets/PipCompanion/pip_companion_bridge.py", true);
            var companion = Ensure<PipCompanion>(walker.gameObject);
            var speech = Ensure<PipSpeech>(walker.gameObject);
            var radial = Ensure<PipRadialMenu>(walker.gameObject);
            var voice = walker.transform.Find("Pip voice");
            if (!voice) { voice = new GameObject("Pip voice").transform; voice.SetParent(walker.transform, false); voice.localPosition = Vector3.up * .7f; }
            var source = Ensure<AudioSource>(voice.gameObject);
            source.playOnAwake = false; source.loop = false; source.spatialBlend = 1; source.dopplerLevel = 0;
            source.minDistance = 3; source.maxDistance = 28; source.rolloffMode = AudioRolloffMode.Linear;
            source.outputAudioMixerGroup = walker.speaker.outputAudioMixerGroup;
            Ensure<AudioHighPassFilter>(voice.gameObject).cutoffFrequency = 190;
            Ensure<AudioLowPassFilter>(voice.gameObject).cutoffFrequency = 6200;
            Ensure<AudioDistortionFilter>(voice.gameObject).distortionLevel = .055f;
            companion.walker = walker; companion.profile = profile; companion.speech = speech; companion.radial = radial;
            speech.companion = companion; speech.source = source; radial.companion = companion; walker.companion = companion;
            var pulse = Ensure<LineRenderer>(walker.gameObject);
            const string materialPath = "Assets/AthenHill/Art/PipRecovery/PipMaintenancePulse.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (!material)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                material.SetColor("_BaseColor", new Color(.3f, .9f, 1, 1));
                AssetDatabase.CreateAsset(material, materialPath);
            }
            pulse.sharedMaterial = material; pulse.useWorldSpace = true; pulse.positionCount = 2; pulse.enabled = false;
            pulse.startWidth = .025f; pulse.endWidth = .012f; pulse.numCapVertices = 3;
            pulse.shadowCastingMode = ShadowCastingMode.Off; pulse.receiveShadows = false;
            foreach (var asset in new Object[] { profile, walker, companion, speech, radial, source, pulse }) EditorUtility.SetDirty(asset);
            AssetDatabase.SaveAssets(); EditorSceneManager.SaveScene(walker.gameObject.scene);
            Verify();
        }
        public static void Verify()
        {
            if (PlayerSettings.insecureHttpOption != InsecureHttpOption.AlwaysAllowed)
                throw new Exception("Pip's fixed loopback helper requires native HTTP transport enabled.");
            EditorSceneManager.OpenScene(Scene);
            var p = Object.FindObjectsByType<PipCompanion>(FindObjectsInactive.Include, FindObjectsSortMode.None).Single();
            if (!p.profile || !p.walker || p.walker.companion != p || !p.speech || !p.radial || p.speech.companion != p
                || p.radial.companion != p || !p.speech.source || !p.profile.localLines) throw new Exception("Pip companion wiring incomplete.");
            var library = JsonUtility.FromJson<PipLineLibrary>(p.profile.localLines.text);
            foreach (var line in library.lines)
                if (!Resources.Load<AudioClip>(line.resource)) throw new Exception("Missing local Pip take: " + line.id);
            if (p.walker.GetComponentsInChildren<FeralDroid>(true).Length != 0) throw new Exception("Pip must stay friendly.");
            var controls = p.walker.rescue.freight.session.input.definition;
            foreach (string action in new[] { "CompanionMenu", "CompanionToggle", "CompanionCancel", "CompanionConfirm", "CompanionDirection" })
                if (controls.FindAction(action) == null) throw new Exception("Missing command action " + action);
            var path = Path.GetFullPath("../evidence/pip_companion/20261130/scene-verify.json");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllText(path, JsonConvert.SerializeObject(new { verified = true, lines = library.lines.Length,
                profile = Profile, walker = p.walker.name, mixer = p.speech.source.outputAudioMixerGroup.name,
                menu = "Resources/Interface/PipCompanion.uxml", guardRadius = p.profile.guardRadius,
                pulseCooldown = p.profile.pulseCooldown, existingRescue = p.walker.rescue.name }, Formatting.Indented));
            Debug.Log("PIP COMPANION: saved/reopened wiring and " + library.lines.Length + " local voice takes verified.");
        }
    }
}
