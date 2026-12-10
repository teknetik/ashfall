// Ports of Unity Tests/Editor/CombatBalanceTests.cs, BermsCombatProgressionTests.cs, NextLevelEnemiesTests.cs,
// PlaytestWorldCombatTests.cs and the SalvageCache/DroidEncounter rules of GameplayV2FixesTests.cs. Prefab numbers come from
// Combat/droids.json; catalogs from the runtime data through the existing loaders. ArmourTraining.Train is translated below.
// Not ported (Unity scenes, prefab hierarchies or other systems):
//  - NextLevelEnemiesTests.TheIroncladWardenIsRetiredButRecoverable (asset paths), OuterPoisAreInstalledWithCratesAndLandmarks
//    (scene); the "no nested droid" assertions of NewDroidPrefabsOutclassTheStarterPistol/EveryDroidPrefabCarriesAThreatLevel
//    (prefab hierarchy; the export has one record per prefab).
//  - PlaytestWorldCombatTests.MapHomeMarkSitsOnTheBunk (world map), and the BermsTutorial half of
//    PrimerEncountersReformAfterThePrimer (MonoBehaviour); its ShouldReform rule is ported.
//  - GameplayV2FixesTests.CachesPersistAndTheCapRetiresTheOldestNonRareFirst: only the EvictionOrder part (the rest reads the
//    cache prefab, CraftingSession defaults and LootSource.cs source text).
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallCombatRules.h"
#include "Game/AshfallJson.h"
#include "Tests/AshfallCraftingTestSupport.h"

#include <limits>

#define ASHFALL_COMBAT_BALANCE_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCombatBalanceTests
{
	using namespace AshfallCraftingTests;

	bool BalNear(double A, double B, double Tol) { return FMath::Abs(A - B) <= Tol; }
	const float BalNaN = std::numeric_limits<float>::quiet_NaN();
	const float BalInf = std::numeric_limits<float>::infinity();

	const TMap<FString, TSharedPtr<FJsonObject>>& BalDroids()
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

	TSharedPtr<FJsonObject> BalPrefab(const TCHAR* Name)
	{
		const TSharedPtr<FJsonObject>* R = BalDroids().Find(Name);
		return R ? *R : nullptr;
	}

	TSharedPtr<FJsonObject> BalPart(const TCHAR* Name, const TCHAR* Component)
	{
		return AshfallJson::GetObject(BalPrefab(Name), Component);
	}

	const FAshfallCraftWeapon* BalWeapon(const TCHAR* Id)
	{
		return Shipped().Weapons.FindByPredicate([Id](const FAshfallCraftWeapon& W) { return W.Id.Equals(Id, ESearchCase::CaseSensitive); });
	}

	float BalBarrelPenetration()
	{
		const FAshfallCraftModifier* Mod = Shipped().Modifiers.FindByPredicate([](const FAshfallCraftModifier& M) { return M.Id.Equals(TEXT("mod_rifle_precision_barrel"), ESearchCase::CaseSensitive); });
		check(Mod);
		const FAshfallCraftEffect* E = Mod->Effects.FindByPredicate([](const FAshfallCraftEffect& X) { return X.Stat.Equals(TEXT("armourPenetration"), ESearchCase::CaseSensitive); });
		check(E);
		return E->Value;
	}

	/** A pack and a new colonist (C# new ShopModel(City().items); new CharacterModel(Characters(), pack)). */
	struct FBalColonist
	{
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		FBalColonist() : Pack(NewPack(City().Items)), Character(MakeUnique<FAshfallCharacterModel>(Chars(), *Pack)) {}
		FAshfallCharacterModel& C() const { return *Character; }
	};

	/** C# Tests/Editor/ArmourTraining.Train: every armour piece has equip requirements (Armour Handling 15-30, Strength 11-12). */
	void BalTrain(FAutomationTestBase& Test, FAshfallCharacterModel& C)
	{
		FString Reason;
		for (int32 I = 0; I < 4 && C.Attribute(TEXT("strength")) < 12; ++I) if (!C.TryRaiseAttribute(TEXT("strength"), Reason)) break;
		for (int32 I = 0; I < 40 && C.Skill(TEXT("armourHandling")) < 30; ++I) if (!C.TryRaiseSkill(TEXT("armourHandling"), Reason)) break;
		Test.TestTrue(TEXT("enough skill points for Armour Handling 30"), C.Skill(TEXT("armourHandling")) >= 30.f);
		Test.TestTrue(TEXT("enough attribute points for Strength 12"), C.Attribute(TEXT("strength")) >= 12.f);
	}

	bool BalGrant(FAutomationTestBase& Test, FAshfallCharacterModel& C, const TCHAR* Item, const TCHAR* Slot)
	{
		FString Reason;
		const bool bOk = C.TryGrantEquipped(FName(Item), Slot, Reason);
		Test.TestTrue(FString::Printf(TEXT("grant %s: %s"), Item, *Reason), bOk);
		return bOk;
	}

	bool BalUnequip(FAutomationTestBase& Test, FAshfallCharacterModel& C, const TCHAR* Slot)
	{
		FString Reason;
		const bool bOk = C.TryUnequip(Slot, Reason);
		Test.TestTrue(FString::Printf(TEXT("unequip %s: %s"), Slot, *Reason), bOk);
		return bOk;
	}

	FAshfallWeaponStats BalStats(float Damage, float FireInterval, float Range, float NanoMax, float NanoPerShot, float NanoRegen, float Spread = 0, float Accuracy = 0, float ArmourPen = 0)
	{
		FAshfallWeaponStats S;
		S.Damage = Damage; S.FireInterval = FireInterval; S.Range = Range; S.NanoMax = NanoMax; S.NanoPerShot = NanoPerShot; S.NanoRegen = NanoRegen;
		S.Spread = Spread; S.Accuracy = Accuracy; S.ArmourPenetration = ArmourPen;
		return S;
	}

	/** PlaytestWorldCombatTests.Expected: the physical damage rule written out. */
	float BalExpected(const FAshfallCharacterModel& C, float Hit)
	{
		return FMath::Max(Hit * C.Data().ArmourMinFraction, Hit * (1 - FMath::Clamp(C.Stat(TEXT("physicalResistance")), 0.f, 1.f)) - FMath::Max(0.f, C.Stat(TEXT("armour"))) * C.Data().ArmourAbsorptionPerPoint);
	}

	const TCHAR* BalTier(EAshfallThreatTier T) { return T == EAshfallThreatTier::Easy ? TEXT("Easy") : T == EAshfallThreatTier::Danger ? TEXT("Danger") : TEXT("Normal"); }
}

using namespace AshfallCombatBalanceTests;   // helper names are file-unique (unity builds)

