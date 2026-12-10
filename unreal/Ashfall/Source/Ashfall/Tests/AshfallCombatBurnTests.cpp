// Ports of the rules and death/recovery tests of Unity Tests/Editor/BurnZonesTests.cs against Combat/AshfallBurnRules.h.
// The C# Rig (GameSession + PlayerCombat + CraftingSession + Expedition on GameObjects) becomes the models it wires: a pack,
// a colonist, a crafting model and a LootBook(1729); Expedition.OnDowned(Out) becomes FAshfallExpeditionLoss::ApplyDeath with
// the C# defaults (cityEdgeX -58.3, soldScrap false, primer not done: the rig has no BermsTutorial).
// Not ported: EveryRawPartIsHeavyAndProcessesAtBrannsBenchIntoALoopPart, RawPartsActuallyCraft, NoCounterBuysRawBurnSalvage,
// BurnLootTablesOnlyNameRealItems (crafting/merchant catalog data, not burn rules); AnExpeditionRoundTripsAndOlderSavesWakeInWard
// (Expedition save rows), PlateDoesNotStopFire (PlayerCombat.MitigateDamage on a live component), InspectIsOnZAndTakesNoOtherKey
// (input asset), DeathDropRecoveryPersistsAndClearsWhenLooted (dropped-kit SalvageCache actors): world code.
#include "Tests/AshfallTestHelpers.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Combat/AshfallBurnRules.h"
#include "Combat/AshfallBurnSubsystem.h"
#include "Combat/AshfallCombatRules.h"
#include "Game/AshfallLootBook.h"
#include "Tests/AshfallCraftingTestSupport.h"

#define ASHFALL_COMBAT_BURN_TEST(Class, Path) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(Class, Path, AshfallTests::Flags) \
	bool Class::RunTest(const FString& Parameters)

namespace AshfallCombatBurnTests
{
	bool BurnNear(double A, double B, double Tol) { return FMath::Abs(A - B) <= Tol; }
	const FAshfallBurnRules BurnR;
	const float BurnOutX = -150.f, BurnInX = 0.f;

	/** The C# Rig's models. */
	struct FBurnRig
	{
		TUniquePtr<FAshfallShopModel> Pack;
		TUniquePtr<FAshfallCharacterModel> Character;
		TUniquePtr<FAshfallCraftingModel> Model;
		FAshfallLootBook Loot{ 1729 };
		bool bSoldScrap = false;
		FBurnRig()
		{
			Pack = AshfallCraftingTests::NewPack(AshfallCraftingTests::City().Items, AshfallCraftingTests::City().StartingCredits);
			Character = MakeUnique<FAshfallCharacterModel>(AshfallCraftingTests::Chars(), *Pack);
			Model = MakeUnique<FAshfallCraftingModel>(AshfallCraftingTests::Data(), AshfallCraftingTests::City().Items, *Pack, [] { return true; }, FString(), Character.Get());
		}
		FAshfallCharacterModel& C() const { return *Character; }
		void Give(FAutomationTestBase& Test, const TCHAR* Id, int32 N) const
		{
			FString Why;
			const bool bOk = Pack->TryApply({ TPair<FName, int32>(FName(Id), N) }, 0, Why);
			Test.TestTrue(FString::Printf(TEXT("%s: %s"), Id, *Why), bOk);
		}
		/** C# expedition.OnDowned(where); false = C# null. */
		bool Down(float WhereX, FAshfallExpeditionDeath& Death)
		{
			return FAshfallExpeditionLoss::ApplyDeath(WhereX, FAshfallExpeditionLoss::DefaultCityEdgeX, *Pack, Character.Get(), Model.Get(), &Loot, bSoldScrap, false, Death);
		}
	};

	TArray<FName> BurnLostIds(const FAshfallExpeditionDeath& Death)
	{
		TArray<FName> Ids;
		for (const FAshfallItemStack& S : Death.Lost) Ids.Add(S.ItemId);
		return Ids;
	}

