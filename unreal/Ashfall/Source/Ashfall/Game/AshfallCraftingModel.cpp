// FAshfallCraftingModel: schematics, timed crafts, fitting, condition and the save (C# CraftingModel.cs). The hands-on bench,
// carried quality and handling are in AshfallCraftingAssembly.cpp, the pin in AshfallCraftingPin.cpp.
#include "Game/AshfallCraftingModel.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallIngredientAllocator.h"
#include "Game/AshfallJson.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallStashModel.h"
#define ASHFALL_CRAFTING_HAS_STASH 1
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace AshfallCrafting
{
	bool Same(const FString& A, const FString& B) { return A.Equals(B, ESearchCase::CaseSensitive); }
	bool OrdinalLess(const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; }
}
using AshfallCrafting::Same;

FString FAshfallRecipePartProgress::Counts() const
{
	return FString::Printf(TEXT("%d carried · %d in locker · %d still needed"), Carried, Locker, Needed);
}

bool FAshfallRecipePartProgress::Matches(const FAshfallCraftIngredient& Input, const FAshfallItemSpec* Item)
{
	return Item && (Input.IsItem() ? Item->Id == Input.ItemName() : Input.IsTag() && Item->HasTag(Input.Id));
}

FAshfallCraftingModel::FAshfallCraftingModel(TSharedRef<const FAshfallCraftingCatalog> InData, const TArray<FAshfallItemSpec>& InItems,
	FAshfallShopModel& InPack, TFunction<bool()> InHasWeapon, const FString& WeaponId, FAshfallCharacterModel* InCharacter)
	: DataRef(InData), ItemList(InItems), PackRef(InPack), HasWeaponFn(InHasWeapon ? MoveTemp(InHasWeapon) : TFunction<bool()>([] { return false; })),
	  CharacterPtr(InCharacter)
{
	const FAshfallCraftingCatalog& D = *DataRef;
	for (const FAshfallCraftWeapon& Weapon : D.Weapons)
	{
		if (Weapon.Id.IsEmpty())
		{
			continue;
		}
		const FAshfallCraftRecipe* Producer = nullptr;
		for (const FAshfallCraftRecipe& R : D.Recipes)
		{
			if (Same(R.OutputWeaponId, Weapon.Id) && (Weapon.RecipeId.IsEmpty() || Same(R.Id, Weapon.RecipeId)))
			{
				Producer = &R;
				break;
			}
		}
		if (!GetLoadout(Weapon.Id))
		{
			LoadoutList.Add(MakeUnique<FAshfallWeaponLoadout>(Weapon, D.Modifiers, Producer ? &Producer->OutputSlots : nullptr));
		}
	}
	checkf(LoadoutList.Num() > 0, TEXT("The crafting catalog has no weapons"));
	DefaultLoadout = GetLoadout(WeaponId.IsEmpty() ? FString(TEXT("weapon_scrap_pistol")) : WeaponId);
	if (!DefaultLoadout)
	{
		DefaultLoadout = LoadoutList[0].Get();
	}
	for (const FAshfallCraftRecipe& R : D.Recipes)
	{
		if (R.bKnownByDefault)
		{
			Known.Add(R.Id);
		}
	}
	if (CharacterPtr)
	{
		CharacterPtr->BindAttachmentWeight([this] { return FittedWeightKg(); });
	}
}

FAshfallCraftingModel::~FAshfallCraftingModel()
{
	// The character must not call back into a destroyed model.
	if (CharacterPtr)
	{
		CharacterPtr->BindAttachmentWeight(nullptr);
	}
}

TArray<FAshfallWeaponLoadout*> FAshfallCraftingModel::Loadouts() const
{
	TArray<FAshfallWeaponLoadout*> Result;
	for (const TUniquePtr<FAshfallWeaponLoadout>& L : LoadoutList)
	{
		Result.Add(L.Get());
	}
	return Result;
}

int32 FAshfallCraftingModel::ReserveQuantity(FName Id) const
{
#if ASHFALL_CRAFTING_HAS_STASH
	return Reserve ? Reserve->Quantity(Id) : 0;
#else
	return 0;
#endif
}

void FAshfallCraftingModel::ReserveConsume(FName Id, int32 Count)
{
#if ASHFALL_CRAFTING_HAS_STASH
	if (Reserve)
	{
		Reserve->Consume(Id, Count);
	}
#endif
}

bool FAshfallCraftingModel::ReserveActive() const
{
	return Reserve && (!ReserveOpen || ReserveOpen());
}

int32 FAshfallCraftingModel::Pool(FName Id) const
{
	return PackRef.Quantity(Id) + (ReserveActive() ? ReserveQuantity(Id) : 0);
}

float FAshfallCraftingModel::Weight(FName Id) const
{
	const FAshfallItemSpec* Spec = Id.IsNone() ? nullptr : PackRef.Spec(Id);
	return FMath::Max(0.f, Spec ? Spec->WeightKg : 0.f);
}

float FAshfallCraftingModel::FittedWeightKg() const
{
	float Total = 0.f;
	for (const TUniquePtr<FAshfallWeaponLoadout>& L : LoadoutList)
	{
		if (HasWeapon(L->WeaponId()))
		{
			for (const FAshfallWeaponLoadout::FFittedPair& Pair : L->FittedMods())
			{
				Total += Weight(Pair.Value);
			}
		}
	}
	return Total;
}

const FAshfallCraftRecipe* FAshfallCraftingModel::Recipe(const FString& RecipeId) const
{
	return RecipeId.IsEmpty() ? nullptr : DataRef->FindRecipe(RecipeId);
}

const FAshfallItemSpec* FAshfallCraftingModel::Item(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : ItemList.FindByPredicate([ItemId](const FAshfallItemSpec& X) { return X.Id == ItemId; });
}

FAshfallWeaponLoadout* FAshfallCraftingModel::GetLoadout(const FString& WeaponId) const
{
	if (WeaponId.IsEmpty())
	{
		return nullptr;
	}
	for (const TUniquePtr<FAshfallWeaponLoadout>& L : LoadoutList)
	{
		if (Same(L->WeaponId(), WeaponId))
		{
			return L.Get();
		}
	}
	return nullptr;
}

const FAshfallCraftWeapon* FAshfallCraftingModel::FindWeapon(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : DataRef->Weapons.FindByPredicate([ItemId](const FAshfallCraftWeapon& W) { return W.ItemId == ItemId; });
}

