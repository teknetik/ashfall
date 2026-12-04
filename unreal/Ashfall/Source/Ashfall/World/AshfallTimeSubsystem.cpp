#include "World/AshfallTimeSubsystem.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallGameLog.h"
#include "World/AshfallDayCycle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallTimeSubsystem)

void UAshfallTimeSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	FString Error;
	FAshfallDayNightProfile Loaded;
	const FString Path = FAshfallDayNightProfile::DefaultJsonPath();
	if (FAshfallDayNightProfile::LoadJsonFile(Path, Loaded, Error))
	{
		SetProfile(Loaded);
	}
	else
	{
		// Clock still runs on the Unity defaults (40 min day, 17:00, paused); the day cycle has nothing to apply.
		UE_LOG(LogAshfallGame, Warning, TEXT("Day/night profile not loaded (%s); the clock uses defaults."), *Error);
		Profile.RealMinutesPerCycle = 40.f;
		Profile.DefaultHour = 17.f;
		Profile.bStartPaused = true;
		bProfileValid = false;
		ResetToAuthoredDefault();
	}
}

void UAshfallTimeSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (TActorIterator<AAshfallDayCycle>(&InWorld))
	{
		return;
	}
	FActorSpawnParameters Params;
	Params.Name = TEXT("AshfallDayCycle");
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	InWorld.SpawnActor<AAshfallDayCycle>(AAshfallDayCycle::StaticClass(), FTransform::Identity, Params);
	UE_LOG(LogAshfallGame, Log, TEXT("No AAshfallDayCycle in the level; spawned one."));
}

bool UAshfallTimeSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallTimeSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallTimeSubsystem, STATGROUP_Tickables);
}

void UAshfallTimeSubsystem::SetProfile(const FAshfallDayNightProfile& InProfile)
{
	Profile = InProfile;
	FString Reason;
	bProfileValid = Profile.IsValid(Reason);
	if (!bProfileValid)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Day/night profile is invalid: %s"), *Reason);
	}
	ResetToAuthoredDefault();
}

void UAshfallTimeSubsystem::ResetToAuthoredDefault()
{
	bPaused = Profile.bStartPaused;
	Speed = 1.f;
	SetHour(Profile.DefaultHour);
}

void UAshfallTimeSubsystem::SetHour(float NewHour)
{
	if (!FMath::IsFinite(NewHour))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("SetHour ignored a non-finite hour."));
		return;
	}
	Hour = FAshfallClockMath::Wrap(NewHour);
	OnTimeChanged.Broadcast(float(Hour));
}

void UAshfallTimeSubsystem::SetTimeScale(float Scale)
{
	if (!FMath::IsFinite(Scale))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("SetTimeScale ignored a non-finite speed."));
		return;
	}
	Speed = FMath::Clamp(Scale, 0.1f, 120.f);
}

void UAshfallTimeSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Next = FAshfallClockMath::Advance(Hour, DeltaTime, Profile.RealMinutesPerCycle, Speed, bPaused, /*bReducedMotion*/ false);
	if (FMath::Abs(Next - Hour) >= 1e-8)
	{
		Hour = Next;
		OnTimeChanged.Broadcast(float(Hour));
	}
}
