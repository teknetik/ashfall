#include "Audio/AshfallMetaSoundBuilder.h"

#include "Sound/SoundClass.h"
#include "Sound/SoundWave.h"

#if WITH_EDITOR
#include "Builders/CubeBuilder.h"
#include "Components/BrushComponent.h"
#include "Editor.h"
#include "MetasoundBuilderBase.h"
#include "MetasoundBuilderSubsystem.h"
#include "MetasoundDataTypeGetTraits.h"
#include "MetasoundEditorSubsystem.h"
#include "MetasoundEngineNodesNames.h"
#include "MetasoundFrontendDocument.h"
#include "MetasoundSource.h"
#include "MetasoundStandardNodesNames.h"
#include "MetasoundWave.h"
#include "Model.h"
#include "Sound/AudioVolume.h"
#include "Sound/ReverbEffect.h"
#include "Subsystems/EditorActorSubsystem.h"
#endif

const TCHAR* AshfallMetaSounds::AssetPath(EAshfallMetaSoundKind Kind)
{
	switch (Kind)
	{
	case EAshfallMetaSoundKind::Footstep: return FootstepPath;
	case EAshfallMetaSoundKind::Gunshot: return GunshotPath;
	case EAshfallMetaSoundKind::VehicleMotor: return VehicleMotorPath;
	case EAshfallMetaSoundKind::AmbienceLayer: return AmbienceLayerPath;
	case EAshfallMetaSoundKind::BenchSfx: return BenchSfxPath;
	default: return FootstepPath;
	}
}

const TCHAR* AshfallMetaSounds::AssetName(EAshfallMetaSoundKind Kind)
{
	switch (Kind)
	{
	case EAshfallMetaSoundKind::Footstep: return TEXT("MSS_Footstep");
	case EAshfallMetaSoundKind::Gunshot: return TEXT("MSS_Gunshot");
	case EAshfallMetaSoundKind::VehicleMotor: return TEXT("MSS_VehicleMotor");
	case EAshfallMetaSoundKind::AmbienceLayer: return TEXT("MSS_AmbienceLayer");
	case EAshfallMetaSoundKind::BenchSfx: return TEXT("MSS_BenchSfx");
	default: return TEXT("MSS_Footstep");
	}
}

#if WITH_EDITOR

namespace AshfallMetaSoundLocal
{
	bool CheckOk(EMetaSoundBuilderResult Result, const TCHAR* Step, FString& OutError)
	{
		if (Result == EMetaSoundBuilderResult::Succeeded)
		{
			return true;
		}
		OutError = FString::Printf(TEXT("MetaSound step failed: %s"), Step);
		return false;
	}

	bool ConnectPins(
		UMetaSoundSourceBuilder* Builder,
		const FMetaSoundNodeHandle& FromNode,
		const FName& FromPin,
		const FMetaSoundNodeHandle& ToNode,
		const FName& ToPin,
		FString& OutError)
	{
		EMetaSoundBuilderResult Res = EMetaSoundBuilderResult::Failed;
		Builder->ConnectNodes(FromNode, FromPin, ToNode, ToPin, Res);
		return CheckOk(Res, *FString::Printf(TEXT("%s -> %s"), *FromPin.ToString(), *ToPin.ToString()), OutError);
	}
}

