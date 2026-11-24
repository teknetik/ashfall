using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    internal static class LatticePanelLayout
    {
        /// A vertical ScrollView gives its content unbounded height. A viewport-sized app
        /// needs an explicit height so its own scroll regions can fill the available space.
        public static void FillModalViewport(VisualElement hud, VisualElement app)
        {
            var viewport = hud.Q<ScrollView>("modal-scroll")?.contentViewport;
            if (viewport == null || app == null) return;

            float applied = 0;
            void Fit()
            {
                float height = viewport.layout.height;
                if (float.IsNaN(height) || height < 1 || Mathf.Abs(height - applied) < .5f) return;
                applied = height;
                app.style.height = height;
            }

            app.style.flexShrink = 0;
            viewport.RegisterCallback<GeometryChangedEvent>(_ => Fit());
            app.RegisterCallback<AttachToPanelEvent>(_ => Fit());
            Fit();
        }
    }
}
