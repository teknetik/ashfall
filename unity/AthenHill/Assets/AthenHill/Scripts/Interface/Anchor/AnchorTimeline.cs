using UnityEngine;

namespace AthenHill
{
    public enum AnchorPhase { Stowed, Raising, Projecting, Open, Retracting }

    /// The Anchor's picture timeline (ARCHITECTURE 3.4). GameSession.SetState is instant; this catches the picture up.
    /// Pure and stepped with unscaled time, so it is tested without a scene.
    ///
    ///   arm raise                0.22 s                         Reduced Motion: cut
    ///   projection unfold        0.26 s, 0.08 s after opening   Reduced Motion: 0.08 s fade
    ///   pointer accepted         from 0.18 s after opening      Reduced Motion: at once
    ///   application switch       0.12 s                         Reduced Motion: cut
    ///   retract and lower        0.18 s (collapse 0.12 s)       Reduced Motion: cut
    ///
    /// The arm only rises while it is free (a drawn weapon lowers first). The projection (unfold and pointer) runs only
    /// while Step's projectionFree is true: the controller passes <see cref="ProjectionFree"/>, which waits for the
    /// third-person push-in and for the arm (since 24 Nov 2026, anchor-composition: the light grows out of the device).
    public struct AnchorTimeline
    {
        /// Linear progress 0..1 of the arm raise and of the unfold; eased by the read-outs.
        public float raise, unfold;
        /// Seconds the workspace has been wanted (drives the unfold delay and pointer acceptance).
        public float openFor;
        /// Linear progress 0..1 of the application-switch pulse (1 = settled).
        public float switchPulse;
        public bool open, reduced;

        public float Raise01 => reduced ? raise : Smooth(raise);
        public float Unfold01 => reduced ? unfold : Smooth(unfold);
        public float Switch01 => reduced ? 1 : Smooth(switchPulse);
        public bool Visible => raise > 0 || unfold > 0;

        public AnchorPhase Phase
        {
            get
            {
                if (!open) return Visible ? AnchorPhase.Retracting : AnchorPhase.Stowed;
                if (unfold <= 0) return AnchorPhase.Raising;
                if (unfold < 1 || raise < 1) return AnchorPhase.Projecting;
                return AnchorPhase.Open;
            }
        }

        /// From pointerSeconds after the projection started; under Reduced Motion as soon as it has started.
        public bool PointerAccepted(AnchorTuning t) => open && (reduced ? openFor > 0 : openFor >= t.pointerSeconds);

        /// Advances by dt seconds. wanted: a personal application is open. armFree: nothing holds the left arm.
        public void Step(bool wanted, bool armFree, bool reducedMotion, float dt, AnchorTuning t) =>
            Step(wanted, armFree, true, reducedMotion, dt, t);

        /// As above. projectionFree: the projection may start. False only while a third-person camera is still pushing
        /// in to the eye: the unfold and the pointer wait for it (so no workspace floats over the third-person shot),
        /// while in first person the workspace never waits for the arm.
        public void Step(bool wanted, bool armFree, bool projectionFree, bool reducedMotion, float dt, AnchorTuning t)
        {
            if (dt < 0 || float.IsNaN(dt)) dt = 0;
            reduced = reducedMotion;
            if (wanted && !open)
            {
                // Reopened while retracting: carry on from where the picture is, as if it had been rising all along.
                openFor = Mathf.Max(unfold * Mathf.Max(1e-4f, t.unfoldSeconds) + t.unfoldDelay, 0);
                if (unfold <= 0) openFor = 0;
                switchPulse = 1;
            }
            open = wanted;
            if (reducedMotion)
            {
                if (!wanted) { raise = 0; unfold = 0; openFor = 0; switchPulse = 1; return; }
                raise = armFree ? 1 : 0;
                if (projectionFree)
                {
                    openFor += dt;
                    unfold = Mathf.Min(1, unfold + dt / Mathf.Max(1e-4f, t.reducedFadeSeconds));
                }
                switchPulse = 1;
                return;
            }
            if (wanted)
            {
                if (armFree) raise = Mathf.Min(1, raise + dt / Mathf.Max(1e-4f, t.raiseSeconds));
                switchPulse = Mathf.Min(1, switchPulse + dt / Mathf.Max(1e-4f, t.switchSeconds));
                if (!projectionFree) return;
                float before = openFor;
                openFor += dt;
                // The unfold runs only after its delay; a step that crosses the delay advances by the part after it.
                float active = Mathf.Max(0, openFor - Mathf.Max(before, t.unfoldDelay));
                if (openFor > t.unfoldDelay) unfold = Mathf.Min(1, unfold + active / Mathf.Max(1e-4f, t.unfoldSeconds));
            }
            else
            {
                openFor = 0;
                raise = Mathf.Max(0, raise - dt / Mathf.Max(1e-4f, t.retractSeconds));
                unfold = Mathf.Max(0, unfold - dt / Mathf.Max(1e-4f, t.collapseSeconds));
                switchPulse = 1;
            }
        }

        /// The open application changed: restart the short switch pulse (cut under Reduced Motion).
        public void Switched() { switchPulse = reduced ? 1 : 0; }

        public static float Smooth(float x) { x = Mathf.Clamp01(x); return x * x * (3 - 2 * x); }

        /// The eased raise this step will reach (task a3-shot, 25 Nov 2026): ProjectionFree is asked with it, so the frame
        /// that starts the raise also starts the projection's clock. Asked with the raise before the step, the first frame
        /// of every opening was lost to the unfold; when that frame was long (its dt is the frame before the key's, a QA
        /// snapshot or a capture) the unfold started up to 0.07 s late against ARCHITECTURE 3.4 (native check O1, run
        /// rig-chk1).
        public float RaiseAfter(bool wanted, bool armFree, float dt, AnchorTuning t)
        {
            if (reduced || !wanted || !armFree || dt <= 0 || float.IsNaN(dt)) return Raise01;
            return Smooth(Mathf.Min(1, raise + dt / Mathf.Max(1e-4f, t.raiseSeconds)));
        }

        /// Whether the projection may start (anchor-composition/SHOT.md 3): the third-person camera has arrived at the
        /// eye, and the arm is raised at least afterRaise (eased Raise01), because the projection grows out of the device
        /// and cannot start before the device is there. Under Reduced Motion the projection fades in and does not wait
        /// for the arm.
        public static bool ProjectionFree(bool arrived, float raise01, bool reducedMotion, float afterRaise) =>
            arrived && (reducedMotion || raise01 >= Mathf.Clamp01(afterRaise) - 1e-4f);

        /// Third-person push-in weight: rises over pushSeconds while wanted, falls back when not; cut under Reduced Motion.
        public static float StepPush(float push, bool wanted, bool reducedMotion, float dt, float seconds)
        {
            if (reducedMotion) return wanted ? 1 : 0;
            if (dt < 0 || float.IsNaN(dt)) dt = 0;
            float step = dt / Mathf.Max(1e-4f, seconds);
            return Mathf.Clamp01(push + (wanted ? step : -step));
        }
    }
}
