#include "UI/Anchor/AshfallAnchorCharacterApps.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallSessionCore.h"
#include "UI/Anchor/AshfallAnchorCells.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorCharacterApps)

using namespace AshfallStyle;

// ================================================================ stats

namespace AshfallStatsPage
{
	constexpr float Top = 54.f, ColW = 270.f, RowH = 24.f;
}

void UAshfallAnchorStatsApp::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	TWeakObjectPtr<UAshfallAnchorStatsApp> Weak(this);
	Cells = WidgetTree->ConstructWidget<UAshfallAnchorCells>(UAshfallAnchorCells::StaticClass());
	Place(Canvas, Cells, FVector2D::ZeroVector, FVector2D(BodyW, BodyH));
	SAshfallAnchorCells& S = Cells->Get();
	S.Desired = FVector2D(BodyW, BodyH);
	S.RowStep = AshfallStatsPage::RowH;
	S.PaintBack = [Weak](AshfallDraw::FCtx& C, FVector2f Size) { if (Weak.IsValid()) Weak->Paint(C, Size); };
	S.PaintCell = [Weak](AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& St, const FBox2f& Rc) { if (Weak.IsValid()) Weak->PaintRow(C, Cell, St, Rc); };
	S.OnSelect = [Weak](const FString& Id)
	{
		if (UAshfallAnchorStatsApp* Self = Weak.Get())
		{
			Self->SelectedCell = Id;
			Self->Cells->Get().Selected = Id;
			Self->Refresh();
		}
	};
	S.OnFocusCell = [Weak](const FString& Id)
	{
		if (UAshfallAnchorStatsApp* Self = Weak.Get())
		{
			Self->SelectedCell = Id;
			Self->Cells->Get().Selected = Id;
			Self->Refresh();
		}
	};
	S.OnKey = [Weak](const FString& Id, const FKeyEvent& K)
	{
		const FKey Key = K.GetKey();
		if ((Key == EKeys::Add || Key == EKeys::Equals || Key == EKeys::Enter) && Weak.IsValid())
		{
			return Weak->Raise(Id);
		}
		return false;
	};
	RaiseButton = Chip(TEXT("+ RAISE"), [Weak]() { if (Weak.IsValid()) Weak->Raise(Weak->SelectedCell); }, TEXT("stats-raise"), 80.f);
	Place(Canvas, RaiseButton, FVector2D(BodyW - 92.0, 2.0), RaiseButton->MinSize);
	NameForQa(Cells, TEXT("stats-panel"));
}

void UAshfallAnchorStatsApp::Refresh()
{
	using namespace AshfallStatsPage;
	const FAshfallSessionCore* C = Core();
	if (!C || !C->Character() || !Cells)
	{
		return;
	}
	const FAshfallCharacterModel& Ch = *C->Character();
	const FAshfallCharacterCatalog& Data = Ch.Data();
	SAshfallAnchorCells& S = Cells->Get();
	S.Cells.Reset();
	for (int32 I = 0; I < Data.Attributes.Num(); ++I)
	{
		FAshfallCell Row;
		Row.Id = TEXT("stat-attr-") + Data.Attributes[I].Id;
		Row.Rect = FBox2f(FVector2f(0.f, Top + 22.f + I * (RowH + 4.f)), FVector2f(ColW - 12.f, Top + 22.f + I * (RowH + 4.f) + RowH));
		S.Cells.Add(Row);
	}
	float Y = 0.f;
	FString LastCategory;
	for (const FAshfallCharacterSkill& Skill : Data.Skills)
	{
		if (Skill.Category != LastCategory)
		{
			LastCategory = Skill.Category;
			Y += Y > 0.f ? 22.f : 18.f;
		}
		FAshfallCell Row;
		Row.Id = TEXT("stat-skill-") + Skill.Id;
		Row.Rect = FBox2f(FVector2f(0.f, Y), FVector2f(ColW, Y + RowH));
		Row.bScrolls = true;
		S.Cells.Add(Row);
		Y += RowH + 2.f;
	}
	S.ScrollRect = FBox2f(FVector2f(ColW + 8.f, Top + 20.f), FVector2f(2.f * ColW + 8.f, BodyH - 4.f));
	S.ScrollContent = Y;
	S.ScrollY = AshfallAnchorRules::ClampScroll(S.ScrollY, S.ScrollContent, S.ScrollRect.GetSize().Y);
	if (SelectedCell.IsEmpty() && S.Cells.Num() > 0)
	{
		SelectedCell = S.Cells[0].Id;
	}
	S.Selected = SelectedCell;
	if (RaiseButton)
	{
		const bool bIsAttr = SelectedCell.StartsWith(TEXT("stat-attr-"));
		const bool bCan = bIsAttr ? Ch.AttributePoints() > 0 : Ch.SkillPoints() > 0;
		RaiseButton->SetIsEnabled(bCan);
	}
}

