// A bench job as plain data: stages of steps of actions, faults, recoveries, waits and first-build help. Translation of
// Unity Scripts/Assembly/AssemblyRecipe.cs (AssemblyRecipeData and its parts). JSON field names are the C# field names
// (port/data/assembly/<id>.json from the world agent's exporter, wrapped in "data"). Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Game/AshfallLootBook.h"

/** The seven input archetypes of the bench (DESIGN.md section 6). */
enum class EAshfallAssemblyVerb : uint8 { Seat, Turn, Path, Window, Wipe, Point, Flick };
/** Locked -> Available -> Active -> Done; a recovery step is Dormant until a fault calls for it. */
enum class EAshfallAssemblyStepState : uint8 { Locked, Available, Active, Done, Dormant };

ASHFALL_API const TCHAR* LexToString(EAshfallAssemblyVerb Verb);
ASHFALL_API bool LexFromString(EAshfallAssemblyVerb& Out, const FString& Text);
ASHFALL_API const TCHAR* LexToString(EAshfallAssemblyStepState State);

/** C# AssemblyFaultDef. `When`: "", "blocked", "mode", "under", "fast", "misaligned", "poor:STEP", "wrong:PART". */
struct ASHFALL_API FAshfallAssemblyFaultDef
{
	FString Kind;
	FString When;
	float Penalty = .02f;
	int32 After = 1;
	FString Recovery;
	TArray<FString> Effects;
	bool bBlocks = false;
};

/** C# AssemblyActionDef. */
struct ASHFALL_API FAshfallAssemblyActionDef
{
	FString Key;
	EAshfallAssemblyVerb Verb = EAshfallAssemblyVerb::Seat;
	FString Mode, Part, Tool, ToolMode, Target;
	TArray<FString> Targets;
	int32 Count = 1;
	float Turns = 0.f, Gain = 1.f, Lo = 0.f, Hi = 0.f, Rate = 1.f, Seconds = 0.f, TolMm = 0.f, TolDeg = 0.f;
	FString Swivel;
	float Ahead = 0.f;
	FString Drive;
	float From = 0.f, To = 1.f;
	bool bKeepHold = false, bNoSpin = false;
	FString Shot;
	TArray<FString> Through;
	FString Line;
	float Weight = 1.f;
	/** Unset = the action before this one (C# null); set and empty = none. Normalise fills it. */
	TOptional<TArray<FString>> After;
	TArray<FString> Effects;
	TArray<FAshfallAssemblyFaultDef> Faults;
	FString Audio, Loop, Done;

	const TArray<FString>& AfterKeys() const { static const TArray<FString> None; return After.IsSet() ? After.GetValue() : None; }
	const FAshfallAssemblyFaultDef* Fault(const FString& InKind) const { return Faults.FindByPredicate([&](const FAshfallAssemblyFaultDef& F) { return F.Kind == InKind; }); }
};

/** C# AssemblyStepDef. */
struct ASHFALL_API FAshfallAssemblyStepDef
{
	FString Id, Label;
	bool bOptional = false, bRecovery = false, bFree = false;
	TArray<FString> Requires, Replaces, Spends;
	FString Shot;
	TArray<FString> Effects;
	bool bOnLeave = false;
	TArray<FAshfallAssemblyActionDef> Actions;

	const FAshfallAssemblyActionDef* Action(const FString& Key) const { return Actions.FindByPredicate([&](const FAshfallAssemblyActionDef& A) { return A.Key == Key; }); }
};

struct ASHFALL_API FAshfallAssemblyStageDef
{
	FString Id, Label;
	FString Shot = TEXT("work");
	TArray<FAshfallAssemblyStepDef> Steps;
};

/** Parts that stand for inputs of a later stage (C# AssemblyWaitDef). */
struct ASHFALL_API FAshfallAssemblyWaitDef
{
	FString Stage;
	TArray<FString> Parts;
};

/** A step Brann does on the first build (C# AssemblyHelpDef). */
struct ASHFALL_API FAshfallAssemblyHelpDef
{
	FString Step;
	FString Caption;
};

struct ASHFALL_API FAshfallAssemblyQualityRules
{
	float Rough = .55f;
	float Fine = .85f;
	float FaultPenalty = .02f;
	float MaxPenalty = .5f;
	float ReplacedPrecision = .35f;
};

/** C# AssemblyRecipeData. */
struct ASHFALL_API FAshfallAssemblyRecipeData
{
	FString Id, CraftRecipeId, ModItemId, WeaponId;
	float TestReach = 0.f, TestSide = 0.f, TestLow = 0.f;
	TArray<FString> StartingEffects;
	TArray<FAshfallAssemblyStageDef> Stages;
	FAshfallAssemblyQualityRules Quality;
	TArray<FAshfallItemStack> Byproducts;
	TArray<FAshfallAssemblyWaitDef> Waits;
	TArray<FAshfallAssemblyHelpDef> FirstBuild;
	/** DataPath key of the shorter recipe for the first build (C# AssemblyRecipe.openingJob): "text/SteadyHandsFieldFit"; empty = none. */
	FString OpeningJob;

	static bool FromJson(const FString& Text, FAshfallAssemblyRecipeData& Out, FString& OutError);
	static bool FromJsonObject(const TSharedPtr<FJsonObject>& Object, FAshfallAssemblyRecipeData& Out, FString& OutError);
	static bool LoadFile(const FString& Path, FAshfallAssemblyRecipeData& Out, FString& OutError);
	/** Content/Ashfall/Data/Json/assembly/<id>.json (port/data/assembly, copied by the importer's data step). */
	static FString DataPath(const FString& RecipeId);

	/** Fills defaults the JSON may leave out (keys a1.., default `after` chains, count >= 1). */
	void Normalise();
	/** Problems in the table (duplicate ids, unknown references, cycles). Empty = sound. */
	TArray<FString> Validate() const;
	/** Every step in table order. */
	TArray<const FAshfallAssemblyStepDef*> Steps() const;
	const FAshfallAssemblyStepDef* FindStep(const FString& StepId) const;
	int32 StageIndexOf(const FString& StageId) const;
	/** The wipes the job changes (a Wipe action's target, or an effect "~id"). */
	TSet<FString> WipesDriven() const;

	/** "@mark:effect" -> "effect" (C# AssemblyBench.EffectBody). */
	static FString EffectBody(const FString& Effect);
};
