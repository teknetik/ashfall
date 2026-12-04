#include "Game/AshfallCraftTimer.h"

#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"

const TCHAR* FAshfallCraftTimer::DefaultBench = TEXT("Workbench");
const TCHAR* FAshfallCraftTimer::RepairBench = TEXT("Field Pack");

FString FAshfallCraftTimer::Fabricated(const FAshfallCraftRecipe& Recipe) const
{
	const FAshfallCraftAward* Award = Model.LastAward();
	return FAshfallCraftingText::ItemName(&Model, Recipe.OutputItemId) + TEXT(" fabricated.")
		+ FAshfallCraftingText::AwardText(&Model, Award && Award->RecipeId.Equals(Recipe.Id, ESearchCase::CaseSensitive) ? Award : nullptr)
		+ (Model.Loadout().Modifier(Recipe.OutputItemId) ? TEXT(" Fit it to a compatible weapon.") : TEXT(""));
}

bool FAshfallCraftTimer::Craft(const FString& RecipeId, const FString& StationId, const FString& BenchTitle, float Now, FString& OutReason)
{
	const FString Bench = BenchTitle.IsEmpty() ? FString(DefaultBench) : BenchTitle;
	const FAshfallCraftRecipe* Recipe = Model.Recipe(RecipeId);
	const bool bOk = Model.BeginCraft(RecipeId, StationId, Now, OutReason);
	if (bOk && Model.Job())
	{
		JobBench = Bench;
		Notice.Broadcast(FString::Printf(TEXT("Fabricating the %s: %s at the bench. Cancel or Esc stops it; nothing is used until it is done."),
			*FAshfallCraftingText::ItemName(&Model, Recipe->OutputItemId), *FAshfallCraftingText::Duration(Model.Job()->Seconds)), JobBench);
		return true;
	}
	Notice.Broadcast(bOk ? Fabricated(*Recipe) : TEXT("Fabrication failed. ") + FAshfallCraftingText::Reason(OutReason, &Model, Recipe), Bench);
	return bOk;
}

bool FAshfallCraftTimer::BeginFieldRepair(const FString& WeaponId, bool bRepairState, float Now, FString& OutReason)
{
	const FAshfallWeaponLoadout* Loadout = Model.GetLoadout(WeaponId);
	if (!bRepairState)
	{
		OutReason = TEXT("busy");
		return false;
	}
	if (!Model.BeginRepair(WeaponId, Now, OutReason))
	{
		Notice.Broadcast(TEXT("Cannot repair. ") + FAshfallCraftingText::ConditionReason(OutReason, &Model, Loadout), RepairBench);
		return false;
	}
	const float Gain = Model.RepairGain(WeaponId);
	Notice.Broadcast(FString::Printf(TEXT("Repairing the %s: %s with your toolkit, about +%d condition, and its best condition drops by %s. Drawing or firing a weapon, or being hit, stops it."),
		*Loadout->WeaponName(), *FAshfallCraftingText::Duration(Model.RepairJob()->Seconds), int32(FMath::RoundHalfToEven(Gain)),
		*FAshfallCraftingText::FormatNumber(Model.Condition().CapLossPerRepair, TEXT("0.#"))), RepairBench);
	return true;
}

void FAshfallCraftTimer::Update(float Now, bool bAtBench, bool bRepairState)
{
	if (Model.RepairJob())
	{
		if (!bRepairState) CancelRepair(TEXT("You stopped work on it."));
		else TickRepair(Now);
	}
	if (!Model.Job())
	{
		return;
	}
	if (!bAtBench)
	{
		CancelCraft(TEXT("You left the bench."));
		return;
	}
	TickCraft(Now);
}

