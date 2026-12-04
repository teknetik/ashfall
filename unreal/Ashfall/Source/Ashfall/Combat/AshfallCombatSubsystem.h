// The Outer Berms combat loop's glue (a world subsystem, so Player/, Qa/ and UI/ stay untouched):
// - adds UAshfallHealthComponent + UAshfallPlayerCombat to the player pawn once it exists, and fills the session core's
//   combat hooks (Health, Heal, RestoreHealth, HasNanoWeapon, Recharge, ToggleDraw) and the field orders' encounter and
//   range-plate hooks;
// - routes hotbar keys 1-6 in play to UAshfallSessionSubsystem::UseHotbar (1/2 draw through ToggleDraw);
// - runs the field primer (Unity BermsTutorial): gate marker, ARMS LOCKER, draw, three plates, first contact, depot;
// - spawns the combat places from world.json when the level has none placed (runtime fallback for an un-re-placed map);
// - adds the "combat" object to the QA snapshot and answers dev.combat.* (through the session subsystem's extension
//   delegates, port/NOTES-combat.md).
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Combat/AshfallCombatRuntimeRules.h"
#include "Dom/JsonObject.h"
#include "AshfallCombatSubsystem.generated.h"

class AAshfallCharacter;
class AAshfallDroidEncounter;
class AAshfallArmsLocker;
class UAshfallPlayerCombat;
class FAshfallSessionCore;

UCLASS()
class ASHFALL_API UAshfallCombatSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	UAshfallPlayerCombat* GetPlayerCombat() const { return PlayerCombat.Get(); }

	// ---- primer (C# BermsTutorial)
	EAshfallBermsStep Step() const { return PrimerStep; }
	int32 TargetsDown() const;
	int32 TargetsTotal() const;
	FString Objective() const;
	/** The ARMS LOCKER at Ossa's post. */
	void TakePistol();
	/** RangeResetStation. */
	void ResetRange();
	/** Save restore / QA: put the primer at a step with that step's world state. */
	void RestoreStep(EAshfallBermsStep NewStep);

	// ---- QA
	void AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot);
	void HandleQa(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError);

private:
	bool TryBind();
	void BindHooks();
	void UnbindHooks();
	void EnsurePlaces();
	void PrimerTick();
	void Advance(EAshfallBermsStep NewStep, const FString& Line);
	void Finish();
	void ApplyRepeatRule();
	void OnTargetDown();
	void OnNumberKey(int32 Number);
	void OnPlayerDowned();
	FString Line(const TCHAR* Field) const;
	FAshfallSessionCore* Core() const;
	AAshfallDroidEncounter* EncounterForKey(const FString& Key) const;

	TWeakObjectPtr<AAshfallCharacter> Character;
	TWeakObjectPtr<UAshfallPlayerCombat> PlayerCombat;
	TWeakObjectPtr<AAshfallArmsLocker> Locker;
	TWeakObjectPtr<AAshfallDroidEncounter> FirstContact, Depot;
	FDelegateHandle NumberHandle, SnapshotHandle, CommandHandle;
	EAshfallBermsStep PrimerStep = EAshfallBermsStep::Approach;
	FString KnownStepName;
	FVector GateMarker = FVector(-57, 0, 1);
	float StartRadius = 12.f, ShowWestOf = -30.f;
	bool bBound = false, bPlacesChecked = false, bTargetsBound = false;
	int32 RuntimeSpawned = 0;
	float BindClock = 0.f;
};
