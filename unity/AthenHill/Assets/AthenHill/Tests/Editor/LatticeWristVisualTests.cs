using System.Linq;
using NUnit.Framework;
using UnityEngine;

namespace AthenHill.Tests
{
 public class LatticeWristVisualTests
 {
  [Test] public void WristProcessorImportsWithSeparateHousingAndAdjustableStrap()
  {
   var asset=Resources.Load<GameObject>("Lattice/WristProcessor");
   Assert.That(asset,Is.Not.Null);
   var meshes=asset.GetComponentsInChildren<MeshFilter>(true);
   Assert.That(meshes.Count(m=>m.sharedMesh!=null),Is.GreaterThanOrEqualTo(2));
   var model=asset.GetComponentsInChildren<Transform>(true);
   Assert.That(model.Any(t=>t.name=="Wrist strap"),Is.True);
   Assert.That(model.Any(t=>t.name=="Controller housing"),Is.True);
   Assert.That(asset.GetComponentsInChildren<Collider>(true),Is.Empty);
  }

  [Test] public void ThirdPersonShellRevealsDuringWristHold()
  {
   Assert.That(LatticeWristVisuals.ThirdPersonRevealOpacity(.17f),Is.LessThan(.1f));
   Assert.That(LatticeWristVisuals.ThirdPersonRevealOpacity(.32f),Is.InRange(.4f,.6f));
   Assert.That(LatticeWristVisuals.ThirdPersonRevealOpacity(.42f),Is.EqualTo(1));
  }

  [Test] public void WristCheckRisesHoldsAndReturnsInOneShot()
  {
   Assert.That(LatticeWristVisuals.CheckWeight(-.01f),Is.Zero);
   Assert.That(LatticeWristVisuals.CheckWeight(0),Is.Zero);
   Assert.That(LatticeWristVisuals.CheckWeight(.08f),Is.InRange(.35f,.6f));
   Assert.That(LatticeWristVisuals.CheckWeight(.25f),Is.EqualTo(1));
   Assert.That(LatticeWristVisuals.CheckWeight(.52f),Is.InRange(.4f,.7f));
   Assert.That(LatticeWristVisuals.CheckWeight(.65f),Is.Zero);
  }
 }
}
