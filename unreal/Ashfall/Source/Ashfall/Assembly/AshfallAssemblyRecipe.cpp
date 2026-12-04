#include "Assembly/AshfallAssemblyRecipe.h"

#include "Game/AshfallJson.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static const TCHAR* const VerbNames[] = { TEXT("Seat"), TEXT("Turn"), TEXT("Path"), TEXT("Window"), TEXT("Wipe"), TEXT("Point"), TEXT("Flick") };
static const TCHAR* const StateNames[] = { TEXT("Locked"), TEXT("Available"), TEXT("Active"), TEXT("Done"), TEXT("Dormant") };

const TCHAR* LexToString(EAshfallAssemblyVerb Verb) { return VerbNames[(int32)Verb]; }
const TCHAR* LexToString(EAshfallAssemblyStepState State) { return StateNames[(int32)State]; }
bool LexFromString(EAshfallAssemblyVerb& Out, const FString& Text)
{
	for (int32 i = 0; i < UE_ARRAY_COUNT(VerbNames); ++i)
		if (Text.Equals(VerbNames[i], ESearchCase::IgnoreCase) || Text == FString::FromInt(i)) { Out = (EAshfallAssemblyVerb)i; return true; }
	return false;
}

namespace
{
	using namespace AshfallJson;

	float Num(const TSharedPtr<FJsonObject>& O, const TCHAR* F, float D) { return (float)GetNumber(O, F, D); }

	FAshfallAssemblyFaultDef ReadFault(const TSharedPtr<FJsonObject>& O)
	{
		FAshfallAssemblyFaultDef F;
		F.Kind = GetString(O, TEXT("kind"));
		F.When = GetString(O, TEXT("when"));
		F.Penalty = Num(O, TEXT("penalty"), .02f);
		F.After = GetInt(O, TEXT("after"), 1);
		F.Recovery = GetString(O, TEXT("recovery"));
		F.Effects = GetStringArray(O, TEXT("effects"));
		F.bBlocks = GetBool(O, TEXT("blocks"));
		return F;
	}

	FAshfallAssemblyActionDef ReadAction(const TSharedPtr<FJsonObject>& O)
	{
		FAshfallAssemblyActionDef A;
		A.Key = GetString(O, TEXT("key"));
		FString Verb;
		if (O->TryGetStringField(TEXT("verb"), Verb)) LexFromString(A.Verb, Verb);
		else A.Verb = (EAshfallAssemblyVerb)FMath::Clamp(GetInt(O, TEXT("verb"), 0), 0, 6);
		A.Mode = GetString(O, TEXT("mode"));
		A.Part = GetString(O, TEXT("part"));
		A.Tool = GetString(O, TEXT("tool"));
		A.ToolMode = GetString(O, TEXT("toolMode"));
		A.Target = GetString(O, TEXT("target"));
		A.Targets = GetStringArray(O, TEXT("targets"));
		A.Count = GetInt(O, TEXT("count"), 1);
		A.Turns = Num(O, TEXT("turns"), 0);
		A.Gain = Num(O, TEXT("gain"), 1);
		A.Lo = Num(O, TEXT("lo"), 0);
		A.Hi = Num(O, TEXT("hi"), 0);
		A.Rate = Num(O, TEXT("rate"), 1);
		A.Seconds = Num(O, TEXT("seconds"), 0);
		A.TolMm = Num(O, TEXT("tolMm"), 0);
		A.TolDeg = Num(O, TEXT("tolDeg"), 0);
		A.Swivel = GetString(O, TEXT("swivel"));
		A.Ahead = Num(O, TEXT("ahead"), 0);
		A.Drive = GetString(O, TEXT("drive"));
		A.From = Num(O, TEXT("from"), 0);
		A.To = Num(O, TEXT("to"), 1);
		A.bKeepHold = GetBool(O, TEXT("keepHold"));
		A.bNoSpin = GetBool(O, TEXT("noSpin"));
		A.Shot = GetString(O, TEXT("shot"));
		A.Through = GetStringArray(O, TEXT("through"));
		A.Line = GetString(O, TEXT("line"));
		A.Weight = Num(O, TEXT("weight"), 1);
		const TArray<TSharedPtr<FJsonValue>>* After = nullptr;
		if (O->TryGetArrayField(TEXT("after"), After)) A.After = GetStringArray(O, TEXT("after"));
		A.Effects = GetStringArray(O, TEXT("effects"));
		for (const TSharedPtr<FJsonObject>& F : GetObjectArray(O, TEXT("faults"))) A.Faults.Add(ReadFault(F));
		A.Audio = GetString(O, TEXT("audio"));
		A.Loop = GetString(O, TEXT("loop"));
		A.Done = GetString(O, TEXT("done"));
		return A;
	}

