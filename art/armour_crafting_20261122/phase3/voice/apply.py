#!/usr/bin/env python3
"""Bind the vest chapter's voice (armour phase 3, 23 Nov 2026). Run after gen_armour_voice.py --generate.

  python3 art/armour_crafting_20261122/phase3/voice/apply.py [--root REPO_OR_COPY] [--check]

1. Torr's two bench tables, Data/Assembly/ArmourBenchAudioTable.asset (the vest job) and ArmourServiceAudioTable.asset (the
   plate repair): the Steady Hands table's sound events and contact matrix unchanged, Brann's lines replaced by Torr's
   (lines.json). His one fault take answers every fault kind of the vest job. The repair table has the fault lines
   only: its stage numbers are not the vest's ("stage.start:1" there is "Fit the new plate").
2. The two vest bench prefabs, and VestBenchPass (both copies) so a rebuilt prefab keeps them, use those tables.
3. FieldOrder.startVoice and proofCrackVoice, played with the start and crack lines; the vest order's four clips.
4. ArmourVoiceTests.
Idempotent; stops before writing anything if an anchor is not found exactly once.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
D = A + 'Data/Assembly/'
BASE = D + 'AssemblyAudioTable.asset'
TABLES = {'ArmourBenchAudioTable': 'vest', 'ArmourServiceAudioTable': 'service'}
STEADY_GUID = '296d9499b87238f0fa959c12d67f1687'
PREFABS = {D + 'VestBenchStandIns.prefab': 'ArmourBenchAudioTable', D + 'VestServiceBenchStandIns.prefab': 'ArmourServiceAudioTable'}
PASS_OLD = 'audio = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(AssemblyBenchInstall20261120.AudioPath),'
PASS_NEW = ('audio = AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(recipeId == "assembly_field_vest" '
            '? "Assets/AthenHill/Data/Assembly/ArmourBenchAudioTable.asset" : "Assets/AthenHill/Data/Assembly/ArmourServiceAudioTable.asset"), '
            '// Torr\'s lines (phase3/voice/apply.py)')
PASSES = [A + 'Editor/VestBenchPass20261122.cs', 'art/armour_crafting_20261122/phase3/unity/VestBenchPass20261122.cs.txt']
META = ('fileFormatVersion: 2\nguid: {guid}\nNativeFormatImporter:\n  externalObjects: {{}}\n  mainObjectFileID: 11400000\n'
        '  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
ORDER_FIELDS = {'startVoice': 'armour_sent', 'testFireVoice': 'proof_start', 'completeVoice': 'proof_pass', 'proofCrackVoice': 'proof_fail'}

CODE = {
    A + 'Scripts/Orders/FieldOrderSet.cs': [(
        '  public AudioClip testFireVoice,testFireTightVoice,testFirePoorVoice,completeVoice;\n',
        '  public AudioClip testFireVoice,testFireTightVoice,testFirePoorVoice,completeVoice;\n'
        '  [Tooltip("Voiced takes of the start line and of the ProveItem crack line (empty = caption only).")]\n'
        '  public AudioClip startVoice,proofCrackVoice;\n')],
    A + 'Scripts/Orders/FieldOrders.cs': [
        ('   session.Radio(line,order.speaker,immediate||order.urgentStart?0:data.nextLineDelay,RadioTag(Array.IndexOf(data.orders,order),"brief"),order.urgentStart);\n',
         '   session.Radio(line,order.speaker,immediate||order.urgentStart?0:data.nextLineDelay,RadioTag(Array.IndexOf(data.orders,order),"brief"),order.urgentStart);\n'
         '   Voice(order.startVoice,immediate||order.urgentStart?0:data.nextLineDelay);\n'),
        ('session.Radio(o.proofCrackLine,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"crack"),true);\n',
         '{session.Radio(o.proofCrackLine,o.speaker,0,RadioTag(Array.IndexOf(data.orders,o),"crack"),true);Voice(o.proofCrackVoice,0);}\n')],
    # step 3 made Torr's armour bench a live station; this test pinned Brann's workbench as the only one (found by the
    # first Edit Mode run after the install, 23 Nov 02:07)
    A + 'Tests/Editor/SalvageShopTests.cs': [(
        '    // only the workbench is a station now; the outpost tool cart stays as dressing\n'
        '    Assert.That(All<CraftingStationMarker>().Where(m=>m.enabled).ToArray(),Is.EqualTo(new[]{station}));\n',
        '    // the workbench and, since armour phase 3, Torr\'s armour bench are the stations; the outpost tool cart stays as dressing\n'
        '    Assert.That(All<CraftingStationMarker>().Where(m=>m.enabled).Select(m=>m.stationId).ToArray(),Is.EquivalentTo(new[]{"station_field_fabricator","station_armour_bench"}));\n')],
}

TEST = '''using System.Linq;
using NUnit.Framework;
using UnityEditor;

namespace AthenHill.Tests
{
 /// Torr speaks at his own benches and Ossa voices the vest order (armour phase 3 voice, phase3/voice/apply.py).
 public class ArmourVoiceTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  static AssemblyAudioTable T(string name)=>AssetDatabase.LoadAssetAtPath<AssemblyAudioTable>(Dir+name+".asset");
  static readonly string[] Faults={FAULTS};

  [Test] public void TorrsBenchesHaveTorrsTablesWithTheBenchSounds()
  {
   var steady=T("AssemblyAudioTable");
   foreach(var (prefab,table) in new[]{("VestBenchStandIns","ArmourBenchAudioTable"),("VestServiceBenchStandIns","ArmourServiceAudioTable")})
   {
    var bench=AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(Dir+prefab+".prefab").GetComponentInChildren<AssemblyBench>(true);
    Assert.That(bench.audioTable,Is.SameAs(T(table)),prefab);
    Assert.That(T(table).events.Select(e=>e.id),Is.EqualTo(steady.events.Select(e=>e.id)),table+" keeps the bench sounds");
    Assert.That(T(table).lines.All(l=>l.speaker=="npc_torr"&&l.clip),table+": every line is Torr's and voiced");
   }
  }
  [Test] public void TheVestJobStagesAndEveryFaultKindHaveALine()
  {
   var t=T("ArmourBenchAudioTable");
   string[] stages={"bench_sort","bench_cut","bench_heat","bench_drill","bench_back","bench_rivet","bench_stitch"};
   for(int i=0;i<stages.Length;i++)Assert.That(t.FindLine("stage.start:"+(i+1))?.id,Is.EqualTo(stages[i]));
   foreach(var k in Faults)Assert.That(t.FindLine("fault.first:"+k)?.id,Is.EqualTo("bench_fault"),k);
   Assert.That(t.FindLine("step.done:v8.shake:Fine")?.id,Is.EqualTo("bench_fine"));
   Assert.That(t.FindLine("step.done:v8.shake:Rough")?.id,Is.EqualTo("bench_rough"));
  }
  [Test] public void TheRepairBenchDoesNotSayTheVestStageLines()
  {
   var t=T("ArmourServiceAudioTable");
   Assert.That(t.FindLine("stage.start:1"),Is.Null);
   Assert.That(t.FindLine("fault.first:proud")?.id,Is.EqualTo("bench_fault"));
  }
  [Test] public void TheVestOrderIsVoiced()
  {
   var o=AssetDatabase.LoadAssetAtPath<FieldOrderSet>("Assets/AthenHill/Data/Crafting/WardFieldOrders.asset").orders.First(x=>x.id=="order_nothing_off_the_shelf");
   Assert.That(o.startVoice&&o.testFireVoice&&o.completeVoice&&o.proofCrackVoice,Is.True);
  }
 }
}
'''


def guid_of(meta_path):
    return re.search(r'^guid: ([0-9a-f]{32})$', meta_path.read_text(), re.M).group(1)


def q(s):
    return "'" + s.replace("'", "''") + "'"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[3])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    R = args.root
    doc = json.loads((HERE / 'lines.json').read_text())
    clips = {}
    for l in doc['lines']:
        meta = R / ('unity/AthenHill/' + l['file'] + '.meta')
        if not meta.exists():
            sys.exit('no take installed for %s (run gen_armour_voice.py --generate)' % l['id'])
        clips[l['id']] = guid_of(meta)
    out = {}

    # 1. tables
    base = (R / BASE).read_text()
    if base.count('\n  lines:\n') != 1 or base.count('\n  contacts:\n') != 1:
        sys.exit('AssemblyAudioTable.asset: lines/contacts not found once')
    head, rest = base.split('\n  lines:\n')
    _, tail = rest.split('\n  contacts:\n')
    bench = [l for l in doc['lines'] if l['speaker'] == 'npc_torr']
    for name, kind in TABLES.items():
        rows = []
        for l in bench:
            for t in l['triggers']:
                if kind == 'service' and not t.startswith('fault.first:'):
                    continue
                rows.append('  - id: %s\n    speaker: npc_torr\n    trigger: %s\n    text: %s\n    clip: {fileID: 8300000, guid: %s, type: 3}'
                            % (l['id'], t, q(l['text']), clips[l['id']]))
        text = (head.replace('  m_Name: AssemblyAudioTable\n', '  m_Name: %s\n' % name) + '\n  lines:\n' + '\n'.join(rows)
                + '\n  contacts:\n' + tail)
        out[D + name + '.asset'] = text
        out[D + name + '.asset.meta'] = META.format(guid=hashlib.md5(('ward-armour-20261123/' + name).encode()).hexdigest())

    # 2. prefabs and the pass
    for rel, name in PREFABS.items():
        text = (R / rel).read_text()
        new = hashlib.md5(('ward-armour-20261123/' + name).encode()).hexdigest()
        old_ref = 'audioTable: {fileID: 11400000, guid: %s, type: 2}' % STEADY_GUID
        new_ref = 'audioTable: {fileID: 11400000, guid: %s, type: 2}' % new
        if text.count(new_ref) != 1:
            if text.count(old_ref) != 1:
                sys.exit('%s: audioTable reference not found once' % rel)
            out[rel] = text.replace(old_ref, new_ref)
    for rel in PASSES:
        text = (R / rel).read_text()
        if text.count(PASS_NEW) != 1:
            if text.count(PASS_OLD) != 1:
                sys.exit('%s: audio line not found once' % rel)
            out[rel] = text.replace(PASS_OLD, PASS_NEW)

    # 3. code and the order
    for rel, pairs in CODE.items():
        text = first = (R / rel).read_text()
        for old, new in pairs:
            if text.count(new) == 1:
                continue
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
            text = text.replace(old, new)
        if text != first:
            out[rel] = text
    rel = A + 'Data/Crafting/WardFieldOrders.asset'
    text = (R / rel).read_text()
    blk_start = text.index('  - id: order_nothing_off_the_shelf\n')
    nxt = text.find('\n  - id: ', blk_start + 5)
    blk = text[blk_start:nxt if nxt > 0 else len(text)]
    new_blk = blk
    for f, lid in ORDER_FIELDS.items():
        ref = '    %s: {fileID: 8300000, guid: %s, type: 3}\n' % (f, clips[lid])
        if ref in new_blk:
            continue
        new_blk = re.sub(r'^    %s: [^\n]*\n' % f, '', new_blk, flags=re.M)
        if new_blk.count('\n    proofCrackLine: ') != 1:
            sys.exit('vest order: proofCrackLine not found once')
        new_blk = re.sub(r'(\n    proofCrackLine: [^\n]*\n)', lambda m: m.group(1) + ref, new_blk, count=1)
    if new_blk != blk:
        out[rel] = text.replace(blk, new_blk)

    # 4. test
    faults = json.loads((HERE / '../data/steps.json').read_text())
    kinds = sorted(set(re.findall(r'"kind": "(\w+)"', json.dumps(faults[0]))))
    vest_kinds = [t.split(':', 1)[1] for l in bench if l['id'] == 'bench_fault' for t in l['triggers']]
    missing = sorted(set(kinds) - set(vest_kinds))
    if missing:
        sys.exit('fault kinds of the vest job without a line: %s' % missing)
    test = TEST.replace('{FAULTS}', '{' + ','.join('"%s"' % k for k in kinds) + '}')
    trel = A + 'Tests/Editor/ArmourVoiceTests.cs'
    if not (R / trel).exists() or (R / trel).read_text() != test:
        out[trel] = test

    changed = [rel for rel, text in out.items() if not (R / rel).exists() or (R / rel).read_text() != text]
    for rel in changed:
        print(('would change ' if args.check else 'changed ') + rel)
    if args.check:
        sys.exit(1 if changed else 0)
    for rel in changed:
        (R / rel).write_text(out[rel])
    print('%d file(s) changed' % len(changed))


if __name__ == '__main__':
    main()
