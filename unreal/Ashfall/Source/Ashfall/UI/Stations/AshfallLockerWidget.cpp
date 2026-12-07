#include "UI/Stations/AshfallLockerWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/WrapBox.h"
#include "Dom/JsonObject.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Game/AshfallStashModel.h"
#include "InputCoreTypes.h"
#include "UI/AshfallTradeWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallLockerWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallLocker
{
	constexpr float CellW = 88.f, CellH = 80.f, Gap = 8.f, GridW = 5.f * 88.f + 4.f * 8.f, CardW = 300.f;
	FString Key(FName Id, bool bLocker) { return (bLocker ? TEXT("stash-locker-") : TEXT("stash-pack-")) + Id.ToString(); }
}

void UAshfallLockerWidget::Opened()
{
	Super::Opened();
	ShowNotice(FString());
	Selected = NAME_None;
	bSelectedInLocker = false;
	Signature.Reset();
}

void UAshfallLockerWidget::Build(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallLockerWidget> Weak(this);
	using namespace AshfallLocker;
	UAshfallPaint* Backing = MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		PaintSoftBacking(C, FVector2f(96.f, 88.f), FVector2f(1420.f, 840.f), 0.88f);
		C.Layer += 1;
	});
	UCanvasPanelSlot* BackSlot = Root->AddChildToCanvas(Backing);
	BackSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	BackSlot->SetOffsets(FMargin(0.f));

	UVerticalBox* Page = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	AddToCanvas(Root, Page, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(140.0, 120.0));
	UHorizontalBox* Columns = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Page->AddChildToVerticalBox(Columns);

	auto MakeHead = [&](const FString& Icon, const FString& Title, UVerticalBox* Col)
	{
		UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Head->AddChildToHorizontalBox(MakeIcon(Icon, 20.f, Cyan(), true))->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
		Head->AddChildToHorizontalBox(MakeText(Title, FontPx(EFace::CapsSemiBold, 16.f, 1.2f), White()))->SetVerticalAlignment(VAlign_Center);
		Col->AddChildToVerticalBox(Head);
		Col->AddChildToVerticalBox(MakePaint(FVector2D(GridW + 12.0, 3.0), [](AshfallDraw::FCtx& C, FVector2f S) { PaintRule(C, FVector2f::ZeroVector, S.X); }))->SetPadding(FMargin(0.f, 8.f, 0.f, 12.f));
	};
	auto MakeGrid = [&](UVerticalBox* Col) -> UWrapBox*
	{
		UWrapBox* Grid = WidgetTree->ConstructWidget<UWrapBox>(UWrapBox::StaticClass());
		Grid->SetInnerSlotPadding(FVector2D(Gap, Gap));
		Grid->SetWrapSize(GridW + 1.f);
		Grid->SetExplicitWrapSize(true);
		UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
		Scroll->SetScrollbarThickness(FVector2D(3.0, 3.0));
		Scroll->SetNavigationDestination(EDescendantScrollDestination::IntoView);
		Scroll->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
		Scroll->AddChild(Grid);
		USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Box->SetWidthOverride(GridW + 16.f);
		Box->SetHeightOverride(Larger(452.f));
		Box->SetContent(Scroll);
		Col->AddChildToVerticalBox(Box);
		return Grid;
	};

	// Field pack column.
	UVerticalBox* PackCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	MakeHead(TEXT("back-pack"), TEXT("FIELD PACK"), PackCol);
	PackCol->AddChildToVerticalBox(MakePaint(FVector2D(GridW, Larger(18.f)), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallLockerWidget* Self = Weak.Get())
		{
			if (const UAshfallSessionSubsystem* Session = Self->GetSession())
			{
				PaintPackReadout(C, FVector2f::ZeroVector, S.X, AshfallStations::Pack(Session->GetShop(), Session->GetCore().Character()), false, true);
			}
		}
	}))->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));
	PackGrid = MakeGrid(PackCol);
	Columns->AddChildToHorizontalBox(PackCol)->SetPadding(FMargin(0.f, 0.f, 24.f, 0.f));

	// Item card.
	Card = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlay* CardBox = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	CardBox->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(12.f, 0.f, 12.f, 0.f), BgPanel(), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 12.f, 1.5f, Cyan());
	}))->SetHorizontalAlignment(HAlign_Fill);
	UOverlaySlot* CardSlot = CardBox->AddChildToOverlay(Card);
	CardSlot->SetPadding(FMargin(16.f, 14.f, 16.f, 14.f));
	USizeBox* CardSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	CardSize->SetWidthOverride(CardW);
	CardSize->SetMinDesiredHeight(Larger(420.f));
	CardSize->SetContent(CardBox);
	Columns->AddChildToHorizontalBox(CardSize)->SetPadding(FMargin(0.f, 100.f, 24.f, 0.f));

	// Locker column.
	UVerticalBox* LockerCol = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	MakeHead(TEXT("home"), TEXT("HOME LOCKER"), LockerCol);
	LockerCounts = MakeText(FString(), FontPx(EFace::CapsMedium, 12.f, 0.4f), White());
	LockerCol->AddChildToVerticalBox(LockerCounts)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));
	NameForQa(LockerCounts, TEXT("stash-counts"));
	LockerGrid = MakeGrid(LockerCol);
	Columns->AddChildToHorizontalBox(LockerCol);

	SelectionText = MakeText(FString(), FontPx(EFace::TextRegular, 12.f), WhiteDim());
	Page->AddChildToVerticalBox(SelectionText)->SetPadding(FMargin(0.f, 20.f, 0.f, 10.f));
	NameForQa(SelectionText, TEXT("stash-selection"));

	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	StoreOne = MakeStationAction([]() { return FString(TEXT("Store 1")); }, FString(), TEXT("forward"), false, [Weak]() { if (Weak.IsValid()) { Weak->Move(false, true); } });
	StoreStack = MakeStationAction([Weak]() { return Weak.IsValid() ? Weak->StoreStackLabel : FString(); }, FString(), TEXT("forward"), false, [Weak]() { if (Weak.IsValid()) { Weak->Move(true, true); } }, FVector2D(170.0, 38.0));
	TakeOne = MakeStationAction([]() { return FString(TEXT("Take 1")); }, FString(), TEXT("back"), false, [Weak]() { if (Weak.IsValid()) { Weak->Move(false, false); } });
	TakeStack = MakeStationAction([Weak]() { return Weak.IsValid() ? Weak->TakeStackLabel : FString(); }, FString(), TEXT("back"), false, [Weak]() { if (Weak.IsValid()) { Weak->Move(true, false); } }, FVector2D(150.0, 38.0));
	StoreAllButton = MakeStationAction([]() { return FString(TEXT("Store all")); }, FString(), FString(), false, [Weak]() { if (Weak.IsValid()) { Weak->StoreAll(false); } });
	StoreSalvageButton = MakeStationAction([]() { return FString(TEXT("Store all salvage")); }, FString(), FString(), true, [Weak]() { if (Weak.IsValid()) { Weak->StoreAll(true); } });
	const TCHAR* Names[] = { TEXT("stash-store-one"), TEXT("stash-store-all"), TEXT("stash-take-one"), TEXT("stash-take-all"), TEXT("stash-store-everything"), TEXT("stash-store-salvage") };
	int32 I = 0;
	for (UAshfallButton* B : { StoreOne.Get(), StoreStack.Get(), TakeOne.Get(), TakeStack.Get(), StoreAllButton.Get(), StoreSalvageButton.Get() })
	{
		Actions->AddChildToHorizontalBox(B)->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
		NameForQa(B, Names[I++]);
	}
	Page->AddChildToVerticalBox(Actions)->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));
	Page->AddChildToVerticalBox(MakeNoticeRow(1100.f, true))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	NameForQa(NoticeText, TEXT("stash-notice"));
	Page->AddChildToVerticalBox(MakeHintsWithClose({ { TEXT("Shift"), TEXT("Move stack") }, { TEXT("Ctrl"), TEXT("Move one") }, { TEXT("L"), TEXT("Lock") } }, true, TEXT("Close"), TEXT("stash-close")));
}

