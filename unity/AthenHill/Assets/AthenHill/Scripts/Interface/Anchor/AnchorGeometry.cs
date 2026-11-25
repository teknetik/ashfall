using UnityEngine;

namespace AthenHill
{
    /// Pure geometry of the Anchor surface (tested in AnchorTests). The surface is a rectangle of size (w, h) metres
    /// whose local +x runs along its width, +y along its height and whose front faces its local -z, like a Unity Quad.
    ///
    /// Conventions used everywhere in the rig:
    /// - surface UV: u from the left edge (0) to the right edge (1), v from the bottom edge (0) to the top edge (1),
    ///   the same as the quad mesh's UVs;
    /// - panel space: UI Toolkit panel units with the origin at the panel's top-left, y down;
    /// - texture pixels: the panel's render texture with the origin at its top-left, y down (what
    ///   PanelSettings.SetScreenToPanelSpaceFunction returns; the panel divides by its own scale);
    /// - screen: UI Toolkit screen positions are window pixels with the origin at the top-left, y down; Unity
    ///   Camera screen points have the origin at the bottom-left.
    public static class AnchorGeometry
    {
        public struct Pose
        {
            public Vector3 position;
            public Quaternion rotation;
            public Pose(Vector3 position, Quaternion rotation) { this.position = position; this.rotation = rotation; }
            public Vector3 Point(Vector3 local) => position + rotation * local;
        }

        /// The surface's pose under a lens: centre and rotation in lens space, composed with the lens's world pose.
        public static Pose InLens(Vector3 lensPosition, Quaternion lensRotation, Vector3 center, Vector3 euler) =>
            new Pose(lensPosition + lensRotation * center, lensRotation * Quaternion.Euler(euler));

        /// The surface placed from the light edge (anchor-composition/SHOT.md 2.6): rotation R, the light L at
        /// lightInSurface e in the surface's own frame (from the virtual bottom-left corner: x along the bottom edge, y up
        /// the left edge, z behind the plane). C = L - R e is the virtual bottom-left corner; the centre is C + R (w/2, h/2, 0).
        /// Moving L moves every point of the surface by the same amount; turning R pivots the surface on L.
        public static Pose FromLight(Vector3 light, Quaternion rotation, Vector2 size, Vector3 lightInSurface)
        {
            var corner = light - rotation * lightInSurface;
            return new Pose(corner + rotation * new Vector3(size.x * .5f, size.y * .5f, 0), rotation);
        }

        /// The virtual bottom-left corner (the corner the beam cut removes).
        public static Vector3 VirtualCorner(Pose surface, Vector2 size) => surface.Point(new Vector3(-size.x * .5f, -size.y * .5f, 0));

        /// Where a point lies in the surface's own frame, from its virtual bottom-left corner (R^T (p - C)); z is the
        /// distance behind the plane (positive behind, away from the eye that sees the front).
        public static Vector3 InSurface(Pose surface, Vector2 size, Vector3 point) =>
            Quaternion.Inverse(surface.rotation) * (point - VirtualCorner(surface, size));

        /// The ends of the beam cut: the upper end on the left edge, the lower end on the bottom edge (world).
        public static void CutEnds(Pose surface, Vector2 size, Vector2 beamCut, out Vector3 upper, out Vector3 lower)
        {
            float cw = Mathf.Clamp01(beamCut.x) * size.x, ch = Mathf.Clamp01(beamCut.y) * size.y;
            upper = surface.Point(new Vector3(-size.x * .5f, ch - size.y * .5f, 0));
            lower = surface.Point(new Vector3(cw - size.x * .5f, -size.y * .5f, 0));
        }

        /// The surface's outline in the order top-left, top-right, bottom-right, lower cut end, upper cut end (world):
        /// the quad less the beam cut (chamfers ignored).
        public static void Outline(Pose surface, Vector2 size, Vector2 beamCut, Vector3[] into)
        {
            into[0] = surface.Point(UvToLocal(new Vector2(0, 1), size));
            into[1] = surface.Point(UvToLocal(new Vector2(1, 1), size));
            into[2] = surface.Point(UvToLocal(new Vector2(1, 0), size));
            CutEnds(surface, size, beamCut, out var upper, out var lower);
            into[3] = lower;
            into[4] = upper;
        }

        /// The unfold origin: where the eye's ray through the light meets the surface's plane, in surface UV (may lie
        /// outside 0..1: just under the bottom edge's line, below the middle of the cut). False when the plane is not hit.
        public static bool UnfoldOrigin(Vector3 eye, Vector3 light, Pose surface, Vector2 size, out Vector2 uv)
        {
            var direction = light - eye;
            if (direction.sqrMagnitude < 1e-12f) { uv = new Vector2(.15f, -.05f); return false; }
            return RayToUv(new Ray(eye, direction.normalized), surface, size, out uv);
        }

        /// How far the cone has grown out of the light toward the back of the surface (0..1) at an unfold of 0..1: it
        /// reaches the surface at lead and is eased.
        public static float ConeGrowth(float unfold, float lead) => lead <= 1e-4f ? (unfold > 0 ? 1 : 0) : AnchorTimeline.Smooth(unfold / lead);

