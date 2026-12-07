#include "UI/Stations/AshfallGarageModalWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Companion/AshfallPip.h"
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
#include "EngineUtils.h"
#include "Game/AshfallSessionCore.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "Vehicles/AshfallVehicle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallGarageModalWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallGarageUi
{
	constexpr float FrameW = 1320.f, FrameH = 820.f, ListW = 370.f;

	AAshfallPip* FindPip(const UWorld* World)
	{
		if (!World) return nullptr;
		if (TActorIterator<AAshfallPip> It(World); It) return *It;
		return nullptr;
	}
}

void UAshfallGarageModalWidget::SetTargetVehicle(AAshfallVehicle* InVehicle, EAshfallMuleSlot InitialSlot)
{
	TargetVehicle = InVehicle;
	SelectedSlot = InitialSlot;
	LastRebuildSignature.Reset();
}

void UAshfallGarageModalWidget::Opened()
{
	Super::Opened();
	LastRebuildSignature.Reset();
	ShowNotice(FString());
	Cue(EAshfallCue::LatticeOpen);
}

void UAshfallGarageModalWidget::CloseStation()
{
	if (OnClose) OnClose();
}

void UAshfallGarageModalWidget::SelectSlot(EAshfallMuleSlot Slot)
{
	SelectedSlot = Slot;
	if (AAshfallVehicle* V = TargetVehicle.Get())
	{
		if (Slot == EAshfallMuleSlot::Engine && !V->Model().Modular().bHoodOpen)
		{
			V->Model().ToggleHood();
		}
		else if (Slot == EAshfallMuleSlot::PowerCell && !V->Model().Modular().bCassetteExtracted)
		{
			V->Model().ToggleCassette();
		}
	}
	Cue(EAshfallCue::SystemSelect);
	LastRebuildSignature.Reset();
	Rebuild();
}

