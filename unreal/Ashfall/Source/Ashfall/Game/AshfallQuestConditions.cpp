#include "Game/AshfallQuestConditions.h"

#include "Game/AshfallGameLog.h"

namespace AshfallQuest
{
	static const TCHAR* const StageNames[] = {
		TEXT("NotStarted"), TEXT("Gather"), TEXT("Fabricate"), TEXT("Fit"), TEXT("TestFire"), TEXT("Hunt"), TEXT("Craft"),
		TEXT("FreePlay"), TEXT("Report"), TEXT("Identify"), TEXT("Prove"), TEXT("Repair"), TEXT("Pickup"), TEXT("Deliver")
	};

	static void Split(const FString& Term, FString& OutKey, FString& OutValue, bool& bOutHasValue)
	{
		int32 Colon = INDEX_NONE;
		bOutHasValue = Term.FindChar(TEXT(':'), Colon);
		if (!bOutHasValue)
		{
			OutKey = Term;
			OutValue.Reset();
			return;
		}
		OutKey = Term.Left(Colon).TrimStartAndEnd();
		OutValue = Term.Mid(Colon + 1).TrimStartAndEnd();
	}

	static bool Term(const FString& TermText, const IAshfallQuestState* S)
	{
		FString Key, Value;
		bool bHasValue = false;
		Split(TermText, Key, Value, bHasValue);
		if (!S)
		{
			return false;
		}
		// C# switches on the key case-sensitively; FString == does not.
		auto Is = [&Key](const TCHAR* Name) { return Key.Equals(Name, ESearchCase::CaseSensitive); };
		if (Is(TEXT("primer"))) return S->IsPrimerComplete();
		if (Is(TEXT("pistol"))) return S->HasPistol();
		if (Is(TEXT("order")))
		{
			// C# compares a possibly-null order id with the value; an empty current order never matches.
			const FString Current = S->GetCurrentOrderId();
			return bHasValue && !Current.IsEmpty() && Current.Equals(Value, ESearchCase::CaseSensitive);
		}
		if (Is(TEXT("stage"))) return bHasValue && Value.Equals(AshfallOrderStageName(S->GetStage()), ESearchCase::IgnoreCase);
		if (Is(TEXT("reported"))) return S->IsCurrentReported();
		if (Is(TEXT("freeplay"))) return S->GetStage() == EAshfallOrderStage::FreePlay;
		if (Is(TEXT("flag"))) return !Value.IsEmpty() && S->HasFlag(Value);
		if (Is(TEXT("carry"))) return !Value.IsEmpty() && S->HasItem(Value);
		if (Is(TEXT("recipe"))) return !Value.IsEmpty() && S->KnowsRecipe(Value);
		if (Is(TEXT("bench"))) return S->IsBenchOpen();
		if (Is(TEXT("handmade"))) return !Value.IsEmpty() && S->HandMade(Value);
		if (Is(TEXT("errand")))
		{
			if (Value.IsEmpty())
			{
				return false;
			}
			int32 Colon = INDEX_NONE;
			const bool bStaged = Value.FindChar(TEXT(':'), Colon);
			const FString Id = bStaged ? Value.Left(Colon) : Value;
			const EAshfallOrderStage Stage = S->GetErrandStage(Id);
			if (!bStaged)
			{
				return Stage == EAshfallOrderStage::Pickup || Stage == EAshfallOrderStage::Deliver;
			}
			const FString Want = Value.Mid(Colon + 1).TrimStartAndEnd();
			return Want.Equals(TEXT("Done"), ESearchCase::IgnoreCase)
				? Stage == EAshfallOrderStage::FreePlay
				: Want.Equals(AshfallOrderStageName(Stage), ESearchCase::IgnoreCase);
		}
		UE_LOG(LogAshfallGame, Warning, TEXT("Unknown dialogue condition: %s"), *TermText);
		return false;
	}

	static TArray<FString> RawTerms(const FString& Expression)
	{
		TArray<FString> Parts;
		Expression.ParseIntoArray(Parts, TEXT(","), /*InCullEmpty*/ false);
		return Parts;
	}
}

