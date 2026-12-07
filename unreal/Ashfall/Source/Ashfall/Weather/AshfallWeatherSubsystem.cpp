#include "Weather/AshfallWeatherSubsystem.h"

#include "Audio/AshfallAudioMix.h"
#include "Audio/AshfallAudioSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Effects/AshfallEffectsSubsystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Policies/PrettyJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "UI/AshfallSettings.h"
#include "World/AshfallDayCycle.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallWeather, Log, All);

namespace
{
	FVector Vec3(const TSharedPtr<FJsonObject>& O, const TCHAR* Field, const FVector& Default)
	{
		return AshfallJson::GetVector3(O, Field, Default);
	}

	FLinearColor Normalised(const FLinearColor& C)
	{
		const float M = FMath::Max3(C.R, C.G, C.B);
		return M > 0.f ? FLinearColor(C.R / M, C.G / M, C.B / M, 1.f) : FLinearColor::White;
	}
}

UAshfallWeatherSubsystem* UAshfallWeatherSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAshfallWeatherSubsystem>() : nullptr;
}

bool UAshfallWeatherSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAshfallWeatherSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAshfallWeatherSubsystem, STATGROUP_Tickables);
}

void UAshfallWeatherSubsystem::LoadData()
{
	const FString Dir = FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json"));
	TSharedPtr<FJsonObject> Root;
	FString Error;
	if (AshfallJson::LoadObjectFile(FPaths::Combine(Dir, TEXT("atmosphere_weather.json")), Root, Error))
	{
		Settings.ReadJson(AshfallJson::GetObject(Root, TEXT("schedule")));
		Look.ReadJson(AshfallJson::GetObject(Root, TEXT("look")));
		bHoldFrontsBeforePrimer = AshfallJson::GetBool(Root, TEXT("holdFrontsBeforePrimer"), true);
		WindDirection = Vec3(Root, TEXT("windDirection"), WindDirection);
		BaseWindSpeed = AshfallJson::GetNumber(Root, TEXT("baseWindSpeed"), BaseWindSpeed);
		GustFrequency = AshfallJson::GetNumber(Root, TEXT("gustFrequency"), GustFrequency);
		ShaderGustShare = AshfallJson::GetNumber(Root, TEXT("shaderGustShare"), ShaderGustShare);
		ReducedMotionEaseScale = AshfallJson::GetNumber(Root, TEXT("reducedMotionEaseScale"), ReducedMotionEaseScale);
		SandRate = AshfallJson::GetNumber(Root, TEXT("sandRate"), SandRate);
		SandUpwind = AshfallJson::GetNumber(Root, TEXT("sandUpwind"), SandUpwind);
		SandTint = AshfallJson::GetColor(Root, TEXT("sandTint"), SandTint);
		RadioSpeaker = AshfallJson::GetString(Root, TEXT("radioSpeaker"), RadioSpeaker);
		FrontLine = AshfallJson::GetString(Root, TEXT("frontLine"));
		ClearLine = AshfallJson::GetString(Root, TEXT("clearLine"));
		RadioGap = AshfallJson::GetNumber(Root, TEXT("radioGap"), RadioGap);
		bLoaded = true;
	}
	else
	{
		UE_LOG(LogAshfallWeather, Warning, TEXT("atmosphere_weather.json not loaded (%s); Unity defaults used"), *Error);
		FrontLine = TEXT("Dust front rolling in off the berms. Visibility's dropping. Keep your bearings and stay near cover.");
		ClearLine = TEXT("Front's passing. Air's clearing over the berms.");
	}
	TSharedPtr<FJsonObject> Audio;
	if (AshfallJson::LoadObjectFile(FPaths::Combine(Dir, TEXT("atmosphere_audio.json")), Audio, Error))
	{
		const TSharedPtr<FJsonObject> W = AshfallJson::GetObject(Audio, TEXT("weatherAudio"));
		WindBedClip = AshfallJson::GetString(W, TEXT("windBedClip"));
		FrontClip = AshfallJson::GetString(W, TEXT("frontClip"));
		WindBedVolume = AshfallJson::GetNumber(W, TEXT("windBedVolume"), WindBedVolume);
		FrontVolume = AshfallJson::GetNumber(W, TEXT("frontVolume"), FrontVolume);
		SilentStrength = AshfallJson::GetNumber(W, TEXT("silentStrength"), SilentStrength);
		FullStrength = AshfallJson::GetNumber(W, TEXT("fullStrength"), FullStrength);
		Smoothing = AshfallJson::GetNumber(W, TEXT("smoothing"), Smoothing);
		MenuDuckLevel = AshfallJson::GetNumber(W, TEXT("menuDuckLevel"), MenuDuckLevel);
		const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
		if (W.IsValid() && W->TryGetArrayField(TEXT("bedPitch"), P) && P->Num() == 2) BedPitch = FVector2f((*P)[0]->AsNumber(), (*P)[1]->AsNumber());
	}
}

