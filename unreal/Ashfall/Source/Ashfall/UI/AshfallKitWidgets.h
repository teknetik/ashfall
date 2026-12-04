// The kit's two building blocks for screens built in code:
//   UAshfallPaint  - a leaf that draws itself with a lambda (frames, meters, compass, icons, falloffs, keycaps);
//   UAshfallButton - a focusable control whose look is drawn by a lambda from its state (normal, hovered, focused,
//                    pressed, disabled), so each place can follow its own RULES.md section 2 focus look: System screens
//                    (bar beside the lettering, pointer moves focus), stations (bar, brackets, raised band) and so on.
// Both are plain UWidgets (no Blueprint assets), so the QA layout (UAshfallWidgetBase::NameForQa) sees them.
#pragma once

#include "CoreMinimal.h"
#include "Components/ContentWidget.h"
#include "Components/Widget.h"
#include "UI/AshfallDraw.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "AshfallKitWidgets.generated.h"

using FAshfallPaintFn = TFunction<void(AshfallDraw::FCtx& /*Ctx*/, FVector2f /*Size*/)>;

class ASHFALL_API SAshfallPaint : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAshfallPaint) : _Size(FVector2D(16.0, 16.0)) {}
		SLATE_ARGUMENT(FVector2D, Size)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { DesiredSize = InArgs._Size; SetCanTick(false); }
	void SetPaint(FAshfallPaintFn InFn) { PaintFn = MoveTemp(InFn); }
	void SetDesiredSize(FVector2D InSize) { if (DesiredSize != InSize) { DesiredSize = InSize; Invalidate(EInvalidateWidgetReason::Layout); } }

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return DesiredSize; }

private:
	FAshfallPaintFn PaintFn;
	FVector2D DesiredSize;
};

UCLASS()
class ASHFALL_API UAshfallPaint : public UWidget
{
	GENERATED_BODY()

public:
	void SetPaint(FAshfallPaintFn InFn);
	void SetSize(FVector2D InSize);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

private:
	TSharedPtr<SAshfallPaint> MyPaint;
	FAshfallPaintFn PaintFn;
	FVector2D Size = FVector2D(16.0, 16.0);
};

/** State handed to a button's look. */
struct FAshfallButtonState
{
	bool bHovered = false;
	bool bFocused = false;
	bool bPressed = false;
	bool bEnabled = true;
	/** 0..1 eased focus amount (for the bar's 140 ms fade); 1 at once under Reduced Motion. */
	float FocusAlpha = 0.f;
	float HoverAlpha = 0.f;
	/** Pointer position in local units at the last press or move over the control (sliders read it). */
	FVector2f Pointer = FVector2f::ZeroVector;
	FVector2f LocalSize = FVector2f::ZeroVector;
};

using FAshfallButtonLookFn = TFunction<void(AshfallDraw::FCtx& /*Ctx*/, FVector2f /*Size*/, const FAshfallButtonState& /*State*/)>;

class ASHFALL_API SAshfallButton : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAshfallButton) {}
		SLATE_DEFAULT_SLOT(FArguments, Content)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void SetContent(TSharedRef<SWidget> InContent);
	void SetPadding(const FMargin& InPadding);

	FAshfallButtonLookFn Look;
	TFunction<void()> OnClicked;
	/** Enter / Space when set (else OnClicked): a ledger row selects on click but trades on Enter. */
	TFunction<void()> OnKeyActivate;
	/** Left / Right (or the pointer dragging while pressed) on a focused control: -1 / +1; returns true when used. */
	TFunction<bool(int32)> OnAdjust;
	TFunction<void(float /*Fraction*/)> OnDrag;
	/** Called when keyboard focus arrives (the System move cue, keeping a list scrolled). */
	TFunction<void()> OnFocused;
	/** A pointer movement over the control moves keyboard focus to it (System screens, RULES 2.1). */
	bool bHoverMovesFocus = false;
	FVector2D DragRange = FVector2D(0.0, 0.0);
	FMargin Padding = FMargin(0.f);
	FVector2D MinSize = FVector2D(0.0, 0.0);

	const FAshfallButtonState& GetState() const { return State; }

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual bool SupportsKeyboardFocus() const override { return IsEnabled(); }
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseEnter(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnKeyUp(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent) override;
	virtual void OnFocusLost(const FFocusEvent& InFocusEvent) override;
	virtual FVector2D ComputeDesiredSize(float LayoutScale) const override;
	virtual bool IsInteractable() const override { return IsEnabled(); }
	virtual FCursorReply OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const override;

private:
	void Activate();
	FAshfallButtonState State;
	TSharedPtr<class SBox> Box;
	double PressedUntil = 0.0;
};

UCLASS()
class ASHFALL_API UAshfallButton : public UContentWidget
{
	GENERATED_BODY()

public:
	FAshfallButtonLookFn Look;
	TFunction<void()> OnClicked;
	TFunction<void()> OnKeyActivate;
	TFunction<bool(int32)> OnAdjust;
	TFunction<void(float)> OnDrag;
	TFunction<void()> OnFocused;
	bool bHoverMovesFocus = false;
	/** OnDrag gets the pointer's fraction across [DragFrom, DragTo] (local x). */
	FVector2D DragRange = FVector2D(0.0, 0.0);
	FMargin Padding = FMargin(0.f);
	FVector2D MinSize = FVector2D(0.0, 0.0);

	bool HasFocus() const;
	void Focus(APlayerController* Owner);
	TSharedPtr<SAshfallButton> GetSlateButton() const { return MyButton; }

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;
	virtual void OnSlotAdded(UPanelSlot* InSlot) override;
	virtual void OnSlotRemoved(UPanelSlot* InSlot) override;

private:
	TSharedPtr<SAshfallButton> MyButton;
};
