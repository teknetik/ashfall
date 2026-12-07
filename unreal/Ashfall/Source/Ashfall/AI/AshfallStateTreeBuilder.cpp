#include "AI/AshfallStateTreeBuilder.h"

#if WITH_EDITOR
#include "AI/AshfallStateTreeTasks.h"
#include "Combat/AshfallCombatRules.h"
#include "Components/StateTreeAIComponentSchema.h"
#include "StateTree.h"
#include "StateTreeCompiler.h"
#include "StateTreeCompilerLog.h"
#include "StateTreeCompilerManager.h"
#include "StateTreeEditorData.h"
#include "StateTreeState.h"

namespace
{
	UStateTreeEditorData* PrepareAiEditorData(UStateTree* StateTree)
	{
		UStateTreeEditorData* EditorData = Cast<UStateTreeEditorData>(StateTree->EditorData);
		if (!EditorData)
		{
			EditorData = NewObject<UStateTreeEditorData>(StateTree, TEXT("EditorData"), RF_Transactional);
			StateTree->EditorData = EditorData;
		}
		EditorData->Schema = NewObject<UStateTreeAIComponentSchema>(EditorData);
		EditorData->SubTrees.Reset();
		EditorData->Evaluators.Reset();
		EditorData->GlobalTasks.Reset();
		return EditorData;
	}

	bool CompileAiStateTree(UStateTree* StateTree, UStateTreeEditorData* EditorData, FString& OutError)
	{
		EditorData->ReparentStates();
		EditorData->UpdateBindings();

		UE::StateTree::Compiler::FCompilerManager::MarkAsModified(StateTree);
		FStateTreeCompilerLog Log;
		const bool bCompiled = UE::StateTree::Compiler::FCompilerManager::CompileSynchronously(StateTree, Log);
		if (!bCompiled || !StateTree->IsReadyToRun())
		{
			OutError = FString::Printf(TEXT("StateTree compile failed (compiled=%d ready=%d): "), bCompiled ? 1 : 0, StateTree->IsReadyToRun() ? 1 : 0);
			for (const FStateTreeCompilerLogMessage& Msg : Log.GetMessages())
			{
				OutError += Msg.Message.ToString() + TEXT("; ");
			}
			return false;
		}
		StateTree->MarkPackageDirty();
		OutError.Reset();
		return true;
	}
}

bool UAshfallStateTreeBuilder::BuildDroidCombatStateTree(UStateTree* StateTree, FString& OutError)
{
	if (!StateTree)
	{
		OutError = TEXT("StateTree is null");
		return false;
	}

	UStateTreeEditorData* EditorData = PrepareAiEditorData(StateTree);
	auto& Eval = EditorData->AddEvaluator<FAshfallDroidCombatEvaluator>();
	Eval.GetNode().Name = TEXT("DroidCombatEvaluator");

	UStateTreeState& Root = EditorData->AddSubTree(TEXT("Root"));
	Root.SelectionBehavior = EStateTreeStateSelectionBehavior::TrySelectChildrenInOrder;

	struct FDroidStateSpec
	{
		const TCHAR* Name;
		EAshfallDroidState State;
	};
	static const FDroidStateSpec Specs[] = {
		{ TEXT("Dead"), EAshfallDroidState::Dead },
		{ TEXT("Stagger"), EAshfallDroidState::Stagger },
		{ TEXT("Lunge"), EAshfallDroidState::Lunge },
		{ TEXT("LungeTell"), EAshfallDroidState::LungeTell },
		{ TEXT("Firing"), EAshfallDroidState::Firing },
		{ TEXT("Windup"), EAshfallDroidState::Windup },
		{ TEXT("Recover"), EAshfallDroidState::Recover },
		{ TEXT("Chase"), EAshfallDroidState::Chase },
		{ TEXT("Alert"), EAshfallDroidState::Alert },
		{ TEXT("Returning"), EAshfallDroidState::Returning },
		{ TEXT("Idle"), EAshfallDroidState::Idle },
	};

	for (const FDroidStateSpec& Spec : Specs)
	{
		UStateTreeState& Child = Root.AddChildState(Spec.Name);
		auto& Cond = Child.AddEnterCondition<FAshfallDroidStateCondition>();
		Cond.GetNode().RequiredStateValue = static_cast<uint8>(Spec.State);
		Cond.GetInstanceData().StateValue = static_cast<uint8>(Spec.State);

		auto& Task = Child.AddTask<FAshfallDroidStateTask>();
		Task.GetNode().Name = Spec.Name;
		Task.GetNode().ExpectedStateValue = static_cast<uint8>(Spec.State);
		Task.GetInstanceData().StateValue = static_cast<uint8>(Spec.State);

		Child.AddTransition(EStateTreeTransitionTrigger::OnStateCompleted, EStateTreeTransitionType::GotoState, &Root);
		Child.AddTransition(EStateTreeTransitionTrigger::OnStateFailed, EStateTreeTransitionType::GotoState, &Root);
	}

	return CompileAiStateTree(StateTree, EditorData, OutError);
}

bool UAshfallStateTreeBuilder::BuildPipCompanionStateTree(UStateTree* StateTree, FString& OutError)
{
	if (!StateTree)
	{
		OutError = TEXT("StateTree is null");
		return false;
	}

	UStateTreeEditorData* EditorData = PrepareAiEditorData(StateTree);
	auto& Eval = EditorData->AddEvaluator<FAshfallPipCompanionEvaluator>();
	Eval.GetNode().Name = TEXT("PipCompanionEvaluator");

	UStateTreeState& Root = EditorData->AddSubTree(TEXT("Root"));
	Root.SelectionBehavior = EStateTreeStateSelectionBehavior::TrySelectChildrenInOrder;

	struct FPipStateSpec
	{
		const TCHAR* Name;
		EAshfallPipAiState State;
	};
	static const FPipStateSpec Specs[] = {
		{ TEXT("Seated"), EAshfallPipAiState::Seated },
		{ TEXT("Attack"), EAshfallPipAiState::Attack },
		{ TEXT("Guard"), EAshfallPipAiState::Guard },
		{ TEXT("Stay"), EAshfallPipAiState::Stay },
		{ TEXT("Assist"), EAshfallPipAiState::Assist },
	};

	for (const FPipStateSpec& Spec : Specs)
	{
		UStateTreeState& Child = Root.AddChildState(Spec.Name);
		auto& Cond = Child.AddEnterCondition<FAshfallPipStateCondition>();
		Cond.GetNode().RequiredState = Spec.State;
		Cond.GetInstanceData().State = Spec.State;

		auto& Task = Child.AddTask<FAshfallPipStateTask>();
		Task.GetNode().Name = Spec.Name;
		Task.GetNode().ExpectedState = Spec.State;
		Task.GetInstanceData().State = Spec.State;

		Child.AddTransition(EStateTreeTransitionTrigger::OnStateCompleted, EStateTreeTransitionType::GotoState, &Root);
		Child.AddTransition(EStateTreeTransitionTrigger::OnStateFailed, EStateTreeTransitionType::GotoState, &Root);
	}

	return CompileAiStateTree(StateTree, EditorData, OutError);
}
#else
bool UAshfallStateTreeBuilder::BuildDroidCombatStateTree(UStateTree*, FString& OutError)
{
	OutError = TEXT("UAshfallStateTreeBuilder requires WITH_EDITOR.");
	return false;
}

bool UAshfallStateTreeBuilder::BuildPipCompanionStateTree(UStateTree*, FString& OutError)
{
	OutError = TEXT("UAshfallStateTreeBuilder requires WITH_EDITOR.");
	return false;
}
#endif
