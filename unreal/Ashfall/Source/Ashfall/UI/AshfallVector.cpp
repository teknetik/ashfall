#include "UI/AshfallVector.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Texture2D.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TextureResource.h"

DEFINE_LOG_CATEGORY_STATIC(LogAshfallVector, Log, All);

namespace AshfallVector
{
	namespace
	{
		TMap<FString, FAshfallVectorArt> Icons;
		FAshfallVectorArt WordmarkArt;
		bool bIconsLoaded = false;
		bool bWordmarkLoaded = false;
		TMap<FString, TStrongObjectPtr<UTexture2D>> Cache;
		TMap<FString, TStrongObjectPtr<UTexture2D>> BakedCache;
		TSet<FString> MissingBakedWarned;
		int32 RasterizeCallCount = 0;
		int32 JsonLoadCallCount = 0;

		FString DataDir()
		{
			return FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/UI");
		}

		bool ReadJson(const FString& File, TSharedPtr<FJsonObject>& Out)
		{
			++JsonLoadCallCount;
			FString Text;
			if (!FFileHelper::LoadFileToString(Text, *File))
			{
				UE_LOG(LogAshfallVector, Warning, TEXT("%s missing (run the importer step `ui`)."), *File);
				return false;
			}
			return FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Out) && Out.IsValid();
		}

		void ReadPaths(const TArray<TSharedPtr<FJsonValue>>& Paths, FAshfallVectorArt& Art)
		{
			for (const TSharedPtr<FJsonValue>& Value : Paths)
			{
				const TSharedPtr<FJsonObject> P = Value->AsObject();
				if (!P.IsValid())
				{
					continue;
				}
				FAshfallVectorPath& Path = Art.Paths.AddDefaulted_GetRef();
				Path.bFill = P->GetStringField(TEXT("mode")) == TEXT("fill");
				Path.Width = static_cast<float>(P->GetNumberField(TEXT("width")));
				FString Rule, Role;
				Path.bEvenOdd = P->TryGetStringField(TEXT("rule"), Rule) && Rule == TEXT("evenodd");
				Path.bAccent = P->TryGetStringField(TEXT("role"), Role) && Role == TEXT("accent");
				ParsePath(P->GetStringField(TEXT("d")), Path);
			}
		}

		void LoadIcons()
		{
			if (bIconsLoaded)
			{
				return;
			}
			bIconsLoaded = true;
			TSharedPtr<FJsonObject> Root;
			if (!ReadJson(DataDir() / TEXT("icons.json"), Root))
			{
				return;
			}
			for (const auto& Entry : Root->Values)
			{
				const TSharedPtr<FJsonObject> Obj = Entry.Value->AsObject();
				if (!Obj.IsValid())
				{
					continue;
				}
				FAshfallVectorArt Art;
				const double Box = Obj->GetNumberField(TEXT("viewBox"));
				Art.ViewBox = FVector2f(static_cast<float>(Box), static_cast<float>(Box));
				ReadPaths(Obj->GetArrayField(TEXT("paths")), Art);
				Icons.Add(FString(Entry.Key), MoveTemp(Art));
			}
			UE_LOG(LogAshfallVector, Log, TEXT("Loaded %d icons."), Icons.Num());
		}

		// ---- path flattening

