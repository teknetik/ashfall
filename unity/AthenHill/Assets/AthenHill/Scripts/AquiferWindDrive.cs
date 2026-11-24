using UnityEngine;

namespace AthenHill
{
    public sealed class AquiferWindDrive : MonoBehaviour
    {
        public Transform wheel, link, slide;
        const float CrankRadius = .24f;
        const float LinkLength = 1.20f;
        GameSession session;
        float phase, speed;

        void Start()
        {
            session = FindFirstObjectByType<GameSession>();
        }

        void Update()
        {
            if (!session || session.State != CityState.Play || session.reducedMotion) return;
            float target = Mathf.Clamp(WeatherConditions.WindStrength * 32f, 0, 70);
            speed = Mathf.MoveTowards(speed, target, 9f * Time.deltaTime);
            phase = Mathf.Repeat(phase + speed * Time.deltaTime, 360f);
            wheel.localRotation = Quaternion.AngleAxis(phase, Vector3.forward);

            // Solve the wrist on its vertical guide while keeping the pitman eye-to-eye length fixed.
            Vector3 pin = wheel.localPosition + wheel.localRotation * (Vector3.up * CrankRadius);
            float throwX = pin.x - wheel.localPosition.x;
            float rise = Mathf.Sqrt(LinkLength * LinkLength - throwX * throwX);
            Vector3 wrist = new Vector3(wheel.localPosition.x, pin.y - rise, pin.z);
            slide.localPosition = wrist;
            link.localPosition = wrist;
            link.localRotation = Quaternion.FromToRotation(Vector3.up, pin - wrist);
        }
    }
}
