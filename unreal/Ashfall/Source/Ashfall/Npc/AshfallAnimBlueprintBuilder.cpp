#include "Npc/AshfallAnimBlueprintBuilder.h"

#if WITH_EDITOR
#include "AnimGraphNode_Base.h"
#include "AnimGraphNode_BlendListByBool.h"
#include "AnimGraphNode_ComponentToLocalSpace.h"
#include "AnimGraphNode_ControlRig.h"
#include "AnimGraphNode_CopyBone.h"
#include "AnimGraphNode_Inertialization.h"
#include "AnimGraphNode_LayeredBoneBlend.h"
#include "AnimGraphNode_LocalToComponentSpace.h"
#include "AnimGraphNode_MotionMatching.h"
#include "AnimGraph/AnimGraphNode_OrientationWarping.h"
#include "AnimGraphNode_PoseSearchHistoryCollector.h"
#include "AnimGraphNode_Root.h"
#include "AnimGraphNode_SequenceEvaluator.h"
#include "AnimGraphNode_SequencePlayer.h"
#include "AnimGraphNode_StateMachine.h"
#include "AnimGraphNode_StateResult.h"
#include "AnimGraph/AnimGraphNode_StrideWarping.h"
#include "AnimGraphNode_TransitionResult.h"
#include "AnimStateEntryNode.h"
#include "AnimStateNode.h"
#include "AnimStateTransitionNode.h"
#include "Animation/AnimationAsset.h"
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimBlueprintGeneratedClass.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimStateMachineTypes.h"
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AnimationGraph.h"
#include "AnimationStateGraph.h"
#include "AnimationStateMachineGraph.h"
#include "AnimationStateMachineSchema.h"
#include "ControlRigAssetReference.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphPin.h"
#include "EdGraphSchema_K2.h"
#include "Engine/SkeletalMesh.h"
#include "Factories/AnimBlueprintFactory.h"
#include "K2Node_CallFunction.h"
#include "K2Node_VariableGet.h"
#include "Kismet/KismetMathLibrary.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/CompilerResultsLog.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "PoseSearch/PoseSearchDerivedData.h"
#include "PoseSearch/PoseSearchFeatureChannel_Pose.h"
#include "PoseSearch/PoseSearchFeatureChannel_Trajectory.h"
#include "PoseSearch/PoseSearchSchema.h"
#include "UObject/Package.h"
#endif

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnimBlueprintBuilder)

#if WITH_EDITOR
namespace
{
	template <typename TNode>
	TNode* SpawnGraphNode(UEdGraph* Graph, int32 PosX, int32 PosY)
	{
		TNode* Node = NewObject<TNode>(Graph);
		Node->CreateNewGuid();
		Node->NodePosX = PosX;
		Node->NodePosY = PosY;
		Graph->AddNode(Node, false, false);
		Node->AllocateDefaultPins();
		Node->PostPlacedNewNode();
		Node->ReconstructNode();
		return Node;
	}

	void ExposeOptionalPin(UAnimGraphNode_Base* Node, FName PropertyName)
	{
		if (!Node) { return; }
		for (int32 I = 0; I < Node->ShowPinForProperties.Num(); ++I)
		{
			if (Node->ShowPinForProperties[I].PropertyName == PropertyName)
			{
				Node->ShowPinForProperties[I].bShowPin = true;
			}
		}
		Node->ReconstructNode();
	}

	UEdGraphPin* FindPinSafe(UEdGraphNode* Node, FName PinName, EEdGraphPinDirection Dir = EGPD_MAX)
	{
		if (!Node) { return nullptr; }
		for (UEdGraphPin* Pin : Node->Pins)
		{
			if (Pin && Pin->PinName == PinName && (Dir == EGPD_MAX || Pin->Direction == Dir))
			{
				return Pin;
			}
		}
		return nullptr;
	}

	TArray<UEdGraphPin*> CollectPoseInputPins(UEdGraphNode* Node)
	{
		TArray<UEdGraphPin*> Out;
		if (!Node) { return Out; }
		for (UEdGraphPin* Pin : Node->Pins)
		{
			if (Pin && Pin->Direction == EGPD_Input && Pin->PinType.PinCategory == UEdGraphSchema_K2::PC_Struct)
			{
				Out.Add(Pin);
			}
		}
		return Out;
	}

	UEdGraphPin* FindPoseOutputPin(UEdGraphNode* Node)
	{
		if (UEdGraphPin* P = FindPinSafe(Node, TEXT("Pose"), EGPD_Output)) { return P; }
		for (UEdGraphPin* Pin : Node->Pins)
		{
			if (Pin && Pin->Direction == EGPD_Output && Pin->PinType.PinCategory == UEdGraphSchema_K2::PC_Struct)
			{
				return Pin;
			}
		}
		return nullptr;
	}

	bool ConnectPins(UEdGraph* Graph, UEdGraphPin* A, UEdGraphPin* B)
	{
		if (!Graph || !A || !B) { return false; }
		return Graph->GetSchema()->TryCreateConnection(A, B);
	}

	UK2Node_VariableGet* AddSelfVarGetter(UEdGraph* Graph, UClass* OwnerClass, FName VarName, int32 PosX, int32 PosY)
	{
		if (!Graph || !OwnerClass) { return nullptr; }
		const FProperty* Prop = OwnerClass->FindPropertyByName(VarName);
		if (!Prop) { return nullptr; }
		UK2Node_VariableGet* GetNode = NewObject<UK2Node_VariableGet>(Graph);
		GetNode->CreateNewGuid();
		GetNode->NodePosX = PosX;
		GetNode->NodePosY = PosY;
		GetNode->SetFromProperty(Prop, true, OwnerClass);
		Graph->AddNode(GetNode, false, false);
		GetNode->AllocateDefaultPins();
		GetNode->PostPlacedNewNode();
		return GetNode;
	}

	UEdGraphPin* MakeBoolNot(UEdGraph* Graph, UEdGraphPin* InputPin, int32 PosX, int32 PosY)
	{
		UK2Node_CallFunction* NotNode = NewObject<UK2Node_CallFunction>(Graph);
		NotNode->CreateNewGuid();
		NotNode->NodePosX = PosX;
		NotNode->NodePosY = PosY;
		NotNode->FunctionReference.SetExternalMember(GET_FUNCTION_NAME_CHECKED(UKismetMathLibrary, Not_PreBool), UKismetMathLibrary::StaticClass());
		Graph->AddNode(NotNode, false, false);
		NotNode->AllocateDefaultPins();
		NotNode->PostPlacedNewNode();
		ConnectPins(Graph, InputPin, FindPinSafe(NotNode, TEXT("A"), EGPD_Input));
		return FindPinSafe(NotNode, UEdGraphSchema_K2::PN_ReturnValue, EGPD_Output);
	}

