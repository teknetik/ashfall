#include "Game/AshfallDevConsoleCommands.h"

#include "Ashfall.h"
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/IConsoleManager.h"
#include "Misc/OutputDevice.h"
#include "Weather/AshfallWeatherModel.h"
#include "Weather/AshfallWeatherSubsystem.h"

namespace AshfallDevConsoleLocal
{
	bool IsValidIntString(const FString& S)
	{
		if (S.IsEmpty())
		{
			return false;
		}
		int32 Start = 0;
		if (S[0] == '+' || S[0] == '-')
		{
			if (S.Len() == 1)
			{
				return false;
			}
			Start = 1;
		}
		for (int32 I = Start; I < S.Len(); ++I)
		{
			if (!FChar::IsDigit(S[I]))
			{
				return false;
			}
		}
		return true;
	}

	bool IsValidFloatString(const FString& S)
	{
		if (S.IsEmpty())
		{
			return false;
		}
		int32 Start = 0;
		if (S[0] == '+' || S[0] == '-')
		{
			if (S.Len() == 1)
			{
				return false;
			}
			Start = 1;
		}
		bool bSeenDigit = false;
		bool bSeenDot = false;
		for (int32 I = Start; I < S.Len(); ++I)
		{
			const TCHAR C = S[I];
			if (FChar::IsDigit(C))
			{
				bSeenDigit = true;
			}
			else if (C == '.' && !bSeenDot)
			{
				bSeenDot = true;
			}
			else
			{
				return false;
			}
		}
		return bSeenDigit;
	}

	void LogResult(FOutputDevice& Ar, const TCHAR* CmdName, const FString& Message)
	{
		Ar.Logf(TEXT("%s"), *Message);
		UE_LOG(LogAshfall, Log, TEXT("[%s] %s"), CmdName, *Message);
	}

	UAshfallSessionSubsystem* ResolveSession(UWorld* World, FString& OutMessage)
	{
		UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(World);
		if (!Session)
		{
			OutMessage = TEXT("No active session subsystem (start or load a game first).");
			return nullptr;
		}
		if (!Session->GetCore().IsReady())
		{
			OutMessage = TEXT("Session data is not ready yet.");
			return nullptr;
		}
		return Session;
	}

	UAshfallWeatherSubsystem* ResolveWeather(UWorld* World, FString& OutMessage)
	{
		UAshfallWeatherSubsystem* Weather = UAshfallWeatherSubsystem::Get(World);
		if (!Weather)
		{
			OutMessage = TEXT("No active weather subsystem in this world.");
			return nullptr;
		}
		return Weather;
	}
}

bool FAshfallDevConsoleCommands::TryParseFloat(const FString& Token, float& OutValue)
{
	const FString Trimmed = Token.TrimStartAndEnd();
	if (!AshfallDevConsoleLocal::IsValidFloatString(Trimmed))
	{
		return false;
	}
	const double Parsed = FCString::Atod(*Trimmed);
	if (!FMath::IsFinite(Parsed))
	{
		return false;
	}
	OutValue = static_cast<float>(Parsed);
	return true;
}

bool FAshfallDevConsoleCommands::TryParseInt(const FString& Token, int32& OutValue)
{
	const FString Trimmed = Token.TrimStartAndEnd();
	if (!AshfallDevConsoleLocal::IsValidIntString(Trimmed))
	{
		return false;
	}
	const int64 Parsed = FCString::Atoi64(*Trimmed);
	if (Parsed < MIN_int32 || Parsed > MAX_int32)
	{
		return false;
	}
	OutValue = static_cast<int32>(Parsed);
	return true;
}

bool FAshfallDevConsoleCommands::TryParseUnitScalar(const FString& Token, float& OutValue01)
{
	FString Trimmed = Token.TrimStartAndEnd();
	bool bPercent = false;
	if (Trimmed.EndsWith(TEXT("%")))
	{
		bPercent = true;
		Trimmed.LeftChopInline(1);
		Trimmed.TrimEndInline();
	}
	float Raw = 0.f;
	if (!TryParseFloat(Trimmed, Raw) || Raw < 0.f)
	{
		return false;
	}
	if (bPercent)
	{
		Raw *= 0.01f;
	}
	OutValue01 = FMath::Clamp(Raw, 0.f, 1.f);
	return true;
}

