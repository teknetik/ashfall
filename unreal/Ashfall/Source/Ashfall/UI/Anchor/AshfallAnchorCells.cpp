#include "UI/Anchor/AshfallAnchorCells.h"

#include "Blueprint/SlateBlueprintLibrary.h"
#include "Components/PanelWidget.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/LocalPlayer.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "UI/Anchor/AshfallAnchorRules.h"
#include "UI/AshfallStyle.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorCells)

namespace
{
	constexpr float DragThreshold = 7.f;
}

FBox2f SAshfallAnchorCells::Drawn(const FAshfallCell& C) const
{
	if (!C.bScrolls)
	{
		return C.Rect;
	}
	const FVector2f Off(ScrollRect.Min.X, ScrollRect.Min.Y - ScrollY);
	return FBox2f(C.Rect.Min + Off, C.Rect.Max + Off);
}

bool SAshfallAnchorCells::DrawnRect(const FString& Id, FBox2f& Out) const
{
	for (const FAshfallCell& C : Cells)
	{
		if (C.Id == Id)
		{
			Out = Drawn(C);
			if (C.bScrolls && (Out.Max.Y <= ScrollRect.Min.Y + 0.5f || Out.Min.Y >= ScrollRect.Max.Y - 0.5f))
			{
				return false;
			}
			return true;
		}
	}
	return false;
}

int32 SAshfallAnchorCells::HitTest(FVector2f Local) const
{
	for (int32 I = Cells.Num() - 1; I >= 0; --I)
	{
		const FAshfallCell& C = Cells[I];
		if (C.bScrolls && !ScrollRect.IsInside(Local))
		{
			continue;
		}
		if (Drawn(C).IsInside(Local))
		{
			return I;
		}
	}
	return INDEX_NONE;
}

void SAshfallAnchorCells::ScrollToShow(const FString& Id)
{
	for (const FAshfallCell& C : Cells)
	{
		if (C.Id == Id && C.bScrolls)
		{
			const float View = ScrollRect.GetSize().Y;
			if (C.Rect.Min.Y < ScrollY)
			{
				ScrollY = C.Rect.Min.Y;
			}
			else if (C.Rect.Max.Y > ScrollY + View)
			{
				ScrollY = C.Rect.Max.Y - View;
			}
			ScrollY = AshfallAnchorRules::ClampScroll(ScrollY, ScrollContent, View);
		}
	}
}

void SAshfallAnchorCells::SetFocusId(const FString& Id)
{
	if (FocusId != Id)
	{
		FocusId = Id;
		ScrollToShow(Id);
		if (OnFocusCell)
		{
			TFunction<void(const FString&)> Fn = OnFocusCell;
			Fn(Id);
		}
	}
}

void SAshfallAnchorCells::FocusCell(const FString& Id)
{
	SetFocusId(Id);
}

int32 SAshfallAnchorCells::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& MyCullingRect, FSlateWindowElementList& Out,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	AshfallDraw::FCtx Ctx(Out, LayerId, G, InWidgetStyle.GetColorAndOpacityTint().A);
	const FVector2f Size(G.GetLocalSize());
	if (PaintBack)
	{
		PaintBack(Ctx, Size);
	}
	Ctx.Layer += 4;
	FString DropTarget;
	bool bDropOk = false;
	if (bDragging)
	{
		const int32 Hit = HitTest(Pointer);
		if (Hit != INDEX_NONE && Cells[Hit].bDropTarget && Cells[Hit].Id != DragId)
		{
			DropTarget = Cells[Hit].Id;
			bDropOk = OnCanDrop ? OnCanDrop(DragId, DropTarget) : true;
		}
	}
	auto PaintOne = [&](const FAshfallCell& C)
	{
		FAshfallCellState S;
		S.bHovered = C.Id == HoverId && !bDragging;
		S.bFocused = bHasFocus && C.Id == FocusId;
		S.bGroupFocused = bHasFocus;
		S.bSelected = C.Id == Selected;
		S.bDragSource = bDragging && C.Id == DragId;
		S.bDropOk = C.Id == DropTarget && bDropOk;
		S.bDropRefused = C.Id == DropTarget && !bDropOk;
		if (PaintCell)
		{
			PaintCell(Ctx, C, S, Drawn(C));
		}
	};
	for (const FAshfallCell& C : Cells)
	{
		if (!C.bScrolls)
		{
			PaintOne(C);
		}
	}
	if (ScrollRect.bIsValid && ScrollRect.GetSize().X > 0.f)
	{
		const FVector2D A = G.LocalToAbsolute(FVector2D(ScrollRect.Min.X, ScrollRect.Min.Y));
		const FVector2D B = G.LocalToAbsolute(FVector2D(ScrollRect.Max.X, ScrollRect.Max.Y));
		Out.PushClip(FSlateClippingZone(FSlateRect(A.X, A.Y, B.X, B.Y)));
		for (const FAshfallCell& C : Cells)
		{
			if (C.bScrolls)
			{
				const FBox2f D = Drawn(C);
				if (D.Max.Y >= ScrollRect.Min.Y && D.Min.Y <= ScrollRect.Max.Y)
				{
					PaintOne(C);
				}
			}
		}
		Out.PopClip();
		// RULES 4: a 3 px track at the region's right edge when the list scrolls.
		const float View = ScrollRect.GetSize().Y;
		const FVector2f Thumb = AshfallAnchorRules::ScrollThumb(ScrollY, ScrollContent, View, View);
		if (Thumb.Y > 0.f)
		{
			const float X = ScrollRect.Max.X + 4.f;
			AshfallDraw::Rect(Ctx, FVector2f(X, ScrollRect.Min.Y), FVector2f(3.f, View), AshfallStyle::WithAlpha(AshfallStyle::CyanFaint(), 0.6f));
			AshfallDraw::Rect(Ctx, FVector2f(X, ScrollRect.Min.Y + Thumb.X), FVector2f(3.f, Thumb.Y), AshfallStyle::Cyan());
		}
	}
	if (bDragging && PaintGhost)
	{
		Ctx.Layer += 8;
		PaintGhost(Ctx, DragId, Pointer);
	}
	return Ctx.Layer + 8;
}

