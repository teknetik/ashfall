// Automation tests covering scrap sell pricing (5-20 cr), profession-aligned trader pricing,
// floating combat numbers, third-person MetaHuman weapon mount, and persistent save migration.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallShopModel.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"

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

#endif
