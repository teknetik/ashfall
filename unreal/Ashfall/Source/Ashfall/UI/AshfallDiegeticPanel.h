// UMG RetainerBox wrapper for Ashfall's diegetic glass shader (CRT scanlines, amber-cyan edge vignette,
// micro-glitch pulse). Degrades cleanly to zero-overhead pass-through when M_UI_DiegeticGlass is absent
// (e.g. headless -nullrhi tests) and preserves exact child layout geometry and hit-testing.
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "AshfallDiegeticPanel.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class URetainerBox;
class UWidget;

/** Pure configuration and parameter-scaling model for UAshfallDiegeticPanel. */
struct ASHFALL_API FAshfallDiegeticConfig
{
	static constexpr float DefaultIntensity = 1.0f;
	static constexpr float DefaultScanlineOpacity = 0.06f;
	static constexpr float DefaultVignetteStrength = 0.18f;
	static constexpr float DefaultGlitchPulse = 0.0f;
	static constexpr float DefaultTintAlpha = 0.12f;

	float Intensity = DefaultIntensity;
	float ScanlineOpacity = DefaultScanlineOpacity;
	float VignetteStrength = DefaultVignetteStrength;
	float GlitchPulse = DefaultGlitchPulse;
	float TintAlpha = DefaultTintAlpha;
	bool bRetainRendering = true;

	float EffectiveScanlineOpacity() const
	{
		return FMath::Clamp(ScanlineOpacity * FMath::Clamp(Intensity, 0.f, 1.f), 0.f, 1.f);
	}

	float EffectiveVignetteStrength() const
	{
		return FMath::Clamp(VignetteStrength * FMath::Clamp(Intensity, 0.f, 1.f), 0.f, 1.f);
	}

	float EffectiveGlitchAmount() const
	{
		return FMath::Clamp(GlitchPulse, 0.f, 1.f);
	}

	float EffectiveTintAlpha() const
	{
		return FMath::Clamp(TintAlpha * FMath::Clamp(Intensity, 0.f, 1.f), 0.f, 1.f);
	}

	FString FormatSummary(bool bMaterialLoaded = false, bool bRetainerActive = false) const;
};

/**
 * UUserWidget / URetainerBox effect wrapper that applies M_UI_DiegeticGlass without altering
 * underlying widget IDs, focus order, or layout rects.
 */
UCLASS()
class ASHFALL_API UAshfallDiegeticPanel : public UUserWidget
{
	GENERATED_BODY()

public:
	static constexpr const TCHAR* MasterMaterialPath = TEXT("/Game/Ashfall/UI/Materials/M_UI_DiegeticGlass.M_UI_DiegeticGlass");
	static constexpr const TCHAR* MaterialInstancePath = TEXT("/Game/Ashfall/UI/Materials/MI_UI_DiegeticGlass.MI_UI_DiegeticGlass");
	static constexpr const TCHAR* RetainerTextureParam = TEXT("Texture");

	UAshfallDiegeticPanel(const FObjectInitializer& ObjectInitializer);

	/** Master intensity [0..1]; 0 disables retained effect rendering and passes child widgets straight through. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	void SetDiegeticIntensity(float InIntensity);

	/** Triggers a transient micro-glitch pulse [0..1] over InDurationSeconds (<= 0 holds until cleared). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	void SetGlitchPulse(float InGlitchAmount, float InDurationSeconds = 0.25f);

	/** Updates base material parameters (clamped to [0..1]) and pushes them to the active effect MID. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	void SetBaseParameters(float InScanlineOpacity, float InVignetteStrength, float InTintAlpha);

	/** Toggles retained rendering; when disabled or material-less, acts as a pure Slate pass-through. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	void SetRetainedEffectEnabled(bool bInEnabled);

	/** Returns a deterministic diagnostic summary of the current diegetic panel configuration. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	FString FormatConfigSummary() const;

	/** Wraps InContent inside the internal URetainerBox with zero padding and fill alignment. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	void SetWrappedContent(UWidget* InContent);

	/** Returns the wrapped child widget, if any. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|UI|Diegetic")
	UWidget* GetWrappedContent() const;

	/** Safely loads MI_UI_DiegeticGlass or M_UI_DiegeticGlass (or OverridePath); returns false cleanly when missing. */
	bool TryLoadEffectMaterial(const FString& OverridePath = FString());

	/** Advances the transient glitch pulse decay timer (called by NativeTick; exposed for deterministic tests). */
	void AdvanceGlitchTimer(float InDeltaTime);

	URetainerBox* GetRetainerBox() const { return RetainerBox; }
	UMaterialInstanceDynamic* GetDynamicEffectMaterial() const;
	bool HasLoadedEffectMaterial() const { return EffectMaterialAsset != nullptr; }
	bool IsRetainerEffectActive() const;
	const FAshfallDiegeticConfig& GetConfig() const { return Config; }

protected:
	virtual void NativeOnInitialized() override;
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void SynchronizeProperties() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void EnsureRetainerBox();
	void ApplyMaterialState();
	void ApplyMaterialParameters();

	UPROPERTY(Transient)
	TObjectPtr<URetainerBox> RetainerBox;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> EffectMaterialAsset;

	FAshfallDiegeticConfig Config;
	bool bAttemptedMaterialLoad = false;
	float GlitchPeakAmount = 0.f;
	float GlitchTotalDurationSeconds = 0.f;
	float GlitchRemainingSeconds = 0.f;
};
