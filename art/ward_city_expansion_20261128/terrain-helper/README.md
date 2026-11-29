# Convex district terrain clipping — source delivery, 28 November 2026

Integration source: **`WardDistrictTerrain20261128.cs` only**. Public Editor-only class `AthenHill.Editor.WardDistrictTerrain20261128`:

```csharp
Mesh outside = WardDistrictTerrain20261128.Outside(source, transform, polygonWorldXZ);
Mesh shoulder = WardDistrictTerrain20261128.InsideRect(source, transform, worldRect);
```

The caller owns derived asset paths, GUID/recovery records, assignment, later disposal, terrain-source selection and any collider creation. This helper creates a new transient mesh; it does not change its input mesh/Transform/polygon, write an asset, change a scene or add a component. On a failed output build it destroys only its own unpublished new mesh. Do not copy the CPU stubs/audit files into Assets.

## Algorithm and contract

This generalizes `WardAreaFour20261128.ClipMesh`: split each source triangle successively by the actual convex polygon edge half-planes, emitting each outside piece once while carrying the remaining inside piece to the next edge. It does **not** clip against the polygon's AABB, so natural terrain beside diagonal road ribbons survives. `InsideRect` keeps only the four inside half-planes, useful for a bounded natural shoulder. Cuts are infinite vertical prisms in world X/Z; callers select the actual affected terrain meshes/layers.

World distances use unit edge normals and the complete affine local-to-world matrix, with double-precision intermediate clipping positions/distances. Output positions remain source-local Float32. This supports translation, rotation, nonuniform/mirrored scales, sloped triangles and affine shear; it does not assume a Y 0 source. Winding of source triangles remains unchanged. Clockwise polygon input is reversed on a copy; one exact repeated closing vertex is accepted. Simple ordered weakly convex contours, including forward-collinear edge points, are supported. Concavity, self-intersection/repeated vertices, nonfinite coordinates and degenerate edges/area are rejected. The transform must be finite, affine and nonsingular. Exact half-plane signs give boundary-coplanar faces to the inside; there are no overlapping epsilon bands.

All material submesh slots, including empty slots, are retained. Normals, tangents, float/HDR colors and every component/dimension of present UV0…UV3 are retained/interpolated; optional UV4…UV7 are also supported. Absent channels stay absent. Interpolation is affine without normal/tangent recalculation, color clamping, UV reprojection or per-cut normalization. Large finite attribute values use double intermediates to avoid Float32 difference overflow. Direction attributes keep their interpolated raw values; no normalization/handedness repair is silently imposed. The caller's normal/tangent/shader contract still requires visual review.

Output streams use **Float32 interpreted values**, preserving channel dimensions rather than reproducing packed source formats, vertex sharing or original index ordering/base-vertex offsets. Output indices are UInt32. Triangles are de-shared, preserving per-triangle seams instead of welding materials/UV charts. This can increase mesh/serialized data size; operate on bounded current mesh sources and measure the combined result. No skin weights/bind poses/blend shapes or non-triangle topology are accepted. Malformed/nonfinite channels and indices are rejected.

Near-identical consecutive clipping vertices are removed at a world-distance threshold of 1e−10 m. Triangles are filtered using final Float32-quantized positions and full transformed 3D area; the minimum retained doubled area is 1e−10 m². Bounds are recalculated and UV distribution metrics are refreshed for present UV0/UV1 sets of dimension ≥2. UV2..7 attributes remain preserved but are not passed as streaming metric indices. Empty outputs retain submesh slots; their lack of geometry/metrics must be handled by the caller. Native Unity Float32 output precision and collider cooking remain practical limits.

## Verification actually performed

- [compile-review.json](compile-review.json): standalone Roslyn compilation of the **real helper source** against the current Unity **6000.6** Editor response-file references passed. No Editor, import or engine runtime was launched.
- [cpu-audit.json](cpu-audit.json): **14/14** grouped CPU cases passed, executing that same C# helper against the clearly separate data-only `CpuEngineStubs.cs`. Cases cover area conservation per submesh, affine normal/tangent/color/UV interpolation, 1D/2D/3D/4D UV dimensions, absent channels, rotated/nonuniform/mirrored/sheared transforms, sloped/vertical faces, winding, closed/CW/collinear polygons, repeated cuts, degenerates and invalid input rejection. A diamond case retains **4.5 m²** of terrain that a rectangular AABB cut would wrongly remove. A large-finite-attribute case guards interpolation overflow.

CPU stubs validate the algorithm/data layout intent and that bounds/metric methods are requested. **They do not execute native Unity buffer upload/validation, UV metric values, renderer/import behavior, mesh serialization or collider cooking.** Actual Editor assignment and native ground/route checks remain with the scene owner. There is no runtime or performance certificate here.

Before integration, verify the source SHA256 against both audit JSON files. Review/take only the public helper into the lead-owned Editor assembly, then compile with the current project and exercise one bounded derived mesh before wide application. Keep the source untouched, preserve earlier terrain derivatives/recovery and inspect true polygon coverage, UV metrics, material order, day/night shading and affected floor/shoulder seams. A convex road bend generally needs a union of several convex ribbons; call `Outside` for each actual convex piece, preserving/discarding intermediate transient outputs deliberately. A concave whole road outline must first be decomposed by the caller, never approximated with an AABB.

Only the lead owns shared Assets/scene/build/collider work and serialized job slots. No such work was performed here. Dawn only, no push/deploy/spend. All Kanban operations explicitly use `board="Ashfall"`.
