#pragma once

#include "CoreMinimal.h"
#include "AnimNode_RigLogic.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNodes/AnimNode_CopyPoseFromMesh.h"
#include "Npc/AshfallExpressiveGesture.h"
#include "AshfallMetaHumanFaceAnimInstance.generated.h"

class USkeletalMesh;

/**
 * Pure audio-envelope follower state for smooth attack/release lip-sync modulation without snapping.
 */
struct ASHFALL_API FAshfallAudioLipSyncState
{
	float TargetAmplitude01 = 0.f;
	float TargetSpectralBalance01 = 0.5f;
	float SmoothedAmplitude01 = 0.f;
	float SmoothedSpectral01 = 0.5f;
	float CadencePhase = 0.f;
	float EnvelopeFreshTimer = 0.f;
	bool bExternalEnvelopeActive = false;

	float AttackRate = 28.f;
	float ReleaseRate = 12.f;
	float SpectralRate = 14.f;
	float StaleTimeoutSec = 0.25f;
};

/**
 * Pure testable math helpers for audio-envelope-driven lip-sync smoothing and syllable cadence.
 */
struct ASHFALL_API FAshfallAudioLipSyncMath
{
	static void Reset(FAshfallAudioLipSyncState& State, float InitialPhase = 0.f);
	static void SetTargetEnvelope(FAshfallAudioLipSyncState& State, float Amplitude01, float SpectralBalance01 = 0.5f);
	static void Step(FAshfallAudioLipSyncState& State, float DeltaSeconds, bool bFallbackSpeaking, uint32 Seed = 1u);
};

/**
 * Pure facial expression curve generator producing MetaHuman RigLogic CTRL_expressions_* weights [0..1]
 * for syllable-modulated speech visemes, blinks, eye glances, brow emphasis, and attentive warmth.
 */
struct ASHFALL_API FAshfallFacialRigMath
{
	struct FInput
	{
		bool bSpeaking = false;
		float SpeechPhase = 0.f;
		float SpeechIntensity = 0.f;
		float BlinkAlpha = 0.f;
		float EyeYawDeg = 0.f;
		float EyePitchDeg = 0.f;
		float WarmthAlpha = 0.f;
		uint32 Seed = 1u;
		/** When >= 0, drives viseme energy directly from smoothed audio envelope [0..1]. */
		float AudioAmplitude01 = -1.f;
		/** Spectral brightness [0..1]: 0=dark/rounded (funnel/pucker), 0.5=neutral, 1=bright/wide (stretch). */
		float SpectralBalance01 = 0.5f;
		EAshfallDialogueMood Mood = EAshfallDialogueMood::Neutral;
		float MoodIntensity = 0.f;
	};

	static void ComputeExpressionCurves(const FInput& In, TArray<TPair<FName, float>>& OutCurves);
	static float ComputeSpeechNodPitchDeg(float SpeechPhase, float SpeakEnergy, float WarmthAlpha);
	static bool SkeletalMeshHasDNA(const USkeletalMesh* Mesh);
};

/**
 * Internal pose-link bridge feeding CopyPoseFromMesh + active CTRL_expressions_* curves into FAnimNode_RigLogic.
 */
USTRUCT()
struct ASHFALL_API FAshfallFaceCurveBridgeNode : public FAnimNode_Base
{
	GENERATED_BODY()

	FAnimNode_CopyPoseFromMesh* CopyPose = nullptr;
	const TArray<TPair<FName, float>>* Curves = nullptr;

	virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override;
	virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override;
	virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override;
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;
	virtual void GatherDebugData(FNodeDebugData& DebugData) override {}
};

/**
 * Worker-thread proxy driving a MetaHuman FaceMesh from its attached parent BodyMesh via
 * FAnimNode_CopyPoseFromMesh, running full FAnimNode_RigLogic when this character is the active
 * dialogue speaker and falling back to lightweight 4-bone blink/glance/jaw motion for background crowd NPCs.
 */
