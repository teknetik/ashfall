#include "UI/Stations/AshfallStationModels.h"

#include "Assembly/AshfallAssemblySession.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallShopModel.h"
#include "Game/AshfallCraftingCatalog.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallFieldOrders.h"
#include "Game/AshfallJobBoard.h"
#include "Game/AshfallLatticeModel.h"
#include "Game/AshfallSurvivalModel.h"

namespace AshfallStations
{
	namespace
	{
		FString Kg(float V, bool bOneDecimalMax)
		{
			// C# "0.0" and "0.#".
			if (bOneDecimalMax)
			{
				const float R = FMath::RoundHalfToEven(V * 10.f) / 10.f;
				return FMath::IsNearlyEqual(R, FMath::RoundToFloat(R)) ? FString::Printf(TEXT("%d"), FMath::RoundToInt(R)) : FString::Printf(TEXT("%.1f"), R);
			}
			return FString::Printf(TEXT("%.1f"), V);
		}

		FString Weight2(float V)
		{
			// C# "0.##"
			FString S = FString::Printf(TEXT("%.2f"), V);
			while (S.EndsWith(TEXT("0"))) { S.LeftChopInline(1); }
			if (S.EndsWith(TEXT("."))) { S.LeftChopInline(1); }
			return S;
		}

		FString NameOf(const FAshfallShopModel* Shop, FName Id)
		{
			const FAshfallItemSpec* Spec = Shop ? Shop->Spec(Id) : nullptr;
			return Spec ? Spec->Name : Id.ToString();
		}
	}

	FString Category(const FAshfallItemSpec& Item)
	{
		if (Item.HasTag(TEXT("augmentation")) || Item.HasTag(TEXT("armour_mod")) || Item.HasTag(TEXT("mod")) || Item.HasTag(TEXT("weapon_mod")) || Item.HasTag(TEXT("pack_mod"))) { return TEXT("Mods"); }
		if (Item.HasTag(TEXT("implant"))) { return TEXT("Implants"); }
		if (Item.HasTag(TEXT("armour")) || Item.HasTag(TEXT("equipment")) || Item.HasTag(TEXT("weapon")) || Item.HasTag(TEXT("backpack"))) { return TEXT("Equipment"); }
		if (Item.HasTag(TEXT("consumable"))) { return TEXT("Supplies"); }
		return TEXT("Parts");
	}

	bool MatchesSearch(const FAshfallItemSpec& Item, const FString& Search)
	{
		const FString Q = Search.TrimStartAndEnd();
		if (Q.IsEmpty())
		{
			return true;
		}
		return Item.Name.Contains(Q, ESearchCase::IgnoreCase) || Item.Description.Contains(Q, ESearchCase::IgnoreCase);
	}

	TArray<const FAshfallItemSpec*> Filter(const TArray<const FAshfallItemSpec*>& Items, const FString& Search, const FString& InCategory)
	{
		TArray<const FAshfallItemSpec*> Out;
		for (const FAshfallItemSpec* Item : Items)
		{
			if (Item && (InCategory == TEXT("All") || Category(*Item) == InCategory) && MatchesSearch(*Item, Search))
			{
				Out.Add(Item);
			}
		}
		return Out;
	}

	bool IsMade(const FAshfallItemSpec& Item)
	{
		return Item.HasTag(TEXT("made"));
	}

	TArray<FStatBar> CounterBars(const FAshfallItemSpec& Item, const FAshfallConsumableSpec* Consumable, int32 Quantity, bool bSelling)
	{
		TArray<FStatBar> Bars;
		const float Max = FAshfallSurvivalModel::Max;
		if (Consumable)
		{
			if (Consumable->RestoreWater > 0.f)
			{
				Bars.Add({ TEXT("WATER"), FString::Printf(TEXT("+%d"), FMath::RoundToInt(Consumable->RestoreWater)), FMath::Clamp(Consumable->RestoreWater / Max, 0.f, 1.f) });
			}
			if (Consumable->RestoreFood > 0.f)
			{
				Bars.Add({ TEXT("FOOD"), FString::Printf(TEXT("+%d"), FMath::RoundToInt(Consumable->RestoreFood)), FMath::Clamp(Consumable->RestoreFood / Max, 0.f, 1.f) });
			}
			if (Consumable->RestoreHealth > 0.f)
			{
				Bars.Add({ TEXT("HEALTH"), FString::Printf(TEXT("+%d"), FMath::RoundToInt(Consumable->RestoreHealth)), FMath::Clamp(Consumable->RestoreHealth / Max, 0.f, 1.f) });
			}
			if (Consumable->RestoreNano > 0.f)
			{
				Bars.Add({ TEXT("NANO"), FString::Printf(TEXT("+%d"), FMath::RoundToInt(Consumable->RestoreNano)), FMath::Clamp(Consumable->RestoreNano / Max, 0.f, 1.f) });
			}
		}
		if (Item.MaxStack > 1 && (Quantity > 0 || bSelling))
		{
			Bars.Add({ TEXT("STACK"), FString::Printf(TEXT("%d / %d"), Quantity, Item.MaxStack), FMath::Clamp(Quantity / float(Item.MaxStack), 0.f, 1.f) });
		}
		return Bars;
	}

	namespace
	{
		FString FormatSlotName(const FString& SlotId, const FAshfallCharacterCatalog& Catalog)
		{
			if (SlotId == TEXT("storage")) return TEXT("Backpack");
			if (SlotId == TEXT("belt")) return TEXT("Belt");
			if (SlotId == TEXT("sling")) return TEXT("Sling");
			FString Label = SlotId;
			FString Section;
			for (const FAshfallCharacterSlot& S : Catalog.Slots)
			{
				if (S.Id == SlotId)
				{
					Label = S.Label;
					Section = S.Section;
					break;
				}
			}
			if (SlotId.StartsWith(TEXT("implant_")) || Section == TEXT("IMPLANTS"))
			{
				return FString::Printf(TEXT("Implant · %s"), *Label);
			}
			if (SlotId.StartsWith(TEXT("armour_")) || Section == TEXT("ARMOUR"))
			{
				return FString::Printf(TEXT("Armour · %s"), *Label);
			}
			return Label;
		}

		FString FormatSlotList(const TArray<FString>& Slots, const FAshfallCharacterCatalog& Catalog)
		{
			TArray<FString> Names;
			for (const FString& S : Slots)
			{
				Names.AddUnique(FormatSlotName(S, Catalog));
			}
			return FString::Join(Names, TEXT(", "));
		}