bool FAshfallCraftingModel::HasWeapon(const FString& WeaponId) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L)
	{
		return false;
	}
	if (L == DefaultLoadout && HasWeaponFn())
	{
		return true;
	}
	const FName ItemId = L->ItemId();
	return !ItemId.IsNone() && (PackRef.Quantity(ItemId) > 0
		|| (CharacterPtr && (CharacterPtr->Equipped(TEXT("primary")) == ItemId || CharacterPtr->Equipped(TEXT("secondary")) == ItemId)));
}

int32 FAshfallCraftingModel::CraftCount(const FString& RecipeId) const
{
	const int32* N = Crafted.Find(RecipeId);
	return N ? *N : 0;
}

bool FAshfallCraftingModel::Knows(const FString& RecipeId) const
{
	return !RecipeId.IsEmpty() && Known.Contains(RecipeId);
}

// ---- Unlocks -------------------------------------------------------------------------------------------------------

TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::UnlockWhere(const TCHAR* Type, const FString& Id)
{
	TArray<const FAshfallCraftRecipe*> Unlocked;
	for (const FAshfallCraftRecipe& R : DataRef->Recipes)
	{
		const bool bListed = R.Unlocks.ContainsByPredicate([Type, &Id](const FAshfallCraftUnlock& U) { return U.Type.Equals(Type, ESearchCase::CaseSensitive) && Same(U.Id, Id); });
		if (bListed)
		{
			bool bAlready = false;
			Known.Add(R.Id, &bAlready);
			if (!bAlready)
			{
				Unlocked.Add(&R);
			}
		}
	}
	if (Unlocked.Num() > 0)
	{
		Changed.Broadcast();
	}
	return Unlocked;
}

TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::Acquire(FName ItemId) { return UnlockWhere(TEXT("acquireItem"), ItemId.ToString()); }
TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::OrderStarted(const FString& OrderId) { return UnlockWhere(TEXT("orderStart"), OrderId); }
TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::ReadMagazine(FName MagazineId) { return UnlockWhere(TEXT("magazine"), MagazineId.ToString()); }
TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::Identify(const FString& TopicId) { return UnlockWhere(TEXT("identify"), TopicId); }

TArray<const FAshfallCraftRecipe*> FAshfallCraftingModel::MagazineRecipes(FName MagazineId) const
{
	const FString Id = MagazineId.ToString();
	TArray<const FAshfallCraftRecipe*> Result;
	for (const FAshfallCraftRecipe& R : DataRef->Recipes)
	{
		if (R.Unlocks.ContainsByPredicate([&Id](const FAshfallCraftUnlock& U) { return Same(U.Type, TEXT("magazine")) && Same(U.Id, Id); }))
		{
			Result.Add(&R);
		}
	}
	return Result;
}

bool FAshfallCraftingModel::OwnsMagazine(FName MagazineId) const
{
	const TArray<const FAshfallCraftRecipe*> Taught = MagazineRecipes(MagazineId);
	return Taught.Num() > 0 && !Taught.ContainsByPredicate([this](const FAshfallCraftRecipe* R) { return !Known.Contains(R->Id); });
}

bool FAshfallCraftingModel::NeedsIdentification(const FString& RecipeId) const
{
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	return R && !Known.Contains(R->Id) && R->Unlocks.ContainsByPredicate([](const FAshfallCraftUnlock& U) { return Same(U.Type, TEXT("identify")); });
}

const FAshfallItemSpec* FAshfallCraftingModel::UnidentifiedCarried(const FString& RecipeId) const
{
	if (!NeedsIdentification(RecipeId))
	{
		return nullptr;
	}
	for (const FAshfallCraftIngredient& Input : Recipe(RecipeId)->Inputs)
	{
		for (const FAshfallItemSpec& It : ItemList)
		{
			if (!It.IdentifyBy.IsEmpty() && PackRef.Quantity(It.Id) > 0 && (Input.IsItem() ? Input.ItemName() == It.Id : It.HasTag(Input.Id)))
			{
				return &It;
			}
		}
	}
	return nullptr;
}

bool FAshfallCraftingModel::NeedsIdentifying(FName ItemId) const
{
	const FAshfallItemSpec* Spec = Item(ItemId);
	if (!Spec || Spec->IdentifyBy.IsEmpty())
	{
		return false;
	}
	for (const FAshfallCraftRecipe& R : DataRef->Recipes)
	{
		if (NeedsIdentification(R.Id) && R.Inputs.ContainsByPredicate([Spec, ItemId](const FAshfallCraftIngredient& I) { return I.IsItem() ? I.ItemName() == ItemId : Spec->HasTag(I.Id); }))
		{
			return true;
		}
	}
	return false;
}

bool FAshfallCraftingModel::Unlock(const FString& RecipeId)
{
	if (!Recipe(RecipeId))
	{
		return false;
	}
	bool bAlready = false;
	Known.Add(RecipeId, &bAlready);
	if (bAlready)
	{
		return false;
	}
	Changed.Broadcast();
	return true;
}

// ---- Validation ----------------------------------------------------------------------------------------------------

bool FAshfallCraftingModel::CanCraft(const FString& RecipeId, const FString& StationId, FString& OutReason) const
{
	FUsed Used;
	return ValidateCraft(RecipeId, StationId, Used, OutReason);
}

