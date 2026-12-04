#include "Assembly/AshfallBenchSubsystem.h"

#include "Assembly/AshfallAssemblyBench.h"
#include "Assembly/AshfallBenchHooks.h"
#include "EngineUtils.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallSessionSubsystem.h"

FAshfallBenchHooks::FOpenForNpc FAshfallBenchHooks::OpenForNpc;
FAshfallBenchHooks::FQaCommand FAshfallBenchHooks::QaCommand;
FAshfallBenchHooks::FQaSnapshot FAshfallBenchHooks::QaSnapshot;

void UAshfallBenchSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	TWeakObjectPtr<UAshfallBenchSubsystem> Weak(this);
	FAshfallBenchHooks::OpenForNpc = [Weak](const UObject* Context, FName NpcId)
	{
		UAshfallBenchSubsystem* Self = Weak.Get();
		return Self && Context && Context->GetWorld() == Self->GetWorld() && Self->OpenForNpc(NpcId);
	};
	FAshfallBenchHooks::QaCommand = [Weak](const UObject* Context, const FString& Action, const TSharedPtr<FJsonObject>& Command, FString& OutError)
	{
		UAshfallBenchSubsystem* Self = Weak.Get();
		if (!Self) { OutError = TEXT("unavailable: No assembly bench in this world."); return true; }
		return Self->HandleQaCommand(Action, Command, OutError);
	};
	FAshfallBenchHooks::QaSnapshot = [Weak](const UObject* Context, const TSharedRef<FJsonObject>& Snapshot)
	{
		if (const UAshfallBenchSubsystem* Self = Weak.Get()) Self->AppendQaSnapshot(Snapshot);
	};
}

void UAshfallBenchSubsystem::Deinitialize()
{
	FAshfallBenchHooks::OpenForNpc = nullptr;
	FAshfallBenchHooks::QaCommand = nullptr;
	FAshfallBenchHooks::QaSnapshot = nullptr;
	Super::Deinitialize();
}

TArray<AAshfallAssemblyBench*> UAshfallBenchSubsystem::Benches() const
{
	TArray<AAshfallAssemblyBench*> Out;
	if (UWorld* World = GetWorld()) for (TActorIterator<AAshfallAssemblyBench> It(World); It; ++It) Out.Add(*It);
	return Out;
}

AAshfallAssemblyBench* UAshfallBenchSubsystem::OpenBench() const
{
	for (AAshfallAssemblyBench* B : Benches()) if (B->IsOpen()) return B;
	return nullptr;
}

bool UAshfallBenchSubsystem::OpenForRecipe(const FString& CraftRecipeId, bool bAllowDetached)
{
	for (AAshfallAssemblyBench* B : Benches()) if (B->RecipeCraftId() == CraftRecipeId) return B->OpenBench(bAllowDetached);
	return false;
}

bool UAshfallBenchSubsystem::OpenForNpc(FName NpcId)
{
	TArray<AAshfallAssemblyBench*> Mine;
	for (AAshfallAssemblyBench* B : Benches()) if (B->OwnerNpc == NpcId) Mine.Add(B);
	if (Mine.Num() == 0) return false;
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(this);
	const FAshfallCraftingModel* Crafting = Session ? Session->GetCore().Crafting() : nullptr;
	if (Crafting)
	{
		if (const FAshfallAssemblyTicket* T = Crafting->OpenTicket())
		{
			for (AAshfallAssemblyBench* B : Mine) if (B->RecipeCraftId() == T->RecipeId) return B->OpenBench(false);
			return false;   // the open job is on another NPC's bench
		}
		const FAshfallCraftRecipe* PinnedDef = Crafting->PinnedRecipe();
		const FString Pinned = PinnedDef ? PinnedDef->Id : FString();
		for (AAshfallAssemblyBench* B : Mine)
		{
			FString Why;
			if (B->RecipeCraftId() == Pinned && Crafting->CanBeginAssembly(Pinned, B->StationId(), Why)) return B->OpenBench(false);
		}
		for (AAshfallAssemblyBench* B : Mine)
		{
			FString Why;
			if (Crafting->CanBeginAssembly(B->RecipeCraftId(), B->StationId(), Why)) return B->OpenBench(false);
		}
	}
	return false;
}

