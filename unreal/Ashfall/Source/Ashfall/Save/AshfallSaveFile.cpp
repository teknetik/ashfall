#include "Save/AshfallSaveFile.h"

#include "Game/AshfallGameLog.h"
#include "Game/AshfallJson.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace AshfallSave
{
	static const TCHAR* Scalars[] = { TEXT("version"), TEXT("savedUtc"), TEXT("build"), TEXT("credits"), TEXT("purchases"), TEXT("sales"),
		TEXT("items"), TEXT("bermsStep"), TEXT("hasPistol"), TEXT("stash"), TEXT("benchJob"), TEXT("unlockedTerminals"), TEXT("lastTerminalId"),
		TEXT("lockedItems") };

	static bool IsScalar(const FString& Field)
	{
		for (const TCHAR* S : Scalars)
		{
			if (Field.Equals(S, ESearchCase::CaseSensitive)) return true;
		}
		return false;
	}

	static TArray<TSharedPtr<FJsonValue>> Stacks(const TArray<FAshfallItemStack>& In)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FAshfallItemStack& S : In)
		{
			TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("itemId"), S.ItemId.ToString());
			O->SetNumberField(TEXT("quantity"), S.Quantity);
			Out.Add(MakeShared<FJsonValueObject>(O));
		}
		return Out;
	}

	static TArray<FAshfallItemStack> ReadStacks(const TSharedPtr<FJsonObject>& Root, const TCHAR* Field)
	{
		TArray<FAshfallItemStack> Out;
		for (const TSharedPtr<FJsonObject>& O : AshfallJson::GetObjectArray(Root, Field))
		{
			const FString Id = AshfallJson::GetString(O, TEXT("itemId"));
			if (!Id.IsEmpty()) Out.Emplace(FName(*Id), AshfallJson::GetInt(O, TEXT("quantity")));
		}
		return Out;
	}

	static TArray<TSharedPtr<FJsonValue>> Strings(const TArray<FString>& In)
	{
		TArray<TSharedPtr<FJsonValue>> Out;
		for (const FString& S : In) Out.Add(MakeShared<FJsonValueString>(S));
		return Out;
	}
}

const TArray<FString>& AshfallBermsSteps()
{
	static const TArray<FString> Steps = { TEXT("Approach"), TEXT("TakePistol"), TEXT("Draw"), TEXT("Targets"), TEXT("FirstContact"), TEXT("Depot"), TEXT("Complete") };
	return Steps;
}

TSharedPtr<FJsonObject> FAshfallSaveData::Object(const FString& Name) const
{
	const TSharedPtr<FJsonValue>* Value = Sections.Find(Name);
	return Value && Value->IsValid() && (*Value)->Type == EJson::Object ? (*Value)->AsObject() : nullptr;
}

TArray<TSharedPtr<FJsonValue>> FAshfallSaveData::Array(const FString& Name) const
{
	const TSharedPtr<FJsonValue>* Value = Sections.Find(Name);
	return Value && Value->IsValid() && (*Value)->Type == EJson::Array ? (*Value)->AsArray() : TArray<TSharedPtr<FJsonValue>>();
}

void FAshfallSaveData::SetObject(const FString& Name, const TSharedPtr<FJsonObject>& Value)
{
	if (Value.IsValid()) Sections.Add(Name, MakeShared<FJsonValueObject>(Value)); else Sections.Remove(Name);
}

void FAshfallSaveData::SetArray(const FString& Name, const TArray<TSharedPtr<FJsonValue>>& Value)
{
	Sections.Add(Name, MakeShared<FJsonValueArray>(Value));
}

