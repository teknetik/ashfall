#include "UI/AshfallTradeWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/ScrollBox.h"
#include "Components/ScrollBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Spacer.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallCharacterModel.h"
#include "Game/AshfallMerchantStock.h"
#include "Game/AshfallSessionSubsystem.h"
#include "InputCoreTypes.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UObject/StrongObjectPtr.h"
#include "Components/EditableText.h"
#include "Game/AshfallCraftingModel.h"
#include "Game/AshfallCraftingText.h"
#include "UI/Stations/AshfallStationModels.h"
#include "UI/Stations/AshfallStationWidget.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallTradeWidget)

using namespace AshfallStyle;
namespace T = AshfallTokens::Type;

namespace AshfallTrade
{
	constexpr float FrameW = 1080.f, FrameH = 826.f, DetailW = 432.f, RowH = 42.f;
	const TCHAR* Times = TEXT("×");
	TMap<FString, TStrongObjectPtr<UTexture2D>> Pictures;

	FString RarityName(EAshfallItemRarity R)
	{
		switch (R)
		{
		case EAshfallItemRarity::Uncommon: return TEXT("UNCOMMON");
		case EAshfallItemRarity::Rare: return TEXT("RARE");
		default: return TEXT("COMMON");
		}
	}

	FString CategoryIcon(const FString& Category)
	{
		if (Category == TEXT("Supplies")) { return TEXT("consumables"); }
		if (Category == TEXT("Parts")) { return TEXT("materials"); }
		if (Category == TEXT("Equipment")) { return TEXT("equipment"); }
		if (Category == TEXT("Implants")) { return TEXT("implant"); }
		if (Category == TEXT("Mods")) { return TEXT("modify"); }
		return TEXT("misc");
	}
}

UTexture2D* UAshfallTradeWidget::ItemPicture(const FString& IconClass)
{
	if (IconClass.IsEmpty())
	{
		return nullptr;
	}
	if (const TStrongObjectPtr<UTexture2D>* Found = AshfallTrade::Pictures.Find(IconClass))
	{
		return Found->Get();
	}
	const FString Name = TEXT("T_") + IconClass.Replace(TEXT("-"), TEXT("_"));
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Ashfall/UI/Items/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	AshfallTrade::Pictures.Add(IconClass, TStrongObjectPtr<UTexture2D>(Tex));
	return Tex;
}

FString UAshfallTradeWidget::CategoryOf(const FAshfallItemSpec& Item)
{
	return AshfallStations::Category(Item);
}

void UAshfallTradeWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
	TWeakObjectPtr<UAshfallTradeWidget> Weak(this);

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("TradeRoot"));
	WidgetTree->RootWidget = Canvas;

	USizeBox* Frame = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Frame->SetWidthOverride(LargerText() ? 1200.f : AshfallTrade::FrameW);
	Frame->SetHeightOverride(LargerText() ? 900.f : AshfallTrade::FrameH);
	AddToCanvas(Canvas, Frame, FAnchors(0.f, 0.f), FVector2D(0.0, 0.0), FVector2D(64.0, 128.0));
	UOverlay* Overlay = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Frame->SetContent(Overlay);
	// Station frame: chamfered panel, 1.5 cyan-dim, a short brighter accent along the top left (the counter's sign tab).
	Overlay->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(14.f, 8.f, 14.f, 0.f), BgPanelDeep(), WithAlpha(Cyan(), 0.75f), LineRegular);
		AshfallDraw::Lines(C, { FVector2f(14.f, -1.f), FVector2f(430.f, -1.f), FVector2f(438.f, 4.f) }, WithAlpha(Cyan(), 0.9f), 1.5f);
		AshfallDraw::Rect(C, FVector2f(22.f, 80.f), FVector2f(S.X - 44.f, 1.f), WithAlpha(CyanFaint(), 1.f));
		AshfallDraw::Rect(C, FVector2f(22.f, S.Y - 86.f), FVector2f(S.X - 44.f, 1.f), WithAlpha(CyanFaint(), 1.f));
		AshfallDraw::Rect(C, FVector2f(22.f, S.Y - 50.f), FVector2f(S.X - 44.f, 1.f), WithAlpha(CyanFaint(), 0.7f));
	}))->SetHorizontalAlignment(HAlign_Fill);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UOverlaySlot* ColumnSlot = Overlay->AddChildToOverlay(Column);
	ColumnSlot->SetPadding(FMargin(22.f, 18.f, 22.f, 10.f));
	ColumnSlot->SetHorizontalAlignment(HAlign_Fill);
	ColumnSlot->SetVerticalAlignment(VAlign_Fill);

	// ---- Header: trade icon, sign and subtitle | credits | [Esc] Close (the way out, at the header's right end).
	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UHorizontalBoxSlot* IconSlot = Header->AddChildToHorizontalBox(MakeIcon(TEXT("trade"), 26.f, Cyan()));
	IconSlot->SetVerticalAlignment(VAlign_Center);
	IconSlot->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));
	UVerticalBox* Sign = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	TitleText = MakeText(FString(), FontPx(EFace::CapsSemiBold, 16.f, 1.f), White());
	Sign->AddChildToVerticalBox(TitleText);
	SubtitleText = MakeText(FString(), Font(T::Body), WhiteDim());
	Sign->AddChildToVerticalBox(SubtitleText)->SetPadding(FMargin(0.f, 2.f, 0.f, 0.f));
	UHorizontalBoxSlot* SignSlot = Header->AddChildToHorizontalBox(Sign);
	SignSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	SignSlot->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* CoinSlot = Header->AddChildToHorizontalBox(MakeIcon(TEXT("credits"), 18.f, Amber()));
	CoinSlot->SetVerticalAlignment(VAlign_Center);
	CoinSlot->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	CreditsText = MakeText(TEXT("0 cr"), Font(T::Value), AmberText());
	UHorizontalBoxSlot* CreditsSlot = Header->AddChildToHorizontalBox(CreditsText);
	CreditsSlot->SetVerticalAlignment(VAlign_Center);
	CreditsSlot->SetPadding(FMargin(0.f, 0.f, 28.f, 0.f));
	CloseButton = MakeTextButton(TEXT("Close"), FontPx(EFace::TextRegular, 11.f), EAshfallLook::Hint, [Weak]()
	{
		if (UAshfallTradeWidget* Self = Weak.Get())
		{
			if (UAshfallSessionSubsystem* Session = Self->GetSession())
			{
				Session->CloseModal();
			}
		}
	}, FVector2D(0.0, 26.0), FString(), TEXT("Esc"));
	Header->AddChildToHorizontalBox(CloseButton)->SetVerticalAlignment(VAlign_Center);
	USizeBox* HeaderSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	HeaderSize->SetHeightOverride(50.f);
	HeaderSize->SetContent(Header);
	Column->AddChildToVerticalBox(HeaderSize);
	NameForQa(CloseButton, TEXT("merchant-close"));
	NameForQa(TitleText, TEXT("merchant-title"));
	NameForQa(CreditsText, TEXT("merchant-credits"));

	// ---- Tabs.
	UHorizontalBox* Tabs = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	const FSlateFontInfo TabFont = FontPx(EFace::CapsSemiBold, 12.f, 1.f);
	BuyTab = MakeTextButton(TEXT("BUY"), TabFont, EAshfallLook::StationChip, [Weak]() { if (Weak.IsValid()) { Weak->SetSelling(false); } }, FVector2D(84.0, 30.0), TEXT("trade"));
	SellTab = MakeTextButton(TEXT("SELL"), TabFont, EAshfallLook::StationChip, [Weak]() { if (Weak.IsValid()) { Weak->SetSelling(true); } }, FVector2D(84.0, 30.0), TEXT("credits"));
	ShelfTab = MakeTextButton(TEXT("MAGAZINES"), TabFont, EAshfallLook::StationChip, [Weak]() { if (Weak.IsValid()) { Weak->ShowShelf(); } }, FVector2D(130.0, 30.0), TEXT("journal"));
	// Tabs: selected = label white with the 2 px cyan underline (RULES 7), not the chip's frame.
	for (UAshfallButton* Tab : { BuyTab.Get(), SellTab.Get(), ShelfTab.Get() })
	{
		const int32 Kind = Tab == SellTab ? 1 : (Tab == ShelfTab ? 2 : 0);
		const FString Label = Kind == 1 ? TEXT("SELL") : (Kind == 2 ? TEXT("MAGAZINES") : TEXT("BUY"));
		const FString Icon = Kind == 1 ? TEXT("credits") : (Kind == 2 ? TEXT("journal") : TEXT("trade"));
		Tab->Look = [Weak, Kind, Label, Icon, TabFont](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const bool bSel = Weak.IsValid() && (Kind == 2 ? Weak->bShelf : (!Weak->bShelf && Weak->bSelling == (Kind == 1)));
			const float F = St.FocusAlpha;
			if (F > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * F));
				AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 6.f, 1.5f, WithAlpha(CyanBright(), F), true);
			}
			const FVector2f TS = AshfallDraw::Measure(Label, TabFont);
			const float X = (S.X - TS.X - 22.f) * 0.5f;
			AshfallDraw::Icon(C, Icon, FVector2f(X, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), bSel ? CyanBright() : Cyan());
			AshfallDraw::Text(C, Label, TabFont, FVector2f(X + 22.f, (S.Y - TS.Y) * 0.5f), bSel || F > 0.5f || St.bHovered ? White() : Grey());
			if (bSel)
			{
				AshfallDraw::Rect(C, FVector2f(X, S.Y - 2.f), FVector2f(TS.X + 22.f, 2.f), Cyan());
			}
		};
		Tabs->AddChildToHorizontalBox(Tab)->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	}
	NameForQa(ShelfTab, TEXT("merchant-tab-magazines"));
	// Search (Unity ct-search: cut frame, search icon, placeholder, focus brackets) at the right of the tabs.
	Tabs->AddChildToHorizontalBox(MakePaint(FVector2D(1.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UOverlay* SearchFrame = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	SearchFrame->AddChildToOverlay(MakePaint(FVector2D(300.0, 34.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const UAshfallTradeWidget* Self = Weak.Get();
		const bool bFocus = Self && Self->SearchBox && Self->SearchBox->HasKeyboardFocus();
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), BgCell(), bFocus ? Cyan() : WithAlpha(CyanFaint(), 1.f), LineHairline);
		AshfallDraw::Icon(C, TEXT("search"), FVector2f(10.f, (S.Y - 14.f) * 0.5f), FVector2f(14.f, 14.f), Grey());
		if (bFocus)
		{
			AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 6.f, 1.5f, CyanBright(), true);
		}
		if (Self && Self->Query.IsEmpty() && !bFocus)
		{
			const FSlateFontInfo F = FontPx(EFace::TextRegular, 12.f, 0.f, false);
			AshfallDraw::Text(C, TEXT("Search"), F, FVector2f(32.f, (S.Y - AshfallDraw::Measure(TEXT("Search"), F).Y) * 0.5f), Grey());
		}
	}))->SetHorizontalAlignment(HAlign_Fill);
	SearchBox = WidgetTree->ConstructWidget<UEditableText>(UEditableText::StaticClass());
	SearchBox->SetFont(FontPx(EFace::TextRegular, 12.f, 0.f, false));
	{
		FEditableTextStyle Style = SearchBox->WidgetStyle;
		Style.SetColorAndOpacity(FSlateColor(White()));
		SearchBox->SetWidgetStyle(Style);
	}
	SearchBox->SetMinimumDesiredWidth(250.f);
	SearchBox->OnTextChanged.AddDynamic(this, &UAshfallTradeWidget::HandleSearchChanged);
	SearchBox->OnTextCommitted.AddDynamic(this, &UAshfallTradeWidget::HandleSearchCommitted);
	UOverlaySlot* SearchSlot = SearchFrame->AddChildToOverlay(SearchBox);
	SearchSlot->SetPadding(FMargin(32.f, 0.f, 8.f, 0.f));
	SearchSlot->SetVerticalAlignment(VAlign_Center);
	SearchSlot->SetHorizontalAlignment(HAlign_Fill);
	USizeBox* SearchSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	SearchSize->SetWidthOverride(300.f);
	SearchSize->SetHeightOverride(34.f);
	SearchSize->SetContent(SearchFrame);
	Tabs->AddChildToHorizontalBox(SearchSize)->SetVerticalAlignment(VAlign_Center);
	NameForQa(SearchSize, TEXT("merchant-search"));
	Column->AddChildToVerticalBox(Tabs)->SetPadding(FMargin(0.f, 16.f, 0.f, 0.f));
	NameForQa(BuyTab, TEXT("merchant-tab-buy"));
	NameForQa(SellTab, TEXT("merchant-tab-sell"));

	// ---- Body: ledger | inspector.
	UHorizontalBox* Body = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UVerticalBox* Left = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	ChipRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Left->AddChildToVerticalBox(ChipRow)->SetPadding(FMargin(0.f, 12.f, 0.f, 12.f));
	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UHorizontalBoxSlot* ItemHead = Head->AddChildToHorizontalBox(MakeLabel(TEXT("Item"), T::Caption, Grey()));
	ItemHead->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	ItemHead->SetPadding(FMargin(54.f, 0.f, 0.f, 0.f));
	ColumnHeadCount = MakeLabel(TEXT("Carried"), T::Caption, Grey());
	USizeBox* CountHead = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	CountHead->SetWidthOverride(90.f);
	CountHead->SetContent(ColumnHeadCount);
	Head->AddChildToHorizontalBox(CountHead);
	USizeBox* UnitHead = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	UnitHead->SetWidthOverride(64.f);
	UnitHead->SetContent(MakeLabel(TEXT("Unit"), T::Caption, Grey()));
	Head->AddChildToHorizontalBox(UnitHead);
	Left->AddChildToVerticalBox(Head)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));
	List = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	List->SetScrollBarVisibility(ESlateVisibility::Visible);
	List->SetScrollbarThickness(FVector2D(3.0, 3.0));
	List->SetScrollbarPadding(FMargin(5.f, 0.f, 0.f, 0.f));
	List->SetAlwaysShowScrollbar(false);
	FScrollBarStyle Bar = List->GetWidgetBarStyle();
	Bar.SetVerticalBackgroundImage(FSlateColorBrush(CyanFaint()));
	Bar.SetNormalThumbImage(FSlateColorBrush(CyanDim()));
	Bar.SetHoveredThumbImage(FSlateColorBrush(Cyan()));
	Bar.SetDraggedThumbImage(FSlateColorBrush(Cyan()));
	Bar.SetVerticalTopSlotImage(FSlateNoResource());
	Bar.SetVerticalBottomSlotImage(FSlateNoResource());
	List->SetWidgetBarStyle(Bar);
	List->SetNavigationDestination(EDescendantScrollDestination::IntoView);
	List->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
	Left->AddChildToVerticalBox(List)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	ListCount = MakeText(FString(), Font(T::Caption), Grey());
	Left->AddChildToVerticalBox(ListCount)->SetPadding(FMargin(4.f, 8.f, 0.f, 0.f));
	UHorizontalBoxSlot* LeftSlot = Body->AddChildToHorizontalBox(Left);
	LeftSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	LeftSlot->SetPadding(FMargin(0.f, 0.f, 22.f, 0.f));
	USizeBox* DetailSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	DetailSize->SetWidthOverride(AshfallTrade::DetailW);
	UScrollBox* DetailScroll = WidgetTree->ConstructWidget<UScrollBox>(UScrollBox::StaticClass());
	DetailScroll->SetScrollBarVisibility(ESlateVisibility::Visible);
	DetailScroll->SetScrollbarThickness(FVector2D(3.0, 3.0));
	DetailScroll->SetScrollbarPadding(FMargin(4.f, 0.f, 0.f, 0.f));
	DetailScroll->SetAlwaysShowScrollbar(false);
	DetailScroll->SetWidgetBarStyle(Bar);
	DetailScroll->SetConsumeMouseWheel(EConsumeMouseWheel::Always);
	Detail = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	DetailScroll->AddChild(Detail);
	DetailSize->SetContent(DetailScroll);
	Body->AddChildToHorizontalBox(DetailSize)->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
	UVerticalBoxSlot* BodySlot = Column->AddChildToVerticalBox(Body);
	BodySlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	// ---- Notice line (info cyan + white / warning amber + amber-text), under the body.
	UHorizontalBox* NoticeRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	NoticeRow->AddChildToHorizontalBox(MakePaint(FVector2D(16.0, 16.0), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		const bool bRefused = Weak.IsValid() && Weak->bNoticeRefused;
		if (Weak.IsValid() && Weak->NoticeText && !Weak->NoticeText->GetText().IsEmpty())
		{
			AshfallDraw::Icon(C, bRefused ? TEXT("warning") : TEXT("info"), FVector2f::ZeroVector, S, bRefused ? Amber() : Cyan());
		}
	}))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
	NoticeText = MakeText(FString(), FontPx(EFace::TextMedium, 11.f), White(), true);
	NoticeRow->AddChildToHorizontalBox(NoticeText)->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	USizeBox* NoticeSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	NoticeSize->SetHeightOverride(36.f);
	NoticeSize->SetContent(NoticeRow);
	Column->AddChildToVerticalBox(NoticeSize)->SetPadding(FMargin(0.f, 12.f, 0.f, 0.f));
	NameForQa(NoticeText, TEXT("merchant-notice"));

	// ---- Footer: FIELD PACK figures | hints.
	UHorizontalBox* Footer = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	UAshfallPaint* PackPaint = MakePaint(FVector2D(560.0, Larger(18.f)), [Weak](AshfallDraw::FCtx& C, FVector2f S)
	{
		if (const UAshfallTradeWidget* Self = Weak.Get())
		{
			if (const UAshfallSessionSubsystem* Ses = Self->GetSession())
			{
				UAshfallStationWidget::PaintPackReadout(C, FVector2f::ZeroVector, S.X, AshfallStations::Pack(Ses->GetShop(), Ses->GetCore().Character()), true, false);
			}
		}
	});
	UHorizontalBoxSlot* PackSlot = Footer->AddChildToHorizontalBox(PackPaint);
	PackSlot->SetVerticalAlignment(VAlign_Center);
	PackSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	PackText = MakeText(FString(), Font(T::Data), White());
	PackText->SetVisibility(ESlateVisibility::Collapsed);
	Footer->AddChildToHorizontalBox(PackText);
	Footer->AddChildToHorizontalBox(MakeHints({ { TEXT("↑ ↓"), TEXT("Item") }, { TEXT("Enter"), TEXT("Confirm") }, { TEXT("T"), TEXT("Sell") }, { TEXT("Y"), TEXT("Sell all") } }, false))->SetVerticalAlignment(VAlign_Center);
	USizeBox* FooterSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	FooterSize->SetHeightOverride(38.f);
	FooterSize->SetContent(Footer);
	Column->AddChildToVerticalBox(FooterSize)->SetPadding(FMargin(0.f, 4.f, 0.f, 0.f));
	NameForQa(PackText, TEXT("merchant-pack"));
}

