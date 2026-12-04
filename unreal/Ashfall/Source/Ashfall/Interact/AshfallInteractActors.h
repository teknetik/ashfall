// The world objects behind the interactions (port/NOTES-interact.md), placed by the importer step `interact`
// (Content/Python/ashfall/place_interact.py) or, when a level has none, spawned at BeginPlay by UAshfallInteractSubsystem
// from interact.json. Unity sources: GameSession (Lattice Jack point), LatticeTerminal, WardHome, HomeDoor,
// CameraConfineZone, PackDrop's ground pack, WorldInteractable (reach and prompt).
#pragma once

#include "CoreMinimal.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "Interact/AshfallInteractRules.h"
#include "UI/AshfallInterfaceAudio.h"
#include "AshfallInteractActors.generated.h"

class UStaticMeshComponent;
class UBoxComponent;
class UAshfallSessionSubsystem;

/** A WorldInteractable: prompt, Unity reach (3D, metres, from the feet) and Use. A point that is not usable reports a
 * negative reach, so the interaction scan never offers it (Unity: the WorldInteractable component disabled). */
UCLASS(Abstract)
class ASHFALL_API AAshfallInteractPointActor : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallInteractPointActor();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString UnityPath;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString Prompt = TEXT("E · Use");
	/** WorldInteractable.range, metres (3D distance from the player's feet, as Unity). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") float RangeMetres = 2.4f;

	/** Unity WorldInteractable.enabled. */
	void SetUsable(bool bInUsable) { bUsable = bInUsable; }
	bool IsUsable() const { return bUsable; }

	virtual FText GetInteractionPrompt() const override { return FText::FromString(Prompt); }
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override;
	virtual void Interact(class AAshfallCharacter* Instigator) override {}

protected:
	UAshfallSessionSubsystem* Session() const;
	void Cue(EAshfallCue Which) const;
	bool bUsable = true;
};

/** Ward's Lattice Jack (GameSession.latticePoint, latticeRange 3.15 m): E opens the sector grid. */
UCLASS()
class ASHFALL_API AAshfallLatticeJack : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallLatticeJack();
	virtual int32 GetInteractionPriority() const override { return 100; }
	virtual bool RequiresFacingForInteraction() const override { return false; }
	virtual void Interact(class AAshfallCharacter* Instigator) override;
};

/** A key-gated Field Lattice Terminal in the Outer Berms (Unity LatticeTerminal): unlock, save, travel to Ward. */
UCLASS()
class ASHFALL_API AAshfallLatticeTerminal : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallLatticeTerminal();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString TerminalId = TEXT("berms_mid");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString DisplayName = TEXT("Waystation Lattice Relay");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString RequiredKeyId = TEXT("berms_relay_key");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") bool bConsumeKeyOnUnlock = false;
	/** Wake / arrival point, Unity feet position (metres) and yaw. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FVector WakeUnity = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") float WakeYaw = 0.f;

	bool Unlocked() const;
	bool HasKey() const;
	bool TravelArmed() const;
	AshfallLatticeTerminal::EOutcome Use();
	bool TryUnlock();
	bool ManualSave();
	bool FastTravelToWard();
	virtual void Interact(class AAshfallCharacter* Instigator) override { Use(); }
	virtual void Tick(float DeltaSeconds) override;
	static AAshfallLatticeTerminal* FindById(const UWorld* World, const FString& Id);

private:
	void SyncVisuals();
	double TravelArmUntil = -1.0;
	int32 LastOnline = -1;
};

/** WardHome's locker (stash window) and bunk (rest window): usable once leased. */
UCLASS()
class ASHFALL_API AAshfallHomeLocker : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallHomeLocker();
	virtual void Interact(class AAshfallCharacter* Instigator) override;
	virtual void Tick(float DeltaSeconds) override;
};

UCLASS()
class ASHFALL_API AAshfallHomeBunk : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallHomeBunk();
	virtual void Interact(class AAshfallCharacter* Instigator) override;
	virtual void Tick(float DeltaSeconds) override;
};

/**
 * HomeDoor: locked until the lease (E says who holds the roll); then swings open as the tenant comes near and closes
 * once they have gone. Takes over the importer's door-leaf instance (hides it in its instanced component and draws a
 * movable copy on a hinge) and switches the leaf's box in the collider set off while the door is open.
 */
UCLASS()
class ASHFALL_API AAshfallHomeDoor : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallHomeDoor();
	FAshfallHomeDoorModel Model;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FString LockedNotice = TEXT("Locked. Linn on the hill keeps the housing roll for these homes.");
	virtual void Interact(class AAshfallCharacter* Instigator) override;
	virtual void Tick(float DeltaSeconds) override;
	bool HasLeaf() const { return LeafMesh != nullptr; }
	bool HasLeafCollider() const { return LeafCollider.IsValid(); }
	bool LeafColliderOn() const;
	float LeafYaw() const;

protected:
	virtual void BeginPlay() override;

private:
	void TakeOverLeaf();
	void FindLeafCollider();
	UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> Hinge;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LeafMesh;
	TWeakObjectPtr<class UPrimitiveComponent> LeafCollider;
	FQuat HingeClosed = FQuat::Identity;
	bool bTookOver = false;
	float RetryTimer = 0.f;
	int32 Attempts = 0;
};

/** CameraConfineZone: while the player's chest is in the box the follow camera holds first person. */
UCLASS()
class ASHFALL_API AAshfallCameraConfineZone : public AActor
{
	GENERATED_BODY()
public:
	AAshfallCameraConfineZone();
	/** Box in this zone's Unity local space (metres), as CameraConfineZone.center / size. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FVector CenterUnity = FVector(0, 1.2, 0);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FVector SizeUnity = FVector(5.8, 2.3, 2.2);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") float ChestHeight = 1.1f;
	/** The zone's Unity transform (position metres, rotation [x,y,z,w]). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FVector OriginUnity = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Interact") FQuat RotationUnity = FQuat::Identity;
	bool IsInside() const { return bInside; }
	virtual void Tick(float DeltaSeconds) override;
protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
	bool bInside = false;
};

/** PackDrop's pack on the ground: a marked site with an E prompt to pick it up. */
UCLASS()
class ASHFALL_API AAshfallDroppedPack : public AAshfallInteractPointActor
{
	GENERATED_BODY()
public:
	AAshfallDroppedPack();
	virtual void Interact(class AAshfallCharacter* Instigator) override;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
};
