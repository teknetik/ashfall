// Ports of Unity Tests/Editor/CombatVerbsTests.cs (all) and CombatAudioTests.cs (the rules without AudioClips).
// Not ported from CombatAudioTests: TheActiveWeaponPicksItsOwnSet, PlayerCombatUsesTheBoundWeaponsSetAndLeavesThePistolAlone,
// ClipPickFromArraysAvoidsRepeats, DroidOverridesFallBackToTheSharedClip, NewDroidFieldsDefaultToTheSharedSet (AudioClip arrays,
// WeaponSoundSet and MonoBehaviour defaults: the world audio side) and GeneratedRifleSetHasEnoughVariationForABurst (Unity
// Assets folder listing). DesertRolloffFallsFromOneToSilenceAtMaxDistance is ported on RolloffGain, which gives the curve's keys;
// the AnimationCurve interpolation between them is engine audio.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatRules.h"
#include "Math/RandomStream.h"

#include <limits>

#define ASHFALL_COMBAT_VERBS_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCombatVerbsTests
{
	bool VerbNear(float A, float B, float Tol) { return FMath::Abs(A - B) <= Tol; }
	const float VerbNaN = std::numeric_limits<float>::quiet_NaN();
	const FVector VerbZero = FVector::ZeroVector;
	const FVector VerbForward(0, 0, 1), VerbBack(0, 0, -1), VerbRight(1, 0, 0), VerbLeft(-1, 0, 0);
}

using namespace AshfallCombatVerbsTests;   // helper names are file-unique (unity builds)

