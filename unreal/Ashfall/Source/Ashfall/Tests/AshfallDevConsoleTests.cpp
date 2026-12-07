// Automation tests for developer console commands (credits, weather, cloud coverage, rain, wind strength),
// cloud/rain mapping math, and FAshfallWeatherConditions rain/cloud publish helpers.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/World.h"
#include "Game/AshfallDevConsoleCommands.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/FileManager.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Tests/AutomationCommon.h"
#include "TimerManager.h"
#include "UI/AshfallUiSubsystem.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"
#include "World/AshfallDayCycle.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDevConsoleParsingTest,
	"Ashfall.DevConsole.ParsingHandlesPercentagesAutosAndBounds",
	AshfallTests::Flags)
bool FAshfallDevConsoleParsingTest::RunTest(const FString&)
{
	float Unit = -1.f;
	TestTrue(TEXT("0.75 parses"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT("0.75"), Unit));
	TestEqual(TEXT("0.75 value"), Unit, 0.75f, 1e-4f);
	TestTrue(TEXT("75% parses"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT(" 75% "), Unit));
	TestEqual(TEXT("75% value"), Unit, 0.75f, 1e-4f);
	TestTrue(TEXT("150% clamps to 1"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT("150%"), Unit));
	TestEqual(TEXT("150% clamped"), Unit, 1.f, 1e-4f);
	TestFalse(TEXT("negative unit rejected"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT("-0.2"), Unit));
	TestFalse(TEXT("non-numeric rejected"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT("heavy"), Unit));
	TestFalse(TEXT("trailing garbage rejected"), FAshfallDevConsoleCommands::TryParseUnitScalar(TEXT("50abc"), Unit));

	float Flt = 0.f;
	TestTrue(TEXT("2.5 parses"), FAshfallDevConsoleCommands::TryParseFloat(TEXT("2.5"), Flt));
	TestEqual(TEXT("2.5 value"), Flt, 2.5f, 1e-4f);
	TestFalse(TEXT("empty float rejected"), FAshfallDevConsoleCommands::TryParseFloat(TEXT(""), Flt));
	TestFalse(TEXT("dot only rejected"), FAshfallDevConsoleCommands::TryParseFloat(TEXT("."), Flt));

	int32 IntVal = 0;
	TestTrue(TEXT("-250 parses"), FAshfallDevConsoleCommands::TryParseInt(TEXT("-250"), IntVal));
	TestEqual(TEXT("-250 value"), IntVal, -250);
	TestFalse(TEXT("float rejected by TryParseInt"), FAshfallDevConsoleCommands::TryParseInt(TEXT("12.5"), IntVal));

	TestTrue(TEXT("auto token"), FAshfallDevConsoleCommands::IsAutoToken(TEXT("AUTO")));
	TestTrue(TEXT("reset token"), FAshfallDevConsoleCommands::IsAutoToken(TEXT("reset")));
	TestTrue(TEXT("clear token"), FAshfallDevConsoleCommands::IsAutoToken(TEXT("Clear")));
	TestTrue(TEXT("default token"), FAshfallDevConsoleCommands::IsAutoToken(TEXT("default")));
	TestFalse(TEXT("number is not auto"), FAshfallDevConsoleCommands::IsAutoToken(TEXT("0.5")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDevConsoleCloudRainMappingTest,
	"Ashfall.DevConsole.EffectiveCloudAndRainMapping",
	AshfallTests::Flags)
bool FAshfallDevConsoleCloudRainMappingTest::RunTest(const FString&)
{
	float Cov = 0.f;
	float Storm = 0.f;

	// Auto calm: matches ComputeWeatherCloudParams.
	AAshfallDayCycle::ComputeEffectiveCloudParams(1.0f, 1.0f, -1.f, 0.f, Cov, Storm);
	TestEqual(TEXT("auto calm coverage"), Cov, 0.34f, 1e-4f);
	TestEqual(TEXT("auto calm storm"), Storm, 0.f, 1e-4f);

	// Auto peak front: matches ComputeWeatherCloudParams.
	AAshfallDayCycle::ComputeEffectiveCloudParams(0.45f, 2.0f, -1.f, 0.f, Cov, Storm);
	TestEqual(TEXT("auto peak coverage"), Cov, 0.86f, 1e-4f);
	TestEqual(TEXT("auto peak storm"), Storm, 1.f, 1e-4f);

	// Auto + heavy rain lifts cloud coverage and storminess.
	AAshfallDayCycle::ComputeEffectiveCloudParams(1.0f, 1.0f, -1.f, 1.0f, Cov, Storm);
	TestEqual(TEXT("auto + full rain coverage"), Cov, 0.92f, 1e-4f);
	TestTrue(TEXT("auto + full rain storm > 0.8"), Storm >= 0.84f);

	// Explicit 0% cloud coverage override zeroes both coverage and StormFront.
	AAshfallDayCycle::ComputeEffectiveCloudParams(0.45f, 2.0f, 0.f, 1.f, Cov, Storm);
	TestEqual(TEXT("0% cloud override"), Cov, 0.f, 1e-4f);
	TestEqual(TEXT("0% cloud override zeroes StormFront"), Storm, 0.f, 1e-4f);

	// Explicit 50% cloud coverage override.
	AAshfallDayCycle::ComputeEffectiveCloudParams(1.0f, 1.0f, 0.5f, 0.f, Cov, Storm);
	TestEqual(TEXT("50% cloud override"), Cov, 0.5f, 1e-4f);
	TestEqual(TEXT("50% cloud storm"), Storm, 0.f, 1e-4f);

	// Explicit 100% cloud coverage override.
	AAshfallDayCycle::ComputeEffectiveCloudParams(1.0f, 1.0f, 1.0f, 0.f, Cov, Storm);
	TestEqual(TEXT("100% cloud override"), Cov, 1.0f, 1e-4f);
	TestTrue(TEXT("100% cloud raises storm front"), Storm > 0.6f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDevConsoleConditionsPublishTest,
	"Ashfall.DevConsole.WeatherConditionsRainAndCloudPublish",
	AshfallTests::Flags)
bool FAshfallDevConsoleConditionsPublishTest::RunTest(const FString&)
{
	FAshfallWeatherConditions::Clear();
	TestEqual(TEXT("cleared rain is 0"), FAshfallWeatherConditions::RainStrength(), 0.f);
	TestFalse(TEXT("cleared cloud override inactive"), FAshfallWeatherConditions::HasCloudCoverageOverride());

	// 6-arg legacy Publish defaults rain=0, cloudOverride=-1.
	FAshfallWeatherConditions::Publish(EAshfallWeatherKind::Breezy, 1.f, FVector(5.f, 0.f, 0.f), 1.f, 1.f, 1.f);
	TestEqual(TEXT("6-arg rain defaults to 0"), FAshfallWeatherConditions::RainStrength(), 0.f);
	TestFalse(TEXT("6-arg cloud override inactive"), FAshfallWeatherConditions::HasCloudCoverageOverride());

	// 8-arg Publish clamps rain and cloud override.
	FAshfallWeatherConditions::Publish(EAshfallWeatherKind::Gusting, 0.9f, FVector(8.f, 0.f, 0.f), 2.f, 1.1f, 1.4f, 0.65f, 0.85f);
	TestEqual(TEXT("8-arg rain"), FAshfallWeatherConditions::RainStrength(), 0.65f, 1e-4f);
	TestTrue(TEXT("8-arg cloud override active"), FAshfallWeatherConditions::HasCloudCoverageOverride());
	TestEqual(TEXT("8-arg cloud override value"), FAshfallWeatherConditions::CloudCoverageOverride(), 0.85f, 1e-4f);

	FAshfallWeatherConditions::Clear();
	TestEqual(TEXT("re-cleared rain is 0"), FAshfallWeatherConditions::RainStrength(), 0.f);
	TestFalse(TEXT("re-cleared cloud override inactive"), FAshfallWeatherConditions::HasCloudCoverageOverride());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDevConsoleCommandsTest,
	"Ashfall.DevConsole.ConsoleCommandsAdjustCreditsAndWeather",
	AshfallTests::Flags)
bool FAshfallDevConsoleCommandsTest::RunTest(const FString&)
{
	const FString SaveDir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AshfallTests"), FGuid::NewGuid().ToString());
	IFileManager::Get().MakeDirectory(*SaveDir, true);

	FTestWorldWrapper Wrapper;
	if (!TestTrue(TEXT("CreateTestWorld"), Wrapper.CreateTestWorld(EWorldType::Game)))
	{
		IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
		return false;
	}
	UWorld* World = Wrapper.GetTestWorld();
	UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World);
	if (!TestNotNull(TEXT("SessionSubsystem"), Session))
	{
		IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
		return false;
	}
	Session->GetCore().SaveDirectory = SaveDir;
	if (!Session->GetCore().IsReady())
	{
		FString LoadErr;
		TestTrue(TEXT("LoadData"), Session->LoadData());
	}
	Session->GetCore().NewSession(42);
	if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
	{
		World->GetTimerManager().ClearAllTimersForObject(Ui);
	}
	if (!TestTrue(TEXT("BeginPlayInTestWorld"), Wrapper.BeginPlayInTestWorld()))
	{
		IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
		return false;
	}
	if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
	{
		World->GetTimerManager().ClearAllTimersForObject(Ui);
	}

	UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(World);
	if (!TestNotNull(TEXT("WeatherSubsystem"), Weather))
	{
		IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
		return false;
	}

	FString Msg;
	const int32 StartCredits = Session->GetCredits();
	TestTrue(TEXT("ashfall.credits query"), FAshfallDevConsoleCommands::ExecCredits(World, {}, Msg));
	TestTrue(TEXT("query mentions balance"), Msg.Contains(FString::FromInt(StartCredits)));

	TestTrue(TEXT("ashfall.credits +500"), FAshfallDevConsoleCommands::ExecCredits(World, { TEXT("500") }, Msg));
	TestEqual(TEXT("credits increased by 500"), Session->GetCredits(), StartCredits + 500);

	TestTrue(TEXT("ashfall.credits -100"), FAshfallDevConsoleCommands::ExecCredits(World, { TEXT("-100") }, Msg));
	TestEqual(TEXT("credits decreased by 100"), Session->GetCredits(), StartCredits + 400);

	TestTrue(TEXT("ashfall.credits.set 2500"), FAshfallDevConsoleCommands::ExecCreditsSet(World, { TEXT("2500") }, Msg));
	TestEqual(TEXT("credits set to 2500"), Session->GetCredits(), 2500);

	TestTrue(TEXT("ashfall.credits set 750"), FAshfallDevConsoleCommands::ExecCredits(World, { TEXT("set"), TEXT("750") }, Msg));
	TestEqual(TEXT("credits set to 750"), Session->GetCredits(), 750);

	TestFalse(TEXT("ashfall.credits invalid arg"), FAshfallDevConsoleCommands::ExecCredits(World, { TEXT("abc") }, Msg));
	TestEqual(TEXT("credits unchanged after invalid arg"), Session->GetCredits(), 750);

	// Weather state
	TestTrue(TEXT("ashfall.weather Peak"), FAshfallDevConsoleCommands::ExecWeather(World, { TEXT("Peak") }, Msg));
	TestTrue(TEXT("weather is FrontPeak"), Weather->GetState() == EAshfallWeatherKind::FrontPeak);
	TestTrue(TEXT("weather is held"), Weather->IsHeld());

	TestTrue(TEXT("ashfall.weather auto"), FAshfallDevConsoleCommands::ExecWeather(World, { TEXT("auto") }, Msg));
	TestFalse(TEXT("weather schedule resumed"), Weather->IsHeld());

	TestFalse(TEXT("ashfall.weather invalid"), FAshfallDevConsoleCommands::ExecWeather(World, { TEXT("blizzard") }, Msg));

	// Cloud coverage
	TestTrue(TEXT("ashfall.clouds 85%"), FAshfallDevConsoleCommands::ExecClouds(World, { TEXT("85%") }, Msg));
	TestTrue(TEXT("cloud override active"), Weather->HasCloudCoverageOverride());
	TestEqual(TEXT("cloud override 0.85"), Weather->GetCloudCoverageOverride(), 0.85f, 1e-4f);
	TestEqual(TEXT("published cloud override"), FAshfallWeatherConditions::CloudCoverageOverride(), 0.85f, 1e-4f);

	TestTrue(TEXT("ashfall.clouds auto"), FAshfallDevConsoleCommands::ExecClouds(World, { TEXT("auto") }, Msg));
	TestFalse(TEXT("cloud override cleared"), Weather->HasCloudCoverageOverride());

	TestFalse(TEXT("ashfall.clouds invalid"), FAshfallDevConsoleCommands::ExecClouds(World, { TEXT("-5") }, Msg));

	// Rain strength
	TestTrue(TEXT("ashfall.rain 0.6"), FAshfallDevConsoleCommands::ExecRain(World, { TEXT("0.6") }, Msg));
	TestEqual(TEXT("rain strength 0.6"), Weather->GetRainStrength(), 0.6f, 1e-4f);
	TestEqual(TEXT("published rain strength 0.6"), FAshfallWeatherConditions::RainStrength(), 0.6f, 1e-4f);

	TestTrue(TEXT("ashfall.rain off"), FAshfallDevConsoleCommands::ExecRain(World, { TEXT("off") }, Msg));
	TestEqual(TEXT("rain strength 0"), Weather->GetRainStrength(), 0.f, 1e-4f);

	TestFalse(TEXT("ashfall.rain invalid"), FAshfallDevConsoleCommands::ExecRain(World, { TEXT("monsoon") }, Msg));

	// Wind strength
	TestTrue(TEXT("ashfall.wind 2.75"), FAshfallDevConsoleCommands::ExecWind(World, { TEXT("2.75") }, Msg));
	TestTrue(TEXT("wind override active"), Weather->HasWindStrengthOverride());
	TestEqual(TEXT("wind override 2.75"), Weather->GetEffectiveWindStrength(), 2.75f, 1e-4f);
	TestEqual(TEXT("published wind strength 2.75"), FAshfallWeatherConditions::WindStrength(), 2.75f, 1e-4f);

	TestTrue(TEXT("ashfall.wind reset"), FAshfallDevConsoleCommands::ExecWind(World, { TEXT("reset") }, Msg));
	TestFalse(TEXT("wind override cleared"), Weather->HasWindStrengthOverride());

	TestFalse(TEXT("ashfall.wind out of range"), FAshfallDevConsoleCommands::ExecWind(World, { TEXT("9.0") }, Msg));

	// Reset clears everything cleanly
	TestTrue(TEXT("ashfall.weather reset"), FAshfallDevConsoleCommands::ExecWeather(World, { TEXT("reset") }, Msg));
	TestTrue(TEXT("weather reset to calm"), Weather->GetState() == EAshfallWeatherKind::Calm);
	TestFalse(TEXT("not held after reset"), Weather->HasAnyDevOverride());

	IFileManager::Get().DeleteDirectory(*SaveDir, false, true);
	return true;
}

#endif
