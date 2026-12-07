#include "UI/Anchor/AshfallAnchorJournalApp.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ScrollBox.h"
#include "Components/TextBlock.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "UI/Anchor/AshfallAnchorCells.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorJournalApp)

using namespace AshfallStyle;
namespace R = AshfallAnchorRules;

namespace AshfallJournalPage
{
	constexpr float ListW = 270.f, DetailX = 284.f, Top = 34.f, RowH = 40.f;
	const FString Prefix = TEXT("mission-");
}

void UAshfallAnchorJournalApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace AshfallJournalPage;
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorJournalApp> Weak(this);
	Cells = WidgetTree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
	Place(Canvas, Cells, FVector2D::ZeroVector, FVector2D(BodyW, BodyH));
	SAshfallAnchorCells& S = Cells->Get();
	S.Desired = FVector2D(BodyW, BodyH);
	S.RowStep = RowH + 4.f;
	S.ScrollRect = FBox2f(FVector2f(0.f, Top + 22.f), FVector2f(ListW - 8.f, BodyH - 4.f));
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Size) { if (Weak.IsValid()) Weak->Paint(C, Size); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id) { if (Weak.IsValid()) { Weak->Selected = Id.Mid(Prefix.Len()); Weak->Cells->Get().Selected = Id; Weak->UpdateDetail(); } };
	S.OnFocusCell = [Weak](const FString& Id) { if (Weak.IsValid()) { Weak->Selected = Id.Mid(Prefix.Len()); Weak->Cells->Get().Selected = Id; Weak->UpdateDetail(); Weak->Cue(EAshfallCue::AnchorHover); } };
	S.OnActivate = [Weak](const FString& Id) { if (Weak.IsValid()) Weak->Track(Id.Mid(Prefix.Len())); };
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K)
	{
		if (K.GetKey() == EKeys::T && Weak.IsValid())
		{
			Weak->Track(Id.Mid(Prefix.Len()));
			return true;
		}
		return false;
	};
	static const TCHAR* Names[] = { TEXT("MISSIONS"), TEXT("WARD NOTES") };
	static const TCHAR* Ids[] = { TEXT("journal-tab-missions"), TEXT("journal-tab-notes") };
	float X = 0.f;
	for (int32 I = 0; I < 2; ++I)
	{
		const FString Label = Names[I];
		UAshfallButton* B = Chip(Label, [Weak, I]() { if (Weak.IsValid()) { Weak->Cue(EAshfallCue::AnchorSelect); Weak->ShowTab(I); } }, Ids[I]);
		B->Look = [Weak, I, Label](AshfallDraw::FCtx& C, FVector2f Sz, const FAshfallButtonState& St)
		{
			const bool bOn = Weak.IsValid() && Weak->Tab == I;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Sz, FVector4f(4.f, 0.f, 4.f, 0.f), bOn ? WithAlpha(CyanFaint(), 0.7f) : BgCell(),
				St.FocusAlpha > 0.01f ? White() : (bOn ? Cyan() : WithAlpha(CyanDim(), St.bHovered ? 0.9f : 0.5f)), St.FocusAlpha > 0.01f ? 2.f : 1.f); C.Layer += 1;
			const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false);
			const FVector2f TS = AshfallDraw::Measure(Label, F);
			AshfallDraw::Text(C, Label, F, (Sz - TS) * 0.5f, bOn ? White() : WhiteDim());
		};
		B->MinSize = FVector2D(AshfallDraw::Measure(Label, FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false)).X + 28.f, 26.0);
		Place(Canvas, B, FVector2D(X, 0.0), B->MinSize);
		X += B->MinSize.X + 8.f;
		Tabs.Add(B);
	}
	TrackButton = Chip(TEXT("TRACK"), [Weak]() { if (Weak.IsValid()) Weak->Track(Weak->Selected); }, TEXT("journal-track"), 74.f);
	UCanvasPanelSlot* TS = Canvas->AddChildToCanvas(TrackButton);
	TS->SetAutoSize(true);
	TS->SetAlignment(FVector2D(1.0, 0.0));
	TS->SetPosition(FVector2D(BodyW - 10.0, Top + 6.0));
	Briefing = MakeText(FString(), FontPx(EFace::TextRegular, 14.f, 0.f, false), White());
	Briefing->SetWrapTextAt(BodyW - DetailX - 24.f);
	Place(Canvas, Briefing, FVector2D(DetailX + 12.0, Top + 66.0), FVector2D(BodyW - DetailX - 20.f, 80.0));
	NameForQa(Briefing, TEXT("journal-briefing"));
	NotesScroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	NotesScroll->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	Place(Canvas, NotesScroll, FVector2D(12.0, Top + 10.0), FVector2D(BodyW - 24.f, BodyH - Top - 18.f));
	Notes = MakeText(FString(), FontPx(EFace::TextRegular, 14.f, 0.f, false), White());
	Notes->SetAutoWrapText(true);
	Notes->SetWrapTextAt(BodyW - 36.f);
	NotesScroll->AddChild(Notes);
	NotesScroll->SetVisibility(ESlateVisibility::Collapsed);
	NameForQa(Notes, TEXT("journal-notes"));
	NameForQa(Cells, TEXT("journal-list"));
}

