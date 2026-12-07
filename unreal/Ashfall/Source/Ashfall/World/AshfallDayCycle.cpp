#include "World/AshfallDayCycle.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Dom/JsonObject.h"
#include "Effects/AshfallEffectsSubsystem.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallGameLog.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Weather/AshfallWeatherModel.h"
#include "World/AshfallLightCircuit.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDayCycle)

namespace AshfallDayCycle
{
	static const FName LampStrengthName(TEXT("LampStrength"));
	static const FName NightAmountName(TEXT("NightAmount"));
	static const FName TimeOfDayName(TEXT("TimeOfDay01"));
	static const FName WindName(TEXT("Wind"));
	static const FName CloudCoverageName(TEXT("CloudCoverage"));
	static const FName StormFrontName(TEXT("StormFront"));
	static const TCHAR* FallbackCloudMaterialPath = TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst");
}

AAshfallDayCycle::AAshfallDayCycle()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(Root);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->bAtmosphereSunLight = true;
	Sun->AtmosphereSunLightIndex = 0;
	Sun->Intensity = 10.f;

	Moon = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Moon"));
	Moon->SetupAttachment(Root);
	Moon->SetMobility(EComponentMobility::Movable);
	Moon->bAtmosphereSunLight = true;
	Moon->AtmosphereSunLightIndex = 1;
	Moon->Intensity = 0.f;
	Moon->CloudScatteredLuminanceScale = FLinearColor(0.25f, 0.25f, 0.25f, 1.f);

	SkyAtmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("SkyAtmosphere"));
	SkyAtmosphere->SetupAttachment(Root);
	SkyAtmosphere->MultiScatteringFactor = 1.0f;
	SkyAtmosphere->MieScattering = FLinearColor(1.0f, 0.78f, 0.56f, 1.f);
	SkyAtmosphere->MieAnisotropy = 0.76f;
	SkyAtmosphere->MieScatteringScale = BaseMieScatteringScale;
	SkyAtmosphere->AerialPespectiveViewDistanceScale = 1.15f;

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(Root);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;
	SkyLight->SourceType = SLS_CapturedScene;
	SkyLight->bLowerHemisphereIsBlack = false;

	HeightFog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("HeightFog"));
	HeightFog->SetupAttachment(Root);
	HeightFog->FogCutoffDistance = 200000.f;
	HeightFog->FogMaxOpacity = 0.85f;

	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(Root);
	Clouds->LayerBottomAltitude = 4.2f;
	Clouds->LayerHeight = 4.0f;
	Clouds->TracingStartMaxDistance = 200.f;
	Clouds->TracingMaxDistance = 120.f;
	Clouds->ViewSampleCountScale = 1.0f;
	Clouds->ShadowViewSampleCountScale = 0.5f;
	Clouds->StopTracingTransmittanceThreshold = 0.01f;
	Clouds->SkyLightCloudBottomOcclusion = 0.30f;
	Clouds->bUsePerSampleAtmosphericLightTransmittance = true;
	Clouds->GroundAlbedo = FColor(186, 144, 102, 255);

	Exposure = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Exposure"));
	Exposure->SetupAttachment(Root);
	Exposure->bUnbound = true;
	Exposure->Settings.bOverride_ColorContrast = true;
	Exposure->Settings.ColorContrast = FVector4(FilmContrast, FilmContrast, FilmContrast, 1.0);
	Exposure->Settings.bOverride_FilmSlope = true;
	Exposure->Settings.FilmSlope = FilmSlope;
	Exposure->Settings.bOverride_FilmToe = true;
	Exposure->Settings.FilmToe = FilmToe;
	Exposure->Settings.bOverride_VignetteIntensity = true;
	Exposure->Settings.VignetteIntensity = VignetteIntensity;
	Exposure->Settings.bOverride_BloomIntensity = true;
	Exposure->Settings.BloomIntensity = BloomIntensity;

	LightCircuit = CreateDefaultSubobject<UAshfallLightCircuitComponent>(TEXT("LightCircuit"));

	ParameterCollection = TSoftObjectPtr<UMaterialParameterCollection>(FSoftObjectPath(TEXT("/Game/Ashfall/Materials/MPC_Ward.MPC_Ward")));
	CloudMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Game/Ashfall/Materials/M_AshfallVolumetricCloud.M_AshfallVolumetricCloud")));
}

