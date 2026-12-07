#include "UI/Stations/AshfallGridWidget.h"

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
#include "Dom/JsonObject.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallGridWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

TFunction<bool(const UObject*, const FString&, FString&)> UAshfallGridWidget::FastTravel;
TFunction<FString(const UObject*)> UAshfallGridWidget::CombatBlock;

namespace AshfallGrid
{
	constexpr float FrameW = 980.f, FrameH = 590.f;

	/** Unity ArcSegments: a column of blocks along an arc beside the frame, filled from the bottom with the signal. */
	void Arc(AshfallDraw::FCtx& C, FVector2f Centre, float Radius, bool bLeft, float Value)
	{
		const int32 Blocks = 18;
		for (int32 I = 0; I < Blocks; ++I)
		{
			const float A = FMath::DegreesToRadians(-38.f + 76.f * (I + 0.5f) / Blocks);
			const float Sx = bLeft ? -1.f : 1.f;
			const FVector2f Dir(Sx * FMath::Cos(A), FMath::Sin(A));
			const FVector2f P0 = Centre + Dir * Radius, P1 = Centre + Dir * (Radius + 14.f);
			const bool bOn = (Blocks - 1 - I) < FMath::RoundToInt(Value * Blocks);
			AshfallDraw::Line(C, P0, P1, bOn ? Cyan() : WithAlpha(CyanFaint(), 1.f), 5.f, true);
		}
		const FVector2f Top = Centre + FVector2f((bLeft ? -1.f : 1.f) * FMath::Cos(FMath::DegreesToRadians(-42.f)), FMath::Sin(FMath::DegreesToRadians(-42.f))) * (Radius - 8.f);
		const FVector2f Bot = Centre + FVector2f((bLeft ? -1.f : 1.f) * FMath::Cos(FMath::DegreesToRadians(42.f)), FMath::Sin(FMath::DegreesToRadians(42.f))) * (Radius - 8.f);
		TArray<FVector2f> Pts;
		for (int32 I = 0; I <= 24; ++I)
		{
			const float A = FMath::DegreesToRadians(-42.f + 84.f * I / 24.f);
			Pts.Add(Centre + FVector2f((bLeft ? -1.f : 1.f) * FMath::Cos(A), FMath::Sin(A)) * (Radius - 8.f));
		}
		AshfallDraw::Lines(C, Pts, CyanDim(), 1.5f, false, true);
		AshfallDraw::Diamond(C, Top, 5.f, Cyan(), true);
		AshfallDraw::Diamond(C, Bot, 5.f, Cyan(), true);
	}
}

void UAshfallGridWidget::Opened()
{
	Super::Opened();
	if (UAshfallSessionSubsystem* Session = GetSession())
	{
		const FAshfallSessionCore& Core = Session->GetCore();
		GridModel.Open(Core.Catalog().Destinations, Core.UnlockedTerminals, Core.Catalog().TransitionSeconds);
		Session->GetCore().Notify(TEXT("Signal acquired. Opening the sector lattice."), TEXT("Lattice Jack"));
	}
	bWasReady = false;
	ShowNotice(FString());
	Cue(EAshfallCue::LatticeOpen);
}

void UAshfallGridWidget::CloseStation()
{
	if (!GridModel.PendingTravel().IsEmpty())
	{
		GridModel.CancelTravel();
		Refresh();
		return;
	}
	if (OnClose)
	{
		OnClose();
	}
}