void UAshfallAnchorJournalApp::ShowTab(int32 InTab)
{
	Tab = FMath::Clamp(InTab, 0, 1);
	Refresh();
}

void UAshfallAnchorJournalApp::Track(const FString& MissionId)
{
	FAshfallSessionCore* C = Core();
	FAshfallQuestJournal* J = C ? C->Journal() : nullptr;
	if (!J || MissionId.IsEmpty())
	{
		return;
	}
	const FAshfallMission* M = J->Find(MissionId);
	if (M && J->Track(MissionId))
	{
		C->MarkDirty();
		Cue(EAshfallCue::LatticeWaypoint);
		Say(FString::Printf(TEXT("Tracking %s."), *M->Title));
	}
	else
	{
		Cue(EAshfallCue::AnchorError);
		Say(M && !M->IsActive() ? FString(TEXT("A completed mission cannot be tracked.")) : FString(TEXT("Nothing to track.")), true);
	}
	Refresh();
}

void UAshfallAnchorJournalApp::TickApp(float Dt)
{
	const double Now = FPlatformTime::Seconds();
	if (Now < NextCheck)
	{
		return;
	}
	NextCheck = Now + 0.25;
	const FAshfallSessionCore* C = Core();
	if (C && C->GetLogRevision() != LogRevision)
	{
		Refresh();
	}
}

void UAshfallAnchorJournalApp::Refresh()
{
	using namespace AshfallJournalPage;
	const FAshfallSessionCore* C = Core();
	const FAshfallQuestJournal* J = C ? C->Journal() : nullptr;
	if (!J || !Cells)
	{
		return;
	}
	LogRevision = C->GetLogRevision();
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	const bool bMissions = Tab == 0;
	if (NotesScroll) NotesScroll->SetVisibility(bMissions ? ESlateVisibility::Collapsed : ESlateVisibility::Visible);
	Briefing->SetVisibility(bMissions ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	TrackButton->SetVisibility(bMissions ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	if (!bMissions)
	{
		TArray<FString> Lines = C->GetLog();
		Algo::Reverse(Lines);
		Notes->SetText(FText::FromString(Lines.Num() > 0 ? FString::Join(Lines, TEXT("\n")) : FString(TEXT("Nothing noted yet."))));
		if (NotesScroll) NotesScroll->ScrollToStart();
		S.Selected.Reset();
		return;
	}
	// Active first, then completed, each in journal order (with a heading gap between the groups).
	float Y = 0.f;
	bool bCompletedHead = false;
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (const FAshfallMission& M : J->Missions())
		{
			if (M.IsActive() != (Pass == 0))
			{
				continue;
			}
			if (Pass == 1 && !bCompletedHead)
			{
				bCompletedHead = true;
				Y += 22.f;
			}
			FAshfallCell Row;
			Row.Id = Prefix + M.Id;
			Row.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(ListW - 12.f, Y + RowH));
			Row.bScrolls = true;
			S.Cells.Add(Row);
			Y += RowH + 4.f;
		}
	}
	S.ScrollContent = Y;
	S.ScrollY = R::ClampScroll(S.ScrollY, S.ScrollContent, S.ScrollRect.GetSize().Y);
	if (Selected.IsEmpty() || !J->Find(Selected))
	{
		Selected = !J->TrackedId().IsEmpty() ? J->TrackedId() : (J->Missions().Num() > 0 ? J->Missions()[0].Id : FString());
	}
	S.Selected = Prefix + Selected;
	UpdateDetail();
}

