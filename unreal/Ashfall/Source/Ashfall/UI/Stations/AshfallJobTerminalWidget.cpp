#include "UI/Stations/AshfallJobTerminalWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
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
#include "Game/AshfallQuestJournal.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/Stations/AshfallStationModels.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallJobTerminalWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallJobTerminalUi
{
	constexpr float FrameW = 1320.f, FrameH = 820.f, ListW = 450.f;

	const TCHAR* FilterLabel(int32 Index)
	{
		switch (Index)
		{
		case 1: return TEXT("ACTIVE");
		case 2: return TEXT("ROUTINE");
		case 3: return TEXT("HAZARDOUS");
		case 4: return TEXT("HIGH RISK");
		case 5: return TEXT("EXTREME");
		default: return TEXT("ALL");
		}
	}

	const TCHAR* HardnessNumeral(EAshfallJobHardness H)
	{
		switch (H)
		{
		case EAshfallJobHardness::Hazardous: return TEXT("[II]");
		case EAshfallJobHardness::HighRisk:  return TEXT("[III]");
		case EAshfallJobHardness::Extreme:   return TEXT("[IV]");
		default:                             return TEXT("[I]");
		}
	}

	FString RarityBadge(EAshfallItemRarity Rarity)
	{
		switch (Rarity)
		{
		case EAshfallItemRarity::Rare:     return TEXT("RARE PART REWARD");
		case EAshfallItemRarity::Uncommon: return TEXT("HARDWARE REWARD");
		default:                           return TEXT("BONUS ITEM");
		}
	}
}

FLinearColor UAshfallJobTerminalWidget::ColorForHardness(EAshfallJobHardness Hardness)
{
	switch (Hardness)
	{
	case EAshfallJobHardness::Hazardous: return AmberText();
	case EAshfallJobHardness::HighRisk:  return FLinearColor(1.0f, 0.50f, 0.16f, 1.f);
	case EAshfallJobHardness::Extreme:   return Red();
	default:                             return Mint();
	}
}

void UAshfallJobTerminalWidget::SetTerminalContext(const FString& InTerminalId, const FString& InTerminalLabel)
{
	TerminalId = InTerminalId.IsEmpty() ? FString(TEXT("job_terminal_01")) : InTerminalId;
	TerminalLabel = InTerminalLabel.IsEmpty() ? FString(TEXT("Job Terminal 01")) : InTerminalLabel;
	if (TitleText)
	{
		TitleText->SetText(FText::FromString(FString::Printf(TEXT("WARD JOB TERMINAL // %s"), *TerminalLabel.ToUpper())));
	}
	LastRebuildSignature.Reset();
}

void UAshfallJobTerminalWidget::Opened()
{
	Super::Opened();
	LastRebuildSignature.Reset();
	ShowNotice(FString());
	Cue(EAshfallCue::LatticeOpen);
}

void UAshfallJobTerminalWidget::CloseStation()
{
	if (OnClose) OnClose();
}

void UAshfallJobTerminalWidget::SelectFilter(int32 FilterIndex)
{
	SelectedFilter = FMath::Clamp(FilterIndex, 0, 5);
	Cue(EAshfallCue::SystemSelect);
	LastRebuildSignature.Reset();
	Rebuild();
}

void UAshfallJobTerminalWidget::SelectJob(const FString& JobId)
{
	SelectedJobId = JobId;
	Cue(EAshfallCue::SystemSelect);
	LastRebuildSignature.Reset();
	Rebuild();
}

bool UAshfallJobTerminalWidget::AcceptSelected()
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || !S->GetCore().Jobs() || SelectedJobId.IsEmpty()) return false;
	FString Msg;
	const bool bOk = S->GetCore().Jobs()->Accept(SelectedJobId, Msg);
	if (bOk)
	{
		S->GetCore().RebuildJournal();
		S->GetCore().MarkDirty();
	}
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

