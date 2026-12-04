// FAshfallCraftingModel: hands-on bench jobs, crafted quality of carried parts, handling and dev operations
// (C# CraftingModel.Assembly.cs). A bench job reserves its inputs by taking them out of the pack (and locker) onto the bench;
// the weapon it works on stays equipped but cannot be drawn, fitted, repaired or overhauled until it is completed or abandoned.
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallIngredientAllocator.h"
#include "Game/AshfallShopModel.h"

namespace AshfallCraftingAssembly
{
	static bool Same(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); }
	static bool EarlyInput(const FAshfallCraftIngredient& Input) { return Input.Stage.IsEmpty(); }
	static bool NameLess(const FName& A, const FName& B) { return A.ToString().Compare(B.ToString(), ESearchCase::CaseSensitive) < 0; }
}
using AshfallCraftingAssembly::EarlyInput;
using AshfallCraftingAssembly::Same;

bool FAshfallCraftingModel::HasAssembly(const FString& RecipeId) const
{
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	return R && !R->Assembly.IsEmpty();
}

bool FAshfallCraftingModel::MarkHandMade(const FString& RecipeId)
{
	if (!HasAssembly(RecipeId))
	{
		return false;
	}
	bool bAlready = false;
	HandMadeSet.Add(RecipeId, &bAlready);
	if (bAlready)
	{
		return false;
	}
	Changed.Broadcast();
	return true;
}

bool FAshfallCraftingModel::NeedsHandMade(const FString& RecipeId) const
{
	return HasAssembly(RecipeId) && (!HandsOnAvailable || HandsOnAvailable(RecipeId));
}

bool FAshfallCraftingModel::OnBench(const FString& WeaponId) const
{
	return OpenTicketValue.IsSet() && !WeaponId.IsEmpty() && Same(OpenTicketValue->WeaponId, WeaponId);
}

bool FAshfallCraftingModel::CanDrawWhileWaiting(const FString& WeaponId) const
{
	return OnBench(WeaponId) && Same(OpenTicketValue->RecipeId, TEXT("recipe_grip_stabilised_pistol")) && OpenTicketValue->Waiting.Num() > 0;
}

bool FAshfallCraftingModel::OnBenchRecipe(const FString& RecipeId) const
{
	return OpenTicketValue.IsSet() && Same(OpenTicketValue->RecipeId, RecipeId);
}

FString FAshfallCraftingModel::BenchWeaponFor(const FString& RecipeId) const
{
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	if (!R)
	{
		return FString();
	}
	if (!R->RequiresWeaponId.IsEmpty())
	{
		return HasWeapon(R->RequiresWeaponId) ? R->RequiresWeaponId : FString();
	}
	TArray<FAshfallWeaponLoadout*> Candidates = { DefaultLoadout };
	for (const TUniquePtr<FAshfallWeaponLoadout>& L : LoadoutList)
	{
		if (L.Get() != DefaultLoadout)
		{
			Candidates.Add(L.Get());
		}
	}
	for (const FAshfallWeaponLoadout* L : Candidates)
	{
		const FAshfallCraftModifier* Mod = L->Modifier(R->OutputItemId);
		if (Mod && L->Accepts(Mod) && HasWeapon(L->WeaponId()))
		{
			return L->WeaponId();
		}
	}
	return FString();
}

bool FAshfallCraftingModel::MakesWeaponMod(const FString& RecipeId) const
{
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	return R && LoadoutList.ContainsByPredicate([R](const TUniquePtr<FAshfallWeaponLoadout>& L) { return L->Modifier(R->OutputItemId) != nullptr; });
}

bool FAshfallCraftingModel::CanCraftOnTimer(const FString& RecipeId, const FString& StationId, FString& OutReason) const
{
	if (OnBenchRecipe(RecipeId)) { OutReason = TEXT("on_bench"); return false; }
	if (!CanCraft(RecipeId, StationId, OutReason)) { return false; }
	if (NeedsHandMade(RecipeId)) { OutReason = TEXT("hand_made_first"); return false; }
	return true;
}

bool FAshfallCraftingModel::CanBeginAssembly(const FString& RecipeId, const FString& StationId, FString& OutReason) const
{
	if (OpenTicketValue.IsSet())
	{
		if (Same(OpenTicketValue->RecipeId, RecipeId)) { OutReason = TEXT("resumed"); return true; }
		OutReason = TEXT("bench_busy");
		return false;
	}
	FUsed Used;
	FString WeaponId;
	return ValidateAssembly(RecipeId, StationId, Used, WeaponId, OutReason);
}

