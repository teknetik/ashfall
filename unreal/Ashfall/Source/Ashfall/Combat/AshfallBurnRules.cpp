// Implementation of AshfallBurnRules.h (Unity Scripts/BurnZones/BurnRules.cs and the death decision of Expedition.cs).
#include "Combat/AshfallBurnRules.h"

#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallShopModel.h"

namespace
{
	float Clamp01(float V) { return FMath::Clamp(V, 0.f, 1.f); }
	/** Mathf.Lerp (t clamped). */
	float Lerp(float A, float B, float T) { return A + (B - A) * Clamp01(T); }
	/** Mathf.InverseLerp. */
	float InverseLerp(float A, float B, float V) { return A != B ? Clamp01((V - A) / (B - A)) : 0.f; }
	/** Mathf.Repeat. */
	float Repeat(float T, float Length) { return FMath::Clamp(T - FMath::FloorToFloat(T / Length) * Length, 0.f, Length); }
}

// ------------------------------------------------------------------------------------------------ BurnMath
float FAshfallBurnMath::Falloff(float Distance, float Inner, float Radius)
{
	if (Distance >= Radius) return 0.f;
	if (Distance <= Inner) return 1.f;
	const float T = 1.f - (Distance - Inner) / FMath::Max(.01f, Radius - Inner);
	return T * T * (3.f - 2.f * T);
}

float FAshfallBurnMath::StepHeat(float Heat, float Exposure, float Dt, const FAshfallBurnRules& R)
{
	return FMath::Clamp(Heat + (Exposure > .05f ? R.HeatRise * Exposure : -R.HeatCool) * Dt, 0.f, 100.f);
}

float FAshfallBurnMath::HeatDamage(float Heat, const FAshfallBurnRules& R)
{
	return Heat < R.HeatHurtAt ? 0.f : Lerp(R.HeatHurt, R.HeatMaxHurt, (Heat - R.HeatHurtAt) / FMath::Max(1.f, 100.f - R.HeatHurtAt));
}

float FAshfallBurnMath::DoseRate(const TArray<FAshfallDoseRing>& Rings, float Distance)
{
	float Best = 0.f, Radius = TNumericLimits<float>::Max();
	for (const FAshfallDoseRing& Ring : Rings)
	{
		if (Distance <= Ring.Radius && Ring.Radius < Radius)
		{
			Radius = Ring.Radius;
			Best = Ring.Rate;
		}
	}
	return Best;
}

int32 FAshfallBurnMath::Band(const TArray<FAshfallDoseRing>& Rings, float Distance)
{
	int32 Result = 0;
	for (const FAshfallDoseRing& Ring : Rings)
	{
		if (Distance <= Ring.Radius) Result++;
	}
	return Result;
}

float FAshfallBurnMath::HealCeiling(float Dose, const FAshfallBurnRules& R)
{
	return Clamp01(1.f - FMath::FloorToFloat(FMath::Clamp(Dose, 0.f, 100.f) / 25.f) * R.HealPenaltyPer25);
}

EAshfallBurnCycle FAshfallBurnMath::Cycle(float Time, float Off, float Warn, float On, float Phase)
{
	const float Period = Off + Warn + On;
	if (Period <= 0) return EAshfallBurnCycle::On;
	const float T = Repeat(Time + Phase, Period);
	return T < Off ? EAshfallBurnCycle::Off : T < Off + Warn ? EAshfallBurnCycle::Warn : EAshfallBurnCycle::On;
}

float FAshfallBurnMath::Roll(int32 Seed, const FString& Id)
{
	uint64 H = 14695981039346656037ULL ^ (uint64)(uint32)Seed;
	for (const TCHAR C : Id)
	{
		H ^= (uint64)(uint32)C;
		H *= 1099511628211ULL;
	}
	FAshfallLootRng Rng(H);
	return (float)Rng.NextDouble();
}

EAshfallBurnCondition FAshfallBurnMath::Condition(int32 Seed, const FString& Id, const FAshfallBurnRules& R)
{
	const float Value = Roll(Seed, Id);
	return Value < R.SoundChance ? EAshfallBurnCondition::Sound : Value < R.SoundChance + R.WeakChance ? EAshfallBurnCondition::Weak : EAshfallBurnCondition::Failing;
}

TOptional<float> FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition C, float PackKg, float WeakKg, const FAshfallBurnRules& R)
{
	if (C == EAshfallBurnCondition::Failing) return R.FailingSpanWarn;
	if (C == EAshfallBurnCondition::Weak && PackKg > WeakKg) return R.WeakSpanWarn;
	return TOptional<float>();
}