void UAshfallTradeWidget::ResetForOpen()
{
	bSelling = false;
	bShelf = false;
	Category = TEXT("All");
	Selected = NAME_None;
	Query.Reset();
	if (SearchBox)
	{
		SearchBox->SetText(FText::GetEmpty());
	}
	ShowNotice(FString(), false);
	bFocusSelectedPending = true;
	Refresh();
}

void UAshfallTradeWidget::SetSelling(bool bInSelling)
{
	if (bSelling != bInSelling || bShelf)
	{
		bSelling = bInSelling;
		bShelf = false;
		Category = TEXT("All");
		Selected = NAME_None;
		Cue(EAshfallCue::Confirmation);
		Rebuild();
	}
}

void UAshfallTradeWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (bRefreshPending)
	{
		bRefreshPending = false;
		Rebuild();
		return;
	}
	if (bFocusSelectedPending)
	{
		bFocusSelectedPending = false;
		if (TObjectPtr<UAshfallButton>* Row = Rows.Find(Selected))
		{
			LastFocused = Row->Get();
			(*Row)->Focus(GetOwningPlayer());
		}
	}
	if (IsVisible())
	{
		UAshfallButton* Fallback = RowOrder.Num() > 0 && Rows.Contains(RowOrder[0]) ? Rows[RowOrder[0]].Get() : BuyTab.Get();
		KeepFocus(Fallback);
	}
}

FString UAshfallTradeWidget::ReasonFor(const FAshfallItemSpec& Item) const
{
	const UAshfallSessionSubsystem* Session = GetSession();
	if (!Session)
	{
		return FString();
	}
	const FAshfallShopModel& Pack = Session->GetShop();
	const int32 Price = FAshfallMerchantStock::Price(Item, Session->GetActiveShopProfile(), bSelling);
	if (bShelf)
	{
		const FAshfallCraftingModel* Model = Session->GetCore().Crafting();
		if (Model && Model->OwnsMagazine(Item.Id)) { return FString::Printf(TEXT("%s is already on your field slate."), *Item.Name); }
		if (!Model || Model->MagazineRecipes(Item.Id).Num() == 0) { return FString::Printf(TEXT("%s has nothing your field slate can use yet."), *Item.Name); }
		return Item.BuyPrice > Pack.GetCredits() ? FString::Printf(TEXT("You need %d more credits."), Item.BuyPrice - Pack.GetCredits()) : FString();
	}
	if (bSelling)
	{
		return Pack.Quantity(Item.Id) > 0 ? FString() : FString(TEXT("You are not carrying any."));
	}
	if (Price > Pack.GetCredits())
	{
		return FString::Printf(TEXT("You need %d more credits."), Price - Pack.GetCredits());
	}
	if (Pack.Room(Item.Id) <= 0)
	{
		return FString::Printf(TEXT("You can carry at most %d."), Item.MaxStack);
	}
	if (const FAshfallCharacterModel* Ch = Session->GetCore().Character())
	{
		if (Ch->PackWeightKg() + Item.WeightKg > Ch->StorageCapacity() + 0.05f
			|| (Pack.Quantity(Item.Id) == 0 && Ch->PackSlotsUsed() >= Ch->PackSlotCapacity()))
		{
			return TEXT("Not enough carrying capacity.");
		}
	}
	return FString();
}

