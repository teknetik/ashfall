#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/AshfallConversationCamera.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Core/AshfallUnitySpace.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Player/AshfallCharacter.h"
#include "Tests/AutomationCommon.h"
#include "TimerManager.h"
#include "UI/AshfallSettings.h"
#include "UI/AshfallUiSubsystem.h"

#define ASHFALL_PLAYER_CAMERA_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallPlayerCameraTestSupport
{
	struct FScopedReducedMotion
	{
		bool Previous = false;
		explicit FScopedReducedMotion(bool bEnable)
			: Previous(FAshfallSettings::Get().bReducedMotion)
		{
			FAshfallSettings::Get().bReducedMotion = bEnable;
		}
		~FScopedReducedMotion()
		{
			FAshfallSettings::Get().bReducedMotion = Previous;
		}
	};

	struct FPlayerWorldRig
	{
		FTestWorldWrapper Wrapper;
		UWorld* World = nullptr;
		APlayerController* PC = nullptr;
		AAshfallCharacter* Character = nullptr;

		bool Init(FAutomationTestBase& Test)
		{
			if (!Test.TestTrue(TEXT("CreateTestWorld"), Wrapper.CreateTestWorld(EWorldType::Game)))
			{
				return false;
			}
			World = Wrapper.GetTestWorld();
			if (!Test.TestNotNull(TEXT("TestWorld"), World))
			{
				return false;
			}
			if (!Test.TestTrue(TEXT("BeginPlayInTestWorld"), Wrapper.BeginPlayInTestWorld()))
			{
				return false;
			}
			// Suppress UMG widget creation in headless -nullrhi test worlds without an attached ULocalPlayer.
			if (UAshfallUiSubsystem* Ui = World->GetSubsystem<UAshfallUiSubsystem>())
			{
				World->GetTimerManager().ClearAllTimersForObject(Ui);
			}

			// Spawn a static floor so CharacterMovement stays grounded during movement/rotation ticks.
			AActor* Floor = World->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
			if (Floor)
			{
				UBoxComponent* Box = NewObject<UBoxComponent>(Floor, TEXT("FloorBox"));
				Box->SetBoxExtent(FVector(5000.0, 5000.0, 50.0));
				Box->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
				Floor->SetRootComponent(Box);
				Box->RegisterComponent();
				Floor->SetActorLocation(FVector(0.0, 0.0, -50.0));
			}

			PC = World->SpawnActor<APlayerController>(APlayerController::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
			Character = World->SpawnActor<AAshfallCharacter>(AAshfallCharacter::StaticClass(), FVector(0.0, 0.0, 100.0), FRotator::ZeroRotator);
			if (!Test.TestNotNull(TEXT("PlayerController"), PC) || !Test.TestNotNull(TEXT("AshfallCharacter"), Character))
			{
				return false;
			}
			PC->SetAsLocalPlayerController();
			if (PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->bUseClientSideCameraUpdates = false;
			}
			PC->Possess(Character);
			PC->SetViewTarget(Character);
			TickFrames(2, 1.f / 60.f);
			return true;
		}

		void TickFrames(int32 Count, float Dt = 1.f / 60.f)
		{
			for (int32 I = 0; I < Count; ++I)
			{
				Wrapper.TickTestWorld(Dt);
			}
		}

		~FPlayerWorldRig()
		{
			if (World)
			{
				Wrapper.EndPlayInTestWorld();
				Wrapper.DestroyTestWorld(false);
			}
		}
	};
}

using namespace AshfallPlayerCameraTestSupport;

ASHFALL_PLAYER_CAMERA_TEST(FAshfallPlayerRotationModesTest, "Ashfall.Player.RotationModesSwitchBetweenOrientToMovementAndControllerDesired")
{
	FScopedReducedMotion ReducedGuard(false);
	FPlayerWorldRig Rig;
	if (!Rig.Init(*this))
	{
		return false;
	}

	AAshfallCharacter* Char = Rig.Character;
	UCharacterMovementComponent* Move = Char->GetCharacterMovement();
	if (!TestNotNull(TEXT("MovementComponent"), Move))
	{
		return false;
	}

	// Default third-person free-movement rotation settings.
	TestTrue(TEXT("free-move uses OrientRotationToMovement"), Move->bOrientRotationToMovement);
	TestFalse(TEXT("free-move disables UseControllerDesiredRotation"), Move->bUseControllerDesiredRotation);
	TestEqual(TEXT("RotationRate yaw is 540 deg/s"), Move->RotationRate.Yaw, 540.0, 1e-3);

	// Free movement toward camera right (ViewYaw -90 -> Unreal yaw 0; MoveInput.X = 1 -> Unreal +Y / yaw +90).
	Char->SetViewAngles(-90.f, 17.f);
	Char->SetMoveInput(FVector2D(1.f, 0.f));
	for (int32 I = 0; I < 30; ++I)
	{
		Char->ApplyMovementInput(1.f / 60.f);
		Rig.TickFrames(1, 1.f / 60.f);
	}
	const float FreeYaw = static_cast<float>(FRotator::NormalizeAxis(Char->GetActorRotation().Yaw));
	TestTrue(*FString::Printf(TEXT("free-move faces movement yaw ~90 (got %.2f)"), FreeYaw), FMath::Abs(FMath::FindDeltaAngleDegrees(FreeYaw, 90.f)) < 5.f);
	Char->SetMoveInput(FVector2D::ZeroVector);

	// Combat armed switches to bUseControllerDesiredRotation and turns to face the aim yaw even when stationary.
	Char->SetCombatAim(false, true, false);
	TestFalse(TEXT("armed disables OrientRotationToMovement"), Move->bOrientRotationToMovement);
	TestTrue(TEXT("armed enables UseControllerDesiredRotation"), Move->bUseControllerDesiredRotation);

	Char->SetViewAngles(0.f, 10.f); // Unity yaw 0 -> Unreal yaw -90
	const float TargetUnrealYaw = FAshfallUnitySpace::YawToUnreal(0.f);
	Rig.TickFrames(35, 1.f / 60.f);
	const float ArmedYaw = static_cast<float>(FRotator::NormalizeAxis(Char->GetActorRotation().Yaw));
	TestTrue(*FString::Printf(TEXT("armed faces controller desired yaw %.2f (got %.2f)"), TargetUnrealYaw, ArmedYaw),
		FMath::Abs(FMath::FindDeltaAngleDegrees(ArmedYaw, TargetUnrealYaw)) < 5.f);

	// Holstering restores bOrientRotationToMovement.
	Char->SetCombatAim(false, false, false);
	TestTrue(TEXT("holstered restores OrientRotationToMovement"), Move->bOrientRotationToMovement);
	TestFalse(TEXT("holstered clears UseControllerDesiredRotation"), Move->bUseControllerDesiredRotation);
	return true;
}

ASHFALL_PLAYER_CAMERA_TEST(FAshfallPlayerSpringArmLagAndFirstPersonTest, "Ashfall.Player.SpringArmLagDisablesInFirstPersonAndReducedMotion")
{
	FScopedReducedMotion ReducedGuard(false);
	FPlayerWorldRig Rig;
	if (!Rig.Init(*this))
	{
		return false;
	}

	AAshfallCharacter* Char = Rig.Character;
	USpringArmComponent* Boom = Char->GetCameraBoom();
	if (!TestNotNull(TEXT("CameraBoom"), Boom))
	{
		return false;
	}

	// Third-person defaults.
	TestTrue(TEXT("TP collision test enabled"), Boom->bDoCollisionTest);
	TestEqual(TEXT("ProbeSize matches SweepRadius"), Boom->ProbeSize, Char->SweepRadius);
	TestEqual(TEXT("ProbeChannel is ECC_Camera"), static_cast<int32>(Boom->ProbeChannel.GetValue()), static_cast<int32>(ECC_Camera));
	TestTrue(TEXT("TP camera lag enabled"), Boom->bEnableCameraLag);
	TestTrue(TEXT("TP camera rotation lag enabled"), Boom->bEnableCameraRotationLag);
	TestFalse(TEXT("TP is not first person"), Char->IsFirstPerson());
	TestFalse(TEXT("TP body is visible"), Char->IsBodyHidden());
	TestTrue(TEXT("TP camera distance near 420"), FMath::IsNearlyEqual(Char->GetCameraDistance(), 420.f, 1.f));

	// First-person boom = 0 MUST disable both lag flags so attached viewmodel/wrist rig never lag.
	Char->SetBoom(0.f);
	Rig.TickFrames(2, 1.f / 60.f);
	TestFalse(TEXT("FP collision test disabled"), Boom->bDoCollisionTest);
	TestFalse(TEXT("FP camera lag disabled"), Boom->bEnableCameraLag);
	TestFalse(TEXT("FP camera rotation lag disabled"), Boom->bEnableCameraRotationLag);
	TestEqual(TEXT("FP camera distance is 0"), Char->GetCameraDistance(), 0.f, 1e-3f);
	TestTrue(TEXT("FP reported true"), Char->IsFirstPerson());
	TestTrue(TEXT("FP hides body"), Char->IsBodyHidden());

	// Restoring third-person re-enables probe & lag and shows body.
	Char->SetBoom(420.f);
	Rig.TickFrames(2, 1.f / 60.f);
	TestTrue(TEXT("TP restored lag"), Boom->bEnableCameraLag && Boom->bEnableCameraRotationLag);
	TestTrue(TEXT("TP restored collision probe"), Boom->bDoCollisionTest);
	TestFalse(TEXT("TP restored visible body"), Char->IsBodyHidden());

	// Camera confinement holds first person and restores boom when released.
	Char->SetCameraConfined(true);
	Rig.TickFrames(2, 1.f / 60.f);
	TestTrue(TEXT("confined enters first person"), Char->IsFirstPerson());
	TestFalse(TEXT("confined disables lag"), Boom->bEnableCameraLag || Boom->bEnableCameraRotationLag);
	Char->SetCameraConfined(false);
	Rig.TickFrames(2, 1.f / 60.f);
	TestFalse(TEXT("unconfined leaves first person"), Char->IsFirstPerson());
	TestTrue(TEXT("unconfined restores boom ~420"), FMath::IsNearlyEqual(Char->GetCameraDistance(), 420.f, 1.f));

	// Reduced Motion disables spring-arm lag even in third person.
	FAshfallSettings::Get().bReducedMotion = true;
	Rig.TickFrames(2, 1.f / 60.f);
	TestFalse(TEXT("ReducedMotion disables camera lag"), Boom->bEnableCameraLag);
	TestFalse(TEXT("ReducedMotion disables rotation lag"), Boom->bEnableCameraRotationLag);
	TestTrue(TEXT("ReducedMotion keeps collision probe"), Boom->bDoCollisionTest);
	return true;
}

ASHFALL_PLAYER_CAMERA_TEST(FAshfallPlayerSpringArmCollisionProbeTest, "Ashfall.Player.SpringArmCollisionProbePullsCameraInAndHidesBody")
{
	FScopedReducedMotion ReducedGuard(false);
	FPlayerWorldRig Rig;
	if (!Rig.Init(*this))
	{
		return false;
	}

	AAshfallCharacter* Char = Rig.Character;
	// ViewYaw -90, Pitch 0 -> Unreal yaw 0 (+X forward), camera sits behind along -X.
	Char->SetViewAngles(-90.f, 0.f);
	Char->SetBoom(420.f);
	Rig.TickFrames(2, 1.f / 60.f);
	TestFalse(TEXT("body visible before wall"), Char->IsBodyHidden());

	// Place a camera-blocking wall 35 cm behind the boom origin (< HideBodyDistance = 65 cm).
	const FVector BoomOrigin = Char->GetCameraBoom()->GetComponentLocation();
	AActor* Wall = Rig.World->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("Wall"), Wall))
	{
		return false;
	}
	UBoxComponent* WallBox = NewObject<UBoxComponent>(Wall, TEXT("WallBox"));
	WallBox->SetBoxExtent(FVector(10.0, 200.0, 200.0));
	WallBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Wall->SetRootComponent(WallBox);
	WallBox->RegisterComponent();
	Wall->SetActorLocation(BoomOrigin + FVector(-45.0, 0.0, 0.0));

	Rig.TickFrames(3, 1.f / 60.f);
	TestTrue(*FString::Printf(TEXT("wall pulls CameraDistance inside HideBodyDistance (%.1f < %.1f)"), Char->GetCameraDistance(), Char->HideBodyDistance),
		Char->GetCameraDistance() < Char->HideBodyDistance);
	TestTrue(TEXT("body hides when wall pushes camera inside HideBodyDistance"), Char->IsBodyHidden());

	// Move wall away beyond boom: camera recovers and body becomes visible again.
	Wall->SetActorLocation(BoomOrigin + FVector(-1200.0, 0.0, 0.0));
	Rig.TickFrames(3, 1.f / 60.f);
	TestTrue(*FString::Printf(TEXT("clear CameraDistance recovers > HideBodyDistance (%.1f)"), Char->GetCameraDistance()),
		Char->GetCameraDistance() > 350.f);
	TestFalse(TEXT("body visible again once wall moves away"), Char->IsBodyHidden());
	return true;
}

