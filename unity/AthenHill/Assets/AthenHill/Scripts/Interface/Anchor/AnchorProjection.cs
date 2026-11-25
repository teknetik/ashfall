using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace AthenHill
{
    /// What the Anchor draws in the world (ARCHITECTURE 3.1): the workspace surface with the panel texture, a backdrop a
    /// few millimetres behind it, a frame layer a few millimetres in front, the beam from the device's light edge to the
    /// back of the surface along its cut edge, a glow at the light edge and a small cyan point light there. Everything is
    /// on the ViewModel layer, so only the first-person overlay camera draws it, after the main camera and with the arm's
    /// depth (with AnchorTuning.armGrade 2 the drawn parts move to panelLayer, drawn by a second overlay camera after the
    /// first; the light stays on the ViewModel layer, where it lights the arm). Shaders load from
    /// Resources/Interface/Shaders, so they ship with the player.
    public sealed class AnchorProjection : IDisposable
    {
        public const string HologramShader = "Interface/Shaders/AnchorHologram";
        public const string BackdropShader = "Interface/Shaders/AnchorBackdrop";
        public const string BeamShader = "Interface/Shaders/AnchorBeam";
        // Lit from behind (owner, 24 Nov 2026: "It projects from the back not the front"): the light edge lies behind the
        // surface's plane and the cone meets the back of the surface, so the beam and the emitter glow draw FIRST and the
        // backdrop and the surface draw over them. The content therefore always covers the rays; they are seen directly
        // only in the gap between the device and the cut edge, and through the backing as a soft glow. Depth test LEqual
        // with no depth write, so the arm and the device still hide the beam where they are in front of it.
        public const int QueueBeam = 2998, QueueGlow = 2999, QueueBackdrop = 3000, QueueSurface = 3001, QueueFrame = 3003;

        static readonly int MainTex = Shader.PropertyToID("_MainTex"), Mode = Shader.PropertyToID("_Mode"), Size = Shader.PropertyToID("_Size"),
            Outline = Shader.PropertyToID("_Outline"), BackingColor = Shader.PropertyToID("_BackingColor"), BackingOpacity = Shader.PropertyToID("_BackingOpacity"),
            EdgeColor = Shader.PropertyToID("_EdgeColor"), EdgeCore = Shader.PropertyToID("_EdgeCore"), EdgeWidth = Shader.PropertyToID("_EdgeWidth"),
            EdgeIntensity = Shader.PropertyToID("_EdgeIntensity"), GlowStrength = Shader.PropertyToID("_GlowStrength"), GlowMip = Shader.PropertyToID("_GlowMip"),
            Shimmer = Shader.PropertyToID("_Shimmer"), ContentGain = Shader.PropertyToID("_ContentGain"), Unfold = Shader.PropertyToID("_Unfold"),
            Fade = Shader.PropertyToID("_Fade"), UnfoldOrigin = Shader.PropertyToID("_UnfoldOrigin"), Switch = Shader.PropertyToID("_Switch"),
            FlipV = Shader.PropertyToID("_FlipV"), Premultiplied = Shader.PropertyToID("_Premultiplied"), CornerLength = Shader.PropertyToID("_CornerLength"),
            FrameIntensity = Shader.PropertyToID("_FrameIntensity"), AnchorTime = Shader.PropertyToID("_AnchorTime"), GridStep = Shader.PropertyToID("_GridStep"),
            Color = Shader.PropertyToID("_Color"), Fill = Shader.PropertyToID("_Fill"), Intensity = Shader.PropertyToID("_Intensity"),
            Rays = Shader.PropertyToID("_Rays"), ContentBias = Shader.PropertyToID("_ContentBias"),
            CutGlow = Shader.PropertyToID("_CutGlow"), CutGlowWidth = Shader.PropertyToID("_CutGlowWidth"),
            Softness = Shader.PropertyToID("_Softness"), Streaks = Shader.PropertyToID("_Streaks"), Foot = Shader.PropertyToID("_Foot"),
            Corners = Shader.PropertyToID("_Corners"), EdgeInner = Shader.PropertyToID("_EdgeInner"), MarkWidth = Shader.PropertyToID("_MarkWidth"),
            MarkInset = Shader.PropertyToID("_MarkInset"), Falloff = Shader.PropertyToID("_Falloff"), Source = Shader.PropertyToID("_Source"),
            Grid = Shader.PropertyToID("_Grid"), Veil = Shader.PropertyToID("_Veil");

        readonly GameObject root;
        readonly Mesh quad, beamMesh, glowMesh;
        readonly Material surfaceMaterial, frameMaterial, backdropMaterial, beamMaterial, glowMaterial;
        readonly MeshRenderer surface, frame, backdrop, beam, glow;
        readonly Light light;
        readonly List<Vector3> beamVertices = new List<Vector3>();
        readonly List<Vector2> beamUvs = new List<Vector2>(), beamWeights = new List<Vector2>();
        readonly List<int> beamTriangles = new List<int>();
        readonly Vector3[] glowVertices = new Vector3[4];
        readonly Vector2[] footprint = new Vector2[4];
        readonly Vector3[] footprintWorld = new Vector3[4], coneFar = new Vector3[4];
        bool shown;

        public bool Ready { get; }
        public Light EmitterLight => light;
        /// The beam's footprint on the back of the surface (world, this frame): the cut's upper end, its lower end, and the
        /// strip's far corners beamReach inward.
        public Vector3[] FootprintWorld => footprintWorld;
        /// The cone's far end this frame (world): the footprint while the cone is grown, nearer the light while it grows.
        public Vector3[] ConeFar => coneFar;
        /// How far the cone has grown toward the surface (0..1), the surface reveal (0..1) and the beam weight this frame.
        public float ConeGrowth { get; private set; }
        public float SurfaceReveal { get; private set; }
        public float BeamWeight { get; private set; }
        /// The fan's strength this frame after the daylight scale (beamIntensity x lerp(1, beamDay, ambient)).
        public float BeamLevel { get; private set; }
        /// The fan's falloff and its veil this frame (beamFade/beamFadeDay and beamVeil after the daylight lerp; QA).
        public float BeamFade { get; private set; }
        public float BeamVeil { get; private set; }
        public bool BeamDrawn => beam && beam.enabled;

        public AnchorProjection(int layer)
        {
            var hologram = Resources.Load<Shader>(HologramShader);
            var backdropShader = Resources.Load<Shader>(BackdropShader);
            var beamShader = Resources.Load<Shader>(BeamShader);
            if (!hologram || !backdropShader || !beamShader)
            {
                Debug.LogWarning("Anchor shaders missing under Resources/Interface/Shaders; the workspace stays on the screen.");
                return;
            }
            // A root at the origin with no parent, so world poses are written directly.
            root = new GameObject("Anchor projection");
            root.layer = layer;
            quad = BuildQuad();
            surfaceMaterial = Make(hologram, QueueSurface, "Anchor surface");
            frameMaterial = Make(hologram, QueueFrame, "Anchor frame");
            frameMaterial.SetFloat(Mode, 1);
            backdropMaterial = Make(backdropShader, QueueBackdrop, "Anchor backdrop");
            beamMaterial = Make(beamShader, QueueBeam, "Anchor beam");
            glowMaterial = Make(beamShader, QueueGlow, "Anchor emitter glow");
            glowMaterial.SetFloat(Mode, 1);
            beamMesh = new Mesh { name = "Anchor beam" };
            beamMesh.MarkDynamic();
            glowMesh = new Mesh { name = "Anchor emitter glow" };
            glowMesh.MarkDynamic();
            glowMesh.SetVertices(glowVertices);
            glowMesh.SetUVs(0, new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) });
            glowMesh.SetTriangles(new[] { 0, 3, 2, 0, 2, 1 }, 0);
            backdrop = Part("Anchor backdrop", quad, backdropMaterial, layer);
            beam = Part("Anchor beam", beamMesh, beamMaterial, layer);
            surface = Part("Anchor surface", quad, surfaceMaterial, layer);
            frame = Part("Anchor frame", quad, frameMaterial, layer);
            glow = Part("Anchor emitter glow", glowMesh, glowMaterial, layer);
            var lightObject = new GameObject("Anchor emitter light") { layer = layer };
            lightObject.transform.SetParent(root.transform, false);
            light = lightObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.shadows = LightShadows.None;
            light.enabled = false;
            root.SetActive(false);
            Ready = true;
        }

        static Material Make(Shader shader, int queue, string name) =>
            new Material(shader) { name = name, renderQueue = queue, hideFlags = HideFlags.DontSave };

        MeshRenderer Part(string name, Mesh mesh, Material material, int layer)
        {
            var go = new GameObject(name) { layer = layer };
            go.transform.SetParent(root.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            renderer.allowOcclusionWhenDynamic = false;
            return renderer;
        }

        /// A unit quad facing its local -z (front), UV (0,0) at the bottom-left, like Unity's Quad.
        static Mesh BuildQuad()
        {
            var mesh = new Mesh { name = "Anchor quad" };
            mesh.SetVertices(new[] { new Vector3(-.5f, -.5f, 0), new Vector3(.5f, -.5f, 0), new Vector3(.5f, .5f, 0), new Vector3(-.5f, .5f, 0) });
            mesh.SetUVs(0, new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) });
            mesh.SetNormals(new[] { Vector3.back, Vector3.back, Vector3.back, Vector3.back });
            mesh.SetTriangles(new[] { 0, 3, 2, 0, 2, 1 }, 0);
            mesh.RecalculateBounds();
            return mesh;
        }

        public void Show(bool on)
        {
            if (!Ready || shown == on) return;
            shown = on;
            root.SetActive(on);
            if (!on && light) light.enabled = false;
        }

        int layer = -1;
        /// The layer the drawn parts are on (the emitter light keeps its own: it lights the arm, which the first-person
        /// overlay camera draws). armGrade 2 moves the parts to AnchorTuning.panelLayer, which only the second overlay
        /// camera sees, so the workspace is drawn after the grade the arm goes through.
        public int Layer => layer >= 0 ? layer : root ? root.layer : -1;

        public void SetLayer(int value)
        {
            if (!Ready || value < 0 || value > 31 || value == Layer) return;
            layer = value;
            root.layer = value;
            foreach (var r in new Renderer[] { surface, frame, backdrop, beam, glow })
                if (r) r.gameObject.layer = value;
        }

        /// Places and feeds every part for this frame. pose: the surface's world pose (placed from the light). unfold: the
        /// unfold drawn (0..1, eased). emitter: the light edge's centre (world), emitterHalf: half the light edge as a world
        /// vector along the device. unfoldOrigin: where the reveal starts, in surface UV (the eye's ray through the light on
        /// the plane). lens: the view camera. ambient: 1 in full daylight, 0 at night and indoors (the backing's input):
        /// the beam's strength follows it (beamDay).
        public void Apply(AnchorGeometry.Pose pose, AnchorTuning t, AnchorTimeline timeline, float unfold, Texture panel, float backingOpacity,
            Vector3 emitter, Vector3 emitterHalf, bool emitterValid, Vector2 unfoldOrigin, Transform lens, float time, float ambient = 0)
        {
            if (!Ready || !shown) return;
            // The fan's strength this frame: all of beamIntensity at night and indoors, beamDay of it in full daylight
            // (review-2 finding 5: by day the fan clipped to white fog over the sand).
            float beamLevel = Mathf.Max(0, t.beamIntensity) * Mathf.Lerp(1, Mathf.Max(0, t.beamDay), Mathf.Clamp01(ambient));
            BeamLevel = beamLevel;
            var size = t.surfaceSize;
            Place(surface.transform, pose, 0, new Vector3(size.x, size.y, 1));
            Place(frame.transform, pose, -Mathf.Max(0, t.frameDepth), new Vector3(size.x, size.y, 1));
            float scale = Mathf.Max(.5f, t.backdropScale);
            Place(backdrop.transform, pose, Mathf.Max(0, t.backdropDepth), new Vector3(size.x * scale, size.y * scale, 1));

            float raise = timeline.Raise01;
            bool reduced = timeline.reduced;
            // The cone grows out of the light first; the surface reveal starts once it has nearly reached the plane. Under
            // Reduced Motion nothing moves: the cone is whole and everything fades with the unfold.
            float grow = reduced ? 1 : AnchorGeometry.ConeGrowth(unfold, t.beamLead);
            float reveal = reduced ? unfold : AnchorGeometry.SurfaceReveal(unfold, t.beamLead);
            ConeGrowth = grow;
            SurfaceReveal = reveal;
            float shimmerTime = reduced ? 0 : time;
            var chamfers = t.Chamfers;
            var outline = new Vector4(chamfers.y, Mathf.Clamp01(t.beamCut.x), Mathf.Clamp01(t.beamCut.y), 0);
            var origin = new Vector4(unfoldOrigin.x, unfoldOrigin.y, 0, 0);
            Shared(surfaceMaterial, t, size, outline, origin, reveal, reduced, shimmerTime);
            Shared(frameMaterial, t, size, outline, origin, reveal, reduced, shimmerTime);
            frameMaterial.SetFloat(MarkWidth, Mathf.Max(0, t.frameMarkWidth));
            frameMaterial.SetFloat(MarkInset, Mathf.Max(0, t.frameMarkInset));
            surfaceMaterial.SetFloat(EdgeInner, Mathf.Max(0, t.edgeInner));
            surfaceMaterial.SetTexture(MainTex, panel ? panel : Texture2D.blackTexture);
            surfaceMaterial.SetColor(BackingColor, t.backingColor);
            surfaceMaterial.SetFloat(BackingOpacity, Mathf.Clamp01(backingOpacity));
            surfaceMaterial.SetFloat(EdgeWidth, Mathf.Max(1e-4f, t.edgeWidth));
            surfaceMaterial.SetFloat(GlowStrength, Mathf.Max(0, t.glowStrength));
            surfaceMaterial.SetFloat(GlowMip, Mathf.Max(0, t.glowMip));
            // Content at mip 0: minus the LOD the supersample alone would give (the small-window supersample below 1000 px).
            surfaceMaterial.SetFloat(ContentBias, -Mathf.Log(t.SupersampleFor(Screen.height), 2));
            surfaceMaterial.SetFloat(Shimmer, reduced ? 0 : Mathf.Max(0, t.shimmer));
            surfaceMaterial.SetFloat(ContentGain, Mathf.Max(0, t.contentGain));
            surfaceMaterial.SetFloat(Switch, timeline.Switch01);
            surfaceMaterial.SetFloat(FlipV, t.flipTextureV ? 1 : 0);
            surfaceMaterial.SetFloat(Premultiplied, t.contentPremultiplied ? 1 : 0);
            frameMaterial.SetFloat(CornerLength, Mathf.Max(0, t.frameCornerLength));
            frameMaterial.SetFloat(FrameIntensity, Mathf.Max(0, t.frameIntensity));

            backdropMaterial.SetVector(Size, new Vector4(size.x * scale, size.y * scale, 0, 0));
            backdropMaterial.SetFloat(GridStep, Mathf.Max(.002f, t.backdropGridStep));
            backdropMaterial.SetColor(Color, t.gridColor);
            backdropMaterial.SetFloat(Intensity, Mathf.Max(0, t.backdropIntensity));
            backdropMaterial.SetFloat(Unfold, reveal);
            backdropMaterial.SetFloat(Fade, reduced ? 1 : 0);
            backdropMaterial.SetVector(UnfoldOrigin, origin);

            // The beam needs the arm up and the projection running; it fades in over the first moments of the unfold
            // while the cone grows (and out again during the collapse, when the cone shrinks back into the device).
            float beamWeight = emitterValid ? raise * Mathf.Clamp01(unfold * (reduced ? 1 : 8)) : 0;
            BeamWeight = beamWeight;
            bool beamOn = beamWeight > 1e-3f && beamLevel > 0;
            beam.enabled = beamOn;
            glow.enabled = beamOn;
            // The landing light along the cut edge on the surface's front, once the cone has reached it (it is beam light:
            // off with the beam).
            float landing = beamOn ? Mathf.Max(0, t.cutGlow) * beamWeight * Mathf.Clamp01(beamLevel) * Mathf.Clamp01((grow - .85f) / .15f) : 0;
            surfaceMaterial.SetFloat(CutGlow, landing);
            surfaceMaterial.SetFloat(CutGlowWidth, Mathf.Max(1e-4f, t.cutGlowWidth));
            // Where the landing light runs: the span of the lower edge the fan meets (x < y), else the beam cut.
            surfaceMaterial.SetVector(Foot, new Vector4(Mathf.Clamp01(t.beamFoot.x), Mathf.Clamp01(t.beamFoot.y), 0, 0));
            float halfEdge = emitterHalf.magnitude;
            var axis = halfEdge > 1e-6f ? emitterHalf / halfEdge : lens ? lens.right : Vector3.right;
            BuildBeam(pose, t, emitter, emitterHalf, grow, beamOn);
            if (beamOn)
            {
                // By day the fan fades more slowly (beamFadeDay) and veils a little of the sand behind it (beamVeil), so
                // it stays cyan up to the workspace's lower edge (task a3-shot); at night and indoors neither applies.
                float day = Mathf.Clamp01(ambient);
                float fade = Mathf.Lerp(t.beamFade, t.beamFadeDay >= 0 ? t.beamFadeDay : t.beamFade, day);
                BeamFade = fade;
                BeamVeil = Mathf.Max(0, t.beamVeil) * day;
                Beam(beamMaterial, t, beamLevel * beamWeight, shimmerTime, fade, BeamVeil);
                Beam(glowMaterial, t, beamLevel * beamWeight, shimmerTime, fade, 0);
                // The glow is a camera-facing quad stretched along the light edge as it appears on screen.
                float s = Mathf.Max(.001f, t.emitterGlowSize) * .5f;
                Vector3 forward = lens ? lens.forward : Vector3.forward;
                Vector3 right = Vector3.ProjectOnPlane(axis, forward);
                if (right.sqrMagnitude < 1e-6f) right = lens ? lens.right : Vector3.right;
                right.Normalize();
                Vector3 up = Vector3.Cross(forward, right).normalized;
                float along = s + halfEdge * Vector3.ProjectOnPlane(axis, forward).magnitude;
                glowVertices[0] = emitter - right * along - up * s;
                glowVertices[1] = emitter + right * along - up * s;
                glowVertices[2] = emitter + right * along + up * s;
                glowVertices[3] = emitter - right * along + up * s;
                glowMesh.SetVertices(glowVertices);
                glowMesh.RecalculateBounds();
            }

            if (light)
            {
                bool lit = beamOn && t.lightIntensity > 0 && t.lightRange > 0;
                if (light.enabled != lit) light.enabled = lit;
                if (lit)
                {
                    light.transform.position = emitter;
                    light.color = t.lightColor;
                    light.intensity = t.lightIntensity * Mathf.Lerp(1, Mathf.Max(0, t.lightDay), Mathf.Clamp01(ambient)) * beamWeight;
                    light.range = t.lightRange;
                    light.renderingLayerMask = 1 << Mathf.Clamp(t.lightRenderingLayer, 0, 31);
                }
            }
        }

        static void Shared(Material m, AnchorTuning t, Vector2 size, Vector4 outline, Vector4 origin, float unfold, bool reduced, float time)
        {
            m.SetVector(Size, new Vector4(size.x, size.y, 0, 0));
            m.SetVector(Outline, outline);
            var chamfers = t.Chamfers;
            m.SetVector(Corners, new Vector4(chamfers.x, chamfers.y, chamfers.z, 0));
            m.SetVector(UnfoldOrigin, origin);
            m.SetFloat(Unfold, unfold);
            m.SetFloat(Fade, reduced ? 1 : 0);
            m.SetFloat(AnchorTime, time);
            m.SetColor(EdgeColor, t.edgeColor);
            m.SetColor(EdgeCore, t.edgeCore);
            m.SetFloat(EdgeIntensity, t.edgeIntensity);
        }

        /// level: the fan's strength (beamIntensity after the daylight scale) times its weight this frame.
        static void Beam(Material m, AnchorTuning t, float level, float time, float fade, float veil)
        {
            m.SetColor(Color, t.beamColor);
            m.SetColor(Fill, t.beamFill);
            m.SetFloat(Intensity, level);
            m.SetFloat(Rays, Mathf.Max(1, t.beamRays));
            m.SetFloat(Softness, Mathf.Clamp(t.beamSoftness, .01f, .5f));
            m.SetFloat(Streaks, Mathf.Clamp01(t.beamStreaks));
            m.SetFloat(Falloff, Mathf.Max(0, fade));
            m.SetFloat(Veil, Mathf.Max(0, veil));
            m.SetFloat(Source, Mathf.Max(0, t.beamSource));
            m.SetFloat(Grid, Mathf.Max(0, t.beamGrid));
            m.SetFloat(AnchorTime, time);
        }

        static void Place(Transform part, AnchorGeometry.Pose pose, float depth, Vector3 scale)
        {
            part.SetPositionAndRotation(pose.Point(new Vector3(0, 0, depth)), pose.rotation);
            part.localScale = scale;
        }

        /// The footprint the fan lands on, in metres from the surface's (virtual) bottom-left corner: a, b on the drawn
        /// lower outline (the cut, then the bottom edge) at u = beamFoot.x and beamFoot.y, and the strip's far corners
        /// beamReach up the back of the surface, square to a-b (match-reference 24 Nov 2026: "a soft fan rising from the
        /// top of the device to the workspace's lower edge"; SHOT-v2 3.5: u 0.03 to 0.28, the cut from end to end). An
        /// empty beamFoot (x >= y) lands on the whole cut.
        public static void Footprint(AnchorTuning t, Vector2[] into)
        {
            var size = t.surfaceSize;
            float cw = Mathf.Clamp01(t.beamCut.x) * size.x, ch = Mathf.Clamp01(t.beamCut.y) * size.y;
            float u0 = 0, u1 = cw > 1e-5f ? Mathf.Clamp01(t.beamCut.x) : .3f;
            if (t.beamFoot.y > t.beamFoot.x + 1e-3f) { u0 = Mathf.Clamp01(t.beamFoot.x); u1 = Mathf.Clamp01(t.beamFoot.y); }
            var a = LowerOutline(u0 * size.x, cw, ch);
            var b = LowerOutline(u1 * size.x, cw, ch);
            var edge = b - a;
            var inward = edge.sqrMagnitude > 1e-10f ? new Vector2(-edge.y, edge.x).normalized : Vector2.up;
            if (inward.y < 0) inward = -inward;
            inward *= Mathf.Max(.002f, t.beamReach);
            into[0] = a; into[1] = b; into[2] = b + inward; into[3] = a + inward;
        }

        /// The drawn lower outline at x metres from the left edge: on the cut while x is inside it, else the bottom edge.
        public static Vector2 LowerOutline(float x, float cutWidth, float cutHeight) =>
            new Vector2(x, cutWidth > 1e-5f && cutHeight > 1e-5f && x < cutWidth ? cutHeight * (1 - x / cutWidth) : 0);

        /// The beam is a soft fan of light from the light edge onto the back of a strip of the surface along its near
        /// edge: two sheets (to the near edge and to the strip's far line) whose additive overlap reads as a volume. uv.x
        /// runs across the fan (0 at the a end, 1 at the b end) and uv.y from the light (0) to the surface (1); uv1.x
        /// weights the sheet. The shader fades the fan's sides out over beamSoftness, so there is no hard wedge, and lays
        /// broad soft streaks across it rather than thin rays. With a light edge (halfEdge, a world half-vector along the
        /// device) the fan leaves a short line: each footprint point's ray starts where its position along the near edge
        /// falls on that line. The light lies behind the surface's plane, so every point of the fan is behind it too.
        /// grow (0..1): the fan's far end runs from the light (0) to the footprint (1) as the projection opens.
        void BuildBeam(AnchorGeometry.Pose pose, AnchorTuning t, Vector3 emitter, Vector3 halfEdge, float grow, bool mesh)
        {
            var size = t.surfaceSize;
            Footprint(t, footprint);
            Vector2 a = footprint[0], b = footprint[1];
            // The end of the light edge nearer the cut's upper-left end feeds that end (no crossed rays).
            var cutA = SurfacePoint(pose, size, a);
            if (Vector3.Distance(emitter + halfEdge, cutA) < Vector3.Distance(emitter - halfEdge, cutA)) halfEdge = -halfEdge;
            var cutDir = b - a;
            float cutLength2 = Mathf.Max(1e-8f, cutDir.sqrMagnitude);
            for (int i = 0; i < 4; i++)
            {
                footprintWorld[i] = SurfacePoint(pose, size, footprint[i]);
                float s = Mathf.Clamp01(Vector2.Dot(footprint[i] - a, cutDir) / cutLength2);
                coneFar[i] = Vector3.Lerp(emitter + halfEdge * (2 * s - 1), footprintWorld[i], grow);
            }
            if (!mesh) return;
            const int slices = 16;
            beamVertices.Clear(); beamUvs.Clear(); beamWeights.Clear(); beamTriangles.Clear();
            // Sheet 0: light edge to the near edge (a..b); sheet 1: to the strip's far line (a'..b'), seen mostly through
            // the backing, a little weaker.
            for (int sheet = 0; sheet < 2; sheet++)
            {
                Vector2 from = sheet == 0 ? footprint[0] : footprint[3], to = sheet == 0 ? footprint[1] : footprint[2];
                float weight = sheet == 0 ? 1 : .6f;
                for (int k = 0; k < slices; k++)
                {
                    float s0 = k / (float)slices, s1 = (k + 1) / (float)slices;
                    Vector2 q0 = Vector2.Lerp(from, to, s0), q1 = Vector2.Lerp(from, to, s1);
                    var e0 = emitter + halfEdge * (2 * s0 - 1);
                    var e1 = emitter + halfEdge * (2 * s1 - 1);
                    // The far end grows out of the light toward the footprint.
                    var p0 = Vector3.Lerp(e0, SurfacePoint(pose, size, q0), grow);
                    var p1 = Vector3.Lerp(e1, SurfacePoint(pose, size, q1), grow);
                    int start = beamVertices.Count;
                    beamVertices.Add(e0); beamUvs.Add(new Vector2(s0, 0)); beamWeights.Add(new Vector2(weight, 0));
                    beamVertices.Add(p0); beamUvs.Add(new Vector2(s0, 1)); beamWeights.Add(new Vector2(weight, 0));
                    beamVertices.Add(p1); beamUvs.Add(new Vector2(s1, 1)); beamWeights.Add(new Vector2(weight, 0));
                    beamVertices.Add(e1); beamUvs.Add(new Vector2(s1, 0)); beamWeights.Add(new Vector2(weight, 0));
                    beamTriangles.Add(start); beamTriangles.Add(start + 1); beamTriangles.Add(start + 2);
                    beamTriangles.Add(start); beamTriangles.Add(start + 2); beamTriangles.Add(start + 3);
                }
            }
            beamMesh.Clear();
            beamMesh.SetVertices(beamVertices);
            beamMesh.SetUVs(0, beamUvs);
            beamMesh.SetUVs(1, beamWeights);
            beamMesh.SetTriangles(beamTriangles, 0);
            beamMesh.RecalculateBounds();
        }

        static Vector3 SurfacePoint(AnchorGeometry.Pose pose, Vector2 size, Vector2 fromBottomLeft) =>
            pose.Point(new Vector3(fromBottomLeft.x - size.x * .5f, fromBottomLeft.y - size.y * .5f, 0));

        public void Dispose()
        {
            if (root) UnityEngine.Object.Destroy(root);
            foreach (var o in new UnityEngine.Object[] { quad, beamMesh, glowMesh, surfaceMaterial, frameMaterial, backdropMaterial, beamMaterial, glowMaterial })
                if (o) UnityEngine.Object.Destroy(o);
        }
    }
}