// ================================================================== CombatVerbsTests
ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatDodgeDirection, "Ashfall.Combat.CombatVerbs.DodgeDirectionUsesMoveInputOrDashesBackward")
{
	const FVector R = FAshfallCombatVerbs::DodgeDirection(FVector2D(1, 0), VerbForward);
	TestTrue(TEXT("right"), FVector::Dist(R, VerbRight) < 1e-4);
	const FVector B = FAshfallCombatVerbs::DodgeDirection(FVector2D::ZeroVector, VerbForward);
	TestTrue(TEXT("back"), FVector::Dist(B, VerbBack) < 1e-4);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatDodgeState, "Ashfall.Combat.CombatVerbs.DodgeStateTracksActiveInvulnerableAndCooldownWindows")
{
	FAshfallDodgeState Dodge;
	TestTrue(TEXT("start"), Dodge.TryStart(10.f, VerbRight));
	TestTrue(TEXT("active"), Dodge.Active(10.1f));
	TestTrue(TEXT("invulnerable"), Dodge.Invulnerable(10.1f));
	TestFalse(TEXT("i-frames end slightly before the dash finishes"), Dodge.Invulnerable(10.2f));
	TestFalse(TEXT("dash over"), Dodge.Active(10.25f));
	TestFalse(TEXT("blocked during cooldown"), Dodge.TryStart(10.5f, VerbLeft));
	TestTrue(TEXT("cooldown remaining"), Dodge.CooldownRemaining(10.5f) > 0.f);
	TestTrue(TEXT("ready once cooldown expires"), Dodge.TryStart(11.5f, VerbLeft));
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatShoveCone, "Ashfall.Combat.CombatVerbs.ShoveConeAcceptsCloseFrontTargetsAndRejectsBehindOrFar")
{
	TestTrue(TEXT("ahead"), FAshfallCombatVerbs::InShoveCone(VerbZero, VerbForward, FVector(0, 0, 2.f)));
	TestTrue(TEXT("ahead and aside"), FAshfallCombatVerbs::InShoveCone(VerbZero, VerbForward, FVector(1.2f, 0, 1.5f)));
	TestFalse(TEXT("beyond range"), FAshfallCombatVerbs::InShoveCone(VerbZero, VerbForward, FVector(0, 0, 4.f)));
	TestFalse(TEXT("behind player"), FAshfallCombatVerbs::InShoveCone(VerbZero, VerbForward, FVector(0, 0, -1.5f)));
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatEmpStrip, "Ashfall.Combat.CombatVerbs.EmpArmourStripReducesDroidMitigation")
{
	const float Stripped = FAshfallCombatVerbs::StrippedArmour(20.f, FAshfallCombatVerbs::EmpArmourStripFraction);
	TestTrue(TEXT("10"), VerbNear(Stripped, 10.f, 1e-4f));
	const float NormalHit = FAshfallDroidRules::MitigatedDamage(34.f, 20.f, 0.f, .25f);
	const float EmpHit = FAshfallDroidRules::MitigatedDamage(34.f, Stripped, 0.f, .25f);
	TestTrue(TEXT("emp hit greater"), EmpHit > NormalHit);
	TestTrue(TEXT("in radius"), FAshfallCombatVerbs::InEmpRadius(VerbZero, FVector(5.f, 0, 5.f)));
	TestFalse(TEXT("out of radius"), FAshfallCombatVerbs::InEmpRadius(VerbZero, FVector(6.f, 0, 6.f)));
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatEyeOvercharge, "Ashfall.Combat.CombatVerbs.EyeImplantExtendsOverchargeAndWeakPointForgiveness")
{
	TestTrue(TEXT("no eye"), FAshfallCombatVerbs::OverchargeSeconds(false) == FAshfallCombatVerbs::OverchargeDuration);
	TestTrue(TEXT("eye"), FAshfallCombatVerbs::OverchargeSeconds(true) == FAshfallCombatVerbs::OverchargeDuration + FAshfallCombatVerbs::OverchargeEyeBonusSeconds);
	TestTrue(TEXT("not active"), FAshfallCombatVerbs::WeakPointRadiusScale(false, true) == 1.f);
	TestTrue(TEXT("no implant"), FAshfallCombatVerbs::WeakPointRadiusScale(true, false) == 1.f);
	TestTrue(TEXT("both"), FAshfallCombatVerbs::WeakPointRadiusScale(true, true) == FAshfallCombatVerbs::EyeOverchargeWeakPointScale);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatImpulseForVerb, "Ashfall.Combat.CombatVerbs.ImpulseForVerbSelectsClampedTraumaAndGuardsNaN")
{
	TestTrue(TEXT("dodge"), VerbNear(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Dodge, .14f, .28f, .42f, .22f), .14f, 1e-5f));
	TestTrue(TEXT("shove"), VerbNear(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Shove, .14f, .28f, .42f, .22f), .28f, 1e-5f));
	TestTrue(TEXT("emp"), VerbNear(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Emp, .14f, .28f, .42f, .22f), .42f, 1e-5f));
	TestTrue(TEXT("overcharge"), VerbNear(FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Overcharge, .14f, .28f, .42f, .22f), .22f, 1e-5f));
	TestTrue(TEXT("clamped"), FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Emp, 0, 0, 2.5f, 0) == 1.f);
	TestTrue(TEXT("VerbNaN verb"), FAshfallImpulseState::ForVerb(EAshfallCombatVerbKind::Dodge, VerbNaN, 0, 0, 0) == 0.f);
	TestTrue(TEXT("VerbNaN damage"), FAshfallImpulseState::ForDamage(VerbNaN, 100, .2f, 1.f) == 0.f);
	TestTrue(TEXT("VerbNaN vitality"), FAshfallVitalityWarning::Intensity(VerbNaN, .35f) == 0.f);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatViewModelMotion, "Ashfall.Combat.CombatVerbs.ViewModelMotionRespondsToStrafeAndVerbsAndRespectsReducedMotion")
{
	const float HipRoll = FAshfallViewModelMotion::StrafeRoll(6.f, 6.f, 1.6f, 0.f, false);
	const float AdsRoll = FAshfallViewModelMotion::StrafeRoll(6.f, 6.f, 1.6f, 1.f, false);
	TestTrue(TEXT("hip roll"), VerbNear(HipRoll, -1.6f, 1e-4f));
	TestTrue(TEXT("ads smaller"), FMath::Abs(AdsRoll) < FMath::Abs(HipRoll));
	TestTrue(TEXT("Reduced Motion removes strafe roll"), FAshfallViewModelMotion::StrafeRoll(6.f, 6.f, 1.6f, 0.f, true) == 0.f);

	FVector ShoveOff, ShoveRot;
	FAshfallViewModelMotion::VerbPose(0.f, 1.f, 0.f, 0.f, false, 1.f, 0.f, false, ShoveOff, ShoveRot);
	TestTrue(TEXT("shove thrusts weapon forward"), ShoveOff.Z > .05);
	TestTrue(TEXT("shove roll"), FMath::Abs(ShoveRot.Z) > 1.0);

	FVector DodgeOff, DodgeRot;
	FAshfallViewModelMotion::VerbPose(1.f, 0.f, 0.f, 0.f, false, 1.f, 0.f, false, DodgeOff, DodgeRot);
	TestTrue(TEXT("dodge tucks weapon slightly down"), DodgeOff.Y < 0.0);
	TestTrue(TEXT("dodge roll"), DodgeRot.Z < 0.0);

	FVector RmOff, RmRot;
	FAshfallViewModelMotion::VerbPose(1.f, 1.f, 1.f, 1.f, true, 1.25f, 0.f, true, RmOff, RmRot);
	TestTrue(TEXT("Reduced Motion removes verb rotation"), RmRot == FVector::ZeroVector);
	TestTrue(TEXT("rm x"), RmOff.X == 0.0);
	TestTrue(TEXT("rm z"), RmOff.Z == 0.0);
	TestTrue(TEXT("static overcharge readiness lift only"), RmOff.Y > 0.0);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatVerbCues, "Ashfall.Combat.CombatVerbs.CombatAudioSynthesizesBoundedClickFreeVerbCues")
{
	const TPair<EAshfallCombatVerbKind, const TCHAR*> Kinds[] = { { EAshfallCombatVerbKind::Dodge, TEXT("Dodge") }, { EAshfallCombatVerbKind::Shove, TEXT("Shove") },
		{ EAshfallCombatVerbKind::Emp, TEXT("Emp") }, { EAshfallCombatVerbKind::Overcharge, TEXT("Overcharge") } };
	for (const TPair<EAshfallCombatVerbKind, const TCHAR*>& Kind : Kinds)
	{
		const TArray<float> Samples = FAshfallCombatAudio::GenerateVerbSamples(Kind.Key, 22050);
		TestTrue(Kind.Value, Samples.Num() > 1000);
		float Peak = 0;
		bool bFinite = true;
		for (float S : Samples)
		{
			bFinite &= FMath::IsFinite(S);
			Peak = FMath::Max(Peak, FMath::Abs(S));
		}
		TestTrue(FString(Kind.Value) + TEXT(": finite"), bFinite);
		TestTrue(FString(Kind.Value) + TEXT(": peak"), Peak > .05f && Peak <= .85f + 1e-4f);
		TestTrue(FString(Kind.Value) + TEXT(": fade-in avoids start click"), FMath::Abs(Samples[0]) < .01f);
		TestTrue(FString(Kind.Value) + TEXT(": fade-out avoids end click"), FMath::Abs(Samples.Last()) < .01f);
	}
	const int32 I = FAshfallCombatAudio::PickIndex(3, 0, VerbNaN, VerbNaN);
	TestTrue(TEXT("VerbNaN pick in range"), I >= 0 && I <= 2);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatBoltRules, "Ashfall.Combat.CombatVerbs.DroidBoltBlocksStaleOwnersAndClampsSplashDamage")
{
	TestTrue(TEXT("unowned bolts allowed"), FAshfallDroidBoltRules::CanOwnerFire(false, false, false, EAshfallDroidState::Dead));
	TestTrue(TEXT("firing"), FAshfallDroidBoltRules::CanOwnerFire(true, true, true, EAshfallDroidState::Firing));
	TestFalse(TEXT("dead health blocked"), FAshfallDroidBoltRules::CanOwnerFire(true, true, false, EAshfallDroidState::Firing));
	TestFalse(TEXT("dead state blocked"), FAshfallDroidBoltRules::CanOwnerFire(true, true, true, EAshfallDroidState::Dead));
	TestFalse(TEXT("staggered / EMP-stunned blocked"), FAshfallDroidBoltRules::CanOwnerFire(true, true, true, EAshfallDroidState::Stagger));
	TestFalse(TEXT("inactive / parked blocked"), FAshfallDroidBoltRules::CanOwnerFire(true, false, true, EAshfallDroidState::Firing));
	TestTrue(TEXT("splash 0"), VerbNear(FAshfallDroidBoltRules::SplashDamageAt(0.f, 2.2f, 9.f), 9.f, 1e-4f));
	TestTrue(TEXT("splash 1.1"), VerbNear(FAshfallDroidBoltRules::SplashDamageAt(1.1f, 2.2f, 9.f), 6.3f, 1e-4f));
	TestTrue(TEXT("splash edge"), FAshfallDroidBoltRules::SplashDamageAt(2.2f, 2.2f, 9.f) == 0.f);
	TestTrue(TEXT("splash negative"), FAshfallDroidBoltRules::SplashDamageAt(-1.f, 2.2f, 9.f) == 0.f);
	TestTrue(TEXT("splash VerbNaN"), FAshfallDroidBoltRules::SplashDamageAt(VerbNaN, 2.2f, 9.f) == 0.f);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatPackDelay, "Ashfall.Combat.CombatVerbs.DroidEncounterPackDelayScalesWithDistanceSightlineAndUnparkClampsHysteresis")
{
	const FVector2D Range(.35f, 1.1f);
	const float NearClear = FAshfallEncounterRules::PackCallDelay(2.f, 16.f, Range, .5f, true);
	const float FarClear = FAshfallEncounterRules::PackCallDelay(15.f, 16.f, Range, .5f, true);
	const float FarBlocked = FAshfallEncounterRules::PackCallDelay(15.f, 16.f, Range, .5f, false);
	TestTrue(TEXT("near between"), NearClear >= (float)Range.X && NearClear < FarClear);
	TestTrue(TEXT("occluded packmates lag slightly"), FarBlocked > FarClear);
	TestTrue(TEXT("unpark 25"), FAshfallEncounterRules::UnparkDistance(40.f, 15.f) == 25.f);
	TestTrue(TEXT("hysteresis never underflows negative"), FAshfallEncounterRules::UnparkDistance(10.f, 15.f) == 0.f);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatBallisticsEdges, "Ashfall.Combat.CombatVerbs.WeaponBallisticsHandlesWideConesNegativeDamageAndNaN")
{
	TestTrue(TEXT("cones >= 90 deg must not wrap tan negative"), FAshfallWeaponBallistics::HitChance(100.f, 20.f, .35f) < .05f);
	TestTrue(TEXT("radius 0"), FAshfallWeaponBallistics::HitChance(5.f, 20.f, 0.f) == 0.f);
	TestTrue(TEXT("negative damage"), FAshfallWeaponBallistics::ArmourReduced(-10.f, 5.f, 0.f) == 0.f);
	TestTrue(TEXT("VerbNaN damage"), FAshfallWeaponBallistics::ArmourReduced(VerbNaN, 5.f, 0.f) == 0.f);
	TestTrue(TEXT("VerbNaN distance"), FAshfallWeaponBallistics::Falloff(VerbNaN, 30.f) == 0.f);
	TestEqualSensitive(TEXT("heavyWeapons"), FAshfallWeaponBallistics::SkillFor(TEXT("weapon_heavyWeapons_cannon")), FString(TEXT("heavyWeapons")));
	TestEqualSensitive(TEXT("energyWeapons"), FAshfallWeaponBallistics::SkillFor(TEXT("weapon_energyWeapons_lance")), FString(TEXT("energyWeapons")));
	return true;
}

