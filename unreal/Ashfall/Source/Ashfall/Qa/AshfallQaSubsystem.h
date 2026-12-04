#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Containers/Ticker.h"
#include "AshfallQaSubsystem.generated.h"

class FAshfallQaBridge;

/**
 * File-mailbox QA bridge for development players (Unity NativeQa + AthenDebugBridge; port/README.md section 6).
 * Started by "--athen-qa <dir>" (or -athen-qa=<dir>). Never created in Shipping builds; its implementation
 * (FAshfallQaBridge) is compiled out there.
 */
UCLASS()
class ASHFALL_API UAshfallQaSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** True when a mailbox folder was given and the bridge is running. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|QA")
	bool IsQaActive() const;

	/** The mailbox folder (absolute), empty when inactive. */
	UFUNCTION(BlueprintPure, Category = "Ashfall|QA")
	FString GetQaFolder() const { return Folder; }

	/** --athen-save-dir, parsed only (no save system yet). */
	UFUNCTION(BlueprintPure, Category = "Ashfall|QA")
	FString GetSaveDirOverride() const { return SaveDir; }

private:
	bool TickBridge(float DeltaTime);

	FString Folder;
	FString SaveDir;
	TSharedPtr<FAshfallQaBridge> Bridge;
	FTSTicker::FDelegateHandle TickHandle;
};
