using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
    /// The bark subtitle: one element, two looks (boards/RULES.md section 5, BOARDS/conversation/SPEC.md 2.2).
    /// In play (Lattice): soft elliptical falloff sized to the line and a directional chevron when the speaker is off
    /// screen; no plate. At a bench (.assembly-open): the CutFrame plate sized to the line, no falloff and no chevrons.
    /// Kept apart from the radio caption under the compass and the notice on the right, and never written to the
    /// communications feed. Uses #bark-caption from CityHUD.uxml; builds the same tree under #hud when absent.
    public sealed class BarkCaptionView
    {
        public const float StripWidth = 760f, FalloffMargin = 200f, PlatePad = 64f;
        readonly VisualElement box, falloff;
        readonly CutFrame plate;
        readonly Label speaker, line;
        AshfallTween fadeTween;
        int currentSide;

        BarkCaptionView(VisualElement box, VisualElement falloff, CutFrame plate, Label speaker, Label line)
        {
            this.box = box; this.falloff = falloff; this.plate = plate; this.speaker = speaker; this.line = line;
            if (falloff != null) falloff.style.backgroundImage = new StyleBackground(OcularTextures.BarkFalloffTexture());
            line.RegisterCallback<GeometryChangedEvent>(_ => { if (box.style.display == DisplayStyle.Flex) Measure(); });
        }

        public static BarkCaptionView Bind(VisualElement root)
        {
            if (root == null) return null;
            var box = root.Q("bark-caption");
            if (box == null)
            {
                var hud = root.Q("hud"); if (hud == null) return null;
                box = new VisualElement { name = "bark-caption", pickingMode = PickingMode.Ignore };
                hud.Add(box);
            }
            box.pickingMode = PickingMode.Ignore;
            var falloff = box.Q("bark-falloff");
            if (falloff == null)
            {
                falloff = new VisualElement { name = "bark-falloff", pickingMode = PickingMode.Ignore };
                falloff.AddToClassList("bark-falloff");
                box.Insert(0, falloff);
            }
            var plate = box.Q<CutFrame>("bark-plate");
            if (plate == null)
            {
                plate = new CutFrame { name = "bark-plate", Cut = 8, LineWeight = 1, Tone = "amber-dim/0.7", Fill = "bg-panel", pickingMode = PickingMode.Ignore };
                plate.AddToClassList("bark-plate");
                box.Insert(Mathf.Min(1, box.childCount), plate);
            }
            var head = box.Q("bark-head");
            var who = box.Q<Label>("bark-speaker");
            if (head == null)
            {
                head = new VisualElement { name = "bark-head", pickingMode = PickingMode.Ignore };
                head.AddToClassList("bark-head");
                var left = new AshfallIcon("back") { name = "bark-chevron-left", Tone = "amber-text", Halo = true, pickingMode = PickingMode.Ignore };
                left.AddToClassList("bark-chevron"); left.AddToClassList("bark-chevron--left");
                if (who == null) who = new Label { name = "bark-speaker", pickingMode = PickingMode.Ignore };
                else who.RemoveFromHierarchy();
                var right = new AshfallIcon("forward") { name = "bark-chevron-right", Tone = "amber-text", Halo = true, pickingMode = PickingMode.Ignore };
                right.AddToClassList("bark-chevron"); right.AddToClassList("bark-chevron--right");
                head.Add(left); head.Add(who); head.Add(right);
                box.Insert(Mathf.Min(2, box.childCount), head);
            }
            var what = box.Q<Label>("bark-text");
            if (what == null) { what = new Label { name = "bark-text", pickingMode = PickingMode.Ignore }; box.Add(what); }
            if (who == null) return null;
            who.AddToClassList("bark-speaker"); what.AddToClassList("bark-text");
            who.AddToClassList("af-caption"); what.AddToClassList("af-body");
            box.style.display = DisplayStyle.None;
            return new BarkCaptionView(box, falloff, plate, who, what);
        }

        public bool Visible => box.resolvedStyle.display == DisplayStyle.Flex;
        public string Text => box.style.display == DisplayStyle.Flex ? line.text : null;
        public int Side => currentSide;

        public void Show(string who, string text) => Show(who, text, 0);

        public void Show(string who, string text, int side)
        {
            bool wasHidden = box.style.display != DisplayStyle.Flex;
            speaker.text = (who ?? "").ToUpperInvariant();
            line.text = text ?? "";
            SetSide(side);
            box.style.display = DisplayStyle.Flex;
            Measure();
            if (box.panel != null) box.schedule.Execute(Measure);
            if (wasHidden && box.panel != null)
            {
                fadeTween ??= new AshfallTween(box, t => box.style.opacity = t, () => box.style.opacity = StyleKeyword.Null);
                fadeTween.Play(AshfallTokens.Motion.NoticeIn);
            }
        }

        public void SetSide(int side)
        {
            int clamped = side < 0 ? -1 : side > 0 ? 1 : 0;
            currentSide = clamped;
            box.EnableInClassList("bark-side-left", clamped < 0);
            box.EnableInClassList("bark-side-right", clamped > 0);
        }

        public void Hide()
        {
            fadeTween?.Stop();
            box.style.opacity = StyleKeyword.Null;
            if (box.style.display != DisplayStyle.None) box.style.display = DisplayStyle.None;
        }

        /// Measures the line width once per Show (RULES 5) to size both the in-play falloff and the bench CutFrame plate.
        public static void ComputeWidths(float measuredWidth, out float falloffInset, out float plateWidth, out float plateLeft)
        {
            float w = Mathf.Clamp(Mathf.Ceil(measuredWidth), 40f, StripWidth);
            falloffInset = (StripWidth - w) * .5f - FalloffMargin;
            plateWidth = Mathf.Min(w + PlatePad, StripWidth);
            plateLeft = (StripWidth - plateWidth) * .5f;
        }

        void Measure()
        {
            string t = line.text ?? "";
            float w = line.panel != null ? line.MeasureTextSize(t, StripWidth, VisualElement.MeasureMode.AtMost, 0, VisualElement.MeasureMode.Undefined).x : 0;
            if (float.IsNaN(w) || w <= 1f) w = Mathf.Clamp(t.Length * 10f, 80f, StripWidth);
            ComputeWidths(w, out float inset, out float plateW, out float plateL);
            if (falloff != null) { falloff.style.left = inset; falloff.style.right = inset; }
            if (plate != null) { plate.style.width = plateW; plate.style.left = plateL; }
        }
    }
}
