// Bench lamp fade maths (Unity BenchLook: work lamp up, shop lamps to roomDim, screen glow to glowDim over fadeSeconds).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Look/AshfallBenchLook.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallBenchLookFade, "Ashfall.Look.BenchLampFade", AshfallTests::Flags)
bool FAshfallBenchLookFade::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("up a step"), FAshfallBenchLookMath::Step(0.f, 1.f, 0.3f, 0.6f), 0.5f, 1e-5f);
	TestEqual(TEXT("no overshoot"), FAshfallBenchLookMath::Step(0.9f, 1.f, 0.3f, 0.6f), 1.f, 1e-5f);
	TestEqual(TEXT("down a step"), FAshfallBenchLookMath::Step(1.f, 0.f, 0.15f, 0.6f), 0.75f, 1e-5f);
	TestEqual(TEXT("no fade jumps"), FAshfallBenchLookMath::Step(0.f, 1.f, 0.01f, 0.f), 1.f, 1e-5f);
	TestEqual(TEXT("room at rest"), FAshfallBenchLookMath::Dimmed(100.f, 0.85f, 0.f), 100.f, 1e-4f);
	TestEqual(TEXT("room in use"), FAshfallBenchLookMath::Dimmed(100.f, 0.85f, 1.f), 85.f, 1e-4f);
	TestEqual(TEXT("glow in use"), FAshfallBenchLookMath::Dimmed(100.f, 0.04f, 1.f), 4.f, 1e-4f);
	TestEqual(TEXT("fill midday"), FAshfallBenchLookMath::DayFillScale(13.f), 1.f, 1e-4f);
	TestEqual(TEXT("fill evening"), FAshfallBenchLookMath::DayFillScale(20.5f), 0.10f, 1e-4f);
	TestEqual(TEXT("fill night"), FAshfallBenchLookMath::DayFillScale(2.f), 0.10f, 1e-4f);
	TestEqual(TEXT("fill dawn midpoint"), FAshfallBenchLookMath::DayFillScale(6.25f), 0.55f, 1e-4f);
	return true;
}

#endif
