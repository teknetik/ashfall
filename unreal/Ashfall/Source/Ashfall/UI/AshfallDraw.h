// Drawing helpers for the kit's procedural parts (Unity Scripts/Interface/Design: AshfallDraw, CutFrame, Bracket,
// meters, keycaps) on Slate's element list, plus the procedural falloff textures (Unity OcularTextures). Every length is
// in the widget's local units (reference px); line widths are converted to screen px with the geometry's scale so they
// follow the Interface Scale like everything else.
#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Layout/Geometry.h"
#include "Rendering/DrawElements.h"

class UTexture2D;

namespace AshfallDraw
{
	struct FCtx
	{
		FSlateWindowElementList& Out;
		int32 Layer;
		const FGeometry& Geo;
		float Opacity = 1.f;

		FCtx(FSlateWindowElementList& InOut, int32 InLayer, const FGeometry& InGeo, float InOpacity = 1.f)
			: Out(InOut), Layer(InLayer), Geo(InGeo), Opacity(InOpacity) {}
		FLinearColor Tint(const FLinearColor& C) const { return FLinearColor(C.R, C.G, C.B, C.A * Opacity); }
		float Scale() const { return Geo.Scale; }
	};

	/** Polyline (Slate antialiased lines). bHalo first draws the kit's dark under-stroke (width + 2, halo at 0.6). */
	ASHFALL_API void Lines(FCtx& C, const TArray<FVector2f>& Points, const FLinearColor& Color, float Width, bool bClosed = false, bool bHalo = false);
	ASHFALL_API void Line(FCtx& C, FVector2f A, FVector2f B, const FLinearColor& Color, float Width, bool bHalo = false);
	/** Convex polygon fill (triangle fan, custom vertices on the white brush). */
	ASHFALL_API void FillPoly(FCtx& C, const TArray<FVector2f>& Convex, const FLinearColor& Color);
	ASHFALL_API void Rect(FCtx& C, FVector2f Pos, FVector2f Size, const FLinearColor& Color);
	/** Rectangle with 45-degree corner cuts (top-left, top-right, bottom-right, bottom-left), clockwise from top-left. */
	ASHFALL_API TArray<FVector2f> CutRect(FVector2f Pos, FVector2f Size, float Tl, float Tr, float Br, float Bl);
	/** Unity CutFrame: fill then outline (Line inset by half its width). */
	ASHFALL_API void CutFrame(FCtx& C, FVector2f Pos, FVector2f Size, const FVector4f& Cuts, const FLinearColor& Fill, const FLinearColor& Outline, float Width, bool bHalo = false);
	/** Unity Bracket: four corner L marks of Length. */
	ASHFALL_API void Brackets(FCtx& C, FVector2f Pos, FVector2f Size, float Length, float Width, const FLinearColor& Color, bool bHalo = false);
	/** A kit icon fitted into the box (crisp at the device size), optionally over its halo. */
	ASHFALL_API void Icon(FCtx& C, const FString& Name, FVector2f Pos, FVector2f Size, const FLinearColor& Color, bool bHalo = false, float StrokePx = 1.5f);
	/** The ASHFALL wordmark (letters Color, the A-counter accents Accent; accents left out under 24 px cap height). */
	ASHFALL_API void Wordmark(FCtx& C, FVector2f Pos, FVector2f Size, const FLinearColor& Color, const FLinearColor& Accent);
	/** A texture stretched over the box, or nine-sliced with Margin (fractions of the texture, as FSlateBrush). */
	ASHFALL_API void Texture(FCtx& C, UTexture2D* Texture, FVector2f Pos, FVector2f Size, const FLinearColor& Color, const FMargin& NineSlice = FMargin(0.f));
	/** A preconfigured FSlateBrush (e.g. a MaterialInstanceDynamic UI brush) drawn over the box. */
	ASHFALL_API void Brush(FCtx& C, const struct FSlateBrush& InBrush, FVector2f Pos, FVector2f Size, const FLinearColor& Color = FLinearColor::White);
	/** Text at Pos (top-left of its line box). */
	ASHFALL_API void Text(FCtx& C, const FString& Text, const FSlateFontInfo& Font, FVector2f Pos, const FLinearColor& Color);
	ASHFALL_API FVector2f Measure(const FString& Text, const FSlateFontInfo& Font);
	/** Trims Text with an ellipsis so its measured width fits within MaxWidth. */
	ASHFALL_API FString Ellipsize(const FString& Text, const FSlateFontInfo& Font, float MaxWidth);
	/** Horizontal gradient band (stops as (fraction, colour)). */
	ASHFALL_API void HGradient(FCtx& C, FVector2f Pos, FVector2f Size, const TArray<TPair<float, FLinearColor>>& Stops);
	/** Unity KeyCap: outlined box (radius ignored) with the key in the caps face; returns its width. */
	ASHFALL_API float KeyCap(FCtx& C, const FString& Key, FVector2f Pos, float Height, const FLinearColor& Outline, const FLinearColor& Glyph, float GlyphPx);
	ASHFALL_API float KeyCapWidth(const FString& Key, float Height, float GlyphPx);
	/** A filled/outlined rotated square (the kit's diamond marks). */
	ASHFALL_API void Diamond(FCtx& C, FVector2f Centre, float Size, const FLinearColor& Color, bool bFilled, float Width = 1.5f, bool bHalo = false);

	/** Procedural textures (Unity OcularTextures), generated once and kept. */
	enum class EFalloff : uint8 { Corner, CornerTR, CornerBL, CornerBR, Side, SideRight, CompassMist, Bark, SoftBacking, Conversation, MenuShade, PauseShade };
	ASHFALL_API UTexture2D* Falloff(EFalloff Kind);
	/**
	 * The same falloff at an opacity, converted for Slate's gamma-space blending so it darkens the scene as much as
	 * Unity's linear-light blend did (Unity: lin' = (1 - o*a) lin; here a' = 1 - (1 - o*a)^(1/2.2)). Draw it with tint
	 * alpha 1. Cached per kind and opacity step (1/32).
	 */
	ASHFALL_API UTexture2D* FalloffMatched(EFalloff Kind, float Opacity);
	/** Nine-slice margins (fractions) for the soft backing texture. */
	ASHFALL_API FMargin SoftBackingMargin();
}
