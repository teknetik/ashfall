#include "Look/AshfallBenchLook.h"

#include "Assembly/AshfallAssemblyBench.h"
#include "Assembly/AshfallBenchSubsystem.h"
#include "Components/LightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "World/AshfallTimeSubsystem.h"

float FAshfallBenchLookMath::Step(float Weight, float Target, float DeltaSeconds, float FadeSeconds)
{
	if (FadeSeconds <= 0.f)
	{
		return Target;
	}
	const float Delta = DeltaSeconds / FadeSeconds;
	return Target > Weight ? FMath::Min(Target, Weight + Delta) : FMath::Max(Target, Weight - Delta);
}

float FAshfallBenchLookMath::Dimmed(float Base, float Dim, float Weight)
{
	return Base * FMath::Lerp(1.f, Dim, FMath::Clamp(Weight, 0.f, 1.f));
}

float FAshfallBenchLookMath::DayFillScale(float Hour)
{
	const float H = FMath::Fmod(FMath::Fmod(Hour, 24.f) + 24.f, 24.f);
	const float Day = FMath::SmoothStep(5.5f, 7.0f, H) * (1.f - FMath::SmoothStep(18.0f, 19.5f, H));
	return FMath::Lerp(0.10f, 1.0f, Day);
}

AAshfallBenchLook::AAshfallBenchLook()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAshfallBenchLook::Gather(AActor* Actor, TArray<FLamp>& Out)
{
	if (!Actor)
	{
		return;
	}
	TArray<ULightComponent*> Lights;
	Actor->GetComponents<ULightComponent>(Lights);
	for (ULightComponent* L : Lights)
	{
		FLamp Lamp;
		Lamp.Light = L;
		Lamp.Base = L->Intensity;
		Lamp.bVisible = L->IsVisible();
		Out.Add(Lamp);
	}
}

void AAshfallBenchLook::BeginPlay()
{
	Super::BeginPlay();
	Gather(WorkLamp, Work);
	for (AActor* A : GlowLamps) { Gather(A, Glow); }
	for (AActor* A : RoomLamps) { Gather(A, Room); }
	if (UWorld* World = GetWorld())
	{
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(TEXT("look2.fill")))) { Gather(*It, DaylightFills); }
		}
	}
	Weight = 0.f;
	Apply();
	UpdateDaylightFills();
}

void AAshfallBenchLook::EndPlay(const EEndPlayReason::Type Reason)
{
	Weight = 0.f;
	Apply();
	for (FLamp& L : Work)
	{
		if (ULightComponent* C = L.Light.Get()) { C->SetVisibility(L.bVisible); }
	}
	for (FLamp& L : DaylightFills)
	{
		if (ULightComponent* C = L.Light.Get()) { C->SetIntensity(L.Base); }
	}
	Super::EndPlay(Reason);
}

void AAshfallBenchLook::UpdateDaylightFills()
{
	if (DaylightFills.Num() == 0) { return; }
	const UWorld* World = GetWorld();
	const UAshfallTimeSubsystem* Time = World ? World->GetSubsystem<UAshfallTimeSubsystem>() : nullptr;
	const float Hour = Time ? Time->GetHour() : 12.f;
	const float Scale = FAshfallBenchLookMath::DayFillScale(Hour);
	if (FMath::IsNearlyEqual(Scale, LastDayFillScale, 1e-3f)) { return; }
	LastDayFillScale = Scale;
	for (FLamp& L : DaylightFills)
	{
		if (ULightComponent* C = L.Light.Get()) { C->SetIntensity(L.Base * Scale); }
	}
}

bool AAshfallBenchLook::InUse() const
{
	const UWorld* World = GetWorld();
	const UAshfallBenchSubsystem* Benches = World ? World->GetSubsystem<UAshfallBenchSubsystem>() : nullptr;
	const AAshfallAssemblyBench* Open = Benches ? Benches->OpenBench() : nullptr;
	return Open && FVector::Dist(Open->GetActorLocation(), GetActorLocation()) <= BenchRadius;
}

void AAshfallBenchLook::Apply()
{
	for (FLamp& L : Work)
	{
		if (ULightComponent* C = L.Light.Get())
		{
			C->SetIntensity(L.Base * Weight);
			C->SetVisibility(Weight > 0.001f);
		}
	}
	for (FLamp& L : Glow)
	{
		if (ULightComponent* C = L.Light.Get()) { C->SetIntensity(FAshfallBenchLookMath::Dimmed(L.Base, GlowDim, Weight)); }
	}
	for (FLamp& L : Room)
	{
		if (ULightComponent* C = L.Light.Get()) { C->SetIntensity(FAshfallBenchLookMath::Dimmed(L.Base, RoomDim, Weight)); }
	}
}

void AAshfallBenchLook::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateDaylightFills();
	const float Target = InUse() ? 1.f : 0.f;
	if (Target == Weight)
	{
		return;
	}
	Weight = FAshfallBenchLookMath::Step(Weight, Target, DeltaSeconds, FadeSeconds);
	Apply();
}
