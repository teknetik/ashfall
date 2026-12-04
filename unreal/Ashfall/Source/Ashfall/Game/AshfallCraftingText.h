// Player-facing words for crafting results. Translation of Unity Scripts/Crafting/CraftingText.cs. Names come from the
// catalogs; reason codes never reach the screen. Numbers follow the C# custom formats ("0.#", "0.00", "0", "0%"),
// invariant culture, rounding half away from zero. NpcName (needs the session's colonists) stays with the session.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallCraftingCatalog.h"

class FAshfallCraftingModel;
class FAshfallWeaponLoadout;
struct FAshfallCraftAward;

struct ASHFALL_API FAshfallCraftingText
{
	static const TCHAR* WorkbenchName;   // "Salvage workbench"
	static const TCHAR* Workbench;       // "the workbench at Salvage"
	static const TCHAR* OnBenchLabel;    // "On Brann's bench"

	static FString InputName(const FAshfallCraftingModel* Model, const FAshfallCraftIngredient& Input);
	static FString ToolName(const FAshfallCraftingModel* Model, const FString& Tool);
	static FString ToolHint(const FAshfallCraftingModel* Model, const TArray<FString>& Missing);
	static FString ToolLine(const FAshfallCraftingModel* Model, const FString& Tool, const FString& StationId);
	/** " +12 XP · Engineering +1." (leading space) or empty. */
	static FString AwardText(const FAshfallCraftingModel* Model, const FAshfallCraftAward* Award);
	static FString ItemName(const FAshfallCraftingModel* Model, FName Id);
	/** "2 × Micro Capacitor, 3 × Any tier-one nanites": only the lines still short. */
	static FString Shortfall(const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* Recipe, bool bStartOnly = false);
	/** "Any servo 0/1, Scrap Alloy 1/2". */
	static FString WaitingText(const FAshfallCraftingModel* Model, const TArray<FAshfallCraftIngredient>& Inputs);
	/** "8 s", "1:05" (whole seconds, rounded up). */
	static FString Duration(float Seconds);
	static FString ConditionReason(const FString& Code, const FAshfallCraftingModel* Model, const FAshfallWeaponLoadout* Loadout = nullptr);
	static FString Condition(const FAshfallWeaponLoadout* Loadout, const FAshfallCraftingModel* Model);
	static FString OverhaulCost(const FAshfallCraftingModel* Model);
	static FString Reason(const FString& Code, const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* Recipe = nullptr, FName ItemId = NAME_None);
	static FString QualityName(EAshfallCraftQuality Q);
	static FString WithQuality(const FAshfallCraftingModel* Model, FName ItemId, EAshfallCraftQuality Q, bool bAlways = false);
	static FString FittedName(const FAshfallCraftingModel* Model, const FAshfallWeaponLoadout* Loadout, const FString& Slot);
	/** "Schematic discovered: Charge Cell Core." / "Schematics discovered: A, B." / empty. */
	static FString Discovered(const TArray<const FAshfallCraftRecipe*>& Recipes);
	static FString FormatStat(const FAshfallStatLabel* Label, float Value);
	/** "+6.8", "−7"; empty when unchanged. */
	static FString FormatDelta(const FAshfallStatLabel* Label, float Delta);
	static bool Improves(const FAshfallStatLabel* Label, float Delta);
	/** "Recoil 38 → 31 · Damage 34 → 40.8" with each change kept on one line. */
	static FString StatChanges(const FAshfallCraftingCatalog& Data, const FAshfallWeaponStats& Before, const FAshfallWeaponStats& After);
	/** Spaces become no-break spaces and "/" a division slash. */
	static FString NoBreak(const FString& Text);
	/** C# custom numeric format of a float ("0", "0.#", "0.00", "0.###", "00", "0%"), invariant culture. */
	static FString FormatNumber(float Value, const FString& Format);

private:
	static FString WeaponOnBench(const FAshfallCraftingModel* Model, FName Id);
};
