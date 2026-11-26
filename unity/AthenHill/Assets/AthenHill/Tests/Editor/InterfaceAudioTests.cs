using System;
using System.IO;
using System.Linq;
using NUnit.Framework;
using UnityEngine;

namespace AthenHill.Tests
{
    /// Wave 2C (25 Nov 2026, ARCHITECTURE §6): verifies all 49 mastered interface audio clips (37 cues + round-robin
    /// variants, with the 17 ElevenLabs hero overrides) exist under Resources/Audio/Interface/ and resolve via CityAudio.
    public class InterfaceAudioTests
    {
        [Test]
        public void AllInterfaceCueClipsExistAndLoadFromResources()
        {
            var dir = Path.Combine(Application.dataPath, "AthenHill/Resources/Audio/Interface");
            Assert.That(Directory.Exists(dir), Is.True, "Resources/Audio/Interface directory exists");
            var wavs = Directory.GetFiles(dir, "*.wav");
            Assert.That(wavs.Length, Is.EqualTo(49), "49 mastered interface WAVs (37 cues + 12 round-robin variants)");

            foreach (CitySoundCue cue in Enum.GetValues(typeof(CitySoundCue)))
            {
                if (cue <= CitySoundCue.LatticeLink) continue;
                for (int v = 0; v < 4; v++)
                {
                    string name = CityAudio.ClipNameForCue(cue, v);
                    Assert.That(name, Is.Not.Null.And.Not.Empty, $"ClipNameForCue({cue}, {v})");
                    var clip = Resources.Load<AudioClip>(CityAudio.InterfaceAudioRoot + name);
                    Assert.That(clip, Is.Not.Null, $"Resources/{CityAudio.InterfaceAudioRoot}{name}.wav loads");
                    Assert.That(clip.length, Is.GreaterThan(0.01f), name);
                }
            }

            var hum = Resources.Load<AudioClip>(CityAudio.InterfaceAudioRoot + "anchor_hum_loop");
            Assert.That(hum, Is.Not.Null, "anchor_hum_loop loads");
            Assert.That(hum.length, Is.InRange(3.9f, 4.1f), "seamless 4-second projector hum loop");
        }
    }
}