void UAshfallTradeWidget::Rebuild()
{
	const UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !List)
	{
		return;
	}
	const FAshfallShopProfile& Profile = Session->GetActiveShopProfile();
	const FAshfallShopModel& Pack = Session->GetShop();
	TitleText->SetText(FText::FromString(Profile.Title.ToUpper()));
	SubtitleText->SetText(FText::FromString(Profile.Subtitle));
	CreditsText->SetText(FText::FromString(FString::Printf(TEXT("%d cr"), Pack.GetCredits())));
	ColumnHeadCount->SetText(FText::FromString(bShelf ? TEXT("STATUS") : TEXT("CARRIED")));
	if (!Profile.bMagazines)
	{
		bShelf = false;
	}
	ShelfTab->SetVisibility(Profile.bMagazines ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);

	TArray<const FAshfallItemSpec*> All;
	if (bShelf)
	{
		for (const FName& Id : Pack.GetOrder())
		{
			const FAshfallItemSpec* Spec = Pack.Spec(Id);
			if (Spec && FAshfallMerchantStock::IsMagazine(*Spec) && Spec->BuyPrice > 0 && !Spec->bExcludeFromTrade) { All.Add(Spec); }
		}
	}
	else
	{
		All = FAshfallMerchantStock::Items(Pack, Profile, bSelling);
	}
	const TArray<const FAshfallItemSpec*> Shown = AshfallStations::Filter(All, Query, bShelf ? FString(TEXT("All")) : Category);
	const FAshfallCraftingModel* Crafting = Session->GetCore().Crafting();
	TWeakObjectPtr<UAshfallTradeWidget> Weak(this);

	// Chips: All + the categories Unity shows; one with nothing in it is unavailable (0.45, lock).
	const bool bListHadFocus = LastFocused.IsValid() && LastFocused->HasFocus() && Rows.FindKey(LastFocused.Get()) != nullptr;
	ChipRow->ClearChildren();
	ForgetQaNames(TEXT("merchant-chip-"));
	for (const TCHAR* Name : { TEXT("All"), TEXT("Supplies"), TEXT("Parts"), TEXT("Equipment"), TEXT("Implants"), TEXT("Mods") })
	{
		const FString Cat = Name;
		const bool bAny = !bShelf && (Cat == TEXT("All") || All.ContainsByPredicate([&Cat](const FAshfallItemSpec* I) { return CategoryOf(*I) == Cat; }));
		UAshfallButton* Chip = MakeTextButton(Cat, Font(T::Body), EAshfallLook::StationChip, [Weak, Cat]()
		{
			if (UAshfallTradeWidget* Self = Weak.Get())
			{
				Self->Category = Cat;
				Self->Selected = NAME_None;
				Self->Rebuild();
			}
		}, FVector2D(0.0, 28.0), bAny ? FString() : FString(TEXT("lock")));
		Chip->Look = LookFor(EAshfallLook::StationChip, Cat, Font(T::Body), bAny ? FString() : FString(TEXT("lock")), FString(), [Weak, Cat]() { return Weak.IsValid() && Weak->Category == Cat; });
		Chip->SetIsEnabled(bAny);
		ChipRow->AddChildToHorizontalBox(Chip)->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
		NameForQa(Chip, TEXT("merchant-chip-") + Cat.ToLower());
	}

	List->ClearChildren();
	Rows.Reset();
	RowOrder.Reset();
	ForgetQaNames(TEXT("merchant-item-"));
	const FSlateFontInfo NameFont = Font(T::Body);
	const FSlateFontInfo DataFont = Font(T::Data);
	for (const FAshfallItemSpec* Item : Shown)
	{
		const FName Id = Item->Id;
		const int32 Price = bShelf ? Item->BuyPrice : FAshfallMerchantStock::Price(*Item, Profile, bSelling);
		const int32 Owned = bShelf ? (Crafting && Crafting->OwnsMagazine(Id) ? -1 : -2) : Pack.Quantity(Id);
		const bool bMade = AshfallStations::IsMade(*Item);
		const FString ItemName = Item->Name;
		UTexture2D* Picture = ItemPicture(Item->Icon);
		const FString FallbackIcon = AshfallTrade::CategoryIcon(CategoryOf(*Item));
		UAshfallButton* Row = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
		Row->MinSize = FVector2D(0.0, AshfallTrade::RowH);
		Row->Look = [Weak, Id, ItemName, Owned, Price, Picture, FallbackIcon, NameFont, DataFont, bMade](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
		{
			const bool bSel = Weak.IsValid() && Weak->Selected == Id;
			const float F = St.FocusAlpha;
			if (bSel)
			{
				AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), BgRaised(), Cyan(), LineRegular);
			}
			else if (St.bHovered)
			{
				AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * 0.45f));
			}
			if (F > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
				AshfallDraw::Brackets(C, FVector2f(-2.f, -2.f), S + FVector2f(4.f, 4.f), 8.f, 1.f, WithAlpha(Cyan(), F), true);
			}
			else if (!bSel)
			{
				AshfallDraw::Rect(C, FVector2f(0.f, S.Y - 1.f), FVector2f(S.X, 1.f), WithAlpha(CyanFaint(), 0.6f));
			}
			const FVector2f Pic(16.f, (S.Y - 30.f) * 0.5f);
			if (Picture)
			{
				AshfallDraw::Texture(C, Picture, Pic, FVector2f(30.f, 30.f), FLinearColor::White);
			}
			else
			{
				AshfallDraw::Icon(C, FallbackIcon, Pic + FVector2f(4.f, 4.f), FVector2f(22.f, 22.f), Cyan());
			}
			const FVector2f TS = AshfallDraw::Measure(ItemName, NameFont);
			AshfallDraw::Text(C, ItemName, NameFont, FVector2f(54.f, (S.Y - TS.Y) * 0.5f), White());
			if (bMade)
			{
				const FSlateFontInfo TagFont = FontPx(EFace::CapsSemiBold, 9.f, 0.3f, false);
				const FVector2f MS = AshfallDraw::Measure(TEXT("MADE"), TagFont);
				const FVector2f TagPos(54.f + TS.X + 8.f, (S.Y - MS.Y - 4.f) * 0.5f);
				AshfallDraw::CutFrame(C, TagPos, MS + FVector2f(10.f, 4.f), FVector4f(0.f, 0.f, 0.f, 0.f), WithAlpha(AmberDim(), 0.5f), Amber(), 1.f);
				AshfallDraw::Text(C, TEXT("MADE"), TagFont, TagPos + FVector2f(5.f, 2.f), AmberText());
			}
			const FString Count = Owned == -1 ? FString(TEXT("On slate")) : (Owned == -2 ? FString(TEXT("New")) : (Owned > 0 ? FString::FromInt(Owned) : FString(TEXT("–"))));
			const FVector2f CS = AshfallDraw::Measure(Count, DataFont);
			AshfallDraw::Text(C, Count, DataFont, FVector2f(S.X - 64.f - 90.f + 30.f - CS.X * 0.5f, (S.Y - CS.Y) * 0.5f), Owned > 0 || Owned == -1 ? White() : Grey());
			const FString P = FString::Printf(TEXT("%d cr"), Price);
			const FVector2f PS = AshfallDraw::Measure(P, DataFont);
			AshfallDraw::Text(C, P, DataFont, FVector2f(S.X - 12.f - PS.X, (S.Y - PS.Y) * 0.5f), AmberText());
		};
		Row->OnClicked = [Weak, Id]()
		{
			if (UAshfallTradeWidget* Self = Weak.Get())
			{
				const double Now = FSlateApplication::Get().GetCurrentTime();
				const bool bDouble = Self->LastRowClicked == Id && Now - Self->LastRowClick < 0.35;
				Self->LastRowClicked = Id;
				Self->LastRowClick = Now;
				Self->Select(Id, true);
				if (bDouble)
				{
					Self->TradeSelected();
				}
			}
		};
		Row->OnKeyActivate = [Weak, Id]()
		{
			if (UAshfallTradeWidget* Self = Weak.Get())
			{
				Self->Select(Id, false);
				Self->TradeSelected();
			}
		};
		TWeakObjectPtr<UAshfallButton> WeakRow(Row);
		Row->OnFocused = [Weak, WeakRow, Id]()
		{
			if (UAshfallTradeWidget* Self = Weak.Get())
			{
				Self->RememberFocus(WeakRow.Get());
				if (Self->Selected != Id)
				{
					Self->Select(Id, false);
				}
			}
		};
		if (UScrollBoxSlot* RowSlot = Cast<UScrollBoxSlot>(List->AddChild(Row)))
		{
			RowSlot->SetPadding(FMargin(0.f, 0.f, 11.f, 2.f));
		}
		Rows.Add(Id, Row);
		RowOrder.Add(Id);
		NameForQa(Row, TEXT("merchant-item-") + Id.ToString());
	}
	if (Selected.IsNone() || !Rows.Contains(Selected))
	{
		Selected = RowOrder.Num() > 0 ? RowOrder[0] : NAME_None;
	}
	if (bShelf)
	{
		int32 OnSlate = 0;
		for (const FAshfallItemSpec* I : All) { OnSlate += Crafting && Crafting->OwnsMagazine(I->Id) ? 1 : 0; }
		ListCount->SetText(FText::FromString(FString::Printf(TEXT("%d of %d magazines · %d on your slate"), RowOrder.Num(), All.Num(), OnSlate)));
	}
	else
	{
		ListCount->SetText(FText::FromString(FString::Printf(TEXT("%d of %d %s"), RowOrder.Num(), All.Num(), bSelling ? TEXT("carried items") : TEXT("items available"))));
	}
	const AshfallStations::FPackReadout Readout = AshfallStations::Pack(Pack, Session->GetCore().Character());
	PackText->SetText(FText::FromString(Readout.Slots + TEXT(" · ") + Readout.Pack + (Readout.Carry.IsEmpty() ? FString() : TEXT(" · ") + Readout.Carry)));
	RebuildDetail();
	if (bListHadFocus)
	{
		bFocusSelectedPending = true;
	}
}