int32 UAshfallWeatherSubsystem::NewSeed() const
{
	return Settings.Seed != 0 ? Settings.Seed : int32(FPlatformTime::Cycles() & 0x7fffffff);
}

void UAshfallWeatherSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	LoadData();
	Schedule = MakeUnique<FAshfallWeatherSchedule>(Settings, NewSeed());
	GustSeed = (Schedule->Seed & 1023) * .37f;
	Mix = Settings.For(Schedule->Current).Mix;
	Amplitude = Mix.WindStrength;
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	bStarted = Session && Session->GetCore().bStarted;
	Publish();
}

void UAshfallWeatherSubsystem::Deinitialize()
{
	if (BedComponent) BedComponent->Stop();
	if (FrontComponent) FrontComponent->Stop();
	RestoreLook();
	FAshfallWeatherConditions::Clear();
	Super::Deinitialize();
}

AAshfallDayCycle* UAshfallWeatherSubsystem::DayCycle()
{
	if (!CachedDayCycle.IsValid() && GetWorld())
	{
		TActorIterator<AAshfallDayCycle> It(GetWorld());
		if (It) CachedDayCycle = *It;
	}
	return CachedDayCycle.Get();
}

bool UAshfallWeatherSubsystem::FrontAllowed() const
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	// The primer is part of every session (its step is saved); without a session there is no restriction.
	if (!Session) return true;
	return FAshfallWeatherRules::FrontAllowed(true, Session->GetCore().BermsStep, bHoldFrontsBeforePrimer);
}

float UAshfallWeatherSubsystem::GetSandLevel() const
{
	return bReduced || !bStarted ? 0.f : FMath::Clamp(Mix.Sand, 0.f, 1.f);
}

FVector UAshfallWeatherSubsystem::GetWindDirection() const
{
	FVector D(WindDirection.X, 0, WindDirection.Z);
	return D.SizeSquared() > 1e-6 ? D.GetSafeNormal() : FVector(1, 0, 0);
}

void UAshfallWeatherSubsystem::ResetToCalm(bool bSnap)
{
	Schedule = MakeUnique<FAshfallWeatherSchedule>(Settings, NewSeed());
	GustTime = 0.f;
	PendingFrontTag.Reset();
	ClearDevOverrides();
	bInstant = bSnap;
}

void UAshfallWeatherSubsystem::ResumeSchedule()
{
	if (Schedule)
	{
		Schedule->Resume();
	}
}

void UAshfallWeatherSubsystem::SetCloudCoverageOverride(float Coverage01)
{
	CloudCoverageOverride = FMath::Clamp(Coverage01, 0.f, 1.f);
}

void UAshfallWeatherSubsystem::ClearCloudCoverageOverride()
{
	CloudCoverageOverride = -1.f;
}

float UAshfallWeatherSubsystem::GetEffectiveCloudCoverage() const
{
	float Coverage = 0.34f;
	float StormFront = 0.f;
	AAshfallDayCycle::ComputeEffectiveCloudParams(
		FAshfallWeatherRules::Visibility(Mix),
		Mix.Dust,
		CloudCoverageOverride,
		RainStrength,
		Coverage,
		StormFront);
	return Coverage;
}

