#include "Game/AshfallWeaponLoadout.h"

#include "Game/AshfallCharacterModel.h"

const float FAshfallWeaponLoadout::DefaultQualityScale[3] = { .75f, 1.f, 1.25f };

FAshfallWeaponHandling FAshfallWeaponHandlingRules::From(const FAshfallWeaponStats& S)
{
	FAshfallWeaponHandling H;
	H.Sway = S.Sway;
	H.Kick = S.Recoil * KickDegreesPerPoint;
	H.SideStep = S.SideKick;
	H.Recovery = RecoverySeconds(S);
	H.ScatterGrowth = S.ScatterGrowth;
	return H;
}

FAshfallWeaponLoadout::FAshfallWeaponLoadout(const FAshfallCraftWeapon& InWeapon, const TArray<FAshfallCraftModifier>& Modifiers, const TArray<FString>* RecipeSlots)
	: Weapon(InWeapon)
{
	for (const FString& Slot : RecipeSlots ? *RecipeSlots : Weapon.Slots)
	{
		if (!Slot.IsEmpty() && !SlotList.Contains(Slot))
		{
			SlotList.Add(Slot);
		}
	}
	for (const FAshfallCraftModifier& Mod : Modifiers)
	{
		if (!Mod.ItemId.IsNone() && !ByItem.Contains(Mod.ItemId))
		{
			ByItem.Add(Mod.ItemId, Mod);
		}
	}
	StatsValue = Compute(Weapon, TArray<FModQuality>());
	ResetCondition();
}

FAshfallWeaponStats FAshfallWeaponLoadout::WithCharacter(const FAshfallCharacterModel* Character) const
{
	FAshfallWeaponStats Result = FAshfallWeaponStatPipeline::ApplyCharacter(StatsValue, Character, Weapon.Id);
	const FAshfallWeaponStats DefaultMax = FAshfallWeaponStats::DefaultMax();
	for (int32 Index = 0; Index < FAshfallWeaponStats::Count; ++Index)
	{
		const float Lo = Weapon.MinStats[Index];
		float Hi = Weapon.MaxStats[Index];
		if (Index >= 8 && Lo == 0 && Hi == 0)
		{
			Hi = DefaultMax[Index];
		}
		Result.Set(Index, FMath::Clamp(Result[Index], Lo, FMath::Max(Lo, Hi)));
	}
	return Result;
}

float FAshfallWeaponLoadout::Wear(float Amount)
{
	if (!HasCondition() || Amount <= 0)
	{
		return DurabilityValue;
	}
	const float Before = DurabilityValue;
	DurabilityValue = FMath::Max(0.f, DurabilityValue - Amount);
	if (FMath::CeilToFloat(Before) != FMath::CeilToFloat(DurabilityValue))
	{
		ConditionChanged.Broadcast();
	}
	return DurabilityValue;
}

void FAshfallWeaponLoadout::ResetCondition()
{
	MaxDurabilityValue = FMath::Max(0.f, Weapon.Stats.Durability);
	DurabilityValue = MaxDurabilityValue;
	RepairsValue = 0;
	ConditionChanged.Broadcast();
}

void FAshfallWeaponLoadout::SetCondition(float InDurability, float Max, int32 InRepairs)
{
	const float Full = FMath::Max(0.f, Weapon.Stats.Durability);
	MaxDurabilityValue = FMath::Clamp(FMath::IsNaN(Max) ? Full : Max, 0.f, Full);
	DurabilityValue = FMath::Clamp(FMath::IsNaN(InDurability) ? MaxDurabilityValue : InDurability, 0.f, MaxDurabilityValue);
	RepairsValue = FMath::Max(0, InRepairs);
	ConditionChanged.Broadcast();
}

void FAshfallWeaponLoadout::ApplyRepair(float Amount, float CapLoss)
{
	MaxDurabilityValue = FMath::Max(0.f, MaxDurabilityValue - FMath::Max(0.f, CapLoss));
	DurabilityValue = FMath::Min(MaxDurabilityValue, DurabilityValue + FMath::Max(0.f, Amount));
	RepairsValue++;
	ConditionChanged.Broadcast();
}

