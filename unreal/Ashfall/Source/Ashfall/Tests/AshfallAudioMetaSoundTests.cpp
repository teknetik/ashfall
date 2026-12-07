// Automation tests for Section 3.3 MetaSounds, PhysicalMaterial footsteps, and interior reverb assets.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Audio/AshfallAudioSubsystem.h"
#include "Audio/AshfallFootstepComponent.h"
#include "Audio/AshfallMetaSoundBuilder.h"
#include "Components/AudioComponent.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "MetasoundFrontendDocument.h"
#include "MetasoundSource.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundWave.h"
#include "UObject/Package.h"

namespace AshfallAudioMetaSoundTestsLocal
{
	bool HasGraphInput(const UMetaSoundSource* Source, const FName InputName)
	{
		if (!Source)
		{
			return false;
		}
		const FMetasoundFrontendDocument& Doc = Source->GetConstDocument();
		for (const FMetasoundFrontendClassInput& Input : Doc.RootGraph.GetDefaultInterface().Inputs)
		{
			if (Input.Name == InputName)
			{
				return true;
			}
		}
		return false;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallPhysicalMaterialsTest,
	"Ashfall.Audio.MetaSound.PhysicalMaterialsExistAndMapSurfaces",
	AshfallTests::Flags)
bool FAshfallPhysicalMaterialsTest::RunTest(const FString&)
{
	struct FExpectedPhysMat
	{
		const TCHAR* Path;
		EPhysicalSurface PhysSurface;
		EAshfallFootSurface FootSurface;
	};
	const FExpectedPhysMat Expected[] = {
		{ TEXT("/Game/Ashfall/Materials/PhysMats/PM_Stone.PM_Stone"), SurfaceType1, EAshfallFootSurface::Stone },
		{ TEXT("/Game/Ashfall/Materials/PhysMats/PM_Sand.PM_Sand"), SurfaceType2, EAshfallFootSurface::Sand },
		{ TEXT("/Game/Ashfall/Materials/PhysMats/PM_Metal.PM_Metal"), SurfaceType3, EAshfallFootSurface::Metal },
		{ TEXT("/Game/Ashfall/Materials/PhysMats/PM_Wood.PM_Wood"), SurfaceType4, EAshfallFootSurface::Wood },
		{ TEXT("/Game/Ashfall/Materials/PhysMats/PM_Dirt.PM_Dirt"), SurfaceType5, EAshfallFootSurface::Gravel },
	};

	for (const FExpectedPhysMat& E : Expected)
	{
		UPhysicalMaterial* PM = LoadObject<UPhysicalMaterial>(nullptr, E.Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!TestNotNull(FString::Printf(TEXT("load %s"), E.Path), PM))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("%s SurfaceType"), E.Path), uint8(PM->SurfaceType.GetValue()), uint8(E.PhysSurface));

		EAshfallFootSurface Mapped = EAshfallFootSurface::Stone;
		TestTrue(FString::Printf(TEXT("SurfaceFromPhysicalSurface %s"), E.Path), UAshfallFootstepComponent::SurfaceFromPhysicalSurface(PM->SurfaceType, Mapped));
		TestEqual(FString::Printf(TEXT("Mapped foot surface %s"), E.Path), uint8(Mapped), uint8(E.FootSurface));
	}

	EAshfallFootSurface DefaultOut = EAshfallFootSurface::Stone;
	TestFalse(TEXT("SurfaceType_Default falls back"), UAshfallFootstepComponent::SurfaceFromPhysicalSurface(SurfaceType_Default, DefaultOut));

	// Verify key world masters carry the assigned physical materials.
	if (UMaterialInterface* Paving = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Materials/M_WardPaving.M_WardPaving"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		UPhysicalMaterial* PM = Paving->GetPhysicalMaterial();
		TestNotNull(TEXT("M_WardPaving has PhysicalMaterial"), PM);
		if (PM) TestEqual(TEXT("M_WardPaving SurfaceType1 (Stone)"), uint8(PM->SurfaceType.GetValue()), uint8(SurfaceType1));
	}
	if (UMaterialInterface* Terrain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Ashfall/Materials/M_WardTerrain.M_WardTerrain"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		UPhysicalMaterial* PM = Terrain->GetPhysicalMaterial();
		TestNotNull(TEXT("M_WardTerrain has PhysicalMaterial"), PM);
		if (PM) TestEqual(TEXT("M_WardTerrain SurfaceType2 (Sand)"), uint8(PM->SurfaceType.GetValue()), uint8(SurfaceType2));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallMetaSoundAssetsTest,
	"Ashfall.Audio.MetaSound.SourcesExistAndExposeInputs",
	AshfallTests::Flags)
