#include "UI/Stations/AshfallLootWidget.h"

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
#include "Components/WrapBox.h"
#include "Components/WrapBoxSlot.h"
#include "Dom/JsonObject.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallItemLocks.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/AshfallTradeWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallLootWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallLoot
{
	constexpr float ColumnW = 500.f, TileW = 78.f, TileH = 64.f;
}

void UAshfallLootWidget::SetSource(const AshfallStations::FAshfallLootWindow& InWindow, TSharedPtr<FAshfallSalvageContents> InOwned, TWeakObjectPtr<AActor> InAnchor)
{
	LootWindow = InWindow;
	Owned = InOwned;
	if (Owned.IsValid())
	{
		LootWindow.Contents = Owned.Get();
	}
	Anchor = InAnchor;
	Selected = NAME_None;
	Hovered = NAME_None;
	Signature.Reset();
}

void UAshfallLootWidget::Opened()
{
	Super::Opened();
	ShowNotice(FString());
	Selected = NAME_None;
	Signature.Reset();
}

void UAshfallLootWidget::Build(UCanvasPanel* Root)
{
	TWeakObjectPtr<UAshfallLootWidget> Weak(this);
	const float W = LargerText() ? 556.f : AshfallLoot::ColumnW;
	// Soft backing behind the column (RULES 7), feathered past the column on every side.
	UAshfallPaint* Backing = MakePaint(FVector2D(10.0, 10.0), [W](AshfallDraw::FCtx& C, FVector2f S)
	{
		PaintSoftBacking(C, FVector2f(S.X - W - 64.f - 32.f, 108.f), FVector2f(W + 64.f, 540.f), 0.86f);
		C.Layer += 1;
	});
	UCanvasPanelSlot* BackSlot = Root->AddChildToCanvas(Backing);
	BackSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
	BackSlot->SetOffsets(FMargin(0.f));

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	USizeBox* ColumnSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	ColumnSize->SetWidthOverride(W);
	ColumnSize->SetContent(Column);
	AddToCanvas(Root, ColumnSize, FAnchors(1.f, 0.f), FVector2D(1.0, 0.0), FVector2D(-64.0, 132.0));

	// Head: loot icon, SOURCE, counts; then the rule.
	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Head->AddChildToHorizontalBox(MakeIcon(TEXT("loot"), 18.f, Cyan(), true))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	HeadingText = MakeText(TEXT("SALVAGE"), FontPx(EFace::CapsSemiBold, 15.f, 1.2f), White());
	Head->AddChildToHorizontalBox(HeadingText)->SetVerticalAlignment(VAlign_Center);
	CountsText = MakeText(FString(), Font(T::Body), WhiteDim());
	UHorizontalBoxSlot* CountsSlot = Head->AddChildToHorizontalBox(CountsText);
	CountsSlot->SetVerticalAlignment(VAlign_Center);
	CountsSlot->SetPadding(FMargin(8.f, 2.f, 0.f, 0.f));
	Column->AddChildToVerticalBox(Head);
	Column->AddChildToVerticalBox(MakePaint(FVector2D(W, 3.0), [](AshfallDraw::FCtx& C, FVector2f S) { PaintRule(C, FVector2f::ZeroVector, S.X); }))->SetPadding(FMargin(0.f, 6.f, 0.f, 10.f));
	NameForQa(HeadingText, TEXT("loot-heading"));
	NameForQa(CountsText, TEXT("loot-counts"));

	Tiles = WidgetTree->ConstructWidget<UWrapBox>(UWrapBox::StaticClass());
	Tiles->SetInnerSlotPadding(FVector2D(6.0, 6.0));
	Tiles->SetWrapSize(W);
	Tiles->SetExplicitWrapSize(true);
	Column->AddChildToVerticalBox(Tiles)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));

	Card = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlay* CardBox = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	CardBox->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(10.f, 0.f, 10.f, 0.f), BgPanel(), CyanDim(), LineRegular);
		C.Layer += 1;
		AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 10.f, 1.5f, Cyan());
	}))->SetHorizontalAlignment(HAlign_Fill);
	UOverlaySlot* CardSlot = CardBox->AddChildToOverlay(Card);
	CardSlot->SetPadding(FMargin(12.f, 10.f, 12.f, 10.f));
	Column->AddChildToVerticalBox(CardBox)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));

	Column->AddChildToVerticalBox(MakePaint(FVector2D(W, Larger(18.f)), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallLootWidget* Self = Weak.Get())
		{
			if (const UAshfallSessionSubsystem* Session = Self->GetSession())
			{
				PaintPackReadout(C, FVector2f::ZeroVector, S.X, AshfallStations::Pack(Session->GetShop(), Session->GetCore().Character()), false, true);
			}
		}
	}))->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	SelectionText = MakeText(FString(), FontPx(EFace::TextRegular, 11.f), WhiteDim());
	Column->AddChildToVerticalBox(SelectionText)->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	NameForQa(SelectionText, TEXT("loot-selection"));

	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	TakeAllButton = MakeStationAction([]() { return FString(TEXT("Take all")); }, TEXT("R"), FString(), true, [Weak]() { if (Weak.IsValid()) { Weak->TakeAll(); } }, FVector2D(0.0, 32.0));
	TakeStackButton = MakeStationAction([Weak]() { return Weak.IsValid() ? Weak->TakeStackLabel : FString(); }, TEXT("T"), FString(), false, [Weak]() { if (Weak.IsValid() && !Weak->Selected.IsNone()) { Weak->Take(Weak->Selected, MAX_int32); } }, FVector2D(108.0, 32.0));
	TakeOneButton = MakeStationAction([]() { return FString(TEXT("Take 1")); }, FString(), FString(), false, [Weak]() { if (Weak.IsValid() && !Weak->Selected.IsNone()) { Weak->Take(Weak->Selected, 1); } }, FVector2D(0.0, 32.0));
	InventoryButton = MakeStationAction([]() { return FString(TEXT("Pack")); }, TEXT("I"), FString(), false, [Weak]()
	{
		if (UAshfallLootWidget* Self = Weak.Get())
		{
			if (UAshfallSessionSubsystem* Session = Self->GetSession())
			{
				Session->CloseModal();
				Session->TogglePersonalWindow(EAshfallModal::Inventory);
			}
		}
	}, FVector2D(0.0, 32.0));
	for (UAshfallButton* B : { TakeAllButton.Get(), TakeStackButton.Get(), TakeOneButton.Get(), InventoryButton.Get() })
	{
		Actions->AddChildToHorizontalBox(B)->SetPadding(FMargin(0.f, 0.f, 6.f, 0.f));
	}
	Column->AddChildToVerticalBox(Actions)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	NameForQa(TakeAllButton, TEXT("loot-take-all"));
	NameForQa(TakeOneButton, TEXT("loot-take-one"));
	NameForQa(TakeStackButton, TEXT("loot-take-stack"));
	NameForQa(InventoryButton, TEXT("loot-inventory"));

	Column->AddChildToVerticalBox(MakeNoticeRow(W - 24.f, true))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	NameForQa(NoticeText, TEXT("loot-notice"));
	Column->AddChildToVerticalBox(MakeHintsWithClose({ { TEXT("Click"), TEXT("Inspect") }, { TEXT("T"), TEXT("Transfer") }, { TEXT("R"), TEXT("Take all") } }, true, TEXT("Close"), TEXT("loot-close")));
}

