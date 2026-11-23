#!/usr/bin/env python3
"""Torr's benches on the real Steady Hands fixtures and tools (23 Nov 2026). Offline and idempotent; run after apply.py.

  python3 art/armour_crafting_20261122/phase3/art/fix/sh_real.py [--root REPO_OR_COPY] [--check]

Why they were greybox: phase 3 step 2 built Torr's benches as a first greybox pass and copied the Steady Hands stand-in
layout for `fixtures` and `tools` (make_data.py: "reuses the Steady Hands fixtures and tools families as they are").
Nothing was missing from the real families: every tool the vest jobs ask for (tool:drill, file, mallet, pick, pliers,
punch, scribe, snips) and every fixture they touch (bin, vise, vise_jaw, vise_screw, workmat, partsmat, worksurface)
exists as a real Steady Hands part. What kept them greybox was only the source line in VestBenchPass, plus the vest-only
places on the two mats, which had no `real` variant.

1. data/layout.json (both jobs): every place on fixtures.workmat or fixtures.partsmat without a `real` variant gets one,
   in the Steady Hands form ({"when": "fixtures", "pos", "rest_on": true}).
   - The real mats stand where the stand-ins stood (same x, z; identity rotation; measured from the GLB), but their
     origin is the underside, not the top. So the place keeps x and z and sits on the real top (workmat 7.5 mm,
     partsmat 3 mm, read from fixtures.glb).
   - Parts are set down on it, not hung by their origin. A place stacked on another (stock_c on stock_b) keeps its
     height above the first.
   - Not mirrored: the Steady Hands places mirror x to fit the pistol outlines printed on Brann's mat, which the vest
     does not use.
2. VestBenchPass20261122 (both copies):
   - fixtures and tools come from the Steady Hands models wherever art/steady_hands_bench_20261120/data/sources.json
     calls them real (what Brann's bench uses). The kit builder fills only the ids the models lack; today that is
     fixtures.schematic_r0..r7, the stage-row strips, which are stand-ins on Brann's bench too. `prefabs` refuses any
     other stand-in.
   - DressArt puts those families on the Steady Hands integration's own Bench Surface materials
     (Art/Bench/<Family>/Materials, made by SteadyHandsBenchInstall20261120 `materials`), with the lamp variant for the
     bench's lamps. The as-found (wipe) variants are not used: no BenchLook feeds masks on Torr's benches.
3. data/layout.json (both jobs): every Steady Hands fixture the two jobs never use goes home "gone" (the coordinator's
   decision, 23 Nov 05:10): the press, moulds and rack, tester, cure lamp, cradle, dish, pad, holster, jar, tray, and the
   test board with Brann's pistol schematic card and its eight stage rows. Kept: the bin, the vise with its base and every
   vise_* part, both mats and the work surface.
   - "gone" is AssemblyBench.Put: the part's GameObject is switched off by ResetAsFound, and its places with it. The
     place search skips inactive markers (AssemblyBench.cs:352), so the dish's 12 `*` slots cannot catch a dropped part.
   - The camera shots are framed by the kit builder at build time, with every part present, so the mat, parts and tray
     shots that frame the pad, dish and tray stand exactly where they stood.
   - The device lamps in the layout (tester_lamp, press_vents, lamp_head) go with their devices. SetLamp on a part that is
     switched off only sets a property block. The bench's work light is a scene light, not a fixture.
   - Refuses if any of them is named by steps.json (part, target, drive, tool, effects, requires) or owns a place, mark or
     home that a vest, armourfix or tools part uses.
4. Tests/Editor/ArmourBenchSteadyHandsTests.cs: on both Torr's prefabs, every kept fixture and every tool is a real model
   on Bench Surface, every removed fixture (the eight stand-in rows included) goes home "gone", and nothing else is a
   stand-in.
Stops before writing anything if an anchor is not found exactly once. apply.py's own anchors and markers are left
intact, so `apply.py --check` stays clean.
"""
import argparse
import json
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
A = 'unity/AthenHill/Assets/AthenHill/'
LAYOUT = 'art/armour_crafting_20261122/phase3/data/layout.json'
FIXTURES_GLB = A + 'Art/Bench/Fixtures/fixtures.glb'
PASSES = [A + 'Editor/VestBenchPass20261122.cs', 'art/armour_crafting_20261122/phase3/unity/VestBenchPass20261122.cs.txt']
MATS = ('fixtures.workmat', 'fixtures.partsmat')
STAND_INS = ['fixtures.schematic_r%d' % i for i in range(8)]
STEPS = 'art/armour_crafting_20261122/phase3/data/steps.json'
REAL_FIXTURES = A + 'Art/Bench/Fixtures/fixtures.parts.json'
KEEP = {'fixtures.bin', 'fixtures.workmat', 'fixtures.partsmat', 'fixtures.worksurface', 'fixtures.vise_base'}   # + vise, vise_*
# Tools no vest step uses that rest where the vest lies: Brann's soldering third hand stands over the work mat's back
# right corner, under the laid-open vest, the back plate and stock B (06:02 run, tool_clearance). Every other tool stays.
GONE_TOOLS = ['tools.thirdhand']
# Entry places that lay vest parts on the real tools (06:02: the bot took vest.backing_back for the snips): moved to the
# bench's free back corners, clear of every tool, fixture and armourfix part (tool_clearance and fixture_clearance check it).
ENTRY_MOVES = {
    'place.entry.stock_a': (-0.64, 0.04), 'place.entry.stock_b': (-0.64, 0.04), 'place.entry.stock_c': (-0.64, 0.04),
    'place.entry.backing_front': (-0.40, -0.20), 'place.entry.backing_back': (-0.40, -0.20),
    'place.entry.webbing_l': (0.52, -0.28), 'place.entry.webbing_r': (0.56, -0.28),
    'place.entry.buckle_l': (0.64, -0.33), 'place.entry.buckle_r': (0.68, -0.33),
}

