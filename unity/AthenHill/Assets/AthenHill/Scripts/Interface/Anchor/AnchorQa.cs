using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// Native QA read-outs for the Anchor rig (snapshot.json key "anchor", and the Anchor half of ui-layout.json).
    /// Read-only and null-safe; compiled into every build like the other *Qa state classes, but only NativeQa (a
    /// development player started with --athen-qa) calls it.
    public static class AnchorQa
    {
        /// The QA run folder (set by NativeQa), where dev.anchor.dump writes anchor-tuning.json.
        public static string Folder { get; set; }

        static readonly Vector3[] corners = new Vector3[4];

        static AnchorController Anchor => AnchorController.Current;

        /// The workspace panel while the modal is hosted in it, else null.
        public static IPanel HostedPanel()
        {
            var a = Anchor;
            return a && a.ModalHosted ? a.Surface?.Panel : null;
        }

        /// The HUD's modal element wherever it currently lives.
        public static VisualElement Modal(UIDocument hud)
        {
            var inHud = hud ? hud.rootVisualElement?.Q("modal") : null;
            if (inHud != null) return inHud;
            var a = Anchor;
            return a && a.Surface != null ? a.Surface.Modal : null;
        }

        /// The element with keyboard focus: in the workspace panel while the modal is hosted there, else in the HUD.
        public static VisualElement Focused(UIDocument hud)
        {
            var a = Anchor;
            if (a && a.ModalHosted && a.Surface?.Panel != null) return a.Surface.Focused;
            return hud ? hud.rootVisualElement?.focusController?.focusedElement as VisualElement : null;
        }

        /// Whether the workspace is on screen far enough to be read and clicked: hosted, shown and taking the pointer
        /// (for the first 0.18 s of an opening clicks still fall through to the HUD).
        public static bool SurfaceVisible
        {
            get { var a = Anchor; return a && a.ModalHosted && a.SurfaceShown && a.PointerAccepted; }
        }

        /// pointer.json's Anchor half: whether the pointer is accepted, whether it is on the surface, the workspace panel
        /// point under it and the element picked there (null when not on the surface or not accepted).
        public static object Pointer(Vector2 screen)
        {
            var a = Anchor;
            if (!a) return null;
            bool on = a.TryScreenToPanel(screen, out var point);
            var picked = on ? a.PickAt(screen) : null;
            return new
            {
                hosted = a.ModalHosted,
                pointerAccepted = a.PointerAccepted,
                onSurface = on,
                panelX = on ? (float?)point.x : null,
                panelY = on ? (float?)point.y : null,
                picked = picked?.name,
                pickedType = picked?.GetType().Name
            };
        }

        /// A rectangle of the workspace panel (panel units) projected through the surface to window pixels with a
        /// top-left origin: the bounding box [x, y, w, h] and the exact projected centre [x, y].
        public static bool Project(Rect panelRect, out float[] screen, out float[] center)
        {
            screen = null; center = null;
            var a = Anchor;
            if (!a || !a.ProjectPanelRect(panelRect, out var box, out var c)) return false;
            screen = new[] { box.x, box.y, box.width, box.height };
            center = new[] { c.x, c.y };
            return true;
        }

        public static object State()
        {
            var a = Anchor;
            if (!a) return null;
            var surface = a.Surface;
            var texture = surface != null ? surface.TextureSize : Vector2Int.zero;
            var panelSize = surface != null ? surface.PanelSize() : Vector2.zero;
            float[][] viewport = null;
            if (a.ViewportCorners(corners))
            {
                viewport = new float[4][];
                for (int i = 0; i < 4; i++) viewport[i] = new[] { corners[i].x, corners[i].y, corners[i].z };
            }
            float[] emitter = null;
            var camera = a.OverlayCamera ? a.OverlayCamera : a.ViewCamera;
            if (a.Emitter && camera)
            {
                var p = camera.WorldToViewportPoint(a.Emitter.position);
                emitter = new[] { p.x, p.y, p.z };
            }
            a.OverlayFlags(out bool overlayEnabled, out bool post, out string antialiasing, out float fov);
            return new
            {
                composition = Composition(a, camera),
                phase = a.Phase.ToString(),
                raise = a.Raise01,
                unfold = a.Unfold01,
                push = a.Push01,
                switchPulse = a.Switch01,
                pointerAccepted = a.PointerAccepted,
                visible = a.Visible,
                available = a.Available,
                modalHosted = a.ModalHosted,
                surfaceShown = a.SurfaceShown,
                textureSize = new[] { texture.x, texture.y },
                panelSize = new[] { panelSize.x, panelSize.y },
                corners = viewport,
                cornerOrder = "topLeft,topRight,bottomRight,bottomLeft (viewport: x right, y up, z metres)",
                emitter,
                overlay = new { enabled = overlayEnabled, postProcessing = post, antialiasing, fieldOfView = fov, ownedByAnchor = a.OverlayFlagsOwned },
                // review-2 (25 Nov 2026): the arm's grade (armGrade 2: the main camera's post-processing on the overlay, the
                // workspace on a second camera), the clock's hour and the ambient the backing, beam and tint follow.
                grade = a.GradeState(),
                sinceOpen = a.SinceOpen,
                hour = a.Hour,
                ambient = a.Ambient01,
                beamLevel = a.Projection != null ? a.Projection.BeamLevel : 0,
                // task a3-shot (25 Nov 2026): the fan's falloff and veil after the daylight lerp, and the opening's latency
                // on the game's own clock (the Tab press as the game saw it, the state change, the first drawn frames).
                beamFade = a.Projection != null ? a.Projection.BeamFade : 0,
                beamVeil = a.Projection != null ? a.Projection.BeamVeil : 0,
                latency = a.Latency.State(),
                engaged = CinematicCamera.AnchorEngaged,
                tuningRevision = a.Tuning != null ? a.Tuning.Revision : 0,
                // anchor-composition (24 Nov 2026): flat copies of the keys the acceptance tests read most.
                light = Viewport(camera, a.LightWorld, a.SurfaceShown),
                lightLens = LensPoint(a, a.LightWorld, a.SurfaceShown)
            };
        }

        static float[] Viewport(Camera camera, Vector3 world, bool valid)
        {
            if (!camera || !valid) return null;
            var p = camera.WorldToViewportPoint(world);
            return new[] { p.x, p.y, p.z };
        }

        static float[] LensPoint(AnchorController a, Vector3 world, bool valid)
        {
            var lens = a.ViewCamera ? a.ViewCamera.transform : null;
            if (!lens || !valid) return null;
            var p = lens.InverseTransformPoint(world);
            return new[] { p.x, p.y, p.z };
        }

        static float[] V3(Vector3 v) => new[] { v.x, v.y, v.z };

        /// The construction of anchor-composition/SHOT.md as the game has it this frame: the light edge (viewport x, y up,
        /// depth; and lens space), where the light sits in the surface's frame (measured back as R^T (L - C)) and how far
        /// it is behind the plane, the corners in lens space and their distances from the eye, the cut ends, the beam's
        /// footprint and the cone's far end (viewport), the unfold origin (surface UV), the cone growth and the reveal.
        static object Composition(AnchorController a, Camera camera)
        {
            if (!a.SurfaceShown || !camera || a.Tuning == null) return null;
            var t = a.Tuning;
            var pose = a.SurfacePose;
            var lens = a.ViewCamera ? a.ViewCamera.transform : camera.transform;
            var world = new Vector3[4];
            AnchorGeometry.Corners(pose, t.surfaceSize, world);
            var cornersLens = new float[4][];
            var distance = new float[4];
            for (int i = 0; i < 4; i++)
            {
                cornersLens[i] = V3(lens.InverseTransformPoint(world[i]));
                distance[i] = Vector3.Distance(world[i], lens.position);
            }
            var e = AnchorGeometry.InSurface(pose, t.surfaceSize, a.LightWorld);
            AnchorGeometry.CutEnds(pose, t.surfaceSize, t.beamCut, out var upper, out var lower);
            float[][] Points(Vector3[] points)
            {
                if (points == null) return null;
                var list = new float[points.Length][];
                for (int i = 0; i < points.Length; i++) list[i] = V3(camera.WorldToViewportPoint(points[i]));
                return list;
            }
            var outline = new Vector3[5];
            a.ViewportOutline(outline);
            var outlineViewport = new float[5][];
            for (int i = 0; i < 5; i++) outlineViewport[i] = V3(outline[i]);
            var projection = a.Projection;
            var origin = a.UnfoldOriginUv;
            return new
            {
                light = V3(camera.WorldToViewportPoint(a.LightWorld)),
                lightLens = V3(lens.InverseTransformPoint(a.LightWorld)),
                followLight = t.followLight,
                lightFollowed = a.LightFollowed,
                lightOnDevice = a.LightOnDevice,
                lightEdge = new[] { V3(camera.WorldToViewportPoint(a.BeamOrigin - a.BeamHalf)), V3(camera.WorldToViewportPoint(a.BeamOrigin + a.BeamHalf)) },
                lightEdgeLength = a.BeamHalf.magnitude * 2,
                lightInSurface = V3(e),
                lightInSurfaceTuned = V3(t.lightInSurface),
                lightBehind = e.z,
                cornersLens,
                cornerDistance = distance,
                cutEnds = new[] { V3(camera.WorldToViewportPoint(upper)), V3(camera.WorldToViewportPoint(lower)) },
                cutEndsLens = new[] { V3(lens.InverseTransformPoint(upper)), V3(lens.InverseTransformPoint(lower)) },
                virtualCornerLens = V3(lens.InverseTransformPoint(AnchorGeometry.VirtualCorner(pose, t.surfaceSize))),
                outline = outlineViewport,
                footprint = projection != null ? Points(projection.FootprintWorld) : null,
                coneFar = projection != null ? Points(projection.ConeFar) : null,
                coneGrowth = projection != null ? projection.ConeGrowth : 0,
                surfaceReveal = projection != null ? projection.SurfaceReveal : 0,
                revealRadius = projection != null ? AnchorGeometry.RevealRadius(origin, t.surfaceSize, projection.SurfaceReveal) : 0,
                beamWeight = projection != null ? projection.BeamWeight : 0,
                beamDrawn = projection != null && projection.BeamDrawn,
                unfoldShown = a.UnfoldShown,
                unfoldHold = t.unfoldHold,
                unfoldOrigin = new[] { origin.x, origin.y },
                surfaceSize = new[] { t.surfaceSize.x, t.surfaceSize.y },
                beamCut = new[] { t.beamCut.x, t.beamCut.y }
            };
        }
    }
}
