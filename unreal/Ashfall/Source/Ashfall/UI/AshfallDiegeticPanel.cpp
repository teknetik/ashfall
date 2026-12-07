#include "UI/AshfallDiegeticPanel.h"

#include "Blueprint/WidgetTree.h"
#include "Components/RetainerBox.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallDiegeticPanel)

namespace
{
	FString ExtractPackageName(const FString& ObjectOrPackagePath)
	{
		FString Package = ObjectOrPackagePath;
		int32 DotIndex = INDEX_NONE;
		if (Package.FindChar(TEXT('.'), DotIndex))
		{
			Package.LeftInline(DotIndex);
		}
		return Package;
	}

	UMaterialInterface* SafeLoadUiMaterial(const FString& ObjectPath)
	{
		if (ObjectPath.IsEmpty())
		{
			return nullptr;
		}
		const FString PackageName = ExtractPackageName(ObjectPath);
		if (!FPackageName::IsValidLongPackageName(PackageName) || !FPackageName::DoesPackageExist(PackageName))
		{
			return nullptr;
		}
		return LoadObject<UMaterialInterface>(nullptr, *ObjectPath, nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
}

FString FAshfallDiegeticConfig::FormatSummary(bool bMaterialLoaded, bool bRetainerActive) const
{
	return FString::Printf(
		TEXT("DiegeticPanel[mode=%s mat=%s intensity=%.2f scan=%.2f vig=%.2f glitch=%.2f tint=%.2f]"),
		bRetainerActive ? TEXT("Retained") : TEXT("PassThrough"),
		bMaterialLoaded ? TEXT("Loaded") : TEXT("Fallback"),
		FMath::Clamp(Intensity, 0.f, 1.f),
		EffectiveScanlineOpacity(),
		EffectiveVignetteStrength(),
		EffectiveGlitchAmount(),
		EffectiveTintAlpha());
}

UAshfallDiegeticPanel::UAshfallDiegeticPanel(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	SetIsFocusable(false);
}

void UAshfallDiegeticPanel::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	EnsureRetainerBox();
	if (!bAttemptedMaterialLoad)
	{
		TryLoadEffectMaterial();
	}
	ApplyMaterialState();
}

TSharedRef<SWidget> UAshfallDiegeticPanel::RebuildWidget()
{
	EnsureRetainerBox();
	TSharedRef<SWidget> RootSlate = Super::RebuildWidget();
	ApplyMaterialState();
	return RootSlate;
}

void UAshfallDiegeticPanel::SynchronizeProperties()
{
	Super::SynchronizeProperties();
	EnsureRetainerBox();
	ApplyMaterialState();
}

void UAshfallDiegeticPanel::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	AdvanceGlitchTimer(InDeltaTime);
}

void UAshfallDiegeticPanel::AdvanceGlitchTimer(float InDeltaTime)
{
	if (GlitchRemainingSeconds > 0.f)
	{
		GlitchRemainingSeconds = FMath::Max(0.f, GlitchRemainingSeconds - FMath::Max(0.f, InDeltaTime));
		if (GlitchTotalDurationSeconds > KINDA_SMALL_NUMBER)
		{
			Config.GlitchPulse = FMath::Clamp(GlitchPeakAmount * (GlitchRemainingSeconds / GlitchTotalDurationSeconds), 0.f, 1.f);
		}
		else
		{
			Config.GlitchPulse = 0.f;
		}
		ApplyMaterialParameters();
		if (RetainerBox && RetainerBox->IsRetainRendering())
		{
			RetainerBox->RequestRender();
		}
	}
}

void UAshfallDiegeticPanel::EnsureRetainerBox()
{
	if (!WidgetTree)
	{
		WidgetTree = NewObject<UWidgetTree>(this, TEXT("WidgetTree"), RF_Transient);
	}
	if (!RetainerBox)
	{
		RetainerBox = WidgetTree->ConstructWidget<URetainerBox>(URetainerBox::StaticClass(), TEXT("DiegeticRetainerBox"));
		if (RetainerBox)
		{
			RetainerBox->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
			RetainerBox->SetTextureParameter(FName(RetainerTextureParam));
			RetainerBox->SetRenderingPhase(0, 1);
			RetainerBox->SetRetainRendering(false);
		}
	}
	if (RetainerBox && !WidgetTree->RootWidget)
	{
		WidgetTree->RootWidget = RetainerBox;
	}
}

bool UAshfallDiegeticPanel::TryLoadEffectMaterial(const FString& OverridePath)
{
	bAttemptedMaterialLoad = true;
	EnsureRetainerBox();

	UMaterialInterface* Loaded = nullptr;
	if (!OverridePath.IsEmpty())
	{
		Loaded = SafeLoadUiMaterial(OverridePath);
	}
	else
	{
		Loaded = SafeLoadUiMaterial(MaterialInstancePath);
		if (!Loaded)
		{
			Loaded = SafeLoadUiMaterial(MasterMaterialPath);
		}
	}

	EffectMaterialAsset = Loaded;
	ApplyMaterialState();
	return EffectMaterialAsset != nullptr;
}

