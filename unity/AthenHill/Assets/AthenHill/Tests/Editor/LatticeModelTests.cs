using System.Linq;
using NUnit.Framework;

namespace AthenHill.Tests
{
 public class LatticeModelTests
 {
  [Test] public void ChipInstallationIsAtomicAndNeedsAnExplicitEnable()
  {
   var pack=new ShopModel(new[]{new ItemSpec{id="chart_chip",startingQuantity=2,maxStack=2}},20);
   var module=new LatticeModule{id="chart",chipItemId="chart_chip",capacityCost=2,capability=LatticeCapability.Minimap,tier=1};
   using var device=new LatticeModel(new[]{module},pack,()=>6);
   int commits=0;
   device.Changed+=()=>commits++;
   Assert.That(device.TryInstall("missing",out _),Is.False);
   Assert.That(device.TryInstall(module.id,out _),Is.True);
   Assert.That(device.TryInstall(module.id,out _),Is.False);
   Assert.That(pack.Quantity("chart_chip"),Is.EqualTo(1));
   Assert.That(pack.Credits,Is.EqualTo(20));
   Assert.That(device.Installed(module.id),Is.True);
   Assert.That(device.Has(LatticeCapability.Minimap),Is.False);
   Assert.That(commits,Is.EqualTo(1));
   Assert.That(device.TrySetEnabled(module.id,true,out _),Is.True);
   Assert.That(device.Has(LatticeCapability.Minimap),Is.True);
   Assert.That(device.CapacityUsed,Is.EqualTo(2));
   Assert.That(commits,Is.EqualTo(2));
  }

  [Test] public void HardwareLossSuspendsAndRestoresByPriorityWithoutLosingRequests()
  {
   int capacity=6;
   var pack=new ShopModel(new ItemSpec[0]);
   var chart=new LatticeModule{id="chart",starter=true,capacityCost=2,priority=100,capability=LatticeCapability.Minimap,tier=1};
   var scan=new LatticeModule{id="a_scan",starter=true,capacityCost=3,priority=40,kind=LatticeModuleKind.Program};
   var repair=new LatticeModule{id="z_repair",starter=true,capacityCost=3,priority=40,kind=LatticeModuleKind.Program};
   using var device=new LatticeModel(new[]{repair,scan,chart},pack,()=>capacity);
   Assert.That(device.CapacityUsed,Is.EqualTo(5));
   Assert.That(device.Online(scan.id),Is.True);
   Assert.That(device.Online(repair.id),Is.False);
   var desired=device.Capture();
   capacity=4;
   device.Restore(desired,false);
   Assert.That(device.CapacityUsed,Is.EqualTo(2));
   Assert.That(device.Online(chart.id),Is.True);
   Assert.That(device.Enabled(scan.id),Is.True);
   Assert.That(device.Online(scan.id),Is.False);
   Assert.That(device.Status(scan.id),Does.Contain("Needs 1 more capacity"));

   Assert.That(device.TrySetEnabled(scan.id,false,out _),Is.True);
   Assert.That(device.TrySetEnabled(scan.id,true,out var reason),Is.False);
   Assert.That(reason,Does.Contain("Needs 1 more capacity"));
   Assert.That(device.Enabled(scan.id),Is.False);
   capacity=6;
   device.Restore(desired,false);
   Assert.That(device.Online(scan.id),Is.True);
   Assert.That(device.Online(repair.id),Is.False);
  }

  [Test] public void MissingLegacySoftwareRestoresDefaultVerbsWhileExplicitUnloadSurvives()
  {
   var emp=new LatticeModule{id=LatticeModel.EmpPulse,kind=LatticeModuleKind.Program,starter=true,capacityCost=1};
   using var device=new LatticeModel(new[]{emp},null,()=>6);
   const string legacyJson="{\"version\":4,\"credits\":10,\"bermsStep\":\"Complete\"}";
   Assert.That(WardSaveFile.TryParse(legacyJson,out var legacy,out var error),error);
   device.Restore(legacy.lattice,true);
   Assert.That(device.BootSeen,Is.True);
   Assert.That(device.Online(emp.id),Is.True);
   Assert.That(device.TrySetEnabled(emp.id,false,out _),Is.True);
   device.Restore(device.Capture(),true);
   Assert.That(device.Installed(emp.id),Is.True);
   Assert.That(device.Online(emp.id),Is.False);
  }

  [Test] public void StorySoftwareRequiresTheDiscoveredSignalAndIsGrantedOnlyOnce()
  {
   var module=new LatticeModule{id="legacy",requiredDiscovery="signal:identity_conflict",capability=LatticeCapability.LegacySignal,tier=3};
   using var device=new LatticeModel(new[]{module},null,()=>2);
   Assert.That(device.TryInstall(module.id,out _),Is.False);
   Assert.That(device.Discover("signal:identity_conflict"),Is.True);
   Assert.That(device.Discover("signal:identity_conflict"),Is.False);
   Assert.That(device.TryInstall(module.id,out _),Is.True);
   Assert.That(device.TryInstall(module.id,out _),Is.False);
   Assert.That(device.TrySetEnabled(module.id,true,out _),Is.True);
   Assert.That(device.Tier(LatticeCapability.LegacySignal),Is.EqualTo(3));
  }

  [Test] public void HotbarSeparatesProgramsFromPhysicalItemsAndKeepsUnknownBindingsInert()
  {
   var hotbar=new HotbarModel(_=>true,id=>id=="emp");
   Assert.That(hotbar.AssignProgram(1,"emp",out _),Is.False);
   Assert.That(hotbar.AssignProgram(5,"emp",out _),Is.True);
   Assert.That(hotbar.Assign(6,"emp",out _),Is.True);
   Assert.That(hotbar.Swap(5,6),Is.True);
   Assert.That(hotbar.Item(5),Is.EqualTo("emp"));
   Assert.That(hotbar.Program(6),Is.EqualTo("emp"));
   Assert.That(hotbar.Item(6),Is.Null);
   var restored=new HotbarModel();
   restored.Restore(hotbar.Capture());
   Assert.That(restored.Occupied(6),Is.True);
   Assert.That(restored.Program(6),Is.EqualTo("emp"));
   Assert.That(restored.Capture().Single(e=>e.slot==6).kind,Is.EqualTo(HotbarBindingKind.Program));
  }
 }
}
