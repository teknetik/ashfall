#include "Core/AshfallColliderSet.h"

#include "Ashfall.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Components/ShapeComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/CollisionProfile.h"

AAshfallColliderSet::AAshfallColliderSet()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	RootComponent = Root;
	CollisionProfile = UCollisionProfile::BlockAll_ProfileName;
	SetHidden(true);
}

void AAshfallColliderSet::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	RebuildColliders();
}

void AAshfallColliderSet::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Loaded (cooked or PIE-duplicated) actors do not run OnConstruction; the components are transient, so build them here.
	if (Generated.Num() == 0)
	{
		RebuildColliders();
	}
}

void AAshfallColliderSet::ConfigureShape(UShapeComponent* Shape, const FTransform& RelativeTransform)
{
	Shape->SetMobility(EComponentMobility::Static);
	Shape->SetupAttachment(RootComponent);
	Shape->SetRelativeTransform(RelativeTransform);
	Shape->SetCollisionProfileName(CollisionProfile);
	Shape->SetGenerateOverlapEvents(false);
	Shape->SetHiddenInGame(true);
	Shape->SetCastShadow(false);
	Shape->PrimaryComponentTick.bCanEverTick = false;
	Shape->RegisterComponent();
	Generated.Add(Shape);
}

void AAshfallColliderSet::RebuildColliders()
{
	for (UShapeComponent* Old : Generated)
	{
		if (IsValid(Old))
		{
			Old->DestroyComponent();
		}
	}
	Generated.Reset(Boxes.Num() + Capsules.Num() + Spheres.Num());

	if (!RootComponent || !GetWorld())
	{
		return;
	}

	for (const FAshfallBoxCollider& Box : Boxes)
	{
		UBoxComponent* Shape = NewObject<UBoxComponent>(this, NAME_None, RF_Transient);
		Shape->SetBoxExtent(Box.Extent, false);
		ConfigureShape(Shape, Box.Transform);
	}
	for (const FAshfallCapsuleCollider& Capsule : Capsules)
	{
		UCapsuleComponent* Shape = NewObject<UCapsuleComponent>(this, NAME_None, RF_Transient);
		Shape->SetCapsuleSize(Capsule.Radius, FMath::Max(Capsule.HalfHeight, Capsule.Radius), false);
		ConfigureShape(Shape, Capsule.Transform);
	}
	for (const FAshfallSphereCollider& Sphere : Spheres)
	{
		USphereComponent* Shape = NewObject<USphereComponent>(this, NAME_None, RF_Transient);
		Shape->SetSphereRadius(Sphere.Radius, false);
		ConfigureShape(Shape, Sphere.Transform);
	}

	UE_LOG(LogAshfall, Verbose, TEXT("%s: built %d colliders"), *GetName(), Generated.Num());
}
