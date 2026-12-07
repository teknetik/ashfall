#include "AI/AshfallSmartObjectBridge.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Modules/ModuleManager.h"
#include "Weather/AshfallWeatherModel.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSmartObjectBridge)

const FName AAshfallSmartSlotActor::SmartSlotTag(TEXT("Ashfall.SmartSlot"));

// ---- FAshfallSmartObjectMath ---------------------------------------------------------------------------------------

bool FAshfallSmartObjectMath::IsInclementWeather(float WeatherVisibility, bool bStormy)
{
	if (bStormy)
	{
		return true;
	}
	if (!FMath::IsFinite(WeatherVisibility))
	{
		return false;
	}
	return WeatherVisibility < InclementVisibilityThreshold;
}

float FAshfallSmartObjectMath::ComputeActivityWeight(EAshfallSmartActivity Activity, float WeatherPriority, bool bInclementWeather)
{
	if (Activity == EAshfallSmartActivity::None)
	{
		return 0.f;
	}

	float BaseWeight = 1.0f;
	if (bInclementWeather)
	{
		switch (Activity)
		{
		case EAshfallSmartActivity::AwningShelter:
			BaseWeight = 4.50f;
			break;
		case EAshfallSmartActivity::WeldStation:
		case EAshfallSmartActivity::UnderVehicleWork:
		case EAshfallSmartActivity::EngineDiagnose:
		case EAshfallSmartActivity::BenchFabricate:
			BaseWeight = 2.15f;
			break;
		case EAshfallSmartActivity::CargoLoad:
			BaseWeight = 1.25f;
			break;
		case EAshfallSmartActivity::CookfireWarm:
			BaseWeight = 0.85f;
			break;
		case EAshfallSmartActivity::MarketBrowse:
			BaseWeight = 0.45f;
			break;
		case EAshfallSmartActivity::RailingLean:
			BaseWeight = 0.30f;
			break;
		default:
			BaseWeight = 0.f;
			break;
		}
	}
	else
	{
		switch (Activity)
		{
		case EAshfallSmartActivity::CookfireWarm:
			BaseWeight = 1.15f;
			break;
		case EAshfallSmartActivity::WeldStation:
		case EAshfallSmartActivity::EngineDiagnose:
		case EAshfallSmartActivity::BenchFabricate:
			BaseWeight = 1.35f;
			break;
		case EAshfallSmartActivity::UnderVehicleWork:
		case EAshfallSmartActivity::CargoLoad:
			BaseWeight = 1.25f;
			break;
		case EAshfallSmartActivity::MarketBrowse:
			BaseWeight = 1.10f;
			break;
		case EAshfallSmartActivity::RailingLean:
			BaseWeight = 1.00f;
			break;
		case EAshfallSmartActivity::AwningShelter:
			BaseWeight = 0.65f;
			break;
		default:
			BaseWeight = 0.f;
			break;
		}
	}

	const float ClampedPriority = FMath::IsFinite(WeatherPriority) ? FMath::Clamp(WeatherPriority, 0.1f, 10.f) : 1.0f;
	return BaseWeight * ClampedPriority;
}

float FAshfallSmartObjectMath::ScoreSlot(const FAshfallSmartSlotDesc& Slot, const FVector& NearLocationUe, float SearchRadiusCm, bool bInclementWeather)
{
	if (Slot.Activity == EAshfallSmartActivity::None)
	{
		return -1.f;
	}
	if (Slot.bOccupied && !Slot.bOwnedByRequester)
	{
		return -1.f;
	}
	if (!FMath::IsFinite(SearchRadiusCm) || SearchRadiusCm <= 0.f)
	{
		return -1.f;
	}

	const float Dist = static_cast<float>(FVector::Dist(Slot.LocationUe, NearLocationUe));
	if (!FMath::IsFinite(Dist) || Dist > SearchRadiusCm)
	{
		return -1.f;
	}

	// Keep vertical level reasonable (avoid choosing slots across floors > 4.5 m vertically).
	const float VerticalDelta = static_cast<float>(FMath::Abs(Slot.LocationUe.Z - NearLocationUe.Z));
	const float VerticalFactor = VerticalDelta > 450.f ? 0.35f : 1.0f;

	const float DistFactor = 1.0f - 0.65f * FMath::Clamp(Dist / FMath::Max(1.f, SearchRadiusCm), 0.f, 1.f);
	const float ActivityWeight = ComputeActivityWeight(Slot.Activity, Slot.WeatherPriority, bInclementWeather);
	const float OwnershipFactor = Slot.bOwnedByRequester ? 1.05f : 1.0f;

	return ActivityWeight * DistFactor * VerticalFactor * OwnershipFactor;
}

