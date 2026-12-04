#include "Qa/AshfallQaSubsystem.h"

#include "Ashfall.h"
#include "Core/AshfallCommandLine.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Qa/AshfallQaBridge.h"

bool UAshfallQaSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
#if UE_BUILD_SHIPPING
	return false;
#else
	FString Unused;
	return FAshfallCommandLine::GetValue(TEXT("athen-qa"), Unused);
#endif
}

void UAshfallQaSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
#if !UE_BUILD_SHIPPING
	FString Dir;
	if (!FAshfallCommandLine::GetValue(TEXT("athen-qa"), Dir))
	{
		return;
	}
	Folder = FPaths::ConvertRelativePathToFull(Dir);
	IFileManager::Get().MakeDirectory(*Folder, true);
	FString Save;
	if (FAshfallCommandLine::GetValue(TEXT("athen-save-dir"), Save))
	{
		SaveDir = FPaths::ConvertRelativePathToFull(Save);
	}
	const bool bBackground = FAshfallCommandLine::HasSwitch(TEXT("athen-qa-background"));
	Bridge = MakeShared<FAshfallQaBridge>(GetGameInstance(), Folder, SaveDir, bBackground);
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UAshfallQaSubsystem::TickBridge));
	UE_LOG(LogAshfall, Log, TEXT("QA mailbox active: %s"), *Folder);
#endif
}

void UAshfallQaSubsystem::Deinitialize()
{
	if (TickHandle.IsValid())
	{
		FTSTicker::RemoveTicker(TickHandle);
		TickHandle.Reset();
	}
	Bridge.Reset();
	Super::Deinitialize();
}

bool UAshfallQaSubsystem::IsQaActive() const
{
	return Bridge.IsValid();
}

bool UAshfallQaSubsystem::TickBridge(float DeltaTime)
{
#if !UE_BUILD_SHIPPING
	if (Bridge.IsValid())
	{
		Bridge->Tick(DeltaTime);
	}
#endif
	return true;
}