void UAshfallWeatherSubsystem::SetRainStrength(float Strength01)
{
	RainStrength = FMath::Clamp(Strength01, 0.f, 1.f);
}

void UAshfallWeatherSubsystem::SetWindStrengthOverride(float Strength)
{
	WindStrengthOverride = FMath::Clamp(Strength, 0.f, 5.f);
}

void UAshfallWeatherSubsystem::ClearWindStrengthOverride()
{
	WindStrengthOverride = -1.f;
}

void UAshfallWeatherSubsystem::ClearDevOverrides()
{
	CloudCoverageOverride = -1.f;
	RainStrength = 0.f;
	WindStrengthOverride = -1.f;
}

void UAshfallWeatherSubsystem::ApplyNow()
{
	if (!Schedule)
	{
		Schedule = MakeUnique<FAshfallWeatherSchedule>(Settings, NewSeed());
	}
	if (bInstant)
	{
		Mix = Settings.For(Schedule->Current).Mix;
		bInstant = false;
	}
	Amplitude = HasWindStrengthOverride() ? WindStrengthOverride : FAshfallWeatherRules::WindAmplitude(Mix, Envelope);
	Publish();
	ApplyLook();
	if (AAshfallDayCycle* Cycle = DayCycle())
	{
		Cycle->WriteWeatherParameters();
	}
	if (UAshfallEffectsSubsystem* Effects = UAshfallEffectsSubsystem::Get(this))
	{
		Effects->RefreshRainVisuals(0.f);
	}
}

bool UAshfallWeatherSubsystem::DevSet(const FString& Name, bool bSnap, FString& OutError)
{
	EAshfallWeatherKind Kind;
	bool bFront = false;
	if (!FAshfallWeatherRules::TryParse(Name, Kind, bFront))
	{
		OutError = TEXT("invalid_argument: State must be calm, breezy, gusting, buildup, peak, clearing or front.");
		return false;
	}
	if (!Schedule) Schedule = MakeUnique<FAshfallWeatherSchedule>(Settings, NewSeed());
	const EAshfallWeatherKind Before = Schedule->Current;
	Schedule->Force(Kind, !bFront);
	if (bFront) Transition(Before, Kind);
	bInstant = bSnap;
	return true;
}

void UAshfallWeatherSubsystem::Transition(EAshfallWeatherKind From, EAshfallWeatherKind To)
{
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	if (!Session || !Schedule || Schedule->bHeld) return;
	FAshfallSessionCore& Core = Session->GetCore();
	if (To == EAshfallWeatherKind::FrontBuildUp && !FAshfallWeatherSchedule::IsFront(From))
	{
		PendingFrontTag = FString::Printf(TEXT("weather:front:%d"), Schedule->Fronts);
		if (!FrontLine.TrimStartAndEnd().IsEmpty())
		{
			Core.RadioSay(FrontLine, RadioSpeaker, RadioGap, PendingFrontTag);
			++Announcements;
			LastAnnouncement = PendingFrontTag;
			OnAnnouncement.Broadcast(RadioSpeaker, FrontLine, PendingFrontTag);
		}
	}
	else if (To == EAshfallWeatherKind::FrontClearing && From != EAshfallWeatherKind::FrontClearing)
	{
		// A warning still queued (the player was in a menu or conversation) is stale once the front clears.
		if (!PendingFrontTag.IsEmpty())
		{
			const FString Tag = PendingFrontTag;
			Core.RadioLine().Drop([Tag](const FString& T) { return T == Tag; });
		}
		if (!ClearLine.TrimStartAndEnd().IsEmpty())
		{
			const FString Tag = FString::Printf(TEXT("weather:clear:%d"), Schedule->Fronts);
			Core.RadioSay(ClearLine, RadioSpeaker, RadioGap, Tag);
			++Announcements;
			LastAnnouncement = Tag;
			OnAnnouncement.Broadcast(RadioSpeaker, ClearLine, Tag);
		}
		PendingFrontTag.Reset();
	}
}

void UAshfallWeatherSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Schedule) return;
	bReduced = FAshfallSettings::Get().bReducedMotion;
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const bool bNowStarted = Session && Session->GetCore().bStarted;
	// New Game and Continue both begin calm, with the grace period counted from that moment.
	if (bNowStarted && !bStarted) ResetToCalm(true);
	bStarted = bNowStarted;
	const float Dt = DeltaTime;
	if (bStarted && Dt > 0.f)
	{
		const EAshfallWeatherKind Before = Schedule->Current;
		if (Schedule->Tick(Dt, FrontAllowed())) Transition(Before, Schedule->Current);
	}
	const FAshfallWeatherStateSettings& S = Settings.For(Schedule->Current);
	if (bInstant)
	{
		Mix = S.Mix;
		bInstant = false;
	}
	else
	{
		Mix = FAshfallWeatherMix::Ease(Mix, S.Mix, Dt, S.EaseSeconds, S.EaseSeconds * (bReduced ? ReducedMotionEaseScale : 1.f));
	}
	GustTime += Dt;
	Envelope = bReduced ? 0.f : FAshfallWeatherRules::GustEnvelope(GustTime * GustFrequency, GustSeed);
	Amplitude = HasWindStrengthOverride() ? WindStrengthOverride : FAshfallWeatherRules::WindAmplitude(Mix, Envelope);
	Publish();
	ApplyLook();
	DriveAudio(Dt);
}

void UAshfallWeatherSubsystem::Publish()
{
	const FVector Dir = GetWindDirection();
	FAshfallWeatherConditions::Publish(
		Schedule ? Schedule->Current : EAshfallWeatherKind::Calm,
		FAshfallWeatherRules::Visibility(Mix),
		Dir * BaseWindSpeed * Amplitude,
		Amplitude,
		Mix.WindRate,
		Mix.Dust,
		RainStrength,
		CloudCoverageOverride);
}

