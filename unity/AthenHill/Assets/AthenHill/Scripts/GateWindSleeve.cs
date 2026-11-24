using UnityEngine;

namespace AthenHill
{
    public sealed class GateWindSleeve : MonoBehaviour
    {
        public Transform spindle;
        public Transform[] cloth;
        GameSession session;
        float lift, phase;

        void Start()
        {
            session = FindFirstObjectByType<GameSession>();
            lift = WindLift();
        }

        static float WindLift() => Mathf.InverseLerp(.78f, 1.40f, WeatherConditions.WindStrength);

        void Update()
        {
            if (!session || session.State != CityState.Play || session.reducedMotion) return;
            var wind = transform.InverseTransformDirection(WeatherConditions.Wind);
            if (wind.sqrMagnitude > .01f)
            {
                var heading = Vector3.SignedAngle(Vector3.left, new Vector3(wind.x, 0, wind.z), Vector3.up);
                spindle.localRotation = Quaternion.RotateTowards(spindle.localRotation,
                    Quaternion.AngleAxis(heading, Vector3.up), 72f * Time.deltaTime);
            }
            lift = Mathf.MoveTowards(lift, WindLift(), .43f * Time.deltaTime);
            phase = Mathf.Repeat(phase + Time.deltaTime * (2.9f + 3.6f * lift), Mathf.PI * 2f);
            for (int i = 0; i < cloth.Length; i++)
            {
                float rest = i == 0 ? 43f : 36f / i;
                float wave = Mathf.Sin(phase - i * .82f) * lift;
                float bend = rest * (1 - lift) - 1.4f * lift + wave * (i + 1) * .72f;
                cloth[i].localRotation = Quaternion.Euler(0, Mathf.Cos(phase - i * .9f) * lift * (i + 1) * 1.5f, bend);
            }
        }
    }
}