void UAshfallTradeWidget::Select(FName Id, bool bFocusRow)
{
	if (Selected != Id)
	{
		Selected = Id;
		RebuildDetail();
	}
	if (bFocusRow)
	{
		if (TObjectPtr<UAshfallButton>* Row = Rows.Find(Id))
		{
			(*Row)->Focus(GetOwningPlayer());
		}
	}
}

void UAshfallTradeWidget::RebuildDetail()
{
	Detail->ClearChildren();
	ForgetQaNames(TEXT("merchant-action"));
	ForgetQaNames(TEXT("merchant-detail"));
	const UAshfallSessionSubsystem* Session = GetSession();
	const FAshfallItemSpec* Item = Session && !Selected.IsNone() ? Session->GetShop().Spec(Selected) : nullptr;
	if (!Item)
	{
		Detail->AddChildToVerticalBox(MakeText(bSelling ? TEXT("Nothing here the counter buys.") : TEXT("Nothing on the counter."), Font(T::Body), WhiteDim()));
		ActionButton = nullptr;
		return;
	}
	if (bShelf)
	{
		RebuildMagazineDetail(*Item);
		FillOverlayPaints();
		return;
	}
	const FAshfallShopProfile& Profile = Session->GetActiveShopProfile();
	const FAshfallShopModel& Pack = Session->GetShop();
	const int32 Price = FAshfallMerchantStock::Price(*Item, Profile, bSelling);
	const int32 Owned = Pack.Quantity(Item->Id);
	TWeakObjectPtr<UAshfallTradeWidget> Weak(this);

	// Head: picture tile, name, RARITY / CATEGORY, IN PACK tag.
	UHorizontalBox* Head = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	const FString Cat = CategoryOf(*Item);
	Head->AddChildToHorizontalBox(MakePaint(FVector2D(36.0, 36.0), [Cat](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 4.f, 4.f, 4.f), BgCell(), CyanDim(), 1.f);
		AshfallDraw::Icon(C, AshfallTrade::CategoryIcon(Cat), FVector2f(7.f, 7.f), FVector2f(22.f, 22.f), Cyan());
	}))->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
	UVerticalBox* Names = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	UTextBlock* NameText = MakeText(Item->Name, Font(T::Value), White());
	Names->AddChildToVerticalBox(NameText);
	UHorizontalBox* Kind = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Kind->AddChildToHorizontalBox(MakeText(AshfallTrade::RarityName(Item->Rarity) + TEXT(" / ") + Cat.ToUpper(), Font(T::Caption), WhiteDim()))->SetVerticalAlignment(VAlign_Center);
	if (Owned > 0)
	{
		UTextBlock* Tag = MakeText(TEXT("IN PACK"), FontPx(EFace::CapsSemiBold, 10.f, 0.3f, false), CyanBright());
		Kind->AddChildToHorizontalBox(MakePaint(FVector2D(8.0, 1.0), [](AshfallDraw::FCtx&, FVector2f) {}));
		UOverlay* TagBox = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		TagBox->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(FLinearColor(FColor(0x0A, 0x5E, 0x52)), 0.9f));
			AshfallDraw::Lines(C, AshfallDraw::CutRect(FVector2f(0.75f, 0.75f), S - FVector2f(1.5f, 1.5f), 0, 0, 0, 0), Mint(), 1.5f, true);
		}))->SetHorizontalAlignment(HAlign_Fill);
		TagBox->AddChildToOverlay(Tag)->SetPadding(FMargin(8.f, 2.f));
		Kind->AddChildToHorizontalBox(TagBox)->SetVerticalAlignment(VAlign_Center);
	}
	Names->AddChildToVerticalBox(Kind)->SetPadding(FMargin(0.f, 3.f, 0.f, 0.f));
	Head->AddChildToHorizontalBox(Names)->SetVerticalAlignment(VAlign_Center);
	Detail->AddChildToVerticalBox(Head);
	NameForQa(NameText, TEXT("merchant-detail-name"));

	// Picture box.
	UTexture2D* Picture = ItemPicture(Item->Icon);
	Detail->AddChildToVerticalBox(MakePaint(FVector2D(AshfallTrade::DetailW, 170.0), [Picture, Cat](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 10.f, 0.f), WithAlpha(Backing(), 0.5f), WithAlpha(CyanFaint(), 1.f), 1.f);
		if (Picture)
		{
			const float Side = FMath::Min(S.Y - 30.f, 150.f);
			AshfallDraw::Texture(C, Picture, FVector2f((S.X - Side) * 0.5f, (S.Y - Side) * 0.5f), FVector2f(Side, Side), FLinearColor::White);
		}
		else
		{
			AshfallDraw::Icon(C, AshfallTrade::CategoryIcon(Cat), FVector2f((S.X - 64.f) * 0.5f, (S.Y - 64.f) * 0.5f), FVector2f(64.f, 64.f), CyanDim());
		}
	}))->SetPadding(FMargin(0.f, 12.f, 0.f, 10.f));

	// Stat bars (Unity ct-bar: WATER +35, FOOD +20, STACK 3 / 10).
	for (const AshfallStations::FStatBar& Bar : AshfallStations::CounterBars(*Item, Session->GetCatalog().Consumable(Item->Id), Owned, bSelling))
	{
		UAshfallPaint* BarPaint = MakePaint(FVector2D(AshfallTrade::DetailW, Larger(24.f)), [Bar](AshfallDraw::FCtx& C, FVector2f S)
		{
			const FSlateFontInfo LF = Font(T::Caption, false);
			const FVector2f LS = AshfallDraw::Measure(Bar.Label, LF);
			AshfallDraw::Text(C, Bar.Label, LF, FVector2f(0.f, (S.Y - LS.Y) * 0.5f), White());
			UAshfallStationWidget::PaintMeter(C, FVector2f(104.f, S.Y * 0.5f - 2.f), FVector2f(S.X - 104.f - 70.f, 4.f), Bar.Fill, Cyan());
			const FSlateFontInfo VF = Font(T::Count, false);
			const FVector2f VS = AshfallDraw::Measure(Bar.Value, VF);
			AshfallDraw::Text(C, Bar.Value, VF, FVector2f(S.X - VS.X, (S.Y - VS.Y) * 0.5f), White());
		});
		Detail->AddChildToVerticalBox(BarPaint)->SetPadding(FMargin(0.f, 0.f, 0.f, 4.f));
		NameForQa(BarPaint, TEXT("merchant-detail-bar-") + Bar.Label.ToLower());
	}

	// Facts.
	auto Fact = [&](const FString& Label, const FString& Value, const FLinearColor& Tone)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Row->AddChildToHorizontalBox(MakeText(Label, Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Row->AddChildToHorizontalBox(MakeText(Value, Font(T::Data), Tone));
		USizeBox* RowSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		RowSize->SetHeightOverride(Larger(26.f));
		RowSize->SetContent(Row);
		UOverlay* Lined = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		Lined->AddChildToOverlay(MakePaint(FVector2D(10.0, 26.0), [](AshfallDraw::FCtx& C, FVector2f S)
		{
			AshfallDraw::Rect(C, FVector2f(0.f, S.Y - 1.f), FVector2f(S.X, 1.f), WithAlpha(CyanFaint(), 0.7f));
		}))->SetHorizontalAlignment(HAlign_Fill);
		UOverlaySlot* RowSlot = Lined->AddChildToOverlay(RowSize);
		RowSlot->SetVerticalAlignment(VAlign_Center);
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
		Detail->AddChildToVerticalBox(Lined);
	};
	Fact(TEXT("Unit weight"), FString::Printf(TEXT("%.2f kg"), Item->WeightKg), White());
	Fact(TEXT("Carried"), FString::FromInt(Owned), White());
	Fact(TEXT("Stack limit"), Item->MaxStack > 0 ? FString::FromInt(Item->MaxStack) : FString(TEXT("No item limit")), White());
	Fact(TEXT("Buy price"), FString::Printf(TEXT("%d cr"), FAshfallMerchantStock::Price(*Item, Profile, false)), AmberText());
	Fact(TEXT("Sell value"), FString::Printf(TEXT("%d cr"), FAshfallMerchantStock::Price(*Item, Profile, true)), AmberText());

	const AshfallStations::FShopItemDetail DetailModel = AshfallStations::BuildShopItemDetail(
		*Item, Session->GetCore().Character(), &Pack, Session->GetCore().Device(), bSelling);
	for (const AshfallStations::FShopDetailRow& Info : DetailModel.InfoRows)
	{
		Fact(Info.Label, Info.Value, Info.bAccent ? CyanBright() : White());
	}

	if (!DetailModel.CompareRows.IsEmpty())
	{
		UVerticalBox* CmpBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		UHorizontalBox* CmpHead = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		CmpHead->AddChildToHorizontalBox(MakeText(DetailModel.CompareHeading, FontPx(EFace::CapsSemiBold, 10.f, 0.8f), Cyan()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		if (DetailModel.bSameAsEquipped)
		{
			CmpHead->AddChildToHorizontalBox(MakeText(TEXT("EQUIPPED"), FontPx(EFace::CapsSemiBold, 10.f, 0.5f), Mint()));
		}
		else if (!DetailModel.EquippedName.IsEmpty())
		{
			CmpHead->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("Current: %s"), *DetailModel.EquippedName), FontPx(EFace::TextRegular, 10.f), WhiteDim()));
		}
		CmpBox->AddChildToVerticalBox(CmpHead)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));

		for (const AshfallStations::FShopCompareRow& Cmp : DetailModel.CompareRows)
		{
			UHorizontalBox* CmpRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
			CmpRow->AddChildToHorizontalBox(MakeText(Cmp.Label, FontPx(EFace::TextRegular, 11.f), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
			CmpRow->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("%s → %s"), *Cmp.CurrentValue, *Cmp.CandidateValue), Font(T::Data), White()))->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
			const FLinearColor DeltaCol = Cmp.Direction > 0 ? Mint() : (Cmp.Direction < 0 ? AmberText() : WhiteDim());
			CmpRow->AddChildToHorizontalBox(MakeText(Cmp.DeltaText, Font(T::Data), DeltaCol));
			CmpBox->AddChildToVerticalBox(CmpRow)->SetPadding(FMargin(0.f, 2.f, 0.f, 2.f));
		}

		UOverlay* CmpCard = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		CmpCard->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
		{
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 6.f, 0.f), WithAlpha(BgCell(), 0.78f), CyanDim(), 1.f);
		}))->SetHorizontalAlignment(HAlign_Fill);
		UOverlaySlot* CmpSlot = CmpCard->AddChildToOverlay(CmpBox);
		CmpSlot->SetPadding(FMargin(10.f, 8.f, 10.f, 8.f));
		CmpSlot->SetHorizontalAlignment(HAlign_Fill);
		Detail->AddChildToVerticalBox(CmpCard)->SetPadding(FMargin(0.f, 8.f, 0.f, 2.f));
	}

	UTextBlock* Description = MakeText(Item->Description, Font(T::Body), WhiteDim(), true);
	Detail->AddChildToVerticalBox(Description)->SetPadding(FMargin(0.f, 10.f, 0.f, 10.f));

	// What the trade does.
	const int32 After = Pack.GetCredits() + (bSelling ? Price : -Price);
	UHorizontalBox* Value = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Value->AddChildToHorizontalBox(MakeLabel(bSelling ? TEXT("Sell value") : TEXT("Price"), T::Caption, WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	if (FAshfallMerchantStock::HasSpecialistRate(*Item, Profile, bSelling))
	{
		UTextBlock* SpecTag = MakeText(TEXT("SPECIALIST RATE"), FontPx(EFace::CapsSemiBold, 9.f, 0.3f, false), Mint());
		UOverlay* SpecBox = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		SpecBox->AddChildToOverlay(MakePaint(FVector2D(10.0, 10.0), [](AshfallDraw::FCtx& C, FVector2f S)
		{
			AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(FLinearColor(FColor(0x0A, 0x5E, 0x52)), 0.85f));
			AshfallDraw::Lines(C, AshfallDraw::CutRect(FVector2f(0.75f, 0.75f), S - FVector2f(1.5f, 1.5f), 0, 0, 0, 0), Mint(), 1.2f, true);
		}))->SetHorizontalAlignment(HAlign_Fill);
		SpecBox->AddChildToOverlay(SpecTag)->SetPadding(FMargin(7.f, 2.f));
		UHorizontalBoxSlot* SpecSlot = Value->AddChildToHorizontalBox(SpecBox);
		SpecSlot->SetVerticalAlignment(VAlign_Center);
		SpecSlot->SetPadding(FMargin(0.f, 0.f, 10.f, 0.f));
	}
	Value->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("%d cr"), Price), Font(T::Value), AmberText()));
	Detail->AddChildToVerticalBox(Value)->SetPadding(FMargin(0.f, 4.f, 0.f, 4.f));
	UHorizontalBox* Balance = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Balance->AddChildToHorizontalBox(MakeText(TEXT("Balance after trade"), Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Balance->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("%d cr"), After), Font(T::Data), After < 0 ? AmberText() : White()));
	Detail->AddChildToVerticalBox(Balance)->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));

	// Action ("Buy one · 4 cr" / "Sell one · 2 cr"; salvage with more than one: Sell all) and its reason.
	const FString Reason = ReasonFor(*Item);
	const FString Label = FString::Printf(TEXT("%s one · %d cr"), bSelling ? TEXT("Sell") : TEXT("Buy"), Price);
	ActionButton = MakeTextButton(Label, Font(T::Title), EAshfallLook::StationButton, [Weak]() { if (Weak.IsValid()) { Weak->TradeSelected(); } },
		FVector2D(AshfallTrade::DetailW, 40.0), FString(), bSelling ? FString(TEXT("T")) : FString());
	ActionButton->SetIsEnabled(Reason.IsEmpty());
	Detail->AddChildToVerticalBox(ActionButton);
	NameForQa(ActionButton, TEXT("merchant-action"));
	if (bSelling && Owned > 1 && Reason.IsEmpty())
	{
		const FName Id = Item->Id;
		UAshfallButton* All = MakeTextButton(FString::Printf(TEXT("Sell all · %d %s %d cr"), Owned, AshfallTrade::Times, Price), Font(T::Body), EAshfallLook::StationChip,
			[Weak, Id]()
			{
				if (UAshfallTradeWidget* Self = Weak.Get())
				{
					if (UAshfallSessionSubsystem* S = Self->GetSession())
					{
						S->SellAllItem(Id);
					}
				}
			}, FVector2D(AshfallTrade::DetailW, 30.0), FString(), TEXT("Y"));
		Detail->AddChildToVerticalBox(All)->SetPadding(FMargin(0.f, 6.f, 0.f, 0.f));
		NameForQa(All, TEXT("merchant-action-all"));
	}
	UHorizontalBox* Note = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	const bool bBlocked = !Reason.IsEmpty();
	Note->AddChildToHorizontalBox(MakeIcon(bBlocked ? TEXT("lock") : TEXT("info"), 16.f, bBlocked ? AmberText() : Cyan()))->SetPadding(FMargin(0.f, 0.f, 6.f, 0.f));
	UTextBlock* NoteText = MakeText(bBlocked ? Reason : FString(TEXT("Items and credits transfer together.")), FontPx(EFace::TextMedium, 11.f), bBlocked ? AmberText() : WhiteDim(), true);
	Note->AddChildToHorizontalBox(NoteText)->SetVerticalAlignment(VAlign_Center);
	Detail->AddChildToVerticalBox(Note)->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));
	NameForQa(NoteText, TEXT("merchant-detail-reason"));
	FillOverlayPaints();
}