void UAshfallDiegeticPanel::SetDiegeticIntensity(float InIntensity)
{
	Config.Intensity = FMath::Clamp(InIntensity, 0.f, 1.f);
	EnsureRetainerBox();
	ApplyMaterialState();
}

void UAshfallDiegeticPanel::SetGlitchPulse(float InGlitchAmount, float InDurationSeconds)
{
	const float ClampedAmount = FMath::Clamp(InGlitchAmount, 0.f, 1.f);
	Config.GlitchPulse = ClampedAmount;
	GlitchPeakAmount = ClampedAmount;
	if (ClampedAmount <= KINDA_SMALL_NUMBER || InDurationSeconds <= 0.f)
	{
		GlitchTotalDurationSeconds = 0.f;
		GlitchRemainingSeconds = 0.f;
	}
	else
	{
		GlitchTotalDurationSeconds = InDurationSeconds;
		GlitchRemainingSeconds = InDurationSeconds;
	}

	EnsureRetainerBox();
	ApplyMaterialParameters();
	if (RetainerBox && RetainerBox->IsRetainRendering())
	{
		RetainerBox->RequestRender();
	}
}

void UAshfallDiegeticPanel::SetBaseParameters(float InScanlineOpacity, float InVignetteStrength, float InTintAlpha)
{
	Config.ScanlineOpacity = FMath::Clamp(InScanlineOpacity, 0.f, 1.f);
	Config.VignetteStrength = FMath::Clamp(InVignetteStrength, 0.f, 1.f);
	Config.TintAlpha = FMath::Clamp(InTintAlpha, 0.f, 1.f);
	EnsureRetainerBox();
	ApplyMaterialParameters();
	if (RetainerBox && RetainerBox->IsRetainRendering())
	{
		RetainerBox->RequestRender();
	}
}

void UAshfallDiegeticPanel::SetRetainedEffectEnabled(bool bInEnabled)
{
	Config.bRetainRendering = bInEnabled;
	EnsureRetainerBox();
	ApplyMaterialState();
}

void UAshfallDiegeticPanel::SetWrappedContent(UWidget* InContent)
{
	EnsureRetainerBox();
	if (!RetainerBox || InContent == this || InContent == RetainerBox)
	{
		return;
	}
	RetainerBox->SetContent(InContent);
	ApplyMaterialState();
}

UWidget* UAshfallDiegeticPanel::GetWrappedContent() const
{
	return RetainerBox ? RetainerBox->GetContent() : nullptr;
}

UMaterialInstanceDynamic* UAshfallDiegeticPanel::GetDynamicEffectMaterial() const
{
	return RetainerBox ? RetainerBox->GetEffectMaterial() : nullptr;
}

bool UAshfallDiegeticPanel::IsRetainerEffectActive() const
{
	return RetainerBox != nullptr
		&& EffectMaterialAsset != nullptr
		&& Config.bRetainRendering
		&& Config.Intensity > KINDA_SMALL_NUMBER
		&& RetainerBox->IsRetainRendering();
}

FString UAshfallDiegeticPanel::FormatConfigSummary() const
{
	return Config.FormatSummary(EffectMaterialAsset != nullptr, IsRetainerEffectActive());
}

void UAshfallDiegeticPanel::ApplyMaterialState()
{
	if (!RetainerBox)
	{
		return;
	}

	const bool bShouldRetain = (EffectMaterialAsset != nullptr)
		&& Config.bRetainRendering
		&& (Config.Intensity > KINDA_SMALL_NUMBER);

	if (bShouldRetain)
	{
		RetainerBox->SetTextureParameter(FName(RetainerTextureParam));
		RetainerBox->SetEffectMaterial(EffectMaterialAsset);
		RetainerBox->SetRetainRendering(true);
		ApplyMaterialParameters();
		RetainerBox->RequestRender();
	}
	else
	{
		// Degrade cleanly to pass-through so child layout rects and Slate rendering incur zero overhead.
		RetainerBox->SetRetainRendering(false);
		RetainerBox->SetEffectMaterial(nullptr);
	}
}

void UAshfallDiegeticPanel::ApplyMaterialParameters()
{
	UMaterialInstanceDynamic* Mid = GetDynamicEffectMaterial();
	if (!Mid)
	{
		return;
	}
	Mid->SetScalarParameterValue(TEXT("ScanlineOpacity"), Config.EffectiveScanlineOpacity());
	Mid->SetScalarParameterValue(TEXT("VignetteStrength"), Config.EffectiveVignetteStrength());
	Mid->SetScalarParameterValue(TEXT("GlitchAmount"), Config.EffectiveGlitchAmount());
	Mid->SetScalarParameterValue(TEXT("TintAlpha"), Config.EffectiveTintAlpha());
}