	/** Tests/Editor/ArmourTraining.Train. */
	void BurnTrain(FAutomationTestBase& Test, FAshfallCharacterModel& C)
	{
		FString Reason;
		for (int32 I = 0; I < 4 && C.Attribute(TEXT("strength")) < 12; ++I) if (!C.TryRaiseAttribute(TEXT("strength"), Reason)) break;
		for (int32 I = 0; I < 40 && C.Skill(TEXT("armourHandling")) < 30; ++I) if (!C.TryRaiseSkill(TEXT("armourHandling"), Reason)) break;
		Test.TestTrue(TEXT("enough skill points for Armour Handling 30"), C.Skill(TEXT("armourHandling")) >= 30.f);
		Test.TestTrue(TEXT("enough attribute points for Strength 12"), C.Attribute(TEXT("strength")) >= 12.f);
	}

	TArray<FAshfallDoseRing> BurnRings()
	{
		return { { 18, .45f }, { 11, 1.8f }, { 5, 5.5f } };
	}
}

using namespace AshfallCombatBurnTests;   // helper names are file-unique (unity builds)

// ================================================================== rules
ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnHeat, "Ashfall.Combat.BurnZones.HeatFallsOffRisesHurtsAndCools")
{
	TestTrue(TEXT("falloff inner"), FAshfallBurnMath::Falloff(1, 2, 8) == 1.f);
	TestTrue(TEXT("falloff mid"), BurnNear(FAshfallBurnMath::Falloff(5, 2, 8), .5f, 1e-4));
	TestTrue(TEXT("falloff edge"), FAshfallBurnMath::Falloff(8, 2, 8) == 0.f);
	TestTrue(TEXT("rise"), BurnNear(FAshfallBurnMath::StepHeat(0, 1, 1, BurnR), 22, 1e-4));
	TestTrue(TEXT("cool"), BurnNear(FAshfallBurnMath::StepHeat(50, 0, 1, BurnR), 36, 1e-4));
	TestTrue(TEXT("cap"), FAshfallBurnMath::StepHeat(95, 1, 1, BurnR) == 100.f);
	TestTrue(TEXT("the gauge warns before it hurts"), FAshfallBurnMath::HeatDamage(69.9f, BurnR) == 0.f);
	TestTrue(TEXT("70"), BurnNear(FAshfallBurnMath::HeatDamage(70, BurnR), 3, 1e-4));
	TestTrue(TEXT("100"), BurnNear(FAshfallBurnMath::HeatDamage(100, BurnR), 8, 1e-4));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnDose, "Ashfall.Combat.BurnZones.TheContaminationGradientIsThreeBandsAndLowersWhatTreatmentCanReach")
{
	const TArray<FAshfallDoseRing> Rings = BurnRings();
	TestTrue(TEXT("19"), FAshfallBurnMath::DoseRate(Rings, 19) == 0.f);
	TestTrue(TEXT("15"), FAshfallBurnMath::DoseRate(Rings, 15) == .45f);
	TestTrue(TEXT("8"), FAshfallBurnMath::DoseRate(Rings, 8) == 1.8f);
	TestTrue(TEXT("2"), FAshfallBurnMath::DoseRate(Rings, 2) == 5.5f);
	TArray<int32> Bands;
	for (float D : { 19.f, 15.f, 8.f, 2.f }) Bands.Add(FAshfallBurnMath::Band(Rings, D));
	TestTrue(TEXT("bands 0,1,2,3"), Bands == TArray<int32>({ 0, 1, 2, 3 }));
	TestTrue(TEXT("24.9"), FAshfallBurnMath::HealCeiling(24.9f, BurnR) == 1.f);
	TestTrue(TEXT("25"), BurnNear(FAshfallBurnMath::HealCeiling(25, BurnR), .88f, 1e-4));
	TestTrue(TEXT("100"), BurnNear(FAshfallBurnMath::HealCeiling(100, BurnR), .52f, 1e-4));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnCycle, "Ashfall.Combat.BurnZones.JetsAndGasAlwaysTellBeforeTheyGo")
{
	TestTrue(TEXT("off"), FAshfallBurnMath::Cycle(0, 4, 1.4f, 2, 0) == EAshfallBurnCycle::Off);
	TestTrue(TEXT("warn"), FAshfallBurnMath::Cycle(4.1f, 4, 1.4f, 2, 0) == EAshfallBurnCycle::Warn);
	TestTrue(TEXT("on"), FAshfallBurnMath::Cycle(5.5f, 4, 1.4f, 2, 0) == EAshfallBurnCycle::On);
	EAshfallBurnCycle Last = EAshfallBurnCycle::Off;
	for (float T = 0; T < 60; T += .05f)
	{
		const EAshfallBurnCycle Now = FAshfallBurnMath::Cycle(T, 4, 1.4f, 2, 0);
		if (Now == EAshfallBurnCycle::On && Last != EAshfallBurnCycle::On) TestTrue(FString::Printf(TEXT("live without a tell at %g"), T), Last == EAshfallBurnCycle::Warn);
		Last = Now;
	}
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnCondition, "Ashfall.Combat.BurnZones.UnstablePiecesAreRolledPerSortieSoTheyAreInspectedNotMemorised")
{
	TestTrue(TEXT("it never changes while the player looks away"), FAshfallBurnMath::Condition(42, TEXT("c_span"), BurnR) == FAshfallBurnMath::Condition(42, TEXT("c_span"), BurnR));
	int32 Counts[3] = { 0, 0, 0 };
	for (int32 Seed = 0; Seed < 3000; ++Seed) Counts[(int32)FAshfallBurnMath::Condition(Seed, TEXT("c_span"), BurnR)]++;
	TestTrue(TEXT("sound .3"), BurnNear(Counts[0] / 3000.f, .3f, .04f));
	TestTrue(TEXT("weak .4"), BurnNear(Counts[1] / 3000.f, .4f, .04f));
	TestTrue(TEXT("failing .3"), BurnNear(Counts[2] / 3000.f, .3f, .04f));
	int32 Same = 0;
	for (int32 S = 0; S < 1000; ++S) Same += FAshfallBurnMath::Condition(S, TEXT("c_span"), BurnR) == FAshfallBurnMath::Condition(S, TEXT("b_span"), BurnR) ? 1 : 0;
	TestTrue(TEXT("one reading does not give the other away"), Same < 450);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnSpans, "Ashfall.Combat.BurnZones.SpansAndOverheadsDoWhatInspectionSaid")
{
	TestFalse(TEXT("sound holds"), FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Sound, 90, 22, BurnR).IsSet());
	TestFalse(TEXT("weak under the load holds"), FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Weak, 21.9f, 22, BurnR).IsSet());
	const TOptional<float> Weak = FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Weak, 22.1f, 22, BurnR);
	TestTrue(TEXT("weak over the load"), Weak.IsSet() && Weak.GetValue() == BurnR.WeakSpanWarn);
	const TOptional<float> Failing = FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Failing, 0, 22, BurnR);
	TestTrue(TEXT("failing"), Failing.IsSet() && Failing.GetValue() == BurnR.FailingSpanWarn);
	const float SpanMetres = 5, BodyRadius = .3f, Sprint = 6, Gravity = 22, Jump = 1.2f;
	const float Leap = 2 * FMath::Sqrt(2 * Gravity * Jump) / Gravity * Sprint;   // a running jump on the level
	TestTrue(TEXT("a failing span cannot be sprinted or jumped"), BurnR.FailingSpanWarn * Sprint + Leap < SpanMetres - BodyRadius);
	TestTrue(TEXT("nor an overloaded one"), BurnR.WeakSpanWarn * Sprint + Leap < SpanMetres - BodyRadius);
	TestFalse(TEXT("sound overhead"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Sound, 99, 2));
	TestFalse(TEXT("weak overhead early"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Weak, 1.9f, 2));
	TestTrue(TEXT("weak overhead dwell"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Weak, 2, 2));
	TestTrue(TEXT("failing overhead"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Failing, .02f, 2));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnLoad, "Ashfall.Combat.BurnZones.CarriedWeightSlowsFromSeventyPerCent")
{
	TestTrue(TEXT("28/40"), BurnNear(FAshfallBurnMath::LoadSpeed(28, 40, BurnR), 1, 1e-4));
	TestTrue(TEXT("34/40"), BurnNear(FAshfallBurnMath::LoadSpeed(34, 40, BurnR), .89f, 1e-3));
	TestTrue(TEXT("40/40"), BurnNear(FAshfallBurnMath::LoadSpeed(40, 40, BurnR), .78f, 1e-4));
	TestTrue(TEXT("no room"), FAshfallBurnMath::LoadSpeed(10, 0, BurnR) == 1.f);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnRecovery, "Ashfall.Combat.BurnZones.TheBodyOnlyRecoversALittleByItselfOutsideWard")
{
	TestTrue(TEXT("inside the walls"), FAshfallBurnMath::RecoveryCeiling(false, true, false, 1, BurnR) == 1.f);
	TestTrue(TEXT("outside"), FAshfallBurnMath::RecoveryCeiling(true, true, false, 1, BurnR) == .35f);
	TestTrue(TEXT("Ossa's primer on its own ground, no medkits yet"), FAshfallBurnMath::RecoveryCeiling(true, false, true, 1, BurnR) == 1.f);
	TestTrue(TEXT("not out in the bowl"), FAshfallBurnMath::RecoveryCeiling(true, false, false, 1, BurnR) == .35f);
	TestTrue(TEXT("and never past the dose ceiling"), FAshfallBurnMath::RecoveryCeiling(true, false, true, .64f, BurnR) == .64f);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnSegment, "Ashfall.Combat.BurnZones.AShotsLineFindsGasItPassesThrough")
{
	TestTrue(TEXT("3"), BurnNear(FAshfallBurnMath::SegmentDistance(FVector(-10, 1, 0), FVector(10, 1, 0), FVector(2, 1, 3)), 3, 1e-4));
	TestTrue(TEXT("4"), BurnNear(FAshfallBurnMath::SegmentDistance(FVector(-10, 1, 0), FVector(-4, 1, 0), FVector(0, 1, 0)), 4, 1e-4));
	return true;
}

