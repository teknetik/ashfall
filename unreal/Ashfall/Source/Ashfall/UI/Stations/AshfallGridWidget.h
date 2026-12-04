// Lattice Jack sector grid (Unity LatticeGridPresenter + GameSession CityState.Grid, boards/benches j1-j4): a centred
// station frame, SECTOR LATTICE / Lattice Jack · Athen Hill uplink, the signal line and its meter (filling over the
// catalog's transition seconds), one row per destination (sector nodes link; unlocked Outer Berms relays travel after a
// confirmation; relays are locked with an amber reason while a droid is engaged), the info and notice lines, the
// footer and the arcs either side. The grid is not a session modal yet (port/NOTES-session.md deviation 7): the
// stations manager keeps it as its own page and blocks gameplay input while it is up.
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallGridWidget.generated.h"

class UTextBlock;
class UVerticalBox;

UCLASS()
class ASHFALL_API UAshfallGridWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	virtual void Opened() override;
	virtual void CloseStation() override;
	virtual void AppendQaState(const TSharedRef<class FJsonObject>& Out) const override;
	AshfallStations::FAshfallSectorGrid& Grid() { return GridModel; }
	/** Closes the page (set by the stations manager). */
	TFunction<void()> OnClose;
	/** World travel to an Outer Berms relay (unset: the port has no relays yet; says so). */
	static TFunction<bool(const UObject* /*WorldContext*/, const FString& /*TerminalId*/, FString& /*OutWhy*/)> FastTravel;
	/** Combat: a droid is engaged (relays locked with this reason; empty = none). */
	static TFunction<FString(const UObject*)> CombatBlock;
	void SelectNode(int32 Index);
	void Confirm();

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
	AshfallStations::FAshfallSectorGrid GridModel;
	bool bWasReady = false;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> Nodes;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> InfoText;
	UPROPERTY(Transient) TArray<TObjectPtr<UAshfallButton>> NodeButtons;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> ConfirmButton;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> CloseButton;
};
