// Developer console commands (F10 raw UE console) for hero credits and weather/clouds/rain/wind overrides.
#pragma once

#include "CoreMinimal.h"

class UWorld;

struct ASHFALL_API FAshfallDevConsoleCommands
{
	/** Parses a scalar in [0, 1] from "0.75" or "75%". Rejects non-numeric, NaN/Inf, or negative values. */
	static bool TryParseUnitScalar(const FString& Token, float& OutValue01);
	/** Strictly parses a finite float from Token. */
	static bool TryParseFloat(const FString& Token, float& OutValue);
	/** Strictly parses a 32-bit signed integer from Token. */
	static bool TryParseInt(const FString& Token, int32& OutValue);
	/** True for "auto", "reset", "clear", or "default" (case-insensitive). */
	static bool IsAutoToken(const FString& Token);

	static bool ExecCredits(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecCreditsSet(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecWeather(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecClouds(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecRain(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecWind(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecGod(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecGhost(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecWalk(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
	static bool ExecUnstuck(UWorld* World, const TArray<FString>& Args, FString& OutMessage);
};
