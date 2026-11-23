#!/usr/bin/env python3
"""Armour crafting phase 2 (draft, 22 Nov 2026): the hands-on bench at any station, item output with quality.

  python3 art/armour_crafting_20261122/phase2/apply.py [--root REPO_OR_COPY] [--check]

Idempotent. Every edit names the text it expects (exactly once) and the text it leaves; anything else stops the run
before a single file is written. Design, risks and the proof that Steady Hands is unchanged: DESIGN.md beside this file.
"""
import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
S = 'unity/AthenHill/Assets/AthenHill/Scripts/'
T = 'unity/AthenHill/Assets/AthenHill/Tests/Editor/'

EDITS = {
    # ------------------------------------------------------------------ 1a. station roles instead of fixture ids
    S + 'Assembly/AssemblyBench.cs': [
        ('        public string stationId = "station_field_fabricator";\n',
         '        public string stationId = "station_field_fabricator";\n'
         '        /// The part ids that play each role on this bench (22 Nov 2026, armour phase 2). The defaults are Brann\'s bench, so\n'
         '        /// a bench saved before this field existed reads exactly as it did; another station names its own.\n'
         '        [Serializable] public class StationRoles\n'
         '        {\n'
         '            [Tooltip("The tool store a tool is taken from (opened like a roll).")] public string toolStore = "tools.roll";\n'
         '            [Tooltip("Parent id prefix shared by the tools in the store.")] public string toolPrefix = "tools.";\n'
         '            [Tooltip("The holder work is clamped in, its swivelling body and its still base.")] public string holder = "fixtures.vise", holderSwivel = "fixtures.vise_swivel", holderBase = "fixtures.vise_base";\n'
         '            [Tooltip("Place prefix of the test board a card is pinned to.")] public string testBoard = "fixtures.board/";\n'
         '            [Tooltip("Param prefix of the schematic sheets (+ \\"_\\" or \\".\\" and the stage id).")] public string schematic = "fixtures.schematic";\n'
         '            [Tooltip("The bench top a part is laid on.")] public string workSurface = "fixtures.worksurface";\n'
         '            [Tooltip("A tool whose tip tells which axis the art uses (+Y art, +Z stand-ins).")] public string axisTool = "tools.screwdriver";\n'
         '        }\n'
         '        public StationRoles roles = new StationRoles();\n'),
        ('var driver = Part("tools.screwdriver"); bool art = false;',
         'var driver = Part(roles.axisTool); bool art = false;'),
    ],
    S + 'Assembly/AssemblySession.cs': [
        ('var m = bench.Param("fixtures.schematic_" + Recipe.stages[i].id); if (!m) m = bench.Param("fixtures.schematic." + Recipe.stages[i].id);',
         'var m = bench.Param(bench.roles.schematic + "_" + Recipe.stages[i].id); if (!m) m = bench.Param(bench.roles.schematic + "." + Recipe.stages[i].id);'),
        ('card.place.StartsWith("fixtures.board/")', 'card.place.StartsWith(bench.roles.testBoard)'),
        ('if (take.parentId == "tools.roll" && take.OnParent)', 'if (take.parentId == bench.roles.toolStore && take.OnParent)'),
        ('tool.gameObject.activeInHierarchy && tool.parentId == "tools.roll" && (tool.OnParent',
         'tool.gameObject.activeInHierarchy && tool.parentId == bench.roles.toolStore && (tool.OnParent'),
        ('p != heldTool && p != heldPart && p.parentId == "tools.roll" && (p.OnParent',
         'p != heldTool && p != heldPart && p.parentId == bench.roles.toolStore && (p.OnParent'),
        # 1c. the test profile: a job may hold its test piece differently from the pistol
        ('            Link = new AssemblyCraftLink(session);\n',
         '            Link = new AssemblyCraftLink(session) { DefaultWeaponId = bench && bench.recipe && bench.recipe.data != null && !string.IsNullOrEmpty(bench.recipe.data.weaponId) ? bench.recipe.data.weaponId : null };\n'),
        ('var pose = AimPose(part, live.transform.position, live.transform.rotation, live.fieldOfView, aimAt, S);',
         'var pose = AimPose(part, live.transform.position, live.transform.rotation, live.fieldOfView, aimAt, S, Recipe);'),
        ('Vector3 aimPoint, AssemblySettings s)\n',
         'Vector3 aimPoint, AssemblySettings s, AssemblyRecipeData job = null)\n'),
        ('float reach = s ? s.aimReach : .42f, low = s ? s.aimLow : .42f;',
         'float reach = job != null && job.testReach > 0 ? job.testReach : s ? s.aimReach : .42f, low = job != null && job.testLow > 0 ? job.testLow : s ? s.aimLow : .42f;'),
        ('right * (across + half * (s ? s.aimSide : .32f));',
         'right * (across + half * (job != null && job.testSide > 0 ? job.testSide : s ? s.aimSide : .32f));'),
    ],
    S + 'Assembly/AssemblyRecipe.cs': [
        ('        public string id = "", craftRecipeId = "", modItemId = "", weaponId = "";\n',
         '        public string id = "", craftRecipeId = "", modItemId = "", weaponId = "";\n'
         '        [Tooltip("Test profile: how far in front of the eye the test piece is held, how far right and how low (0 = the bench settings).")]\n'
         '        public float testReach, testSide, testLow;\n'),
    ],
    S + 'Assembly/AssemblyVerbs.cs': [
        ('p && p.id == "fixtures.vise" && bench.Part("fixtures.vise_swivel") ? bench.Part("fixtures.vise_swivel") : p;',
         'p && p.id == bench.roles.holder && bench.Part(bench.roles.holderSwivel) ? bench.Part(bench.roles.holderSwivel) : p;'),
        ('return bench && p.id == "fixtures.vise" && bench.Part("fixtures.vise_base") ?',
         'return bench && p.id == bench.roles.holder && bench.Part(bench.roles.holderBase) ?'),
    ],
    S + 'Assembly/AssemblySupport.cs': [
        ('var rubber = bench.Part("fixtures.worksurface");', 'var rubber = bench.Part(bench.roles.workSurface);'),
        ('static bool IsSurface(AssemblyPart p) => p.IsFixture && !(p.parentId ?? "").StartsWith("tools.") || p.id == "tools.roll";',
         'bool IsSurface(AssemblyPart p) => p.IsFixture && !(p.parentId ?? "").StartsWith(bench.roles.toolPrefix) || p.id == bench.roles.toolStore;'),
        ('!p.IsFixture && p.id != "tools.roll" &&', '!p.IsFixture && p.id != bench.roles.toolStore &&'),
    ],
    S + 'Assembly/AssemblyViseSwivel.cs': [
        ('        const string BodyId = "fixtures.vise";\n', ''),
        ('        readonly AssemblyPart body;\n', '        readonly AssemblyPart body;\n        readonly string bodyId;\n'),
        ('            body = AssemblyVerb.SwivelOf(bench, bench.Part(BodyId));',
         '            bodyId = bench.roles.holder;\n            body = AssemblyVerb.SwivelOf(bench, bench.Part(bodyId));'),
        ('p.id.StartsWith(BodyId)', 'p.id.StartsWith(bodyId)'),
    ],
    # ------------------------------------------------------------------ 1b. no pistol written into the link
    S + 'Assembly/AssemblyCraftLink.cs': [
        ('        public CraftingSession Craft => craft;\n',
         '        public CraftingSession Craft => craft;\n'
         '        /// The weapon a detached job (QA, tests) works on, from the job\'s own data; null for a job that makes an item.\n'
         '        public string DefaultWeaponId { get; set; }\n'),
        ('weaponId = "weapon_scrap_pistol", inputs = new ItemStack[0]', 'weaponId = DefaultWeaponId, inputs = new ItemStack[0]'),
        ('string weapon = ticket != null && !string.IsNullOrEmpty(ticket.weaponId) ? ticket.weaponId : "weapon_scrap_pistol";\n'
         '            if (!Detached && craft && craft.Model != null)',
         'string weapon = ticket != null && !string.IsNullOrEmpty(ticket.weaponId) ? ticket.weaponId : DefaultWeaponId;\n'
         '            if (!Detached && weapon != null && craft && craft.Model != null)'),
    ],
    # ------------------------------------------------------------------ 2. a job may make an item, not a weapon mod
    S + 'Crafting/CraftingModel.Assembly.cs': [
        ('   weaponId=BenchWeaponFor(recipeId);\n   if(weaponId==null){reason="missing_weapon";return false;}\n',
         '   weaponId=BenchWeaponFor(recipeId);\n'
         '   // 22 Nov 2026 (armour phase 2): a job whose output fits no weapon (armour) needs none on the bench\n'
         '   if(weaponId==null&&MakesWeaponMod(recipeId)){reason="missing_weapon";return false;}\n'),
        ('  /// The timer may make this recipe',
         '  /// The recipe\'s output is a mod for some weapon (Steady Hands\' grip), as opposed to an item made whole (armour).\n'
         '  public bool MakesWeaponMod(string recipeId){var r=Recipe(recipeId);return r!=null&&loadouts.Values.Any(l=>l.Modifier(r.outputItemId)!=null);}\n'
         '  /// The timer may make this recipe'),
        ('  /// The quality a fit takes from the pack: the best carried unit.',
         '  /// Equipment taken out of the pack takes its best carried unit\'s quality with it, and gives it back when it returns\n'
         '  /// (CharacterModel.TakeQuality / ReturnQuality, armour phase 2).\n'
         '  public CraftQuality TakeForEquip(string itemId){var q=BestCarried(itemId);TakeCarried(itemId,q);return q;}\n'
         '  public void ReturnFromEquip(string itemId,CraftQuality q)=>AddCarried(itemId,q,1);\n'
         '  /// The quality a fit takes from the pack: the best carried unit.'),
    ],
    S + 'Crafting/CraftingSession.cs': [
        ('Session.Character.SlotLocked=Model.SlotLockFor(Session.Character); // 20 Nov 2026: the weapon on the bench stays equipped\n',
         'Session.Character.SlotLocked=Model.SlotLockFor(Session.Character); // 20 Nov 2026: the weapon on the bench stays equipped\n'
         '   if(Session.Character!=null){Session.Character.TakeQuality=Model.TakeForEquip;Session.Character.ReturnQuality=Model.ReturnFromEquip;} // armour phase 2: worn pieces keep their made quality\n'),
    ],
    S + 'CharacterCatalog.cs': [
        ('  [Range(0,1)]public float armourMinFraction=.25f;\n',
         '  [Range(0,1)]public float armourMinFraction=.25f;\n'
         '  [Tooltip("A worn piece\'s armour moves by this share per quality step: Rough -, Fine + (armour phase 2).")]\n'
         '  [Range(0,1)]public float armourQualityStep=.1f;\n'),
    ],
    S + 'CharacterModel.cs': [
        ('  readonly Dictionary<string,string> equipped=new Dictionary<string,string>();\n',
         '  readonly Dictionary<string,string> equipped=new Dictionary<string,string>();\n'
         '  /// Quality of the worn piece in each slot (only Rough and Fine are kept; absent = Standard). Armour phase 2.\n'
         '  readonly Dictionary<string,CraftQuality> equippedQuality=new Dictionary<string,CraftQuality>();\n'
         '  Dictionary<string,CraftQuality> pendingQuality;\n'
         '  /// Takes the best carried unit\'s quality out of the crafting record as a piece is worn; null = Standard.\n'
         '  public Func<string,CraftQuality> TakeQuality {get;set;}\n'
         '  /// Gives a piece\'s quality back to the crafting record as it returns to the pack.\n'
         '  public Action<string,CraftQuality> ReturnQuality {get;set;}\n'
         '  public CraftQuality EquippedQuality(string slot)=>slot!=null&&equippedQuality.TryGetValue(slot,out var q)?q:CraftQuality.Standard;\n'),
        ('attributes.Clear();skills.Clear();useProgress.Clear();equipped.Clear();modifications.Clear();effects.Clear();Level=1;Experience=0;',
         'attributes.Clear();skills.Clear();useProgress.Clear();equipped.Clear();equippedQuality.Clear();modifications.Clear();effects.Clear();Level=1;Experience=0;'),
        # TryEquip: the worn piece takes its quality; the one it replaces gives its back
        ('   if(next.TryGetValue(slot,out var old))delta.Add(new KeyValuePair<string,int>(old,1));next[slot]=itemId;\n'
         '   var nextMods=new Dictionary<string,string>(modifications);ReturnModifications(slot,nextMods,delta);\n'
         '   return Commit(next,delta,0,out reason,nextMods);\n',
         '   if(next.TryGetValue(slot,out var old))delta.Add(new KeyValuePair<string,int>(old,1));next[slot]=itemId;\n'
         '   var nextMods=new Dictionary<string,string>(modifications);ReturnModifications(slot,nextMods,delta);\n'
         '   var oldQ=EquippedQuality(slot);var q=TakeQuality!=null?TakeQuality(itemId):CraftQuality.Standard;\n'
         '   var nextQ=new Dictionary<string,CraftQuality>(equippedQuality);nextQ.Remove(slot);if(q!=CraftQuality.Standard)nextQ[slot]=q;\n'
         '   if(!Commit(next,delta,0,out reason,nextMods,nextQ)){ReturnQuality?.Invoke(itemId,q);return false;}\n'
         '   if(old!=null)ReturnQuality?.Invoke(old,oldQ);\n'
         '   return true;\n'),
        ('   var next=new Dictionary<string,string>(equipped){[slot]=itemId};\n   equipped[slot]=itemId;\n',
         '   var next=new Dictionary<string,string>(equipped){[slot]=itemId};\n   equipped[slot]=itemId;equippedQuality.Remove(slot);\n'),
        ('   var changes=new List<KeyValuePair<string,int>>{new KeyValuePair<string,int>(id,1)};\n'
         '   var nextMods=new Dictionary<string,string>(modifications);ReturnModifications(slot,nextMods,changes);\n'
         '   return Commit(next,changes,0,out reason,nextMods);\n',
         '   var changes=new List<KeyValuePair<string,int>>{new KeyValuePair<string,int>(id,1)};\n'
         '   var nextMods=new Dictionary<string,string>(modifications);ReturnModifications(slot,nextMods,changes);\n'
         '   var q=EquippedQuality(slot);\n'
         '   if(!Commit(next,changes,0,out reason,nextMods))return false;\n'
         '   ReturnQuality?.Invoke(id,q);return true;\n'),
        # TryMove: the qualities move with their pieces
        ('     nextMods[ModificationKey(move.Value,index)]=entry.Value;\n    }\n   return Commit(next,changes,0,out reason,nextMods);\n',
         '     nextMods[ModificationKey(move.Value,index)]=entry.Value;\n    }\n'
         '   var nextQ=new Dictionary<string,CraftQuality>(equippedQuality);nextQ.Remove(source);nextQ.Remove(destination);\n'
         '   if(equippedQuality.TryGetValue(source,out var qs))nextQ[destination]=qs;\n'
         '   if(previous!=null&&equippedQuality.TryGetValue(destination,out var qd))nextQ[source]=qd;\n'
         '   return Commit(next,changes,0,out reason,nextMods,nextQ);\n'),
        ('  bool Commit(Dictionary<string,string> next,IEnumerable<KeyValuePair<string,int>> changes,int creditDelta,out string reason,Dictionary<string,string> nextMods=null)\n'
         '  {\n'
         '   nextMods=nextMods??new Dictionary<string,string>(modifications);\n'
         '   var deltas=changes.ToArray();var values=Calculate(next,true,nextMods);\n',
         '  bool Commit(Dictionary<string,string> next,IEnumerable<KeyValuePair<string,int>> changes,int creditDelta,out string reason,Dictionary<string,string> nextMods=null,Dictionary<string,CraftQuality> nextQuality=null)\n'
         '  {\n'
         '   nextMods=nextMods??new Dictionary<string,string>(modifications);\n'
         '   nextQuality=(nextQuality??equippedQuality).Where(x=>next.ContainsKey(x.Key)).ToDictionary(x=>x.Key,x=>x.Value);\n'
         '   pendingQuality=nextQuality;\n'
         '   Dictionary<string,CharacterStatBreakdown> values;\n'
         '   try{values=Calculate(next,true,nextMods);}finally{pendingQuality=null;}\n'
         '   var deltas=changes.ToArray();\n'),
        ('   modifications.Clear();foreach(var entry in nextMods)modifications[entry.Key]=entry.Value;\n'
         '   calculated=values;Changed?.Invoke();return true;\n',
         '   modifications.Clear();foreach(var entry in nextMods)modifications[entry.Key]=entry.Value;\n'
         '   equippedQuality.Clear();foreach(var entry in nextQuality)equippedQuality[entry.Key]=entry.Value;\n'
         '   calculated=values;Changed?.Invoke();return true;\n'),
        # Calculate: a worn piece's armour scales with its quality
        ('     active.Add(item);mods.AddRange(item.modifiers??Array.Empty<CharacterModifier>());\n',
         '     active.Add(item);\n'
         '     var q=(pendingQuality??equippedQuality).TryGetValue(equippedItem.Key,out var made)?made:CraftQuality.Standard;\n'
         '     float scale=1+Data.armourQualityStep*((int)q-(int)CraftQuality.Standard);\n'
         '     foreach(var m in item.modifiers??Array.Empty<CharacterModifier>())\n'
         '      mods.Add(m!=null&&m.stat=="armour"&&q!=CraftQuality.Standard?new CharacterModifier{stat=m.stat,flat=m.flat*scale,percent=m.percent}:m);\n'),
        # save: SlotEntry already carries an optional quality (WeaponLoadout uses it); worn pieces now fill it
        ('equipped=equipped.OrderBy(x=>x.Key).Select(x=>new SlotEntry{slot=x.Key,itemId=x.Value}).ToArray()',
         'equipped=equipped.OrderBy(x=>x.Key).Select(x=>new SlotEntry{slot=x.Key,itemId=x.Value,quality=EquippedQuality(x.Key)==CraftQuality.Standard?null:EquippedQuality(x.Key).ToString()}).ToArray()'),
        ('if(Accepts(e.itemId,e.slot)&&pack.Spec(e.itemId)!=null&&!equipped.ContainsKey(e.slot))equipped[e.slot]=e.itemId;',
         'if(Accepts(e.itemId,e.slot)&&pack.Spec(e.itemId)!=null&&!equipped.ContainsKey(e.slot)){equipped[e.slot]=e.itemId;if(e.quality=="Rough")equippedQuality[e.slot]=CraftQuality.Rough;else if(e.quality=="Fine")equippedQuality[e.slot]=CraftQuality.Fine;}'),
    ],
    # ------------------------------------------------------------------ 3. guidance to the recipe's station
    S + 'Orders/FieldOrderSet.cs': [
        ('  public string freePlayGuidance;\n',
         '  public string freePlayGuidance;\n'
         '  /// Guidance key for a station other than Brann\'s bench while an order\'s part is made there (armour phase 2). A station\n'
         '  /// not listed keeps the key "fabricator", as before.\n'
         '  [System.Serializable] public class StationGuidance {public string stationId,key;}\n'
         '  public StationGuidance[] stationGuidance=new StationGuidance[0];\n'
         '  public string GuidanceFor(string stationId)\n'
         '  {\n'
         '   foreach(var g in stationGuidance??new StationGuidance[0])if(g!=null&&!string.IsNullOrEmpty(g.key)&&g.stationId==stationId)return g.key;\n'
         '   return "fabricator";\n'
         '  }\n'),
    ],
    S + 'Orders/FieldOrderProgress.cs': [
        ('    case OrderStage.Fabricate:case OrderStage.Fit:case OrderStage.Craft:return "fabricator";',
         '    case OrderStage.Fabricate:case OrderStage.Fit:case OrderStage.Craft:return Data.GuidanceFor(RecipeFor(model,Current)?.stationId);'),
    ],
}

