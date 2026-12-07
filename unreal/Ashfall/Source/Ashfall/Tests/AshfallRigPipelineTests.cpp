#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "ControlRig.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "Rigs/RigHierarchy.h"
#include "Rigs/RigHierarchyController.h"
#include "UObject/Package.h"
#include "Units/RigUnitContext.h"

#if WITH_EDITOR
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimBlueprintGeneratedClass.h"
#include "Factories/AnimBlueprintFactory.h"
#include "Npc/AshfallAnimBlueprintBuilder.h"
#endif

namespace AshfallRigTests
{
	inline bool LoadColonistTestAssets(USkeletalMesh*& OutMesh, USkeleton*& OutSkel, UAnimSequence*& OutIdle, UAnimSequence*& OutWalk)
	{
		OutMesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/colonist/SK_colonist.SK_colonist"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		OutSkel = LoadObject<USkeleton>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/colonist/SKEL_colonist.SKEL_colonist"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		OutIdle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/colonist/A_colonist_idle.A_colonist_idle"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		OutWalk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Ported/Characters/colonist/A_colonist_walk.A_colonist_walk"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		return OutMesh != nullptr && OutSkel != nullptr && OutIdle != nullptr && OutWalk != nullptr;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigPersonAnimFallbackTest, "Ashfall.Rig.PersonAnimInstance.FallbackAndStrideRate", AshfallTests::Flags)
bool FAshfallRigPersonAnimFallbackTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Mesh = nullptr;
	USkeleton* Skel = nullptr;
	UAnimSequence* Idle = nullptr;
	UAnimSequence* Walk = nullptr;
	if (!AshfallRigTests::LoadColonistTestAssets(Mesh, Skel, Idle, Walk))
	{
		AddError(TEXT("Missing /Game/Ashfall/Ported/Characters/colonist/{SK,SKEL,A_idle,A_walk} assets"));
		return false;
	}

	USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	SkelComp->SetSkeletalMesh(Mesh);
	UAshfallPersonAnimInstance* Anim = NewObject<UAshfallPersonAnimInstance>(SkelComp);
	TestNotNull(TEXT("UAshfallPersonAnimInstance inherits UAshfallPeopleAnimInstance"), Cast<UAshfallPeopleAnimInstance>(Anim));

	Anim->WalkStrideSpeed = 1.6f;
	Anim->RunStrideSpeed = 4.0f;
	Anim->IdleRate = 1.04f;
	Anim->SetClips(Idle, Walk, nullptr, nullptr);

	// Missing run falls back to walk; missing talk falls back to idle.
	TestEqual(TEXT("resolved walk"), Anim->SequenceFor(EAshfallMotionClip::Walk), Walk);
	TestEqual(TEXT("resolved run fallback to walk"), Anim->SequenceFor(EAshfallMotionClip::Run), Walk);
	TestEqual(TEXT("resolved talk fallback to idle"), Anim->SequenceFor(EAshfallMotionClip::Talk), Idle);

	// Below 0.05 m/s -> Idle at IdleRate
	Anim->SetMotion(0.03f, false, false);
	Anim->StepMotionState(0.016f, 1.0f, true);
	TestFalse(TEXT("not moving at 0.03"), Anim->bIsMoving);
	TestEqual(TEXT("idle clip"), Anim->GetCurrentClip(), EAshfallMotionClip::Idle);
	TestEqual(TEXT("idle rate"), Anim->GetCurrentRate(), 1.04f, 1e-4f);
	TestEqual(TEXT("resolved idle rate mirrored"), Anim->ResolvedIdleRate, 1.04f, 1e-4f);

	// Walking at 1.6 m/s -> PlayRate = 1.0
	Anim->SetMotion(1.6f, false, false);
	Anim->StepMotionState(0.016f, 1.016f, true);
	TestTrue(TEXT("moving at 1.6"), Anim->bIsMoving);
	TestEqual(TEXT("walk clip"), Anim->GetCurrentClip(), EAshfallMotionClip::Walk);
	TestEqual(TEXT("walk rate"), Anim->GetCurrentRate(), 1.0f, 1e-4f);

	// Talking overrides moving
	Anim->SetMotion(1.6f, false, true);
	Anim->StepMotionState(0.016f, 1.032f, true);
	TestEqual(TEXT("talk overrides moving"), Anim->GetCurrentClip(), EAshfallMotionClip::Talk);

	// Gaze, FootIK air gate, and BodyOverride sync
	Anim->bIsInAir = true;
	Anim->Gaze.Yaw = 18.f;
	Anim->Gaze.Pitch = -5.f;
	Anim->Gaze.Weight = 0.8f;
	Anim->BodyOverride.Clip = Walk;
	Anim->BodyOverride.Time = 0.4f;
	Anim->BodyOverride.Weight = 1.0f;
	Anim->BodyOverride.HandWeight = 0.9f;
	Anim->BodyOverride.HandCS[0] = FVector(10.f, 20.f, 30.f);
	Anim->StepMotionState(0.016f, 1.048f, true);
	TestTrue(TEXT("body override active"), Anim->bHasBodyOverride);
	TestTrue(TEXT("full-body override active by default"), Anim->bHasFullBodyOverride);
	TestEqual(TEXT("upper-body weight zero during full-body override"), Anim->UpperBodyOverrideWeight, 0.f, 1e-4f);
	TestEqual(TEXT("gaze yaw"), Anim->GazeYawDeg, 18.f, 1e-4f);
	TestEqual(TEXT("hand ik weight"), Anim->HandIKWeight, 0.9f, 1e-4f);
	TestEqual(TEXT("left hand target"), Anim->LeftHandTargetCS.GetLocation(), FVector(10.f, 20.f, 30.f));
	TestEqual(TEXT("foot IK disabled while airborne"), Anim->FootIKAlpha, 0.f, 1e-4f);

