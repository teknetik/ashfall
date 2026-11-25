using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace AthenHill.Editor
{
    /// <summary>
    /// Music mix, 24 November 2026. Carl: "Create some more music for the game the default one is fused in my brain now.
    /// Couple more tracks to add to the mix maybe?"
    ///
    /// Adds three instrumental tracks made with ElevenLabs Music and mastered to the level of Oasis of Ruins
    /// (art/music_mix_20261124/README.md has the briefs, prompts, credits and measurements; nobody has listened to them).
    ///
    ///   files    copy art/music_mix_20261124/final/*.mp3 into Assets/AthenHill/Audio/Music with a .meta that is the
    ///            Oasis of Ruins .meta (streaming Vorbis, quality 0.85, preload off) under a stable GUID, then import
    ///   install  files, then append the three clips to CityAudio.musicPlaylist in the saved scene after the existing
    ///            entries (existing order and every other field untouched); add only what is missing, so a re-run
    ///            changes nothing. The playlist before the first install is kept in art/music_mix_20261124/unity/
    ///   verify   read-only: files match the mastered copies byte for byte, .meta settings equal Oasis', one CityAudio,
    ///            the three original tracks first and in order, the three new ones present once, no empty entries,
    ///            render-chunk fingerprint unchanged; writes art/music_mix_20261124/unity/verify.json; never saves
    ///   rollback remove the three clips from the playlist (save the scene) and delete the three assets; the mastered
    ///            copies stay in art/music_mix_20261124/final, so install restores them
    ///
    /// Playback order (shuffle, different opening track per session, no immediate repeats) is runtime code in
    /// CityAudio/CityAudioMix and needs no scene data.
    ///
    ///   Unity -batchmode -nographics -projectPath unity/AthenHill
    ///     -executeMethod AthenHill.Editor.MusicMixPass20261124.RunBatch --steps install,verify
    /// </summary>
    public static class MusicMixPass20261124
    {
        const string ScenePath = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string MusicDir = "Assets/AthenHill/Audio/Music/";
        const string ReferenceClip = MusicDir + "Oasis of Ruins.mp3";
        const string SourceDir = "../../art/music_mix_20261124/final/";
        const string RecordDir = "../../art/music_mix_20261124/unity/";
        public static readonly string[] OriginalTracks = { "Oasis of Ruins", "Dust of the Giants", "Dust of Alshain" };
        public static readonly string[] NewTracks = { "Lamps of the Water Court", "Cairns of the Outer Berms", "Quiet of the Old Machines" };

        static string AssetPath(string title) => MusicDir + title + ".mp3";

        // Deterministic GUID per track so a re-install on another checkout gives the same references.
        static string StableGuid(string title)
        {
            using var md5 = MD5.Create();
            return string.Concat(md5.ComputeHash(Encoding.UTF8.GetBytes("music_mix_20261124/" + title)).Select(b => b.ToString("x2")));
        }

        static string MetaWithoutGuid(string text) =>
            string.Join("\n", text.Replace("\r\n", "\n").Split('\n').Where(l => !l.StartsWith("guid:")));

        static string Sha(string path)
        {
            using var sha = SHA256.Create();
            using var f = File.OpenRead(path);
            return string.Concat(sha.ComputeHash(f).Select(b => b.ToString("x2")));
        }

        public static string Files()
        {
            if (EditorApplication.isPlaying) throw new Exception("Leave Play mode first.");
            string referenceMeta = File.ReadAllText(ReferenceClip + ".meta");
            if (!referenceMeta.Contains("loadType: 2")) throw new Exception("reference music .meta is not streaming: " + ReferenceClip);
            var done = new List<string>();
            foreach (var title in NewTracks)
            {
                string src = SourceDir + title + ".mp3", dst = AssetPath(title);
                if (!File.Exists(src)) throw new Exception("mastered track missing: " + src);
                bool copy = !File.Exists(dst) || Sha(dst) != Sha(src);
                if (copy) File.Copy(src, dst, true);
                string guid = File.Exists(dst + ".meta")
                    ? File.ReadAllLines(dst + ".meta").FirstOrDefault(l => l.StartsWith("guid:"))?.Substring(5).Trim() ?? StableGuid(title)
                    : StableGuid(title);
                string wanted = string.Join("\n", referenceMeta.Replace("\r\n", "\n").Split('\n')
                    .Select(l => l.StartsWith("guid:") ? "guid: " + guid : l));
                bool meta = !File.Exists(dst + ".meta") || File.ReadAllText(dst + ".meta").Replace("\r\n", "\n") != wanted;
                if (meta) File.WriteAllText(dst + ".meta", wanted);
                if (copy || meta) { AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceUpdate); done.Add(title); }
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(dst);
                if (!clip) throw new Exception("did not import as an AudioClip: " + dst);
            }
            AssetDatabase.SaveAssets();
            return done.Count == 0 ? "files already in place" : "imported " + string.Join(", ", done);
        }

        static CityAudio OpenCityAudio()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != ScenePath) scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var all = UnityEngine.Object.FindObjectsByType<CityAudio>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            if (all.Length != 1) throw new Exception("expected exactly one CityAudio, found " + all.Length);
            return all[0];
        }

        static string Describe(IEnumerable<AudioClip> clips) =>
            string.Join(" > ", clips.Select(c => c ? c.name + " (" + c.length.ToString("F0") + " s)" : "null"));

        public static string Install()
        {
            string files = Files();
            var audio = OpenCityAudio();
            var current = (audio.musicPlaylist ?? new AudioClip[0]).ToList();
            Directory.CreateDirectory(RecordDir);
            string previous = RecordDir + "previous-playlist.json";
            if (!File.Exists(previous))
                File.WriteAllText(previous, "{\n  \"utc\": \"" + DateTime.UtcNow.ToString("o") + "\",\n  \"playlist\": [\n" +
                    string.Join(",\n", current.Select(c => "    {\"name\": \"" + (c ? c.name : "null") + "\", \"guid\": \"" +
                        (c ? AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(c)) : "") + "\"}")) + "\n  ]\n}\n");
            var missing = NewTracks.Select(t => AssetDatabase.LoadAssetAtPath<AudioClip>(AssetPath(t)))
                .Where(c => !current.Contains(c)).ToList();
            if (missing.Count == 0) return files + "; playlist already holds the new tracks: " + Describe(current);
            var so = new SerializedObject(audio);
            var list = so.FindProperty("musicPlaylist");
            foreach (var clip in missing)
            {
                list.arraySize++;
                list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = clip;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorSceneManager.MarkSceneDirty(audio.gameObject.scene);
            if (!EditorSceneManager.SaveScene(audio.gameObject.scene)) throw new Exception("scene save failed");
            return files + "; playlist: " + Describe(audio.musicPlaylist);
        }

        public static string Verify()
        {
            var problems = new List<string>();
            var record = new Dictionary<string, object>();
            string referenceMeta = MetaWithoutGuid(File.ReadAllText(ReferenceClip + ".meta"));
            var tracks = new List<object>();
            foreach (var title in NewTracks)
            {
                string src = SourceDir + title + ".mp3", dst = AssetPath(title);
                bool exists = File.Exists(dst) && File.Exists(dst + ".meta");
                bool same = exists && File.Exists(src) && Sha(src) == Sha(dst);
                bool metaOk = exists && MetaWithoutGuid(File.ReadAllText(dst + ".meta")) == referenceMeta;
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(dst);
                if (!exists) problems.Add("missing " + dst);
                if (exists && !same) problems.Add("differs from the mastered copy: " + title);
                if (exists && !metaOk) problems.Add("import settings differ from Oasis of Ruins: " + title);
                if (!clip) problems.Add("not an AudioClip: " + title);
                else
                {
                    if (clip.loadType != AudioClipLoadType.Streaming) problems.Add("not streaming: " + title);
                    if (clip.channels != 2 || clip.frequency != 48000) problems.Add($"{title}: {clip.channels} ch {clip.frequency} Hz");
                    if (clip.length < 150 || clip.length > 260) problems.Add($"{title}: length {clip.length:F1} s");
                }
                tracks.Add(new Dictionary<string, object> { ["title"] = title, ["sha256"] = exists ? Sha(dst) : null, ["sameAsMastered"] = same,
                    ["metaMatchesOasis"] = metaOk, ["length"] = clip ? clip.length : 0, ["frequency"] = clip ? clip.frequency : 0,
                    ["loadType"] = clip ? clip.loadType.ToString() : null });
            }
            record["tracks"] = tracks;

            var audio = OpenCityAudio();
            var playlist = audio.musicPlaylist ?? new AudioClip[0];
            record["playlist"] = playlist.Select(c => c ? c.name : "null").ToArray();
            if (playlist.Any(c => !c)) problems.Add("empty playlist entry");
            for (int i = 0; i < OriginalTracks.Length; i++)
                if (playlist.Length <= i || !playlist[i] || playlist[i].name != OriginalTracks[i]) problems.Add("original track " + OriginalTracks[i] + " not at " + i);
            foreach (var title in NewTracks)
            {
                int n = playlist.Count(c => c && c.name == title);
                if (n != 1) problems.Add($"{title} appears {n} times in the playlist");
            }
            if (playlist.Where(c => c).Select(c => c.name).Distinct().Count() != playlist.Count(c => c)) problems.Add("duplicate playlist entries");
            if (!audio.music) problems.Add("CityAudio.music source missing");
            else
            {
                record["musicSource"] = audio.music.name;
                record["musicGroup"] = audio.music.outputAudioMixerGroup ? audio.music.outputAudioMixerGroup.name : null;
                if (!audio.music.outputAudioMixerGroup || audio.music.outputAudioMixerGroup.name != "Music") problems.Add("music source is not on the Music group");
            }
            var chunks = UnityEngine.Object.FindAnyObjectByType<StaticRenderChunks>();
            if (chunks)
            {
                bool fp = chunks.sourceFingerprint == StaticRenderChunksEditor.Fingerprint(chunks);
                record["chunkFingerprintMatches"] = fp;
                if (!fp) problems.Add("render chunk fingerprint stale");
            }
            record["pass"] = "MusicMixPass20261124";
            record["utc"] = DateTime.UtcNow.ToString("o");
            record["ok"] = problems.Count == 0;
            record["problems"] = problems;
            Directory.CreateDirectory(RecordDir);
            File.WriteAllText(RecordDir + "verify.json", Json(record) + "\n");
            if (problems.Count > 0) throw new Exception("verify failed: " + string.Join("; ", problems));
            return "OK; playlist: " + Describe(playlist);
        }

        public static string Rollback()
        {
            var audio = OpenCityAudio();
            var so = new SerializedObject(audio);
            var list = so.FindProperty("musicPlaylist");
            int removed = 0;
            for (int i = list.arraySize - 1; i >= 0; i--)
            {
                var clip = list.GetArrayElementAtIndex(i).objectReferenceValue as AudioClip;
                if (clip && NewTracks.Contains(clip.name))
                {
                    list.GetArrayElementAtIndex(i).objectReferenceValue = null;
                    list.DeleteArrayElementAtIndex(i);
                    removed++;
                }
            }
            if (removed > 0)
            {
                so.ApplyModifiedPropertiesWithoutUndo();
                EditorSceneManager.MarkSceneDirty(audio.gameObject.scene);
                if (!EditorSceneManager.SaveScene(audio.gameObject.scene)) throw new Exception("scene save failed");
            }
            int deleted = 0;
            foreach (var title in NewTracks)
                if (File.Exists(AssetPath(title)) && AssetDatabase.DeleteAsset(AssetPath(title))) deleted++;
            AssetDatabase.SaveAssets();
            return $"removed {removed} playlist entries, deleted {deleted} assets; playlist: " + Describe(audio.musicPlaylist ?? new AudioClip[0]);
        }

        static string Json(object value, int indent = 0)
        {
            string pad = new string(' ', indent + 2), end = new string(' ', indent);
            switch (value)
            {
                case null: return "null";
                case string s: return "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
                case bool b: return b ? "true" : "false";
                case float f: return f.ToString("R", System.Globalization.CultureInfo.InvariantCulture);
                case int i: return i.ToString(System.Globalization.CultureInfo.InvariantCulture);
                case Dictionary<string, object> d:
                    return "{\n" + string.Join(",\n", d.Select(kv => pad + Json(kv.Key) + ": " + Json(kv.Value, indent + 2))) + "\n" + end + "}";
                case System.Collections.IEnumerable e:
                    var items = e.Cast<object>().Select(o => pad + Json(o, indent + 2)).ToList();
                    return items.Count == 0 ? "[]" : "[\n" + string.Join(",\n", items) + "\n" + end + "]";
                default: return Json(value.ToString());
            }
        }

        public static void RunBatch()
        {
            var args = Environment.GetCommandLineArgs();
            int k = Array.IndexOf(args, "--steps");
            string steps = k >= 0 && k + 1 < args.Length ? args[k + 1] : "verify";
            try
            {
                var results = new List<string>();
                foreach (var st in steps.Split(','))
                {
                    string result = st switch
                    {
                        "files" => Files(), "install" => Install(), "verify" => Verify(), "rollback" => Rollback(),
                        _ => throw new Exception("unknown step " + st)
                    };
                    Debug.Log("MusicMixPass20261124 " + st + ": " + result);
                    results.Add(st + ": " + result);
                }
                Directory.CreateDirectory(RecordDir);
                // Appended with a timestamp, so a later no-change run does not hide what the first run did.
                File.AppendAllText(RecordDir + steps.Replace(',', '_') + "-result.txt", "# " + DateTime.UtcNow.ToString("o") + "\n" + string.Join("\n", results) + "\n");
                EditorApplication.Exit(0);
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                try { Directory.CreateDirectory(RecordDir); File.AppendAllText(RecordDir + steps.Replace(',', '_') + "-result.txt", "# " + DateTime.UtcNow.ToString("o") + "\nFAILED: " + e.Message + "\n"); } catch { }
                EditorApplication.Exit(1);
            }
        }
    }
}