PASS = [
    ('//  selftest  AssemblyBot plays each job in Edit Mode',
     '//            (phase3/art/fix/sh_real.py) fixtures and tools are the real Steady Hands models where its sources.json says so,\n'
     '//            on its own Bench Surface materials; only the ids they lack (the schematic rows) stay stand-ins.\n'
     '//  selftest  AssemblyBot plays each job in Edit Mode',
     '(phase3/art/fix/sh_real.py) fixtures and tools'),
    ('   // the Blender families (phase3/art)\n',
     '   // the Blender families (phase3/art)\n'
     '            foreach (var f in SteadyHandsFamilies) spec.sources[f] = SteadyHandsSource(f);   // Brann\'s models (phase3/art/fix/sh_real.py)\n',
     'spec.sources[f] = SteadyHandsSource(f);'),
    ('        /// After the kit builder: every renderer of a real family on its Bench Surface material',
     '        /// The Steady Hands families Torr\'s benches share with Brann\'s, and the stand-ins their models lack (the stage-row\n'
     '        /// strips of the schematic board, stand-ins on Brann\'s bench too). Anything else left greybox is refused.\n'
     '        public static readonly string[] SteadyHandsFamilies = { "fixtures", "tools" };\n'
     '        public static readonly string[] AllowedStandIns = { "fixtures.schematic_r0", "fixtures.schematic_r1", "fixtures.schematic_r2", "fixtures.schematic_r3",\n'
     '            "fixtures.schematic_r4", "fixtures.schematic_r5", "fixtures.schematic_r6", "fixtures.schematic_r7" };\n'
     '        static readonly string[] DressFamilies = { "vest", "armourfix", "fixtures", "tools" };\n'
     '        /// Brann\'s bench\'s choice for a family (art/steady_hands_bench_20261120/data/sources.json): its GLB when "real" and\n'
     '        /// present, else the stand-ins.\n'
     '        static string SteadyHandsSource(string family)\n'
     '        {\n'
     '            var path = Path.Combine(Repo, "art/steady_hands_bench_20261120/data/sources.json");\n'
     '            var said = File.Exists(path) ? (string)JObject.Parse(File.ReadAllText(path))[family] : null;\n'
     '            return said == "real" && File.Exists(ArtGlb(family)) ? ArtGlb(family) : "greybox";\n'
     '        }\n\n'
     '        /// After the kit builder: every renderer of a real family on its Bench Surface material',
     'static string SteadyHandsSource(string family)'),
    ('            int swapped = 0, drawn = 0; var missing = new SortedSet<string>();\n',
     '            int swapped = 0, drawn = 0; var missing = new SortedSet<string>();\n'
     '            var lampParts = new HashSet<string>((bench.GetComponent<AssemblyBench>()?.lamps ?? new AssemblyBench.Lamp[0]).Where(l => l != null).Select(l => l.part));\n'
     '            var standIns = AssemblyKitBuilder.LastReport.standIns.SelectMany(kv => kv.Value).Where(x => !x.StartsWith("param ")).ToList();\n'
     '            var unexpected = standIns.Where(x => Array.IndexOf(AllowedStandIns, x) < 0 && Array.IndexOf(ArtFamilies, x.Substring(0, Math.Max(0, x.IndexOf(\'.\')))) < 0).ToList();\n'
     '            if (unexpected.Count > 0) throw new Exception("stand-ins where a real model was expected: " + string.Join(", ", unexpected));\n',
     'var lampParts = new HashSet<string>('),
    ('if (Array.IndexOf(ArtFamilies, family) < 0) continue;', 'if (Array.IndexOf(DressFamilies, family) < 0) continue;',
     'if (Array.IndexOf(DressFamilies, family) < 0) continue;'),
    ('                    var to = AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name));\n',
     '                    // a bench lamp on the integration\'s lamp variant (no emission of its own; the bench\'s tint lights it), as BenchLook does on Brann\'s\n'
     '                    var to = (lampParts.Contains(part.id) ? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name + "__lamp")) : null)\n'
     '                        ?? AssetDatabase.LoadAssetAtPath<Material>(SurfacePath(family, mats[i].name));\n',
     'lampParts.Contains(part.id) ? AssetDatabase'),
    ('            return new JObject { ["renderers"] = drawn, ["swapped"] = swapped, ["crackShown"] = show };',
     '            return new JObject { ["renderers"] = drawn, ["swapped"] = swapped, ["crackShown"] = show, ["standIns"] = new JArray(standIns) };',
     '["standIns"] = new JArray(standIns) };'),
]