bool FAshfallCraftingModel::ValidateCraft(const FString& RecipeId, const FString& StationId, FUsed& OutUsed, FString& OutReason,
	TFunction<bool(const FAshfallCraftIngredient&)> Include) const
{
	OutUsed.Reset();
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	if (!R) { OutReason = TEXT("unknown_recipe"); return false; }
	if (!Known.Contains(RecipeId)) { OutReason = TEXT("recipe_locked"); return false; }
	if (!R->StationId.IsEmpty() && !Same(R->StationId, StationId)) { OutReason = TEXT("wrong_station"); return false; }
	if (R->RequiredSchematics.ContainsByPredicate([this](const FString& Id) { return !Knows(Id); })) { OutReason = TEXT("missing_schematic"); return false; }
	if (!Meets(R->Requirements)) { OutReason = TEXT("unmet_requirements"); return false; }
	if (!HasTools(R->RequiredTools, StationId)) { OutReason = TEXT("missing_tool"); return false; }
	if (!R->RequiresWeaponId.IsEmpty() && !HasWeapon(R->RequiresWeaponId)) { OutReason = TEXT("missing_weapon"); return false; }
	if (!R->OutputWeaponId.IsEmpty())
	{
		const FAshfallWeaponLoadout* W = GetLoadout(R->OutputWeaponId);
		if (!W || W->ItemId() != R->OutputItemId || R->OutputQuantity != 1 || W->Slots() != R->OutputSlots)
		{
			OutReason = TEXT("invalid_recipe");
			return false;
		}
	}
	if (R->OutputQuantity < 1 || R->Inputs.ContainsByPredicate([R](const FAshfallCraftIngredient& I) { return I.IsItem() && I.ItemName() == R->OutputItemId; }))
	{
		OutReason = TEXT("invalid_recipe");
		return false;
	}
	const FAshfallItemSpec* Output = Item(R->OutputItemId);
	if (!Output) { OutReason = TEXT("unknown_item"); return false; }
	// Reusable tools take part in the same allocation search so a tagged ingredient can select another item; only carried
	// tools are reserved, and they are not consumed.
	const TArray<FName> Tools = CarriedTools(R->RequiredTools, StationId);
	TArray<FAshfallCraftIngredient> Requirements;
	for (const FAshfallCraftIngredient& I : R->Inputs)
	{
		if (!Include || Include(I))
		{
			Requirements.Add(I);
		}
	}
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
	for (const TPair<FName, int32>& Pair : Allocated)
	{
		const int32 N = Pair.Value - (Tools.Contains(Pair.Key) ? 1 : 0);
		if (N > 0)
		{
			OutUsed.Emplace(Pair.Key, N);
		}
	}
	if (Output->MaxStack > 0 && int64(PackRef.Quantity(Output->Id)) + R->OutputQuantity > Output->MaxStack)
	{
		OutReason = TEXT("output_stack_full");
		return false;
	}
	// Projected pack capacity (weight/slots) up front, so timed crafts never fail after finishing.
	TArray<FChange> Delta;
	for (const TPair<FName, int32>& Pair : OutUsed)
	{
		const int32 Take = FMath::Min(Pair.Value, PackRef.Quantity(Pair.Key));
		if (Take != 0)
		{
			Delta.Emplace(Pair.Key, -Take);
		}
	}
	Delta.Emplace(R->OutputItemId, R->OutputQuantity);
	FString PackReason;
	if (!PackRef.CanApply(Delta, 0, PackReason))
	{
		OutReason = Same(PackReason, TEXT("stack_full")) ? FString(TEXT("output_stack_full")) : PackReason;
		return false;
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCraftingModel::SplitUse(const FUsed& Used, TArray<FChange>& OutDelta, FUsed& OutFromReserve) const
{
	OutDelta.Reset();
	OutFromReserve.Reset();
	for (const TPair<FName, int32>& Pair : Used)
	{
		const int32 Carried = PackRef.Quantity(Pair.Key);
		if (Pair.Value - Carried > 0)
		{
			OutFromReserve.Emplace(Pair.Key, Pair.Value - Carried);
		}
		const int32 Take = FMath::Min(Pair.Value, Carried);
		if (Take != 0)
		{
			OutDelta.Emplace(Pair.Key, -Take);
		}
	}
	if (OutFromReserve.Num() > 0)
	{
		if (!ReserveActive())
		{
			return false;
		}
		for (const TPair<FName, int32>& Pair : OutFromReserve)
		{
			if (ReserveQuantity(Pair.Key) < Pair.Value)
			{
				return false;
			}
		}
	}
	return true;
}

void FAshfallCraftingModel::ConsumeReserve(const FUsed& FromReserve)
{
	for (const TPair<FName, int32>& Pair : FromReserve)
	{
		ReserveConsume(Pair.Key, Pair.Value);
	}
}

bool FAshfallCraftingModel::ApplyPackOrAttachment(const TArray<FChange>& Delta, float AttachmentDelta, bool bAttachment, FString& OutReason)
{
	return bAttachment && CharacterPtr ? CharacterPtr->TryTransferAttachment(Delta, AttachmentDelta, OutReason) : PackRef.TryApply(Delta, 0, OutReason);
}

// ---- Timed crafting ------------------------------------------------------------------------------------------------

float FAshfallCraftingModel::CraftSeconds(const FString& RecipeId) const
{
	const FAshfallCraftRecipe* R = Recipe(RecipeId);
	return R && R->CraftSeconds > 0 ? R->CraftSeconds : 0.f;
}

bool FAshfallCraftingModel::BeginCraft(const FString& RecipeId, const FString& StationId, float Now, FString& OutReason)
{
	if (CraftJob.IsValid() || RepairJobValue.IsValid()) { OutReason = TEXT("busy"); return false; }
	if (OnBenchRecipe(RecipeId)) { OutReason = TEXT("on_bench"); return false; }
	FUsed Used;
	if (!ValidateCraft(RecipeId, StationId, Used, OutReason)) { return false; }
	if (NeedsHandMade(RecipeId)) { OutReason = TEXT("hand_made_first"); return false; }
	const float Seconds = CraftSeconds(RecipeId);
	if (Seconds <= 0)
	{
		return TryCraft(RecipeId, StationId, OutReason);
	}
	CraftJob = MakeShared<FAshfallCraftJob>(RecipeId, StationId, Now, Seconds);
	OutReason = TEXT("started");
	return true;
}

EAshfallCraftTick FAshfallCraftingModel::TickCraft(float Now, TSharedPtr<FAshfallCraftJob>& OutJob, FString& OutReason)
{
	OutJob = CraftJob;
	OutReason = TEXT("ok");
	if (!OutJob.IsValid() || !OutJob->Done(Now))
	{
		return EAshfallCraftTick::None;
	}
	CraftJob.Reset();
	return TryCraft(OutJob->RecipeId, OutJob->StationId, OutReason) ? EAshfallCraftTick::Completed : EAshfallCraftTick::Failed;
}

bool FAshfallCraftingModel::CancelCraft(TSharedPtr<FAshfallCraftJob>& OutJob)
{
	OutJob = CraftJob;
	CraftJob.Reset();
	return OutJob.IsValid();
}

void FAshfallCraftingModel::Award(const FAshfallCraftRecipe& InRecipe, int32 CraftsBefore)
{
	LastAwardValue.Reset();
	if (!CharacterPtr)
	{
		return;
	}
	FAshfallCraftAward A;
	A.RecipeId = InRecipe.Id;
	A.Skill = InRecipe.Skill;
	const int32 LevelBefore = CharacterPtr->Level();
	FString Why;
	if (InRecipe.CraftXp > 0 && CharacterPtr->GrantExperience(InRecipe.CraftXp, Why))
	{
		A.Xp = InRecipe.CraftXp;
	}
	A.Levels = CharacterPtr->Level() - LevelBefore;
	if (!InRecipe.Skill.IsEmpty() && InRecipe.SkillUse > 0)
	{
		A.SkillGain = UseGain(&InRecipe, CraftsBefore);
		int32 Whole = 0;
		if (A.SkillGain > 0 && CharacterPtr->GrantSkillUse(InRecipe.Skill, A.SkillGain, Whole))
		{
			A.SkillPoints = Whole;
		}
		else
		{
			A.SkillGain = 0;
		}
	}
	if (A.Xp == 0 && A.SkillGain <= 0)
	{
		return;
	}
	LastAwardValue = A;
}

float FAshfallCraftingModel::UseGain(const FAshfallCraftRecipe* InRecipe, int32 CraftsBefore) const
{
	if (!InRecipe || InRecipe->Skill.IsEmpty() || InRecipe->SkillUse <= 0)
	{
		return 0.f;
	}
	float Gain = InRecipe->SkillUse * float(FMath::Pow(double(FMath::Max(0.f, FMath::Min(1.f, DataRef->UseRepeatFactor))), double(FMath::Max(0, CraftsBefore))));
	Gain = FMath::Min(Gain, FMath::Max(0.f, DataRef->UseGainCap));
	return Gain < .05f ? 0.f : Gain;
}

bool FAshfallCraftingModel::TryCraft(const FString& RecipeId, const FString& StationId, FString& OutReason)
{
	// A recipe with a bench job is made by hand while the bench can run it.
	if (OnBenchRecipe(RecipeId)) { OutReason = TEXT("on_bench"); return false; }
	FUsed Used;
	if (!ValidateCraft(RecipeId, StationId, Used, OutReason)) { return false; }
	if (NeedsHandMade(RecipeId)) { OutReason = TEXT("hand_made_first"); return false; }
	const FAshfallCraftRecipe& R = *Recipe(RecipeId);
	if (CraftsValue == MAX_int32 || CraftCount(RecipeId) == MAX_int32) { OutReason = TEXT("overflow"); return false; }
	// The pack's units first; whatever it lacks comes out of the reserve after the pack commits.
	TArray<FChange> Delta;
	FUsed FromReserve;
	if (!SplitUse(Used, Delta, FromReserve)) { OutReason = TEXT("missing_ingredients"); return false; }
	Delta.Emplace(R.OutputItemId, R.OutputQuantity);
	if (!PackRef.TryApply(Delta, 0, OutReason)) { return false; }
	ConsumeReserve(FromReserve);
	const int32 Before = CraftCount(RecipeId);
	CraftsValue++;
	Crafted.Add(RecipeId, Before + 1);
	Award(R, Before);
	Changed.Broadcast();
	return true;
}

// ---- Fitting -------------------------------------------------------------------------------------------------------

bool FAshfallCraftingModel::CanFit(const FString& WeaponId, FName ItemId, FString& OutReason, const FString& StationId) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L || !HasWeapon(WeaponId)) { OutReason = TEXT("missing_weapon"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	const FAshfallCraftModifier* Mod = L->Modifier(ItemId);
	if (!Mod) { OutReason = TEXT("not_a_mod"); return false; }
	if (!L->Accepts(Mod)) { OutReason = TEXT("wrong_slot"); return false; }
	if (!Meets(Mod->Requirements)) { OutReason = TEXT("unmet_requirements"); return false; }
	if (!HasTools(Mod->RequiredTools, StationId)) { OutReason = TEXT("missing_tool"); return false; }
	if (L->Fitted(Mod->Slot) == ItemId) { OutReason = TEXT("already_fitted"); return false; }
	if (PackRef.Quantity(ItemId) < 1) { OutReason = TEXT("not_carried"); return false; }
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCraftingModel::TryFit(const FString& WeaponId, FName ItemId, FString& OutReason, const FString& StationId)
{
	if (!CanFit(WeaponId, ItemId, OutReason, StationId))
	{
		return false;
	}
	FAshfallWeaponLoadout& L = *GetLoadout(WeaponId);
	const FAshfallCraftModifier* Mod = L.Modifier(ItemId);
	const FString Slot = Mod->Slot;
	const FName Previous = L.Fitted(Slot);
	const EAshfallCraftQuality PreviousQ = L.Quality(Slot);
	const EAshfallCraftQuality Q = BestCarried(ItemId);
	TArray<FChange> Delta = { FChange(ItemId, -1) };
	if (!Previous.IsNone())
	{
		Delta.Emplace(Previous, 1);
	}
	const float AttachmentDelta = Weight(ItemId) - Weight(Previous);
	if (!ApplyPackOrAttachment(Delta, AttachmentDelta, true, OutReason))
	{
		return false;
	}
	TakeCarried(ItemId, Q);
	ReconcileCarried(ItemId);
	L.Set(Slot, ItemId, Q);
	if (!Previous.IsNone())
	{
		AddCarried(Previous, PreviousQ, 1);
	}
	Changed.Broadcast();
	return true;
}

bool FAshfallCraftingModel::TryRemove(const FString& WeaponId, const FString& Slot, FString& OutReason)
{
	FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L || !HasWeapon(WeaponId)) { OutReason = TEXT("missing_weapon"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	if (!L->HasSlot(Slot)) { OutReason = TEXT("wrong_slot"); return false; }
	const FName Current = L->Fitted(Slot);
	if (Current.IsNone()) { OutReason = TEXT("empty_slot"); return false; }
	const EAshfallCraftQuality Q = L->Quality(Slot);
	if (!ApplyPackOrAttachment({ FChange(Current, 1) }, -Weight(Current), true, OutReason))
	{
		return false;
	}
	L->Set(Slot, NAME_None);
	AddCarried(Current, Q, 1);
	Changed.Broadcast();
	return true;
}

TArray<FAshfallItemStack> FAshfallCraftingModel::LoseWeapon(const FString& WeaponId)
{
	TArray<FAshfallItemStack> Lost;
	FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L || OnBench(WeaponId))
	{
		return Lost;
	}
	const TArray<FAshfallWeaponLoadout::FFittedPair> Fitted = L->FittedMods();
	for (const FAshfallWeaponLoadout::FFittedPair& Pair : Fitted)
	{
		Lost.Emplace(Pair.Value, 1);
		L->Set(Pair.Key, NAME_None);
	}
	L->ResetCondition();
	Changed.Broadcast();
	return Lost;
}

int32 FAshfallCraftingModel::Available(const FAshfallCraftIngredient& Input) const
{
	if (Input.IsItem())
	{
		return Pool(Input.ItemName());
	}
	int64 Total = 0;
	for (const FAshfallItemSpec& It : ItemList)
	{
		if (It.HasTag(Input.Id))
		{
			Total += Pool(It.Id);
		}
	}
	return int32(FMath::Min<int64>(MAX_int32, Total));
}

int32 FAshfallCraftingModel::FromReserve(const FAshfallCraftIngredient& Input) const
{
	if (!ReserveActive())
	{
		return 0;
	}
	if (Input.IsItem())
	{
		return ReserveQuantity(Input.ItemName());
	}
	int64 Total = 0;
	for (const FAshfallItemSpec& It : ItemList)
	{
		if (It.HasTag(Input.Id))
		{
			Total += ReserveQuantity(It.Id);
		}
	}
	return int32(FMath::Min<int64>(MAX_int32, Total));
}

FString FAshfallCraftingModel::UnmetRequirement(const FAshfallCraftRecipe* InRecipe) const
{
	if (!InRecipe || InRecipe->Requirements.Num() == 0)
	{
		return FString();
	}
	if (!CharacterPtr)
	{
		return TEXT("Requires a character.");
	}
	FString Why;
	return CharacterPtr->Meets(InRecipe->Requirements, Why) ? FString() : Why;
}

bool FAshfallCraftingModel::Meets(const TArray<FAshfallCraftRequirement>& Requirements) const
{
	FString Why;
	return Requirements.Num() == 0 || (CharacterPtr && CharacterPtr->Meets(Requirements, Why));
}

bool FAshfallCraftingModel::ToolProvided(const FString& Tool, const FString& StationId, FName& OutCarried) const
{
	OutCarried = NAME_None;
	if (Tool.IsEmpty())
	{
		return false;
	}
	if (!StationId.IsEmpty())
	{
		const FAshfallCraftStation* Station = DataRef->Stations.FindByPredicate([&StationId](const FAshfallCraftStation& S) { return Same(S.Id, StationId); });
		if (Station && Station->Tools.ContainsByPredicate([&Tool](const FString& T) { return Same(T, Tool); }))
		{
			return true;
		}
	}
	const FName ToolName(*Tool);
	if (PackRef.Quantity(ToolName) > 0)
	{
		OutCarried = ToolName;
		return true;
	}
	for (const FAshfallItemSpec& It : ItemList)
	{
		if (It.HasTag(Tool) && PackRef.Quantity(It.Id) > 0)
		{
			OutCarried = It.Id;
			return true;
		}
	}
	return false;
}

bool FAshfallCraftingModel::HasTools(const TArray<FString>& Tools, const FString& StationId) const
{
	for (const FString& Tool : Tools)
	{
		FName Carried;
		if (!ToolProvided(Tool, StationId, Carried))
		{
			return false;
		}
	}
	return true;
}

TArray<FName> FAshfallCraftingModel::CarriedTools(const TArray<FString>& Tools, const FString& StationId) const
{
	TArray<FName> Result;
	for (const FString& Tool : Tools)
	{
		FName Carried;
		if (ToolProvided(Tool, StationId, Carried) && !Carried.IsNone())
		{
			Result.AddUnique(Carried);
		}
	}
	return Result;
}

TArray<FString> FAshfallCraftingModel::MissingTools(const TArray<FString>& Tools, const FString& StationId) const
{
	TArray<FString> Result;
	for (const FString& Tool : Tools)
	{
		FName Carried;
		if (!Tool.IsEmpty() && !ToolProvided(Tool, StationId, Carried) && !Result.Contains(Tool))
		{
			Result.Add(Tool);
		}
	}
	return Result;
}

FString FAshfallCraftingModel::ToolState(const FString& Tool, const FString& StationId) const
{
	FName Carried;
	if (!ToolProvided(Tool, StationId, Carried))
	{
		return TEXT("missing");
	}
	return Carried.IsNone() ? TEXT("bench") : TEXT("carried");
}

TArray<const FAshfallItemSpec*> FAshfallCraftingModel::ToolItems(const FString& Tool) const
{
	TArray<const FAshfallItemSpec*> Result;
	const FName ToolName = Tool.IsEmpty() ? NAME_None : FName(*Tool);
	for (const FAshfallItemSpec& It : ItemList)
	{
		if ((!ToolName.IsNone() && It.Id == ToolName) || It.HasTag(Tool))
		{
			Result.Add(&It);
		}
	}
	return Result;
}

const FAshfallItemSpec* FAshfallCraftingModel::Gift(const FString& TopicId, TFunctionRef<bool(const FString&)> HasFlag, FString& OutFlag)
{
	OutFlag.Reset();
	const FAshfallNodeGift* G = DataRef->NodeGifts.FindByPredicate([&TopicId](const FAshfallNodeGift& X) { return Same(X.Topic, TopicId); });
	if (!G)
	{
		return nullptr;
	}
	if (!G->Flag.IsEmpty() && HasFlag(G->Flag))
	{
		return nullptr;
	}
	const FAshfallItemSpec* Spec = Item(G->ItemId);
	if (!Spec || PackRef.Quantity(Spec->Id) > 0)
	{
		return nullptr;
	}
	// A full or overloaded pack refuses the gift and leaves the flag unset, so the colonist offers it again next time.
	FString Why;
	if (!PackRef.TryApply({ FChange(Spec->Id, FMath::Max(1, G->Quantity)) }, 0, Why))
	{
		return nullptr;
	}
	OutFlag = G->Flag;
	Changed.Broadcast();
	return Spec;
}

// ---- Condition: field repair and bench overhaul --------------------------------------------------------------------

bool FAshfallCraftingModel::CanFieldRepair(const FString& WeaponId, FString& OutReason) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L || !HasWeapon(WeaponId)) { OutReason = TEXT("missing_weapon"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	if (!L->HasCondition()) { OutReason = TEXT("no_condition"); return false; }
	if (FAshfallWeaponCondition::IsBroken(L, &Condition())) { OutReason = TEXT("broken"); return false; }
	// At (or within one repair's cap loss of) its best: a fix would gain nothing.
	if (RepairGain(WeaponId) <= .001f) { OutReason = TEXT("in_good_order"); return false; }
	FName Carried;
	if (!ToolProvided(Condition().RepairTool, FString(), Carried)) { OutReason = TEXT("missing_tool"); return false; }
	if (RepairJobValue.IsValid() || CraftJob.IsValid()) { OutReason = TEXT("busy"); return false; }
	OutReason = TEXT("ok");
	return true;
}

float FAshfallCraftingModel::RepairGain(const FString& WeaponId) const
{
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L)
	{
		return 0.f;
	}
	const float Amount = FAshfallWeaponCondition::NextRepairAmount(L, &Condition());
	const float Cap = FMath::Max(0.f, L->MaxDurability() - Condition().CapLossPerRepair);
	return FMath::Max(0.f, FMath::Min(Cap, L->Durability() + Amount) - L->Durability());
}

bool FAshfallCraftingModel::BeginRepair(const FString& WeaponId, float Now, FString& OutReason)
{
	if (!CanFieldRepair(WeaponId, OutReason))
	{
		return false;
	}
	RepairJobValue = MakeShared<FAshfallCraftJob>(WeaponId, FString(), Now, Condition().RepairSeconds);
	OutReason = TEXT("started");
	return true;
}

EAshfallCraftTick FAshfallCraftingModel::TickRepair(float Now, TSharedPtr<FAshfallCraftJob>& OutJob, FString& OutReason, float& OutAmount)
{
	OutJob = RepairJobValue;
	OutReason = TEXT("ok");
	OutAmount = 0.f;
	if (!OutJob.IsValid() || !OutJob->Done(Now))
	{
		return EAshfallCraftTick::None;
	}
	RepairJobValue.Reset();
	if (!CanFieldRepair(OutJob->RecipeId, OutReason))
	{
		return EAshfallCraftTick::Failed;
	}
	FAshfallWeaponLoadout& L = *GetLoadout(OutJob->RecipeId);
	const float Before = L.Durability();
	L.ApplyRepair(FAshfallWeaponCondition::NextRepairAmount(&L, &Condition()), Condition().CapLossPerRepair);
	OutAmount = L.Durability() - Before;
	Changed.Broadcast();
	return EAshfallCraftTick::Completed;
}

bool FAshfallCraftingModel::CancelRepair(TSharedPtr<FAshfallCraftJob>& OutJob)
{
	OutJob = RepairJobValue;
	RepairJobValue.Reset();
	return OutJob.IsValid();
}

bool FAshfallCraftingModel::CanOverhaul(const FString& WeaponId, const FString& StationId, FString& OutReason) const
{
	FUsed Used;
	return ValidateOverhaul(WeaponId, StationId, Used, OutReason);
}

bool FAshfallCraftingModel::ValidateOverhaul(const FString& WeaponId, const FString& StationId, FUsed& OutUsed, FString& OutReason) const
{
	OutUsed.Reset();
	const FAshfallWeaponLoadout* L = GetLoadout(WeaponId);
	if (!L || !HasWeapon(WeaponId)) { OutReason = TEXT("missing_weapon"); return false; }
	if (OnBench(WeaponId)) { OutReason = TEXT("on_bench"); return false; }
	if (!L->HasCondition()) { OutReason = TEXT("no_condition"); return false; }
	if (!Condition().OverhaulStationId.IsEmpty() && !Same(Condition().OverhaulStationId, StationId)) { OutReason = TEXT("wrong_station"); return false; }
	if (L->Repairs() == 0 && L->MaxDurability() >= L->Base().Durability - .001f && L->Durability() >= L->MaxDurability() - .001f)
	{
		OutReason = TEXT("in_good_order");
		return false;
	}
	if (CraftJob.IsValid() || RepairJobValue.IsValid()) { OutReason = TEXT("busy"); return false; }
	if (!FAshfallIngredientAllocator::TryAllocate(&Condition().OverhaulInputs, &ItemList, [this](FName Id) { return Pool(Id); }, OutUsed))
	{
		OutReason = TEXT("missing_ingredients");
		return false;
	}
	OutReason = TEXT("ok");
	return true;
}

bool FAshfallCraftingModel::TryOverhaul(const FString& WeaponId, const FString& StationId, FString& OutReason)
{
	FUsed Used;
	if (!ValidateOverhaul(WeaponId, StationId, Used, OutReason))
	{
		return false;
	}
	TArray<FChange> Delta;
	FUsed FromReserve;
	if (!SplitUse(Used, Delta, FromReserve)) { OutReason = TEXT("missing_ingredients"); return false; }
	if (Delta.Num() > 0 && !PackRef.TryApply(Delta, 0, OutReason)) { return false; }
	ConsumeReserve(FromReserve);
	GetLoadout(WeaponId)->ResetCondition();
	Changed.Broadcast();
	OutReason = TEXT("ok");
	return true;
}

// ---- Save ----------------------------------------------------------------------------------------------------------

TArray<FAshfallSlotEntry> FAshfallCraftingModel::CaptureSlots(const FAshfallWeaponLoadout& InLoadout)
{
	TArray<FAshfallSlotEntry> Result;
	for (const FAshfallWeaponLoadout::FFittedPair& Pair : InLoadout.FittedMods())
	{
		const EAshfallCraftQuality Q = InLoadout.Quality(Pair.Key);
		Result.Add({ Pair.Key, Pair.Value, Q == EAshfallCraftQuality::Standard ? FString() : AshfallCraftQuality::ToString(Q) });
	}
	Result.Sort([](const FAshfallSlotEntry& A, const FAshfallSlotEntry& B) { return AshfallCrafting::OrdinalLess(A.Slot, B.Slot); });
	return Result;
}

static TMap<FString, EAshfallCraftQuality> SlotQualities(const TArray<FAshfallSlotEntry>& Slots)
{
	TMap<FString, EAshfallCraftQuality> Result;
	for (const FAshfallSlotEntry& Entry : Slots)
	{
		if (!Result.Contains(Entry.Slot))
		{
			EAshfallCraftQuality Q = EAshfallCraftQuality::Standard;
			if (Same(Entry.Quality, TEXT("Rough"))) Q = EAshfallCraftQuality::Rough;
			else if (Same(Entry.Quality, TEXT("Fine"))) Q = EAshfallCraftQuality::Fine;
			Result.Add(Entry.Slot, Q);
		}
	}
	return Result;
}

static TArray<FAshfallWeaponLoadout::FFittedPair> SlotPairs(const TArray<FAshfallSlotEntry>& Slots)
{
	TArray<FAshfallWeaponLoadout::FFittedPair> Result;
	for (const FAshfallSlotEntry& Entry : Slots)
	{
		Result.Emplace(Entry.Slot, Entry.ItemId);
	}
	return Result;
}

FAshfallCraftingState FAshfallCraftingModel::Capture()
{
	FAshfallCraftingState State;
	State.PinnedRecipe = PinnedRecipeIdValue;
	State.Known = Known.Array();
	State.Known.Sort(AshfallCrafting::OrdinalLess);
	for (const TPair<FString, int32>& Pair : Crafted)
	{
		State.Crafted.Add({ Pair.Key, Pair.Value });
	}
	State.Crafted.Sort([](const FAshfallCountEntry& A, const FAshfallCountEntry& B) { return AshfallCrafting::OrdinalLess(A.Id, B.Id); });
	State.Crafts = CraftsValue;
	State.Fitted = CaptureSlots(*DefaultLoadout);
	TArray<FAshfallWeaponLoadout*> Sorted = Loadouts();
	Sorted.Sort([](const FAshfallWeaponLoadout& A, const FAshfallWeaponLoadout& B) { return AshfallCrafting::OrdinalLess(A.WeaponId(), B.WeaponId()); });
	for (const FAshfallWeaponLoadout* L : Sorted)
	{
		FAshfallWeaponLoadoutState& W = State.Weapons.AddDefaulted_GetRef();
		W.WeaponId = L->WeaponId();
		W.Fitted = CaptureSlots(*L);
		W.ConditionVersion = L->HasCondition() ? 1 : 0;
		W.Durability = L->Durability();
		W.MaxDurability = L->MaxDurability();
		W.Repairs = L->Repairs();
	}
	CaptureAssembly(State);
	return State;
}

TArray<FString> FAshfallCraftingModel::Restore(const FAshfallCraftingState* State)
{
	TArray<FString> Skipped;
	CraftJob.Reset(); // a fabrication in progress is never saved: nothing was consumed, so nothing is lost
	LastAwardValue.Reset();
	Known.Reset();
	Crafted.Reset();
	CraftsValue = 0;
	RepairJobValue.Reset();
	for (const TUniquePtr<FAshfallWeaponLoadout>& L : LoadoutList)
	{
		L->Replace(nullptr);
		L->ResetCondition();
	}
	for (const FAshfallCraftRecipe& R : DataRef->Recipes)
	{
		if (R.bKnownByDefault)
		{
			Known.Add(R.Id);
		}
	}
	if (State)
	{
		for (const FString& Id : State->Known)
		{
			if (Recipe(Id)) Known.Add(Id);
			else if (!Id.IsEmpty()) Skipped.Add(Id);
		}
		int64 Sum = 0;
		for (const FAshfallCountEntry& C : State->Crafted)
		{
			if (Recipe(C.Id) && C.Count > 0)
			{
				Crafted.Add(C.Id, C.Count);
			}
		}
		for (const TPair<FString, int32>& Pair : Crafted)
		{
			Sum += Pair.Value;
		}
		CraftsValue = int32(FMath::Min<int64>(MAX_int32, FMath::Max<int64>(FMath::Max(0, State->Crafts), Sum)));
		if (State->Weapons.Num() > 0)
		{
			TSet<FString> Restored;
			for (const FAshfallWeaponLoadoutState& Saved : State->Weapons)
			{
				FAshfallWeaponLoadout* L = GetLoadout(Saved.WeaponId);
				bool bAlready = false;
				if (L)
				{
					Restored.Add(Saved.WeaponId, &bAlready);
				}
				if (!L || bAlready)
				{
					if (!Saved.WeaponId.IsEmpty())
					{
						Skipped.Add(Saved.WeaponId);
					}
					continue;
				}
				const TArray<FAshfallWeaponLoadout::FFittedPair> Pairs = SlotPairs(Saved.Fitted);
				const TMap<FString, EAshfallCraftQuality> Qualities = SlotQualities(Saved.Fitted);
				Skipped.Append(L->Replace(&Pairs, &Qualities));
				// Saves before Phase 3 carry no condition (conditionVersion 0): the weapon loads at full condition.
				if (Saved.ConditionVersion >= 1 && L->HasCondition())
				{
					L->SetCondition(Saved.Durability, Saved.MaxDurability, Saved.Repairs);
				}
			}
		}
		else
		{
			const TArray<FAshfallWeaponLoadout::FFittedPair> Pairs = SlotPairs(State->Fitted);
			const TMap<FString, EAshfallCraftQuality> Qualities = SlotQualities(State->Fitted);
			Skipped.Append(DefaultLoadout->Replace(&Pairs, &Qualities));
		}
	}
	const FString Pinned = State ? State->PinnedRecipe : FString();
	PinnedRecipeIdValue = Knows(Pinned) ? Pinned : FString();
	if (!Pinned.IsEmpty() && PinnedRecipeIdValue.IsEmpty())
	{
		Skipped.Add(Pinned);
	}
	RestoreAssembly(State, Skipped);
	Changed.Broadcast();
	return Skipped;
}

// ---- Save JSON -----------------------------------------------------------------------------------------------------

namespace AshfallCraftingStateJson
{
	using namespace AshfallJson;

	static TArray<TSharedPtr<FJsonValue>> Strings(const TArray<FString>& Values)
	{
		TArray<TSharedPtr<FJsonValue>> Result;
		for (const FString& V : Values)
		{
			Result.Add(MakeShared<FJsonValueString>(V));
		}
		return Result;
	}

	static TArray<TSharedPtr<FJsonValue>> Slots(const TArray<FAshfallSlotEntry>& Values)
	{
		TArray<TSharedPtr<FJsonValue>> Result;
		for (const FAshfallSlotEntry& S : Values)
		{
			const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("slot"), S.Slot);
			O->SetStringField(TEXT("itemId"), S.ItemId.IsNone() ? FString() : S.ItemId.ToString());
			O->SetStringField(TEXT("quality"), S.Quality);
			Result.Add(MakeShared<FJsonValueObject>(O));
		}
		return Result;
	}

	static TArray<TSharedPtr<FJsonValue>> Stacks(const TArray<FAshfallItemStack>& Values)
	{
		TArray<TSharedPtr<FJsonValue>> Result;
		for (const FAshfallItemStack& S : Values)
		{
			const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("itemId"), S.ItemId.IsNone() ? FString() : S.ItemId.ToString());
			O->SetNumberField(TEXT("quantity"), S.Quantity);
			Result.Add(MakeShared<FJsonValueObject>(O));
		}
		return Result;
	}

	static FName Name(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		const FString Text = GetString(O, Field);
		return Text.IsEmpty() ? NAME_None : FName(*Text);
	}

	static TArray<FAshfallSlotEntry> ReadSlots(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<FAshfallSlotEntry> Result;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, Field))
		{
			Result.Add({ GetString(Row, TEXT("slot")), Name(Row, TEXT("itemId")), GetString(Row, TEXT("quality")) });
		}
		return Result;
	}

	static TArray<FAshfallItemStack> ReadStacks(const TSharedPtr<FJsonObject>& O, const TCHAR* Field)
	{
		TArray<FAshfallItemStack> Result;
		for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(O, Field))
		{
			Result.Emplace(Name(Row, TEXT("itemId")), GetInt(Row, TEXT("quantity")));
		}
		return Result;
	}
}

