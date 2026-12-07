// Diegetic Field Data Slate & Notebook Reader overlay: displays full recovered Berms slates,
// cipher badges, and progressive Anchor Archive cross-reference footnotes cleanly inside the UI.
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallSlateReaderWidget.generated.h"

class UTextBlock;
class UAshfallButton;

UCLASS()
class ASHFALL_API UAshfallSlateReaderWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	void OpenDocument(
		const FString& InTitle,
		const FString& InAuthor,
		const FString& InLocation,
		const FString& InBody,
		const FString& InCipherCode = FString(),
		const FString& InArchiveFootnote = FString());
	void CloseDocument();
	bool IsOpen() const { return bDocumentOpen; }

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

private:
	UPROPERTY(Transient) TObjectPtr<UTextBlock> HeaderText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> MetaText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> BodyText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> CipherText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FootnoteText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	bool bDocumentOpen = false;
};
