using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Networking;
using UnityEngine.UIElements;

namespace AthenHill
{
    public sealed class PipSpeech : MonoBehaviour
    {
        public PipCompanion companion;
        public AudioSource source;
        public string LastText { get; private set; }
        public bool Speaking => routine != null;
        public int LocalCount { get; private set; }
        public int GeneratedCount { get; private set; }
        public int StreamedSamples { get; private set; }
        PipLocalLine[] lines = Array.Empty<PipLocalLine>();
        readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        readonly Dictionary<string, int> previous = new Dictionary<string, int>();
        Coroutine routine;
        BarkCaptionView caption;
        BarkDirector director;
        UnityWebRequest request;
        AudioClip streamingClip;
        float lastLocalAt = -99;
        GameSession Session => companion ? companion.Session : null;
        bool Audible => Session && Session.Settings && !Session.Settings.Sound.muted && Session.Settings.Sound.master > 0 && Session.Settings.Sound.effects > .001f;

        void Start()
        {
            director = Session ? Session.GetComponent<BarkDirector>() : null;
            var text = companion && companion.profile ? companion.profile.localLines : null;
            if (text) lines = JsonUtility.FromJson<PipLineLibrary>(text.text)?.lines ?? Array.Empty<PipLocalLine>();
            foreach (var line in lines) if (!string.IsNullOrEmpty(line.resource)) clips[line.id] = Resources.Load<AudioClip>(line.resource);
        }
        void Update()
        {
            if (!Speaking) return;
            if (!companion.Working || Session.RadioLine.Showing) { Stop(); return; }
            if (source) source.volume = Audible ? companion.profile.speechVolume * Session.Settings.Sound.effects : 0;
        }
        void OnDisable() => Stop();
        public void SayLocal(string group, bool interrupt)
        {
            if (!Session || !companion.Working || (!interrupt && (Speaking || Time.time - lastLocalAt < 10))) return;
            var available = lines.Where(x => x.group == group).ToArray();
            if (available.Length == 0) return;
            int last = previous.TryGetValue(group, out int n) ? n : -1;
            int index = available.Length == 1 ? 0 : UnityEngine.Random.Range(0, available.Length - (last >= 0 ? 1 : 0));
            if (last >= 0 && index >= last && available.Length > 1) index++;
            previous[group] = index; lastLocalAt = Time.time;
            var line = available[index];
            Stop(); LocalCount++;
            routine = StartCoroutine(Local(line.text, clips.TryGetValue(line.id, out var clip) ? clip : null));
        }
        public void SayText(string text)
        {
            Stop(); routine = StartCoroutine(Local(text, null));
        }
        public void SayGenerated(string text, Func<bool> stillRelevant = null)
        {
            Stop(); routine = StartCoroutine(Generated(text, stillRelevant));
        }
        bool Begin(string text)
        {
            if (!companion.Working || Session.RadioLine.Showing) return false;
            LastText = text;
            if (director) director.CompanionSpeaking = true;
            var hud = FindAnyObjectByType<CityHud>();
            if (hud) caption ??= BarkCaptionView.Bind(hud.GetComponent<UIDocument>().rootVisualElement);
            if (BarkDirector.CaptionsEnabled) caption?.Show("Pip", text);
            if (source) source.volume = Audible ? companion.profile.speechVolume * Session.Settings.Sound.effects : 0;
            return true;
        }
        IEnumerator Local(string text, AudioClip clip)
        {
            if (!Begin(text)) { Finish(); yield break; }
            if (source && clip && Audible) { source.clip = clip; source.Play(); }
            float until = Time.time + (clip ? clip.length + .3f : Mathf.Clamp(1.5f + RadioQueue.Words(text) * .3f, 2.5f, 10));
            while (Time.time < until) yield return null;
            Finish();
        }
        [Serializable] sealed class SpeechRequest { public string text; }
        IEnumerator Generated(string text, Func<bool> stillRelevant)
        {
            if (!Audible || !source || !PipBrainClient.TryRequest("/voice", JsonUtility.ToJson(new SpeechRequest { text = text }), out request))
            { yield return Local(text, null); yield break; }
            request.downloadHandler.Dispose();
            var pcm = new PcmStream(); request.downloadHandler = pcm; request.timeout = 12;
            var operation = request.SendWebRequest();
            bool started = false;
            float drainAt = -1;
            float deadline = Time.unscaledTime + 18;
            while ((!operation.isDone || pcm.Buffered > 0) && Time.unscaledTime < deadline)
            {
                if (stillRelevant != null && !stillRelevant()) { Finish(); yield break; }
                if (!started && (pcm.Buffered >= PcmStream.Rate / 10 || operation.isDone && pcm.Buffered > 0))
                {
                    if (request.responseCode != 200)
                    { ReleaseRequest(); yield return Local(text, null); yield break; }
                    if (!Begin(text)) { Finish(); yield break; }
                    streamingClip = AudioClip.Create("Pip streamed speech", PcmStream.Rate * 16, 1, PcmStream.Rate, true, pcm.Read);
                    source.clip = streamingClip; source.Play(); started = true; GeneratedCount++;
                }
                if (started && pcm.Buffered == 0 && operation.isDone)
                { drainAt = Time.unscaledTime + .12f; break; }
                yield return null;
            }
            StreamedSamples += pcm.Received;
            if (!started && companion.Working && (stillRelevant == null || stillRelevant()))
            {
                ReleaseRequest();
                yield return Local(text, null); yield break;
            }
            while (drainAt > Time.unscaledTime) yield return null;
            Finish();
        }
        void ReleaseRequest() { if (request != null) { request.Abort(); request.Dispose(); request = null; } }
        void Finish()
        {
            ReleaseRequest(); if (source) { source.Stop(); source.clip = null; }
            if (streamingClip) Destroy(streamingClip); streamingClip = null;
            caption?.Hide(); if (director) director.CompanionSpeaking = false; routine = null;
        }
        public void Stop() { if (routine != null) StopCoroutine(routine); Finish(); }

        /// Bounded little-endian PCM ring shared with Unity's audio thread. Handles odd network chunk boundaries.
        public sealed class PcmStream : DownloadHandlerScript
        {
            public const int Rate = 24000;
            readonly float[] samples = new float[Rate * 16];
            readonly object sync = new object();
            int read, write, count, odd = -1;
            public int Received { get; private set; }
            public int Buffered { get { lock (sync) return count; } }
            public PcmStream() : base(new byte[4096]) { }
            protected override bool ReceiveData(byte[] data, int length) => Push(data, length);
            public bool Push(byte[] data, int length)
            {
                lock (sync)
                {
                    for (int i = 0; i < length; i++)
                    {
                        if (odd < 0) { odd = data[i]; continue; }
                        if (count == samples.Length) return false;
                        samples[write] = (short)(odd | data[i] << 8) / 32768f;
                        odd = -1; write = (write + 1) % samples.Length; count++; Received++;
                    }
                }
                return true;
            }
            public void Read(float[] output)
            {
                lock (sync)
                    for (int i = 0; i < output.Length; i++)
                    {
                        output[i] = count > 0 ? samples[read] : 0;
                        if (count > 0) { read = (read + 1) % samples.Length; count--; }
                    }
            }
        }
    }
}
