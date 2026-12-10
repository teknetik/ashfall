// Ports of Unity Tests/Editor/LatticeModelTests.cs and PipSceneTests.TrustedLinkWaitsForCapacityAndSurvivesContinue
// (LatticeModel part, against Fixtures/lattice_catalog.json, a hand cut of Resources/LatticeCatalog.asset).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallShopModel.h"

namespace AshfallLatticeTests
{
	inline FAshfallLatticeModule Module(const TCHAR* Id, int32 Cost, int32 Priority = 0, bool bStarter = false,
		EAshfallLatticeModuleKind Kind = EAshfallLatticeModuleKind::Module, EAshfallLatticeCapability Capability = EAshfallLatticeCapability::None, int32 Tier = 0)
	{
		FAshfallLatticeModule M;
		M.Id = Id;
		M.CapacityCost = Cost;
		M.Priority = Priority;
		M.Starter = bStarter;
		M.Kind = Kind;
		M.Capability = Capability;
		M.Tier = Tier;
		return M;
	}
}

using namespace AshfallLatticeTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeChipInstall, "Ashfall.Lattice.ChipInstallationIsAtomicAndNeedsAnExplicitEnable", AshfallTests::Flags)
bool FAshfallLatticeChipInstall::RunTest(const FString& Parameters)
{
	FAshfallShopModel Pack;
	Pack.Initialize({ AshfallTests::Item(TEXT("chart_chip"), TEXT("Chart chip"), 0, 0, 2, 2) }, 20);
	FAshfallLatticeModule Chart = Module(TEXT("chart"), 2, 0, false, EAshfallLatticeModuleKind::Module, EAshfallLatticeCapability::Minimap, 1);
	Chart.ChipItemId = FName(TEXT("chart_chip"));
	FAshfallLatticeModel Device({ Chart }, &Pack, []() { return 6; });
	int32 Commits = 0;
	Device.Changed.AddLambda([&Commits]() { ++Commits; });
	FString Why;
	TestFalse(TEXT("missing"), Device.TryInstall(TEXT("missing"), Why));
	TestTrue(TEXT("install"), Device.TryInstall(Chart.Id, Why));
	TestFalse(TEXT("again"), Device.TryInstall(Chart.Id, Why));
	TestEqual(TEXT("chip used"), Pack.Quantity(FName(TEXT("chart_chip"))), 1);
	TestEqual(TEXT("credits"), Pack.GetCredits(), 20);
	TestTrue(TEXT("installed"), Device.Installed(Chart.Id));
	TestFalse(TEXT("not yet minimap"), Device.Has(EAshfallLatticeCapability::Minimap));
	TestEqual(TEXT("one commit"), Commits, 1);
	TestTrue(TEXT("enable"), Device.TrySetEnabled(Chart.Id, true, Why));
	TestTrue(TEXT("minimap"), Device.Has(EAshfallLatticeCapability::Minimap));
	TestEqual(TEXT("used"), Device.CapacityUsed(), 2);
	TestEqual(TEXT("two commits"), Commits, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeHardwareLoss, "Ashfall.Lattice.HardwareLossSuspendsAndRestoresByPriorityWithoutLosingRequests", AshfallTests::Flags)
bool FAshfallLatticeHardwareLoss::RunTest(const FString& Parameters)
{
	int32 Capacity = 6;
	FAshfallShopModel Pack;
	Pack.Initialize({});
	const FAshfallLatticeModule Chart = Module(TEXT("chart"), 2, 100, true, EAshfallLatticeModuleKind::Module, EAshfallLatticeCapability::Minimap, 1);
	const FAshfallLatticeModule Scan = Module(TEXT("a_scan"), 3, 40, true, EAshfallLatticeModuleKind::Program);
	const FAshfallLatticeModule Repair = Module(TEXT("z_repair"), 3, 40, true, EAshfallLatticeModuleKind::Program);
	FAshfallLatticeModel Device({ Repair, Scan, Chart }, &Pack, [&Capacity]() { return Capacity; });
	TestEqual(TEXT("used"), Device.CapacityUsed(), 5);
	TestTrue(TEXT("scan online"), Device.Online(Scan.Id));
	TestFalse(TEXT("repair offline"), Device.Online(Repair.Id));
	const FAshfallLatticeState Desired = Device.Capture();
	Capacity = 4;
	Device.Restore(&Desired, false);
	TestEqual(TEXT("used 2"), Device.CapacityUsed(), 2);
	TestTrue(TEXT("chart online"), Device.Online(Chart.Id));
	TestTrue(TEXT("scan requested"), Device.Enabled(Scan.Id));
	TestFalse(TEXT("scan suspended"), Device.Online(Scan.Id));
	TestTrue(*FString::Printf(TEXT("status '%s'"), *Device.Status(Scan.Id)), Device.Status(Scan.Id).Contains(TEXT("Needs 1 more capacity")));
	FString Why;
	TestTrue(TEXT("unload"), Device.TrySetEnabled(Scan.Id, false, Why));
	TestFalse(TEXT("reload"), Device.TrySetEnabled(Scan.Id, true, Why));
	TestTrue(*FString::Printf(TEXT("reason '%s'"), *Why), Why.Contains(TEXT("Needs 1 more capacity")));
	TestFalse(TEXT("not requested"), Device.Enabled(Scan.Id));
	Capacity = 6;
	Device.Restore(&Desired, false);
	TestTrue(TEXT("scan back"), Device.Online(Scan.Id));
	TestFalse(TEXT("repair still off"), Device.Online(Repair.Id));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeLegacySoftware, "Ashfall.Lattice.MissingLegacySoftwareRestoresDefaultVerbsWhileExplicitUnloadSurvives", AshfallTests::Flags)
bool FAshfallLatticeLegacySoftware::RunTest(const FString& Parameters)
{
	const FAshfallLatticeModule Emp = Module(FAshfallLatticeModel::EmpPulse, 1, 0, true, EAshfallLatticeModuleKind::Program);
	FAshfallLatticeModel Device({ Emp }, nullptr, []() { return 6; });
	// WardSaveFile.TryParse of a v4 save without "lattice": JsonUtility gives an empty state object.
	TSharedPtr<FJsonObject> Legacy;
	FString Error;
	TestTrue(TEXT("parse"), AshfallJson::ParseObject(TEXT("{\"version\":4,\"credits\":10,\"bermsStep\":\"Complete\"}"), Legacy, Error));
	const FAshfallLatticeState LegacyState = FAshfallLatticeState::FromJson(AshfallJson::GetObject(Legacy, TEXT("lattice")));
	Device.Restore(&LegacyState, true);
	TestTrue(TEXT("boot seen"), Device.BootSeen());
	TestTrue(TEXT("emp online"), Device.Online(Emp.Id));
	FString Why;
	TestTrue(TEXT("unload"), Device.TrySetEnabled(Emp.Id, false, Why));
	const FAshfallLatticeState Captured = Device.Capture();
	Device.Restore(&Captured, true);
	TestTrue(TEXT("installed"), Device.Installed(Emp.Id));
	TestFalse(TEXT("explicit unload survives"), Device.Online(Emp.Id));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeStorySoftware, "Ashfall.Lattice.StorySoftwareRequiresTheDiscoveredSignalAndIsGrantedOnlyOnce", AshfallTests::Flags)
bool FAshfallLatticeStorySoftware::RunTest(const FString& Parameters)
{
	FAshfallLatticeModule Legacy = Module(TEXT("legacy"), 0, 0, false, EAshfallLatticeModuleKind::Module, EAshfallLatticeCapability::LegacySignal, 3);
	Legacy.RequiredDiscovery = TEXT("signal:identity_conflict");
	FAshfallLatticeModel Device({ Legacy }, nullptr, []() { return 2; });
	FString Why;
	TestFalse(TEXT("no signal"), Device.TryInstall(Legacy.Id, Why));
	TestTrue(TEXT("discover"), Device.Discover(TEXT("signal:identity_conflict")));
	TestFalse(TEXT("discover again"), Device.Discover(TEXT("signal:identity_conflict")));
	TestTrue(TEXT("install"), Device.TryInstall(Legacy.Id, Why));
	TestFalse(TEXT("install again"), Device.TryInstall(Legacy.Id, Why));
	TestTrue(TEXT("enable"), Device.TrySetEnabled(Legacy.Id, true, Why));
	TestEqual(TEXT("tier"), Device.Tier(EAshfallLatticeCapability::LegacySignal), 3);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeHotbarPrograms, "Ashfall.Lattice.HotbarSeparatesProgramsFromPhysicalItemsAndKeepsUnknownBindingsInert", AshfallTests::Flags)
bool FAshfallLatticeHotbarPrograms::RunTest(const FString& Parameters)
{
	FAshfallHotbarModel Hotbar([](FName) { return true; }, [](const FString& Id) { return Id == TEXT("emp"); });
	FString Why;
	TestFalse(TEXT("program on 1"), Hotbar.AssignProgram(1, TEXT("emp"), Why));
	TestTrue(TEXT("program on 5"), Hotbar.AssignProgram(5, TEXT("emp"), Why));
	TestTrue(TEXT("item on 6"), Hotbar.Assign(6, FName(TEXT("emp")), Why));
	TestTrue(TEXT("swap"), Hotbar.Swap(5, 6));
	TestEqual(TEXT("item on 5"), Hotbar.Item(5), FName(TEXT("emp")));
	TestEqual(TEXT("program on 6"), Hotbar.Program(6), FString(TEXT("emp")));
	TestTrue(TEXT("no item on 6"), Hotbar.Item(6).IsNone());
	FAshfallHotbarModel Restored;
	const TArray<FAshfallHotbarEntry> Saved = Hotbar.Capture();
	Restored.Restore(&Saved);
	TestTrue(TEXT("6 occupied"), Restored.Occupied(6));
	TestEqual(TEXT("program kept"), Restored.Program(6), FString(TEXT("emp")));
	const FAshfallHotbarEntry* Six = Restored.Capture().FindByPredicate([](const FAshfallHotbarEntry& E) { return E.Slot == 6; });
	TestTrue(TEXT("kind program"), Six && Six->Kind == EAshfallHotbarBindingKind::Program);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticePipLink, "Ashfall.Lattice.TrustedLinkWaitsForCapacityAndSurvivesContinue", AshfallTests::Flags)
bool FAshfallLatticePipLink::RunTest(const FString& Parameters)
{
	FAshfallLatticeCatalog Catalog;
	FString Error;
	if (!TestTrue(*FString::Printf(TEXT("fixture (%s)"), *Error), FAshfallLatticeCatalog::LoadFile(AshfallTests::Fixture(TEXT("lattice_catalog.json")), Catalog, Error)))
	{
		return false;
	}
	// PipRecoveryProgress.Link / .Trusted
	const FAshfallLatticeModule* Link = Catalog.Modules.FindByPredicate([](const FAshfallLatticeModule& M) { return M.Id == TEXT("pip_link"); });
	if (!TestNotNull(TEXT("pip_link"), Link))
	{
		return false;
	}
	TestEqual(TEXT("cost"), Link->CapacityCost, 1);
	const FAshfallLatticeModule Occupied = Module(TEXT("occupied"), 1, 0, true);
	FAshfallLatticeModel Lattice({ Occupied, *Link }, nullptr, []() { return 1; });
	FString Why;
	TestFalse(TEXT("untrusted"), Lattice.TryInstall(Link->Id, Why));
	Lattice.Discover(TEXT("robot:pip:trusted"));
	TestTrue(TEXT("install"), Lattice.TryInstall(Link->Id, Why));
	TestFalse(TEXT("no capacity"), Lattice.TrySetEnabled(Link->Id, true, Why));
	TestTrue(TEXT("occupied online"), Lattice.Online(Occupied.Id));
	Lattice.TrySetEnabled(Occupied.Id, false, Why);
	TestTrue(TEXT("enable link"), Lattice.TrySetEnabled(Link->Id, true, Why));
	const FAshfallLatticeState Saved = Lattice.Capture();
	Lattice.Restore(&Saved, true);
	TestTrue(TEXT("link online"), Lattice.Online(Link->Id));
	TestEqual(TEXT("used"), Lattice.CapacityUsed(), 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeCatalogFixture, "Ashfall.Lattice.CatalogFixtureLoadsAndFollowsCharacterCapacity", AshfallTests::Flags)
bool FAshfallLatticeCatalogFixture::RunTest(const FString& Parameters)
{
	FAshfallLatticeCatalog Catalog;
	FString Error;
	if (!TestTrue(*FString::Printf(TEXT("fixture (%s)"), *Error), FAshfallLatticeCatalog::LoadFile(AshfallTests::Fixture(TEXT("lattice_catalog.json")), Catalog, Error)))
	{
		return false;
	}
	TestEqual(TEXT("modules"), Catalog.Modules.Num(), 8);
	// a character whose wrist core gives 2 latticeCapacity, then an effect adds 1: the device follows Changed
	FAshfallCharacterCatalog Data;
	FAshfallCharacterDerivedStat Capacity;
	Capacity.Id = TEXT("latticeCapacity");
	Capacity.Initial = 2;
	Data.DerivedStats = { Capacity };
	FAshfallShopModel Pack;
	Pack.Initialize({});
	FAshfallCharacterModel Character(Data, Pack);
	FAshfallLatticeModel Device(&Character, &Pack, Catalog);
	TestEqual(TEXT("max 2"), Device.CapacityMax(), 2);
	TestTrue(TEXT("starters installed"), Device.Installed(FAshfallLatticeModel::EmpPulse) && Device.Installed(FAshfallLatticeModel::NanoOvercharge));
	TestEqual(TEXT("emp + overcharge online"), Device.CapacityUsed(), 2);
	const TArray<FAshfallCharacterModifier> Boost = { { TEXT("latticeCapacity"), 1.f, 0.f } };
	Character.SetEffects(TEXT("boost"), &Boost);
	TestEqual(TEXT("max 3"), Device.CapacityMax(), 3);
	TestEqual(TEXT("sensor range"), Device.SensorRange(), 36);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeStarterNanoprograms, "Ashfall.Lattice.StarterNanoprogramsAndHotbarDefaults", AshfallTests::Flags)
bool FAshfallLatticeStarterNanoprograms::RunTest(const FString& Parameters)
{
	FAshfallLatticeCatalog Catalog;
	FString Error;
	if (!TestTrue(*FString::Printf(TEXT("runtime lattice catalog (%s)"), *Error),
		FAshfallLatticeCatalog::LoadFile(AshfallTests::PortData(TEXT("lattice_catalog.json")), Catalog, Error)))
	{
		return false;
	}
	for (const FString& Id : { FAshfallLatticeModel::NanoAegis, FAshfallLatticeModel::NanoMend, FAshfallLatticeModel::NanoSnare })
	{
		const FAshfallLatticeModule* M = Catalog.Modules.FindByPredicate([&Id](const FAshfallLatticeModule& X) { return X.Id == Id; });
		if (!TestNotNull(*Id, M))
		{
			return false;
		}
		TestTrue(TEXT("starter flag"), M->Starter);
		TestEqual(TEXT("program kind"), M->Kind, EAshfallLatticeModuleKind::Program);
		TestEqual(TEXT("1 NCU"), M->CapacityCost, 1);
	}

	FAshfallLatticeModel Device(Catalog.Modules, nullptr, []() { return 6; });
	TestTrue(TEXT("emp online"), Device.Online(FAshfallLatticeModel::EmpPulse));
	TestTrue(TEXT("overcharge online"), Device.Online(FAshfallLatticeModel::NanoOvercharge));
	TestTrue(TEXT("shield online"), Device.Online(FAshfallLatticeModel::NanoAegis));
	TestTrue(TEXT("mend online"), Device.Online(FAshfallLatticeModel::NanoMend));
	TestTrue(TEXT("snare online"), Device.Online(FAshfallLatticeModel::NanoSnare));
	TestEqual(TEXT("5 / 6 NCU used"), Device.CapacityUsed(), 5);

	FAshfallHotbarModel Bar(nullptr, [&Device](const FString& Id) { return Device.Installed(Id); });
	Bar.ResetToDefaults();
	TestEqual(TEXT("slot 8 shield"), Bar.Program(8), FAshfallLatticeModel::NanoAegis);
	TestEqual(TEXT("slot 9 mend"), Bar.Program(9), FAshfallLatticeModel::NanoMend);
	TestEqual(TEXT("slot 10 snare"), Bar.Program(10), FAshfallLatticeModel::NanoSnare);
	TestFalse(TEXT("slot 5 empty"), Bar.Occupied(5));
	TestFalse(TEXT("slot 6 empty"), Bar.Occupied(6));
	TestFalse(TEXT("slot 7 empty"), Bar.Occupied(7));

	// Existing save that already unlocked emp_pulse (explicitly unloaded) and nano_overcharge (loaded),
	// without the newly added starter programs in UnlockedModules.
	FAshfallLatticeState Legacy;
	Legacy.UnlockedModules = { FAshfallLatticeModel::EmpPulse, FAshfallLatticeModel::NanoOvercharge };
	Legacy.LoadedPrograms = { FAshfallLatticeModel::NanoOvercharge };
	Device.Restore(&Legacy, true);
	TestFalse(TEXT("emp stayed unloaded"), Device.Online(FAshfallLatticeModel::EmpPulse));
	TestTrue(TEXT("overcharge stayed loaded"), Device.Online(FAshfallLatticeModel::NanoOvercharge));
	TestTrue(TEXT("new starter shield auto-enabled"), Device.Online(FAshfallLatticeModel::NanoAegis));
	TestTrue(TEXT("new starter mend auto-enabled"), Device.Online(FAshfallLatticeModel::NanoMend));
	TestTrue(TEXT("new starter snare auto-enabled"), Device.Online(FAshfallLatticeModel::NanoSnare));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallLatticeTacticalChipsInstall, "Ashfall.Lattice.TacticalOverrideAndReconDroneInstallFromChips", AshfallTests::Flags)
bool FAshfallLatticeTacticalChipsInstall::RunTest(const FString& Parameters)
{
	FAshfallLatticeCatalog Catalog;
	FString Error;
	if (!TestTrue(*FString::Printf(TEXT("runtime lattice catalog (%s)"), *Error),
		FAshfallLatticeCatalog::LoadFile(AshfallTests::PortData(TEXT("lattice_catalog.json")), Catalog, Error)))
	{
		return false;
	}
	for (const FString& Id : { FAshfallLatticeModel::NanoHijack, FAshfallLatticeModel::ReconDrone })
	{
		const FAshfallLatticeModule* M = Catalog.Modules.FindByPredicate([&Id](const FAshfallLatticeModule& X) { return X.Id == Id; });
		if (!TestNotNull(*Id, M)) return false;
		TestFalse(TEXT("not starter"), M->Starter);
		TestEqual(TEXT("program kind"), M->Kind, EAshfallLatticeModuleKind::Program);
		TestEqual(TEXT("2 NCU"), M->CapacityCost, 2);
	}
	FAshfallShopModel Pack;
	Pack.Initialize({
		AshfallTests::Item(TEXT("hijack_chip"), TEXT("Override Chip"), 0, 10),
		AshfallTests::Item(TEXT("recon_drone_chip"), TEXT("Drone Chip"), 0, 10)
	});
	FAshfallLatticeModel Device(Catalog.Modules, &Pack, []() { return 10; });
	FString Reason;
	TestFalse(TEXT("cannot install hijack without chip"), Device.TryInstall(FAshfallLatticeModel::NanoHijack, Reason));
	TestFalse(TEXT("cannot install drone without chip"), Device.TryInstall(FAshfallLatticeModel::ReconDrone, Reason));
	TestTrue(*Reason, Pack.TryApply({ { FName(TEXT("hijack_chip")), 1 }, { FName(TEXT("recon_drone_chip")), 1 } }, 0, Reason));
	TestTrue(*Reason, Device.TryInstall(FAshfallLatticeModel::NanoHijack, Reason));
	TestTrue(*Reason, Device.TryInstall(FAshfallLatticeModel::ReconDrone, Reason));
	TestTrue(TEXT("hijack installed"), Device.Installed(FAshfallLatticeModel::NanoHijack));
	TestTrue(TEXT("drone installed"), Device.Installed(FAshfallLatticeModel::ReconDrone));
	TestTrue(*Reason, Device.TrySetEnabled(FAshfallLatticeModel::NanoHijack, true, Reason));
	TestTrue(*Reason, Device.TrySetEnabled(FAshfallLatticeModel::ReconDrone, true, Reason));
	TestTrue(TEXT("hijack online"), Device.Online(FAshfallLatticeModel::NanoHijack));
	TestTrue(TEXT("recon drone online"), Device.Online(FAshfallLatticeModel::ReconDrone));
	return true;
}

#endif
