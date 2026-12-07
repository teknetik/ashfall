// Automation tests for Starter Mule repricing (2,725 cr) and Ward Job Terminals (Ashfall.Jobs.*).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallDataLoader.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallShopModel.h"
#include "Misc/FileHelper.h"
#include "UI/Stations/AshfallStationModels.h"
#include "Vehicles/AshfallVehicleRules.h"

#define ASHFALL_JOB_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallJobTestsLocal
{
	static TUniquePtr<FAshfallSessionCore> MakeSession(FAutomationTestBase& Test, int32 Credits = 0)
	{
		TUniquePtr<FAshfallSessionCore> Core = MakeUnique<FAshfallSessionCore>();
		FString Error;
		Test.TestTrue(*FString::Printf(TEXT("session data loads (%s)"), *Error),
			Core->LoadData(FPaths::GetPath(AshfallTests::PortData(TEXT("city_catalog.json"))), Error));
		Core->NewSession(77);
		Core->bStarted = true;
		Core->Shop().Restore(Credits, 0, 0, {});
		return Core;
	}
}

ASHFALL_JOB_TEST(FAshfallStarterMulePriceAndCatalogTest, "Ashfall.Jobs.StarterMulePriceAndCatalog")
{
	TestEqual(TEXT("starter Mule price constant is 2725"), FAshfallMuleModularState::StarterMulePrice, 2725);

	FString KessJson;
	TestTrue(TEXT("npc_kess.json loads"), FFileHelper::LoadFileToString(KessJson, *AshfallTests::PortData(TEXT("npc_kess.json"))));
	TestTrue(TEXT("Kess mentions 2,725"), KessJson.Contains(TEXT("2,725")));
	TestFalse(TEXT("Kess no longer offers 35 credits"), KessJson.Contains(TEXT("35 credits")) || KessJson.Contains(TEXT("thirty-five credits")));

	FAshfallCityCatalog Catalog;
	FString Err;
	TestTrue(*FString::Printf(TEXT("city_catalog.json loads (%s)"), *Err),
		FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), Catalog, Err));
	TestNotNull(TEXT("hound_meat defined in catalog"), Catalog.FindItem(TEXT("hound_meat")));
	for (const TCHAR* JobPart : {
		TEXT("job_depot_solenoid"),
		TEXT("job_cinder_scrubber"),
		TEXT("job_relay_multiplexer"),
		TEXT("job_aquifer_impeller"),
		TEXT("job_pylon_busbar"),
		TEXT("job_bloom_regulator"),
		TEXT("job_reaper_hydraulics"),
		TEXT("job_post_cipher_module") })
	{
		TestNotNull(*FString::Printf(TEXT("catalog defines %s"), JobPart), Catalog.FindItem(FName(JobPart)));
	}

	FAshfallCraftingCatalog Crafting;
	TestTrue(*FString::Printf(TEXT("ward_crafting.json loads (%s)"), *Err),
		FAshfallCraftingCatalog::LoadFile(AshfallTests::PortData(TEXT("ward_crafting.json")), Crafting, Err));
	TestEqual(TEXT("loot tables count preserved at 20"), Crafting.LootTables.Num(), 20);
	const FAshfallLootTable* HoundTable = Crafting.FindLootTable(TEXT("loot_cinder_hound"));
	TestNotNull(TEXT("loot_cinder_hound exists"), HoundTable);
	if (HoundTable)
	{
		const FAshfallLootEntry* MeatEntry = HoundTable->Entries.FindByPredicate([](const FAshfallLootEntry& E)
		{
			return E.ItemId == FName(TEXT("hound_meat"));
		});
		TestNotNull(TEXT("loot_cinder_hound drops hound_meat"), MeatEntry);
		if (MeatEntry)
		{
			TestEqual(TEXT("hound_meat drop chance is 1.0"), MeatEntry->Chance, 1.0f, 1e-4f);
		}
	}
	return true;
}

