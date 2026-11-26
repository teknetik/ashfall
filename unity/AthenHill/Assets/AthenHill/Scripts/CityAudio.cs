using UnityEngine;

namespace AthenHill
{
    public enum CitySoundCue
    {
        Trade, Unavailable, LatticeOpen, LatticeLink,
        // Wave 2C (25 Nov 2026, ARCHITECTURE §6): Lattice, Anchor & System interface cues (append-only).
        LatticeNotice, LatticeWarning, LatticeCritical,
        LatticeScanStart, LatticeScanLock, LatticeScanLost,
        LatticeObjective, LatticeWaypoint, LatticeLevelUp, LatticeSync,
        LatticeCombatIn, LatticeCombatOut, LatticeLowVital,
        AnchorRaise, AnchorProjectOn, AnchorProjectOff, AnchorLower, AnchorApp,
        AnchorHover, AnchorSelect, AnchorBack, AnchorError,
        AnchorEquip, AnchorUnequip, AnchorDrop, AnchorDragStart, AnchorDragEnd,
        AnchorInspect, AnchorRotateTick, AnchorInstall,
        SystemOpen, SystemClose, SystemMove, SystemSelect, SystemSlider, SystemToggle
    }

    public class CityAudio : MonoBehaviour
    {
        public GameSession session;
        public AudioSource ambience, steps, confirmation, latticeHum, ringHum;
        public AudioSource music, market, travel;
        [Tooltip("Surface-aware foot-contact footsteps. When set and enabled it replaces the distance cadence below.")]
        public FootstepAudio footsteps;
        public AudioClip[] footstepClips;
        public AudioClip[] musicPlaylist;
        public string CurrentTrack => activeMusic && activeMusic.clip ? activeMusic.clip.name : "Music unavailable";
        public int MusicTransitions { get; private set; }
        public AudioClip tradeConfirm, unavailable, latticeOpen, latticeLink;
        [Min(.1f)] public float walkStepDistance = .95f, runStepDistance = 1.45f;
        [Min(.1f)] public float musicFadeSeconds = 3;
        [Min(.05f)] public float duckAttackSeconds = .45f, duckReleaseSeconds = 1.6f;
        [Range(0, 1)] public float dialogueMusicLevel = .65f, travelMusicLevel = .4f;
        public int StepCount => footsteps && footsteps.isActiveAndEnabled ? footsteps.StepCount : distanceSteps;
        int distanceSteps;
        public int ClickCount { get; private set; }
        public int TradeCount { get; private set; }
        public int UnavailableCount { get; private set; }
        public int TravelOpenCount { get; private set; }
        public int TravelLinkCount { get; private set; }
        float distance, musicVolume, duck = 1, fadeIn, crossfade;
        int trackIndex;
        bool transitioning;
        AudioSource activeMusic, incomingMusic;
        int[] shuffleOrder;
        int shufflePosition;
        readonly System.Random shuffleRandom = new System.Random(unchecked(System.Environment.TickCount * 397 ^ System.Guid.NewGuid().GetHashCode()));
        const string MusicPrefsPrefix = "AthenHill.Music.v1.";

        static string LastStartPrefKey()
        {
            // Development players launched by the QA harness keep their own key, like GameSettings and HudWindowLayout.
            string prefix = MusicPrefsPrefix;
            if (Debug.isDebugBuild && System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "--athen-qa") >= 0) prefix += "QA.";
            return prefix + "LastStart";
        }

        static string ReadLastStart()
        {
            try { return PlayerPrefs.GetString(LastStartPrefKey(), ""); }
            catch { return ""; }
        }

        static void WriteLastStart(string clipName)
        {
            try { PlayerPrefs.SetString(LastStartPrefKey(), clipName ?? ""); PlayerPrefs.Save(); }
            catch { }
        }
        AudioSource[] levelSources;
        float[] baseLevels;
        AudioSource uiSource, anchorHum;
        float anchorHumTarget;
        readonly System.Collections.Generic.Dictionary<string, AudioClip> uiClips = new System.Collections.Generic.Dictionary<string, AudioClip>();
        readonly System.Collections.Generic.Dictionary<CitySoundCue, int> roundRobin = new System.Collections.Generic.Dictionary<CitySoundCue, int>();
        public int InterfaceCueCount { get; private set; }
        public const string InterfaceAudioRoot = "Audio/Interface/";
        GameSettings settings;
        CityState previous;