bool UAshfallAnchorStatsApp::Raise(const FString& CellId)
{
	FAshfallSessionCore* C = Core();
	FAshfallCharacterModel* Ch = C ? C->Character() : nullptr;
	if (!Ch)
	{
		return false;
	}
	FString Reason;
	bool bOk = false;
	if (CellId.StartsWith(TEXT("stat-attr-")))
	{
		bOk = Ch->TryRaiseAttribute(CellId.Mid(10), Reason);
	}
	else if (CellId.StartsWith(TEXT("stat-skill-")))
	{
		bOk = Ch->TryRaiseSkill(CellId.Mid(11), Reason);
	}
	else
	{
		return false;
	}
	if (bOk)
	{
		++Raised;
		Cue(EAshfallCue::AnchorInstall);
		Say(FString::Printf(TEXT("%s raised."), *Ch->Data().Label(CellId.StartsWith(TEXT("stat-attr-")) ? CellId.Mid(10) : CellId.Mid(11))));
		Refresh();
	}
	else
	{
		Cue(EAshfallCue::AnchorError);
		Say(Reason, true);
	}
	return true;
}

void UAshfallAnchorStatsApp::Paint(AshfallDraw::FCtx& C, FVector2f Size) const
{
	using namespace AshfallStatsPage;
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	const FAshfallCharacterCatalog& Data = Ch->Data();
	const FSlateFontInfo Big = FontPx(EFace::NumSemiBold, 24.f, 0.f, false);
	const FSlateFontInfo Lab = FontPx(EFace::CapsSemiBold, 13.f, 0.4f, false);
	const FSlateFontInfo Small = FontPx(EFace::CapsMedium, 12.f, 0.3f, false);
	AshfallDraw::Text(C, TEXT("LEVEL"), Lab, FVector2f(0.f, 2.f), Cyan());
	AshfallDraw::Text(C, FString::FromInt(Ch->Level()), Big, FVector2f(0.f, 16.f), White());
	const int32 Per = FMath::Max(1, Data.ExperiencePerLevel);
	const int32 Into = Ch->Experience() % Per;
	AshfallDraw::Text(C, FString::Printf(TEXT("XP  %d / %d"), Into, Per), Small, FVector2f(60.f, 6.f), WhiteDim());
	Meter(C, FVector2f(60.f, 26.f), FVector2f(200.f, 4.f), float(Into) / Per);
	const FString Points = FString::Printf(TEXT("ATTRIBUTE POINTS %d   ·   SKILL POINTS %d"), Ch->AttributePoints(), Ch->SkillPoints());
	AshfallDraw::Text(C, Points, Lab, FVector2f(290.f, 10.f), Ch->AttributePoints() + Ch->SkillPoints() > 0 ? AmberText() : WhiteDim());
	AshfallDraw::Rect(C, FVector2f(0.f, Top - 6.f), FVector2f(Size.X, 1.f), WithAlpha(CyanDim(), 0.5f));

	int32 MaxAttr = 0;
	bool bShared = true;
	for (const FAshfallCharacterAttribute& A : Data.Attributes)
	{
		bShared &= MaxAttr == 0 || MaxAttr == A.Maximum;
		MaxAttr = A.Maximum;
	}
	AshfallDraw::Text(C, bShared ? FString::Printf(TEXT("ATTRIBUTES  ·  OF %d"), MaxAttr) : FString(TEXT("ATTRIBUTES  ·  OF MAX")), Lab, FVector2f(0.f, Top), Cyan());
	AshfallDraw::Text(C, TEXT("SKILLS"), Lab, FVector2f(ColW + 8.f, Top), Cyan());

	{
		float Y = 0.f;
		FString LastCategory;
		const SAshfallAnchorCells* S = Cells ? Cells->GetSlate().Get() : nullptr;
		const float Scroll = S ? S->ScrollY : 0.f;
		for (const FAshfallCharacterSkill& Skill : Data.Skills)
		{
			if (Skill.Category != LastCategory)
			{
				LastCategory = Skill.Category;
				Y += Y > 0.f ? 22.f : 18.f;
				const float Drawn = Top + 20.f + Y - Scroll - 16.f;
				if (Drawn > Top + 16.f && Drawn < BodyH - 14.f)
				{
					AshfallDraw::Text(C, Skill.Category.ToUpper(), Small, FVector2f(ColW + 8.f, Drawn), Mint());
				}
			}
			Y += RowH + 2.f;
		}
	}

	const float X3 = 2.f * ColW + 26.f;
	Section(C, FVector2f(X3, Top - 2.f), FVector2f(Size.X - X3, BodyH - Top + 2.f));
	const FSlateFontInfo Row = FontPx(EFace::TextRegular, 13.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::NumSemiBold, 13.f, 0.f, false);
	FString Id = SelectedCell;
	Id.RemoveFromStart(TEXT("stat-attr-"));
	Id.RemoveFromStart(TEXT("stat-skill-"));
	float Y = Top + 6.f;
	AshfallDraw::Text(C, Data.Label(Id).ToUpper(), Lab, FVector2f(X3 + 12.f, Y), White());
	Y += 20.f;
	const FAshfallCharacterStatBreakdown B = Ch->Breakdown(Id);
	const TPair<const TCHAR*, float> Parts[] = { { TEXT("Base"), B.BaseValue }, { TEXT("Growth"), B.Progression }, { TEXT("Linked"), B.Dependencies },
		{ TEXT("Flat"), B.Flat }, { TEXT("Scale"), B.Percent }, { TEXT("Total"), B.FinalValue } };
	for (const auto& P : Parts)
	{
		AshfallDraw::Text(C, P.Key, Row, FVector2f(X3 + 12.f, Y), WhiteDim());
		const FString V = FString::Printf(TEXT("%.1f"), P.Value);
		AshfallDraw::Text(C, V, Val, FVector2f(Size.X - 14.f - AshfallDraw::Measure(V, Val).X, Y), White());
		Y += 17.f;
	}
	if (SelectedCell.StartsWith(TEXT("stat-skill-")))
	{
		AshfallDraw::Text(C, FString::Printf(TEXT("TRAINED +%d  ·  CAP +%d"), Ch->TrainedSkill(Id), Ch->SkillTrainingCap(Id)), Small, FVector2f(X3 + 12.f, Y + 2.f), WhiteDim());
		Y += 18.f;
	}
	Y += 8.f;
	AshfallDraw::Text(C, TEXT("DERIVED"), Lab, FVector2f(X3 + 12.f, Y), Cyan());
	Y += 18.f;
	for (const FAshfallCharacterDerivedStat& D : Data.DerivedStats)
	{
		if (Y > BodyH - 18.f)
		{
			break;
		}
		const FString Label = D.Id == TEXT("nano") ? FString(TEXT("Nano rating")) : D.Label;
		AshfallDraw::Text(C, AshfallDraw::Ellipsize(Label, Row, Size.X - X3 - 76.f), Row, FVector2f(X3 + 12.f, Y), WhiteDim());
		const float RawVal = Ch->Stat(D.Id);
		const float DisplayVal = D.Unit == TEXT("%") ? RawVal * 100.f : RawVal;
		const FString V = FString::Printf(TEXT("%.0f%s"), DisplayVal, *D.Unit);
		AshfallDraw::Text(C, V, Val, FVector2f(Size.X - 14.f - AshfallDraw::Measure(V, Val).X, Y), White());
		Y += 16.f;
	}
}

