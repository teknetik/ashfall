// System screens (Unity SystemUi, StartupMenu, SettingsPanel, System.uss; boards/system/SPEC.md): the start menu over
// the Ward dusk art (wordmark, TIR // THE WARD, Continue only when a save exists, New Game, Settings, Credits, Quit),
// the pause column with its key reference, Settings (Sound, Video, Controls; rows of sliders, switches and choices
// wired to FAshfallSettings) and Credits (Art/THIRD_PARTY_LICENSES.txt). Focus look: RULES 2.1 (a 3 px bar beside the
// lettering, the pointer moves focus). Interface cues: open, close, move, select, toggle, slider.
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "UI/Stations/AshfallStationModels.h"
#include "AshfallSystemWidget.generated.h"

class UCanvasPanel;
class UScrollBox;
class UTextBlock;
class UVerticalBox;
class UTexture2D;

enum class EAshfallSystemPage : uint8 { None, Menu, ConfirmNew, Pause, Settings, Credits, Developer };

UCLASS()
class ASHFALL_API UAshfallSystemWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** Shows a page (None hides the widget). Settings and Credits remember the page they came from. */
	void Open(EAshfallSystemPage Page);
	EAshfallSystemPage GetPage() const { return Page; }
	/** Esc: back from Settings / Credits / the confirmation; false when there is nowhere to go back to. */
	bool Back();
	/** Called by the subsystem: Start / Continue / Resume / Quit. */
	TFunction<void(bool /*bContinue*/)> OnStartGame;
	TFunction<void()> OnResume;
	/** Fired when the Developer panel closes back to gameplay (e.g. opened via F9). */
	TFunction<void()> OnDeveloperClosed;
	/** A Larger Text change needs the screens rebuilt (the subsystem does it). */
	TFunction<void()> OnRebuildRequested;
	/** Continue is offered only when a save exists (session hook; see NOTES-interface.md). */
	bool bHasSave = false;
	FString SaveSummary;
	EAshfallSystemPage GetSettingsReturn() const { return SettingsReturn; }
	void SetSettingsReturn(EAshfallSystemPage InPage) { SettingsReturn = InPage; }
	int32 GetSettingsTab() const { return SettingsTab; }
	void SetSettingsTab(int32 InTab) { SettingsTab = InTab; }

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void Build();
	void BuildMenu(UCanvasPanel* Root);
	void BuildPause(UCanvasPanel* Root);
	void BuildSettings(UCanvasPanel* Root);
	void BuildCredits(UCanvasPanel* Root);
	void BuildDeveloper(UCanvasPanel* Root);
	void BuildConfirm(UCanvasPanel* Root);
	UAshfallButton* AddCommand(UVerticalBox* Column, const FString& Label, const FString& QaName, TFunction<void()> OnClick, float Height, const FSlateFontInfo& Font);
	void FillSettingsRows(UVerticalBox* Body);
	void FillDevRows(UVerticalBox* Body);
	void SettingChanged(bool bNeedsRebuild = false);
	/** Choice rows open a list under the row (Unity DropdownField popup): Up/Down choose, Enter confirms, Esc closes. */
	void OpenPopup(UAshfallButton* Row, const FString& RowName, const TArray<FString>& Choices, int32 Current, TFunction<void(int32)> Choose, float PopupX = 312.f);
	void ClosePopup(bool bRefocusRow);
	/** Video: Apply tries the draft for 15 s (keep or revert), as Unity GameSettings. */
	void ApplyVideoPreview();
	void KeepVideo();
	void RevertVideo(bool bRebuild = true);
	void DiscardVideo();
	static AshfallStations::FVideoValues VideoOf(const struct FAshfallSettings& S);
	static void SetVideo(struct FAshfallSettings& S, const AshfallStations::FVideoValues& V);
private:
	AshfallStations::FAshfallVideoPreview VideoPreview;
	bool bVideoEditing = false;
	TWeakObjectPtr<UAshfallButton> PopupOwner;
	TArray<TPair<FString, TWeakObjectPtr<UAshfallButton>>> RowButtons;
	bool bPopupFocusPending = false;
	int32 PopupFocusIndex = 0;
	UPROPERTY(Transient) TObjectPtr<class UWidget> PopupRoot;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> PopupButtons;

	EAshfallSystemPage Page = EAshfallSystemPage::None;
	EAshfallSystemPage SettingsReturn = EAshfallSystemPage::Menu;
	int32 SettingsTab = 0;
	int32 DevTab = 0;
	bool bBuildPending = false;
	bool bLastDualSenseConnected = false;
	float OpenAlpha = 0.f;
	double OpenedAt = 0.0;
	TWeakObjectPtr<UAshfallButton> DefaultFocus;
	FString StatusLine;

	UPROPERTY(Transient) TObjectPtr<UCanvasPanel> PageRoot;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
};