TSharedRef<FJsonObject> FAshfallCraftingState::ToJson() const
{
	using namespace AshfallCraftingStateJson;
	const TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetArrayField(TEXT("known"), Strings(Known));
	O->SetStringField(TEXT("pinnedRecipe"), PinnedRecipe);
	TArray<TSharedPtr<FJsonValue>> CraftedRows;
	for (const FAshfallCountEntry& C : Crafted)
	{
		const TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("id"), C.Id);
		Row->SetNumberField(TEXT("count"), C.Count);
		CraftedRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("crafted"), CraftedRows);
	O->SetNumberField(TEXT("crafts"), Crafts);
	O->SetArrayField(TEXT("fitted"), Slots(Fitted));
	TArray<TSharedPtr<FJsonValue>> WeaponRows;
	for (const FAshfallWeaponLoadoutState& W : Weapons)
	{
		const TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("weaponId"), W.WeaponId);
		Row->SetArrayField(TEXT("fitted"), Slots(W.Fitted));
		Row->SetNumberField(TEXT("conditionVersion"), W.ConditionVersion);
		Row->SetNumberField(TEXT("durability"), W.Durability);
		Row->SetNumberField(TEXT("maxDurability"), W.MaxDurability);
		Row->SetNumberField(TEXT("repairs"), W.Repairs);
		WeaponRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("weapons"), WeaponRows);
	if (HandMade.IsSet())
	{
		O->SetArrayField(TEXT("handMade"), Strings(HandMade.GetValue()));
	}
	TArray<TSharedPtr<FJsonValue>> QualityRows;
	for (const FAshfallQualityEntry& Q : CarriedQuality)
	{
		const TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("itemId"), Q.ItemId.ToString());
		Row->SetNumberField(TEXT("rough"), Q.Rough);
		Row->SetNumberField(TEXT("fine"), Q.Fine);
		QualityRows.Add(MakeShared<FJsonValueObject>(Row));
	}
	O->SetArrayField(TEXT("carriedQuality"), QualityRows);
	if (Bench.IsSet())
	{
		const FAshfallBenchTicketState& B = Bench.GetValue();
		const TSharedRef<FJsonObject> Row = MakeShared<FJsonObject>();
		Row->SetStringField(TEXT("recipeId"), B.RecipeId);
		Row->SetStringField(TEXT("stationId"), B.StationId);
		Row->SetStringField(TEXT("weaponId"), B.WeaponId);
		Row->SetArrayField(TEXT("inputs"), Stacks(B.Inputs));
		Row->SetStringField(TEXT("stageId"), B.StageId);
		Row->SetStringField(TEXT("stageLabel"), B.StageLabel);
		Row->SetArrayField(TEXT("waiting"), Strings(B.Waiting));
		O->SetObjectField(TEXT("bench"), Row);
	}
	O->SetArrayField(TEXT("benchFinished"), Strings(BenchFinished));
	return O;
}

