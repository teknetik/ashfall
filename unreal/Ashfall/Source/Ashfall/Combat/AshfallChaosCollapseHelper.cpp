#include "Combat/AshfallChaosCollapseHelper.h"

#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/UnrealType.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallChaosCollapseHelper)

namespace AshfallChaosCollapseLocal
{
	UStaticMesh* ResolveUsableDebrisMesh(UStaticMesh* SourceMesh)
	{
		if (SourceMesh && SourceMesh->GetBodySetup() && SourceMesh->GetBodySetup()->AggGeom.GetElementCount() > 0)
		{
			return SourceMesh;
		}
		return LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	UMaterialInterface* ResolveDebrisMaterial(UMaterialInterface* Material)
	{
		if (Material)
		{
			return Material;
		}
		return LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	void ConfigureDebrisCollision(UPrimitiveComponent* Comp)
	{
		if (!Comp) return;
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetCanEverAffectNavigation(false);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Comp->SetCollisionObjectType(ECC_PhysicsBody);
		Comp->SetCollisionResponseToAllChannels(ECR_Block);
		Comp->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Comp->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Comp->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	}

	AActor* TrySpawnOptionalGeometryCollection(
		UWorld* World,
		const FTransform& OriginTransform,
		bool bIsOverhead,
		float CleanupSeconds)
	{
		if (!World) return nullptr;

		const FSoftObjectPath SoftPath = FAshfallChaosCollapseHelper::GetGeometryCollectionSoftPath(bIsOverhead);
		if (!SoftPath.IsValid() || !FPackageName::DoesPackageExist(SoftPath.GetLongPackageName()))
		{
			return nullptr;
		}

		UObject* GCAsset = LoadObject<UObject>(nullptr, *SoftPath.ToString(), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!GCAsset)
		{
			return nullptr;
		}

		UClass* GCActorClass = StaticLoadClass(
			AActor::StaticClass(),
			nullptr,
			TEXT("/Script/GeometryCollectionEngine.GeometryCollectionActor"),
			nullptr,
			LOAD_NoWarn | LOAD_Quiet);
		if (!GCActorClass)
		{
			return nullptr;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		AActor* GCActor = World->SpawnActor<AActor>(GCActorClass, OriginTransform, Params);
		if (!GCActor)
		{
			return nullptr;
		}

		if (UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(GCActor->GetRootComponent()))
		{
			if (FObjectProperty* RestProp = FindFProperty<FObjectProperty>(Prim->GetClass(), TEXT("RestCollection")))
			{
				if (GCAsset->IsA(RestProp->PropertyClass))
				{
					RestProp->SetObjectPropertyValue_InContainer(Prim, GCAsset);
					Prim->RecreatePhysicsState();
					Prim->MarkRenderStateDirty();
				}
			}
			ConfigureDebrisCollision(Prim);
		}
		GCActor->SetLifeSpan(CleanupSeconds);
		return GCActor;
	}
}

AAshfallChaosDebrisActor::AAshfallChaosDebrisActor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);
	SetCanBeDamaged(false);
}

void AAshfallChaosDebrisActor::InitializeDebris(
	const TArray<FAshfallDebrisChunkSpec>& Specs,
	UStaticMesh* Mesh,
	UMaterialInterface* Material,
	float CleanupSeconds)
{
	MaxLifetimeSeconds = FAshfallChaosCollapseHelper::ClampCleanupSeconds(CleanupSeconds);
	SleepFreezeSeconds = FMath::Clamp(MaxLifetimeSeconds * 0.42f, 3.5f, 5.5f);
	AgeSeconds = 0.f;
	bChunksPutToSleep = false;
	SetLifeSpan(MaxLifetimeSeconds);

	UStaticMesh* EffectiveMesh = AshfallChaosCollapseLocal::ResolveUsableDebrisMesh(Mesh);
	UMaterialInterface* EffectiveMat = AshfallChaosCollapseLocal::ResolveDebrisMaterial(Material);
	if (!EffectiveMesh)
	{
		return;
	}

	const FVector MeshExtent = EffectiveMesh->GetBounds().BoxExtent;
	const FVector CubeNorm(
		50.0 / FMath::Max(1.0, MeshExtent.X),
		50.0 / FMath::Max(1.0, MeshExtent.Y),
		50.0 / FMath::Max(1.0, MeshExtent.Z));

	for (const FAshfallDebrisChunkSpec& Spec : Specs)
	{
		UStaticMeshComponent* Chunk = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		if (!Chunk) continue;

		Chunk->SetStaticMesh(EffectiveMesh);
		if (EffectiveMat)
		{
			const int32 NumMats = FMath::Max(1, EffectiveMesh->GetStaticMaterials().Num());
			for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
			{
				Chunk->SetMaterial(MatIdx, EffectiveMat);
			}
		}

		FTransform AdjustedTransform = Spec.WorldTransform;
		AdjustedTransform.SetScale3D(Spec.WorldTransform.GetScale3D() * CubeNorm);

		AshfallChaosCollapseLocal::ConfigureDebrisCollision(Chunk);
		Chunk->SetCastShadow(false);
		Chunk->bReceivesDecals = false;
		Chunk->SetupAttachment(Root);
		Chunk->SetWorldTransform(AdjustedTransform);
		Chunk->RegisterComponent();
		Chunk->SetWorldTransform(AdjustedTransform);

		Chunk->SetSimulatePhysics(true);
		Chunk->SetEnableGravity(true);
		Chunk->SetLinearDamping(0.35f);
		Chunk->SetAngularDamping(0.45f);
		Chunk->SetPhysicsLinearVelocity(Spec.LinearVelocity);
		Chunk->SetPhysicsAngularVelocityInDegrees(Spec.AngularVelocityDeg);

		DebrisChunks.Add(Chunk);
	}
}

void AAshfallChaosDebrisActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AgeSeconds += DeltaSeconds;

