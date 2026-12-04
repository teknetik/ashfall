// The lamp maths of Unity CityLightCircuit.Refresh (strength from the clock, night-only switching, shadow threshold), without
// the per-viewer distance fade that the port drops.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "World/AshfallLightCircuit.h"

#include <limits>

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCircuitStrength, "Ashfall.LightCircuit.StrengthRunsFromDaytimeMinimumToFull", AshfallTests::Flags)
bool FAshfallCircuitStrength::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("day"), FAshfallLightCircuitMath::CircuitStrength(0.04f, 0.f), 0.04f, 1e-6f);
	TestEqual(TEXT("night"), FAshfallLightCircuitMath::CircuitStrength(0.04f, 1.f), 1.f, 1e-6f);
	TestEqual(TEXT("dusk"), FAshfallLightCircuitMath::CircuitStrength(0.04f, 0.5f), 0.52f, 1e-6f);
	TestEqual(TEXT("clamped above"), FAshfallLightCircuitMath::CircuitStrength(0.04f, 3.f), 1.f, 1e-6f);
	TestEqual(TEXT("clamped below"), FAshfallLightCircuitMath::CircuitStrength(0.04f, -1.f), 0.04f, 1e-6f);
	TestEqual(TEXT("NaN treated as full (Unity: no clock = 1)"), FAshfallLightCircuitMath::CircuitStrength(0.04f, std::numeric_limits<float>::quiet_NaN()), 1.f, 1e-6f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCircuitIntensity, "Ashfall.LightCircuit.LampIntensityScalesTheRecordedFullStrength", AshfallTests::Flags)
bool FAshfallCircuitIntensity::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("full"), FAshfallLightCircuitMath::LampIntensity(800.f, 1.f), 800.f, 1e-3f);
	TestEqual(TEXT("daytime"), FAshfallLightCircuitMath::LampIntensity(800.f, 0.04f), 32.f, 1e-3f);
	TestEqual(TEXT("never negative"), FAshfallLightCircuitMath::LampIntensity(-5.f, 1.f), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCircuitNightOnly, "Ashfall.LightCircuit.NightOnlyLampsSwitchOffBelowTheirThreshold", AshfallTests::Flags)
bool FAshfallCircuitNightOnly::RunTest(const FString& Parameters)
{
	const float Day = FAshfallLightCircuitMath::CircuitStrength(0.04f, 0.f);
	const float Night = FAshfallLightCircuitMath::CircuitStrength(0.04f, 1.f);
	TestTrue(TEXT("practical lamp stays lit by day"), FAshfallLightCircuitMath::IsLampVisible(true, 10.f, Day, false, 0.2f));
	TestFalse(TEXT("night-only lamp is off by day"), FAshfallLightCircuitMath::IsLampVisible(true, 10.f, Day, true, 0.2f));
	TestTrue(TEXT("night-only lamp is on at night"), FAshfallLightCircuitMath::IsLampVisible(true, 10.f, Night, true, 0.2f));
	TestTrue(TEXT("night-only lamp at the threshold"), FAshfallLightCircuitMath::IsLampVisible(true, 10.f, 0.2f, true, 0.2f));
	TestFalse(TEXT("authored hidden stays hidden"), FAshfallLightCircuitMath::IsLampVisible(false, 10.f, Night, false, 0.2f));
	TestFalse(TEXT("no light, no lamp"), FAshfallLightCircuitMath::IsLampVisible(true, 0.f, Night, false, 0.2f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallCircuitShadows, "Ashfall.LightCircuit.ShadowsDropWhileTheCircuitIsDim", AshfallTests::Flags)
bool FAshfallCircuitShadows::RunTest(const FString& Parameters)
{
	TestFalse(TEXT("4 % lamp casts no shadow"), FAshfallLightCircuitMath::CastsShadows(true, 0.04f, 0.25f));
	TestTrue(TEXT("full lamp keeps its shadow"), FAshfallLightCircuitMath::CastsShadows(true, 1.f, 0.25f));
	TestFalse(TEXT("unshadowed lamp never gains one"), FAshfallLightCircuitMath::CastsShadows(false, 1.f, 0.25f));
	return true;
}

#endif
