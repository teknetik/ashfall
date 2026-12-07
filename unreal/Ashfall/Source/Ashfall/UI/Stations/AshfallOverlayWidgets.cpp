#include "UI/Stations/AshfallOverlayWidgets.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallOverlayWidgets)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

TFunction<void(const UObject*, const AshfallStations::FAshfallPhotoControls&)> UAshfallPhotoWidget::ApplyCamera;
TFunction<bool(const UObject*, FString&)> UAshfallPhotoWidget::Capture;

// ---------------------------------------------------------------- knock-down card

void UAshfallKnockdownWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(false);
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("KnockdownRoot"));
	WidgetTree->RootWidget = Root;
	TWeakObjectPtr<UAshfallKnockdownWidget> Weak(this);
	UAshfallPaint* Layer = MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S) { if (Weak.IsValid()) { Weak->Paint(C, S); } });
	UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Layer);
	LayerSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	LayerSlot->SetOffsets(FMargin(0.f));
	NameForQa(Layer, TEXT("kd-card"));
}

void UAshfallKnockdownWidget::Show(const AshfallStations::FKnockdown& Down)
{
	const UAshfallSessionSubsystem* Session = GetSession();
	Card = AshfallStations::KnockdownCard(Down, Session ? &Session->GetShop() : nullptr, LargerText());
	ShownAt = FSlateApplication::Get().GetCurrentTime();
	Alpha = 0.f;
	Cue(EAshfallCue::LatticeCritical);
}

bool UAshfallKnockdownWidget::IsShowing() const
{
	return FSlateApplication::Get().GetCurrentTime() - ShownAt < AshfallStations::KnockdownSeconds;
}

void UAshfallKnockdownWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	const float In = Seconds(AshfallTokens::Motion::NoticeIn);
	Alpha = IsShowing() ? (In <= 0.f ? 1.f : FMath::Min(1.f, Alpha + InDeltaTime / In)) : 0.f;
}

