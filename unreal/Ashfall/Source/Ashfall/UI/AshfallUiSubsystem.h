// Creates the slice's widgets for the first local player, shows the screen that matches the session's modal state, and
// tells the controller (AAshfallPlayerController::SetModalOpen) to free the cursor and block gameplay input while one is up.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Game/AshfallSessionSubsystem.h"
#include "AshfallUiSubsystem.generated.h"

class APlayerController;
class IInputProcessor;
class UAshfallDebugInspectorWidget;
class UAshfallDialogueWidget;
class UAshfallDiegeticPanel;
class UAshfallHudWidget;
class UAshfallSystemWidget;
class UAshfallTradeWidget;
class UAshfallStations;
class UAshfallAnchorWidget;
class UAshfallCinematicWidget;
class UAshfallSlateReaderWidget;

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
	/** Bound to AAshfallPlayerController::OnDeveloperTogglePressed (F9): opens or closes the Developer tuning panel. */
	void ToggleDeveloperMenu();

	UAshfallHudWidget* GetHud() const { return Hud; }
	UAshfallDiegeticPanel* GetDiegeticHudPanel() const { return DiegeticHudPanel; }

	static constexpr float DefaultDiegeticHudIntensity = 0.90f;
	static constexpr float DefaultDiegeticScanlineOpacity = 0.09f;
	static constexpr float DefaultDiegeticVignetteStrength = 0.22f;
	static constexpr float DefaultDiegeticTintAlpha = 0.14f;

	/** Live Diegetic HUD Glass effect + reactive micro-glitch controls. */
	void SetDiegeticHudEnabled(bool bEnabled);
	bool IsDiegeticHudEnabled() const { return bDiegeticHudEnabled; }
	void SetDiegeticHudIntensity(float InIntensity);
	float GetDiegeticHudIntensity() const { return DiegeticHudIntensity; }
	float GetEffectiveDiegeticHudIntensity() const;
	void TriggerDiegeticGlitch(float Amount, float DurationSeconds = 0.20f);
	void RefreshDiegeticHudState();
	bool IsStartMenuOpen() const;
	static float ComputeEffectiveDiegeticIntensity(bool bEnabled, float ConfiguredIntensity, bool bStartMenu, bool bReducedMotion);
	void SetDiegeticHudPanelForTesting(UAshfallDiegeticPanel* InPanel);
	/** In-game Coordinate & Object Inspector overlay (F8 toggle, Shift+F8 JSON snapshot). */
	bool IsDebugInspectorOpen() const { return bDebugInspectorEnabled; }
	void SetDebugInspectorOpen(bool bOpen);
	void ToggleDebugInspector();
	float GetDebugInspectorTraceDistanceCm() const { return DebugInspectorTraceDistanceCm; }
	void SetDebugInspectorTraceDistanceCm(float DistanceCm);
	bool DumpDebugInspectorSnapshot(FString* OutSavedPath = nullptr);
	/** Developer screenshot helpers: hide HUD (F7) and jump straight from Developer menu into Photo Mode. */
	bool IsDevHudHidden() const { return bDevHideHud; }
	void SetDevHudHidden(bool bHidden);
	void ToggleDevHudHidden();
	bool OpenPhotoModeFromDeveloper();

	/** The station screens and overlays (UI/Stations, port/NOTES-stations.md). */
	UAshfallStations* GetStations() const { return Stations; }
	/** Re-applies the gameplay input block (a stations page opened or closed). */
	void RefreshInputBlock() { ApplyInputBlock(); UpdateHudLayout(); }
	/** Opens or closes the live Lattice Comms radio conversation with Dr. Lee. */
	bool ToggleLatticeComms();
	/** Opens the diegetic Field Data Slate reader overlay (skipped automatically under headless QA unless forced). */
	void OpenSlateDocument(const FString& Title, const FString& Author, const FString& Location, const FString& Body, const FString& CipherCode = FString(), const FString& ArchiveFootnote = FString());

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
	UPROPERTY(Transient) TObjectPtr<UAshfallDiegeticPanel> DiegeticHudPanel;
	UPROPERTY(Transient) TObjectPtr<UAshfallDialogueWidget> Dialogue;
	UPROPERTY(Transient) TObjectPtr<UAshfallTradeWidget> TradeScreen;
	UPROPERTY(Transient) TObjectPtr<UAshfallSystemWidget> System;
	UPROPERTY(Transient) TObjectPtr<UAshfallStations> Stations;
	/** ui.* QA commands through the session's QA extension point (stations). */
	void HandleQaExtension(const FString& Name, const TSharedPtr<class FJsonObject>& Args, bool& bHandled, FString& OutError);
	FDelegateHandle QaHandle;
	UPROPERTY(Transient) TObjectPtr<UAshfallAnchorWidget> Anchor;
	UPROPERTY(Transient) TObjectPtr<UAshfallCinematicWidget> CinematicWidget;
	UPROPERTY(Transient) TObjectPtr<UAshfallSlateReaderWidget> SlateReader;
	UPROPERTY(Transient) TObjectPtr<UAshfallDebugInspectorWidget> DebugInspector;

	FDelegateHandle CineStartHandle;
	FDelegateHandle CineEndHandle;

	TSharedPtr<IInputProcessor> DebugInspectorInput;
	bool bDebugInspectorEnabled = false;
	float DebugInspectorTraceDistanceCm = 25000.f;
	bool bDevHideHud = false;
	bool bDiegeticHudEnabled = true;
	float DiegeticHudIntensity = DefaultDiegeticHudIntensity;

	TWeakObjectPtr<APlayerController> OwningPlayer;
	TWeakObjectPtr<UAshfallSessionSubsystem> Session;
	FDelegateHandle ModalHandle;
	FDelegateHandle ChangedHandle;
	FDelegateHandle NoticeHandle;
	FDelegateHandle TradeHandle;
	FDelegateHandle NumberKeyHandle;
	FDelegateHandle CancelHandle;
	FDelegateHandle DevToggleHandle;
	void HandleNumberKey(int32 Number) { SelectChoiceByNumber(Number); }
	int32 CreateAttempts = 0;
};
