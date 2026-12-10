// The world half of GameSession that the session core leaves out (port/NOTES-interact.md): the Lattice Jack and relay
// travel (FastTravelToTerminal / FastTravelToWard, the grid's travel and combat-lock hooks), wake points (after the
// bunk, on Continue at the bunk or the last unlocked terminal), the pack set-down (Unity PackDrop, G), photo mode's
// key (P) and camera (Photo/AshfallPhotoCamera), the fabricator fallback of the "fabricator" dialogue action, and the
// dev.interact.* QA commands with the "interact" snapshot block. Spawns the interaction actors from interact.json when
// the level has none (the importer step `interact` places them otherwise).
#pragma once

#include "CoreMinimal.h"
#include "Interact/AshfallInteractData.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallInteractSubsystem.generated.h"

class AAshfallCharacter;
class AAshfallDroppedPack;
class AAshfallLatticeTerminal;
class AAshfallPhotoCamera;
class FJsonObject;
class UAshfallSessionSubsystem;
class UStaticMeshComponent;

UCLASS()
class ASHFALL_API UAshfallInteractSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallInteractSubsystem* Get(const UObject* WorldContext);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableWhenPaused() const override { return true; }

	const FAshfallInteractData& Data() const { return FAshfallInteractData::Get(); }

	// ---- GameSession world parts
	/** Unity GameSession.WakeAt: feet at the point (Unity metres), facing its yaw, view pitch (default 8). */
	void WakeAt(const FVector& UnityFeet, float UnityYaw, float UnityPitch = 8.f);
	/** LatticeTerminalLogic.AnyDroidEngaged. */
	bool AnyDroidEngaged() const;
	/** From the grid: travel to an unlocked Outer Berms relay (notices as Unity). */
	bool FastTravelToTerminal(const FString& TerminalId, FString& OutWhy);
	/** From a relay back to Ward's Lattice Jack. */
	bool FastTravelToWard(AAshfallLatticeTerminal* From);
	void SetLastTerminal(const FString& TerminalId);
	bool UnlockTerminal(const FString& TerminalId);

	// ---- Pack set-down (Unity PackDrop)
	bool IsPackDown() const { return bPackDown; }
	const FVector& PackGroundLocation() const { return PackGround; }
	bool PackInReach() const;
	float PackDistance() const;
	/** G in play: set the pack down or pick it up (as Unity Update). */
	void PressPackKey();
	bool SetPackDown();
	void PickUpPack(const FString& Notice);

	// ---- Photo
	AAshfallPhotoCamera* GetPhotoCamera() const { return PhotoCamera.Get(); }
	/** P in play (Unity PhotoMode.Open). */
	bool OpenPhoto();

	// ---- QA
	void AppendSnapshot(const TSharedRef<FJsonObject>& Snapshot) const;
	bool HandleCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError);

	/** Counts of actors spawned at BeginPlay because the level had none (QA). */
	int32 SpawnedFallback = 0;
	int32 SpawnedBerms = 0;
	int32 Wakes = 0;
	FString LastWake;

private:
	UAshfallSessionSubsystem* Session() const;
	AAshfallCharacter* Player() const;
	void SpawnMissingActors();
	void BindHooks();
	void BindJobBoardCallbacks();
	void UnbindHooks();
	void ApplyContinueWake();
	void Notify(const FString& Text, const FString& Speaker) const;
	void Cue(const TCHAR* Name) const;
	void WrapCapacity();
	void ClearPack();
	void SyncWornPack();
	void EnsureBunkHook();
	void SyncJobPickups();
	bool PlayerOutside() const;
	bool PlayerAlive() const;
	bool PackWorn() const;
	bool InPlay() const;

	bool bBegun = false;
	bool bWakeChecked = false;
	bool bPackDown = false;
	bool bBunkHookBound = false;
	FVector PackGround = FVector::ZeroVector;   // Unreal cm
	float SavedWalk = 0.f, SavedRun = 0.f;
	TWeakObjectPtr<AAshfallDroppedPack> DroppedPack;
	TWeakObjectPtr<UStaticMeshComponent> WornPackMesh;
	const void* WrappedCharacter = nullptr;
	TFunction<FString(const TMap<FName, int32>&)> InnerCapacity;
	TWeakObjectPtr<AAshfallPhotoCamera> PhotoCamera;
	FDelegateHandle QaHandle, SnapshotHandle, SavedHandle, JobsChangedHandle, JobAcceptedHandle, CoreChangedHandle;
	const class FAshfallJobBoardModel* BoundJobBoard = nullptr;
	uint64 PhotoClosedFrame = 0;
};
