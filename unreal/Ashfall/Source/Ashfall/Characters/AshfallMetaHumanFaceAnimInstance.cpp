#include "Characters/AshfallMetaHumanFaceAnimInstance.h"

#include "BoneContainer.h"
#include "BonePose.h"
#include "Camera/AshfallCinematicSubsystem.h"
#include "Components/SkeletalMeshComponent.h"
#include "DNAAsset.h"
#include "DNAAssetUserData.h"
#include "Engine/SkeletalMesh.h"
#include "Game/AshfallNpc.h"
#include "Game/AshfallSessionSubsystem.h"
#include "Npc/AshfallPerson.h"
#include UE_INLINE_GENERATED_CPP_BY_NAME(AshfallMetaHumanFaceAnimInstance)

namespace
{
	float SanitizeUnit01(float Value, float Fallback)
	{
		return FMath::IsFinite(Value) ? FMath::Clamp(Value, 0.f, 1.f) : Fallback;
	}
}

void FAshfallAudioLipSyncMath::Reset(FAshfallAudioLipSyncState& State, float InitialPhase)
{
	State.TargetAmplitude01 = 0.f;
	State.TargetSpectralBalance01 = 0.5f;
	State.SmoothedAmplitude01 = 0.f;
	State.SmoothedSpectral01 = 0.5f;
	State.CadencePhase = FMath::IsFinite(InitialPhase) ? InitialPhase : 0.f;
	State.EnvelopeFreshTimer = 0.f;
	State.bExternalEnvelopeActive = false;
}

void FAshfallAudioLipSyncMath::SetTargetEnvelope(FAshfallAudioLipSyncState& State, float Amplitude01, float SpectralBalance01)
{
	State.TargetAmplitude01 = SanitizeUnit01(Amplitude01, 0.f);
	State.TargetSpectralBalance01 = SanitizeUnit01(SpectralBalance01, 0.5f);
	State.EnvelopeFreshTimer = FMath::Max(0.05f, State.StaleTimeoutSec);
	State.bExternalEnvelopeActive = true;
}

void FAshfallAudioLipSyncMath::Step(FAshfallAudioLipSyncState& State, float DeltaSeconds, bool bFallbackSpeaking, uint32 Seed)
{
	if (!FMath::IsFinite(DeltaSeconds) || DeltaSeconds <= 0.f)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.25f);

	if (State.bExternalEnvelopeActive)
	{
		State.EnvelopeFreshTimer -= Dt;
		if (State.EnvelopeFreshTimer <= 0.f)
		{
			State.EnvelopeFreshTimer = 0.f;
			State.bExternalEnvelopeActive = false;
			State.TargetAmplitude01 = 0.f;
		}
	}

	float TargetAmp = 0.f;
	float TargetSpec = State.SmoothedSpectral01;
	if (State.bExternalEnvelopeActive)
	{
		TargetAmp = State.TargetAmplitude01;
		TargetSpec = State.TargetSpectralBalance01;
	}
	else if (bFallbackSpeaking)
	{
		const float Phase = State.CadencePhase + float(Seed & 0xFFu) * 0.031f;
		const float Syllable = 0.50f * FMath::Sin(Phase * 13.f)
			+ 0.35f * FMath::Sin(Phase * 21.3f)
			+ 0.15f;
		TargetAmp = FMath::Clamp(0.45f + 0.55f * Syllable, 0.f, 1.f);
		TargetSpec = 0.5f;
	}

	const float AmpRate = (TargetAmp > State.SmoothedAmplitude01) ? State.AttackRate : State.ReleaseRate;
	const float AmpAlpha = 1.f - FMath::Exp(-FMath::Max(0.1f, AmpRate) * Dt);
	State.SmoothedAmplitude01 = FMath::Clamp(FMath::Lerp(State.SmoothedAmplitude01, TargetAmp, AmpAlpha), 0.f, 1.f);
	if (State.SmoothedAmplitude01 < 1e-4f && TargetAmp <= 0.f)
	{
		State.SmoothedAmplitude01 = 0.f;
	}

	const float SpecAlpha = 1.f - FMath::Exp(-FMath::Max(0.1f, State.SpectralRate) * Dt);
	State.SmoothedSpectral01 = FMath::Clamp(FMath::Lerp(State.SmoothedSpectral01, TargetSpec, SpecAlpha), 0.f, 1.f);

	const float PhaseEnergy = FMath::Max(State.SmoothedAmplitude01, bFallbackSpeaking ? 0.5f : 0.f);
	if (PhaseEnergy > 0.01f)
	{
		const float PhaseRate = FMath::Lerp(0.75f, 1.25f, PhaseEnergy);
		State.CadencePhase += Dt * PhaseRate;
		if (State.CadencePhase > 1000.f)
		{
			State.CadencePhase = FMath::Fmod(State.CadencePhase, 62.831853f);
		}
	}
}