		FString FormatSocketType(const FString& TypeId)
		{
			if (TypeId == TEXT("implant")) return TEXT("Implant bus");
			if (TypeId == TEXT("implant_core")) return TEXT("Core (Shining)");
			if (TypeId == TEXT("implant_boost")) return TEXT("Boost (Bright)");
			if (TypeId == TEXT("implant_tune")) return TEXT("Tune (Faded)");
			if (TypeId == TEXT("pack_pouch")) return TEXT("Pack pouch");
			if (TypeId == TEXT("pack_frame")) return TEXT("Pack frame");
			if (TypeId == TEXT("molle")) return TEXT("MOLLE webbing");
			if (TypeId == TEXT("belt_holster")) return TEXT("Belt holster");
			if (TypeId == TEXT("belt_pouch")) return TEXT("Belt pouch");
			if (TypeId == TEXT("armour_plate")) return TEXT("Armour plate");
			if (TypeId == TEXT("armour_lining")) return TEXT("Armour lining");
			return TypeId.Replace(TEXT("_"), TEXT(" "));
		}

		FString FormatImplantTier(EAshfallImplantTier Tier)
		{
			switch (Tier)
			{
			case EAshfallImplantTier::Improvised: return TEXT("Improvised");
			case EAshfallImplantTier::Civilian: return TEXT("Civilian");
			case EAshfallImplantTier::Industrial: return TEXT("Industrial");
			case EAshfallImplantTier::Corporate: return TEXT("Corporate");
			case EAshfallImplantTier::Military: return TEXT("Military");
			case EAshfallImplantTier::Experimental: return TEXT("Experimental");
			default: return TEXT("Standard");
			}
		}

		bool IsPercentFractionStat(const FString& StatId)
		{
			return StatId == TEXT("criticalChance")
				|| StatId == TEXT("physicalResistance")
				|| StatId == TEXT("nanoCostReduction")
				|| StatId == TEXT("latticeCpuSpeed")
				|| StatId == TEXT("rangedDamage")
				|| StatId == TEXT("meleeDamage")
				|| StatId == TEXT("recoilControl")
				|| StatId == TEXT("moveSpeed")
				|| StatId == TEXT("staminaCost")
				|| StatId == TEXT("reloadSpeed")
				|| StatId == TEXT("dodgeCost");
		}

		bool IsLowerBetterStat(const FString& StatId)
		{
			return StatId == TEXT("staminaCost") || StatId == TEXT("dodgeCost");
		}

		FString FormatStatValue(const FString& StatId, float Flat, float Percent = 0.f, bool bSigned = false)
		{
			const TCHAR* Sign = (bSigned && Flat > 0.f) ? TEXT("+") : TEXT("");
			if (IsPercentFractionStat(StatId) && FMath::Abs(Flat) > 1e-4f)
			{
				const float Pct = Flat * 100.f;
				return FMath::IsNearlyEqual(Pct, FMath::RoundToFloat(Pct), 0.05f)
					? FString::Printf(TEXT("%s%d%%"), Sign, FMath::RoundToInt(Pct))
					: FString::Printf(TEXT("%s%.1f%%"), Sign, Pct);
			}
			if (FMath::Abs(Flat) > 1e-4f)
			{
				const FString Num = FMath::IsNearlyEqual(Flat, FMath::RoundToFloat(Flat), 0.01f)
					? FString::Printf(TEXT("%s%d"), Sign, FMath::RoundToInt(Flat))
					: FString::Printf(TEXT("%s%.1f"), Sign, Flat);
				if (StatId == TEXT("storageCapacity") || StatId == TEXT("carryCapacity")) return Num + TEXT(" kg");
				if (StatId == TEXT("latticeSignalRange")) return Num + TEXT(" m");
				if (StatId == TEXT("latticeCapacity")) return Num + TEXT(" NCU");
				return Num;
			}
			if (FMath::Abs(Percent) > 1e-4f)
			{
				const TCHAR* PSign = (bSigned && Percent > 0.f) ? TEXT("+") : TEXT("");
				return FString::Printf(TEXT("%s%d%%"), PSign, FMath::RoundToInt(Percent));
			}
			return TEXT("0");
		}

		float ModifierFlat(const FAshfallCharacterEquipment* Eq, const FString& StatId)
		{
			if (!Eq) return 0.f;
			float Sum = 0.f;
			for (const FAshfallCharacterModifier& M : Eq->Modifiers)
			{
				if (M.Stat == StatId) Sum += M.Flat;
			}
			return Sum;
		}

		FString FormatDelta(const FString& StatId, float Diff)
		{
			if (FMath::Abs(Diff) < 1e-4f) return TEXT("=");
			return FormatStatValue(StatId, Diff, 0.f, true);
		}

		FString FormatMountSummary(const TArray<FAshfallCharacterCarryMount>& Mounts)
		{
			TArray<FString> Parts;
			for (const FAshfallCharacterCarryMount& M : Mounts)
			{
				FString Name = M.Type;
				if (M.Type == TEXT("belt_holster")) Name = TEXT("sidearm holster");
				else if (M.Type == TEXT("med_pouch")) Name = TEXT("med pouch");
				else if (M.Type == TEXT("nano_small")) Name = TEXT("nano cell pouch");
				else if (M.Type == TEXT("nano_large")) Name = TEXT("large nano pouch");
				else if (M.Type == TEXT("sling")) Name = TEXT("rifle sling");
				else if (M.Type == TEXT("ammo_pouch")) Name = TEXT("ammo pouch");
				else Name = Name.Replace(TEXT("_"), TEXT(" "));
				Parts.Add(M.Count > 1 ? FString::Printf(TEXT("%dx %s"), M.Count, *Name) : Name);
			}
			return FString::Join(Parts, TEXT(", "));
		}
	}

