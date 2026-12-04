// Ports of Unity Tests/Editor/HealthTests.cs and CombatFeelTests.cs against Combat/AshfallCombatRules.h. Prefab numbers come
// from the exported Combat/droids.json; the weapons from ward_crafting.json.
// Not ported: CombatFeelTests.FxLightBudgetGivesTheNewestTheOldestSlot (FxBurst, a MonoBehaviour with lights) and
// ControlOptionsKeepDefaultsForOlderSavedSettings (settings JSON, not a combat rule). InstalledWeakPointsSitInsideTheirDroids is
// ported for its data half only (radius, multiplier); its anchor-inside-hierarchy and height checks need prefab transforms.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatRules.h"
#include "Game/AshfallJson.h"
#include "Tests/AshfallCraftingTestSupport.h"

#include <limits>

#define ASHFALL_COMBAT_FEEL_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCombatFeelTests
{
	const FVector FeelZero = FVector::ZeroVector;
	const FVector FeelForward(0, 0, 1);

	bool FeelNear(float A, float B, float Tol) { return FMath::Abs(A - B) <= Tol; }

	/** Combat/droids.json records by id (C# AssetDatabase.LoadAssetAtPath on the prefab). */
	const TMap<FString, TSharedPtr<FJsonObject>>& FeelDroids()
	{
		static TMap<FString, TSharedPtr<FJsonObject>> Map;
		static bool bLoaded = false;
		if (!bLoaded)
		{
			TSharedPtr<FJsonObject> Root;
			FString Error;
			bLoaded = AshfallJson::LoadObjectFile(AshfallTests::PortData(TEXT("Combat/droids.json")), Root, Error);
			checkf(bLoaded, TEXT("Combat/droids.json: %s"), *Error);
			for (const TSharedPtr<FJsonObject>& R : AshfallJson::GetObjectArray(Root, TEXT("droids"))) Map.Add(AshfallJson::GetString(R, TEXT("id")), R);
		}
		return Map;
	}

	const FAshfallCraftWeapon* FeelWeapon(const TCHAR* Id)
	{
		return AshfallCraftingTests::Shipped().Weapons.FindByPredicate([Id](const FAshfallCraftWeapon& W) { return W.Id.Equals(Id, ESearchCase::CaseSensitive); });
	}

	float FeelBarrelPenetration()
	{
		const FAshfallCraftModifier* Mod = AshfallCraftingTests::Shipped().Modifiers.FindByPredicate([](const FAshfallCraftModifier& M) { return M.Id.Equals(TEXT("mod_rifle_precision_barrel"), ESearchCase::CaseSensitive); });
		check(Mod);
		const FAshfallCraftEffect* E = Mod->Effects.FindByPredicate([](const FAshfallCraftEffect& X) { return X.Stat.Equals(TEXT("armourPenetration"), ESearchCase::CaseSensitive); });
		check(E);
		return E->Value;
	}
}

using namespace AshfallCombatFeelTests;   // helper names are file-unique (unity builds)

