#include "Combat/AshfallCombatPlaces.h"

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatFx.h"
#include "Combat/AshfallCombatSubsystem.h"
#include "Combat/AshfallHealthComponent.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallColliderSet.h"
#include "Core/AshfallUnitySpace.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "UObject/UObjectIterator.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallCombatPlaces)

namespace AshfallCombatPlacesLocal
{
	TSharedPtr<FJsonObject> FindRecord(const TCHAR* ArrayName, const FString& Path)
	{
		for (const TSharedPtr<FJsonValue>& V : FAshfallCombatData::Get().WorldArray(ArrayName))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			if (O.IsValid() && O->GetStringField(TEXT("path")) == Path) return O;
		}
		return nullptr;
	}

	template <typename T>
	TArray<T*> All(const UWorld* World)
	{
		TArray<T*> Out;
		if (World) for (TActorIterator<T> It(const_cast<UWorld*>(World)); It; ++It) Out.Add(*It);
		return Out;
	}
}

// ------------------------------------------------------------------------------------------------ waystation

AAshfallWardenWaystation::AAshfallWardenWaystation()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = .25f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Tags.Add(TEXT("ashfall.combat.waystation"));
}

bool AAshfallWardenWaystation::LoadRecord(const TSharedPtr<FJsonObject>& Record)
{
	using FD = FAshfallCombatData;
	if (!Record.IsValid()) return false;
	UnityPath = FD::Str(Record, TEXT("path"), UnityPath);
	const TSharedPtr<FJsonObject> F = FD::Obj(Record, TEXT("fields"));
	StationId = FD::Str(F, TEXT("id"), StationId);
	DisplayName = FD::Str(F, TEXT("displayName"), DisplayName);
	DiscoverRadius = FMath::Max(1.f, FD::Num(F, TEXT("discoverRadius"), DiscoverRadius));
	const TSharedPtr<FJsonObject> R = FD::Obj(Record, TEXT("respawn"));
	RespawnUnity = FD::Vec3(R, TEXT("position"), FD::Vec3(Record, TEXT("position")));
	RespawnYaw = FAshfallCombatData::UnityYawOf(FD::Quat(R, TEXT("rotation")));
	return true;
}

void AAshfallWardenWaystation::BeginPlay()
{
	Super::BeginPlay();
	if (!UnityPath.IsEmpty()) LoadRecord(AshfallCombatPlacesLocal::FindRecord(TEXT("waystations"), UnityPath));
}

TArray<AAshfallWardenWaystation*> AAshfallWardenWaystation::AllIn(const UWorld* World) { return AshfallCombatPlacesLocal::All<AAshfallWardenWaystation>(World); }

FVector AAshfallWardenWaystation::PositionUnity() const { return FAshfallUnitySpace::PositionToUnity(GetActorLocation()); }

bool AAshfallWardenWaystation::Found() const
{
	const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	return Session && Session->HasFlag(Flag());
}

void AAshfallWardenWaystation::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Discover();
}

void AAshfallWardenWaystation::Discover()
{
	++Checks;
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const UAshfallPlayerCombat* Player = UAshfallPlayerCombat::Find(GetWorld());
	if (!Session || !Player || Found() || Session->IsModalOpen()) return;
	LastDistance = float(FVector::Dist(Player->FeetUnity(), PositionUnity()));
	if (FVector::DistSquared(Player->FeetUnity(), PositionUnity()) < double(DiscoverRadius) * DiscoverRadius)
	{
		Session->SetFlag(Flag());
		Session->GetCore().Notify(FString::Printf(TEXT("%s · if you go down out here, the Wardens bring you back to this camp."), *DisplayName), TEXT("Outer Berms"));
	}
}

// ------------------------------------------------------------------------------------------------ range plate

