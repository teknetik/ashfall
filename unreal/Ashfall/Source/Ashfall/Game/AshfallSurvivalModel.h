// Food and water (C# Survival/SurvivalModel.cs, plus the engine-free rules of PlayerSurvival.Announce). Meters 0-100
// drain with play time, faster while running and outside the walls, and by hours slept. Plain C++.
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallGameTypes.h"

class FJsonObject;

enum class EAshfallSurvivalLevel : uint8 { Fine, Low, Empty };

/** C# SurvivalState (save field "survival"; `saved` marks a real record, older saves load at the start values). */
struct ASHFALL_API FAshfallSurvivalState
{
	float Food = 0.f;
	float Water = 0.f;
	bool bSaved = false;

	TSharedRef<FJsonObject> ToJson() const;
	static FAshfallSurvivalState FromJson(const TSharedPtr<FJsonObject>& Object);
};

class ASHFALL_API FAshfallSurvivalModel
{
public:
	static constexpr float Max = 100.f;

	explicit FAshfallSurvivalModel(const FAshfallSurvivalRules& InRules = FAshfallSurvivalRules());

	const FAshfallSurvivalRules Rules;
	float Food() const { return FoodValue; }
	float Water() const { return WaterValue; }
	TMulticastDelegate<void()> Changed;

	void Reset();
	EAshfallSurvivalLevel FoodLevel() const { return Level(FoodValue); }
	EAshfallSurvivalLevel WaterLevel() const { return Level(WaterValue); }
	/** Drain for seconds of play. */
	void Tick(float Seconds, bool bRunning, bool bOutside);
	/** The bunk: hours slept. */
	void Sleep(float Hours);
	/** Eat or drink; returns the points restored. */
	float Eat(float Amount);
	float Drink(float Amount);
	bool FoodFull() const { return FoodValue >= Max - .5f; }
	bool WaterFull() const { return WaterValue >= Max - .5f; }
	/** Passive health regeneration multiplier: 1, LowRegenScale when either is low, 0 when either is empty. */
	float RegenScale() const;
	/** Health lost per second now (both empty add up). */
	float HealthLossPerSecond() const;
	bool SprintBlocked() const;
	/** After going down: meters raised to at least DownedMinimum. */
	void Revive();
	FAshfallSurvivalState Capture() const;
	/** Null or unsaved state starts at the rules' start values. */
	void Restore(const FAshfallSurvivalState* State);
	/** "Hungry", "Thirsty", "Starving", "Parched" or "". */
	static FString Word(EAshfallSurvivalLevel InLevel, bool bWater);

	/**
	 * PlayerSurvival.Announce: one notice when a meter gets worse (Fine -> Low -> Empty); getting better is silent.
	 * Returns the notice text or empty. Settle() records the current levels without a notice (load, revive).
	 */
	FString Announce();
	void Settle();

private:
	EAshfallSurvivalLevel Level(float Value) const;
	void Set(float InFood, float InWater);

	float FoodValue = 0.f;
	float WaterValue = 0.f;
	EAshfallSurvivalLevel LastFood = EAshfallSurvivalLevel::Fine;
	EAshfallSurvivalLevel LastWater = EAshfallSurvivalLevel::Fine;
};
