#include "UI/Stations/AshfallFabricatorWidget.h"

#include "Assembly/AshfallBenchSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/ScrollBox.h"
#include "Components/ScrollBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftTimer.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallFabricatorWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallFab
{
	constexpr float FrameW = 1420.f, FrameH = 866.f, ListW = 352.f, MidW = 560.f;

	FAshfallCraftingModel* Model(const UAshfallStationWidget* W)
	{
		const UAshfallSessionSubsystem* S = W ? W->GetSession() : nullptr;
		return S ? S->GetCore().Crafting() : nullptr;
	}
}

void UAshfallFabricatorWidget::Opened()
{
	Super::Opened();
	ShowNotice(FString());
	ListSignature.Reset();
	if (FAshfallCraftTimer* Timer = GetSession() ? GetSession()->GetCore().CraftTimer() : nullptr)
	{
		if (!FinishedHandle.IsValid())
		{
			TWeakObjectPtr<UAshfallFabricatorWidget> Weak(this);
			FinishedHandle = Timer->CraftFinished.AddLambda([Weak](const FAshfallCraftJob&, bool bCompleted, const FString& Reason)
			{
				if (UAshfallFabricatorWidget* Self = Weak.Get())
				{
					Self->Cue(bCompleted ? EAshfallCue::Trade : EAshfallCue::Unavailable);
					Self->ListSignature.Reset();
					Self->Refresh();
				}
			});
		}
	}
}

void UAshfallFabricatorWidget::LeftBench()
{
	if (const UAshfallSessionSubsystem* Session = GetSession())
	{
		if (FAshfallCraftTimer* Timer = Session->GetCore().CraftTimer())
		{
			Timer->OnStateChanged(false, true);
		}
	}
}

void UAshfallFabricatorWidget::CloseStation()
{
	LeftBench();
	Super::CloseStation();
}