UMetaSoundSource* UAshfallMetaSoundBuilder::BuildVariationMetaSound(
	const FString& AssetName,
	const FString& PackagePath,
	const TArray<USoundWave*>& DefaultWaves,
	bool bOneShot,
	bool bStereo,
	bool bVehicleLoadMode,
	float PitchMinSemitones,
	float PitchMaxSemitones,
	float GainMin,
	float GainMax,
	USoundClass* SoundClass,
	FString& OutSummary)
{
	UMetaSoundBuilderSubsystem* Sub = UMetaSoundBuilderSubsystem::Get();
	UMetaSoundEditorSubsystem* EdSub = GEditor ? GEditor->GetEditorSubsystem<UMetaSoundEditorSubsystem>() : nullptr;
	if (!Sub || !EdSub)
	{
		OutSummary = TEXT("MetaSound subsystems unavailable");
		return nullptr;
	}

	FMetaSoundBuilderNodeOutputHandle OnPlayOut;
	FMetaSoundBuilderNodeInputHandle OnFinishedIn;
	TArray<FMetaSoundBuilderNodeInputHandle> AudioOuts;
	EMetaSoundBuilderResult Res = EMetaSoundBuilderResult::Failed;

	const FName BuilderName(*FString::Printf(TEXT("AshfallBuilder_%s"), *AssetName));
	const EMetaSoundOutputAudioFormat Format = bStereo ? EMetaSoundOutputAudioFormat::Stereo : EMetaSoundOutputAudioFormat::Mono;
	UMetaSoundSourceBuilder* Builder = Sub->CreateSourceBuilder(BuilderName, OnPlayOut, OnFinishedIn, AudioOuts, Res, Format, bOneShot);
	if (Res != EMetaSoundBuilderResult::Succeeded || !Builder || AudioOuts.IsEmpty())
	{
		OutSummary = TEXT("CreateSourceBuilder failed");
		return nullptr;
	}

	TArray<UObject*> WaveObjects;
	for (USoundWave* W : DefaultWaves)
	{
		if (W)
		{
			WaveObjects.Add(W);
		}
	}

	FName FloatType, BoolType;
	const FName WaveArrayType = Metasound::GetMetasoundDataTypeName<TArray<Metasound::FWaveAsset>>();
	const FMetasoundFrontendLiteral WavesLit = Sub->CreateObjectArrayMetaSoundLiteral(WaveObjects);
	const FMetasoundFrontendLiteral PitchMinLit = Sub->CreateFloatMetaSoundLiteral(PitchMinSemitones, FloatType);
	const FMetasoundFrontendLiteral PitchMaxLit = Sub->CreateFloatMetaSoundLiteral(PitchMaxSemitones, FloatType);
	const FMetasoundFrontendLiteral PitchShiftLit = Sub->CreateFloatMetaSoundLiteral(0.f, FloatType);
	const FMetasoundFrontendLiteral GainMinLit = Sub->CreateFloatMetaSoundLiteral(GainMin, FloatType);
	const FMetasoundFrontendLiteral GainMaxLit = Sub->CreateFloatMetaSoundLiteral(GainMax, FloatType);
	const FMetasoundFrontendLiteral VolumeLit = Sub->CreateFloatMetaSoundLiteral(1.f, FloatType);
	const FMetasoundFrontendLiteral LoadLit = Sub->CreateFloatMetaSoundLiteral(0.f, FloatType);
	const FMetasoundFrontendLiteral LoopLit = Sub->CreateBoolMetaSoundLiteral(!bOneShot, BoolType);

	auto AddInput = [&](const FName Name, const FName TypeName, const FMetasoundFrontendLiteral& DefaultVal) -> bool
	{
		Builder->AddGraphInputNode(Name, TypeName, DefaultVal, Res, false);
		return AshfallMetaSoundLocal::CheckOk(Res, *FString::Printf(TEXT("AddGraphInput %s"), *Name.ToString()), OutSummary);
	};

	if (!AddInput(TEXT("Waves"), WaveArrayType, WavesLit) ||
		!AddInput(TEXT("PitchShift"), FloatType, PitchShiftLit) ||
		!AddInput(TEXT("PitchMin"), FloatType, PitchMinLit) ||
		!AddInput(TEXT("PitchMax"), FloatType, PitchMaxLit) ||
		!AddInput(TEXT("Volume"), FloatType, VolumeLit) ||
		!AddInput(TEXT("GainMin"), FloatType, GainMinLit) ||
		!AddInput(TEXT("GainMax"), FloatType, GainMaxLit) ||
		!AddInput(TEXT("Loop"), BoolType, LoopLit))
	{
		return nullptr;
	}
	if (bVehicleLoadMode && !AddInput(TEXT("Load"), FloatType, LoadLit))
	{
		return nullptr;
	}

	const FMetasoundFrontendClassName RandomWaveClass(TEXT("Array"), TEXT("Random Get"), WaveArrayType);
	const FMetasoundFrontendClassName WavePlayerClass(
		Metasound::EngineNodes::Namespace,
		TEXT("Wave Player"),
		bStereo ? Metasound::EngineNodes::StereoVariant : Metasound::EngineNodes::MonoVariant);
	const FMetasoundFrontendClassName AddFloatClass(Metasound::StandardNodes::Namespace, TEXT("Add"), TEXT("Float"));
	const FMetasoundFrontendClassName MulFloatClass(Metasound::StandardNodes::Namespace, TEXT("Multiply"), TEXT("Float"));
	const FMetasoundFrontendClassName MulAudioFloatClass(Metasound::StandardNodes::Namespace, TEXT("Multiply"), TEXT("Audio by Float"));

	const FMetaSoundNodeHandle RandomWaveNode = Builder->AddNodeByClassName(RandomWaveClass, Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Array Random Get"), OutSummary)) return nullptr;

	const FMetaSoundNodeHandle WavePlayerNode = Builder->AddNodeByClassName(WavePlayerClass, Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Wave Player"), OutSummary)) return nullptr;

	const FMetaSoundNodeHandle PitchAddNode = Builder->AddNodeByClassName(AddFloatClass, Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Add Float"), OutSummary)) return nullptr;

	const FMetaSoundNodeHandle GainMulNode = Builder->AddNodeByClassName(MulFloatClass, Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Multiply Float"), OutSummary)) return nullptr;

	// RandomWave: No Repeats = -1 (auto half-array no-repeat window).
	Builder->SetNodeInputDefault(RandomWaveNode, TEXT("No Repeats"), int32(-1), Res);

	// Connect graph inputs to RandomWave and WavePlayer.
	Builder->ConnectGraphInputToNode(TEXT("Waves"), RandomWaveNode, TEXT("In Array"), Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("Waves -> RandomWave"), OutSummary)) return nullptr;

	const FMetaSoundBuilderNodeInputHandle RandomNextIn = Builder->FindNodeInputByName(RandomWaveNode, TEXT("Next"), Res);
	Builder->ConnectNodes(OnPlayOut, RandomNextIn, Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("OnPlay -> RandomWave.Next"), OutSummary)) return nullptr;

	if (!AshfallMetaSoundLocal::ConnectPins(Builder, RandomWaveNode, TEXT("On Next"), WavePlayerNode, TEXT("Play"), OutSummary) ||
		!AshfallMetaSoundLocal::ConnectPins(Builder, RandomWaveNode, TEXT("Value"), WavePlayerNode, TEXT("Wave Asset"), OutSummary))
	{
		return nullptr;
	}

	Builder->ConnectGraphInputToNode(TEXT("Loop"), WavePlayerNode, TEXT("Loop"), Res);
	if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("Loop -> WavePlayer"), OutSummary)) return nullptr;

	// Pitch & gain modulation sources.
	if (bVehicleLoadMode)
	{
		const FMetasoundFrontendClassName MapRangeClass(TEXT("MapRange"), TEXT("MapRange"), TEXT("Float"));
		const FMetaSoundNodeHandle PitchMapNode = Builder->AddNodeByClassName(MapRangeClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode MapRange Pitch"), OutSummary)) return nullptr;
		const FMetaSoundNodeHandle GainMapNode = Builder->AddNodeByClassName(MapRangeClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode MapRange Gain"), OutSummary)) return nullptr;

		Builder->ConnectGraphInputToNode(TEXT("Load"), PitchMapNode, TEXT("In"), Res);
		Builder->ConnectGraphInputToNode(TEXT("PitchMin"), PitchMapNode, TEXT("Out Range A"), Res);
		Builder->ConnectGraphInputToNode(TEXT("PitchMax"), PitchMapNode, TEXT("Out Range B"), Res);

		Builder->ConnectGraphInputToNode(TEXT("Load"), GainMapNode, TEXT("In"), Res);
		Builder->ConnectGraphInputToNode(TEXT("GainMin"), GainMapNode, TEXT("Out Range A"), Res);
		Builder->ConnectGraphInputToNode(TEXT("GainMax"), GainMapNode, TEXT("Out Range B"), Res);

		if (!AshfallMetaSoundLocal::ConnectPins(Builder, PitchMapNode, TEXT("Out Value"), PitchAddNode, TEXT("PrimaryOperand"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, GainMapNode, TEXT("Out Value"), GainMulNode, TEXT("PrimaryOperand"), OutSummary))
		{
			return nullptr;
		}
	}
	else
	{
		const FMetasoundFrontendClassName RandomFloatClass(Metasound::StandardNodes::Namespace, TEXT("RandomFloat"), FName());
		const FMetaSoundNodeHandle PitchRandNode = Builder->AddNodeByClassName(RandomFloatClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode RandomFloat Pitch"), OutSummary)) return nullptr;
		const FMetaSoundNodeHandle GainRandNode = Builder->AddNodeByClassName(RandomFloatClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode RandomFloat Gain"), OutSummary)) return nullptr;

		const FMetaSoundBuilderNodeInputHandle PitchNextIn = Builder->FindNodeInputByName(PitchRandNode, TEXT("Next"), Res);
		Builder->ConnectNodes(OnPlayOut, PitchNextIn, Res);
		const FMetaSoundBuilderNodeInputHandle GainNextIn = Builder->FindNodeInputByName(GainRandNode, TEXT("Next"), Res);
		Builder->ConnectNodes(OnPlayOut, GainNextIn, Res);

		Builder->ConnectGraphInputToNode(TEXT("PitchMin"), PitchRandNode, TEXT("Min"), Res);
		Builder->ConnectGraphInputToNode(TEXT("PitchMax"), PitchRandNode, TEXT("Max"), Res);
		Builder->ConnectGraphInputToNode(TEXT("GainMin"), GainRandNode, TEXT("Min"), Res);
		Builder->ConnectGraphInputToNode(TEXT("GainMax"), GainRandNode, TEXT("Max"), Res);

		if (!AshfallMetaSoundLocal::ConnectPins(Builder, PitchRandNode, TEXT("Value"), PitchAddNode, TEXT("PrimaryOperand"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, GainRandNode, TEXT("Value"), GainMulNode, TEXT("PrimaryOperand"), OutSummary))
		{
			return nullptr;
		}
	}

	Builder->ConnectGraphInputToNode(TEXT("PitchShift"), PitchAddNode, TEXT("AdditionalOperands"), Res);
	Builder->ConnectGraphInputToNode(TEXT("Volume"), GainMulNode, TEXT("AdditionalOperands"), Res);

	if (!AshfallMetaSoundLocal::ConnectPins(Builder, PitchAddNode, TEXT("Out"), WavePlayerNode, TEXT("Pitch Shift"), OutSummary))
	{
		return nullptr;
	}

	// Gain stage per output channel.
	if (bStereo)
	{
		const FMetaSoundNodeHandle GainL = Builder->AddNodeByClassName(MulAudioFloatClass, Res);
		const FMetaSoundNodeHandle GainR = Builder->AddNodeByClassName(MulAudioFloatClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Stereo Audio Gain"), OutSummary)) return nullptr;

		if (!AshfallMetaSoundLocal::ConnectPins(Builder, WavePlayerNode, TEXT("Out Left"), GainL, TEXT("PrimaryOperand"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, WavePlayerNode, TEXT("Out Right"), GainR, TEXT("PrimaryOperand"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, GainMulNode, TEXT("Out"), GainL, TEXT("AdditionalOperands"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, GainMulNode, TEXT("Out"), GainR, TEXT("AdditionalOperands"), OutSummary))
		{
			return nullptr;
		}

		Builder->ConnectNodeToGraphOutput(GainL, TEXT("Out"), AudioOuts[0], Res);
		Builder->ConnectNodeToGraphOutput(GainR, TEXT("Out"), AudioOuts[1], Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("Connect Stereo AudioOut"), OutSummary)) return nullptr;
	}
	else
	{
		const FMetaSoundNodeHandle GainM = Builder->AddNodeByClassName(MulAudioFloatClass, Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("AddNode Mono Audio Gain"), OutSummary)) return nullptr;

		if (!AshfallMetaSoundLocal::ConnectPins(Builder, WavePlayerNode, TEXT("Out Mono"), GainM, TEXT("PrimaryOperand"), OutSummary) ||
			!AshfallMetaSoundLocal::ConnectPins(Builder, GainMulNode, TEXT("Out"), GainM, TEXT("AdditionalOperands"), OutSummary))
		{
			return nullptr;
		}

		Builder->ConnectNodeToGraphOutput(GainM, TEXT("Out"), AudioOuts[0], Res);
		if (!AshfallMetaSoundLocal::CheckOk(Res, TEXT("Connect Mono AudioOut"), OutSummary)) return nullptr;
	}

	if (bOneShot && OnFinishedIn.IsSet())
	{
		const FMetaSoundBuilderNodeOutputHandle WaveDoneOut = Builder->FindNodeOutputByName(WavePlayerNode, TEXT("On Finished"), Res);
		if (Res == EMetaSoundBuilderResult::Succeeded)
		{
			Builder->ConnectNodes(WaveDoneOut, OnFinishedIn, Res);
		}
	}

	// Build into a new or existing MetaSound Source asset.
	const FString ObjectPath = FString::Printf(TEXT("%s/%s.%s"), *PackagePath, *AssetName, *AssetName);
	UMetaSoundSource* Asset = LoadObject<UMetaSoundSource>(nullptr, *ObjectPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Asset)
	{
		Builder->InitNodeLocations();
		Builder->SetAuthor(TEXT("Ashfall"));
		FMetaSoundBuilderOptions Options;
		Options.Name = FName(*AssetName);
		Options.bForceUniqueClassName = false;
		Options.bAddToRegistry = true;
		Options.ExistingMetaSound = Asset;
		Builder->Build(Options);

		EdSub->RegisterGraphWithFrontend(*Asset, true);
		Asset->MarkPackageDirty();
	}
	else
	{
		const TScriptInterface<IMetaSoundDocumentInterface> Doc = EdSub->BuildToAsset(
			Builder, TEXT("Ashfall"), AssetName, PackagePath, Res, nullptr);
		if (Res != EMetaSoundBuilderResult::Succeeded || !Doc.GetObject())
		{
			OutSummary = FString::Printf(TEXT("BuildToAsset failed for %s/%s"), *PackagePath, *AssetName);
			return nullptr;
		}
		Asset = Cast<UMetaSoundSource>(Doc.GetObject());
	}

	if (Asset && SoundClass)
	{
		Asset->SoundClassObject = SoundClass;
		Asset->MarkPackageDirty();
	}

	OutSummary = FString::Printf(
		TEXT("ok %s (%s, waves=%d, pitch=[%.2f,%.2f], gain=[%.2f,%.2f])"),
		*AssetName,
		bStereo ? TEXT("stereo") : TEXT("mono"),
		WaveObjects.Num(),
		PitchMinSemitones,
		PitchMaxSemitones,
		GainMin,
		GainMax);
	return Asset;
}

FString UAshfallMetaSoundBuilder::ConfigureAudioVolumeBox(
	AAudioVolume* Volume,
	FVector CenterCm,
	FVector HalfExtentCm,
	UReverbEffect* ReverbEffect,
	float ReverbVolume,
	float FadeTime,
	float ExteriorVolume,
	float ExteriorLPF,
	float Priority)
{
	if (!Volume)
	{
		return TEXT("ERR: null AAudioVolume");
	}
	UEditorActorSubsystem* ActorSub = GEditor ? GEditor->GetEditorSubsystem<UEditorActorSubsystem>() : nullptr;
	if (!ActorSub)
	{
		return TEXT("ERR: EditorActorSubsystem unavailable");
	}

	UBrushComponent* BrushComp = Volume->GetBrushComponent();
	const EComponentMobility::Type PrevMobility = BrushComp ? BrushComp->Mobility.GetValue() : EComponentMobility::Static;
	if (BrushComp)
	{
		BrushComp->SetMobility(EComponentMobility::Movable);
	}

	Volume->SetActorLocation(CenterCm, false, nullptr, ETeleportType::TeleportPhysics);
	Volume->SetActorRotation(FRotator::ZeroRotator);
	Volume->SetActorScale3D(FVector::OneVector);

	if (BrushComp)
	{
		UModel* Model = NewObject<UModel>(Volume, NAME_None, RF_Transactional);
		Model->Initialize(Volume);
		BrushComp->Brush = Model;
		Volume->Brush = Model;
	}

	UCubeBuilder* CubeBuilder = NewObject<UCubeBuilder>();
	CubeBuilder->X = FMath::Max(50.f, HalfExtentCm.X * 2.f);
	CubeBuilder->Y = FMath::Max(50.f, HalfExtentCm.Y * 2.f);
	CubeBuilder->Z = FMath::Max(50.f, HalfExtentCm.Z * 2.f);
	if (!ActorSub->RebuildBrush(Volume, CubeBuilder))
	{
		if (BrushComp)
		{
			BrushComp->SetMobility(PrevMobility);
		}
		return TEXT("ERR: RebuildBrush failed");
	}

	// RebuildBrush / UCubeBuilder may reset brush position to origin; apply CenterCm after rebuilding.
	Volume->SetActorLocation(CenterCm, false, nullptr, ETeleportType::TeleportPhysics);
	Volume->SetActorRotation(FRotator::ZeroRotator);
	Volume->SetActorScale3D(FVector::OneVector);

	if (BrushComp)
	{
		BrushComp->BuildSimpleBrushCollision();
		BrushComp->UpdateComponentToWorld();
		BrushComp->UpdateBounds();
		BrushComp->RecreatePhysicsState();
		if (FBodyInstance* BI = BrushComp->GetBodyInstance())
		{
			BI->SetBodyTransform(BrushComp->GetComponentTransform(), ETeleportType::TeleportPhysics, false);
		}
		BrushComp->SetMobility(PrevMobility);
	}

	FReverbSettings Reverb;
	Reverb.bApplyReverb = ReverbEffect != nullptr;
	Reverb.ReverbEffect = ReverbEffect;
	Reverb.Volume = ReverbVolume;
	Reverb.FadeTime = FadeTime;
	Volume->SetReverbSettings(Reverb);

	FInteriorSettings Interior;
	Interior.bIsWorldSettings = false;
	Interior.ExteriorVolume = ExteriorVolume;
	Interior.ExteriorTime = 0.35f;
	Interior.ExteriorLPF = ExteriorLPF;
	Interior.ExteriorLPFTime = 0.35f;
	Interior.InteriorVolume = 1.f;
	Interior.InteriorTime = 0.25f;
	Interior.InteriorLPF = MAX_FILTER_FREQUENCY;
	Interior.InteriorLPFTime = 0.25f;
	Volume->SetInteriorSettings(Interior);

	Volume->SetPriority(Priority);
	Volume->SetEnabled(true);
	Volume->MarkPackageDirty();

	const bool bContainsCenter = Volume->EncompassesPoint(CenterCm);
	const bool bContainsZero = Volume->EncompassesPoint(FVector::ZeroVector);
	const FVector BodyLoc = (BrushComp && BrushComp->GetBodyInstance()) ? BrushComp->GetBodyInstance()->GetUnrealWorldTransform().GetLocation() : FVector::ZeroVector;
	const FBoxSphereBounds Bounds = Volume->GetBounds();
	return FString::Printf(
		TEXT("%s center=(%.0f,%.0f,%.0f) size=(%.0f,%.0f,%.0f) body=(%.0f,%.0f,%.0f) bounds=(%.0f,%.0f,%.0f +/- %.0f,%.0f,%.0f) contains=%s zero=%s"),
		bContainsCenter ? TEXT("OK") : TEXT("ERR"),
		CenterCm.X, CenterCm.Y, CenterCm.Z,
		CubeBuilder->X, CubeBuilder->Y, CubeBuilder->Z,
		BodyLoc.X, BodyLoc.Y, BodyLoc.Z,
		Bounds.Origin.X, Bounds.Origin.Y, Bounds.Origin.Z,
		Bounds.BoxExtent.X, Bounds.BoxExtent.Y, Bounds.BoxExtent.Z,
		bContainsCenter ? TEXT("true") : TEXT("false"),
		bContainsZero ? TEXT("true") : TEXT("false"));
}

#endif