TEST = '''using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Armour phase 3 (art/armour_crafting_20261122/phase3/art/fix/sh_real.py): Torr's benches use the real Steady Hands
 /// fixtures and tools, as Brann's does; the fixtures the vest jobs never use go home "gone" (the stand-in schematic rows
 /// with them) and so does Brann's soldering third hand, which stood under the vest on the mat; nothing on Torr's benches is a
 /// stand-in.
 public class ArmourBenchSteadyHandsTests
 {
  const string Dir="Assets/AthenHill/Data/Assembly/";
  const string Surface="Athen Hill/Bench Surface";
  static readonly string[] Kept={"fixtures.bin","fixtures.workmat","fixtures.partsmat","fixtures.worksurface","fixtures.vise_base"};
  static bool Keep(string id)=>Kept.Contains(id)||id=="fixtures.vise"||id.StartsWith("fixtures.vise_")||id.StartsWith("tools.")&&id!="tools.thirdhand";   // the third hand stood under the vest on the mat (06:02)
  static HashSet<string> RealIds(string family)
  {
   string path="Assets/AthenHill/Art/Bench/"+char.ToUpperInvariant(family[0])+family.Substring(1)+"/"+family+".parts.json";
   Assert.That(File.Exists(path),Is.True,path);
   return new HashSet<string>(((JArray)JObject.Parse(File.ReadAllText(path))["parts"]).Select(e=>(string)e["id"]));
  }

  [Test] public void TorrsBenchesKeepTheRealFixturesTheJobsUseAndSendTheRestHome()
  {
   var real=new HashSet<string>(RealIds("fixtures").Concat(RealIds("tools")));
   foreach(var name in new[]{"VestBenchStandIns","VestServiceBenchStandIns"})
   {
    var root=AssetDatabase.LoadAssetAtPath<GameObject>(Dir+name+".prefab");Assert.That(root,Is.Not.Null,name);
    var parts=root.GetComponentsInChildren<AssemblyPart>(true).Where(p=>p.id.StartsWith("fixtures.")||p.id.StartsWith("tools.")).ToArray();
    Assert.That(parts.Select(p=>p.id),Is.SupersetOf(real),name+": every real Steady Hands part is built");
    Assert.That(parts.Select(p=>p.id),Does.Contain("fixtures.vise").And.Contain("fixtures.bin").And.Contain("fixtures.workmat").And.Contain("fixtures.partsmat"),name);
    foreach(var p in parts)
    {
     if(!Keep(p.id)){Assert.That(p.homePlace,Is.EqualTo("gone"),$"{name}: {p.id} is not used by the vest jobs and should go home \\"gone\\"");continue;}
     Assert.That(real.Contains(p.id),Is.True,$"{name}: {p.id} stays on the bench but is a stand-in");
     Assert.That(p.homePlace,Is.Not.EqualTo("gone"),$"{name}: {p.id} is used by the vest jobs");
     foreach(var r in p.renderers)foreach(var m in r.sharedMaterials)
      Assert.That(m&&m.shader.name==Surface,Is.True,$"{name}: {p.id} renderer {r.name} is on {(m?m.shader.name:"no material")}, not the real model's surface");
    }
   }
  }
 }
}
'''


