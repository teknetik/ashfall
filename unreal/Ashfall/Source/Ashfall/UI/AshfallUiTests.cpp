// Interface kit tests (no world, no GPU): icons and wordmark parse and rasterise, tokens match Tokens.uss, settings
// snapping and persistence, the font faces and interface cues load. Names Ashfall.Ui.*.
#include "CoreMinimal.h"
#include "Engine/Texture2D.h"
#include "Misc/AutomationTest.h"
#include "UI/AshfallFonts.h"
#include "UI/AshfallHudWidget.h"
#include "UI/AshfallInterfaceAudio.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallTokens.h"
#include "UI/AshfallVector.h"
#include "UI/AshfallWidgetBase.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace AshfallUiTests
{
	inline constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	int32 Sum(const TArray<uint8>& A) { int32 S = 0; for (uint8 V : A) { S += V; } return S; }
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiIconsParse, "Ashfall.Ui.IconsAllParseIntoDrawablePaths", AshfallUiTests::Flags)
bool FAshfallUiIconsParse::RunTest(const FString& Parameters)
{
	const TArray<FString> Names = AshfallVector::IconNames();
	TestEqual(TEXT("icons.json has the kit's 129 icons"), Names.Num(), 129);
	int32 Empty = 0;
	for (const FString& Name : Names)
	{
		const FAshfallVectorArt* Art = AshfallVector::Icon(Name);
		bool bAny = false;
		for (const FAshfallVectorPath& P : Art->Paths)
		{
			for (const TArray<FVector2f>& Poly : P.Polys)
			{
				bAny |= Poly.Num() >= 2;
				for (const FVector2f& V : Poly)
				{
					if (V.X < -1.f || V.Y < -1.f || V.X > 25.f || V.Y > 25.f)
					{
						AddError(FString::Printf(TEXT("%s: point (%.2f, %.2f) outside the 24-unit grid"), *Name, V.X, V.Y));
					}
				}
			}
		}
		Empty += bAny ? 0 : 1;
	}
	TestEqual(TEXT("every icon has a drawable path"), Empty, 0);
	TestNotNull(TEXT("vitals-figure exists"), AshfallVector::Icon(TEXT("vitals-figure")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiIconsRasterise, "Ashfall.Ui.IconsRasteriseCrispAtEverySize", AshfallUiTests::Flags)
bool FAshfallUiIconsRasterise::RunTest(const FString& Parameters)
{
	int32 Blank = 0;
	for (const FString& Name : AshfallVector::IconNames())
	{
		for (int32 Size : { 16, 22, 28, 64 })
		{
			TArray<uint8> A;
			AshfallVector::Rasterize(*AshfallVector::Icon(Name), Size, Size, 1.5f, 0.f, false, false, A);
			Blank += AshfallUiTests::Sum(A) > 0 ? 0 : 1;
		}
	}
	TestEqual(TEXT("no icon rasterises blank at 16, 22, 28 or 64 px"), Blank, 0);
	// A 1.5 px stroke stays about 1.5 px at 64 px (the kit keeps line weight, not scale).
	FAshfallVectorPath Line;
	AshfallVector::ParsePath(TEXT("M 2 12 L 22 12"), Line);
	Line.Width = 1.5f;
	FAshfallVectorArt Art;
	Art.Paths.Add(Line);
	TArray<uint8> A;
	AshfallVector::Rasterize(Art, 64, 64, 1.5f, 0.f, false, false, A);
	int32 Column = 0;
	for (int32 Y = 0; Y < 64; ++Y) { Column += A[Y * 64 + 32]; }
	TestTrue(TEXT("a 1.5-unit stroke covers about 1.5 px at 64 px"), FMath::Abs(Column / 255.f - 1.5f) < 0.35f);
	// The halo grows the shape.
	TArray<uint8> H;
	AshfallVector::Rasterize(Art, 64, 64, 1.5f, 1.f, false, false, H);
	TestTrue(TEXT("halo covers more than the line"), AshfallUiTests::Sum(H) > AshfallUiTests::Sum(A));
	// Even-odd fill leaves the hole empty.
	FAshfallVectorPath Ring;
	AshfallVector::ParsePath(TEXT("M 2 2 L 22 2 L 22 22 L 2 22 Z M 8 8 L 16 8 L 16 16 L 8 16 Z"), Ring);
	Ring.bFill = true;
	Ring.bEvenOdd = true;
	FAshfallVectorArt RingArt;
	RingArt.Paths.Add(Ring);
	TArray<uint8> R;
	AshfallVector::Rasterize(RingArt, 24, 24, 1.5f, 0.f, false, false, R);
	TestEqual(TEXT("even-odd hole is empty"), static_cast<int32>(R[12 * 24 + 12]), 0);
	TestEqual(TEXT("even-odd ring is filled"), static_cast<int32>(R[4 * 24 + 4]), 255);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiIconsCacheTwice, "Ashfall.Ui.IconsRasteriseTwiceThroughTheCache", AshfallUiTests::Flags)
bool FAshfallUiIconsCacheTwice::RunTest(const FString& Parameters)
{
	// Every icon (closed strokes included, the crash of 2 Dec 05:07) through the texture cache twice, plain and halo:
	// the second pass must hit the cache and return the same textures.
	int32 Missing = 0, Changed = 0;
	for (const FString& Name : AshfallVector::IconNames())
	{
		const FAshfallVectorArt& Art = *AshfallVector::Icon(Name);
		for (const bool bHalo : { false, true })
		{
			UTexture2D* A = AshfallVector::Texture(TEXT("test:") + Name, Art, FIntPoint(28, 28), 1.5f, bHalo);
			UTexture2D* B = AshfallVector::Texture(TEXT("test:") + Name, Art, FIntPoint(28, 28), 1.5f, bHalo);
			Missing += A ? 0 : 1;
			Changed += A == B ? 0 : 1;
		}
	}
	TestEqual(TEXT("every icon gives a texture"), Missing, 0);
	TestEqual(TEXT("the second pass comes from the cache"), Changed, 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiArcs, "Ashfall.Ui.ArcCommandsFlattenOntoTheirCircle", AshfallUiTests::Flags)
bool FAshfallUiArcs::RunTest(const FString& Parameters)
{
	FAshfallVectorPath P;
	AshfallVector::ParsePath(TEXT("M 2 12 A 10 10 0 0 1 22 12"), P);
	TestTrue(TEXT("arc flattened"), P.Polys.Num() == 1 && P.Polys[0].Num() > 4);
	bool bOnCircle = true;
	for (const FVector2f& V : P.Polys[0])
	{
		bOnCircle &= FMath::Abs(FVector2f::Distance(V, FVector2f(12.f, 12.f)) - 10.f) < 0.05f;
	}
	TestTrue(TEXT("every point on the radius-10 circle"), bOnCircle);
	TestTrue(TEXT("sweep 1 goes through the top (y < 12)"), P.Polys[0][P.Polys[0].Num() / 2].Y < 12.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiWordmark, "Ashfall.Ui.WordmarkHasLettersAndAccents", AshfallUiTests::Flags)
bool FAshfallUiWordmark::RunTest(const FString& Parameters)
{
	const FAshfallVectorArt* Art = AshfallVector::Wordmark();
	if (!TestNotNull(TEXT("wordmark.json loaded"), Art))
	{
		return false;
	}
	int32 Accents = 0;
	for (const FAshfallVectorPath& P : Art->Paths) { Accents += P.bAccent ? 1 : 0; }
	TestEqual(TEXT("two accent triangles"), Accents, 2);
	TestTrue(TEXT("viewBox 324.56 x 36"), FMath::IsNearlyEqual(Art->ViewBox.X, 324.56f, 0.01f) && FMath::IsNearlyEqual(Art->ViewBox.Y, 36.f));
	TArray<uint8> A, Acc;
	AshfallVector::Rasterize(*Art, 440, 49, 1.5f, 0.f, true, false, A);
	AshfallVector::Rasterize(*Art, 440, 49, 1.5f, 0.f, false, true, Acc);
	TestTrue(TEXT("letters and accents both draw"), AshfallUiTests::Sum(A) > 0 && AshfallUiTests::Sum(Acc) > 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiTokens, "Ashfall.Ui.TokensMatchTokensUss", AshfallUiTests::Flags)
bool FAshfallUiTokens::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("cyan #8CE6EC"), AshfallTokens::Palette::Cyan().ToFColor(true), FColor(0x8C, 0xE6, 0xEC));
	TestEqual(TEXT("amber #F2AA45"), AshfallTokens::Palette::Amber().ToFColor(true), FColor(0xF2, 0xAA, 0x45));
	TestEqual(TEXT("caption 10 px"), AshfallTokens::Type::Caption.Size, 10.f);
	TestEqual(TEXT("display 23 px"), AshfallTokens::Type::Display.Size, 23.f);
	TestEqual(TEXT("focus line 2.5"), AshfallTokens::Line::Focus, 2.5f);
	TestEqual(TEXT("notice-in 200 / 120 ms"), AshfallTokens::Motion::NoticeIn.Seconds, 0.2f);
	TestEqual(TEXT("notice-in reduced 120 ms"), AshfallTokens::Motion::NoticeIn.ReducedSeconds, 0.12f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiSettings, "Ashfall.Ui.SettingsSnapAndPersist", AshfallUiTests::Flags)
bool FAshfallUiSettings::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("118 snaps to 125"), FAshfallSettings::SnapScale(118, FIntPoint(1920, 1080)), 125);
	TestEqual(TEXT("93 snaps to 90 on a big window"), FAshfallSettings::SnapScale(93, FIntPoint(1920, 1080)), 90);
	TestEqual(TEXT("90 is raised to 100 under 1500 x 900"), FAshfallSettings::SnapScale(90, FIntPoint(1280, 720)), 100);
	FAshfallSettings& Live = FAshfallSettings::Get();
	const FAshfallSettings Before = Live;
	Live.Sensitivity = 1.75f;
	Live.bLargerText = !Before.bLargerText;
	Live.Mode = EAshfallInterfaceMode::Full;
	Live.Master = 0.25f;
	Live.Effects = 0.8f;
	Live.bMuted = false;
	Live.RenderScale = 73;
	Live.LumenQuality = 1;
	Live.EffectsQuality = 3;
	Live.FrameLimit = 90;
	TestTrue(TEXT("interface cue volume scales linearly with Effects, not Master^2"), FMath::IsNearlyEqual(Live.InterfaceVolume(), 0.8f, 0.001f));
	Live.bMuted = true;
	TestEqual(TEXT("interface cue volume is 0 when muted"), Live.InterfaceVolume(), 0.f);
	Live.bMuted = false;
	Live.Save();
	FAshfallSettings Read = FAshfallSettings::Defaults();
	Read.Load();
	TestEqual(TEXT("sensitivity persists"), Read.Sensitivity, 1.75f);
	TestEqual(TEXT("larger text persists"), Read.bLargerText, !Before.bLargerText);
	TestTrue(TEXT("interface mode persists"), Read.Mode == EAshfallInterfaceMode::Full);
	TestEqual(TEXT("TSR render scale persists"), Read.RenderScale, 73);
	TestEqual(TEXT("Lumen scalability persists"), Read.LumenQuality, 1);
	TestEqual(TEXT("Effects scalability persists"), Read.EffectsQuality, 3);
	TestEqual(TEXT("Frame limit persists"), Read.FrameLimit, 90);
	Live = Before;
	Live.Save();
	TestTrue(TEXT("music volume is wired"), FAshfallSettings::IsWired(TEXT("music-volume")));
	TestTrue(TEXT("camera shake is wired"), FAshfallSettings::IsWired(TEXT("camera-shake")));
	TestTrue(TEXT("bench guidance is wired"), FAshfallSettings::IsWired(TEXT("bench-guidance")));
	TestFalse(TEXT("minimap zoom is inert"), FAshfallSettings::IsWired(TEXT("minimap-zoom")));
	TestTrue(TEXT("master volume is wired"), FAshfallSettings::IsWired(TEXT("master-volume")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiAssets, "Ashfall.Ui.FontFacesAndInterfaceCuesLoad", AshfallUiTests::Flags)
bool FAshfallUiAssets::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("the four Sofia Sans faces load (importer step ui)"), AshfallFonts::AreLoaded());
	TestEqual(TEXT("every cue has its sound (49 interface + 4 legacy, variants counted once)"), AshfallInterfaceAudio::LoadedCount(), static_cast<int32>(EAshfallCue::Count));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiCommonInputGlyphs, "Ashfall.Ui.CommonInputDynamicPromptGlyphs", AshfallUiTests::Flags)
bool FAshfallUiCommonInputGlyphs::RunTest(const FString& Parameters)
{
	const TOptional<bool> Prev = UAshfallWidgetBase::TestGamepadOverride;
	UAshfallWidgetBase::TestGamepadOverride = false;
	TestFalse(TEXT("KBM mode reported when override is false"), UAshfallWidgetBase::IsGamepadActive());
	TestEqualSensitive(TEXT("KBM keeps Enter"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Enter"), false), FString(TEXT("Enter")));

	UAshfallWidgetBase::TestGamepadOverride = true;
	TestTrue(TEXT("Gamepad mode reported when override is true"), UAshfallWidgetBase::IsGamepadActive());
	TestEqualSensitive(TEXT("Enter -> A"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Enter"), true), FString(TEXT("A")));
	TestEqualSensitive(TEXT("Esc -> B"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Esc"), true), FString(TEXT("B")));
	TestEqualSensitive(TEXT("K -> X"), UAshfallWidgetBase::DisplayKeyCap(TEXT("K"), true), FString(TEXT("X")));
	TestEqualSensitive(TEXT("Tab -> Y"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Tab"), true), FString(TEXT("Y")));
	TestEqualSensitive(TEXT("Ctrl ← -> LB"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Ctrl ←"), true), FString(TEXT("LB")));
	TestEqualSensitive(TEXT("Ctrl → -> RB"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Ctrl →"), true), FString(TEXT("RB")));
	TestEqualSensitive(TEXT("Alt -> LT"), UAshfallWidgetBase::DisplayKeyCap(TEXT("Alt"), true), FString(TEXT("LT")));
	TestEqualSensitive(TEXT("F12 -> RT"), UAshfallWidgetBase::DisplayKeyCap(TEXT("F12"), true), FString(TEXT("RT")));
	UAshfallWidgetBase::TestGamepadOverride = Prev;

	const TOptional<bool> PrevDualSense = UAshfallWidgetBase::TestDualSenseOverride;
	UAshfallWidgetBase::TestDualSenseOverride = false;
	TestFalse(TEXT("DualSense detection returns false when override is false"), UAshfallWidgetBase::IsDualSenseConnected());
	UAshfallWidgetBase::TestDualSenseOverride = true;
	TestTrue(TEXT("DualSense detection returns true when override is true"), UAshfallWidgetBase::IsDualSenseConnected());
	UAshfallWidgetBase::TestDualSenseOverride = PrevDualSense;
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiHeroStatsAlwaysVisible, "Ashfall.Ui.HeroStatsAlwaysVisibleInAdaptiveMode", AshfallUiTests::Flags)
bool FAshfallUiHeroStatsAlwaysVisible::RunTest(const FString& Parameters)
{
	for (const EAshfallHudLayout ActiveLayout : { EAshfallHudLayout::Play, EAshfallHudLayout::Window, EAshfallHudLayout::Device })
	{
		TestEqual(TEXT("vitals stay visible after Adaptive quiet timeout"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GVitals, true, false, false, false, true), 1.f);
		TestEqual(TEXT("needs stay visible after Adaptive quiet timeout"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GNeeds, true, false, false, false, true), 1.f);
		TestEqual(TEXT("level stays visible after Adaptive quiet timeout"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GLevel, true, false, false, false, true), 1.f);
		TestEqual(TEXT("status stays visible after Adaptive quiet timeout"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GStatus, true, false, false, false, true), 1.f);
		TestEqual(TEXT("compass detail follows layout rule after Adaptive quiet timeout"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GCompassDetail, true, false, false, false, true),
			ActiveLayout == EAshfallHudLayout::Window ? 1.f : 0.f);
		TestEqual(TEXT("level stays hidden when character has no level"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GLevel, true, false, false, false, false), 0.f);
	}
	for (const EAshfallHudLayout InactiveLayout : { EAshfallHudLayout::Dialogue, EAshfallHudLayout::Station, EAshfallHudLayout::Hidden })
	{
		TestEqual(TEXT("status hides outside play/window/device"),
			UAshfallHudWidget::ComputeGroupTarget(InactiveLayout, UAshfallHudWidget::GStatus, false, true, true, true, true), 0.f);
		TestEqual(TEXT("vitals hide outside play/window/device"),
			UAshfallHudWidget::ComputeGroupTarget(InactiveLayout, UAshfallHudWidget::GVitals, false, true, true, true, true), 0.f);
		TestEqual(TEXT("needs hide outside play/window/device"),
			UAshfallHudWidget::ComputeGroupTarget(InactiveLayout, UAshfallHudWidget::GNeeds, false, true, true, true, true), 0.f);
		TestEqual(TEXT("level hides outside play/window/device"),
			UAshfallHudWidget::ComputeGroupTarget(InactiveLayout, UAshfallHudWidget::GLevel, false, true, true, true, true), 0.f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallUiVehicleHudVisibleWhileDriving, "Ashfall.Ui.VehicleHudVisibleWhileDriving", AshfallUiTests::Flags)
bool FAshfallUiVehicleHudVisibleWhileDriving::RunTest(const FString& Parameters)
{
	for (const EAshfallHudLayout ActiveLayout : { EAshfallHudLayout::Play, EAshfallHudLayout::Window })
	{
		TestEqual(TEXT("vehicle HUD stays visible while driving even in Adaptive quiet state"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GVehicle, true, false, false, false, true, true), 1.f);
		TestEqual(TEXT("vehicle HUD hides on foot"),
			UAshfallHudWidget::ComputeGroupTarget(ActiveLayout, UAshfallHudWidget::GVehicle, false, true, true, false, true, false), 0.f);
	}
	for (const EAshfallHudLayout OtherLayout : { EAshfallHudLayout::Dialogue, EAshfallHudLayout::Station, EAshfallHudLayout::Device, EAshfallHudLayout::Hidden })
	{
		TestEqual(TEXT("vehicle HUD hides outside play/window"),
			UAshfallHudWidget::ComputeGroupTarget(OtherLayout, UAshfallHudWidget::GVehicle, false, true, true, true, true, true), 0.f);
	}
	return true;
}

#endif