	if (!bChunksPutToSleep && AgeSeconds >= SleepFreezeSeconds)
	{
		bool bAnyAwake = false;
		for (const TObjectPtr<UStaticMeshComponent>& Chunk : DebrisChunks)
		{
			if (Chunk && Chunk->IsAnyRigidBodyAwake())
			{
				bAnyAwake = true;
				break;
			}
		}

		if (!bAnyAwake || AgeSeconds >= SleepFreezeSeconds + 2.5f)
		{
			bChunksPutToSleep = true;
			for (const TObjectPtr<UStaticMeshComponent>& Chunk : DebrisChunks)
			{
				if (!Chunk) continue;
				Chunk->PutAllRigidBodiesToSleep();
				Chunk->SetSimulatePhysics(false);
				Chunk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			}
		}
	}

	if (AgeSeconds >= MaxLifetimeSeconds)
	{
		Destroy();
	}
}

FSoftObjectPath FAshfallChaosCollapseHelper::GetGeometryCollectionSoftPath(bool bIsOverhead)
{
	return bIsOverhead
		? FSoftObjectPath(TEXT("/Game/Ashfall/Combat/Chaos/GC_BurnOverhead.GC_BurnOverhead"))
		: FSoftObjectPath(TEXT("/Game/Ashfall/Combat/Chaos/GC_BurnSpan.GC_BurnSpan"));
}

float FAshfallChaosCollapseHelper::ClampCleanupSeconds(float CleanupSeconds)
{
	if (!FMath::IsFinite(CleanupSeconds))
	{
		return DefaultCleanupSeconds;
	}
	return FMath::Clamp(CleanupSeconds, MinCleanupSeconds, MaxCleanupSeconds);
}