void UAshfallWeatherSubsystem::ApplyLook()
{
	AAshfallDayCycle* Cycle = DayCycle();
	if (!Cycle || !GetWorld()) return;

	// Wind for the foliage and cloth shaders (MPC_Ward.Wind: Unreal direction, w = strength). Reduced Motion holds
	// the authored pose: Unity froze the wind clock and zeroed the boost.
	const float Strength = bReduced ? 0.f : (HasWindStrengthOverride() ? WindStrengthOverride : Amplitude * (1.f + Mix.Gust * ShaderGustShare * Envelope));
	Cycle->WindStrength = Strength;
	if (!bCollectionChecked)
	{
		bCollectionChecked = true;
		Collection = Cycle->ParameterCollection.IsNull() ? nullptr : Cycle->ParameterCollection.LoadSynchronous();
	}
	if (Collection)
	{
		if (UMaterialParameterCollectionInstance* Instance = GetWorld()->GetParameterCollectionInstance(Collection))
		{
			const FVector Dir = Cycle->WindDirection.GetSafeNormal();
			Instance->SetVectorParameterValue(TEXT("Wind"), FLinearColor(float(Dir.X), float(Dir.Y), float(Dir.Z), Strength));
		}
	}

	const FAshfallDayNightFrame& Clock = Cycle->GetCurrentFrame();
	// When the day cycle has just re-applied (a new hour), the components hold the clock's own values.
	const bool bFresh = Clock.Hour != SeenHour || !bLookApplied;
	SeenHour = Clock.Hour;
	if (bFresh)
	{
		BaseSkyLight = Cycle->SkyLight ? Cycle->SkyLight->Intensity : 1.f;
		BaseMie = Cycle->SkyAtmosphere ? Cycle->SkyAtmosphere->MieScatteringScale : 1.f;
		BaseSkyFactor = Cycle->SkyAtmosphere ? Cycle->SkyAtmosphere->SkyLuminanceFactor : FLinearColor::White;
	}
	const bool bActive = Mix.LightDifference(FAshfallWeatherMix::Neutral()) > .002f || RainStrength > .002f;
	if (!bActive)
	{
		if (bLookApplied) RestoreLook();
		return;
	}
	const FAshfallDayNightFrame F = FAshfallWeatherLighting::Apply(Clock, Mix, Look);
	const float Rain = FMath::Clamp(RainStrength, 0.f, 1.f);
	const float SunWeight = FMath::Clamp(Clock.SunVisibility, 0.f, 1.f);
	if (Cycle->Sun)
	{
		const float ExtraSunDim = FMath::Clamp(Rain * 0.45f - Mix.SunDim, 0.f, 0.7f);
		Cycle->Sun->SetIntensity(F.KeyIntensity * (1.f - ExtraSunDim) * SunWeight * Cycle->SunLuxPerUnityUnit);
		Cycle->Sun->SetLightColor(F.KeyColor, true);
		// Unity dims the sky's sun disc by sunDiscDim at full dust (sunVisibility).
		float Disc = Clock.SunVisibility > 1e-3f ? FMath::Clamp(F.SunVisibility / Clock.SunVisibility, 0.f, 1.f) : 1.f;
		if (Rain > 0.f)
		{
			Disc = FMath::Min(Disc, 1.f - Rain * 0.65f);
		}
		Cycle->Sun->SetAtmosphereSunDiskColorScale(FLinearColor(Disc, Disc, Disc, 1.f));
	}
	if (Cycle->Moon)
	{
		Cycle->Moon->SetIntensity(F.KeyIntensity * (1.f - SunWeight) * Cycle->MoonLuxPerUnityUnit);
		Cycle->Moon->SetLightColor(F.KeyColor, true);
	}
	if (Cycle->SkyLight)
	{
		float SkyIntensity = BaseSkyLight * (1.f + Look.FillLift * FMath::Clamp(Mix.SunDim, 0.f, 1.f));
		if (Rain > 0.f && Mix.SunDim <= 0.001f)
		{
			SkyIntensity *= (1.f - Rain * 0.12f);
		}
		Cycle->SkyLight->SetIntensity(SkyIntensity);
	}
	const float EffectiveHaze = FMath::Max(FMath::Max(1.f, Mix.Haze), 1.f + Rain * 0.9f);
	if (Cycle->HeightFog)
	{
		// Unity divides the fog start/end distances by haze; exponential fog density times haze closes in the same way.
		AppliedFogDensity = Cycle->FogDensity * EffectiveHaze;
		Cycle->HeightFog->SetFogDensity(AppliedFogDensity);
		const FLinearColor RainMist(0.62f, 0.68f, 0.75f, 1.f);
		const FLinearColor FogColor = FMath::Lerp(F.FogColor * Cycle->FogColorScale, RainMist, Rain * 0.55f);
		Cycle->HeightFog->SetFogInscatteringColor(FogColor);
	}
	if (Cycle->SkyAtmosphere)
	{
		// The horizon takes the dust colour (Unity skyVeil) and the air thickens with the haze.
		const float Veil = Look.SkyVeil * FMath::Clamp(Mix.Warmth, 0.f, 1.f);
		const FLinearColor Tint = FMath::Lerp(FLinearColor::White, Normalised(Look.FogTint * Clock.FogColor), Veil * .6f);
		Cycle->SkyAtmosphere->SetSkyLuminanceFactor(BaseSkyFactor * Tint);
		Cycle->SkyAtmosphere->SetMieScatteringScale(BaseMie * FMath::Pow(EffectiveHaze, 1.5f));
	}
	bLookApplied = true;
}

void UAshfallWeatherSubsystem::RestoreLook()
{
	AAshfallDayCycle* Cycle = CachedDayCycle.Get();
	if (!bLookApplied || !Cycle) { bLookApplied = false; return; }
	if (Cycle->Sun) Cycle->Sun->SetAtmosphereSunDiskColorScale(FLinearColor::White);
	if (Cycle->HeightFog) Cycle->HeightFog->SetFogDensity(Cycle->FogDensity);
	if (Cycle->SkyAtmosphere)
	{
		Cycle->SkyAtmosphere->SetMieScatteringScale(BaseMie);
		Cycle->SkyAtmosphere->SetSkyLuminanceFactor(BaseSkyFactor);
	}
	Cycle->ApplyNow();
	bLookApplied = false;
}

