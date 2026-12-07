#include "UI/AshfallWidgetBase.h"

#include "Blueprint/SlateBlueprintLibrary.h"
#include "Blueprint/WidgetTree.h"
#include "CommonInputSubsystem.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/OverlaySlot.h"
#include "Components/TextBlock.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/LocalPlayer.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/AshfallSessionSubsystem.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "UI/AshfallInterfaceAudio.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallWidgetBase)

using namespace AshfallStyle;

TOptional<bool> UAshfallWidgetBase::TestGamepadOverride;
TOptional<bool> UAshfallWidgetBase::TestPlayStationOverride;
TOptional<bool> UAshfallWidgetBase::TestDualSenseOverride;

namespace AshfallUiInput
{
	class FInputDeviceTracker : public IInputProcessor
	{
	public:
		bool bGamepad = UAshfallWidgetBase::IsGamepadConnected();
		double LastGamepadTime = 0.0;
		virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
		virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override
		{
			if (E.GetKey().IsGamepadKey())
			{
				bGamepad = true;
				LastGamepadTime = FPlatformTime::Seconds();
			}
			else if (!E.GetKey().IsMouseButton())
			{
				bGamepad = false;
			}
			return false;
		}
		virtual bool HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& E) override
		{
			if (E.GetKey().IsGamepadKey() && FMath::Abs(E.GetAnalogValue()) > 0.25f)
			{
				bGamepad = true;
				LastGamepadTime = FPlatformTime::Seconds();
			}
			return false;
		}
		virtual bool HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& E) override
		{
			if (FPlatformTime::Seconds() - LastGamepadTime > 2.0 && E.GetCursorDelta().SizeSquared() > 144.0)
			{
				bGamepad = false;
			}
			return false;
		}
		virtual bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent&) override
		{
			bGamepad = false;
			return false;
		}
		virtual const TCHAR* GetDebugName() const override { return TEXT("AshfallInputDeviceTracker"); }
	};

	FInputDeviceTracker& Tracker()
	{
		static TSharedPtr<FInputDeviceTracker> Instance;
		if (!Instance.IsValid())
		{
			Instance = MakeShared<FInputDeviceTracker>();
			if (FSlateApplication::IsInitialized())
			{
				FSlateApplication::Get().RegisterInputPreProcessor(Instance);
			}
		}
		return *Instance;
	}
}

void UAshfallWidgetBase::EnsureGamepadTracker()
{
	(void)AshfallUiInput::Tracker();
}

