#include "Vehicles/AshfallVehicleRules.h"

#include "Dom/JsonValue.h"

namespace
{
	bool IsFiniteF(float V) { return FMath::IsFinite(V); }

	float NumberOr(const TSharedPtr<FJsonObject>& O, const TCHAR* Name, float Default)
	{
		double V = 0;
		if (O.IsValid() && O->TryGetNumberField(Name, V)) return float(V);
		// JsonUtility writes NaN/Infinity as strings when hand-edited; treat them as non-finite numbers.
		FString S;
		if (O.IsValid() && O->TryGetStringField(Name, S))
		{
			if (S.Equals(TEXT("NaN"), ESearchCase::IgnoreCase)) return NAN;
			if (S.Contains(TEXT("Infinity"))) return S.StartsWith(TEXT("-")) ? -INFINITY : INFINITY;
		}
		return Default;
	}

	bool BoolOr(const TSharedPtr<FJsonObject>& O, const TCHAR* Name, bool Default)
	{
		bool V = false;
		return O.IsValid() && O->TryGetBoolField(Name, V) ? V : Default;
	}

	int32 IntOr(const TSharedPtr<FJsonObject>& O, const TCHAR* Name, int32 Default)
	{
		double V = 0;
		return O.IsValid() && O->TryGetNumberField(Name, V) ? int32(V) : Default;
	}

	TSharedRef<FJsonObject> Vec(const FVector& V)
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetNumberField(TEXT("x"), V.X);
		O->SetNumberField(TEXT("y"), V.Y);
		O->SetNumberField(TEXT("z"), V.Z);
		return O;
	}

	FName NameOr(const TSharedPtr<FJsonObject>& O, const TCHAR* Name, FName Default)
	{
		FString S;
		return O.IsValid() && O->TryGetStringField(Name, S) && !S.IsEmpty() ? FName(*S) : Default;
	}
}

FAshfallMuleModularState FAshfallMuleModularState::DefaultPersonalStarter()
{
	FAshfallMuleModularState S;
	S.bUseModular = true;
	S.bOwned = false;
	S.Wheels[0] = TEXT("none");
	S.Wheels[1] = TEXT("stock");
	S.Wheels[2] = TEXT("stock");
	S.Wheels[3] = TEXT("none");
	S.Engine = TEXT("burned");
	S.PowerCell = TEXT("none");
	S.Bed = TEXT("none");
	S.Armor = TEXT("none");
	S.WeaponMount = TEXT("none");
	S.LuggageRack = TEXT("none");
	S.PipMount = TEXT("none");
	S.bHoodOpen = true;
	S.bCassetteExtracted = false;
	S.bTailgateOpen = false;
	return S;
}

FAshfallMuleModularState FAshfallMuleModularState::DefaultYardLoaner()
{
	FAshfallMuleModularState S;
	S.bUseModular = false;
	S.bOwned = true;
	return S;
}

bool FAshfallMuleModularState::HasWheel(int32 Index) const
{
	return Index >= 0 && Index < 4 && Wheels[Index] != NAME_None && Wheels[Index] != TEXT("none");
}

int32 FAshfallMuleModularState::WheelCountInstalled() const
{
	int32 Count = 0;
	for (int32 I = 0; I < 4; ++I)
	{
		if (HasWheel(I)) ++Count;
	}
	return Count;
}

int32 FAshfallMuleModularState::AllTerrainWheelCount() const
{
	int32 Count = 0;
	for (int32 I = 0; I < 4; ++I)
	{
		if (Wheels[I] == TEXT("allterrain")) ++Count;
	}
	return Count;
}

bool FAshfallMuleModularState::IsRoadworthy() const
{
	if (!bUseModular) return true;
	return WheelCountInstalled() == 4
		&& Engine != NAME_None && Engine != TEXT("none") && Engine != TEXT("burned")
		&& PowerCell != NAME_None && PowerCell != TEXT("none");
}

