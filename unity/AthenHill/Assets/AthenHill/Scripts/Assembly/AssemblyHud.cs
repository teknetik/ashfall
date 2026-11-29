using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// What little interface the bench has (DESIGN.md decision 11: no panels for the core work). Built in code with its
    /// own stylesheet (Data/Assembly/AssemblyHud.uss) and the Ashfall design kit (boards a1-a9, RULES.md §§1, 2.2, 5):
    /// a key legend on first use, the action line, the live cue and gauge, a hold-to-abandon control, the way out,
    /// a pin toggle, a bit button, a target ring, and a stage line for detached QA jobs.
    /// Brann's captions use the shared #bark-caption strip with the .assembly-open plate look (RULES.md §5).
    public sealed class AssemblyHud
    {
        public const string SeenKey = "athen.assembly.legendSeen";

        public enum ActionKind { Normal, Recovery, Refused }

        /// The interface the bench keeps on screen, as rectangles of the 1920 x 1080 reference panel (x, y from the top left):
        /// what the camera must not put the work under. AssemblySightCheck tests every action against them.
        public static readonly Vector2 Reference = new Vector2(1920, 1080);

        public static readonly (string name, Rect rect)[] Covered =
        {
            ("the stage line", new Rect(28, 24, 470, 40)),
            ("the action line", new Rect(28, 66, 552, 88)),
            ("the cue line and gauge", new Rect(1000, 1004, 580, 62)),
            ("Field Notes", new Rect(1448, 16, 456, 132)),
            ("Brann's captions", new Rect(580, 68, 760, 84)),
            ("the way out", new Rect(28, 1010, 760, 44)),
            ("recipe pin", new Rect(798, 1010, 148, 44)),
            ("the pack-it-in control", new Rect(1588, 1010, 308, 44)),
        };

        /// Larger Text covered rectangles (boards/benches/SPEC.md 2.4, VERIFY-1 default #6): clears fixtures.lamp_head
        /// (y 157) under Brann's captions and fixtures.vise_screw (x 960, y 1012) beside the cue line.
        public static readonly (string name, Rect rect)[] CoveredLarger =
        {
            ("the stage line", new Rect(28, 24, 470, 40)),
            ("the action line", new Rect(28, 66, 552, 94)),
            ("Brann's captions", new Rect(580, 68, 760, 84)),
            ("Field Notes", new Rect(1360, 16, 544, 144)),
            ("the cue line and gauge", new Rect(1000, 1000, 580, 34)),
            ("the way out", new Rect(28, 1038, 920, 34)),
            ("recipe pin", new Rect(960, 1038, 192, 34)),
            ("the pack-it-in control", new Rect(1588, 1000, 308, 72)),
        };

        /// The name of the panel a reference-panel point is under, or null.
        public static string CoveredBy(Vector2 panelPoint) => CoveredBy(panelPoint, AshfallKit.LargerText);
        public static string CoveredBy(Vector2 panelPoint, bool largerText)
        {
            var table = largerText ? CoveredLarger : Covered;
            foreach (var c in table) if (c.rect.Contains(panelPoint)) return c.name;
            return null;
        }

        readonly VisualElement root, panel, legend, abandon, abandonFill, bit, target, guide, cueBox, gauge, gaugeBand, gaugeFill;
        readonly Label stage, action, cue, leave, abandonLabel, bitState, bitDo, targetLabel;
        readonly Button pin;

        // Kit visual children (restyling only — preserving all element names, bounds and interactions)
        readonly CutFrame stageFrame, actionFrame, cueFrame, gaugeBandFrame, pinFrame, abandonFrame, bitFrame;
        readonly VisualElement actionBar, actionTailRow, cueBar;
        readonly AshfallIcon actionIcon, actionTailEye, cueIcon, bitWheelIcon;
        readonly Label actionTextDisplay, actionTailLabel, cueTextDisplay, pinWordLabel, abandonRestLabel, abandonTopWord, abandonBottomWord, bitDoDisplay;
        readonly SegmentMeter actionTailSegs;
        readonly LineMeter gaugeMeter, abandonMeter;
        readonly KeyCap pinKeyCap, abandonKeyCap;
        readonly Bracket targetBracket;
        readonly VisualElement targetRing;

        CutFrame barkPlate;
        string lastBarkMeasured;
        bool lastBarkLarge;

        float legendLeft; bool shown;
        ActionKind actionKind = ActionKind.Normal;
        bool cueBelowBand;

        /// The pointer is holding the on-screen abandon control.
        public bool AbandonPressed { get; private set; }
        public bool LegendShown => legend.resolvedStyle.display == DisplayStyle.Flex;
        public string StageText => stage.text;
        public string ActionText => action.text;
        public string CueText => cue.style.display == DisplayStyle.Flex ? cue.text : "";
        /// The cue's tone as shown: "", "good", "warn" or "wrong" (QA).
        public string CueTone { get; private set; } = "";
        public bool GaugeShown => gauge.style.display == DisplayStyle.Flex;

        public AssemblyHud(VisualElement root, StyleSheet style, Action togglePin = null)
        {
            this.root = root;
            if (style && !root.styleSheets.Contains(style)) root.styleSheets.Add(style);

            panel = new VisualElement { name = "assembly-hud", pickingMode = PickingMode.Ignore };
            panel.AddToClassList("assembly-hud");
            panel.style.position = Position.Absolute; panel.style.left = 0; panel.style.top = 0; panel.style.right = 0; panel.style.bottom = 0;
            panel.style.display = DisplayStyle.None;

            // ---- Stage line (detached QA jobs only) ----
            stage = new Label { name = "assembly-stage", pickingMode = PickingMode.Ignore };
            stage.AddToClassList("assembly-stage"); stage.AddToClassList("af-caption"); stage.AddToClassList("af-tone-cyan"); stage.AddToClassList("af-glow-cyan");
            stageFrame = new CutFrame { Cuts = "6 0 6 0", LineWeight = AshfallTokens.Line.Hairline, Tone = "cyan-faint", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            stageFrame.AddToClassList("assembly-plate-frame");
            stage.Add(stageFrame);
            panel.Add(stage);

            // ---- Action line (top left, kept inside (28, 66, 552, 88/94)) ----
            guide = new VisualElement { name = "assembly-guide", pickingMode = PickingMode.Ignore };
            guide.AddToClassList("assembly-guide");
            panel.Add(guide);

            action = new Label { name = "assembly-action", pickingMode = PickingMode.Ignore };
            action.AddToClassList("assembly-action");
            action.style.display = DisplayStyle.None;
            actionFrame = new CutFrame { Cuts = "10 4 10 4", LineWeight = AshfallTokens.Line.Hairline, Tone = "cyan-dim", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            actionFrame.AddToClassList("assembly-plate-frame");
            action.Add(actionFrame);
            actionBar = new VisualElement { pickingMode = PickingMode.Ignore };
            actionBar.AddToClassList("assembly-action-bar");
            action.Add(actionBar);

            var actionBody = new VisualElement { pickingMode = PickingMode.Ignore };
            actionBody.AddToClassList("assembly-action-body");
            actionIcon = new AshfallIcon("mouse-left") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
            actionIcon.AddToClassList("assembly-action-icon");
            var actionCopy = new VisualElement { pickingMode = PickingMode.Ignore };
            actionCopy.AddToClassList("assembly-action-copy");
            actionTextDisplay = new Label { pickingMode = PickingMode.Ignore };
            actionTextDisplay.AddToClassList("af-body"); actionTextDisplay.AddToClassList("af-wrap"); actionTextDisplay.AddToClassList("af-tone-white"); actionTextDisplay.AddToClassList("af-glow-white"); actionTextDisplay.AddToClassList("assembly-action-text");
            actionTailRow = new VisualElement { pickingMode = PickingMode.Ignore };
            actionTailRow.AddToClassList("assembly-action-tail");
            actionTailRow.style.display = DisplayStyle.None;
            actionTailEye = new AshfallIcon("eye") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
            actionTailEye.AddToClassList("assembly-action-tail-icon");
            actionTailSegs = new SegmentMeter { Segments = 3, Gap = 2f, Value = 0f, Tone = "cyan", TrackTone = "cyan-faint", Low = 0f, Critical = 0f, Animate = false, Pulse = false, pickingMode = PickingMode.Ignore };
            actionTailSegs.AddToClassList("assembly-action-tail-segs");
            actionTailLabel = new Label { pickingMode = PickingMode.Ignore };
            actionTailLabel.AddToClassList("af-caption"); actionTailLabel.AddToClassList("af-tone-cyan"); actionTailLabel.AddToClassList("assembly-action-tail-label");
            actionTailRow.Add(actionTailEye); actionTailRow.Add(actionTailSegs); actionTailRow.Add(actionTailLabel);
            actionCopy.Add(actionTextDisplay); actionCopy.Add(actionTailRow);
            actionBody.Add(actionIcon); actionBody.Add(actionCopy);
            action.Add(actionBody);
            guide.Add(action);

            // ---- Live cue and gauge (bottom middle, inside (1000, 1004, 580, 62) / Larger (560, 1000, 1020, 34)) ----
            cueBox = new VisualElement { name = "assembly-cue-box", pickingMode = PickingMode.Ignore };
            cueBox.AddToClassList("assembly-cue-box");
            cueBox.style.display = DisplayStyle.None;
            cueFrame = new CutFrame { Cuts = "6 0 6 0", LineWeight = AshfallTokens.Line.Hairline, Tone = "cyan-dim", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            cueFrame.AddToClassList("assembly-plate-frame");
            cueBox.Add(cueFrame);
            cueBar = new VisualElement { pickingMode = PickingMode.Ignore };
            cueBar.AddToClassList("assembly-cue-bar");
            cueBox.Add(cueBar);

            cue = new Label { name = "assembly-cue", pickingMode = PickingMode.Ignore };
            cue.AddToClassList("assembly-cue"); cue.style.display = DisplayStyle.None;
            var cueRow = new VisualElement { pickingMode = PickingMode.Ignore };
            cueRow.AddToClassList("assembly-cue-row");
            cueIcon = new AshfallIcon("mouse-left") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
            cueIcon.AddToClassList("assembly-cue-icon");
            cueTextDisplay = new Label { pickingMode = PickingMode.Ignore };
            cueTextDisplay.AddToClassList("af-body"); cueTextDisplay.AddToClassList("af-face-text-600"); cueTextDisplay.AddToClassList("assembly-cue-text");
            cueRow.Add(cueIcon); cueRow.Add(cueTextDisplay);
            cue.Add(cueRow);
            cueBox.Add(cue);

            gauge = new VisualElement { name = "assembly-gauge", pickingMode = PickingMode.Ignore };
            gauge.AddToClassList("assembly-gauge"); gauge.style.display = DisplayStyle.None;
            gaugeMeter = new LineMeter
            {
                name = "assembly-gauge-meter",
                Value = 0f,
                Thickness = 6f,
                Tick = true,
                Animate = false,
                Tone = "white",
                TrackTone = "cyan-faint",
                TickTone = "white",
                Low = 0f,
                Critical = 0f,
                CriticalTone = "red",
                pickingMode = PickingMode.Ignore
            };
            gaugeMeter.AddToClassList("assembly-gauge-meter");
            gauge.Add(gaugeMeter);

            gaugeBand = new VisualElement { name = "assembly-gauge-band", pickingMode = PickingMode.Ignore };
            gaugeBand.AddToClassList("assembly-gauge-band");
            gaugeBandFrame = new CutFrame { Cut = 0f, LineWeight = AshfallTokens.Line.Hairline, Tone = "mint", Fill = "mint/0.33", pickingMode = PickingMode.Ignore };
            gaugeBandFrame.AddToClassList("assembly-plate-frame");
            gaugeBand.Add(gaugeBandFrame);
            gauge.Add(gaugeBand);

            // Legacy fill element kept in tree for QA/tests (hidden visually; LineMeter draws the fill + hatch).
            gaugeFill = new VisualElement { name = "assembly-gauge-fill", pickingMode = PickingMode.Ignore };
            gaugeFill.AddToClassList("assembly-gauge-fill");
            gauge.Add(gaugeFill);
            cueBox.Add(gauge);
            panel.Add(cueBox);

            // ---- First-use key legend (30 s, bottom left above way out; SPEC 2.3 & 2.4) ----
            legend = new VisualElement { name = "assembly-legend", pickingMode = PickingMode.Ignore };
            legend.AddToClassList("assembly-legend");
            var legendFrame = new CutFrame
            {
                Cuts = "12 4 12 4",
                LineWeight = AshfallTokens.Line.Regular,
                Tone = "cyan-dim",
                Fill = "bg-panel-deep",
                Marks = true,
                MarkLength = 12f,
                MarkTone = "cyan",
                pickingMode = PickingMode.Ignore
            };
            legendFrame.AddToClassList("assembly-plate-frame");
            legend.Add(legendFrame);

            var legendHead = new VisualElement { pickingMode = PickingMode.Ignore };
            legendHead.AddToClassList("assembly-legend-head");
            var legendBenchIcon = new AshfallIcon("bench") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
            legendBenchIcon.AddToClassList("assembly-legend-icon");
            var title = new Label("AT THE BENCH") { pickingMode = PickingMode.Ignore };
            title.AddToClassList("assembly-legend-title"); title.AddToClassList("af-label"); title.AddToClassList("af-tone-cyan");
            legendHead.Add(legendBenchIcon); legendHead.Add(title);
            legend.Add(legendHead);

            BuildLegendRows();
            panel.Add(legend);

            // ---- Way-out plate (bottom left, RULES 1.1 & 1.2) ----
            leave = new Label("A / E · Side-step  |  V · Turn vise  |  G · Reset view  |  H · Hint  |  Esc · Step back") { name = "assembly-leave", pickingMode = PickingMode.Ignore };
            leave.AddToClassList("assembly-leave");
            var leaveFrame = new CutFrame { Cuts = "6 0 6 0", LineWeight = AshfallTokens.Line.Hairline, Tone = "cyan-faint", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            leaveFrame.AddToClassList("assembly-plate-frame");
            leave.Add(leaveFrame);
            var leaveRow = new VisualElement { pickingMode = PickingMode.Ignore };
            leaveRow.AddToClassList("assembly-leave-row");
            leaveRow.Add(BenchUiKit.MakeHint("Side-step", false, "A", "E"));
            leaveRow.Add(BenchUiKit.MakeHint("Turn vise", false, "V"));
            leaveRow.Add(BenchUiKit.MakeHint("Reset view", false, "G"));
            leaveRow.Add(BenchUiKit.MakeHint("Hint", false, "H"));
            leaveRow.Add(BenchUiKit.MakeHint("Step back", false, "Esc"));
            leave.Add(leaveRow);
            panel.Add(leave);

            // ---- Recipe pin button (text kept as "Pin recipe · K" / "Unpin recipe · K" for check_steady_hands_bench.py!) ----
            pin = new Button(togglePin) { name = "assembly-pin", focusable = false };
            pin.AddToClassList("assembly-pin"); pin.style.display = DisplayStyle.None;
            pinFrame = new CutFrame { Cuts = "6 0 6 0", LineWeight = AshfallTokens.Line.Regular, Tone = "cyan-dim", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            pinFrame.AddToClassList("assembly-plate-frame");
            pin.Add(pinFrame);
            var pinRow = new VisualElement { pickingMode = PickingMode.Ignore };
            pinRow.AddToClassList("assembly-pin-row");
            pinKeyCap = BenchUiKit.MakeKeyCap("K");
            pinWordLabel = BenchUiKit.MakeHintWord("Pin recipe");
            pinRow.Add(pinKeyCap); pinRow.Add(pinWordLabel);
            pin.Add(pinRow);
            pin.RegisterCallback<PointerEnterEvent>(_ => { pinKeyCap.Tone = "cyan"; pinFrame.Tone = "cyan"; });
            pin.RegisterCallback<PointerLeaveEvent>(_ => { pinKeyCap.Tone = ""; pinFrame.Tone = "cyan-dim"; });
            panel.Add(pin);

            // ---- Pack-it-in (hold-to-abandon) control: cap first [Backspace] Hold · Pack it in, fill BEHIND lettering ----
            abandon = new VisualElement { name = "assembly-abandon" };
            abandon.AddToClassList("assembly-abandon");
            abandonFrame = new CutFrame { Cuts = "6 0 6 0", LineWeight = AshfallTokens.Line.Regular, Tone = "red-dim", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
            abandonFrame.AddToClassList("assembly-plate-frame");
            abandon.Add(abandonFrame);

            // Fill behind the lettering (SPEC 2.4 / board a7).
            abandonFill = new VisualElement { name = "assembly-abandon-fill", pickingMode = PickingMode.Ignore };
            abandonFill.AddToClassList("assembly-abandon-fill");
            abandon.Add(abandonFill);

            abandonLabel = new Label("Hold Backspace · Pack it in") { name = "assembly-abandon-label", pickingMode = PickingMode.Ignore };
            abandonLabel.AddToClassList("assembly-abandon-label");
            var abandonRow = new VisualElement { pickingMode = PickingMode.Ignore };
            abandonRow.AddToClassList("assembly-abandon-row");
            abandonKeyCap = BenchUiKit.MakeKeyCap("Backspace");
            abandonRestLabel = BenchUiKit.MakeHintWord("Hold · Pack it in");
            abandonRestLabel.AddToClassList("assembly-abandon-inline");
            // Larger Text stacked layout (board a9): "[Backspace] Hold" over "Pack it in".
            abandonTopWord = BenchUiKit.MakeHintWord("Hold");
            abandonTopWord.AddToClassList("assembly-abandon-stacked");
            abandonBottomWord = BenchUiKit.MakeHintWord("Pack it in");
            abandonBottomWord.AddToClassList("assembly-abandon-stacked-bottom");

            var abandonTop = new VisualElement { pickingMode = PickingMode.Ignore };
            abandonTop.AddToClassList("assembly-abandon-top");
            abandonTop.Add(abandonKeyCap);
            abandonTop.Add(abandonRestLabel);
            abandonTop.Add(abandonTopWord);
            abandonRow.Add(abandonTop);
            abandonRow.Add(abandonBottomWord);
            abandonLabel.Add(abandonRow);
            abandon.Add(abandonLabel);

            abandonMeter = new LineMeter
            {
                name = "assembly-abandon-meter",
                Value = 0f,
                Thickness = 3f,
                Tick = false,
                Animate = false,
                Tone = "red",
                TrackTone = "red-dim/0.4",
                Low = 0f,
                Critical = 0f,
                pickingMode = PickingMode.Ignore
            };
            abandonMeter.AddToClassList("assembly-abandon-meter");
            abandonMeter.style.display = DisplayStyle.None;
            abandon.Add(abandonMeter);

            abandon.RegisterCallback<PointerDownEvent>(e => { AbandonPressed = true; abandon.CapturePointer(e.pointerId); e.StopPropagation(); });
            abandon.RegisterCallback<PointerUpEvent>(e => { AbandonPressed = false; if (abandon.HasPointerCapture(e.pointerId)) abandon.ReleasePointer(e.pointerId); });
            abandon.RegisterCallback<PointerCaptureOutEvent>(_ => AbandonPressed = false);
            abandon.RegisterCallback<PointerEnterEvent>(_ => { abandonKeyCap.Tone = "cyan"; });
            abandon.RegisterCallback<PointerLeaveEvent>(_ => { abandonKeyCap.Tone = ""; });
            panel.Add(abandon);

            // ---- Bit button (transient, bottom middle, SPEC 2.4 / board a5) ----
            bit = new VisualElement { name = "assembly-bit", pickingMode = PickingMode.Ignore };
            bit.AddToClassList("assembly-bit"); bit.style.display = DisplayStyle.None;
            bitFrame = new CutFrame { Cut = 8f, LineWeight = AshfallTokens.Line.Focus, Tone = "amber", Fill = "bg-panel-deep", pickingMode = PickingMode.Ignore };
            bitFrame.AddToClassList("assembly-plate-frame");
            bit.Add(bitFrame);

            bitState = new Label { name = "assembly-bit-state", pickingMode = PickingMode.Ignore };
            bitState.AddToClassList("assembly-bit-state"); bitState.AddToClassList("af-caption");
            bit.Add(bitState);

            bitDo = new Label { name = "assembly-bit-do", pickingMode = PickingMode.Ignore };
            bitDo.AddToClassList("assembly-bit-do");
            var bitDoRow = new VisualElement { pickingMode = PickingMode.Ignore };
            bitDoRow.AddToClassList("assembly-bit-do-row");
            bitWheelIcon = BenchUiKit.MakeMouseIcon("mouse-wheel", "amber-text");
            bitDoDisplay = new Label { pickingMode = PickingMode.Ignore };
            bitDoDisplay.AddToClassList("af-value"); bitDoDisplay.AddToClassList("af-tone-white"); bitDoDisplay.AddToClassList("assembly-bit-do-text");
            bitDoRow.Add(bitWheelIcon); bitDoRow.Add(bitDoDisplay);
            bitDo.Add(bitDoRow);
            bit.Add(bitDo);
            panel.Add(bit);

            // ---- Target ring (transient, Bracket 16 / 2 / amber halo + 6px diamond + label strip, board a4) ----
            target = new VisualElement { name = "assembly-target", pickingMode = PickingMode.Ignore };
            target.AddToClassList("assembly-target"); target.style.display = DisplayStyle.None;
            targetBracket = new Bracket { Length = 16f, LineWeight = AshfallTokens.Line.Emphasis, Tone = "amber", Halo = true, pickingMode = PickingMode.Ignore };
            targetBracket.AddToClassList("assembly-target-bracket");
            targetRing = new VisualElement { name = "assembly-target-ring", pickingMode = PickingMode.Ignore };
            targetRing.AddToClassList("assembly-target-ring");
            targetRing.style.display = DisplayStyle.None;
            var diamond = new VisualElement { pickingMode = PickingMode.Ignore };
            diamond.AddToClassList("assembly-target-diamond");
            target.Add(targetBracket);
            target.Add(targetRing);
            target.Add(diamond);

            targetLabel = new Label { name = "assembly-target-label", pickingMode = PickingMode.Ignore };
            targetLabel.AddToClassList("assembly-target-label"); targetLabel.AddToClassList("af-label"); targetLabel.AddToClassList("af-tone-amber-text");
            target.Add(targetLabel);
            panel.Add(target);

            root.Add(panel);
        }

        void BuildLegendRows()
        {
            // SPEC 2.3 & 2.4: 13 rows keeping the game's input words beside mouse icons and KeyCaps.
            AddLegendRow("pick up, put down, use", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-left")); c.Add(BenchUiKit.MakeHintWord("Left button")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("Space")); });
            AddLegendRow("work a tool", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-left")); c.Add(BenchUiKit.MakeHintWord("Hold, and move")); });
            AddLegendRow("turn what you hold", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-wheel")); c.Add(BenchUiKit.MakeHintWord("Wheel")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("Q")); c.Add(BenchUiKit.MakeHintSep(",")); c.Add(BenchUiKit.MakeKeyCap("Shift")); c.Add(BenchUiKit.MakeHintSep("+")); c.Add(BenchUiKit.MakeKeyCap("Q")); });
            AddLegendRow("flip it, or change the bit", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-wheel")); c.Add(BenchUiKit.MakeHintWord("Middle button")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("R")); });
            AddLegendRow("put the tool back", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-right")); c.Add(BenchUiKit.MakeHintWord("Right click")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("X")); });
            AddLegendRow("look round", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-right")); c.Add(BenchUiKit.MakeHintWord("Hold right")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("Shift")); c.Add(BenchUiKit.MakeHintSep("+")); AddArrowPair(c, "←", "→"); });
            AddLegendRow("step sideways along the bench", c => { var a = BenchUiKit.MakeKeyCap("A"); a.AddToClassList("bench-keycap--pair"); c.Add(a); c.Add(BenchUiKit.MakeKeyCap("E")); });
            AddLegendRow("square up the view and the vise", c => { c.Add(BenchUiKit.MakeKeyCap("G")); });
            AddLegendRow("turn the vise, any time", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-left")); c.Add(BenchUiKit.MakeHintWord("Drag it")); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("V")); c.Add(BenchUiKit.MakeHintSep("+")); c.Add(BenchUiKit.MakeHintWord("mouse")); });
            AddLegendRow("move in on the work", c => { c.Add(BenchUiKit.MakeMouseIcon("mouse-wheel")); c.Add(BenchUiKit.MakeHintWord("Wheel")); c.Add(BenchUiKit.MakeHintSep("/")); var z = BenchUiKit.MakeKeyCap("Z"); z.AddToClassList("bench-keycap--pair"); c.Add(z); c.Add(BenchUiKit.MakeKeyCap("C")); });
            AddLegendRow("move between things", c => { AddArrowPair(c, "←", "→", "↑", "↓"); c.Add(BenchUiKit.MakeHintSep("/")); c.Add(BenchUiKit.MakeKeyCap("Tab")); });
            AddLegendRow("a hint", c => { c.Add(BenchUiKit.MakeKeyCap("H")); });
            AddLegendRow("step back, the job keeps", c => { c.Add(BenchUiKit.MakeKeyCap("Esc")); });
        }

        void AddLegendRow(string what, Action<VisualElement> buildKeys)
        {
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.AddToClassList("assembly-legend-row");
            var k = new VisualElement { pickingMode = PickingMode.Ignore };
            k.AddToClassList("assembly-legend-keys");
            buildKeys(k);
            var w = new Label(what) { pickingMode = PickingMode.Ignore };
            w.AddToClassList("assembly-legend-what"); w.AddToClassList("af-body"); w.AddToClassList("af-tone-white");
            row.Add(k); row.Add(w);
            legend.Add(row);
        }

        static void AddArrowPair(VisualElement c, params string[] arrows)
        {
            for (int i = 0; i < arrows.Length; i++)
            {
                var cap = BenchUiKit.MakeKeyCap(arrows[i]);
                if (i < arrows.Length - 1) cap.AddToClassList("bench-keycap--pair");
                c.Add(cap);
            }
        }

        /// The bit button: what is fitted and, when it is the wrong one, how to change it. Null state hides it.
        public void SetBit(string state, string change)
        {
            bit.style.display = state == null ? DisplayStyle.None : DisplayStyle.Flex;
            if (state == null) return;
            bitState.text = state;
            bitDo.text = change ?? "";
            bitDoDisplay.text = change ?? "";
            bitDo.style.display = change == null ? DisplayStyle.None : DisplayStyle.Flex;
            bool fitted = change == null;
            bit.EnableInClassList("assembly-bit--fitted", fitted);
            bitFrame.Tone = fitted ? "mint" : "amber";
            bitWheelIcon.Tone = fitted ? "mint" : "amber-text";
        }

        public bool PointerOnBitButton(Vector2 screen)
        {
            if (!shown || root.panel == null || bit.resolvedStyle.display != DisplayStyle.Flex || bitDo.resolvedStyle.display != DisplayStyle.Flex) return false;
            return bit.worldBound.Contains(RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(screen.x, Screen.height - screen.y)));
        }

        /// A ring round a target too small to find, at a screen point (bottom-left origin).
        public void SetTarget(Vector2 screen, string text, bool still, bool cyanCircle = false)
        {
            if (root.panel == null) return;
            bool wasHidden = target.style.display == DisplayStyle.None;
            var at = panel.WorldToLocal(RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(screen.x, Screen.height - screen.y)));
            float size = still || AshfallMotion.ReducedMotion ? 64 : 64 + 7 * Mathf.Sin(Time.unscaledTime * 5);
            target.style.width = target.style.height = size;
            target.style.left = at.x - size * .5f; target.style.top = at.y - size * .5f;
            target.EnableInClassList("assembly-target--cyan", cyanCircle);
            targetBracket.Tone = cyanCircle ? "cyan-bright" : "amber";
            targetRing.style.display = cyanCircle ? DisplayStyle.Flex : DisplayStyle.None;
            targetLabel.text = text;
            target.style.display = DisplayStyle.Flex;
            if (wasHidden) targetBracket.PlayLock();
        }
        public void ClearTarget() { target.style.display = DisplayStyle.None; }

        public void Show(bool on, bool firstUse = false)
        {
            shown = on; AbandonPressed = false;
            panel.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            root.EnableInClassList("assembly-open", on);
            if (on)
            {
                EnsureBarkPlate();
                UpdateBarkPlateWidth();
                legendLeft = firstUse ? 30 : 0;
                legend.style.display = legendLeft > 0 ? DisplayStyle.Flex : DisplayStyle.None;
                SetAbandon(0);
            }
        }

        public void ShowLegend(float seconds) { legendLeft = Mathf.Max(legendLeft, seconds); if (shown) legend.style.display = DisplayStyle.Flex; }
        public void HideLegend() { legendLeft = 0; legend.style.display = DisplayStyle.None; }

        /// The stage line; empty hides it (the journal's Field Notes line carries the stage in a real job).
        public void SetStage(string text) { stage.text = text ?? ""; stage.style.display = string.IsNullOrEmpty(text) ? DisplayStyle.None : DisplayStyle.Flex; }

        /// The action line: what to do now, with recovery / refused state marks and optional tail row.
        public void SetAction(string text) => SetAction(text, InferActionKind(text));

        public void SetAction(string text, ActionKind kind)
        {
            text ??= "";
            bool show = !string.IsNullOrEmpty(text);
            if (action.text == text && (action.style.display == DisplayStyle.Flex) == show && actionKind == kind) return;
            action.text = text;
            actionKind = kind;
            action.style.display = show ? DisplayStyle.Flex : DisplayStyle.None;
            if (!show) return;

            action.EnableInClassList("assembly-action--recovery", kind == ActionKind.Recovery);
            action.EnableInClassList("assembly-action--refused", kind == ActionKind.Refused);
            bool amber = kind != ActionKind.Normal;
            actionFrame.Tone = amber ? "amber-dim" : "cyan-dim";
            actionIcon.Icon = kind == ActionKind.Refused ? "warning" : kind == ActionKind.Recovery ? "modify" : "mouse-left";
            actionIcon.Tone = amber ? "amber" : "cyan";

            // Split tail off "  ·  " (camera move or counted step) while keeping full text on action.text.
            int sep = text.IndexOf("  ·  ", StringComparison.Ordinal);
            if (sep > 0)
            {
                actionTextDisplay.text = text.Substring(0, sep);
                string tail = text.Substring(sep + 5).Trim();
                actionTailLabel.text = tail;
                actionTailRow.style.display = DisplayStyle.Flex;
                if (TryParseLeftCount(tail, out int left))
                {
                    int total = Math.Max(left, AssemblySession.Current?.Next?.action.count ?? left);
                    actionTailEye.style.display = DisplayStyle.None;
                    actionTailSegs.style.display = DisplayStyle.Flex;
                    actionTailSegs.Segments = Math.Clamp(total, 1, 8);
                    actionTailSegs.Value = total > 0 ? Mathf.Clamp01((float)(total - left) / total) : 0f;
                    actionTailSegs.style.width = actionTailSegs.Segments * 16f + Math.Max(0, actionTailSegs.Segments - 1) * 2f;
                }
                else
                {
                    actionTailEye.style.display = DisplayStyle.Flex;
                    actionTailSegs.style.display = DisplayStyle.None;
                }
            }
            else
            {
                actionTextDisplay.text = text;
                actionTailRow.style.display = DisplayStyle.None;
            }
        }

        static ActionKind InferActionKind(string text)
        {
            if (string.IsNullOrEmpty(text)) return ActionKind.Normal;
            var cur = AssemblySession.Current;
            if (text.StartsWith("Wrong bit", StringComparison.Ordinal) || (cur && cur.BitWanted() != null)) return ActionKind.Refused;
            if (cur && cur.Next is { } next && next.step.recovery) return ActionKind.Recovery;
            return ActionKind.Normal;
        }

        static bool TryParseLeftCount(string tail, out int left)
        {
            left = 0;
            if (string.IsNullOrEmpty(tail) || !tail.EndsWith(" left", StringComparison.Ordinal)) return false;
            return int.TryParse(tail.Substring(0, tail.Length - 5).Trim(), out left);
        }

        /// The live cue under the action line (bottom middle). Tone "" (plain), "good", "warn" or "wrong".
        public void SetCue(string text, string tone)
        {
            text ??= ""; tone ??= "";
            if (cue.text != text) { cue.text = text; cueTextDisplay.text = text; }
            bool showCue = text != "";
            cue.style.display = showCue ? DisplayStyle.Flex : DisplayStyle.None;
            UpdateCueBoxVisibility();
            if (tone != CueTone)
            {
                foreach (var t in new[] { "good", "warn", "wrong" })
                {
                    cue.EnableInClassList("assembly-cue--" + t, t == tone);
                    cueBox.EnableInClassList("assembly-cue--" + t, t == tone);
                }
                CueTone = tone;
            }
            ApplyCueVisuals();
        }

        /// The gauge: a reading 0-1 with the band that is right marked on it; value below 0 hides it.
        public void SetGauge(float value, float lo, float hi)
        {
            bool on = value >= 0;
            gauge.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            UpdateCueBoxVisibility();
            bool below = on && hi > lo && value < lo;
            if (below != cueBelowBand)
            {
                cueBelowBand = below;
                cue.EnableInClassList("assembly-cue--below", below);
                cueBox.EnableInClassList("assembly-cue--below", below);
                ApplyCueVisuals();
            }
            if (!on) return;

            float v = Mathf.Clamp01(value); lo = Mathf.Clamp01(lo); hi = Mathf.Clamp01(Mathf.Max(lo, hi));
            gaugeFill.style.width = Length.Percent(v * 100);
            gaugeBand.style.left = Length.Percent(lo * 100); gaugeBand.style.width = Length.Percent((hi - lo) * 100);
            gaugeBand.style.display = hi > lo ? DisplayStyle.Flex : DisplayStyle.None;

            bool inside = hi > lo && value >= lo && value <= hi;
            bool over = hi > lo && value > hi;
            gauge.EnableInClassList("assembly-gauge--in", inside);
            gauge.EnableInClassList("assembly-gauge--over", over);

            // Drive kit LineMeter: white below, mint inside, red + critical hatch when over!
            gaugeMeter.Value = v;
            gaugeMeter.WarnHigh = over;
            gaugeMeter.Critical = over ? 0f : 0f; // when WarnHigh=true and Critical=0, MeterLevel becomes Critical -> hatched red!
            if (!over) { gaugeMeter.Low = 0f; gaugeMeter.Critical = 0f; }
            gaugeMeter.Tone = inside ? "mint" : "white";
            gaugeMeter.TickTone = inside ? "mint" : "white";
        }

        void UpdateCueBoxVisibility()
        {
            bool visible = cue.style.display == DisplayStyle.Flex || gauge.style.display == DisplayStyle.Flex;
            cueBox.style.display = visible ? DisplayStyle.Flex : DisplayStyle.None;
        }

        void ApplyCueVisuals()
        {
            // SPEC 2.2 & 2.4: while gauge is below band, cue uses plain look (mouse-left cyan, white text) while keeping CueTone for QA.
            string effective = cueBelowBand && CueTone == "warn" ? "" : CueTone;
            switch (effective)
            {
                case "good":
                    cueFrame.Tone = "mint";
                    cueIcon.Icon = "check"; cueIcon.Tone = "mint";
                    break;
                case "warn":
                    cueFrame.Tone = "amber";
                    cueIcon.Icon = "warning"; cueIcon.Tone = "amber";
                    break;
                case "wrong":
                    cueFrame.Tone = "red";
                    cueIcon.Icon = "critical"; cueIcon.Tone = "red";
                    break;
                default:
                    cueFrame.Tone = "cyan-dim";
                    cueIcon.Icon = "mouse-left"; cueIcon.Tone = "cyan";
                    break;
            }
        }

        public void SetPin(bool available, bool pinned)
        {
            pin.text = pinned ? "Unpin recipe · K" : "Pin recipe · K";
            pinWordLabel.text = pinned ? "Unpin recipe" : "Pin recipe";
            pin.EnableInClassList("assembly-pin--pinned", pinned);
            pin.style.display = available ? DisplayStyle.Flex : DisplayStyle.None;
        }

        public void SetAbandon(float progress01)
        {
            float p = Mathf.Clamp01(progress01);
            bool held = p > 0f;
            abandonFill.style.width = Length.Percent(p * 100);
            abandon.EnableInClassList("assembly-abandon--held", held);
            abandonFrame.Tone = held ? "red" : "red-dim";
            abandonFrame.LineWeight = held ? AshfallTokens.Line.Emphasis : AshfallTokens.Line.Regular;
            abandonKeyCap.Tone = held ? "white" : "";
            abandonMeter.style.display = held ? DisplayStyle.Flex : DisplayStyle.None;
            abandonMeter.Value = p;
        }

        /// RULES.md §5: Ensures #bark-caption has a CutFrame plate child for the .assembly-open bench look.
        void EnsureBarkPlate()
        {
            if (barkPlate != null) return;
            var bark = root?.Q("bark-caption");
            if (bark == null) return;
            var existing = bark.Q<CutFrame>(className: "bark-plate");
            if (existing != null) { barkPlate = existing; return; }
            barkPlate = new CutFrame
            {
                name = "bark-plate",
                Cut = 8f,
                LineWeight = AshfallTokens.Line.Hairline,
                Tone = "amber-dim/0.7",
                Fill = "bg-panel",
                pickingMode = PickingMode.Ignore
            };
            barkPlate.AddToClassList("bark-plate");
            bark.Insert(0, barkPlate);
        }

        /// RULES.md §5: Sizes bark-plate to min(w + 64, 760) from the rendered #bark-text width, centred on x 960.
        void UpdateBarkPlateWidth()
        {
            if (barkPlate == null || root?.panel == null) return;
            var bark = root.Q("bark-caption");
            if (bark == null || bark.style.display == DisplayStyle.None) return;
            var textEl = bark.Q<Label>("bark-text");
            if (textEl == null) return;
            string t = textEl.text ?? "";
            bool large = AshfallKit.LargerText;
            if (t == lastBarkMeasured && large == lastBarkLarge) return;
            lastBarkMeasured = t; lastBarkLarge = large;
            var measured = textEl.MeasureTextSize(t, 720f, VisualElement.MeasureMode.AtMost, 0f, VisualElement.MeasureMode.Undefined);
            float w = float.IsNaN(measured.x) || measured.x <= 0f ? 320f : Mathf.Min(measured.x + 64f, 760f);
            barkPlate.style.width = w;
            barkPlate.style.left = (760f - w) * 0.5f;
        }

        public void Tick(float dt)
        {
            if (!shown) return;
            EnsureBarkPlate();
            UpdateBarkPlateWidth();
            if (legendLeft <= 0) return;
            legendLeft -= dt;
            if (legendLeft <= 0) legend.style.display = DisplayStyle.None;
        }

        /// True when the pointer is over the abandon control or pin button (the bench must not take that click).
        public bool PointerOnControl(Vector2 screen)
        {
            if (!shown || root.panel == null) return false;
            var p = RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(screen.x, Screen.height - screen.y));
            return abandon.worldBound.Contains(p) || (pin.resolvedStyle.display == DisplayStyle.Flex && pin.worldBound.Contains(p));
        }

        public void Dispose() { Show(false); panel.RemoveFromHierarchy(); }
    }
}