bool UAshfallWidgetBase::IsGamepadConnected()
{
	if (TestGamepadOverride.IsSet())
	{
		return false;
	}
#if PLATFORM_LINUX
	static double LastCheckTime = -10.0;
	static bool bCachedConnected = false;
	const double Now = FPlatformTime::Seconds();
	if (Now - LastCheckTime >= 2.0)
	{
		LastCheckTime = Now;
		bCachedConnected = false;
		FString Devices;
		if (FFileHelper::LoadFileToString(Devices, TEXT("/proc/bus/input/devices")))
		{
			if (Devices.Contains(TEXT("Vendor=054c"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("DualSense"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("DualShock"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("PS5"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("Vendor=045e"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("Xbox"), ESearchCase::IgnoreCase))
			{
				bCachedConnected = true;
			}
			else
			{
				TArray<FString> Blocks;
				Devices.ParseIntoArray(Blocks, TEXT("\n\n"));
				for (const FString& Block : Blocks)
				{
					if (Block.Contains(TEXT("uhid"), ESearchCase::IgnoreCase)
						&& Block.Contains(TEXT("js"), ESearchCase::IgnoreCase)
						&& Block.Contains(TEXT("EV=20000b"), ESearchCase::IgnoreCase))
					{
						bCachedConnected = true;
						break;
					}
				}
			}
		}
	}
	return bCachedConnected;
#else
	return false;
#endif
}

bool UAshfallWidgetBase::IsGamepadActive(const UObject* WorldContext)
{
	if (TestGamepadOverride.IsSet())
	{
		return *TestGamepadOverride;
	}
	const bool bTracked = AshfallUiInput::Tracker().bGamepad;
	const UWorld* World = GEngine && WorldContext ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr)
	{
		if (ULocalPlayer* LP = PC->GetLocalPlayer())
		{
			if (UCommonInputSubsystem* CIS = UCommonInputSubsystem::Get(LP))
			{
				const ECommonInputType Want = bTracked ? ECommonInputType::Gamepad : ECommonInputType::MouseAndKeyboard;
				if (CIS->GetCurrentInputType() != Want)
				{
					CIS->SetCurrentInputType(Want);
				}
				return CIS->GetCurrentInputType() == ECommonInputType::Gamepad;
			}
		}
	}
	return bTracked;
}

bool UAshfallWidgetBase::IsPlayStationGamepad()
{
	if (TestPlayStationOverride.IsSet())
	{
		return *TestPlayStationOverride;
	}
	if (TestGamepadOverride.IsSet())
	{
		return false;
	}
#if PLATFORM_LINUX
	static double LastCheckTime = -10.0;
	static bool bCachedPlayStation = false;
	const double Now = FPlatformTime::Seconds();
	if (Now - LastCheckTime >= 2.0)
	{
		LastCheckTime = Now;
		FString Devices;
		if (FFileHelper::LoadFileToString(Devices, TEXT("/proc/bus/input/devices")))
		{
			bCachedPlayStation = Devices.Contains(TEXT("Vendor=054c"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("DualSense"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("DualShock"), ESearchCase::IgnoreCase)
				|| Devices.Contains(TEXT("PS5"), ESearchCase::IgnoreCase);
		}
		else
		{
			bCachedPlayStation = false;
		}
	}
	return bCachedPlayStation;
#else
	return false;
#endif
}

bool UAshfallWidgetBase::IsDualSenseConnected()
{
	if (TestDualSenseOverride.IsSet())
	{
		return *TestDualSenseOverride;
	}
	if (TestGamepadOverride.IsSet())
	{
		return false;
	}
#if PLATFORM_LINUX
	static double LastCheckTime = -10.0;
	static bool bCachedDualSense = false;
	const double Now = FPlatformTime::Seconds();
	if (Now - LastCheckTime >= 2.0)
	{
		LastCheckTime = Now;
		bCachedDualSense = false;
		FString Devices;
		if (FFileHelper::LoadFileToString(Devices, TEXT("/proc/bus/input/devices")))
		{
			TArray<FString> Blocks;
			Devices.ParseIntoArray(Blocks, TEXT("\n\n"));
			for (const FString& Block : Blocks)
			{
				if (Block.Contains(TEXT("DualSense"), ESearchCase::IgnoreCase)
					|| (Block.Contains(TEXT("Vendor=054c"), ESearchCase::IgnoreCase)
						&& (Block.Contains(TEXT("Product=0ce6"), ESearchCase::IgnoreCase)
							|| Block.Contains(TEXT("Product=0df2"), ESearchCase::IgnoreCase)
							|| Block.Contains(TEXT("PS5"), ESearchCase::IgnoreCase)
							|| Block.Contains(TEXT("Wireless Controller"), ESearchCase::IgnoreCase))))
				{
					bCachedDualSense = true;
					break;
				}
			}
		}
	}
	return bCachedDualSense;
#else
	return false;
#endif
}

FString UAshfallWidgetBase::DisplayKeyCap(const FString& KbmCap, bool bGamepad)
{
	if (!bGamepad || KbmCap.IsEmpty())
	{
		return KbmCap;
	}
	if (IsPlayStationGamepad())
	{
		if (KbmCap == TEXT("Enter") || KbmCap == TEXT("Space") || KbmCap == TEXT("mouse-left")) { return TEXT("×"); }
		if (KbmCap == TEXT("Esc") || KbmCap == TEXT("Escape")) { return TEXT("○"); }
		if (KbmCap == TEXT("Backspace")) { return TEXT("Hold ○"); }
		if (KbmCap == TEXT("R") || KbmCap == TEXT("K") || KbmCap == TEXT("F") || KbmCap == TEXT("E")) { return TEXT("□"); }
		if (KbmCap == TEXT("Tab")) { return TEXT("Create"); }
		if (KbmCap == TEXT("J") || KbmCap == TEXT("L") || KbmCap == TEXT("I") || KbmCap == TEXT("O")) { return TEXT("△"); }
		if (KbmCap == TEXT("Q") || KbmCap == TEXT("[") || KbmCap == TEXT("Ctrl ←")) { return TEXT("L1"); }
		if (KbmCap == TEXT("]") || KbmCap == TEXT("Ctrl →")) { return TEXT("R1"); }
		if (KbmCap == TEXT("Alt") || KbmCap == TEXT("Left Alt") || KbmCap == TEXT("Shift")) { return TEXT("L2"); }
		if (KbmCap == TEXT("F12") || KbmCap == TEXT("Ctrl")) { return TEXT("R2"); }
		if (KbmCap == TEXT("↑ ↓") || KbmCap == TEXT("← →") || KbmCap == TEXT("↑") || KbmCap == TEXT("↓") || KbmCap == TEXT("←") || KbmCap == TEXT("→")) { return TEXT("D-Pad"); }
		if (KbmCap == TEXT("A E")) { return TEXT("L"); }
		if (KbmCap == TEXT("V")) { return TEXT("R3"); }
		if (KbmCap == TEXT("G")) { return TEXT("D-Right"); }
		if (KbmCap == TEXT("H")) { return TEXT("△"); }
		return KbmCap;
	}
	if (KbmCap == TEXT("Enter") || KbmCap == TEXT("Space") || KbmCap == TEXT("mouse-left")) { return TEXT("A"); }
	if (KbmCap == TEXT("Esc") || KbmCap == TEXT("Escape")) { return TEXT("B"); }
	if (KbmCap == TEXT("Backspace")) { return TEXT("Hold B"); }
	if (KbmCap == TEXT("R") || KbmCap == TEXT("K") || KbmCap == TEXT("F") || KbmCap == TEXT("E")) { return TEXT("X"); }
	if (KbmCap == TEXT("Tab") || KbmCap == TEXT("J") || KbmCap == TEXT("L") || KbmCap == TEXT("I") || KbmCap == TEXT("O")) { return TEXT("Y"); }
	if (KbmCap == TEXT("Q") || KbmCap == TEXT("[") || KbmCap == TEXT("Ctrl ←")) { return TEXT("LB"); }
	if (KbmCap == TEXT("]") || KbmCap == TEXT("Ctrl →")) { return TEXT("RB"); }
	if (KbmCap == TEXT("Alt") || KbmCap == TEXT("Left Alt") || KbmCap == TEXT("Shift")) { return TEXT("LT"); }
	if (KbmCap == TEXT("F12") || KbmCap == TEXT("Ctrl")) { return TEXT("RT"); }
	if (KbmCap == TEXT("↑ ↓") || KbmCap == TEXT("← →") || KbmCap == TEXT("↑") || KbmCap == TEXT("↓") || KbmCap == TEXT("←") || KbmCap == TEXT("→")) { return TEXT("D-Pad"); }
	if (KbmCap == TEXT("A E")) { return TEXT("LS"); }
	if (KbmCap == TEXT("V")) { return TEXT("RS"); }
	if (KbmCap == TEXT("G")) { return TEXT("LS Click"); }
	if (KbmCap == TEXT("H")) { return TEXT("View"); }
	return KbmCap;
}

UAshfallSessionSubsystem* UAshfallWidgetBase::GetSession() const
{
	return UAshfallSessionSubsystem::Get(GetOwningPlayer() ? static_cast<const UObject*>(GetOwningPlayer()) : static_cast<const UObject*>(this));
}

void UAshfallWidgetBase::Cue(EAshfallCue InCue) const
{
	AshfallInterfaceAudio::Play(this, InCue);
}

UTextBlock* UAshfallWidgetBase::MakeText(const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color, bool bWrap)
{
	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Block->SetText(FText::FromString(Text));
	Block->SetFont(Font);
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetAutoWrapText(bWrap);
	return Block;
}

UTextBlock* UAshfallWidgetBase::MakeLabel(const FString& Text, const AshfallTokens::Type::FStep& Step, const FLinearColor& Color, bool bHalo)
{
	return MakeText(Step.bUpper ? Text.ToUpper() : Text, Font(Step, bHalo), Color);
}

UAshfallPaint* UAshfallWidgetBase::MakePaint(FVector2D Size, FAshfallPaintFn Fn)
{
	UAshfallPaint* Paint = WidgetTree->ConstructWidget<UAshfallPaint>(UAshfallPaint::StaticClass());
	Paint->SetSize(Size);
	Paint->SetPaint(MoveTemp(Fn));
	Paint->SetVisibility(ESlateVisibility::HitTestInvisible);
	return Paint;
}

UAshfallPaint* UAshfallWidgetBase::MakeIcon(const FString& Icon, float Size, const FLinearColor& Color, bool bHalo)
{
	return MakePaint(FVector2D(Size, Size), [Icon, Color, bHalo](AshfallDraw::FCtx& C, FVector2f S)
	{
		AshfallDraw::Icon(C, Icon, FVector2f::ZeroVector, S, Color, bHalo);
	});
}

float UAshfallWidgetBase::HintsWidth(const TArray<TPair<FString, FString>>& Hints, float GlyphPx, float WordPx, float CapHeight)
{
	const FSlateFontInfo Word = AshfallFonts::Make(EFace::TextRegular, WordPx);
	const bool bGamepad = IsGamepadActive();
	float X = 0.f;
	for (int32 I = 0; I < Hints.Num(); ++I)
	{
		if (I > 0) { X += 24.f; }
		const FString Translated = DisplayKeyCap(Hints[I].Key, bGamepad);
		TArray<FString> Caps;
		if (bGamepad && Translated != Hints[I].Key) { Caps.Add(Translated); }
		else { Translated.ParseIntoArray(Caps, TEXT(" ")); }
		for (const FString& Cap : Caps) { X += AshfallDraw::KeyCapWidth(Cap, CapHeight, GlyphPx) + 4.f; }
		X += 4.f + AshfallDraw::Measure(Hints[I].Value, Word).X;
	}
	return X;
}

void UAshfallWidgetBase::PaintHints(AshfallDraw::FCtx& C, FVector2f Pos, const TArray<TPair<FString, FString>>& Hints, bool bOverScene, float GlyphPx, float WordPx, float CapHeight)
{
	const FSlateFontInfo Word = AshfallFonts::Make(EFace::TextRegular, WordPx, 0.f, HaloPx, HaloOutline());
	const bool bGamepad = IsGamepadActive();
	float X = Pos.X;
	for (int32 I = 0; I < Hints.Num(); ++I)
	{
		if (I > 0) { X += 24.f; }
		const FString Translated = DisplayKeyCap(Hints[I].Key, bGamepad);
		TArray<FString> Caps;
		if (bGamepad && Translated != Hints[I].Key) { Caps.Add(Translated); }
		else { Translated.ParseIntoArray(Caps, TEXT(" ")); }
		for (const FString& Cap : Caps)
		{
			X += AshfallDraw::KeyCap(C, Cap, FVector2f(X, Pos.Y), CapHeight, WhiteDim(), White(), GlyphPx) + 4.f;
		}
		X += 4.f;
		const FVector2f TS = AshfallDraw::Measure(Hints[I].Value, Word);
		AshfallDraw::Text(C, Hints[I].Value, Word, FVector2f(X, Pos.Y + (CapHeight - TS.Y) * 0.5f), bOverScene ? White() : WhiteDim());
		X += TS.X;
	}
}

UAshfallPaint* UAshfallWidgetBase::MakeHints(const TArray<TPair<FString, FString>>& Hints, bool bOverScene, float GlyphPx, float WordPx, float CapHeight)
{
	const float W = HintsWidth(Hints, Larger(GlyphPx), Larger(WordPx), Larger(CapHeight)) + 24.f;
	const float H = Larger(CapHeight);
	return MakePaint(FVector2D(W, H), [Hints, bOverScene, GlyphPx, WordPx, CapHeight](AshfallDraw::FCtx& C, FVector2f)
	{
		PaintHints(C, FVector2f::ZeroVector, Hints, bOverScene, Larger(GlyphPx), Larger(WordPx), Larger(CapHeight));
	});
}

FAshfallButtonLookFn UAshfallWidgetBase::LookFor(EAshfallLook Look, const FString& Label, const FSlateFontInfo& InFont, const FString& Icon, const FString& KeyCapText, TFunction<bool()> IsSelected)
{
	return [Look, Label, InFont, Icon, KeyCapText, IsSelected](AshfallDraw::FCtx& C, FVector2f S, const FAshfallButtonState& St)
	{
		const bool bSel = IsSelected ? IsSelected() : false;
		const float F = St.FocusAlpha;
		const FVector2f TS = AshfallDraw::Measure(Label, InFont);
		switch (Look)
		{
		case EAshfallLook::SystemCommand:
		{
			// Lettering grey 0.7 -> white 1.0; the bar 3 x 20 sits 24 left of the lettering, top 12 (menu: label 29 high).
			const FLinearColor Col = FMath::Lerp(WithAlpha(Grey(), 0.7f), White(), F);
			const float BarH = FMath::RoundToFloat(0.655f * InFont.Size / 0.75f) + 4.f;
			AshfallDraw::Rect(C, FVector2f(-24.f, (S.Y - BarH) * 0.5f), FVector2f(3.f, BarH), WithAlpha(CyanBright(), F));
			AshfallDraw::Text(C, Label, InFont, FVector2f(0.f, (S.Y - TS.Y) * 0.5f), Col);
			break;
		}
		case EAshfallLook::SystemButton:
		{
			const bool bPrimary = IsSelected && bSel;
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(6.f, 0.f, 6.f, 0.f), bPrimary ? BgRaised() : FLinearColor::Transparent,
				bPrimary ? Cyan() : CyanDim(), LineRegular);
			AshfallDraw::Rect(C, FVector2f(5.f, (S.Y - 14.f) * 0.5f), FVector2f(3.f, 14.f), WithAlpha(CyanBright(), F));
			float X = (S.X - TS.X) * 0.5f;
			if (!St.bEnabled)
			{
				AshfallDraw::Icon(C, TEXT("lock"), FVector2f(X - 22.f, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), WhiteDim());
				X += 9.f;
			}
			AshfallDraw::Text(C, Label, InFont, FVector2f(X, (S.Y - TS.Y) * 0.5f), FMath::Lerp(bPrimary ? White() : WhiteDim(), White(), F));
			break;
		}
		case EAshfallLook::SystemTab:
		{
			const FLinearColor Col = (bSel || F > 0.5f) ? White() : Grey();
			AshfallDraw::Rect(C, FVector2f(2.f, (S.Y - 16.f) * 0.5f), FVector2f(3.f, 16.f), WithAlpha(CyanBright(), F));
			AshfallDraw::Text(C, Label, InFont, FVector2f((S.X - TS.X) * 0.5f, (S.Y - TS.Y) * 0.5f), Col);
			if (bSel)
			{
				AshfallDraw::Rect(C, FVector2f(0.f, S.Y + 15.f), FVector2f(S.X, 2.f), Cyan());
			}
			break;
		}
		case EAshfallLook::StationRow:
		{
			if (F > 0.f || St.HoverAlpha > 0.f)
			{
				const float A = FMath::Max(F, St.HoverAlpha * 0.45f);
				AshfallDraw::HGradient(C, FVector2f::ZeroVector, S, { { 0.f, WithAlpha(BackingRaised(), 0.82f * A) }, { 0.62f, WithAlpha(BackingRaised(), 0.6f * A) }, { 1.f, WithAlpha(BackingRaised(), 0.f) } });
			}
			if (F > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f(9.f - 1.25f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
				AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 8.f, 1.f, WithAlpha(Cyan(), F), true);
			}
			else
			{
				AshfallDraw::Diamond(C, FVector2f(11.5f, S.Y * 0.5f), 9.f, St.bHovered ? Cyan() : CyanDim(), false, 1.2f, true);
			}
			const FLinearColor Col = St.bPressed ? Cyan() : (F > 0.5f || St.bHovered ? White() : WhiteDim());
			AshfallDraw::Text(C, Label, InFont, FVector2f(28.f, (S.Y - TS.Y) * 0.5f), Col);
			break;
		}
		case EAshfallLook::StationButton:
		{
			AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(6.f, 0.f, 6.f, 0.f), WithAlpha(FLinearColor(FColor(0x1E, 0x55, 0x5A)), 0.75f),
				St.bEnabled ? Cyan() : CyanDim(), LineRegular);
			if (F > 0.01f)
			{
				AshfallDraw::Brackets(C, FVector2f(-4.f, -4.f), S + FVector2f(8.f, 8.f), 12.f, 1.5f, WithAlpha(CyanBright(), F), true);
				AshfallDraw::Rect(C, FVector2f(6.f, (S.Y - 20.f) * 0.5f), FVector2f(LineFocus, 20.f), WithAlpha(CyanBright(), F));
			}
			float X = (S.X - TS.X) * 0.5f;
			if (!St.bEnabled)
			{
				AshfallDraw::Icon(C, TEXT("lock"), FVector2f(X - 22.f, (S.Y - 16.f) * 0.5f), FVector2f(16.f, 16.f), WhiteDim());
				X += 9.f;
			}
			AshfallDraw::Text(C, Label, InFont, FVector2f(X, (S.Y - TS.Y) * 0.5f), White());
			break;
		}
		case EAshfallLook::StationChip:
		{
			if (bSel)
			{
				AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), BgRaised(), Cyan(), LineRegular);
			}
			else if (!Icon.IsEmpty() || S.Y < 34.f)
			{
				AshfallDraw::CutFrame(C, FVector2f::ZeroVector, S, FVector4f(4.f, 0.f, 4.f, 0.f), FLinearColor::Transparent, WithAlpha(CyanFaint(), 1.f), LineHairline);
			}
			if (F > 0.01f)
			{
				AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * F));
				AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 6.f, 1.5f, WithAlpha(CyanBright(), F), true);
			}
			float X = (S.X - TS.X) * 0.5f;
			if (!Icon.IsEmpty())
			{
				const float IconSize = 16.f;
				X = (S.X - TS.X - IconSize - 6.f) * 0.5f;
				AshfallDraw::Icon(C, St.bEnabled ? Icon : FString(TEXT("lock")), FVector2f(X, (S.Y - IconSize) * 0.5f), FVector2f(IconSize, IconSize), bSel ? CyanBright() : Cyan());
				X += IconSize + 6.f;
			}
			AshfallDraw::Text(C, Label, InFont, FVector2f(X, (S.Y - TS.Y) * 0.5f), (bSel || F > 0.5f || St.bHovered) ? White() : WhiteDim());
			break;
		}
		case EAshfallLook::Hint:
		case EAshfallLook::SystemRow:
		{
			// "Esc Close": keycap + word; station form (brackets + fill) on focus; System form (bar 3 x 14, 10 left).
			const bool bSystem = Look == EAshfallLook::SystemRow;
			if (!bSystem && (F > 0.01f || St.bHovered))
			{
				AshfallDraw::Rect(C, FVector2f::ZeroVector, S, WithAlpha(BgRaised(), BgRaised().A * FMath::Max(F, St.HoverAlpha * 0.45f)));
				AshfallDraw::Brackets(C, FVector2f::ZeroVector, S, 6.f, 1.5f, WithAlpha(CyanBright(), F), true);
			}
			const float CapH = FMath::Min(S.Y, Larger(18.f));
			const float Glyph = Larger(10.f);
			float X = bSystem ? 0.f : 8.f;
			if (bSystem)
			{
				AshfallDraw::Rect(C, FVector2f(-13.f, (S.Y - 14.f) * 0.5f), FVector2f(3.f, 14.f), WithAlpha(CyanBright(), F));
			}
			const FLinearColor CapOutline = F > 0.5f ? White() : (St.bHovered ? Cyan() : WhiteDim());
			const FString DrawnCap = UAshfallWidgetBase::DisplayKeyCap(KeyCapText, UAshfallWidgetBase::IsGamepadActive());
			X += AshfallDraw::KeyCap(C, DrawnCap, FVector2f(X, (S.Y - CapH) * 0.5f), CapH, CapOutline, White(), Glyph) + 8.f;
			AshfallDraw::Text(C, Label, InFont, FVector2f(X, (S.Y - TS.Y) * 0.5f), (F > 0.5f || St.bHovered) ? White() : WhiteDim());
			break;
		}
		}
	};
}

