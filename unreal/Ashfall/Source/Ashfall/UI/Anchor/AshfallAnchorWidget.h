// The Anchor wrist workspace (Unity Scripts/Interface/Anchor + LatticeShell + Resources/Interface/Anchor.uss): the
// projected 870 x 563-unit panel with its beam, header (key chip, ANCHOR // application, telemetry, close box), the
// nine-entry application bar, the notice line, the body (one UAshfallAnchorApp per entry) and the footer (credits,
// carried weight, key hints, close hint). Tab / J / Ctrl+Left / Ctrl+Right / Esc as Unity; open and close cues; QA
// commands ui.anchor.* and an "anchor" block in the snapshot and ui-layout.json.
//
// Deviation (port/NOTES-anchor.md): the panel is drawn in screen space where Unity's projected quad stands at 1080p
// (x 885-1775, y 87-658), not as a world-space quad over the forearm, and the beam rises from below the frame instead of
// from the device on a raised first-person arm (the player has no first-person arm rig in the port yet).
#pragma once

#include "CoreMinimal.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UI/Anchor/AshfallAnchorRules.h"
#include "UI/Anchor/AshfallAnchorApp.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallAnchorWidget.generated.h"

class UAshfallAnchorApp;
class UAshfallAnchorWristRig;
class UCanvasPanel;
class UInputAction;
class UInputMappingContext;
class UEnhancedInputComponent;
class USizeBox;
struct FInputActionValue;

UCLASS()
class ASHFALL_API UAshfallAnchorWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** Panel size in units (SHOT-v2 PANEL). */
	static constexpr float PanelW = 870.f, PanelH = 563.f;

	/** Called by UAshfallUiSubsystem::ApplyModal: shows the workspace for Inventory / Journal (and future app modals). */
	void ApplyModal(EAshfallModal Modal);
	bool IsOpen() const { return bOpen; }
	EAshfallAnchorApp GetApp() const { return Current; }
	/** Opens an entry (switching the session's window when the entry lives in another one); false when it cannot open. */
	bool OpenApp(EAshfallAnchorApp App);
	/** Whether an entry can open now (registered and its data present). */
	bool Usable(EAshfallAnchorApp App) const;
	/** The session modal an entry lives in (pack pages: Inventory). None = not on this build's Anchor. */
	static EAshfallModal ModalOf(EAshfallAnchorApp App);
	/** Shown in the notice line (refusals in amber). */
	void ShowNotice(const FString& Text, bool bRefused);

	/** QA: elements of the shell and the shown app (cells included) and the "anchor" state block. */
	void AppendQaAll(TArray<TSharedPtr<FJsonValue>>& OutElements) const;
	void AppendQaState(const TSharedRef<FJsonObject>& Out) const;
	float PanelTiltDeg() const { return -1.6f * Unfold; }

	/**
	 * Registry for the apps built later (Craft, Map, Diagnostics, Assistant): the shell creates one instance of Class for
	 * App the next time the screens are created. Call before the UI subsystem creates its screens (e.g. from the app's
	 * module start-up or a static initialiser). See port/NOTES-anchor.md "Anchor workspace: how to add an app".
	 */
	static void RegisterApp(EAshfallAnchorApp App, TSubclassOf<UAshfallAnchorApp> Class);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& G, float Dt) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& G, const FKeyEvent& K) override;
	virtual FReply NativeOnKeyDown(const FGeometry& G, const FKeyEvent& K) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void BuildPanel();
	void ShowApp(EAshfallAnchorApp App, bool bFocus);
	void Step(int32 Dir);
	void CloseWorkspace();
	void LayoutPanel(const FGeometry& G);
	void PaintBeam(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintFrame(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintHeader(AshfallDraw::FCtx& C, FVector2f Size) const;
	void PaintFooter(AshfallDraw::FCtx& C, FVector2f Size) const;
	void RefreshHints();
	UAshfallAnchorApp* AppWidget(EAshfallAnchorApp App) const;

	// Input in play (Tab, J, hotbar 7-0): the controller maps only Escape and 1-6.
	void BindPlayInput();
	void UnbindPlayInput();
	void OnTabAction(const FInputActionValue& V);
	void OnJournalAction(const FInputActionValue& V);
	void OnDeviceAction(const FInputActionValue& V, int32 ModalValue);
	void OnHotbarAction(const FInputActionValue& V, int32 Slot);
	void HandleQaCommand(const FString& Name, const TSharedPtr<FJsonObject>& Args, bool& bHandled, FString& OutError);
	void HandleQaSnapshot(const TSharedRef<FJsonObject>& Snapshot);
	void HandleSessionChanged();
	UAshfallAnchorWristRig* EnsureWristRig(bool bCreate = true) const;

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Root;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> BeamPaint;
	UPROPERTY(Transient) TObjectPtr<USizeBox> Panel;
	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> PanelCanvas;
	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> Body;
	UPROPERTY(Transient) TArray<TObjectPtr<class UAshfallButton>> BarButtons;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> CloseBox;
	UPROPERTY(Transient) TObjectPtr<class UAshfallButton> CloseHint;
	UPROPERTY(Transient) TObjectPtr<class UTextBlock> NoticeText;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallAnchorApp>> Apps;   // indexed by EAshfallAnchorApp (null = not built)

	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> PlayContext;
	UPROPERTY(Transient) TObjectPtr<UEnhancedInputComponent> PlayInput;
	UPROPERTY(Transient) TObjectPtr<UInputAction> TabAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> JournalAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MapAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> DiagnosticsAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> SlateAction;
	UPROPERTY(Transient) TArray<TObjectPtr<UInputAction>> HotbarActions;

	bool bOpen = false;
	EAshfallAnchorApp Current = EAshfallAnchorApp::Inventory;
	EAshfallAnchorApp LastPackApp = EAshfallAnchorApp::Inventory;
	double OpenedAt = 0.0, SwitchedAt = -10.0, NoticeUntil = 0.0;
	float Unfold = 0.f;
	bool bNoticeRefused = false;
	bool bFocusPending = false;
	bool bBarIcons = false;
	FString Telemetry;
	TArray<FAshfallAnchorHint> FooterHints;
	TArray<bool> FooterKept;
	float PanelScale = 1.f;
	FVector2f PanelPos = FVector2f::ZeroVector;
	mutable TWeakObjectPtr<UAshfallAnchorWristRig> WristRig;
	FDelegateHandle QaCommandHandle, QaSnapshotHandle, ChangedHandle;
	int32 Opens = 0, Switches = 0;
};
