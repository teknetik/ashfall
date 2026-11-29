using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace AthenHill.Tests
{
    /// The Ashfall design kit (24 Nov 2026, art/ashfall_interface_20261124/design/KIT.md): path parsing and arcs, the
    /// vector data, every element on a detached tree painting through a real Painter2D tessellation, drawing geometry
    /// (frames inside their rectangle, no halo under invisible strokes), the generated token files in step with
    /// tokens.json, the order of Kit.uss, Reduced Motion, and one real runtime panel in which styles, var(), custom
    /// styles, Larger Text and layout resolve.
    public class DesignKitTests
    {
        static string Design => Path.GetFullPath(Path.Combine(Application.dataPath, "../../../art/ashfall_interface_20261124/design"));
        static string Game => Path.Combine(Application.dataPath, "AthenHill");

        [SetUp] public void SetUp() { AshfallVectorLibrary.Strict = true; AshfallVectorLibrary.Reload(); AshfallMotion.ReducedMotion = false; AshfallKit.LargerText = false; }
        [TearDown] public void TearDown() { LogAssert.ignoreFailingMessages = false; AshfallVectorLibrary.Strict = false; AshfallVectorLibrary.Reload(); AshfallMotion.ReducedMotion = false; AshfallKit.LargerText = false; }

        // ---- Painter2D harness: draw into a detached painter and tessellate it into a VectorImage ----

        /// The size of what draw tessellates (zero when it draws nothing).
        static Vector2 Drawn(Action<Painter2D> draw)
        {
            var image = ScriptableObject.CreateInstance<VectorImage>();
            try
            {
                using (var p = new Painter2D())
                {
                    draw(p);
                    bool saved;
                    // An empty painter may refuse to save; that is "nothing drawn". A failing draw still fails the
                    // caller's assertion that something was drawn.
                    try { saved = p.SaveToVectorImage(image); }
                    catch (Exception) { return Vector2.zero; }
                    return saved ? new Vector2(Mathf.Max(0, image.width), Mathf.Max(0, image.height)) : Vector2.zero;
                }
            }
            finally { UnityEngine.Object.DestroyImmediate(image); }
        }

        static bool Paints(Action<Painter2D> draw) { var s = Drawn(draw); return s.x > 0 && s.y > 0; }

        // ---- Vector data ----

        static IEnumerable<(string name, float box, string d, string mode)> IconPaths(string json)
        {
            foreach (var prop in JObject.Parse(json).Properties())
            {
                var icon = (JObject)prop.Value;
                float box = icon.Value<float>("viewBox");
                foreach (JObject path in (JArray)icon["paths"]) yield return (prop.Name, box, (string)path["d"], (string)path["mode"]);
            }
        }

        [Test] public void EveryIconPathParsesInsideItsViewBoxMargin()
        {
            string json = File.ReadAllText(Path.Combine(Design, "vector/icons.json"));
            int paths = 0;
            const float Margin = 2, Eps = .02f;   // vector README: ink stays inside 2..22 of the 24 grid
            foreach (var (name, box, d, mode) in IconPaths(json))
            {
                VectorPath path = null;
                Assert.DoesNotThrow(() => path = VectorPath.Parse(d), name + ": " + d);
                var b = path.Bounds;
                Assert.That(b.xMin, Is.GreaterThanOrEqualTo(Margin - Eps), name + " left");
                Assert.That(b.yMin, Is.GreaterThanOrEqualTo(Margin - Eps), name + " top");
                Assert.That(b.xMax, Is.LessThanOrEqualTo(box - Margin + Eps), name + " right");
                Assert.That(b.yMax, Is.LessThanOrEqualTo(box - Margin + Eps), name + " bottom");
                paths++;
            }
            Assert.That(paths, Is.GreaterThan(400), "the kit has about 450 icon paths");
            var parsed = AshfallVectorLibrary.ParseIcons(json);
            Assert.That(parsed.Count, Is.GreaterThanOrEqualTo(128));
            Assert.That(parsed.ContainsKey("vitals-figure"), Is.True, "HUD vitals outline figure icon");
            Assert.That(parsed.Values.All(a => !a.IsEmpty), Is.True);
            Assert.That(parsed["water-solid"].Parts.Any(p => p.Fill && p.Rule == FillRule.OddEven), Is.True, "evenodd solids keep their rule");
        }

        [Test] public void WordmarkPathsParseInsideTheirViewBox()
        {
            var art = AshfallVectorLibrary.ParseWordmark(File.ReadAllText(Path.Combine(Design, "vector/wordmark.json")));
            Assert.That(art.ViewWidth, Is.EqualTo(324.56f).Within(1e-3f));
            Assert.That(art.ViewHeight, Is.EqualTo(36f));
            Assert.That(art.Parts.Length, Is.EqualTo(9));
            Assert.That(art.Parts.Count(p => p.Role == "accent"), Is.EqualTo(2));
            foreach (var part in art.Parts)
            {
                var b = part.Path.Bounds;
                Assert.That(b.xMin, Is.GreaterThanOrEqualTo(-.01f), part.Letter);
                Assert.That(b.yMin, Is.GreaterThanOrEqualTo(-.01f), part.Letter);
                Assert.That(b.xMax, Is.LessThanOrEqualTo(art.ViewWidth + .01f), part.Letter);
                Assert.That(b.yMax, Is.LessThanOrEqualTo(art.ViewHeight + .01f), part.Letter);
                Assert.That(part.Fill, Is.True);
            }
            Assert.That(art.SmallBelow, Is.EqualTo(24f), "the small variant travels on the parsed art");
            Assert.That(art.SmallOmitRole, Is.EqualTo("accent"));
            Assert.That(AshfallWordmarkMark.IsSmall(20), Is.True);
            Assert.That(AshfallWordmarkMark.IsSmall(36), Is.False);
        }

        [Test] public void ResourceCopiesLoadAndMatchTheDesignSources()
        {
            foreach (var name in new[] { "icons", "wordmark" })
            {
                var asset = Resources.Load<TextAsset>("Interface/" + name);
                Assert.That(asset, Is.Not.Null, "Resources/Interface/" + name + ".json");
                Assert.That(asset.text, Is.EqualTo(File.ReadAllText(Path.Combine(Design, "vector", name + ".json"))), name + " copy is current (run gen_tokens.py)");
            }
            Assert.That(AshfallVectorLibrary.Icons().Count, Is.GreaterThanOrEqualTo(128));
            Assert.That(AshfallVectorLibrary.HasIcon("heart"), Is.True);
            Assert.That(AshfallVectorLibrary.HasIcon("vitals-figure"), Is.True);
            Assert.That(AshfallVectorLibrary.Wordmark.IsEmpty, Is.False);
        }

        // ---- Parser ----

        [Test] public void SupportedCommandsSeparatorsAndRepeatsParse()
        {
            var p = VectorPath.Parse("M1,1 H 5 V5 C 6 6,7 7,8 8 Q 9 9 10 10 Z");
            var kinds = Enumerable.Range(0, p.CommandCount).Select(p.GetCommand).ToArray();
            Assert.That(kinds, Is.EqualTo(new[] { VectorPath.Command.Move, VectorPath.Command.Line, VectorPath.Command.Line,
                VectorPath.Command.Cubic, VectorPath.Command.Quad, VectorPath.Command.Close }));
            Assert.That(p.IsClosed(0), Is.True);
            var repeat = VectorPath.Parse("M 0 0 1 1 2 2 L 3 3 4 4");
            Assert.That(repeat.CommandCount, Is.EqualTo(5), "pairs after M are lines; L repeats");
            Assert.That(repeat.GetCommand(1), Is.EqualTo(VectorPath.Command.Line));
            var exp = VectorPath.Parse("M 1e1 -2.5 L -0.5 .5");
            Assert.That(exp.Bounds.xMax, Is.EqualTo(10).Within(1e-4f));
            Assert.That(exp.Bounds.yMin, Is.EqualTo(-2.5f).Within(1e-4f));
            var two = VectorPath.Parse("M 0 0 L 4 0 M 0 4 L 4 4");
            Assert.That(two.SubPathCount, Is.EqualTo(2));
            Assert.That(two.IsClosed(0), Is.False);
        }

        [TestCase("")]
        [TestCase("   ")]
        [TestCase("L 1 1")]
        [TestCase("M 1")]
        [TestCase("M 1 1 L 2")]
        [TestCase("M 1 1 l 2 2")]
        [TestCase("M 1 1 X 2 2")]
        [TestCase("M 1 1 S 2 2 3 3")]
        [TestCase("M 1 1 A 1 1 0 2 0 3 3")]
        [TestCase("M a b")]
        [TestCase("M 1 1 Z 2 2")]
        [TestCase("M 1 1 L 2 # 3")]
        [TestCase("1 1 L 2 2")]
        public void MalformedPathDataFailsLoudly(string d)
        {
            Assert.That(VectorPath.TryParse(d, out var path, out var error), Is.False, d);
            Assert.That(path, Is.Null);
            Assert.That(error, Is.Not.Empty);
            Assert.Throws<FormatException>(() => VectorPath.Parse(d), d);
        }

        [Test] public void MalformedIconDataThrowsWhenStrictAndDrawsNothingOtherwise()
        {
            const string bad = "{\"broken\":{\"viewBox\":24,\"paths\":[{\"d\":\"M 2 2 l 3 3\",\"mode\":\"stroke\",\"width\":1.5}]}," +
                               "\"fine\":{\"viewBox\":24,\"paths\":[{\"d\":\"M 2 2 L 20 20\",\"mode\":\"stroke\",\"width\":1.5}]}}";
            // Fields of the wrong type: Newtonsoft throws while reading them.
            const string wrongTypes = "{\"boxed\":{\"viewBox\":{\"w\":24},\"paths\":[{\"d\":\"M 2 2 L 20 20\",\"mode\":\"stroke\"}]}," +
                                      "\"wide\":{\"viewBox\":24,\"paths\":[{\"d\":\"M 2 2 L 20 20\",\"mode\":\"stroke\",\"width\":\"thick\"}]}," +
                                      "\"fine\":{\"viewBox\":24,\"paths\":[{\"d\":\"M 2 2 L 20 20\",\"mode\":\"stroke\",\"width\":1.5}]}}";
            Assert.Throws<FormatException>(() => AshfallVectorLibrary.ParseIcons(bad));
            Assert.Throws<FormatException>(() => AshfallVectorLibrary.ParseIcons("{not json"));
            Assert.Throws<FormatException>(() => AshfallVectorLibrary.ParseIcons(wrongTypes), "a wrong field type fails loudly when strict");
            AshfallVectorLibrary.Strict = false;
            LogAssert.Expect(LogType.Warning, new Regex("broken"));
            var icons = AshfallVectorLibrary.ParseIcons(bad);
            Assert.That(icons["broken"].IsEmpty, Is.True, "a bad icon draws nothing");
            Assert.That(icons["fine"].IsEmpty, Is.False, "the rest still load");
            LogAssert.Expect(LogType.Warning, new Regex("boxed"));
            LogAssert.Expect(LogType.Warning, new Regex("wide"));
            Dictionary<string, VectorArt> typed = null;
            Assert.DoesNotThrow(() => typed = AshfallVectorLibrary.ParseIcons(wrongTypes), "wrong field types log and draw nothing in the player");
            Assert.That(typed["boxed"].IsEmpty && typed["wide"].IsEmpty, Is.True);
            Assert.That(typed["fine"].IsEmpty, Is.False);
            LogAssert.Expect(LogType.Warning, new Regex("no-such-icon"));
            Assert.That(AshfallVectorLibrary.Icon("no-such-icon"), Is.Null);
            Assert.That(AshfallVectorLibrary.Icon("no-such-icon"), Is.Null, "the second lookup is not logged again");
            var icon = new AshfallIcon("no-such-icon");
            Assert.That(icon.Art, Is.Null, "an unknown icon draws nothing");
            using (var painter = new Painter2D()) Assert.DoesNotThrow(() => icon.PaintInto(painter, new Rect(0, 0, 24, 24)));
        }

        // ---- Arcs ----

        static List<Vector2> Flat(string d, int steps = 32)
        {
            var pts = new List<Vector2>();
            VectorPath.Parse(d).Flatten(pts, null, steps);
            return pts;
        }

        static float DistanceToPolyline(Vector2 q, List<Vector2> pts)
        {
            float best = float.MaxValue;
            for (int i = 1; i < pts.Count; i++)
            {
                var a = pts[i - 1]; var ab = pts[i] - a;
                float t = ab.sqrMagnitude < 1e-12f ? 0 : Mathf.Clamp01(Vector2.Dot(q - a, ab) / ab.sqrMagnitude);
                best = Mathf.Min(best, (a + ab * t - q).magnitude);
            }
            return best;
        }

        static string F(float v) => v.ToString("0.####", CultureInfo.InvariantCulture);

        /// The path for an elliptical arc between parameters t0 and t1 (degrees), and checks that every flattened point
        /// lies on the ellipse and that sampled points of the true arc lie on the path.
        static void CheckArc(Vector2 c, float rx, float ry, float phiDeg, float t0, float t1)
        {
            float phi = phiDeg * Mathf.Deg2Rad, cos = Mathf.Cos(phi), sin = Mathf.Sin(phi);
            Vector2 At(float tDeg)
            {
                float t = tDeg * Mathf.Deg2Rad, x = rx * Mathf.Cos(t), y = ry * Mathf.Sin(t);
                return c + new Vector2(cos * x - sin * y, sin * x + cos * y);
            }
            var p0 = At(t0); var p1 = At(t1);
            bool large = Mathf.Abs(t1 - t0) > 180, sweep = t1 > t0;
            string d = "M " + F(p0.x) + " " + F(p0.y) + " A " + F(rx) + " " + F(ry) + " " + F(phiDeg) + " " + (large ? 1 : 0) + " " + (sweep ? 1 : 0) + " " + F(p1.x) + " " + F(p1.y);
            var pts = Flat(d);
            float scale = Mathf.Max(rx, ry);
            foreach (var q in pts)
            {
                var v = q - c; float x = cos * v.x + sin * v.y, y = -sin * v.x + cos * v.y;
                float e = Mathf.Sqrt(x * x / (rx * rx) + y * y / (ry * ry));
                Assert.That(e, Is.EqualTo(1).Within(.003f), d + " point " + q + " off the ellipse");
            }
            for (int i = 0; i <= 24; i++)
            {
                var q = At(Mathf.Lerp(t0, t1, i / 24f));
                Assert.That(DistanceToPolyline(q, pts), Is.LessThan(scale * .004f), d + " misses the true arc at " + q);
            }
        }

        [Test] public void ArcsBecomeCubicsOnTheTrueArc()
        {
            CheckArc(Vector2.zero, 10, 10, 0, 0, 90);           // small, sweep 1: centre (0,0) through (7.07, 7.07)
            CheckArc(new Vector2(10, 10), 10, 10, 0, -90, 180);  // large, sweep 1
            CheckArc(new Vector2(50, 40), 30, 12, 30, 20, 250);  // rotated ellipse, large, sweep 1
            CheckArc(new Vector2(50, 40), 30, 12, 30, 20, -110); // the other way round: small, sweep 0
            CheckArc(new Vector2(12, 12), 7.6f, 7.6f, 0, 180, 270);
            var small = VectorPath.Parse("M 10 0 A 10 10 0 0 1 0 10");
            Assert.That(small.CommandCount, Is.EqualTo(2), "a quarter circle is one cubic");
            Assert.That(small.GetCommand(1), Is.EqualTo(VectorPath.Command.Cubic));
            // Radii too small for the chord are scaled up (SVG): a half circle of radius 5 centred at (5, 0).
            var up = Flat("M 0 0 A 1 1 0 0 1 10 0");
            Assert.That(DistanceToPolyline(new Vector2(5, -5), up), Is.LessThan(.02f));
            // A zero radius is a straight line; an arc to its own start draws nothing.
            Assert.That(VectorPath.Parse("M 0 0 A 0 4 0 0 1 10 0").GetCommand(1), Is.EqualTo(VectorPath.Command.Line));
            Assert.That(VectorPath.Parse("M 3 3 A 4 4 0 0 1 3 3 L 5 5").CommandCount, Is.EqualTo(2));
        }

        // ---- Drawing ----

        [Test] public void EveryIconAndTheWordmarkTessellate()
        {
            foreach (var pair in AshfallVectorLibrary.Icons())
            {
                var art = pair.Value;
                Assert.That(Paints(p => art.Draw(p, new Rect(0, 0, 24, 24), Color.white, Color.cyan, true, 1)), Is.True, pair.Key);
            }
            var mark = AshfallVectorLibrary.Wordmark;
            Assert.That(Paints(p => mark.Draw(p, new Rect(0, 0, 325, 36), Color.white, Color.cyan, false, 1)), Is.True);
            var path = VectorPath.Parse("M 2 12 L 22 12");
            Assert.That(Paints(p => path.Stroke(p, new Vector2(4, 4), 2, 1.5f, Color.white)), Is.True, "square caps on an open path");
            var holes = VectorPath.Parse("M 2 2 L 22 2 L 22 22 L 2 22 Z M 8 8 L 16 8 L 16 16 L 8 16 Z");
            Assert.That(Paints(p => holes.Fill(p, Vector2.zero, 1, Color.white, FillRule.OddEven)), Is.True, "even-odd fill with a hole");
        }

        [Test] public void EveryElementConstructsOnADetachedTreeAndPaints()
        {
            var root = new VisualElement();
            root.styleSheets.Add(Resources.Load<StyleSheet>("Interface/Tokens"));
            root.styleSheets.Add(Resources.Load<StyleSheet>("Interface/Kit"));
            var frame = new CutFrame { Cuts = "16 10 10 10", LineWeight = AshfallTokens.Line.Plate, Fill = "bg-panel", Marks = true, Notch = 60, Halo = true };
            var open = new CutFrame { Cut = 12, Corners = "tl br", Open = FrameSide.Right, Tone = "amber-dim" };
            var segments = new SegmentMeter { Segments = 4, Value = .7f, Halo = true };
            var lowSegments = new SegmentMeter { Value = .05f, Pulse = true };
            var line = new LineMeter { Value = .87f, Accent = true, Halo = true };
            var critical = new LineMeter { Value = .05f };
            var ruler = new TickRuler { Spacing = 37.5f, MajorEvery = 3, Position = 314 / 15f, MinorLength = 8, MajorLength = 14, Halo = true };
            var vertical = new TickRuler { Orientation = RulerOrientation.Vertical, Side = TickSide.End, Fade = 0 };
            var arcs = new ArcSegments { Side = ArcSide.Left, Rings = 2, RingGap = 8, Blocks = 6, Value = .5f, Ticks = 16, Halo = true };
            var arcsTop = new ArcSegments { Side = ArcSide.Top, Rings = 1, Blocks = 4, FromEnd = true };
            var gauge = new ArcSegments { Side = ArcSide.Left, Rings = 2, RingGap = 20, RingWeights = "1 2", Ticks = 16, TickPlace = ArcTickPlace.Between, TickLength = 6, EndLength = 80, EndGlow = true, Halo = true };
            var icon = new AshfallIcon("water-solid") { Halo = true, Tone = "cyan-bright" };
            var wordmark = new AshfallWordmarkMark { Align = AshfallAlign.Centre };
            var key = new KeyCap("Esc") { Halo = true };
            var bracket = new Bracket { Length = 10, Halo = true };
            var leader = new LeaderLine { Route = LeaderRoute.Elbow, StartDot = true };
            leader.SetPoints(new Vector2(10, 10), new Vector2(120, 60));
            foreach (var e in new VisualElement[] { frame, open, segments, lowSegments, line, critical, ruler, vertical, arcs, arcsTop, gauge, icon, wordmark, key, bracket, leader })
                root.Add(e);
            Assert.That(root.childCount, Is.EqualTo(16));
            Assert.That(icon.ClassListContains("af-icon"), Is.True);
            Assert.That(icon.ClassListContains("af-drawn"), Is.True);
            Assert.That(key.ClassListContains("af-keycap"), Is.True);
            Assert.That(key.text, Is.EqualTo("Esc"));
            Assert.That(gauge.RingWeight(0), Is.EqualTo(1));
            Assert.That(gauge.RingWeight(1), Is.EqualTo(2));
            Assert.That(gauge.RingWeight(5), Is.EqualTo(2), "rings past the list take its last weight");

            Assert.That(Paints(p => frame.PaintInto(p, new Rect(0, 0, 280, 170))), Is.True, "cut frame");
            Assert.That(Paints(p => open.PaintInto(p, new Rect(0, 0, 200, 80))), Is.True, "open cut frame");
            Assert.That(Paints(p => segments.PaintInto(p, new Rect(0, 0, 118, 7))), Is.True, "segment meter");
            Assert.That(Paints(p => lowSegments.PaintInto(p, new Rect(0, 0, 118, 7))), Is.True, "critical segment meter");
            Assert.That(Paints(p => line.PaintInto(p, new Rect(0, 0, 240, 12))), Is.True, "line meter");
            Assert.That(Paints(p => critical.PaintInto(p, new Rect(0, 0, 240, 12))), Is.True, "critical line meter");
            Assert.That(Paints(p => ruler.PaintInto(p, new Rect(0, 0, 680, 18))), Is.True, "tick ruler with a gradient baseline and halo");
            Assert.That(Paints(p => vertical.PaintInto(p, new Rect(0, 0, 16, 200))), Is.True, "vertical ruler");
            Assert.That(Paints(p => arcs.PaintInto(p, new Rect(0, 0, 28, 210))), Is.True, "arc segments");
            Assert.That(Paints(p => arcsTop.PaintInto(p, new Rect(0, 0, 300, 30))), Is.True, "arc segments, top");
            Assert.That(Paints(p => gauge.PaintInto(p, new Rect(0, 0, 60, 380))), Is.True, "concept 1 edge gauge");
            Assert.That(Paints(p => icon.PaintInto(p, new Rect(0, 0, 22, 22))), Is.True, "icon");
            Assert.That(Paints(p => wordmark.PaintInto(p, new Rect(0, 0, 294, 33))), Is.True, "wordmark");
            Assert.That(Paints(p => key.PaintInto(p, new Rect(0, 0, 34, 22))), Is.True, "key cap");
            Assert.That(Paints(p => bracket.PaintInto(p, new Rect(0, 0, 55, 45))), Is.True, "bracket");
            Assert.That(Paints(p => leader.PaintInto(p, new Rect(0, 0, 200, 100))), Is.True, "leader line");
        }

        [Test] public void FramesDrawInsideTheirRectangle()
        {
            // The outline sits inside the rectangle it is given: its outer edge on the rectangle's edge.
            var frame = new CutFrame { Cuts = "16 10 10 10", LineWeight = 2.3f, Fill = "bg-panel" };
            var size = Drawn(p => frame.PaintInto(p, new Rect(0, 0, 200, 80)));
            Assert.That(size.x, Is.EqualTo(200).Within(1.5f), "frame width");
            Assert.That(size.y, Is.EqualTo(80).Within(1.5f), "frame height");
            Assert.That(size.x, Is.LessThanOrEqualTo(201.5f));
            // A detached frame has no layout, so it paints nothing from generateVisualContent's rectangle.
            Assert.That(float.IsNaN(frame.PaintRect.width) || frame.PaintRect.width <= 0, Is.True, "no layout, no paint rectangle");
            var key = new KeyCap("R");
            var keySize = Drawn(p => key.PaintInto(p, new Rect(0, 0, 22, 22)));
            Assert.That(keySize.x, Is.EqualTo(22).Within(1.5f));
        }

        [Test] public void HaloFollowsTheStrokeAlpha()
        {
            // Saving an empty painter may log; nothing drawn is what this test expects.
            LogAssert.ignoreFailingMessages = true;
            Assert.That(AshfallDraw.HaloFor(new Color(1, 1, 1, .5f)).a, Is.EqualTo(AshfallTokens.Line.HaloAlpha * .5f).Within(1e-5f));
            Assert.That(AshfallDraw.HaloFor(Color.clear).a, Is.EqualTo(0));
            var none = new Color(0, 0, 0, 0);
            Assert.That(Paints(p => AshfallDraw.Line(p, Vector2.zero, new Vector2(40, 0), 2, none, true)), Is.False, "an invisible line has no halo");
            var pts = new[] { Vector2.zero, new Vector2(40, 0), new Vector2(40, 40) };
            Assert.That(Paints(p => AshfallDraw.Polyline(p, pts, 3, false, 2, none, true)), Is.False, "an invisible polyline has no halo");
            Assert.That(Paints(p => AshfallDraw.StrokeArc(p, new Vector2(20, 20), 10, 0, 2, 2, none, true)), Is.False, "an invisible arc has no halo");
            var hidden = new CutFrame { Tone = "#00000000", Halo = true };
            Assert.That(Paints(p => hidden.PaintInto(p, new Rect(0, 0, 100, 40))), Is.False, "tone #00000000 draws no outline, and no halo");
            var rings = new ArcSegments { Tone = "#00000000", Halo = true };
            Assert.That(Paints(p => rings.PaintInto(p, new Rect(0, 0, 28, 210))), Is.False, "invisible rings have no halo");
            var ghost = new AshfallIcon("heart") { Tone = "#00000000", Halo = true };
            Assert.That(Paints(p => ghost.PaintInto(p, new Rect(0, 0, 22, 22))), Is.False, "an invisible icon has no halo");
        }

        [Test] public void ElementGeometryAndStateRules()
        {
            Assert.That(new CutFrame { Cuts = "16 10 10 10" }.ResolvedCuts, Is.EqualTo(new Vector4(16, 10, 10, 10)));
            Assert.That(new CutFrame { Cuts = "8 3" }.ResolvedCuts, Is.EqualTo(new Vector4(8, 3, 8, 3)));
            Assert.That(new CutFrame { Cut = 8, Corners = "tl br" }.ResolvedCuts, Is.EqualTo(new Vector4(8, 0, 8, 0)));
            Assert.That(new CutFrame().ResolvedCuts, Is.EqualTo(Vector4.one * AshfallTokens.Chamfer.S));
            Assert.That(AshfallTokens.Line.Plate, Is.EqualTo(2.3f).Within(1e-5f), "plate frames and the compass baseline");
            Assert.That(new TickRuler().BaselineWeight, Is.EqualTo(AshfallTokens.Line.Plate));
            Assert.That(new Bracket().LineWeight, Is.EqualTo(AshfallTokens.Line.Hairline), "E13 is 1 px");

            Assert.That(LeaderLine.Elbow(Vector2.zero, new Vector2(100, 30), LeaderRoute.Elbow), Is.EqualTo(new Vector2(70, 0)), "run, then 45 degrees");
            Assert.That(LeaderLine.Elbow(Vector2.zero, new Vector2(-20, -90), LeaderRoute.Elbow), Is.EqualTo(new Vector2(0, -70)));
            Assert.That(LeaderLine.Elbow(Vector2.zero, new Vector2(5, 5), LeaderRoute.Straight), Is.EqualTo(Vector2.zero));

            Assert.That(TickRuler.Mod(-1, 3), Is.EqualTo(2));
            Assert.That(TickRuler.Mod(6, 3), Is.EqualTo(0));
            Assert.That(TickRuler.FadeAt(0, 600, 60), Is.EqualTo(0));
            Assert.That(TickRuler.FadeAt(300, 600, 60), Is.EqualTo(1));
            Assert.That(TickRuler.TickCount(680, 37.5f), Is.EqualTo(20), "the same number of tick strokes at every heading");
            Assert.That(ArcSegments.RadiusFor(5, 5), Is.EqualTo(5).Within(1e-4f), "a half circle");
            var gauge = new ArcSegments { Side = ArcSide.Left, EndLength = 80 };
            var rect = new Rect(0, 0, 60, 380);
            gauge.Geometry(rect, out var c, out float R, out float a0, out float a1);
            float ea = gauge.EndAngle(R);
            Assert.That(ea, Is.GreaterThan(0));
            foreach (float a in new[] { a0 + ea, a1 - ea })
            {
                var end = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * R;
                Assert.That(end.y, Is.InRange(-1f, 381f), "the end strokes stay inside the element");
            }

            Assert.That(AshfallMeterBase.LevelFor(.5f, .25f, .1f, false), Is.EqualTo(MeterLevel.Normal));
            Assert.That(AshfallMeterBase.LevelFor(.2f, .25f, .1f, false), Is.EqualTo(MeterLevel.Low));
            Assert.That(AshfallMeterBase.LevelFor(.05f, .25f, .1f, false), Is.EqualTo(MeterLevel.Critical));
            Assert.That(AshfallMeterBase.LevelFor(.9f, .6f, .85f, true), Is.EqualTo(MeterLevel.Critical), "heat: high is bad");
            var meter = new SegmentMeter { Value = .2f };
            Assert.That(meter.DisplayedValue, Is.EqualTo(.2f), "off a panel the value is shown at once");
            Assert.That(meter.Level, Is.EqualTo(MeterLevel.Low));
            Assert.That(meter.ClassListContains("af-meter--low"), Is.True, "a class as well as the colour");
            meter.Value = .05f;
            Assert.That(meter.ClassListContains("af-meter--critical"), Is.True);
            Assert.That(meter.ClassListContains("af-meter--low"), Is.False);
            meter.Value = .9f;
            Assert.That(meter.Level, Is.EqualTo(MeterLevel.Normal));
            var heat = new LineMeter { WarnHigh = true, Value = .3f };
            Assert.That(heat.Low, Is.EqualTo(AshfallMeterBase.DefaultHighLow), "warn-high without thresholds takes the high-side defaults");
            Assert.That(heat.Critical, Is.EqualTo(AshfallMeterBase.DefaultHighCritical));
            Assert.That(heat.Level, Is.EqualTo(MeterLevel.Normal), "a cool reading is not critical");
            heat.Value = .7f; Assert.That(heat.Level, Is.EqualTo(MeterLevel.Low));
            var custom = new LineMeter { Low = .5f, WarnHigh = true };
            Assert.That(custom.Low, Is.EqualTo(.5f), "a threshold that was set stays");
            LogAssert.Expect(LogType.Warning, new Regex("wrong side of low"));
            new SegmentMeter { Low = .2f, Critical = .4f };

            Assert.That(AshfallColour.TryParse("cyan-dim/0.5", out var col), Is.True);
            Assert.That(col.a, Is.EqualTo(.5f).Within(1e-4f));
            Assert.That(col.r, Is.EqualTo(AshfallTokens.Palette.CyanDim.r).Within(1e-4f));
            Assert.That(AshfallColour.TryParse("#8CE6EC", out var hex), Is.True);
            Assert.That(hex, Is.EqualTo(AshfallTokens.Palette.Cyan));
            Assert.That(AshfallColour.TryParse("bg-panel", out var bg), Is.True);
            Assert.That(bg, Is.EqualTo(AshfallTokens.Backing.Panel));
            Assert.That(AshfallColour.TryParse("no-such-colour", out _), Is.False);
            var tinted = new AshfallIcon { Tone = "amber" };
            Assert.That(tinted.ToneColour, Is.EqualTo(AshfallTokens.Palette.Amber));
            Assert.That(new AshfallIcon().ToneColour, Is.EqualTo(AshfallTokens.Palette.Cyan), "default tone");
            LogAssert.Expect(LogType.Warning, new Regex("cyan_dim"));
            var typo = new AshfallIcon { Tone = "cyan_dim" };
            Assert.That(typo.ToneColour, Is.EqualTo(AshfallTokens.Palette.Cyan), "a typo falls back to the default, and is logged once");
            new AshfallIcon { Tone = "cyan_dim" };
        }

        // ---- Generated token files ----

        static Color Hex(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c; }

        [Test] public void GeneratedTokenFilesAreInStepWithTokensJson()
        {
            var t = JObject.Parse(File.ReadAllText(Path.Combine(Design, "tokens.json")));
            foreach (var prop in ((JObject)t["palette"]).Properties())
            {
                Assert.That(AshfallTokens.Palette.TryGet(prop.Name, out var c), Is.True, prop.Name);
                Assert.That(c, Is.EqualTo(Hex((string)prop.Value["hex"])), prop.Name);
            }
            Assert.That(AshfallTokens.Palette.Names.Length, Is.EqualTo(((JObject)t["palette"]).Count));
            foreach (var step in ((JObject)t["type"]["scale"]).Properties())
                Assert.That(AshfallTokens.Type.Size(step.Name), Is.EqualTo(step.Value.Value<float>("size")), step.Name);
            Assert.That(AshfallTokens.Type.LargerTextScale, Is.EqualTo(t["type"].Value<float>("larger-text-scale")));
            Assert.That(AshfallTokens.Line.Regular, Is.EqualTo(t["line"].Value<float>("regular")));
            Assert.That(AshfallTokens.Chamfer.Xl, Is.EqualTo(t["chamfer"].Value<float>("xl")));
            Assert.That(AshfallTokens.Motion.Hover.Seconds, Is.EqualTo(t["motion"]["hover"].Value<float>("duration") / 1000f).Within(1e-5f));
            Assert.That(AshfallTokens.Motion.PanelUnfold.ReducedSeconds, Is.EqualTo(t["motion"]["panel-unfold"]["reduced"].Value<float>("duration") / 1000f).Within(1e-5f));
            Assert.That(AshfallTokens.Motion.WarningPulse.Repeat, Is.EqualTo(t["motion"]["warning-pulse"].Value<int>("repeat")));
            Assert.That(AshfallTokens.Size.MeterSegments, Is.EqualTo(t["size"]["meter"].Value<int>("segments")));

            // Linear blending: the Unity alphas are the generator's, and stronger than the board's for dark colours.
            var ua = t["blending"]["unity-alpha"];
            float lineHalo = ua["line-halo"].Value<float>("unity"), textHalo = ua["text-halo"].Value<float>("unity"), panel = ua["panel"].Value<float>("unity");
            Assert.That(AshfallTokens.Line.HaloAlpha, Is.EqualTo(lineHalo).Within(1e-5f));
            Assert.That(AshfallTokens.Line.HaloAlphaBoard, Is.EqualTo(t["line"].Value<float>("halo-alpha")).Within(1e-5f));
            Assert.That(lineHalo, Is.GreaterThan(t["line"].Value<float>("halo-alpha")));
            Assert.That(AshfallTokens.Backing.Panel.a, Is.EqualTo(panel).Within(1e-5f));
            Assert.That(AshfallTokens.Glow.HaloColor.a, Is.EqualTo(textHalo).Within(1e-5f));

            Assert.That(Resources.Load<StyleSheet>("Interface/Tokens"), Is.Not.Null, "Tokens.uss imports as a style sheet");
            Assert.That(Resources.Load<StyleSheet>("Interface/Kit"), Is.Not.Null, "Kit.uss imports as a style sheet");
            string uss = File.ReadAllText(Path.Combine(Game, "Resources/Interface/Tokens.uss"));
            Assert.That(uss, Does.Contain("--af-color-cyan: " + (string)t["palette"]["cyan"]["hex"] + ";"));
            foreach (var step in ((JObject)t["type"]["scale"]).Properties())
                Assert.That(uss, Does.Contain("--af-type-" + step.Name + "-size: " + step.Value.Value<int>("size") + "px;"), step.Name);
            Assert.That(uss, Does.Contain("--af-line-halo-alpha: " + lineHalo.ToString(CultureInfo.InvariantCulture) + ";"));
            var meter = t["size"]["meter"];
            int segW = meter.Value<int>("segments") * meter.Value<int>("segment") + (meter.Value<int>("segments") - 1) * meter.Value<int>("segment-gap");
            Assert.That(uss, Does.Contain("--af-size-meter-segmented-width: " + segW + "px;"), "the segment meter width follows tokens.json");
            // Every property the HTML boards' tokens.css defines exists in Tokens.uss under the same name.
            var cssNames = Regex.Matches(File.ReadAllText(Path.Combine(Design, "tokens.css")), @"(--af-[a-z0-9-]+):").Cast<Match>().Select(m => m.Groups[1].Value).Distinct();
            foreach (var name in cssNames) Assert.That(uss, Does.Contain(name + ":"), name);
            // Fonts are referenced from UI/Fonts and exist there.
            foreach (JObject face in (JArray)t["font"]["faces"])
            {
                string file = Path.GetFileName((string)face["file"]);
                Assert.That(File.Exists(Path.Combine(Game, "UI/Fonts", file)), Is.True, file);
                Assert.That(uss, Does.Contain("url(\"../../UI/Fonts/" + file + "\")"), file);
            }
            Assert.That(uss, Does.Contain(".lattice-large-text"), "Larger Text follows the class CityHud already sets");

            string kit = File.ReadAllText(Path.Combine(Game, "Resources/Interface/Kit.uss"));
            var halo = t["glow"]["halo"];
            string haloShadow = "0 0 " + halo.Value<int>("blur") + "px rgba(2, 8, 9, " + textHalo.ToString(CultureInfo.InvariantCulture) + ")";
            Assert.That(Hex((string)halo["color"]), Is.EqualTo(Hex("#020809")), "the literal halo colour below");
            foreach (var step in ((JObject)t["type"]["scale"]).Properties())
                Assert.That(Regex.IsMatch(kit, @"\.af-" + step.Name + @" \{[^}]*var\(--af-type-" + step.Name + @"-font\)[^}]*text-shadow: " + Regex.Escape(haloShadow) + @";[^}]*white-space: nowrap"), Is.True, "lettering class " + step.Name);
            Assert.That(kit, Does.Contain("--af-tone: " + (string)t["palette"]["white-dim"]["hex"] + ";"), "key cap outline is white-dim");
            Assert.That(kit, Does.Contain(".af-tone-amber .af-drawn"), "tone classes declare --af-tone on drawn elements below them");
            Assert.That(kit, Does.Contain(".af-drawn.af-tone-amber"), "and on a drawn element that has the class");
        }

        [Test] public void KitModifiersComeAfterTheLetteringTheyOverride()
        {
            string kit = File.ReadAllText(Path.Combine(Game, "Resources/Interface/Kit.uss"));
            int Rule(string selector)
            {
                var m = Regex.Match(kit, @"(^|\n)" + Regex.Escape(selector) + @"\s*[{,]");
                Assert.That(m.Success, Is.True, selector + " is in Kit.uss");
                return m.Index;
            }
            var steps = new[] { ".af-caption", ".af-label", ".af-body", ".af-count", ".af-data", ".af-title", ".af-value", ".af-heading", ".af-display" };
            int lastLettering = steps.Max(Rule);
            foreach (var modifier in new[] { ".af-wrap", ".af-clip", ".af-align-right", ".af-dim", ".af-tone-amber", ".af-glow-cyan", ".af-halo" })
                Assert.That(Rule(modifier), Is.GreaterThan(lastLettering), modifier + " must come after every lettering class to win over it");
            Assert.That(Rule(".af-drawn.af-tone-amber"), Is.GreaterThan(Rule(".af-tone-amber .af-drawn")), "an element's own tone class wins over an ancestor's");
        }

        // ---- Motion ----

        [Test] public void EasingFollowsTheTokenCurves()
        {
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.Linear, .3f), Is.EqualTo(.3f).Within(1e-5f));
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.Out, 0), Is.EqualTo(0));
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.Out, 1), Is.EqualTo(1));
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.Out, .5f), Is.GreaterThan(.7f), "ease-out is ahead at the half");
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.In, .5f), Is.LessThan(.35f));
            Assert.That(AshfallMotion.Ease(AshfallTokens.Curves.InOut, .5f), Is.EqualTo(.5f).Within(.01f));
            float last = 0;
            for (int i = 1; i <= 50; i++) { float v = AshfallMotion.Ease(AshfallTokens.Curves.Out, i / 50f); Assert.That(v, Is.GreaterThanOrEqualTo(last - 1e-5f)); last = v; }
        }

        [Test] public void ReducedMotionKeepsFadesAndDropsMovement()
        {
            var owner = new VisualElement();
            float got = -1; bool done = false;
            var tween = AshfallMotion.Tween(owner, AshfallTokens.Motion.PanelUnfold, v => got = v, () => done = true);
            Assert.That(tween.Running, Is.True);
            Assert.That(got, Is.EqualTo(0), "starts at the beginning");
            Assert.That(tween.Seconds, Is.EqualTo(.22f).Within(1e-5f));
            Assert.That(AshfallMotion.RunningCount, Is.GreaterThanOrEqualTo(1));
            AshfallMotion.ReducedMotion = true;
            Assert.That(got, Is.EqualTo(1), "switching Reduced Motion on ends running tweens");
            Assert.That(done, Is.True);
            Assert.That(tween.Running, Is.False);

            // panel-unfold under Reduced Motion: the fade still plays, for its reduced 120 ms; the scale lands at once.
            float fade = -1, scale = -1; bool unfolded = false;
            var unfold = AshfallMotion.Tween(owner, AshfallTokens.Motion.PanelUnfold, v => fade = v, () => unfolded = true, v => scale = v);
            Assert.That(unfold.Running, Is.True, "a fade is kept under Reduced Motion");
            Assert.That(unfold.Reduced, Is.True);
            Assert.That(unfold.Seconds, Is.EqualTo(.12f).Within(1e-5f), "it runs for the token's reduced duration");
            Assert.That(fade, Is.EqualTo(0), "the fade starts at the beginning");
            Assert.That(scale, Is.EqualTo(1), "movement jumps to its end");
            Assert.That(unfolded, Is.False);
            unfold.Complete();
            Assert.That(fade, Is.EqualTo(1));
            Assert.That(unfolded, Is.True);

            // Tokens whose reduced form is instant, and pure movement, jump.
            float hover = -1;
            var instant = AshfallMotion.Tween(owner, AshfallTokens.Motion.Hover, v => hover = v);
            Assert.That(hover, Is.EqualTo(1), "hover's reduced form is instant");
            Assert.That(instant.Running, Is.False);
            float slide = -1;
            var move = AshfallMotion.Move(owner, AshfallTokens.Motion.NoticeIn, v => slide = v);
            Assert.That(slide, Is.EqualTo(1), "a movement-only tween lands at once");
            Assert.That(move.Running, Is.False);

            float wave = -1;
            var pulse = AshfallMotion.Pulse(owner, AshfallTokens.Motion.WarningPulse, v => wave = v);
            Assert.That(wave, Is.EqualTo(0), "a pulse holds steady");
            Assert.That(pulse.Running, Is.False);

            var bracket = new Bracket();
            bracket.PlayLock();
            Assert.That(bracket.Spread, Is.EqualTo(0), "the lock lands at once");
            var meter = new SegmentMeter { Pulse = true, Value = .05f };
            Assert.That(meter.style.opacity.keyword, Is.EqualTo(StyleKeyword.Null), "no pulse left on the meter");

            AshfallMotion.ReducedMotion = false;
            int before = AshfallMotion.RunningCount;
            var stopped = AshfallMotion.Tween(owner, AshfallTokens.Motion.Hover, _ => { });
            Assert.That(stopped.Reduced, Is.False);
            Assert.That(AshfallMotion.RunningCount, Is.EqualTo(before + 1));
            stopped.Stop();
            Assert.That(stopped.Running, Is.False);
            Assert.That(AshfallMotion.RunningCount, Is.EqualTo(before));
        }

        // ---- A real runtime panel: styles, var(), custom styles, Larger Text and layout ----

        /// A UIDocument on a fresh PanelSettings, with the panel's style and layout passes run through reflection
        /// (BaseVisualElementPanel.ApplyStyles / ValidateLayout are internal). Problem says why it could not be built.
        sealed class KitPanel : IDisposable
        {
            const BindingFlags Any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            public readonly VisualElement Root;
            public readonly string Problem;
            readonly GameObject go;
            readonly PanelSettings settings;
            readonly object panel;
            readonly MethodInfo applyStyles, validateLayout;

            public KitPanel()
            {
                settings = ScriptableObject.CreateInstance<PanelSettings>();
                settings.scaleMode = PanelScaleMode.ConstantPixelSize;
                var theme = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/UI Toolkit/UnityThemes/UnityDefaultRuntimeTheme.tss");
                if (theme != null) settings.themeStyleSheet = theme;
                go = new GameObject("DesignKitTests panel") { hideFlags = HideFlags.HideAndDontSave };
                var doc = go.AddComponent<UIDocument>();
                doc.panelSettings = settings;
                Root = doc.rootVisualElement;
                if (Root == null || Root.panel == null) { Problem = "UIDocument made no panel in this Edit Mode run"; return; }
                panel = Root.panel;
                applyStyles = panel.GetType().GetMethod("ApplyStyles", Any, null, Type.EmptyTypes, null);
                validateLayout = panel.GetType().GetMethod("ValidateLayout", Any, null, Type.EmptyTypes, null);
                if (applyStyles == null || validateLayout == null) Problem = "the panel has no ApplyStyles/ValidateLayout in this Unity";
            }

            public void Update() { applyStyles.Invoke(panel, null); validateLayout.Invoke(panel, null); applyStyles.Invoke(panel, null); }

            public void Dispose()
            {
                if (go != null) UnityEngine.Object.DestroyImmediate(go);
                if (settings != null) UnityEngine.Object.DestroyImmediate(settings);
            }
        }

        static VisualElement Fixed(VisualElement e, float w, float h) { e.style.width = w; e.style.height = h; e.style.flexShrink = 0; return e; }

        [Test] public void KitResolvesInARealPanel()
        {
            using (var kp = new KitPanel())
            {
                if (kp.Problem != null) Assert.Inconclusive(kp.Problem);
                var root = kp.Root;

                // :root scope: sheets on the UIDocument root without the af-tokens class.
                var tokens = Resources.Load<StyleSheet>("Interface/Tokens");
                var kitSheet = Resources.Load<StyleSheet>("Interface/Kit");
                root.styleSheets.Add(tokens); root.styleSheets.Add(kitSheet);
                var rootProbe = (Label)Fixed(new Label("x"), 60, 30); rootProbe.AddToClassList("af-display");
                root.Add(rootProbe);
                kp.Update();
                bool rootScope = Mathf.Approximately(rootProbe.resolvedStyle.fontSize, AshfallTokens.Type.DisplaySize);
                // Recorded, not asserted (screens use AshfallKit.Attach, which adds af-tokens): read it in the Edit Mode log.
                Debug.Log("[DesignKitTests] :root scope on a UIDocument root: " + (rootScope ? "resolves" : "does NOT resolve (font size " + rootProbe.resolvedStyle.fontSize + ")"));

                AshfallKit.Attach(root);
                Assert.That(root.ClassListContains("af-tokens"), Is.True);
                var box = new VisualElement(); box.style.position = Position.Absolute; box.style.left = 0; box.style.top = 0;
                Fixed(box, 600, 400); box.style.flexDirection = FlexDirection.Column; box.style.alignItems = Align.FlexStart;
                root.Add(box);

                var frame = new CutFrame { Cut = 10 }; Fixed(frame, 200, 80);
                var inside = new VisualElement(); inside.style.flexGrow = 1; frame.Add(inside);
                var toned = new VisualElement(); toned.AddToClassList("af-tone-amber");
                var handed = new AshfallIcon("heart"); toned.Add(handed);
                var own = new AshfallIcon("heart"); own.AddToClassList("af-tone-red");
                var plain = new AshfallIcon("heart");
                var wrap = (Label)Fixed(new Label("A paragraph"), 120, 40); wrap.AddToClassList("af-body"); wrap.AddToClassList("af-wrap");
                var body = (Label)Fixed(new Label("Return to the city"), 200, 30); body.AddToClassList("af-body");
                var caption = (Label)Fixed(new Label("ASSAULT RIFLE"), 200, 20); caption.AddToClassList("af-caption");
                var bordered = new VisualElement(); Fixed(bordered, 200, 100);
                bordered.style.borderLeftWidth = 3; bordered.style.borderTopWidth = 5;
                var leader = new LeaderLine(); bordered.Add(leader);
                var meter = new SegmentMeter();
                foreach (var e in new VisualElement[] { frame, toned, own, plain, wrap, body, caption, bordered, meter }) box.Add(e);
                kp.Update();

                // CutFrame: padding from var(--af-space-4) keeps children inside; the frame paints its border box.
                Assert.That(frame.layout.width, Is.EqualTo(200).Within(.01f));
                Assert.That(frame.resolvedStyle.paddingLeft, Is.EqualTo(AshfallTokens.Space.S4).Within(.01f), "var() in padding resolves");
                Assert.That(frame.PaintRect, Is.EqualTo(new Rect(0, 0, 200, 80)), "the frame paints round its border box");
                Assert.That(frame.contentRect.width, Is.EqualTo(200 - 2 * AshfallTokens.Space.S4).Within(.01f));
                Assert.That(inside.layout.x, Is.EqualTo(AshfallTokens.Space.S4).Within(.01f), "children start inside the padding, clear of the line");
                Assert.That(meter.layout.width, Is.EqualTo(118).Within(.01f), "segment meter width from tokens (4 x 28 + 3 x 2)");

                // Tones handed down through customStyle.
                Assert.That(handed.customStyle.TryGetValue(new CustomStyleProperty<Color>("--af-tone"), out var handedTone), Is.True, "--af-tone is declared on a drawn element below .af-tone-amber");
                Assert.That(handedTone, Is.EqualTo(AshfallTokens.Palette.Amber));
                Assert.That(handed.ToneColour, Is.EqualTo(AshfallTokens.Palette.Amber), "the custom-style event reached the icon");
                Assert.That(own.ToneColour, Is.EqualTo(AshfallTokens.Palette.Red), "a tone class on the element itself");
                Assert.That(plain.ToneColour, Is.EqualTo(AshfallTokens.Palette.Cyan), "no tone class: the default");
                toned.RemoveFromClassList("af-tone-amber");
                kp.Update();
                Assert.That(handed.ToneColour, Is.EqualTo(AshfallTokens.Palette.Cyan), "removing the tone class restores the default");

                // Lettering: modifiers win, single lines do not wrap, vars and fonts resolve.
                Assert.That(wrap.resolvedStyle.whiteSpace, Is.EqualTo(WhiteSpace.Normal), ".af-wrap wins over the lettering class");
                Assert.That(body.resolvedStyle.whiteSpace, Is.EqualTo(WhiteSpace.NoWrap));
                Assert.That(body.resolvedStyle.fontSize, Is.EqualTo(AshfallTokens.Type.BodySize).Within(.01f));
                Assert.That(body.resolvedStyle.color, Is.EqualTo(AshfallTokens.Palette.White));
                Assert.That(caption.resolvedStyle.color, Is.EqualTo(AshfallTokens.Palette.WhiteDim));
                var font = body.resolvedStyle.unityFontDefinition;
                Assert.That(font.font != null || font.fontAsset != null, Is.True, "-unity-font-definition: var(--af-type-body-font) gives a font");
                if (font.font != null) Assert.That(font.font.name, Does.Contain("SofiaSansSemiCondensed-Regular"));
                Assert.That(caption.resolvedStyle.letterSpacing, Is.EqualTo(3).Within(.01f), "caption tracking (0.03 em) written as 3 in em/100");

                // Larger Text through the kit switch.
                AshfallKit.LargerText = true;
                kp.Update();
                Assert.That(root.ClassListContains(AshfallKit.LargerTextClass), Is.True);
                Assert.That(body.resolvedStyle.fontSize, Is.EqualTo(AshfallTokens.Type.LargerSize("body")).Within(.01f), "Larger Text scales the body step");
                AshfallKit.LargerText = false;
                kp.Update();
                Assert.That(body.resolvedStyle.fontSize, Is.EqualTo(AshfallTokens.Type.BodySize).Within(.01f));

                // Leader lines: points from the parent's layout space lose the parent's border.
                leader.SetPointsFromParentLayout(new Vector2(20, 30), new Vector2(100, 60));
                Assert.That(leader.From, Is.EqualTo(new Vector2(17, 25)));
                Assert.That(leader.To, Is.EqualTo(new Vector2(97, 55)));

                AshfallKit.Detach(root);
            }
        }
    }
}