bool FAshfallDevConsoleCommands::IsAutoToken(const FString& Token)
{
	const FString Trimmed = Token.TrimStartAndEnd();
	return Trimmed.Equals(TEXT("auto"), ESearchCase::IgnoreCase)
		|| Trimmed.Equals(TEXT("reset"), ESearchCase::IgnoreCase)
		|| Trimmed.Equals(TEXT("clear"), ESearchCase::IgnoreCase)
		|| Trimmed.Equals(TEXT("default"), ESearchCase::IgnoreCase);
}

bool FAshfallDevConsoleCommands::ExecCredits(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallSessionSubsystem* Session = AshfallDevConsoleLocal::ResolveSession(World, OutMessage);
	if (!Session)
	{
		return false;
	}
	if (Args.Num() == 0)
	{
		OutMessage = FString::Printf(TEXT("Hero credits: %d cr."), Session->GetCredits());
		return true;
	}
	if (Args[0].Equals(TEXT("set"), ESearchCase::IgnoreCase))
	{
		if (Args.Num() < 2)
		{
			OutMessage = TEXT("Usage: ashfall.credits set <amount>");
			return false;
		}
		int32 Target = 0;
		if (!TryParseInt(Args[1], Target))
		{
			OutMessage = TEXT("Invalid amount. Expected integer in [0, 1000000].");
			return false;
		}
		return Session->DevSetCredits(Target, OutMessage, true);
	}
	int32 Delta = 0;
	if (!TryParseInt(Args[0], Delta))
	{
		OutMessage = TEXT("Usage: ashfall.credits [<delta> | set <amount>]");
		return false;
	}
	if (!Session->DevGrantCredits(Delta, OutMessage, true))
	{
		return false;
	}
	OutMessage = FString::Printf(TEXT("%s (balance: %d cr.)"), *OutMessage, Session->GetCredits());
	return true;
}

bool FAshfallDevConsoleCommands::ExecCreditsSet(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallSessionSubsystem* Session = AshfallDevConsoleLocal::ResolveSession(World, OutMessage);
	if (!Session)
	{
		return false;
	}
	if (Args.Num() < 1)
	{
		OutMessage = TEXT("Usage: ashfall.credits.set <amount>");
		return false;
	}
	int32 Target = 0;
	if (!TryParseInt(Args[0], Target))
	{
		OutMessage = TEXT("Invalid amount. Expected integer in [0, 1000000].");
		return false;
	}
	return Session->DevSetCredits(Target, OutMessage, true);
}

