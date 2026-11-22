#!/usr/bin/env python3
"""The non-scene half of opening Repairs (phase 1).

  python3 art/armour_crafting_20261122/repairs/apply.py [--root REPO_OR_COPY] [--check] [--code-only]

 code   NpcAgent.talkNeedsSight (off for everyone; the install pass sets it on Torr) and its use in
        GameSession.Nearest, so Torr can't be talked to through the back wall. Tests.
 rest   Torr's one choice label that assumed the terminal court, and the QA routes and positions (INSTALL.md).

Idempotent; stops before writing anything if a file is not in a state it knows.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
Q = 'unity/tools/'

CODE = {
    A + 'Scripts/NpcAgent.cs': [(
        ' public bool talking;\n',
        ' [Tooltip("E only reaches this colonist with a clear line between the heads (Torr, whose back is to the yard wall at Repairs). Off: talk range alone.")]\n'
        ' public bool talkNeedsSight;\n'
        ' static readonly RaycastHit[] sight=new RaycastHit[16];\n'
        ' /// The player standing at feet may open this colonist\'s dialogue (range is checked by the caller).\n'
        ' public bool CanBeTalkedTo(Vector3 feet,Transform player,int mask)\n'
        ' {\n'
        '  if(!talkNeedsSight)return true;\n'
        '  var from=feet+Vector3.up*1.6f;var d=transform.position+Vector3.up*1.55f-from;float length=d.magnitude;\n'
        '  if(length<.05f)return true;\n'
        '  int n=Physics.RaycastNonAlloc(from,d/length,sight,length,mask,QueryTriggerInteraction.Ignore);\n'
        '  for(int i=0;i<n;i++)\n'
        '  {\n'
        '   var t=sight[i].collider.transform;\n'
        '   if(player&&t.IsChildOf(player)||t.IsChildOf(transform))continue;\n'
        '   return false;\n'
        '  }\n'
        '  return true;\n'
        ' }\n'
        ' public bool talking;\n')],
    A + 'Scripts/GameSession.cs': [(
        'public NpcAgent Nearest=>npcs.Where(n=>n&&Vector3.Distance(n.transform.position,player.transform.position)<=interactionRange).OrderBy(',
        'public int TalkSightMask=>follow?follow.worldMask.value:~(1<<8);\n'
        '  public NpcAgent Nearest=>npcs.Where(n=>n&&Vector3.Distance(n.transform.position,player.transform.position)<=interactionRange&&n.CanBeTalkedTo(player.transform.position,player.transform,TalkSightMask)).OrderBy(')],
}

TEST = '''using NUnit.Framework;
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
'''

BAY_ROUTE = ("[('avenue_west_stair', (12, 0, 0)), ('avenue_mid_north', (12.6, 0, 4)), ('repairs_lane', (12.8, 0, 7.65)),\n"
             "             ('repairs_step', (15.2, .5, 7.65)), ('repairs_bay', (19.2, .5, 7.65)), ('torr_approach', (22.45, .5, 8.4))]")
OLD_ROUTE = "[('avenue_west_stair', (12, 0, 0)), ('avenue_mid_south', (12.6, 0, -6.5)), ('torr_approach', (10.6, 0, -10.6))]"

REST = {
    A + 'Data/npc_torr.asset': [(
        '      label: What is this slab used for?\n', '      label: What is the slab in the court for?\n')],
    Q + 'city_loop_check.py': [("('mission_slab','npc_torr')", "('armoury_bench','npc_torr')")],
    Q + 'check_hall_district_city_loop.py': [
        ("    'torr': " + OLD_ROUTE, "    'torr': " + BAY_ROUTE),
        ("    'field_supply_porch': [('field_supply_step', (13.1, 0, -9.0)),",
         "    'field_supply_porch': [('repairs_bay_out', (19.2, .5, 7.65)), ('repairs_off', (12.8, 0, 7.65)), ('avenue_cross', (12.6, 0, 0)),\n"
         "                           ('field_supply_step', (13.1, 0, -9.0)),")],
    Q + 'check_north_avenue_native.py': [
        ("    'torr': " + OLD_ROUTE, "    'torr': " + BAY_ROUTE),
        ("    'linn': [('avenue_west_stair_2', (12, 0, 0)),",
         "    'linn': [('repairs_bay_out', (19.2, .5, 7.65)), ('repairs_off', (12.8, 0, 7.65)), ('avenue_west_stair_2', (12, 0, 0)),")],
    Q + 'check_npc_voices.py': [("('mission_slab', 'npc_torr', 'greeting')", "('armoury_bench', 'npc_torr', 'greeting')")],
    Q + 'check_character_feel.py': [("'Torr': (9.0, 0.3, -12.0, 'mission_slab')", "'Torr': (24.25, .5, 8.4, 'armoury_bench')")],
    Q + 'check_showcase_npc_life.py': [
        ('(41.7, -1.5), (8.0, 15.8), (9.0, -12.0), (20.45, -11.7)', '(41.7, -1.5), (8.0, 15.8), (24.25, 8.4), (20.45, -11.7)'),
        ("    qa.goto('mission_slab'); time.sleep(1.0)\n    back_off(TORR, 4.0)",
         "    qa.goto('armoury_bench'); time.sleep(1.0)\n    back_off(TORR, 4.0)")],
    Q + 'check_showcase_camera.py': [("('Torr', 'mission_slab', (9.0, -12.0))", "('Torr', 'armoury_bench', (24.25, 8.4))")],
    Q + 'capture_character_arms_native.py': [("('Torr', 'mission_slab', (9.0, -12.0))", "('Torr', 'armoury_bench', (24.25, 8.4))")],
    Q + 'devui/npc_roster.json': [(
        '"name": "Torr", "area": "Ward / Terminal court"', '"name": "Torr", "area": "Ward / Repairs"')],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--code-only', action='store_true')
    args = ap.parse_args()
    edits = dict(CODE) if args.code_only else {**CODE, **REST}
    out, changed = {}, []
    for rel, pairs in edits.items():
        text = first = (args.root / rel).read_bytes().decode()
        for old, new in pairs:
            if text.count(new) == 1:
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:100]))
            text = text.replace(old, new)
        out[rel] = text
        if text != first:
            changed.append(rel)
    rel = A + 'Tests/Editor/TalkSightTests.cs'
    path = args.root / rel
    if not path.exists() or path.read_bytes().decode() != TEST:
        out[rel] = TEST
        changed.append(rel)
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (args.root / rel).write_bytes(out[rel].encode())
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