bool FAshfallCraftingModel::ValidateAssembly(const FString& RecipeId, const FString& StationId, FUsed& OutUsed, FString& OutWeaponId, FString& OutReason) const
{
	OutUsed.Reset();
	OutWeaponId.Reset();
	if (!HasAssembly(RecipeId)) { OutReason = Recipe(RecipeId) ? TEXT("no_assembly") : TEXT("unknown_recipe"); return false; }
	if (CraftJob.IsValid() || RepairJobValue.IsValid()) { OutReason = TEXT("busy"); return false; }
	if (!ValidateCraft(RecipeId, StationId, OutUsed, OutReason, [](const FAshfallCraftIngredient& I) { return EarlyInput(I); })) { return false; }
	OutWeaponId = BenchWeaponFor(RecipeId);
	// A job whose output fits no weapon (armour) needs none on the bench.
	if (OutWeaponId.IsEmpty() && MakesWeaponMod(RecipeId)) { OutReason = TEXT("missing_weapon"); return false; }
	OutReason = TEXT("ok");
	return true;
}

TArray<FString> FAshfallCraftingModel::LateStages(const FAshfallCraftRecipe* InRecipe)
{
	TArray<FString> Result;
	if (InRecipe)
	{
		for (const FAshfallCraftIngredient& I : InRecipe->Inputs)
		{
			if (!EarlyInput(I) && !Result.Contains(I.Stage))
			{
				Result.Add(I.Stage);
			}
		}
	}
	return Result;
}

const FAshfallAssemblyTicket* FAshfallCraftingModel::BeginAssembly(const FString& RecipeId, const FString& StationId, FString& OutReason)
{
	if (OpenTicketValue.IsSet())
	{
		if (Same(OpenTicketValue->RecipeId, RecipeId))
		{
			OpenTicketValue->bResumed = true;
			OutReason = TEXT("resumed");
			return OpenTicketValue.GetPtrOrNull();
		}
		OutReason = TEXT("bench_busy");
		return nullptr;
	}
	FUsed Used;
	FString WeaponId;
	if (!ValidateAssembly(RecipeId, StationId, Used, WeaponId, OutReason))
	{
		return nullptr;
	}
	TArray<FChange> Delta;
	FUsed FromReserve;
	if (!SplitUse(Used, Delta, FromReserve)) { OutReason = TEXT("missing_ingredients"); return nullptr; }
	if (Delta.Num() > 0 && !PackRef.TryApply(Delta, 0, OutReason)) { return nullptr; }
	ConsumeReserve(FromReserve);
	for (const TPair<FName, int32>& Pair : Used)
	{
		ReconcileCarried(Pair.Key);
	}
	FAshfallAssemblyTicket Ticket;
	Ticket.RecipeId = RecipeId;
	Ticket.StationId = StationId;
	Ticket.WeaponId = WeaponId;
	for (const TPair<FName, int32>& Pair : Used)
	{
		if (Pair.Value > 0)
		{
			Ticket.Inputs.Emplace(Pair.Key, Pair.Value);
		}
	}
	Ticket.Inputs.Sort([](const FAshfallItemStack& A, const FAshfallItemStack& B) { return AshfallCraftingAssembly::NameLess(A.ItemId, B.ItemId); });
	Ticket.Waiting = LateStages(Recipe(RecipeId));
	OpenTicketValue = MoveTemp(Ticket);
	AssemblyBlob.Reset();
	AssemblyStageId.Reset();
	AssemblyStageLabel.Reset();
	// The later stages' parts come onto the bench now as well when the pack (or locker) has them all; otherwise they wait
	// for their stage (TopUpAssembly) and the job can still be started.
	const TArray<FString> Stages = OpenTicketValue->Waiting;
	for (const FString& Stage : Stages)
	{
		FString Ignored;
		ReserveStage(OpenTicketValue.GetValue(), Stage, StationId, Ignored);
	}
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return OpenTicketValue.GetPtrOrNull();
}

