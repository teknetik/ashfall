using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 /// The character pages' pure rules (CharacterSheet) and the page behaviour the 24 Nov 2026 review asked for: the
 /// footer Remove follows the inspector for a Lattice core unit, the legacy text lines are not shown, the heading strip's
 /// summary leaves out the constant core count, and the weapon statistics are a focusable list with a breakdown line.
 public class CharacterSheetTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  static CharacterDerivedStat Stat(string id)=>new CharacterDerivedStat{id=id,label=id};

  [Test] public void DerivedValuesGroupInTableOrderWithTheRestUnderOther()
  {
   var groups=CharacterSheet.GroupDerived(new[]{Stat("mystery"),Stat("carryCapacity"),null,Stat("health"),Stat("armour"),Stat("stamina")});
   Assert.That(groups.Select(g=>g.heading).ToArray(),Is.EqualTo(new[]{"VITALS","CARRYING","PROTECTION",CharacterSheet.OtherHeading}));
   Assert.That(groups[0].stats.Select(s=>s.id).ToArray(),Is.EqualTo(new[]{"health","stamina"}),"the table's order, not the catalog's");
   Assert.That(groups.Last().stats.Single().id,Is.EqualTo("mystery"),"a stat the table does not name joins OTHER");
   Assert.That(CharacterSheet.GroupDerived(null),Is.Empty);
  }

  [Test] public void SkillsGroupByCategoryInFirstAppearanceOrder()
  {
   var groups=CharacterSheet.GroupSkills(new[]{new CharacterSkill{id="a",category="Weapons"},new CharacterSkill{id="b",category=" "},new CharacterSkill{id="c",category="weapons"},new CharacterSkill{id="d",category="Medicine"}});
   Assert.That(groups.Select(g=>g.heading).ToArray(),Is.EqualTo(new[]{"WEAPONS",CharacterSheet.OtherHeading,"MEDICINE"}));
   Assert.That(groups[0].skills.Select(s=>s.id).ToArray(),Is.EqualTo(new[]{"a","c"}));
  }

  [Test] public void BoundsFractionsAndUnits()
  {
   Assert.That(CharacterSheet.Bounded(0,.9f),Is.True);
   Assert.That(CharacterSheet.Bounded(0,100000),Is.False,"the catalog's unbounded default has no meter");
   Assert.That(CharacterSheet.Bounded(5,5),Is.False);
   Assert.That(CharacterSheet.Fraction(5,0,10),Is.EqualTo(.5f).Within(1e-5f));
   Assert.That(CharacterSheet.Fraction(20,0,10),Is.EqualTo(1f));
   Assert.That(CharacterSheet.Fraction(-3,0,10),Is.EqualTo(0f));
   Assert.That(CharacterSheet.Fraction(3,10,10),Is.EqualTo(0f));
   Assert.That(CharacterSheet.DisplayUnit("nanoCostReduction",null),Is.EqualTo("%"),"a fraction without a unit reads as a percentage");
   Assert.That(CharacterSheet.DisplayUnit("carryCapacity","kg"),Is.EqualTo("kg"));
  }

  [Test] public void ChangesSayDirectionAndWhetherTheyAreBetter()
  {
   var up=CharacterSheet.Change(10,12,false);
   Assert.That(up.word,Is.EqualTo("▲ +20 %"));Assert.That(up.better,Is.True);
   var lowerBetter=CharacterSheet.Change(10,9.5f,true);
   Assert.That(lowerBetter.word,Is.EqualTo("▼ −5 %"));Assert.That(lowerBetter.better,Is.True,"less recoil is better");
   var worse=CharacterSheet.Change(10,9.5f,false);
   Assert.That(worse.better,Is.False);
   var fromZero=CharacterSheet.Change(0,3,false);
   Assert.That(fromZero.word,Is.EqualTo("▲ +3"),"no base: the difference itself");
   Assert.That(CharacterSheet.Change(4,4,false).word,Is.Empty);
  }

  [Test] public void ModifiersReadInTheStatsUnit()
  {
   Assert.That(CharacterSheet.ModifierText(new CharacterModifier{stat="physicalResistance",flat=.05f},"%"),Is.EqualTo("+5 %"),"a % unit shows the fraction × 100");
   Assert.That(CharacterSheet.ModifierText(new CharacterModifier{stat="carryCapacity",flat=3},"kg"),Is.EqualTo("+3 kg"));
   Assert.That(CharacterSheet.ModifierText(new CharacterModifier{stat="health",percent=-.1f},null),Is.EqualTo("-10 %"));
   Assert.That(CharacterSheet.ModifierText(new CharacterModifier{stat="carryCapacity",flat=3,percent=.1f},"kg"),Is.EqualTo("+3 kg, +10 %"));
   Assert.That(CharacterSheet.ModifierText(null,"kg"),Is.Empty);
  }

  [Test] public void GlyphsRolesAndLabels()
  {
   Assert.That(CharacterSheet.SlotGlyph("implant_eye"),Is.EqualTo("eye"));
   Assert.That(CharacterSheet.SlotGlyph("armour_hands"),Is.EqualTo("hands"));
   Assert.That(CharacterSheet.SlotGlyph("storage"),Is.EqualTo("back-pack"));
   Assert.That(CharacterSheet.SlotGlyph("armour_tail"),Is.EqualTo("equipment"),"an unknown part gets the generic glyph");
   Assert.That(CharacterSheet.SocketGlyph("armour_plate"),Is.EqualTo("armour"));
   Assert.That(CharacterSheet.SocketGlyph("molle"),Is.EqualTo("pouch"));
   Assert.That(CharacterSheet.SocketGlyph("unheard_of"),Is.EqualTo("module"));
   Assert.That(CharacterSheet.CoreRole("implant_wrist"),Is.EqualTo("ANCHOR"));
   Assert.That(CharacterSheet.CoreRole("armour_chest"),Is.Empty);
   Assert.That(CharacterSheet.DerivedLabel("nano","Nano"),Is.Not.EqualTo("Nano"),"the unused nano stat is named apart from the NANO CHARGE");
   Assert.That(CharacterSheet.DerivedLabel("health","Health"),Is.EqualTo("Health"));
   Assert.That(CharacterSheet.AttributeScaleHeading(new[]{new CharacterAttribute{maximum=100},new CharacterAttribute{maximum=100}}),Is.EqualTo("OF 100"));
   Assert.That(CharacterSheet.AttributeScaleHeading(new[]{new CharacterAttribute{maximum=100},new CharacterAttribute{maximum=50}}),Is.EqualTo("OF MAX"),"the heading comes from the data");
   Assert.That(CharacterSheet.WeaponBreakdown("Damage","12",2,-1.5f),Is.EqualTo("DAMAGE   Base 12 · Mods +2 · Skills -1.5"));
  }

  [Test] public void LargerTextIsReadFromAnyAncestor()
  {
   var root=new VisualElement();var child=new VisualElement();root.Add(child);
   Assert.That(CharacterSheet.LargerText(child),Is.False);
   root.AddToClassList("lattice-large-text");
   Assert.That(CharacterSheet.LargerText(child),Is.True);
   Assert.That(CharacterSheet.LargerText(null),Is.False);
   Assert.That(AnatomyLayout.Metrics.For(true).boxWidth,Is.GreaterThan(AnatomyLayout.Metrics.For(false).boxWidth));
  }

  // ------------------------------------------------------------------ the panel, on a detached tree
  GameObject go;CityCatalog city;CharacterCatalog data;GameSession session;ShopModel pack;CharacterModel character;VisualElement root;CharacterLoadoutPanel panel;
  void Build()
  {
   go=new GameObject("character sheet test");go.SetActive(false);session=go.AddComponent<GameSession>();
   city=ScriptableObject.CreateInstance<CityCatalog>();
   city.items=new[]{new ItemSpec{id="anchor_unit",name="Anchor unit",maxStack=1,weightKg=.2f},new ItemSpec{id="test_armour",name="Test armour",maxStack=10,weightKg=1}};
   data=ScriptableObject.CreateInstance<CharacterCatalog>();
   data.attributes=new[]{new CharacterAttribute{id="strength",label="Strength",initial=10}};
   data.derivedStats=new[]{new CharacterDerivedStat{id="carryCapacity",label="Carry capacity",initial=100},new CharacterDerivedStat{id="storageCapacity",label="Storage",initial=100},new CharacterDerivedStat{id="armour",label="Armour"}};
   data.slots=new[]{
    new CharacterSlot{id="implant_wrist",label="Wrist",section="IMPLANTS",coreEquipment="anchor_unit",coreModifiers=new[]{new CharacterModifier{stat="latticeCapacity",flat=2}}},
    new CharacterSlot{id="armour_chest",label="Chest",section="ARMOUR"}};
   data.equipment=new[]{new CharacterEquipment{itemId="anchor_unit",slots=new[]{"implant_wrist"}},new CharacterEquipment{itemId="test_armour",slots=new[]{"armour_chest"}}};
   pack=new ShopModel(city.items);character=new CharacterModel(data,pack);session.catalog=city;Set(session,"Shop",pack);Set(session,"Character",character);
   root=AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
   panel=new CharacterLoadoutPanel(root,session,null,()=>null,()=>panel.Refresh());panel.Refresh();
  }
  [TearDown] public void Cleanup()
  {
   if(go)Object.DestroyImmediate(go);if(city)Object.DestroyImmediate(city);if(data)Object.DestroyImmediate(data);
   go=null;city=null;data=null;
  }

  [Test] public void FooterRemoveIsOffForALatticeCoreUnitAsInTheInspector()
  {
   Build();
   Assert.That(character.Equipped("implant_wrist"),Is.EqualTo("anchor_unit"),"the model keeps the core slot fitted");
   panel.ShowSection("IMPLANTS");
   typeof(CharacterLoadoutPanel).GetField("selectedSlot",Any).SetValue(panel,"implant_wrist");panel.Refresh();
   Assert.That(root.Q("character-remove").enabledSelf,Is.False,"the footer agrees with the inspector's disabled Remove implant");
   // Changed on purpose 25 Nov 2026 (verify-2 item 13): the inspector no longer repeats the footer's Remove implant /
   // Take off while no socket is selected (it was the same words twice, the inspector's one cut at its foot); it was
   // asserted disabled here before.
   Assert.That(root.Q("unequip-implant_wrist"),Is.Null,"the footer's Remove is the only one while no socket is selected");
   Assert.That(AnchorDiagnostics.CoreCapacity(character,"implant_wrist"),Is.EqualTo(2f),"the core link's capacity counts while fitted");
   Assert.That(AnchorDiagnostics.CoreCapacity(character,"armour_chest"),Is.EqualTo(0f));
   Assert.That(AnchorDiagnostics.CoreCapacity(null,"implant_wrist"),Is.EqualTo(0f));
  }

  [Test] public void LegacyLinesAreHiddenAndTheSummaryShowsOnlyWhatChanges()
  {
   Build();
   Assert.That(root.Q("character-capacity").style.display.value,Is.EqualTo(DisplayStyle.None),"the strip's summary shows the carried weight");
   Assert.That(root.Q<Label>("character-capacity").text,Does.Contain("/ 100 kg"),"its text is still there for the tools");
   Assert.That(root.Q("character-vitals").style.display.value,Is.EqualTo(DisplayStyle.None),"the Stats head's meters show vitality and nano");
   panel.ShowSection("ARMOUR");
   var summary=root.Q<Label>("character-page-summary");
   Assert.That(summary.text,Does.Contain("CARRY").And.Contain("ARMOUR"),"detached: every part is shown");
   panel.ShowSection("IMPLANTS");
   // Corrected 25 Nov 2026 (the test had never run): the fixture fits the core unit in implant_wrist, and every fitted
   // implant offers three augmentation sockets (CharacterModel.Sockets), so the count is 0 of 3, not 0 of 0.
   Assert.That(summary.text,Does.Contain("AUGMENTATIONS 0 / 3"));
   Assert.That(summary.text,Does.Not.Contain("LATTICE CORE"),"the core count never changes, so it is not shown as a status");
  }

  // 24 Nov 2026, first frames: Remove on the weapon page took the pistol off when the player meant its grip, and the
  // implant sockets' "AUGMENTATION 1" captions ran into each other.
  [Test] public void RemoveSaysWhatItTakesOffAndSocketCaptionsAreShort()
  {
   Assert.That(CharacterSheet.RemoveLabel("SECONDARY",true,false),Is.EqualTo("Remove mod"),"a selected socket: its mod");
   Assert.That(CharacterSheet.RemoveLabel("SECONDARY",false,false),Is.EqualTo("Unequip weapon"),"no socket selected: the weapon, in words");
   Assert.That(CharacterSheet.RemoveLabel("IMPLANTS",false,true),Is.EqualTo("Remove augmentation"));
   Assert.That(CharacterSheet.RemoveLabel("IMPLANTS",false,false),Is.EqualTo("Remove implant"));
   Assert.That(CharacterSheet.RemoveLabel("ARMOUR",false,true),Is.EqualTo("Remove component"));
   Assert.That(CharacterSheet.RemoveLabel("ARMOUR",false,false),Is.EqualTo("Take off"));
   Assert.That(CharacterSheet.SocketCaption("Augmentation 2"),Is.EqualTo("AUG 2"));
   Assert.That(CharacterSheet.SocketCaption("Grip"),Is.EqualTo("GRIP"));
   Assert.That(CharacterSheet.SocketCaption(null),Is.EqualTo(""));
  }

  [Test] public void TheFooterButtonFollowsTheSelectionAndTheResultLineHidesWhenEmpty()
  {
   Build();
   panel.ShowSection("IMPLANTS");
   typeof(CharacterLoadoutPanel).GetField("selectedSlot",Any).SetValue(panel,"implant_wrist");panel.Refresh();
   Assert.That(root.Q<Button>("character-remove").Q<Label>(className:"anchor-cl-button-label").text,Is.EqualTo("Remove implant"));
   typeof(CharacterLoadoutPanel).GetField("selectedModification",Any).SetValue(panel,0);panel.Refresh();
   Assert.That(root.Q<Button>("character-remove").Q<Label>(className:"anchor-cl-button-label").text,Is.EqualTo("Remove augmentation"));
   Assert.That(root.Q("equipment-result").style.display.value,Is.EqualTo(DisplayStyle.None),"nothing to say: the line takes no room");
  }
 }
}
