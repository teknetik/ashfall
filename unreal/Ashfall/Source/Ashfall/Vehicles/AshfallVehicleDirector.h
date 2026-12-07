// The scene half of the cargo mission, the Mule workshop/journey posts and the vehicle save sections: one placed
// director (Unity KaraveenCargoMission + YardMuleService + RoadHaulerService + BermsJourney posts + KaraveenVehicleSaves
// + KaraveenVehicleQa), its interactable posts and the three provision crates. It registers with the session core:
// save sections "yardMule" and "vehicles", journal missions, QA snapshot field "vehicles" and dev.vehicle.* commands.
#pragma once

#include "CoreMinimal.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "Vehicles/AshfallCargoMission.h"
#include "Vehicles/AshfallMuleWorkshop.h"
#include "Vehicles/AshfallVehicle.h"
#include "AshfallVehicleDirector.generated.h"

class AAshfallVehicleDirector;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USoundBase;
class UStaticMeshComponent;

/** What a post does when used (Unity: which WorldInteractable it is). */
UENUM()
enum class EAshfallPostKind : uint8
{
	Dispatch, Loading, Receiver, Cancel,
	MuleRepair, MuleMotor, MuleRecovery,
	HaulerRepair, HaulerMotor, HaulerRecovery,
	Upgrade, DepartureBoard, HaulerServiceBay
};

UCLASS()
class ASHFALL_API AAshfallVehiclePost : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()
public:
	AAshfallVehiclePost();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") EAshfallPostKind Kind = EAshfallPostKind::Dispatch;
	/** Upgrade order index. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") int32 Index = 0;
	/** Unity WorldInteractable.range (cm). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float Range = 250.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TObjectPtr<AAshfallVehicleDirector> Director;

	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override;
	virtual bool RequiresFacingForInteraction() const override;
	virtual void Interact(AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallCargoCrate : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()
public:
	AAshfallCargoCrate();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") int32 Index = 0;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float Range = 210.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TObjectPtr<AAshfallVehicleDirector> Director;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehiclePart> Parts;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector CollisionHalfSize = FVector(27, 27, 26);

	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation(); }
	virtual float GetInteractionRadius() const override;
	virtual void Interact(AAshfallCharacter* Instigator) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;
	/** Collision only at rest on the ground (C# SetHandling: off on the moving vehicle and in hands). */
	void SetCollision(bool bOn);

private:
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PartComponents;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UBoxComponent> Box;
};

