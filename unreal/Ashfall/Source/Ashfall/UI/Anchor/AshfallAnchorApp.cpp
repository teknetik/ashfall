#include "UI/Anchor/AshfallAnchorApp.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Engine/Texture2D.h"
#include "Game/AshfallCharacterCatalog.h"
#include "Game/AshfallGameTypes.h"
#include "Game/AshfallSessionSubsystem.h"
#include "UObject/StrongObjectPtr.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallAnchorApp)

using namespace AshfallStyle;

namespace
{
	TMap<FString, TStrongObjectPtr<UTexture2D>>& Pictures()
	{
		static TMap<FString, TStrongObjectPtr<UTexture2D>> Cache;
		return Cache;
	}

	TMap<FString, TStrongObjectPtr<UTexture2D>>& SlotPictures()
	{
		static TMap<FString, TStrongObjectPtr<UTexture2D>> Cache;
		return Cache;
	}
}

UTexture2D* UAshfallAnchorApp::ItemPicture(const FString& IconClass)
{
	if (IconClass.IsEmpty())
	{
		return nullptr;
	}
	if (const TStrongObjectPtr<UTexture2D>* Found = Pictures().Find(IconClass))
	{
		return Found->Get();
	}
	const FString Name = TEXT("T_") + IconClass.Replace(TEXT("-"), TEXT("_"));
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Ashfall/UI/Items/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Pictures().Add(IconClass, TStrongObjectPtr<UTexture2D>(Tex));
	return Tex;
}

UTexture2D* UAshfallAnchorApp::ItemPicture(const FAshfallItemSpec* Spec)
{
	if (!Spec)
	{
		return nullptr;
	}
	// The rifle's picture is a 512 square with the rifle across its middle; Unity's HUD uses rifle-slot-icon for it.
	return ItemPicture(Spec->Icon);
}

UTexture2D* UAshfallAnchorApp::SlotPicture(const FString& GlyphName)
{
	if (GlyphName.IsEmpty())
	{
		return nullptr;
	}
	if (const TStrongObjectPtr<UTexture2D>* Found = SlotPictures().Find(GlyphName))
	{
		return Found->Get();
	}
	const FString Name = TEXT("T_Slot_") + GlyphName.Replace(TEXT("-"), TEXT("_"));
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Ashfall/UI/SlotIcons/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	SlotPictures().Add(GlyphName, TStrongObjectPtr<UTexture2D>(Tex));
	return Tex;
}

FString UAshfallAnchorApp::SlotLabel(const FAshfallCharacterCatalog& Data, const FString& SlotId)
{
	if (SlotId == TEXT("storage")) return TEXT("Pack");
	for (const FAshfallCharacterSlot& S : Data.Slots)
	{
		if (S.Id == SlotId)
		{
			return S.Label;
		}
	}
	return SlotId;
}

FAshfallSessionCore* UAshfallAnchorApp::Core() const
{
	UAshfallSessionSubsystem* S = GetSession();
	return S && S->GetCore().IsReady() ? &S->GetCore() : nullptr;
}

FHint UAshfallAnchorApp::Hint(std::initializer_list<const TCHAR*> Keys, const TCHAR* Label)
{
	FHint H;
	for (const TCHAR* K : Keys)
	{
		if (H.Keys.Num() > 0)
		{
			H.Joins.Add(FString());
		}
		H.Keys.Add(K);
	}
	H.Label = Label;
	H.Class = AshfallAnchorRules::ClassifyHint(Label);
	return H;
}

void UAshfallAnchorApp::NativeTick(const FGeometry& G, float Dt)
{
	Super::NativeTick(G, Dt);
	if (IsVisible())
	{
		TickApp(Dt);
	}
}

void UAshfallAnchorApp::Section(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, const FString& Title, bool bFocused)
{
	AshfallDraw::CutFrame(C, Pos, Size, FVector4f(8.f, 0.f, 8.f, 0.f), BgPanel(), WithAlpha(bFocused ? Cyan() : CyanDim(), bFocused ? 0.95f : 0.58f), 1.f); C.Layer += 1;
	// Subtle top rim highlight and corner registration ticks across all holographic sections.
	if (Size.X > 36.f && Size.Y > 24.f)
	{
		AshfallDraw::Line(C, Pos + FVector2f(12.f, 1.f), Pos + FVector2f(Size.X - 6.f, 1.f), WithAlpha(Cyan(), bFocused ? 0.42f : 0.18f), 1.f);
		AshfallDraw::Line(C, Pos + FVector2f(Size.X - 10.f, Size.Y - 1.f), Pos + FVector2f(Size.X - 1.f, Size.Y - 10.f), WithAlpha(CyanBright(), 0.45f), 1.2f);
	}
	if (!Title.IsEmpty())
	{
		AshfallDraw::Text(C, Title.ToUpper(), FontPx(EFace::CapsSemiBold, 14.f, 0.4f, false), Pos + FVector2f(12.f, 7.f), Cyan());
	}
}

void UAshfallAnchorApp::Meter(AshfallDraw::FCtx& C, FVector2f Pos, FVector2f Size, float Fraction, float Warn)
{
	const float F = FMath::Clamp(Fraction, 0.f, 1.f);
	AshfallDraw::Rect(C, Pos, Size, WithAlpha(CyanFaint(), 0.7f));
	AshfallDraw::Rect(C, Pos, FVector2f(Size.X * F, Size.Y), Warn >= 0.f && Fraction >= Warn ? Amber() : Cyan());
}

