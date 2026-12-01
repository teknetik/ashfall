using UnityEngine;

namespace AthenHill
{
    // Rigid-link sagittal IK. Angles are measured from down around the spindle's X axis.
    sealed class PipLeg
    {
        readonly Transform hip, knee, ankle, shoulder, elbow;
        readonly Transform thighRod, shinRod;
        readonly Vector3 thigh, shin;
        public Transform Sole { get; }
        public float KneeFlexion => Vector3.SignedAngle(Vector3.down, knee.localRotation * Vector3.down, Vector3.right);

        public PipLeg(Transform hip, Transform knee, Transform ankle, Transform sole,
            Transform shoulder, Transform elbow, GameObject strut)
        {
            this.hip = hip;
            this.knee = knee;
            this.ankle = ankle;
            this.shoulder = shoulder;
            this.elbow = elbow;
            Sole = sole;
            thigh = knee.localPosition;
            shin = ankle.localPosition;
            thighRod = Mount(strut, hip, thigh);
            shinRod = Mount(strut, knee, shin);
        }

        static Transform Mount(GameObject strut, Transform parent, Vector3 link)
        {
            var rod = Object.Instantiate(strut, parent).transform;
            rod.SetLocalPositionAndRotation(link, Quaternion.FromToRotation(Vector3.up, link.normalized));
            return rod;
        }

        static void Extend(Transform rod, Transform hinge, Vector3 link, float extension)
        {
            hinge.localPosition = link + link.normalized * extension;
            rod.gameObject.SetActive(extension > .0001f);
            rod.localScale = new Vector3(1, Mathf.Max(.0001f, extension / .16f), 1);
        }

        public float Pose(float phase, float stance, float cycle, float moving, float run,
            float tuck, float lean, float travel)
        {
            Extend(thighRod, knee, thigh, travel * (1 - tuck));
            Extend(shinRod, ankle, shin, travel * (1 - tuck));
            float reach = (stance * .5f - phase) * cycle;
            float lift = 0, pitch = 0;
            if (phase > stance)
            {
                float swing = (phase - stance) / (1 - stance);
                // Match the ground-relative sole velocity at both ends of the swing.
                reach += cycle * Mathf.SmoothStep(0, 1, swing);
                float arc = Mathf.Sin(swing * Mathf.PI);
                lift = arc * arc * moving * Mathf.Lerp(.13f, .30f, run);
                pitch = arc * arc * moving * (1 - 2 * swing) * Mathf.Lerp(17, 45, run);
            }

            var upper = knee.localPosition;
            var lower = ankle.localPosition;
            float a = new Vector2(upper.y, upper.z).magnitude;
            float b = new Vector2(lower.y, lower.z).magnitude;
            float compression = Mathf.Cos(4 * Mathf.PI * (phase - stance * .5f));
            float bounce = moving * Mathf.Lerp(.018f, .04f, run);
            float endReach = stance * cycle * .5f + Mathf.Abs(upper.z + lower.z);
            float usableLength = .985f * (a + b);
            float endDrop = Mathf.Sqrt(Mathf.Max(0, usableLength * usableLength - endReach * endReach));
            float restDrop = (a + b) * Mathf.Lerp(.963f, .77f, moving);
            float drop = Mathf.Min(restDrop, endDrop - bounce) - bounce * compression;
            // Solve for the ankle behind the pitched toe pad, including its offset from the spindle.
            var pad = Sole.localPosition;
            var pitchedPad = Quaternion.Euler(pitch, 0, 0) * pad;
            float z = upper.z + lower.z + reach + pad.z - pitchedPad.z;
            float down = drop - lift + pitchedPad.y - pad.y;
            float bend = Mathf.Acos(Mathf.Clamp((down * down + z * z - a * a - b * b) / (2 * a * b), -1, 1));
            float upperAngle = -Mathf.Atan2(z, down) - Mathf.Atan2(b * Mathf.Sin(bend), a + b * Mathf.Cos(bend));
            float upperRest = Mathf.Atan2(-upper.z, -upper.y) * Mathf.Rad2Deg;
            float lowerRest = Mathf.Atan2(-lower.z, -lower.y) * Mathf.Rad2Deg;
            float hipAngle = Mathf.Lerp(upperAngle * Mathf.Rad2Deg - upperRest - lean, -67, tuck);
            float kneeAngle = Mathf.Lerp(bend * Mathf.Rad2Deg - lowerRest + upperRest, 124, tuck);
            hip.localRotation = Quaternion.Euler(hipAngle, 0, 0);
            knee.localRotation = Quaternion.Euler(kneeAngle, 0, 0);
            ankle.localRotation = Quaternion.Euler(pitch * (1 - tuck) - lean - hipAngle - kneeAngle, 0, 0);

            float arm = Mathf.Cos((phase - stance * .5f + .25f) * 2 * Mathf.PI) * moving;
            shoulder.localRotation = Quaternion.Euler(Mathf.Lerp(arm * Mathf.Lerp(16, 37, run), -14, tuck), 0, 0);
            elbow.localRotation = Quaternion.Euler(Mathf.Lerp(-5 - run * (27 - arm * 13), -52, tuck), 0, 0);
            return lift * (1 - tuck);
        }
    }
}