bool FAshfallCraftingModel::CompleteAssembly(const FAshfallAssemblyResult* Result, FString& OutReason)
{
	if (!OpenTicketValue.IsSet()) { OutReason = TEXT("no_job"); return false; }
	if (!Result) { OutReason = TEXT("no_result"); return false; }
	const FAshfallAssemblyTicket Ticket = OpenTicketValue.GetValue();
	if (!Result->RecipeId.IsEmpty() && !Same(Result->RecipeId, Ticket.RecipeId)) { OutReason = TEXT("wrong_recipe"); return false; }
	if (Ticket.Waiting.Num() > 0) { OutReason = TEXT("waiting_inputs"); return false; }
	const FAshfallCraftRecipe* R = Recipe(Ticket.RecipeId);
	if (!R || !Item(R->OutputItemId)) { OutReason = TEXT("unknown_recipe"); return false; }
	if (CraftsValue == MAX_int32 || CraftCount(R->Id) == MAX_int32) { OutReason = TEXT("overflow"); return false; }
	const EAshfallCraftQuality Q = EAshfallCraftQuality(FMath::Clamp(int32(Result->Quality), 0, 2));
	TArray<FAshfallItemStack> Byproducts;
	for (const FAshfallItemStack& S : Result->Byproducts)
	{
		if (S.Quantity > 0 && PackRef.Spec(S.ItemId))
		{
			Byproducts.Add(S);
		}
	}
	FAshfallWeaponLoadout* L = GetLoadout(Ticket.WeaponId);
	const FAshfallCraftModifier* Mod = L ? L->Modifier(R->OutputItemId) : nullptr;
	const bool bFit = Mod && L->Accepts(Mod) && Meets(Mod->Requirements) && HasWeapon(L->WeaponId()) && R->OutputQuantity == 1;
	const FName Previous = bFit ? L->Fitted(Mod->Slot) : NAME_None;
	const EAshfallCraftQuality PreviousQ = bFit ? L->Quality(Mod->Slot) : EAshfallCraftQuality::Standard;
	TArray<FChange> Delta;
	if (bFit)
	{
		if (!Previous.IsNone())
		{
			Delta.Emplace(Previous, 1);
		}
	}
	else
	{
		Delta.Emplace(R->OutputItemId, R->OutputQuantity);
	}
	TArray<FChange> WithBy = Delta;
	for (const FAshfallItemStack& S : Byproducts)
	{
		WithBy.Emplace(S.ItemId, S.Quantity);
	}
	const float Attachment = bFit ? Weight(R->OutputItemId) - Weight(Previous) : 0.f;
	bool bByGiven = true;
	if (!ApplyPackOrAttachment(WithBy, Attachment, bFit, OutReason))
	{
		// A pack too full for the by-products still takes the part; the by-products are reported as left on the bench.
		if (Byproducts.Num() == 0 || !ApplyPackOrAttachment(Delta, Attachment, bFit, OutReason))
		{
			return false;
		}
		bByGiven = false;
	}
	if (bFit)
	{
		L->Set(Mod->Slot, R->OutputItemId, Q);
		if (!Previous.IsNone())
		{
			AddCarried(Previous, PreviousQ, 1);
		}
	}
	else
	{
		AddCarried(R->OutputItemId, Q, R->OutputQuantity);
	}
	const int32 Before = CraftCount(R->Id);
	CraftsValue++;
	Crafted.Add(R->Id, Before + 1);
	HandMadeSet.Add(R->Id);
	BenchFinished.Add(R->Id);
	Award(*R, Before);
	FAshfallAssemblyResult Last;
	Last.RecipeId = R->Id;
	Last.Quality = Q;
	Last.Score = Result->Score;
	Last.Faults = Result->Faults;
	Last.Seconds = Result->Seconds;
	if (bByGiven)
	{
		Last.Byproducts = Byproducts;
	}
	LastAssemblyValue = Last;
	bLastAssemblyFitted = bFit;
	OpenTicketValue.Reset();
	AssemblyBlob.Reset();
	AssemblyStageId.Reset();
	AssemblyStageLabel.Reset();
	OutReason = bByGiven ? TEXT("ok") : TEXT("byproducts_left");
	Changed.Broadcast();
	return true;
}

