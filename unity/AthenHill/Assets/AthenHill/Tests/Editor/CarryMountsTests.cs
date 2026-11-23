using System.Linq;
using NUnit.Framework;
using UnityEditor;
namespace AthenHill.Tests
{
 /// 22 Nov 2026 back loadout (art/back_loadout_20261122): a weapon is drawn and a hotbar item used only from a holster,
 /// sling, belt pouch or MOLLE pouch that holds it, on the shipped catalogs.
 public class CarryMountsTests
 {
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CharacterCatalog Characters()=>AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
  sealed class Kit
  {
   public ShopModel pack;public CharacterModel c;public string[] bar=new string[HotbarModel.Slots+1];
   public Kit(){pack=new ShopModel(City().items,0);c=new CharacterModel(Characters(),pack);pack.CapacityFailure=c.CapacityFailure;bar[3]="medkit";bar[4]="nano_cell";}
   public CarryReport Report=>CarryMounts.Evaluate(c,s=>bar[s]);
   public bool Can(int slot,string id,out string reason)=>CarryMounts.CanAssign(c,s=>bar[s],slot,id,out reason);
   public void Give(string id,int n=1)=>Assert.That(pack.Grant(id,n,0,out var r),r);
  }

  [Test] public void ANewColonistWearsTheWebbingBeltWithAMedPouchAndACellPouch()
  {
   var k=new Kit();
   Assert.That(k.c.Equipped("belt"),Is.EqualTo("webbing_belt"));
   Assert.That(k.c.InstalledModification("belt",1),Is.EqualTo("belt_med_pouch"));Assert.That(k.c.InstalledModification("belt",2),Is.EqualTo("belt_cell_pouch"));
   Assert.That(k.c.InstalledModification("belt",0),Is.Null,"the holster comes with the pistol");
   var r=k.Report;
   Assert.That(r.HotbarReady(3)&&r.HotbarReady(4),"the default medkit and nano cell ride on the belt");
   Assert.That(r.Mounts.Select(m=>m.type),Is.EquivalentTo(new[]{"med_small","nano_small"}));
  }

  [Test] public void LargerKitsNeedAPackPouchAndEachPouchHoldsOneThing()
  {
   var k=new Kit();
   Assert.That(k.Can(5,"trauma_kit",out var reason),Is.False);Assert.That(reason,Does.Contain("IFAK pouch"));
   Assert.That(k.Can(5,"field_bandage",out reason),Is.False,"the med pouch already holds the medkit");Assert.That(reason,Does.Contain("already holds"));
   Assert.That(k.Can(3,"field_bandage",out reason),reason,"replacing the medkit on its own slot frees the pouch");
   Assert.That(k.Can(5,"medkit",out reason),reason,"moving an item between slots keeps its pouch");
   // the Warden patrol pack with an IFAK pouch on its MOLLE webbing
   k.Give("warden_patrol_pack");Assert.That(k.c.TryEquip("warden_patrol_pack","storage",out reason),reason);
   int molle=k.c.ModificationSockets("storage").ToList().FindIndex(s=>s.type=="molle");Assert.That(molle,Is.GreaterThanOrEqualTo(0));
   k.Give("molle_ifak_pouch");Assert.That(k.c.TryInstallModification("storage",molle,"molle_ifak_pouch",out reason),reason);
   Assert.That(k.Can(5,"trauma_kit",out reason),reason);
   Assert.That(k.c.CanInstallModification("belt",1,"molle_ifak_pouch",out _),Is.False,"MOLLE pouches do not go on the belt");
  }

  [Test] public void WeaponsNeedAHolsterOrASling()
  {
   var k=new Kit();
   Assert.That(k.c.TryGrantEquipped("scrap_pistol","secondary",out var reason),reason);
   Assert.That(k.Report.WeaponReady("secondary"),Is.False,"a pistol with no holster rides in the pack");
   Assert.That(CarryMounts.Needs(k.c.Data,"scrap_pistol"),Is.EqualTo("a holster"));
   Assert.That(k.c.TryGrantModification("belt",0,"belt_holster",out reason),reason);
   Assert.That(k.Report.WeaponReady("secondary"));
   Assert.That(k.c.TryGrantModification("belt",1,"belt_holster",out _),Is.False,"a holster only fits the holster loop");
   for(int i=0;i<40&&k.c.Skill("rifle")<20;i++)if(!k.c.TryRaiseSkill("rifle",out _))break;  // the rifle needs Rifle 20
   Assert.That(k.c.Skill("rifle"),Is.GreaterThanOrEqualTo(20f),"enough skill points to train Rifle 20");
   Assert.That(k.c.TryGrantEquipped("field_rifle","primary",out reason),reason);
   Assert.That(k.Report.WeaponReady("primary"),Is.False);
   Assert.That(k.c.TryGrantEquipped("rifle_sling","sling",out reason),reason);
   Assert.That(k.Report.WeaponReady("primary"));
   Assert.That(k.Report.HotbarReady(3)&&k.Report.HotbarReady(4),"weapons take their own mounts, not the pouches");
  }