	// Grounded + full-body override disables FootIK; upper-body carry keeps FootIK + MotionMatching active.
	Anim->bIsInAir = false;
	Anim->BodyOverride.bUpperBodyOnly = false;
	Anim->StepMotionState(0.016f, 1.064f, true);
	TestEqual(TEXT("foot IK disabled during full-body override"), Anim->FootIKAlpha, 0.f, 1e-4f);

	Anim->BodyOverride.bUpperBodyOnly = true;
	Anim->BodyOverride.Weight = 1.0f;
	Anim->SetMotion(1.6f, false, false);
	Anim->StepMotionState(0.016f, 1.080f, true);
	TestTrue(TEXT("body override still active for carry"), Anim->bHasBodyOverride);
	TestFalse(TEXT("upper-body carry does not set full-body flag"), Anim->bHasFullBodyOverride);
	TestEqual(TEXT("upper-body override weight active"), Anim->UpperBodyOverrideWeight, 1.0f, 1e-4f);
	TestEqual(TEXT("foot IK stays enabled during upper-body carry"), Anim->FootIKAlpha, 1.f, 1e-4f);
	TestTrue(TEXT("motion trajectory keeps advancing while carrying"), Anim->MotionTrajectory.Samples.Num() == 7 && Anim->MotionTrajectory.Samples[6].Position.Size2D() > 10.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigOffscreenSnapTest, "Ashfall.Rig.PersonAnimInstance.OffscreenResumePoseSnap", AshfallTests::Flags)
bool FAshfallRigOffscreenSnapTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Mesh = nullptr;
	USkeleton* Skel = nullptr;
	UAnimSequence* Idle = nullptr;
	UAnimSequence* Walk = nullptr;
	if (!AshfallRigTests::LoadColonistTestAssets(Mesh, Skel, Idle, Walk))
	{
		AddError(TEXT("Missing colonist assets"));
		return false;
	}

	USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(GetTransientPackage());
	SkelComp->SetSkeletalMesh(Mesh);
	UAshfallPersonAnimInstance* Anim = NewObject<UAshfallPersonAnimInstance>(SkelComp);
	Anim->WalkStrideSpeed = 1.5f;
	Anim->SetClips(Idle, Walk, nullptr, nullptr);

	// Initial frame offscreen while idle.
	Anim->SetMotion(0.0f, false, false, 0.0f);
	Anim->StepMotionState(0.016f, 1.0f, false);
	TestFalse(TEXT("no snap on first frame"), Anim->bForceInstantPoseSync);

	// Resident walks 3.75 m offscreen (phase = frac(3.75 / 1.5) = 0.5) and enters frustum.
	Anim->SetMotion(1.5f, false, false, 3.75f);
	Anim->StepMotionState(0.016f, 3.5f, true);
	TestTrue(TEXT("snaps on offscreen->visible resume"), Anim->bForceInstantPoseSync);
	TestEqual(TEXT("walk clip selected"), Anim->GetCurrentClip(), EAshfallMotionClip::Walk);
	TestEqual(TEXT("start position pre-advanced to phase 0.5"), Anim->StartPosition, 0.5f * Walk->GetPlayLength(), 0.02f);

	// Next rendered frame clears instant snap flag.
	Anim->StepMotionState(0.016f, 3.516f, true);
	TestFalse(TEXT("snap flag clears on steady rendered tick"), Anim->bForceInstantPoseSync);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigUnitsMultiFamilyTest, "Ashfall.Rig.ControlRigUnits.MultiFamilyExecution", AshfallTests::Flags)
