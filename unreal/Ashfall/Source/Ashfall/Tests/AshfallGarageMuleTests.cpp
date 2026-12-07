// Automation tests for East Gate Garage & Modular Mule systems (Ashfall.Garage.*).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "AI/AshfallSmartObjectBridge.h"
#include "Game/AshfallSessionCore.h"
#include "Vehicles/AshfallMuleWorkshop.h"
#include "Vehicles/AshfallVehicleModel.h"
#include "Vehicles/AshfallVehicleRules.h"

#define ASHFALL_GARAGE_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallGarageTests
{
	static TUniquePtr<FAshfallSessionCore> Session(FAutomationTestBase& Test, int32 Credits = 250)
	{
		TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *Error),
			Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
		Core->NewSession(101);
		Core->bStarted = true;
		Core->Shop().Restore(Credits, 0, 0, {});
		Core->Shop().CapacityFailure = nullptr;
		return Core;
	}

	static void Grant(FAutomationTestBase& Test, FAshfallSessionCore& S, const TCHAR* Item, int32 N = 1)
	{
		FString Why;
		Test.TestTrue(*FString::Printf(TEXT("grant %s x%d (%s)"), Item, N, *Why), S.Shop().Grant(Item, N, 0, Why));
	}

	static FAshfallVehicleModel PersonalModel(FAshfallSessionCore& Core)
	{
		FAshfallVehicleModel M;
		M.VehicleId = TEXT("personal_mule");
		M.DisplayName = TEXT("Personal Yard Mule");
		M.Session = &Core;
		M.Restore(nullptr);
		return M;
	}
}

ASHFALL_GARAGE_TEST(FAshfallGarageStarterDefaultsTest, "Ashfall.Garage.StarterDefaultsAndOwnershipGate")
{
	const FAshfallMuleModularState Starter = FAshfallMuleModularState::DefaultPersonalStarter();
	TestTrue(TEXT("starter uses modular mode"), Starter.bUseModular);
	TestFalse(TEXT("starter begins unowned"), Starter.bOwned);
	TestFalse(TEXT("starter not roadworthy initially"), Starter.IsRoadworthy());
	TestEqual(TEXT("starter has 2 wheels installed"), Starter.WheelCountInstalled(), 2);
	TestEqual(TEXT("starter engine burned"), Starter.Engine, FName(TEXT("burned")));
	TestEqual(TEXT("starter power cell none"), Starter.PowerCell, FName(TEXT("none")));
	TestTrue(TEXT("starter hood propped open"), Starter.bHoodOpen);

	const FAshfallMuleModularState Yard = FAshfallMuleModularState::DefaultYardLoaner();
	TestFalse(TEXT("yard loaner keeps modular disabled by default"), Yard.bUseModular);
	TestTrue(TEXT("yard loaner owned"), Yard.bOwned);
	TestTrue(TEXT("yard loaner roadworthy"), Yard.IsRoadworthy());

	TUniquePtr<FAshfallSessionCore> Core = AshfallGarageTests::Session(*this);
	FAshfallVehicleModel M = AshfallGarageTests::PersonalModel(*Core);
	TestFalse(TEXT("personal model unowned on Restore(nullptr)"), M.IsOwned());
	TestFalse(TEXT("personal model not roadworthy"), M.IsRoadworthy());

	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_wheel_stock"), 1);
	FString Msg;
	TestFalse(TEXT("cannot install part while unowned"), M.TryInstallItem(EAshfallMuleSlot::WheelFL, TEXT("mule_wheel_stock"), Msg));
	return true;
}