ASHFALL_JOB_TEST(FAshfallJobBoardLoadHardnessAndRewardsTest, "Ashfall.Jobs.BoardLoadHardnessScalingAndRewards")
{
	FAshfallCityCatalog Catalog;
	FAshfallJobBoardCatalog Board;
	FString Err;
	TestTrue(TEXT("city_catalog loads"), FAshfallDataLoader::LoadCatalogFile(AshfallTests::PortData(TEXT("city_catalog.json")), Catalog, Err));
	TestTrue(*FString::Printf(TEXT("ward_jobs.json loads (%s)"), *Err),
		FAshfallJobBoardCatalog::LoadFile(AshfallTests::PortData(TEXT("ward_jobs.json")), Board, Err));
	TestEqual(TEXT("maxActiveJobs is 3"), Board.MaxActiveJobs, 3);
	TestEqual(TEXT("16 contracts loaded"), Board.Jobs.Num(), 16);

	int32 MinByTier[4] = { MAX_int32, MAX_int32, MAX_int32, MAX_int32 };
	int32 MaxByTier[4] = { 0, 0, 0, 0 };
	int32 CountByTier[4] = { 0, 0, 0, 0 };
	bool bHasCollect = false, bHasHunt = false, bHasArea = false;
	int32 RareRewards = 0;

	for (const FAshfallJobDefinition& D : Board.Jobs)
	{
		TestNotNull(*FString::Printf(TEXT("%s requiredItemId valid"), *D.Id), Catalog.FindItem(D.RequiredItemId));
		TestTrue(*FString::Printf(TEXT("%s requiredItemCount > 0"), *D.Id), D.RequiredItemCount > 0);
		TestTrue(*FString::Printf(TEXT("%s rewardCredits > 0"), *D.Id), D.RewardCredits > 0);
		if (!D.RewardItemId.IsNone())
		{
			const FAshfallItemSpec* Spec = Catalog.FindItem(D.RewardItemId);
			TestNotNull(*FString::Printf(TEXT("%s rewardItemId valid"), *D.Id), Spec);
			if (Spec && Spec->Rarity == EAshfallItemRarity::Rare) ++RareRewards;
		}
		if (!D.RepeatRewardItemId.IsNone())
		{
			TestNotNull(*FString::Printf(TEXT("%s repeatRewardItemId valid"), *D.Id), Catalog.FindItem(D.RepeatRewardItemId));
		}

		const int32 TierIdx = FMath::Clamp(int32(D.Hardness) - 1, 0, 3);
		++CountByTier[TierIdx];
		MinByTier[TierIdx] = FMath::Min(MinByTier[TierIdx], D.RewardCredits);
		MaxByTier[TierIdx] = FMath::Max(MaxByTier[TierIdx], D.RewardCredits);

		if (D.Kind == EAshfallJobKind::CollectItem) bHasCollect = true;
		else if (D.Kind == EAshfallJobKind::HuntAndCollect) bHasHunt = true;
		else if (D.Kind == EAshfallJobKind::AreaRetrieve) bHasArea = true;
	}

	TestTrue(TEXT("has CollectItem jobs"), bHasCollect);
	TestTrue(TEXT("has HuntAndCollect jobs"), bHasHunt);
	TestTrue(TEXT("has AreaRetrieve jobs"), bHasArea);
	TestTrue(TEXT("at least 8 jobs award Rare items"), RareRewards >= 8);
	for (int32 T = 0; T < 4; ++T)
	{
		TestTrue(*FString::Printf(TEXT("tier %d has >= 3 jobs"), T + 1), CountByTier[T] >= 3);
	}
	TestTrue(TEXT("Routine < Hazardous payouts"), MaxByTier[0] < MinByTier[1]);
	TestTrue(TEXT("Hazardous < HighRisk payouts"), MaxByTier[1] < MinByTier[2]);
	TestTrue(TEXT("HighRisk < Extreme payouts"), MaxByTier[2] < MinByTier[3]);
	return true;
}

