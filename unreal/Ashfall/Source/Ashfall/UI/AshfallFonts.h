// The Ashfall faces (Sofia Sans Semi Condensed, SIL OFL 1.1) as one composite font built at run time from the UFontFace
// assets the `ui` importer step writes to /Game/Ashfall/UI/Fonts (Unity UI/Fonts: Regular, Medium, SemiBold and the
// tabular-figure SemiBold cut). Falls back to the engine font when the assets are missing, and says so once.
#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "UI/AshfallTokens.h"

namespace AshfallFonts
{
	/** True once the four faces loaded (false: engine default font in use). */
	ASHFALL_API bool AreLoaded();

	/**
	 * A font for a face at a size in reference pixels (1 px at 1080p; Slate sizes are points at 96 DPI, converted here).
	 * TrackingEm is the token tracking (letter spacing in em). HaloPx > 0 adds the kit's dark lettering halo as an outline.
	 */
	ASHFALL_API FSlateFontInfo Make(AshfallTokens::Type::EFace Face, float SizePx, float TrackingEm = 0.f, int32 HaloPx = 0,
		const FLinearColor& HaloColor = FLinearColor(0.f, 0.f, 0.f, 0.f));

	/** Typeface names inside the composite ("Regular", "Medium", "SemiBold", "TabSemiBold"). */
	ASHFALL_API FName TypefaceName(AshfallTokens::Type::EFace Face);
}