UAshfallButton* UAshfallWidgetBase::MakeTextButton(const FString& Label, const FSlateFontInfo& InFont, EAshfallLook Look, TFunction<void()> OnClick, FVector2D MinSize, const FString& Icon, const FString& KeyCapText)
{
	UAshfallButton* Button = WidgetTree->ConstructWidget<UAshfallButton>(UAshfallButton::StaticClass());
	const FVector2f TS = AshfallDraw::Measure(Label, InFont);
	FVector2D Size(TS.X, TS.Y);
	switch (Look)
	{
	case EAshfallLook::StationRow: Size.X += 28.f + 16.f; break;
	case EAshfallLook::Hint:
	case EAshfallLook::SystemRow: Size.X += AshfallDraw::KeyCapWidth(KeyCapText, Larger(18.f), Larger(10.f)) + 8.f + (Look == EAshfallLook::Hint ? 16.f : 0.f); Size.Y = FMath::Max(Size.Y, double(Larger(18.f))); break;
	case EAshfallLook::StationChip: Size.X += (Icon.IsEmpty() ? 20.f : 42.f); Size.Y += 10.f; break;
	case EAshfallLook::SystemButton:
	case EAshfallLook::StationButton: Size.X += 28.f; Size.Y += 14.f; break;
	default: break;
	}
	Button->MinSize = FVector2D(FMath::Max(MinSize.X, Size.X), FMath::Max(MinSize.Y, Size.Y));
	Button->Look = LookFor(Look, Label, InFont, Icon, KeyCapText);
	Button->OnClicked = MoveTemp(OnClick);
	Button->bHoverMovesFocus = Look == EAshfallLook::SystemCommand || Look == EAshfallLook::SystemButton || Look == EAshfallLook::SystemTab || Look == EAshfallLook::SystemRow;
	TWeakObjectPtr<UAshfallWidgetBase> WeakThis(this);
	TWeakObjectPtr<UAshfallButton> WeakButton(Button);
	const bool bSystem = Button->bHoverMovesFocus;
	Button->OnFocused = [WeakThis, WeakButton, bSystem]()
	{
		if (UAshfallWidgetBase* Self = WeakThis.Get())
		{
			if (Self->LastFocused.Get() != WeakButton.Get() && Self->LastFocused.IsValid() && bSystem)
			{
				Self->Cue(EAshfallCue::SystemMove);
			}
			Self->RememberFocus(WeakButton.Get());
		}
	};
	return Button;
}