        void Start()
        {
            if (!session) { enabled = false; return; }
            previous = session.State;
            session.Changed += Changed;
            session.SoundRequested += PlayCue;
            settings = session.Settings;
            uiSource = new GameObject("Interface audio").AddComponent<AudioSource>();
            uiSource.transform.SetParent(transform, false);
            if (confirmation) uiSource.outputAudioMixerGroup = confirmation.outputAudioMixerGroup;
            uiSource.playOnAwake = false; uiSource.loop = false; uiSource.spatialBlend = 0;
            uiSource.volume = 1f;
            anchorHum = new GameObject("Anchor hum loop").AddComponent<AudioSource>();
            anchorHum.transform.SetParent(transform, false);
            if (confirmation) anchorHum.outputAudioMixerGroup = confirmation.outputAudioMixerGroup;
            anchorHum.playOnAwake = false; anchorHum.loop = true; anchorHum.spatialBlend = 0;
            anchorHum.clip = LoadInterfaceClip("anchor_hum_loop");
            anchorHum.volume = 0f;
            levelSources = new[] { ambience, market, latticeHum, ringHum, steps, confirmation, travel, uiSource };
            baseLevels = new float[levelSources.Length];
            for (int i = 0; i < levelSources.Length; i++) if (levelSources[i]) baseLevels[i] = levelSources[i].volume;
            if (settings) settings.Changed += ApplyLevels;
            ApplyLevels();
            if (music)
            {
                musicVolume = music.volume; music.volume = 0; music.Stop(); music.loop = false;
                if (musicPlaylist != null && musicPlaylist.Length > 0)
                {
                    // Music mix 24 Nov 2026: shuffled order, a different opening track from last session, never the
                    // same track twice in a row (art/music_mix_20261124/README.md).
                    string lastStart = ReadLastStart();
                    shuffleOrder = CityAudioMix.ShuffledOrder(musicPlaylist, CityAudioMix.IndexOfTrack(musicPlaylist, lastStart), shuffleRandom);
                    shufflePosition = 0;
                    int first = shuffleOrder.Length > 0 ? shuffleOrder[0] : -1;
                    if (first >= 0) { trackIndex = first; music.clip = musicPlaylist[first]; WriteLastStart(music.clip.name); }
                }
                activeMusic = music;
                incomingMusic = new GameObject("City music crossfade").AddComponent<AudioSource>();
                incomingMusic.transform.SetParent(transform, false);
                incomingMusic.outputAudioMixerGroup = music.outputAudioMixerGroup;
                incomingMusic.playOnAwake = false; incomingMusic.loop = false;
                incomingMusic.spatialBlend = 0; incomingMusic.priority = music.priority;
                if (music.clip) music.Play();
            }
        }

        void OnDestroy()
        {
            if (!session) return;
            session.Changed -= Changed;
            session.SoundRequested -= PlayCue;
            if (settings) settings.Changed -= ApplyLevels;
        }

        void ApplyLevels()
        {
            float amb = settings ? settings.Sound.ambience : 1f;
            float sfx = settings ? settings.Sound.effects : 1f;
            for (int i = 0; i < levelSources.Length; i++)
                if (levelSources[i]) levelSources[i].volume = baseLevels[i] * (i < 4 ? amb : sfx);
            ApplyMusicLevels();
        }

        void ApplyMusicLevels()
        {
            if (!activeMusic) return;
            float musicSetting = settings ? settings.Sound.music : 1f;
            float level = musicVolume * musicSetting * duck * fadeIn;
            if (transitioning)
            {
                CityAudioMix.EqualPowerCrossfade(crossfade, out float outGain, out float inGain);
                activeMusic.volume = level * outGain;
                if (incomingMusic) incomingMusic.volume = level * inGain;
            }
            else
            {
                activeMusic.volume = level;
                if (incomingMusic) incomingMusic.volume = 0;
            }
        }

        public void NextMusic()
        {
            if (!activeMusic || !incomingMusic || transitioning || musicPlaylist == null || musicPlaylist.Length == 0) return;
            int next = CityAudioMix.AdvanceShuffle(musicPlaylist, ref shuffleOrder, ref shufflePosition, trackIndex, shuffleRandom);
            if (next < 0) return;
            trackIndex = next; incomingMusic.clip = musicPlaylist[next]; incomingMusic.volume = 0;
            incomingMusic.Play(); crossfade = 0; transitioning = true; MusicTransitions++;
        }

        public void PreviewEffect() => OneShot(confirmation, confirmation ? confirmation.clip : null);