void UAshfallGridWidget::Build(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallGridWidget> Weak(this);
	const float W = LargerText() ? 1080.f : AshfallGrid::FrameW;
	UAshfallPaint* Arcs = MakePaint(FVector2D(10.0, 10.0), [Weak, W](AshfallDraw::FCtx& C, FVector2f S)
	{
		const float V = Weak.IsValid() ? Weak->GridModel.Progress() : 0.f;
		const FVector2f Centre(S.X * 0.5f, 545.f);
		AshfallGrid::Arc(C, Centre, W * 0.5f + 40.f, false, V);
		AshfallGrid::Arc(C, Centre, W * 0.5f + 40.f, true, V);
	});
	UCanvasPanelSlot* ArcSlot = Root->AddChildToCanvas(Arcs);
	ArcSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	ArcSlot->SetOffsets(FMargin(0.f));

	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(W);
	Frame->SetMinDesiredHeight(AshfallGrid::FrameH);
	AddToCanvas(Root, Frame, FAnchors(0.5f, 0.f), FVector2D(0.5, 0.0), FVector2D(0.0, 250.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(14.f, 8.f, 14.f, 0.f), BgPanelDeep(), WithAlpha(Cyan(), 0.75f), LineRegular);
		C.Layer += 1;
		AshfallDraw::Lines(C, { FVector2f(14.f, -1.f), FVector2f(420.f, -1.f), FVector2f(428.f, 4.f) }, WithAlpha(Cyan(), 0.9f), 1.5f);
		AshfallDraw::Rect(C, FVector2f(34.f, S.Y - 50.f), FVector2f(S.X - 68.f, 1.f), WithAlpha(CyanFaint(), 0.7f));
	}))->SetHorizontalAlignment(HAlign_Fill);
	UVerticalBox* Col = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColSlot = Overlay->AddChildToOverlay(Col);
	ColSlot->SetPadding(FMargin(34.f, 20.f, 34.f, 12.f));

	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Head->AddChildToHorizontalBox(MakeIcon(TEXT("terminal"), 24.f, Cyan()))->SetPadding(FMargin(0.f, 0.f, 14.f, 0.f));
	UVerticalBox* Sign = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Sign->AddChildToVerticalBox(MakeText(TEXT("SECTOR LATTICE"), FontPx(EFace::CapsSemiBold, 16.f, 1.f), White()));
	Sign->AddChildToVerticalBox(MakeText(TEXT("Lattice Jack · Athen Hill uplink"), Font(T::Body), WhiteDim()))->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	Head->AddChildToHorizontalBox(Sign)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint, [Weak]() { if (Weak.IsValid()) { Weak->CloseStation(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Head->AddChildToHorizontalBox(CloseButton)->SetVerticalAlignment(VAlign_Top);
	NameForQa(CloseButton, TEXT("grid-close"));
	Col->AddChildToVerticalBox(Head)->SetPadding(FMargin(0.f, 0.f, 0.f, 18.f));

	UHorizontalBox* Status = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Status->AddChildToHorizontalBox(MakePaint(FVector2D(18.0, 18.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const bool bLinked = Weak.IsValid() && !Weak->GridModel.Linked().IsEmpty();
		AshfallDraw::Icon(C, bLinked ? TEXT("check") : TEXT("link"), FVector2f::ZeroVector, S, bLinked ? Mint() : Cyan());
	}))->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
	StatusText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f), White());
	Status->AddChildToHorizontalBox(StatusText)->SetVerticalAlignment(VAlign_Center);
	Col->AddChildToVerticalBox(Status);
	NameForQa(StatusText, TEXT("grid-status"));
	Col->AddChildToVerticalBox(MakePaint(FVector2D(W - 68.0, 6.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		PaintMeter(C, FVector2f(0.f, 1.f), FVector2f(S.X, 3.f), Weak.IsValid() ? Weak->GridModel.Progress() : 0.f, Cyan());
	}))->SetPadding(FMargin(0.f, 12.f, 0.f, 18.f));

	Nodes = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Col->AddChildToVerticalBox(Nodes);

	UHorizontalBox* Info = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Info->AddChildToHorizontalBox(MakeIcon(TEXT("info"), 16.f, Cyan()))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	InfoText = MakeText(TEXT("This city slice ends at the uplink."), FontPx(EFace::TextMedium, 12.f), White());
	Info->AddChildToHorizontalBox(InfoText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	ConfirmButton = MakeStationAction([]() { return FString(TEXT("Travel")); }, TEXT("Enter"), TEXT("waypoint"), true, [Weak]() { if (Weak.IsValid()) { Weak->Confirm(); } }, FVector2D(150.0, 34.0));
	Info->AddChildToHorizontalBox(ConfirmButton)->SetVerticalAlignment(VAlign_Center);
	NameForQa(ConfirmButton, TEXT("grid-travel"));
	NameForQa(InfoText, TEXT("grid-info"));
	Col->AddChildToVerticalBox(Info)->SetPadding(FMargin(0.f, 10.f, 0.f, 14.f));
	Col->AddChildToVerticalBox(MakeNoticeRow(W - 100.f, false))->SetPadding(FMargin(0.f, 0.f, 0.f, 18.f));
	NameForQa(NoticeText, TEXT("grid-notice"));
	UHorizontalBox* Foot = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Foot->AddChildToHorizontalBox(MakeText(TEXT("WARD / TIR"), FontPx(EFace::CapsMedium, 10.f, 1.f), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Foot->AddChildToHorizontalBox(MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Confirm") } }, false));
	Col->AddChildToVerticalBox(Foot);
}

UAshfallButton* UAshfallGridWidget::DefaultFocus() const
{
	if (!GridModel.PendingTravel().IsEmpty() && ConfirmButton)
	{
		return ConfirmButton.Get();
	}
	for (const TObjectPtr<UAshfallButton>& B : NodeButtons)
	{
		if (B && B->GetIsEnabled())
		{
			return B.Get();
		}
	}
	return CloseButton.Get();
}

void UAshfallGridWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!IsVisible())
	{
		return;
	}
	GridModel.Tick(InDeltaTime);
	GridModel.SetCombatBlock(CombatBlock ? CombatBlock(this) : FString());
	if (GridModel.Ready() != bWasReady)
	{
		bWasReady = GridModel.Ready();
		bFocusPending = true;
		Refresh();
	}
}

void UAshfallGridWidget::Rebuild()
{
	TWeakObjectPtr<UAshfallGridWidget> Weak(this);
	const bool bReady = GridModel.Ready();
	StatusText->SetText(FText::FromString(!bReady ? FString(TEXT("Acquiring the sector signal…")) : (GridModel.Linked().IsEmpty() ? FString(TEXT("Select a destination to establish a link.")) : FString(TEXT("Link established. Your position in Athen Hill is unchanged.")))));
	if (NodeButtons.Num() != GridModel.Nodes().Num())
	{
		Nodes->ClearChildren();
		NodeButtons.Reset();
		ForgetQaNames(TEXT("node"));
		const float W = (LargerText() ? 1080.f : AshfallGrid::FrameW) - 68.f;
		for (int32 I = 0; I < GridModel.Nodes().Num(); ++I)
		{
			const int32 Index = I;
			UAshfallButton* B = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
			B->MinSize = FVector2D(W, Larger(84.f));
			B->Look = [Weak, Index](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
			{
				const UAshfallGridWidget* Self = Weak.Get();
				if (!Self || !Self->GridModel.Nodes().IsValidIndex(Index)) { return; }
				const AshfallStations::FGridNode& N = Self->GridModel.Nodes()[Index];
				const bool bLinked = !N.bUnavailable && Self->GridModel.Linked() == N.Id;
				const bool bPending = N.bFastTravel && Self->GridModel.PendingTravel() == N.TerminalId;
				const float F = St.FocusAlpha;
				const FLinearColor Edge = N.bUnavailable ? CyanDim() : (bLinked || bPending ? Mint() : (F > 0.5f || St.bHovered ? Cyan() : CyanDim()));
				AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 8.f, 0.f, 8.f), bLinked || F > 0.5f ? BgRaised() : BgCell(), Edge, LineRegular);
				C.Layer += 1;
				if (F > 0.01f)
				{
					AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 24.f) * 0.5f), FVector2f(LineFocus, 24.f), WithAlpha(CyanBright(), F));
					AshfallDraw::Brackets(C, FVector2f(-3.f, -3.f), S + FVector2f(6.f, 6.f), 10.f, 1.f, WithAlpha(Cyan(), F), true);
				}
				AshfallDraw::Icon(C, N.bUnavailable ? TEXT("lock") : TEXT("waypoint"), FVector2f(22.f, (S.Y - 20.f) * 0.5f), FVector2f(20.f, 20.f), N.bUnavailable ? WhiteDim() : (bLinked ? Mint() : Cyan()));
				const FSlateFontInfo NameFont = FontPx(EFace::CapsSemiBold, 14.f, 0.8f, false);
				const FSlateFontInfo DescFont = FontPx(EFace::TextRegular, 13.f, 0.f, false);
				const FString Name = N.Name.ToUpper();
				const FVector2f NS = AshfallDraw::Measure(Name, NameFont), DS = AshfallDraw::Measure(N.Description, DescFont);
				const float Top = (S.Y - NS.Y - DS.Y - 4.f) * 0.5f;
				AshfallDraw::Text(C, Name, NameFont, FVector2f((S.X - NS.X) * 0.5f, Top), N.bUnavailable ? WhiteDim() : White());
				AshfallDraw::Text(C, N.Description, DescFont, FVector2f((S.X - DS.X) * 0.5f, Top + NS.Y + 4.f), N.bUnavailable ? Grey() : WhiteDim());
				if (bLinked)
				{
					AshfallDraw::Icon(C, TEXT("check"), FVector2f(S.X - 40.f, (S.Y - 18.f) * 0.5f), FVector2f(18.f, 18.f), Mint());
				}
				if (N.bUnavailable && !N.Reason.IsEmpty())
				{
					const FSlateFontInfo RF = FontPx(EFace::TextMedium, 11.f, 0.f, false);
					const FVector2f RS = AshfallDraw::Measure(N.Reason, RF);
					AshfallDraw::Icon(C, TEXT("lock"), FVector2f(S.X - RS.X - 44.f, S.Y - RS.Y - 8.f), FVector2f(14.f, 14.f), AmberText());
					AshfallDraw::Text(C, N.Reason, RF, FVector2f(S.X - RS.X - 24.f, S.Y - RS.Y - 8.f), AmberText());
				}
			};
			B->OnClicked = [Weak, Index]() { if (Weak.IsValid()) { Weak->SelectNode(Index); } };
			TWeakObjectPtr<UAshfallButton> WeakB(B);
			B->OnFocused = [Weak, WeakB]() { if (Weak.IsValid()) { Weak->RememberFocus(WeakB.Get()); } };
			Nodes->AddChildToVerticalBox(B)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
			NodeButtons.Add(B);
			NameForQa(B, FString::Printf(TEXT("node%d"), I));
		}
	}
	for (int32 I = 0; I < NodeButtons.Num(); ++I)
	{
		const AshfallStations::FGridNode& N = GridModel.Nodes()[I];
		NodeButtons[I]->SetIsEnabled(bReady && !N.bUnavailable);
	}
	const bool bPending = !GridModel.PendingTravel().IsEmpty();
	ConfirmButton->SetVisibility(bPending ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	FString Info = !GridModel.Linked().IsEmpty() ? FString(TEXT("Your position in Athen Hill is unchanged.")) : FString(TEXT("This city slice ends at the uplink."));
	if (bPending)
	{
		for (const AshfallStations::FGridNode& N : GridModel.Nodes())
		{
			if (N.TerminalId == GridModel.PendingTravel()) { Info = FString::Printf(TEXT("Travel to %s? Enter travels, Esc goes back."), *N.Name); }
		}
	}
	InfoText->SetText(FText::FromString(Info));
}