FString FAshfallMuleModularState::MissingRoadworthySummary() const
{
	if (!bUseModular) return FString();
	TArray<FString> Missing;
	static const TCHAR* WheelLabels[4] = { TEXT("FL Wheel"), TEXT("FR Wheel"), TEXT("RL Wheel"), TEXT("RR Wheel") };
	for (int32 I = 0; I < 4; ++I)
	{
		if (!HasWheel(I)) Missing.Add(WheelLabels[I]);
	}
	if (Engine == NAME_None || Engine == TEXT("none") || Engine == TEXT("burned"))
		Missing.Add(TEXT("Drive Controller"));
	if (PowerCell == NAME_None || PowerCell == TEXT("none"))
		Missing.Add(TEXT("Nano-Cell Cassette"));
	return FString::Join(Missing, TEXT(", "));
}

int32 FAshfallMuleModularState::UpgradeCount() const
{
	int32 Count = 0;
	if (AllTerrainWheelCount() >= 4) ++Count;
	if (Engine == TEXT("tuned")) ++Count;
	if (PowerCell == TEXT("high_cap")) ++Count;
	if (Bed != NAME_None && Bed != TEXT("none")) ++Count;
	if (Armor != NAME_None && Armor != TEXT("none")) ++Count;
	if (WeaponMount != NAME_None && WeaponMount != TEXT("none")) ++Count;
	if (LuggageRack != NAME_None && LuggageRack != TEXT("none")) ++Count;
	if (PipMount != NAME_None && PipMount != TEXT("none")) ++Count;
	return Count;
}

FName FAshfallMuleModularState::GetSlot(EAshfallMuleSlot Slot) const
{
	switch (Slot)
	{
	case EAshfallMuleSlot::WheelFL: return Wheels[0];
	case EAshfallMuleSlot::WheelFR: return Wheels[1];
	case EAshfallMuleSlot::WheelRL: return Wheels[2];
	case EAshfallMuleSlot::WheelRR: return Wheels[3];
	case EAshfallMuleSlot::Engine: return Engine;
	case EAshfallMuleSlot::PowerCell: return PowerCell;
	case EAshfallMuleSlot::Bed: return Bed;
	case EAshfallMuleSlot::Armor: return Armor;
	case EAshfallMuleSlot::WeaponMount: return WeaponMount;
	case EAshfallMuleSlot::LuggageRack: return LuggageRack;
	case EAshfallMuleSlot::PipMount: return PipMount;
	default: return TEXT("none");
	}
}

void FAshfallMuleModularState::SetSlot(EAshfallMuleSlot Slot, FName Variant)
{
	const FName Clean = Variant.IsNone() ? FName(TEXT("none")) : Variant;
	switch (Slot)
	{
	case EAshfallMuleSlot::WheelFL: Wheels[0] = Clean; break;
	case EAshfallMuleSlot::WheelFR: Wheels[1] = Clean; break;
	case EAshfallMuleSlot::WheelRL: Wheels[2] = Clean; break;
	case EAshfallMuleSlot::WheelRR: Wheels[3] = Clean; break;
	case EAshfallMuleSlot::Engine: Engine = Clean; break;
	case EAshfallMuleSlot::PowerCell: PowerCell = Clean; break;
	case EAshfallMuleSlot::Bed: Bed = Clean; break;
	case EAshfallMuleSlot::Armor: Armor = Clean; break;
	case EAshfallMuleSlot::WeaponMount: WeaponMount = Clean; break;
	case EAshfallMuleSlot::LuggageRack: LuggageRack = Clean; break;
	case EAshfallMuleSlot::PipMount: PipMount = Clean; break;
	default: break;
	}
}

