#include "UI/AshfallDraw.h"

#include "Brushes/SlateColorBrush.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "UI/AshfallFonts.h"
#include "UI/AshfallTokens.h"
#include "UI/AshfallVector.h"
#include "UObject/StrongObjectPtr.h"

namespace AshfallDraw
{
	namespace
	{
		FLinearColor HaloColor(float Alpha)
		{
			return AshfallTokens::Palette::Halo().CopyWithNewOpacity(AshfallTokens::Line::HaloAlpha * Alpha);
		}

		const FSlateBrush* WhiteBrush()
		{
			return FCoreStyle::Get().GetBrush(TEXT("GenericWhiteBox"));
		}

		float Smooth(float T)
		{
			T = FMath::Clamp(T, 0.f, 1.f);
			return T * T * (3.f - 2.f * T);
		}

		TMap<uint8, TStrongObjectPtr<UTexture2D>> FalloffCache;
		struct FRawAlpha { TArray<uint8> Alpha; int32 W = 0, H = 0; };
		TMap<uint8, FRawAlpha> RawCache;
	}

	void Lines(FCtx& C, const TArray<FVector2f>& Points, const FLinearColor& Color, float Width, bool bClosed, bool bHalo)
	{
		if (Points.Num() < 2 || Color.A * C.Opacity <= 0.001f)
		{
			return;
		}
		TArray<FVector2f> Pts = Points;
		if (bClosed)
		{
			Pts.Add(Points[0]);
		}
		const float Px = Width * C.Scale();
		if (bHalo)
		{
			FSlateDrawElement::MakeLines(C.Out, C.Layer, C.Geo.ToPaintGeometry(), Pts, ESlateDrawEffect::None, C.Tint(HaloColor(Color.A)), true,
				Px + AshfallTokens::Line::HaloExtra * C.Scale());
		}
		FSlateDrawElement::MakeLines(C.Out, C.Layer + (bHalo ? 1 : 0), C.Geo.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, C.Tint(Color), true, Px);
	}

	void Line(FCtx& C, FVector2f A, FVector2f B, const FLinearColor& Color, float Width, bool bHalo)
	{
		Lines(C, { A, B }, Color, Width, false, bHalo);
	}