        /// The surface reveal (0..1) at an unfold of 0..1: it starts once the cone has gone 60 % of the way to the plane.
        public static float SurfaceReveal(float unfold, float lead)
        {
            float start = Mathf.Clamp(lead, 0, .95f) * .6f;
            return Mathf.Clamp01((unfold - start) / Mathf.Max(1e-4f, 1 - start));
        }

        /// Radius (metres) of the reveal disc at a reveal of 0..1 grown from origin (surface UV): it reaches the farthest
        /// corner at 1 (the hologram shader's Reveal).
        public static float RevealRadius(Vector2 origin, Vector2 size, float reveal)
        {
            var o = new Vector2(origin.x * size.x, origin.y * size.y);
            float far = Mathf.Max(Mathf.Max(o.magnitude, (o - new Vector2(size.x, 0)).magnitude), Mathf.Max((o - new Vector2(0, size.y)).magnitude, (o - size).magnitude));
            return Mathf.Clamp01(reveal) * far * 1.02f;
        }

        /// Local point (metres, from the surface centre) of a surface UV.
        public static Vector3 UvToLocal(Vector2 uv, Vector2 size) => new Vector3((uv.x - .5f) * size.x, (uv.y - .5f) * size.y, 0);

        /// Surface UV of a local point.
        public static Vector2 LocalToUv(Vector3 local, Vector2 size) =>
            new Vector2(size.x > 1e-6f ? local.x / size.x + .5f : .5f, size.y > 1e-6f ? local.y / size.y + .5f : .5f);

        /// World corners in the order top-left, top-right, bottom-right, bottom-left.
        public static void Corners(Pose surface, Vector2 size, Vector3[] into)
        {
            into[0] = surface.Point(UvToLocal(new Vector2(0, 1), size));
            into[1] = surface.Point(UvToLocal(new Vector2(1, 1), size));
            into[2] = surface.Point(UvToLocal(new Vector2(1, 0), size));
            into[3] = surface.Point(UvToLocal(new Vector2(0, 0), size));
        }

        /// Intersects a ray with the surface's plane. True when the plane is hit in front of the ray's origin; uv is
        /// then the hit's surface UV, which may lie outside 0..1 (off the surface but on its plane).
        public static bool RayToUv(Ray ray, Pose surface, Vector2 size, out Vector2 uv)
        {
            uv = new Vector2(float.NaN, float.NaN);
            var normal = surface.rotation * Vector3.forward;
            float denominator = Vector3.Dot(ray.direction, normal);
            if (Mathf.Abs(denominator) < 1e-6f) return false;
            float distance = Vector3.Dot(surface.position - ray.origin, normal) / denominator;
            if (distance <= 0 || float.IsNaN(distance) || float.IsInfinity(distance)) return false;
            var hit = ray.origin + ray.direction * distance;
            uv = LocalToUv(Quaternion.Inverse(surface.rotation) * (hit - surface.position), size);
            return true;
        }

        public static bool OnSurface(Vector2 uv) => uv.x >= 0 && uv.x <= 1 && uv.y >= 0 && uv.y <= 1;

        /// Surface UV to texture pixels (top-left origin).
        public static Vector2 UvToTexture(Vector2 uv, Vector2Int texture) => new Vector2(uv.x * texture.x, (1 - uv.y) * texture.y);

        /// Panel point (panel units, top-left origin) to surface UV, for a panel of the given size.
        public static Vector2 PanelToUv(Vector2 panel, Vector2 panelSize) =>
            new Vector2(panelSize.x > 1e-6f ? panel.x / panelSize.x : 0, panelSize.y > 1e-6f ? 1 - panel.y / panelSize.y : 0);

        /// Surface UV to panel point.
        public static Vector2 UvToPanel(Vector2 uv, Vector2 panelSize) => new Vector2(uv.x * panelSize.x, (1 - uv.y) * panelSize.y);

        /// Signed distance (metres; negative inside) to the surface outline: a rectangle with small chamfers at the
        /// top-left, top-right and bottom-right and a diagonal cut at the bottom-left (fractions of width and height).
        /// The hologram shader draws the same outline (AnchorHologram.shader, OutlineDistance).
        public static float OutlineDistance(Vector2 uv, Vector2 size, float corner, Vector2 beamCut) =>
            OutlineDistance(uv, size, new Vector3(corner, corner, corner), beamCut);

        /// The same with a chamfer per corner (metres): x top-left, y top-right, z bottom-right (review-2 finding 17).
        public static float OutlineDistance(Vector2 uv, Vector2 size, Vector3 corners, Vector2 beamCut)
        {
            float w = size.x, h = size.y, x = uv.x * w, y = uv.y * h;
            float d = Mathf.Max(Mathf.Max(-x, x - w), Mathf.Max(-y, y - h));
            const float r = .70710678f;
            if (corners.x > 0) d = Mathf.Max(d, (-(x) + (y - (h - corners.x))) * r);
            if (corners.y > 0) d = Mathf.Max(d, ((x - (w - corners.y)) + (y - h)) * r);
            if (corners.z > 0) d = Mathf.Max(d, ((x - w) - (y - corners.z)) * r);
            float cw = Mathf.Clamp01(beamCut.x) * w, ch = Mathf.Clamp01(beamCut.y) * h;
            if (cw > 1e-5f && ch > 1e-5f)
            {
                float length = Mathf.Sqrt(cw * cw + ch * ch);
                d = Mathf.Max(d, (-ch * x - cw * (y - ch)) / length);
            }
            return d;
        }