TSharedRef<FJsonObject> FAshfallSaveData::ToJson() const
{
	using namespace AshfallSave;
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("version"), Version);
	Root->SetStringField(TEXT("savedUtc"), SavedUtc);
	Root->SetStringField(TEXT("build"), Build);
	Root->SetNumberField(TEXT("credits"), Credits);
	Root->SetNumberField(TEXT("purchases"), Purchases);
	Root->SetNumberField(TEXT("sales"), Sales);
	Root->SetArrayField(TEXT("items"), Stacks(Items));
	Root->SetStringField(TEXT("bermsStep"), BermsStep);
	Root->SetBoolField(TEXT("hasPistol"), bHasPistol);
	Root->SetArrayField(TEXT("stash"), Stacks(Stash));
	if (BenchJob.IsEmpty()) Root->SetField(TEXT("benchJob"), MakeShared<FJsonValueNull>()); else Root->SetStringField(TEXT("benchJob"), BenchJob);
	Root->SetArrayField(TEXT("unlockedTerminals"), Strings(UnlockedTerminals));
	if (LastTerminalId.IsEmpty()) Root->SetField(TEXT("lastTerminalId"), MakeShared<FJsonValueNull>()); else Root->SetStringField(TEXT("lastTerminalId"), LastTerminalId);
	TArray<FString> Locked;
	for (const FName& Id : LockedItems) Locked.Add(Id.ToString());
	Root->SetArrayField(TEXT("lockedItems"), Strings(Locked));
	TArray<FString> Names;
	Sections.GetKeys(Names);
	Names.Sort([](const FString& A, const FString& B) { return A.Compare(B, ESearchCase::CaseSensitive) < 0; });
	for (const FString& Name : Names)
	{
		if (!IsScalar(Name)) Root->SetField(Name, Sections[Name]);
	}
	return Root;
}

FString FAshfallSaveFile::Serialize(const FAshfallSaveData& Data)
{
	FString Text;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Text);
	FJsonSerializer::Serialize(Data.ToJson(), Writer);
	return Text;
}

bool FAshfallSaveFile::TryParse(const FString& Json, FAshfallSaveData& OutData, FString& OutError)
{
	OutData = FAshfallSaveData();
	const FString Trimmed = Json.TrimStartAndEnd();
	if (Trimmed.IsEmpty()) { OutError = TEXT("the file is empty"); return false; }
	if (Trimmed[0] != TEXT('{')) { OutError = TEXT("the file is not a Ward save"); return false; }
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Json);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		// Player-facing words only; the parser's detail goes to the log.
		UE_LOG(LogAshfallGame, Warning, TEXT("Ward save could not be parsed: %s"), *Reader->GetErrorMessage());
		OutError = TEXT("the file is damaged or incomplete");
		return false;
	}
	using namespace AshfallJson;
	FAshfallSaveData Data;
	Data.Version = GetInt(Root, TEXT("version"));
	if (Data.Version <= 0) { OutError = TEXT("the file is not a Ward save"); return false; }
	if (Data.Version > FAshfallSaveData::CurrentVersion)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Ward save version %d is newer than this build reads (%d)."), Data.Version, FAshfallSaveData::CurrentVersion);
		OutError = TEXT("it was made by a newer build of the game");
		return false;
	}
	const TSharedPtr<FJsonObject> Character = GetObject(Root, TEXT("character"));
	if (Character.IsValid() && GetInt(Character, TEXT("version")) > FAshfallSaveData::CharacterVersion)
	{
		OutError = TEXT("its character data was made by a newer build of the game");
		return false;
	}
	Data.Credits = GetInt(Root, TEXT("credits"));
	Data.Purchases = GetInt(Root, TEXT("purchases"));
	Data.Sales = GetInt(Root, TEXT("sales"));
	if (Data.Credits < 0 || Data.Purchases < 0 || Data.Sales < 0) { OutError = TEXT("the file is damaged (impossible balances)"); return false; }
	Data.BermsStep = GetString(Root, TEXT("bermsStep"));
	// C# Enum.TryParse is case-sensitive by default (FString == is not), so compare exactly.
	if (!Data.BermsStep.IsEmpty() && !AshfallBermsSteps().ContainsByPredicate([&Data](const FString& S) { return S.Equals(Data.BermsStep, ESearchCase::CaseSensitive); }))
	{
		OutError = TEXT("the file is damaged (unknown Outer Berms progress)");
		return false;
	}
	Data.SavedUtc = GetString(Root, TEXT("savedUtc"));
	Data.Build = GetString(Root, TEXT("build"));
	Data.Items = AshfallSave::ReadStacks(Root, TEXT("items"));
	Data.bHasPistol = GetBool(Root, TEXT("hasPistol"));
	Data.Stash = AshfallSave::ReadStacks(Root, TEXT("stash"));
	Data.BenchJob = GetString(Root, TEXT("benchJob"));
	Data.UnlockedTerminals = GetStringArray(Root, TEXT("unlockedTerminals"));
	Data.LastTerminalId = GetString(Root, TEXT("lastTerminalId"));
	for (const FString& Id : GetStringArray(Root, TEXT("lockedItems")))
	{
		if (!Id.IsEmpty()) Data.LockedItems.Add(FName(*Id));
	}
	for (const auto& Field : Root->Values)
	{
		const FString Key(Field.Key);
		if (!AshfallSave::IsScalar(Key) && Field.Value.IsValid() && Field.Value->Type != EJson::Null) Data.Sections.Add(Key, Field.Value);
	}
	OutData = MoveTemp(Data);
	OutError.Reset();
	return true;
}

