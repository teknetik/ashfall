using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    // THESIS: Tune the city from its existing field-console menu.
    // OWN-WORLD: Worn bronze frame, charcoal controls, ivory labels, cyan focus.
    // STORY: Hear volume changes immediately; try and confirm a display setup.
    // FIRST VIEWPORT: Sound/Video tabs, aligned labeled rows, fixed actions below.
    // FORM: Local extension of the supplied HUD; scroll only the settings rows.
    public sealed class SettingsPanel : IDisposable
    {
        readonly GameSettings settings;
        readonly VisualElement panel, soundPage, videoPage, controlsPage, confirmation, actions;
        readonly Button soundTab, videoTab, controlsTab, apply, discard, resetVideo, keep;
        readonly Label status, countdown, track, resolutionHelp;
        readonly ScrollView scroll;
        readonly Dictionary<string, SliderInt> sliders = new Dictionary<string, SliderInt>();
        readonly Dictionary<string, Label> percentages = new Dictionary<string, Label>();
        readonly Dictionary<string, DropdownField> choices = new Dictionary<string, DropdownField>();
        readonly Toggle mute, vsync, post, motion, invertY, hitMarkers, captions, conversationCamera;
        readonly Toggle benchGuidance;   // tutor agent, 21 Nov 2026: Brann's guided first job at the bench (BenchTutor.Enabled)
        readonly GameSession session;
        readonly IVisualElementScheduledItem ticker;
        List<Vector2Int> resolutions;
        bool video, controls, updating, wasPreviewing;
        CityAudio Audio => UnityEngine.Object.FindAnyObjectByType<CityAudio>();

        public SettingsPanel(VisualElement panel, GameSettings settings, GameSession session)
        {
            this.panel = panel; this.settings = settings; this.session = session;
            var tabs = new VisualElement { name = "settings-tabs" }; tabs.AddToClassList("settings-tabs"); panel.Add(tabs);
            soundTab = Button(tabs, "sound-tab", "Sound", () => SelectTab(false));
            videoTab = Button(tabs, "video-tab", "Video", () => SelectTab(true));
            controlsTab = Button(tabs, "controls-tab", "Controls", () => SelectTab(false, true));
            scroll = new ScrollView { name = "settings-scroll", horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            UiNavigation.KeepFocusVisible(scroll);
            panel.Add(scroll);
            tabs.RegisterCallback<NavigationMoveEvent>(NavigateTabs, TrickleDown.TrickleDown);
            soundPage = new VisualElement { name = "sound-page" }; scroll.Add(soundPage);
            videoPage = new VisualElement { name = "video-page" }; scroll.Add(videoPage);
            controlsPage = new VisualElement { name = "controls-page" }; scroll.Add(controlsPage);
            Heading(soundPage, "Volume");
            Slider(soundPage, "master-volume", "Master", 0, 100, value => { settings.Sound.master = value / 100f; settings.SaveSound(); });
            mute = Toggle(soundPage, "mute-all", "Mute all audio", value => { settings.Sound.muted = value; settings.SaveSound(); });
            Slider(soundPage, "music-volume", "Music", 0, 100, value => { settings.Sound.music = value / 100f; settings.SaveSound(); });
            Slider(soundPage, "ambience-volume", "Ambience", 0, 100, value => { settings.Sound.ambience = value / 100f; settings.SaveSound(); });
            Slider(soundPage, "effects-volume", "Effects", 0, 100, value => { settings.Sound.effects = value / 100f; settings.SaveSound(); });
            Note(soundPage, "Ambience includes wind, market voices and terminal hums. Effects includes footsteps and interface sounds.");
            Heading(soundPage, "Accessibility");
            motion = Toggle(soundPage, "settings-reduced-motion", "Reduced motion", value => { if (session.reducedMotion != value) session.ToggleReducedMotion(); });
            motion.SetValueWithoutNotify(session.reducedMotion);
            // BarkDirector saves its own switch (PlayerPrefs, same prefix family); the panel only shows and sets it.
            captions = Toggle(soundPage, "bark-captions", "Bark captions", value => { BarkDirector.CaptionsEnabled = value; Refresh(); });
            Note(soundPage, "Bark captions subtitle what colonists say as you pass. Conversations always show their text.");
            Heading(soundPage, "City soundtrack");
            track = Note(soundPage, ""); track.name = "current-track";
            Note(soundPage, "Tracks play in a shuffled order, and each session opens on a different one.");
            var audioActions = new VisualElement(); audioActions.AddToClassList("settings-actions"); soundPage.Add(audioActions);
            Button(audioActions, "next-track", "Next track", () => Audio?.NextMusic());
            Button(audioActions, "test-effect", "Test effects", () => Audio?.PreviewEffect());
            Button(audioActions, "reset-sound", "Reset sound", settings.ResetSound);

            Heading(controlsPage, "Mouse");
            Slider(controlsPage, "mouse-sensitivity", "Look sensitivity", ControlOptions.MinSensitivity, ControlOptions.MaxSensitivity, value => { settings.Controls.sensitivity = value; settings.SaveControls(); });
            invertY = Toggle(controlsPage, "invert-mouse-y", "Invert look up/down", value => { settings.Controls.invertY = value; settings.SaveControls(); });
            Note(controlsPage, "The mouse turns the camera whenever no window is open. Hold Left Alt to free the pointer for the HUD; any open window frees it too.");
            Heading(controlsPage, "Combat feedback");
            Slider(controlsPage, "camera-shake", "Camera shake", 0, 100, value => { settings.Controls.cameraShake = value; settings.SaveControls(); });
            hitMarkers = Toggle(controlsPage, "hit-markers", "Hit markers and ticks", value => { settings.Controls.hitMarkers = value; settings.SaveControls(); });
            Note(controlsPage, "Camera shake follows shots, hits taken and nearby wrecks. Reduced motion (Sound tab) turns it off.");
            Heading(controlsPage, "Camera and interface");
            conversationCamera = Toggle(controlsPage, "conversation-camera", "Conversation camera", value => { settings.Interface.conversationCamera = value; settings.SaveInterface(); });
            benchGuidance = Toggle(controlsPage, "bench-guidance", "Brann's guidance", value => BenchTutor.Enabled = value);
            Choice(controlsPage, "interface-mode", "Interface", new List<string> { "Full", "Adaptive" }, index => { settings.Interface.mode = index; settings.SaveInterface(); });
            Choice(controlsPage, "interface-text-size", "Interface text", new List<string> { "Compact", "Larger" }, index => { settings.Interface.largeText = index == 1; settings.SaveInterface(); });
            Heading(controlsPage, "Field survey");
            Choice(controlsPage, "minimap-orientation", "Map orientation", new List<string> { "North-up", "Heading-up" }, index => { settings.Interface.minimapHeadingUp = index == 1; settings.SaveInterface(); });
            Choice(controlsPage, "minimap-zoom", "Map zoom", new List<string> { "Close · 48 m", "Standard · 86 m", "Wide · 144 m" }, index => { settings.Interface.minimapZoom = index; settings.SaveInterface(); });
            Note(controlsPage, "The field survey is available with online Cartography. Hold Left Alt to move it.");
            Note(controlsPage, "The conversation camera frames whoever you talk to over your shoulder and moves the conversation to the bottom of the screen. Adaptive fades the colonist panel, Field Notes, event log and key hints after a few quiet seconds; each returns when it changes, in combat, while a window is open and while Left Alt is held.");
            Heading(controlsPage, "Keys");
            Note(controlsPage, "WASD move · Shift run · Space jump · E interact · Tab field pack · J journal · 1 primary weapon · 2 sidearm · 3–0 hotbar items · Right mouse aim · Left mouse or F fire · G set your pack down or pick it up (outside the walls) · Wheel zoom · R return to East Gate · Esc pause");
            var controlActions = new VisualElement(); controlActions.AddToClassList("settings-actions"); controlsPage.Add(controlActions);
            Button(controlActions, "reset-controls", "Reset controls", () => { settings.ResetControls(); settings.ResetInterface(); });

            Heading(videoPage, "Display");
            Choice(videoPage, "resolution", "Resolution", new List<string>(), index =>
                settings.Edit(v => { v.width = resolutions[index].x; v.height = resolutions[index].y; }));
            Choice(videoPage, "window-mode", "Window mode", new List<string> { "Windowed", "Fullscreen (borderless)" }, index => settings.Edit(v => v.windowMode = index));
            resolutionHelp = Note(videoPage, "");
            Heading(videoPage, "Graphics quality");
            Choice(videoPage, "graphics-preset", "Preset", new List<string> { "Low", "Medium", "High", "Custom" }, index => settings.Edit(v => { if (index < 3) v.UsePreset(index); else v.preset = 3; }));
            Slider(videoPage, "render-scale", "Render scale", 50, 100, value => settings.Edit(v => v.renderPercent = value, true));
            Choice(videoPage, "shadow-quality", "Shadows", new List<string> { "Off", "Low", "Medium", "High" }, index => settings.Edit(v => v.shadows = index, true));
            Choice(videoPage, "anti-aliasing", "Anti-aliasing", new List<string>(VideoOptions.AntiAliasingNames), index => settings.Edit(v => v.antiAliasing = VideoOptions.AntiAliasingCodes[index], true));
            Choice(videoPage, "texture-quality", "Textures", new List<string> { "Full resolution", "Half resolution", "Quarter resolution" }, index => settings.Edit(v => v.textureLimit = index, true));
            post = Toggle(videoPage, "post-processing", "Post-processing", value => settings.Edit(v => v.postProcessing = value, true));
            Note(videoPage, "Lower render scale improves performance while keeping the interface sharp. Post-processing controls the city’s bloom and colour grading.");
            Heading(videoPage, "Frame rate");
            vsync = Toggle(videoPage, "v-sync", "VSync", value => settings.Edit(v => v.vSync = value));
            Choice(videoPage, "frame-limit", "Frame limit", GameSettings.FrameLimits.Select(f => f == 0 ? "Unlimited" : f + " fps").ToList(), index => settings.Edit(v => v.frameLimit = GameSettings.FrameLimits[index]));
            Note(videoPage, "VSync follows your monitor’s refresh rate and takes priority over the frame limit.");

            status = Note(panel, ""); status.name = "settings-status";
            actions = new VisualElement { name = "video-actions" }; actions.AddToClassList("settings-actions"); panel.Add(actions);
            resetVideo = Button(actions, "reset-video", "Reset video", settings.ResetVideo);
            discard = Button(actions, "discard-video", "Discard", settings.DiscardVideo);
            apply = Button(actions, "apply-video", "Apply video", settings.ApplyVideo); apply.AddToClassList("primary-setting-action");
            confirmation = new VisualElement { name = "video-confirmation" }; panel.Add(confirmation);
            countdown = Note(confirmation, ""); countdown.name = "video-countdown";
            var confirmActions = new VisualElement(); confirmActions.AddToClassList("settings-actions"); confirmation.Add(confirmActions);
            Button(confirmActions, "revert-video", "Revert · Esc", settings.RevertVideo);
            keep = Button(confirmActions, "keep-video", "Keep changes", settings.KeepVideo); keep.AddToClassList("primary-setting-action");
            settings.Changed += Refresh;
            ticker = panel.schedule.Execute(Tick).Every(100);
            Refresh();
        }
        static Button Button(VisualElement parent, string name, string text, Action action)
        { var button = new Button(action) { name = name, text = text }; parent.Add(button); return button; }
        static void Heading(VisualElement parent, string text)
        { var label = new Label(text); label.AddToClassList("settings-heading"); parent.Add(label); }
        static Label Note(VisualElement parent, string text)
        { var label = new Label(text); label.AddToClassList("settings-note"); parent.Add(label); return label; }
        void Slider(VisualElement parent, string name, string label, int low, int high, Action<int> change)
        {
            var row = new VisualElement(); row.AddToClassList("settings-row"); parent.Add(row);
            var slider = new SliderInt(label, low, high) { name = name }; slider.AddToClassList("settings-field"); row.Add(slider);
            var percent = new Label { name = name + "-value" }; percent.AddToClassList("setting-percent"); row.Add(percent);
            sliders.Add(name, slider); percentages.Add(name, percent);
            slider.RegisterValueChangedCallback(e => { if (!updating) change(e.newValue); });
        }
        Toggle Toggle(VisualElement parent, string name, string label, Action<bool> change)
        {
            var field = new Toggle(label) { name = name }; field.AddToClassList("settings-field"); field.AddToClassList("settings-toggle"); parent.Add(field);
            field.RegisterValueChangedCallback(e => { if (!updating) change(e.newValue); }); return field;
        }
        void Choice(VisualElement parent, string name, string label, List<string> values, Action<int> change)
        {
            var field = new DropdownField(label, values, values.Count == 0 ? -1 : 0) { name = name };
            field.AddToClassList("settings-field"); parent.Add(field); choices.Add(name, field);
            field.RegisterValueChangedCallback(_ => { if (!updating && field.index >= 0) change(field.index); });
        }
        void SelectTab(bool showVideo, bool showControls = false)
        {
            if (settings.Previewing) return;
            video = showVideo && !showControls; controls = showControls; scroll.scrollOffset = Vector2.zero; Refresh();
        }
        void NavigateTabs(NavigationMoveEvent e)
        {
            if (settings.Previewing || !UiNavigation.IsArrow(e.direction)) return;
            var focused = panel.focusController?.focusedElement as Button;
            var order = new[] { soundTab, videoTab, controlsTab };
            int i = Array.IndexOf(order, focused);
            if (i < 0) return;
            if (e.direction == NavigationMoveEvent.Direction.Left || e.direction == NavigationMoveEvent.Direction.Right)
            {
                int next = UiNavigation.ListStep(i, order.Length, e.direction == NavigationMoveEvent.Direction.Right ? 1 : -1);
                order[next].Focus();
                UiNavigation.Consume(e, panel);
            }
            else if (e.direction == NavigationMoveEvent.Direction.Down)
            {
                var page = controls ? controlsPage : video ? videoPage : soundPage;
                var first = UiNavigation.TabStops(page).FirstOrDefault();
                if (first != null) { first.Focus(); UiNavigation.Consume(e, panel); }
            }
        }
        static void Show(VisualElement element, bool value) => element.style.display = value ? DisplayStyle.Flex : DisplayStyle.None;
        void Value(string name, float value) { int n = Mathf.RoundToInt(value); sliders[name].SetValueWithoutNotify(n); percentages[name].text = n + "%"; }
        void ChoiceValue(string name, int index) { var c = choices[name].choices; if (c == null || c.Count == 0) return; choices[name].SetValueWithoutNotify(c[Mathf.Clamp(index, 0, c.Count - 1)]); }
        public void Refresh()
        {
            updating = true;
            Show(soundPage, !video && !controls); Show(videoPage, video); Show(controlsPage, controls);
            soundTab.EnableInClassList("active-tab", !video && !controls); videoTab.EnableInClassList("active-tab", video); controlsTab.EnableInClassList("active-tab", controls);
            var s = settings.Sound; var v = settings.Draft;
            Value("master-volume", s.master * 100); Value("music-volume", s.music * 100); Value("ambience-volume", s.ambience * 100); Value("effects-volume", s.effects * 100);
            mute.SetValueWithoutNotify(s.muted); motion.SetValueWithoutNotify(session.reducedMotion);
            Value("mouse-sensitivity", settings.Controls.sensitivity); invertY.SetValueWithoutNotify(settings.Controls.invertY);
            Value("camera-shake", settings.Controls.cameraShake); hitMarkers.SetValueWithoutNotify(settings.Controls.hitMarkers);
            captions.SetValueWithoutNotify(BarkDirector.CaptionsEnabled);
            benchGuidance.SetValueWithoutNotify(BenchTutor.Enabled);
            conversationCamera.SetValueWithoutNotify(settings.Interface.conversationCamera); ChoiceValue("interface-mode", (int)settings.Interface.Mode);
            ChoiceValue("interface-text-size", settings.Interface.largeText ? 1 : 0);
            ChoiceValue("minimap-orientation", settings.Interface.minimapHeadingUp ? 1 : 0);
            ChoiceValue("minimap-zoom", settings.Interface.minimapZoom);
            resolutions = settings.Resolutions(); choices["resolution"].choices = resolutions.Select(r => r.x + " × " + r.y).ToList();
            ChoiceValue("resolution", resolutions.IndexOf(new Vector2Int(v.width, v.height)));
            ChoiceValue("window-mode", v.windowMode); ChoiceValue("graphics-preset", v.preset);
            Value("render-scale", v.renderPercent); ChoiceValue("shadow-quality", v.shadows);
            ChoiceValue("anti-aliasing", Mathf.Max(0, Array.IndexOf(VideoOptions.AntiAliasingCodes, v.antiAliasing)));
            ChoiceValue("texture-quality", v.textureLimit); ChoiceValue("frame-limit", Array.IndexOf(GameSettings.FrameLimits, v.frameLimit));
            post.SetValueWithoutNotify(v.postProcessing); vsync.SetValueWithoutNotify(v.vSync);
            choices["frame-limit"].SetEnabled(!v.vSync);
            resolutionHelp.text = Application.isEditor ? "Display changes take effect in the Linux player." : v.windowMode == 1 ? "Fullscreen fills the desktop; the chosen resolution controls the game image." : "Resolution sets the size of the game window.";
            bool preview = settings.Previewing;
            scroll.SetEnabled(!preview); soundTab.SetEnabled(!preview); videoTab.SetEnabled(!preview); controlsTab.SetEnabled(!preview);
            Show(actions, video && !preview); Show(confirmation, preview); Show(status, !preview);
            apply.SetEnabled(settings.HasChanges); discard.SetEnabled(settings.HasChanges);
            status.text = controls ? "Control changes take effect at once and are saved automatically." : video ? settings.HasChanges ? "Unapplied changes · Apply to try them for 15 seconds." : settings.VideoMessage == "" ? "Video settings are up to date." : settings.VideoMessage : s.muted ? "All audio is muted. Uncheck Mute all audio to listen." : "Volume changes are heard immediately and saved automatically.";
            if (preview && !wasPreviewing) panel.schedule.Execute(() => keep.Focus());
            if (!preview && wasPreviewing) panel.schedule.Execute(() => videoTab.Focus());
            wasPreviewing = preview; updating = false; Tick();
        }
        void Tick()
        {
            if (panel == null || settings == null || panel.resolvedStyle.display == DisplayStyle.None) return;
            if (settings.Previewing) countdown.text = "Keep these video settings? Reverting in " + settings.SecondsRemaining + " seconds.";
            if (!video) track.text = "Now playing · " + (Audio ? Audio.CurrentTrack : "Music unavailable");
        }
        public void Dispose() { ticker?.Pause(); if (settings != null) settings.Changed -= Refresh; }
    }
}