UCanvasPanelSlot* UAshfallWidgetBase::AddToCanvas(UCanvasPanel* Canvas, UWidget* Widget, const FAnchors& Anchors, const FVector2D& Alignment, const FVector2D& Position, bool bAutoSize, const FVector2D& Size)
{
	UCanvasPanelSlot* CanvasSlot = Canvas->AddChildToCanvas(Widget);
	CanvasSlot->SetAnchors(Anchors);
	CanvasSlot->SetAlignment(Alignment);
	CanvasSlot->SetPosition(Position);
	CanvasSlot->SetAutoSize(bAutoSize);
	if (!bAutoSize)
	{
		CanvasSlot->SetSize(Size);
	}
	return CanvasSlot;
}

void UAshfallWidgetBase::KeepFocus(UAshfallButton* Fallback)
{
	if (!IsVisible() || !FSlateApplication::IsInitialized())
	{
		return;
	}
	const TSharedPtr<SWidget> Mine = GetCachedWidget();
	APlayerController* PC = GetOwningPlayer();
	const TSharedPtr<SWidget> Focused = FSlateApplication::Get().GetUserFocusedWidget(PC && PC->GetLocalPlayer() ? PC->GetLocalPlayer()->GetControllerId() : 0);
	bool bInside = false;
	for (TSharedPtr<SWidget> Walk = Focused; Walk.IsValid() && Mine.IsValid(); Walk = Walk->GetParentWidget())
	{
		if (Walk == Mine)
		{
			bInside = true;
			break;
		}
	}
	if (bInside && Focused != Mine)
	{
		return;
	}
	UAshfallButton* Target = LastFocused.IsValid() && LastFocused->IsVisible() && LastFocused->GetIsEnabled() && LastFocused->GetCachedWidget().IsValid() ? LastFocused.Get() : Fallback;
	if (Target && Target->GetCachedWidget().IsValid())
	{
		Target->Focus(PC);
	}
}

