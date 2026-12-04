// Merchant counter (Unity MerchantPanel + TradeStationKit, Station.uss, boards/trade): one chamfered station frame at
// the left of the screen with the counter sign and credits, BUY / SELL tabs, category chips, the item ledger
// (picture, name, carried, unit price), the inspector of the selected item (picture, facts, description, what the
// trade does to the balance, the action and its reason when unavailable), the notice line and the footer (field
// pack figures, key hints). One click or arrow key selects a row (as Unity: focus selects); Enter, double click or the
// action button trades. The trade itself stays one atomic session call (TradeItem / SellAllSalvage).
#pragma once

#include "CoreMinimal.h"
#include "UI/AshfallWidgetBase.h"
#include "AshfallTradeWidget.generated.h"

class UScrollBox;
class UTextBlock;
class UVerticalBox;
class UHorizontalBox;
struct FAshfallItemSpec;
class UTexture2D;
class UEditableText;

UCLASS()
class ASHFALL_API UAshfallTradeWidget : public UAshfallWidgetBase
{
	GENERATED_BODY()

public:
	/** Rebuilds from the session on the next tick. */
	void Refresh() { bRefreshPending = true; }
	void ShowNotice(const FString& Text, bool bRefused);
	void ResetForOpen();

	/** Item picture (Unity UI/ItemIcons.uss), imported by the `ui` step; null when missing. */
	static UTexture2D* ItemPicture(const FString& IconClass);
	/** Unity's category chip for an item (MerchantStock.Category: Mods, Implants, Equipment, Supplies, else Parts). */
	static FString CategoryOf(const FAshfallItemSpec& Item);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	void Rebuild();
	void RebuildDetail();
	void Select(FName Id, bool bFocusRow);
	void TradeSelected();
	void SetSelling(bool bInSelling);
	FString ReasonFor(const FAshfallItemSpec& Item) const;
	void ShowShelf();
	void RebuildMagazineDetail(const FAshfallItemSpec& Item);
	bool BuyMagazine(FName Id);
	UFUNCTION() void HandleSearchChanged(const FText& Text);
	UFUNCTION() void HandleSearchCommitted(const FText& Text, ETextCommit::Type Method);

	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubtitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> CreditsText;
	UPROPERTY(Transient) TObjectPtr<UHorizontalBox> ChipRow;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ColumnHeadCount;
	UPROPERTY(Transient) TObjectPtr<UScrollBox> List;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ListCount;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Detail;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoticeText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> PackText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> BuyTab;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> SellTab;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> ActionButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> ShelfTab;
	UPROPERTY(Transient) TObjectPtr<UEditableText> SearchBox;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAshfallButton>> Rows;

	TArray<FName> RowOrder;
	FName Selected;
	bool bSelling = false;
	/** The MAGAZINES shelf (counters with ShopProfile.magazines; Field Supply). */
	bool bShelf = false;
	FString Query;
	FString Category = TEXT("All");
	bool bRefreshPending = false;
	bool bFocusSelectedPending = false;
	bool bNoticeRefused = false;
	double LastRowClick = 0.0;
	FName LastRowClicked;
};