ASHFALL_GARAGE_TEST(FAshfallGarageModularRebuildAndSwapTest, "Ashfall.Garage.ModularRebuildSwapAndStats")
{
	TUniquePtr<FAshfallSessionCore> Core = AshfallGarageTests::Session(*this);
	FAshfallVehicleModel M = AshfallGarageTests::PersonalModel(*Core);
	M.SetOwned(true);

	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_wheel_stock"), 2);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_drive_controller"), 1);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_power_cassette"), 1);
	AshfallGarageTests::Grant(*this, *Core, TEXT("wound_coil"), 1);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_power_cassette_hc"), 1);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_wheel_allterrain"), 4);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_armor_kit"), 1);
	AshfallGarageTests::Grant(*this, *Core, TEXT("mule_pip_bracket"), 1);

	FString Msg;
	TestTrue(TEXT("install FL wheel"), M.TryInstallItem(EAshfallMuleSlot::WheelFL, TEXT("mule_wheel_stock"), Msg));
	TestTrue(TEXT("install RR wheel"), M.TryInstallItem(EAshfallMuleSlot::WheelRR, TEXT("mule_wheel_stock"), Msg));
	TestFalse(TEXT("still not roadworthy without engine & cassette"), M.IsRoadworthy());
	TestTrue(TEXT("install controller"), M.TryInstallItem(EAshfallMuleSlot::Engine, TEXT("mule_drive_controller"), Msg));
	TestTrue(TEXT("install power cassette"), M.TryInstallItem(EAshfallMuleSlot::PowerCell, TEXT("mule_power_cassette"), Msg));
	TestTrue(TEXT("personal mule becomes roadworthy once 4 wheels + controller + cell fitted"), M.IsRoadworthy());

	const float BaseCap = M.FuelCapacity();
	const float BaseSpeed = M.ForwardSpeedLimit();
	const float BaseGrip = M.GripMultiplier();
	const float BaseTorque = M.TorqueMultiplier();

	TestTrue(TEXT("swap engine to wound_coil tuned controller"), M.TryInstallItem(EAshfallMuleSlot::Engine, TEXT("wound_coil"), Msg));
	TestEqual(TEXT("old controller returned to pack on swap"), Core->Shop().Quantity(TEXT("mule_drive_controller")), 1);
	TestTrue(TEXT("tuned controller increases speed & torque"), M.ForwardSpeedLimit() > BaseSpeed && M.TorqueMultiplier() > BaseTorque);

	TestTrue(TEXT("swap power cassette to high-cap"), M.TryInstallItem(EAshfallMuleSlot::PowerCell, TEXT("mule_power_cassette_hc"), Msg));
	TestEqual(TEXT("old standard cassette refunded on swap"), Core->Shop().Quantity(TEXT("mule_power_cassette")), 1);
	TestTrue(TEXT("high-cap cassette adds range"), M.FuelCapacity() > BaseCap);

	TestTrue(TEXT("upgrade all 4 wheels to all-terrain"),
		M.TryInstallItem(EAshfallMuleSlot::WheelFL, TEXT("mule_wheel_allterrain"), Msg)
		&& M.TryInstallItem(EAshfallMuleSlot::WheelFR, TEXT("mule_wheel_allterrain"), Msg)
		&& M.TryInstallItem(EAshfallMuleSlot::WheelRL, TEXT("mule_wheel_allterrain"), Msg)
		&& M.TryInstallItem(EAshfallMuleSlot::WheelRR, TEXT("mule_wheel_allterrain"), Msg));
	TestTrue(TEXT("all-terrain tires raise grip multiplier"), M.GripMultiplier() > BaseGrip);

	TestTrue(TEXT("install armor kit"), M.TryInstallItem(EAshfallMuleSlot::Armor, TEXT("mule_armor_kit"), Msg));
	M.ApplyImpact(10.f, 5.f);
	const float ArmorCond = M.Condition();
	TestTrue(TEXT("armor kit limits collision damage"), ArmorCond > 90.f);

	TestTrue(TEXT("install Pip bracket"), M.TryInstallItem(EAshfallMuleSlot::PipMount, TEXT("mule_pip_bracket"), Msg));
	TestTrue(TEXT("HasPipBracket is true"), M.HasPipBracket());

	const FAshfallVehicleState Captured = M.Capture(FVector(65, 0, -14), 180.f);
	const FAshfallVehicleState Reloaded = FAshfallVehicleState::FromJson(Captured.ToJson());
	TestTrue(TEXT("modular JSON round-trip preserves state"), Reloaded.Modular.IsSet() && Reloaded.Modular->IsRoadworthy());
	TestEqual(TEXT("modular JSON preserves armor"), Reloaded.Modular->Armor, FName(TEXT("scrap_armor")));
	TestEqual(TEXT("modular JSON preserves pip bracket"), Reloaded.Modular->PipMount, FName(TEXT("pip_bracket")));

	TestTrue(TEXT("remove armor kit returns item"), M.TryRemovePart(EAshfallMuleSlot::Armor, Msg));
	TestEqual(TEXT("armor kit refunded in pack"), Core->Shop().Quantity(TEXT("mule_armor_kit")), 1);
	return true;
}

ASHFALL_GARAGE_TEST(FAshfallGarageMissionChainAndActivitiesTest, "Ashfall.Garage.MissionsAndIndustrialActivities")
{
	TUniquePtr<FAshfallSessionCore> Core = AshfallGarageTests::Session(*this);
	FAshfallVehicleModel Personal = AshfallGarageTests::PersonalModel(*Core);
	FAshfallMuleWorkshop Workshop(*Core, Personal);

	TArray<FAshfallMission> Missions;
	Workshop.AddGarageMissions(Missions, &Personal);
	TestEqual(TEXT("initial unowned state exposes only garage:intro"), Missions.Num(), 1);
	TestEqual(TEXT("stage 1 id"), Missions[0].Id, FString(TEXT("garage:intro")));

	Core->SetFlag(TEXT("garage:kess_met"));
	Core->SetFlag(TEXT("garage:mule_owned"));
	Personal.SetOwned(true);
	Missions.Reset();
	Workshop.AddGarageMissions(Missions, &Personal);
	TestEqual(TEXT("owned unlocks garage:roadworthy"), Missions.Num(), 2);
	TestEqual(TEXT("stage 2 id"), Missions[1].Id, FString(TEXT("garage:roadworthy")));

	Core->SetFlag(TEXT("garage:test_drive_done"));
	Missions.Reset();
	Workshop.AddGarageMissions(Missions, &Personal);
	TestEqual(TEXT("test drive unlocks garage:outfitting & garage:shakedown"), Missions.Num(), 4);
	TestEqual(TEXT("stage 3 id"), Missions[2].Id, FString(TEXT("garage:outfitting")));
	TestEqual(TEXT("stage 4 id"), Missions[3].Id, FString(TEXT("garage:shakedown")));

	TestEqual(TEXT("WeldStation display name"), FAshfallSmartObjectMath::ActivityDisplayName(EAshfallSmartActivity::WeldStation), FString(TEXT("Welding")));
	TestEqual(TEXT("BenchFabricate display name"), FAshfallSmartObjectMath::ActivityDisplayName(EAshfallSmartActivity::BenchFabricate), FString(TEXT("Bench Fabrication")));
	const float ClearWeld = FAshfallSmartObjectMath::ComputeActivityWeight(EAshfallSmartActivity::WeldStation, 1.f, false);
	const float StormWeld = FAshfallSmartObjectMath::ComputeActivityWeight(EAshfallSmartActivity::WeldStation, 1.f, true);
	TestTrue(TEXT("sheltered industrial bay stations gain storm weight"), StormWeld > ClearWeld);
	return true;
}

#endif