int32 FAshfallSmartObjectMath::SelectBestSlotIndex(
	TArrayView<const FAshfallSmartSlotDesc> Candidates,
	const FVector& NearLocationUe,
	float SearchRadiusCm,
	bool bInclementWeather,
	float& OutBestScore)
{
	OutBestScore = -1.f;
	int32 BestIdx = INDEX_NONE;
	double BestDistSq = TNumericLimits<double>::Max();

	for (int32 Idx = 0; Idx < Candidates.Num(); ++Idx)
	{
		const FAshfallSmartSlotDesc& Candidate = Candidates[Idx];
		const float Score = ScoreSlot(Candidate, NearLocationUe, SearchRadiusCm, bInclementWeather);
		if (Score <= 0.f)
		{
			continue;
		}
		const double DistSq = FVector::DistSquared(Candidate.LocationUe, NearLocationUe);
		const bool bBetterScore = Score > OutBestScore + KINDA_SMALL_NUMBER;
		const bool bTieCloser = FMath::IsNearlyEqual(Score, OutBestScore, KINDA_SMALL_NUMBER) && DistSq < BestDistSq;
		if (BestIdx == INDEX_NONE || bBetterScore || bTieCloser)
		{
			OutBestScore = Score;
			BestIdx = Idx;
			BestDistSq = DistSq;
		}
	}

	return BestIdx;
}

bool FAshfallSmartObjectMath::IsLeaseExpired(double LeaseExpireTimeSeconds, double CurrentTimeSeconds)
{
	if (!FMath::IsFinite(LeaseExpireTimeSeconds) || !FMath::IsFinite(CurrentTimeSeconds))
	{
		return true;
	}
	if (LeaseExpireTimeSeconds <= 0.0)
	{
		return true;
	}
	return CurrentTimeSeconds >= LeaseExpireTimeSeconds;
}

FVector FAshfallSmartObjectMath::ComputeLookTarget(const FVector& SlotLocationUe, float FacingYawUnreal, float LookDistanceCm, float EyeHeightOffsetCm)
{
	const float SafeYaw = FMath::IsFinite(FacingYawUnreal) ? FacingYawUnreal : 0.f;
	const float SafeDist = FMath::IsFinite(LookDistanceCm) ? FMath::Max(20.f, LookDistanceCm) : 150.f;
	const float SafeHeight = FMath::IsFinite(EyeHeightOffsetCm) ? EyeHeightOffsetCm : 140.f;
	const FVector Dir = FRotator(0.f, SafeYaw, 0.f).Vector().GetSafeNormal();
	return SlotLocationUe + Dir * SafeDist + FVector(0.f, 0.f, SafeHeight);
}

FString FAshfallSmartObjectMath::ActivityDisplayName(EAshfallSmartActivity Activity)
{
	switch (Activity)
	{
	case EAshfallSmartActivity::CookfireWarm:
		return TEXT("Warming by cookfire");
	case EAshfallSmartActivity::RailingLean:
		return TEXT("Resting by railing");
	case EAshfallSmartActivity::MarketBrowse:
		return TEXT("Browsing market stall");
	case EAshfallSmartActivity::AwningShelter:
		return TEXT("Sheltering under awning");
	case EAshfallSmartActivity::WeldStation:
		return TEXT("Welding");
	case EAshfallSmartActivity::UnderVehicleWork:
		return TEXT("Under-Chassis Service");
	case EAshfallSmartActivity::EngineDiagnose:
		return TEXT("Engine Diagnostics");
	case EAshfallSmartActivity::CargoLoad:
		return TEXT("Loading Cargo");
	case EAshfallSmartActivity::BenchFabricate:
		return TEXT("Bench Fabrication");
	default:
		return TEXT("Watching the street");
	}
}