	FShopItemDetail BuildShopItemDetail(
		const FAshfallItemSpec& Item,
		const FAshfallCharacterModel* Character,
		const FAshfallShopModel* Pack,
		const FAshfallLatticeModel* Lattice,
		bool bSelling)
	{
		FShopItemDetail Out;
		if (Character)
		{
			const FAshfallCharacterCatalog& Cat = Character->Data();
			if (const FAshfallCharacterEquipment* Eq = Character->Equipment(Item.Id))
			{
				if (!Eq->Slots.IsEmpty())
				{
					Out.InfoRows.Add({ TEXT("Slot"), FormatSlotList(Eq->Slots, Cat), true });
				}
				const bool bIsImplant = Eq->Slots.ContainsByPredicate([](const FString& S) { return S.StartsWith(TEXT("implant_")); });
				const bool bIsStorage = Eq->Slots.Contains(TEXT("storage"));
				if (bIsImplant)
				{
					Out.InfoRows.Add({ TEXT("Implant tier"), FormatImplantTier(Eq->Tier), false });
					if (!Eq->InstallationFacility.IsEmpty())
					{
						Out.InfoRows.Add({ TEXT("Install"), Eq->InstallationFacility, true });
					}
					else
					{
						Out.InfoRows.Add({ TEXT("Install"), TEXT("Field-installable (anytime)"), false });
					}
				}
				if (bIsStorage)
				{
					const float PackKg = ModifierFlat(Eq, TEXT("storageCapacity"));
					const int32 BonusSlots = FMath::RoundToInt(ModifierFlat(Eq, TEXT("packSlots")));
					const int32 TotalSlots = Cat.BasePackSlots + BonusSlots;
					const float CarryKg = ModifierFlat(Eq, TEXT("carryCapacity"));
					Out.InfoRows.Add({ TEXT("Pack capacity"), FString::Printf(TEXT("%.0f kg"), PackKg), true });
					Out.InfoRows.Add({ TEXT("Pack slots"), FString::Printf(TEXT("%d total (+%d)"), TotalSlots, BonusSlots), true });
					if (CarryKg > 0.f)
					{
						Out.InfoRows.Add({ TEXT("Carry bonus"), FString::Printf(TEXT("+%.0f kg"), CarryKg), false });
					}
				}
				for (const FAshfallCharacterModifier& Mod : Eq->Modifiers)
				{
					if (bIsStorage && (Mod.Stat == TEXT("storageCapacity") || Mod.Stat == TEXT("packSlots") || Mod.Stat == TEXT("carryCapacity")))
					{
						continue;
					}
					Out.InfoRows.Add({ Cat.Label(Mod.Stat), FormatStatValue(Mod.Stat, Mod.Flat, Mod.Percent, true), false });
				}
				if (Eq->OpticCombatLink)
				{
					Out.InfoRows.Add({ TEXT("Optic link"), TEXT("Widens Lattice Overcharge lock"), true });
				}
				if (Eq->ModificationSockets.Num() > 0)
				{
					TMap<FString, int32> Counts;
					TArray<FString> Order;
					for (const FAshfallCharacterModificationSocket& Sock : Eq->ModificationSockets)
					{
						if (!Counts.Contains(Sock.Type)) Order.Add(Sock.Type);
						Counts.FindOrAdd(Sock.Type)++;
					}
					TArray<FString> Parts;
					for (const FString& T : Order)
					{
						Parts.Add(FString::Printf(TEXT("%dx %s"), Counts[T], *FormatSocketType(T)));
					}
					Out.InfoRows.Add({ TEXT("Mod sockets"), FString::Printf(TEXT("%d (%s)"), Eq->ModificationSockets.Num(), *FString::Join(Parts, TEXT(", "))), false });
				}
				if (Eq->CarryMounts.Num() > 0)
				{
					Out.InfoRows.Add({ TEXT("Ready mounts"), FormatMountSummary(Eq->CarryMounts), false });
				}
				if (Eq->Requirements.Num() > 0)
				{
					TArray<FString> Reqs;
					for (const FAshfallCharacterRequirement& R : Eq->Requirements)
					{
						Reqs.Add(FString::Printf(TEXT("%s %d"), *Cat.Label(R.Stat), FMath::RoundToInt(R.Minimum)));
					}
					Out.InfoRows.Add({ TEXT("Requires"), FString::Join(Reqs, TEXT(", ")), false });
				}

				if (!bSelling && !Eq->Slots.IsEmpty())
				{
					const FString& PrimarySlot = Eq->Slots[0];
					const FName EquippedId = Character->Equipped(PrimarySlot);
					const FAshfallCharacterEquipment* CurEq = !EquippedId.IsNone() ? Character->Equipment(EquippedId) : nullptr;
					const FAshfallItemSpec* CurSpec = (Pack && !EquippedId.IsNone()) ? Pack->Spec(EquippedId) : nullptr;
					Out.CompareHeading = FString::Printf(TEXT("CURRENT VS THIS %s"), bIsStorage ? TEXT("PACK") : (bIsImplant ? TEXT("IMPLANT") : TEXT("GEAR")));
					Out.EquippedName = CurSpec ? CurSpec->Name : (EquippedId.IsNone() ? FString(TEXT("None equipped")) : EquippedId.ToString());
					Out.bSameAsEquipped = (EquippedId == Item.Id);

					if (bIsStorage)
					{
						auto AddPackCmp = [&](const FString& Label, const FString& StatId, float CurVal, float CandVal, const TCHAR* Suffix)
						{
							const float Diff = CandVal - CurVal;
							const int32 Dir = Diff > 1e-4f ? 1 : (Diff < -1e-4f ? -1 : 0);
							const FString CurStr = Suffix[0] ? FString::Printf(TEXT("%d %s"), FMath::RoundToInt(CurVal), Suffix) : FString::FromInt(FMath::RoundToInt(CurVal));
							const FString CandStr = Suffix[0] ? FString::Printf(TEXT("%d %s"), FMath::RoundToInt(CandVal), Suffix) : FString::FromInt(FMath::RoundToInt(CandVal));
							FString Delta = TEXT("=");
							if (Dir != 0)
							{
								Delta = FString::Printf(TEXT("%s%d%s%s"), Dir > 0 ? TEXT("+") : TEXT(""), FMath::RoundToInt(Diff), Suffix[0] ? TEXT(" ") : TEXT(""), Suffix);
							}
							Out.CompareRows.Add({ Label, CurStr, CandStr, Delta, Dir });
						};
						AddPackCmp(TEXT("Pack capacity"), TEXT("storageCapacity"), ModifierFlat(CurEq, TEXT("storageCapacity")), ModifierFlat(Eq, TEXT("storageCapacity")), TEXT("kg"));
						const int32 CurSlots = Cat.BasePackSlots + FMath::RoundToInt(ModifierFlat(CurEq, TEXT("packSlots")));
						const int32 CandSlots = Cat.BasePackSlots + FMath::RoundToInt(ModifierFlat(Eq, TEXT("packSlots")));
						AddPackCmp(TEXT("Pack slots"), TEXT("packSlots"), float(CurSlots), float(CandSlots), TEXT(""));
						AddPackCmp(TEXT("Carry bonus"), TEXT("carryCapacity"), ModifierFlat(CurEq, TEXT("carryCapacity")), ModifierFlat(Eq, TEXT("carryCapacity")), TEXT("kg"));
						AddPackCmp(TEXT("Mod sockets"), TEXT("sockets"), float(CurEq ? CurEq->ModificationSockets.Num() : 0), float(Eq->ModificationSockets.Num()), TEXT(""));
					}
					else
					{
						TArray<FString> StatOrder;
						if (CurEq)
						{
							for (const FAshfallCharacterModifier& M : CurEq->Modifiers) StatOrder.AddUnique(M.Stat);
						}
						for (const FAshfallCharacterModifier& M : Eq->Modifiers) StatOrder.AddUnique(M.Stat);
						for (const FString& StatId : StatOrder)
						{
							const float CurV = ModifierFlat(CurEq, StatId);
							const float CandV = ModifierFlat(Eq, StatId);
							const float Diff = CandV - CurV;
							int32 Dir = Diff > 1e-4f ? 1 : (Diff < -1e-4f ? -1 : 0);
							if (IsLowerBetterStat(StatId)) Dir = -Dir;
							Out.CompareRows.Add({
								Cat.Label(StatId),
								FormatStatValue(StatId, CurV, 0.f, false),
								FormatStatValue(StatId, CandV, 0.f, false),
								FormatDelta(StatId, Diff),
								Dir
							});
						}
						const int32 CurSocks = CurEq ? CurEq->ModificationSockets.Num() : 0;
						const int32 CandSocks = Eq->ModificationSockets.Num();
						if (CurSocks > 0 || CandSocks > 0)
						{
							const int32 Diff = CandSocks - CurSocks;
							Out.CompareRows.Add({
								TEXT("Mod sockets"),
								FString::FromInt(CurSocks),
								FString::FromInt(CandSocks),
								Diff == 0 ? TEXT("=") : FString::Printf(TEXT("%s%d"), Diff > 0 ? TEXT("+") : TEXT(""), Diff),
								Diff > 0 ? 1 : (Diff < 0 ? -1 : 0)
							});
						}
					}
				}
			}
			else if (const FAshfallCharacterModification* Mod = Character->Modification(Item.Id))
			{
				if (!Mod->Slots.IsEmpty())
				{
					Out.InfoRows.Add({ TEXT("Fits slot"), FormatSlotList(Mod->Slots, Cat), true });
				}
				if (!Mod->SocketTypes.IsEmpty())
				{
					TArray<FString> Types;
					for (const FString& T : Mod->SocketTypes) Types.Add(FormatSocketType(T));
					Out.InfoRows.Add({ TEXT("Socket type"), FString::Join(Types, TEXT(", ")), false });
				}
				for (const FAshfallCharacterModifier& M : Mod->Modifiers)
				{
					Out.InfoRows.Add({ Cat.Label(M.Stat), FormatStatValue(M.Stat, M.Flat, M.Percent, true), true });
				}
				if (Mod->CarryMounts.Num() > 0)
				{
					Out.InfoRows.Add({ TEXT("Adds mount"), FormatMountSummary(Mod->CarryMounts), false });
				}
			}
		}

		if (Lattice)
		{
			for (const FAshfallLatticeModule& M : Lattice->Modules())
			{
				if (M.ChipItemId == Item.Id)
				{
					Out.InfoRows.Add({ TEXT("Fits"), TEXT("Lattice Wrist Device"), true });
					Out.InfoRows.Add({ TEXT("Type"), M.Kind == EAshfallLatticeModuleKind::Program ? TEXT("Nano Program") : TEXT("Lattice Module"), false });
					Out.InfoRows.Add({ TEXT("NCU load"), FString::Printf(TEXT("%d NCU"), M.CapacityCost), false });
					if (!M.Description.IsEmpty())
					{
						Out.InfoRows.Add({ TEXT("Effect"), M.Description, false });
					}
					break;
				}
			}
		}

		return Out;
	}

