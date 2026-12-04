// Timed fabrication and field repair. FAshfallCraftJob is C# CraftJob (CraftingModel.cs); FAshfallCraftTimer holds the
// engine-free timing rules of Unity Scripts/Crafting/CraftingSession.cs: one job at a time, nothing is used until
// completion, and leaving the bench, Cancel or damage stop a craft; damage, drawing or firing a weapon, or leaving play and
// the field pack stop a repair. The session supplies the clock and the state; the timer reports each end with a notice.
#pragma once

#include "CoreMinimal.h"

class FAshfallCraftingModel;
struct FAshfallCraftRecipe;

enum class EAshfallCraftTick : uint8
{
	None,
	Completed,
	Failed
};

/** One timed fabrication (or a field repair: RecipeId then holds the weapon id). Pure: the caller supplies the clock. */
class ASHFALL_API FAshfallCraftJob
{
public:
	FAshfallCraftJob(const FString& InRecipeId, const FString& InStationId, float InStartedAt, float InSeconds)
		: RecipeId(InRecipeId), StationId(InStationId), StartedAt(InStartedAt), Seconds(FMath::Max(0.f, InSeconds)) {}

	const FString RecipeId;
	const FString StationId;
	const float StartedAt;
	const float Seconds;

	float EndsAt() const { return StartedAt + Seconds; }
	bool Done(float Now) const { return Now >= EndsAt(); }
	float Progress(float Now) const { return Seconds <= 0 ? 1.f : FMath::Min(1.f, FMath::Max(0.f, (Now - StartedAt) / Seconds)); }
	float Remaining(float Now) const { return FMath::Max(0.f, EndsAt() - Now); }
};

/**
 * Drives a model's craft and repair jobs for the session (C# CraftingSession's timing half, without the world). The
 * session calls Update every frame with the game clock and whether the player is at the bench (CityState.Fabricator) and in
 * a repair state (Play or Inventory), and forwards damage and weapon handling. Notices carry the C# texts.
 */
class ASHFALL_API FAshfallCraftTimer
{
public:
	/** Bench name used when the session gives none (C# "Workbench"); repairs sign as "Field Pack". */
	static const TCHAR* DefaultBench;
	static const TCHAR* RepairBench;

	explicit FAshfallCraftTimer(FAshfallCraftingModel& InModel) : Model(InModel) {}

	/** (job, completed, reason): completed = parts used and output in the pack; otherwise nothing changed. */
	TMulticastDelegate<void(const FAshfallCraftJob&, bool, const FString&)> CraftFinished;
	TMulticastDelegate<void(const FAshfallCraftJob&, bool, const FString&)> RepairFinished;
	/** (text, signed by): the player-facing notice (C# Session.Notify). */
	TMulticastDelegate<void(const FString&, const FString&)> Notice;

	/** Fabricate at a bench: an instant schematic is made now; a timed one starts the job. True when made or started. */
	bool Craft(const FString& RecipeId, const FString& StationId, const FString& BenchTitle, float Now, FString& OutReason);
	/** Starts a field repair (from the field pack). bRepairState: the session is in Play or Inventory. */
	bool BeginFieldRepair(const FString& WeaponId, bool bRepairState, float Now, FString& OutReason);

	/** Per frame: cancels a craft away from the bench and a repair outside play/the field pack, else completes due jobs. */
	void Update(float Now, bool bAtBench, bool bRepairState);
	/** Advances the craft to Now (tests pass the job's end time). */
	void TickCraft(float Now);
	void TickRepair(float Now);
	/** Why: a short sentence for the notice (empty = the Cancel button). */
	bool CancelCraft(const FString& Why = FString());
	bool CancelRepair(const FString& Why = FString());
	/** The session state changed (C# OnSessionChanged). */
	void OnStateChanged(bool bAtBench, bool bRepairState);
	/** The player took damage: both jobs stop. */
	void OnDamaged(float Amount);
	/** A weapon was drawn or fired: a field repair stops. */
	void OnWeaponHandled();

	/** "Stabilised Pistol Grip fabricated. +12 XP · Engineering +1. Fit it to a compatible weapon." */
	FString Fabricated(const FAshfallCraftRecipe& Recipe) const;

private:
	FAshfallCraftingModel& Model;
	FString JobBench;
};
