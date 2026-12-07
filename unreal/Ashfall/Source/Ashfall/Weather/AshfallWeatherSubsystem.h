// Dynamic weather (Unity WeatherDirector + WeatherAudio): wind that rises and falls with gusts, and dust fronts that
// build, peak and clear on a seeded schedule. No front before the primer is complete, none in the first 8 minutes after
// New Game or Continue. Ossa announces each front and its clearing on the radio (and OnAnnouncement for captions).
// Everything it drives is a multiplier on the day cycle's own values, applied after AAshfallDayCycle each frame, so the
// lamps follow the clock alone (a front by day never switches them on). Not saved: every start is calm, as in Unity.
// Gameplay reads FAshfallWeatherConditions (visibility for droid sight, wind). Notes: port/NOTES-atmosphere.md.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Weather/AshfallWeatherModel.h"

#include "AshfallWeatherSubsystem.generated.h"

class AAshfallDayCycle;
class FJsonObject;
class UAudioComponent;
class UMaterialParameterCollection;

DECLARE_MULTICAST_DELEGATE_ThreeParams(FAshfallWeatherAnnouncement, const FString& /*Speaker*/, const FString& /*Text*/, const FString& /*Tag*/);

UCLASS()
class ASHFALL_API UAshfallWeatherSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallWeatherSubsystem* Get(const UObject* WorldContext);

	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	EAshfallWeatherKind GetState() const { return Schedule ? Schedule->Current : EAshfallWeatherKind::Calm; }
	float GetAmplitude() const { return Amplitude; }
	/** Blowing-sand level for the effects (0 off, 1 a front's peak); 0 under Reduced Motion or before the start. */
	float GetSandLevel() const;
	/** Unity-space unit wind direction (XZ). */
	FVector GetWindDirection() const;
	float GetBaseWindSpeed() const { return BaseWindSpeed; }
	FLinearColor GetSandTint() const { return SandTint; }

	/** Dev bridge: "calm", "breezy", "gusting", "buildup", "peak", "clearing" hold; "front" runs a whole front. */
	bool DevSet(const FString& Name, bool bSnap, FString& OutError);
	void ResetToCalm(bool bSnap);
	bool IsHeld() const { return Schedule && Schedule->bHeld; }
	bool IsForcedRun() const { return Schedule && Schedule->bForcedRun; }
	void ResumeSchedule();

	void SetCloudCoverageOverride(float Coverage01);
	void ClearCloudCoverageOverride();
	bool HasCloudCoverageOverride() const { return CloudCoverageOverride >= 0.f; }
	float GetCloudCoverageOverride() const { return CloudCoverageOverride; }
	float GetEffectiveCloudCoverage() const;

	void SetRainStrength(float Strength01);
	float GetRainStrength() const { return RainStrength; }

	void SetWindStrengthOverride(float Strength);
	void ClearWindStrengthOverride();
	bool HasWindStrengthOverride() const { return WindStrengthOverride >= 0.f; }
	float GetWindStrengthOverride() const { return WindStrengthOverride; }
	float GetEffectiveWindStrength() const { return HasWindStrengthOverride() ? WindStrengthOverride : Amplitude; }

	bool HasAnyDevOverride() const { return HasCloudCoverageOverride() || RainStrength > 0.001f || HasWindStrengthOverride() || IsHeld() || IsForcedRun(); }
	void ClearDevOverrides();
	/** Immediately publishes weather conditions, updates sky/clouds/fog/wind MPC, and refreshes rain layers (even when paused). */
	void ApplyNow();

	/** Unity WeatherDirector.QaSnapshot keys plus the look actually applied. */
	void AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const;
	/** dev.weather.set {state, instant}, dev.weather.reset {instant}, dev.weather.state (weather-state.json). */
	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError);

	/** Ossa's radio line for a front and its clearing (Speaker, Text, Tag). */
	FAshfallWeatherAnnouncement OnAnnouncement;

private:
	void LoadData();
	bool FrontAllowed() const;
	void Transition(EAshfallWeatherKind From, EAshfallWeatherKind To);
	void ApplyLook();
	void RestoreLook();
	void Publish();
	void DriveAudio(float Dt);
	TSharedRef<FJsonObject> DevState() const;
	int32 NewSeed() const;
	AAshfallDayCycle* DayCycle();

	FAshfallWeatherScheduleSettings Settings;
	TUniquePtr<FAshfallWeatherSchedule> Schedule;
	FAshfallWeatherLook Look;
	FAshfallWeatherMix Mix;
	bool bHoldFrontsBeforePrimer = true;
	FVector WindDirection = FVector(.95, 0, .31);
	float BaseWindSpeed = 5.f, GustFrequency = .12f, ShaderGustShare = .35f, ReducedMotionEaseScale = 2.5f;
	float SandRate = 28.f, SandUpwind = 9.f;
	FLinearColor SandTint = FLinearColor(1.12f, 1.02f, .9f, .16f);
	FString RadioSpeaker = TEXT("Warden Ossa"), FrontLine, ClearLine;
	float RadioGap = 1.5f;

	// WeatherAudio
	FString WindBedClip, FrontClip;
	float WindBedVolume = .3f, FrontVolume = .4f, SilentStrength = .5f, FullStrength = 2.4f, Smoothing = .6f, MenuDuckLevel = .65f;
	FVector2f BedPitch = FVector2f(.94f, 1.06f);
	float Bed = 0.f, Front = 0.f;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> BedComponent;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> FrontComponent;

	float GustTime = 0.f, GustSeed = 0.f, Amplitude = 1.f, Envelope = 0.f;
	float CloudCoverageOverride = -1.f;
	float RainStrength = 0.f;
	float WindStrengthOverride = -1.f;
	bool bStarted = false, bInstant = false, bReduced = false, bLoaded = false;
	FString PendingFrontTag;
	int32 Announcements = 0;
	FString LastAnnouncement;

	// Look applied on top of the day cycle
	TWeakObjectPtr<AAshfallDayCycle> CachedDayCycle;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Collection;
	bool bCollectionChecked = false;
	bool bLookApplied = false;
	float SeenHour = -1000.f;
	float BaseSkyLight = 1.f, BaseMie = 1.f;
	FLinearColor BaseSkyFactor = FLinearColor::White;
	float AppliedFogDensity = 0.f;
};