	FPackReadout Pack(float PackKg, int32 SlotsUsed, int32 SlotCapacity, float StorageKg, float CarriedKg, float CarryCapacityKg, bool bHasCharacter)
	{
		FPackReadout R;
		R.bHasCharacter = bHasCharacter;
		if (!bHasCharacter)
		{
			R.Slots = TEXT("PACK");
			R.Pack = Kg(PackKg, false) + TEXT(" kg");
			return R;
		}
		R.bSlotsOver = SlotCapacity > 0 && SlotsUsed > SlotCapacity;
		R.Slots = FString::Printf(TEXT("%d / %d SLOTS%s"), SlotsUsed, SlotCapacity, R.bSlotsOver ? TEXT(" OVER") : TEXT(""));
		R.bPackOver = StorageKg > 0.f && PackKg > StorageKg + .05f;
		R.Pack = Kg(PackKg, false) + TEXT(" / ") + Kg(StorageKg, true) + (R.bPackOver ? TEXT(" kg OVER") : TEXT(" kg"));
		R.PackFill = StorageKg > 0.f ? FMath::Clamp(PackKg / StorageKg, 0.f, 1.f) : 0.f;
		R.bCarryOver = CarryCapacityKg > 0.f && CarriedKg > CarryCapacityKg + .05f;
		R.Carry = Kg(CarriedKg, false) + TEXT(" / ") + Kg(CarryCapacityKg, true) + (R.bCarryOver ? TEXT(" kg OVER") : TEXT(" kg"));
		return R;
	}

	FPackReadout Pack(const FAshfallShopModel& Shop, const FAshfallCharacterModel* Character)
	{
		if (!Character)
		{
			return Pack(Shop.PackWeightKg(), 0, 0, 0.f, 0.f, 0.f, false);
		}
		return Pack(Shop.PackWeightKg(), Character->PackSlotsUsed(), Character->PackSlotCapacity(), Character->StorageCapacity(), Character->CarriedWeightKg(), Character->CarryCapacityKg(), true);
	}

	bool LooksRefused(const FString& Message)
	{
		if (Message.IsEmpty())
		{
			return false;
		}
		const FString L = Message.ToLower();
		for (const TCHAR* Word : { TEXT("not enough"), TEXT("cannot"), TEXT("full"), TEXT("locked"), TEXT("does not"), TEXT("under attack"), TEXT("no salvage"),
			TEXT("nothing to store"), TEXT("stays in the cache"), TEXT("exceeds"), TEXT("refused"), TEXT("capacity") })
		{
			if (L.Contains(Word))
			{
				return true;
			}
		}
		return false;
	}

	FString Describe(const TArray<FAshfallItemStack>& Stacks, const FAshfallShopModel* Shop)
	{
		TArray<FString> Parts;
		for (const FAshfallItemStack& S : Stacks)
		{
			if (S.Quantity > 0)
			{
				Parts.Add(FString::Printf(TEXT("%s ×%d"), *NameOf(Shop, S.ItemId), S.Quantity));
			}
		}
		return FString::Join(Parts, TEXT(", "));
	}

	// ---- Home locker

	bool IsSalvage(const FAshfallItemSpec* Item, bool bConsumable, bool bEquipment, const FAshfallCraftingCatalog* Recipes)
	{
		if (!Item || bConsumable || bEquipment)
		{
			return false;
		}
		if (Recipes)
		{
			const FString Id = Item->Id.ToString();
			for (const FAshfallCraftRecipe& R : Recipes->Recipes)
			{
				if (R.RequiredTools.Contains(Id))
				{
					return false;
				}
			}
			for (const FAshfallCraftRecipe& R : Recipes->Recipes)
			{
				for (const FAshfallCraftIngredient& In : R.Inputs)
				{
					if (In.IsItem() ? In.Id == Id : Item->HasTag(In.Id))
					{
						return true;
					}
				}
			}
		}
		return FAshfallShopModel::BuysAsSalvage(Item);
	}

