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

        [TestCase(3.4f, false)]
        [TestCase(6f, false)]
        [TestCase(6f, true)]
        public void ExtendedGaitPlantsBothSolesAtPlayerPace(float speed, bool reducedMotion)
        {
            var root = new GameObject("Pip gait measurement") { hideFlags = HideFlags.HideAndDontSave };
            try
            {
                var walker = root.AddComponent<PipWalker>();
                const BindingFlags instance = BindingFlags.Instance | BindingFlags.NonPublic;
                if (root.transform.childCount == 0) typeof(PipWalker).GetMethod("Awake", instance).Invoke(walker, null);
                var pose = typeof(PipWalker).GetMethod("Pose", instance);
                var advance = typeof(PipWalker).GetMethod("AdvanceGait", instance);
                var joints = walker.GetComponentsInChildren<Transform>();
                var soles = new[] {joints.Single(t => t.name == "SoleL"), joints.Single(t => t.name == "SoleR")};
                var head = joints.Single(t => t.name == "Head");
                float foldedHeight = head.position.y;
                pose.Invoke(walker, new object[] {false, true, false});
                Assert.That(head.position.y - foldedHeight, Is.GreaterThan(.65f), "deployed chassis height");
                Assert.That(head.position.y, Is.GreaterThan(1.39f), "optics above the original 1.24 m silhouette");
                float maxLift = 0, maxSlip = 0;
                var planted = new int[2];
                var last = new Vector3[2];
                const float dt = 1f / 120;
                for (int frame = 0; frame < 360; frame++)
                {
                    root.transform.position += Vector3.forward * (speed * dt);
                    advance.Invoke(walker, new object[] {speed * dt, dt});
                    pose.Invoke(walker, new object[] {false, reducedMotion, false});
                    for (int side = 0; side < soles.Length; side++)
                    {
                        var foot = soles[side].position;
                        if (frame > 60)
                        {
                            Assert.That(foot.y, Is.GreaterThan(-.002f));
                            maxLift = Mathf.Max(maxLift, foot.y);
                            if (last[side].y < .0001f && foot.y < .0001f)
                            {
                                planted[side]++;
                                maxSlip = Mathf.Max(maxSlip, Mathf.Abs(last[side].z - foot.z));
                            }
                        }
                        last[side] = foot;
                    }
                }
                Assert.That(planted.Min(), Is.GreaterThan(75));
                Assert.That(maxSlip, Is.LessThan(.004f), "planted sole displacement per 120 Hz sample");
                Assert.That(maxLift, Is.GreaterThan(speed > 5 ? .26f : .12f));
                Debug.Log($"Pip at {speed} m/s, reduced motion {reducedMotion}: " +
                    $"max sole lift {maxLift:F3} m, max stance slip {maxSlip:F5} m, contacts {planted[0]}/{planted[1]}");
                pose.Invoke(walker, new object[] {true, false, true});
                Assert.That(walker.LeftKneeAngle, Is.EqualTo(124).Within(.01));
                Assert.That(head.position.y, Is.EqualTo(foldedHeight).Within(.001f));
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
