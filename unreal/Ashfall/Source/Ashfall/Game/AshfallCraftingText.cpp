#include "Game/AshfallCraftingText.h"

#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallWeaponLoadout.h"

const TCHAR* FAshfallCraftingText::WorkbenchName = TEXT("Salvage workbench");
const TCHAR* FAshfallCraftingText::Workbench = TEXT("the workbench at Salvage");
const TCHAR* FAshfallCraftingText::OnBenchLabel = TEXT("On Brann's bench");

namespace AshfallText
{
	static const TCHAR* Times = TEXT("×");
	static const TCHAR* Dot = TEXT(" · ");

	static bool Same(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); }

	/** Float to its shortest round-trip decimal (C# formats the float, not its double widening). */
	static double Decimal(float Value)
	{
		return FCString::Atod(*FString::Printf(TEXT("%.9g"), double(Value)));
	}
}

FString FAshfallCraftingText::FormatNumber(float Value, const FString& Format)
{
	const FString Pattern = Format.IsEmpty() ? FString(TEXT("0.#")) : Format;
	double V = AshfallText::Decimal(Value);
	FString Prefix, Suffix, Number;
	// Split into literal prefix, the digit pattern and literal suffix ("0%", "0.0°").
	int32 First = INDEX_NONE, Last = INDEX_NONE;
	for (int32 Index = 0; Index < Pattern.Len(); ++Index)
	{
		const TCHAR C = Pattern[Index];
		if (C == '0' || C == '#' || C == '.')
		{
			if (First == INDEX_NONE) First = Index;
			Last = Index;
		}
	}
	if (First == INDEX_NONE)
	{
		return Pattern;
	}
	Prefix = Pattern.Left(First);
	Number = Pattern.Mid(First, Last - First + 1);
	Suffix = Pattern.Mid(Last + 1);
	if (Pattern.Contains(TEXT("%")))
	{
		V *= 100.0;
	}
	int32 Dot = INDEX_NONE;
	Number.FindChar('.', Dot);
	const FString IntPart = Dot == INDEX_NONE ? Number : Number.Left(Dot);
	const FString FracPart = Dot == INDEX_NONE ? FString() : Number.Mid(Dot + 1);
	int32 MinInt = 0;
	for (const TCHAR C : IntPart) if (C == '0') MinInt++;
	int32 MinFrac = 0, MaxFrac = 0;
	for (const TCHAR C : FracPart)
	{
		if (C == '0') { MinFrac = MaxFrac + 1; }
		if (C == '0' || C == '#') { MaxFrac++; }
	}
	const bool bNegative = V < 0;
	double Scale = 1.0;
	for (int32 Index = 0; Index < MaxFrac; ++Index) Scale *= 10.0;
	// Half away from zero; the small bias absorbs binary noise in the scaled value (2.675 -> 2.68 as in .NET).
	const double Units = FMath::FloorToDouble(FMath::Abs(V) * Scale + 0.5 + 1e-9);
	const uint64 Whole = uint64(Units / Scale + 1e-9);
	uint64 Frac = uint64(Units - double(Whole) * Scale + 0.5);
	FString IntText = Whole == 0 && MinInt == 0 ? FString() : FString::Printf(TEXT("%llu"), (unsigned long long)Whole);
	while (IntText.Len() < MinInt) IntText = TEXT("0") + IntText;
	FString FracText;
	if (MaxFrac > 0)
	{
		FracText = FString::Printf(TEXT("%llu"), (unsigned long long)Frac);
		while (FracText.Len() < MaxFrac) FracText = TEXT("0") + FracText;
		while (FracText.Len() > MinFrac && FracText.EndsWith(TEXT("0")))
		{
			FracText.LeftChopInline(1);
		}
	}
	if (IntText.IsEmpty() && FracText.IsEmpty())
	{
		IntText = TEXT("0");
	}
	FString Text = IntText + (FracText.IsEmpty() ? FString() : TEXT(".") + FracText);
	const bool bZero = Units == 0;
	return Prefix + (bNegative && !bZero ? TEXT("-") : TEXT("")) + Text + Suffix;
}