FName FAshfallMuleModularState::SlotId(EAshfallMuleSlot Slot)
{
	switch (Slot)
	{
	case EAshfallMuleSlot::WheelFL: return TEXT("wheel_fl");
	case EAshfallMuleSlot::WheelFR: return TEXT("wheel_fr");
	case EAshfallMuleSlot::WheelRL: return TEXT("wheel_rl");
	case EAshfallMuleSlot::WheelRR: return TEXT("wheel_rr");
	case EAshfallMuleSlot::Engine: return TEXT("engine");
	case EAshfallMuleSlot::PowerCell: return TEXT("power_cell");
	case EAshfallMuleSlot::Bed: return TEXT("bed");
	case EAshfallMuleSlot::Armor: return TEXT("armor");
	case EAshfallMuleSlot::WeaponMount: return TEXT("weapon_mount");
	case EAshfallMuleSlot::LuggageRack: return TEXT("luggage_rack");
	case EAshfallMuleSlot::PipMount: return TEXT("pip_mount");
	default: return NAME_None;
	}
}

FString FAshfallMuleModularState::SlotDisplayName(EAshfallMuleSlot Slot)
{
	switch (Slot)
	{
	case EAshfallMuleSlot::WheelFL: return TEXT("Front-Left Wheel");
	case EAshfallMuleSlot::WheelFR: return TEXT("Front-Right Wheel");
	case EAshfallMuleSlot::WheelRL: return TEXT("Rear-Left Wheel");
	case EAshfallMuleSlot::WheelRR: return TEXT("Rear-Right Wheel");
	case EAshfallMuleSlot::Engine: return TEXT("Drive Controller");
	case EAshfallMuleSlot::PowerCell: return TEXT("Nano-Cell Cassette");
	case EAshfallMuleSlot::Bed: return TEXT("Rear Cargo / Bed");
	case EAshfallMuleSlot::Armor: return TEXT("Chassis Armor");
	case EAshfallMuleSlot::WeaponMount: return TEXT("Weapon Hardpoint");
	case EAshfallMuleSlot::LuggageRack: return TEXT("Overhead Rack");
	case EAshfallMuleSlot::PipMount: return TEXT("Pip Dock Hardpoint");
	default: return TEXT("Unknown Slot");
	}
}

FString FAshfallMuleModularState::VariantDisplayName(EAshfallMuleSlot Slot, FName Variant)
{
	if (Variant.IsNone() || Variant == TEXT("none")) return TEXT("Empty");
	if (Slot <= EAshfallMuleSlot::WheelRR)
	{
		if (Variant == TEXT("stock")) return TEXT("Stock Yard Wheel");
		if (Variant == TEXT("allterrain")) return TEXT("All-Terrain Desert Wheel");
	}
	if (Slot == EAshfallMuleSlot::Engine)
	{
		if (Variant == TEXT("burned")) return TEXT("Burned Starter Controller (Fault)");
		if (Variant == TEXT("stock")) return TEXT("Rebuilt Drive Controller");
		if (Variant == TEXT("tuned")) return TEXT("Wound Copper High-Torque Core");
	}
	if (Slot == EAshfallMuleSlot::PowerCell)
	{
		if (Variant == TEXT("standard")) return TEXT("Standard Nano-Cell Cassette");
		if (Variant == TEXT("high_cap")) return TEXT("High-Capacity Dual Cassette");
	}
	if (Slot == EAshfallMuleSlot::Bed)
	{
		if (Variant == TEXT("flatbed")) return TEXT("Karaveen Flatbed Deck");
		if (Variant == TEXT("seating")) return TEXT("Dual Crew Bench Seating");
		if (Variant == TEXT("heavy_rack")) return TEXT("Heavy Expedition Cargo Rack");
	}
	if (Slot == EAshfallMuleSlot::Armor && Variant == TEXT("scrap_armor")) return TEXT("Bolted Salvage Armor Kit");
	if (Slot == EAshfallMuleSlot::WeaponMount && Variant == TEXT("pintle_pulse")) return TEXT("Rollbar Pulse Emitter");
	if (Slot == EAshfallMuleSlot::LuggageRack && Variant == TEXT("expedition_rack")) return TEXT("Overhead Expedition Rack");
	if (Slot == EAshfallMuleSlot::PipMount && Variant == TEXT("pip_bracket")) return TEXT("Pip Latch Cradle");
	return Variant.ToString();
}

