#include "Npc/AshfallExpressiveGesture.h"

#include "Npc/AshfallBarkDirector.h"

namespace
{
	uint32 MixHash(uint32 H)
	{
		H ^= H >> 16;
		H *= 0x7FEB352Du;
		H ^= H >> 15;
		H *= 0x846CA68Bu;
		H ^= H >> 16;
		return H | 1u;
	}

	float RandUnit(uint32& State)
	{
		State = State * 1664525u + 1013904223u;
		return float((State >> 8) & 0xFFFFu) / 65535.f;
	}

	bool ContainsAnyToken(const FString& HaystackLower, std::initializer_list<const TCHAR*> Tokens)
	{
		for (const TCHAR* Tok : Tokens)
		{
			if (HaystackLower.Contains(Tok, ESearchCase::CaseSensitive))
			{
				return true;
			}
		}
		return false;
	}

	enum class ESpeakerArchetype : uint8
	{
		Guard,
		MechanicWorker,
		DoctorElder,
		MerchantTownsfolk
	};

	ESpeakerArchetype ClassifySpeakerArchetype(FName SpeakerId)
	{
		const FString Low = SpeakerId.ToString().ToLower();
		if (ContainsAnyToken(Low, { TEXT("ossa"), TEXT("rell"), TEXT("watch"), TEXT("guard"), TEXT("patrol"), TEXT("veteran") }))
		{
			return ESpeakerArchetype::Guard;
		}
		if (ContainsAnyToken(Low, { TEXT("brann"), TEXT("torr"), TEXT("kess"), TEXT("oren"), TEXT("daro"), TEXT("fitter"), TEXT("worker"), TEXT("mechanic") }))
		{
			return ESpeakerArchetype::MechanicWorker;
		}
		if (ContainsAnyToken(Low, { TEXT("dr_lee"), TEXT("lee"), TEXT("linn"), TEXT("pell") }))
		{
			return ESpeakerArchetype::DoctorElder;
		}
		return ESpeakerArchetype::MerchantTownsfolk;
	}

	struct FStancePose
	{
		FVector ArmWeights;
		FVector LeftHand;
		FVector RightHand;
		FVector LeftPole;
		FVector RightPole;
		FVector LeftPose;
		FVector RightPose;
		FVector SpineAngles;
		float ShoulderShrug = 0.f;
	};

