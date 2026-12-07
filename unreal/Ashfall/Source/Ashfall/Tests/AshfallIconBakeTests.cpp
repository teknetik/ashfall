// Pre-baked UI icon and wordmark tests (no world, no GPU). Verifies all 129 icons.json icons + wordmark
// load directly as cooked/imported UTexture2D assets from /Game/Ashfall/UI/Icons/ with zero runtime SVG
// parsing or CPU rasterization. Names Ashfall.Ui.*.
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/AshfallDraw.h"
#include "UI/AshfallVector.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace AshfallIconBakeTests
{
	inline constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	bool ReadIconNamesFromDisk(TArray<FString>& OutNames)
	{
		FString Text;
		const FString Path = FPaths::ProjectContentDir() / TEXT("Ashfall/Data/Json/UI/icons.json");
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			return false;
		}
		TSharedPtr<FJsonObject> Root;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
		{
			return false;
		}
		OutNames.Reserve(Root->Values.Num());
		for (const auto& Entry : Root->Values)
		{
			OutNames.Add(FString(Entry.Key));
		}
		OutNames.Sort();
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiPrebakedIconsLoad, "Ashfall.Ui.PrebakedIconsAndWordmarkLoadWithoutRasterization", AshfallIconBakeTests::Flags)
bool FAshfallUiPrebakedIconsLoad::RunTest(const FString& Parameters)
{
	TArray<FString> Names;
	if (!TestTrue(TEXT("icons.json readable for manifest cross-check"), AshfallIconBakeTests::ReadIconNamesFromDisk(Names)))
	{
		return false;
	}
	TestEqual(TEXT("icons.json has 129 icons"), Names.Num(), 129);

	const int32 RasterBefore = AshfallVector::RuntimeRasterizeCount();
	const int32 JsonBefore = AshfallVector::RuntimeJsonLoadCount();

	int32 MissingBase = 0;
	int32 MissingHalo = 0;
	int32 BadSettings = 0;

	auto CheckTextureProps = [&](UTexture2D* Tex, int32 ExpectedW, int32 ExpectedH)
	{
		if (!Tex)
		{
			return false;
		}
		const FIntPoint Imported = Tex->GetImportedSize();
		bool bOk = !Tex->HasAnyFlags(RF_Transient)
			&& Tex->LODGroup == TEXTUREGROUP_UI
			&& Tex->SRGB
			&& Tex->NeverStream
			&& Imported.X == ExpectedW
			&& Imported.Y == ExpectedH
			&& (Tex->GetSizeX() == 0 || (Tex->GetSizeX() == ExpectedW && Tex->GetSizeY() == ExpectedH));
#if WITH_EDITORONLY_DATA
		bOk = bOk && Tex->MipGenSettings == TMGS_NoMipmaps;
#endif
		return bOk;
	};

	for (const FString& Name : Names)
	{
		UTexture2D* Base = AshfallVector::BakedIcon(Name, false);
		UTexture2D* Halo = AshfallVector::BakedIcon(Name, true);
		if (!Base)
		{
			++MissingBase;
			AddError(FString::Printf(TEXT("Missing baked base texture for icon '%s'"), *Name));
		}
		else if (!CheckTextureProps(Base, 128, 128))
		{
			++BadSettings;
			const FIntPoint Imp = Base->GetImportedSize();
			AddError(FString::Printf(TEXT("Bad texture settings on base icon '%s' (%dx%d, LOD=%d, SRGB=%d)"),
				*Name, Imp.X, Imp.Y, static_cast<int32>(Base->LODGroup), Base->SRGB ? 1 : 0));
		}

		if (!Halo)
		{
			++MissingHalo;
			AddError(FString::Printf(TEXT("Missing baked halo texture for icon '%s'"), *Name));
		}
		else if (!CheckTextureProps(Halo, 128, 128))
		{
			++BadSettings;
			const FIntPoint Imp = Halo->GetImportedSize();
			AddError(FString::Printf(TEXT("Bad texture settings on halo icon '%s' (%dx%d, LOD=%d, SRGB=%d)"),
				*Name, Imp.X, Imp.Y, static_cast<int32>(Halo->LODGroup), Halo->SRGB ? 1 : 0));
		}
	}

	TestEqual(TEXT("all 129 baked base icons exist"), MissingBase, 0);
	TestEqual(TEXT("all 129 baked halo icons exist"), MissingHalo, 0);
	TestEqual(TEXT("all baked icons have UI group, NoMipmaps, SRGB=true, 128x128"), BadSettings, 0);

	UTexture2D* VitalsBase = AshfallVector::BakedIcon(TEXT("vitals-figure"), false, 1.5f);
	UTexture2D* VitalsThin = AshfallVector::BakedIcon(TEXT("vitals-figure"), false, 1.2f);
	UTexture2D* VitalsGlow = AshfallVector::BakedIcon(TEXT("vitals-figure"), false, 3.6f);
	TestTrue(TEXT("vitals-figure thin 256x256 baked texture loads"), CheckTextureProps(VitalsThin, 256, 256) && VitalsThin != VitalsBase);
	TestTrue(TEXT("vitals-figure glow 256x256 baked texture loads"), CheckTextureProps(VitalsGlow, 256, 256) && VitalsGlow != VitalsBase && VitalsGlow != VitalsThin);

	UTexture2D* WmBase = AshfallVector::BakedWordmark(false);
	UTexture2D* WmAccent = AshfallVector::BakedWordmark(true);
	TestTrue(TEXT("wordmark base 1298x144 baked texture loads"), CheckTextureProps(WmBase, 1298, 144));
	TestTrue(TEXT("wordmark accent 1298x144 baked texture loads"), CheckTextureProps(WmAccent, 1298, 144) && WmAccent != WmBase);

	UTexture2D* DualSenseTex = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ashfall/UI/Textures/T_DualSenseController.T_DualSenseController"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	TestTrue(TEXT("DualSense controller 1200x800 baked texture loads"), CheckTextureProps(DualSenseTex, 1200, 800));

	TestEqual(TEXT("zero runtime CPU rasterizations during baked icon loading"), AshfallVector::RuntimeRasterizeCount(), RasterBefore);
	TestEqual(TEXT("zero runtime SVG JSON loads during baked icon loading"), AshfallVector::RuntimeJsonLoadCount(), JsonBefore);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiDrawUsesBakedPathOnly, "Ashfall.Ui.DrawIconAndWordmarkUseBakedPathOnly", AshfallIconBakeTests::Flags)