const FAshfallDayNightProfile* AAshfallDayCycle::ActiveProfile() const
{
	if (bHasOverride)
	{
		return &OverrideProfile;
	}
	const UWorld* World = GetWorld();
	const UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
	return Time && Time->HasValidProfile() ? &Time->GetProfile() : nullptr;
}

void AAshfallDayCycle::BeginPlay()
{
	Super::BeginPlay();

	if (!ProfileJsonOverride.IsEmpty())
	{
		FString Error;
		bHasOverride = FAshfallDayNightProfile::LoadJsonFile(ProfileJsonOverride, OverrideProfile, Error);
		if (!bHasOverride)
		{
			UE_LOG(LogAshfallGame, Warning, TEXT("Day cycle profile override not loaded: %s"), *Error);
		}
	}

	if (const FAshfallDayNightProfile* Profile = ActiveProfile())
	{
		PeakAmbientLuminance = KINDA_SMALL_NUMBER;
		for (const FAshfallDayNightFrame& Frame : Profile->Frames)
		{
			PeakAmbientLuminance = FMath::Max(PeakAmbientLuminance, Frame.AmbientSky.GetLuminance());
		}
	}
	else
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Day cycle has no valid profile; lighting stays as placed."));
	}

	UMaterialInterface* CloudMat = nullptr;
	if (!CloudMaterial.IsNull())
	{
		CloudMat = CloudMaterial.Get();
		if (!CloudMat)
		{
			CloudMat = LoadObject<UMaterialInterface>(nullptr, *CloudMaterial.ToSoftObjectPath().ToString(), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
	}
	if (!CloudMat)
	{
		CloudMat = LoadObject<UMaterialInterface>(nullptr, AshfallDayCycle::FallbackCloudMaterialPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	if (CloudMat)
	{
		Clouds->SetMaterial(CloudMat);
	}
	HeightFog->SetFogDensity(FogDensity);
	LoadDevTuningJson();
	ApplyNow();
}

void AAshfallDayCycle::ComputeAtmosphereTuning(
	float SunVisibility,
	float SunPitchDeg,
	float SkyExposure,
	float InSkyLuminanceScale,
	float InBaseMieScale,
	const FLinearColor& InNightSkyTint,
	float& OutMieScale,
	FLinearColor& OutSkyLuminance)
{
	const float SunWeight = FMath::Clamp(SunVisibility, 0.f, 1.f);
	const float NightWeight = 1.f - SunWeight;
	const float LowSun = SunWeight * (1.f - FMath::SmoothStep(4.f, 26.f, FMath::Abs(SunPitchDeg)));
	const float SunsetMie = InBaseMieScale * 2.2f;
	const float NightMie = InBaseMieScale * 0.60f;
	const float DayToSunsetMie = FMath::Lerp(InBaseMieScale, SunsetMie, LowSun);
	OutMieScale = FMath::Lerp(DayToSunsetMie, NightMie, FMath::SmoothStep(0.35f, 0.95f, NightWeight));

	const FLinearColor Tint = FMath::Lerp(FLinearColor::White, InNightSkyTint, FMath::SmoothStep(0.25f, 0.95f, NightWeight));
	OutSkyLuminance = Tint * (SkyExposure * InSkyLuminanceScale);
}

float AAshfallDayCycle::ComputeRayleighScale(float SunVisibility, float SunPitchDeg)
{
	const float SunWeight = FMath::Clamp(SunVisibility, 0.f, 1.f);
	const float NightWeight = 1.f - SunWeight;
	const float LowSun = SunWeight * (1.f - FMath::SmoothStep(4.f, 26.f, FMath::Abs(SunPitchDeg)));
	// UE5 SkyAtmosphere RayleighScatteringScale defaults to 0.0331 (Earth atmosphere at sea level).
	const float DayScale = FMath::Lerp(0.0331f, 0.0390f, LowSun);
	return FMath::Lerp(DayScale, 0.0260f, FMath::SmoothStep(0.35f, 0.95f, NightWeight));
}

void AAshfallDayCycle::ComputeWeatherCloudParams(
	float Visibility,
	float DustEmission,
	float& OutCloudCoverage,
	float& OutStormFront)
{
	const float StormFromVis = FMath::Clamp((1.f - Visibility) / 0.55f, 0.f, 1.f);
	const float StormFromDust = FMath::Clamp((DustEmission - 1.f) * 0.65f, 0.f, 1.f);
	OutStormFront = FMath::Clamp(FMath::Max(StormFromVis, StormFromDust), 0.f, 1.f);
	OutCloudCoverage = FMath::Lerp(0.34f, 0.86f, OutStormFront);
}

void AAshfallDayCycle::ComputeEffectiveCloudParams(
	float Visibility,
	float DustEmission,
	float CloudCoverageOverride,
	float RainStrength,
	float& OutCloudCoverage,
	float& OutStormFront)
{
	float AutoCov = 0.34f;
	float AutoStorm = 0.f;
	ComputeWeatherCloudParams(Visibility, DustEmission, AutoCov, AutoStorm);

	const float Rain = FMath::Clamp(RainStrength, 0.f, 1.f);
	if (CloudCoverageOverride >= 0.f)
	{
		OutCloudCoverage = FMath::Clamp(CloudCoverageOverride, 0.f, 1.f);
	}
	else
	{
		OutCloudCoverage = FMath::Max(AutoCov, FMath::Lerp(AutoCov, 0.92f, Rain));
	}

	if (CloudCoverageOverride >= 0.f && OutCloudCoverage <= 0.005f)
	{
		OutStormFront = 0.f;
	}
	else
	{
		const float OvercastStorm = FMath::Clamp((OutCloudCoverage - 0.65f) / 0.35f, 0.f, 1.f) * 0.65f;
		OutStormFront = FMath::Clamp(FMath::Max3(AutoStorm, Rain * 0.85f, OvercastStorm), 0.f, 1.f);
	}
}

float AAshfallDayCycle::ComputeNightExposureOffset(float SunVisibility, float InNightExposureBoost)
{
	const float NightWeight = 1.f - FMath::Clamp(SunVisibility, 0.f, 1.f);
	return InNightExposureBoost * FMath::SmoothStep(0.15f, 0.90f, NightWeight);
}

AAshfallDayCycle* AAshfallDayCycle::Find(const UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	TActorIterator<AAshfallDayCycle> It(World);
	return It ? *It : nullptr;
}

void AAshfallDayCycle::ResetTuningToDefaults()
{
	const AAshfallDayCycle* Def = GetDefault<AAshfallDayCycle>();
	if (!Def)
	{
		return;
	}
	SunLuxPerUnityUnit = Def->SunLuxPerUnityUnit;
	MoonLuxPerUnityUnit = Def->MoonLuxPerUnityUnit;
	SkyLightPeakIntensity = Def->SkyLightPeakIntensity;
	SkyLightMinIntensity = Def->SkyLightMinIntensity;
	FogColorScale = Def->FogColorScale;
	FogDensity = Def->FogDensity;
	ExposureBiasScale = Def->ExposureBiasScale;
	NightExposureBoost = Def->NightExposureBoost;
	SkyLuminanceScale = Def->SkyLuminanceScale;
	FilmContrast = Def->FilmContrast;
	FilmSlope = Def->FilmSlope;
	FilmToe = Def->FilmToe;
	VignetteIntensity = Def->VignetteIntensity;
	BloomIntensity = Def->BloomIntensity;
	NightSkylightLeaking = Def->NightSkylightLeaking;
	LampCircuitMultiplier = Def->LampCircuitMultiplier;
	BaseMieScatteringScale = Def->BaseMieScatteringScale;
	ApplyNow(true);
}

bool AAshfallDayCycle::SaveDevTuningJson(FString& OutPath) const
{
	OutPath = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Config"), TEXT("DevLighting.json"));
	TSharedRef<FJsonObject> JsonRoot = MakeShared<FJsonObject>();
	JsonRoot->SetNumberField(TEXT("sunLuxPerUnityUnit"), SunLuxPerUnityUnit);
	JsonRoot->SetNumberField(TEXT("moonLuxPerUnityUnit"), MoonLuxPerUnityUnit);
	JsonRoot->SetNumberField(TEXT("skyLightPeakIntensity"), SkyLightPeakIntensity);
	JsonRoot->SetNumberField(TEXT("skyLightMinIntensity"), SkyLightMinIntensity);
	JsonRoot->SetNumberField(TEXT("fogColorScale"), FogColorScale);
	JsonRoot->SetNumberField(TEXT("fogDensity"), FogDensity);
	JsonRoot->SetNumberField(TEXT("exposureBiasScale"), ExposureBiasScale);
	JsonRoot->SetNumberField(TEXT("nightExposureBoost"), NightExposureBoost);
	JsonRoot->SetNumberField(TEXT("skyLuminanceScale"), SkyLuminanceScale);
	JsonRoot->SetNumberField(TEXT("filmContrast"), FilmContrast);
	JsonRoot->SetNumberField(TEXT("filmSlope"), FilmSlope);
	JsonRoot->SetNumberField(TEXT("filmToe"), FilmToe);
	JsonRoot->SetNumberField(TEXT("vignetteIntensity"), VignetteIntensity);
	JsonRoot->SetNumberField(TEXT("bloomIntensity"), BloomIntensity);
	JsonRoot->SetNumberField(TEXT("nightSkylightLeaking"), NightSkylightLeaking);
	JsonRoot->SetNumberField(TEXT("lampCircuitMultiplier"), LampCircuitMultiplier);

	FString Text;
	TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Text);
	if (!FJsonSerializer::Serialize(JsonRoot, Writer))
	{
		return false;
	}
	return FFileHelper::SaveStringToFile(Text, *OutPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

bool AAshfallDayCycle::LoadDevTuningJson()
{
	const FString Path = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Config"), TEXT("DevLighting.json"));
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		return false;
	}
	TSharedPtr<FJsonObject> JsonRoot;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), JsonRoot) || !JsonRoot.IsValid())
	{
		return false;
	}
	auto ReadNum = [&JsonRoot](const TCHAR* Key, float& Target, float MinVal, float MaxVal)
	{
		double V = 0.0;
		if (JsonRoot->TryGetNumberField(Key, V) && FMath::IsFinite(V))
		{
			Target = FMath::Clamp(float(V), MinVal, MaxVal);
		}
	};
	ReadNum(TEXT("sunLuxPerUnityUnit"), SunLuxPerUnityUnit, 0.f, 50.f);
	ReadNum(TEXT("moonLuxPerUnityUnit"), MoonLuxPerUnityUnit, 0.f, 20.f);
	ReadNum(TEXT("skyLightPeakIntensity"), SkyLightPeakIntensity, 0.f, 10.f);
	ReadNum(TEXT("skyLightMinIntensity"), SkyLightMinIntensity, 0.f, 5.f);
	ReadNum(TEXT("fogColorScale"), FogColorScale, 0.f, 5.f);
	ReadNum(TEXT("fogDensity"), FogDensity, 0.f, 0.25f);
	ReadNum(TEXT("exposureBiasScale"), ExposureBiasScale, 0.f, 5.f);
	ReadNum(TEXT("nightExposureBoost"), NightExposureBoost, -3.f, 4.f);
	ReadNum(TEXT("skyLuminanceScale"), SkyLuminanceScale, 0.f, 5.f);
	ReadNum(TEXT("filmContrast"), FilmContrast, 0.5f, 2.f);
	ReadNum(TEXT("filmSlope"), FilmSlope, 0.2f, 1.5f);
	ReadNum(TEXT("filmToe"), FilmToe, 0.1f, 1.f);
	ReadNum(TEXT("vignetteIntensity"), VignetteIntensity, 0.f, 1.f);
	ReadNum(TEXT("bloomIntensity"), BloomIntensity, 0.f, 2.f);
	ReadNum(TEXT("nightSkylightLeaking"), NightSkylightLeaking, 0.f, 0.5f);
	ReadNum(TEXT("lampCircuitMultiplier"), LampCircuitMultiplier, 0.f, 4.f);
	UE_LOG(LogAshfallGame, Log, TEXT("Loaded developer lighting tuning from %s"), *Path);
	return true;
}

