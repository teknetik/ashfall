using UnityEngine;

namespace AthenHill
{
    public sealed class PipWalker : MonoBehaviour
    {
        public const string ModelPath = "PipMaintenance";
        public FirstRobotEncounter rescue;
        public Transform cradle;
        public AudioSource speaker;
        public PipCompanion companion;
        System.Collections.Generic.List<Vector3> path;
        Vector3 pathTarget;
        float nextPath, stuck, blockedCallAt;

        [Tooltip("Extra travel on each thigh and shin actuator when Pip stands (metres).")]
        [Range(.12f, .18f)] public float strutTravel = .16f;

        Transform body, head;
        readonly PipLeg[] legs = new PipLeg[2];
        float phase, gaitSpeed, kneel = 1, gaze;
        public bool Folded { get; private set; }
        public float LeftKneeAngle => legs[0].KneeFlexion;
        public float RightKneeAngle => legs[1].KneeFlexion;

        void Awake()
        {
            body = Instantiate(Resources.Load<GameObject>(ModelPath), transform).transform;
            var joints = body.GetComponentsInChildren<Transform>();
            Transform Joint(string name) => System.Array.Find(joints, t => t.name == name);
            var strut = Resources.Load<GameObject>("PipLegStrut");
            for (int i = 0; i < legs.Length; i++)
            {
                string side = i == 0 ? "L" : "R";
                legs[i] = new PipLeg(Joint("Hip" + side), Joint("Knee" + side), Joint("Ankle" + side),
                    Joint("Sole" + side), Joint("Shoulder" + side), Joint("Elbow" + side), strut);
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
            bool ride = linked && vehicle && (!companion || companion.RidesWithPlayer);
            if (!linked || ride)
            {
                var seat = ride && vehicle.IsPrimary ? rescue.freight.cargoSockets[2] : cradle;
                if (transform.parent != seat)
                {
                    transform.SetParent(seat, false);
                    transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
                }
                gaitSpeed = 0;
                phase = 0;
                var nearby = transform.InverseTransformPoint(session.player.transform.position);
                float targetYaw = !vehicle && nearby.sqrMagnitude < 16
                    ? Mathf.Clamp(Mathf.Atan2(nearby.x, nearby.z) * Mathf.Rad2Deg, -42, 42) : 0;
                gaze = Mathf.MoveTowardsAngle(gaze, targetYaw, 75 * Time.deltaTime);
                Pose(ride || !session.HasFlag(PipRecoveryProgress.Repaired), session.reducedMotion, ride);
                path = null;
                return;
            }

            bool leavingStand = transform.parent != rescue.transform;
            if (leavingStand) transform.SetParent(rescue.transform, true);
            var feet = session.player.transform;
            var heading = session.player.visual ? session.player.visual : feet;
            int mask = rescue.freight.vehicle.groundMask;
            Vector3 target = session.player.RenderPosition + heading.right * .86f - heading.forward * .78f;
            if (companion) target = companion.MovementTarget(target);
            Vector3 here = transform.position;
            Vector3 delta = Vector3.ProjectOnPlane(target - here, Vector3.up);
            float walked = 0;
            Vector3 look = companion && companion.Enemy ? companion.Enemy.transform.position - here : feet.position - here;
            bool catchUp = delta.sqrMagnitude > 225f && (!companion || companion.Order == PipOrder.Assist) && OutOfView(session);
            if ((leavingStand || catchUp) && PipNavigation.Floor(target, mask, out var arrival) &&
                !PipNavigation.Occupied(arrival, mask))
            {
                transform.position = arrival;
                look = heading.forward;
                path = null;
                gaitSpeed = 0;
            }
            else if (delta.sqrMagnitude > .000225f)
            {
                if (path != null && (path.Count == 0 || (target - pathTarget).sqrMagnitude > 4)) path = null;
                if (path != null && (path[0] - here).sqrMagnitude < .12f) { path.RemoveAt(0); if (path.Count == 0) path = null; }
                if (path == null && Time.time >= nextPath && !PipNavigation.Segment(here, Vector3.MoveTowards(here, target, 1), mask))
                { path = PipNavigation.FindPath(here, target, mask); pathTarget = target; nextPath = Time.time + 1.5f; }
                var destination = path != null && path.Count > 0 ? path[0] : target;
                var toward = Vector3.ProjectOnPlane(destination - here, Vector3.up);
                // Ease into the formation slot and leave a little speed in reserve after corners.
                float pace = Mathf.Min(session.player.runSpeed * 1.15f, delta.magnitude * 6f);
                Vector3 dir = toward.normalized;
                look = dir;
                float alignment = Mathf.Clamp01(Vector3.Dot(transform.forward, dir));
                float step = Mathf.Min(toward.magnitude, Time.deltaTime * pace * alignment);
                if (step > 0 && TryStep(here, dir, step, mask))
                    walked = Vector3.ProjectOnPlane(transform.position - here, Vector3.up).magnitude;
                else if(step > 0 && path!=null) { path=null; nextPath=Time.time+.25f; }
                stuck = walked < .0001f ? stuck + Time.deltaTime : 0;
                if (stuck > 4 && Time.time >= blockedCallAt) { companion?.ReportBlocked(); blockedCallAt = Time.time + 25; }
            }
            look.y = 0;
            if (look.sqrMagnitude > .001f)
            {
                float turnRate = Mathf.Lerp(195, 560, walked / Mathf.Max(.001f, Time.deltaTime * 4));
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(look), turnRate * Time.deltaTime);
            }
            gaze = Mathf.MoveTowardsAngle(gaze, 0, 75 * Time.deltaTime);
            AdvanceGait(walked, Time.deltaTime);
            Pose(false, session.reducedMotion);
        }

