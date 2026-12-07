// Wave 4 Point 4 light draw-distance and circuit culling tests (Ashfall.Perf.*).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "World/AshfallLightCircuit.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallPerfDrawDistanceMath, "Ashfall.Perf.LightDrawDistanceAndFadeMath", AshfallTests::Flags)
bool FAshfallPerfDrawDistanceMath::RunTest(const FString& Parameters)
{
	// Preserves tighter authored draw distance (e.g., 2400 cm interior) over circuit fallback (8500 cm).
	TestEqual(TEXT("authored interior preserved"), FAshfallLightCircuitMath::EffectiveMaxDrawDistance(2400.f, 8500.f), 2400.f, 1e-4f);
	TestEqual(TEXT("authored street preserved"), FAshfallLightCircuitMath::EffectiveMaxDrawDistance(5500.f, 8500.f), 5500.f, 1e-4f);
	TestEqual(TEXT("unset draw distance gets default"), FAshfallLightCircuitMath::EffectiveMaxDrawDistance(0.f, 8500.f), 8500.f, 1e-4f);

	// Distance fade [0, 1] across MaxDrawDistance - FadeRange .. MaxDrawDistance.
	TestEqual(TEXT("inside fade start"), FAshfallLightCircuitMath::DistanceFadeFactor(4000.f, 5500.f, 1200.f), 1.f, 1e-5f);
	TestEqual(TEXT("at fade start"), FAshfallLightCircuitMath::DistanceFadeFactor(4300.f, 5500.f, 1200.f), 1.f, 1e-5f);
	TestEqual(TEXT("midpoint fade"), FAshfallLightCircuitMath::DistanceFadeFactor(4900.f, 5500.f, 1200.f), 0.5f, 1e-5f);
	TestEqual(TEXT("at max draw distance"), FAshfallLightCircuitMath::DistanceFadeFactor(5500.f, 5500.f, 1200.f), 0.f, 1e-5f);
	TestEqual(TEXT("beyond max draw distance"), FAshfallLightCircuitMath::DistanceFadeFactor(9000.f, 5500.f, 1200.f), 0.f, 1e-5f);
	TestEqual(TEXT("unlimited never fades"), FAshfallLightCircuitMath::DistanceFadeFactor(25000.f, 0.f, 1200.f), 1.f, 1e-5f);

	// Daytime practical tightening & dusk/night restoration.
	TestEqual(TEXT("street lamp tightened at day"), FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(5500.f, 0.04f, 0.04f, 1800.f, 0.40f), 2200.f, 1e-3f);
	TestEqual(TEXT("interior clamped at min daytime"), FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(2400.f, 0.04f, 0.04f, 1800.f, 0.40f), 1800.f, 1e-3f);
	TestEqual(TEXT("full draw distance restored at night"), FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(5500.f, 1.f, 0.04f, 1800.f, 0.40f), 5500.f, 1e-3f);
	TestEqual(TEXT("full draw distance already at dusk"), FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(8500.f, 0.5f, 0.04f, 1800.f, 0.40f), 8500.f, 1e-3f);

	// Visibility + distance culling and attenuation clamping.
	TestTrue(TEXT("visible inside draw range"), FAshfallLightCircuitMath::ShouldRenderLightAtDistance(true, 2399.f, 2400.f));
	TestFalse(TEXT("culled at draw range"), FAshfallLightCircuitMath::ShouldRenderLightAtDistance(true, 2400.f, 2400.f));
	TestFalse(TEXT("hidden never renders"), FAshfallLightCircuitMath::ShouldRenderLightAtDistance(false, 100.f, 2400.f));
	TestEqual(TEXT("attenuation clamped"), FAshfallLightCircuitMath::ClampAttenuationRadius(3400.f, 2200.f), 2200.f, 1e-4f);
	TestEqual(TEXT("attenuation within cap"), FAshfallLightCircuitMath::ClampAttenuationRadius(750.f, 2200.f), 750.f, 1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallPerfCircuitComponentWorldTest, "Ashfall.Perf.LightCircuitPreservesAndScalesDrawDistances", AshfallTests::Flags)
bool FAshfallPerfCircuitComponentWorldTest::RunTest(const FString& Parameters)
{
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("created transient world"), World))
	{
		return false;
	}

	FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
	WorldCtx.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());

	bool bAllOk = true;

	AActor* StreetActor = World->SpawnActor<AActor>();
	AActor* AvenueActor = World->SpawnActor<AActor>();
	AActor* UnculledActor = World->SpawnActor<AActor>();
	AActor* CircuitHost = World->SpawnActor<AActor>();

	if (TestNotNull(TEXT("actors spawned"), StreetActor) && AvenueActor && UnculledActor && CircuitHost)
	{
		StreetActor->Tags.Add(UAshfallLightCircuitComponent::PracticalTag);
		UPointLightComponent* StreetLight = NewObject<UPointLightComponent>(StreetActor);
		StreetLight->SetIntensity(12.f);
		StreetLight->SetCastShadows(false);
		StreetLight->SetMaxDrawDistance(5500.f);
		StreetLight->SetMaxDistanceFadeRange(1200.f);
		StreetLight->RegisterComponent();

		AvenueActor->Tags.Add(UAshfallLightCircuitComponent::NightOnlyTag);
		USpotLightComponent* AvenueLight = NewObject<USpotLightComponent>(AvenueActor);
		AvenueLight->SetIntensity(40.f);
		AvenueLight->SetCastShadows(true);
		AvenueLight->SetMaxDrawDistance(8500.f);
		AvenueLight->SetMaxDistanceFadeRange(1500.f);
		AvenueLight->RegisterComponent();

		UnculledActor->Tags.Add(UAshfallLightCircuitComponent::NightOnlyTag);
		UPointLightComponent* UnculledLight = NewObject<UPointLightComponent>(UnculledActor);
		UnculledLight->SetIntensity(8.f);
		UnculledLight->SetCastShadows(false);
		UnculledLight->SetMaxDrawDistance(0.f);
		UnculledLight->SetMaxDistanceFadeRange(0.f);
		UnculledLight->RegisterComponent();

		UAshfallLightCircuitComponent* Circuit = NewObject<UAshfallLightCircuitComponent>(CircuitHost);
		Circuit->RegisterComponent();
		Circuit->GatherLights();

		bAllOk &= TestEqual(TEXT("gathered 3 lights"), Circuit->GetLightCount(), 3);
		bAllOk &= TestEqual(TEXT("all 3 draw-distance culled"), Circuit->GetDrawDistanceCulledLightCount(), 3);
		bAllOk &= TestEqual(TEXT("unset light got fallback draw distance"), UnculledLight->MaxDrawDistance, Circuit->DefaultMaxDrawDistanceCm, 1.f);
		bAllOk &= TestEqual(TEXT("unset light got fallback fade range"), UnculledLight->MaxDistanceFadeRange, Circuit->DefaultFadeRangeCm, 1.f);
		bAllOk &= TestEqual(TEXT("authored street light kept 5500 cm"), StreetLight->MaxDrawDistance, 5500.f, 1.f);

		// Daytime apply (LampStrength = 0 -> Strength = 0.04)
		Circuit->Apply(0.f);
		bAllOk &= TestEqual(TEXT("only practical light active at day"), Circuit->GetActiveLightCount(), 1);
		bAllOk &= TestEqual(TEXT("zero shadow lights active at day"), Circuit->GetActiveShadowLightCount(), 0);
		bAllOk &= TestTrue(TEXT("practical light visible at day"), StreetLight->IsVisible());
		bAllOk &= TestFalse(TEXT("nightOnly avenue light hidden at day"), AvenueLight->IsVisible());
		bAllOk &= TestEqual(TEXT("practical street draw distance tightened at day"), StreetLight->MaxDrawDistance, 2200.f, 1.f);

		// Nighttime apply (LampStrength = 1 -> Strength = 1.0)
		Circuit->Apply(1.f);
		bAllOk &= TestEqual(TEXT("all 3 lights active at night"), Circuit->GetActiveLightCount(), 3);
		bAllOk &= TestEqual(TEXT("1 shadow light active at night"), Circuit->GetActiveShadowLightCount(), 1);
		bAllOk &= TestTrue(TEXT("avenue light visible at night"), AvenueLight->IsVisible());
		bAllOk &= TestEqual(TEXT("street light full 5500 cm restored at night"), StreetLight->MaxDrawDistance, 5500.f, 1.f);
		bAllOk &= TestEqual(TEXT("avenue light full 8500 cm restored at night"), AvenueLight->MaxDrawDistance, 8500.f, 1.f);

		// RestoreLights puts authored values back (including 0 on originally unculled light)
		Circuit->RestoreLights();
		bAllOk &= TestEqual(TEXT("authored street draw distance restored"), StreetLight->MaxDrawDistance, 5500.f, 1.f);
		bAllOk &= TestEqual(TEXT("originally unculled light restored to 0"), UnculledLight->MaxDrawDistance, 0.f, 1e-4f);
	}
	else
	{
		bAllOk = false;
	}

	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return bAllOk;
}

#endif
