// Dialogue condition expressions and opening/choice selection. Translation of Unity Scripts/QuestConditions.cs
// (IQuestState, QuestConditions, DialogueFlow). Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"

/** C# OrderStage, same order and names. */
enum class EAshfallOrderStage : uint8
{
	NotStarted, Gather, Fabricate, Fit, TestFire, Hunt, Craft, FreePlay, Report, Identify, Prove, Repair, Pickup, Deliver
};

ASHFALL_API const TCHAR* AshfallOrderStageName(EAshfallOrderStage Stage);
/** Case-insensitive name lookup (C# Enum.TryParse(value, true)). */
ASHFALL_API bool AshfallParseOrderStage(const FString& Name, EAshfallOrderStage& OutStage);

/**
 * The story state dialogue conditions read. Defaults match the C# interface defaults; the slice has no field orders,
 * primer, crafting or errands, so only flags and carried items are live.
 */
class ASHFALL_API IAshfallQuestState
{
public:
	virtual ~IAshfallQuestState() = default;
	virtual bool IsPrimerComplete() const { return false; }
	virtual bool HasPistol() const { return false; }
	/** Id of the current field order, or empty. */
	virtual FString GetCurrentOrderId() const { return FString(); }
	virtual EAshfallOrderStage GetStage() const { return EAshfallOrderStage::NotStarted; }
	virtual bool IsCurrentReported() const { return false; }
	virtual bool HasFlag(const FString& FlagId) const = 0;
	virtual bool HasItem(const FString& ItemId) const { return false; }
	virtual bool KnowsRecipe(const FString& RecipeId) const { return false; }
	virtual bool IsBenchOpen() const { return false; }
	virtual bool HandMade(const FString& RecipeId) const { return false; }
	virtual EAshfallOrderStage GetErrandStage(const FString& ErrandId) const { return EAshfallOrderStage::NotStarted; }
};

/**
 * Comma-separated terms that must all hold; "!" negates one. Keys: primer, pistol, order:ID, stage:NAME, reported,
 * freeplay, flag:ID, carry:ITEM, recipe:ID, bench, handmade:ID, errand:ID[:Pickup|:Deliver|:Done].
 */
struct ASHFALL_API FAshfallQuestConditions
{
	/** Empty or whitespace = true. A null state fails every term (so a negated term passes), as in C#. */
	static bool Evaluate(const FString& Expression, const IAshfallQuestState* State);
	/** Terms this evaluator does not understand (data validation). */
	static TArray<FString> Problems(const FString& Expression);
};

struct ASHFALL_API FAshfallDialogueFlow
{
	/** The first entry whose condition holds (and whose node exists), else "greeting". */
	static FString StartNode(const FAshfallNpcDefinition& Definition, const IAshfallQuestState* State);
	/** A node's choices whose conditions hold, at most MaxChoices. */
	static TArray<const FAshfallDialogueChoice*> Choices(const FAshfallDialogueNode* Node, const IAshfallQuestState* State, int32 MaxChoices);
};
