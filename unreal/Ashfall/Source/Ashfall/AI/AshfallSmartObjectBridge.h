// Living-city Smart Object anchors and claim-lease bridge for Ward residents (CookfireWarm, RailingLean,
// MarketBrowse, AwningShelter). Supports optional USmartObjectComponent when SmartObjectsModule is loaded while
// keeping zero hard plugin/module dependency on Ashfall.Build.cs.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "AshfallSmartObjectBridge.generated.h"

class USceneComponent;
class AAshfallSmartSlotActor;

UENUM(BlueprintType)
enum class EAshfallSmartActivity : uint8
{
	None = 0,
	CookfireWarm,
	RailingLean,
	MarketBrowse,
	AwningShelter,
	WeldStation,
	UnderVehicleWork,
	EngineDiagnose,
	CargoLoad,
	BenchFabricate
};

/** Runtime lease returned to a resident when claiming an AAshfallSmartSlotActor. */
USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallSmartSlotLease
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	int32 SlotId = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	TWeakObjectPtr<AAshfallSmartSlotActor> SlotActor;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	EAshfallSmartActivity Activity = EAshfallSmartActivity::None;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	FVector SlotLocationUe = FVector::ZeroVector;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	float FacingYawUnreal = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	float DurationSeconds = 18.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	float LookDistanceCm = 150.f;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	double ClaimTimeSeconds = 0.0;

	UPROPERTY(BlueprintReadOnly, Category = "Ashfall|SmartObject")
	double ExpireTimeSeconds = 0.0;

	bool IsValid() const
	{
		return Activity != EAshfallSmartActivity::None && (SlotActor.IsValid() || SlotId != INDEX_NONE);
	}
};

/** Pure snapshot descriptor used by FAshfallSmartObjectMath for deterministic scoring and selection. */
struct ASHFALL_API FAshfallSmartSlotDesc
{
	int32 SlotId = INDEX_NONE;
	EAshfallSmartActivity Activity = EAshfallSmartActivity::None;
	FVector LocationUe = FVector::ZeroVector;
	float FacingYawUnreal = 0.f;
	float InteractionDurationSeconds = 18.f;
	float WeatherPriority = 1.0f;
	bool bOccupied = false;
	bool bOwnedByRequester = false;
};

/** Pure math/scoring helpers for Smart Slot selection, weather weighting, lease expiration, and gaze targeting. */
struct ASHFALL_API FAshfallSmartObjectMath
{
	static constexpr float InclementVisibilityThreshold = 0.75f;

	/** True when dust front visibility drops below 0.75 or storm flag is active. */
	static bool IsInclementWeather(float WeatherVisibility, bool bStormy = false);

	/** Activity weight factoring in weather state and per-slot WeatherPriority multiplier. */
	static float ComputeActivityWeight(EAshfallSmartActivity Activity, float WeatherPriority, bool bInclementWeather);

	/** Returns positive score for an eligible, unclaimed (or requester-owned) slot within SearchRadiusCm; < 0 if ineligible. */
	static float ScoreSlot(const FAshfallSmartSlotDesc& Slot, const FVector& NearLocationUe, float SearchRadiusCm, bool bInclementWeather);

	/** Selects highest-scoring slot index from Candidates; returns INDEX_NONE if none are eligible. */
	static int32 SelectBestSlotIndex(TArrayView<const FAshfallSmartSlotDesc> Candidates, const FVector& NearLocationUe, float SearchRadiusCm, bool bInclementWeather, float& OutBestScore);

	/** True once CurrentTimeSeconds reaches or passes LeaseExpireTimeSeconds (or expire time is non-positive). */
	static bool IsLeaseExpired(double LeaseExpireTimeSeconds, double CurrentTimeSeconds);

	/** Computes world-space look target ahead of the slot along FacingYawUnreal at eye level. */
	static FVector ComputeLookTarget(const FVector& SlotLocationUe, float FacingYawUnreal, float LookDistanceCm = 150.f, float EyeHeightOffsetCm = 140.f);

	/** Human-readable activity label suitable for AAshfallPerson::Activity HUD/QA telemetry. */
	static FString ActivityDisplayName(EAshfallSmartActivity Activity);
};

/**
 * Anchor actor placed around L_Ward.umap representing a single-resident interactive smart slot.
 * Carries an optional USmartObjectComponent when SmartObjectsModule is loaded and tracks runtime claim leases.
 */
UCLASS()
class ASHFALL_API AAshfallSmartSlotActor : public AActor
{
	GENERATED_BODY()

public:
	static const FName SmartSlotTag;

	AAshfallSmartSlotActor(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|SmartObject")
	TObjectPtr<USceneComponent> RootSceneComponent;

	/** Dynamically created USmartObjectComponent when SmartObjectsModule is loaded; null otherwise. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|SmartObject")
	TObjectPtr<USceneComponent> OptionalSmartObjectComponent;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject")
	EAshfallSmartActivity Activity = EAshfallSmartActivity::None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject")
	float FacingYawUnreal = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject", meta = (ClampMin = "1.0"))
	float InteractionDurationSeconds = 18.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject", meta = (ClampMin = "0.1"))
	float WeatherPriority = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject", meta = (ClampMin = "20.0"))
	float LookDistanceCm = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject")
	FString SourcePropLabel;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall|SmartObject")
	FString District;

	bool IsClaimed(double CurrentTimeSeconds) const;
	bool IsClaimedBy(const AActor* Resident, double CurrentTimeSeconds) const;
	AActor* GetClaimedResident() const { return ClaimedBy.Get(); }
	double GetLeaseExpireTimeSeconds() const { return LeaseExpiresAtSeconds; }

	void SetLease(AActor* Resident, double CurrentTimeSeconds, float DurationSeconds, float GraceSeconds = 15.f);
	void ClearLease();

	bool EnsureOptionalSmartObjectComponent();

private:
	TWeakObjectPtr<AActor> ClaimedBy;
	double LeaseClaimedAtSeconds = 0.0;
	double LeaseExpiresAtSeconds = 0.0;
};

/**
 * World subsystem coordinating exclusive smart-slot leasing, inclement-weather shelter preference,
 * and stale lease expiration for AAshfallPerson residents.
 */
UCLASS()
class ASHFALL_API UAshfallSmartObjectBridge : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallSmartObjectBridge* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;

	void RegisterSlot(AAshfallSmartSlotActor* Slot);
	void UnregisterSlot(AAshfallSmartSlotActor* Slot);

	/** Finds and exclusively leases the highest-scoring unclaimed slot within SearchRadiusCm. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SmartObject")
	bool TryClaimBestSlot(AActor* Resident, const FVector& NearLocation, float SearchRadiusCm, bool bInclementWeather, FAshfallSmartSlotLease& OutLease);

	/** Releases any active slot lease currently held by Resident. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|SmartObject")
	void ReleaseLease(AActor* Resident);

	/** World-space point the resident should look toward while occupying Lease. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|SmartObject")
	static FVector ComputeLookTarget(const FAshfallSmartSlotLease& Lease);

	/** Reads live weather conditions (Visibility < 0.75 or active dust front). */
	static bool IsInclementWeatherNow();

	int32 ExpireStaleLeases(double CurrentTimeSeconds);
	int32 GetSlotCount() const;
	int32 GetActiveLeaseCount() const;

private:
	void RefreshSlotCacheIfNeeded();

	TArray<TWeakObjectPtr<AAshfallSmartSlotActor>> RegisteredSlots;
	TMap<TWeakObjectPtr<AActor>, FAshfallSmartSlotLease> ActiveLeases;
	bool bScannedWorld = false;
};