def mat_tops(root):
    """The real mats' top faces (Unity local y of the mesh max), read from fixtures.glb's accessors."""
    b = (root / FIXTURES_GLB).read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    js = json.loads(b[20:20 + n])
    out = {}
    for node in js['nodes']:
        pid = (node.get('name') or '').replace('fixtures_', 'fixtures.', 1)
        if pid in MATS and 'mesh' in node:
            if node.get('rotation', [0, 0, 0, 1]) != [0, 0, 0, 1] and node.get('rotation') is not None:
                sys.exit('%s is rotated in the model: work its places out by hand' % pid)
            out[pid] = max(js['accessors'][p['attributes']['POSITION']]['max'][1] for p in js['meshes'][node['mesh']]['primitives'])
    if set(out) != set(MATS):
        sys.exit('fixtures.glb lacks %s' % (set(MATS) - set(out)))
    return out


def gone_set(root):
    real = [p['id'] for p in json.loads((root / REAL_FIXTURES).read_text())['parts']]
    keep = lambda i: i in KEEP or i == 'fixtures.vise' or i.startswith('fixtures.vise_')
    return sorted([i for i in real + STAND_INS if not keep(i)] + GONE_TOOLS)


def check_unused(root, L, gone):
    """Nothing the jobs do may name a fixture that goes."""
    import re
    bad = []
    steps = json.loads((root / STEPS).read_text())
    for job in steps:
        for st in job['stages']:
            for sp in st['steps']:
                for a in sp['actions']:
                    text = json.dumps(a)
                    bad += ['%s %s.%s names %s' % (job['id'], sp['id'], a.get('id') or a.get('name') or a.get('verb'), g) for g in gone if re.search(re.escape(g) + r'\b', text)]
                bad += ['%s %s requires/effects name %s' % (job['id'], sp['id'], g) for g in gone
                        if re.search(re.escape(g) + r'\b', json.dumps({k: v for k, v in sp.items() if k != 'actions'}))]
    for job, lay in L.items():
        owner = {}
        for p in lay['places']:
            o = p.get('on') or (p.get('mark') or '').split('/')[0]
            owner[p['id']] = o
            ours = [x for x in p.get('accepts', []) if x.startswith(('vest.', 'armourfix.', 'tools.'))]
            if o in gone and ours:
                bad.append('%s: place %s on %s takes %s' % (job, p['id'], o, ours))
        for part, place in lay['home'].items():
            if place != 'gone' and owner.get(place) in gone:
                bad.append('%s: %s goes home to %s on %s' % (job, part, place, owner.get(place)))
        for k in ('grabs', 'tips', 'parents', 'params'):
            for g in gone:
                if re.search(re.escape(g) + r'\b', json.dumps(lay.get(k))):
                    bad.append('%s: layout %s names %s' % (job, k, g))
    if bad:
        sys.exit('fixtures to send home "gone" are still used:\n  ' + '\n  '.join(bad))