void UAshfallWidgetBase::FillOverlayPaints()
{
	if (!WidgetTree)
	{
		return;
	}
	WidgetTree->ForEachWidget([](UWidget* Widget)
	{
		if (Widget && Widget->IsA<UAshfallPaint>())
		{
			if (UOverlaySlot* OverlaySlot = Cast<UOverlaySlot>(Widget->Slot))
			{
				OverlaySlot->SetHorizontalAlignment(HAlign_Fill);
				OverlaySlot->SetVerticalAlignment(VAlign_Fill);
			}
		}
	});
}

FReply UAshfallWidgetBase::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	// A click on the screen's empty parts never sends focus to the game viewport.
	return FReply::Handled();
}

FReply UAshfallWidgetBase::NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	return FReply::Handled();
}

void UAshfallWidgetBase::NameForQa(UWidget* Widget, const FString& Name)
{
	if (Widget)
	{
		QaNames.RemoveAll([&Name](const TPair<FString, TWeakObjectPtr<UWidget>>& Entry) { return Entry.Key == Name; });
		QaNames.Emplace(Name, Widget);
	}
}

void UAshfallWidgetBase::ForgetQaNames(const FString& Prefix)
{
	QaNames.RemoveAll([&Prefix](const TPair<FString, TWeakObjectPtr<UWidget>>& Entry)
	{
		return Entry.Key.StartsWith(Prefix) || !Entry.Value.IsValid();
	});
}