void UAshfallFabricatorWidget::Build(UCanvasPanel* Root)
{
	using namespace AshfallFab;
	TWeakObjectPtr<UAshfallFabricatorWidget> Weak(this);
	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(FrameW);
	Frame->SetHeightOverride(FrameH);
	AddToCanvas(Root, Frame, FAnchors(0.5f, 0.f), FVector2D(0.5, 0.0), FVector2D(0.0, 110.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(14.f, 8.f, 14.f, 0.f), BgPanelDeep(), WithAlpha(Cyan(), 0.75f), LineRegular);
		C.Layer += 1;
		AshfallDraw::Lines(C, { FVector2f(14.f, -1.f), FVector2f(520.f, -1.f), FVector2f(528.f, 4.f) }, WithAlpha(Cyan(), 0.9f), 1.5f);
		AshfallDraw::Rect(C, FVector2f(34.f, 76.f), FVector2f(S.X - 68.f, 1.f), CyanFaint());
		AshfallDraw::Rect(C, FVector2f(34.f, S.Y - 56.f), FVector2f(S.X - 68.f, 1.f), WithAlpha(CyanFaint(), 0.7f));
	}))->SetHorizontalAlignment(HAlign_Fill);
	UVerticalBox* Col = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColSlot = Overlay->AddChildToOverlay(Col);
	ColSlot->SetPadding(FMargin(34.f, 18.f, 34.f, 10.f));
	ColSlot->SetVerticalAlignment(VAlign_Fill);

	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Head->AddChildToHorizontalBox(MakeIcon(TEXT("craft"), 26.f, Cyan()))->SetPadding(FMargin(0.f, 0.f, 14.f, 0.f));
	UVerticalBox* Sign = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	TitleText = MakeText(StationTitle.ToUpper(), FontPx(EFace::CapsSemiBold, 16.f, 1.f), White());
	SubtitleText = MakeText(StationSubtitle, Font(T::Body), WhiteDim());
	Sign->AddChildToVerticalBox(TitleText);
	Sign->AddChildToVerticalBox(SubtitleText)->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	Head->AddChildToHorizontalBox(Sign)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint, [Weak]() { if (Weak.IsValid()) { Weak->CloseStation(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Head->AddChildToHorizontalBox(CloseButton)->SetVerticalAlignment(VAlign_Top);
	NameForQa(CloseButton, TEXT("fab-close"));
	NameForQa(TitleText, TEXT("fab-title"));
	Col->AddChildToVerticalBox(Head)->SetPadding(FMargin(0.f, 0.f, 0.f, 24.f));

	UHorizontalBox* Body = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UVerticalBox* LeftCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	FilterBar = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	struct FFilterDef { EAshfallFabFilter Filter; const TCHAR* Label; };
	static const FFilterDef FilterDefs[] = {
		{ EAshfallFabFilter::All, TEXT("All") },
		{ EAshfallFabFilter::Components, TEXT("Parts") },
		{ EAshfallFabFilter::WeaponsMods, TEXT("Arms") },
		{ EAshfallFabFilter::Implants, TEXT("Implants") },
		{ EAshfallFabFilter::ArmourGear, TEXT("Gear") }
	};
	for (const FFilterDef& Def : FilterDefs)
	{
		UAshfallButton* Chip = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		Chip->MinSize = FVector2D(62.0, 26.0);
		const EAshfallFabFilter ChipFilter = Def.Filter;
		const FString ChipLabel = Def.Label;
		Chip->Look = [Weak, ChipFilter, ChipLabel](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const UAshfallFabricatorWidget* Self = Weak.Get();
			const bool bAct = Self && Self->ActiveFilter == ChipFilter;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f),
				bAct ? BgRaised() : (St.bHovered ? WithAlpha(BgRaised(), 0.55f) : BgCell()),
				bAct ? CyanBright() : WithAlpha(CyanDim(), St.FocusAlpha > 0.01f ? 0.9f : 0.45f), bAct ? 1.3f : 1.f);
			C.Layer += 1;
			const FSlateFontInfo CF = FontPx(EFace::CapsSemiBold, 10.f, 0.3f, false);
			const FVector2f TS = AshfallDraw::Measure(ChipLabel, CF);
			AshfallDraw::Text(C, ChipLabel, CF, (S - TS) * 0.5f, bAct ? CyanBright() : WhiteDim());
		};
		Chip->OnClicked = [Weak, ChipFilter]() { if (Weak.IsValid()) { Weak->SetFilter(ChipFilter); } };
		FilterBar->AddChildToHorizontalBox(Chip)->SetPadding(FMargin(0.f, 0.f, 4.f, 0.f));
		FilterButtons.Add(Def.Filter, Chip);
		NameForQa(Chip, FString::Printf(TEXT("fab-filter-%s"), *ChipLabel.ToLower()));
	}
	LeftCol->AddChildToVerticalBox(FilterBar)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));

	List = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	List->SetScrollbarThickness(FVector2D(3.0, 3.0));
	List->SetNavigationDestination(EDescendantScrollDestination::IntoView);
	List->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
	LeftCol->AddChildToVerticalBox(List)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	USizeBox* ListSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ListSize->SetWidthOverride(ListW);
	ListSize->SetContent(LeftCol);
	Body->AddChildToHorizontalBox(ListSize)->SetPadding(FMargin(0.f, 0.f, 30.f, 0.f));

	UVerticalBox* Mid = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	FabricateButton = MakeStationAction([]() { return FString(TEXT("Fabricate")); }, FString(), TEXT("craft"), true, [Weak]() { if (Weak.IsValid()) { Weak->Fabricate(); } }, FVector2D(150.0, 40.0));
	ByHandButton = MakeStationAction([]() { return FString(TEXT("Build by hand")); }, FString(), TEXT("bench"), false, [Weak]()
	{
		UAshfallFabricatorWidget* Self = Weak.Get();
		UWorld* World = Self ? Self->GetWorld() : nullptr;
		UAshfallBenchSubsystem* Benches = World ? World->GetSubsystem<UAshfallBenchSubsystem>() : nullptr;
		if (Benches && Benches->OpenForRecipe(Self->Selected))
		{
			Self->Cue(EAshfallCue::SystemSelect);
			return;
		}
		if (Self) { Self->Cue(EAshfallCue::Unavailable); Self->ShowNotice(TEXT("No bench here takes this job."), true); }
	}, FVector2D(170.0, 40.0));
	PinButton = MakeStationAction([Weak]()
	{
		const FAshfallCraftingModel* M = AshfallFab::Model(Weak.Get());
		return M && Weak.IsValid() && M->PinnedRecipeId() == Weak->Selected && !Weak->Selected.IsEmpty() ? FString(TEXT("Unpin recipe")) : FString(TEXT("Pin recipe"));
	}, TEXT("K"), TEXT("pin"), false, [Weak]() { if (Weak.IsValid()) { Weak->TogglePin(); } }, FVector2D(170.0, 40.0));
	for (UAshfallButton* B : { FabricateButton.Get(), ByHandButton.Get(), PinButton.Get() })
	{
		Actions->AddChildToHorizontalBox(B)->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));
	}
	NameForQa(FabricateButton, TEXT("fab-fabricate"));
	NameForQa(ByHandButton, TEXT("fab-by-hand"));
	NameForQa(PinButton, TEXT("fab-pin"));
	Mid->AddChildToVerticalBox(Actions)->SetPadding(FMargin(0.f, 0.f, 0.f, 16.f));

	// The working strip: Fabricating the X · N s left, the meter, Cancel.
	UOverlay* Working = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Working->AddChildToOverlay(MakePaint(FVector2D(MidW, 92.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallFabricatorWidget* Self = Weak.Get();
		const FAshfallCraftingModel* M = AshfallFab::Model(Self);
		const FAshfallCraftJob* Job = M ? M->Job() : nullptr;
		if (!Job || !Self->GetSession()) { return; }
		const float Now = Self->GetSession()->GetCore().Now();
		AshfallDraw::Rect(C, FVector2f::ZeroVector, S, BgRaised());
		AshfallDraw::Rect(C, FVector2f::ZeroVector, FVector2f(LineFocus, S.Y), Cyan());
		const FAshfallCraftRecipe* R = M->Recipe(Job->RecipeId);
		const FString Line = FString::Printf(TEXT("Fabricating the %s · %d s left"), R ? *R->Name : *Job->RecipeId, FMath::CeilToInt(Job->Remaining(Now)));
		AshfallDraw::Icon(C, TEXT("clock"), FVector2f(18.f, 18.f), FVector2f(16.f, 16.f), White());
		AshfallDraw::Text(C, Line, FontPx(EFace::TextMedium, 13.f, 0.f, false), FVector2f(44.f, 16.f), White());
		PaintMeter(C, FVector2f(18.f, 60.f), FVector2f(S.X - 210.f, 3.f), Job->Progress(Now), Cyan());
	}))->SetHorizontalAlignment(HAlign_Fill);
	CancelButton = MakeStationAction([]() { return FString(TEXT("Cancel")); }, FString(), FString(), false, [Weak]() { if (Weak.IsValid()) { Weak->CancelCraft(); } }, FVector2D(120.0, 40.0));
	UOverlaySlot* CancelSlot = Working->AddChildToOverlay(CancelButton);
	CancelSlot->SetHorizontalAlignment(HAlign_Right);
	CancelSlot->SetVerticalAlignment(VAlign_Bottom);
	CancelSlot->SetPadding(FMargin(0.f, 0.f, 18.f, 14.f));
	NameForQa(CancelButton, TEXT("fab-cancel"));
	USizeBox* WorkingSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	WorkingSize->SetWidthOverride(MidW);
	WorkingSize->SetContent(Working);
	Mid->AddChildToVerticalBox(WorkingSize)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));

	Mid->AddChildToVerticalBox(MakeNoticeRow(MidW - 30.f, false))->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));
	NameForQa(NoticeText, TEXT("fab-notice"));
	Detail = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Mid->AddChildToVerticalBox(Detail);
	USizeBox* MidSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	MidSize->SetWidthOverride(MidW);
	MidSize->SetContent(Mid);
	Body->AddChildToHorizontalBox(MidSize)->SetPadding(FMargin(0.f, 0.f, 30.f, 0.f));

	Facts = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Body->AddChildToHorizontalBox(Facts)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UVerticalBoxSlot* BodySlot = Col->AddChildToVerticalBox(Body);
	BodySlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	UHorizontalBox* Foot = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Foot->AddChildToHorizontalBox(MakeText(TEXT("WARD / TIR"), FontPx(EFace::CapsMedium, 10.f, 1.f), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Foot->AddChildToHorizontalBox(MakeHints({ { TEXT("↑ ↓"), TEXT("Schematic") }, { TEXT("Tab"), TEXT("Next") }, { TEXT("Enter"), TEXT("Confirm") }, { TEXT("K"), TEXT("Pin") } }, false));
	USizeBox* FootSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FootSize->SetHeightOverride(40.f);
	FootSize->SetContent(Foot);
	Col->AddChildToVerticalBox(FootSize)->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
}

FString UAshfallFabricatorWidget::Status(const FAshfallCraftRecipe& Recipe, FString& OutIcon, FLinearColor& OutTone) const
{
	const FAshfallCraftingModel* M = AshfallFab::Model(this);
	if (!M || !M->Knows(Recipe.Id))
	{
		OutIcon = TEXT("lock");
		OutTone = WhiteDim();
		return TEXT("Locked");
	}
	if (!Recipe.Assembly.IsEmpty() && M->NeedsHandMade(Recipe.Id))
	{
		OutIcon = TEXT("bench");
		OutTone = Cyan();
		return TEXT("By hand");
	}
	FString Reason;
	if (M->CanCraft(Recipe.Id, StationId, Reason))
	{
		OutIcon = TEXT("craft");
		OutTone = Mint();
		return TEXT("Ready");
	}
	OutIcon.Reset();
	OutTone = Grey();
	return FString();
}

void UAshfallFabricatorWidget::Rebuild()
{
	TitleText->SetText(FText::FromString(StationTitle.ToUpper()));
	SubtitleText->SetText(FText::FromString(StationSubtitle));
	RebuildList();
	RebuildDetail();
}

bool UAshfallFabricatorWidget::MatchesFilter(EAshfallFabFilter Filter, uint8 GroupVal)
{
	const EAshfallRecipeGroup G = EAshfallRecipeGroup(GroupVal);
	switch (Filter)
	{
	case EAshfallFabFilter::Components: return G == EAshfallRecipeGroup::Component;
	case EAshfallFabFilter::WeaponsMods: return G == EAshfallRecipeGroup::Weapon || G == EAshfallRecipeGroup::WeaponMod || G == EAshfallRecipeGroup::MarkI || G == EAshfallRecipeGroup::MarkII;
	case EAshfallFabFilter::Implants: return G == EAshfallRecipeGroup::Implant;
	case EAshfallFabFilter::ArmourGear: return G == EAshfallRecipeGroup::Armour || G == EAshfallRecipeGroup::ArmourMod || G == EAshfallRecipeGroup::Gear || G == EAshfallRecipeGroup::Vehicle;
	default: return true;
	}
}

void UAshfallFabricatorWidget::SetFilter(EAshfallFabFilter Next)
{
	if (ActiveFilter == Next) { return; }
	ActiveFilter = Next;
	Cue(EAshfallCue::SystemSelect);
	ListSignature.Reset();
	Refresh();
}

void UAshfallFabricatorWidget::RebuildList()
{
	const FAshfallCraftingModel* M = AshfallFab::Model(this);
	if (!M)
	{
		return;
	}
	// Recipes made here, in catalog order, grouped by kind.
	TArray<const FAshfallCraftRecipe*> AllHere;
	TArray<const FAshfallCraftRecipe*> Here;
	for (const FAshfallCraftRecipe& R : M->Data().Recipes)
	{
		if (R.StationId == StationId || R.StationId.IsEmpty())
		{
			AllHere.Add(&R);
			if (MatchesFilter(ActiveFilter, uint8(R.Group))) { Here.Add(&R); }
		}
	}
	if (FilterBar)
	{
		int32 ActiveBuckets = 0;
		for (const auto& Pair : FilterButtons)
		{
			const bool bAny = Pair.Key == EAshfallFabFilter::All
				? AllHere.Num() > 0
				: AllHere.ContainsByPredicate([&Pair](const FAshfallCraftRecipe* R) { return MatchesFilter(Pair.Key, uint8(R->Group)); });
			if (Pair.Key != EAshfallFabFilter::All && bAny) { ++ActiveBuckets; }
			if (Pair.Value) { Pair.Value->SetVisibility(bAny ? ESlateVisibility::Visible : ESlateVisibility::Collapsed); }
		}
		FilterBar->SetVisibility(ActiveBuckets > 1 ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	}
	Here.StableSort([](const FAshfallCraftRecipe& A, const FAshfallCraftRecipe& B) { return int32(A.Group) < int32(B.Group); });
	if (Selected.IsEmpty() || !Here.ContainsByPredicate([this](const FAshfallCraftRecipe* R) { return R->Id == Selected; }))
	{
		const FAshfallCraftRecipe* const* Known = Here.FindByPredicate([M](const FAshfallCraftRecipe* R) { return M->Knows(R->Id); });
		Selected = Known ? (*Known)->Id : (Here.Num() > 0 ? Here[0]->Id : FString());
	}
	FString Sig = FString::Printf(TEXT("%d|"), int32(ActiveFilter));
	for (const FAshfallCraftRecipe* R : Here) { FString I; FLinearColor Tn; Sig += R->Id + Status(*R, I, Tn) + TEXT(";"); }
	if (Sig == ListSignature)
	{
		return;
	}
	ListSignature = Sig;
	const bool bListFocus = LastFocused.IsValid() && Rows.FindKey(LastFocused.Get()) != nullptr;
	List->ClearChildren();
	Rows.Reset();
	ForgetQaNames(TEXT("fab-recipe-"));
	TWeakObjectPtr<UAshfallFabricatorWidget> Weak(this);
	int32 LastGroup = -1;
	for (const FAshfallCraftRecipe* R : Here)
	{
		if (int32(R->Group) != LastGroup)
		{
			LastGroup = int32(R->Group);
			const FString Heading = M->Data().GroupName(R->Group).ToUpper();
			UAshfallPaint* H = MakePaint(FVector2D(AshfallFab::ListW - 12.0, Larger(30.f)), [Heading](AshfallDraw::FCtx& C, FVector2f S)
			{
				const FSlateFontInfo F = FontPx(EFace::CapsMedium, 10.f, 1.f, false);
				const FVector2f TS = AshfallDraw::Measure(Heading, F);
				AshfallDraw::Text(C, Heading, F, FVector2f(12.f, (S.Y - TS.Y) * 0.5f + 4.f), Cyan());
				AshfallDraw::Rect(C, FVector2f(TS.X + 24.f, S.Y * 0.5f + 4.f), FVector2f(FMath::Max(0.f, S.X - TS.X - 36.f), 1.f), CyanFaint());
			});
			List->AddChild(H);
		}
		const FString Id = R->Id;
		const FString Name = R->Name;
		UAshfallButton* Row = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		Row->MinSize = FVector2D(AshfallFab::ListW - 12.0, Larger(38.f));
		Row->Look = [Weak, Id, Name](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const UAshfallFabricatorWidget* Self = Weak.Get();
			const FAshfallCraftingModel* Mo = AshfallFab::Model(Self);
			const FAshfallCraftRecipe* Rec = Mo ? Mo->Recipe(Id) : nullptr;
			if (!Self || !Rec) { return; }
			const bool bSel = Self->Selected == Id;
			const float F = St.FocusAlpha;
			if (bSel) { AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), BgRaised(), Cyan(), LineRegular); C.Layer += 1; }
			else if (St.bHovered) { AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * 0.45f)); }
			if (F > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
				AshfallDraw::Brackets(C, FVector2f(-2.f, -2.f), S + FVector2f(4.f, 4.f), 8.f, 1.f, WithAlpha(Cyan(), F), true);
			}
			FString Icon;
			FLinearColor Tone;
			const FString Tag = Self->Status(*Rec, Icon, Tone);
			const bool bKnown = Mo->Knows(Id);
			const FSlateFontInfo NF = FontPx(EFace::TextMedium, 13.f, 0.f, false);
			const FVector2f NS = AshfallDraw::Measure(Name, NF);
			AshfallDraw::Text(C, Name, NF, FVector2f(20.f, (S.Y - NS.Y) * 0.5f), bKnown ? White() : WhiteDim());
			if (!Tag.IsEmpty())
			{
				const FSlateFontInfo TF = FontPx(EFace::TextMedium, 11.f, 0.f, false);
				const FVector2f TS = AshfallDraw::Measure(Tag, TF);
				AshfallDraw::Text(C, Tag, TF, FVector2f(S.X - 12.f - TS.X, (S.Y - TS.Y) * 0.5f), Tone);
				if (!Icon.IsEmpty()) { AshfallDraw::Icon(C, Icon, FVector2f(S.X - 30.f - TS.X, (S.Y - 13.f) * 0.5f), FVector2f(13.f, 13.f), Tone); }
			}
		};
		Row->OnClicked = [Weak, Id]() { if (Weak.IsValid()) { Weak->SelectRecipe(Id); } };
		Row->OnKeyActivate = [Weak, Id]() { if (Weak.IsValid()) { Weak->SelectRecipe(Id); Weak->Fabricate(); } };
		TWeakObjectPtr<UAshfallButton> WeakRow(Row);
		Row->OnFocused = [Weak, WeakRow, Id]() { if (UAshfallFabricatorWidget* Self = Weak.Get()) { Self->RememberFocus(WeakRow.Get()); if (Self->Selected != Id) { Self->SelectRecipe(Id); } } };
		List->AddChild(Row);
		Rows.Add(Id, Row);
		NameForQa(Row, TEXT("fab-recipe-") + Id);
	}
	if (bListFocus) { bFocusPending = true; }
}

