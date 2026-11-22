using NUnit.Framework;
using UnityEngine;

namespace AthenHill.Tests
{
 /// A colonist who needs sight can't be talked to through a wall; everyone else keeps plain talk range
 /// (armour crafting phase 1: Torr behind the Repairs back wall).
 public class TalkSightTests
 {
  // far from anything a loaded scene holds
  static readonly Vector3 Here=new Vector3(5000,500,5000);
  GameObject colonist,player,block;

  [SetUp] public void SetUp()
  {
   colonist=new GameObject("colonist");colonist.transform.position=Here;colonist.AddComponent<NpcAgent>();
   player=new GameObject("player");player.transform.position=Here+Vector3.forward*1.5f;
   block=new GameObject("block");block.AddComponent<BoxCollider>();
  }
  [TearDown] public void TearDown(){Object.DestroyImmediate(colonist);Object.DestroyImmediate(player);Object.DestroyImmediate(block);}

  bool CanTalk(bool needsSight,float height)
  {
   block.transform.position=Here+new Vector3(0,height/2,.75f);block.transform.localScale=new Vector3(3,height,.4f);
   Physics.SyncTransforms();
   var agent=colonist.GetComponent<NpcAgent>();agent.talkNeedsSight=needsSight;
   return agent.CanBeTalkedTo(player.transform.position,player.transform,~0);
  }

  [Test] public void WallBlocksAColonistWhoNeedsSight()=>Assert.That(CanTalk(true,3f),Is.False);
  [Test] public void BenchDoesNot()=>Assert.That(CanTalk(true,1.1f),Is.True);
  [Test] public void EveryoneElseKeepsPlainTalkRange()=>Assert.That(CanTalk(false,3f),Is.True);
  [Test] public void ThePlayersOwnColliderIsNotInTheWay()
  {
   var own=player.AddComponent<CapsuleCollider>();own.center=Vector3.up*.9f;own.height=1.8f;own.radius=.35f;
   Assert.That(CanTalk(true,1.1f),Is.True);
  }
 }
}
