#include "UI/AshfallFonts.h"

#include "Engine/FontFace.h"
#include "Fonts/CompositeFont.h"
#include "Styling/CoreStyle.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallFonts, Log, All);

namespace AshfallFonts
{
	namespace
	{
		struct FFaceAsset { const TCHAR* Typeface; const TCHAR* Path; };
		const FFaceAsset Faces[] = {
			{ TEXT("Regular"), TEXT("/Game/Ashfall/UI/Fonts/FF_SofiaSansSemiCondensed_Regular.FF_SofiaSansSemiCondensed_Regular") },
			{ TEXT("Medium"), TEXT("/Game/Ashfall/UI/Fonts/FF_SofiaSansSemiCondensed_Medium.FF_SofiaSansSemiCondensed_Medium") },
			{ TEXT("SemiBold"), TEXT("/Game/Ashfall/UI/Fonts/FF_SofiaSansSemiCondensed_SemiBold.FF_SofiaSansSemiCondensed_SemiBold") },
			{ TEXT("TabSemiBold"), TEXT("/Game/Ashfall/UI/Fonts/FF_SofiaSansSemiCondensedTab_SemiBold.FF_SofiaSansSemiCondensedTab_SemiBold") },
		};

		TSharedPtr<FStandaloneCompositeFont> Composite;
		bool bTried = false;
		bool bLoaded = false;

		void EnsureLoaded()
		{
			if (bTried)
			{
				return;
			}
			bTried = true;
			TSharedRef<FStandaloneCompositeFont> Font = MakeShared<FStandaloneCompositeFont>();
			int32 Found = 0;
			for (const FFaceAsset& Face : Faces)
			{
				UFontFace* Asset = LoadObject<UFontFace>(nullptr, Face.Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (!Asset)
				{
					UE_LOG(LogAshfallFonts, Warning, TEXT("Font face %s missing (run the importer step `ui`); using the engine font."), Face.Path);
					continue;
				}
				FTypefaceEntry& Entry = Font->DefaultTypeface.Fonts.Emplace_GetRef(FName(Face.Typeface));
				Entry.Font = FFontData(Asset);
				++Found;
			}
			bLoaded = Found == UE_ARRAY_COUNT(Faces);
			if (Found > 0)
			{
				Composite = Font;
			}
		}
	}

	bool AreLoaded()
	{
		EnsureLoaded();
		return bLoaded;
	}

	FName TypefaceName(AshfallTokens::Type::EFace Face)
	{
		using AshfallTokens::Type::EFace;
		switch (Face)
		{
		case EFace::CapsMedium:
		case EFace::TextMedium: return FName(TEXT("Medium"));
		case EFace::CapsSemiBold:
		case EFace::TextSemiBold: return FName(TEXT("SemiBold"));
		case EFace::NumSemiBold: return FName(TEXT("TabSemiBold"));
		default: return FName(TEXT("Regular"));
		}
	}

	FSlateFontInfo Make(AshfallTokens::Type::EFace Face, float SizePx, float TrackingEm, int32 HaloPx, const FLinearColor& HaloColor)
	{
		EnsureLoaded();
		// Slate font sizes are points at 96 DPI: 1 pt = 4/3 px.
		const float Points = SizePx * 0.75f;
		FSlateFontInfo Info;
		if (Composite.IsValid())
		{
			Info = FSlateFontInfo(StaticCastSharedPtr<const FCompositeFont>(Composite), Points, TypefaceName(Face));
		}
		else
		{
			const bool bBold = Face != AshfallTokens::Type::EFace::TextRegular && Face != AshfallTokens::Type::EFace::TextMedium && Face != AshfallTokens::Type::EFace::CapsMedium;
			Info = FCoreStyle::GetDefaultFontStyle(bBold ? FName(TEXT("Bold")) : FName(TEXT("Regular")), Points);
		}
		Info.LetterSpacing = FMath::RoundToInt(TrackingEm * 1000.f);
		if (HaloPx > 0)
		{
			Info.OutlineSettings.OutlineSize = HaloPx;
			Info.OutlineSettings.OutlineColor = HaloColor;
			Info.OutlineSettings.bSeparateFillAlpha = true;
		}
		return Info;
	}
}