FString FAshfallCraftingText::InputName(const FAshfallCraftingModel* Model, const FAshfallCraftIngredient& Input)
{
	if (Input.IsItem())
	{
		const FAshfallItemSpec* Item = Model ? Model->Item(Input.ItemName()) : nullptr;
		return Item ? Item->Name : Input.Id;
	}
	return Model ? Model->Data().TagName(Input.Id) : Input.Id;
}

FString FAshfallCraftingText::ToolName(const FAshfallCraftingModel* Model, const FString& Tool)
{
	const FAshfallItemSpec* Item = Model && !Tool.IsEmpty() ? Model->Item(FName(*Tool)) : nullptr;
	if (Item)
	{
		return Item->Name;
	}
	const FString Label = Model ? Model->Data().TagName(Tool) : FString();
	if (Label.IsEmpty() || AshfallText::Same(Label, Tool))
	{
		return Tool.Replace(TEXT("tool:"), TEXT(""), ESearchCase::CaseSensitive).Replace(TEXT("_"), TEXT(" "), ESearchCase::CaseSensitive);
	}
	return Label;
}

FString FAshfallCraftingText::ToolHint(const FAshfallCraftingModel* Model, const TArray<FString>& Missing)
{
	TArray<FString> Carried;
	bool bFixed = false;
	for (const FString& Tool : Missing)
	{
		TArray<FString> Names;
		if (Model)
		{
			for (const FAshfallItemSpec* Item : Model->ToolItems(Tool))
			{
				Names.AddUnique(Item->Name);
			}
		}
		if (Names.Num() > 0) Carried.Append(Names);
		else bFixed = true;
	}
	TArray<FString> Unique;
	for (const FString& Name : Carried) Unique.AddUnique(Name);
	TArray<FString> Parts;
	if (Unique.Num() > 0) Parts.Add(TEXT("Carry a ") + FString::Join(Unique, TEXT(" or ")) + TEXT("."));
	if (bFixed) Parts.Add(TEXT("It is fixed to a bench that has it."));
	return FString::Join(Parts, TEXT(" "));
}

FString FAshfallCraftingText::ToolLine(const FAshfallCraftingModel* Model, const FString& Tool, const FString& StationId)
{
	const FString State = Model ? Model->ToolState(Tool, StationId) : FString(TEXT("missing"));
	return FString::Printf(TEXT("Tool: %s (%s)"), *ToolName(Model, Tool), AshfallText::Same(State, TEXT("bench")) ? TEXT("at this bench") : *State);
}

FString FAshfallCraftingText::AwardText(const FAshfallCraftingModel* Model, const FAshfallCraftAward* Award)
{
	if (!Award)
	{
		return FString();
	}
	TArray<FString> Parts;
	if (Award->Xp > 0)
	{
		Parts.Add(FString::Printf(TEXT("+%d XP"), Award->Xp) + (Award->Levels > 0 ? TEXT(" · level up") : TEXT("")));
	}
	if (Award->SkillGain > 0 && !Award->Skill.IsEmpty())
	{
		const FString Name = Award->Skill.Left(1).ToUpper() + Award->Skill.Mid(1);
		Parts.Add(Name + TEXT(" ") + (Award->SkillPoints > 0 ? FString::Printf(TEXT("+%d"), Award->SkillPoints) : FString(TEXT("practice"))));
	}
	return Parts.Num() == 0 ? FString() : TEXT(" ") + FString::Join(Parts, AshfallText::Dot) + TEXT(".");
}

FString FAshfallCraftingText::ItemName(const FAshfallCraftingModel* Model, FName Id)
{
	const FAshfallItemSpec* Item = Model ? Model->Item(Id) : nullptr;
	return Item ? Item->Name : (Id.IsNone() ? FString() : Id.ToString());
}

FString FAshfallCraftingText::Shortfall(const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* Recipe, bool bStartOnly)
{
	if (!Model || !Recipe)
	{
		return FString();
	}
	TArray<FString> Parts;
	for (const FAshfallCraftIngredient& Input : Recipe->Inputs)
	{
		if (bStartOnly && !Input.Stage.IsEmpty())
		{
			continue;
		}
		const int32 Missing = Input.Quantity - Model->Available(Input);
		if (Missing > 0)
		{
			Parts.Add(FString::Printf(TEXT("%d %s %s"), Missing, AshfallText::Times, *InputName(Model, Input)));
		}
	}
	return FString::Join(Parts, TEXT(", "));
}