// ================================================================== death, treatment
ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnPackUpgrades, "Ashfall.Combat.BurnZones.UpgradesFittedToTheIssuePackAreLost")
{
	FBurnRig Rig;
	Rig.Give(*this, TEXT("pack_side_pouches"), 1);
	FString Why;
	for (int32 I = 0; I < 4; ++I) if (Rig.C().TryInstallModification(TEXT("storage"), I, FName(TEXT("pack_side_pouches")), Why)) break;
	TestEqual(TEXT("fitted"), Rig.Pack->Quantity(FName(TEXT("pack_side_pouches"))), 0);
	FAshfallExpeditionDeath Death;
	TestTrue(TEXT("downed outside"), Rig.Down(BurnOutX, Death));
	TestTrue(TEXT("pouches lost"), BurnLostIds(Death).Contains(FName(TEXT("pack_side_pouches"))));
	TestTrue(TEXT("issue pack kept"), Rig.C().Equipped(TEXT("storage")) == FName(TEXT("field_backpack")));
	TestFalse(TEXT("no pouches fitted"), Rig.C().Capture().Modifications.ContainsByPredicate([](const FAshfallCharacterModificationEntry& M) { return M.ItemId == FName(TEXT("pack_side_pouches")); }));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnIssueBelt, "Ashfall.Combat.BurnZones.TheIssueBeltAndItsStarterHolsterAndPouchesSurviveADeath")
{
	// 23 Nov 2026: without them the issue pistol could not be drawn again after a knock-down in the primer
	FBurnRig Rig;
	TestTrue(TEXT("webbing belt worn"), Rig.C().Equipped(TEXT("belt")) == FName(TEXT("webbing_belt")));
	FString Reason;
	const bool bGranted = Rig.C().TryGrantModification(TEXT("belt"), 0, FName(TEXT("belt_holster")), Reason);
	TestTrue(TEXT("holster: ") + Reason, bGranted);
	FAshfallExpeditionDeath Death;
	Rig.Down(BurnOutX, Death);
	const TArray<FName> Lost = BurnLostIds(Death);
	for (const TCHAR* Id : { TEXT("webbing_belt"), TEXT("belt_holster"), TEXT("belt_med_pouch"), TEXT("belt_cell_pouch") }) TestFalse(FString(Id) + TEXT(" kept"), Lost.Contains(FName(Id)));
	TestTrue(TEXT("belt still worn"), Rig.C().Equipped(TEXT("belt")) == FName(TEXT("webbing_belt")));
	TestTrue(TEXT("socket 0"), Rig.C().InstalledModification(TEXT("belt"), 0) == FName(TEXT("belt_holster")));
	TestTrue(TEXT("socket 1"), Rig.C().InstalledModification(TEXT("belt"), 1) == FName(TEXT("belt_med_pouch")));
	TestTrue(TEXT("socket 2"), Rig.C().InstalledModification(TEXT("belt"), 2) == FName(TEXT("belt_cell_pouch")));
	TestFalse(TEXT("pouches on packs are not issue kit"), FAshfallExpeditionLoss::KeepModule(TEXT("storage"), FName(TEXT("molle_ifak_pouch"))));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnImplant, "Ashfall.Combat.BurnZones.TheStartingImplantSurvivesAPrimerDeath")
{
	const FAshfallItemSpec* Item = AshfallCraftingTests::City().Items.FindByPredicate([](const FAshfallItemSpec& X) { return X.Id == FName(FAshfallExpeditionLoss::IssueImplant); });
	if (!TestNotNull(TEXT("implant in the catalog"), Item)) return false;
	TestEqual(TEXT("primer death keeps it"), FAshfallExpeditionLoss::KeepFromPack(Item, 1, true, false), 1);
	TestEqual(TEXT("after the primer it goes"), FAshfallExpeditionLoss::KeepFromPack(Item, 1, true, true), 0);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnDeathTakes, "Ashfall.Combat.BurnZones.DeathOutsideWardTakesSalvageConsumablesAndUpgradedGear")
{
	FBurnRig Rig;
	Rig.Give(*this, TEXT("scrap_alloy"), 4);
	Rig.Give(*this, TEXT("medkit"), 1);
	BurnTrain(*this, Rig.C());
	if (Rig.C().Equipped(TEXT("armour_head")).IsNone())
	{
		FString Why;
		const bool bOk = Rig.C().TryGrantEquipped(FName(TEXT("field_helmet")), TEXT("armour_head"), Why);
		TestTrue(TEXT("helmet: ") + Why, bOk);
	}
	const int32 Credits = Rig.Pack->GetCredits();
	FAshfallExpeditionDeath Death;
	TestTrue(TEXT("death (not null)"), Rig.Down(BurnOutX, Death));
	TestEqual(TEXT("scrap_alloy"), Rig.Pack->Quantity(FName(TEXT("scrap_alloy"))), 0);
	TestEqual(TEXT("medkit"), Rig.Pack->Quantity(FName(TEXT("medkit"))), 0);
	TestTrue(TEXT("helmet gone"), Rig.C().Equipped(TEXT("armour_head")).IsNone());
	const TArray<FName> Lost = BurnLostIds(Death);
	for (const TCHAR* Id : { TEXT("scrap_alloy"), TEXT("medkit"), TEXT("field_helmet") }) TestTrue(FString(Id) + TEXT(" lost"), Lost.Contains(FName(Id)));
	TestEqual(TEXT("credits kept"), Rig.Pack->GetCredits(), Credits);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnDeathLeaves, "Ashfall.Combat.BurnZones.DeathLeavesTheIssueKitKeyItemsAndTheCityVisitCoil")
{
	FBurnRig Rig;
	Rig.Give(*this, TEXT("berms_relay_key"), 1);
	if (Rig.C().Equipped(TEXT("secondary")).IsNone())
	{
		FString Why;
		const bool bOk = Rig.C().TryGrantEquipped(FName(TEXT("scrap_pistol")), TEXT("secondary"), Why);
		TestTrue(TEXT("pistol: ") + Why, bOk);
	}
	FAshfallExpeditionDeath Death;
	Rig.Down(BurnOutX, Death);
	TestEqual(TEXT("key kept"), Rig.Pack->Quantity(FName(TEXT("berms_relay_key"))), 1);
	TestEqual(TEXT("one toolkit"), Rig.Pack->Quantity(FName(TEXT("field_toolkit"))) + (Rig.C().IsEquipped(FName(TEXT("field_toolkit"))) ? 1 : 0), 1);
	TestTrue(TEXT("sidearm kept"), Rig.C().Equipped(TEXT("secondary")) == FName(TEXT("scrap_pistol")));
	TestTrue(TEXT("pack kept"), Rig.C().Equipped(TEXT("storage")) == FName(TEXT("field_backpack")));
	TestEqual(TEXT("the city visit still needs it sold"), Rig.Pack->Quantity(FName(TEXT("scrap_coil"))), 1);
	Rig.bSoldScrap = true;
	Rig.Down(BurnOutX, Death);
	TestEqual(TEXT("coil gone after the sale"), Rig.Pack->Quantity(FName(TEXT("scrap_coil"))), 0);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnDeathInside, "Ashfall.Combat.BurnZones.DeathInsideTheWallsCostsNothing")
{
	FBurnRig Rig;
	Rig.Give(*this, TEXT("scrap_alloy"), 4);
	FAshfallExpeditionDeath Death;
	TestFalse(TEXT("null inside"), Rig.Down(BurnInX, Death));
	TestEqual(TEXT("scrap_alloy kept"), Rig.Pack->Quantity(FName(TEXT("scrap_alloy"))), 4);
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnStoryParts, "Ashfall.Combat.BurnZones.LostStoryPartsDropAgain")
{
	const FAshfallCraftingCatalog& Data = AshfallCraftingTests::Shipped();
	const TSet<FName> Again = FAshfallExpeditionLoss::Rearm(&Data, { FName(TEXT("warden_plate_carrier")), FName(TEXT("scrap_alloy")) });
	TestTrue(TEXT("carrier drops again"), Again.Contains(FName(TEXT("warden_plate_carrier"))));
	TestFalse(TEXT("scrap does not"), Again.Contains(FName(TEXT("scrap_alloy"))));
	bool bReceiverOnce = false;
	for (const FAshfallLootTable& T : Data.LootTables)
		for (const FAshfallLootEntry& E : T.Entries)
			bReceiverOnce |= E.ItemId == FName(TEXT("rifle_receiver")) && E.bGuaranteeUntilCollected;
	if (bReceiverOnce) TestTrue(TEXT("a lost rifle can be built again"), FAshfallExpeditionLoss::Rearm(&Data, { FName(TEXT("field_rifle")) }).Contains(FName(TEXT("rifle_receiver"))));
	FBurnRig Rig;
	Rig.Loot.MarkCollected(FName(TEXT("warden_plate_carrier")));
	Rig.Give(*this, TEXT("warden_plate_carrier"), 1);
	FAshfallExpeditionDeath Death;
	Rig.Down(BurnOutX, Death);
	TestFalse(TEXT("collected mark forgotten"), Rig.Loot.HasCollected(FName(TEXT("warden_plate_carrier"))));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnLostRifle, "Ashfall.Combat.BurnZones.ALostRifleTakesItsFittedModsButTheIssuePistolKeepsIts")
{
	FBurnRig Rig;
	FAshfallWeaponLoadout* Rifle = Rig.Model->GetLoadout(TEXT("weapon_field_rifle"));
	FAshfallWeaponLoadout* Pistol = Rig.Model->GetLoadout(TEXT("weapon_scrap_pistol"));
	if (!TestNotNull(TEXT("rifle loadout"), Rifle) || !TestNotNull(TEXT("pistol loadout"), Pistol)) return false;
	Rifle->Set(TEXT("barrel"), FName(TEXT("rifle_precision_barrel")), EAshfallCraftQuality::Standard);
	Pistol->Set(TEXT("grip"), FName(TEXT("grip_stabilised_pistol")), EAshfallCraftQuality::Standard);
	if (Rig.C().Equipped(TEXT("secondary")).IsNone())
	{
		FString Ignored;
		Rig.C().TryGrantEquipped(FName(TEXT("scrap_pistol")), TEXT("secondary"), Ignored);
	}
	Rig.Give(*this, TEXT("field_rifle"), 1);
	FAshfallExpeditionDeath Death;
	Rig.Down(BurnOutX, Death);
	TestEqual(TEXT("rifle mods gone"), Rifle->FittedMods().Num(), 0);
	TestTrue(TEXT("pistol grip kept"), Pistol->Fitted(TEXT("grip")) == FName(TEXT("grip_stabilised_pistol")));
	const TArray<FName> Lost = BurnLostIds(Death);
	TestTrue(TEXT("rifle lost"), Lost.Contains(FName(TEXT("field_rifle"))));
	TestTrue(TEXT("barrel lost"), Lost.Contains(FName(TEXT("rifle_precision_barrel"))));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnTreatments, "Ashfall.Combat.BurnZones.TreatmentsRunOutOutsideWard")
{
	FAshfallExpeditionTreatments T;
	T.bOutside = true;
	T.HealCeilingValue = FAshfallBurnMath::HealCeiling(0, T.Rules);   // Dose 0
	for (int32 I = 0; I < T.Rules.Treatments; ++I)
	{
		TestTrue(FString::Printf(TEXT("treatment %d allowed"), I + 1), T.Refusal(20, 100).IsEmpty());
		T.Count();
	}
	TestTrue(TEXT("used up: ") + T.Refusal(20, 100), T.Refusal(20, 100).Contains(TEXT("used"), ESearchCase::CaseSensitive));
	T.bOutside = false;
	TestTrue(TEXT("no limit inside the walls"), T.Refusal(20, 100).IsEmpty());
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_BurnWorldData, "Ashfall.Combat.BurnZones.WorldExportLoadsZonesHazardsAndSalvage")
{
	FAshfallBurnWorldData D;
	if (!TestTrue(TEXT("berms_world.json loads"), D.LoadFile(FAshfallBurnWorldData::DefaultPath()))) return false;
	TestEqual(TEXT("burn zones"), D.Zones.Num(), 2);
	TestEqual(TEXT("total hazards"), D.TotalHazards(), 18);
	TestEqual(TEXT("total salvage"), D.TotalSalvage(), 22);
	TestTrue(TEXT("bloomworks zone"), D.Zones.ContainsByPredicate([](const FAshfallBurnZoneDef& Z) { return Z.Id == TEXT("bloomworks") && Z.Hazards.Num() == 8 && Z.Salvage.Num() == 11; }));
	TestTrue(TEXT("cinderline zone"), D.Zones.ContainsByPredicate([](const FAshfallBurnZoneDef& Z) { return Z.Id == TEXT("cinderline") && Z.Hazards.Num() == 10 && Z.Salvage.Num() == 11; }));
	int32 UnstableCount = 0;
	for (const FAshfallBurnZoneDef& Z : D.Zones)
	{
		for (const FAshfallBurnHazardDef& H : Z.Hazards)
		{
			if (H.Kind == EAshfallBurnHazardKind::Span || H.Kind == EAshfallBurnHazardKind::Overhead)
			{
				++UnstableCount;
				TestTrue(TEXT("unstable weakKg/dwell positive"), H.WeakKg > 0.f && H.Dwell > 0.f);
				if (H.Id == TEXT("c_span"))
				{
					TestEqual(TEXT("c_span weakKg"), H.WeakKg, 14.f);
					TestTrue(TEXT("c_span floor below deck"), H.FloorY < H.Position.Y);
				}
			}
		}
	}
	TestEqual(TEXT("five span/overhead hazards parsed"), UnstableCount, 5);
	FAshfallBurnRules Rules;
	const TOptional<float> Failing = FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Failing, 0.f, 14.f, Rules);
	TestTrue(TEXT("failing span always fails even unloaded"), Failing.IsSet() && *Failing <= Rules.FailingSpanWarn + 0.01f);
	TestFalse(TEXT("sound span holds"), FAshfallBurnMath::SpanFailsIn(EAshfallBurnCondition::Sound, 100.f, 14.f, Rules).IsSet());
	TestFalse(TEXT("weak overhead requires full dwell"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Weak, 1.0f, 2.5f));
	TestTrue(TEXT("weak overhead starts after dwell"), FAshfallBurnMath::OverheadStarts(EAshfallBurnCondition::Weak, 2.6f, 2.5f));
	return true;
}

