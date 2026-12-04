// Creates the slice's widgets for the first local player, shows the screen that matches the session's modal state, and
// tells the controller (AAshfallPlayerController::SetModalOpen) to free the cursor and block gameplay input while one is up.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Game/AshfallSessionSubsystem.h"
#include "AshfallUiSubsystem.generated.h"

class APlayerController;
class UAshfallDialogueWidget;
class UAshfallHudWidget;
class UAshfallSystemWidget;
class UAshfallTradeWidget;
class UAshfallStations;
class UAshfallAnchorWidget;

UCLASS()
class ASHFALL_API UAshfallUiSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UAshfallUiSubsystem* Get(const UObject* WorldContext);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** Bound to AAshfallPlayerController::OnNumberKeyPressed (keys 1-6): picks that response while a conversation is open. */
	bool SelectChoiceByNumber(int32 Number);
	/** Bound to AAshfallPlayerController::OnCancelPressed: opens pause in play, or closes the open screen. */
	void HandleCancel();

	UAshfallHudWidget* GetHud() const { return Hud; }
	UAshfallSystemWidget* GetSystem() const { return System; }
	/** The Anchor wrist workspace (UI/Anchor, port/NOTES-anchor.md). */
	UAshfallAnchorWidget* GetAnchor() const { return Anchor; }

	/** The station screens and overlays (UI/Stations, port/NOTES-stations.md). */
	UAshfallStations* GetStations() const { return Stations; }
	/** Re-applies the gameplay input block (a stations page opened or closed). */
	void RefreshInputBlock() { ApplyInputBlock(); UpdateHudLayout(); }

	/** QA uiSnapshot: fills "elements" with every named widget of the four screens (see UAshfallWidgetBase::AppendQaElements). */
	void AppendQaLayout(const TSharedRef<class FJsonObject>& Layout) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void TryCreateWidgets();
	void HandleModalChanged(EAshfallModal Previous, EAshfallModal Current);
	void HandleSessionChanged();
	void HandleNotice(const FString& Text, const FString& Speaker);
	void HandleTradeFinished(bool bSucceeded);
	void HandleCaption(const FString& Speaker, const FString& Text, int32 Side);
	void ApplyModal(EAshfallModal Modal);
	void UpdateHudLayout();
	/** Creates (or, for a Larger Text change, re-creates) the screens. */
	void CreateScreens(APlayerController* PC);
	void RecreateScreens();
	void StartGame(bool bContinue);
	/** Something blocks gameplay: a session modal or a system page (start menu, settings). */
	void ApplyInputBlock();
	bool bRecreatePending = false;
	EAshfallModal LastModal = EAshfallModal::None;
	FDelegateHandle CaptionHandle;
	TWeakObjectPtr<class UAshfallBarkDirector> Barks;

	UPROPERTY(Transient) TObjectPtr<UAshfallHudWidget> Hud;
	UPROPERTY(Transient) TObjectPtr<UAshfallDialogueWidget> Dialogue;
	UPROPERTY(Transient) TObjectPtr<UAshfallTradeWidget> TradeScreen;
	UPROPERTY(Transient) TObjectPtr<UAshfallSystemWidget> System;
	UPROPERTY(Transient) TObjectPtr<UAshfallStations> Stations;
	/** ui.* QA commands through the session's QA extension point (stations). */
	void HandleQaExtension(const FString& Name, const TSharedPtr<class FJsonObject>& Args, bool& bHandled, FString& OutError);
	FDelegateHandle QaHandle;
	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorWidget> Anchor;

	TWeakObjectPtr<APlayerController> OwningPlayer;
	TWeakObjectPtr<UAshfallSessionSubsystem> Session;
	FDelegateHandle ModalHandle;
	FDelegateHandle ChangedHandle;
	FDelegateHandle NoticeHandle;
	FDelegateHandle TradeHandle;
	FDelegateHandle NumberKeyHandle;
	FDelegateHandle CancelHandle;
	void HandleNumberKey(int32 Number) { SelectChoiceByNumber(Number); }
	int32 CreateAttempts = 0;
};