void FAshfallCraftTimer::TickCraft(float Now)
{
	TSharedPtr<FAshfallCraftJob> Job;
	FString Reason;
	const EAshfallCraftTick Tick = Model.TickCraft(Now, Job, Reason);
	if (Tick == EAshfallCraftTick::None)
	{
		return;
	}
	const FAshfallCraftRecipe* Recipe = Model.Recipe(Job->RecipeId);
	const bool bOk = Tick == EAshfallCraftTick::Completed;
	const FString Bench = JobBench.IsEmpty() ? FString(DefaultBench) : JobBench;
	JobBench.Reset();
	Notice.Broadcast(bOk && Recipe ? Fabricated(*Recipe) : TEXT("Fabrication failed. ") + FAshfallCraftingText::Reason(Reason, &Model, Recipe) + TEXT(" Nothing was used."), Bench);
	CraftFinished.Broadcast(*Job, bOk, Reason);
}

bool FAshfallCraftTimer::CancelCraft(const FString& Why)
{
	TSharedPtr<FAshfallCraftJob> Job;
	if (!Model.CancelCraft(Job))
	{
		return false;
	}
	const FAshfallCraftRecipe* Recipe = Model.Recipe(Job->RecipeId);
	const FString Bench = JobBench.IsEmpty() ? FString(DefaultBench) : JobBench;
	JobBench.Reset();
	Notice.Broadcast((Why.IsEmpty() ? FString() : Why + TEXT(" ")) + FAshfallCraftingText::ItemName(&Model, Recipe ? Recipe->OutputItemId : NAME_None) + TEXT(" not made. Nothing was used."), Bench);
	CraftFinished.Broadcast(*Job, false, TEXT("cancelled"));
	return true;
}

void FAshfallCraftTimer::TickRepair(float Now)
{
	TSharedPtr<FAshfallCraftJob> Job;
	FString Reason;
	float Amount = 0.f;
	const EAshfallCraftTick Tick = Model.TickRepair(Now, Job, Reason, Amount);
	if (Tick == EAshfallCraftTick::None)
	{
		return;
	}
	const FAshfallWeaponLoadout* Loadout = Model.GetLoadout(Job->RecipeId);
	const bool bOk = Tick == EAshfallCraftTick::Completed;
	FString Text;
	if (bOk)
	{
		Text = FString::Printf(TEXT("The %s is repaired: +%d condition. %s."), *Loadout->WeaponName(), int32(FMath::RoundHalfToEven(Amount)), *FAshfallCraftingText::Condition(Loadout, &Model))
			+ (FAshfallWeaponCondition::IsBroken(Loadout, &Model.Condition()) ? TEXT(" That is as far as the field can take it.") : TEXT(""));
	}
	else
	{
		Text = TEXT("Repair failed. ") + FAshfallCraftingText::ConditionReason(Reason, &Model, Loadout);
	}
	Notice.Broadcast(Text, RepairBench);
	RepairFinished.Broadcast(*Job, bOk, Reason);
}

bool FAshfallCraftTimer::CancelRepair(const FString& Why)
{
	TSharedPtr<FAshfallCraftJob> Job;
	if (!Model.CancelRepair(Job))
	{
		return false;
	}
	const FAshfallWeaponLoadout* Loadout = Model.GetLoadout(Job->RecipeId);
	Notice.Broadcast((Why.IsEmpty() ? FString() : Why + TEXT(" ")) + FString::Printf(TEXT("The %s repair stopped. Nothing changed."), Loadout ? *Loadout->WeaponName() : TEXT("")), RepairBench);
	RepairFinished.Broadcast(*Job, false, TEXT("cancelled"));
	return true;
}

void FAshfallCraftTimer::OnStateChanged(bool bAtBench, bool bRepairState)
{
	if (Model.Job() && !bAtBench)
	{
		CancelCraft(TEXT("You left the bench."));
	}
	if (Model.RepairJob() && !bRepairState)
	{
		CancelRepair(TEXT("You stopped work on it."));
	}
}

void FAshfallCraftTimer::OnDamaged(float Amount)
{
	if (Amount > 0 && Model.Job())
	{
		CancelCraft(TEXT("You were hit."));
	}
	if (Amount > 0 && Model.RepairJob())
	{
		CancelRepair(TEXT("You were hit."));
	}
}

void FAshfallCraftTimer::OnWeaponHandled()
{
	if (Model.RepairJob())
	{
		CancelRepair(TEXT("You picked up a weapon."));
	}
}