AAshfallRangeTarget::AAshfallRangeTarget()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Stand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stand"));
	Stand->SetupAttachment(RootComponent);
	Stand->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	Stand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pivot = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
	Pivot->SetupAttachment(RootComponent);
	Pivot->SetRelativeLocation(FVector(0, 0, 47));    // Unity "Plate pivot" at (0, 0.47, 0)
	Plate = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Plate"));
	Plate->SetupAttachment(Pivot);
	Plate->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	Plate->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PlateBox = CreateDefaultSubobject<UBoxComponent>(TEXT("PlateBox"));
	PlateBox->SetupAttachment(Pivot);
	// the struck face around the aim point (Health.aimOffset 1.03 m above the stand's foot)
	PlateBox->SetRelativeLocation(FVector(0, 0, 103 - 47));
	PlateBox->SetBoxExtent(FVector(4, 26, 30));
	PlateBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PlateBox->SetCollisionObjectType(ECC_WorldDynamic);
	PlateBox->SetCollisionResponseToAllChannels(ECR_Block);
	PlateBox->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	PlateBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	HealthComp = CreateDefaultSubobject<UAshfallHealthComponent>(TEXT("Health"));
	HealthComp->Health = FAshfallHealth(30.f);
	HealthComp->AimOffsetUnity = FVector(0, 1.03, 0);
	Tags.Add(TEXT("ashfall.combat.plate"));
}

bool AAshfallRangeTarget::LoadRecord(const TSharedPtr<FJsonObject>& Record)
{
	using FD = FAshfallCombatData;
	if (!Record.IsValid()) return false;
	UnityPath = FD::Str(Record, TEXT("path"), UnityPath);
	const TSharedPtr<FJsonObject> F = FD::Obj(Record, TEXT("fields"));
	FallAngle = FD::Num(F, TEXT("fallAngle"), FallAngle);
	FallSeconds = FMath::Max(.05f, FD::Num(F, TEXT("fallSeconds"), FallSeconds));
	return true;
}

void AAshfallRangeTarget::BeginPlay()
{
	Super::BeginPlay();
	if (!UnityPath.IsEmpty()) LoadRecord(AshfallCombatPlacesLocal::FindRecord(TEXT("rangeTargets"), UnityPath));
	// the plate and stand meshes are set in Tick once the combat assets are warm and compiled (FAshfallCombatAssets)
	const TSharedPtr<FJsonObject> Audio = FAshfallCombatData::Obj(FAshfallCombatData::Obj(FAshfallCombatData::Get().Audio, TEXT("rangeTarget")), TEXT("audioSources"));
	Clang = FAshfallCombatSound::Load(FAshfallCombatData::Str(FAshfallCombatData::Obj(Audio, TEXT("RangeTarget")), TEXT("clip")));
	// The imported scene carries the plate's Unity BoxCollider in the collider set (blocking everything): shots pass it,
	// so the plate's own box (with its health) takes the hit as in Unity.
	if (UWorld* World = GetWorld())
	{
		TArray<FOverlapResult> Overlaps;
		const FVector Centre = GetActorLocation() + FVector(0, 0, 80);
		World->OverlapMultiByObjectType(Overlaps, Centre, GetActorQuat(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeBox(FVector(30, 40, 60)));
		for (const FOverlapResult& O : Overlaps)
		{
			if (O.GetActor() && O.GetActor()->IsA(AAshfallColliderSet::StaticClass()) && O.GetComponent()) UAshfallPlayerCombat::ShotIgnores().AddUnique(O.GetComponent());
		}
	}
	HealthComp->Health.Damaged.AddUObject(this, &AAshfallRangeTarget::OnHit);
	HealthComp->Health.Died.AddUObject(this, &AAshfallRangeTarget::OnFall);
}

TArray<AAshfallRangeTarget*> AAshfallRangeTarget::AllIn(const UWorld* World) { return AshfallCombatPlacesLocal::All<AAshfallRangeTarget>(World); }

bool AAshfallRangeTarget::IsDown() const { return !HealthComp->Alive(); }

void AAshfallRangeTarget::OnHit(float Amount, const FVector& Point)
{
	FAshfallCombatSound::PlayAt(this, Clang, GetActorLocation() + FVector(0, 0, 100), 1.f, FMath::FRandRange(.9f, 1.1f), 3.f, 45.f);
	AAshfallCombatFx::Sparks(GetWorld(), FAshfallUnitySpace::PositionToUnreal(Point), GetActorForwardVector(), FLinearColor(4.f, 2.2f, .7f), 4);
}

void AAshfallRangeTarget::OnFall()
{
	Fall = 0.f;
	KnockedDown.Broadcast(this);
}

void AAshfallRangeTarget::Raise()
{
	HealthComp->Health.Restore();
	Fall = 1.f;
	Pivot->SetRelativeRotation(FRotator::ZeroRotator);
	PoseSceneInstances(0.f);
}

void AAshfallRangeTarget::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bSceneSearched) FindSceneInstances();
	if (SceneInstances.Num() == 0 && !Plate->GetStaticMesh() && FAshfallCombatAssets::IsWarm())
	{
		UStaticMesh* P = FAshfallCombatAssets::Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_RangeTargetPlate"));
		UStaticMesh* S = FAshfallCombatAssets::Static(TEXT("/Game/Ashfall/Ported/Combat/Props/SM_RangeTargetStand"));
		if (FAshfallCombatAssets::StaticReady(P) && FAshfallCombatAssets::StaticReady(S)) { Plate->SetStaticMesh(P); Stand->SetStaticMesh(S); }
	}
	if (HealthComp->Alive() || Fall >= 1.f) return;
	Fall = FMath::Min(1.f, Fall + DeltaSeconds / FallSeconds);
	const float Eased = 1.f - (1.f - Fall) * (1.f - Fall);
	// Unity pivot.localRotation = upright * Euler(-fallAngle * eased, 0, 0): the plate tips back, away from the firing line.
	Pivot->SetRelativeRotation(FRotator(FallAngle * Eased, 0.0, 0.0));
	PoseSceneInstances(FallAngle * Eased);
}

