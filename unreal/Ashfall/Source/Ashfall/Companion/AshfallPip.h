// Pip, the maintenance walker (Unity Berms/PipWalker, PipLeg, PipCompanion, PipSpeech, PipRadialMenu's commands,
// FirstRobotEncounter's rescue receipts). The rules are in AshfallPipRules; this actor builds the rigid model from its
// joints, walks with the bounded local navigation over real traces, poses the legs, docks on the driven Mule, speaks the
// baked lines and owns the "pip" save section. The optional live helper (PipBrainClient) is off unless the game runs
// with -athen-pip-live and never under --athen-qa.
#pragma once

#include "CoreMinimal.h"
#include "Companion/AshfallPipRules.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Character.h"
#include "Vehicles/AshfallVehicle.h"

class FAshfallPipBrainClient;
enum class EAshfallPipAiState : uint8;
#include "AshfallPip.generated.h"

class AAshfallPip;
class AAshfallVehicleDirector;
class UAudioComponent;
class USceneComponent;
class USoundBase;
class UStaticMeshComponent;

USTRUCT()
struct FAshfallPipJoint
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName Name;
	UPROPERTY(EditAnywhere) FName Parent;
	/** Rest transform relative to the parent joint (or the actor), Unreal space. */
	UPROPERTY(EditAnywhere) FTransform Rest;
};

UENUM()
enum class EAshfallPipPostKind : uint8 { Tray, BrushRack, SpindleRack, Shop };

UCLASS()
class ASHFALL_API AAshfallPipPost : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()
public:
	AAshfallPipPost();
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") EAshfallPipPostKind Kind = EAshfallPipPostKind::Tray;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") float Range = 250.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<AAshfallPip> Pip;
	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override;
	virtual void Interact(AAshfallCharacter* Instigator) override;
};

/** A threat Pip can see (the combat area fills these; Unity FeralDroid.Active). */
struct FAshfallPipThreat
{
	FString Name;
	FVector Position = FVector::ZeroVector;
	FVector AimPoint = FVector::ZeroVector;
	bool bAlive = true;
	bool bOrganic = false;
	bool bEngaged = true;
	TWeakObjectPtr<AActor> Actor;
};