bool FAshfallUiDrawUsesBakedPathOnly::RunTest(const FString& Parameters)
{
	const int32 RasterBefore = AshfallVector::RuntimeRasterizeCount();
	const int32 JsonBefore = AshfallVector::RuntimeJsonLoadCount();

	FSlateWindowElementList Elements(nullptr);
	const FGeometry Geo;
	AshfallDraw::FCtx Ctx(Elements, 0, Geo, 1.f);

	AshfallDraw::Icon(Ctx, TEXT("inventory"), FVector2f(0.f, 0.f), FVector2f(24.f, 24.f), FLinearColor::White, false);
	AshfallDraw::Icon(Ctx, TEXT("warning"), FVector2f(30.f, 0.f), FVector2f(20.f, 20.f), FLinearColor::White, true);
	AshfallDraw::Icon(Ctx, TEXT("vitals-figure"), FVector2f(0.f, 40.f), FVector2f(200.f, 200.f), FLinearColor::White, false, 3.6f);
	AshfallDraw::Icon(Ctx, TEXT("vitals-figure"), FVector2f(0.f, 40.f), FVector2f(200.f, 200.f), FLinearColor::White, false, 1.2f);
	AshfallDraw::Wordmark(Ctx, FVector2f(0.f, 260.f), FVector2f(290.f, 26.f), FLinearColor::White, FLinearColor::Yellow);
	AshfallDraw::Wordmark(Ctx, FVector2f(0.f, 300.f), FVector2f(140.f, 16.f), FLinearColor::White, FLinearColor::Yellow);

	const int32 BoxCount = Elements.GetUncachedDrawElements().Get<static_cast<uint8>(EElementType::ET_Box)>().Num();
	// Expected boxes: 1 (inventory) + 2 (warning + halo) + 1 (vitals glow) + 1 (vitals thin) + 2 (large wordmark) + 1 (small wordmark) = 8
	TestEqual(TEXT("AshfallDraw emitted all 8 Slate box elements from pre-baked textures"), BoxCount, 8);
	TestEqual(TEXT("AshfallDraw::Icon/Wordmark triggered zero runtime rasterizations"), AshfallVector::RuntimeRasterizeCount(), RasterBefore);
	TestEqual(TEXT("AshfallDraw::Icon/Wordmark triggered zero runtime JSON parses"), AshfallVector::RuntimeJsonLoadCount(), JsonBefore);
	return true;
}

#endif