TOOL_CLEAR = 0.03       # metres between a part lying at a place and any tool lying at rest, seen from above
TOOLS_GLB = A + 'Art/Bench/Tools/tools.glb'
TOOLS_PARTS = A + 'Art/Bench/Tools/tools.parts.json'
ARMOURFIX_GLB = A + 'Art/Bench/Armourfix/armourfix.glb'
GREY_PARTS = 'art/armour_crafting_20261122/phase3/data/%s.parts.json'


def _glb_nodes(path):
    """Node name -> (Unity world position, quaternion, bounds lo/hi in Unity world) of a GLB, read as glTFast imports it."""
    sys.path.insert(0, str(HERE.parent))
    import validate as V
    js = V.read_glb(str(path)); nodes = js['nodes']
    par = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    W = {}

    def w(i):
        if i not in W:
            L = V.unity_local(nodes[i]); W[i] = w(par[i]) @ L if i in par else L
        return W[i]
    out = {}
    for i, n in enumerate(nodes):
        P = w(i); box = None
        if 'mesh' in n:
            lo, hi = [1e9] * 3, [-1e9] * 3
            for prim in js['meshes'][n['mesh']]['primitives']:
                a = js['accessors'][prim['attributes']['POSITION']]; mn, mx = a['min'], a['max']
                mn, mx = (-mx[0], mn[1], mn[2]), (-mn[0], mx[1], mx[2])
                for cx in (mn[0], mx[0]):
                    for cy in (mn[1], mx[1]):
                        for cz in (mn[2], mx[2]):
                            q = V.qrot(P.q, (cx, cy, cz)); q = [P.t[k] + q[k] for k in range(3)]
                            lo = [min(lo[k], q[k]) for k in range(3)]; hi = [max(hi[k], q[k]) for k in range(3)]
            box = (lo, hi)
        out[n.get('name')] = (P, box)
    return out


def tool_rests(root, lay):
    """Where every tool lies before the job starts, bench space, as x/z boxes: loose tools at their own rest pose (their
    homes are place.rest.* = rest_of), the roll's tools in the roll at the roll's entry place (real variant)."""
    tl = _glb_nodes(root / TOOLS_GLB)
    tp = {p['id']: p for p in json.loads((root / TOOLS_PARTS).read_text())['parts']}
    fam = lay['families']['tools'].get('real', lay['families']['tools'])['pos']
    entry = next(p for p in lay['places'] if p['id'] == 'place.entry.roll')
    epos = (entry.get('real') or entry)['pos']
    roll = tl['tools_roll'][0].t
    off = (epos[0] - (roll[0] + fam[0]), epos[2] - (roll[2] + fam[2]))

    def in_roll(pid):
        while pid:
            if pid == 'tools.roll':
                return True
            pid = tp[pid].get('parent')
        return False
    out = []
    for pid in tp:
        if pid == 'tools.roll' or lay['home'].get(pid) == 'gone':
            continue          # the canvas: its as-exported bounds are the rolled-up skin, not where it lies open; gone tools are not there
        box = tl[pid.replace('.', '_')][1]
        if not box:
            continue
        dx, dz = off if in_roll(pid) else (0.0, 0.0)
        out.append((pid, box[0][0] + fam[0] + dx, box[1][0] + fam[0] + dx, box[0][2] + fam[2] + dz, box[1][2] + fam[2] + dz))
    return out