void AAshfallRangeTarget::FindSceneInstances()
{
	bSceneSearched = true;
	UWorld* World = GetWorld();
	if (!World) return;
	// Unity "Plate pivot" children: the steel plate mesh and the painted bullseye quad (scene.json mesh keys).
	const FVector PivotWorld = Pivot->GetComponentLocation();
	for (TObjectIterator<UInstancedStaticMeshComponent> It; It; ++It)
	{
		UInstancedStaticMeshComponent* C = *It;
		if (!C || C->GetWorld() != World || !C->GetStaticMesh()) continue;
		const FString Name = C->GetStaticMesh()->GetName();
		if (!Name.Contains(TEXT("94f787f3f2a1f77f68f5a9331efc6e4a")) && !Name.Contains(TEXT("builtin_quad"))) continue;
		for (int32 I = 0; I < C->GetInstanceCount(); ++I)
		{
			FTransform T;
			if (!C->GetInstanceTransform(I, T, true)) continue;
			const FVector D = T.GetLocation() - PivotWorld;
			if (FVector2D(D.X, D.Y).Size() < 45.0 && D.Z > -5.0 && D.Z < 120.0) SceneInstances.Add({ C, I, T });
		}
	}
	for (const FSceneInstance& S : SceneInstances)
	{
		if (S.Component.IsValid() && S.Component->Mobility != EComponentMobility::Movable) S.Component->SetMobility(EComponentMobility::Movable);
	}
}

void AAshfallRangeTarget::PoseSceneInstances(float Angle)
{
	if (SceneInstances.Num() == 0) return;
	const FVector PivotWorld = Pivot->GetComponentLocation();
	// the same tip as the pivot: a pitch about the actor's right axis, through the pivot
	const FQuat R = GetActorQuat() * FRotator(Angle, 0.0, 0.0).Quaternion() * GetActorQuat().Inverse();
	for (const FSceneInstance& S : SceneInstances)
	{
		UInstancedStaticMeshComponent* C = S.Component.Get();
		if (!C) continue;
		FTransform T = S.Original;
		T.SetLocation(PivotWorld + R.RotateVector(S.Original.GetLocation() - PivotWorld));
		T.SetRotation(R * S.Original.GetRotation());
		C->UpdateInstanceTransform(S.Index, T, true, true, true);
	}
}

// ------------------------------------------------------------------------------------------------ usables

AAshfallCombatUsable::AAshfallCombatUsable()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AAshfallRangeResetStation::AAshfallRangeResetStation()
{
	Prompt = TEXT("E · Reset the three range plates");
	Tags.Add(TEXT("ashfall.combat.rangereset"));
}

void AAshfallRangeResetStation::Interact(AAshfallCharacter* Instigator)
{
	if (UAshfallCombatSubsystem* Combat = GetWorld() ? GetWorld()->GetSubsystem<UAshfallCombatSubsystem>() : nullptr) Combat->ResetRange();
}

AAshfallArmsLocker::AAshfallArmsLocker()
{
	Prompt = TEXT("E · Open ARMS LOCKER · Take scrap pistol");
	Tags.Add(TEXT("ashfall.combat.locker"));
}

void AAshfallArmsLocker::Interact(AAshfallCharacter* Instigator)
{
	if (UAshfallCombatSubsystem* Combat = GetWorld() ? GetWorld()->GetSubsystem<UAshfallCombatSubsystem>() : nullptr) Combat->TakePistol();
}