        void Update()
        {
            if (activeMusic && !AudioListener.pause)
            {
                float level = CityAudioMix.TargetMusicDuck(session.State, dialogueMusicLevel, travelMusicLevel);
                float dt = Time.unscaledDeltaTime;
                duck = CityAudioMix.StepDuck(duck, level, dt, duckAttackSeconds, duckReleaseSeconds);
                float delta = dt / Mathf.Max(.1f, musicFadeSeconds);
                fadeIn = Mathf.MoveTowards(fadeIn, 1, delta);
                if (!transitioning && activeMusic.clip)
                {
                    float fadeWindow = Mathf.Min(musicFadeSeconds, activeMusic.clip.length * .45f);
                    if (!activeMusic.isPlaying || (activeMusic.time > 0 && activeMusic.clip.length - activeMusic.time <= fadeWindow)) NextMusic();
                }
                if (transitioning)
                {
                    crossfade = Mathf.MoveTowards(crossfade, 1, delta);
                    if (crossfade >= 1)
                    {
                        activeMusic.Stop(); var old = activeMusic; activeMusic = incomingMusic; incomingMusic = old;
                        transitioning = false;
                    }
                }
                ApplyMusicLevels();
            }
            if (anchorHum && anchorHum.clip)
            {
                float sfx = settings ? settings.Sound.effects : 1f;
                float want = AudioListener.pause ? 0f : anchorHumTarget * sfx;
                if (want > 0.001f && !anchorHum.isPlaying) anchorHum.Play();
                anchorHum.volume = Mathf.MoveTowards(anchorHum.volume, want, Time.unscaledDeltaTime * 3.5f);
                if (want <= 0.001f && anchorHum.volume <= 0.001f && anchorHum.isPlaying) anchorHum.Stop();
            }
            if (footsteps && footsteps.isActiveAndEnabled) return;
            if (session.State != CityState.Play || !session.player || !session.player.Grounded || session.player.Speed < .12f)
            { distance = 0; return; }
            distance += session.player.Speed * Mathf.Min(Time.deltaTime, .1f);
            float stride = session.player.Speed > 4.5f ? runStepDistance : walkStepDistance;
            if (distance < stride) return;
            distance %= stride;
            if (!steps) return;
            var clip = footstepClips != null && footstepClips.Length > 0 ? footstepClips[distanceSteps % footstepClips.Length] : steps.clip;
            if (!clip) return;
            steps.pitch = ++distanceSteps % 2 == 0 ? 1.03f : .97f;
            steps.PlayOneShot(clip);
        }

        void Changed()
        {
            if (previous == session.State) return;
            var now = session.State;
            bool wasAnchor = GameSession.IsPersonalApp(previous);
            bool isAnchor = GameSession.IsPersonalApp(now);
            anchorHumTarget = isAnchor ? 1f : 0f;
            // Travel activation has its own cue. Log/progress refreshes make no sound.
            if (previous != CityState.Boot)
            {
                if (now == CityState.LatticeBoot) PlayInterfaceCue(CitySoundCue.LatticeSync);
                else if (!wasAnchor && isAnchor)
                {
                    PlayInterfaceCue(CitySoundCue.AnchorRaise);
                    PlayInterfaceCue(CitySoundCue.AnchorProjectOn);
                }
                else if (wasAnchor && isAnchor) PlayInterfaceCue(CitySoundCue.AnchorApp);
                else if (wasAnchor && !isAnchor)
                {
                    PlayInterfaceCue(CitySoundCue.AnchorProjectOff);
                    PlayInterfaceCue(CitySoundCue.AnchorLower);
                }
                else if (now == CityState.Paused || now == CityState.Settings || now == CityState.Credits ||
                         now == CityState.Shop || now == CityState.Loot || now == CityState.Stash ||
                         now == CityState.Rest || now == CityState.Fabricator)
                {
                    // VERIFY-1.json default #5: plain System cues on system screens and stations.
                    PlayInterfaceCue(CitySoundCue.SystemOpen);
                }
                else if (now == CityState.Play && (previous == CityState.Paused || previous == CityState.Settings ||
                         previous == CityState.Credits || previous == CityState.Shop || previous == CityState.Loot ||
                         previous == CityState.Stash || previous == CityState.Rest || previous == CityState.Fabricator ||
                         previous == CityState.Grid))
                {
                    PlayInterfaceCue(CitySoundCue.SystemClose);
                }
                else if (now != CityState.Grid)
                {
                    OneShot(confirmation, confirmation ? confirmation.clip : null);
                }
            }
            if (previous == CityState.Grid && travel) travel.Stop();
            previous = now;
        }