UAshfallButton* UAshfallLootWidget::DefaultFocus() const
{
	if (const TObjectPtr<UAshfallButton>* Tile = TileButtons.Find(Selected))
	{
		return Tile->Get();
	}
	if (TileButtons.Num() > 0)
	{
		return TileButtons.CreateConstIterator().Value().Get();
	}
	return TakeAllButton.Get();
}

void UAshfallLootWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (IsVisible() && (!LootWindow.Contents || !LootWindow.Shop))
	{
		CloseStation();
	}
}

void UAshfallLootWidget::Rebuild()
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !Tiles)
	{
		return;
	}
	LootWindow.Shop = &Session->GetCore().Shop();
	const TArray<FAshfallItemStack> Inside = LootWindow.Inside();
	if (!Selected.IsNone() && (!LootWindow.Contents || LootWindow.Contents->Quantity(Selected) <= 0))
	{
		Selected = NAME_None;
	}
	if (Selected.IsNone() && Inside.Num() > 0)
	{
		Selected = Inside[0].ItemId;
	}
	HeadingText->SetText(FText::FromString(LootWindow.Heading()));
	CountsText->SetText(FText::FromString(LootWindow.Counts()));

	FString Sig;
	for (const FAshfallItemStack& S : Inside) { Sig += S.ItemId.ToString() + FString::FromInt(S.Quantity) + (Session->GetCore().Locks().IsLocked(S.ItemId) ? TEXT("L;") : TEXT(";")); }
	if (Sig != Signature)
	{
		Signature = Sig;
		const bool bHadFocus = LastFocused.IsValid() && TileButtons.FindKey(LastFocused.Get()) != nullptr && LastFocused->HasFocus();
		Tiles->ClearChildren();
		TileButtons.Reset();
		ForgetQaNames(TEXT("loot-cache-"));
		TWeakObjectPtr<UAshfallLootWidget> Weak(this);
		for (const FAshfallItemStack& S : Inside)
		{
			const FName Id = S.ItemId;
			const FAshfallItemSpec* Spec = Session->GetShop().Spec(Id);
			UTexture2D* Picture = Spec ? UAshfallTradeWidget::ItemPicture(Spec->Icon) : nullptr;
			const FString Fallback = IconFor(Spec);
			UAshfallButton* Tile = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
			Tile->MinSize = FVector2D(AshfallLoot::TileW, AshfallLoot::TileH);
			Tile->Look = [Weak, Id, Picture, Fallback](AshfallDraw::FCtx& C, FVector2f Size, const FAshfallButtonState& St)
			{
				const UAshfallLootWidget* Self = Weak.Get();
				const int32 N = Self && Self->LootWindow.Contents ? Self->LootWindow.Contents->Quantity(Id) : 0;
				const UAshfallSessionSubsystem* Ses = Self ? Self->GetSession() : nullptr;
				PaintTile(C, Size, Picture, Fallback, N, Self && Self->Selected == Id, St.FocusAlpha, St.bHovered, Ses && Ses->GetCore().Locks().IsLocked(Id));
			};
			Tile->OnClicked = [Weak, Id]()
			{
				if (UAshfallLootWidget* Self = Weak.Get())
				{
					Self->Selected = Id;
					Self->Hovered = NAME_None;
					Self->Cue(EAshfallCue::SystemSelect);
					Self->Refresh();
				}
			};
			Tile->OnKeyActivate = Tile->OnClicked;
			TWeakObjectPtr<UAshfallButton> WeakTile(Tile);
			Tile->OnFocused = [Weak, WeakTile, Id]()
			{
				if (UAshfallLootWidget* Self = Weak.Get())
				{
					Self->RememberFocus(WeakTile.Get());
					if (Self->Selected != Id) { Self->Selected = Id; Self->Refresh(); }
				}
			};
			Tiles->AddChildToWrapBox(Tile);
			TileButtons.Add(Id, Tile);
			NameForQa(Tile, TEXT("loot-cache-") + Id.ToString());
		}
		if (bHadFocus || bFocusPending)
		{
			bFocusPending = true;
		}
	}
	const FAshfallItemSpec* Spec = Selected.IsNone() ? nullptr : Session->GetShop().Spec(Selected);
	SelectionText->SetText(FText::FromString(LootWindow.SelectionLine(Selected) + (Spec && Session->GetCore().Locks().IsLocked(Selected) ? TEXT(" · locked") : TEXT(""))));
	const int32 Here = Spec && LootWindow.Contents ? LootWindow.Contents->Quantity(Selected) : 0;
	TakeStackLabel = Spec ? FString::Printf(TEXT("Transfer · %d"), Here) : FString(TEXT("Transfer"));
	TakeOneButton->SetIsEnabled(Spec != nullptr);
	TakeStackButton->SetIsEnabled(Spec != nullptr);
	TakeAllButton->SetIsEnabled(Inside.Num() > 0);
	RebuildCard();
}

