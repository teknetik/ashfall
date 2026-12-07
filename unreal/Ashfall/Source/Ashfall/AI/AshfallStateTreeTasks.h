// StateTree tasks, conditions, and evaluators driving AAshfallDroid combat states and AAshfallPip companion orders.
#pragma once

#include "CoreMinimal.h"
#include "Conditions/StateTreeAIConditionBase.h"
#include "StateTreeEvaluatorBase.h"
#include "Tasks/StateTreeAITask.h"
#include "AshfallStateTreeTasks.generated.h"

UENUM(BlueprintType)
enum class EAshfallPipAiState : uint8
{
	Seated,
	Attack,
	Guard,
	Stay,
	Assist
};

USTRUCT()
struct ASHFALL_API FAshfallAiEmptyInstanceData
{
	GENERATED_BODY()
};

USTRUCT()
struct ASHFALL_API FAshfallDroidStateInstanceData
{
	GENERATED_BODY()

	/** EAshfallDroidState serialized as uint8 (plain C++ enum in AshfallCombatRules.h). */
	UPROPERTY(EditAnywhere, Category = Parameter)
	uint8 StateValue = 0;
};

USTRUCT()
struct ASHFALL_API FAshfallPipStateInstanceData
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = Parameter)
	EAshfallPipAiState State = EAshfallPipAiState::Assist;
};

/** Global evaluator for ST_DroidCombat: updates far-idle throttle, self-repair, player velocity, and pack JoinAt. */
USTRUCT(meta = (DisplayName = "Ashfall Droid Combat Evaluator", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallDroidCombatEvaluator : public FStateTreeEvaluatorCommonBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallAiEmptyInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual void Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

/** Matches current EAshfallDroidState against RequiredState. */
USTRUCT(meta = (DisplayName = "Ashfall Droid Is In State", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallDroidStateCondition : public FStateTreeAIConditionBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallDroidStateInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual bool TestCondition(FStateTreeExecutionContext& Context) const override;

	UPROPERTY(EditAnywhere, Category = Parameter)
	uint8 RequiredStateValue = 0;
};

/** Executes a single AAshfallDroid combat state until Droid->GetState() transitions elsewhere. */
USTRUCT(meta = (DisplayName = "Ashfall Droid Run State", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallDroidStateTask : public FStateTreeAITaskBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallDroidStateInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;

	UPROPERTY(EditAnywhere, Category = Parameter)
	uint8 ExpectedStateValue = 0;
};

/** Global evaluator for ST_PipCompanion: updates distress call, ride/dock transitions, threat sense, and EMP pulse. */
USTRUCT(meta = (DisplayName = "Ashfall Pip Companion Evaluator", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallPipCompanionEvaluator : public FStateTreeEvaluatorCommonBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallAiEmptyInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual void Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

/** Matches Pip's current resolved companion mode (Seated / Attack / Guard / Stay / Assist). */
USTRUCT(meta = (DisplayName = "Ashfall Pip Is In State", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallPipStateCondition : public FStateTreeAIConditionBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallPipStateInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual bool TestCondition(FStateTreeExecutionContext& Context) const override;

	UPROPERTY(EditAnywhere, Category = Parameter)
	EAshfallPipAiState RequiredState = EAshfallPipAiState::Assist;
};

/** Executes a single AAshfallPip companion mode until ResolveStateTreeState() changes. */
USTRUCT(meta = (DisplayName = "Ashfall Pip Run State", Category = "Ashfall|AI"))
struct ASHFALL_API FAshfallPipStateTask : public FStateTreeAITaskBase
{
	GENERATED_BODY()

	using FInstanceDataType = FAshfallPipStateInstanceData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;

	UPROPERTY(EditAnywhere, Category = Parameter)
	EAshfallPipAiState ExpectedState = EAshfallPipAiState::Assist;
};
