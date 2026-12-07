#include "AI/AshfallCrowdAIController.h"

#include "Components/StateTreeAIComponent.h"
#include "Engine/World.h"
#include "Navigation/CrowdFollowingComponent.h"
#include "NavigationSystem.h"
#include "StateTree.h"

AAshfallCrowdAIController::AAshfallCrowdAIController(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	if (UCrowdFollowingComponent* Crowd = GetCrowdFollowingComponent())
	{
		Crowd->SetCrowdSimulationState(ECrowdSimulationState::Enabled);
		Crowd->SetCrowdAvoidanceQuality(ECrowdAvoidanceQuality::High, /*bUpdateAgent=*/false);
		Crowd->SetCrowdSeparation(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdSeparationWeight(DefaultSeparationWeight, /*bUpdateAgent=*/false);
		Crowd->SetCrowdObstacleAvoidance(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdAnticipateTurns(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdOptimizeVisibility(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdOptimizeTopology(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdSlowdownAtGoal(true, /*bUpdateAgent=*/false);
		Crowd->SetCrowdCollisionQueryRange(DefaultCollisionQueryRange, /*bUpdateAgent=*/false);
		Crowd->SetCrowdPathOptimizationRange(DefaultPathOptimizationRange, /*bUpdateAgent=*/false);
		Crowd->SetCrowdAvoidanceRangeMultiplier(1.0f, /*bUpdateAgent=*/false);
	}
}

UCrowdFollowingComponent* AAshfallCrowdAIController::GetCrowdFollowingComponent() const
{
	return Cast<UCrowdFollowingComponent>(GetPathFollowingComponent());
}

void AAshfallCrowdAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	ApplyCrowdParams();
	if (PendingStateTree && StateTreeComp && !StateTreeComp->IsRunning())
	{
		StateTreeComp->SetStateTree(PendingStateTree);
		StateTreeComp->StartLogic();
	}
}

void AAshfallCrowdAIController::OnUnPossess()
{
	StopStateTreeLogic(TEXT("UnPossess"));
	Super::OnUnPossess();
}

void AAshfallCrowdAIController::ConfigureCrowdAgent(float SeparationWeight, float CollisionQueryRange, int32 AvoidanceGroup, int32 GroupsToAvoid)
{
	DefaultSeparationWeight = FMath::Max(0.f, SeparationWeight);
	DefaultCollisionQueryRange = FMath::Max(50.f, CollisionQueryRange);
	ConfiguredAvoidanceGroup = AvoidanceGroup;
	ConfiguredGroupsToAvoid = GroupsToAvoid;
	ApplyCrowdParams();
}

void AAshfallCrowdAIController::ApplyCrowdParams()
{
	if (UCrowdFollowingComponent* Crowd = GetCrowdFollowingComponent())
	{
		const bool bUpdate = GetWorld() != nullptr && GetPawn() != nullptr;
		Crowd->SetCrowdSeparationWeight(DefaultSeparationWeight, false);
		Crowd->SetCrowdCollisionQueryRange(DefaultCollisionQueryRange, false);
		Crowd->SetAvoidanceGroup(ConfiguredAvoidanceGroup, false);
		Crowd->SetGroupsToAvoid(ConfiguredGroupsToAvoid, false);
		if (bUpdate)
		{
			Crowd->UpdateCrowdAgentParams();
		}
	}
}

bool AAshfallCrowdAIController::StartStateTreeAsset(UStateTree* Asset)
{
	if (!Asset || !Asset->IsReadyToRun())
	{
		StopStateTreeLogic(TEXT("InvalidAsset"));
		PendingStateTree = nullptr;
		return false;
	}

	if (!StateTreeComp)
	{
		StateTreeComp = NewObject<UStateTreeAIComponent>(this, TEXT("StateTreeComp"));
		StateTreeComp->SetStartLogicAutomatically(false);
		StateTreeComp->RegisterComponent();
		BrainComponent = StateTreeComp;
	}

	if (StateTreeComp->IsRunning())
	{
		StateTreeComp->StopLogic(TEXT("Reassign"));
	}

	PendingStateTree = Asset;
	StateTreeComp->SetStateTree(Asset);

	if (GetPawn() != nullptr)
	{
		StateTreeComp->StartLogic();
		return StateTreeComp->IsRunning();
	}
	return true;
}

void AAshfallCrowdAIController::StopStateTreeLogic(const FString& Reason)
{
	if (StateTreeComp && StateTreeComp->IsRunning())
	{
		StateTreeComp->StopLogic(Reason);
	}
}

bool AAshfallCrowdAIController::IsStateTreeRunning() const
{
	return StateTreeComp && StateTreeComp->IsRunning();
}

EPathFollowingRequestResult::Type AAshfallCrowdAIController::MoveToLocationCrowd(
	const FVector& GoalUnreal,
	float AcceptanceRadiusCm,
	bool bStopOnOverlap,
	bool bProjectGoal,
	bool bAllowPartialPath)
{
	if (!GetPawn())
	{
		return EPathFollowingRequestResult::Failed;
	}

	const UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!NavSys || !NavSys->GetDefaultNavDataInstance())
	{
		return EPathFollowingRequestResult::Failed;
	}

	FAIMoveRequest MoveReq(GoalUnreal);
	MoveReq.SetUsePathfinding(true)
		.SetAllowPartialPath(bAllowPartialPath)
		.SetProjectGoalLocation(bProjectGoal)
		.SetAcceptanceRadius(FMath::Max(1.f, AcceptanceRadiusCm))
		.SetReachTestIncludesAgentRadius(bStopOnOverlap)
		.SetReachTestIncludesGoalRadius(false)
		.SetCanStrafe(true);

	const FPathFollowingRequestResult Res = MoveTo(MoveReq);
	return Res.Code;
}

bool AAshfallCrowdAIController::ProjectToNavMesh(const FVector& WorldLocation, FVector& OutProjected, const FVector& QueryExtent) const
{
	const UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!NavSys)
	{
		return false;
	}
	FNavLocation NavLoc;
	if (!NavSys->ProjectPointToNavigation(WorldLocation, NavLoc, QueryExtent))
	{
		return false;
	}
	OutProjected = NavLoc.Location;
	return true;
}