// ================================================================== CombatAudioTests
ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatPickNoRepeat, "Ashfall.Combat.CombatAudio.PickingNeverRepeatsTheLastVariant")
{
	for (int32 Count = 2; Count <= 8; ++Count)
	{
		int32 Last = -1;
		TArray<int32> Seen;
		Seen.SetNumZeroed(Count);
		FRandomStream Rng(Count);   // C# System.Random(count): any uniform source serves the property
		bool bInRange = true, bNoRepeat = true;
		for (int32 N = 0; N < 2000; ++N)
		{
			const int32 I = FAshfallCombatAudio::PickIndex(Count, Last, Rng.GetFraction(), Rng.GetFraction());
			bInRange &= I >= 0 && I <= Count - 1;
			bNoRepeat &= I != Last;
			if (I >= 0 && I < Count) Seen[I]++;
			Last = I;
		}
		TestTrue(FString::Printf(TEXT("in range with %d"), Count), bInRange);
		TestTrue(FString::Printf(TEXT("repeat with %d variants"), Count), bNoRepeat);
		bool bAll = true;
		for (int32 S : Seen) bAll &= S > 2000 / Count / 2;
		TestTrue(FString::Printf(TEXT("every variant comes up with %d"), Count), bAll);
	}
	TestEqual(TEXT("a single clip may repeat"), FAshfallCombatAudio::PickIndex(1, 0, .3f, .9f), 0);
	TestEqual(TEXT("none"), FAshfallCombatAudio::PickIndex(0, -1, .3f, .9f), -1);
	const int32 Edge = FAshfallCombatAudio::PickIndex(3, 2, 1.f, 1.f);
	TestTrue(TEXT("edge randoms stay in range and avoid the last"), Edge >= 0 && Edge <= 1);
	TestEqual(TEXT("0,0"), FAshfallCombatAudio::PickIndex(3, 0, 0.f, 0.f), 1);
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatVoiceBudget, "Ashfall.Combat.CombatAudio.VoiceBudgetKeepsEssentialCuesAndDropsTheRest")
{
	FAshfallVoiceLimiter V(3, .07f);
	TestTrue(TEXT("first"), V.TryAcquire(0, 1, 1, false));
	TestFalse(TEXT("same clip on the same frame"), V.TryAcquire(0, 1, 1, false));
	TestFalse(TEXT("same clip on the same frame, even essential"), V.TryAcquire(0, 1, 1, true));
	TestTrue(TEXT("same clip after the window"), V.TryAcquire(.1f, 1, 1, false));
	TestTrue(TEXT("other clip"), V.TryAcquire(.1f, 2, 1, false));
	TestEqual(TEXT("playing 3"), V.Playing(.1f), 3);
	TestFalse(TEXT("budget full: a footstep or clang drops"), V.TryAcquire(.2f, 3, 1, false));
	TestTrue(TEXT("an alert, tell, attack or death always plays"), V.TryAcquire(.2f, 4, 1, true));
	TestEqual(TEXT("playing 4"), V.Playing(.2f), 4);
	TestTrue(TEXT("the first three sounds have ended"), V.TryAcquire(1.15f, 5, .5f, false));
	TestEqual(TEXT("all expired"), V.Playing(5), 0);
	V.TryAcquire(5, 6, 10, false);
	TestEqual(TEXT("time going backwards (a new play session) clears stale entries"), V.Playing(1), 0);
	FAshfallVoiceLimiter::Droids().Clear();
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatRolloff, "Ashfall.Combat.CombatAudio.DesertRolloffFallsFromOneToSilenceAtMaxDistance_Gain")
{
	const TPair<float, float> Cases[] = { { 3.f, 70.f }, { 3.f, 90.f }, { 12.f, 120.f }, { 1.5f, 50.f } };
	for (const TPair<float, float>& Case : Cases)
	{
		const float Min = Case.Key, Max = Case.Value, NearX = Min / Max;
		const FString What = FString::Printf(TEXT("%.1f..%.0f"), Min, Max);
		// the curve's keys: (0, 1), then RolloffGain at x in near..1
		TestTrue(What + TEXT(": 1 at the source"), VerbNear(FAshfallCombatAudio::RolloffGain(0, NearX), 1, 1e-4f));
		TestTrue(What + TEXT(": full level inside Min Distance"), VerbNear(FAshfallCombatAudio::RolloffGain(NearX * .5f, NearX), 1, .02f));
		TestTrue(What + TEXT(": silent at Max Distance"), VerbNear(FAshfallCombatAudio::RolloffGain(1, NearX), 0, 1e-4f));
		float Prev = 2;
		bool bMonotonic = true;
		for (int32 I = 0; I <= 200; ++I)
		{
			const float G = FAshfallCombatAudio::RolloffGain(I / 200.f, NearX);
			bMonotonic &= G <= Prev + 1e-5f;
			Prev = G;
		}
		TestTrue(What + TEXT(": never rises"), bMonotonic);
		// inverse distance in the useful range: twice Min Distance is about -6 dB
		TestTrue(What + TEXT(": -6 dB at twice Min Distance"), VerbNear(FAshfallCombatAudio::RolloffGain(2 * Min / Max, NearX), .5f, .03f));
	}
	return true;
}