void UAshfallKnockdownWidget::Paint(AshfallDraw::FCtx& C, FVector2f S) const
{
	if (Alpha <= 0.f)
	{
		return;
	}
	C.Opacity = Alpha;
	const float W = 380.f;
	const FSlateFontInfo Body = Font(T::Body);
	const FSlateFontInfo Count = Font(T::Count);
	// Height from the content.
	float H = 12.f + 28.f + 6.f + 7.f;
	H += Card.bEmpty ? 26.f : Card.Rows.Num() * 24.f + (Card.More.IsEmpty() ? 0.f : 20.f);
	H += 8.f + 34.f;
	if (!Card.Found.IsEmpty()) { H += 8.f + 34.f; }
	H += 12.f + 4.f + 14.f;
	const FVector2f P(S.X - W - 64.f, 380.f - 6.f * (1.f - Alpha));
	UAshfallStationWidget::PaintSoftBacking(C, P - FVector2f(24.f, 20.f), FVector2f(W + 48.f, H + 40.f), 0.6f);
	C.Layer += 1;
	AshfallDraw::CutFrame(C, P, FVector2f(W, H), FVector4f(20.f, 9.f, 10.f, 26.f), BgPanel(), RedDim(), LinePlate);
	C.Layer += 1;
	float Y = P.Y + 12.f;
	AshfallDraw::Icon(C, TEXT("warning"), FVector2f(P.X + 20.f, Y + 4.f), FVector2f(20.f, 20.f), Red(), true);
	AshfallDraw::Text(C, TEXT("LOST IN THE BERMS"), FontPx(EFace::CapsSemiBold, T::Title.Size, 3.f), FVector2f(P.X + 52.f, Y + 3.f), Red());
	Y += 34.f;
	AshfallDraw::Rect(C, FVector2f(P.X + 20.f, Y), FVector2f(W - 36.f, 1.f), RedDim());
	Y += 11.f;
	if (Card.bEmpty)
	{
		AshfallDraw::Text(C, TEXT("You carried nothing they could take."), Body, FVector2f(P.X + 20.f, Y), White());
		Y += 26.f;
	}
	for (const TPair<int32, FString>& Row : Card.Rows)
	{
		const FString N = FString::FromInt(Row.Key);
		const FSlateFontInfo Num = Font(T::Data);
		const FVector2f NS = AshfallDraw::Measure(N, Num);
		AshfallDraw::Text(C, N, Num, FVector2f(P.X + 20.f + 30.f - NS.X, Y + 2.f), White());
		AshfallDraw::Text(C, TEXT("×"), Body, FVector2f(P.X + 56.f, Y + 2.f), WhiteDim());
		AshfallDraw::Text(C, Row.Value, Body, FVector2f(P.X + 72.f, Y + 2.f), White());
		Y += 24.f;
	}
	if (!Card.More.IsEmpty())
	{
		AshfallDraw::Text(C, Card.More, Count, FVector2f(P.X + 72.f, Y), Grey());
		Y += 20.f;
	}
	auto Para = [&](const FString& Text)
	{
		// Two lines at most at this width.
		Y += 8.f;
		const int32 Cut = Text.Len() > 58 ? Text.Left(58).Find(TEXT(" "), ESearchCase::CaseSensitive, ESearchDir::FromEnd) : -1;
		AshfallDraw::Text(C, Cut > 0 ? Text.Left(Cut) : Text, Count, FVector2f(P.X + 20.f, Y), Grey());
		if (Cut > 0) { AshfallDraw::Text(C, Text.Mid(Cut + 1), Count, FVector2f(P.X + 20.f, Y + 16.f), Grey()); }
		Y += 34.f;
	};
	Para(Card.Kept);
	if (!Card.Found.IsEmpty()) { Para(Card.Found); }
	Y += 12.f;
	const float Left = FMath::Clamp(1.f - float(FSlateApplication::Get().GetCurrentTime() - ShownAt) / AshfallStations::KnockdownSeconds, 0.f, 1.f);
	UAshfallStationWidget::PaintMeter(C, FVector2f(P.X + 20.f, Y), FVector2f(W - 36.f, 4.f), Left, Grey(), false);
}

void UAshfallKnockdownWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetBoolField(TEXT("showing"), IsShowing());
	Out->SetNumberField(TEXT("rows"), Card.Rows.Num());
	Out->SetStringField(TEXT("more"), Card.More);
	Out->SetBoolField(TEXT("empty"), Card.bEmpty);
	Out->SetStringField(TEXT("found"), Card.Found);
}

// ---------------------------------------------------------------- photo mode

void UAshfallPhotoWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("PhotoRoot"));
	WidgetTree->RootWidget = Root;
	TWeakObjectPtr<UAshfallPhotoWidget> Weak(this);
	UAshfallPaint* Layer = MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S) { if (Weak.IsValid()) { Weak->Paint(C, S); } });
	UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Layer);
	LayerSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	LayerSlot->SetOffsets(FMargin(0.f));
	// One invisible control holds keyboard focus so the panel's keys arrive here.
	FocusSink = MakeTextButton(FString(), Font(T::Body), EAshfallLook::Hint, nullptr, FVector2D(1.0, 1.0));
	FocusSink->Look = [](AshfallDraw::FCtx&, FVector2f, const FAshfallButtonState&) {};
	AddToCanvas(Root, FocusSink, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(0.0, 0.0));
	NameForQa(Layer, TEXT("photo-panel"));
}

void UAshfallPhotoWidget::Opened()
{
	Controls.Selected = 0;
	bPanelHidden = false;
	Status = TEXT("Photo mode. The game is paused.");
	if (const UWorld* World = GetWorld())
	{
		if (const UAshfallTimeSubsystem* Clock = World->GetSubsystem<UAshfallTimeSubsystem>())
		{
			Controls.Hour = Clock->GetHour();
		}
	}
	Cue(EAshfallCue::SystemOpen);
}

void UAshfallPhotoWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (IsVisible() && FocusSink && !FocusSink->HasFocus())
	{
		FocusSink->Focus(GetOwningPlayer());
	}
}

void UAshfallPhotoWidget::Applied()
{
	if (UWorld* World = GetWorld())
	{
		if (UAshfallTimeSubsystem* Clock = World->GetSubsystem<UAshfallTimeSubsystem>())
		{
			if (!FMath::IsNearlyEqual(Clock->GetHour(), Controls.Hour, 0.001f))
			{
				Clock->SetHour(Controls.Hour);
			}
		}
	}
	if (ApplyCamera)
	{
		ApplyCamera(this, Controls);
	}
}

void UAshfallPhotoWidget::Adjust(int32 Direction, bool bCoarse)
{
	if (Controls.Adjust(Controls.SelectedRow(), Direction, bCoarse))
	{
		Cue(AshfallStations::FAshfallPhotoControls::IsToggle(Controls.SelectedRow()) ? EAshfallCue::SystemToggle : EAshfallCue::SystemSlider);
		Applied();
	}
}

void UAshfallPhotoWidget::Activate(AshfallStations::EPhotoRow Row)
{
	using AshfallStations::EPhotoRow;
	if (Row == EPhotoRow::Exit)
	{
		Cue(EAshfallCue::SystemClose);
		if (OnExit) { OnExit(); }
		return;
	}
	if (Row == EPhotoRow::Capture)
	{
		FString Path;
		if (Capture && Capture(this, Path))
		{
			Status = TEXT("Saved ") + Path;
			Cue(EAshfallCue::SystemSelect);
		}
		else
		{
			Status = TEXT("Capture failed: the photo camera is not ported yet.");
			Cue(EAshfallCue::Unavailable);
		}
		return;
	}
	if (AshfallStations::FAshfallPhotoControls::IsToggle(Row))
	{
		Controls.Adjust(Row, 1, false);
		Cue(EAshfallCue::SystemToggle);
		Applied();
	}
}

FReply UAshfallPhotoWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	const bool bCoarse = InKeyEvent.IsShiftDown();
	if (Key == EKeys::Escape || Key == EKeys::P) { Activate(AshfallStations::EPhotoRow::Exit); return FReply::Handled(); }
	if (Key == EKeys::Up) { Controls.MoveSelection(-1); Cue(EAshfallCue::SystemMove); return FReply::Handled(); }
	if (Key == EKeys::Down) { Controls.MoveSelection(1); Cue(EAshfallCue::SystemMove); return FReply::Handled(); }
	if (Key == EKeys::Left) { Adjust(-1, bCoarse); return FReply::Handled(); }
	if (Key == EKeys::Right) { Adjust(1, bCoarse); return FReply::Handled(); }
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar) { Activate(Controls.SelectedRow()); return FReply::Handled(); }
	if (Key == EKeys::F12) { Activate(AshfallStations::EPhotoRow::Capture); return FReply::Handled(); }
	if (Key == EKeys::H) { bPanelHidden = !bPanelHidden; return FReply::Handled(); }
	return FReply::Handled();
}