		void ArcPoints(const FVector2f& P0, float Rx, float Ry, float RotDeg, bool bLarge, bool bSweep, const FVector2f& P1, TArray<FVector2f>& Out)
		{
			if (Rx <= 0.f || Ry <= 0.f || P0.Equals(P1))
			{
				Out.Add(P1);
				return;
			}
			const float Phi = FMath::DegreesToRadians(RotDeg);
			const float C = FMath::Cos(Phi), S = FMath::Sin(Phi);
			const FVector2f D = (P0 - P1) * 0.5f;
			const FVector2f Pp(C * D.X + S * D.Y, -S * D.X + C * D.Y);
			Rx = FMath::Abs(Rx); Ry = FMath::Abs(Ry);
			const float Lambda = (Pp.X * Pp.X) / (Rx * Rx) + (Pp.Y * Pp.Y) / (Ry * Ry);
			if (Lambda > 1.f)
			{
				const float K = FMath::Sqrt(Lambda);
				Rx *= K; Ry *= K;
			}
			const float Num = Rx * Rx * Ry * Ry - Rx * Rx * Pp.Y * Pp.Y - Ry * Ry * Pp.X * Pp.X;
			const float Den = Rx * Rx * Pp.Y * Pp.Y + Ry * Ry * Pp.X * Pp.X;
			float Coef = Den > 0.f ? FMath::Sqrt(FMath::Max(0.f, Num / Den)) : 0.f;
			if (bLarge == bSweep)
			{
				Coef = -Coef;
			}
			const FVector2f Cp(Coef * Rx * Pp.Y / Ry, -Coef * Ry * Pp.X / Rx);
			const FVector2f Mid = (P0 + P1) * 0.5f;
			const FVector2f Center(C * Cp.X - S * Cp.Y + Mid.X, S * Cp.X + C * Cp.Y + Mid.Y);
			auto Angle = [](const FVector2f& U, const FVector2f& V)
			{
				const float A = FMath::Atan2(U.X * V.Y - U.Y * V.X, U.X * V.X + U.Y * V.Y);
				return A;
			};
			const FVector2f U((Pp.X - Cp.X) / Rx, (Pp.Y - Cp.Y) / Ry);
			const FVector2f V((-Pp.X - Cp.X) / Rx, (-Pp.Y - Cp.Y) / Ry);
			const float Theta1 = Angle(FVector2f(1.f, 0.f), U);
			float Delta = Angle(U, V);
			if (!bSweep && Delta > 0.f) { Delta -= 2.f * PI; }
			if (bSweep && Delta < 0.f) { Delta += 2.f * PI; }
			const int32 Steps = FMath::Clamp(FMath::CeilToInt(FMath::Abs(Delta) / FMath::DegreesToRadians(8.f)), 2, 64);
			for (int32 I = 1; I <= Steps; ++I)
			{
				const float T = Theta1 + Delta * I / Steps;
				const float X = Rx * FMath::Cos(T), Y = Ry * FMath::Sin(T);
				Out.Add(FVector2f(C * X - S * Y + Center.X, S * X + C * Y + Center.Y));
			}
			Out.Last() = P1;
		}

		// ---- coverage

		float DistToSegment(const FVector2f& P, const FVector2f& A, const FVector2f& B)
		{
			const FVector2f AB = B - A;
			const float Len2 = AB.SizeSquared();
			const float T = Len2 > 0.f ? FMath::Clamp(FVector2f::DotProduct(P - A, AB) / Len2, 0.f, 1.f) : 0.f;
			return FVector2f::Distance(P, A + AB * T);
		}

