#include "Look/AshfallSkyLumenLibrary.h"

#include "Components/BrushComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/Scene.h"
#include "Engine/SubsurfaceProfile.h"
#include "GameFramework/Volume.h"

#if WITH_EDITOR
#include "ActorFactories/ActorFactory.h"
#include "Builders/CubeBuilder.h"
#include "UObject/Package.h"
#endif

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSkyLumenLibrary)

void UAshfallSkyLumenLibrary::ConfigureInteriorPostProcess(
	APostProcessVolume* Volume,
	float Priority,
	float BlendRadiusCm,
	float MinBrightnessEv100,
	float MaxBrightnessEv100,
	float ExposureBias,
	float BloomIntensity,
	float BloomThreshold,
	float SkylightLeaking)
{
	if (!Volume)
	{
		return;
	}

	Volume->bUnbound = false;
	Volume->bEnabled = true;
	Volume->Priority = Priority;
	Volume->BlendRadius = FMath::Max(0.f, BlendRadiusCm);
	Volume->BlendWeight = 1.f;

	FPostProcessSettings& S = Volume->Settings;
	S.bOverride_AutoExposureMethod = true;
	S.AutoExposureMethod = EAutoExposureMethod::AEM_Histogram;

	S.bOverride_AutoExposureMinBrightness = true;
	S.AutoExposureMinBrightness = MinBrightnessEv100;

	S.bOverride_AutoExposureMaxBrightness = true;
	S.AutoExposureMaxBrightness = FMath::Max(MinBrightnessEv100, MaxBrightnessEv100);

	S.bOverride_AutoExposureSpeedUp = true;
	S.AutoExposureSpeedUp = 15.0f;

	S.bOverride_AutoExposureSpeedDown = true;
	S.AutoExposureSpeedDown = 12.0f;

	S.bOverride_AutoExposureBias = true;
	S.AutoExposureBias = ExposureBias;

	S.bOverride_BloomIntensity = true;
	S.BloomIntensity = FMath::Clamp(BloomIntensity, 0.f, 8.f);

	S.bOverride_BloomThreshold = true;
	S.BloomThreshold = BloomThreshold;

	S.bOverride_LumenSkylightLeaking = true;
	S.LumenSkylightLeaking = FMath::Clamp(SkylightLeaking, 0.f, 1.f);

	S.bOverride_LumenSkylightLeakingTint = true;
	S.LumenSkylightLeakingTint = FLinearColor(1.0f, 0.94f, 0.86f, 1.f);
}

bool UAshfallSkyLumenLibrary::VolumeEncompassesPoint(const AVolume* Volume, FVector Point)
{
	if (!Volume)
	{
		return false;
	}
	return Volume->EncompassesPoint(Point, 0.f, nullptr);
}

#if WITH_EDITOR
bool UAshfallSkyLumenLibrary::EnsureBoxVolumeBrush(AVolume* Volume, float HalfX, float HalfY, float HalfZ)
{
	if (!Volume || HalfX <= 0.f || HalfY <= 0.f || HalfZ <= 0.f)
	{
		return false;
	}
	UCubeBuilder* Builder = NewObject<UCubeBuilder>(GetTransientPackage(), UCubeBuilder::StaticClass());
	if (!Builder)
	{
		return false;
	}
	Builder->X = HalfX * 2.f;
	Builder->Y = HalfY * 2.f;
	Builder->Z = HalfZ * 2.f;
	Volume->SetActorScale3D(FVector::OneVector);
	UActorFactory::CreateBrushForVolumeActor(Volume, Builder);
	Volume->PostEditChange();
	return Volume->Brush != nullptr && Volume->GetBrushComponent() != nullptr;
}

bool UAshfallSkyLumenLibrary::ConfigureSkinSubsurfaceProfile(USubsurfaceProfile* Profile)
{
	if (!Profile)
	{
		return false;
	}
	Profile->PreEditChange(nullptr);
	FSubsurfaceProfileStruct& S = Profile->Settings;
	S.SurfaceAlbedo = FLinearColor(0.88f, 0.42f, 0.30f, 1.f);
	S.MeanFreePathColor = FLinearColor(1.0f, 0.28f, 0.16f, 1.f);
	S.MeanFreePathDistance = 1.6f;
	S.WorldUnitScale = 0.12f;
	S.ScatterRadius = 1.1f;
	S.SubsurfaceColor = FLinearColor(0.55f, 0.42f, 0.30f, 1.f);
	S.FalloffColor = FLinearColor(1.0f, 0.36f, 0.24f, 1.f);
	S.BoundaryColorBleed = FLinearColor(0.95f, 0.72f, 0.62f, 1.f);
	S.Implementation = ESubsurfaceImplementationTechniqueHint::SIH_AFIS;
	S.Roughness0 = 0.68f;
	S.Roughness1 = 1.25f;
	S.LobeMix = 0.82f;
	S.IOR = 1.44f;
	S.NormalScale = 0.08f;
	S.ExtinctionScale = 1.0f;
	S.ScatteringDistribution = 0.93f;
	Profile->PostEditChange();
	Profile->MarkPackageDirty();
	return true;
}
#endif