void UAshfallGridWidget::SelectNode(int32 Index)
{
	FString Notice;
	const AshfallStations::FAshfallSectorGrid::ESelect R = GridModel.Select(Index, Notice);
	switch (R)
	{
	case AshfallStations::FAshfallSectorGrid::ESelect::Linked:
		Cue(EAshfallCue::LatticeWaypoint);
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			// Unity GameSession.SelectDestination: the city visit's "Use the Lattice Jack" and the saved destination.
			FAshfallSessionCore& Core = Session->GetCore();
			Core.bLinked = true;
			Core.SelectedDestination = GridModel.Linked();
			Core.MarkDirty();
			Core.Notify(Notice, TEXT("Lattice Jack"));
		}
		ShowNotice(Notice + TEXT(" Your position in Athen Hill is unchanged."), false);
		break;
	case AshfallStations::FAshfallSectorGrid::ESelect::ConfirmTravel:
		Cue(EAshfallCue::SystemSelect);
		ShowNotice(FString());
		bFocusPending = true;
		break;
	case AshfallStations::FAshfallSectorGrid::ESelect::Unavailable:
		Cue(EAshfallCue::Unavailable);
		ShowNotice(Notice, true);
		break;
	default:
		return;
	}
	Refresh();
}

void UAshfallGridWidget::Confirm()
{
	const FString Terminal = GridModel.ConfirmTravel();
	if (Terminal.IsEmpty())
	{
		return;
	}
	FString Why;
	if (FastTravel && FastTravel(this, Terminal, Why))
	{
		Cue(EAshfallCue::LatticeWaypoint);
		if (OnClose) { OnClose(); }
		return;
	}
	Cue(EAshfallCue::Unavailable);
	ShowNotice(Why.IsEmpty() ? FString(TEXT("The relay does not answer: fast travel is not connected in this build yet.")) : Why, true);
	bFocusPending = true;
	Refresh();
}

FReply UAshfallGridWidget::NativeOnPreviewKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Enter && !InKeyEvent.IsRepeat() && !GridModel.PendingTravel().IsEmpty())
	{
		Confirm();
		return FReply::Handled();
	}
	return Super::NativeOnPreviewKeyDown(InGeometry, InKeyEvent);
}

FReply UAshfallGridWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if ((InKeyEvent.GetKey() == EKeys::Enter || InKeyEvent.GetKey() == EKeys::Gamepad_FaceButton_Bottom) && !GridModel.PendingTravel().IsEmpty() && !(ConfirmButton && ConfirmButton->HasFocus()))
	{
		Confirm();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallGridWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetNumberField(TEXT("progress"), GridModel.Progress());
	Out->SetStringField(TEXT("linked"), GridModel.Linked());
	Out->SetStringField(TEXT("pendingTravel"), GridModel.PendingTravel());
	Out->SetNumberField(TEXT("nodes"), GridModel.Nodes().Num());
}
