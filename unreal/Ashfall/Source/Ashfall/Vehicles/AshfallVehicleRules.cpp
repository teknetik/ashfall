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