TEST = r'''using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace AthenHill.Tests
{
 /// Armour phase 2: a bench job that makes an item, worn quality, the station roles' defaults and station guidance.
 public class BenchStationTests
 {
  const string Data="Assets/AthenHill/Data/";
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>(Data+"CityCatalog.asset");
  static CraftingCatalog Crafting()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>(Data+"Crafting/WardCrafting.asset");

  sealed class Rig
  {
   public ShopModel pack;public CraftingModel model;public CharacterModel character;public CraftingCatalog data;
   public Rig()
   {
    data=Object.Instantiate(Crafting());
    // the vest gets a bench job for this test only (phase 3 gives it a real one)
    data.recipes.Single(r=>r.id=="recipe_field_vest").assembly="assembly_test_vest";
    pack=new ShopModel(City().items,500);
    character=new CharacterModel(Object.Instantiate(Resources.Load<CharacterCatalog>("CharacterCatalog")),pack);
    model=new CraftingModel(data,City().items,pack,()=>false,character:character);
    character.TakeQuality=model.TakeForEquip;character.ReturnQuality=model.ReturnFromEquip;
    model.Unlock("recipe_field_vest");
    var vest=data.recipes.Single(r=>r.id=="recipe_field_vest");
    foreach(var i in vest.inputs)Assert.That(pack.Grant(i.id,i.quantity,0,out var m),m);
   }
  }

  [Test] public void AnItemJobNeedsNoWeaponAndKeepsItsQuality()
  {
   var rig=new Rig();
   Assert.That(rig.model.MakesWeaponMod("recipe_field_vest"),Is.False);
   var ticket=rig.model.BeginAssembly("recipe_field_vest","station_field_fabricator",out var reason);
   Assert.That(ticket,Is.Not.Null,reason);Assert.That(ticket.weaponId,Is.Null);
   Assert.That(rig.model.CompleteAssembly(new AssemblyResult{recipeId="recipe_field_vest",quality=CraftQuality.Fine},out reason),reason);
   Assert.That(rig.pack.Quantity("field_vest"),Is.EqualTo(1));
   Assert.That(rig.model.BestCarried("field_vest"),Is.EqualTo(CraftQuality.Fine));
  }

  [Test] public void AWeaponModJobStillNeedsItsWeapon()
  {
   var rig=new Rig();
   Assert.That(rig.model.MakesWeaponMod("recipe_grip_stabilised_pistol"),Is.True,"Steady Hands' grip is still a weapon mod");
  }

  [Test] public void WornQualityScalesArmourAndComesBack()
  {
   var rig=new Rig();
   rig.model.BeginAssembly("recipe_field_vest","station_field_fabricator",out _);
   rig.model.CompleteAssembly(new AssemblyResult{recipeId="recipe_field_vest",quality=CraftQuality.Fine},out _);
   float bare=rig.character.Stat("armour");
   Assert.That(rig.character.TryEquip("field_vest","armour_chest",out var reason),reason);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Fine));
   Assert.That(rig.character.Stat("armour")-bare,Is.EqualTo(12*1.1f).Within(1e-3f));
   var saved=rig.character.Capture();
   Assert.That(saved.equipped.Single(e=>e.slot=="armour_chest").quality,Is.EqualTo("Fine"));
   Assert.That(rig.character.TryUnequip("armour_chest",out reason),reason);
   Assert.That(rig.model.BestCarried("field_vest"),Is.EqualTo(CraftQuality.Fine),"the quality went back with the vest");
   rig.character.Restore(saved);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Fine),"and loads from a save");
  }

  [Test] public void AnOldSaveReadsAsStandard()
  {
   var rig=new Rig();
   var state=new CharacterState{equipped=new[]{new SlotEntry{slot="armour_chest",itemId="field_vest"}}};
   rig.character.Restore(state);
   Assert.That(rig.character.EquippedQuality("armour_chest"),Is.EqualTo(CraftQuality.Standard));
  }

  [Test] public void BrannsBenchRolesAreTheOldIds()
  {
   var roles=new AssemblyBench.StationRoles();
   Assert.That(roles.toolStore,Is.EqualTo("tools.roll"));Assert.That(roles.holder,Is.EqualTo("fixtures.vise"));
   Assert.That(roles.holderSwivel,Is.EqualTo("fixtures.vise_swivel"));Assert.That(roles.holderBase,Is.EqualTo("fixtures.vise_base"));
   Assert.That(roles.testBoard,Is.EqualTo("fixtures.board/"));Assert.That(roles.schematic,Is.EqualTo("fixtures.schematic"));
   Assert.That(roles.workSurface,Is.EqualTo("fixtures.worksurface"));Assert.That(roles.axisTool,Is.EqualTo("tools.screwdriver"));
   Assert.That(roles.toolPrefix,Is.EqualTo("tools."));
  }

  [Test] public void GuidanceFollowsTheStation()
  {
   var set=ScriptableObject.CreateInstance<FieldOrderSet>();
   Assert.That(set.GuidanceFor("station_field_fabricator"),Is.EqualTo("fabricator"));
   Assert.That(set.GuidanceFor(null),Is.EqualTo("fabricator"));
   set.stationGuidance=new[]{new FieldOrderSet.StationGuidance{stationId="station_armour_bench",key="armoury_bench"}};
   Assert.That(set.GuidanceFor("station_armour_bench"),Is.EqualTo("armoury_bench"));
   Assert.That(set.GuidanceFor("station_field_fabricator"),Is.EqualTo("fabricator"));
  }
 }
}
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=pathlib.Path, default=HERE.parents[2])
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out, changed = {}, []
    for rel, pairs in EDITS.items():
        text = first = (args.root / rel).read_bytes().decode()
        for old, new in pairs:
            if new and new in text:
                continue                      # already applied (also when the new text contains the old)
            if not new and old not in text:
                continue                      # a removal already made
            if text.count(old) != 1:
                sys.exit('%s: expected text not found once (%d): %r' % (rel, text.count(old), old[:110]))
            text = text.replace(old, new)
        out[rel] = text
        if text != first:
            changed.append(rel)
    rel = T + 'BenchStationTests.cs'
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