	FStoreMany StoreMany(const TArray<TPair<FName, int32>>& Candidates, TFunctionRef<bool(FName)> IsLocked, TFunctionRef<bool(FName, int32, FString&)> Store,
		int32 Capacity, const FString& What, const FString& None, TFunctionRef<FString(FName)> NameOf)
	{
		FStoreMany R;
		TArray<TPair<FName, int32>> Skipped, Moving;
		for (const TPair<FName, int32>& C : Candidates)
		{
			(IsLocked(C.Key) ? Skipped : Moving).Add(C);
		}
		FString LockedNote;
		if (Skipped.Num() > 0)
		{
			TArray<FString> Names;
			for (int32 I = 0; I < Skipped.Num() && I < 3; ++I) { Names.Add(NameOf(Skipped[I].Key)); }
			LockedNote = FString::Printf(TEXT(" %d locked %s in your pack (%s%s)."), Skipped.Num(), Skipped.Num() == 1 ? TEXT("kind stays") : TEXT("kinds stay"),
				*FString::Join(Names, TEXT(", ")), Skipped.Num() > 3 ? TEXT("…") : TEXT(""));
		}
		const bool bSalvage = What == TEXT("salvage");
		if (Moving.Num() == 0)
		{
			R.bRefused = true;
			R.Text = Candidates.Num() == 0 ? None : FString::Printf(TEXT("Nothing to store: every %s in your pack is locked."), bSalvage ? TEXT("piece of salvage") : TEXT("stack")) + LockedNote;
			return R;
		}
		bool bFull = false;
		for (const TPair<FName, int32>& M : Moving)
		{
			FString Reason;
			if (!Store(M.Key, M.Value, Reason))
			{
				if (Reason == TEXT("locker_full")) { bFull = true; break; }
				continue;
			}
			++R.Kinds;
			R.Units += M.Value;
		}
		if (R.Kinds == 0)
		{
			R.bRefused = true;
			R.Text = FString::Printf(TEXT("The locker is full (%d stacks)."), Capacity) + LockedNote;
			return R;
		}
		R.Text = FString::Printf(TEXT("Stored %d %s (%d kinds) in the locker."), R.Units, bSalvage ? TEXT("items of salvage") : TEXT("items"), R.Kinds)
			+ (bFull || R.Kinds < Moving.Num() ? TEXT(" The locker filled up before the rest.") : TEXT("")) + LockedNote;
		return R;
	}

	// ---- Loot window

	TArray<FAshfallItemStack> FAshfallLootWindow::Inside() const
	{
		TArray<FAshfallItemStack> Out;
		if (!Contents)
		{
			return Out;
		}
		for (const FAshfallItemStack& S : Contents->Stacks())
		{
			if (S.Quantity > 0)
			{
				Out.Add(S);
			}
		}
		const FAshfallShopModel* P = Shop;
		Out.StableSort([P](const FAshfallItemStack& A, const FAshfallItemStack& B)
		{
			const FAshfallItemSpec* SA = P ? P->Spec(A.ItemId) : nullptr;
			const FAshfallItemSpec* SB = P ? P->Spec(B.ItemId) : nullptr;
			const int32 RA = SA ? int32(SA->Rarity) : 0, RB = SB ? int32(SB->Rarity) : 0;
			if (RA != RB) { return RA > RB; }
			const FString NA = SA ? SA->Name : A.ItemId.ToString(), NB = SB ? SB->Name : B.ItemId.ToString();
			return NA.Compare(NB, ESearchCase::CaseSensitive) < 0;
		});
		return Out;
	}

	FString FAshfallLootWindow::Heading() const
	{
		return Source.IsEmpty() ? FString(TEXT("SALVAGE")) : Source.ToUpper();
	}

	FString FAshfallLootWindow::Counts() const
	{
		const TArray<FAshfallItemStack> In = Inside();
		int32 Items = 0;
		for (const FAshfallItemStack& S : In) { Items += S.Quantity; }
		return FString::Printf(TEXT("· %d %s · %d items"), In.Num(), In.Num() == 1 ? TEXT("stack") : TEXT("stacks"), Items);
	}

	FString FAshfallLootWindow::SelectionLine(FName Id) const
	{
		const FAshfallItemSpec* Spec = Shop && !Id.IsNone() ? Shop->Spec(Id) : nullptr;
		if (!Spec || !Contents)
		{
			return TEXT("Select an item in the cache.");
		}
		return FString::Printf(TEXT("%s · %d in the cache · %s kg each"), *Spec->Name, Contents->Quantity(Id), *Weight2(Spec->WeightKg));
	}

	FAshfallLootWindow::FResult FAshfallLootWindow::TakeAll()
	{
		FResult R;
		if (!Contents || !Shop)
		{
			return R;
		}
		TArray<FAshfallItemStack> Taken;
		if (TakeAllHook)
		{
			const TArray<FAshfallItemStack> Before = Contents->Stacks();
			R.Units = TakeAllHook();
			for (const FAshfallItemStack& B : Before)
			{
				const int32 Moved = B.Quantity - Contents->Quantity(B.ItemId);
				if (Moved > 0) { Taken.Add(FAshfallItemStack(B.ItemId, Moved)); }
			}
		}
		else
		{
			TArray<FAshfallItemStack> Left;
			Contents->Collect(*Shop, Taken, Left);
			for (const FAshfallItemStack& S : Taken) { R.Units += S.Quantity; }
		}
		if (Contents->Empty())
		{
			R.bEmptied = true;
			R.Text = R.Units > 0 ? FString::Printf(TEXT("Took everything: %s."), *Describe(Taken, Shop)) : FString(TEXT("The cache is empty."));
			return R;
		}
		R.bRefused = true;
		R.Text = (R.Units > 0 ? FString::Printf(TEXT("Took %s. "), *Describe(Taken, Shop)) : FString()) + FString::Printf(TEXT("Your pack is full: %s stays in the cache."), *Describe(Contents->Stacks(), Shop));
		return R;
	}

