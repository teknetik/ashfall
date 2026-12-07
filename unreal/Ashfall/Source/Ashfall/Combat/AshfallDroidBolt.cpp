#include "Combat/AshfallDroidBolt.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallDroid.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/AshfallSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDroidBolt)

int32 AAshfallDroidBolt::Flybys = 0;
int32 AAshfallDroidBolt::Impacts = 0;
int32 AAshfallDroidBolt::PlayerHits = 0;
int32 AAshfallDroidBolt::Launched = 0;

namespace AshfallDroidBoltLocal
{
	TArray<TWeakObjectPtr<AAshfallDroidBolt>>& Pool()
	{
		static TArray<TWeakObjectPtr<AAshfallDroidBolt>> List;
		return List;
	}
}

AAshfallDroidBolt::AAshfallDroidBolt()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Core = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Core"));
	RootComponent = Core;
	Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Core->SetCastShadow(false);
	Core->SetMobility(EComponentMobility::Movable);
	Streak = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Streak"));
	Streak->SetupAttachment(Core);
	Streak->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Streak->SetCastShadow(false);
	SetActorHiddenInGame(true);
}

int32 AAshfallDroidBolt::InFlight(const UWorld* World)
{
	int32 N = 0;
	for (const TWeakObjectPtr<AAshfallDroidBolt>& W : AshfallDroidBoltLocal::Pool()) { if (W.IsValid() && W->GetWorld() == World && W->bFlying) ++N; }
	return N;
}

void AAshfallDroidBolt::Setup(const FString& InBoltId)
{
	using FD = FAshfallCombatData;
	BoltId = InBoltId;
	const FAshfallCombatData& Data = FAshfallCombatData::Get();
	const TSharedPtr<FJsonObject> R = FD::Obj(Data.BoltRecord(BoltId), TEXT("droidBolt"));
	HitRadius = FD::Num(R, TEXT("hitRadius"), HitRadius); MaxDistance = FD::Num(R, TEXT("maxDistance"), MaxDistance);
	SplashRadius = FD::Num(R, TEXT("splashRadius"), 0.f); SplashDamage = FD::Num(R, TEXT("splashDamage"), 0.f);
	FlybyDistance = FD::Num(R, TEXT("flybyDistance"), FlybyDistance); FlybyVolume = FD::Num(R, TEXT("flybyVolume"), FlybyVolume); ImpactVolume = FD::Num(R, TEXT("impactVolume"), ImpactVolume);
	CoreScale = FD::Vec3(FD::Obj(FD::Obj(R, TEXT("core")), TEXT("local")), TEXT("scale"), CoreScale);
	// Core colours from the bolt core materials (fx.json coreMaterial BaseColorLinear).
	Colour = BoltId.Contains(TEXT("Lancer")) ? FLinearColor(6.19f, .39f, .04f) : BoltId.Contains(TEXT("Scavenger")) ? FLinearColor(1.79f, 1.05f, .09f) : FLinearColor(6.19f, 1.55f, .13f);
	const TSharedPtr<FJsonObject> A = Data.BoltAudio(BoltId);
	ImpactClips = FAshfallCombatSound::LoadAll(A, TEXT("impactClips"));
	FlybyClips = FAshfallCombatSound::LoadAll(A, TEXT("flybyClips"));
	Core->SetStaticMesh(AAshfallCombatFx::SphereMesh());
	Streak->SetStaticMesh(AAshfallCombatFx::CylinderMesh());
	// the glow material is assigned at launch once it has compiled (FAshfallCombatAssets)
	// Unity scales the built-in 1 m sphere by the core transform; the engine sphere is 1 m too. Bolt faces actor +X.
	Core->SetRelativeScale3D(FVector(CoreScale.Z, CoreScale.X, CoreScale.Y));
	// a short streak behind the core (the trail: 0.06 s at the bolt's speed), in the core's unit space
	Streak->SetRelativeTransform(FTransform(FRotator(90.0, 0.0, 0.0), FVector(-90.0, 0.0, 0.0), FVector(.35, .35, 1.6)));
}