FString FAshfallCraftingText::WaitingText(const FAshfallCraftingModel* Model, const TArray<FAshfallCraftIngredient>& Inputs)
{
	if (!Model)
	{
		return FString();
	}
	TArray<FString> Parts;
	for (const FAshfallCraftIngredient& Input : Inputs)
	{
		Parts.Add(FString::Printf(TEXT("%s %d/%d"), *InputName(Model, Input), FMath::Min(Model->Available(Input), Input.Quantity), Input.Quantity));
	}
	return FString::Join(Parts, TEXT(", "));
}

FString FAshfallCraftingText::Duration(float Seconds)
{
	const int32 S = FMath::Max(0, int32(FMath::CeilToDouble(double(Seconds) - 1e-4)));
	return S < 60 ? FString::Printf(TEXT("%d s"), S) : FString::Printf(TEXT("%d:%02d"), S / 60, S % 60);
}

FString FAshfallCraftingText::ConditionReason(const FString& Code, const FAshfallCraftingModel* Model, const FAshfallWeaponLoadout* Loadout)
{
	const FString Name = Loadout ? Loadout->WeaponName() : FString(TEXT("weapon"));
	using AshfallText::Same;
	if (Same(Code, TEXT("no_condition"))) return FString::Printf(TEXT("The %s does not wear."), *Name);
	if (Same(Code, TEXT("missing_weapon"))) return FString::Printf(TEXT("You are not carrying the %s."), *Name);
	if (Same(Code, TEXT("broken")))
	{
		const long long Best = Loadout ? (long long)FMath::FloorToDouble(Loadout->MaxDurability()) : 0;
		return FString::Printf(TEXT("The %s is worn past a field fix (its best condition is down to %lld). It needs a bench overhaul at %s."), *Name, Best, Workbench);
	}
	if (Same(Code, TEXT("in_good_order")))
	{
		return Loadout && Loadout->Repairs() > 0
			? FString::Printf(TEXT("The %s is as good as the field can make it. A bench overhaul at %s restores its best condition."), *Name, Workbench)
			: FString::Printf(TEXT("The %s is in good order."), *Name);
	}
	if (Same(Code, TEXT("missing_tool"))) return TEXT("Missing tool: ") + ToolName(Model, Model ? Model->Condition().RepairTool : FString()) + TEXT(". Carry a Field Toolkit.");
	if (Same(Code, TEXT("busy"))) return TEXT("Finish what you are doing first.");
	if (Same(Code, TEXT("on_bench"))) return FString::Printf(TEXT("The %s is on the bench in pieces. Finish the job at %s or abandon it there."), *Name, Workbench);
	if (Same(Code, TEXT("wrong_station"))) return FString::Printf(TEXT("A weapon overhaul is done at %s."), Workbench);
	if (Same(Code, TEXT("missing_ingredients"))) return TEXT("Missing parts for the overhaul: ") + OverhaulCost(Model) + TEXT(".");
	return TEXT("That repair is not possible.");
}

FString FAshfallCraftingText::Condition(const FAshfallWeaponLoadout* Loadout, const FAshfallCraftingModel* Model)
{
	return FAshfallWeaponCondition::Label(Loadout, Model ? &Model->Condition() : nullptr);
}

FString FAshfallCraftingText::OverhaulCost(const FAshfallCraftingModel* Model)
{
	TArray<FString> Parts;
	if (Model)
	{
		for (const FAshfallCraftIngredient& Input : Model->Condition().OverhaulInputs)
		{
			Parts.Add(FString::Printf(TEXT("%d %s %s"), Input.Quantity, AshfallText::Times, *InputName(Model, Input)));
		}
	}
	return FString::Join(Parts, TEXT(", "));
}