TArray<FAshfallDebrisChunkSpec> FAshfallChaosCollapseHelper::ComputeDebrisChunkTransforms(
	const FTransform& OriginTransform,
	const FVector& HalfExtentsCm,
	bool bIsOverhead,
	int32 Seed,
	int32 DesiredCount)
{
	const int32 Count = FMath::Clamp(DesiredCount, MinChunkCount, MaxChunkCount);
	const FVector SafeHalf(
		FMath::Max(30.0, FMath::Abs(HalfExtentsCm.X)),
		FMath::Max(30.0, FMath::Abs(HalfExtentsCm.Y)),
		FMath::Max(14.0, FMath::Abs(HalfExtentsCm.Z)));

	FRandomStream Rng(Seed);
	TArray<FAshfallDebrisChunkSpec> Out;
	Out.Reserve(Count);

	const int32 Cols = FMath::Max(2, FMath::CeilToInt(FMath::Sqrt(static_cast<float>(Count))));
	const int32 Rows = FMath::Max(2, FMath::CeilToInt(static_cast<float>(Count) / static_cast<float>(Cols)));

	// Chunk size normalized to 100 cm BasicShapes Cube
	const double BaseScaleX = FMath::Clamp((SafeHalf.X * 2.0 / static_cast<double>(Cols)) / 100.0 * 0.72, 0.18, 0.75);
	const double BaseScaleY = FMath::Clamp((SafeHalf.Y * 2.0 / static_cast<double>(Rows)) / 100.0 * 0.72, 0.18, 0.75);
	const double BaseScaleZ = FMath::Clamp((SafeHalf.Z * 1.4) / 100.0, 0.14, 0.48);

	const FVector OriginCenter = OriginTransform.GetLocation();

	for (int32 Idx = 0; Idx < Count; ++Idx)
	{
		const int32 Col = Idx % Cols;
		const int32 Row = Idx / Cols;

		const double U = (static_cast<double>(Col) + 0.5) / static_cast<double>(Cols) * 2.0 - 1.0;
		const double V = (static_cast<double>(Row) + 0.5) / static_cast<double>(Rows) * 2.0 - 1.0;

		const FVector LocalOffset(
			U * SafeHalf.X * 0.85 + Rng.FRandRange(-0.18f, 0.18f) * SafeHalf.X,
			V * SafeHalf.Y * 0.85 + Rng.FRandRange(-0.18f, 0.18f) * SafeHalf.Y,
			Rng.FRandRange(-0.45f, 0.45f) * SafeHalf.Z);

		const FVector WorldPos = OriginTransform.TransformPosition(LocalOffset);
		const FRotator ChunkRot(
			Rng.FRandRange(-35.f, 35.f),
			Rng.FRandRange(-180.f, 180.f),
			Rng.FRandRange(-35.f, 35.f));
		const FQuat WorldRot = OriginTransform.GetRotation() * ChunkRot.Quaternion();

		const FVector ScaleJitter(
			BaseScaleX * Rng.FRandRange(0.75f, 1.25f),
			BaseScaleY * Rng.FRandRange(0.75f, 1.25f),
			BaseScaleZ * Rng.FRandRange(0.75f, 1.25f));

		FVector RadialXY = FVector(WorldPos.X - OriginCenter.X, WorldPos.Y - OriginCenter.Y, 0.0);
		if (RadialXY.SizeSquared() < 1.0)
		{
			const float AngleRad = (static_cast<float>(Idx) / static_cast<float>(Count)) * 2.f * PI;
			RadialXY = FVector(FMath::Cos(AngleRad), FMath::Sin(AngleRad), 0.0);
		}
		else
		{
			RadialXY.Normalize();
		}

		const double RadialSpeed = Rng.FRandRange(160.f, 380.f);
		const double VerticalVel = bIsOverhead
			? Rng.FRandRange(-260.f, -95.f)
			: Rng.FRandRange(45.f, 165.f);

		FAshfallDebrisChunkSpec Spec;
		Spec.WorldTransform = FTransform(WorldRot, WorldPos, ScaleJitter);
		Spec.LinearVelocity = RadialXY * RadialSpeed + FVector(0.0, 0.0, VerticalVel);
		Spec.AngularVelocityDeg = FVector(
			Rng.FRandRange(-240.f, 240.f),
			Rng.FRandRange(-240.f, 240.f),
			Rng.FRandRange(-240.f, 240.f));
		if (Spec.AngularVelocityDeg.SizeSquared() < 900.0)
		{
			Spec.AngularVelocityDeg.X = 140.f;
		}
		Out.Add(Spec);
	}

	return Out;
}

AActor* FAshfallChaosCollapseHelper::SpawnCollapseDebris(
	UWorld* World,
	const FTransform& OriginTransform,
	const FVector& HalfExtentsCm,
	bool bIsOverhead,
	UStaticMesh* SourceMesh,
	UMaterialInterface* Material,
	int32 Seed,
	float CleanupSeconds)
{
	if (!World)
	{
		return nullptr;
	}

	const float ClampedCleanup = ClampCleanupSeconds(CleanupSeconds);

	if (AActor* GCActor = AshfallChaosCollapseLocal::TrySpawnOptionalGeometryCollection(World, OriginTransform, bIsOverhead, ClampedCleanup))
	{
		return GCActor;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	AAshfallChaosDebrisActor* DebrisActor = World->SpawnActor<AAshfallChaosDebrisActor>(
		AAshfallChaosDebrisActor::StaticClass(),
		OriginTransform,
		Params);
	if (!DebrisActor)
	{
		return nullptr;
	}

	const TArray<FAshfallDebrisChunkSpec> Specs = ComputeDebrisChunkTransforms(
		OriginTransform,
		HalfExtentsCm,
		bIsOverhead,
		Seed,
		DefaultChunkCount);
	DebrisActor->InitializeDebris(Specs, SourceMesh, Material, ClampedCleanup);
	return DebrisActor;
}
