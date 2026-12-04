#include "Audio/AshfallAtmosphereQa.h"

#include "Audio/AshfallAudioSubsystem.h"
#include "Core/AshfallCommandLine.h"
#include "Dom/JsonObject.h"
#include "Effects/AshfallEffectsSubsystem.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/AshfallSettings.h"
#include "Weather/AshfallWeatherSubsystem.h"

bool FAshfallAtmosphereQa::HandleQaCommand(UWorld* World, const FString& Action, const TSharedPtr<FJsonObject>& Command, const FString& Folder, FString& OutError)
{
	if (!World) return false;
	if (Action == TEXT("dev.atmosphere.reducedMotion"))
	{
		bool bOn = true;
		if (Command.IsValid()) Command->TryGetBoolField(TEXT("on"), bOn);
		FAshfallSettings::Get().bReducedMotion = bOn;   // in memory, as the Settings switch before Save
		FAshfallSettings::Changed();
		return true;
	}
	if (UAshfallWeatherSubsystem* W = World->GetSubsystem<UAshfallWeatherSubsystem>())
	{
		if (W->HandleQaCommand(Action, Command, Folder, OutError)) return true;
	}
	else if (Action.StartsWith(TEXT("dev.weather.")))
	{
		OutError = TEXT("unavailable: No weather system exists in this build.");
		return true;
	}
	if (UAshfallAudioSubsystem* A = World->GetSubsystem<UAshfallAudioSubsystem>())
	{
		if (A->HandleQaCommand(Action, Command, Folder, OutError)) return true;
	}
	if (UAshfallEffectsSubsystem* E = World->GetSubsystem<UAshfallEffectsSubsystem>())
	{
		if (E->HandleQaCommand(Action, Command, Folder, OutError)) return true;
	}
	return false;
}

void FAshfallAtmosphereQa::AppendQaSnapshot(UWorld* World, const TSharedRef<FJsonObject>& Root)
{
	if (!World) return;
	if (const UAshfallAudioSubsystem* A = World->GetSubsystem<UAshfallAudioSubsystem>()) A->AppendQaSnapshot(Root);
	if (const UAshfallWeatherSubsystem* W = World->GetSubsystem<UAshfallWeatherSubsystem>()) W->AppendQaSnapshot(Root);
	if (const UAshfallEffectsSubsystem* E = World->GetSubsystem<UAshfallEffectsSubsystem>()) E->AppendQaSnapshot(Root);
}

void FAshfallAtmosphereQa::TickSideMailbox(UWorld* World, float DeltaTime)
{
#if !UE_BUILD_SHIPPING
	static bool bChecked = false;
	static FString Folder;
	static float SinceSnapshot = 0.f;
	if (!bChecked)
	{
		bChecked = true;
		FAshfallCommandLine::GetValue(TEXT("athen-qa"), Folder);
	}
	if (Folder.IsEmpty() || !World) return;
	auto Write = [](const FString& Path, const TSharedRef<FJsonObject>& O)
	{
		FString Text;
		const TSharedRef<TJsonWriter<>> W = TJsonWriterFactory<>::Create(&Text);
		FJsonSerializer::Serialize(O, W);
		const FString Tmp = Path + TEXT(".tmp");
		if (FFileHelper::SaveStringToFile(Text, *Tmp)) IFileManager::Get().Move(*Path, *Tmp, true);
	};
	const FString CommandPath = FPaths::Combine(Folder, TEXT("atmosphere-command.json"));
	FString Text;
	if (FPaths::FileExists(CommandPath) && FFileHelper::LoadFileToString(Text, *CommandPath))
	{
		IFileManager::Get().Delete(*CommandPath);
		TSharedPtr<FJsonObject> Command;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		TSharedRef<FJsonObject> Ack = MakeShared<FJsonObject>();
		if (FJsonSerializer::Deserialize(Reader, Command) && Command.IsValid())
		{
			FString Id, Action, Error;
			Command->TryGetStringField(TEXT("id"), Id);
			Command->TryGetStringField(TEXT("action"), Action);
			const bool bHandled = HandleQaCommand(World, Action, Command, Folder, Error);
			Ack->SetStringField(TEXT("id"), Id);
			Ack->SetBoolField(TEXT("success"), bHandled && Error.IsEmpty());
			Ack->SetStringField(TEXT("error"), bHandled ? Error : FString(TEXT("unknown_action: ")) + Action);
		}
		else
		{
			Ack->SetBoolField(TEXT("success"), false);
			Ack->SetStringField(TEXT("error"), TEXT("bad_json"));
		}
		Write(FPaths::Combine(Folder, TEXT("atmosphere-ack.json")), Ack);
	}
	SinceSnapshot += DeltaTime;
	if (SinceSnapshot >= .2f)
	{
		SinceSnapshot = 0.f;
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		Root->SetNumberField(TEXT("frame"), double(GFrameCounter));
		AppendQaSnapshot(World, Root);
		Write(FPaths::Combine(Folder, TEXT("atmosphere.json")), Root);
	}
#endif
}
