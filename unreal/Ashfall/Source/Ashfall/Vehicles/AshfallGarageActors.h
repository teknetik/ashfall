// Interactive garage hardware and modular Mule physical access points (Bay 1 Assembly Terminal, Engineering Workbench,
// and on-vehicle part interaction zones for hood, nano-cell cassette, wheels, cargo bed, and Pip hardpoint).
#pragma once

#include "CoreMinimal.h"
#include "Core/AshfallInteractable.h"
#include "GameFramework/Actor.h"
#include "Vehicles/AshfallVehicleRules.h"
#include "AshfallGarageActors.generated.h"

class AAshfallVehicle;
class AAshfallVehicleDirector;

UENUM()
enum class EAshfallMulePartPointKind : uint8
{
	HoodEngine = 0,
	NanoCellTray,
	WheelFL,
	WheelFR,
	WheelRL,
	WheelRR,
	BedFrame,
	PipHardpoint
};

UCLASS()
class ASHFALL_API AAshfallMulePartPoint : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallMulePartPoint();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	TWeakObjectPtr<AAshfallVehicle> Vehicle;

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	EAshfallMulePartPointKind Kind = EAshfallMulePartPointKind::HoodEngine;

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	FVector LocalOffset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	float RangeCm = 175.f;

	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override;
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override { return 30; }
	virtual bool RequiresFacingForInteraction() const override { return false; }
	virtual void Interact(AAshfallCharacter* Instigator) override;

private:
	FName FindCarriedItemForSlot(EAshfallMuleSlot Slot) const;
};

UCLASS()
class ASHFALL_API AAshfallGarageBayTerminal : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallGarageBayTerminal();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	TObjectPtr<AAshfallVehicleDirector> Director;

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	float RangeCm = 240.f;

	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation() + FVector(0.f, 0.f, 110.f); }
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override { return 40; }
	virtual bool RequiresFacingForInteraction() const override { return false; }
	virtual void Interact(AAshfallCharacter* Instigator) override;
};

UCLASS()
class ASHFALL_API AAshfallGarageWorkbench : public AActor, public IAshfallInteractable
{
	GENERATED_BODY()

public:
	AAshfallGarageWorkbench();

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	FString StationId = TEXT("station_garage_bench");

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	FString StationTitle = TEXT("Engineering Bay Workbench");

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	FString StationSubtitle = TEXT("Ward Engineering & Logistics · Fabricate Mule parts");

	UPROPERTY(EditAnywhere, Category = "Ashfall|Garage")
	float RangeCm = 230.f;

	virtual FText GetInteractionPrompt() const override;
	virtual FVector GetInteractionLocation() const override { return GetActorLocation() + FVector(0.f, 0.f, 95.f); }
	virtual float GetInteractionRadius() const override;
	virtual int32 GetInteractionPriority() const override { return 35; }
	virtual bool RequiresFacingForInteraction() const override { return false; }
	virtual void Interact(AAshfallCharacter* Instigator) override;
};
