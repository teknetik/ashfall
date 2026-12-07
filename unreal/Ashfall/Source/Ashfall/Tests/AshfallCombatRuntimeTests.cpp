// Engine-free tests for the combat world actors' own rules (Combat/AshfallCombatRuntimeRules.h) and the combat data loader
// (Combat/AshfallCombatData.h). The droid, bolt, encounter and player actors themselves run in the game (Tools/qa/check_combat.py).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatData.h"
#include "Combat/AshfallCombatRuntimeRules.h"
#include "Combat/AshfallCombatRules.h"
#include "Combat/AshfallFirstPersonViewModel.h"
#include "Combat/AshfallPlayerCombat.h"
#include "Core/AshfallUnitySpace.h"

#define ASHFALL_COMBAT_RUNTIME_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCombatRuntimeTests
{
	bool RtNear(double A, double B, double Tol = 1e-4) { return FMath::Abs(A - B) <= Tol; }
}
using namespace AshfallCombatRuntimeTests;

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_PrimerNamesRoundTrip, "Ashfall.Combat.Runtime.PrimerStepNamesRoundTripAndPistolFromDraw")
{
	for (int32 I = 0; I < 7; ++I)
	{
		const EAshfallBermsStep S = EAshfallBermsStep(I);
		TestEqual(TEXT("round trip"), int32(FAshfallPrimerRules::Parse(FAshfallPrimerRules::Name(S))), I);
	}
	TestEqual(TEXT("unknown = Approach"), int32(FAshfallPrimerRules::Parse(TEXT("nonsense"))), int32(EAshfallBermsStep::Approach));
	TestFalse(TEXT("no pistol at TakePistol"), FAshfallPrimerRules::CarriesPistol(EAshfallBermsStep::TakePistol));
	TestTrue(TEXT("pistol from Draw"), FAshfallPrimerRules::CarriesPistol(EAshfallBermsStep::Draw));
	TestTrue(TEXT("pistol when complete"), FAshfallPrimerRules::CarriesPistol(EAshfallBermsStep::Complete));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_PrimerObjective, "Ashfall.Combat.Runtime.PrimerObjectiveTextMatchesBermsTutorial")
{
	TestEqualSensitive(TEXT("targets"), FAshfallPrimerRules::Objective(EAshfallBermsStep::Targets, 2, 3, 0),
		FString(TEXT("Fire with left mouse (hold right mouse to aim) · plates 2/3")));
	TestEqualSensitive(TEXT("depot"), FAshfallPrimerRules::Objective(EAshfallBermsStep::Depot, 0, 3, 4), FString(TEXT("Clear the machine depot · 4 droids left")));
	TestEqualSensitive(TEXT("draw"), FAshfallPrimerRules::Objective(EAshfallBermsStep::Draw, 0, 3, 0), FString(TEXT("Press 2 to draw the scrap pistol.")));
	TestEqualSensitive(TEXT("label"), FAshfallPrimerRules::GuidanceLabel(EAshfallBermsStep::FirstContact), FString(TEXT("SCRAP DRONE")));
	TestEqualSensitive(TEXT("label default"), FAshfallPrimerRules::GuidanceLabel(EAshfallBermsStep::Complete), FString(TEXT("WARDEN OSSA")));
	TestTrue(TEXT("west of the line shows"), FAshfallPrimerRules::ShowObjective(EAshfallBermsStep::Approach, -31.f, -30.f));
	TestFalse(TEXT("east hides at Approach"), FAshfallPrimerRules::ShowObjective(EAshfallBermsStep::Approach, 10.f, -30.f));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_KnockDown, "Ashfall.Combat.Runtime.KnockDownPicksNearestFoundStationOnlyWhenNearerThanThePost")
{
	const FVector Post(-68.6, -1.6, -1.2);
	TArray<FAshfallRespawnCandidate> S;
	S.Add({ FVector(-266, 0, 52), false });
	TestEqual(TEXT("unfound station ignored"), FAshfallKnockDown::NearestFound(FVector(-260, 0, 50), Post, S), int32(INDEX_NONE));
	S[0].bFound = true;
	TestEqual(TEXT("found and nearer"), FAshfallKnockDown::NearestFound(FVector(-260, 0, 50), Post, S), 0);
	TestEqual(TEXT("post nearer"), FAshfallKnockDown::NearestFound(FVector(-80, 0, 0), Post, S), int32(INDEX_NONE));
	TestEqualSensitive(TEXT("post notice"), FAshfallKnockDown::Notice(FString(), false), FString(TEXT("You go down in the dust. A Warden patrol drags you back to the post.")));
	TestTrue(TEXT("station notice lower-cases"), FAshfallKnockDown::Notice(TEXT("Warden Waystation"), true).Contains(TEXT("back to the warden waystation. Your dropped gear")));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Flank, "Ashfall.Combat.Runtime.FlankTargetOffsetsToTheSideOnlyWhileFar")
{
	const FVector Droid(0, 0, 0);
	TestTrue(TEXT("near: straight in"), FAshfallDroidSteering::FlankTarget(Droid, FVector(0, 0, 3), .35f, 1.f).Equals(FVector(0, 0, 3)));
	const FVector T = FAshfallDroidSteering::FlankTarget(Droid, FVector(0, 0, 10), .35f, 1.f);
	// Unity Vector3.Cross(up, +Z) = +X; offset min(4, 10 x 0.35) = 3.5
	TestTrue(TEXT("far: side offset"), T.Equals(FVector(3.5, 0, 10), 1e-4));
	TestTrue(TEXT("other side"), FAshfallDroidSteering::FlankTarget(Droid, FVector(0, 0, 20), .35f, -1.f).Equals(FVector(-4, 0, 20), 1e-4));
	TestTrue(TEXT("flank 0"), FAshfallDroidSteering::FlankTarget(Droid, FVector(0, 0, 20), 0.f, 1.f).Equals(FVector(0, 0, 20)));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Separation, "Ashfall.Combat.Runtime.SeparationPushesApartWithinTheLargerSeparation")
{
	TArray<TPair<FVector, float>> Others;
	Others.Emplace(FVector(1, 0, 0), 2.4f);
	const FVector P = FAshfallDroidSteering::SeparationPush(FVector::ZeroVector, 1.6f, Others, 1.f);
	TestTrue(TEXT("pushed away by 2.4 - 1"), P.Equals(FVector(-1.4, 0, 0), 1e-4));
	Others.Reset();
	Others.Emplace(FVector(5, 0, 0), 1.6f);
	TestTrue(TEXT("far: none"), FAshfallDroidSteering::SeparationPush(FVector::ZeroVector, 1.6f, Others, 1.f).IsZero());
	Others.Reset();
	Others.Emplace(FVector::ZeroVector, 1.6f);
	TestTrue(TEXT("stacked: flank side"), FAshfallDroidSteering::SeparationPush(FVector::ZeroVector, 1.6f, Others, -1.f).Equals(FVector(-1.6, 0, 0), 1e-4));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Strike, "Ashfall.Combat.Runtime.StrikeLandsWithinReachAndFacing")
{
	const FVector Fwd(0, 0, 1);
	TestTrue(TEXT("in front, in reach"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Fwd, FVector(0, 0, 2.3), 1.8f));
	TestFalse(TEXT("too far"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Fwd, FVector(0, 0, 2.5), 1.8f));
	TestFalse(TEXT("behind"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Fwd, FVector(0, 0, -1), 1.8f));
	TestTrue(TEXT("height ignored"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Fwd, FVector(.5, 3, 1), 1.8f));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_RangedGoal, "Ashfall.Combat.Runtime.RangedManoeuvreClosesBacksOffOrStrafes")
{
	float Speed = 0; bool bFace = false;
	const FVector Player(0, 0, 20);
	FVector G = FAshfallDroidSteering::RangedGoal(FVector::ZeroVector, Player, false, 1.f, 1.f, 7.f, 17.f, 3.f, 2.f, false, true, Speed, bFace);
	TestTrue(TEXT("blind: chase speed"), RtNear(Speed, 3.0));
	TestFalse(TEXT("blind walker does not face"), bFace);
	TestTrue(TEXT("blind: towards the player side"), RtNear(G.Z, 20.0) && RtNear(G.X, 6.0));
	G = FAshfallDroidSteering::RangedGoal(FVector(0, 0, 15), Player, true, 1.f, 1.f, 7.f, 17.f, 3.f, 2.f, false, true, Speed, bFace);
	TestTrue(TEXT("crowded: backs off"), RtNear(Speed, 3.0) && G.Z < 15.0);
	G = FAshfallDroidSteering::RangedGoal(FVector::ZeroVector, Player, true, 1.f, 1.f, 7.f, 17.f, 3.f, 2.f, false, true, Speed, bFace);
	TestTrue(TEXT("band: strafe speed and faces"), RtNear(Speed, 2.0) && bFace);
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Recoil, "Ashfall.Combat.Runtime.RecoilKickAppliesOnceThenRecoversItsFraction")
{
	FAshfallRecoilKick K;
	K.Add(2.f, .5f, .5f, .2f);
	const FVector2D First = K.Step(0.f);
	TestTrue(TEXT("kick applied at once"), RtNear(First.Y, 2.0) && RtNear(First.X, .5));
	FVector2D Total = First;
	for (int32 I = 0; I < 200; ++I) Total += K.Step(.016f);
	TestTrue(TEXT("half recovered"), RtNear(Total.Y, 1.0, 1e-3) && RtNear(Total.X, .25, 1e-3));
	K.Clear();
	TestTrue(TEXT("cleared"), K.Pending().IsZero());
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Yaw, "Ashfall.Combat.Runtime.UnityYawAndActorRotationAgree")
{
	for (float Yaw : { 0.f, 45.f, 90.f, -120.f, 179.f })
	{
		const FQuat Q(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw));
		TestTrue(TEXT("yaw of quaternion"), RtNear(FMath::FindDeltaAngleDegrees(FAshfallCombatData::UnityYawOf(Q), Yaw), 0.0, 1e-3));
		const FRotator R = FAshfallCombatData::ActorRotationForUnityYaw(Yaw);
		TestTrue(TEXT("actor round trip"), RtNear(FMath::FindDeltaAngleDegrees(FAshfallCombatData::UnityYawOfActor(R), Yaw), 0.0, 1e-3));
		// the actor's +X is the Unity forward
		const FVector F = FAshfallUnitySpace::DirectionToUnity(R.Vector());
		TestTrue(TEXT("forward"), F.Equals(FAshfallCombatData::UnityForward(Yaw), 1e-4));
	}
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_Data, "Ashfall.Combat.Runtime.CombatDataLoadsEveryDroidAndPlacement")
{
	FAshfallCombatData::Reload();
	const FAshfallCombatData& D = FAshfallCombatData::Get();
	TestTrue(TEXT("no load error: ") + D.Error, D.Error.IsEmpty());
	TestEqual(TEXT("encounters"), D.WorldArray(TEXT("encounters")).Num(), 26);
	TestEqual(TEXT("salvage nodes"), D.WorldArray(TEXT("salvageNodes")).Num(), 42);
	TestEqual(TEXT("range targets"), D.WorldArray(TEXT("rangeTargets")).Num(), 3);
	TestEqual(TEXT("waystations"), D.WorldArray(TEXT("waystations")).Num(), 1);
	// every droid an encounter spawns has a record, visuals and a profile
	for (const TSharedPtr<FJsonValue>& V : D.WorldArray(TEXT("encounters")))
	{
		const TArray<TSharedPtr<FJsonValue>>* Spawns = nullptr;
		if (!V->AsObject()->TryGetArrayField(TEXT("spawns"), Spawns)) continue;
		for (const TSharedPtr<FJsonValue>& S : *Spawns)
		{
			const FString Id = FAshfallCombatData::Str(S->AsObject(), TEXT("droid"));
			TestTrue(TEXT("record ") + Id, D.DroidRecord(Id).IsValid());
			TestTrue(TEXT("visual ") + Id, D.Visual(Id).IsValid());
		}
	}
	const FAshfallDroidProfile Foreman = FAshfallDroidProfile::FromRecord(D.DroidRecord(TEXT("FeralDepotForeman")));
	TestEqual(TEXT("foreman level"), Foreman.Level, 3);
	TestTrue(TEXT("gunner bolt prefab"), FAshfallCombatData::Str(FAshfallCombatData::Obj(FAshfallCombatData::Obj(D.DroidRecord(TEXT("FeralGunnerDroid")), TEXT("feralDroid")), TEXT("boltPrefab")), TEXT("asset")).Contains(TEXT("DroidBolt_Gunner")));
	TestTrue(TEXT("bolt record"), D.BoltRecord(TEXT("DroidBolt_Lancer")).IsValid());
	TestTrue(TEXT("weapons"), FAshfallCombatData::Obj(D.Weapons, TEXT("weapons")).IsValid());
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_FirstPersonViewModel, "Ashfall.Combat.Runtime.FirstPersonViewModelPoseAndDefaults")
{
	UAshfallFirstPersonViewModel* Vm = NewObject<UAshfallFirstPersonViewModel>();
	TestFalse(TEXT("hidden by default"), Vm->IsVisible());
	TestFalse(TEXT("hands disabled in FPS"), Vm->AreHandsVisible());
	TestEqual(TEXT("draw blend 0"), Vm->GetDrawBlend(), 0.f);
	TestEqual(TEXT("aim blend 0"), Vm->GetAimBlend(), 0.f);
	const FTransform Hip = UAshfallFirstPersonViewModel::CameraRelativeTransform(FVector(0.14, -0.15, 0.38), FVector(-1.5, -3.5, -4.0), 0.65f);
	TestTrue(TEXT("forward X past near clip"), RtNear(Hip.GetLocation().X, 24.7));
	TestTrue(TEXT("right Y positive"), RtNear(Hip.GetLocation().Y, 9.1));
	TestTrue(TEXT("down Z negative"), RtNear(Hip.GetLocation().Z, -9.75));
	FVector Dummy = FVector::ZeroVector;
	TestFalse(TEXT("muzzle false while hidden"), Vm->GetMuzzleWorld(Dummy));
	FVector VerbOff = FVector::ZeroVector, VerbRot = FVector::ZeroVector;
	FAshfallViewModelMotion::VerbPose(0.f, 1.f, 0.f, 0.f, false, 0.f, 0.f, false, VerbOff, VerbRot);
	TestTrue(TEXT("shove verb produces kick"), !VerbOff.IsZero() && !VerbRot.IsZero());
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_ShotScatter, "Ashfall.Combat.Runtime.ShotScatterIsCenterWeightedAndAdsTighterThanHip")
{
	const float AdsCone = UAshfallPlayerCombat::ComputeRuntimeShotCone(2.0f, true);
	const float HipCone = UAshfallPlayerCombat::ComputeRuntimeShotCone(4.0f, false);
	TestTrue(TEXT("ADS cone matches 1.10 deg"), RtNear(AdsCone, 1.10f));
	TestTrue(TEXT("Hip cone matches 2.88 deg"), RtNear(HipCone, 2.88f));
	TestTrue(TEXT("ADS cone tighter than hip cone"), AdsCone < HipCone);
	const FVector2D Median = UAshfallPlayerCombat::ComputeShotScatter(2.0f, 0.f, 0.5f);
	TestTrue(TEXT("center-weighted scatter keeps median inside half-cone"), Median.X > 0.f && Median.X < 1.0f && RtNear(Median.Y, 0.f));
	return true;
}

