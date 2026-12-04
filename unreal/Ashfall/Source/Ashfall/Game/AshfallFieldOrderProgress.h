// The pure field-order state machine. Translation of Unity Scripts/Orders/FieldOrderProgress.cs (OrderStage lives in
// Game/AshfallQuestConditions.h as EAshfallOrderStage; ProofVerdict, ProofRules, FieldOrderProgress, FieldOrderState,
// OrderCount, TestFireVerdict). The index only ever moves forward, so repeating a finished task can never restart an order.
// Plain C++: no UObject, no world.
//
// Ownership: keeps a shared reference to the order set (tests may edit a copy, as C# Object.Instantiate). Orders returned
// as pointers point into that set and stay valid while it lives. C# null strings (Objective, GuidanceKey) are empty here.
// Directions and positions are Unity space (metres, +Y up), as the order data.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallFieldOrderSet.h"
#include "Game/AshfallQuestConditions.h"

class FAshfallCraftingModel;
class FAshfallShopModel;

/** C# ProofVerdict: what one hit on the proof post did. */
enum class EAshfallProofVerdict : uint8
{
	None,
	Counting,
	Crack,
	Pass
};

/** C# TestFireVerdict. */
enum class EAshfallTestFireVerdict : uint8
{
	None,
	Counting,
	Again,
	Tight,
	Poor,
	OffRange
};

ASHFALL_API const TCHAR* LexToString(EAshfallProofVerdict Verdict);
ASHFALL_API const TCHAR* LexToString(EAshfallTestFireVerdict Verdict);

/** C# ProofRules. */
struct ASHFALL_API FAshfallProofRules
{
	/** A Rough item that has not been repaired cracks at CrackAt; anything else passes at Need hits. */
	static EAshfallProofVerdict Verdict(int32 Hits, EAshfallCraftQuality Quality, bool bRepaired, int32 Need = 3, int32 CrackAt = 2);
};

/** C# OrderCount. */
struct ASHFALL_API FAshfallOrderCount
{
	FString Id;
	int32 Count = 0;
};

/**
 * C# FieldOrderState (WardSaveData.orders). JSON uses the C# field names. Every list but Completed reads a missing field as
 * empty; Completed distinguishes absent (an older save, which Restore migrates) from present.
 */
struct ASHFALL_API FAshfallFieldOrderState
{
	static constexpr const TCHAR* FreePlayId = TEXT("#freeplay");

	int32 Index = -1;
	FString Id;
	TArray<FString> TestFired;
	TArray<FString> Reported;
	TArray<FString> Benched;
	/** Unset = a save from before 22 Nov 2026. */
	TOptional<TArray<FString>> Completed;
	TArray<FString> Proved;
	TArray<FAshfallOrderCount> Cracked;
	TArray<FString> PickedUp;
	TArray<FString> Delivered;
	TArray<FString> Errands;

	/** Completed is written only when set (JsonUtility would write [] for null; see NOTES). */
	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallFieldOrderState FromJson(const TSharedPtr<FJsonObject>& Object);
	FString ToJsonString() const;
	static bool FromJsonString(const FString& Text, FAshfallFieldOrderState& OutState, FString& OutError);
};

class ASHFALL_API FAshfallFieldOrderProgress
{
public:
	using FCollected = TFunction<bool(FName)>;

	explicit FAshfallFieldOrderProgress(TSharedRef<const FAshfallFieldOrderSet> InData);

	const FAshfallFieldOrderSet& Data() const { return *DataRef; }
	TSharedRef<const FAshfallFieldOrderSet> DataShared() const { return DataRef; }

	/** -1 before the primer is complete; Orders.Num() once every order is done (free play). */
	int32 Index() const { return IndexValue; }
	bool Started() const { return IndexValue >= 0; }
	bool FreePlay() const { return IndexValue >= DataRef->Orders.Num(); }
	const FAshfallFieldOrder* Current() const;
	/** The primer is complete: the first order becomes current. Null if orders had already begun. */
	const FAshfallFieldOrder* Begin();

	int32 ProofHitsSoFar() const { return ProofHits; }
	bool Proved(const FString& OrderId) const { return ProvedSet.Contains(OrderId); }
	bool Cracked(const FString& OrderId) const { return CrackedMap.Contains(OrderId); }
	bool Benched(const FString& OrderId) const { return BenchedSet.Contains(OrderId); }
	int32 TestShots() const { return TestShotList.Num(); }
	float LastGroupDegrees() const { return LastGroupDegreesValue; }
	/** Introduced orders a restored older save had already gone past. */
	const TArray<FString>& MigratedIntroduced() const { return MigratedIntroducedList; }

	bool TestFired(const FString& OrderId) const { return TestFiredSet.Contains(OrderId); }
	bool Completed(const FString& OrderId) const { return !OrderId.IsEmpty() && CompletedSet.Contains(OrderId); }
	bool Reported(const FString& OrderId) const { return ReportedSet.Contains(OrderId); }
	bool CurrentReported() const;
	/** The player spoke to a colonist: counts as the current order's report when it is the one the order names. */
	bool NoteReport(const FString& NpcId);
	/** Deliver: the pickup colonist hands the item over now (current order first, then active errands). */
	bool NotePickup(const FString& NpcId);
	/** Deliver: the report-to colonist receives enough of the item. True = take it and complete. */
	bool NoteDelivery(const FString& NpcId, const FAshfallShopModel* Pack);
	const FAshfallFieldOrder* PickupFor(const FString& NpcId) const;
	const FAshfallFieldOrder* DeliveryFor(const FString& NpcId, const FAshfallShopModel* Pack) const;