FReply SAshfallAnchorCells::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	Pointer = Local;
	const int32 Hit = HitTest(Local);
	if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		if (Hit != INDEX_NONE && Cells[Hit].bEnabled && OnContext)
		{
			TFunction<void(const FString&)> Fn = OnContext;
			Fn(Cells[Hit].Id);
		}
		return FReply::Handled();
	}
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	FReply Reply = FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
	if (Hit == INDEX_NONE || !Cells[Hit].bEnabled)
	{
		if (Hit == INDEX_NONE && OrbitRect.bIsValid && OrbitRect.IsInside(Local) && OnOrbitDrag)
		{
			bOrbiting = true;
			LastOrbitX = Local.X;
			return Reply.CaptureMouse(SharedThis(this));
		}
		return Reply;
	}
	PressId = Cells[Hit].Id;
	PressAt = Local;
	bPressed = true;
	SetFocusId(PressId);
	return Reply.CaptureMouse(SharedThis(this));
}

FReply SAshfallAnchorCells::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	const FVector2f Local(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	Pointer = Local;
	FReply Reply = FReply::Handled();
	if (HasMouseCapture())
	{
		Reply.ReleaseMouseCapture();
	}
	if (bOrbiting)
	{
		bOrbiting = false;
	}
	else if (bDragging)
	{
		const int32 Hit = HitTest(Local);
		const FString Target = Hit != INDEX_NONE && Cells[Hit].bDropTarget ? Cells[Hit].Id : FString();
		EndDrag(Target);
	}
	else if (bPressed)
	{
		const int32 Hit = HitTest(Local);
		if (Hit != INDEX_NONE && Cells[Hit].Id == PressId && OnSelect)
		{
			TFunction<void(const FString&)> Fn = OnSelect;
			Fn(PressId);
		}
	}
	bPressed = false;
	return Reply;
}

FReply SAshfallAnchorCells::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	const int32 Hit = HitTest(Local);
	if (Hit != INDEX_NONE && Cells[Hit].bEnabled && OnActivate)
	{
		TFunction<void(const FString&)> Fn = OnActivate;
		Fn(Cells[Hit].Id);
	}
	else if (Hit == INDEX_NONE && OrbitRect.bIsValid && OrbitRect.IsInside(Local) && OnOrbitReset)
	{
		TFunction<void()> Fn = OnOrbitReset;
		Fn();
	}
	return FReply::Handled();
}