        void OneShot(AudioSource source, AudioClip clip)
        {
            if (!source || !clip) return;
            source.PlayOneShot(clip);
            ClickCount++;
        }

        AudioClip LoadInterfaceClip(string clipName)
        {
            if (string.IsNullOrEmpty(clipName)) return null;
            if (uiClips.TryGetValue(clipName, out var cached)) return cached;
            var clip = Resources.Load<AudioClip>(InterfaceAudioRoot + clipName);
            uiClips[clipName] = clip;
            return clip;
        }

        public static string ClipNameForCue(CitySoundCue cue, int variant = 0)
        {
            string baseName = cue switch
            {
                CitySoundCue.LatticeNotice => "lattice_notice",
                CitySoundCue.LatticeWarning => "lattice_warning",
                CitySoundCue.LatticeCritical => "lattice_critical",
                CitySoundCue.LatticeScanStart => "lattice_scan_start",
                CitySoundCue.LatticeScanLock => "lattice_scan_lock",
                CitySoundCue.LatticeScanLost => "lattice_scan_lost",
                CitySoundCue.LatticeObjective => "lattice_objective",
                CitySoundCue.LatticeWaypoint => "lattice_waypoint",
                CitySoundCue.LatticeLevelUp => "lattice_level_up",
                CitySoundCue.LatticeSync => "lattice_sync",
                CitySoundCue.LatticeCombatIn => "lattice_combat_in",
                CitySoundCue.LatticeCombatOut => "lattice_combat_out",
                CitySoundCue.LatticeLowVital => "lattice_low_vital",
                CitySoundCue.AnchorRaise => "anchor_raise",
                CitySoundCue.AnchorProjectOn => "anchor_project_on",
                CitySoundCue.AnchorProjectOff => "anchor_project_off",
                CitySoundCue.AnchorLower => "anchor_lower",
                CitySoundCue.AnchorApp => "anchor_app",
                CitySoundCue.AnchorHover => "anchor_hover",
                CitySoundCue.AnchorSelect => "anchor_select",
                CitySoundCue.AnchorBack => "anchor_back",
                CitySoundCue.AnchorError => "anchor_error",
                CitySoundCue.AnchorEquip => "anchor_equip",
                CitySoundCue.AnchorUnequip => "anchor_unequip",
                CitySoundCue.AnchorDrop => "anchor_drop",
                CitySoundCue.AnchorDragStart => "anchor_drag_start",
                CitySoundCue.AnchorDragEnd => "anchor_drag_end",
                CitySoundCue.AnchorInspect => "anchor_inspect",
                CitySoundCue.AnchorRotateTick => "anchor_rotate_tick",
                CitySoundCue.AnchorInstall => "anchor_install",
                CitySoundCue.SystemOpen => "system_open",
                CitySoundCue.SystemClose => "system_close",
                CitySoundCue.SystemMove => "system_move",
                CitySoundCue.SystemSelect => "system_select",
                CitySoundCue.SystemSlider => "system_slider",
                CitySoundCue.SystemToggle => "system_toggle",
                _ => null
            };
            if (baseName == null) return null;
            bool hasVariants = cue == CitySoundCue.AnchorHover || cue == CitySoundCue.AnchorRotateTick ||
                               cue == CitySoundCue.SystemMove || cue == CitySoundCue.SystemSlider;
            if (!hasVariants) return baseName;
            int idx = ((variant % 4) + 4) % 4;
            return idx == 0 ? baseName : baseName + (idx == 1 ? "_b" : idx == 2 ? "_c" : "_d");
        }

        void PlayInterfaceCue(CitySoundCue cue)
        {
            roundRobin.TryGetValue(cue, out int v);
            roundRobin[cue] = (v + 1) & 3;
            var clip = LoadInterfaceClip(ClipNameForCue(cue, v));
            if (clip && uiSource)
            {
                uiSource.PlayOneShot(clip);
                InterfaceCueCount++;
                ClickCount++;
            }
        }

