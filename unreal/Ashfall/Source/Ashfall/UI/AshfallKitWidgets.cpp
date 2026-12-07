#include "UI/AshfallKitWidgets.h"

#include "Components/PanelSlot.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallTokens.h"
#include "Widgets/Layout/SBox.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallKitWidgets)

// ---------------------------------------------------------------- paint

int32 SAshfallPaint::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	if (PaintFn)
	{
		AshfallDraw::FCtx Ctx(OutDrawElements, LayerId, AllottedGeometry, InWidgetStyle.GetColorAndOpacityTint().A);
		PaintFn(Ctx, FVector2f(AllottedGeometry.GetLocalSize()));
		// A painter may raise the layer (fills first, lettering above them): what follows starts above its last layer.
		return FMath::Max(LayerId + 4, Ctx.Layer + 1);
	}
	return LayerId;
}

void UAshfallPaint::SetPaint(FAshfallPaintFn InFn)
{
	PaintFn = MoveTemp(InFn);
	if (MyPaint.IsValid())
	{
		MyPaint->SetPaint(PaintFn);
	}
}

void UAshfallPaint::SetSize(FVector2D InSize)
{
	Size = InSize;
	if (MyPaint.IsValid())
	{
		MyPaint->SetDesiredSize(Size);
	}
}

TSharedRef<SWidget> UAshfallPaint::RebuildWidget()
{
	MyPaint = SNew(SAshfallPaint).Size(Size);
	MyPaint->SetPaint(PaintFn);
	return MyPaint.ToSharedRef();
}

void UAshfallPaint::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	MyPaint.Reset();
}

// ---------------------------------------------------------------- button

void SAshfallButton::Construct(const FArguments& InArgs)
{
	ChildSlot[SAssignNew(Box, SBox)[InArgs._Content.Widget]];
	SetCanTick(true);
}

void SAshfallButton::SetPadding(const FMargin& InPadding)
{
	Padding = InPadding;
	ChildSlot.Padding(InPadding);
}

void SAshfallButton::SetContent(TSharedRef<SWidget> InContent)
{
	if (Box.IsValid())
	{
		Box->SetContent(InContent);
	}
}

FVector2D SAshfallButton::ComputeDesiredSize(float LayoutScale) const
{
	const FVector2D Inner = SCompoundWidget::ComputeDesiredSize(LayoutScale);
	return FVector2D(FMath::Max(MinSize.X, Inner.X), FMath::Max(MinSize.Y, Inner.Y));
}

int32 SAshfallButton::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	FAshfallButtonState Draw = State;
	Draw.bEnabled = IsEnabled() && bParentEnabled;
	const float Disabled = Draw.bEnabled ? 1.f : AshfallTokens::Alpha::Disabled;
	if (Look)
	{
		AshfallDraw::FCtx Ctx(OutDrawElements, LayerId, AllottedGeometry, InWidgetStyle.GetColorAndOpacityTint().A * Disabled);
		Look(Ctx, FVector2f(AllottedGeometry.GetLocalSize()), Draw);
	}
	FWidgetStyle Style = InWidgetStyle;
	Style.BlendColorAndOpacityTint(FLinearColor(1.f, 1.f, 1.f, Disabled * (State.bPressed ? 0.8f : 1.f)));
	return SCompoundWidget::OnPaint(Args, AllottedGeometry, MyCullingRect, OutDrawElements, LayerId + 6, Style, Draw.bEnabled);
}

void SAshfallButton::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	const bool bReduced = FAshfallSettings::Get().bReducedMotion;
	auto Step = [&](float& V, bool bOn, float Seconds)
	{
		if (bReduced || Seconds <= 0.f) { V = bOn ? 1.f : 0.f; return; }
		V = FMath::FInterpConstantTo(V, bOn ? 1.f : 0.f, InDeltaTime, 1.f / Seconds);
	};
	Step(State.FocusAlpha, State.bFocused, AshfallTokens::Motion::Select.Seconds);
	Step(State.HoverAlpha, State.bHovered, AshfallTokens::Motion::Hover.Seconds);
	if (State.bPressed && PressedUntil > 0.0 && InCurrentTime > PressedUntil && !HasMouseCapture())
	{
		State.bPressed = false;
		PressedUntil = 0.0;
	}
}

void SAshfallButton::Activate()
{
	if (!IsEnabled())
	{
		return;
	}
	if (OnClicked)
	{
		// Copy: the callback may rebuild the screen and destroy this button.
		TFunction<void()> Fn = OnClicked;
		Fn();
	}
}

FReply SAshfallButton::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || !IsEnabled())
	{
		return FReply::Handled();
	}
	State.bPressed = true;
	State.Pointer = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	if (OnDrag && DragRange.Y > DragRange.X)
	{
		OnDrag(FMath::Clamp((State.Pointer.X - DragRange.X) / (DragRange.Y - DragRange.X), 0.f, 1.f));
	}
	return FReply::Handled().CaptureMouse(SharedThis(this));
}