void UAshfallAnchorJournalApp::UpdateDetail()
{
	const FAshfallSessionCore* C = Core();
	const FAshfallQuestJournal* J = C ? C->Journal() : nullptr;
	const FAshfallMission* M = J ? J->Find(Selected) : nullptr;
	FString Text = M ? M->Summary : FString(TEXT("No missions yet."));
	Briefing->SetText(FText::FromString(Text));
	const bool bTracked = M && J->TrackedId() == M->Id;
	TrackButton->SetVisibility(Tab == 0 && M && M->IsActive() && !bTracked ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	// The briefing's measured height places the objectives under it.
	const FVector2f TS = AshfallDraw::Measure(Text, FontPx(EFace::TextRegular, 14.f, 0.f, false));
	const float WrapW = UAshfallAnchorApp::BodyW - AshfallJournalPage::DetailX - 24.f;
	BriefingHeight = FMath::Min(80.f, FMath::Max(1.f, FMath::CeilToFloat(TS.X / FMath::Max(1.f, WrapW) + 0.15f)) * (TS.Y + 1.f));
}

void UAshfallAnchorJournalApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	using namespace AshfallJournalPage;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallQuestJournal* J = Core ? Core->Journal() : nullptr;
	if (!J)
	{
		return;
	}
	const FSlateFontInfo Small = FontPx(EFace::CapsSemiBold, 12.f, 0.4f, false);
	if (Tab == 1)
	{
		Section(C, FVector2f(0.f, Top), FVector2f(Size.X, BodyH - Top));
		return;
	}
	Section(C, FVector2f(-4.f, Top), FVector2f(ListW + 4.f, BodyH - Top));
	AshfallDraw::Text(C, TEXT("ACTIVE"), Small, FVector2f(6.f, Top + 4.f), Cyan());
	// The COMPLETED heading where the group starts (scrolled with the list).
	const SAshfallAnchorCells* S = Cells ? Cells->GetSlate().Get() : nullptr;
	if (S)
	{
		for (const FAshfallCell& Cell : S->Cells)
		{
			const FAshfallMission* M = J->Find(Cell.Id.Mid(Prefix.Len()));
			if (M && !M->IsActive())
			{
				const float Yh = S->ScrollRect.Min.Y + Cell.Rect.Min.Y - S->ScrollY - 18.f;
				if (Yh > Top + 18.f && Yh < BodyH - 14.f)
				{
					AshfallDraw::Text(C, TEXT("COMPLETED"), Small, FVector2f(6.f, Yh), Grey());
				}
				break;
			}
		}
	}
	Section(C, FVector2f(DetailX, Top), FVector2f(Size.X - DetailX, BodyH - Top));
	const FAshfallMission* M = J->Find(Selected);
	if (!M)
	{
		return;
	}
	const FVector2f P(DetailX + 12.f, Top + 8.f);
	AshfallDraw::Text(C, M->Title.ToUpper(), FontPx(EFace::CapsSemiBold, 20.f, 0.3f, false), P, White());
	if (J->TrackedId() == M->Id)
	{
		const FString Tag = TEXT("TRACKED");
		const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 12.f, 0.4f, false);
		const float W = AshfallDraw::Measure(Tag, F).X + 30.f;
		const FVector2f At(Size.X - 12.f - W, Top + 8.f);
		AshfallDraw::CutFrame(C, At, FVector2f(W, 22.f), FVector4f(0.f, 0.f, 0.f, 0.f), WithAlpha(AmberDim(), 0.25f), Amber(), 1.f); C.Layer += 1;
		AshfallDraw::Diamond(C, At + FVector2f(11.f, 11.f), 9.f, Amber(), false, 1.5f);
		AshfallDraw::Text(C, Tag, F, At + FVector2f(20.f, 4.f), AmberText());
	}
	FString Sub = M->Giver.ToUpper();
	if (!M->Area.IsEmpty()) Sub += (Sub.IsEmpty() ? TEXT("") : TEXT("  ·  ")) + M->Area.ToUpper();
	AshfallDraw::Text(C, Sub, FontPx(EFace::CapsMedium, 12.f, 0.3f, false), P + FVector2f(0.f, 26.f), WhiteDim());
	AshfallDraw::Text(C, TEXT("BRIEFING"), Small, P + FVector2f(0.f, 44.f), Cyan());
	float Y = Top + 66.f + BriefingHeight + 8.f;
	AshfallDraw::Text(C, TEXT("OBJECTIVES"), Small, FVector2f(P.X, Y), Cyan());
	Y += 18.f;
	const FSlateFontInfo Step = FontPx(EFace::TextMedium, 14.f, 0.f, false);
	for (const FAshfallMissionStep& St : M->Steps)
	{
		if (Y > BodyH - 60.f)
		{
			break;
		}
		if (St.bCurrent)
		{
			AshfallDraw::Rect(C, FVector2f(P.X - 4.f, Y - 1.f), FVector2f(Size.X - P.X - 8.f, 20.f), WithAlpha(AmberDim(), 0.28f));
			AshfallDraw::Rect(C, FVector2f(P.X - 4.f, Y - 1.f), FVector2f(2.f, 20.f), Amber());
		}
		if (St.bCurrent && !St.bDone)
		{
			AshfallDraw::Diamond(C, FVector2f(P.X + 8.f, Y + 9.f), 11.f, AmberText(), false, 1.5f);
		}
		else
		{
			AshfallDraw::Icon(C, St.bDone ? TEXT("checkbox-done") : TEXT("checkbox-empty"), FVector2f(P.X + 1.f, Y + 2.f), FVector2f(14.f, 14.f), St.bDone ? Cyan() : WhiteDim());
		}
		AshfallDraw::Text(C, St.Text, Step, FVector2f(P.X + 22.f, Y), St.bDone ? WhiteDim() : White());
		Y += 22.f;
	}
	if (M->IsActive() && !M->Objective.IsEmpty() && Y < BodyH - 42.f)
	{
		AshfallDraw::Diamond(C, FVector2f(P.X + 5.f, Y + 7.f), 9.f, Amber(), true);
		AshfallDraw::Text(C, TEXT("NOW"), Small, FVector2f(P.X + 14.f, Y), AmberText());
		TArray<FAshfallMissionLine> Lines;
		int32 More = 0;
		const FString First = R::SplitMission(M->Objective, Lines, More);
		TArray<FString> Words;
		First.ParseIntoArray(Words, TEXT(" "));
		FString Line;
		float NowY = Y + 16.f;
		const float MaxW = Size.X - P.X - 16.f;
		for (const FString& Wd : Words)
		{
			const FString Try = Line.IsEmpty() ? Wd : Line + TEXT(" ") + Wd;
			if (!Line.IsEmpty() && AshfallDraw::Measure(Try, Step).X > MaxW)
			{
				AshfallDraw::Text(C, Line, Step, FVector2f(P.X, NowY), White());
				NowY += 18.f;
				Line = Wd;
				if (NowY > BodyH - 22.f) break;
			}
			else Line = Try;
		}
		if (!Line.IsEmpty() && NowY <= BodyH - 22.f)
		{
			AshfallDraw::Text(C, Line, Step, FVector2f(P.X, NowY), White());
			NowY += 20.f;
		}
		Y = NowY;
	}
	if (!M->Reward.IsEmpty() && Y < BodyH - 18.f)
	{
		const FSlateFontInfo RF = FontPx(EFace::TextRegular, 13.f, 0.f, false);
		AshfallDraw::Text(C, AshfallDraw::Ellipsize(TEXT("REWARD  ") + M->Reward, RF, Size.X - P.X - 16.f), RF, FVector2f(P.X, Y), Mint());
	}
}

void UAshfallAnchorJournalApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallQuestJournal* J = Core ? Core->Journal() : nullptr;
	const FAshfallMission* M = J ? J->Find(Cell.Id.Mid(AshfallJournalPage::Prefix.Len())) : nullptr;
	if (!M)
	{
		return;
	}
	const bool bTracked = J->TrackedId() == M->Id;
	AshfallDraw::CutFrame(C, Rc.Min, Rc.GetSize(), FVector4f(5.f, 0.f, 5.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell(),
		S.bFocused ? White() : (S.bSelected ? Cyan() : WithAlpha(CyanDim(), S.bHovered ? 0.9f : 0.4f)), S.bFocused ? 2.5f : (S.bSelected ? 1.5f : 1.f)); C.Layer += 1;
	if (bTracked)
	{
		AshfallDraw::Diamond(C, Rc.Min + FVector2f(14.f, Rc.GetSize().Y * 0.5f), 10.f, Amber(), true);
	}
	else
	{
		AshfallDraw::Diamond(C, Rc.Min + FVector2f(14.f, Rc.GetSize().Y * 0.5f), 9.f, M->IsActive() ? Cyan() : Grey(), false, 1.2f);
	}
	const float MaxTitleW = Rc.GetSize().X - 36.f;
	const FSlateFontInfo TF = FontPx(EFace::TextMedium, 14.f, 0.f, false);
	const FSlateFontInfo GF = FontPx(EFace::CapsMedium, 11.f, 0.3f, false);
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(M->Title, TF, MaxTitleW), TF, Rc.Min + FVector2f(28.f, 3.f), M->IsActive() ? White() : WhiteDim());
	AshfallDraw::Text(C, AshfallDraw::Ellipsize(M->Giver.ToUpper(), GF, MaxTitleW), GF, Rc.Min + FVector2f(28.f, 22.f), bTracked ? AmberText() : WhiteDim());
}

