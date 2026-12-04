// The presentation clock (Unity CityTimeOfDay: hour, speed, pause; ClockMath.Advance). It owns the loaded day/night
// profile so the clock's day length and authored start match the keyframes AAshfallDayCycle applies.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/AshfallDayNight.h"
#include "AshfallTimeSubsystem.generated.h"

DECLARE_MULTICAST_DELEGATE_OneParam(FAshfallTimeChangedEvent, float /*Hour*/);

/** Contract: a UWorldSubsystem (this is the tickable kind, which derives from it). */
UCLASS()
class ASHFALL_API UAshfallTimeSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	// ---- Contract API
	float GetHour() const { return float(Hour); }
	/** Non-finite hours are ignored (C# throws). */
	void SetHour(float NewHour);
	/** Unity CityTimeOfDay.SetSpeed: clamped to [0.1, 120]. */
	void SetTimeScale(float Scale);
	void SetPaused(bool bInPaused) { bPaused = bInPaused; }
	bool IsPaused() const { return bPaused; }

	float GetTimeScale() const { return Speed; }
	/** Unity ResetToAuthoredDefault: profile pause state, speed 1, default hour. */
	void ResetToAuthoredDefault();
	const FAshfallDayNightProfile& GetProfile() const { return Profile; }
	bool HasValidProfile() const { return bProfileValid; }
	/** Replaces the profile (tests, tools) and resets to its authored default. */
	void SetProfile(const FAshfallDayNightProfile& InProfile);

	/** Broadcast whenever the hour changes (ticking or SetHour). */
	FAshfallTimeChangedEvent OnTimeChanged;

	// UWorldSubsystem / FTickableGameObject
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	/** Spawns an AAshfallDayCycle when the level has none, so a map without one still gets the sky, sun and lamps. */
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	FAshfallDayNightProfile Profile;
	bool bProfileValid = false;
	double Hour = 17.0;
	float Speed = 1.f;
	bool bPaused = true;
};
