#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimBlueprintGeneratedClass.h"
#include "Camera/AshfallConversationCamera.h"
#include "Characters/AshfallMetaHumanFaceAnimInstance.h"
#include "CineCameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/PackageName.h"
#include "Npc/AshfallPersonAnimInstance.h"
#include "PoseSearch/AnimNode_MotionMatching.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "PoseSearch/PoseSearchDerivedData.h"
#include "PoseSearch/PoseSearchSchema.h"
#include "UObject/UObjectGlobals.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallMotionMatchingMathTest, "Ashfall.MotionMatching.TrajectoryAndWarpingMath", AshfallTests::Flags)
bool FAshfallMotionMatchingMathTest::RunTest(const FString&)
{
	// Idle orientation warp = 0, stride scale = 1
	TestEqual(TEXT("idle orient zero"), FAshfallMotionMatchingMath::ComputeOrientationWarpAngleDeg(FVector::ForwardVector, FVector::ZeroVector, 0.f), 0.f, 1e-4f);
	TestEqual(TEXT("idle stride 1"), FAshfallMotionMatchingMath::ComputeStrideWarpScale(0.f, 3.0f), 1.f, 1e-4f);

	// 45 deg right/left velocity
	const FVector DiagVel(100.f, 100.f, 0.f);
	const float Angle45 = FAshfallMotionMatchingMath::ComputeOrientationWarpAngleDeg(FVector::ForwardVector, DiagVel, 1.4f, 60.f);
	TestEqual(TEXT("45 deg orient"), Angle45, 45.f, 0.5f);

	// Backward velocity (>110 deg) folds smoothly instead of twisting 180 deg
	const FVector BackRightVel(-100.f, 20.f, 0.f);
	const float Folded = FAshfallMotionMatchingMath::ComputeOrientationWarpAngleDeg(FVector::ForwardVector, BackRightVel, 1.5f, 60.f);
	TestTrue(TEXT("folded backward angle bounded"), FMath::Abs(Folded) <= 60.f);

	// Stride clamping
	TestEqual(TEXT("stride clamped low"), FAshfallMotionMatchingMath::ComputeStrideWarpScale(0.5f, 3.0f, 0.6f, 1.35f), 0.6f, 1e-4f);
	TestEqual(TEXT("stride clamped high"), FAshfallMotionMatchingMath::ComputeStrideWarpScale(8.0f, 3.0f, 0.6f, 1.35f), 1.35f, 1e-4f);
	TestEqual(TEXT("stride nominal"), FAshfallMotionMatchingMath::ComputeStrideWarpScale(3.0f, 3.0f, 0.6f, 1.35f), 1.0f, 1e-4f);

	// Trajectory builder
	FTransformTrajectory Traj;
	const FTransform ActorT(FQuat::Identity, FVector(100.f, 200.f, 0.f));
	FAshfallMotionMatchingMath::BuildQueryTrajectory(ActorT, FVector(300.f, 0.f, 0.f), 3.0f, true, Traj);
	TestEqual(TEXT("7 trajectory samples"), Traj.Samples.Num(), 7);
	if (Traj.Samples.Num() == 7)
	{
		TestEqual(TEXT("sample 0 time"), Traj.Samples[0].TimeInSeconds, -0.30f, 1e-4f);
		TestEqual(TEXT("sample 2 time"), Traj.Samples[2].TimeInSeconds, 0.0f, 1e-4f);
		TestEqual(TEXT("sample 6 time"), Traj.Samples[6].TimeInSeconds, 0.75f, 1e-4f);
		TestTrue(TEXT("future sample advances X"), Traj.Samples[6].Position.X > Traj.Samples[2].Position.X + 150.f);
	}

	// Mesh-space (-90 deg yaw) trajectory verification (+Y = actor +X forward)
	FTransformTrajectory MeshTraj;
	const FTransform MeshT(FRotator(0.f, -90.f, 0.f).Quaternion(), FVector(100.f, 200.f, 0.f));
	FAshfallMotionMatchingMath::BuildQueryTrajectory(MeshT, FVector(300.f, 0.f, 0.f), 3.0f, true, MeshTraj, FVector::ForwardVector);
	TestEqual(TEXT("mesh traj 7 samples"), MeshTraj.Samples.Num(), 7);
	if (MeshTraj.Samples.Num() == 7)
	{
		const FVector LocalFuture = MeshT.InverseTransformPosition(MeshTraj.Samples[6].Position);
		TestEqual(TEXT("mesh-local future Y ~ +225"), float(LocalFuture.Y), 225.f, 1.f);
		TestEqual(TEXT("mesh-local future X ~ 0"), float(LocalFuture.X), 0.f, 1.f);
		TestTrue(TEXT("mesh-local future facing aligns with mesh rot"), MeshTraj.Samples[6].Facing.AngularDistance(MeshT.GetRotation()) < 0.02f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallMotionMatchingAssetsTest, "Ashfall.MotionMatching.DatabaseAndAnimBlueprintAssets", AshfallTests::Flags)
bool FAshfallMotionMatchingAssetsTest::RunTest(const FString&)
{
	UPoseSearchSchema* Schema = LoadObject<UPoseSearchSchema>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Rig/PSS_AshfallMetaHuman.PSS_AshfallMetaHuman"));
	UPoseSearchDatabase* Db = LoadObject<UPoseSearchDatabase>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Rig/PSD_AshfallMetaHumanLocomotion.PSD_AshfallMetaHumanLocomotion"));
	TestNotNull(TEXT("PoseSearchSchema loaded"), Schema);
	TestNotNull(TEXT("PoseSearchDatabase loaded"), Db);
	if (Schema && Db)
	{
		TestEqual(TEXT("Db references Schema"), Db->Schema.Get(), const_cast<const UPoseSearchSchema*>(Schema));
		TestTrue(TEXT("Db has >= 6 animation assets"), Db->GetNumAnimationAssets() >= 6);
#if WITH_EDITOR
		FlushAsyncLoading();
		const_cast<UPoseSearchSchema*>(Schema)->ConditionalPostLoad();
		for (int32 Idx = 0; Idx < Db->GetNumAnimationAssets(); ++Idx)
		{
			if (UObject* Asset = Db->GetAnimationAsset(Idx))
			{
				Asset->ConditionalPostLoad();
			}
		}
		Db->ConditionalPostLoad();
		const UE::PoseSearch::EAsyncBuildIndexResult BuildRes =
			UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
				Db,
				UE::PoseSearch::ERequestAsyncBuildFlag::NewRequest | UE::PoseSearch::ERequestAsyncBuildFlag::WaitForCompletion);
		TestEqual(TEXT("Db async build succeeded"), int32(BuildRes), int32(UE::PoseSearch::EAsyncBuildIndexResult::Success));
#endif
		TestTrue(TEXT("Db search index has poses"), Db->GetSearchIndex().GetNumPoses() > 0);
	}

	for (const TCHAR* AbpPath : {
		TEXT("/Game/Ashfall/MetaHumans/Rig/ABP_AshfallPersonMetaHuman.ABP_AshfallPersonMetaHuman"),
		TEXT("/Game/Ashfall/MetaHumans/Rig/ABP_AshfallPlayerMetaHuman.ABP_AshfallPlayerMetaHuman")
	})
	{
		UAnimBlueprint* Abp = LoadObject<UAnimBlueprint>(nullptr, AbpPath);
		TestNotNull(TEXT("MetaHuman AnimBlueprint loaded"), Abp);
		if (Abp)
		{
			TestNotEqual(TEXT("AnimBlueprint not BS_Error"), int32(Abp->Status), int32(BS_Error));
			TestNotNull(TEXT("AnimBlueprint GeneratedClass valid"), Abp->GeneratedClass.Get());
			if (UClass* GenClass = Abp->GeneratedClass.Get())
			{
				const UObject* Cdo = GenClass->GetDefaultObject();
				bool bFoundMotionMatchingNode = false;
				const UPoseSearchDatabase* CompiledDb = nullptr;
				for (TFieldIterator<FStructProperty> It(GenClass); It; ++It)
				{
					if (It->Struct && It->Struct->IsChildOf(FAnimNode_MotionMatching::StaticStruct()))
					{
						bFoundMotionMatchingNode = true;
						if (const void* NodePtr = It->ContainerPtrToValuePtr<void>(Cdo))
						{
							if (const FObjectProperty* DbProp = FindFProperty<FObjectProperty>(It->Struct, TEXT("Database")))
							{
								CompiledDb = Cast<UPoseSearchDatabase>(DbProp->GetObjectPropertyValue_InContainer(NodePtr));
							}
						}
						break;
					}
				}
				TestTrue(TEXT("Compiled AnimBP contains FAnimNode_MotionMatching"), bFoundMotionMatchingNode);
				TestEqual(TEXT("Compiled FAnimNode_MotionMatching Database matches PSD_AshfallMetaHumanLocomotion"), CompiledDb, const_cast<const UPoseSearchDatabase*>(Db));
			}
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallFaceRigLogicTest, "Ashfall.Face.ActiveSpeakerRigLogicAndFallback", AshfallTests::Flags)
bool FAshfallFaceRigLogicTest::RunTest(const FString&)
{
	FAshfallFacialRigMath::FInput In;
	In.bSpeaking = true;
	In.SpeechPhase = 0.7f;
	In.SpeechIntensity = 0.85f;
	In.BlinkAlpha = 0.4f;
	In.EyeYawDeg = 4.5f;
	In.EyePitchDeg = -1.5f;
	In.WarmthAlpha = 1.0f;
	In.Seed = 42u;

	TArray<TPair<FName, float>> Curves;
	FAshfallFacialRigMath::ComputeExpressionCurves(In, Curves);
	TestTrue(TEXT("emitted >= 18 curves"), Curves.Num() >= 18);
	bool bSawJaw = false;
	bool bSawBlink = false;
	for (const TPair<FName, float>& P : Curves)
	{
		TestTrue(TEXT("curve normalized [0..1]"), P.Value >= 0.f && P.Value <= 1.f);
		if (P.Key == TEXT("CTRL_expressions_jawOpen")) { bSawJaw = P.Value > 0.05f; }
		if (P.Key == TEXT("CTRL_expressions_eyeBlinkL")) { bSawBlink = FMath::IsNearlyEqual(P.Value, 0.4f, 1e-4f); }
	}
	TestTrue(TEXT("jawOpen active while speaking"), bSawJaw);
	TestTrue(TEXT("eyeBlinkL matches blinkAlpha"), bSawBlink);

	USkeletalMesh* BrannFace = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/MetaHumans/Assembled/MHC_Hero_Brann/Face/SKM_MHC_Hero_Brann_FaceMesh.SKM_MHC_Hero_Brann_FaceMesh"));
	TestNotNull(TEXT("Brann FaceMesh loaded"), BrannFace);
	if (BrannFace)
	{
		TestTrue(TEXT("Brann FaceMesh has DNA"), FAshfallFacialRigMath::SkeletalMeshHasDNA(BrannFace));
	}

	USkeletalMesh* MannequinBody = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Ashfall/Characters/Bodies/SK_Body_Male.SK_Body_Male"));
	if (MannequinBody)
	{
		TestFalse(TEXT("Mannequin BodyMesh has no DNA"), FAshfallFacialRigMath::SkeletalMeshHasDNA(MannequinBody));
	}

	USkeletalMeshComponent* TempComp = NewObject<USkeletalMeshComponent>();
	UAshfallMetaHumanFaceAnimInstance* FaceAnim = NewObject<UAshfallMetaHumanFaceAnimInstance>(TempComp);
	TestFalse(TEXT("crowd default RigLogic inactive"), FaceAnim->IsRigLogicActive());
	FaceAnim->SetForceActiveSpeaker(true);
	FaceAnim->SetForceActiveSpeaker(false);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAshfallConversationCineOpticsTest, "Ashfall.Camera.ConversationCineOptics", AshfallTests::Flags)
bool FAshfallConversationCineOpticsTest::RunTest(const FString&)
{
	const float Focal40 = FAshfallConversationFraming::FocalLengthFromVerticalFovMm(40.f, 20.25f);
	TestTrue(TEXT("40 deg VFOV full-frame ~27.8mm"), FMath::IsNearlyEqual(Focal40, 27.81f, 0.25f));

	UAshfallConversationCamera* Conv = NewObject<UAshfallConversationCamera>();
	UCineCameraComponent* Cine = NewObject<UCineCameraComponent>();
	Conv->SetCineCamera(Cine);
	TestFalse(TEXT("cine optics inactive when not framing"), Conv->IsCineOpticsActive());
	TestEqual(TEXT("cine filmback sensor width"), Cine->Filmback.SensorWidth, 36.f, 1e-4f);
	TestEqual(TEXT("cine filmback sensor height"), Cine->Filmback.SensorHeight, 20.25f, 1e-4f);
	TestEqual(TEXT("cine blade count"), Cine->LensSettings.DiaphragmBladeCount, 7);
	return true;
}
#endif