	FAshfallLootWindow::FResult FAshfallLootWindow::Take(FName Id, int32 Count)
	{
		FResult R;
		if (!Contents || !Shop || Id.IsNone())
		{
			return R;
		}
		const FAshfallItemSpec* Spec = Shop->Spec(Id);
		const FString Name = Spec ? Spec->Name : Id.ToString();
		FString Reason;
		const int32 Moved = TakeHook ? TakeHook(Id, Count, Reason) : Contents->Take(*Shop, Id, Count, Reason);
		if (Moved < 1)
		{
			R.bRefused = true;
			if (Reason == TEXT("stack_full")) { R.Text = FString::Printf(TEXT("Your pack cannot hold more %s (limit %d). It stays in the cache."), *Name, Spec ? Spec->MaxStack : 0); }
			else if (Reason == TEXT("not_here")) { R.Text = FString::Printf(TEXT("The cache holds no %s."), *Name); }
			else if (Reason == TEXT("unknown")) { R.Text = FString::Printf(TEXT("%s cannot be carried."), *Name); }
			else { R.Text = (Reason.Contains(TEXT("capacity")) ? Reason : FString(TEXT("Your pack is full."))) + TEXT(" ") + Name + TEXT(" stays in the cache."); }
			return R;
		}
		R.Units = Moved;
		const int32 Left = Contents->Quantity(Id);
		R.Text = FString::Printf(TEXT("Took %d × %s."), Moved, *Name);
		if (Left > 0 && Count > Moved)
		{
			R.Text += FString::Printf(TEXT(" Your pack is full: %d stay in the cache."), Left);
			R.bRefused = true;
		}
		if (Contents->Empty())
		{
			R.bEmptied = true;
			R.Text += TEXT(" The cache is empty.");
		}
		return R;
	}

	// ---- Sector grid

	void FAshfallSectorGrid::Open(const TArray<FAshfallTravelNode>& Destinations, const TSet<FString>& UnlockedTerminals, float TransitionSeconds)
	{
		NodeList.Reset();
		ProgressValue = 0.f;
		Seconds = FMath::Max(.01f, TransitionSeconds);
		LinkedId.Reset();
		PendingTerminal.Reset();
		for (const FAshfallTravelNode& N : Destinations)
		{
			if (N.Id.IsEmpty()) { continue; }
			FGridNode G;
			G.Id = N.Id;
			G.Name = N.Name;
			G.Description = N.Description;
			NodeList.Add(G);
		}
		TArray<FString> Relays = UnlockedTerminals.Array();
		Relays.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
		for (const FString& T : Relays)
		{
			if (T.IsEmpty()) { continue; }
			FGridNode G;
			G.Id = TEXT("terminal:") + T;
			// Unity names a relay after its scene terminal; without the world the id reads as words.
			FString Words = T.Replace(TEXT("_"), TEXT(" "));
			G.Name = TEXT("Berms relay · ") + Words;
			G.Description = TEXT("Fast travel to an Outer Berms Lattice relay you have brought online.");
			G.bFastTravel = true;
			G.TerminalId = T;
			NodeList.Add(G);
		}
		SetCombatBlock(CombatReason);
	}

	void FAshfallSectorGrid::Tick(float Dt)
	{
		if (ProgressValue < 1.f)
		{
			ProgressValue = FMath::Min(1.f, ProgressValue + Dt / Seconds);
		}
	}

	void FAshfallSectorGrid::SetCombatBlock(const FString& Reason)
	{
		CombatReason = Reason;
		for (FGridNode& N : NodeList)
		{
			N.bUnavailable = N.bFastTravel && !Reason.IsEmpty();
			N.Reason = N.bUnavailable ? Reason : FString();
		}
	}

	FAshfallSectorGrid::ESelect FAshfallSectorGrid::Select(int32 Index, FString& OutNotice)
	{
		OutNotice.Reset();
		if (!Ready() || !NodeList.IsValidIndex(Index))
		{
			return ESelect::Ignored;
		}
		const FGridNode& N = NodeList[Index];
		if (N.bUnavailable)
		{
			OutNotice = N.Reason;
			return ESelect::Unavailable;
		}
		if (N.bFastTravel)
		{
			PendingTerminal = N.TerminalId;
			OutNotice = FString::Printf(TEXT("Travel to %s? The link holds until you arrive."), *N.Name);
			return ESelect::ConfirmTravel;
		}
		LinkedId = N.Id;
		PendingTerminal.Reset();
		OutNotice = FString::Printf(TEXT("Link established to %s."), *N.Name);
		return ESelect::Linked;
	}

	FString FAshfallSectorGrid::ConfirmTravel()
	{
		FString T = PendingTerminal;
		PendingTerminal.Reset();
		return T;
	}

	// ---- Video preview

	bool FVideoValues::operator==(const FVideoValues& O) const
	{
		return Resolution == O.Resolution && bFullscreen == O.bFullscreen && Preset == O.Preset && RenderScale == O.RenderScale && Shadows == O.Shadows
			&& LumenQuality == O.LumenQuality && EffectsQuality == O.EffectsQuality
			&& AntiAliasing == O.AntiAliasing && Textures == O.Textures && FrameLimit == O.FrameLimit && bPostProcessing == O.bPostProcessing && bVSync == O.bVSync;
	}

	int32 FAshfallVideoPreview::SecondsRemaining(double Now) const
	{
		return bPreviewing ? FMath::Max(0, FMath::CeilToInt(float(Deadline - Now))) : 0;
	}

	float FAshfallVideoPreview::Fraction(double Now) const
	{
		return bPreviewing ? FMath::Clamp(float(Deadline - Now) / PreviewSeconds, 0.f, 1.f) : 0.f;
	}

	bool FAshfallVideoPreview::Apply(double Now)
	{
		if (bPreviewing || !HasChanges())
		{
			return false;
		}
		bPreviewing = true;
		Deadline = Now + PreviewSeconds;
		Message.Reset();
		return true;
	}

	bool FAshfallVideoPreview::Keep()
	{
		if (!bPreviewing)
		{
			return false;
		}
		bPreviewing = false;
		Confirmed = Draft;
		Message = TEXT("Video settings saved.");
		return true;
	}

	bool FAshfallVideoPreview::Revert()
	{
		if (!bPreviewing)
		{
			return false;
		}
		bPreviewing = false;
		Draft = Confirmed;
		Message = TEXT("Previous video settings restored.");
		return true;
	}

	bool FAshfallVideoPreview::Tick(double Now)
	{
		return bPreviewing && Now >= Deadline && Revert();
	}

	// ---- Photo controls

	void FAshfallPhotoControls::MoveSelection(int32 Direction)
	{
		const int32 N = RowCount();
		Selected = ((Selected + FMath::Sign(Direction)) % N + N) % N;
	}