float FAshfallFacialRigMath::ComputeSpeechNodPitchDeg(float SpeechPhase, float SpeakEnergy, float WarmthAlpha)
{
	const float Energy = SanitizeUnit01(SpeakEnergy, 0.f);
	const float Warm = SanitizeUnit01(WarmthAlpha, 0.f);
	if (Energy <= 0.01f && Warm <= 0.01f)
	{
		return 0.f;
	}
	const float NodOsc = FMath::Sin(SpeechPhase * 2.8f) * 0.65f + FMath::Sin(SpeechPhase * 5.3f + 0.7f) * 0.35f;
	const float Raw = (Energy * 2.4f + Warm * 0.5f) * NodOsc;
	return FMath::Clamp(Raw, -3.5f, 3.5f);
}

bool FAshfallFacialRigMath::SkeletalMeshHasDNA(const USkeletalMesh* Mesh)
{
	if (!Mesh)
	{
		return false;
	}
	USkeletalMesh* MutableMesh = const_cast<USkeletalMesh*>(Mesh);
	if (const UDNAAssetUserData* UserData = MutableMesh->GetAssetUserData<UDNAAssetUserData>())
	{
		if (UserData->DNAAsset != nullptr)
		{
			return true;
		}
	}
	return MutableMesh->GetAssetUserData<UDNAAsset>() != nullptr;
}

