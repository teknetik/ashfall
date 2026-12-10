#include "UI/AshfallCinematicWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Camera/AshfallCinematicSubsystem.h"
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
#include "InputCoreTypes.h"
#include "UI/AshfallDraw.h"
#include "UI/AshfallInterfaceAudio.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallCinematicWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

void UAshfallCinematicWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("CineRoot"));
	WidgetTree->RootWidget = Root;

	// Fullscreen procedural layer: fade-to-black curtain, ocular glitch scanlines, 2.39:1 letterbox bars.
	TWeakObjectPtr<UAshfallCinematicWidget> Weak(this);
	UAshfallPaint* Backdrop = MakePaint(FVector2D(1920.f, 1080.f), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallCinematicWidget* Self = Weak.Get();
		const UAshfallCinematicSubsystem* Cine = Self ? UAshfallCinematicSubsystem::Get(Self->GetWorld()) : nullptr;
		if (!Cine || !Cine->IsActive()) return;
		const FAshfallCinematicViewState& St = Cine->ViewState();

		if (St.FadeAlpha > 0.005f)
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(FLinearColor::Black, FMath::Clamp(St.FadeAlpha, 0.f, 1.f)));
		}

		if (St.GlitchAlpha > 0.01f)
		{
			const FLinearColor GlitchCol = St.bCrimsonGlitch ? Red() : Cyan();
			const float T = St.BeatElapsed;
			for (int32 I = 0; I < 14; ++I)
			{
				const float Frac = FMath::Fmod(0.07f * I + T * (0.23f + 0.04f * (I % 3)), 1.f);
				const float Y = Frac * S.Y;
				const float H = (I % 3 == 0) ? 3.f : 1.5f;
				const float X = ((I * 197) % 5) * 40.f;
				const float W = S.X - ((I * 131) % 4) * 90.f;
				AshfallDraw::Rect(C, FVector2f(X, Y), FVector2f(W, H), WithAlpha(GlitchCol, St.GlitchAlpha * (0.12f + 0.08f * (I % 2))));
			}
		}

		// 2.39:1 cinematic letterbox bars (~10.5% top and bottom)
		const float BarH = FMath::RoundToFloat(S.Y * 0.105f) * St.LetterboxAlpha;
		if (BarH > 1.f)
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, FVector2f(S.X, BarH), FLinearColor(0.01f, 0.015f, 0.02f, 0.96f));
			AshfallDraw::Rect(C, FVector2f(0.f, S.Y - BarH), FVector2f(S.X, BarH), FLinearColor(0.01f, 0.015f, 0.02f, 0.96f));
			AshfallDraw::Line(C, FVector2f(0.f, BarH), FVector2f(S.X, BarH), WithAlpha(CyanDim(), 0.35f), 1.f);
			AshfallDraw::Line(C, FVector2f(0.f, S.Y - BarH), FVector2f(S.X, S.Y - BarH), WithAlpha(CyanDim(), 0.35f), 1.f);
		}
	});
	UCanvasPanelSlot* BgSlot = AddToCanvas(Root, Backdrop, FAnchors(0.f, 0.f, 1.f, 1.f), FVector2D(0.f, 0.f), FVector2D(0.f, 0.f), false, FVector2D::ZeroVector);
	if (BgSlot) BgSlot->SetOffsets(FMargin(0.f));

	// Center Title Card (ASHFALL wordmark + kicker)
	UVerticalBox* TitleCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	TitleGroup = TitleCol;
	UAshfallPaint* WordmarkPaint = MakePaint(FVector2D(520.f, 76.f), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Wordmark(C, FVector2f::ZeroVector, S, White(), Amber());
	});
	TitleCol->AddChildToVerticalBox(WordmarkPaint)->SetHorizontalAlignment(HAlign_Center);
	KickerText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 14.f, 2.2f), Cyan());
	KickerText->SetJustification(ETextJustify::Center);
	UVerticalBoxSlot* KickerSlot = TitleCol->AddChildToVerticalBox(KickerText);
	KickerSlot->SetHorizontalAlignment(HAlign_Center);
	KickerSlot->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
	AddToCanvas(Root, TitleCol, FAnchors(0.5f, 0.36f), FVector2D(0.5f, 0.5f), FVector2D(0.f, 0.f));
	NameForQa(KickerText, TEXT("cine-title-kicker"));

	// Diegetic Lattice Boot / Calibration Terminal Panel (upper-left safe area so center shot stays open)
	USizeBox* TermSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	TermSize->SetWidthOverride(560.f);
	TerminalBox = TermSize;
	UOverlay* TermOverlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	TermSize->SetContent(TermOverlay);

	UAshfallPaint* TermFrame = MakePaint(FVector2D(560.f, 56.f), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallCinematicWidget* Self = Weak.Get();
		const UAshfallCinematicSubsystem* Cine = Self ? UAshfallCinematicSubsystem::Get(Self->GetWorld()) : nullptr;
		const bool bCrimson = Cine && Cine->ViewState().bCrimsonGlitch;
		const FLinearColor Accent = bCrimson ? Red() : Cyan();
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(12.f, 4.f, 12.f, 4.f), BgPanelDeep(), WithAlpha(Accent, 0.72f), 1.5f, true);
		AshfallDraw::Brackets(C, FVector2f(6.f, 6.f), S - FVector2f(12.f, 12.f), 12.f, 1.5f, WithAlpha(Accent, 0.9f), false);
	});
	TermOverlay->AddChildToOverlay(TermFrame);

	UVerticalBox* TermInner = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* TermInnerSlot = TermOverlay->AddChildToOverlay(TermInner);
	TermInnerSlot->SetPadding(FMargin(22.f, 16.f));
	TermInnerSlot->SetHorizontalAlignment(HAlign_Fill);
	TermInnerSlot->SetVerticalAlignment(VAlign_Center);

	TerminalText = MakeText(FString(), FontPx(EFace::CapsMedium, 13.5f, 0.9f), CyanBright(), true);
	TerminalText->SetWrapTextAt(510.f);
	TermInner->AddChildToVerticalBox(TerminalText);

	PromptText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 12.5f, 0.9f), AmberText(), true);
	PromptText->SetWrapTextAt(510.f);
	UVerticalBoxSlot* PromptSlot = TermInner->AddChildToVerticalBox(PromptText);
	PromptSlot->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
	AddToCanvas(Root, TermSize, FAnchors(0.f, 0.f), FVector2D(0.f, 0.f), FVector2D(48.f, 128.f));
	NameForQa(TerminalText, TEXT("cine-terminal"));
	NameForQa(PromptText, TEXT("cine-prompt"));

	// Upper-right Holographic Comms Portrait for Dr. Lee (inside 2.39:1 safe area)
	DoctorPortrait = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Portraits/T_Portrait_DrLee.T_Portrait_DrLee"));
	PortraitBox = MakePaint(FVector2D(156.f, 194.f), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallCinematicWidget* Self = Weak.Get();
		const UAshfallCinematicSubsystem* Cine = Self ? UAshfallCinematicSubsystem::Get(Self->GetWorld()) : nullptr;
		if (!Self || !Cine || !Cine->IsActive() || !Cine->ViewState().bShowDoctorPortrait) return;
		const FAshfallCinematicViewState& St = Cine->ViewState();
		PaintHoloPortrait(C, S, Self->DoctorPortrait.Get(), TEXT("LATTICE LINK // LIVE"), St.BeatElapsed, St.BeatElapsed < St.BeatDuration - 0.5f ? 0.9f : 0.25f);
	});
	PortraitBox->SetVisibility(ESlateVisibility::Collapsed);
	AddToCanvas(Root, PortraitBox, FAnchors(1.f, 0.f), FVector2D(1.f, 0.f), FVector2D(-48.f, 128.f));
	NameForQa(PortraitBox, TEXT("cine-portrait"));

	// Bottom-third Speaker Plate & Subtitles (over lower letterbox margin / scene)
	USizeBox* SubSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	SubSize->SetWidthOverride(1180.f);
	SubtitleBlock = SubSize;
	UVerticalBox* SubCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	SubSize->SetContent(SubCol);

	UHorizontalBox* Plate = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UAshfallPaint* DiamondMark = MakePaint(FVector2D(12.f, 12.f), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Diamond(C, S * 0.5f, S.X - 2.f, Cyan(), false, 1.5f, true);
		AshfallDraw::Diamond(C, S * 0.5f, S.X * 0.42f, Amber(), true);
	});
	Plate->AddChildToHorizontalBox(DiamondMark)->SetVerticalAlignment(VAlign_Center);
	SpeakerText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 14.f, 1.6f), AmberText());
	UHorizontalBoxSlot* SpkSlot = Plate->AddChildToHorizontalBox(SpeakerText);
	SpkSlot->SetVerticalAlignment(VAlign_Center);
	SpkSlot->SetPadding(FMargin(10.f, 0.f, 0.f, 0.f));
	SubCol->AddChildToVerticalBox(Plate)->SetHorizontalAlignment(HAlign_Center);

	CaptionText = MakeText(FString(), FontPx(EFace::TextMedium, 17.f), White(), true);
	CaptionText->SetWrapTextAt(1080.f);
	CaptionText->SetJustification(ETextJustify::Center);
	UVerticalBoxSlot* CapSlot = SubCol->AddChildToVerticalBox(CaptionText);
	CapSlot->SetHorizontalAlignment(HAlign_Center);
	CapSlot->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));

	ControlsHintText = MakeText(TEXT("[Space] Continue   ·   [Esc] Skip"), FontPx(EFace::CapsMedium, 11.f, 0.8f), WhiteDim());
	ControlsHintText->SetJustification(ETextJustify::Center);
	UVerticalBoxSlot* HintSlot = SubCol->AddChildToVerticalBox(ControlsHintText);
	HintSlot->SetHorizontalAlignment(HAlign_Center);
	HintSlot->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));

	AddToCanvas(Root, SubSize, FAnchors(0.5f, 1.f), FVector2D(0.5f, 1.f), FVector2D(0.f, -22.f));
	NameForQa(SpeakerText, TEXT("cine-speaker"));
	NameForQa(CaptionText, TEXT("cine-caption"));
	NameForQa(ControlsHintText, TEXT("cine-controls"));
}

