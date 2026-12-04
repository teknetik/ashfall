// Interface style on top of the generated tokens (UI/AshfallTokens.h from design/tokens.json): colours, the type steps
// as real fonts (Sofia Sans Semi Condensed, UI/AshfallFonts), Larger Text, the halo and the backings.
//
// Two type scales, as the Unity game really draws them (checked on R17 frames, 2 Dec 2026):
//   * the kit's steps (caption 10 ... display 23) for the HUD, conversation, counters, Settings, pause and credits;
//   * the start menu's own larger set (UI/StartupMenu.uss :16-23: caption 14, count 16, body 18, title 20, value 22,
//     heading 24, display 34), used only by the start menu and its confirmation.
// Larger Text multiplies either by 1.25 (whole px).
#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "UI/AshfallFonts.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallTokens.h"

namespace AshfallStyle
{
	using AshfallTokens::Type::EFace;
	using AshfallTokens::Type::FStep;

	// ---- Colours
	inline FLinearColor Cyan() { return AshfallTokens::Palette::Cyan(); }
	inline FLinearColor CyanBright() { return AshfallTokens::Palette::CyanBright(); }
	inline FLinearColor CyanDim() { return AshfallTokens::Palette::CyanDim(); }
	inline FLinearColor CyanFaint() { return AshfallTokens::Palette::CyanFaint(); }
	inline FLinearColor White() { return AshfallTokens::Palette::White(); }
	inline FLinearColor WhiteDim() { return AshfallTokens::Palette::WhiteDim(); }
	inline FLinearColor Grey() { return AshfallTokens::Palette::Grey(); }
	inline FLinearColor Mint() { return AshfallTokens::Palette::Mint(); }
	inline FLinearColor Amber() { return AshfallTokens::Palette::Amber(); }
	inline FLinearColor AmberText() { return AshfallTokens::Palette::AmberText(); }
	inline FLinearColor AmberDim() { return AshfallTokens::Palette::AmberDim(); }
	inline FLinearColor Red() { return AshfallTokens::Palette::Red(); }
	inline FLinearColor RedDim() { return AshfallTokens::Palette::RedDim(); }
	inline FLinearColor Backing() { return AshfallTokens::Palette::Backing(); }
	inline FLinearColor BackingRaised() { return AshfallTokens::Palette::BackingRaised(); }
	inline FLinearColor Halo() { return AshfallTokens::Palette::Halo(); }
	inline FLinearColor WithAlpha(const FLinearColor& Color, float Alpha) { return FLinearColor(Color.R, Color.G, Color.B, Alpha); }

	// ---- Backings (board alphas: Slate blends in gamma space as the boards do)
	inline FLinearColor BgPanel() { return WithAlpha(Backing(), AshfallTokens::Alpha::Panel); }
	inline FLinearColor BgPanelDeep() { return WithAlpha(Backing(), AshfallTokens::Alpha::PanelDeep); }
	inline FLinearColor BgCell() { return WithAlpha(Backing(), AshfallTokens::Alpha::Cell); }
	inline FLinearColor BgRaised() { return WithAlpha(BackingRaised(), AshfallTokens::Alpha::Raised); }

	// ---- Type
	inline bool LargerText() { return FAshfallSettings::Get().bLargerText; }
	inline bool ReducedMotion() { return FAshfallSettings::Get().bReducedMotion; }
	inline float Larger(float SizePx) { return LargerText() ? FMath::FloorToFloat(SizePx * AshfallTokens::Type::LargerTextScale + 0.5f) : SizePx; }

	/** Halo for lettering over the scene: a 1 px dark outline (Unity: text-shadow 0 0 3px halo at 0.85). */
	constexpr int32 HaloPx = 1;
	inline FLinearColor HaloOutline() { return WithAlpha(Halo(), 0.7f); }

	inline FSlateFontInfo Font(const FStep& Step, bool bHalo = true)
	{
		return AshfallFonts::Make(Step.Face, Larger(Step.Size), Step.TrackingEm, bHalo ? HaloPx : 0, HaloOutline());
	}
	/** A face at a size (px, before Larger Text) with tracking in px (converted to em). */
	inline FSlateFontInfo FontPx(EFace Face, float SizePx, float TrackingPx = 0.f, bool bHalo = true)
	{
		const float Size = Larger(SizePx);
		return AshfallFonts::Make(Face, Size, SizePx > 0.f ? TrackingPx / SizePx : 0.f, bHalo ? HaloPx : 0, HaloOutline());
	}

	namespace Type
	{
		using namespace AshfallTokens::Type;
	}

	/** Start menu sizes (StartupMenu.uss). */
	namespace MenuType
	{
		constexpr float Caption = 14.f, Count = 16.f, Body = 18.f, Title = 20.f, Value = 22.f, Heading = 24.f, Display = 34.f;
	}

	// ---- Lines and spacing (tokens)
	constexpr float LineHairline = AshfallTokens::Line::Hairline;
	constexpr float LineRegular = AshfallTokens::Line::Regular;
	constexpr float LineFocus = AshfallTokens::Line::Focus;
	constexpr float LinePlate = AshfallTokens::Line::Plate;
	constexpr float AlphaDisabled = AshfallTokens::Alpha::Disabled;

	/** Motion duration with Reduced Motion applied. */
	inline float Seconds(const AshfallTokens::Motion::FDuration& D) { return ReducedMotion() ? D.ReducedSeconds : D.Seconds; }
}