void AAshfallDayCycle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UWorld* World = GetWorld();
	const UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
	const float Hour = Time ? Time->GetHour() : AppliedHour;
	if (Hour != AppliedHour)
	{
		ApplyNow();
	}
	else
	{
		WriteWeatherParameters();
	}
}

void AAshfallDayCycle::ApplyNow(bool bRecaptureSky)
{
	const FAshfallDayNightProfile* Profile = ActiveProfile();
	if (!Profile)
	{
		return;
	}
	const UWorld* World = GetWorld();
	const UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
	const float Hour = Time ? Time->GetHour() : Profile->DefaultHour;
	CurrentFrame = Profile->Evaluate(Hour);
	AppliedHour = Hour;
	ApplyFrame(CurrentFrame, Hour);
	if (bRecaptureSky && SkyLight)
	{
		SkyLight->RecaptureSky();
	}
}

void AAshfallDayCycle::ApplyFrame(const FAshfallDayNightFrame& Frame, float Hour)
{
	const FRotator KeyRotation = FAshfallUnityEuler::KeyLightRotation(Frame.KeyRotation);
	const float SunWeight = FMath::Clamp(Frame.SunVisibility, 0.f, 1.f);
	const float NightWeight = 1.f - SunWeight;

	Sun->SetWorldRotation(KeyRotation);
	Sun->SetLightColor(Frame.KeyColor, /*bSRGB*/ true);
	Sun->SetIntensity(Frame.KeyIntensity * SunWeight * SunLuxPerUnityUnit);

	Moon->SetWorldRotation(KeyRotation);
	Moon->SetLightColor(Frame.KeyColor, /*bSRGB*/ true);
	Moon->SetIntensity(Frame.KeyIntensity * NightWeight * MoonLuxPerUnityUnit);

	const float Ambient = Frame.AmbientSky.GetLuminance() / FMath::Max(PeakAmbientLuminance, KINDA_SMALL_NUMBER);
	SkyLight->SetIntensity(FMath::Max(SkyLightMinIntensity, Ambient * SkyLightPeakIntensity));
	SkyLight->SetLowerHemisphereColor(Frame.AmbientGround);

	float TunedMieScale = BaseMieScatteringScale;
	FLinearColor TunedSkyLuminance = FLinearColor::White * (Frame.SkyExposure * SkyLuminanceScale);
	ComputeAtmosphereTuning(
		SunWeight,
		float(KeyRotation.Pitch),
		Frame.SkyExposure,
		SkyLuminanceScale,
		BaseMieScatteringScale,
		NightSkyTint,
		TunedMieScale,
		TunedSkyLuminance);
	SkyAtmosphere->SetMieScatteringScale(TunedMieScale);
	SkyAtmosphere->SetRayleighScatteringScale(ComputeRayleighScale(SunWeight, float(KeyRotation.Pitch)));
	SkyAtmosphere->SetSkyLuminanceFactor(TunedSkyLuminance);

	HeightFog->SetFogDensity(FogDensity);
	HeightFog->SetFogInscatteringColor(Frame.FogColor * FogColorScale);

	const float NightEv = ComputeNightExposureOffset(SunWeight, NightExposureBoost);
	const float NightLeak = NightSkylightLeaking * FMath::SmoothStep(0.15f, 0.90f, NightWeight);

	Exposure->Settings.bOverride_AutoExposureBias = (ExposureBiasScale != 0.f || !FMath::IsNearlyZero(NightEv));
	Exposure->Settings.AutoExposureBias = Frame.PostExposure * ExposureBiasScale + NightEv;
	Exposure->Settings.bOverride_ColorContrast = true;
	Exposure->Settings.ColorContrast = FVector4(FilmContrast, FilmContrast, FilmContrast, 1.0);
	Exposure->Settings.bOverride_FilmSlope = true;
	Exposure->Settings.FilmSlope = FilmSlope;
	Exposure->Settings.bOverride_FilmToe = true;
	Exposure->Settings.FilmToe = FilmToe;
	Exposure->Settings.bOverride_VignetteIntensity = true;
	Exposure->Settings.VignetteIntensity = VignetteIntensity;
	Exposure->Settings.bOverride_BloomIntensity = true;
	Exposure->Settings.BloomIntensity = BloomIntensity;
	Exposure->Settings.bOverride_LumenSkylightLeaking = true;
	Exposure->Settings.LumenSkylightLeaking = NightLeak;
	Exposure->MarkRenderStateDirty();

	if (const UWorld* World = GetWorld())
	{
		for (TActorIterator<APostProcessVolume> It(World); It; ++It)
		{
			APostProcessVolume* PPV = *It;
			if (PPV && PPV->bUnbound && PPV->ActorHasTag(TEXT("ashfall.look")))
			{
				PPV->Settings.bOverride_ColorContrast = true;
				PPV->Settings.ColorContrast = FVector4(FilmContrast, FilmContrast, FilmContrast, 1.0);
				PPV->Settings.bOverride_FilmSlope = true;
				PPV->Settings.FilmSlope = FilmSlope;
				PPV->Settings.bOverride_FilmToe = true;
				PPV->Settings.FilmToe = FilmToe;
				PPV->Settings.bOverride_VignetteIntensity = true;
				PPV->Settings.VignetteIntensity = VignetteIntensity;
				PPV->Settings.bOverride_BloomIntensity = true;
				PPV->Settings.BloomIntensity = BloomIntensity;
				PPV->Settings.bOverride_LumenSkylightLeaking = true;
				PPV->Settings.LumenSkylightLeaking = NightLeak;
				PPV->MarkComponentsRenderStateDirty();
			}
		}
	}

	if (LightCircuit)
	{
		LightCircuit->IntensityMultiplier = LampCircuitMultiplier;
		LightCircuit->Apply(Frame.LampStrength, true);
	}
	WriteParameters(Frame, Hour);
}