FReply SAshfallAnchorCells::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	Pointer = Local;
	if (bOrbiting)
	{
		const float DeltaX = Local.X - LastOrbitX;
		LastOrbitX = Local.X;
		if (OnOrbitDrag && FMath::Abs(DeltaX) > 0.01f)
		{
			TFunction<void(float)> Fn = OnOrbitDrag;
			Fn(DeltaX);
		}
		return FReply::Handled();
	}
	const int32 Hit = HitTest(Local);
	HoverId = Hit != INDEX_NONE ? Cells[Hit].Id : FString();
	if (bPressed && !bDragging && (Local - PressAt).Size() >= DragThreshold)
	{
		const FAshfallCell* Source = Cells.FindByPredicate([this](const FAshfallCell& C) { return C.Id == PressId; });
		if (Source && Source->bDraggable)
		{
			bDragging = true;
			DragId = PressId;
			if (OnDragStart)
			{
				TFunction<void(const FString&)> Fn = OnDragStart;
				Fn(DragId);
			}
		}
	}
	return HasMouseCapture() ? FReply::Handled() : FReply::Unhandled();
}

FReply SAshfallAnchorCells::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	if (!ScrollRect.bIsValid || !ScrollRect.IsInside(Local) || ScrollContent <= ScrollRect.GetSize().Y)
	{
		return FReply::Unhandled();
	}
	const float Step = RowStep > 0.f ? RowStep : 40.f;
	ScrollY = AshfallAnchorRules::ClampScroll(ScrollY - MouseEvent.GetWheelDelta() * Step, ScrollContent, ScrollRect.GetSize().Y);
	return FReply::Handled();
}

void SAshfallAnchorCells::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	HoverId.Reset();
}

void SAshfallAnchorCells::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	// Lost capture (window change, Escape): the drag ends with nothing moved (Unity's watchdog).
	if (bDragging)
	{
		EndDrag(TEXT("\x01lost"));
	}
	bPressed = false;
	bOrbiting = false;
}

FCursorReply SAshfallAnchorCells::OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const
{
	if (bOrbiting)
	{
		return FCursorReply::Cursor(EMouseCursor::GrabHandClosed);
	}
	if (OnOrbitDrag && OrbitRect.bIsValid && OrbitRect.IsInside(Pointer) && HitTest(Pointer) == INDEX_NONE)
	{
		return FCursorReply::Cursor(EMouseCursor::GrabHand);
	}
	return FCursorReply::Cursor(EMouseCursor::Default);
}

void SAshfallAnchorCells::EndDrag(const FString& Target)
{
	const FString From = DragId;
	bDragging = false;
	DragId.Reset();
	if (Target == TEXT("\x01lost"))
	{
		return;
	}
	if (OnDrop)
	{
		TFunction<void(const FString&, const FString&)> Fn = OnDrop;
		Fn(From, Target == From ? FString() : Target);
	}
}

FReply SAshfallAnchorCells::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (bDragging && Key == EKeys::Escape)
	{
		EndDrag(TEXT("\x01lost"));
		if (HasMouseCapture())
		{
			return FReply::Handled().ReleaseMouseCapture();
		}
		return FReply::Handled();
	}
	if (OnKey)
	{
		TFunction<bool(const FString&, const FKeyEvent&)> Fn = OnKey;
		if (Fn(FocusId, InKeyEvent))
		{
			return FReply::Handled();
		}
	}
	FVector2f Dir = FVector2f::ZeroVector;
	if (Key == EKeys::Left) Dir = FVector2f(-1.f, 0.f);
	else if (Key == EKeys::Right) Dir = FVector2f(1.f, 0.f);
	else if (Key == EKeys::Up) Dir = FVector2f(0.f, -1.f);
	else if (Key == EKeys::Down) Dir = FVector2f(0.f, 1.f);
	if (!Dir.IsZero() && !InKeyEvent.IsControlDown())
	{
		const FAshfallCell* From = Cells.FindByPredicate([this](const FAshfallCell& C) { return C.Id == FocusId; });
		if (!From)
		{
			for (const FAshfallCell& C : Cells)
			{
				if (C.bFocusable && C.bEnabled)
				{
					SetFocusId(C.Id);
					return FReply::Handled();
				}
			}
			return FReply::Unhandled();
		}
		// The nearest cell in that direction (content positions, so scrolled rows count), weighting sideways drift.
		const FVector2f Here = From->Rect.GetCenter() + (From->bScrolls ? ScrollRect.Min : FVector2f::ZeroVector);
		float Best = TNumericLimits<float>::Max();
		FString BestId;
		for (const FAshfallCell& C : Cells)
		{
			if (&C == From || !C.bFocusable || !C.bEnabled)
			{
				continue;
			}
			const FVector2f There = C.Rect.GetCenter() + (C.bScrolls ? ScrollRect.Min : FVector2f::ZeroVector);
			const FVector2f D = There - Here;
			const float Along = FVector2f::DotProduct(D, Dir);
			if (Along <= 2.f)
			{
				continue;
			}
			const float Across = FMath::Abs(Dir.X != 0.f ? D.Y : D.X);
			const float Score = Along + Across * 3.f;
			if (Score < Best)
			{
				Best = Score;
				BestId = C.Id;
			}
		}
		if (!BestId.IsEmpty())
		{
			SetFocusId(BestId);
			return FReply::Handled();
		}
		return FReply::Unhandled();
	}
	if ((Key == EKeys::Enter || Key == EKeys::SpaceBar) && !FocusId.IsEmpty() && !InKeyEvent.IsRepeat())
	{
		if (OnSelect)
		{
			TFunction<void(const FString&)> Fn = OnSelect;
			Fn(FocusId);
		}
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAshfallAnchorCells::OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent)
{
	bHasFocus = true;
	if (FocusId.IsEmpty() || !Cells.ContainsByPredicate([this](const FAshfallCell& C) { return C.Id == FocusId; }))
	{
		const FString Want = !Selected.IsEmpty() ? Selected : FString();
		FString First;
		for (const FAshfallCell& C : Cells)
		{
			if (C.bFocusable && C.bEnabled)
			{
				if (First.IsEmpty()) First = C.Id;
				if (C.Id == Want) { First = C.Id; break; }
			}
		}
		SetFocusId(First);
	}
	return FReply::Handled();
}