FString UAshfallWidgetBase::FocusedQaName() const
{
	for (const TPair<FString, TWeakObjectPtr<UWidget>>& Entry : QaNames)
	{
		const UWidget* Widget = Entry.Value.Get();
		const TSharedPtr<SWidget> Slate = Widget ? Widget->GetCachedWidget() : nullptr;
		if (Slate.IsValid() && Slate->HasKeyboardFocus())
		{
			return Entry.Key;
		}
	}
	return FString();
}

void UAshfallWidgetBase::AppendQaElements(TArray<TSharedPtr<FJsonValue>>& OutElements) const
{
	// A screen in the viewport, or a screen hosted inside another (the Anchor's apps live in its body).
	const bool bScreenShown = (IsInViewport() || GetParent() != nullptr) && GetVisibility() != ESlateVisibility::Collapsed && GetVisibility() != ESlateVisibility::Hidden;
	for (const TPair<FString, TWeakObjectPtr<UWidget>>& Entry : QaNames)
	{
		const UWidget* Widget = Entry.Value.Get();
		if (!Widget)
		{
			continue;
		}
		const TSharedPtr<SWidget> Slate = Widget->GetCachedWidget();
		const FGeometry& Geometry = Widget->GetCachedGeometry();
		FVector2D Pixel = FVector2D::ZeroVector, ViewportPosition = FVector2D::ZeroVector;
		USlateBlueprintLibrary::AbsoluteToViewport(const_cast<UAshfallWidgetBase*>(this), Geometry.GetAbsolutePosition(), Pixel, ViewportPosition);
		const FVector2D Size = Geometry.GetAbsoluteSize();
		bool bVisible = bScreenShown && Slate.IsValid() && Size.X > 0.0 && Size.Y > 0.0 && GetRenderOpacity() > 0.01f;
		for (const UWidget* Walk = Widget; bVisible && Walk; Walk = Walk->GetParent())
		{
			bVisible = Walk->GetVisibility() != ESlateVisibility::Collapsed && Walk->GetVisibility() != ESlateVisibility::Hidden && Walk->GetRenderOpacity() > 0.01f;
		}

		TSharedRef<FJsonObject> Element = MakeShared<FJsonObject>();
		Element->SetStringField(TEXT("name"), Entry.Key);
		Element->SetStringField(TEXT("kind"), Widget->GetClass()->GetName());
		if (const UTextBlock* Text = Cast<UTextBlock>(Widget))
		{
			Element->SetStringField(TEXT("text"), Text->GetText().ToString());
		}
		Element->SetBoolField(TEXT("visible"), bVisible);
		Element->SetBoolField(TEXT("enabled"), Widget->GetIsEnabled());
		Element->SetBoolField(TEXT("focused"), Slate.IsValid() && Slate->HasKeyboardFocus());
		TArray<TSharedPtr<FJsonValue>> Bounds = {
			MakeShared<FJsonValueNumber>(Pixel.X), MakeShared<FJsonValueNumber>(Pixel.Y),
			MakeShared<FJsonValueNumber>(Size.X), MakeShared<FJsonValueNumber>(Size.Y) };
		Element->SetArrayField(TEXT("bounds"), Bounds);
		OutElements.Add(MakeShared<FJsonValueObject>(Element));
	}
}