ASHFALL_PLAYER_CAMERA_TEST(FAshfallPlayerViewTargetBlendHelpersTest, "Ashfall.Player.ViewTargetBlendHelpersAndReducedMotion")
{
	FScopedReducedMotion ReducedGuard(false);
	FPlayerWorldRig Rig;
	if (!Rig.Init(*this))
	{
		return false;
	}

	AAshfallCharacter* Char = Rig.Character;
	AActor* Target = Rig.World->SpawnActor<AActor>(AActor::StaticClass(), FVector(500.0, 0.0, 200.0), FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("Target"), Target))
	{
		return false;
	}

	Char->SetBoom(0.f);
	Rig.TickFrames(2, 1.f / 60.f);
	TestTrue(TEXT("first person before blend"), Char->IsFirstPerson());
	TestTrue(TEXT("body hidden before blend"), Char->IsBodyHidden());

	Char->BlendViewTo(Target, 0.3f, VTBlend_Cubic);
	TestTrue(TEXT("BlendViewTo starts blending"), Char->IsBlendingViewTarget());
	TestFalse(TEXT("IsFirstPerson false while viewing external target"), Char->IsFirstPerson());

	Rig.TickFrames(2, 1.f / 60.f);
	TestFalse(TEXT("body unhidden when follow camera is not the view"), Char->IsBodyHidden());

	Rig.TickFrames(25, 1.f / 60.f);
	TestFalse(TEXT("blend finished"), Char->IsBlendingViewTarget());
	TestEqual(TEXT("blend alpha 1 after finish"), Char->GetViewTargetBlendAlpha(), 1.f, 1e-3f);

	Char->BlendToFollowCamera(0.3f, VTBlend_Cubic);
	TestTrue(TEXT("BlendToFollowCamera starts blending back"), Char->IsBlendingViewTarget());
	Rig.TickFrames(25, 1.f / 60.f);
	TestFalse(TEXT("follow blend finished"), Char->IsBlendingViewTarget());
	TestTrue(TEXT("back in first person"), Char->IsFirstPerson());
	TestTrue(TEXT("body hidden again in first person"), Char->IsBodyHidden());

	// Reduced motion cuts immediately instead of blending.
	FAshfallSettings::Get().bReducedMotion = true;
	Char->BlendViewTo(Target, 0.3f, VTBlend_Cubic);
	TestFalse(TEXT("ReducedMotion BlendViewTo cuts immediately"), Char->IsBlendingViewTarget());
	Char->BlendToFollowCamera(0.3f, VTBlend_Cubic);
	TestFalse(TEXT("ReducedMotion BlendToFollowCamera cuts immediately"), Char->IsBlendingViewTarget());
	return true;
}