// ================================================================== HealthTests
ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHealthDiesOnce, "Ashfall.Combat.Health.DamageClampsAtZeroAndDiesOnce")
{
	FAshfallHealth H(30);
	H.Restore();
	int32 Died = 0;
	H.Died.AddLambda([&Died] { Died++; });
	TestTrue(TEXT("damage 20"), H.Damage(20, FeelZero, 0));
	TestTrue(TEXT("current 10"), H.Current() == 10.f);
	TestTrue(TEXT("damage 25"), H.Damage(25, FeelZero, 0));
	TestTrue(TEXT("current 0"), H.Current() == 0.f);
	TestFalse(TEXT("dead"), H.Alive());
	TestFalse(TEXT("no damage when dead"), H.Damage(5, FeelZero, 0));
	TestEqual(TEXT("died once"), Died, 1);
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHealthZero, "Ashfall.Combat.Health.ZeroOrNegativeDamageIsIgnored")
{
	FAshfallHealth H(10);
	H.Restore();
	int32 Hits = 0;
	H.Damaged.AddLambda([&Hits](float, const FVector&) { Hits++; });
	TestFalse(TEXT("0"), H.Damage(0, FeelZero, 0));
	TestFalse(TEXT("-3"), H.Damage(-3, FeelZero, 0));
	TestTrue(TEXT("current 10"), H.Current() == 10.f);
	TestEqual(TEXT("hits"), Hits, 0);
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHealthHeal, "Ashfall.Combat.Health.HealNeverExceedsMaxOrRevives")
{
	FAshfallHealth H(50);
	H.Restore();
	H.Damage(20, FeelZero, 0);
	H.Heal(100);
	TestTrue(TEXT("50"), H.Current() == 50.f);
	H.Damage(60, FeelZero, 0);
	H.Heal(10);
	TestFalse(TEXT("not revived"), H.Alive());
	H.Restore();
	TestTrue(TEXT("restored 50"), H.Current() == 50.f);
	return true;
}