	bool FAshfallPhotoControls::Adjust(EPhotoRow Row, int32 Direction, bool bCoarse)
	{
		const int32 D = FMath::Sign(Direction);
		if (D == 0)
		{
			return false;
		}
		auto Set = [](float& Field, float Value) { if (FMath::IsNearlyEqual(Field, Value)) { return false; } Field = Value; return true; };
		switch (Row)
		{
		case EPhotoRow::FieldOfView: return Set(FieldOfView, FMath::Clamp(FieldOfView + D * (bCoarse ? 5.f : 1.f), MinFieldOfView, MaxFieldOfView));
		case EPhotoRow::Roll: return Set(Roll, FMath::Clamp(Roll + D * (bCoarse ? 5.f : 1.f), -MaxRoll, MaxRoll));
		case EPhotoRow::FocusDistance: return Set(FocusDistance, FMath::Clamp(FocusDistance * FMath::Pow(bCoarse ? 1.25f : 1.05f, float(D)), MinFocus, MaxFocus));
		case EPhotoRow::Aperture: return Set(Aperture, FMath::Clamp(Aperture * FMath::Pow(2.f, D * (bCoarse ? .5f : 1.f / 6.f)), MinAperture, MaxAperture));
		case EPhotoRow::Exposure: return Set(Exposure, FMath::Clamp(FMath::RoundHalfToEven((Exposure + D * (bCoarse ? .5f : .1f)) * 10.f) / 10.f, -MaxExposure, MaxExposure));
		case EPhotoRow::TimeOfDay: return Set(Hour, FMath::Fmod(FMath::Fmod(Hour + D * (bCoarse ? 1.f : .25f), 24.f) + 24.f, 24.f));
		case EPhotoRow::DepthOfField: bDepthOfField = !bDepthOfField; return true;
		case EPhotoRow::Player: bPlayerVisible = !bPlayerVisible; return true;
		case EPhotoRow::Hud: bHudVisible = !bHudVisible; return true;
		default: return false;
		}
	}

	FString FAshfallPhotoControls::Label(EPhotoRow Row)
	{
		switch (Row)
		{
		case EPhotoRow::FieldOfView: return TEXT("Field of view");
		case EPhotoRow::Roll: return TEXT("Roll");
		case EPhotoRow::DepthOfField: return TEXT("Depth of field");
		case EPhotoRow::FocusDistance: return TEXT("Focus distance");
		case EPhotoRow::Aperture: return TEXT("Aperture");
		case EPhotoRow::Exposure: return TEXT("Exposure");
		case EPhotoRow::TimeOfDay: return TEXT("Time of day");
		case EPhotoRow::Player: return TEXT("Colonist");
		case EPhotoRow::Hud: return TEXT("Interface");
		case EPhotoRow::Capture: return TEXT("Capture · F12 / click");
		default: return TEXT("Exit · P / Esc");
		}
	}

	FString FAshfallPhotoControls::Value(EPhotoRow Row) const
	{
		switch (Row)
		{
		case EPhotoRow::FieldOfView: return FString::Printf(TEXT("%d°"), FMath::RoundToInt(FieldOfView));
		case EPhotoRow::Roll: { const int32 R = FMath::RoundToInt(Roll); return R > 0 ? FString::Printf(TEXT("+%d°"), R) : FString::Printf(TEXT("%d°"), R); }
		case EPhotoRow::DepthOfField: return bDepthOfField ? TEXT("On") : TEXT("Off");
		case EPhotoRow::FocusDistance: return FocusDistance < 10.f ? FString::Printf(TEXT("%.1f m"), FocusDistance) : FString::Printf(TEXT("%d m"), FMath::RoundToInt(FocusDistance));
		case EPhotoRow::Aperture: return FString::Printf(TEXT("f/%.1f"), Aperture);
		case EPhotoRow::Exposure: return FMath::IsNearlyZero(Exposure, .05f) ? FString(TEXT("0.0 EV")) : FString::Printf(TEXT("%+.1f EV"), Exposure);
		case EPhotoRow::TimeOfDay:
		{
			const int32 H = FMath::FloorToInt(Hour);
			const int32 M = FMath::FloorToInt(FMath::Fmod(Hour, 1.f) * 60.f + .001f);
			return FString::Printf(TEXT("%02d:%02d"), H, M);
		}
		case EPhotoRow::Player: return bPlayerVisible ? TEXT("Shown") : TEXT("Hidden");
		case EPhotoRow::Hud: return bHudVisible ? TEXT("Shown") : TEXT("Hidden");
		default: return FString();
		}
	}

	float FAshfallPhotoControls::Fraction(EPhotoRow Row) const
	{
		auto F = [](float V, float Min, float Max) { return FMath::Clamp((V - Min) / (Max - Min), 0.f, 1.f); };
		switch (Row)
		{
		case EPhotoRow::FieldOfView: return F(FieldOfView, MinFieldOfView, MaxFieldOfView);
		case EPhotoRow::Roll: return F(Roll, -MaxRoll, MaxRoll);
		case EPhotoRow::FocusDistance: return F(FMath::Loge(FocusDistance), FMath::Loge(MinFocus), FMath::Loge(MaxFocus));
		case EPhotoRow::Aperture: return F(FMath::Loge(Aperture), FMath::Loge(MinAperture), FMath::Loge(MaxAperture));
		case EPhotoRow::Exposure: return F(Exposure, -MaxExposure, MaxExposure);
		case EPhotoRow::TimeOfDay: return F(Hour, 0.f, 24.f);
		default: return 0.f;
		}
	}

	// ---- Knock-down card

	FKnockdownCard KnockdownCard(const FKnockdown& Down, const FAshfallShopModel* Shop, bool bCompact)
	{
		FKnockdownCard Card;
		Card.Kept = TEXT("Kept: credits, skills, schematics, your locker, implants, pistol and issue pack.");
		TArray<FName> Order;
		TMap<FName, int32> Sum;
		for (const FAshfallItemStack& S : Down.Lost)
		{
			if (!Sum.Contains(S.ItemId)) { Order.Add(S.ItemId); }
			Sum.FindOrAdd(S.ItemId) += S.Quantity;
		}
		if (Order.Num() == 0)
		{
			Card.bEmpty = true;
		}
		const int32 Limit = bCompact ? 3 : 6;
		for (int32 I = 0; I < Order.Num() && I < Limit; ++I)
		{
			Card.Rows.Add(TPair<int32, FString>(Sum[Order[I]], NameOf(Shop, Order[I])));
		}
		if (Order.Num() > Limit)
		{
			Card.More = FString::Printf(TEXT("and %d more"), Order.Num() - Limit);
		}
		TArray<FString> Back;
		for (const FName& Id : Down.Returning) { Back.Add(NameOf(Shop, Id)); }
		if (Down.Lost.Num() > 0)
		{
			const FString Recover = TEXT("Follow the Dropped gear marker on your compass or map (M) to recover your kit.");
			Card.Found = Back.Num() > 0 ? Recover + TEXT(" Also re-dropped: ") + FString::Join(Back, TEXT(", ")) + TEXT(".") : Recover;
		}
		else if (Back.Num() > 0)
		{
			Card.Found = TEXT("Can be found again: ") + FString::Join(Back, TEXT(", ")) + TEXT(".");
		}
		return Card;
	}

	// ---- Bench HUD

	FString GradeName(EAshfallCraftQuality Quality)
	{
		switch (Quality)
		{
		case EAshfallCraftQuality::Rough: return TEXT("ROUGH");
		case EAshfallCraftQuality::Standard: return TEXT("STANDARD");
		default: return TEXT("FINE");
		}
	}

