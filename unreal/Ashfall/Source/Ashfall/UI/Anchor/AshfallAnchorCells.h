// An interactive field of drawn cells for the Anchor apps: the pack grid, the hotbar strip, the worn-kit boxes and the
// body-map slots are cells of one widget so a drag can run from any cell to any other (Unity PackPanel's drag ghost and
// drops). Cells are drawn by the app (PaintCell), may sit in one vertical scroll region (wheel, whole-row clamp, 3 px
// track: RULES 4), and are keyboard focusable as a group: arrows move between cells by position, Enter selects,
// digits and other keys go to OnKey. A pointer press that moves 7 units starts a drag (as Unity's 7-unit threshold).
#pragma once

#include "CoreMinimal.h"
#include "Components/Widget.h"
#include "UI/AshfallDraw.h"
#include "Widgets/SLeafWidget.h"
#include "AshfallAnchorCells.generated.h"

struct FAshfallCell
{
	FString Id;
	/** Local units; for a scrolled cell, its place in the scrolled content (top = 0 at the scroll region's top). */
	FBox2f Rect = FBox2f(ForceInit);
	bool bScrolls = false;
	bool bEnabled = true;
	bool bFocusable = true;
	bool bDraggable = false;
	bool bDropTarget = false;
};

struct FAshfallCellState
{
	bool bHovered = false;
	bool bFocused = false;
	bool bSelected = false;
	bool bDragSource = false;
	/** A drag is over this cell and OnCanDrop accepts it. */
	bool bDropOk = false;
	bool bDropRefused = false;
	bool bGroupFocused = false;
};

class ASHFALL_API SAshfallAnchorCells : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAshfallAnchorCells) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { SetCanTick(true); }

	TArray<FAshfallCell> Cells;
	FVector2D Desired = FVector2D(100.0, 100.0);
	FBox2f ScrollRect = FBox2f(ForceInit);
	float ScrollContent = 0.f;
	float ScrollY = 0.f;
	float RowStep = 0.f;
	FString Selected;

	TFunction<void(AshfallDraw::FCtx&, FVector2f /*Size*/)> PaintBack;
	TFunction<void(AshfallDraw::FCtx&, const FAshfallCell&, const FAshfallCellState&, const FBox2f& /*Drawn rect*/)> PaintCell;
	/** Drawn last: the drag ghost at the pointer (local units). */
	TFunction<void(AshfallDraw::FCtx&, const FString& /*Dragged id*/, FVector2f /*Pointer*/)> PaintGhost;
	TFunction<void(const FString&)> OnSelect;
	TFunction<void(const FString&)> OnActivate;
	TFunction<void(const FString&)> OnContext;
	TFunction<void(const FString&)> OnFocusCell;
	TFunction<bool(const FString& /*From*/, const FString& /*To*/)> OnCanDrop;
	/** To = "" when dropped on no target (inside or outside the widget). */
	TFunction<void(const FString& /*From*/, const FString& /*To*/)> OnDrop;
	TFunction<void(const FString&)> OnDragStart;
	TFunction<bool(const FString& /*Focused id*/, const FKeyEvent&)> OnKey;
	/** Optional turntable orbit drag area (used for 3D character/weapon preview when no cell is under pointer). */
	FBox2f OrbitRect = FBox2f(ForceInit);
	TFunction<void(float /*DeltaX*/)> OnOrbitDrag;
	TFunction<void()> OnOrbitReset;

	/** Focus a cell by id (keyboard focus must already be on the widget for it to show). */
	void FocusCell(const FString& Id);
	const FString& GetFocusedCell() const { return FocusId; }
	bool IsDragging() const { return bDragging; }
	/** Where a cell is drawn now (scroll applied), local units; false when not found or scrolled out of view. */
	bool DrawnRect(const FString& Id, FBox2f& Out) const;
	void ScrollToShow(const FString& Id);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return Desired; }
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent) override;
	virtual void OnFocusLost(const FFocusEvent& InFocusEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const override;

private:
	int32 HitTest(FVector2f Local) const;
	FBox2f Drawn(const FAshfallCell& C) const;
	void EndDrag(const FString& Target);
	void SetFocusId(const FString& Id);
	FString HoverId, FocusId, PressId, DragId;
	FVector2f PressAt = FVector2f::ZeroVector, Pointer = FVector2f::ZeroVector;
	bool bPressed = false, bDragging = false, bHasFocus = false, bOrbiting = false;
	float LastOrbitX = 0.f;
};

UCLASS()
class ASHFALL_API UAshfallAnchorCells : public UWidget
{
	GENERATED_BODY()

public:
	/** The Slate side (valid after the widget is built: create it, add it to a panel, then configure). */
	SAshfallAnchorCells& Get();
	TSharedPtr<SAshfallAnchorCells> GetSlate() const { return MyCells; }
	/** QA elements for every drawn cell as "<Prefix><id>" (viewport pixels), plus selection and focus. */
	void AppendQa(UWidget* Owner, const FString& Prefix, TArray<TSharedPtr<class FJsonValue>>& Out) const;
	void Focus(APlayerController* PC);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

private:
	TSharedPtr<SAshfallAnchorCells> MyCells;
	FVector2D Size = FVector2D(100.0, 100.0);
};
