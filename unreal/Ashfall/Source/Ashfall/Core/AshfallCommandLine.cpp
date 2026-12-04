#include "Core/AshfallCommandLine.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	void Tokenize(TArray<FString>& OutTokens)
	{
		const TCHAR* Stream = FCommandLine::Get();
		FString Token;
		while (FParse::Token(Stream, Token, false))
		{
			OutTokens.Add(Token);
		}
	}

	/** Strips one or two leading dashes; returns false when the token is not a switch. */
	bool SwitchName(const FString& Token, FString& OutName)
	{
		if (Token.StartsWith(TEXT("--")))
		{
			OutName = Token.Mid(2);
			return true;
		}
		if (Token.StartsWith(TEXT("-")))
		{
			OutName = Token.Mid(1);
			return true;
		}
		return false;
	}
}

bool FAshfallCommandLine::HasSwitch(const TCHAR* Name)
{
	FString Unused;
	TArray<FString> Tokens;
	Tokenize(Tokens);
	for (const FString& Token : Tokens)
	{
		FString Switch;
		if (!SwitchName(Token, Switch))
		{
			continue;
		}
		FString Key;
		if (!Switch.Split(TEXT("="), &Key, &Unused))
		{
			Key = Switch;
		}
		if (Key.Equals(Name, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool FAshfallCommandLine::GetValue(const TCHAR* Name, FString& OutValue)
{
	TArray<FString> Tokens;
	Tokenize(Tokens);
	for (int32 Index = 0; Index < Tokens.Num(); ++Index)
	{
		FString Switch;
		if (!SwitchName(Tokens[Index], Switch))
		{
			continue;
		}
		FString Key, Value;
		if (Switch.Split(TEXT("="), &Key, &Value))
		{
			if (Key.Equals(Name, ESearchCase::IgnoreCase))
			{
				OutValue = Value.TrimQuotes();
				return !OutValue.IsEmpty();
			}
			continue;
		}
		if (Switch.Equals(Name, ESearchCase::IgnoreCase))
		{
			if (Index + 1 < Tokens.Num() && !Tokens[Index + 1].StartsWith(TEXT("-")))
			{
				OutValue = Tokens[Index + 1].TrimQuotes();
				return !OutValue.IsEmpty();
			}
			return false;
		}
	}
	return false;
}