bool UAshfallBenchSubsystem::HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Command, FString& OutError)
{
	if (!Action.StartsWith(TEXT("dev.assembly."))) return false;
	using namespace AshfallJson;
	AAshfallAssemblyBench* Open = OpenBench();
	auto Number = [&](const TCHAR* Key, float Fallback) { double V = 0; return Command.IsValid() && Command->TryGetNumberField(Key, V) ? FMath::Clamp((float)V, 0.f, 1.f) : Fallback; };
	if (Action == TEXT("dev.assembly.state")) return true;
	if (Action == TEXT("dev.assembly.open"))
	{
		if (Open) { OutError = TEXT("invalid_state: The bench is already open."); return true; }
		const FString Which = GetString(Command, TEXT("bench"), TEXT("Steady Hands bench"));
		AAshfallAssemblyBench* B = nullptr;
		for (AAshfallAssemblyBench* X : Benches()) if (X->InstancePath == Which || X->RecipeCraftId() == Which) B = X;
		if (!B) { OutError = TEXT("unavailable: No workbench ") + Which + TEXT("."); return true; }
		// firstBuild: true/false forces Brann's first-build help on/off for this sitting (Unity FirstBuildOverride); absent = the game decides
		bool bFirst = false;
		if (B->EnsureLoaded() && B->GetSession())
		{
			if (Command.IsValid() && Command->TryGetBoolField(TEXT("firstBuild"), bFirst)) B->GetSession()->FirstBuildOverride = bFirst;
			else B->GetSession()->FirstBuildOverride.Reset();
		}
		if (!B->OpenBench(GetBool(Command, TEXT("force")))) OutError = TEXT("refused: ") + (B->GetSession() ? B->GetSession()->LastNotice() : FString());
		return true;
	}
	if (Action == TEXT("dev.assembly.close"))
	{
		if (!Open) { OutError = TEXT("invalid_state: The bench is not open."); return true; }
		Open->CloseBench(true);
		return true;
	}
	if (!Open) { OutError = TEXT("invalid_state: Open the bench first (dev.assembly.open)."); return true; }
	FAshfallAssemblySession* S = Open->GetSession();
	const FString Step = GetString(Command, TEXT("step")), Key = GetString(Command, TEXT("key")), Kind = GetString(Command, TEXT("kind"));
	if (Action == TEXT("dev.assembly.complete")) { if (!S->DevComplete(Step, Key, Number(TEXT("precision"), 1))) OutError = TEXT("not_open: That step or action is not open now."); return true; }
	if (Action == TEXT("dev.assembly.fault")) { if (Kind.IsEmpty() || !S->DevFault(Step, Kind)) OutError = TEXT("invalid_argument: Give step and kind."); return true; }
	if (Action == TEXT("dev.assembly.grant"))
	{
		const TArray<FString> Stages = GetStringArray(Command, TEXT("stages"));
		if (Stages.Num() == 0) { OutError = TEXT("invalid_argument: Give stages: [\"s2\", ...]."); return true; }
		if (S->DevGrant(Stages, Number(TEXT("precision"), 1)) <= 0) OutError = TEXT("nothing: No step of those stages was left to grant.");
		return true;
	}
	if (Action == TEXT("dev.assembly.finish"))
	{
		float Score = Number(TEXT("score"), -1);
		if (Score < 0)
		{
			const FString Q = GetString(Command, TEXT("quality"));
			const FAshfallAssemblyQualityRules& R = S->Recipe().Quality;
			Score = Q == TEXT("Rough") ? R.Rough - .15f : Q == TEXT("Fine") ? FMath::Min(1.f, R.Fine + .1f) : (R.Rough + R.Fine) * .5f;
		}
		if (!S->DevFinish(Score)) OutError = TEXT("refused: The job could not be finished.");
		return true;
	}
	if (Action == TEXT("dev.assembly.abandon")) { S->Abandon(); return true; }
	if (Action == TEXT("dev.assembly.shot")) { if (!Open->DevShot(GetString(Command, TEXT("shot")))) OutError = TEXT("unknown_shot: No cam_bench_ camera of that name."); return true; }
	if (Action == TEXT("dev.assembly.hint")) { S->Hint(FMath::Clamp(GetInt(Command, TEXT("level"), 3), 1, 3)); return true; }
	OutError = TEXT("unknown_action: Unknown assembly operation.");
	return true;
}

void UAshfallBenchSubsystem::AppendQaSnapshot(const TSharedRef<FJsonObject>& Snapshot) const
{
	AAshfallAssemblyBench* Open = OpenBench();
	if (!Open)
	{
		// closed: the Steady Hands bench (or the first) reports its last notice and result
		const TArray<AAshfallAssemblyBench*> All = Benches();
		AAshfallAssemblyBench* Main = nullptr;
		for (AAshfallAssemblyBench* B : All) if (B->InstancePath == TEXT("Steady Hands bench")) Main = B;
		if (!Main && All.Num()) Main = All[0];
		if (Main) Snapshot->SetObjectField(TEXT("assembly"), Main->QaSnapshot());
		else { const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>(); O->SetBoolField(TEXT("available"), false); Snapshot->SetObjectField(TEXT("assembly"), O); }
		return;
	}
	Snapshot->SetObjectField(TEXT("assembly"), Open->QaSnapshot());
}