	UEdGraphPin* MakeBoolAnd(UEdGraph* Graph, UEdGraphPin* PinA, UEdGraphPin* PinB, int32 PosX, int32 PosY)
	{
		UK2Node_CallFunction* AndNode = NewObject<UK2Node_CallFunction>(Graph);
		AndNode->CreateNewGuid();
		AndNode->NodePosX = PosX;
		AndNode->NodePosY = PosY;
		AndNode->FunctionReference.SetExternalMember(GET_FUNCTION_NAME_CHECKED(UKismetMathLibrary, BooleanAND), UKismetMathLibrary::StaticClass());
		Graph->AddNode(AndNode, false, false);
		AndNode->AllocateDefaultPins();
		AndNode->PostPlacedNewNode();
		ConnectPins(Graph, PinA, FindPinSafe(AndNode, TEXT("A"), EGPD_Input));
		ConnectPins(Graph, PinB, FindPinSafe(AndNode, TEXT("B"), EGPD_Input));
		return FindPinSafe(AndNode, UEdGraphSchema_K2::PN_ReturnValue, EGPD_Output);
	}

	UAnimStateNode* BuildSequenceState(
		UAnimationStateMachineGraph* SMGraph,
		UClass* OwnerClass,
		const FString& StateName,
		FName ClipPropName,
		FName RatePropName,
		FName StartPosPropName,
		FName SyncGroupName,
		int32 PosX,
		int32 PosY)
	{
		UAnimStateNode* State = FEdGraphSchemaAction_NewStateNode::SpawnNodeFromTemplate<UAnimStateNode>(
			SMGraph, NewObject<UAnimStateNode>(), FVector2f(float(PosX), float(PosY)), false);
		if (!State || !State->BoundGraph) { return nullptr; }
		FBlueprintEditorUtils::RenameGraph(State->BoundGraph, StateName);

		UAnimGraphNode_StateResult* ResultNode = State->GetResultNodeInsideState();
		UEdGraph* StateGraph = State->BoundGraph;
		UAnimGraphNode_SequencePlayer* Player = SpawnGraphNode<UAnimGraphNode_SequencePlayer>(StateGraph, -300, 0);
		if (!Player || !ResultNode) { return State; }

		if (!SyncGroupName.IsNone())
		{
			Player->Node.SetGroupName(SyncGroupName);
			Player->Node.SetGroupMethod(EAnimSyncMethod::SyncGroup);
		}

		ExposeOptionalPin(Player, TEXT("Sequence"));
		ExposeOptionalPin(Player, TEXT("PlayRate"));
		if (!StartPosPropName.IsNone())
		{
			ExposeOptionalPin(Player, TEXT("StartPosition"));
		}

		if (UK2Node_VariableGet* GetSeq = AddSelfVarGetter(StateGraph, OwnerClass, ClipPropName, -620, -80))
		{
			ConnectPins(StateGraph, FindPinSafe(GetSeq, ClipPropName, EGPD_Output), FindPinSafe(Player, TEXT("Sequence"), EGPD_Input));
		}
		if (UK2Node_VariableGet* GetRate = AddSelfVarGetter(StateGraph, OwnerClass, RatePropName, -620, 40))
		{
			ConnectPins(StateGraph, FindPinSafe(GetRate, RatePropName, EGPD_Output), FindPinSafe(Player, TEXT("PlayRate"), EGPD_Input));
		}
		if (!StartPosPropName.IsNone())
		{
			if (UK2Node_VariableGet* GetStart = AddSelfVarGetter(StateGraph, OwnerClass, StartPosPropName, -620, 140))
			{
				ConnectPins(StateGraph, FindPinSafe(GetStart, StartPosPropName, EGPD_Output), FindPinSafe(Player, TEXT("StartPosition"), EGPD_Input));
			}
		}

		ConnectPins(StateGraph, FindPoseOutputPin(Player), FindPinSafe(ResultNode, TEXT("Result"), EGPD_Input));
		return State;
	}

	enum class ETransitionExpr : uint8
	{
		MovingAndNotTalking,
		NotMovingAndNotTalking,
		IsTalking,
		NotTalkingAndMoving,
		NotTalkingAndNotMoving
	};

	void BuildTransition(
		UAnimationStateMachineGraph* SMGraph,
		UClass* OwnerClass,
		UAnimStateNode* FromState,
		UAnimStateNode* ToState,
		ETransitionExpr Expr,
		float DurationSec)
	{
		if (!SMGraph || !FromState || !ToState) { return; }
		const FVector2f Mid(0.5f * float(FromState->NodePosX + ToState->NodePosX), 0.5f * float(FromState->NodePosY + ToState->NodePosY));
		UAnimStateTransitionNode* Trans = FEdGraphSchemaAction_NewStateNode::SpawnNodeFromTemplate<UAnimStateTransitionNode>(
			SMGraph, NewObject<UAnimStateTransitionNode>(), Mid, false);
		if (!Trans) { return; }
		Trans->CreateConnections(FromState, ToState);
		Trans->CrossfadeDuration = DurationSec;
		Trans->LogicType = ETransitionLogicType::TLT_Inertialization;

		UEdGraph* TransGraph = Trans->BoundGraph;
		if (!TransGraph) { return; }
		UAnimGraphNode_TransitionResult* TransResult = nullptr;
		for (UEdGraphNode* N : TransGraph->Nodes)
		{
			if ((TransResult = Cast<UAnimGraphNode_TransitionResult>(N)) != nullptr) { break; }
		}
		UEdGraphPin* ResultPin = FindPinSafe(TransResult, TEXT("bCanEnterTransition"), EGPD_Input);
		if (!ResultPin) { return; }

		auto GetVarPin = [&](FName VarName, int32 X, int32 Y) -> UEdGraphPin*
		{
			UK2Node_VariableGet* G = AddSelfVarGetter(TransGraph, OwnerClass, VarName, X, Y);
			return FindPinSafe(G, VarName, EGPD_Output);
		};

		UEdGraphPin* OutBool = nullptr;
		if (Expr == ETransitionExpr::IsTalking)
		{
			OutBool = GetVarPin(TEXT("bIsTalking"), -260, 0);
		}
		else if (Expr == ETransitionExpr::MovingAndNotTalking || Expr == ETransitionExpr::NotTalkingAndMoving)
		{
			UEdGraphPin* Moving = GetVarPin(TEXT("bIsMoving"), -520, -60);
			UEdGraphPin* Talking = GetVarPin(TEXT("bIsTalking"), -520, 60);
			UEdGraphPin* NotTalking = MakeBoolNot(TransGraph, Talking, -320, 60);
			OutBool = MakeBoolAnd(TransGraph, Moving, NotTalking, -150, 0);
		}
		else
		{
			UEdGraphPin* Moving = GetVarPin(TEXT("bIsMoving"), -520, -60);
			UEdGraphPin* Talking = GetVarPin(TEXT("bIsTalking"), -520, 60);
			UEdGraphPin* NotMoving = MakeBoolNot(TransGraph, Moving, -320, -60);
			UEdGraphPin* NotTalking = MakeBoolNot(TransGraph, Talking, -320, 60);
			OutBool = MakeBoolAnd(TransGraph, NotMoving, NotTalking, -150, 0);
		}
		ConnectPins(TransGraph, OutBool, ResultPin);
	}
}
#endif

