// Ashfall.Ui.StationSession*: the three session-core pieces the station screens needed (stations agent, 2 Dec 2026):
// the menu summary's date (it printed "saved e b 05:18"), the magazine shelf's download (C# GameSession.BuyMagazine:
// its refusals and the schematics it teaches) and the craft timer driven from the session tick (C# CraftingSession:
// a timed craft completes at the bench and stops, using nothing, when the bench is left).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallSessionCore.h"
#include "HAL/FileManager.h"
#include "Misc/Guid.h"

namespace AshfallUiStationSessionTests
{
	struct FRig
	{
		FString Folder = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
		TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
		bool bLoaded = false;
		FRig()
		{
			IFileManager::Get().MakeDirectory(*Folder, true);
			FString Error;
			bLoaded = Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error);
			if (bLoaded)
			{
				Core->NewSession(1729);
				Core->Crafting()->HandsOnAvailable = [](const FString&) { return false; };
				Core->SaveDirectory = Folder;
			}
		}
		~FRig() { IFileManager::Get().DeleteDirectory(*Folder, false, true); }
	};
}

using namespace AshfallUiStationSessionTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationSessionDate, "Ashfall.Ui.StationSessionSummaryDateReadsDayAndMonth", AshfallTests::Flags)
bool FAshfallUiStationSessionDate::RunTest(const FString& Parameters)
{
	TestEqualSensitive(TEXT("2 Dec 05:18"), FAshfallSessionCore::SavedWhen(FDateTime(2026, 12, 2, 5, 18)), FString(TEXT("2 Dec 05:18")));
	TestEqualSensitive(TEXT("two-digit day"), FAshfallSessionCore::SavedWhen(FDateTime(2026, 11, 28, 23, 4)), FString(TEXT("28 Nov 23:04")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationSessionMagazine, "Ashfall.Ui.StationSessionMagazineDownloadTeachesSchematicsOnce", AshfallTests::Flags)
bool FAshfallUiStationSessionMagazine::RunTest(const FString& Parameters)
{
	FRig R;
	if (!TestTrue(TEXT("data loads"), R.bLoaded)) { return false; }
	FAshfallSessionCore& Core = *R.Core;
	const FName Mag(TEXT("mag_packcraft_12"));
	const FAshfallItemSpec* Spec = Core.Shop().Spec(Mag);
	if (!TestNotNull(TEXT("a magazine in the catalogue"), Spec)) { return false; }
	FAshfallShopProfile Supply;
	Supply.bMagazines = true;
	FAshfallShopProfile General;
	FString Message;
	TestFalse(TEXT("a counter without a shelf"), Core.BuyMagazine(Mag, General, TEXT("Mira"), Message));
	TestEqualSensitive(TEXT("no shelf"), Message, FString(TEXT("Mira has no magazine shelf.")));
	FString Why;
	// Field Supply magazines are priced 3x (mag_packcraft_12 = 54 cr, mag_nanoweave_monthly = 120 cr); ensure enough credits for the issue under test while staying below the dearer issue.
	if (Core.Shop().GetCredits() < Spec->BuyPrice)
	{
		TestTrue(TEXT("grant magazine fare"), Core.Shop().Grant(NAME_None, 0, Spec->BuyPrice - Core.Shop().GetCredits() + 5, Why));
	}
	const int32 Before = Core.Shop().GetCredits();
	TestTrue(TEXT("affordable for test"), Before >= Spec->BuyPrice);
	const int32 Taught = Core.Crafting()->MagazineRecipes(Mag).Num();
	TestTrue(TEXT("downloads"), Core.BuyMagazine(Mag, Supply, TEXT("Tamsin"), Message));
	TestEqual(TEXT("costs its price"), Core.Shop().GetCredits(), Before - Spec->BuyPrice);
	TestTrue(TEXT("owned"), Core.Crafting()->OwnsMagazine(Mag));
	TestTrue(TEXT("teaches something"), Taught > 0);
	TestTrue(TEXT("download text"), Message.StartsWith(FString::Printf(TEXT("Downloaded %s for %d credits."), *Spec->Name, Spec->BuyPrice)));
	const FName Dear(TEXT("mag_nanoweave_monthly"));
	if (const FAshfallItemSpec* DearSpec = Core.Shop().Spec(Dear))
	{
		TestFalse(TEXT("too few credits"), Core.BuyMagazine(Dear, Supply, TEXT("Tamsin"), Message));
		TestTrue(TEXT("says how many more"), Message.StartsWith(FString::Printf(TEXT("You need %d more credits"), DearSpec->BuyPrice - Core.Shop().GetCredits())) || Message.Contains(TEXT("nothing your field slate")));
	}
	TestFalse(TEXT("only once"), Core.BuyMagazine(Mag, Supply, TEXT("Tamsin"), Message));
	TestTrue(TEXT("already on the slate"), Message.Contains(TEXT("already on your field slate")));
	TestEqual(TEXT("nothing charged twice"), Core.Shop().GetCredits(), Before - Spec->BuyPrice);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiStationSessionTimer, "Ashfall.Ui.StationSessionTickDrivesTheCraftTimer", AshfallTests::Flags)
bool FAshfallUiStationSessionTimer::RunTest(const FString& Parameters)
{
	FRig R;
	if (!TestTrue(TEXT("data loads"), R.bLoaded)) { return false; }
	FAshfallSessionCore& Core = *R.Core;
	const FString Recipe = TEXT("recipe_pack_side_pouches");
	FString Why;
	Core.Crafting()->Unlock(Recipe);
	Core.Shop().Grant(TEXT("strap_webbing"), 4, 0, Why);
	Core.Shop().Grant(TEXT("rivet_stock"), 2, 0, Why);
	const int32 Webbing = Core.Shop().Quantity(TEXT("strap_webbing"));
	TestTrue(TEXT("starts"), Core.CraftTimer()->Craft(Recipe, TEXT("station_field_fabricator"), TEXT("Salvage workbench"), Core.Now(), Why));
	TestNotNull(TEXT("a job runs"), Core.Crafting()->Job());
	Core.Tick(1.f, false);
	Core.DriveCraftTimer(true, false);
	TestNotNull(TEXT("still running at the bench"), Core.Crafting()->Job());
	Core.DriveCraftTimer(false, false);
	TestNull(TEXT("leaving the bench stops it"), Core.Crafting()->Job());
	TestEqual(TEXT("nothing used"), Core.Shop().Quantity(TEXT("strap_webbing")), Webbing);
	TestTrue(TEXT("starts again"), Core.CraftTimer()->Craft(Recipe, TEXT("station_field_fabricator"), TEXT("Salvage workbench"), Core.Now(), Why));
	for (int32 I = 0; I < 40; ++I)
	{
		Core.Tick(0.25f, false);
		Core.DriveCraftTimer(true, false);
	}
	TestNull(TEXT("done"), Core.Crafting()->Job());
	TestEqual(TEXT("parts used"), Core.Shop().Quantity(TEXT("strap_webbing")), Webbing - 2);
	TestTrue(TEXT("made"), Core.Shop().Quantity(TEXT("pack_side_pouches")) >= 1);
	return true;
}

#endif
