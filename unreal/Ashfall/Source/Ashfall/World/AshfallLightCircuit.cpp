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

float FAshfallLightCircuitMath::EffectiveMaxDrawDistance(float AuthoredMaxDrawDistanceCm, float DefaultMaxDrawDistanceCm)
{
	if (AuthoredMaxDrawDistanceCm > 0.f)
	{
		return AuthoredMaxDrawDistanceCm;
	}
	return FMath::Max(0.f, DefaultMaxDrawDistanceCm);
}

float FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(
	float BaseMaxDrawDistanceCm,
	float Strength,
	float MinStrength,
	float DaytimeMinDrawDistanceCm,
	float DaytimeScale)
{
	if (BaseMaxDrawDistanceCm <= 0.f)
	{
		return 0.f;
	}
	const float ClampedMin = FMath::Clamp(MinStrength, 0.f, 1.f);
	const float FullAtStrength = FMath::Max(0.5f, ClampedMin + 0.05f);
	const float Alpha = FMath::Clamp((Strength - ClampedMin) / FMath::Max(FullAtStrength - ClampedMin, KINDA_SMALL_NUMBER), 0.f, 1.f);
	const float ScaledDay = BaseMaxDrawDistanceCm * FMath::Clamp(DaytimeScale, 0.f, 1.f);
	const float DayDistance = FMath::Min(BaseMaxDrawDistanceCm, FMath::Max(FMath::Max(0.f, DaytimeMinDrawDistanceCm), ScaledDay));
	return FMath::Lerp(DayDistance, BaseMaxDrawDistanceCm, Alpha);
}

float FAshfallLightCircuitMath::DistanceFadeFactor(float DistanceCm, float MaxDrawDistanceCm, float FadeRangeCm)
{
	if (MaxDrawDistanceCm <= 0.f)
	{
		return 1.f;
	}
	if (DistanceCm >= MaxDrawDistanceCm)
	{
		return 0.f;
	}
	if (FadeRangeCm <= 0.f || DistanceCm <= MaxDrawDistanceCm - FadeRangeCm)
	{
		return 1.f;
	}
	return FMath::Clamp((MaxDrawDistanceCm - DistanceCm) / FadeRangeCm, 0.f, 1.f);
}

bool FAshfallLightCircuitMath::ShouldRenderLightAtDistance(bool bVisible, float DistanceCm, float MaxDrawDistanceCm)
{
	return bVisible && (MaxDrawDistanceCm <= 0.f || DistanceCm < MaxDrawDistanceCm);
}

float FAshfallLightCircuitMath::ClampAttenuationRadius(float RadiusCm, float MaxAllowedRadiusCm)
{
	const float NonNegative = FMath::Max(0.f, RadiusCm);
	if (MaxAllowedRadiusCm <= 0.f)
	{
		return NonNegative;
	}
	return FMath::Min(NonNegative, MaxAllowedRadiusCm);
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
			Lamp.AuthoredMaxDrawDistance = Light->MaxDrawDistance;
			Lamp.AuthoredFadeRange = Light->MaxDistanceFadeRange;
			Lamp.BaseMaxDrawDistance = FAshfallLightCircuitMath::EffectiveMaxDrawDistance(Light->MaxDrawDistance, DefaultMaxDrawDistanceCm);
			Lamp.bVisible = Light->IsVisible();
			Lamp.bCastShadows = Light->CastShadows;
			Lamp.bNightOnly = bNightOnly;

			if (Light->MaxDrawDistance <= 0.f && Lamp.BaseMaxDrawDistance > 0.f)
			{
				Light->SetMaxDrawDistance(Lamp.BaseMaxDrawDistance);
			}
			if (Light->MaxDistanceFadeRange <= 0.f && DefaultFadeRangeCm > 0.f && Lamp.BaseMaxDrawDistance > 0.f)
			{
				Light->SetMaxDistanceFadeRange(FMath::Min(DefaultFadeRangeCm, Lamp.BaseMaxDrawDistance * 0.5f));
			}
		}
	}
	bGathered = true;
	CurrentStrength = -1.f;
	UE_LOG(LogAshfallGame, Log, TEXT("Light circuit: %d lamps (%d draw-distance culled)."), Lamps.Num(), GetDrawDistanceCulledLightCount());
}

void UAshfallLightCircuitComponent::Apply(float LampStrength, bool bForce)
{
	const float Strength = FAshfallLightCircuitMath::CircuitStrength(MinStrength, LampStrength);
	const float Mult = FMath::Clamp(IntensityMultiplier, 0.f, 4.f);
	if (!bForce && FMath::Abs(Strength - CurrentStrength) < 1e-4f)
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
		const float Intensity = FAshfallLightCircuitMath::LampIntensity(Lamp.FullIntensity, Strength) * Mult;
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
		if (bScaleDrawDistanceByStrength && Lamp.BaseMaxDrawDistance > 0.f)
		{
			const float TargetDrawDistance = FAshfallLightCircuitMath::EffectiveDrawDistanceForStrength(
				Lamp.BaseMaxDrawDistance, Strength, MinStrength, DaytimeMinDrawDistanceCm, DaytimeDrawDistanceScale);
			if (FMath::Abs(Light->MaxDrawDistance - TargetDrawDistance) >= 1.f)
			{
				Light->SetMaxDrawDistance(TargetDrawDistance);
			}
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
			Light->SetMaxDrawDistance(Lamp.AuthoredMaxDrawDistance);
			Light->SetMaxDistanceFadeRange(Lamp.AuthoredFadeRange);
		}
	}
	CurrentStrength = -1.f;
}

int32 UAshfallLightCircuitComponent::GetDrawDistanceCulledLightCount() const
{
	int32 Count = 0;
	for (const FLamp& Lamp : Lamps)
	{
		if (Lamp.BaseMaxDrawDistance > 0.f)
		{
			++Count;
		}
	}
	return Count;
}