int32 FAshfallWeaponLoadout::FindFitted(const FString& Slot) const
{
	return FittedList.IndexOfByPredicate([&Slot](const FFittedPair& Pair) { return Pair.Key.Equals(Slot, ESearchCase::CaseSensitive); });
}

void FAshfallWeaponLoadout::SetFitted(const FString& Slot, FName ItemId)
{
	const int32 Index = FindFitted(Slot);
	if (Index == INDEX_NONE)
	{
		FittedList.Emplace(Slot, ItemId);
	}
	else
	{
		FittedList[Index].Value = ItemId;
	}
}

void FAshfallWeaponLoadout::RemoveFitted(const FString& Slot)
{
	const int32 Index = FindFitted(Slot);
	if (Index != INDEX_NONE)
	{
		FittedList.RemoveAt(Index);
	}
	QualityMap.Remove(Slot);
}

FName FAshfallWeaponLoadout::Fitted(const FString& Slot) const
{
	const int32 Index = FindFitted(Slot);
	return Index == INDEX_NONE ? NAME_None : FittedList[Index].Value;
}

EAshfallCraftQuality FAshfallWeaponLoadout::Quality(const FString& Slot) const
{
	if (FindFitted(Slot) == INDEX_NONE)
	{
		return EAshfallCraftQuality::Standard;
	}
	const EAshfallCraftQuality* Found = QualityMap.Find(Slot);
	return Found ? *Found : EAshfallCraftQuality::Standard;
}

const FAshfallCraftModifier* FAshfallWeaponLoadout::Modifier(FName ItemId) const
{
	return ItemId.IsNone() ? nullptr : ByItem.Find(ItemId);
}

bool FAshfallWeaponLoadout::HasSlot(const FString& Slot) const
{
	return SlotList.ContainsByPredicate([&Slot](const FString& S) { return S.Equals(Slot, ESearchCase::CaseSensitive); });
}

bool FAshfallWeaponLoadout::Accepts(const FAshfallCraftModifier* Mod) const
{
	return Mod && Mod->WeaponIds.ContainsByPredicate([this](const FString& Id) { return Id.Equals(Weapon.Id, ESearchCase::CaseSensitive); }) && HasSlot(Mod->Slot);
}

TArray<FAshfallWeaponLoadout::FModQuality> FAshfallWeaponLoadout::Effective() const
{
	TArray<FModQuality> Mods;
	for (const FFittedPair& Pair : FittedList)
	{
		Mods.Emplace(Modifier(Pair.Value), Quality(Pair.Key));
	}
	return Mods;
}

void FAshfallWeaponLoadout::Set(const FString& Slot, FName ItemId, EAshfallCraftQuality Q)
{
	if (ItemId.IsNone())
	{
		RemoveFitted(Slot);
	}
	else
	{
		SetFitted(Slot, ItemId);
		if (Q == EAshfallCraftQuality::Standard)
		{
			QualityMap.Remove(Slot);
		}
		else
		{
			QualityMap.Add(Slot, Q);
		}
	}
	StatsValue = Compute(Weapon, Effective());
	Changed.Broadcast();
}

TArray<FString> FAshfallWeaponLoadout::Replace(const TArray<FFittedPair>* InSlots, const TMap<FString, EAshfallCraftQuality>* Qualities)
{
	TArray<FString> Rejected;
	FittedList.Reset();
	QualityMap.Reset();
	if (InSlots)
	{
		for (const FFittedPair& Pair : *InSlots)
		{
			const FAshfallCraftModifier* Mod = Modifier(Pair.Value);
			if (!Mod || !Accepts(Mod) || !Mod->Slot.Equals(Pair.Key, ESearchCase::CaseSensitive) || FindFitted(Pair.Key) != INDEX_NONE)
			{
				if (!Pair.Value.IsNone())
				{
					Rejected.Add(Pair.Value.ToString());
				}
				continue;
			}
			FittedList.Add(Pair);
			if (Qualities)
			{
				if (const EAshfallCraftQuality* Q = Qualities->Find(Pair.Key); Q && *Q != EAshfallCraftQuality::Standard)
				{
					QualityMap.Add(Pair.Key, *Q);
				}
			}
		}
	}
	StatsValue = Compute(Weapon, Effective());
	Changed.Broadcast();
	return Rejected;
}