void UAshfallLootWidget::RebuildCard()
{
	Card->ClearChildren();
	ForgetQaNames(TEXT("loot-card"));
	const UAshfallSessionSubsystem* Session = GetSession();
	const FName Id = !Hovered.IsNone() ? Hovered : Selected;
	const FAshfallItemSpec* Spec = Session && !Id.IsNone() ? Session->GetShop().Spec(Id) : nullptr;
	if (!Spec)
	{
		Card->AddChildToVerticalBox(MakeText(TEXT("The cache is empty."), Font(T::Body), WhiteDim()));
		return;
	}
	UTexture2D* Picture = UAshfallTradeWidget::ItemPicture(Spec->Icon);
	const FString Fallback = IconFor(Spec);
	const float W = LargerText() ? 556.f : AshfallLoot::ColumnW;
	UHorizontalBox* Top = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UHorizontalBoxSlot* ImgSlot = Top->AddChildToHorizontalBox(MakePaint(FVector2D(132.0, 132.0), [Picture, Fallback](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 6.f, 0.f), WithAlpha(Backing(), 0.5f), WithAlpha(CyanFaint(), 1.f), 1.f);
		C.Layer += 1;
		const float Side = FMath::Max(16.f, FMath::Min(S.X, S.Y) - 16.f);
		if (Picture) { AshfallDraw::Texture(C, Picture, FVector2f((S.X - Side) * 0.5f, (S.Y - Side) * 0.5f), FVector2f(Side, Side), FLinearColor::White); }
		else { AshfallDraw::Icon(C, Fallback, FVector2f((S.X - 42.f) * 0.5f, (S.Y - 42.f) * 0.5f), FVector2f(42.f, 42.f), CyanDim()); }
	}));
	ImgSlot->SetVerticalAlignment(VAlign_Top);
	ImgSlot->SetHorizontalAlignment(HAlign_Left);
	ImgSlot->SetPadding(FMargin(0.f, 0.f, 14.f, 0.f));
	UVerticalBox* Facts = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UHorizontalBox* NameRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	NameRow->AddChildToHorizontalBox(MakePaint(FVector2D(24.0, 24.0), [Fallback](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 4.f, 4.f, 4.f), BgCell(), CyanDim(), 1.f);
		C.Layer += 1;
		AshfallDraw::Icon(C, Fallback, FVector2f(5.f, 5.f), FVector2f(14.f, 14.f), Cyan());
	}))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	UVerticalBox* Names = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	const FLinearColor RarityTone = Spec->Rarity == EAshfallItemRarity::Rare ? Amber() : (Spec->Rarity == EAshfallItemRarity::Uncommon ? Mint() : White());
	UTextBlock* NameText = MakeText(Spec->Name, Font(T::Value), RarityTone);
	Names->AddChildToVerticalBox(NameText);
	const int32 Inside = LootWindow.Contents ? LootWindow.Contents->Quantity(Id) : 0;
	const TCHAR* Rarity = Spec->Rarity == EAshfallItemRarity::Rare ? TEXT("Rare") : (Spec->Rarity == EAshfallItemRarity::Uncommon ? TEXT("Uncommon") : TEXT("Common"));
	Names->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("%d in the cache · %d carried · %s"), Inside, Session->GetShop().Quantity(Id), Rarity), FontPx(EFace::TextRegular, 11.f), WhiteDim()));
	NameRow->AddChildToHorizontalBox(Names)->SetVerticalAlignment(VAlign_Center);
	Facts->AddChildToVerticalBox(NameRow)->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	NameForQa(NameText, TEXT("loot-card-name"));
	if (Spec->SellPrice > 0)
	{
		Facts->AddChildToVerticalBox(MakeText(FString::Printf(TEXT("Counters buy this for %d cr"), Spec->SellPrice), FontPx(EFace::TextMedium, 12.f), AmberText()))->SetPadding(FMargin(0.f, 0.f, 0.f, 8.f));
	}
	Facts->AddChildToVerticalBox(MakeText(TEXT("ITEM"), FontPx(EFace::CapsMedium, 10.f, 1.f), Cyan()));
	auto Fact = [&](const FString& L, const FString& V)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Row->AddChildToHorizontalBox(MakeText(L, Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Row->AddChildToHorizontalBox(MakeText(V, Font(T::Data), White()));
		Facts->AddChildToVerticalBox(Row)->SetPadding(FMargin(0.f, 3.f, 0.f, 0.f));
	};
	Fact(TEXT("Weight"), FString::Printf(TEXT("%.2f kg each"), Spec->WeightKg));
	Fact(TEXT("Stack"), Spec->MaxStack > 0 ? FString::Printf(TEXT("up to %d"), Spec->MaxStack) : FString(TEXT("no limit")));
	Fact(TEXT("Sells for"), FString::Printf(TEXT("%d cr"), Spec->SellPrice));
	const FString Uses = AshfallStations::KnownUsesLine(Id, Session->GetCore().Crafting(), Session->GetCore().Orders(), Spec, Session->GetCore().Jobs());
	if (!Uses.IsEmpty())
	{
		UTextBlock* UsesText = MakeText(Uses, FontPx(EFace::TextMedium, 11.f), Cyan(), true);
		UsesText->SetWrapTextAt(W - 180.f);
		Facts->AddChildToVerticalBox(UsesText)->SetPadding(FMargin(0.f, 6.f, 0.f, 0.f));
	}
	Top->AddChildToHorizontalBox(Facts)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Card->AddChildToVerticalBox(Top);
	UTextBlock* Description = MakeText(Spec->Description, Font(T::Body), WhiteDim());
	Description->SetWrapTextAt(W - 32.f);
	Card->AddChildToVerticalBox(Description)->SetPadding(FMargin(0.f, 10.f, 0.f, 0.f));
}

