using UnityEngine;

namespace AthenHill
{
    public sealed class PipWalker : MonoBehaviour
    {
        public const string ModelPath = "PipMaintenance";
        public FirstRobotEncounter rescue;
        public Transform cradle;
        public AudioSource speaker;

        sealed class Leg
        {
            public Transform hip, knee, ankle, sole, shoulder, elbow;
        }

        Transform body, head;
        readonly Leg[] legs = new Leg[2];
        float phase, stride, kneel = 1, gaze;
        public bool Folded { get; private set; }
        public float LeftKneeAngle => KneeFlexion(legs[0].knee);
        public float RightKneeAngle => KneeFlexion(legs[1].knee);

        // Measure around the hinge. Euler X wraps back toward zero past a 90-degree fold.
        static float KneeFlexion(Transform knee) =>
            Vector3.SignedAngle(Vector3.down, knee.localRotation * Vector3.down, Vector3.right);
        const float Radius = .19f;

        void Awake()
        {
            body = Instantiate(Resources.Load<GameObject>(ModelPath), transform).transform;
            var joints = body.GetComponentsInChildren<Transform>();
            Transform Joint(string name) => System.Array.Find(joints, t => t.name == name);
            for (int i = 0; i < legs.Length; i++)
            {
                string side = i == 0 ? "L" : "R";
                legs[i] = new Leg { hip = Joint("Hip" + side), knee = Joint("Knee" + side),
                    ankle = Joint("Ankle" + side), sole = Joint("Sole" + side),
                    shoulder = Joint("Shoulder" + side), elbow = Joint("Elbow" + side) };
            }
            head = Joint("Head");
            Pose(true, false);
        }

        public void PlayCall(AudioClip clip, GameSession session)
        {
            if (clip && speaker && session.Settings && !session.Settings.Sound.muted)
                speaker.PlayOneShot(clip, Mathf.Clamp01(session.Settings.Sound.effects));
        }

        void LateUpdate()
        {
            if (!rescue || !rescue.freight) return;
            var session = rescue.freight.session;
            if (!session || !session.HasStarted || session.State != CityState.Play || PhotoMode.Active) return;
            bool linked = session.HasFlag(PipRecoveryProgress.Trusted) &&
                session.Device != null && session.Device.Online(PipRecoveryProgress.Link);
            var vehicle = YardMuleVehicle.Driven;
            if (!linked || vehicle)
            {
                var seat = linked && vehicle && vehicle.IsPrimary ? rescue.freight.cargoSockets[2] : cradle;
                if (transform.parent != seat)
                {
                    transform.SetParent(seat, false);
                    transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
                }
                stride = 0;
                var nearby = transform.InverseTransformPoint(session.player.transform.position);
                float targetYaw = !vehicle && nearby.sqrMagnitude < 16
                    ? Mathf.Clamp(Mathf.Atan2(nearby.x, nearby.z) * Mathf.Rad2Deg, -42, 42) : 0;
                gaze = Mathf.MoveTowardsAngle(gaze, targetYaw, 75 * Time.deltaTime);
                Pose(vehicle || !session.HasFlag(PipRecoveryProgress.Repaired), session.reducedMotion, vehicle);
                return;
            }

            bool leavingStand = transform.parent != rescue.transform;
            if (leavingStand) transform.SetParent(rescue.transform, true);
            var feet = session.player.transform;
            var heading = session.player.visual ? session.player.visual : feet;
            int mask = rescue.freight.vehicle.groundMask;
            Vector3 target = feet.position + heading.right * .86f - heading.forward * .78f;
            Vector3 here = transform.position;
            Vector3 delta = Vector3.ProjectOnPlane(target - here, Vector3.up);
            float walked = 0;
            if ((leavingStand || delta.sqrMagnitude > 225f) && Ground(target, out var arrival, mask) &&
                !Physics.CheckCapsule(arrival + Vector3.up * .23f, arrival + Vector3.up, Radius, mask, QueryTriggerInteraction.Ignore))
            {
                transform.position = arrival;
            }
            else if (delta.sqrMagnitude > .07f)
            {
                float step = Mathf.Min(delta.magnitude, Time.deltaTime * 3.8f);
                Vector3 dir = delta.normalized;
                if (TryStep(here, dir, step, mask) || TryStep(here, Quaternion.Euler(0,45,0) * dir, step, mask) ||
                    TryStep(here, Quaternion.Euler(0,-45,0) * dir, step, mask))
                    walked = Vector3.Distance(here, transform.position);
            }
            Vector3 look = walked > .0001f ? transform.position - here : feet.position - transform.position;
            look.y = 0;
            if (look.sqrMagnitude > .001f)
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(look), 195 * Time.deltaTime);
            gaze = Mathf.MoveTowardsAngle(gaze, 0, 75 * Time.deltaTime);
            phase = Mathf.Repeat(phase + walked * 10.5f, Mathf.PI * 2);
            stride = Mathf.MoveTowards(stride, Mathf.Clamp01(walked / Mathf.Max(.001f, Time.deltaTime * 1.7f)), Time.deltaTime * 5);
            Pose(false, session.reducedMotion);
        }