USTRUCT()
struct ASHFALL_API FAshfallMetaHumanFaceAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAshfallMetaHumanFaceAnimProxy() = default;
	explicit FAshfallMetaHumanFaceAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void CacheBones() override;
	virtual void UpdateAnimationNode(const FAnimationUpdateContext& InContext) override;
	virtual FAnimNode_Base* GetCustomRootNode() override;
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	FAnimNode_CopyPoseFromMesh CopyPose;
	FAshfallFaceCurveBridgeNode CurveBridge;
	FAnimNode_RigLogic RigLogicNode;
	TArray<TPair<FName, float>> ActiveCurves;

	bool bHasValidDNA = false;
	bool bActiveSpeakerRigLogic = false;
	float BlinkAlpha = 0.f;
	float EyeYawDeg = 0.f;
	float EyePitchDeg = 0.f;
	float SpeechOpenAlpha = 0.f;
};

/**
 * Native AnimInstance bound to assembled MetaHuman FaceMesh components so head/neck/spine
 * transforms follow the driving BodyMesh, activating full RigLogic facial deformation for the
 * active dialogue speaker while keeping the rest of the Ward crowd zero-RigLogic-cost.
 */
UCLASS(Transient, NotBlueprintable)
class ASHFALL_API UAshfallMetaHumanFaceAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** Forces active-speaker RigLogic evaluation (for QA / automation tests). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Face")
	void SetForceActiveSpeaker(bool bForce) { bForceActiveSpeaker = bForce; }

	/** Drives RigLogic lip-sync from normalized speech audio amplitude [0..1] and spectral balance [0..1]. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Face")
	void SetSpeechAudioEnvelope(float Amplitude01, float SpectralBalance01 = 0.5f);

	/** Clears external audio envelope input so lip-sync releases smoothly back to idle or fallback talking. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Face")
	void ResetSpeechAudioEnvelope();

	/** Sets the current expressive dialogue mood and blend intensity [0..1] for RigLogic facial expressions. */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Face")
	void SetDialogueMood(EAshfallDialogueMood InMood, float InIntensity = 1.f);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	EAshfallDialogueMood GetDialogueMood() const { return CurrentMood; }

	/** Advances blink, gaze, warmth, and audio-envelope lip-sync state without requiring a world tick (testable). */
	UFUNCTION(BlueprintCallable, Category = "Ashfall|Face")
	void StepLipSync(float DeltaSeconds, bool bFallbackSpeaking = false);

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	float GetSmoothedSpeechAmplitude() const { return AudioLipSync.SmoothedAmplitude01; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	float GetSmoothedSpectralBalance() const { return AudioLipSync.SmoothedSpectral01; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	float GetSpeechNodPitchDeg() const { return SpeechNodPitchDeg; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	bool IsAudioEnvelopeDriven() const { return AudioLipSync.bExternalEnvelopeActive; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	bool IsRigLogicActive() const { return bRigLogicActive; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	bool HasValidDNA() const { return bHasValidDNA; }

	UFUNCTION(BlueprintPure, Category = "Ashfall|Face")
	int32 GetActiveCurveCount() const { return ActiveCurveCount; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	float NextUnit();
	bool ComputeIsActiveSpeaker() const;

	uint32 PhaseSeed = 0x13579BDFu;
	float BlinkTimer = 3.2f;
	float BlinkProgress = -1.f;
	float BlinkDuration = 0.15f;
	float BlinkAlpha = 0.f;
	float GlanceTimer = 2.4f;
	float TargetEyeYawDeg = 0.f;
	float TargetEyePitchDeg = 0.f;
	float CurrentEyeYawDeg = 0.f;
	float CurrentEyePitchDeg = 0.f;
	float SpeechOpenAlpha = 0.f;
	float SpeechPhase = 0.f;
	float SpeechNodPitchDeg = 0.f;
	float WarmthAlpha = 0.f;
	EAshfallDialogueMood CurrentMood = EAshfallDialogueMood::Neutral;
	float TargetMoodIntensity = 0.f;
	float SmoothedMoodIntensity = 0.f;
	FAshfallAudioLipSyncState AudioLipSync;
	bool bForceActiveSpeaker = false;
	bool bHasValidDNA = false;
	bool bRigLogicActive = false;
	bool bForcedSpeakerLod = false;
	int32 ActiveCurveCount = 0;
};