FAshfallWeaponStats FAshfallWeaponLoadout::Preview(const FString& Slot, FName ItemId, EAshfallCraftQuality Q) const
{
	TArray<FModQuality> Mods;
	for (const FFittedPair& Pair : FittedList)
	{
		if (!Pair.Key.Equals(Slot, ESearchCase::CaseSensitive))
		{
			Mods.Emplace(Modifier(Pair.Value), Quality(Pair.Key));
		}
	}
	if (!HasSlot(Slot))
	{
		return StatsValue;
	}
	if (!ItemId.IsNone())
	{
		const FAshfallCraftModifier* Mod = Modifier(ItemId);
		if (!Accepts(Mod) || !Mod->Slot.Equals(Slot, ESearchCase::CaseSensitive))
		{
			return StatsValue;
		}
		Mods.Emplace(Mod, Q);
	}
	return Compute(Weapon, Mods);
}

FAshfallWeaponStats FAshfallWeaponLoadout::Compute(const FAshfallCraftWeapon& InWeapon, const TArray<const FAshfallCraftModifier*>& Mods)
{
	TArray<FModQuality> WithQuality;
	for (const FAshfallCraftModifier* Mod : Mods)
	{
		WithQuality.Emplace(Mod, EAshfallCraftQuality::Standard);
	}
	return Compute(InWeapon, WithQuality);
}

float FAshfallWeaponLoadout::EffectValue(const FAshfallCraftModifier* Mod, const FAshfallCraftEffect& Effect, EAshfallCraftQuality Q)
{
	const int32 Index = FMath::Clamp(int32(Q), 0, 2);
	if (Q == EAshfallCraftQuality::Standard && Effect.ByQuality.Num() != 3)
	{
		return Effect.Value;
	}
	if (Effect.ByQuality.Num() == 3)
	{
		return Effect.ByQuality[Index];
	}
	const float* Scale = Mod && Mod->QualityScale.Num() == 3 ? Mod->QualityScale.GetData() : DefaultQualityScale;
	return Effect.Value * Scale[Index];
}

/** C# Math.Round(value, 3, MidpointRounding.AwayFromZero). */
static double RoundAwayFromZero3(double Value)
{
	const double Scaled = Value * 1000.0;
	const double Rounded = Scaled < 0 ? -FMath::FloorToDouble(-Scaled + 0.5) : FMath::FloorToDouble(Scaled + 0.5);
	return Rounded / 1000.0;
}