FString FAshfallCraftingText::WeaponOnBench(const FAshfallCraftingModel* Model, FName Id)
{
	const FAshfallWeaponLoadout* L = Model->OpenTicket() ? Model->GetLoadout(Model->OpenTicket()->WeaponId) : nullptr;
	if (!L)
	{
		L = Model->GetLoadout(Id.ToString());
	}
	return L ? L->WeaponName() : ItemName(Model, Id);
}

FString FAshfallCraftingText::Reason(const FString& Code, const FAshfallCraftingModel* Model, const FAshfallCraftRecipe* Recipe, FName ItemId)
{
	using AshfallText::Same;
	if (Code.Contains(TEXT(" ")))
	{
		return Code;
	}
	const bool bItem = !ItemId.IsNone();
	if (Same(Code, TEXT("ok"))) return FString();
	if (Same(Code, TEXT("recipe_locked")))
	{
		return FString(TEXT("Schematic not yet known.")) + (Recipe && !Recipe->LockedHint.IsEmpty() ? TEXT(" ") + Recipe->LockedHint : FString());
	}
	if (Same(Code, TEXT("wrong_station")))
	{
		const FAshfallCraftStation* Station = Model && Recipe
			? Model->Data().Stations.FindByPredicate([Recipe](const FAshfallCraftStation& S) { return AshfallText::Same(S.Id, Recipe->StationId); }) : nullptr;
		return Station ? FString::Printf(TEXT("This schematic needs %s."), *Station->Name) : FString(TEXT("Use the station specified by this schematic."));
	}
	if (Same(Code, TEXT("missing_weapon")))
	{
		const FAshfallWeaponLoadout* W = Model && Recipe && !Recipe->RequiresWeaponId.IsEmpty() ? Model->GetLoadout(Recipe->RequiresWeaponId) : nullptr;
		return W ? FString::Printf(TEXT("You need to carry or equip the %s first."), *W->WeaponName()) : FString(TEXT("You need to carry or equip the required weapon first."));
	}
	if (Same(Code, TEXT("unmet_requirements")))
	{
		const FString Unmet = Model ? Model->UnmetRequirement(Recipe) : FString();
		return Unmet.IsEmpty() ? FString(TEXT("Your attributes or skills do not yet meet the requirements.")) : TEXT("Your skill is too low. ") + Unmet;
	}
	if (Same(Code, TEXT("missing_tool")))
	{
		const TArray<FString>* Tools = nullptr;
		if (Recipe)
		{
			Tools = &Recipe->RequiredTools;
		}
		else if (bItem && Model)
		{
			if (const FAshfallCraftModifier* Mod = Model->Loadout().Modifier(ItemId))
			{
				Tools = &Mod->RequiredTools;
			}
		}
		const TArray<FString> Missing = Model && Tools ? Model->MissingTools(*Tools, Recipe ? Recipe->StationId : FString()) : TArray<FString>();
		if (Missing.Num() > 0)
		{
			TArray<FString> Names;
			for (const FString& Tool : Missing) Names.Add(ToolName(Model, Tool));
			return TEXT("Missing tool: ") + FString::Join(Names, TEXT(", ")) + TEXT(". ") + ToolHint(Model, Missing);
		}
		return TEXT("A required reusable tool is missing from your pack.");
	}
	if (Same(Code, TEXT("missing_schematic")))
	{
		TArray<FString> Missing;
		if (Model && Recipe)
		{
			for (const FString& Id : Recipe->RequiredSchematics)
			{
				if (!Id.IsEmpty() && !Model->Knows(Id))
				{
					const FAshfallCraftRecipe* Other = Model->Recipe(Id);
					Missing.AddUnique(Other ? Other->Name : Id);
				}
			}
		}
		return Missing.Num() > 0 ? TEXT("Learn the prerequisite schematic first: ") + FString::Join(Missing, TEXT(", ")) + TEXT(".") : FString(TEXT("Learn the prerequisite schematic first."));
	}
	if (Same(Code, TEXT("missing_ingredients")))
	{
		// A bench job starts with the inputs it needs from the start; the rest are asked for at their stage.
		const FString Short = Model && Recipe ? Shortfall(Model, Recipe, Model->NeedsHandMade(Recipe->Id)) : FString();
		return Short.IsEmpty() ? FString(TEXT("Missing parts: a carried part is already needed by another line.")) : TEXT("Missing parts: ") + Short + TEXT(".");
	}
	if (Same(Code, TEXT("output_stack_full")))
	{
		const FAshfallItemSpec* Item = Model && Recipe ? Model->Item(Recipe->OutputItemId) : nullptr;
		return Item ? FString::Printf(TEXT("Your pack cannot hold another %s (limit %d)."), *Item->Name, Item->MaxStack) : FString(TEXT("Your pack cannot hold another of those."));
	}
	if (Same(Code, TEXT("stack_full"))) return bItem && Model ? FString::Printf(TEXT("No room in your pack to take back the %s."), *ItemName(Model, ItemId)) : FString(TEXT("No room in your pack for that."));
	if (Same(Code, TEXT("already_fitted"))) return TEXT("That mod is already fitted.");
	if (Same(Code, TEXT("not_carried"))) return bItem && Model ? FString::Printf(TEXT("You are not carrying a %s. Fabricate one first."), *ItemName(Model, ItemId)) : FString(TEXT("You are not carrying that mod."));
	if (Same(Code, TEXT("not_a_mod"))) return TEXT("That item is not a weapon mod.");
	if (Same(Code, TEXT("wrong_slot"))) return TEXT("That part does not fit this weapon's sockets.");
	if (Same(Code, TEXT("empty_slot"))) return TEXT("Nothing is fitted in that slot.");
	if (Same(Code, TEXT("overflow"))) return TEXT("The fabricator's counters are full.");
	if (Same(Code, TEXT("busy"))) return TEXT("The bench is already working on a piece. Wait for it or cancel it.");
	if (Same(Code, TEXT("cancelled"))) return TEXT("Fabrication stopped. Nothing was used.");
	if (Same(Code, TEXT("insufficient_items"))) return TEXT("Those parts are no longer in your pack.");
	if (Same(Code, TEXT("hand_made_first")))
	{
		return FString::Printf(TEXT("The %s is built by hand at the bench, every time: Build by hand."), Recipe ? *ItemName(Model, Recipe->OutputItemId) : TEXT("part"));
	}
	if (Same(Code, TEXT("on_bench")))
	{
		return bItem && Model ? FString::Printf(TEXT("The %s is on the bench in pieces. Finish the job or abandon it at the bench."), *WeaponOnBench(Model, ItemId))
			: FString(TEXT("That job is open on the bench. Carry on with it by hand."));
	}
	if (Same(Code, TEXT("waiting_inputs")))
	{
		const TArray<FAshfallCraftIngredient> Waiting = Model ? Model->AssemblyWaitingFor() : TArray<FAshfallCraftIngredient>();
		return Waiting.Num() > 0 ? TEXT("The job on the bench is waiting for: ") + WaitingText(Model, Waiting) + TEXT(".") : FString(TEXT("The job on the bench is waiting for parts."));
	}
	if (Same(Code, TEXT("bench_busy")))
	{
		const FAshfallCraftRecipe* Open = Model && Model->OpenTicket() ? Model->Recipe(Model->OpenTicket()->RecipeId) : nullptr;
		return Open ? FString::Printf(TEXT("The bench is still set up for the %s. Finish or abandon that job first."), *ItemName(Model, Open->OutputItemId))
			: FString(TEXT("The bench is set up for another job. Finish or abandon it first."));
	}
	if (Same(Code, TEXT("no_assembly"))) return TEXT("This schematic is made on the timer.");
	if (Same(Code, TEXT("no_job"))) return TEXT("Nothing is on the bench.");
	if (Same(Code, TEXT("byproducts_left"))) return TEXT("Your pack was too full for the spare parts; they stayed on the bench.");
	if (Same(Code, TEXT("unknown_recipe")) || Same(Code, TEXT("invalid_recipe")) || Same(Code, TEXT("unknown_item")))
	{
		return TEXT("This schematic record is damaged; check the crafting data.");
	}
	return TEXT("The fabricator refused that operation.");
}

