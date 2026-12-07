// The stations manager: creates the station screens and overlays for the local player and keeps them in step with the
// session's modal (Loot, Stash, Rest, Fabricator, Assembly) and with its own pages (the Lattice Jack grid and photo
// mode are not session modals yet). UAshfallUiSubsystem owns one and forwards to it (a few lines: create, apply the
// modal, notices, cancel, QA). Also the entry points other areas call:
//   OpenLoot (combat's cache opener: FAshfallLootDrops::OpenLootWindow is set here), OpenGrid (the Lattice Jack console),
//   ShowKnockdown (combat after a death outside Ward), OpenPhoto (the P key), OpenFabricator (a bench's fabricator).
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallLootBook.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/Stations/AshfallStationModels.h"
#include "AshfallStations.generated.h"

class APlayerController;
class UAshfallBenchHudWidget;
class UAshfallFabricatorWidget;
class UAshfallGarageModalWidget;
class UAshfallGridWidget;
class UAshfallJobTerminalWidget;
class UAshfallKnockdownWidget;
class UAshfallLockerWidget;
class UAshfallLootWidget;
class UAshfallPhotoWidget;
class UAshfallRestWidget;
class UAshfallStationWidget;
class UAshfallWidgetBase;
class FJsonObject;
class FJsonValue;

UCLASS()
class ASHFALL_API UAshfallStations : public UObject
{
	GENERATED_BODY()

public:
	/** The manager of the world's interface (null before the interface exists). */
	static UAshfallStations* Get(const UObject* WorldContext);

	void Create(APlayerController* PC);
	void Remove();
	/** Shows the screen for the session modal. True when a station screen is up (the HUD keeps only its lens). */
	bool ApplyModal(EAshfallModal Modal, EAshfallModal Previous);
	void SessionChanged();
	/** A session notice while a station is up: shown on the station; true when consumed. */
	bool ShowNotice(const FString& Text);
	/** A page of its own (grid, photo) is up: gameplay input stays blocked, the HUD hides. */
	bool IsPageOpen() const;
	/** Which page is up (interact area: the photo camera follows the photo page). */
	bool IsPhotoOpen() const { return bPhotoOpen; }
	bool IsGridOpen() const { return bGridOpen; }
	bool IsGarageOpen() const { return bGarageOpen; }
	bool IsJobTerminalOpen() const { return bJobTerminalOpen; }
	bool HidesHud() const;
	/** Esc from the controller: closes a page; true when used. */
	bool HandleCancel();

	// ---- entry points
	bool OpenLoot(const FString& Source, FAshfallSalvageContents* Contents, TFunction<int32(FName, int32, FString&)> TakeHook, TFunction<int32()> TakeAllHook,
		TSharedPtr<FAshfallSalvageContents> Owned = nullptr);
	bool OpenFabricator(const FString& StationId, const FString& Title, const FString& Subtitle);
	bool OpenGarageBay(class AAshfallVehicle* Vehicle, uint8 InitialSlot = 0);
	template <typename EnumType>
	bool OpenGarageBay(class AAshfallVehicle* Vehicle, EnumType InitialSlot) { return OpenGarageBay(Vehicle, static_cast<uint8>(InitialSlot)); }
	void CloseGarageBay();
	bool OpenJobTerminal(const FString& TerminalId = TEXT("job_terminal_01"), const FString& TerminalLabel = TEXT("Job Terminal 01"));
	void CloseJobTerminal();
	bool OpenGrid();
	void CloseGrid();
	bool OpenPhoto();
	void ClosePhoto();
	void ShowKnockdown(const AshfallStations::FKnockdown& Down);
	/** Wires the bunk screen-projection callback for the Rest station bracket. */
	void SetBunkOnScreen(TFunction<bool(FVector2D& OutMin, FVector2D& OutMax)> Fn);

	// ---- QA
	void AppendQaElements(TArray<TSharedPtr<FJsonValue>>& Out) const;
	FString FocusedQaName() const;
	void AppendQaState(const TSharedRef<FJsonObject>& Out) const;
	/** ui.* commands (port/NOTES-stations.md): true when handled; OutError empty = success. */
	bool HandleQaCommand(const FString& Action, const TSharedPtr<FJsonObject>& Args, FString& OutError);
	/** The counter shade measurement switch (ui.hide trade): set by HandleQaCommand, read by the UI subsystem. */
	TFunction<bool(const FString& /*Screen*/, bool /*bVisible*/)> SetScreenVisible;

private:
	UAshfallSessionSubsystem* Session() const;
	TArray<UAshfallWidgetBase*> Screens() const;
	void ApplyInput();
	bool bGridOpen = false;
	bool bGarageOpen = false;
	bool bJobTerminalOpen = false;
	bool bPhotoOpen = false;
	bool bPausedForPhoto = false;
	TWeakObjectPtr<APlayerController> Owner;

	UPROPERTY(Transient) TObjectPtr<UAshfallLootWidget> Loot;
	UPROPERTY(Transient) TObjectPtr<UAshfallLockerWidget> Locker;
	UPROPERTY(Transient) TObjectPtr<UAshfallRestWidget> RestScreen;
	UPROPERTY(Transient) TObjectPtr<UAshfallFabricatorWidget> Fabricator;
	UPROPERTY(Transient) TObjectPtr<UAshfallGarageModalWidget> GarageBay;
	UPROPERTY(Transient) TObjectPtr<UAshfallJobTerminalWidget> JobTerminal;
	UPROPERTY(Transient) TObjectPtr<UAshfallGridWidget> Grid;
	UPROPERTY(Transient) TObjectPtr<UAshfallBenchHudWidget> BenchHud;
	UPROPERTY(Transient) TObjectPtr<UAshfallKnockdownWidget> Knockdown;
	UPROPERTY(Transient) TObjectPtr<UAshfallPhotoWidget> Photo;
};
