#include "UI/AshfallDialogueWidget.h"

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
#include "Engine/Texture2D.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/AshfallInterfaceAudio.h"
#include "Sound/SoundBase.h"
#include "Framework/Application/SlateApplication.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDialogueWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallDialogue
{
	constexpr float BlockWidth = 1200.f;
	constexpr float LineWidth = 1100.f;
	constexpr float RowHeight = 30.f;
}

void UAshfallDialogueWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("DialogueRoot"));
	WidgetTree->RootWidget = Canvas;

	USizeBox* Block = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Block->SetWidthOverride(LargerText() ? 1320.f : AshfallDialogue::BlockWidth);
	AddToCanvas(Canvas, Block, FAnchors(0.5f, 1.f), FVector2D(0.5, 1.0), FVector2D(0.0, -40.0));

	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Block->SetContent(Overlay);
	// The falloff: left/right -300, top -140, bottom -70; by day 0.72 at the centre, at 20:30 about 0.7 of that.
	TWeakObjectPtr<UAshfallDialogueWidget> Weak(this);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Texture(C, AshfallDraw::Falloff(AshfallDraw::EFalloff::Conversation), FVector2f(-300.f, -140.f), S + FVector2f(600.f, 210.f), WithAlpha(Halo(), 1.f));
	}))->SetHorizontalAlignment(HAlign_Fill);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColumnSlot = Overlay->AddChildToOverlay(Column);
	ColumnSlot->SetHorizontalAlignment(HAlign_Fill);

	// Holographic Comms Portrait card (shown centered above Name Plate during remote Lattice calls)
	DoctorPortrait = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Portraits/T_Portrait_DrLee.T_Portrait_DrLee"));
	PortraitBox = MakePaint(FVector2D(132.f, 160.f), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallDialogueWidget* Self = Weak.Get();
		const UAshfallSessionSubsystem* Ses = Self ? Self->GetSession() : nullptr;
		if (!Self || !Ses || !Ses->IsRemoteConversation() || !Self->DoctorPortrait) return;
		const float Pulse = Self->VoiceAlpha > 0.05f ? FMath::Max(0.25f, 1.f - 0.1f * Self->VoiceProgress) : 0.18f;
		PaintHoloPortrait(C, S, Self->DoctorPortrait.Get(), TEXT("LATTICE COMMS // LIVE"), Self->CommsAnimSeconds, Pulse);
	});
	PortraitBox->SetVisibility(ESlateVisibility::Collapsed);
	UVerticalBoxSlot* PortraitSlot = Column->AddChildToVerticalBox(PortraitBox);
	PortraitSlot->SetHorizontalAlignment(HAlign_Center);
	PortraitSlot->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	NameForQa(PortraitBox, TEXT("dialogue-portrait"));

	// Name plate: diamond, NAME (value step caps, amber-text, tracking 1.5 px), //, role · topic.
	UHorizontalBox* Plate = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UAshfallPaint* Emblem = MakePaint(FVector2D(Larger(12.f), Larger(12.f)), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Diamond(C, S * 0.5f, S.X - 2.f, Cyan(), false, 1.5f, true);
		AshfallDraw::Diamond(C, S * 0.5f, S.X * 0.42f, Cyan(), true);
	});
	UHorizontalBoxSlot* EmblemSlot = Plate->AddChildToHorizontalBox(Emblem);
	EmblemSlot->SetVerticalAlignment(VAlign_Center);
	EmblemSlot->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
	SpeakerText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 15.f, 1.5f), AmberText());
	Plate->AddChildToHorizontalBox(SpeakerText)->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* SepSlot = Plate->AddChildToHorizontalBox(MakeText(TEXT("//"), FontPx(EFace::CapsMedium, 12.f), Cyan()));
	SepSlot->SetVerticalAlignment(VAlign_Center);
	SepSlot->SetPadding(FMargin(10.f, 0.f));
	TopicText = MakeText(FString(), FontPx(EFace::TextMedium, 12.f), WhiteDim());
	Plate->AddChildToHorizontalBox(TopicText)->SetVerticalAlignment(VAlign_Center);
	// Voice progress (Unity #cv-voice: speaker icon + a short line meter while the line plays, then it fades).
	TWeakObjectPtr<UAshfallDialogueWidget> WeakVoice(this);
	UAshfallPaint* Voice = MakePaint(FVector2D(76.0, 16.0), [WeakVoice](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallDialogueWidget* Self = WeakVoice.Get();
		if (!Self || Self->VoiceAlpha <= 0.f) { return; }
		C.Opacity *= Self->VoiceAlpha;
		AshfallDraw::Icon(C, TEXT("speaker"), FVector2f(0.f, 1.f), FVector2f(14.f, 14.f), Cyan(), true);
		const float W = S.X - 24.f;
		AshfallDraw::Rect(C, FVector2f(22.f, S.Y * 0.5f - 1.f), FVector2f(W, 2.f), CyanFaint());
		AshfallDraw::Rect(C, FVector2f(22.f, S.Y * 0.5f - 1.f), FVector2f(W * Self->VoiceProgress, 2.f), Cyan());
	});
	UHorizontalBoxSlot* VoiceSlot = Plate->AddChildToHorizontalBox(Voice);
	VoiceSlot->SetVerticalAlignment(VAlign_Center);
	VoiceSlot->SetPadding(FMargin(12.f, 0.f, 0.f, 0.f));
	NameForQa(Voice, TEXT("dialogue-voice"));
	Column->AddChildToVerticalBox(Plate)->SetHorizontalAlignment(HAlign_Center);
	NameForQa(SpeakerText, TEXT("dialogue-speaker"));
	NameForQa(TopicText, TEXT("dialogue-topic"));

	// The line: heading size 16, text 500, white, centred, wraps at 1100.
	// Wrap at the block's line width (auto-wrap would wrap at the text's own shrinking desired width).
	LineText = MakeText(FString(), FontPx(EFace::TextMedium, 16.f), White(), false);
	LineText->SetWrapTextAt(LargerText() ? 1200.f : AshfallDialogue::LineWidth);
	LineText->SetJustification(ETextJustify::Center);
	USizeBox* LineSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	LineSize->SetMaxDesiredWidth(LargerText() ? 1200.f : AshfallDialogue::LineWidth);
	LineSize->SetContent(LineText);
	UVerticalBoxSlot* LineSlot = Column->AddChildToVerticalBox(LineSize);
	LineSlot->SetHorizontalAlignment(HAlign_Center);
	LineSlot->SetPadding(FMargin(0.f, 10.f, 0.f, 0.f));
	NameForQa(LineText, TEXT("dialogue-line"));

	// Replies.
	ChoiceWidth = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ChoiceList = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	ChoiceWidth->SetContent(ChoiceList);
	UVerticalBoxSlot* ChoicesSlot = Column->AddChildToVerticalBox(ChoiceWidth);
	ChoicesSlot->SetHorizontalAlignment(HAlign_Center);
	ChoicesSlot->SetPadding(FMargin(0.f, 18.f, 0.f, 0.f));

	// Notice line: icon + text (info cyan / white, or warning amber / amber-text when refused).
	UHorizontalBox* NoticeRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	NoticeIcon = MakePaint(FVector2D(Larger(16.f), Larger(16.f)), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallDialogueWidget* Self = Weak.Get();
		const bool bRefused = Self && Self->bNoticeRefused;
		AshfallDraw::Icon(C, bRefused ? TEXT("warning") : TEXT("info"), FVector2f::ZeroVector, S, bRefused ? Amber() : Cyan(), true);
	});
	NoticeRow->AddChildToHorizontalBox(NoticeIcon)->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	NoticeText = MakeText(FString(), FontPx(EFace::TextMedium, 12.f), White(), true);
	NoticeRow->AddChildToHorizontalBox(NoticeText)->SetVerticalAlignment(VAlign_Center);
	UVerticalBoxSlot* NoticeSlot = Column->AddChildToVerticalBox(NoticeRow);
	NoticeSlot->SetHorizontalAlignment(HAlign_Center);
	NoticeSlot->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
	NoticeRow->SetVisibility(ESlateVisibility::Collapsed);
	NameForQa(NoticeText, TEXT("dialogue-notice"));

	// Hints: [Tab] Select  [Enter] Confirm  [Esc] Close (the way out, a control, last).
	UHorizontalBox* Hints = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Hints->AddChildToHorizontalBox(MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") } }, true))->SetVerticalAlignment(VAlign_Center);
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint, [Weak]()
	{
		if (UAshfallDialogueWidget* Self = Weak.Get())
		{
			if (UAshfallSessionSubsystem* Session = Self->GetSession())
			{
				Session->CloseModal();
			}
		}
	}, FVector2D(0.0, Larger(26.f)), FString(), TEXT("Esc"));
	UHorizontalBoxSlot* CloseSlot = Hints->AddChildToHorizontalBox(CloseButton);
	CloseSlot->SetPadding(FMargin(16.f, 0.f, 0.f, 0.f));
	CloseSlot->SetVerticalAlignment(VAlign_Center);
	UVerticalBoxSlot* HintsSlot = Column->AddChildToVerticalBox(Hints);
	HintsSlot->SetHorizontalAlignment(HAlign_Center);
	HintsSlot->SetPadding(FMargin(0.f, 14.f, 0.f, 0.f));
	NameForQa(CloseButton, TEXT("dialogue-close"));
}

void UAshfallDialogueWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (bRefreshPending)
	{
		bRefreshPending = false;
		Rebuild();
		bFocusPending = true;
		return; // let the new rows get their Slate widgets before focusing
	}
	if (bFocusPending)
	{
		bFocusPending = false;
		FocusFirst();
	}
	UpdateVoice(InDeltaTime);
	CommsAnimSeconds += InDeltaTime;
	// Opening: fade in and rise 8 px over notice-in (Reduced Motion: fade only).
	const float S = Seconds(AshfallTokens::Motion::NoticeIn);
	OpenAlpha = S <= 0.f ? 1.f : FMath::FInterpConstantTo(OpenAlpha, 1.f, InDeltaTime, 1.f / S);
	SetRenderOpacity(OpenAlpha);
	SetRenderTranslation(FVector2D(0.0, ReducedMotion() ? 0.0 : 8.0 * (1.0 - OpenAlpha)));
	if (IsVisible())
	{
		KeepFocus(Choices.Num() > 0 ? Choices[0].Get() : CloseButton.Get());
	}
	else
	{
		OpenAlpha = 0.f;
	}
}

void UAshfallDialogueWidget::FocusFirst()
{
	UAshfallButton* First = Choices.Num() > 0 ? Choices[0].Get() : CloseButton.Get();
	if (First)
	{
		LastFocused = First;
		First->Focus(GetOwningPlayer());
	}
}