FString FAshfallCraftingText::QualityName(EAshfallCraftQuality Q)
{
	return AshfallCraftQuality::ToString(Q);
}

FString FAshfallCraftingText::WithQuality(const FAshfallCraftingModel* Model, FName ItemId, EAshfallCraftQuality Q, bool bAlways)
{
	return ItemName(Model, ItemId) + (bAlways || Q != EAshfallCraftQuality::Standard ? AshfallText::Dot + QualityName(Q) : FString());
}

FString FAshfallCraftingText::FittedName(const FAshfallCraftingModel* Model, const FAshfallWeaponLoadout* Loadout, const FString& Slot)
{
	const FName Item = Loadout ? Loadout->Fitted(Slot) : NAME_None;
	if (Item.IsNone() || !Model)
	{
		return FString();
	}
	const bool bHands = Model->Data().Recipes.ContainsByPredicate([Item](const FAshfallCraftRecipe& R) { return R.OutputItemId == Item && !R.Assembly.IsEmpty(); });
	return WithQuality(Model, Item, Loadout->Quality(Slot), bHands);
}

FString FAshfallCraftingText::Discovered(const TArray<const FAshfallCraftRecipe*>& Recipes)
{
	TArray<FString> Names;
	for (const FAshfallCraftRecipe* R : Recipes)
	{
		if (R)
		{
			Names.Add(R->Name);
		}
	}
	if (Names.Num() == 0)
	{
		return FString();
	}
	return (Names.Num() == 1 ? TEXT("Schematic discovered: ") : TEXT("Schematics discovered: ")) + FString::Join(Names, TEXT(", ")) + TEXT(".");
}

