#pragma once

#include "CoreMinimal.h"

/** Reads Unity-style switches from the command line. Accepts "--name value", "-name value", "--name=value" and "-name=value". */
struct ASHFALL_API FAshfallCommandLine
{
	/** True when the switch is present (with or without a value). */
	static bool HasSwitch(const TCHAR* Name);

	/** The switch's value; false when absent or when no value follows it. */
	static bool GetValue(const TCHAR* Name, FString& OutValue);
};
