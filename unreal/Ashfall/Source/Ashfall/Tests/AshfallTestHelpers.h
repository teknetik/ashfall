// Shared bits for the Ashfall.* automation tests. Fixtures are hand-made subsets of the Unity assets (see Fixtures/).
#pragma once

// CoreMinimal first: it defines WITH_DEV_AUTOMATION_TESTS (Misc/Build.h).
#include "CoreMinimal.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Game/AshfallGameTypes.h"
#include "Misc/AutomationTest.h"
#include "Misc/Paths.h"

namespace AshfallTests
{
	/** Logic tests: no world, no GPU; any application context. */
	inline constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	inline FString FixtureDir()
	{
		return FPaths::Combine(FPaths::ProjectDir(), TEXT("Source/Ashfall/Tests/Fixtures"));
	}

	inline FString Fixture(const TCHAR* File)
	{
		return FPaths::Combine(FixtureDir(), File);
	}

	/** The full runtime data the game reads (Content/Ashfall/Data/Json, copied from port/data by the importer). */
	inline FString PortData(const TCHAR* File)
	{
		return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Ashfall/Data/Json"), File);
	}

	inline FAshfallItemSpec Item(const TCHAR* Id, const TCHAR* Name, int32 Buy, int32 Sell, int32 Starting = 0, int32 MaxStack = 0)
	{
		FAshfallItemSpec Spec;
		Spec.Id = FName(Id);
		Spec.Name = Name;
		Spec.BuyPrice = Buy;
		Spec.SellPrice = Sell;
		Spec.StartingQuantity = Starting;
		Spec.MaxStack = MaxStack;
		return Spec;
	}
}

#endif
