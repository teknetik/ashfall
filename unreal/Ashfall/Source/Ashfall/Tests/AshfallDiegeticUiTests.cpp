// Automation tests for UAshfallDiegeticPanel and FAshfallDiegeticConfig (no world, no GPU, -nullrhi safe).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Blueprint/WidgetTree.h"
#include "Components/RetainerBox.h"
#include "Components/SizeBox.h"
#include "Framework/Application/SlateApplication.h"
#include "UI/AshfallDiegeticPanel.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallUiSubsystem.h"
#include "UObject/Package.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDiegeticConfigTest,
	"Ashfall.Diegetic.ConfigClampsAndFormatsSummary",
	AshfallTests::Flags)
bool FAshfallDiegeticConfigTest::RunTest(const FString&)
{
	FAshfallDiegeticConfig Config;
	TestEqual(TEXT("Default intensity"), Config.Intensity, 1.0f, 1e-4f);
	TestEqual(TEXT("Default effective scanline"), Config.EffectiveScanlineOpacity(), 0.06f, 1e-4f);
	TestEqual(TEXT("Default effective vignette"), Config.EffectiveVignetteStrength(), 0.18f, 1e-4f);
	TestEqual(TEXT("Default effective glitch"), Config.EffectiveGlitchAmount(), 0.0f, 1e-4f);
	TestEqual(TEXT("Default effective tint alpha"), Config.EffectiveTintAlpha(), 0.12f, 1e-4f);

	Config.Intensity = 0.5f;
	Config.GlitchPulse = 1.4f;
	TestEqual(TEXT("Half intensity scales scanline"), Config.EffectiveScanlineOpacity(), 0.03f, 1e-4f);
	TestEqual(TEXT("Half intensity scales vignette"), Config.EffectiveVignetteStrength(), 0.09f, 1e-4f);
	TestEqual(TEXT("Glitch clamps to 1.0"), Config.EffectiveGlitchAmount(), 1.0f, 1e-4f);
	TestEqual(TEXT("Half intensity scales tint alpha"), Config.EffectiveTintAlpha(), 0.06f, 1e-4f);

	Config.Intensity = -0.25f;
	TestEqual(TEXT("Negative intensity zeroes scanline"), Config.EffectiveScanlineOpacity(), 0.0f, 1e-4f);
	TestEqual(TEXT("Negative intensity zeroes vignette"), Config.EffectiveVignetteStrength(), 0.0f, 1e-4f);
	TestEqual(TEXT("Negative intensity zeroes tint"), Config.EffectiveTintAlpha(), 0.0f, 1e-4f);

	const FString Summary = Config.FormatSummary(false, false);
	TestTrue(TEXT("Summary reports PassThrough"), Summary.Contains(TEXT("mode=PassThrough")));
	TestTrue(TEXT("Summary reports Fallback"), Summary.Contains(TEXT("mat=Fallback")));
	TestTrue(TEXT("Summary reports glitch"), Summary.Contains(TEXT("glitch=1.00")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDiegeticPanelFallbackTest,
	"Ashfall.Diegetic.PanelDegradesCleanlyWithoutMaterial",
	AshfallTests::Flags)
bool FAshfallDiegeticPanelFallbackTest::RunTest(const FString&)
{
	UAshfallDiegeticPanel* Panel = NewObject<UAshfallDiegeticPanel>(GetTransientPackage(), NAME_None, RF_Transient);
	TestNotNull(TEXT("Panel constructed"), Panel);
	if (!Panel)
	{
		return false;
	}

	const bool bLoadedMissing = Panel->TryLoadEffectMaterial(TEXT("/Game/Ashfall/UI/Materials/M_DoesNotExist_Test.M_DoesNotExist_Test"));
	TestFalse(TEXT("Missing material returns false cleanly"), bLoadedMissing);
	TestFalse(TEXT("HasLoadedEffectMaterial false"), Panel->HasLoadedEffectMaterial());
	TestFalse(TEXT("Retainer effect inactive without material"), Panel->IsRetainerEffectActive());
	TestNotNull(TEXT("RetainerBox constructed"), Panel->GetRetainerBox());
	if (Panel->GetRetainerBox())
	{
		TestFalse(TEXT("RetainerBox falls back to pass-through"), Panel->GetRetainerBox()->IsRetainRendering());
	}

	Panel->SetDiegeticIntensity(0.75f);
	Panel->SetBaseParameters(0.08f, 0.24f, 0.16f);
	Panel->SetGlitchPulse(0.50f, 0.20f);

	TestEqual(TEXT("Intensity clamped/stored"), Panel->GetConfig().Intensity, 0.75f, 1e-4f);
	TestEqual(TEXT("Glitch pulse stored"), Panel->GetConfig().GlitchPulse, 0.50f, 1e-4f);
	TestFalse(TEXT("Still inactive without material"), Panel->IsRetainerEffectActive());

	const FString Summary = Panel->FormatConfigSummary();
	TestTrue(TEXT("Summary contains DiegeticPanel"), Summary.Contains(TEXT("DiegeticPanel[")));
	TestTrue(TEXT("Summary contains intensity=0.75"), Summary.Contains(TEXT("intensity=0.75")));
	TestTrue(TEXT("Summary contains glitch=0.50"), Summary.Contains(TEXT("glitch=0.50")));
	TestTrue(TEXT("Summary contains mat=Fallback"), Summary.Contains(TEXT("mat=Fallback")));

	// Verify tick decays glitch pulse smoothly even when no material/renderer is active.
	Panel->AdvanceGlitchTimer(0.10f);
	TestEqual(TEXT("Glitch decays to half after 0.10s of 0.20s"), Panel->GetConfig().GlitchPulse, 0.25f, 1e-3f);
	Panel->AdvanceGlitchTimer(0.20f);
	TestEqual(TEXT("Glitch decays to 0 after duration elapses"), Panel->GetConfig().GlitchPulse, 0.0f, 1e-4f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDiegeticPanelGeometryTest,
	"Ashfall.Diegetic.PanelPreservesGeometryAndTransparency",
	AshfallTests::Flags)
bool FAshfallDiegeticPanelGeometryTest::RunTest(const FString&)
{
	UAshfallDiegeticPanel* Panel = NewObject<UAshfallDiegeticPanel>(GetTransientPackage(), NAME_None, RF_Transient);
	TestNotNull(TEXT("Panel constructed"), Panel);
	if (!Panel)
	{
		return false;
	}

	TestTrue(TEXT("Panel is SelfHitTestInvisible"), Panel->GetVisibility() == ESlateVisibility::SelfHitTestInvisible);
	TestFalse(TEXT("Panel is not focusable"), Panel->IsFocusable());

	Panel->SetDiegeticIntensity(0.0f);
	USizeBox* ChildBox = NewObject<USizeBox>(Panel, TEXT("TestChildSizeBox"), RF_Transient);
	ChildBox->SetWidthOverride(320.f);
	ChildBox->SetHeightOverride(180.f);
	Panel->SetWrappedContent(ChildBox);

	TestEqual(TEXT("Wrapped content matches child"), Panel->GetWrappedContent(), static_cast<UWidget*>(ChildBox));
	TestNotNull(TEXT("RetainerBox exists"), Panel->GetRetainerBox());
	if (Panel->GetRetainerBox())
	{
		TestTrue(TEXT("RetainerBox is SelfHitTestInvisible"),
			Panel->GetRetainerBox()->GetVisibility() == ESlateVisibility::SelfHitTestInvisible);
		TestFalse(TEXT("Zero intensity keeps RetainRendering disabled"),
			Panel->GetRetainerBox()->IsRetainRendering());
	}

	if (FSlateApplication::IsInitialized())
	{
		TSharedRef<SWidget> Slate = Panel->TakeWidget();
		Slate->SlatePrepass(1.0f);
		const FVector2D Desired = Slate->GetDesiredSize();
		TestEqual(TEXT("Preserves child desired width"), static_cast<float>(Desired.X), 320.f, 0.5f);
		TestEqual(TEXT("Preserves child desired height"), static_cast<float>(Desired.Y), 180.f, 0.5f);
	}

	// Clearing content is safe.
	Panel->SetWrappedContent(nullptr);
	TestNull(TEXT("Cleared wrapped content"), Panel->GetWrappedContent());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDiegeticEffectiveIntensityTest,
	"Ashfall.Diegetic.EffectiveIntensityRules",
	AshfallTests::Flags)
bool FAshfallDiegeticEffectiveIntensityTest::RunTest(const FString&)
{
	// Active gameplay keeps configured intensity (default 0.90).
	TestEqual(
		TEXT("Active gameplay preserves configured intensity"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(true, 0.90f, false, false),
		0.90f,
		1e-4f);

	// Start Menu, Reduced Motion, and disabled toggle all force 0.0.
	TestEqual(
		TEXT("Start menu forces 0 intensity"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(true, 0.90f, true, false),
		0.0f,
		1e-4f);
	TestEqual(
		TEXT("Reduced motion forces 0 intensity"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(true, 0.90f, false, true),
		0.0f,
		1e-4f);
	TestEqual(
		TEXT("Disabled toggle forces 0 intensity"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(false, 0.90f, false, false),
		0.0f,
		1e-4f);

	// Clamping bounds in active gameplay.
	TestEqual(
		TEXT("Intensity clamps high to 1.0"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(true, 1.50f, false, false),
		1.0f,
		1e-4f);
	TestEqual(
		TEXT("Intensity clamps low to 0.0"),
		UAshfallUiSubsystem::ComputeEffectiveDiegeticIntensity(true, -0.25f, false, false),
		0.0f,
		1e-4f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallDiegeticSubsystemControlTest,
	"Ashfall.Diegetic.SubsystemLiveControlAndGlitchApi",
	AshfallTests::Flags)
bool FAshfallDiegeticSubsystemControlTest::RunTest(const FString&)
{
	struct FScopedReducedMotion
	{
		bool Previous;
		explicit FScopedReducedMotion(bool bEnable)
			: Previous(FAshfallSettings::Get().bReducedMotion)
		{
			FAshfallSettings::Get().bReducedMotion = bEnable;
		}
		~FScopedReducedMotion()
		{
			FAshfallSettings::Get().bReducedMotion = Previous;
		}
	};

	FScopedReducedMotion ReducedGuard(false);

	UAshfallUiSubsystem* UiSub = NewObject<UAshfallUiSubsystem>(GetTransientPackage(), NAME_None, RF_Transient);
	UAshfallDiegeticPanel* Panel = NewObject<UAshfallDiegeticPanel>(GetTransientPackage(), NAME_None, RF_Transient);
	TestNotNull(TEXT("Transient UiSubsystem created"), UiSub);
	TestNotNull(TEXT("Transient DiegeticPanel created"), Panel);
	if (!UiSub || !Panel)
	{
		return false;
	}

	Panel->SetBaseParameters(
		UAshfallUiSubsystem::DefaultDiegeticScanlineOpacity,
		UAshfallUiSubsystem::DefaultDiegeticVignetteStrength,
		UAshfallUiSubsystem::DefaultDiegeticTintAlpha);
	UiSub->SetDiegeticHudPanelForTesting(Panel);

	// Active gameplay defaults.
	TestTrue(TEXT("Diegetic HUD defaults enabled"), UiSub->IsDiegeticHudEnabled());
	TestEqual(TEXT("Default configured intensity is 0.90"), UiSub->GetDiegeticHudIntensity(), 0.90f, 1e-4f);
	TestEqual(TEXT("Active gameplay panel intensity is 0.90"), Panel->GetConfig().Intensity, 0.90f, 1e-4f);
	TestEqual(TEXT("Effective intensity reports 0.90"), UiSub->GetEffectiveDiegeticHudIntensity(), 0.90f, 1e-4f);
	TestEqual(TEXT("Play scanline default"), Panel->GetConfig().ScanlineOpacity, 0.09f, 1e-4f);
	TestEqual(TEXT("Play vignette default"), Panel->GetConfig().VignetteStrength, 0.22f, 1e-4f);
	TestEqual(TEXT("Play tint alpha default"), Panel->GetConfig().TintAlpha, 0.14f, 1e-4f);

	// Notice / Anchor / SlateReader glitch pulse API + decay.
	UiSub->TriggerDiegeticGlitch(0.28f, 0.18f);
	TestEqual(TEXT("Notice glitch pulse applied"), Panel->GetConfig().GlitchPulse, 0.28f, 1e-4f);
	Panel->AdvanceGlitchTimer(0.09f);
	TestEqual(TEXT("Glitch pulse decays halfway"), Panel->GetConfig().GlitchPulse, 0.14f, 1e-3f);
	Panel->AdvanceGlitchTimer(0.10f);
	TestEqual(TEXT("Glitch pulse decays to zero"), Panel->GetConfig().GlitchPulse, 0.0f, 1e-4f);

	UiSub->TriggerDiegeticGlitch(0.35f, 0.20f);
	TestEqual(TEXT("Anchor/SlateReader glitch pulse applied"), Panel->GetConfig().GlitchPulse, 0.35f, 1e-4f);

	// Reduced motion zeroes effective intensity and suppresses/clears glitch pulses while preserving configured intensity.
	FAshfallSettings::Get().bReducedMotion = true;
	UiSub->RefreshDiegeticHudState();
	TestEqual(TEXT("Reduced motion zeroes panel intensity"), Panel->GetConfig().Intensity, 0.0f, 1e-4f);
	TestEqual(TEXT("Reduced motion clears active glitch"), Panel->GetConfig().GlitchPulse, 0.0f, 1e-4f);
	TestEqual(TEXT("Configured intensity preserved under reduced motion"), UiSub->GetDiegeticHudIntensity(), 0.90f, 1e-4f);

	UiSub->TriggerDiegeticGlitch(0.35f, 0.20f);
	TestEqual(TEXT("Reduced motion suppresses new glitch pulse"), Panel->GetConfig().GlitchPulse, 0.0f, 1e-4f);

	// Disabling reduced motion restores configured intensity.
	FAshfallSettings::Get().bReducedMotion = false;
	UiSub->RefreshDiegeticHudState();
	TestEqual(TEXT("Restoring motion restores panel intensity"), Panel->GetConfig().Intensity, 0.90f, 1e-4f);

	// Toggle off / on and intensity adjustment.
	UiSub->SetDiegeticHudEnabled(false);
	TestFalse(TEXT("Toggle off updates state"), UiSub->IsDiegeticHudEnabled());
	TestEqual(TEXT("Toggle off zeroes panel intensity"), Panel->GetConfig().Intensity, 0.0f, 1e-4f);
	UiSub->TriggerDiegeticGlitch(0.35f, 0.20f);
	TestEqual(TEXT("Disabled state suppresses glitch pulse"), Panel->GetConfig().GlitchPulse, 0.0f, 1e-4f);

	UiSub->SetDiegeticHudIntensity(0.60f);
	TestEqual(TEXT("Configured intensity updates while disabled"), UiSub->GetDiegeticHudIntensity(), 0.60f, 1e-4f);
	TestEqual(TEXT("Panel intensity stays 0 while disabled"), Panel->GetConfig().Intensity, 0.0f, 1e-4f);

	UiSub->SetDiegeticHudEnabled(true);
	TestEqual(TEXT("Re-enabling applies configured intensity"), Panel->GetConfig().Intensity, 0.60f, 1e-4f);
	return true;
}

#endif