// ---- AAshfallSmartSlotActor ----------------------------------------------------------------------------------------

AAshfallSmartSlotActor::AAshfallSmartSlotActor(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	PrimaryActorTick.bCanEverTick = false;
	SetActorEnableCollision(false);
	SetCanBeDamaged(false);

	RootSceneComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = RootSceneComponent;

	Tags.AddUnique(SmartSlotTag);
}

void AAshfallSmartSlotActor::BeginPlay()
{
	Super::BeginPlay();
	Tags.AddUnique(SmartSlotTag);
	EnsureOptionalSmartObjectComponent();
	if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this))
	{
		Bridge->RegisterSlot(this);
	}
}

void AAshfallSmartSlotActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearLease();
	if (UAshfallSmartObjectBridge* Bridge = UAshfallSmartObjectBridge::Get(this))
	{
		Bridge->UnregisterSlot(this);
	}
	Super::EndPlay(EndPlayReason);
}

bool AAshfallSmartSlotActor::EnsureOptionalSmartObjectComponent()
{
	if (OptionalSmartObjectComponent)
	{
		return true;
	}
	if (!FModuleManager::Get().IsModuleLoaded(TEXT("SmartObjectsModule")))
	{
		return false;
	}
	UClass* SmartObjClass = FindObject<UClass>(nullptr, TEXT("/Script/SmartObjectsModule.SmartObjectComponent"));
	if (!SmartObjClass || !SmartObjClass->IsChildOf(USceneComponent::StaticClass()))
	{
		return false;
	}
	USceneComponent* Comp = NewObject<USceneComponent>(this, SmartObjClass, TEXT("SmartObjectComponent"));
	if (!Comp)
	{
		return false;
	}
	Comp->SetupAttachment(RootComponent);
	Comp->RegisterComponent();
	OptionalSmartObjectComponent = Comp;
	return true;
}

bool AAshfallSmartSlotActor::IsClaimed(double CurrentTimeSeconds) const
{
	if (!ClaimedBy.IsValid())
	{
		return false;
	}
	return !FAshfallSmartObjectMath::IsLeaseExpired(LeaseExpiresAtSeconds, CurrentTimeSeconds);
}

bool AAshfallSmartSlotActor::IsClaimedBy(const AActor* Resident, double CurrentTimeSeconds) const
{
	return Resident != nullptr && ClaimedBy.Get() == Resident && IsClaimed(CurrentTimeSeconds);
}

void AAshfallSmartSlotActor::SetLease(AActor* Resident, double CurrentTimeSeconds, float DurationSeconds, float GraceSeconds)
{
	ClaimedBy = Resident;
	LeaseClaimedAtSeconds = CurrentTimeSeconds;
	const double SafeDuration = FMath::Max(1.0, static_cast<double>(DurationSeconds));
	const double SafeGrace = FMath::Max(0.0, static_cast<double>(GraceSeconds));
	LeaseExpiresAtSeconds = CurrentTimeSeconds + SafeDuration + SafeGrace;
}

void AAshfallSmartSlotActor::ClearLease()
{
	ClaimedBy.Reset();
	LeaseClaimedAtSeconds = 0.0;
	LeaseExpiresAtSeconds = 0.0;
}

// ---- UAshfallSmartObjectBridge -------------------------------------------------------------------------------------

UAshfallSmartObjectBridge* UAshfallSmartObjectBridge::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallSmartObjectBridge>() : nullptr;
}

bool UAshfallSmartObjectBridge::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE || WorldType == EWorldType::Editor;
}

void UAshfallSmartObjectBridge::Deinitialize()
{
	for (const TWeakObjectPtr<AAshfallSmartSlotActor>& SlotPtr : RegisteredSlots)
	{
		if (AAshfallSmartSlotActor* Slot = SlotPtr.Get())
		{
			Slot->ClearLease();
		}
	}
	RegisteredSlots.Reset();
	ActiveLeases.Reset();
	bScannedWorld = false;
	Super::Deinitialize();
}

