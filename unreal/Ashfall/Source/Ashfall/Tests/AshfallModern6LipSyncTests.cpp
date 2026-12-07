#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Math/UnrealMathUtility.h"
#include <limits>

namespace
{
	float FindCurveValue(const TArray<TPair<FName, float>>& Curves, const TCHAR* Name)
	{
		const FName Target(Name);
		for (const TPair<FName, float>& Pair : Curves)
		{
			if (Pair.Key == Target)
			{
				return Pair.Value;
			}
		}
		return -1.f;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioLipSyncEnvelopeTest, "Ashfall.Face.AudioLipSync.EnvelopeAttackReleaseAndNoSnap", AshfallTests::Flags)
bool FAshfallAudioLipSyncEnvelopeTest::RunTest(const FString&)
{
	FAshfallAudioLipSyncState State;
	FAshfallAudioLipSyncMath::Reset(State, 0.25f);
	TestEqual(TEXT("Initial smoothed amplitude is 0"), State.SmoothedAmplitude01, 0.f, 1e-5f);
	TestFalse(TEXT("Initially not external envelope driven"), State.bExternalEnvelopeActive);

	// NaN / out-of-range inputs are sanitized cleanly to [0..1]
	FAshfallAudioLipSyncMath::SetTargetEnvelope(State, 2.5f, -0.4f);
	TestEqual(TEXT("Target amplitude clamped to 1"), State.TargetAmplitude01, 1.f, 1e-5f);
	TestEqual(TEXT("Target spectral clamped to 0"), State.TargetSpectralBalance01, 0.f, 1e-5f);

	const float NaNVal = std::numeric_limits<float>::quiet_NaN();
	FAshfallAudioLipSyncMath::SetTargetEnvelope(State, NaNVal, NaNVal);
	TestEqual(TEXT("NaN amplitude falls back to 0"), State.TargetAmplitude01, 0.f, 1e-5f);
	TestEqual(TEXT("NaN spectral falls back to 0.5"), State.TargetSpectralBalance01, 0.5f, 1e-5f);

	// Step upward attack from 0 -> 0.9: smooth rise, no snap on first frame, faster than release
	FAshfallAudioLipSyncMath::Reset(State, 0.f);
	FAshfallAudioLipSyncMath::SetTargetEnvelope(State, 0.9f, 0.7f);
	float Prev = State.SmoothedAmplitude01;
	float FirstAttackStep = 0.f;
	for (int32 Frame = 0; Frame < 8; ++Frame)
	{
		FAshfallAudioLipSyncMath::Step(State, 1.f / 60.f, false, 7u);
		if (Frame == 0)
		{
			FirstAttackStep = State.SmoothedAmplitude01 - Prev;
			TestTrue(TEXT("Attack does not snap to target on single frame"), State.SmoothedAmplitude01 < 0.6f);
		}
		TestTrue(TEXT("Attack rises monotonically"), State.SmoothedAmplitude01 > Prev);
		TestTrue(TEXT("Attack bounded [0..0.9]"), State.SmoothedAmplitude01 >= 0.f && State.SmoothedAmplitude01 <= 0.9f + 1e-4f);
		Prev = State.SmoothedAmplitude01;
	}
	TestTrue(TEXT("Attack reaches majority of 0.9 within ~133ms"), State.SmoothedAmplitude01 > 0.75f);
	TestTrue(TEXT("Cadence phase advances smoothly while speaking"), State.CadencePhase > 0.05f);

	// Step downward release from current (~0.88) -> 0.0: smooth decay, slower than attack
	FAshfallAudioLipSyncMath::SetTargetEnvelope(State, 0.f, 0.5f);
	const float PeakBeforeRelease = State.SmoothedAmplitude01;
	FAshfallAudioLipSyncMath::Step(State, 1.f / 60.f, false, 7u);
	const float FirstReleaseStep = PeakBeforeRelease - State.SmoothedAmplitude01;
	TestTrue(TEXT("Release decays without snapping to zero"), State.SmoothedAmplitude01 > 0.4f);
	TestTrue(TEXT("Attack slope is steeper than release slope"), FirstAttackStep > FirstReleaseStep);

	for (int32 Frame = 0; Frame < 45; ++Frame)
	{
		FAshfallAudioLipSyncMath::Step(State, 1.f / 60.f, false, 7u);
	}
	TestTrue(TEXT("Release decays near zero after ~750ms"), State.SmoothedAmplitude01 < 0.02f);

	// Stale external envelope timeout releases cleanly even if caller stops pushing
	FAshfallAudioLipSyncMath::SetTargetEnvelope(State, 0.8f, 0.5f);
	for (int32 Frame = 0; Frame < 6; ++Frame)
	{
		FAshfallAudioLipSyncMath::Step(State, 1.f / 60.f, false, 7u);
	}
	TestTrue(TEXT("External envelope active while fresh"), State.bExternalEnvelopeActive);
	for (int32 Frame = 0; Frame < 40; ++Frame)
	{
		FAshfallAudioLipSyncMath::Step(State, 1.f / 60.f, false, 7u);
	}
	TestFalse(TEXT("Stale external envelope expires"), State.bExternalEnvelopeActive);
	TestTrue(TEXT("Amplitude releases after stale timeout"), State.SmoothedAmplitude01 < 0.05f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioLipSyncVisemesTest, "Ashfall.Face.AudioLipSync.SpectralAndCadenceVisemes", AshfallTests::Flags)
bool FAshfallAudioLipSyncVisemesTest::RunTest(const FString&)
{
	auto RunWith = [](float Amp01, float Spec01, float Phase, float Blink, float Yaw, float Warmth)
	{
		FAshfallFacialRigMath::FInput In;
		In.bSpeaking = Amp01 > 0.f;
		In.AudioAmplitude01 = Amp01;
		In.SpectralBalance01 = Spec01;
		In.SpeechPhase = Phase;
		In.SpeechIntensity = Amp01;
		In.BlinkAlpha = Blink;
		In.EyeYawDeg = Yaw;
		In.EyePitchDeg = -1.f;
		In.WarmthAlpha = Warmth;
		In.Seed = 42u;
		TArray<TPair<FName, float>> Out;
		FAshfallFacialRigMath::ComputeExpressionCurves(In, Out);
		return Out;
	};

	// 1. Silent audio envelope keeps mouth closed while preserving active-speaker blink/gaze/smile
	const TArray<TPair<FName, float>> Silent = RunWith(0.f, 0.5f, 0.8f, 0.65f, 6.0f, 1.0f);
	TestEqual(TEXT("Silent jawOpen == 0"), FindCurveValue(Silent, TEXT("CTRL_expressions_jawOpen")), 0.f, 1e-5f);
	TestEqual(TEXT("Silent mouthFunnel == 0"), FindCurveValue(Silent, TEXT("CTRL_expressions_mouthFunnel")), 0.f, 1e-5f);
	TestEqual(TEXT("Silent mouthPucker == 0"), FindCurveValue(Silent, TEXT("CTRL_expressions_mouthPucker")), 0.f, 1e-5f);
	TestEqual(TEXT("Silent mouthStretchL == 0"), FindCurveValue(Silent, TEXT("CTRL_expressions_mouthStretchL")), 0.f, 1e-5f);
	TestEqual(TEXT("Silent blink preserved"), FindCurveValue(Silent, TEXT("CTRL_expressions_eyeBlinkL")), 0.65f, 1e-4f);
	TestTrue(TEXT("Silent gaze preserved"), FindCurveValue(Silent, TEXT("CTRL_expressions_eyeLookRightL")) > 0.25f);
	TestTrue(TEXT("Silent warmth smile preserved"), FindCurveValue(Silent, TEXT("CTRL_expressions_mouthCornerPullL")) > 0.1f);

	// 2. Monotonic amplitude response + safe clamped ranges
	const TArray<TPair<FName, float>> Quiet = RunWith(0.25f, 0.5f, 0.8f, 0.2f, 3.0f, 0.8f);
	const TArray<TPair<FName, float>> Loud = RunWith(0.90f, 0.5f, 0.8f, 0.2f, 3.0f, 0.8f);
	const float JawQuiet = FindCurveValue(Quiet, TEXT("CTRL_expressions_jawOpen"));
	const float JawLoud = FindCurveValue(Loud, TEXT("CTRL_expressions_jawOpen"));
	TestTrue(TEXT("Quiet jawOpen > 0"), JawQuiet > 0.02f);
	TestTrue(TEXT("Loud jawOpen > Quiet jawOpen"), JawLoud > JawQuiet * 2.5f);
	TestTrue(TEXT("Loud jawOpen safely clamped <= 0.72"), JawLoud <= 0.72f + 1e-5f);

	for (const TPair<FName, float>& Pair : Loud)
	{
		TestTrue(TEXT("All curves finite and within [0..1]"), FMath::IsFinite(Pair.Value) && Pair.Value >= 0.f && Pair.Value <= 1.f);
	}

	// 3. Spectral balance shapes rounded (funnel/pucker) vs wide (stretchL/R)
	const TArray<TPair<FName, float>> LowSpec = RunWith(0.8f, 0.05f, 0.95f, 0.0f, 0.0f, 0.5f);
	const TArray<TPair<FName, float>> HighSpec = RunWith(0.8f, 0.95f, 0.95f, 0.0f, 0.0f, 0.5f);
	const float LowFunnel = FindCurveValue(LowSpec, TEXT("CTRL_expressions_mouthFunnel"));
	const float HighFunnel = FindCurveValue(HighSpec, TEXT("CTRL_expressions_mouthFunnel"));
	const float LowPucker = FindCurveValue(LowSpec, TEXT("CTRL_expressions_mouthPucker"));
	const float HighPucker = FindCurveValue(HighSpec, TEXT("CTRL_expressions_mouthPucker"));
	const float LowStretch = FindCurveValue(LowSpec, TEXT("CTRL_expressions_mouthStretchL"));
	const float HighStretch = FindCurveValue(HighSpec, TEXT("CTRL_expressions_mouthStretchL"));
	TestTrue(TEXT("Low spectral drives stronger mouthFunnel"), LowFunnel > HighFunnel);
	TestTrue(TEXT("Low spectral drives stronger mouthPucker"), LowPucker > HighPucker);
	TestTrue(TEXT("High spectral drives stronger mouthStretchL"), HighStretch > LowStretch);
	TestEqual(TEXT("StretchL matches StretchR"), HighStretch, FindCurveValue(HighSpec, TEXT("CTRL_expressions_mouthStretchR")), 1e-5f);
	TestEqual(TEXT("RigLogic quadrant funnel matches summary"), LowFunnel, FindCurveValue(LowSpec, TEXT("CTRL_expressions_mouthFunnelUL")), 1e-5f);
	TestEqual(TEXT("RigLogic quadrant purse matches pucker"), LowPucker, FindCurveValue(LowSpec, TEXT("CTRL_expressions_mouthLipsPurseUL")), 1e-5f);

	// 4. Nod pitch helper bounded in safe degrees
	const float NodActive = FAshfallFacialRigMath::ComputeSpeechNodPitchDeg(0.6f, 0.8f, 1.0f);
	const float NodIdle = FAshfallFacialRigMath::ComputeSpeechNodPitchDeg(0.6f, 0.0f, 0.0f);
	TestEqual(TEXT("Idle nod pitch is 0"), NodIdle, 0.f, 1e-5f);
	TestTrue(TEXT("Active speech nod bounded [-3.5, 3.5]"), FMath::Abs(NodActive) <= 3.5f + 1e-5f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallAudioLipSyncAnimInstanceTest, "Ashfall.Face.AudioLipSync.AnimInstanceSetterAndTick", AshfallTests::Flags)
bool FAshfallAudioLipSyncAnimInstanceTest::RunTest(const FString&)
{
	USkeletalMeshComponent* TempComp = NewObject<USkeletalMeshComponent>();
	if (USkeletalMesh* BrannFace = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Hero_Brann/Face/SKM_MHC_Hero_Brann_FaceMesh.SKM_MHC_Hero_Brann_FaceMesh")))
	{
		TempComp->SetSkeletalMesh(BrannFace);
	}
	UAshfallMetaHumanFaceAnimInstance* FaceAnim = NewObject<UAshfallMetaHumanFaceAnimInstance>(TempComp);
	TestNotNull(TEXT("FaceAnim created"), FaceAnim);
	FaceAnim->SetForceActiveSpeaker(true);
	FaceAnim->SetSpeechAudioEnvelope(0.85f, 0.2f);
	TestTrue(TEXT("Audio envelope marked active after SetSpeechAudioEnvelope"), FaceAnim->IsAudioEnvelopeDriven());

	float PrevAmp = FaceAnim->GetSmoothedSpeechAmplitude();
	for (int32 I = 0; I < 6; ++I)
	{
		FaceAnim->StepLipSync(1.f / 60.f, false);
		TestTrue(TEXT("Smoothed amplitude rises smoothly across StepLipSync"), FaceAnim->GetSmoothedSpeechAmplitude() > PrevAmp);
		PrevAmp = FaceAnim->GetSmoothedSpeechAmplitude();
	}
	TestTrue(TEXT("Spectral balance tracks toward 0.2"), FaceAnim->GetSmoothedSpectralBalance() < 0.45f);
	TestTrue(TEXT("Warmth/active speaker nod within safe range"), FMath::Abs(FaceAnim->GetSpeechNodPitchDeg()) <= 3.5f + 1e-4f);

	FaceAnim->SetSpeechAudioEnvelope(0.f, 0.5f);
	for (int32 I = 0; I < 30; ++I)
	{
		FaceAnim->StepLipSync(1.f / 60.f, false);
	}
	TestTrue(TEXT("Smoothed amplitude decays toward 0 on silence"), FaceAnim->GetSmoothedSpeechAmplitude() < 0.05f);

	FaceAnim->ResetSpeechAudioEnvelope();
	TestFalse(TEXT("Reset clears external envelope flag"), FaceAnim->IsAudioEnvelopeDriven());
	TestEqual(TEXT("Reset zeroes smoothed amplitude"), FaceAnim->GetSmoothedSpeechAmplitude(), 0.f, 1e-5f);
	return true;
}
#endif