void UAshfallWeatherSubsystem::DriveAudio(float Dt)
{
	UAshfallAudioSubsystem* Audio = UAshfallAudioSubsystem::Get(this);
	if (!Audio) return;
	auto Ensure = [this, Audio](TObjectPtr<UAudioComponent>& C, const FString& Clip)
	{
		if (C || Clip.IsEmpty()) return;
		if (USoundBase* Sound = Audio->LoadSound(Clip))
		{
			C = UGameplayStatics::CreateSound2D(GetWorld(), Sound, 0.f, 1.f, 0.f, nullptr, false, false);
			if (C) C->SoundClassOverride = Audio->GetClass(EAshfallAudioGroup::Ambience);
		}
	};
	Ensure(BedComponent, WindBedClip);
	Ensure(FrontComponent, FrontClip);
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const float StateDuck = Session ? FAshfallAudioMix::TargetMusicDuck(FAshfallAudioMix::UnityStateName(Session->GetModal()), MenuDuckLevel, MenuDuckLevel) : 1.f;
	const float Level = FMath::Clamp((Amplitude - SilentStrength) / FMath::Max(.001f, FullStrength - SilentStrength), 0.f, 1.f);
	// The Ambience setting is the class volume (Unity multiplied it in here).
	const float BedTarget = bStarted ? WindBedVolume * Level * StateDuck : 0.f;
	const float FrontTarget = bStarted ? FrontVolume * FMath::Clamp(Mix.Sand, 0.f, 1.f) * StateDuck : 0.f;
	const float K = FAshfallWeatherMix::EaseFactor(Dt, Smoothing);
	Bed = FMath::Lerp(Bed, BedTarget, K);
	Front = FMath::Lerp(Front, FrontTarget, K);
	auto Set = [](UAudioComponent* C, float Volume, float Pitch)
	{
		if (!C || !C->Sound) return;
		C->SetVolumeMultiplier(Volume);
		C->SetPitchMultiplier(Pitch);
		if (Volume > .0005f)
		{
			if (!C->IsPlaying())
			{
				// Different start points keep the two loops (and successive starts) from lining up.
				C->Play(FMath::FRand() * C->Sound->GetDuration() * .95f);
			}
		}
		else if (C->IsPlaying())
		{
			C->Stop();
		}
	};
	Set(BedComponent, Bed, FMath::Lerp(BedPitch.X, BedPitch.Y, Level));
	Set(FrontComponent, Front, 1.f);
}

