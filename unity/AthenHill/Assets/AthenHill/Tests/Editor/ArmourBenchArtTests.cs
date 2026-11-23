using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Armour phase 3 bench art (art/armour_crafting_20261122/phase3/art/fix): the forge heat lights the coals' own emission on the
 /// Bench Surface (not the hover rim), stand-ins keep _EmissionColor; Torr's built benches draw the art on Bench Surface with
 /// cold coals, and the front plate's crack is on the repair's bench only.
 public class ArmourBenchArtTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  const string Surface="Athen Hill/Bench Surface";
  static readonly int BenchEmission=Shader.PropertyToID("_BenchEmission"),EmissionColor=Shader.PropertyToID("_EmissionColor");
  GameObject go; Material mat;
  [TearDown] public void TearDown(){if(go)Object.DestroyImmediate(go);if(mat)Object.DestroyImmediate(mat);}

  AssemblyParam Glowing(Shader shader,out MeshRenderer r)
  {
   Assert.That(shader,Is.Not.Null);
   go=new GameObject("coals");r=go.AddComponent<MeshRenderer>();mat=new Material(shader);r.sharedMaterial=mat;
   var p=go.AddComponent<AssemblyParam>();p.id="armourfix.heat";p.glow=r;p.glowColor=new Color(1.9f,.6f,.15f);
   return p;
  }
  static bool Has(Renderer r,int id){var b=new MaterialPropertyBlock();r.GetPropertyBlock(b);return b.HasColor(id);}
  static float Level(Renderer r,int id){var b=new MaterialPropertyBlock();r.GetPropertyBlock(b);var c=b.GetColor(id);return Mathf.Max(c.r,c.g,c.b);}

  [Test] public void HeatLightsTheBenchSurfacesOwnEmissionNotTheHoverRim()
  {
   var p=Glowing(AssetDatabase.LoadAssetAtPath<Shader>("Assets/AthenHill/Shaders/BenchSurface.shader"),out var r);
   p.Set(1);
   Assert.That(Level(r,BenchEmission),Is.GreaterThan(1f),"hot coals glow");
   Assert.That(Has(r,EmissionColor),Is.False,"_EmissionColor is the bench's hover rim on the Bench Surface: the heat must not use it");
   p.Set(.5f);
   float half=Level(r,BenchEmission);Assert.That(half,Is.GreaterThan(.2f).And.LessThan(1.5f),"half heat, half glow");
   p.Set(0);
   Assert.That(Level(r,BenchEmission),Is.EqualTo(0f).Within(1e-5f),"cold coals are dark");
  }

  [Test] public void AStandInStillGlowsThroughEmissionColor()
  {
   var p=Glowing(Shader.Find("Universal Render Pipeline/Lit"),out var r);
   p.Set(1);
   Assert.That(Level(r,EmissionColor),Is.GreaterThan(1f));
   Assert.That(Has(r,BenchEmission),Is.False);
  }

  static GameObject Prefab(string name){var g=AssetDatabase.LoadAssetAtPath<GameObject>(Dir+name+".prefab");Assert.That(g,Is.Not.Null,name);return g;}

  [Test] public void TheCrackIsOnTheRepairsBenchOnly()
  {
   foreach(var (name,shown) in new[]{("VestBenchStandIns",false),("VestServiceBenchStandIns",true)})
   {
    var crack=Prefab(name).GetComponentsInChildren<Transform>(true).Where(t=>t.name=="vest_cracked_plate_crack").ToArray();
    Assert.That(crack.Length,Is.EqualTo(1),name);
    Assert.That(crack[0].parent.name,Is.EqualTo("vest_cracked_plate"),name);
    Assert.That(crack[0].gameObject.activeSelf,Is.EqualTo(shown),name+(shown?": the repair strips a cracked plate":": the vest job's new vest has a sound plate"));
   }
  }

  [Test] public void TorrsBenchesDrawTheArtOnBenchSurfaceWithColdCoals()
  {
   foreach(var name in new[]{"VestBenchStandIns","VestServiceBenchStandIns"})
   {
    var root=Prefab(name);
    var parts=root.GetComponentsInChildren<AssemblyPart>(true).Where(p=>p.id.StartsWith("vest.")||p.id.StartsWith("armourfix.")).ToArray();
    Assert.That(parts.Length,Is.EqualTo(50),name+": 41 vest parts and 9 fixtures");
    foreach(var p in parts)foreach(var r in p.renderers)foreach(var m in r.sharedMaterials)
     Assert.That(m&&m.shader.name==Surface,Is.True,$"{name}: {p.id} renderer {r.name} is on {(m?m.shader.name:"no material")}");
    var heat=root.GetComponentsInChildren<AssemblyParam>(true).Single(p=>p.id=="armourfix.heat");
    Assert.That(heat.glow,Is.Not.Null,name+": the heat lights the coals");
    var ember=heat.glow.sharedMaterials.Where(m=>m&&m.IsKeywordEnabled("_EMISSION")).ToArray();
    Assert.That(ember.Length,Is.EqualTo(1),name+": one ember material on the coals");
    Assert.That(ember[0].GetTexture("_EmissionMap"),Is.Not.Null,name+": the embers have their map");
    var c=ember[0].GetColor("_BenchEmission");Assert.That(Mathf.Max(c.r,c.g,c.b),Is.EqualTo(0f),name+": the coals are drawn cold until the heat param lights them");
    Assert.That(AssemblyParam.GlowProperty(heat.glow),Is.EqualTo(BenchEmission),name);
   }
  }
 }
}
