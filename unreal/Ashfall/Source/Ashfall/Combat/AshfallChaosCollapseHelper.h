// Chaos collapse debris helper for burn-zone Span / Overhead hazards: attempts optional GeometryCollection
// loading (/Game/Ashfall/Combat/Chaos/GC_BurnSpan | GC_BurnOverhead) and falls back cleanly to 8-12
// lightweight Chaos physics debris UStaticMeshComponent chunks with Pawn-ignoring ECC_PhysicsBody collision
// and automatic 10-12 s sleep/destroy cleanup.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UObject/SoftObjectPath.h"
#include "AshfallChaosCollapseHelper.generated.h"

class UMaterialInterface;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UWorld;

USTRUCT(BlueprintType)
struct ASHFALL_API FAshfallDebrisChunkSpec
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	FTransform WorldTransform = FTransform::Identity;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	FVector LinearVelocity = FVector::ZeroVector;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ashfall|Combat")
	FVector AngularVelocityDeg = FVector::ZeroVector;
};

/** Transient container actor that owns spawned Chaos physics debris chunks and cleans itself up in 10-12 s. */
UCLASS(Transient, NotPlaceable)
class ASHFALL_API AAshfallChaosDebrisActor : public AActor
{
	GENERATED_BODY()

public:
	AAshfallChaosDebrisActor();

	void InitializeDebris(
		const TArray<FAshfallDebrisChunkSpec>& Specs,
		UStaticMesh* Mesh,
		UMaterialInterface* Material,
		float CleanupSeconds);

	virtual void Tick(float DeltaSeconds) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Ashfall|Combat")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> DebrisChunks;

	float AgeSeconds = 0.f;
	float SleepFreezeSeconds = 4.5f;
	float MaxLifetimeSeconds = 11.f;
	bool bChunksPutToSleep = false;
};

class ASHFALL_API FAshfallChaosCollapseHelper
{
public:
	static constexpr int32 MinChunkCount = 8;
	static constexpr int32 MaxChunkCount = 12;
	static constexpr int32 DefaultChunkCount = 10;
	static constexpr float MinCleanupSeconds = 10.f;
	static constexpr float MaxCleanupSeconds = 12.f;
	static constexpr float DefaultCleanupSeconds = 11.f;

	/** Soft path for optional pre-authored GeometryCollection asset (/Game/Ashfall/Combat/Chaos/GC_BurnSpan or GC_BurnOverhead). */
	static FSoftObjectPath GetGeometryCollectionSoftPath(bool bIsOverhead);

	/** Pure deterministic math helper: computes 8-12 debris chunk transforms, radial velocities, and angular tumble. */
	static TArray<FAshfallDebrisChunkSpec> ComputeDebrisChunkTransforms(
		const FTransform& OriginTransform,
		const FVector& HalfExtentsCm,
		bool bIsOverhead,
		int32 Seed = 1337,
		int32 DesiredCount = DefaultChunkCount);

	/** Clamps debris cleanup lifetime into the 10-12 s budget. */
	static float ClampCleanupSeconds(float CleanupSeconds);

	/**
	 * Spawns collapse debris at OriginTransform. Loads optional GeometryCollection if present on disk;
	 * otherwise spawns 8-12 lightweight Chaos physics debris UStaticMeshComponent chunks.
	 * Safe no-op (returns nullptr) when World is null.
	 */
	static AActor* SpawnCollapseDebris(
		UWorld* World,
		const FTransform& OriginTransform,
		const FVector& HalfExtentsCm,
		bool bIsOverhead,
		UStaticMesh* SourceMesh = nullptr,
		UMaterialInterface* Material = nullptr,
		int32 Seed = 1337,
		float CleanupSeconds = DefaultCleanupSeconds);
};