UAshfallButton* UAshfallLockerWidget::DefaultFocus() const
{
	if (const TObjectPtr<UAshfallButton>* Cell = Cells.Find(AshfallLocker::Key(Selected, bSelectedInLocker)))
	{
		return Cell->Get();
	}
	return StoreSalvageButton.Get();
}

void UAshfallLockerWidget::Select(FName Id, bool bLocker)
{
	if (Selected != Id || bSelectedInLocker != bLocker)
	{
		Selected = Id;
		bSelectedInLocker = bLocker;
		Refresh();
	}
}

void UAshfallLockerWidget::FillGrid(UWrapBox* Grid, const TArray<TPair<FName, int32>>& Stacks, bool bLocker, int32 MinCells)
{
	using namespace AshfallLocker;
	TWeakObjectPtr<UAshfallLockerWidget> Weak(this);
	UAshfallSessionSubsystem* Session = GetSession();
	Grid->ClearChildren();
	for (const TPair<FName, int32>& Stack : Stacks)
	{
		const FName Id = Stack.Key;
		const FAshfallItemSpec* Spec = Session ? Session->GetShop().Spec(Id) : nullptr;
		UTexture2D* Picture = Spec ? UAshfallTradeWidget::ItemPicture(Spec->Icon) : nullptr;
		const FString Fallback = IconFor(Spec);
		const FString CellKey = Key(Id, bLocker);
		UAshfallButton* Cell = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		Cell->MinSize = FVector2D(CellW, CellH);
		Cell->Look = [Weak, Id, bLocker, Picture, Fallback](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const UAshfallLockerWidget* Self = Weak.Get();
			const UAshfallSessionSubsystem* Ses = Self ? Self->GetSession() : nullptr;
			const int32 N = !Ses ? 0 : (bLocker ? Ses->GetCore().Stash().Quantity(Id) : Ses->GetShop().Quantity(Id));
			PaintTile(C, S, Picture, Fallback, N, Self && Self->Selected == Id && Self->bSelectedInLocker == bLocker, St.FocusAlpha, St.bHovered, Ses && Ses->GetCore().Locks().IsLocked(Id));
		};
		Cell->OnClicked = [Weak, Id, bLocker, CellKey]()
		{
			UAshfallLockerWidget* Self = Weak.Get();
			if (!Self) { return; }
			const FModifierKeysState Mods = FSlateApplication::Get().GetModifierKeys();
			const double Now = FSlateApplication::Get().GetCurrentTime();
			const bool bDouble = Self->LastClickKey == CellKey && Now - Self->LastClick < 0.35;
			Self->LastClickKey = CellKey;
			Self->LastClick = Now;
			Self->Selected = Id;
			Self->bSelectedInLocker = bLocker;
			if (Mods.IsShiftDown() || bDouble) { Self->Move(true, !bLocker); }
			else if (Mods.IsControlDown()) { Self->Move(false, !bLocker); }
			else { Self->Refresh(); }
		};
		Cell->OnKeyActivate = [Weak, Id, bLocker]() { if (UAshfallLockerWidget* Self = Weak.Get()) { Self->Selected = Id; Self->bSelectedInLocker = bLocker; Self->Move(false, !bLocker); } };
		TWeakObjectPtr<UAshfallButton> WeakCell(Cell);
		Cell->OnFocused = [Weak, WeakCell, Id, bLocker]() { if (UAshfallLockerWidget* Self = Weak.Get()) { Self->RememberFocus(WeakCell.Get()); Self->Select(Id, bLocker); } };
		Grid->AddChildToWrapBox(Cell);
		Cells.Add(CellKey, Cell);
		NameForQa(Cell, CellKey);
	}
	for (int32 I = Stacks.Num(); I < MinCells; ++I)
	{
		Grid->AddChildToWrapBox(MakePaint(FVector2D(CellW, CellH), [](AshfallDraw::FCtx& C, FVector2f S) { PaintTile(C, S, nullptr, FString(), 0, false, 0.f, false, false, true); }));
	}
}