// ================================================================== CombatFeelTests
ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatRaySphere, "Ashfall.Combat.CombatFeel.RayEntersSphereAtTheNearSurface")
{
	float D = 0;
	TestTrue(TEXT("hit"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(0, 0, 10), .5f, 20, D));
	TestTrue(TEXT("9.5"), FeelNear(D, 9.5f, 1e-4f));
	TestTrue(TEXT("direction need not be normalised"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward * 7, FVector(0, 0, 10), .5f, 20, D));
	TestTrue(TEXT("9.5 again"), FeelNear(D, 9.5f, 1e-4f));
	TestTrue(TEXT("grazing inside the radius"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(.49f, 0, 10), .5f, 20, D));
	TestFalse(TEXT("just outside the radius"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(.51f, 0, 10), .5f, 20, D));
	TestFalse(TEXT("behind the origin"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(0, 0, -10), .5f, 20, D));
	TestTrue(TEXT("starting inside"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(0, 0, .2f), .5f, 20, D));
	TestTrue(TEXT("distance zero"), D == 0.f);
	TestFalse(TEXT("beyond the reach"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(0, 0, 10), .5f, 9.4f, D));
	TestFalse(TEXT("radius 0"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelForward, FVector(0, 0, 10), 0, 20, D));
	TestFalse(TEXT("zero direction"), FAshfallWeakPointMath::RayHitsSphere(FeelZero, FeelZero, FVector(0, 0, 10), .5f, 20, D));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatWeakMultiplies, "Ashfall.Combat.CombatFeel.WeakPointMultipliesWhatArmourLeaves")
{
	TestTrue(TEXT("25"), FeelNear(FAshfallWeakPointMath::AfterArmour(20, 1.25f), 25, 1e-4f));
	TestTrue(TEXT("never below 1x"), FAshfallWeakPointMath::AfterArmour(20, .5f) == 20.f);
	TestTrue(TEXT("negative"), FAshfallWeakPointMath::AfterArmour(-3, 2) == 0.f);
	TestTrue(TEXT("share 0"), FeelNear(FAshfallWeakPointMath::ChargeDamage(11, 20, 1.25f, 0), 220, 1e-3f));
	TestTrue(TEXT("share 1"), FeelNear(FAshfallWeakPointMath::ChargeDamage(11, 20, 1.25f, 1), 275, 1e-3f));
	TestTrue(TEXT("share .25"), FeelNear(FAshfallWeakPointMath::ChargeDamage(11, 20, 1.25f, .25f), 233.75f, 1e-3f));
	TestTrue(TEXT("share clamps to 1"), FeelNear(FAshfallWeakPointMath::ChargeDamage(11, 20, 1.25f, 4), 275, 1e-3f));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHealthMultiplier, "Ashfall.Combat.CombatFeel.HealthAppliesTheMultiplierAfterArmour")
{
	FAshfallHealth H(400);
	H.Restore();
	// the Scrap Reaper's flat 14 armour with the 25 % floor, as FeralDroid installs it
	H.AdjustIncomingDamage = [](float X) { return FAshfallDroidRules::MitigatedDamage(X, 14, 0, .25f); };
	TestTrue(TEXT("damaged"), H.Damage(34, FeelZero, 0, 1.25f));
	TestTrue(TEXT("(34 - 14) x 1.25"), FeelNear(H.Current(), 400 - 25, 1e-3f));
	TestTrue(TEXT("dealt 25"), FeelNear(H.LastDamageDealt(), 25, 1e-3f));
	TestTrue(TEXT("damaged again"), H.Damage(34, FeelZero, 0));
	TestTrue(TEXT("the old two-argument call is unchanged"), FeelNear(H.Current(), 400 - 45, 1e-3f));
	H.AdjustIncomingDamage = [](float) { return 0.f; };
	const float Before = H.Current();
	TestTrue(TEXT("absorbed hit returns true"), H.Damage(34, FeelZero, 0, 3));
	TestTrue(TEXT("a weak point cannot multiply a hit armour absorbed"), H.Current() == Before);
	H.AdjustIncomingDamage = nullptr;
	TestTrue(TEXT("big hit"), H.Damage(1000, FeelZero, 0, 2));
	TestTrue(TEXT("zero"), H.Current() == 0.f);
	TestTrue(TEXT("dealt is capped at what was left"), FeelNear(H.LastDamageDealt(), Before, 1e-3f));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatWeakZone, "Ashfall.Combat.CombatFeel.WeakPointZoneFollowsItsAnchorAndTheRootScale")
{
	// Unity built a root with a "head" child at local (0, 1.6, .1); the zone follows the head with offset (0, 0, .1),
	// radius .15 and depth tolerance .35. Without Transforms the head's world position is root scale x its local position.
	const FVector HeadLocal(0, 1.6f, .1f), Offset(0, 0, .1f);
	const float Radius = .15f, Depth = .35f;
	float RootScale = 1.f;
	FVector Head = HeadLocal * RootScale;
	FVector Centre = FAshfallDroidWeakPointRules::Centre(Head, FQuat::Identity, Offset, RootScale);
	TestTrue(TEXT("centre"), FVector::Dist(Centre, FVector(0, 1.6f, .2f)) < 1e-4);
	const FVector Origin(0, 1.6f, 10), Back(0, 0, -1);
	float D = 0;
	TestTrue(TEXT("struck the body just in front of the optic"), FAshfallDroidWeakPointRules::Test(Origin, Back, 9.9f, Centre, Radius, Depth, RootScale, D));
	TestTrue(TEXT("distance"), FeelNear(D, 10 - .2f - .15f, 1e-3f));
	TestFalse(TEXT("over the top of the optic"), FAshfallDroidWeakPointRules::Test(Origin + FVector(0, .3f, 0), Back, 9.9f, Centre, Radius, Depth, RootScale, D));
	TestFalse(TEXT("the shot stopped on cover well before the droid"), FAshfallDroidWeakPointRules::Test(Origin, Back, 9, Centre, Radius, Depth, RootScale, D));
	// the 1.3x Foreman: offsets and radius grow with the root, not with bone scales
	RootScale = 1.3f;
	Head = HeadLocal * RootScale;
	TestTrue(TEXT("world radius"), FeelNear(FAshfallDroidWeakPointRules::WorldRadius(Radius, RootScale), .195f, 1e-4f));
	Centre = FAshfallDroidWeakPointRules::Centre(Head, FQuat::Identity, Offset, RootScale);
	TestTrue(TEXT("centre at 1.3"), FVector::Dist(Centre, Head + FVector(0, 0, .13f)) < 1e-4);
	// head.localScale = 100 (Meshy bones are often scaled): the rule never reads a bone scale, so nothing changes
	TestTrue(TEXT("world radius ignores bone scale"), FeelNear(FAshfallDroidWeakPointRules::WorldRadius(Radius, RootScale), .195f, 1e-4f));
	TestTrue(TEXT("centre ignores bone scale"), FVector::Dist(FAshfallDroidWeakPointRules::Centre(Head, FQuat::Identity, Offset, RootScale), Head + FVector(0, 0, .13f)) < 1e-4);
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHitMarkerRanks, "Ashfall.Combat.CombatFeel.HitMarkerRanksKillOverCriticalOverHit")
{
	FAshfallHitMarkerState M;
	TestFalse(TEXT("hidden"), M.Visible(0));
	TestTrue(TEXT("opacity 0"), M.Opacity(0) == 0.f);
	TestTrue(TEXT("hit"), M.Register(false, false, 10) == EAshfallHitMarkerKind::Hit);
	TestTrue(TEXT("visible"), M.Visible(10 + M.HitSeconds * .5f));
	TestFalse(TEXT("faded"), M.Visible(10 + M.HitSeconds + .001f));
	TestTrue(TEXT("critical"), M.Register(true, false, 11) == EAshfallHitMarkerKind::Critical);
	TestTrue(TEXT("a hit cannot replace a showing critical"), M.Register(false, false, 11.05f) == EAshfallHitMarkerKind::Critical);
	TestTrue(TEXT("...and only extends it when it would outlast it"), FeelNear(M.Until(), 11 + M.CriticalSeconds, 1e-4f));
	TestTrue(TEXT("a kill replaces a critical"), M.Register(true, true, 11.1f) == EAshfallHitMarkerKind::Kill);
	TestTrue(TEXT("kill stays"), M.Register(true, false, 11.15f) == EAshfallHitMarkerKind::Kill);
	TestTrue(TEXT("until"), FeelNear(M.Until(), 11.1f + M.KillSeconds, 1e-4f));
	TestTrue(TEXT("after it fades a hit shows again"), M.Register(false, false, 20) == EAshfallHitMarkerKind::Hit);
	TestEqual(TEXT("hits"), M.Hits(), 3);
	TestEqual(TEXT("criticals"), M.Criticals(), 2);
	TestEqual(TEXT("kills"), M.Kills(), 1);
	TestTrue(TEXT("KindFor"), FAshfallHitMarkerState::KindFor(false, true) == EAshfallHitMarkerKind::Kill);
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatHitMarkerFades, "Ashfall.Combat.CombatFeel.HitMarkerFadesAndPopsUnlessReducedMotion")
{
	FAshfallHitMarkerState M;
	M.Register(true, true, 0);
	TestTrue(TEXT("opaque"), M.Opacity(.01f) == 1.f);
	TestTrue(TEXT("faded"), M.Opacity(M.KillSeconds * .99f) < .1f);
	TestTrue(TEXT("pop"), FeelNear(M.Scale(0, false), M.PopScale, 1e-4f));
	TestTrue(TEXT("settled"), FeelNear(M.Scale(.2f, false), 1, 1e-4f));
	TestTrue(TEXT("Reduced Motion: no pop"), M.Scale(0, true) == 1.f);
	M.Register(false, false, 5);
	TestTrue(TEXT("plain hits never pop"), M.Scale(5, false) == 1.f);
	M.Clear();
	TestFalse(TEXT("cleared"), M.Visible(5));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatImpulse, "Ashfall.Combat.CombatFeel.ImpulseTraumaClampsDecaysAndShakesQuadratically")
{
	FAshfallImpulseState S;
	S.DecayPerSecond = 2;
	S.Add(.5f);
	TestTrue(TEXT("trauma .5"), S.Trauma() == .5f);
	TestTrue(TEXT("shake .25"), FeelNear(S.Shake(), .25f, 1e-5f));
	S.Add(.8f);
	TestTrue(TEXT("clamped"), S.Trauma() == 1.f);
	S.Add(-1);
	S.Add(std::numeric_limits<float>::quiet_NaN());
	TestTrue(TEXT("ignored"), S.Trauma() == 1.f);
	S.Step(.25f);
	TestTrue(TEXT("decay"), FeelNear(S.Trauma(), .5f, 1e-5f));
	S.Step(5);
	TestTrue(TEXT("zero"), S.Trauma() == 0.f);
	TestTrue(TEXT("falloff 0"), FAshfallImpulseState::Falloff(0, 16) == 1.f);
	TestTrue(TEXT("falloff 8"), FeelNear(FAshfallImpulseState::Falloff(8, 16), .25f, 1e-5f));
	TestTrue(TEXT("falloff 20"), FAshfallImpulseState::Falloff(20, 16) == 0.f);
	TestTrue(TEXT("falloff radius 0"), FAshfallImpulseState::Falloff(1, 0) == 0.f);
	TestTrue(TEXT("for damage 0"), FAshfallImpulseState::ForDamage(0, 100, .22f, 1.1f) == 0.f);
	TestTrue(TEXT("for damage 14"), FeelNear(FAshfallImpulseState::ForDamage(14, 100, .22f, 1.1f), .374f, 1e-4f));
	TestTrue(TEXT("for damage 500"), FAshfallImpulseState::ForDamage(500, 100, .22f, 1.1f) == 1.f);
	TestTrue(TEXT("Reduced Motion removes shake"), FAshfallImpulseState::Amplitude(.5f, 1, true) == 0.f);
	TestTrue(TEXT("the setting at 0 % removes shake"), FAshfallImpulseState::Amplitude(.5f, 0, false) == 0.f);
	TestTrue(TEXT("amplitude"), FeelNear(FAshfallImpulseState::Amplitude(.5f, .5f, false), .25f, 1e-5f));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatLowVitality, "Ashfall.Combat.CombatFeel.LowVitalityWarningDeepensAndHoldsStillUnderReducedMotion")
{
	TestTrue(TEXT(".5"), FAshfallVitalityWarning::Intensity(.5f, .35f) == 0.f);
	TestTrue(TEXT(".35"), FAshfallVitalityWarning::Intensity(.35f, .35f) == 0.f);
	TestTrue(TEXT(".175"), FeelNear(FAshfallVitalityWarning::Intensity(.175f, .35f), .5f, 1e-4f));
	TestTrue(TEXT("0"), FAshfallVitalityWarning::Intensity(0, .35f) == 1.f);
	TestTrue(TEXT("threshold 0"), FAshfallVitalityWarning::Intensity(.1f, 0) == 0.f);
	TestTrue(TEXT("pulse 0"), FAshfallVitalityWarning::Pulse(0, 3, 1, false) == 0.f);
	TestTrue(TEXT("steady under Reduced Motion"), FAshfallVitalityWarning::Pulse(1, 1.3f, 1.1f, true) == FAshfallVitalityWarning::Pulse(1, 7.9f, 1.1f, true));
	float Lo = 1, Hi = 0;
	for (float T = 0; T < 2; T += .01f)
	{
		const float P = FAshfallVitalityWarning::Pulse(1, T, 1, false);
		Lo = FMath::Min(Lo, P);
		Hi = FMath::Max(Hi, P);
	}
	TestTrue(TEXT("lo .6"), FeelNear(Lo, .6f, .01f));
	TestTrue(TEXT("hi 1"), FeelNear(Hi, 1, .01f));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatCriticalStagger, "Ashfall.Combat.CombatFeel.CriticalHitsStaggerSoonerButNeverBeforeTheShorterImmunity")
{
	TestFalse(TEXT("0.5 s after"), FAshfallDroidRules::StaggerReady(10, 9.5f, 1.3f, .8f, false));
	TestTrue(TEXT("0.9 s after: a critical may stagger"), FAshfallDroidRules::StaggerReady(10, 9.1f, 1.3f, .8f, true));
	TestFalse(TEXT("an ordinary hit waits 1.3 s"), FAshfallDroidRules::StaggerReady(10, 9.1f, 1.3f, .8f, false));
	TestFalse(TEXT("critical 0.5 s after"), FAshfallDroidRules::StaggerReady(10, 9.5f, 1.3f, .8f, true));
	TestTrue(TEXT("a droid with a shorter own immunity keeps it"), FAshfallDroidRules::StaggerReady(10, 9.5f, .4f, .8f, true));
	TestTrue(TEXT("first hit"), FAshfallDroidRules::StaggerReady(0, -99, 1.3f, .8f, false));
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatWeatherSight, "Ashfall.Combat.CombatFeel.WeatherNarrowsSightDownToTheFloorOnly")
{
	TestTrue(TEXT("clear air or no weather"), FAshfallDroidRules::WeatherSightScale(1, .5f) == 1.f);
	TestTrue(TEXT(".8"), FeelNear(FAshfallDroidRules::WeatherSightScale(.8f, .5f), .8f, 1e-5f));
	TestTrue(TEXT("a front's peak stops at the floor"), FAshfallDroidRules::WeatherSightScale(.45f, .5f) == .5f);
	TestTrue(TEXT("0"), FAshfallDroidRules::WeatherSightScale(0, .5f) == .5f);
	TestTrue(TEXT(".3 floor 0"), FeelNear(FAshfallDroidRules::WeatherSightScale(.3f, 0), .3f, 1e-5f));
	TestTrue(TEXT("floor clamps to 1"), FAshfallDroidRules::WeatherSightScale(.3f, 2) == 1.f);
	TestTrue(TEXT("1.5"), FAshfallDroidRules::WeatherSightScale(1.5f, .5f) == 1.f);
	return true;
}

ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatWeakPointBalance, "Ashfall.Combat.CombatFeel.WeakPointsKeepTheStarterPistolOffTheLevelThreeDroids")
{
	const FAshfallCraftWeapon* PistolW = FeelWeapon(TEXT("weapon_scrap_pistol"));
	const FAshfallCraftWeapon* RifleW = FeelWeapon(TEXT("weapon_field_rifle"));
	if (!TestNotNull(TEXT("pistol"), PistolW) || !TestNotNull(TEXT("rifle"), RifleW)) return false;
	const FAshfallWeaponStats& Pistol = PistolW->Stats;
	const FAshfallWeaponStats& Rifle = RifleW->Stats;
	const float BarrelPen = FeelBarrelPenetration();
	const int32 Shots = FMath::FloorToInt(Pistol.NanoMax / Pistol.NanoPerShot);
	int32 Checked = 0;
	for (const TCHAR* File : { TEXT("FeralScrapReaper"), TEXT("FeralPostSentinel"), TEXT("FeralDepotForeman") })
	{
		const TSharedPtr<FJsonObject>* Record = FeelDroids().Find(File);
		if (!Record) continue;
		const TSharedPtr<FJsonObject> D = AshfallJson::GetObject(*Record, TEXT("feralDroid"));
		const TSharedPtr<FJsonObject> T = AshfallJson::GetObject(*Record, TEXT("droidThreat"));
		const TSharedPtr<FJsonObject> H = AshfallJson::GetObject(*Record, TEXT("health"));
		if (!T.IsValid() || AshfallJson::GetInt(T, TEXT("level"), 1) < 3) continue;
		const TSharedPtr<FJsonObject> Weak = AshfallJson::GetObject(*Record, TEXT("droidWeakPoint"));
		const float Multiplier = Weak.IsValid() ? (float)AshfallJson::GetNumber(Weak, TEXT("damageMultiplier"), 1.5) : FAshfallDroidWeakPointRules::MultiplierFor(AshfallJson::GetInt(T, TEXT("level"), 1));
		TestTrue(File, Multiplier <= FAshfallDroidWeakPointRules::Level3Multiplier + 1e-4f);
		const float ThreatArmour = (float)AshfallJson::GetNumber(T, TEXT("armour"));
		const float Armour = (float)AshfallJson::GetNumber(D, TEXT("armour")), MinFraction = (float)AshfallJson::GetNumber(D, TEXT("armourMinFraction"), .25);
		const float Max = (float)AshfallJson::GetNumber(H, TEXT("max"), 100);
		const float PistolHit = FAshfallDroidRules::MitigatedDamage(FAshfallWeaponBallistics::ArmourReduced(Pistol.Damage, ThreatArmour, Pistol.ArmourPenetration), Armour, Pistol.ArmourPenetration, MinFraction);
		const float Expected = FAshfallWeakPointMath::ChargeDamage(Shots, PistolHit, Multiplier, FAshfallDroidWeakPointRules::ExpectedWeakShare);
		const float Ceiling = FAshfallWeakPointMath::ChargeDamage(Shots, PistolHit, Multiplier, 1);
		TestTrue(FString::Printf(TEXT("%s: expected pistol charge %.0f of %.0f"), File, Expected, Max), Expected < Max * .6f);
		TestTrue(FString::Printf(TEXT("%s: every pistol hit on the optic %.0f of %.0f"), File, Ceiling, Max), Ceiling < Max);
		const float RifleHit = FAshfallDroidRules::MitigatedDamage(FAshfallWeaponBallistics::ArmourReduced(Rifle.Damage * 1.05f, ThreatArmour, Rifle.ArmourPenetration + BarrelPen), Armour, Rifle.ArmourPenetration + BarrelPen, MinFraction);
		TestTrue(FString::Printf(TEXT("%s: the rifle gains from the optic"), File), RifleHit * Multiplier > RifleHit);
		Checked++;
	}
	TestTrue(TEXT("the Reaper and Sentinel prefabs exist"), Checked >= 2);
	TestTrue(TEXT("level 1"), FAshfallDroidWeakPointRules::MultiplierFor(1) == FAshfallDroidWeakPointRules::DefaultMultiplier);
	TestTrue(TEXT("level 3"), FAshfallDroidWeakPointRules::MultiplierFor(3) == FAshfallDroidWeakPointRules::Level3Multiplier);
	return true;
}