TOptional<EAshfallMuleSlot> FAshfallMuleModularState::SlotFromId(const FString& Id)
{
	for (uint8 I = 0; I < uint8(EAshfallMuleSlot::Count); ++I)
	{
		const EAshfallMuleSlot S = EAshfallMuleSlot(I);
		if (SlotId(S).ToString().Equals(Id, ESearchCase::IgnoreCase)) return S;
	}
	return {};
}

FName FAshfallMuleModularState::ItemIdForPart(EAshfallMuleSlot Slot, FName Variant)
{
	if (Variant.IsNone() || Variant == TEXT("none") || Variant == TEXT("burned")) return NAME_None;
	if (Slot <= EAshfallMuleSlot::WheelRR)
	{
		if (Variant == TEXT("stock")) return TEXT("mule_wheel_stock");
		if (Variant == TEXT("allterrain")) return TEXT("mule_wheel_allterrain");
	}
	else if (Slot == EAshfallMuleSlot::Engine)
	{
		if (Variant == TEXT("stock")) return TEXT("mule_drive_controller");
		if (Variant == TEXT("tuned")) return TEXT("wound_coil");
	}
	else if (Slot == EAshfallMuleSlot::PowerCell)
	{
		if (Variant == TEXT("standard")) return TEXT("mule_power_cassette");
		if (Variant == TEXT("high_cap")) return TEXT("mule_power_cassette_hc");
	}
	else if (Slot == EAshfallMuleSlot::Bed)
	{
		if (Variant == TEXT("flatbed")) return TEXT("mule_bed_flatbed");
		if (Variant == TEXT("seating")) return TEXT("mule_bed_seating");
		if (Variant == TEXT("heavy_rack")) return TEXT("mule_bed_heavy_rack");
	}
	else if (Slot == EAshfallMuleSlot::Armor && Variant == TEXT("scrap_armor")) return TEXT("mule_armor_kit");
	else if (Slot == EAshfallMuleSlot::WeaponMount && Variant == TEXT("pintle_pulse")) return TEXT("mule_weapon_mount");
	else if (Slot == EAshfallMuleSlot::LuggageRack && Variant == TEXT("expedition_rack")) return TEXT("mule_luggage_rack");
	else if (Slot == EAshfallMuleSlot::PipMount && Variant == TEXT("pip_bracket")) return TEXT("mule_pip_bracket");
	return NAME_None;
}

bool FAshfallMuleModularState::VariantForItem(EAshfallMuleSlot Slot, FName ItemId, FName& OutVariant)
{
	if (Slot <= EAshfallMuleSlot::WheelRR)
	{
		if (ItemId == TEXT("mule_wheel_stock")) { OutVariant = TEXT("stock"); return true; }
		if (ItemId == TEXT("mule_wheel_allterrain")) { OutVariant = TEXT("allterrain"); return true; }
	}
	else if (Slot == EAshfallMuleSlot::Engine)
	{
		if (ItemId == TEXT("mule_drive_controller")) { OutVariant = TEXT("stock"); return true; }
		if (ItemId == TEXT("wound_coil")) { OutVariant = TEXT("tuned"); return true; }
	}
	else if (Slot == EAshfallMuleSlot::PowerCell)
	{
		if (ItemId == TEXT("mule_power_cassette")) { OutVariant = TEXT("standard"); return true; }
		if (ItemId == TEXT("mule_power_cassette_hc")) { OutVariant = TEXT("high_cap"); return true; }
	}
	else if (Slot == EAshfallMuleSlot::Bed)
	{
		if (ItemId == TEXT("mule_bed_flatbed")) { OutVariant = TEXT("flatbed"); return true; }
		if (ItemId == TEXT("mule_bed_seating")) { OutVariant = TEXT("seating"); return true; }
		if (ItemId == TEXT("mule_bed_heavy_rack")) { OutVariant = TEXT("heavy_rack"); return true; }
	}
	else if (Slot == EAshfallMuleSlot::Armor && ItemId == TEXT("mule_armor_kit")) { OutVariant = TEXT("scrap_armor"); return true; }
	else if (Slot == EAshfallMuleSlot::WeaponMount && ItemId == TEXT("mule_weapon_mount")) { OutVariant = TEXT("pintle_pulse"); return true; }
	else if (Slot == EAshfallMuleSlot::LuggageRack && ItemId == TEXT("mule_luggage_rack")) { OutVariant = TEXT("expedition_rack"); return true; }
	else if (Slot == EAshfallMuleSlot::PipMount && ItemId == TEXT("mule_pip_bracket")) { OutVariant = TEXT("pip_bracket"); return true; }
	return false;
}

