using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
    /// Playtest fixes, 23 Nov 2026 (notes 1 and 5): Torr stands on the calm Idle 4 (TorrIdlePass20261123) and Oren walks on
    /// clips retargeted to his own rig with a stride that fits his route (OrenWalkPass20261123), on a route without a
    /// zero-length segment.
    public class TorrOrenPlaytestTests
    {
        static T Prefab<T>(string path) where T : Component
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Assert.That(go, Is.Not.Null, path);
            return go.GetComponent<T>();
        }

        [Test] public void TorrStandsOnTheCalmIdle()
        {
            var a = Prefab<ActorAnimation>("Assets/AthenHill/Prefabs/WardNpcs/WardNpc_Torr.prefab");
            Assert.That(a.idle.name, Is.EqualTo("torr_idle_244"));
            Assert.That(a.walk, Is.SameAs(a.idle)); Assert.That(a.run, Is.SameAs(a.idle));
            Assert.That(a.talk.name, Is.EqualTo("torr_talk_309"));
            Assert.That(AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/AthenHill/Art/Imported/Meshy/WardNpcs/Torr/Clips/torr_idle_246.anim"), Is.Not.Null, "previous idle kept for rollback");
        }

        [Test] public void OrenWalkStrideFitsHisRoute()
        {
            var a = Prefab<ActorAnimation>("Assets/AthenHill/Prefabs/WardResidents/WardResident_Oren.prefab");
            float rate = .8f / a.walkStrideSpeed;
            Assert.That(rate, Is.InRange(.8f, 1.2f), "walk playback at the 0.8 m/s route speed");
            // his pacing ease into a stop keeps the walk at 0.75 x or more (was 0.45 x: slow motion before every stop)
            Assert.That(rate * .75f, Is.GreaterThan(.6f));
            foreach (var role in new[] { "walk", "idle" })
                Assert.That(File.Exists($"Assets/AthenHill/Art/Imported/Meshy/WardResidents/Oren/Clips/Previous/carrier_{role}_20261120.anim"), $"previous {role} kept");
        }

        [Test] public void OrenRouteHasNoZeroLengthSegment()
        {
            var routes = JObject.Parse(File.ReadAllText(Path.Combine(Application.dataPath, "../../../art/ward_residents_20261120/routes.json")));
            var pts = ((JArray)routes["water"]["points"]).Select(p => new Vector2((float)p[0], (float)p[1])).ToArray();
            for (int i = 0; i < pts.Length; i++)
                Assert.That(Vector2.Distance(pts[i], pts[(i + 1) % pts.Length]), Is.GreaterThan(.05f), "segment " + i);
            var stops = (JArray)routes["water"]["stops"];
            Assert.That(stops.Select(s => (int)s["waypoint"]).All(w => w >= 0 && w < pts.Length));
        }

        [Test] public void SideFramingIsAppendedSoSavedFramingsKeepTheirValues()
        {
            Assert.That((int)ResidentReviewCamera.Framing.Face, Is.EqualTo(0));
            Assert.That((int)ResidentReviewCamera.Framing.Body, Is.EqualTo(1));
            Assert.That((int)ResidentReviewCamera.Framing.Beside, Is.EqualTo(2));
            Assert.That((int)ResidentReviewCamera.Framing.Side, Is.EqualTo(3));
        }
    }
}