// Data half only: every live Outer Berms droid carries a weak point of plausible size at its level's multiplier.
ASHFALL_COMBAT_FEEL_TEST(FAshfallCombatTest_CombatInstalledWeakPoints, "Ashfall.Combat.CombatFeel.InstalledWeakPointsSitInsideTheirDroids_Data")
{
	int32 Seen = 0;
	for (const TPair<FString, TSharedPtr<FJsonObject>>& Pair : FeelDroids())
	{
		const FString Prefab = AshfallJson::GetString(Pair.Value, TEXT("prefab"));
		if (FPaths::GetPath(Prefab) != TEXT("Assets/AthenHill/Prefabs/OuterBerms") || !AshfallJson::GetObject(Pair.Value, TEXT("feralDroid")).IsValid()) continue;
		Seen++;
		const TSharedPtr<FJsonObject> W = AshfallJson::GetObject(Pair.Value, TEXT("droidWeakPoint"));
		if (!TestTrue(Pair.Key + TEXT(": weak point"), W.IsValid())) continue;
		const float Radius = (float)AshfallJson::GetNumber(W, TEXT("radius"));
		TestTrue(Pair.Key + TEXT(": radius in .08 to .3"), Radius >= .08f && Radius <= .3f);
		const TSharedPtr<FJsonObject> T = AshfallJson::GetObject(Pair.Value, TEXT("droidThreat"));
		const int32 Level = T.IsValid() ? AshfallJson::GetInt(T, TEXT("level"), 1) : 1;
		TestTrue(Pair.Key + TEXT(": multiplier"), FeelNear((float)AshfallJson::GetNumber(W, TEXT("damageMultiplier")), FAshfallDroidWeakPointRules::MultiplierFor(Level), 1e-4f));
	}
	TestTrue(TEXT("the Outer Berms droids are exported"), Seen >= 7);
	return true;
}

#undef ASHFALL_COMBAT_FEEL_TEST

#endif