AAshfallDroidBolt* AAshfallDroidBolt::Fire(UWorld* World, const FString& InBoltId, AAshfallDroid* InOwner, const FVector& FromUnity, const FVector& DirectionUnity, float Speed, float InDamage)
{
	if (!World || InBoltId.IsEmpty() || DirectionUnity.SizeSquared() < 1e-6 || Speed <= 0.f) return nullptr;
	if (InOwner && !FAshfallDroidBoltRules::CanOwnerFire(true, !InOwner->IsHidden(), InOwner->IsAliveDroid(), InOwner->GetState())) return nullptr;
	TArray<TWeakObjectPtr<AAshfallDroidBolt>>& Pool = AshfallDroidBoltLocal::Pool();
	Pool.RemoveAll([](const TWeakObjectPtr<AAshfallDroidBolt>& W) { return !W.IsValid(); });
	AAshfallDroidBolt* Bolt = nullptr;
	for (const TWeakObjectPtr<AAshfallDroidBolt>& W : Pool)
	{
		if (W->GetWorld() == World && !W->bBusy && W->BoltId == InBoltId) { Bolt = W.Get(); break; }
	}
	if (!Bolt)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		Bolt = World->SpawnActor<AAshfallDroidBolt>(AAshfallDroidBolt::StaticClass(), FTransform::Identity, Params);
		if (!Bolt) return nullptr;
		Bolt->Setup(InBoltId);
		Pool.Add(Bolt);
	}
	Bolt->Launch(InOwner, FromUnity, DirectionUnity, Speed, InDamage);
	++Launched;
	return Bolt;
}

void AAshfallDroidBolt::Launch(AAshfallDroid* InOwner, const FVector& From, const FVector& Direction, float Speed, float InDamage)
{
	OwnerDroid = InOwner;
	Target = InOwner ? UAshfallPlayerCombat::Find(InOwner->GetWorld()) : nullptr;
	Origin = InOwner ? InOwner->PositionUnity() : From;
	Pos = From;
	Velocity = Direction.GetSafeNormal() * Speed;
	Damage = InDamage; Travelled = 0.f; bFlybyDone = false; bFlying = true; bBusy = true; RecycleAt = -1.f;
	if (!CoreMid && (CoreMid = AAshfallCombatFx::MakeGlow(this, Colour, 1.f)) != nullptr) { Core->SetMaterial(0, CoreMid); Streak->SetMaterial(0, CoreMid); }
	Core->SetVisibility(CoreMid != nullptr, true);
	SetActorHiddenInGame(false);
	SetActorTickEnabled(true);
	ApplyTransform();
}

void AAshfallDroidBolt::ApplyTransform()
{
	const FVector Dir = FAshfallUnitySpace::DirectionToUnreal(Velocity.GetSafeNormal());
	SetActorLocationAndRotation(FAshfallUnitySpace::PositionToUnreal(Pos), Dir.IsNearlyZero() ? FRotator::ZeroRotator : Dir.Rotation());
}

void AAshfallDroidBolt::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* World = GetWorld();
	if (!World) return;
	if (!bFlying)
	{
		if (bBusy && RecycleAt >= 0.f && World->GetTimeSeconds() >= RecycleAt) Recycle();
		return;
	}
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this); Session && Session->IsModalOpen()) return;
	const FVector Step = Velocity * DeltaSeconds;
	const double Len = Step.Size();
	if (Len < 1e-5) return;
	const FVector From = Pos;
	const FVector FromUe = GetActorLocation();
	const FVector StepUe = GetActorForwardVector() * (Len * FAshfallUnitySpace::MetresToCm);
	const FVector ToUe = FromUe + StepUe;
	// Solid world first, so a bolt cannot clip through cover to hit a player standing just behind it.
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallDroidBolt), false, this);
	const bool bWorld = World->SweepSingleByObjectType(Hit, FromUe, ToUe,
		FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(5.f), Params) && !Hit.bStartPenetrating;
	const FVector SegmentEnd = bWorld ? FAshfallUnitySpace::PositionToUnity(Hit.Location) : From + Step;
	UAshfallPlayerCombat* Player = Target.Get();
	if (Player && Player->IsAlive())
	{
		const FVector Feet = Player->FeetUnity();
		FVector OnPlayer;
		const float D = FAshfallDroidBoltRules::SegmentToSegment(From, SegmentEnd, Feet + FVector(0, .35, 0), Feet + FVector(0, 1.55, 0), OnPlayer);
		if (!Player->DodgeInvulnerable() && D <= HitRadius + .38f) { HitPlayer(OnPlayer); return; }
		if (!bFlybyDone && FlybyClips.Num() > 0 && D < FlybyDistance)
		{
			bFlybyDone = true;
			const int32 I = FAshfallCombatAudio::PickIndex(FlybyClips.Num(), LastFlyby, FMath::FRand(), FMath::FRand());
			if (FlybyClips.IsValidIndex(I))
			{
				LastFlyby = I;
				USoundBase* C = FlybyClips[I];
				if (FAshfallVoiceLimiter::Droids().TryAcquire(float(World->GetTimeSeconds()), int32(GetTypeHash(C)), FAshfallCombatSound::Length(C), true))
				{
					FAshfallCombatSound::PlayAt(this, C, FromUe, FlybyVolume, 1.f, 1.f, 20.f);
					++Flybys;
				}
			}
		}
	}
	if (bWorld)
	{
		Pos = SegmentEnd;
		Burst(Hit.Location, Hit.ImpactNormal, false);
		return;
	}
	Pos = From + Step;
	Travelled += float(Len);
	SetActorLocation(ToUe);
	if (Travelled >= MaxDistance) Recycle();
}

