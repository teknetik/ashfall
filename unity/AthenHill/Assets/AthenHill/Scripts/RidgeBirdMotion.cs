using UnityEngine;

namespace AthenHill
{
    public sealed class RidgeBirdMotion : MonoBehaviour
    {
        public Transform head, port, starboard;
        GameSession session;
        Vector3 orbitCentre;
        Quaternion orbitBearing;
        float elapsed;

        void Start()
        {
            session = FindFirstObjectByType<GameSession>();
            orbitCentre = transform.localPosition;
            orbitBearing = transform.localRotation;
        }

        void Update()
        {
            if (!session || session.State != CityState.Play || session.reducedMotion) return;
            elapsed += Time.deltaTime;
            if (head)
            {
                // Two short glances with long settled holds, then a turn toward the valley.
                float t = Mathf.Repeat(elapsed, 9f);
                float yaw = 28 * Glance(t, .5f, 2.3f) - 34 * Glance(t, 3.8f, 6.9f);
                head.localRotation = Quaternion.Euler(8 * Glance(t, 5.6f, 6.25f), yaw, 0);
                return;
            }

            float a = elapsed * .65f;
            Vector3 pos = new Vector3(6.7f * Mathf.Cos(a), .58f * Mathf.Sin(2 * a), 4.2f * Mathf.Sin(a));
            Vector3 tangent = new Vector3(-6.7f * Mathf.Sin(a), 1.16f * Mathf.Cos(2 * a), 4.2f * Mathf.Cos(a));
            transform.localPosition = orbitCentre + orbitBearing * pos;
            transform.localRotation = orbitBearing * Quaternion.LookRotation(tangent)
                * Quaternion.AngleAxis(19f + 8f * Mathf.Cos(2 * a), Vector3.forward);
            // Alternate a short flight stroke with a longer banked glide.
            float stroke = Glance(Mathf.Repeat(elapsed, 3.6f), .15f, 1.48f);
            float lift = 9f + stroke * (5f + 27f * Mathf.Sin(elapsed * 23f));
            port.localRotation = Quaternion.AngleAxis(-lift, Vector3.forward);
            starboard.localRotation = Quaternion.AngleAxis(lift, Vector3.forward);
        }

        static float Glance(float t, float start, float end)
        {
            return Mathf.SmoothStep(0, 1, (t - start) / .22f) * Mathf.SmoothStep(1, 0, (t - end) / .24f);
        }
    }
}