UAnimBlueprint* UAshfallAnimBlueprintBuilder::CreateOrUpdatePersonAnimBlueprintAsset(
	const FString& PackagePath,
	const FString& AssetName,
	USkeleton* TargetSkeleton,
	USkeletalMesh* PreviewMesh,
	bool bIsTemplate,
	FString& OutError)
{
#if WITH_EDITOR
	const FString FullObjectPath = PackagePath / AssetName + TEXT(".") + AssetName;
	if (UAnimBlueprint* Existing = LoadObject<UAnimBlueprint>(nullptr, *FullObjectPath, nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Existing->ParentClass = UAshfallPersonAnimInstance::StaticClass();
		Existing->bIsTemplate = bIsTemplate;
		Existing->TargetSkeleton = bIsTemplate ? nullptr : TargetSkeleton;
		if (!bIsTemplate && TargetSkeleton && PreviewMesh)
		{
			Existing->SetPreviewMesh(PreviewMesh);
		}
		return Existing;
	}

	UPackage* Pkg = CreatePackage(*(PackagePath / AssetName));
	if (!Pkg)
	{
		OutError = FString::Printf(TEXT("Failed to create package %s"), *(PackagePath / AssetName));
		return nullptr;
	}

	UAnimBlueprintFactory* Factory = NewObject<UAnimBlueprintFactory>();
	Factory->ParentClass = UAshfallPersonAnimInstance::StaticClass();
	Factory->BlueprintType = BPTYPE_Normal;
	Factory->bTemplate = bIsTemplate;
	Factory->TargetSkeleton = bIsTemplate ? nullptr : TargetSkeleton;
	Factory->PreviewSkeletalMesh = bIsTemplate ? nullptr : PreviewMesh;

	UAnimBlueprint* Created = Cast<UAnimBlueprint>(Factory->FactoryCreateNew(
		UAnimBlueprint::StaticClass(),
		Pkg,
		FName(*AssetName),
		RF_Public | RF_Standalone,
		nullptr,
		GWarn));
	if (!Created)
	{
		OutError = FString::Printf(TEXT("AnimBlueprintFactory failed for %s"), *FullObjectPath);
		return nullptr;
	}
	FAssetRegistryModule::AssetCreated(Created);
	Created->MarkPackageDirty();
	return Created;
#else
	(void)PackagePath;
	(void)AssetName;
	(void)TargetSkeleton;
	(void)PreviewMesh;
	(void)bIsTemplate;
	OutError = TEXT("CreateOrUpdatePersonAnimBlueprintAsset requires WITH_EDITOR");
	return nullptr;
#endif
}

bool UAshfallAnimBlueprintBuilder::BuildPersonAnimBlueprint(
	UAnimBlueprint* AnimBlueprint,
	UObject* ControlRigAsset,
	UObject* LocomotionBlendSpace,
	FString& OutError,
	UObject* MotionMatchingDatabase,
	bool bEnableWarping)
{
#if WITH_EDITOR
	(void)LocomotionBlendSpace;
	if (!AnimBlueprint)
	{
		OutError = TEXT("AnimBlueprint is null");
		return false;
	}
	UClass* OwnerClass = AnimBlueprint->ParentClass ? AnimBlueprint->ParentClass.Get() : UAshfallPersonAnimInstance::StaticClass();
	UPoseSearchDatabase* MMDatabase = Cast<UPoseSearchDatabase>(MotionMatchingDatabase);
	const USkeleton* TargetSkel = AnimBlueprint->TargetSkeleton.Get();
	auto HasBone = [TargetSkel](const FName& BoneName) -> bool
	{
		return TargetSkel && TargetSkel->GetReferenceSkeleton().FindBoneIndex(BoneName) != INDEX_NONE;
	};

	UAnimationGraph* AnimGraph = nullptr;
	for (UEdGraph* G : AnimBlueprint->FunctionGraphs)
	{
		if (G && G->GetFName() == UEdGraphSchema_K2::GN_AnimGraph)
		{
			AnimGraph = Cast<UAnimationGraph>(G);
			break;
		}
	}
	if (!AnimGraph)
	{
		OutError = TEXT("AnimGraph not found on AnimBlueprint");
		return false;
	}

	UAnimGraphNode_Root* RootNode = nullptr;
	TArray<UEdGraphNode*> ToRemove;
	for (UEdGraphNode* Node : AnimGraph->Nodes)
	{
		if (UAnimGraphNode_Root* R = Cast<UAnimGraphNode_Root>(Node)) { RootNode = R; }
		else if (Node) { ToRemove.Add(Node); }
	}
	for (UEdGraphNode* Victim : ToRemove)
	{
		for (UEdGraph* SubGraph : Victim->GetSubGraphs())
		{
			if (SubGraph)
			{
				FBlueprintEditorUtils::RemoveGraph(AnimBlueprint, SubGraph, EGraphRemoveFlags::None);
			}
		}
		AnimGraph->RemoveNode(Victim);
	}
	if (!RootNode)
	{
		RootNode = SpawnGraphNode<UAnimGraphNode_Root>(AnimGraph, 1200, 0);
	}

	// 1. State Machine: LocomotionSM (either MotionMatching+Talk or Idle/Moving/Talk)
	UAnimGraphNode_StateMachine* SMNode = SpawnGraphNode<UAnimGraphNode_StateMachine>(AnimGraph, -550, 0);
	UAnimationStateMachineGraph* SMGraph = SMNode ? SMNode->EditorStateMachineGraph : nullptr;
	if (!SMGraph)
	{
		OutError = TEXT("Failed to initialize EditorStateMachineGraph on UAnimGraphNode_StateMachine");
		return false;
	}
	FBlueprintEditorUtils::RenameGraph(SMGraph, TEXT("LocomotionSM"));

	UAnimStateNode* TalkState = BuildSequenceState(SMGraph, OwnerClass, TEXT("Talk"), TEXT("ResolvedTalkBaseClip"), TEXT("ResolvedIdleRate"), NAME_None, NAME_None, 320, 140);
	if (MMDatabase)
	{
		UAnimStateNode* IdleState = BuildSequenceState(SMGraph, OwnerClass, TEXT("Idle"), TEXT("ResolvedIdleClip"), TEXT("ResolvedIdleRate"), TEXT("StartPosition"), NAME_None, 0, 0);
		UAnimStateNode* MovingState = FEdGraphSchemaAction_NewStateNode::SpawnNodeFromTemplate<UAnimStateNode>(
			SMGraph, NewObject<UAnimStateNode>(), FVector2f(320.f, -120.f), false);
		if (!IdleState || !MovingState || !MovingState->BoundGraph)
		{
			OutError = TEXT("Failed creating Idle/Moving states for Motion Matching");
			return false;
		}
		FBlueprintEditorUtils::RenameGraph(MovingState->BoundGraph, TEXT("Moving"));
		UEdGraph* StateGraph = MovingState->BoundGraph;
		UAnimGraphNode_StateResult* ResultNode = MovingState->GetResultNodeInsideState();
		UAnimGraphNode_MotionMatching* MMNode = SpawnGraphNode<UAnimGraphNode_MotionMatching>(StateGraph, -300, 0);
		if (!MMNode || !ResultNode)
		{
			OutError = TEXT("Failed creating UAnimGraphNode_MotionMatching");
			return false;
		}
		// Hide the optional Database pin via SetPinVisibility BEFORE setting Node.Database so EvaluateOldShownPins prevents orphan wiping.
		for (int32 OptIdx = 0; OptIdx < MMNode->ShowPinForProperties.Num(); ++OptIdx)
		{
			if (MMNode->ShowPinForProperties[OptIdx].PropertyName == TEXT("Database"))
			{
				MMNode->SetPinVisibility(false, OptIdx);
				break;
			}
		}
		if (FStructProperty* NodeProp = FindFProperty<FStructProperty>(UAnimGraphNode_MotionMatching::StaticClass(), TEXT("Node")))
		{
			if (FAnimNode_MotionMatching* MMRuntime = NodeProp->ContainerPtrToValuePtr<FAnimNode_MotionMatching>(MMNode))
			{
				UScriptStruct* MMStruct = FAnimNode_MotionMatching::StaticStruct();
				if (FObjectProperty* DbProp = FindFProperty<FObjectProperty>(MMStruct, TEXT("Database")))
				{
					DbProp->SetObjectPropertyValue_InContainer(MMRuntime, MMDatabase);
				}
				if (FFloatProperty* BlendProp = FindFProperty<FFloatProperty>(MMStruct, TEXT("BlendTime")))
				{
					BlendProp->SetPropertyValue_InContainer(MMRuntime, 0.2f);
				}
				if (FFloatProperty* ReselectProp = FindFProperty<FFloatProperty>(MMStruct, TEXT("PoseReselectHistory")))
				{
					ReselectProp->SetPropertyValue_InContainer(MMRuntime, 0.25f);
				}
				if (FFloatProperty* ThrottleProp = FindFProperty<FFloatProperty>(MMStruct, TEXT("SearchThrottleTime")))
				{
					const bool bIsPlayerBp = AnimBlueprint->GetName().Contains(TEXT("Player"));
					ThrottleProp->SetPropertyValue_InContainer(MMRuntime, bIsPlayerBp ? 0.0f : 0.08f);
				}
				if (FBoolProperty* ResetProp = FindFProperty<FBoolProperty>(MMStruct, TEXT("bResetOnBecomingRelevant")))
				{
					ResetProp->SetPropertyValue_InContainer(MMRuntime, true);
				}
				if (FBoolProperty* InertialProp = FindFProperty<FBoolProperty>(MMStruct, TEXT("bUseInertialBlend")))
				{
					InertialProp->SetPropertyValue_InContainer(MMRuntime, false);
				}
				if (FStructProperty* RateProp = FindFProperty<FStructProperty>(MMStruct, TEXT("PlayRate")))
				{
					if (FFloatInterval* RateRange = RateProp->ContainerPtrToValuePtr<FFloatInterval>(MMRuntime))
					{
						*RateRange = FFloatInterval(0.75f, 1.35f);
					}
				}
			}
		}
		ConnectPins(StateGraph, FindPoseOutputPin(MMNode), FindPinSafe(ResultNode, TEXT("Result"), EGPD_Input));

		if (SMGraph->EntryNode && IdleState)
		{
			ConnectPins(SMGraph, SMGraph->EntryNode->GetOutputPin(), IdleState->GetInputPin());
		}
		BuildTransition(SMGraph, OwnerClass, IdleState, MovingState, ETransitionExpr::MovingAndNotTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, MovingState, IdleState, ETransitionExpr::NotMovingAndNotTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, IdleState, TalkState, ETransitionExpr::IsTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, MovingState, TalkState, ETransitionExpr::IsTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, TalkState, IdleState, ETransitionExpr::NotTalkingAndNotMoving, 0.15f);
		BuildTransition(SMGraph, OwnerClass, TalkState, MovingState, ETransitionExpr::NotTalkingAndMoving, 0.15f);
	}
	else
	{
		UAnimStateNode* IdleState = BuildSequenceState(SMGraph, OwnerClass, TEXT("Idle"), TEXT("ResolvedIdleClip"), TEXT("ResolvedIdleRate"), TEXT("StartPosition"), NAME_None, 0, 0);
		UAnimStateNode* MovingState = BuildSequenceState(SMGraph, OwnerClass, TEXT("Moving"), TEXT("ActiveLocomotionClip"), TEXT("PlayRate"), TEXT("StartPosition"), TEXT("FootfallSync"), 320, -120);

		if (SMGraph->EntryNode && IdleState)
		{
			ConnectPins(SMGraph, SMGraph->EntryNode->GetOutputPin(), IdleState->GetInputPin());
		}
		BuildTransition(SMGraph, OwnerClass, IdleState, MovingState, ETransitionExpr::MovingAndNotTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, MovingState, IdleState, ETransitionExpr::NotMovingAndNotTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, IdleState, TalkState, ETransitionExpr::IsTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, MovingState, TalkState, ETransitionExpr::IsTalking, 0.15f);
		BuildTransition(SMGraph, OwnerClass, TalkState, IdleState, ETransitionExpr::NotTalkingAndNotMoving, 0.15f);
		BuildTransition(SMGraph, OwnerClass, TalkState, MovingState, ETransitionExpr::NotTalkingAndMoving, 0.15f);
	}

	// 2. BodyOverride overlay: upper-body LayeredBoneBlend (carry_box) + full-body BlendListByBool (pickup/place/drive)
	UAnimGraphNode_SequenceEvaluator* BodyEval = SpawnGraphNode<UAnimGraphNode_SequenceEvaluator>(AnimGraph, -550, -240);
	BodyEval->Node.SetTeleportToExplicitTime(true);
	BodyEval->Node.SetReinitializationBehavior(ESequenceEvalReinit::ExplicitTime);
	ExposeOptionalPin(BodyEval, TEXT("Sequence"));
	ExposeOptionalPin(BodyEval, TEXT("ExplicitTime"));
	if (UK2Node_VariableGet* GetBodySeq = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("BodyOverrideClip"), -850, -280))
	{
		ConnectPins(AnimGraph, FindPinSafe(GetBodySeq, TEXT("BodyOverrideClip"), EGPD_Output), FindPinSafe(BodyEval, TEXT("Sequence"), EGPD_Input));
	}
	if (UK2Node_VariableGet* GetBodyTime = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("BodyOverrideTime"), -850, -200))
	{
		ConnectPins(AnimGraph, FindPinSafe(GetBodyTime, TEXT("BodyOverrideTime"), EGPD_Output), FindPinSafe(BodyEval, TEXT("ExplicitTime"), EGPD_Input));
	}

	UAnimGraphNode_LayeredBoneBlend* UpperBodyBlend = SpawnGraphNode<UAnimGraphNode_LayeredBoneBlend>(AnimGraph, -370, -20);
	UpperBodyBlend->Node.BlendMode = ELayeredBoneBlendMode::BranchFilter;
	UpperBodyBlend->Node.bMeshSpaceRotationBlend = true;
	UpperBodyBlend->Node.bBlendRootMotionBasedOnRootBone = false;
	{
		FInputBlendPose LayerPose;
		FBranchFilter Filter;
		Filter.BoneName = HasBone(TEXT("spine_01")) ? FName(TEXT("spine_01"))
			: (HasBone(TEXT("Spine02")) ? FName(TEXT("Spine02")) : FName(TEXT("Spine")));
		Filter.BlendDepth = 1;
		LayerPose.BranchFilters.Add(Filter);
		UpperBodyBlend->Node.LayerSetup = { LayerPose };
		if (UpperBodyBlend->Node.BlendPoses.Num() == 0)
		{
			UpperBodyBlend->Node.AddPose();
		}
	}
	UpperBodyBlend->ReconstructNode();
	ConnectPins(AnimGraph, FindPoseOutputPin(SMNode), FindPinSafe(UpperBodyBlend, TEXT("BasePose"), EGPD_Input));
	ConnectPins(AnimGraph, FindPoseOutputPin(BodyEval), FindPinSafe(UpperBodyBlend, TEXT("BlendPoses_0"), EGPD_Input));
	if (UK2Node_VariableGet* GetUpperWeight = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("UpperBodyOverrideWeight"), -600, 120))
	{
		ConnectPins(AnimGraph, FindPinSafe(GetUpperWeight, TEXT("UpperBodyOverrideWeight"), EGPD_Output), FindPinSafe(UpperBodyBlend, TEXT("BlendWeights_0"), EGPD_Input));
	}

	UAnimGraphNode_BlendListByBool* BodyBlend = SpawnGraphNode<UAnimGraphNode_BlendListByBool>(AnimGraph, -180, -60);
	TArray<UEdGraphPin*> BlendPosePins = CollectPoseInputPins(BodyBlend);
	// BlendPose_0 = True pose (full body), BlendPose_1 = False pose (locomotion + optional upper-body carry)
	if (BlendPosePins.Num() >= 2)
	{
		ConnectPins(AnimGraph, FindPoseOutputPin(BodyEval), BlendPosePins[0]);
		ConnectPins(AnimGraph, FindPoseOutputPin(UpperBodyBlend), BlendPosePins[1]);
	}
	if (UK2Node_VariableGet* GetHasFullBody = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("bHasFullBodyOverride"), -420, -140))
	{
		ConnectPins(AnimGraph, FindPinSafe(GetHasFullBody, TEXT("bHasFullBodyOverride"), EGPD_Output), FindPinSafe(BodyBlend, TEXT("bActiveValue"), EGPD_Input));
	}

	// 3. Inertialization node
	UAnimGraphNode_Inertialization* InertialNode = SpawnGraphNode<UAnimGraphNode_Inertialization>(AnimGraph, 40, -60);
	ConnectPins(AnimGraph, FindPoseOutputPin(BodyBlend), FindPinSafe(InertialNode, TEXT("Source"), EGPD_Input));
	UEdGraphPin* LastPoseOut = FindPoseOutputPin(InertialNode);

	// 3b. PoseSearch History Collector (required by UAnimGraphNode_MotionMatching)
	if (MMDatabase)
	{
		UAnimGraphNode_PoseSearchHistoryCollector* HistoryNode = SpawnGraphNode<UAnimGraphNode_PoseSearchHistoryCollector>(AnimGraph, 240, -60);
		if (FStructProperty* NodeProp = FindFProperty<FStructProperty>(UAnimGraphNode_PoseSearchHistoryCollector::StaticClass(), TEXT("Node")))
		{
			if (FAnimNode_PoseSearchHistoryCollector* HistRuntime = NodeProp->ContainerPtrToValuePtr<FAnimNode_PoseSearchHistoryCollector>(HistoryNode))
			{
				HistRuntime->PoseCount = 8;
				HistRuntime->SamplingInterval = 0.04f;
				HistRuntime->bGenerateTrajectory = false;
			}
		}
		HistoryNode->ReconstructNode();
		ConnectPins(AnimGraph, LastPoseOut, FindPinSafe(HistoryNode, TEXT("Source"), EGPD_Input));
		if (UEdGraphPin* TrajPin = FindPinSafe(HistoryNode, TEXT("TransformTrajectory"), EGPD_Input))
		{
			if (UK2Node_VariableGet* GetTraj = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("MotionTrajectory"), 100, 120))
			{
				ConnectPins(AnimGraph, FindPinSafe(GetTraj, TEXT("MotionTrajectory"), EGPD_Output), TrajPin);
			}
		}
		LastPoseOut = FindPoseOutputPin(HistoryNode);
	}

	// 3c. Optional AnimationWarping (OrientationWarping + StrideWarping)
	if (bEnableWarping && HasBone(TEXT("pelvis")) && HasBone(TEXT("thigh_l")) && HasBone(TEXT("foot_l"))
		&& HasBone(TEXT("thigh_r")) && HasBone(TEXT("foot_r")))
	{
		const bool bHasIkFeet = HasBone(TEXT("ik_foot_root")) && HasBone(TEXT("ik_foot_l")) && HasBone(TEXT("ik_foot_r"));
		const FName IkRootName = bHasIkFeet ? FName(TEXT("ik_foot_root")) : FName(TEXT("pelvis"));
		const FName IkFootLName = bHasIkFeet ? FName(TEXT("ik_foot_l")) : FName(TEXT("foot_l"));
		const FName IkFootRName = bHasIkFeet ? FName(TEXT("ik_foot_r")) : FName(TEXT("foot_r"));

		UAnimGraphNode_LocalToComponentSpace* L2C = SpawnGraphNode<UAnimGraphNode_LocalToComponentSpace>(AnimGraph, 400, -60);
		ConnectPins(AnimGraph, LastPoseOut, FindPinSafe(L2C, TEXT("LocalPose"), EGPD_Input));
		UEdGraphPin* CompOut = FindPinSafe(L2C, TEXT("ComponentPose"), EGPD_Output);
		if (!CompOut) { CompOut = FindPoseOutputPin(L2C); }

		if (bHasIkFeet)
		{
			auto AddCopyFoot = [&](const FName& SrcBone, const FName& TgtBone, int32 PosX)
			{
				UAnimGraphNode_CopyBone* CopyNode = SpawnGraphNode<UAnimGraphNode_CopyBone>(AnimGraph, PosX, -60);
				CopyNode->Node.SourceBone.BoneName = SrcBone;
				CopyNode->Node.TargetBone.BoneName = TgtBone;
				CopyNode->Node.bCopyTranslation = true;
				CopyNode->Node.bCopyRotation = true;
				CopyNode->Node.bCopyScale = false;
				CopyNode->Node.ControlSpace = BCS_ComponentSpace;
				CopyNode->ReconstructNode();
				ConnectPins(AnimGraph, CompOut, FindPinSafe(CopyNode, TEXT("ComponentPose"), EGPD_Input));
				CompOut = FindPoseOutputPin(CopyNode);
			};
			AddCopyFoot(TEXT("foot_l"), TEXT("ik_foot_l"), 490);
			AddCopyFoot(TEXT("foot_r"), TEXT("ik_foot_r"), 560);
		}

		// OrientationWarping
		UAnimGraphNode_OrientationWarping* OrientNode = SpawnGraphNode<UAnimGraphNode_OrientationWarping>(AnimGraph, 650, -60);
		OrientNode->Node.Mode = EWarpingEvaluationMode::Manual;
		OrientNode->Node.RotationAxis = EAxis::Z;
		OrientNode->Node.DistributedBoneOrientationAlpha = 0.55f;
		OrientNode->Node.RotationInterpSpeed = 10.f;
		OrientNode->Node.IKFootRootBone.BoneName = IkRootName;
		{
			FBoneReference RefL; RefL.BoneName = IkFootLName;
			FBoneReference RefR; RefR.BoneName = IkFootRName;
			OrientNode->Node.IKFootBones = { RefL, RefR };
		}
		for (const TCHAR* SpineName : { TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05") })
		{
			if (HasBone(SpineName))
			{
				FBoneReference SpineRef; SpineRef.BoneName = SpineName;
				OrientNode->Node.SpineBones.Add(SpineRef);
			}
		}
		OrientNode->ReconstructNode();
		ConnectPins(AnimGraph, CompOut, FindPinSafe(OrientNode, TEXT("ComponentPose"), EGPD_Input));
		if (UK2Node_VariableGet* GetOrient = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("OrientationWarpAngleDeg"), 480, 140))
		{
			ConnectPins(AnimGraph, FindPinSafe(GetOrient, TEXT("OrientationWarpAngleDeg"), EGPD_Output), FindPinSafe(OrientNode, TEXT("OrientationAngle"), EGPD_Input));
		}
		if (UK2Node_VariableGet* GetAlpha = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("WarpingAlpha"), 480, 200))
		{
			ConnectPins(AnimGraph, FindPinSafe(GetAlpha, TEXT("WarpingAlpha"), EGPD_Output), FindPinSafe(OrientNode, TEXT("Alpha"), EGPD_Input));
		}
		CompOut = FindPoseOutputPin(OrientNode);

		// StrideWarping
		UAnimGraphNode_StrideWarping* StrideNode = SpawnGraphNode<UAnimGraphNode_StrideWarping>(AnimGraph, 820, -60);
		StrideNode->Node.Mode = EWarpingEvaluationMode::Manual;
		StrideNode->Node.bDisableIfMissingRootMotion = false;
		StrideNode->Node.bOrientStrideDirectionUsingFloorNormal = true;
		StrideNode->Node.bCompensateIKUsingFKThighRotation = true;
		StrideNode->Node.bClampIKUsingFKLimits = true;
		StrideNode->Node.PelvisBone.BoneName = TEXT("pelvis");
		StrideNode->Node.IKFootRootBone.BoneName = IkRootName;
		{
			FStrideWarpingFootDefinition DefL;
			DefL.IKFootBone.BoneName = IkFootLName;
			DefL.FKFootBone.BoneName = TEXT("foot_l");
			DefL.ThighBone.BoneName = TEXT("thigh_l");
			FStrideWarpingFootDefinition DefR;
			DefR.IKFootBone.BoneName = IkFootRName;
			DefR.FKFootBone.BoneName = TEXT("foot_r");
			DefR.ThighBone.BoneName = TEXT("thigh_r");
			StrideNode->Node.FootDefinitions = { DefL, DefR };
		}
		StrideNode->ReconstructNode();
		ConnectPins(AnimGraph, CompOut, FindPinSafe(StrideNode, TEXT("ComponentPose"), EGPD_Input));
		if (UK2Node_VariableGet* GetDir = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("StrideDirectionLocal"), 660, 140))
		{
			ConnectPins(AnimGraph, FindPinSafe(GetDir, TEXT("StrideDirectionLocal"), EGPD_Output), FindPinSafe(StrideNode, TEXT("StrideDirection"), EGPD_Input));
		}
		if (UK2Node_VariableGet* GetScale = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("StrideWarpScale"), 660, 200))
		{
			ConnectPins(AnimGraph, FindPinSafe(GetScale, TEXT("StrideWarpScale"), EGPD_Output), FindPinSafe(StrideNode, TEXT("StrideScale"), EGPD_Input));
		}
		if (UK2Node_VariableGet* GetAlpha2 = AddSelfVarGetter(AnimGraph, OwnerClass, TEXT("WarpingAlpha"), 660, 260))
		{
			ConnectPins(AnimGraph, FindPinSafe(GetAlpha2, TEXT("WarpingAlpha"), EGPD_Output), FindPinSafe(StrideNode, TEXT("Alpha"), EGPD_Input));
		}
		CompOut = FindPoseOutputPin(StrideNode);

		UAnimGraphNode_ComponentToLocalSpace* C2L = SpawnGraphNode<UAnimGraphNode_ComponentToLocalSpace>(AnimGraph, 980, -60);
		ConnectPins(AnimGraph, CompOut, FindPinSafe(C2L, TEXT("ComponentPose"), EGPD_Input));
		LastPoseOut = FindPinSafe(C2L, TEXT("LocalPose"), EGPD_Output);
		if (!LastPoseOut) { LastPoseOut = FindPoseOutputPin(C2L); }
	}

	// 4. Optional ControlRig node (CR_AshfallPersonIK)
	if (ControlRigAsset)
	{
		UAnimGraphNode_ControlRig* CRNode = SpawnGraphNode<UAnimGraphNode_ControlRig>(AnimGraph, 1120, -60);
		CRNode->Node.SetControlRigAssetReference(FControlRigAssetStrongReference(ControlRigAsset));
		if (FBoolProperty* SetRefPoseProp = FindFProperty<FBoolProperty>(FAnimNode_ControlRig::StaticStruct(), TEXT("bSetRefPoseFromSkeleton")))
		{
			SetRefPoseProp->SetPropertyValue_InContainer(&CRNode->Node, true);
		}
		CRNode->ReconstructNode();

		// Expose matching ControlRig variables as input pins and bind them from UAshfallPersonAnimInstance.
		static const FName RigPins[] = {
			TEXT("FootIKAlpha"),
			TEXT("LookAtWeight"),
			TEXT("GazeYawDeg"),
			TEXT("GazePitchDeg"),
			TEXT("NeckShare"),
			TEXT("HandIKWeight"),
			TEXT("LeftHandTargetCS"),
			TEXT("RightHandTargetCS"),
			TEXT("LeftPoleCS"),
			TEXT("RightPoleCS"),
			TEXT("ArmCorrectionWeight"),
			TEXT("FingerCurlDeg"),
			TEXT("ThumbCurlDeg"),
			TEXT("TorsoClearanceRadiusCm"),
			TEXT("BreathingPhase"),
			TEXT("BumpRecoilAlpha"),
			TEXT("ExpressiveHeadAngles"),
			TEXT("ExpressiveArmWeights"),
			TEXT("ExpressiveLeftHandNorm"),
			TEXT("ExpressiveRightHandNorm"),
			TEXT("ExpressiveLeftPoleBias"),
			TEXT("ExpressiveRightPoleBias"),
			TEXT("ExpressiveLeftHandPose"),
			TEXT("ExpressiveRightHandPose"),
			TEXT("ExpressiveSpineAngles"),
			TEXT("ExpressiveShoulderShrug")
		};
		if (FArrayProperty* CustomPinsProp = FindFProperty<FArrayProperty>(UAnimGraphNode_CustomProperty::StaticClass(), TEXT("CustomPinProperties")))
		{
			TArray<FOptionalPinFromProperty>* PinsPtr = CustomPinsProp->ContainerPtrToValuePtr<TArray<FOptionalPinFromProperty>>(CRNode);
			if (PinsPtr)
			{
				for (FOptionalPinFromProperty& Opt : *PinsPtr)
				{
					for (const FName& Name : RigPins)
					{
						if (Opt.PropertyName == Name) { Opt.bShowPin = true; }
					}
				}
			}
		}
		CRNode->ReconstructNode();
		if (FBoolProperty* SetRefPoseProp = FindFProperty<FBoolProperty>(FAnimNode_ControlRig::StaticStruct(), TEXT("bSetRefPoseFromSkeleton")))
		{
			SetRefPoseProp->SetPropertyValue_InContainer(&CRNode->Node, true);
		}

		// Map ControlRig telemetry outputs to curves read back by UAshfallPersonAnimInstance.
		if (FMapProperty* OutputMapProp = FindFProperty<FMapProperty>(FAnimNode_ControlRig::StaticStruct(), TEXT("OutputMapping")))
		{
			if (TMap<FName, FName>* OutputMap = OutputMapProp->ContainerPtrToValuePtr<TMap<FName, FName>>(&CRNode->Node))
			{
				OutputMap->Add(TEXT("LeftHandErrorCm"), TEXT("LeftHandErrorCm"));
				OutputMap->Add(TEXT("RightHandErrorCm"), TEXT("RightHandErrorCm"));
				OutputMap->Add(TEXT("HandSampleCounter"), TEXT("HandSampleCounter"));
			}
		}

		ConnectPins(AnimGraph, LastPoseOut, FindPinSafe(CRNode, TEXT("Source"), EGPD_Input));
		int32 VarY = 120;
		for (const FName& Name : RigPins)
		{
			if (UEdGraphPin* TargetPin = FindPinSafe(CRNode, Name, EGPD_Input))
			{
				if (UK2Node_VariableGet* Getter = AddSelfVarGetter(AnimGraph, OwnerClass, Name, 320, VarY))
				{
					ConnectPins(AnimGraph, FindPinSafe(Getter, Name, EGPD_Output), TargetPin);
					VarY += 55;
				}
			}
		}
		LastPoseOut = FindPoseOutputPin(CRNode);
	}

	// 5. Connect to Root
	ConnectPins(AnimGraph, LastPoseOut, FindPinSafe(RootNode, TEXT("Result"), EGPD_Input));

	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(AnimBlueprint);
	FCompilerResultsLog CompileResults;
	FKismetEditorUtilities::CompileBlueprint(AnimBlueprint, EBlueprintCompileOptions::SkipGarbageCollection, &CompileResults);
	if (AnimBlueprint->Status == BS_Error || CompileResults.NumErrors > 0)
	{
		OutError = FString::Printf(TEXT("AnimBlueprint compile failed with %d errors (Status=%d)"), CompileResults.NumErrors, int32(AnimBlueprint->Status));
		UE_LOG(LogTemp, Error, TEXT("AshfallAnimBlueprintBuilder: %s"), *OutError);
		return false;
	}
	return true;