ASHFALL_COMBAT_RUNTIME_TEST(FAshfallCombatRuntime_WalkerWindupStep, "Ashfall.Combat.Runtime.WalkerWindupStepConnectsAgainstBackpedalAndRespectsStandoff")
{
	const float ChaseSpeed = 4.8f;
	const float AttackRange = 2.1f;
	const float WindupSeconds = 0.48f;
	const float Dt = 0.02f;
	const FVector Forward(0, 0, 1);

	auto SimulateWindup = [&](float PlayerBackpedalSpeed, float SpeedScale) -> FVector
	{
		FVector DroidPos = FVector::ZeroVector;
		FVector PlayerPos(0, 0, AttackRange);
		for (float T = 0.f; T < WindupSeconds - 1e-4f; T += Dt)
		{
			PlayerPos.Z += PlayerBackpedalSpeed * Dt;
			DroidPos += FAshfallDroidSteering::WalkerWindupStep(DroidPos, PlayerPos, ChaseSpeed * SpeedScale, Dt);
		}
		return PlayerPos - DroidPos;
	};

	const FVector AimDelta = SimulateWindup(2.11f, 1.f);
	TestTrue(TEXT("aiming backpedal stays within strike reach"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Forward, AimDelta, AttackRange));

	const FVector WalkDelta = SimulateWindup(3.4f, 1.f);
	TestTrue(TEXT("walking backpedal stays within strike reach"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Forward, WalkDelta, AttackRange));

	const FVector SprintDelta = SimulateWindup(6.0f, 1.f);
	TestFalse(TEXT("sprinting escapes windup swing"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Forward, SprintDelta, AttackRange));

	const FVector SnaredWalkDelta = SimulateWindup(3.4f, FAshfallCombatVerbs::SnareSpeedScale);
	TestFalse(TEXT("nano snare keeps worker out of reach on walking backpedal"), FAshfallDroidSteering::StrikeReaches(FVector::ZeroVector, Forward, SnaredWalkDelta, AttackRange));

	const FVector AtStandoff = FAshfallDroidSteering::WalkerWindupStep(FVector::ZeroVector, FVector(0, 0, 0.90f), ChaseSpeed, Dt);
	TestTrue(TEXT("no step once inside 0.95 m standoff"), AtStandoff.IsZero());
	return true;
}

#endif