void UAshfallAnchorStatsApp::PaintRow(AshfallDraw::FCtx& C, const FAshfallCell& Cell, const FAshfallCellState& S, const FBox2f& Rc) const
{
	const FAshfallSessionCore* Core = this->Core();
	const FAshfallCharacterModel* Ch = Core ? Core->Character() : nullptr;
	if (!Ch)
	{
		return;
	}
	const bool bAttr = Cell.Id.StartsWith(TEXT("stat-attr-"));
	const FString Id = bAttr ? Cell.Id.Mid(10) : Cell.Id.Mid(11);
	if (S.bSelected || S.bFocused || S.bHovered)
	{
		AshfallDraw::CutFrame(C, Rc.Min, Rc.GetSize(), FVector4f(3.f, 0.f, 3.f, 0.f), S.bSelected ? WithAlpha(CyanFaint(), 0.5f) : FLinearColor::Transparent,
			S.bFocused ? White() : (S.bSelected ? Cyan() : WithAlpha(CyanDim(), 0.6f)), S.bFocused ? 2.f : 1.f); C.Layer += 1;
	}
	const FSlateFontInfo Row = FontPx(EFace::TextMedium, 14.f, 0.f, false);
	const FSlateFontInfo Val = FontPx(EFace::NumSemiBold, 14.f, 0.f, false);
	AshfallDraw::Text(C, Ch->Data().Label(Id), Row, Rc.Min + FVector2f(8.f, 3.f), White());
	const float Value = Ch->Stat(Id);
	const FString V = FString::Printf(TEXT("%.0f"), Value);
	const float VX = Rc.Max.X - 34.f - AshfallDraw::Measure(V, Val).X;
	AshfallDraw::Text(C, V, Val, FVector2f(VX, Rc.Min.Y + 3.f), White());
	if (bAttr)
	{
		const FAshfallCharacterAttribute* A = Ch->Data().Attributes.FindByPredicate([&Id](const FAshfallCharacterAttribute& X) { return X.Id == Id; });
		Meter(C, FVector2f(Rc.Min.X + 110.f, Rc.Min.Y + 11.f), FVector2f(VX - Rc.Min.X - 122.f, 3.f), A && A->Maximum > 0 ? Value / A->Maximum : 0.f);
	}
	else
	{
		constexpr float TierSpan = 25.f;
		const float InTier = Value > 0.f ? (FMath::Fmod(Value, TierSpan) > 0.01f ? FMath::Fmod(Value, TierSpan) : TierSpan) : 0.f;
		const float Fill = FMath::Max(Ch->SkillUseProgress(Id), InTier / TierSpan);
		Meter(C, FVector2f(Rc.Min.X + 130.f, Rc.Min.Y + 11.f), FVector2f(FMath::Max(10.f, VX - Rc.Min.X - 142.f), 3.f), Fill);
	}
	const bool bCan = bAttr ? Ch->AttributePoints() > 0 : Ch->SkillPoints() > 0;
	AshfallDraw::Icon(C, TEXT("plus"), FVector2f(Rc.Max.X - 24.f, Rc.Min.Y + 4.f), FVector2f(16.f, 16.f), bCan ? AmberText() : WithAlpha(Grey(), 0.5f));
}

