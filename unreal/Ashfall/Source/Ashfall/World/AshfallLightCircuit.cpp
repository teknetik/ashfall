#include "World/AshfallLightCircuit.h"

#include "Components/LightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/AshfallGameLog.h"
#include "GameFramework/Actor.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallLightCircuit)

const FName UAshfallLightCircuitComponent::PracticalTag(TEXT("circuit.practical"));
const FName UAshfallLightCircuitComponent::NightOnlyTag(TEXT("circuit.nightOnly"));

float FAshfallLightCircuitMath::CircuitStrength(float MinStrength, float LampStrength)
{
	const float T = FMath::Clamp(FMath::IsFinite(LampStrength) ? LampStrength : 1.f, 0.f, 1.f);
	return FMath::Lerp(FMath::Clamp(MinStrength, 0.f, 1.f), 1.f, T);
}

float FAshfallLightCircuitMath::LampIntensity(float FullIntensity, float Strength)
{
	return FMath::Max(0.f, FullIntensity) * FMath::Clamp(Strength, 0.f, 1.f);
}

bool FAshfallLightCircuitMath::IsLampVisible(bool bAuthoredVisible, float Intensity, float Strength, bool bNightOnly, float NightOnlyThreshold)
{
	return bAuthoredVisible && Intensity > 0.f && (!bNightOnly || Strength >= NightOnlyThreshold);
}

bool FAshfallLightCircuitMath::CastsShadows(bool bAuthoredShadows, float Strength, float ShadowThreshold)
{
	return bAuthoredShadows && Strength >= ShadowThreshold;
}

UAshfallLightCircuitComponent::UAshfallLightCircuitComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UAshfallLightCircuitComponent::BeginPlay()
{
	Super::BeginPlay();
	GatherLights();
}

void UAshfallLightCircuitComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	RestoreLights();
	Super::EndPlay(EndPlayReason);
}

void UAshfallLightCircuitComponent::GatherLights()
{
	if (bGathered)
	{
		RestoreLights();
	}
	Lamps.Reset();
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* Actor = *It;
		const bool bPractical = Actor->ActorHasTag(PracticalTag);
		const bool bNightOnly = Actor->ActorHasTag(NightOnlyTag);
		if (!bPractical && !bNightOnly)
		{
			continue;
		}
		TArray<ULightComponent*> Lights;
		Actor->GetComponents<ULightComponent>(Lights);
		for (ULightComponent* Light : Lights)
		{
			FLamp& Lamp = Lamps.AddDefaulted_GetRef();
			Lamp.Light = Light;
			Lamp.FullIntensity = Light->Intensity;
			Lamp.bVisible = Light->IsVisible();
			Lamp.bCastShadows = Light->CastShadows;
			Lamp.bNightOnly = bNightOnly;
		}
	}
	bGathered = true;
	CurrentStrength = -1.f;
	UE_LOG(LogAshfallGame, Log, TEXT("Light circuit: %d lamps."), Lamps.Num());
}

void UAshfallLightCircuitComponent::Apply(float LampStrength)
{
	const float Strength = FAshfallLightCircuitMath::CircuitStrength(MinStrength, LampStrength);
	if (FMath::Abs(Strength - CurrentStrength) < 1e-4f)
	{
		return;
	}
	CurrentStrength = Strength;
	ActiveLights = ActiveShadowLights = 0;
	for (const FLamp& Lamp : Lamps)
	{
		ULightComponent* Light = Lamp.Light.Get();
		if (!Light)
		{
			continue;
		}
		const float Intensity = FAshfallLightCircuitMath::LampIntensity(Lamp.FullIntensity, Strength);
		const bool bVisible = FAshfallLightCircuitMath::IsLampVisible(Lamp.bVisible, Intensity, Strength, Lamp.bNightOnly, NightOnlyThreshold);
		const bool bShadows = FAshfallLightCircuitMath::CastsShadows(Lamp.bCastShadows, Strength, ShadowStrengthThreshold);
		Light->SetIntensity(Intensity);
		if (Light->IsVisible() != bVisible)
		{
			Light->SetVisibility(bVisible);
		}
		if (bool(Light->CastShadows) != bShadows)
		{
			Light->SetCastShadows(bShadows);
		}
		if (bVisible)
		{
			++ActiveLights;
			ActiveShadowLights += bShadows ? 1 : 0;
		}
	}
}

void UAshfallLightCircuitComponent::RestoreLights()
{
	for (const FLamp& Lamp : Lamps)
	{
		if (ULightComponent* Light = Lamp.Light.Get())
		{
			Light->SetIntensity(Lamp.FullIntensity);
			Light->SetVisibility(Lamp.bVisible);
			Light->SetCastShadows(Lamp.bCastShadows);
		}
	}
	CurrentStrength = -1.f;
}
