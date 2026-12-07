#include "UI/AshfallSlateReaderWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "InputCoreTypes.h"
#include "UI/AshfallDraw.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallUiSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallSlateReaderWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

void UAshfallSlateReaderWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("SlateReaderRoot"));
	WidgetTree->RootWidget = Root;

	TWeakObjectPtr<UAshfallSlateReaderWidget> Weak(this);
	UAshfallPaint* Dimmer = MakePaint(FVector2D(1920.f, 1080.f), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, FLinearColor(0.01f, 0.025f, 0.03f, 0.72f));
	});
	if (UCanvasPanelSlot* Slot = AddToCanvas(Root, Dimmer, FAnchors(0.f, 0.f, 1.f, 1.f), FVector2D(0.f, 0.f), FVector2D(0.f, 0.f), false, FVector2D::ZeroVector))
	{
		Slot->SetOffsets(FMargin(0.f));
	}

	USizeBox* CardSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	CardSize->SetWidthOverride(LargerText() ? 880.f : 780.f);
	UOverlay* CardOverlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	CardSize->SetContent(CardOverlay);

	UAshfallPaint* CardFrame = MakePaint(FVector2D(780.f, 420.f), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(16.f, 4.f, 16.f, 4.f), BgPanelDeep(), CyanDim(), 1.5f, true);
		AshfallDraw::Brackets(C, FVector2f(8.f, 8.f), S - FVector2f(16.f, 16.f), 14.f, 1.5f, Cyan(), false);
	});
	CardOverlay->AddChildToOverlay(CardFrame);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColSlot = CardOverlay->AddChildToOverlay(Column);
	ColSlot->SetPadding(FMargin(32.f, 26.f));
	ColSlot->SetHorizontalAlignment(HAlign_Fill);

	// Title row
	UHorizontalBox* HeaderRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UAshfallPaint* Emblem = MakePaint(FVector2D(12.f, 12.f), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Diamond(C, S * 0.5f, S.X - 2.f, Cyan(), false, 1.5f, true);
		AshfallDraw::Diamond(C, S * 0.5f, S.X * 0.42f, Amber(), true);
	});
	HeaderRow->AddChildToHorizontalBox(Emblem)->SetVerticalAlignment(VAlign_Center);
	HeaderText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 17.f, 1.4f), AmberText(), true);
	UHorizontalBoxSlot* TitleSlot = HeaderRow->AddChildToHorizontalBox(HeaderText);
	TitleSlot->SetVerticalAlignment(VAlign_Center);
	TitleSlot->SetPadding(FMargin(10.f, 0.f, 0.f, 0.f));
	Column->AddChildToVerticalBox(HeaderRow);

	MetaText = MakeText(FString(), FontPx(EFace::CapsMedium, 11.f, 0.8f), Cyan(), true);
	Column->AddChildToVerticalBox(MetaText)->SetPadding(FMargin(0.f, 6.f, 0.f, 14.f));

	BodyText = MakeText(FString(), FontPx(EFace::TextMedium, 15.f), White(), true);
	BodyText->SetWrapTextAt(LargerText() ? 800.f : 700.f);
	Column->AddChildToVerticalBox(BodyText)->SetPadding(FMargin(0.f, 0.f, 0.f, 16.f));

	CipherText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 13.f, 1.2f), Mint(), true);
	Column->AddChildToVerticalBox(CipherText)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));

	FootnoteText = MakeText(FString(), FontPx(EFace::TextRegular, 12.f), WhiteDim(), true);
	FootnoteText->SetWrapTextAt(LargerText() ? 800.f : 700.f);
	Column->AddChildToVerticalBox(FootnoteText)->SetPadding(FMargin(0.f, 4.f, 0.f, 18.f));

	CloseButton = MakeTextButton(TEXT("Log & Close"), FontPx(EFace::TextMedium, 13.f), EAshfallLook::StationButton, [Weak]()
	{
		if (UAshfallSlateReaderWidget* Self = Weak.Get())
		{
			AshfallInterfaceAudio::Play(Self, EAshfallCue::SystemClose);
			Self->CloseDocument();
		}
	}, FVector2D(180.f, 34.f), TEXT("close"), TEXT("Esc"));
	Column->AddChildToVerticalBox(CloseButton)->SetHorizontalAlignment(HAlign_Right);

	AddToCanvas(Root, CardSize, FAnchors(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);
	NameForQa(HeaderText, TEXT("slate-reader-title"));
	NameForQa(BodyText, TEXT("slate-reader-body"));
	NameForQa(CloseButton, TEXT("slate-reader-close"));
	SetVisibility(ESlateVisibility::Collapsed);
}

void UAshfallSlateReaderWidget::OpenDocument(
	const FString& InTitle,
	const FString& InAuthor,
	const FString& InLocation,
	const FString& InBody,
	const FString& InCipherCode,
	const FString& InArchiveFootnote)
{
	if (HeaderText) HeaderText->SetText(FText::FromString(InTitle.ToUpper()));
	FString Meta = InAuthor;
	if (!InLocation.IsEmpty())
	{
		Meta = Meta.IsEmpty() ? InLocation : (Meta + TEXT("  ·  ") + InLocation);
	}
	if (MetaText) MetaText->SetText(FText::FromString(Meta.ToUpper()));
	if (BodyText) BodyText->SetText(FText::FromString(InBody));
	if (CipherText)
	{
		const bool bHasCipher = !InCipherCode.IsEmpty();
		CipherText->SetVisibility(bHasCipher ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		if (bHasCipher)
		{
			CipherText->SetText(FText::FromString(FString::Printf(TEXT("WARDEN CIPHER LOGGED: %s"), *InCipherCode)));
		}
	}
	if (FootnoteText)
	{
		const bool bHasFoot = !InArchiveFootnote.IsEmpty();
		FootnoteText->SetVisibility(bHasFoot ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		if (bHasFoot)
		{
			FootnoteText->SetText(FText::FromString(InArchiveFootnote));
		}
	}
	bDocumentOpen = true;
	SetVisibility(ESlateVisibility::Visible);
	if (APlayerController* PC = GetOwningPlayer())
	{
		if (CloseButton) CloseButton->Focus(PC);
		else SetUserFocus(PC);
	}
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
	{
		Ui->RefreshInputBlock();
	}
}

void UAshfallSlateReaderWidget::CloseDocument()
{
	if (!bDocumentOpen) return;
	bDocumentOpen = false;
	SetVisibility(ESlateVisibility::Collapsed);
	if (UAshfallUiSubsystem* Ui = UAshfallUiSubsystem::Get(GetWorld()))
	{
		Ui->RefreshInputBlock();
	}
}

void UAshfallSlateReaderWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (bDocumentOpen && IsVisible())
	{
		KeepFocus(CloseButton.Get());
	}
}

FReply UAshfallSlateReaderWidget::NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	if (!bDocumentOpen) return Super::NativeOnPreviewKeyDown(MyGeometry, InKeyEvent);
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::E || Key == EKeys::Tab || Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Right)
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::SystemClose);
		CloseDocument();
		return FReply::Handled();
	}
	return FReply::Handled();
}