void UAshfallLockerWidget::Rebuild()
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !PackGrid)
	{
		return;
	}
	const FAshfallShopModel& Shop = Session->GetShop();
	FAshfallStashModel& Stash = Session->GetCore().Stash();
	TArray<TPair<FName, int32>> Pack;
	for (const FAshfallShopModel::FChange& C : Shop.Carried()) { if (C.Value > 0) { Pack.Add(TPair<FName, int32>(C.Key, C.Value)); } }
	const TArray<TPair<FName, int32>> Stored = Stash.Stored();
	if (!Selected.IsNone() && (bSelectedInLocker ? Stash.Quantity(Selected) : Shop.Quantity(Selected)) <= 0)
	{
		// The stack went across: follow it.
		if ((bSelectedInLocker ? Shop.Quantity(Selected) : Stash.Quantity(Selected)) > 0) { bSelectedInLocker = !bSelectedInLocker; }
		else { Selected = NAME_None; }
	}
	if (Selected.IsNone() && Pack.Num() > 0) { Selected = Pack[0].Key; bSelectedInLocker = false; }
	else if (Selected.IsNone() && Stored.Num() > 0) { Selected = Stored[0].Key; bSelectedInLocker = true; }

	FString Sig;
	for (const TPair<FName, int32>& P : Pack) { Sig += TEXT("p") + P.Key.ToString() + FString::FromInt(P.Value) + TEXT(";"); }
	for (const TPair<FName, int32>& P : Stored) { Sig += TEXT("l") + P.Key.ToString() + FString::FromInt(P.Value) + TEXT(";"); }
	if (Sig != Signature)
	{
		Signature = Sig;
		Cells.Reset();
		ForgetQaNames(TEXT("stash-pack-"));
		ForgetQaNames(TEXT("stash-locker-"));
		const int32 PackSlots = Session->GetCore().Character() ? Session->GetCore().Character()->PackSlotCapacity() : 25;
		FillGrid(PackGrid, Pack, false, FMath::Max(25, FMath::Min(PackSlots, 60)));
		FillGrid(LockerGrid, Stored, true, FMath::Min(Stash.GetSlotCapacity(), 40));
		bFocusPending = true;
	}
	LockerCounts->SetText(FText::FromString(FString::Printf(TEXT("%d / %d STACKS     %d items"), Stash.SlotsUsed(), Stash.GetSlotCapacity(), Stash.TotalItems())));
	const FAshfallItemSpec* Spec = Selected.IsNone() ? nullptr : Shop.Spec(Selected);
	const int32 InPack = Spec ? Shop.Quantity(Selected) : 0;
	const int32 InLocker = Spec ? Stash.Quantity(Selected) : 0;
	FString Line = TEXT("Select a stack in your pack or the locker.");
	if (Spec)
	{
		Line = FString::Printf(TEXT("%s · %d %s · %.2g kg each"), *Spec->Name, bSelectedInLocker ? InLocker : InPack, bSelectedInLocker ? TEXT("in the locker") : TEXT("in your pack"), Spec->WeightKg);
		const bool bSalvage = AshfallStations::IsSalvage(Spec, Session->GetCatalog().Consumable(Selected) != nullptr,
			Session->GetCore().Character() && Session->GetCore().Character()->Equipment(Selected) != nullptr, Session->GetCore().Crafting() ? &Session->GetCore().Crafting()->Data() : nullptr);
		if (bSalvage) { Line += TEXT(" · salvage"); }
		if (Session->GetCore().Locks().IsLocked(Selected)) { Line += TEXT(" · locked"); }
	}
	SelectionText->SetText(FText::FromString(Line));
	const bool bFromPack = Spec && !bSelectedInLocker && InPack > 0;
	const bool bFromLocker = Spec && bSelectedInLocker && InLocker > 0;
	StoreStackLabel = bFromPack ? FString::Printf(TEXT("Store stack · %d"), InPack) : FString(TEXT("Store stack"));
	TakeStackLabel = bFromLocker ? FString::Printf(TEXT("Take stack · %d"), InLocker) : FString(TEXT("Take stack"));
	StoreOne->SetIsEnabled(bFromPack);
	StoreStack->SetIsEnabled(bFromPack);
	TakeOne->SetIsEnabled(bFromLocker);
	TakeStack->SetIsEnabled(bFromLocker);
	StoreAllButton->SetIsEnabled(Pack.Num() > 0);
	StoreSalvageButton->SetIsEnabled(Pack.Num() > 0);
	RebuildCard();
}