	FAshfallAssemblyStepDef ReadStep(const TSharedPtr<FJsonObject>& O)
	{
		FAshfallAssemblyStepDef S;
		S.Id = GetString(O, TEXT("id"));
		S.Label = GetString(O, TEXT("label"));
		S.bOptional = GetBool(O, TEXT("optional"));
		S.bRecovery = GetBool(O, TEXT("recovery"));
		S.bFree = GetBool(O, TEXT("free"));
		S.Requires = GetStringArray(O, TEXT("requires"));
		S.Replaces = GetStringArray(O, TEXT("replaces"));
		S.Spends = GetStringArray(O, TEXT("spends"));
		S.Shot = GetString(O, TEXT("shot"));
		S.Effects = GetStringArray(O, TEXT("effects"));
		S.bOnLeave = GetBool(O, TEXT("onLeave"));
		for (const TSharedPtr<FJsonObject>& A : GetObjectArray(O, TEXT("actions"))) S.Actions.Add(ReadAction(A));
		return S;
	}
}

bool FAshfallAssemblyRecipeData::FromJsonObject(const TSharedPtr<FJsonObject>& Root, FAshfallAssemblyRecipeData& Out, FString& OutError)
{
	if (!Root.IsValid()) { OutError = TEXT("Empty assembly recipe JSON"); return false; }
	// port/data/assembly/<id>.json wraps the AssemblyRecipe asset: {schema, source, data: {...}, sourceHash, openingJob}
	const TSharedPtr<FJsonObject> Wrapped = GetObject(Root, TEXT("data"));
	const TSharedPtr<FJsonObject> O = Wrapped.IsValid() ? Wrapped : Root;
	Out = FAshfallAssemblyRecipeData();
	Out.Id = GetString(O, TEXT("id"));
	Out.CraftRecipeId = GetString(O, TEXT("craftRecipeId"));
	Out.ModItemId = GetString(O, TEXT("modItemId"));
	Out.WeaponId = GetString(O, TEXT("weaponId"));
	Out.TestReach = Num(O, TEXT("testReach"), 0);
	Out.TestSide = Num(O, TEXT("testSide"), 0);
	Out.TestLow = Num(O, TEXT("testLow"), 0);
	Out.StartingEffects = GetStringArray(O, TEXT("startingEffects"));
	for (const TSharedPtr<FJsonObject>& St : GetObjectArray(O, TEXT("stages")))
	{
		FAshfallAssemblyStageDef Stage;
		Stage.Id = GetString(St, TEXT("id"));
		Stage.Label = GetString(St, TEXT("label"));
		Stage.Shot = GetString(St, TEXT("shot"), TEXT("work"));
		for (const TSharedPtr<FJsonObject>& S : GetObjectArray(St, TEXT("steps"))) Stage.Steps.Add(ReadStep(S));
		Out.Stages.Add(MoveTemp(Stage));
	}
	if (const TSharedPtr<FJsonObject> Q = GetObject(O, TEXT("quality")))
	{
		Out.Quality.Rough = Num(Q, TEXT("rough"), .55f);
		Out.Quality.Fine = Num(Q, TEXT("fine"), .85f);
		Out.Quality.FaultPenalty = Num(Q, TEXT("faultPenalty"), .02f);
		Out.Quality.MaxPenalty = Num(Q, TEXT("maxPenalty"), .5f);
		Out.Quality.ReplacedPrecision = Num(Q, TEXT("replacedPrecision"), .35f);
	}
	for (const TSharedPtr<FJsonObject>& B : GetObjectArray(O, TEXT("byproducts")))
		Out.Byproducts.Add(FAshfallItemStack(FName(*GetString(B, TEXT("itemId"))), GetInt(B, TEXT("quantity"), 1)));
	for (const TSharedPtr<FJsonObject>& W : GetObjectArray(O, TEXT("waits")))
		Out.Waits.Add({ GetString(W, TEXT("stage")), GetStringArray(W, TEXT("parts")) });
	for (const TSharedPtr<FJsonObject>& H : GetObjectArray(O, TEXT("firstBuild")))
		Out.FirstBuild.Add({ GetString(H, TEXT("step")), GetString(H, TEXT("caption")) });
	// the asset's opening job is a TextAsset path (Assets/.../SteadyHandsFieldFit.json), exported to port/data/assembly/text/
	FString Opening = GetString(Root, TEXT("openingJob"));
	if (Opening.Contains(TEXT("/"))) Opening = TEXT("text/") + FPaths::GetBaseFilename(Opening);
	Out.OpeningJob = Opening;
	Out.Normalise();
	return true;
}