void UAshfallAnchorStatsApp::FocusContent()
{
	if (Cells)
	{
		Cells->Focus(GetOwningPlayer());
	}
}

void UAshfallAnchorStatsApp::AppendHints(TArray<FAshfallAnchorHint>& Out) const
{
	Out.Add(Hint({ TEXT("Enter") }, TEXT("Raise")));
	Out.Add(Hint({ TEXT("↑"), TEXT("↓") }, TEXT("Move")));
}

void UAshfallAnchorStatsApp::AppendCellsQa(TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (Cells)
	{
		Cells->AppendQa(const_cast<UAshfallAnchorStatsApp*>(this), FString(), Out);
	}
}

void UAshfallAnchorStatsApp::AppendStateQa(const TSharedRef<FJsonObject>& Out) const
{
	const FAshfallSessionCore* C = Core();
	Out->SetStringField(TEXT("selected"), SelectedCell);
	Out->SetNumberField(TEXT("raised"), Raised);
	if (const FAshfallCharacterModel* Ch = C ? C->Character() : nullptr)
	{
		Out->SetNumberField(TEXT("level"), Ch->Level());
		Out->SetNumberField(TEXT("experience"), Ch->Experience());
		Out->SetNumberField(TEXT("attributePoints"), Ch->AttributePoints());
		Out->SetNumberField(TEXT("skillPoints"), Ch->SkillPoints());
		TSharedRef<FJsonObject> Attr = MakeShared<FJsonObject>();
		for (const FAshfallCharacterAttribute& A : Ch->Data().Attributes)
		{
			Attr->SetNumberField(A.Id, Ch->BaseAttribute(A.Id));
		}
		Out->SetObjectField(TEXT("attributes"), Attr);
	}
}

bool UAshfallAnchorStatsApp::HandleQa(const FString& Verb, const TSharedPtr<FJsonObject>& Args, FString& OutError)
{
	if (Verb == TEXT("select"))
	{
		FString Id;
		if (!Args.IsValid() || !Args->TryGetStringField(TEXT("cell"), Id))
		{
			OutError = TEXT("bad_args: {cell}");
			return true;
		}
		SelectedCell = Id;
		if (Cells) { Cells->Get().Selected = Id; Cells->Get().FocusCell(Id); }
		return true;
	}
	return false;
}