#else
	(void)AnimBlueprint;
	(void)ControlRigAsset;
	(void)LocomotionBlendSpace;
	(void)MotionMatchingDatabase;
	(void)bEnableWarping;
	OutError = TEXT("BuildPersonAnimBlueprint requires WITH_EDITOR");
	return false;
#endif
}

UAnimSequence* UAshfallAnimBlueprintBuilder::SynthesizeRootMotionCopy(
	UAnimSequence* SourceSeq,
	const FString& DestPackagePath,
	const FString& DestAssetName,
	float ForwardSpeedCmPerSec,
	const FVector& ForwardAxis,
	FString& OutError)
{
#if WITH_EDITOR
	if (!SourceSeq)
	{
		OutError = TEXT("SourceSeq is null");
		return nullptr;
	}
	const FString FullPkgName = DestPackagePath / DestAssetName;
	UPackage* Pkg = CreatePackage(*FullPkgName);
	if (!Pkg)
	{
		OutError = FString::Printf(TEXT("Failed creating package %s"), *FullPkgName);
		return nullptr;
	}

	UAnimSequence* Existing = FindObject<UAnimSequence>(Pkg, *DestAssetName);
	if (!Existing)
	{
		Existing = LoadObject<UAnimSequence>(nullptr, *(FullPkgName + TEXT(".") + DestAssetName), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	UAnimSequence* Dup = DuplicateObject<UAnimSequence>(SourceSeq, Pkg, FName(*DestAssetName));
	if (!Dup)
	{
		OutError = FString::Printf(TEXT("DuplicateObject failed for %s"), *FullPkgName);
		return nullptr;
	}
	Dup->SetFlags(RF_Public | RF_Standalone);

	const IAnimationDataModel* Model = Dup->GetDataModel();
	if (!Model)
	{
		OutError = TEXT("Duplicated sequence has null DataModel");
		return nullptr;
	}

	const int32 NumKeys = FMath::Max(2, Model->GetNumberOfKeys());
	const FFrameRate Rate = Model->GetFrameRate();
	const double RateDec = FMath::Max(1.0, Rate.AsDecimal());
	const FVector Dir = ForwardAxis.GetSafeNormal(UE_SMALL_NUMBER, FVector(0.0, 1.0, 0.0));

	TArray<FVector> PosKeys;
	TArray<FQuat> RotKeys;
	TArray<FVector> ScaleKeys;
	PosKeys.SetNum(NumKeys);
	RotKeys.SetNum(NumKeys);
	ScaleKeys.SetNum(NumKeys);
	for (int32 K = 0; K < NumKeys; ++K)
	{
		const double TimeSec = double(K) / RateDec;
		PosKeys[K] = Dir * (double(ForwardSpeedCmPerSec) * TimeSec);
		RotKeys[K] = FQuat::Identity;
		ScaleKeys[K] = FVector::OneVector;
	}

	IAnimationDataController& Controller = Dup->GetController();
	Controller.OpenBracket(NSLOCTEXT("Ashfall", "SynthesizeRootMotion", "Synthesize Root Motion"), false);
	if (!Model->IsValidBoneTrackName(TEXT("root")))
	{
		Controller.AddBoneCurve(TEXT("root"), false);
	}
	Controller.SetBoneTrackKeys(TEXT("root"), PosKeys, RotKeys, ScaleKeys, false);
	Controller.CloseBracket(false);

	Dup->bEnableRootMotion = true;
	Dup->bForceRootLock = true;
	Dup->Modify();
	Dup->PostEditChange();
	FAssetRegistryModule::AssetCreated(Dup);
	Dup->MarkPackageDirty();
	return Dup;
#else
	(void)SourceSeq;
	(void)DestPackagePath;
	(void)DestAssetName;
	(void)ForwardSpeedCmPerSec;
	(void)ForwardAxis;
	OutError = TEXT("SynthesizeRootMotionCopy requires WITH_EDITOR");
	return nullptr;
#endif
}

UObject* UAshfallAnimBlueprintBuilder::BuildMotionMatchingAssets(
	const FString& PackagePath,
	const FString& SchemaName,
	const FString& DatabaseName,
	USkeleton* TargetSkeleton,
	USkeletalMesh* PreviewMesh,
	const TArray<UAnimSequence*>& Sequences,
	FString& OutError)
{
#if WITH_EDITOR
	if (!TargetSkeleton)
	{
		OutError = TEXT("TargetSkeleton is null");
		return nullptr;
	}

	// 1. Create clean UPoseSearchSchema
	const FString SchemaPkgName = PackagePath / SchemaName;
	UPackage* SchemaPkg = CreatePackage(*SchemaPkgName);
	if (!SchemaPkg)
	{
		OutError = FString::Printf(TEXT("Failed creating schema package %s"), *SchemaPkgName);
		return nullptr;
	}
	UPoseSearchSchema* Schema = NewObject<UPoseSearchSchema>(SchemaPkg, FName(*SchemaName), RF_Public | RF_Standalone);
	Schema->SampleRate = 30;
	Schema->DataPreprocessor = EPoseSearchDataPreprocessor::Normalize;
	Schema->AddSkeleton(TargetSkeleton);

	// Trajectory channel (past + future)
	UPoseSearchFeatureChannel_Trajectory* TrajChannel = NewObject<UPoseSearchFeatureChannel_Trajectory>(Schema);
	for (const float OffsetSec : { -0.2f, 0.0f, 0.2f, 0.4f, 0.6f })
	{
		FPoseSearchTrajectorySample Sample;
		Sample.Offset = OffsetSec;
		Sample.Flags = int32(EPoseSearchTrajectoryFlags::Position | EPoseSearchTrajectoryFlags::FacingDirection);
		Sample.Weight = 1.0f;
		TrajChannel->Samples.Add(Sample);
	}
	Schema->AddChannel(TrajChannel);

	// Pose channel (pelvis, feet, thighs)
	UPoseSearchFeatureChannel_Pose* PoseChannel = NewObject<UPoseSearchFeatureChannel_Pose>(Schema);
	PoseChannel->bUseCharacterSpaceVelocities = true;
	for (const TCHAR* BoneName : { TEXT("pelvis"), TEXT("foot_l"), TEXT("foot_r"), TEXT("thigh_l"), TEXT("thigh_r") })
	{
		if (TargetSkeleton->GetReferenceSkeleton().FindBoneIndex(BoneName) != INDEX_NONE)
		{
			FPoseSearchBone BoneEntry;
			BoneEntry.Reference.BoneName = BoneName;
			BoneEntry.Flags = int32(EPoseSearchBoneFlags::Position | EPoseSearchBoneFlags::Velocity);
			BoneEntry.Weight = 1.0f;
			PoseChannel->SampledBones.Add(BoneEntry);
		}
	}
	Schema->AddChannel(PoseChannel);
	Schema->PostEditChange();
	FAssetRegistryModule::AssetCreated(Schema);
	Schema->MarkPackageDirty();

	// 2. Create or update UPoseSearchDatabase
	const FString DbPkgName = PackagePath / DatabaseName;
	UPackage* DbPkg = CreatePackage(*DbPkgName);
	if (!DbPkg)
	{
		OutError = FString::Printf(TEXT("Failed creating database package %s"), *DbPkgName);
		return nullptr;
	}
	UPoseSearchDatabase* Db = LoadObject<UPoseSearchDatabase>(nullptr, *(DbPkgName + TEXT(".") + DatabaseName), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Db)
	{
		Db = NewObject<UPoseSearchDatabase>(DbPkg, FName(*DatabaseName), RF_Public | RF_Standalone);
		FAssetRegistryModule::AssetCreated(Db);
	}
	Db->Schema = Schema;
	Db->PreviewMesh = PreviewMesh;
	Db->PoseSearchMode = EPoseSearchMode::PCAKDTree;

	while (Db->GetNumAnimationAssets() > 0)
	{
		Db->RemoveAnimationAssetAt(Db->GetNumAnimationAssets() - 1);
	}
	for (UAnimSequence* Seq : Sequences)
	{
		if (!Seq) { continue; }
		FPoseSearchDatabaseAnimationAsset Entry;
		Entry.AnimAsset = Seq;
		Entry.bEnabled = true;
		Entry.MirrorOption = EPoseSearchMirrorOption::UnmirroredOnly;
		Db->AddAnimationAsset(Entry);
	}
	Db->Modify();
	Db->MarkPackageDirty();

	const UE::PoseSearch::EAsyncBuildIndexResult BuildRes = UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
		Db,
		UE::PoseSearch::ERequestAsyncBuildFlag::NewRequest | UE::PoseSearch::ERequestAsyncBuildFlag::WaitForCompletion);
	if (BuildRes == UE::PoseSearch::EAsyncBuildIndexResult::Failed)
	{
		OutError = TEXT("PoseSearch index build failed");
		return nullptr;
	}

	return Db;
#else
	(void)PackagePath;
	(void)SchemaName;
	(void)DatabaseName;
	(void)TargetSkeleton;
	(void)PreviewMesh;
	(void)Sequences;
	OutError = TEXT("BuildMotionMatchingAssets requires WITH_EDITOR");
	return nullptr;
#endif
}