bool FAshfallSaveFile::TryRead(const FString& Path, FAshfallSaveData& OutData, FString& OutError)
{
	OutData = FAshfallSaveData();
	if (!IFileManager::Get().FileExists(*Path)) { OutError = TEXT("no save file"); return false; }
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Ward save read failed: %s"), *Path);
		OutError = TEXT("the file could not be opened");
		return false;
	}
	return TryParse(Text, OutData, OutError);
}

bool FAshfallSaveFile::Write(const FString& Path, const FAshfallSaveData& Data, FString& OutError)
{
	IFileManager& Files = IFileManager::Get();
	Files.MakeDirectory(*FPaths::GetPath(Path), true);
	const FString Temp = Path + TEXT(".tmp");
	if (!FFileHelper::SaveStringToFile(Serialize(Data), *Temp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		OutError = FString::Printf(TEXT("could not write %s"), *Temp);
		return false;
	}
	// A rename within one directory replaces the old file atomically on Linux.
	if (!Files.Move(*Path, *Temp, true, true, false, true))
	{
		Files.Delete(*Temp, false, true, true);
		OutError = FString::Printf(TEXT("could not replace %s"), *Path);
		return false;
	}
	OutError.Reset();
	return true;
}

FString FAshfallSaveFile::Quarantine(const FString& Path)
{
	IFileManager& Files = IFileManager::Get();
	if (!Files.FileExists(*Path)) return FString();
	const FString Kept = FPaths::Combine(FPaths::GetPath(Path),
		FPaths::GetBaseFilename(Path) + TEXT(".unreadable-") + FDateTime::UtcNow().ToString(TEXT("%Y%m%d-%H%M%S")) + TEXT(".json"));
	if (!Files.Move(*Kept, *Path, false, true, false, true))
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Could not move the unreadable save aside: %s"), *Path);
		return FString();
	}
	return Kept;
}

bool FAshfallSaveFile::KeepPrevious(const FString& Path)
{
	IFileManager& Files = IFileManager::Get();
	if (!Files.FileExists(*Path)) return false;
	const FString Previous = FPaths::Combine(FPaths::GetPath(Path), FPaths::GetBaseFilename(Path) + TEXT(".previous.json"));
	if (Files.Copy(*Previous, *Path, true, true) != COPY_OK)
	{
		UE_LOG(LogAshfallGame, Warning, TEXT("Could not keep the previous save: %s"), *Path);
		return false;
	}
	return true;
}