void FAshfallFacialRigMath::ComputeExpressionCurves(const FInput& In, TArray<TPair<FName, float>>& OutCurves)
{
	OutCurves.Reset(38);
	auto Emit = [&OutCurves](const TCHAR* Name, float Value)
	{
		const float SafeVal = FMath::IsFinite(Value) ? FMath::Clamp(Value, 0.f, 1.f) : 0.f;
		OutCurves.Emplace(FName(Name), SafeVal);
	};

	const float Blink = SanitizeUnit01(In.BlinkAlpha, 0.f);
	Emit(TEXT("CTRL_expressions_eyeBlinkL"), Blink);
	Emit(TEXT("CTRL_expressions_eyeBlinkR"), Blink);

	const float SafeYaw = FMath::IsFinite(In.EyeYawDeg) ? In.EyeYawDeg : 0.f;
	const float SafePitch = FMath::IsFinite(In.EyePitchDeg) ? In.EyePitchDeg : 0.f;
	const float LookRight = FMath::Clamp(SafeYaw / 18.f, 0.f, 1.f);
	const float LookLeft = FMath::Clamp(-SafeYaw / 18.f, 0.f, 1.f);
	const float LookUp = FMath::Clamp(SafePitch / 12.f, 0.f, 1.f);
	const float LookDown = FMath::Clamp(-SafePitch / 12.f, 0.f, 1.f);
	Emit(TEXT("CTRL_expressions_eyeLookRightL"), LookRight);
	Emit(TEXT("CTRL_expressions_eyeLookRightR"), LookRight);
	Emit(TEXT("CTRL_expressions_eyeLookLeftL"), LookLeft);
	Emit(TEXT("CTRL_expressions_eyeLookLeftR"), LookLeft);
	Emit(TEXT("CTRL_expressions_eyeLookUpL"), LookUp);
	Emit(TEXT("CTRL_expressions_eyeLookUpR"), LookUp);
	Emit(TEXT("CTRL_expressions_eyeLookDownL"), LookDown);
	Emit(TEXT("CTRL_expressions_eyeLookDownR"), LookDown);

	const float MoodAmt = (In.Mood != EAshfallDialogueMood::Neutral) ? SanitizeUnit01(In.MoodIntensity, 0.f) : 0.f;
	const bool bListeningMood = (In.Mood == EAshfallDialogueMood::Listening && MoodAmt > 0.001f);

	const float Warm = SanitizeUnit01(In.WarmthAlpha, 0.f);
	float Speak = 0.f;
	if (!bListeningMood)
	{
		if (FMath::IsFinite(In.AudioAmplitude01) && In.AudioAmplitude01 >= 0.f)
		{
			Speak = FMath::Clamp(In.AudioAmplitude01, 0.f, 1.f);
		}
		else if (In.bSpeaking)
		{
			Speak = SanitizeUnit01(In.SpeechIntensity, 0.f);
		}
	}
	const float Spec = SanitizeUnit01(In.SpectralBalance01, 0.5f);
	const float SafePhase = FMath::IsFinite(In.SpeechPhase) ? In.SpeechPhase : 0.f;
	const float Phase = SafePhase + float(In.Seed & 0xFFu) * 0.031f;

	// Audio-envelope + spectral-cadence speech visemes with clamped safe RigLogic ranges:
	// low spectral balance emphasizes rounded funnel/pucker; bright spectral balance emphasizes wide stretch.
	const float SyllableA = 0.5f + 0.5f * FMath::Sin(Phase * 11.4f);
	const float SyllableB = 0.5f + 0.5f * FMath::Sin(Phase * 7.1f + 1.1f);
	const float SyllableC = 0.5f + 0.5f * FMath::Cos(Phase * 15.7f + 0.4f);

	const float LowSpectral = FMath::Clamp(1.05f - Spec * 0.85f, 0.15f, 1.0f);
	const float HighSpectral = FMath::Clamp(0.20f + Spec * 0.85f, 0.15f, 1.0f);
	const float OpenScale = FMath::Clamp(1.0f - 0.25f * FMath::Abs(Spec - 0.45f), 0.72f, 1.0f);

	const float JawOpen = FMath::Clamp(Speak * FMath::Clamp((0.30f + 0.46f * SyllableA) * OpenScale, 0.f, 0.72f), 0.f, 0.72f);
	const float Funnel = FMath::Clamp(Speak * FMath::Clamp(0.46f * SyllableB * LowSpectral * (1.f - 0.35f * SyllableC), 0.f, 0.48f), 0.f, 0.48f);
	const float Purse = FMath::Clamp(Speak * FMath::Clamp(0.36f * (1.f - 0.55f * SyllableA) * SyllableB * LowSpectral, 0.f, 0.40f), 0.f, 0.40f);
	const float Stretch = FMath::Clamp(Speak * FMath::Clamp(0.42f * SyllableC * HighSpectral * (1.f - 0.30f * SyllableB), 0.f, 0.44f), 0.f, 0.44f);

	float BrowInL = FMath::Clamp(Warm * 0.14f + Speak * FMath::Clamp(0.24f * FMath::Max(0.f, FMath::Sin(Phase * 3.7f)), 0.f, 0.24f), 0.f, 0.38f);
	float BrowInR = BrowInL;
	float BrowOutL = BrowInL * 0.65f;
	float BrowOutR = BrowInR * 0.65f;
	float BrowDownL = 0.f;
	float BrowDownR = 0.f;
	float EyeWidenL = 0.f;
	float EyeWidenR = 0.f;
	float SmileScale = 1.f;
	float ExtraSmile = 0.f;
	float ExtraCheek = 0.f;
	float Depress = 0.f;
	float NoseWrinkle = 0.f;

	if (MoodAmt > 0.001f)
	{
		switch (In.Mood)
		{
		case EAshfallDialogueMood::Warm:
			ExtraSmile = 0.16f * MoodAmt;
			ExtraCheek = 0.10f * MoodAmt;
			BrowInL = FMath::Clamp(BrowInL + 0.08f * MoodAmt, 0.f, 0.42f);
			BrowInR = BrowInL;
			BrowOutL = BrowInL * 0.70f;
			BrowOutR = BrowInR * 0.70f;
			break;
		case EAshfallDialogueMood::Urgent:
			SmileScale = 1.f - MoodAmt;
			BrowDownL = 0.38f * MoodAmt;
			BrowDownR = 0.38f * MoodAmt;
			BrowInL = FMath::Clamp(BrowInL + 0.18f * MoodAmt, 0.f, 0.45f);
			BrowInR = BrowInL;
			EyeWidenL = 0.32f * MoodAmt;
			EyeWidenR = 0.32f * MoodAmt;
			NoseWrinkle = 0.12f * MoodAmt;
			break;
		case EAshfallDialogueMood::Stern:
			SmileScale = 1.f - MoodAmt;
			BrowDownL = 0.44f * MoodAmt;
			BrowDownR = 0.44f * MoodAmt;
			BrowInL = 0.f;
			BrowInR = 0.f;
			BrowOutL = 0.f;
			BrowOutR = 0.f;
			Depress = 0.14f * MoodAmt;
			NoseWrinkle = 0.16f * MoodAmt;
			break;
		case EAshfallDialogueMood::Skeptical:
			SmileScale = 1.f - MoodAmt * 0.85f;
			BrowDownL = 0.34f * MoodAmt;
			BrowOutR = FMath::Clamp(BrowOutR + 0.28f * MoodAmt, 0.f, 0.45f);
			BrowInR = FMath::Clamp(BrowInR + 0.14f * MoodAmt, 0.f, 0.40f);
			Depress = 0.10f * MoodAmt;
			NoseWrinkle = 0.12f * MoodAmt;
			break;
		case EAshfallDialogueMood::Curious:
			BrowInL = FMath::Clamp(BrowInL + 0.24f * MoodAmt, 0.f, 0.48f);
			BrowInR = BrowInL;
			BrowOutL = FMath::Clamp(BrowOutL + 0.22f * MoodAmt, 0.f, 0.42f);
			BrowOutR = BrowOutL;
			EyeWidenL = 0.22f * MoodAmt;
			EyeWidenR = 0.22f * MoodAmt;
			break;
		case EAshfallDialogueMood::Weary:
			SmileScale = 1.f - MoodAmt * 0.8f;
			BrowInL = FMath::Clamp(BrowInL + 0.20f * MoodAmt, 0.f, 0.42f);
			BrowInR = BrowInL;
			BrowDownL = 0.16f * MoodAmt;
			BrowDownR = 0.16f * MoodAmt;
			Depress = 0.16f * MoodAmt;
			break;
		case EAshfallDialogueMood::Listening:
			BrowInL = FMath::Clamp(Warm * 0.12f + 0.10f * MoodAmt, 0.f, 0.35f);
			BrowInR = BrowInL;
			BrowOutL = BrowInL * 0.70f;
			BrowOutR = BrowInR * 0.70f;
			ExtraSmile = 0.06f * MoodAmt;
			break;
		default:
			break;
		}
	}

	const float SmileBase = (Warm * 0.18f + Speak * 0.05f * SyllableC) * SmileScale + ExtraSmile;
	const float Smile = FMath::Clamp(SmileBase * (1.f - 0.30f * FMath::Max(Funnel, Purse)), 0.f, 0.38f);
	const float Cheek = FMath::Clamp(Warm * 0.12f * SmileScale + ExtraCheek, 0.f, 0.28f);

	Emit(TEXT("CTRL_expressions_jawOpen"), JawOpen);
	Emit(TEXT("CTRL_expressions_mouthFunnel"), Funnel);
	Emit(TEXT("CTRL_expressions_mouthFunnelUL"), Funnel);
	Emit(TEXT("CTRL_expressions_mouthFunnelUR"), Funnel);
	Emit(TEXT("CTRL_expressions_mouthFunnelDL"), Funnel);
	Emit(TEXT("CTRL_expressions_mouthFunnelDR"), Funnel);
	Emit(TEXT("CTRL_expressions_mouthPucker"), Purse);
	Emit(TEXT("CTRL_expressions_mouthLipsPurseUL"), Purse);
	Emit(TEXT("CTRL_expressions_mouthLipsPurseUR"), Purse);
	Emit(TEXT("CTRL_expressions_mouthLipsPurseDL"), Purse);
	Emit(TEXT("CTRL_expressions_mouthLipsPurseDR"), Purse);
	Emit(TEXT("CTRL_expressions_mouthStretchL"), Stretch);
	Emit(TEXT("CTRL_expressions_mouthStretchR"), Stretch);
	Emit(TEXT("CTRL_expressions_mouthCornerPullL"), Smile);
	Emit(TEXT("CTRL_expressions_mouthCornerPullR"), Smile);
	Emit(TEXT("CTRL_expressions_mouthCornerDepressL"), Depress);
	Emit(TEXT("CTRL_expressions_mouthCornerDepressR"), Depress);
	Emit(TEXT("CTRL_expressions_browRaiseInL"), BrowInL);
	Emit(TEXT("CTRL_expressions_browRaiseInR"), BrowInR);
	Emit(TEXT("CTRL_expressions_browRaiseOuterL"), BrowOutL);
	Emit(TEXT("CTRL_expressions_browRaiseOuterR"), BrowOutR);
	Emit(TEXT("CTRL_expressions_browDownL"), BrowDownL);
	Emit(TEXT("CTRL_expressions_browDownR"), BrowDownR);
	Emit(TEXT("CTRL_expressions_eyeWidenL"), EyeWidenL);
	Emit(TEXT("CTRL_expressions_eyeWidenR"), EyeWidenR);
	Emit(TEXT("CTRL_expressions_noseWrinkleL"), NoseWrinkle);
	Emit(TEXT("CTRL_expressions_noseWrinkleR"), NoseWrinkle);
	Emit(TEXT("CTRL_expressions_cheekSquintL"), Cheek);
	Emit(TEXT("CTRL_expressions_cheekSquintR"), Cheek);
}