TSharedRef<FJsonObject> UAshfallWeatherSubsystem::DevState() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("available"), true);
	O->SetBoolField(TEXT("dataLoaded"), bLoaded);
	O->SetStringField(TEXT("state"), FAshfallWeatherRules::Name(GetState()));
	O->SetBoolField(TEXT("held"), Schedule && Schedule->bHeld);
	O->SetBoolField(TEXT("forcedRun"), Schedule && Schedule->bForcedRun);
	O->SetNumberField(TEXT("remaining"), Schedule ? Schedule->Remaining : 0.f);
	O->SetNumberField(TEXT("elapsed"), Schedule ? Schedule->Elapsed : 0.f);
	O->SetBoolField(TEXT("grace"), Schedule && Schedule->InGrace());
	O->SetNumberField(TEXT("fronts"), Schedule ? Schedule->Fronts : 0);
	O->SetNumberField(TEXT("sinceFront"), Schedule ? Schedule->SinceFront : 0.f);
	O->SetBoolField(TEXT("frontAllowed"), FrontAllowed());
	O->SetBoolField(TEXT("started"), bStarted);
	O->SetNumberField(TEXT("windStrength"), FAshfallWeatherConditions::WindStrength());
	O->SetNumberField(TEXT("windRate"), Mix.WindRate);
	O->SetNumberField(TEXT("gust"), Mix.Gust);
	O->SetNumberField(TEXT("gustEnvelope"), Envelope);
	O->SetNumberField(TEXT("visibility"), FAshfallWeatherConditions::Visibility());
	const FVector W = FAshfallWeatherConditions::Wind();
	O->SetArrayField(TEXT("wind"), { MakeShared<FJsonValueNumber>(W.X), MakeShared<FJsonValueNumber>(W.Y), MakeShared<FJsonValueNumber>(W.Z) });
	O->SetNumberField(TEXT("haze"), Mix.Haze);
	O->SetNumberField(TEXT("dust"), Mix.Dust);
	O->SetNumberField(TEXT("sand"), Mix.Sand);
	O->SetNumberField(TEXT("sunDim"), Mix.SunDim);
	O->SetNumberField(TEXT("warmth"), Mix.Warmth);
	O->SetNumberField(TEXT("rain"), RainStrength);
	O->SetNumberField(TEXT("cloudCoverage"), GetEffectiveCloudCoverage());
	if (HasCloudCoverageOverride())
	{
		O->SetNumberField(TEXT("cloudCoverageOverride"), CloudCoverageOverride);
	}
	else
	{
		O->SetBoolField(TEXT("cloudCoverageOverride"), false);
	}
	if (HasWindStrengthOverride())
	{
		O->SetNumberField(TEXT("windStrengthOverride"), WindStrengthOverride);
	}
	else
	{
		O->SetBoolField(TEXT("windStrengthOverride"), false);
	}
	O->SetBoolField(TEXT("reducedMotion"), bReduced);
	O->SetBoolField(TEXT("lookApplied"), bLookApplied);
	O->SetNumberField(TEXT("fogDensity"), bLookApplied ? AppliedFogDensity : (CachedDayCycle.IsValid() ? CachedDayCycle->FogDensity : 0.f));
	if (const AAshfallDayCycle* Cycle = CachedDayCycle.Get())
	{
		O->SetNumberField(TEXT("lampStrength"), Cycle->GetCurrentFrame().LampStrength);
		O->SetNumberField(TEXT("sunLux"), Cycle->Sun ? Cycle->Sun->Intensity : 0.f);
	}
	O->SetNumberField(TEXT("announcements"), Announcements);
	O->SetStringField(TEXT("lastAnnouncement"), LastAnnouncement);
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this))
	{
		O->SetStringField(TEXT("bermsStep"), Session->GetCore().BermsStep);
	}
	TSharedRef<FJsonObject> A = MakeShared<FJsonObject>();
	A->SetNumberField(TEXT("bedVolume"), BedComponent ? BedComponent->VolumeMultiplier : 0.f);
	A->SetBoolField(TEXT("bedPlaying"), BedComponent && BedComponent->IsPlaying());
	A->SetStringField(TEXT("bedClip"), BedComponent && BedComponent->Sound ? BedComponent->Sound->GetName() : FString());
	A->SetNumberField(TEXT("frontVolume"), FrontComponent ? FrontComponent->VolumeMultiplier : 0.f);
	A->SetBoolField(TEXT("frontPlaying"), FrontComponent && FrontComponent->IsPlaying());
	A->SetStringField(TEXT("frontClip"), FrontComponent && FrontComponent->Sound ? FrontComponent->Sound->GetName() : FString());
	A->SetStringField(TEXT("group"), TEXT("Ambience"));
	O->SetObjectField(TEXT("audio"), A);
	return O;
}

void UAshfallWeatherSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Root) const
{
	// Unity WeatherDirector.QaSnapshot: available, state, held, windStrength, visibility, sand (+ the look applied).
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("available"), true);
	O->SetStringField(TEXT("state"), FAshfallWeatherRules::Name(GetState()));
	O->SetBoolField(TEXT("held"), Schedule && Schedule->bHeld);
	O->SetNumberField(TEXT("windStrength"), FAshfallWeatherConditions::WindStrength());
	O->SetNumberField(TEXT("visibility"), FAshfallWeatherConditions::Visibility());
	O->SetNumberField(TEXT("sand"), Mix.Sand);
	O->SetNumberField(TEXT("haze"), Mix.Haze);
	O->SetNumberField(TEXT("rain"), RainStrength);
	O->SetNumberField(TEXT("cloudCoverage"), GetEffectiveCloudCoverage());
	if (HasCloudCoverageOverride())
	{
		O->SetNumberField(TEXT("cloudCoverageOverride"), CloudCoverageOverride);
	}
	else
	{
		O->SetBoolField(TEXT("cloudCoverageOverride"), false);
	}
	if (HasWindStrengthOverride())
	{
		O->SetNumberField(TEXT("windStrengthOverride"), WindStrengthOverride);
	}
	else
	{
		O->SetBoolField(TEXT("windStrengthOverride"), false);
	}
	O->SetBoolField(TEXT("frontAllowed"), FrontAllowed());
	O->SetBoolField(TEXT("grace"), Schedule && Schedule->InGrace());
	O->SetBoolField(TEXT("lookApplied"), bLookApplied);
	O->SetNumberField(TEXT("announcements"), Announcements);
	Root->SetObjectField(TEXT("weather"), O);
}