// ================================================================== CombatBalanceTests
ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalFalloff, "Ashfall.Combat.CombatBalance.FalloffIsFullInsideTheEffectiveRangeAndTapersToTheFloor")
{
	TestTrue(TEXT("0"), FAshfallWeaponBallistics::Falloff(0, 30) == 1.f);
	TestTrue(TEXT("60 % of the range is still full damage"), FAshfallWeaponBallistics::Falloff(18, 30) == 1.f);
	TestTrue(TEXT("half way through the taper"), BalNear(FAshfallWeaponBallistics::Falloff(24, 30), .675f, 1e-4));
	TestTrue(TEXT("30"), FAshfallWeaponBallistics::Falloff(30, 30) == FAshfallWeaponBallistics::FalloffFloor);
	TestTrue(TEXT("beyond the range stat the floor holds"), FAshfallWeaponBallistics::Falloff(40, 30) == FAshfallWeaponBallistics::FalloffFloor);
	TestTrue(TEXT("range 0"), FAshfallWeaponBallistics::Falloff(5, 0) == 0.f);
	TestTrue(TEXT("effective 95"), BalNear(FAshfallWeaponBallistics::EffectiveRange(95), 57, 1e-4));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalCone, "Ashfall.Combat.CombatBalance.ConeNarrowsWithAccuracyAndAimingAndWidensOnTheMove")
{
	TestTrue(TEXT("4"), FAshfallWeaponBallistics::Cone(4, 0, false, false) == 4.f);
	TestTrue(TEXT("2"), FAshfallWeaponBallistics::Cone(4, 50, false, false) == 2.f);
	TestTrue(TEXT("1"), FAshfallWeaponBallistics::Cone(4, 50, true, false) == 1.f);
	TestTrue(TEXT("2.36"), BalNear(FAshfallWeaponBallistics::Cone(4, 50, false, true), 2.36f, 1e-4));
	TestTrue(TEXT("100"), FAshfallWeaponBallistics::Cone(4, 100, false, false) == 0.f);
	TestTrue(TEXT("accuracy clamps at 100"), FAshfallWeaponBallistics::Cone(4, 150, false, false) == 0.f);
	TestTrue(TEXT("negative spread"), FAshfallWeaponBallistics::Cone(-3, 0, false, false) == 0.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalAccuracy, "Ashfall.Combat.CombatBalance.AccuracyAddsCharacterStatAndAQuarterOfTheWeaponSkill")
{
	TestTrue(TEXT("30"), FAshfallWeaponBallistics::Accuracy(20, 10, 0) == 30.f);
	TestTrue(TEXT("15"), FAshfallWeaponBallistics::Accuracy(0, 10, 20) == 15.f);
	TestTrue(TEXT("55"), FAshfallWeaponBallistics::Accuracy(20, 10, 100) == 55.f);
	TestTrue(TEXT("clamped"), FAshfallWeaponBallistics::Accuracy(90, 30, 100) == 100.f);
	TestTrue(TEXT("negative skill"), FAshfallWeaponBallistics::Accuracy(0, 0, -5) == 0.f);
	TestEqualSensitive(TEXT("pistol"), FAshfallWeaponBallistics::SkillFor(TEXT("weapon_scrap_pistol")), FString(TEXT("pistol")));
	TestEqualSensitive(TEXT("rifle"), FAshfallWeaponBallistics::SkillFor(TEXT("weapon_field_rifle")), FString(TEXT("rifle")));
	TestTrue(TEXT("no skill (null)"), FAshfallWeaponBallistics::SkillFor(TEXT("weapon_odd_thing")).IsEmpty());
	TestTrue(TEXT("null id"), FAshfallWeaponBallistics::SkillFor(FString()).IsEmpty());
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalHitChance, "Ashfall.Combat.CombatBalance.HitChanceAndArmourMaths")
{
	TestTrue(TEXT("cone 0"), FAshfallWeaponBallistics::HitChance(0, 20, .35f) == 1.f);
	TestTrue(TEXT("10 m x tan 1 = 0.17 m scatter inside a 0.35 m target"), FAshfallWeaponBallistics::HitChance(1, 10, .35f) == 1.f);
	const float Far = FAshfallWeaponBallistics::HitChance(2, 30, .35f);
	TestTrue(TEXT("far"), BalNear(Far, .35f / (30 * FMath::Tan(2 * (PI / 180.f))), 1e-4));
	TestTrue(TEXT("far < .5"), Far < .5f);
	TestTrue(TEXT("30,0,0"), FAshfallWeaponBallistics::ArmourReduced(30, 0, 0) == 30.f);
	TestTrue(TEXT("30,8,0"), FAshfallWeaponBallistics::ArmourReduced(30, 8, 0) == 22.f);
	TestTrue(TEXT("30,8,5"), FAshfallWeaponBallistics::ArmourReduced(30, 8, 5) == 27.f);
	TestTrue(TEXT("penetration never adds damage"), FAshfallWeaponBallistics::ArmourReduced(30, 8, 20) == 30.f);
	TestTrue(TEXT("20 % floor"), FAshfallWeaponBallistics::ArmourReduced(10, 40, 0) == 2.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalCatalogWeapons, "Ashfall.Combat.CombatBalance.CatalogWeaponsCarryTheNextLevelRangesAndLabels")
{
	const FAshfallCraftingCatalog& Data = Shipped();
	const FAshfallCraftWeapon* Pistol = BalWeapon(TEXT("weapon_scrap_pistol"));
	const FAshfallCraftWeapon* Rifle = BalWeapon(TEXT("weapon_field_rifle"));
	if (!TestNotNull(TEXT("pistol"), Pistol) || !TestNotNull(TEXT("rifle"), Rifle)) return false;
	TestTrue(TEXT("pistol range"), Pistol->Stats.Range == 40.f);
	TestTrue(TEXT("pistol spread"), BalNear(Pistol->Stats.Spread, 1.8f, 1e-4));
	TestTrue(TEXT("pistol accuracy"), Pistol->Stats.Accuracy == 22.f);
	TestTrue(TEXT("rifle range"), Rifle->Stats.Range == 95.f);
	TestTrue(TEXT("rifle spread"), BalNear(Rifle->Stats.Spread, 1.8f, 1e-4));
	TestTrue(TEXT("rifle accuracy"), Rifle->Stats.Accuracy == 20.f);
	const FAshfallStatLabel* Spread = Data.Stat(TEXT("spread"));
	const FAshfallStatLabel* Accuracy = Data.Stat(TEXT("accuracy"));
	if (TestNotNull(TEXT("spread label"), Spread)) TestTrue(TEXT("spread lower is better"), Spread->bLowerIsBetter);
	if (TestNotNull(TEXT("accuracy label"), Accuracy)) TestEqualSensitive(TEXT("accuracy label"), Accuracy->Label, FString(TEXT("Accuracy")));
	// the precision barrel still tightens the rifle
	const FAshfallCraftModifier* Barrel = Data.Modifiers.FindByPredicate([](const FAshfallCraftModifier& M) { return M.ItemId == FName(TEXT("rifle_precision_barrel")); });
	if (!TestNotNull(TEXT("precision barrel"), Barrel)) return false;
	const FAshfallWeaponStats Precision = FAshfallWeaponLoadout::Compute(*Rifle, TArray<const FAshfallCraftModifier*>{ Barrel });
	TestTrue(TEXT("range 110"), Precision.Range == 110.f);
	TestTrue(TEXT("spread 1.35"), BalNear(Precision.Spread, 1.35f, 1e-4));
	TestTrue(TEXT("accuracy 28"), Precision.Accuracy == 28.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalSkillsCone, "Ashfall.Combat.CombatBalance.CharacterSkillsNarrowTheConeThroughTheSharedPipeline")
{
	FBalColonist Col;
	FAshfallCharacterModel& Character = Col.C();
	FAshfallCraftingModel Model(Data(), City().Items, *Col.Pack, [] { return true; });
	// the starting colonist: perception 10 -> accuracy 10; skills carry attribute dependencies (pistol 20 + 10 = 30, rifle 10)
	TestTrue(TEXT("accuracy 10"), BalNear(Character.Stat(TEXT("accuracy")), 10, 1e-4));
	const float PistolSkill = Character.Stat(TEXT("pistol")), RifleSkill = Character.Stat(TEXT("rifle"));
	TestTrue(TEXT("pistol skill 30"), BalNear(PistolSkill, 30, 1e-4));
	TestTrue(TEXT("rifle skill 10"), BalNear(RifleSkill, 10, 1e-4));
	const FAshfallWeaponStats Pistol = Model.GetLoadout(TEXT("weapon_scrap_pistol"))->WithCharacter(&Character);
	const FAshfallWeaponStats Rifle = Model.GetLoadout(TEXT("weapon_field_rifle"))->WithCharacter(&Character);
	TestTrue(TEXT("22 + 10 perception + pistol skill x 0.25"), BalNear(Pistol.Accuracy, 22 + 10 + PistolSkill * FAshfallWeaponBallistics::SkillAccuracyPerPoint, 1e-4));
	TestTrue(TEXT("39.5"), BalNear(Pistol.Accuracy, 39.5f, 1e-4));
	TestTrue(TEXT("20 + 10 perception + rifle skill x 0.25"), BalNear(Rifle.Accuracy, 20 + 10 + RifleSkill * FAshfallWeaponBallistics::SkillAccuracyPerPoint, 1e-4));
	TestTrue(TEXT("pistol hip cone"), BalNear(FAshfallWeaponBallistics::Cone(Pistol.Spread, Pistol.Accuracy, false, false), 1.089f, 1e-3));
	TestTrue(TEXT("pistol aimed cone"), BalNear(FAshfallWeaponBallistics::Cone(Pistol.Spread, Pistol.Accuracy, true, false), .5445f, 1e-3));
	TestTrue(TEXT("rifle aimed cone"), BalNear(FAshfallWeaponBallistics::Cone(Rifle.Spread, Rifle.Accuracy, true, false), .6075f, 1e-3));
	// training the rifle skill tightens the rifle, not the pistol
	FString Reason;
	{ const bool bGranted = Character.GrantExperience(100, Reason); TestTrue(TEXT("experience: ") + Reason, bGranted); }
	int32 Trained = 0;
	FString Ignored;
	while (Character.TryRaiseSkill(TEXT("rifle"), Ignored)) Trained++;
	TestTrue(TEXT("trained"), Trained > 0);
	const FAshfallWeaponStats Rifle2 = Model.GetLoadout(TEXT("weapon_field_rifle"))->WithCharacter(&Character);
	TestTrue(TEXT("rifle skill raised"), Character.Stat(TEXT("rifle")) > RifleSkill);
	TestTrue(TEXT("rifle accuracy follows"), BalNear(Rifle2.Accuracy, 30 + Character.Stat(TEXT("rifle")) * FAshfallWeaponBallistics::SkillAccuracyPerPoint, 1e-3));
	TestTrue(TEXT("pistol unchanged"), BalNear(Model.GetLoadout(TEXT("weapon_scrap_pistol"))->WithCharacter(&Character).Accuracy, Pistol.Accuracy, 1e-4));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalTiers, "Ashfall.Combat.CombatBalance.TierThresholdsAndAwards")
{
	TestTrue(TEXT("0"), FAshfallDroidThreat::TierFor(0) == EAshfallThreatTier::Easy);
	TestTrue(TEXT("just under easy"), FAshfallDroidThreat::TierFor(FAshfallDroidThreat::EasyBelow - 1e-4f) == EAshfallThreatTier::Easy);
	TestTrue(TEXT("easy edge"), FAshfallDroidThreat::TierFor(FAshfallDroidThreat::EasyBelow) == EAshfallThreatTier::Normal);
	TestTrue(TEXT("just under danger"), FAshfallDroidThreat::TierFor(FAshfallDroidThreat::DangerFrom - 1e-4f) == EAshfallThreatTier::Normal);
	TestTrue(TEXT("danger edge"), FAshfallDroidThreat::TierFor(FAshfallDroidThreat::DangerFrom) == EAshfallThreatTier::Danger);
	TestTrue(TEXT("infinity"), FAshfallDroidThreat::TierFor(BalInf) == EAshfallThreatTier::Danger);
	TestEqual(TEXT("easy award"), FAshfallDroidThreat::AwardFor(12, EAshfallThreatTier::Easy), 0);
	TestEqual(TEXT("normal award"), FAshfallDroidThreat::AwardFor(12, EAshfallThreatTier::Normal), 12);
	TestEqual(TEXT("danger award"), FAshfallDroidThreat::AwardFor(12, EAshfallThreatTier::Danger), 21);
	TestEqual(TEXT("negative"), FAshfallDroidThreat::AwardFor(-5, EAshfallThreatTier::Normal), 0);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalTierRule, "Ashfall.Combat.CombatBalance.TierRuleIsRelativeToWeaponArmourAndLevel")
{
	FAshfallDroidProfile Droid;
	Droid.Level = 1; Droid.Health = 130; Droid.StrikeDamage = 18; Droid.WindupSeconds = .55f; Droid.RecoverSeconds = .85f;
	FAshfallPlayerProfile Player;
	Player.Stats = BalStats(34, .28f, 30, 100, 9, 30, 4, 17.5f);
	Player.Health = 100; Player.Level = 1; Player.NanoRegenDelay = .6f; Player.Mitigate = [](float X) { return X; };
	const FAshfallThreatEstimate E = FAshfallDroidThreat::Estimate(Droid, Player);
	TestTrue(TEXT("engagement 10"), E.EngagementRange == 10.f);
	TestTrue(TEXT("damage 34"), E.DamagePerHit == 34.f);
	TestTrue(TEXT("hit chance 1"), E.HitChance == 1.f);
	TestTrue(TEXT("shots 4"), E.ShotsToKill == 4.f);
	TestTrue(TEXT("ttk"), BalNear(E.PlayerTimeToKill, 3 * .28f + FAshfallDroidThreat::AimOverheadSeconds, 1e-4));
	TestTrue(TEXT("dps"), BalNear(E.DroidDamagePerSecond, 18 / 1.6f, 1e-4));
	TestTrue(TEXT("ttd"), BalNear(E.DroidTimeToDown, 100 / (18 / 1.6f), 1e-3));
	TestTrue(TEXT("level factor"), E.LevelFactor == 1.f);
	TestTrue(E.ToString(), E.Tier == EAshfallThreatTier::Normal);
	// the same droid against a levelled colonist with a stronger weapon and a plate carrier is Easy
	FAshfallPlayerProfile Strong;
	Strong.Stats = BalStats(27, .18f, 95, 100, 8, 30, 1.8f, 40, 8);
	Strong.Health = 104; Strong.Level = 3; Strong.NanoRegenDelay = .6f; Strong.Mitigate = [](float X) { return X * .88f - 24 * .2f; };
	const FAshfallThreatEstimate Easy = FAshfallDroidThreat::Estimate(Droid, Strong);
	TestTrue(TEXT("level factor -2"), BalNear(Easy.LevelFactor, FMath::Pow(FAshfallDroidThreat::LevelStep, -2.f), 1e-4));
	TestTrue(Easy.ToString(), Easy.Tier == EAshfallThreatTier::Easy);
	// a tougher, armoured, higher-level droid is Danger for the starter
	FAshfallDroidProfile Elite;
	Elite.Level = 3; Elite.Health = 240; Elite.Armour = 8; Elite.StrikeDamage = 26; Elite.WindupSeconds = .5f; Elite.RecoverSeconds = .8f;
	const FAshfallThreatEstimate Danger = FAshfallDroidThreat::Estimate(Elite, Player);
	TestTrue(TEXT("8 armour, no penetration"), Danger.DamagePerHit == 26.f);
	TestTrue(Danger.ToString(), Danger.Tier == EAshfallThreatTier::Danger);
	// ranged droids are judged at their preferred range with the aiming cone and bolt hit fraction
	FAshfallDroidProfile Gunner;
	Gunner.Level = 2; Gunner.Health = 150; Gunner.bRanged = true; Gunner.PreferredRange = 17; Gunner.BoltDamage = 8; Gunner.BurstCount = 3;
	Gunner.BurstInterval = .2f; Gunner.WindupSeconds = .9f; Gunner.VolleyPauseMean = 2;
	const FAshfallThreatEstimate G = FAshfallDroidThreat::Estimate(Gunner, Player);
	TestTrue(TEXT("engagement 17"), G.EngagementRange == 17.f);
	TestTrue(TEXT("hit chance < 1"), G.HitChance < 1.f);
	TestTrue(TEXT("gunner dps"), BalNear(G.DroidDamagePerSecond, 3 * 8 * FAshfallDroidThreat::BoltHitFraction / (0.9f + .6f + 2), 1e-3));
	TestTrue(TEXT("gunner level factor"), BalNear(G.LevelFactor, FAshfallDroidThreat::LevelStep, 1e-4));
	// a weapon that cannot hurt it: infinite time to kill, Danger
	FAshfallPlayerProfile Pea;
	Pea.Stats = BalStats(1, .3f, 30, 100, 9, 30);
	Pea.Health = 100; Pea.Level = 1;
	FAshfallDroidProfile Tank;
	Tank.Level = 1; Tank.Health = 100; Tank.Armour = 50; Tank.StrikeDamage = 10; Tank.WindupSeconds = .5f; Tank.RecoverSeconds = .5f;
	TestTrue(TEXT("pea shooter"), FAshfallDroidThreat::Estimate(Tank, Pea).Tier == EAshfallThreatTier::Danger);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalSavedPrefabs, "Ashfall.Combat.CombatBalance.SavedPrefabsAreNormalForTheStarterAndEasyForTheRifleColonist")
{
	FBalColonist Col;
	FAshfallCharacterModel& Character = Col.C();
	FAshfallCraftingModel Model(Data(), City().Items, *Col.Pack, [] { return true; });
	auto Player = [&](const TCHAR* Weapon)
	{
		FAshfallPlayerProfile P;
		P.Stats = Model.GetLoadout(Weapon)->WithCharacter(&Character);
		P.Health = Character.Stat(TEXT("health"));
		P.Level = Character.Level();
		P.NanoRegenDelay = .6f;
		P.Mitigate = [&Character](float X) { return FAshfallPlayerDamage::ComputePhysicalDamage(&Character, X); };
		return P;
	};
	const TCHAR* Names[] = { TEXT("FeralWorkerDroid"), TEXT("FeralScrapDrone"), TEXT("FeralGunnerDroid"), TEXT("FeralLancerDrone") };
	const FAshfallPlayerProfile Starter = Player(TEXT("weapon_scrap_pistol"));
	for (const TCHAR* N : Names)
	{
		const TSharedPtr<FJsonObject> Record = BalPrefab(N);
		if (!TestTrue(FString(N) + TEXT(" exported"), Record.IsValid())) continue;
		const FAshfallThreatEstimate E = FAshfallDroidThreat::Estimate(FAshfallDroidProfile::FromRecord(Record), Starter);
		AddInfo(FString::Printf(TEXT("L1 pistol vs %s: %s"), N, *E.ToString()));
		const FString Why = FString::Printf(TEXT("%s for the starting colonist with the scrap pistol: %s"), N, *E.ToString());
		if (FCString::Strcmp(N, TEXT("FeralGunnerDroid")) == 0 || FCString::Strcmp(N, TEXT("FeralLancerDrone")) == 0) TestTrue(Why, E.Tier == EAshfallThreatTier::Normal || E.Tier == EAshfallThreatTier::Danger);
		else if (FCString::Strcmp(N, TEXT("FeralWorkerDroid")) == 0) TestTrue(Why, E.Tier == EAshfallThreatTier::Normal || E.Tier == EAshfallThreatTier::Danger);
		else TestTrue(Why, E.Tier == EAshfallThreatTier::Easy || E.Tier == EAshfallThreatTier::Normal);
	}
	// level 3, rifle, plate carrier
	FString Reason;
	{ const bool bGranted = Character.GrantExperience(200, Reason); TestTrue(TEXT("experience: ") + Reason, bGranted); }
	TestEqual(TEXT("level 3"), Character.Level(), 3);
	if (!Character.Equipped(TEXT("armour_chest")).IsNone()) BalUnequip(*this, Character, TEXT("armour_chest"));
	BalTrain(*this, Character);
	BalGrant(*this, Character, TEXT("warden_plate_carrier"), TEXT("armour_chest"));
	TestTrue(TEXT("carrier worn"), Character.Equipped(TEXT("armour_chest")) == FName(TEXT("warden_plate_carrier")));
	const FAshfallPlayerProfile Strong = Player(TEXT("weapon_field_rifle"));
	for (const TCHAR* N : Names)
	{
		const TSharedPtr<FJsonObject> Record = BalPrefab(N);
		if (!Record.IsValid()) continue;
		const FAshfallThreatEstimate E = FAshfallDroidThreat::Estimate(FAshfallDroidProfile::FromRecord(Record), Strong);
		AddInfo(FString::Printf(TEXT("L3 rifle+carrier vs %s: %s"), N, *E.ToString()));
		const FString Why = FString::Printf(TEXT("%s for the level-3 rifle colonist in a plate carrier: %s"), N, *E.ToString());
		if (FCString::Strcmp(N, TEXT("FeralGunnerDroid")) == 0 || FCString::Strcmp(N, TEXT("FeralWorkerDroid")) == 0) TestTrue(Why, E.Tier == EAshfallThreatTier::Easy || E.Tier == EAshfallThreatTier::Normal);
		else TestTrue(Why, E.Tier == EAshfallThreatTier::Easy);
	}
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBalExperience, "Ashfall.Combat.CombatBalance.ExperienceLevelsTheCharacterAndKeepsTheRemainder")
{
	FBalColonist Col;
	FAshfallCharacterModel& Character = Col.C();
	const int32 Per = Character.Data().ExperiencePerLevel, A0 = Character.AttributePoints(), S0 = Character.SkillPoints();
	FString R;
	{ const bool bGranted = Character.GrantExperience(Per - 1, R); TestTrue(TEXT("grant: ") + R, bGranted); }
	TestEqual(TEXT("level 1"), Character.Level(), 1);
	TestEqual(TEXT("experience"), Character.Experience(), Per - 1);
	{ const bool bGranted = Character.GrantExperience(FAshfallDroidThreat::AwardFor(12, EAshfallThreatTier::Danger), R); TestTrue(TEXT("grant danger: ") + R, bGranted); }
	TestEqual(TEXT("level 2"), Character.Level(), 2);
	TestEqual(TEXT("remainder 20"), Character.Experience(), 20);
	TestEqual(TEXT("attribute points"), Character.AttributePoints(), A0 + Character.Data().AttributePointsPerLevel);
	TestEqual(TEXT("skill points"), Character.SkillPoints(), S0 + Character.Data().SkillPointsPerLevel);
	return true;
}

// ================================================================== BermsCombatProgressionTests
namespace AshfallCombatBalanceTests
{
	/** C# CreateUnarmouredCharacter. */
	TUniquePtr<FBalColonist> BalUnarmoured(FAutomationTestBase& Test)
	{
		TUniquePtr<FBalColonist> Col = MakeUnique<FBalColonist>();
		BalTrain(Test, Col->C());
		if (!Col->C().Equipped(FAshfallBermsBallistics::ChestArmourSlot).IsNone()) BalUnequip(Test, Col->C(), FAshfallBermsBallistics::ChestArmourSlot);
		return Col;
	}
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsExposed, "Ashfall.Combat.BermsCombatProgression.ExposedUnarmouredTakesBallisticExposureMultiplierWhileMeleeStaysUnchanged")
{
	TUniquePtr<FBalColonist> Col = BalUnarmoured(*this);
	const FAshfallCharacterModel* C = Col->Character.Get();
	TestFalse(TEXT("no chest armour"), FAshfallBermsBallistics::HasChestArmour(C));
	TestTrue(TEXT("exposed"), FAshfallBermsBallistics::IsExposedToRanged(C));
	const float GunBolt = FAshfallBermsBallistics::GunnerBoltDamage;
	const float BaseRes = FMath::Clamp(C->Stat(TEXT("physicalResistance")), 0.f, 1.f);
	const float BaseArmour = FMath::Max(0.f, C->Stat(TEXT("armour")));
	const float ExpectedMelee = FMath::Max(0.f, GunBolt * (1.f - BaseRes) - BaseArmour * C->Data().ArmourAbsorptionPerPoint);
	const float MeleeDmg = FAshfallPlayerDamage::ComputePhysicalDamage(C, GunBolt);
	const float RangedDmg = FAshfallBermsBallistics::ComputeRangedPhysicalDamage(C, GunBolt);
	TestTrue(TEXT("melee"), BalNear(MeleeDmg, ExpectedMelee, 1e-4));
	TestTrue(TEXT("ranged"), BalNear(RangedDmg, FAshfallPlayerDamage::ComputePhysicalDamage(C, GunBolt * FAshfallBermsBallistics::ExposedRangedMultiplier), 1e-4));
	TestTrue(TEXT("unarmoured exposed ranged hit applies 1.35x multiplier"), BalNear(RangedDmg, MeleeDmg * FAshfallBermsBallistics::ExposedRangedMultiplier, 1e-3));
	TestTrue(TEXT("ComputeRangedDamage"), BalNear(FAshfallPlayerDamage::ComputeRangedDamage(C, GunBolt), RangedDmg, 1e-4));
	TestTrue(TEXT("0"), FAshfallBermsBallistics::ComputeRangedPhysicalDamage(C, 0.f) == 0.f);
	TestTrue(TEXT("NaN"), FAshfallBermsBallistics::ComputeRangedPhysicalDamage(C, BalNaN) == 0.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsVest, "Ashfall.Combat.BermsCombatProgression.FieldVestAndWardenPlateCarrierRemoveExposureAndScaleProtection")
{
	TUniquePtr<FBalColonist> Col = BalUnarmoured(*this);
	FAshfallCharacterModel& C = Col->C();
	const float Bolt = FAshfallBermsBallistics::GunnerBoltDamage;
	const float ExposedDmg = FAshfallBermsBallistics::ComputeRangedPhysicalDamage(&C, Bolt);
	// Stage 1: bare-minimum chest rig (field_vest)
	BalGrant(*this, C, TEXT("field_vest"), FAshfallBermsBallistics::ChestArmourSlot);
	TestTrue(TEXT("chest armour"), FAshfallBermsBallistics::HasChestArmour(&C));
	TestFalse(TEXT("not exposed"), FAshfallBermsBallistics::IsExposedToRanged(&C));
	const float VestDmg = FAshfallBermsBallistics::ComputeRangedPhysicalDamage(&C, Bolt);
	TestTrue(TEXT("field_vest removes 1.35x exposure and mitigates incoming bolt damage"), VestDmg < Bolt);
	TestTrue(TEXT("substantial survivability step over unarmoured"), VestDmg < ExposedDmg * .65f);
	// Stage 2: upgraded chest armour (warden_plate_carrier)
	BalUnequip(*this, C, FAshfallBermsBallistics::ChestArmourSlot);
	BalGrant(*this, C, TEXT("warden_plate_carrier"), FAshfallBermsBallistics::ChestArmourSlot);
	TestTrue(TEXT("chest armour again"), FAshfallBermsBallistics::HasChestArmour(&C));
	const float CarrierDmg = FAshfallBermsBallistics::ComputeRangedPhysicalDamage(&C, Bolt);
	TestTrue(TEXT("warden_plate_carrier absorbs more ranged damage than field_vest"), CarrierDmg < VestDmg);
	TestTrue(TEXT("carrier halves the exposed hit"), CarrierDmg < ExposedDmg * .5f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsBands, "Ashfall.Combat.BermsCombatProgression.BandThresholdsAndOneTimeUnarmouredBand2Warning")
{
	TUniquePtr<FBalColonist> Col = BalUnarmoured(*this);
	FAshfallCharacterModel& C = Col->C();
	TestEqual(TEXT("0"), FAshfallBermsBallistics::ThreatBandForX(0.f), 0);
	TestEqual(TEXT("-100"), FAshfallBermsBallistics::ThreatBandForX(-100.f), 1);
	TestEqual(TEXT("-220"), FAshfallBermsBallistics::ThreatBandForX(-220.f), 2);
	TestEqual(TEXT("-350"), FAshfallBermsBallistics::ThreatBandForX(-350.f), 3);
	TestFalse(TEXT("Band 1 does not trigger Band 2 warning"), FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(-100.f, &C, false));
	TestTrue(TEXT("band 2 edge"), FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(FAshfallBermsBallistics::Band2StartX, &C, false));
	TestFalse(TEXT("one-time warning only"), FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(-200.f, &C, true));
	BalGrant(*this, C, TEXT("field_vest"), FAshfallBermsBallistics::ChestArmourSlot);
	TestFalse(TEXT("wearing chest armour suppresses warning"), FAshfallBermsBallistics::ShouldWarnUnarmouredBand2(-200.f, &C, false));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsAmmo, "Ashfall.Combat.BermsCombatProgression.AmmoCyclingAndGracefulFallbackBehaveDeterministically")
{
	TestTrue(TEXT("standard id"), FAshfallBermsBallistics::ItemIdFor(EAshfallRifleAmmo::Standard) == FName(TEXT("ammo_rifle_standard")));
	TestTrue(TEXT("ap id"), FAshfallBermsBallistics::ItemIdFor(EAshfallRifleAmmo::AP) == FName(TEXT("ammo_rifle_ap")));
	TestTrue(TEXT("emp id"), FAshfallBermsBallistics::ItemIdFor(EAshfallRifleAmmo::EMP) == FName(TEXT("ammo_rifle_emp")));
	// Unstocked cycling steps cleanly through all three kinds
	TestTrue(TEXT("std -> ap"), FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo::Standard) == EAshfallRifleAmmo::AP);
	TestTrue(TEXT("ap -> emp"), FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo::AP) == EAshfallRifleAmmo::EMP);
	TestTrue(TEXT("emp -> std"), FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo::EMP) == EAshfallRifleAmmo::Standard);
	// Stocked cycling skips empty ammo types
	const TMap<FName, int32> PartialStock = { { FName(FAshfallBermsBallistics::AmmoStandardId), 12 }, { FName(FAshfallBermsBallistics::AmmoApId), 0 }, { FName(FAshfallBermsBallistics::AmmoEmpId), 4 } };
	auto Qty = [&PartialStock](FName Id) { const int32* Q = PartialStock.Find(Id); return Q ? *Q : 0; };
	TestTrue(TEXT("std -> emp (skips empty AP)"), FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo::Standard, Qty) == EAshfallRifleAmmo::EMP);
	TestTrue(TEXT("emp -> std"), FAshfallBermsBallistics::NextAmmo(EAshfallRifleAmmo::EMP, Qty) == EAshfallRifleAmmo::Standard);
	// ResolveActiveAmmo falls back to another stocked type if selected is empty
	bool bUsingStock = false;
	const EAshfallRifleAmmo Resolved = FAshfallBermsBallistics::ResolveActiveAmmo(EAshfallRifleAmmo::AP, Qty, bUsingStock);
	TestTrue(TEXT("using stock"), bUsingStock);
	TestTrue(TEXT("resolved standard"), Resolved == EAshfallRifleAmmo::Standard);
	// Graceful fallback when inventory has zero ammo of all types (keeps existing rifle tests green)
	const EAshfallRifleAmmo Fallback = FAshfallBermsBallistics::ResolveActiveAmmo(EAshfallRifleAmmo::AP, [](FName) { return 0; }, bUsingStock);
	TestFalse(TEXT("not using stock"), bUsingStock);
	TestTrue(TEXT("fallback standard"), Fallback == EAshfallRifleAmmo::Standard);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsApEmp, "Ashfall.Combat.BermsCombatProgression.ApAmmoAddsArmourPenetrationAndEmpAmmoStripsDroidArmour")
{
	const float RifleDamage = 27.f, BasePen = 4.f, PlatedArmour = 14.f;
	const float StdHit = FAshfallWeaponBallistics::ArmourReduced(RifleDamage * FAshfallBermsBallistics::DamageScaleFor(EAshfallRifleAmmo::Standard), PlatedArmour,
		BasePen + FAshfallBermsBallistics::ArmourPenBonusFor(EAshfallRifleAmmo::Standard));
	const float ApHit = FAshfallWeaponBallistics::ArmourReduced(RifleDamage * FAshfallBermsBallistics::DamageScaleFor(EAshfallRifleAmmo::AP), PlatedArmour,
		BasePen + FAshfallBermsBallistics::ArmourPenBonusFor(EAshfallRifleAmmo::AP));
	TestTrue(TEXT("AP bonus"), FAshfallBermsBallistics::ArmourPenBonusFor(EAshfallRifleAmmo::AP) > 0.f);
	TestTrue(TEXT("AP rounds punch through Band 2/3 droid armour"), ApHit > StdHit);
	TestTrue(TEXT("EMP strips"), FAshfallBermsBallistics::AppliesEmpStrip(EAshfallRifleAmmo::EMP));
	TestFalse(TEXT("standard does not"), FAshfallBermsBallistics::AppliesEmpStrip(EAshfallRifleAmmo::Standard));
	TestFalse(TEXT("AP does not"), FAshfallBermsBallistics::AppliesEmpStrip(EAshfallRifleAmmo::AP));
	const float Stripped = FAshfallBermsBallistics::ApplyEmpRoundStrip(PlatedArmour, EAshfallRifleAmmo::EMP);
	TestTrue(TEXT("stripped < plated"), Stripped < PlatedArmour);
	TestTrue(TEXT("strip fraction"), BalNear(Stripped, PlatedArmour * (1.f - FAshfallBermsBallistics::EmpRoundStripFraction), 1e-4));
	const float FollowUp = FAshfallWeaponBallistics::ArmourReduced(RifleDamage, Stripped, BasePen);
	TestTrue(TEXT("EMP armour strip increases follow-up damage"), FollowUp > StdHit);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsPistolNano, "Ashfall.Combat.BermsCombatProgression.ScrapPistolStaysNanoOnlyWhileFieldRifleUsesBallisticAmmo")
{
	TestFalse(TEXT("pistol"), FAshfallBermsBallistics::UsesBallisticAmmo(TEXT("weapon_scrap_pistol")));
	TestFalse(TEXT("nano carbine"), FAshfallBermsBallistics::UsesBallisticAmmo(TEXT("weapon_nano_carbine")));
	TestFalse(TEXT("null"), FAshfallBermsBallistics::UsesBallisticAmmo(FString()));
	TestTrue(TEXT("rifle"), FAshfallBermsBallistics::UsesBallisticAmmo(TEXT("weapon_field_rifle")));
	const FString Ap = FAshfallBermsBallistics::FormatAmmoHud(EAshfallRifleAmmo::AP, 18);
	TestTrue(TEXT("AP 18: ") + Ap, Ap.Contains(TEXT("AP"), ESearchCase::CaseSensitive) && Ap.Contains(TEXT("18"), ESearchCase::CaseSensitive));
	const FString Std = FAshfallBermsBallistics::FormatAmmoHud(EAshfallRifleAmmo::Standard, 0);
	TestTrue(TEXT("STD fallback: ") + Std, Std.Contains(TEXT("STD"), ESearchCase::CaseSensitive) && Std.Contains(TEXT("fallback"), ESearchCase::CaseSensitive));
	return true;
}

// ================================================================== NextLevelEnemiesTests
ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatNextArmour, "Ashfall.Combat.NextLevelEnemies.ArmourTakesAFlatAmountAfterPenetrationButNeverEverything")
{
	TestTrue(TEXT("pistol vs Reaper"), BalNear(FAshfallDroidRules::MitigatedDamage(34, 14, 0, .25f), 20.f, 1e-4));
	TestTrue(TEXT("modded rifle vs Reaper: full damage"), BalNear(FAshfallDroidRules::MitigatedDamage(28.35f, 14, 16, .25f), 28.35f, 1e-3));
	TestTrue(TEXT("the floor"), BalNear(FAshfallDroidRules::MitigatedDamage(10, 40, 0, .25f), 2.5f, 1e-4));
	TestTrue(TEXT("penetration beyond the armour changes nothing"), BalNear(FAshfallDroidRules::MitigatedDamage(20, 5, 30, .25f), 20.f, 1e-4));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatNextOutclass, "Ashfall.Combat.NextLevelEnemies.NewDroidPrefabsOutclassTheStarterPistol")
{
	const FAshfallCraftingCatalog& Catalog = Shipped();
	const FAshfallWeaponStats Pistol = BalWeapon(TEXT("weapon_scrap_pistol"))->Stats;
	const FAshfallWeaponStats Rifle = BalWeapon(TEXT("weapon_field_rifle"))->Stats;
	const float BarrelPen = BalBarrelPenetration();
	TestTrue(TEXT("precision barrel penetration (nl1 fix round)"), BarrelPen >= 8.f);
	const TPair<const TCHAR*, int32> Cases[] = { { TEXT("FeralScrapReaper"), 3 }, { TEXT("FeralPostSentinel"), 3 } };
	for (const TPair<const TCHAR*, int32>& Case : Cases)
	{
		const FString File = Case.Key;
		const TSharedPtr<FJsonObject> Record = BalPrefab(Case.Key);
		if (!TestTrue(File + TEXT(" exported"), Record.IsValid())) continue;
		const TSharedPtr<FJsonObject> D = AshfallJson::GetObject(Record, TEXT("feralDroid"));
		const TSharedPtr<FJsonObject> H = AshfallJson::GetObject(Record, TEXT("health"));
		const TSharedPtr<FJsonObject> T = AshfallJson::GetObject(Record, TEXT("droidThreat"));
		const TSharedPtr<FJsonObject> L = AshfallJson::GetObject(Record, TEXT("lootSource"));
		if (!TestTrue(File + TEXT(": threat"), T.IsValid())) continue;
		TestEqual(File + TEXT(": level"), AshfallJson::GetInt(T, TEXT("level")), Case.Value);
		TestTrue(File + TEXT(": experience"), AshfallJson::GetInt(T, TEXT("experience")) >= 50);
		const float Armour = (float)AshfallJson::GetNumber(D, TEXT("armour")), MinFraction = (float)AshfallJson::GetNumber(D, TEXT("armourMinFraction"), .25);
		const float Max = (float)AshfallJson::GetNumber(H, TEXT("max"), 100);
		TestTrue(File + TEXT(": armour"), Armour > 0.f);
		TestTrue(File + TEXT(": vitality"), Max >= 400.f);
		const FString Table = AshfallJson::GetString(L, TEXT("lootTableId"));
		TestTrue(File + TEXT(": loot table"), L.IsValid() && Catalog.LootTables.ContainsByPredicate([&Table](const FAshfallLootTable& X) { return X.Id.Equals(Table, ESearchCase::CaseSensitive); }));
		// one full pistol charge (11 shots) must not come close; a modded rifle burst (12 shots, +12 penetration) must do real work
		const float PistolCharge = FMath::FloorToFloat(Pistol.NanoMax / Pistol.NanoPerShot) * FAshfallDroidRules::MitigatedDamage(Pistol.Damage, Armour, 0, MinFraction);
		const float PerHit = FAshfallDroidRules::MitigatedDamage(Rifle.Damage * 1.05f, Armour, Rifle.ArmourPenetration + BarrelPen, MinFraction);
		const float RifleBurst = FMath::FloorToFloat(Rifle.NanoMax / Rifle.NanoPerShot) * PerHit;
		TestTrue(File + TEXT(": a pistol charge is well under its vitality"), PistolCharge < Max * .6f);
		TestTrue(File + TEXT(": the rifle gets through the armour"), RifleBurst > PistolCharge * 1.3f);
		// nl1 targets: a Reaper in about 15-20 modded-rifle hits, a Sentinel in about 20
		const float HitsToKill = Max / PerHit;
		TestTrue(FString::Printf(TEXT("%s: modded rifle hits to kill %.1f"), *File, HitsToKill), HitsToKill >= 13 && HitsToKill <= 22);
		TestTrue(File + TEXT(": idle throttle beyond aggro"), AshfallJson::GetNumber(D, TEXT("idleThrottleDistance")) > AshfallJson::GetNumber(D, TEXT("aggroRadius")) * 1.5);
		const int32 Kind = AshfallJson::GetInt(D, TEXT("kind"));
		auto Has = [&D](const TCHAR* Field) { return AshfallJson::GetObject(D, Field).IsValid(); };
		if (Kind == (int32)EAshfallDroidKind::Walker)
		{
			TestTrue(File + TEXT(": clips"), Has(TEXT("idle")) && Has(TEXT("walk")) && Has(TEXT("run")) && Has(TEXT("attack")) && Has(TEXT("hit")) && Has(TEXT("death")));
			TestEqual(File + TEXT(": melee"), AshfallJson::GetInt(D, TEXT("attackMode")), (int32)EAshfallDroidAttack::Melee);
		}
		if (Kind == (int32)EAshfallDroidKind::Wheeled)
		{
			TestTrue(File + TEXT(": wheel"), Has(TEXT("wheel")));
			TestEqual(File + TEXT(": ranged"), AshfallJson::GetInt(D, TEXT("attackMode")), (int32)EAshfallDroidAttack::Ranged);
			TestTrue(File + TEXT(": muzzle and aim laser"), Has(TEXT("muzzle")) && Has(TEXT("aimLaser")));
			const double BoltSpeed = AshfallJson::GetNumber(D, TEXT("boltSpeed"));
			TestTrue(File + TEXT(": bolt speed"), BoltSpeed >= 20 && BoltSpeed <= 50);
		}
	}
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatNextThreatLevels, "Ashfall.Combat.NextLevelEnemies.EveryDroidPrefabCarriesAThreatLevel")
{
	for (const TCHAR* File : { TEXT("FeralWorkerDroid"), TEXT("FeralScrapDrone"), TEXT("FeralGunnerDroid"), TEXT("FeralLancerDrone"), TEXT("FeralDepotForeman") })
	{
		const TSharedPtr<FJsonObject> Record = BalPrefab(File);
		if (!Record.IsValid()) continue;
		const TSharedPtr<FJsonObject> T = AshfallJson::GetObject(Record, TEXT("droidThreat"));
		if (!TestTrue(FString(File) + TEXT(": DroidThreat installed"), T.IsValid())) continue;
		const int32 Level = AshfallJson::GetInt(T, TEXT("level"));
		TestTrue(FString(File) + TEXT(": level 1..3"), Level >= 1 && Level <= 3);
	}
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatNextLootItems, "Ashfall.Combat.NextLevelEnemies.NewLootItemsAreRareTradeExcludedPartsWithIcons")
{
	for (const TCHAR* Id : { TEXT("reaper_blade"), TEXT("sentinel_optic") })
	{
		const FAshfallItemSpec* Item = City().Items.FindByPredicate([Id](const FAshfallItemSpec& X) { return X.Id == FName(Id); });
		if (!TestNotNull(FString(Id) + TEXT(" in the catalog"), Item)) continue;
		// rare parts are trade-excluded by the catalog rules (ShopSellTests): crafting rewards, not credits
		TestTrue(FString(Id) + TEXT(": trade-excluded part"), Item->bExcludeFromTrade && Item->PartsPrice == 0 && !FAshfallShopModel::BuysAsSalvage(Item));
		TestTrue(FString(Id) + TEXT(": rare"), Item->Rarity == EAshfallItemRarity::Rare);
		TestTrue(FString(Id) + TEXT(": icon"), Item->Icon.EndsWith(TEXT("-icon"), ESearchCase::CaseSensitive));
	}
	return true;
}