void FAshfallFaceCurveBridgeNode::Initialize_AnyThread(const FAnimationInitializeContext& Context)
{
	if (CopyPose) { CopyPose->Initialize_AnyThread(Context); }
}

void FAshfallFaceCurveBridgeNode::CacheBones_AnyThread(const FAnimationCacheBonesContext& Context)
{
	if (CopyPose) { CopyPose->CacheBones_AnyThread(Context); }
}

void FAshfallFaceCurveBridgeNode::Update_AnyThread(const FAnimationUpdateContext& Context)
{
	if (CopyPose) { CopyPose->Update_AnyThread(Context); }
}

void FAshfallFaceCurveBridgeNode::Evaluate_AnyThread(FPoseContext& Output)
{
	if (CopyPose)
	{
		CopyPose->Evaluate_AnyThread(Output);
	}
	if (Curves)
	{
		for (const TPair<FName, float>& Pair : *Curves)
		{
			Output.Curve.Set(Pair.Key, Pair.Value);
		}
	}
}

void FAshfallMetaHumanFaceAnimProxy::Initialize(UAnimInstance* InAnimInstance)
{
	CopyPose.bUseAttachedParent = true;
	CopyPose.bCopyCurves = false;
	CopyPose.bCopyCustomAttributes = false;
	CopyPose.bUseMeshPose = false;

	CurveBridge.CopyPose = &CopyPose;
	CurveBridge.Curves = &ActiveCurves;
	RigLogicNode.AnimSequence.SetLinkNode(&CurveBridge);
	RigLogicNode.CacheAnimCurveNames = true;

	const USkeletalMeshComponent* SkelComp = InAnimInstance ? InAnimInstance->GetSkelMeshComponent() : nullptr;
	bHasValidDNA = FAshfallFacialRigMath::SkeletalMeshHasDNA(SkelComp ? SkelComp->GetSkeletalMeshAsset() : nullptr);

	FAnimInstanceProxy::Initialize(InAnimInstance);
	FAnimationInitializeContext InitCtx(this);
	if (bHasValidDNA)
	{
		RigLogicNode.Initialize_AnyThread(InitCtx);
	}
	else
	{
		CopyPose.Initialize_AnyThread(InitCtx);
	}
}

void FAshfallMetaHumanFaceAnimProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();
	FAnimationCacheBonesContext CacheCtx(this);
	if (bHasValidDNA)
	{
		RigLogicNode.CacheBones_AnyThread(CacheCtx);
	}
	else
	{
		CopyPose.CacheBones_AnyThread(CacheCtx);
	}
}

void FAshfallMetaHumanFaceAnimProxy::UpdateAnimationNode(const FAnimationUpdateContext& InContext)
{
	FAnimInstanceProxy::UpdateAnimationNode(InContext);
	if (bHasValidDNA && bActiveSpeakerRigLogic)
	{
		RigLogicNode.Update_AnyThread(InContext);
	}
	else
	{
		CopyPose.Update_AnyThread(InContext);
	}
}

FAnimNode_Base* FAshfallMetaHumanFaceAnimProxy::GetCustomRootNode()
{
	return (bHasValidDNA && bActiveSpeakerRigLogic)
		? static_cast<FAnimNode_Base*>(&RigLogicNode)
		: static_cast<FAnimNode_Base*>(&CopyPose);
}

void FAshfallMetaHumanFaceAnimProxy::GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes)
{
	OutNodes.Add(&CopyPose);
	if (bHasValidDNA)
	{
		OutNodes.Add(&CurveBridge);
		OutNodes.Add(&RigLogicNode);
	}
}