        static bool Ground(Vector3 position, out Vector3 point, int mask)
        {
            if (Physics.Raycast(position + Vector3.up * .65f, Vector3.down, out var hit, 1.55f, mask,
                    QueryTriggerInteraction.Ignore) && hit.normal.y > .60f)
            {
                point = hit.point;
                return true;
            }
            point = default;
            return false;
        }

        bool TryStep(Vector3 here, Vector3 direction, float distance, int mask)
        {
            if (Physics.CapsuleCast(here + Vector3.up * .41f, here + Vector3.up, Radius, direction,
                distance + .03f, mask, QueryTriggerInteraction.Ignore)) return false;
            if (!Ground(here + direction * distance, out var next, mask) || Mathf.Abs(next.y - here.y) > .29f) return false;
            transform.position = next;
            return true;
        }

        void Pose(bool folded, bool reducedMotion, bool dockImmediately = false)
        {
            float target = folded ? 1 : 0;
            kneel = dockImmediately || reducedMotion ? target : Mathf.MoveTowards(kneel, target, Time.deltaTime * .76f);
            float tuck = Mathf.SmoothStep(0, 1, kneel);
            Folded = kneel >= .99f;
            float lowest = float.PositiveInfinity;
            for (int i = 0; i < legs.Length; i++)
            {
                var leg = legs[i];
                float beat = phase + i * Mathf.PI;
                float swing = Mathf.Sin(beat) * stride;
                float hip = Mathf.Lerp(-27f * swing, -67f, tuck);
                float knee = Mathf.Lerp(36f * Mathf.Max(0, Mathf.Cos(beat)) * stride, 124f, tuck);
                leg.hip.localRotation = Quaternion.Euler(hip, 0, 0);
                leg.knee.localRotation = Quaternion.Euler(knee, 0, 0);
                leg.ankle.localRotation = Quaternion.Euler(-hip - knee, 0, 0);
                leg.shoulder.localRotation = Quaternion.Euler(Mathf.Lerp(15f * swing, -14f, tuck), 0, 0);
                leg.elbow.localRotation = Quaternion.Euler(Mathf.Lerp(-5f, -52f, tuck), 0, 0);
                lowest = Mathf.Min(lowest, body.InverseTransformPoint(leg.sole.position).y);
            }
            body.localPosition = Vector3.down * lowest;
            float tilt = tuck * 20f;
            float scan = reducedMotion ? 0f : Mathf.Sin(Time.time * .73f) * (folded ? 3f : 9f);
            head.localRotation = Quaternion.Euler(tilt, gaze + scan, 0);
        }
    }
}