ASHFALL_PLAYER_CAMERA_TEST(FAshfallPlayerConversationCameraFramingTest, "Ashfall.Player.ConversationCameraFramingMathAndReset")
{
	const FVector PlayerHead(0.0, 1.58, 0.0);
	const FVector NpcHead(0.0, 1.60, 2.2);
	FAshfallConversationFraming::FShot Shot;
	const FAshfallConversationFraming::FPose Pose = FAshfallConversationFraming::Solve(PlayerHead, NpcHead, 1.f, Shot, 16.f / 9.f);
	TestTrue(TEXT("shoulder offset positive"), Pose.Shoulder > 0.f && Pose.Shoulder <= Shot.MaxShoulder);
	TestTrue(TEXT("camera behind player head"), Pose.Position.Z < PlayerHead.Z);

	TestTrue(TEXT("TooClose detects close separation"), FAshfallConversationFraming::TooClose(PlayerHead, FVector(0.0, 1.6, 0.5), 1.2f));
	TestFalse(TEXT("TooClose false at 2.2 m"), FAshfallConversationFraming::TooClose(PlayerHead, NpcHead, 1.2f));

	TestEqual(TEXT("StepWeight cut on"), FAshfallConversationFraming::StepWeight(0.f, true, 0.016f, 0.6f, true), 1.f, 1e-4f);
	TestEqual(TEXT("StepWeight cut off"), FAshfallConversationFraming::StepWeight(1.f, false, 0.016f, 0.6f, true), 0.f, 1e-4f);

	UAshfallConversationCamera* Conv = NewObject<UAshfallConversationCamera>();
	TestFalse(TEXT("inactive initially"), Conv->IsActive());
	Conv->ResetFraming();
	TestEqual(TEXT("weight 0 after reset"), Conv->GetWeight(), 0.f);
	TestFalse(TEXT("talk yaw unset after reset"), Conv->GetTalkYaw().IsSet());
	return true;
}

#undef ASHFALL_PLAYER_CAMERA_TEST

#endif