FAshfallWeaponStats FAshfallWeaponLoadout::Compute(const FAshfallCraftWeapon& InWeapon, const TArray<FModQuality>& Mods)
{
	float Add[FAshfallWeaponStats::Count] = {};
	float Percent[FAshfallWeaponStats::Count] = {};
	for (const FModQuality& Pair : Mods)
	{
		const FAshfallCraftModifier* Mod = Pair.Key;
		if (!Mod)
		{
			continue;
		}
		for (const FAshfallCraftEffect& Effect : Mod->Effects)
		{
			const int32 Index = FAshfallWeaponStats::IndexOf(Effect.Stat);
			if (Index < 0)
			{
				continue;
			}
			const float Value = EffectValue(Mod, Effect, Pair.Value);
			if (FMath::IsNaN(Value) || !FMath::IsFinite(Value))
			{
				continue;
			}
			if (Effect.Op.Equals(TEXT("add"), ESearchCase::CaseSensitive))
			{
				Add[Index] += Value;
			}
			else if (Effect.Op.Equals(TEXT("percent"), ESearchCase::CaseSensitive))
			{
				Percent[Index] += Value;
			}
		}
	}
	FAshfallWeaponStats Result;
	const FAshfallWeaponStats DefaultMax = FAshfallWeaponStats::DefaultMax();
	for (int32 Index = 0; Index < FAshfallWeaponStats::Count; ++Index)
	{
		const double Value = RoundAwayFromZero3((double(InWeapon.Stats[Index]) + double(Add[Index])) * (1.0 + double(Percent[Index]) / 100.0));
		const float Lo = InWeapon.MinStats[Index];
		float Hi = InWeapon.MaxStats[Index];
		// Older serialized weapons predate these fields and have zero bounds for them.
		if (Index >= 8 && Lo == 0 && Hi == 0)
		{
			Hi = DefaultMax[Index];
		}
		Result.Set(Index, float(FMath::Max(double(Lo), FMath::Min(double(Hi >= Lo ? Hi : Lo), Value))));
	}
	return Result;
}

// ---- WeaponCondition -----------------------------------------------------------------------------------------------

float FAshfallWeaponCondition::SpreadScale(const FAshfallConditionRules* R, float Durability)
{
	if (!R || R->SpreadBelow <= 0 || Durability >= R->SpreadBelow)
	{
		return 1.f;
	}
	const float T = 1.f - FMath::Clamp(Durability / R->SpreadBelow, 0.f, 1.f);
	return FMath::Lerp(1.f, FMath::Max(1.f, R->SpreadMaxScale), T);
}

float FAshfallWeaponCondition::MisfireChance(const FAshfallConditionRules* R, float Durability)
{
	if (!R || R->MisfireBelow <= 0 || Durability >= R->MisfireBelow || Durability <= 0)
	{
		return 0.f;
	}
	return FMath::Lerp(0.f, FMath::Clamp(R->MisfireMaxChance, 0.f, 1.f), 1.f - FMath::Clamp(Durability / R->MisfireBelow, 0.f, 1.f));
}

EAshfallShotOutcome FAshfallWeaponCondition::BeforeShot(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R, float Roll)
{
	if (!Loadout || !Loadout->HasCondition())
	{
		return EAshfallShotOutcome::Fire;
	}
	if (Loadout->Durability() <= 0)
	{
		return EAshfallShotOutcome::Jammed;
	}
	return Roll < MisfireChance(R, Loadout->Durability()) ? EAshfallShotOutcome::Misfire : EAshfallShotOutcome::Fire;
}

bool FAshfallWeaponCondition::IsBroken(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R)
{
	return Loadout && Loadout->HasCondition() && R && (Loadout->MaxDurability() < R->BrokenBelow || Loadout->Repairs() >= R->RepairAmounts.Num());
}

float FAshfallWeaponCondition::NextRepairAmount(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R)
{
	return Loadout && R && Loadout->Repairs() >= 0 && Loadout->Repairs() < R->RepairAmounts.Num() ? FMath::Max(0.f, R->RepairAmounts[Loadout->Repairs()]) : 0.f;
}

FString FAshfallWeaponCondition::Label(const FAshfallWeaponLoadout* Loadout, const FAshfallConditionRules* R)
{
	if (!Loadout || !Loadout->HasCondition())
	{
		return FString();
	}
	FString Text = FString::Printf(TEXT("Condition %lld / %lld"), (long long)FMath::CeilToDouble(Loadout->Durability()), (long long)FMath::FloorToDouble(Loadout->MaxDurability()));
	if (Loadout->Jammed())
	{
		Text += TEXT(" · jammed");
	}
	else if (R && Loadout->Durability() < R->MisfireBelow)
	{
		Text += TEXT(" · misfires");
	}
	else if (R && Loadout->Durability() < R->SpreadBelow)
	{
		Text += TEXT(" · worn");
	}
	if (IsBroken(Loadout, R))
	{
		Text += TEXT(" · needs a bench overhaul");
	}
	return Text;
}

