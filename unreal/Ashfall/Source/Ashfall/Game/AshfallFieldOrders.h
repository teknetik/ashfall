// The engine-free driver of Ossa's field orders and the side errands. Translation of the rules in Unity
// Scripts/Orders/FieldOrders.cs (and ProofPost.QualityOf): when to begin, evaluate on change (never per frame), reward once
// through the pack, start items, radio lines (as data through a hook, with the C# tags), test fire, bench builds, talks
// (report, pickup, delivery), the proof post, the Foreman's parallel hunt, the range plates, save restore. Scene parts
// (encounters, guidance markers, the plates, voices, the radio queue) are hooks the session fills. Plain C++.
//
// Positions and directions are Unity space (metres, +Y up), as the order data; the session converts from Unreal.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallFieldOrderProgress.h"

class FAshfallCraftingModel;
class FAshfallShopModel;
class FAshfallCharacterModel;

class ASHFALL_API FAshfallFieldOrders
{
public:
	static constexpr const TCHAR* ForemanId = TEXT("order_depot_foreman");
	/** FreightInvestigation.Conflict / ForemanReviewed flags. */
	static constexpr const TCHAR* FreightConflictFlag = TEXT("freight:conflict");
	static constexpr const TCHAR* FreightForemanReviewedFlag = TEXT("freight:foreman_reviewed");

	/** What the session provides. Every hook may be unset (then it does nothing / answers false or empty). */
	struct FHooks
	{
		/** GameSession.Radio(line, speaker, delay, tag, urgent): the radio queue. */
		TFunction<void(const FString& Line, const FString& Speaker, float Delay, const FString& Tag, bool bUrgent)> Radio;
		/** GameSession.Radio with attached voice clip serialized through the radio queue. */
		TFunction<void(const FString& Line, const FString& Speaker, float Delay, const FString& Tag, bool bUrgent, const FString& VoiceClip)> RadioVoiced;
		/** GameSession.RadioLine.Drop(): drop queued lines (after orders complete). */
		TFunction<void()> DropRadio;
		/** GameSession.Notify(text, title). */
		TFunction<void(const FString& Text, const FString& Title)> Notify;
		/** A voiced take (Unity asset path) to play on the radio voice after Delay seconds, one at a time. */
		TFunction<void(const FString& ClipPath, float Delay)> Voice;
		TFunction<bool(const FString& Flag)> HasFlag;
		TFunction<void(const FString& Flag)> SetFlag;
		/** LootBook.HasCollected. */
		TFunction<bool(FName ItemId)> LootCollected;
		/** Encounter bindings: activate (once, if not spawned), whether spawned, whether its leader is alive and engaged. */
		TFunction<void(const FString& Key)> ActivateEncounter;
		TFunction<bool(const FString& Key)> EncounterSpawned;
		TFunction<bool(const FString& Key)> EncounterLeaderEngaged;
		/** Colonist display name for notices ("" = unknown). */
		TFunction<FString(const FString& NpcId)> NpcName;
		/** The Warden range plates (BermsTutorial.targets). */
		TFunction<int32()> PlateCount;
		TFunction<bool()> AllPlatesDown;
		TFunction<void()> RaiseDownPlates;
	};

	FAshfallFieldOrders(TSharedRef<const FAshfallFieldOrderSet> InData, FAshfallCraftingModel& InModel, FAshfallShopModel& InPack);

	FHooks Hooks;

	/** Raised once per completed order, after its reward was granted. */
	TMulticastDelegate<void(const FAshfallFieldOrder&)> Completed;
	/** The objective, stage or order changed. */
	TMulticastDelegate<void()> Changed;
	/** An errand opened, changed stage or was done. */
	TMulticastDelegate<void()> ErrandsChanged;
	TMulticastDelegate<void(const FAshfallFieldOrder&)> ErrandCompleted;

	const FAshfallFieldOrderSet& Data() const { return *DataRef; }
	FAshfallFieldOrderProgress& Progress() { return ProgressValue; }
	const FAshfallFieldOrderProgress& Progress() const { return ProgressValue; }
	FAshfallCraftingModel& Model() const { return ModelRef; }
	FAshfallShopModel& Pack() const { return PackRef; }