void AAshfallDroidBolt::HitPlayer(const FVector& At)
{
	if (UAshfallPlayerCombat* Player = Target.Get()) { Player->TakeRangedBallisticHit(Damage, Origin); ++PlayerHits; }
	Pos = At;
	Burst(FAshfallUnitySpace::PositionToUnreal(At), -GetActorForwardVector(), true);
}

void AAshfallDroidBolt::Burst(const FVector& AtUe, const FVector& NormalUe, bool bDirectHit)
{
	bFlying = false;
	UWorld* World = GetWorld();
	UAshfallPlayerCombat* Player = Target.Get();
	if (!bDirectHit && Player && !Player->DodgeInvulnerable() && SplashRadius > 0.f && SplashDamage > 0.f && Player->IsAlive())
	{
		const FVector ChestUe = FAshfallUnitySpace::PositionToUnreal(Player->FeetUnity()) + FVector(0.0, 0.0, 90.0);
		const float DistMetres = float(FVector::Dist(AtUe, ChestUe) / FAshfallUnitySpace::MetresToCm);
		const float Splash = FAshfallDroidBoltRules::SplashDamageAt(DistMetres, SplashRadius, SplashDamage);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AshfallBoltSplash), false, this);
		if (Splash > 0.f && World && !World->LineTraceTestByObjectType(AtUe + NormalUe * 10.0, ChestUe, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
			Player->TakeHit(Splash, Origin);
	}
	Core->SetVisibility(false, true);
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	const FVector FxAtUe = AtUe + NormalUe * 5.0;
	AAshfallCombatFx::Flash(World, FxAtUe, Colour * .5f, SplashRadius > 0.f ? 80.f : 45.f, .1f);
	AAshfallCombatFx::Sparks(World, FxAtUe, NormalUe, Colour * .7f, bReduced ? 3 : 8);
	if (ImpactClips.Num() > 0 && World)
	{
		const int32 I = FAshfallCombatAudio::PickIndex(ImpactClips.Num(), LastImpact, FMath::FRand(), FMath::FRand());
		if (ImpactClips.IsValidIndex(I))
		{
			LastImpact = I;
			USoundBase* C = ImpactClips[I];
			if (FAshfallVoiceLimiter::Droids().TryAcquire(float(World->GetTimeSeconds()), int32(GetTypeHash(C)), FAshfallCombatSound::Length(C), false))
			{
				FAshfallCombatSound::PlayAt(this, C, FxAtUe, ImpactVolume, 1.f, 2.f, 40.f);
				++Impacts;
			}
		}
	}
	SetActorLocation(FxAtUe);
	RecycleAt = World ? float(World->GetTimeSeconds()) + .9f : 0.f;
}

void AAshfallDroidBolt::Recycle()
{
	bFlying = false;
	bBusy = false;
	RecycleAt = -1.f;
	SetActorHiddenInGame(true);
	SetActorTickEnabled(false);
}
