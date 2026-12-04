// A drivable Karaveen vehicle (Unity YardMuleVehicle's scene half, RoadHaulerMechanisms, RoadHaulerLights, the driving
// camera). Physics: one simulated box chassis (the root) with Unity's WheelCollider inputs translated as raycast
// suspension per wheel (spring/damper/target position, motor and brake torque at the contact, friction-capped grip,
// anti-roll per axle, Unity's speed-cap force). The rules live in FAshfallVehicleModel. Not ChaosVehicles (see notes).
//
// Frames: every *Local* property is relative to the Unity vehicle origin, in Unreal local space (cm, +Y forward,
// -X right, +Z up), as the importer converts it. The actor itself sits at the chassis box centre (ChassisCentre).
#pragma once

#include "CoreMinimal.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "Vehicles/AshfallVehicleModel.h"
#include "AshfallVehicle.generated.h"

class AAshfallCharacter;
class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;
class USpotLightComponent;
class UStaticMesh;
class UMaterialInterface;
class UStaticMeshComponent;
class UAudioComponent;
class USoundBase;

USTRUCT()
struct FAshfallVehicleWheel
{
	GENERATED_BODY()
	/** WheelCollider centre (full compression), local to the vehicle origin, cm. */
	UPROPERTY(EditAnywhere) FVector Local = FVector::ZeroVector;
	UPROPERTY(EditAnywhere) float Radius = 42.f;
	UPROPERTY(EditAnywhere) float SuspensionDistance = 20.f;
	/** Unity N/m and N·s/m (SI; the actor converts). */
	UPROPERTY(EditAnywhere) float Spring = 22000.f;
	UPROPERTY(EditAnywhere) float Damper = 3500.f;
	UPROPERTY(EditAnywhere) float TargetPosition = .5f;
	UPROPERTY(EditAnywhere) float ForwardGrip = 1.5f;
	UPROPERTY(EditAnywhere) float SideGrip = 1.5f;
	/** Pivot names of the wheel and its upright (empty = none). */
	UPROPERTY(EditAnywhere) FName WheelPivot;
	UPROPERTY(EditAnywhere) FName UprightPivot;
};

USTRUCT()
struct FAshfallVehiclePivot
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName Name;
	/** Rest transform relative to the vehicle origin. */
	UPROPERTY(EditAnywhere) FTransform Rest;
	/** Hinges (doors, pedals): local axis and open angle. */
	UPROPERTY(EditAnywhere) FVector HingeAxis = FVector::UpVector;
	UPROPERTY(EditAnywhere) float OpenDegrees = 0.f;
};

/** C# YardMuleVehicle.AnimateMechanism: a wheel's wishbone arm pivots and its shock parts (pivot names). */
USTRUCT()
struct FAshfallVehicleSuspension
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) int32 Wheel = 0;
	UPROPERTY(EditAnywhere) TArray<FName> LowerArms;
	UPROPERTY(EditAnywhere) TArray<FName> UpperArms;
	UPROPERTY(EditAnywhere) FName ShockBody;
	UPROPERTY(EditAnywhere) FName ShockRod;
	UPROPERTY(EditAnywhere) FName Coil;
	UPROPERTY(EditAnywhere) FName Foot;
};

USTRUCT()
struct FAshfallVehiclePart
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere) TArray<TObjectPtr<UMaterialInterface>> Materials;
	/** Empty = the body; else a pivot name. Relative is to that pivot (or the vehicle origin). */
	UPROPERTY(EditAnywhere) FName Pivot;
	UPROPERTY(EditAnywhere) FTransform Relative;
	UPROPERTY(EditAnywhere) bool bCastShadows = true;
};

USTRUCT()
struct FAshfallVehicleLamp
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FTransform Local;
	UPROPERTY(EditAnywhere) bool bHeadlight = true;
	UPROPERTY(EditAnywhere) float Intensity = 2000.f;
	UPROPERTY(EditAnywhere) float AttenuationRadius = 1500.f;
	UPROPERTY(EditAnywhere) float OuterConeAngle = 30.f;
	UPROPERTY(EditAnywhere) FLinearColor Color = FLinearColor::White;
};