  [Test] public void PouchesAreReseatedSoMoreFitsAndEarlierSlotsKeepTheirs()
  {
   var k=new Kit();
   k.Give("warden_patrol_pack");Assert.That(k.c.TryEquip("warden_patrol_pack","storage",out var reason),reason);
   var sockets=k.c.ModificationSockets("storage").Select((s,i)=>(s,i)).Where(x=>x.s.type=="molle").Select(x=>x.i).ToArray();
   k.Give("molle_ifak_pouch");Assert.That(k.c.TryInstallModification("storage",sockets[0],"molle_ifak_pouch",out reason),reason);
   // the medkit can ride in either pouch; the trauma kit only in the IFAK: both fit
   Assert.That(k.Can(5,"trauma_kit",out reason),reason);k.bar[5]="trauma_kit";
   var r=k.Report;Assert.That(r.HotbarReady(3)&&r.HotbarReady(4)&&r.HotbarReady(5));
   Assert.That(r.Held[CarryReport.HotbarKey(5)].type,Is.EqualTo("med_large"));Assert.That(r.Held[CarryReport.HotbarKey(3)].type,Is.EqualTo("med_small"));
   // take the belt med pouch off: slot 3 (earlier) keeps a pouch by taking the IFAK; the trauma kit on 5 is packed away
   Assert.That(k.c.TryRemoveModification("belt",1,out reason),reason);
   r=k.Report;Assert.That(r.HotbarReady(3));Assert.That(r.HotbarReady(5),Is.False);
   Assert.That(r.Held[CarryReport.HotbarKey(3)].sourceItem,Is.EqualTo("molle_ifak_pouch"));
   // a double mag pouch holds two nano items
   k.Give("molle_mag_pouch");Assert.That(k.c.TryInstallModification("storage",sockets[1],"molle_mag_pouch",out reason),reason);
   k.bar[6]="nano_surge_pack";Assert.That(k.Report.HotbarReady(6));
   Assert.That(k.Report.Mounts.Count(m=>m.type=="nano_large"),Is.EqualTo(2));
  }

  [Test] public void ASaveWithItsOwnBeltSetupIsRestoredExactly()
  {
   var k=new Kit();
   var state=new CharacterState{equipped=new[]{new SlotEntry{slot="storage",itemId="field_backpack"},new SlotEntry{slot="belt",itemId="webbing_belt"}},
    modifications=new[]{new CharacterModificationEntry{slot="belt",socketIndex=0,itemId="belt_holster"}}};
   Assert.That(k.c.Restore(state),Is.Empty);
   Assert.That(k.c.InstalledModification("belt",0),Is.EqualTo("belt_holster"));
   Assert.That(k.c.InstalledModification("belt",1),Is.Null,"the starter pouches are not added to a save that took them off");
   var old=new CharacterState{equipped=new[]{new SlotEntry{slot="storage",itemId="field_backpack"}}};
   Assert.That(k.c.Restore(old),Is.Empty);Assert.That(k.c.Equipped("belt"),Is.Null,"a save from before the belt has none (old saves are not migrated)");
  }

  [Test] public void EveryHotbarItemAndWeaponHasAMountThatSomethingProvides()
  {
   var data=Characters();var city=City();
   var provided=data.equipment.SelectMany(e=>e.carryMounts??new CharacterCarryMount[0]).Concat(data.modifications.SelectMany(m=>m.carryMounts??new CharacterCarryMount[0])).Select(m=>m.type).ToHashSet();
   // 23 Nov 2026 (survival): food and water ride in the pack and need no pouch until something provides the
   // canteen and ration pouch mounts; SurvivalTests checks they stay mount-free.
   foreach(var c in city.consumables.Where(x=>x.restoreFood<=0&&x.restoreWater<=0))
   {
    var row=data.CarryItem(c.itemId);Assert.That(row,Is.Not.Null,c.itemId+" says which pouch holds it");
    Assert.That(row.mounts.Any(provided.Contains),c.itemId);
   }
   foreach(var w in new[]{"scrap_pistol","field_rifle"})Assert.That(data.CarryItem(w).mounts.Any(provided.Contains),w);
   foreach(var id in new[]{"webbing_belt","rifle_sling","warden_patrol_pack","warden_assault_ruck","belt_holster","belt_med_pouch","belt_cell_pouch","molle_ifak_pouch","molle_mag_pouch","molle_utility_pouch","pack_rifle_scabbard"})
    Assert.That(city.items.Any(i=>i.id==id)&&(data.Equipment(id)!=null||data.Modification(id)!=null),id+" is in both catalogs");
  }
 }
}
