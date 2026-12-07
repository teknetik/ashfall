#include "UI/Stations/AshfallStationWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/TextBlock.h"
#include "Engine/Texture2D.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/AshfallTradeWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallStationWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

void UAshfallStationWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("StationRoot"));
	WidgetTree->RootWidget = RootCanvas;
	Build(RootCanvas);
}

void UAshfallStationWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!IsVisible())
	{
		return;
	}
	if (bRefreshPending)
	{
		bRefreshPending = false;
		Rebuild();
		FillOverlayPaints();
		return;
	}
	if (bFocusPending)
	{
		bFocusPending = false;
		if (UAshfallButton* First = DefaultFocus())
		{
			LastFocused = First;
			First->Focus(GetOwningPlayer());
		}
		return;
	}
	KeepFocus(DefaultFocus());
}

FReply UAshfallStationWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::Gamepad_FaceButton_Right)
	{
		CloseStation();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallStationWidget::CloseStation()
{
	if (UAshfallSessionSubsystem* Session = GetSession())
	{
		Session->CloseModal();
	}
}

void UAshfallStationWidget::ShowNotice(const FString& Text, TOptional<bool> bRefused)
{
	bNoticeRefused = bRefused.IsSet() ? bRefused.GetValue() : AshfallStations::LooksRefused(Text);
	if (NoticeText)
	{
		NoticeText->SetText(FText::FromString(Text));
		NoticeText->SetColorAndOpacity(FSlateColor(bNoticeRefused ? AmberText() : White()));
	}
}

UWidget* UAshfallStationWidget::MakeNoticeRow(float WrapAt, bool bOverScene)
{
	TWeakObjectPtr<UAshfallStationWidget> Weak(this);
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Row->AddChildToHorizontalBox(MakePaint(FVector2D(16.0, 16.0), [Weak, bOverScene](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallStationWidget* Self = Weak.Get();
		if (Self && Self->NoticeText && !Self->NoticeText->GetText().IsEmpty())
		{
			AshfallDraw::Icon(C, Self->bNoticeRefused ? TEXT("warning") : TEXT("info"), FVector2f::ZeroVector, S, Self->bNoticeRefused ? Amber() : Cyan(), bOverScene);
		}
	}))->SetPadding(FMargin(0.f, 1.f, 8.f, 0.f));
	NoticeText = MakeText(FString(), FontPx(EFace::TextMedium, 11.f, 0.f, bOverScene), White());
	NoticeText->SetAutoWrapText(false);
	NoticeText->SetWrapTextAt(WrapAt);
	Row->AddChildToHorizontalBox(NoticeText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	return Row;
}

UAshfallButton* UAshfallStationWidget::MakeStationAction(TFunction<FString()> Label, const FString& KeyCapText, const FString& LeadIcon, bool bPrimary, TFunction<void()> OnClick, FVector2D MinSize)
{
	UAshfallButton* Button = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
	const FSlateFontInfo Font = FontPx(EFace::TextMedium, 13.f, 0.f, false);
	const FString First = Label ? Label() : FString();
	const float CapW = KeyCapText.IsEmpty() ? 0.f : AshfallDraw::KeyCapWidth(KeyCapText, Larger(18.f), Larger(10.f)) + 8.f;
	Button->MinSize = FVector2D(FMath::Max(MinSize.X, double(AshfallDraw::Measure(First, Font).X + CapW + (LeadIcon.IsEmpty() ? 0.f : 22.f) + 32.f)), FMath::Max(MinSize.Y, double(Larger(MinSize.Y > 0 ? MinSize.Y : 38.f))));
	Button->Look = [Label, KeyCapText, LeadIcon, bPrimary, Font](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
	{
		const float F = St.FocusAlpha;
		const bool bOn = St.bEnabled;
		const bool bHot = F > 0.5f || St.bHovered;
		const FLinearColor Fill = bPrimary && bOn ? WithAlpha(CyanDim(), 0.55f) : BgRaised();
		const FLinearColor Edge = bOn ? (bHot || bPrimary ? Cyan() : CyanDim()) : CyanDim();
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(6.f, 0.f, 6.f, 0.f), Fill, Edge, LineRegular);
		C.Layer += 1;
		if (F > 0.01f)
		{
			AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
			AshfallDraw::Brackets(C, FVector2f(-3.f, -3.f), S + FVector2f(6.f, 6.f), 8.f, 1.f, WithAlpha(Cyan(), F), true);
		}
		const FString Text = Label ? Label() : FString();
		const FVector2f TS = AshfallDraw::Measure(Text, Font);
		const float CapH = Larger(18.f);
		const FString DrawnCap = UAshfallWidgetBase::DisplayKeyCap(KeyCapText, UAshfallWidgetBase::IsGamepadActive());
		const float CapW2 = !DrawnCap.IsEmpty() && bOn ? AshfallDraw::KeyCapWidth(DrawnCap, CapH, Larger(10.f)) + 8.f : 0.f;
		const FString Icon = bOn ? LeadIcon : FString(TEXT("lock"));
		const float IconW = Icon.IsEmpty() ? 0.f : 22.f;
		float X = FMath::Max(14.f, (S.X - TS.X - CapW2 - IconW) * 0.5f);
		if (CapW2 > 0.f)
		{
			AshfallDraw::KeyCap(C, DrawnCap, FVector2f(X, (S.Y - CapH) * 0.5f), CapH, bHot ? White() : WhiteDim(), White(), Larger(10.f));
			X += CapW2;
		}
		if (!Icon.IsEmpty())
		{
			AshfallDraw::Icon(C, Icon, FVector2f(X, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), bOn ? (bPrimary ? CyanBright() : Cyan()) : WhiteDim());
			X += IconW;
		}
		AshfallDraw::Text(C, Text, Font, FVector2f(X, (S.Y - TS.Y) * 0.5f), bOn ? White() : WhiteDim());
	};
	Button->OnClicked = MoveTemp(OnClick);
	TWeakObjectPtr<UAshfallWidgetBase> WeakThis(this);
	TWeakObjectPtr<UAshfallButton> WeakButton(Button);
	Button->OnFocused = [WeakThis, WeakButton]() { if (UAshfallStationWidget* Self = Cast<UAshfallStationWidget>(WeakThis.Get())) { Self->RememberFocus(WeakButton.Get()); } };
	return Button;
}

UAshfallButton* UAshfallStationWidget::MakeChoiceRow(const FString& Label, const FString& LeadIcon, TFunction<void()> OnClick, FVector2D MinSize)
{
	UAshfallButton* Button = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
	const FSlateFontInfo Font = FontPx(EFace::TextMedium, 13.f, 0.f, false);
	Button->MinSize = FVector2D(MinSize.X, Larger(MinSize.Y));
	Button->Look = [Label, LeadIcon, Font](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
	{
		const float F = St.FocusAlpha;
		const bool bHot = F > 0.5f || St.bHovered;
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(6.f, 0.f, 6.f, 0.f), bHot ? BgRaised() : BgCell(), bHot ? Cyan() : CyanDim(), LineRegular);
		C.Layer += 1;
		if (F > 0.01f)
		{
			AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
			AshfallDraw::Brackets(C, FVector2f(-3.f, -3.f), S + FVector2f(6.f, 6.f), 8.f, 1.f, WithAlpha(Cyan(), F), true);
		}
		float X = 18.f;
		if (!LeadIcon.IsEmpty())
		{
			AshfallDraw::Icon(C, LeadIcon, FVector2f(X, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), St.bEnabled ? Cyan() : WhiteDim());
			X += 30.f;
		}
		const FVector2f TS = AshfallDraw::Measure(Label, Font);
		AshfallDraw::Text(C, Label, Font, FVector2f(X, (S.Y - TS.Y) * 0.5f), St.bEnabled ? White() : WhiteDim());
	};
	Button->OnClicked = MoveTemp(OnClick);
	TWeakObjectPtr<UAshfallWidgetBase> WeakThis(this);
	TWeakObjectPtr<UAshfallButton> WeakButton(Button);
	Button->OnFocused = [WeakThis, WeakButton]() { if (UAshfallStationWidget* Self = Cast<UAshfallStationWidget>(WeakThis.Get())) { Self->RememberFocus(WeakButton.Get()); } };
	return Button;
}

UWidget* UAshfallStationWidget::MakeHintsWithClose(const TArray<TPair<FString, FString>>& Hints, bool bOverScene, const FString& CloseWord, const FString& CloseQa)
{
	TWeakObjectPtr<UAshfallStationWidget> Weak(this);
	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	if (Hints.Num() > 0)
	{
		Row->AddChildToHorizontalBox(MakeHints(Hints, bOverScene))->SetVerticalAlignment(VAlign_Center);
	}
	UAshfallButton* Close = MakeTextButton(CloseWord, FontPx(EFace::TextRegular, 11.f, 0.f, bOverScene), EAshfallLook::Hint, [Weak]() { if (Weak.IsValid()) { Weak->CloseStation(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	UHorizontalBoxSlot* CloseSlot = Row->AddChildToHorizontalBox(Close);
	CloseSlot->SetVerticalAlignment(VAlign_Center);
	CloseSlot->SetPadding(FMargin(Hints.Num() > 0 ? 8.f : 0.f, 0.f, 0.f, 0.f));
	NameForQa(Close, CloseQa);
	return Row;
}

FString UAshfallStationWidget::IconFor(const FAshfallItemSpec* Spec)
{
	if (!Spec) { return TEXT("misc"); }
	const FString Cat = AshfallStations::Category(*Spec);
	if (Cat == TEXT("Supplies")) { return TEXT("consumables"); }
	if (Cat == TEXT("Equipment")) { return TEXT("equipment"); }
	if (Cat == TEXT("Implants")) { return TEXT("implant"); }
	if (Cat == TEXT("Mods")) { return TEXT("modify"); }
	return TEXT("materials");
}

void UAshfallStationWidget::PaintRule(AshfallDraw::FCtx& C, FVector2f Pos, float Width)
{
	AshfallDraw::Rect(C, Pos + FVector2f(0.f, 1.f), FVector2f(Width, 1.f), CyanDim());
	AshfallDraw::Rect(C, Pos, FVector2f(64.f, 2.f), Cyan());
}

void UAshfallStationWidget::PaintMeter(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Value, const FLinearColor& Fill, bool bTick)
{
	const float V = FMath::Clamp(Value, 0.f, 1.f);
	AshfallDraw::Rect(C, Pos, Size, CyanFaint());
	AshfallDraw::Rect(C, Pos, FVector2f(Size.X * V, Size.Y), Fill);
	if (bTick)
	{
		AshfallDraw::Rect(C, Pos + FVector2f(Size.X * V - 1.f, -3.f), FVector2f(2.f, Size.Y + 6.f), CyanBright());
	}
}

void UAshfallStationWidget::PaintSoftBacking(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Opacity)
{
	AshfallDraw::Texture(C, AshfallDraw::FalloffMatched(AshfallDraw::EFalloff::SoftBacking, Opacity), Pos, Size, WithAlpha(Halo(), 1.f), AshfallDraw::SoftBackingMargin());
}

void UAshfallStationWidget::PaintPackReadout(AshfallDraw::FCtx& C, FVector2f Pos, float Width, const AshfallStations::FPackReadout& R, bool bTitle, bool bOverScene)
{
	const FSlateFontInfo Title = FontPx(EFace::CapsMedium, 12.f, 0.6f, bOverScene);
	const FSlateFontInfo Value = FontPx(EFace::TextMedium, 12.f, 0.f, bOverScene);
	const float Mid = Larger(18.f);
	float X = Pos.X;
	auto Txt = [&](const FString& S, const FSlateFontInfo& F, const FLinearColor& Col)
	{
		const FVector2f TS = AshfallDraw::Measure(S, F);
		AshfallDraw::Text(C, S, F, FVector2f(X, Pos.Y + (Mid - TS.Y) * 0.5f), Col);
		X += TS.X;
	};
	if (bTitle)
	{
		Txt(TEXT("FIELD PACK"), Title, White());
		X += 16.f;
	}
	Txt(R.Slots, FontPx(EFace::CapsMedium, 12.f, 0.4f, bOverScene), R.bSlotsOver ? AmberText() : White());
	X += 16.f;
	AshfallDraw::Icon(C, TEXT("back-pack"), FVector2f(X, Pos.Y + (Mid - 14.f) * 0.5f), FVector2f(14.f, 14.f), Cyan(), bOverScene);
	X += 20.f;
	Txt(R.Pack, Value, R.bPackOver ? AmberText() : White());
	if (!R.bHasCharacter)
	{
		return;
	}
	X += 14.f;
	const float MeterW = FMath::Clamp(Width * 0.12f, 60.f, 92.f);
	PaintMeter(C, FVector2f(X, Pos.Y + Mid * 0.5f - 2.f), FVector2f(MeterW, 4.f), R.PackFill, R.PackFill >= 0.9f ? Amber() : Cyan());
	X += MeterW + 22.f;
	AshfallDraw::Icon(C, TEXT("carry"), FVector2f(X, Pos.Y + (Mid - 14.f) * 0.5f), FVector2f(14.f, 14.f), Cyan(), bOverScene);
	X += 20.f;
	Txt(R.Carry, Value, R.bCarryOver ? AmberText() : White());
}

void UAshfallStationWidget::PaintTile(AshfallDraw::FCtx& C, FVector2f S, UTexture2D* Picture, const FString& FallbackIcon, int32 Count, bool bSelected, float Focus, bool bHovered, bool bLocked, bool bEmpty)
{
	AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), bSelected ? BgRaised() : BgCell(),
		bSelected ? Cyan() : (bHovered ? CyanDim() : WithAlpha(CyanFaint(), 1.f)), bSelected ? LineRegular : LineHairline);
	if (Focus > 0.01f)
	{
		AshfallDraw::Brackets(C, FVector2f(-3.f, -3.f), S + FVector2f(6.f, 6.f), 8.f, 1.5f, WithAlpha(CyanBright(), Focus), true);
	}
	if (bEmpty)
	{
		return;
	}
	const float Side = FMath::Min(S.X, S.Y) - 26.f;
	const FVector2f P((S.X - Side) * 0.5f, (S.Y - Side) * 0.5f - 4.f);
	if (Picture)
	{
		AshfallDraw::Texture(C, Picture, P, FVector2f(Side, Side), FLinearColor::White);
	}
	else
	{
		AshfallDraw::Icon(C, FallbackIcon, P + FVector2f(Side * 0.2f, Side * 0.2f), FVector2f(Side * 0.6f, Side * 0.6f), Cyan());
	}
	if (Count > 0)
	{
		const FSlateFontInfo F = AshfallFonts::Make(EFace::NumSemiBold, Larger(12.f));
		const FString N = FString::FromInt(Count);
		const FVector2f TS = AshfallDraw::Measure(N, F);
		AshfallDraw::Text(C, N, F, FVector2f(S.X - 8.f - TS.X, S.Y - 4.f - TS.Y), White());
	}
	if (bLocked)
	{
		AshfallDraw::Icon(C, TEXT("lock"), FVector2f(6.f, 5.f), FVector2f(12.f, 12.f), AmberText());
	}
}

void UAshfallStationWidget::PaintWorldBracket(AshfallDraw::FCtx& C, FVector2f Min, FVector2f Max, FVector2f LeaderEnd)
{
	AshfallDraw::Brackets(C, Min, Max - Min, 28.f, 1.5f, CyanBright(), true);
	const FVector2f Start(Max.X, FMath::Clamp(LeaderEnd.Y, Min.Y, Max.Y));
	const FVector2f Elbow(Start.X + (LeaderEnd.X - Start.X) * 0.5f, Start.Y);
	AshfallDraw::Lines(C, { Start, Elbow, FVector2f(Elbow.X, LeaderEnd.Y), LeaderEnd }, Cyan(), 1.f, false, true);
	AshfallDraw::Diamond(C, Start, 5.f, CyanBright(), true);
	AshfallDraw::Diamond(C, LeaderEnd, 5.f, CyanBright(), true);
}