ASHFALL_JOB_TEST(FAshfallJobBoardLifecycleAndPersistenceTest, "Ashfall.Jobs.LifecycleKillsTurnInJournalAndSave")
{
	TUniquePtr<FAshfallSessionCore> Core = AshfallJobTestsLocal::MakeSession(*this, 100);
	FAshfallJobBoardModel* Jobs = Core->Jobs();
	TestNotNull(TEXT("SessionCore creates JobBoardModel"), Jobs);
	if (!Jobs) return false;

	FString Msg;
	TestTrue(TEXT("accept alloy quota"), Jobs->Accept(TEXT("job_brann_alloy_quota"), Msg));
	TestFalse(TEXT("duplicate accept refused"), Jobs->Accept(TEXT("job_brann_alloy_quota"), Msg));
	TestTrue(TEXT("accept hound cull"), Jobs->Accept(TEXT("job_tamsin_hound_meat"), Msg));
	TestTrue(TEXT("accept master salvage"), Jobs->Accept(TEXT("job_kess_master_salvage"), Msg));
	TestFalse(TEXT("4th concurrent accept refused at 3/3"), Jobs->Accept(TEXT("job_kess_depot_solenoid"), Msg));

	// KnownUsesLine surfaces active jobs using an item
	const FString AlloyUses = AshfallStations::KnownUsesLine(TEXT("scrap_alloy"), Core->Crafting(), Core->Orders(), Core->Shop().Spec(TEXT("scrap_alloy")), Jobs);
	TestTrue(TEXT("KnownUsesLine shows active job"), AlloyUses.Contains(TEXT("Job: Alloy Salvage Quota")));

	// Kill tracking: CinderHound increments hound cull, not any_robot; feral droids increment any_robot, ScavengerGun does not
	TestTrue(TEXT("any_robot ignores CinderHound"), !FAshfallJobBoardModel::MatchesKillTarget(TEXT("any_robot"), TEXT("CinderHound")));
	TestTrue(TEXT("any_robot ignores ScavengerGun"), !FAshfallJobBoardModel::MatchesKillTarget(TEXT("any_robot"), TEXT("ScavengerGun")));
	TestTrue(TEXT("any_robot matches FeralWorkerDroid"), FAshfallJobBoardModel::MatchesKillTarget(TEXT("any_robot"), TEXT("FeralWorkerDroid")));

	Jobs->RecordKill(TEXT("CinderHound"));
	Jobs->RecordKill(TEXT("CinderHound"));
	Jobs->RecordKill(TEXT("FeralScrapDrone"));
	TestEqual(TEXT("hound cull kills = 2"), Jobs->FindActive(TEXT("job_tamsin_hound_meat"))->Kills, 2);
	TestEqual(TEXT("master salvage robot kills = 1"), Jobs->FindActive(TEXT("job_kess_master_salvage"))->Kills, 1);

	// Grant 3 hound_meat while kills=2 -> not ready yet
	TestTrue(TEXT("grant hound_meat x3"), Core->Shop().Grant(TEXT("hound_meat"), 3, 0, Msg));
	TestFalse(TEXT("hound cull incomplete at 2/3 kills"), Jobs->IsReadyToTurnIn(TEXT("job_tamsin_hound_meat"), Core->Shop()));
	int32 Credits = 0; FName RewardItem; int32 RewardQty = 0;
	TestFalse(TEXT("turn-in refused before kill quota"), Jobs->TurnIn(TEXT("job_tamsin_hound_meat"), Core->Shop(), Core->Crafting(), Core->Loot(), Credits, RewardItem, RewardQty, Msg));

	// Complete 3rd hound kill -> ready, and journal points back to job_terminal
	const TArray<FString> Notices = Jobs->RecordKill(TEXT("CinderHound"));
	TestEqual(TEXT("kill completion notice raised"), Notices.Num(), 1);
	TestTrue(TEXT("hound cull ready at 3/3 kills + 3 meat"), Jobs->IsReadyToTurnIn(TEXT("job_tamsin_hound_meat"), Core->Shop()));

	Core->RebuildJournal();
	const FAshfallMission* HoundMission = Core->Journal()->Find(TEXT("job:job_tamsin_hound_meat"));
	TestNotNull(TEXT("journal contains active job mission"), HoundMission);
	if (HoundMission)
	{
		TestEqual(TEXT("ready job points to job_terminal"), HoundMission->TargetKey, FString(TEXT("job_terminal")));
	}

	// Atomic refusal on capacity overflow: fill pack weight with heavy scrap_alloy and verify turn-in refuses without losing meat
	Core->Shop().Grant(TEXT("scrap_alloy"), 30, 0, Msg);
	// Force capacity failure via CapacityFailure hook simulation if not already over
	auto SavedCap = Core->Shop().CapacityFailure;
	Core->Shop().CapacityFailure = [](const TMap<FName, int32>&) { return FString(TEXT("Pack full.")); };
	TestFalse(TEXT("turn-in atomically refused when pack cannot fit reward"),
		Jobs->TurnIn(TEXT("job_tamsin_hound_meat"), Core->Shop(), Core->Crafting(), Core->Loot(), Credits, RewardItem, RewardQty, Msg));
	TestEqual(TEXT("hound_meat untouched on failed turn-in"), Core->Shop().Quantity(TEXT("hound_meat")), 3);
	TestTrue(TEXT("job still active after failed turn-in"), Jobs->IsActive(TEXT("job_tamsin_hound_meat")));
	Core->Shop().CapacityFailure = SavedCap;

	// Clear pack capacity and complete turn-in
	Core->Shop().Remove(TEXT("scrap_alloy"), 30, Msg);
	const int32 CreditsBefore = Core->Shop().GetCredits();
	TestTrue(TEXT("turn-in succeeds"),
		Jobs->TurnIn(TEXT("job_tamsin_hound_meat"), Core->Shop(), Core->Crafting(), Core->Loot(), Credits, RewardItem, RewardQty, Msg));
	TestEqual(TEXT("credits awarded = 320"), Credits, 320);
	TestEqual(TEXT("credits updated"), Core->Shop().GetCredits(), CreditsBefore + 320);
	TestEqual(TEXT("reward item = med_nanosuture"), RewardItem, FName(TEXT("med_nanosuture")));
	TestEqual(TEXT("reward qty = 1"), RewardQty, 1);
	TestEqual(TEXT("hound_meat consumed"), Core->Shop().Quantity(TEXT("hound_meat")), 0);
	TestEqual(TEXT("med_nanosuture granted"), Core->Shop().Quantity(TEXT("med_nanosuture")), 1);
	TestTrue(TEXT("loot book recorded reward"), Core->Loot()->HasCollected(TEXT("med_nanosuture")));
	TestEqual(TEXT("completed count = 1"), Jobs->CompletedCount(TEXT("job_tamsin_hound_meat")), 1);

	// Accept AreaRetrieve job, save round-trip, verify repeat fallback on unique Mule part job
	TestTrue(TEXT("accept depot solenoid"), Jobs->Accept(TEXT("job_kess_depot_solenoid"), Msg));
	TestTrue(TEXT("mark pickup collected"), Jobs->MarkPickupCollected(TEXT("job_kess_depot_solenoid")));
	TestTrue(TEXT("grant job_depot_solenoid"), Core->Shop().Grant(TEXT("job_depot_solenoid"), 1, 0, Msg));

	const FAshfallSaveData Saved = Core->Capture();
	TUniquePtr<FAshfallSessionCore> Loaded = AshfallJobTestsLocal::MakeSession(*this, 0);
	const TArray<FString> Skipped = Loaded->Apply(Saved);
	TestEqual(TEXT("save round-trip skipped nothing"), Skipped.Num(), 0);
	TestEqual(TEXT("restored totalCompleted = 1"), Loaded->Jobs()->TotalCompleted(), 1);
	TestEqual(TEXT("restored active job count = 3"), Loaded->Jobs()->ActiveJobs().Num(), 3);
	TestTrue(TEXT("restored pickupCollected"), Loaded->Jobs()->FindActive(TEXT("job_kess_depot_solenoid"))->bPickupCollected);
	TestEqual(TEXT("restored master salvage robot kills = 1"), Loaded->Jobs()->FindActive(TEXT("job_kess_master_salvage"))->Kills, 1);

	// First turn-in of Depot Solenoid gives mule_drive_controller; repeat gives actuator_intact
	TestTrue(TEXT("first depot solenoid turn-in"),
		Loaded->Jobs()->TurnIn(TEXT("job_kess_depot_solenoid"), Loaded->Shop(), Loaded->Crafting(), Loaded->Loot(), Credits, RewardItem, RewardQty, Msg));
	TestEqual(TEXT("first reward = mule_drive_controller"), RewardItem, FName(TEXT("mule_drive_controller")));

	FName RepeatItem; int32 RepeatQty = 0;
	Loaded->Jobs()->EffectiveRewardItem(*Loaded->Jobs()->Catalog().FindJob(TEXT("job_kess_depot_solenoid")), RepeatItem, RepeatQty);
	TestEqual(TEXT("repeat reward swaps to actuator_intact"), RepeatItem, FName(TEXT("actuator_intact")));

	return true;
}

#endif
