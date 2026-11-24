using NUnit.Framework;
using UnityEngine;

namespace AthenHill.Tests
{
 public sealed class LatticeNavigationTests
 {
  [TestCase(0f)]
  [TestCase(37f)]
  [TestCase(90f)]
  [TestCase(222f)]
  public void HeadingUpRotatesCameraForwardToTopWithoutChangingDistance(float heading)
  {
   var northUp = WorldMapMath.HeadingToPanel(heading) * 48f;
   var rotated = WorldMapMath.RotatePanel(northUp, -heading);
   Assert.That(rotated.x, Is.EqualTo(0f).Within(.001f));
   Assert.That(rotated.y, Is.EqualTo(-48f).Within(.001f));
  }

  [Test]
  public void IndependentProjectionKeepsSurveyAndContactOnTheSameAnchor()
  {
   var anchor = new Vector2(-108, 33);
   var full = new MapView(Vector2.zero, 4, new Vector2(1400, 760));
   var field = new MapView(anchor, 2, new Vector2(210, 144));
   var survey = new Rect(-108, 13, 10, 20);
   Assert.That(field.WorldRectToPanel(survey).min, Is.EqualTo(field.WorldToPanel(anchor)));
   Assert.That(field.WorldToPanel(anchor), Is.EqualTo(field.size * .5f));
   field = field.ZoomAt(field.size * .5f, 1.5f, .1f, 14);
   Assert.That(field.WorldToPanel(anchor), Is.EqualTo(field.size * .5f));
   Assert.That(full.scale, Is.EqualTo(4));
   Assert.That(full.centre, Is.EqualTo(Vector2.zero));
  }

  [Test]
  public void AdaptiveFadesAfterNavigationButFullStaysVisibleAndReducedMotionCuts()
  {
   var view = new MinimapPresentation();
   Assert.That(view.Step(InterfaceMode.Adaptive, true, false, true, 3, .01f), Is.EqualTo(1));
   Assert.That(view.Step(InterfaceMode.Adaptive, false, false, false, 9.1f, .3f), Is.EqualTo(.5f).Within(.001f));
   Assert.That(view.Step(InterfaceMode.Adaptive, false, false, true, 9.2f, .01f), Is.Zero);
   Assert.That(view.Step(InterfaceMode.Adaptive, false, true, true, 9.3f, .01f), Is.EqualTo(1));
   view.Reset();
   Assert.That(view.Step(InterfaceMode.Adaptive, false, false, true, 9.4f, .01f), Is.Zero);
   Assert.That(view.Step(InterfaceMode.Full, false, false, true, 9.4f, .01f), Is.EqualTo(1));
  }

  [Test]
  public void SensorRangeIsMeasuredToHazardEdgeAndToPointContacts()
  {
   var at = new Vector2(36, 0);
   Assert.That(LatticeSensors.InRange(Vector2.zero, at, 36), Is.True);
   Assert.That(LatticeSensors.InRange(Vector2.zero, at, 35), Is.False);
   Assert.That(LatticeSensors.InRange(Vector2.zero, at, 35, 1), Is.True);
   Assert.That(LatticeSensors.InRange(Vector2.zero, at, 35, .8f), Is.False);
  }
 }
}
