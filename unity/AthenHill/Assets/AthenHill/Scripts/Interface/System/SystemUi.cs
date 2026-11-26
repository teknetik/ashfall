using System;
using System.Collections.Generic;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// Shared System-screen UI builders and presenters (boards/system/SPEC.md & boards/RULES.md):
    ///   - SystemUi: CutFrame frame chrome, 3 px cyan-bright focus bar, RULES 1.1 KeyCap/hint rows,
    ///     CutFrame toggle switches, CutFrame System buttons, RULES 2.1 pointer-move-to-focus.
    ///   - SystemCreditsParser / SystemCreditsView: presentation parse of THIRD_PARTY_LICENSES.txt (SPEC §8b).
    ///   - SystemModalChrome: attaches System frame chrome, header tab hosting, dynamic hint bar,
    ///     dynamic max-height clamp (for 125% scale / 720p) and Credits view onto #modal / #shade.
    public static class SystemUi
    {
        public static VisualElement AddFocusBar(VisualElement parent)
        {
            var bar = new VisualElement { pickingMode = PickingMode.Ignore };
            bar.AddToClassList("sys-focus-bar");
            parent.Insert(0, bar);
            return bar;
        }

        public static (CutFrame frame, VisualElement edge) AddFrameChrome(VisualElement host, string frameName = "sys-modal-frame")
        {
            var frame = new CutFrame
            {
                name = frameName,
                Cuts = "12 0 12 0",
                LineWeight = AshfallTokens.Line.Regular,
                Tone = "cyan-dim",
                Fill = "bg-panel-deep",
                Marks = false,
                pickingMode = PickingMode.Ignore,
            };
            frame.AddToClassList("sys-frame-bg");
            host.Insert(0, frame);

            var edge = new VisualElement { name = frameName + "-edge", pickingMode = PickingMode.Ignore };
            edge.AddToClassList("sys-edge");
            host.Insert(1, edge);
            return (frame, edge);
        }

        public sealed class SystemButtonView
        {
            public Button Button;
            public CutFrame Frame;
            public AshfallIcon LockIcon;
            public KeyCap KeyCap;
            public Label Label;

            public void SetEnabledState(bool enabled)
            {
                Button.SetEnabled(enabled);
                if (LockIcon != null) LockIcon.style.display = enabled ? DisplayStyle.None : DisplayStyle.Flex;
                if (KeyCap != null) KeyCap.style.display = enabled ? DisplayStyle.Flex : DisplayStyle.None;
            }
        }

        public static SystemButtonView StyleButton(Button button, string labelText, bool primary = false, string keyCapText = null, bool first = false)
        {
            button.text = "";
            button.AddToClassList("sys-btn");
            if (primary) button.AddToClassList("sys-btn--primary");
            if (first) button.AddToClassList("sys-btn--first");

            var frame = new CutFrame
            {
                Cuts = "6 0 6 0",
                LineWeight = AshfallTokens.Line.Regular,
                Tone = primary ? "cyan" : "cyan-dim",
                Fill = primary ? "bg-raised" : "",
                Marks = false,
                pickingMode = PickingMode.Ignore,
            };
            frame.AddToClassList("sys-frame-bg");
            button.Add(frame);
            AddFocusBar(button);

            var lockIcon = new AshfallIcon("lock") { Tone = "white-dim", pickingMode = PickingMode.Ignore };
            lockIcon.AddToClassList("sys-lock");
            lockIcon.style.display = DisplayStyle.None;
            button.Add(lockIcon);

            KeyCap cap = null;
            if (!string.IsNullOrEmpty(keyCapText))
            {
                cap = new KeyCap(keyCapText) { pickingMode = PickingMode.Ignore };
                cap.AddToClassList("sys-keycap");
                cap.AddToClassList("sys-btn-keycap");
                button.Add(cap);
            }

            var label = new Label((labelText ?? "").ToUpperInvariant()) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("sys-btn-label");
            button.Add(label);

            EnablePointerFocus(button);
            return new SystemButtonView { Button = button, Frame = frame, LockIcon = lockIcon, KeyCap = cap, Label = label };
        }

        public sealed class SwitchView
        {
            public VisualElement Root;
            public CutFrame Track;
            public CutFrame Knob;

            public void Update(bool on, bool focused)
            {
                Root.EnableInClassList("sys-sw--on", on);
                Track.Tone = focused ? "cyan" : "cyan-dim";
                Track.Fill = on ? "bg-raised" : "bg-cell";
                Knob.Fill = on ? "cyan-bright" : "grey";
            }
        }

        public static SwitchView BuildSwitch(VisualElement host, bool small = false)
        {
            host.AddToClassList("sys-sw");
            if (small) host.AddToClassList("sys-sw--sm");
            var track = new CutFrame
            {
                Cuts = "4 0 4 0",
                LineWeight = AshfallTokens.Line.Regular,
                Tone = "cyan-dim",
                Fill = "bg-cell",
                Marks = false,
                pickingMode = PickingMode.Ignore,
            };
            track.AddToClassList("sys-frame-bg");
            host.Add(track);

            var knob = new CutFrame
            {
                Cuts = "3 0 3 0",
                LineWeight = 0,
                Tone = "#00000000",
                Fill = "grey",
                Marks = false,
                pickingMode = PickingMode.Ignore,
            };
            knob.AddToClassList("sys-sw-knob");
            host.Add(knob);
            return new SwitchView { Root = host, Track = track, Knob = knob };
        }

        /// RULES 2.1: real pointer movement over a System control moves keyboard focus to it (no separate hover look).
        public static void EnablePointerFocus(VisualElement target, Func<bool> guard = null)
        {
            if (target == null) return;
            target.RegisterCallback<PointerMoveEvent>(e =>
            {
                if (e.deltaPosition.sqrMagnitude < .01f) return;
                if (guard != null && !guard()) return;
                if (target.enabledInHierarchy && target.focusable && target.resolvedStyle.display != DisplayStyle.None &&
                    target.focusController?.focusedElement != target)
                    target.Focus();
            });
        }

        public static KeyCap MakeKeyCap(string text, bool word = false, bool next = false)
        {
            var cap = new KeyCap(text) { pickingMode = PickingMode.Ignore };
            cap.AddToClassList("sys-keycap");
            if (word) cap.AddToClassList("sys-keycap--word");
            if (next) cap.AddToClassList("sys-keycap--next");
            return cap;
        }

        /// Appends a sequence of tokens to container:
        ///   "/" | "+" | "–" -> separator; "Hold" -> leading separator;
        ///   "@mouse-left" | "@mouse-right" | "@mouse-wheel" -> kit mouse icon (20 px, white-dim);
        ///   "$Right mouse" -> word keycap (KEYS reference only);
        ///   anything else -> standard KeyCap (adjacent caps spaced 4 px via sys-keycap--next).
        public static void AppendKeyTokens(VisualElement container, string[] tokens, bool addTrailingGap = false)
        {
            bool prevWasCap = false;
            VisualElement last = null;
            for (int i = 0; i < tokens.Length; i++)
            {
                string t = tokens[i];
                if (t == "/" || t == "+" || t == "–")
                {
                    var sep = new Label(t) { pickingMode = PickingMode.Ignore };
                    sep.AddToClassList("sys-key-sep");
                    container.Add(sep);
                    prevWasCap = false;
                    last = sep;
                }
                else if (t == "Hold")
                {
                    var sep = new Label("Hold") { pickingMode = PickingMode.Ignore };
                    sep.AddToClassList("sys-key-sep");
                    sep.AddToClassList("sys-key-sep--lead");
                    container.Add(sep);
                    prevWasCap = false;
                    last = sep;
                }
                else if (t.StartsWith("@", StringComparison.Ordinal))
                {
                    var icon = new AshfallIcon(t.Substring(1)) { Tone = "white-dim", pickingMode = PickingMode.Ignore };
                    icon.AddToClassList("sys-mouse-icon");
                    if (prevWasCap) icon.AddToClassList("sys-keycap--next");
                    container.Add(icon);
                    prevWasCap = true;
                    last = icon;
                }
                else if (t.StartsWith("$", StringComparison.Ordinal))
                {
                    var cap = MakeKeyCap(t.Substring(1), word: true, next: prevWasCap);
                    container.Add(cap);
                    prevWasCap = true;
                    last = cap;
                }
                else
                {
                    var cap = MakeKeyCap(t, word: false, next: prevWasCap);
                    container.Add(cap);
                    prevWasCap = true;
                    last = cap;
                }
            }
            if (addTrailingGap && last != null) last.AddToClassList("sys-hint-gap");
        }

        public static VisualElement BuildHintItem(string[] tokens, string word)
        {
            var hint = new VisualElement { pickingMode = PickingMode.Ignore };
            hint.AddToClassList("sys-hint");
            if (tokens != null && tokens.Length > 0) AppendKeyTokens(hint, tokens, addTrailingGap: !string.IsNullOrEmpty(word));
            if (!string.IsNullOrEmpty(word))
            {
                var label = new Label(word) { pickingMode = PickingMode.Ignore };
                label.AddToClassList("sys-hint-word");
                hint.Add(label);
            }
            return hint;
        }

        public static void PopulateHints(VisualElement host, params (string[] tokens, string word)[] items)
        {
            host.Clear();
            foreach (var item in items) host.Add(BuildHintItem(item.tokens, item.word));
        }

        public static VisualElement BuildKeyReferenceRow(string what, bool wide, params string[] tokens)
        {
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.AddToClassList("sys-key-row");
            if (wide) row.AddToClassList("sys-key-row--wide");
            var caps = new VisualElement { pickingMode = PickingMode.Ignore };
            caps.AddToClassList("sys-key-caps");
            AppendKeyTokens(caps, tokens);
            var label = new Label(what) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("sys-key-what");
            row.Add(caps);
            row.Add(label);
            return row;
        }
    }

    public enum CreditsBlockKind { H1, H2, Paragraph, ListItem }

    public readonly struct CreditsBlock
    {
        public readonly CreditsBlockKind Kind;
        public readonly string Text;
        public readonly string Url;
        public CreditsBlock(CreditsBlockKind kind, string text, string url = null) { Kind = kind; Text = text; Url = url; }
    }

    /// Presentation parser for THIRD_PARTY_LICENSES.txt (boards/system/SPEC.md §8b).
    /// Pure C#, tested in Edit Mode. Strips ** and backticks, splits [label](url) so the URL renders in grey.
    public static class SystemCreditsParser
    {
        static readonly Regex LinkRx = new Regex(@"\[([^\]]+)\]\((https?://[^)\s]+)\)", RegexOptions.Compiled);
        static readonly Regex BareUrlRx = new Regex(@"(https?://[^\s)]+)", RegexOptions.Compiled);

        public static List<CreditsBlock> Parse(string raw)
        {
            var result = new List<CreditsBlock>();
            if (string.IsNullOrWhiteSpace(raw))
            {
                result.Add(new CreditsBlock(CreditsBlockKind.Paragraph, "Credits unavailable."));
                return result;
            }
            var lines = raw.Replace("\r\n", "\n").Replace('\r', '\n').Split('\n');
            var para = new StringBuilder();
            void FlushPara()
            {
                if (para.Length == 0) return;
                var (text, url) = CleanInline(para.ToString().Trim());
                if (!string.IsNullOrEmpty(text)) result.Add(new CreditsBlock(CreditsBlockKind.Paragraph, text, url));
                para.Clear();
            }

            foreach (var rawLine in lines)
            {
                string line = rawLine.Trim();
                if (string.IsNullOrEmpty(line)) { FlushPara(); continue; }
                if (line.StartsWith("## ", StringComparison.Ordinal))
                {
                    FlushPara();
                    var (t, _) = CleanInline(line.Substring(3).Trim());
                    result.Add(new CreditsBlock(CreditsBlockKind.H2, t.ToUpperInvariant()));
                }
                else if (line.StartsWith("# ", StringComparison.Ordinal))
                {
                    FlushPara();
                    var (t, _) = CleanInline(line.Substring(2).Trim());
                    result.Add(new CreditsBlock(CreditsBlockKind.H1, t.ToUpperInvariant()));
                }
                else if (line.StartsWith("- ", StringComparison.Ordinal) || line.StartsWith("* ", StringComparison.Ordinal))
                {
                    FlushPara();
                    var (t, url) = CleanInline(line.Substring(2).Trim());
                    result.Add(new CreditsBlock(CreditsBlockKind.ListItem, "• " + t, url));
                }
                else
                {
                    if (para.Length > 0) para.Append(' ');
                    para.Append(line);
                }
            }
            FlushPara();
            if (result.Count == 0) result.Add(new CreditsBlock(CreditsBlockKind.Paragraph, "Credits unavailable."));
            return result;
        }

        static (string text, string url) CleanInline(string s)
        {
            string url = null;
            s = LinkRx.Replace(s, m =>
            {
                if (url == null) url = m.Groups[2].Value;
                return m.Groups[1].Value;
            });
            s = s.Replace("**", "").Replace("`", "");
            if (url == null)
            {
                var m = BareUrlRx.Match(s);
                if (m.Success && s.Length > m.Value.Length + 4)
                {
                    url = m.Value.TrimEnd('.', ',', ';');
                }
            }
            return (s.Trim(), url);
        }
    }

    /// Enhances #modal / #shade / #text-panel when Settings or Credits is active in the live HUD document.
    /// Safe no-op when SettingsPanel is constructed on a detached VisualElement in Edit Mode tests.
    internal sealed class SystemModalChrome : IDisposable
    {
        readonly GameSession session;
        readonly VisualElement settingsPanel, settingsTabs, modal, shade, root, heading, textPanel;
        readonly Label modalTitle, panelText;
        readonly Button closeButton;
        readonly CutFrame modalFrame;
        readonly VisualElement modalEdge, headSep, headSpacer, ownHints, creditsBody;
        readonly Action<VisualElement> populateSettingsHints;
        bool tabsInHeader, ownsSysSettings, ownsSysCredits, ownsSysScreen, closeAugmented;
        string lastCreditsRaw;
        VisualElement closeFocusBar;
        KeyCap closeKey;
        Label closeWord;

        public SystemModalChrome(VisualElement settingsPanel, VisualElement settingsTabs, GameSession session, Action<VisualElement> populateSettingsHints)
        {
            this.settingsPanel = settingsPanel;
            this.settingsTabs = settingsTabs;
            this.session = session;
            this.populateSettingsHints = populateSettingsHints;

            modal = settingsPanel?.parent;
            if (modal == null || modal.name != "modal") return;
            shade = modal.parent;
            if (shade == null || shade.name != "shade") return;
            root = shade.parent;
            heading = modal.Q(className: "modal-heading");
            modalTitle = modal.Q<Label>("modal-title");
            closeButton = modal.Q<Button>("close");
            textPanel = modal.Q("text-panel");
            panelText = modal.Q<Label>("panel-text");

            (modalFrame, modalEdge) = SystemUi.AddFrameChrome(modal, "sys-modal-frame");
            modalFrame.style.display = DisplayStyle.None;
            modalEdge.style.display = DisplayStyle.None;

            headSep = new VisualElement { name = "sys-head-sep", pickingMode = PickingMode.Ignore };
            headSep.AddToClassList("sys-head-sep");
            headSep.style.display = DisplayStyle.None;
            headSpacer = new VisualElement { name = "sys-head-spacer", pickingMode = PickingMode.Ignore };
            headSpacer.AddToClassList("sys-head-spacer");
            headSpacer.style.display = DisplayStyle.None;

            // Bottom hint row owned as fallback when CityHud's sys-hints isn't present yet; if hud-talk creates
            // sys-hints, we populate that one directly instead of showing two.
            ownHints = new VisualElement { name = "sys-screen-hints", pickingMode = PickingMode.Ignore };
            ownHints.AddToClassList("sys-hints");
            ownHints.style.display = DisplayStyle.None;
            shade.Add(ownHints);

            if (textPanel != null)
            {
                creditsBody = new VisualElement { name = "sys-credits-body", pickingMode = PickingMode.Ignore };
                creditsBody.AddToClassList("sys-credits-body");
                creditsBody.style.display = DisplayStyle.None;
                textPanel.Add(creditsBody);
            }

            if (closeButton != null)
                SystemUi.EnablePointerFocus(closeButton, () => session && (session.State == CityState.Settings || session.State == CityState.Credits));

            root?.RegisterCallback<GeometryChangedEvent>(OnRootResized);
            if (session != null) session.Changed += Sync;
        }

        public bool Active => modal != null && shade != null;

        void OnRootResized(GeometryChangedEvent _) => ClampFrameHeight();

        public void Sync()
        {
            if (!Active || session == null) return;
            bool isSettings = session.State == CityState.Settings;
            bool isCredits = session.State == CityState.Credits;
            bool isFramed = isSettings || isCredits;

            // Keep #shade classes consistent whether or not hud-talk's CityHud pass has already toggled them.
            if (isSettings) { shade.AddToClassList("sys-settings"); shade.AddToClassList("sys-screen"); ownsSysSettings = ownsSysScreen = true; }
            else if (ownsSysSettings) { shade.RemoveFromClassList("sys-settings"); ownsSysSettings = false; }

            if (isCredits) { shade.AddToClassList("sys-credits"); shade.AddToClassList("sys-screen"); ownsSysCredits = ownsSysScreen = true; }
            else if (ownsSysCredits) { shade.RemoveFromClassList("sys-credits"); ownsSysCredits = false; }

            if (!isFramed && ownsSysScreen && !shade.ClassListContains("sys-paused"))
            {
                shade.RemoveFromClassList("sys-screen");
                ownsSysScreen = false;
            }

            shade.EnableInClassList("sys-reduced-motion", session.reducedMotion);

            modalFrame.style.display = isFramed ? DisplayStyle.Flex : DisplayStyle.None;
            modalEdge.style.display = isFramed ? DisplayStyle.Flex : DisplayStyle.None;

            // Uppercase framed System titles (SPEC §3 & §8b, RULES 7).
            if (modalTitle != null)
            {
                if (isSettings) modalTitle.text = "SETTINGS";
                else if (isCredits) modalTitle.text = "CREDITS AND LICENCES";
            }

            // Host #settings-tabs inside .modal-heading while Settings is open so the header matches boards 05-14.
            if (heading != null && settingsTabs != null && closeButton != null)
            {
                if (isSettings && !tabsInHeader)
                {
                    int closeIdx = heading.IndexOf(closeButton);
                    if (closeIdx >= 0)
                    {
                        headSep.style.display = DisplayStyle.Flex;
                        headSpacer.style.display = DisplayStyle.Flex;
                        heading.Insert(closeIdx, headSep);
                        heading.Insert(closeIdx + 1, settingsTabs);
                        heading.Insert(closeIdx + 2, headSpacer);
                        tabsInHeader = true;
                    }
                }
                else if (!isSettings && tabsInHeader)
                {
                    headSep.RemoveFromHierarchy();
                    headSpacer.RemoveFromHierarchy();
                    headSep.style.display = DisplayStyle.None;
                    headSpacer.style.display = DisplayStyle.None;
                    settingsPanel.Insert(0, settingsTabs);
                    tabsInHeader = false;
                }
            }

            SyncCloseHint(isSettings, isCredits);
            SyncCredits(isCredits);
            SyncHints(isSettings, isCredits);
            ClampFrameHeight();
        }

        void SyncCloseHint(bool isSettings, bool isCredits)
        {
            if (closeButton == null) return;
            bool framed = isSettings || isCredits;
            // If hud-talk's CityHud already populated #close-key / #close-word, respect it and do not duplicate.
            bool hudTalkOwnsClose = closeButton.Q("close-key") != null && !closeAugmented;
            if (hudTalkOwnsClose) return;

            if (framed)
            {
                if (!closeAugmented)
                {
                    closeFocusBar = SystemUi.AddFocusBar(closeButton);
                    closeKey = SystemUi.MakeKeyCap("Esc");
                    closeKey.name = "close-key";
                    closeWord = new Label("Back") { name = "close-word", pickingMode = PickingMode.Ignore };
                    closeButton.Add(closeKey);
                    closeButton.Add(closeWord);
                    closeAugmented = true;
                }
                closeButton.AddToClassList("sys-hint--close");
                closeButton.text = "";
                closeFocusBar.style.display = DisplayStyle.Flex;
                closeKey.style.display = DisplayStyle.Flex;
                closeWord.style.display = DisplayStyle.Flex;
                closeWord.text = isCredits ? "Close" : (session.Settings && session.Settings.Previewing ? "Revert" : "Back");
            }
            else if (closeAugmented)
            {
                closeButton.RemoveFromClassList("sys-hint--close");
                closeFocusBar.style.display = DisplayStyle.None;
                closeKey.style.display = DisplayStyle.None;
                closeWord.style.display = DisplayStyle.None;
            }
        }

        void SyncCredits(bool isCredits)
        {
            if (creditsBody == null || panelText == null) return;
            if (!isCredits)
            {
                creditsBody.style.display = DisplayStyle.None;
                panelText.style.display = StyleKeyword.Null;
                return;
            }
            string raw = panelText.text ?? "";
            panelText.style.display = DisplayStyle.None;
            creditsBody.style.display = DisplayStyle.Flex;
            if (raw == lastCreditsRaw && creditsBody.childCount > 0) return;
            lastCreditsRaw = raw;
            creditsBody.Clear();
            foreach (var block in SystemCreditsParser.Parse(raw))
            {
                var label = new Label(block.Text) { pickingMode = PickingMode.Ignore };
                switch (block.Kind)
                {
                    case CreditsBlockKind.H1: label.AddToClassList("sys-cr-h1"); break;
                    case CreditsBlockKind.H2: label.AddToClassList("sys-cr-h2"); break;
                    case CreditsBlockKind.ListItem: label.AddToClassList("sys-cr-li"); break;
                    default: label.AddToClassList("sys-cr-p"); break;
                }
                creditsBody.Add(label);
                if (!string.IsNullOrEmpty(block.Url))
                {
                    var url = new Label(block.Url) { pickingMode = PickingMode.Ignore };
                    url.AddToClassList("sys-cr-url");
                    creditsBody.Add(url);
                }
            }
        }

        public void SyncHints(bool isSettings, bool isCredits)
        {
            if (!Active) return;
            // Always use ownHints attached directly to #shade (full-screen inset 0) for Settings & Credits so bottom: 48px
            // aligns pixel-for-pixel with #startup-hints regardless of the content-hugging #modal frame height.
            if (!isSettings && !isCredits) { ownHints.style.display = DisplayStyle.None; return; }
            ownHints.style.display = DisplayStyle.Flex;

            if (isSettings) populateSettingsHints?.Invoke(ownHints);
            else if (isCredits)
            {
                SystemUi.PopulateHints(ownHints,
                    (new[] { "@mouse-wheel" }, "Scroll"),
                    (new[] { "Enter" }, "Confirm"));
            }
        }

        /// SPEC §4.1 item 4: keep Settings / Credits frame inside the panel height at 125% Interface Scale and 720p.
        public void ClampFrameHeight()
        {
            if (!Active || session == null) return;
            bool isFramed = session.State == CityState.Settings || session.State == CityState.Credits;
            if (!isFramed) { modal.style.maxHeight = StyleKeyword.Null; return; }
            float rootH = root != null ? root.resolvedStyle.height : 1080f;
            if (float.IsNaN(rootH) || rootH < 200f) rootH = 1080f;
            bool large = root != null && (root.ClassListContains("af-larger-text") || root.ClassListContains("lattice-large-text") || root.ClassListContains("small-window"));
            float reserveBottom = large ? 100f : 94f;
            float maxH = Mathf.Min(776f, Mathf.Max(320f, rootH - 120f - reserveBottom));
            modal.style.maxHeight = maxH;
        }

        public void Dispose()
        {
            if (session != null) session.Changed -= Sync;
            root?.UnregisterCallback<GeometryChangedEvent>(OnRootResized);
        }
    }
}
