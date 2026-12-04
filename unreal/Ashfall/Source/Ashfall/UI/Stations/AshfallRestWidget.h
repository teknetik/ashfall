// Bunk rest (Unity RestPanel, boards/trade rest-*): a cut-corner plate at the right with the bed icon, BUNK / Rest and
// save, the lead (the bunk, the time, vitality), the note, three choices (Sleep until morning · 06:30, Rest until
// evening · 18:30, Rest a while), the hints and the way out, plus a bracket on the bunk when the world gives one.
// A choice calls UAshfallSessionSubsystem::Rest (the session rests, heals, saves and closes).
#pragma once

#include "CoreMinimal.h"
#include "UI/Stations/AshfallStationWidget.h"
#include "AshfallRestWidget.generated.h"

class UTextBlock;

UCLASS()
class ASHFALL_API UAshfallRestWidget : public UAshfallStationWidget
{
	GENERATED_BODY()

public:
	static constexpr float Morning = 6.5f;
	static constexpr float Evening = 18.5f;
	virtual void Opened() override;
	/** The bunk on screen (the world gives it; none = no bracket). */
	TFunction<bool(FVector2D& OutMin, FVector2D& OutMax)> BunkOnScreen;

protected:
	virtual void Build(class UCanvasPanel* Root) override;
	virtual void Rebuild() override;
	virtual UAshfallButton* DefaultFocus() const override { return MorningButton.Get(); }

private:
	void Choose(float Hour);
	UPROPERTY(Transient) TObjectPtr<UTextBlock> LeadText;
	UPROPERTY(Transient) TObjectPtr<UAshfallButton> MorningButton;
};