void UAshfallWidgetBase::PaintHoloPortrait(AshfallDraw::FCtx& C, FVector2f Size, UTexture2D* Portrait, const FString& Tag, float PhaseSeconds, float VoiceActivity)
{
	if (Size.X <= 4.f || Size.Y <= 4.f)
	{
		return;
	}
	// Outer dark holo backing & chamfered frame on Layer
	AshfallDraw::CutFrame(C, FVector2f::ZeroVector, Size, FVector4f(10.f, 4.f, 10.f, 4.f), BgPanelDeep(), WithAlpha(Cyan(), 0.85f), 1.5f, true);

	// Bump Slate layers explicitly so the portrait and HUD chrome always sort cleanly over CutFrame's FillPoly
	AshfallDraw::FCtx ImgCtx(C.Out, C.Layer + 2, C.Geo, C.Opacity);
	AshfallDraw::FCtx HudCtx(C.Out, C.Layer + 3, C.Geo, C.Opacity);
	AshfallDraw::Brackets(HudCtx, FVector2f(4.f, 4.f), Size - FVector2f(8.f, 8.f), 10.f, 1.5f, WithAlpha(CyanBright(), 0.95f), false);

	// Top status strip
	AshfallDraw::Diamond(HudCtx, FVector2f(14.f, 12.f), 6.f, CyanBright(), true);
	AshfallDraw::Text(HudCtx, Tag, FontPx(EFace::CapsSemiBold, 9.5f, 1.0f), FVector2f(22.f, 6.f), CyanBright());

	// Interior square portrait image
	const float Pad = 8.f;
	const float Top = 22.f;
	const float ImgSize = FMath::Max(16.f, FMath::Min(Size.X - Pad * 2.f, Size.Y - Top - 18.f));
	const FVector2f ImgPos((Size.X - ImgSize) * 0.5f, Top);
	if (Portrait)
	{
		AshfallDraw::Texture(ImgCtx, Portrait, ImgPos, FVector2f(ImgSize, ImgSize), FLinearColor(0.96f, 0.99f, 1.0f, 1.0f));
	}
	else
	{
		AshfallDraw::Rect(ImgCtx, ImgPos, FVector2f(ImgSize, ImgSize), WithAlpha(CyanDim(), 0.25f));
	}
	AshfallDraw::Lines(HudCtx, {
		ImgPos,
		ImgPos + FVector2f(ImgSize, 0.f),
		ImgPos + FVector2f(ImgSize, ImgSize),
		ImgPos + FVector2f(0.f, ImgSize)
	}, WithAlpha(Cyan(), 0.45f), 1.f, true, false);

	// Subtle horizontal holographic scanlines over portrait region
	for (float Y = ImgPos.Y + 3.f; Y < ImgPos.Y + ImgSize - 2.f; Y += 6.f)
	{
		AshfallDraw::Rect(HudCtx, FVector2f(ImgPos.X, Y), FVector2f(ImgSize, 1.f), WithAlpha(Cyan(), 0.045f));
	}

	// Bottom animated carrier / voice waveform bars
	const int32 BarCount = 14;
	const float BarAreaW = ImgSize - 8.f;
	const float Step = BarAreaW / float(BarCount);
	const float BaseY = Size.Y - 12.f;
	const float Active = FMath::Clamp(VoiceActivity, 0.f, 1.f);
	for (int32 I = 0; I < BarCount; ++I)
	{
		const float Wave = 0.5f + 0.5f * FMath::Sin(PhaseSeconds * 9.5f + float(I) * 0.85f);
		const float H = 2.f + (1.5f + 5.5f * Wave) * Active;
		const float X = ImgPos.X + 4.f + float(I) * Step;
		AshfallDraw::Rect(HudCtx, FVector2f(X, BaseY - H), FVector2f(FMath::Max(2.f, Step - 2.f), H),
			WithAlpha(Active > 0.1f ? CyanBright() : Cyan(), 0.35f + 0.55f * Active));
	}
}