        /// Texture size for a surface seen at projectedWidth x projectedHeight screen pixels: the larger of the two
        /// read through the panel's aspect, times the supersample, clamped, with the texture keeping the panel's aspect.
        public static Vector2Int TextureSize(float projectedWidth, float projectedHeight, float aspect, float supersample, int maxSize, int minWidth)
        {
            aspect = Mathf.Max(.1f, float.IsNaN(aspect) ? 1 : aspect);
            if (float.IsNaN(projectedWidth) || projectedWidth < 0) projectedWidth = 0;
            if (float.IsNaN(projectedHeight) || projectedHeight < 0) projectedHeight = 0;
            float width = Mathf.Max(projectedWidth, projectedHeight * aspect) * Mathf.Max(.25f, supersample);
            maxSize = Mathf.Max(64, maxSize);
            width = Mathf.Clamp(width, Mathf.Max(16, minWidth), maxSize);
            float height = width / aspect;
            if (height > maxSize) { height = maxSize; width = height * aspect; }
            return new Vector2Int(Mathf.Max(16, Mathf.RoundToInt(width)), Mathf.Max(16, Mathf.RoundToInt(height)));
        }

        /// Logical width of the workspace panel (units). fixedWidth above zero is used as it is; otherwise one panel unit
        /// is drawn as large as one HUD unit: the surface's projected width in window pixels divided by the HUD's pixels
        /// per unit (1 at 1920 x 1080), so text authored in HUD pixels keeps its size on the surface. Clamped to 320-4096.
        public static float LogicalWidth(float projectedWidth, float hudPixelsPerUnit, float fixedWidth)
        {
            if (fixedWidth > 0 && !float.IsNaN(fixedWidth)) return Mathf.Clamp(fixedWidth, 64, 4096);
            if (float.IsNaN(projectedWidth) || projectedWidth <= 0) projectedWidth = 870;
            if (float.IsNaN(hudPixelsPerUnit) || hudPixelsPerUnit < .1f) hudPixelsPerUnit = 1;
            return Mathf.Round(Mathf.Clamp(projectedWidth / hudPixelsPerUnit, 320, 4096));
        }

        /// Whether a convex quad (four points in order, either winding) overlaps a rectangle: a separating-axis test on
        /// the rectangle's axes and the quad's edge normals. Used to find HUD groups the projected surface lies under.
        public static bool QuadOverlapsRect(Vector2[] quad, Rect rect)
        {
            if (quad == null || quad.Length < 4 || rect.width <= 0 || rect.height <= 0) return false;
            Vector2 min = quad[0], max = quad[0];
            for (int i = 1; i < 4; i++) { min = Vector2.Min(min, quad[i]); max = Vector2.Max(max, quad[i]); }
            if (max.x < rect.xMin || min.x > rect.xMax || max.y < rect.yMin || min.y > rect.yMax) return false;
            for (int i = 0; i < 4; i++)
            {
                var edge = quad[(i + 1) % 4] - quad[i];
                var axis = new Vector2(-edge.y, edge.x);
                if (axis.sqrMagnitude < 1e-12f) continue;
                float qMin = float.MaxValue, qMax = float.MinValue;
                for (int k = 0; k < 4; k++) { float d = Vector2.Dot(quad[k], axis); qMin = Mathf.Min(qMin, d); qMax = Mathf.Max(qMax, d); }
                float rMin = float.MaxValue, rMax = float.MinValue;
                for (int k = 0; k < 4; k++)
                {
                    var c = new Vector2(k == 1 || k == 2 ? rect.xMax : rect.xMin, k >= 2 ? rect.yMax : rect.yMin);
                    float d = Vector2.Dot(c, axis); rMin = Mathf.Min(rMin, d); rMax = Mathf.Max(rMax, d);
                }
                if (qMax < rMin || rMax < qMin) return false;
            }
            return true;
        }

        /// Longest horizontal and vertical edge of a projected quad (corners in the order of <see cref="Corners"/>).
        public static Vector2 ProjectedExtent(Vector2 topLeft, Vector2 topRight, Vector2 bottomRight, Vector2 bottomLeft) =>
            new Vector2(Mathf.Max(Vector2.Distance(topLeft, topRight), Vector2.Distance(bottomLeft, bottomRight)),
                Mathf.Max(Vector2.Distance(topLeft, bottomLeft), Vector2.Distance(topRight, bottomRight)));

        /// Unity screen point (bottom-left origin) to UI Toolkit screen position (top-left origin) and back.
        public static Vector2 FlipY(Vector2 point, float screenHeight) => new Vector2(point.x, screenHeight - point.y);
    }
}