bool FAshfallCraftingModel::AbandonAssembly(const TArray<FName>* SpentInputs, FString& OutReason)
{
	if (!OpenTicketValue.IsSet()) { OutReason = TEXT("no_job"); return false; }
	TArray<TPair<FName, int32>> Back;
	for (const FAshfallItemStack& S : OpenTicketValue->Inputs)
	{
		if (S.Quantity > 0)
		{
			Back.Emplace(S.ItemId, S.Quantity);
		}
	}
	if (SpentInputs)
	{
		for (const FName& Id : *SpentInputs)
		{
			if (TPair<FName, int32>* Row = Back.FindByPredicate([Id](const TPair<FName, int32>& X) { return !Id.IsNone() && X.Key == Id; }))
			{
				Row->Value--;
			}
		}
	}
	TArray<FChange> Delta;
	for (const TPair<FName, int32>& Row : Back)
	{
		if (Row.Value > 0 && PackRef.Spec(Row.Key))
		{
			Delta.Add(Row);
		}
	}
	if (Delta.Num() > 0 && !PackRef.TryApply(Delta, 0, OutReason))
	{
		return false;
	}
	OpenTicketValue.Reset();
	AssemblyBlob.Reset();
	AssemblyStageId.Reset();
	AssemblyStageLabel.Reset();
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return true;
}

TArray<FAshfallCraftIngredient> FAshfallCraftingModel::AssemblyWaitingFor() const
{
	TArray<FAshfallCraftIngredient> Result;
	if (!OpenTicketValue.IsSet() || OpenTicketValue->Waiting.Num() == 0)
	{
		return Result;
	}
	const FAshfallCraftRecipe* R = Recipe(OpenTicketValue->RecipeId);
	if (!R)
	{
		return Result;
	}
	for (const FAshfallCraftIngredient& I : R->Inputs)
	{
		if (!EarlyInput(I) && OpenTicketValue->Waiting.Contains(I.Stage))
		{
			Result.Add(I);
		}
	}
	return Result;
}

bool FAshfallCraftingModel::TopUpAssembly(FString& OutReason, TFunction<bool(const FString&)> Due)
{
	if (!OpenTicketValue.IsSet()) { OutReason = TEXT("no_job"); return false; }
	bool bAny = false;
	bool bMissing = false;
	FString Why = TEXT("ok");
	const TArray<FString> Stages = OpenTicketValue->Waiting;
	for (const FString& Stage : Stages)
	{
		if (Due && !Due(Stage))
		{
			continue;
		}
		FString R;
		if (ReserveStage(OpenTicketValue.GetValue(), Stage, OpenTicketValue->StationId, R))
		{
			bAny = true;
		}
		else
		{
			bMissing = true;
			Why = R;
		}
	}
	if (bAny)
	{
		Changed.Broadcast();
	}
	OutReason = bMissing ? Why : FString(TEXT("ok"));
	return !bMissing;
}

bool FAshfallCraftingModel::ReserveStage(FAshfallAssemblyTicket& Ticket, const FString& Stage, const FString& StationId, FString& OutReason)
{
	const FAshfallCraftRecipe* R = Recipe(Ticket.RecipeId);
	TArray<FAshfallCraftIngredient> Inputs;
	if (R)
	{
		for (const FAshfallCraftIngredient& I : R->Inputs)
		{
			if (!EarlyInput(I) && Same(I.Stage, Stage))
			{
				Inputs.Add(I);
			}
		}
	}
	if (Inputs.Num() == 0)
	{
		Ticket.Waiting.Remove(Stage);
		OutReason = TEXT("ok");
		return true;
	}
	// Carried tools take part in the search so a tagged input never claims the toolkit; only the inputs are reserved.
	const TArray<FName> Tools = CarriedTools(R->RequiredTools, StationId);
	TArray<FAshfallCraftIngredient> Requirements = Inputs;
	for (const FName& Tool : Tools)
	{
		Requirements.Emplace(TEXT("item"), Tool.ToString(), 1);
	}
	FUsed Allocated;
	if (!FAshfallIngredientAllocator::TryAllocate(&Requirements, &ItemList, [this](FName Id) { return Pool(Id); }, Allocated))
	{
		OutReason = TEXT("missing_ingredients");
		return false;
	}
	FUsed Used;
	for (const TPair<FName, int32>& Pair : Allocated)
	{
		const int32 N = Pair.Value - (Tools.Contains(Pair.Key) ? 1 : 0);
		if (N > 0)
		{
			Used.Emplace(Pair.Key, N);
		}
	}
	TArray<FChange> Delta;
	FUsed FromReserve;
	if (!SplitUse(Used, Delta, FromReserve)) { OutReason = TEXT("missing_ingredients"); return false; }
	if (Delta.Num() > 0 && !PackRef.TryApply(Delta, 0, OutReason)) { return false; }
	ConsumeReserve(FromReserve);
	for (const TPair<FName, int32>& Pair : Used)
	{
		ReconcileCarried(Pair.Key);
	}
	TArray<FAshfallItemStack> All;
	auto AddTo = [&All](FName Id, int32 N)
	{
		if (FAshfallItemStack* Row = All.FindByPredicate([Id](const FAshfallItemStack& S) { return S.ItemId == Id; }))
		{
			Row->Quantity += N;
		}
		else
		{
			All.Emplace(Id, N);
		}
	};
	for (const FAshfallItemStack& S : Ticket.Inputs)
	{
		if (S.Quantity > 0)
		{
			AddTo(S.ItemId, S.Quantity);
		}
	}
	for (const TPair<FName, int32>& Pair : Used)
	{
		AddTo(Pair.Key, Pair.Value);
	}
	All.Sort([](const FAshfallItemStack& A, const FAshfallItemStack& B) { return AshfallCraftingAssembly::NameLess(A.ItemId, B.ItemId); });
	Ticket.Inputs = All;
	Ticket.Waiting.Remove(Stage);
	OutReason = TEXT("ok");
	return true;
}

