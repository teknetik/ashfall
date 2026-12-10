// Automation tests covering scrap sell pricing (5-20 cr), profession-aligned trader pricing,
// floating combat numbers, third-person MetaHuman weapon mount, and persistent save migration.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Save/AshfallSaveFile.h"
#include "UI/Stations/AshfallStationModels.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallGameplayScrapAndProfessionPricingTest, "Ashfall.Shop.ScrapPricesAndProfessionPricing", AshfallTests::Flags)
bool FAshfallGameplayScrapAndProfessionPricingTest::RunTest(const FString& Parameters)
{
	FAshfallCityCatalog City;
	FString Error;
	if (!TestTrue(TEXT("city_catalog.json loads"), FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), City, Error)))
	{
		return false;
	}

	FAshfallNpcDefinition Mira, Brann, Kess, Tamsin, Nadje;
	TestTrue(TEXT("npc_mira.json"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_mira.json")), Mira, Error));
	TestTrue(TEXT("npc_brann.json"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_brann.json")), Brann, Error));
	TestTrue(TEXT("npc_kess.json"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_kess.json")), Kess, Error));
	TestTrue(TEXT("npc_tamsin.json"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_tamsin.json")), Tamsin, Error));
	TestTrue(TEXT("npc_nadje.json"), FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::PortData(TEXT("npc_nadje.json")), Nadje, Error));

	const TArray<const TCHAR*> ScrapIds = {
		TEXT("scrap_alloy"), TEXT("nanite_residue"), TEXT("copper_filament"), TEXT("scrap_coil"),
		TEXT("strap_webbing"), TEXT("rivet_stock"), TEXT("hound_meat"), TEXT("padded_liner"),
		TEXT("droid_servo_damaged"), TEXT("micro_capacitor"), TEXT("optic_lens_cracked"), TEXT("mule_stator_core")
	};
	const FAshfallShopProfile* Traders[] = { &Mira.Shop, &Brann.Shop, &Kess.Shop, &Tamsin.Shop, &Nadje.Shop };

	for (const TCHAR* Id : ScrapIds)
	{
		const FAshfallItemSpec* Item = City.FindItem(FName(Id));
		if (!TestNotNull(Id, Item)) continue;
		for (const FAshfallShopProfile* Shop : Traders)
		{
			if (!FAshfallMerchantStock::CanSell(*Item, *Shop)) continue;
			const int32 Sell = FAshfallMerchantStock::Price(*Item, *Shop, true);
			TestTrue(FString::Printf(TEXT("%s sells for 5-20 at %s (got %d)"), Id, *Shop->Title, Sell), Sell >= 5 && Sell <= 20);
			if (FAshfallMerchantStock::CanBuy(*Item, *Shop))
			{
				const int32 Buy = FAshfallMerchantStock::Price(*Item, *Shop, false);
				TestTrue(FString::Printf(TEXT("no arbitrage on %s at %s (sell=%d buy=%d)"), Id, *Shop->Title, Sell, Buy), Sell < Buy);
			}
		}
	}

	auto PriceAt = [&](const FName& Id, const FAshfallShopProfile& Profile, bool bSell) -> int32
	{
		const FAshfallItemSpec* Spec = City.FindItem(Id);
		return Spec ? FAshfallMerchantStock::Price(*Spec, Profile, bSell) : -1;
	};

	// Brann specializes in salvage & crafting parts
	TestTrue(TEXT("Brann pays more for scrap_alloy than Mira"), PriceAt(TEXT("scrap_alloy"), Brann.Shop, true) > PriceAt(TEXT("scrap_alloy"), Mira.Shop, true));
	TestTrue(TEXT("Brann pays more for droid_servo_damaged than Mira"), PriceAt(TEXT("droid_servo_damaged"), Brann.Shop, true) > PriceAt(TEXT("droid_servo_damaged"), Mira.Shop, true));
	TestTrue(TEXT("Brann sells droid_servo_damaged cheaper than Mira"), PriceAt(TEXT("droid_servo_damaged"), Brann.Shop, false) < PriceAt(TEXT("droid_servo_damaged"), Mira.Shop, false));
	TestTrue(TEXT("Brann specialist rate flag on salvage"), FAshfallMerchantStock::HasSpecialistRate(*City.FindItem(TEXT("scrap_alloy")), Brann.Shop, true));

	// Kess specializes in Mule & mechanical components
	TestTrue(TEXT("Kess pays more for mule_stator_core than Mira"), PriceAt(TEXT("mule_stator_core"), Kess.Shop, true) > PriceAt(TEXT("mule_stator_core"), Mira.Shop, true));
	TestTrue(TEXT("Kess pays more for micro_capacitor than Mira"), PriceAt(TEXT("micro_capacitor"), Kess.Shop, true) > PriceAt(TEXT("micro_capacitor"), Mira.Shop, true));

	// Tamsin specializes in field supplies & nanites
	TestTrue(TEXT("Tamsin pays more for medkit than Mira"), PriceAt(TEXT("medkit"), Tamsin.Shop, true) > PriceAt(TEXT("medkit"), Mira.Shop, true));
	TestTrue(TEXT("Tamsin sells medkit cheaper than Mira"), PriceAt(TEXT("medkit"), Tamsin.Shop, false) < PriceAt(TEXT("medkit"), Mira.Shop, false));
	TestTrue(TEXT("Tamsin buys nanite_residue"), FAshfallMerchantStock::CanSell(*City.FindItem(TEXT("nanite_residue")), Tamsin.Shop));

	// Nadje specializes in provisions & meat
	TestTrue(TEXT("Nadje pays more for water_flask than Mira"), PriceAt(TEXT("water_flask"), Nadje.Shop, true) > PriceAt(TEXT("water_flask"), Mira.Shop, true));
	TestTrue(TEXT("Nadje sells water_flask cheaper than Mira"), PriceAt(TEXT("water_flask"), Nadje.Shop, false) < PriceAt(TEXT("water_flask"), Mira.Shop, false));
	TestTrue(TEXT("Nadje buys hound_meat"), FAshfallMerchantStock::CanSell(*City.FindItem(TEXT("hound_meat")), Nadje.Shop));

	// FAshfallShopModel honors UnitPriceOverride
	FAshfallShopModel Pack;
	Pack.Initialize(City.Items, 100);
	FString Msg;
	TestTrue(TEXT("grant alloy"), Pack.Grant(TEXT("scrap_alloy"), 2, 0, Msg));
	const int32 BrannPrice = PriceAt(TEXT("scrap_alloy"), Brann.Shop, true);
	TestTrue(TEXT("sell alloy at Brann override"), Pack.Sell(TEXT("scrap_alloy"), 2, Msg, BrannPrice));
	TestEqual(TEXT("credits match Brann price x2"), Pack.GetCredits(), 100 + BrannPrice * 2);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallGameplayThirdPersonWeaponMountTest, "Ashfall.Combat.ThirdPersonMetaHumanWeaponMount", AshfallTests::Flags)
bool FAshfallGameplayThirdPersonWeaponMountTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* PilotMesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!TestNotNull(TEXT("MetaHuman Pilot body mesh loads"), PilotMesh))
	{
		return false;
	}

	USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage(), NAME_None, RF_Transient);
	SkelComp->SetSkeletalMesh(PilotMesh);

	FName AttachBone;
	FTransform HolderRel;
	const FTransform LegacyDummy(FRotator(10.0, 20.0, 30.0), FVector(0.4, 7.6, -0.9), FVector(1.043));
	const bool bResolved = UAshfallPlayerCombat::ResolveThirdPersonWeaponMount(
		SkelComp, FName(TEXT("RightHand")), false, LegacyDummy, AttachBone, HolderRel);
	TestTrue(TEXT("weapon mount resolves on MetaHuman skeleton"), bResolved);
	TestEqual(TEXT("resolves to hand_r instead of missing RightHand"), AttachBone, FName(TEXT("hand_r")));

	// Verify hand_r reference pose is at hand height (not ankle height near Z=0)
	const int32 HandIdx = SkelComp->GetBoneIndex(AttachBone);
	TestTrue(TEXT("hand_r bone index valid"), HandIdx != INDEX_NONE);
	if (HandIdx != INDEX_NONE)
	{
		const FTransform HandRefCS(PilotMesh->GetComposedRefPoseMatrix(AttachBone));
		TestTrue(FString::Printf(TEXT("hand_r ref Z > 60 cm (got %.1f)"), HandRefCS.GetLocation().Z), HandRefCS.GetLocation().Z > 60.0);
	}

	// Verify Holder +Y (barrel forward) maps along hand_r -X (fingers)
	const FVector BarrelInHand = HolderRel.TransformVectorNoScale(FVector(0.0, 1.0, 0.0));
	TestTrue(TEXT("pistol barrel points along hand_r -X fingers"), BarrelInHand.X < -0.95);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallGameplayFloatingCombatNumbersTest, "Ashfall.Combat.FloatingCombatNumbersBroadcast", AshfallTests::Flags)
bool FAshfallGameplayFloatingCombatNumbersTest::RunTest(const FString& Parameters)
{
	TArray<FAshfallCombatNumberEvent> Captured;
	FDelegateHandle Handle = UAshfallHealthComponent::OnCombatNumber().AddLambda([&Captured](const FAshfallCombatNumberEvent& Ev)
	{
		Captured.Add(Ev);
	});

	for (const EAshfallCombatNumberKind Kind : {
		EAshfallCombatNumberKind::EnemyDamage,
		EAshfallCombatNumberKind::EnemyCritical,
		EAshfallCombatNumberKind::PlayerDamage,
		EAshfallCombatNumberKind::PlayerHeal })
	{
		FAshfallCombatNumberEvent Ev;
		Ev.WorldLocation = FVector(100.0, 200.0, 180.0);
		Ev.Amount = 24.f;
		Ev.Kind = Kind;
		UAshfallHealthComponent::BroadcastCombatNumber(Ev);
	}

	UAshfallHealthComponent::OnCombatNumber().Remove(Handle);
	TestEqual(TEXT("all 4 combat number kinds broadcast"), Captured.Num(), 4);
	if (Captured.Num() == 4)
	{
		TestEqual(TEXT("heal kind preserved"), Captured[3].Kind, EAshfallCombatNumberKind::PlayerHeal);
		TestEqual(TEXT("amount preserved"), Captured[3].Amount, 24.f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallGameplayPersistentSaveMigrationTest, "Ashfall.Save.PersistentSaveDirectoryAndMigration", AshfallTests::Flags)
bool FAshfallGameplayPersistentSaveMigrationTest::RunTest(const FString& Parameters)
{
	const FString PersistentDir = UAshfallSessionSubsystem::ResolvePersistentSaveDirectory();
	TestFalse(TEXT("persistent save dir is non-empty"), PersistentDir.IsEmpty());
	FString NormPersist = FPaths::ConvertRelativePathToFull(PersistentDir);
	FString NormSaved = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
	FPaths::NormalizeDirectoryName(NormPersist);
	FPaths::NormalizeDirectoryName(NormSaved);
	TestFalse(TEXT("persistent save dir lives outside ProjectSavedDir"), NormPersist.StartsWith(NormSaved));

	const FString Root = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
	const FString LegacyDir = FPaths::Combine(Root, TEXT("legacy"));
	const FString TargetDir = FPaths::Combine(Root, TEXT("persistent"));
	IFileManager::Get().MakeDirectory(*LegacyDir, true);

	const FString LegacySave = FPaths::Combine(LegacyDir, TEXT("ward-save.json"));
	const FString LegacyPrev = FPaths::Combine(LegacyDir, TEXT("ward-save.previous.json"));
	FFileHelper::SaveStringToFile(TEXT("{\"version\":4,\"credits\":200}"), *LegacySave);
	FFileHelper::SaveStringToFile(TEXT("{\"version\":4,\"credits\":50}"), *LegacyPrev);

	TestTrue(TEXT("first migration copies save"), UAshfallSessionSubsystem::MigrateLegacySaveIfNeeded(LegacyDir, TargetDir));
	const FString TargetSave = FPaths::Combine(TargetDir, TEXT("ward-save.json"));
	const FString TargetPrev = FPaths::Combine(TargetDir, TEXT("ward-save.previous.json"));
	TestTrue(TEXT("target save exists"), IFileManager::Get().FileExists(*TargetSave));
	TestTrue(TEXT("target previous exists"), IFileManager::Get().FileExists(*TargetPrev));
	TestTrue(TEXT("legacy save preserved non-destructively"), IFileManager::Get().FileExists(*LegacySave));

	FString MigratedText;
	FFileHelper::LoadFileToString(MigratedText, *TargetSave);
	TestTrue(TEXT("migrated contents match"), MigratedText.Contains(TEXT("\"credits\":200")));

	// Subsequent runs must NOT overwrite an existing newer save in TargetDir
	FFileHelper::SaveStringToFile(TEXT("{\"version\":4,\"credits\":999}"), *TargetSave);
	TestFalse(TEXT("second call does not overwrite existing persistent save"), UAshfallSessionSubsystem::MigrateLegacySaveIfNeeded(LegacyDir, TargetDir));
	FFileHelper::LoadFileToString(MigratedText, *TargetSave);
	TestTrue(TEXT("newer persistent save preserved"), MigratedText.Contains(TEXT("\"credits\":999")));

	IFileManager::Get().DeleteDirectory(*Root, false, true);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSavePlayerExitPoseTest, "Ashfall.Save.PlayerExitPoseRoundTripAndPendingGuard", AshfallTests::Flags)
bool FAshfallSavePlayerExitPoseTest::RunTest(const FString& Parameters)
{
	const FString SaveDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
	const FString DataDir = FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json")));

	{
		TUniquePtr<FAshfallSessionCore> CoreA = MakeUnique<FAshfallSessionCore>();
		FString Err;
		if (!TestTrue(TEXT("data loads A"), CoreA->LoadData(DataDir, Err))) return false;
		CoreA->SaveDirectory = SaveDir;
		CoreA->NewGame();
		CoreA->UpdateLivePlayerPose(FVector(-142.5, 1.25, -18.75), 137.5f, -6.25f);
		TestTrue(TEXT("saved pose marked present"), CoreA->HasSavedPlayerPose());
		TestTrue(TEXT("save writes cleanly"), CoreA->SaveNow(TEXT("quit")));
	}

	{
		TUniquePtr<FAshfallSessionCore> CoreB = MakeUnique<FAshfallSessionCore>();
		FString Err;
		if (!TestTrue(TEXT("data loads B"), CoreB->LoadData(DataDir, Err))) return false;
		CoreB->SaveDirectory = SaveDir;
		TestTrue(TEXT("continue succeeds"), CoreB->Continue());
		TestTrue(TEXT("continued session has saved exit pose"), CoreB->HasSavedPlayerPose());
		TestTrue(TEXT("saved pose is pending application"), CoreB->IsSavedPlayerPosePending());
		TestTrue(TEXT("saved position matches"), CoreB->SavedPlayerFeetUnity().Equals(FVector(-142.5, 1.25, -18.75), 1e-3));
		TestTrue(TEXT("saved yaw matches"), FMath::IsNearlyEqual(CoreB->SavedPlayerYawUnity(), 137.5f, 1e-3f));
		TestTrue(TEXT("saved pitch matches"), FMath::IsNearlyEqual(CoreB->SavedPlayerPitchUnity(), -6.25f, 1e-3f));

		// Pending guard prevents title-menu/pre-wake ticks from clobbering the exit pose
		CoreB->UpdateLivePlayerPose(FVector(0.0, 0.0, 0.0), 0.f, 8.f);
		TestTrue(TEXT("pending guard preserves exit pose"), CoreB->SavedPlayerFeetUnity().Equals(FVector(-142.5, 1.25, -18.75), 1e-3));

		CoreB->MarkSavedPlayerPoseApplied();
		TestFalse(TEXT("applied clears pending"), CoreB->IsSavedPlayerPosePending());
		CoreB->UpdateLivePlayerPose(FVector(-50.0, 0.5, 12.0), 45.f, 2.f);
		TestTrue(TEXT("live pose updates once applied"), CoreB->SavedPlayerFeetUnity().Equals(FVector(-50.0, 0.5, 12.0), 1e-3));

		CoreB->ClearSavedPlayerPose();
		TestFalse(TEXT("clear removes saved pose"), CoreB->HasSavedPlayerPose());
	}

	IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallSeparatePistolAndLatticeNanoTest, "Ashfall.Combat.SeparatePistolAndLatticeNano", AshfallTests::Flags)
bool FAshfallSeparatePistolAndLatticeNanoTest::RunTest(const FString& Parameters)
{
	// Post-cast pause blocks Lattice regen for NanoCastRegenDelay (4.0s)
	TestEqual(TEXT("lattice regen paused immediately after cast"),
		UAshfallPlayerCombat::ComputeLatticeNanoRegenRate(2.f, 1.f, false, 0.f), 0.f);
	// Baseline Lattice regen is slow (0.5x nanoRegeneration stat -> 1/s at default stat 2, vs 30/s weapon regen)
	const float SlowRate = UAshfallPlayerCombat::ComputeLatticeNanoRegenRate(2.f, FAshfallCombatVerbs::NanoCastRegenDelay + 0.5f, false, 0.f);
	TestTrue(FString::Printf(TEXT("lattice regen rate %.2f/s is much slower than pistol 30/s"), SlowRate), SlowRate > 0.4f && SlowRate <= 2.f);
	// Overclock (nano surge pack) boosts Lattice regen substantially
	const float SurgeRate = UAshfallPlayerCombat::ComputeLatticeNanoRegenRate(2.f, 0.5f, true, 0.5f);
	TestTrue(TEXT("overclock boosts lattice regen above 10/s"), SurgeRate > 10.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallFieldSupply3xAndDetailsTest, "Ashfall.Shop.FieldSupply3xPricingAndComparisonDetails", AshfallTests::Flags)
bool FAshfallFieldSupply3xAndDetailsTest::RunTest(const FString& Parameters)
{
	TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
	FString Err;
	if (!TestTrue(TEXT("session loads"), Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Err))) return false;
	Core->NewSession(1729);

	// Verify 3x Field Supply prices
	TestEqual(TEXT("field_backpack is 3x (72)"), Core->Shop().Spec(TEXT("field_backpack"))->BuyPrice, 72);
	TestEqual(TEXT("frame_pack is 3x (192)"), Core->Shop().Spec(TEXT("frame_pack"))->BuyPrice, 192);
	TestEqual(TEXT("warden_patrol_pack is 3x (360)"), Core->Shop().Spec(TEXT("warden_patrol_pack"))->BuyPrice, 360);
	TestEqual(TEXT("optic_suite_mk1 is 3x (195)"), Core->Shop().Spec(TEXT("optic_suite_mk1"))->BuyPrice, 195);
	TestEqual(TEXT("medkit is 3x (27)"), Core->Shop().Spec(TEXT("medkit"))->BuyPrice, 27);
	TestEqual(TEXT("nano_cell is 3x (18)"), Core->Shop().Spec(TEXT("nano_cell"))->BuyPrice, 18);

	// Implant shows its exact slot
	const FAshfallItemSpec* Optic = Core->Shop().Spec(TEXT("optic_suite_mk1"));
	if (TestNotNull(TEXT("optic_suite_mk1 exists"), Optic))
	{
		const AshfallStations::FShopItemDetail D = AshfallStations::BuildShopItemDetail(*Optic, Core->Character(), &Core->Shop(), Core->Device(), false);
		const bool bHasEyeSlot = D.InfoRows.ContainsByPredicate([](const AshfallStations::FShopDetailRow& R)
		{
			return R.Label == TEXT("Slot") && R.Value.Contains(TEXT("Eye"));
		});
		TestTrue(TEXT("optic_suite_mk1 detail reports Eye implant slot"), bHasEyeSlot);
	}

	// Mk II shell reports Dr. Lee's Nano-Infirmary and Cluster reports anatomical slot + Core tier
	if (const FAshfallItemSpec* HandMk2 = Core->Shop().Spec(TEXT("shell_hand_mk2")); TestNotNull(TEXT("shell_hand_mk2 exists"), HandMk2))
	{
		const AshfallStations::FShopItemDetail D = AshfallStations::BuildShopItemDetail(*HandMk2, Core->Character(), &Core->Shop(), Core->Device(), false);
		TestTrue(TEXT("shell_hand_mk2 reports Dr. Lee clinic"), D.InfoRows.ContainsByPredicate([](const AshfallStations::FShopDetailRow& R)
		{
			return R.Label == TEXT("Install") && R.Value.Contains(TEXT("Infirmary"));
		}));
	}
	if (const FAshfallItemSpec* PistolCore = Core->Shop().Spec(TEXT("cluster_pistol_core")); TestNotNull(TEXT("cluster_pistol_core exists"), PistolCore))
	{
		const AshfallStations::FShopItemDetail D = AshfallStations::BuildShopItemDetail(*PistolCore, Core->Character(), &Core->Shop(), Core->Device(), false);
		TestTrue(TEXT("cluster_pistol_core reports Hand slot"), D.InfoRows.ContainsByPredicate([](const AshfallStations::FShopDetailRow& R)
		{
			return R.Label == TEXT("Fits slot") && R.Value.Contains(TEXT("Hand"));
		}));
		TestTrue(TEXT("cluster_pistol_core reports Core (Shining) socket"), D.InfoRows.ContainsByPredicate([](const AshfallStations::FShopDetailRow& R)
		{
			return R.Label == TEXT("Socket type") && R.Value.Contains(TEXT("Core (Shining)"));
		}));
	}

	// Backpack shows carry capacity, slots, and current vs candidate upgrade comparison against equipped field_backpack
	const FAshfallItemSpec* Frame = Core->Shop().Spec(TEXT("frame_pack"));
	if (TestNotNull(TEXT("frame_pack exists"), Frame))
	{
		const AshfallStations::FShopItemDetail D = AshfallStations::BuildShopItemDetail(*Frame, Core->Character(), &Core->Shop(), Core->Device(), false);
		TestEqual(TEXT("currently equipped pack shown"), D.EquippedName, FString(TEXT("Field Backpack")));
		TestFalse(TEXT("frame_pack is not currently equipped"), D.bSameAsEquipped);
		const bool bHasCapacityCompare = D.CompareRows.ContainsByPredicate([](const AshfallStations::FShopCompareRow& C)
		{
			return C.Label == TEXT("Pack capacity") && C.CurrentValue == TEXT("25 kg") && C.CandidateValue == TEXT("38 kg") && C.Direction > 0;
		});
		const bool bHasSlotsCompare = D.CompareRows.ContainsByPredicate([](const AshfallStations::FShopCompareRow& C)
		{
			return C.Label == TEXT("Pack slots") && C.CurrentValue == TEXT("40") && C.CandidateValue == TEXT("46") && C.Direction > 0;
		});
		TestTrue(TEXT("frame_pack compares pack capacity 25 kg -> 38 kg"), bHasCapacityCompare);
		TestTrue(TEXT("frame_pack compares pack slots 40 -> 46"), bHasSlotsCompare);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCinderlineDoubledEnemiesTest, "Ashfall.World.CinderlineDoubledDroidsAndDrones", AshfallTests::Flags)
bool FAshfallCinderlineDoubledEnemiesTest::RunTest(const FString& Parameters)
{
	TSharedPtr<FJsonObject> CombatRoot, BermsRoot;
	FString Err;
	if (!TestTrue(TEXT("Combat/world.json loads"), AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("Combat/world.json")), CombatRoot, Err))) return false;
	if (!TestTrue(TEXT("Interact/berms_world.json loads"), AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("Interact/berms_world.json")), BermsRoot, Err))) return false;

	int32 Droids = 0, Drones = 0;
	for (const TSharedPtr<FJsonObject>& Enc : AshfallJson::GetObjectArray(CombatRoot, TEXT("encounters")))
	{
		const FString Id = AshfallJson::GetString(Enc, TEXT("id"));
		if (!Id.Contains(TEXT("The Cinderline"))) continue;
		for (const TSharedPtr<FJsonObject>& Sp : AshfallJson::GetObjectArray(Enc, TEXT("spawns")))
		{
			const FString Droid = AshfallJson::GetString(Sp, TEXT("droid"));
			if (Droid.Contains(TEXT("Drone"))) ++Drones;
			else if (Droid.Contains(TEXT("Droid"))) ++Droids;
		}
	}
	TestTrue(FString::Printf(TEXT("Cinderline has >= 6 droids (got %d)"), Droids), Droids >= 6);
	TestTrue(FString::Printf(TEXT("Cinderline has >= 4 drones (got %d)"), Drones), Drones >= 4);

	bool bZoneHasPatrol = false;
	for (const TSharedPtr<FJsonObject>& Zone : AshfallJson::GetObjectArray(BermsRoot, TEXT("burnZones")))
	{
		if (AshfallJson::GetString(Zone, TEXT("id")) == TEXT("cinderline"))
		{
			bZoneHasPatrol = AshfallJson::GetStringArray(Zone, TEXT("encounters")).Contains(
				TEXT("Outer Berms/Burn zones/The Cinderline/Threats/Encounter \u00b7 Cinderline perimeter patrol"));
		}
	}
	TestTrue(TEXT("berms_world cinderline references perimeter patrol encounter"), bZoneHasPatrol);
	return true;
}

#endif
