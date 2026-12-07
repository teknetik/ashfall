// Full-screen cinematic overlay driven by UAshfallCinematicSubsystem:
// 2.39:1 letterbox bars, fade/ocular-glitch layer, ASHFALL title card, diegetic Lattice boot/calibration terminal,
// bottom-third speaker plate & subtitles, and Space/Enter/Tab/F/Esc/Click handling.
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallCinematicWidget.generated.h"

class UTextBlock;
class UBorder;
class USizeBox;
class UAshfallPaint;
class UTexture2D;

UCLASS()
class ASHFALL_API UAshfallCinematicWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	void SyncFromSubsystem();

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	UPROPERTY(Transient) TObjectPtr<UTextBlock> KickerText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> TerminalText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SpeakerText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> CaptionText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> PromptText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ControlsHintText;
	UPROPERTY(Transient) TObjectPtr<UWidget> TitleGroup;
	UPROPERTY(Transient) TObjectPtr<UWidget> TerminalBox;
	UPROPERTY(Transient) TObjectPtr<UWidget> SubtitleBlock;
	UPROPERTY(Transient) TObjectPtr<UAshfallPaint> PortraitBox;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> DoctorPortrait;

	FString CachedBeatKey;
};