ASHFALL_COMBAT_BURN_TEST(FAshfallCombatTest_SubwayBandOneDeath, "Ashfall.Combat.BurnZones.SubwayBandOneDeathKeepsLootWhileBandTwoDropsCarriedGear")
{
	FBurnRig Rig;
	Rig.Give(*this, TEXT("scrap_alloy"), 4);
	FAshfallExpeditionDeath DeathBand1;
	TestFalse(TEXT("band 1 keeps loot"), FAshfallExpeditionLoss::ApplyDeath(-100.f, FAshfallBermsBallistics::Band2StartX, *Rig.Pack, Rig.Character.Get(), Rig.Model.Get(), &Rig.Loot, false, true, DeathBand1));
	TestEqual(TEXT("alloy kept in band 1"), Rig.Pack->Quantity(FName(TEXT("scrap_alloy"))), 4);
	FAshfallExpeditionDeath DeathBand2;
	TestTrue(TEXT("band 2 drops loot"), FAshfallExpeditionLoss::ApplyDeath(-200.f, FAshfallBermsBallistics::Band2StartX, *Rig.Pack, Rig.Character.Get(), Rig.Model.Get(), &Rig.Loot, false, true, DeathBand2));
	TestEqual(TEXT("alloy dropped in band 2"), Rig.Pack->Quantity(FName(TEXT("scrap_alloy"))), 0);
	return true;
}

#undef ASHFALL_COMBAT_BURN_TEST

#endif