UMaterialParameterCollectionInstance* AAshfallDayCycle::ResolveParameterCollectionInstance()
{
	if (!bCollectionChecked)
	{
		bCollectionChecked = true;
		LoadedCollection = ParameterCollection.IsNull() ? nullptr : ParameterCollection.LoadSynchronous();
		if (!LoadedCollection)
		{
			UE_LOG(LogAshfallGame, Log, TEXT("MPC_Ward not found; material parameters are not written."));
		}
	}
	UWorld* World = GetWorld();
	if (!LoadedCollection || !World)
	{
		return nullptr;
	}
	return World->GetParameterCollectionInstance(LoadedCollection);
}

void AAshfallDayCycle::WriteParameters(const FAshfallDayNightFrame& Frame, float Hour)
{
	UMaterialParameterCollectionInstance* Instance = ResolveParameterCollectionInstance();
	if (!Instance)
	{
		return;
	}
	auto SetScalar = [this, Instance](FName Name, float Value)
	{
		if (LoadedCollection->GetScalarParameterByName(Name))
		{
			Instance->SetScalarParameterValue(Name, Value);
		}
	};
	SetScalar(AshfallDayCycle::LampStrengthName, Frame.LampStrength);
	SetScalar(AshfallDayCycle::NightAmountName, 1.f - FMath::Clamp(Frame.SunVisibility, 0.f, 1.f));
	SetScalar(AshfallDayCycle::TimeOfDayName, FAshfallClockMath::Wrap(Hour) / 24.f);
	if (LoadedCollection->GetVectorParameterByName(AshfallDayCycle::WindName))
	{
		const FVector Direction = WindDirection.GetSafeNormal();
		Instance->SetVectorParameterValue(AshfallDayCycle::WindName, FLinearColor(float(Direction.X), float(Direction.Y), float(Direction.Z), WindStrength));
	}
	LastCloudCoverage = -1.f;
	LastStormFront = -1.f;
	WriteWeatherParameters();
}