void UAshfallDialogueWidget::ShowNotice(const FString& Text, bool bRefused)
{
	if (!NoticeText)
	{
		return;
	}
	bNoticeRefused = bRefused;
	NoticeText->SetText(FText::FromString(Text));
	NoticeText->SetColorAndOpacity(FSlateColor(bRefused ? AmberText() : White()));
	if (UWidget* Row = NoticeText->GetParent())
	{
		Row->SetVisibility(Text.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	}
}

void UAshfallDialogueWidget::Rebuild()
{
	const UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !ChoiceList)
	{
		return;
	}
	const FAshfallNpcDefinition* Definition = Session->GetActiveDefinition();
	const FAshfallDialogueNode* Node = Session->GetDialogueNode();
	if (PortraitBox)
	{
		PortraitBox->SetVisibility(Session->IsRemoteConversation() && DoctorPortrait ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}
	SpeakerText->SetText(FText::FromString(Definition ? Definition->DisplayName.ToUpper() : FString()));
	// Role · topic; a topic equal to the role is left out (DialogueLayoutRule.NamePlateSubtitle).
	const FString Role = Definition ? Definition->Role : FString();
	const FString Topic = Node ? Node->Title : FString();
	FString Subtitle = Role;
	if (!Topic.IsEmpty() && Topic != Role)
	{
		Subtitle = Role.IsEmpty() ? Topic : Role + TEXT(" · ") + Topic;
	}
	TopicText->SetText(FText::FromString(Subtitle));
	LineText->SetText(FText::FromString(Node ? Node->Text : FString()));

	ChoiceList->ClearChildren();
	Choices.Reset();
	ForgetQaNames(TEXT("dialogue-choice-"));
	const TArray<FAshfallDialogueChoice> Items = Session->GetDialogueChoices();
	const FSlateFontInfo LabelFont = FontPx(EFace::TextMedium, 13.f);
	const FSlateFontInfo TagFont = FontPx(EFace::CapsMedium, 10.f, 0.42f);
	float Widest = 0.f;
	TWeakObjectPtr<UAshfallDialogueWidget> Weak(this);
	for (int32 Index = 0; Index < Items.Num(); ++Index)
	{
		const FAshfallDialogueChoice& Choice = Items[Index];
		// Action tag (SPEC 1.3): counter = trade icon + the counter's title; close = close icon + "Close".
		FString TagIcon, Tag;
		if (Choice.Action == TEXT("shop"))
		{
			TagIcon = TEXT("trade");
			Tag = (Definition && !Definition->Shop.Title.IsEmpty() ? Definition->Shop.Title : FString(TEXT("Counter"))).ToUpper();
		}
		else if (Choice.Action == TEXT("close"))
		{
			TagIcon = TEXT("close");
			Tag = TEXT("CLOSE");
		}
		else if (Choice.Action == TEXT("fabricator"))
		{
			TagIcon = TEXT("bench");
			Tag = TEXT("BENCH");
		}
		else if (Choice.Action == TEXT("lease_home"))
		{
			TagIcon = TEXT("home");
			Tag = TEXT("CONTAINER HOME");
		}
		const FString Label = Choice.Label;
		const float LabelW = AshfallDraw::Measure(Label, LabelFont).X;
		const float TagW = Tag.IsEmpty() ? 0.f : 14.f + 16.f + 6.f + AshfallDraw::Measure(Tag, TagFont).X;
		Widest = FMath::Max(Widest, 28.f + LabelW + TagW + 16.f);

		UAshfallButton* Row = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		const FAshfallButtonLookFn Base = LookFor(EAshfallLook::StationRow, Label, LabelFont, FString(), FString());
		const bool bClose = Choice.Action == TEXT("close");
		Row->Look = [Base, Tag, TagIcon, TagFont, LabelW, bClose](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			Base(C, S, St);
			if (!Tag.IsEmpty())
			{
				const float X = 28.f + LabelW + 14.f;
				AshfallDraw::Icon(C, TagIcon, FVector2f(X, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), bClose ? WhiteDim() : Cyan(), true);
				const FVector2f TS = AshfallDraw::Measure(Tag, TagFont);
				AshfallDraw::Text(C, Tag, TagFont, FVector2f(X + 22.f, (S.Y - TS.Y) * 0.5f), WhiteDim());
			}
		};
		Row->MinSize = FVector2D(0.0, Larger(AshfallDialogue::RowHeight));
		const int32 ChoiceIndex = Index;
		Row->OnClicked = [Weak, ChoiceIndex]()
		{
			if (UAshfallDialogueWidget* Self = Weak.Get())
			{
				if (UAshfallSessionSubsystem* S = Self->GetSession())
				{
					AshfallInterfaceAudio::Play(Self, EAshfallCue::SystemSelect);
					S->ChooseDialogue(ChoiceIndex);
				}
			}
		};
		TWeakObjectPtr<UAshfallButton> WeakRow(Row);
		Row->OnFocused = [Weak, WeakRow]()
		{
			if (UAshfallDialogueWidget* Self = Weak.Get())
			{
				Self->RememberFocus(WeakRow.Get());
			}
		};
		Choices.Add(Row);
		NameForQa(Row, FString::Printf(TEXT("dialogue-choice-%d"), Index + 1));
		ChoiceList->AddChildToVerticalBox(Row)->SetPadding(FMargin(0.f, Index == 0 ? 0.f : 2.f, 0.f, 0.f));
	}
	// The replies' column: the widest row, 420 .. 640 (760 Larger Text).
	ChoiceWidth->SetWidthOverride(FMath::Clamp(Widest, 420.f, LargerText() ? 760.f : 640.f));
}

int32 UAshfallDialogueWidget::NumberForKey(const FKey& Key)
{
	static const FKey Digits[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	static const FKey Pad[] = { EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour, EKeys::NumPadFive, EKeys::NumPadSix,
		EKeys::NumPadSeven, EKeys::NumPadEight, EKeys::NumPadNine };
	for (int32 Index = 0; Index < 9; ++Index)
	{
		if (Key == Digits[Index] || Key == Pad[Index])
		{
			return Index + 1;
		}
	}
	return 0;
}

bool UAshfallDialogueWidget::SelectChoiceByNumber(int32 Number)
{
	UAshfallSessionSubsystem* Session = GetSession();
	// Read the session, not the shown rows: a rebuild may still be pending this frame.
	if (!Session || Session->GetModal() != EAshfallModal::Dialogue || Number < 1 || Number > Session->GetDialogueChoices().Num())
	{
		return false;
	}
	AshfallInterfaceAudio::Play(this, EAshfallCue::SystemSelect);
	Session->ChooseDialogue(Number - 1);
	return true;
}

FReply UAshfallDialogueWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.IsControlDown() || InKeyEvent.IsAltDown())
	{
		return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
	}
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			Session->CloseModal();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::K && !InKeyEvent.IsRepeat())
	{
		if (UAshfallSessionSubsystem* Session = GetSession(); Session && Session->IsRemoteConversation())
		{
			AshfallInterfaceAudio::Play(this, EAshfallCue::SystemClose);
			Session->CloseModal();
			return FReply::Handled();
		}
	}
	if (const int32 Number = NumberForKey(Key))
	{
		return SelectChoiceByNumber(Number) ? FReply::Handled() : FReply::Unhandled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallDialogueWidget::UpdateVoice(float Dt)
{
	const UAshfallSessionSubsystem* Session = GetSession();
	const FAshfallDialogueNode* Node = Session && Session->GetModal() == EAshfallModal::Dialogue ? Session->GetDialogueNode() : nullptr;
	const FString Key = Node && !Node->VoiceAsset.IsNull() ? Session->GetDialogueNodeId() + TEXT("|") + Node->VoiceAsset.ToString() : FString();
	const double Now = FSlateApplication::Get().GetCurrentTime();
	if (Key != VoiceKey)
	{
		VoiceKey = Key;
		VoiceStarted = Now;
		VoiceDuration = 0.f;
		if (Node && !Node->VoiceAsset.IsNull())
		{
			if (const USoundBase* Sound = Cast<USoundBase>(Node->VoiceAsset.TryLoad()))
			{
				VoiceDuration = Sound->GetDuration();
			}
		}
	}
	if (VoiceKey.IsEmpty() || VoiceDuration <= 0.f || VoiceDuration > 600.f)
	{
		VoiceAlpha = 0.f;
		VoiceProgress = 0.f;
		return;
	}
	// The line's own clock (the QA build's dummy audio device reports nothing playing).
	VoiceProgress = FMath::Clamp(float(Now - VoiceStarted) / VoiceDuration, 0.f, 1.f);
	const float Fade = FMath::Max(0.01f, Seconds(AshfallTokens::Motion::PanelFold) * 2.f);
	VoiceAlpha = VoiceProgress < 1.f ? 1.f : FMath::Max(0.f, VoiceAlpha - Dt / Fade);
}