const TCHAR* AshfallOrderStageName(EAshfallOrderStage Stage)
{
	const int32 Index = int32(Stage);
	return Index >= 0 && Index < UE_ARRAY_COUNT(AshfallQuest::StageNames) ? AshfallQuest::StageNames[Index] : TEXT("");
}

bool AshfallParseOrderStage(const FString& Name, EAshfallOrderStage& OutStage)
{
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(AshfallQuest::StageNames); ++Index)
	{
		if (Name.Equals(AshfallQuest::StageNames[Index], ESearchCase::IgnoreCase))
		{
			OutStage = EAshfallOrderStage(Index);
			return true;
		}
	}
	return false;
}

bool FAshfallQuestConditions::Evaluate(const FString& Expression, const IAshfallQuestState* State)
{
	if (Expression.TrimStartAndEnd().IsEmpty())
	{
		return true;
	}
	for (const FString& Raw : AshfallQuest::RawTerms(Expression))
	{
		FString TermText = Raw.TrimStartAndEnd();
		if (TermText.IsEmpty())
		{
			continue;
		}
		const bool bNegate = TermText[0] == TEXT('!');
		if (bNegate)
		{
			TermText = TermText.Mid(1).TrimStartAndEnd();
		}
		if (AshfallQuest::Term(TermText, State) == bNegate)
		{
			return false;
		}
	}
	return true;
}

TArray<FString> FAshfallQuestConditions::Problems(const FString& Expression)
{
	static const TSet<FString> Keys = { TEXT("primer"), TEXT("pistol"), TEXT("order"), TEXT("stage"), TEXT("reported"), TEXT("freeplay"),
		TEXT("flag"), TEXT("carry"), TEXT("recipe"), TEXT("bench"), TEXT("handmade"), TEXT("errand") };
	static const TSet<FString> NeedsValue = { TEXT("order"), TEXT("flag"), TEXT("stage"), TEXT("carry"), TEXT("recipe"), TEXT("handmade"), TEXT("errand") };

	TArray<FString> Result;
	if (Expression.TrimStartAndEnd().IsEmpty())
	{
		return Result;
	}
	for (const FString& Raw : AshfallQuest::RawTerms(Expression))
	{
		FString TermText = Raw.TrimStartAndEnd();
		while (TermText.StartsWith(TEXT("!")))
		{
			TermText.RightChopInline(1);
		}
		TermText.TrimStartAndEndInline();
		if (TermText.IsEmpty())
		{
			continue;
		}
		FString Key, Value;
		bool bHasValue = false;
		AshfallQuest::Split(TermText, Key, Value, bHasValue);
		EAshfallOrderStage Ignored;
		// TSet<FString> hashes case-insensitively; keys are case-sensitive in C#, so compare exactly.
		const FString* KnownKey = Keys.Find(Key);
		if (!KnownKey || !KnownKey->Equals(Key, ESearchCase::CaseSensitive))
		{
			Result.Add(TermText);
		}
		else if (NeedsValue.Contains(Key) && Value.IsEmpty())
		{
			Result.Add(TermText);
		}
		else if (Key.Equals(TEXT("stage"), ESearchCase::CaseSensitive) && !AshfallParseOrderStage(Value, Ignored))
		{
			Result.Add(TermText);
		}
	}
	return Result;
}

FString FAshfallDialogueFlow::StartNode(const FAshfallNpcDefinition& Definition, const IAshfallQuestState* State)
{
	for (const FAshfallDialogueEntry& Entry : Definition.Entries)
	{
		if (!Entry.Node.IsEmpty() && Definition.FindNode(Entry.Node) && FAshfallQuestConditions::Evaluate(Entry.Requires, State))
		{
			return Entry.Node;
		}
	}
	return TEXT("greeting");
}

TArray<const FAshfallDialogueChoice*> FAshfallDialogueFlow::Choices(const FAshfallDialogueNode* Node, const IAshfallQuestState* State, int32 MaxChoices)
{
	TArray<const FAshfallDialogueChoice*> Result;
	if (!Node)
	{
		return Result;
	}
	for (const FAshfallDialogueChoice& Choice : Node->Choices)
	{
		if (Result.Num() >= MaxChoices)
		{
			break;
		}
		if (FAshfallQuestConditions::Evaluate(Choice.Requires, State))
		{
			Result.Add(&Choice);
		}
	}
	return Result;
}
