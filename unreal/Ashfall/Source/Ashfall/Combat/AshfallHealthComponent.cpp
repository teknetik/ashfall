#include "Combat/AshfallHealthComponent.h"

#include "Core/AshfallUnitySpace.h"
#include "Combat/AshfallCombatData.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallHealthComponent)

UAshfallHealthComponent::UAshfallHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
}

TArray<TWeakObjectPtr<UAshfallHealthComponent>>& UAshfallHealthComponent::Registry()
{
	static TArray<TWeakObjectPtr<UAshfallHealthComponent>> List;
	return List;
}

float UAshfallHealthComponent::Now() const
{
	const UWorld* World = GetWorld();
	return World ? float(World->GetTimeSeconds()) : 0.f;
}

void UAshfallHealthComponent::BeginPlay()
{
	Super::BeginPlay();
	Registry().Add(this);
}

void UAshfallHealthComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Registry().RemoveAll([this](const TWeakObjectPtr<UAshfallHealthComponent>& W) { return !W.IsValid() || W.Get() == this; });
	Super::EndPlay(Reason);
}

void UAshfallHealthComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Health.Tick(Now(), DeltaTime);
}

FVector UAshfallHealthComponent::AimPointUnity() const
{
	const AActor* Owner = GetOwner();
	if (!Owner) return AimOffsetUnity;
	const FVector Root = FAshfallUnitySpace::PositionToUnity(Owner->GetActorLocation());
	const float Yaw = FAshfallCombatData::UnityYawOfActor(Owner->GetActorRotation());
	const FQuat Q(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw));
	return Root + Q.RotateVector(AimOffsetUnity * AimScale);
}

FVector UAshfallHealthComponent::AimPointUnreal() const
{
	return FAshfallUnitySpace::PositionToUnreal(AimPointUnity());
}

TArray<UAshfallHealthComponent*> UAshfallHealthComponent::Targets(const UWorld* World)
{
	TArray<UAshfallHealthComponent*> Out;
	for (const TWeakObjectPtr<UAshfallHealthComponent>& W : Registry())
	{
		UAshfallHealthComponent* H = W.Get();
		if (H && H->bAimTarget && H->GetWorld() == World && H->IsActive()) Out.Add(H);
	}
	return Out;
}

FAshfallCombatNumberDelegate& UAshfallHealthComponent::OnCombatNumber()
{
	static FAshfallCombatNumberDelegate Delegate;
	return Delegate;
}

void UAshfallHealthComponent::BroadcastCombatNumber(const FAshfallCombatNumberEvent& Event)
{
	OnCombatNumber().Broadcast(Event);
}