UCLASS()
class ASHFALL_API AAshfallPip : public ACharacter
{
	GENERATED_BODY()
public:
	AAshfallPip(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

	// ---- Model (importer: PipMaintenance joints and parts, the strut)
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TArray<FAshfallPipJoint> Joints;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TArray<FAshfallVehiclePart> Parts;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<UStaticMesh> StrutMesh;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") float StrutTravel = .16f;

	// ---- Rescue (Unity FirstRobotEncounter; world transforms)
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform FieldSeat;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform FieldBay;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform ShopSeat;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform ShopBay;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform LegacyFieldSeat;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FTransform LegacyFieldBay;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") bool bHasLegacySeats = false;
	/** Unity Bounds westRoad (Unity metres). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FVector WestRoadCentre = FVector(-69, 0, -5);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FVector WestRoadSize = FVector(39, 7, 27);
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") float HearingRange = 12.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") float ParkingRange = 5.f;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString DistressCall;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString FirstAnswer;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString FieldAnswer;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString LinkRequest;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString LinkedAnswer;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") FString WaitingAnswer;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<USoundBase> Call;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<AAshfallVehicleDirector> Director;
	/** Racks (their parts are hidden when taken). */
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<AActor> BrushPart;
	UPROPERTY(EditAnywhere, Category = "Ashfall|Pip") TObjectPtr<AActor> SpindlePart;

	// ---- Profile (port/data/pip_companion.json, read at BeginPlay)
	float SightRange = 12, GuardRadius = 8, AttackLeash = 14, CommandRange = 14, InspectSeconds = 4;
	float PulseRange = 2.6f, PulseCooldown = 6, PulseDamage = 10, StunSeconds = .8f;
	float ObservationInterval = 35, LingerSeconds = 14, OnlineRetrySeconds = 45, SpeechVolume = .85f;

	// ---- Companion state and commands (the radial menu's data for the interface agent)
	FAshfallPipCompanionModel& Companion() { return CompanionValue; }
	bool Available() const;
	bool Working() const;
	bool CanCommand() const { return Working() && !AAshfallVehicle::Driven(); }
	bool Folded() const { return Kneel >= .99f; }
	static TArray<FString> RadialNames();
	/** C# PipRadialMenu.Commit: 0 Assist, 1 Stay, 2 Guard (at GuardPoint), 3 Attack (the aimed threat), 4 Recall, 5 Ideas, 6 Mount/Dismount Mule. */
	void CommitCommand(int32 Selection, const TOptional<FVector>& GuardPoint = TOptional<FVector>(), const FString& Enemy = FString());
	bool CommitStealthSabotage(const FVector& TargetUnity, FString& OutMessage);
	bool DetonateBreachCharge(FString& OutMessage);
	bool IsStealthSabotaging() const { return bStealthSabotage; }
	bool IsChargeArmed() const { return bChargeArmed; }
	float ChargeFuseSeconds() const { return bChargeArmed ? ChargeFuseRemaining : 0.f; }
	FVector ArmedChargeUnity() const { return ChargePosUnity; }
	bool IsMountedOn(const AAshfallVehicle* Vehicle) const;
	bool TryMountOnVehicle(AAshfallVehicle* Vehicle, FString& OutMessage);
	bool TryUnmountFromVehicle(FString& OutMessage);
	AAshfallVehicle* GetMountedVehicle() const { return MountedVehicle.Get(); }
	/** Captions for the interface (speaker, text, seconds). */
	static TMulticastDelegate<void(const FString&, const FString&, float)> OnCaption;
	/** Combat area hooks: visible threats, and the maintenance pulse (EMP + damage) on one. */
	TFunction<TArray<FAshfallPipThreat>()> Threats;
	TFunction<void(const FAshfallPipThreat&, float Damage, float StunSeconds)> Pulse;

	/** One-shot lore/location observation entry (proximity or story-flag triggered). */
	struct FAshfallPipLoreCue
	{
		const TCHAR* Id;
		const TCHAR* Group;
		FVector UnityPos;
		float RadiusMetres;
		const TCHAR* RequiredFlag;
		bool bRequireStorm;
	};
	static const TArray<FAshfallPipLoreCue>& LoreCues();
	bool CheckLoreObservation(float Now);

	// ---- Rescue verbs (posts)
	void UsePost(EAshfallPipPostKind Kind);
	FString PostPrompt(EAshfallPipPostKind Kind) const;
	bool PostEnabled(EAshfallPipPostKind Kind) const;
	FVector PostLocation(EAshfallPipPostKind Kind) const;
	bool OnBed() const;
	float BedMass() const { return OnBed() ? 18.f : 0.f; }
	TSharedRef<FJsonObject> NativeSnapshot() const;

	// ---- StateTree & ACharacter hooks
	FVector GetFeetLocation() const;
	EAshfallPipAiState ResolveStateTreeState() const;
	void EvaluateStateTreeSensors(float Dt);
	void StepStateTreeState(EAshfallPipAiState State, float Dt);
	bool IsStateTreeActive() const;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	class FAshfallSessionCore* Core() const;
	class AAshfallCharacter* Player() const;
	bool Has(const TCHAR* Flag) const;
	void Record(const TCHAR* Receipt);
	void Say(const FString& Group, bool bInterrupt);
	void SayText(const FString& Text, USoundBase* Sound);
	void Tell(const FString& Text);
	void BuildModel();
	void Walk(float Dt);
	void Pose(bool bFolded, float Dt, bool bImmediate);
	void SenseThreats();
	bool StageMule(bool bField);
	void AddMissions(TArray<struct FAshfallMission>& Missions) const;
	FTransform DurableSeat() const;
	bool MuleAt(const FTransform& Bay) const;
	bool MuleParked() const;
	bool NeedsFieldRecovery() const;
	bool PlayerNear(const FVector& At, float RangeCm) const;

	void SetFeetLocation(const FVector& FeetUnreal);
	void SetFeetTransform(const FTransform& FeetTf);
	void SetDockedMode(bool bDocked);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Pip", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USceneComponent> VisualRoot;

	UPROPERTY(Transient) TMap<FName, TObjectPtr<USceneComponent>> JointComponents;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PartComponents;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Struts;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Speaker;

	FAshfallPipCompanionModel CompanionValue;
	/** Optional live helper; created only when FAshfallPipBrainClient::Enabled() (never in QA). */
	TSharedPtr<FAshfallPipBrainClient> Brain;
	void LocalHint();
	FAshfallPipLines Lines;
	FAshfallPipLegGeometry Legs[2];
	TArray<FVector> Path;
	FVector PathTarget = FVector::ZeroVector;
	FVector LastCrowdGoal = FVector::ZeroVector;
	bool bCrowdMoveActive = false;
	bool bDockedCollisionMode = false;
	float CrowdStuck = 0.f, CrowdRetryAt = 0.f;
	float NextPath = 0, Stuck = 0, BlockedCallAt = 0, NextCall = 0, NextSense = 0, NextPulse = 0, NextThreatVoice = 0, LastLocalAt = -99, LastLoreAt = -99, SpeakingUntil = 0;
	float Phase = 0, GaitSpeed = 0, Kneel = 1, Gaze = 0, LeftKnee = 124, RightKnee = 124;
	bool bWasRiding = false, bWasAvailable = false;
	int32 Pulses = 0, LocalCount = 0;
	FString LastText, LastThreat;
	TOptional<FAshfallPipThreat> Enemy;
	TWeakObjectPtr<AAshfallVehicle> MountedVehicle;
	FString PendingMountedVehicleId;
	bool bMountedOnHardpoint = false;
	bool bStealthSabotage = false;
	FVector SabotageTargetUnity = FVector::ZeroVector;
	bool bChargeArmed = false;
	FVector ChargePosUnity = FVector::ZeroVector;
	float ChargeFuseRemaining = 0.f;
	float ChargePulseTimer = 0.f;
};
