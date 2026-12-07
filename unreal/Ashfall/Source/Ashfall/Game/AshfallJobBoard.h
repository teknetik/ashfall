// Engine-free Ward Job Terminals contract catalog and runtime progress model.
// Plain C++ (no UObject): owned by FAshfallSessionCore, tested directly in Ashfall.Jobs.*, and serialized under
// FAshfallSaveData::Sections["jobs"].
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallQuestJournal.h"

class FAshfallCraftingModel;
class FAshfallLootBook;
class FAshfallShopModel;

/** Contract hazard tier determining payout scaling and terminal badge color. */
enum class EAshfallJobHardness : uint8
{
	Routine = 1,
	Hazardous = 2,
	HighRisk = 3,
	Extreme = 4
};

/** Contract objective archetype. */
enum class EAshfallJobKind : uint8
{
	CollectItem,
	HuntAndCollect,
	AreaRetrieve
};

/** One resident contract loaded from ward_jobs.json. */
struct ASHFALL_API FAshfallJobDefinition
{
	FString Id;
	FString Title;
	FString Requester;
	FString Area;
	FString Brief;
	EAshfallJobHardness Hardness = EAshfallJobHardness::Routine;
	EAshfallJobKind Kind = EAshfallJobKind::CollectItem;

	/** Optional enemy kill requirement (e.g. "CinderHound", "any_robot", or empty). */
	FString RequiredKillDroid;
	int32 RequiredKillCount = 0;

	/** Required delivery item (e.g. scrap_alloy, hound_meat, or a job_* retrieval part). */
	FName RequiredItemId;
	int32 RequiredItemCount = 0;

	/** Payouts: credits + optional rare part/hardware item reward (+ repeat fallback if unique). */
	int32 RewardCredits = 0;
	FName RewardItemId;
	int32 RewardQuantity = 0;
	FName RepeatRewardItemId;
	int32 RepeatRewardQuantity = 0;

	/** Guidance target while active, plus optional world pickup coordinates & encounter path fragment. */
	FString TargetKey;
	FString TargetLabel;
	FVector PickupUnityPos = FVector::ZeroVector;
	FString EncounterHintFragment;
};

/** Live progress for one accepted contract. */
struct ASHFALL_API FAshfallActiveJobState
{
	FString Id;
	int32 Kills = 0;
	bool bPickupCollected = false;
};

/** Loaded job catalog from ward_jobs.json. */
struct ASHFALL_API FAshfallJobBoardCatalog
{
	int32 MaxActiveJobs = 3;
	TArray<FAshfallJobDefinition> Jobs;

	const FAshfallJobDefinition* FindJob(const FString& JobId) const;
	static bool LoadFile(const FString& Path, FAshfallJobBoardCatalog& OutCatalog, FString& OutError);
	static bool LoadJson(const FString& Json, FAshfallJobBoardCatalog& OutCatalog, FString& OutError);
};

/** Mutable session job board state: active contracts, kill/pickup tracking, atomic turn-ins, journal & save. */
class ASHFALL_API FAshfallJobBoardModel
{
public:
	explicit FAshfallJobBoardModel(const FAshfallJobBoardCatalog& InCatalog);

	const FAshfallJobBoardCatalog& Catalog() const { return CatalogData; }
	const TArray<FAshfallActiveJobState>& ActiveJobs() const { return ActiveList; }
	int32 MaxActiveJobs() const { return CatalogData.MaxActiveJobs; }
	int32 TotalCompleted() const { return TotalCompletedCount; }
	int32 CompletedCount(const FString& JobId) const;

	bool IsActive(const FString& JobId) const;
	const FAshfallActiveJobState* FindActive(const FString& JobId) const;

	/** Accept a contract up to MaxActiveJobs. */
	bool Accept(const FString& JobId, FString& OutMessage);
	/** Abandon an active contract. */
	bool Abandon(const FString& JobId, FString& OutMessage);

	/** Record one killed enemy (e.g. "CinderHound", "FeralWorkerDroid"). Returns milestone notices. */
	TArray<FString> RecordKill(const FString& DroidId);
	/** Mark an AreaRetrieve contract's world pickup as recovered. */
	bool MarkPickupCollected(const FString& JobId);

	/** True if JobId is active and both kill/item requirements are satisfied. */
	bool IsReadyToTurnIn(const FString& JobId, const FAshfallShopModel& Shop) const;
	/** True if any active contract is ready to turn in at a Ward Job Terminal. */
	bool AnyReadyToTurnIn(const FAshfallShopModel& Shop) const;

	/** Returns the item reward granted on the next turn-in (substitutes RepeatRewardItemId on repeats). */
	void EffectiveRewardItem(const FAshfallJobDefinition& Def, FName& OutItemId, int32& OutCount) const;

	/** Atomically consume required items and award credits + reward item. */
	bool TurnIn(const FString& JobId, FAshfallShopModel& Shop, FAshfallCraftingModel* Crafting, FAshfallLootBook* LootBook,
		int32& OutCredits, FName& OutRewardItem, int32& OutRewardCount, FString& OutMessage);

	/** Appends active contracts as journal missions (guided to Berms target or back to Ward Job Terminals). */
	void AddJournalMissions(TArray<FAshfallMission>& OutMissions, const FAshfallShopModel& Shop) const;

	/** Save / restore under WardSaveData.jobs. */
	TSharedRef<FJsonObject> Capture() const;
	void Apply(const TSharedPtr<FJsonObject>& Object);

	/** Raised whenever active jobs, kill counts, pickups, or completion counts change. */
	TMulticastDelegate<void()> Changed;
	/** Raised right after a new contract is accepted. */
	TMulticastDelegate<void(const FAshfallJobDefinition&)> JobAccepted;

	// ---- Formatting & matching helpers
	static FString HardnessName(EAshfallJobHardness Hardness);
	static FString HardnessTierLabel(EAshfallJobHardness Hardness);
	static FString KindLabel(EAshfallJobKind Kind);
	static bool MatchesKillTarget(const FString& RequiredDroidId, const FString& KilledDroidId);

private:
	FAshfallJobBoardCatalog CatalogData;
	TArray<FAshfallActiveJobState> ActiveList;
	TMap<FString, int32> CompletedCounts;
	int32 TotalCompletedCount = 0;
};
