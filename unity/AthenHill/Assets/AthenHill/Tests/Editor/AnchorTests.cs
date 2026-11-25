using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill.Tests
{
    /// The Anchor rig's pure parts (24 Nov 2026, ashfall_interface_20261124): the picture timeline, the surface
    /// geometry and pointer mapping, texture sizing, the tuning setter, and that the shipped shaders and styles load.
    public class AnchorTests
    {
        const float Dt = 1f / 120;

        static void Run(ref AnchorTimeline line, AnchorTuning t, bool open, float seconds, bool armFree = true, bool reduced = false)
        {
            for (float s = 0; s < seconds - 1e-5f; s += Dt) line.Step(open, armFree, reduced, Dt, t);
        }

        [Test] public void UnfoldStartsAfterTheRaiseBeginsAndEndsAtItsTime()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            Run(ref line, t, true, .07f);
            Assert.That(line.Unfold01, Is.Zero, "the projection starts 0.08 s after the raise");
            Assert.That(line.Phase, Is.EqualTo(AnchorPhase.Raising));
            Run(ref line, t, true, .14f);
            Assert.That(line.Unfold01, Is.InRange(.2f, .8f), "unfolding");
            Assert.That(line.Phase, Is.EqualTo(AnchorPhase.Projecting));
            Run(ref line, t, true, .14f);
            Assert.That(line.Unfold01, Is.EqualTo(1).Within(1e-4f), "unfolded by 0.34 s");
            Assert.That(line.Phase, Is.EqualTo(AnchorPhase.Open));
        }

        [Test] public void PointerIsAcceptedFromItsTimeAndAtOnceUnderReducedMotion()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            Run(ref line, t, true, .17f);
            Assert.That(line.PointerAccepted(t), Is.False);
            Run(ref line, t, true, .02f);
            Assert.That(line.PointerAccepted(t), Is.True);
            var reduced = new AnchorTimeline();
            Run(ref reduced, t, true, Dt, reduced: true);
            Assert.That(reduced.PointerAccepted(t), Is.True);
            Run(ref line, t, false, Dt);
            Assert.That(line.PointerAccepted(t), Is.False, "closing stops the pointer at once");
        }

        [Test] public void ReducedMotionFadesTheProjectionAndCutsEverythingElse()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            Run(ref line, t, true, .04f, reduced: true);
            Assert.That(line.Raise01, Is.EqualTo(1));
            Assert.That(line.Unfold01, Is.InRange(.3f, .7f), "a 0.08 s fade");
            Run(ref line, t, true, .05f, reduced: true);
            Assert.That(line.Unfold01, Is.EqualTo(1));
            line.Switched();
            Assert.That(line.Switch01, Is.EqualTo(1), "the switch pulse is cut");
            Run(ref line, t, false, Dt, reduced: true);
            Assert.That(line.Visible, Is.False);
        }

        [Test] public void SwitchPulseAndCollapseTakeTheirTimes()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            Run(ref line, t, true, 1);
            line.Switched();
            Assert.That(line.Switch01, Is.Zero);
            Run(ref line, t, true, .06f);
            Assert.That(line.Switch01, Is.InRange(.3f, .75f));
            Run(ref line, t, true, .07f);
            Assert.That(line.Switch01, Is.EqualTo(1));
            Run(ref line, t, false, .125f);
            Assert.That(line.Unfold01, Is.Zero, "the projection collapses in 0.12 s");
            Assert.That(line.Raise01, Is.GreaterThan(0), "the arm is still lowering");
        }

        [Test] public void ReopeningWhileRetractingCarriesOnFromThePicture()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            Run(ref line, t, true, 1);
            Run(ref line, t, false, .05f);
            float raise = line.Raise01, unfold = line.Unfold01;
            Run(ref line, t, true, Dt);
            Assert.That(line.Raise01, Is.GreaterThanOrEqualTo(raise), "no snap down");
            Assert.That(line.Unfold01, Is.GreaterThanOrEqualTo(unfold - 1e-4f), "no snap closed");
        }

        [Test] public void ThirdPersonProjectionWaitsForThePushIn()
        {
            var t = new AnchorTuning(); var line = new AnchorTimeline();
            // The camera is still pushing in: neither the arm, the unfold nor the pointer start.
            for (float s = 0; s < .3f; s += Dt) line.Step(true, false, false, false, Dt, t);
            Assert.That(line.Raise01, Is.Zero);
            Assert.That(line.Unfold01, Is.Zero);
            Assert.That(line.PointerAccepted(t), Is.False);
            Assert.That(line.Visible, Is.False, "nothing is drawn over the third-person shot");
            // Arrived: the usual timing runs from here.
            for (float s = 0; s < .07f; s += Dt) line.Step(true, true, true, false, Dt, t);
            Assert.That(line.Unfold01, Is.Zero, "the unfold delay counts from the arrival");
            Assert.That(line.Raise01, Is.GreaterThan(0));
            for (float s = 0; s < .3f; s += Dt) line.Step(true, true, true, false, Dt, t);
            Assert.That(line.Unfold01, Is.EqualTo(1).Within(1e-4f));
            Assert.That(line.PointerAccepted(t), Is.True);
            // Reduced Motion: the fade also waits.
            var reduced = new AnchorTimeline();
            reduced.Step(true, false, false, true, Dt, t);
            Assert.That(reduced.Unfold01, Is.Zero);
            Assert.That(reduced.PointerAccepted(t), Is.False);
            reduced.Step(true, true, true, true, Dt, t);
            Assert.That(reduced.Raise01, Is.EqualTo(1));
            Assert.That(reduced.PointerAccepted(t), Is.True);
        }

        [Test] public void WorkspaceUnitsMatchHudUnitsOnScreen()
        {
            // The concept pose at 50 degrees projects about 870 px wide at 1080p and 580 px at 720p; the HUD draws one
            // unit per pixel at 1080p and 0.667 at 720p, so the workspace is about 870 units wide at both.
            Assert.That(AnchorGeometry.LogicalWidth(870, 1, 0), Is.EqualTo(870));
            Assert.That(AnchorGeometry.LogicalWidth(580, 720f / 1080, 0), Is.EqualTo(870).Within(1));
            Assert.That(AnchorGeometry.LogicalWidth(870, 1, 1000), Is.EqualTo(1000), "a fixed width wins");
            Assert.That(AnchorGeometry.LogicalWidth(float.NaN, 1, 0), Is.EqualTo(870), "no projection yet");
            Assert.That(AnchorGeometry.LogicalWidth(50, 1, 0), Is.EqualTo(320), "clamped");
        }

        [Test] public void QuadOverlapTestsTheTiltedOutlineNotItsBox()
        {
            // A diamond centred at (100, 100) with half-diagonal 50.
            var quad = new[] { new Vector2(100, 50), new Vector2(150, 100), new Vector2(100, 150), new Vector2(50, 100) };
            Assert.That(AnchorGeometry.QuadOverlapsRect(quad, new Rect(90, 90, 20, 20)), Is.True, "inside");
            Assert.That(AnchorGeometry.QuadOverlapsRect(quad, new Rect(140, 95, 40, 10)), Is.True, "across the right tip");
            Assert.That(AnchorGeometry.QuadOverlapsRect(quad, new Rect(52, 52, 12, 12)), Is.False, "in the box's corner, outside the diamond");
            Assert.That(AnchorGeometry.QuadOverlapsRect(quad, new Rect(200, 200, 10, 10)), Is.False, "far away");
            Assert.That(AnchorGeometry.QuadOverlapsRect(quad, new Rect(0, 0, 300, 300)), Is.True, "covering it");
        }

        [Test] public void PushInFollowsItsTimeAndCutsUnderReducedMotion()
        {
            float push = 0;
            for (int i = 0; i < 15; i++) push = AnchorTimeline.StepPush(push, true, false, Dt, .25f);
            Assert.That(push, Is.InRange(.4f, .6f));
            for (int i = 0; i < 20; i++) push = AnchorTimeline.StepPush(push, true, false, Dt, .25f);
            Assert.That(push, Is.EqualTo(1));
            Assert.That(AnchorTimeline.StepPush(.5f, false, true, Dt, .25f), Is.Zero);
            Assert.That(AnchorTimeline.StepPush(0, true, true, Dt, .25f), Is.EqualTo(1));
        }

        // ---------------------------------------------------------------- composition (match-reference/SHOT-v2.md)
        // The design: the light edge L at lens (0.0177, -0.0712, 0.4921), the surface placed from it.
        static readonly Vector3 DesignLight = new Vector3(.0177f, -.0712f, .4921f);

        /// Normalised screen position (x from the left, y from the top) of a lens-space point, 50 degrees, 16:9.
        static Vector2 Screen16x9(Vector3 c)
        {
            float tan = Mathf.Tan(25 * Mathf.Deg2Rad), aspect = 16f / 9;
            return new Vector2(.5f + c.x / (c.z * tan * aspect) * .5f, .5f - c.y / (c.z * tan) * .5f);
        }

        static AnchorGeometry.Pose DesignPose(AnchorTuning t, Vector3 light) =>
            AnchorGeometry.FromLight(light, Quaternion.Euler(t.surfaceEuler), t.surfaceSize, t.lightInSurface);

        [Test] public void SurfacePlacedFromTheFallbackLightLandsOnTheShotCorners()
        {
            var t = new AnchorTuning();
            Assert.That(Vector3.Distance(t.lightFallback, DesignLight), Is.LessThan(1e-5f), "the fallback is the design light edge");
            var pose = DesignPose(t, t.lightFallback);
            var corners = new Vector3[4];
            AnchorGeometry.Corners(pose, t.surfaceSize, corners);
            // SHOT-v2 3.4 (TL, TR, BR, BL; normalised, y from the top; the same at 1920 x 1080 and 1280 x 720).
            var expected = new[] { new Vector2(.4743f, .1351f), new Vector2(.9127f, .1081f), new Vector2(.9131f, .6245f), new Vector2(.4670f, .5972f) };
            for (int i = 0; i < 4; i++)
                Assert.That(Vector2.Distance(Screen16x9(corners[i]), expected[i]), Is.LessThan(.003f), "corner " + i + " " + Screen16x9(corners[i]).ToString("F4"));
            // SHOT-v2 3.4: lens-space corners and the centre.
            Assert.That(Vector3.Distance(corners[3], new Vector3(-.0262f, -.0433f, .4780f)), Is.LessThan(.0005f), "virtual bottom-left corner");
            Assert.That(Vector3.Distance(pose.position, new Vector3(.136f, .058f, .457f)), Is.LessThan(.0008f), "centre");
            // A small angle (owner: "Or not, no I like a small angle. More real"): BL is the nearest corner to the eye and
            // TR the farthest; the right side is nearer in depth but farther from the eye.
            float[] d = new float[4];
            for (int i = 0; i < 4; i++) d[i] = corners[i].magnitude;
            Assert.That(d[3], Is.LessThan(Mathf.Min(d[0], d[1], d[2])), "BL nearest");
            Assert.That(d[1], Is.GreaterThan(Mathf.Max(d[0], d[2], d[3])), "TR farthest");
            Assert.That(d[3], Is.InRange(.47f, .49f));
            Assert.That(d[1], Is.InRange(.54f, .56f));
            Assert.That(corners[1].z, Is.LessThan(corners[0].z), "the right side is nearer in depth");
            // The top tips back a little (x +2.5): the top edge is further in depth than the bottom edge.
            Assert.That((corners[0].z + corners[1].z) * .5f, Is.GreaterThan((corners[2].z + corners[3].z) * .5f), "the top leans back");
            // The front faces the eye (about 12 degrees short of it).
            var front = pose.rotation * Vector3.back;
            Assert.That(Vector3.Dot(front, -pose.position.normalized), Is.GreaterThan(.97f));
        }

        [Test] public void PanelIsFixedAt870By563UnitsWithItsTexture()
        {
            // SHOT-v2 PANEL: the logical size the shell lays out for, and the texture at 1080p and 720p.
            var t = new AnchorTuning();
            Assert.That(t.panelWidth, Is.EqualTo(870));
            float width = AnchorGeometry.LogicalWidth(861.4f, 1, t.panelWidth);
            Assert.That(width, Is.EqualTo(870));
            Assert.That(Mathf.RoundToInt(width / t.Aspect), Is.EqualTo(563));
            Assert.That(t.Aspect, Is.EqualTo(1.544f).Within(.001f));
            Assert.That(t.SupersampleFor(1080), Is.EqualTo(t.supersample));
            var at1080 = AnchorGeometry.TextureSize(861.4f, 557.9f, t.Aspect, t.SupersampleFor(1080), t.maxTextureSize, t.minTextureWidth);
            Assert.That(at1080.x, Is.EqualTo(1292).Within(2));
            Assert.That(at1080.y, Is.EqualTo(837).Within(2));
            // SHOT-v2's 861 x 558 at 720p was about one texel per panel unit, and the smallest digits blurred (review-2
            // finding 15): windows under 1000 px tall take supersampleSmall, which gives the 1080p texture again.
            var at720Old = AnchorGeometry.TextureSize(574.3f, 371.9f, t.Aspect, t.supersample, t.maxTextureSize, t.minTextureWidth);
            Assert.That(at720Old.x, Is.EqualTo(861).Within(2));
            Assert.That(t.SupersampleFor(720), Is.EqualTo(2.25f).Within(1e-4f));
            var at720 = AnchorGeometry.TextureSize(574.3f, 371.9f, t.Aspect, t.SupersampleFor(720), t.maxTextureSize, t.minTextureWidth);
            Assert.That(at720.x, Is.EqualTo(1292).Within(2));
            Assert.That(at720.y, Is.EqualTo(837).Within(2));
        }

        [Test] public void FanLandsOnTheCutFromEndToEnd()
        {
            // SHOT-v2 3.5: from u 0.03 to u 0.28, the cut's lower end, on the drawn outline; the strip reaches up the back.
            var t = new AnchorTuning();
            var foot = new Vector2[4];
            AnchorProjection.Footprint(t, foot);
            float cw = t.beamCut.x * t.surfaceSize.x, ch = t.beamCut.y * t.surfaceSize.y;
            Assert.That(foot[0].x, Is.EqualTo(.03f * t.surfaceSize.x).Within(1e-5f));
            Assert.That(foot[0].y, Is.EqualTo(ch * (1 - foot[0].x / cw)).Within(1e-5f), "a is on the cut");
            Assert.That(foot[1].x, Is.EqualTo(cw).Within(1e-5f), "b is the cut's lower end");
            Assert.That(foot[1].y, Is.EqualTo(0).Within(1e-5f));
            var edge = foot[1] - foot[0];
            var up = foot[3] - foot[0];
            Assert.That(Vector2.Dot(edge, up), Is.EqualTo(0).Within(1e-6f), "the strip is square to the near edge");
            Assert.That(up.y, Is.GreaterThan(0), "the strip reaches into the surface");
            Assert.That(up.magnitude, Is.EqualTo(t.beamReach).Within(1e-5f));
            // On the bottom edge past the cut, and the whole cut when beamFoot is empty.
            Assert.That(AnchorProjection.LowerOutline(cw + .01f, cw, ch).y, Is.EqualTo(0));
            t.beamFoot = Vector2.zero;
            AnchorProjection.Footprint(t, foot);
            Assert.That(Vector2.Distance(foot[0], new Vector2(0, ch)), Is.LessThan(1e-5f));
            Assert.That(Vector2.Distance(foot[1], new Vector2(cw, 0)), Is.LessThan(1e-5f));
        }

        [Test] public void TheLightLiesBehindThePlaneByLightInSurfaceZ()
        {
            var t = new AnchorTuning();
            var pose = DesignPose(t, DesignLight);
            var e = AnchorGeometry.InSurface(pose, t.surfaceSize, DesignLight);
            Assert.That(Vector3.Distance(e, t.lightInSurface), Is.LessThan(1e-5f), "measured back = tuned");
            Assert.That(e.z, Is.EqualTo(.022f).Within(1e-5f), "2.2 cm behind the plane");
            // Behind = on the far side of the plane from the eye: the eye (lens origin) is in front.
            var eye = AnchorGeometry.InSurface(pose, t.surfaceSize, Vector3.zero);
            Assert.That(eye.z, Is.LessThan(-.3f), "the eye is in front of the plane");
            Assert.That(Mathf.Sign(e.z), Is.Not.EqualTo(Mathf.Sign(eye.z)), "light and eye on opposite sides: the surface stands between them");
            // Every point of the cone (light to footprint) is therefore behind or on the plane.
            AnchorGeometry.CutEnds(pose, t.surfaceSize, t.beamCut, out var upper, out var lower);
            for (float f = 0; f <= 1; f += .1f)
            {
                Assert.That(AnchorGeometry.InSurface(pose, t.surfaceSize, Vector3.Lerp(DesignLight, upper, f)).z, Is.GreaterThanOrEqualTo(-1e-5f));
                Assert.That(AnchorGeometry.InSurface(pose, t.surfaceSize, Vector3.Lerp(DesignLight, lower, f)).z, Is.GreaterThanOrEqualTo(-1e-5f));
            }
            // SHOT-v2 3.4: 3D gaps from the light to the cut edge and to the virtual corner.
            var corner = AnchorGeometry.VirtualCorner(pose, t.surfaceSize);
            Assert.That(Vector3.Distance(DesignLight, corner), Is.EqualTo(.0538f).Within(.0006f));
            var cut = lower - upper;
            var nearest = upper + cut * Mathf.Clamp01(Vector3.Dot(DesignLight - upper, cut) / cut.sqrMagnitude);
            Assert.That(Vector3.Distance(DesignLight, nearest), Is.EqualTo(.0393f).Within(.0006f));
        }

        [Test] public void MovingTheLightMovesEveryCornerByTheSameAmount()
        {
            var t = new AnchorTuning();
            var rotation = Quaternion.Euler(10, -33, 4) * Quaternion.Euler(t.surfaceEuler);
            var a = AnchorGeometry.FromLight(DesignLight, rotation, t.surfaceSize, t.lightInSurface);
            var shift = new Vector3(.01f, .013f, -.007f);
            var b = AnchorGeometry.FromLight(DesignLight + shift, rotation, t.surfaceSize, t.lightInSurface);
            var ca = new Vector3[4];
            var cb = new Vector3[4];
            AnchorGeometry.Corners(a, t.surfaceSize, ca);
            AnchorGeometry.Corners(b, t.surfaceSize, cb);
            for (int i = 0; i < 4; i++) Assert.That(Vector3.Distance(cb[i] - ca[i], shift), Is.LessThan(1e-5f), "corner " + i);
            // Turning the rotation pivots on the light: the light keeps its place in the surface's frame.
            var turned = AnchorGeometry.FromLight(DesignLight, Quaternion.Euler(0, 6, 0) * rotation, t.surfaceSize, t.lightInSurface);
            Assert.That(Vector3.Distance(AnchorGeometry.InSurface(turned, t.surfaceSize, DesignLight), t.lightInSurface), Is.LessThan(1e-5f));
        }

        [Test] public void UnfoldOriginIsWhereTheEyeRayThroughTheLightMeetsThePlane()
        {
            var t = new AnchorTuning();
            var pose = DesignPose(t, DesignLight);
            Assert.That(AnchorGeometry.UnfoldOrigin(Vector3.zero, DesignLight, pose, t.surfaceSize, out var uv), Is.True);
            Assert.That(Vector2.Distance(uv, new Vector2(.137f, -.114f)), Is.LessThan(.005f), uv.ToString("F4"));
            // The point is on the eye ray through the light.
            var hit = pose.Point(AnchorGeometry.UvToLocal(uv, t.surfaceSize));
            Assert.That(Vector3.Angle(hit, DesignLight), Is.LessThan(.01f));
            Assert.That(hit.magnitude, Is.LessThan(DesignLight.magnitude), "the plane is nearer the eye than the light");
        }

        [Test] public void BeamAndGlowDrawBeforeTheBackdropAndTheSurface()
        {
            Assert.That(AnchorProjection.QueueBeam, Is.LessThan(AnchorProjection.QueueBackdrop));
            Assert.That(AnchorProjection.QueueGlow, Is.LessThan(AnchorProjection.QueueBackdrop));
            Assert.That(AnchorProjection.QueueBackdrop, Is.LessThan(AnchorProjection.QueueSurface));
            Assert.That(AnchorProjection.QueueSurface, Is.LessThan(AnchorProjection.QueueFrame));
            Assert.That(AnchorProjection.QueueBeam, Is.EqualTo(2998));
            Assert.That(AnchorProjection.QueueGlow, Is.EqualTo(2999));
            var beam = Resources.Load<Shader>(AnchorProjection.BeamShader);
            Assert.That(beam, Is.Not.Null);
            Assert.That(beam.renderQueue, Is.EqualTo(2998), "the shader's own queue tag says the same (Transparent-2)");
        }

        [Test] public void ConeGrowsOutOfTheLightBeforeTheSurfaceReveals()
        {
            var t = new AnchorTuning();
            Assert.That(AnchorGeometry.ConeGrowth(0, t.beamLead), Is.Zero, "at Unfold01 0 the cone's far points are the light");
            Assert.That(AnchorGeometry.ConeGrowth(t.beamLead, t.beamLead), Is.EqualTo(1).Within(1e-5f), "the cone reaches the surface at beamLead");
            Assert.That(AnchorGeometry.ConeGrowth(1, t.beamLead), Is.EqualTo(1));
            Assert.That(AnchorGeometry.SurfaceReveal(.6f * t.beamLead, t.beamLead), Is.Zero, "the reveal starts once the cone has gone 60 %");
            Assert.That(AnchorGeometry.SurfaceReveal(.15f, t.beamLead), Is.Zero, "T18: nothing of the surface at 0.15");
            Assert.That(AnchorGeometry.SurfaceReveal(1, t.beamLead), Is.EqualTo(1));
            // T18 at 0.5: the revealed disc from the unfold origin holds the cut's middle but not the top-right corner.
            var origin = new Vector2(.137f, -.114f);
            float radius = AnchorGeometry.RevealRadius(origin, t.surfaceSize, AnchorGeometry.SurfaceReveal(.5f, t.beamLead));
            Vector2 Metres(Vector2 uv) => new Vector2(uv.x * t.surfaceSize.x, uv.y * t.surfaceSize.y);
            var cutMiddle = new Vector2(t.beamCut.x * .5f, t.beamCut.y * .5f);
            Assert.That(Vector2.Distance(Metres(cutMiddle), Metres(origin)), Is.LessThan(radius));
            Assert.That(Vector2.Distance(Metres(Vector2.one), Metres(origin)), Is.GreaterThan(radius));
            // The disc reaches the farthest corner at 1.
            Assert.That(AnchorGeometry.RevealRadius(origin, t.surfaceSize, 1), Is.GreaterThan(Vector2.Distance(Metres(Vector2.one), Metres(origin))));
        }

        [Test] public void ProjectionWaitsForTheArmExceptUnderReducedMotion()
        {
            var t = new AnchorTuning();
            // The gate itself, with the composition pass's 0.85.
            Assert.That(AnchorTimeline.ProjectionFree(true, .5f, false, .85f), Is.False, "the device is not there yet");
            Assert.That(AnchorTimeline.ProjectionFree(true, .86f, false, .85f), Is.True);
            Assert.That(AnchorTimeline.ProjectionFree(false, 1, false, t.projectAfterRaise), Is.False, "third person: not arrived");
            Assert.That(AnchorTimeline.ProjectionFree(true, 0, true, .85f), Is.True, "Reduced Motion fades without waiting");
            // Driven as the controller drives it: with a gate the unfold starts only after the arm is that far up.
            var gated = new AnchorTimeline();
            float firstUnfoldRaise = -1;
            for (int i = 0; i < 120; i++)
            {
                bool free = AnchorTimeline.ProjectionFree(true, gated.Raise01, false, .85f);
                gated.Step(true, true, free, false, Dt, t);
                if (firstUnfoldRaise < 0 && gated.Unfold01 > 0) firstUnfoldRaise = gated.Raise01;
            }
            Assert.That(firstUnfoldRaise, Is.GreaterThanOrEqualTo(.85f));
            Assert.That(gated.Unfold01, Is.EqualTo(1).Within(1e-4f), "open within a second");
            // review-2 finding 11 (25 Nov 2026): the default keeps ARCHITECTURE 3.4's timing in first person: the unfold
            // starts about 0.08 s after the raise begins (the cone grows out of the rising device) and is done by about
            // 0.34 s (projectAfterRaise 0.01 adds about a hundredth of a second).
            var line = new AnchorTimeline();
            float t0 = -1, t1 = -1, time = 0;
            for (int i = 0; i < 120; i++)
            {
                bool free = AnchorTimeline.ProjectionFree(true, line.Raise01, false, t.projectAfterRaise);
                line.Step(true, true, free, false, Dt, t);
                time += Dt;
                if (t0 < 0 && line.Unfold01 > 0) t0 = time;
                if (t1 < 0 && line.Unfold01 >= 1 - 1e-4f) t1 = time;
            }
            Assert.That(t0, Is.InRange(.07f, .12f), "the unfold starts about 0.08 s after the raise begins");
            Assert.That(t1, Is.InRange(.32f, .38f), "unfolded by about 0.34 s");
            Assert.That(line.PointerAccepted(t), Is.True);
        }

        // task a3-shot (25 Nov 2026, native check O1 on run rig-chk1): the first frame of an opening is often long (its dt is
        // the frame before the key's). Asked with the raise before the step, the gate lost that whole frame to the unfold.
        [Test] public void ALongFirstFrameCountsTowardTheUnfoldAsTheControllerAsksIt()
        {
            var t = new AnchorTuning();
            var line = new AnchorTimeline();
            float first = .05f, time = 0, t0 = -1;
            for (int i = 0; i < 120 && t0 < 0; i++)
            {
                float dt = i == 0 ? first : Dt;
                bool free = AnchorTimeline.ProjectionFree(true, line.RaiseAfter(true, true, dt, t), false, t.projectAfterRaise);
                if (i == 0) Assert.That(free, Is.True, "the step that starts the raise also frees the projection");
                line.Step(true, true, free, false, dt, t);
                time += dt;
                if (line.Unfold01 > 0) t0 = time;
            }
            Assert.That(t0, Is.InRange(t.unfoldDelay, t.unfoldDelay + .02f), "the unfold starts unfoldDelay after the raise began");
            // A weapon still up (the arm not free) holds both, as before.
            var held = new AnchorTimeline();
            Assert.That(held.RaiseAfter(true, false, .05f, t), Is.Zero);
            Assert.That(AnchorTimeline.ProjectionFree(true, held.RaiseAfter(true, false, .05f, t), false, t.projectAfterRaise), Is.False);
        }

        [Test] public void RayToPanelRoundTripsOnATiltedSurface()
        {
            var t = new AnchorTuning();
            var lensPosition = new Vector3(3, 1.65f, -2);
            var lensRotation = Quaternion.Euler(12, -37, 0);
            var pose = AnchorGeometry.InLens(lensPosition, lensRotation, new Vector3(.105f, .038f, .332f), new Vector3(-6, 16, -1.5f));
            var panel = new Vector2(1000, 759);
            var texture = new Vector2Int(1500, 1138);
            foreach (var uv in new[] { new Vector2(.5f, .5f), new Vector2(.02f, .97f), new Vector2(.93f, .08f), new Vector2(.31f, .62f) })
            {
                var world = pose.Point(AnchorGeometry.UvToLocal(uv, t.surfaceSize));
                var ray = new Ray(lensPosition, (world - lensPosition).normalized);
                Assert.That(AnchorGeometry.RayToUv(ray, pose, t.surfaceSize, out var back), Is.True);
                Assert.That(Vector2.Distance(back, uv), Is.LessThan(1e-4f));
                Assert.That(AnchorGeometry.OnSurface(back), Is.True);
                // Panel units and texture pixels both run from the top-left.
                var panelPoint = AnchorGeometry.UvToPanel(back, panel);
                Assert.That(Vector2.Distance(AnchorGeometry.PanelToUv(panelPoint, panel), uv), Is.LessThan(1e-4f));
                var pixel = AnchorGeometry.UvToTexture(back, texture);
                Assert.That(pixel.x, Is.EqualTo(uv.x * texture.x).Within(.05f));
                Assert.That(pixel.y, Is.EqualTo((1 - uv.y) * texture.y).Within(.05f));
            }
            // The top-left of the panel is the surface's top-left corner.
            Assert.That(AnchorGeometry.PanelToUv(Vector2.zero, panel), Is.EqualTo(new Vector2(0, 1)));
            // A ray pointing away misses; a ray off the side hits the plane outside the surface.
            Assert.That(AnchorGeometry.RayToUv(new Ray(lensPosition, -(pose.position - lensPosition).normalized), pose, t.surfaceSize, out _), Is.False);
            var aside = pose.Point(AnchorGeometry.UvToLocal(new Vector2(1.4f, .5f), t.surfaceSize));
            Assert.That(AnchorGeometry.RayToUv(new Ray(lensPosition, (aside - lensPosition).normalized), pose, t.surfaceSize, out var off), Is.True);
            Assert.That(AnchorGeometry.OnSurface(off), Is.False);
        }

        [Test] public void OutlineHasChamfersAndTheBeamCut()
        {
            var size = new Vector2(.414f, .314f);
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(.5f, .5f), size, .012f, new Vector2(.16f, .07f)), Is.LessThan(-.1f));
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(0, 1), size, .012f, Vector2.zero), Is.GreaterThan(0), "top-left chamfer");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(1, 1), size, .012f, Vector2.zero), Is.GreaterThan(0), "top-right chamfer");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(1, 0), size, .012f, Vector2.zero), Is.GreaterThan(0), "bottom-right chamfer");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(.03f, .03f), size, .012f, new Vector2(.16f, .07f)), Is.GreaterThan(0), "beam cut");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(.03f, .03f), size, .012f, Vector2.zero), Is.LessThan(0), "no cut, inside");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(.5f, 1), size, .012f, Vector2.zero), Is.EqualTo(0).Within(1e-5f), "on the top edge");
            // review-2 finding 17: one chamfer per corner (top-left, top-right, bottom-right), concept 1's proportions.
            var t = new AnchorTuning();
            var cuts = t.Chamfers;
            Assert.That(cuts.y, Is.GreaterThan(cuts.z), "the top-right chamfer is the largest");
            Assert.That(cuts.x, Is.LessThanOrEqualTo(cuts.z), "a notch at the top-left");
            Assert.That(cuts.y, Is.LessThan(.0166f * .7f), "smaller than the shot pass's 44-unit cut");
            var just = new Vector2(1 - .006f / size.x, 1 - .002f / size.y);
            Assert.That(AnchorGeometry.OutlineDistance(just, size, new Vector3(.004f, .012f, .004f), Vector2.zero), Is.GreaterThan(0), "inside the top-right cut");
            Assert.That(AnchorGeometry.OutlineDistance(just, size, new Vector3(.004f, .002f, .004f), Vector2.zero), Is.LessThan(0), "a smaller top-right cut leaves it");
            Assert.That(AnchorGeometry.OutlineDistance(new Vector2(.5f, .5f), size, .012f, Vector2.zero),
                Is.EqualTo(AnchorGeometry.OutlineDistance(new Vector2(.5f, .5f), size, Vector3.one * .012f, Vector2.zero)), "the float form is the even one");
            t.cornerCuts = -Vector3.one;
            Assert.That(t.Chamfers, Is.EqualTo(Vector3.one * t.cornerCut), "negative cornerCuts fall back to cornerCut");
        }

        [Test] public void TextureFollowsTheProjectedSizeAndKeepsThePanelAspect()
        {
            var size = AnchorGeometry.TextureSize(850, 640, 1.318f, 1.5f, 4096, 512);
            Assert.That(size.x, Is.EqualTo(1275).Within(2));
            Assert.That(size.x / (float)size.y, Is.EqualTo(1.318f).Within(.01f));
            var tall = AnchorGeometry.TextureSize(400, 640, 1.318f, 1.5f, 4096, 512);
            Assert.That(tall.x, Is.EqualTo(Mathf.RoundToInt(640 * 1.318f * 1.5f)).Within(2), "the larger reading wins");
            var huge = AnchorGeometry.TextureSize(9000, 9000, 1.318f, 1.5f, 4096, 512);
            Assert.That(Mathf.Max(huge.x, huge.y), Is.LessThanOrEqualTo(4096));
            var tiny = AnchorGeometry.TextureSize(10, 10, 1.318f, 1.5f, 4096, 512);
            Assert.That(tiny.x, Is.EqualTo(512));
            var extent = AnchorGeometry.ProjectedExtent(new Vector2(0, 0), new Vector2(100, 2), new Vector2(98, 80), new Vector2(-4, 70));
            Assert.That(extent.x, Is.EqualTo(Vector2.Distance(new Vector2(-4, 70), new Vector2(98, 80))).Within(1e-3f));
            Assert.That(extent.y, Is.EqualTo(Vector2.Distance(new Vector2(100, 2), new Vector2(98, 80))).Within(1e-3f));
        }

        [Test] public void TuningIsSetByNameAndWrittenOut()
        {
            var t = new AnchorTuning();
            int revision = t.Revision;
            Assert.That(t.TrySet("surfaceLag", new[] { 9f }, out _), Is.True);
            Assert.That(t.surfaceLag, Is.EqualTo(9));
            Assert.That(t.TrySet("lightFallback", new[] { .2f, .05f, .6f }, out _), Is.True);
            Assert.That(t.lightFallback, Is.EqualTo(new Vector3(.2f, .05f, .6f)));
            Assert.That(t.TrySet("followLight", new[] { 0f }, out _), Is.True);
            Assert.That(t.followLight, Is.False);
            Assert.That(t.TrySet("surfaceCenter", new[] { .2f, .05f, .6f }, out _), Is.False, "retired: the position comes from the light");
            Assert.That(t.TrySet("surfaceSize", new[] { .5f, .35f }, out _), Is.True);
            Assert.That(t.TrySet("flipTextureV", new[] { 1f }, out _), Is.True);
            Assert.That(t.flipTextureV, Is.True);
            Assert.That(t.TrySet("beamRays", new[] { 14.2f }, out _), Is.True);
            Assert.That(t.beamRays, Is.EqualTo(14));
            Assert.That(t.TrySet("lightColor", new[] { 1f, .5f, .25f }, out _), Is.True);
            Assert.That(t.lightColor, Is.EqualTo(new Color(1, .5f, .25f, 1)));
            Assert.That(t.Revision, Is.GreaterThan(revision));
            Assert.That(t.TrySet("nope", new[] { 1f }, out var unknown), Is.False);
            Assert.That(unknown, Does.Contain("nope"));
            Assert.That(t.TrySet("lightFallback", new[] { 1f }, out _), Is.False, "wrong count");
            Assert.That(t.TrySet("surfaceLag", new[] { float.NaN }, out _), Is.False);
            Assert.That(t.TrySet("Revision", new[] { 1f }, out _), Is.False, "not a tuning field");
            var json = t.ToJson();
            foreach (var key in AnchorTuning.Keys()) Assert.That(json, Does.Contain("\"" + key + "\""), key);
            var copy = t.Clone();
            Assert.That(copy.surfaceLag, Is.EqualTo(9));
        }

        [Test] public void ShadersAndHostStylesShipFromResources()
        {
            foreach (var path in new[] { AnchorProjection.HologramShader, AnchorProjection.BackdropShader, AnchorProjection.BeamShader, "Interface/Shaders/AnchorFlat" })
            {
                var shader = Resources.Load<Shader>(path);
                Assert.That(shader, Is.Not.Null, path);
                Assert.That(ShaderUtil.ShaderHasError(shader), Is.False, path + " compiles");
            }
            Assert.That(Resources.Load<StyleSheet>(AnchorSurface.StylePath), Is.Not.Null);
        }
    }
}