bool UAshfallGarageModalWidget::FitItem(FName ItemId)
{
	AAshfallVehicle* V = TargetVehicle.Get();
	if (!V) return false;
	FString Msg;
	const bool bOk = V->Model().TryInstallItem(SelectedSlot, ItemId, Msg);
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

bool UAshfallGarageModalWidget::RemoveCurrent()
{
	AAshfallVehicle* V = TargetVehicle.Get();
	if (!V) return false;
	FString Msg;
	const bool bOk = V->Model().TryRemovePart(SelectedSlot, Msg);
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

bool UAshfallGarageModalWidget::ToggleHood()
{
	AAshfallVehicle* V = TargetVehicle.Get();
	if (!V) return false;
	const bool bOpen = V->Model().ToggleHood();
	ShowNotice(bOpen ? TEXT("Mule hood propped open.") : TEXT("Mule hood latched closed."), false);
	Cue(EAshfallCue::SystemSelect);
	LastRebuildSignature.Reset();
	Rebuild();
	return true;
}

bool UAshfallGarageModalWidget::ToggleCassette()
{
	AAshfallVehicle* V = TargetVehicle.Get();
	if (!V) return false;
	const bool bOut = V->Model().ToggleCassette();
	ShowNotice(bOut ? TEXT("Nano-cell cassette slid out on rear rails.") : TEXT("Nano-cell tray slid shut."), false);
	Cue(EAshfallCue::SystemSelect);
	LastRebuildSignature.Reset();
	Rebuild();
	return true;
}

bool UAshfallGarageModalWidget::TogglePipMount()
{
	AAshfallVehicle* V = TargetVehicle.Get();
	AAshfallPip* Pip = AshfallGarageUi::FindPip(GetWorld());
	if (!V || !Pip)
	{
		ShowNotice(TEXT("Pip is not online or nearby."), true);
		Cue(EAshfallCue::Unavailable);
		return false;
	}
	FString Msg;
	const bool bOk = Pip->IsMountedOn(V) ? Pip->TryUnmountFromVehicle(Msg) : Pip->TryMountOnVehicle(V, Msg);
	ShowNotice(Msg, !bOk);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	LastRebuildSignature.Reset();
	Rebuild();
	return bOk;
}

void UAshfallGarageModalWidget::Build(UCanvasPanel* Root)
{
	using namespace AshfallGarageUi;
	TWeakObjectPtr<UAshfallGarageModalWidget> Weak(this);

	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(FrameW);
	Frame->SetHeightOverride(FrameH);
	AddToCanvas(Root, Frame, FAnchors(0.5f, 0.f), FVector2D(0.5, 0.0), FVector2D(0.0, 130.0));

	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(14.f, 8.f, 14.f, 0.f), BgPanelDeep(), WithAlpha(Cyan(), 0.75f), LineRegular);
		C.Layer += 1;
		AshfallDraw::Lines(C, { FVector2f(14.f, -1.f), FVector2f(480.f, -1.f), FVector2f(488.f, 4.f) }, WithAlpha(Cyan(), 0.9f), 1.5f);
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
	TitleText = MakeText(TEXT("BAY 01 // MULE MODULAR ASSEMBLY"), FontPx(EFace::CapsSemiBold, 16.f, 1.f), White());
	SubtitleText = MakeText(TEXT("Ward Engineering & Logistics · Strip, repair, and outfit your Yard Mule"), Font(T::Body), WhiteDim());
	Sign->AddChildToVerticalBox(TitleText);
	Sign->AddChildToVerticalBox(SubtitleText)->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	Head->AddChildToHorizontalBox(Sign)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint, [Weak]() { if (Weak.IsValid()) { Weak->CloseStation(); } }, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Head->AddChildToHorizontalBox(CloseButton)->SetVerticalAlignment(VAlign_Top);
	NameForQa(CloseButton, TEXT("garage-close"));
	NameForQa(TitleText, TEXT("garage-title"));
	Col->AddChildToVerticalBox(Head)->SetPadding(FMargin(0.f, 0.f, 0.f, 18.f));

	// Status + physical bay toggles
	UHorizontalBox* TopBar = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	StatusText = MakeText(FString(), FontPx(EFace::TextMedium, 13.f), White());
	TopBar->AddChildToHorizontalBox(StatusText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	NameForQa(StatusText, TEXT("garage-status"));

	HoodButton = MakeStationAction([Weak]()
	{
		const AAshfallVehicle* V = Weak.IsValid() ? Weak->TargetVehicle.Get() : nullptr;
		return V && V->Model().Modular().bHoodOpen ? FString(TEXT("Close Hood")) : FString(TEXT("Open Hood"));
	}, FString(), TEXT("craft"), false, [Weak]() { if (Weak.IsValid()) { Weak->ToggleHood(); } }, FVector2D(150.0, 36.0));
	CassetteButton = MakeStationAction([Weak]()
	{
		const AAshfallVehicle* V = Weak.IsValid() ? Weak->TargetVehicle.Get() : nullptr;
		return V && V->Model().Modular().bCassetteExtracted ? FString(TEXT("Seat Cell Tray")) : FString(TEXT("Pull Cell Tray"));
	}, FString(), TEXT("craft"), false, [Weak]() { if (Weak.IsValid()) { Weak->ToggleCassette(); } }, FVector2D(165.0, 36.0));
	PipButton = MakeStationAction([Weak]()
	{
		const AAshfallVehicle* V = Weak.IsValid() ? Weak->TargetVehicle.Get() : nullptr;
		const AAshfallPip* P = Weak.IsValid() ? AshfallGarageUi::FindPip(Weak->GetWorld()) : nullptr;
		return P && V && P->IsMountedOn(V) ? FString(TEXT("Unmount Pip")) : FString(TEXT("Mount Pip"));
	}, FString(), TEXT("link"), false, [Weak]() { if (Weak.IsValid()) { Weak->TogglePipMount(); } }, FVector2D(150.0, 36.0));
	for (UAshfallButton* B : { HoodButton.Get(), CassetteButton.Get(), PipButton.Get() })
	{
		TopBar->AddChildToHorizontalBox(B)->SetPadding(FMargin(10.f, 0.f, 0.f, 0.f));
	}
	NameForQa(HoodButton, TEXT("garage-hood"));
	NameForQa(CassetteButton, TEXT("garage-cassette"));
	NameForQa(PipButton, TEXT("garage-pip"));
	Col->AddChildToVerticalBox(TopBar)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));

	UHorizontalBox* Body = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	SlotList = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	SlotList->SetScrollbarThickness(FVector2D(3.0, 3.0));
	USizeBox* ListSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ListSize->SetWidthOverride(ListW);
	ListSize->SetContent(SlotList);
	Body->AddChildToHorizontalBox(ListSize)->SetPadding(FMargin(0.f, 0.f, 28.f, 0.f));

	UVerticalBox* Right = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Right->AddChildToVerticalBox(MakeNoticeRow(760.f, false))->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
	NameForQa(NoticeText, TEXT("garage-notice"));
	DetailBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Right->AddChildToVerticalBox(DetailBox)->SetPadding(FMargin(0.f, 0.f, 0.f, 16.f));
	StatsBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Right->AddChildToVerticalBox(StatsBox);
	Body->AddChildToHorizontalBox(Right)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	Col->AddChildToVerticalBox(Body)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	UHorizontalBox* Foot = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Foot->AddChildToHorizontalBox(MakeText(TEXT("WARD ENGINEERING & LOGISTICS"), FontPx(EFace::CapsMedium, 10.f, 1.f), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Foot->AddChildToHorizontalBox(MakeHints({ { TEXT("Tab"), TEXT("Select") }, { TEXT("Enter"), TEXT("Fit / Action") }, { TEXT("Esc"), TEXT("Close") } }, false));
	USizeBox* FootSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FootSize->SetHeightOverride(38.f);
	FootSize->SetContent(Foot);
	Col->AddChildToVerticalBox(FootSize)->SetPadding(FMargin(0.f, 10.f, 0.f, 0.f));
}

void UAshfallGarageModalWidget::Rebuild()
{
	const AAshfallVehicle* V = TargetVehicle.Get();
	if (!V)
	{
		LastRebuildSignature.Reset();
		StatusText->SetText(FText::FromString(TEXT("No Mule docked in Bay 1.")));
		return;
	}
	const FAshfallVehicleModel& M = V->Model();
	const FAshfallMuleModularState& Mod = M.Modular();
	const UAshfallSessionSubsystem* S = GetSession();
	const AAshfallPip* Pip = AshfallGarageUi::FindPip(GetWorld());

	FString Sig = FString::Printf(TEXT("%s|%d|%d|%d|%d|%d|%d|%d|"),
		*V->VehicleId, M.IsOwned() ? 1 : 0, M.IsRoadworthy() ? 1 : 0, FMath::RoundToInt(M.FuelMetres()),
		Mod.bHoodOpen ? 1 : 0, Mod.bCassetteExtracted ? 1 : 0, int32(SelectedSlot),
		(Pip && Pip->IsMountedOn(V)) ? 1 : 0);
	for (uint8 I = 0; I < uint8(EAshfallMuleSlot::Count); ++I)
	{
		Sig += Mod.GetSlot(EAshfallMuleSlot(I)).ToString() + TEXT(",");
	}
	if (S)
	{
		const FAshfallSessionCore& Core = S->GetCore();
		for (FName ItemId : FAshfallMuleModularState::CandidateItemsForSlot(SelectedSlot))
		{
			Sig += FString::Printf(TEXT("%s=%d;"), *ItemId.ToString(), Core.Shop().Quantity(ItemId));
		}
	}
	if (Sig == LastRebuildSignature)
	{
		return;
	}
	LastRebuildSignature = Sig;

	if (!M.IsOwned())
	{
		StatusText->SetText(FText::FromString(TEXT("STATUS: UNOWNED STARTER CHASSIS · Speak with Kess at Dispatch to purchase (2,725 cr)")));
		StatusText->SetColorAndOpacity(FSlateColor(Amber()));
	}
	else if (M.IsRoadworthy())
	{
		StatusText->SetText(FText::FromString(FString::Printf(TEXT("STATUS: ROADWORTHY · Range %.0f/%.0f m · Upgrades %d"), M.FuelMetres(), M.FuelCapacity(), Mod.UpgradeCount())));
		StatusText->SetColorAndOpacity(FSlateColor(Mint()));
	}
	else
	{
		StatusText->SetText(FText::FromString(TEXT("STATUS: NOT ROADWORTHY · Missing: ") + Mod.MissingRoadworthySummary()));
		StatusText->SetColorAndOpacity(FSlateColor(Amber()));
	}
	RebuildSlotList();
	RebuildDetail();
	ForceLayoutPrepass();
}

void UAshfallGarageModalWidget::RebuildSlotList()
{
	SlotList->ClearChildren();
	SlotButtons.Reset();
	ForgetQaNames(TEXT("garage-slot-"));
	const AAshfallVehicle* V = TargetVehicle.Get();
	if (!V) return;
	const FAshfallMuleModularState& Mod = V->Model().Modular();
	TWeakObjectPtr<UAshfallGarageModalWidget> Weak(this);

	for (uint8 I = 0; I < uint8(EAshfallMuleSlot::Count); ++I)
	{
		const EAshfallMuleSlot Slot = EAshfallMuleSlot(I);
		const FName Cur = Mod.GetSlot(Slot);
		const FString Label = FString::Printf(TEXT("%s  ·  %s"),
			*FAshfallMuleModularState::SlotDisplayName(Slot),
			*FAshfallMuleModularState::VariantDisplayName(Slot, Cur));
		UAshfallButton* Row = MakeChoiceRow(Label, Slot == SelectedSlot ? TEXT("check") : TEXT("craft"),
			[Weak, Slot]() { if (Weak.IsValid()) { Weak->SelectSlot(Slot); } }, FVector2D(348.0, 42.0));
		NameForQa(Row, FString::Printf(TEXT("garage-slot-%s"), *FAshfallMuleModularState::SlotId(Slot).ToString()));
		if (UScrollBoxSlot* SS = Cast<UScrollBoxSlot>(SlotList->AddChild(Row)))
		{
			SS->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
		}
		SlotButtons.Add(Row);
	}
}

void UAshfallGarageModalWidget::RebuildDetail()
{
	DetailBox->ClearChildren();
	StatsBox->ClearChildren();
	const AAshfallVehicle* V = TargetVehicle.Get();
	const UAshfallSessionSubsystem* S = GetSession();
	if (!V || !S) return;

	const FAshfallVehicleModel& M = V->Model();
	const FAshfallMuleModularState& Mod = M.Modular();
	const FAshfallSessionCore& Core = S->GetCore();
	const FName CurrentVar = Mod.GetSlot(SelectedSlot);
	TWeakObjectPtr<UAshfallGarageModalWidget> Weak(this);

	DetailBox->AddChildToVerticalBox(MakeText(FAshfallMuleModularState::SlotDisplayName(SelectedSlot).ToUpper(), FontPx(EFace::CapsSemiBold, 15.f, 0.8f), Cyan()))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	DetailBox->AddChildToVerticalBox(MakeText(TEXT("Installed: ") + FAshfallMuleModularState::VariantDisplayName(SelectedSlot, CurrentVar), FontPx(EFace::TextMedium, 14.f), White()))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));

	if (FAshfallMuleModularState::IsRemovableVariant(SelectedSlot, CurrentVar))
	{
		RemoveButton = MakeStationAction([]() { return FString(TEXT("Remove Installed Part to Pack")); }, FString(), TEXT("close"), false,
			[Weak]() { if (Weak.IsValid()) { Weak->RemoveCurrent(); } }, FVector2D(320.0, 36.0));
		NameForQa(RemoveButton, TEXT("garage-remove"));
		DetailBox->AddChildToVerticalBox(RemoveButton)->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
	}

	DetailBox->AddChildToVerticalBox(MakeText(TEXT("COMPATIBLE PARTS IN PACK"), FontPx(EFace::CapsMedium, 11.f, 0.8f), WhiteDim()))->SetPadding(FMargin(0.f, 4.f, 0.f, 6.f));
	const TArray<FName> Candidates = FAshfallMuleModularState::CandidateItemsForSlot(SelectedSlot);
	int32 AnyShown = 0;
	for (FName ItemId : Candidates)
	{
		const int32 Qty = Core.Shop().Quantity(ItemId);
		const FAshfallItemSpec* Spec = Core.Catalog().FindItem(ItemId);
		const FString ItemName = Spec ? Spec->Name : ItemId.ToString();
		FName Variant = NAME_None;
		FAshfallMuleModularState::VariantForItem(SelectedSlot, ItemId, Variant);
		const bool bEquipped = (Variant == CurrentVar);
		const FString BtnText = bEquipped
			? FString::Printf(TEXT("%s (Currently Fitted · %d in pack)"), *ItemName, Qty)
			: FString::Printf(TEXT("Fit %s (%d in pack)"), *ItemName, Qty);
		UAshfallButton* FitBtn = MakeStationAction([BtnText]() { return BtnText; }, FString(), TEXT("craft"), Qty > 0 && !bEquipped && M.IsOwned(),
			[Weak, ItemId]() { if (Weak.IsValid()) { Weak->FitItem(ItemId); } }, FVector2D(520.0, 38.0));
		FitBtn->SetIsEnabled(Qty > 0 && !bEquipped && M.IsOwned());
		NameForQa(FitBtn, FString::Printf(TEXT("garage-fit-%s"), *ItemId.ToString()));
		DetailBox->AddChildToVerticalBox(FitBtn)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
		if (Spec && !Spec->Description.IsEmpty())
		{
			DetailBox->AddChildToVerticalBox(MakeText(Spec->Description, Font(T::Body), WhiteDim()))->SetPadding(FMargin(12.f, 0.f, 0.f, 8.f));
		}
		++AnyShown;
	}
	if (AnyShown == 0)
	{
		DetailBox->AddChildToVerticalBox(MakeText(TEXT("No compatible parts cataloged for this slot."), Font(T::Body), WhiteDim()));
	}

	StatsBox->AddChildToVerticalBox(MakeText(TEXT("VEHICLE PERFORMANCE & HARDPOINTS"), FontPx(EFace::CapsMedium, 11.f, 0.8f), Cyan()))->SetPadding(FMargin(0.f, 6.f, 0.f, 6.f));
	const FString PerfLine = FString::Printf(
		TEXT("Top Speed: %.1f m/s   ·   Torque Mult: %.2fx   ·   Grip Mult: %.2fx   ·   Max Range: %.0f m   ·   Armor: %s"),
		M.ForwardSpeedLimit(), M.TorqueMultiplier(), M.GripMultiplier(), M.FuelCapacity(),
		Mod.Armor == TEXT("scrap_armor") ? TEXT("-60% Impact Dmg") : TEXT("Exposed"));
	StatsBox->AddChildToVerticalBox(MakeText(PerfLine, FontPx(EFace::TextRegular, 13.f), White()));
}

UAshfallButton* UAshfallGarageModalWidget::DefaultFocus() const
{
	return SlotButtons.Num() > 0 ? SlotButtons[0].Get() : CloseButton.Get();
}

FReply UAshfallGarageModalWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape)
	{
		CloseStation();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallGarageModalWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	if (const AAshfallVehicle* V = TargetVehicle.Get())
	{
		Out->SetStringField(TEXT("vehicleId"), V->VehicleId);
		Out->SetBoolField(TEXT("owned"), V->Model().IsOwned());
		Out->SetBoolField(TEXT("roadworthy"), V->Model().IsRoadworthy());
		Out->SetBoolField(TEXT("hoodOpen"), V->Model().Modular().bHoodOpen);
		Out->SetBoolField(TEXT("cassetteExtracted"), V->Model().Modular().bCassetteExtracted);
	}
	Out->SetStringField(TEXT("selectedSlot"), FAshfallMuleModularState::SlotId(SelectedSlot).ToString());
}