// ================================================================== PlaytestWorldCombatTests
ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatPlaytestLunge, "Ashfall.Combat.PlaytestWorldCombat.ReaperLungeThroughArmour")
{
	const TSharedPtr<FJsonObject> Reaper = BalPart(TEXT("FeralScrapReaper"), TEXT("feralDroid"));
	if (!TestTrue(TEXT("Reaper exported"), Reaper.IsValid())) return false;
	// FeralDroid defaults: lunge false, lungeDamage 70 (a field the export leaves out keeps its C# default)
	const float LungeDamage = (float)AshfallJson::GetNumber(Reaper, TEXT("lungeDamage"), 70);
	const float StrikeDamage = (float)AshfallJson::GetNumber(Reaper, TEXT("strikeDamage"));
	TestTrue(TEXT("WorldCombatPass20261123 install turns the Reaper's lunge on"), AshfallJson::GetBool(Reaper, TEXT("lunge"), false));
	TestTrue(TEXT("lunge 70"), BalNear(LungeDamage, 70, .01));
	TestTrue(TEXT("strike 30"), BalNear(StrikeDamage, 30, .01));
	for (const TCHAR* N : { TEXT("FeralWorkerDroid"), TEXT("FeralScrapDrone"), TEXT("FeralGunnerDroid"), TEXT("FeralLancerDrone"), TEXT("FeralPostSentinel"), TEXT("FeralDepotForeman") })
	{
		TestFalse(FString(N) + TEXT(" keeps no lunge"), AshfallJson::GetBool(BalPart(N, TEXT("feralDroid")), TEXT("lunge"), false));
	}
	FBalColonist Col;
	FAshfallCharacterModel& Character = Col.C();
	for (const TCHAR* Slot : { TEXT("armour_chest"), TEXT("armour_head"), TEXT("armour_arms"), TEXT("armour_hands"), TEXT("armour_legs"), TEXT("armour_feet") })
	{
		if (!Character.Equipped(Slot).IsNone()) BalUnequip(*this, Character, Slot);
	}
	const float Health = Character.Stat(TEXT("health"));
	const float Bare = FAshfallPlayerDamage::ComputePhysicalDamage(&Character, LungeDamage);
	TestTrue(TEXT("bare"), BalNear(Bare, BalExpected(Character, LungeDamage), 1e-3));
	TestTrue(TEXT("two lunges put an unarmoured colonist down"), Bare * 2 >= Health);
	TestTrue(TEXT("one lunge does not"), Bare < Health);
	BalTrain(*this, Character);
	BalGrant(*this, Character, TEXT("field_vest"), TEXT("armour_chest"));
	const float Vest = FAshfallPlayerDamage::ComputePhysicalDamage(&Character, LungeDamage);
	TestTrue(TEXT("vest"), BalNear(Vest, BalExpected(Character, LungeDamage), 1e-3));
	TestTrue(TEXT("vest < bare"), Vest < Bare);
	// the full basic kit of the next-level fixture: carrier, helmet, arm guards, gloves, leggings, boots
	BalUnequip(*this, Character, TEXT("armour_chest"));
	FString Reason;
	{ const bool bGranted = Character.GrantExperience(200, Reason); TestTrue(TEXT("level 3 (as CombatBalanceTests equips the carrier): ") + Reason, bGranted); }
	BalGrant(*this, Character, TEXT("warden_plate_carrier"), TEXT("armour_chest"));
	TArray<FString> Worn = { TEXT("warden_plate_carrier") };
	const TPair<const TCHAR*, const TCHAR*> Kit[] = { { TEXT("field_helmet"), TEXT("armour_head") }, { TEXT("field_armguards"), TEXT("armour_arms") },
		{ TEXT("field_gloves"), TEXT("armour_hands") }, { TEXT("field_leggings"), TEXT("armour_legs") }, { TEXT("field_boots"), TEXT("armour_feet") } };
	for (const TPair<const TCHAR*, const TCHAR*>& Piece : Kit)
	{
		if (Character.TryGrantEquipped(FName(Piece.Key), Piece.Value, Reason)) Worn.Add(Piece.Key);
		else AddInfo(FString::Printf(TEXT("%s not worn: %s"), Piece.Key, *Reason));
	}
	const float KitDmg = FAshfallPlayerDamage::ComputePhysicalDamage(&Character, LungeDamage);
	TestTrue(TEXT("kit"), BalNear(KitDmg, BalExpected(Character, LungeDamage), 1e-3));
	TestTrue(TEXT("kit < vest"), KitDmg < Vest);
	TestTrue(TEXT("the kit takes off the flat share, not more"), KitDmg > LungeDamage * Character.Data().ArmourMinFraction);
	const float Strike = FAshfallPlayerDamage::ComputePhysicalDamage(&Character, StrikeDamage);
	TestTrue(TEXT("a lunge is the big hit"), KitDmg > Strike * 2);
	AddInfo(FString::Printf(TEXT("Reaper lunge %.0f: bare %.1f, field vest %.1f, kit (%s) %.1f; strike %.0f on the kit %.1f; vitality %.0f"),
		LungeDamage, Bare, Vest, *FString::Join(Worn, TEXT(", ")), KitDmg, StrikeDamage, Strike, Health));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatPlaytestLungeReach, "Ashfall.Combat.PlaytestWorldCombat.LungeReachAndReadiness")
{
	const FVector Fwd(0, 0, 1), O = FVector::ZeroVector;
	TestTrue(TEXT("straight ahead in reach"), FAshfallDroidRules::LungeReaches(O, Fwd, FVector(0, 0, 1.2f), 1.5f, 70));
	TestFalse(TEXT("beyond the radius"), FAshfallDroidRules::LungeReaches(O, Fwd, FVector(0, 0, 1.8f), 1.5f, 70));
	TestFalse(TEXT("beside and behind the line"), FAshfallDroidRules::LungeReaches(O, Fwd, FVector(1.3f, 0, -.3f), 1.5f, 70));
	// a sideways dodge (about 3 m) off the committed line leaves the dash passing by: closest approach is 3 m
	FVector PlayerPos(3, 0, 5);
	bool bHit = false;
	for (float T = 0; T <= 6; T += .25f) bHit |= FAshfallDroidRules::LungeReaches(Fwd * T, Fwd, PlayerPos, 1.5f, 70);
	TestFalse(TEXT("a 3 m sidestep beats the dash"), bHit);
	PlayerPos = FVector(0, 0, 5);
	bHit = false;
	for (float T = 0; T <= 6; T += .25f) bHit |= FAshfallDroidRules::LungeReaches(Fwd * T, Fwd, PlayerPos, 1.5f, 70);
	TestTrue(TEXT("standing on the line is hit"), bHit);
	TestTrue(TEXT("ready"), FAshfallDroidRules::LungeReady(10, 0, 0, 1.5f, 6, 4, 7));
	TestFalse(TEXT("cooldown"), FAshfallDroidRules::LungeReady(10, 11, 0, 1.5f, 6, 4, 7));
	TestFalse(TEXT("another droid lunged just now"), FAshfallDroidRules::LungeReady(10, 0, 9, 1.5f, 6, 4, 7));
	TestFalse(TEXT("too close: it strikes instead"), FAshfallDroidRules::LungeReady(10, 0, 0, 1.5f, 3, 4, 7));
	TestFalse(TEXT("too far"), FAshfallDroidRules::LungeReady(10, 0, 0, 1.5f, 8, 4, 7));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatPlaytestReform, "Ashfall.Combat.PlaytestWorldCombat.PrimerEncountersReformAfterThePrimer_ReformRule")
{
	TestTrue(TEXT("two minutes after the clear, 35 m away for 20 s"), FAshfallEncounterRules::ShouldReform(120, 121, true, 20, 20));
	TestFalse(TEXT("not yet away long enough"), FAshfallEncounterRules::ShouldReform(120, 121, true, 19, 20));
	TestFalse(TEXT("not yet two minutes"), FAshfallEncounterRules::ShouldReform(120, 100, true, 30, 20));
	TestFalse(TEXT("the player is close"), FAshfallEncounterRules::ShouldReform(120, 200, false, 0, 20));
	return true;
}