def resting_places(root, lay):
    """Every place a vest or armourfix part lies on the bench top before it is worked on, with the part's footprint (x/z
    box, bench space): places in bench space, and places on fixtures (real poses) or armourfix fixtures. Places on vest
    parts move with them and are skipped; so are upright seats (vise, quench dip, the stand), which no tool lies under."""
    fx = _glb_nodes(root / FIXTURES_GLB); af = _glb_nodes(root / ARMOURFIX_GLB)
    ffam = lay['families']['fixtures'].get('real', lay['families']['fixtures'])['pos']
    size = {}
    for fam in ('vest', 'armourfix'):
        for e in json.loads((root / (GREY_PARTS % fam)).read_text())['parts']:
            xs, zs = [], []
            for sh in e['grey']['shapes']:
                if 'box' in sh:
                    c, h = sh['box'][:3], [v / 2 for v in sh['box'][3:6]]
                else:
                    cx, cy, cz, r, ln, ax = sh['cyl']; c = (cx, cy, cz); h = {'x': (ln / 2, r, r), 'y': (r, ln / 2, r), 'z': (r, r, ln / 2)}[ax]
                xs += [c[0] - h[0], c[0] + h[0]]; zs += [c[2] - h[2], c[2] + h[2]]
            size[e['id']] = (min(xs), max(xs), min(zs), max(zs))
    out = []
    for p in lay['places']:
        ours = [a for a in p.get('accepts', []) if a in size]
        if not ours or p.get('mark') or p.get('rest_of'):
            continue
        rot = p.get('rot', [0, 0, 0])
        if abs(rot[0]) > 1 or abs(rot[2]) > 1:
            continue
        on = p.get('on') or ''
        pos = list((p.get('real') or {}).get('pos', p['pos'])) if on in MATS else list(p['pos'])
        if on.startswith('fixtures.'):
            P = fx[on.replace('.', '_')][0]; base = (P.t[0] + ffam[0], P.t[2] + ffam[2])
        elif on.startswith('armourfix.'):
            P = af[on.replace('.', '_')][0]; base = (P.t[0], P.t[2])
        elif on:
            continue
        else:
            base = (0.0, 0.0)
        yaw = math.radians(rot[1])
        for a in ours:
            x0, x1, z0, z1 = size[a]
            cs = [(x * math.cos(yaw) + z * math.sin(yaw), -x * math.sin(yaw) + z * math.cos(yaw)) for x in (x0, x1) for z in (z0, z1)]
            out.append((p['id'], a, base[0] + pos[0] + min(c[0] for c in cs), base[0] + pos[0] + max(c[0] for c in cs),
                        base[1] + pos[2] + min(c[1] for c in cs), base[1] + pos[2] + max(c[1] for c in cs)))
    return out


def tool_clearance(root, L):
    """Fails when a vest or armourfix part lying at its place would be within TOOL_CLEAR of a tool at rest: the click meant
    for the tool lands on the part (06:02 run: the bot took vest.backing_back instead of the real snips)."""
    bad = []
    for job, lay in L.items():
        tools = tool_rests(root, lay)
        for pid, part, x0, x1, z0, z1 in resting_places(root, lay):
            for tid, tx0, tx1, tz0, tz1 in tools:
                gap = math.hypot(max(tx0 - x1, 0, x0 - tx1), max(tz0 - z1, 0, z0 - tz1))
                if gap < TOOL_CLEAR:
                    bad.append('%s: %s at %s is %.0f mm from %s (x %.2f..%.2f, z %.2f..%.2f)' % (job, part, pid, gap * 1000, tid, tx0, tx1, tz0, tz1))
    return bad