	void FillPoly(FCtx& C, const TArray<FVector2f>& Convex, const FLinearColor& Color)
	{
		if (Convex.Num() < 3 || Color.A * C.Opacity <= 0.001f || !FSlateApplication::IsInitialized())
		{
			return;
		}
		const FSlateBrush* Brush = WhiteBrush();
		const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush);
		const FSlateRenderTransform& Transform = C.Geo.GetAccumulatedRenderTransform();
		const FColor Col = C.Tint(Color).ToFColor(true);
		TArray<FSlateVertex> Verts;
		TArray<SlateIndex> Indices;
		for (const FVector2f& P : Convex)
		{
			Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, P, FVector2f(0.5f, 0.5f), FVector2f(0.f, 0.f), Col));
		}
		for (int32 I = 1; I + 1 < Convex.Num(); ++I)
		{
			Indices.Add(0);
			Indices.Add(static_cast<SlateIndex>(I));
			Indices.Add(static_cast<SlateIndex>(I + 1));
		}
		FSlateDrawElement::MakeCustomVerts(C.Out, C.Layer, Handle, Verts, Indices, nullptr, 0, 0);
	}

	void Rect(FCtx& C, FVector2f Pos, FVector2f Size, const FLinearColor& Color)
	{
		if (Color.A * C.Opacity <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		FSlateDrawElement::MakeBox(C.Out, C.Layer, C.Geo.ToPaintGeometry(FVector2D(Size), FSlateLayoutTransform(FVector2D(Pos))), WhiteBrush(),
			ESlateDrawEffect::None, C.Tint(Color));
	}

	TArray<FVector2f> CutRect(FVector2f P, FVector2f S, float Tl, float Tr, float Br, float Bl)
	{
		TArray<FVector2f> Pts;
		auto Add = [&](float X, float Y) { Pts.Add(FVector2f(X, Y)); };
		if (Tl > 0.f) { Add(P.X, P.Y + Tl); Add(P.X + Tl, P.Y); } else { Add(P.X, P.Y); }
		if (Tr > 0.f) { Add(P.X + S.X - Tr, P.Y); Add(P.X + S.X, P.Y + Tr); } else { Add(P.X + S.X, P.Y); }
		if (Br > 0.f) { Add(P.X + S.X, P.Y + S.Y - Br); Add(P.X + S.X - Br, P.Y + S.Y); } else { Add(P.X + S.X, P.Y + S.Y); }
		if (Bl > 0.f) { Add(P.X + Bl, P.Y + S.Y); Add(P.X, P.Y + S.Y - Bl); } else { Add(P.X, P.Y + S.Y); }
		return Pts;
	}

	void CutFrame(FCtx& C, FVector2f Pos, FVector2f Size, const FVector4f& Cuts, const FLinearColor& Fill, const FLinearColor& Outline, float Width, bool bHalo)
	{
		FillPoly(C, CutRect(Pos, Size, Cuts.X, Cuts.Y, Cuts.Z, Cuts.W), Fill);
		if (Width > 0.f && Outline.A > 0.f)
		{
			const float H = Width * 0.5f;
			const float K = H * 0.4142f; // the 45-degree cut shrinks by tan(22.5) of the inset
			auto Cut = [K](float V) { return V > 0.f ? FMath::Max(0.f, V - K) : 0.f; };
			Lines(C, CutRect(Pos + FVector2f(H, H), Size - FVector2f(Width, Width), Cut(Cuts.X), Cut(Cuts.Y), Cut(Cuts.Z), Cut(Cuts.W)), Outline, Width, true, bHalo);
		}
	}

	void Brackets(FCtx& C, FVector2f P, FVector2f S, float L, float W, const FLinearColor& Color, bool bHalo)
	{
		const float H = W * 0.5f;
		const FVector2f A = P + FVector2f(H, H), B = P + S - FVector2f(H, H);
		Lines(C, { FVector2f(A.X, A.Y + L), A, FVector2f(A.X + L, A.Y) }, Color, W, false, bHalo);
		Lines(C, { FVector2f(B.X - L, A.Y), FVector2f(B.X, A.Y), FVector2f(B.X, A.Y + L) }, Color, W, false, bHalo);
		Lines(C, { FVector2f(B.X, B.Y - L), B, FVector2f(B.X - L, B.Y) }, Color, W, false, bHalo);
		Lines(C, { FVector2f(A.X + L, B.Y), FVector2f(A.X, B.Y), FVector2f(A.X, B.Y - L) }, Color, W, false, bHalo);
	}

	static void DrawBakedFitted(FCtx& C, UTexture2D* Tex, FVector2f Pos, FVector2f Size, const FLinearColor& Color, int32 LayerOffset = 0, float RefAspect = 0.f)
	{
		if (!Tex || Color.A * C.Opacity <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		const float TexW = RefAspect > 0.f ? RefAspect : static_cast<float>(FMath::Max(1, Tex->GetSizeX()));
		const float TexH = RefAspect > 0.f ? 1.f : static_cast<float>(FMath::Max(1, Tex->GetSizeY()));
		const float Fit = FMath::Min(Size.X / TexW, Size.Y / TexH);
		const FVector2f Fitted(TexW * Fit, TexH * Fit);
		const FVector2f Offset = (Size - Fitted) * 0.5f;
		const float Scale = C.Scale();
		// Snap the fitted box to whole device pixels so pre-baked texels align crisply.
		const FIntPoint Px(FMath::Max(1, FMath::RoundToInt(Fitted.X * Scale)), FMath::Max(1, FMath::RoundToInt(Fitted.Y * Scale)));
		const FVector2f LocalSize(Px.X / Scale, Px.Y / Scale);

		FSlateBrush Brush;
		Brush.SetResourceObject(Tex);
		Brush.ImageSize = FVector2D(Px.X, Px.Y);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		FSlateDrawElement::MakeBox(C.Out, C.Layer + LayerOffset, C.Geo.ToPaintGeometry(FVector2D(LocalSize), FSlateLayoutTransform(FVector2D(Pos + Offset))), &Brush,
			ESlateDrawEffect::None, C.Tint(Color));
	}

	void Icon(FCtx& C, const FString& Name, FVector2f Pos, FVector2f Size, const FLinearColor& Color, bool bHalo, float StrokePx)
	{
		if (Color.A * C.Opacity <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		if (bHalo)
		{
			DrawBakedFitted(C, AshfallVector::BakedIcon(Name, true, StrokePx), Pos, Size, HaloColor(Color.A), 0, 1.f);
		}
		DrawBakedFitted(C, AshfallVector::BakedIcon(Name, false, StrokePx), Pos, Size, Color, bHalo ? 1 : 0, 1.f);
	}

	void Wordmark(FCtx& C, FVector2f Pos, FVector2f Size, const FLinearColor& Color, const FLinearColor& Accent)
	{
		constexpr float WordmarkViewW = 324.56f;
		constexpr float WordmarkViewH = 36.f;
		if (Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		const float Fit = FMath::Min(Size.X / WordmarkViewW, Size.Y / WordmarkViewH);
		const bool bSmall = WordmarkViewH * Fit * C.Scale() < 24.f;
		DrawBakedFitted(C, AshfallVector::BakedWordmark(false), Pos, Size, Color, 0, WordmarkViewW / WordmarkViewH);
		if (!bSmall)
		{
			DrawBakedFitted(C, AshfallVector::BakedWordmark(true), Pos, Size, Accent, 0, WordmarkViewW / WordmarkViewH);
		}
	}

	void Texture(FCtx& C, UTexture2D* Tex, FVector2f Pos, FVector2f Size, const FLinearColor& Color, const FMargin& NineSlice)
	{
		if (!Tex || Color.A * C.Opacity <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		FSlateBrush Brush;
		Brush.SetResourceObject(Tex);
		Brush.ImageSize = FVector2D(Tex->GetSizeX(), Tex->GetSizeY());
		const bool bBox = NineSlice.Left > 0.f || NineSlice.Top > 0.f || NineSlice.Right > 0.f || NineSlice.Bottom > 0.f;
		Brush.DrawAs = bBox ? ESlateBrushDrawType::Box : ESlateBrushDrawType::Image;
		Brush.Margin = NineSlice;
		FSlateDrawElement::MakeBox(C.Out, C.Layer, C.Geo.ToPaintGeometry(FVector2D(Size), FSlateLayoutTransform(FVector2D(Pos))), &Brush, ESlateDrawEffect::None, C.Tint(Color));
	}

	void Brush(FCtx& C, const FSlateBrush& InBrush, FVector2f Pos, FVector2f Size, const FLinearColor& Color)
	{
		if (Color.A * C.Opacity <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f)
		{
			return;
		}
		FSlateDrawElement::MakeBox(C.Out, C.Layer, C.Geo.ToPaintGeometry(FVector2D(Size), FSlateLayoutTransform(FVector2D(Pos))), &InBrush, ESlateDrawEffect::None, C.Tint(Color));
	}

	FVector2f Measure(const FString& Str, const FSlateFontInfo& Font)
	{
		if (!FSlateApplication::IsInitialized())
		{
			return FVector2f::ZeroVector;
		}
		return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Str, Font));
	}

	FString Ellipsize(const FString& Text, const FSlateFontInfo& Font, float MaxWidth)
	{
		if (Text.IsEmpty() || MaxWidth <= 0.f || !FSlateApplication::IsInitialized())
		{
			return Text;
		}
		if (Measure(Text, Font).X <= MaxWidth)
		{
			return Text;
		}
		FString Trimmed = Text;
		while (Trimmed.Len() > 1 && Measure(Trimmed + TEXT("…"), Font).X > MaxWidth)
		{
			Trimmed.LeftChopInline(1, EAllowShrinking::No);
		}
		return Trimmed + TEXT("…");
	}

	void Text(FCtx& C, const FString& Str, const FSlateFontInfo& Font, FVector2f Pos, const FLinearColor& Color)
	{
		if (Str.IsEmpty() || Color.A * C.Opacity <= 0.001f)
		{
			return;
		}
		const FVector2f Size = Measure(Str, Font);
		FSlateFontInfo F = Font;
		F.OutlineSettings.OutlineColor.A *= C.Opacity;
		FSlateDrawElement::MakeText(C.Out, C.Layer, C.Geo.ToPaintGeometry(FVector2D(Size), FSlateLayoutTransform(FVector2D(Pos))), Str, F, ESlateDrawEffect::None, C.Tint(Color));
	}

	void HGradient(FCtx& C, FVector2f Pos, FVector2f Size, const TArray<TPair<float, FLinearColor>>& Stops)
	{
		TArray<FSlateGradientStop> G;
		for (const TPair<float, FLinearColor>& S : Stops)
		{
			G.Add(FSlateGradientStop(FVector2D(S.Key * Size.X, 0.f), C.Tint(S.Value)));
		}
		FSlateDrawElement::MakeGradient(C.Out, C.Layer, C.Geo.ToPaintGeometry(FVector2D(Size), FSlateLayoutTransform(FVector2D(Pos))), G, Orient_Vertical);
	}

	static bool IsPlayStationSymbol(const FString& Key)
	{
		return Key == TEXT("×") || Key == TEXT("○") || Key == TEXT("□") || Key == TEXT("△");
	}

	static void DrawPlayStationSymbol(FCtx& C, const FString& Key, FVector2f Center, float Radius, const FLinearColor& Color, float Stroke)
	{
		if (Key == TEXT("×"))
		{
			const float D = Radius * 0.88f;
			Line(C, Center + FVector2f(-D, -D), Center + FVector2f(D, D), Color, Stroke, true);
			Line(C, Center + FVector2f(-D, D), Center + FVector2f(D, -D), Color, Stroke, true);
		}
		else if (Key == TEXT("○"))
		{
			TArray<FVector2f> Ring;
			constexpr int32 Steps = 16;
			Ring.Reserve(Steps);
			for (int32 I = 0; I < Steps; ++I)
			{
				const float Ang = UE_TWO_PI * static_cast<float>(I) / static_cast<float>(Steps);
				Ring.Add(Center + FVector2f(FMath::Cos(Ang) * Radius, FMath::Sin(Ang) * Radius));
			}
			Lines(C, Ring, Color, Stroke, true, true);
		}
		else if (Key == TEXT("□"))
		{
			const float D = Radius * 0.85f;
			Lines(C, { Center + FVector2f(-D, -D), Center + FVector2f(D, -D), Center + FVector2f(D, D), Center + FVector2f(-D, D) }, Color, Stroke, true, true);
		}
		else if (Key == TEXT("△"))
		{
			Lines(C, {
				Center + FVector2f(0.f, -Radius),
				Center + FVector2f(Radius * 0.92f, Radius * 0.82f),
				Center + FVector2f(-Radius * 0.92f, Radius * 0.82f)
			}, Color, Stroke, true, true);
		}
	}

	float KeyCapWidth(const FString& Key, float Height, float GlyphPx)
	{
		if (IsPlayStationSymbol(Key))
		{
			return Height;
		}
		const FSlateFontInfo Font = AshfallFonts::Make(AshfallTokens::Type::EFace::CapsSemiBold, GlyphPx);
		if (Key == TEXT("Hold ○"))
		{
			const float Pad = FMath::Max(4.f, Height * 0.23f);
			return Measure(TEXT("Hold "), Font).X + Height * 0.56f + 2.f * Pad;
		}
		return FMath::Max(Height, Measure(Key, Font).X + 2.f * FMath::Max(4.f, Height * 0.23f));
	}

	float KeyCap(FCtx& C, const FString& Key, FVector2f Pos, float Height, const FLinearColor& Outline, const FLinearColor& Glyph, float GlyphPx)
	{
		const FSlateFontInfo Font = AshfallFonts::Make(AshfallTokens::Type::EFace::CapsSemiBold, GlyphPx, 0.f, 1, AshfallTokens::Palette::Halo().CopyWithNewOpacity(0.5f));
		const float W = KeyCapWidth(Key, Height, GlyphPx);
		const float L = AshfallTokens::Size::KeycapLine;
		Lines(C, CutRect(Pos + FVector2f(L * 0.5f, L * 0.5f), FVector2f(W - L, Height - L), 1.f, 1.f, 1.f, 1.f), Outline, L, true);
		if (IsPlayStationSymbol(Key))
		{
			const float R = FMath::Clamp(GlyphPx * 0.42f, 3.2f, Height * 0.30f);
			DrawPlayStationSymbol(C, Key, Pos + FVector2f(W * 0.5f, Height * 0.5f), R, Glyph, FMath::Max(1.3f, L));
			return W;
		}
		if (Key == TEXT("Hold ○"))
		{
			const FVector2f HoldSize = Measure(TEXT("Hold "), Font);
			const float R = FMath::Clamp(GlyphPx * 0.40f, 3.0f, Height * 0.28f);
			const float TotalW = HoldSize.X + R * 2.f;
			const float StartX = Pos.X + (W - TotalW) * 0.5f;
			Text(C, TEXT("Hold "), Font, FVector2f(StartX, Pos.Y + (Height - HoldSize.Y) * 0.5f), Glyph);
			DrawPlayStationSymbol(C, TEXT("○"), FVector2f(StartX + HoldSize.X + R, Pos.Y + Height * 0.5f), R, Glyph, FMath::Max(1.3f, L));
			return W;
		}
		const FVector2f TS = Measure(Key, Font);
		Text(C, Key, Font, Pos + FVector2f((W - TS.X) * 0.5f, (Height - TS.Y) * 0.5f), Glyph);
		return W;
	}

	void Diamond(FCtx& C, FVector2f Ce, float Size, const FLinearColor& Color, bool bFilled, float Width, bool bHalo)
	{
		const float R = Size * 0.5f;
		TArray<FVector2f> Pts = { Ce + FVector2f(0, -R), Ce + FVector2f(R, 0), Ce + FVector2f(0, R), Ce + FVector2f(-R, 0) };
		if (bFilled)
		{
			FillPoly(C, Pts, Color);
		}
		else
		{
			Lines(C, Pts, Color, Width, true, bHalo);
		}
	}

	// ---- procedural textures (Unity OcularTextures, StartupMenuShade)

	UTexture2D* FalloffMatched(EFalloff Kind, float Opacity)
	{
		static TMap<int32, TStrongObjectPtr<UTexture2D>> Matched;
		const int32 Step = FMath::Clamp(FMath::RoundToInt(Opacity * 32.f), 0, 32);
		const int32 Key = static_cast<int32>(Kind) * 64 + Step;
		if (const TStrongObjectPtr<UTexture2D>* Found = Matched.Find(Key))
		{
			return Found->Get();
		}
		Falloff(Kind);
		const FRawAlpha* Raw = RawCache.Find(static_cast<uint8>(Kind));
		if (!Raw)
		{
			return nullptr;
		}
		const int32 W = Raw->W, H = Raw->H;
		TArray<uint8> Alpha;
		Alpha.SetNumUninitialized(W * H);
		const float O = Step / 32.f;
		for (int32 I = 0; I < W * H; ++I)
		{
			const float A = Raw->Alpha[I] / 255.f;
			Alpha[I] = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt((1.f - FMath::Pow(1.f - O * A, 1.f / 2.2f)) * 255.f), 0, 255));
		}
		UTexture2D* Tex = AshfallVector::MakeAlphaTexture(Alpha, W, H);
		Matched.Add(Key, TStrongObjectPtr<UTexture2D>(Tex));
		return Tex;
	}

	FMargin SoftBackingMargin() { return FMargin(20.f / 48.f); }

	UTexture2D* Falloff(EFalloff Kind)
	{
		if (const TStrongObjectPtr<UTexture2D>* Found = FalloffCache.Find(static_cast<uint8>(Kind)))
		{
			return Found->Get();
		}
		int32 N = 128;
		TArray<uint8> A;
		auto Fill = [&](int32 W, int32 H, TFunctionRef<float(float, float)> F)
		{
			A.SetNumZeroed(W * H);
			for (int32 Y = 0; Y < H; ++Y)
			{
				for (int32 X = 0; X < W; ++X)
				{
					A[Y * W + X] = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(F((X + 0.5f) / W, (Y + 0.5f) / H) * 255.f), 0, 255));
				}
			}
		};
		int32 W = N, H = N;
		switch (Kind)
		{
		case EFalloff::Corner: // dark at the named corner
		case EFalloff::CornerTR:
		case EFalloff::CornerBL:
		case EFalloff::CornerBR:
			Fill(N, N, [Kind](float U, float V)
			{
				if (Kind == EFalloff::CornerTR || Kind == EFalloff::CornerBR) { U = 1.f - U; }
				if (Kind == EFalloff::CornerBL || Kind == EFalloff::CornerBR) { V = 1.f - V; }
				const float T = FMath::Clamp(1.f - FMath::Sqrt(U * U + V * V), 0.f, 1.f);
				return Smooth(T) * FMath::Lerp(0.55f, 1.f, T);
			});
			break;
		case EFalloff::Side: // dark at u = 0 (SideRight: at u = 1)
		case EFalloff::SideRight:
			Fill(N, N, [Kind](float U, float V)
			{
				if (Kind == EFalloff::SideRight) { U = 1.f - U; }
				const float T = Smooth(1.f - U);
				const float Ends = FMath::Clamp(FMath::Min(V, 1.f - V) / 0.1f, 0.f, 1.f);
				return T * FMath::Lerp(0.5f, 1.f, Ends);
			});
			break;
		case EFalloff::CompassMist:
			Fill(N, N, [](float U, float V)
			{
				const float R = FVector2f((U - 0.5f) * 2.f, (V - 0.28f) * 2.f).Size();
				return Smooth(FMath::Clamp(1.f - R, 0.f, 1.f)) * 0.46f;
			});
			break;
		case EFalloff::Bark:
		case EFalloff::Conversation:
		{
			const bool bBark = Kind == EFalloff::Bark;
			Fill(N, N, [bBark](float U, float V)
			{
				const float R = FVector2f((U - 0.5f) * 2.f, (V - (bBark ? 0.5f : 0.52f)) * 2.f).Size();
				const float A0 = 0.72f, A1 = bBark ? 0.70f : 0.66f, A2 = bBark ? 0.60f : 0.50f;
				const float R1 = bBark ? 0.5f : 0.56f, R2 = bBark ? 0.72f : 0.78f;
				if (R <= R1) { return FMath::Lerp(A0, A1, R / R1); }
				if (R <= R2) { return FMath::Lerp(A1, A2, (R - R1) / (R2 - R1)); }
				return FMath::Lerp(A2, 0.f, FMath::Clamp((R - R2) / (1.f - R2), 0.f, 1.f));
			});
			break;
		}
		case EFalloff::SoftBacking:
			W = H = 48;
			Fill(48, 48, [](float U, float V)
			{
				const float Feather = 20.f;
				const float Ex = FMath::Min(U, 1.f - U) * 48.f, Ey = FMath::Min(V, 1.f - V) * 48.f;
				const float Qx = FMath::Max(0.f, Feather - Ex), Qy = FMath::Max(0.f, Feather - Ey);
				const float D = Feather - FMath::Sqrt(Qx * Qx + Qy * Qy);
				return Smooth(D / Feather);
			});
			break;
		case EFalloff::MenuShade:
		case EFalloff::PauseShade:
			// Left band 0.86 * (1 - smoothstep(0.10, 0.68, u)) and a bottom band 0.55 * smoothstep over the last 22 %.
			W = 256; H = 128;
			Fill(W, H, [](float U, float V)
			{
				const float T = FMath::Clamp((U - 0.10f) / 0.58f, 0.f, 1.f);
				const float Left = 0.86f * (1.f - Smooth(T));
				const float Bottom = 0.55f * Smooth(FMath::Clamp((V - 0.78f) / 0.22f, 0.f, 1.f));
				return 1.f - (1.f - Left) * (1.f - Bottom);
			});
			break;
		}
		UTexture2D* Tex = AshfallVector::MakeAlphaTexture(A, W, H);
		FalloffCache.Add(static_cast<uint8>(Kind), TStrongObjectPtr<UTexture2D>(Tex));
		RawCache.Add(static_cast<uint8>(Kind), FRawAlpha{ A, W, H });
		return Tex;
	}
}
