using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    // System Settings screen (25 Nov 2026; boards/system/SPEC.md §3 & boards/RULES.md).
    // Plain, calm start-menu language: CutFrame fields/switches/buttons, 3 px cyan-bright focus bar,
    // pointer-move-to-focus, RULES 3 unavailable locks & reason lines, RULES 4 3-px scroll track.
    // Keeps every element name, control type, tab membership and detached construction contract.
    public sealed class SettingsPanel : IDisposable
    {
        readonly GameSettings settings;
        readonly GameSession session;
        readonly VisualElement panel, tabsHost, soundPage, videoPage, controlsPage, confirmation, actions, footer, statusWrap;
        readonly VisualElement vsyncReasonWrap;
        readonly Button soundTab, videoTab, controlsTab, apply, discard, resetVideo, keep, revert;
        readonly SystemUi.SystemButtonView applyView, discardView, resetVideoView, keepView, revertView;
        readonly AshfallIcon soundTabLock, videoTabLock, controlsTabLock, statusIcon;
        readonly Label status, countdown, track, resolutionHelp;
        readonly LineMeter previewMeter;
        readonly ScrollView scroll;
        readonly SystemModalChrome chrome;

        readonly Dictionary<string, SliderInt> sliders = new Dictionary<string, SliderInt>();
        readonly Dictionary<string, VisualElement> sliderFills = new Dictionary<string, VisualElement>();
        readonly Dictionary<string, Label> percentages = new Dictionary<string, Label>();
        readonly Dictionary<string, DropdownField> choices = new Dictionary<string, DropdownField>();
        readonly Dictionary<string, DropdownRowView> dropdownViews = new Dictionary<string, DropdownRowView>();
        readonly List<ToggleRowView> toggleViews = new List<ToggleRowView>();

        readonly Toggle mute, vsync, post, motion, invertY, hitMarkers, captions, conversationCamera;
        readonly Toggle benchGuidance;
        readonly IVisualElementScheduledItem ticker;

        List<Vector2Int> resolutions;
        bool video, controls, updating, wasPreviewing, popupWasOpen;
        VisualElement focusedControl;
        string lastHintKind;
        CityAudio Audio => UnityEngine.Object.FindAnyObjectByType<CityAudio>();

        sealed class ToggleRowView
        {
            public VisualElement Row;
            public Toggle Field;
            public SystemUi.SwitchView Switch;
            public Label Word;
            public bool Focused;
            public void Refresh()
            {
                bool on = Field.value;
                Switch.Update(on, Focused);
                Word.text = on ? "On" : "Off";
            }
        }

        sealed class DropdownRowView
        {
            public VisualElement Row;
            public DropdownField Field;
            public CutFrame Frame;
            public AshfallIcon Chevron;
            public bool Focused;
            public bool Open;
            public void Refresh(bool enabled)
            {
                Row.EnableInClassList("sys-row--disabled", !enabled);
                Row.EnableInClassList("sys-row--open", Open);
                Frame.Tone = Open ? "cyan-bright" : Focused ? "cyan" : "cyan-dim";
                Chevron.Icon = Open ? "up" : "down";
            }
        }

        public SettingsPanel(VisualElement panel, GameSettings settings, GameSession session)
        {
            this.panel = panel;
            this.settings = settings;
            this.session = session;

            tabsHost = new VisualElement { name = "settings-tabs" };
            tabsHost.AddToClassList("settings-tabs");
            panel.Add(tabsHost);
            (soundTab, soundTabLock) = MakeTab(tabsHost, "sound-tab", "SOUND", () => SelectTab(false));
            (videoTab, videoTabLock) = MakeTab(tabsHost, "video-tab", "VIDEO", () => SelectTab(true));
            (controlsTab, controlsTabLock) = MakeTab(tabsHost, "controls-tab", "CONTROLS", () => SelectTab(false, true));

            scroll = new ScrollView { name = "settings-scroll", horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            UiNavigation.KeepFocusVisible(scroll);
            panel.Add(scroll);
            tabsHost.RegisterCallback<NavigationMoveEvent>(NavigateTabs, TrickleDown.TrickleDown);

            soundPage = new VisualElement { name = "sound-page" };
            videoPage = new VisualElement { name = "video-page" };
            controlsPage = new VisualElement { name = "controls-page" };
            scroll.Add(soundPage);
            scroll.Add(videoPage);
            scroll.Add(controlsPage);

            // ---- Sound tab
            var gVol = Group(soundPage, "VOLUME", first: true);
            Slider(gVol, "master-volume", "Master", 0, 100, value => { settings.Sound.master = value / 100f; settings.SaveSound(); });
            mute = Toggle(gVol, "mute-all", "Mute all audio", value => { settings.Sound.muted = value; settings.SaveSound(); });
            Slider(gVol, "music-volume", "Music", 0, 100, value => { settings.Sound.music = value / 100f; settings.SaveSound(); });
            Slider(gVol, "ambience-volume", "Ambience", 0, 100, value => { settings.Sound.ambience = value / 100f; settings.SaveSound(); });
            Slider(gVol, "effects-volume", "Effects", 0, 100, value => { settings.Sound.effects = value / 100f; settings.SaveSound(); });
            Note(gVol, "Ambience includes wind, market voices and terminal hums. Effects includes footsteps and interface sounds.");

            var gAcc = Group(soundPage, "ACCESSIBILITY");
            motion = Toggle(gAcc, "settings-reduced-motion", "Reduced motion", value => { if (session.reducedMotion != value) session.ToggleReducedMotion(); });
            motion.SetValueWithoutNotify(session.reducedMotion);
            captions = Toggle(gAcc, "bark-captions", "Bark captions", value => { BarkDirector.CaptionsEnabled = value; Refresh(); });
            Note(gAcc, "Bark captions subtitle what colonists say as you pass. Conversations always show their text.");

            var gOst = Group(soundPage, "CITY SOUNDTRACK");
            track = ReadOnlyRow(gOst, "Now playing", "current-track");
            Note(gOst, "Tracks play in a shuffled order, and each session opens on a different one.");
            var audioActions = new VisualElement();
            audioActions.AddToClassList("settings-actions");
            audioActions.AddToClassList("sys-inpage-actions");
            gOst.Add(audioActions);
            MakeButton(audioActions, "next-track", "NEXT TRACK", () => Audio?.NextMusic(), first: true);
            MakeButton(audioActions, "test-effect", "TEST EFFECTS", () => Audio?.PreviewEffect());
            MakeButton(audioActions, "reset-sound", "RESET SOUND", settings.ResetSound);

            // ---- Controls tab
            var gMouse = Group(controlsPage, "MOUSE", first: true);
            Slider(gMouse, "mouse-sensitivity", "Look sensitivity", ControlOptions.MinSensitivity, ControlOptions.MaxSensitivity, value => { settings.Controls.sensitivity = value; settings.SaveControls(); });
            invertY = Toggle(gMouse, "invert-mouse-y", "Invert look up/down", value => { settings.Controls.invertY = value; settings.SaveControls(); });
            Note(gMouse, "The mouse turns the camera whenever no window is open. Hold Left Alt to free the pointer for the HUD; any open window frees it too.");

            var gCombat = Group(controlsPage, "COMBAT FEEDBACK");
            Slider(gCombat, "camera-shake", "Camera shake", 0, 100, value => { settings.Controls.cameraShake = value; settings.SaveControls(); });
            hitMarkers = Toggle(gCombat, "hit-markers", "Hit markers and ticks", value => { settings.Controls.hitMarkers = value; settings.SaveControls(); });
            Note(gCombat, "Camera shake follows shots, hits taken and nearby wrecks. Reduced motion (Sound tab) turns it off.");

            var gCamUi = Group(controlsPage, "CAMERA AND INTERFACE");
            conversationCamera = Toggle(gCamUi, "conversation-camera", "Conversation camera", value => { settings.Interface.conversationCamera = value; settings.SaveInterface(); });
            benchGuidance = Toggle(gCamUi, "bench-guidance", "Brann's guidance", value => BenchTutor.Enabled = value);
            Choice(gCamUi, "interface-mode", "Interface", new List<string> { "Full", "Adaptive" }, index => { settings.Interface.mode = index; settings.SaveInterface(); });
            Choice(gCamUi, "interface-text-size", "Interface text", new List<string> { "Compact", "Larger" }, index => { settings.Interface.largeText = index == 1; settings.SaveInterface(); });
            Choice(gCamUi, "interface-scale", "Interface scale", new List<string>(InterfaceOptions.ScaleLabels), index =>
            {
                settings.Interface.scale = InterfaceOptions.ScaleValues[Mathf.Clamp(index, 0, InterfaceOptions.ScaleValues.Length - 1)];
                settings.SaveInterface();
            });
            // Reworded Adaptive HUD description (VERIFY-1 item 3, boards/system/SPEC.md §3).
            Note(gCamUi, "The conversation camera frames whoever you talk to over your shoulder and moves the conversation to the bottom of the screen. Adaptive keeps the compass, hotbar and current mission on screen and lets the other readouts fade after a few quiet seconds; each returns when it changes, in combat, while a window is open and while Left Alt is held.");
            Note(gCamUi, "Interface scale sizes the HUD, menus and station screens. The Anchor’s workspace keeps its size.");

            var gSurvey = Group(controlsPage, "FIELD SURVEY");
            Choice(gSurvey, "minimap-orientation", "Map orientation", new List<string> { "North-up", "Heading-up" }, index => { settings.Interface.minimapHeadingUp = index == 1; settings.SaveInterface(); });
            Choice(gSurvey, "minimap-zoom", "Map zoom", new List<string> { "Close · 48 m", "Standard · 86 m", "Wide · 144 m" }, index => { settings.Interface.minimapZoom = index; settings.SaveInterface(); });
            Note(gSurvey, "The field survey is available with online Cartography. Hold Left Alt to move it.");

            var gKeys = Group(controlsPage, "KEYS");
            BuildControlsKeysGrid(gKeys);
            var controlActions = new VisualElement();
            controlActions.AddToClassList("settings-actions");
            controlActions.AddToClassList("sys-inpage-actions");
            gKeys.Add(controlActions);
            MakeButton(controlActions, "reset-controls", "RESET CONTROLS AND INTERFACE", () => { settings.ResetControls(); settings.ResetInterface(); }, first: true);

            // ---- Video tab
            var gDisp = Group(videoPage, "DISPLAY", first: true);
            Choice(gDisp, "resolution", "Resolution", new List<string>(), index =>
                settings.Edit(v => { v.width = resolutions[index].x; v.height = resolutions[index].y; }));
            Choice(gDisp, "window-mode", "Window mode", new List<string> { "Windowed", "Fullscreen (borderless)" }, index => settings.Edit(v => v.windowMode = index));
            resolutionHelp = Note(gDisp, "");

            var gQual = Group(videoPage, "GRAPHICS QUALITY");
            Choice(gQual, "graphics-preset", "Preset", new List<string> { "Low", "Medium", "High", "Custom" }, index => settings.Edit(v => { if (index < 3) v.UsePreset(index); else v.preset = 3; }));
            Slider(gQual, "render-scale", "Render scale", 50, 100, value => settings.Edit(v => v.renderPercent = value, true));
            Choice(gQual, "shadow-quality", "Shadows", new List<string> { "Off", "Low", "Medium", "High" }, index => settings.Edit(v => v.shadows = index, true));
            Choice(gQual, "anti-aliasing", "Anti-aliasing", new List<string>(VideoOptions.AntiAliasingNames), index => settings.Edit(v => v.antiAliasing = VideoOptions.AntiAliasingCodes[index], true));
            Choice(gQual, "texture-quality", "Textures", new List<string> { "Full resolution", "Half resolution", "Quarter resolution" }, index => settings.Edit(v => v.textureLimit = index, true));
            post = Toggle(gQual, "post-processing", "Post-processing", value => settings.Edit(v => v.postProcessing = value, true));
            Note(gQual, "Lower render scale improves performance while keeping the interface sharp. Post-processing controls the city’s bloom and colour grading.");

            var gRate = Group(videoPage, "FRAME RATE");
            vsync = Toggle(gRate, "v-sync", "VSync", value => settings.Edit(v => v.vSync = value));
            Choice(gRate, "frame-limit", "Frame limit", GameSettings.FrameLimits.Select(f => f == 0 ? "Unlimited" : f + " fps").ToList(), index => settings.Edit(v => v.frameLimit = GameSettings.FrameLimits[index]));
            vsyncReasonWrap = NoteWithLock(gRate, "VSync follows your monitor’s refresh rate and takes priority over the frame limit.", out _);

            // ---- Footer (status + actions, or 15 s video preview confirmation)
            footer = new VisualElement { name = "settings-footer" };
            footer.AddToClassList("sys-foot");
            panel.Add(footer);

            statusWrap = new VisualElement { name = "settings-status-wrap" };
            statusWrap.AddToClassList("sys-status-wrap");
            statusIcon = new AshfallIcon("info") { Tone = "cyan", pickingMode = PickingMode.Ignore };
            statusIcon.AddToClassList("sys-status-icon");
            statusIcon.style.display = DisplayStyle.None;
            status = new Label { name = "settings-status", pickingMode = PickingMode.Ignore };
            status.AddToClassList("settings-note");
            statusWrap.Add(statusIcon);
            statusWrap.Add(status);
            footer.Add(statusWrap);

            actions = new VisualElement { name = "video-actions" };
            actions.AddToClassList("settings-actions");
            footer.Add(actions);
            resetVideoView = MakeButton(actions, "reset-video", "RESET VIDEO", settings.ResetVideo, first: true);
            discardView = MakeButton(actions, "discard-video", "DISCARD", settings.DiscardVideo);
            applyView = MakeButton(actions, "apply-video", "APPLY VIDEO", settings.ApplyVideo, primary: true);
            resetVideo = resetVideoView.Button;
            discard = discardView.Button;
            apply = applyView.Button;
            apply.AddToClassList("primary-setting-action");

            confirmation = new VisualElement { name = "video-confirmation" };
            footer.Add(confirmation);
            var previewLeft = new VisualElement { pickingMode = PickingMode.Ignore };
            previewLeft.AddToClassList("sys-preview-left");
            var previewHead = new VisualElement { pickingMode = PickingMode.Ignore };
            previewHead.AddToClassList("sys-preview-head");
            var clockIcon = new AshfallIcon("clock") { Tone = "amber-text", pickingMode = PickingMode.Ignore };
            clockIcon.AddToClassList("sys-preview-clock");
            countdown = new Label { name = "video-countdown", pickingMode = PickingMode.Ignore };
            countdown.AddToClassList("settings-note");
            previewHead.Add(clockIcon);
            previewHead.Add(countdown);
            previewMeter = new LineMeter
            {
                Thickness = 3f,
                Tick = false,
                Tone = "amber",
                TrackTone = "cyan-faint",
                Low = 0f,
                Critical = 0f,
                Animate = false,
                Value = 1f,
                pickingMode = PickingMode.Ignore,
            };
            previewMeter.AddToClassList("sys-preview-meter");
            previewLeft.Add(previewHead);
            previewLeft.Add(previewMeter);
            confirmation.Add(previewLeft);

            var confirmActions = new VisualElement();
            confirmActions.AddToClassList("settings-actions");
            confirmActions.AddToClassList("sys-preview-actions");
            confirmation.Add(confirmActions);
            revertView = MakeButton(confirmActions, "revert-video", "REVERT", settings.RevertVideo, keyCapText: "Esc", first: true);
            keepView = MakeButton(confirmActions, "keep-video", "KEEP CHANGES", settings.KeepVideo, primary: true);
            revert = revertView.Button;
            keep = keepView.Button;
            keep.AddToClassList("primary-setting-action");

            // Attach System modal chrome when hosted in the live HUD (#modal -> #shade); safe no-op when detached.
            chrome = new SystemModalChrome(panel, tabsHost, session, PopulateSettingsHints);

            panel.RegisterCallback<FocusInEvent>(e => { focusedControl = e.target as VisualElement; RefreshContextHints(); });
            tabsHost.RegisterCallback<FocusInEvent>(e => { focusedControl = e.target as VisualElement; RefreshContextHints(); });
            panel.RegisterCallback<AttachToPanelEvent>(_ => AttachPanelDropdownStyles());
            AttachPanelDropdownStyles();

            settings.Changed += Refresh;
            ticker = panel.schedule.Execute(Tick).Every(100);
            Refresh();
        }

        void AttachPanelDropdownStyles()
        {
            var vt = panel?.panel?.visualTree;
            if (vt == null) return;
            vt.AddToClassList("af-tokens");
            var tokens = Resources.Load<StyleSheet>("Interface/Tokens");
            if (tokens != null && !vt.styleSheets.Contains(tokens)) vt.styleSheets.Add(tokens);
            var sys = Resources.Load<StyleSheet>(CityHud.SystemSheet);
            if (sys != null && !vt.styleSheets.Contains(sys)) vt.styleSheets.Add(sys);
        }

        bool CanPointerFocus() => !IsDropdownPopupOpen();
        bool IsDropdownPopupOpen() => panel?.panel?.visualTree?.Q(className: "unity-base-dropdown__container-outer") != null;

        (Button button, AshfallIcon lockIcon) MakeTab(VisualElement parent, string name, string text, Action action)
        {
            var b = new Button(action) { name = name, text = "" };
            b.AddToClassList("sys-tab");
            SystemUi.AddFocusBar(b);
            var lk = new AshfallIcon("lock") { Tone = "white-dim", pickingMode = PickingMode.Ignore };
            lk.AddToClassList("sys-lock");
            lk.style.display = DisplayStyle.None;
            b.Add(lk);
            var lbl = new Label(text) { pickingMode = PickingMode.Ignore };
            lbl.AddToClassList("sys-tab-label");
            b.Add(lbl);
            var ul = new VisualElement { pickingMode = PickingMode.Ignore };
            ul.AddToClassList("sys-tab-ul");
            b.Add(ul);
            SystemUi.EnablePointerFocus(b, CanPointerFocus);
            parent.Add(b);
            return (b, lk);
        }

        SystemUi.SystemButtonView MakeButton(VisualElement parent, string name, string text, Action action, bool primary = false, string keyCapText = null, bool first = false)
        {
            var button = new Button(action) { name = name };
            var view = SystemUi.StyleButton(button, text, primary, keyCapText, first);
            parent.Add(button);
            return view;
        }

        static VisualElement Group(VisualElement parent, string heading, bool first = false)
        {
            var g = new VisualElement();
            g.AddToClassList("sys-group");
            if (first) g.AddToClassList("sys-group--first");
            var h = new Label(heading) { pickingMode = PickingMode.Ignore };
            h.AddToClassList("settings-heading");
            h.AddToClassList("sys-group-head");
            g.Add(h);
            parent.Add(g);
            return g;
        }

        static Label Note(VisualElement parent, string text)
        {
            NoteWithLock(parent, text, out var label);
            return label;
        }

        static VisualElement NoteWithLock(VisualElement parent, string text, out Label label)
        {
            var wrap = new VisualElement { pickingMode = PickingMode.Ignore };
            wrap.AddToClassList("sys-note-wrap");
            var lk = new AshfallIcon("lock") { Tone = "amber-text", pickingMode = PickingMode.Ignore };
            lk.AddToClassList("sys-lock");
            lk.AddToClassList("sys-note-lock");
            wrap.Add(lk);
            label = new Label(text) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("settings-note");
            label.AddToClassList("sys-note");
            wrap.Add(label);
            parent.Add(wrap);
            return wrap;
        }

        static Label ReadOnlyRow(VisualElement parent, string labelText, string valueName)
        {
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.AddToClassList("settings-row");
            row.AddToClassList("sys-row");
            var lblWrap = new VisualElement { pickingMode = PickingMode.Ignore };
            lblWrap.AddToClassList("sys-row-label-wrap");
            var lbl = new Label(labelText) { pickingMode = PickingMode.Ignore };
            lbl.AddToClassList("sys-row-label");
            lblWrap.Add(lbl);
            var val = new Label { name = valueName, pickingMode = PickingMode.Ignore };
            val.AddToClassList("sys-row-readonly-val");
            row.Add(lblWrap);
            row.Add(val);
            parent.Add(row);
            return val;
        }

        VisualElement MakeRow(VisualElement parent, out VisualElement body)
        {
            var row = new VisualElement();
            row.AddToClassList("settings-row");
            row.AddToClassList("sys-row");
            SystemUi.AddFocusBar(row);
            var rowLock = new AshfallIcon("lock") { Tone = "white-dim", pickingMode = PickingMode.Ignore };
            rowLock.AddToClassList("sys-row-lock");
            row.Add(rowLock);
            body = new VisualElement();
            body.AddToClassList("sys-row-body");
            row.Add(body);
            parent.Add(row);
            return row;
        }

        void Slider(VisualElement parent, string name, string label, int low, int high, Action<int> change)
        {
            var row = MakeRow(parent, out var body);
            var slider = new SliderInt(label, low, high) { name = name };
            slider.AddToClassList("settings-field");
            slider.AddToClassList("sys-field-slider");

            // Add cyan fill bar inside the slider drag container behind the dragger.
            var fill = new VisualElement { pickingMode = PickingMode.Ignore };
            fill.AddToClassList("sys-slider-fill");
            var dragContainer = slider.Q(className: "unity-base-slider__drag-container");
            dragContainer?.Insert(1, fill);

            var percent = new Label { name = name + "-value", pickingMode = PickingMode.Ignore };
            percent.AddToClassList("setting-percent");
            percent.AddToClassList("sys-row-value");

            body.Add(slider);
            body.Add(percent);

            slider.RegisterCallback<FocusInEvent>(_ => row.AddToClassList("sys-row--focused"));
            slider.RegisterCallback<FocusOutEvent>(_ => row.RemoveFromClassList("sys-row--focused"));
            SystemUi.EnablePointerFocus(slider, CanPointerFocus);

            sliders.Add(name, slider);
            sliderFills.Add(name, fill);
            percentages.Add(name, percent);
            slider.RegisterValueChangedCallback(e =>
            {
                UpdateSliderFill(name, e.newValue);
                percent.text = e.newValue + "%";
                if (!updating) change(e.newValue);
            });
        }

        void UpdateSliderFill(string name, int value)
        {
            if (!sliders.TryGetValue(name, out var s) || !sliderFills.TryGetValue(name, out var fill)) return;
            float span = Mathf.Max(1, s.highValue - s.lowValue);
            float pct = Mathf.Clamp01((value - s.lowValue) / span) * 100f;
            fill.style.width = Length.Percent(pct);
        }

        Toggle Toggle(VisualElement parent, string name, string label, Action<bool> change)
        {
            var row = MakeRow(parent, out var body);
            var field = new Toggle(label) { name = name };
            field.AddToClassList("settings-field");
            field.AddToClassList("settings-toggle");
            field.AddToClassList("sys-field-toggle");

            var checkmark = field.Q(className: "unity-toggle__checkmark");
            var sw = SystemUi.BuildSwitch(checkmark ?? field);

            var word = new Label("Off") { pickingMode = PickingMode.Ignore };
            word.AddToClassList("sys-row-value");
            word.AddToClassList("sys-row-value--word");

            body.Add(field);
            body.Add(word);

            var view = new ToggleRowView { Row = row, Field = field, Switch = sw, Word = word };
            toggleViews.Add(view);

            field.RegisterCallback<FocusInEvent>(_ => { view.Focused = true; row.AddToClassList("sys-row--focused"); view.Refresh(); });
            field.RegisterCallback<FocusOutEvent>(_ => { view.Focused = false; row.RemoveFromClassList("sys-row--focused"); view.Refresh(); });
            SystemUi.EnablePointerFocus(field, CanPointerFocus);
            field.RegisterValueChangedCallback(e =>
            {
                view.Refresh();
                if (!updating) change(e.newValue);
            });
            return field;
        }

        void Choice(VisualElement parent, string name, string label, List<string> values, Action<int> change)
        {
            var row = MakeRow(parent, out var body);
            var field = new DropdownField(label, values, values.Count == 0 ? -1 : 0) { name = name };
            field.AddToClassList("settings-field");
            field.AddToClassList("sys-field-dropdown");

            var input = field.Q(className: "unity-base-popup-field__input");
            var frame = new CutFrame
            {
                Cuts = "4 0 4 0",
                LineWeight = AshfallTokens.Line.Regular,
                Tone = "cyan-dim",
                Fill = "bg-cell",
                Marks = false,
                pickingMode = PickingMode.Ignore,
            };
            frame.AddToClassList("sys-frame-bg");
            var chevron = new AshfallIcon("down") { Tone = "cyan", pickingMode = PickingMode.Ignore };
            chevron.AddToClassList("sys-dd-chevron");
            if (input != null)
            {
                input.Insert(0, frame);
                input.Add(chevron);
            }

            body.Add(field);
            choices.Add(name, field);

            var view = new DropdownRowView { Row = row, Field = field, Frame = frame, Chevron = chevron };
            dropdownViews.Add(name, view);

            field.RegisterCallback<FocusInEvent>(_ => { view.Focused = true; row.AddToClassList("sys-row--focused"); view.Refresh(field.enabledSelf); });
            field.RegisterCallback<FocusOutEvent>(_ => { view.Focused = false; row.RemoveFromClassList("sys-row--focused"); view.Refresh(field.enabledSelf); });
            SystemUi.EnablePointerFocus(field, CanPointerFocus);
            field.RegisterValueChangedCallback(_ => { if (!updating && field.index >= 0) change(field.index); });
        }

        static void BuildControlsKeysGrid(VisualElement group)
        {
            var grid = new VisualElement { pickingMode = PickingMode.Ignore };
            grid.AddToClassList("sys-keygrid");
            // Two-column KEYS reference (board 13, SPEC §3): authored list + omitted bindings from Controls.inputactions.
            var rows = new (string what, bool wide, string[] tokens)[]
            {
                ("move", false, new[] { "W", "A", "S", "D" }),
                ("inventory", false, new[] { "Tab" }),
                ("run", false, new[] { "Shift" }),
                ("journal", false, new[] { "J" }),
                ("jump", false, new[] { "Space" }),
                ("map", false, new[] { "M" }),
                ("dodge", false, new[] { "V" }),
                ("assistant", false, new[] { "L" }),
                ("interact", false, new[] { "E" }),
                ("diagnostics", false, new[] { "F1" }),
                ("return to East Gate", false, new[] { "Hold", "R" }),
                ("previous / next application", false, new[] { "Ctrl", "+", "←", "→" }),
                ("pause", false, new[] { "Esc" }),
                ("primary weapon", false, new[] { "1" }),
                ("free the pointer", false, new[] { "Hold", "Left Alt" }),
                ("sidearm", false, new[] { "2" }),
                ("zoom", false, new[] { "$Wheel" }),
                ("hotbar items", false, new[] { "3", "–", "0" }),
                ("photo mode", false, new[] { "P" }),
                ("aim", false, new[] { "$Right mouse" }),
                ("cycle rifle ammunition", false, new[] { "X" }),
                ("fire", false, new[] { "$Left mouse", "/", "F" }),
                ("crouch", false, new[] { "C" }),
                ("EMP disruptor", false, new[] { "Q" }),
                ("inspect (Outer Berms)", false, new[] { "Hold", "T" }),
                ("nano overcharge", false, new[] { "Z" }),
                ("set your pack down or pick it up (outside the walls)", true, new[] { "G" }),
            };
            foreach (var r in rows) grid.Add(SystemUi.BuildKeyReferenceRow(r.what, r.wide, r.tokens));
            group.Add(grid);
        }

        void SelectTab(bool showVideo, bool showControls = false)
        {
            if (settings.Previewing) return;
            video = showVideo && !showControls;
            controls = showControls;
            scroll.scrollOffset = Vector2.zero;
            Refresh();
        }

        void NavigateTabs(NavigationMoveEvent e)
        {
            if (settings.Previewing || !UiNavigation.IsArrow(e.direction)) return;
            var focused = tabsHost.focusController?.focusedElement as Button;
            var order = new[] { soundTab, videoTab, controlsTab };
            int i = Array.IndexOf(order, focused);
            if (i < 0) return;
            if (e.direction == NavigationMoveEvent.Direction.Left || e.direction == NavigationMoveEvent.Direction.Right)
            {
                int next = UiNavigation.ListStep(i, order.Length, e.direction == NavigationMoveEvent.Direction.Right ? 1 : -1);
                order[next].Focus();
                UiNavigation.Consume(e, tabsHost);
            }
            else if (e.direction == NavigationMoveEvent.Direction.Down)
            {
                var page = controls ? controlsPage : video ? videoPage : soundPage;
                var first = UiNavigation.TabStops(page).FirstOrDefault();
                if (first != null) { first.Focus(); UiNavigation.Consume(e, tabsHost); }
            }
        }

        static void Show(VisualElement element, bool value) => element.style.display = value ? DisplayStyle.Flex : DisplayStyle.None;

        void Value(string name, float value)
        {
            int n = Mathf.RoundToInt(value);
            sliders[name].SetValueWithoutNotify(n);
            percentages[name].text = n + "%";
            UpdateSliderFill(name, n);
        }

        void ChoiceValue(string name, int index)
        {
            var c = choices[name].choices;
            if (c == null || c.Count == 0) return;
            choices[name].SetValueWithoutNotify(c[Mathf.Clamp(index, 0, c.Count - 1)]);
        }

        public void Refresh()
        {
            updating = true;
            Show(soundPage, !video && !controls);
            Show(videoPage, video);
            Show(controlsPage, controls);
            soundTab.EnableInClassList("active-tab", !video && !controls);
            videoTab.EnableInClassList("active-tab", video);
            controlsTab.EnableInClassList("active-tab", controls);

            var s = settings.Sound;
            var v = settings.Draft;
            Value("master-volume", s.master * 100);
            Value("music-volume", s.music * 100);
            Value("ambience-volume", s.ambience * 100);
            Value("effects-volume", s.effects * 100);
            mute.SetValueWithoutNotify(s.muted);
            motion.SetValueWithoutNotify(session.reducedMotion);

            Value("mouse-sensitivity", settings.Controls.sensitivity);
            invertY.SetValueWithoutNotify(settings.Controls.invertY);
            Value("camera-shake", settings.Controls.cameraShake);
            hitMarkers.SetValueWithoutNotify(settings.Controls.hitMarkers);
            captions.SetValueWithoutNotify(BarkDirector.CaptionsEnabled);
            benchGuidance.SetValueWithoutNotify(BenchTutor.Enabled);
            conversationCamera.SetValueWithoutNotify(settings.Interface.conversationCamera);
            ChoiceValue("interface-mode", (int)settings.Interface.Mode);
            ChoiceValue("interface-text-size", settings.Interface.largeText ? 1 : 0);
            int scaleIdx = Array.IndexOf(InterfaceOptions.ScaleValues, InterfaceOptions.SanitizeScale(settings.Interface.scale));
            ChoiceValue("interface-scale", scaleIdx < 0 ? 1 : scaleIdx);
            ChoiceValue("minimap-orientation", settings.Interface.minimapHeadingUp ? 1 : 0);
            ChoiceValue("minimap-zoom", settings.Interface.minimapZoom);

            resolutions = settings.Resolutions();
            choices["resolution"].choices = resolutions.Select(r => r.x + " × " + r.y).ToList();
            ChoiceValue("resolution", resolutions.IndexOf(new Vector2Int(v.width, v.height)));
            ChoiceValue("window-mode", v.windowMode);
            ChoiceValue("graphics-preset", v.preset);
            Value("render-scale", v.renderPercent);
            ChoiceValue("shadow-quality", v.shadows);
            ChoiceValue("anti-aliasing", Mathf.Max(0, Array.IndexOf(VideoOptions.AntiAliasingCodes, v.antiAliasing)));
            ChoiceValue("texture-quality", v.textureLimit);
            ChoiceValue("frame-limit", Array.IndexOf(GameSettings.FrameLimits, v.frameLimit));
            post.SetValueWithoutNotify(v.postProcessing);
            vsync.SetValueWithoutNotify(v.vSync);

            foreach (var tv in toggleViews) tv.Refresh();

            bool frameLimitEnabled = !v.vSync;
            choices["frame-limit"].SetEnabled(frameLimitEnabled);
            dropdownViews["frame-limit"].Refresh(frameLimitEnabled);
            vsyncReasonWrap.EnableInClassList("sys-note-wrap--reason", v.vSync);

            resolutionHelp.text = Application.isEditor
                ? "Display changes take effect in the Linux player."
                : v.windowMode == 1
                    ? "Fullscreen fills the desktop; the chosen resolution controls the game image."
                    : "Resolution sets the size of the game window.";

            bool preview = settings.Previewing;
            scroll.SetEnabled(!preview);
            soundTab.SetEnabled(!preview);
            videoTab.SetEnabled(!preview);
            controlsTab.SetEnabled(!preview);
            Show(soundTabLock, preview);
            Show(videoTabLock, preview);
            Show(controlsTabLock, preview);

            Show(actions, video && !preview);
            Show(confirmation, preview);
            Show(statusWrap, !preview);
            applyView.SetEnabledState(settings.HasChanges);
            discardView.SetEnabledState(settings.HasChanges);
            resetVideoView.SetEnabledState(!preview);

            // Status line and RULES 3 icon/tone pairing.
            bool showLockReason = video && !preview && !settings.HasChanges && string.IsNullOrEmpty(settings.VideoMessage);
            bool showMutedInfo = !video && !controls && s.muted;
            statusWrap.EnableInClassList("sys-status-wrap--why", showLockReason);
            statusWrap.EnableInClassList("sys-status-wrap--info", showMutedInfo);
            if (showLockReason)
            {
                statusIcon.Icon = "lock";
                statusIcon.Tone = "amber-text";
                Show(statusIcon, true);
            }
            else if (showMutedInfo)
            {
                statusIcon.Icon = "info";
                statusIcon.Tone = "cyan";
                Show(statusIcon, true);
            }
            else
            {
                Show(statusIcon, false);
            }

            // Reworded muted string (VERIFY-1 item 3, boards/system/SPEC.md §3).
            status.text = controls
                ? "Control changes take effect at once and are saved automatically."
                : video
                    ? settings.HasChanges
                        ? "Unapplied changes · Apply to try them for 15 seconds."
                        : settings.VideoMessage == ""
                            ? "Video settings are up to date."
                            : settings.VideoMessage
                    : s.muted
                        ? "All audio is muted. Switch off Mute all audio to listen."
                        : "Volume changes are heard immediately and saved automatically.";

            if (preview && !wasPreviewing) panel.schedule.Execute(() => keep.Focus());
            if (!preview && wasPreviewing) panel.schedule.Execute(() => videoTab.Focus());
            wasPreviewing = preview;
            updating = false;
            chrome?.Sync();
            RefreshContextHints();
            Tick();
        }

        void RefreshContextHints()
        {
            if (chrome == null || !chrome.Active || session == null || session.State != CityState.Settings) return;
            string kind = CurrentHintKind();
            if (kind == lastHintKind) return;
            lastHintKind = kind;
            chrome.SyncHints(isSettings: true, isCredits: false);
        }

        string CurrentHintKind()
        {
            if (IsDropdownPopupOpen()) return "popup";
            if (focusedControl is SliderInt) return "slider";
            if (focusedControl is Toggle) return "toggle";
            if (focusedControl is DropdownField) return "dropdown";
            return "default";
        }

        void PopulateSettingsHints(VisualElement host)
        {
            switch (CurrentHintKind())
            {
                case "popup":
                    SystemUi.PopulateHints(host,
                        (new[] { "↑", "↓" }, "Choose"),
                        (new[] { "Enter" }, "Confirm"),
                        (new[] { "Esc" }, "Close list"));
                    break;
                case "slider":
                    SystemUi.PopulateHints(host,
                        (new[] { "Tab" }, "Select"),
                        (new[] { "Enter" }, "Confirm"),
                        (new[] { "←", "→" }, "Adjust"),
                        (new[] { "Home", "End" }, "Lowest / highest"));
                    break;
                case "toggle":
                    SystemUi.PopulateHints(host,
                        (new[] { "Tab" }, "Select"),
                        (new[] { "Enter" }, "Toggle"));
                    break;
                case "dropdown":
                    SystemUi.PopulateHints(host,
                        (new[] { "Tab" }, "Select"),
                        (new[] { "Enter" }, "Open list"));
                    break;
                default:
                    SystemUi.PopulateHints(host,
                        (new[] { "Tab" }, "Select"),
                        (new[] { "Enter" }, "Confirm"));
                    break;
            }
        }

        void Tick()
        {
            if (panel == null || settings == null) return;
            if (panel.resolvedStyle.display == DisplayStyle.None)
            {
                lastHintKind = null;
                return;
            }
            if (settings.Previewing)
            {
                int secs = settings.SecondsRemaining;
                countdown.text = "Keep these video settings? Reverting in " + secs + " seconds.";
                float frac = session && session.reducedMotion ? secs / 15f : settings.SecondsRemainingPrecise / 15f;
                previewMeter.Value = Mathf.Clamp01(frac);
            }
            if (!video && !controls)
            {
                track.text = Audio ? Audio.CurrentTrack : "Music unavailable";
            }

            // Detect DropdownField popup open/close to swap chevron, outline, focus bar and bottom hints.
            bool popupOpen = IsDropdownPopupOpen();
            if (popupOpen != popupWasOpen)
            {
                popupWasOpen = popupOpen;
                foreach (var kv in dropdownViews)
                {
                    kv.Value.Open = popupOpen && kv.Value.Field == focusedControl;
                    kv.Value.Refresh(kv.Value.Field.enabledSelf);
                }
                RefreshContextHints();
            }
        }

        public void Dispose()
        {
            ticker?.Pause();
            chrome?.Dispose();
            if (settings != null) settings.Changed -= Refresh;
        }
    }
}