		/** Winding number contribution test for one point against the path's subpaths (all treated as closed). */
		int32 Winding(const FAshfallVectorPath& Path, const TArray<TArray<FVector2f>>& Polys, const FVector2f& P)
		{
			int32 W = 0;
			for (const TArray<FVector2f>& Poly : Polys)
			{
				const int32 N = Poly.Num();
				for (int32 I = 0; I < N; ++I)
				{
					const FVector2f& A = Poly[I];
					const FVector2f& B = Poly[(I + 1) % N];
					if (A.Y <= P.Y)
					{
						if (B.Y > P.Y && ((B.X - A.X) * (P.Y - A.Y) - (P.X - A.X) * (B.Y - A.Y)) > 0.f) { ++W; }
					}
					else if (B.Y <= P.Y && ((B.X - A.X) * (P.Y - A.Y) - (P.X - A.X) * (B.Y - A.Y)) < 0.f) { --W; }
				}
			}
			return Path.bEvenOdd ? (W & 1) : W;
		}
	}

	void ParsePath(const FString& D, FAshfallVectorPath& Out)
	{
		// Tokenise: command letters and numbers.
		TArray<FString> Tokens;
		FString Num;
		auto Flush = [&]() { if (!Num.IsEmpty()) { Tokens.Add(Num); Num.Reset(); } };
		for (int32 I = 0; I < D.Len(); ++I)
		{
			const TCHAR Ch = D[I];
			if (FChar::IsAlpha(Ch) && Ch != TEXT('e') && Ch != TEXT('E'))
			{
				Flush();
				Tokens.Add(FString(1, &Ch));
			}
			else if (Ch == TEXT(' ') || Ch == TEXT(',') || Ch == TEXT('\n') || Ch == TEXT('\t'))
			{
				Flush();
			}
			else if (Ch == TEXT('-') && !Num.IsEmpty() && Num[Num.Len() - 1] != TEXT('e') && Num[Num.Len() - 1] != TEXT('E'))
			{
				Flush();
				Num.AppendChar(Ch);
			}
			else
			{
				Num.AppendChar(Ch);
			}
		}
		Flush();

		TArray<FVector2f>* Poly = nullptr;
		FVector2f Cur(0.f, 0.f), Start(0.f, 0.f);
		TCHAR Cmd = TEXT('M');
		int32 K = 0;
		auto IsCmd = [&](int32 Index) { return Tokens.IsValidIndex(Index) && FChar::IsAlpha(Tokens[Index][0]); };
		auto Next = [&]() -> float { return Tokens.IsValidIndex(K) ? FCString::Atof(*Tokens[K++]) : 0.f; };
		auto Begin = [&](const FVector2f& P)
		{
			Poly = &Out.Polys.AddDefaulted_GetRef();
			Out.Closed.Add(false);
			Poly->Add(P);
			Start = P;
		};
		while (K < Tokens.Num())
		{
			if (IsCmd(K))
			{
				Cmd = Tokens[K++][0];
			}
			const bool bRel = FChar::IsLower(Cmd);
			const TCHAR Up = FChar::ToUpper(Cmd);
			const FVector2f Base = bRel ? Cur : FVector2f(0.f, 0.f);
			if (Up == TEXT('Z'))
			{
				if (Poly)
				{
					Out.Closed.Last() = true;
				}
				Cur = Start;
				Poly = nullptr;
				continue;
			}
			if (Up == TEXT('M'))
			{
				const float X = Next(), Y = Next();
				Cur = Base + FVector2f(X, Y);
				Begin(Cur);
				Cmd = bRel ? TEXT('l') : TEXT('L');
				continue;
			}
			if (!Poly)
			{
				Begin(Cur);
			}
			if (Up == TEXT('L'))
			{
				const float X = Next(), Y = Next();
				Cur = Base + FVector2f(X, Y);
				Poly->Add(Cur);
			}
			else if (Up == TEXT('H'))
			{
				Cur.X = (bRel ? Cur.X : 0.f) + Next();
				Poly->Add(Cur);
			}
			else if (Up == TEXT('V'))
			{
				Cur.Y = (bRel ? Cur.Y : 0.f) + Next();
				Poly->Add(Cur);
			}
			else if (Up == TEXT('Q'))
			{
				const float X1 = Next(), Y1 = Next(), X = Next(), Y = Next();
				const FVector2f C1 = Base + FVector2f(X1, Y1), P1 = Base + FVector2f(X, Y);
				for (int32 S = 1; S <= 10; ++S)
				{
					const float T = S / 10.f;
					Poly->Add(Cur * (1 - T) * (1 - T) + C1 * 2 * (1 - T) * T + P1 * T * T);
				}
				Cur = P1;
			}
			else if (Up == TEXT('C'))
			{
				const float X1 = Next(), Y1 = Next(), X2 = Next(), Y2 = Next(), X = Next(), Y = Next();
				const FVector2f C1 = Base + FVector2f(X1, Y1), C2 = Base + FVector2f(X2, Y2), P1 = Base + FVector2f(X, Y);
				for (int32 S = 1; S <= 14; ++S)
				{
					const float T = S / 14.f, U = 1 - T;
					Poly->Add(Cur * U * U * U + C1 * 3 * U * U * T + C2 * 3 * U * T * T + P1 * T * T * T);
				}
				Cur = P1;
			}
			else if (Up == TEXT('A'))
			{
				const float Rx = Next(), Ry = Next(), Rot = Next(), Large = Next(), Sweep = Next(), X = Next(), Y = Next();
				const FVector2f P1 = Base + FVector2f(X, Y);
				ArcPoints(Cur, Rx, Ry, Rot, Large != 0.f, Sweep != 0.f, P1, *Poly);
				Cur = P1;
			}
			else
			{
				++K; // unknown: skip a token so the loop always advances
			}
		}
	}

	const FAshfallVectorArt* Icon(const FString& Name)
	{
		LoadIcons();
		return Icons.Find(Name);
	}

	TArray<FString> IconNames()
	{
		LoadIcons();
		TArray<FString> Names;
		Icons.GetKeys(Names);
		Names.Sort();
		return Names;
	}

	const FAshfallVectorArt* Wordmark()
	{
		if (!bWordmarkLoaded)
		{
			bWordmarkLoaded = true;
			TSharedPtr<FJsonObject> Root;
			if (ReadJson(DataDir() / TEXT("wordmark.json"), Root))
			{
				const TSharedPtr<FJsonObject> Box = Root->GetObjectField(TEXT("viewBox"));
				WordmarkArt.ViewBox = FVector2f(static_cast<float>(Box->GetNumberField(TEXT("width"))), static_cast<float>(Box->GetNumberField(TEXT("height"))));
				ReadPaths(Root->GetArrayField(TEXT("paths")), WordmarkArt);
			}
		}
		return WordmarkArt.Paths.Num() > 0 ? &WordmarkArt : nullptr;
	}

	void Rasterize(const FAshfallVectorArt& Art, int32 W, int32 H, float StrokePx, float Grow, bool bSkipAccent, bool bOnlyAccent, TArray<uint8>& OutAlpha)
	{
		++RasterizeCallCount;
		OutAlpha.SetNumZeroed(W * H);
		if (W <= 0 || H <= 0)
		{
			return;
		}
		const float Scale = FMath::Min(W / Art.ViewBox.X, H / Art.ViewBox.Y);
		const FVector2f Offset((W - Art.ViewBox.X * Scale) * 0.5f, (H - Art.ViewBox.Y * Scale) * 0.5f);
		TArray<float> Coverage;
		Coverage.SetNumZeroed(W * H);
		for (const FAshfallVectorPath& Path : Art.Paths)
		{
			if ((bSkipAccent && Path.bAccent) || (bOnlyAccent && !Path.bAccent))
			{
				continue;
			}
			// Into pixel space.
			TArray<TArray<FVector2f>> Polys;
			FBox2f Bounds(ForceInit);
			for (const TArray<FVector2f>& Src : Path.Polys)
			{
				TArray<FVector2f>& Dst = Polys.AddDefaulted_GetRef();
				for (const FVector2f& P : Src)
				{
					Dst.Add(Offset + P * Scale);
					Bounds += Dst.Last();
				}
			}
			// The kit's 1.5-unit line is drawn StrokePx wide; 1-unit details scale with it.
			const float HalfWidth = Path.bFill ? 0.f : FMath::Max(0.5f, Path.Width / 1.5f * StrokePx) * 0.5f;
			const float Reach = HalfWidth + Grow + 1.5f;
			const int32 X0 = FMath::Max(0, FMath::FloorToInt(Bounds.Min.X - Reach)), X1 = FMath::Min(W - 1, FMath::CeilToInt(Bounds.Max.X + Reach));
			const int32 Y0 = FMath::Max(0, FMath::FloorToInt(Bounds.Min.Y - Reach)), Y1 = FMath::Min(H - 1, FMath::CeilToInt(Bounds.Max.Y + Reach));

			// Square caps: extend the open ends by half the width.
			TArray<TArray<FVector2f>> Strokes = Polys;
			if (!Path.bFill)
			{
				for (int32 I = 0; I < Strokes.Num(); ++I)
				{
					TArray<FVector2f>& S = Strokes[I];
					if (S.Num() >= 2 && !Path.Closed[I])
					{
						S[0] += (S[0] - S[1]).GetSafeNormal() * HalfWidth;
						const int32 L = S.Num() - 1;
						S[L] += (S[L] - S[L - 1]).GetSafeNormal() * HalfWidth;
					}
					else if (S.Num() >= 2)
					{
						const FVector2f Closing = S[0]; // copy: Add may reallocate under a reference to its own element
						S.Add(Closing);
					}
				}
			}
			for (int32 Y = Y0; Y <= Y1; ++Y)
			{
				for (int32 X = X0; X <= X1; ++X)
				{
					const FVector2f P(X + 0.5f, Y + 0.5f);
					float C = 0.f;
					if (Path.bFill)
					{
						int32 Inside = 0;
						for (int32 Sy = 0; Sy < 4; ++Sy)
						{
							for (int32 Sx = 0; Sx < 4; ++Sx)
							{
								Inside += Winding(Path, Polys, FVector2f(X + (Sx + 0.5f) / 4.f, Y + (Sy + 0.5f) / 4.f)) != 0 ? 1 : 0;
							}
						}
						C = Inside / 16.f;
						if (Grow > 0.f && C < 1.f)
						{
							float Dist = TNumericLimits<float>::Max();
							for (const TArray<FVector2f>& Poly : Polys)
							{
								for (int32 I = 0; I < Poly.Num(); ++I)
								{
									Dist = FMath::Min(Dist, DistToSegment(P, Poly[I], Poly[(I + 1) % Poly.Num()]));
								}
							}
							C = FMath::Max(C, FMath::Clamp(Grow + 0.5f - Dist, 0.f, 1.f));
						}
					}
					else
					{
						float Dist = TNumericLimits<float>::Max();
						for (const TArray<FVector2f>& S : Strokes)
						{
							for (int32 I = 0; I + 1 < S.Num(); ++I)
							{
								Dist = FMath::Min(Dist, DistToSegment(P, S[I], S[I + 1]));
							}
						}
						C = FMath::Clamp(HalfWidth + Grow + 0.5f - Dist, 0.f, 1.f);
					}
					float& Dst = Coverage[Y * W + X];
					Dst = FMath::Max(Dst, C);
				}
			}
		}
		for (int32 I = 0; I < W * H; ++I)
		{
			OutAlpha[I] = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(Coverage[I] * 255.f), 0, 255));
		}
	}

	UTexture2D* MakeAlphaTexture(const TArray<uint8>& Alpha, int32 W, int32 H, bool bBilinear)
	{
		UTexture2D* Tex = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
		if (!Tex)
		{
			return nullptr;
		}
		Tex->SRGB = false;
		Tex->Filter = bBilinear ? TF_Bilinear : TF_Nearest;
		Tex->LODGroup = TEXTUREGROUP_UI;
		Tex->AddressX = TA_Clamp;
		Tex->AddressY = TA_Clamp;
		FTexture2DMipMap& Mip = Tex->GetPlatformData()->Mips[0];
		uint8* Data = static_cast<uint8*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
		for (int32 I = 0; I < W * H; ++I)
		{
			Data[I * 4 + 0] = 255;
			Data[I * 4 + 1] = 255;
			Data[I * 4 + 2] = 255;
			Data[I * 4 + 3] = Alpha.IsValidIndex(I) ? Alpha[I] : 0;
		}
		Mip.BulkData.Unlock();
		Tex->UpdateResource();
		return Tex;
	}

	UTexture2D* Texture(const FString& Key, const FAshfallVectorArt& Art, FIntPoint Size, float StrokePx, bool bHalo, int32 AccentMode)
	{
		Size.X = FMath::Clamp(Size.X, 1, 2048);
		Size.Y = FMath::Clamp(Size.Y, 1, 2048);
		const FString CacheKey = FString::Printf(TEXT("%s|%dx%d|%.2f|%d|%d"), *Key, Size.X, Size.Y, StrokePx, bHalo ? 1 : 0, AccentMode);
		if (const TStrongObjectPtr<UTexture2D>* Found = Cache.Find(CacheKey))
		{
			return Found->Get();
		}
		if (Cache.Num() > 4000)
		{
			Cache.Reset();
		}
		TArray<uint8> Alpha;
		Rasterize(Art, Size.X, Size.Y, StrokePx, bHalo ? 1.f : 0.f, AccentMode == 1, AccentMode == 2, Alpha);
		UTexture2D* Tex = MakeAlphaTexture(Alpha, Size.X, Size.Y);
		Cache.Add(CacheKey, TStrongObjectPtr<UTexture2D>(Tex));
		return Tex;
	}

	namespace
	{
		UTexture2D* LoadBakedTexture(const FString& AssetName)
		{
			if (const TStrongObjectPtr<UTexture2D>* Found = BakedCache.Find(AssetName))
			{
				if (IsValid(Found->Get()))
				{
					return Found->Get();
				}
			}
			const FString ObjectPath = FString::Printf(TEXT("/Game/Ashfall/UI/Icons/%s.%s"), *AssetName, *AssetName);
			UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *ObjectPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (Tex)
			{
				BakedCache.Add(AssetName, TStrongObjectPtr<UTexture2D>(Tex));
				return Tex;
			}
			if (!MissingBakedWarned.Contains(AssetName))
			{
				MissingBakedWarned.Add(AssetName);
				UE_LOG(LogAshfallVector, Warning, TEXT("Missing pre-baked UI icon texture %s (run importer step `ui-icons`)."), *ObjectPath);
			}
			return nullptr;
		}
	}

	FString SanitizeAssetName(const FString& Name)
	{
		FString Out;
		Out.Reserve(Name.Len());
		for (TCHAR Ch : Name)
		{
			Out.AppendChar((FChar::IsAlnum(Ch) || Ch == TEXT('_')) ? Ch : TEXT('_'));
		}
		return Out;
	}

	UTexture2D* BakedIcon(const FString& Name, bool bHalo, float StrokePx)
	{
		if (Name.IsEmpty())
		{
			return nullptr;
		}
		const FString Stem = SanitizeAssetName(Name);
		FString AssetName = FString::Printf(TEXT("T_Icon_%s"), *Stem);
		if (bHalo)
		{
			AssetName += TEXT("_Halo");
		}
		else if (Name == TEXT("vitals-figure"))
		{
			if (StrokePx > 2.5f)
			{
				AssetName += TEXT("_Glow");
			}
			else if (StrokePx < 1.45f)
			{
				AssetName += TEXT("_Thin");
			}
		}
		return LoadBakedTexture(AssetName);
	}

	UTexture2D* BakedWordmark(bool bAccent)
	{
		return LoadBakedTexture(bAccent ? TEXT("T_Wordmark_Accent") : TEXT("T_Wordmark_Base"));
	}

	int32 RuntimeRasterizeCount()
	{
		return RasterizeCallCount;
	}

	int32 RuntimeJsonLoadCount()
	{
		return JsonLoadCallCount;
	}
}
