// Ports of Unity Tests/Editor/CarryMountsTests.cs (on the shipped catalogs, port/data) and the provisions case of
// SurvivalTests.cs (food and water need no pouch).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCarryMounts.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallHotbarModel.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"

#define ASHFALL_CARRY_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCarryTests
{
	inline FName N(const TCHAR* Id) { return FName(Id); }

	/** C# Kit: the shipped catalogs, a pack with 0 credits, a character, and a bar with medkit on 3 and nano cell on 4. */
	struct FKit
	{
		FAutomationTestBase& Test;
		FAshfallCharacterCatalog Characters;
		FAshfallCityCatalog City;
		FAshfallShopModel Pack;
		TUniquePtr<FAshfallCharacterModel> C;
		FName Bar[FAshfallHotbarModel::Slots + 1];
		bool bOk = false;

		explicit FKit(FAutomationTestBase& InTest) : Test(InTest)
		{
			FString Error;
			const bool bChars = FAshfallCharacterCatalog::LoadFile(AshfallTests::PortData(TEXT("character_catalog.json")), Characters, Error);
			Test.TestTrue(*FString::Printf(TEXT("character catalog (%s)"), *Error), bChars);
			const bool bCity = FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), City, Error);
			Test.TestTrue(*FString::Printf(TEXT("city catalog (%s)"), *Error), bCity);
			const bool bPack = Pack.Initialize(City.Items, 0, &Error);
			Test.TestTrue(*FString::Printf(TEXT("pack (%s)"), *Error), bPack);
			C = MakeUnique<FAshfallCharacterModel>(Characters, Pack);
			C->HookPackCapacity();
			Bar[3] = N(TEXT("medkit"));
			Bar[4] = N(TEXT("nano_cell"));
			bOk = bChars && bCity && bPack;
		}

		TFunction<FName(int32)> BarFn() { return [this](int32 S) { return S >= 0 && S <= FAshfallHotbarModel::Slots ? Bar[S] : NAME_None; }; }
		FAshfallCarryReport Report() { return FAshfallCarryMounts::Evaluate(C.Get(), BarFn()); }
		bool Can(int32 Slot, const TCHAR* Id, FString& OutReason) { return FAshfallCarryMounts::CanAssign(C.Get(), BarFn(), Slot, N(Id), OutReason); }
		void Give(const TCHAR* Id, int32 Count = 1)
		{
			FString Why;
			Test.TestTrue(*FString::Printf(TEXT("give %s (%s)"), Id, *Why), Pack.Grant(N(Id), Count, 0, Why));
		}
	};

	inline int32 SocketOfType(const FAshfallCharacterModel& C, const TCHAR* Slot, const TCHAR* Type, int32 Skip = 0)
	{
		const TArray<FAshfallCharacterModificationSocket> Sockets = C.ModificationSockets(Slot);
		for (int32 I = 0; I < Sockets.Num(); ++I)
		{
			if (Sockets[I].Type == Type && Skip-- == 0)
			{
				return I;
			}
		}
		return -1;
	}
}

using namespace AshfallCarryTests;