bool FAshfallRigUnitsMultiFamilyTest::RunTest(const FString& Parameters)
{
	const TCHAR* SkelPaths[2] = {
		TEXT("/Game/Ashfall/Ported/Characters/colonist/SKEL_colonist.SKEL_colonist"),
		TEXT("/Game/Ashfall/Ported/Characters/rodin_yard_mechanic/SKEL_rodin_yard_mechanic.SKEL_rodin_yard_mechanic")
	};
	for (int32 S = 0; S < 2; ++S)
	{
		USkeleton* Skel = LoadObject<USkeleton>(nullptr, SkelPaths[S], nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Skel)
		{
			AddError(FString::Printf(TEXT("Missing test skeleton %s"), SkelPaths[S]));
			return false;
		}
		UClass* CRClass = LoadObject<UClass>(nullptr, TEXT("/Game/Ashfall/Rig/CR_AshfallPersonIK.CR_AshfallPersonIK_C"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		UControlRig* Rig = CRClass ? NewObject<UControlRig>(GetTransientPackage(), CRClass) : NewObject<UControlRig>(GetTransientPackage());
		Rig->Initialize(true);
		URigHierarchy* Hierarchy = Rig->GetHierarchy();
		if (!TestNotNull(TEXT("RigHierarchy initialized"), Hierarchy))
		{
			return false;
		}
		if (URigHierarchyController* HierCtrl = Hierarchy->GetController())
		{
			HierCtrl->ImportBones(Skel);
		}
		Rig->SetBoneInitialTransformsFromRefSkeleton(Skel->GetReferenceSkeleton());

		FControlRigExecuteContext Ctx;
		Ctx.Hierarchy = Hierarchy;

		// 1. Arm pose + finger curl (colonist thumb_01_l & rodin LeftHandThumb1)
		FRigUnit_AshfallArmPoseCorrect::StaticExecute(Ctx, 1.0f, 18.f, 12.f, 18.f, 0.f);

		// 2. Two-Bone Hand IK within reach (~75% arm span forward/down from T-pose shoulder)
		const int32 LeftArmIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("LeftArm"), ERigElementType::Bone));
		const int32 RightArmIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("RightArm"), ERigElementType::Bone));
		const int32 LeftHandIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("LeftHand"), ERigElementType::Bone));
		const int32 RightHandIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("RightHand"), ERigElementType::Bone));
		TestTrue(TEXT("LeftHand bone found"), LeftArmIdx != INDEX_NONE && LeftHandIdx != INDEX_NONE);
		TestTrue(TEXT("RightHand bone found"), RightArmIdx != INDEX_NONE && RightHandIdx != INDEX_NONE);
		if (LeftArmIdx == INDEX_NONE || RightArmIdx == INDEX_NONE || LeftHandIdx == INDEX_NONE || RightHandIdx == INDEX_NONE)
		{
			return false;
		}

		const FVector LeftShoulderPos = Hierarchy->GetGlobalTransform(LeftArmIdx).GetLocation();
		const FVector RightShoulderPos = Hierarchy->GetGlobalTransform(RightArmIdx).GetLocation();
		FTransform LeftTarget = Hierarchy->GetGlobalTransform(LeftHandIdx);
		FTransform RightTarget = Hierarchy->GetGlobalTransform(RightHandIdx);
		LeftTarget.SetLocation(LeftShoulderPos + (LeftTarget.GetLocation() - LeftShoulderPos) * 0.68f + FVector(0.f, 18.f, -10.f));
		RightTarget.SetLocation(RightShoulderPos + (RightTarget.GetLocation() - RightShoulderPos) * 0.68f + FVector(0.f, 18.f, -10.f));
		const FVector LeftPole = LeftShoulderPos + FVector(0.f, -45.f, -25.f);
		const FVector RightPole = RightShoulderPos + FVector(0.f, -45.f, -25.f);

		float LeftErr = -1.f;
		float RightErr = -1.f;
		float CounterOut = 0.f;
		int32 InternalCounter = 0;
		FRigUnit_AshfallHandTwoBoneIK::StaticExecute(
			Ctx, 1.0f, LeftTarget, RightTarget,
			LeftPole, RightPole,
			LeftErr, RightErr, CounterOut, InternalCounter);

		TestTrue(FString::Printf(TEXT("LeftHandErrorCm solved < 2 cm (got %.3f)"), LeftErr), LeftErr >= 0.f && LeftErr < 2.0f);
		TestTrue(FString::Printf(TEXT("RightHandErrorCm solved < 2 cm (got %.3f)"), RightErr), RightErr >= 0.f && RightErr < 2.0f);
		TestEqual(TEXT("HandSampleCounter incremented"), int32(CounterOut), 1);

		// 3. Head Look-At (neck vs Neck)
		const int32 HeadIdx = Hierarchy->GetIndex(FRigElementKey(TEXT("Head"), ERigElementType::Bone));
		TestTrue(TEXT("Head bone found"), HeadIdx != INDEX_NONE);
		const FQuat HeadBefore = Hierarchy->GetGlobalTransform(HeadIdx).GetRotation();
		FRigUnit_AshfallHeadLookAt::StaticExecute(Ctx, 1.0f, 30.f, 10.f, 0.35f, 0.14f, 0.f, 0.f, FVector::ZeroVector);
		const FQuat HeadAfter = Hierarchy->GetGlobalTransform(HeadIdx).GetRotation();
		TestFalse(TEXT("HeadLookAt rotated head"), HeadBefore.Equals(HeadAfter, 1e-4f));

		// 4. Evaluate compiled CR_AshfallPersonIK RigVM bytecode end-to-end when present
		if (CRClass)
		{
			FRigVMExternalVariable WVar = Rig->GetPublicVariableByName(TEXT("HandIKWeight"));
			FRigVMExternalVariable LVar = Rig->GetPublicVariableByName(TEXT("LeftHandTargetCS"));
			FRigVMExternalVariable RVar = Rig->GetPublicVariableByName(TEXT("RightHandTargetCS"));
			FRigVMExternalVariable LPVar = Rig->GetPublicVariableByName(TEXT("LeftPoleCS"));
			FRigVMExternalVariable RPVar = Rig->GetPublicVariableByName(TEXT("RightPoleCS"));
			FRigVMExternalVariable LookVar = Rig->GetPublicVariableByName(TEXT("LookAtWeight"));
			FRigVMExternalVariable YawVar = Rig->GetPublicVariableByName(TEXT("GazeYawDeg"));
			FRigVMExternalVariable ArmVar = Rig->GetPublicVariableByName(TEXT("ArmCorrectionWeight"));
			if (WVar.IsValid()) { WVar.SetValue<float>(1.0f); }
			if (LVar.IsValid()) { LVar.SetValue<FTransform>(LeftTarget); }
			if (RVar.IsValid()) { RVar.SetValue<FTransform>(RightTarget); }
			if (LPVar.IsValid()) { LPVar.SetValue<FVector>(LeftPole); }
			if (RPVar.IsValid()) { RPVar.SetValue<FVector>(RightPole); }
			if (LookVar.IsValid()) { LookVar.SetValue<float>(1.0f); }
			if (YawVar.IsValid()) { YawVar.SetValue<float>(25.f); }
			if (ArmVar.IsValid()) { ArmVar.SetValue<float>(1.0f); }
			Rig->Evaluate_AnyThread();

			FRigVMExternalVariable OutLErr = Rig->GetPublicVariableByName(TEXT("LeftHandErrorCm"));
			FRigVMExternalVariable OutCnt = Rig->GetPublicVariableByName(TEXT("HandSampleCounter"));
			if (OutLErr.IsValid())
			{
				const float VmErr = OutLErr.GetValue<float>();
				TestTrue(FString::Printf(TEXT("CR_AshfallPersonIK RigVM solved LeftHandErrorCm < 2 cm (got %.3f)"), VmErr), VmErr >= 0.f && VmErr < 2.0f);
			}
			if (OutCnt.IsValid())
			{
				TestTrue(TEXT("CR_AshfallPersonIK RigVM incremented HandSampleCounter"), OutCnt.GetValue<float>() >= 1.f);
			}
		}
	}
	return true;
}