void SAshfallAnchorCells::OnFocusLost(const FFocusEvent& InFocusEvent)
{
	bHasFocus = false;
}

// ---------------------------------------------------------------- UMG wrapper

TSharedRef<SWidget> UAshfallAnchorCells::RebuildWidget()
{
	MyCells = SNew(SAshfallAnchorCells);
	MyCells->Desired = Size;
	return MyCells.ToSharedRef();
}

void UAshfallAnchorCells::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	MyCells.Reset();
}

SAshfallAnchorCells& UAshfallAnchorCells::Get()
{
	if (!MyCells.IsValid())
	{
		TakeWidget();
	}
	return *MyCells;
}

void UAshfallAnchorCells::Focus(APlayerController* PC)
{
	if (MyCells.IsValid() && FSlateApplication::IsInitialized())
	{
		const int32 User = PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetControllerId() : 0;
		FSlateApplication::Get().SetUserFocus(User, MyCells, EFocusCause::SetDirectly);
	}
}

void UAshfallAnchorCells::AppendQa(UWidget* Owner, const FString& Prefix, TArray<TSharedPtr<FJsonValue>>& Out) const
{
	if (!MyCells.IsValid())
	{
		return;
	}
	const FGeometry& Geo = GetCachedGeometry();
	bool bShown = IsVisible() && Geo.GetLocalSize().X > 0.f;
	for (const UWidget* Walk = this; bShown && Walk; Walk = Walk->GetParent())
	{
		bShown = Walk->GetVisibility() != ESlateVisibility::Collapsed && Walk->GetVisibility() != ESlateVisibility::Hidden && Walk->GetRenderOpacity() > 0.01f;
	}
	for (const FAshfallCell& C : MyCells->Cells)
	{
		FBox2f R;
		const bool bInView = MyCells->DrawnRect(C.Id, R);
		const FVector2D AbsMin = Geo.LocalToAbsolute(FVector2D(R.Min.X, R.Min.Y));
		const FVector2D AbsMax = Geo.LocalToAbsolute(FVector2D(R.Max.X, R.Max.Y));
		FVector2D Pixel, ViewportPos;
		USlateBlueprintLibrary::AbsoluteToViewport(Owner ? Owner : const_cast<UAshfallAnchorCells*>(this), AbsMin, Pixel, ViewportPos);
		TSharedRef<FJsonObject> E = MakeShared<FJsonObject>();
		E->SetStringField(TEXT("name"), Prefix + C.Id);
		E->SetStringField(TEXT("kind"), TEXT("AnchorCell"));
		E->SetBoolField(TEXT("visible"), bShown && bInView);
		E->SetBoolField(TEXT("enabled"), C.bEnabled);
		E->SetBoolField(TEXT("focused"), MyCells->HasKeyboardFocus() && MyCells->GetFocusedCell() == C.Id);
		E->SetBoolField(TEXT("selected"), MyCells->Selected == C.Id);
		E->SetArrayField(TEXT("bounds"), { MakeShared<FJsonValueNumber>(Pixel.X), MakeShared<FJsonValueNumber>(Pixel.Y),
			MakeShared<FJsonValueNumber>(AbsMax.X - AbsMin.X), MakeShared<FJsonValueNumber>(AbsMax.Y - AbsMin.Y) });
		Out.Add(MakeShared<FJsonValueObject>(E));
	}
}
