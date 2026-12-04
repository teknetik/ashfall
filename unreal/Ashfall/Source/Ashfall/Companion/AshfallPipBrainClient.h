// C# PipBrainClient: Pip's optional live helper. It talks only to Carl's private loopback helper
// (endpoint fixed to http://127.0.0.1:18094, token from ~/.local/state/ward-programme/pip-companion-20261130/bridge.json).
// Off by default: enabled only when the game runs with -athen-pip-live, and never when the command line carries athen-qa.
// The port never launches the helper process, never logs the token and refuses answers over 4000 bytes.
#pragma once

#include "CoreMinimal.h"
#include "Companion/AshfallPipRules.h"
#include "Interfaces/IHttpRequest.h"

class ASHFALL_API FAshfallPipBrainClient
{
public:
	~FAshfallPipBrainClient() { Cancel(); }
	/** -athen-pip-live given and no athen-qa anywhere on the command line. */
	static bool Enabled(const TCHAR* CommandLine = nullptr);
	/** Reads the bridge file; false when missing, malformed, a different endpoint or an empty token. */
	static bool ReadLink(const FString& Path, FString& OutEndpoint, FString& OutToken);
	static FString BridgePath();
	/** The request body (C# PipBrainRequest JSON). */
	static FString RequestJson(const FString& Order, bool bRequestedHelp, const TArray<FAshfallPipObservation>& Choices);
	/** Parses an answer; null when over 4000 bytes or not an object. */
	static TOptional<FAshfallPipBrainAnswer> ParseAnswer(const FString& Body);

	/** POST /decide; Completed gets the answer or an unset optional (offline, refused, timed out). False when not started. */
	bool Decide(const FString& Order, bool bRequestedHelp, const TArray<FAshfallPipObservation>& Choices, TFunction<void(TOptional<FAshfallPipBrainAnswer>)> Completed);
	void Cancel();
	bool Busy() const { return Pending.IsValid(); }

private:
	TSharedPtr<IHttpRequest, ESPMode::ThreadSafe> Pending;
};