// ================================================================== GameplayV2FixesTests (combat rules)
ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatV2Eviction, "Ashfall.Combat.GameplayV2Fixes.CachesPersistAndTheCapRetiresTheOldestNonRareFirst_EvictionOrder")
{
	const TArray<TPair<float, bool>> Caches = { { 10.f, false }, { 5.f, true }, { 20.f, false }, { 1.f, false }, { 30.f, false } };
	TestTrue(TEXT("keep 5: none"), FAshfallSalvageCacheRules::EvictionOrder(Caches, 5).Num() == 0);
	TestTrue(TEXT("oldest first"), FAshfallSalvageCacheRules::EvictionOrder(Caches, 3) == TArray<int32>({ 3, 0 }));
	TestTrue(TEXT("rare parts last"), FAshfallSalvageCacheRules::EvictionOrder(Caches, 1) == TArray<int32>({ 3, 0, 2, 4 }));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatV2Reform, "Ashfall.Combat.GameplayV2Fixes.NestsReformOnlyAfterTimeAndAnAwayStreak")
{
	TestFalse(TEXT("too soon"), FAshfallEncounterRules::ShouldReform(240, 239, true, 999, 45));
	TestFalse(TEXT("player near"), FAshfallEncounterRules::ShouldReform(240, 300, false, 999, 45));
	TestFalse(TEXT("not away long enough"), FAshfallEncounterRules::ShouldReform(240, 300, true, 30, 45));
	TestTrue(TEXT("reforms"), FAshfallEncounterRules::ShouldReform(240, 300, true, 45, 45));
	TestFalse(TEXT("respawn off"), FAshfallEncounterRules::ShouldReform(0, 999, true, 999, 0));
	TestTrue(TEXT("away 0 keeps the old rule"), FAshfallEncounterRules::ShouldReform(120, 121, true, .01f, 0));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_EnemyConAndSnare, "Ashfall.Combat.CombatBalance.EnemyConColorsAndSnareConstants")
{
	TestTrue(TEXT("grey when 2+ levels below"), FAshfallDroidThreat::ConFor(1, 3) == EAshfallEnemyCon::Grey);
	TestTrue(TEXT("grey when 1 level below and trivial threat"), FAshfallDroidThreat::ConFor(2, 3, 0.01f) == EAshfallEnemyCon::Grey);
	TestTrue(TEXT("green at same level"), FAshfallDroidThreat::ConFor(2, 2, 0.1f) == EAshfallEnemyCon::Green);
	TestTrue(TEXT("orange at +1 level"), FAshfallDroidThreat::ConFor(2, 1, 0.15f) == EAshfallEnemyCon::Orange);
	TestTrue(TEXT("red at +2 levels"), FAshfallDroidThreat::ConFor(3, 1, 0.2f) == EAshfallEnemyCon::Red);
	TestTrue(TEXT("snare slows and lasts"), FAshfallCombatVerbs::SnareDuration > 0.f && FAshfallCombatVerbs::SnareSpeedScale > 0.f && FAshfallCombatVerbs::SnareSpeedScale < 1.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_CombatBermsWorkerBruiserBalance, "Ashfall.Combat.BermsCombatProgression.WorkerBruiserStatsAndUnchangedGunner")
{
	const TSharedPtr<FJsonObject> Worker = BalPrefab(TEXT("FeralWorkerDroid"));
	if (!TestTrue(TEXT("FeralWorkerDroid exported"), Worker.IsValid())) return false;
	const TSharedPtr<FJsonObject> WorkerHealth = AshfallJson::GetObject(Worker, TEXT("health"));
	const TSharedPtr<FJsonObject> WorkerDroid = AshfallJson::GetObject(Worker, TEXT("feralDroid"));
	const double WorkerChase = AshfallJson::GetNumber(WorkerDroid, TEXT("chaseSpeed"));
	TestTrue(TEXT("worker health >= 150"), AshfallJson::GetNumber(WorkerHealth, TEXT("max")) >= 150.0);
	TestTrue(TEXT("worker armour >= 2"), AshfallJson::GetNumber(WorkerDroid, TEXT("armour")) >= 2.0);
	TestTrue(TEXT("worker stagger threshold >= 80"), AshfallJson::GetNumber(WorkerDroid, TEXT("staggerThreshold")) >= 80.0);
	TestTrue(TEXT("worker chase speed >= 3.4"), WorkerChase >= 3.4);
	TestTrue(TEXT("worker strike damage >= 15"), AshfallJson::GetNumber(WorkerDroid, TEXT("strikeDamage")) >= 15.0);
	TestTrue(TEXT("snared worker slower than aim-walk"), WorkerChase * FAshfallCombatVerbs::SnareSpeedScale < 2.1);

	const TSharedPtr<FJsonObject> Gunner = BalPrefab(TEXT("FeralGunnerDroid"));
	if (!TestTrue(TEXT("FeralGunnerDroid exported"), Gunner.IsValid())) return false;
	const TSharedPtr<FJsonObject> GunnerHealth = AshfallJson::GetObject(Gunner, TEXT("health"));
	const TSharedPtr<FJsonObject> GunnerDroid = AshfallJson::GetObject(Gunner, TEXT("feralDroid"));
	TestTrue(TEXT("gunner health unchanged at 150"), BalNear(AshfallJson::GetNumber(GunnerHealth, TEXT("max")), 150.0, 1e-3));
	TestTrue(TEXT("gunner bolt unchanged at 17"), BalNear(AshfallJson::GetNumber(GunnerDroid, TEXT("boltDamage")), 17.0, 1e-3));
	TestTrue(TEXT("GunnerBoltDamage constant unchanged at 17"), BalNear(FAshfallBermsBallistics::GunnerBoltDamage, 17.f, 1e-4));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_NanoWarmupCastAndState, "Ashfall.Combat.CombatBalance.NanoWarmupCastTimesAndState")
{
	const float SnareT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_snare"));
	const float EmpT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("emp_pulse"));
	const float SurgeT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_overcharge"));
	const float ShieldT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_aegis"));
	const float MendT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_mend"));
	const float RepairT = FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_repair"));
	TestTrue(TEXT("all 6 nanos have positive warmup times"),
		SnareT > 0.f && EmpT > 0.f && SurgeT > 0.f && ShieldT > 0.f && MendT > 0.f && RepairT > 0.f);
	TestTrue(TEXT("distinct cast times across nanos"), !BalNear(SnareT, EmpT, 1e-3) && !BalNear(EmpT, SurgeT, 1e-3) && !BalNear(MendT, RepairT, 1e-3));
	TestTrue(TEXT("unknown program returns 0 cast time"), BalNear(FAshfallCombatVerbs::NanoCastSeconds(TEXT("unknown_prog")), 0.f, 1e-5));
	TestTrue(TEXT("higher cpu speed shortens cast time"), FAshfallCombatVerbs::NanoCastSeconds(TEXT("emp_pulse"), 2.f) < EmpT);
	TestTrue(TEXT("cast time respects minimum floor"), FAshfallCombatVerbs::NanoCastSeconds(TEXT("nano_overcharge"), 100.f) >= FAshfallCombatVerbs::MinNanoCastSeconds);

	FAshfallNanoCastState Cast;
	TestFalse(TEXT("idle initially"), Cast.Active() || Cast.IsCasting(0.f) || Cast.IsReadyToComplete(0.f));
	Cast.Start(TEXT("nano_snare"), 10.f, SnareT);
	TestTrue(TEXT("active and casting right after start"), Cast.Active() && Cast.IsCasting(10.f) && !Cast.IsReadyToComplete(10.f));
	const float MidTime = 10.f + SnareT * 0.5f;
	TestTrue(TEXT("midpoint progress ~0.5"), BalNear(Cast.Progress(MidTime), 0.5f, 1e-3));
	TestTrue(TEXT("remaining decreases"), Cast.Remaining(MidTime) < SnareT && Cast.Remaining(MidTime) > 0.f);
	TestTrue(TEXT("ready to complete at end time"), Cast.IsReadyToComplete(10.f + SnareT) && !Cast.IsCasting(10.f + SnareT));
	TestTrue(TEXT("progress clamped to 1 at end"), BalNear(Cast.Progress(10.f + SnareT + 0.2f), 1.f, 1e-4));
	Cast.Reset();
	TestFalse(TEXT("reset clears cast state"), Cast.Active() || Cast.IsCasting(10.f) || Cast.IsReadyToComplete(10.f));
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_WeaponSkillScaling, "Ashfall.Combat.CombatBalance.WeaponSkillScalesDamageCritAndArmourPenetration")
{
	FBalColonist Col;
	FAshfallCharacterModel& Character = Col.C();
	FAshfallCraftingModel Model(Data(), City().Items, *Col.Pack, [] { return true; });
	const FAshfallWeaponStats BaseStats = Model.GetLoadout(TEXT("weapon_scrap_pistol"))->WithCharacter(&Character);
	FString Reason;
	TestTrue(TEXT("grant xp"), Character.GrantExperience(200, Reason));
	int32 Trained = 0;
	while (Character.TryRaiseSkill(TEXT("pistol"), Reason)) ++Trained;
	TestTrue(TEXT("pistol trained"), Trained > 0);
	const FAshfallWeaponStats ScaledStats = Model.GetLoadout(TEXT("weapon_scrap_pistol"))->WithCharacter(&Character);
	TestTrue(TEXT("pistol skill boosts damage"), ScaledStats.Damage > BaseStats.Damage);
	TestTrue(TEXT("pistol skill boosts crit"), ScaledStats.CriticalChance > BaseStats.CriticalChance);
	TestTrue(TEXT("pistol skill boosts armour pen"), ScaledStats.ArmourPenetration > BaseStats.ArmourPenetration);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_DroidVisionAndStealth, "Ashfall.Combat.CombatBalance.DroidVisionConeAndStealthCrouchDetection")
{
	const float Base = 20.f;
	const float StandZero = FAshfallDroidRules::EffectiveSightRadius(Base, false, 0.f);
	const float CrouchZero = FAshfallDroidRules::EffectiveSightRadius(Base, true, 0.f);
	const float CrouchStealth = FAshfallDroidRules::EffectiveSightRadius(Base, true, 50.f);
	TestTrue(TEXT("stand full radius"), BalNear(StandZero, 20.f, 1e-4));
	TestTrue(TEXT("crouch shrinks sight"), CrouchZero < StandZero);
	TestTrue(TEXT("stealth skill shrinks further"), CrouchStealth < CrouchZero);
	// Forward cone detects while behind outside rear proximity returns 0
	TestTrue(TEXT("front detects"), FAshfallDroidRules::DetectionRate(12.f, StandZero, 20.f) > 0.f);
	TestEqual(TEXT("behind outside rear radius undetected"), FAshfallDroidRules::DetectionRate(12.f, StandZero, 140.f), 0.f);
	TestTrue(TEXT("behind inside rear proximity detects"), FAshfallDroidRules::DetectionRate(4.5f, StandZero, 140.f) > 0.f);
	return true;
}