TFunction<FString(const FString&)> FAshfallCraftingModel::SlotLockFor(FAshfallCharacterModel* InCharacter)
{
	return [this, InCharacter](const FString& Slot) -> FString
	{
		if (!OpenTicketValue.IsSet() || !InCharacter)
		{
			return FString();
		}
		const FAshfallCraftWeapon* Weapon = FindWeapon(InCharacter->Equipped(Slot));
		return Weapon && OnBench(Weapon->Id) ? FAshfallCraftingText::ConditionReason(TEXT("on_bench"), this, GetLoadout(Weapon->Id)) : FString();
	};
}

FString FAshfallCraftingModel::BenchStateFor(const FString& WeaponId) const
{
	if (CanDrawWhileWaiting(WeaponId))
	{
		return TEXT("Ready for the field · donor housing at Brann’s");
	}
	return OnBench(WeaponId) ? FString(FAshfallCraftingText::OnBenchLabel) : FString();
}

// ---- Developer operations ------------------------------------------------------------------------------------------

bool FAshfallCraftingModel::DevFit(const FString& WeaponId, FName ItemId, EAshfallCraftQuality Q, FString& OutReason)
{
	FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	const FAshfallCraftModifier* Mod = L ? L->Modifier(ItemId) : nullptr;
	if (!L) { OutReason = TEXT("missing_weapon"); return false; }
	if (!Mod || !L->Accepts(Mod)) { OutReason = TEXT("wrong_slot"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	if (!PackRef.TryApply({ FChange(ItemId, 1) }, 0, OutReason)) { return false; }
	AddCarried(ItemId, Q, 1);
	const FString Slot = Mod->Slot;
	const FName Previous = L->Fitted(Slot);
	const EAshfallCraftQuality PreviousQ = L->Quality(Slot);
	TArray<FChange> Delta = { FChange(ItemId, -1) };
	if (!Previous.IsNone())
	{
		Delta.Emplace(Previous, 1);
	}
	if (!PackRef.TryApply(Delta, 0, OutReason))
	{
		FString Ignored;
		PackRef.TryApply({ FChange(ItemId, -1) }, 0, Ignored);
		ReconcileCarried(ItemId);
		return false;
	}
	TakeCarried(ItemId, Q);
	ReconcileCarried(ItemId);
	L->Set(Slot, ItemId, Q);
	if (!Previous.IsNone())
	{
		AddCarried(Previous, PreviousQ, 1);
	}
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return true;
}

bool FAshfallCraftingModel::DevStrip(const FString& WeaponId, const FString& Slot, FString& OutReason)
{
	FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L) { OutReason = TEXT("missing_weapon"); return false; }
	if (!L->HasSlot(Slot)) { OutReason = TEXT("wrong_slot"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	L->Set(Slot, NAME_None);
	OutReason = TEXT("ok");
	Changed.Broadcast();
	return true;
}

// ---- Crafted quality of carried parts ------------------------------------------------------------------------------

int32 FAshfallCraftingModel::CarriedQuality(FName ItemId, EAshfallCraftQuality Q)
{
	ReconcileCarried(ItemId);
	const int32 Total = PackRef.Quantity(ItemId);
	const TPair<int32, int32>* C = CarriedQualityMap.Find(ItemId);
	if (!C)
	{
		return Q == EAshfallCraftQuality::Standard ? Total : 0;
	}
	return Q == EAshfallCraftQuality::Rough ? C->Key : Q == EAshfallCraftQuality::Fine ? C->Value : FMath::Max(0, Total - C->Key - C->Value);
}

EAshfallCraftQuality FAshfallCraftingModel::TakeForEquip(FName ItemId)
{
	const EAshfallCraftQuality Q = BestCarried(ItemId);
	TakeCarried(ItemId, Q);
	return Q;
}

EAshfallCraftQuality FAshfallCraftingModel::BestCarried(FName ItemId)
{
	if (CarriedQuality(ItemId, EAshfallCraftQuality::Fine) > 0) return EAshfallCraftQuality::Fine;
	if (CarriedQuality(ItemId, EAshfallCraftQuality::Standard) > 0) return EAshfallCraftQuality::Standard;
	if (CarriedQuality(ItemId, EAshfallCraftQuality::Rough) > 0) return EAshfallCraftQuality::Rough;
	return EAshfallCraftQuality::Standard;
}

bool FAshfallCraftingModel::TrySpendGradedPart(FName ItemId, FName FittingPart, int32 Fee, FString& OutReason)
{
	if (Fee < 0) { OutReason = TEXT("invalid_fee"); return false; }
	const EAshfallCraftQuality Grade = BestCarried(ItemId);
	TArray<FChange> Parts = { FChange(ItemId, -1) };
	if (!FittingPart.IsNone())
	{
		Parts.Emplace(FittingPart, -1);
	}
	if (!PackRef.TryApply(Parts, -Fee, OutReason))
	{
		return false;
	}
	TakeCarried(ItemId, Grade);
	return true;
}

void FAshfallCraftingModel::AddCarried(FName ItemId, EAshfallCraftQuality Q, int32 N)
{
	if (ItemId.IsNone() || N <= 0 || Q == EAshfallCraftQuality::Standard)
	{
		ReconcileCarried(ItemId);
		return;
	}
	TPair<int32, int32>& C = CarriedQualityMap.FindOrAdd(ItemId, TPair<int32, int32>(0, 0));
	(Q == EAshfallCraftQuality::Rough ? C.Key : C.Value) += N;
	ReconcileCarried(ItemId);
}

void FAshfallCraftingModel::TakeCarried(FName ItemId, EAshfallCraftQuality Q)
{
	TPair<int32, int32>* C = ItemId.IsNone() || Q == EAshfallCraftQuality::Standard ? nullptr : CarriedQualityMap.Find(ItemId);
	if (!C)
	{
		return;
	}
	int32& Count = Q == EAshfallCraftQuality::Rough ? C->Key : C->Value;
	if (Count > 0)
	{
		Count--;
	}
	if (C->Key == 0 && C->Value == 0)
	{
		CarriedQualityMap.Remove(ItemId);
	}
}

void FAshfallCraftingModel::ReconcileCarried(FName ItemId)
{
	TPair<int32, int32>* C = ItemId.IsNone() ? nullptr : CarriedQualityMap.Find(ItemId);
	if (!C)
	{
		return;
	}
	// Units that left the pack by other ways (sold, stored, used) drop the recorded qualities first, Rough before Fine.
	int32 Over = C->Key + C->Value - PackRef.Quantity(ItemId);
	if (Over > 0)
	{
		const int32 R = FMath::Min(C->Key, Over);
		C->Key -= R;
		Over -= R;
		C->Value = FMath::Max(0, C->Value - Over);
	}
	if (C->Key <= 0 && C->Value <= 0)
	{
		CarriedQualityMap.Remove(ItemId);
	}
}

// ---- Handling ------------------------------------------------------------------------------------------------------

FAshfallWeaponHandling FAshfallCraftingModel::HandlingFor(const FString& WeaponId, FName WithModId, EAshfallCraftQuality Q) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId.IsEmpty() ? DefaultLoadout->WeaponId() : WeaponId);
	if (!L)
	{
		return FAshfallWeaponHandling();
	}
	FAshfallWeaponStats Stats = L->Stats();
	if (!WithModId.IsNone())
	{
		const FAshfallCraftModifier* Mod = L->Modifier(WithModId);
		if (Mod && L->Accepts(Mod))
		{
			Stats = L->Preview(Mod->Slot, WithModId, Q);
		}
	}
	return FAshfallWeaponHandlingRules::From(FAshfallWeaponStatPipeline::ApplyCharacter(Stats, CharacterPtr, L->WeaponId()));
}

FAshfallWeaponHandling FAshfallCraftingModel::HandlingWithout(const FString& WeaponId, const FString& Slot) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId.IsEmpty() ? DefaultLoadout->WeaponId() : WeaponId);
	if (!L)
	{
		return FAshfallWeaponHandling();
	}
	return FAshfallWeaponHandlingRules::From(FAshfallWeaponStatPipeline::ApplyCharacter(L->Preview(Slot, NAME_None), CharacterPtr, L->WeaponId()));
}