void UAshfallFabricatorWidget::RebuildDetail()
{
	Detail->ClearChildren();
	Facts->ClearChildren();
	ForgetQaNames(TEXT("fab-detail"));
	FAshfallCraftingModel* M = AshfallFab::Model(this);
	const FAshfallCraftRecipe* R = M ? M->Recipe(Selected) : nullptr;
	const bool bWorking = M && M->Job();
	CancelButton->SetVisibility(bWorking ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	if (!R)
	{
		Detail->AddChildToVerticalBox(MakeText(TEXT("No schematics for this bench."), Font(T::Body), WhiteDim()));
		FabricateButton->SetIsEnabled(false);
		ByHandButton->SetIsEnabled(false);
		PinButton->SetIsEnabled(false);
		return;
	}
	const bool bKnown = M->Knows(R->Id);
	FString Code;
	const bool bCan = bKnown && M->CanCraft(R->Id, StationId, Code);
	const bool bHandsOn = !R->Assembly.IsEmpty();
	FabricateButton->SetIsEnabled(bCan && !bWorking && !(bHandsOn && M->NeedsHandMade(R->Id)));
	ByHandButton->SetVisibility(bHandsOn ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	ByHandButton->SetIsEnabled(bKnown && !bWorking);
	PinButton->SetIsEnabled(bKnown);

	UTextBlock* Name = MakeText(R->Name, Font(T::Value), bKnown ? White() : WhiteDim());
	Detail->AddChildToVerticalBox(Name);
	NameForQa(Name, TEXT("fab-detail-name"));
	Detail->AddChildToVerticalBox(MakeText(M->Data().GroupName(R->Group), FontPx(EFace::TextRegular, 11.f), WhiteDim()))->SetPadding(FMargin(0.f, 2.f, 0.f, 12.f));
	// Why it cannot start (amber, lock), or how it works.
	FString Why;
	if (!bKnown) { Why = TEXT("Sealed schematic: learn it from a magazine, an order or a find."); }
	else if (bHandsOn && M->NeedsHandMade(R->Id)) { Why = TEXT("This one is built by hand at the bench first."); }
	else if (!bCan) { Why = FAshfallCraftingText::Reason(Code, M, R); }
	const bool bBlocked = !Why.IsEmpty();
	UHorizontalBox* Reason = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Reason->AddChildToHorizontalBox(MakeIcon(bBlocked ? TEXT("lock") : TEXT("info"), 16.f, bBlocked ? AmberText() : Cyan()))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	UTextBlock* ReasonText = MakeText(bBlocked ? Why : (bWorking ? FString(TEXT("The bench is working. Stay here: Cancel or Esc stops it, and nothing is used until it is finished.")) : FString(TEXT("Nothing is used until the craft is finished."))),
		FontPx(EFace::TextMedium, 12.f), bBlocked ? AmberText() : WhiteDim());
	ReasonText->SetWrapTextAt(AshfallFab::MidW - 30.f);
	Reason->AddChildToHorizontalBox(ReasonText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Detail->AddChildToVerticalBox(Reason)->SetPadding(FMargin(0.f, 0.f, 0.f, 16.f));
	NameForQa(ReasonText, TEXT("fab-detail-reason"));

	// Parts: have (pack, then locker) / need.
	Detail->AddChildToVerticalBox(MakeText(TEXT("PARTS"), FontPx(EFace::CapsMedium, 10.f, 1.f), Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	for (const FAshfallRecipePartProgress& P : M->PartsFor(R))
	{
		const FString Label = FAshfallCraftingText::InputName(M, P.Input).ToUpper();
		const int32 Have = P.Carried + P.Locker;
		const int32 Need = FMath::Max(1, P.Input.Quantity);
		const FString Counts = P.Counts();
		Detail->AddChildToVerticalBox(MakePaint(FVector2D(AshfallFab::MidW, Larger(40.f)), [Label, Have, Need, Counts](AshfallDraw::FCtx& C, FVector2f S)
		{
			const FSlateFontInfo LF = FontPx(EFace::CapsMedium, 11.f, 0.4f, false);
			AshfallDraw::Text(C, Label, LF, FVector2f(0.f, 0.f), White());
			const FString N = FString::Printf(TEXT("%d / %d"), FMath::Min(Have, Need), Need);
			const FSlateFontInfo NF = AshfallFonts::Make(EFace::NumSemiBold, Larger(12.f));
			const FVector2f NS = AshfallDraw::Measure(N, NF);
			AshfallDraw::Text(C, N, NF, FVector2f(S.X - NS.X, 0.f), Have >= Need ? Mint() : AmberText());
			PaintMeter(C, FVector2f(0.f, S.Y - 18.f), FVector2f(S.X - 80.f, 3.f), float(FMath::Min(Have, Need)) / Need, Have >= Need ? Mint() : Amber(), false);
			const FSlateFontInfo CF = FontPx(EFace::TextRegular, 10.f, 0.f, false);
			const FVector2f CS = AshfallDraw::Measure(Counts, CF);
			AshfallDraw::Text(C, Counts, CF, FVector2f(S.X - CS.X, S.Y - CS.Y - 2.f), Grey());
		}))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	}

	// Right column: what it makes, plus NOW / WITH MOD / CHANGE comparison for weapon mods.
	Facts->AddChildToVerticalBox(MakeText(TEXT("SCHEMATIC"), FontPx(EFace::CapsMedium, 10.f, 1.f), Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	auto Fact = [&](const FString& L, const FString& V)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Row->AddChildToHorizontalBox(MakeText(L, Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Row->AddChildToHorizontalBox(MakeText(V, Font(T::Data), White()));
		Facts->AddChildToVerticalBox(Row)->SetPadding(FMargin(0.f, 3.f, 0.f, 3.f));
	};
	Fact(TEXT("Makes"), R->OutputItemId.IsNone() ? (R->OutputWeaponId.IsEmpty() ? R->Name : R->OutputWeaponId) : FString::Printf(TEXT("%s × %d"), *FAshfallCraftingText::ItemName(M, R->OutputItemId), R->OutputQuantity));
	Fact(TEXT("Bench time"), FAshfallCraftingText::Duration(M->CraftSeconds(R->Id)));
	Fact(TEXT("Made here"), FString::FromInt(M->CraftCount(R->Id)));
	Fact(TEXT("Pinned"), M->PinnedRecipeId() == R->Id ? FString(TEXT("Yes")) : FString(TEXT("No")));
	for (const FString& Tool : R->RequiredTools)
	{
		Fact(TEXT("Tool"), FAshfallCraftingText::ToolLine(M, Tool, StationId));
	}
	if (!R->OutputItemId.IsNone() && GetSession())
	{
		if (const FAshfallCharacterModel* Ch = GetSession()->GetCore().Character())
		{
			const FAshfallCharacterCatalog& Cat = Ch->Data();
			auto FormatModText = [&Cat](const FAshfallCharacterModifier& ModEntry)
			{
				if (FMath::Abs(ModEntry.Flat) > 1e-4f)
				{
					const float AbsV = FMath::Abs(ModEntry.Flat);
					const TCHAR* Sign = ModEntry.Flat >= 0.f ? TEXT("+") : TEXT("-");
					const bool bWhole = FMath::IsNearlyEqual(AbsV, FMath::RoundToFloat(AbsV), 0.01f);
					return bWhole
						? FString::Printf(TEXT("%s%d %s"), Sign, FMath::RoundToInt(AbsV), *Cat.Label(ModEntry.Stat))
						: FString::Printf(TEXT("%s%.1f %s"), Sign, AbsV, *Cat.Label(ModEntry.Stat));
				}
				return FString::Printf(TEXT("%+.0f%% %s"), ModEntry.Percent, *Cat.Label(ModEntry.Stat));
			};
			if (const FAshfallCharacterEquipment* Eq = Ch->Equipment(R->OutputItemId))
			{
				if (!Eq->Slots.IsEmpty())
				{
					TArray<FString> SlotNames;
					for (const FString& Sl : Eq->Slots)
					{
						const FAshfallCharacterSlot* SDef = Cat.Slots.FindByPredicate([&Sl](const FAshfallCharacterSlot& X) { return X.Id == Sl; });
						SlotNames.Add(SDef && !SDef->Label.IsEmpty() ? SDef->Label : Sl);
					}
					Fact(TEXT("Fits"), FString::Join(SlotNames, TEXT(", ")));
				}
				if (!Eq->InstallationFacility.IsEmpty()) { Fact(TEXT("Clinic"), Eq->InstallationFacility); }
				for (const FAshfallCharacterModifier& ModEntry : Eq->Modifiers) { Fact(TEXT("Bonus"), FormatModText(ModEntry)); }
			}
			else if (const FAshfallCharacterModification* CharMod = Ch->Modification(R->OutputItemId))
			{
				if (!CharMod->Slots.IsEmpty())
				{
					TArray<FString> SlotNames;
					for (const FString& Sl : CharMod->Slots)
					{
						const FAshfallCharacterSlot* SDef = Cat.Slots.FindByPredicate([&Sl](const FAshfallCharacterSlot& X) { return X.Id == Sl; });
						SlotNames.Add(SDef && !SDef->Label.IsEmpty() ? SDef->Label : Sl);
					}
					Fact(TEXT("Fits"), FString::Join(SlotNames, TEXT(", ")));
				}
				for (const FString& ST : CharMod->SocketTypes)
				{
					if (ST == TEXT("implant_core")) { Fact(TEXT("Socket"), TEXT("Core (Shining)")); }
					else if (ST == TEXT("implant_boost")) { Fact(TEXT("Socket"), TEXT("Boost (Bright)")); }
					else if (ST == TEXT("implant_tune")) { Fact(TEXT("Socket"), TEXT("Tune (Faded)")); }
				}
				for (const FAshfallCharacterModifier& ModEntry : CharMod->Modifiers) { Fact(TEXT("Bonus"), FormatModText(ModEntry)); }
			}
		}
	}

	FitButton = nullptr;
	if (const FAshfallCraftModifier* Mod = !R->OutputItemId.IsNone() ? M->Data().FindModifierByItem(R->OutputItemId) : nullptr)
	{
		FAshfallWeaponLoadout* Loadout = nullptr;
		for (const FString& WId : Mod->WeaponIds)
		{
			if (FAshfallWeaponLoadout* L = M->GetLoadout(WId))
			{
				if (!Loadout || M->HasWeapon(WId)) { Loadout = L; }
				if (M->HasWeapon(WId)) { break; }
			}
		}
		if (Loadout)
		{
			const FAshfallWeaponStats NowS = Loadout->Stats();
			const FAshfallWeaponStats AfterS = Loadout->Preview(Mod->Slot, Mod->ItemId);
			const FAshfallWeaponStats MaxS = FAshfallWeaponStats::DefaultMax();
			struct FCompRow { FString Label; float NowVal; float AfterVal; float MaxVal; bool bLowerBetter; const TCHAR* Unit; };
			TArray<FCompRow> RowsComp;
			auto AddComp = [&](const TCHAR* Name, float A, float B, float Cap, bool bLow, const TCHAR* Unit)
			{
				if (!FMath::IsNearlyEqual(A, B, 0.05f))
				{
					RowsComp.Add({ Name, A, B, FMath::Max(1.f, Cap), bLow, Unit });
				}
			};
			AddComp(TEXT("DAMAGE"), NowS.Damage, AfterS.Damage, MaxS.Damage, false, TEXT(""));
			AddComp(TEXT("ACCURACY"), NowS.Accuracy, AfterS.Accuracy, MaxS.Accuracy, false, TEXT(""));
			AddComp(TEXT("RANGE"), NowS.Range, AfterS.Range, MaxS.Range, false, TEXT(" m"));
			AddComp(TEXT("RECOIL"), NowS.Recoil, AfterS.Recoil, MaxS.Recoil, true, TEXT(""));
			AddComp(TEXT("SPREAD"), NowS.Spread, AfterS.Spread, MaxS.Spread, true, TEXT("°"));
			AddComp(TEXT("RPM"), NowS.FireInterval > 0.f ? 60.f / NowS.FireInterval : 0.f,
				AfterS.FireInterval > 0.f ? 60.f / AfterS.FireInterval : 0.f, 600.f, false, TEXT(""));
			AddComp(TEXT("ARMOUR PEN"), NowS.ArmourPenetration, AfterS.ArmourPenetration, FMath::Max(20.f, MaxS.ArmourPenetration), false, TEXT(""));
			if (RowsComp.Num() == 0)
			{
				RowsComp.Add({ TEXT("ACCURACY"), NowS.Accuracy, AfterS.Accuracy, MaxS.Accuracy, false, TEXT("") });
				RowsComp.Add({ TEXT("RECOIL"), NowS.Recoil, AfterS.Recoil, MaxS.Recoil, true, TEXT("") });
			}
			Facts->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("%s · NOW / WITH MOD / CHANGE"), *Loadout->WeaponName().ToUpper()),
				FontPx(EFace::CapsMedium, 10.f, 1.f), Cyan()))->SetPadding(FMargin(0.f, 16.f, 0.f, 6.f));
			for (const FCompRow& Row : RowsComp)
			{
				Facts->AddChildToVerticalBox(MakePaint(FVector2D(360.0, Larger(34.f)), [Row](AshfallDraw::FCtx& C, FVector2f S)
				{
					const FSlateFontInfo LF = FontPx(EFace::CapsMedium, 10.f, 0.4f, false);
					const FSlateFontInfo NF = AshfallFonts::Make(EFace::NumSemiBold, Larger(11.f));
					const float Delta = Row.AfterVal - Row.NowVal;
					const bool bBetter = Row.bLowerBetter ? (Delta < -0.01f) : (Delta > 0.01f);
					const bool bWorse = Row.bLowerBetter ? (Delta > 0.01f) : (Delta < -0.01f);
					const FLinearColor DeltaCol = bBetter ? Mint() : (bWorse ? AmberText() : WhiteDim());
					AshfallDraw::Text(C, Row.Label, LF, FVector2f(0.f, 0.f), WhiteDim());
					const FString Numbers = FString::Printf(TEXT("%.1f -> %.1f%s  (%s%.1f)"),
						Row.NowVal, Row.AfterVal, Row.Unit, Delta > 0.f ? TEXT("+") : TEXT(""), Delta);
					const FVector2f NS = AshfallDraw::Measure(Numbers, NF);
					AshfallDraw::Text(C, Numbers, NF, FVector2f(S.X - NS.X, 0.f), DeltaCol);
					const float BarW = S.X;
					PaintMeter(C, FVector2f(0.f, S.Y - 14.f), FVector2f(BarW, 3.f), Row.NowVal / Row.MaxVal, WhiteDim(), false);
					PaintMeter(C, FVector2f(0.f, S.Y - 8.f), FVector2f(BarW, 3.f), Row.AfterVal / Row.MaxVal, DeltaCol, false);
				}))->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
			}
			FString FitReason;
			const bool bCanFit = !bWorking && M->CanFit(Loadout->WeaponId(), Mod->ItemId, FitReason, StationId);
			TWeakObjectPtr<UAshfallFabricatorWidget> Weak(this);
			FitButton = MakeStationAction([]() { return FString(TEXT("Fit to weapon")); }, FString(), TEXT("modify"), false,
				[Weak]() { if (Weak.IsValid()) { Weak->FitMod(); } }, FVector2D(200.0, 38.0));
			FitButton->SetIsEnabled(bCanFit);
			Facts->AddChildToVerticalBox(FitButton)->SetPadding(FMargin(0.f, 12.f, 0.f, 4.f));
			NameForQa(FitButton, TEXT("fab-fit"));
			if (!bCanFit && !FitReason.IsEmpty())
			{
				Facts->AddChildToVerticalBox(MakeText(FitReason, FontPx(EFace::TextRegular, 11.f), WhiteDim(), true))->SetPadding(FMargin(0.f, 4.f, 0.f, 0.f));
			}
		}
	}
}

UAshfallButton* UAshfallFabricatorWidget::DefaultFocus() const
{
	if (const TObjectPtr<UAshfallButton>* Row = Rows.Find(Selected))
	{
		return Row->Get();
	}
	return CloseButton.Get();
}

void UAshfallFabricatorWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!IsVisible())
	{
		return;
	}
	// The session tick drives the craft timer (FAshfallSessionCore::DriveCraftTimer); the screen follows the job.
	const FAshfallCraftingModel* M = AshfallFab::Model(this);
	const bool bWorking = M && M->Job() != nullptr;
	if (bWorking != bWasWorking)
	{
		bWasWorking = bWorking;
		ListSignature.Reset();
		Refresh();
	}
}

void UAshfallFabricatorWidget::SelectRecipe(const FString& RecipeId)
{
	if (Selected != RecipeId)
	{
		Selected = RecipeId;
		Refresh();
	}
	if (UAshfallButton* Row = Rows.FindRef(RecipeId))
	{
		List->ScrollWidgetIntoView(Row, false);
	}
}

bool UAshfallFabricatorWidget::Fabricate()
{
	UAshfallSessionSubsystem* Session = GetSession();
	FAshfallCraftTimer* Timer = Session ? Session->GetCore().CraftTimer() : nullptr;
	if (!Timer || Selected.IsEmpty())
	{
		return false;
	}
	FString Reason;
	const bool bOk = Timer->Craft(Selected, StationId, StationTitle, Session->GetCore().Now(), Reason);
	Cue(bOk ? EAshfallCue::SystemSelect : EAshfallCue::Unavailable);
	if (!bOk)
	{
		ShowNotice(FAshfallCraftingText::Reason(Reason, Session->GetCore().Crafting(), Session->GetCore().Crafting() ? Session->GetCore().Crafting()->Recipe(Selected) : nullptr), true);
	}
	else
	{
		ShowNotice(Session->GetLastNotice(), false);
	}
	ListSignature.Reset();
	Refresh();
	return bOk;
}

bool UAshfallFabricatorWidget::CancelCraft()
{
	UAshfallSessionSubsystem* Session = GetSession();
	FAshfallCraftTimer* Timer = Session ? Session->GetCore().CraftTimer() : nullptr;
	const bool bOk = Timer && Timer->CancelCraft();
	Cue(bOk ? EAshfallCue::SystemSelect : EAshfallCue::Unavailable);
	if (bOk) { ShowNotice(Session->GetLastNotice(), false); }
	ListSignature.Reset();
	Refresh();
	return bOk;
}

bool UAshfallFabricatorWidget::TogglePin()
{
	FAshfallCraftingModel* M = AshfallFab::Model(this);
	if (!M || Selected.IsEmpty() || !M->Knows(Selected))
	{
		return false;
	}
	const bool bOk = M->SetPinnedRecipe(M->PinnedRecipeId() == Selected ? FString() : Selected);
	Cue(EAshfallCue::SystemToggle);
	Refresh();
	return bOk;
}

bool UAshfallFabricatorWidget::FitMod()
{
	FAshfallCraftingModel* M = AshfallFab::Model(this);
	const FAshfallCraftRecipe* R = M ? M->Recipe(Selected) : nullptr;
	const FAshfallCraftModifier* Mod = (R && !R->OutputItemId.IsNone()) ? M->Data().FindModifierByItem(R->OutputItemId) : nullptr;
	if (!M || !Mod)
	{
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	FString WeaponId;
	for (const FString& WId : Mod->WeaponIds)
	{
		if (M->HasWeapon(WId)) { WeaponId = WId; break; }
		if (WeaponId.IsEmpty()) { WeaponId = WId; }
	}
	FString Reason;
	const bool bOk = !WeaponId.IsEmpty() && M->TryFit(WeaponId, Mod->ItemId, Reason, StationId);
	Cue(bOk ? EAshfallCue::AnchorInstall : EAshfallCue::Unavailable);
	ShowNotice(bOk ? FString::Printf(TEXT("Fitted %s."), *FAshfallCraftingText::ItemName(M, Mod->ItemId)) : Reason, !bOk);
	ListSignature.Reset();
	Refresh();
	return bOk;
}

FReply UAshfallFabricatorWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::K || Key == EKeys::Gamepad_FaceButton_Top)
	{
		TogglePin();
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_FaceButton_Left)
	{
		FitMod();
		return FReply::Handled();
	}
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		// Esc first stops a running craft (nothing is used), then closes.
		const FAshfallCraftingModel* M = AshfallFab::Model(this);
		if (M && M->Job())
		{
			CancelCraft();
			return FReply::Handled();
		}
	}
	if ((Key == EKeys::Up || Key == EKeys::Down) && Rows.Num() > 0)
	{
		TArray<FString> Ids;
		Rows.GetKeys(Ids);
		// Rows keeps insertion order (list order).
		int32 At = Ids.IndexOfByKey(Selected);
		At = FMath::Clamp(At + (Key == EKeys::Down ? 1 : -1), 0, Ids.Num() - 1);
		SelectRecipe(Ids[At]);
		if (UAshfallButton* Row = Rows.FindRef(Ids[At])) { Row->Focus(GetOwningPlayer()); }
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallFabricatorWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetStringField(TEXT("station"), StationId);
	Out->SetStringField(TEXT("selected"), Selected);
	const FAshfallCraftingModel* M = AshfallFab::Model(this);
	const FAshfallCraftJob* Job = M ? M->Job() : nullptr;
	Out->SetStringField(TEXT("job"), Job ? Job->RecipeId : FString());
	Out->SetNumberField(TEXT("jobProgress"), Job && GetSession() ? Job->Progress(GetSession()->GetCore().Now()) : 0.0);
	Out->SetStringField(TEXT("pinned"), M ? M->PinnedRecipeId() : FString());
	Out->SetNumberField(TEXT("recipes"), Rows.Num());
}
