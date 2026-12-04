#include "Companion/AshfallPipBrainClient.h"

#include "Dom/JsonObject.h"
#include "HAL/PlatformMisc.h"
#include "HttpModule.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	const TCHAR* Endpoint = TEXT("http://127.0.0.1:18094");
	constexpr int32 MaxAnswerBytes = 4000;
}

bool FAshfallPipBrainClient::Enabled(const TCHAR* CommandLine)
{
	const FString Line = CommandLine ? CommandLine : FCommandLine::Get();
	if (Line.Contains(TEXT("athen-qa"))) return false;
	return FParse::Param(*Line, TEXT("athen-pip-live"));
}

FString FAshfallPipBrainClient::BridgePath()
{
	return FPaths::Combine(FPlatformMisc::GetEnvironmentVariable(TEXT("HOME")), TEXT(".local/state/ward-programme/pip-companion-20261130/bridge.json"));
}

bool FAshfallPipBrainClient::ReadLink(const FString& Path, FString& OutEndpoint, FString& OutToken)
{
	OutEndpoint.Reset();
	OutToken.Reset();
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path)) return false;
	TSharedPtr<FJsonObject> O;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid()) return false;
	FString E, T;
	if (!O->TryGetStringField(TEXT("endpoint"), E) || E != Endpoint) return false;
	if (!O->TryGetStringField(TEXT("token"), T) || T.IsEmpty()) return false;
	OutEndpoint = E;
	OutToken = T;
	return true;
}

FString FAshfallPipBrainClient::RequestJson(const FString& Order, bool bRequestedHelp, const TArray<FAshfallPipObservation>& Choices)
{
	TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
	O->SetStringField(TEXT("order"), Order);
	O->SetBoolField(TEXT("requested_help"), bRequestedHelp);
	TArray<TSharedPtr<FJsonValue>> A;
	for (const FAshfallPipObservation& C : Choices)
	{
		// Mission and objective are NonSerialized in C#: only id, action and facts go out.
		TSharedRef<FJsonObject> X = MakeShared<FJsonObject>();
		X->SetStringField(TEXT("id"), C.Id);
		X->SetStringField(TEXT("action"), C.Action);
		X->SetStringField(TEXT("facts"), C.Facts);
		A.Add(MakeShared<FJsonValueObject>(X));
	}
	O->SetArrayField(TEXT("choices"), A);
	FString Out;
	FJsonSerializer::Serialize(O, TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out));
	return Out;
}

TOptional<FAshfallPipBrainAnswer> FAshfallPipBrainClient::ParseAnswer(const FString& Body)
{
	if (FTCHARToUTF8(*Body).Length() > MaxAnswerBytes) return {};
	TSharedPtr<FJsonObject> O;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Body), O) || !O.IsValid()) return {};
	FAshfallPipBrainAnswer A;
	O->TryGetStringField(TEXT("choice_id"), A.ChoiceId);
	O->TryGetStringField(TEXT("text"), A.Text);
	O->TryGetStringField(TEXT("model"), A.Model);
	O->TryGetNumberField(TEXT("decision_ms"), A.DecisionMs);
	return A;
}

bool FAshfallPipBrainClient::Decide(const FString& Order, bool bRequestedHelp, const TArray<FAshfallPipObservation>& Choices, TFunction<void(TOptional<FAshfallPipBrainAnswer>)> Completed)
{
	if (!Enabled() || Pending.IsValid()) return false;
	FString E, T;
	if (!ReadLink(BridgePath(), E, T)) return false;
	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> R = FHttpModule::Get().CreateRequest();
	R->SetURL(E + TEXT("/decide"));
	R->SetVerb(TEXT("POST"));
	R->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	R->SetHeader(TEXT("Authorization"), TEXT("Bearer ") + T);
	R->SetContentAsString(RequestJson(Order, bRequestedHelp, Choices));
	R->SetTimeout(8.f);
	R->OnProcessRequestComplete().BindLambda([this, Completed](FHttpRequestPtr Req, FHttpResponsePtr Resp, bool bOk)
	{
		if (Pending == Req) Pending.Reset();
		TOptional<FAshfallPipBrainAnswer> Answer;
		if (bOk && Resp.IsValid() && Resp->GetResponseCode() == 200 && Resp->GetContent().Num() <= MaxAnswerBytes) Answer = ParseAnswer(Resp->GetContentAsString());
		Completed(Answer);
	});
	Pending = R;
	if (!R->ProcessRequest()) { Pending.Reset(); return false; }
	return true;
}

void FAshfallPipBrainClient::Cancel()
{
	if (Pending.IsValid())
	{
		Pending->OnProcessRequestComplete().Unbind();
		Pending->CancelRequest();
		Pending.Reset();
	}
}