void UAshfallLockerWidget::RebuildCard()
{
	Card->ClearChildren();
	const UAshfallSessionSubsystem* Session = GetSession();
	const FAshfallItemSpec* Spec = Session && !Selected.IsNone() ? Session->GetShop().Spec(Selected) : nullptr;
	if (!Spec)
	{
		Card->AddChildToVerticalBox(MakeText(TEXT("Nothing selected."), Font(T::Body), WhiteDim()));
		return;
	}
	const FString Fallback = IconFor(Spec);
	UTexture2D* Picture = UAshfallTradeWidget::ItemPicture(Spec->Icon);
	UHorizontalBox* NameRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	NameRow->AddChildToHorizontalBox(MakePaint(FVector2D(30.0, 30.0), [Fallback](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 4.f, 4.f, 4.f), BgCell(), CyanDim(), 1.f);
		C.Layer += 1;
		AshfallDraw::Icon(C, Fallback, FVector2f(6.f, 6.f), FVector2f(18.f, 18.f), Cyan());
	}))->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
	UVerticalBox* Names = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UTextBlock* NameText = MakeText(Spec->Name, Font(T::Value), White());
	Names->AddChildToVerticalBox(NameText);
	Names->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("%d carried · %d in the locker"), Session->GetShop().Quantity(Selected), Session->GetCore().Stash().Quantity(Selected)), FontPx(EFace::TextRegular, 11.f), WhiteDim()));
	NameRow->AddChildToHorizontalBox(Names)->SetVerticalAlignment(VAlign_Center);
	Card->AddChildToVerticalBox(NameRow);
	NameForQa(NameText, TEXT("stash-card-name"));
	Card->AddChildToVerticalBox(MakePaint(FVector2D(AshfallLocker::CardW - 32.0, 96.0), [Picture, Fallback](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 8.f, 0.f), WithAlpha(Backing(), 0.5f), WithAlpha(CyanFaint(), 1.f), 1.f);
		C.Layer += 1;
		const float Side = S.Y - 20.f;
		if (Picture) { AshfallDraw::Texture(C, Picture, FVector2f((S.X - Side) * 0.5f, 10.f), FVector2f(Side, Side), FLinearColor::White); }
		else { AshfallDraw::Icon(C, Fallback, FVector2f((S.X - 40.f) * 0.5f, (S.Y - 40.f) * 0.5f), FVector2f(40.f, 40.f), CyanDim()); }
	}))->SetPadding(FMargin(0.f, 12.f, 0.f, 12.f));
	if (Spec->SellPrice > 0)
	{
		UTextBlock* Buys = MakeText(FString::Printf(TEXT("Counters buy this for %d cr"), Spec->SellPrice), FontPx(EFace::TextMedium, 12.f), AmberText());
		Buys->SetWrapTextAt(AshfallLocker::CardW - 32.f);
		Card->AddChildToVerticalBox(Buys)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	}
	Card->AddChildToVerticalBox(MakeText(TEXT("ITEM"), FontPx(EFace::CapsMedium, 10.f, 1.f), Cyan()));
	auto Fact = [&](const FString& L, const FString& V)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Row->AddChildToHorizontalBox(MakeText(L, Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Row->AddChildToHorizontalBox(MakeText(V, Font(T::Data), White()));
		Card->AddChildToVerticalBox(Row)->SetPadding(FMargin(0.f, 3.f, 0.f, 0.f));
	};
	Fact(TEXT("Weight"), FString::Printf(TEXT("%.2f kg each"), Spec->WeightKg));
	Fact(TEXT("Stack"), Spec->MaxStack > 0 ? FString::Printf(TEXT("up to %d"), Spec->MaxStack) : FString(TEXT("no limit")));
	Fact(TEXT("Sells for"), FString::Printf(TEXT("%d cr"), Spec->SellPrice));
	const FString Uses = AshfallStations::KnownUsesLine(Selected, Session->GetCore().Crafting(), Session->GetCore().Orders(), Spec, Session->GetCore().Jobs());
	if (!Uses.IsEmpty())
	{
		UTextBlock* UsesText = MakeText(Uses, FontPx(EFace::TextMedium, 11.f), Cyan(), true);
		UsesText->SetWrapTextAt(AshfallLocker::CardW - 32.f);
		Card->AddChildToVerticalBox(UsesText)->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));
	}
	UTextBlock* Description = MakeText(Spec->Description, Font(T::Body), WhiteDim());
	Description->SetWrapTextAt(AshfallLocker::CardW - 32.f);
	Card->AddChildToVerticalBox(Description)->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
}

