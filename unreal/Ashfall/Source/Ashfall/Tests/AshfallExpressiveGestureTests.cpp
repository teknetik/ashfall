#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "ControlRig.h"
#include "Engine/SkeletalMesh.h"
#include "Npc/AshfallBarkDirector.h"
#include "Npc/AshfallExpressiveGesture.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Rigs/RigHierarchy.h"
#include "Rigs/RigHierarchyController.h"
#include "UObject/Package.h"
#include "Units/RigUnitContext.h"

namespace AshfallExpressiveTests
{
	inline float FindCurve(const TArray<TPair<FName, float>>& Curves, FName Name)
	{
		for (const TPair<FName, float>& P : Curves)
		{
			if (P.Key == Name)
			{
				return P.Value;
			}
		}
		return -1.f;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallExpressiveMoodAndIntentTest,
	"Ashfall.Expressive.ContextMoodAndIntentClassification",
	AshfallTests::Flags)
bool FAshfallExpressiveMoodAndIntentTest::RunTest(const FString&)
{
	// 1. Explicit mood overrides heuristics.
	TestEqual(TEXT("explicit mood parses case-insensitively"),
		FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
			TEXT("npc_ossa"), TEXT("greeting"), TEXT("Hello."), false, 0, TEXT("Warm")),
		EAshfallDialogueMood::Warm);

	// 2. Urgent/alert lines.
	const EAshfallDialogueMood UrgentMood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
		TEXT("npc_dr_lee"),
		TEXT("intro_07_lee_bot_ping"),
		TEXT("Wait—did you see that trace?! Something beyond the western berms answered it!"));
	TestEqual(TEXT("alert bot ping classified as Urgent"), UrgentMood, EAshfallDialogueMood::Urgent);

	// 3. Warm/reassuring lines.
	const EAshfallDialogueMood WarmMood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
		TEXT("npc_mira"),
		TEXT("greeting"),
		TEXT("Welcome to Basic General. Fresh seals on the flasks, checked packs in the medkits."));
	TestEqual(TEXT("Mira welcome classified as Warm"), WarmMood, EAshfallDialogueMood::Warm);

	// 4. Skeptical/dismissive lines.
	const EAshfallDialogueMood SkepticalMood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
		TEXT("npc_mira"),
		TEXT("mira_no_armour"),
		TEXT("Armour? Not from me. I sell things you can bring back if they don't work."));
	TestEqual(TEXT("refusal classified as Skeptical"), SkepticalMood, EAshfallDialogueMood::Skeptical);

	// 5. Curious/questioning lines.
	const EAshfallDialogueMood CuriousMood = FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(
		TEXT("npc_linn"),
		TEXT("ask_berms"),
		TEXT("What did the scanner read out past the berms?"));
	TestEqual(TEXT("question classified as Curious"), CuriousMood, EAshfallDialogueMood::Curious);

	// 6. Bark triggers.
	TestEqual(TEXT("weapon bark classified as Stern"),
		FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(TEXT("npc_mira"), TEXT("w1"), TEXT("Put that away."), true, int32(EAshfallBarkTrigger::Weapon)),
		EAshfallDialogueMood::Stern);
	TestEqual(TEXT("Ossa bump bark classified as Stern"),
		FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(TEXT("npc_ossa"), TEXT("bump_0"), TEXT("Watch it."), true, int32(EAshfallBarkTrigger::Bump)),
		EAshfallDialogueMood::Stern);
	TestEqual(TEXT("townsfolk bump bark classified as Urgent"),
		FAshfallExpressiveContextAnalyzer::ClassifyDialogueMood(TEXT("resident_01"), TEXT("bump_0"), TEXT("Whoa!"), true, int32(EAshfallBarkTrigger::Bump)),
		EAshfallDialogueMood::Urgent);

	// 7. Intent gesture hints.
	TestEqual(TEXT("halt cue maps to HaltPalm"),
		FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(TEXT("halt"), TEXT("Hold up a second!"), EAshfallDialogueMood::Urgent),
		EAshfallSpeechGesture::HaltPalm);
	TestEqual(TEXT("deictic cue maps to PointForward"),
		FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(TEXT("gate"), TEXT("Beyond the West Gate the old road begins."), EAshfallDialogueMood::Stern),
		EAshfallSpeechGesture::PointForward);
	TestEqual(TEXT("self cue maps to ChestSelf"),
		FAshfallExpressiveContextAnalyzer::ClassifyIntentGestureHint(TEXT("waking"), TEXT("I took a chance and wired it into your cortex."), EAshfallDialogueMood::Warm),
		EAshfallSpeechGesture::ChestSelf);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallExpressiveSpeakingListeningTest,
	"Ashfall.Expressive.SpeakingVsListeningAndAntiRepetition",
	AshfallTests::Flags)