ASHFALL_COMBAT_BALANCE_TEST(FAshfallCombatTest_TacticalApproaches, "Ashfall.Combat.Tactical.HijackSabotageAndReconRules")
{
	TestFalse(TEXT("organic beasts cannot be hijacked"), FAshfallTacticalRules::CanHijack(true, 1, true));
	TestFalse(TEXT("dead droids cannot be hijacked"), FAshfallTacticalRules::CanHijack(false, 1, false));
	TestTrue(TEXT("lv1..3 droids can be hijacked"), FAshfallTacticalRules::CanHijack(false, 1, true) && FAshfallTacticalRules::CanHijack(false, 3, true));
	TestTrue(TEXT("nanotech expands hijack range"), FAshfallTacticalRules::HijackRange(60.f) > FAshfallTacticalRules::HijackRange(10.f));
	const float StealthLv1 = FAshfallTacticalRules::HijackDuration(40.f, true, 1);
	const float CombatLv1 = FAshfallTacticalRules::HijackDuration(40.f, false, 1);
	const float StealthLv3 = FAshfallTacticalRules::HijackDuration(40.f, true, 3);
	TestTrue(TEXT("unalerted hack lasts longer than mid-combat hack"), StealthLv1 > CombatLv1);
	TestTrue(TEXT("lv1 hack lasts longer than lv3 heavy hack"), StealthLv1 > StealthLv3);
	TestTrue(TEXT("engineering scales breach charge damage"), FAshfallTacticalRules::SabotageDamage(60.f) > FAshfallTacticalRules::SabotageDamage(10.f));
	TestTrue(TEXT("spot range grows with sensor and drone"),
		FAshfallTacticalRules::SpotRange(false, false) < FAshfallTacticalRules::SpotRange(false, true)
		&& FAshfallTacticalRules::SpotRange(false, true) < FAshfallTacticalRules::SpotRange(true, true));
	return true;
}

#undef ASHFALL_COMBAT_BALANCE_TEST

#endif