// ---- Save ----------------------------------------------------------------------------------------------------------

void FAshfallCraftingModel::CaptureAssembly(FAshfallCraftingState& State)
{
	TArray<FString> Made = HandMadeSet.Array();
	Made.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	State.HandMade = Made;
	State.BenchFinished = BenchFinished.Array();
	State.BenchFinished.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	TArray<FName> Keys;
	CarriedQualityMap.GetKeys(Keys);
	for (const FName& Id : Keys)
	{
		ReconcileCarried(Id);
		if (const TPair<int32, int32>* C = CarriedQualityMap.Find(Id))
		{
			State.CarriedQuality.Add({ Id, C->Key, C->Value });
		}
	}
	State.CarriedQuality.Sort([](const FAshfallQualityEntry& A, const FAshfallQualityEntry& B) { return AshfallCraftingAssembly::NameLess(A.ItemId, B.ItemId); });
	State.Bench.Reset();
	if (OpenTicketValue.IsSet())
	{
		FAshfallBenchTicketState B;
		B.RecipeId = OpenTicketValue->RecipeId;
		B.StationId = OpenTicketValue->StationId;
		B.WeaponId = OpenTicketValue->WeaponId;
		B.Inputs = OpenTicketValue->Inputs;
		B.StageId = AssemblyStageId;
		B.StageLabel = AssemblyStageLabel;
		B.Waiting = OpenTicketValue->Waiting;
		State.Bench = B;
	}
}