TArray<FName> FAshfallMuleModularState::CandidateItemsForSlot(EAshfallMuleSlot Slot)
{
	if (Slot <= EAshfallMuleSlot::WheelRR) return { TEXT("mule_wheel_stock"), TEXT("mule_wheel_allterrain") };
	switch (Slot)
	{
	case EAshfallMuleSlot::Engine: return { TEXT("mule_drive_controller"), TEXT("wound_coil") };
	case EAshfallMuleSlot::PowerCell: return { TEXT("mule_power_cassette"), TEXT("mule_power_cassette_hc") };
	case EAshfallMuleSlot::Bed: return { TEXT("mule_bed_flatbed"), TEXT("mule_bed_seating"), TEXT("mule_bed_heavy_rack") };
	case EAshfallMuleSlot::Armor: return { TEXT("mule_armor_kit") };
	case EAshfallMuleSlot::WeaponMount: return { TEXT("mule_weapon_mount") };
	case EAshfallMuleSlot::LuggageRack: return { TEXT("mule_luggage_rack") };
	case EAshfallMuleSlot::PipMount: return { TEXT("mule_pip_bracket") };
	default: return {};
	}
}

bool FAshfallMuleModularState::IsRemovableVariant(EAshfallMuleSlot Slot, FName Variant)
{
	return ItemIdForPart(Slot, Variant) != NAME_None;
}

TSharedRef<FJsonObject> FAshfallMuleModularState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetBoolField(TEXT("useModular"), bUseModular);
	O->SetBoolField(TEXT("owned"), bOwned);
	TArray<TSharedPtr<FJsonValue>> WArr;
	for (int32 I = 0; I < 4; ++I) WArr.Add(MakeShared<FJsonValueString>(Wheels[I].ToString()));
	O->SetArrayField(TEXT("wheels"), WArr);
	O->SetStringField(TEXT("engine"), Engine.ToString());
	O->SetStringField(TEXT("powerCell"), PowerCell.ToString());
	O->SetStringField(TEXT("bed"), Bed.ToString());
	O->SetStringField(TEXT("armor"), Armor.ToString());
	O->SetStringField(TEXT("weaponMount"), WeaponMount.ToString());
	O->SetStringField(TEXT("luggageRack"), LuggageRack.ToString());
	O->SetStringField(TEXT("pipMount"), PipMount.ToString());
	O->SetBoolField(TEXT("hoodOpen"), bHoodOpen);
	O->SetBoolField(TEXT("cassetteExtracted"), bCassetteExtracted);
	O->SetBoolField(TEXT("tailgateOpen"), bTailgateOpen);
	return O;
}

FAshfallMuleModularState FAshfallMuleModularState::FromJson(const TSharedPtr<FJsonObject>& O)
{
	FAshfallMuleModularState S;
	if (!O.IsValid()) return S;
	S.bUseModular = BoolOr(O, TEXT("useModular"), false);
	S.bOwned = BoolOr(O, TEXT("owned"), true);
	const TArray<TSharedPtr<FJsonValue>>* WArr = nullptr;
	if (O->TryGetArrayField(TEXT("wheels"), WArr) && WArr)
	{
		for (int32 I = 0; I < 4 && I < WArr->Num(); ++I)
		{
			const FString W = (*WArr)[I].IsValid() ? (*WArr)[I]->AsString() : FString();
			S.Wheels[I] = W.IsEmpty() ? FName(TEXT("none")) : FName(*W);
		}
	}
	S.Engine = NameOr(O, TEXT("engine"), TEXT("stock"));
	S.PowerCell = NameOr(O, TEXT("powerCell"), TEXT("standard"));
	S.Bed = NameOr(O, TEXT("bed"), TEXT("flatbed"));
	S.Armor = NameOr(O, TEXT("armor"), TEXT("none"));
	S.WeaponMount = NameOr(O, TEXT("weaponMount"), TEXT("none"));
	S.LuggageRack = NameOr(O, TEXT("luggageRack"), TEXT("none"));
	S.PipMount = NameOr(O, TEXT("pipMount"), TEXT("none"));
	S.bHoodOpen = BoolOr(O, TEXT("hoodOpen"), false);
	S.bCassetteExtracted = BoolOr(O, TEXT("cassetteExtracted"), false);
	S.bTailgateOpen = BoolOr(O, TEXT("tailgateOpen"), false);
	return S;
}