ASHFALL_CARRY_TEST(FAshfallCarryNewColonistBelt, "Ashfall.CarryMounts.ANewColonistWearsTheWebbingBeltWithAMedPouchAndACellPouch")
{
	FKit K(*this);
	if (!K.bOk) return false;
	TestEqual(TEXT("belt"), K.C->Equipped(TEXT("belt")), N(TEXT("webbing_belt")));
	TestEqual(TEXT("med pouch"), K.C->InstalledModification(TEXT("belt"), 1), N(TEXT("belt_med_pouch")));
	TestEqual(TEXT("cell pouch"), K.C->InstalledModification(TEXT("belt"), 2), N(TEXT("belt_cell_pouch")));
	TestTrue(TEXT("the holster comes with the pistol"), K.C->InstalledModification(TEXT("belt"), 0).IsNone());
	const FAshfallCarryReport R = K.Report();
	TestTrue(TEXT("the default medkit and nano cell ride on the belt"), R.HotbarReady(3) && R.HotbarReady(4));
	TArray<FString> Types;
	for (const FAshfallCarryMount& M : R.Mounts)
	{
		Types.Add(M.Type);
	}
	Types.Sort();
	TestEqual(TEXT("mounts"), Types, TArray<FString>({ TEXT("med_small"), TEXT("nano_small") }));
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarryLargerKits, "Ashfall.CarryMounts.LargerKitsNeedAPackPouchAndEachPouchHoldsOneThing")
{
	FKit K(*this);
	if (!K.bOk) return false;
	FString Why;
	TestFalse(TEXT("trauma kit"), K.Can(5, TEXT("trauma_kit"), Why));
	TestTrue(*FString::Printf(TEXT("IFAK '%s'"), *Why), Why.Contains(TEXT("IFAK pouch")));
	TestFalse(TEXT("the med pouch already holds the medkit"), K.Can(5, TEXT("field_bandage"), Why));
	TestTrue(*FString::Printf(TEXT("already holds '%s'"), *Why), Why.Contains(TEXT("already holds")));
	TestTrue(*FString::Printf(TEXT("replacing the medkit frees the pouch (%s)"), *Why), K.Can(3, TEXT("field_bandage"), Why));
	TestTrue(*FString::Printf(TEXT("moving keeps its pouch (%s)"), *Why), K.Can(5, TEXT("medkit"), Why));
	K.Give(TEXT("warden_patrol_pack"));
	TestTrue(*FString::Printf(TEXT("equip pack (%s)"), *Why), K.C->TryEquip(N(TEXT("warden_patrol_pack")), TEXT("storage"), Why));
	const int32 Molle = SocketOfType(*K.C, TEXT("storage"), TEXT("molle"));
	TestTrue(TEXT("molle socket"), Molle >= 0);
	K.Give(TEXT("molle_ifak_pouch"));
	TestTrue(*FString::Printf(TEXT("fit IFAK (%s)"), *Why), K.C->TryInstallModification(TEXT("storage"), Molle, N(TEXT("molle_ifak_pouch")), Why));
	TestTrue(*FString::Printf(TEXT("trauma kit now (%s)"), *Why), K.Can(5, TEXT("trauma_kit"), Why));
	TestFalse(TEXT("MOLLE pouches do not go on the belt"), K.C->CanInstallModification(TEXT("belt"), 1, N(TEXT("molle_ifak_pouch")), Why));
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarryWeapons, "Ashfall.CarryMounts.WeaponsNeedAHolsterOrASling")
{
	FKit K(*this);
	if (!K.bOk) return false;
	FString Why;
	TestTrue(*FString::Printf(TEXT("pistol (%s)"), *Why), K.C->TryGrantEquipped(N(TEXT("scrap_pistol")), TEXT("secondary"), Why));
	TestFalse(TEXT("a pistol with no holster rides in the pack"), K.Report().WeaponReady(TEXT("secondary")));
	TestEqual(TEXT("needs"), FAshfallCarryMounts::Needs(K.C->Data(), N(TEXT("scrap_pistol"))), FString(TEXT("a holster")));
	TestTrue(*FString::Printf(TEXT("holster (%s)"), *Why), K.C->TryGrantModification(TEXT("belt"), 0, N(TEXT("belt_holster")), Why));
	TestTrue(TEXT("pistol ready"), K.Report().WeaponReady(TEXT("secondary")));
	TestFalse(TEXT("a holster only fits the holster loop"), K.C->TryGrantModification(TEXT("belt"), 1, N(TEXT("belt_holster")), Why));
	for (int32 I = 0; I < 40 && K.C->Skill(TEXT("rifle")) < 20; ++I)
	{
		if (!K.C->TryRaiseSkill(TEXT("rifle"), Why)) break;
	}
	TestTrue(TEXT("enough skill points to train Rifle 20"), K.C->Skill(TEXT("rifle")) >= 20.f);
	TestTrue(*FString::Printf(TEXT("rifle (%s)"), *Why), K.C->TryGrantEquipped(N(TEXT("field_rifle")), TEXT("primary"), Why));
	TestFalse(TEXT("rifle without sling"), K.Report().WeaponReady(TEXT("primary")));
	TestTrue(*FString::Printf(TEXT("sling (%s)"), *Why), K.C->TryGrantEquipped(N(TEXT("rifle_sling")), TEXT("sling"), Why));
	TestTrue(TEXT("rifle ready"), K.Report().WeaponReady(TEXT("primary")));
	const FAshfallCarryReport R = K.Report();
	TestTrue(TEXT("weapons take their own mounts, not the pouches"), R.HotbarReady(3) && R.HotbarReady(4));
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarryReseat, "Ashfall.CarryMounts.PouchesAreReseatedSoMoreFitsAndEarlierSlotsKeepTheirs")
{
	FKit K(*this);
	if (!K.bOk) return false;
	FString Why;
	K.Give(TEXT("warden_patrol_pack"));
	TestTrue(*FString::Printf(TEXT("equip pack (%s)"), *Why), K.C->TryEquip(N(TEXT("warden_patrol_pack")), TEXT("storage"), Why));
	const int32 Molle0 = SocketOfType(*K.C, TEXT("storage"), TEXT("molle"), 0), Molle1 = SocketOfType(*K.C, TEXT("storage"), TEXT("molle"), 1);
	TestTrue(TEXT("two molle sockets"), Molle0 >= 0 && Molle1 >= 0);
	K.Give(TEXT("molle_ifak_pouch"));
	TestTrue(*FString::Printf(TEXT("IFAK (%s)"), *Why), K.C->TryInstallModification(TEXT("storage"), Molle0, N(TEXT("molle_ifak_pouch")), Why));
	TestTrue(*FString::Printf(TEXT("trauma kit (%s)"), *Why), K.Can(5, TEXT("trauma_kit"), Why));
	K.Bar[5] = N(TEXT("trauma_kit"));
	FAshfallCarryReport R = K.Report();
	TestTrue(TEXT("all ready"), R.HotbarReady(3) && R.HotbarReady(4) && R.HotbarReady(5));
	const FAshfallCarryMount* Held5 = R.Held(FAshfallCarryReport::HotbarKey(5));
	const FAshfallCarryMount* Held3 = R.Held(FAshfallCarryReport::HotbarKey(3));
	TestTrue(TEXT("5 in IFAK"), Held5 && Held5->Type == TEXT("med_large"));
	TestTrue(TEXT("3 in med pouch"), Held3 && Held3->Type == TEXT("med_small"));
	TestTrue(*FString::Printf(TEXT("remove belt med pouch (%s)"), *Why), K.C->TryRemoveModification(TEXT("belt"), 1, Why));
	R = K.Report();
	TestTrue(TEXT("3 keeps a pouch"), R.HotbarReady(3));
	TestFalse(TEXT("5 packed away"), R.HotbarReady(5));
	Held3 = R.Held(FAshfallCarryReport::HotbarKey(3));
	TestTrue(TEXT("3 in the IFAK"), Held3 && Held3->SourceItem == N(TEXT("molle_ifak_pouch")));
	K.Give(TEXT("molle_mag_pouch"));
	TestTrue(*FString::Printf(TEXT("mag pouch (%s)"), *Why), K.C->TryInstallModification(TEXT("storage"), Molle1, N(TEXT("molle_mag_pouch")), Why));
	K.Bar[6] = N(TEXT("nano_surge_pack"));
	R = K.Report();
	TestTrue(TEXT("surge pack ready"), R.HotbarReady(6));
	TestEqual(TEXT("a double mag pouch holds two nano items"), R.Mounts.FilterByPredicate([](const FAshfallCarryMount& M) { return M.Type == TEXT("nano_large"); }).Num(), 2);
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarrySaveBelt, "Ashfall.CarryMounts.ASaveWithItsOwnBeltSetupIsRestoredExactly")
{
	FKit K(*this);
	if (!K.bOk) return false;
	FAshfallCharacterState State;
	State.Equipped = { { TEXT("storage"), N(TEXT("field_backpack")), FString() }, { TEXT("belt"), N(TEXT("webbing_belt")), FString() } };
	State.Modifications = { { TEXT("belt"), N(TEXT("belt_holster")), 0 } };
	TestEqual(TEXT("restore"), K.C->Restore(&State).Num(), 0);
	TestEqual(TEXT("holster"), K.C->InstalledModification(TEXT("belt"), 0), N(TEXT("belt_holster")));
	TestTrue(TEXT("the starter pouches are not added to a save that took them off"), K.C->InstalledModification(TEXT("belt"), 1).IsNone());
	FAshfallCharacterState Old;
	Old.Equipped = { { TEXT("storage"), N(TEXT("field_backpack")), FString() } };
	TestEqual(TEXT("restore old"), K.C->Restore(&Old).Num(), 0);
	TestTrue(TEXT("a save from before the belt has none"), K.C->Equipped(TEXT("belt")).IsNone());
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarryEveryItemHasAMount, "Ashfall.CarryMounts.EveryHotbarItemAndWeaponHasAMountThatSomethingProvides")
{
	FKit K(*this);
	if (!K.bOk) return false;
	const FAshfallCharacterCatalog& Data = K.Characters;
	TSet<FString> Provided;
	for (const FAshfallCharacterEquipment& E : Data.Equipment)
	{
		for (const FAshfallCharacterCarryMount& M : E.CarryMounts) Provided.Add(M.Type);
	}
	for (const FAshfallCharacterModification& M : Data.Modifications)
	{
		for (const FAshfallCharacterCarryMount& Mount : M.CarryMounts) Provided.Add(Mount.Type);
	}
	auto AnyProvided = [&Provided](const FAshfallCharacterCarryItem* Row)
	{
		return Row && Row->Mounts.ContainsByPredicate([&Provided](const FString& T) { return Provided.Contains(T); });
	};
	// city.consumables is not in FAshfallCityCatalog yet: read it from the JSON.
	TSharedPtr<FJsonObject> CityJson;
	FString Error;
	TestTrue(TEXT("city json"), AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("city_catalog.json")), CityJson, Error));
	int32 Checked = 0;
	for (const TSharedPtr<FJsonObject>& Consumable : AshfallJson::GetObjectArray(CityJson, TEXT("consumables")))
	{
		if (AshfallJson::GetNumber(Consumable, TEXT("restoreFood")) > 0 || AshfallJson::GetNumber(Consumable, TEXT("restoreWater")) > 0)
		{
			continue;
		}
		const FString Id = AshfallJson::GetString(Consumable, TEXT("itemId"));
		const FAshfallCharacterCarryItem* Row = Data.CarryItem(FName(*Id));
		TestNotNull(*(Id + TEXT(" says which pouch holds it")), Row);
		TestTrue(*Id, AnyProvided(Row));
		++Checked;
	}
	TestTrue(TEXT("some consumables checked"), Checked > 0);
	for (const TCHAR* W : { TEXT("scrap_pistol"), TEXT("field_rifle") })
	{
		TestTrue(W, AnyProvided(Data.CarryItem(N(W))));
	}
	for (const TCHAR* Id : { TEXT("webbing_belt"), TEXT("rifle_sling"), TEXT("warden_patrol_pack"), TEXT("warden_assault_ruck"), TEXT("belt_holster"),
		TEXT("belt_med_pouch"), TEXT("belt_cell_pouch"), TEXT("molle_ifak_pouch"), TEXT("molle_mag_pouch"), TEXT("molle_utility_pouch"), TEXT("pack_rifle_scabbard") })
	{
		TestTrue(*(FString(Id) + TEXT(" is in both catalogs")),
			K.City.FindItem(N(Id)) != nullptr && (Data.FindEquipment(N(Id)) != nullptr || Data.FindModification(N(Id)) != nullptr));
	}
	return true;
}