	FStancePose EvaluateStancePose(EAshfallIdleStance Stance, float TorsoClearanceCm, float TimeSec, uint32 Seed)
	{
		FStancePose P;
		const float ClearBoost = FMath::Clamp((TorsoClearanceCm - 17.f) * 0.015f, 0.f, 0.14f);
		const float Phase = float(Seed & 0xFFu) * 0.07f;
		const float SlowWave = FMath::Sin(TimeSec * 1.15f + Phase);
		const float SlowWave2 = FMath::Cos(TimeSec * 0.85f + Phase * 1.3f);

		switch (Stance)
		{
		case EAshfallIdleStance::HandsClaspedLow:
			P.ArmWeights = FVector(0.90f, 0.90f, 0.30f);
			P.LeftHand = FVector(0.18f, 0.28f + ClearBoost * 0.5f, -0.68f);
			P.RightHand = FVector(-0.18f, 0.29f + ClearBoost * 0.5f, -0.68f);
			P.LeftPole = FVector(0.85f, 0.05f, -0.75f);
			P.RightPole = FVector(0.85f, 0.05f, -0.75f);
			P.LeftPose = FVector(-10.f, -8.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(-12.f, -8.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector(1.0f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::ArmsCrossed:
			P.ArmWeights = FVector(0.92f, 0.92f, 0.45f);
			P.LeftHand = FVector(0.52f, 0.28f + ClearBoost, -0.38f);
			P.RightHand = FVector(-0.52f, 0.33f + ClearBoost, -0.33f);
			P.LeftPole = FVector(1.05f, 0.15f, -0.70f);
			P.RightPole = FVector(1.05f, 0.15f, -0.70f);
			P.LeftPose = FVector(-35.f, -10.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(-35.f, -10.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector(-1.5f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::HandsOnHips:
			P.ArmWeights = FVector(0.88f, 0.88f, 0.45f);
			P.LeftHand = FVector(-(1.02f + ClearBoost * 1.4f), 0.04f, -0.66f);
			P.RightHand = FVector(1.02f + ClearBoost * 1.4f, 0.04f, -0.66f);
			P.LeftPole = FVector(1.25f, -0.25f, -0.35f);
			P.RightPole = FVector(1.25f, -0.25f, -0.35f);
			P.LeftPose = FVector(-20.f, -15.f, float(EAshfallHandShape::LooseFist));
			P.RightPose = FVector(-20.f, -15.f, float(EAshfallHandShape::LooseFist));
			P.SpineAngles = FVector(-1.0f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::OneHandHip:
			P.ArmWeights = FVector(0.88f, 0.0f, 0.35f);
			P.LeftHand = FVector(-(1.02f + ClearBoost * 1.4f), 0.04f, -0.66f);
			P.RightHand = FVector(1.0f, 0.10f, -0.82f);
			P.LeftPole = FVector(1.25f, -0.25f, -0.35f);
			P.RightPole = FVector(0.90f, 0.05f, -0.80f);
			P.LeftPose = FVector(-20.f, -15.f, float(EAshfallHandShape::LooseFist));
			P.RightPose = FVector(0.f, 0.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector(0.f, -2.5f, -1.5f);
			break;

		case EAshfallIdleStance::ThinkingChin:
			P.ArmWeights = FVector(0.86f, 0.92f, 0.40f);
			P.LeftHand = FVector(0.32f, 0.26f + ClearBoost * 0.7f, -0.42f);
			P.RightHand = FVector(0.14f, 0.25f, 0.07f);
			P.LeftPole = FVector(0.95f, 0.15f, -0.70f);
			P.RightPole = FVector(0.80f, 0.45f, -0.55f);
			P.LeftPose = FVector(-28.f, -8.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(12.f, 18.f, float(EAshfallHandShape::PinchPrecision));
			P.SpineAngles = FVector(2.0f, -2.0f, 0.f);
			break;

		case EAshfallIdleStance::HandsBehindBack:
			P.ArmWeights = FVector(0.88f, 0.88f, 0.40f);
			P.LeftHand = FVector(0.22f, -0.22f, -0.68f);
			P.RightHand = FVector(-0.22f, -0.22f, -0.68f);
			P.LeftPole = FVector(0.80f, -0.85f, -0.50f);
			P.RightPole = FVector(0.80f, -0.85f, -0.50f);
			P.LeftPose = FVector(10.f, -6.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(10.f, -6.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector(-2.0f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::CounterLean:
			P.ArmWeights = FVector(0.82f, 0.82f, 0.75f);
			P.LeftHand = FVector(-0.74f, 0.28f, -0.62f);
			P.RightHand = FVector(0.74f, 0.28f, -0.62f);
			P.LeftPole = FVector(0.85f, -0.10f, -0.75f);
			P.RightPole = FVector(0.85f, -0.10f, -0.75f);
			P.LeftPose = FVector(-55.f, -15.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(-55.f, -15.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector(5.5f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::WarmHands:
			P.ArmWeights = FVector(0.92f, 0.92f, 0.65f);
			P.LeftHand = FVector(-0.26f + SlowWave2 * 0.04f, 0.44f + SlowWave * 0.03f, -0.44f + SlowWave * 0.02f);
			P.RightHand = FVector(0.26f - SlowWave2 * 0.04f, 0.44f - SlowWave * 0.03f, -0.44f - SlowWave * 0.02f);
			P.LeftPole = FVector(0.80f, 0.15f, -0.80f);
			P.RightPole = FVector(0.80f, 0.15f, -0.80f);
			P.LeftPose = FVector(-40.f, 5.f, float(EAshfallHandShape::OpenSoft));
			P.RightPose = FVector(-40.f, 5.f, float(EAshfallHandShape::OpenSoft));
			P.SpineAngles = FVector(5.0f, 0.f, 0.f);
			break;

		case EAshfallIdleStance::InspectWork:
			P.ArmWeights = FVector(0.86f, 0.90f, 0.65f);
			P.LeftHand = FVector(-0.42f, 0.41f + SlowWave * 0.03f, -0.49f);
			P.RightHand = FVector(0.30f + SlowWave2 * 0.05f, 0.47f, -0.43f + SlowWave * 0.03f);
			P.LeftPole = FVector(0.90f, 0.10f, -0.75f);
			P.RightPole = FVector(0.90f, 0.15f, -0.75f);
			P.LeftPose = FVector(-35.f, 0.f, float(EAshfallHandShape::LooseFist));
			P.RightPose = FVector(-20.f, 8.f, float(EAshfallHandShape::PinchPrecision));
			P.SpineAngles = FVector(5.5f, -2.0f, 0.f);
			break;

		case EAshfallIdleStance::RelaxedSides:
		default:
			P.ArmWeights = FVector::ZeroVector;
			P.LeftHand = FVector(-1.05f, 0.08f, -0.82f);
			P.RightHand = FVector(1.05f, 0.08f, -0.82f);
			P.LeftPole = FVector(1.0f, 0.05f, -0.75f);
			P.RightPole = FVector(1.0f, 0.05f, -0.75f);
			P.LeftPose = FVector(0.f, 0.f, float(EAshfallHandShape::Relaxed));
			P.RightPose = FVector(0.f, 0.f, float(EAshfallHandShape::Relaxed));
			P.SpineAngles = FVector::ZeroVector;
			break;
		}
		return P;
	}

	void BuildGesturePool(EAshfallDialogueMood Mood, TArray<EAshfallSpeechGesture, TInlineAllocator<8>>& OutPool)
	{
		OutPool.Reset();
		switch (Mood)
		{
		case EAshfallDialogueMood::Urgent:
			OutPool.Add(EAshfallSpeechGesture::HaltPalm);
			OutPool.Add(EAshfallSpeechGesture::PointForward);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatRight);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatLeft);
			OutPool.Add(EAshfallSpeechGesture::TwoHandFrame);
			break;
		case EAshfallDialogueMood::Stern:
			OutPool.Add(EAshfallSpeechGesture::HaltPalm);
			OutPool.Add(EAshfallSpeechGesture::PointForward);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatRight);
			OutPool.Add(EAshfallSpeechGesture::DismissWave);
			break;
		case EAshfallDialogueMood::Skeptical:
			OutPool.Add(EAshfallSpeechGesture::DismissWave);
			OutPool.Add(EAshfallSpeechGesture::ShrugBrief);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatLeft);
			OutPool.Add(EAshfallSpeechGesture::OpenExplain);
			break;
		case EAshfallDialogueMood::Curious:
			OutPool.Add(EAshfallSpeechGesture::ShrugBrief);
			OutPool.Add(EAshfallSpeechGesture::OpenExplain);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatRight);
			OutPool.Add(EAshfallSpeechGesture::CountPoints);
			break;
		case EAshfallDialogueMood::Warm:
			OutPool.Add(EAshfallSpeechGesture::OpenExplain);
			OutPool.Add(EAshfallSpeechGesture::ChestSelf);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatRight);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatLeft);
			OutPool.Add(EAshfallSpeechGesture::TwoHandFrame);
			break;
		case EAshfallDialogueMood::Weary:
			OutPool.Add(EAshfallSpeechGesture::DismissWave);
			OutPool.Add(EAshfallSpeechGesture::ShrugBrief);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatLeft);
			OutPool.Add(EAshfallSpeechGesture::ChestSelf);
			break;
		case EAshfallDialogueMood::Neutral:
		default:
			OutPool.Add(EAshfallSpeechGesture::SingleBeatRight);
			OutPool.Add(EAshfallSpeechGesture::SingleBeatLeft);
			OutPool.Add(EAshfallSpeechGesture::OpenExplain);
			OutPool.Add(EAshfallSpeechGesture::CountPoints);
			OutPool.Add(EAshfallSpeechGesture::TwoHandFrame);
			break;
		}
	}

	float ComputeGestureDuration(EAshfallSpeechGesture Gesture, uint32& Rng)
	{
		switch (Gesture)
		{
		case EAshfallSpeechGesture::ShrugBrief:
			return 0.85f + RandUnit(Rng) * 0.25f;
		case EAshfallSpeechGesture::HaltPalm:
		case EAshfallSpeechGesture::PointForward:
		case EAshfallSpeechGesture::DismissWave:
			return 1.25f + RandUnit(Rng) * 0.45f;
		case EAshfallSpeechGesture::CountPoints:
		case EAshfallSpeechGesture::TwoHandFrame:
			return 1.65f + RandUnit(Rng) * 0.65f;
		case EAshfallSpeechGesture::BeckonWave:
			return 1.50f;
		default:
			return 1.25f + RandUnit(Rng) * 0.55f;
		}
	}

	void ApplySpeechGestureOverlay(
		EAshfallSpeechGesture Gesture,
		float Progress01,
		float ElapsedSec,
		float VoiceEnergy01,
		bool bUseLeftMirror,
		float TorsoClearanceCm,
		FStancePose& InOutPose,
		FVector& InOutHeadAngles)
	{
		if (Gesture == EAshfallSpeechGesture::None)
		{
			return;
		}

		// Smooth ease-in / hold / ease-out envelope.
		float Env = 1.f;
		if (Progress01 < 0.22f)
		{
			Env = FMath::SmoothStep(0.f, 0.22f, Progress01);
		}
		else if (Progress01 > 0.72f)
		{
			Env = 1.f - FMath::SmoothStep(0.72f, 1.f, Progress01);
		}
		if (Env <= 0.001f)
		{
			return;
		}

		const float ClearBoost = FMath::Clamp((TorsoClearanceCm - 17.f) * 0.012f, 0.f, 0.12f);
		const float BeatWave = FMath::Sin(ElapsedSec * 5.8f) * (0.5f + 0.5f * VoiceEnergy01);
		const float MicroZ = 0.045f * BeatWave;
		const float MicroFwd = 0.03f * FMath::Cos(ElapsedSec * 4.4f) * (0.4f + 0.6f * VoiceEnergy01);

		auto BlendArm = [&](bool bLeft, const FVector& HandTarget, const FVector& PoleTarget, const FVector& HandPoseTarget, float ArmAlpha)
		{
			const float W = FMath::Clamp(Env * ArmAlpha, 0.f, 1.f);
			if (bLeft)
			{
				InOutPose.ArmWeights.X = FMath::Max(InOutPose.ArmWeights.X, W);
				InOutPose.LeftHand = FMath::Lerp(InOutPose.LeftHand, HandTarget, W);
				InOutPose.LeftPole = FMath::Lerp(InOutPose.LeftPole, PoleTarget, W);
				InOutPose.LeftPose = FMath::Lerp(InOutPose.LeftPose, HandPoseTarget, W);
			}
			else
			{
				InOutPose.ArmWeights.Y = FMath::Max(InOutPose.ArmWeights.Y, W);
				InOutPose.RightHand = FMath::Lerp(InOutPose.RightHand, HandTarget, W);
				InOutPose.RightPole = FMath::Lerp(InOutPose.RightPole, PoleTarget, W);
				InOutPose.RightPose = FMath::Lerp(InOutPose.RightPose, HandPoseTarget, W);
			}
		};

		// Off-hand resting anchor when a one-handed gesture interrupts a two-hand locked stance (like ArmsCrossed).
		auto RelaxOffHandIfLocked = [&](bool bOffLeft)
		{
			const float OffWeight = bOffLeft ? InOutPose.ArmWeights.X : InOutPose.ArmWeights.Y;
			if (OffWeight > 0.5f)
			{
				const float Side = bOffLeft ? -1.f : 1.f;
				BlendArm(
					bOffLeft,
					FVector(Side * (0.72f + ClearBoost), 0.20f, -0.68f),
					FVector(0.95f, 0.f, -0.75f),
					FVector(-12.f, 0.f, float(EAshfallHandShape::Relaxed)),
					0.82f);
			}
		};

		switch (Gesture)
		{
		case EAshfallSpeechGesture::SingleBeatRight:
			BlendArm(
				false,
				FVector(0.88f + ClearBoost, 0.36f + MicroFwd, -0.38f + MicroZ),
				FVector(0.95f, -0.05f, -0.75f),
				FVector(16.f, 10.f, float(EAshfallHandShape::OpenSoft)),
				0.94f);
			RelaxOffHandIfLocked(true);
			InOutPose.SpineAngles += FVector(1.5f, 3.0f, 0.f) * Env;
			break;

		case EAshfallSpeechGesture::SingleBeatLeft:
			BlendArm(
				true,
				FVector(-(0.88f + ClearBoost), 0.36f + MicroFwd, -0.38f + MicroZ),
				FVector(0.95f, -0.05f, -0.75f),
				FVector(16.f, 10.f, float(EAshfallHandShape::OpenSoft)),
				0.94f);
			RelaxOffHandIfLocked(false);
			InOutPose.SpineAngles += FVector(1.5f, -3.0f, 0.f) * Env;
			break;

		case EAshfallSpeechGesture::OpenExplain:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			BlendArm(
				bLeft,
				FVector(Side * (0.98f + ClearBoost), 0.34f + MicroFwd, -0.34f + MicroZ),
				FVector(1.05f, -0.10f, -0.70f),
				FVector(42.f, 12.f, float(EAshfallHandShape::OpenSoft)),
				0.95f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(2.0f, Side * 4.0f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::CountPoints:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			const float StepBeat = FMath::Sin(ElapsedSec * 6.8f);
			BlendArm(
				bLeft,
				FVector(Side * (0.62f + ClearBoost), 0.39f, -0.26f + StepBeat * 0.055f),
				FVector(0.85f, 0.05f, -0.75f),
				FVector(8.f, 16.f, float(EAshfallHandShape::PinchPrecision)),
				0.96f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(1.5f, Side * 2.5f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::ChestSelf:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			BlendArm(
				bLeft,
				FVector(Side * 0.14f, 0.24f + ClearBoost, -0.24f + MicroZ * 0.4f),
				FVector(0.95f, 0.05f, -0.75f),
				FVector(-12.f, 14.f, float(EAshfallHandShape::OpenSoft)),
				0.94f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(1.5f, -Side * 2.0f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::PointForward:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			BlendArm(
				bLeft,
				FVector(Side * 0.58f, 0.66f + MicroFwd * 0.5f, -0.14f + MicroZ * 0.4f),
				FVector(0.85f, 0.15f, -0.70f),
				FVector(-24.f, 6.f, float(EAshfallHandShape::PointIndex)),
				0.96f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(2.5f, Side * 5.0f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::HaltPalm:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			BlendArm(
				bLeft,
				FVector(Side * 0.64f, 0.54f, -0.10f + MicroZ * 0.3f),
				FVector(0.90f, 0.10f, -0.75f),
				FVector(-40.f, 36.f, float(EAshfallHandShape::OpenFlat)),
				0.96f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(-1.5f, Side * 3.5f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::DismissWave:
		{
			const bool bLeft = bUseLeftMirror;
			const float Side = bLeft ? -1.f : 1.f;
			const float Flick = FMath::Sin(ElapsedSec * 7.2f);
			BlendArm(
				bLeft,
				FVector(Side * (0.96f + Flick * 0.14f), 0.34f, -0.34f + FMath::Abs(Flick) * 0.04f),
				FVector(1.05f, -0.05f, -0.75f),
				FVector(-32.f + Flick * 16.f, 12.f, float(EAshfallHandShape::OpenSoft)),
				0.92f);
			RelaxOffHandIfLocked(!bLeft);
			InOutPose.SpineAngles += FVector(-1.0f, -Side * 3.5f, 0.f) * Env;
			InOutHeadAngles.Y += -Side * 5.0f * Env;
			break;
		}

		case EAshfallSpeechGesture::ShrugBrief:
		{
			InOutPose.ShoulderShrug = FMath::Max(InOutPose.ShoulderShrug, 0.68f * Env);
			BlendArm(
				true,
				FVector(-(1.12f + ClearBoost), 0.24f, -0.46f + MicroZ * 0.4f),
				FVector(1.10f, -0.15f, -0.70f),
				FVector(26.f, 10.f, float(EAshfallHandShape::OpenSoft)),
				0.88f);
			BlendArm(
				false,
				FVector(1.16f + ClearBoost, 0.26f, -0.43f + MicroZ * 0.4f),
				FVector(1.10f, -0.15f, -0.70f),
				FVector(32.f, 12.f, float(EAshfallHandShape::OpenSoft)),
				0.90f);
			InOutHeadAngles.Z += (bUseLeftMirror ? -5.5f : 5.5f) * Env;
			break;
		}

		case EAshfallSpeechGesture::TwoHandFrame:
		{
			// Palms face inward toward each other (PalmRollDeg = 0..8), never palms flat out.
			BlendArm(
				true,
				FVector(-(0.76f + ClearBoost), 0.36f + MicroFwd, -0.36f + MicroZ),
				FVector(0.90f, 0.05f, -0.75f),
				FVector(4.f, 10.f, float(EAshfallHandShape::OpenSoft)),
				0.92f);
			BlendArm(
				false,
				FVector(0.76f + ClearBoost, 0.38f + MicroFwd, -0.33f - MicroZ * 0.5f),
				FVector(0.90f, 0.05f, -0.75f),
				FVector(6.f, 12.f, float(EAshfallHandShape::OpenSoft)),
				0.94f);
			InOutPose.SpineAngles += FVector(2.0f, 0.f, 0.f) * Env;
			break;
		}

		case EAshfallSpeechGesture::BeckonWave:
		{
			const float Wave = FMath::Sin(ElapsedSec * 5.4f);
			BlendArm(
				false,
				FVector(0.74f, 0.38f - Wave * 0.14f, 0.06f + Wave * 0.05f),
				FVector(1.05f, 0.10f, -0.60f),
				FVector(55.f, 18.f + Wave * 12.f, float(EAshfallHandShape::OpenSoft)),
				0.95f);
			RelaxOffHandIfLocked(true);
			break;
		}

		default:
			break;
		}
	}
}

bool FAshfallExpressiveContextAnalyzer::ParseMoodName(const FString& MoodStr, EAshfallDialogueMood& OutMood)
{
	const FString Clean = MoodStr.TrimStartAndEnd().ToLower();
	if (Clean.IsEmpty())
	{
		return false;
	}
	if (Clean == TEXT("neutral")) { OutMood = EAshfallDialogueMood::Neutral; return true; }
	if (Clean == TEXT("warm") || Clean == TEXT("friendly") || Clean == TEXT("gentle")) { OutMood = EAshfallDialogueMood::Warm; return true; }
	if (Clean == TEXT("urgent") || Clean == TEXT("alert") || Clean == TEXT("tense")) { OutMood = EAshfallDialogueMood::Urgent; return true; }
	if (Clean == TEXT("stern") || Clean == TEXT("firm") || Clean == TEXT("serious")) { OutMood = EAshfallDialogueMood::Stern; return true; }
	if (Clean == TEXT("skeptical") || Clean == TEXT("gruff") || Clean == TEXT("wry")) { OutMood = EAshfallDialogueMood::Skeptical; return true; }
	if (Clean == TEXT("curious") || Clean == TEXT("inquisitive")) { OutMood = EAshfallDialogueMood::Curious; return true; }
	if (Clean == TEXT("weary") || Clean == TEXT("tired") || Clean == TEXT("sad")) { OutMood = EAshfallDialogueMood::Weary; return true; }
	if (Clean == TEXT("listening") || Clean == TEXT("attentive")) { OutMood = EAshfallDialogueMood::Listening; return true; }
	return false;
}

EAshfallDialogueMood FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
	FName SpeakerId,
	const FString& NodeId,
	const FString& Text,
	bool bIsBark,
	int32 BarkTriggerInt,
	const FString& ExplicitMood)
{
	EAshfallDialogueMood Parsed = EAshfallDialogueMood::Neutral;
	if (ParseMoodName(ExplicitMood, Parsed))
	{
		return Parsed;
	}

	const FString IdLow = NodeId.ToLower();
	const FString TextLow = Text.ToLower();
	const FString SpkLow = SpeakerId.ToString().ToLower();

	if (bIsBark)
	{
		const EAshfallBarkTrigger Trig = static_cast<EAshfallBarkTrigger>(FMath::Clamp(BarkTriggerInt, 0, int32(EAshfallBarkTrigger::Bump)));
		if (Trig == EAshfallBarkTrigger::Weapon)
		{
			return EAshfallDialogueMood::Stern;
		}
		if (Trig == EAshfallBarkTrigger::Bump)
		{
			return ContainsAnyToken(SpkLow, { TEXT("ossa"), TEXT("rell"), TEXT("brann") })
				? EAshfallDialogueMood::Stern
				: EAshfallDialogueMood::Urgent;
		}
	}

	if (ContainsAnyToken(IdLow, { TEXT("bot_ping"), TEXT("id_lee_check"), TEXT("conflict"), TEXT("alert"), TEXT("breach"), TEXT("medrun") })
		|| Text.Contains(TEXT("!"))
		|| ContainsAnyToken(TextLow, { TEXT("wait"), TEXT("hold up"), TEXT("hold still"), TEXT("hold right"), TEXT("watch "), TEXT("careful"), TEXT("danger"), TEXT("spiked"), TEXT("hurt"), TEXT("bolt through"), TEXT("stay still") }))
	{
		return EAshfallDialogueMood::Urgent;
	}

	if (ContainsAnyToken(IdLow, { TEXT("no_armour"), TEXT("refuse") })
		|| ContainsAnyToken(TextLow, { TEXT("not from me"), TEXT("don't mistake"), TEXT("never"), TEXT("forget"), TEXT("one good reason"), TEXT("if it turns"), TEXT("on your tally") }))
	{
		return EAshfallDialogueMood::Skeptical;
	}

	if (Text.Contains(TEXT("?"))
		|| ContainsAnyToken(TextLow, { TEXT("did you"), TEXT("how is"), TEXT("what "), TEXT("why "), TEXT("wonder") }))
	{
		return EAshfallDialogueMood::Curious;
	}

	if (ContainsAnyToken(IdLow, { TEXT("waking_bed"), TEXT("welcome"), TEXT("thank"), TEXT("gift") })
		|| ContainsAnyToken(TextLow, { TEXT("welcome"), TEXT("safe"), TEXT("you're going to be okay"), TEXT("glad to"), TEXT("thank"), TEXT("good—"), TEXT("good,"), TEXT("fresh seals"), TEXT("garden"), TEXT("soup"), TEXT("steady on your feet") }))
	{
		return EAshfallDialogueMood::Warm;
	}

	if (Text.Contains(TEXT("..."))
		|| ContainsAnyToken(TextLow, { TEXT("years"), TEXT("tired"), TEXT("lost"), TEXT("wreckage"), TEXT("pre-fall"), TEXT("ration"), TEXT("dust") }))
	{
		return EAshfallDialogueMood::Weary;
	}

	const ESpeakerArchetype Arch = ClassifySpeakerArchetype(SpeakerId);
	if (Arch == ESpeakerArchetype::Guard)
	{
		return EAshfallDialogueMood::Stern;
	}
	if (Arch == ESpeakerArchetype::DoctorElder)
	{
		return SpkLow.Contains(TEXT("lee")) ? EAshfallDialogueMood::Warm : EAshfallDialogueMood::Neutral;
	}
	if (Arch == ESpeakerArchetype::MechanicWorker)
	{
		return EAshfallDialogueMood::Skeptical;
	}
	return ContainsAnyToken(SpkLow, { TEXT("mira"), TEXT("tamsin"), TEXT("nadje") })
		? EAshfallDialogueMood::Warm
		: EAshfallDialogueMood::Neutral;
}

EAshfallSpeechGesture FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(
	const FString& NodeId,
	const FString& Text,
	EAshfallDialogueMood Mood)
{
	const FString IdLow = NodeId.ToLower();
	const FString TextLow = Text.ToLower();

	if (ContainsAnyToken(TextLow, { TEXT("hold up"), TEXT("hold right"), TEXT("hold still"), TEXT("stay still"), TEXT("wait—"), TEXT("wait "), TEXT("stop"), TEXT("careful") }))
	{
		return EAshfallSpeechGesture::HaltPalm;
	}
	if (ContainsAnyToken(TextLow, { TEXT("over here"), TEXT("beyond"), TEXT("west gate"), TEXT("western"), TEXT("east gate"), TEXT("out the door"), TEXT("out in the desert"), TEXT("beneath the"), TEXT("there!"), TEXT("look ") }))
	{
		return EAshfallSpeechGesture::PointForward;
	}
	if (ContainsAnyToken(TextLow, { TEXT("not from me"), TEXT("don't mistake"), TEXT("forget"), TEXT("never done that") }))
	{
		return EAshfallSpeechGesture::DismissWave;
	}
	if (ContainsAnyToken(IdLow, { TEXT("waking_bed") })
		|| ContainsAnyToken(TextLow, { TEXT("i took a chance"), TEXT("i've left"), TEXT("my infirmary"), TEXT("my gate"), TEXT("i kept them"), TEXT("i sell"), TEXT("i can buy") }))
	{
		return EAshfallSpeechGesture::ChestSelf;
	}
	if (Text.Contains(TEXT("?")) || Mood == EAshfallDialogueMood::Curious)
	{
		return EAshfallSpeechGesture::ShrugBrief;
	}
	if (ContainsAnyToken(TextLow, { TEXT("lattice"), TEXT("anchor"), TEXT("optic"), TEXT("capacity"), TEXT("module"), TEXT("seed stock"), TEXT("filter cloth") }))
	{
		return EAshfallSpeechGesture::CountPoints;
	}
	return EAshfallSpeechGesture::None;
}

EAshfallIdleStance FAshfallExpressiveContextAnalyzer::PickStanceForContext(
	FName SpeakerId,
	EAshfallSmartActivity SmartActivity,
	const FString& Activity,
	bool bInConversation,
	EAshfallDialogueMood Mood,
	uint32 RollSeed,
	int32 StanceCycleIndex)
{
	if (!bInConversation)
	{
		switch (SmartActivity)
		{
		case EAshfallSmartActivity::CookfireWarm:
			return EAshfallIdleStance::WarmHands;
		case EAshfallSmartActivity::RailingLean:
			return EAshfallIdleStance::CounterLean;
		case EAshfallSmartActivity::MarketBrowse:
			return ((RollSeed + uint32(StanceCycleIndex)) & 1u) == 0u
				? EAshfallIdleStance::ThinkingChin
				: EAshfallIdleStance::HandsClaspedLow;
		case EAshfallSmartActivity::AwningShelter:
			return ((RollSeed + uint32(StanceCycleIndex)) & 1u) == 0u
				? EAshfallIdleStance::ArmsCrossed
				: EAshfallIdleStance::HandsOnHips;
		case EAshfallSmartActivity::WeldStation:
		case EAshfallSmartActivity::UnderVehicleWork:
		case EAshfallSmartActivity::EngineDiagnose:
		case EAshfallSmartActivity::BenchFabricate:
			return EAshfallIdleStance::InspectWork;
		case EAshfallSmartActivity::CargoLoad:
			return EAshfallIdleStance::HandsOnHips;
		default:
			break;
		}

		const FString ActLow = Activity.ToLower();
		if (ContainsAnyToken(ActLow, { TEXT("weld"), TEXT("bench"), TEXT("diagnose"), TEXT("work"), TEXT("repair") }))
		{
			return EAshfallIdleStance::InspectWork;
		}
		if (ContainsAnyToken(ActLow, { TEXT("warm"), TEXT("cookfire") }))
		{
			return EAshfallIdleStance::WarmHands;
		}
		if (ContainsAnyToken(ActLow, { TEXT("rail"), TEXT("lean") }))
		{
			return EAshfallIdleStance::CounterLean;
		}
	}

	if (bInConversation)
	{
		if (Mood == EAshfallDialogueMood::Listening)
		{
			static const EAshfallIdleStance ListenPool[] = {
				EAshfallIdleStance::HandsClaspedLow,
				EAshfallIdleStance::OneHandHip,
				EAshfallIdleStance::RelaxedSides,
				EAshfallIdleStance::ThinkingChin,
				EAshfallIdleStance::ArmsCrossed
			};
			const uint32 H = MixHash(RollSeed ^ uint32(StanceCycleIndex * 131));
			return ListenPool[H % UE_ARRAY_COUNT(ListenPool)];
		}
		if (Mood == EAshfallDialogueMood::Stern || Mood == EAshfallDialogueMood::Skeptical)
		{
			static const EAshfallIdleStance SternPool[] = {
				EAshfallIdleStance::ArmsCrossed,
				EAshfallIdleStance::HandsOnHips,
				EAshfallIdleStance::OneHandHip,
				EAshfallIdleStance::HandsBehindBack
			};
			const uint32 H = MixHash(RollSeed ^ uint32(StanceCycleIndex * 97));
			return SternPool[H % UE_ARRAY_COUNT(SternPool)];
		}
	}

	const ESpeakerArchetype Arch = ClassifySpeakerArchetype(SpeakerId);
	const uint32 H = MixHash(RollSeed ^ uint32(StanceCycleIndex * 73));
	switch (Arch)
	{
	case ESpeakerArchetype::Guard:
	{
		static const EAshfallIdleStance Pool[] = {
			EAshfallIdleStance::ArmsCrossed,
			EAshfallIdleStance::HandsOnHips,
			EAshfallIdleStance::OneHandHip,
			EAshfallIdleStance::HandsBehindBack,
			EAshfallIdleStance::RelaxedSides
		};
		return Pool[H % UE_ARRAY_COUNT(Pool)];
	}
	case ESpeakerArchetype::MechanicWorker:
	{
		static const EAshfallIdleStance Pool[] = {
			EAshfallIdleStance::ArmsCrossed,
			EAshfallIdleStance::HandsOnHips,
			EAshfallIdleStance::OneHandHip,
			EAshfallIdleStance::CounterLean,
			EAshfallIdleStance::RelaxedSides
		};
		return Pool[H % UE_ARRAY_COUNT(Pool)];
	}
	case ESpeakerArchetype::DoctorElder:
	{
		static const EAshfallIdleStance Pool[] = {
			EAshfallIdleStance::HandsClaspedLow,
			EAshfallIdleStance::HandsBehindBack,
			EAshfallIdleStance::OneHandHip,
			EAshfallIdleStance::ThinkingChin,
			EAshfallIdleStance::RelaxedSides
		};
		return Pool[H % UE_ARRAY_COUNT(Pool)];
	}
	case ESpeakerArchetype::MerchantTownsfolk:
	default:
	{
		static const EAshfallIdleStance Pool[] = {
			EAshfallIdleStance::RelaxedSides,
			EAshfallIdleStance::HandsClaspedLow,
			EAshfallIdleStance::OneHandHip,
			EAshfallIdleStance::CounterLean,
			EAshfallIdleStance::ThinkingChin,
			EAshfallIdleStance::ArmsCrossed
		};
		return Pool[H % UE_ARRAY_COUNT(Pool)];
	}
	}
}

void FAshfallExpressiveGestureDirector::Initialize(FAshfallExpressiveGestureState& State, uint32 Seed)
{
	State = FAshfallExpressiveGestureState();
	State.Seed = MixHash(Seed == 0u ? 1u : Seed);
	uint32 Rng = State.Seed;
	State.NextStanceChangeAt = 6.f + RandUnit(Rng) * 8.f;
	State.ListeningNodTimer = 2.5f + RandUnit(Rng) * 3.0f;
	State.bLeftDominantNext = (Rng & 1u) != 0u;
}

void FAshfallExpressiveGestureDirector::NotifyLine(
	FAshfallExpressiveGestureState& State,
	EAshfallDialogueMood Mood,
	EAshfallSpeechGesture PreferredGesture,
	bool bIsBark,
	float WorldTime)
{
	(void)WorldTime;
	State.LineMood = Mood;
	State.PendingPreferredGesture = PreferredGesture;
	State.GestureCooldown = bIsBark ? 0.05f : 0.12f;
	// Allow immediate expressive transition on a fresh dialogue beat.
	if (State.ActiveGesture != EAshfallSpeechGesture::None && PreferredGesture != EAshfallSpeechGesture::None)
	{
		State.ActiveGesture = EAshfallSpeechGesture::None;
		State.GestureElapsed = 0.f;
		State.GestureDuration = 0.f;
	}
}

void FAshfallExpressiveGestureDirector::Step(
	FAshfallExpressiveGestureState& State,
	const FAshfallExpressiveContextInput& Input,
	float DeltaSeconds,
	FAshfallExpressivePoseOutput& OutPose)
{
	const float Dt = FMath::Max(0.f, FMath::Min(DeltaSeconds, 0.25f));
	if (State.Seed == 0u)
	{
		Initialize(State, 1u);
	}

	const bool bLocomotionBlocked = Input.bIsMoving || Input.bIsInAir || Input.bHasFullBodyOverride;
	if (bLocomotionBlocked)
	{
		State.ActiveGesture = EAshfallSpeechGesture::None;
		State.GestureElapsed = 0.f;
		State.GestureDuration = 0.f;
		State.PendingPreferredGesture = EAshfallSpeechGesture::None;
		State.SmoothedVoice01 = FMath::FInterpTo(State.SmoothedVoice01, 0.f, Dt, 12.f);

		FAshfallExpressivePoseOutput& Cur = State.CurrentOutput;
		const float Alpha = (Dt > 0.f) ? (1.f - FMath::Exp(-10.f * Dt)) : 1.f;
		Cur.ArmWeights = FMath::Lerp(Cur.ArmWeights, FVector::ZeroVector, Alpha);
		Cur.SpineAngles = FMath::Lerp(Cur.SpineAngles, FVector::ZeroVector, Alpha);
		Cur.HeadAngles = FMath::Lerp(Cur.HeadAngles, FVector::ZeroVector, Alpha);
		Cur.ShoulderShrug = FMath::Lerp(Cur.ShoulderShrug, 0.f, Alpha);
		Cur.FacialMood = EAshfallDialogueMood::Neutral;
		Cur.FacialMoodIntensity = FMath::Lerp(Cur.FacialMoodIntensity, 0.f, Alpha);
		OutPose = Cur;
		return;
	}

	// Determine effective speaking vs. listening state.
	bool bSpeakingNow = false;
	if (Input.bInConversation)
	{
		bSpeakingNow = Input.bActivelySpeaking;
	}
	else if (Input.bIsBarking)
	{
		bSpeakingNow = true;
	}
	else if (Input.bHasPartner)
	{
		const float PhaseOffset = float(State.Seed % 17u) * 0.35f;
		const int32 TurnBucket = FMath::FloorToInt((FMath::Max(0.f, Input.WorldTimeSeconds) + PhaseOffset) / 5.5f);
		const int32 Parity = (State.Seed <= Input.PartnerSeed) ? 0 : 1;
		bSpeakingNow = ((TurnBucket + Parity) & 1) == 0;
	}

	// Update voice envelope (use live audio envelope when >= 0, else subtle cadence when speaking).
	float TargetVoice = 0.f;
	if (Input.VoiceEnvelope01 >= 0.f)
	{
		TargetVoice = FMath::Clamp(Input.VoiceEnvelope01, 0.f, 1.f);
	}
	else if (bSpeakingNow)
	{
		TargetVoice = 0.45f + 0.35f * (0.5f + 0.5f * FMath::Sin(State.SpeechPhase * 4.2f));
	}
	const float VoiceRate = (TargetVoice > State.SmoothedVoice01) ? 20.f : 9.f;
	State.SmoothedVoice01 = (Dt > 0.f)
		? FMath::FInterpTo(State.SmoothedVoice01, TargetVoice, Dt, VoiceRate)
		: TargetVoice;

	if (bSpeakingNow)
	{
		State.SpeechPhase += Dt * FMath::Lerp(0.85f, 1.35f, State.SmoothedVoice01);
		if (State.SpeechPhase > 1000.f)
		{
			State.SpeechPhase = FMath::Fmod(State.SpeechPhase, 62.831853f);
		}
	}

	// Effective mood: silent in conversation transitions smoothly to Listening.
	EAshfallDialogueMood EffectiveMood = State.LineMood;
	if (Input.bInConversation && !bSpeakingNow)
	{
		EffectiveMood = EAshfallDialogueMood::Listening;
	}
	else if (Input.bHasPartner && !Input.bInConversation && !Input.bIsBarking)
	{
		EffectiveMood = bSpeakingNow ? EAshfallDialogueMood::Warm : EAshfallDialogueMood::Listening;
	}

	// Advance stance timer and shift postures naturally every 8-16s (or when conversation/activity context changes).
	State.StanceTimer += Dt;
	const bool bConvChanged = (Input.bInConversation != State.bWasInConversation);
	const bool bSpeechStarted = (bSpeakingNow && !State.bWasActivelySpeaking);
	const int32 StanceCycle = FMath::Max(0, FMath::FloorToInt(State.StanceTimer / 9.f));
	if (bConvChanged || bSpeechStarted || State.StanceTimer >= State.NextStanceChangeAt || Input.SmartActivity != EAshfallSmartActivity::None)
	{
		const EAshfallIdleStance DesiredStance = FAshfallExpressiveContextAnalyzer::PickStanceForContext(
			Input.SpeakerId,
			Input.SmartActivity,
			Input.Activity,
			Input.bInConversation,
			EffectiveMood,
			State.Seed,
			StanceCycle);
		State.CurrentStance = DesiredStance;
		if (State.StanceTimer >= State.NextStanceChangeAt || bConvChanged)
		{
			uint32 Rng = MixHash(State.Seed ^ uint32(StanceCycle * 313 + 17));
			State.NextStanceChangeAt = State.StanceTimer + 8.f + RandUnit(Rng) * 8.f;
		}
	}

	// Advance active gesture or trigger a new non-repeating gesture when actively speaking.
	if (State.ActiveGesture != EAshfallSpeechGesture::None)
	{
		State.GestureElapsed += Dt;
		if (!bSpeakingNow && State.GestureElapsed > 0.25f)
		{
			// Accelerate gesture exit if speech stopped.
			State.GestureElapsed += Dt * 1.8f;
		}
		if (State.GestureElapsed >= State.GestureDuration)
		{
			State.ActiveGesture = EAshfallSpeechGesture::None;
			State.GestureElapsed = 0.f;
			State.GestureDuration = 0.f;
			uint32 Rng = MixHash(State.Seed ^ uint32(State.RecentGestures.Num() * 997 + FMath::FloorToInt(Input.WorldTimeSeconds * 10.f)));
			State.GestureCooldown = 0.65f + RandUnit(Rng) * 0.90f;
		}
	}
	else
	{
		State.GestureCooldown = FMath::Max(0.f, State.GestureCooldown - Dt);
		const bool bHasPreferred = (State.PendingPreferredGesture != EAshfallSpeechGesture::None);
		const bool bVoiceTrigger = bSpeakingNow && (State.SmoothedVoice01 > 0.20f || bHasPreferred);
		if (bVoiceTrigger && State.GestureCooldown <= 0.f)
		{
			uint32 Rng = MixHash(State.Seed ^ uint32(FMath::FloorToInt(Input.WorldTimeSeconds * 100.f)) ^ uint32(State.RecentGestures.Num() * 409));
			EAshfallSpeechGesture Chosen = EAshfallSpeechGesture::None;
			if (bHasPreferred)
			{
				Chosen = State.PendingPreferredGesture;
				State.PendingPreferredGesture = EAshfallSpeechGesture::None;
			}
			else
			{
				TArray<EAshfallSpeechGesture, TInlineAllocator<8>> Pool;
				BuildGesturePool(EffectiveMood, Pool);
				TArray<EAshfallSpeechGesture, TInlineAllocator<8>> Filtered;
				for (EAshfallSpeechGesture Cand : Pool)
				{
					if (!State.RecentGestures.Contains(Cand))
					{
						Filtered.Add(Cand);
					}
				}
				const TArray<EAshfallSpeechGesture, TInlineAllocator<8>>& Source = Filtered.Num() > 0 ? Filtered : Pool;
				if (Source.Num() > 0)
				{
					Chosen = Source[int32(RandUnit(Rng) * float(Source.Num())) % Source.Num()];
				}
			}

			if (Chosen != EAshfallSpeechGesture::None)
			{
				State.ActiveGesture = Chosen;
				State.GestureElapsed = 0.f;
				State.GestureDuration = ComputeGestureDuration(Chosen, Rng);
				State.bLeftDominantNext = !State.bLeftDominantNext;
				State.RecentGestures.Remove(Chosen);
				State.RecentGestures.Add(Chosen);
				while (State.RecentGestures.Num() > 3)
				{
					State.RecentGestures.RemoveAt(0);
				}
			}
		}
	}

	// Build target stance pose.
	FStancePose Target = EvaluateStancePose(State.CurrentStance, Input.TorsoClearanceCm, Input.WorldTimeSeconds, State.Seed);
	if (Input.bInConversation && Target.ArmWeights.Z < 0.25f)
	{
		// Keep subtle torso engagement even when arms are relaxed at sides in conversation.
		Target.ArmWeights.Z = 0.25f;
	}

	// Listening affirmative nod cadence.
	if (!bSpeakingNow && (Input.bInConversation || Input.bHasPartner))
	{
		State.ListeningNodTimer -= Dt;
		if (State.ListeningNodTimer <= 0.f)
		{
			uint32 Rng = MixHash(State.Seed ^ uint32(FMath::FloorToInt(Input.WorldTimeSeconds * 37.f)));
			State.ListeningNodTimer = 3.5f + RandUnit(Rng) * 3.0f;
			State.ListeningNodPulse = 1.f;
		}
	}
	State.ListeningNodPulse = FMath::Max(0.f, State.ListeningNodPulse - Dt * 1.8f);

	// Head & torso mood accents.
	FVector TargetHead = FVector::ZeroVector;
	if (bSpeakingNow)
	{
		const float Energy = FMath::Clamp(State.SmoothedVoice01, 0.15f, 1.f);
		const float NodWave = FMath::Sin(State.SpeechPhase * 2.9f) * 0.65f + FMath::Sin(State.SpeechPhase * 5.1f + 0.6f) * 0.35f;
		TargetHead.X = Energy * 4.5f * NodWave;
		if (EffectiveMood == EAshfallDialogueMood::Curious)
		{
			TargetHead.Z = (State.bLeftDominantNext ? -5.5f : 5.5f);
			TargetHead.X -= 2.0f;
		}
		else if (EffectiveMood == EAshfallDialogueMood::Warm)
		{
			TargetHead.Z = (State.Seed & 1u) ? 3.5f : -3.5f;
		}
		else if (EffectiveMood == EAshfallDialogueMood::Skeptical)
		{
			TargetHead.Y = FMath::Sin(State.SpeechPhase * 1.8f) * 6.5f;
			TargetHead.Z = -3.0f;
		}
		else if (EffectiveMood == EAshfallDialogueMood::Urgent)
		{
			Target.SpineAngles.X += 2.5f * Energy;
			TargetHead.X += 2.5f * Energy * NodWave;
		}
	}
	else if (EffectiveMood == EAshfallDialogueMood::Listening)
	{
		const float NodEnv = FMath::Sin(State.ListeningNodPulse * PI);
		TargetHead.X = NodEnv * 7.0f;
		TargetHead.Z = ((State.Seed & 1u) ? 3.8f : -3.8f);
	}

	// Overlay active speech gesture on top of the current stance.
	if (State.ActiveGesture != EAshfallSpeechGesture::None && State.GestureDuration > 0.001f)
	{
		const float Progress = FMath::Clamp(State.GestureElapsed / State.GestureDuration, 0.f, 1.f);
		ApplySpeechGestureOverlay(
			State.ActiveGesture,
			Progress,
			State.GestureElapsed,
			State.SmoothedVoice01,
			State.bLeftDominantNext,
			Input.TorsoClearanceCm,
			Target,
			TargetHead);
	}

	// Exponential damping for pop-free transitions across all poses.
	const float ArmAlpha = (Dt > 0.f) ? (1.f - FMath::Exp(-7.5f * Dt)) : 1.f;
	const float BodyAlpha = (Dt > 0.f) ? (1.f - FMath::Exp(-5.5f * Dt)) : 1.f;

	FAshfallExpressivePoseOutput& Cur = State.CurrentOutput;
	Cur.ArmWeights = FMath::Lerp(Cur.ArmWeights, Target.ArmWeights, ArmAlpha);
	Cur.LeftHandNorm = FMath::Lerp(Cur.LeftHandNorm, Target.LeftHand, ArmAlpha);
	Cur.RightHandNorm = FMath::Lerp(Cur.RightHandNorm, Target.RightHand, ArmAlpha);
	Cur.LeftPoleBias = FMath::Lerp(Cur.LeftPoleBias, Target.LeftPole, ArmAlpha);
	Cur.RightPoleBias = FMath::Lerp(Cur.RightPoleBias, Target.RightPole, ArmAlpha);
	Cur.LeftHandPose = FMath::Lerp(Cur.LeftHandPose, Target.LeftPose, ArmAlpha);
	Cur.RightHandPose = FMath::Lerp(Cur.RightHandPose, Target.RightPose, ArmAlpha);
	Cur.SpineAngles = FMath::Lerp(Cur.SpineAngles, Target.SpineAngles, BodyAlpha);
	Cur.HeadAngles = FMath::Lerp(Cur.HeadAngles, TargetHead, BodyAlpha);
	Cur.ShoulderShrug = FMath::Lerp(Cur.ShoulderShrug, Target.ShoulderShrug, BodyAlpha);

	const float TargetMoodInt = (Input.bInConversation || Input.bIsBarking || bSpeakingNow) ? 1.f : 0.f;
	Cur.FacialMood = EffectiveMood;
	Cur.FacialMoodIntensity = (Dt > 0.f)
		? FMath::FInterpTo(Cur.FacialMoodIntensity, TargetMoodInt, Dt, 5.f)
		: TargetMoodInt;

	State.bWasActivelySpeaking = bSpeakingNow;
	State.bWasInConversation = Input.bInConversation;
	OutPose = Cur;
}

FString FAshfallExpressiveGestureDirector::MoodToString(EAshfallDialogueMood Mood)
{
	switch (Mood)
	{
	case EAshfallDialogueMood::Warm: return TEXT("Warm");
	case EAshfallDialogueMood::Urgent: return TEXT("Urgent");
	case EAshfallDialogueMood::Stern: return TEXT("Stern");
	case EAshfallDialogueMood::Skeptical: return TEXT("Skeptical");
	case EAshfallDialogueMood::Curious: return TEXT("Curious");
	case EAshfallDialogueMood::Weary: return TEXT("Weary");
	case EAshfallDialogueMood::Listening: return TEXT("Listening");
	default: return TEXT("Neutral");
	}
}

FString FAshfallExpressiveGestureDirector::StanceToString(EAshfallIdleStance Stance)
{
	switch (Stance)
	{
	case EAshfallIdleStance::HandsClaspedLow: return TEXT("HandsClaspedLow");
	case EAshfallIdleStance::ArmsCrossed: return TEXT("ArmsCrossed");
	case EAshfallIdleStance::HandsOnHips: return TEXT("HandsOnHips");
	case EAshfallIdleStance::OneHandHip: return TEXT("OneHandHip");
	case EAshfallIdleStance::ThinkingChin: return TEXT("ThinkingChin");
	case EAshfallIdleStance::HandsBehindBack: return TEXT("HandsBehindBack");
	case EAshfallIdleStance::CounterLean: return TEXT("CounterLean");
	case EAshfallIdleStance::WarmHands: return TEXT("WarmHands");
	case EAshfallIdleStance::InspectWork: return TEXT("InspectWork");
	default: return TEXT("RelaxedSides");
	}
}

FString FAshfallExpressiveGestureDirector::GestureToString(EAshfallSpeechGesture Gesture)
{
	switch (Gesture)
	{
	case EAshfallSpeechGesture::SingleBeatRight: return TEXT("SingleBeatRight");
	case EAshfallSpeechGesture::SingleBeatLeft: return TEXT("SingleBeatLeft");
	case EAshfallSpeechGesture::OpenExplain: return TEXT("OpenExplain");
	case EAshfallSpeechGesture::CountPoints: return TEXT("CountPoints");
	case EAshfallSpeechGesture::ChestSelf: return TEXT("ChestSelf");
	case EAshfallSpeechGesture::PointForward: return TEXT("PointForward");
	case EAshfallSpeechGesture::HaltPalm: return TEXT("HaltPalm");
	case EAshfallSpeechGesture::DismissWave: return TEXT("DismissWave");
	case EAshfallSpeechGesture::ShrugBrief: return TEXT("ShrugBrief");
	case EAshfallSpeechGesture::TwoHandFrame: return TEXT("TwoHandFrame");
	case EAshfallSpeechGesture::BeckonWave: return TEXT("BeckonWave");
	default: return TEXT("None");
	}
}