void FAshfallCraftingModel::RestoreAssembly(const FAshfallCraftingState* State, TArray<FString>& Skipped)
{
	HandMadeSet.Reset();
	BenchFinished.Reset();
	CarriedQualityMap.Reset();
	OpenTicketValue.Reset();
	AssemblyBlob.Reset();
	AssemblyStageId.Reset();
	AssemblyStageLabel.Reset();
	LastAssemblyValue.Reset();
	if (!State)
	{
		return;
	}
	if (State->HandMade.IsSet())
	{
		for (const FString& Id : State->HandMade.GetValue())
		{
			if (Recipe(Id))
			{
				HandMadeSet.Add(Id);
			}
		}
	}
	for (const FString& Id : State->BenchFinished)
	{
		if (Recipe(Id))
		{
			BenchFinished.Add(Id);
		}
	}
	// A save from before the bench (no handMade record) that already made a hands-on part on the timer keeps it as made.
	if (!State->HandMade.IsSet())
	{
		for (const FAshfallCountEntry& C : State->Crafted)
		{
			if (C.Count > 0 && HasAssembly(C.Id))
			{
				HandMadeSet.Add(C.Id);
			}
		}
	}
	for (const FAshfallQualityEntry& E : State->CarriedQuality)
	{
		if (!Item(E.ItemId))
		{
			continue;
		}
		const int32 R = FMath::Max(0, E.Rough);
		const int32 F = FMath::Max(0, E.Fine);
		if (R + F > 0)
		{
			// Reconciled against the pack on first read: the pack is restored separately.
			CarriedQualityMap.Add(E.ItemId, TPair<int32, int32>(R, F));
		}
	}
	if (State->Bench.IsSet() && !State->Bench->RecipeId.IsEmpty())
	{
		const FAshfallBenchTicketState& B = State->Bench.GetValue();
		// C# parity: a job without a weapon (armour) is not restored either (GetLoadout(null) is null in C#).
		if (!Recipe(B.RecipeId) || !GetLoadout(B.WeaponId))
		{
			Skipped.Add(B.RecipeId);
			return;
		}
		const TArray<FString> Late = LateStages(Recipe(B.RecipeId));
		FAshfallAssemblyTicket Ticket;
		Ticket.RecipeId = B.RecipeId;
		Ticket.StationId = B.StationId;
		Ticket.WeaponId = B.WeaponId;
		for (const FAshfallItemStack& S : B.Inputs)
		{
			if (S.Quantity > 0 && Item(S.ItemId))
			{
				Ticket.Inputs.Add(S);
			}
		}
		Ticket.bResumed = true;
		for (const FString& W : B.Waiting)
		{
			if (Late.Contains(W) && !Ticket.Waiting.Contains(W))
			{
				Ticket.Waiting.Add(W);
			}
		}
		OpenTicketValue = Ticket;
		AssemblyStageId = B.StageId;
		AssemblyStageLabel = B.StageLabel;
	}
}