void UAshfallSmartObjectBridge::RegisterSlot(AAshfallSmartSlotActor* Slot)
{
	if (!Slot)
	{
		return;
	}
	for (const TWeakObjectPtr<AAshfallSmartSlotActor>& Existing : RegisteredSlots)
	{
		if (Existing.Get() == Slot)
		{
			return;
		}
	}
	RegisteredSlots.Add(Slot);
}

void UAshfallSmartObjectBridge::UnregisterSlot(AAshfallSmartSlotActor* Slot)
{
	if (!Slot)
	{
		return;
	}
	if (AActor* Owner = Slot->GetClaimedResident())
	{
		ActiveLeases.Remove(Owner);
	}
	Slot->ClearLease();
	RegisteredSlots.RemoveAll([Slot](const TWeakObjectPtr<AAshfallSmartSlotActor>& Entry)
	{
		return !Entry.IsValid() || Entry.Get() == Slot;
	});
}

void UAshfallSmartObjectBridge::RefreshSlotCacheIfNeeded()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	RegisteredSlots.RemoveAll([](const TWeakObjectPtr<AAshfallSmartSlotActor>& Entry) { return !Entry.IsValid(); });
	if (!bScannedWorld || RegisteredSlots.IsEmpty())
	{
		for (TActorIterator<AAshfallSmartSlotActor> It(World); It; ++It)
		{
			RegisterSlot(*It);
		}
		bScannedWorld = true;
	}
}

int32 UAshfallSmartObjectBridge::ExpireStaleLeases(double CurrentTimeSeconds)
{
	int32 ExpiredCount = 0;

	for (auto It = ActiveLeases.CreateIterator(); It; ++It)
	{
		const AActor* Resident = It.Key().Get();
		AAshfallSmartSlotActor* Slot = It.Value().SlotActor.Get();
		const bool bMissingActor = !IsValid(Resident) || !IsValid(Slot);
		const bool bTimeExpired = FAshfallSmartObjectMath::IsLeaseExpired(It.Value().ExpireTimeSeconds, CurrentTimeSeconds);
		if (bMissingActor || bTimeExpired)
		{
			if (Slot && (!Slot->GetClaimedResident() || Slot->GetClaimedResident() == Resident))
			{
				Slot->ClearLease();
			}
			It.RemoveCurrent();
			++ExpiredCount;
		}
	}

	for (const TWeakObjectPtr<AAshfallSmartSlotActor>& SlotPtr : RegisteredSlots)
	{
		if (AAshfallSmartSlotActor* Slot = SlotPtr.Get())
		{
			if (Slot->GetClaimedResident() && !Slot->IsClaimed(CurrentTimeSeconds))
			{
				Slot->ClearLease();
				++ExpiredCount;
			}
		}
	}

	return ExpiredCount;
}