void UAshfallCinematicWidget::SyncFromSubsystem()
{
	const UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld());
	if (!Cine || !Cine->IsActive())
	{
		SetVisibility(ESlateVisibility::Collapsed);
		return;
	}
	SetVisibility(ESlateVisibility::Visible);
	const FAshfallCinematicViewState& St = Cine->ViewState();

	if (TitleGroup)
	{
		TitleGroup->SetVisibility(St.TitleHeadline.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
		if (KickerText) KickerText->SetText(FText::FromString(St.TitleKicker));
	}

	if (TerminalBox)
	{
		const bool bShowTerm = !St.TerminalLines.IsEmpty() || !St.PromptHint.IsEmpty();
		TerminalBox->SetVisibility(bShowTerm ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		if (bShowTerm && TerminalText)
		{
			// Progressive line reveal across the first 2.8 seconds of the beat
			TArray<FString> Lines;
			St.TerminalLines.ParseIntoArrayLines(Lines, false);
			if (Lines.Num() > 1 && !ReducedMotion())
			{
				const float StepSec = FMath::Min(0.42f, 2.5f / float(Lines.Num()));
				const int32 ShowCount = FMath::Clamp(1 + FMath::FloorToInt(St.BeatElapsed / StepSec), 1, Lines.Num());
				TArray<FString> Visible;
				for (int32 I = 0; I < ShowCount; ++I) Visible.Add(Lines[I]);
				TerminalText->SetText(FText::FromString(FString::Join(Visible, TEXT("\n"))));
			}
			else
			{
				TerminalText->SetText(FText::FromString(St.TerminalLines));
			}
			TerminalText->SetColorAndOpacity(FSlateColor(St.bCrimsonGlitch ? Red() : CyanBright()));
		}
		if (PromptText)
		{
			PromptText->SetVisibility(St.PromptHint.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
			PromptText->SetText(FText::FromString(St.PromptHint));
		}
	}

	if (SpeakerText) SpeakerText->SetText(FText::FromString(St.Speaker.ToUpper()));
	if (CaptionText) CaptionText->SetText(FText::FromString(St.Caption));
	if (PortraitBox)
	{
		PortraitBox->SetVisibility(St.bShowDoctorPortrait && DoctorPortrait ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	}
	if (ControlsHintText)
	{
		const bool bInteractive = St.InteractKind != EAshfallCineInteractKind::None;
		ControlsHintText->SetText(FText::FromString(bInteractive
			? (St.InteractKind == EAshfallCineInteractKind::LatticeTab ? TEXT("[I] / [Space] Calibrate   ·   [Esc] Skip") : TEXT("[F] / [Space] Scan   ·   [Esc] Skip"))
			: TEXT("[Space] Next   ·   [Esc] Skip")));
	}
}

void UAshfallCinematicWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	SyncFromSubsystem();
	if (IsVisible())
	{
		if (APlayerController* PC = GetOwningPlayer())
		{
			if (!HasKeyboardFocus()) SetUserFocus(PC);
		}
	}
}

FReply UAshfallCinematicWidget::NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld());
	if (!Cine || !Cine->IsActive())
	{
		return Super::NativeOnPreviewKeyDown(MyGeometry, InKeyEvent);
	}
	const FKey Key = InKeyEvent.GetKey();
	const EAshfallCineInteractKind Interact = Cine->ViewState().InteractKind;

	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::SystemClose);
		Cine->SkipSequence();
		return FReply::Handled();
	}
	if (Interact == EAshfallCineInteractKind::LatticeTab && (Key == EKeys::I || Key == EKeys::Tab || Key == EKeys::SpaceBar || Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom))
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::SystemSelect);
		Cine->AdvanceBeat();
		return FReply::Handled();
	}
	if (Interact == EAshfallCineInteractKind::LatticeScan && (Key == EKeys::F || Key == EKeys::SpaceBar || Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom))
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::Confirmation);
		Cine->AdvanceBeat();
		return FReply::Handled();
	}
	if (Key == EKeys::SpaceBar || Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::SystemSelect);
		Cine->AdvanceBeat();
		return FReply::Handled();
	}
	return FReply::Handled();
}

FReply UAshfallCinematicWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(GetWorld());
	if (Cine && Cine->IsActive() && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		AshfallInterfaceAudio::Play(this, EAshfallCue::SystemSelect);
		Cine->AdvanceBeat();
		return FReply::Handled();
	}
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}