bool FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition C, float Under, float Dwell)
{
	return C == EAshfallBurnCondition::Failing ? Under > 0 : C == EAshfallBurnCondition::Weak && Under >= Dwell;
}

float FAshfallBurnMath::RecoveryCeiling(bool bOutside, bool bPrimerDone, bool bInPrimerArea, float HealCeilingValue, const FAshfallBurnRules& R)
{
	return !bOutside ? 1.f : !bPrimerDone && bInPrimerArea ? HealCeilingValue : FMath::Min(R.FieldRecovery, HealCeilingValue);
}

float FAshfallBurnMath::LoadSpeed(float PackKg, float PackRoomKg, const FAshfallBurnRules& R)
{
	if (PackRoomKg <= 0) return 1.f;
	return Lerp(1.f, R.LoadSlowTo, InverseLerp(R.LoadSlowFrom, 1.f, PackKg / PackRoomKg));
}

float FAshfallBurnMath::SegmentDistance(const FVector& A, const FVector& B, const FVector& P)
{
	const FVector D = B - A;
	const float Len = (float)D.SizeSquared();
	const float T = Len < 1e-6f ? 0.f : Clamp01((float)FVector::DotProduct(P - A, D) / Len);
	return (float)FVector::Dist(A + D * T, P);
}

bool FAshfallBurnMath::InBox(const FVector& Point, const FVector& Centre, const FVector2D& Size)
{
	return FMath::Abs(Point.X - Centre.X) <= Size.X * .5 && FMath::Abs(Point.Z - Centre.Z) <= Size.Y * .5;
}

float FAshfallBurnMath::Flat(const FVector& A, const FVector& B)
{
	const float X = (float)(A.X - B.X), Z = (float)(A.Z - B.Z);
	return FMath::Sqrt(X * X + Z * Z);
}

// ------------------------------------------------------------------------------------------------ ExpeditionLoss
const TCHAR* FAshfallExpeditionLoss::IssueSidearm = TEXT("scrap_pistol");
const TCHAR* FAshfallExpeditionLoss::IssuePack = TEXT("field_backpack");
const TCHAR* FAshfallExpeditionLoss::IssueTool = TEXT("field_toolkit");
const TCHAR* FAshfallExpeditionLoss::CityCoil = TEXT("scrap_coil");
const TCHAR* FAshfallExpeditionLoss::IssueImplant = TEXT("targeting_implant_mk1");
const TCHAR* FAshfallExpeditionLoss::IssueBelt = TEXT("webbing_belt");

int32 FAshfallExpeditionLoss::KeepFromPack(const FAshfallItemSpec* Item, int32 Carried, bool bSoldScrap, bool bPrimerDone)
{
	if (!Item || Carried <= 0) return 0;
	if (Item->HasTag(TEXT("key"))) return Carried;
	if (Item->Id == FName(IssueTool) || Item->Id == FName(IssueSidearm) || Item->Id == FName(IssuePack)) return 1;
	if (Item->Id == FName(CityCoil) && !bSoldScrap) return 1;
	if (Item->Id == FName(IssueImplant) && !bPrimerDone) return 1;
	return 0;
}

bool FAshfallExpeditionLoss::KeepEquipped(const FString& Slot, FName ItemId, bool bOnBench)
{
	return bOnBench || Slot.StartsWith(TEXT("implant"), ESearchCase::CaseSensitive) || ItemId == FName(IssueSidearm) || ItemId == FName(IssuePack)
		|| ItemId == FName(IssueTool) || ItemId == FName(IssueBelt);
}

bool FAshfallExpeditionLoss::KeepModule(const FString& Slot, FName ItemId)
{
	if (!Slot.Equals(TEXT("belt"), ESearchCase::CaseSensitive) || ItemId.IsNone()) return false;
	return ItemId == FName(TEXT("belt_holster")) || ItemId == FName(TEXT("belt_med_pouch")) || ItemId == FName(TEXT("belt_cell_pouch"));
}

TSet<FName> FAshfallExpeditionLoss::Rearm(const FAshfallCraftingCatalog* Data, const TArray<FName>& Lost)
{
	TSet<FName> Result;
	if (!Data) return Result;
	TSet<FName> Once;
	for (const FAshfallLootTable& Table : Data->LootTables)
	{
		for (const FAshfallLootEntry& Entry : Table.Entries)
		{
			if (Entry.bGuaranteeUntilCollected) Once.Add(Entry.ItemId);
		}
	}
	for (const FName& Id : Lost)
	{
		if (Once.Contains(Id)) Result.Add(Id);
		for (const FAshfallCraftRecipe& Recipe : Data->Recipes)
		{
			if (Recipe.OutputItemId != Id) continue;
			for (const FAshfallCraftIngredient& Input : Recipe.Inputs)
			{
				if (Input.Kind.Equals(TEXT("item"), ESearchCase::CaseSensitive) && Once.Contains(FName(*Input.Id))) Result.Add(FName(*Input.Id));
			}
		}
	}
	return Result;
}