void UAshfallLockerWidget::Move(bool bAll, bool bStore)
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || Selected.IsNone() || bSelectedInLocker == bStore)
	{
		Cue(EAshfallCue::Unavailable);
		return;
	}
	FAshfallStashModel& Stash = Session->GetCore().Stash();
	int32 Count = bAll ? (bStore ? Session->GetShop().Quantity(Selected) : Stash.TakeableCount(Session->GetShop(), Selected)) : 1;
	if (!bStore && bAll && Count < 1) { Count = 1; }
	const bool bOk = Session->MoveStash(Selected, Count, bStore);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	ShowNotice(Session->GetLastNotice(), !bOk);
	Refresh();
}

int32 UAshfallLockerWidget::StoreAll(bool bSalvageOnly)
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session)
	{
		return 0;
	}
	FAshfallSessionCore& Core = Session->GetCore();
	TArray<TPair<FName, int32>> Candidates;
	for (const FAshfallShopModel::FChange& C : Core.Shop().Carried())
	{
		if (C.Value <= 0) { continue; }
		if (bSalvageOnly)
		{
			const FAshfallItemSpec* Spec = Core.Shop().Spec(C.Key);
			if (!AshfallStations::IsSalvage(Spec, Core.Catalog().Consumable(C.Key) != nullptr, Core.Character() && Core.Character()->Equipment(C.Key) != nullptr,
				Core.Crafting() ? &Core.Crafting()->Data() : nullptr)) { continue; }
		}
		Candidates.Add(TPair<FName, int32>(C.Key, C.Value));
	}
	const AshfallStations::FStoreMany R = AshfallStations::StoreMany(Candidates,
		[&Core](FName Id) { return Core.Locks().IsLocked(Id); },
		[Session, &Core](FName Id, int32 N, FString& OutReason)
		{
			const bool bOk = Session->MoveStash(Id, N, true);
			OutReason = bOk ? FString(TEXT("ok")) : (Core.Stash().SlotsUsed() >= Core.Stash().GetSlotCapacity() && Core.Stash().Quantity(Id) == 0 ? FString(TEXT("locker_full")) : FString(TEXT("refused")));
			return bOk;
		},
		Core.Stash().GetSlotCapacity(), bSalvageOnly ? TEXT("salvage") : TEXT("items"),
		bSalvageOnly ? TEXT("No salvage or crafting parts in your pack.") : TEXT("Your pack is empty."),
		[&Core](FName Id) { const FAshfallItemSpec* S = Core.Shop().Spec(Id); return S ? S->Name : Id.ToString(); });
	Core.Notify(R.Text, TEXT("Home locker"));
	ShowNotice(R.Text, R.bRefused);
	Cue(R.Kinds > 0 ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	Refresh();
	return R.Kinds;
}

FReply UAshfallLockerWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if ((Key == EKeys::L || Key == EKeys::Gamepad_FaceButton_Top) && !Selected.IsNone())
	{
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			Session->ToggleLock(Selected);
			Refresh();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_FaceButton_Left && !Selected.IsNone())
	{
		Move(false, !bSelectedInLocker);
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallLockerWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetStringField(TEXT("selected"), Selected.ToString());
	Out->SetBoolField(TEXT("selectedInLocker"), bSelectedInLocker);
	if (const UAshfallSessionSubsystem* Session = GetSession())
	{
		TSharedRef<FJsonObject> Stored = MakeShared<FJsonObject>();
		for (const TPair<FName, int32>& P : Session->GetCore().Stash().Stored()) { Stored->SetNumberField(P.Key.ToString(), P.Value); }
		Out->SetObjectField(TEXT("locker"), Stored);
		Out->SetNumberField(TEXT("slotsUsed"), Session->GetCore().Stash().SlotsUsed());
		Out->SetNumberField(TEXT("slotCapacity"), Session->GetCore().Stash().GetSlotCapacity());
	}
}
