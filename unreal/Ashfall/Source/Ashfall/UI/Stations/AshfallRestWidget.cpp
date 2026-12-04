#include "UI/Stations/AshfallRestWidget.h"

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
#include "Engine/World.h"
#include "Game/AshfallSessionSubsystem.h"
#include "World/AshfallTimeSubsystem.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallRestWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

void UAshfallRestWidget::Opened()
{
	Super::Opened();
	ShowNotice(FString());
}

void UAshfallRestWidget::Build(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallRestWidget> Weak(this);
	const float W = LargerText() ? 640.f : 560.f;
	// The bracket on the bunk and its leader to the plate (when the world gives the bunk's screen box).
	UAshfallPaint* Anchor = MakePaint(FVector2D(10.0, 10.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		FVector2D Min, Max;
		const UAshfallRestWidget* Self = Weak.Get();
		if (Self && Self->BunkOnScreen && Self->BunkOnScreen(Min, Max))
		{
			PaintWorldBracket(C, FVector2f(Min), FVector2f(Max), FVector2f(1100.f, 324.f));
		}
	});
	UCanvasPanelSlot* AnchorSlot = Root->AddChildToCanvas(Anchor);
	AnchorSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	AnchorSlot->SetOffsets(FMargin(0.f));

	USizeBox* Plate = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Plate->SetWidthOverride(W);
	AddToCanvas(Root, Plate, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(1100.0, 300.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Plate->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(16.f, 6.f, 16.f, 6.f), BgPanel(), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 12.f, 1.5f, Cyan());
	}))->SetHorizontalAlignment(HAlign_Fill);
	UVerticalBox* Col = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColSlot = Overlay->AddChildToOverlay(Col);
	ColSlot->SetPadding(FMargin(18.f, 18.f, 18.f, 16.f));

	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Head->AddChildToHorizontalBox(MakeIcon(TEXT("bed"), 20.f, Cyan()))->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));
	Head->AddChildToHorizontalBox(MakeText(TEXT("BUNK"), FontPx(EFace::CapsSemiBold, 16.f, 1.2f, false), White()))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* Sub = Head->AddChildToHorizontalBox(MakeText(TEXT("Rest and save"), FontPx(EFace::TextRegular, 12.f, 0.f, false), WhiteDim()));
	Sub->SetVerticalAlignment(VAlign_Center);
	Sub->SetPadding(FMargin(12.f, 2.f, 0.f, 0.f));
	Col->AddChildToVerticalBox(Head);
	Col->AddChildToVerticalBox(MakePaint(FVector2D(W - 36.0, 3.0), [](AshfallDraw::FCtx& C, FVector2f S) { PaintRule(C, FVector2f::ZeroVector, S.X); }))->SetPadding(FMargin(0.f, 8.f, 0.f, 12.f));

	LeadText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f, 0.f, false), White());
	LeadText->SetWrapTextAt(W - 36.f);
	Col->AddChildToVerticalBox(LeadText);
	NameForQa(LeadText, TEXT("rest-text"));
	UTextBlock* Note = MakeText(TEXT("Resting restores your vitality and nano charge and saves your progress. From now on, Continue wakes you here."), FontPx(EFace::TextRegular, 13.f, 0.f, false), White());
	Note->SetWrapTextAt(W - 36.f);
	Col->AddChildToVerticalBox(Note)->SetPadding(FMargin(0.f, 10.f, 0.f, 16.f));

	struct FChoice { const TCHAR* Qa; const TCHAR* Label; const TCHAR* Icon; float Hour; };
	const FChoice Choices[] = {
		{ TEXT("rest-morning"), TEXT("Sleep until morning · 06:30"), TEXT("moon"), Morning },
		{ TEXT("rest-evening"), TEXT("Rest until evening · 18:30"), TEXT("sun"), Evening },
		{ TEXT("rest-short"), TEXT("Rest a while"), TEXT("clock"), -1.f } };
	for (const FChoice& Ch : Choices)
	{
		const float Hour = Ch.Hour;
		UAshfallButton* B = MakeChoiceRow(Ch.Label, Ch.Icon, [Weak, Hour]() { if (Weak.IsValid()) { Weak->Choose(Hour); } }, FVector2D(W - 36.0, 44.0));
		Col->AddChildToVerticalBox(B)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
		NameForQa(B, Ch.Qa);
		if (!MorningButton) { MorningButton = B; }
	}
	Col->AddChildToVerticalBox(MakeNoticeRow(W - 60.f, false))->SetPadding(FMargin(0.f, 2.f, 0.f, 6.f));
	NameForQa(NoticeText, TEXT("rest-notice"));
	Col->AddChildToVerticalBox(MakeHintsWithClose({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") } }, false, TEXT("Close"), TEXT("rest-close")))->SetPadding(FMargin(0.f, 6.f, 0.f, 0.f));
}

void UAshfallRestWidget::Rebuild()
{
	FString Time;
	if (const UWorld* World = GetWorld())
	{
		if (const UAshfallTimeSubsystem* Clock = World->GetSubsystem<UAshfallTimeSubsystem>())
		{
			const float H = Clock->GetHour();
			Time = FString::Printf(TEXT(" It is %02d:%02d."), FMath::FloorToInt(H), FMath::FloorToInt(FMath::Fmod(H, 1.f) * 60.f));
		}
	}
	FString Health;
	if (const UAshfallSessionSubsystem* Session = GetSession())
	{
		float Current = 0.f, Max = 0.f;
		if (Session->GetCore().Hooks.Health && Session->GetCore().Hooks.Health(Current, Max) && Max > 0.f)
		{
			Health = FString::Printf(TEXT(" Vitality %d / %d."), FMath::CeilToInt(Current), FMath::RoundToInt(Max));
		}
	}
	LeadText->SetText(FText::FromString(TEXT("A thin mattress on a welded frame, a blanket that still smells of caravan dust.") + Time + Health));
}

void UAshfallRestWidget::Choose(float Hour)
{
	Cue(EAshfallCue::SystemSelect);
	if (UAshfallSessionSubsystem* Session = GetSession())
	{
		Session->Rest(Hour);
	}
}