bool FAshfallMetaHumanFaceAnimProxy::Evaluate(FPoseContext& Output)
{
	if (bHasValidDNA && bActiveSpeakerRigLogic)
	{
		RigLogicNode.Evaluate_AnyThread(Output);
		return true;
	}

	CopyPose.Evaluate_AnyThread(Output);

	if (BlinkAlpha <= 0.001f
		&& FMath::Abs(EyeYawDeg) <= 0.01f
		&& FMath::Abs(EyePitchDeg) <= 0.01f
		&& SpeechOpenAlpha <= 0.001f)
	{
		return true;
	}

	const FBoneContainer& Required = Output.Pose.GetBoneContainer();
	const FReferenceSkeleton& Ref = Required.GetReferenceSkeleton();
	auto RotateBoneLocal = [&Output, &Required, &Ref](const TCHAR* Name, const FQuat& DeltaQ)
	{
		const int32 MeshIdx = Ref.FindBoneIndex(FName(Name));
		if (MeshIdx == INDEX_NONE) { return; }
		const FCompactPoseBoneIndex Idx = Required.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIdx));
		if (Idx.IsValid())
		{
			Output.Pose[Idx].SetRotation((Output.Pose[Idx].GetRotation() * DeltaQ).GetNormalized());
		}
	};

	if (BlinkAlpha > 0.001f)
	{
		const FQuat UpperAQ(FVector(1.f, 0.f, 0.f), -FMath::DegreesToRadians(32.f * BlinkAlpha));
		const FQuat UpperBQ(FVector(1.f, 0.f, 0.f), -FMath::DegreesToRadians(22.f * BlinkAlpha));
		RotateBoneLocal(TEXT("FACIAL_L_EyelidUpperA"), UpperAQ);
		RotateBoneLocal(TEXT("FACIAL_R_EyelidUpperA"), UpperAQ);
		RotateBoneLocal(TEXT("FACIAL_L_EyelidUpperB"), UpperBQ);
		RotateBoneLocal(TEXT("FACIAL_R_EyelidUpperB"), UpperBQ);
	}

	if (FMath::Abs(EyeYawDeg) > 0.01f || FMath::Abs(EyePitchDeg) > 0.01f)
	{
		const FQuat EyeQ =
			FQuat(FVector(0.f, 1.f, 0.f), FMath::DegreesToRadians(EyeYawDeg)) *
			FQuat(FVector(1.f, 0.f, 0.f), FMath::DegreesToRadians(EyePitchDeg));
		RotateBoneLocal(TEXT("FACIAL_L_Eye"), EyeQ);
		RotateBoneLocal(TEXT("FACIAL_R_Eye"), EyeQ);
	}

	if (SpeechOpenAlpha > 0.001f)
	{
		const FQuat JawQ(FVector(1.f, 0.f, 0.f), -FMath::DegreesToRadians(8.5f * SpeechOpenAlpha));
		RotateBoneLocal(TEXT("FACIAL_C_Jaw"), JawQ);
	}

	return true;
}

float UAshfallMetaHumanFaceAnimInstance::NextUnit()
{
	PhaseSeed = PhaseSeed * 1664525u + 1013904223u;
	return float((PhaseSeed >> 8) & 0xFFFFu) / 65535.f;
}

bool UAshfallMetaHumanFaceAnimInstance::ComputeIsActiveSpeaker() const
{
	if (bForceActiveSpeaker)
	{
		return true;
	}
	const AActor* Owner = GetOwningActor();
	if (!Owner)
	{
		return false;
	}
	if (const UAshfallSessionSubsystem* Session = UAshfallSessionSubsystem::Get(Owner))
	{
		const EAshfallModal Modal = Session->GetModal();
		const bool bConversationModal = (Modal == EAshfallModal::Dialogue || Modal == EAshfallModal::Shop);
		if (bConversationModal && Cast<AActor>(Session->GetActiveNpc()) == Owner)
		{
			return true;
		}
	}
	if (const UAshfallCinematicSubsystem* Cine = UAshfallCinematicSubsystem::Get(Owner))
	{
		if (Cine->IsActive() && Cast<AActor>(Cine->GetActiveNpcSpeaker()) == Owner)
		{
			return true;
		}
	}
	return false;
}