bool UAshfallJobTerminalWidget::TurnInSelected()
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || !S->GetCore().Jobs() || SelectedJobId.IsEmpty()) return false;
	FAshfallSessionCore& Core = S->GetCore();
	int32 Credits = 0;
	FName RewardItem;
	int32 RewardQty = 0;
	FString Msg;
	const bool bOk = Core.Jobs()->TurnIn(SelectedJobId, Core.Shop(), Core.Crafting(), Core.Loot(), Credits, RewardItem, RewardQty, Msg);
	if (bOk)
	{
		Core.RebuildJournal();
		Core.MarkDirty();
		Core.Notify(Msg, TerminalLabel);
	}
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

bool UAshfallJobTerminalWidget::TrackSelected()
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || !S->GetCore().Journal() || SelectedJobId.IsEmpty()) return false;
	S->GetCore().RebuildJournal();
	const bool bOk = S->GetCore().Journal()->Track(TEXT("job:") + SelectedJobId);
	const FString Msg = bOk ? TEXT("Contract tracked in journal & compass.") : TEXT("Unable to track this contract right now.");
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::SystemSelect : EAshfallCue::Unavailable);
	return bOk;
}

bool UAshfallJobTerminalWidget::AbandonSelected()
{
	UAshfallSessionSubsystem* S = GetSession();
	if (!S || !S->GetCore().IsReady() || !S->GetCore().Jobs() || SelectedJobId.IsEmpty()) return false;
	FString Msg;
	const bool bOk = S->GetCore().Jobs()->Abandon(SelectedJobId, Msg);
	if (bOk)
	{
		S->GetCore().RebuildJournal();
		S->GetCore().MarkDirty();
	}
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::SystemClose : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

void UAshfallJobTerminalWidget::Build(UCanvasPanel* Root)
{
	using namespace AshfallJobTerminalUi;
	TWeakObjectPtr<UAshfallJobTerminalWidget> Weak(this);

	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(FrameW);
	Frame->SetHeightOverride(FrameH);
	AddToCanvas(Root, Frame, FAnchors(0.5f, 0.f), FVector2D(0.5, 0.0), FVector2D(0.0, 130.0));

	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(14.f, 8.f, 14.f, 0.f), BgPanelDeep(), WithAlpha(Cyan(), 0.78f), LineRegular);
		C.Layer += 1;
		AshfallDraw::Lines(C, { FVector2f(14.f, -1.f), FVector2f(480.f, -1.f), FVector2f(488.f, 4.f) }, WithAlpha(Cyan(), 0.92f), 1.5f);
		AshfallDraw::Rect(C, FVector2f(34.f, 76.f), FVector2f(S.X - 68.f, 1.f), CyanFaint());
		AshfallDraw::Rect(C, FVector2f(34.f, S.Y - 56.f), FVector2f(S.X - 68.f, 1.f), WithAlpha(CyanFaint(), 0.7f));
	}))->SetHorizontalAlignment(HAlign_Fill);

	UVerticalBox* Col = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColSlot = Overlay->AddChildToOverlay(Col);
	ColSlot->SetPadding(FMargin(34.f, 18.f, 34.f, 10.f));
	ColSlot->SetVerticalAlignment(VAlign_Fill);

	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Head->AddChildToHorizontalBox(MakeIcon(TEXT("mission"), 26.f, Cyan()))->SetPadding(FMargin(0.f, 0.f, 14.f, 0.f));
	UVerticalBox* Sign = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	TitleText = MakeText(FString::Printf(TEXT("WARD JOB TERMINAL // %s"), *TerminalLabel.ToUpper()), FontPx(EFace::CapsSemiBold, 16.f, 1.f), White());
	SubtitleText = MakeText(TEXT("Ward Resident Contracts · Scavenger Dispatch Network"), Font(T::Body), WhiteDim());
	Sign->AddChildToVerticalBox(TitleText);
	Sign->AddChildToVerticalBox(SubtitleText)->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	Head->AddChildToHorizontalBox(Sign)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint,
		[Weak]() { if (Weak.IsValid()) { Weak->CloseStation(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Head->AddChildToHorizontalBox(CloseButton)->SetVerticalAlignment(VAlign_Top);
	NameForQa(CloseButton, TEXT("jobs-close"));
	NameForQa(TitleText, TEXT("jobs-title"));
	Col->AddChildToVerticalBox(Head)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));

	UHorizontalBox* TopBar = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	StatusText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f), White());
	TopBar->AddChildToHorizontalBox(StatusText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	NameForQa(StatusText, TEXT("jobs-status"));

	FilterButtons.Reset();
	for (int32 Idx = 0; Idx <= 5; ++Idx)
	{
		UAshfallButton* Chip = MakeTextButton(FilterLabel(Idx), FontPx(EFace::CapsSemiBold, 11.f, 0.5f), EAshfallLook::StationChip,
			[Weak, Idx]() { if (Weak.IsValid()) { Weak->SelectFilter(Idx); } }, FVector2D(0.0, 28.0));
		TopBar->AddChildToHorizontalBox(Chip)->SetPadding(FMargin(8.f, 0.f, 0.f, 0.f));
		NameForQa(Chip, FString::Printf(TEXT("jobs-filter-%d"), Idx));
		FilterButtons.Add(Chip);
	}
	Col->AddChildToVerticalBox(TopBar)->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));

	UHorizontalBox* Body = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	JobList = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	JobList->SetScrollbarThickness(FVector2D(3.0, 3.0));
	USizeBox* ListSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ListSize->SetWidthOverride(ListW);
	ListSize->SetContent(JobList);
	Body->AddChildToHorizontalBox(ListSize)->SetPadding(FMargin(0.f, 0.f, 28.f, 0.f));

	UVerticalBox* Right = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Right->AddChildToVerticalBox(MakeNoticeRow(760.f, false))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	NameForQa(NoticeText, TEXT("jobs-notice"));
	DetailBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Right->AddChildToVerticalBox(DetailBox)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Body->AddChildToHorizontalBox(Right)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	Col->AddChildToVerticalBox(Body)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	UHorizontalBox* Foot = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Foot->AddChildToHorizontalBox(MakeText(TEXT("WARD SCAVENGER CONTRACT NETWORK"), FontPx(EFace::CapsMedium, 10.f, 1.f), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Foot->AddChildToHorizontalBox(MakeHints({ { TEXT("Up/Down"), TEXT("Select") }, { TEXT("Enter"), TEXT("Accept / Turn In") }, { TEXT("Esc"), TEXT("Close") } }, false));
	USizeBox* FootSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FootSize->SetHeightOverride(38.f);
	FootSize->SetContent(Foot);
	Col->AddChildToVerticalBox(FootSize)->SetPadding(FMargin(0.f, 10.f, 0.f, 0.f));
}

TArray<const FAshfallJobDefinition*> UAshfallJobTerminalWidget::FilteredJobs() const
{
	TArray<const FAshfallJobDefinition*> Out;
	const UAshfallSessionSubsystem* S = GetSession();
	const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
	if (!Jobs) return Out;

	for (const FAshfallJobDefinition& D : Jobs->Catalog().Jobs)
	{
		const bool bActive = Jobs->IsActive(D.Id);
		if (SelectedFilter == 1 && !bActive) continue;
		if (SelectedFilter >= 2 && int32(D.Hardness) != SelectedFilter - 1) continue;
		Out.Add(&D);
	}

	const FAshfallShopModel& Shop = S->GetCore().Shop();
	Out.Sort([Jobs, &Shop](const FAshfallJobDefinition& A, const FAshfallJobDefinition& B)
	{
		const int32 RankA = Jobs->IsReadyToTurnIn(A.Id, Shop) ? 0 : (Jobs->IsActive(A.Id) ? 1 : 2);
		const int32 RankB = Jobs->IsReadyToTurnIn(B.Id, Shop) ? 0 : (Jobs->IsActive(B.Id) ? 1 : 2);
		if (RankA != RankB) return RankA < RankB;
		if (A.Hardness != B.Hardness) return uint8(A.Hardness) < uint8(B.Hardness);
		return A.RewardCredits < B.RewardCredits;
	});
	return Out;
}

void UAshfallJobTerminalWidget::Rebuild()
{
	const UAshfallSessionSubsystem* S = GetSession();
	const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
	if (!Jobs)
	{
		LastRebuildSignature.Reset();
		if (StatusText) StatusText->SetText(FText::FromString(TEXT("Job Terminal offline.")));
		return;
	}
	const FAshfallShopModel& Shop = S->GetCore().Shop();

	FString Sig = FString::Printf(TEXT("%s|%d|%s|%d|%d|%d|"),
		*TerminalId, SelectedFilter, *SelectedJobId,
		Jobs->ActiveJobs().Num(), Jobs->TotalCompleted(), Shop.GetCredits());
	for (const FAshfallActiveJobState& A : Jobs->ActiveJobs())
	{
		const FAshfallJobDefinition* Def = Jobs->Catalog().FindJob(A.Id);
		const int32 Have = Def && !Def->RequiredItemId.IsNone() ? Shop.Quantity(Def->RequiredItemId) : 0;
		Sig += FString::Printf(TEXT("%s:%d:%d:%d;"), *A.Id, A.Kills, Have, A.bPickupCollected ? 1 : 0);
	}
	if (Sig == LastRebuildSignature) return;
	LastRebuildSignature = Sig;

	StatusText->SetText(FText::FromString(FString::Printf(
		TEXT("ACTIVE: %d / %d   ·   COMPLETED: %d   ·   CREDITS: %d cr   ·   FILTER: %s"),
		Jobs->ActiveJobs().Num(), Jobs->MaxActiveJobs(), Jobs->TotalCompleted(), Shop.GetCredits(),
		AshfallJobTerminalUi::FilterLabel(SelectedFilter))));
	StatusText->SetColorAndOpacity(FSlateColor(Jobs->AnyReadyToTurnIn(Shop) ? Mint() : Cyan()));

	const TArray<const FAshfallJobDefinition*> Visible = FilteredJobs();
	if (Visible.Num() == 0)
	{
		SelectedJobId.Reset();
	}
	else if (!Visible.ContainsByPredicate([this](const FAshfallJobDefinition* D) { return D->Id == SelectedJobId; }))
	{
		SelectedJobId = Visible[0]->Id;
	}

	RebuildList(Visible);
	const FAshfallJobDefinition* SelectedDef = SelectedJobId.IsEmpty() ? nullptr : Jobs->Catalog().FindJob(SelectedJobId);
	RebuildDetail(SelectedDef);
	ForceLayoutPrepass();
}

void UAshfallJobTerminalWidget::RebuildList(const TArray<const FAshfallJobDefinition*>& VisibleJobs)
{
	JobList->ClearChildren();
	RowButtons.Reset();
	VisibleJobIds.Reset();
	ForgetQaNames(TEXT("job-row-"));

	const UAshfallSessionSubsystem* S = GetSession();
	const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
	if (!Jobs) return;
	const FAshfallShopModel& Shop = S->GetCore().Shop();
	TWeakObjectPtr<UAshfallJobTerminalWidget> Weak(this);

	for (const FAshfallJobDefinition* D : VisibleJobs)
	{
		const bool bReady = Jobs->IsReadyToTurnIn(D->Id, Shop);
		const bool bActive = Jobs->IsActive(D->Id);
		FName RewardItem;
		int32 RewardQty = 0;
		Jobs->EffectiveRewardItem(*D, RewardItem, RewardQty);
		const FAshfallItemSpec* RewardSpec = !RewardItem.IsNone() ? Shop.Spec(RewardItem) : nullptr;
		const bool bRare = RewardSpec && RewardSpec->Rarity == EAshfallItemRarity::Rare;

		const FString Tag = bReady ? TEXT("READY")
			: (bActive ? TEXT("ACTIVE")
			: (bRare ? FString::Printf(TEXT("%d cr + RARE"), D->RewardCredits)
			: FString::Printf(TEXT("%d cr"), D->RewardCredits)));
		const FString Label = FString::Printf(TEXT("%s %s  ·  %s"),
			AshfallJobTerminalUi::HardnessNumeral(D->Hardness), *D->Title, *Tag);
		const FString Icon = bReady ? TEXT("check") : (bActive ? TEXT("mission") : (bRare ? TEXT("critical") : TEXT("credits")));

		UAshfallButton* Row = MakeChoiceRow(Label, Icon,
			[Weak, Id = D->Id]() { if (Weak.IsValid()) { Weak->SelectJob(Id); } }, FVector2D(426.0, 42.0));
		NameForQa(Row, TEXT("job-row-") + D->Id);
		if (UScrollBoxSlot* SS = Cast<UScrollBoxSlot>(JobList->AddChild(Row)))
		{
			SS->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
		}
		RowButtons.Add(Row);
		VisibleJobIds.Add(D->Id);
	}

	if (VisibleJobs.Num() == 0)
	{
		JobList->AddChild(MakeText(TEXT("No contracts match this filter."), Font(T::Body), WhiteDim()));
	}
}

void UAshfallJobTerminalWidget::RebuildDetail(const FAshfallJobDefinition* Def)
{
	DetailBox->ClearChildren();
	ForgetQaNames(TEXT("job-accept"));
	ForgetQaNames(TEXT("job-turnin"));
	ForgetQaNames(TEXT("job-track"));
	ForgetQaNames(TEXT("job-abandon"));

	const UAshfallSessionSubsystem* S = GetSession();
	const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
	if (!Def || !Jobs)
	{
		DetailBox->AddChildToVerticalBox(MakeText(TEXT("Select a posted Ward resident contract on the left."), Font(T::Body), WhiteDim()));
		return;
	}

	const FAshfallSessionCore& Core = S->GetCore();
	const FAshfallShopModel& Shop = Core.Shop();
	const FAshfallActiveJobState* Active = Jobs->FindActive(Def->Id);
	const bool bActive = Active != nullptr;
	const bool bReady = Jobs->IsReadyToTurnIn(Def->Id, Shop);
	const int32 DoneCount = Jobs->CompletedCount(Def->Id);
	TWeakObjectPtr<UAshfallJobTerminalWidget> Weak(this);

	// Header badges: Hardness + Archetype + Completed counter
	UHorizontalBox* Badges = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Badges->AddChildToHorizontalBox(MakeText(FAshfallJobBoardModel::HardnessTierLabel(Def->Hardness),
		FontPx(EFace::CapsSemiBold, 12.f, 0.8f), ColorForHardness(Def->Hardness)))->SetPadding(FMargin(0.f, 0.f, 18.f, 0.f));
	Badges->AddChildToHorizontalBox(MakeText(FAshfallJobBoardModel::KindLabel(Def->Kind),
		FontPx(EFace::CapsMedium, 12.f, 0.6f), Cyan()))->SetPadding(FMargin(0.f, 0.f, 18.f, 0.f));
	if (DoneCount > 0)
	{
		Badges->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("COMPLETED %d×"), DoneCount),
			FontPx(EFace::CapsMedium, 12.f, 0.6f), WhiteDim()));
	}
	DetailBox->AddChildToVerticalBox(Badges)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));

	DetailBox->AddChildToVerticalBox(MakeText(Def->Title, FontPx(EFace::TextMedium, 20.f), White()))->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
	DetailBox->AddChildToVerticalBox(MakeText(
		FString::Printf(TEXT("CLIENT: %s   ·   OPERATING ZONE: %s"), *Def->Requester, *Def->Area),
		FontPx(EFace::TextRegular, 13.f), WhiteDim()))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));

	UTextBlock* BriefText = MakeText(Def->Brief, Font(T::Body), White(), true);
	BriefText->SetWrapTextAt(740.f);
	DetailBox->AddChildToVerticalBox(BriefText)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));

	// Requirements & Live Progress box
	DetailBox->AddChildToVerticalBox(MakeText(TEXT("CONTRACT REQUIREMENTS"), FontPx(EFace::CapsSemiBold, 11.f, 0.8f), Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	if (Def->RequiredKillCount > 0)
	{
		const int32 Kills = Active ? FMath::Min(Active->Kills, Def->RequiredKillCount) : 0;
		const FString TargetNoun = Def->RequiredKillDroid.Equals(TEXT("CinderHound"), ESearchCase::IgnoreCase)
			? TEXT("Wild Cinder Hounds")
			: (Def->RequiredKillDroid.Equals(TEXT("any_robot"), ESearchCase::IgnoreCase) ? TEXT("Any Feral Robots") : Def->RequiredKillDroid);
		const FString KillLine = bActive
			? FString::Printf(TEXT("• Eliminate %s: %d / %d"), *TargetNoun, Kills, Def->RequiredKillCount)
			: FString::Printf(TEXT("• Eliminate %d × %s"), Def->RequiredKillCount, *TargetNoun);
		DetailBox->AddChildToVerticalBox(MakeText(KillLine, FontPx(EFace::TextMedium, 14.f),
			(bActive && Kills >= Def->RequiredKillCount) ? Mint() : White()))->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
	}
	if (!Def->RequiredItemId.IsNone() && Def->RequiredItemCount > 0)
	{
		const FAshfallItemSpec* ReqSpec = Shop.Spec(Def->RequiredItemId);
		const FString ReqName = ReqSpec && !ReqSpec->Name.IsEmpty() ? ReqSpec->Name : Def->RequiredItemId.ToString();
		const int32 Have = Shop.Quantity(Def->RequiredItemId);
		const FString ItemLine = FString::Printf(TEXT("• Deliver %d × %s  (carrying %d)"), Def->RequiredItemCount, *ReqName, Have);
		DetailBox->AddChildToVerticalBox(MakeText(ItemLine, FontPx(EFace::TextMedium, 14.f),
			(Have >= Def->RequiredItemCount) ? Mint() : White()))->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
	}

	// Payouts & Rare Part Highlight Card
	DetailBox->AddChildToVerticalBox(MakeText(TEXT("CONTRACT PAYOUT"), FontPx(EFace::CapsSemiBold, 11.f, 0.8f), Cyan()))->SetPadding(FMargin(0.f, 2.f, 0.f, 6.f));
	DetailBox->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("+%d cr"), Def->RewardCredits),
		FontPx(EFace::NumSemiBold, 22.f), AmberText()))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));

	FName RewardItem;
	int32 RewardQty = 0;
	Jobs->EffectiveRewardItem(*Def, RewardItem, RewardQty);
	if (!RewardItem.IsNone() && RewardQty > 0)
	{
		const FAshfallItemSpec* RewSpec = Shop.Spec(RewardItem);
		const FString RewName = RewSpec && !RewSpec->Name.IsEmpty() ? RewSpec->Name : RewardItem.ToString();
		const EAshfallItemRarity Rarity = RewSpec ? RewSpec->Rarity : EAshfallItemRarity::Uncommon;
		const FLinearColor RarityCol = Rarity == EAshfallItemRarity::Rare ? AmberText() : CyanBright();

		UBorder* Card = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Card->SetBrushColor(WithAlpha(RarityCol, 0.10f));
		Card->SetPadding(FMargin(14.f, 10.f, 14.f, 10.f));
		UVerticalBox* CardCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		CardCol->AddChildToVerticalBox(MakeText(AshfallJobTerminalUi::RarityBadge(Rarity), FontPx(EFace::CapsSemiBold, 11.f, 0.8f), RarityCol))->SetPadding(FMargin(0.f, 0.f, 0.f, 3.f));
		CardCol->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("%d × %s"), RewardQty, *RewName), FontPx(EFace::TextMedium, 15.f), White()))->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
		if (RewSpec && !RewSpec->Description.IsEmpty())
		{
			UTextBlock* Desc = MakeText(RewSpec->Description, Font(T::Body), WhiteDim(), true);
			Desc->SetWrapTextAt(710.f);
			CardCol->AddChildToVerticalBox(Desc)->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
		}
		const FString Uses = AshfallStations::KnownUsesLine(RewardItem, Core.Crafting(), Core.Orders(), RewSpec, Jobs);
		if (!Uses.IsEmpty())
		{
			UTextBlock* UsesTxt = MakeText(Uses, FontPx(EFace::TextMedium, 11.f), Cyan(), true);
			UsesTxt->SetWrapTextAt(710.f);
			CardCol->AddChildToVerticalBox(UsesTxt);
		}
		Card->SetContent(CardCol);
		DetailBox->AddChildToVerticalBox(Card)->SetPadding(FMargin(0.f, 0.f, 0.f, 16.f));
	}

	// Actions
	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	if (!bActive)
	{
		const bool bCanAccept = Jobs->ActiveJobs().Num() < Jobs->MaxActiveJobs();
		UAshfallButton* AcceptBtn = MakeStationAction([]() { return FString(TEXT("Accept Contract")); }, TEXT("Enter"), TEXT("mission"), true,
			[Weak]() { if (Weak.IsValid()) { Weak->AcceptSelected(); } }, FVector2D(250.0, 40.0));
		AcceptBtn->SetIsEnabled(bCanAccept);
		NameForQa(AcceptBtn, TEXT("job-accept"));
		Actions->AddChildToHorizontalBox(AcceptBtn);
	}
	else if (bReady)
	{
		UAshfallButton* TurnInBtn = MakeStationAction([]() { return FString(TEXT("Turn In & Claim Payout")); }, TEXT("Enter"), TEXT("check"), true,
			[Weak]() { if (Weak.IsValid()) { Weak->TurnInSelected(); } }, FVector2D(280.0, 40.0));
		NameForQa(TurnInBtn, TEXT("job-turnin"));
		Actions->AddChildToHorizontalBox(TurnInBtn)->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));

		UAshfallButton* AbandonBtn = MakeStationAction([]() { return FString(TEXT("Abandon Contract")); }, FString(), TEXT("close"), false,
			[Weak]() { if (Weak.IsValid()) { Weak->AbandonSelected(); } }, FVector2D(210.0, 40.0));
		NameForQa(AbandonBtn, TEXT("job-abandon"));
		Actions->AddChildToHorizontalBox(AbandonBtn);
	}
	else
	{
		UAshfallButton* TrackBtn = MakeStationAction([]() { return FString(TEXT("Track in Journal")); }, FString(), TEXT("journal"), true,
			[Weak]() { if (Weak.IsValid()) { Weak->TrackSelected(); } }, FVector2D(230.0, 40.0));
		NameForQa(TrackBtn, TEXT("job-track"));
		Actions->AddChildToHorizontalBox(TrackBtn)->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));

		UAshfallButton* AbandonBtn = MakeStationAction([]() { return FString(TEXT("Abandon Contract")); }, FString(), TEXT("close"), false,
			[Weak]() { if (Weak.IsValid()) { Weak->AbandonSelected(); } }, FVector2D(210.0, 40.0));
		NameForQa(AbandonBtn, TEXT("job-abandon"));
		Actions->AddChildToHorizontalBox(AbandonBtn);
	}
	DetailBox->AddChildToVerticalBox(Actions);
}