UCLASS()
class ASHFALL_API AAshfallVehicle : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallVehicle();

	// ---- Identity and tuning (copied into the model at BeginPlay)
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FString VehicleId = TEXT("yard_mule");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FString DisplayName = TEXT("Yard Mule");
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float BaseMass = 700;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MotorTorque = 500;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float BrakeTorque = 3000;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MaxForwardSpeed = 6;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MaxReverseSpeed = 3;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MaxSteerAngle = 24;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float SteeringWheelDegrees = 65;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float SteerRate = 90;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float AntiRoll = 4200;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float AxleReference = 2.04f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float HalfTrack = .69f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float MaxExitSpeed = .35f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float EntryRange = 2.8f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float BaseRangeMetres = 240;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float UpgradedRangeMetres = 400;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float CellRangeMetres = 250;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float UpgradedForwardSpeed = 9;
	/** Unity space envelopes (metres): saved pose, journey, rescue road. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector SavedEnvelopeCentre = FVector(80, 1, 32.5);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector SavedEnvelopeSize = FVector(40, 4, 65);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector JourneyEnvelopeCentre = FVector(-205, 1, 5);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector JourneyEnvelopeSize = FVector(650, 28, 180);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") bool bAllowRearDismount = true;

	// ---- Geometry (Unreal local to the vehicle origin, cm)
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector ChassisCentre = FVector(0, 0, 105);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector ChassisHalfSize = FVector(66, 159, 62);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector CentreOfMass = FVector(0, 0, 46);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehicleWheel> Wheels;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehiclePivot> Pivots;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehiclePart> Parts;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehicleLamp> Lamps;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FAshfallVehicleSuspension> Suspension;
	/** Road Hauler power bay (C# RoadHaulerMechanisms service hinge): clearance box centre/half size, local cm. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector ServiceBayCentre = FVector(165, 40, 300);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector ServiceBayHalfSize = FVector(55, 85, 68);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FName SteeringPivot;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector SteeringAxis = FVector(0, -.340136, .940376);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FTransform SeatHip;
	/** Driver hand targets on the wheel (C# leftHandTarget/rightHandTarget), local; unset = the clip's own hands. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") bool bHasHandTargets = false;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector LeftHandTarget = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector RightHandTarget = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector EntryPoint = FVector(175, 0, 0);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector LeftExit = FVector(165, 0, 0);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector RightExit = FVector(-165, 0, 0);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector RearExit = FVector(0, -260, 0);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector CameraFocus = FVector(0, 0, 120);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") float DrivingCameraBoom = 550;
	/** Underbody probes for the QA clearance sample (Unity underbodyXs/Zs at probe height, converted). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TArray<FVector> UnderbodyProbes;
	/** Hauler door sweep boxes (centre local, half size) left/right; zero size = no doors. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector LeftDoorSweep = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector RightDoorSweep = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FVector DoorSweepHalfSize = FVector::ZeroVector;
	/** Depot (recovery) pose in world space; unset = the BeginPlay pose. */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") bool bHasDepot = false;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") FTransform Depot;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Vehicle") TObjectPtr<USoundBase> MotorSound;

	// ---- IAshfallInteractable (enter when free; step out when this player drives)
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override { return IsOccupied() ? 300 : 0; }
	virtual bool RequiresFacingForInteraction() const override { return !IsOccupied(); }
	virtual void Interact(AAshfallCharacter* Instigator) override;

	// ---- Runtime
	FAshfallVehicleModel& Model() { return *ModelValue; }
	const FAshfallVehicleModel& Model() const { return *ModelValue; }
	bool IsOccupied() const { return Driver.IsValid(); }
	bool IsPrimary() const { return VehicleId == TEXT("yard_mule"); }
	float SpeedMps() const;
	bool Parked() const { return SpeedMps() <= MaxExitSpeed; }
	FAshfallVehicleWorld WorldFacts() const;
	/** Unity space origin pose. */
	FVector UnityPosition() const;
	float UnityYaw() const;
	FTransform OriginTransform() const;
	bool TryEnter(AAshfallCharacter* Character, FString& OutResult);
	bool TryExit(FString& OutReason);
	bool TryGetSafeExit(FVector& OutFeet) const;
	/** C# ResetToDepot / TryRecover (the Mule's cargo run is recovered by the mission actor). */
	bool TryRecover(FString& OutMessage);
	/** Places the vehicle at a Unity-space pose (restore, rescue staging, QA). */
	void SetUnityPose(const FVector& UnityPos, float UnityYawDegrees);
	/** C# Restore: rules state, then a supported pose or the depot. */
	void RestoreState(const FAshfallVehicleState* State);
	TSharedRef<FJsonObject> NativeSnapshot() const;
	/** C# RoadHaulerMechanisms.ToggleService: opens or closes the power bay when parked, empty and clear. */
	bool ToggleServiceBay(FString& OutReason);
	bool ServiceBayOpen() const { return bServiceOpen; }
	/** QA: drive input override for seconds (throttle/steer -1..1, brake). */
	void SetQaInput(const FVector2D& Move, bool bBrake, float Seconds);
	/** Loaded cargo mass (kg), set by the mission actor. */
	TFunction<float()> LoadedMassKg;
	/** True while a crate is in the player's hands (blocks entry and service). */
	TFunction<bool()> CargoBlocks;

	static AAshfallVehicle* Driven() { return DrivenVehicle.Get(); }
	static AAshfallVehicle* FindById(const UWorld* World, const FString& Id);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void BuildComponents();
	void ApplyPhysics(float Dt, const FVector2D& Move, bool bBraking);
	void UpdateVisuals(float Dt);
	void UpdateCamera();
	void UpdateDriverPose();
	float SeatedSince = 0.f;
	void FinishExit(const FVector& Feet);
	bool DoorClear(bool bRight) const;
	bool PoseClear(const FTransform& Origin) const;
	bool SupportedAt(const FTransform& Origin) const;
	bool Trace(const FVector& From, const FVector& To, FHitResult& OutHit) const;
	bool PlayInput() const;
	UFUNCTION() void OnChassisHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherComp, FVector Impulse, const FHitResult& Hit);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Chassis;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> CameraArm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> DriveCamera;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<USceneComponent>> PivotComponents;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PartComponents;
	UPROPERTY(Transient) TArray<TObjectPtr<USpotLightComponent>> LampComponents;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> MotorAudio;

	TUniquePtr<FAshfallVehicleModel> ModelValue;
	TWeakObjectPtr<AAshfallCharacter> Driver;
	static TWeakObjectPtr<AAshfallVehicle> DrivenVehicle;
	struct FWheelState { bool bGrounded = false; float Compression = 0, Extension = 0, PrevCompression = 0, Spin = 0, SteerDegrees = 0, Torque = 0, Load = 0; FVector Contact = FVector::ZeroVector, Normal = FVector::UpVector; };
	TArray<FWheelState> WheelState;
	FAshfallDriveOutput LastDrive;
	FVector LastFuelPosition = FVector::ZeroVector;
	bool bFuelKnown = false;
	float TransitionUntil = 0.f;
	bool bExitRight = false;
	float DoorWeight = 0.f;
	bool bServiceOpen = false;
	float ServiceWeight = 0.f;
	float PreviousViewYaw = 0.f, PreviousViewPitch = 0.f;
	FTransform InitialPose;
	FString LastEntryResult = TEXT("not_attempted");
	int32 EntryAttempts = 0;
	FVector2D QaMove = FVector2D::ZeroVector;
	bool bQaBrake = false;
	float QaUntil = 0.f;
};
