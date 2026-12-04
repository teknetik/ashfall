#include "World/AshfallDayCycle.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/World.h"
#include "Game/AshfallGameLog.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "World/AshfallLightCircuit.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDayCycle)

namespace AshfallDayCycle
{
	static const FName LampStrengthName(TEXT("LampStrength"));
	static const FName NightAmountName(TEXT("NightAmount"));
	static const FName TimeOfDayName(TEXT("TimeOfDay01"));
	static const FName WindName(TEXT("Wind"));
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

	SkyAtmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("SkyAtmosphere"));
	SkyAtmosphere->SetupAttachment(Root);

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(Root);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;
	SkyLight->SourceType = SLS_CapturedScene;

	HeightFog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("HeightFog"));
	HeightFog->SetupAttachment(Root);

	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(Root);

	Exposure = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Exposure"));
	Exposure->SetupAttachment(Root);
	Exposure->bUnbound = true;

	LightCircuit = CreateDefaultSubobject<UAshfallLightCircuitComponent>(TEXT("LightCircuit"));

	ParameterCollection = TSoftObjectPtr<UMaterialParameterCollection>(FSoftObjectPath(TEXT("/Game/Ashfall/Materials/MPC_Ward.MPC_Ward")));
	CloudMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")));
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

	if (!CloudMaterial.IsNull())
	{
		if (UMaterialInterface* Material = CloudMaterial.LoadSynchronous())
		{
			Clouds->SetMaterial(Material);
		}
	}
	HeightFog->SetFogDensity(FogDensity);
	ApplyNow();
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
}

void AAshfallDayCycle::ApplyNow()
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
}

void AAshfallDayCycle::ApplyFrame(const FAshfallDayNightFrame& Frame, float Hour)
{
	const FRotator KeyRotation = FAshfallUnityEuler::KeyLightRotation(Frame.KeyRotation);
	const float SunWeight = FMath::Clamp(Frame.SunVisibility, 0.f, 1.f);

	Sun->SetWorldRotation(KeyRotation);
	Sun->SetLightColor(Frame.KeyColor, /*bSRGB*/ true);
	Sun->SetIntensity(Frame.KeyIntensity * SunWeight * SunLuxPerUnityUnit);

	Moon->SetWorldRotation(KeyRotation);
	Moon->SetLightColor(Frame.KeyColor, /*bSRGB*/ true);
	Moon->SetIntensity(Frame.KeyIntensity * (1.f - SunWeight) * MoonLuxPerUnityUnit);

	const float Ambient = Frame.AmbientSky.GetLuminance() / FMath::Max(PeakAmbientLuminance, KINDA_SMALL_NUMBER);
	SkyLight->SetIntensity(FMath::Max(SkyLightMinIntensity, Ambient * SkyLightPeakIntensity));
	SkyLight->SetLowerHemisphereColor(Frame.AmbientGround);

	SkyAtmosphere->SetSkyLuminanceFactor(FLinearColor::White * (Frame.SkyExposure * SkyLuminanceScale));

	HeightFog->SetFogInscatteringColor(Frame.FogColor * FogColorScale);

	Exposure->Settings.bOverride_AutoExposureBias = ExposureBiasScale != 0.f;
	Exposure->Settings.AutoExposureBias = Frame.PostExposure * ExposureBiasScale;

	LightCircuit->Apply(Frame.LampStrength);
	WriteParameters(Frame, Hour);
}

void AAshfallDayCycle::WriteParameters(const FAshfallDayNightFrame& Frame, float Hour)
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
		return;
	}
	UMaterialParameterCollectionInstance* Instance = World->GetParameterCollectionInstance(LoadedCollection);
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
}