FAshfallCraftingState FAshfallCraftingState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	using namespace AshfallJson;
	using namespace AshfallCraftingStateJson;
	FAshfallCraftingState S;
	if (!Object.IsValid())
	{
		return S;
	}
	S.Known = GetStringArray(Object, TEXT("known"));
	S.PinnedRecipe = GetString(Object, TEXT("pinnedRecipe"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("crafted")))
	{
		S.Crafted.Add({ GetString(Row, TEXT("id")), GetInt(Row, TEXT("count")) });
	}
	S.Crafts = GetInt(Object, TEXT("crafts"));
	S.Fitted = ReadSlots(Object, TEXT("fitted"));
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("weapons")))
	{
		FAshfallWeaponLoadoutState& W = S.Weapons.AddDefaulted_GetRef();
		W.WeaponId = GetString(Row, TEXT("weaponId"));
		W.Fitted = ReadSlots(Row, TEXT("fitted"));
		W.ConditionVersion = GetInt(Row, TEXT("conditionVersion"));
		W.Durability = float(GetNumber(Row, TEXT("durability")));
		W.MaxDurability = float(GetNumber(Row, TEXT("maxDurability")));
		W.Repairs = GetInt(Row, TEXT("repairs"));
	}
	if (Object->HasTypedField<EJson::Array>(TEXT("handMade")))
	{
		S.HandMade = GetStringArray(Object, TEXT("handMade"));
	}
	for (const TSharedPtr<FJsonObject>& Row : GetObjectArray(Object, TEXT("carriedQuality")))
	{
		S.CarriedQuality.Add({ Name(Row, TEXT("itemId")), GetInt(Row, TEXT("rough")), GetInt(Row, TEXT("fine")) });
	}
	if (const TSharedPtr<FJsonObject> Row = GetObject(Object, TEXT("bench")))
	{
		FAshfallBenchTicketState B;
		B.RecipeId = GetString(Row, TEXT("recipeId"));
		B.StationId = GetString(Row, TEXT("stationId"));
		B.WeaponId = GetString(Row, TEXT("weaponId"));
		B.Inputs = ReadStacks(Row, TEXT("inputs"));
		B.StageId = GetString(Row, TEXT("stageId"));
		B.StageLabel = GetString(Row, TEXT("stageLabel"));
		B.Waiting = GetStringArray(Row, TEXT("waiting"));
		S.Bench = B;
	}
	S.BenchFinished = GetStringArray(Object, TEXT("benchFinished"));
	return S;
}

FString FAshfallCraftingState::ToJsonString() const
{
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text);
	FJsonSerializer::Serialize(ToJson(), Writer);
	return Text;
}

bool FAshfallCraftingState::FromJsonString(const FString& Text, FAshfallCraftingState& OutState, FString& OutError)
{
	TSharedPtr<FJsonObject> Object;
	if (!AshfallJson::ParseObject(Text, Object, OutError))
	{
		return false;
	}
	OutState = FromJson(Object);
	return true;
}