TSharedRef<FJsonObject> FAshfallVehicleState::ToJson() const
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetNumberField(TEXT("version"), Version);
	O->SetObjectField(TEXT("position"), Vec(Position));
	O->SetNumberField(TEXT("yaw"), Yaw);
	O->SetNumberField(TEXT("condition"), Condition);
	O->SetBoolField(TEXT("motorUpgraded"), bMotorUpgraded);
	O->SetNumberField(TEXT("windingBonusPercent"), WindingBonusPercent);
	O->SetNumberField(TEXT("energyVersion"), EnergyVersion);
	O->SetNumberField(TEXT("fuelMetres"), FuelMetres);
	O->SetBoolField(TEXT("handlingUpgraded"), bHandlingUpgraded);
	O->SetBoolField(TEXT("rangeUpgraded"), bRangeUpgraded);
	O->SetBoolField(TEXT("speedUpgraded"), bSpeedUpgraded);
	if (Modular.IsSet()) O->SetObjectField(TEXT("modular"), Modular->ToJson());
	return O;
}

FAshfallVehicleState FAshfallVehicleState::FromJson(const TSharedPtr<FJsonObject>& O)
{
	FAshfallVehicleState S;
	if (!O.IsValid()) return S;
	S.Version = IntOr(O, TEXT("version"), 1);
	const TSharedPtr<FJsonObject>* P = nullptr;
	if (O->TryGetObjectField(TEXT("position"), P) && P && P->IsValid())
		S.Position = FVector(NumberOr(*P, TEXT("x"), 0), NumberOr(*P, TEXT("y"), 0), NumberOr(*P, TEXT("z"), 0));
	S.Yaw = NumberOr(O, TEXT("yaw"), 0);
	S.Condition = NumberOr(O, TEXT("condition"), 100);
	S.bMotorUpgraded = BoolOr(O, TEXT("motorUpgraded"), false);
	S.WindingBonusPercent = IntOr(O, TEXT("windingBonusPercent"), 0);
	S.EnergyVersion = IntOr(O, TEXT("energyVersion"), 0);
	S.FuelMetres = NumberOr(O, TEXT("fuelMetres"), 0);
	S.bHandlingUpgraded = BoolOr(O, TEXT("handlingUpgraded"), false);
	S.bRangeUpgraded = BoolOr(O, TEXT("rangeUpgraded"), false);
	S.bSpeedUpgraded = BoolOr(O, TEXT("speedUpgraded"), false);
	const TSharedPtr<FJsonObject>* MObj = nullptr;
	if (O->TryGetObjectField(TEXT("modular"), MObj) && MObj && MObj->IsValid())
		S.Modular = FAshfallMuleModularState::FromJson(*MObj);
	return S;
}

namespace AshfallVehicleRules
{
	float RestoreEnergy(float Saved, float Capacity, bool bHasEnergyRecord)
	{
		return !bHasEnergyRecord ? Capacity : !IsFiniteF(Saved) ? 0.f : FMath::Clamp(Saved, 0.f, Capacity);
	}