void AAshfallDayCycle::WriteWeatherParameters()
{
	float Coverage = 0.34f;
	float StormFront = 0.f;
	ComputeEffectiveCloudParams(
		FAshfallWeatherConditions::Visibility(),
		FAshfallWeatherConditions::DustEmission(),
		FAshfallWeatherConditions::CloudCoverageOverride(),
		FAshfallWeatherConditions::RainStrength(),
		Coverage,
		StormFront);

	if (Clouds)
	{
		bool bSkyEnabled = true;
		if (const UAshfallEffectsSubsystem* Fx = UAshfallEffectsSubsystem::Get(this))
		{
			bSkyEnabled = Fx->IsSkyEnabled();
		}
		const bool bShouldShowClouds = bSkyEnabled && !(FAshfallWeatherConditions::HasCloudCoverageOverride() && Coverage <= 0.005f);
		if (Clouds->IsVisible() != bShouldShowClouds)
		{
			Clouds->SetVisibility(bShouldShowClouds);
		}
	}

	UMaterialParameterCollectionInstance* Instance = ResolveParameterCollectionInstance();
	if (!Instance || !LoadedCollection)
	{
		return;
	}
	if (FMath::IsNearlyEqual(Coverage, LastCloudCoverage, 1e-3f) && FMath::IsNearlyEqual(StormFront, LastStormFront, 1e-3f))
	{
		return;
	}
	LastCloudCoverage = Coverage;
	LastStormFront = StormFront;
	if (LoadedCollection->GetScalarParameterByName(AshfallDayCycle::CloudCoverageName))
	{
		Instance->SetScalarParameterValue(AshfallDayCycle::CloudCoverageName, Coverage);
	}
	if (LoadedCollection->GetScalarParameterByName(AshfallDayCycle::StormFrontName))
	{
		Instance->SetScalarParameterValue(AshfallDayCycle::StormFrontName, StormFront);
	}
}
