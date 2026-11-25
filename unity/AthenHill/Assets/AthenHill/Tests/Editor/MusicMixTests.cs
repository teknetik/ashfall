using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace AthenHill.Tests
{
    /// Music mix, 24 Nov 2026 (art/music_mix_20261124/README.md): three new tracks in the playlist with the music
    /// import settings, and a shuffled playback order that opens each session on a different track and never plays the
    /// same track twice in a row. CityAudioMix.NextPlayableTrack keeps its sequential contract
    /// (WorldAtmospherePolishTests.CityAudioMixSkipsNullPlaylistEntries).
    public class MusicMixTests
    {
        const string Scene = "Assets/AthenHill/Scenes/AthenHill.unity";
        const string MusicDir = "Assets/AthenHill/Audio/Music/";
        static readonly string[] Original = { "Oasis of Ruins", "Dust of the Giants", "Dust of Alshain" };
        static readonly string[] Added = { "Lamps of the Water Court", "Cairns of the Outer Berms", "Quiet of the Old Machines" };

        static AudioClip[] Clips(int n) => Enumerable.Range(0, n).Select(i => AudioClip.Create("track_" + i, 64, 1, 44100, false)).ToArray();
        static void Destroy(AudioClip[] clips) { foreach (var c in clips) if (c) Object.DestroyImmediate(c); }

        [Test]
        public void ShuffledOrderHoldsEachPlayableTrackOnceAndNeverOpensOnTheAvoidedOne()
        {
            var clips = Clips(6);
            try
            {
                var list = new[] { clips[0], null, clips[1], clips[2], clips[3], null, clips[4], clips[5] };
                var playable = new[] { 0, 2, 3, 4, 6, 7 };
                for (int seed = 0; seed < 300; seed++)
                {
                    int avoid = playable[seed % playable.Length];
                    var order = CityAudioMix.ShuffledOrder(list, avoid, new System.Random(seed));
                    Assert.That(order.OrderBy(i => i), Is.EqualTo(playable), $"seed {seed}");
                    Assert.That(order[0], Is.Not.EqualTo(avoid), $"seed {seed}");
                }
                Assert.That(CityAudioMix.ShuffledOrder(null, 0, new System.Random(1)), Is.Empty);
                Assert.That(CityAudioMix.ShuffledOrder(new AudioClip[] { null, null }, 0, new System.Random(1)), Is.Empty);
                Assert.That(CityAudioMix.ShuffledOrder(new[] { clips[0] }, 0, new System.Random(1)), Is.EqualTo(new[] { 0 }), "a lone track still plays");
            }
            finally { Destroy(clips); }
        }

        [Test]
        public void ShuffleNeverRepeatsATrackAndPlaysEveryTrackEachRound()
        {
            var clips = Clips(6);
            try
            {
                for (int seed = 0; seed < 40; seed++)
                {
                    var rng = new System.Random(seed);
                    var order = CityAudioMix.ShuffledOrder(clips, -1, rng);
                    int position = 0, current = order[0];
                    var round = new System.Collections.Generic.HashSet<int> { current };
                    for (int step = 1; step < 600; step++)
                    {
                        int next = CityAudioMix.AdvanceShuffle(clips, ref order, ref position, current, rng);
                        Assert.That(next, Is.Not.EqualTo(current), $"seed {seed} step {step}: same track twice in a row");
                        Assert.That(next, Is.InRange(0, clips.Length - 1));
                        if (step % clips.Length == 0) { Assert.That(round.Count, Is.EqualTo(clips.Length), $"seed {seed}: a round missed a track"); round.Clear(); }
                        round.Add(next);
                        current = next;
                    }
                }
            }
            finally { Destroy(clips); }
        }

        [Test]
        public void ShuffleHandlesOneTrackNoTracksAndTracksThatDisappear()
        {
            var clips = Clips(3);
            try
            {
                var rng = new System.Random(7);
                int[] order = null; int position = -1;
                Assert.That(CityAudioMix.AdvanceShuffle(new[] { clips[0] }, ref order, ref position, 0, rng), Is.EqualTo(0), "the only track plays again");
                order = null; position = -1;
                Assert.That(CityAudioMix.AdvanceShuffle(new AudioClip[] { null }, ref order, ref position, 0, rng), Is.EqualTo(-1));
                order = null; position = -1;
                Assert.That(CityAudioMix.AdvanceShuffle(null, ref order, ref position, 0, rng), Is.EqualTo(-1));

                var list = new[] { clips[0], clips[1], clips[2] };
                order = new[] { 0, 1, 2 }; position = 0;
                list[1] = null; // a clip lost mid-round is skipped
                Assert.That(CityAudioMix.AdvanceShuffle(list, ref order, ref position, 0, rng), Is.EqualTo(2));
            }
            finally { Destroy(clips); }
        }

        [Test]
        public void EachSessionOpensOnADifferentTrackFromTheLast()
        {
            var clips = Clips(6);
            try
            {
                var rng = new System.Random(11);
                string last = null;
                var openers = new System.Collections.Generic.HashSet<string>();
                for (int session = 0; session < 200; session++)
                {
                    var order = CityAudioMix.ShuffledOrder(clips, CityAudioMix.IndexOfTrack(clips, last), rng);
                    string name = clips[order[0]].name;
                    Assert.That(name, Is.Not.EqualTo(last), $"session {session}");
                    openers.Add(name);
                    last = name;
                }
                Assert.That(openers.Count, Is.EqualTo(clips.Length), "every track gets to open a session");
                Assert.That(CityAudioMix.IndexOfTrack(clips, "missing"), Is.EqualTo(-1));
                Assert.That(CityAudioMix.IndexOfTrack(clips, null), Is.EqualTo(-1));
                Assert.That(CityAudioMix.IndexOfTrack(null, "track_0"), Is.EqualTo(-1));
            }
            finally { Destroy(clips); }
        }

        [Test]
        public void NewTracksImportLikeTheExistingMusic()
        {
            string reference = File.ReadAllText(MusicDir + "Oasis of Ruins.mp3.meta");
            string Strip(string meta) => string.Join("\n", meta.Replace("\r\n", "\n").Split('\n').Where(l => !l.StartsWith("guid:")));
            foreach (var title in Added)
            {
                string path = MusicDir + title + ".mp3";
                Assert.That(File.Exists(path), path);
                Assert.That(Strip(File.ReadAllText(path + ".meta")), Is.EqualTo(Strip(reference)), title + " import settings");
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
                Assert.That(clip, Is.Not.Null, title);
                Assert.That(clip.loadType, Is.EqualTo(AudioClipLoadType.Streaming), title);
                Assert.That(clip.channels, Is.EqualTo(2), title);
                Assert.That(clip.length, Is.InRange(150f, 260f), title + " length");
            }
        }

        [Test]
        public void ScenePlaylistKeepsTheOriginalOrderAndAddsTheNewTracksOnce()
        {
            var scene = EditorSceneManager.OpenPreviewScene(Scene);
            try
            {
                var audio = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<CityAudio>(true)).Single();
                var names = audio.musicPlaylist.Select(c => c ? c.name : null).ToArray();
                Assert.That(names.Take(Original.Length), Is.EqualTo(Original), "existing tracks first, in their order");
                foreach (var title in Added) Assert.That(names.Count(n => n == title), Is.EqualTo(1), title);
                Assert.That(names, Has.None.Null);
                Assert.That(audio.music, Is.Not.Null);
                Assert.That(audio.music.outputAudioMixerGroup.name, Is.EqualTo("Music"));
            }
            finally { EditorSceneManager.ClosePreviewScene(scene); }
        }
    }
}