	// ---- Session events to forward
	/** Pack, loadout, crafting, bench, primer or session changed (C# MarkDirty). */
	void MarkDirty() { bDirty = true; }
	/** Per frame: begins the orders once the primer is complete, evaluates when dirty, the range arrival and the engage line.
	 * PlayerPosition unset = not known (no range arrival). Now = unscaled seconds. */
	void Tick(bool bPrimerComplete, float Now, const TOptional<FVector>& PlayerPosition);
	/** A shot was fired (PlayerCombat.ShotFired): its world direction and where the player stood. */
	void OnShot(const FVector& Direction, const TOptional<FVector>& From, float Now);
	/** The bench finished a hands-on job (CraftingSession.AssemblyFinished). */
	void OnBenchBuilt(const FString& RecipeId);
	/** The player talked to a colonist (GameSession.Talked): report, pickup and delivery. */
	void OnTalked(const FString& NpcId);
	/** A hit on the proof post from the firing line, at the quality the item was made at (ProofPost). */
	EAshfallProofVerdict NoteProofHit(EAshfallCraftQuality Quality);
	/** Evaluates now (what Tick does when dirty). */
	void Evaluate();

	// ---- What the HUD and journal read (refreshed on every evaluation)
	const FString& Objective() const { return ObjectiveValue; }
	const FString& Heading() const { return HeadingValue; }
	EAshfallOrderStage Stage() const { return StageValue; }
	/** The guidance key (scene target or "npc:ID"); empty = none. */
	const FString& GuidanceKey() const { return GuidanceKeyValue; }
	/** The marker is the order's firing line or proof post (no scene object): its Unity position and label. */
	bool FiringLine(FVector& OutAt, FString& OutLabel) const;
	/** The Foreman hunt running in parallel (freight conflict), or null. */
	const FAshfallFieldOrder* FreightHunt() const;
	bool IsErrand(const FAshfallFieldOrder* Order) const { return DataRef->IsErrand(Order); }
	TArray<const FAshfallFieldOrder*> ActiveErrands() const { return ProgressValue.ActiveErrands(); }

	/** For FAshfallRadioQueue's stale check: tags "order:INDEX:brief|done|engage|group|testfire|crack" (FAshfallRadioQueue::RadioTag). */
	bool StaleRadioTag(const FString& Tag) const;
	/** ProofPost.QualityOf: the worn piece's quality when worn in Slot, else the best carried unit's. */
	static EAshfallCraftQuality QualityOf(FAshfallCraftingModel* Model, const FAshfallCharacterModel* Character, FName ItemId, const FString& Slot);

	// ---- Save
	FAshfallFieldOrderState Capture() const { return ProgressValue.Capture(); }
	/** Sets the orders without replaying lines or rewards, re-applies every started order's schematics and encounters. */
	void Restore(const FAshfallFieldOrderState* State);

private:
	bool Collected(FName ItemId) const;
	bool Owns(FName ItemId) const;
	void BeginOrder(const FAshfallFieldOrder* Order, bool bImmediate, bool bSpeak = true);
	void Activate(const FString& Key);
	void GrantStartItems(const FAshfallFieldOrder& Order);
	FString Reward(const FAshfallFieldOrder& Order);
	void OpenErrands(bool bSpeak);
	void RangeArrival(const FVector& Position, float Now);
	void EngageWarning();
	void Refresh();
	void Radio(const FString& Line, const FString& Speaker, float Delay = 0.f, const FString& Tag = FString(), bool bUrgent = false, const FString& VoiceClip = FString()) const;
	void Notify(const FString& Text, const FString& Title) const;
	void Voice(const FString& Clip, float Delay) const;
	FString NpcName(const FString& NpcId) const;
	int32 OrderIndex(const FAshfallFieldOrder* Order) const { return DataRef->IndexOfOrder(Order); }

	TSharedRef<const FAshfallFieldOrderSet> DataRef;
	FAshfallCraftingModel& ModelRef;
	FAshfallShopModel& PackRef;
	FAshfallFieldOrderProgress ProgressValue;
	bool bDirty = true;
	TSet<int32> EngageSpoken;
	TSet<FString> RangeGreeted;
	FString RangeVisit;
	float NextRangeRaise = 0.f;
	float OffRangeNotice = 0.f;
	FString ObjectiveValue;
	FString HeadingValue;
	EAshfallOrderStage StageValue = EAshfallOrderStage::NotStarted;
	FString GuidanceKeyValue;
};

/** The IAshfallQuestState order terms answered from the driver (C# GameSession's IQuestState members). Null = no orders. */
struct ASHFALL_API FAshfallOrdersQuestState
{
	static FString CurrentOrderId(const FAshfallFieldOrders* Orders);
	static EAshfallOrderStage Stage(const FAshfallFieldOrders* Orders);
	static bool CurrentReported(const FAshfallFieldOrders* Orders);
	static EAshfallOrderStage ErrandStage(const FAshfallFieldOrders* Orders, const FString& ErrandId);
};