bool FAshfallDevConsoleCommands::ExecWeather(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallWeatherSubsystem* Weather = AshfallDevConsoleLocal::ResolveWeather(World, OutMessage);
	if (!Weather)
	{
		return false;
	}
	if (Args.Num() == 0)
	{
		const FString Mode = Weather->IsHeld() ? TEXT("held") : (Weather->IsForcedRun() ? TEXT("forced") : TEXT("auto"));
		OutMessage = FString::Printf(
			TEXT("Weather: %s (%s) | Clouds: %d%%%s | Rain: %d%% | Wind: %.2fx%s"),
			*FAshfallWeatherRules::Name(Weather->GetState()),
			*Mode,
			FMath::RoundToInt(Weather->GetEffectiveCloudCoverage() * 100.f),
			Weather->HasCloudCoverageOverride() ? TEXT(" override") : TEXT(" auto"),
			FMath::RoundToInt(Weather->GetRainStrength() * 100.f),
			Weather->GetEffectiveWindStrength(),
			Weather->HasWindStrengthOverride() ? TEXT(" override") : TEXT(" auto"));
		return true;
	}
	const FString Arg0 = Args[0].TrimStartAndEnd();
	if (Arg0.Equals(TEXT("auto"), ESearchCase::IgnoreCase) || Arg0.Equals(TEXT("schedule"), ESearchCase::IgnoreCase))
	{
		Weather->ResumeSchedule();
		Weather->ApplyNow();
		OutMessage = FString::Printf(TEXT("Weather schedule resumed (current: %s)."), *FAshfallWeatherRules::Name(Weather->GetState()));
		return true;
	}
	if (Arg0.Equals(TEXT("reset"), ESearchCase::IgnoreCase))
	{
		Weather->ResetToCalm(true);
		Weather->ApplyNow();
		OutMessage = TEXT("Weather reset to calm automatic schedule (overrides cleared).");
		return true;
	}
	bool bSnap = true;
	if (Args.Num() >= 2)
	{
		const FString Arg1 = Args[1].TrimStartAndEnd();
		if (Arg1.Equals(TEXT("smooth"), ESearchCase::IgnoreCase) || Arg1.Equals(TEXT("ease"), ESearchCase::IgnoreCase))
		{
			bSnap = false;
		}
		else if (Arg1.Equals(TEXT("instant"), ESearchCase::IgnoreCase) || Arg1.Equals(TEXT("snap"), ESearchCase::IgnoreCase))
		{
			bSnap = true;
		}
		else
		{
			OutMessage = TEXT("Usage: ashfall.weather <calm|breezy|gusting|buildup|peak|clearing|front|auto|reset> [instant|smooth]");
			return false;
		}
	}
	const FString Lower = Arg0.ToLower();
	FString Err;
	if (!Weather->DevSet(Lower, bSnap, Err))
	{
		OutMessage = Err;
		return false;
	}
	Weather->ApplyNow();
	OutMessage = FString::Printf(
		TEXT("Weather set to %s (%s)."),
		*FAshfallWeatherRules::Name(Weather->GetState()),
		bSnap ? TEXT("instant") : TEXT("smooth"));
	return true;
}

bool FAshfallDevConsoleCommands::ExecClouds(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallWeatherSubsystem* Weather = AshfallDevConsoleLocal::ResolveWeather(World, OutMessage);
	if (!Weather)
	{
		return false;
	}
	if (Args.Num() == 0)
	{
		OutMessage = FString::Printf(
			TEXT("Cloud coverage: %d%% (%s)."),
			FMath::RoundToInt(Weather->GetEffectiveCloudCoverage() * 100.f),
			Weather->HasCloudCoverageOverride() ? TEXT("override") : TEXT("auto"));
		return true;
	}
	if (IsAutoToken(Args[0]))
	{
		Weather->ClearCloudCoverageOverride();
		Weather->ApplyNow();
		OutMessage = FString::Printf(
			TEXT("Cloud coverage returned to auto (%d%%)."),
			FMath::RoundToInt(Weather->GetEffectiveCloudCoverage() * 100.f));
		return true;
	}
	float Val = 0.f;
	if (!TryParseUnitScalar(Args[0], Val))
	{
		OutMessage = TEXT("Usage: ashfall.clouds <0..1 | 0%..100% | auto>");
		return false;
	}
	Weather->SetCloudCoverageOverride(Val);
	Weather->ApplyNow();
	OutMessage = FString::Printf(TEXT("Cloud coverage set to %d%%."), FMath::RoundToInt(Val * 100.f));
	return true;
}