	// ---- Side errands
	TArray<const FAshfallFieldOrder*> AllErrands() const;
	TArray<const FAshfallFieldOrder*> ActiveErrands() const;
	bool ErrandOpen(const FString& Id) const { return ErrandsOpenSet.Contains(Id); }
	bool ErrandDone(const FString& Id) const { return ErrandsOpenSet.Contains(Id) && DeliveredSet.Contains(Id); }
	/** Opens every errand whose Available After order is complete. Returns those opened now, in data order. */
	TArray<const FAshfallFieldOrder*> OpenErrands();
	/** NotStarted (not open), Pickup, Deliver, or FreePlay once delivered. */
	EAshfallOrderStage ErrandStage(const FAshfallFieldOrder* Errand) const;
	const FAshfallFieldOrder* Errand(const FString& Id) const;
	/** Field Notes text for an errand at its stage; empty when not active. */
	FString ErrandObjective(const FAshfallFieldOrder* Errand, const FAshfallCraftingModel* Model) const;
	FString ErrandGuidanceKey(const FAshfallFieldOrder* Errand) const;
	bool PickedUp(const FString& OrderId) const { return PickedUpSet.Contains(OrderId); }
	bool Delivered(const FString& OrderId) const { return DeliveredSet.Contains(OrderId); }

	// ---- Test fire
	/** A shot (Unity forward, from not known). */
	bool NoteShot(const FAshfallCraftingModel* Model);
	bool NoteShot(const FAshfallCraftingModel* Model, const FVector& Direction, EAshfallTestFireVerdict& OutVerdict);
	/** From: where the player stood (unset = not known, counted as at the line). */
	bool NoteShot(const FAshfallCraftingModel* Model, const FVector& Direction, const TOptional<FVector>& From, EAshfallTestFireVerdict& OutVerdict);
	/** The order's test fire is a judged string fired from a set place (null = the current order). */
	bool RangeTest(const FAshfallFieldOrder* Order = nullptr) const;
	static bool AtFiringLine(const FAshfallFieldOrder* Order, const FVector& Position);
	/** The bench finished a hand-made job: when it made the current order's part, its test fire becomes a judged string. */
	bool NoteBenchBuilt(const FString& RecipeId, const FAshfallCraftingModel* Model);

	// ---- Completion
	bool IsComplete(const FAshfallFieldOrder* Order, const FAshfallCraftingModel* Model, const FCollected& Collected) const;
	/** A collection order revealed while another job is current completes in parallel (once). */
	bool CompleteParallelHunt(const FAshfallFieldOrder* Order, const FAshfallCraftingModel* Model, const FCollected& Collected);
	/** Completes the current order when its goal is met, continuing while the next is already met. Never goes back. */
	TArray<const FAshfallFieldOrder*> Advance(const FAshfallCraftingModel* Model, const FCollected& Collected);

	// ---- Proof (ProveItem)
	const FAshfallCraftRecipe* BenchRecipe(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const;
	EAshfallProofVerdict NoteProofHit(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack, EAshfallCraftQuality Quality);

	// ---- Stage, guidance and text
	const FAshfallCraftRecipe* RecipeFor(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* Order) const;
	EAshfallOrderStage Stage(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const;
	/** The order's part is made by hand at the bench (null = the current order). */
	bool BenchRoute(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* Order = nullptr) const;
	FString GuidanceKey(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const;
	/** Field Notes text; empty before the orders start. */
	FString Objective(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack) const;
	/** The first sentence of a briefing. */
	static FString NotesLine(const FString& Text);
	static FString Fill(const FString& Template, std::initializer_list<TPair<FString, FString>> Values);

	// ---- Save
	FAshfallFieldOrderState Capture() const;
	/** Owns: whether the player owns an item, so an introduced order an older save had gone past completes at once. Null state
	 * = not started. */
	void Restore(const FAshfallFieldOrderState* State, const TFunction<bool(FName)>& Owns = nullptr);

private:
	int32 NextOpen(int32 From) const;
	static bool Fitted(const FAshfallCraftingModel* Model, FName ItemId);
	static bool HasReport(const FAshfallFieldOrder* Order);
	TArray<const FAshfallFieldOrder*> Deliverables() const;
	static bool Owns(const FAshfallCraftingModel* Model, const FAshfallShopModel* Pack, FName ItemId);
	bool RepairDone(const FAshfallCraftingModel* Model, const FAshfallFieldOrder* Order, int32 CountAtCrack) const;
	static bool BenchWaiting(const FAshfallCraftingModel* Model);
	static bool BenchCanOpen(const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* Recipe);
	bool ReportPending(const FAshfallFieldOrder* Order) const;
	static FString InputLine(const FString& Line, bool bDone);

	TSharedRef<const FAshfallFieldOrderSet> DataRef;
	int32 IndexValue = -1;
	TSet<FString> TestFiredSet;
	TSet<FString> ReportedSet;
	TSet<FString> BenchedSet;
	TArray<FVector> TestShotList;
	int32 TestStrings = 0;
	float LastGroupDegreesValue = 0.f;
	TSet<FString> CompletedSet;
	TSet<FString> ProvedSet;
	TMap<FString, int32> CrackedMap;
	TSet<FString> PickedUpSet;
	TSet<FString> DeliveredSet;
	TSet<FString> ErrandsOpenSet;
	int32 ProofHits = 0;
	TArray<FString> MigratedIntroducedList;
};