// ---- WeaponStatPipeline --------------------------------------------------------------------------------------------

FString FAshfallWeaponStatPipeline::SkillFor(const FString& WeaponId)
{
	if (WeaponId.IsEmpty())
	{
		return FString();
	}
	static const TPair<const TCHAR*, const TCHAR*> Patterns[] = { { TEXT("pistol"), TEXT("pistol") }, { TEXT("rifle"), TEXT("rifle") },
		{ TEXT("shotgun"), TEXT("shotgun") }, { TEXT("smg"), TEXT("smg") }, { TEXT("heavyweapons"), TEXT("heavyWeapons") },
		{ TEXT("energyweapons"), TEXT("energyWeapons") } };
	const FString Id = WeaponId.ToLower();
	for (const TPair<const TCHAR*, const TCHAR*>& Pattern : Patterns)
	{
		if (Id.Contains(Pattern.Key, ESearchCase::CaseSensitive))
		{
			return Pattern.Value;
		}
	}
	return FString();
}

float FAshfallWeaponStatPipeline::Accuracy(float WeaponAccuracy, float CharacterAccuracy, float Skill)
{
	const float W = FMath::IsNaN(WeaponAccuracy) ? 0.f : WeaponAccuracy;
	const float C = FMath::IsNaN(CharacterAccuracy) ? 0.f : CharacterAccuracy;
	const float S = FMath::IsNaN(Skill) ? 0.f : FMath::Max(0.f, Skill);
	return FMath::Clamp(W + C + S * SkillAccuracyPerPoint, 0.f, 100.f);
}

FAshfallWeaponStats FAshfallWeaponStatPipeline::ApplyCharacter(const FAshfallWeaponStats& Modified, const FAshfallCharacterModel* Character, const FString& WeaponId)
{
	FAshfallWeaponStats S = Modified;
	if (!Character)
	{
		return S;
	}
	const FAshfallCharacterCatalog& Data = Character->Data();
	auto Has = [&Data](const TCHAR* Id)
	{
		return Data.DerivedStats.ContainsByPredicate([Id](const FAshfallCharacterDerivedStat& Row) { return Row.Id.Equals(Id, ESearchCase::CaseSensitive); });
	};
	if (Has(TEXT("rangedDamage")))
	{
		S.Damage *= FMath::Max(0.f, Character->Stat(TEXT("rangedDamage")));
	}
	if (Has(TEXT("recoilControl")))
	{
		S.Recoil *= 1.f - FMath::Clamp(Character->Stat(TEXT("recoilControl")), 0.f, 1.f);
	}
	const float CharacterAccuracy = Has(TEXT("accuracy")) ? Character->Stat(TEXT("accuracy")) : 0.f;
	const FString Skill = SkillFor(WeaponId);
	const bool bKnownSkill = !Skill.IsEmpty() && Data.Skills.ContainsByPredicate([&Skill](const FAshfallCharacterSkill& Row) { return Row.Id.Equals(Skill, ESearchCase::CaseSensitive); });
	const float WeaponSkill = bKnownSkill ? FMath::Max(0.f, Character->Stat(Skill)) : 0.f;
	S.Accuracy = Accuracy(S.Accuracy, CharacterAccuracy, WeaponSkill);
	if (WeaponSkill > 0.f)
	{
		S.Damage *= (1.f + WeaponSkill * SkillDamagePerPoint);
		S.CriticalChance = FMath::Clamp(S.CriticalChance + WeaponSkill * SkillCritPerPoint, 0.f, 100.f);
		S.ArmourPenetration = FMath::Max(0.f, S.ArmourPenetration + WeaponSkill * SkillArmourPenPerPoint);
	}
	if (Has(TEXT("criticalChance")))
	{
		S.CriticalChance = FMath::Clamp(S.CriticalChance + Character->Stat(TEXT("criticalChance")) * 100.f, 0.f, 100.f);
	}
	return S;
}
