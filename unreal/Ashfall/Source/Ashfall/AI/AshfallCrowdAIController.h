// Crowd-aware AI controller backed by DetourCrowd (UCrowdFollowingComponent) and optional StateTree execution
// for Ashfall residents, Pip, and droids.
#pragma once

#include "CoreMinimal.h"
#include "DetourCrowdAIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "AshfallCrowdAIController.generated.h"

class APawn;
class UCrowdFollowingComponent;
class UStateTree;
class UStateTreeAIComponent;

UCLASS()
class ASHFALL_API AAshfallCrowdAIController : public ADetourCrowdAIController
{
	GENERATED_BODY()

public:
	AAshfallCrowdAIController(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

	UFUNCTION(BlueprintPure, Category = "Ashfall|AI")
	UCrowdFollowingComponent* GetCrowdFollowingComponent() const;

	/** Applies separation weight, query range, and avoidance masks (persisted across OnPossess). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|AI")
	void ConfigureCrowdAgent(float SeparationWeight = 2.0f, float CollisionQueryRange = 250.0f, int32 AvoidanceGroup = 1, int32 GroupsToAvoid = 0x7FFFFFFF);

	int32 GetConfiguredAvoidanceGroup() const { return ConfiguredAvoidanceGroup; }
	int32 GetConfiguredGroupsToAvoid() const { return ConfiguredGroupsToAvoid; }

	/** Assigns and starts a compiled StateTree asset on this controller (safe when called before or after OnPossess). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|AI")
	bool StartStateTreeAsset(UStateTree* Asset);

	/** Stops the active StateTree component if running. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|AI")
	void StopStateTreeLogic(const FString& Reason = TEXT("Stop"));

	UFUNCTION(BlueprintPure, Category = "Ashfall|AI")
	UStateTreeAIComponent* GetStateTreeComponent() const { return StateTreeComp; }

	bool IsStateTreeRunning() const;

	/** Moves possessed pawn using RecastNavMesh + DetourCrowd avoidance. */
	EPathFollowingRequestResult::Type MoveToLocationCrowd(
		const FVector& GoalUnreal,
		float AcceptanceRadiusCm = 20.f,
		bool bStopOnOverlap = false,
		bool bProjectGoal = true,
		bool bAllowPartialPath = true);

	/** Projects a world point onto active navigation data. */
	bool ProjectToNavMesh(const FVector& WorldLocation, FVector& OutProjected, const FVector& QueryExtent = FVector(150.f, 150.f, 250.f)) const;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|AI")
	float DefaultSeparationWeight = 2.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|AI")
	float DefaultCollisionQueryRange = 250.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Ashfall|AI")
	float DefaultPathOptimizationRange = 600.0f;

protected:
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnUnPossess() override;

private:
	void ApplyCrowdParams();

	UPROPERTY(Transient)
	TObjectPtr<UStateTreeAIComponent> StateTreeComp;

	UPROPERTY(Transient)
	TObjectPtr<UStateTree> PendingStateTree;

	int32 ConfiguredAvoidanceGroup = 1;
	int32 ConfiguredGroupsToAvoid = 0x7FFFFFFF;
};