FString FAshfallCraftingText::FormatStat(const FAshfallStatLabel* Label, float Value)
{
	return FormatNumber(Value, Label && !Label->Format.IsEmpty() ? Label->Format : FString(TEXT("0.#"))) + (Label && !Label->Unit.IsEmpty() ? Label->Unit : FString());
}

FString FAshfallCraftingText::FormatDelta(const FAshfallStatLabel* Label, float Delta)
{
	if (FMath::Abs(Delta) < .0005f)
	{
		return FString();
	}
	const FString Format = Label && !Label->Format.IsEmpty() ? Label->Format : FString(TEXT("0.#"));
	FString Text = FormatNumber(FMath::Abs(Delta), Format);
	FString Trimmed = Text;
	while (Trimmed.Len() > 0 && (Trimmed[0] == '0' || Trimmed[0] == '.' || Trimmed[0] == ',')) Trimmed.RightChopInline(1);
	while (Trimmed.Len() > 0 && (Trimmed[Trimmed.Len() - 1] == '0' || Trimmed[Trimmed.Len() - 1] == '.' || Trimmed[Trimmed.Len() - 1] == ',')) Trimmed.LeftChopInline(1);
	if (Trimmed.IsEmpty())
	{
		Text = FormatNumber(FMath::Abs(Delta), TEXT("0.###"));
	}
	return FString(Delta > 0 ? TEXT("+") : TEXT("−")) + Text + (Label && !Label->Unit.IsEmpty() ? Label->Unit : FString());
}

bool FAshfallCraftingText::Improves(const FAshfallStatLabel* Label, float Delta)
{
	return Label && Label->bLowerIsBetter ? Delta < 0 : Delta > 0;
}

FString FAshfallCraftingText::StatChanges(const FAshfallCraftingCatalog& Data, const FAshfallWeaponStats& Before, const FAshfallWeaponStats& After)
{
	TArray<FString> Parts;
	for (int32 Index = 0; Index < FAshfallWeaponStats::Count; ++Index)
	{
		if (FMath::Abs(Before[Index] - After[Index]) < .0005f)
		{
			continue;
		}
		const FString& Id = FAshfallWeaponStats::Ids()[Index];
		const FAshfallStatLabel* Label = Data.Stat(Id);
		Parts.Add(NoBreak(FString::Printf(TEXT("%s %s → %s"), Label ? *Label->Label : *Id, *FormatStat(Label, Before[Index]), *FormatStat(Label, After[Index]))));
	}
	return FString::Join(Parts, AshfallText::Dot);
}

FString FAshfallCraftingText::NoBreak(const FString& Text)
{
	return Text.Replace(TEXT(" "), TEXT(" ")).Replace(TEXT("/"), TEXT("∕"));
}