UCLASS()
class ASHFALL_API AAshfallVehicleDirector : public AActor
{
	GENERATED_BODY()
public:
	AAshfallVehicleDirector();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TObjectPtr<AAshfallVehicle> Mule;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TObjectPtr<AAshfallVehicle> Hauler;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage") TObjectPtr<AAshfallVehicle> PersonalMule;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage") FVector GarageBay1Center = FVector(-6500.f, -1400.f, 0.f);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<TObjectPtr<AAshfallCargoCrate>> Crates;
	/** World seats (Unreal space): source slots, Mule cargo sockets (local to the Mule origin), receiving slots. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FTransform> SourceSlots;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FTransform> CargoSocketsLocal;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FTransform> ReceiverSlots;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector ReceiverBay = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float ReceiverBayRadius = 6.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float CargoHandlingRange = 3.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MaxHandlingSpeed = .35f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") int32 RewardCredits = 30;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FString DestinationName = TEXT("Freight receiving");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float CarryMassKg = 18.f;
	/** Dispatch lines: key, caption text, sound (C# KaraveenMissionVoice). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FString> VoiceKeys;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FString> VoiceTexts;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<TObjectPtr<USoundBase>> VoiceSounds;
	/** Posts by kind (the importer places them). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<TObjectPtr<AAshfallVehiclePost>> Posts;
	/** Expedition work orders (C# BermsJourney.upgrades): id, title, recipe, part, donor, brief, reward, kind, fee. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FString> UpgradeRows;
	/** Seconds the cargo pickup / placement take without authored clips (C# fallbacks). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float PickupSeconds = 1.35f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float PlaceSeconds = 1.25f;
	/** Carry socket in front of the player (C# CargoCarrySocket offset .80 up, .58 ahead), cm. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector CarryOffset = FVector(58, 0, 80);
	/** C# CargoPlayerAnimation.assistanceRange / approachTimeout and the crate grips (CargoCrateInteractable). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float AssistanceRange = 5.5f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float ApproachTimeout = 8.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float GripHalfWidth = .27f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float GripHeight = .26f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float GripForwardOffset = -.14f;

	FAshfallCargoMission* Mission() const { return MissionValue.Get(); }
	FAshfallMuleWorkshop* Workshop() const { return WorkshopValue.Get(); }
	void UsePost(const AAshfallVehiclePost& Post);
	FString PostPrompt(const AAshfallVehiclePost& Post) const;
	bool PostEnabled(const AAshfallVehiclePost& Post) const;
	FVector PostInteractionLocation(const AAshfallVehiclePost& Post) const;
	float PostInteractionRadius(const AAshfallVehiclePost& Post) const;
	int32 PostInteractionPriority(const AAshfallVehiclePost& Post) const;
	bool PostRequiresFacing(const AAshfallVehiclePost& Post) const;
	bool PlayerNear(const FVector& Point, float Range) const;
	FAshfallCargoMotion& Motion() { return MotionValue; }
	/** Pip's rescue (the companion area) plugs in here: tray in hands, bed mass, recover. */
	TFunction<bool()> RescueInHands;
	TFunction<float()> RescueBedMass;
	TFunction<void()> RescueRecover;
	TFunction<void()> RescueLoadTray;
	TSharedRef<FJsonObject> NativeSnapshot() const;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	class FAshfallSessionCore* Core() const;
	class AAshfallCharacter* Player() const;
	bool CanUse() const;
	void SeatCrates();
	FTransform CarryTransform() const;
	bool BeginMotion(int32 Index, bool bPick, bool bBed, TFunction<void()> Commit);
	void StartMotionNow();
	void UpdateApproach(float Dt);
	void UpdateBodyPose();
	void UpdateReceiverDropIndicators(float Dt);
	FVector ReceiverSlotsCentroid(bool bUnfilledOnly = true) const;
	void GripsOf(const AAshfallCargoCrate* Crate, FVector& OutLeft, FVector& OutRight) const;
	bool HandleCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, FString& OutError);
	AAshfallVehiclePost* PostOf(EAshfallPostKind Kind, int32 Index = 0) const;
	void SpawnModularPartPointsFor(AAshfallVehicle* Vehicle, bool bFullSet);
	void UpdateGarageProgression(float Dt);

	TUniquePtr<FAshfallCargoMission> MissionValue;
	TUniquePtr<FAshfallMuleWorkshop> WorkshopValue;
	FAshfallCargoMotion MotionValue;
	FAshfallCargoMotor MotorState;
	int32 MotionCrate = -1;
	FTransform MotionFrom, MotionTo;
	FTransform LoadingLocal = FTransform::Identity;
	bool bHasLoadingLocal = false;
	bool bMotionToBed = false;
	TFunction<void()> MotionCommit;
	bool bMotionPick = false;
	FName MotionRole;
	float MotionDuration = 1.f;
	/** The walk to the handling stance before the clip starts (C# Approaching phase), Unreal world points. */
	TArray<FVector> ApproachPath;
	int32 ApproachIndex = 0;
	float ApproachSeconds = 0.f;
	float HoldClock = 0.f;
	float DropPulseClock = 0.f;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> VoiceAudio;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> ReceiverDropPads;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> ReceiverDropGhosts;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> ReceiverDropPadMids;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> ReceiverDropGhostMids;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> ReceiverDropLight;
	bool bDropIndicatorsBuilt = false;
	FDelegateHandle MuleChanged, HaulerChanged, PersonalMuleChanged;
	UPROPERTY(Transient) TArray<TObjectPtr<class AAshfallMulePartPoint>> SpawnedPartPoints;
	FVector PersonalMuleLastDrivePos = FVector::ZeroVector;
	float PersonalMuleDrivenMeters = 0.f;
	bool bHasPersonalDrivePos = false;
	FString LastStance;
};