void UAshfallAnchorApp::ItemBox(AshfallDraw::FCtx& C, const FBox2f& R, const FAshfallItemSpec* Spec, const FString& EmptyGlyph, int32 Count, bool bSelected,
	bool bFocused, bool bHovered, bool bDropOk, bool bDropRefused, bool bLocked, const FString& KeyCap)
{
	const FVector2f P = R.Min, S = R.GetSize();
	const FLinearColor Fill = bSelected ? WithAlpha(CyanFaint(), 0.55f) : BgCell();
	FLinearColor Outline = WithAlpha(CyanDim(), 0.6f);
	float Width = 1.f;
	if (bHovered) { Outline = Cyan(); }
	if (bSelected) { Outline = Cyan(); Width = 1.5f; }
	if (bDropOk) { Outline = Mint(); Width = 2.f; }
	if (bDropRefused) { Outline = Amber(); Width = 1.5f; }
	if (bFocused) { Outline = White(); Width = 2.5f; }   // RULES 2.3: keyboard focus is the white outline
	AshfallDraw::CutFrame(C, P, S, FVector4f(5.f, 0.f, 5.f, 0.f), Fill, Outline, Width); C.Layer += 1;
	if (Spec)
	{
		if (UTexture2D* Pic = ItemPicture(Spec))
		{
			// Unity's cells fill most of the cell with the picture (anchor/APPS.md 11 W7).
			const float Inset = FMath::Max(3.f, S.Y * 0.06f);
			const FBox2f Area(P + FVector2f(Inset, Inset), P + S - FVector2f(Inset, Inset));
			const FBox2f Fit = AshfallAnchorRules::FitRect(Area, 1.f);
			AshfallDraw::Texture(C, Pic, Fit.Min, Fit.GetSize(), FLinearColor::White);
		}
		else
		{
			const float G = S.Y * 0.5f;
			AshfallDraw::Icon(C, AshfallAnchorRules::KindIcon(*Spec), P + (S - FVector2f(G, G)) * 0.5f, FVector2f(G, G), Cyan());
		}
		if (Count > 0)
		{
			const FString N = FString::FromInt(Count);
			const FSlateFontInfo F = FontPx(EFace::NumSemiBold, 13.f);
			const FVector2f TS = AshfallDraw::Measure(N, F);
			AshfallDraw::Text(C, N, F, P + S - TS - FVector2f(5.f, 2.f), White());
		}
	}
	else if (!EmptyGlyph.IsEmpty())
	{
		if (UTexture2D* SlotTex = SlotPicture(EmptyGlyph))
		{
			const float G = FMath::Min(S.X, S.Y) * 0.68f;
			const FLinearColor Tint = (bSelected || bHovered) ? WithAlpha(CyanBright(), 0.90f) : WithAlpha(Cyan(), 0.56f);
			AshfallDraw::Texture(C, SlotTex, P + (S - FVector2f(G, G)) * 0.5f, FVector2f(G, G), Tint);
		}
		else
		{
			const float G = S.Y * 0.5f;
			AshfallDraw::Icon(C, EmptyGlyph, P + (S - FVector2f(G, G)) * 0.5f, FVector2f(G, G), WithAlpha(CyanDim(), 0.9f));
		}
	}
	if (bLocked)
	{
		AshfallDraw::Icon(C, TEXT("lock"), P + FVector2f(4.f, 4.f), FVector2f(13.f, 13.f), AmberText(), true);
	}
	if (!KeyCap.IsEmpty())
	{
		const float W = AshfallDraw::KeyCapWidth(KeyCap, 15.f, 10.f);
		AshfallDraw::KeyCap(C, KeyCap, P + FVector2f(S.X - W - 3.f, 3.f), 15.f, WhiteDim(), White(), 10.f);
	}
	if (bDropOk)
	{
		AshfallDraw::Icon(C, TEXT("plus"), P + FVector2f(S.X - 16.f, 3.f), FVector2f(13.f, 13.f), Mint(), true);
	}
}

UAshfallButton* UAshfallAnchorApp::Chip(const FString& Label, TFunction<void()> OnClick, const FString& QaName, float MinWidth)
{
	const FSlateFontInfo F = FontPx(EFace::CapsSemiBold, 13.f, 0.3f, false);
	UAshfallButton* B = MakeTextButton(Label, F, EAshfallLook::StationChip, MoveTemp(OnClick), FVector2D(FMath::Max(MinWidth, AshfallDraw::Measure(Label, F).X + 22.f), 26.0));
	if (!QaName.IsEmpty())
	{
		NameForQa(B, QaName);
	}
	return B;
}

UCanvasPanelSlot* UAshfallAnchorApp::Place(UCanvasPanel* Canvas, UWidget* Widget, FVector2D Pos, FVector2D Size)
{
	UCanvasPanelSlot* S = Canvas->AddChildToCanvas(Widget);
	S->SetPosition(Pos);
	if (Size.X > 0.0 && Size.Y > 0.0)
	{
		S->SetAutoSize(false);
		S->SetSize(Size);
	}
	else
	{
		S->SetAutoSize(true);
	}
	return S;
}