bool FAshfallAssemblyRecipeData::FromJson(const FString& Text, FAshfallAssemblyRecipeData& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::ParseObject(Text, Object, OutError)) return false;
	return FromJsonObject(Object, Out, OutError);
}

bool FAshfallAssemblyRecipeData::LoadFile(const FString& Path, FAshfallAssemblyRecipeData& Out, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::LoadObjectFile(Path, Object, OutError)) return false;
	return FromJsonObject(Object, Out, OutError);
}

FString FAshfallAssemblyRecipeData::DataPath(const FString& RecipeId)
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json/assembly"), RecipeId + TEXT(".json"));
}

void FAshfallAssemblyRecipeData::Normalise()
{
	for (FAshfallAssemblyStageDef& Stage : Stages)
		for (FAshfallAssemblyStepDef& Step : Stage.Steps)
			for (int32 i = 0; i < Step.Actions.Num(); ++i)
			{
				FAshfallAssemblyActionDef& A = Step.Actions[i];
				if (A.Key.IsEmpty()) A.Key = FString::Printf(TEXT("a%d"), i + 1);
				if (!A.After.IsSet())
				{
					TArray<FString> Chain;
					if (!Step.bFree && i > 0) Chain.Add(Step.Actions[i - 1].Key);
					A.After = MoveTemp(Chain);
				}
				if (A.Count < 1) A.Count = 1;
			}
}

TArray<const FAshfallAssemblyStepDef*> FAshfallAssemblyRecipeData::Steps() const
{
	TArray<const FAshfallAssemblyStepDef*> Out;
	for (const FAshfallAssemblyStageDef& Stage : Stages) for (const FAshfallAssemblyStepDef& Step : Stage.Steps) Out.Add(&Step);
	return Out;
}

const FAshfallAssemblyStepDef* FAshfallAssemblyRecipeData::FindStep(const FString& StepId) const
{
	for (const FAshfallAssemblyStageDef& Stage : Stages) for (const FAshfallAssemblyStepDef& Step : Stage.Steps) if (Step.Id == StepId) return &Step;
	return nullptr;
}

int32 FAshfallAssemblyRecipeData::StageIndexOf(const FString& StageId) const
{
	return Stages.IndexOfByPredicate([&](const FAshfallAssemblyStageDef& S) { return S.Id == StageId; });
}

FString FAshfallAssemblyRecipeData::EffectBody(const FString& Effect)
{
	if (Effect.StartsWith(TEXT("@")))
	{
		int32 Colon = INDEX_NONE;
		if (Effect.FindChar(TEXT(':'), Colon) && Colon > 0) return Effect.Mid(Colon + 1);
	}
	return Effect;
}

static void Driven(const FString& InEffect, TSet<FString>& Ids)
{
	const FString Effect = FAshfallAssemblyRecipeData::EffectBody(InEffect);
	if (Effect.IsEmpty() || !Effect.StartsWith(TEXT("~"))) return;
	int32 Eq = INDEX_NONE;
	Effect.FindChar(TEXT('='), Eq);
	Ids.Add((Eq > 0 ? Effect.Mid(1, Eq - 1) : Effect.Mid(1)).TrimStartAndEnd());
}

TSet<FString> FAshfallAssemblyRecipeData::WipesDriven() const
{
	TSet<FString> Ids;
	for (const FAshfallAssemblyStepDef* St : Steps())
	{
		for (const FString& E : St->Effects) Driven(E, Ids);
		for (const FAshfallAssemblyActionDef& A : St->Actions)
		{
			if (A.Verb == EAshfallAssemblyVerb::Wipe && !A.Target.IsEmpty()) Ids.Add(A.Target);
			for (const FString& E : A.Effects) Driven(E, Ids);
			for (const FAshfallAssemblyFaultDef& F : A.Faults) for (const FString& E : F.Effects) Driven(E, Ids);
		}
	}
	return Ids;
}

