// QuestConditions and DialogueFlow, following Unity QuestConditions.cs and the dialogue cases of IdentifyTests.cs, run
// against Mira's definition (Fixtures/npc_mira.json, from Data/npc_mira.asset).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/AshfallDataLoader.h"
#include "Game/AshfallQuestConditions.h"

namespace AshfallQuestTests
{
	/** A settable story state (IdentifyTests.State). */
	struct FState : public IAshfallQuestState
	{
		TSet<FString> Flags;
		TSet<FString> Items;
		FString Order;
		EAshfallOrderStage Stage = EAshfallOrderStage::NotStarted;
		TMap<FString, EAshfallOrderStage> Errands;
		bool bPrimer = false;

		virtual bool IsPrimerComplete() const override { return bPrimer; }
		virtual FString GetCurrentOrderId() const override { return Order; }
		virtual EAshfallOrderStage GetStage() const override { return Stage; }
		virtual bool HasFlag(const FString& FlagId) const override { return Flags.Contains(FlagId); }
		virtual bool HasItem(const FString& ItemId) const override { return Items.Contains(ItemId); }
		virtual EAshfallOrderStage GetErrandStage(const FString& ErrandId) const override
		{
			const EAshfallOrderStage* Found = Errands.Find(ErrandId);
			return Found ? *Found : EAshfallOrderStage::NotStarted;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallQuestEvaluate, "Ashfall.Quest.ConditionsEvaluateTermsAndNegation", AshfallTests::Flags)
bool FAshfallQuestEvaluate::RunTest(const FString& Parameters)
{
	AshfallQuestTests::FState S;
	TestTrue(TEXT("empty is true"), FAshfallQuestConditions::Evaluate(FString(), &S));
	TestTrue(TEXT("whitespace is true"), FAshfallQuestConditions::Evaluate(TEXT("  "), &S));
	TestFalse(TEXT("primer not complete"), FAshfallQuestConditions::Evaluate(TEXT("primer"), &S));
	TestTrue(TEXT("!primer"), FAshfallQuestConditions::Evaluate(TEXT("!primer"), &S));
	S.bPrimer = true;
	S.Flags.Add(TEXT("brann_met"));
	TestTrue(TEXT("primer, flag"), FAshfallQuestConditions::Evaluate(TEXT("primer, flag:brann_met"), &S));
	TestFalse(TEXT("primer, !flag"), FAshfallQuestConditions::Evaluate(TEXT("primer, !flag:brann_met"), &S));
	TestFalse(TEXT("flag without id"), FAshfallQuestConditions::Evaluate(TEXT("flag:"), &S));
	TestTrue(TEXT("empty terms are skipped"), FAshfallQuestConditions::Evaluate(TEXT("primer,,"), &S));
	TestTrue(TEXT("spaces around ! and :"), FAshfallQuestConditions::Evaluate(TEXT(" ! flag : other "), &S));

	S.Order = TEXT("order_steady_hands");
	S.Stage = EAshfallOrderStage::Report;
	TestTrue(TEXT("order"), FAshfallQuestConditions::Evaluate(TEXT("order:order_steady_hands"), &S));
	TestFalse(TEXT("other order"), FAshfallQuestConditions::Evaluate(TEXT("order:order_long_arm"), &S));
	TestTrue(TEXT("stage ignores case"), FAshfallQuestConditions::Evaluate(TEXT("stage:report"), &S));
	TestFalse(TEXT("not freeplay"), FAshfallQuestConditions::Evaluate(TEXT("freeplay"), &S));
	S.Stage = EAshfallOrderStage::FreePlay;
	TestTrue(TEXT("freeplay"), FAshfallQuestConditions::Evaluate(TEXT("freeplay"), &S));

	S.Items.Add(TEXT("dock_manifest"));
	TestTrue(TEXT("carry"), FAshfallQuestConditions::Evaluate(TEXT("carry:dock_manifest"), &S));
	TestFalse(TEXT("carry other"), FAshfallQuestConditions::Evaluate(TEXT("carry:water_flask"), &S));

	S.Errands.Add(TEXT("errand_dock_manifest"), EAshfallOrderStage::Deliver);
	TestTrue(TEXT("errand open"), FAshfallQuestConditions::Evaluate(TEXT("errand:errand_dock_manifest"), &S));
	TestTrue(TEXT("errand stage"), FAshfallQuestConditions::Evaluate(TEXT("errand:errand_dock_manifest:Deliver"), &S));
	TestFalse(TEXT("errand other stage"), FAshfallQuestConditions::Evaluate(TEXT("errand:errand_dock_manifest:Pickup"), &S));
	S.Errands.Add(TEXT("errand_dock_manifest"), EAshfallOrderStage::FreePlay);
	TestTrue(TEXT("errand done"), FAshfallQuestConditions::Evaluate(TEXT("errand:errand_dock_manifest:Done"), &S));
	TestFalse(TEXT("done errand is not open"), FAshfallQuestConditions::Evaluate(TEXT("errand:errand_dock_manifest"), &S));

	AddExpectedMessagePlain(TEXT("Unknown dialogue condition"), ELogVerbosity::Warning, EAutomationExpectedMessageFlags::Contains, 3);
	TestFalse(TEXT("unknown key fails"), FAshfallQuestConditions::Evaluate(TEXT("weather:storm"), &S));
	TestTrue(TEXT("negated unknown key passes (as in C#)"), FAshfallQuestConditions::Evaluate(TEXT("!weather:storm"), &S));
	TestFalse(TEXT("keys are case-sensitive"), FAshfallQuestConditions::Evaluate(TEXT("PRIMER"), &S));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallQuestNullState, "Ashfall.Quest.NullStateFailsEveryTerm", AshfallTests::Flags)
bool FAshfallQuestNullState::RunTest(const FString& Parameters)
{
	TestFalse(TEXT("primer"), FAshfallQuestConditions::Evaluate(TEXT("primer"), nullptr));
	TestTrue(TEXT("!primer"), FAshfallQuestConditions::Evaluate(TEXT("!primer"), nullptr));
	TestTrue(TEXT("empty"), FAshfallQuestConditions::Evaluate(FString(), nullptr));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallQuestProblems, "Ashfall.Quest.ProblemsReportUnknownTerms", AshfallTests::Flags)
bool FAshfallQuestProblems::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("valid"), FAshfallQuestConditions::Problems(TEXT("order:order_steady_hands, !reported, flag:x, stage:Identify")).Num(), 0);
	TestEqual(TEXT("unknown key"), FAshfallQuestConditions::Problems(TEXT("weather:storm")).Num(), 1);
	TestEqual(TEXT("missing value"), FAshfallQuestConditions::Problems(TEXT("flag:, carry:")).Num(), 2);
	TestEqual(TEXT("bad stage"), FAshfallQuestConditions::Problems(TEXT("stage:Dancing")).Num(), 1);
	TestEqual(TEXT("key case"), FAshfallQuestConditions::Problems(TEXT("Primer")).Num(), 1);