ASHFALL_COMBAT_VERBS_TEST(FAshfallCombatTest_CombatRollMix, "Ashfall.Combat.CombatAudio.RollMixFollowsGroundSpeed")
{
	const FVector2D Pitch(.75f, 1.2f);
	const FVector2D Idle = FAshfallCombatAudio::RollMix(0, 5, .25f, Pitch);
	const FVector2D Half = FAshfallCombatAudio::RollMix(2.5f, 5, .25f, Pitch);
	const FVector2D Full = FAshfallCombatAudio::RollMix(9, 5, .25f, Pitch);
	TestTrue(TEXT("idle volume"), VerbNear((float)Idle.X, .25f, 1e-4f));
	TestTrue(TEXT("idle pitch"), VerbNear((float)Idle.Y, .75f, 1e-4f));
	TestTrue(TEXT("half volume"), Half.X > Idle.X && Half.X < 1);
	TestTrue(TEXT("half pitch"), VerbNear((float)Half.Y, .975f, 1e-3f));
	TestTrue(TEXT("full volume"), VerbNear((float)Full.X, 1, 1e-4f));
	TestTrue(TEXT("full pitch"), VerbNear((float)Full.Y, 1.2f, 1e-4f));
	return true;
}

#undef ASHFALL_COMBAT_VERBS_TEST

#endif