UAshfallButton* UAshfallJobTerminalWidget::DefaultFocus() const
{
	return RowButtons.Num() > 0 ? RowButtons[0].Get() : CloseButton.Get();
}

FReply UAshfallJobTerminalWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape)
	{
		CloseStation();
		return FReply::Handled();
	}
	if (VisibleJobIds.Num() > 0 && (Key == EKeys::Up || Key == EKeys::Down))
	{
		const int32 Cur = VisibleJobIds.IndexOfByKey(SelectedJobId);
		const int32 Delta = Key == EKeys::Down ? 1 : -1;
		const int32 Next = Cur == INDEX_NONE ? 0 : (Cur + Delta + VisibleJobIds.Num()) % VisibleJobIds.Num();
		SelectJob(VisibleJobIds[Next]);
		return FReply::Handled();
	}
	if (Key == EKeys::Enter || Key == EKeys::Virtual_Accept)
	{
		const UAshfallSessionSubsystem* S = GetSession();
		const FAshfallJobBoardModel* Jobs = S && S->GetCore().IsReady() ? S->GetCore().Jobs() : nullptr;
		if (Jobs && !SelectedJobId.IsEmpty())
		{
			if (Jobs->IsReadyToTurnIn(SelectedJobId, S->GetCore().Shop())) TurnInSelected();
			else if (!Jobs->IsActive(SelectedJobId)) AcceptSelected();
			else TrackSelected();
			return FReply::Handled();
		}
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallJobTerminalWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetStringField(TEXT("terminalId"), TerminalId);
	Out->SetStringField(TEXT("selectedJobId"), SelectedJobId);
	Out->SetNumberField(TEXT("filter"), SelectedFilter);
	Out->SetNumberField(TEXT("visibleJobs"), VisibleJobIds.Num());
}
