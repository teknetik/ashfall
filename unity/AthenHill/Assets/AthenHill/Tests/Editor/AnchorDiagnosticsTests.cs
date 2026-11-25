using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 /// Diagnostics, the Anchor's home application (24 Nov 2026): the pure rules (AnchorDiagnostics) on a real LatticeModel,
 /// and the view built and refreshed on a detached tree.
 public class AnchorDiagnosticsTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  // chart (2) and scan (3) fit a capacity of 6; repair (3) is requested but suspended; legacy needs a discovery
  static LatticeModule Chart=>new LatticeModule{id="chart",label="Cartography",starter=true,capacityCost=2,priority=100,capability=LatticeCapability.Minimap,tier=1};
  static LatticeModule Scan=>new LatticeModule{id="a_scan",label="Scan",starter=true,capacityCost=3,priority=40,kind=LatticeModuleKind.Program};
  static LatticeModule Repair=>new LatticeModule{id="z_repair",label="Repair",starter=true,capacityCost=3,priority=40,kind=LatticeModuleKind.Program};
  static LatticeModule Legacy=>new LatticeModule{id="legacy",label="Legacy",requiredDiscovery="signal:test",capability=LatticeCapability.LegacySignal,tier=3};
  static LatticeModule Chip=>new LatticeModule{id="chipped",label="Chipped",chipItemId="missing_chip",capacityCost=1};

  [Test] public void WordsMarksAndActionsForEveryState()
  {
   var states=new[]{AnchorDiagnostics.ModuleState.NotInstalled,AnchorDiagnostics.ModuleState.Offline,AnchorDiagnostics.ModuleState.Online,AnchorDiagnostics.ModuleState.Suspended};
   Assert.That(states.Select(AnchorDiagnostics.StateWord).ToArray(),Is.EqualTo(new[]{"NOT INSTALLED","OFFLINE","ONLINE","SUSPENDED"}));
   Assert.That(states.Select(AnchorDiagnostics.StateGlyph).Distinct().Count(),Is.EqualTo(4),"each state has its own mark (shape as well as colour)");
   Assert.That(states.Select(AnchorDiagnostics.ActionLabel).ToArray(),Is.EqualTo(new[]{"Install","Load","Unload","Unload"}),"a suspended request unloads");
   Assert.That(AnchorDiagnostics.CapacitySegments(0),Is.EqualTo(1));
   Assert.That(AnchorDiagnostics.CapacitySegments(6),Is.EqualTo(6));
   Assert.That(AnchorDiagnostics.CapacitySegments(96),Is.EqualTo(32));
  }

  [Test] public void StatesListingFaultsAndSensorModeComeFromTheModel()
  {
   var pack=new ShopModel(new ItemSpec[0]);
   var chart=Chart;var scan=Scan;var repair=Repair;var legacy=Legacy;var chip=Chip;
   using var device=new LatticeModel(new[]{repair,scan,chart,legacy,chip},pack,()=>6);
   Assert.That(AnchorDiagnostics.State(device,chart.id),Is.EqualTo(AnchorDiagnostics.ModuleState.Online));
   Assert.That(AnchorDiagnostics.State(device,repair.id),Is.EqualTo(AnchorDiagnostics.ModuleState.Suspended),"requested, not admitted by capacity");
   Assert.That(AnchorDiagnostics.State(device,chip.id),Is.EqualTo(AnchorDiagnostics.ModuleState.NotInstalled));
   Assert.That(AnchorDiagnostics.State(null,chart.id),Is.EqualTo(AnchorDiagnostics.ModuleState.NotInstalled));

   var faults=AnchorDiagnostics.Faults(device);
   Assert.That(faults.Any(f=>f.StartsWith("Repair suspended",System.StringComparison.Ordinal)),Is.True,"a suspended request is a fault, with the model's reason");
   Assert.That(faults.Count,Is.EqualTo(1));
   Assert.That(AnchorDiagnostics.Faults(null),Is.Empty);

   Assert.That(AnchorDiagnostics.Listed(device,chart),Is.True);
   Assert.That(AnchorDiagnostics.Listed(device,legacy),Is.False,"story software stays off the list until its discovery");
   Assert.That(device.Discover("signal:test"),Is.True);
   Assert.That(AnchorDiagnostics.Listed(device,legacy),Is.True);
   Assert.That(AnchorDiagnostics.Listed(device,null),Is.False);

   Assert.That(AnchorDiagnostics.SensorMode(null),Is.EqualTo("—"));
   Assert.That(AnchorDiagnostics.SensorMode(device),Is.EqualTo("SURVEY"),"Cartography online");
   // unloading Cartography frees 2 NCU: not enough for Repair (3), which stays suspended
   Assert.That(device.TrySetEnabled(chart.id,false,out _),Is.True);
   Assert.That(AnchorDiagnostics.State(device,chart.id),Is.EqualTo(AnchorDiagnostics.ModuleState.Offline));
   Assert.That(AnchorDiagnostics.SensorMode(device),Is.EqualTo("DEGRADED"));
  }

  [Test] public void TheViewBuildsAndRefreshesOnADetachedTree()
  {
   var go=new GameObject("diagnostics test");go.SetActive(false);
   var city=ScriptableObject.CreateInstance<CityCatalog>();
   var data=ScriptableObject.CreateInstance<CharacterCatalog>();
   try
   {
    city.items=new ItemSpec[0];
    data.derivedStats=new[]{new CharacterDerivedStat{id="carryCapacity",label="Carry capacity",initial=100}};
    data.slots=new CharacterSlot[0];data.equipment=new CharacterEquipment[0];data.attributes=new CharacterAttribute[0];
    var session=go.AddComponent<GameSession>();session.catalog=city;
    var pack=new ShopModel(city.items);Set(session,"Shop",pack);Set(session,"Character",new CharacterModel(data,pack));
    var root=new VisualElement();var scroll=new ScrollView{name="modal-scroll"};root.Add(scroll);
    string inspected=null;
    var view=new AnchorDiagnosticsView(root,root,session,slot=>inspected=slot);
    using var device=new LatticeModel(new[]{Repair,Scan,Chart},pack,()=>6);
    view.Bind(device);view.Refresh();
    Assert.That(root.Q("lattice-home"),Is.Not.Null);
    Assert.That(root.Q<Label>("lattice-capacity-value").text,Is.EqualTo("5 / 6"));
    foreach(var slot in AnchorDiagnostics.CoreSlots)Assert.That(root.Q<Button>("lattice-port-"+slot),Is.Not.Null,slot);
    Assert.That(root.Q<Label>(className:"anchor-diag-port-name").text,Is.EqualTo("Not fitted"),"no catalog slot: shown as such, nothing invented");
    Assert.That(root.Q("lattice-link-state").style.display.value,Is.EqualTo(DisplayStyle.None),"no link status is shown: there is no connectivity data");
    Assert.That(root.Q("lattice-row-z_repair"),Is.Not.Null);
    Assert.That(root.Q("lattice-row-z_repair").ClassListContains("anchor-diag-row--suspended"),Is.True);
    Assert.That(root.Q("lattice-faults").Query<Label>().ToList().Any(l=>l.text.StartsWith("Repair suspended",System.StringComparison.Ordinal)),Is.True);
    Assert.That(root.Q<Button>("lattice-hotbar-3").enabledSelf,Is.False,"keys wait for a program to bind");
    Assert.That(inspected,Is.Null);
   }
   finally{Object.DestroyImmediate(go);Object.DestroyImmediate(city);Object.DestroyImmediate(data);}
  }
 }
}