void UAshfallTradeWidget::TradeSelected()
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || Selected.IsNone())
	{
		return;
	}
	const FAshfallItemSpec* Item = Session->GetShop().Spec(Selected);
	if (Item && !ReasonFor(*Item).IsEmpty())
	{
		Cue(EAshfallCue::Unavailable);
		ShowNotice(ReasonFor(*Item), true);
		return;
	}
	if (bShelf)
	{
		BuyMagazine(Selected);
		return;
	}
	Session->TradeItem(Selected, bSelling);
}

void UAshfallTradeWidget::ShowNotice(const FString& Text, bool bRefused)
{
	if (NoticeText)
	{
		bNoticeRefused = bRefused;
		NoticeText->SetText(FText::FromString(Text));
		NoticeText->SetColorAndOpacity(FSlateColor(bRefused ? AmberText() : White()));
	}
}

FReply UAshfallTradeWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			Session->CloseModal();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_LeftShoulder || Key == EKeys::Gamepad_RightShoulder)
	{
		const UAshfallSessionSubsystem* Session = GetSession();
		const bool bHasMag = Session && Session->GetActiveShopProfile().bMagazines;
		if (Key == EKeys::Gamepad_LeftShoulder) { if (bShelf) SetSelling(true); else if (bSelling) SetSelling(false); }
		else { if (!bSelling && !bShelf) SetSelling(true); else if (bSelling && bHasMag) ShowShelf(); else if (bHasMag && bShelf) SetSelling(false); }
		return FReply::Handled();
	}
	if (Key == EKeys::Gamepad_FaceButton_Left)
	{
		TradeSelected();
		return FReply::Handled();
	}
	const TSharedPtr<SWidget> Focused = FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetKeyboardFocusedWidget() : nullptr;
	const bool bTyping = (SearchBox && SearchBox->HasKeyboardFocus())
		|| (Focused.IsValid() && (Focused->GetType() == FName(TEXT("SEditableText")) || Focused->GetType() == FName(TEXT("SMultiLineEditableText"))));
	if (Key == EKeys::Y && !bTyping && !InKeyEvent.IsControlDown() && !InKeyEvent.IsAltDown() && !bShelf && bSelling && !Selected.IsNone())
	{
		if (UAshfallSessionSubsystem* Session = GetSession())
		{
			Session->SellAllItem(Selected);
		}
		return FReply::Handled();
	}
	if (Key == EKeys::T && !bTyping && !InKeyEvent.IsControlDown() && !InKeyEvent.IsAltDown() && !bShelf && bSelling && !Selected.IsNone())
	{
		if (InKeyEvent.IsShiftDown())
		{
			if (UAshfallSessionSubsystem* Session = GetSession())
			{
				if (Session->GetShop().Quantity(Selected) > 1)
				{
					Session->SellAllItem(Selected);
					return FReply::Handled();
				}
			}
		}
		TradeSelected();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UAshfallTradeWidget::HandleSearchChanged(const FText& Text)
{
	const FString Next = Text.ToString();
	if (Next != Query)
	{
		Query = Next;
		Selected = NAME_None;
		Rebuild();
	}
}

void UAshfallTradeWidget::HandleSearchCommitted(const FText& Text, ETextCommit::Type Method)
{
	HandleSearchChanged(Text);
	if (Method == ETextCommit::OnEnter && RowOrder.Num() > 0)
	{
		bFocusSelectedPending = true;
	}
}

void UAshfallTradeWidget::ShowShelf()
{
	const UAshfallSessionSubsystem* Session = GetSession();
	if (!Session || !Session->GetActiveShopProfile().bMagazines || bShelf)
	{
		return;
	}
	bShelf = true;
	bSelling = false;
	Category = TEXT("All");
	Selected = NAME_None;
	Cue(EAshfallCue::Confirmation);
	Rebuild();
}

bool UAshfallTradeWidget::BuyMagazine(FName Id)
{
	UAshfallSessionSubsystem* Session = GetSession();
	if (!Session)
	{
		return false;
	}
	FString Message;
	const bool bOk = Session->GetCore().BuyMagazine(Id, Session->GetActiveShopProfile(), Session->GetVendorName(), Message);
	Cue(bOk ? EAshfallCue::Trade : EAshfallCue::Unavailable);
	ShowNotice(Message, !bOk);
	Rebuild();
	return bOk;
}

void UAshfallTradeWidget::RebuildMagazineDetail(const FAshfallItemSpec& Item)
{
	const UAshfallSessionSubsystem* Session = GetSession();
	const FAshfallCraftingModel* Model = Session ? Session->GetCore().Crafting() : nullptr;
	const bool bOwned = Model && Model->OwnsMagazine(Item.Id);
	const TArray<const FAshfallCraftRecipe*> Taught = Model ? Model->MagazineRecipes(Item.Id) : TArray<const FAshfallCraftRecipe*>();
	TWeakObjectPtr<UAshfallTradeWidget> Weak(this);
	UTextBlock* NameText = MakeText(Item.Name, Font(T::Value), White());
	Detail->AddChildToVerticalBox(NameText);
	NameForQa(NameText, TEXT("merchant-detail-name"));
	Detail->AddChildToVerticalBox(MakeText(AshfallTrade::RarityName(Item.Rarity) + TEXT(" / DIGITAL MAGAZINE"), Font(T::Caption), WhiteDim()))->SetPadding(FMargin(0.f, 3.f, 0.f, 10.f));
	UTexture2D* Picture = ItemPicture(Item.Icon);
	Detail->AddChildToVerticalBox(MakePaint(FVector2D(AshfallTrade::DetailW, 150.0), [Picture](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(0.f, 0.f, 10.f, 0.f), WithAlpha(Backing(), 0.5f), WithAlpha(CyanFaint(), 1.f), 1.f);
		if (Picture) { const float Side = S.Y - 24.f; AshfallDraw::Texture(C, Picture, FVector2f((S.X - Side) * 0.5f, 12.f), FVector2f(Side, Side), FLinearColor::White); }
		else { AshfallDraw::Icon(C, TEXT("journal"), FVector2f((S.X - 56.f) * 0.5f, (S.Y - 56.f) * 0.5f), FVector2f(56.f, 56.f), CyanDim()); }
	}))->SetPadding(FMargin(0.f, 0.f, 0.f, 10.f));
	auto Fact = [&](const FString& Label, const FString& Value)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Row->AddChildToHorizontalBox(MakeText(Label, Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Row->AddChildToHorizontalBox(MakeText(Value, Font(T::Data), White()));
		Detail->AddChildToVerticalBox(Row)->SetPadding(FMargin(0.f, 3.f, 0.f, 3.f));
	};
	Fact(TEXT("Format"), TEXT("Field slate download"));
	Fact(TEXT("Schematics"), FString::FromInt(Taught.Num()));
	Fact(TEXT("Status"), bOwned ? TEXT("On your slate") : TEXT("Not downloaded"));
	Fact(TEXT("Made at"), TEXT("Brann's workbench, Salvage"));
	Detail->AddChildToVerticalBox(MakeText(TEXT("TEACHES"), Font(T::Caption), Cyan()))->SetPadding(FMargin(0.f, 8.f, 0.f, 4.f));
	for (const FAshfallCraftRecipe* R : Taught)
	{
		const bool bKnown = Model && Model->Knows(R->Id);
		UTextBlock* Line = MakeText(R->Name + TEXT("  ·  ") + Model->Data().GroupName(R->Group) + (bKnown ? TEXT("  ·  known") : TEXT("")), Font(T::Body), White());
		Line->SetWrapTextAt(AshfallTrade::DetailW);
		Detail->AddChildToVerticalBox(Line);
	}
	const int32 Credits = Session ? Session->GetShop().GetCredits() : 0;
	UHorizontalBox* Value = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	Value->AddChildToHorizontalBox(MakeLabel(TEXT("Download"), T::Caption, WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Value->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("%d cr"), Item.BuyPrice), Font(T::Value), AmberText()));
	Detail->AddChildToVerticalBox(Value)->SetPadding(FMargin(0.f, 10.f, 0.f, 4.f));
	if (!bOwned)
	{
		UHorizontalBox* Balance = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		Balance->AddChildToHorizontalBox(MakeText(TEXT("Balance after download"), Font(T::Body), WhiteDim()))->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		Balance->AddChildToHorizontalBox(MakeText(FString::Printf(TEXT("%d cr"), Credits - Item.BuyPrice), Font(T::Data), Credits < Item.BuyPrice ? AmberText() : White()));
		Detail->AddChildToVerticalBox(Balance)->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
	}
	const FString Reason = ReasonFor(Item);
	ActionButton = MakeTextButton(bOwned ? FString(TEXT("On your slate")) : FString::Printf(TEXT("Download · %d cr"), Item.BuyPrice), Font(T::Title), EAshfallLook::StationButton,
		[Weak]() { if (Weak.IsValid()) { Weak->TradeSelected(); } }, FVector2D(AshfallTrade::DetailW, 40.0));
	ActionButton->SetIsEnabled(Reason.IsEmpty());
	Detail->AddChildToVerticalBox(ActionButton);
	NameForQa(ActionButton, TEXT("merchant-action"));
	UHorizontalBox* Note = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	const bool bBlocked = !Reason.IsEmpty() && !bOwned;
	Note->AddChildToHorizontalBox(MakeIcon(bBlocked ? TEXT("warning") : (bOwned ? TEXT("check") : TEXT("info")), 16.f, bBlocked ? AmberText() : (bOwned ? Mint() : Cyan())))->SetPadding(FMargin(0.f, 0.f, 6.f, 0.f));
	UTextBlock* NoteText = MakeText(bOwned ? FString(TEXT("Every schematic in this issue is already on your slate.")) : (bBlocked ? Reason : FString(TEXT("Downloads to your field slate; nothing is carried. The schematics appear at Brann's workbench."))),
		FontPx(EFace::TextMedium, 11.f), bBlocked ? AmberText() : WhiteDim());
	NoteText->SetWrapTextAt(AshfallTrade::DetailW - 24.f);
	Note->AddChildToHorizontalBox(NoteText)->SetVerticalAlignment(VAlign_Center);
	Detail->AddChildToVerticalBox(Note)->SetPadding(FMargin(0.f, 8.f, 0.f, 0.f));
	NameForQa(NoteText, TEXT("merchant-detail-reason"));
}