def fixture_clearance(root, L, gone):
    """A part lying at an entry place (bench space) may not lie on a fixture or an armourfix part (mats and the work
    surface excepted: things lie on them)."""
    fx = _glb_nodes(root / FIXTURES_GLB); af = _glb_nodes(root / ARMOURFIX_GLB)
    bad = []
    for job, lay in L.items():
        ffam = lay['families']['fixtures'].get('real', lay['families']['fixtures'])['pos']
        boxes = []
        for name, (P, box) in list(fx.items()) + list(af.items()):
            if not box or not name or '__' in name or not name.startswith(('fixtures_', 'armourfix_')):
                continue
            pid = name.replace('_', '.', 1)
            if pid in gone or pid in MATS or pid == 'fixtures.worksurface':
                continue
            off = ffam if pid.startswith('fixtures.') else (0, 0, 0)
            boxes.append((pid, box[0][0] + off[0], box[1][0] + off[0], box[0][2] + off[2], box[1][2] + off[2]))
        for pid, part, x0, x1, z0, z1 in resting_places(root, lay):
            if not pid.startswith('place.entry.'):
                continue
            for fid, fx0, fx1, fz0, fz1 in boxes:
                gap = math.hypot(max(fx0 - x1, 0, x0 - fx1), max(fz0 - z1, 0, z0 - fz1))
                if gap < 0.01:
                    bad.append('%s: %s at %s lies on %s' % (job, part, pid, fid))
    return bad


def layout(root):
    path = root / LAYOUT
    text = path.read_text()
    L = json.loads(text)
    tops = mat_tops(root)
    gone = gone_set(root)
    check_unused(root, L, gone)
    added = []
    for job, lay in L.items():
        for g in gone:
            if lay['home'].get(g) != 'gone':
                lay['home'][g] = 'gone'
                added.append('%s/home %s' % (job, g))
        for p in lay['places']:
            if p['id'] in ENTRY_MOVES:
                x, z = ENTRY_MOVES[p['id']]
                if [p['pos'][0], p['pos'][2]] != [x, z]:
                    p['pos'] = [x, p['pos'][1], z]
                    p['note'] = 'sh_real.py: moved clear of the real tools (06:02 run)'
                    added.append('%s/%s moved' % (job, p['id']))
    for job, lay in L.items():
        for p in lay['places']:
            if p.get('on') in MATS and 'real' not in p and not p.get('mark') and not p.get('rest_of'):
                x, y, z = p['pos']
                lift = max(0.0, y - 0.0045)          # stacked on something already lying there (stock_c on stock_b)
                p['real'] = {'when': 'fixtures', 'pos': [x, round(tops[p['on']] + lift, 5), z], 'rest_on': True,
                             'note': 'sh_real.py: the stand-in place on the real mat (same x, z; on its top)'}
                added.append('%s/%s' % (job, p['id']))
    bad = tool_clearance(root, L) + fixture_clearance(root, L, gone)
    if bad:
        sys.exit('parts would lie on tools or fixtures (clearance %d mm from tools):\n  ' % (TOOL_CLEAR * 1000) + '\n  '.join(bad))
    new = json.dumps(L, indent=1) + '\n' if added else text
    return new, added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[4])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out = {}
    text, added = layout(args.root)
    if added:
        out[LAYOUT] = text
    for rel in PASSES:
        first = (args.root / rel).read_text()
        if 'static JObject DressArt(GameObject bench' not in first:
            sys.exit('%s: run apply.py first' % rel)
        t = first
        for old, new, done in PASS:
            if t.count(done) == 1:
                continue
            if t.count(old) != 1:
                sys.exit('%s: expected text not found once: %r' % (rel, old[:90]))
            t = t.replace(old, new)
        if t != first:
            out[rel] = t
    rel = A + 'Tests/Editor/ArmourBenchSteadyHandsTests.cs'
    p = args.root / rel
    if not p.exists() or p.read_text() != TEST:
        out[rel] = TEST
    for rel in out:
        print(('would change ' if args.check else 'changed ') + rel + (' (%d edits: real variants on the mats, homes "gone")' % len(added) if rel == LAYOUT else ''))
    if args.check:
        sys.exit(1 if out else 0)
    for rel, text in out.items():
        (args.root / rel).write_text(text)
    print('%d file(s) changed' % len(out))


if __name__ == '__main__':
    main()