void UAshfallMetaHumanFaceAnimInstance::SetSpeechAudioEnvelope(float Amplitude01, float SpectralBalance01)
{
	FAshfallAudioLipSyncMath::SetTargetEnvelope(AudioLipSync, Amplitude01, SpectralBalance01);
}

void UAshfallMetaHumanFaceAnimInstance::ResetSpeechAudioEnvelope()
{
	FAshfallAudioLipSyncMath::Reset(AudioLipSync, AudioLipSync.CadencePhase);
}

void UAshfallMetaHumanFaceAnimInstance::SetDialogueMood(EAshfallDialogueMood InMood, float InIntensity)
{
	CurrentMood = InMood;
	TargetMoodIntensity = SanitizeUnit01(InIntensity, 0.f);
}

void UAshfallMetaHumanFaceAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	const uint32 RawHash = GetUniqueID() ^ (GetOwningActor() ? GetOwningActor()->GetUniqueID() * 2654435761u : 0x9E3779B9u);
	PhaseSeed = RawHash | 1u;
	BlinkTimer = FMath::Lerp(0.8f, 5.2f, NextUnit());
	BlinkProgress = -1.f;
	BlinkAlpha = 0.f;
	GlanceTimer = FMath::Lerp(0.6f, 3.6f, NextUnit());
	TargetEyeYawDeg = CurrentEyeYawDeg = 0.f;
	TargetEyePitchDeg = CurrentEyePitchDeg = 0.f;
	SpeechOpenAlpha = 0.f;
	SpeechPhase = FMath::Lerp(0.f, 6.283f, NextUnit());
	SpeechNodPitchDeg = 0.f;
	WarmthAlpha = 0.f;
	FAshfallAudioLipSyncMath::Reset(AudioLipSync, SpeechPhase);
	bRigLogicActive = false;
	bForcedSpeakerLod = false;
	ActiveCurveCount = 0;

	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	bHasValidDNA = FAshfallFacialRigMath::SkeletalMeshHasDNA(Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr);
}

void UAshfallMetaHumanFaceAnimInstance::StepLipSync(float DeltaSeconds, bool bFallbackSpeaking)
{
	if (!FMath::IsFinite(DeltaSeconds) || DeltaSeconds <= 0.f)
	{
		return;
	}

	if (BlinkProgress >= 0.f)
	{
		BlinkProgress += DeltaSeconds / FMath::Max(0.08f, BlinkDuration);
		if (BlinkProgress >= 1.f)
		{
			BlinkProgress = -1.f;
			BlinkAlpha = 0.f;
		}
		else
		{
			const float Triangle = (BlinkProgress < 0.45f)
				? (BlinkProgress / 0.45f)
				: FMath::Max(0.f, (1.f - BlinkProgress) / 0.55f);
			BlinkAlpha = FMath::InterpEaseInOut(0.f, 1.f, Triangle, 1.8f);
		}
	}
	else
	{
		BlinkTimer -= DeltaSeconds;
		if (BlinkTimer <= 0.f)
		{
			BlinkProgress = 0.f;
			BlinkDuration = FMath::Lerp(0.13f, 0.18f, NextUnit());
			BlinkTimer = FMath::Lerp(2.8f, 6.2f, NextUnit());
		}
	}

	GlanceTimer -= DeltaSeconds;
	if (GlanceTimer <= 0.f)
	{
		GlanceTimer = FMath::Lerp(1.8f, 4.5f, NextUnit());
		if (NextUnit() < 0.55f)
		{
			TargetEyeYawDeg = 0.f;
			TargetEyePitchDeg = 0.f;
		}
		else
		{
			TargetEyeYawDeg = FMath::Lerp(-5.5f, 5.5f, NextUnit());
			TargetEyePitchDeg = FMath::Lerp(-2.5f, 2.5f, NextUnit());
		}
	}
	CurrentEyeYawDeg = FMath::FInterpTo(CurrentEyeYawDeg, TargetEyeYawDeg, DeltaSeconds, 12.f);
	CurrentEyePitchDeg = FMath::FInterpTo(CurrentEyePitchDeg, TargetEyePitchDeg, DeltaSeconds, 12.f);

	FAshfallAudioLipSyncMath::Step(AudioLipSync, DeltaSeconds, bFallbackSpeaking, PhaseSeed);
	SpeechOpenAlpha = AudioLipSync.SmoothedAmplitude01;
	SpeechPhase = AudioLipSync.CadencePhase;

	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	bHasValidDNA = FAshfallFacialRigMath::SkeletalMeshHasDNA(Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr);
	const bool bActiveSpeaker = ComputeIsActiveSpeaker();
	WarmthAlpha = FMath::FInterpTo(WarmthAlpha, bActiveSpeaker ? 1.f : 0.f, DeltaSeconds, 5.f);
	SpeechNodPitchDeg = FMath::FInterpTo(
		SpeechNodPitchDeg,
		FAshfallFacialRigMath::ComputeSpeechNodPitchDeg(SpeechPhase, SpeechOpenAlpha, WarmthAlpha),
		DeltaSeconds,
		8.f);
	SmoothedMoodIntensity = FMath::FInterpTo(SmoothedMoodIntensity, TargetMoodIntensity, DeltaSeconds, 6.f);
	bRigLogicActive = bHasValidDNA && bActiveSpeaker;
}

void UAshfallMetaHumanFaceAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (DeltaSeconds <= 0.f) { return; }

	bool bSpeaking = false;
	if (const AAshfallPerson* Person = Cast<AAshfallPerson>(GetOwningActor()))
	{
		bSpeaking = Person->IsVoicePlaying() || Person->IsBarkPlaying() || Person->IsTalkingMotion();
	}
	StepLipSync(DeltaSeconds, bSpeaking);

	USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	if (Mesh && bForcedSpeakerLod != bRigLogicActive)
	{
		bForcedSpeakerLod = bRigLogicActive;
		Mesh->SetForcedLOD(bRigLogicActive ? 1 : 0);
	}

	FAshfallMetaHumanFaceAnimProxy& Proxy = GetProxyOnGameThread<FAshfallMetaHumanFaceAnimProxy>();
	Proxy.bHasValidDNA = bHasValidDNA;
	Proxy.bActiveSpeakerRigLogic = bRigLogicActive;
	Proxy.BlinkAlpha = BlinkAlpha;
	Proxy.EyeYawDeg = CurrentEyeYawDeg;
	Proxy.EyePitchDeg = CurrentEyePitchDeg;
	Proxy.SpeechOpenAlpha = SpeechOpenAlpha;

	if (bRigLogicActive)
	{
		FAshfallFacialRigMath::FInput RigIn;
		RigIn.bSpeaking = bSpeaking || SpeechOpenAlpha > 0.005f;
		RigIn.SpeechPhase = SpeechPhase;
		RigIn.SpeechIntensity = SpeechOpenAlpha;
		RigIn.AudioAmplitude01 = SpeechOpenAlpha;
		RigIn.SpectralBalance01 = AudioLipSync.SmoothedSpectral01;
		RigIn.BlinkAlpha = BlinkAlpha;
		RigIn.EyeYawDeg = CurrentEyeYawDeg;
		RigIn.EyePitchDeg = CurrentEyePitchDeg;
		RigIn.WarmthAlpha = WarmthAlpha;
		RigIn.Seed = PhaseSeed;
		RigIn.Mood = CurrentMood;
		RigIn.MoodIntensity = SmoothedMoodIntensity;
		FAshfallFacialRigMath::ComputeExpressionCurves(RigIn, Proxy.ActiveCurves);
		ActiveCurveCount = Proxy.ActiveCurves.Num();
	}
	else
	{
		Proxy.ActiveCurves.Reset();
		ActiveCurveCount = 0;
	}
}

FAnimInstanceProxy* UAshfallMetaHumanFaceAnimInstance::CreateAnimInstanceProxy()
{
	return new FAshfallMetaHumanFaceAnimProxy(this);
}

void UAshfallMetaHumanFaceAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete InProxy;
}
