#include "AI/AshfallStateTreeTasks.h"

#include "AIController.h"
#include "Combat/AshfallDroid.h"
#include "Companion/AshfallPip.h"
#include "GameFramework/Pawn.h"
#include "StateTreeExecutionContext.h"

namespace
{
	template <typename TPawn>
	TPawn* ResolveControlledPawn(FStateTreeExecutionContext& Context)
	{
		if (AAIController* Controller = Cast<AAIController>(Context.GetOwner()))
		{
			return Cast<TPawn>(Controller->GetPawn());
		}
		return Cast<TPawn>(Context.GetOwner());
	}
}

void FAshfallDroidCombatEvaluator::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	if (AAshfallDroid* Droid = ResolveControlledPawn<AAshfallDroid>(Context))
	{
		Droid->EvaluateStateTreeBlackboard(DeltaTime);
	}
}

bool FAshfallDroidStateCondition::TestCondition(FStateTreeExecutionContext& Context) const
{
	const AAshfallDroid* Droid = ResolveControlledPawn<AAshfallDroid>(Context);
	const EAshfallDroidState Target = static_cast<EAshfallDroidState>(Context.GetInstanceData(*this).StateValue);
	return Droid && Droid->GetState() == Target;
}

EStateTreeRunStatus FAshfallDroidStateTask::EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	const AAshfallDroid* Droid = ResolveControlledPawn<AAshfallDroid>(Context);
	const EAshfallDroidState Target = static_cast<EAshfallDroidState>(Context.GetInstanceData(*this).StateValue);
	if (!Droid || Droid->GetState() != Target)
	{
		return EStateTreeRunStatus::Failed;
	}
	return EStateTreeRunStatus::Running;
}

EStateTreeRunStatus FAshfallDroidStateTask::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	AAshfallDroid* Droid = ResolveControlledPawn<AAshfallDroid>(Context);
	if (!Droid)
	{
		return EStateTreeRunStatus::Failed;
	}

	const EAshfallDroidState Target = static_cast<EAshfallDroidState>(Context.GetInstanceData(*this).StateValue);
	if (Droid->GetState() != Target)
	{
		return EStateTreeRunStatus::Succeeded;
	}

	Droid->StepStateTreeState(Target, DeltaTime);
	return Droid->GetState() != Target ? EStateTreeRunStatus::Succeeded : EStateTreeRunStatus::Running;
}

void FAshfallPipCompanionEvaluator::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	if (AAshfallPip* Pip = ResolveControlledPawn<AAshfallPip>(Context))
	{
		Pip->EvaluateStateTreeSensors(DeltaTime);
	}
}

bool FAshfallPipStateCondition::TestCondition(FStateTreeExecutionContext& Context) const
{
	const AAshfallPip* Pip = ResolveControlledPawn<AAshfallPip>(Context);
	return Pip && Pip->ResolveStateTreeState() == Context.GetInstanceData(*this).State;
}

EStateTreeRunStatus FAshfallPipStateTask::EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	const AAshfallPip* Pip = ResolveControlledPawn<AAshfallPip>(Context);
	const EAshfallPipAiState Target = Context.GetInstanceData(*this).State;
	if (!Pip || Pip->ResolveStateTreeState() != Target)
	{
		return EStateTreeRunStatus::Failed;
	}
	return EStateTreeRunStatus::Running;
}

EStateTreeRunStatus FAshfallPipStateTask::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	AAshfallPip* Pip = ResolveControlledPawn<AAshfallPip>(Context);
	if (!Pip)
	{
		return EStateTreeRunStatus::Failed;
	}

	const EAshfallPipAiState Target = Context.GetInstanceData(*this).State;
	if (Pip->ResolveStateTreeState() != Target)
	{
		return EStateTreeRunStatus::Succeeded;
	}

	Pip->StepStateTreeState(Target, DeltaTime);
	return Pip->ResolveStateTreeState() != Target ? EStateTreeRunStatus::Succeeded : EStateTreeRunStatus::Running;
}