// ---- dev.craft.* -----------------------------------------------------------------------------------------------------

bool FAshfallCraftDevCommands::IsId(const FString& Text)
{
	if (Text.Len() < 2 || Text.Len() > 64 || !(Text[0] >= 'a' && Text[0] <= 'z'))
	{
		return false;
	}
	for (const TCHAR C : Text)
	{
		if (!((C >= 'a' && C <= 'z') || (C >= '0' && C <= '9') || C == '_'))
		{
			return false;
		}
	}
	return true;
}

bool FAshfallCraftDevCommands::Execute(FAshfallCraftingModel& Model, const FString& Action, const TMap<FString, FString>& Args, FString& OutCode, FString& OutError,
	FString& OutNotice, bool& bOutCoolWeapon)
{
	bOutCoolWeapon = false;
	OutNotice.Reset();
	auto Fail = [&OutCode, &OutError](const TCHAR* Code, const FString& Error) { OutCode = Code; OutError = Error; return false; };
	const FString* WeaponArg = Args.Find(TEXT("weaponId"));
	const FString WeaponId = WeaponArg ? *WeaponArg : Model.Loadout().WeaponId();
	if (!IsId(WeaponId) || !Model.GetLoadout(WeaponId))
	{
		return Fail(TEXT("unknown_weapon"), TEXT("Unknown weapon id."));
	}
	FString Why;
	if (Action == TEXT("dev.craft.handmade"))
	{
		const FString* Recipe = Args.Find(TEXT("recipeId"));
		if (!Recipe || !IsId(*Recipe) || !Model.HasAssembly(*Recipe))
		{
			return Fail(TEXT("unknown_recipe"), TEXT("recipeId must name a recipe with a bench job."));
		}
		Model.MarkHandMade(*Recipe);
		OutNotice = TEXT("Recipe marked as made by hand.");
		return true;
	}
	if (Action == TEXT("dev.craft.fit"))
	{
		const FString* Item = Args.Find(TEXT("itemId"));
		const FString* QualityArg = Args.Find(TEXT("quality"));
		if (!Item || !IsId(*Item))
		{
			return Fail(TEXT("invalid_argument"), TEXT("itemId is required."));
		}
		EAshfallCraftQuality Quality = EAshfallCraftQuality::Standard;
		if (QualityArg && !AshfallTryParseCraftQuality(*QualityArg, Quality))
		{
			return Fail(TEXT("invalid_argument"), TEXT("quality is Rough, Standard or Fine."));
		}
		if (!Model.DevFit(WeaponId, FName(**Item), Quality, Why))
		{
			return Fail(TEXT("refused"), FAshfallCraftingText::Reason(Why, &Model, nullptr, FName(**Item)));
		}
		OutNotice = FAshfallCraftingText::WithQuality(&Model, FName(**Item), Quality, true) + TEXT(" fitted.");
		return true;
	}
	if (Action == TEXT("dev.craft.strip"))
	{
		const FString* Slot = Args.Find(TEXT("slot"));
		if (!Slot || !IsId(*Slot))
		{
			return Fail(TEXT("invalid_argument"), TEXT("slot is required."));
		}
		if (!Model.DevStrip(WeaponId, *Slot, Why))
		{
			return Fail(TEXT("refused"), FAshfallCraftingText::Reason(Why, &Model));
		}
		OutNotice = TEXT("Slot emptied.");
		return true;
	}
	if (Action == TEXT("dev.craft.heat"))
	{
		bOutCoolWeapon = true;
		return true;
	}
	return Fail(TEXT("unknown_action"), TEXT("Unknown developer operation."));
}
