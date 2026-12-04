#include "Game/AshfallSurvivalModel.h"

#include "Dom/JsonObject.h"
#include "Game/AshfallJson.h"

TSharedRef<FJsonObject> FAshfallSurvivalState::ToJson() const
{
	TSharedRef<FJsonObject> Object = MakeShared<FJsonObject>();
	Object->SetNumberField(TEXT("food"), Food);
	Object->SetNumberField(TEXT("water"), Water);
	Object->SetBoolField(TEXT("saved"), bSaved);
	return Object;
}

FAshfallSurvivalState FAshfallSurvivalState::FromJson(const TSharedPtr<FJsonObject>& Object)
{
	FAshfallSurvivalState State;
	if (!Object.IsValid()) return State;
	State.Food = float(AshfallJson::GetNumber(Object, TEXT("food")));
	State.Water = float(AshfallJson::GetNumber(Object, TEXT("water")));
	State.bSaved = AshfallJson::GetBool(Object, TEXT("saved"));
	return State;
}

FAshfallSurvivalModel::FAshfallSurvivalModel(const FAshfallSurvivalRules& InRules) : Rules(InRules)
{
	Reset();
	Settle();
}

void FAshfallSurvivalModel::Reset()
{
	FoodValue = FMath::Clamp(Rules.StartFood, 0.f, Max);
	WaterValue = FMath::Clamp(Rules.StartWater, 0.f, Max);
	Changed.Broadcast();
}

EAshfallSurvivalLevel FAshfallSurvivalModel::Level(float Value) const
{
	return Value <= 0.f ? EAshfallSurvivalLevel::Empty : Value <= Rules.LowThreshold ? EAshfallSurvivalLevel::Low : EAshfallSurvivalLevel::Fine;
}

void FAshfallSurvivalModel::Tick(float Seconds, bool bRunning, bool bOutside)
{
	if (!Rules.bEnabled || !(Seconds > 0.f)) return;
	const float Minutes = Seconds / 60.f;
	const float FoodLoss = Max / Rules.FoodMinutesToEmpty * Minutes * (bRunning ? Rules.RunFoodScale : 1.f);
	const float WaterLoss = Max / Rules.WaterMinutesToEmpty * Minutes * (bRunning ? Rules.RunWaterScale : 1.f) * (bOutside ? Rules.OutsideWaterScale : 1.f);
	Set(FoodValue - FoodLoss, WaterValue - WaterLoss);
}

void FAshfallSurvivalModel::Sleep(float Hours)
{
	if (Rules.bEnabled && Hours > 0.f) Set(FoodValue - Hours * Rules.FoodPerSleptHour, WaterValue - Hours * Rules.WaterPerSleptHour);
}

float FAshfallSurvivalModel::Eat(float Amount)
{
	const float Before = FoodValue;
	Set(FoodValue + FMath::Max(0.f, Amount), WaterValue);
	return FoodValue - Before;
}

float FAshfallSurvivalModel::Drink(float Amount)
{
	const float Before = WaterValue;
	Set(FoodValue, WaterValue + FMath::Max(0.f, Amount));
	return WaterValue - Before;
}

float FAshfallSurvivalModel::RegenScale() const
{
	if (!Rules.bEnabled) return 1.f;
	if (FoodLevel() == EAshfallSurvivalLevel::Empty || WaterLevel() == EAshfallSurvivalLevel::Empty) return 0.f;
	if (FoodLevel() == EAshfallSurvivalLevel::Low || WaterLevel() == EAshfallSurvivalLevel::Low) return Rules.LowRegenScale;
	return 1.f;
}

float FAshfallSurvivalModel::HealthLossPerSecond() const
{
	if (!Rules.bEnabled) return 0.f;
	return (FoodLevel() == EAshfallSurvivalLevel::Empty ? Rules.StarvingHealthPerSecond : 0.f)
		+ (WaterLevel() == EAshfallSurvivalLevel::Empty ? Rules.DehydratedHealthPerSecond : 0.f);
}

bool FAshfallSurvivalModel::SprintBlocked() const
{
	return Rules.bEnabled && Rules.bDehydrationStopsSprint && WaterLevel() == EAshfallSurvivalLevel::Empty;
}

void FAshfallSurvivalModel::Revive()
{
	Set(FMath::Max(FoodValue, Rules.DownedMinimum), FMath::Max(WaterValue, Rules.DownedMinimum));
	Settle();
}

FAshfallSurvivalState FAshfallSurvivalModel::Capture() const
{
	FAshfallSurvivalState State;
	State.Food = FoodValue;
	State.Water = WaterValue;
	State.bSaved = true;
	return State;
}

void FAshfallSurvivalModel::Restore(const FAshfallSurvivalState* State)
{
	if (!State || !State->bSaved)
	{
		Reset();
	}
	else
	{
		auto Finite = [](float V, float Fallback) { return FMath::IsFinite(V) ? V : Fallback; };
		Set(Finite(State->Food, Rules.StartFood), Finite(State->Water, Rules.StartWater));
	}
	Settle();
}

FString FAshfallSurvivalModel::Word(EAshfallSurvivalLevel InLevel, bool bWater)
{
	if (InLevel == EAshfallSurvivalLevel::Empty) return bWater ? TEXT("Parched") : TEXT("Starving");
	if (InLevel == EAshfallSurvivalLevel::Low) return bWater ? TEXT("Thirsty") : TEXT("Hungry");
	return FString();
}

void FAshfallSurvivalModel::Settle()
{
	LastFood = FoodLevel();
	LastWater = WaterLevel();
}

FString FAshfallSurvivalModel::Announce()
{
	if (!Rules.bEnabled) return FString();
	const EAshfallSurvivalLevel F = FoodLevel();
	const EAshfallSurvivalLevel W = WaterLevel();
	FString Text;
	if (W > LastWater)
	{
		Text = W == EAshfallSurvivalLevel::Empty
			? TEXT("You're parched. No sprinting, and you're getting weaker. Drink something: water flasks from Nadje at the caravan market by the West Gate, or Mira at Basic General.")
			: TEXT("You're thirsty. Drink from your hotbar. Nadje at the caravan market by the West Gate sells water, and Mira at Basic General has flasks.");
	}
	else if (F > LastFood)
	{
		Text = F == EAshfallSurvivalLevel::Empty
			? TEXT("You're starving and getting weaker. Eat something: Nadje at the caravan market by the West Gate sells food.")
			: TEXT("You're hungry. Eat from your hotbar. Nadje at the caravan market by the West Gate sells bread, dates and trail rations.");
	}
	LastFood = F;
	LastWater = W;
	return Text;
}

void FAshfallSurvivalModel::Set(float InFood, float InWater)
{
	InFood = FMath::Clamp(InFood, 0.f, Max);
	InWater = FMath::Clamp(InWater, 0.f, Max);
	if (InFood == FoodValue && InWater == WaterValue) return;
	FoodValue = InFood;
	WaterValue = InWater;
	Changed.Broadcast();
}
