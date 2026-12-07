// The kit's vector art (Unity Resources/Interface/icons.json: 129 icons on a 24-unit grid, and wordmark.json), parsed
// from the SVG path data (M L Q A Z) into polylines, and drawn crisp at any size by rasterising coverage on the CPU at
// the exact device-pixel size the widget is painted at (re-rasterised when that size changes, cached per size):
//   * strokes: per-pixel distance to the polyline, width in device px (the kit keeps a 1.5-unit line at about 1.5 px
//     whatever the icon size, as AshfallIcon's line-weight does), square caps on open paths;
//   * fills: 4 x 4 supersampled winding test (nonzero, or even-odd where the icon says "rule": "evenodd");
//   * the halo (the kit's dark under-stroke) is the same shape grown by Line::HaloExtra / 2, in its own texture.
// The textures are white with coverage in alpha, so any tone tints them. See port/NOTES-interface.md for why this beat
// Slate line geometry (no joins, no fills with holes) and baked distance fields (blurry corners at 16 px, an asset step).
#pragma once

#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"

class UTexture2D;

struct FAshfallVectorPath
{
	bool bFill = false;
	bool bEvenOdd = false;
	/** Stroke width in art units (0 for fills). */
	float Width = 0.f;
	bool bAccent = false;
	/** Subpaths as polylines in art units; bClosed per subpath. */
	TArray<TArray<FVector2f>> Polys;
	TArray<bool> Closed;
};

struct FAshfallVectorArt
{
	FVector2f ViewBox = FVector2f(24.f, 24.f);
	TArray<FAshfallVectorPath> Paths;
};

namespace AshfallVector
{
	/** Parses one SVG path string (absolute M L Q A Z, as the kit writes them; relative commands are accepted too). */
	ASHFALL_API void ParsePath(const FString& D, FAshfallVectorPath& Out);

	/** An icon by its icons.json name, or null. Loads Content/Ashfall/Data/Json/UI/icons.json on first use. */
	ASHFALL_API const FAshfallVectorArt* Icon(const FString& Name);
	/** The ASHFALL wordmark, or null. */
	ASHFALL_API const FAshfallVectorArt* Wordmark();
	/** Every icon name (sorted). */
	ASHFALL_API TArray<FString> IconNames();

	/**
	 * Coverage (0..255) of the art fitted (aspect kept, centred) into a W x H pixel box. StrokePx: device width of a
	 * 1.5-unit stroke (others scale with it). Grow: extra radius in px (the halo). bSkipAccent leaves the accent paths out.
	 */
	ASHFALL_API void Rasterize(const FAshfallVectorArt& Art, int32 W, int32 H, float StrokePx, float Grow, bool bSkipAccent, bool bOnlyAccent, TArray<uint8>& OutAlpha);

	/** A cached white texture with the coverage in alpha (Halo: the grown shape). Never null for valid art and size. */
	ASHFALL_API UTexture2D* Texture(const FString& Key, const FAshfallVectorArt& Art, FIntPoint Size, float StrokePx, bool bHalo, int32 AccentMode = 0);

	/** A transient white texture from an alpha buffer (used by the procedural falloffs too). */
	ASHFALL_API UTexture2D* MakeAlphaTexture(const TArray<uint8>& Alpha, int32 W, int32 H, bool bBilinear = true);

	/** Sanitized asset stem for a vector icon name (non-alphanumeric characters replaced with '_'). */
	ASHFALL_API FString SanitizeAssetName(const FString& Name);
	/** Pre-baked UI UTexture2D loaded from /Game/Ashfall/UI/Icons/ (no runtime SVG parsing or rasterization). */
	ASHFALL_API UTexture2D* BakedIcon(const FString& Name, bool bHalo = false, float StrokePx = 1.5f);
	/** Pre-baked ASHFALL wordmark UTexture2D loaded from /Game/Ashfall/UI/Icons/. */
	ASHFALL_API UTexture2D* BakedWordmark(bool bAccent = false);
	/** Diagnostics counters incremented when legacy runtime SVG JSON loading or CPU rasterization runs. */
	ASHFALL_API int32 RuntimeRasterizeCount();
	ASHFALL_API int32 RuntimeJsonLoadCount();
}