bool FAshfallDevConsoleCommands::ExecRain(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallWeatherSubsystem* Weather = AshfallDevConsoleLocal::ResolveWeather(World, OutMessage);
	if (!Weather)
	{
		return false;
	}
	if (Args.Num() == 0)
	{
		OutMessage = FString::Printf(TEXT("Rain strength: %d%%."), FMath::RoundToInt(Weather->GetRainStrength() * 100.f));
		return true;
	}
	const FString Arg0 = Args[0].TrimStartAndEnd();
	if (Arg0.Equals(TEXT("off"), ESearchCase::IgnoreCase)
		|| Arg0.Equals(TEXT("none"), ESearchCase::IgnoreCase)
		|| IsAutoToken(Arg0))
	{
		Weather->SetRainStrength(0.f);
		Weather->ApplyNow();
		OutMessage = TEXT("Rain turned off (0%).");
		return true;
	}
	float Val = 0.f;
	if (!TryParseUnitScalar(Arg0, Val))
	{
		OutMessage = TEXT("Usage: ashfall.rain <0..1 | 0%..100% | off>");
		return false;
	}
	Weather->SetRainStrength(Val);
	Weather->ApplyNow();
	OutMessage = FString::Printf(TEXT("Rain strength set to %d%%."), FMath::RoundToInt(Val * 100.f));
	return true;
}

bool FAshfallDevConsoleCommands::ExecWind(UWorld* World, const TArray<FString>& Args, FString& OutMessage)
{
	UAshfallWeatherSubsystem* Weather = AshfallDevConsoleLocal::ResolveWeather(World, OutMessage);
	if (!Weather)
	{
		return false;
	}
	if (Args.Num() == 0)
	{
		OutMessage = FString::Printf(
			TEXT("Wind strength: %.2fx (%s)."),
			Weather->GetEffectiveWindStrength(),
			Weather->HasWindStrengthOverride() ? TEXT("override") : TEXT("auto"));
		return true;
	}
	if (IsAutoToken(Args[0]))
	{
		Weather->ClearWindStrengthOverride();
		Weather->ApplyNow();
		OutMessage = FString::Printf(TEXT("Wind strength returned to auto (%.2fx)."), Weather->GetEffectiveWindStrength());
		return true;
	}
	float Val = 0.f;
	if (!TryParseFloat(Args[0], Val) || Val < 0.f || Val > 5.f)
	{
		OutMessage = TEXT("Usage: ashfall.wind <0..5 | auto>");
		return false;
	}
	Weather->SetWindStrengthOverride(Val);
	Weather->ApplyNow();
	OutMessage = FString::Printf(TEXT("Wind strength set to %.2fx."), Val);
	return true;
}

namespace
{
	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdCredits(
		TEXT("ashfall.credits"),
		TEXT("Show, add/remove, or set hero credits. Usage: ashfall.credits [<delta> | set <amount>]"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecCredits(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.credits"), Msg);
		}));

	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdCreditsSet(
		TEXT("ashfall.credits.set"),
		TEXT("Set hero credits to an exact amount (0..1000000). Usage: ashfall.credits.set <amount>"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecCreditsSet(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.credits.set"), Msg);
		}));

	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdWeather(
		TEXT("ashfall.weather"),
		TEXT("Query or set weather state. Usage: ashfall.weather [calm|breezy|gusting|buildup|peak|clearing|front|auto|reset] [instant|smooth]"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecWeather(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.weather"), Msg);
		}));

	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdClouds(
		TEXT("ashfall.clouds"),
		TEXT("Query or override cloud coverage. Usage: ashfall.clouds [0..1 | 0%..100% | auto]"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecClouds(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.clouds"), Msg);
		}));

	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdRain(
		TEXT("ashfall.rain"),
		TEXT("Query or set rain strength. Usage: ashfall.rain [0..1 | 0%..100% | off]"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecRain(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.rain"), Msg);
		}));

	FAutoConsoleCommandWithWorldArgsAndOutputDevice GAshfallCmdWind(
		TEXT("ashfall.wind"),
		TEXT("Query or override wind strength multiplier. Usage: ashfall.wind [0..5 | auto]"),
		FConsoleCommandWithWorldArgsAndOutputDeviceDelegate::CreateStatic([](const TArray<FString>& Args, UWorld* World, FOutputDevice& Ar)
		{
			FString Msg;
			FAshfallDevConsoleCommands::ExecWind(World, Args, Msg);
			AshfallDevConsoleLocal::LogResult(Ar, TEXT("ashfall.wind"), Msg);
		}));
}
