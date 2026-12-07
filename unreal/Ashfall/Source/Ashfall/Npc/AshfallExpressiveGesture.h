// Context-aware expressive body-language, idle stance, and speech gesture director for Ashfall characters.
// Replaces static palms-out looping talk animations with varied, personality- and context-driven postures,
// non-repeating asymmetric speech gestures modulated by live audio amplitude, and attentive listening cues.
#pragma once

#include "CoreMinimal.h"
#include "AI/AshfallSmartObjectBridge.h"
#include "AshfallExpressiveGesture.generated.h"

UENUM(BlueprintType)
enum class EAshfallDialogueMood : uint8
{
	Neutral,
	Warm,
	Urgent,
	Stern,
	Skeptical,
	Curious,
	Weary,
	Listening
};

UENUM(BlueprintType)
enum class EAshfallIdleStance : uint8
{
	RelaxedSides,
	HandsClaspedLow,
	ArmsCrossed,
	HandsOnHips,
	OneHandHip,
	ThinkingChin,
	HandsBehindBack,
	CounterLean,
	WarmHands,
	InspectWork
};

UENUM(BlueprintType)
enum class EAshfallSpeechGesture : uint8
{
	None,
	SingleBeatRight,
	SingleBeatLeft,
	OpenExplain,
	CountPoints,
	ChestSelf,
	PointForward,
	HaltPalm,
	DismissWave,
	ShrugBrief,
	TwoHandFrame,
	BeckonWave
};

UENUM(BlueprintType)
enum class EAshfallHandShape : uint8
{
	Relaxed = 0,
	OpenSoft = 1,
	OpenFlat = 2,
	PointIndex = 3,
	LooseFist = 4,
	PinchPrecision = 5
};

/** Per-frame context snapshot fed into FAshfallExpressiveGestureDirector::Step. */
struct ASHFALL_API FAshfallExpressiveContextInput
{
	FName SpeakerId;
	FString Activity;
	EAshfallSmartActivity SmartActivity = EAshfallSmartActivity::None;
	bool bInConversation = false;
	bool bActivelySpeaking = false;
	bool bIsBarking = false;
	bool bHasPartner = false;
	bool bIsMoving = false;
	bool bIsInAir = false;
	bool bHasFullBodyOverride = false;
	/** Normalized live voice amplitude [0..1], or < 0 when silent/unvoiced. */
	float VoiceEnvelope01 = -1.f;
	float TorsoClearanceCm = 19.f;
	uint32 PartnerSeed = 0u;
	float WorldTimeSeconds = 0.f;
};

/** Continuous smoothed expressive pose targets consumed by ControlRig and MetaHuman FaceAnimInstance. */
struct ASHFALL_API FAshfallExpressivePoseOutput
{
	/** X=LeftArmWeight [0..1], Y=RightArmWeight [0..1], Z=TorsoWeight [0..1]. */
	FVector ArmWeights = FVector::ZeroVector;
	/** Normalized shoulder-frame target: X=lateral (shoulder half-widths), Y=forward (arm lengths), Z=vertical (arm lengths from shoulder). */
	FVector LeftHandNorm = FVector(-1.f, 0.08f, -0.82f);
	FVector RightHandNorm = FVector(1.f, 0.08f, -0.82f);
	/** Anatomical elbow pole bias (Outward, Forward, Downward). */
	FVector LeftPoleBias = FVector(1.0f, 0.05f, -0.7f);
	FVector RightPoleBias = FVector(1.0f, 0.05f, -0.7f);
	/** X=PalmRollDeg (0=inward toward centerline, +70=palm up, -70=palm down), Y=WristPitchDeg, Z=float(EAshfallHandShape). */
	FVector LeftHandPose = FVector(0.f, 0.f, 0.f);
	FVector RightHandPose = FVector(0.f, 0.f, 0.f);
	/** X=PitchDeg (+forward lean), Y=YawDeg, Z=RollDeg. */
	FVector SpineAngles = FVector::ZeroVector;
	/** X=NodPitchDeg (+down), Y=ShakeYawDeg, Z=TiltRollDeg. */
	FVector HeadAngles = FVector::ZeroVector;
	/** Clavicle elevation [-0.35..1.0]. */
	float ShoulderShrug = 0.f;
	EAshfallDialogueMood FacialMood = EAshfallDialogueMood::Neutral;
	float FacialMoodIntensity = 0.f;
};

/** Stateful per-character expressive gesture & stance controller. */
struct ASHFALL_API FAshfallExpressiveGestureState
{
	uint32 Seed = 1u;
	EAshfallDialogueMood LineMood = EAshfallDialogueMood::Neutral;
	EAshfallSpeechGesture PendingPreferredGesture = EAshfallSpeechGesture::None;
	EAshfallIdleStance CurrentStance = EAshfallIdleStance::RelaxedSides;
	EAshfallSpeechGesture ActiveGesture = EAshfallSpeechGesture::None;
	float StanceTimer = 0.f;
	float NextStanceChangeAt = 10.f;
	float GestureElapsed = 0.f;
	float GestureDuration = 0.f;
	float GestureCooldown = 0.f;
	float SmoothedVoice01 = 0.f;
	float SpeechPhase = 0.f;
	float ListeningNodTimer = 3.f;
	float ListeningNodPulse = 0.f;
	bool bWasActivelySpeaking = false;
	bool bWasInConversation = false;
	bool bLeftDominantNext = false;
	TArray<EAshfallSpeechGesture, TInlineAllocator<4>> RecentGestures;
	FAshfallExpressivePoseOutput CurrentOutput;
};

/** Pure stateless context analyzer mapping speaker identity, text, barks, and activities to moods, gestures, and stances. */
struct ASHFALL_API FAshfallExpressiveContextAnalyzer
{
	static bool ParseMoodName(const FString& MoodStr, EAshfallDialogueMood& OutMood);
	static EAshfallDialogueMood ClassifyDialogueMood(
		FName SpeakerId,
		const FString& NodeId,
		const FString& Text,
		bool bIsBark = false,
		int32 BarkTriggerInt = 0,
		const FString& ExplicitMood = FString());
	static EAshfallSpeechGesture ClassifyIntentGestureHint(
		const FString& NodeId,
		const FString& Text,
		EAshfallDialogueMood Mood);
	static EAshfallIdleStance PickStanceForContext(
		FName SpeakerId,
		EAshfallSmartActivity SmartActivity,
		const FString& Activity,
		bool bInConversation,
		EAshfallDialogueMood Mood,
		uint32 RollSeed,
		int32 StanceCycleIndex);
};

/** Stateful director advancing expressive stances, non-repeating gestures, torso/head accents, and smooth damping. */
struct ASHFALL_API FAshfallExpressiveGestureDirector
{
	static void Initialize(FAshfallExpressiveGestureState& State, uint32 Seed);
	static void NotifyLine(
		FAshfallExpressiveGestureState& State,
		EAshfallDialogueMood Mood,
		EAshfallSpeechGesture PreferredGesture,
		bool bIsBark = false,
		float WorldTime = 0.f);
	static void Step(
		FAshfallExpressiveGestureState& State,
		const FAshfallExpressiveContextInput& Input,
		float DeltaSeconds,
		FAshfallExpressivePoseOutput& OutPose);

	static FString MoodToString(EAshfallDialogueMood Mood);
	static FString StanceToString(EAshfallIdleStance Stance);
	static FString GestureToString(EAshfallSpeechGesture Gesture);
};