void UAshfallPhotoWidget::Paint(AshfallDraw::FCtx& C, FVector2f S) const
{
	using namespace AshfallStations;
	// Thin frame round the picture (the viewfinder), always.
	AshfallDraw::Brackets(C, FVector2f(32.f, 32.f), S - FVector2f(64.f, 64.f), 40.f, 1.5f, WithAlpha(White(), 0.6f), true);
	if (bPanelHidden)
	{
		return;
	}
	const float W = LargerText() ? 470.f : 400.f;
	const float RowH = Larger(30.f);
	const float H = 70.f + FAshfallPhotoControls::RowCount() * RowH + 64.f;
	const FVector2f P(S.X - W - 72.f, 96.f);
	UAshfallStationWidget::PaintSoftBacking(C, P - FVector2f(28.f, 24.f), FVector2f(W + 56.f, H + 48.f), 0.85f);
	C.Layer += 1;
	AshfallDraw::Text(C, TEXT("PHOTO MODE"), FontPx(EFace::CapsSemiBold, 16.f, 1.2f), P, White());
	AshfallDraw::Text(C, TEXT("GAME PAUSED"), FontPx(EFace::CapsMedium, 10.f, 1.f), P + FVector2f(W - 90.f, 6.f), AmberText());
	UAshfallStationWidget::PaintRule(C, P + FVector2f(0.f, 30.f), W);
	float Y = P.Y + 48.f;
	const FSlateFontInfo LF = FontPx(EFace::TextRegular, 12.f);
	const FSlateFontInfo VF = AshfallFonts::Make(EFace::NumSemiBold, Larger(12.f));
	for (int32 I = 0; I < FAshfallPhotoControls::RowCount(); ++I)
	{
		const EPhotoRow Row = EPhotoRow(I);
		const bool bSel = Controls.Selected == I;
		if (bSel)
		{
			AshfallDraw::Rect(C, FVector2f(P.X - 8.f, Y), FVector2f(W + 16.f, RowH - 2.f), BgRaised());
			AshfallDraw::Rect(C, FVector2f(P.X - 8.f, Y + (RowH - 18.f) * 0.5f), FVector2f(LineFocus, 18.f), CyanBright());
		}
		const FString Label = FAshfallPhotoControls::Label(Row);
		const FVector2f LS = AshfallDraw::Measure(Label, LF);
		AshfallDraw::Text(C, Label, LF, FVector2f(P.X + 6.f, Y + (RowH - LS.Y) * 0.5f), bSel ? White() : WhiteDim());
		if (FAshfallPhotoControls::IsSlider(Row))
		{
			UAshfallStationWidget::PaintMeter(C, FVector2f(P.X + 150.f, Y + RowH * 0.5f - 2.f), FVector2f(W - 240.f, 4.f), Controls.Fraction(Row), bSel ? Cyan() : CyanDim(), bSel);
		}
		const FString Value = Controls.Value(Row);
		const FVector2f VS = AshfallDraw::Measure(Value, VF);
		AshfallDraw::Text(C, Value, VF, FVector2f(P.X + W - VS.X, Y + (RowH - VS.Y) * 0.5f), bSel ? White() : WhiteDim());
		Y += RowH;
	}
	Y += 10.f;
	AshfallDraw::Text(C, Status, FontPx(EFace::TextMedium, 11.f), FVector2f(P.X, Y), Status.StartsWith(TEXT("Capture failed")) ? AmberText() : White());
	PaintHints(C, FVector2f(64.f, S.Y - 64.f), { { TEXT("↑ ↓"), TEXT("Choose") }, { TEXT("← →"), TEXT("Adjust") }, { TEXT("Enter"), TEXT("Toggle") }, { TEXT("O"), TEXT("Orbit") }, { TEXT("Alt"), TEXT("Cursor") }, { TEXT("H"), TEXT("Hide panel") }, { TEXT("F12"), TEXT("Capture") }, { TEXT("Esc"), TEXT("Exit") } }, true, 10.f, 11.f, 18.f);
}

void UAshfallPhotoWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetNumberField(TEXT("selected"), Controls.Selected);
	Out->SetNumberField(TEXT("fieldOfView"), Controls.FieldOfView);
	Out->SetNumberField(TEXT("hour"), Controls.Hour);
	Out->SetBoolField(TEXT("hudVisible"), Controls.bHudVisible);
	Out->SetBoolField(TEXT("panelHidden"), bPanelHidden);
	Out->SetStringField(TEXT("status"), Status);
}