bool FAshfallExpeditionLoss::ApplyDeath(float WhereX, float CityEdgeX, FAshfallShopModel& Shop, FAshfallCharacterModel* Character, FAshfallCraftingModel* Model,
	FAshfallLootBook* Loot, bool bSoldScrap, bool bPrimerDone, FAshfallExpeditionDeath& OutDeath)
{
	OutDeath = FAshfallExpeditionDeath();
	if (WhereX >= CityEdgeX) return false;
	TArray<TPair<FName, int32>> Keep;
	TSet<FName> Kept;
	for (const TPair<FName, int32>& Pair : Shop.Carried())
	{
		const int32 KeptCount = FMath::Min(Pair.Value, KeepFromPack(Shop.Spec(Pair.Key), Pair.Value, bSoldScrap, bPrimerDone));
		if (KeptCount > 0)
		{
			Keep.Emplace(Pair.Key, KeptCount);
			Kept.Add(Pair.Key);
		}
		if (Pair.Value > KeptCount) OutDeath.Lost.Emplace(Pair.Key, Pair.Value - KeptCount);
	}
	auto OnBench = [Model](FName ItemId)
	{
		const FAshfallCraftWeapon* W = Model ? Model->FindWeapon(ItemId) : nullptr;
		return W != nullptr && Model->OnBench(W->Id);
	};
	if (Character)
	{
		// a weapon's fitted mods go with it, whether it was worn or packed
		TArray<FName> Gone;
		for (const FAshfallItemStack& S : OutDeath.Lost) Gone.Add(S.ItemId);
		const TArray<TPair<FName, int32>> Worn = Character->LoseEquipment(
			[&OnBench](const FString& Slot, FName Id) { return KeepEquipped(Slot, Id, OnBench(Id)); },
			[](const FString& Slot, FName Id) { return KeepModule(Slot, Id); });
		for (const TPair<FName, int32>& W : Worn)
		{
			OutDeath.Lost.Emplace(W.Key, W.Value);
			Gone.Add(W.Key);
		}
		if (Model)
		{
			TArray<FName> Distinct;
			for (const FName& Id : Gone) Distinct.AddUnique(Id);
			for (const FName& Id : Distinct)
			{
				const FAshfallCraftWeapon* Weapon = Model->FindWeapon(Id);
				if (!Weapon || Kept.Contains(Id) || Character->IsEquipped(Id) || Model->OnBench(Weapon->Id)) continue;
				OutDeath.Lost.Append(Model->LoseWeapon(Weapon->Id));
			}
		}
	}
	Shop.Restore(Shop.GetCredits(), Shop.GetPurchases(), Shop.GetSales(), Keep);
	if (Character)
	{
		const FName Pack(IssuePack);
		if (Character->Equipped(TEXT("storage")).IsNone() && Shop.Spec(Pack) != nullptr)
		{
			FString Reason;
			if (Shop.Quantity(Pack) > 0) Shop.TryApply({ TPair<FName, int32>(Pack, -1) }, 0, Reason);
			if (!Character->TryGrantEquipped(Pack, TEXT("storage"), Reason))
			{
				UE_LOG(LogTemp, Warning, TEXT("Issue pack not restored: %s"), *Reason);
			}
		}
		Character->NotifyInventoryReplaced();
	}
	if (Loot && Model)
	{
		TArray<FName> LostIds;
		for (const FAshfallItemStack& S : OutDeath.Lost) LostIds.Add(S.ItemId);
		for (const FName& Id : Rearm(&Model->Data(), LostIds))
		{
			Loot->Forget(Id);
			OutDeath.Returning.Add(Id);
		}
	}
	return true;
}

// ------------------------------------------------------------------------------------------------ Treatments
FString FAshfallExpeditionTreatments::Refusal(float Health, float Max) const
{
	if (!bOutside) return FString();
	const float Ceiling = bOutside ? HealCeilingValue : 1.f;
	if (Left() <= 0) return FString::Printf(TEXT("All %d field treatments are used. Ward restocks you at the gate."), Rules.Treatments);
	if (Health >= Max * Ceiling - .5f && Ceiling < 1.f)
	{
		return FString::Printf(TEXT("Contamination holds you at %d %% vitality. Only Ward can purge it."), (int32)FMath::RoundHalfToEven(Ceiling * 100.f));
	}
	return FString();
}
