using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace AthenHill.Tests
{
    public class PipSceneTests
    {
        // Loading the complete Ward scene took over four minutes in the capped headless Editor.
        [Test, Timeout(600000)]
        public void SavedEncounterHasOneFriendlyChassisAndUsesTheFreightMule()
        {
            var scene = EditorSceneManager.OpenPreviewScene("Assets/AthenHill/Scenes/AthenHill.unity");
            try
            {
                var r = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<FirstRobotEncounter>(true)).Single();
                var berms = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshFilter>(true))
                    .Single(f => f.name == "Berms ground");
                Assert.That(berms.GetComponent<MeshCollider>().sharedMesh, Is.SameAs(berms.sharedMesh));
                Assert.That(AssetDatabase.GetAssetPath(berms.sharedMesh), Is.EqualTo(BermsGroundPath));
                Assert.That(r.freight.robotRescue, Is.SameAs(r));
                Assert.That(r.freight.vehicle.IsPrimary, Is.True);
                Assert.That(r.freight.playerAnimation.HasAuthoredClips, Is.True);
                Assert.That(r.tray.mission, Is.Null, "Pip cannot stand in for a provision crate");
                Assert.That(r.tray.transform.parent, Is.SameAs(r.fieldSeat));
                Assert.That(r.walker.GetComponentsInChildren<FeralDroid>(true), Is.Empty);
                Assert.That(r.walker.transform.IsChildOf(r.tray.transform), Is.True);
                var model = Resources.Load<GameObject>(PipWalker.ModelPath);
                Assert.That(AssetDatabase.GetAssetPath(model), Is.EqualTo("Assets/AthenHill/Resources/PipMaintenance.glb"));
                var joints = model.GetComponentsInChildren<Transform>(true).Select(t => t.name).ToArray();
                foreach (string joint in new[] { "Hip", "Knee", "Ankle", "Sole", "Shoulder", "Elbow" })
                    foreach (string side in new[] { "L", "R" })
                        Assert.That(joints.Count(name => name == joint + side), Is.EqualTo(1));
                Assert.That(joints.Count(name => name == "Head"), Is.EqualTo(1));
                Assert.That(model.GetComponentsInChildren<MeshFilter>(true).All(f =>
                    AssetDatabase.GetAssetPath(f.sharedMesh) == AssetDatabase.GetAssetPath(model)), Is.True);
                Assert.That(r.walker.speaker.spatialBlend, Is.EqualTo(1));
                Assert.That(r.call.length, Is.GreaterThan(1));
                Assert.That(r.walker.speaker.outputAudioMixerGroup.name, Is.EqualTo("SFX"));
                Assert.That(r.fieldSeat.position.x, Is.LessThan(-60));
                Assert.That(r.shopSeat.position.x, Is.GreaterThan(-58));
                Assert.That(r.westRoad.Contains(r.fieldSeat.position) && r.westRoad.Contains(r.shopBay.position), Is.True);
                Assert.That(Vector3.Distance(r.shopSeat.position, r.shopBay.position), Is.GreaterThan(2));
                var parkedTruck = scene.GetRootGameObjects().Single(go => go.name == "Karaveen truck").GetComponent<BoxCollider>();
                Assert.That(parkedTruck.enabled && parkedTruck.gameObject.activeInHierarchy, Is.True);
                var probe = new GameObject("Mule staging volume") { hideFlags = HideFlags.HideAndDontSave };
                try
                {
                    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(probe, scene);
                    var box = probe.AddComponent<BoxCollider>();
                    var mule = r.freight.vehicle;
                    box.size = mule.bodyQueryHalfSize * 2;
                    var center = r.shopBay.position + r.shopBay.rotation * mule.bodyQueryCentre;
                    Assert.That(Physics.ComputePenetration(box, center, r.shopBay.rotation, parkedTruck,
                        parkedTruck.transform.position, parkedTruck.transform.rotation, out _, out _), Is.False,
                        "Second Shift must be able to call the Mule beside the parked market truck");
                }
                finally { Object.DestroyImmediate(probe); }
                Assert.That(Vector3.Distance(r.fieldSeat.position, r.brushRack.transform.position), Is.GreaterThan(5));
                Assert.That(Vector3.Distance(r.shopSeat.position, r.spindleRack.transform.position), Is.GreaterThan(15));
            }
            finally { EditorSceneManager.ClosePreviewScene(scene); }
        }

        const string BermsGroundPath = "Assets/AthenHill/Art/OuterBerms/BermsGround.asset";

        [Test]
        public void StockMuleApproachToWestGateHasAContinuousDrivableGrade()
        {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(BermsGroundPath);
            Assert.That(mesh, Is.Not.Null);
            var ground = new GameObject("West Gate tyre probe") { hideFlags = HideFlags.HideAndDontSave };
            try
            {
                var collider = ground.AddComponent<MeshCollider>();
                collider.sharedMesh = mesh;
                Physics.SyncTransforms();
                var lane = new[] { new Vector2(-76, -1.5f), new Vector2(-72, -.85f),
                    new Vector2(-68, .05f), new Vector2(-64, .7f), new Vector2(-60.01f, .7f) };
                foreach (float side in new[] { -.86f, 0f, .86f })
                {
                    for (int i = 1; i < lane.Length; i++)
                    {
                        var a = lane[i - 1];
                        var b = lane[i];
                        var travel = (b - a).normalized;
                        var wheelOffset = new Vector2(-travel.y, travel.x) * side;
                        for (int j = 0; j <= 32; j++)
                        {
                            var at = Vector2.Lerp(a, b, j / 32f) + wheelOffset;
                            // The actual Ward paving starts at x=-60 with its surface at y=0.
                            if (at.x >= -60) continue;
                            var ray = new Ray(new Vector3(at.x, 3, at.y), Vector3.down);
                            Assert.That(collider.Raycast(ray, out var hit, 6), Is.True, $"Tyre support at {at}");
                            var slope = Mathf.Abs(Vector2.Dot(new Vector2(hit.normal.x, hit.normal.z), travel) / hit.normal.y);
                            Assert.That(slope, Is.LessThan(.135f), $"Loaded road grade at {at}");
                            if (at.x > -60.04f)
                                Assert.That(Mathf.Abs(hit.point.y), Is.LessThan(.01f), "The approach meets the paving");
                        }
                    }
                }
            }
            finally { Object.DestroyImmediate(ground); }
        }

        [Test]
        public void WalkerReportsTheFoldedKneeAndBothWalkingJoints()
        {
            var root = new GameObject("Pip hinge test") { hideFlags = HideFlags.HideAndDontSave };
            try
            {
                var walker = root.AddComponent<PipWalker>();
                if (root.transform.childCount == 0)
                {
                    var awake = typeof(PipWalker).GetMethod("Awake", BindingFlags.Instance | BindingFlags.NonPublic);
                    Assert.That(awake, Is.Not.Null);
                    awake.Invoke(walker, null);
                }
                Assert.That(walker.Folded, Is.True);
                Assert.That(walker.LeftKneeAngle, Is.EqualTo(124f).Within(.01f));
                Assert.That(walker.RightKneeAngle, Is.EqualTo(124f).Within(.01f));

                var joints = walker.GetComponentsInChildren<Transform>();
                var left = joints.Single(t => t.name == "KneeL");
                var right = joints.Single(t => t.name == "KneeR");
                left.localRotation = Quaternion.identity;
                right.localRotation = Quaternion.AngleAxis(36f, Vector3.right);
                Assert.That(walker.LeftKneeAngle, Is.EqualTo(0f).Within(.01f));
                Assert.That(walker.RightKneeAngle, Is.EqualTo(36f).Within(.01f));
                left.localRotation = right.localRotation;
                right.localRotation = Quaternion.identity;
                Assert.That(walker.LeftKneeAngle, Is.EqualTo(36f).Within(.01f));
                Assert.That(walker.RightKneeAngle, Is.EqualTo(0f).Within(.01f));
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void TrustedLinkWaitsForCapacityAndSurvivesContinue()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<LatticeCatalog>("Assets/AthenHill/Resources/LatticeCatalog.asset");
            var module = catalog.modules.Single(m => m.id == PipRecoveryProgress.Link);
            Assert.That(module.capacityCost, Is.EqualTo(1));
            var occupied = new LatticeModule { id = "occupied", starter = true, capacityCost = 1 };
            using var lattice = new LatticeModel(new[] { occupied, module }, null, () => 1);
            Assert.That(lattice.TryInstall(module.id, out _), Is.False);
            lattice.Discover(PipRecoveryProgress.Trusted);
            Assert.That(lattice.TryInstall(module.id, out _), Is.True);
            Assert.That(lattice.TrySetEnabled(module.id, true, out _), Is.False);
            Assert.That(lattice.Online(occupied.id), Is.True);
            lattice.TrySetEnabled(occupied.id, false, out _);
            Assert.That(lattice.TrySetEnabled(module.id, true, out _), Is.True);
            lattice.Restore(lattice.Capture(), true);
            Assert.That(lattice.Online(module.id), Is.True);
            Assert.That(lattice.CapacityUsed, Is.EqualTo(1));
        }
    }
}