	FAshfallNpcDefinition Mira;
	FString Error;
	if (FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::Fixture(TEXT("npc_mira.json")), Mira, Error))
	{
		for (const FAshfallDialogueEntry& Entry : Mira.Entries)
		{
			TestEqual(*FString::Printf(TEXT("Mira entry '%s'"), *Entry.Requires), FAshfallQuestConditions::Problems(Entry.Requires).Num(), 0);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallQuestMiraOpenings, "Ashfall.Quest.MiraOpensWithTheFirstMatchingEntry", AshfallTests::Flags)
bool FAshfallQuestMiraOpenings::RunTest(const FString& Parameters)
{
	FAshfallNpcDefinition Mira;
	FString Error;
	if (!FAshfallDataLoader::LoadNpcDefinitionFile(AshfallTests::Fixture(TEXT("npc_mira.json")), Mira, Error))
	{
		AddError(Error);
		return false;
	}
	AshfallQuestTests::FState S;
	TestEqual(TEXT("slice state greets"), FAshfallDialogueFlow::StartNode(Mira, &S), FString(TEXT("greeting")));

	S.Order = TEXT("order_nothing_off_the_shelf");
	TestEqual(TEXT("armour order"), FAshfallDialogueFlow::StartNode(Mira, &S), FString(TEXT("mira_no_armour")));
	S.Flags.Add(TEXT("mira_armour_told"));
	TestEqual(TEXT("told once"), FAshfallDialogueFlow::StartNode(Mira, &S), FString(TEXT("greeting")));

	S.Errands.Add(TEXT("errand_dock_manifest"), EAshfallOrderStage::Deliver);
	TestEqual(TEXT("errand without the manifest"), FAshfallDialogueFlow::StartNode(Mira, &S), FString(TEXT("greeting")));
	S.Items.Add(TEXT("dock_manifest"));
	TestEqual(TEXT("manifest first"), FAshfallDialogueFlow::StartNode(Mira, &S), FString(TEXT("manifest_take")));

	// An entry naming a node that does not exist is skipped.
	FAshfallNpcDefinition Broken = Mira;
	FAshfallDialogueEntry Missing;
	Missing.Node = TEXT("missing");
	Broken.Entries.Insert(Missing, 0);
	TestEqual(TEXT("missing node skipped"), FAshfallDialogueFlow::StartNode(Broken, &S), FString(TEXT("manifest_take")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallQuestChoices, "Ashfall.Quest.ChoicesFilterAndCap", AshfallTests::Flags)
bool FAshfallQuestChoices::RunTest(const FString& Parameters)
{
	FAshfallDialogueNode Node;
	for (int32 Index = 0; Index < 6; ++Index)
	{
		FAshfallDialogueChoice& Choice = Node.Choices.AddDefaulted_GetRef();
		Choice.Id = FString::Printf(TEXT("c%d"), Index);
		Choice.Requires = Index == 1 ? TEXT("flag:never") : FString();
	}
	AshfallQuestTests::FState S;
	const TArray<const FAshfallDialogueChoice*> Choices = FAshfallDialogueFlow::Choices(&Node, &S, 4);
	TestEqual(TEXT("capped at four"), Choices.Num(), 4);
	TestEqual(TEXT("first"), Choices[0]->Id, FString(TEXT("c0")));
	TestEqual(TEXT("hidden choice skipped"), Choices[1]->Id, FString(TEXT("c2")));
	TestEqual(TEXT("null node"), FAshfallDialogueFlow::Choices(nullptr, &S, 4).Num(), 0);
	return true;
}

#endif