#if WITH_EDITOR
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigAnimBlueprintBuilderTest, "Ashfall.Rig.AnimBlueprintBuilder.TransientCompile", AshfallTests::Flags)
bool FAshfallRigAnimBlueprintBuilderTest::RunTest(const FString& Parameters)
{
	USkeletalMesh* Mesh = nullptr;
	USkeleton* Skel = nullptr;
	UAnimSequence* Idle = nullptr;
	UAnimSequence* Walk = nullptr;
	if (!AshfallRigTests::LoadColonistTestAssets(Mesh, Skel, Idle, Walk))
	{
		AddError(TEXT("Missing colonist assets"));
		return false;
	}

	// 1. Skeleton-bound compile (Player mode)
	{
		UAnimBlueprintFactory* Factory = NewObject<UAnimBlueprintFactory>();
		Factory->TargetSkeleton = Skel;
		Factory->PreviewSkeletalMesh = Mesh;
		Factory->ParentClass = UAshfallPersonAnimInstance::StaticClass();
		Factory->BlueprintType = BPTYPE_Normal;
		Factory->bTemplate = false;

		UAnimBlueprint* Abp = Cast<UAnimBlueprint>(Factory->FactoryCreateNew(
			UAnimBlueprint::StaticClass(),
			GetTransientPackage(),
			FName(TEXT("ABP_TransientRigTest")),
			RF_Transient,
			nullptr,
			GWarn));
		if (!TestNotNull(TEXT("created transient AnimBlueprint"), Abp))
		{
			return false;
		}
		FString Error;
		const bool bOk = UAshfallAnimBlueprintBuilder::BuildPersonAnimBlueprint(Abp, nullptr, nullptr, Error);
		TestTrue(FString::Printf(TEXT("BuildPersonAnimBlueprint succeeded (%s)"), *Error), bOk);
		TestNotNull(TEXT("compiled GeneratedClass"), Abp->GeneratedClass.Get());
		if (!bOk) { return false; }
	}

	// 2. Template AnimBlueprint compile (per-family multi-skeleton mode)
	{
		UAnimBlueprintFactory* Factory = NewObject<UAnimBlueprintFactory>();
		Factory->ParentClass = UAshfallPersonAnimInstance::StaticClass();
		Factory->BlueprintType = BPTYPE_Normal;
		Factory->bTemplate = true;

		UAnimBlueprint* TemplateAbp = Cast<UAnimBlueprint>(Factory->FactoryCreateNew(
			UAnimBlueprint::StaticClass(),
			GetTransientPackage(),
			FName(TEXT("ABP_TransientTemplateTest")),
			RF_Transient,
			nullptr,
			GWarn));
		if (!TestNotNull(TEXT("created transient template AnimBlueprint"), TemplateAbp))
		{
			return false;
		}
		FString Error;
		const bool bOk = UAshfallAnimBlueprintBuilder::BuildPersonAnimBlueprint(TemplateAbp, nullptr, nullptr, Error);
		TestTrue(FString::Printf(TEXT("Template BuildPersonAnimBlueprint succeeded (%s)"), *Error), bOk);
		TestNotNull(TEXT("compiled Template GeneratedClass"), TemplateAbp->GeneratedClass.Get());
		return bOk;
	}
}
#endif

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigGeneratedAssetsTest, "Ashfall.Rig.GeneratedAssetsLoadAndCompile", AshfallTests::Flags)
bool FAshfallRigGeneratedAssetsTest::RunTest(const FString& Parameters)
{
	const FString AbpPath = TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson");
	if (!FPackageName::DoesPackageExist(TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson")))
	{
		AddInfo(TEXT("Skipping asset load check before rig pass generates /Game/Ashfall/Rig/ABP_AshfallPerson."));
		return true;
	}

	const TCHAR* ExpectedAssets[] = {
		TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson.ABP_AshfallPerson"),
		TEXT("/Game/Ashfall/Rig/ABP_AshfallPlayer.ABP_AshfallPlayer"),
		TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_hero.ABP_AshfallPerson_meshy_hero"),
		TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_ward.ABP_AshfallPerson_meshy_ward"),
		TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_rodin_hyper3d.ABP_AshfallPerson_rodin_hyper3d"),
		TEXT("/Game/Ashfall/Rig/CR_AshfallPersonIK.CR_AshfallPersonIK"),
		TEXT("/Game/Ashfall/Rig/IKR_AshfallHumanoid.IKR_AshfallHumanoid"),
		TEXT("/Game/Ashfall/Rig/IKR_Mannequin.IKR_Mannequin"),
		TEXT("/Game/Ashfall/Rig/RTG_Mannequin_to_colonist_player.RTG_Mannequin_to_colonist_player"),
		TEXT("/Game/Ashfall/Rig/RTG_Mannequin_to_meshy_hero.RTG_Mannequin_to_meshy_hero"),
		TEXT("/Game/Ashfall/Rig/RTG_Mannequin_to_meshy_ward.RTG_Mannequin_to_meshy_ward"),
		TEXT("/Game/Ashfall/Rig/RTG_Mannequin_to_rodin_hyper3d.RTG_Mannequin_to_rodin_hyper3d"),
	};
	bool bAllOk = true;
	for (const TCHAR* AssetPath : ExpectedAssets)
	{
		UObject* Loaded = StaticLoadObject(UObject::StaticClass(), nullptr, AssetPath);
		TestNotNull(AssetPath, Loaded);
		bAllOk &= (Loaded != nullptr);
	}

	// Verify UE5 Mannequin retargeted idle/walk/run sequences exist for representative characters across all 4 families.
	if (FPackageName::DoesPackageExist(TEXT("/Game/Ashfall/Rig/Locomotion/colonist/A_colonist_ue5_idle")))
	{
		const TCHAR* SampleChars[] = { TEXT("colonist"), TEXT("mira"), TEXT("courtyard_mender"), TEXT("courtyard_grower"), TEXT("rodin_yard_mechanic") };
		const TCHAR* Roles[] = { TEXT("idle"), TEXT("walk"), TEXT("run") };
		for (const TCHAR* Cid : SampleChars)
		{
			for (const TCHAR* Role : Roles)
			{
				const FString SeqPath = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_%s.A_%s_ue5_%s"), Cid, Cid, Role, Cid, Role);
				UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, *SeqPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				TestNotNull(*SeqPath, Seq);
				bAllOk &= (Seq != nullptr);
			}
		}
		if (UAnimSequence* MannyWalk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd.MF_Unarmed_Walk_Fwd"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			const float Dur = FMath::Max(0.01f, MannyWalk->GetPlayLength());
			const FVector Disp = MannyWalk->ExtractRootMotionFromRange(0.0, Dur, FAnimExtractContext()).GetTranslation();
			AddInfo(FString::Printf(TEXT("MannyWalk dur=%.4fs rootDisp=%.2fcm speed=%.3fm/s"), Dur, Disp.Size2D(), (Disp.Size2D() / 100.0) / Dur));
		}
		if (UAnimSequence* MannyJog = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd.MF_Unarmed_Jog_Fwd"), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			const float Dur = FMath::Max(0.01f, MannyJog->GetPlayLength());
			const FVector Disp = MannyJog->ExtractRootMotionFromRange(0.0, Dur, FAnimExtractContext()).GetTranslation();
			AddInfo(FString::Printf(TEXT("MannyJog dur=%.4fs rootDisp=%.2fcm speed=%.3fm/s"), Dur, Disp.Size2D(), (Disp.Size2D() / 100.0) / Dur));
		}
	}

	// Verify ABP_AshfallPlayer class binds cleanly and inherits UAshfallPersonAnimInstance + UAshfallPeopleAnimInstance.
	UClass* PlayerAnimCls = LoadObject<UClass>(nullptr, TEXT("/Game/Ashfall/Rig/ABP_AshfallPlayer.ABP_AshfallPlayer_C"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	TestNotNull(TEXT("ABP_AshfallPlayer_C loads"), PlayerAnimCls);
	if (PlayerAnimCls)
	{
		TestTrue(TEXT("ABP_AshfallPlayer_C IsChildOf UAshfallPersonAnimInstance"), PlayerAnimCls->IsChildOf(UAshfallPersonAnimInstance::StaticClass()));
		TestTrue(TEXT("ABP_AshfallPlayer_C IsChildOf UAshfallPeopleAnimInstance"), PlayerAnimCls->IsChildOf(UAshfallPeopleAnimInstance::StaticClass()));

		// End-to-end skeletal component tick + ControlRig evaluation + HandError telemetry readback.
		USkeletalMesh* Mesh = nullptr;
		USkeleton* Skel = nullptr;
		UAnimSequence* Idle = nullptr;
		UAnimSequence* Walk = nullptr;
		if (AshfallRigTests::LoadColonistTestAssets(Mesh, Skel, Idle, Walk))
		{
			if (UWorld* World = UWorld::CreateWorld(EWorldType::Game, false))
			{
				FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
				WorldCtx.SetCurrentWorld(World);
				World->InitializeActorsForPlay(FURL());

				if (AActor* Host = World->SpawnActor<AActor>())
				{
					USkeletalMeshComponent* SkelComp = NewObject<USkeletalMeshComponent>(Host);
					SkelComp->SetSkeletalMesh(Mesh);
					SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
					SkelComp->RegisterComponent();
					SkelComp->SetAnimInstanceClass(PlayerAnimCls);

					UAshfallPersonAnimInstance* NativeAnim = Cast<UAshfallPersonAnimInstance>(SkelComp->GetAnimInstance());
					UAshfallPeopleAnimInstance* BaseAnim = Cast<UAshfallPeopleAnimInstance>(SkelComp->GetAnimInstance());
					TestNotNull(TEXT("ABP_AshfallPlayer_C spawned UAshfallPersonAnimInstance"), NativeAnim);
					TestNotNull(TEXT("ABP_AshfallPlayer_C accessible as UAshfallPeopleAnimInstance"), BaseAnim);
					if (NativeAnim && BaseAnim)
					{
						NativeAnim->bEnableFootIK = false; // No ground geometry in isolated test world
						NativeAnim->SetClips(Idle, Walk, nullptr, nullptr);
						if (UAnimSequence* UE5Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Ashfall/Rig/Locomotion/colonist/A_colonist_ue5_idle.A_colonist_ue5_idle"), nullptr, LOAD_NoWarn | LOAD_Quiet))
						{
							USkeletalMeshComponent* ProbeOrig = NewObject<USkeletalMeshComponent>(Host);
							ProbeOrig->SetSkeletalMesh(Mesh);
							ProbeOrig->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
							ProbeOrig->RegisterComponent();
							ProbeOrig->PlayAnimation(Idle, true);
							ProbeOrig->TickAnimation(0.2f, false);
							ProbeOrig->RefreshBoneTransforms();

							USkeletalMeshComponent* ProbeUe5 = NewObject<USkeletalMeshComponent>(Host);
							ProbeUe5->SetSkeletalMesh(Mesh);
							ProbeUe5->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
							ProbeUe5->RegisterComponent();
							ProbeUe5->PlayAnimation(UE5Idle, true);
							ProbeUe5->TickAnimation(0.2f, false);
							ProbeUe5->RefreshBoneTransforms();

							AddInfo(FString::Printf(TEXT("Colonist SingleNode Orig(HipsZ=%.2f HeadZ=%.2f FootZ=%.2f) vs UE5Idle(HipsZ=%.2f HeadZ=%.2f ThighZ=%.2f FootZ=%.2f)"),
								ProbeOrig->GetBoneLocation(TEXT("Hips"), EBoneSpaces::ComponentSpace).Z,
								ProbeOrig->GetBoneLocation(TEXT("Head"), EBoneSpaces::ComponentSpace).Z,
								ProbeOrig->GetBoneLocation(TEXT("LeftFoot"), EBoneSpaces::ComponentSpace).Z,
								ProbeUe5->GetBoneLocation(TEXT("Hips"), EBoneSpaces::ComponentSpace).Z,
								ProbeUe5->GetBoneLocation(TEXT("Head"), EBoneSpaces::ComponentSpace).Z,
								ProbeUe5->GetBoneLocation(TEXT("LeftUpLeg"), EBoneSpaces::ComponentSpace).Z,
								ProbeUe5->GetBoneLocation(TEXT("LeftFoot"), EBoneSpaces::ComponentSpace).Z));
							const FTransform Ref0 = Mesh->GetRefSkeleton().GetRefBonePose()[0];
							AddInfo(FString::Printf(TEXT("Colonist RefBone0=%s T=(%.2f,%.2f,%.2f) R=(%.1f,%.1f,%.1f) S=(%.2f,%.2f,%.2f)"),
								*Mesh->GetRefSkeleton().GetBoneName(0).ToString(),
								Ref0.GetLocation().X, Ref0.GetLocation().Y, Ref0.GetLocation().Z,
								Ref0.Rotator().Pitch, Ref0.Rotator().Yaw, Ref0.Rotator().Roll,
								Ref0.GetScale3D().X, Ref0.GetScale3D().Y, Ref0.GetScale3D().Z));
						}
						const FVector ShoulderL = SkelComp->GetBoneLocation(TEXT("LeftArm"), EBoneSpaces::ComponentSpace);
						const FVector ShoulderR = SkelComp->GetBoneLocation(TEXT("RightArm"), EBoneSpaces::ComponentSpace);
						const FVector HandL = SkelComp->GetBoneLocation(TEXT("LeftHand"), EBoneSpaces::ComponentSpace);
						const FVector HandR = SkelComp->GetBoneLocation(TEXT("RightHand"), EBoneSpaces::ComponentSpace);
						NativeAnim->BodyOverride.Clip = Walk;
						NativeAnim->BodyOverride.Weight = 1.f;
						NativeAnim->BodyOverride.HandWeight = 1.f;
						NativeAnim->BodyOverride.HandCS[0] = ShoulderL + (HandL - ShoulderL) * 0.68f + FVector(0.f, 18.f, -10.f);
						NativeAnim->BodyOverride.HandCS[1] = ShoulderR + (HandR - ShoulderR) * 0.68f + FVector(0.f, 18.f, -10.f);
						NativeAnim->BodyOverride.PoleCS[0] = ShoulderL + FVector(0.f, -45.f, -25.f);
						NativeAnim->BodyOverride.PoleCS[1] = ShoulderR + FVector(0.f, -45.f, -25.f);

						for (int32 Step = 0; Step < 3; ++Step)
						{
							SkelComp->TickAnimation(0.016f, false);
							SkelComp->RefreshBoneTransforms();
						}
						const float BaseErrL = BaseAnim->GetHandError(0);
						const float BaseErrR = BaseAnim->GetHandError(1);
						const int32 Sample = BaseAnim->GetHandSample();
						TestTrue(FString::Printf(TEXT("Live ABP_AshfallPlayer LeftHandErrorCm >= 0 && < 8 cm (got %.3f)"), BaseErrL), BaseErrL >= 0.f && BaseErrL < 8.0f);
						TestTrue(FString::Printf(TEXT("Live ABP_AshfallPlayer RightHandErrorCm >= 0 && < 8 cm (got %.3f)"), BaseErrR), BaseErrR >= 0.f && BaseErrR < 8.0f);
						TestTrue(FString::Printf(TEXT("Live ABP_AshfallPlayer HandSample > 0 (got %d)"), Sample), Sample > 0);
						TestTrue(TEXT("Live ABP_AshfallPlayer IsRigBound"), BaseAnim->IsRigBound());
						bAllOk &= (BaseErrL >= 0.f && BaseErrL < 8.0f && BaseErrR >= 0.f && BaseErrR < 8.0f && Sample > 0);
					}
					else
					{
						bAllOk = false;
					}
				}
				GEngine->DestroyWorldContext(World);
				World->DestroyWorld(false);
			}
		}
	}
	return bAllOk && PlayerAnimCls != nullptr;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallRigNpcRolloutBindingTest, "Ashfall.Rig.NpcTemplateAbpBindingAndUE5ClipGate", AshfallTests::Flags)
bool FAshfallRigNpcRolloutBindingTest::RunTest(const FString& Parameters)
{
	if (!FPackageName::DoesPackageExist(TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_hero")))
	{
		AddInfo(TEXT("Skipping NPC ABP binding test before rig pass generates ABP_AshfallPerson_* templates."));
		return true;
	}

	struct FFamilyBindingCase
	{
		const TCHAR* CharId;
		const TCHAR* AbpClassPath;
	};
	const FFamilyBindingCase Cases[] = {
		{ TEXT("mira"), TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_hero.ABP_AshfallPerson_meshy_hero_C") },
		{ TEXT("courtyard_mender"), TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_ward.ABP_AshfallPerson_meshy_ward_C") },
		{ TEXT("courtyard_grower"), TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_meshy_ward.ABP_AshfallPerson_meshy_ward_C") },
		{ TEXT("rodin_yard_mechanic"), TEXT("/Game/Ashfall/Rig/ABP_AshfallPerson_rodin_hyper3d.ABP_AshfallPerson_rodin_hyper3d_C") },
	};

	bool bAllOk = true;
	if (UWorld* World = UWorld::CreateWorld(EWorldType::Game, false))
	{
		FWorldContext& WorldCtx = GEngine->CreateNewWorldContext(EWorldType::Game);
		WorldCtx.SetCurrentWorld(World);
		World->InitializeActorsForPlay(FURL());

		if (AActor* Host = World->SpawnActor<AActor>())
		{
			for (const FFamilyBindingCase& Case : Cases)
			{
				const FString MeshPath = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/SK_%s.SK_%s"), Case.CharId, Case.CharId, Case.CharId);
				USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				UClass* AbpCls = LoadObject<UClass>(nullptr, Case.AbpClassPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				TestNotNull(*MeshPath, Mesh);
				TestNotNull(Case.AbpClassPath, AbpCls);
				if (!Mesh || !AbpCls)
				{
					bAllOk = false;
					continue;
				}

				USkeletalMeshComponent* Comp = NewObject<USkeletalMeshComponent>(Host);
				Comp->SetSkeletalMesh(Mesh);
				Comp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				Comp->RegisterComponent();
				Comp->SetAnimInstanceClass(AbpCls);

				UAshfallPersonAnimInstance* Anim = Cast<UAshfallPersonAnimInstance>(Comp->GetAnimInstance());
				TestNotNull(FString::Printf(TEXT("%s bound UAshfallPersonAnimInstance via %s"), Case.CharId, Case.AbpClassPath), Anim);
				if (!Anim)
				{
					bAllOk = false;
					continue;
				}

				const FString IdlePath = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_idle.A_%s_ue5_idle"), Case.CharId, Case.CharId, Case.CharId);
				const FString WalkPath = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_walk.A_%s_ue5_walk"), Case.CharId, Case.CharId, Case.CharId);
				const FString RunPath = FString::Printf(TEXT("/Game/Ashfall/Rig/Locomotion/%s/A_%s_ue5_run.A_%s_ue5_run"), Case.CharId, Case.CharId, Case.CharId);
				const FString TalkPath = FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_talk.A_%s_talk"), Case.CharId, Case.CharId, Case.CharId);
				UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, *IdlePath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				UAnimSequence* Walk = LoadObject<UAnimSequence>(nullptr, *WalkPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				UAnimSequence* Run = LoadObject<UAnimSequence>(nullptr, *RunPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				UAnimSequence* Talk = LoadObject<UAnimSequence>(nullptr, *TalkPath, nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (Idle && Walk)
				{
					Anim->WalkStrideSpeed = UAshfallPersonAnimInstance::UE5WalkStrideSpeed;
					Anim->RunStrideSpeed = UAshfallPersonAnimInstance::UE5RunStrideSpeed;
					Anim->Arms.bEnabled = true;
					Anim->Arms.Weight = 0.85f;
					Anim->bArmsActive = true;
					Anim->bUsingUE5LocomotionClips = true;
					Anim->bEnableFootIK = false;
					Anim->SetClips(Idle, Walk, Run ? Run : Walk, Talk ? Talk : Idle);

					Anim->SetMotion(1.4f, false, false);
					Anim->StepMotionState(0.016f, 1.0f, true);
					TestEqual(FString::Printf(TEXT("%s UE5 Walk suppresses legacy ArmCorrectionWeight"), Case.CharId), Anim->ArmCorrectionWeight, 0.f, 1e-4f);
					for (int32 Step = 0; Step < 20; ++Step)
					{
						Comp->TickAnimation(0.02f, false);
						Comp->RefreshBoneTransforms();
					}
					const FName FootName = (Comp->GetBoneIndex(TEXT("LeftFoot")) != INDEX_NONE) ? TEXT("LeftFoot") : TEXT("foot_l");
					const FVector FootCS = Comp->GetBoneLocation(FootName, EBoneSpaces::ComponentSpace);
					const FVector HipsCS = Comp->GetBoneLocation(TEXT("Hips"), EBoneSpaces::ComponentSpace);
					USkeletalMeshComponent* ProbeOrig = NewObject<USkeletalMeshComponent>(Host);
					ProbeOrig->SetSkeletalMesh(Mesh);
					ProbeOrig->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
					ProbeOrig->RegisterComponent();
					if (UAnimSequence* OrigIdle = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Ashfall/Ported/Characters/%s/A_%s_idle.A_%s_idle"), Case.CharId, Case.CharId, Case.CharId), nullptr, LOAD_NoWarn | LOAD_Quiet))
					{
						ProbeOrig->PlayAnimation(OrigIdle, true);
						ProbeOrig->TickAnimation(0.2f, false);
						ProbeOrig->RefreshBoneTransforms();
					}
					const FVector OrigHips = ProbeOrig->GetBoneLocation(TEXT("Hips"), EBoneSpaces::ComponentSpace);
					const FVector OrigFoot = ProbeOrig->GetBoneLocation(FootName, EBoneSpaces::ComponentSpace);
					const FVector Ue5Head = Comp->GetBoneLocation(TEXT("Head"), EBoneSpaces::ComponentSpace);
					const FTransform Ref0 = Mesh->GetRefSkeleton().GetRefBonePose()[0];
					AddInfo(FString::Printf(TEXT("%s Ref0 T=(%.1f,%.1f,%.1f) OrigIdle(HipsZ=%.2f FootZ=%.2f) vs UE5Walk(HipsZ=%.2f HeadZ=%.2f FootZ=%.2f)"),
						Case.CharId, Ref0.GetLocation().X, Ref0.GetLocation().Y, Ref0.GetLocation().Z,
						OrigHips.Z, OrigFoot.Z, HipsCS.Z, Ue5Head.Z, FootCS.Z));

					if (Talk && Talk != Idle)
					{
						Anim->SetMotion(0.0f, false, true);
						Anim->StepMotionState(0.016f, 1.016f, true);
						TestEqual(FString::Printf(TEXT("%s legacy Talk keeps ArmCorrectionWeight"), Case.CharId), Anim->ArmCorrectionWeight, 0.85f, 1e-4f);
					}
					TestTrue(FString::Printf(TEXT("%s IsRigBound"), Case.CharId), Anim->IsRigBound());
				}
			}
		}

		GEngine->DestroyWorldContext(World);
		World->DestroyWorld(false);
	}
	return bAllOk;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallTorsoClearanceElbowGuardTest, "Ashfall.Rig.TorsoClearanceElbowGuard", AshfallTests::Flags)
bool FAshfallTorsoClearanceElbowGuardTest::RunTest(const FString& Parameters)
{
	UControlRig* Rig = NewObject<UControlRig>(GetTransientPackage());
	if (Rig) { Rig->Initialize(true); }
	URigHierarchy* Hierarchy = Rig ? Rig->GetHierarchy() : nullptr;
	URigHierarchyController* Ctrl = Hierarchy ? Hierarchy->GetController() : nullptr;
	TestNotNull(TEXT("HierarchyController valid"), Ctrl);
	if (!Ctrl) { return false; }

	auto AddRigBone = [](URigHierarchyController* C, const TCHAR* Name, const TCHAR* ParentName, const FVector& WorldPos) -> int32
	{
		const FRigElementKey ParentKey = ParentName ? FRigElementKey(FName(ParentName), ERigElementType::Bone) : FRigElementKey();
		const FRigElementKey Key = C->AddBone(FName(Name), ParentKey, FTransform(FQuat::Identity, WorldPos), true, ERigBoneType::User);
		return C->GetHierarchy()->GetIndex(Key);
	};

	const int32 PelvisIdx = AddRigBone(Ctrl, TEXT("pelvis"), nullptr, FVector(0.f, 0.f, 95.f));
	const int32 SpineIdx = AddRigBone(Ctrl, TEXT("spine_02"), TEXT("pelvis"), FVector(0.f, 0.f, 118.f));
	AddRigBone(Ctrl, TEXT("upperarm_l"), TEXT("spine_02"), FVector(20.f, 0.f, 146.f));
	const int32 ForeLIdx = AddRigBone(Ctrl, TEXT("lowerarm_l"), TEXT("upperarm_l"), FVector(12.f, 0.f, 118.f));
	AddRigBone(Ctrl, TEXT("hand_l"), TEXT("lowerarm_l"), FVector(16.f, 14.f, 98.f));
	AddRigBone(Ctrl, TEXT("upperarm_r"), TEXT("spine_02"), FVector(-20.f, 0.f, 146.f));
	const int32 ForeRIdx = AddRigBone(Ctrl, TEXT("lowerarm_r"), TEXT("upperarm_r"), FVector(-32.f, 0.f, 118.f));
	AddRigBone(Ctrl, TEXT("hand_r"), TEXT("lowerarm_r"), FVector(-32.f, 14.f, 98.f));
	(void)PelvisIdx;
	(void)SpineIdx;

	FControlRigExecuteContext Ctx;
	Ctx.Hierarchy = Hierarchy;

	const float LeftXBefore = Hierarchy->GetGlobalTransform(ForeLIdx).GetLocation().X;
	const float RightXBefore = Hierarchy->GetGlobalTransform(ForeRIdx).GetLocation().X;

	// Weight=0 keeps pure abduction pull disabled so only TorsoClearanceRadiusCm acts.
	FRigUnit_AshfallArmPoseCorrect::StaticExecute(Ctx, 0.f, 0.f, 0.f, 18.f, 24.f);

	const float LeftXAfter = Hierarchy->GetGlobalTransform(ForeLIdx).GetLocation().X;
	const float RightXAfter = Hierarchy->GetGlobalTransform(ForeRIdx).GetLocation().X;
	TestTrue(FString::Printf(TEXT("clipped left elbow pushed outward (%.2f -> %.2f)"), LeftXBefore, LeftXAfter), LeftXAfter > LeftXBefore + 5.f);
	TestEqual(TEXT("already-clear right elbow left untouched"), RightXAfter, RightXBefore, 1e-2f);
	return true;
}

#endif