// SurvivalTests (the CarryMounts assertion of its provisions test).
ASHFALL_CARRY_TEST(FAshfallCarryProvisionsNeedNoPouch, "Ashfall.CarryMounts.ProvisionsNeedNoPouch")
{
	FKit K(*this);
	if (!K.bOk) return false;
	for (const TCHAR* Id : { TEXT("water_flask"), TEXT("clay_water_jug"), TEXT("date_well_dates"), TEXT("karaveen_flatbread"), TEXT("trail_ration") })
	{
		TestFalse(*(FString(Id) + TEXT(" can be eaten or drunk from the hotbar without a pouch")), FAshfallCarryMounts::NeedsMount(&K.Characters, N(Id)));
	}
	return true;
}

ASHFALL_CARRY_TEST(FAshfallCarryLabels, "Ashfall.CarryMounts.MountNamesAndArticles")
{
	TestEqual(TEXT("holster"), FAshfallCarryMounts::Label(TEXT("holster")), FString(TEXT("a holster")));
	TestEqual(TEXT("IFAK"), FAshfallCarryMounts::Label(TEXT("med_large")), FString(TEXT("an IFAK pouch")));
	TestEqual(TEXT("unknown"), FAshfallCarryMounts::Name(TEXT("odd_loop")), FString(TEXT("odd loop")));
	TestEqual(TEXT("empty"), FAshfallCarryMounts::Name(FString()), FString(TEXT("mount")));
	return true;
}

#undef ASHFALL_CARRY_TEST

#endif