bool FAshfallExpressiveSpeakingListeningTest::RunTest(const FString&)
{
	FAshfallExpressiveGestureState State;
	FAshfallExpressiveGestureDirector::Initialize(State, 12345u);
	FAshfallExpressiveGestureDirector::NotifyLine(State, EAshfallDialogueMood::Warm, EAshfallSpeechGesture::None, false, 1.0f);

	FAshfallExpressiveContextInput In;
	In.SpeakerId = TEXT("npc_mira");
	In.bInConversation = true;
	In.bActivelySpeaking = true;
	In.VoiceEnvelope01 = 0.72f;
	In.TorsoClearanceCm = 19.f;

	TArray<EAshfallSpeechGesture> ObservedGestures;
	bool bObservedCooldownRest = false;
	bool bObservedAsymmetricOrSingleArm = false;
	FAshfallExpressivePoseOutput Pose;

	// Step through 18 seconds of active speech in 0.1s steps.
	for (int32 StepIdx = 0; StepIdx < 180; ++StepIdx)
	{
		In.WorldTimeSeconds = 1.0f + float(StepIdx) * 0.1f;
		// Modulate voice naturally so phrases rise and pause.
		In.VoiceEnvelope01 = (StepIdx % 25 < 18) ? 0.70f : 0.25f;
		FAshfallExpressiveGestureDirector::Step(State, In, 0.1f, Pose);

		if (State.ActiveGesture != EAshfallSpeechGesture::None)
		{
			if (ObservedGestures.Num() == 0 || ObservedGestures.Last() != State.ActiveGesture)
			{
				ObservedGestures.Add(State.ActiveGesture);
			}
			if (FMath::Abs(Pose.ArmWeights.X - Pose.ArmWeights.Y) > 0.15f
				|| FMath::Abs(Pose.LeftHandNorm.Y - Pose.RightHandNorm.Y) > 0.05f
				|| FMath::Abs(Pose.LeftHandPose.X) < 50.f)
			{
				bObservedAsymmetricOrSingleArm = true;
			}
		}
		else if (ObservedGestures.Num() > 0 && State.GestureCooldown > 0.f)
		{
			bObservedCooldownRest = true;
		}
	}

	TestTrue(TEXT("Multiple gestures triggered over 18s speech"), ObservedGestures.Num() >= 4);
	TestTrue(TEXT("Arms rest between gestures via cooldown"), bObservedCooldownRest);
	TestTrue(TEXT("Gestures avoid symmetrical palms-out loop"), bObservedAsymmetricOrSingleArm);

	// Anti-repetition check: consecutive pairs differ.
	for (int32 I = 1; I < ObservedGestures.Num(); ++I)
	{
		TestNotEqual(TEXT("Consecutive speech gestures do not repeat"), ObservedGestures[I], ObservedGestures[I - 1]);
	}

	// Switch to silent listening in conversation -> FacialMood becomes Listening, occasional nod pulse appears.
	In.bActivelySpeaking = false;
	In.VoiceEnvelope01 = 0.f;
	float MaxListeningNodDeg = 0.f;
	for (int32 StepIdx = 0; StepIdx < 70; ++StepIdx)
	{
		In.WorldTimeSeconds = 20.0f + float(StepIdx) * 0.1f;
		FAshfallExpressiveGestureDirector::Step(State, In, 0.1f, Pose);
		MaxListeningNodDeg = FMath::Max(MaxListeningNodDeg, Pose.HeadAngles.X);
	}
	TestEqual(TEXT("Silent conversation switches to Listening mood"), Pose.FacialMood, EAshfallDialogueMood::Listening);
	TestTrue(TEXT("Listening produces attentive head nod"), MaxListeningNodDeg > 2.0f);

	// Walking/moving smoothly clears expressive arm weights.
	In.bIsMoving = true;
	for (int32 StepIdx = 0; StepIdx < 15; ++StepIdx)
	{
		In.WorldTimeSeconds = 28.0f + float(StepIdx) * 0.1f;
		FAshfallExpressiveGestureDirector::Step(State, In, 0.1f, Pose);
	}
	TestTrue(TEXT("Moving clears expressive arm weights"), Pose.ArmWeights.Size() < 0.05f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallExpressiveStanceAndActivityTest,
	"Ashfall.Expressive.StanceVarietyAndAmbientActivities",
	AshfallTests::Flags)
bool FAshfallExpressiveStanceAndActivityTest::RunTest(const FString&)
{
	// 1. Smart activities map to distinct context-appropriate stances.
	TestEqual(TEXT("CookfireWarm -> WarmHands"),
		FAshfallExpressiveContextAnalyzer::PickStanceForContext(TEXT("resident_01"), EAshfallSmartActivity::CookfireWarm, TEXT("Warming hands"), false, EAshfallDialogueMood::Neutral, 11u, 0),
		EAshfallIdleStance::WarmHands);
	TestEqual(TEXT("RailingLean -> CounterLean"),
		FAshfallExpressiveContextAnalyzer::PickStanceForContext(TEXT("resident_01"), EAshfallSmartActivity::RailingLean, TEXT("Leaning on rail"), false, EAshfallDialogueMood::Neutral, 11u, 0),
		EAshfallIdleStance::CounterLean);
	TestEqual(TEXT("WeldStation -> InspectWork"),
		FAshfallExpressiveContextAnalyzer::PickStanceForContext(TEXT("npc_torr"), EAshfallSmartActivity::WeldStation, TEXT("Welding"), false, EAshfallDialogueMood::Neutral, 11u, 0),
		EAshfallIdleStance::InspectWork);

	// 2. Idle stance shifts over time across multiple postures.
	FAshfallExpressiveGestureState State;
	FAshfallExpressiveGestureDirector::Initialize(State, 777u);
	FAshfallExpressiveContextInput In;
	In.SpeakerId = TEXT("npc_ossa");
	FAshfallExpressivePoseOutput Pose;
	TSet<EAshfallIdleStance> SeenStances;
	for (int32 StepIdx = 0; StepIdx < 40; ++StepIdx)
	{
		In.WorldTimeSeconds = float(StepIdx) * 1.0f;
		FAshfallExpressiveGestureDirector::Step(State, In, 1.0f, Pose);
		SeenStances.Add(State.CurrentStance);
	}
	TestTrue(TEXT("Guard shifts between >= 2 idle stances over 40s"), SeenStances.Num() >= 2);

	// 3. Paired ambient Conversation residents take asymmetric speaker/listener turns.
	FAshfallExpressiveGestureState StateA, StateB;
	FAshfallExpressiveGestureDirector::Initialize(StateA, 100u);
	FAshfallExpressiveGestureDirector::Initialize(StateB, 200u);
	FAshfallExpressiveContextInput InA, InB;
	InA.SpeakerId = TEXT("res_a"); InA.bHasPartner = true; InA.PartnerSeed = StateB.Seed; InA.WorldTimeSeconds = 12.0f;
	InB.SpeakerId = TEXT("res_b"); InB.bHasPartner = true; InB.PartnerSeed = StateA.Seed; InB.WorldTimeSeconds = 12.0f;
	FAshfallExpressivePoseOutput PoseA, PoseB;
	for (int32 I = 0; I < 10; ++I)
	{
		InA.WorldTimeSeconds = 12.0f + float(I) * 0.1f;
		InB.WorldTimeSeconds = InA.WorldTimeSeconds;
		FAshfallExpressiveGestureDirector::Step(StateA, InA, 0.1f, PoseA);
		FAshfallExpressiveGestureDirector::Step(StateB, InB, 0.1f, PoseB);
	}
	TestNotEqual(TEXT("Paired conversation partners alternate speaking vs listening"), PoseA.FacialMood, PoseB.FacialMood);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallExpressiveRigAndMetaHumanTalkBaseTest,
	"Ashfall.Expressive.ControlRigUnitAndMetaHumanTalkBase",
	AshfallTests::Flags)
bool FAshfallExpressiveRigAndMetaHumanTalkBaseTest::RunTest(const FString&)
{
	// 1. Build minimal MetaHuman-style hierarchy and execute FRigUnit_AshfallExpressivePose.
	UControlRig* Rig = NewObject<UControlRig>(GetTransientPackage());
	Rig->Initialize(true);
	URigHierarchy* Hierarchy = Rig->GetHierarchy();
	if (!TestNotNull(TEXT("RigHierarchy initialized"), Hierarchy))
	{
		return false;
	}
	URigHierarchyController* Ctrl = Hierarchy->GetController(true);
	if (!TestNotNull(TEXT("RigHierarchyController initialized"), Ctrl))
	{
		return false;
	}

	auto AddBone = [&](FName Name, FName Parent, const FVector& Loc)
	{
		const FRigElementKey ParentKey = Parent.IsNone() ? FRigElementKey() : FRigElementKey(Parent, ERigElementType::Bone);
		Ctrl->AddBone(Name, ParentKey, FTransform(FQuat::Identity, Loc, FVector::OneVector), true, ERigBoneType::User);
	};
	AddBone(TEXT("pelvis"), NAME_None, FVector(0.f, 0.f, 95.f));
	AddBone(TEXT("spine_01"), TEXT("pelvis"), FVector(0.f, 0.f, 108.f));
	AddBone(TEXT("spine_02"), TEXT("spine_01"), FVector(0.f, 0.f, 122.f));
	AddBone(TEXT("spine_03"), TEXT("spine_02"), FVector(0.f, 0.f, 138.f));
	AddBone(TEXT("clavicle_l"), TEXT("spine_03"), FVector(6.f, 0.f, 144.f));
	AddBone(TEXT("upperarm_l"), TEXT("clavicle_l"), FVector(18.f, 0.f, 144.f));
	AddBone(TEXT("lowerarm_l"), TEXT("upperarm_l"), FVector(22.f, 0.f, 116.f));
	AddBone(TEXT("lowerarm_twist_01_l"), TEXT("lowerarm_l"), FVector(22.f, 2.f, 102.f));
	AddBone(TEXT("hand_l"), TEXT("lowerarm_l"), FVector(22.f, 4.f, 90.f));
	AddBone(TEXT("index_01_l"), TEXT("hand_l"), FVector(22.f, 11.f, 88.f));
	AddBone(TEXT("middle_01_l"), TEXT("hand_l"), FVector(22.f, 12.f, 86.f));
	AddBone(TEXT("pinky_01_l"), TEXT("hand_l"), FVector(22.f, 10.f, 84.f));

	AddBone(TEXT("clavicle_r"), TEXT("spine_03"), FVector(-6.f, 0.f, 144.f));
	AddBone(TEXT("upperarm_r"), TEXT("clavicle_r"), FVector(-18.f, 0.f, 144.f));
	AddBone(TEXT("lowerarm_r"), TEXT("upperarm_r"), FVector(-22.f, 0.f, 116.f));
	AddBone(TEXT("lowerarm_twist_01_r"), TEXT("lowerarm_r"), FVector(-22.f, 2.f, 102.f));
	AddBone(TEXT("hand_r"), TEXT("lowerarm_r"), FVector(-22.f, 4.f, 90.f));
	AddBone(TEXT("index_01_r"), TEXT("hand_r"), FVector(-22.f, 11.f, 88.f));
	AddBone(TEXT("middle_01_r"), TEXT("hand_r"), FVector(-22.f, 12.f, 86.f));
	AddBone(TEXT("pinky_01_r"), TEXT("hand_r"), FVector(-22.f, 10.f, 84.f));

	AddBone(TEXT("neck_01"), TEXT("spine_03"), FVector(0.f, 0.f, 152.f));
	AddBone(TEXT("head"), TEXT("neck_01"), FVector(0.f, 0.f, 162.f));

	Hierarchy->ResetPoseToInitial(ERigElementType::Bone);
	FControlRigExecuteContext Ctx;
	Ctx.Hierarchy = Hierarchy;

	const int32 HandRIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("hand_r"), ERigElementType::Bone));
	const int32 UpperRIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("upperarm_r"), ERigElementType::Bone));
	const int32 LowerRIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("lowerarm_r"), ERigElementType::Bone));
	const FVector HandR0 = Hierarchy->GetGlobalTransform(HandRIdx).GetLocation();

	// Execute ArmsCrossed-like pose with right hand raised forward-inward.
	FRigUnit_AshfallExpressivePose::StaticExecute(
		Ctx,
		FVector(0.95f, 0.95f, 0.5f),
		FVector(0.52f, 0.30f, -0.38f),
		FVector(-0.52f, 0.34f, -0.33f),
		FVector(1.05f, 0.15f, -0.7f),
		FVector(1.05f, 0.15f, -0.7f),
		FVector(-30.f, -8.f, 0.f),
		FVector(-30.f, -8.f, 0.f),
		FVector(2.f, 0.f, 0.f),
		0.f,
		22.f,
		0.f);

	const FVector HandRCrossed = Hierarchy->GetGlobalTransform(HandRIdx).GetLocation();
	TestTrue(TEXT("ExpressivePose moved right hand meaningfully"), FVector::Distance(HandR0, HandRCrossed) > 15.f);

	// Verify reach clamp prevents hyper-extension beyond arm length even on extreme target.
	Hierarchy->ResetPoseToInitial(ERigElementType::Bone);
	const float ArmLen = float(FVector::Distance(Hierarchy->GetGlobalTransform(UpperRIdx).GetLocation(), Hierarchy->GetGlobalTransform(LowerRIdx).GetLocation())
		+ FVector::Distance(Hierarchy->GetGlobalTransform(LowerRIdx).GetLocation(), Hierarchy->GetGlobalTransform(HandRIdx).GetLocation()));
	FRigUnit_AshfallExpressivePose::StaticExecute(
		Ctx,
		FVector(0.f, 1.0f, 0.f),
		FVector(-1.f, 0.f, -0.8f),
		FVector(1.f, 3.0f, 0.f),
		FVector(1.f, 0.f, -0.7f),
		FVector(1.f, 0.f, -0.7f),
		FVector::ZeroVector,
		FVector(0.f, 0.f, 3.f),
		FVector::ZeroVector,
		0.f,
		19.f,
		0.f);
	const float SolvedReach = float(FVector::Distance(Hierarchy->GetGlobalTransform(UpperRIdx).GetLocation(), Hierarchy->GetGlobalTransform(HandRIdx).GetLocation()));
	TestTrue(TEXT("ExpressivePose clamps reach <= ArmLen"), SolvedReach <= ArmLen + 0.5f);

	// SuppressHandIKWeight == 1.0 suppresses arm changes cleanly.
	Hierarchy->ResetPoseToInitial(ERigElementType::Bone);
	const FVector HandRReset = Hierarchy->GetGlobalTransform(HandRIdx).GetLocation();
	FRigUnit_AshfallExpressivePose::StaticExecute(
		Ctx,
		FVector(1.f, 1.f, 0.f),
		FVector(0.5f, 0.4f, -0.3f),
		FVector(-0.5f, 0.4f, -0.3f),
		FVector(1.f, 0.f, -0.7f),
		FVector(1.f, 0.f, -0.7f),
		FVector::ZeroVector,
		FVector::ZeroVector,
		FVector::ZeroVector,
		0.f,
		19.f,
		1.0f);
	TestTrue(TEXT("SuppressHandIKWeight == 1 leaves hand at base pose"),
		FVector::Distance(HandRReset, Hierarchy->GetGlobalTransform(HandRIdx).GetLocation()) < 0.1f);

	// ExpressiveHeadAngles rotates head even when LookAtWeight == 0.
	const int32 HeadIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("head"), ERigElementType::Bone));
	const FQuat HeadBefore = Hierarchy->GetGlobalTransform(HeadIdx).GetRotation();
	FRigUnit_AshfallHeadLookAt::StaticExecute(Ctx, 0.f, 0.f, 0.f, 0.35f, 0.14f, 0.f, 0.f, FVector(6.f, 8.f, 5.f));
	TestFalse(TEXT("ExpressiveHeadAngles rotates head when LookAtWeight == 0"),
		HeadBefore.Equals(Hierarchy->GetGlobalTransform(HeadIdx).GetRotation(), 1e-4f));

	// 2. UAshfallPersonAnimInstance uses IdleClip for ResolvedTalkBaseClip on MetaHuman while preserving SequenceFor(Talk).
	USkeletalMesh* MHMesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UAnimSequence* MHIdle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UAnimSequence* MHTalk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_talk.A_MetaHuman_talk"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (MHMesh && MHIdle && MHTalk)
	{
		USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
		SkelComp->SetSkeletalMeshAsset(MHMesh);
		UAshfallPersonAnimInstance* Anim = NewObject<UAshfallPersonAnimInstance>(SkelComp);
		Anim->SetClips(MHIdle, MHIdle, MHIdle, MHTalk);
		TestEqual(TEXT("MetaHuman ResolvedTalkBaseClip resolves to IdleClip (avoids palms-out loop)"), Anim->ResolvedTalkBaseClip.Get(), MHIdle);
		TestEqual(TEXT("MetaHuman SequenceFor(Talk) still preserved for QA"), Anim->SequenceFor(EAshfallMotionClip::Talk), MHTalk);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FAshfallExpressiveFacialMoodTest,
	"Ashfall.Expressive.MoodAwareFacialRigCurves",
	AshfallTests::Flags)