bool UAshfallWeatherSubsystem::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError)
{
	if (Action != TEXT("dev.weather.set") && Action != TEXT("dev.weather.reset") && Action != TEXT("dev.weather.state")) return false;
	if (Action == TEXT("dev.weather.state"))
	{
		FString Text;
		const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
		FJsonSerializer::Serialize(DevState(), W);
		if (!FFileHelper::SaveStringToFile(Text, *FPaths::Combine(Folder, TEXT("weather-state.json")))) OutError = TEXT("io_error: cannot write weather-state.json");
		return true;
	}
	bool bInstantArg = false;
	if (Command.IsValid() && Command->HasField(TEXT("instant")))
	{
		if (!Command->TryGetBoolField(TEXT("instant"), bInstantArg))
		{
			OutError = TEXT("invalid_argument: Instant must be a JSON boolean.");
			return true;
		}
	}
	if (Action == TEXT("dev.weather.reset"))
	{
		ResetToCalm(bInstantArg);
		ApplyNow();
		return true;
	}
	FString State;
	bool bHasOverrideArg = false;
	if (Command.IsValid())
	{
		Command->TryGetStringField(TEXT("state"), State);
		if (Command->HasField(TEXT("cloudCoverage")))
		{
			bHasOverrideArg = true;
			double Val = 0.0;
			FString Str;
			if (Command->TryGetStringField(TEXT("cloudCoverage"), Str) && Str.Equals(TEXT("auto"), ESearchCase::IgnoreCase))
			{
				ClearCloudCoverageOverride();
			}
			else if (Command->TryGetNumberField(TEXT("cloudCoverage"), Val) && FMath::IsFinite(Val))
			{
				SetCloudCoverageOverride(static_cast<float>(Val));
			}
			else
			{
				OutError = TEXT("invalid_argument: cloudCoverage must be a number in [0, 1] or \"auto\".");
				return true;
			}
		}
		if (Command->HasField(TEXT("rain")))
		{
			bHasOverrideArg = true;
			double Val = 0.0;
			if (Command->TryGetNumberField(TEXT("rain"), Val) && FMath::IsFinite(Val))
			{
				SetRainStrength(static_cast<float>(Val));
			}
			else
			{
				OutError = TEXT("invalid_argument: rain must be a number in [0, 1].");
				return true;
			}
		}
		if (Command->HasField(TEXT("windStrength")))
		{
			bHasOverrideArg = true;
			double Val = 0.0;
			FString Str;
			if (Command->TryGetStringField(TEXT("windStrength"), Str) && Str.Equals(TEXT("auto"), ESearchCase::IgnoreCase))
			{
				ClearWindStrengthOverride();
			}
			else if (Command->TryGetNumberField(TEXT("windStrength"), Val) && FMath::IsFinite(Val))
			{
				SetWindStrengthOverride(static_cast<float>(Val));
			}
			else
			{
				OutError = TEXT("invalid_argument: windStrength must be a number in [0, 5] or \"auto\".");
				return true;
			}
		}
	}
	if (!State.IsEmpty() || !bHasOverrideArg)
	{
		if (!DevSet(State, bInstantArg, OutError))
		{
			return true;
		}
	}
	if (bInstantArg || bHasOverrideArg)
	{
		ApplyNow();
	}
	return true;
}
