#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AshfallColliderSet.generated.h"

class UShapeComponent;

/** One exported Unity BoxCollider. Transform is relative to the collider set actor (place the actor at the origin). */
USTRUCT(BlueprintType)
struct FAshfallBoxCollider
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FTransform Transform;

	/** Half extents, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FVector Extent = FVector(50.0);
};

/** One exported Unity CapsuleCollider. The capsule runs along the transform's local Z. */
USTRUCT(BlueprintType)
struct FAshfallCapsuleCollider
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FTransform Transform;

	/** cm */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	float Radius = 50.f;

	/** cm, centre to the tip of a cap (Unreal convention, includes the hemisphere: Unity height * 50). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	float HalfHeight = 100.f;
};

/** One exported Unity SphereCollider. */
USTRUCT(BlueprintType)
struct FAshfallSphereCollider
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FTransform Transform;

	/** cm */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	float Radius = 50.f;
};

/**
 * All primitive blocking collision of the city in one actor. The importer fills the arrays; the actor builds
 * transient shape components from them on construction and on load, so the level stores only the arrays.
 * Components block everything (pawns, visibility and camera traces) and are never drawn in game.
 */
UCLASS()
class ASHFALL_API AAshfallColliderSet : public AActor
{
	GENERATED_BODY()

public:
	AAshfallColliderSet();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	TArray<FAshfallBoxCollider> Boxes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	TArray<FAshfallCapsuleCollider> Capsules;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	TArray<FAshfallSphereCollider> Spheres;

	/** Collision profile given to every generated component. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ashfall")
	FName CollisionProfile;

	/** Destroys and recreates the components from the arrays (call after editing the arrays from a script). */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Ashfall")
	void RebuildColliders();

	int32 GetBuiltComponentCount() const { return Generated.Num(); }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void PostInitializeComponents() override;

private:
	void ConfigureShape(UShapeComponent* Shape, const FTransform& RelativeTransform);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UShapeComponent>> Generated;
};