bool UAshfallSmartObjectBridge::TryClaimBestSlot(
	AActor* Resident,
	const FVector& NearLocation,
	float SearchRadiusCm,
	bool bInclementWeather,
	FAshfallSmartSlotLease& OutLease)
{
	OutLease = FAshfallSmartSlotLease();
	UWorld* World = GetWorld();
	if (!Resident || !World)
	{
		return false;
	}

	const double Now = World->GetTimeSeconds();
	RefreshSlotCacheIfNeeded();
	ExpireStaleLeases(Now);

	// Release any prior slot so a resident can never hold overlapping/multiple leases.
	ReleaseLease(Resident);

	TArray<AAshfallSmartSlotActor*> ValidActors;
	TArray<FAshfallSmartSlotDesc> Descs;
	ValidActors.Reserve(RegisteredSlots.Num());
	Descs.Reserve(RegisteredSlots.Num());

	for (int32 Idx = 0; Idx < RegisteredSlots.Num(); ++Idx)
	{
		AAshfallSmartSlotActor* Slot = RegisteredSlots[Idx].Get();
		if (!IsValid(Slot) || Slot->Activity == EAshfallSmartActivity::None)
		{
			continue;
		}
		FAshfallSmartSlotDesc& Desc = Descs.AddDefaulted_GetRef();
		Desc.SlotId = static_cast<int32>(Slot->GetUniqueID());
		Desc.Activity = Slot->Activity;
		Desc.LocationUe = Slot->GetActorLocation();
		Desc.FacingYawUnreal = Slot->FacingYawUnreal;
		Desc.InteractionDurationSeconds = Slot->InteractionDurationSeconds;
		Desc.WeatherPriority = Slot->WeatherPriority;
		Desc.bOccupied = Slot->IsClaimed(Now);
		Desc.bOwnedByRequester = Slot->IsClaimedBy(Resident, Now);
		ValidActors.Add(Slot);
	}

	float BestScore = -1.f;
	const int32 BestIdx = FAshfallSmartObjectMath::SelectBestSlotIndex(Descs, NearLocation, SearchRadiusCm, bInclementWeather, BestScore);
	if (!ValidActors.IsValidIndex(BestIdx))
	{
		return false;
	}

	AAshfallSmartSlotActor* Chosen = ValidActors[BestIdx];
	constexpr float LeaseWalkGraceSeconds = 15.f;
	Chosen->SetLease(Resident, Now, Chosen->InteractionDurationSeconds, LeaseWalkGraceSeconds);

	OutLease.SlotId = static_cast<int32>(Chosen->GetUniqueID());
	OutLease.SlotActor = Chosen;
	OutLease.Activity = Chosen->Activity;
	OutLease.SlotLocationUe = Chosen->GetActorLocation();
	OutLease.FacingYawUnreal = Chosen->FacingYawUnreal;
	OutLease.DurationSeconds = FMath::Max(1.f, Chosen->InteractionDurationSeconds);
	OutLease.LookDistanceCm = Chosen->LookDistanceCm;
	OutLease.ClaimTimeSeconds = Now;
	OutLease.ExpireTimeSeconds = Chosen->GetLeaseExpireTimeSeconds();

	ActiveLeases.Add(TWeakObjectPtr<AActor>(Resident), OutLease);
	return true;
}

void UAshfallSmartObjectBridge::ReleaseLease(AActor* Resident)
{
	if (!Resident)
	{
		return;
	}

	const TWeakObjectPtr<AActor> Key(Resident);
	if (FAshfallSmartSlotLease* Existing = ActiveLeases.Find(Key))
	{
		if (AAshfallSmartSlotActor* Slot = Existing->SlotActor.Get())
		{
			if (Slot->GetClaimedResident() == Resident || !Slot->GetClaimedResident())
			{
				Slot->ClearLease();
			}
		}
		ActiveLeases.Remove(Key);
	}

	for (const TWeakObjectPtr<AAshfallSmartSlotActor>& SlotPtr : RegisteredSlots)
	{
		if (AAshfallSmartSlotActor* Slot = SlotPtr.Get())
		{
			if (Slot->GetClaimedResident() == Resident)
			{
				Slot->ClearLease();
			}
		}
	}
}

FVector UAshfallSmartObjectBridge::ComputeLookTarget(const FAshfallSmartSlotLease& Lease)
{
	return FAshfallSmartObjectMath::ComputeLookTarget(Lease.SlotLocationUe, Lease.FacingYawUnreal, Lease.LookDistanceCm);
}

bool UAshfallSmartObjectBridge::IsInclementWeatherNow()
{
	const bool bStormKind = FAshfallWeatherConditions::IsActive()
		&& (FAshfallWeatherConditions::Kind() == EAshfallWeatherKind::FrontBuildUp
			|| FAshfallWeatherConditions::Kind() == EAshfallWeatherKind::FrontPeak);
	return FAshfallSmartObjectMath::IsInclementWeather(FAshfallWeatherConditions::Visibility(), bStormKind);
}

int32 UAshfallSmartObjectBridge::GetSlotCount() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AAshfallSmartSlotActor>& SlotPtr : RegisteredSlots)
	{
		if (SlotPtr.IsValid())
		{
			++Count;
		}
	}
	return Count;
}

int32 UAshfallSmartObjectBridge::GetActiveLeaseCount() const
{
	return ActiveLeases.Num();
}