	void VerbHelp(uint8 Verb, FString& OutMouse, FString& OutKeys)
	{
		switch (EAshfallAssemblyVerb(Verb))
		{
		case EAshfallAssemblyVerb::Seat:
			OutMouse = TEXT("Drag it with the left button to where it goes · wheel turns it");
			OutKeys = TEXT("Space takes · arrows or Tab to its place · Space sets · Q, Shift+Q turn");
			break;
		case EAshfallAssemblyVerb::Turn:
			OutMouse = TEXT("Hold the left button and circle the mouse the way it turns");
			OutKeys = TEXT("Hold Space · ← → in turn");
			break;
		case EAshfallAssemblyVerb::Path:
			OutMouse = TEXT("Hold the left button and draw along the line");
			OutKeys = TEXT("Hold Space · arrows follow the line");
			break;
		case EAshfallAssemblyVerb::Window:
			OutMouse = TEXT("Click while the gauge is in the band");
			OutKeys = TEXT("Space while the gauge is in the band");
			break;
		case EAshfallAssemblyVerb::Wipe:
			OutMouse = TEXT("Hold the left button and rub across it");
			OutKeys = TEXT("Hold Space · arrows rub");
			break;
		case EAshfallAssemblyVerb::Point:
			OutMouse = TEXT("Click the mark");
			OutKeys = TEXT("Arrows or Tab to the mark · Space");
			break;
		default:
			OutMouse = TEXT("Flick the mouse the way it goes");
			OutKeys = TEXT("Space and an arrow");
			break;
		}
	}

	FBenchHud BenchHud(const FAshfallAssemblySession& Session, const FString& ActionLine)
	{
		FBenchHud H;
		const FAshfallAssemblyJob* Job = Session.Job();
		const FAshfallAssemblyRecipeData& Recipe = Session.ActiveRecipe();
		H.Title = (Recipe.CraftRecipeId.IsEmpty() ? Recipe.Id : Recipe.CraftRecipeId).Replace(TEXT("_"), TEXT(" ")).ToUpper();
		H.StageCount = Recipe.Stages.Num();
		H.bFirstBuild = Session.FirstBuild();
		H.Waiting = Session.WaitingNotice();
		H.Notice = Session.LastNotice();
		H.Prompt = ActionLine;
		if (!Job)
		{
			return H;
		}
		H.StageIndex = FMath::Min(Job->StageIndex(), H.StageCount);
		const FAshfallAssemblyStageDef* Stage = Job->Stage();
		H.Stage = Stage ? FString::Printf(TEXT("Stage %d of %d · %s"), H.StageIndex + 1, H.StageCount, *Stage->Label) : FString::Printf(TEXT("All %d stages done"), H.StageCount);
		H.Faults = Job->Faults();
		H.Score = Job->Score();
		H.Grade = GradeName(Job->Quality());
		if (Stage)
		{
			TOptional<FAshfallAssemblyActionRef> Next = Session.NextAction();
			for (const FAshfallAssemblyStepDef& Step : Stage->Steps)
			{
				FBenchStep S;
				S.Id = Step.Id;
				S.Label = Step.Label.IsEmpty() ? Step.Id : Step.Label;
				S.Total = Step.Actions.Num();
				S.Done = Job->ActionsDone(Step.Id);
				S.Faults = Job->FaultsOn(Step.Id);
				const EAshfallAssemblyStepState State = Job->State(Step.Id);
				if (State == EAshfallAssemblyStepState::Done) { S.Look = EStepLook::Done; }
				else if (Step.bRecovery) { if (State == EAshfallAssemblyStepState::Dormant || State == EAshfallAssemblyStepState::Locked) { continue; } S.Look = EStepLook::Recovery; }
				else if (Next.IsSet() && Next->Step == &Step) { S.Look = EStepLook::Active; }
				else if (State == EAshfallAssemblyStepState::Available || State == EAshfallAssemblyStepState::Active) { S.Look = EStepLook::Open; }
				else { S.Look = EStepLook::Locked; }
				H.Steps.Add(S);
			}
			if (Next.IsSet() && Next->IsValid())
			{
				VerbHelp(uint8(Next->Action->Verb), H.Verb, H.Keys);
				H.Tool = Next->Action->Tool;
				if (H.Prompt.IsEmpty())
				{
					H.Prompt = Next->Step->Label;
				}
			}
		}
		return H;
	}

	FString KnownUsesLine(FName ItemId, const FAshfallCraftingModel* Crafting, const FAshfallFieldOrders* Orders, const FAshfallItemSpec* Spec, const FAshfallJobBoardModel* Jobs)
	{
		if (ItemId.IsNone()) { return FString(); }
		TArray<FString> Uses;
		if (Jobs)
		{
			for (const FAshfallActiveJobState& Active : Jobs->ActiveJobs())
			{
				const FAshfallJobDefinition* Def = Jobs->Catalog().FindJob(Active.Id);
				if (Def && Def->RequiredItemId == ItemId && !Def->Title.IsEmpty())
				{
					Uses.AddUnique(TEXT("Job: ") + Def->Title);
				}
			}
		}
		if (Orders)
		{
			auto CheckOrder = [&](const FAshfallFieldOrder* O)
			{
				if (O && O->TargetItemId == ItemId && !O->Title.IsEmpty())
				{
					Uses.AddUnique(TEXT("Order: ") + O->Title);
				}
			};
			CheckOrder(Orders->Progress().Current());
			for (const FAshfallFieldOrder* E : Orders->ActiveErrands()) { CheckOrder(E); }
		}
		if (Crafting)
		{
			const FAshfallItemSpec* ItemSpec = Spec ? Spec : Crafting->Item(ItemId);
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				for (const FAshfallCraftRecipe& R : Crafting->Data().Recipes)
				{
					const bool bKnown = Crafting->Knows(R.Id);
					if ((Pass == 0 && !bKnown) || (Pass == 1 && bKnown)) { continue; }
					bool bMatches = false;
					for (const FAshfallCraftIngredient& In : R.Inputs)
					{
						if (In.IsItem() ? (In.ItemName() == ItemId) : (ItemSpec && FAshfallRecipePartProgress::Matches(In, ItemSpec)))
						{
							bMatches = true;
							break;
						}
					}
					if (bMatches && !R.Name.IsEmpty()) { Uses.AddUnique(R.Name); }
				}
			}
		}
		if (Uses.Num() == 0) { return FString(); }
		FString Joined;
		const int32 Show = FMath::Min(3, Uses.Num());
		for (int32 I = 0; I < Show; ++I)
		{
			if (I > 0) { Joined += TEXT(", "); }
			Joined += Uses[I];
		}
		if (Uses.Num() > Show) { Joined += FString::Printf(TEXT(" (+%d more)"), Uses.Num() - Show); }
		return TEXT("Used in: ") + Joined;
	}
}