void UAshfallAnchorJournalApp::FocusContent()
{
	if (Cells && Tab == 0)
	{
		Cells->Focus(GetOwningPlayer());
		Cells->Get().FocusCell(AshfallJournalPage::Prefix + Selected);
	}
}

void UAshfallAnchorJournalApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	if (Tab == 0)
	{
		Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Mission")));
		Out.Add(Hint({ TEXT("T") }, TEXT("Track")));
	}
}

void UAshfallAnchorJournalApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (Cells)
	{
		Cells->AppendQa(const_cast<UAshfallAnchorJournalApp*>(this), FString(), Out);
	}
}

void UAshfallAnchorJournalApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	const FAshfallQuestJournal* J = C ? C->Journal() : nullptr;
	Out->SetStringField(TEXT("tab"), Tab == 0 ? TEXT("missions") : TEXT("notes"));
	Out->SetStringField(TEXT("selected"), Selected);
	Out->SetStringField(TEXT("tracked"), J ? J->TrackedId() : FString());
	TArray<TSharedPtr<FJsonValue>> List;
	if (J)
	{
		for (const FAshfallMission& M : J->Missions())
		{
			TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
			O->SetStringField(TEXT("id"), M.Id);
			O->SetStringField(TEXT("title"), M.Title);
			O->SetBoolField(TEXT("active"), M.IsActive());
			List.Add(MakeShared<FJsonValueObject>(O));
		}
	}
	Out->SetArrayField(TEXT("missions"), List);
}

bool UAshfallAnchorJournalApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	FString Id;
	if (Verb == TEXT("select") || Verb == TEXT("track"))
	{
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("mission"), Id))
		{
			OutError = TEXT("bad_args: {mission}");
			return true;
		}
		Selected = Id;
		if (Verb == TEXT("track")) Track(Id); else Refresh();
		return true;
	}
	if (Verb == TEXT("tab"))
	{
		double T = 0.0;
		if (Args.IsValid()) Args->TryGetNumberField(TEXT("tab"), T);
		ShowTab(static_cast<int32>(T));
		return true;
	}
	return false;
}