        bool OutOfView(GameSession session)
        {
            var camera = session.follow ? session.follow.GetComponent<Camera>() : Camera.main;
            if (!camera) return false;
            var view = camera.WorldToViewportPoint(transform.position + Vector3.up * .6f);
            return view.z < 0 || view.x < -.1f || view.x > 1.1f || view.y < -.1f || view.y > 1.1f;
        }

        bool TryStep(Vector3 here, Vector3 direction, float distance, int mask)
        {
            Vector3 next = here + direction * distance;
            if (!PipNavigation.Segment(here, next, mask) || !PipNavigation.Floor(next, mask, out next)) return false;
            transform.position = next;
            return true;
        }

        void AdvanceGait(float distance, float dt)
        {
            if (dt <= 0) return;
            gaitSpeed = Mathf.MoveTowards(gaitSpeed, distance / dt, 28 * dt);
            phase = Mathf.Repeat(phase + distance / Mathf.Max(.025f, CycleLength), 1);
        }

        float CycleLength => 1.38f * Mathf.Sqrt(Mathf.Clamp01(gaitSpeed / 1.4f))
            + 1.23f * Mathf.InverseLerp(1.4f, 6, gaitSpeed);

        void Pose(bool folded, bool reducedMotion, bool dockImmediately = false)
        {
            float target = folded ? 1 : 0;
            kneel = dockImmediately || reducedMotion ? target : Mathf.MoveTowards(kneel, target, Time.deltaTime * .76f);
            float tuck = Mathf.SmoothStep(0, 1, kneel);
            Folded = kneel >= .99f;
            float run = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(2.4f, 5.4f, gaitSpeed));
            float moving = Mathf.Clamp01(gaitSpeed / 1.4f);
            float stance = Mathf.Lerp(.59f, .35f, run);
            float lean = (reducedMotion ? 0 : run * 8) * (1 - tuck);
            body.localRotation = Quaternion.Euler(lean, 0, 0);
            float lowest = float.PositiveInfinity, clearance = float.PositiveInfinity;
            for (int i = 0; i < legs.Length; i++)
            {
                float beat = Mathf.Repeat(phase + i * .5f, 1);
                var leg = legs[i];
                var lift = leg.Pose(beat, stance, CycleLength, moving, run, tuck, lean, strutTravel);
                clearance = Mathf.Min(clearance, lift);
                lowest = Mathf.Min(lowest, transform.InverseTransformPoint(leg.Sole.position).y);
            }
            // Ground the supporting sole. During flight both toes clear the floor.
            body.localPosition += Vector3.up * (clearance - lowest);
            float scan = reducedMotion ? 0f : Mathf.Sin(Time.time * .73f) * (folded ? 3f : 9f) * (1 - run);
            head.localRotation = Quaternion.Euler(tuck * 20f - lean * .75f, gaze + scan, 0);
        }
    }
}