	float SpendEnergy(float Remaining, float Distance, float LoadFactor)
	{
		return !IsFiniteF(Distance) || Distance <= 0 ? Remaining : FMath::Max(0.f, Remaining - Distance * FMath::Max(1.f, LoadFactor));
	}

	FVector2D DriveAxes(const FVector2D& Move, bool bIndependentDigitalAxes)
	{
		constexpr float Diagonal = .70710678f;
		if (bIndependentDigitalAxes && FMath::Abs(FMath::Abs(Move.X) - Diagonal) < .0001f && FMath::Abs(FMath::Abs(Move.Y) - Diagonal) < .0001f)
			return FVector2D(FMath::Sign(Move.X), FMath::Sign(Move.Y));
		return Move;
	}

	float AckermannDegrees(float C, int32 Side)
	{
		return FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(C) / (1 - Side * .69f / 2.04f * FMath::Tan(C))));
	}

	float SteeringDegrees(float C, int32 Side, float HalfTrack, float AxleReference)
	{
		return FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(C) / (1 - Side * HalfTrack / FMath::Max(.1f, AxleReference) * FMath::Tan(C))));
	}

	int32 WindingBonus(EAshfallCraftQuality Grade) { return 10 + 5 * int32(Grade); }

	bool Finite(const FVector& V) { return IsFiniteF(V.X) && IsFiniteF(V.Y) && IsFiniteF(V.Z); }

	bool BoundsContain(const FVector& Centre, const FVector& Size, const FVector& P)
	{
		const FVector Min = Centre - Size * .5, Max = Centre + Size * .5;
		return P.X >= Min.X && P.X <= Max.X && P.Y >= Min.Y && P.Y <= Max.Y && P.Z >= Min.Z && P.Z <= Max.Z;
	}

	bool ValidSavedPose(const FAshfallVehicleState* S)
	{
		return S && S->Version == 1 && Finite(S->Position) && IsFiniteF(S->Yaw) && S->Position.X >= 60 && S->Position.X <= 100
			&& S->Position.Z >= 0 && S->Position.Z <= 65 && S->Position.Y >= -1 && S->Position.Y <= 3;
	}

	const FAshfallVehicleState* UniqueState(const TArray<FAshfallVehicleRecord>& Records, const FString& Id)
	{
		if (Id.TrimStartAndEnd().IsEmpty() || Id == TEXT("yard_mule")) return nullptr;
		const FAshfallVehicleState* Found = nullptr;
		int32 Count = 0;
		for (const FAshfallVehicleRecord& R : Records)
		{
			if (!R.Id.Equals(Id, ESearchCase::CaseSensitive)) continue;
			++Count;
			Found = R.State.GetPtrOrNull();
		}
		return Count == 1 ? Found : nullptr;
	}

	TArray<TSharedPtr<FJsonValue>> RecordsToJson(const TArray<FAshfallVehicleRecord>& Records)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FAshfallVehicleRecord& R : Records)
		{
			TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("id"), R.Id);
			if (R.State) O->SetObjectField(TEXT("state"), R.State->ToJson());
			Out.Add(MakeShared<FJsonValueObject>(O));
		}
		return Out;
	}

	TArray<FAshfallVehicleRecord> RecordsFromJson(const TArray<TSharedPtr<FJsonValue>>& Values)
	{
		TArray<FAshfallVehicleRecord> Out;
		for (const TSharedPtr<FJsonValue>& V : Values)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			if (!V.IsValid() || !V->TryGetObject(O) || !O || !O->IsValid()) continue;
			FAshfallVehicleRecord R;
			(*O)->TryGetStringField(TEXT("id"), R.Id);
			const TSharedPtr<FJsonObject>* S = nullptr;
			if ((*O)->TryGetObjectField(TEXT("state"), S) && S && S->IsValid()) R.State = FAshfallVehicleState::FromJson(*S);
			Out.Add(MoveTemp(R));
		}
		return Out;
	}

	const FString& SalvageObjective()
	{
		static const FString Text = TEXT("Strip a droid carcass at the machine depot beyond the West Gate. Bring back its Traction Stator Core.");
		return Text;
	}
}