bool FAshfallMetaSoundAssetsTest::RunTest(const FString&)
{
	using namespace AshfallAudioMetaSoundTestsLocal;

	for (uint8 K = 0; K < static_cast<uint8>(EAshfallMetaSoundKind::Count); ++K)
	{
		const EAshfallMetaSoundKind Kind = static_cast<EAshfallMetaSoundKind>(K);
		const TCHAR* Path = AshfallMetaSounds::AssetPath(Kind);
		UMetaSoundSource* Source = LoadObject<UMetaSoundSource>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!TestNotNull(FString::Printf(TEXT("load %s"), Path), Source))
		{
			continue;
		}
		TestTrue(FString::Printf(TEXT("%s exposes Waves"), Path), HasGraphInput(Source, TEXT("Waves")));
		TestTrue(FString::Printf(TEXT("%s exposes PitchShift"), Path), HasGraphInput(Source, TEXT("PitchShift")));
		TestTrue(FString::Printf(TEXT("%s exposes PitchMin"), Path), HasGraphInput(Source, TEXT("PitchMin")));
		TestTrue(FString::Printf(TEXT("%s exposes PitchMax"), Path), HasGraphInput(Source, TEXT("PitchMax")));
		TestTrue(FString::Printf(TEXT("%s exposes Volume"), Path), HasGraphInput(Source, TEXT("Volume")));
		TestTrue(FString::Printf(TEXT("%s exposes GainMin"), Path), HasGraphInput(Source, TEXT("GainMin")));
		TestTrue(FString::Printf(TEXT("%s exposes GainMax"), Path), HasGraphInput(Source, TEXT("GainMax")));
		TestTrue(FString::Printf(TEXT("%s exposes Loop"), Path), HasGraphInput(Source, TEXT("Loop")));
		if (Kind == EAshfallMetaSoundKind::VehicleMotor)
		{
			TestTrue(TEXT("MSS_VehicleMotor exposes Load"), HasGraphInput(Source, TEXT("Load")));
		}
	}

	UReverbEffect* Reverb = LoadObject<UReverbEffect>(nullptr, AshfallMetaSounds::ReverbEffectPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (TestNotNull(TEXT("RE_InteriorSubtle loads"), Reverb))
	{
		TestTrue(TEXT("RE_InteriorSubtle subtle gain"), Reverb->Gain > 0.f && Reverb->Gain <= 0.6f);
		TestTrue(TEXT("RE_InteriorSubtle short decay"), Reverb->DecayTime >= 0.2f && Reverb->DecayTime <= 1.8f);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallMetaSoundSubsystemTest,
	"Ashfall.Audio.MetaSound.SubsystemLoadAndFallbackSafe",
	AshfallTests::Flags)
bool FAshfallMetaSoundSubsystemTest::RunTest(const FString&)
{
	UAshfallAudioSubsystem* Sub = NewObject<UAshfallAudioSubsystem>(GetTransientPackage(), NAME_None, RF_Transient);
	if (!TestNotNull(TEXT("UAshfallAudioSubsystem created"), Sub))
	{
		return false;
	}

	for (uint8 K = 0; K < static_cast<uint8>(EAshfallMetaSoundKind::Count); ++K)
	{
		const EAshfallMetaSoundKind Kind = static_cast<EAshfallMetaSoundKind>(K);
		USoundBase* Loaded = Sub->LoadMetaSound(Kind);
		TestNotNull(FString::Printf(TEXT("LoadMetaSound %s"), AshfallMetaSounds::AssetName(Kind)), Loaded);
		TestTrue(FString::Printf(TEXT("IsMetaSoundLoaded %s"), AshfallMetaSounds::AssetName(Kind)), Sub->IsMetaSoundLoaded(Kind));
	}

	// Null world / missing fallback safety.
	TestNull(TEXT("PlayMetaSound2D null world safe"), Sub->PlayMetaSound2D(EAshfallMetaSoundKind::Footstep, nullptr, EAshfallAudioGroup::Effects, 1.f));
	TestNull(TEXT("SpawnMetaSoundComponent null owner safe"), Sub->SpawnMetaSoundComponent(nullptr, nullptr, EAshfallMetaSoundKind::VehicleMotor, nullptr, EAshfallAudioGroup::Effects));

	return true;
}

#endif