        void PlayCue(CitySoundCue cue)
        {
            switch (cue)
            {
                case CitySoundCue.Trade: OneShot(confirmation, tradeConfirm); TradeCount++; break;
                case CitySoundCue.Unavailable:
                    if (session && GameSession.IsPersonalApp(session.State))
                    {
                        var err = LoadInterfaceClip("anchor_error");
                        if (err && uiSource) { uiSource.PlayOneShot(err); InterfaceCueCount++; ClickCount++; UnavailableCount++; break; }
                    }
                    OneShot(confirmation, unavailable); UnavailableCount++; break;
                case CitySoundCue.LatticeOpen:
                    if (session && GameSession.IsPersonalApp(session.State)) { TravelOpenCount++; break; }
                    OneShot(travel, latticeOpen); TravelOpenCount++; break;
                case CitySoundCue.LatticeLink: OneShot(travel, latticeLink); TravelLinkCount++; break;
                default: PlayInterfaceCue(cue); break;
            }
        }
    }

    /// Pure music ducking and equal-power crossfade math for CityAudio (tested in WorldAtmospherePolishTests).
    public static class CityAudioMix
    {
        public static float TargetMusicDuck(CityState state, float dialogueLevel, float travelLevel)
        {
            switch (state)
            {
                case CityState.Grid:
                    return Mathf.Clamp01(travelLevel);
                case CityState.Dialogue:
                case CityState.Shop:
                case CityState.Stash:
                case CityState.Rest:
                case CityState.Fabricator:
                case CityState.Map:
                case CityState.Journal:
                case CityState.Inventory:
                case CityState.Paused:
                case CityState.Settings:
                    return Mathf.Clamp01(dialogueLevel);
                default:
                    return 1f;
            }
        }

        public static float StepDuck(float current, float target, float deltaTime, float attackSeconds, float releaseSeconds)
        {
            target = Mathf.Clamp01(target);
            if (!ClockMath.Finite(current)) current = target;
            if (!ClockMath.Finite(deltaTime) || deltaTime <= 0) return current;
            float duration = target < current ? Mathf.Max(.05f, attackSeconds) : Mathf.Max(.05f, releaseSeconds);
            float k = 1f - Mathf.Exp(-3f * deltaTime / duration);
            float next = Mathf.Lerp(current, target, k);
            return Mathf.Abs(next - target) < .001f ? target : next;
        }

        public static void EqualPowerCrossfade(float t, out float outGain, out float inGain)
        {
            t = Mathf.Clamp01(t);
            float angle = t * Mathf.PI * .5f;
            outGain = Mathf.Cos(angle);
            inGain = Mathf.Sin(angle);
        }

        public static int NextPlayableTrack(AudioClip[] playlist, int currentIndex)
        {
            if (playlist == null || playlist.Length == 0) return -1;
            int n = playlist.Length;
            int start = ((currentIndex + 1) % n + n) % n;
            for (int i = 0; i < n; i++)
            {
                int idx = (start + i) % n;
                if (playlist[idx]) return idx;
            }
            return -1;
        }

        /// Index of the first playlist clip with this name, or -1.
        public static int IndexOfTrack(AudioClip[] playlist, string clipName)
        {
            if (playlist == null || string.IsNullOrEmpty(clipName)) return -1;
            for (int i = 0; i < playlist.Length; i++)
                if (playlist[i] && playlist[i].name == clipName) return i;
            return -1;
        }

        /// The playable (non-null) playlist indices in random order. When more than one is playable the order never
        /// starts with avoidFirst, so a new round cannot repeat the track that just played and a session cannot open
        /// on the track the previous one opened on.
        public static int[] ShuffledOrder(AudioClip[] playlist, int avoidFirst, System.Random random)
        {
            if (playlist == null) return new int[0];
            var order = new System.Collections.Generic.List<int>();
            for (int i = 0; i < playlist.Length; i++) if (playlist[i]) order.Add(i);
            random ??= new System.Random();
            for (int i = order.Count - 1; i > 0; i--)
            {
                int j = random.Next(i + 1);
                (order[i], order[j]) = (order[j], order[i]);
            }
            if (order.Count > 1 && order[0] == avoidFirst)
            {
                int j = 1 + random.Next(order.Count - 1);
                (order[0], order[j]) = (order[j], order[0]);
            }
            return order.ToArray();
        }

        /// Next track in a shuffle bag: every playable track once per round, a fresh shuffle for each round, never the
        /// current track again straight away (unless it is the only playable one). Returns -1 when nothing is playable.
        public static int AdvanceShuffle(AudioClip[] playlist, ref int[] order, ref int position, int current, System.Random random)
        {
            int n = playlist == null ? 0 : playlist.Length;
            for (int round = 0; round < 2; round++)
            {
                position++;
                while (order != null && position < order.Length)
                {
                    int idx = order[position];
                    if (idx >= 0 && idx < n && playlist[idx] && idx != current) return idx;
                    position++;
                }
                order = ShuffledOrder(playlist, current, random);
                position = -1;
                if (order.Length == 0) return -1;
            }
            position = 0;
            return order[0];
        }
    }
}