FReply SAshfallButton::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	const bool bWasPressed = State.bPressed;
	State.bPressed = false;
	FReply Reply = FReply::Handled();
	if (HasMouseCapture())
	{
		Reply.ReleaseMouseCapture();
	}
	if (bWasPressed && MyGeometry.IsUnderLocation(MouseEvent.GetScreenSpacePosition()))
	{
		Activate();
	}
	return Reply;
}

FReply SAshfallButton::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	State.Pointer = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition()));
	if (HasMouseCapture() && State.bPressed && OnDrag && DragRange.Y > DragRange.X)
	{
		OnDrag(FMath::Clamp((State.Pointer.X - DragRange.X) / (DragRange.Y - DragRange.X), 0.f, 1.f));
		return FReply::Handled();
	}
	if (bHoverMovesFocus && IsEnabled() && !HasKeyboardFocus() && !MouseEvent.GetCursorDelta().IsNearlyZero())
	{
		return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
	}
	return FReply::Unhandled();
}

void SAshfallButton::OnMouseEnter(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	SCompoundWidget::OnMouseEnter(MyGeometry, MouseEvent);
	State.bHovered = true;
}

void SAshfallButton::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SCompoundWidget::OnMouseLeave(MouseEvent);
	State.bHovered = false;
	if (!HasMouseCapture())
	{
		State.bPressed = false;
	}
}

FReply SAshfallButton::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (OnAdjust && (Key == EKeys::Left || Key == EKeys::Right
		|| Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_DPad_Right
		|| Key == EKeys::Gamepad_LeftStick_Left || Key == EKeys::Gamepad_LeftStick_Right))
	{
		const int32 Dir = (Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftStick_Left) ? -1 : 1;
		if (OnAdjust(Dir))
		{
			return FReply::Handled();
		}
	}
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Virtual_Accept || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		if (!InKeyEvent.IsRepeat())
		{
			State.bPressed = true;
			PressedUntil = FSlateApplication::Get().GetCurrentTime() + AshfallTokens::Motion::Press.Seconds;
			if (OnKeyActivate)
			{
				if (IsEnabled())
				{
					TFunction<void()> Fn = OnKeyActivate;
					Fn();
				}
			}
			else
			{
				Activate();
			}
		}
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAshfallButton::OnKeyUp(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	return FReply::Unhandled();
}

FReply SAshfallButton::OnFocusReceived(const FGeometry& MyGeometry, const FFocusEvent& InFocusEvent)
{
	State.bFocused = true;
	if (OnFocused)
	{
		OnFocused();
	}
	return FReply::Handled();
}

void SAshfallButton::OnFocusLost(const FFocusEvent& InFocusEvent)
{
	State.bFocused = false;
}

FCursorReply SAshfallButton::OnCursorQuery(const FGeometry& MyGeometry, const FPointerEvent& CursorEvent) const
{
	return FCursorReply::Cursor(EMouseCursor::Default);
}

bool UAshfallButton::HasFocus() const
{
	return MyButton.IsValid() && MyButton->HasKeyboardFocus();
}

void UAshfallButton::Focus(APlayerController* Owner)
{
	if (Owner)
	{
		SetUserFocus(Owner);
	}
	else
	{
		SetKeyboardFocus();
	}
}

void UAshfallButton::SetLook(FAshfallButtonLookFn InLook)
{
	Look = MoveTemp(InLook);
	if (MyButton.IsValid())
	{
		MyButton->Look = Look;
		MyButton->Invalidate(EInvalidateWidgetReason::Paint);
	}
}

TSharedRef<SWidget> UAshfallButton::RebuildWidget()
{
	MyButton = SNew(SAshfallButton);
	MyButton->Look = Look;
	MyButton->OnClicked = OnClicked;
	MyButton->OnKeyActivate = OnKeyActivate;
	MyButton->OnAdjust = OnAdjust;
	MyButton->OnDrag = OnDrag;
	MyButton->DragRange = DragRange;
	MyButton->OnFocused = OnFocused;
	MyButton->bHoverMovesFocus = bHoverMovesFocus;
	MyButton->SetPadding(Padding);
	MyButton->MinSize = MinSize;
	if (GetChildrenCount() > 0 && GetContentSlot() && GetContentSlot()->Content)
	{
		MyButton->SetContent(GetContentSlot()->Content->TakeWidget());
	}
	return MyButton.ToSharedRef();
}

void UAshfallButton::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
	MyButton.Reset();
}

void UAshfallButton::OnSlotAdded(UPanelSlot* InSlot)
{
	if (MyButton.IsValid() && InSlot->Content)
	{
		MyButton->SetContent(InSlot->Content->TakeWidget());
	}
}

void UAshfallButton::OnSlotRemoved(UPanelSlot* InSlot)
{
	if (MyButton.IsValid())
	{
		MyButton->SetContent(SNullWidget::NullWidget);
	}
}
