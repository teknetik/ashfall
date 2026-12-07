// Automation tests for Section 3.1 + Wave 4 Niagara GPU systems, fire/ember/smoke buoyancy vs. wind lean, and CombatFx integration.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatFx.h"
#include "Effects/AshfallNiagaraTools.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "UI/AshfallSettings.h"
#include "UObject/Package.h"
#include "Weather/AshfallWeatherModel.h"

namespace AshfallNiagaraTestsLocal
{
	const TCHAR* const ExpectedSystems[] = {
		AshfallNiagara::AmbientDustPath,
		AshfallNiagara::CookfireFlamesPath,
		AshfallNiagara::CookfireSmokePath,
		AshfallNiagara::CookfireEmbersPath,
		AshfallNiagara::CombatMuzzlePath,
		AshfallNiagara::CombatImpactPath,
		AshfallNiagara::BoltRibbonPath,
	};

	bool HasUserParameter(UNiagaraSystem* Sys, const FName Name)
	{
		if (!Sys)
		{
			return false;
		}
		const FString Wanted = Name.ToString();
		FString ShortWanted = Wanted;
		ShortWanted.RemoveFromStart(TEXT("User."));
		for (const FNiagaraUserParameterInfo& Info : UNiagaraFunctionLibrary::GetAllUserParameters(Sys))
		{
			const FString Got = Info.ParameterName.ToString();
			if (Got == Wanted || Got == ShortWanted)
			{
				return true;
			}
		}
		return false;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallNiagaraAssetsTest,
	"Ashfall.Effects.Niagara.SystemsExistAndExposeWeatherParameters",
	AshfallTests::Flags)
bool FAshfallNiagaraAssetsTest::RunTest(const FString&)
{
	using namespace AshfallNiagaraTestsLocal;
	for (const TCHAR* Path : ExpectedSystems)
	{
		UNiagaraSystem* Sys = AshfallNiagara::LoadSystem(Path);
		if (!TestNotNull(FString::Printf(TEXT("load %s"), Path), Sys))
		{
			continue;
		}
		TestTrue(FString::Printf(TEXT("%s valid"), Path), Sys->IsValid());
		TestTrue(FString::Printf(TEXT("%s exposes User.WindVector"), Path), HasUserParameter(Sys, AshfallNiagara::ParamWindVector));
		TestTrue(FString::Printf(TEXT("%s exposes User.Visibility"), Path), HasUserParameter(Sys, AshfallNiagara::ParamVisibility));
		TestTrue(FString::Printf(TEXT("%s exposes User.Intensity"), Path), HasUserParameter(Sys, AshfallNiagara::ParamIntensity));
		TestTrue(FString::Printf(TEXT("%s exposes User.Color"), Path), HasUserParameter(Sys, AshfallNiagara::ParamColor));
		TestTrue(FString::Printf(TEXT("%s uses fixed GPU bounds"), Path), Sys->bFixedBounds != 0);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallNiagaraBuoyancyAndWindClampTest,
	"Ashfall.Effects.Niagara.ComputeEmitterVelocityKeepsVerticalBuoyancyAndClampsWind",
	AshfallTests::Flags)
bool FAshfallNiagaraBuoyancyAndWindClampTest::RunTest(const FString&)
{
	using namespace AshfallNiagara;

	// Verify emitter role classification across Barrel fire, Cookfire (even under windborneDust), steam, and dust.
	TestEqual(TEXT("Barrel flames -> Flames"), ClassifyAmbientEmitter(TEXT("Barrel flames")), EEmitterRole::Flames);
	TestEqual(TEXT("Cookfire flames -> Flames"), ClassifyAmbientEmitter(TEXT("Cookfire flames")), EEmitterRole::Flames);
	TestEqual(TEXT("Barrel embers -> Embers"), ClassifyAmbientEmitter(TEXT("Barrel embers")), EEmitterRole::Embers);
	TestEqual(TEXT("Cookfire embers -> Embers"), ClassifyAmbientEmitter(TEXT("Cookfire embers")), EEmitterRole::Embers);
	TestEqual(TEXT("Cookfire smoke -> Smoke"), ClassifyAmbientEmitter(TEXT("Cookfire smoke")), EEmitterRole::Smoke);
	TestEqual(TEXT("Relief steam -> Smoke"), ClassifyAmbientEmitter(TEXT("Relief steam")), EEmitterRole::Smoke);
	TestEqual(TEXT("Exhaust haze -> Smoke"), ClassifyAmbientEmitter(TEXT("Exhaust haze")), EEmitterRole::Smoke);
	TestEqual(TEXT("Drifting plaza dust -> AmbientDust"), ClassifyAmbientEmitter(TEXT("Drifting plaza dust")), EEmitterRole::AmbientDust);
	TestEqual(TEXT("Blowing sand -> BlowingSand"), ClassifyAmbientEmitter(TEXT("Blowing sand"), true), EEmitterRole::BlowingSand);

	// Moderate 500 cm/s wind: flames lean <= 15 cm/s, embers <= 65 cm/s, smoke <= 110 cm/s, dust gets full 500 cm/s.
	const FVector ModerateWind(500.0, 0.0, 0.0);
	{
		const FVector FlameVel = ComputeEmitterVelocity(EEmitterRole::Flames, ModerateWind);
		TestTrue(TEXT("Flames rise vertically (45..70 cm/s)"), FlameVel.Z >= 45.0 && FlameVel.Z <= 70.0);
		TestEqual(TEXT("Flames 3% wind lean (15 cm/s)"), FlameVel.Size2D(), 15.0, 0.1);

		const FVector EmberVel = ComputeEmitterVelocity(EEmitterRole::Embers, ModerateWind);
		TestTrue(TEXT("Embers rise vertically (70..115 cm/s)"), EmberVel.Z >= 70.0 && EmberVel.Z <= 115.0);
		TestEqual(TEXT("Embers 10% wind drift (50 cm/s)"), EmberVel.Size2D(), 50.0, 0.1);

		const FVector SmokeVel = ComputeEmitterVelocity(EEmitterRole::Smoke, ModerateWind);
		TestTrue(TEXT("Smoke rises vertically (45..85 cm/s)"), SmokeVel.Z >= 45.0 && SmokeVel.Z <= 85.0);
		TestEqual(TEXT("Smoke 14% wind drift (70 cm/s)"), SmokeVel.Size2D(), 70.0, 0.1);

		const FVector DustVel = ComputeEmitterVelocity(EEmitterRole::AmbientDust, ModerateWind);
		TestTrue(TEXT("Ambient dust preserves full horizontal wind"), DustVel.Equals(ModerateWind, 0.1));
	}

	// Extreme storm wind (3000 cm/s): flames/embers/smoke strictly clamp horizontal drift and keep positive upward Z.
	const FVector StormWind(-2400.0, 1800.0, 0.0);
	{
		const FVector FlameStorm = ComputeEmitterVelocity(EEmitterRole::Flames, StormWind);
		TestTrue(TEXT("Storm flames still rise vertically"), FlameStorm.Z >= 45.0 && FlameStorm.Z <= 70.0);
		TestTrue(TEXT("Storm flames horizontal lean <= 15 cm/s"), FlameStorm.Size2D() <= 15.0 + 1e-3);
		TestTrue(TEXT("Storm flames stay predominantly vertical"), FlameStorm.Z > FlameStorm.Size2D() * 3.0);

		const FVector EmberStorm = ComputeEmitterVelocity(EEmitterRole::Embers, StormWind);
		TestTrue(TEXT("Storm embers still rise vertically"), EmberStorm.Z >= 70.0 && EmberStorm.Z <= 115.0);
		TestTrue(TEXT("Storm embers horizontal drift <= 65 cm/s"), EmberStorm.Size2D() <= 65.0 + 1e-3);
		TestTrue(TEXT("Storm embers Z exceeds horizontal drift"), EmberStorm.Z > EmberStorm.Size2D());

		const FVector SmokeStorm = ComputeEmitterVelocity(EEmitterRole::Smoke, StormWind);
		TestTrue(TEXT("Storm smoke still rises vertically"), SmokeStorm.Z >= 45.0 && SmokeStorm.Z <= 85.0);
		TestTrue(TEXT("Storm smoke horizontal drift <= 110 cm/s"), SmokeStorm.Size2D() <= 110.0 + 1e-3);

		const FVector SandStorm = ComputeEmitterVelocity(EEmitterRole::BlowingSand, StormWind);
		TestTrue(TEXT("Blowing sand preserves full storm wind"), SandStorm.Equals(StormWind, 0.1));
	}

	// Calm wind: flames, embers, and smoke still rise buoyantly with zero horizontal drift.
	{
		const FVector FlameCalm = ComputeEmitterVelocity(EEmitterRole::Flames, FVector::ZeroVector);
		TestTrue(TEXT("Calm flames rise vertically"), FlameCalm.Z > 40.0 && FlameCalm.Size2D() < 1e-3);
		const FVector EmberCalm = ComputeEmitterVelocity(EEmitterRole::Embers, FVector::ZeroVector);
		TestTrue(TEXT("Calm embers rise vertically"), EmberCalm.Z > 65.0 && EmberCalm.Size2D() < 1e-3);
		const FVector SmokeCalm = ComputeEmitterVelocity(EEmitterRole::Smoke, FVector::ZeroVector);
		TestTrue(TEXT("Calm smoke rises vertically"), SmokeCalm.Z > 40.0 && SmokeCalm.Size2D() < 1e-3);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallNiagaraWeatherDriveTest,
	"Ashfall.Effects.Niagara.WeatherConditionsFeedWindAndVisibilityIntoComponents",
	AshfallTests::Flags)
bool FAshfallNiagaraWeatherDriveTest::RunTest(const FString&)
{
	UNiagaraSystem* DustSys = AshfallNiagara::LoadSystem(AshfallNiagara::AmbientDustPath);
	if (!TestNotNull(TEXT("NS_AmbientDust loaded"), DustSys))
	{
		return false;
	}

	UNiagaraComponent* Comp = NewObject<UNiagaraComponent>(GetTransientPackage());
	Comp->SetAsset(DustSys);

	const bool bPrevReduced = FAshfallSettings::Get().bReducedMotion;
	FAshfallSettings::Get().bReducedMotion = false;

	// Publish front conditions in Unity space (+X east, +Z north) and verify Unreal cm/s conversion + visibility.
	FAshfallWeatherConditions::Publish(EAshfallWeatherKind::FrontPeak, 0.45f, FVector(8.0, 0.0, 2.0), 1.7f, 1.35f, 2.0f);
	AshfallNiagara::ApplyLiveWeather(Comp, nullptr, 1.8f);

	bool bValid = false;
	const FVector Wind = Comp->GetVariableVec3(AshfallNiagara::ParamWindVector, bValid);
	TestTrue(TEXT("User.WindVector set"), bValid);
	TestTrue(TEXT("Wind converted to Unreal cm/s (-X*100, Z*100, Y*100)"), Wind.Equals(FVector(-800.0, 200.0, 0.0), 1.0));

	const float Vis = Comp->GetVariableFloat(AshfallNiagara::ParamVisibility, bValid);
	TestTrue(TEXT("User.Visibility set"), bValid);
	TestEqual(TEXT("Visibility matches weather"), Vis, 0.45f, 1e-3f);

	const float Inten = Comp->GetVariableFloat(AshfallNiagara::ParamIntensity, bValid);
	TestTrue(TEXT("User.Intensity set"), bValid);
	TestEqual(TEXT("Intensity forwarded"), Inten, 1.8f, 1e-3f);

	// ApplyLiveWeather for Flames clamps horizontal wind lean and supplies upward Z even during front peak.
	AshfallNiagara::ApplyLiveWeather(Comp, nullptr, 1.0f, AshfallNiagara::EEmitterRole::Flames);
	const FVector FlameWind = Comp->GetVariableVec3(AshfallNiagara::ParamWindVector, bValid);
	TestTrue(TEXT("Flame User.WindVector set"), bValid);
	TestTrue(TEXT("Flame velocity rises upward"), FlameWind.Z >= 45.0);
	TestTrue(TEXT("Flame horizontal lean clamped <= 15 cm/s"), FlameWind.Size2D() <= 15.0 + 1e-3);

	// Reduced Motion holds ambient dust wind vector at zero.
	FAshfallSettings::Get().bReducedMotion = true;
	AshfallNiagara::ApplyLiveWeather(Comp, nullptr, 0.0f);
	const FVector ReducedWind = Comp->GetVariableVec3(AshfallNiagara::ParamWindVector, bValid);
	TestTrue(TEXT("Reduced Motion zeroes ambient wind vector"), ReducedWind.IsNearlyZero(0.1));

	FAshfallSettings::Get().bReducedMotion = bPrevReduced;
	FAshfallWeatherConditions::Clear();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallCombatNiagaraTest,
	"Ashfall.Combat.Niagara.CombatSystemsLoadAndBindParameters",
	AshfallTests::Flags)
bool FAshfallCombatNiagaraTest::RunTest(const FString&)
{
	UNiagaraSystem* Muzzle = AAshfallCombatFx::MuzzleSystem();
	UNiagaraSystem* Impact = AAshfallCombatFx::ImpactSystem();
	UNiagaraSystem* Bolt = AAshfallCombatFx::BoltRibbonSystem();

	if (!TestNotNull(TEXT("MuzzleSystem loads"), Muzzle)
		|| !TestNotNull(TEXT("ImpactSystem loads"), Impact)
		|| !TestNotNull(TEXT("BoltRibbonSystem loads"), Bolt))
	{
		return false;
	}

	TestTrue(TEXT("BoltRibbon exposes User.EndPoint"), AshfallNiagaraTestsLocal::HasUserParameter(Bolt, AshfallNiagara::ParamEndPoint));

	UNiagaraComponent* Comp = NewObject<UNiagaraComponent>(GetTransientPackage());
	Comp->SetAsset(Bolt);
	Comp->SetVariableVec3(AshfallNiagara::ParamEndPoint, FVector(1200.0, 0.0, 0.0));
	Comp->SetVariableFloat(AshfallNiagara::ParamSize, 2.5f);
	Comp->SetVariableLinearColor(AshfallNiagara::ParamColor, FLinearColor(0.4f, 2.7f, 2.85f, 1.f));

	bool bValid = false;
	const FVector End = Comp->GetVariableVec3(AshfallNiagara::ParamEndPoint, bValid);
	TestTrue(TEXT("User.EndPoint bound"), bValid);
	TestTrue(TEXT("User.EndPoint value matches"), End.Equals(FVector(1200.0, 0.0, 0.0), 1.0));
	return true;
}

#endif
