// Automation tests for Section 3.2: native VolumetricCloud + SkyAtmosphere tuning, SM_SkyDome retirement,
// effects.sky QA snapshot parity, and per-interior PostProcessVolume configuration.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Dom/JsonObject.h"
#include "Effects/AshfallEffectsSubsystem.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SubsurfaceProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Look/AshfallSkyLumenLibrary.h"
#include "Tests/AutomationCommon.h"
#include "TimerManager.h"
#include "UI/AshfallUiSubsystem.h"
#include "UObject/Package.h"
#include "World/AshfallDayCycle.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallSkyAtmosphereAndCloudTuningTest,
	"Ashfall.DayNight.SkyAtmosphereAndCloudTuning",
	AshfallTests::Flags)
bool FAshfallSkyAtmosphereAndCloudTuningTest::RunTest(const FString&)
{
	const FLinearColor NightTint(0.72f, 0.82f, 1.15f, 1.f);
	float NoonMie = 0.f, SunsetMie = 0.f, NightMie = 0.f;
	FLinearColor NoonLum, SunsetLum, NightLum;

	AAshfallDayCycle::ComputeAtmosphereTuning(1.f, -38.f, 0.95f, 1.6f, 0.005f, NightTint, NoonMie, NoonLum);
	AAshfallDayCycle::ComputeAtmosphereTuning(1.f, -8.f, 0.98f, 1.6f, 0.005f, NightTint, SunsetMie, SunsetLum);
	AAshfallDayCycle::ComputeAtmosphereTuning(0.f, -20.f, 1.0f, 1.6f, 0.005f, NightTint, NightMie, NightLum);

	TestTrue(TEXT("sunset Mie scattering > noon Mie scattering"), SunsetMie > NoonMie);
	TestTrue(TEXT("noon Mie scattering > night Mie scattering"), NoonMie > NightMie);
	TestTrue(TEXT("noon sky luminance stays neutral white-scaled"), FMath::IsNearlyEqual(NoonLum.R, NoonLum.B, 1e-3f));
	TestTrue(TEXT("night sky luminance shifts toward cool night tint"), NightLum.B > NightLum.R);

	const float NoonRayleigh = AAshfallDayCycle::ComputeRayleighScale(1.f, -38.f);
	const float SunsetRayleigh = AAshfallDayCycle::ComputeRayleighScale(1.f, -8.f);
	const float NightRayleigh = AAshfallDayCycle::ComputeRayleighScale(0.f, -20.f);
	TestTrue(TEXT("noon Rayleigh stays near physical 0.0331"), NoonRayleigh >= 0.025f && NoonRayleigh <= 0.05f);
	TestTrue(TEXT("sunset Rayleigh > noon Rayleigh > night Rayleigh"), SunsetRayleigh > NoonRayleigh && NoonRayleigh > NightRayleigh);

	float CalmCov = 0.f, CalmStorm = 0.f;
	float PeakCov = 0.f, PeakStorm = 0.f;
	AAshfallDayCycle::ComputeWeatherCloudParams(1.0f, 1.0f, CalmCov, CalmStorm);
	AAshfallDayCycle::ComputeWeatherCloudParams(0.45f, 2.0f, PeakCov, PeakStorm);

	TestEqual(TEXT("calm storm front is 0"), CalmStorm, 0.f, 1e-4f);
	TestTrue(TEXT("calm wispy cloud coverage in [0.2, 0.35]"), CalmCov >= 0.20f && CalmCov <= 0.35f);
	TestTrue(TEXT("front peak drives storm parameter near 1"), PeakStorm > 0.9f);
	TestTrue(TEXT("front peak boosts cloud coverage over calm"), PeakCov > CalmCov + 0.4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallEffectsNativeSkyTest,
	"Ashfall.Effects.NativeSkyAndRetiredSkyDome",
	AshfallTests::Flags)
bool FAshfallEffectsNativeSkyTest::RunTest(const FString&)
{
	FTestWorldWrapper Wrapper;
	if (!TestTrue(TEXT("CreateTestWorld"), Wrapper.CreateTestWorld(EWorldType::Game)))
	{
		return false;
	}
	UWorld* World = Wrapper.GetTestWorld();
	if (!TestNotNull(TEXT("TestWorld"), World))
	{
		return false;
	}
	if (!TestTrue(TEXT("BeginPlayInTestWorld"), Wrapper.BeginPlayInTestWorld()))
	{
		return false;
	}
	if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
	{
		World->GetTimerManager().ClearAllTimersForObject(Ui);
	}

	UAshfallEffectsSubsystem* Effects = UAshfallEffectsSubsystem::Get(World);
	if (!TestNotNull(TEXT("EffectsSubsystem"), Effects))
	{
		return false;
	}

	// No SM_SkyDome / FX_SkyLayers component should ever be spawned.
	bool bFoundLegacyDome = false;
	for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
	{
		if (It->GetWorld() == World && It->GetName().Contains(TEXT("FX_SkyLayers")))
		{
			bFoundLegacyDome = true;
			break;
		}
	}
	TestFalse(TEXT("legacy 8km SM_SkyDome retired"), bFoundLegacyDome);

	// Check CDO defaults on AAshfallDayCycle directly.
	const AAshfallDayCycle* CDO = GetDefault<AAshfallDayCycle>();
	TestTrue(TEXT("CloudMaterial defaults to M_AshfallVolumetricCloud"), CDO->CloudMaterial.ToSoftObjectPath().ToString().Contains(TEXT("M_AshfallVolumetricCloud")));
	TestNotNull(TEXT("CDO Clouds component"), CDO->Clouds.Get());
	TestEqual(TEXT("Clouds LayerBottomAltitude"), CDO->Clouds->LayerBottomAltitude, 4.2f, 1e-3f);
	TestEqual(TEXT("Clouds LayerHeight"), CDO->Clouds->LayerHeight, 4.0f, 1e-3f);
	TestTrue(TEXT("Moon atmosphere sun light enabled"), static_cast<bool>(CDO->Moon->bAtmosphereSunLight));
	TestTrue(TEXT("HeightFog 2km cutoff"), CDO->HeightFog->FogCutoffDistance >= 200000.f);
	TestTrue(TEXT("Filmic slope override active"), static_cast<bool>(CDO->Exposure->Settings.bOverride_FilmSlope));
	TestEqual(TEXT("Filmic slope"), CDO->Exposure->Settings.FilmSlope, 0.88f, 1e-3f);
	TestEqual(TEXT("Filmic vignette"), CDO->Exposure->Settings.VignetteIntensity, 0.22f, 1e-3f);

	// Reuse the world's AAshfallDayCycle if the test map already has one, else spawn a fresh one.
	AAshfallDayCycle* DayCycle = nullptr;
	if (TActorIterator<AAshfallDayCycle> It(World); It)
	{
		DayCycle = *It;
	}
	if (!DayCycle)
	{
		DayCycle = World->SpawnActor<AAshfallDayCycle>(AAshfallDayCycle::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	}
	if (!TestNotNull(TEXT("AAshfallDayCycle present"), DayCycle))
	{
		return false;
	}

	Effects->SetSkyEnabled(true);
	TestTrue(TEXT("native sky active when AAshfallDayCycle Clouds visible"), Effects->IsNativeSkyActive());

	TSharedRef<FJsonObject> SnapshotOn = MakeShared<FJsonObject>();
	Effects->AppendQaSnapshot(SnapshotOn);
	const TSharedPtr<FJsonObject>* EffectsObjOn = nullptr;
	if (TestTrue(TEXT("snapshot has effects"), SnapshotOn->TryGetObjectField(TEXT("effects"), EffectsObjOn)))
	{
		bool bSky = false;
		TestTrue(TEXT("snapshot effects.sky field exists"), (*EffectsObjOn)->TryGetBoolField(TEXT("sky"), bSky));
		TestTrue(TEXT("snapshot effects.sky is true with native VolumetricCloud"), bSky);
	}

	Effects->SetSkyEnabled(false);
	TestFalse(TEXT("SetSkyEnabled(false) hides native VolumetricCloud"), Effects->IsNativeSkyActive());
	TSharedRef<FJsonObject> SnapshotOff = MakeShared<FJsonObject>();
	Effects->AppendQaSnapshot(SnapshotOff);
	const TSharedPtr<FJsonObject>* EffectsObjOff = nullptr;
	if (TestTrue(TEXT("snapshot off has effects"), SnapshotOff->TryGetObjectField(TEXT("effects"), EffectsObjOff)))
	{
		bool bSkyOff = true;
		(*EffectsObjOff)->TryGetBoolField(TEXT("sky"), bSkyOff);
		TestFalse(TEXT("snapshot effects.sky false when disabled"), bSkyOff);
	}

	Effects->SetSkyEnabled(true);
	TestTrue(TEXT("SetSkyEnabled(true) restores native VolumetricCloud"), Effects->IsNativeSkyActive());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallInteriorPostProcessTest,
	"Ashfall.Look.InteriorPostProcessConfiguration",
	AshfallTests::Flags)
bool FAshfallInteriorPostProcessTest::RunTest(const FString&)
{
	APostProcessVolume* Volume = NewObject<APostProcessVolume>(GetTransientPackage());
	if (!TestNotNull(TEXT("PostProcessVolume created"), Volume))
	{
		return false;
	}

	UAshfallSkyLumenLibrary::ConfigureInteriorPostProcess(Volume, 5.f, 50.f, 0.15f, 2.0f, -0.05f, 0.28f, 1.20f, 0.02f);

	TestFalse(TEXT("interior volume is bounded"), static_cast<bool>(Volume->bUnbound));
	TestTrue(TEXT("interior volume is enabled"), static_cast<bool>(Volume->bEnabled));
	TestEqual(TEXT("priority"), Volume->Priority, 5.f, 1e-4f);
	TestEqual(TEXT("tight doorway blend radius"), Volume->BlendRadius, 50.f, 1e-4f);
	TestTrue(TEXT("overrides auto-exposure method"), static_cast<bool>(Volume->Settings.bOverride_AutoExposureMethod));
	TestEqual(TEXT("histogram auto-exposure"), Volume->Settings.AutoExposureMethod, EAutoExposureMethod::AEM_Histogram);
	TestTrue(TEXT("overrides min brightness"), static_cast<bool>(Volume->Settings.bOverride_AutoExposureMinBrightness));
	TestTrue(TEXT("overrides max brightness"), static_cast<bool>(Volume->Settings.bOverride_AutoExposureMaxBrightness));
	TestEqual(TEXT("min brightness EV100"), Volume->Settings.AutoExposureMinBrightness, 0.15f, 1e-4f);
	TestEqual(TEXT("max brightness EV100"), Volume->Settings.AutoExposureMaxBrightness, 2.0f, 1e-4f);
	TestEqual(TEXT("exposure bias"), Volume->Settings.AutoExposureBias, -0.05f, 1e-4f);
	TestTrue(TEXT("fast exit adaptation speed up >= 15"), Volume->Settings.AutoExposureSpeedUp >= 15.f);
	TestTrue(TEXT("fast exit adaptation speed down >= 12"), Volume->Settings.AutoExposureSpeedDown >= 12.f);
	TestTrue(TEXT("overrides bloom intensity"), static_cast<bool>(Volume->Settings.bOverride_BloomIntensity));
	TestEqual(TEXT("bloom intensity"), Volume->Settings.BloomIntensity, 0.28f, 1e-4f);
	TestEqual(TEXT("bloom threshold"), Volume->Settings.BloomThreshold, 1.20f, 1e-4f);
	TestEqual(TEXT("subtle lumen skylight leaking"), Volume->Settings.LumenSkylightLeaking, 0.02f, 1e-4f);

#if WITH_EDITOR
	USubsurfaceProfile* SkinProfile = NewObject<USubsurfaceProfile>(GetTransientPackage());
	if (TestNotNull(TEXT("SubsurfaceProfile created"), SkinProfile))
	{
		TestTrue(TEXT("ConfigureSkinSubsurfaceProfile succeeds"), UAshfallSkyLumenLibrary::ConfigureSkinSubsurfaceProfile(SkinProfile));
		TestEqual(TEXT("Skin AFIS implementation"), SkinProfile->Settings.Implementation, ESubsurfaceImplementationTechniqueHint::SIH_AFIS);
		TestEqual(TEXT("Skin epidermis IOR"), SkinProfile->Settings.IOR, 1.44f, 1e-3f);
		TestEqual(TEXT("Skin primary roughness"), SkinProfile->Settings.Roughness0, 0.68f, 1e-3f);
		TestEqual(TEXT("Skin mean free path distance"), SkinProfile->Settings.MeanFreePathDistance, 1.6f, 1e-3f);
	}
#endif
	return true;
}

#endif
