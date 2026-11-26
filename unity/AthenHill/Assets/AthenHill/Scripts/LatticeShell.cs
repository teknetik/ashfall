using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// The Anchor's applications in bar order (ARCHITECTURE 3.5, 24 Nov 2026). Five of them are pages of the one
    /// Inventory state; the other four are states of their own. No CityState was added.
    public enum AnchorApp { Inventory, Equipment, Implants, Stats, Craft, Map, Journal, Diagnostics, Assistant }

    /// Drop priority of a footer key hint (boards/RULES.md rule 1.3): lower values survive longer.
    /// Drop order: Nav (E) -> Confirm (D) -> ScreenKey (C) -> Action (B); Close (A) never drops.
    public enum AnchorHintClass { Close = 0, Action = 1, ScreenKey = 2, Confirm = 3, Nav = 4 }

    /// One visual element in a key hint's key run: a single KeyCap, a mouse glyph, or a separator ("/", "+", "–").
    public readonly struct AnchorHintToken
    {
        public readonly string value;
        public readonly bool isMouse;
        public readonly bool isSeparator;
        public AnchorHintToken(string value, bool isMouse = false, bool isSeparator = false)
        {
            this.value = value ?? "";
            this.isMouse = isMouse;
            this.isSeparator = isSeparator;
        }
        public static AnchorHintToken Key(string k) => new AnchorHintToken(k);
        public static AnchorHintToken Mouse(string icon) => new AnchorHintToken(icon, isMouse: true);
        public static AnchorHintToken Sep(string s) => new AnchorHintToken(s, isSeparator: true);
    }

    /// One key hint in the Anchor footer: key caps (one key per cap, RULES 1.1), optional mouse glyph, and what they do.
    public readonly struct AnchorHint
    {
        public readonly string[] keys;
        public readonly string label;
        /// An icons.json mouse glyph ("mouse-left", "mouse-right", "mouse-wheel") instead of, or before, the keys.
        public readonly string mouse;
        public readonly AnchorHintClass priority;
        public readonly AnchorHintToken[] tokens;
        public AnchorHint(string[] keys, string label, string mouse = null, AnchorHintClass priority = AnchorHintClass.Action, AnchorHintToken[] tokens = null)
        {
            this.label = label ?? "";
            this.priority = priority;
            if (tokens != null && tokens.Length > 0)
            {
                this.tokens = tokens;
                var ks = new List<string>();
                string firstMouse = mouse;
                foreach (var t in tokens)
                {
                    if (t.isMouse) { if (firstMouse == null) firstMouse = t.value; }
                    else if (!t.isSeparator && t.value.Length > 0) ks.Add(t.value);
                }
                this.keys = ks.ToArray();
                this.mouse = firstMouse;
            }
            else
            {
                var expanded = new List<AnchorHintToken>();
                if (!string.IsNullOrEmpty(mouse)) expanded.Add(AnchorHintToken.Mouse(mouse));
                if (keys != null) ExpandRawKeys(keys, expanded);
                this.tokens = expanded.ToArray();
                var ks = new List<string>();
                foreach (var t in expanded) if (!t.isMouse && !t.isSeparator && t.value.Length > 0) ks.Add(t.value);
                this.keys = ks.ToArray();
                this.mouse = mouse;
            }
        }
        static void ExpandRawKeys(string[] rawKeys, List<AnchorHintToken> into)
        {
            for (int i = 0; i < rawKeys.Length; i++)
            {
                var raw = (rawKeys[i] ?? "").Trim();
                if (raw.Length == 0) continue;
                // Chord modifier followed by another key gets a "+" separator (RULES 1.1: Ctrl + ← →, Alt + ← →).
                if ((raw == "Ctrl" || raw == "Alt" || raw == "Shift") && i + 1 < rawKeys.Length)
                {
                    into.Add(AnchorHintToken.Key(raw));
                    into.Add(AnchorHintToken.Sep("+"));
                    continue;
                }
                ExpandPiece(raw, into);
            }
        }
        internal static void ExpandPiece(string p, List<AnchorHintToken> into)
        {
            p = (p ?? "").Trim();
            if (p.Length == 0) return;
            if (string.Equals(p, "Drag", StringComparison.OrdinalIgnoreCase)) { into.Add(AnchorHintToken.Mouse("mouse-left")); return; }
            if (string.Equals(p, "Wheel", StringComparison.OrdinalIgnoreCase)) { into.Add(AnchorHintToken.Mouse("mouse-wheel")); return; }
            if (string.Equals(p, "arrows", StringComparison.OrdinalIgnoreCase)) { into.Add(AnchorHintToken.Key("←")); into.Add(AnchorHintToken.Key("→")); return; }
            if (p == "↑↓" || p == "↑ ↓") { into.Add(AnchorHintToken.Key("↑")); into.Add(AnchorHintToken.Key("↓")); return; }
            if (p == "←→" || p == "← →") { into.Add(AnchorHintToken.Key("←")); into.Add(AnchorHintToken.Key("→")); return; }
            if (p == "+−" || p == "+ −" || p == "+-" || p == "+ -") { into.Add(AnchorHintToken.Key("+")); into.Add(AnchorHintToken.Key("−")); return; }
            // Ranges like "3–0" or "1–0": separate caps joined by en-dash (RULES 1.1).
            int dash = p.IndexOf('–');
            if (dash > 0 && dash < p.Length - 1)
            {
                into.Add(AnchorHintToken.Key(p.Substring(0, dash).Trim()));
                into.Add(AnchorHintToken.Sep("–"));
                into.Add(AnchorHintToken.Key(p.Substring(dash + 1).Trim()));
                return;
            }
            var m = Regex.Match(p, @"^(Alt|Ctrl|Shift)\s+(.+)$");
            if (m.Success)
            {
                into.Add(AnchorHintToken.Key(m.Groups[1].Value));
                into.Add(AnchorHintToken.Sep("+"));
                ExpandPiece(m.Groups[2].Value, into);
                return;
            }
            into.Add(AnchorHintToken.Key(p));
        }
        public static AnchorHint Keys(string label, params string[] keys) => new AnchorHint(keys, label, priority: AnchorApps.ClassifyHint(keys, label, null));
        public static AnchorHint Keys(string label, AnchorHintClass priority, params string[] keys) => new AnchorHint(keys, label, priority: priority);
        public static AnchorHint Mouse(string mouse, string label, AnchorHintClass priority = AnchorHintClass.Action) => new AnchorHint(null, label, mouse, priority);
        public override string ToString() => (mouse != null ? "[" + mouse + "] " : "") + string.Join(" ", keys) + " " + label;
    }

    /// The application bar as data: which state and pack page each entry opens, its element name, label, icon and key,
    /// and the order Ctrl+Left / Ctrl+Right walk. Pure (tests: AnchorShellTests).
    public static class AnchorApps
    {
        public static readonly AnchorApp[] Bar =
        {
            AnchorApp.Inventory, AnchorApp.Equipment, AnchorApp.Implants, AnchorApp.Stats, AnchorApp.Craft,
            AnchorApp.Map, AnchorApp.Journal, AnchorApp.Diagnostics, AnchorApp.Assistant
        };

        public static CityState StateOf(AnchorApp app)
        {
            switch (app)
            {
                case AnchorApp.Map: return CityState.Map;
                case AnchorApp.Journal: return CityState.Journal;
                case AnchorApp.Diagnostics: return CityState.Lattice;
                case AnchorApp.Assistant: return CityState.Slate;
                default: return CityState.Inventory;
            }
        }

        /// The pack page an Inventory-state entry shows (Items for the other entries).
        public static PackPanel.Page PageOf(AnchorApp app)
        {
            switch (app)
            {
                case AnchorApp.Equipment: return PackPanel.Page.Equipment;
                case AnchorApp.Implants: return PackPanel.Page.Implants;
                case AnchorApp.Stats: return PackPanel.Page.Stats;
                case AnchorApp.Craft: return PackPanel.Page.Schematics;
                default: return PackPanel.Page.Items;
            }
        }

        public static bool IsPackPage(AnchorApp app) => StateOf(app) == CityState.Inventory;

        /// The entry that shows a state (and, for Inventory, a pack page).
        public static AnchorApp FromState(CityState state, PackPanel.Page page)
        {
            switch (state)
            {
                case CityState.Map: return AnchorApp.Map;
                case CityState.Journal: return AnchorApp.Journal;
                case CityState.Lattice: return AnchorApp.Diagnostics;
                case CityState.Slate: return AnchorApp.Assistant;
            }
            switch (page)
            {
                case PackPanel.Page.Equipment: return AnchorApp.Equipment;
                case PackPanel.Page.Implants: return AnchorApp.Implants;
                case PackPanel.Page.Stats: return AnchorApp.Stats;
                case PackPanel.Page.Schematics: return AnchorApp.Craft;
                default: return AnchorApp.Inventory;
            }
        }

        /// Element ids keep the names tools already use: the device home is still lattice-app-lattice and the assistant
        /// lattice-app-slate; the four new entries follow the same pattern.
        public static string Id(AnchorApp app)
        {
            switch (app)
            {
                case AnchorApp.Diagnostics: return "lattice";
                case AnchorApp.Assistant: return "slate";
                default: return app.ToString().ToLowerInvariant();
            }
        }
        public static string ElementName(AnchorApp app) => "lattice-app-" + Id(app);

        public static bool TryParse(string elementName, out AnchorApp app)
        {
            foreach (var a in Bar)
                if (ElementName(a) == elementName) { app = a; return true; }
            app = AnchorApp.Inventory;
            return false;
        }

        /// Player-facing name (ARCHITECTURE 1.1: the home application is Diagnostics, the wrist unit the Anchor).
        public static string Label(AnchorApp app) => app.ToString();

        /// icons.json glyph for the bar.
        public static string Icon(AnchorApp app)
        {
            switch (app)
            {
                case AnchorApp.Inventory: return "inventory";
                case AnchorApp.Equipment: return "equipment";
                case AnchorApp.Implants: return "implants";
                case AnchorApp.Stats: return "stats";
                case AnchorApp.Craft: return "craft";
                case AnchorApp.Map: return "map";
                case AnchorApp.Journal: return "journal";
                case AnchorApp.Diagnostics: return "diagnostics";
                default: return "assistant";
            }
        }

        /// The key that opens (and closes) the entry's state, or null (the four pack pages other than Inventory have
        /// none of their own).
        public static string Key(AnchorApp app)
        {
            switch (app)
            {
                case AnchorApp.Inventory: return "Tab";
                case AnchorApp.Map: return "M";
                case AnchorApp.Journal: return "J";
                case AnchorApp.Diagnostics: return "F1";
                case AnchorApp.Assistant: return "L";
                default: return null;
            }
        }

        /// The key that toggles a state closed: every pack page closes with Tab.
        public static string CloseKey(CityState state) => Key(FromState(state, PackPanel.Page.Items));

        /// The entry step places along the bar from app (wraps both ways).
        public static AnchorApp Step(AnchorApp from, int step)
        {
            int i = Array.IndexOf(Bar, from);
            if (i < 0) i = 0;
            int n = Bar.Length;
            return Bar[((i + step) % n + n) % n];
        }

        /// The next entry in that direction that usable accepts (Ctrl+Left / Ctrl+Right and the bar's own arrows skip
        /// greyed-out entries); from itself when none is.
        public static AnchorApp Step(AnchorApp from, int step, Func<AnchorApp, bool> usable)
        {
            int dir = step < 0 ? -1 : 1;
            var next = from;
            for (int i = 0; i < Bar.Length; i++)
            {
                next = Step(next, dir);
                if (usable == null || usable(next)) return next;
            }
            return from;
        }

        static readonly Regex Items = new Regex(@"\s{3,}|\n");

        /// The key hints of a footer line written as "keys · what     keys · what" (the form CityHud and the panels use,
        /// for example "↑↓ · Mission     T · Track     J / Esc · Close"). Follows boards/RULES.md 1.1 & 1.3: one key per
        /// cap ([↑] [↓], [←] [→], [+] [−]), mouse glyphs for Drag/Wheel, "/" between alternatives, "+" in chords, and
        /// class-based drop priority (Nav -> Confirm -> ScreenKey -> Action -> Close).
        public static List<AnchorHint> ParseHints(string footer)
        {
            var list = new List<AnchorHint>();
            if (string.IsNullOrWhiteSpace(footer)) return list;
            foreach (var raw in Items.Split(footer.Trim()))
            {
                var part = raw.Trim();
                if (part.Length == 0) continue;
                int dot = part.IndexOf(" · ", StringComparison.Ordinal);
                if (dot < 0) { list.Add(new AnchorHint(null, part, priority: AnchorHintClass.Confirm)); continue; }
                string keySpec = part.Substring(0, dot);
                string label = part.Substring(dot + 3).Trim();
                var tokens = SplitTokens(keySpec);
                var hint = new AnchorHint(null, label, tokens: tokens, priority: ClassifyHint(null, label, tokens));
                list.Add(hint);
            }
            return list;
        }

        static AnchorHintToken[] SplitTokens(string keys)
        {
            var tokens = new List<AnchorHintToken>();
            var alts = keys.Split(new[] { " / " }, StringSplitOptions.RemoveEmptyEntries);
            for (int a = 0; a < alts.Length; a++)
            {
                if (a > 0) tokens.Add(AnchorHintToken.Sep("/"));
                var chords = alts[a].Split(new[] { " + " }, StringSplitOptions.RemoveEmptyEntries);
                for (int c = 0; c < chords.Length; c++)
                {
                    if (c > 0) tokens.Add(AnchorHintToken.Sep("+"));
                    AnchorHint.ExpandPiece(chords[c], tokens);
                }
            }
            return tokens.ToArray();
        }

        /// Drop priority for boards/RULES.md 1.3: Nav (E) drops first, then Confirm (D), ScreenKey (C), Action (B); Close (A) never drops.
        public static AnchorHintClass ClassifyHint(string[] rawKeys, string label, AnchorHintToken[] tokens)
        {
            string l = (label ?? "").Trim();
            if (l.IndexOf("close", StringComparison.OrdinalIgnoreCase) >= 0) return AnchorHintClass.Close;
            if (string.Equals(l, "Mission", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Move", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Browse", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Tools", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Slot", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Pack", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Actions", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Back", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Into", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Leave", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Application", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Switch app", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Back / forward", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Next field", StringComparison.OrdinalIgnoreCase))
                return AnchorHintClass.Nav;
            if (string.Equals(l, "Select", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Open", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "You", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Tracked", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "To the pack", StringComparison.OrdinalIgnoreCase) ||
                l.StartsWith("Made at ", StringComparison.OrdinalIgnoreCase))
                return AnchorHintClass.Confirm;
            if (string.Equals(l, "Track", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Pin", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Take all", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Scroll", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Hotbar", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Move to", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Lock", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(l, "Unlock", StringComparison.OrdinalIgnoreCase))
                return AnchorHintClass.ScreenKey;
            return AnchorHintClass.Action;
        }

        /// Whether a hint closes the application (the footer always ends with its own Close hint).
        public static bool IsCloseHint(AnchorHint hint) => hint.priority == AnchorHintClass.Close || hint.label.IndexOf("close", StringComparison.OrdinalIgnoreCase) >= 0;
    }

    /// The Anchor mark: the A of the wordmark (design/vector/wordmark.json) with its accent triangle, drawn upright for
    /// the workspace header. The device wears it inverted (ARCHITECTURE 3.3); that is the device model's business.
    public sealed class AnchorMark : AshfallDrawn
    {
        const float Width = 57.52f, Height = 36f;
        const string Letter = "M 0 36 L 23.76 0 L 33.76 0 L 57.52 36 L 46.52 36 L 28.76 9.09 L 11 36 Z";
        const string Accent = "M 28.76 22.2 L 34.3 30.6 L 23.22 30.6 Z";
        static VectorPath letter, accent;

        public AnchorMark() : base("anchor-mark") { }
        protected override Color DefaultTone => AshfallTokens.Palette.CyanBright;

        protected override void Paint(Painter2D p, Rect r)
        {
            if (letter == null) letter = VectorPath.Parse(Letter);
            if (accent == null) accent = VectorPath.Parse(Accent);
            float scale = Mathf.Min(r.width / Width, r.height / Height);
            var offset = new Vector2(r.x + (r.width - Width * scale) * .5f, r.y + (r.height - Height * scale) * .5f);
            letter.Fill(p, offset, scale, ToneColour);
            accent.Fill(p, offset, scale, AshfallTokens.Palette.Amber);
        }
    }

    /// The first start (CityState.LatticeBoot; apps boards SPEC 4, 25 Nov 2026; owner: the applications task): the
    /// Lattice coming online, drawn in the ocular language over the scene: no plate, lettering and marks with the dark
    /// halo, a local scrim behind the log and a vignette (stretched textures made here, their alphas authored for the
    /// HUD's linear blending). Right of centre, so in third person at the spawn nothing covers the colonist. Built on the
    /// HUD root as lattice-boot-overlay (native check phase "boot"); its first child keeps the whole log as one text
    /// for tools (hidden). Every label is styled inline: LatticeShell.uss still styles "#lattice-boot-overlay Label".
    public sealed class LatticeBootView
    {
        static readonly (string icon, string iconTone, string textTone)[] Look = {
            ("eye", "mint", "white"), ("warning", "amber", "amber-text"), ("signal-1", "amber", "amber-text"),
            ("check", "mint", "white"), ("link", "cyan", "cyan-bright"), ("check", "mint", "mint") };
        public static readonly string[] Modules = { "CARTOGRAPHY · MODULE NOT INSTALLED", "THREAT ANALYSIS · MODULE NOT INSTALLED" };
        // board units at 1920 x 1080, from the screen's centre (960, 540)
        const float RingX = 1166 - 960, RingY = 542 - 540, LogX = 1242 - 960, LogY = 446 - 540, ScrimX = 1430 - 960, ScrimY = 600 - 540, ScrimRX = 440, ScrimRY = 260;
        public readonly VisualElement Root;
        /// The whole log as one text (hidden): tools read the boot from it.
        public readonly Label Log;
        readonly VisualElement vignette, scrim, ring, logBox, moduleBox, skipRow, sweep;
        readonly List<VisualElement> rows = new List<VisualElement>(), moduleRows = new List<VisualElement>();
        readonly List<Label> rowText = new List<Label>(), moduleText = new List<Label>();
        readonly List<AshfallIcon> rowIcons = new List<AshfallIcon>(), moduleIcons = new List<AshfallIcon>();
        readonly KeyCap skipKey;
        readonly Label skipWord;
        readonly float[] shownAt;
        float ringLit = -1, lastElapsed = -1, vignetteFrom = .78f, vignetteTo = .78f, vignetteAt, vignetteShown = -1;
        bool? larger;
        bool allLit;
        Texture2D vignetteTexture;

        public LatticeBootView(VisualElement host, string[] lines)
        {
            Root = new VisualElement { name = "lattice-boot-overlay", pickingMode = PickingMode.Ignore };
            Root.style.position = Position.Absolute;
            Root.style.left = Root.style.top = Root.style.right = Root.style.bottom = 0;
            Root.style.backgroundColor = Color.clear;
            host.Add(Root);
            Log = new Label { name = "lattice-boot-text", pickingMode = PickingMode.Ignore };
            Log.style.display = DisplayStyle.None;
            Root.Add(Log);
            vignette = Layer("lattice-boot-vignette");
            vignette.style.left = vignette.style.top = vignette.style.right = vignette.style.bottom = 0;
            scrim = Layer("lattice-boot-scrim");
            scrim.style.left = Length.Percent(50); scrim.style.top = Length.Percent(50);
            scrim.style.marginLeft = ScrimX - ScrimRX; scrim.style.marginTop = ScrimY - ScrimRY;
            scrim.style.width = ScrimRX * 2; scrim.style.height = ScrimRY * 2;
            scrim.style.backgroundImage = new StyleBackground(Falloff(176, 104, false, r => r < .5f ? Mathf.Lerp(.80f, .76f, r / .5f) : r < .8f ? Mathf.Lerp(.76f, .496f, (r - .5f) / .3f) : r < 1 ? Mathf.Lerp(.496f, 0, (r - .8f) / .2f) : 0));
            scrim.style.unityBackgroundScaleMode = ScaleMode.StretchToFill;
            ring = Layer("lattice-boot-ring");
            ring.style.left = Length.Percent(50); ring.style.top = Length.Percent(50);
            ring.style.marginLeft = RingX - 60; ring.style.marginTop = RingY - 60;
            ring.style.width = ring.style.height = 120;
            ring.generateVisualContent += DrawRing;
            logBox = Layer("lattice-boot-log");
            logBox.style.left = Length.Percent(50); logBox.style.top = Length.Percent(50);
            logBox.style.marginLeft = LogX; logBox.style.width = 660;
            logBox.style.flexDirection = FlexDirection.Column;
            shownAt = new float[lines.Length];
            for (int i = 0; i < lines.Length; i++)
            {
                var look = Look[Mathf.Min(i, Look.Length - 1)];
                var row = Row(logBox);
                var icon = new AshfallIcon(look.icon) { Tone = look.iconTone, Halo = true, pickingMode = PickingMode.Ignore };
                row.Add(icon);
                var text = Plain(row, lines[i], "af-label", look.textTone);
                rows.Add(row); rowIcons.Add(icon); rowText.Add(text);
                row.style.display = DisplayStyle.None;
            }
            sweep = new VisualElement { name = "lattice-boot-sweep", pickingMode = PickingMode.Ignore };
            sweep.style.height = 4; sweep.style.marginLeft = 4; sweep.style.flexShrink = 0;
            sweep.style.backgroundColor = AshfallTokens.Palette.CyanBright;
            sweep.style.borderTopWidth = sweep.style.borderBottomWidth = sweep.style.borderLeftWidth = sweep.style.borderRightWidth = 1;
            sweep.style.borderTopColor = sweep.style.borderBottomColor = sweep.style.borderLeftColor = sweep.style.borderRightColor = new Color(.008f, .031f, .035f, .5f);
            moduleBox = new VisualElement { pickingMode = PickingMode.Ignore };
            moduleBox.style.marginTop = 12; moduleBox.style.flexDirection = FlexDirection.Column;
            logBox.Add(moduleBox);
            foreach (var m in Modules)
            {
                var row = Row(moduleBox);
                var icon = new AshfallIcon("module") { Tone = "white-dim", Halo = true, pickingMode = PickingMode.Ignore };
                row.Add(icon);
                moduleRows.Add(row); moduleIcons.Add(icon); moduleText.Add(Plain(row, m, "af-caption", "white-dim"));
            }
            skipRow = new VisualElement { name = "lattice-boot-skip", pickingMode = PickingMode.Ignore };
            skipRow.style.flexDirection = FlexDirection.Row; skipRow.style.alignItems = Align.Center;
            logBox.Add(skipRow);
            skipKey = new KeyCap("Any key") { Tone = "white-dim", Halo = true };
            skipRow.Add(skipKey);
            skipWord = Plain(skipRow, "Skip", "af-body", "white");
            skipWord.style.marginLeft = 8;
            Sizes(false);
        }

        VisualElement Layer(string name)
        {
            var e = new VisualElement { name = name, pickingMode = PickingMode.Ignore };
            e.style.position = Position.Absolute;
            Root.Add(e);
            return e;
        }
        static VisualElement Row(VisualElement parent)
        {
            var r = new VisualElement { pickingMode = PickingMode.Ignore };
            r.style.flexDirection = FlexDirection.Row; r.style.alignItems = Align.Center; r.style.flexShrink = 0;
            parent.Add(r);
            return r;
        }
        /// Kit lettering on the overlay; inline so LatticeShell.uss's "#lattice-boot-overlay Label" (a green plate) loses.
        static Label Plain(VisualElement parent, string text, string step, string tone)
        {
            var l = new Label(text) { pickingMode = PickingMode.Ignore };
            l.AddToClassList(step);
            l.style.backgroundColor = Color.clear;
            l.style.minWidth = 0;
            l.style.paddingLeft = l.style.paddingRight = l.style.paddingTop = l.style.paddingBottom = 0;
            l.style.marginTop = l.style.marginBottom = 0;
            l.style.whiteSpace = WhiteSpace.NoWrap;
            if (AshfallTokens.Palette.TryGet(tone, out var c)) l.style.color = c;
            parent.Add(l);
            return l;
        }
        /// Rows 34 (42 Larger Text), icons 20 (25), the label step 18 (23); module rows 26 (32), icon 18 (23), caption
        /// 14 (18); the skip row 16 (18) below, its key cap 22 (28) and the word 16 (20).
        void Sizes(bool lt)
        {
            if (larger == lt) return;
            larger = lt;
            float S(string step) => lt ? AshfallTokens.Type.LargerSize(step) : AshfallTokens.Type.Size(step);
            logBox.style.marginTop = LogY - (lt ? 18 : 0);
            for (int i = 0; i < rows.Count; i++)
            {
                rows[i].style.height = lt ? 42 : 34;
                rowIcons[i].style.width = rowIcons[i].style.height = lt ? 25 : 20;
                rowIcons[i].style.marginRight = 12;
                rowText[i].style.fontSize = S("label");
            }
            for (int i = 0; i < moduleRows.Count; i++)
            {
                moduleRows[i].style.height = lt ? 32 : 26;
                moduleIcons[i].style.width = moduleIcons[i].style.height = lt ? 23 : 18;
                moduleIcons[i].style.marginRight = 12;
                moduleText[i].style.fontSize = S("caption");
            }
            skipRow.style.marginTop = lt ? 18 : 16;
            skipKey.style.fontSize = S("caption");
            skipKey.style.minHeight = skipKey.style.minWidth = lt ? 28 : 22;
            skipKey.style.paddingLeft = skipKey.style.paddingRight = 5;
            skipKey.style.paddingTop = skipKey.style.paddingBottom = 0;
            skipKey.style.backgroundColor = Color.clear;
            skipKey.style.color = AshfallTokens.Palette.White;
            skipWord.style.fontSize = S("count");
            sweep.style.width = 30;
        }

        /// Every frame of the first start (LatticeShell.Tick): n lines shown, the module lines once all are, the
        /// motion of SPEC 4.6 (a new line fades in and rises 8 over 200 ms, the sweep grows over 300 ms, a ring block
        /// lights over 140 ms, the vignette eases over 300 ms); under Reduced Motion everything is shown at once.
        public void Show(int n, bool modules, bool reduced, float elapsed)
        {
            Sizes(AshfallKit.LargerText);
            if (lastElapsed < 0 || elapsed < lastElapsed)
            {
                for (int i = 0; i < shownAt.Length; i++) shownAt[i] = -1;
                vignetteFrom = vignetteTo = .78f; vignetteAt = elapsed;
            }
            lastElapsed = elapsed;
            n = Mathf.Clamp(n, 0, rows.Count);
            for (int i = 0; i < rows.Count; i++)
            {
                bool on = i < n;
                if (on && shownAt[i] < 0) { shownAt[i] = elapsed; if (i > 0) { vignetteFrom = VignetteNow(elapsed); vignetteTo = Mathf.Lerp(.78f, .45f, (n - 1) / 5f); vignetteAt = elapsed; } }
                rows[i].style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
                if (!on) continue;
                float a = reduced ? 1 : Mathf.Clamp01((elapsed - shownAt[i]) / AshfallTokens.Motion.NoticeIn.Seconds);
                float e = 1 - (1 - a) * (1 - a);
                rows[i].style.opacity = a;
                rows[i].style.translate = new Translate(0, 8 * (1 - e));
            }
            if (reduced) { vignetteFrom = vignetteTo = .45f; }
            // the sweep after the newest line, until the module lines come
            bool sweepOn = !reduced && !modules && n > 0;
            if (sweepOn && sweep.parent != rows[n - 1]) rows[n - 1].Add(sweep);
            sweep.style.display = sweepOn ? DisplayStyle.Flex : DisplayStyle.None;
            if (sweepOn) sweep.style.width = 30 * Mathf.Clamp01((elapsed - shownAt[n - 1]) / AshfallTokens.Motion.HudWake.Seconds);
            moduleBox.style.display = modules ? DisplayStyle.Flex : DisplayStyle.None;
            // the ring: one block a line
            float lit = n <= 0 ? 0 : reduced ? n : (n - 1) + Mathf.Clamp01((elapsed - shownAt[n - 1]) / AshfallTokens.Motion.Select.Seconds);
            allLit = n >= rows.Count && lit >= rows.Count - .001f;
            if (Mathf.Abs(lit - ringLit) > .001f) { ringLit = lit; ring.MarkDirtyRepaint(); }
            float v = reduced ? .45f : VignetteNow(elapsed);
            if (Mathf.Abs(v - vignetteShown) > .01f) { vignetteShown = v; SetVignette(v); }
        }
        float VignetteNow(float elapsed) => Mathf.Lerp(vignetteFrom, vignetteTo, Mathf.Clamp01((elapsed - vignetteAt) / .3f));

        void DrawRing(MeshGenerationContext ctx)
        {
            var g = ctx.painter2D;
            var c = new Vector2(60, 60);
            var dark = new Color(.008f, .031f, .035f, .55f);
            foreach (var (r, w) in new[] { (54f, 1f), (44f, 2f) })
            {
                g.strokeColor = dark; g.lineWidth = w + 3; g.BeginPath(); g.Arc(c, r, Angle.Degrees(0), Angle.Degrees(360), ArcDirection.Clockwise); g.ClosePath(); g.Stroke();
                g.strokeColor = AshfallTokens.Palette.Cyan; g.lineWidth = w; g.BeginPath(); g.Arc(c, r, Angle.Degrees(0), Angle.Degrees(360), ArcDirection.Clockwise); g.ClosePath(); g.Stroke();
            }
            int total = rows.Count;
            for (int i = 0; i < total; i++)
            {
                float a0 = -90 + i * 360f / total + 4, a1 = -90 + (i + 1) * 360f / total - 4;
                float on = Mathf.Clamp01(Mathf.Max(0, ringLit) - i);
                var lit = allLit ? AshfallTokens.Palette.Mint : AshfallTokens.Palette.Cyan;
                var col = Color.Lerp(AshfallTokens.Palette.CyanFaint, lit, on);
                g.lineCap = LineCap.Butt;
                g.strokeColor = new Color(dark.r, dark.g, dark.b, .5f); g.lineWidth = 10; g.BeginPath(); g.Arc(c, 49, Angle.Degrees(a0), Angle.Degrees(a1), ArcDirection.Clockwise); g.Stroke();
                g.strokeColor = col; g.lineWidth = 7; g.BeginPath(); g.Arc(c, 49, Angle.Degrees(a0), Angle.Degrees(a1), ArcDirection.Clockwise); g.Stroke();
            }
            foreach (var d in new[] { new Vector2(0, -1), new Vector2(1, 0), new Vector2(0, 1), new Vector2(-1, 0) })
            {
                g.strokeColor = new Color(dark.r, dark.g, dark.b, .6f); g.lineWidth = 4; g.BeginPath(); g.MoveTo(c + d * 10); g.LineTo(c + d * 24); g.Stroke();
                g.strokeColor = AshfallTokens.Palette.CyanBright; g.lineWidth = 1.5f; g.BeginPath(); g.MoveTo(c + d * 10); g.LineTo(c + d * 24); g.Stroke();
            }
        }

        /// The vignette at strength s (board alphas): clear to 34 % of the half-diagonal, 0.7 s at 74 %, s at the corners.
        void SetVignette(float s)
        {
            vignetteTexture = Falloff(128, 72, true, r => r < .34f ? 0 : r < .74f ? Mathf.Lerp(0, .7f * s, (r - .34f) / .4f) : Mathf.Lerp(.7f * s, s, Mathf.Clamp01((r - .74f) / .26f)), vignetteTexture);
            vignette.style.backgroundImage = new StyleBackground(vignetteTexture);
            vignette.style.unityBackgroundScaleMode = ScaleMode.StretchToFill;
        }
        /// A falloff of the halo colour, its alpha the board's alpha at r (0 centre, 1 edge or corner) converted for linear
        /// blending (1 - (1 - a)^2.2: the same darkening over bright sand as the sRGB board shows).
        static Texture2D Falloff(int w, int h, bool toCorner, System.Func<float, float> boardAlpha, Texture2D into = null)
        {
            var t = into ? into : new Texture2D(w, h, TextureFormat.RGBA32, false) { name = "Lattice boot falloff", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, hideFlags = HideFlags.HideAndDontSave };
            var px = new Color32[w * h];
            float diag = Mathf.Sqrt(16 * 16 + 9 * 9);
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float u = (x + .5f) / w * 2 - 1, v = (y + .5f) / h * 2 - 1;
                    float r = toCorner ? Mathf.Sqrt(u * u * 256 + v * v * 81) / diag : Mathf.Sqrt(u * u + v * v);
                    float a = Mathf.Clamp01(boardAlpha(r));
                    a = 1 - Mathf.Pow(1 - a, 2.2f);
                    px[y * w + x] = new Color32(2, 8, 9, (byte)Mathf.RoundToInt(a * 255));
                }
            t.SetPixels32(px);
            t.Apply(false, false);
            return t;
        }
    }

    /// The Anchor's operating shell (ARCHITECTURE 3.5): a header (the Anchor mark and the application's name), one
    /// application bar, the application body (the modal's own content) and a footer with credits, carried weight and the
    /// key hints for what is focused. The modal's old title, subtitle and footer are hidden by Interface/Anchor.uss while
    /// an application is open; the modal's own Close button is restyled there as the close box at the top right.
    /// Element names kept: lattice-status (header), lattice-dock (bar), lattice-app-lattice / -inventory / -journal /
    /// -map / -slate; added: lattice-app-equipment / -implants / -stats / -craft, anchor-footer, anchor-hints.
    public sealed class LatticeShell : IDisposable
    {
        public const string StylePath = "Interface/Anchor";
        /// On #modal while a personal application is open: every Interface/Anchor.uss rule hangs under it.
        public const string AppClass = "anchor-app";
        static readonly string[] BootLines = {
            "OPTICAL INTERFACE DETECTED", "NEURAL LINK: DEGRADED", "EXTERNAL PROCESSOR: SEARCHING",
            "LATTICE INTERFACE DETECTED", "LINKING...", "LATTICE ONLINE"
        };
        // The active entry's fill a visible step brighter than the band (concept 1 #235B68; review-2 finding 22).
        const string ActiveFill = "cyan-dim/0.55", NoColour = "#00000000";
        /// The bar class that shows icons only for the inactive entries when a label would not fit whole (FitBar).
        public const string IconBar = "anchor-bar-icons";
        /// The live shell, for Ctrl+Left / Ctrl+Right (GameSession asks the static Adjacent).
        static LatticeShell active;

        readonly GameSession session;
        readonly VisualElement root, modal, rail, dock, footer, hints, closeHint, boot;
        readonly Label telemetry, capacity, bootLog, hudCapacity, appName, credits, carry, barFit;
        readonly KeyCap appKey;
        /// Diagnostics, the home application (CityState.Lattice): its own view (AnchorDiagnosticsView, below).
        readonly AnchorDiagnosticsView diagnostics;
        readonly Dictionary<AnchorApp, Button> entries = new Dictionary<AnchorApp, Button>();
        readonly Dictionary<AnchorApp, CutFrame> entryFrames = new Dictionary<AnchorApp, CutFrame>();
        readonly Dictionary<AnchorApp, Label> entryLabels = new Dictionary<AnchorApp, Label>();
        readonly VisualElement barPrev, barNext;
        readonly List<float> hintWidths = new List<float>();
        readonly List<int> hintPriorities = new List<int>();
        bool[] hintKept = Array.Empty<bool>();
        // The footer's last drawn numbers and the hint inputs: Tick compares these every frame and formats only on a change.
        int shownCredits = int.MinValue;
        float shownCarry = float.NaN, shownCapacity = float.NaN, nextCarryRead;
        bool carryDirty = true, footerBound, hintsValid;
        CharacterModel boundCharacter;
        CityState hintState;
        VisualElement hintFocus;
        PackPanel.HintKey hintPack;
        string hintFooter;
        readonly Action<string> inspect;
        readonly CityTimeOfDay clock;
        LatticeModel device;
        PackPanel pack;
        JournalPanel journalPanel;
        Label footerSource;
        string currentAppClass;
        int minute = -1, bootCount = -1;
        CityState lastState;
        bool refreshing;

        /// The state Ctrl+Left (step -1) or Ctrl+Right (+1) opens from current. Walks the nine entries in bar order; a
        /// step between two pages of the Inventory state switches the pack page here and returns the same state.
        public static CityState Adjacent(CityState current, int step)
        {
            var shell = active;
            var from = shell != null ? shell.CurrentApp(current) : AnchorApps.FromState(current, PackPanel.Page.Items);
            // Unusable entries (Craft before the crafting data loads, the character pages without a character) are
            // skipped, as on the bar: opening one would fall back to Inventory and the walk would never leave the pack.
            var next = shell != null ? AnchorApps.Step(from, step, shell.Usable) : AnchorApps.Step(from, step);
            if (shell != null) shell.Prepare(next, current);
            return AnchorApps.StateOf(next);
        }

        public LatticeShell(VisualElement root, GameSession session, Action<string> inspect)
        {
            this.root = root;
            this.session = session;
            this.inspect = inspect;
            clock = UnityEngine.Object.FindFirstObjectByType<CityTimeOfDay>();
            // The design kit, then the Anchor sheet (the workspace panel copies the HUD root's
            // sheets in this order when it hosts the modal). Retired legacy LatticeShell.uss removed 25 Nov 2026.
            AshfallKit.Attach(root);
            var anchorStyle = Resources.Load<StyleSheet>(StylePath);
            if (anchorStyle && !root.styleSheets.Contains(anchorStyle)) root.styleSheets.Add(anchorStyle);
            else if (!anchorStyle) Debug.LogWarning("Anchor shell styles missing: Resources/" + StylePath + ".uss");
            modal = root.Q("modal");
            modal.AddToClassList(AshfallKit.TokensClass);
            // Ctrl+Left / Ctrl+Right walk the Anchor's application bar (GameSession.HandleDeviceShortcut). Consume the
            // matching UI Toolkit NavigationMoveEvent while not in a TextField so the arrow never spatially focuses an
            // input field (verify-3 #1: Ctrl+Right into Assistant moved focus into slate-question/slate-address and
            // trapped Ctrl+Left and F1 behind AppKeyboardBusy).
            modal.RegisterCallback<NavigationMoveEvent>(e =>
            {
                if (!GameSession.IsPersonalApp(session.State)) return;
                if (e.direction != NavigationMoveEvent.Direction.Left && e.direction != NavigationMoveEvent.Direction.Right) return;
                var k = Keyboard.current;
                if (k == null || !k.ctrlKey.isPressed) return;
                var focused = modal.focusController?.focusedElement as VisualElement;
                if (focused is TextField || focused?.GetFirstAncestorOfType<TextField>() != null) return;
                UiNavigation.Consume(e, modal);
            }, TrickleDown.TrickleDown);
            // The modal's Close is the close box at the top right while an application is open (Anchor.uss hides its
            // text there and shows this glyph; elsewhere the glyph is hidden and the button reads as before).
            var close = modal.Q<Button>("close");
            if (close != null)
            {
                var x = new AshfallIcon("close") { Tone = "cyan-bright" };
                x.AddToClassList("anchor-close-glyph");
                close.Add(x);
            }

            // Header: the Anchor mark and the application's name on a plate, status on the right.
            rail = Box("lattice-status");
            rail.AddToClassList("anchor-header");
            rail.pickingMode = PickingMode.Ignore;
            modal.Insert(0, rail);
            var plate = new CutFrame { Cuts = "0 30 0 0", Fill = "bg-panel", Tone = "cyan-faint", LineWeight = 1 };
            plate.AddToClassList("anchor-title-plate");
            rail.Add(plate);
            // Concept 1's title: the key's chip (filled), "//", then the name; ours reads "[Tab] // ANCHOR INVENTORY".
            plate.Add(new AnchorMark());
            appKey = new KeyCap("Tab") { name = "anchor-app-key", Tone = "cyan-dim" };
            appKey.AddToClassList("anchor-app-key");
            plate.Add(appKey);
            Text(plate, "//", "af-title", "af-tone-cyan-dim").AddToClassList("anchor-title-rule");
            var brand = Text(plate, "ANCHOR", "af-value", "af-tone-cyan");
            brand.name = "anchor-brand";
            appName = Text(plate, "INVENTORY", "af-value", "af-glow-white");
            appName.name = "anchor-app-name";
            var status = Box("anchor-status");
            status.pickingMode = PickingMode.Ignore;
            rail.Add(status);
            telemetry = Text(status, "", "af-caption");
            telemetry.name = "anchor-telemetry";
            capacity = Text(status, "", "af-caption", "af-tone-cyan");
            capacity.name = "anchor-capacity";
            capacity.AddToClassList("lattice-signal");

            // Application bar: one row, icon above label, Ctrl+Left / Ctrl+Right caps at the ends.
            dock = Box("lattice-dock");
            dock.AddToClassList("anchor-bar");
            modal.Add(dock);
            var band = new CutFrame { Cuts = "10 10 0 0", Fill = "bg-panel", Tone = "cyan-faint", LineWeight = 1 };
            band.AddToClassList("anchor-bar-band");
            dock.Add(band);
            barPrev = StepCaps("anchor-bar-prev", "←");
            dock.Add(barPrev);
            foreach (var app in AnchorApps.Bar)
            {
                var a = app;
                var entry = new Button(() => Open(a)) { name = AnchorApps.ElementName(a) };
                entry.AddToClassList("anchor-app-entry");
                var frame = new CutFrame { Cut = 8, LineWeight = 1.5f, Fill = NoColour };
                frame.AddToClassList("anchor-entry-frame");
                entry.Add(frame);
                var icon = new AshfallIcon(AnchorApps.Icon(a));
                icon.AddToClassList("anchor-entry-icon");
                entry.Add(icon);
                var label = Text(entry, AnchorApps.Label(a).ToUpperInvariant(), "af-caption");
                label.AddToClassList("anchor-entry-label");
                label.RegisterCallback<GeometryChangedEvent>(_ => FitBar());
                entryLabels[a] = label;
                string key = AnchorApps.Key(a);
                entry.tooltip = AnchorApps.Label(a) + (key != null ? " · " + key : "") + " · Ctrl ← → next application";
                entry.RegisterCallback<NavigationMoveEvent>(e => BarNavigate(e, a));
                dock.Add(entry);
                entries[a] = entry;
                entryFrames[a] = frame;
            }
            barNext = StepCaps("anchor-bar-next", "→");
            dock.Add(barNext);
            barFit = new Label { name = "anchor-bar-fit", pickingMode = PickingMode.Ignore };
            barFit.style.display = DisplayStyle.None;
            dock.Add(barFit);
            dock.RegisterCallback<GeometryChangedEvent>(_ => FitBar());

            // Footer: credits, carried weight against capacity, the hints for what is focused, then Close.
            footer = Box("anchor-footer");
            footer.AddToClassList("anchor-footer");
            footer.pickingMode = PickingMode.Ignore;
            modal.Add(footer);
            // The band is a fill with a rule along its top (Anchor.uss): its own outline drew a stray line under the
            // Close hint where the bottom-right cut met the open side (review-2 finding 19).
            var footerBand = new CutFrame { Cuts = "0 0 10 0", Fill = "bg-panel", Tone = NoColour, LineWeight = 1 };
            footerBand.AddToClassList("anchor-footer-band");
            footer.Add(footerBand);
            var creditGroup = Box("anchor-credit-group");
            creditGroup.AddToClassList("anchor-footer-stat");
            creditGroup.pickingMode = PickingMode.Ignore;
            footer.Add(creditGroup);
            var creditIcon = new AshfallIcon("credits") { Tone = "amber" };
            creditIcon.AddToClassList("anchor-footer-icon");
            creditGroup.Add(creditIcon);
            credits = Text(creditGroup, "", "af-data", "af-tone-amber-text");
            credits.name = "anchor-credits";
            credits.tooltip = "Credits";
            var carryGroup = Box("anchor-carry-group");
            carryGroup.AddToClassList("anchor-footer-stat");
            carryGroup.pickingMode = PickingMode.Ignore;
            footer.Add(carryGroup);
            // The word CARRY names this weight now (verify-2 item 8), so the weight glyph before it is left out: its room
            // keeps the footer's second key hint ("Ctrl ← → Switch app" dropped on the first frame with the word).
            carry = Text(carryGroup, "", "af-data");
            carry.name = "anchor-carry";
            hints = Box("anchor-hints");
            hints.AddToClassList("anchor-hints");
            hints.pickingMode = PickingMode.Ignore;
            hints.RegisterCallback<GeometryChangedEvent>(_ => FitHints());
            footer.Add(hints);
            closeHint = Box("anchor-close-hint");
            closeHint.AddToClassList("anchor-hint");
            closeHint.pickingMode = PickingMode.Ignore;
            footer.Add(closeHint);

            // Diagnostics (the device home application, CityState.Lattice): AnchorDiagnosticsView.
            diagnostics = new AnchorDiagnosticsView(root, modal, session, inspect);
            // The first start (apps boards SPEC 4): the Lattice coming online, in the ocular language (LatticeBootView).
            var bootView = new LatticeBootView(root, BootLines);
            boot = bootView.Root;
            boot.userData = bootView;
            bootLog = bootView.Log;
            hudCapacity = LabelOf(root.Q("identity"), "");
            hudCapacity.name = "lattice-field-ncu";
            hudCapacity.pickingMode = PickingMode.Ignore;
            Visibility(boot, false);
            active = this;
        }

        static VisualElement Box(string name) => new VisualElement { name = name };
        static Label LabelOf(VisualElement host, string text)
        {
            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            host.Add(label);
            return label;
        }
        static Label Text(VisualElement host, string text, params string[] classes)
        {
            var label = LabelOf(host, text);
            foreach (var c in classes) label.AddToClassList(c);
            return label;
        }
        static Button ActionButton(VisualElement host, string name, string text, Action action)
        {
            var button = new Button(action) { name = name, text = text };
            host.Add(button);
            return button;
        }
        static void Visibility(VisualElement e, bool on) => e.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;

        /// The Ctrl + arrow caps at either end of the bar (hints, not buttons: the keys work from anywhere).
        static VisualElement StepCaps(string name, string arrow)
        {
            var box = Box(name);
            box.AddToClassList("anchor-bar-step");
            box.pickingMode = PickingMode.Ignore;
            box.Add(new KeyCap("Ctrl") { pickingMode = PickingMode.Ignore });
            box.Add(new KeyCap(arrow) { pickingMode = PickingMode.Ignore });
            return box;
        }

        PackPanel Pack
        {
            get
            {
                if (pack == null) pack = modal.Q("inventory-panel")?.userData as PackPanel;
                return pack;
            }
        }
        JournalPanel Journal
        {
            get
            {
                if (journalPanel == null) journalPanel = modal.Q("journal-panel")?.userData as JournalPanel;
                return journalPanel;
            }
        }

        /// The bar entry the state (and, in Inventory, the pack's page) shows.
        public AnchorApp CurrentApp(CityState state) =>
            AnchorApps.FromState(state, state == CityState.Inventory && Pack != null ? Pack.CurrentPage : PackPanel.Page.Items);

        /// The pack page goes first, so the Inventory state opens on it; then the state changes (or, between two pages
        /// of the Inventory state, only the page does).
        void Open(AnchorApp app)
        {
            Prepare(app, session.State);
            var state = AnchorApps.StateOf(app);
            if (session.State != state) session.SwitchPersonalApp(state);
        }

        void Prepare(AnchorApp app, CityState from)
        {
            var p = Pack;
            if (AnchorApps.IsPackPage(app) && p != null) p.ShowPage(AnchorApps.PageOf(app));
            if (AnchorApps.StateOf(app) == from) Refresh();
        }

        /// Left and Right walk the bar (Enter opens the focused entry); Down goes into the application: the pack's own
        /// content, or the first control the application shows. Only a direction handled here is consumed, so Up (and
        /// Down where an application has nothing to focus) keeps the panel's default navigation.
        void BarNavigate(NavigationMoveEvent e, AnchorApp app)
        {
            if (!UiNavigation.IsArrow(e.direction)) return;
            bool handled = false;
            if (e.direction == NavigationMoveEvent.Direction.Left || e.direction == NavigationMoveEvent.Direction.Right)
            {
                entries[AnchorApps.Step(app, e.direction == NavigationMoveEvent.Direction.Right ? 1 : -1, a => entries[a].enabledSelf)].Focus();
                handled = true;
            }
            else if (e.direction == NavigationMoveEvent.Direction.Down)
            {
                if (session.State == CityState.Inventory && Pack != null) { Pack.FocusContent(); handled = true; }
                else
                {
                    var first = FirstFocusable(modal.Q("modal-scroll"));
                    if (first != null) { first.Focus(); handled = true; }
                }
            }
            if (handled) UiNavigation.Consume(e, modal);
        }

        /// The first shown, enabled, focusable element under from (depth first; hidden subtrees skipped).
        static VisualElement FirstFocusable(VisualElement from)
        {
            if (from == null || from.resolvedStyle.display == DisplayStyle.None || from.resolvedStyle.visibility == UnityEngine.UIElements.Visibility.Hidden) return null;
            if (from.focusable && from.canGrabFocus && from.enabledInHierarchy && from.tabIndex >= 0 && !(from is ScrollView)) return from;
            foreach (var child in from.Children())
            {
                var found = FirstFocusable(child);
                if (found != null) return found;
            }
            return null;
        }

        /// Whether a bar entry can open now (Craft needs the crafting data, the character pages a character).
        public bool Usable(AnchorApp app)
        {
            var p = Pack;
            if (app == AnchorApp.Craft) return p == null || p.CraftAvailable;
            if (app == AnchorApp.Equipment || app == AnchorApp.Implants || app == AnchorApp.Stats) return session.Character != null || p == null;
            return true;
        }

        void Bind()
        {
            if (device == session.Device) return;
            if (device != null) device.Changed -= DeviceChanged;
            device = session.Device;
            diagnostics.Bind(device);
            if (device == null) return;
            device.Changed += DeviceChanged;
        }

        void DeviceChanged()
        {
            if (!refreshing) Refresh();
        }

        public void Refresh()
        {
            if (refreshing) return;
            refreshing = true;
            try
            {
                Bind();
                var state = session.State;
                bool personal = GameSession.IsPersonalApp(state);
                Visibility(rail, personal);
                Visibility(dock, personal);
                Visibility(footer, personal);
                Visibility(diagnostics.Root, state == CityState.Lattice);
                Visibility(boot, state == CityState.LatticeBoot);
                modal.EnableInClassList("lattice-personal", personal);
                modal.EnableInClassList(AppClass, personal);
                modal.EnableInClassList("lattice-home-modal", state == CityState.Lattice);
                if (state != lastState) diagnostics.StateChanged();
                lastState = state;
                if (personal) RefreshBar(state);
                else if (currentAppClass != null) { modal.RemoveFromClassList(currentAppClass); currentAppClass = null; }
                if (device == null) return;
                string use = "NCU " + device.CapacityUsed + " / " + device.CapacityMax;
                hudCapacity.text = use;
                capacity.text = use;
                if (personal) UpdateHeader();
                if (state != CityState.Lattice) return;
                diagnostics.Refresh();
            }
            finally { refreshing = false; }
        }

        /// Active entry, availability, the header's name and key, the footer's numbers and hints.
        void RefreshBar(CityState state)
        {
            var current = CurrentApp(state);
            foreach (var pair in entries)
            {
                bool on = pair.Key == current;
                pair.Value.EnableInClassList("anchor-active", on);
                entryFrames[pair.Key].Fill = on ? ActiveFill : NoColour;
                entryLabels[pair.Key].EnableInClassList("af-glow-white", on);
                bool usable = Usable(pair.Key);
                if (pair.Value.enabledSelf != usable) pair.Value.SetEnabled(usable);
            }
            string name = AnchorApps.Label(current).ToUpperInvariant();
            if (appName.text != name) appName.text = name;
            string key = AnchorApps.Key(current);
            if (appKey.text != (key ?? "")) appKey.text = key ?? "";
            Visibility(appKey, key != null);
            string appClass = "anchor-app-" + AnchorApps.Id(current);
            if (appClass != currentAppClass)
            {
                if (currentAppClass != null) modal.RemoveFromClassList(currentAppClass);
                modal.AddToClassList(appClass);
                currentAppClass = appClass;
            }
            UpdateFooter(true);
            UpdateHints(true);
        }

        void UpdateHeader()
        {
            minute = clock ? Mathf.FloorToInt(Mathf.Repeat(clock.Hour, 24) * 60) : -1;
            string time = minute < 0 ? "" : (minute / 60).ToString("00") + ":" + (minute % 60).ToString("00");
            string status = device.Has(LatticeCapability.Minimap) ? "NOMINAL" : "DEGRADED";
            telemetry.text = "LINK " + status + "  ·  " + (session.Expedition && session.Expedition.Outside ? "OUTER BERMS" : "WARD") + (time.Length > 0 ? "  ·  " + time : "");
        }

        /// Credits and the total carried weight against carry capacity (the pack's own storage is in the Inventory
        /// header): both real, both labelled.
        /// force: a refresh (state, selection or page changed). Otherwise Tick calls it every frame: credits are an int
        /// compare; the carried weight (a sum over the pack and the worn kit) is read when the character says it changed,
        /// and at most four times a second for pack changes, which have no event. Text is formatted only on a change.
        void UpdateFooter(bool force = false)
        {
            var shop = session.Shop;
            int c = shop != null ? shop.Credits : int.MinValue;
            if (c != shownCredits)
            {
                shownCredits = c;
                credits.text = shop != null ? c.ToString("N0") : "";
            }
            var ch = session.Character;
            if (!footerBound || ch != boundCharacter)
            {
                if (boundCharacter != null) boundCharacter.Changed -= CharacterChanged;
                boundCharacter = ch;
                if (ch != null) ch.Changed += CharacterChanged;
                footerBound = true;
                carryDirty = true;
                shownCarry = shownCapacity = float.NaN;
                Visibility(carry.parent, ch != null);
            }
            if (ch == null) return;
            float now = Time.unscaledTime;
            if (!force && !carryDirty && now < nextCarryRead) return;
            carryDirty = false;
            nextCarryRead = now + .25f;
            float weight = Mathf.Round(ch.CarryWeight * 10f) / 10f, capacity = Mathf.Round(ch.CarryCapacity * 10f) / 10f;
            if (weight == shownCarry && capacity == shownCapacity) return;
            shownCarry = weight;
            shownCapacity = capacity;
            bool over = weight > capacity;
            // Over capacity says so in words as well as amber, as the pack header does. CARRY names this weight
            // (everything carried against carry capacity) apart from the pack header's PACK (the pack against its storage):
            // the two read against the same 30 kg on a starting colonist (verify-2 item 8).
            carry.text = $"CARRY {weight:0.0} / {capacity:0.#} kg" + (over ? "  OVER" : "");
            carry.parent.tooltip = $"Carried {weight:0.0} kg of {capacity:0.#} kg (pack, worn kit and fitted parts)" + (over ? ": over capacity" : "");
            carry.parent.EnableInClassList("anchor-over", over);
        }

        void CharacterChanged() => carryDirty = true;

        // The Anchor's notice line says only what concerns the Anchor (review-2 finding 2): a notice still on show from
        // before the application opened (a weapon drawn, a door) and the development echo ("Dev") stay off it. CityHud
        // writes the line's text and display; this sets class anchor-notice-foreign (Anchor.uss hides it by visibility),
        // and pairs an info (cyan + white text) or warning (amber + amber-text) glyph per boards/RULES.md 3 & 7 (verify-3 #9).
        Label noticeLine;
        AshfallIcon noticeIcon;
        string noticeAtOpen, noticeSeen;
        int noticeRevision = -1;
        bool noticeWatch, noticeForeign;
        void UpdateNotice()
        {
            if (noticeLine == null)
            {
                noticeLine = modal.Q<Label>("modal-notice");
                if (noticeLine != null && noticeLine.parent != null)
                {
                    noticeIcon = new AshfallIcon("info") { name = "anchor-notice-icon", Tone = "cyan", pickingMode = PickingMode.Ignore };
                    noticeIcon.AddToClassList("anchor-notice-icon");
                    noticeLine.parent.Insert(noticeLine.parent.IndexOf(noticeLine), noticeIcon);
                }
            }
            if (noticeLine == null) return;
            string now = session.notice;
            if (!noticeWatch) { noticeWatch = true; noticeAtOpen = now; noticeSeen = null; noticeRevision = -1; }
            if (ReferenceEquals(now, noticeSeen) && noticeRevision == session.LogRevision) return;
            noticeSeen = now;
            noticeRevision = session.LogRevision;
            bool empty = string.IsNullOrWhiteSpace(now);
            bool foreign = !empty && (string.Equals(now, noticeAtOpen) || FromDev(now));
            if (foreign != noticeForeign || noticeLine.ClassListContains("anchor-notice-foreign") != foreign)
            {
                noticeForeign = foreign;
                noticeLine.EnableInClassList("anchor-notice-foreign", foreign);
            }
            bool warn = !empty && !foreign && IsNoticeWarning(now);
            noticeLine.EnableInClassList("anchor-notice-warn", warn);
            if (noticeIcon != null)
            {
                bool showIcon = !empty && !foreign;
                noticeIcon.style.display = showIcon ? DisplayStyle.Flex : DisplayStyle.None;
                if (showIcon)
                {
                    noticeIcon.Icon = warn ? "warning" : "info";
                    noticeIcon.Tone = warn ? "amber" : "cyan";
                }
            }
        }
        static bool IsNoticeWarning(string text)
        {
            if (string.IsNullOrEmpty(text)) return false;
            return text.IndexOf("cannot", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("can't", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("requires", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("need ", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("short", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("drop onto", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("worn-kit box", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("over ", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("full", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("refused", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("not enough", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("unavailable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("failed", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("no room", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   text.IndexOf("does not fit", StringComparison.OrdinalIgnoreCase) >= 0;
        }
        /// The latest log line is the development echo of this notice ("Dev: …", GameSession.DevChanged).
        bool FromDev(string notice)
        {
            var log = session.Log;
            if (log == null || log.Count == 0) return false;
            string last = log[log.Count - 1];
            return last.Length == notice.Length + 5 && last.StartsWith("Dev: ", StringComparison.Ordinal) && last.EndsWith(notice, StringComparison.Ordinal);
        }

        /// The hints for what has focus: the pack's own for the Inventory pages, Journal's own per-tab/per-mission hints
        /// (verify-3 #3), otherwise the application's footer line read back as key caps. Rebuilt only when the state,
        /// focused element, selection or footer text changed.
        void UpdateHints(bool force = false)
        {
            var state = session.State;
            var focused = modal.focusController?.focusedElement as VisualElement;
            var p = Pack;
            var j = state == CityState.Journal ? Journal : null;
            bool packHints = state == CityState.Inventory && p != null;
            bool journalHints = j != null;
            if (footerSource == null) footerSource = modal.Q<Label>("modal-footer-right");
            string footerText = packHints ? null : journalHints ? j.FooterHintKey : footerSource?.text ?? "";
            var key = packHints ? p.HintState : default;
            if (!force && hintsValid && state == hintState && focused == hintFocus && key.Equals(hintPack) && string.Equals(footerText, hintFooter)) return;
            hintsValid = true;
            hintState = state;
            hintFocus = focused;
            hintPack = key;
            hintFooter = footerText;
            List<AnchorHint> list = packHints ? p.Hints(focused) : journalHints ? j.Hints() : AnchorApps.ParseHints(footerText);
            hints.Clear();
            hintPriorities.Clear();
            int shown = 0;
            foreach (var hint in list)
            {
                if (AnchorApps.IsCloseHint(hint) || shown >= 5) continue;
                hints.Add(Hint(hint));
                hintPriorities.Add((int)hint.priority);
                shown++;
            }
            closeHint.Clear();
            // Concept 1's "[Esc] Close": the application's own key is the header's chip and the tooltip (review-2
            // finding 19: the footer had room for one verb beside "Tab Esc Close").
            FillHint(closeHint, new AnchorHint(new[] { "Esc" }, "Close", priority: AnchorHintClass.Close));
            closeHint.tooltip = AnchorApps.CloseKey(state) is string closeKey ? closeKey + " or Esc closes" : "Esc closes";
        }

        VisualElement Hint(AnchorHint hint)
        {
            var box = new VisualElement { pickingMode = PickingMode.Ignore };
            box.AddToClassList("anchor-hint");
            FillHint(box, hint);
            box.RegisterCallback<GeometryChangedEvent>(_ => FitHints());
            return box;
        }

        /// Drops whole hints by RULES 1.3 priority class (Nav -> Confirm -> ScreenKey -> Action; Close never drops),
        /// rightmost first within each class, preserving surviving hints in their original order (verify-3 #4).
        void FitHints()
        {
            float available = hints.contentRect.width;
            if (float.IsNaN(available) || available <= 0) return;
            hintWidths.Clear();
            foreach (var child in hints.Children())
            {
                float width = child.userData is float stored ? stored : 0;
                if (child.resolvedStyle.display != DisplayStyle.None && child.layout.width > 0)
                {
                    width = child.layout.width + child.resolvedStyle.marginLeft + child.resolvedStyle.marginRight;
                    child.userData = width;
                }
                hintWidths.Add(width);
            }
            AnchorInventoryLayout.FitByClass(hintWidths, hintPriorities, available, 0, ref hintKept);
            int i = 0;
            foreach (var child in hints.Children())
            {
                var display = i < hintKept.Length && hintKept[i] ? DisplayStyle.Flex : DisplayStyle.None;
                i++;
                if (child.resolvedStyle.display != display) child.style.display = display;
            }
        }

        /// The bar keeps every label whole (concept 1, CONTENT-v2 W5): nine equal entries across the bar and no Ctrl caps
        /// in it (the keys are in the footer hint and every entry's tooltip). When the widest label is wider than an
        /// equal entry (Larger Text), the bar shows icons only for the inactive entries and the active entry, widened,
        /// keeps its name (class anchor-bar-icons); it never cuts a label. Measured on the labels' own text and the bar's
        /// width, so the decision does not depend on which mode is showing.
        void FitBar()
        {
            if (dock.panel == null) return;
            float need = 0, scale = 1;
            foreach (var pair in entryLabels)
            {
                var label = pair.Value;
                float m = label.MeasureTextSize(label.text, 0, VisualElement.MeasureMode.Undefined, 0, VisualElement.MeasureMode.Undefined).x;
                need = Mathf.Max(need, m);
                // MeasureTextSize can answer in the panel's drawing pixels (the workspace draws its units 1.5 times
                // larger into its texture): a label on show gives the ratio to its laid-out width in units.
                float w = label.layout.width;
                if (label.resolvedStyle.display != DisplayStyle.None && !float.IsNaN(w) && w > 4 && m > 4) scale = m / w;
            }
            if (scale > .2f && scale < 5f) need /= scale;
            float bar = dock.contentRect.width;
            if (float.IsNaN(bar) || bar <= 0 || need <= 0) return;
            var s = entries[AnchorApp.Inventory].resolvedStyle;
            float chrome = Finite(s.marginLeft) + Finite(s.marginRight) + Finite(s.paddingLeft) + Finite(s.paddingRight);
            bool icons = AnchorInventoryLayout.BarNeedsIcons(need, bar, AnchorApps.Bar.Length, chrome);
            if (dock.ClassListContains(IconBar) != icons) dock.EnableInClassList(IconBar, icons);
            // what the decision was made from, for native checks (hidden; ui-layout.json carries its text)
            string fit = $"widest {need:0.0} · entry {bar / AnchorApps.Bar.Length - chrome:0.0} · {(icons ? "icons" : "labels")}";
            if (barFit.text != fit) barFit.text = fit;
        }
        static float Finite(float v) => float.IsNaN(v) || float.IsInfinity(v) ? 0 : v;

        static void FillHint(VisualElement box, AnchorHint hint)
        {
            if (hint.tokens != null && hint.tokens.Length > 0)
            {
                foreach (var t in hint.tokens)
                {
                    if (t.isMouse)
                    {
                        var m = new AshfallIcon(t.value) { Tone = "white-dim", pickingMode = PickingMode.Ignore };
                        m.AddToClassList("anchor-hint-mouse");
                        box.Add(m);
                    }
                    else if (t.isSeparator)
                    {
                        var sep = Text(box, t.value, "anchor-hint-sep");
                        sep.pickingMode = PickingMode.Ignore;
                    }
                    else if (t.value.Length > 0)
                    {
                        var cap = new KeyCap(t.value) { pickingMode = PickingMode.Ignore };
                        cap.AddToClassList("anchor-hint-key");
                        box.Add(cap);
                    }
                }
            }
            if (hint.label.Length > 0) Text(box, hint.label, "anchor-hint-label");
        }

        public void Tick()
        {
            if (session.State == CityState.LatticeBoot)
            {
                int n = session.reducedMotion ? BootLines.Length : Mathf.Clamp(1 + Mathf.FloorToInt(session.BootElapsed / .48f), 1, BootLines.Length);
                if (n != bootCount)
                {
                    bootCount = n;
                    bootLog.text = string.Join("\n", BootLines, 0, n);
                    if (n == BootLines.Length) bootLog.text += "\n\n" + string.Join("\n", LatticeBootView.Modules);
                }
                (boot.userData as LatticeBootView)?.Show(n, n == BootLines.Length, session.reducedMotion, session.BootElapsed);
                return;
            }
            if (!GameSession.IsPersonalApp(session.State)) { noticeWatch = false; return; }
            UpdateNotice();
            if (device != null && clock && Mathf.FloorToInt(Mathf.Repeat(clock.Hour, 24) * 60) != minute) UpdateHeader();
            UpdateFooter();
            UpdateHints();
            if (session.State == CityState.Lattice) diagnostics.Tick();
        }

        public void Dispose()
        {
            diagnostics.Dispose();
            if (device != null) device.Changed -= DeviceChanged;
            if (boundCharacter != null) boundCharacter.Changed -= CharacterChanged;
            if (active == this) active = null;
        }
    }
    /// Pure rules of the Diagnostics application (tests: AnchorDiagnosticsTests): a module's state and the action that
    /// changes it, whether it is listed, the sensor mode, the faults the game records and what each core unit adds to
    /// capacity. Only values LatticeModel and CharacterModel hold (there is no sync, calibration or integrity figure).
    public static class AnchorDiagnostics
    {
        public enum ModuleState { NotInstalled, Offline, Online, Suspended }
        /// The three Lattice core units in the order Diagnostics shows them: the Anchor (wrist), the neural link, the eye.
        public static readonly string[] CoreSlots = { "implant_wrist", "implant_head", "implant_eye" };

        /// Installed, requested (enabled), online, or requested but not admitted by capacity (suspended).
        public static ModuleState State(LatticeModel device, string id)
        {
            if (device == null || !device.Installed(id)) return ModuleState.NotInstalled;
            if (!device.Enabled(id)) return ModuleState.Offline;
            return device.Online(id) ? ModuleState.Online : ModuleState.Suspended;
        }
        public static string StateWord(ModuleState s) =>
            s == ModuleState.NotInstalled ? "NOT INSTALLED" : s == ModuleState.Offline ? "OFFLINE" : s == ModuleState.Online ? "ONLINE" : "SUSPENDED";
        /// The mark beside the state word (shape as well as colour).
        public static string StateGlyph(ModuleState s) =>
            s == ModuleState.NotInstalled ? "lock" : s == ModuleState.Offline ? "minus" : s == ModuleState.Online ? "check" : "warning";
        /// The one action a row offers: install it, load it, or unload it (a suspended request unloads too).
        public static string ActionLabel(ModuleState s) => s == ModuleState.NotInstalled ? "Install" : s == ModuleState.Offline ? "Load" : "Unload";
        /// A module that needs a discovery stays off the list until it is installed or the discovery is on file.
        public static bool Listed(LatticeModel device, LatticeModule m) =>
            m != null && (string.IsNullOrEmpty(m.requiredDiscovery) || device != null && (device.Installed(m.id) || device.HasDiscovery(m.requiredDiscovery)));
        /// What the sensors run as: DEGRADED with no survey software, SURVEY with Cartography, TACTICAL with the Tactical
        /// Sensor; plus the legacy signal module when it is online.
        public static string SensorMode(LatticeModel device)
        {
            if (device == null) return "—";
            string mode = device.Has(LatticeCapability.ThreatAnalysis) ? "TACTICAL" : device.Has(LatticeCapability.Minimap) ? "SURVEY" : "DEGRADED";
            if (device.Has(LatticeCapability.LegacySignal)) mode += " + LEGACY SIGNAL";
            return mode;
        }
        /// The faults the game records: software requested but suspended for capacity (with the model's reason), and a
        /// legacy signal on file that nothing installed can resolve.
        public static List<string> Faults(LatticeModel device)
        {
            var list = new List<string>();
            if (device == null) return list;
            foreach (var m in device.Modules)
                if (m != null && State(device, m.id) == ModuleState.Suspended) list.Add(m.label + " suspended · " + device.Status(m.id));
            if (device.HasDiscovery(LatticeSensors.IdentityDiscovery) && !device.Has(LatticeCapability.LegacySignal))
                list.Add("Unresolved legacy signal on file.");
            return list;
        }
        /// The capacity a core slot's link adds while anything is fitted in it (the slot's core modifiers).
        public static float CoreCapacity(CharacterModel character, string slotId)
        {
            var slot = character?.Data?.slots?.FirstOrDefault(s => s != null && s.id == slotId);
            if (slot == null || slot.coreModifiers == null || character.Equipped(slotId) == null) return 0;
            return slot.coreModifiers.Where(m => m != null && m.stat == "latticeCapacity").Sum(m => m.flat);
        }
        /// Capacity meter segments: one per NCU up to 32 (beyond that the meter is read as a share).
        public static int CapacitySegments(int max) => Mathf.Clamp(max, 1, 32);
    }

    /// Diagnostics, the Anchor's home application (CityState.Lattice; 24 Nov 2026, ARCHITECTURE 3.5, brief section 6):
    /// the hardware link (the scan figure with the three Lattice core units on their own line, a port per unit with its
    /// augmentation sockets and the capacity it adds), capacity used and total, CPU, sensor range and mode, nano cost and
    /// the nano charge, the software list (install, load, unload, bind to a hotbar key), the program keys and the faults
    /// the game records. Element names kept for tools: lattice-home, lattice-tab-software / -hardware (hidden in the
    /// Anchor: both columns show), lattice-hardware, lattice-scan, lattice-filament, lattice-port-<slot>, lattice-software,
    /// lattice-module-list, lattice-row-<id>, lattice-action-<id>, lattice-bind-<id>, lattice-feedback,
    /// lattice-program-slots, lattice-hotbar-3 … -10. Works on a detached tree.
    public sealed class AnchorDiagnosticsView : IDisposable
    {
        /// The ports are narrow enough to leave the figure most of the column (first frame, 24 Nov 2026: 128-unit ports
        /// either side left it 54 units wide); the role, the name on two lines and the capacity with the pips stack inside.
        static readonly AnatomyLayout.Metrics PortMetrics = new AnatomyLayout.Metrics { boxWidth = 112, boxHeight = 84, compactWidth = 112, spacing = 8, gap = 8, reserve = 0 };
        /// Larger Text: the ports grow with the captions (14 → 18 px), so role, capacity, name and pips stay inside.
        static readonly AnatomyLayout.Metrics LargePortMetrics = new AnatomyLayout.Metrics { boxWidth = 140, boxHeight = 104, compactWidth = 140, spacing = 8, gap = 8, reserve = 0 };
        static readonly Color ScanTint = new Color(AshfallTokens.Palette.Cyan.r, AshfallTokens.Palette.Cyan.g, AshfallTokens.Palette.Cyan.b, .8f);
        const string NoFill = "#00000000";

        readonly VisualElement root, modal, home, map, leaders, moduleList, hotkeys, faultList;
        readonly Image scan;
        readonly ImplantNetworkView filament;
        readonly Label result, linkState, capacityValue, capacityNote, cpuValue, rangeValue, costValue, sensorValue, nanoText;
        readonly SegmentMeter capacityMeter;
        readonly LineMeter nanoMeter;
        readonly Button moduleTab, hardwareTab;
        readonly string[] cores = AnchorDiagnostics.CoreSlots;
        readonly Button[] ports;
        readonly LeaderLine[] portLines;
        readonly VisualElement[] portNodes;
        readonly Dictionary<string, Button> moduleActions = new Dictionary<string, Button>(), binds = new Dictionary<string, Button>();
        readonly Dictionary<string, Label> states = new Dictionary<string, Label>();
        readonly Dictionary<string, AshfallIcon> stateMarks = new Dictionary<string, AshfallIcon>();
        readonly Dictionary<string, KeyCap> moduleKeys = new Dictionary<string, KeyCap>();
        readonly Dictionary<string, VisualElement> rows = new Dictionary<string, VisualElement>();
        readonly List<Button> slotButtons = new List<Button>();
        readonly List<Label> slotNames = new List<Label>();
        readonly Dictionary<string, Vector2> nodes = new Dictionary<string, Vector2>();
        readonly GameSession session;
        readonly Action<string> inspect;
        LatticeModel device;
        PlayerCombat combat;
        string program, dragging;
        AnatomyLayout.Result layout;
        /// Where the laid-out figure sits in the map (it is centred when the column is wider than the figure needs).
        Vector2 mapOffset;
        int shownNano = int.MinValue, shownNanoMax = int.MinValue;

        public VisualElement Root => home;
        /// The program chosen for binding (Bind, then a key), or null.
        public string SelectedProgram => program;

        public AnchorDiagnosticsView(VisualElement root, VisualElement modal, GameSession session, Action<string> inspect)
        {
            this.root = root; this.modal = modal; this.session = session; this.inspect = inspect;
            ports = new Button[cores.Length]; portLines = new LeaderLine[cores.Length]; portNodes = new VisualElement[cores.Length];
            home = new VisualElement { name = "lattice-home" };
            home.AddToClassList("anchor-diag");
            var scroll = root.Q<ScrollView>("modal-scroll");
            scroll.Add(home);
            // The narrow-window tabs stay (QA tools press them when shown); in the Anchor both columns always show.
            var tabs = Box("lattice-home-tabs");
            home.Add(tabs);
            moduleTab = Act(tabs, "lattice-tab-software", "Software", () => SetHardwareView(false));
            hardwareTab = Act(tabs, "lattice-tab-hardware", "Hardware", () => SetHardwareView(true));
            SetHardwareView(false);
            var body = Box("lattice-home-body");
            home.Add(body);

            // ---- the hardware link: the scan figure, the Lattice line, a port per core unit
            var hardware = Box("lattice-hardware");
            hardware.AddToClassList("anchor-diag-hardware");
            body.Add(hardware);
            Section(hardware, "14 14 0 0");
            var titleRow = Box(null); titleRow.AddToClassList("anchor-diag-title-row"); hardware.Add(titleRow);
            Text(titleRow, "HARDWARE LINK", "af-title", "af-glow-white", "lattice-signal", "anchor-diag-title");
            // Kept for tools but not shown: the model keeps the three core slots fitted, so a "linked" count never changes
            // and there is no connectivity data to report (character-data 4.4).
            linkState = Text(titleRow, "", "af-caption", "anchor-diag-link-state");
            linkState.name = "lattice-link-state";
            linkState.style.display = DisplayStyle.None;
            map = Box("lattice-scan-map");
            map.AddToClassList("anchor-diag-map");
            map.pickingMode = PickingMode.Position;
            hardware.Add(map);
            scan = new Image { name = "lattice-scan", image = Resources.Load<Texture2D>("UI/ImplantBody"), scaleMode = ScaleMode.ScaleToFit, pickingMode = PickingMode.Position, tintColor = ScanTint };
            scan.AddToClassList("anchor-diag-scan");
            scan.tooltip = "Select a core unit to fit its augmentations";
            map.Add(scan);
            filament = new ImplantNetworkView { name = "lattice-filament", ShowLinks = false };
            map.Add(filament);
            leaders = Box("lattice-port-leaders");
            leaders.AddToClassList("anchor-diag-leaders");
            leaders.pickingMode = PickingMode.Ignore;
            map.Add(leaders);
            for (int i = 0; i < cores.Length; i++)
            {
                string slot = cores[i];
                var line = new LeaderLine { Route = LeaderRoute.Straight, Dot = 0, LineWeight = AshfallTokens.Line.Hairline, Tone = "cyan/0.9" };
                leaders.Add(line);
                portLines[i] = line;
                var dot = new VisualElement { name = "lattice-node-" + slot, pickingMode = PickingMode.Ignore };
                dot.AddToClassList("anchor-diag-node");
                map.Add(dot);
                portNodes[i] = dot;
                var port = new Button(() => inspect(slot)) { name = "lattice-port-" + slot };
                port.AddToClassList("anchor-diag-port");
                var frame = new CutFrame { Cut = 6, LineWeight = 1.5f, Fill = "bg-cell" };
                frame.AddToClassList("anchor-fill");
                frame.AddToClassList("anchor-diag-port-frame");
                port.Add(frame);
                var top = Box(null); top.AddToClassList("anchor-diag-port-top"); port.Add(top);
                Text(top, CharacterSheet.CoreRole(slot), "af-caption", "af-tone-cyan", "anchor-diag-port-role");
                Text(port, "", "af-caption", "af-wrap", "anchor-diag-port-name");
                var sockets = Box(null); sockets.AddToClassList("anchor-diag-port-sockets"); port.Add(sockets);
                // the capacity the unit's link adds, at the foot beside its augmentation pips (the role takes the top line)
                Text(sockets, "", "af-caption", "anchor-diag-port-ncu");
                var pips = new SegmentMeter { Tone = "amber", Animate = false, Segments = 3, pickingMode = PickingMode.Ignore };
                pips.Critical = 0; pips.Low = 0;
                pips.AddToClassList("anchor-diag-port-pips");
                sockets.Add(pips);
                Text(sockets, "", "af-caption", "anchor-diag-port-count");
                map.Add(port);
                ports[i] = port;
            }
            // A press on the figure near a core unit inspects it too (the dots are small; the ports are the main target).
            map.RegisterCallback<PointerDownEvent>(e =>
            {
                if (e.button != 0 || layout == null || e.target is Button) return;
                float best = 18f * 18f; string slot = null;
                for (int i = 0; i < cores.Length && i < layout.slots.Count; i++)
                {
                    // the dots are drawn at node + mapOffset (Layout centres the figure in the column)
                    float d = ((Vector2)e.localPosition - (layout.slots[i].node + mapOffset)).sqrMagnitude;
                    if (d < best) { best = d; slot = cores[i]; }
                }
                if (slot != null) inspect(slot);
            });
            map.RegisterCallback<GeometryChangedEvent>(_ => Layout());
            Text(hardware, "Select a unit to fit its augmentations on the Implants page.", "af-caption", "af-wrap", "anchor-diag-hint");

            // ---- capacity, readouts, the nano charge, software, program keys, faults
            var software = Box("lattice-software");
            software.AddToClassList("anchor-diag-software");
            body.Add(software);
            // a section of its own, on the panel's backing (with none the street showed through the list)
            Section(software, "14 14 0 0");
            // The column scrolls inside its own section, so the hardware link beside it stays still and the column's
            // rows end whole at its foot (task workspace item 1; boards RULES 4: "Field Scan Ping" was cut by the
            // modal's scroll). Tools reach its rows with scroll='lattice-software-scroll'.
            var column = new ScrollView(ScrollViewMode.Vertical) { name = "lattice-software-scroll", horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            column.AddToClassList("anchor-diag-software-scroll");
            software.Add(column);
            AnchorScrollFit.Attach(column);
            // keyboard focus is kept in view; a press is not (it would move the row from under the pointer before the release)
            column.RegisterCallback<FocusInEvent>(e => { if (!AnchorScrollFit.PointerHeld && e.target is VisualElement v && v != column.contentContainer && column.contentContainer.Contains(v)) { column.ScrollTo(v); column.schedule.Execute(() => AnchorScrollFit.SnapTop(column)).StartingIn(40); } });
            software = column.contentContainer;
            var capacity = Box("lattice-capacity");
            capacity.AddToClassList("anchor-diag-capacity");
            software.Add(capacity);
            Section(capacity, "10 0 10 0", "bg-raised");
            var capacityText = Box(null); capacityText.AddToClassList("anchor-diag-capacity-text"); capacity.Add(capacityText);
            Text(capacityText, "CAPACITY", "af-caption", "anchor-diag-caption");
            var valueRow = Box(null); valueRow.AddToClassList("anchor-diag-capacity-row"); capacityText.Add(valueRow);
            capacityValue = Text(valueRow, "", "af-display", "af-glow-white", "anchor-diag-capacity-value");
            capacityValue.name = "lattice-capacity-value";
            Text(valueRow, "NCU", "af-label", "anchor-diag-capacity-unit");
            var capacityBar = Box(null); capacityBar.AddToClassList("anchor-diag-capacity-bar"); capacity.Add(capacityBar);
            capacityMeter = new SegmentMeter { name = "lattice-capacity-meter", Animate = false, Gap = 3, pickingMode = PickingMode.Ignore };
            capacityMeter.Critical = 0; capacityMeter.Low = 0;
            capacityMeter.AddToClassList("anchor-diag-capacity-meter");
            capacityBar.Add(capacityMeter);
            capacityNote = Text(capacityBar, "", "af-caption", "anchor-diag-capacity-note");
            capacityNote.name = "lattice-capacity-note";
            var readouts = Box("lattice-readouts");
            readouts.AddToClassList("anchor-diag-readouts");
            software.Add(readouts);
            cpuValue = Readout(readouts, "CPU", "Lattice CPU speed: program cooldowns divide by it");
            rangeValue = Readout(readouts, "SENSOR RANGE", "How far the sensors and the scan program reach");
            costValue = Readout(readouts, "NANO COST", "Nano cost reduction on every program");
            sensorValue = Readout(readouts, "SENSORS", "Degraded with no survey software; Survey with Cartography; Tactical with the Tactical Sensor");
            var nano = Box("lattice-nano");
            nano.AddToClassList("anchor-diag-nano");
            software.Add(nano);
            Text(nano, "NANO CHARGE", "af-caption", "anchor-diag-caption", "anchor-diag-nano-caption");
            nanoMeter = new LineMeter { Thickness = 4, Tick = true, Animate = false };
            nanoMeter.Critical = 0; nanoMeter.Low = 0;
            nanoMeter.AddToClassList("anchor-diag-nano-meter");
            nano.Add(nanoMeter);
            nanoText = Text(nano, "", "af-data", "anchor-diag-nano-value");
            nanoText.name = "lattice-nano-charge";
            var headings = Box("lattice-module-headings");
            headings.AddToClassList("lattice-module-row");
            headings.AddToClassList("anchor-diag-row");
            headings.AddToClassList("anchor-diag-row--head");
            software.Add(headings);
            headings.Add(Spacer("anchor-diag-kind-icon"));
            Text(headings, "SOFTWARE · KIND · NCU", "af-caption", "lattice-module-title", "anchor-diag-name");
            Text(headings, "STATE", "af-caption", "lattice-module-state", "anchor-diag-state-head");
            Text(headings, "", "af-caption", "lattice-actions", "anchor-diag-actions");
            moduleList = Box("lattice-module-list");
            moduleList.AddToClassList("anchor-diag-list");
            software.Add(moduleList);
            result = Text(software, "", "af-caption", "anchor-diag-feedback");
            result.name = "lattice-feedback";
            var keysHead = Box(null); keysHead.AddToClassList("anchor-diag-heading"); software.Add(keysHead);
            Text(keysHead, "PROGRAM KEYS", "af-caption", "af-tone-cyan", "anchor-diag-heading-text");
            Text(keysHead, "Bind a loaded program, then a key", "af-caption", "af-wrap", "anchor-diag-heading-hint");
            hotkeys = Box("lattice-program-slots");
            hotkeys.AddToClassList("anchor-diag-keys");
            software.Add(hotkeys);
            for (int i = HotbarModel.FirstItemSlot; i <= HotbarModel.Slots; i++)
            {
                int slot = i;
                var button = new Button(() => Assign(slot)) { name = "lattice-hotbar-" + slot };
                button.AddToClassList("anchor-diag-key");
                var f = new CutFrame { Cut = 5, LineWeight = 1, Fill = "bg-cell" };
                f.AddToClassList("anchor-fill");
                f.AddToClassList("anchor-diag-key-frame");
                button.Add(f);
                Text(button, HotbarModel.Key(slot), "af-data", "anchor-diag-key-number");
                slotNames.Add(Text(button, "", "af-caption", "anchor-diag-key-name"));
                hotkeys.Add(button);
                slotButtons.Add(button);
            }
            var faultsHead = Box(null); faultsHead.AddToClassList("anchor-diag-heading"); software.Add(faultsHead);
            Text(faultsHead, "FAULTS", "af-caption", "af-tone-cyan", "anchor-diag-heading-text");
            faultList = Box("lattice-faults");
            faultList.AddToClassList("anchor-diag-faults");
            software.Add(faultList);
            // On the modal, not the document root: while a personal app is open the modal lives in the Anchor
            // workspace panel (24 Nov 2026), whose pointer events never reach the HUD document.
            modal.RegisterCallback<PointerUpEvent>(DropProgram, TrickleDown.TrickleDown);
            modal.RegisterCallback<PointerCancelEvent>(CancelProgramDrag, TrickleDown.TrickleDown);
            // At least the viewport's height, so the figure has room; taller content scrolls the modal (tools scroll it).
            var viewport = scroll.contentViewport;
            viewport.RegisterCallback<GeometryChangedEvent>(_ =>
            {
                float h = viewport.layout.height;
                // The page is the viewport's height exactly: the software column scrolls inside its section, so the
                // modal's own scroll has nothing to scroll (and no foot to cut).
                if (!float.IsNaN(h) && h > 1 && Mathf.Abs(home.style.minHeight.value.value - h) > .5f) { home.style.minHeight = h; home.style.height = h; home.style.maxHeight = h; }
                // The figure's column keeps the viewport's height: it stretched with the software list and centred the
                // figure below the fold (frames pages1b, 24 Nov 2026).
                if (!float.IsNaN(h) && h > 1 && Mathf.Abs(hardware.style.height.value.value - h) > .5f) hardware.style.height = h;
            });
        }

        // ---- small builders
        static VisualElement Box(string name) { var v = new VisualElement(); if (name != null) v.name = name; return v; }
        static VisualElement Spacer(string cls) { var v = new VisualElement { pickingMode = PickingMode.Ignore }; v.AddToClassList(cls); return v; }
        static Label Text(VisualElement host, string text, params string[] classes)
        {
            var l = new Label(text ?? "") { pickingMode = PickingMode.Ignore };
            foreach (var c in classes) if (!string.IsNullOrEmpty(c)) l.AddToClassList(c);
            host?.Add(l);
            return l;
        }
        static Button Act(VisualElement host, string name, string text, Action action)
        {
            var button = new Button(action) { name = name, text = text };
            host.Add(button);
            return button;
        }
        /// A kit button: a cut frame (tone from Anchor.uss by state) and a caption label.
        static Button KitButton(VisualElement host, string name, string label, Action action)
        {
            var b = new Button(action) { name = name };
            b.AddToClassList("anchor-diag-button");
            var f = new CutFrame { Cut = 5, LineWeight = 1, Fill = "bg-raised" };
            f.AddToClassList("anchor-fill");
            f.AddToClassList("anchor-diag-button-frame");
            b.Add(f);
            Text(b, label, "af-caption", "anchor-diag-button-label");
            host.Add(b);
            return b;
        }
        static void SetLabel(Button b, string text)
        {
            var l = b?.Q<Label>(className: "anchor-diag-button-label");
            if (l != null && l.text != text) l.text = text;
        }
        static void Set(Label l, string text) { if (l != null && l.text != (text ?? "")) l.text = text ?? ""; }
        static void Section(VisualElement host, string cuts, string fill = "bg-panel")
        {
            var f = new CutFrame { Cuts = cuts, Fill = fill, Tone = "cyan-dim", LineWeight = 1.5f };
            f.AddToClassList("anchor-section-frame");
            host.Insert(0, f);
        }
        static Label Readout(VisualElement host, string caption, string tooltip)
        {
            var cell = new VisualElement { tooltip = tooltip };
            cell.AddToClassList("anchor-diag-readout");
            host.Add(cell);
            Text(cell, caption, "af-caption", "anchor-diag-caption");
            return Text(cell, "", "af-data", "anchor-diag-readout-value");
        }
        static void Visibility(VisualElement e, bool on) => e.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;

        void SetHardwareView(bool hardware)
        {
            home.EnableInClassList("hardware-view", hardware);
            moduleTab.EnableInClassList("lattice-selected", !hardware);
            hardwareTab.EnableInClassList("lattice-selected", hardware);
        }

        /// The device changed (a new game or a load): one row per catalog entry.
        public void Bind(LatticeModel next)
        {
            device = next;
            moduleList.Clear(); rows.Clear(); states.Clear(); stateMarks.Clear(); moduleActions.Clear(); binds.Clear(); moduleKeys.Clear();
            program = null; dragging = null;
            if (device == null) return;
            foreach (var module in device.Modules)
            {
                var m = module;
                var row = Box("lattice-row-" + m.id);
                row.AddToClassList("lattice-module-row");
                row.AddToClassList("anchor-diag-row");
                row.tooltip = m.description;
                moduleList.Add(row);
                rows[m.id] = row;
                var kind = new AshfallIcon(m.kind == LatticeModuleKind.Program ? "terminal" : "module");
                kind.AddToClassList("anchor-diag-kind-icon");
                row.Add(kind);
                // the name over its kind and cost (one column: the row is about 420 units wide, and separate KIND and NCU
                // columns left the name none, first frame 24 Nov 2026)
                var nameColumn = Box(null); nameColumn.AddToClassList("anchor-diag-name-col"); nameColumn.pickingMode = PickingMode.Ignore; row.Add(nameColumn);
                Text(nameColumn, m.label, "af-label", "lattice-module-title", "anchor-diag-name");
                var sub = Box(null); sub.AddToClassList("anchor-diag-sub"); sub.pickingMode = PickingMode.Ignore; nameColumn.Add(sub);
                Text(sub, m.kind == LatticeModuleKind.Program ? "PROGRAM" : "MODULE", "af-caption", "anchor-diag-kind");
                Text(sub, m.capacityCost + " NCU", "af-caption", "lattice-cost", "anchor-diag-cost");
                var state = Box(null); state.AddToClassList("anchor-diag-state"); row.Add(state);
                var mark = new AshfallIcon("minus");
                mark.AddToClassList("anchor-diag-state-mark");
                state.Add(mark);
                stateMarks[m.id] = mark;
                states[m.id] = Text(state, "", "af-caption", "lattice-module-state", "anchor-diag-state-word");
                var actions = Box("lattice-actions-" + m.id);
                actions.AddToClassList("lattice-actions");
                actions.AddToClassList("anchor-diag-actions");
                row.Add(actions);
                moduleActions[m.id] = KitButton(actions, "lattice-action-" + m.id, "", () => Toggle(m));
                if (m.kind == LatticeModuleKind.Program)
                {
                    var bind = KitButton(actions, "lattice-bind-" + m.id, "Bind", () => SelectProgram(m.id));
                    bind.tooltip = "Select a hotbar key below, or drag Bind onto a key";
                    bind.RegisterCallback<PointerDownEvent>(e =>
                    {
                        if (e.button == 0 && device != null && device.Online(m.id)) dragging = m.id;
                    }, TrickleDown.TrickleDown);
                    // The button holds the pointer from the press (its Clickable), so the release reaches it alone and
                    // never the modal's DropProgram (review-2 P4): the drop onto a key is decided here.
                    bind.RegisterCallback<PointerUpEvent>(DropProgram, TrickleDown.TrickleDown);
                    binds[m.id] = bind;
                    var key = new KeyCap("") { pickingMode = PickingMode.Ignore };
                    key.AddToClassList("anchor-diag-bound-key");
                    actions.Add(key);
                    moduleKeys[m.id] = key;
                }
            }
        }

        /// The state changed: the last action's line and a half-made binding are cleared.
        public void StateChanged()
        {
            Set(result, "");
            dragging = null;
        }

        public void Refresh()
        {
            if (device == null) return;
            var ch = session.Character;
            int linked = 0;
            for (int i = 0; i < cores.Length; i++)
            {
                string slot = cores[i];
                string item = ch?.Equipped(slot);
                if (item != null) linked++;
                var port = ports[i];
                string name = item != null ? session.Shop?.Spec(item)?.name ?? item : "Not fitted";
                Set(port.Q<Label>(className: "anchor-diag-port-name"), name);
                float ncu = AnchorDiagnostics.CoreCapacity(ch, slot);
                Set(port.Q<Label>(className: "anchor-diag-port-ncu"), ncu > 0 ? "+" + ncu.ToString("0.#") + " NCU" : "");
                int total = ch != null && item != null ? ch.ModificationSockets(slot).Count : 0, filled = 0;
                for (int s = 0; s < total; s++) if (ch.InstalledModification(slot, s) != null) filled++;
                var pips = port.Q<SegmentMeter>(className: "anchor-diag-port-pips");
                if (pips != null)
                {
                    pips.style.display = total > 0 ? DisplayStyle.Flex : DisplayStyle.None;
                    if (total > 0)
                    {
                        pips.Segments = total;
                        pips.Value = filled > 0 ? filled / (float)total : .0001f;
                        pips.style.width = total * AnchorInventoryLayout.PipWidth + (total - 1) * AnchorInventoryLayout.PipGap;
                    }
                }
                // short: the port is 112-160 px wide; the pips beside it show the same count and the tooltip says it in words
                Set(port.Q<Label>(className: "anchor-diag-port-count"), total > 0 ? $"{filled}/{total}" : "");
                port.tooltip = CharacterSheet.CoreRole(slot) + ": " + name + (total > 0 ? $" · {filled} of {total} augmentation sockets filled" : "") + " · open on the Implants page";
                port.EnableInClassList("anchor-diag-port--empty", item == null);
            }
            Set(linkState, $"{linked} / {cores.Length} CORE UNITS FITTED");
            int used = device.CapacityUsed, max = device.CapacityMax;
            Set(capacityValue, $"{used} / {max}");
            capacityMeter.Segments = AnchorDiagnostics.CapacitySegments(max);
            capacityMeter.Value = max > 0 ? Mathf.Max(.0001f, Mathf.Clamp01(used / (float)max)) : .0001f;
            var faults = AnchorDiagnostics.Faults(device);
            int suspended = device.Modules.Count(m => m != null && AnchorDiagnostics.State(device, m.id) == AnchorDiagnostics.ModuleState.Suspended);
            Set(capacityNote, $"{Mathf.Max(0, max - used)} NCU FREE" + (suspended > 0 ? $"  ·  {suspended} SUSPENDED" : ""));
            capacityNote.EnableInClassList("anchor-diag-attention", suspended > 0);
            float cpu = ch != null ? ch.Stat("latticeCpuSpeed") : 1, cost = ch != null ? ch.Stat("nanoCostReduction") : 0;
            Set(cpuValue, "×" + cpu.ToString("0.00"));
            Set(rangeValue, device.SensorRange + " m");
            Set(costValue, cost > 0 ? "−" + (cost * 100).ToString("0.#") + " %" : "0 %");
            Set(sensorValue, AnchorDiagnostics.SensorMode(device));
            foreach (var module in device.Modules)
            {
                if (module == null || !rows.TryGetValue(module.id, out var row)) continue;
                var s = AnchorDiagnostics.State(device, module.id);
                Visibility(row, AnchorDiagnostics.Listed(device, module));
                row.EnableInClassList("anchor-diag-row--online", s == AnchorDiagnostics.ModuleState.Online);
                row.EnableInClassList("anchor-diag-row--suspended", s == AnchorDiagnostics.ModuleState.Suspended);
                row.EnableInClassList("anchor-diag-row--binding", program == module.id);
                Set(states[module.id], AnchorDiagnostics.StateWord(s));
                states[module.id].tooltip = device.Status(module.id);
                stateMarks[module.id].Icon = AnchorDiagnostics.StateGlyph(s);
                var action = moduleActions[module.id];
                SetLabel(action, AnchorDiagnostics.ActionLabel(s));
                action.tooltip = s == AnchorDiagnostics.ModuleState.NotInstalled ? module.description : device.Status(module.id);
                if (binds.TryGetValue(module.id, out var bind)) bind.SetEnabled(device.Online(module.id));
                if (moduleKeys.TryGetValue(module.id, out var key))
                {
                    int bound = session.Quickbar != null ? session.Quickbar.SlotOfProgram(module.id) : 0;
                    key.text = bound > 0 ? HotbarModel.Key(bound) : "";
                    key.style.display = bound > 0 ? DisplayStyle.Flex : DisplayStyle.None;
                    key.tooltip = bound > 0 ? "On hotbar " + HotbarModel.Key(bound) : "";
                }
            }
            var bar = session.Quickbar;
            for (int i = 0; i < slotButtons.Count; i++)
            {
                int slot = i + HotbarModel.FirstItemSlot;
                string prog = bar?.Program(slot), item = bar?.Item(slot);
                string name = prog != null ? device.Definition(prog)?.label ?? prog : item != null ? session.Shop?.Spec(item)?.name ?? item : "—";
                Set(slotNames[i], name);
                slotButtons[i].EnableInClassList("anchor-diag-key--program", prog != null);
                slotButtons[i].EnableInClassList("anchor-diag-key--item", item != null);
                slotButtons[i].tooltip = "Hotbar " + HotbarModel.Key(slot) + ": " + (prog != null ? name + " (program)" : item != null ? name + " (item; binding a program replaces it)" : "empty");
            }
            faultList.Clear();
            if (faults.Count == 0) Text(faultList, "No software suspended.", "af-caption", "anchor-diag-fault", "anchor-diag-fault--none");
            foreach (var f in faults)
            {
                var line = Box(null); line.AddToClassList("anchor-diag-fault-line"); faultList.Add(line);
                var mark = new AshfallIcon("warning") { Tone = "amber" };
                mark.AddToClassList("anchor-diag-fault-mark");
                line.Add(mark);
                Text(line, f, "af-caption", "af-wrap", "anchor-diag-fault");
            }
            RefreshPrograms();
            Layout();
        }

        /// The nano charge moves while Diagnostics is open (regeneration): read every frame, drawn on a whole-point change.
        public void Tick()
        {
            if (!combat && session.player) combat = session.player.GetComponent<PlayerCombat>();
            bool live = combat;
            Visibility(nanoMeter.parent, live);
            if (!live) return;
            int now = Mathf.FloorToInt(combat.Nano), max = Mathf.RoundToInt(Mathf.Max(1, combat.Stats.nanoMax));
            if (now == shownNano && max == shownNanoMax) return;
            shownNano = now; shownNanoMax = max;
            nanoMeter.Value = Mathf.Max(.001f, Mathf.Clamp01(now / (float)max));
            Set(nanoText, $"{now} / {max}");
        }

        /// The figure, the Lattice line, the core dots, the ports and their leaders for the map's size
        /// (AnatomyLayout.Arrange with the three core units, nothing reserved beside it).
        void Layout()
        {
            var size = map.contentRect.size;
            if (float.IsNaN(size.x) || size.x < 40 || size.y < 40) return;
            var slots = new List<(string id, AnatomyLayout.Anchor anchor)>();
            // All three ports in one column on the right, so the figure takes the rest of the section (with a port column
            // either side it was 54 units wide, first frames 24 Nov 2026).
            for (int i = 0; i < cores.Length; i++) { var a = AnatomyLayout.AnchorFor(true, cores[i], i, cores.Length); a.right = true; slots.Add((cores[i], a)); }
            bool large = CharacterSheet.LargerText(home);
            layout = AnatomyLayout.Arrange(slots, size.x, size.y, AnatomyLayout.ImageAspect, AnatomyLayout.FigureLeft, AnatomyLayout.FigureRight, large ? LargePortMetrics : PortMetrics);
            // centre the map's content in the column
            float dx = Mathf.Max(0, (size.x - layout.mapWidth) * .5f);
            var offset = new Vector2(dx, 0);
            mapOffset = offset;
            var r = layout.image;
            scan.style.position = Position.Absolute;
            scan.style.left = r.x + dx; scan.style.top = r.y; scan.style.width = r.width; scan.style.height = r.height;
            nodes.Clear();
            foreach (var part in AnatomyLayout.CorePath)
                if (AnatomyLayout.TryAnchor(true, part, out var a)) nodes[part] = offset + new Vector2(r.x + a.uv.x * r.width, r.y + a.uv.y * r.height);
            filament.SetNodes(nodes);
            for (int i = 0; i < cores.Length && i < layout.slots.Count; i++)
            {
                var p = layout.slots[i];
                var port = ports[i];
                port.style.position = Position.Absolute;
                port.style.left = p.box.x + dx; port.style.top = p.box.y; port.style.width = p.box.width; port.style.height = p.box.height;
                port.EnableInClassList("compact", layout.compact);
                portNodes[i].style.left = p.node.x + dx; portNodes[i].style.top = p.node.y;
                portLines[i].Route = p.Bent ? LeaderRoute.Elbow : LeaderRoute.Straight;
                portLines[i].SetPoints(p.leaderStart + offset, p.node + offset);
            }
        }

        void DropProgram(PointerUpEvent e)
        {
            if (dragging == null) return;
            string id = dragging;
            dragging = null;
            for (int i = 0; i < slotButtons.Count; i++)
                if (slotButtons[i].worldBound.Contains((Vector2)e.position))
                {
                    program = id;
                    Assign(i + HotbarModel.FirstItemSlot);
                    return;
                }
        }

        void CancelProgramDrag(PointerCancelEvent e) => dragging = null;

        void SelectProgram(string id)
        {
            program = id;
            Set(result, device.Online(id) ? "Choose a hotbar key for " + device.Definition(id).label + "." : device.Status(id));
            RefreshPrograms();
            Refresh();
        }
        void Assign(int slot)
        {
            if (device == null || program == null || !device.Online(program)) return;
            if (session.AssignProgram(slot, program))
            {
                Set(result, device.Definition(program).label + " assigned to " + HotbarModel.Key(slot) + ".");
                Refresh();
            }
        }
        void Toggle(LatticeModule module)
        {
            string reason;
            if (!device.Installed(module.id)) device.TryInstall(module.id, out reason);
            else device.TrySetEnabled(module.id, !device.Enabled(module.id), out reason);
            Set(result, reason);
            if (module.kind == LatticeModuleKind.Program && device.Online(module.id)) SelectProgram(module.id);
        }
        void RefreshPrograms()
        {
            bool ready = program != null && device != null && device.Online(program);
            foreach (var b in slotButtons) b.SetEnabled(ready);
            hotkeys.EnableInClassList("anchor-diag-keys--ready", ready);
        }

        public void Dispose()
        {
            modal.UnregisterCallback<PointerUpEvent>(DropProgram, TrickleDown.TrickleDown);
            modal.UnregisterCallback<PointerCancelEvent>(CancelProgramDrag, TrickleDown.TrickleDown);
        }
    }
}
