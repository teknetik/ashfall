using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
namespace AthenHill.Tests
{
 public class PlayerLocomotionTests
 {
  [Test]
  public void EquippedPlayerRunLowersTheRecoveringHeelAndRetainsTheSupportFoot()
  {
   var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/AthenHill/Prefabs/MeshyPlayer.prefab");
   var instance=Object.Instantiate(prefab);
   try
   {
    var actor=instance.GetComponent<ActorAnimation>();
    const string soldier="Assets/AthenHill/Art/CharacterMotion/Player/SoldierRun.glb";
    Assert.That(AssetDatabase.GetAssetPath(actor.run),Is.EqualTo(soldier));
    var source=AssetDatabase.LoadAllAssetsAtPath("Assets/AthenHill/Art/Imported/Meshy/colonist.glb")
     .OfType<AnimationClip>().Single(c=>c.name=="run");
    var rig=actor.animationSource.transform;
    var feet=rig.GetComponentsInChildren<Transform>().Where(t=>t.name=="LeftFoot"||t.name=="RightFoot").ToArray();
    Assert.That(feet.Length,Is.EqualTo(2));
    float highBefore=0, highAfter=0, contactDrift=0;
    int contacts=0;
    for(int frame=0;frame<19;frame++)
    {
     float time=source.length*frame/19;
     source.SampleAnimation(rig.gameObject,time);
     var before=feet.Select(f=>rig.InverseTransformPoint(f.position)).ToArray();
     actor.run.SampleAnimation(rig.gameObject,time);
     for(int side=0;side<feet.Length;side++)
     {
      var after=rig.InverseTransformPoint(feet[side].position);
      highBefore=Mathf.Max(highBefore,before[side].y);
      highAfter=Mathf.Max(highAfter,after.y);
      if(before[side].y<.27f)
      {
       contacts++;
       contactDrift=Mathf.Max(contactDrift,Vector3.Distance(before[side],after));
      }
     }
    }
    Assert.That(contacts,Is.GreaterThan(9));
    Assert.That(contactDrift,Is.LessThan(.003f));
    Assert.That(highBefore-highAfter,Is.GreaterThan(.20f));
    Assert.That(6/(actor.runStrideSpeed*actor.run.length)*2,Is.InRange(3.9f,4.2f));
   }
   finally{Object.DestroyImmediate(instance);}
  }

  [Test]
  public void LocomotionKeepsTheIdleShoulderAttachmentAndClosesItsLoop()
  {
   var scene=EditorSceneManager.OpenPreviewScene("Assets/AthenHill/Scenes/AthenHill.unity");
   try
   {
    var motor=scene.GetRootGameObjects().SelectMany(r=>r.GetComponentsInChildren<PlayerMotor>(true)).Single();
    var actor=motor.actor;var root=actor.animationSource.gameObject;
    var bones=actor.animationSource.GetComponentsInChildren<Transform>(true).ToDictionary(t=>t.name);
    Vector3 Direction(string side)=>bones["Spine"].InverseTransformDirection(bones[side+"Arm"].position-bones[side+"Shoulder"].position).normalized;
    actor.idle.SampleAnimation(root,0);
    var left=Direction("Left");var right=Direction("Right");
    foreach(var clip in new[]{actor.walk,actor.run})
    {
     for(int f=0;f<=40;f++)
     {
      clip.SampleAnimation(root,clip.length*f/40);
      Assert.That(Vector3.Angle(left,Direction("Left")),Is.LessThan(6),clip.name+" must not collapse the left collarbone relative to idle");
      Assert.That(Vector3.Angle(right,Direction("Right")),Is.LessThan(6),clip.name+" must not collapse the right collarbone relative to idle");
     }
     clip.SampleAnimation(root,0);var rotations=bones.ToDictionary(p=>p.Key,p=>p.Value.localRotation);var hip=bones["Hips"].localPosition;
     clip.SampleAnimation(root,clip.length);
     Assert.That(Vector3.Distance(hip,bones["Hips"].localPosition),Is.LessThan(.0005f),clip.name+" pelvis loop seam");
     foreach(var b in bones)Assert.That(Quaternion.Angle(rotations[b.Key],b.Value.localRotation),Is.LessThan(.15f),clip.name+" loop seam at "+b.Key);
    }
   }
   finally{EditorSceneManager.ClosePreviewScene(scene);}
  }
 }
}