bool FAshfallExpressiveFacialMoodTest::RunTest(const FString&)
{
	auto RunMood = [](EAshfallDialogueMood Mood, float Amp01)
	{
		FAshfallFacialRigMath::FInput In;
		In.bSpeaking = Amp01 > 0.f;
		In.AudioAmplitude01 = Amp01;
		In.SpeechIntensity = Amp01;
		In.SpeechPhase = 1.2f;
		In.WarmthAlpha = 0.8f;
		In.Mood = Mood;
		In.MoodIntensity = 1.0f;
		TArray<TPair<FName, float>> Curves;
		FAshfallFacialRigMath::ComputeExpressionCurves(In, Curves);
		return Curves;
	};

	const auto Urgent = RunMood(EAshfallDialogueMood::Urgent, 0.7f);
	const auto Warm = RunMood(EAshfallDialogueMood::Warm, 0.7f);
	const auto Skeptical = RunMood(EAshfallDialogueMood::Skeptical, 0.7f);
	const auto Listening = RunMood(EAshfallDialogueMood::Listening, 0.7f);

	TestTrue(TEXT("Urgent emits browDown > 0.2"), AshfallExpressiveTests::FindCurve(Urgent, TEXT("CTRL_expressions_browDownL")) > 0.2f);
	TestTrue(TEXT("Urgent emits eyeWiden > 0.2"), AshfallExpressiveTests::FindCurve(Urgent, TEXT("CTRL_expressions_eyeWidenL")) > 0.2f);
	TestEqual(TEXT("Urgent suppresses smile"), AshfallExpressiveTests::FindCurve(Urgent, TEXT("CTRL_expressions_mouthCornerPullL")), 0.f, 1e-4f);

	TestTrue(TEXT("Warm emits strong smile"), AshfallExpressiveTests::FindCurve(Warm, TEXT("CTRL_expressions_mouthCornerPullL")) > 0.2f);
	TestTrue(TEXT("Warm emits cheek squint"), AshfallExpressiveTests::FindCurve(Warm, TEXT("CTRL_expressions_cheekSquintL")) > 0.15f);

	const float SkepBrowDownL = AshfallExpressiveTests::FindCurve(Skeptical, TEXT("CTRL_expressions_browDownL"));
	const float SkepBrowOutR = AshfallExpressiveTests::FindCurve(Skeptical, TEXT("CTRL_expressions_browRaiseOuterR"));
	TestTrue(TEXT("Skeptical produces asymmetric brow L down vs R raised"), SkepBrowDownL > 0.2f && SkepBrowOutR > 0.2f);

	TestEqual(TEXT("Listening suppresses jawOpen even with stray amplitude"),
		AshfallExpressiveTests::FindCurve(Listening, TEXT("CTRL_expressions_jawOpen")), 0.f, 1e-4f);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
