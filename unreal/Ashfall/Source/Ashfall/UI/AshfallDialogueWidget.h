// Conversation (Unity CityHud dialogue under #shade.dialogue-lower-third / -centred, boards/conversation/SPEC.md 1.4):
// one block, bottom-centred, no window chrome and no shade, over an elliptical falloff: name plate (diamond, NAME, //,
// role · topic), the line, the replies (diamond mark, label, action tag; focus = bar + brackets + raised band), the
// notice line and the hint row whose last hint, [Esc] Close, is the way out. Keyboard: Tab / arrows move, Enter
// chooses, 1-9 choose by number, Esc closes; pointer: hover and click. Both conversation-camera layouts draw the same
// block in the same place (SPEC 1.1), so the camera state does not change the layout.
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallDialogueWidget.generated.h"

class UTextBlock;
class UVerticalBox;
class USizeBox;
class UTexture2D;

UCLASS()
class ASHFALL_API UAshfallDialogueWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** Rebuilds the plate, line and replies from the session (deferred to the next tick). */
	void Refresh() { bRefreshPending = true; }
	/** Number keys 1-9: picks that reply. Returns false when there is none. */
	bool SelectChoiceByNumber(int32 Number);
	/** A notice raised during the conversation (gift, refusal), shown under the replies. */
	void ShowNotice(const FString& Text, bool bRefused);
	void FocusFirst();

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void Rebuild();
	static int32 NumberForKey(const FKey& Key);
	/** Voice progress for the plate (Unity cv-voice): node key, start, duration, fill and fade. */
	void UpdateVoice(float Dt);
	FString VoiceKey;
	double VoiceStarted = 0.0;
	float VoiceDuration = 0.f;
	float VoiceProgress = 0.f;
	float VoiceAlpha = 0.f;

	UPROPERTY(Transient) TObjectPtr<UTextBlock> SpeakerText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> TopicText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> LineText;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> ChoiceList;
	UPROPERTY(Transient) TObjectPtr<USizeBox> ChoiceWidth;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoticeText;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> NoticeIcon;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> PortraitBox;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> DoctorPortrait;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> Choices;

	float CommsAnimSeconds = 0.f;

	bool bRefreshPending = false;
	bool bFocusPending = false;
	bool bNoticeRefused = false;
	float OpenAlpha = 0.f;
};