void UAshfallLootWidget::Finish(const AshfallStations::FAshfallLootWindow::FResult& R)
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session)
	{
		return;
	}
	Cue(R.Units > 0 ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	if (R.bEmptied)
	{
		Session->GetCore().Notify(R.Text, TEXT("Field Pack"));
		Session->CloseModal();
		return;
	}
	ShowNotice(R.Text, R.bRefused);
	if (R.bRefused)
	{
		Session->GetCore().Notify(R.Text, TEXT("Field Pack"));
	}
	Refresh();
}

int32 UAshfallLootWidget::TakeAll()
{
	const AshfallStations::FAshfallLootWindow::FResult R = LootWindow.TakeAll();
	Finish(R);
	return R.Units;
}

int32 UAshfallLootWidget::Take(FName Id, int32 Count)
{
	const AshfallStations::FAshfallLootWindow::FResult R = LootWindow.Take(Id, Count);
	Finish(R);
	return R.Units;
}

FReply UAshfallLootWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::T && !Selected.IsNone())
	{
		Take(Selected, InKeyEvent.IsControlDown() ? 1 : MAX_int32);
		return FReply::Handled();
	}
	if (Key == EKeys::R || Key == EKeys::Gamepad_FaceButton_Left)
	{
		TakeAll();
		return FReply::Handled();
	}
	if (Key == EKeys::I && InventoryButton && InventoryButton->OnClicked)
	{
		InventoryButton->OnClicked();
		return FReply::Handled();
	}
	if ((Key == EKeys::L || Key == EKeys::Gamepad_FaceButton_Top) && !Selected.IsNone())
	{
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			Session->ToggleLock(Selected);
			Refresh();
		}
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallLootWidget::AppendQaState(const TSharedRef<FJsonObject>& Out) const
{
	Out->SetStringField(TEXT("source"), LootWindow.Source);
	Out->SetStringField(TEXT("selected"), Selected.ToString());
	TArray<TSharedPtr<FJsonValue>> Stacks;
	for (const FAshfallItemStack& S : LootWindow.Inside())
	{
		TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
		O->SetStringField(TEXT("id"), S.ItemId.ToString());
		O->SetNumberField(TEXT("quantity"), S.Quantity);
		Stacks.Add(MakeShared<FJsonValueObject>(O));
	}
	Out->SetArrayField(TEXT("stacks"), Stacks);
}
