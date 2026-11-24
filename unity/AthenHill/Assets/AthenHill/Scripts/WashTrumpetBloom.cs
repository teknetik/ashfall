using UnityEngine;

namespace AthenHill
{
    [DisallowMultipleComponent]
    public sealed class WashTrumpetBloom : MonoBehaviour
    {
        public SkinnedMeshRenderer[] flowers;
        CityTimeOfDay clock;
        float lastClosure = -1;
        float frameWeight;

        void OnEnable()
        {
            clock = FindFirstObjectByType<CityTimeOfDay>();
            if (!clock) return;
            clock.TimeChanged += Apply;
            frameWeight = flowers[0].sharedMesh.GetBlendShapeFrameWeight(0, 0);
            lastClosure = -1;
            Apply();
        }

        void OnDisable()
        {
            if (clock) clock.TimeChanged -= Apply;
        }

        void Apply()
        {
            float hour = clock.Hour;
            float closed = hour < 12f ? Mathf.InverseLerp(5f, 8f, hour) : Mathf.InverseLerp(17.25f, 15f, hour);
            float closure = Mathf.SmoothStep(0f, 1f, closed);
            if (closure == lastClosure) return;
            if (closure > 0f && closure < 1f && Mathf.Abs(closure - lastClosure) < .0005f) return;
            foreach (var flower in flowers)
                flower.SetBlendShapeWeight(0, closure * frameWeight);
            lastClosure = closure;
        }
    }
}