TArray<FString> FAshfallAssemblyRecipeData::Validate() const
{
	TArray<FString> Problems;
	TSet<FString> Ids, StageIds;
	for (const FAshfallAssemblyStageDef& Stage : Stages)
	{
		bool bDup = false;
		StageIds.Add(Stage.Id, &bDup);
		if (Stage.Id.IsEmpty() || bDup) Problems.Add(TEXT("stage id missing or repeated: ") + Stage.Id);
		for (const FAshfallAssemblyStepDef& Step : Stage.Steps)
		{
			bool bDupStep = false;
			Ids.Add(Step.Id, &bDupStep);
			if (Step.Id.IsEmpty() || bDupStep) Problems.Add(TEXT("step id missing or repeated: ") + Step.Id);
			TSet<FString> Keys;
			for (const FAshfallAssemblyActionDef& A : Step.Actions)
			{
				bool bDupKey = false;
				Keys.Add(A.Key, &bDupKey);
				if (bDupKey) Problems.Add(Step.Id + TEXT(": action key repeated: ") + A.Key);
			}
			for (const FAshfallAssemblyActionDef& A : Step.Actions)
				for (const FString& K : A.AfterKeys())
					if (!Keys.Contains(K)) Problems.Add(FString::Printf(TEXT("%s:%s waits for unknown action %s"), *Step.Id, *A.Key, *K));
		}
	}
	TMap<FString, int32> StageOf;
	TMap<FString, const FAshfallAssemblyStepDef*> Defs;
	for (int32 i = 0; i < Stages.Num(); ++i) for (const FAshfallAssemblyStepDef& Step : Stages[i].Steps) { StageOf.Add(Step.Id, i); Defs.Add(Step.Id, &Step); }
	for (const FAshfallAssemblyStepDef* Step : Steps())
	{
		for (const FString& R : Step->Requires)
		{
			if (!Defs.Contains(R)) { Problems.Add(Step->Id + TEXT(" requires unknown step ") + R); continue; }
			if (StageOf[R] > StageOf[Step->Id]) Problems.Add(Step->Id + TEXT(" requires ") + R + TEXT(", which is in a later stage"));
		}
		for (const FAshfallAssemblyActionDef& A : Step->Actions)
			for (const FAshfallAssemblyFaultDef& F : A.Faults)
			{
				if (F.Kind.IsEmpty()) Problems.Add(FString::Printf(TEXT("%s:%s has a fault without a kind"), *Step->Id, *A.Key));
				if (F.Recovery.IsEmpty()) continue;
				const FAshfallAssemblyStepDef* const* Rec = Defs.Find(F.Recovery);
				if (!Rec) Problems.Add(FString::Printf(TEXT("%s:%s fault %s names unknown recovery %s"), *Step->Id, *A.Key, *F.Kind, *F.Recovery));
				else if (!(*Rec)->bRecovery) Problems.Add(FString::Printf(TEXT("%s:%s fault %s: %s is not marked recovery"), *Step->Id, *A.Key, *F.Kind, *F.Recovery));
				else if (StageOf[F.Recovery] < StageOf[Step->Id]) Problems.Add(F.Recovery + TEXT(" recovers ") + Step->Id + TEXT(" but sits in an earlier stage"));
			}
		for (const FString& Rep : Step->Replaces)
		{
			int32 Colon = INDEX_NONE;
			const bool bHas = Rep.FindChar(TEXT(':'), Colon);
			const FString Sid = bHas ? Rep.Left(Colon) : Rep;
			const FAshfallAssemblyStepDef* const* Origin = Defs.Find(Sid);
			if (!Origin || !bHas || !(*Origin)->Action(Rep.Mid(Colon + 1))) Problems.Add(Step->Id + TEXT(" replaces unknown action ") + Rep);
			else if (StageOf[Sid] != StageOf[Step->Id]) Problems.Add(Step->Id + TEXT(" replaces ") + Rep + TEXT(" from another stage (the stage could never finish)"));
		}
		if (Step->bRecovery && Step->Actions.Num() == 0) Problems.Add(Step->Id + TEXT(" is a recovery step with nothing to do"));
	}
	// cycles in the requirement graph
	TMap<FString, int32> Mark;
	TFunction<bool(const FString&)> Visit = [&](const FString& StepId) -> bool
	{
		const FAshfallAssemblyStepDef* const* D = Defs.Find(StepId);
		if (!D) return false;
		const int32 M = Mark.FindRef(StepId);
		if (M == 2) return false;
		if (M == 1) return true;
		Mark.Add(StepId, 1);
		for (const FString& R : (*D)->Requires) if (Visit(R)) return true;
		Mark.Add(StepId, 2);
		return false;
	};
	for (const FString& Sid : Ids) if (Visit(Sid)) { Problems.Add(TEXT("requirement cycle through ") + Sid); break; }
	for (const FAshfallAssemblyWaitDef& W : Waits) if (!StageIds.Contains(W.Stage)) Problems.Add(TEXT("waits names unknown stage ") + W.Stage);
	for (const FAshfallAssemblyHelpDef& H : FirstBuild)
	{
		const FAshfallAssemblyStepDef* const* St = Defs.Find(H.Step);
		if (!St) { Problems.Add(TEXT("firstBuild names unknown step ") + H.Step); continue; }
		if ((*St)->bRecovery || (*St)->bOptional || (*St)->bOnLeave) Problems.Add(TEXT("firstBuild step ") + H.Step + TEXT(" is a recovery, optional or leaving step"));
	}
	return Problems;
}
