using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace AthenHill.Editor
{
    static class GateWindSleeveRig
    {
        const float Mouth = .485f;
        const float Length = 2.19f;
        const int Sections = 4;

        public static void Fit(GameObject prefab, List<LOD> levels, string directory)
        {
            var motion = prefab.AddComponent<GateWindSleeve>();
            var bones = new Transform[Sections + 1];
            bones[0] = motion.spindle = Joint("Sleeve bearing", prefab.transform, Vector3.up * 5.77f);
            motion.cloth = new Transform[Sections];
            for (int i = 0; i < Sections; i++)
            {
                float spacing = i == 0 ? Mouth : Length / Sections;
                bones[i + 1] = motion.cloth[i] = Joint("Sleeve fold " + (i + 1), bones[i], Vector3.left * spacing);
            }

            foreach (var level in levels)
            {
                var renderers = level.renderers;
                for (int i = 0; i < renderers.Length; i++)
                {
                    var original = renderers[i];
                    if (!original.name.StartsWith("Sleeve", System.StringComparison.Ordinal)) continue;
                    var go = original.gameObject;
                    var filter = go.GetComponent<MeshFilter>();
                    var mesh = Object.Instantiate(filter.sharedMesh);
                    var bind = new Matrix4x4[bones.Length];
                    for (int j = 0; j < bones.Length; j++)
                        bind[j] = bones[j].worldToLocalMatrix * go.transform.localToWorldMatrix;
                    mesh.bindposes = bind;
                    var vertices = mesh.vertices;
                    var weights = new BoneWeight[vertices.Length];
                    for (int j = 0; j < vertices.Length; j++)
                    {
                        float along = -prefab.transform.InverseTransformPoint(go.transform.TransformPoint(vertices[j])).x;
                        float station = Mathf.Clamp01((along - Mouth) / Length) * Sections;
                        int start = Mathf.Min(Sections - 1, Mathf.FloorToInt(station));
                        float fraction = station - start;
                        weights[j] = new BoneWeight { boneIndex0 = start, boneIndex1 = start + 1,
                            weight0 = 1f - fraction, weight1 = fraction };
                    }
                    mesh.boneWeights = weights;
                    mesh.name = "GateWind" + original.name + i;
                    var path = directory + mesh.name + ".asset";
                    var saved = AssetDatabase.LoadAssetAtPath<Mesh>(path);
                    if (saved)
                    {
                        EditorUtility.CopySerialized(mesh, saved);
                        EditorUtility.SetDirty(saved);
                        Object.DestroyImmediate(mesh);
                    }
                    else
                    {
                        AssetDatabase.CreateAsset(mesh, path);
                        saved = mesh;
                    }
                    var materials = original.sharedMaterials;
                    Object.DestroyImmediate(original);
                    Object.DestroyImmediate(filter);
                    var skin = go.AddComponent<SkinnedMeshRenderer>();
                    skin.sharedMesh = saved;
                    skin.sharedMaterials = materials;
                    skin.rootBone = prefab.transform;
                    skin.bones = bones;
                    skin.localBounds = new Bounds(new Vector3(0, 4.9f, 0), new Vector3(5.8f, 3.8f, 5.8f));
                    renderers[i] = skin;
                }
            }
        }

        static Transform Joint(string name, Transform parent, Vector3 rest)
        {
            var joint = new GameObject(name).transform;
            joint.SetParent(parent, false);
            joint.localPosition = rest;
            return joint;
        }
    }
}
